#!/usr/bin/env python3
# test/vegdrag の入力生成と理論値(Check_vegdrag.py・Fig.py・param_*.txt と定数を対で保守)
#   樹木・樹林の抵抗(fn_vegdrag1〜3・fn_vegtop1〜3・f_vegsub。developer.md §184)の検定。
#
#   等流の構成(emergent・layers・baptist・s1・porous・house): 乾いた高い地盤(+BANK)に挟まれた幅 W セルの
#   直線水路(勾配 S、西が高い、Δx = 5 m)の全体に植生を置く。西端の区間流入 Q = q·W·Δx、東辺は自由流出。
#   x = X1〜X2 の等流の水深を、ENC の運動方程式の定常の釣り合い
#       gv g S = gv g n² V²/h^{4/3} + R(h) V²,   q = gv V h
#   の解(uniform_depth)と比べる。R(h) は植生の抵抗の係数(veg_coef。src/m_vegdrag.f90 と同じ式)で、
#   house は植生でなく家屋の機構(gv = 1 − φ、B = φ/a、cd = C_D、kk = 1)で porous と同じ抵抗を与える。
#
#   樹林帯の構成(belt・beltfine): 勾配の緩い水路(S_B)の途中の長さ x_a〜x_b にだけ植生を置き、樹林帯の
#   上流のせき上げを、1 次元の漸変流の式 dh/dx = (S − S_f)/(1 − Fr²)、S_f = n² V²/h^{4/3} + R(h) V²/g を
#   下流の点の計算の水深から上流へ数値積分した解(gvf_profile)と比べる。Δx = 10 m と 5 m の 2 つの格子で、
#   水路の幅・長さ・樹林帯は同じ。
#
#   python3 make_init.py        → 全構成の入力ファイルをこのディレクトリに書く
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

G = 9.8
KAPPA = 0.41                     # src/m_vegdrag.f90 の kappa と同じ
N = 0.03                         # Manning の n(全構成)
BANK = 12.0                      # 河岸の高さ (m)
H_INIT = 1.0                     # 初期水深 (m)

# ---- 等流の構成 ----
NX, NY, DX = 400, 12, 5.0
S, Z0 = 0.01, 30.0
W = 4                            # 水路の幅(セル)
X1, X2 = 300, 900                # 計測区間 (m)
OUT_U = (2, 3)                   # 判定に使う出力の番号(H0002・H0003 = 80 分・120 分。param_*.txt の dt_file と対)
# layers: 層ごとの (C_D·a (1/m), 上端 (m)。None は上端を与えない = 無限に高い)
# q: 単位幅流量 (m²/s)、gv: 空隙率、fsub: f_vegsub
# house は植生を与えず、家屋の空隙率 gv と平均寸法 bb で porous と同じ抵抗を与える(C_D a/2 = (1 − gv)/(2B))
CONFIGS = {
    "emergent": dict(layers=[(0.05, None)], q=1.0, gv=1.0, fsub=1),            # 幹 1 層、上端なし(水没しない)
    "layers":   dict(layers=[(0.1, 1.0), (0.2, 3.0)], q=2.0, gv=1.0, fsub=1),  # 幹と樹冠。水面は樹冠の中
    "baptist":  dict(layers=[(0.2, 1.0)], q=4.0, gv=1.0, fsub=1),             # 高さ 1 m の植生が水没(h ≈ 2 h_v)
    "s1":       dict(layers=[(0.2, 1.0)], q=4.0, gv=1.0, fsub=0),             # 同じ植生で、樹高までの抗力
    "porous":   dict(layers=[(0.1, None)], q=2.0, gv=0.8, fsub=1),            # 空隙率 fn_gv と併用
    "house":    dict(layers=[], q=2.0, gv=0.8, fsub=1, bb=2.0),               # 家屋の機構で porous と同じ抵抗
}
HOUSE_OF = "porous"              # house と同じ抵抗を与える植生の構成

# ---- 樹林帯の構成 ----
LB, WB, BANKW = 4000.0, 40.0, 40.0     # 水路の長さ・幅、片側の河岸の幅 (m)
S_B, Z0_B = 0.001, 10.0
Q_B = 1.0                              # 単位幅流量 (m²/s)
BELT_X = (2000.0, 2300.0)              # 樹林帯の範囲 x_a〜x_b (m。セルの境界)
BELT_CDA = 0.05                        # 樹林帯の C_D·a (1/m。1 層、上端なし)
XD = 2700.0                            # 1 次元の積分を始める下流の点 (m。そのすぐ上流のセルの中心から始める)
XU = 1000.0                            # 比べる区間の上流端 (m)
BELTS = {"belt": 10.0, "beltfine": 5.0}   # 構成 → Δx (m)
OUT_B = (1, 2)                         # 判定に使う出力の番号(H0001・H0002 = 2 時間・4 時間)


def rows():
    j1 = (NY - W) // 2 + 1
    return j1, j1 + W - 1


def belt_grid(dx):
    """樹林帯の構成の格子: (nx, ny, 水路の行 j1〜j2)。"""
    nx = int(round(LB / dx))
    nb = int(round(BANKW / dx))
    nw = int(round(WB / dx))
    return nx, 2 * nb + nw, nb + 1, nb + nw


def veg_coef(layers, h, n, fsub, g=G):
    """セルの植生の抵抗の係数 R (1/m)。src/m_vegdrag.f90 の vegdrag_coef と同じ式:
        D(h) = Σ_k (C_D a)_k max(0, min(h, z_k) − z_{k−1})(z_0 = 0)
        h ≤ z_top か f_vegsub = 0: R = D(min(h, z_top))/(2h)
        h > z_top で f_vegsub = 1: C_r = 1/√(1/C_b² + D(z_top)/(2g)) + (√g/κ) ln(h/z_top)、1/C_b² = n²/h^{1/3}、
                                   R = max(0, g/C_r² − g/C_b²)/h(Baptist ら 2007)"""
    d, zb, ztop = 0.0, 0.0, 0.0
    for cda, zt in layers:
        zt = math.inf if zt is None else zt
        if cda > 0.0:
            d += cda * max(0.0, min(h, zt) - zb)
            ztop = zt
        zb = zt
    if d <= 0.0:
        return 0.0
    if h <= ztop or fsub == 0:
        return d / (2.0 * h)
    icb2 = n * n / h ** (1.0 / 3.0)
    cr = 1.0 / math.sqrt(icb2 + d / (2.0 * g)) + math.sqrt(g) / KAPPA * math.log(h / ztop)
    return max(0.0, g / cr ** 2 - g * icb2) / h


def drag_coef(c, h):
    """構成 c の抵抗の係数 R (1/m)。house は家屋の抗力の係数 (kk·cd/2)(1 − gv)/B(cd = kk = 1)。"""
    if "bb" in c:
        return 0.5 * (1.0 - c["gv"]) / c["bb"]
    return veg_coef(c["layers"], h, N, c["fsub"])


def bisect(f, lo=1.0e-3, hi=100.0):
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if f(mid) > 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def uniform_depth(c):
    """等流の水深 (m)。gv g S = gv g n² V²/h^{4/3} + R(h) V²、q = gv V h の解(二分法)。"""
    q, gv = c["q"], c["gv"]

    def f(h):
        v = q / (gv * h)
        return (gv * G * N * N * h ** (-4.0 / 3.0) + drag_coef(c, h)) * v * v - gv * G * S
    return bisect(f)


def nodrag_depth(c):
    """植生・家屋の抗力を入れない(空隙率だけの)等流の水深 h_0 = (q n/(gv √S))^{3/5} (m)。"""
    return (c["q"] * N / (c["gv"] * math.sqrt(S))) ** 0.6


def gvf_profile(h_d, x_d, xs, step=0.5, belt=BELT_X):
    """樹林帯の構成の 1 次元の漸変流の解。下流の点 x_d の水深 h_d から上流へ、
    dh/dx = (S_B − S_f)/(1 − Fr²) を 4 次の Runge-Kutta で積分し、点 xs(x_d 以下)の水深を返す。
    樹林帯 belt(既定は BELT_X)の中だけ R = veg_coef(1 層、上端なし) = C_D a/2。刻みは step (m) 以下で、
    樹林帯の境界と点 xs で切る(1 つの刻みは樹林帯の内か外のどちらかにある)"""
    def rhs(h, inside):
        v = Q_B / h
        r = veg_coef([(BELT_CDA, None)], h, N, 1) if inside else 0.0
        sf = N * N * v * v / h ** (4.0 / 3.0) + r * v * v / G
        return (S_B - sf) / (1.0 - v * v / (G * h))
    stops = sorted(set(xs) | set(belt), reverse=True)
    out = {}
    x, h = x_d, h_d
    for xt in stops:
        if xt > x + 1.0e-9:
            continue
        while x - xt > 1.0e-9:
            dx = min(step, x - xt)
            inside = belt[0] < x - 0.5 * dx < belt[1]
            k1 = rhs(h, inside)
            k2 = rhs(h - 0.5 * dx * k1, inside)
            k3 = rhs(h - 0.5 * dx * k2, inside)
            k4 = rhs(h - dx * k3, inside)
            h -= dx * (k1 + 2 * k2 + 2 * k3 + k4) / 6.0
            x -= dx
        out[xt] = h
    return [out[x] for x in xs]


def normal_depth_b(cda):
    """樹林帯の構成の等流の水深(樹林帯の中 = cda、外 = 0)。"""
    def f(h):
        v = Q_B / h
        return (G * N * N * h ** (-4.0 / 3.0) + 0.5 * cda) * v * v - G * S_B
    return bisect(f)


def write(name, values, fmt):
    with open(os.path.join(HERE, name), "w") as f:
        for row in values:
            f.write(" ".join(fmt % v for v in row) + "\n")


def main():
    j1, j2 = rows()
    chan = [j1 <= j <= j2 for j in range(1, NY + 1)]
    write("zinit.txt", [[Z0 - S * (i - 0.5) * DX + (0.0 if ch else BANK) for i in range(1, NX + 1)] for ch in chan], "%.6f")
    write("hinit.txt", [[H_INIT if ch else 0.0 for i in range(NX)] for ch in chan], "%.6f")
    for name, c in CONFIGS.items():
        for k, (cda, top) in enumerate(c["layers"], 1):
            write("vd%d_%s.txt" % (k, name), [[cda if ch else 0.0 for i in range(NX)] for ch in chan], "%.4f")
            if top is not None:
                write("vt%d_%s.txt" % (k, name), [[top for i in range(NX)] for ch in chan], "%.4f")
        if c["gv"] < 1.0:
            write("gv_%s.txt" % name, [[c["gv"] if ch else 1.0 for i in range(NX)] for ch in chan], "%.4f")
        if "bb" in c:
            # 家屋のないセルも同じ代表寸法で埋める(docs/users_guide/geoinfo.md)
            write("bb_%s.txt" % name, [[c["bb"] for i in range(NX)] for ch in chan], "%.4f")
    for name, dx in BELTS.items():
        nx, ny, b1, b2 = belt_grid(dx)
        chb = [b1 <= j <= b2 for j in range(1, ny + 1)]
        write("z_%s.txt" % name,
              [[Z0_B - S_B * (i - 0.5) * dx + (0.0 if ch else BANK) for i in range(1, nx + 1)] for ch in chb], "%.6f")
        write("h_%s.txt" % name, [[H_INIT if ch else 0.0 for i in range(nx)] for ch in chb], "%.6f")
        inb = [BELT_X[0] < (i - 0.5) * dx < BELT_X[1] for i in range(1, nx + 1)]
        write("vd1_%s.txt" % name, [[BELT_CDA if (ch and b) else 0.0 for b in inb] for ch in chb], "%.4f")
    print("vegdrag: wrote the input files for %d configurations" % (len(CONFIGS) + len(BELTS)))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit("usage: python3 make_init.py")
    main()
