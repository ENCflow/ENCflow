#!/usr/bin/env python3
# test/secsusp の入力生成と、Check_secsusp.py・Fig.py が共有する定数(param_*.txt と対で保守)
#   閉じた円環の水路(内径 RIN・外径 ROUT。領域の中心のまわり)に、一様な速さ U0 で回る流れを置く
#   (初期流速は本体のユーザールーチン vortex_cw・vortex_ccw)。河床は平ら(z = 0)で、初期の水面は
#   遠心力と釣り合う η(R) = (U0²/g) ln(R/RMID)(水深 H0 + η)。円環の外は領域マスクの外(壁)。
#   python3 make_init.py dims  → "nx ny"
#   python3 make_init.py mask  → 領域マスク(円環 = 1)
#   python3 make_init.py h     → 初期水深(円環の外は 0)
import sys, math

DX = 0.5                         # 格子間隔 (m)
RIN, ROUT = 12.0, 18.0           # 円環の内径・外径 (m)
H0, U0, G = 1.0, 0.5, 9.8        # 中央の半径の水深 (m)、初期の流速 (m/s)、重力加速度
RMID = 0.5 * (RIN + ROUT)
NX = NY = int(round(2 * (ROUT + 0.5) / DX))     # 円環の外に 1 セルの余白
XC = YC = NX * DX / 2                           # 領域の中心(添字の座標。x は i、y は j の増える向き)

# 浮遊砂と二次流の係数(param_*.txt の値。判定と図の理論値に使う)
N_MANNING = 0.012                # rn0
WF = 0.005                       # susp_wf (m/s)
NSTAR = 7.0                      # sec_nstar(既定)
KARMAN = 0.4                     # カルマン定数(本体の m_secflow と同じ)
POROSITY = 0.4                   # fluv_porosity
CK = {"on": 0.2, "ccw": 0.2, "off": 0.2, "ck": 0.8, "sat": 0.2, "cap": 0.2, "onf": 0.2, "satf": 0.2}  # susp_ck(ck のほかは既定 0.2)
BSAT, MSAT = 0.765, 4.5          # 二次流の飽和の補正 f(β) = [1 + (β/β_s)^m]^(−2/m) の β_s と m(本体の m_secflow と同じ。sat)
CMAX = 0.002                     # susp_cmax(cap)


def radius(i, j):
    """セル (i, j) の中心の、領域の中心からの距離 (m)"""
    return math.hypot((i - 0.5) * DX - XC, (j - 0.5) * DX - YC)


def inside(i, j):
    return RIN <= radius(i, j) <= ROUT


def h_of(i, j):
    if not inside(i, j):
        return 0.0
    return H0 + U0 ** 2 / G * math.log(radius(i, j) / RMID)


if __name__ == "__main__":
    kind = sys.argv[1]
    if kind == "dims":
        print(NX, NY)
    elif kind == "mask":
        for j in range(1, NY + 1):
            print(" ".join("1" if inside(i, j) else "0" for i in range(1, NX + 1)))
    elif kind == "h":
        for j in range(1, NY + 1):
            print(" ".join("%.6f" % h_of(i, j) for i in range(1, NX + 1)))
    else:
        sys.exit("usage: make_init.py dims|mask|h")
