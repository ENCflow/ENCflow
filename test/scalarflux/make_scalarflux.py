#!/usr/bin/env python3
"""test/scalarflux の入力を作る(標準ライブラリだけで動く。developer.md §252)。

  python3 make_scalarflux.py          全構成の地形・水深・濃度・流入の表(data_scalarflux/)と、設定ファイル
                                      wrk_param_<構成>.txt を作る
  python3 make_scalarflux.py list     構成の名前を並べて表示する

設定の本体は param_cloud.txt・param_trench0.txt・param_trench45.txt・param_mix.txt・param_pond.txt・param_stream.txt・
param_nest.txt・param_outlet.txt で、構成ごとに違う行だけを書き換える。定数は Check_scalarflux.py・Fig.py もここから読む
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data_scalarflux")
G, NU = 9.8, 1.0e-6

# ---- 一様流の雲: 平らな底・摩擦なしの水域を、向き deg(東から南へ測る)の一様な流れ U が横切る。4 辺は側方 Neumann
CN, CH, CU = 80, 1.0, 1.0                        # 一辺のセル数、水深 (m)、流速 (m/s)
CDT, CTT = 1.0, 100.0                            # 時間刻み (s)、時間 (s)
CSIG = 20.0                                      # 初めの雲の標準偏差 (m)
CDEG = (0.0, 10.0, 22.5, 35.0, 45.0)             # 比べる向き
CMORE = (112.5, 200.0, 305.0)                    # ほかの象限の向き(組み替えありだけ)
# 構成: (f_scalar_flux, f_scalar_scheme, 向き, Δx, Δy)
CLOUD = {}
for _f in (0, 1):
    for _s in (1, 3):
        for _d in CDEG:
            CLOUD["c%d%d_%03d" % (_f, _s, int(_d))] = (_f, _s, _d, 10.0, 10.0)
for _d in CMORE:
    CLOUD["c11_%03d" % int(_d)] = (1, 1, _d, 10.0, 10.0)
for _d in (22.5, 50.0):                          # 長方形のセル。1 秒に横切るセルの数が、東西に多い向きと南北に多い向き
    CLOUD["c11r_%03d" % int(_d)] = (1, 1, _d, 10.0, 8.0)

# ---- 流れに沿う溝: 等流の水路。床の水深 0.5 m、幅 1 セルの溝の水深 0.75 m。trench0 は格子の軸、trench45 は 45° の向き。
#      初めから全面を等流にして、水路の両端の乱れが判定の区間に届く前に終わる(流入の境界は置かない)
TDX, TS, TN = 10.0, 4.0e-3, 0.04                 # 格子幅 (m)、勾配、粗度
TH, TH2 = 0.5, 0.75                              # 床と溝の水深 (m)
TNX, TNY, TROW = 170, 11, 6                      # trench0 の列数・行数・溝の行
TN45, TW45 = 124, 5                              # trench45 の一辺のセル数、溝から片側の線の数
TBANK = 3.0                                      # 水路の外の地盤の高さ (m。床から)
TWF, TD, TTAUC, TESA = 0.05, 2.0e-4, 0.05, 2.0e-5   # 沈降速度 (m/s)、粒径 (m)、限界掃流力、巻き上げの式の係数

# ---- 横の混合: 溝の構成と同じ勾配・粗度・水深の、平らな横断の流れ(側方の辺は側方 Neumann)の中央のセルから、2 倍の濃度の砂を
#      入れる。同じ濃度の砂を入れた計算との差が、余分の砂の広がりになる
MNX, MNY, MROW = 60, 21, 11
MH, MWF, MAT = 0.5, 0.002, 0.6                   # 水深 (m)、沈降速度 (m/s)、横断の混合の係数 α_T

# ---- 込み入った流れの池: 起伏・堤防つきの斜めの川・破堤口・家屋・乾湿。濃度は初めから一様
PNX, PNY, PDX, PDY, PC = 44, 34, 10.0, 8.0, 100.0

# ---- 川より高い岸: 45° に走る幅 1 セルの川と、川を横切る向き(北東)へ緩く下がる両岸
SN, SDX, SSL, SSB, SDEP = 16, 10.0, 4.0e-3, 0.01, 1.0     # 一辺のセル数、格子幅 (m)、川に沿う勾配、岸の横の勾配、川床と岸の高低差 (m)

# ---- 入れ子の格子: 池の地形と初めの水の親と、同じ格子幅の子。子の北西の角のセルの親での位置と、子の列数・行数
NI, NJ, NNX, NNY = 14, 6, 22, 22

# ---- 帯の境にある川の出口: 出口の側から順に、川のセルの (行, 列)
ONX, ONY = 6, 8
ORIV = ((4, 1), (3, 2), (2, 3), (1, 4))


def vel(h):
    """Manning の等流の流速 (m/s)"""
    return h ** (2.0 / 3.0) * math.sqrt(TS) / TN


def out(name, rows, fmt="%.6f"):
    with open(os.path.join(OUT, name), "w") as f:
        for r in rows:
            f.write(" ".join(fmt % v for v in r) + "\n")


def grid(nx, ny, f):
    """行 1〜ny・列 1〜nx の f(行, 列) の並び"""
    return [[f(j, i) for i in range(1, nx + 1)] for j in range(1, ny + 1)]


def cloud():
    for tag, dy in (("s", 10.0), ("r", 8.0)):
        r2 = lambda j, i: ((i - 0.5 - CN / 2) * 10.0) ** 2 + ((j - 0.5 - CN / 2) * dy) ** 2     # noqa: E731
        out("cloud_%s.txt" % tag, grid(CN, CN, lambda j, i: 100.0 * math.exp(-r2(j, i) / (2 * CSIG ** 2))), "%.10e")


def trench0():
    h = lambda j, i: TH2 if j == TROW else TH                 # noqa: E731
    # 等流の水面は床の上流端から TH の高さで、横断方向には水平
    out("z_trench0.txt", grid(TNX, TNY, lambda j, i: TH - TS * (i - 0.5) * TDX - h(j, i)))
    out("h_trench0.txt", grid(TNX, TNY, h))


def trench45():
    lev = lambda j, i: TH - TS * (i + j - 1) * TDX / math.sqrt(2.0)      # noqa: E731  流れ(南東向き)に沿う距離は (i + j − 1)Δ/√2
    h = lambda j, i: 0.0 if abs(i - j) > TW45 else TH2 if i == j else TH      # noqa: E731
    out("z_trench45.txt", grid(TN45, TN45, lambda j, i: lev(j, i) - (h(j, i) if h(j, i) > 0 else TH - TBANK)))
    out("h_trench45.txt", grid(TN45, TN45, h))
    out("mask_trench45.txt", grid(TN45, TN45, lambda j, i: abs(i - j) <= TW45 + 1), "%d")     # 計算するのは水路と、両岸の 1 列だけ


def mix():
    out("z_mix.txt", grid(MNX, MNY, lambda j, i: -TS * (i - 0.5) * TDX))
    out("in_side_mix.txt", [(1, j) for j in range(1, MNY + 1) if j != MROW], "%d")
    out("in_line_mix.txt", [(1, MROW)], "%d")
    out("stage_mix.txt", [(MNX, j) for j in range(1, MNY + 1)], "%d")
    q = vel(MH) * MH * TDX
    return dict(qs=q * (MNY - 1), qt=q, eta=MH - TS * (MNX - 0.5) * TDX)


def pond():
    rng = random.Random(3)
    bump = [(rng.uniform(-0.6, 0.9), rng.uniform(0, PNX * PDX), rng.uniform(0, PNY * PDY), rng.uniform(12, 45)) for _ in range(26)]
    river = {(3 + int(round(0.7 * k)), k + 1) for k in range(PNX)}          # 斜めに走る幅 1 セルの川(床を 0.8 m 下げ、両岸に堤防)
    x, y = (lambda i: (i - 0.5) * PDX), (lambda j: (j - 0.5) * PDY)
    # なめらかな起伏と、細かいでこぼこ
    z = grid(PNX, PNY, lambda j, i: sum(a * math.exp(-((x(i) - p) ** 2 + (y(j) - q) ** 2) / (2 * s * s)) for a, p, q, s in bump)
             + rng.uniform(-0.09, 0.09) - (0.8 if (j, i) in river else 0.0))
    eta = lambda j, i: 0.9 if (j, i) in river else 1.6 if x(i) < 150 and y(j) > 150 else 0.35   # noqa: E731  南西の角の水位を高くして、水を動かす
    house = lambda j, i: 19 <= j <= 30 and 5 <= i <= 16 and (j, i) not in river                # noqa: E731
    out("z_pond.txt", z, "%.4f")
    out("h_pond.txt", grid(PNX, PNY, lambda j, i: max(eta(j, i) - z[j - 1][i - 1], 0.0)), "%.4f")
    out("rw_pond.txt", grid(PNX, PNY, lambda j, i: (j, i) in river), "%d")
    out("gv_pond.txt", grid(PNX, PNY, lambda j, i: 0.6 if house(j, i) and rng.random() < 0.5 else 1.0), "%.2f")      # 家屋の空隙率
    out("width_pond.txt", grid(PNX, PNY, lambda j, i: 5.0 if (j, i) in river else 0.0), "%.2f")
    out("bank_pond.txt", grid(PNX, PNY, lambda j, i: 1.4 if (j, i) in river else -999.0), "%.2f")


def stream():
    s = lambda j, i: (i + j - 1) * SDX / math.sqrt(2.0)       # noqa: E731  川に沿う距離
    w = lambda j, i: (i - j) * SDX / math.sqrt(2.0)           # noqa: E731  川からの横の距離(北東が正)
    out("z_stream.txt", grid(SN, SN, lambda j, i: -SSL * s(j, i) + (0.0 if i == j else SDEP - SSB * w(j, i))))


def nest():
    """濃度の乱数と、親の入力の数の並びから切り出した子の入力"""
    rng = random.Random(5)
    out("c_nest.txt", grid(PNX, PNY, lambda j, i: rng.uniform(0.0, 200.0)), "%.4f")
    for src, name in (("z_pond", "z_nestc"), ("h_pond", "h_nestc"), ("c_nest", "c_nestc")):
        with open(os.path.join(OUT, src + ".txt")) as f:
            rows = [r.split() for r in f][NJ - 1:NJ - 1 + NNY]
        out(name + ".txt", [r[NI - 1:NI - 1 + NNX] for r in rows], "%s")
    with open(os.path.join(HERE, "wrk_nest.txt"), "w", encoding="utf-8") as f:       # 格子の一覧: 番号、親、設定、比、Δt の比、位置
        f.write("1 0 wrk_param_nest.txt\n2 1 wrk_param_nestc.txt 1 1 %d %d\n" % (NI, NJ))


def outlet():
    riv = lambda j, i: (j, i) in ORIV                         # noqa: E731
    bank = lambda j, i: j == 5 and i <= 4                     # noqa: E731  出口の南の、水位の高い岸
    low = lambda j, i: j == 4 and 2 <= i <= 4                 # noqa: E731  出口の東の低い所
    out("z_outlet.txt", grid(ONX, ONY, lambda j, i: 0.5 * (i - 1) if riv(j, i) else 1.2 + 0.1 * i if bank(j, i)
                             else -0.5 if low(j, i) else 3.0), "%.2f")
    out("h_outlet.txt", grid(ONX, ONY, lambda j, i: 1.0 if riv(j, i) else 0.8 if bank(j, i) else 0.2 if low(j, i) else 0.0), "%.2f")
    out("c_outlet.txt", grid(ONX, ONY, lambda j, i: 10.0 * i + 7.0 * (j - 1)), "%.1f")
    out("rw_outlet.txt", grid(ONX, ONY, riv), "%d")
    out("width_outlet.txt", grid(ONX, ONY, lambda j, i: 6.0 if riv(j, i) else 0.0), "%.1f")


CASES = list(CLOUD) + ["trench0", "trench0off", "trench45", "trench45off", "mix", "mix1", "mixoff", "mixoff1", "pond", "pond4",
                       "stream", "streamoff", "nest", "outlet"]


def write(case, base, reps):
    """param_<base>.txt の行を書き換えて wrk_param_<case>.txt を作る。reps は (元の行の初めの部分, 新しい行)"""
    with open(os.path.join(HERE, "param_%s.txt" % base), encoding="utf-8") as f:
        lines = f.read().split("\n")
    for key, new in [("  dir_result = ", "  dir_result = 'result_%s'" % case), ("  dir_save = ", "  dir_save = 'save_%s'" % case)] + reps:
        hit = [k for k, s in enumerate(lines) if s.startswith(key)]
        if len(hit) != 1:
            sys.exit("ERROR: '%s' appears %d times in param_%s.txt" % (key, len(hit), base))
        lines[hit[0]] = new
    with open(os.path.join(HERE, "wrk_param_%s.txt" % case), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    os.makedirs(OUT, exist_ok=True)
    cloud()
    for case, (flux, scheme, deg, dx, dy) in CLOUD.items():
        a = math.radians(deg)
        write(case, "cloud", [("  f_scalar_flux = ", "  f_scalar_flux = %d" % flux), ("  f_scalar_scheme = ", "  f_scalar_scheme = %d" % scheme),
                              ("  u0 = ", "  u0 = %.15f" % (CU * math.cos(a))), ("  v0 = ", "  v0 = %.15f" % (CU * math.sin(a))),
                              ("  dy = ", "  dy = %g" % dy), ("  fn_wq_c0 = ", "  fn_wq_c0 = 'cloud_%s.txt'" % ("s" if dx == dy else "r"))])
    trench0()
    trench45()
    for base in ("trench0", "trench45"):
        write(base, base, [])
        write(base + "off", base, [("  f_scalar_flux = ", "  f_scalar_flux = 0")])
    d = mix()
    reps = [("  inflow_val(:,1,1) = ", "  inflow_val(:,1,1) = 0, %.10f" % d["qs"]),
            ("  inflow_val(:,2,1) = ", "  inflow_val(:,2,1) = 9999, %.10f" % d["qs"]),
            ("  inflow_val(:,1,2) = ", "  inflow_val(:,1,2) = 0, %.10f" % d["qt"]),
            ("  inflow_val(:,2,2) = ", "  inflow_val(:,2,2) = 9999, %.10f" % d["qt"]),
            ("  stage_eta(1) = ", "  stage_eta(1) = %.10f" % d["eta"])]
    one = [("  inflow_cs_fac = ", "  inflow_cs_fac = 1.0, 1.0")]                # 余分の砂のない計算(差をとる相手)
    off = [("  f_scalar_flux = ", "  f_scalar_flux = 0")]
    write("mix", "mix", reps)
    write("mix1", "mix", reps + one)
    write("mixoff", "mix", reps + off)
    write("mixoff1", "mix", reps + off + one)
    pond()
    write("pond", "pond", [])
    write("pond4", "pond", [("  f_opening_dynamic = ", "  f_opening_dynamic = 4")])
    stream()
    write("stream", "stream", [])
    write("streamoff", "stream", off)
    nest()
    write("nest", "nest", [])
    write("nestc", "nest", [("  dir_result = ", "  dir_result = 'result_nest/child'"), ("  dir_save = ", "  dir_save = 'save_nest/child'"),
                            ("  fn_nest = ", "  fn_nest = ''"), ("  nx = ", "  nx = %d" % NNX), ("  ny = ", "  ny = %d" % NNY)]
          + [("  %s = " % k, "  %s = '%s_nestc.txt'" % (k, v)) for k, v in (("fn_z", "z"), ("fn_hinit", "h"), ("fn_wq_c0", "c"))])
    outlet()
    write("outlet", "outlet", [])


if __name__ == "__main__":
    if sys.argv[1:] == ["list"]:
        print(" ".join(CASES))
    else:
        main()
