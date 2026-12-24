#!/usr/bin/env python3
"""ea_2d_benchmark/test1(切り離された窪地への浸水と排水)の入力と、感度のケースの設定を作る

  python3 make_inputs.py     input/(10 m 格子)・input_dx20/・input_dx5/ と、param_<ケース>.txt を書く

長さ 700 m・幅 100 m の斜面。報告書の指定どおりの縦断(公式データの 2 m の地形)を、セルの中心で読む。西の端の外側に、与えた
水位を持たせる 1 列を足す(ENCflow の水位の境界は、領域の中のセルの水位を決める)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402


def build(name, dx):
    nx, ny = round(700 / dx), round(100 / dx)
    g = ea2d.Grid(-dx, 0.0, nx + 1, ny, dx)
    z, m = np.interp(g.X, *ea2d.profile("1", "profile", "x_m", "z_m")), np.ones((ny, nx + 1), bool)
    ea2d.write(os.path.join(HERE, name), g, z, m, ea2d.bilin(g, m, ea2d.points("1")),
               bc=ea2d.bound("stage", [(1, j + 1) for j in range(ny)], ea2d.series("1", "level_m")))
    return {"nx": g.nx, "ny": g.ny, "dx": "%g" % dx, "dy": "%g" % dx, "dt": "%g" % (0.2 * dx)}


def main():
    build("input", 10.0)
    for dx in (20.0, 5.0):
        ea2d.write_param(HERE, "dx%g" % dx, build("input_dx%g" % dx, dx), "input_dx%g" % dx)
    ea2d.write_param(HERE, "li", {"f_govequation": 1}, note={"力学波(浅水流方程式。既定)": "局所慣性方程式(移流項なし)"})


if __name__ == "__main__":
    main()
