#!/usr/bin/env python3
"""test/wallflow の判定(仮想壁面を越える流量・流速と壁の長さ。&list_enc の f_wall_length。developer.md §203・§211。
Python の標準ライブラリだけ)。

  python3 Check_wallflow.py        f_wall_length = 1(既定)の結果を判定し、= 0 の同じ量を並べる

読むもの: result_<構成>/ の H・u・v・m・n(float32、北端の行が先頭)と、hold のプローブ。幾何と条件は make_wallflow.py。
壁の長さあたりの流量の比 R は、壁を越えて出た水量 V から求める(L は壁の長さ、q は水位から決まる式の単位幅流量):
  R = V / (T L q)
理論値は、壁と格子の軸の角度 θ(0〜45°)と、斜めの辺の配分 r(p_diagratio。既定 2 − √2)で決まる:
  R0 = cosθ + (1 − r) sinθ

判定(f_wall_length = 1):
  (1) 越流            正方形のセルの全区画(川の幅・壁の種類・向きによらず)で |R/R0 − 1| ≤ TOL_R。r = 0(4 近傍)と、
                      川・海の水位の方が高い逆止弁の壁も
  (2) 端              1・2・3 行だけの壁(計算領域の端で終わる)で |R − 1| ≤ TOL_R
  (3) 長方形のセル    軸に沿う壁(2 つの向き)で |R − 1| ≤ TOL_R、斜めの壁で RC_LO ≤ R ≤ RC_HI
  (4) 破堤口          n サイトの開口の長さを nΔ/(cosθ + sinθ) として、0°・45° で |R − 1| ≤ TOL_R、26.6° で
                      GP_LO ≤ R ≤ GP_HI。長方形のセルでは 0° だけを見る
  (5) 漏れ            角でつながる 1 セル幅の川の、高い堤防の対岸に出た水が 0
  (6) 沈んだ壁        水位差の増減が 1 ステップごとに反転する割合 ≤ REV_HI、2 ステップ目から後の水位差の最大 ≤ D_HI
  (7) 逆止弁          陸から出た水量が、壁のない同じ地形の量の 1 ± TOL_FL 倍
  (8) 強制排水        陸の水深の限界流に対する R が |R/R0 − 1| ≤ TOL_R
  (9) 流速            壁に接する陸のセルで、単位幅流量 ÷ 流速が越流水深 h1 の 1 ± TOL_R 倍(壁の端・角でつながる川・
                      長方形のセル・逆止弁を含む)。軸に沿う壁では、壁に直角な流速が q/(2 h1) の 1 ± TOL_R 倍
                      (畦畔は、区画の角を除いた 18 行)
  (12) 型 3 の辺      壁が側方 Neumann の辺を横切る計算(南北の辺・東西の辺・f_wall_length = 0)。水位が天端より低い
                      区画で、壁の向こうの水がちょうど 0。越流する区画で、辺に接する行を含む全部の行の R が 1 ± TOL_R
                      (= 0 では見ない)で、水深・流速・単位幅流量が真ん中の行と TOL_ROW 以内で同じ。壁で囲んだ水路の
                      水深と流速が、壁のない区画と TOL_FH・TOL_FV 以内で同じ
                      ((11) 再開 は restart_check.sh)
f_wall_length = 0 の記録(判定が違いを見分けることの確認):
  (10) 幅の広い川の堤防の R ≥ O_W、海岸堤防の R ≥ O_S、1 サイトの破堤口の R ≥ O_G、26.6° の漏れ ≥ O_L、反転の割合 ≥ O_R、
      海岸堤防の逆止弁の比 ≥ O_F
終了コード: 0 = すべて合格、1 = 不合格がある、2 = 判定する結果が読めない
"""
import array
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import make_wallflow as M  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
R_DEF = 2.0 - math.sqrt(2.0)  # 斜めの辺の配分 p_diagratio の既定(8 方向の幅が等しい)
T_OVER = 0.02                 # over・drain_pump の計算の長さ (s)。param_*.txt の tt と対
DY_RECT = 15.0                # over_rect の行の向きの格子幅 (m)
TOL_R = 0.01
RC_LO, RC_HI = 0.99, 1.25
GP_LO, GP_HI = 0.98, 1.16
REV_HI, D_HI = 0.2, 0.1       # D_HI は m
TOL_FL = 0.01
K_REV = 80                    # 反転の割合を数え始めるステップ
U_MIN = 1.0e-3                # 流速を判定するセルの流速の下限 (m/s)。壁の辺がどれも閉じている(幅のない)セルを除く
TOL_ROW = 1.0e-6              # 辺に接する行と内側の行の差 (m, m/s, m²/s)
TOL_FH, TOL_FV = 0.01, 0.02   # 水路と壁のない区画の差 (m, m/s)
O_W, O_S, O_G, O_L, O_R, O_F = 1.15, 1.7, 1.7, 0.2, 0.9, 1.4


def grid(name, nx, ny, var="H"):
    """result_<name>/<var>9998.bil(終了時)の行のリスト(北端の行が先頭)。"""
    path = os.path.join(HERE, "result_" + name, var + "9998.bil")
    a = array.array("f")
    with open(path, "rb") as f:
        a.fromfile(f, nx * ny)
    if sys.byteorder != "little":
        a.byteswap()
    return [a[j * nx:(j + 1) * nx] for j in range(ny)]


def r0(t, r=R_DEF, c=1.0):
    """理論値。c = 壁に沿う向きと直角な向きの格子幅の比(正方形で 1)。"""
    th = math.atan(t[0] / t[1] * c)
    return math.cos(th) + (1.0 - r) * math.sin(th)


def land(p, H, rows):
    """行 rows の、陸(水のない側)のセルの水深の合計。"""
    s = 0.0
    for a in rows:
        for c in range(p.nc):
            if not p.water(a, c):
                i, j = p.cell(a, c)
                s += H[j][i]
    return s


def over_ratio(p, H, dy=M.DX):
    """over の区画の R。ends と gap は値の一覧。"""
    dx, cell = M.DX, M.DX * dy
    al, ac = (dx, dy) if p.turn else (dy, dx)        # 壁に沿う向き・またぐ向きの格子幅
    if p.kind == "ends":
        out, s = [], 0
        for n in M.STRIPS:
            out.append(land(p, H, range(s, s + n)) * cell / (T_OVER * n * al * M.honma(M.H1)))
            s += n + 1
        return out
    if p.kind == "gap":
        th, out = math.atan(p.t[0] / p.t[1]), []
        for n, s in M.gap_sites(p):
            mid = sum(w[0] + q[0] for w, q in s) / 2.0 / n
            v = land(p, H, [a for a in range(p.na) if abs(a - mid) <= 3.6]) * cell
            out.append(v / (T_OVER * n * al / (math.cos(th) + math.sin(th)) * M.honma(M.H1)))
        return out
    n = M.W1 - M.W0
    L = n * math.hypot(al, p.t[0] / p.t[1] * ac) * (2 if p.kind in ("one8", "one4") else 1)
    q = M.honma(M.H1_PD if p.kind == "ridge" else M.H1)
    return land(p, H, range(M.W0, M.W1)) * cell / (T_OVER * L * q)


def over(name, dy=M.DX):
    H = grid(name, M.NX_OVER, M.NY)
    return [(p, over_ratio(p, H, dy)) for p in M.OVER]


def wall_velocity(name, dy=M.DX):
    """壁に接する陸のセルの流速。(単位幅流量 ÷ 流速 ÷ 越流水深 の一覧, 軸に沿う壁の、直角な流速 ÷ 理論値 の一覧)"""
    F = {v: grid(name, M.NX_OVER, M.NY, v) for v in "uvmn"}
    depth, normal = [], []
    for p in M.OVER:
        if p.kind == "gap":
            continue
        h1 = M.H1_PD if p.kind == "ridge" else M.H1
        for a in range(p.na):
            for c in range(p.nc):
                if not p.on(a) or p.water(a, c):
                    continue
                if not any(0 <= a + da < p.na and 0 <= c + dc < p.nc and p.on(a + da) and p.water(a + da, c + dc)
                           for da in (-1, 0, 1) for dc in (-1, 0, 1)):
                    continue
                i, j = p.cell(a, c)
                u, v, m, n = (F[q][j][i] for q in "uvmn")
                if math.hypot(u, v) < U_MIN:
                    continue
                depth.append(math.hypot(m, n) / math.hypot(u, v) / h1)
                if p.t[0] == 0 and (p.kind != "ridge" or M.W0 <= a < M.W1):    # 畦畔は区画の角の行を除く
                    normal.append(abs(v if p.turn else u) / (M.honma(h1) / h1 / 2.0))
    return depth, normal


def leak(name):
    """対岸に出た水量 ÷ ためた水量。{tan θ の組: 値}"""
    H, out = grid(name, M.NX_HOLD, M.N_HOLD), {}
    for p in M.HOLD:
        if p.kind != "leak":
            continue
        far = near = 0.0
        for a in range(p.na):
            w = M.MARGIN + M.shift(p.t, a)
            for c in range(p.nc):
                if c != w:
                    i, j = p.cell(a, c)
                    far += H[j][i] if c > w else 0.0
                    near += M.H_LEAK if c < w else 0.0
        out[p.t] = far / near
    return out


def gap_series(name):
    """沈んだ海岸堤防の両側の水位の差(海 − 陸)の時系列 [m]。1 ステップごと。"""
    eta = []
    for k in (1, 2):
        with open(os.path.join(HERE, "result_" + name, "probes", "probe%04d.csv" % k)) as f:
            eta.append([sum(float(x) for x in s.split(",")[2:4]) for s in f if not s.startswith("#")])
    return [a - b for a, b in zip(*eta)]


def reversing(d):
    """増減が 1 ステップごとに反転する割合(K_REV ステップ目から)。"""
    e = [b - a for a, b in zip(d, d[1:])][K_REV:]
    return sum(1 for a, b in zip(e, e[1:]) if a * b < 0.0) / (len(e) - 1)


def drained(name):
    """陸から出た水量 (m³)。{(種類, tan θ の組): 値}。初めの水深は 1 m"""
    H = grid(name, M.NX_DRAIN, M.NY)
    h0, rows = M.E_DRAIN[1] - M.Z_LAND, range(M.W0, M.W1)
    return {(p.kind, p.t): (sum(1 for a in rows for c in range(p.nc) if not p.water(a, c)) * h0 - land(p, H, rows))
            * M.DX**2 for p in M.DRAIN}


def flap(name):
    v = drained(name)
    return {k: x / v[("none", k[1])] for k, x in v.items() if k[0] != "none"}


def pump(name):
    p = {(q.kind, q.t): q for q in M.DRAIN}
    return {k: x / (T_OVER * p[k].length(M.W1 - M.W0) * M.fall(M.E_DRAIN[1] - M.Z_LAND))
            for k, x in drained(name).items() if k[0] != "none"}


def largest(x):
    """絶対値の最大。値がないか、数でない値(NaN)があれば inf(判定が外れる)。"""
    return max((abs(v) if v == v else math.inf for v in x), default=math.inf)


def along(name, nx, var="H"):
    """edge・flow の結果。壁に沿う向きを行に、またぐ向きを列にそろえる(_we は行と列を入れ替えた格子)。"""
    if name.endswith("_we"):
        return [list(r) for r in zip(*grid(name, M.N_EDGE, nx, var))]
    return grid(name, nx, M.N_EDGE, var)


def edges(name):
    """型 3 の辺を横切る壁。(越流する区画の行ごとの R, 真ん中の行との差, 水位が天端より低い区画の陸の水深)の一覧。"""
    F, r, d, dry = {v: along(name, M.NX_EDGE, v) for v in "Huvmn"}, [], [], []
    for p in M.EDGE:
        if p.low:
            dry += [land(p, F["H"], [a]) for a in range(p.na)]
            continue
        L = M.DX * (2 if p.kind == "one8" else 1)
        r += [land(p, F["H"], [a]) * M.DX**2 / (T_OVER * L * M.honma(M.H1)) for a in range(p.na)]
        d += [g[a][p.i0 + c] - g[p.na // 2][p.i0 + c] for g in F.values() for a in range(p.na) for c in range(p.nc)]
    return r, d, dry


def canal(name):
    """型 3 の辺を通る水路の流れ。(種類, 水深の行ごとの一覧, 水路に沿う流速の一覧, 陸の水深の合計)。水路は真ん中の列。"""
    H, V = along(name, M.NX_FLOW), along(name, M.NX_FLOW, "u" if name.endswith("_we") else "v")
    out = []
    for p in M.FLOW:
        w = [p.i0 + c for c in range(p.nc) if p.water(0, c)]
        if p.kind == "open":
            w = [p.i0 + p.nc // 2]
        out.append((p.kind, [[h[i] for i in w] for h in H], [[v[i] for i in w] for v in V], land(p, H, range(p.na))))
    return out


RESULT = []


def judge(no, text, ok):
    RESULT.append(ok)
    print("  %4s %-4s %s" % ("(%d)" % no, "ok" if ok else "FAIL", text))


def deg(t):
    return "%.1f" % math.degrees(math.atan(t[0] / t[1]))


def main():
    try:
        new, old = over("over_wl1"), over("over_wl0")
        r4, rect, fo = over("over_r0"), over("over_rect", DY_RECT), over("over_flap")
        lk = {f: leak("hold_wl%d" % f) for f in (1, 0)}
        sr = {f: gap_series("hold_wl%d" % f) for f in (1, 0)}
        fl = {f: flap("drain_flap_wl%d" % f) for f in (1, 0)}
        pm = pump("drain_pump_wl1")
        ve = {c: wall_velocity(c) for c in ("over_wl1", "over_rect", "over_flap")}
        ed = {c: edges(c) for c in ("edge_ns", "edge_we", "edge_wl0")}
        cn = [canal(c) for c in ("flow_ns", "flow_we")]
    except (OSError, EOFError, ValueError) as e:
        print("Check_wallflow: cannot read the results (run ./Run.sh first): %s" % e, file=sys.stderr)
        return 2

    line = [k for k, (p, _) in enumerate(new) if p.kind not in ("gap", "ends")]
    print("discharge per length of the wall / weir formula (theory = cos + (1 - r) sin)")
    print("  %-6s %5s %5s | %7s %7s %7s | %7s %7s" % ("panel", "angle", "", "theory", "f=1", "f=0", "theory", "4-neigh"))
    for k in line:
        p = new[k][0]
        print("  %-6s %5s %5s | %7.3f %7.3f %7.3f | %7.3f %7.3f"
              % (p.kind, deg(p.t), "turn" if p.turn else "", r0(p.t), new[k][1], old[k][1], r0(p.t, 0.0), r4[k][1]))

    d1 = max(abs(new[k][1] / r0(new[k][0].t) - 1.0) for k in line)
    d2 = max(abs(r4[k][1] / r0(r4[k][0].t, 0.0) - 1.0) for k in line)
    d3 = max(abs(fo[k][1] / r0(fo[k][0].t) - 1.0) for k in line)
    judge(1, "overflow of %d walls: largest difference from the theory %.2f %% (4-neighbour %.2f %%, one-way walls %.2f %%), "
             "limit %.0f %%" % (len(line), 100 * d1, 100 * d2, 100 * d3, 100 * TOL_R), max(d1, d2, d3) <= TOL_R)

    e, e0 = ([x for p, v in q if p.kind == "ends" for x in v] for q in (new, old))
    judge(2, "walls of 1, 2 and 3 rows that end at the edge of the domain: %.3f to %.3f (f=0: %.3f to %.3f)"
          % (min(e), max(e), min(e0), max(e0)), max(abs(x - 1.0) for x in e) <= TOL_R)

    ax = [v for k, (p, v) in enumerate(rect) if k in line and p.t[0] == 0]
    ob = [v for k, (p, v) in enumerate(rect) if k in line and p.t[0] > 0]
    judge(3, "cells of 10 m x 15 m: %.3f to %.3f along the axes, %.3f to %.3f oblique" % (min(ax), max(ax), min(ob), max(ob)),
          max(abs(x - 1.0) for x in ax) <= TOL_R and RC_LO <= min(ob) and max(ob) <= RC_HI)

    g = {p.t: v for p, v in new if p.kind == "gap"}
    g0 = {p.t: v for p, v in old if p.kind == "gap"}
    print("  breach of 1, 2 and 4 sites / weir formula over the opening")
    for t in g:
        print("    %5s deg | f=1 %s | f=0 %s" % (deg(t), " ".join("%.3f" % x for x in g[t]), " ".join("%.3f" % x for x in g0[t])))
    gr = [v for p, v in rect if p.kind == "gap" and p.t[0] == 0][0]
    judge(4, "breaches: within %.0f %% at 0 and 45 degrees, %.3f to %.3f at 26.6 degrees; cells of 10 m x 15 m %.3f to %.3f"
          % (100 * TOL_R, min(g[M.SLOPES[2]]), max(g[M.SLOPES[2]]), min(gr), max(gr)),
          max(abs(x - 1.0) for x in g[M.SLOPES[0]] + g[M.SLOPES[3]] + gr) <= TOL_R
          and GP_LO <= min(g[M.SLOPES[2]]) and max(g[M.SLOPES[2]]) <= GP_HI)

    judge(5, "water across the one-cell river with high levees: %s of the pond (f=0: %s)"
          % (" ".join("%.3f" % lk[1][t] for t in M.SLOPES), " ".join("%.3f" % lk[0][t] for t in M.SLOPES)),
          all(x == 0.0 for x in lk[1].values()))

    rv, dm = {f: reversing(sr[f]) for f in sr}, {f: max(abs(x) for x in sr[f][2:]) for f in sr}
    judge(6, "submerged seawall: share of reversing steps %.2f (f=0: %.2f), largest level difference %.3f m (f=0: %.3f m)"
          % (rv[1], rv[0], dm[1], dm[0]), rv[1] <= REV_HI and dm[1] <= D_HI)

    rng = {(k, f): (min(x for q, x in fl[f].items() if q[0] == k), max(x for q, x in fl[f].items() if q[0] == k))
           for k in ("wide", "sea") for f in (1, 0)}
    judge(7, "one-way wall / no wall: levee %.3f to %.3f (f=0: %.3f to %.3f), seawall %.3f to %.3f (f=0: %.3f to %.3f)"
          % (rng["wide", 1] + rng["wide", 0] + rng["sea", 1] + rng["sea", 0]),
          max(abs(x - 1.0) for x in fl[1].values()) <= TOL_FL)

    d8 = max(abs(x / r0(k[1]) - 1.0) for k, x in pm.items())
    judge(8, "forced drainage: largest difference from the theory %.2f %%" % (100 * d8), d8 <= TOL_R)

    dp, nm = ([x for v in ve.values() for x in v[k]] for k in (0, 1))
    judge(9, "velocity in %d land cells at the walls: discharge / velocity %.3f to %.3f of the overflow depth, "
             "velocity normal to the walls along the axes %.3f to %.3f of the theory"
          % (len(dp), min(dp), max(dp), min(nm), max(nm)), max(abs(x - 1.0) for x in dp + nm) <= TOL_R)

    dry = largest([x for v in ed.values() for x in v[2]] + [q[3] for c in cn for q in c])
    er, er0 = ed["edge_ns"][0] + ed["edge_we"][0], ed["edge_wl0"][0]
    dr = largest(x for v in ed.values() for x in v[1])
    dh, dv = (largest(x - o[0] for c in cn for q in c[:-1] for row, o in zip(q[k], c[-1][k]) for x in row) for k in (1, 2))
    judge(12, "walls across Neumann edges: water behind walls that stand above the water %g m, overflow of every row %.3f to %.3f "
              "(f=0: %.3f to %.3f), rows differ by %.1e at most, canals differ from open water by %.4f m and %.4f m/s at most"
          % (dry, min(er), max(er), min(er0), max(er0), dr, dh, dv),
          dry == 0.0 and largest(x - 1.0 for x in er) <= TOL_R and dr <= TOL_ROW and dh <= TOL_FH and dv <= TOL_FV)

    ow = min(v for k, (p, v) in enumerate(old) if p.kind == "wide")
    os_ = min(v for k, (p, v) in enumerate(old) if p.kind == "sea")
    og, ol, of = min(v[0] for v in g0.values()), lk[0][M.SLOPES[2]], rng["sea", 0][0]
    judge(10, "record of f_wall_length = 0: levee >= %.2f, seawall >= %.2f, one-site breach >= %.2f, leak %.2f, one-way seawall >= %.2f"
          % (ow, os_, og, ol, of),
          ow >= O_W and os_ >= O_S and og >= O_G and ol >= O_L and rv[0] >= O_R and of >= O_F)

    print("Check_wallflow: %s" % ("PASS" if all(RESULT) else "FAIL"))
    return 0 if all(RESULT) else 1


if __name__ == "__main__":
    sys.exit(main())
