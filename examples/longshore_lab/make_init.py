#!/usr/bin/env python3
"""longshore_lab の入力と設定の生成(Hamilton・Ebersole (2001) の、沿岸流の大型水槽の実験)

    python3 make_init.py              地形・仕切り(data/)と、全ケースの設定(param_<ケース>.txt)を書く
    python3 make_init.py list         計算するケース名を表示する(Makefile が使う)
    python3 make_init.py list beach   そのうち、岸沿いに一様な海浜(帯)のケースだけ(basin なら水槽全体のケースだけ)

実験の座標(論文と同じ): x はコンクリートの海浜の上端から沖への距離、y は水槽の下流の端から上流への距離。
沿岸流は y の減る向き(下流)へ流れ、その向きを正とする。
計算の格子: 東(列 i の増える向き)が岸、西が沖(造波板)、北(行 j = 1)が下流、南が上流。x = X_MAKER − X。
  海浜       静水深 d = x/30 − 0.1(3 ≦ x ≦ 18 m)、x/18 − 0.5(18〜21 m)、0.667 m(21 m より沖)(論文の付録 A の式)。
             x < 3 m は同じ 1/30 の勾配で陸へ続く
  造波板     x = 23.25 m(4 枚の造波板は水槽に対して 10° 傾いて並ぶ。論文の図 2 では、板の面は測線 Y27 で x ≒ 23.2 m)
  帯         岸沿いに 4 行だけを、南北を側方 Neumann の辺にして計算する(どこまでも続く、岸沿いに一様な海浜)。
             沖の辺は長波放射
  水槽       海浜の長さ 31 m の全体を計算する。上流・下流の端の導波板は岸の法線から 10° 傾いているが、計算では岸に
             直角の壁で表し、沿岸流の速い所(x = 8.5 m)での導波板の位置 y = 11.5・42.5 m に置く。沖の辺(造波板)も壁。
             20 本の水路(幅 0.75 m、x = 3.0〜18.0 m)のポンプの流れは、上流の端では区間流入、下流の端では吸い込み
             (負の内部ソース)で、水路ごとに同じ流量を与える。流量は、ポンプの設定の流速(data_hamilton2001/pumps.csv)
             × 幅 × 静水深。造波板の間の 3 枚の仕切りは、海岸堤防(セルの辺に立つ、厚みのない壁)で表す。波の向きに
             沿うので波を遮らず、流れだけを止める(波浪場は海岸堤防を見ない)
設定は param.txt(ケース 8E の注釈つきの雛形)の行を差し替えて書く。
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DX = 0.25
X_MAKER = 23.25               # 格子の西の端(造波板) (m)
Y_DOWN, Y_UP = 11.5, 42.5     # 水槽の海浜の下流の端・上流の端 (m)(x = 8.5 m での導波板の位置)
NY_BEACH = 4                  # 帯の行数
W_CH, X_CH0 = 0.75, 3.0       # 水路の幅と、最も岸側の水路の岸側の端 (m)
Y_BAFFLE, X_TIP = (21.75, 29.5, 37.25), 21.0   # 仕切りの y(セルの境に合わせる)と、岸の側の先端の x (m)。報告書の図 56 から読んだ

# 試験: 波の種類(1 不規則波・2 規則波)、造波板の前の波高 (m)、代表周期 (s)、ポンプの設定(pumps.csv の列。None はポンプなし)
TESTS = {"8E": (1, 0.225, 2.27, "8E"),       # 不規則波。Hm0 0.225 m、ピーク周期 2.5 s
         "6N": (2, 0.182, 2.5, "6N"),        # 規則波。ポンプの設定を決めた試験
         "6D": (2, 0.182, 2.5, "6D"),        # 規則波。ポンプの流量が 40 % 少ない
         "6J": (2, 0.182, 2.5, "6J"),        # 規則波。ポンプの流量が 47 % 多い
         "2": (2, 0.182, 2.5, None)}         # 規則波。ポンプなし

# ケース: (試験, 形 beach = 帯・basin = 水槽全体, param.txt から差し替える行, 格子間隔 (m))。8E は param.txt そのもの
CASES = {"8E": ("8E", "beach", {}, DX), "6N": ("6N", "beach", {}, DX)}
for _t in ("8E", "6N", "2", "6D", "6J"):
    CASES[_t + "_basin"] = (_t, "basin", {}, DX)
for _t in ("8E", "6N", "2", "6D", "6J"):                   # 仕切りを入れない水槽(仕切りの効果を見る)
    CASES[_t + "_basin_nobaffle"] = (_t, "basin", {"fn_seawall": "''", "fn_seaside": "''"}, DX)
# 感度(設定を 1 つずつ変える。粗度は水槽全体でも変える)
_S = {"n010": {"rn0": "0.010"}, "n014": {"rn0": "0.014"}, "mix0": {"wf_break_visc": "0.0"},
      "beta05": {"wf_beta": "0.05"}, "noroller": {"f_wf_roller": "0"}, "dyn3": {"f_opening_dynamic": "3"},
      "nt40": {"wf_ntheta": "40"}, "noadv": {"f_govequation": "1"}}
for _t in ("8E", "6N"):
    for _k, _v in _S.items():
        if (_t, _k) != ("6N", "noroller"):                 # 規則波はローラーがないと砕波の混合も 0 になる
            CASES["%s_%s" % (_t, _k)] = (_t, "beach", _v, DX)
    CASES[_t + "_dx125"] = (_t, "beach", {}, 0.125)
CASES["8E_jb07"] = ("8E", "beach", {"wf_break": "2"}, DX)
CASES["8E_flow1"] = ("8E", "beach", {"wf_flow": "1"}, DX)
for _k in ("n010", "n014"):
    CASES["8E_basin_" + _k] = ("8E", "basin", _S[_k], DX)
# 対照: 同じポンプの流れで、波だけをなくす(波浪場を有効にしない)
for _t in ("8E", "6N"):
    CASES[_t + "_basin_nowave"] = (_t, "basin", {"fn_wavefield": "''", "wf_break_visc": "0.0"}, DX)


# 感度のケースで変える設定のうち param.txt に書いていないものと、足す位置(この行の次に足す)
EXTRA = {"f_govequation": "f_gridsystem", "wf_break": "wf_bc_side", "wf_beta": "wf_bc_side"}


def depth(x):
    """静水深 (m)。陸は負"""
    if x >= 21.0:
        return 0.667
    return x / 18.0 - 0.5 if x >= 18.0 else x / 30.0 - 0.1


def dims(form, dx=DX):
    """格子の列数・行数と、列の中心の x・行の中心の y(北 = 下流の行から)"""
    nx, ny = int(round(X_MAKER / dx)), NY_BEACH if form == "beach" else int(round((Y_UP - Y_DOWN) / dx))
    return nx, ny, [X_MAKER - (i + 0.5) * dx for i in range(nx)], [Y_DOWN + (j + 0.5) * dx for j in range(ny)]


def pumps(name):
    """水路の中心の x (m) と、ポンプの設定の流速 (m/s) の組の並び"""
    if name is None:
        return []
    with open(os.path.join(HERE, "data_hamilton2001", "pumps.csv"), encoding="utf-8") as fp:
        rows = list(csv.DictReader(l for l in fp if not l.startswith("#")))
    return [(float(r["x_m"]), float(r[name])) for r in rows]


def zname(form, dx):
    return "z_%s%s.txt" % (form, "" if dx == DX else "_dx%d" % round(dx * 1000))


def write_z(path, form, dx):
    nx, ny, xs, _ = dims(form, dx)
    row = " ".join("%.5f" % -depth(x) for x in xs)
    with open(path, "w") as fp:
        for _ in range(ny):
            fp.write(row + "\n")
    return nx, ny


def write_baffles(dx=DX):
    """造波板の間の仕切り(3 枚): 天端 5 m のセルの行(下流の側)と、海側の印のセルの行(上流の側)の境に、壁が立つ"""
    nx, ny, xs, _ = dims("basin", dx)
    crest, side = [["-999"] * nx for _ in range(ny)], [["0"] * nx for _ in range(ny)]
    for y in Y_BAFFLE:
        j = int(round((y - Y_DOWN) / dx))                  # 行 j−1 と j(0 始まり)の境
        for i in range(nx):
            if xs[i] > X_TIP:
                crest[j - 1][i], side[j][i] = "5", "1"
    for name, a in (("baffle_crest.txt", crest), ("baffle_side.txt", side)):
        with open(os.path.join("data", name), "w") as fp:
            fp.writelines(" ".join(r) + "\n" for r in a)


def pump_lists(name, dx):
    """20 本の水路の流れ: 上流の端(南の行)の区間流入と、下流の端(北の行)の吸い込み"""
    _, ny, _, _ = dims("basin", dx)
    m = int(round(W_CH / dx)); inf, src, n, total = [], [], 0, 0.0
    for x, v in pumps(name):
        q = v * W_CH * depth(x)                            # 流量 (m3/s)
        if q <= 0.0:
            continue
        n += 1; total += q
        i0 = int(round((X_MAKER - (x + 0.5 * W_CH)) / dx)) + 1    # 水路の沖側の端の列
        note = "   ! 水路の中心 x = %.3f m、%.3f m/s" % (x, v)
        for c in range(m):
            inf.append("  inflow_cell(:,%d,%d) = %d, %d%s\n" % (c + 1, n, i0 + c, ny, note if c == 0 else ""))
            src.append("  src_cell(:,%d,%d) = %d, 1\n" % (c + 1, n, i0 + c))
        inf.append("  inflow_val(:,1,%d) = 0, %.6f\n" % (n, q))
        src.append("  src_val(:,1,%d) = 0, %.6f\n" % (n, -q))
    if n == 0:
        return [], 0.0
    return (["&list_bound_inflow             ! 上流の端の水路から入る流れ((時刻 min, 流量 m3/s)。合計 %.1f L/s)\n" % (1000 * total)]
            + inf + ["/\n", "&list_bound_source             ! 下流の端の水路から吸い出す流れ(負の流量)\n"] + src + ["/\n"]), total


def write_param(case):
    test, form, subst, dx = CASES[case]
    wave, h, t, pump = TESTS[test]
    nx, ny, _, _ = dims(form, dx)
    sub = {"wf_wavetype": str(wave), "wf_hm0": "%.3f" % h, "wf_trep": "%g" % t, "nx": str(nx), "ny": str(ny),
           "fn_z": "'%s'" % zname(form, dx), "dir_result": "'result_%s'" % case}
    note, add = {}, {}                                     # add: param.txt に書いていない設定を、書いてある行の次に足す
    if wave == 2:
        note = {"wf_wavetype": "! 規則波(H ≤ γh の飽和で砕波)", "wf_hm0": "! 造波板の前の波高 (m)(論文の表 1)",
                "wf_trep": "! 周期 (s)"}
    if dx != DX:
        sub.update({"dx": "%g" % dx, "dy": "%g" % dx, "dt": "%g" % (0.05 * dx / DX)})
        note.update({"dt": "! 時間刻み (s)。格子と同じ割合で小さくする", "ny": "! 岸沿いに一様なので 4 行だけ"})
    if form == "basin":
        sub.update({"tt": "1200", "dt_disp": "60", "dt_file": "60", "dt_recrd": "60",
                    "f_bc_w": "0", "f_bc_n": "0", "f_bc_s": "0"})
        note.update({"tt": "! 計算時間 (s)。実験は、波を 10 分続けてから 500 s ずつ測る",
                     "ny": "! y = %g〜%g m(海浜の長さ 31 m)" % (Y_DOWN, Y_UP),
                     "f_bc_w": "! 沖(造波板)は壁", "f_bc_n": "! 南北(導波板)も壁。水路の流れは下の 2 つのリスト"})
        add["fn_z"] = [("fn_seawall", "'baffle_crest.txt'", "! 造波板の間の仕切り 3 枚(海岸堤防の壁を、厚みのない板として使う)"),
                       ("fn_seaside", "'baffle_side.txt'", "! 仕切りの上流の側のセル(天端のセルとの境に壁が立つ)")]
    sub.update(subst)
    for k in subst:
        if k in EXTRA:
            add.setdefault(EXTRA[k], []).append((k, "既定", ""))
    out = []
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8"):
        m = re.match(r"^(\s*)(\w+)(\s*=\s*)([^!\n]*?)(\s*)(!.*)?$", line.rstrip("\n"))
        if m and m.group(2) in sub:
            body = m.group(1) + m.group(2) + m.group(3) + sub[m.group(2)]
            width = len(m.group(1) + m.group(2) + m.group(3) + m.group(4) + m.group(5))
            if m.group(2) in subst:
                note[m.group(2)] = "! このケースで変えた値(基本は %s)" % m.group(4)
            line = (body.ljust(max(len(body) + 1, width)) + note.get(m.group(2), m.group(6) or "")).rstrip() + "\n"
        out.append(line)
        for k, v, c in add.get(m.group(2), ()) if m else ():
            if k in subst:
                v, c = subst[k], "! このケースで変えた値(基本は%s)" % (" " + v if v[0] == "'" else v)
            out.append(("  %s = %s" % (k, v)).ljust(35) + c + "\n")
    head = "帯" if form == "beach" else "水槽全体"
    out[1:] = ["! examples/longshore_lab — ケース %s(%s。param.txt から make_init.py が書いた。値の意味は param.txt の注釈)\n"
               % (case, head)] + out[next(i for i, l in enumerate(out) if i > 1 and l.startswith("!====")):]
    lists, total = pump_lists(pump, dx) if form == "basin" else ([], 0.0)
    with open("param_%s.txt" % case, "w", encoding="utf-8") as fp:
        fp.writelines(out + lists)
    return total


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "list":
        form = sys.argv[2] if len(sys.argv) > 2 else None
        print(" ".join(k for k, c in CASES.items() if form in (None, c[1])))
        return
    os.makedirs("data", exist_ok=True)
    for form, dx in sorted(set((c[1], c[3]) for c in CASES.values()), key=lambda q: (q[0], -q[1])):
        nx, ny = write_z(os.path.join("data", zname(form, dx)), form, dx)
        print("wrote data/%s %d x %d" % (zname(form, dx), nx, ny))
    write_baffles()
    print("wrote data/baffle_crest.txt and data/baffle_side.txt (%d baffles)" % len(Y_BAFFLE))
    for case in CASES:
        if case == "8E":
            continue
        q = write_param(case)
        print("wrote param_%s.txt%s" % (case, " (pumps %.1f L/s)" % (1000 * q) if q else ""))


if __name__ == "__main__":
    main()
