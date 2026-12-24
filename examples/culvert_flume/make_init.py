#!/usr/bin/env python3
"""culvert_flume: 箱形カルバートの水路実験(テキサス大学、Charbeneau ら 2004)の入力と設定を作る

  python3 make_init.py                 すべてのケースの入力(input_<配置>/)と設定(param_<ケース>.txt)を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: free free_dt)

ケース
  free         基本。水路の上流端から流量を階段状に流し、下流端は自由な落ち口にする(param.txt = 注釈付きの雛形)
  free_g1      格子の幅を 1.524 m(水路の幅 = 1 セル)にする
  free_g9      格子の幅を 0.169 m(開口の幅 = 3 セル)にする
  free_bank    流入口の両脇の盛土の斜面と翼壁を地形に入れる
  free_dt      時間刻みを 0.1 s にする(1 ステップの転送量の上限が効く)
  free_ce07    流入損失係数を 0.7(流れに平行な翼壁の設計値)にする
  free_l3      管の長さを 0.914 m(3 ft。斜めの壁の模型)にする
  free_long    管の長さを 9.14 m(断面高の 30 倍)にする
  tail_q10・tail_q25   流量を 0.10・0.25 m3/s に保ち、下流端の水位を階段状に上げる

水路(実験は長さ 110 ft、カルバートは上流端から約 72 ft。README の「計算の設定」):
  流入口の 5 ft と 9 ft 上流で水深を測るので、上流は 20 ft(流れが一様な部分は短くする)、下流は 10 ft だけを格子にする。幅は 5 ft、
  底は水平。カルバートを通る盛土は、幅 5/3 ft の高い地盤の列にする(水は越えない)。セルの幅は開口の幅 5/3 ft を基本にする。
長さは ft で決め、ファイルには m で書く。
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FT = 0.3048
CFS = FT**3                       # 1 ft3/s (m3/s)
G = 9.8                           # 計算本体と同じ重力加速度 (m/s2)

# ---- 実験(Charbeneau ら 2004 の 3 章。長さは ft)
W = 5.0                           # 水路の幅
B, D = 5.0 / 3.0, 1.0             # カルバートの幅と高さ
L_SHORT = 1.0                     # 管の長さ(鉛直の壁の模型)
TUBE_X = (5.0, 9.0)               # 水深を測るピトー管の位置(流入口からの距離)
TUBE_Y = (-1.5, 0.0, 1.5)         # 同、水路の中心線からの距離
BANK = 3.0                        # 流入口の両脇の盛土の斜面の長さ(勾配 3:1、上端の高さ 1 ft)

# ---- 計算の設定
UP, WALL, DOWN = 20.0, 5.0 / 3.0, 10.0       # 格子にする長さ(流入口の上流・盛土・下流。ft)
Z_WALL = 2.0                      # 盛土の高さ (m)。計算の水面(1.6 m 以下)より高くする
STEP = 120.0                      # 1 段の長さ (s)
STEP_FINE = 60.0                  # 同、細かい格子(計算が長いので短くする)
Q_EXP = [0.01 * k for k in range(1, 33)]                 # 実験の範囲の流量 (m3/s。実験は 0.013〜0.30)
Q_HIGH = [0.36 + 0.04 * k for k in range(8)]             # 上流の水深が断面高の 5 倍になるまで
STAGE = [0.05 * k for k in range(2, 13)]                 # 下流端の水位 (m。断面高 0.305 m の 0.3〜2 倍)
Q_TAIL = {"q10": 0.10, "q25": 0.25}
LENGTH = {"free_l3": 3.0 * FT, "free_long": 30.0 * D * FT}                   # 管の長さ (m)。ほかは L_SHORT
CE = {"free_ce07": 0.7}                                  # 流入損失係数。ほかは 0.5
DT = {"free_g9": 0.015, "free_dt": 0.1, "tail_q10": 0.01, "tail_q25": 0.01}   # 時間刻み (s)。ほかは DT_BASE
DT_BASE = 0.04
SPACING = {"g1": 5.0, "g9": 5.0 / 9.0}
BASE = "free"
CASES = [BASE]
SENS = ["free_g1", "free_g9", "free_bank", "free_dt", "free_ce07", "free_l3", "free_long"] + [f"tail_{k}" for k in Q_TAIL]
TITLE = {"free": "基本の格子、既定の係数", "free_g1": "水路の幅が 1 セルの格子", "free_g9": "開口の幅が 3 セルの格子",
         "free_bank": "流入口の両脇の盛土の斜面を地形に入れる", "free_dt": "時間刻み 0.1 s",
         "free_ce07": "流入損失係数 0.7", "free_l3": "管の長さ 0.914 m", "free_long": "管の長さ 9.14 m(断面高の 30 倍)",
         "tail_q10": "流量 0.10 m3/s で下流端の水位を上げる", "tail_q25": "流量 0.25 m3/s で下流端の水位を上げる"}
EPS = 1e-9


def spacing(name):
    """ケースの格子間隔 (ft)"""
    return next((d for t, d in SPACING.items() if name.endswith("_" + t)), B)


def input_name(name):
    """入力のフォルダの名前(同じ入力のケースは共有する)"""
    if name.startswith("tail_") or name in ("free_g1", "free_g9", "free_bank"):
        return f"input_{name}"
    return "input_free"


def levels(name):
    """段ごとの流量 (m3/s) の並び"""
    if name.startswith("tail_"):
        return [Q_TAIL[name[5:]]] * len(STAGE)
    if name == "free_g9":                         # 細かい格子は計算が長いので 1 段おき
        return Q_EXP[1::2]
    return Q_EXP + (Q_HIGH if name in ("free", "free_ce07", "free_long") else [])


def step_length(name):
    return STEP_FINE if name == "free_g9" else STEP


class Grid:
    """水路の格子。セル (i, j) は 1 から数える(i = 上流端から、j = 北の側壁から)"""

    def __init__(self, d):
        self.d = d
        self.nup, self.nwall, self.ndown = (max(1, round(v / d)) for v in (UP, WALL, DOWN))
        self.nx, self.ny = self.nup + self.nwall + self.ndown, round(W / d)
        yc = [abs((j - 0.5) * d - 0.5 * W) for j in range(1, self.ny + 1)]
        # 開口に当たる行。代表セル(先頭)が中心線のセルになるように、中心線に近い順に並べる
        self.open = sorted((j for j in range(1, self.ny + 1) if yc[j - 1] < 0.5 * B + EPS), key=lambda j: (yc[j - 1], j))

    def z_bank(self, i, j):
        """流入口の両脇の盛土の斜面(勾配 3:1、流入口の面で高さ D)の、セルの中の平均の高さ (ft)"""
        if i > self.nup or j in self.open:
            return 0.0
        a, b = max(0.0, (self.nup - i) * self.d), (self.nup - i + 1) * self.d         # 流入口の面からの距離の範囲
        b1 = min(b, BANK)
        return 0.0 if b1 <= a else D * ((b1 - a) - (b1 * b1 - a * a) / (2.0 * BANK)) / (b - a)

    def tubes(self):
        """ピトー管の水深を読むセルと重み {(i, j): 重み}(上流への距離はセルの中心の間を直線で内挿し、6 本の平均をとる)"""
        w = {}
        for x in TUBE_X:
            a = (UP - x) / self.d + 0.5                                               # 中心の位置(セルの番号の単位)
            i0 = math.floor(round(a, 6))
            for y in TUBE_Y:
                j = min(self.ny, int((0.5 * W + y) / self.d) + 1)
                for i, f in ((i0, 1.0 - (a - i0)), (i0 + 1, a - i0)):
                    if f > 1e-6:
                        w[(i, j)] = w.get((i, j), 0.0) + f / (len(TUBE_X) * len(TUBE_Y))
        return w

    def probes(self):
        """水深を記録するセルの並び。ピトー管のセルの後に、中心線のほかのセル(縦断の図に使う。盛土のセルは除く)を続ける"""
        t, j = sorted(self.tubes()), self.open[0]
        return t + [(i, j) for i in range(1, self.nx + 1) if (i, j) not in t and not self.nup < i <= self.nup + self.nwall]


_GRID = {}


def grid(name):
    return _GRID.setdefault(spacing(name), Grid(spacing(name)))


def staircase(values, step):
    """階段状の時系列(分、値)。段の終わりの 1 秒で次の値に変える"""
    rows = []
    for k, v in enumerate(values):
        rows += [((k * step) / 60.0, v), (((k + 1) * step - 1.0) / 60.0, v)]
    return rows


def write_rows(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(" ".join(r) for r in rows) + "\n")


def write_input(name):
    """input_<配置>/ に、格子・地盤高・セルの一覧・流量と下流端の水位の時系列・水深を読む点を書く"""
    g = grid(name)
    ddir = os.path.join(HERE, input_name(name))
    os.makedirs(ddir, exist_ok=True)

    def path(f):
        return os.path.join(ddir, f)

    z = [[Z_WALL if g.nup < i <= g.nup + g.nwall else (g.z_bank(i, j) * FT if name == "free_bank" else 0.0)
          for i in range(1, g.nx + 1)] for j in range(1, g.ny + 1)]
    write_rows(path("z.txt"), [[f"{v:g}" for v in r] for r in z])
    cells = {"inflow.txt": [(1, j) for j in range(1, g.ny + 1)], "end.txt": [(g.nx, j) for j in range(1, g.ny + 1)],
             "culv_in.txt": [(g.nup, j) for j in g.open], "culv_out.txt": [(g.nup + g.nwall + 1, j) for j in g.open]}
    for f, c in cells.items():
        write_rows(path(f), [[str(i), str(j)] for i, j in c])
    step = step_length(name)
    write_rows(path("q.txt"), [[f"{t:.6f}", f"{q:.6f}"] for t, q in staircase(levels(name), step)])
    if name.startswith("tail_"):
        write_rows(path("stage.txt"), [[f"{t:.6f}", f"{e:.6f}"] for t, e in staircase(STAGE, step)])
    with open(path("geoinfo.txt"), "w", encoding="utf-8") as f:
        f.write(f"! make_init.py が書いた格子(セルの幅 {g.d * FT:.4g} m)\n&list_geoinfo\n  nx = {g.nx}\n  ny = {g.ny}\n"
                f"  dx = {g.d * FT:.10g}\n  dy = {g.d * FT:.10g}\n  f_ztype = 1\n  fn_z = 'z.txt'\n  f_rntype = 0\n"
                "  rn0 = 0.0125              ! 水路の粗度係数(README の「計算の設定」)\n/\n")
    with open(path("record.txt"), "w", encoding="utf-8") as f:
        f.write("! make_init.py が書いた、水深を記録するセル(ピトー管の位置の前後のセルと中心線のセル。make_init.py の probes)\n&list_record\n"
                + "".join(f"  pbxy(:,{n}) = {i}, {j}\n" for n, (i, j) in enumerate(g.probes(), 1)) + "/\n")
    print(f"{os.path.relpath(ddir, HERE)}: dx = {g.d * FT:.4f} m, nx = {g.nx}, ny = {g.ny}, culvert cells = {len(g.open)} + {len(g.open)}, "
          f"{len(levels(name))} steps of {step:g} s")


def write_param(name):
    """param.txt(free の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く"""
    if name == BASE:
        return
    rel = input_name(name)
    n, step = len(levels(name)), step_length(name)
    # 差し替えは キー → (値, 注釈)。注釈が None なら雛形のものを残す。値が None なら行を消す
    rep = {"fn_geoinfo": (f"'{rel}/geoinfo.txt'", None), "fn_record": (f"'{rel}/record.txt'", None), "dir_data": (f"'{rel}'", None),
           "dir_result": (f"'result_{name}'", None), "tt": (f"{step * n:g}", f"計算終了 (s)。{step:g} s の段が {n} 段"),
           "dt_file": (f"{step * n:g}", None)}
    add = {}                                      # キーの行の後ろに足す行
    if name in DT:
        rep["dt"] = (f"{DT[name]:g}", "時間刻み (s)。カルバートの 1 ステップの転送量の上限が効く大きさ(README の「感度」)"
                     if name == "free_dt" else None)
    if name in CE:
        rep["culv_ce(1)"] = (f"{CE[name]:g}", "流入損失係数(流れに平行な翼壁の設計値。README の「係数の選び方」)")
    if name in LENGTH:
        rep["culv_length(1)"] = (f"{LENGTH[name]:g}", "管の長さ L (m)。" + ("3 ft(斜めの壁の模型)" if name == "free_l3" else "断面高の 30 倍"))
    if name.startswith("tail_"):
        rep["stage_eta(1)"] = (None, None)
        add["fn_stage_cell(1)"] = "  fn_stage_val(1) = 'stage.txt'    ! 時刻 (min) と下流端の水位 (m)。階段状に上げる"
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done, in_note = set(), False
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        st = line.strip()
        if st.startswith("! examples/culvert_flume:"):       # 見出しの題名をこのケースのものに
            line = line.split("—")[0] + "— " + TITLE[name]
        if "このファイルは free" in st:                      # 雛形の説明の行は書かない
            in_note = True
        if in_note:
            in_note = not st.endswith("に作る")
            continue
        m = re.match(r"\s*([a-z_0-9]+(?:\(1\))?)\s*=", line)
        key = m.group(1) if m else None
        if key in rep:
            done.add(key)
            value, note = rep[key]
            if value is None:
                continue
            head, _, tail = line.partition("=")
            vc = tail.split("!", 1)
            col = line.index("!") if len(vc) > 1 else 0      # 注釈の桁は雛形の行にそろえる
            line = f"{head}= {value}"
            if len(vc) > 1:
                line = line.ljust(max(col, len(line) + 1)) + ("! " + note if note else "!" + vc[1])
        elif name.startswith("tail_") and st.startswith("! 境界:"):
            line = line.replace("階段状の流量", "一定の流量").replace("水のない排水口(自由な落ち口)", "階段状に上げる水位")
        out.append(line)
        if key in add:
            done.add(key)
            out.append(add[key])
    missing = (set(rep) | set(add)) - done
    if missing:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(missing)}")
    with open(os.path.join(HERE, f"param_{name}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out).rstrip() + "\n")


def main():
    names = sys.argv[1:] or CASES + SENS
    unknown = [n for n in names if n not in CASES + SENS]
    if unknown:
        sys.exit(f"make_init.py: unknown case {unknown[0]}")
    built = set()
    for name in names:
        if input_name(name) not in built:
            write_input(BASE if input_name(name) == "input_free" else name)
            built.add(input_name(name))
        write_param(name)


if __name__ == "__main__":
    main()
