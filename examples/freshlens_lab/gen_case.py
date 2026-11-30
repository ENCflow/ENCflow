#!/usr/bin/env python3
"""examples/freshlens_lab の入力(海域マスク)を data/ に書く。make が呼ぶ。

模擬帯水層(仕切板の間 2.2 m × 奥行き 0.8 m)を平面の帯で表す。行(南北)が水槽の幅方向で、
北端と南端の 1 行が塩水貯留槽(海域マスク)。海側境界の水頭は海のセル中心で効くので、仕切板を
海のセル中心に置き、陸の行は仕切板の間 2.2 m を Δx で割った数から 1 を引いた数(Δx = 0.05 m で
43 行。陸のセル中心は仕切板から Δx, 2Δx, …, 2.2 − Δx)。列(東西)が水槽の奥行き 0.8 m。

  data/sw_tank.txt     Δx = 0.05 m、16 列 × 45 行(降雨 68 mm/h・4.5 時間の実験の再現)
  data/sw_tank10.txt   Δx = 0.1 m、8 列 × 23 行(論文 §5.2 の 1/10 の降雨の定常)
"""
import os

os.makedirs('data', exist_ok=True)


def write(name, nx, nland):
    ny = nland + 2
    with open(os.path.join('data', name), 'w') as f:
        for j in range(ny):
            v = '1' if j in (0, ny - 1) else '0'
            f.write(' '.join([v] * nx) + '\n')
    print(f'gen_case: data/{name}: {nx} columns x {ny} rows ({nland} land rows)')


write('sw_tank.txt', 16, 43)
write('sw_tank10.txt', 8, 21)
