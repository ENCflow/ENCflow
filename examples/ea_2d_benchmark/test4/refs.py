#!/usr/bin/env python3
"""ea_2d_benchmark/test4 の独立の解。result_ref/ に書く(1 分ほど)

  python3 refs.py

水が流入口を中心とする半円に広がるとみると、半径方向の 1 次元の浅水流方程式になる(セルの境界の長さ = πr)。これを、ENCflow とは
別の方法(../swe1d.py の有限体積法。格子 2.5 m)で解く。流入口は、幅 20 m と同じ長さの半円(半径 6.4 m)に置き換える。水が反対側の
縁(1,000 m)に届く前の 3 時間まで
  series.csv      出力点までの距離での、水深と流速
  profile.csv     1 時間後と 3 時間後の、水深と流速の半径方向の分布
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402
from swe1d import swe1d  # noqa: E402

DX, R0 = 2.5, 20 / np.pi


def main():
    T, Q = np.array(ea2d.series("4", "inflow_m3s")).T
    rf = R0 + DX * np.arange(round((1200 - R0) / DX) + 1)     # セルの境界の半径
    X = (rf[1:] + rf[:-1]) / 2
    P = ea2d.points("4")
    R = [np.hypot(x, y - 1000) for _, x, y in P]
    o, F = swe1d(X, np.zeros(len(X)), DX, 0.05, 10800, lambda t: np.interp(t / 60, T, Q), R, face=np.pi * rf, area=np.pi / 2 * (rf[1:]**2 - rf[:-1]**2),
                 prof=(3600, 10800))
    ea2d.write_reference(HERE, "series", ["t_min"] + [k + n for n, *_ in P for k in ("level", "speed")], o / np.r_[60, np.ones(2 * len(P))])
    ea2d.write_reference(HERE, "profile", ("r_m", "h_1h", "u_1h", "h_3h", "u_3h"), np.c_[X, F[0][0], F[0][1], F[1][0], F[1][1]])


if __name__ == "__main__":
    main()
