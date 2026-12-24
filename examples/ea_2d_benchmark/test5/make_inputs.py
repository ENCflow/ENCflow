#!/usr/bin/env python3
"""ea_2d_benchmark/test5(谷の氾濫)の入力と、感度のケースの設定を作る

  python3 make_inputs.py     input/ と、param_<ケース>.txt を書く

50 m 格子の地盤高は、公式データ(10 m)のセルの中心の値(data_ea2013/test5_z.csv.gz)。上流の端の流入の線(長さ 263 m)は格子に
対して 45° なので、線に接する 4 つのセルへ、流量を等分して入れる
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402

LINE = ((232596.797, 830479.5), (232782.953, 830293.5))       # 流入の線の両端(公式データの Test5BC_polyline)


def main():
    h, rows = ea2d.cell_table("test5_z.csv.gz")
    dx = 50.0
    g = ea2d.Grid(float(h["x0"]), float(h["y0"]), int(h["nx"]), int(h["ny"]), dx)
    z = np.full((g.ny, g.nx), np.nan)
    for r in rows:
        z[int(r["j"]) - 1, int(r["i"]) - 1] = float(r["z_m"])
    m = np.isfinite(z)
    a, b = np.array(LINE)
    t = (b - a) / np.hypot(*(b - a))
    s, r = (g.X - a[0]) * t[0] + (g.Y - a[1]) * t[1], (g.X - a[0]) * t[1] - (g.Y - a[1]) * t[0]
    k = m & (s > -dx / 4) & (s < np.hypot(*(b - a)) + dx / 4) & (abs(r) < 0.75 * dx)
    ea2d.write(os.path.join(HERE, "input"), g, z, m, ea2d.bilin(g, m, ea2d.points("5")),
               bc=ea2d.bound("source", [(i + 1, j + 1) for j, i in zip(*np.nonzero(k))], ea2d.series("5", "inflow_m3s")))
    ea2d.check_grid(HERE, g)
    ea2d.write_param(HERE, "4nb", enc=ea2d.NB4)
    ea2d.write_param(HERE, "li", {"f_govequation": 1}, note={"力学波(浅水流方程式。既定)": "局所慣性方程式(移流項なし)"})


if __name__ == "__main__":
    main()
