#!/usr/bin/env python3
"""examples/river_bank_storage の入力を data/ に書く(make が呼ぶ)。

洪水で川の水位が上がると川の水が河岸の帯水層へ入り、水位が下がると川へ戻る(河岸貯留)。河道に直交する 1 列の
断面で、北端の 1 行が河道(水位規定セル)、その南が河岸の帯水層。

  data/z_<谷>.txt、sd_<谷>.txt、rw_<谷>.txt   地盤高・土層厚・河道マスク(行列の並びは先頭行が北端 = 河道)
      wide         Δy = 5 m、河岸 600 行(3000 m。広い谷。端は地下水の分水界)
      narrow       Δy = 5 m、河岸 40 行(200 m。狭い谷。端は谷壁)
      narrow_fine  Δy = 2.5 m、河岸 80 行(200 m。narrow の格子を半分にしたもの)
  data/stage_<洪水>.txt   河道の水位の時系列(分, m)
      1d    10 日目から 1 日の余弦形の洪水波(ピーク +3 m)。10 分ごとの折れ線
      30d   10 日目から 30 日の余弦形の高い水位(同じピーク)。1 時間ごとの折れ線
      none  洪水なし(平水のまま)

河道のセルは河床 19 m・帯水層の底 −1 m(飽和すると厚さ 20 m = 河岸の飽和帯厚。河道が帯水層を貫く理想化)、
河岸は地表 25 m・帯水層の底 0 m。初めの地下水位 20 m は gw_sat0 = 0.8(param)で与える。
"""
import math
import os

OUT = 'data'
ZR, SDR = 19.0, 20.0      # 河床 (m)、河道のセルの土層厚 (m)(帯水層の底 −1 m)
ZB, SDB = 25.0, 25.0      # 河岸の地表 (m)、河岸の土層厚 (m)(帯水層の底 0 m)
ETA0, H0 = 20.0, 3.0      # 平水の水位 (m)、洪水の水位の上昇量 (m)
T0 = 10 * 86400.0         # 洪水の始まり (s)(初めの 10 日は平水のまま)
TEND = 130 * 86400.0      # 計算の終わり (s)
VALLEYS = {'wide': 600, 'narrow': 40, 'narrow_fine': 80}   # 河岸の行数
FLOODS = {'1d': (86400.0, 144), '30d': (30 * 86400.0, 720)}  # 継続時間 (s)、折れ線の区間数


def write_matrix(path, rows, fmt):
    with open(path, 'w') as f:
        for r in rows:
            f.write(' '.join(fmt % v for v in r) + '\n')


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, nb in VALLEYS.items():
        ny = 1 + nb
        write_matrix(os.path.join(OUT, f'z_{name}.txt'), [[ZR if j == 0 else ZB] for j in range(ny)], '%.3f')
        write_matrix(os.path.join(OUT, f'sd_{name}.txt'), [[SDR if j == 0 else SDB] for j in range(ny)], '%.3f')
        write_matrix(os.path.join(OUT, f'rw_{name}.txt'), [[1 if j == 0 else 0] for j in range(ny)], '%d')
    for name, (tau, npt) in FLOODS.items():
        with open(os.path.join(OUT, f'stage_{name}.txt'), 'w') as f:
            f.write('%.4f %.6f\n' % (0.0, ETA0))
            for k in range(npt + 1):
                t = T0 + k * tau / npt
                f.write('%.4f %.6f\n' % (t / 60.0, ETA0 + 0.5 * H0 * (1.0 - math.cos(2.0 * math.pi * k / npt))))
            f.write('%.4f %.6f\n' % (TEND / 60.0 + 60.0, ETA0))
    with open(os.path.join(OUT, 'stage_none.txt'), 'w') as f:
        f.write('%.4f %.6f\n%.4f %.6f\n' % (0.0, ETA0, TEND / 60.0 + 60.0, ETA0))
    print(f'gen_case: wrote {OUT}/ (valleys {", ".join(VALLEYS)}; floods {", ".join(FLOODS)}, none)')


if __name__ == '__main__':
    main()
