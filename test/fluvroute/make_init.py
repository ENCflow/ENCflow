#!/usr/bin/env python3
# test/fluvroute の入力生成(Check_fluvroute.py / param_*.txt と定数を対で保守。developer.md §152.3)
#   uni  : 谷底が全幅に広がる勾配 S の直線水路。南北の辺は側方 Neumann(外にも同じ水路が続く)なので、流れは
#          横断方向に一様。西の辺の全セルから区間流入、東の辺は自由流出。可動床(土層厚 SD0)
#   cross: 幅 W_CROSS セルの谷底(谷の中心へ横断勾配 CROSS)と 31° の谷壁の急勾配の水路。流入の横断の偏りから、
#          幾何の通過幅の配り方(fluv_route = 0)では 2 セル周期の市松状の河床の振動が育つ構成(§152.3)
#   box  : 閉じた箱(4 辺とも壁)の平らな可動床の上で、水深の段を崩す(ダム破壊流)。土砂の体積の保存を見る
#   step : 横断方向に一様な水路(南北の辺は壁)の途中で、河床が H_STEP だけ深くなる。流れに沿って水深が増える所で、辺の水の流量に
#          沿う配分が、幾何の配分と同じ量(q_b × 幅)の砂を下流へ運ぶことを見る(§152.8)
#   para : 格子に沿うまっすぐな水路(放物線の断面、一様な勾配。等流の水深から始める)。流れは曲がらないので、砂は横へ
#          動かず、断面の形が保たれるはず(§152.8)。下流の 100 m は水路の中だけを深くして、出てくる砂をためる
#   steep: 幅 1 セルの急なまっすぐな水路 4 本(勾配 S_T・川幅 W_T。等流の水深から始める)。流入口は平衡給砂、下流の端は
#          自由流出。流れも砂も一様なので、河床は動かないはず(河床勾配の項を足しても。§152.14)
#   python3 make_init.py <z|sd|h|mask|inflow> <uni|cross|box|step|para|steep> > file
#   python3 make_init.py <rw|width> steep > file       河道セル・川幅(4 本目の水路だけ)
#   python3 make_init.py bc <step|para|steep> > file   境界条件のファイル(区間流入。step・para は下流の辺の規定水位も)
import math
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
# step(MPM、d50 = D50_S)
NX_S, NY_S, DX_S = 80, 9, 10.0
S_S, N_S, Q_S, X_STEP, H_STEP, SD_S = 0.001, 0.03, 2.5, 400.0, 4.0, 20.0     # 勾配・粗度・単位幅流量 (m2/s)・段の位置・高さ (m)
D50_S = 0.002
H0_S = (Q_S * N_S / math.sqrt(S_S)) ** 0.6                                   # 段より上流の等流水深 (m)
# para(水面の半幅 B_P、中央の水深 D_P)
NX_P, NY_P, DX_P = 140, 22, 5.0
S_P, N_P, D_P, B_P, SD_P = 0.002, 0.03, 2.0, 30.0, 5.0
EDGE_P = 42.0                                                                # 計算する幅の半分 (m)
X_POOL, H_POOL, DH_P = 580.0, 8.0, 0.2                                       # 下流の深みの始まり・深さ・下流の水位の余裕 (m)
# steep(行 2・4・6・8 が水路。水深は hS = HS_T の等流)
NX_T, NY_T, DX_T = 100, 9, 10.0
S_T, W_T = (0.02, 0.01, 0.007, 0.01), (DX_T, DX_T, DX_T, 4.0)                # 水路ごとの勾配・川幅 (m)
HS_T, N_T, SD_T = 0.003, 0.04, 5.0                                           # 水深 × 勾配 (m)・粗度・土層厚 (m)


def grid(kind):
    if kind == "uni":
        return NX_U, NY_U
    if kind == "cross":
        return NX_C, NY_C
    return {"box": (NX_B, NY_B), "step": (NX_S, NY_S), "para": (NX_P, NY_P), "steep": (NX_T, NY_T)}[kind]


def steep_s(j):
    """steep の行 j の勾配(水路でない行は 0)"""
    return S_T[j // 2 - 1] if j % 2 == 0 else 0.0


def steep_q(j):
    """steep の行 j の等流の流量 (m3/s)"""
    return (HS_T / steep_s(j)) ** (5.0 / 3.0) * math.sqrt(steep_s(j)) / N_T * W_T[j // 2 - 1]


def width_of(kind, i, j):
    """steep の川幅 (m)(セルより狭い水路だけ。ほかは 0 = 幅を与えない)"""
    return W_T[j // 2 - 1] if j % 2 == 0 and W_T[j // 2 - 1] < DX_T else 0.0


def rw_of(kind, i, j):
    return 1 if width_of(kind, i, j) > 0.0 else 0


def para_n(j):
    """para の行 j の、水路の軸からの距離 (m)"""
    return (j - (NY_P + 1) / 2) * DX_P


def para_low(i, j):
    """para の下流の深み(100 m かけて深くする。水路の幅の中だけ)"""
    x = (i - 0.5) * DX_P
    return min(max((x - X_POOL) / 100.0, 0.0), 1.0) * H_POOL * max(1.0 - (para_n(j) / B_P) ** 2, 0.0)


def q_para():
    """para の等流の流量 (m3/s)(断面をそれぞれの水深の Manning 則で積分)"""
    m = 20000
    s = 0.0
    for k in range(m):
        y = (k + 0.5) / m
        s += (D_P * (1.0 - y * y)) ** (5.0 / 3.0)
    return 2.0 * s / m * B_P * math.sqrt(S_P) / N_P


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
    if kind == "step":
        x = (i - 0.5) * DX_S
        return 10.0 - S_S * x if x < X_STEP else 10.0 - S_S * X_STEP - H_STEP
    if kind == "para":
        return 100.0 - S_P * (i - 0.5) * DX_P + D_P * (para_n(j) / B_P) ** 2 - para_low(i, j)
    if kind == "steep":
        return 50.0 - steep_s(j) * (i - 0.5) * DX_T
    return Z_B


def sd_of(kind, i, j):
    if kind == "cross":
        jc = (NY_C + 1) // 2
        return SD0 if abs(j - jc) <= W_CROSS // 2 else 0.0
    if kind == "box":
        return SD_B
    if kind == "step":
        return SD_S
    if kind == "para":
        return SD_P if mask_of(kind, i, j) and (i - 0.5) * DX_P > 60.0 else 0.0
    if kind == "steep":
        return SD_T if mask_of(kind, i, j) else 0.0
    return SD0


def mask_of(kind, i, j):
    if kind == "steep":
        return 1 if j % 2 == 0 else 0
    return 1 if kind != "para" or abs(para_n(j)) <= EDGE_P else 0


def h_of(kind, i, j):
    if kind == "box":
        return H_HI if i <= NX_B // 2 else H_LO
    if kind == "step":
        x = (i - 0.5) * DX_S
        return H0_S if x < X_STEP else H0_S + H_STEP
    if kind == "para":
        low = para_low(i, j)
        if low > 0.0:
            return max(100.0 - S_P * (i - 0.5) * DX_P + D_P - z_of(kind, i, j), 0.0)
        return max(D_P * (1.0 - (para_n(j) / B_P) ** 2), 0.0) if mask_of(kind, i, j) else 0.0
    if kind == "steep":
        return HS_T / steep_s(j) if mask_of(kind, i, j) else 0.0
    return 0.0


def inflow_cells(kind):
    if kind == "uni":
        return [(1, j) for j in range(1, NY_U + 1)]
    if kind == "step":
        return [(1, j) for j in range(1, NY_S + 1)]
    if kind == "para":
        return [(1, j) for j in range(1, NY_P + 1) if h_of(kind, 1, j) > 0.05]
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
    if what == "bc" and kind == "steep":
        print("&list_bound_inflow")
        for n, j in enumerate([j for j in range(1, ny + 1) if mask_of(kind, 1, j)], 1):
            print("  inflow_cell(1:2,1,%d) = 1, %d" % (n, j))
            print("  inflow_val(1:2,1,%d) = 0, %.6f\n  inflow_val(1:2,2,%d) = 99999, %.6f\n  inflow_dist(%d) = 0"
                  % (n, steep_q(j), n, steep_q(j), n))
        print("/\n&list_bound_edge\n  f_bc_e = 1\n/")
        return
    if what == "bc":
        eta = 10.0 - S_S * X_STEP + H0_S if kind == "step" else 100.0 - S_P * (NX_P - 0.5) * DX_P + D_P + DH_P
        q = Q_S * NY_S * DX_S if kind == "step" else q_para()
        print("&list_bound_inflow\n  fn_inflow_cell(1) = 'inflow_%s.txt'" % kind)
        print("  inflow_val(1:2,1,1) = 0, %.6f\n  inflow_val(1:2,2,1) = 99999, %.6f" % (q, q))
        print("  inflow_dist(1) = %d\n/\n&list_bound_stage" % (0 if kind == "step" else 2))
        for n, j in enumerate([j for j in range(1, ny + 1) if mask_of(kind, nx, j)], 1):
            print("  stage_cell(:,1,%d) = %d, %d\n  stage_eta(%d) = %.6f" % (n, nx, j, n, eta))
        print("/")
        return
    f = {"z": z_of, "sd": sd_of, "h": h_of, "mask": mask_of, "rw": rw_of, "width": width_of}[what]
    d = {"step": "%.6f", "para": "%.6f", "steep": "%.6f"}.get(kind, "%.4f")
    if what in ("mask", "rw"):
        d = "%d"
    for j in range(1, ny + 1):
        print(" ".join(d % f(kind, i, j) for i in range(1, nx + 1)))


if __name__ == "__main__":
    main()
