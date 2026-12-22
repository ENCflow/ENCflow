#!/usr/bin/env python3
"""test/icevap の理論の判定(項目 3・4)。最小入力の run の結果を読む(明示の run とのバイト一致は項目 1)。

  python3 Check_icevap.py ic e result_e   → 項目 3: 固定遮断率の貯留 S = (1 − α) R t
  python3 Check_icevap.py ic f result_f   → 項目 3: 初期損失の貯留 S = max(R t − S_max, 0)
  python3 Check_icevap.py ev result_g     → 項目 4: h0 − S = V_ev/A、全セルが濡れている間の V_ev = E A t、V_ev ≤ E A t

S は Log.txt の S(地表の水の領域平均。小数 14 桁)、V_ev は evap.csv の ev_total_m3(有効 8 桁)。値は既定値
(α = 0.15・S_max = 1.5 mm・E = 3 mm/day。docs/users_guide/forcing_models.md §5)と、param_e・f・g.txt の雨 36 mm/h・
初期水深 0.05 m・面積 800 m²(40 × 20 セル、1 m 格子)。
"""
import csv
import os
import sys

ALPHA, SMAX, EVAP = 0.15, 1.5e-3, 3.0e-3 / 86400.0   # 既定値(—、m、m/s)
RAIN, H0, AREA = 36.0e-3 / 3600.0, 0.05, 800.0        # 雨の強さ(m/s)・構成 g の初期水深(m)・領域の面積(m²)
T_WET = 240.0            # 構成 g で全セルが濡れている記録の最後(s)。セルは 300〜360 s に乾き始める
TOL_S = 1.0e-12          # 項目 3 の許容(m)。Log.txt の S の印字(1e-14 m)の 100 倍
TOL_EV = 1.0e-6          # 項目 4 の許容(相対)。evap.csv の印字(有効 8 桁)の丸めより緩い


def read_log(resdir):
    """Log.txt の (時刻 s, S m) の列。時刻は h:mm:ss.ss。"""
    out = []
    with open(os.path.join(resdir, "Log.txt")) as f:
        next(f)
        for line in f:
            w = line.split()
            if len(w) < 3:
                continue
            h, m, s = w[0].split(":")
            out.append((3600.0 * int(h) + 60.0 * int(m) + float(s), float(w[2])))
    return out


def report(label, ok, msg):
    print("  %-4s %s: %s" % ("ok" if ok else "FAIL", label, msg))
    return ok


def check_ic(tag, resdir):
    rows = read_log(resdir)
    if tag == "e":
        theory = lambda t: (1.0 - ALPHA) * RAIN * t                  # noqa: E731
        what = "S = (1 - alpha) R t"
    else:
        theory = lambda t: max(RAIN * t - SMAX, 0.0)                 # noqa: E731
        what = "S = max(R t - S_max, 0)"
    worst = max(abs(s - theory(t)) for t, s in rows)
    t_end, s_end = rows[-1]
    return report("(3) %s" % tag, len(rows) > 1 and worst <= TOL_S,
                  "%s at %d rows (0-%.0f s): max|S - theory| = %.1e m (tol %.0e m); S(%.0f s) = %.14f m"
                  % (what, len(rows), t_end, worst, TOL_S, t_end, s_end))


def check_ev(resdir):
    rows = [(t, s) for t, s in read_log(resdir) if t > 0.0]
    with open(os.path.join(resdir, "evap.csv")) as f:
        ev = {round(float(r["time_s"]), 6): float(r["ev_total_m3"]) for r in csv.DictReader(f)}
    # (a) 収支: Log.txt の各時刻で h0 − S = V_ev/A
    worst, n = 0.0, 0
    for t, s in rows:
        v = ev.get(round(t, 6))
        if v is None or v <= 0.0:
            return report("(4) g", False, "evap.csv has no positive ev_total_m3 at %.0f s" % t)
        n += 1
        worst = max(worst, abs((H0 - s) - v / AREA) / (v / AREA))
    ok_a = report("(4) g", n > 0 and worst <= TOL_EV,
                  "h0 - S = V_ev/A at %d Log rows (%.0f-%.0f s): max relative difference %.1e (tol %.0e)"
                  % (n, rows[0][0], rows[-1][0], worst, TOL_EV))
    # (b) 全セルが濡れている間(t ≤ T_WET)は V_ev = E A t、(c) いつも V_ev ≤ E A t
    pot = [(t, v, EVAP * AREA * t) for t, v in sorted(ev.items()) if t > 0.0]
    wet = [abs(v - p) / p for t, v, p in pot if t <= T_WET]
    ok_b = report("(4) g", len(wet) > 0 and max(wet) <= TOL_EV,
                  "V_ev = E A t while all cells are wet (%d rows, 60-%.0f s): max relative difference %.1e (tol %.0e)"
                  % (len(wet), T_WET, max(wet) if wet else float("nan"), TOL_EV))
    over = max(v / p for t, v, p in pot)
    t_end, v_end, p_end = pot[-1]
    ok_c = report("(4) g", over <= 1.0 + TOL_EV,
                  "V_ev <= E A t at %d rows: max V_ev/(E A t) = %.7f; %.4f at %.0f s (dry cells do not evaporate)"
                  % (len(pot), over, v_end / p_end, t_end))
    return ok_a and ok_b and ok_c


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "ic" and len(sys.argv) == 4 and sys.argv[2] in ("e", "f"):
        ok = check_ic(sys.argv[2], sys.argv[3])
    elif mode == "ev" and len(sys.argv) == 3:
        ok = check_ev(sys.argv[2])
    else:
        sys.exit("usage: Check_icevap.py ic {e|f} <resultdir> | ev <resultdir>")
    print("=== icevap %s check %s ===" % (" ".join(sys.argv[1:-1]), "PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
