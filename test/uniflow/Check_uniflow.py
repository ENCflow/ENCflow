#!/usr/bin/env python3
# uniflow 検定(developer.md §84.7)
#   result_w{1,5}_{off,on} の最終出力 H, V(x = 400〜700 m)を読み、
#     (1) 定常・等流: 水面勾配が河床勾配 S に ±2 % で一致(4 構成)
#     (2) 質量収支: 行ごとの V·h の和(断面流量)が Q に 1e-3 で一致(4 構成)
#     (3) f_opening_dynamic = 2 は Manning に一致: 水深 h/h_n と流速 V/V_n が
#         全行で 1 ± TOL_MAN(幅 1・5)
#     (4) 振り替えなし(0)の既知の性質を記録: 幅 1 で h/h_n > 1.2、幅 5 で
#         河岸行 / 内部行の流速比 < 0.9(値は表示。判定は上限の緩い確認のみ)
#     (5) 射流の区間流入(構成 w1_sc。勾配 S_SC、developer.md §89.25): (1)(2) に加えて、
#         流入セルの水深・流速が等流区間の平均と ±TOL_IN で一致(流入面の水深の床が
#         流れの水深を超えない)
#     (6) f_opening_dynamic = 3(塞がりを局所の平面から測る。developer.md §68.41。構成
#         w{1,5}_on3)も (1)(2) と、Manning に全行で 1 ± TOL_MAN で一致(河道の性質を保つ)
#     (7) 仮想壁面に沿う一様な流れ(構成 wall。developer.md §227): 川の堤防・水田の畦畔・海岸堤防で区切った 7 本の帯の
#         全行で、水深が初めの値に、単位幅流量が静止から立ち上がる一様流の解に 1 ± TOL_WALL で一致
#     (8) 壁の向こうに水があってもなくても同じ流れ: 陸のセルの H・m・n が wall と wall_land(陸だけに水)で、川・水田・
#         海側のセルの H・m・n が wall と wall_in(陸以外だけに水)で、全セル・全桁一致
#     (9) f_wall_length = 0(構成 wall_off)の既知の性質を記録: 堤内地の側で堤防に接する行と、陸の側で畦畔に接する行の
#         単位幅流量が 0.9 倍未満
import sys, os, math
from array import array
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_init import NX, NY, DX, S, N, H0, Q_UNIT, X1, X2, rows, S_SC, H_SC
from make_init import WNX, WNY, WDX, WT, WX1, WX2, STRIPS, strip_rows, wall_kind, wall_velocity

TOL_SLOPE, TOL_Q, TOL_MAN, TOL_IN, TOL_WALL = 0.02, 1.0e-3, 0.005, 0.01, 1.0e-3
HN, VN = H0, Q_UNIT / H0


def load(rdir, name, k=3):
    return [[float(v) for v in line.split()] for line in open("%s/%s%04d.txt" % (rdir, name, k))]


def section(W, tag):
    rdir = "result_w%d_%s" % (W, tag)
    h = load(rdir, "H"); v = load(rdir, "V"); z = load(rdir, "Z", 0)
    j1, j2 = rows(W)
    i1, i2 = int(X1 / DX), int(X2 / DX)
    hrow = [sum(h[j - 1][i1:i2]) / (i2 - i1) for j in range(j1, j2 + 1)]
    vrow = [sum(v[j - 1][i1:i2]) / (i2 - i1) for j in range(j1, j2 + 1)]
    ws = [sum(h[j - 1][i] + z[j - 1][i] for j in range(j1, j2 + 1)) / W for i in range(i1, i2)]
    slope = (ws[0] - ws[-1]) / ((i2 - i1 - 1) * DX)
    qsum = sum(hr * vr for hr, vr in zip(hrow, vrow)) * DX
    return hrow, vrow, slope, qsum, h[j1 - 1][0], v[j1 - 1][0]


ok = True
print("Manning: q = %.4f m2/s, h_n = %.3f m, V_n = %.3f m/s" % (Q_UNIT, HN, VN))
for W in (1, 5):
    for tag in ("off", "on"):
        hrow, vrow, slope, qsum, _, _ = section(W, tag)
        g1 = abs(slope / S - 1.0) < TOL_SLOPE
        g2 = abs(qsum / (Q_UNIT * W) - 1.0) < TOL_Q
        print("(1) W=%d %-3s water-surface slope %.5f (S = %.5f, ±%.0f%%) : %s" % (W, tag, slope, S, 100 * TOL_SLOPE, "PASS" if g1 else "FAIL"))
        print("(2) W=%d %-3s cross-section discharge Σ V h dy / Q = %.5f (±%.0e) : %s" % (W, tag, qsum / (Q_UNIT * W), TOL_Q, "PASS" if g2 else "FAIL"))
        ok = ok and g1 and g2
        hr = max(abs(x / HN - 1.0) for x in hrow); vr = max(abs(x / VN - 1.0) for x in vrow)
        if tag == "on":
            g3 = hr < TOL_MAN and vr < TOL_MAN
            print("(3) W=%d on  Manning match: max|h/h_n − 1| = %.4f, max|V/V_n − 1| = %.4f (tol %.3f) : %s" % (W, hr, vr, TOL_MAN, "PASS" if g3 else "FAIL"))
            ok = ok and g3
        else:
            hm = sum(hrow) / len(hrow)
            if W == 1:
                g4 = hm / HN > 1.2
                print("(4) W=1 off known property: h/h_n = %.3f (> 1.2 = too little conveyance of a 1-cell row between walls) : %s" % (hm / HN, "PASS" if g4 else "FAIL"))
            else:
                ratio = vrow[0] / vrow[W // 2]
                g4 = ratio < 0.9
                print("(4) W=5 off known property: velocity ratio bank row / interior row = %.3f (< 0.9), h/h_n = %.3f : %s" % (ratio, hm / HN, "PASS" if g4 else "FAIL"))
            ok = ok and g4
# (5) 射流の区間流入(幅 1、振り替え 2)
hrow, vrow, slope, qsum, h1, v1 = section(1, "sc")
fr = vrow[0] / math.sqrt(9.8 * hrow[0])
g1 = abs(slope / S_SC - 1.0) < TOL_SLOPE
g2 = abs(qsum / Q_UNIT - 1.0) < TOL_Q
g5 = abs(h1 / hrow[0] - 1.0) < TOL_IN and abs(v1 / vrow[0] - 1.0) < TOL_IN
print("(1) W=1 sc  water-surface slope %.5f (S = %.5f, ±%.0f%%) : %s" % (slope, S_SC, 100 * TOL_SLOPE, "PASS" if g1 else "FAIL"))
print("(2) W=1 sc  cross-section discharge Σ V h dy / Q = %.5f (±%.0e) : %s" % (qsum / Q_UNIT, TOL_Q, "PASS" if g2 else "FAIL"))
print("(5) W=1 sc  supercritical segment inflow (Fr = %.2f, h/h_n = %.4f): inflow cell h/h_u = %.4f, V/V_u = %.4f (±%.0f%%) : %s"
      % (fr, hrow[0] / H_SC, h1 / hrow[0], v1 / vrow[0], 100 * TOL_IN, "PASS" if g5 else "FAIL"))
ok = ok and g1 and g2 and g5
# (6) f_opening_dynamic = 3
for W in (1, 5):
    hrow, vrow, slope, qsum, _, _ = section(W, "on3")
    g1 = abs(slope / S - 1.0) < TOL_SLOPE
    g2 = abs(qsum / (Q_UNIT * W) - 1.0) < TOL_Q
    hr = max(abs(x / HN - 1.0) for x in hrow); vr = max(abs(x / VN - 1.0) for x in vrow)
    g6 = hr < TOL_MAN and vr < TOL_MAN
    print("(6) W=%d on3 water-surface slope %.5f, cross-section discharge ratio %.5f, Manning match: max|h/h_n − 1| = %.4f, "
          "max|V/V_n − 1| = %.4f (tol %.3f) : %s" % (W, slope, qsum / (Q_UNIT * W), hr, vr, TOL_MAN,
                                                     "PASS" if g1 and g2 and g6 else "FAIL"))
    ok = ok and g1 and g2 and g6


# (7)〜(9) 仮想壁面に沿う一様な流れ
def bil(tag, name, k=9998):
    """bil(float32。北の行から)を行のリストにする。"""
    a = array("f")
    with open("result_%s/%s%04d.bil" % (tag, name, k), "rb") as f:
        a.frombytes(f.read())
    if sys.byteorder == "big":
        a.byteswap()
    assert len(a) == WNX * WNY
    return [a[j * WNX:(j + 1) * WNX] for j in range(WNY)]


wi1, wi2 = int(WX1 / WDX), int(WX2 / WDX)
fld = {tag: {v: bil(tag, v) for v in ("H", "m", "n")} for tag in ("wall", "wall_land", "wall_in", "wall_off")}
mean = lambda tag, v, j: sum(fld[tag][v][j - 1][wi1:wi2]) / (wi2 - wi1)
where = {"river": "river (levee)", "plot": "paddy plot (ridge)", "sea": "sea side (seawall)"}
g7 = True
for k, (j1, j2) in enumerate(strip_rows()):
    kind, _, _, hs, _ = STRIPS[k]
    q = wall_velocity(k, WT)[1] * hs
    rh = [mean("wall", "H", j) / hs for j in range(j1, j2 + 1)]
    rq = [mean("wall", "m", j) / q for j in range(j1, j2 + 1)]
    cross = max(abs(x) for j in range(j1, j2 + 1) for x in fld["wall"]["n"][j - 1][wi1:wi2]) / q
    good = max(abs(x - 1.0) for x in rh + rq) < TOL_WALL and cross < TOL_WALL
    print("(7) strip %d %-18s rows %2d-%2d: h/h0 %.5f..%.5f, q/q_exact %.5f..%.5f, |q_y|/q %.1e (tol %.0e) : %s"
          % (k + 1, where.get(kind, "land"), j1, j2, min(rh), max(rh), min(rq), max(rq), cross, TOL_WALL, "PASS" if good else "FAIL"))
    g7 = g7 and good
g8 = True
for tag, land in (("wall_land", True), ("wall_in", False)):
    cells = [(i, j) for j in range(1, WNY + 1) for i in range(1, WNX + 1) if (wall_kind(i, j) == "land") == land]
    nd = sum(any(fld[tag][v][j - 1][i - 1] != fld["wall"][v][j - 1][i - 1] for v in ("H", "m", "n")) for i, j in cells)
    print("(8) %-9s cells that differ from 'wall' on the side that holds water in both runs: %d of %d (must be 0) : %s"
          % (tag, nd, len(cells), "PASS" if nd == 0 else "FAIL"))
    g8 = g8 and nd == 0
# 壁に接する陸の行: 帯 1・3 の川に接する行、帯 3・5 の区画に接する行
(a1, a2), _, (c1, c2), _, (e1, e2) = strip_rows()[:5]
off = {name: [mean("wall_off", "m", j) / (wall_velocity(k, WT)[1] * STRIPS[k][3]) for k, j in rowsets]
       for name, rowsets in (("levee", ((0, a2), (2, c1))), ("ridge", ((2, c2), (4, e1))))}
g9 = max(off["levee"] + off["ridge"]) < 0.9
print("(9) f_wall_length = 0, known property: q/q_exact of the land rows beside the levee %.3f, %.3f and beside the ridge %.3f, %.3f (< 0.9) : %s"
      % (*off["levee"], *off["ridge"], "PASS" if g9 else "FAIL"))
ok = ok and g7 and g8 and g9
print("=== uniflow checks %s ===" % ("PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
