#!/usr/bin/env python3
"""ea_2d_benchmark/test8a(市街地の雨と 1 点からの流入)の入力と、感度のケースの設定を作る

  python3 make_inputs.py     input/(2 m 格子)・input_dx4/ … と、param_<ケース>.txt を書く

地形・粗度係数・流入は、公開データ(../data_test8/。../fetch_test8.py が取り寄せる)の 0.5 m のラスタを格子のセルに直したもの
(../town.py)。建物は、報告書の指定どおり無視する。雨は param.txt の &list_precip
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402
import town  # noqa: E402

SHORT = {"tt": 5400, "dt_disp": 270}                          # 4 m 格子で 1 つずつ変える感度は 90 分まで(2 つのピークが通り過ぎるまで)
NOTE = {"報告書が指定した 5 時間": "感度は 90 分まで"}


def build(name, dx):
    g, z, rn = town.terrain(dx)
    m = z == z
    with open(os.path.join(ea2d.DATA8, "inflow_8a.csv")) as f:
        q = [tuple(float(v) for v in r) for r in list(csv.reader(f))[1:]]
    ea2d.write(os.path.join(HERE, name), g, z, m, ea2d.bilin(g, m, town.POINTS), rn=rn, bc=ea2d.bound("source", [g.cell(*town.MANHOLE)], q))
    return g


def main():
    ea2d.check_grid(HERE, build("input", 2.0))
    g = build("input_dx4", 4.0)
    kv = dict(nx=g.nx, ny=g.ny, dx=4, dy=4, dt=0.5)
    ea2d.write_param(HERE, "dx4", kv, "input_dx4")            # 既定の計算と同じ 5 時間(最高水位の分布を比べる)
    kv.update(SHORT)
    ea2d.write_param(HERE, "dx4_4nb", kv, "input_dx4", enc=ea2d.NB4, note=NOTE)
    ea2d.write_param(HERE, "dx4_li", dict(kv, f_govequation=1), "input_dx4", note=dict(NOTE, **{"力学波(浅水流方程式。既定)": "局所慣性方程式(移流項なし)"}))


if __name__ == "__main__":
    main()
