#!/usr/bin/env python3
# test/uniflow の入力生成(Check_uniflow.py / param*.txt と定数を対で保守)
#   乾いた高い地盤(+BANK)に挟まれた幅 W セルの直線水路(勾配 S、西が高い)。
#   西端の区間流入 Q = q·W(q は Manning の等流水深 H0 に対応する単位幅流量)、
#   東辺は自由流出。長さ 1000 m のうち下流端の低下背水(〜250 m)を避けた
#   x = 400〜700 m で等流を測る。構成 w1_sc は同じ q を勾配 S_SC の幅 1 セルの水路に流す
#   射流の区間流入(初期水深は Manning の等流水深 H_SC。developer.md §89.25)
#   python3 make_init.py z W [sc] > zinit.txt / python3 make_init.py h W [sc] > hinit.txt
#   python3 make_init.py wall        壁の構成(wall・wall_land・wall_in・wall_off)の地図を wall_*.txt に書く:
#                                    勾配のある斜面を、東西に走る 7 本の帯に分け、帯の境に仮想壁面(川の堤防・水田の
#                                    畦畔・海岸堤防)を立てる。帯ごとに地盤・水深・粗度が違い、どの帯も等流水深から
#                                    静止して始める(developer.md §229)
import sys, math

NX, NY, DX = 1000, 20, 1.0
S, N, Z0, BANK, H0 = 0.002, 0.03, 10.0, 2.0, 0.5
Q_UNIT = H0 ** (5.0 / 3.0) * math.sqrt(S) / N      # Manning の単位幅流量 (m2/s)
X1, X2 = 400, 700                                   # 計測区間 (m)
S_SC, Z0_SC = 0.05, 60.0                            # 射流の構成の勾配・上流端の河床 (m)
H_SC = (Q_UNIT * N / math.sqrt(S_SC)) ** 0.6        # その Manning の等流水深 (m)


# 壁の構成(developer.md §229)。帯は北から (種類, 行数, 地盤の差 (m), 水深 (m), 粗度)
WNX, WDX, WS, WZ0, WT = 120, 10.0, 0.01, 50.0, 100.0        # 列数、格子幅 (m)、勾配、西端の地盤 (m)、計算時間 (s)
STRIPS = [("land", 3, 0.0, 0.6, 0.05), ("river", 5, -2.0, 1.5, 0.06), ("land", 5, 0.0, 1.0, 0.05),
          ("plot", 5, -0.3, 0.5, 0.06), ("land", 5, 0.2, 1.0, 0.05), ("sea", 5, -3.0, 2.0, 0.08), ("land", 3, 0.5, 0.7, 0.05)]
WX1, WX2 = 700, 850                                         # 計測区間 (m)。両端の辺の影響が届かない所


def strip_rows():
    """帯ごとの行番号(北から 1 始まり)の範囲 (j1, j2)。"""
    out, j = [], 1
    for s in STRIPS:
        out.append((j, j + s[1] - 1))
        j += s[1]
    return out


WNY = sum(s[1] for s in STRIPS)


def wall_strip(j):
    return next(k for k, (a, b) in enumerate(strip_rows()) if a <= j <= b)


def wall_kind(i, j):
    """セルの種類。水田の区画は格子の外周のセルに置けないので、区画の帯の両端の列は陸にする。"""
    k = STRIPS[wall_strip(j)][0]
    return "land" if k == "plot" and i in (1, WNX) else k


def wall_velocity(k, t):
    """帯 k の Manning の等流の流速 V_n と、静止から始めて時刻 t の一様流の流速(du/dt = g S (1 − u²/V_n²) の解)。"""
    _, _, _, h, n = STRIPS[k]
    vn = h ** (2.0 / 3.0) * math.sqrt(WS) / n
    return vn, vn * math.tanh(9.8 * WS * t / vn)


def write_wall():
    def put(name, f, fmt):
        with open(name, "w") as o:
            for j in range(1, WNY + 1):
                o.write(" ".join(fmt % f(i, j) for i in range(1, WNX + 1)) + "\n")
    st = lambda j: STRIPS[wall_strip(j)]
    put("wall_z.txt", lambda i, j: WZ0 - WS * (i - 0.5) * WDX + st(j)[2], "%.4f")
    put("wall_n.txt", lambda i, j: st(j)[4], "%.3f")
    put("wall_h.txt", lambda i, j: st(j)[3], "%.2f")
    put("wall_h_land.txt", lambda i, j: st(j)[3] if wall_kind(i, j) == "land" else 0.0, "%.2f")
    put("wall_h_in.txt", lambda i, j: st(j)[3] if wall_kind(i, j) != "land" else 0.0, "%.2f")
    put("wall_rw.txt", lambda i, j: wall_kind(i, j) == "river", "%d")
    put("wall_ssw.txt", lambda i, j: wall_kind(i, j) == "sea", "%d")
    put("wall_plot.txt", lambda i, j: wall_kind(i, j) == "plot", "%d")


def rows(W):
    j1 = (NY - W) // 2 + 1
    return j1, j1 + W - 1


def z_of(i, j, W, s=S, z0=Z0):
    j1, j2 = rows(W)
    return z0 - s * (i - 0.5) * DX + (0.0 if j1 <= j <= j2 else BANK)


def h_of(i, j, W, h0=H0):
    j1, j2 = rows(W)
    return h0 if j1 <= j <= j2 else 0.0


if __name__ == "__main__":
    if sys.argv[1] == "wall":
        write_wall()
        sys.exit(0)
    kind, W = sys.argv[1], int(sys.argv[2])
    sc = len(sys.argv) > 3 and sys.argv[3] == "sc"
    if kind == "z":
        fn = (lambda i, j: z_of(i, j, W, S_SC, Z0_SC)) if sc else (lambda i, j: z_of(i, j, W))
    else:
        fn = (lambda i, j: h_of(i, j, W, H_SC)) if sc else (lambda i, j: h_of(i, j, W))
    for j in range(1, NY + 1):
        print(" ".join("%.6f" % fn(i, j) for i in range(1, NX + 1)))
