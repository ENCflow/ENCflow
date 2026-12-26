#!/usr/bin/env python3
"""test/obliquebore の判定(格子に斜めに進む段波と、斜めの跳水。developer.md §252。Python の標準ライブラリだけ)。

  python3 Check_obliquebore.py        result_<構成>/ を判定する(構成は make_obliquebore.py の CASES)
  python3 Check_obliquebore.py on     判定する構成(ON)だけを読む(Run_MPI.sh が使う)

読むもの: 1 秒ごとの水深 H<nnnn>.bil と、終わりの時刻の流速 u・v(float32、北端の行が先頭)。
測る線は、領域の中心を通る、前線の法線。両側へ BAND m までの、法線に平行な線の平均を使う。
  前線の位置    水深が、後ろの解の水深と 1 m の平均になる所
  前線の速さ    FIT 秒から終わりまでの前線の位置に当てた直線の傾き
  前線の後ろ    終わりの時刻の、前線から BEHIND m 後ろの平均

判定(f_advection_diagonal = 1 の構成):
  (1) 前線の速さ・後ろの水深・後ろの法線の向きの流速が、Stoker の解(+ 一様な流速)と、段波の速さ・後ろの水深・後ろの流速の
      TOL 倍以内で一致
  (2) 後ろの、前線に沿う流速が、初めの一様な流速と、後ろの流速の TOL_V[流れ] 倍以内で一致
  (3) 正方形のセルの、前線の速さの差の、4 つの向きの間の幅が、流れごとに TOL_D 以内
  (4) still_30_4x2 と、東西と南北を入れ替えた still_60_2x4 の水深が TOL_T m 以内で同じ
f_advection_diagonal = 0(既定)の構成(名前の末尾が _off)は、同じ値を記録として表示するだけで、判定しない。
終了コード: 0 = すべて合格、1 = 不合格がある、2 = 判定する結果が読めない
"""
import array
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import make_obliquebore as M  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TOL = 0.02
TOL_V = {"still": 0.01, "along": 0.04, "jump": 0.01}
TOL_D = 0.02
TOL_T = 1.0e-4
FIT = 4.0
BEHIND = (8.0, 16.0)
BAND = 10.0
STEP = 0.25                                 # 測る線の上の点の間隔 (m)
_ok = True


def judge(good, text):
    global _ok
    _ok = _ok and good
    print(("  ok   " if good else "  FAIL ") + text)


def field(name, q, k):
    """出力 k の分布(行のリスト)。q = H・u・v"""
    nx, ny = M.size(name)
    p = os.path.join(HERE, "result_" + name, "%s%04d.bil" % (q, k))
    a = array.array("f")
    try:
        with open(p, "rb") as f:
            a.frombytes(f.read())
    except OSError as e:
        print("ERROR: cannot read the result: %s" % e, file=sys.stderr)
        sys.exit(2)
    if sys.byteorder == "big":
        a.byteswap()
    if len(a) != nx * ny:
        print("ERROR: %s has %d values, expected %d" % (p, len(a), nx * ny), file=sys.stderr)
        sys.exit(2)
    return [a[j * nx:(j + 1) * nx] for j in range(ny)]


def profile(name, F, s):
    """領域の中心から、前線の法線の向きに s m 離れた所の値(前線に沿う ±BAND m の平均。セルの間は双一次)"""
    _, th, dx, dy, _ = M.parse(name)
    nx, ny = M.size(name)
    c, d = math.cos(math.radians(th)), math.sin(math.radians(th))
    n = 10
    out = []
    for v in s:
        t = 0.0
        for k in range(-n, n + 1):
            o = BAND * k / n
            x, y = v * c - o * d, v * d + o * c
            a, b = (x + M.SIZE / 2) / dx - 0.5, (M.SIZE / 2 - y) / dy - 0.5
            i, j = min(max(int(a), 0), nx - 2), min(max(int(b), 0), ny - 2)
            a, b = a - i, b - j
            t += (F[j][i] * (1 - a) + F[j][i + 1] * a) * (1 - b) + (F[j + 1][i] * (1 - a) + F[j + 1][i + 1] * a) * b
        out.append(t / (2 * n + 1))
    return out


def front(name, k):
    """出力 k の時刻の前線の位置 (m)。解の位置のまわり ±12 m で探す"""
    un = M.FLOW[M.parse(name)[0]][0]
    x0 = (M.S + un) * k * M.DTF
    s = [x0 - 12.0 + STEP * i for i in range(int(24.0 / STEP) + 1)]
    h = profile(name, field(name, "H", k), s)
    hc = 0.5 * (M.HM + M.HR)
    c = [i for i in range(len(h) - 1) if h[i] >= hc > h[i + 1]]
    if not c:
        return math.nan
    i = c[-1]
    return s[i] + (h[i] - hc) / (h[i] - h[i + 1]) * STEP


def measure(name):
    """解との差(比): 前線の速さ ÷ 段波の速さ、後ろの水深 ÷ 解、後ろの法線・前線に沿う流速の差 ÷ 段波の後ろの流速"""
    kind, th, _, _, _ = M.parse(name)
    un, vt = M.FLOW[kind]
    ks = [k for k in range(1, round(M.T / M.DTF) + 1) if k * M.DTF >= FIT]
    t = [k * M.DTF for k in ks]
    x = [front(name, k) for k in ks]
    tm, xm = sum(t) / len(t), sum(x) / len(x)
    sp = sum((a - tm) * (b - xm) for a, b in zip(t, x)) / sum((a - tm) ** 2 for a in t)
    n = int((BEHIND[1] - BEHIND[0]) / STEP) + 1
    s = [x[-1] - BEHIND[1] + STEP * i for i in range(n)]
    h, u, v = (sum(profile(name, field(name, q, ks[-1]), s)) / n for q in "Huv")
    c, d = math.cos(math.radians(th)), math.sin(math.radians(th))
    return (sp - un) / M.S - 1, h / M.HM - 1, (u * c - v * d - un) / M.UM - 1, (-u * d - v * c - vt) / M.UM


def spread(e, kind, tail=""):
    """正方形のセルの 4 つの向きの、前線の速さの差の、最大 − 最小"""
    v = [e["%s_%02d%s" % (kind, a, tail)][0] for a in M.ANGLES]
    return max(v) - min(v)


def main():
    pc = lambda v: "%+.2f %%" % (100 * v)  # noqa: E731
    txt = lambda c, e: "%-18s front speed %s, depth behind %s, velocity behind %s, along the front %s" % (c, *map(pc, e))  # noqa: E731
    print("solution of Stoker: bore speed %.3f m/s, depth %.3f m and velocity %.3f m/s behind the bore" % (M.S, M.HM, M.UM))
    print("f_advection_diagonal = 1 (tolerance %.1f %%; velocity along the front: %s)"
          % (100 * TOL, ", ".join("%s %.0f %%" % (k, 100 * v) for k, v in TOL_V.items())))
    on = {c: measure(c) for c in M.ON}
    for c, e in on.items():
        judge(max(map(abs, e[:3])) <= TOL and abs(e[3]) <= TOL_V[M.parse(c)[0]], txt(c, e))
    for k in M.FLOW:
        judge(spread(on, k) <= TOL_D, "%-6s front speed over the four directions within %.2f %% of the bore speed (tolerance %.0f %%)"
              % (k, 100 * spread(on, k), 100 * TOL_D))
    a, b = (field(c, "H", round(M.T / M.DTF)) for c in ("still_30_4x2", "still_60_2x4"))
    ny, nx = len(a), len(a[0])
    d = max(abs(a[j][i] - b[nx - 1 - i][ny - 1 - j]) for j in range(ny) for i in range(nx))
    judge(d <= TOL_T, "still_30_4x2 and still_60_2x4 are the same after swapping the axes: largest difference in depth %.1e m" % d)
    if sys.argv[1:] == ["on"]:
        return 0 if _ok else 1
    print("f_advection_diagonal = 0, the default (record only, not judged)")
    off = {c: measure(c) for c in M.OFF}
    for c, e in off.items():
        print("  --   " + txt(c, e))
    for k in M.FLOW:
        print("  --   %-6s front speed over the four directions within %.2f %% of the bore speed" % (k, 100 * spread(off, k, "_off")))
    return 0 if _ok else 1


if __name__ == "__main__":
    sys.exit(main())
