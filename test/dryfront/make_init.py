#!/usr/bin/env python3
"""test/dryfront の入力を作る(Run.sh が呼ぶ。Python の標準ライブラリだけ)。

  python3 make_init.py        data_axis/・data_diag/・data_circle/ に hinit.txt と mask.txt を書き、
                              param_*.txt の格子がこの幾何と合っているか確かめる(違えば終了コード 1)

乾いた水平な床のダム崩壊(摩擦なし)。水深 H0 の静水を t = 0 に放す。3 つの幾何(格子 DX = 1 cm):
  axis    格子の軸に沿う幅 20 セル(0.2 m)の水路。x = −2〜4 m(600 × 20 セル)、ダムは x = 0(セルの境)。
          側壁は領域の端(既定の不透過の壁)
  diag    格子に 45° の向きの水路。セル (i, j) の帯 |i − j| ≤ M(29 本の斜めの列。壁の間の幅 (2M + 1)Δx/√2 =
          0.205 m)を、水路に沿う座標 s = −2〜4 m の範囲だけ残し、外をマスク(領域外 = 壁)にする。ダムは s = 0
          (斜めの列の境)。s はセルの中心を水路の軸へ射影した位置
  circle  一辺 4.2 m の正方形(420 × 420 セル)の中央の、半径 R0 の円柱の水(壁なし。t = T_CIRCLE までに
          前縁が領域の端に届かない)
axis・diag は Ritter の解(1892)と比べる(Check_dryfront.py)。circle は厳密解がないので、前縁の半径が
向きによらないこと(等方性)を比べる。行の番号 j は北端が 1(入力のファイルの先頭行)。
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

G = 9.8                  # 重力加速度(既定の gg)
H0 = 0.2                 # 貯水の水深 (m)
C0 = math.sqrt(G * H0)   # 長波の速さ (m/s)
DX = 0.01                # 格子 (m)
DD = 0.001               # 乾燥の閾値(既定の dd)
L_R, L_D = 2.0, 4.0      # ダムの上流(貯水)と下流(乾いた床)の長さ (m。axis・diag)
W_AX = 20                # axis の幅(セル)
M_DG = 14                # diag の帯の半幅(斜めの列の数 2M + 1)
R0 = 0.5                 # circle の貯水の半径 (m)
N_CI = 420               # circle の格子数(一辺)
T_LINE = (0.5, 1.0)      # axis・diag を比べる時刻 (s)。出力の H0002・H0004(dt_file = 0.25)
T_CIRCLE = 0.5           # circle を比べる時刻 (s)。出力の H0002
OUT_STEP = 0.25          # param_*.txt の dt_file と対

GEOMS = ("axis", "diag", "circle")
VARIANTS = (0, 1)        # f_front_velocity の値(param_<幾何>_fv<値>.txt)


def ritter(s, t, g=G, h0=H0):
    """Ritter の解(乾いた水平な床、摩擦なし)の水深と流速。s はダムからの距離 (m)、t > 0 (s)。"""
    c0 = math.sqrt(g * h0)
    xi = s / t
    if xi <= -c0:
        return h0, 0.0
    if xi >= 2.0 * c0:
        return 0.0, 0.0
    return (2.0 * c0 - xi) ** 2 / (9.0 * g), 2.0 * (xi + c0) / 3.0


def ritter_front(hq, t, g=G, h0=H0):
    """Ritter の解で水深が hq になる位置 (m)。s = (2 c0 − 3 √(g hq)) t。"""
    return (2.0 * math.sqrt(g * h0) - 3.0 * math.sqrt(g * hq)) * t


# ---- 幾何 ----
# axis: 列 i(1〜NX_AX)のセルの中心の x = (i − 0.5) Δx − L_R
NX_AX = int(round((L_R + L_D) / DX))
I_DAM_AX = int(round(L_R / DX))          # ダムの上流の最後の列


def axis_s(i):
    return (i - 0.5) * DX - L_R


# diag: a = i + j。ダムの上流の最後の斜めの列 a = A_DAM、帯 |i − j| ≤ M_DG、a = A_LO〜A_HI
#   セルの中心の水路に沿う座標 s = (a − A_DAM − 0.5) Δx/√2
SQ2 = math.sqrt(2.0)
N_UP = int(round(L_R * SQ2 / DX))        # ダムの上流の斜めの列の数(283)
N_DN = int(round(L_D * SQ2 / DX))        # 下流の斜めの列の数(566)
A_LO = M_DG + 2                          # j ≥ 1 になる最小の a
A_DAM = A_LO + N_UP - 1
A_HI = A_DAM + N_DN
N_DG = (A_HI + M_DG) // 2 + 1            # 一辺の格子数(東・南の端に 1 セルの余白)


def diag_s(a):
    return (a - A_DAM - 0.5) * DX / SQ2


def diag_in(i, j):
    a = i + j
    return abs(i - j) <= M_DG and A_LO <= a <= A_HI


# circle: セル (i, j) の中心の、領域の中央からの位置 (m)
def circle_xy(i, j):
    return (i - 0.5 - N_CI / 2) * DX, (j - 0.5 - N_CI / 2) * DX


def grid_of(geom):
    """(nx, ny, mask の関数(None なら全域), 初期水深の関数)。"""
    if geom == "axis":
        return NX_AX, W_AX, None, lambda i, j: H0 if i <= I_DAM_AX else 0.0
    if geom == "diag":
        return N_DG, N_DG, diag_in, lambda i, j: H0 if (diag_in(i, j) and i + j <= A_DAM) else 0.0
    if geom == "circle":
        return N_CI, N_CI, None, lambda i, j: H0 if math.hypot(*circle_xy(i, j)) < R0 else 0.0
    raise ValueError(geom)


def initial_volume(geom):
    """初期の水量 (m³)。"""
    nx, ny, _, hfun = grid_of(geom)
    return sum(hfun(i, j) for j in range(1, ny + 1) for i in range(1, nx + 1)) * DX * DX


def write(geom):
    nx, ny, mfun, hfun = grid_of(geom)
    d = os.path.join(HERE, "data_" + geom)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "hinit.txt"), "w") as f:
        for j in range(1, ny + 1):
            f.write(" ".join("%.3f" % hfun(i, j) for i in range(1, nx + 1)) + "\n")
    if mfun is not None:
        with open(os.path.join(d, "mask.txt"), "w") as f:
            for j in range(1, ny + 1):
                f.write(" ".join("1" if mfun(i, j) else "0" for i in range(1, nx + 1)) + "\n")
    return nx, ny


def check_param(path, geom, nx, ny):
    """param の格子・時間刻み・出力の間隔・入力の場所が幾何と合っているか。"""
    fv = path.rsplit("_fv", 1)[1].split(".")[0]
    want = {"nx": str(nx), "ny": str(ny), "dx": "0.01", "dy": "0.01", "dt_file": "%g" % OUT_STEP,
            "dir_data": "'data_%s'" % geom, "f_front_velocity": fv,
            "tt": "%g" % (T_CIRCLE if geom == "circle" else T_LINE[-1])}
    bad = []
    for line in open(path):
        if "=" not in line or line.lstrip().startswith("!"):
            continue
        key, _, tail = line.partition("=")
        key = key.strip()
        if key in want:
            val = tail.split("!")[0].strip()
            if val != want[key]:
                bad.append(f"{path}: {key} = {val} (expected {want[key]})")
            want.pop(key)
    bad += [f"{path}: no line for {k}" for k in want]
    return bad


def main():
    bad = []
    for geom in GEOMS:
        nx, ny = write(geom)
        print(f"data_{geom}: nx = {nx}, ny = {ny}, initial volume {initial_volume(geom):.6f} m3")
        for fv in VARIANTS:
            bad += check_param(os.path.join(HERE, f"param_{geom}_fv{fv}.txt"), geom, nx, ny)
    if bad:
        print("\n".join(bad))
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit("usage: python3 make_init.py")
    main()
