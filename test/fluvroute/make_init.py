#!/usr/bin/env python3
# test/fluvroute の入力生成(Check_fluvroute.py / param_*.txt と定数を対で保守。developer.md §152.3)
#   uni  : 谷底が全幅に広がる勾配 S の直線水路。南北の辺は側方 Neumann(外にも同じ水路が続く)なので、流れは
#          横断方向に一様。西の辺の全セルから区間流入、東の辺は自由流出。可動床(土層厚 SD0)
#   cross: 幅 W_CROSS セルの谷底(谷の中心へ横断勾配 CROSS)と 31° の谷壁の急勾配の水路。流入の横断の偏りから、
#          従来の幾何の配分(fluv_route = 0)では 2 セル周期の市松状の河床の振動が育つ構成(§152.3)
#   box  : 閉じた箱(4 辺とも壁)の平らな可動床の上で、水深の段を崩す(ダム破壊流)。土砂の体積の保存を見る
#   python3 make_init.py <z|sd|h|inflow> <uni|cross|box> > file
import sys

# uni
NX_U, NY_U, DX = 60, 9, 20.0
S_U, Z0, SD0 = 0.01, 100.0, 2.0
# cross
NX_C, NY_C = 100, 15
W_CROSS, CROSS, WALL = 7, 0.01, 0.6
# box
NX_B, NY_B, DX_B = 40, 20, 10.0
Z_B, H_HI, H_LO, SD_B = 10.0, 2.0, 0.5, 1.0


def grid(kind):
    if kind == "uni":
        return NX_U, NY_U
    if kind == "cross":
        return NX_C, NY_C
    return NX_B, NY_B


def z_of(kind, i, j):
    """セル (i, j) の地盤高(i, j は 1 始まり。j は北から)"""
    if kind == "uni":
        return Z0 + S_U * (NX_U - i + 0.5) * DX
    if kind == "cross":
        jc = (NY_C + 1) // 2
        half = W_CROSS // 2
        dj = abs(j - jc)
        zb = Z0 + S_U * (NX_C - i + 0.5) * DX
        if dj <= half:
            return zb + CROSS * dj * DX
        return zb + CROSS * half * DX + WALL * (dj - half) * DX
    return Z_B


def sd_of(kind, i, j):
    if kind == "cross":
        jc = (NY_C + 1) // 2
        return SD0 if abs(j - jc) <= W_CROSS // 2 else 0.0
    if kind == "box":
        return SD_B
    return SD0


def h_of(kind, i, j):
    if kind == "box":
        return H_HI if i <= NX_B // 2 else H_LO
    return 0.0


def inflow_cells(kind):
    if kind == "uni":
        return [(1, j) for j in range(1, NY_U + 1)]
    jc = (NY_C + 1) // 2
    half = W_CROSS // 2
    return [(1, j) for j in range(jc - half, jc + half + 1)]


def main():
    what, kind = sys.argv[1], sys.argv[2]
    if what == "inflow":
        for i, j in inflow_cells(kind):
            print(i, j)
        return
    nx, ny = grid(kind)
    f = {"z": z_of, "sd": sd_of, "h": h_of}[what]
    for j in range(1, ny + 1):
        print(" ".join("%.4f" % f(kind, i, j) for i in range(1, nx + 1)))


if __name__ == "__main__":
    main()
