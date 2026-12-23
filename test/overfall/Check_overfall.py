#!/usr/bin/env python3
"""test/overfall の判定(格子の段を越える・落ちる流れ。&list_enc の f_overfall。developer.md §201。
Python の標準ライブラリだけ)。

  python3 Check_overfall.py        result_*_ov1(f_overfall = 1)を判定し、result_*_ov0(= 0。既定)の同じ量を並べる

読むもの: result_<構成>/ の H・u・v・n(float32、北端の行が先頭)。幾何と条件は make_overfall.py。
流量の比 C は、与えた単位幅流量 q と、天端から測った上流の全水頭 E の限界流の流量の比(q は水平の幅あたり):
  C = q / (√(8/27) √g E^(3/2)),   E = (水深 − 壁の高さ) + V²/2g(天端の 3 セル手前の池のセル。後半の出力の平均)
D は天端の先の落差、t は天端から測った下流の池の水位

判定(f_overfall = 1):
  (1) 定常            後半の出力の E の変動(最大 − 最小)÷ 平均 ≤ TOL_STD(自由越流と潜り)
  (2) 自由越流        C_LO ≤ C ≤ C_HI(天端 1・3 セル × 落差 0.3〜30Δx、壁 0.5〜30Δx、限界水深 0.02〜0.4Δx の 54 本)。
                      天端が 1 セルで落差が全水頭より小さい水路だけは、上限を C_HI E/D とする(§201.4)
  (3) 向き            逆向きの水路の C が同じ条件の C と TOL_MIR 以内で一致
  (4) 潜り            C_LO S(t/E) ≤ C ≤ C_HI。S は、天端の水深が t に等しく、下流で速度水頭をすべて失うときの C
                      (t/E ≤ 2/3 で 1、超えると (t/E) √(2(1 − t/E)) / √(8/27))。t/E が最も大きい水路で C ≤ S_HI
  (5) 静水            3 本の水路の流速が 0
  (6) 一様な急斜面    水深が f_overfall = 0 と一致(同じ float32)し、マニングの等流水深と TOL_SLP 以内で一致
  (7) 斜めの堤防      堤防の長さあたりの流量の C が OB_LO 以上 OB_HI 以下(0°・26.6°・45°。厚さ 1 セル)
  (8) 凹凸の斜面      平均水深の、f_overfall = 0 との差が TOL_RG0 以下で、3 × 3 に割った格子との差が TOL_RGF 以下
  (9) 急な谷          4 本の谷の水深・流速・流量の全出力が f_overfall = 0 と一致(同じ float32)。どの谷でも、水の WALL_LO
                      以上が側壁のセルにある(側壁へ登る水がなければ、判定の意味がないため)
f_overfall = 0 の記録(判定が違いを見分けることの確認):
  (10) 自由越流の C が、天端 1 セルで O_1 以上になる水路と、壁・落差が高い天端 3 セルの水路で O_3 以下になる
       水路がある
終了コード: 0 = すべて合格、1 = 不合格がある、2 = 判定する結果が読めない
"""
import array
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from make_overfall import (ANGLES, CHANNELS, DROPS, DX, G, HCS, NPOOL, NROW, NX_OB, NX_RG, NX_ST, NX_VL,  # noqa: E402
                           NY_RG, NY_VL, N_OB, OFF_VL, P_OB, QC, R_FN, VALLEYS, WALLS, WD_VL, column, oblique_cell,
                           oblique_kind, oblique_length, valley_cell, valley_floor)

HERE = os.path.dirname(os.path.abspath(__file__))
TOL_STD, TOL_MIR = 0.06, 1.0e-4
C_LO, C_HI = 0.80, 1.12
S_HI = 0.6
TOL_SLP = 0.01
OB_LO, OB_HI = 0.90, 1.15
TOL_RG0, TOL_RGF = 0.05, 0.10
WALL_LO = 0.2
O_1, O_3 = 2.0, 0.5
T_OUT = 40.0                  # oblique の出力の間隔 (s)。param_oblique_*.txt の dt_file と対
K_AVG = (6, 7, 8, 9, 10, 11, 9998)    # steps で平均する出力の番号(300〜600 s)。param_steps_*.txt の dt_file と対
K_VL = (1, 2, 3, 9998)        # valley で比べる出力の番号(20・40・60 s と終了時)。param_valley_*.txt の dt_file と対


def grid(name, var, k, nx, ny):
    """result_<name>/<var><k>.bil の行のリスト(北端の行が先頭)。"""
    path = os.path.join(HERE, "result_" + name, "%s%04d.bil" % (var, k))
    a = array.array("f")
    with open(path, "rb") as f:
        a.fromfile(f, nx * ny)
    if sys.byteorder != "little":
        a.byteswap()
    return [a[j * nx:(j + 1) * nx] for j in range(ny)]


# ---- steps ----
def along(rows, m):
    """水路 m に沿う(上流から下流の順の)値。"""
    v = [rows[j][2 * m] for j in range(NROW)]
    return v if CHANNELS[m]["dir"] > 0 else v[::-1]


def steps(ov):
    """水路ごとの測定値の一覧。"""
    name = "steps_ov%d" % ov
    H = [grid(name, "H", k, NX_ST, NROW) for k in K_AVG]
    Q = [grid(name, "n", k, NX_ST, NROW) for k in K_AVG]
    V = grid(name, "v", 9998, NX_ST, NROW)
    out = []
    for m, c in enumerate(CHANNELS):
        r = dict(c)
        h = along(H[-1], m)
        r.update(h=h, vmax=max(abs(x) for x in along(V, m)))
        q = r["q"] = column(c)[3]
        if c["kind"] in ("free", "sub"):
            hp = [along(x, m)[NPOOL - 4] for x in H]            # 天端の 3 セル手前
            es = [x - c["p"] * DX + (q / x) ** 2 / (2 * G) for x in hp]
            r["E"] = math.fsum(es) / len(es)
            r["C"] = q / (QC * r["E"] ** 1.5)
            r["std"] = (max(es) - min(es)) / r["E"]
            r["osc"] = max(abs(abs(along(x, m)[NPOOL + c["n"] + 2]) / q - 1) for x in Q)   # 縁の先の流量の揺れ
        elif c["kind"] == "slope":
            r["ratio"] = h[NROW - 4] / c["h"]
        out.append(r)
    return out


def submerged(r):
    """天端の水深が下流の水位 t に等しく、下流で速度水頭をすべて失うときの C。r = t/E。"""
    return 1.0 if r <= 2.0 / 3.0 else r * math.sqrt(2.0 * max(1.0 - r, 0.0)) / math.sqrt(8.0 / 27.0)


# ---- oblique ----
def oblique(ov):
    """堤防の向きごとの C(盆地にたまった水量の増え方から)と、2 つの区間の流量の違い。"""
    name = "oblique_ov%d" % ov
    H = [grid(name, "H", k, NX_OB, N_OB) for k in (1, 2, 9998)]
    U, V = (grid(name, v, 9998, NX_OB, N_OB) for v in ("u", "v"))
    out = []
    for m in range(len(ANGLES)):
        kind, ln = oblique_kind(m), oblique_length(m)
        off = m * (N_OB + 1)
        vol = [math.fsum(h[j][off + i] for j in range(N_OB) for i in range(N_OB) if kind[j][i] != "P") * DX * DX
               for h in H]
        es = []
        for j in range(N_OB):
            for i in range(N_OB):
                s, r = oblique_cell(m, i, j)
                if -3.2 * DX < s < -1.8 * DX and abs(r) < 0.3 * ln:
                    es.append(H[2][j][off + i] - P_OB + (U[j][off + i] ** 2 + V[j][off + i] ** 2) / (2 * G))
        e = math.fsum(es) / len(es)
        q1, q2 = (vol[1] - vol[0]) / T_OUT / ln, (vol[2] - vol[1]) / T_OUT / ln
        out.append(dict(angle=ANGLES[m], C=q2 / (QC * e ** 1.5), std=abs(q2 / q1 - 1)))
    return out


# ---- rough ----
def rough(name, r):
    """区間(流れの向きに 20〜85 %)の平均水深。"""
    nx, ny = NX_RG * r, NY_RG * r
    h = grid(name, "H", 9998, nx, ny)
    i0, i1 = int(0.2 * nx), int(0.85 * nx)
    return math.fsum(math.fsum(row[i0:i1]) for row in h) / (ny * (i1 - i0))


# ---- valley ----
def valley(ov):
    """急な谷の全出力 {(変数, 出力の番号): 行のリスト}。"""
    return {(v, k): grid("valley_ov%d" % ov, v, k, NX_VL, NY_VL) for v in ("H", "u", "v", "m", "n") for k in K_VL}


def valley_stat(res, m):
    """谷 m の長さの中央の半分の、谷底の平均水深 (m) と、側壁のセルにある水の割合(終了時)。"""
    h, off = res["H", 9998], OFF_VL[m]
    fl = valley_floor(m)[NY_VL // 4:3 * NY_VL // 4]
    n = 2 * NY_VL if VALLEYS[m][2] == 0 else NY_VL
    vol = {True: 0.0, False: 0.0}
    for j in range(NY_VL):
        for i in range(WD_VL[m]):
            s, r = valley_cell(m, i, j)
            if n / 4 <= s < 3 * n / 4:
                vol[r > 0] += h[j][off + i]
    return math.fsum(h[j][off + i] for i, j in fl) / len(fl), vol[True] / (vol[True] + vol[False])


def table(res, n):
    """自由越流の C の表(行: 条件、列: f_overfall と h_c/Δx)。"""
    def pick(ov, p, d, hc):
        return [r["C"] for r in res[ov] if r["kind"] == "free" and r["dir"] > 0
                and (r["n"], r["p"], r["d"], r["hc"]) == (n, p, d, hc)][0]
    print("  crest %d cell(s)      f_overfall = 0, hc/dx = %s     f_overfall = 1, hc/dx = %s"
          % (n, "  ".join("%4.2f" % (h / DX) for h in HCS), "  ".join("%4.2f" % (h / DX) for h in HCS)))
    for p, d in [(0.5, d) for d in DROPS] + [(p, 1.0) for p in WALLS]:
        print("    P/dx %4.1f D/dx %4.1f                      %s                                %s"
              % (p, d, "  ".join("%4.2f" % pick(0, p, d, h) for h in HCS),
                 "  ".join("%4.2f" % pick(1, p, d, h) for h in HCS)))


def main():
    try:
        st = [steps(0), steps(1)]
        ob = [oblique(0), oblique(1)]
        rg = [rough("rough_ov0", 1), rough("rough_ov1", 1), rough("fine", R_FN)]
        vl = [valley(0), valley(1)]
    except (OSError, EOFError) as e:
        print("Check_overfall: cannot read the results: %s" % e, file=sys.stderr)
        return 2
    ok = True

    def judge(label, good, text):
        nonlocal ok
        ok = ok and good
        print("  %s %s: %s" % ("PASS" if good else "FAIL", label, text))

    print("ratio C of the discharge to the critical flow for the upstream total head")
    table(st, 1)
    table(st, 3)
    free = [r for r in st[1] if r["kind"] == "free"]
    fwd = [r for r in free if r["dir"] > 0]
    flow = [r for r in st[1] if r["kind"] in ("free", "sub")]
    judge("(1) steady", max(r["std"] for r in flow) <= TOL_STD,
          "range of the upstream head over the last 300 s %.4f <= %g (the discharge behind the brink at the outputs "
          "differs from the given one by up to %.2f; f_overfall = 0: %.2f and %.2f)"
          % (max(r["std"] for r in flow), TOL_STD, max(r["osc"] for r in flow),
             max(r["std"] for r in st[0] if r["kind"] in ("free", "sub")),
             max(r["osc"] for r in st[0] if r["kind"] in ("free", "sub"))))

    def loose(r):
        return max(1.0, r["E"] / (r["d"] * DX)) if r["n"] == 1 else 1.0
    f0 = [r["C"] for r in st[0] if r["kind"] == "free" and r["dir"] > 0]
    low = [r for r in fwd if loose(r) > 1.0]
    judge("(2) free overflow", all(C_LO <= r["C"] <= C_HI * loose(r) for r in fwd),
          "C = %.3f-%.3f within %.2f-%.2f in %d channels (%.2f-%.2f with f_overfall = 0); %s in %d channel(s) with a "
          "one-cell crest and a drop of %s times the head"
          % (min(r["C"] for r in fwd), max(r["C"] for r in fwd if loose(r) <= 1.0), C_LO, C_HI, len(fwd) - len(low),
             min(f0), max(f0), " ".join("%.3f" % r["C"] for r in low), len(low),
             " ".join("%.2f" % (r["d"] * DX / r["E"]) for r in low)))
    d = max(abs(r["C"] / [f["C"] for f in fwd if all(f[k] == r[k] for k in ("n", "p", "d", "hc"))][0] - 1)
            for r in free if r["dir"] < 0)
    judge("(3) direction", d <= TOL_MIR, "difference of C between opposite directions %.1e <= %.0e" % (d, TOL_MIR))
    good, txt = True, []
    for n in (1, 3):
        s = [(r["r"] * 1.5 * r["hc"] / r["E"], r["C"]) for r in st[1] if r["kind"] == "sub" and r["n"] == n]
        good = good and all(C_LO * submerged(t) <= x <= C_HI for t, x in s) and max(s)[1] <= S_HI
        txt.append("%d cell(s) %s" % (n, " ".join("%.2f:%.2f(%.2f)" % (t, x, submerged(t)) for t, x in s)))
    judge("(4) submerged", good, "t/E:C(S) %s (%.2f S <= C <= %.2f, C <= %g at the largest t/E)"
          % ("; ".join(txt), C_LO, C_HI, S_HI))
    v = max(r["vmax"] for r in st[1] if r["kind"] == "rest")
    judge("(5) at rest", v == 0.0, "largest speed %.1e = 0" % v)
    sl = [[r for r in x if r["kind"] == "slope"] for x in st]
    same = all(list(a["h"]) == list(b["h"]) for a, b in zip(*sl))
    judge("(6) steep uniform slopes", same and all(abs(r["ratio"] - 1) <= TOL_SLP for r in sl[1]),
          "depth identical to f_overfall = 0: %s, depth / Manning normal depth %.4f-%.4f within 1 +- %g"
          % (same, min(r["ratio"] for r in sl[1]), max(r["ratio"] for r in sl[1]), TOL_SLP))
    judge("(7) oblique levees", all(OB_LO <= r["C"] <= OB_HI for r in ob[1]),
          "C = %s at %s deg within %.2f-%.2f (%s with f_overfall = 0)"
          % (" ".join("%.3f" % r["C"] for r in ob[1]), " ".join("%.1f" % a for a in ANGLES), OB_LO, OB_HI,
             " ".join("%.2f" % r["C"] for r in ob[0])))
    a, b = rg[1] / rg[0] - 1, rg[1] / rg[2] - 1
    judge("(8) bumpy slope", abs(a) <= TOL_RG0 and abs(b) <= TOL_RGF,
          "mean depth %.3f m, %+.3f from f_overfall = 0 (|.| <= %g), %+.3f from the 3 times finer grid (|.| <= %g; "
          "f_overfall = 0: %+.3f)" % (rg[1], a, TOL_RG0, b, TOL_RGF, rg[0] / rg[2] - 1))
    v0, v1 = ([valley_stat(x, m) for m in range(len(VALLEYS))] for x in vl)
    judge("(9) steep valleys", vl[0] == vl[1] and min(w for _, w in v1) >= WALL_LO,
          "depth, velocity and discharge identical to f_overfall = 0: %s (floor depth %s m, %s); share of the water on "
          "the side walls %s >= %g"
          % (vl[0] == vl[1], " ".join("%.2f" % h for h, _ in v1),
             " ".join("%+.1f%%" % (100 * (b[0] / a[0] - 1)) for a, b in zip(v0, v1)),
             " ".join("%.2f" % w for _, w in v1), WALL_LO))
    z = [r for r in st[0] if r["kind"] == "free" and r["dir"] > 0]
    n1, n3 = sum(r["C"] >= O_1 for r in z if r["n"] == 1), sum(r["C"] <= O_3 for r in z if r["n"] == 3)
    judge("(10) f_overfall = 0 (record)", n1 > 0 and n3 > 0,
          "%d of 27 channels with a one-cell crest have C >= %g and %d of 27 with a three-cell crest C <= %g"
          % (n1, O_1, n3, O_3))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
