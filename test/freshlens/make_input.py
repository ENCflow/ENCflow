#!/usr/bin/env python3
"""test/freshlens の入力(海域マスク)を書く。Run.sh・Run_MPI.sh が頭で呼ぶ。

  data_freshlens/sw_circle.txt   円の島(半径 a = 1.1 m、Δx = 0.1 m、27 × 27)
  data_freshlens/sw_circle2.txt  同じ円の島の粗い格子(Δx = 0.2 m、15 × 15。収束の次数の確かめ)
  data_freshlens/sw_ellipse.txt  楕円の島(半軸 A = 2.2 m(東西)・B = 1.1 m(南北)、Δx = 0.1 m、49 × 27)

セル中心が島の中(x²/A² + y²/B² <= 1)なら陸、それ以外は海。行列の並びは先頭行が北端。
"""
import os

OUT = 'data_freshlens'


def write_mask(name, a, b, nx, ny, DX=0.1):
    ic, jc = nx // 2, ny // 2
    rows = []
    nland = 0
    for j in range(ny):
        row = []
        for i in range(nx):
            x = (i - ic) * DX
            y = (j - jc) * DX
            land = (x / a) ** 2 + (y / b) ** 2 <= 1.0 + 1e-9
            nland += land
            row.append('0' if land else '1')
        rows.append(' '.join(row))
    with open(os.path.join(OUT, name), 'w') as f:
        f.write('\n'.join(rows) + '\n')
    return nland


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    n1 = write_mask('sw_circle.txt', 1.1, 1.1, 27, 27)
    n2 = write_mask('sw_ellipse.txt', 2.2, 1.1, 49, 27)
    n3 = write_mask('sw_circle2.txt', 1.1, 1.1, 15, 15, DX=0.2)
    print(f'make_input: circle {n1} land cells, ellipse {n2} land cells, coarse circle {n3} land cells')
