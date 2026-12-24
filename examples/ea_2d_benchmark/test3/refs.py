#!/usr/bin/env python3
"""ea_2d_benchmark/test3 の独立の解。result_ref/ に書く(15 秒ほど)

  python3 refs.py

地形も流入も y 方向に一様なので、1 次元の浅水流方程式を、ENCflow とは別の方法(../swe1d.py の有限体積法)で解く。
格子 5・2.5・1・0.5 m で解き、答えが格子間隔によってどれだけ変わるかも見る(比べる相手は 0.5 m)。粗度係数を 10 % 変えた解も作る
  series_dx<格子>.csv    点 1・2 の水位と流速
  series_n<粗度>.csv     粗度係数を変えたときの、点 1・2 の水位と流速(0.5 m)
  profiles.csv           縦断の図に使う時刻の水深(0.5 m)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402
from swe1d import swe1d  # noqa: E402

GRIDS = (5, 2.5, 1, 0.5)
ROUGH = (0.009, 0.011)
SECONDS = (30, 50, 70, 90, 110, 140, 200, 600)                # 縦断を書く時刻 (s)


def main():
    T, Q = np.array(ea2d.series("3", "inflow_m3s")).T

    def solve(name, dx, n=0.01):
        X = dx * (np.arange(round(300 / dx)) + 0.5)
        z = np.interp(X, *ea2d.profile("3", "profile", "x_m", "z_m"))
        o, P = swe1d(X, z, dx, n, 900, lambda t: np.interp(t / 60, T, Q) / 100, (150, 250), dt_out=2, dtmax=0.5, prof=SECONDS)
        ea2d.write_reference(HERE, "series_" + name, ("t_min", "level1", "speed1", "level2", "speed2"), o / [60, 1, 1, 1, 1])
        return X, z, P
    for n in ROUGH:
        solve("n%g" % n, GRIDS[-1], n)
    for dx in GRIDS:
        X, z, P = solve("dx%g" % dx, dx)
    ea2d.write_reference(HERE, "profiles", ["x_m", "z_m"] + ["h_%ds" % s for s in SECONDS], np.c_[X, z, np.array(P)[:, 0].T])


if __name__ == "__main__":
    main()
