#!/usr/bin/env python3
# test/rockfall の入力生成(Check_rockfall.py / param.txt と定数を対で保守)
#   zinit.txt: 平地(z = 0)の上の四角い台地(セルの中心が |x|, |y| <= HALF の 21 × 21 セル =
#              一辺 2 HALF + DX = 21 m、高さ ZTOP。垂直な自由面)。
#              四周壁の閉領域、水なし。自由面 ZTOP > 限界高さ H_c なので崩落し、
#              落下分が崖錐(安息角 PHI)として裾に広がる
#   --sea: 西側(x < XSEA)を海セル(sw = 1、z = 0)にし、台地の西壁が海に面する構成
#          (zinit_sea.txt / sw_sea.txt)。海へ落ちた分は系外へ出る(台帳 vsea)
#   --sdzero: 土層厚 0 の地図 sd_zero.txt(基岩版 rf_bedrock = 1。一様値 sd0 = 0 は
#          list_geoinfo が受け付けないのでファイルで与える)
#   --cone: 円錐の検定(rf_iso。§176)の zcone.txt: CONE_N × CONE_N セル(Δx = CONE_DX)の平地の上の
#          円錐(高さ CONE_H、勾配 CONE_S = 63°。頂は中央のセルの中心)。限界の勾配より急なので崩れる
#   --shoulder: 曲がった断面の台地の検定(rf_iso = 2。§176.11)の zshoulder.txt: CONE_N × CONE_N セルの平地の上の
#          軸対称の台地(中心は中央のセルの中心)。半径 SH_R1 まで高さ SH_ZT の平らな頂、SH_R2 まで凸の肩(放物線で
#          SH_DZ 下がり、勾配は 0 から 2 SH_DZ/(SH_R2 − SH_R1) = 1 へ)、その先は勾配 SH_SC(68°)の崖で平地まで
import math
import sys

NX, NY, DX = 41, 41, 1.0
ZTOP, HALF = 10.0, 10.0
XSEA = 10.0     # --sea: x < XSEA を海セルにする(台地の西端 x = NX/2 − HALF = 10.5 に接する)
CONE_N, CONE_DX, CONE_H, CONE_S = 81, 1.0, 40.0, 2.0   # --cone の円錐
SH_ZT, SH_R1, SH_R2, SH_DZ, SH_SC = 20.0, 10.0, 18.0, 4.0, 2.5   # --shoulder の台地(格子は円錐と同じ)


def z_of(i, j):
    x = (i - 0.5) * DX - NX / 2.0
    y = (j - 0.5) * DX - NY / 2.0
    return ZTOP if (abs(x) <= HALF and abs(y) <= HALF) else 0.0


def sea_of(i, j):
    return 1 if (i - 0.5) * DX < XSEA else 0


def cone_of(i, j):
    x = (i - 0.5) * CONE_DX - CONE_N * CONE_DX / 2.0
    y = (j - 0.5) * CONE_DX - CONE_N * CONE_DX / 2.0
    return max(CONE_H - CONE_S * math.hypot(x, y), 0.0)


def shoulder_r(r):
    """曲がった断面の台地の、中心からの距離 r (m) での高さ"""
    if r <= SH_R1:
        return SH_ZT
    if r <= SH_R2:
        return SH_ZT - SH_DZ * ((r - SH_R1) / (SH_R2 - SH_R1))**2
    return max(SH_ZT - SH_DZ - SH_SC * (r - SH_R2), 0.0)


def shoulder_of(i, j):
    x = (i - 0.5) * CONE_DX - CONE_N * CONE_DX / 2.0
    y = (j - 0.5) * CONE_DX - CONE_N * CONE_DX / 2.0
    return shoulder_r(math.hypot(x, y))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--sdzero":
        with open("sd_zero.txt", "w") as f:
            for j in range(1, NY + 1):
                f.write(" ".join("0.0" for i in range(1, NX + 1)) + "\n")
    elif len(sys.argv) > 1 and sys.argv[1] == "--cone":
        with open("zcone.txt", "w") as f:
            for j in range(1, CONE_N + 1):
                f.write(" ".join("%.6f" % cone_of(i, j) for i in range(1, CONE_N + 1)) + "\n")
    elif len(sys.argv) > 1 and sys.argv[1] == "--shoulder":
        with open("zshoulder.txt", "w") as f:
            for j in range(1, CONE_N + 1):
                f.write(" ".join("%.6f" % shoulder_of(i, j) for i in range(1, CONE_N + 1)) + "\n")
    elif len(sys.argv) > 1 and sys.argv[1] == "--sea":
        with open("zinit_sea.txt", "w") as f:
            for j in range(1, NY + 1):
                f.write(" ".join("%.6f" % (0.0 if sea_of(i, j) else z_of(i, j)) for i in range(1, NX + 1)) + "\n")
        with open("sw_sea.txt", "w") as f:
            for j in range(1, NY + 1):
                f.write(" ".join("%d" % sea_of(i, j) for i in range(1, NX + 1)) + "\n")
    else:
        for j in range(1, NY + 1):
            print(" ".join("%.6f" % z_of(i, j) for i in range(1, NX + 1)))
