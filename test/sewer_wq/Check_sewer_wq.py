#!/usr/bin/env python3
"""test/sewer_wq の保存則の判定(項目 2〜4)。標準ライブラリだけを使う(夜間の CI で回る)。

  python3 Check_sewer_wq.py result

  項目 2: 水の総量。Log.txt の全行で S_total = 保持された雨の積算 P_held(雨は dt_prupdate 分ごとに、更新の
          最初のステップの終わりの時刻の強度を保つ。developer.md §82.2)
  項目 3: 物質の台帳。wq.csv の全行で I − R − D − M が 4 列の印字(有効 8 桁)の丸めの和の内側にあり、
          ほかの列はすべて 0(閉領域で、雨の濃度・初期の質量・浸透がない)
  項目 4: 死滅の累積。60 分の D と、1 分ごとの M から台形則で求めた ∫kM dt の比が 1 に合う

雨の時系列・時間刻み・減衰の係数は param.txt から読む(Fig.py と同じ読み方)。
"""
import csv
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOL_S = 1.0e-12          # 項目 2 の許容(m)。Log.txt の S_total の印字(1e-14 m)の 100 倍
TOL_D = 1.0e-3           # 項目 4 の許容(相対)。1 分ごとの台形則の誤差より大きく、k の取り違えより小さい
LEDGER = ("in_gwc_g", "to_gwc_g", "decay_g", "mass_surface_g")   # I, R, D, M


def nml_all(key):
    """param.txt の `key = 値` の値(注釈を除いた全出現)。"""
    out = []
    with open(os.path.join(HERE, "param.txt"), encoding="utf-8") as f:
        for line in f:
            m = re.match(r"\s*%s\s*=\s*(.+)$" % re.escape(key), line.split("!")[0])
            if m:
                out.append(m.group(1).strip())
    return out


def num(key):
    return float(nml_all(key)[0].strip("'\""))


def rain_series():
    """prval(:,k) の (分, mm/h) の並び。"""
    out, k = [], 1
    while True:
        v = nml_all("prval(:,%d)" % k)
        if not v:
            return out
        t, r = (float(s) for s in v[0].split(","))
        out.append((t, r))
        k += 1


def interp(series, x):
    """線形補間(範囲の外は端の値)。"""
    if x <= series[0][0]:
        return series[0][1]
    for (x0, y0), (x1, y1) in zip(series, series[1:]):
        if x <= x1:
            return y0 + (x - x0) / (x1 - x0) * (y1 - y0)
    return series[-1][1]


def p_held(t, series, dt, dtp):
    """保持される雨の積算 (m)。更新(dtp 秒)ごとに、更新の最初のステップの終わりの時刻の強度を保つ。"""
    m = int(math.floor(t / dtp + 1.0e-9))
    rate = [interp(series, (n * dtp + dt) / 60.0) / 1000.0 / 3600.0 for n in range(m + 1)]
    return sum(r * dtp for r in rate[:m]) + rate[m] * (t - m * dtp)


def read_log(resdir):
    out = []
    with open(os.path.join(resdir, "Log.txt")) as f:
        next(f)
        for line in f:
            w = line.split()
            if len(w) < 5:
                continue
            h, mi, s = w[0].split(":")
            out.append((3600.0 * int(h) + 60.0 * int(mi) + float(s), float(w[4])))
    return out


def read_wq(resdir):
    with open(os.path.join(resdir, "wq.csv")) as f:
        rows = list(csv.reader(f))
    names = [s.strip() for s in rows[0]]
    return [{n: float(v) for n, v in zip(names, r)} for r in rows[1:] if r]


def halfq(v):
    """有効 8 桁(es15.7)の印字の丸めの半分。0 は 0。"""
    v = abs(v)
    return 0.5 * 10.0 ** (math.floor(math.log10(v)) - 7) if v > 0.0 else 0.0


def report(label, ok, msg):
    print("  %-4s %s: %s" % ("ok" if ok else "FAIL", label, msg))
    return ok


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: Check_sewer_wq.py <resultdir>")
    resdir = sys.argv[1]
    dt, dtp, k = num("dt"), 60.0 * num("dt_prupdate"), num("wq_k20") / 86400.0
    series = rain_series()

    # 項目 2: 水の総量
    log = read_log(resdir)
    diffs = [(abs(s - p_held(t, series, dt, dtp)), t) for t, s in log]
    worst, tw = max(diffs)
    ok2 = report("(2) water", len(log) > 1 and worst <= TOL_S,
                 "S_total = P_held at %d Log rows (0-%.0f s): max|diff| = %.1e m at %.0f s (tol %.0e m); "
                 "P_held(end) = %.5f mm" % (len(log), log[-1][0], worst, tw, TOL_S,
                                            1000.0 * p_held(log[-1][0], series, dt, dtp)))

    # 項目 3: 台帳の閉合と、ほかの列が 0
    wq = read_wq(resdir)
    ratio, tr, nzero = 0.0, 0.0, []
    for r in wq:
        res = r["in_gwc_g"] - r["to_gwc_g"] - r["decay_g"] - r["mass_surface_g"]
        band = sum(halfq(r[n]) for n in LEDGER)
        if band > 0.0 and abs(res) / band > ratio:
            ratio, tr = abs(res) / band, r["time_s"]
        elif band == 0.0 and res != 0.0:
            ratio, tr = math.inf, r["time_s"]
        nzero += [n for n, v in r.items() if n != "time_s" and n not in LEDGER and v != 0.0 and n not in nzero]
    ok3a = report("(3) ledger", len(wq) > 1 and ratio <= 1.0 + 1.0e-9,
                  "|I - R - D - M| <= sum of the print rounding of the 4 columns at %d rows: max ratio %.3f at %.0f s"
                  % (len(wq), ratio, tr))
    ok3b = report("(3) ledger", not nzero,
                  "the other %d columns are 0 at every row%s"
                  % (len(wq[0]) - 1 - len(LEDGER), "" if not nzero else " (nonzero: %s)" % ", ".join(nzero)))

    # 項目 4: 死滅の累積 D(t_end) と ∫kM dt(台形則)
    integ = sum(0.5 * k * (a["mass_surface_g"] + b["mass_surface_g"]) * (b["time_s"] - a["time_s"])
                for a, b in zip(wq, wq[1:]))
    d_end = wq[-1]["decay_g"]
    rel = abs(d_end / integ - 1.0) if integ > 0.0 else math.inf
    ok4 = report("(4) decay", rel <= TOL_D,
                 "D(%.0f s) = %.7e vs trapezoid of k M = %.7e (k = %.4g /day): ratio %.6f (tol %.0e)"
                 % (wq[-1]["time_s"], d_end, integ, k * 86400.0, d_end / integ if integ > 0.0 else math.nan, TOL_D))

    ok = ok2 and ok3a and ok3b and ok4
    print("=== sewer_wq conservation check %s ===" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
