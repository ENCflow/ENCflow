#!/usr/bin/env python3
"""wfcurrent の地形 z.txt・z_rot.txt(test/wfshoal と同じ断面)と、砂の崖 z_bluff.txt・z_bluffn.txt を書く(Python 標準ライブラリのみ)

一様勾配 1/80 の海浜。西(i = 1)が沖、東の x = 1100 m が汀線で、その東は陸。
セル中心 x_i = (i − 0.5)Δx、z = (x − 1100)/80(Δx = 10 m なので z は 1/16 の
倍数 = 10 進 4 桁で厳密)。沖の端(i = 1)の水深は 13.6875 m。
z_rot.txt は同じ断面を時計回りに 90° 回した格子(8 列 × 120 行。北 j = 1 が沖、南が陸。
param_rot.txt。W・E の側方 Neumann と y 方向の外力の符号の検定)。
z_bluff.txt は param_bluff.txt の地形(40 列 × 8 行、Δx = 5 m): 水深 4 m の平らな底の東、x > 150 m に砂の崖が
立つ。崖の上の高さは行ごとに変える(北の行 0 m から、南へ 0.2 m ずつ高くなり 1.4 m)。
z_bluffn.txt は param_bluffn.txt の地形で、同じ形の、どの行も高さ 0.8 m の崖。
"""
NX, NY, DX = 120, 8, 10.0
XS, SLOPE = 1100.0, 1.0 / 80.0
NXB, NSEA, DEPB, DTOP = 40, 30, 4.0, 0.2   # 崖の地形の列数・海の列数・海の深さ・行ごとの高さの差
HTOP = 0.8                                 # z_bluffn.txt の崖の高さ(どの行も同じ)


def z(i):
    return ((i + 0.5) * DX - XS) * SLOPE


with open("z.txt", "w") as f:
    for j in range(NY):
        f.write(" ".join("%9.4f" % z(i) for i in range(NX)) + "\n")

with open("z_rot.txt", "w") as f:
    for i in range(NX):
        f.write(" ".join("%9.4f" % z(i) for _ in range(NY)) + "\n")

with open("z_bluff.txt", "w") as f:
    for j in range(NY):
        f.write(" ".join("%9.4f" % (-DEPB if i < NSEA else DTOP * j) for i in range(NXB)) + "\n")

with open("z_bluffn.txt", "w") as f:
    for j in range(NY):
        f.write(" ".join("%9.4f" % (-DEPB if i < NSEA else HTOP) for i in range(NXB)) + "\n")
