#!/usr/bin/env python3
# bldgdrag 検定(developer.md §107)
#   result_{shallow,deep,dense} の出力 H, V(x = X1〜X2)を読み、構成ごとに
#     (1) 定常: 後半の 2 時刻(shallow は 45 分・90 分、deep・dense は 60 分・120 分)の水深の差が TOL_STEADY 以内
#     (2) 等流: 水面勾配が河床勾配 S に ±2 % で一致
#     (3) 質量収支: 行ごとの gv·V·h の和(断面流量)が Q に 1e-3 で一致
#     (4) 家屋の抗力を含む等流の理論値に一致: 水深 h/h_u と流速 V/V_u が全行で 1 ± TOL_U
#         (h_u は gv g S = [gv g n²/h^{4/3} + (kk·cd/2)(1 − gv)/B] V²、q = gv V h の解。V は空隙の中の
#          流速で、辺の流量に空隙率が掛かる。developer.md §148)
#     (5) 家屋の抗力が効いている: 等流水深 h が、抗力を入れない(空隙率だけの)等流水深 h_0 より、
#         理論の増分 h_u − h_0 の半分以上深い((h − h_0)/(h_u − h_0) > FRAC_DRAG。抗力がなければ 0)。
#         h_0 = (q n/(gv √S))^{3/5} は家屋のない水路のマニングの水深の gv^{-3/5} 倍(developer.md §107.2)
#   を判定する。抗力の係数に水深を掛けた式(developer.md §107 で直した誤り)では、深い構成の水深が
#   理論値の 2 倍を超えるので (4) で検出される
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_init import NX, NY, DX, S, N, G, W, X1, X2, Z0, CONFIGS, rows, uniform_depth, nodrag_depth, drag_coef

TOL_STEADY, TOL_SLOPE, TOL_Q, TOL_U = 1.0e-3, 0.02, 1.0e-3, 0.005
FRAC_DRAG = 0.5     # (5) の下限: 抗力による水深の増分の、理論の増分に対する割合


def load(rdir, name, k):
    return [[float(v) for v in line.split()] for line in open("%s/%s%04d.txt" % (rdir, name, k))]


def section(cfg):
    rdir = "result_%s" % cfg
    h1 = load(rdir, "H", 1); h = load(rdir, "H", 2); v = load(rdir, "V", 2)
    j1, j2 = rows()
    i1, i2 = int(X1 / DX), int(X2 / DX)
    hrow = [sum(h[j - 1][i1:i2]) / (i2 - i1) for j in range(j1, j2 + 1)]
    vrow = [sum(v[j - 1][i1:i2]) / (i2 - i1) for j in range(j1, j2 + 1)]
    dsteady = max(abs(h[j - 1][i] - h1[j - 1][i]) for j in range(j1, j2 + 1) for i in range(i1, i2))
    # 水面 = 河床(make_init.py と同じ式)+ 水深。区間の両端の差から水面勾配
    ws = [sum(h[j - 1][i] for j in range(j1, j2 + 1)) / W + Z0 - S * (i + 0.5) * DX for i in range(i1, i2)]
    slope = (ws[0] - ws[-1]) / ((i2 - i1 - 1) * DX)
    gv = CONFIGS[cfg]["gv"]
    qsum = sum(gv * hr * vr for hr, vr in zip(hrow, vrow)) * DX
    return hrow, vrow, dsteady, slope, qsum


ok = True
for cfg, c in CONFIGS.items():
    hu = uniform_depth(c); vu = c["q"] / (c["gv"] * hu); h0 = nodrag_depth(c)
    hrow, vrow, dsteady, slope, qsum = section(cfg)
    qtot = c["q"] * W * DX
    print("%s: gv = %g, B = %g m, cd = %g, kk = %g, q = %g m2/s → theoretical uniform flow h_u = %.4f m, V_u = %.4f m/s"
          " (uniform flow without drag, void ratio only: h_0 = %.4f m; drag coefficient %.5f 1/m)"
          % (cfg, c["gv"], c["bb"], c["cd"], c["kk"], c["q"], hu, vu, h0, drag_coef(c)))
    g1 = dsteady < TOL_STEADY
    g2 = abs(slope / S - 1.0) < TOL_SLOPE
    g3 = abs(qsum / qtot - 1.0) < TOL_Q
    hr = max(abs(x / hu - 1.0) for x in hrow); vr = max(abs(x / vu - 1.0) for x in vrow)
    g4 = hr < TOL_U and vr < TOL_U
    print("(1) %-7s steady: max depth difference between the 2 later outputs %.2e m (< %.0e) : %s" % (cfg, dsteady, TOL_STEADY, "PASS" if g1 else "FAIL"))
    print("(2) %-7s water-surface slope %.5f (S = %.5f, ±%.0f%%) : %s" % (cfg, slope, S, 100 * TOL_SLOPE, "PASS" if g2 else "FAIL"))
    print("(3) %-7s cross-section discharge Σ gv V h dy / Q = %.5f (±%.0e) : %s" % (cfg, qsum / qtot, TOL_Q, "PASS" if g3 else "FAIL"))
    print("(4) %-7s matches the theoretical uniform flow: h/h_u = %.4f, V/V_u = %.4f (max difference per row %.4f, %.4f, tol %.3f) : %s"
          % (cfg, sum(hrow) / W / hu, sum(vrow) / W / vu, hr, vr, TOL_U, "PASS" if g4 else "FAIL"))
    hbar = sum(hrow) / W
    frac = (hbar - h0) / (hu - h0)
    g5 = frac > FRAC_DRAG
    print("(5) %-7s building drag acts: (h − h_0)/(h_u − h_0) = %.3f (> %.1f; h/h_0 = %.3f, h_u/h_0 = %.3f) : %s"
          % (cfg, frac, FRAC_DRAG, hbar / h0, hu / h0, "PASS" if g5 else "FAIL"))
    ok = ok and g1 and g2 and g3 and g4 and g5
print("=== bldgdrag checks %s ===" % ("PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
