#!/usr/bin/env python3
"""test/recordxy の入力を書く。Run.sh・Run_MPI.sh が頭で呼ぶ。

計測(fn_record)のプローブと測線の CSV の見出しの座標の検定(developer.md §163)。同じセルを、セル番号で
指定した計算と、そのセルの中心の実座標で指定した計算で、見出しの x・y(測線は xR, yR, xL, yL)が同じ実座標
(x 東・y 北が正)になり、同じセルを記録することを確かめる。地理参照のないローカル座標(南西端が原点)と、
地理参照のある投影座標系の絶対座標(bil + hdr)と、経緯度(度)の格子(bil + hdr)の 3 通り。

  格子      8 列 × 12 行、Δx = 100 m、Δy = 50 m(縦横の大きさを変えて x と y の取り違えも見つける)。地表は平ら(10 m)
  初期水深  セル (i, j) に 1.0 + 0.01 i + 0.1 j (m)(j は北の行から 1)。記録の最初の行の水深から、記録したセルが分かる
  地理参照  北西隅の外縁が (500000, 4000600)。ULXMAP・ULYMAP は北西隅のセルの中心 (500050, 4000575)
  経緯度    北西隅の外縁が東経 140°・北緯 44°、セルの大きさ 0.00125° × 0.00045°(北緯 44° でほぼ 100 m × 50 m)。
            ULXMAP・ULYMAP は北西隅のセルの中心 (140.000625, 43.999775)

  data_recordxy/hinit.txt             ローカル座標の初期水深(行列テキスト。先頭行が北)
  data_recordxy/z.bil・z.hdr          地理参照の地盤高(float32、リトルエンディアン)
  data_recordxy/hinit.bil・hinit.hdr  地理参照の初期水深
  data_recordxy/z_ll.bil・z_ll.hdr、hinit_ll.bil・hinit_ll.hdr  経緯度の格子の地盤高と初期水深(値は上と同じ)
"""
import os
import struct

OUT = 'data_recordxy'
NX, NY = 8, 12                    # 列数・行数
DX, DY = 100.0, 50.0              # セルの大きさ (m)
XUL, YUL = 500000.0, 4000600.0    # 地理参照: 北西隅の外縁 (m)
LON0, LAT0 = 140.0, 44.0          # 経緯度の格子: 北西隅の外縁 (度)
DLON, DLAT = 0.00125, 0.00045     # 経緯度の格子のセルの大きさ (度)
Z0 = 10.0                         # 地表 (m)


def h0(i, j):
    """セル (i, j) の初期水深 (m)。i は西の列から、j は北の行から 1"""
    return 1.0 + 0.01 * i + 0.1 * j


def write_bil(stem, rows, xul=XUL, yul=YUL, csx=DX, csy=DY):
    """bil と hdr を書く。(xul, yul) は北西隅の外縁、(csx, csy) はセルの大きさ(hdr の ULXMAP・ULYMAP はセルの中心)"""
    with open(os.path.join(OUT, stem + '.bil'), 'wb') as f:
        for r in rows:
            f.write(struct.pack('<%df' % len(r), *r))
    with open(os.path.join(OUT, stem + '.hdr'), 'w') as f:
        f.write('NCOLS %d\nNROWS %d\nNBANDS 1\nNBITS 32\nPIXELTYPE FLOAT\nBYTEORDER I\nLAYOUT BIL\n'
                'XDIM %.9f\nYDIM %.9f\nULXMAP %.9f\nULYMAP %.9f\n'
                % (NX, NY, csx, csy, xul + 0.5 * csx, yul - 0.5 * csy))


def main():
    os.makedirs(OUT, exist_ok=True)
    hrows = [[h0(i, j) for i in range(1, NX + 1)] for j in range(1, NY + 1)]
    with open(os.path.join(OUT, 'hinit.txt'), 'w') as f:
        for r in hrows:
            f.write(' '.join('%.2f' % v for v in r) + '\n')
    write_bil('z', [[Z0] * NX for _ in range(NY)])
    write_bil('hinit', hrows)
    ll = dict(xul=LON0, yul=LAT0, csx=DLON, csy=DLAT)
    write_bil('z_ll', [[Z0] * NX for _ in range(NY)], **ll)
    write_bil('hinit_ll', hrows, **ll)
    print('make_input: %d x %d cells (dx = %.0f m, dy = %.0f m), georeferenced copies with the NW corner at (%.0f, %.0f)'
          ' and at (%.0f E, %.0f N; cells %.5f x %.5f deg)' % (NX, NY, DX, DY, XUL, YUL, LON0, LAT0, DLON, DLAT))


if __name__ == '__main__':
    main()
