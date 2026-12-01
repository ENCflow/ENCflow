#!/usr/bin/env python3
"""test/gwtide の入力を書く。Run.sh・Run_MPI.sh が頭で呼ぶ。

沿岸帯水層の潮汐応答の検定(developer.md §155)。南北に長い 3 列の帯で、北端の 2 行が海(海域マスク)、
その南が陸の帯水層。帯水層は初めから海面まで全層が塩水で(淡塩2層の地下の塩水 zone と海側境界だけで海と
つながる)、涵養はない。潮位は M2 分潮(周期 12.42 h)の正弦を 1 周期 72 点の折れ線で与える。

  構成  帯水層(底・地表)        振幅  Δx    陸の行数  潮汐の周期数
  semi   底 −20 m・地表 +5 m      0.5 m  10 m  145      8   半無限の帯水層(陸の長さは減衰長の 12 倍)
  wall   同じ                     0.5 m  10 m  30       8   陸の南端で閉じた帯水層(長さは減衰長の 2.5 倍)
  dam    同じ                     0.5 m  10 m  51       8   wall の南に止水壁 1 行(帯水層の底を天端 +1.0 m まで上げる)と
                                                            内陸の帯水層 20 行を足したもの(地下ダムの止水壁を挟む潮汐応答)
  nonlin 底 −5 m・地表 +2 m       1.0 m  5 m   60       30  振幅が厚さの 1/5 の非線形の帯水層(長さは減衰長の 5 倍)

  data_gwtide/{sw,z,sd,hgs0}_<構成>.txt   海域マスク・地盤高・土層厚(地表 − 底)・初期の塩水(Sy × (0 − 底))
  data_gwtide/tide_<構成>.txt             潮位の &list_tide(param の fn_tide が読む)

行列の並びは先頭行が北端。
"""
import math
import os

OUT = 'data_gwtide'
NX = 3            # 列数(東西)
NSEA = 2          # 海の行数(北端)
SY = 0.2          # 有効間隙率
TM2 = 12.42 * 3600.0   # M2 分潮の周期 (s)
NPC = 72          # 1 周期の潮位の点の数(出力間隔 621 s と同じ)

CASES = {
    #         底 (m)  地表 (m)  振幅 (m)  陸の行数  周期数
    'semi': (-20.0, 5.0, 0.5, 145, 8),
    'wall': (-20.0, 5.0, 0.5, 30, 8),
    'dam': (-20.0, 5.0, 0.5, 51, 8),
    'nonlin': (-5.0, 2.0, 1.0, 60, 30),
}
DAM_ROW = 30        # 構成 dam の止水壁の行(陸の先頭から数えて 0 始まり。海側の帯水層は 30 行)
DAM_CREST = 1.0     # 構成 dam の止水壁の天端 (m)。満潮位 +0.5 m より高い


def write_matrix(path, rows, fmt):
    with open(path, 'w') as f:
        for r in rows:
            f.write(' '.join(fmt % v for v in r) + '\n')


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, (base, ground, amp, nland, ncyc) in CASES.items():
        ny = NSEA + nland
        sea = [[1 if j < NSEA else 0 for _ in range(NX)] for j in range(ny)]
        z = [[(-5.0 if j < NSEA else ground) for _ in range(NX)] for j in range(ny)]
        sd = [[(1.0 if j < NSEA else ground - base) for _ in range(NX)] for j in range(ny)]
        hgs0 = [[(0.0 if j < NSEA else SY * (0.0 - base)) for _ in range(NX)] for j in range(ny)]
        if name == 'dam':
            # 止水壁: 壁の行の帯水層の底を天端まで上げる(土層厚 = 地表 − 天端)。天端より下に水はない
            sd[NSEA + DAM_ROW] = [ground - DAM_CREST] * NX
            hgs0[NSEA + DAM_ROW] = [0.0] * NX
        write_matrix(os.path.join(OUT, f'sw_{name}.txt'), sea, '%d')
        write_matrix(os.path.join(OUT, f'z_{name}.txt'), z, '%.3f')
        write_matrix(os.path.join(OUT, f'sd_{name}.txt'), sd, '%.3f')
        write_matrix(os.path.join(OUT, f'hgs0_{name}.txt'), hgs0, '%.5f')
        # 潮位: 平均潮位 0 m から上げ潮で始める正弦。毎ステップ更新(dt_tiupdate = 0.1 分 ≤ dt = 9 s)
        with open(os.path.join(OUT, f'tide_{name}.txt'), 'w') as f:
            f.write('&list_tide\n  titype = 2\n  hsea0 = 1.0\n  dt_tiupdate = 0.1\n')
            for k in range(NPC * ncyc + 1):
                t = k * TM2 / NPC
                f.write('  tival(1:2,%d) = %.4f, %.6f\n' % (k + 1, t / 60.0, amp * math.sin(2.0 * math.pi * t / TM2)))
            f.write('/\n')
        print(f'make_input: {name}: {nland} land rows, amplitude {amp} m, {ncyc} tidal cycles')


if __name__ == '__main__':
    main()
