#!/usr/bin/env python3
# test/vegturb の入力生成
#   水路(構成 ik・vr・mx・bl・mb): 南北に長い幅 1 セルの水路 A・B・C を、乾いた地盤で隔てて並べる。北端の区間流入が等流の
#     流量、南端は等流水深の水位規定(ik・vr・mx)か自由流出(bl・mb)。A は木がなく、B と C は木の本数密度と直径が違う
#     (下の TREE)。ik・bl・mb は北の NOPEN 行に木を置かず、そこから下流に置く。木の抗力を入れるのは vr だけ(ほかは
#     流れを等流に保って、砂に働くせん断だけを変える)
#   箱(構成 box・cons): 四方が壁の池。東に段(高さ BSTEP)があり、水の山が崩れて段を上る
#   使い方: python3 make_init.py(カレントに *.txt を書く。param_*.txt は手で書いたファイルで、上書きしない)
# 定数は param_*.txt・Check_vegturb.py と対で保守する
import math

NX, NY, DX = 7, 100, 50.0
S, Z0, BANK = 0.002, 20.0, 5.0                      # 河床勾配、北の端の高さ (m)、水路の間の地盤の高さ(河床から。m)
H, N = 1.0, 0.03                                    # 等流水深 (m)、流れの粗度
COLS = (2, 4, 6)                                    # 水路 A・B・C の列
TREE = ((0.0, 0.0), (0.1, 0.2), (0.3, 0.3))         # 本数密度 (本/m2)、幹の直径 (m)
CD = 1.25                                           # 幹の抗力係数
NOPEN = 30                                          # ik・bl・mb で木のない行の数(北から)
G = 9.8

BN, BDX, BSTEP, BX = 41, 1.0, 0.45, 26              # 箱: 一辺のセル数、格子幅 (m)、段の高さ (m)、段の始まる列
BH, BAMP, BRAD = 0.8, 0.6, 14.0                     # 箱の初期の水面 (m)、水の山の高さ・半径 (m)


def ct_of(nd, d):
    """幹の後流の乱れがせん断速度の 2 乗に足す分 c_t = 0.19 k_t/U²(k_t は Tanino と Nepf 2008 の式)"""
    phi = nd * math.pi * d * d / 4.0
    return 0.19 * 1.2 * (CD * phi / ((1.0 - phi) * math.pi / 2.0)) ** (2.0 / 3.0)


CT = [ct_of(*t) for t in TREE]                      # 水路 A・B・C の c_t
CDA = [CD * nd * d for nd, d in TREE]               # 水路 A・B・C の C_D·a (1/m)
VN = H ** (2.0 / 3.0) * math.sqrt(S) / N            # 木の抗力のない等流の流速 (m/s)
VD = [math.sqrt(G * S * H / (G * N * N / H ** (1.0 / 3.0) + 0.5 * a * H)) for a in CDA]   # 抗力を入れた等流の流速


def write(fn, rows, fmt="%.6f"):
    with open(fn, "w") as f:
        for r in rows:
            f.write(" ".join(fmt % v for v in r) + "\n")


def channel(val, other):
    """val(k, j) を水路 k に、other(j) を間の地盤に置く"""
    out = []
    for j in range(1, NY + 1):
        r = [other(j)] * NX
        for k, i in enumerate(COLS):
            r[i - 1] = val(k, j)
        out.append(r)
    return out


def bed(j):
    return Z0 - S * (j - 0.5) * DX


def zbox(i, j):
    """箱の地盤: 東の段と、ゆるい起伏"""
    return (BSTEP if i >= BX else 0.0) + 0.02 * math.sin(0.35 * i) * math.cos(0.27 * j)


def ctbox(i, j):
    """箱の c_t: 隣り合うセルで値が違う(円の外は 0)"""
    return 0.02 * (1.0 + math.sin(1.3 * i + 0.7 * j)) if (i - 22) ** 2 + (j - 20) ** 2 < 15 ** 2 else 0.0


if __name__ == "__main__":
    write("zinit.txt", channel(lambda k, j: bed(j), lambda j: bed(j) + BANK))
    write("hinit.txt", channel(lambda k, j: H, lambda j: 0.0))
    write("ct_half.txt", channel(lambda k, j: CT[k] if j > NOPEN else 0.0, lambda j: 0.0), "%.12e")
    write("ct_all.txt", channel(lambda k, j: CT[k], lambda j: 0.0), "%.12e")
    write("vd.txt", channel(lambda k, j: CDA[k], lambda j: 0.0))
    ii = range(1, BN + 1)
    box = [[zbox(i, j) for i in ii] for j in ii]
    write("zbox.txt", box, "%.8f")
    eta = [[BH + (BAMP * 0.5 * (1.0 + math.cos(math.pi * math.hypot(i - 15, j - 21) / BRAD))
                  if math.hypot(i - 15, j - 21) < BRAD else 0.0) for i in ii] for j in ii]
    write("hbox.txt", [[eta[j][i] - box[j][i] for i in range(BN)] for j in range(BN)], "%.8f")
    write("ctbox.txt", [[ctbox(i, j) for i in ii] for j in ii], "%.12e")
    print("make_init.py: c_t = %s in channels A, B, C" % ", ".join("%.6f" % c for c in CT))
    print("make_init.py: inflow (m3/s) without the drag %.7f, with the drag %s; stage at the south end %.4f m"
          % (H * VN * DX, ", ".join("%.7f" % (H * v * DX) for v in VD), bed(NY) + H))
