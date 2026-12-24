#!/usr/bin/env python3
"""ea_2d_benchmark/test7 の独立の解: 川の不等流の水面形(標準逐次法)。result_ref/ に書く(数秒)

  python3 refs.py

  river.csv    流量 200・600 m³/s のときの、断面ごとの水位 (m)。断面の番号、断面 M013 からの距離 (m)、いちばん低い川底 (m) と、
               公式の横断面と粗度係数から、通水能を次の 3 通りで求めたもの
                 1d      断面全体の径深で求める(1 次元の川のモデルのふつうの式)
                 2d      水深ごとの和で求める(水深平均の平面 2 次元のモデルの式。岸と底の摩擦を、その場の水深だけで計算する)
                 2d20    同上で、川底を 20 m ごとの平均の高さにならす(20 m 格子のセルと同じ粗さ)
下流端の水位は指定の水位流量曲線から、断面の間は 4 等分して横断面を補間する。川の蛇行による損失は入れない(報告書の指定)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402
from ea2d import G  # noqa: E402

RN = 0.028                                                    # 川の粗度係数(報告書の指定)
FLOWS = (200, 600)


def sections():
    """川の横断面 {番号: [(左岸からの距離, 標高, x, y)]} と、次の断面までの距離 {番号: m}"""
    S, D = {}, {}
    for r in ea2d.table("test7_sections.csv.gz"):
        k = int(r["section"][1:])
        S.setdefault(k, []).append([float(r[c]) for c in ("chainage_m", "z_m", "x_m", "y_m")])
        D[k] = float(r["dist_m"])
    return {k: np.array(v) for k, v in S.items()}, D


def conveyance(a, eta, two_d, dy=0.25):
    """断面 a(距離・標高)の、水位 eta での断面積と通水能"""
    y = np.arange(a[0, 0] + dy / 2, a[-1, 0], dy)
    zb = np.interp(y, a[:, 0], a[:, 1])
    h = np.maximum(eta - zb, 0)
    A = h.sum() * dy
    if two_d:
        return A, (h**(5 / 3)).sum() * dy / RN
    return A, A**(5 / 3) / np.hypot(dy, np.gradient(zb, dy) * dy)[h > 0].sum()**(2 / 3) / RN


def level_off(a, off, B=20.0):
    """断面 a の川底を、幅 B の区切り(端から off ずらす)ごとの平均の高さにならす"""
    y = np.linspace(a[0, 0], a[-1, 0], int(4 * (a[-1, 0] - a[0, 0])) + 1)
    k, zb = ((y - y[0] + off) / B).astype(int), np.interp(y, a[:, 0], a[:, 1])
    return np.c_[y, (np.bincount(k, zb) / np.maximum(np.bincount(k), 1))[k]]


def backwater(Q, two_d, off=None, sub=4):
    """下流端の水位流量曲線の水位から上流へたどる不等流の水面形 {断面: 水位}。off を与えると、川底を 20 m ごとにならす"""
    S, D = sections()
    names, rate = list(S), np.array(ea2d.series("7", "rating"))
    eta = np.interp(Q, rate[:, 1], rate[:, 0])
    out = {names[-1]: eta}
    for k in range(len(names) - 2, -1, -1):
        a, b, ln = S[names[k]], S[names[k + 1]], D[names[k]] / sub
        ya, yb = (np.linspace(s[0, 0], s[-1, 0], 400) for s in (a, b))

        def mid(w):                                           # 2 つの断面の間の断面(w = 1 が下流)
            s = np.c_[(1 - w) * (ya - ya[0]) + w * (yb - yb[0]), (1 - w) * np.interp(ya, a[:, 0], a[:, 1]) + w * np.interp(yb, b[:, 0], b[:, 1])]
            return s if off is None else level_off(s, off)
        for m in range(sub):
            s0, s1 = mid(1 - m / sub), mid(1 - (m + 1) / sub)
            A0, K0 = conveyance(s0, eta, two_d)
            lo, hi = eta - 0.5, eta + 3.0
            for _ in range(30):
                e = (lo + hi) / 2
                A1, K1 = conveyance(s1, e, two_d)
                up = e + Q**2 / (2 * G * A1**2) > eta + Q**2 / (2 * G * A0**2) + ln * Q**2 / 2 * (1 / K0**2 + 1 / K1**2)
                lo, hi = (lo, e) if up else (e, hi)
            eta = (lo + hi) / 2
        out[names[k]] = eta
    return out


def main():
    S, D = sections()
    names = list(S)
    out = [names, np.r_[0, np.cumsum([D[k] for k in names[:-1]])], [S[k][:, 1].min() for k in names]]
    head = ["section", "dist_m", "bed_m"]
    for Q in FLOWS:
        a, b, c = backwater(Q, False), backwater(Q, True), [backwater(Q, True, off=v) for v in (0, 5, 10, 15)]
        out += [[a[k] for k in names], [b[k] for k in names], [np.mean([v[k] for v in c]) for k in names]]
        head += ["%s_%d" % (n, Q) for n in ("1d", "2d", "2d20")]
    ea2d.write_reference(HERE, "river", head, np.array(out).T)


if __name__ == "__main__":
    main()
