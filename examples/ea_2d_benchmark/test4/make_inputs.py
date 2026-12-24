#!/usr/bin/env python3
"""ea_2d_benchmark/test4(平らな氾濫原を広がる水)の入力と、感度のケースの設定を作る

  python3 make_inputs.py     input/(5 m 格子)・input_dx10/ と、param_<ケース>.txt を書く

東西 1,000 m・南北 2,000 m の、標高 0 m の水平な面。西の端の中央の 20 m から水を入れる。ほかの縁は壁
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402


def build(name, dx):
    nx, ny, k = round(1000 / dx), round(2000 / dx), round(20 / dx)
    g = ea2d.Grid(0.0, 0.0, nx, ny, dx)
    m = np.ones((ny, nx), bool)
    ea2d.write(os.path.join(HERE, name), g, np.zeros((ny, nx)), m, ea2d.bilin(g, m, ea2d.points("4")),
               bc=ea2d.bound("inflow", [(1, ny // 2 - k // 2 + 1 + a) for a in range(k)], ea2d.series("4", "inflow_m3s")))
    return {"nx": g.nx, "ny": g.ny, "dx": "%g" % dx, "dy": "%g" % dx, "dt": "%g" % (0.1 * dx)}


def main():
    build("input", 5.0)
    kv = build("input_dx10", 10.0)                            # 近傍の数と支配方程式は、計算の軽い 10 m 格子で変える
    ea2d.write_param(HERE, "dx10", kv, "input_dx10")
    ea2d.write_param(HERE, "dx10_4nb", kv, "input_dx10", enc=ea2d.NB4)
    ea2d.write_param(HERE, "dx10_li", dict(kv, f_govequation=1), "input_dx10", note={"力学波(浅水流方程式。既定)": "局所慣性方程式(移流項なし)"})


if __name__ == "__main__":
    main()
