#!/usr/bin/env python3
"""V 字形の谷の標高を作り、data_valley/z_valley.txt に書く(チュートリアル 3: new_case の Step 3)。

使い方(ケースのディレクトリで):
    python3 make_valley.py

できるファイルは、セルの標高 (m) を並べた表です。1 行目がいちばん北の行、各行の先頭がいちばん西の
セルです。下の数字を書き換えると、大きさや傾きの違う谷になります。大きさ (nx, ny, dx) を変えたときは、
パラメータファイルの nx・ny・dx・dy も同じ値にしてください。
"""
import os

# 谷の形 / shape of the valley
nx, ny = 60, 41       # セルの数(東西, 南北)       / number of cells (west-east, north-south)
dx = 50.0             # セルの 1 辺の長さ (m)       / grid spacing (m)
z_outlet = 100.0      # 谷の出口(東の端)の標高 (m) / elevation of the outlet, at the east end (m)
slope_along = 0.01    # 谷底の傾き(東へ下がる)     / slope of the valley floor, falling to the east
slope_side = 0.10     # 両側の斜面の傾き             / slope of the two sides
j_floor = 21          # 谷底の行の番号(北から数える) / row number of the valley floor, from the north

os.makedirs("data_valley", exist_ok=True)
with open("data_valley/z_valley.txt", "w") as f:
    for j in range(1, ny + 1):                 # 北の行から順に / rows, from north to south
        row = []
        for i in range(1, nx + 1):             # 西のセルから順に / cells, from west to east
            z = z_outlet + slope_along * dx * (nx - i) + slope_side * dx * abs(j - j_floor)
            row.append(f"{z:.2f}")
        f.write(" ".join(row) + "\n")

print(f"wrote data_valley/z_valley.txt ({nx} columns x {ny} rows, grid spacing {dx:g} m)")
