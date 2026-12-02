#!/usr/bin/env python3
# =====================================================================
# crossing: reference 非依存の検定(川の立体交差をカルバートでつなぐ表し方。developer.md §161)
#   python3 Check_crossing.py [case ...](既定 dem bank touch nowall。結果は result_<case>/)
#
#   dem・bank(2 本の川を河道でない行で仕切ったもの)で、次を確かめる。
#   (1) 偽結合がない: 川 X(交差点を占める川。初期水深 2 m の静水)の全セルの水深が、
#       すべての分布 H(f12.4 の印字)で 2.0000 m のまま
#   (2) 流量則: 流量の台帳の各行の目標流量 Qtarget が、同じ行の代表セルの水位 ref_in・ref_out から
#       求めた本間の式(自由 0.35、潜り 0.91。断面高 5 m には届かない)と均衡上限
#       0.5 A_h |Δη| / Δt(A_h = A_in A_out / (A_in + A_out) = 150 m2)の小さいほうに、
#       台帳の印字の桁で一致する
#   (3) 水量の保存: Log.txt の S(全有効セルの平均水深)が全桁で一定(1e-12 m)
#   (4) 台帳の閉合: 分布 H から求めた Y の下流側の水量の増え(と上流側の減り)が、台帳の
#       累積体積 V に一致する(0.5 m3。H の印字の丸め 54 セル × 100 m2 × 0.00005 m = 0.27 m3)
#   (5) 釣り合い: 終わりの代表セルの水位の差 |ref_in − ref_out| が 5 mm 未満で、Y の両側の水量が
#       初期の平均 (3 + 0.5) / 2 = 1.75 m の水深の分(5400 m2 × 1.25 m = 6750 m3 の移動)に 1 m3 で一致する
#   touch(比べ。Y の上流側が X に直接接する悪い例)と nowall(比べ。堤防を除いた悪い例)では、(1) が
#   成り立たない(X の水深が 0.1 m 以上変わる)ことと (3) を確かめる。検定がこの種の漏れを捉えることの確かめ
#   パラメータは make_crossing.py と同じ値をここに書いている(変えるときは両方)
# =====================================================================
import math
import os
import sys

G = 9.8
B = 2.0
ZIN = 0.0
DT = 0.5
AH = 300.0 * 300.0 / 600.0   # 均衡上限の有効平面積(m2)
CELL = 100.0
XROWS = (20, 21, 22)
YCOLS = (20, 21, 22)
YUP = range(1, 19)
YDN = range(24, 42)
HX, HUP, HDN = 2.0, 3.0, 0.5
AREA_Y = 54 * CELL           # Y の片側の面積(m2)


def read_ledger(path):
    rows = []
    with open(path) as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            rows.append([float(v) for v in line.split(",")])
    return rows


def read_h(path):
    with open(path) as f:
        return [[float(v) for v in line.split()] for line in f if line.strip()]


def h_files(res):
    return sorted(f for f in os.listdir(res) if f.startswith("H") and f[1:5].isdigit()
                  and f[1:5] not in ("9998", "9999"))


def law(eh, el):
    """カルバートの目標流量(eh >= el。本間公式。断面高 5 m に届かないので満管にならない)"""
    h1 = eh - ZIN
    if h1 <= 0.0:
        return 0.0
    h2 = max(el - ZIN, 0.0)
    if h2 < h1 * 2.0 / 3.0:
        q = 0.35 * B * math.sqrt(2.0 * G) * h1 * math.sqrt(h1)
    else:
        q = 0.91 * B * math.sqrt(2.0 * G) * h2 * math.sqrt(h1 - h2)
    return min(q, 0.5 * AH * (eh - el) / DT)


def qsigned(ei, eo):
    return law(ei, eo) if ei >= eo else -law(eo, ei)


def half_ulp(x):
    if x == 0.0:
        return 0.0
    return 0.5 * 10.0 ** (math.floor(math.log10(abs(x))) - 7)


def log_s(res):
    s = []
    with open(os.path.join(res, "Log.txt")) as f:
        for line in f:
            tok = line.split()
            if len(tok) >= 3 and ":" in tok[0] and tok[1].endswith("%"):
                s.append(float(tok[2]))
    return s


def x_dev(res):
    worst = 0.0
    for f in h_files(res):
        h = read_h(os.path.join(res, f))
        for j in XROWS:
            for i in range(1, 42):
                worst = max(worst, abs(h[j - 1][i - 1] - HX))
    return worst


def vol(h, rows):
    return sum(h[j - 1][i - 1] for j in rows for i in YCOLS) * CELL


def check(case):
    res = "result_" + case
    ok = True

    def report(cond, msg):
        nonlocal ok
        ok = ok and cond
        print("  %s %s" % ("ok  " if cond else "FAIL", msg))

    print("[%s]" % case)
    xd = x_dev(res)
    s = log_s(res)
    ds = max(abs(v - s[0]) for v in s)
    if case in ("touch", "nowall"):
        why = ("river Y touches it (no wall between channel cells)" if case == "touch"
               else "the levee is removed (the separating cells are lower than the water)")
        report(xd > 0.1, "(1') river X is disturbed when " + why + ": "
               "max |h - 2| = %.4f m > 0.1 m" % xd)
        report(ds < 1.0e-12, "(3) closed system: max |S - S0| = %.1e m over %d log lines" % (ds, len(s)))
        return ok
    report(xd <= 0.00005, "(1) river X untouched: max |h - 2| = %.4f m in %d H files" % (xd, len(h_files(res))))

    led = read_ledger(os.path.join(res, "structures", "culvert0001.csv"))
    nbad, nact = 0, 0
    for r in led[1:]:
        qt, ei, eo = r[4], r[5], r[6]
        di, do = half_ulp(ei), half_ulp(eo)
        cand = [qsigned(ei + a, eo + b) for a in (-di, 0.0, di) for b in (-do, 0.0, do)]
        dq = half_ulp(qt)
        if abs(qsigned(ei, eo)) > 0.0:
            nact += 1
        if not (min(cand) - dq - 1.0e-12 <= qt <= max(cand) + dq + 1.0e-12):
            nbad += 1
    report(nbad == 0 and nact > 0, "(2) discharge law: Qtarget = min(Honma, equilibrium cap) at ref_in / ref_out "
           "within the printed digits, %d of %d flowing lines off" % (nbad, nact))

    report(ds < 1.0e-12, "(3) closed system: max |S - S0| = %.1e m over %d log lines (S0 = %.14f)" % (ds, len(s), s[0]))

    times = {}
    with open(os.path.join(res, "FILENUMBER.csv")) as f:
        for line in f:
            if line.startswith("#"):
                continue
            tok = [t.strip() for t in line.split(",")]
            if len(tok) >= 3 and tok[0].isdigit() and int(tok[0]) < 9998:
                times[int(tok[0])] = float(tok[2])
    vled = {round(r[1] * 60.0): r[3] for r in led}
    worst, n = 0.0, 0
    for k, t in sorted(times.items()):
        if round(t) not in vled:
            continue
        h = read_h(os.path.join(res, "H%04d.txt" % k))
        v = vled[round(t)]
        worst = max(worst, abs(vol(h, YDN) - HDN * AREA_Y - v), abs(HUP * AREA_Y - vol(h, YUP) - v))
        n += 1
    report(worst < 0.5 and n > 1, "(4) ledger closure: volumes of both sides of river Y from H = initial -/+ V, "
           "max diff %.3f m3 over %d H files" % (worst, n))

    last = led[-1]
    de = abs(last[5] - last[6])
    vexp = (HUP - HDN) / 2.0 * AREA_Y
    report(de < 0.005 and abs(last[3] - vexp) < 1.0, "(5) equilibrium at the end: |ref_in - ref_out| = %.4f m, "
           "V = %.2f m3 (expected %.2f m3)" % (de, last[3], vexp))
    return ok


def main():
    cases = sys.argv[1:] or ["dem", "bank", "touch", "nowall"]
    ok = True
    for c in cases:
        ok = check(c) and ok
    if not ok:
        print("=== crossing check FAIL ===")
        sys.exit(1)
    print("=== crossing check PASS ===")


if __name__ == "__main__":
    main()
