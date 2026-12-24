#!/usr/bin/env python3
"""ea_2d_benchmark/test3(小さな障害を越える運動量の保存)の入力と、感度のケースの設定を作る

  python3 make_inputs.py     input/(5 m 格子)・input_dx2p5/・input_dx1p25/ と、param_<ケース>.txt を書く

長さ 300 m・幅 100 m。報告書の指定どおりの縦断(公式データの 2 m の地形)を、セルの中心で読む。北と南に領域の外の 1 行ずつを足す
(流入のセルの、北と南の辺からは入れないため)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402


def build(name, dx, kind="inflow"):
    nx, ny = round(300 / dx), round(100 / dx)
    g = ea2d.Grid(0.0, -dx, nx, ny + 2, dx)
    z, m = np.interp(g.X, *ea2d.profile("3", "profile", "x_m", "z_m")), np.ones((ny + 2, nx), bool)
    m[[0, -1]] = False
    ea2d.write(os.path.join(HERE, name), g, z, m, ea2d.bilin(g, m, ea2d.points("3")),
               bc=ea2d.bound(kind, [(1, j + 2) for j in range(ny)], ea2d.series("3", "inflow_m3s")))
    return {"nx": g.nx, "ny": g.ny, "dx": "%g" % dx, "dy": "%g" % dx, "dt": "%g" % (0.1 * dx)}


def main():
    build("input", 5.0)
    for dx, c in ((2.5, "dx2p5"), (1.25, "dx1p25")):
        ea2d.write_param(HERE, c, build("input_" + c, dx), "input_" + c)
    build("input_src", 5.0, "source")                         # 流入に速さを持たせず、水だけを同じセルに加える
    ea2d.write_param(HERE, "src", inp="input_src", note={"西の端の全幅からの流入(&list_bound_inflow)": "西の端のセルへ、速さのない水を加える(&list_bound_source)"})
    ea2d.write_param(HERE, "adv1", enc=ea2d.ADV1)
    ea2d.write_param(HERE, "adv2", enc=ea2d.ADV2)
    ea2d.write_param(HERE, "li", {"f_govequation": 1}, note={"力学波(浅水流方程式。既定)": "局所慣性方程式(移流項なし)"})
    for n in ("0.009", "0.011"):                              # 粗度係数を 10 % 変える
        ea2d.write_param(HERE, "n" + n.replace(".", "p"), {"rn0": n}, note={"マニングの粗度係数。報告書の指定": "マニングの粗度係数(指定は 0.01)"})


if __name__ == "__main__":
    main()
