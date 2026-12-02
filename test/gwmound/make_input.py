#!/usr/bin/env python3
"""test/gwmound の入力を書く。Run.sh・Run_MPI.sh が頭で呼ぶ。

長方形の浸透域の下にできる地下水の盛り上がり(groundwater mound)の検定(developer.md §161)。
平らな地表の真ん中の長方形にだけ一定の強さの雨を降らせ、全量を浸透させて(Green-Ampt の一定浸透能 >
雨の強さ)、帯水層の地下水位の盛り上がりの成長(5 日)と減衰(その後 10 日)を、Hantush (1967) の線形化した
解と比べる。

  帯水層   底 0 m・地表 25 m(土層厚 25 m)、初めの地下水位 20 m(飽和帯厚 h_i = 20 m。gw_sat0 = 0.8)
  格子     120 列 × 120 行(Δx = Δy = 10 m。1200 m 四方)
  浸透域   中央の 6 列 × 10 行(x 方向 60 m × y 方向 100 m。セルの縁にそろえる)
  雨       浸透域だけに 48 mm/日(2 mm/h)。0〜5 日

  data_gwmound/recharge.txt   雨の分布 (mm/日。浸透域 48、ほか 0)。地盤高・土層厚は param の一様値
"""
import os

OUT = 'data_gwmound'
NX = NY = 120          # 列数・行数
DX = 10.0              # セルの大きさ (m)
I1, I2 = 58, 63        # 浸透域の列(1 から数える。x = 570〜630 m)
J1, J2 = 56, 65        # 浸透域の行(1 から数える。北から。北の縁から 550〜650 m)
W_MMD = 48.0           # 雨 (mm/日)


def write_matrix(path, rows, fmt):
    with open(path, 'w') as f:
        for r in rows:
            f.write(' '.join(fmt % v for v in r) + '\n')


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for j in range(1, NY + 1):
        rows.append([W_MMD if (I1 <= i <= I2 and J1 <= j <= J2) else 0.0 for i in range(1, NX + 1)])
    write_matrix(os.path.join(OUT, 'recharge.txt'), rows, '%.1f')
    print(f'make_input: {NX} x {NY} cells, recharge area {(I2 - I1 + 1) * DX:.0f} m x {(J2 - J1 + 1) * DX:.0f} m, '
          f'{W_MMD} mm/day')


if __name__ == '__main__':
    main()
