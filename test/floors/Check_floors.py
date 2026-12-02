#!/usr/bin/env python3
# =====================================================================
# floors: reference 非依存の検定(階を並べた格子と階段の堰。developer.md §156)
#   python3 Check_floors.py [result_dir]
#
#   1 枚の格子に並べた地上 G・地下 1 階 B1・地下 2 階 B2(各 900 m2)を、階段を
#   表すカルバート 2 本でつないだ閉じた系(param.txt)で、次を確かめる。
#   (1) 堰の式: 流量の台帳 structures/culvert000n.csv の各行の目標流量 Qtarget が、
#       同じ行の代表セルの水位 ref_in・ref_out から求めた本間の式に一致する
#       (階段 1 は係数 C = 0.35(既定)、階段 2 は culv_cw = 0.385(段落ち式 μ = 0.544)。
#       潜り越流の係数は C × 0.91 / 0.35)。相対 1e-5
#   (2) 水量の保存: Log.txt の S(全有効セルの平均水深)が全桁で一定(1e-12 m)
#   (3) 台帳の閉合: 分布 H(f12.4 の印字)から求めた階ごとの水量が、初期水量と
#       台帳の累積体積 V から求めた値に一致する(0.05 m3)
#   (4) 堰からの排水の解析解: G は平らな池のまま階段 1 から完全越流で排水するので、
#       越流水深 h1 = h10 / (1 + k t √h10 / 2)²(k = C B √(2g) / A)。階段 1 の累積体積
#       V1 = A (h10 − h1) と比べる(相対 1 %)
#   (5) 堰 2 つの常微分方程式: B1 の水量 V_B1 の dV_B1/dt = Q1(t) − Q2(V_B1)
#       (Q2 は B1 が平らな池で天端 −4.8 m を越えた分の完全越流)を 4 次の Runge-Kutta で
#       解き、階段 2 の累積体積 V2 と比べる(V2 が 10 m3 を超えた行で相対 2 %)
#   パラメータは param.txt と同じ値をここに書いている(変えるときは両方)
#
#   python3 Check_floors.py --gate result_gate result_gate_ref1
#   構成 2(param_gate.txt。斜路の上端へ入るカルバートを、下の階の床のセル (30, 13) の水位で閉じる。
#   開度ルールの基準セル culv_gate_ref = 2。developer.md §156.7)で、次を確かめる。
#   (g1) 基準セルの水位が閉じる高さ −4.70 m を越えない(分布 H の印字の半目盛り + 1 mm まで)
#   (g2) 終わりには閉じ始めの −4.75 m より上(B1 が閉じる高さまで満ちた)
#   (g3) 終わりの流量 Q が初めの最大の 1 % 未満(閉じた)
#   (g4) 水量の保存: Log.txt の S が全桁で一定
#   (g5) 台帳の閉合: 分布 H から求めた B1 の水量 = 台帳の累積体積 V(0.05 m3)
#   (g6) 比べの計算(culv_gate_ref = 1 = 吐口側の代表セル = 斜路の上端): 初めから閉じたままで、
#        累積体積 V は 0
# =====================================================================
import math
import os
import sys

G = 9.8                      # 重力加速度(param.txt の既定 gg)
A = 900.0                    # 各階の面積 (m2) = 225 セル × 4 m2
NCELL = 225                  # 各階のセル数
DXDY = 4.0                   # セル面積 (m2)
B = 0.5                      # 階段の幅 (m)
H0 = 0.5                     # G の初期水深 (m)
ZIN = [0.1, -4.8]            # 入口の天端 (m)
ZFLOOR = [0.0, -5.0, -10.0]  # 床 (m)
CW = [0.35, 0.385]           # 完全越流の係数(階段 1 は既定、階段 2 は culv_cw)
NX, NY = 49, 15
BLOCKS = [(1, 15), (18, 32), (35, 49)]   # 各階の i の範囲


def read_ledger(path):
    rows = []
    with open(path) as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            rows.append([float(v) for v in line.split(",")])
    return rows


def weir(c, zin, eh, el):
    """本間公式(カルバートの自由水面の式。開口の高さ D = 2.5 m には届かない)"""
    h1 = eh - zin
    if h1 <= 0.0:
        return 0.0
    h2 = max(el - zin, 0.0)
    if h2 < h1 * 2.0 / 3.0:
        return c * B * math.sqrt(2.0 * G) * h1 * math.sqrt(h1)
    return c * 0.91 / 0.35 * B * math.sqrt(2.0 * G) * h2 * math.sqrt(h1 - h2)


def half_ulp(x):
    """es15.7 の印字(有効数字 8 桁)の半目盛り"""
    if x == 0.0:
        return 0.0
    return 0.5 * 10.0 ** (math.floor(math.log10(abs(x))) - 7)


def read_h(path):
    with open(path) as f:
        return [[float(v) for v in line.split()] for line in f if line.strip()]


GATE_CELL = (30, 13)         # 構成 2 の開度ルールの基準セル (i, j)
GATE_OPEN, GATE_CLOSE = -4.75, -4.70   # 構成 2 の開度ルール(全開・閉じる水位)
ZRAMP = {(18, 3): -1.0, (19, 3): -2.0, (20, 3): -3.0, (21, 3): -4.0}   # 構成 2 の斜路の標高


def h_files(res):
    return sorted(f for f in os.listdir(res) if f.startswith("H") and f[1:5].isdigit()
                  and f[1:5] not in ("9998", "9999"))


def main_gate(res, res1):
    ok = True
    hs = h_files(res)
    i, j = GATE_CELL
    lv = []
    for f in hs:
        h = read_h(os.path.join(res, f))
        lv.append(ZFLOOR[1] + h[j - 1][i - 1])
    # (g1)・(g2) 基準セルの水位(印字は f12.4 = 0.0001 m の目盛り)
    tag = "ok  " if max(lv) <= GATE_CLOSE + 0.00005 + 0.001 else "FAIL"
    ok = ok and tag == "ok  "
    print("  %s (g1) level at the gate cell %s never above %.2f m: max %.4f m" % (tag, GATE_CELL, GATE_CLOSE, max(lv)))
    tag = "ok  " if lv[-1] > GATE_OPEN else "FAIL"
    ok = ok and tag == "ok  "
    print("  %s (g2) level at the end above %.2f m (filled up to the closing band): %.4f m" % (tag, GATE_OPEN, lv[-1]))
    # (g3) 流量
    led = read_ledger(os.path.join(res, "structures", "culvert0001.csv"))
    qmax = max(r[2] for r in led)
    tag = "ok  " if (qmax > 0.0 and abs(led[-1][2]) < 0.01 * qmax) else "FAIL"
    ok = ok and tag == "ok  "
    print("  %s (g3) discharge at the end %.3e m3/s < 1 %% of the maximum %.3e m3/s (closed)" % (tag, led[-1][2], qmax))
    # (g4) 水量の保存
    svals = []
    with open(os.path.join(res, "Log.txt")) as f:
        for line in f:
            tok = line.split()
            if len(tok) >= 3 and ":" in tok[0] and tok[1].endswith("%"):
                svals.append(float(tok[2]))
    tag = "ok  " if (svals and max(svals) - min(svals) < 1e-12) else "FAIL"
    ok = ok and tag == "ok  "
    print("  %s (g4) total volume conserved: S varies by %.1e m over %d lines" % (tag, max(svals) - min(svals), len(svals)))
    # (g5) 台帳の閉合(B1 の水量。斜路のセルを含む)
    h = read_h(os.path.join(res, hs[-1]))
    i1, i2 = BLOCKS[1]
    vb1 = sum(h[jj][ii - 1] for jj in range(NY) for ii in range(i1, i2 + 1)) * DXDY
    d = abs(vb1 - led[-1][3])
    tag = "ok  " if d < 0.05 else "FAIL"
    ok = ok and tag == "ok  "
    print("  %s (g5) volume on B1 from H %.3f m3 = cumulative V of the ledger %.3f m3 (diff %.3f m3)" % (tag, vb1, led[-1][3], d))
    # (g6) 比べの計算
    if res1:
        led1 = read_ledger(os.path.join(res1, "structures", "culvert0001.csv"))
        v1 = max(abs(r[3]) for r in led1)
        tag = "ok  " if v1 == 0.0 else "FAIL"
        ok = ok and tag == "ok  "
        print("  %s (g6) with culv_gate_ref = 1 (outlet = top of the ramp) the gate is closed from the start: max |V| = %.3e m3" % (tag, v1))
    if not ok:
        print("=== floors gate check FAIL ===")
        sys.exit(1)
    print("=== floors gate check PASS ===")


def main():
    res = sys.argv[1] if len(sys.argv) > 1 else "result"
    if res == "--gate":
        main_gate(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")
        return
    ok = True

    # (1) 堰の式。台帳の値は有効数字 8 桁(es15.7)なので、印字の半目盛りの幅で式を挟んで比べる
    led = [read_ledger(os.path.join(res, "structures", "culvert%04d.csv" % k)) for k in (1, 2)]
    nbad, nact = 0, 0
    for k in range(2):
        for r in led[k][1:]:
            qt, eh, el = r[4], r[5], r[6]
            de, dq = half_ulp(eh), half_ulp(qt)
            lo = weir(CW[k], ZIN[k], eh - de, el) - dq
            hi = weir(CW[k], ZIN[k], eh + de, el) + dq
            if weir(CW[k], ZIN[k], eh, el) > 0.0:
                nact += 1
            if not (lo - 1.0e-12 <= qt <= hi + 1.0e-12):
                nbad += 1
    tag = "ok  " if (nbad == 0 and nact > 0) else "FAIL"
    ok = ok and nbad == 0 and nact > 0
    print("  %s (1) weir law: Qtarget = Honma at ref_in / ref_out within the printed digits, "
          "%d of %d flowing lines off" % (tag, nbad, nact))

    # (2) 水量の保存(Log.txt の S)
    svals = []
    with open(os.path.join(res, "Log.txt")) as f:
        for line in f:
            tok = line.split()
            if len(tok) >= 3 and ":" in tok[0] and tok[1].endswith("%"):
                svals.append(float(tok[2]))
    ds = max(abs(s - svals[0]) for s in svals)
    tag = "ok  " if ds < 1.0e-12 else "FAIL"
    ok = ok and ds < 1.0e-12
    print("  %s (2) closed system: max |S - S0| = %.1e m over %d log lines (S0 = %.14f)"
          % (tag, ds, len(svals), svals[0]))

    # (3) 台帳の閉合(分布 H の階ごとの水量)
    times = {}
    with open(os.path.join(res, "FILENUMBER.csv")) as f:
        for line in f:
            if line.startswith("#"):
                continue
            tok = [t.strip() for t in line.split(",")]
            if len(tok) >= 3 and tok[0].isdigit() and int(tok[0]) < 9998:
                times[int(tok[0])] = float(tok[2])
    v1 = {round(r[1] * 60.0): r[3] for r in led[0]}
    v2 = {round(r[1] * 60.0): r[3] for r in led[1]}
    worst = 0.0
    for n, t in sorted(times.items()):
        ts = round(t)
        if ts not in v1:
            continue
        h = read_h(os.path.join(res, "H%04d.txt" % n))
        vol = [sum(h[j][i - 1] for j in range(NY) for i in range(a, b + 1)) * DXDY for (a, b) in BLOCKS]
        expect = [A * H0 - v1[ts], v1[ts] - v2[ts], v2[ts]]
        worst = max(worst, max(abs(x - y) for x, y in zip(vol, expect)))
    tag = "ok  " if worst < 0.05 else "FAIL"
    ok = ok and worst < 0.05
    print("  %s (3) floor volumes from H = initial volume and ledger V, worst diff %.4f m3 over %d maps"
          % (tag, worst, len(times)))

    # (4) G の排水の解析解
    k1 = CW[0] * B * math.sqrt(2.0 * G) / A
    h10 = H0 - ZIN[0]

    def h1(t):
        return h10 / (1.0 + k1 * t * math.sqrt(h10) / 2.0) ** 2

    worst = 0.0
    for r in led[0][1:]:
        t = r[1] * 60.0
        va = A * (h10 - h1(t))
        worst = max(worst, abs(r[3] - va) / va)
    tag = "ok  " if worst < 0.01 else "FAIL"
    ok = ok and worst < 0.01
    print("  %s (4) street drains like a flat pool over a weir: V1 vs analytic, worst rel. diff %.2f %%"
          % (tag, 100.0 * worst))

    # (5) B1 の常微分方程式(4 次の Runge-Kutta、1 s 刻み)
    def q1(t):
        return CW[0] * B * math.sqrt(2.0 * G) * h1(t) ** 1.5

    def q2(v):
        hh = ZFLOOR[1] + v / A - ZIN[1]
        return CW[1] * B * math.sqrt(2.0 * G) * hh ** 1.5 if hh > 0.0 else 0.0

    vb1, vb2, t, dt = 0.0, 0.0, 0.0, 1.0
    ode = {0: 0.0}
    tend = led[1][-1][1] * 60.0
    while t < tend - 0.5:
        def f(tt, v):
            return q1(tt) - q2(v)
        a1 = f(t, vb1)
        a2 = f(t + dt / 2, vb1 + dt / 2 * a1)
        a3 = f(t + dt / 2, vb1 + dt / 2 * a2)
        a4 = f(t + dt, vb1 + dt * a3)
        vnew = vb1 + dt / 6.0 * (a1 + 2 * a2 + 2 * a3 + a4)
        vb2 += A * (h1(t) - h1(t + dt)) - (vnew - vb1)
        vb1 = vnew
        t += dt
        ode[round(t)] = vb2
    worst, nc = 0.0, 0
    for r in led[1][1:]:
        ts = round(r[1] * 60.0)
        if r[3] > 10.0 and ts in ode:
            worst = max(worst, abs(r[3] - ode[ts]) / ode[ts])
            nc += 1
    tag = "ok  " if (worst < 0.02 and nc > 0) else "FAIL"
    ok = ok and worst < 0.02 and nc > 0
    print("  %s (5) cascade B1 -> B2: V2 vs ODE of two weirs, worst rel. diff %.2f %% over %d lines (V2 > 10 m3)"
          % (tag, 100.0 * worst, nc))

    if not ok:
        print("=== floors check FAIL ===")
        sys.exit(1)
    print("=== floors check PASS ===")


if __name__ == "__main__":
    main()
