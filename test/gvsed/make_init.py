#!/usr/bin/env python3
# test/gvsed の入力の生成(Check_gvsed.py・param_*.txt と定数を対で保守)
#   地形: 転置した遷緩点つき斜面 20 × 60 セル(Δx = 1 m。test/dbmix と同じ)。流れは j 方向(南向き)で、MPI の
#   帯の界面を横切る。y < YB で tanθ = ST、それより下流は平坦(z = 0)。
#   家屋の空隙率 gv(gv.txt): 斜面と平坦部に散らばる家屋のセル(0.5)と、平坦部の一続きの家屋の区画(0.3)。
#   瞬時流動化の崩壊深(dbinit.txt): 斜面の崩壊域(家屋のセルを含む)で、一様な土層 SD0 の全層。
#   python3 make_init.py   z_slope.txt・gv.txt・dbinit.txt を書く
NX, NY, DX = 20, 60, 1.0
ST, YB = 0.4, 40.0
SD0 = 0.3                         # 一様な土層厚 (m。param_*.txt の sd0 と対)
RI1, RI2, RJ1, RJ2 = 5, 16, 5, 16  # 崩壊域: i ∈ [RI1, RI2]、j ∈ [RJ1, RJ2](test/dbmix と同じ)
GV_HOUSE, GV_BLOCK = 0.5, 0.3


def z_of(j):
    y = (j - 0.5) * DX
    return ST * (YB - y) if y < YB else 0.0


def gv_of(i, j):
    if 44 <= j <= 52 and 6 <= i <= 14:          # 平坦部の一続きの家屋の区画
        return GV_BLOCK
    if (i + 2 * j) % 5 == 0:                     # 散らばる家屋のセル(5 セルに 1 つ)
        return GV_HOUSE
    return 1.0


def in_patch(i, j):
    return RI1 <= i <= RI2 and RJ1 <= j <= RJ2


if __name__ == "__main__":
    with open("z_slope.txt", "w") as f:
        for j in range(1, NY + 1):
            f.write(" ".join("%.6f" % z_of(j) for i in range(NX)) + "\n")
    with open("gv.txt", "w") as f:
        for j in range(1, NY + 1):
            f.write(" ".join("%.2f" % gv_of(i, j) for i in range(1, NX + 1)) + "\n")
    with open("dbinit.txt", "w") as f:
        for j in range(1, NY + 1):
            f.write(" ".join("%.3f" % (SD0 if in_patch(i, j) else 0.0) for i in range(1, NX + 1)) + "\n")
