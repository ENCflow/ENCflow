"""1 次元の浅水流方程式の数値解(ea_2d_benchmark の Test 1・3・4 で、ENCflow の結果の比べる相手にする)

有限体積法(HLL の流束、水位・水深・流速の 2 次精度の再構成、地形の段差の静水圧の再構成、2 段のルンゲ・クッタ、摩擦は陰的)。
ENCflow の数値解法(食い違い格子の差分)とは独立に書いたもの。セルの境界の長さとセルの面積を与えると、半円に広がる流れ
(半径方向の 1 次元)も解ける

  python3 swe1d.py     この解き方そのものを、ダム破壊の厳密解(Stoker 1957、Ritter 1892)・静水・等流で確かめる(数秒)
"""
import numpy as np

G = 9.8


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
    """1 次元の浅水流方程式。src(t) = 左端のセルへの流入 (m³/s)。[[t, 水位・流速(点ごと)…], …] と、時刻 prof の [水深, 流速] の分布"""
    face = np.ones(len(z) + 1) if face is None else face
    area = np.full(len(z), dx) if area is None else area
    h, q = np.zeros_like(z) if h0 is None else h0.copy(), np.zeros_like(z)
    fric = lambda h, q, dt: np.where(h > 1e-6, q / (1 + dt * G * n * n * abs(q) / np.maximum(h, 1e-6)**(7 / 3)), 0.0)
    t, tn, out, P = 0.0, 0.0, [], []
    while True:
        if t >= tn - 1e-9:
            u = np.where(h > 1e-4, q / np.maximum(h, 1e-4), 0)
            out.append([t] + [v for p in probes for v in (np.interp(p, X, h + z), np.interp(p, X, u))])
            P += [[h.copy(), u]] if any(abs(t - p) < 1e-6 for p in prof) else []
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


def dam_break(x, t, hl, hr):
    """平らで摩擦のない水路のダム破壊の厳密解(x = 0 に仕切り、水深 hl と hr)。(水深, 流速, 段波の位置)"""
    cl = np.sqrt(G * hl)
    if hr == 0:
        h = np.where(x < -cl * t, hl, np.where(x > 2 * cl * t, 0, (2 * cl - x / t)**2 / (9 * G)))
        return h, np.where((x > -cl * t) & (x < 2 * cl * t), 2 / 3 * (cl + x / t), 0), 2 * cl * t
    lo, hi = hr, hl                                           # 膨張波の後ろと段波の後ろの流速がそろう水深
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if 2 * (cl - np.sqrt(G * m)) > (m - hr) * np.sqrt(G * (m + hr) / (2 * m * hr)) else (lo, m)
    um = 2 * (cl - np.sqrt(G * m))
    s = m * um / (m - hr)
    fan = (2 * cl - x / t)**2 / (9 * G)
    h = np.where(x < -cl * t, hl, np.where(x < (um - np.sqrt(G * m)) * t, fan, np.where(x < s * t, m, hr)))
    u = np.where(x < -cl * t, 0, np.where(x < (um - np.sqrt(G * m)) * t, 2 / 3 * (cl + x / t), np.where(x < s * t, um, 0)))
    return h, u, s * t


def check():
    zero = lambda t: 0.0
    print("dam break, depth 1 m, 200 m long flat channel without friction, after 12 s: mean absolute error of the depth and the speed, position of the front")
    for hr in (0.1, 0.0):
        for dx in (1.0, 0.5, 0.25):
            X = dx * (np.arange(round(200 / dx)) + 0.5)
            _, P = swe1d(X, 0 * X, dx, 0.0, 12, zero, (100,), h0=np.where(X < 100, 1.0, hr), dt_out=1, prof=(12,))
            h, u, s = dam_break(X - 100, 12, 1.0, hr)
            f = X[P[0][0] > (0.05 if hr == 0 else (hr + h[X < 100 + s][-1]) / 2)][-1] + dx / 2 - 100
            sx = s if hr else (2 - 3 * 0.05**0.5) * np.sqrt(G) * 12        # 乾いた床では、水深 0.05 m の位置
            print("  depth ahead %.1f m, grid %.2f m: %.4f m  %.4f m/s  front at %.1f m (exact %.1f)" % (hr, dx, abs(P[0][0] - h).mean(), abs(np.where(h > 0.01, P[0][1] - u, 0)).mean(), f, sx))
    X = 5 * (np.arange(140) + 0.5)
    z = 0.25 * (1 - np.cos(X / 700 * 6 * np.pi)) + X * 1e-3
    _, P = swe1d(X, z, 5, 0.03, 3600, zero, (350,), h0=np.maximum(0.6 - z, 0), prof=(3600,))
    print("still water over an uneven bed with dry parts, 1 h: highest speed %.1e m/s" % abs(P[0][1]).max())
    q, n, S = 0.5, 0.03, 0.002
    X = 5 * (np.arange(200) + 0.5)
    _, P = swe1d(X, (1000 - X) * S, 5, n, 900, lambda t: q, (500,), h0=0 * X, prof=(900,))
    k = (X > 100) & (X < 300)
    print("uniform flow of %.1f m2/s, slope %g, n %g: depth %.4f m (Manning %.4f)" % (q, S, n, P[0][0][k].mean(), (q * n / S**0.5)**0.6))


if __name__ == "__main__":
    check()
