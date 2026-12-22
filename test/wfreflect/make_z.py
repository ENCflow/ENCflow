#!/usr/bin/env python3
"""wfreflect の対称な地形 z_full.txt・z_half.txt を書く(Python 標準ライブラリのみ)

Δx = Δy = 5 m。全体は 48 × 48 セル、半分はその北半分の 48 × 24 セル(同じ値の行)。
  - 一様勾配 1/50 の海浜: z = −4 + x/50(x は西の辺からのセルの中心の距離。z = 0 が x = 200 m)
  - 浅瀬: 高さ 1.2 m、半径 25 m のガウス形の盛り上がりを x = 60 m、全体の南北の中央
    (北の辺から 120 m = 行 24 と 25 の境)に置く
全体は南北の中央の線で対称で、半分の領域の南の辺がその線になる。添字は 1 始まり、
j は南向き(ファイルの 1 行目が北の端)。
"""
import math

NX, NY = 48, 48
DX = DY = 5.0


def z(i, j):
    x = (i - 0.5) * DX
    yn = (j - 0.5) * DY                      # 北の辺からの距離
    return -4.0 + x / 50.0 + 1.2 * math.exp(-((x - 60.0) ** 2 + (yn - 120.0) ** 2) / 25.0 ** 2)


def write(name, ny):
    with open(name, "w") as f:
        for j in range(1, ny + 1):
            f.write(" ".join("%8.4f" % z(i, j) for i in range(1, NX + 1)) + "\n")


write("z_full.txt", NY)
write("z_half.txt", NY // 2)
