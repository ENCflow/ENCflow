#!/usr/bin/env python3
"""ea_2d_benchmark/test1 の独立の解。result_ref/ に書く(20 秒ほど)

  python3 refs.py

地形が y 方向に一様なので、1 次元の浅水流方程式を、ENCflow とは別の方法(../swe1d.py の有限体積法)で解く。格子は 5 m
  series.csv      点 1・2 の水位と流速
  profiles.csv    縦断の図に使う時刻の水深
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402
from swe1d import swe1d  # noqa: E402

HOURS = (1, 2, 3, 4, 12, 13, 16, 20)                          # 縦断を書く時刻 (h)


def main():
    T, E = np.array(ea2d.series("1", "level_m")).T
    X = 5 * (np.arange(140) + 0.5)
    z = np.interp(X, *ea2d.profile("1", "profile", "x_m", "z_m"))
    o, P = swe1d(X, z, 5, 0.03, 72000, lambda t: 0.0, (400, 600), h0=np.maximum(9.7 - z, 0), stage=lambda t: np.interp(t / 60, T, E),
                 prof=[3600.0 * h for h in HOURS])
    ea2d.write_reference(HERE, "series", ("t_min", "level1", "speed1", "level2", "speed2"), o / [60, 1, 1, 1, 1])
    ea2d.write_reference(HERE, "profiles", ["x_m", "z_m"] + ["h_%dh" % h for h in HOURS], np.c_[X, z, np.array(P)[:, 0].T])


if __name__ == "__main__":
    main()
