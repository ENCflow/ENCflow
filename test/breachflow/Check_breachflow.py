#!/usr/bin/env python3
"""test/breachflow の判定(全壊した破堤口の流れと土砂。&list_channel_breach の f_br_flow。developer.md §221。
Python の標準ライブラリだけ)。

  python3 Check_breachflow.py      f_br_flow = 1(既定)の結果を判定し、f_br_flow = 0 の同じ量を並べる

読むもの: result_<構成>/ の H・m・u・Z(float32、北端の行が先頭)と fluxes/flux0001.csv。幾何と条件は make_breachflow.py。

判定(f_br_flow = 1):
  (1) 落ちる流れ      流量の係数 C = q / (√(2g) E^(3/2)) が C_LO 以上 C_HI 以下(18 本)。q は与えた単位幅流量、E は破堤口の
                      底(両側の地盤の高い方)から測った、破堤口に接する川のセルの全水頭
  (2) 沈んだ流れ      川の全水頭 − 堤内地の水位が、理論値から TOL_SUB (m) 以内(20 本)。理論値は、壁のない段を越える流れの
                      損失(下流の速度水頭と広がりの損失)と、自由越流の上限で決まる水頭の大きい方
  (3) 定常            (1)・(2) の川の水深の、計算の途中(半分の時刻)と終わりの差が TOL_STD 以下
  (4) 壁がないのと同じ 河床の動く水路を横切る全壊した堤防。堤防を置かない計算との河床の高さの差が、端を除く区間で
                      TOL_PASS (m) 以下(壁の向き 2 × 流れの向き 2)。比べる区間の河床は PASS_MOVE (m) 以上動いている
  (5) 平面の破堤      堤内地へ出た水の総量と終わりの流量が、堤防を地形で表した計算の PL_LO 倍以上 PL_HI 倍以下。
                      破堤口の前後の河床の最も低い所が、堤内地の初めの地盤より PL_DEEP (m) 以上低い
f_br_flow = 0 の記録(判定が違いを見分けることの確認):
  (6) 沈んだ流れの水頭の差が理論値の O_SUB 倍以上の水路があり、平面の破堤で出た水の総量が O_PL 倍以下
運動波(f_govequation = 2。f_br_flow = 1):
  (7) 落ちる流れ      両側の地盤が同じ高さの破堤口の流量の係数が、(1) と同じ範囲(7 本)。定常の条件は (3) と同じ
型 3 の辺まで続く破堤口(拡散波。f_br_flow = 1):
  (8) どの行も同じ    堤防に沿うどの行も真ん中の行と同じで、水深の差が TOL_EH (m)、河床の差が TOL_EZ (m) 以内(堤防の向き 2 ×
                      地盤の高さの差 3)。河床は、どの計算でも EDGE_MOVE (m) 以上動いている
終了コード: 0 = すべて合格、1 = 不合格がある、2 = 判定する結果が読めない
"""
import array
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from make_breachflow import (BR_ROWS, DX, EDGE, FREE, G, KIN, NA_ED, NC_ED, NL, NL_ED, NR, NR_ED, NR_PL, NW_PS, NX_PL,  # noqa: E402
                             NX_PS, NY_PL, NY_PS, PASS, SUB, q_cap, sub_theory)

HERE = os.path.dirname(os.path.abspath(__file__))
C_LO, C_HI = 0.32, 0.352
TOL_SUB = 0.03                # (m)
TOL_STD = 0.01                # (m)
TOL_PASS, PASS_MOVE = 0.01, 0.2     # (m)
I_PASS = (8, 31)              # (4) で比べる列の範囲(0 始まり。上流端と下流の池を除く)
PL_LO, PL_HI, PL_DEEP = 0.85, 1.10, 1.0
O_SUB, O_PL = 2.0, 0.6
TOL_EH, TOL_EZ, EDGE_MOVE = 0.005, 0.001, 0.05    # (m)
END = 9998                    # 計算の終わりの出力の番号


def grid(name, var, k, nx, ny):
    """result_<name>/<var><k>.bil の行のリスト(北端の行が先頭)。"""
    a = array.array("f")
    with open(os.path.join(HERE, "result_" + name, "%s%04d.bil" % (var, k)), "rb") as f:
        a.fromfile(f, nx * ny)
    if sys.byteorder != "little":
        a.byteswap()
    return [a[j * nx:(j + 1) * nx] for j in range(ny)]


def river(name, cases):
    """1 セル幅の水路の、破堤口に接する川のセルの水深(終わり・途中)と流量の一覧。"""
    nx, ny = NR + NL, 2 * len(cases) - 1
    h, h1, m = grid(name, "H", END, nx, ny), grid(name, "H", 1, nx, ny), grid(name, "m", END, nx, ny)
    return [(h[2 * c][NR - 1], h1[2 * c][NR - 1], m[2 * c][NR - 1]) for c in range(len(cases))]


def free(name, cases):
    """落ちる流れの水路ごとの (流量の係数 C, 水深の変わり方)。cases は (堤内地の地盤 − 川底 p, 全水頭 e) の並び。"""
    out = []
    for (p, e), (h, h1, _) in zip(cases, river(name, cases)):
        q = q_cap(e)
        head = h - p - max(-p, 0.0) + (q / h) ** 2 / (2.0 * G)
        out.append((q / (math.sqrt(2.0 * G) * head ** 1.5), abs(h - h1)))
    return out


def sub(f):
    """沈んだ流れの水路ごとの (川の全水頭 − 堤内地の水位, 理論値, 水深の変わり方)。"""
    out = []
    for (p, t, q), (h, h1, _) in zip(SUB, river("sub_f%d" % f, SUB)):
        out.append((h - p - max(-p, 0.0) - t + (q / h) ** 2 / (2.0 * G), sub_theory(p, t, q), abs(h - h1)))
    return out


def passing():
    """水路ごとの (堤防の有無による河床の差の最大, 比べた区間の河床の変化の最大)。"""
    z = {w: grid("pass_" + w, "Z", END, NX_PS, NY_PS) for w in ("wall", "none")}
    z0 = grid("pass_none", "Z", 0, NX_PS, NY_PS)
    out = []
    for m in range(len(PASS)):
        cells = [(m * (NW_PS + 1) + j, i) for j in range(NW_PS) for i in range(*I_PASS)]
        out.append((max(abs(z["wall"][j][i] - z["none"][j][i]) for j, i in cells),
                    max(abs(z["none"][j][i] - z0[j][i]) for j, i in cells)))
    return out


def edge(t):
    """型 3 の辺まで続く破堤口の計算 edge_<t> の、地盤の高さの差ごとの (水深の、行の間の差の最大, 河床の同じ量, 河床の変化の最大)。"""
    def rows(var, k):
        a = grid("edge_" + t, var, k, *((NC_ED, NA_ED) if t == "ns" else (NA_ED, NC_ED)))
        return a if t == "ns" else [list(r) for r in zip(*a)]        # どちらも、堤防に直角な断面を 1 行にする
    h, z, z0 = rows("H", END), rows("Z", END), rows("Z", 0)
    out = []
    for c in range(len(EDGE)):
        ks = range(c * (NR_ED + NL_ED + 1), c * (NR_ED + NL_ED + 1) + NR_ED + NL_ED)
        d = [max(abs(q[a][k] - q[NA_ED // 2][k]) for a in range(NA_ED) for k in ks) for q in (h, z)]
        out.append((d[0], d[1], max(abs(z[a][k] - z0[a][k]) for a in range(NA_ED) for k in ks)))
    return out


def outflow(name):
    """堤内地の測線の流量の時系列 [(s, m3/s)]。"""
    with open(os.path.join(HERE, "result_" + name, "fluxes", "flux0001.csv")) as f:
        rows = [[float(x) for x in line.split(",")] for line in f if line.strip() and not line.startswith("#")]
    return [(r[1] * 60.0, abs(r[2])) for r in rows]


def volume(ts):
    return math.fsum(0.5 * (a[1] + b[1]) * (b[0] - a[0]) for a, b in zip(ts, ts[1:]))


def plan(name):
    """平面の破堤の (出た水の総量 m3, 終わりの流量 m3/s, 破堤口の前後の河床の最低の標高 m)。"""
    ts = outflow("plan_" + name)
    z = grid("plan_" + name, "Z", END, NX_PL, NY_PL)
    low = min(z[j][i] for j in BR_ROWS for i in range(NR_PL, NR_PL + 4))
    return volume(ts), ts[-1][1], low


def main():
    ok = True

    def judge(cond, text):
        nonlocal ok
        ok = ok and cond
        print("  %s  %s" % ("PASS" if cond else "FAIL", text))

    try:
        fr, sb, ps = {f: free("free_f%d" % f, FREE) for f in (1, 0)}, {f: sub(f) for f in (1, 0)}, passing()
        kn = free("kin", [(0.0, e) for e in KIN])
        ed = {t: edge(t) for t in ("ns", "we")}
        pl = {n: plan(n) for n in ("levee", "f1", "f0")}
    except (OSError, EOFError) as e:
        print("Check_breachflow: cannot read the results: %s" % e, file=sys.stderr)
        return 2

    print("(1) free overflow: C = q / (sqrt(2g) E^1.5)")
    print("     bed step p (m)  E given (m)   C (f_br_flow = 1)   C (f_br_flow = 0)")
    for (p, e), a, b in zip(FREE, fr[1], fr[0]):
        print("     %10.1f %12.1f %17.3f %19.3f" % (p, e, a[0], b[0]))
    c = [r[0] for r in fr[1]]
    judge(min(c) >= C_LO and max(c) <= C_HI, "(1) free overflow: C %.3f to %.3f (%.3f to %.3f)" % (min(c), max(c), C_LO, C_HI))

    print("(2) submerged flow: river head - land water level (m)")
    print("     bed step p (m)  land depth t (m)  q (m2/s)   theory   f_br_flow = 1   f_br_flow = 0")
    for (p, t, q), a, b in zip(SUB, sb[1], sb[0]):
        print("     %10.1f %14.1f %12.1f %10.3f %12.3f %15.3f" % (p, t, q, a[1], a[0], b[0]))
    d = max(abs(r[0] - r[1]) for r in sb[1])
    judge(d <= TOL_SUB, "(2) submerged flow: largest difference from the theory %.3f m (<= %.3f)" % (d, TOL_SUB))
    d = max([r[1] for r in fr[1]] + [r[2] for r in sb[1]])
    judge(d <= TOL_STD, "(3) steady: change of the river depth over the last half %.4f m (<= %.3f)" % (d, TOL_STD))

    for (wall, dr), (d, mv) in zip(PASS, ps):
        judge(d <= TOL_PASS and mv >= PASS_MOVE,
              "(4) open wall %-7s flow to the %s: bed differs by %.4f m from the run without a levee (<= %.3f; the bed moved by up to %.2f m)"
              % (wall, "land " if dr > 0 else "river", d, TOL_PASS, mv))

    rv = {n: pl[n][0] / pl["levee"][0] for n in ("f1", "f0")}
    rq = {n: pl[n][1] / pl["levee"][1] for n in ("f1", "f0")}
    print("(5) breach along a river (ratio to the levee given as terrain)")
    for n in ("levee", "f1", "f0"):
        print("     %-6s volume %8.0f m3 (%.2f)   final discharge %6.1f m3/s (%.2f)   lowest bed %6.2f m"
              % (n, pl[n][0], pl[n][0] / pl["levee"][0], pl[n][1], pl[n][1] / pl["levee"][1], pl[n][2]))
    judge(PL_LO <= min(rv["f1"], rq["f1"]) and max(rv["f1"], rq["f1"]) <= PL_HI,
          "(5) breach along a river: volume %.2f, final discharge %.2f of the terrain levee (%.2f to %.2f)" % (rv["f1"], rq["f1"], PL_LO, PL_HI))
    judge(pl["f1"][2] <= -PL_DEEP, "(5) the breach is scoured: lowest bed %.2f m (<= %.1f)" % (pl["f1"][2], -PL_DEEP))

    r = max(b[0] / b[1] for b in sb[0])
    judge(r >= O_SUB and rv["f0"] <= O_PL,
          "(6) f_br_flow = 0 differs: submerged head up to %.1f times the theory (>= %.1f), volume %.2f of the terrain levee (<= %.2f)"
          % (r, O_SUB, rv["f0"], O_PL))
    c, d = [r[0] for r in kn], max(r[1] for r in kn)
    judge(min(c) >= C_LO and max(c) <= C_HI and d <= TOL_STD,
          "(7) free overflow with the kinematic wave, equal ground on both sides: C %.3f to %.3f (%.3f to %.3f), change of the river depth %.4f m (<= %.3f)"
          % (min(c), max(c), C_LO, C_HI, d, TOL_STD))
    for t, wall in (("ns", "north-south"), ("we", "east-west")):
        dh, dz, mv = max(r[0] for r in ed[t]), max(r[1] for r in ed[t]), min(r[2] for r in ed[t])
        judge(dh <= TOL_EH and dz <= TOL_EZ and mv >= EDGE_MOVE,
              "(8) breach reaching edges of type 3, %s levee: rows differ by %.4f m in depth (<= %.3f), %.5f m in bed level (<= %.3f; the bed moved by %.2f m or more)"
              % (wall, dh, TOL_EH, dz, TOL_EZ, mv))
    print("breachflow: %s" % ("all checks passed" if ok else "FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
