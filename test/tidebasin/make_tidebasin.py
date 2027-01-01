#!/usr/bin/env python3
"""test/tidebasin の入力を作る(Python の標準ライブラリだけ)。

  python3 make_tidebasin.py     このフォルダーに tb_*.txt を書く

海盆は 30 列 × 8 行(5 m のセル)。西の端は壁で、東の外側に、水位を与える列(海のセル 3 列か、水位規定セル 1 列)が付く。
底は −2 m で、岸に沿って(南北に)振幅 AMP の正弦 1 波のむらがある。周期境界の構成(_p)は、北と南の端に、反対側の 3 行の写しを
付ける。水位は、周期 T の余弦で 0 m から −1 m まで下がって戻る(5 秒ごとの点の間は、直線で補間される)。
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
NXB, NY = 30, 8         # 海盆の列と行
DX = 5.0                # セルの大きさ (m)
H0 = 2.0                # 平均の水深 (m)
AMP = 0.02              # 底のむらの振幅 (m)
T = 1800.0              # 潮の周期 (s)
FALL = 1.0              # 潮の下がる高さ (m)
TT = 2 * T              # 計算する時間 (s)
KNOT = 5.0              # 水位の時系列の間隔 (s)
NSEA = 3                # 海のセルの列の数
NCOPY = 3               # 周期境界の写しの行の数
CONFIGS = ('sea_n', 'stage_n', 'sea_p', 'stage_p')


def level(t):
    """与える水位 (m)"""
    return -0.5 * FALL * (1.0 - math.cos(2.0 * math.pi * t / T))


def dlevel(t):
    """与える水位の変わる速さ (m/s)"""
    return -FALL * math.pi / T * math.sin(2.0 * math.pi * t / T)


def given(name):
    """水位を与える列の数"""
    return NSEA if name.startswith('sea') else 1


def copies(name):
    """北と南の端に付ける写しの行の数"""
    return NCOPY if name.endswith('_p') else 0


def bed(j):
    """海盆の行 j(0 = 北の端)の底の標高 (m)"""
    return -H0 + AMP * math.sin(2.0 * math.pi * (j + 0.5) / NY)


def write(name, lines):
    with open(os.path.join(HERE, name), 'w') as f:
        f.write('\n'.join(lines) + '\n')


def main():
    for c in CONFIGS:
        nc, nx = copies(c), NXB + given(c)
        rows = range(-nc, NY + nc)
        write('tb_z_%s.txt' % c, [' '.join(['%.6f' % bed(j)] * nx) for j in rows])
        if c.startswith('sea'):
            write('tb_sw_%s.txt' % c, [' '.join(['0'] * NXB + ['1'] * NSEA)] * len(rows))
        else:
            write('tb_cell_%s.txt' % c, ['%d %d' % (nx, j + nc + 1) for j in range(NY)])
    knots = [KNOT * k for k in range(int(round(TT / KNOT)) + 1)]
    write('tb_level.txt', ['%.6f %.6f' % (t / 60.0, level(t)) for t in knots])
    write('tb_tide.txt', ['&list_tide', '  titype = 2', '  hsea0 = %.1f' % H0, '  dt_tiupdate = 0.005']
          + ['  tival(1:2,%d) = %.6f, %.6f' % (k + 1, t / 60.0, level(t)) for k, t in enumerate(knots)] + ['/'])


if __name__ == '__main__':
    main()
