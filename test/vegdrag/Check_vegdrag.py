#!/usr/bin/env python3
# vegdrag 検定(樹木・樹林の抵抗。developer.md §184)
#   等流の 6 構成(emergent・layers・baptist・s1・porous・house)は、result_<構成> の出力 H, V の x = X1〜X2 を読み、
#     (1) 定常: 最後の 2 回の出力(80 分・120 分)の水深の差が TOL_STEADY 以内
#     (2) 等流: 水面勾配が河床勾配 S に ±2 % で一致
#     (3) 質量収支: 行ごとの gv·V·h の和(断面流量)が Q に 1e-3 で一致
#     (4) 植生の抵抗を含む等流の理論値に一致: 水深 h/h_u と流速 V/V_u が全行で 1 ± TOL_U
#         (h_u は gv g S = gv g n² V²/h^{4/3} + R(h) V²、q = gv V h の解。R(h) は make_init.py の veg_coef で、
#          src/m_vegdrag.f90 と同じ式)
#     (5) 植生の抵抗が効いている: 等流水深 h が、抵抗を入れない等流水深 h_0 より、理論の増分 h_u − h_0 の
#         半分以上深い((h − h_0)/(h_u − h_0) > FRAC_DRAG。抵抗がなければ 0)
#   を判定する。house(家屋の機構で porous と同じ抵抗を与える)は加えて
#     (6) porous と同じ流れ: 計測区間の水深・流速が porous と相対 TOL_HOUSE 以内で一致
#   を判定する。樹林帯の 2 構成(belt は Δx = 10 m、beltfine は 5 m)は、水路の行の平均で
#     (7) 定常: 最後の 2 回の出力(2 時間・4 時間)の水深の差が x = XU〜XD で TOL_STEADY 以内
#     (8) 質量収支: 列ごとの V·h の和(断面流量)が、樹林帯の下流の等流の区間 x = XQ〜XD の全列で Q に 1e-3 で一致
#         (定常なので、流入した水が樹林帯を過不足なく通る。背水の区間では、セル中心の V·h が辺の流量と水面の勾配に
#          比例する差を持つ(Δx = 10 m で最大 0.37 %)ので判定に使わず、x = XU〜XD の最大を参考に表示する)
#     (9) 1 次元の漸変流の解に一致: x = XD のすぐ上流のセルの計算の水深から上流へ積分した解(make_init.py の
#         gvf_profile)との差が、x = XU〜XD の全セルで、樹林帯によるせき上げ Δh_1D の TOL_B 以内
#     (10) せき上げ: 樹林帯のすぐ上流のセルと x = XD のすぐ上流のセルの水深の差 Δh が Δh_1D に ±TOL_B で一致
#   を判定する。樹林帯の縁の辺の抵抗が内側の辺と同じ(両側のセルの平均でない)なら、樹林帯は Δx だけ長く
#   なったのと同じで、Δh_1D は Δx = 10 m で 2.6 % 大きくなる(参考の値として表示する)
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_init import (DX, S, W, X1, X2, Z0, OUT_U, OUT_B, CONFIGS, HOUSE_OF, BELTS, BELT_X, Q_B, WB, XD, XU,  # noqa: E402
                       rows, belt_grid, uniform_depth, nodrag_depth, drag_coef, gvf_profile)

TOL_STEADY, TOL_SLOPE, TOL_Q, TOL_U = 1.0e-3, 0.02, 1.0e-3, 0.005
FRAC_DRAG = 0.5          # (5) の下限: 抵抗による水深の増分の、理論の増分に対する割合
TOL_HOUSE = 1.0e-6       # (6) house と porous の相対の差
TOL_B = 0.02             # (9)・(10) の許容(せき上げ Δh_1D に対する割合)
XQ = 2400.0              # (8) の区間の上流端 (m)。樹林帯の下端 2300 m から 100 m 下流


def load(cfg, name, k):
    return np.loadtxt("result_%s/%s%04d.txt" % (cfg, name, k))


def check_uniform(cfg, c):
    j1, j2 = rows()
    i1, i2 = int(X1 / DX), int(X2 / DX)
    h1, h, v = load(cfg, "H", OUT_U[0]), load(cfg, "H", OUT_U[1]), load(cfg, "V", OUT_U[1])
    hu = uniform_depth(c)
    vu = c["q"] / (c["gv"] * hu)
    h0 = nodrag_depth(c)
    hrow = h[j1 - 1:j2, i1:i2].mean(axis=1)
    vrow = v[j1 - 1:j2, i1:i2].mean(axis=1)
    dsteady = np.abs(h - h1)[j1 - 1:j2, i1:i2].max()
    # 水面 = 河床(make_init.py と同じ式)+ 水深。区間の両端の差から水面勾配
    ws = h[j1 - 1:j2, i1:i2].mean(axis=0) + Z0 - S * (np.arange(i1, i2) + 0.5) * DX
    slope = (ws[0] - ws[-1]) / ((i2 - i1 - 1) * DX)
    qsum = (c["gv"] * hrow * vrow).sum() * DX
    qtot = c["q"] * W * DX
    lay = ", ".join("C_D a %g /m up to %s" % (cda, "infinity" if top is None else "%g m" % top) for cda, top in c["layers"])
    what = ("buildings gv = %g, B = %g m (cd = kk = 1)" % (c["gv"], c["bb"])) if "bb" in c else \
           ("vegetation [%s], f_vegsub = %d, gv = %g" % (lay, c["fsub"], c["gv"]))
    print("%s: %s, q = %g m2/s → theoretical uniform flow h_u = %.4f m, V_u = %.4f m/s"
          " (without the drag: h_0 = %.4f m; drag coefficient R(h_u) = %.5f 1/m)"
          % (cfg, what, c["q"], hu, vu, h0, drag_coef(c, hu)))
    g1 = dsteady < TOL_STEADY
    g2 = abs(slope / S - 1.0) < TOL_SLOPE
    g3 = abs(qsum / qtot - 1.0) < TOL_Q
    hr = np.abs(hrow / hu - 1.0).max()
    vr = np.abs(vrow / vu - 1.0).max()
    g4 = hr < TOL_U and vr < TOL_U
    hbar = hrow.mean()
    frac = (hbar - h0) / (hu - h0)
    g5 = frac > FRAC_DRAG
    print("(1) %-8s steady: max depth difference between the 2 later outputs %.2e m (< %.0e) : %s"
          % (cfg, dsteady, TOL_STEADY, "PASS" if g1 else "FAIL"))
    print("(2) %-8s water-surface slope %.5f (S = %.5f, ±%.0f%%) : %s" % (cfg, slope, S, 100 * TOL_SLOPE, "PASS" if g2 else "FAIL"))
    print("(3) %-8s cross-section discharge Σ gv V h dy / Q = %.5f (±%.0e) : %s"
          % (cfg, qsum / qtot, TOL_Q, "PASS" if g3 else "FAIL"))
    print("(4) %-8s matches the theoretical uniform flow: h/h_u = %.5f, V/V_u = %.5f (max difference per row %.5f, %.5f,"
          " tol %.3f) : %s" % (cfg, hbar / hu, vrow.mean() / vu, hr, vr, TOL_U, "PASS" if g4 else "FAIL"))
    print("(5) %-8s the drag acts: (h − h_0)/(h_u − h_0) = %.3f (> %.1f; h/h_0 = %.3f, h_u/h_0 = %.3f) : %s"
          % (cfg, frac, FRAC_DRAG, hbar / h0, hu / h0, "PASS" if g5 else "FAIL"))
    return g1 and g2 and g3 and g4 and g5


def check_house():
    j1, j2 = rows()
    i1, i2 = int(X1 / DX), int(X2 / DX)
    dmax = 0.0
    for name in ("H", "V"):
        a = load("house", name, OUT_U[1])[j1 - 1:j2, i1:i2]
        b = load(HOUSE_OF, name, OUT_U[1])[j1 - 1:j2, i1:i2]
        dmax = max(dmax, float(np.abs(a / b - 1.0).max()))
    g6 = dmax < TOL_HOUSE
    print("(6) house    the building drag with gv = 1 − φ and B = φ/a gives the same flow as %s:"
          " max relative difference of h and V %.2e (< %.0e) : %s" % (HOUSE_OF, dmax, TOL_HOUSE, "PASS" if g6 else "FAIL"))
    return g6


def check_belt(cfg, dx):
    nx, ny, b1, b2 = belt_grid(dx)
    h1, h, v = load(cfg, "H", OUT_B[0]), load(cfg, "H", OUT_B[1]), load(cfg, "V", OUT_B[1])
    hrow = h[b1 - 1:b2].mean(axis=0)              # 列(x)ごとの水路の行の平均
    h1row = h1[b1 - 1:b2].mean(axis=0)
    qcol = (h[b1 - 1:b2] * v[b1 - 1:b2]).sum(axis=0) * dx
    xc = (np.arange(nx) + 0.5) * dx
    iu, idn = int(XU / dx), int(XD / dx) - 1       # 0 始まりの列: 中心 ≥ XU、XD のすぐ上流
    ia = int(BELT_X[0] / dx) - 1                   # 樹林帯のすぐ上流の列
    sel = slice(iu, idn + 1)
    dsteady = float(np.abs(hrow - h1row)[sel].max())
    selq = slice(int(XQ / dx), idn + 1)
    qdev = float(np.abs(qcol[selq] / (Q_B * WB) - 1.0).max())
    qdev_all = float(np.abs(qcol[sel] / (Q_B * WB) - 1.0).max())
    h_d = float(hrow[idn])
    xs = [float(x) for x in xc[sel]]
    h1d = np.array(gvf_profile(h_d, float(xc[idn]), xs))
    dh1d = float(h1d[ia - iu] - h_d)
    err = float(np.abs(hrow[sel] - h1d).max()) / dh1d
    dh = float(hrow[ia] - h_d)
    # 参考: 縁の辺の抵抗を内側の辺と同じにしたとき(樹林帯が Δx だけ長いのと同じ)の 1 次元の解
    dh_full = gvf_profile(h_d, float(xc[idn]), [float(xc[ia])], belt=(BELT_X[0] - dx / 2, BELT_X[1] + dx / 2))[0] - h_d
    print("%s: forest belt x = %g–%g m on a %g m grid, %d x %d cells; 1D gradually varied flow from x = %g m (h = %.4f m)"
          % (cfg, BELT_X[0], BELT_X[1], dx, nx, ny, xc[idn], h_d))
    g7 = dsteady < TOL_STEADY
    g8 = qdev < TOL_Q
    g9 = err < TOL_B
    g10 = abs(dh / dh1d - 1.0) < TOL_B
    print("(7) %-8s steady: max depth difference between the 2 later outputs %.2e m (< %.0e) : %s"
          % (cfg, dsteady, TOL_STEADY, "PASS" if g7 else "FAIL"))
    print("(8) %-8s cross-section discharge Σ V h dy / Q below the belt, x = %g–%g m: max deviation %.1e (< %.0e;"
          " over x = %g–%g m with the backwater %.1e) : %s"
          % (cfg, XQ, XD, qdev, TOL_Q, XU, XD, qdev_all, "PASS" if g8 else "FAIL"))
    print("(9) %-8s profile matches the 1D solution: max |h − h_1D| = %.4f m = %.4f of the backwater rise Δh_1D = %.4f m"
          " (< %.2f) : %s" % (cfg, err * dh1d, err, dh1d, TOL_B, "PASS" if g9 else "FAIL"))
    print("(10) %-7s backwater rise across the belt: Δh = %.4f m, Δh/Δh_1D = %.4f (±%.2f; with full drag on the margin"
          " edges the 1D rise would be %.4f m, ratio %.4f) : %s"
          % (cfg, dh, dh / dh1d, TOL_B, dh_full, dh_full / dh1d, "PASS" if g10 else "FAIL"))
    return g7 and g8 and g9 and g10


ok = True
for cfg, c in CONFIGS.items():
    ok = check_uniform(cfg, c) and ok
ok = check_house() and ok
for cfg, dx in BELTS.items():
    ok = check_belt(cfg, dx) and ok
print("=== vegdrag checks %s ===" % ("PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
