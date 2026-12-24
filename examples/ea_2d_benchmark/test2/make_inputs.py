#!/usr/bin/env python3
"""ea_2d_benchmark/test2(窪地の氾濫)の入力と、感度のケースの設定を作る

  python3 make_inputs.py     input/(20 m 格子)・input_dx10/ と、param_<ケース>.txt を書く

2 km 四方の地形は、公式データ(2 m)のセルの中心の値(data_ea2013/test2_z20.csv.gz・test2_z10.csv.gz)。北に領域の外の 1 行を足す
(流入のセルは北西の角にあり、角のセルの北の辺からは入れないため)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402

K = 4                                                         # 窪地は 500 m おきに K × K 個
SHORT = {"tt": 43200, "dt_disp": 2160}                        # 感度は 12 時間まで(比べる窪地が満ちるまで)
NOTE = {"報告書が指定した 48 時間": "感度は 12 時間まで"}


def lines(n):
    """隣り合う窪地の間(500 m ごとの区切り。n セル)を通る流量の測線: 東向き 12 本(西から、南から)、南向き 12 本(同)"""
    j = lambda k: n * (K - k) + 1                             # 区切りの線 y = 500 k m のすぐ北の行
    east = [(n * a, j(b), n * a, j(b + 1) + 1) for a in range(1, K) for b in range(K)]
    south = [(n * a + 1, j(b), n * (a + 1), j(b)) for a in range(K) for b in range(1, K)]
    return east + south


def build(name, dx):
    n = round(2000 / dx)
    z = np.array([[float(v) for v in r.values()] for r in ea2d.table("test2_z%d.csv.gz" % round(dx))])
    g = ea2d.Grid(0.0, 0.0, n, n + 1, dx)
    z, m = np.vstack([np.full((1, n), ea2d.DRY), z]), np.ones((n + 1, n), bool)
    m[0] = False
    ea2d.write(os.path.join(HERE, name), g, z, m, ea2d.bilin(g, m, ea2d.points("2")),
               bc=ea2d.bound("inflow", [(1, j + 2) for j in range(round(100 / dx))], ea2d.series("2", "inflow_m3s")), lines=lines(round(500 / dx)))
    return {"nx": g.nx, "ny": g.ny, "dx": "%g" % dx, "dy": "%g" % dx, "dt": "%g" % (0.2 * dx)}


def main():
    build("input", 20.0)
    ea2d.write_param(HERE, "dx10", dict(build("input_dx10", 10.0), **SHORT), "input_dx10", note=NOTE)
    ea2d.write_param(HERE, "4nb", SHORT, enc=ea2d.NB4, note=NOTE)
    ea2d.write_param(HERE, "li", dict(SHORT, f_govequation=1), note=dict(NOTE, **{"力学波(浅水流方程式。既定)": "局所慣性方程式(移流項なし)"}))


if __name__ == "__main__":
    main()
