#!/usr/bin/env python3
"""test/wqwash の判定(表面の蓄積プールの蓄積と洗い出し、プールの成分 wq_pool_frac。developer.md §206。
Python の標準ライブラリだけ)。

  python3 Check_wqwash.py        result_<構成>/ を判定する(構成は param_<構成>.txt)

読むもの: 分布 B(kg/ha)・C(mg/L)・V(m/s)(float32、北端の行が先頭)と、台帳 wq.csv。条件は make_wqwash.py。
理論(f_k = 成分 k の割合、R = 積算の雨量、I = ∫ max(τ/τc − 1, 0) dt):
  雨滴の項    B = B0 Σ f_k exp(−kr_k R)                        雨の強さの変わり方によらない
  せん断の項  B = B0 Σ f_k exp(−kf_k I)、等流で τ = ρ g h S
  蓄積        B = Bmax − (Bmax − B0) exp(−r t / Bmax)(B0 ≤ Bmax)、上限なしで B = B0 + r t
  沈降の戻り  水柱 S (g/m2) とプール B_k の連立の常微分方程式(ode_settle)

判定:
  (1) 雨滴の項(1 成分)   rain1 の B が、上流端の行を除く全セル・全時刻で、理論と B0 の TOL_B 倍以内で一致
                           (上流端の行は、弱い雨の間に水深が dd の既定 1 mm を下回り、洗い出しが止まる。
                           理論より多く残った量を表示する)
  (2) 雨滴の項(2 成分)   rain の B と、成分ごとの量(wq.csv)が、理論と B0 の TOL_B 倍以内で一致
  (3) 2 回の計算の和       rain の B が raina + rainb と TOL_B 倍以内、濃度の差が最大値の TOL_C 倍以内、
                           南の辺から出た量の差が TOL_L 倍以内
  (4) せん断の項           shear の τ = ρ g n^2 V^2 / h^(1/3) が等流の ρ g h S と TOL_T 倍以内で一致。北の水路で、
                           時刻 T0 の B から逆算した I(T0) を起点に、その後の B が、この τ での理論と B0 の TOL_S 倍以内で
                           一致。限界を超えない南の水路の B は初めの値のまま
  (5) 蓄積                 build・buildlin の B が理論と Bmax の TOL_B 倍以内で一致。上限を超えたセルは変わらない
  (6) 沈降の戻り           settle の S・B_1・B_2 が、常微分方程式の解と初期量の TOL_O 倍以内で一致
  (7) 台帳                 どの構成でも、初めの量 + 入った量 − 出た量 = 残りの量(TOL_M 倍以内)、
                           成分の和 = プールの全量
終了コード: 0 = すべて合格、1 = 不合格がある、2 = 判定する結果が読めない
"""
import array
import csv
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import make_wqwash as M  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TOL_B = 1.0e-6
TOL_C = 0.02
TOL_L = 1.0e-4
TOL_T = 0.04
TOL_S = 1.0e-6
TOL_O = 1.0e-3
TOL_M = 1.0e-6

_ok = True


def judge(good, text):
    global _ok
    _ok = _ok and good
    print(("  ok   " if good else "  FAIL ") + text)
    return good


def grid(case, name, k, nx, ny):
    """result_<case>/<name><k>.bil の行のリスト(北端の行が先頭)。"""
    a = array.array("f")
    with open(os.path.join(HERE, "result_" + case, "%s%04d.bil" % (name, k)), "rb") as f:
        a.fromfile(f, nx * ny)
    if sys.byteorder != "little":
        a.byteswap()
    return [a[j * nx:(j + 1) * nx] for j in range(ny)]


def ledger(case):
    """result_<case>/wq.csv: 列名 → 値のリスト。"""
    with open(os.path.join(HERE, "result_" + case, "wq.csv")) as f:
        rows = list(csv.reader(f))
    return {n: [float(r[i]) for r in rows[1:]] for i, n in enumerate(rows[0])}


def mix(coef, x, frac=M.FRAC):
    """成分の和 Σ f_k exp(−c_k x)。"""
    return sum(f * math.exp(-c * x) for f, c in zip(frac, coef))


# ----------------------------------------------------------------------
def check_rain(case, frac, coef, skip=0):
    """skip: 判定から外す上流端の行の数。"""
    c = M.RAIN
    nx, ny = c["nx"], c["ny"]
    b0 = M.zones(nx, M.ZONES)
    top = max(b0)
    worst, last, more = 0.0, 0.0, 0.0
    n = round(c["tt"] / c["dt_file"])
    for k in range(1, n + 1):
        last = mix(coef, M.rain_depth(c["p"], k * c["dt_file"], c["dt"]), frac)
        b = grid(case, "B", k, nx, ny)
        d = [[(b[j][i] - b0[i] * last) / top for i in range(nx)] for j in range(ny)]
        worst = max(worst, max(abs(e) for row in d[skip:] for e in row))
        more = max([more] + [e for row in d[:skip] for e in row])
    where = "every cell" if not skip else "every cell but the top row"
    judge(worst <= TOL_B, "%-10spool = B0 * sum of f exp(-kr R) in %s at %d times (largest difference %.1e of B0, "
          "at most %.0e; %.3f of B0 left at the end)" % (case + ":", where, n, worst, TOL_B, last))
    if skip:
        print("       %s: the top row, shallower than dd = 1 mm in the weak rain, keeps up to %.3f of B0 more" % (case, more))


def check_rain_parts():
    c = M.RAIN
    d = ledger("rain")
    worst = 0.0
    for m, t in enumerate(d["time_s"]):
        r = M.rain_depth(c["p"], t, c["dt"])
        for k, kr in enumerate(c["kr"]):
            q = d["mass_pool%d_g" % (k + 1)]
            worst = max(worst, abs(q[m] / q[0] - math.exp(-kr * r)))
    judge(worst <= TOL_B, "rain:     each component of the ledger = exp(-kr R) of its start at %d times (largest difference %.1e, at most %.0e)"
          % (len(d["time_s"]), worst, TOL_B))


def check_sum():
    c = M.RAIN
    nx, ny = c["nx"], c["ny"]
    eb = ec = 0.0
    n = round(c["tt"] / c["dt_file"])
    for k in range(1, n + 1):
        for name in "BC":
            g, a, b = (grid(q, name, k, nx, ny) for q in ("rain", "raina", "rainb"))
            top = max(M.ZONES) if name == "B" else max(max(r) for r in g)
            e = max(abs(g[j][i] - a[j][i] - b[j][i]) for j in range(ny) for i in range(nx)) / top
            if name == "B":
                eb = max(eb, e)
            else:
                ec = max(ec, e)
    out = [ledger(q)["out_edge_g"][-1] for q in ("rain", "raina", "rainb")]
    el = abs(out[0] / (out[1] + out[2]) - 1.0)
    judge(eb <= TOL_B, "rain:     pool = raina + rainb (largest difference %.1e of B0, at most %.0e)" % (eb, TOL_B))
    judge(ec <= TOL_C, "rain:     concentration = raina + rainb (largest difference %.1e of the maximum, at most %.0e)" % (ec, TOL_C))
    judge(el <= TOL_L, "rain:     mass out of the south edge = raina + rainb (relative difference %.1e, at most %.0e)" % (el, TOL_L))


# ----------------------------------------------------------------------
def invert(coef, y):
    """Σ f_k exp(−c_k x) = y となる x(単調なので二分法)。"""
    lo, hi = 0.0, 1.0
    while mix(coef, hi) > y:
        hi *= 2.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if mix(coef, mid) > y else (lo, mid)
    return 0.5 * (lo + hi)


def check_shear():
    c = M.SHEAR
    nx, ny = c["nx"], c["ny"]
    k0, k1 = round(c["t0"] / 300.0), round(c["tt"] / 300.0)
    b0 = M.shear_cols(c)
    cols = [i for i in range(nx) if b0[i] > 0.0]
    b = {k: grid("shear", "B", k, nx, ny) for k in range(k0, k1 + 1)}
    v, h = grid("shear", "V", k1, nx, ny), grid("shear", "H", k1, nx, ny)
    (n0, n1), (s0, s1) = c["rows"]
    x = [1000.0 * c["gg"] * hq * c["slope"] / c["tauc"] for hq in c["h"]]                 # 等流の τ/τc

    def ratio(j, i):                                                                      # 計算の τ/τc
        return 1000.0 * c["gg"] * c["rn"] ** 2 * v[j][i] ** 2 / h[j][i] ** (1.0 / 3.0) / c["tauc"]

    et = max(abs(ratio(j, i) / x[q] - 1.0) for q, rows in enumerate(c["rows"]) for j in range(*rows) for i in cols)
    judge(et <= TOL_T, "shear:    stress = rho g h S of uniform flow, %.2f and %.2f x critical (largest difference %.1e, at most %.0e)"
          % (x[0], x[1], et, TOL_T))
    worst = 0.0
    for j in range(n0, n1):
        for i in cols:
            i0 = invert(c["kf"], b[k0][j][i] / b0[i])
            for k in range(k0 + 1, k1 + 1):
                want = mix(c["kf"], i0 + (ratio(j, i) - 1.0) * 300.0 * (k - k0))
                worst = max(worst, abs(b[k][j][i] / b0[i] - want))
    left = b[k1][n0][cols[0]] / b0[cols[0]]
    judge(worst <= TOL_S, "shear:    pool of the north channel = sum of f exp(-kf I) at %d times (largest difference %.1e of B0, "
          "at most %.0e; %.2f of B0 left at the end)" % (k1 - k0, worst, TOL_S, left))
    same = max(abs(b[k][j][i] - b0[i]) for k in b for j in range(s0, s1) for i in range(nx)) / max(b0)
    judge(same <= TOL_B, "shear:    pool of the south channel, below critical, stays at its start (largest difference %.1e of B0)" % same)


# ----------------------------------------------------------------------
def check_build(case, rates, bmax):
    c = M.BUILD
    nx, ny = c["nx"], c["ny"]
    b0 = M.zones(nx, c["b0"])
    worst, over = 0.0, 0.0
    for k in range(1, c["nfile"] + 1):
        t = k * c["day_file"]
        b = grid(case, "B", k, nx, ny)
        for j in range(ny):
            r = rates[len(rates) * j // ny]
            for i in range(nx):
                if bmax and b0[i] > bmax:
                    over = max(over, abs(b[j][i] - b0[i]) / bmax)
                else:
                    want = bmax - (bmax - b0[i]) * math.exp(-r * t / bmax) if bmax else b0[i] + r * t
                    worst = max(worst, abs(b[j][i] - want) / c["bmax"])
    form = "Bmax - (Bmax - B0) exp(-r t / Bmax)" if bmax else "B0 + r t"
    judge(worst <= TOL_B, "%-10spool = %s at %d times (largest difference %.1e of Bmax, at most %.0e)"
          % (case + ":", form, c["nfile"], worst, TOL_B))
    if bmax:
        judge(over <= TOL_B, "%-10scells that start above Bmax stay at their start (largest difference %.1e of Bmax)" % (case + ":", over))


# ----------------------------------------------------------------------
def ode_settle(times, n=2):
    """settle の理論: 水柱 S・プール B_1・B_2 (g/m2) を、4 次のルンゲ・クッタ法で解く(刻みは dt / n)。"""
    c = M.SETTLE
    vs, dk = c["vs"] / 86400.0, math.log(2.0) / (c["thalf"] * 86400.0)
    y = [c["c0"] * c["h"], 0.0, 0.0]
    step = c["dt"] / n

    def rhs(t, y, p):
        w = vs / (c["h"] + M.rain_depth(c["p"], t, c["dt"])) * y[0]
        lam = [kr * p for kr in c["kr"]]
        return ([-w - dk * y[0] + lam[0] * y[1] + lam[1] * y[2]]
                + [f * w - (dk + q) * b for f, q, b in zip(M.FRAC, lam, y[1:])])

    out, m = {}, 0
    want = {round(t / step) for t in times}
    while True:
        if m in want:
            out[m * step] = list(y)
        if m >= max(want):
            return [out[round(t / step) * step] for t in times]
        t = m * step
        p = M.rate_at(c["p"], (m // n + 1) * c["dt"])      # このステップの間の雨の強さ
        k1 = rhs(t, y, p)
        k2 = rhs(t + step / 2, [a + step / 2 * b for a, b in zip(y, k1)], p)
        k3 = rhs(t + step / 2, [a + step / 2 * b for a, b in zip(y, k2)], p)
        k4 = rhs(t + step, [a + step * b for a, b in zip(y, k3)], p)
        y = [a + step / 6 * (q1 + 2 * q2 + 2 * q3 + q4) for a, q1, q2, q3, q4 in zip(y, k1, k2, k3, k4)]
        m += 1


def check_settle():
    c = M.SETTLE
    area = c["nx"] * c["ny"] * c["dx"] ** 2
    d = ledger("settle")
    m0 = c["c0"] * c["h"]
    ref = ode_settle(d["time_s"])
    worst = [max(abs(q / area - r[k]) / m0 for q, r in zip(d[n], ref))
             for k, n in enumerate(("mass_surface_g", "mass_pool1_g", "mass_pool2_g"))]
    judge(max(worst) <= TOL_O, "settle:   water column and the two components follow the ODEs at %d times (largest differences %s of "
          "the initial mass, at most %.0e)" % (len(ref), ", ".join("%.1e" % e for e in worst), TOL_O))
    half = [m for m, t in enumerate(d["time_s"]) if t == 43200.0][0]
    print("       settle: pool %.3f of the initial mass after 12 h without rain, %.3f after 12 h of rain"
          % (d["mass_pool_g"][half] / (area * m0), d["mass_pool_g"][-1] / (area * m0)))


# ----------------------------------------------------------------------
def check_ledger(cases):
    worst, parts = 0.0, 0.0
    for case in cases:
        d = ledger(case)
        start = d["mass_surface_g"][0] + d["mass_pool_g"][0]
        for m in range(len(d["time_s"])):
            inp = d["in_bldup_g"][m] + d["in_stage_g"][m]
            out = d["out_edge_g"][m] + d["out_stage_g"][m] + d["decay_g"][m]
            now = d["mass_surface_g"][m] + d["mass_pool_g"][m]
            worst = max(worst, abs(start + inp - out - now) / (start + inp))
            if "mass_pool1_g" in d:
                parts = max(parts, abs(d["mass_pool1_g"][m] + d["mass_pool2_g"][m] - d["mass_pool_g"][m]) / start)
    judge(worst <= TOL_M, "ledger:   start + inputs - outputs = what remains in all %d runs (largest difference %.1e, at most %.0e)"
          % (len(cases), worst, TOL_M))
    judge(parts <= TOL_M, "ledger:   sum of the components = pool (largest difference %.1e, at most %.0e)" % (parts, TOL_M))


def main():
    print("=== Check_wqwash: buildup, washoff and the components of the surface pool ===")
    check_rain("rain1", (1.0,), (M.RAIN["kr1"],), skip=1)
    check_rain("rain", M.FRAC, M.RAIN["kr"])
    check_rain_parts()
    check_sum()
    check_shear()
    check_build("build", M.BUILD["rate"], M.BUILD["bmax"])
    check_build("buildlin", (M.BUILD["rate1"],), 0.0)
    check_settle()
    check_ledger(("rain", "rain1", "raina", "rainb", "shear", "build", "buildlin", "settle"))
    return 0 if _ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, EOFError, KeyError, IndexError) as e:
        print("ERROR: cannot read the results (run ./Run.sh first): %s: %s" % (type(e).__name__, e), file=sys.stderr)
        sys.exit(2)
