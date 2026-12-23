#!/usr/bin/env python3
# test/suspbeta の入力生成
#   水路(構成 bp・lo・hi・rn・mix): 南北に長い幅 1 セルの水路を 3 本、乾いた地盤で隔てて並べる。勾配は同じで、
#     水深と粗度が違う(下の CH)。北端の区間流入が Manning の等流の流量、南辺は自由流出。
#     格子の端に接する列に置くと自由流出の出口が絞られるので、両端にも乾いた地盤の列を置く
#       python3 make_init.py z > zinit.txt / h > hinit.txt / n > rn.txt
#   池(構成 pool・pmix の組): 東が開いた 41 m 四方の池。西と北の縁が 1 m 高い岸で、水面に盛り上がりを置いて崩す
#       python3 make_init.py pz > zpool.txt / ph > hpool.txt
# 定数は param_*.txt・Check_suspbeta.py と対で保守する
import math
import sys

NX, NY, DX = 7, 260, 1.0
S, Z0, BANK, NBANK = 0.002, 10.0, 2.0, 0.03        # 河床勾配、北端の高さ、水路の間の地盤の高さ(河床から)と粗度
CH = [(2, 0.1, 0.030), (4, 0.05, 0.020), (6, 0.1, 0.015)]   # 水路 A・B・C の (列 i, 等流水深 m, 粗度 n)
Q = [h ** (5.0 / 3.0) * math.sqrt(S) / n for _, h, n in CH]   # Manning の等流の単位幅流量 (m2/s)

PN, PH0, PAMP, PRAD = 41, 0.4, 0.6, 12.0           # 池: 一辺のセル数、静水の深さ (m)、水の山の高さ・半径 (m)
PEDGE, PBANK = 6, 1.2                              # 岸の幅(セル)と高さ (m)


def channel(kind):
    for j in range(1, NY + 1):
        zc = Z0 - S * (j - 0.5) * DX
        row = {"z": [zc + BANK] * NX, "h": [0.0] * NX, "n": [NBANK] * NX}[kind]
        for i, h, n in CH:
            row[i - 1] = {"z": zc, "h": h, "n": n}[kind]
        print(" ".join("%.6f" % v for v in row))


def pool(kind):
    for j in range(1, PN + 1):
        row = []
        for i in range(1, PN + 1):
            bank = i <= PEDGE or j <= PEDGE
            r = math.hypot(i - 18.0, j - 18.0)
            hump = PAMP * 0.5 * (1.0 + math.cos(math.pi * r / PRAD)) if r < PRAD else 0.0
            row.append(PBANK if kind == "pz" and bank else 0.0 if kind == "pz" or bank else PH0 + hump)
        print(" ".join("%.6f" % v for v in row))


if __name__ == "__main__":
    if sys.argv[1] in ("z", "h", "n"):
        channel(sys.argv[1])
    elif sys.argv[1] in ("pz", "ph"):
        pool(sys.argv[1])
    else:                                          # 流量の表示(param_*.txt の inflow_val の値)
        print(" ".join("%.7f" % q for q in Q))
