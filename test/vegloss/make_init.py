#!/usr/bin/env python3
# test/vegloss の入力生成と理論値(Check_vegloss.py・Fig.py と共用。param_*.txt の値と対で保守する)
#   南北に長い幅 1 セルの水路 A〜E を、乾いた高い地盤で隔てて並べる。水路ごとに木の抵抗・根の強さ・根の深さが違い、
#   1 本の計算で 5 つの条件を比べる。等流より浅い水深 H0 で止まっている水から始め、北端の区間流入を RAMP 分かけて
#   等流の流量まで増やす(始めの水の動きで流速が行き過ぎても、モーメントが等流の値を超えないように)。南端は等流水深 H の
#   水位規定(scour は自由流出)
#   使い方: python3 make_init.py(カレントに *.txt を書く。param_*.txt は手で書いたファイルで、上書きしない)
import math
import os

G, KAPPA, RHOW = 9.8, 0.41, 1000.0                  # KAPPA は src/m_vegdrag.f90、RHOW は src/m_vegloss.f90 と同じ
NX, NY, DX = 11, 100, 50.0
COLS = (2, 4, 6, 8, 10)                             # 水路 A〜E の列
S, Z0, BANK = 0.002, 20.0, 5.0                      # 河床勾配、北の端の高さ (m)、水路の間の地盤の高さ(河床から。m)
N, H, H0 = 0.03, 1.0, 0.9                           # 粗度、等流水深 (m)、初めの水深 (m)
QS, RAMP = 0.9, 20.0                                # 始めの流量(等流の流量に対する比)、等流の流量まで増やす時間 (分)
RB = 0.2                                            # 失われた木がその場に残す抵抗の割合(param_*.txt の vl_resid)

# 木の層: (C_D·a (1/m), 上端 (m)) を下から
EMERGE = ((0.1, 0.6), (0.1, 3.0))                   # 幹が水面から出ている
LAYERS = ((0.1, 0.6), (0.15, 3.0))                  # 0.6 m から上は樹冠
SUBMER = ((0.4, 0.5), (0.0, 3.0))                   # 高さ 0.5 m の木が水没する
THIN = ((0.025, 0.6), (0.025, 3.0))                 # まばらな木(幹が水面から出ている)
DENSE = ((0.1125, 0.6), (0.1125, 3.0))              # 密な木(同上)
NONE = ((0.0, 0.6), (0.0, 3.0))


def share(layers, f):
    return tuple((f * a, zt) for a, zt in layers)


def dsum(layers, h):
    """D(min(h, z_top)) = Σ (C_D a)_k (min(h, z_k) − z_{k−1})、その 1 次モーメント、抵抗のある最も上の層の上端"""
    d = d1 = zb = ztop = 0.0
    for a, zt in layers:
        if a > 0.0:
            if min(h, zt) > zb:
                d += a * (min(h, zt) - zb)
                d1 += a * (min(h, zt) ** 2 - zb ** 2) / 2.0
            ztop = zt
        zb = zt
    return d, d1, ztop


def cr_of(layers, h, n=N):
    """Baptist ら(2007)の植生を含む Chézy 係数 C_r と、樹高までの Chézy 係数 1/√(1/C_b² + D/(2g))"""
    d, _, ztop = dsum(layers, h)
    cv = 1.0 / math.sqrt(n * n / h ** (1.0 / 3.0) + d / (2.0 * G))
    return cv + math.sqrt(G) / KAPPA * math.log(h / ztop), cv


def rcoef(layers, h, fsub):
    """抵抗の係数 R (1/m)(src/m_vegdrag.f90 の vegdrag_coef と同じ式)"""
    d, _, ztop = dsum(layers, h)
    if d <= 0.0:
        return 0.0
    if h <= ztop or fsub == 0:
        return d / (2.0 * h)
    return max(0.0, G / cr_of(layers, h)[0] ** 2 - G * N * N / h ** (1.0 / 3.0)) / h


def vel(layers, h, fsub=1):
    """水深 h の等流の流速 (m/s): g S = (g n²/h^(4/3) + R) V²"""
    return math.sqrt(G * S / (G * N * N / h ** (4.0 / 3.0) + rcoef(layers, h, fsub)))


def moment(layers, h, v, fsub=1):
    """地表の単位面積あたりの、木の根元に働くモーメント (N m/m²)(src/m_vegdrag.f90 の vegdrag_moment × ρ)"""
    _, d1, ztop = dsum(layers, h)
    if d1 <= 0.0:
        return 0.0
    if h > ztop and fsub == 1:
        c = cr_of(layers, h)
        v = v * c[1] / c[0]                         # 樹高までの一様な流速
    return RHOW * v * v * d1 / 2.0


def depth(layers, q, fsub=1):
    """単位幅流量 q の等流水深 (m)(二分法)"""
    lo, hi = 1.0e-3, 100.0
    for _ in range(200):
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if m * vel(layers, m, fsub) < q else (lo, m)
    return 0.5 * (lo + hi)


def ct_of(nd, d, cd=1.25):
    """幹の後流の乱れがせん断速度の 2 乗に足す分 c_t(test/vegturb と同じ式。Tanino と Nepf 2008)"""
    phi = nd * math.pi * d * d / 4.0
    return 0.19 * 1.2 * (cd * phi / ((1.0 - phi) * math.pi / 2.0)) ** (2.0 / 3.0)


# ---- 構成ごとの水路 A〜E ----
# layers: 木の層、design: 流入量を決める等流の木の層(木が失われた後の等流にするとき)、nt: 本数密度 (1/m²)、
# ratio: 等流のモーメント / 根の強さ(0 = 根の強さを与えない)、dr: 根の深さ (m。0 = 与えない)、ct: c_t
# 根の強さと深さを与える行は ROWS だけ(流れが等流にならない端は、判定から外す)。その外の行には、失われない
# design の木を置く
def ch(layers, nt=0.1, ratio=0.0, dr=0.0, ct=0.0, design=None):
    return dict(layers=layers, nt=nt, ratio=ratio, dr=dr, ct=ct, design=design or layers)


CONF = {
    "moment": (1, [ch(EMERGE, ratio=1 / 1.02), ch(EMERGE, ratio=1 / 0.98), ch(LAYERS, 0.2, 0.5), ch(SUBMER, 4.0, 0.5), ch(EMERGE, 0.0)]),
    "moment0": (0, [ch(EMERGE, ratio=1 / 1.02), ch(EMERGE, ratio=1 / 0.98), ch(LAYERS, 0.2, 0.5), ch(SUBMER, 4.0, 0.5), ch(EMERGE, 0.0)]),
    "scour": (1, [ch(THIN, dr=0.3), ch(THIN, ratio=0.6, dr=0.3), ch(THIN, ratio=0.7), ch(THIN, 0.0), ch(NONE)]),
    "turb": (1, [ch(THIN, ratio=1e-6, ct=ct_of(0.1, 0.2)), ch(THIN, ratio=1e6, ct=ct_of(0.1, 0.2), design=share(THIN, RB)),
                 ch(DENSE, ratio=1e-6, ct=ct_of(0.3, 0.3)), ch(DENSE, ratio=1e6, ct=ct_of(0.3, 0.3), design=share(DENSE, RB)), ch(NONE)]),
}


ROWS = {"moment": (11, 90), "moment0": (11, 90), "scour": (3, 60), "turb": (11, 90)}


def q_of(cfg, k):
    fsub, c = CONF[cfg]
    return H * vel(c[k]["design"], H, fsub)


def mc_of(cfg, k):
    """木 1 本が倒れるモーメント M_c (N m)。等流のモーメント / ratio"""
    fsub, c = CONF[cfg]
    c = c[k]
    if c["ratio"] <= 0.0 or c["nt"] <= 0.0:
        return 0.0
    return moment(c["layers"], H, q_of(cfg, k) / H, fsub) / c["nt"] / c["ratio"]


def write(fn, rows, fmt="%.6f"):
    with open(fn, "w") as f:
        for r in rows:
            f.write(" ".join(fmt % v for v in r) + "\n")


def channel(val, other):
    """val(k, j) を水路 k に、other(j) を間の地盤に置く"""
    out = []
    for j in range(1, NY + 1):
        r = [other(j)] * NX
        for k, i in enumerate(COLS):
            r[i - 1] = val(k, j)
        out.append(r)
    return out


def bed(j):
    return Z0 - S * (j - 0.5) * DX


def wood(cfg, val, other=lambda k: 0.0):
    """水路 k の行 ROWS に val(k)、その外の行に other(k) を置く(岸は 0)"""
    j1, j2 = ROWS[cfg]
    return channel(lambda k, j: val(k) if j1 <= j <= j2 else other(k), lambda j: 0.0)


def bound(cfg):
    with open("bound_%s.txt" % cfg, "w") as f:
        f.write("! test/vegloss: make_init.py が書いた、構成 %s の水路 A〜E の流入(%g 分かけて増やす)と南端の境界\n&list_bound_inflow\n" % (cfg, RAMP))
        for k, i in enumerate(COLS):
            q = q_of(cfg, k) * DX
            f.write("  inflow_cell(1:2,1,%d) = %d, 1\n" % (k + 1, i))
            for m, (t, v) in enumerate(((0, QS * q), (RAMP, q), (9999, q))):
                f.write("  inflow_val(1:2,%d,%d) = %g, %.9f\n" % (m + 1, k + 1, t, v))
        f.write("/\n")
        if cfg == "scour":                          # 南端は自由流出(規定水位は、河床が動くと再開で水深が置き直され、
                                                    # 再開の結果が通しの計算とビット一致しなくなる。Run.sh の 2)
            f.write("&list_bound_edge\n  f_bc_s = 1\n/\n")
            return
        f.write("&list_bound_stage\n")
        for k, i in enumerate(COLS):
            f.write("  stage_cell(1:2,1,%d) = %d, %d\n" % (k + 1, i, NY))
        f.write("  stage_eta(1:%d) = %d*%.6f\n/\n" % (len(COLS), len(COLS), bed(NY) + H))


if __name__ == "__main__":
    write("zinit.txt", channel(lambda k, j: bed(j), lambda j: bed(j) + BANK))
    write("hinit.txt", channel(lambda k, j: H0, lambda j: 0.0))
    for cfg, (fsub, c) in CONF.items():
        bound(cfg)
        for m in (0, 1):
            write("vd%d_%s.txt" % (m + 1, cfg), wood(cfg, lambda k: c[k]["layers"][m][0], lambda k: c[k]["design"][m][0]))
            write("vt%d_%s.txt" % (m + 1, cfg), channel(lambda k, j: c[k]["layers"][m][1], lambda j: 3.0))
        write("mc_%s.txt" % cfg, wood(cfg, lambda k: mc_of(cfg, k)), "%.9e")
        write("nt_%s.txt" % cfg, wood(cfg, lambda k: c[k]["nt"]))
        write("dr_%s.txt" % cfg, wood(cfg, lambda k: c[k]["dr"]))
        write("ct_%s.txt" % cfg, wood(cfg, lambda k: c[k]["ct"]), "%.12e")
        print("make_init.py: %-7s q (m2/s) %s; M_c (kN m per tree) %s" % (
            cfg, " ".join("%.4f" % q_of(cfg, k) for k in range(5)), " ".join("%.4g" % (mc_of(cfg, k) / 1e3) for k in range(5))))
    os.makedirs("bm", exist_ok=True)
    write("bm/d0.txt", [[0.0] * NX] * NY)
    write("bm/d1.txt", [[-1.0] * NX] * NY)
    with open("bm/bmlist.txt", "w") as f:
        f.write("0 bm/d0.txt\n60 bm/d1.txt\n")
    write("neg.txt", [[-1.0 if (i, j) == (2, 50) else 1.0 for i in range(1, NX + 1)] for j in range(1, NY + 1)])
    write("zero.txt", [[0.0] * NX] * NY)
