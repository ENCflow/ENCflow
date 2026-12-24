"""ea_2d_benchmark の Test 8A・8B に共通の、グラスゴーの市街地の入力(data_test8/ は fetch_test8.py が取り寄せる)"""
import os
import sys

import numpy as np

import ea2d

MANHOLE = (264896, 664747)                                    # 8A の流入点、8B のマンホール
POINTS = [(str(n), x, y) for n, (x, y) in enumerate(((264682, 664581), (264538, 664665), (264356, 664487), (264202, 664553), (264334, 664561),
          (264574, 664555), (264710, 664699), (264308, 664647), (264222, 664611)), 1)]      # 出力点(公式データの Test8Output.csv)


def raster(name):
    """data_test8/ の 0.5 m のラスタ(北の行から。欠測は nan)と南西の角"""
    p = os.path.join(ea2d.DATA8, name)
    if not os.path.exists(p):
        sys.exit("no %s: run python3 fetch_test8.py in examples/ea_2d_benchmark first" % p)
    with open(p) as f:
        h = {k.lower(): float(v) for k, v in (f.readline().split() for _ in range(6))}
        z = np.array([np.array(f.readline().split(), float) for _ in range(int(h["nrows"]))])
    return np.where(z == h["nodata_value"], np.nan, z), h["xllcorner"], h["yllcorner"]


def block(a, m):
    """m × m 個ずつの平均(欠測は除く)。北と東の余りは使わない"""
    r, c = a.shape[0] // m, a.shape[1] // m
    b = a[a.shape[0] - r * m:, :c * m].reshape(r, m, c, m)
    n = np.isfinite(b).sum((1, 3))
    return np.where(n > 0, np.nansum(b, axis=(1, 3)) / np.maximum(n, 1), np.nan)


def terrain(dx):
    """格子間隔 dx の (Grid, 地盤高 = 0.5 m の地形の平均, 粗度係数 = 半分以上が道路か歩道のセルは 0.02、ほかは 0.05)"""
    k = round(dx / 0.5)
    z5, x0, y0 = raster("dem.asc")
    z = block(z5, k)
    road = block(np.where(raster("manning.asc")[0] < 0.03, 1.0, 0.0), k) >= 0.5
    return ea2d.Grid(x0, y0, z.shape[1], z.shape[0], dx), z, np.where(road, 0.02, 0.05)


def buildings(dx):
    """セルの中で建物が占める割合"""
    return block(np.isfinite(raster("buildings.asc")[0]).astype(float), round(dx / 0.5))
