#!/usr/bin/env python3
"""test/diffusion の、仮想壁面のある 2 つの構成の入力を作る(Run.sh・Run_MPI.sh が呼ぶ。Python の標準ライブラリだけ)。

  python3 make_walls.py    data_wall/ と data_still/ に地図(海側・河道・区画のマスク、初期の水位)を書く

  wall   param.txt と同じ水路に、水路に沿う海岸堤防を 1 本立てる。ジェットの片側を切り離し、壁で反射する解析解と比べる
  still  陸の静水を、水の動く 3 つの区画(川・水田・海側)と、3 種類の壁(堤防・畦畔・海岸堤防)で隔てる。陸の水が動かない
         ことを見る
行の番号 j は入力のファイルの先頭行(北)が 1。Check_analytic.py と Fig.py が、ここの幾何の定数を使う。
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# wall: 行 J_WALL + 1 から南が海側(fn_seaside)。壁は行 J_WALL と J_WALL + 1 の間
NX_WALL, NY_WALL, J_WALL = 200, 101, 41

# still: 行の範囲(北から)。水田の区画は東西の端の列に置けない(区画は格子の外周のセルに置けない)ので、端の列は陸
NX_STILL, NY_STILL = 24, 40
RIVER, PLOT, SEA = (1, 14), (19, 23), (29, 40)
E_STILL, E_STEP = 1.0, 0.1    # 初期の水位 (m) と、動く区画の西の半分の上乗せ (m)


def kind(i, j):
    """still のセル (i, j) の種類。"""
    if j <= RIVER[1]:
        return "river"
    if j >= SEA[0]:
        return "sea"
    if PLOT[0] <= j <= PLOT[1] and 2 <= i <= NX_STILL - 1:
        return "plot"
    return "land"


def eta(i, j):
    """still の初期の水位。陸は水平、動く区画は西の半分が高い。"""
    return E_STILL + (E_STEP if kind(i, j) != "land" and i <= NX_STILL // 2 else 0.0)


def put(path, nx, ny, fun):
    os.makedirs(os.path.dirname(os.path.join(HERE, path)), exist_ok=True)
    with open(os.path.join(HERE, path), "w") as f:
        for j in range(1, ny + 1):
            f.write(" ".join(str(fun(i, j)) for i in range(1, nx + 1)) + "\n")


if __name__ == "__main__":
    put("data_wall/ssw.txt", NX_WALL, NY_WALL, lambda i, j: int(j > J_WALL))
    put("data_still/eta.txt", NX_STILL, NY_STILL, lambda i, j: "%.1f" % eta(i, j))
    put("data_still/rw.txt", NX_STILL, NY_STILL, lambda i, j: int(kind(i, j) == "river"))
    put("data_still/ssw.txt", NX_STILL, NY_STILL, lambda i, j: int(kind(i, j) == "sea"))
    put("data_still/plot.txt", NX_STILL, NY_STILL, lambda i, j: int(kind(i, j) == "plot"))
    print("make_walls: wrote data_wall/ and data_still/")
