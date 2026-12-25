#!/usr/bin/env python3
"""examples/reservoir_sediment の入力と設定ファイルの生成(make が呼ぶ)。

  python3 make_init.py            すべてのケースの入力(data_<地形>/)と設定(param_<ケース>.txt)、
                                  ケースの依存関係(deps.mk)を書く
  python3 make_init.py list       すべてのケース名を、計算できる順に 1 行ずつ出す
  python3 make_init.py sed        堆砂(sedimentation.md)のケース名を出す
  python3 make_init.py flush      排砂(flushing.md)のケース名を出す

模擬の貯水池(実在のダムではない。値は日本の急流河川の排砂ゲート付きダムを念頭に置いた模式値)。
勾配 1/100 の谷に、堤高 36 m のダム(常時満水位は河床から 30 m)を地形で置く。ダムの列の中ほどに
自由越流の越流部(天端 = 常時満水位)と、河床まで開く排砂ゲートを置く。ゲートは規定底面運動
(&list_bedmotion)でダムの列のセルの地盤を下げて開ける(構造物は土砂を運ばないので、地形で表す)。
元の河床は侵食しない(土層厚 0 = 岩盤・アーマー化した河床)。堆積した土砂だけが動く。

座標: x は谷を下る向き(西端 0)、y は谷の中心線を 0 として北が正。入力ファイルは先頭行が北端。
地形は解析式で与え、各格子のセル中心で標本化する(格子間隔を変えても同じ式)。

  谷       谷底の幅 2·WF(谷の中心へ横断勾配 CROSS)、谷壁の勾配 WALL(31°)。河床は勾配 S0 で、
           ダムの位置(X_DAM0〜X_DAM1)で Z_DAM。
  ダム     X_DAM0〜X_DAM1 の 2 列(40 m)。天端 CREST。越流部 y ∈ SPILL(天端 = 常時満水位 NWL)、
           排砂ゲート y ∈ GATE(閉 = 天端 CREST、開 = ゲートの敷高)。

地形の変種(GEOMS):
  v20    基本(格子 20 m、常時満水位 130 m)
  v20lw  運用水位を 8 m 下げた池(越流部の天端 122 m)
  v10    格子 10 m(格子の確認)
  w20    谷底の幅 420 m の広い池(排砂の水路幅の比べ)

出力(data_<地形>/):
  z.txt           地盤高 (m)
  sd.txt          土層厚 (m)(すべて 0 = 元の河床は侵食しない)
  einit.txt       初期水位 (m)(ダムより上流の、常時満水位より低いセルは常時満水位。ほかは地盤高 = 乾燥)
  inflow.txt      上流端の流入セル(谷底のセル。i j)
  bm/*.txt        排砂ゲートの規定底面運動の表と変位(窓 = ダムの列のゲートのセル)
設定: param.txt(堆砂の基本ケース。注釈つきの雛形)の行を差し替えて param_<ケース>.txt を書く。
"""
import os
import sys

import numpy as np

# ---------------------------------------------------------------- 谷とダム (m)
LX = 6000.0                          # 谷の長さ(x: 0〜LX)
S0 = 0.01                            # 元の河床勾配
X_DAM0, X_DAM1 = 4960.0, 5000.0      # ダムの列(x の範囲。2 列 = 40 m。1 列の天端では、すぐ下流の落差が越流量を
                                     # 広頂堰の式の約 5 倍にする。2 列なら 0.8〜0.9 倍。sedimentation.md の「限界」)
Z_DAM = 100.0                        # ダムの位置の元河床
CREST = 136.0                        # ダムの天端
NWL = 130.0                          # 常時満水位(= 越流部の天端)
CROSS = 0.005                        # 谷底の横断勾配(谷の中心へ)
WALL = 0.6                           # 谷壁の勾配(31°)
GATE = (-10.0, 30.0)                 # 排砂ゲートの y の範囲(幅 40 m)
SPILL = (30.0, 90.0)                 # 越流部の y の範囲(幅 60 m)
# ---------------------------------------------------------------- 地形の変種
#   dx: 格子間隔、wf: 谷底の半幅、ymax: 領域の y の半幅(谷壁が天端より十分高くなる所まで)、nwl: 常時満水位
GEOMS = {
    "v20":   dict(dx=20.0, wf=70.0, ymax=170.0, nwl=NWL),
    "v20lw": dict(dx=20.0, wf=70.0, ymax=170.0, nwl=122.0),
    "v10":   dict(dx=10.0, wf=70.0, ymax=170.0, nwl=NWL),
    "w20":   dict(dx=20.0, wf=210.0, ymax=310.0, nwl=NWL),
}
DT_PER_DX = 0.025                    # 時間刻み dt = 0.025 Δx (s)(20 m で 0.5 s。水深 30 m の池で Cn ≈ 0.5)
# ---------------------------------------------------------------- 流入(param.txt と対)
Q_BASE = 200.0                       # 代表の出水の流量 (m³/s)
QB_BASE = 0.2                        # 掃流砂の給砂 (m³/s 固体体積)
CS_BASE = 0.0005                     # 流入の浮遊土砂の体積濃度
YEAR_H = 2.4                         # 1 年 = 代表の出水 10 日 = 240 h を morfac 100 で 2.4 h
# ---------------------------------------------------------------- 排砂ゲートの操作(時間)
#   flush:  0〜12 h でゲートを敷高まで開け(水位を下げ)、40 h まで開けたまま流し、40〜46 h で閉める
#   annual: 毎年の排砂(0〜6 h で開け、24 h まで開けたまま、24〜30 h で閉める。38 h まで計算して池を満水に戻す)
OPS = {
    "flush":  dict(t=(0.0, 12.0, 40.0, 46.0), sill=Z_DAM),
    "partial": dict(t=(0.0, 12.0, 40.0, 46.0), sill=115.0),
    "annual": dict(t=(0.0, 6.0, 24.0, 30.0), sill=Z_DAM),
}
# ---------------------------------------------------------------- 計測(x, y)
PROBES = [(4950.0, 0.0), (4970.0, 60.0), (5010.0, 0.0), (5490.0, 0.0), (3490.0, 0.0), (1010.0, 0.0)]
FLUX_X = [5010.0, 5900.0]            # 流量測線(ダムの直下流、下流端の手前)

# ---------------------------------------------------------------- ケース
#   geom: 地形、tt: 計算時間 (s)、src: 再開の元のケース(f_state_restore = 2)、save: 終わりの状態を保存する、
#   ops: 排砂ゲートの操作、rep: param.txt の行の差し替え(Q・QB・CS は流入の値)、add: namelist に足す行
def year(n):
    return int(round(n * YEAR_H * 3600))


CASES = {}


def case(name, geom="v20", tt=None, src=None, save=False, ops=None, rep=None, add=None, part="sed"):
    CASES[name] = dict(geom=geom, tt=tt if tt is not None else year(20), src=src, save=save, ops=ops,
                       rep=dict(rep or {}), add={k: list(v) for k, v in (add or {}).items()}, part=part)


FLUSH_REP = {"morfac": "1.0 ! 地形の時間の倍率なし(排砂の出水を実時間で)", "dt_file": "3600 ! 分布出力 1 時間おき",
             "dt_disp": "3600", "dt_recrd": "300 ! 計測点・流量測線 5 分おき"}
# 堆砂(sedimentation.md)
case("base", save=True)
case("lowwl", geom="v20lw")
case("fines", rep={"QB": 0.05, "CS": 0.00125})
for tag, wf in (("te1", "1.0e-4"), ("te3", "3.0e-4"), ("te8", "8.0e-4")):
    case(tag, rep={"tt": "129600 ! 36 時間(後半の 12 時間で捕捉率を測る)", "morfac": "1.0 ! 地形の時間の倍率なし",
                   "f_fluvial": "0 ! 掃流砂なし(浮遊土砂だけ)", "susp_wf": wf, "QB": 0.0,
                              "dt_file": "7200", "dt_disp": "3600"})
case("g10", geom="v10", rep={"tt": f"{year(5)} ! 12 時間 = 5 年", "dt": "0.25 ! 時間刻み (s)。dt = 0.025 Δx"})
# 排砂(flushing.md)
FLUSH_TT = "172800 ! 48 時間(0〜12 時間でゲートを開け、40〜46 時間で閉める)"
case("flush", src="base", ops="flush", rep=dict(FLUSH_REP, tt=FLUSH_TT), part="flush")
case("noflush", src="base", rep=dict(FLUSH_REP, tt="172800 ! 48 時間(ゲートは閉じたまま)"), part="flush")
case("partial", src="base", ops="partial", rep=dict(FLUSH_REP, tt=FLUSH_TT), part="flush")
case("q50", src="base", ops="flush", part="flush",
     rep=dict(FLUSH_REP, tt=FLUSH_TT, Q=50.0, QB=QB_BASE / 16, CS=CS_BASE / 4))
case("wide", geom="w20", save=True, part="flush")
case("wideflush", geom="w20", src="wide", ops="flush", rep=dict(FLUSH_REP, tt=FLUSH_TT), part="flush")
# 毎年の排砂(NYEAR 年)。1 年は代表の出水 240 時間で、2 年目からは、出水のはじめの FLUSH_H 時間に排砂し(a<n>f。
# 実時間)、残りの 240 − FLUSH_H 時間を morfac 100 で解く(a<n>s)。1 年の水と土砂の流入を排砂なしの基本ケースと
# そろえ、年の終わり(a<n>s の終わり)を基本ケースの n 年後と比べる。排砂のケースは、ゲートを閉めたあと REFILL_H 時間
# 続けて池を常時満水位まで戻してから保存する(次の堆砂は morfac = 100 なので、水位が戻る途中で渡すと、低い水位の
# 時間が 100 倍に延びる)
NYEAR = 5
REFILL_H = 8.0
FLOOD_H = 240.0                      # 1 年の出水の時間 (h)(YEAR_H の 100 倍)
FLUSH_H = OPS["annual"]["t"][3] + REFILL_H       # 排砂の出来事の時間 (h)(38 h)
prev = None
for n in range(1, NYEAR + 1):
    if n >= 2:
        case(f"a{n}f", src=prev, save=True, ops="annual", part="flush",
             rep=dict(FLUSH_REP, tt=f"{int(FLUSH_H * 3600)} ! 38 時間(0〜6 時間でゲートを開け、24〜30 時間で閉め、"
                                      f"池を満水に戻す)"))
        prev = f"a{n}f"
    rest = FLOOD_H if n == 1 else FLOOD_H - FLUSH_H                # この年の残りの出水 (h)
    case(f"a{n}s", src=prev, save=n < NYEAR, part="flush",
         rep={"tt": f"{int(round(rest * YEAR_H / FLOOD_H * 3600))} ! 出水 {rest:g} 時間(morfac 100 で "
                    f"{rest * YEAR_H / FLOOD_H:g} 時間)", "dt_disp": "3600"})
    prev = f"a{n}s"


def order():
    """計算できる順(元のケースが先)。"""
    out = []

    def visit(n):
        if n in out:
            return
        if CASES[n]["src"]:
            visit(CASES[n]["src"])
        out.append(n)
    for n in CASES:
        visit(n)
    return out


def part(p):
    return [n for n in order() if CASES[n]["part"] == p]


def copy_src(name):
    """自分も保存する再開のケースは、元の保存を上書きしないように写してから始める(Makefile)。"""
    c = CASES[name]
    return c["src"] if (c["src"] and c["save"]) else None


# ---------------------------------------------------------------- 地形
def grid(g):
    dx = g["dx"]
    nx = int(round(LX / dx))
    ny = int(round(2 * g["ymax"] / dx))
    xc = (np.arange(nx) + 0.5) * dx
    yc = g["ymax"] - (np.arange(ny) + 0.5) * dx
    return nx, ny, xc, yc


def zbed(x):
    """谷の中心線の元河床(ダムの位置 (X_DAM0 + X_DAM1)/2 で Z_DAM)。"""
    return Z_DAM + S0 * (0.5 * (X_DAM0 + X_DAM1) - x)


def is_dam(x):
    return (x > X_DAM0) & (x < X_DAM1)


def in_band(y, band):
    return (y > band[0]) & (y < band[1])


def terrain(g, x, y):
    wf = g["wf"]
    ay = np.abs(y)
    z = zbed(x) + np.where(ay <= wf, CROSS * ay, CROSS * wf + WALL * (ay - wf))
    dam = is_dam(x)
    z = np.where(dam, np.maximum(z, CREST), z)
    z = np.where(dam & in_band(y, SPILL), g["nwl"], z)
    z = np.where(dam & in_band(y, GATE), CREST, z)
    return z


def gate_cells(g):
    """ゲートのセルの窓 (i1, j1, ni, nj)(1 始まり。北端が行 1)。"""
    nx, ny, xc, yc = grid(g)
    ii = [i + 1 for i in range(nx) if is_dam(xc[i])]
    jj = [j + 1 for j in range(ny) if in_band(yc[j], GATE)]
    return ii[0], jj[0], len(ii), len(jj)


def write_geom(name):
    g = GEOMS[name]
    nx, ny, xc, yc = grid(g)
    x, y = np.meshgrid(xc, yc)
    z = terrain(g, x, y)
    e = np.where((x < X_DAM0) & (z < g["nwl"]), g["nwl"], z)
    d = f"data_{name}"
    os.makedirs(f"{d}/bm", exist_ok=True)
    np.savetxt(f"{d}/z.txt", z, fmt="%.3f")
    np.savetxt(f"{d}/sd.txt", np.zeros_like(z), fmt="%.1f")
    np.savetxt(f"{d}/einit.txt", e, fmt="%.3f")
    with open(f"{d}/inflow.txt", "w") as f:
        for j in range(ny):
            if abs(yc[j]) <= g["wf"]:
                f.write(f"1 {j + 1}\n")
    i1, j1, ni, nj = gate_cells(g)
    for op, o in OPS.items():
        np.savetxt(f"{d}/bm/d0.txt", np.zeros((nj, ni)), fmt="%.1f")
        np.savetxt(f"{d}/bm/open_{op}.txt", np.full((nj, ni), o["sill"] - CREST), fmt="%.1f")
        t0, t1, t2, t3 = o["t"]
        with open(f"{d}/bm/{op}.txt", "w") as f:
            f.write("# 排砂ゲートの操作(時刻は時間。bm_tscale = 3600)。窓 = ダムの列のゲートのセル\n")
            f.write(f"# 敷高 {o['sill']:g} m まで {t0:g}〜{t1:g} h で開け、{t2:g}〜{t3:g} h で天端 {CREST:g} m に閉める\n")
            for t, fn in ((t0, "d0"), (t1, f"open_{op}"), (t2, f"open_{op}"), (t3, "d0")):
                f.write(f"{t:6.1f}  bm/{fn}.txt  {i1} {j1} {ni} {nj}\n")


# ---------------------------------------------------------------- 設定
def record_block(g):
    nx, ny, xc, yc = grid(g)
    ix = lambda xx: int(np.argmin(np.abs(xc - xx))) + 1
    jy = lambda yy: int(np.argmin(np.abs(yc - yy))) + 1
    lines = [f"pbxy(:,{n}) = {ix(xx)}, {jy(yy)}" for n, (xx, yy) in enumerate(PROBES, 1)]
    lines += [f"flxy(:,{n}) = {ix(xx)}, {ny}, {ix(xx)}, 1" for n, xx in enumerate(FLUX_X, 1)]
    return lines


def write_param(name):
    """param.txt(堆砂の基本ケースの注釈つきの雛形)の行を差し替えて param_<name>.txt を書く。
    基本ケース(base)は param.txt を使うので書かない。値を差し替えた行は、注釈を「基本ケースは …」に替える。"""
    if name == "base":
        return
    c = CASES[name]
    g = GEOMS[c["geom"]]
    g0 = GEOMS["v20"]
    nx, ny, xc, yc = grid(g)
    rep = dict(c["rep"])
    q = float(rep.pop("Q", Q_BASE))
    qb = float(rep.pop("QB", QB_BASE))
    cs = float(rep.pop("CS", CS_BASE))
    add = {k: list(v) for k, v in c["add"].items()}
    rep.setdefault("tt", f"{c['tt']}")
    rep.update({"dir_data": f"'data_{c['geom']}'", "dir_result": f"'result_{name}'",
                "f_state_save": "1" if c["save"] else "0"})
    if c["save"] or c["src"]:
        rep["dir_save"] = f"'save_{name}'" if c["save"] else f"'save_{c['src']}'"
    sys_add = []
    if c["src"]:
        sys_add.append(f"f_state_restore = 2        ! save_{c['src']}(ケース {c['src']} の終わり)を初期条件にする")
    if c["ops"]:
        sys_add.append("fn_bedmotion = '-'         ! 排砂ゲートの操作(規定底面運動。&list_bedmotion)")
        add["&list_bedmotion"] = [f"fn_bmlist = 'bm/{c['ops']}.txt'   ! ゲートのセルの地盤を下げて開ける",
                                  "bm_tscale = 3600           ! 表の時刻は時間"]
    if sys_add:
        add.setdefault("&list_sysparam", [])[:0] = sys_add
    if g["dx"] != g0["dx"] or g["ymax"] != g0["ymax"]:
        rep.setdefault("dt", f"{DT_PER_DX * g['dx']:g}")
        rep.update({"nx": f"{nx}", "ny": f"{ny}", "dx": f"{g['dx']:g}", "dy": f"{g['dx']:g}"})
    flows = {"Q": f"{q:g}", "QB": f"{qb:g}", "CS": f"{cs:g}"}
    lines = open("param.txt", encoding="utf-8").read().splitlines()
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done = set()
    skip = None
    cur = None
    for line in lines:
        if skip:
            if line.strip() == "/":
                out.append("/")
                skip = None
                cur = None
            continue
        head = line.strip()
        if head.startswith("&"):
            cur = head.split()[0]
        elif head == "/":
            out += ["  " + a for a in add.pop(cur, [])]
            cur = None
        if cur == "&list_record" and head.startswith("&") and (g["dx"] != g0["dx"] or g["ymax"] != g0["ymax"]):
            out += [line] + ["  " + a for a in record_block(g)]
            skip = True
            continue
        key = line.split("=")[0].strip() if "=" in line and not line.lstrip().startswith("!") else None
        if cur == "&list_bound_inflow" and key:
            # 流入の値(inflow_val・inflow_cs・inflow_qb の 2 点の時系列)を差し替える
            for k, v in (("inflow_val", flows["Q"]), ("inflow_cs", flows["CS"]), ("inflow_qb", flows["QB"])):
                if key.startswith(k + "("):
                    lhs, _, tail = line.partition("=")
                    t, old = [s.strip() for s in tail.split("!", 1)[0].split(",")]
                    if old != v:
                        line = f"{lhs}= {t}, {v}"
                        line = f"{line:<40} ! 基本ケースは {old}"
            out.append(line)
            continue
        if key in rep:
            lhs, _, tail = line.partition("=")
            old = tail.split("!", 1)[0].strip()
            val, _, note = rep[key].partition("!")          # 値に「! 注釈」を添えると、その注釈で書く
            val = val.strip()
            if note:
                line = f"{lhs}= {val}"
                line = f"{line:<27} ! {note.strip()}" + (f"(基本ケースは {old})" if old != val else "")
            elif old != val:
                line = f"{lhs}= {val}"
                line = f"{line:<27} ! 基本ケースは {old}"
            done.add(key)
        out.append(line)
    missing = set(rep) - done
    if missing:
        sys.exit(f"param.txt has no line for {sorted(missing)} (case {name})")
    for nl, rows in add.items():
        out += ["", nl] + ["  " + a for a in rows] + ["/"]
    with open(f"param_{name}.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def write_deps():
    out = ["# make_init.py が書く(編集しない)",
           "CASES_ALL = " + " ".join(order()),
           "CASES_SED = " + " ".join(part("sed")),
           "CASES_FLUSH = " + " ".join(part("flush"))]
    for n in order():
        c = CASES[n]
        if c["src"]:
            out.append(f"result_{n}/Z9998.bil: result_{c['src']}/Z9998.bil")
        if copy_src(n):
            out.append(f"COPY_{n} = {copy_src(n)}")
    with open("deps.mk", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def main():
    args = sys.argv[1:]
    for key, names in (("list", order()), ("sed", part("sed")), ("flush", part("flush"))):
        if args and args[0] == key:
            print("\n".join(names))
            return
    for gname in sorted({c["geom"] for c in CASES.values()}):
        write_geom(gname)
    for name in CASES:
        write_param(name)
    write_deps()


if __name__ == "__main__":
    main()
