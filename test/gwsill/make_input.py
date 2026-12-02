#!/usr/bin/env python3
"""test/gwsill の入力を書く。Run.sh・Run_MPI.sh が頭で呼ぶ。

淡塩2層の地下の塩水 zone の、帯水層の底の段の敷居(f_salt_sill。developer.md §154)の検定。南北に長い
3 列の帯(Δx = 20 m)で、北端の 2 行が海(海域マスク。潮位 0 m の固定)、その南に海側の帯水層 5 行・
止水壁 1 行・内陸の帯水層 10 行。帯水層は底 −20 m・地表 +5 m。止水壁は、壁の行の帯水層の底を天端
−1.0 m まで上げて表す(土層厚 = 地表 − 天端 = 6 m。塩水浸入阻止型の地下ダムのように天端が海面より低い)。

初めは陸の全域で海面(0 m)まで塩水(壁の行は天端から 0 m まで)。涵養で淡水が帯水層の上にたまり、
内陸の淡水が天端を越えて海側へ流れる。内陸の塩水は、天端より上の分だけが壁を越えられる。

  data_gwsill/{sw,z,sd,hgs0}.txt   海域マスク・地盤高・土層厚・初期の塩水(Sy × (0 − 底))

行列の並びは先頭行が北端。
"""
import os

OUT = 'data_gwsill'
NX = 3            # 列数(東西)
NSEA = 2          # 海の行数(北端)
NSEAWARD = 5      # 海側の帯水層の行数
NINLAND = 10      # 内陸の帯水層の行数
SY = 0.2          # 有効間隙率
BASE = -20.0      # 帯水層の底 (m)
GROUND = 5.0      # 地表 (m)
CREST = -1.0      # 止水壁の天端 (m)


def write_matrix(path, rows, fmt):
    with open(path, 'w') as f:
        for r in rows:
            f.write(' '.join(fmt % v for v in r) + '\n')


def main():
    os.makedirs(OUT, exist_ok=True)
    ny = NSEA + NSEAWARD + 1 + NINLAND
    jwall = NSEA + NSEAWARD
    sea = [[1 if j < NSEA else 0 for _ in range(NX)] for j in range(ny)]
    z = [[(-5.0 if j < NSEA else GROUND) for _ in range(NX)] for j in range(ny)]
    sd = []
    hgs0 = []
    for j in range(ny):
        if j < NSEA:
            sd.append([1.0] * NX)
            hgs0.append([0.0] * NX)
        elif j == jwall:
            sd.append([GROUND - CREST] * NX)          # 止水壁: 帯水層の底を天端まで上げる
            hgs0.append([SY * (0.0 - CREST)] * NX)
        else:
            sd.append([GROUND - BASE] * NX)
            hgs0.append([SY * (0.0 - BASE)] * NX)
    write_matrix(os.path.join(OUT, 'sw.txt'), sea, '%d')
    write_matrix(os.path.join(OUT, 'z.txt'), z, '%.3f')
    write_matrix(os.path.join(OUT, 'sd.txt'), sd, '%.3f')
    write_matrix(os.path.join(OUT, 'hgs0.txt'), hgs0, '%.5f')
    print(f'make_input: {ny} rows (sea {NSEA}, seaward aquifer {NSEAWARD}, wall row {jwall + 1}, inland {NINLAND})')


if __name__ == '__main__':
    main()
