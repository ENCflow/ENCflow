#!/usr/bin/env python3
"""ea_2d_benchmark/test6 の独立の解: 6A の貯水池と門を、平面 2 次元の浅水流方程式で解く。result_ref/ に書く(10 分ほど)

  python3 refs.py

ENCflow とは別に書いた有限体積法(HLLC の流束、MUSCL(minmod)、2 段のルンゲ・クッタ、摩擦は陰的)。貯水池(長さ 6.8 m・幅 3.6 m・
水深 0.4 m。底は平ら)の水が、幅 1 m・長さ 0.8 m の門から、下流の端の開いた乾いた水路へ出る。下流の水は門まで届かないので、
貯水池の水位の下がり方は、建物があっても変わらない
  gate_dx<格子>.csv     格子 0.1・0.05・0.025 m の、貯水池の平均の水深と、貯水池の出力点 G6 の水深 (m)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402

G, N = 9.8, 0.01


def hllc(hl, ul, vl, hr, ur, vr, eps=1e-7):
    """面の流束(質量、面に垂直な運動量、面に沿う運動量)と、最大の波速"""
    cl, cr = np.sqrt(G * hl), np.sqrt(G * hr)
    us, cs = (ul + ur) / 2 + cl - cr, np.maximum((cl + cr) / 2 + (ul - ur) / 4, 0)
    sl = np.where(hl > eps, np.minimum(ul - cl, us - cs), ur - 2 * cr)
    sr = np.where(hr > eps, np.maximum(ur + cr, us + cs), ul + 2 * cl)
    den = hr * (ur - sr) - hl * (ul - sl)
    sm = np.where(abs(den) > 1e-12, (sl * hr * (ur - sr) - sr * hl * (ul - sl)) / np.where(abs(den) > 1e-12, den, 1), 0)
    m0, m1 = hl * ul, hr * ur
    p0, p1 = hl * ul**2 + G * hl**2 / 2, hr * ur**2 + G * hr**2 / 2
    d = np.where(sr - sl > 1e-12, sr - sl, 1)
    F1 = np.where(sl >= 0, m0, np.where(sr <= 0, m1, (sr * m0 - sl * m1 + sl * sr * (hr - hl)) / d))
    F2 = np.where(sl >= 0, p0, np.where(sr <= 0, p1, (sr * p0 - sl * p1 + sl * sr * (m1 - m0)) / d))
    wet = (hl > eps) | (hr > eps)
    return F1 * wet, F2 * wet, F1 * np.where(sm >= 0, vl, vr) * wet, np.max(np.maximum(abs(sl), abs(sr))[wet], initial=1e-6)


def sweep(h, u, v, w):
    """横の向きの面の流束。w = 水の通るセル(両側に 1 列ずつ足してある)。壁の面は、向こう側に鏡像の値を置く"""
    def rec(a, sgn):
        s = np.zeros_like(a)
        lo = np.where(w[:, :-2], a[:, :-2], sgn * a[:, 1:-1])
        hi = np.where(w[:, 2:], a[:, 2:], sgn * a[:, 1:-1])
        p, q = a[:, 1:-1] - lo, hi - a[:, 1:-1]
        s[:, 1:-1] = np.where(p * q > 0, np.sign(p) * np.minimum(abs(p), abs(q)), 0)
        A, B = (a + s / 2)[:, :-1], (a - s / 2)[:, 1:]
        x, y = w[:, :-1], w[:, 1:]
        return np.where(~x & y, sgn * B, A), np.where(x & ~y, sgn * A, B)
    (hl, hr), (ul, ur), (vl, vr) = rec(h, 1), rec(u, -1), rec(v, 1)
    f1, f2, f3, s = hllc(hl, ul, vl, hr, ur, vr)
    shut = ~w[:, :-1] & ~w[:, 1:]
    return [np.where(shut, 0, f) for f in (f1, f2, f3)] + [s]


def reservoir(dx, times, tail=2.0):
    """時刻 times (s) の、貯水池の平均の水深と、出力点 G6 の水深"""
    x6, y6 = next((x, y) for n, x, y in ea2d.points("6A") if n == "G6")
    nx, ny = round((7.6 + tail) / dx), round(3.6 / dx)
    X, Y = np.meshgrid(-7.6 + dx * (np.arange(nx) + 0.5), -1.8 + dx * (np.arange(ny) + 0.5))
    w0 = ~((X > -0.8) & (X < 0) & (abs(Y) > 0.5))
    h, qx, qy = np.where((X < 0) & w0, 0.4, 0.0), np.zeros(X.shape), np.zeros(X.shape)
    W, V = np.pad(w0, ((0, 0), (1, 1))), np.pad(w0, ((1, 1), (0, 0))).T
    W[:, -1] = True                                           # 下流の端は開いている

    def rhs(h, qx, qy):
        u, v = (np.where(h > 1e-6, q / np.maximum(h, 1e-6), 0) for q in (qx, qy))
        px, py = (lambda a: np.pad(a, ((0, 0), (1, 1)), mode="edge")), (lambda a: np.pad(a, ((1, 1), (0, 0)), mode="edge").T)
        a1, a2, a3, s = sweep(px(h), px(u), px(v), W)
        b1, b2, b3, r = sweep(py(h), py(v), py(u), V)
        d = lambda a, b: -(np.diff(a, axis=1) + np.diff(b, axis=1).T) / dx * w0
        return d(a1, b1), d(a2, b3), d(a3, b2), max(s, r)

    def rub(h, qx, qy, dt):
        f = 1 + dt * G * N**2 * np.hypot(qx, qy) / np.maximum(h, 1e-4)**(7 / 3)
        return np.where(h > 1e-6, qx / f, 0), np.where(h > 1e-6, qy / f, 0)
    t, out = 0.0, []
    while True:
        if t >= times[len(out)] - 1e-9:
            i, j = round((x6 + 7.6) / dx - 0.5), round((y6 + 1.8) / dx - 0.5)
            out.append((h[(X < -0.8)].mean(), h[j, i]))
            if len(out) == len(times):
                return out
        a = rhs(h, qx, qy)
        dt = min(0.4 * dx / a[3], times[len(out)] - t, 0.05)
        h1 = np.maximum(h + dt * a[0], 0)
        q1 = rub(h1, qx + dt * a[1], qy + dt * a[2], dt)
        b = rhs(h1, *q1)
        h2 = np.maximum(h1 + dt * b[0], 0)
        q2 = rub(h2, q1[0] + dt * b[1], q1[1] + dt * b[2], dt)
        h, qx, qy, t = (h + h2) / 2, (qx + q2[0]) / 2, (qy + q2[1]) / 2, t + dt


def main():
    T = np.arange(0, 30.1, 0.5)
    for dx in (0.1, 0.05, 0.025):
        ea2d.write_reference(HERE, "gate_dx%g" % dx, ("t_s", "h_mean", "h_G6"), np.c_[T, reservoir(dx, T)])


if __name__ == "__main__":
    main()
