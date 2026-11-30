#!/usr/bin/env python3
"""examples/freshlens_island の入力を data/ に書く(make が呼ぶ)。

多良間島に似せた楕円の島: 石田ら(2010)の Fig. 3 の海岸線に当てはめた楕円(半軸 A = 2843 m(東西)・
B = 2055 m(南北)。面積 18.4 km²。実際の島は 19.75 km²)。格子は Δx = 200 m(33 × 25 セル)。
島の外は海(海域マスク)。

地形・帯水層の底(土層厚 = 地盤高 − 底)・初期の塩水の 3 通りの組を、海面(潮位)ごとに書く:

  cliff     地盤高 12 m の平らな段丘(海岸は崖。海面が上がっても海岸線は動かない)。底 −45 m
            (多良間島の琉球石灰岩の基底 −40〜−50 m)。多良間島に似せた基本の島
  shallow   cliff と同じで、底が −8 m(不透水の基盤が浅い仮想の島。淡水レンズの底が基盤に届く)
  low       地盤高が海岸 0.3 m から中央 2.3 m へ楕円半径に沿って直線に上がる低い島(仮想)。底 −45 m。
            海面が上がると、地盤高が海面以下の陸は海になる(海域マスクを海面ごとに作る)

ファイル名: data/{z,sd,sw,hgs0}_{地形}_{海面 cm}.txt(海面 cm は 0・50・100)。行列の並びは先頭行が北端。
初期の塩水 hgs0 は、陸のセルで海面まで全層が塩水(有効間隙率 × (海面 − 底))。
"""
import os

import numpy as np

A, B = 2843.5, 2055.4      # 楕円の半軸 (m)
DX = 200.0
NX, NY = 33, 25
SY = 0.17                  # 有効間隙率(石田ら 2010 が引く山田ら 2009 の平均 17.1 %)
VARIANTS = {
    #           地形      底 (m)
    'cliff': ('cliff', -45.0),
    'shallow': ('cliff', -8.0),
    'low': ('low', -45.0),
}
SEALEVELS = [0.0, 0.5, 1.0]


def grid():
    ic, jc = NX // 2, NY // 2
    x = (np.arange(NX) - ic) * DX
    y = (jc - np.arange(NY)) * DX          # 先頭行が北端
    X, Y = np.meshgrid(x, y)
    return np.sqrt((X / A) ** 2 + (Y / B) ** 2)


def main():
    os.makedirs('data', exist_ok=True)
    re = grid()
    island = re <= 1.0
    for name, (terrain, base) in VARIANTS.items():
        if terrain == 'cliff':
            z = np.where(island, 12.0, -5.0)
        else:
            z = np.where(island, 0.3 + 2.0 * (1.0 - re), -5.0)
        for h in SEALEVELS:
            tag = f'{name}_{int(round(h * 100)):03d}'
            sea = (~island) | (z <= h + 1e-9)
            sd = np.maximum(z - base, 1.0)
            hgs0 = np.where(sea, 0.0, SY * (h - base))
            np.savetxt(f'data/z_{tag}.txt', z, fmt='%.3f')
            np.savetxt(f'data/sd_{tag}.txt', sd, fmt='%.3f')
            np.savetxt(f'data/sw_{tag}.txt', sea.astype(int), fmt='%d')
            np.savetxt(f'data/hgs0_{tag}.txt', hgs0, fmt='%.4f')
            print(f'gen_case: {tag}: {int((~sea).sum())} land cells ({(~sea).sum() * DX * DX / 1e6:.2f} km2)')


if __name__ == '__main__':
    main()
