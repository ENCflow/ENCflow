#!/usr/bin/env python3
"""test/gwmound の検定: 長方形の浸透域の下の地下水の盛り上がりを Hantush (1967) の解と比べる(developer.md §162)。

  python3 Check_gwmound.py <結果のディレクトリ>

無限に広い不圧帯水層(初めの飽和帯厚 h_i、透水係数 K、有効間隙率 Sy)の上の、x 方向 2l × y 方向 2a の
長方形に、時刻 0 から一定の涵養 w を与えたときの地下水位 h(x, y, t)。非線形の Boussinesq 式
Sy ∂h/∂t = ∇·(K h ∇h) + w を H = h² の式に書き、貯留の項の h を加重平均の飽和帯厚 b̄ で置き換えて線形化した解:

  h² − h_i² = (w v t / 2K) · Σ S*(α n, β n)、 v = K b̄ / Sy、 n = 1/√(4 v t)
  S*(α, β) = ∫0^1 erf(α/√τ)·erf(β/√τ) dτ、 (α, β) は (l ± x, a ± y) の 4 通り

涵養を時刻 t0 に止めたあとは、重ね合わせで F(t) − F(t − t0)(F は上の右辺)。b̄ は Hantush の勧めどおり
b̄ = (h_i + h_c(t))/2(h_c は中心の地下水位)を反復で決める。

合否(誤差の見積もりから先に決めた。線形化 = b̄ を h_i〜h_i + s_max に振ると 5 日の中心の解が反復した b̄ の解から
±0.3 %(両端の解どうしの差は 0.61 %)変わる、空間の離散化(10 m のセルに対して浸透域 60 m × 100 m)1 % 以下、
時間刻みは 1 % 以下):
  - 盛り上がりの高さ s = h − h_i のずれが、浸透域の中心から x・y 方向に 5〜205 m の 9 点・1〜15 日の 6 時刻で、
    解の最大値(5 日の中心)の 2 % 以内
  - 浸透した水の量: 領域の地下の貯留の増分が、涵養の積算 w × 面積 × min(t, t0) に相対 1e-9 で一致
    (Log.txt の S_grnd。全有効桁で表示する f_disp_debug = 1)
参考として、b̄ = h_i(反復しない)の解とのずれと、中心の盛り上がりの時間変化を表示する(判定しない)。
分布は bil(float32)で読む。CI のランナーで回すので標準ライブラリだけで書く(developer.md §10)。
"""
import math
import os
import struct
import sys

# 使い方の表示(端末に出す文は英語。developer.md §34.2)。冒頭の docstring は日本語の説明として残す
USAGE = """Check_gwmound.py: checks of test/gwmound: groundwater mounding under a rectangular infiltration area against the
solution of Hantush (1967) (developer.md §162)

  python3 Check_gwmound.py <result directory>
"""

NX = NY = 120
DX = 10.0
X0, Y0 = 600.0, 600.0              # 浸透域の中心 (m。x は西の縁から、y は北の縁から)
L, A = 30.0, 50.0                  # 浸透域の半幅 (m): x 方向 l、y 方向 a
SY, K, HI, SD = 0.2, 1e-4, 20.0, 25.0
W = 2.0e-3 / 3600.0                # 涵養 (m/s) = 2 mm/h
T0 = 5 * 86400.0                   # 涵養を止める時刻 (s)
DT_FILE = 21600.0                  # 分布出力の間隔 (s)
CHECK_T = (1, 2, 5, 7, 10, 15)     # 比べる時刻 (日)
POINTS = ((5, 5), (25, 5), (55, 5), (105, 5), (205, 5), (5, 45), (5, 95), (5, 195), (55, 45))  # 中心からの (x, y) m
TOL_S = 0.02                       # 盛り上がり: 解の最大値に対する許容
TOL_V = 1e-9                       # 浸透した水の量: 相対の許容
NSIMP = 2000                       # S* の Simpson の区間数


def s_star(alpha, beta):
    """S*(α, β) = ∫0^1 erf(α/√τ) erf(β/√τ) dτ。τ = u² で ∫0^1 erf(α/u) erf(β/u) 2u du にして Simpson"""
    h = 1.0 / NSIMP
    tot = 0.0
    for i in range(NSIMP + 1):
        u = i * h
        c = 1.0 if i in (0, NSIMP) else (4.0 if i % 2 else 2.0)
        if u == 0.0:
            f = 0.0                # erf(±∞)·erf(±∞)·2u → 0
        else:
            f = math.erf(alpha / u) * math.erf(beta / u) * 2.0 * u
        tot += c * f
    return tot * h / 3.0


def grow(x, y, t, v):
    """涵養を時刻 0 から続けたときの h² − h_i²(F(t))"""
    if t <= 0.0:
        return 0.0
    n = 1.0 / math.sqrt(4.0 * v * t)
    tot = 0.0
    for al in (L + x, L - x):
        for be in (A + y, A - y):
            tot += s_star(al * n, be * n)
    return W * v * t / (2.0 * K) * tot


def mound(x, y, t, bbar):
    """Hantush の解の盛り上がり h − h_i(b̄ を与えて)"""
    v = K * bbar / SY
    dh2 = grow(x, y, t, v) - (grow(x, y, t - T0, v) if t > T0 else 0.0)
    return math.sqrt(HI * HI + dh2) - HI


def bbar_iter(t):
    """b̄ = (h_i + h_c)/2 を中心の盛り上がりで反復して決める"""
    b = HI
    for _ in range(20):
        sc = mound(0.0, 0.0, t, b)
        bn = HI + 0.5 * sc
        if abs(bn - b) < 1e-9:
            break
        b = bn
    return b


def read_bil(path):
    with open(path, 'rb') as f:
        data = f.read()
    return struct.unpack('<%df' % (NX * NY), data)


def model_mound(res, n, x, y):
    """出力 n 番目の、中心から (x, y) のセルの盛り上がり(Hg/Sy − h_i)"""
    v = read_bil(os.path.join(res, 'Hg%04d.bil' % n))
    i = int((X0 + x) // DX)        # 0 から数える列
    j = int((Y0 + y) // DX)        # 0 から数える行(北から)
    return v[j * NX + i] / SY - HI


def read_log(res):
    rows = []
    with open(os.path.join(res, 'Log.txt')) as f:
        for line in f:
            c = line.split()
            if not c or c[0].count(':') != 2:
                continue           # 見出しの行
            hh, mm, ss = c[0].split(':')
            rows.append((int(hh) * 3600 + int(mm) * 60 + float(ss), float(c[3])))
    return rows


def main():
    if len(sys.argv) != 2:
        print(USAGE)
        sys.exit(2)
    res = sys.argv[1]
    ok = True

    # 浸透した水の量
    area = NX * NY * DX * DX
    vmax = 0.0
    hg0 = 0.8 * SD * SY
    for t, sg in read_log(res):
        want = W * (2 * L) * (2 * A) * min(t, T0)
        got = (sg - hg0) * area
        if want > 0:
            vmax = max(vmax, abs(got - want) / want)
    print(f'  volume: max relative difference of the stored recharge = {vmax:.2e} (tol {TOL_V:.0e})')
    if vmax > TOL_V:
        print('  NG   stored recharge differs from w x area x t')
        ok = False

    # 盛り上がり
    smax = mound(0.0, 0.0, T0, bbar_iter(T0))
    print(f'  Hantush: peak mound at the center (t = 5 d) = {smax:.4f} m; tolerance {TOL_S * smax:.4f} m')
    print('   t(d)   x(m)   y(m)   model(m)  Hantush(m)  diff(m)   bbar=h_i(m)')
    worst = 0.0
    for td in CHECK_T:
        t = td * 86400.0
        n = int(round(t / DT_FILE))
        b = bbar_iter(t)
        for (x, y) in POINTS:
            sm = model_mound(res, n, x, y)
            sa = mound(x, y, t, b)
            s0 = mound(x, y, t, HI)
            d = sm - sa
            worst = max(worst, abs(d))
            print(f'  {td:5d} {x:6.0f} {y:6.0f}  {sm:9.5f}  {sa:9.5f}  {d:+9.5f}  {s0:9.5f}')
    print(f'  worst |model - Hantush| = {worst:.5f} m = {worst / smax * 100:.2f} % of the peak (tol {TOL_S * 100:.0f} %)')
    if worst > TOL_S * smax:
        print('  NG   mound height differs from Hantush (1967)')
        ok = False

    if not ok:
        print('=== gwmound check FAIL ===')
        sys.exit(1)
    print('=== gwmound check PASS ===')


if __name__ == '__main__':
    main()
