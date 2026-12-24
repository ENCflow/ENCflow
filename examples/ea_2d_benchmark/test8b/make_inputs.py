#!/usr/bin/env python3
"""ea_2d_benchmark/test8b(満杯になった下水の幹線からの溢水)の入力と、感度のケースの設定を作る

  python3 make_inputs.py     input/ … と、param_<ケース>.txt を書く

地形・粗度係数・建物・管への流入は、公開データ(../data_test8/。../fetch_test8.py が取り寄せる)から作る(../town.py)。
半分以上を建物が占めるセルは、計算領域の外(穴)にする。マンホールは、管の底まで掘った 1 つのセルで、管に与える流量を
そこへ入れ、下流側の管を流れる流量を、セルの水位から求めた水位流量曲線で抜く(分水 &list_struct_diversion)
"""
import csv
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402
import town  # noqa: E402

D, N, ZI, ZO, L = 1.4, 0.017, 29.46, 23.49, 873.0             # 管: 直径、粗度係数、マンホールの管底高、下流端の管底高、下流側の長さ (m)
SHORT = {"tt": 12000, "dt_disp": 600}                         # 感度は 200 分まで(あふれた水が町を通り過ぎるまで)
NOTE = {"報告書が指定した 5 時間": "感度は 200 分まで"}


def pipe_rating():
    """マンホールの水位に対して、下流の管へ流れ込む流量: 入口の限界流量と、満管の流量の小さい方"""
    K = math.pi * D**2 / 4 * (D / 4)**(2 / 3) / N
    out = [(ZI, 0.0)]
    for e in np.r_[np.arange(ZI + 0.1, ZI + D + 0.01, 0.1), np.arange(31.0, 33.01, 0.25)]:
        th = 2 * math.acos(1 - 2 * min((e - ZI) / D, 0.999))
        A, T = D**2 / 8 * (th - math.sin(th)), D * math.sin(th / 2)
        out.append((e, min(A * math.sqrt(ea2d.G * A / T), K * math.sqrt(max(e - ZO - D, 0) / L))))
    return out


def pipe_inflow():
    """管の上流端に与える流量 [(分, m³/s)]"""
    with open(os.path.join(ea2d.DATA8, "pipe_inflow.csv")) as f:
        return [tuple(float(v) for v in r[:2]) for r in list(csv.reader(f))[1:] if r and r[0]]


def build(name, share=0.5):
    """share = 計算領域の外にする、セルの中で建物が占める割合(1 より大きければ、建物を無視する)"""
    g, z, rn = town.terrain(2.0)
    m, (i, j) = town.buildings(2.0) < share, g.cell(*town.MANHOLE)
    z[j - 1, i - 1] = ZI
    h0 = np.zeros(z.shape)
    h0[j - 1, i - 1] = 0.62                                   # 基底流量 1.6 m³/s のときの水深
    s = ("&list_struct_diversion\n" + ea2d.cells("div_in_cell", 1, [(i, j)])
         + "".join("  div_rule(:,%d,1) = %.3f, %.4f\n" % (n, a, b) for n, (a, b) in enumerate(pipe_rating(), 1)) + "/\n")
    ea2d.write(os.path.join(HERE, name), g, z, m, ea2d.bilin(g, m, town.POINTS) + [("MH", i, j, 1.0)], rn=rn, h0=h0, files={"structure.txt": s},
               bc=ea2d.bound("source", [(i, j)], pipe_inflow()))
    return g


def main():
    ea2d.check_grid(HERE, build("input"))
    for c, share in (("nobld", 2.0), ("bld25", 0.25)):
        build("input_" + c, share)
        ea2d.write_param(HERE, c, SHORT, "input_" + c, note=NOTE)
    ea2d.write_param(HERE, "4nb", SHORT, enc=ea2d.NB4, note=NOTE)


if __name__ == "__main__":
    main()
