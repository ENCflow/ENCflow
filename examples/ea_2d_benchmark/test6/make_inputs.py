#!/usr/bin/env python3
"""ea_2d_benchmark/test6(建物に当たるダム破壊の流れ)の入力と、6B・感度のケースの設定を作る

  python3 make_inputs.py     input_6a/・input_6a_dx0p05/・input_6b/ と、param_<ケース>.txt を書く

長さ 99 m・幅 3.6 m の水路(6A の寸法)。幅 1 m の門のあるダムと、斜めに置いた建物。側壁・ダム・建物は計算領域の外(穴)にする。
建物は、公式の地形と同じく、0.1 m のセルの階段で表す。6B は平面と水深が 20 倍(公式の地形では、側壁ぎわの底の盛り上がりの高さは
6A と同じ)。初期は、上流が水位 0.4 m、下流が 0.02 m(6B は 8 m・0.4 m)の水平な水面。側壁ぎわの底は水路の中央より高いので、水深を
一様にすると、初めから波が立つ
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402


def build(name, dx, sc):
    """sc = 6A に対する寸法の倍率"""
    u = dx / sc                                               # 6A の長さでの格子間隔
    g = ea2d.Grid(-7.6 * sc, -1.8 * sc, round(99.1 / u), round(3.6 / u), dx)
    x, y = g.X / sc, g.Y / sc
    yb, zb = np.array(ea2d.profile("6", "section", "y_m", "z_m"))
    z = np.interp(y, yb[zb < 1], zb[zb < 1])                  # 公式の地形の、水路の縁の点にある側壁の高さ(10 m)は使わない
    m = ~((x > -0.8) & (x < 0) & (abs(y) > 0.5))
    for a, b in zip(*ea2d.profile("6", "building", "x_m", "y_m")):
        m &= ~((abs(x - a) < 0.05) & (abs(y - b) < 0.05))
    h0 = np.maximum(np.where(x < 0, 0.4, 0.02) * sc - z, 0) * m
    ea2d.write(os.path.join(HERE, name), g, z, m, ea2d.bilin(g, m, ea2d.points("6A", sc)), h0=h0)
    return {"nx": g.nx, "ny": g.ny, "dx": "%g" % dx, "dy": "%g" % dx}


def main():
    li = {"力学波(浅水流方程式。既定)": "局所慣性方程式(移流項なし)"}
    short, note = {"tt": 30, "dt_disp": 1.5}, {"報告書が指定した 2 分": "感度は 30 秒まで(計測のある時間)"}
    build("input_6a", 0.1, 1.0)
    fine = dict(build("input_6a_dx0p05", 0.05, 1.0), dt=0.005, **short)
    ea2d.write_param(HERE, "6a_dx0p05", fine, "input_6a_dx0p05", note=note)
    ea2d.write_param(HERE, "6a_4nb", short, enc=ea2d.NB4, note=note)
    ea2d.write_param(HERE, "6a_adv2", short, enc=ea2d.ADV2, note=note)
    ea2d.write_param(HERE, "6a_corner", short, enc=ea2d.CORNER, note=note)
    ea2d.write_param(HERE, "6a_li", dict(short, f_govequation=1), note=dict(note, **li))
    b = dict(build("input_6b", 2.0, 20.0), dt=0.05, tt=1800, dt_disp=90, dt_file=60, dt_recrd=1, rn0=0.05)
    nb = {"報告書が指定した 2 分": "報告書が指定した 30 分", "報告書が指定した時刻(1〜5・10・15・20・25・30 秒)を含む": "報告書が指定した時刻(1〜5・10・15・20 分)を含む",
          "上流が水位 0.4 m、下流が 0.02 m の水平な水面(6B は 20 倍)": "上流が水位 8 m、下流が 0.4 m の水平な水面"}
    ea2d.write_param(HERE, "6b", b, "input_6b", note=nb)
    ea2d.write_param(HERE, "6b_li", dict(b, tt=600, dt_disp=30, f_govequation=1), "input_6b",
                     note=dict(nb, **li, **{"報告書が指定した 2 分": "感度は 10 分まで"}))


if __name__ == "__main__":
    main()
