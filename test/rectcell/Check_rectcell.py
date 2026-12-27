#!/usr/bin/env python3
"""test/rectcell の判定(正方形でないセルの移流項。developer.md §246・§257.2。Python の標準ライブラリだけ)。

  python3 Check_rectcell.py        result_<構成>/ を判定する(構成は make_rectcell.py の CASES)

読むもの: 終わりの時刻の水深 H9998.bil と流速 u9998.bil・v9998.bil(float32、北端の行が先頭)。

判定:
  (1) 平面のダム破壊  段波の進んだ距離・段波の後ろの水深と流速が、Stoker の解の TOL_B 倍以内で一致
  (2) 行のそろい      平面のダム破壊の水深が、中ほどの行のあいだで TOL_R m 以内でそろう
  (3) 円形のダム破壊  15° おきの向きの、段波の進んだ距離・段波の後ろの水深と外向きの流速が、放射対称の 1 次元の解の
                      TOL_P 倍以内で一致
  (4) 縦と横の入れ替え ring_4x1 と、東西と南北を入れ替えた ring_1x4 の水深が TOL_T m 以内で同じ
  (5) 傾いた川底の川  流量が、列ごとのマニングの式の流量の TOL_Q 倍以内、どの列の単位幅流量も TOL_C 倍以内で一致
  (6) 斜めの一様な流れ 水深 (m) と流速 (m/s) が、どのセルでも、初めの値から TOL_U 以内(一様なまま続く)
  (7) 曲がった水路    1 セル幅の水路の、上流端の隣のセルの水深が、曲がりの損失のない不等流の水深の TOL_H 倍以内で一致
終了コード: 0 = すべて合格、1 = 不合格がある、2 = 判定する結果が読めない
"""
import array
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import make_rectcell as M  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TOL_B = 0.02
TOL_R = 0.02
TOL_P = 0.08
TOL_T = 1.0e-4
TOL_Q = 0.01
TOL_C = 0.05
TOL_U = 1.0e-5
TOL_H = 0.04
G = M.G
_ok = True


def judge(good, text):
    global _ok
    _ok = _ok and good
    print(("  ok   " if good else "  FAIL ") + text)


def field(name, q):
    """終わりの時刻の分布(行のリスト)。q = H・u・v"""
    nx, ny = M.size(name)
    p = os.path.join(HERE, "result_" + name, q + "9998.bil")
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


def mean(v):
    v = list(v)
    return sum(v) / len(v)


# --- 平面のダム破壊(Stoker 1957)----------------------------------------------------------------
def stoker():
    """段波の後ろの水深 hm、流速 um、段波の速さ s(初めの流速は 0)"""
    a, b = M.HO * (1 + 1e-9), M.HI
    for _ in range(200):
        h = 0.5 * (a + b)
        u = 2.0 * (math.sqrt(G * M.HI) - math.sqrt(G * h))                         # 膨張波の後ろの流速
        if u * h / (h - M.HO) > math.sqrt(G * h * (h + M.HO) / (2.0 * M.HO)):      # 質量の式の速さ > 運動量の式の速さ
            a = h
        else:
            b = h
    return h, u, u * h / (h - M.HO)


def front(s, h, hc):
    """水深 h が hc を下回る最後の位置(隣の点との間は直線)"""
    k = max(i for i in range(len(h) - 1) if h[i] >= hc > h[i + 1])
    return s[k] + (h[k] - hc) / (h[k] - h[k + 1]) * (s[k + 1] - s[k])


def bore(name):
    """平面のダム破壊: 段波の進んだ距離・後ろの水深・後ろの流速の、解との比 − 1 と、行のあいだの水深の幅 (m)"""
    hm, um, s = stoker()
    _, dx, _, _ = M.parse(name)
    nx, ny = M.size(name)
    H, U = field(name, "H"), field(name, "u")
    x = [(i + 0.5) * dx - M.BORE_L / 2 for i in range(nx)]
    j = ny // 2
    xf = front(x, H[j], 0.5 * (hm + M.HO))
    a, b = (um - math.sqrt(G * hm)) * M.BORE_T, s * M.BORE_T                       # 膨張波の下流端と段波の位置
    sel = [i for i in range(nx) if a + 0.25 * (b - a) < x[i] < a + 0.75 * (b - a)]
    rows = range(ny // 4, ny - ny // 4)
    spread = max(max(H[r][i] for r in rows) - min(H[r][i] for r in rows) for i in range(nx))
    return (xf / b - 1, mean(H[j][i] for i in sel) / hm - 1, mean(U[j][i] for i in sel) / um - 1), spread


# --- 円形のダム破壊(放射対称の 1 次元の浅水方程式)---------------------------------------------
def radial(n=600, rmax=220.0):
    """h_t + (hu)_r = −hu/r、(hu)_t + (hu² + g h²/2)_r = −hu²/r を、HLL の流束と minmod の 2 次の外挿、2 段の Runge-Kutta で
    解く。(セルの中心の半径, 水深, 外向きの流速) を返す"""
    dr = rmax / n
    r = [(i + 0.5) * dr for i in range(n)]
    h = [M.HI if v < M.RING_R else M.HO for v in r]
    q = [0.0] * n

    def slope(a, b):
        return 0.0 if a * b <= 0.0 else (a if abs(a) < abs(b) else b)

    def rate(h, q):
        u = [b / a for a, b in zip(h, q)]
        he, ue = [h[1], h[0]] + h + [h[-1]] * 2, [-u[1], -u[0]] + u + [u[-1]] * 2     # 中心の折り返しと外側
        sh = [0.5 * slope(he[k] - he[k - 1], he[k + 1] - he[k]) for k in range(1, n + 3)]
        su = [0.5 * slope(ue[k] - ue[k - 1], ue[k + 1] - ue[k]) for k in range(1, n + 3)]
        fh, fq = [], []
        for k in range(1, n + 2):
            hl, ul, hr, ur = he[k] + sh[k - 1], ue[k] + su[k - 1], he[k + 1] - sh[k], ue[k + 1] - su[k]
            cl, cr = math.sqrt(G * hl), math.sqrt(G * hr)
            sl, sr = min(ul - cl, ur - cr), max(ul + cl, ur + cr)
            a, b = (hl * ul, hl * ul * ul + 0.5 * G * hl * hl), (hr * ur, hr * ur * ur + 0.5 * G * hr * hr)
            if sl >= 0.0:
                f = a
            elif sr <= 0.0:
                f = b
            else:
                f = ((sr * a[0] - sl * b[0] + sl * sr * (hr - hl)) / (sr - sl),
                     (sr * a[1] - sl * b[1] + sl * sr * (hr * ur - hl * ul)) / (sr - sl))
            fh.append(f[0])
            fq.append(f[1])
        return ([-(fh[k + 1] - fh[k]) / dr - q[k] / r[k] for k in range(n)],
                [-(fq[k + 1] - fq[k]) / dr - q[k] * u[k] / r[k] for k in range(n)])

    t = 0.0
    while t < M.RING_T - 1e-12:
        dt = min(0.4 * dr / max(abs(b / a) + math.sqrt(G * a) for a, b in zip(h, q)), M.RING_T - t)
        a, b = rate(h, q)
        h1, q1 = [v + dt * w for v, w in zip(h, a)], [v + dt * w for v, w in zip(q, b)]
        a, b = rate(h1, q1)
        h = [0.5 * (v + w + dt * e) for v, w, e in zip(h, h1, a)]
        q = [0.5 * (v + w + dt * e) for v, w, e in zip(q, q1, b)]
        t += dt
    return r, h, [b / a for a, b in zip(h, q)]


def interp(x, xs, ys):
    """等間隔の xs での値 ys を、直線で補う"""
    p = min(max((x - xs[0]) / (xs[1] - xs[0]), 0.0), len(xs) - 1.000001)
    k = int(p)
    return ys[k] * (1.0 - (p - k)) + ys[k + 1] * (p - k)


ANGLES = (0, 15, 30, 45, 60, 75, 90)                     # x 軸からの角度(°)
BEHIND = (6.0, 20.0)                                     # 段波の後ろの水深と流速を測る範囲(段波から後ろへの距離 m)


def ring_front(ref):
    """放射対称の解の、段波の判定の水深と半径"""
    r, h, _ = ref
    r0 = front(r, h, 1.5 * M.HO)
    hb = mean(interp(r0 - 2.0 - 0.1 * k, r, h) for k in range(61))                  # 段波のすぐ後ろの水深
    hc = 0.5 * (hb + M.HO)
    return hc, front(r, h, hc)


def ring(name, ref):
    """円形のダム破壊: 向きごとの、段波の進んだ距離・後ろの水深・後ろの外向きの流速の、解との比 − 1(4 つの対称な向きの平均)"""
    _, dx, dy, _ = M.parse(name)
    nx, ny = M.size(name)
    H, U, V = (field(name, q) for q in "Huv")
    r, hr, ur = ref
    hc, rf = ring_front(ref)

    def at(F, x, y):
        a, b = (x + M.RING_L / 2) / dx - 0.5, (y + M.RING_L / 2) / dy - 0.5          # y はファイルの行の向き(南が正)
        i, j = min(max(int(a), 0), nx - 2), min(max(int(b), 0), ny - 2)
        a, b = a - i, b - j
        return (F[j][i] * (1 - a) + F[j][i + 1] * a) * (1 - b) + (F[j + 1][i] * (1 - a) + F[j + 1][i + 1] * a) * b

    s = [0.25 * k for k in range(int(4 * (M.RING_L / 2 - 2)))]
    zone = [v for v in s if rf - BEHIND[1] < v < rf - BEHIND[0]]
    out = []
    for th in ANGLES:
        e = [], [], []
        for q in (th, -th, 180 - th, 180 + th):
            c, d = math.cos(math.radians(q)), math.sin(math.radians(q))
            e[0].append((front(s, [at(H, v * c, v * d) for v in s], hc) - M.RING_R) / (rf - M.RING_R) - 1)
            e[1].append(mean(at(H, v * c, v * d) / interp(v, r, hr) for v in zone) - 1)
            e[2].append(mean((at(U, v * c, v * d) * c + at(V, v * c, v * d) * d) / interp(v, r, ur) for v in zone) - 1)
        out.append(tuple(mean(v) for v in e))
    return out


# --- 川底が横断方向に傾く川の等流 ---------------------------------------------------------------
def wedge(name):
    """川: 流量 ÷ 列ごとのマニングの式の流量と、列ごとの単位幅流量の比(北岸から)。水面の勾配は、測る区間の値を使う"""
    _, dx, dy, _ = M.parse(name)
    nx, ny = M.size(name)
    H, U = field(name, "H"), field(name, "u")
    rows = [j for j, h in enumerate(M.wedge_depth(name)) if h > 0]
    h0 = M.wedge_depth(name)
    i0, i1 = round(0.6 * nx), round(0.9 * nx)
    eta = [mean(M.wedge_level(name, i) - h0[j] + H[j][i] for j in rows) for i in range(i0, i1)]
    k = [i - 0.5 * (i1 - i0 - 1) for i in range(i1 - i0)]
    s = -sum(a * b for a, b in zip(k, eta)) / sum(a * a for a in k) / dx              # 水面の勾配(最小二乗)
    man = [[H[j][i] ** (5.0 / 3.0) * math.sqrt(s) / M.WN for i in range(i0, i1)] for j in rows]
    q = [[H[j][i] * U[j][i] for i in range(i0, i1)] for j in rows]
    col = [sum(a) / sum(b) for a, b in zip(q, man)]
    return sum(map(sum, q)) / sum(map(sum, man)), col


# --- 格子に斜めの一様な流れ ---------------------------------------------------------------------
def uni(name):
    """一様な流れ: 初めの値からの差の最大(水深 m、流速の 2 成分 m/s)と、領域の平均の速さ・向きの変化(割合、°)"""
    a, u0, v0 = M.uni_flow(name)
    H, U, V = (field(name, q) for q in "Huv")
    d = max(max(abs(h - M.UNI_H), abs(u - u0), abs(v - v0)) for r in zip(H, U, V) for h, u, v in zip(*r))
    u, v = mean(mean(r) for r in U), mean(mean(r) for r in V)
    return d, math.hypot(u, v) / M.UNI_U - 1, math.degrees(math.atan2(v, u)) - a


# --- 1 セル幅の曲がった水路(曲がりの損失のない不等流)-------------------------------------------
BEND_DOWN = 6                                            # 計算の水深から始めるセル(下流端から数えて)


def bend(name):
    """曲がった水路: 上流端からの距離 (m)、計算の水深 (m)、不等流の水深 (m)。不等流は、比エネルギーの式
      z_k + h_k + u_k²/2g = z_{k+1} + h_{k+1} + u_{k+1}²/2g + L (S_k + S_{k+1})/2,  u = Q/(b h),  S = n² u² / h^(4/3)
    を、下流端から BEND_DOWN 番目のセルの計算の水深から、上流へ解く。b は、セルから下流へ出る連結の幅"""
    cells, s, length, width, q = M.bend_line(name)
    H = field(name, "H")
    h = [H[j - 1][i - 1] for i, j in cells]
    b = width + [width[-1]]
    z = [-M.BEND_S * v for v in s]
    ref = list(h)
    for k in range(len(cells) - 1 - BEND_DOWN, -1, -1):
        def head(m, x):
            return z[m] + x + (q / b[m] / x) ** 2 / (2 * G)

        def slope(m, x):
            return (M.BEND_N * q / b[m]) ** 2 / x ** (10.0 / 3.0)

        lo, hi = (q * q / b[k] ** 2 / G) ** (1.0 / 3.0), 10.0                          # 限界水深より深い側(常流)
        for _ in range(60):
            x = 0.5 * (lo + hi)
            if head(k, x) - length[k] * 0.5 * (slope(k, x) + slope(k + 1, ref[k + 1])) > head(k + 1, ref[k + 1]):
                hi = x
            else:
                lo = x
        ref[k] = x
    return s, h, ref


def main():
    pc = lambda v: "%+.1f %%" % (100 * v)  # noqa: E731
    print("plane dam break against the solution of Stoker (tolerance %.0f %%)" % (100 * TOL_B))
    for c in M.BORE:
        e, spread = bore(c)
        judge(max(map(abs, e)) <= TOL_B and spread <= TOL_R, "%-16s bore distance %s, depth behind %s, velocity behind %s, spread between rows %.3f m"
              % (c, *map(pc, e), spread))
    ref = radial()
    print("circular dam break against the radial solution, every 15 degrees (tolerance %.0f %%)" % (100 * TOL_P))
    for c in M.RING:
        e = ring(c, ref)
        rng = ["%s to %s" % (pc(min(v[k] for v in e)), pc(max(v[k] for v in e))) for k in range(3)]
        judge(max(abs(a) for v in e for a in v) <= TOL_P, "%-16s bore distance %s, depth behind %s, velocity behind %s" % (c, *rng))
    a, b = field("ring_4x1", "H"), field("ring_1x4", "H")
    d = max(abs(a[j][i] - b[i][j]) for j in range(len(a)) for i in range(len(a[0])))
    judge(d <= TOL_T, "ring_4x1 and ring_1x4 are the same after swapping the axes: largest difference in depth %.1e m" % d)
    print("river with a sloping cross-section against the Manning formula column by column (total %.0f %%, each column %.0f %%)" % (100 * TOL_Q, 100 * TOL_C))
    for c in M.WEDGE:
        q, col = wedge(c)
        judge(abs(q - 1) <= TOL_Q and max(abs(v - 1) for v in col) <= TOL_C, "%-16s total discharge %.3f, columns %.3f to %.3f times the formula"
              % (c, q, min(col), max(col)))
    print("uniform flow oblique to the grid: every cell keeps the initial depth and velocity (tolerance %.0e)" % TOL_U)
    for c in M.UNI:
        d, e, a = uni(c)
        judge(d <= TOL_U, "%-16s largest difference %.1e, mean speed %+.4f %%, direction %+.4f deg" % (c, d, 100 * e, a))
    print("channel of one cell with bends against the gradually varied flow without bend losses (tolerance %.0f %%)" % (100 * TOL_H))
    for c in M.BEND:
        _, h, ref = bend(c)
        judge(abs(h[1] / ref[1] - 1) <= TOL_H, "%-16s depth at the upstream end %.3f m, %s of the solution %.3f m" % (c, h[1], pc(h[1] / ref[1] - 1), ref[1]))
    return 0 if _ok else 1


if __name__ == "__main__":
    sys.exit(main())
