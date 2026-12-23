#!/usr/bin/env python3
"""Test 1・3・4・7 を、ENCflow とは別の方法で解いた 1 次元の解。result_refs/ に書く(図と数表の比べる相手。1 分ほど)

  python3 refs.py

  t1.csv・t3.csv   y 方向に一様なので、1 次元の浅水流方程式(格子 5 m と 0.5 m)
  t4.csv           流入口を中心とする半円に広がるとみた、半径方向の 1 次元(格子 2.5 m。流入口は同じ幅の半円、反対側の縁に
                   届く 3 時間まで)。t4_1h.csv・t4_3h.csv は 1 時間後・3 時間後の水深の半径方向の分布
  t7.csv           Test 7 の河道の、流量 200・400・600 m³/s の不等流の水面形(標準逐次法)。同じ断面と粗度係数で、通水能を
                   1 次元の式(径深 = 断面積 / 潤辺)と、水深平均の平面 2 次元の式(幅ごとの水深の 5/3 乗の和)で求めた 2 通りと、
                   後者で、川底を 20 m ごとの平均の高さにならした(20 m 格子のセルと同じにした)もの
1 次元の浅水流方程式は、有限体積法(HLL の流束、水位・水深・流速の 2 次精度の再構成、地形の段差の静水圧の再構成、2 段の
ルンゲ・クッタ、摩擦は陰的)で解く。ENCflow の数値解法(食い違い格子の差分)とは独立。
"""
import csv
import os

import numpy as np

import make_init as mi

G = 9.8
OUT = os.path.join(mi.HERE, "result_refs")


def rhs(h, q, z, dx, face, area, stage):
    """水深・流量の時間変化率と最大の波速。face・area = セルの境界の長さとセルの面積、stage = 左端の水位(None は壁)"""
    def slope(a):
        d = np.diff(a)
        s = np.zeros_like(a)
        s[1:-1] = np.where(d[:-1] * d[1:] > 0, np.sign(d[1:]) * np.minimum(abs(d[:-1]), abs(d[1:])), 0) / 2
        return s
    u = np.where(h > 1e-6, q / np.maximum(h, 1e-6), 0.0)
    dry = h < 1e-3
    sh, su, se = (np.where(dry, 0, slope(a)) for a in (h, u, h + z))
    hL, hR = np.maximum(h - sh, 0), np.maximum(h + sh, 0)
    zL, zR = h + z - se - hL, h + z + se - hR
    zi = np.maximum(zR[:-1], zL[1:])
    a, b = np.maximum(hR[:-1] + zR[:-1] - zi, 0), np.maximum(hL[1:] + zL[1:] - zi, 0)
    ua, ub, ca, cb = (u + su)[:-1], (u - su)[1:], np.sqrt(G * a), np.sqrt(G * b)
    us, cs = (ua + ub) / 2 + ca - cb, np.maximum((ca + cb) / 2 + (ua - ub) / 4, 0)
    s0 = np.minimum(np.where(a > 1e-8, np.minimum(ua - ca, us - cs), ub - 2 * cb), 0)
    s1 = np.maximum(np.where(b > 1e-8, np.maximum(ub + cb, us + cs), ua + 2 * ca), 0)
    w = np.where(s1 - s0 > 1e-12, s1 - s0, 1.0)
    F1 = (s1 * a * ua - s0 * b * ub + s0 * s1 * (b - a)) / w
    F2 = (s1 * (a * ua**2 + G * a**2 / 2) - s0 * (b * ub**2 + G * b**2 / 2) + s0 * s1 * (b * ub - a * ua)) / w
    wet = (a > 1e-8) | (b > 1e-8)
    F1, F2 = F1 * wet, F2 * wet
    f = face[1:-1]
    dh, dq = np.zeros_like(h), np.zeros_like(h)
    dh[:-1] -= F1 * f
    dh[1:] += F1 * f
    dq[:-1] -= (F2 + G / 2 * (hR[:-1]**2 - a**2)) * f
    dq[1:] += (F2 + G / 2 * (hL[1:]**2 - b**2)) * f
    dq[-1] -= G * hR[-1]**2 / 2 * face[-1]
    if stage is None:
        dq[0] += G * hL[0]**2 / 2 * face[0]
    elif stage > zL[0] or hL[0] > 1e-3:                       # 左端の水位を与える(常流。流出入の速さは特性曲線から)
        hb = max(stage - zL[0], 1e-6)
        c = np.sqrt(G * hb)
        ub = np.clip(u[0] - su[0] - 2 * (np.sqrt(G * hL[0]) - c), -c, 2 * c) if hL[0] > 1e-3 else 2 / 3 * c
        dh[0] += hb * ub * face[0]
        dq[0] += (hb * ub**2 + G * hb**2 / 2) * face[0]
    dq -= G * (hL + hR) / 2 * (zR - zL) * (face[1:] + face[:-1]) / 2
    dq += G * h**2 / 2 * (face[1:] - face[:-1])
    return dh / area, dq / area, max(np.max(-s0 * wet), np.max(s1 * wet), 1e-6)


def swe1d(X, z, dx, n, tend, src, probes, h0=None, face=None, area=None, stage=lambda t: None, dt_out=60.0, dtmax=5.0, prof=()):
    """1 次元の浅水流方程式。src(t) = 左端のセルへの流入 (m³/s)。[[t, 水位・流速(点ごと)…], …] と、時刻 prof の水深の分布"""
    face = np.ones(len(z) + 1) if face is None else face
    area = np.full(len(z), dx) if area is None else area
    h, q = np.zeros_like(z) if h0 is None else h0.copy(), np.zeros_like(z)
    fric = lambda h, q, dt: np.where(h > 1e-6, q / (1 + dt * G * n * n * abs(q) / np.maximum(h, 1e-6)**(7 / 3)), 0.0)
    t, tn, out, P = 0.0, 0.0, [], []
    while True:
        if t >= tn - 1e-9:
            u = np.where(h > 1e-4, q / np.maximum(h, 1e-4), 0)
            out.append([t] + [v for p in probes for v in (np.interp(p, X, h + z), np.interp(p, X, u))])
            P += [h.copy()] if any(abs(t - p) < 1e-6 for p in prof) else []
            tn += dt_out
        if t >= tend - 1e-9:
            return np.array(out), P
        a1, b1, s = rhs(h, q, z, dx, face, area, stage(t))
        dt = min(0.4 * dx / s, dtmax, tn - t)
        h1 = np.maximum(h + dt * a1, 0)
        h1[0] += dt * src(t) / area[0]
        q1 = fric(h1, q + dt * b1, dt)
        a2, b2, _ = rhs(h1, q1, z, dx, face, area, stage(t + dt))
        h2 = np.maximum(h1 + dt * a2, 0)
        h2[0] += dt * src(t + dt) / area[0]
        h, q = (h + h2) / 2, (q + fric(h2, q1 + dt * b2, dt)) / 2
        q = np.where(h > 1e-6, q, 0.0)
        t += dt


def conveyance(a, eta, two_d, rn=mi.RN7[0], dy=0.25):
    """断面 a(距離・標高)の、水位 eta での断面積と通水能"""
    y = np.arange(a[0, 0] + dy / 2, a[-1, 0], dy)
    zb = np.interp(y, a[:, 0], a[:, 1])
    h = np.maximum(eta - zb, 0)
    A = h.sum() * dy
    if two_d:
        return A, (h**(5 / 3)).sum() * dy / rn
    return A, A**(5 / 3) / np.hypot(dy, np.gradient(zb, dy) * dy)[h > 0].sum()**(2 / 3) / rn


def sections7():
    S, D = {}, {}
    for r in mi.table("test7_sections.csv.gz"):
        S.setdefault(r["section"], []).append([float(r["chainage_m"]), float(r["z_m"])])
        D[r["section"]] = float(r["dist_m"])
    return {k: np.array(v) for k, v in S.items()}, D


def cells(a, off, B=20.0):
    """断面 a の川底を、幅 B の区切り(端から off ずらす)ごとの平均の高さにならす"""
    y = np.linspace(a[0, 0], a[-1, 0], int(4 * (a[-1, 0] - a[0, 0])) + 1)
    k, zb = ((y - y[0] + off) / B).astype(int), np.interp(y, a[:, 0], a[:, 1])
    return np.c_[y, (np.bincount(k, zb) / np.maximum(np.bincount(k), 1))[k]]


def backwater(Q, two_d, sub=4, off=None):
    """下流端の水位流量曲線の水位から上流へたどる不等流の水面形: {断面: 水位}。off を与えると、川底を 20 m ごとにならす"""
    S, D = sections7()
    names, rate = list(S), np.array(mi.series("7", "rating"))
    eta = np.interp(Q, rate[:, 1], rate[:, 0])
    out = {names[-1]: eta}
    for k in range(len(names) - 2, -1, -1):
        a, b, L = S[names[k]], S[names[k + 1]], D[names[k]] / sub
        ya, yb = (np.linspace(s[0, 0], s[-1, 0], 400) for s in (a, b))

        def mid(w):                                           # 2 つの断面の間の断面(w = 1 が下流)
            s = np.c_[(1 - w) * (ya - ya[0]) + w * (yb - yb[0]), (1 - w) * np.interp(ya, a[:, 0], a[:, 1]) + w * np.interp(yb, b[:, 0], b[:, 1])]
            return s if off is None else cells(s, off)
        for m in range(sub):
            s0, s1 = mid(1 - m / sub), mid(1 - (m + 1) / sub)
            A0, K0 = conveyance(s0, eta, two_d)
            lo, hi = eta - 0.5, eta + 3.0
            for _ in range(30):
                e = (lo + hi) / 2
                A1, K1 = conveyance(s1, e, two_d)
                up = e + Q**2 / (2 * G * A1**2) > eta + Q**2 / (2 * G * A0**2) + L * Q**2 / 2 * (1 / K0**2 + 1 / K1**2)
                lo, hi = (lo, e) if up else (e, hi)
            eta = (lo + hi) / 2
        out[names[k]] = eta
    return out


def save(name, head, rows):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows([["%.5g" % v if i == 0 else "%.5f" % v if isinstance(v, float) else v for i, v in enumerate(r)] if not isinstance(r[0], str) else r for r in rows])
    print("result_refs/" + name)


def main():
    os.makedirs(OUT, exist_ok=True)
    ser = lambda t, what: np.array(mi.series(t, what)).T * np.array([[60.0], [1.0]])
    T, E = ser("1", "level_m")
    X = 5 * (np.arange(140) + 0.5)
    z = np.interp(X, *mi.profile("1", "profile", "x_m", "z_m"))
    o, _ = swe1d(X, z, 5, 0.03, 72000, lambda t: 0.0, (400, 600), h0=np.maximum(9.7 - z, 0), stage=lambda t: np.interp(t, T, E))
    save("t1.csv", ("t_min", "eta1", "u1", "eta2", "u2"), o / [60, 1, 1, 1, 1])
    T, Q = ser("3", "inflow_m3s")
    X = 0.5 * (np.arange(600) + 0.5)
    o, _ = swe1d(X, np.interp(X, *mi.profile("3", "profile", "x_m", "z_m")), 0.5, 0.01, 600, lambda t: np.interp(t, T, Q) / 100, (150, 250), dt_out=2, dtmax=0.5)
    save("t3.csv", ("t_min", "eta1", "u1", "eta2", "u2"), o / [60, 1, 1, 1, 1])
    T, Q = ser("4", "inflow_m3s")
    dx, r0 = 2.5, 20 / np.pi                                  # 流入口(幅 20 m)と同じ長さの半円
    rf = r0 + dx * np.arange(round((1200 - r0) / dx) + 1)
    X = (rf[1:] + rf[:-1]) / 2
    R = (50, 100, 200, 300, 400, 300 * 2**0.5)
    o, P = swe1d(X, np.zeros(len(X)), dx, 0.05, 10800, lambda t: np.interp(t, T, Q), R, face=np.pi * rf, area=np.pi / 2 * (rf[1:]**2 - rf[:-1]**2), prof=(3600, 10800))
    save("t4.csv", ["t_min"] + [k + str(n) for n in range(1, 7) for k in ("eta", "u")], o / np.r_[60, np.ones(12)])
    for name, h in zip(("t4_1h.csv", "t4_3h.csv"), P):
        save(name, ("r_m", "h_m"), np.c_[X, h])
    rows = []
    for Q in (200, 400, 600):
        a, b, c = backwater(Q, False), backwater(Q, True), [backwater(Q, True, off=v) for v in (0, 5, 10, 15)]
        rows += [[k, str(Q), "%.3f" % a[k], "%.3f" % b[k], "%.3f" % np.mean([v[k] for v in c])] for k in a]
    save("t7.csv", ("section", "Q_m3s", "level_1d", "level_2d", "level_2d_20m"), rows)


if __name__ == "__main__":
    main()
