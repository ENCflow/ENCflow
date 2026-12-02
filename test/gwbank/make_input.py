#!/usr/bin/env python3
"""test/gwbank の入力を書く。Run.sh・Run_MPI.sh が頭で呼ぶ。

洪水による河岸貯留(bank storage)の検定(developer.md §157)。河道に直交する 1 列の帯で、北端の 1 行が
河道(水位規定セル)、その南が河岸の帯水層。河道の水位を 1 日の余弦形の洪水波で上げ下げし、帯水層に
入って戻る水(河岸貯留)と地下水位を、Cooper & Rorabaugh (1963)(河床の抵抗なし)と Hall & Moench
(1972)(半透水性の河岸)の解と比べる。

  帯水層   底 0 m・地表 40.0 m(土層厚 40 m)、初めの地下水位 39.0 m(飽和帯厚 b = 39 m)
  河道     河床 38.5 m(平水の水深 0.5 m)、河道のセルの帯水層の底は −0.5 m(土層厚 39 m)。
           飽和した河道のセルの飽和帯厚 39 m = 河岸の b で、河道が帯水層を貫く理想化に当たる
  格子     1 列 × 201 行(Δx = Δy = 5 m。河道 1 行 + 河岸 200 行 = 1000 m)
  洪水波   η(t) = 39.0 + (h0/2)(1 − cos 2πt/τ)(0 <= t <= τ)、その後 39.0。h0 = 0.5 m、τ = 1 日。
           10 分ごとの折れ線(水位規定セルの時系列は線形補間)

  data_gwbank/{z,sd,rw}.txt   地盤高・土層厚・河道マスク(行列の並びは先頭行が北端)
  data_gwbank/stage.txt        河道の水位の時系列(分, m)

初めの地下水位は gw_sat0 = 0.975(河岸の 40 m の 97.5 % = 39.0 m)で与える。河道のセルは同じ飽和度だと
38.025 m で、最初のステップの鉛直浸透で地表の水から満たされる(param の注記)。
"""
import math
import os

OUT = 'data_gwbank'
NX = 1            # 列数(河道に沿う向き。1 列の帯 = 河道に沿って一様)
NBANK = 200       # 河岸の行数
ZR, ZB = 38.5, 40.0      # 河床・河岸の地表 (m)
SDR, SDB = 39.0, 40.0    # 土層厚: 河道のセル(底 −0.5 m)・河岸(底 0 m)
ETA0 = 39.0       # 平水の水位 = 初めの地下水位 (m)
H0 = 0.5          # 洪水の水位の上昇量 (m)
TAU = 86400.0     # 洪水波の継続時間 (s)
TEND = 5 * 86400.0
NPT = 144         # 洪水波の折れ線の区間数(10 分ごと)


def write_matrix(path, rows, fmt):
    with open(path, 'w') as f:
        for r in rows:
            f.write(' '.join(fmt % v for v in r) + '\n')


def main():
    os.makedirs(OUT, exist_ok=True)
    ny = 1 + NBANK
    write_matrix(os.path.join(OUT, 'z.txt'), [[ZR if j == 0 else ZB] * NX for j in range(ny)], '%.3f')
    write_matrix(os.path.join(OUT, 'sd.txt'), [[SDR if j == 0 else SDB] * NX for j in range(ny)], '%.3f')
    write_matrix(os.path.join(OUT, 'rw.txt'), [[1 if j == 0 else 0] * NX for j in range(ny)], '%d')
    with open(os.path.join(OUT, 'stage.txt'), 'w') as f:
        for k in range(NPT + 1):
            t = k * TAU / NPT
            f.write('%.6f %.9f\n' % (t / 60.0, ETA0 + 0.5 * H0 * (1.0 - math.cos(2.0 * math.pi * t / TAU))))
        f.write('%.6f %.9f\n' % (TEND / 60.0 + 60.0, ETA0))
    print(f'make_input: {NX} x {ny} cells, flood wave {H0} m over {TAU / 3600:.0f} h ({NPT + 2} stage points)')


if __name__ == '__main__':
    main()
