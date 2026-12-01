#!/usr/bin/env python3
"""examples/tidal_aquifer の入力を data/ に書く(make が呼ぶ)。

琉球石灰岩の沿岸帯水層に似せた模式の帯水層(実在の地点の再現ではない)。地表 +5 m の平らな段丘で海岸は崖、
帯水層の底(島尻層群の泥岩の上面に当たる不透水の基盤)は −15 m。Δx = 20 m。

断面(1 次元の計算。西端の 2 列が海、その東が陸。3 行の帯):
  陸の長さ 2000 m(100 列)。東端は流れのない境界(地下水の分水界)。
  止水壁のある断面は、海岸から 300〜320 m の列(壁の列)の帯水層の底を天端 +1.0 m まで上げる
  (土層厚 = 地表 − 天端 = 4 m)。

平面(2 次元の計算。西端の 2 列が海、陸は東へ 600 m(30 列)、南北 1220 m(61 行)):
  海岸から 300〜320 m の列が止水壁。損傷した壁(gap)は、南北の中央の 3 行(60 m)で壁がない。

ファイル(行列の並びは先頭行が北端):
  sec_z.txt・sec_sw.txt                 断面の地盤高・海域マスク
  sec_sd_natural.txt・sec_sd_dam.txt    断面の土層厚(止水壁なし・あり)
  sec_hgs0_salt.txt・sec_hgs0_salt_dam.txt  断面の初期の塩水(陸の全域で海面まで塩水。塩水化した帯水層の計算。
                                        止水壁のある断面は壁の列が空)
  plan_z.txt・plan_sw.txt               平面の地盤高・海域マスク
  plan_sd_intact.txt・plan_sd_gap.txt   平面の土層厚(健全な壁・損傷した壁)
  plan_hgs0_intact.txt・plan_hgs0_gap.txt  平面の初期の塩水(海面まで全層が塩水。壁の列は空)
  pump_cells.txt                        貯留域の揚水のセル(断面の海岸から 500〜1500 m の 50 列 × 3 行)
  tide_30d.txt・tide_120d.txt・tide_plan.txt  潮位の &list_tide(M2 分潮、振幅 0.5 m、1 周期 36 点の折れ線。
                                        30 日・120 日・8 周期)
"""
import math
import os

OUT = 'data'
DX = 20.0
NSEA = 2
GROUND = 5.0
BASE = -15.0
SY = 0.2
CREST = 1.0
WALL_X = 300.0           # 止水壁の海側の面の、陸の西端からの距離 (m)
IWALL = NSEA + int(WALL_X / DX)
NLAND = 100              # 断面の陸の列数(2000 m)
NY_SEC = 3
NLAND_PLAN = 30          # 平面の陸の列数(600 m)
NY_PLAN = 61             # 平面の行数(1220 m)
GAP = 3                  # 損傷した壁の欠けた行数(60 m)
TM2 = 12.42 * 3600.0     # M2 分潮の周期 (s)
AMP = 0.5                # 潮位の振幅 (m)
NPC = 36                 # 1 周期の潮位の点の数(出力間隔 1242 s と同じ)


def write(path, rows, fmt):
    with open(os.path.join(OUT, path), 'w') as f:
        for r in rows:
            f.write(' '.join(fmt % v for v in r) + '\n')


def grids(nx, ny, wall_rows=None):
    """地盤高・海域マスク・土層厚(止水壁の行の集合 wall_rows。None なら壁なし)・初期の塩水"""
    z = [[(-5.0 if i < NSEA else GROUND) for i in range(nx)] for _ in range(ny)]
    sw = [[(1 if i < NSEA else 0) for i in range(nx)] for _ in range(ny)]
    sd = [[(1.0 if i < NSEA else GROUND - BASE) for i in range(nx)] for _ in range(ny)]
    hgs0 = [[(0.0 if i < NSEA else SY * (0.0 - BASE)) for i in range(nx)] for _ in range(ny)]
    if wall_rows is not None:
        for j in wall_rows:
            sd[j][IWALL] = GROUND - CREST          # 止水壁: 帯水層の底を天端まで上げる
            hgs0[j][IWALL] = 0.0                   # 天端(+1.0 m)は海面より高いので、壁の列に塩水はない
    return z, sw, sd, hgs0


def tide(path, ncyc):
    with open(os.path.join(OUT, path), 'w') as f:
        f.write('&list_tide\n  titype = 2\n  hsea0 = 1.0\n  dt_tiupdate = 0.5\n')
        for k in range(NPC * ncyc + 1):
            t = k * TM2 / NPC
            f.write('  tival(1:2,%d) = %.4f, %.6f\n' % (k + 1, t / 60.0, AMP * math.sin(2.0 * math.pi * t / TM2)))
        f.write('/\n')


def main():
    os.makedirs(OUT, exist_ok=True)
    nx = NSEA + NLAND
    z, sw, sd, hgs0 = grids(nx, NY_SEC)
    write('sec_z.txt', z, '%.3f')
    write('sec_sw.txt', sw, '%d')
    write('sec_sd_natural.txt', sd, '%.3f')
    write('sec_hgs0_salt.txt', hgs0, '%.4f')
    _, _, sd, hgs0 = grids(nx, NY_SEC, range(NY_SEC))
    write('sec_sd_dam.txt', sd, '%.3f')
    write('sec_hgs0_salt_dam.txt', hgs0, '%.4f')
    nx = NSEA + NLAND_PLAN
    jc = NY_PLAN // 2
    gap = range(jc - GAP // 2, jc - GAP // 2 + GAP)
    z, sw, sd, hgs0 = grids(nx, NY_PLAN, range(NY_PLAN))
    write('plan_z.txt', z, '%.3f')
    write('plan_sw.txt', sw, '%d')
    write('plan_sd_intact.txt', sd, '%.3f')
    write('plan_hgs0_intact.txt', hgs0, '%.4f')
    z, sw, sd, hgs0 = grids(nx, NY_PLAN, [j for j in range(NY_PLAN) if j not in gap])
    write('plan_sd_gap.txt', sd, '%.3f')
    write('plan_hgs0_gap.txt', hgs0, '%.4f')
    with open(os.path.join(OUT, 'pump_cells.txt'), 'w') as f:
        for i in range(NSEA + 25, NSEA + 75):       # 海岸から 500〜1500 m
            for j in range(NY_SEC):
                f.write('%d %d\n' % (i + 1, j + 1))
    tide('tide_30d.txt', int(round(30 * 86400 / TM2)) + 1)
    tide('tide_120d.txt', int(round(120 * 86400 / TM2)) + 1)
    tide('tide_plan.txt', 8)
    print(f'gen_case: wall column {IWALL + 1} (x = {WALL_X:.0f}-{WALL_X + DX:.0f} m from the coast), '
          f'crest {CREST:+.1f} m; plan gap rows {gap.start + 1}-{gap.stop}')


if __name__ == '__main__':
    main()
