#!/usr/bin/env python3
"""test/gwwall の検定: 薄い止水壁(f_gwwall)を理論と比べる(developer.md §235)。

  python3 Check_gwwall.py {tide|steady|bed|plan|none|fill|salt|barrier} <結果のディレクトリ>

記号: K 透水係数、b 飽和帯厚、Sy 有効間隙率、λ = K_w/t_w 壁の漏水係数、a = K/λ 壁の抵抗を帯水層の長さに
直した値、μ = (1 + i)√(ω Sy/(2 K b)) 周期 2π/ω の水位の波の複素の減衰率。

  tide    周期解: −h'(壁) = (h(海側の面) − h(内陸側の面))/a と、両側の帯水層の線形の Boussinesq 方程式の解
          (cosh・sinh)をつないだもの。振幅の比と位相の遅れを、帯ごとに全部のセルで比べる
  steady  定常解: 単位幅の流量 q が一定で、帯水層では K (h_i² − h_{i+1}²)/(2Δ) = q、壁のある面では左辺に係数
          F = r + (1 − r)·f(f = λ/(λ + K/Δ)、r = (h_u − 天端)/(h_u − 底))が掛かる。全セルの水位を比べる
          (天端の制限がなければ q = K (h1² − h2²)/(2 (L + a)))
  bed     同じ境に河床の漏水係数形 λ_b もあるときの定常解 q = K (h1² − h2²)/(2 (L + K/λ + K/λ_b))
  plan    1: 流れに平行な壁があっても Dupuit の定常解のままか。2: 45° の壁の実効の漏水係数が λ の (2 − d)/√2 倍か
  none    天端が帯水層の底より低い壁(壁のない面だけ)の計算が、f_gwwall = 0 の計算(result_off)と、全部の出力で
          バイト一致するか
  fill    壁を立てる前の定常解、天端に達するまでの貯留の増え方(= 涵養)、越流しているときの定常解
  salt    全層が塩水の帯水層の周期解(K を (1 + ε) 倍したもの)。海のセルとの間の通しやすさは、帯の縁の列で斜めの
          リンクが 1 本欠けるので、幅 3 列の平均で (3 − d)/3 倍にする。淡水が生まれないこと(Hg = Hgs)
  barrier 壁の海側の界面と水位の Dupuit–Ghyben–Herzberg の定常解、壁の内陸側に塩水が入らないこと

分布は bil(float32)で読む。CI のランナーで回すので標準ライブラリだけで書く(developer.md §10)。
"""
import array
import cmath
import math
import os
import sys

import make_input as mk

W, GAP = mk.W, mk.GAP
NPC = mk.NPC
DR = 1.0 / 3.0           # 斜めの配分比 gw_diagratio(既定)
RC = [0]


def verdict(ok, text):
    print(f'  {"ok  " if ok else "FAIL"} {text}')
    if not ok:
        RC[0] = 1


def read_times(res):
    out = []
    with open(os.path.join(res, 'FILENUMBER.csv')) as f:
        for line in f:
            if line.startswith('#'):
                continue
            c = [s.strip() for s in line.split(',')]
            if int(c[0]) < 9000:          # 9998・9999 は終了時の特別な出力(通常の出力と同じ時刻)
                out.append((int(c[0]), float(c[2])))
    return out


def read_map(res, var, k, nx, ny):
    """float32 の bil を [行][列] で読む(先頭行が北端)"""
    a = array.array('f')
    with open(os.path.join(res, f'{var}{k:04d}.bil'), 'rb') as f:
        a.frombytes(f.read(4 * nx * ny))
    if sys.byteorder != 'little':
        a.byteswap()
    return [a[j * nx:(j + 1) * nx] for j in range(ny)]


def solve(m, r):
    """連立一次方程式(部分ピボットの消去法)"""
    n = len(r)
    a = [list(m[i]) + [r[i]] for i in range(n)]
    for i in range(n):
        p = max(range(i, n), key=lambda q: abs(a[q][i]))
        a[i], a[p] = a[p], a[i]
        for q in range(i + 1, n):
            c = a[q][i] / a[i][i]
            for s in range(i, n + 1):
                a[q][s] -= c * a[i][s]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (a[i][n] - sum(a[i][s] * x[s] for s in range(i + 1, n))) / a[i][i]
    return x


class Harmonic:
    """等間隔の時系列に、定数・傾き・周期 T の正弦と余弦を最小二乗で当てる"""

    def __init__(self, ts, period):
        w = 2.0 * math.pi / period
        t0 = 0.5 * (ts[0] + ts[-1])
        self.f = [[1.0, (t - t0) / period, math.cos(w * t), math.sin(w * t)] for t in ts]
        self.m = [[sum(q[i] * q[j] for q in self.f) for j in range(4)] for i in range(4)]

    def fit(self, vs):
        """複素振幅 C(水位 = Im(C e^{iωt}))。与えた水位 A sin(ωt) では C = A"""
        c = solve(self.m, [sum(q[i] * v for q, v in zip(self.f, vs)) for i in range(4)])
        return complex(c[3], c[2])


def lag_hours(c, period):
    """複素振幅の比の位相の遅れ (h)"""
    p = -cmath.phase(c)
    return (p if p > -1e-3 else p + 2.0 * math.pi) / (2.0 * math.pi) * period / 3600.0


def bisect(f, lo, hi):
    flo = f(lo)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if (f(mid) > 0.0) == (flo > 0.0):
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# ----------------------------------------------------------------------
# 周期解: 海側の水位を与える点から、抵抗・帯水層・壁・帯水層(端で閉じる)をつないだもの
#   状態 (h, p)、p = −dh/dy(単位の厚さ・K あたりの流量)。内陸の閉じた端から海側へ戻して、比を求める
# ----------------------------------------------------------------------
def periodic(mu, rhalf, n1, n2, dx, a):
    """海側の点の値を 1 としたセルの中心の複素振幅(海側の帯水層 n1 セル、壁(抵抗 a。None = 不透)、内陸 n2 セル)。
    rhalf: 水位を与える点と帯水層の端の間の抵抗(貯留を持たない半セルなど。帯水層の長さに直した値)"""
    def back(h, p, d):
        """距離 d だけ海側の (h, p)"""
        c, s = cmath.cosh(mu * d), cmath.sinh(mu * d)
        return h * c + p * s / mu, h * mu * s + p * c

    inland, sea = [0j] * n2, [0j] * n1
    if a is None:
        h, p = 1.0 + 0j, 0j                 # 海側の帯水層が壁で閉じる
    else:
        h, p = 1.0 + 0j, 0j
        for i in range(n2 - 1, -1, -1):
            h, p = back(h, p, 0.5 * dx)
            inland[i] = h
            h, p = back(h, p, 0.5 * dx)
        h = h + a * p                       # 壁
    for i in range(n1 - 1, -1, -1):
        h, p = back(h, p, 0.5 * dx)
        sea[i] = h
        h, p = back(h, p, 0.5 * dx)
    h = h + rhalf * p
    return [v / h for v in sea], [v / h for v in inland]


def check_periodic(name, res, c, strips, mu, first, var, tol_sea, tol_amp, tol_lag):
    """strips: (表示名, 海側のセル数, 内陸のセル数, a, rhalf, 帯の先頭の列)。first: 帯水層の先頭の行。3 列の平均で比べる"""
    ny = c['nsea'] + c['nland']
    nstr = len(c['strips'])
    nx = nstr * W + (nstr - 1) * GAP
    tms = [q for q in read_times(res) if q[1] >= (c['ncyc'] - 4) * mk.TM2 - 1.0]
    tms = tms[-(4 * NPC):]                   # 最後の 4 周期
    maps = [read_map(res, var, k, nx, ny) for k, _ in tms]
    hf = Harmonic([t for _, t in tms], mk.TM2)
    print(f'Check_gwwall {name}: {res}, decay length {1.0 / mu.real:.1f} m, last 4 of {c["ncyc"]} cycles')
    for label, n1, n2, a, rhalf, i0 in strips:
        sea, inland = periodic(mu, rhalf, n1, n2, c['dx'], a)
        th = sea + inland
        num = [hf.fit([sum(m[first + j][i0:i0 + W]) / (W * c['Sy']) for m in maps]) / c['amp'] for j in range(n1 + n2)]
        print(f'  {label}:   y (m)   amplitude/tide: model, theory   lag (h): model, theory')
        for j in sorted({0, n1 - 1, n1, n1 + 4, n1 + 9}):
            if not 0 <= j < n1 + n2:
                continue
            lm = lag_hours(num[j], mk.TM2) if abs(num[j]) > 1e-6 else float('nan')
            lt = lag_hours(th[j], mk.TM2) if abs(th[j]) > 1e-6 else float('nan')
            mark = '|' if j == n1 else ' '
            print(f'      {mark} {(j + 1) * c["dx"]:7.1f}   {abs(num[j]):8.5f} {abs(th[j]):8.5f}   {lm:7.3f} {lt:7.3f}')
        if n1 > 0:
            e = max(abs(num[j] - th[j]) for j in range(n1))
            verdict(e <= tol_sea, f'{label}: sea side, max |complex amplitude - theory| = {e:.5f} of the tide '
                    f'(tolerance {tol_sea})')
        if a is None:
            top = max(abs(v) for v in num[n1:])
            verdict(top <= 1e-6, f'{label}: inland side does not move (largest amplitude {top:.1e} of the tide)')
        else:
            js = [j for j in range(n1, n1 + n2) if abs(th[j]) >= 0.02 * abs(th[n1])]
            ea = max(abs(abs(num[j]) / abs(th[j]) - 1.0) for j in js)
            el = max(abs(lag_hours(num[j], mk.TM2) - lag_hours(th[j], mk.TM2)) for j in js)
            verdict(ea <= tol_amp and el <= tol_lag, f'{label}: inland side, amplitude within {100 * ea:.2f} % and lag '
                    f'within {el:.3f} h of the theory (tolerance {100 * tol_amp:.0f} %, {tol_lag} h)')


def check_tide(res):
    c = mk.TIDE
    b = -c['base']
    mu = (1 + 1j) * math.sqrt(2.0 * math.pi / mk.TM2 * c['Sy'] / (2.0 * c['K'] * b))
    n1, n2 = c['nsea'] - 1, c['nland']       # 北端の行は水位を与えるセル
    strips = []
    for m, (lam, crest) in enumerate(c['strips']):
        if crest < c['base']:
            label, a = 'no wall', 0.0
        elif lam > 0.0:
            label, a = f'leaky wall (K/lambda = {c["K"] / lam:.0f} m)', c['K'] / lam
        else:
            label, a = 'impervious wall', None
        strips.append((label, n1, n2, a, 0.5 * c['dx'], m * (W + GAP)))
    check_periodic('tide', res, c, strips, mu, 1, 'Hg', 0.005, 0.02, 0.05)


# ----------------------------------------------------------------------
# 定常解(steady)
# ----------------------------------------------------------------------
def wall_factor(hu, crest, lam, g):
    """天端の標高 crest(底 0 m)の壁の係数 F"""
    if crest <= 0.0:
        return 1.0
    r = (hu - crest) / hu if hu > crest else 0.0
    return r + (1.0 - r) * (lam / (lam + g))


def steady_profile(c, lam, crest, nw, bed):
    """水位を固定した 2 つの端の間の n セルの水位(離散の式の厳密解)と単位幅の流量"""
    n, dx, K = c['n'], c['dx'], c['K']
    g = K / dx
    fb = bed / (bed + g) if bed else 1.0     # 河床の漏水係数形の係数
    phi = lambda h: 0.5 * K * h * h / dx

    def down(q):
        """流量 q のときの、上流の端からたどった壁の上流側の水位 hu と、下流の端からたどった壁の下流側の水位 hd"""
        hu = math.sqrt(c['h1'] ** 2 - 2.0 * q * dx * (nw - 1) / K)
        hd = math.sqrt(c['h2'] ** 2 + 2.0 * q * dx * (n - 1 - nw) / K)
        return hu, hd

    def resid(q):
        hu, hd = down(q)
        return (phi(hu) - phi(hd)) * fb * wall_factor(hu, crest, lam, g * fb) - q

    qmax = K * (c['h1'] ** 2 - c['h2'] ** 2) / (2.0 * dx * (n - 1))
    q = bisect(resid, 0.0, qmax * (1.0 + 1e-12)) if resid(qmax) < 0.0 else qmax
    prof = [math.sqrt(c['h1'] ** 2 - 2.0 * q * dx * i / K) for i in range(nw)]
    prof += [math.sqrt(c['h2'] ** 2 + 2.0 * q * dx * (n - 1 - i) / K) for i in range(nw, n)]
    return prof, q


def check_levels(c, label, h, lam, crest, nw, bed, tol, first=0):
    """水位の分布 h の並び(幅の方向の列ごと)を、セル first から先で定常解と比べて、流量を返す"""
    K, dx, n = c['K'], c['dx'], c['n']
    prof, q = steady_profile(c, lam, crest, nw, bed)
    err = max(abs(x - y) for col in h for x, y in zip(col[first:], prof[first:]))
    # 下流側の水位の 2 乗の差から求めた流量
    qm = K * (h[0][nw] ** 2 - h[0][n - 1] ** 2) / (2.0 * dx * (n - 1 - nw))
    print(f'  {label:34s} {qm:11.4e} {q:11.4e}  {h[0][nw - 1]:8.4f} {h[0][nw]:8.4f}')
    verdict(err <= tol, f'{label}: levels within {err:.1e} m of the exact solution (tolerance {tol} m)')
    return q


def check_steady(res):
    c = mk.STEADY
    n, L = c['n'], c['dx'] * (c['n'] - 1)
    nstr = len(mk.STRIPS)
    nx, ny = max(nstr * (W + GAP) - GAP, n), n + GAP + W
    tms = read_times(res)
    m1 = read_map(res, 'Hg', tms[-1][0], nx, ny)
    m0 = read_map(res, 'Hg', tms[-2][0], nx, ny)
    print(f'Check_gwwall steady: {res} at t = {tms[-1][1]:.0f} s, fixed levels {c["h1"]} m and {c["h2"]} m, L = {L:.0f} m')
    drift = max(abs(x - y) for p, q in zip(m0, m1) for x, y in zip(p, q)) / c['Sy']
    verdict(drift <= 1e-5, f'steady: change over the last output interval {drift:.1e} m')
    print('  strip                               q (m2/s): model      exact        h_u      h_d (m) at the wall')
    names = ['strip 1, leaky wall', 'strip 2, impervious, crest 10 m', 'strip 3, leaky, crest 10 m', 'strip 4, no wall']
    for m, strip in enumerate(mk.STRIPS):
        lam, crest = mk.strip_wall(c, strip)
        h = [[m1[j][m * (W + GAP) + w] / c['Sy'] for j in range(n)] for w in range(W)]
        q = check_levels(c, names[m], h, lam, crest, c['n1'], None, 1e-4)
        if strip[1] != 'crest':
            a = c['K'] / lam if lam > 0.0 else 0.0
            qa = c['K'] * (c['h1'] ** 2 - c['h2'] ** 2) / (2.0 * (L + a))
            verdict(abs(q / qa - 1.0) < 1e-9, f'{names[m]}: q = K (h1^2 - h2^2) / (2 (L + {a:.0f} m)) = {qa:.4e} m2/s')
    h = [[m1[n + GAP + w][i] / c['Sy'] for i in range(n)] for w in range(W)]
    check_levels(c, 'strip 5, strip 1 along x', h, c['lam'], mk.NOCREST, c['n1'], None, 1e-4)


def check_bed(res):
    c = mk.STEADY
    n, L, K = c['n'], c['dx'] * (c['n'] - 1), c['K']
    k, t = read_times(res)[-1]
    m1 = read_map(res, 'Hg', k, W, n)
    print(f'Check_gwwall bed: {res} at t = {t:.0f} s, L = {L:.0f} m, K/lambda = {K / c["lam"]:.0f} m, '
          f'K/lambda_bed = {K / c["bed"]:.0f} m')
    print('  strip                               q (m2/s): model      exact        h_u      h_d (m) at the wall')
    h = [[m1[j][w] / c['Sy'] for j in range(n)] for w in range(W)]
    # 河道のセルは、鉛直の補給の後に側方流で q·dt/(Sy·Δ) = 8 mm 下がった値が出力されるので、その先のセルで比べる
    q = check_levels(c, 'wall + river bed', h, c['lam'], mk.NOCREST, 1, c['bed'], 1e-3, first=1)
    qa = K * (c['h1'] ** 2 - c['h2'] ** 2) / (2.0 * (L + K / c['lam'] + K / c['bed']))
    verdict(abs(q / qa - 1.0) < 1e-9, f'q = K (h1^2 - h2^2) / (2 (L + K/lambda + K/lambda_bed)) = {qa:.4e} m2/s')


# ----------------------------------------------------------------------
# 平面(plan)
# ----------------------------------------------------------------------
def linfit(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return my - b * mx, b


def check_plan(res):
    c = mk.PLAN
    ic, jc, half = mk.plan_diag(c)
    nx, ny = ic + half + 1, 2 * half + 1
    tms = read_times(res)
    m1 = read_map(res, 'Hg', tms[-1][0], nx, ny)
    m0 = read_map(res, 'Hg', tms[-2][0], nx, ny)
    K, dx, d = c['K'], c['dx'], DR
    print(f'Check_gwwall plan: {res} at t = {tms[-1][1]:.0f} s')
    drift = max(abs(x - y) for p, q in zip(m0, m1) for x, y in zip(p, q)) / c['Sy']
    verdict(drift <= 1e-5, f'steady: change over the last output interval {drift:.1e} m')
    err = 0.0
    for j in range(c['nr']):
        he = math.sqrt(c['h1'] ** 2 - (c['h1'] ** 2 - c['h2'] ** 2) * j / (c['nr'] - 1))
        err = max(err, max(abs(m1[j][i] / c['Sy'] - he) for i in range(c['nw'])))
    verdict(err <= 1e-4, f'wall parallel to the flow: levels within {err:.1e} m of the solution without a wall '
            '(tolerance 1e-4 m)')
    # 45° の壁: 帯の中央の列(|v| <= 4)の Φ = h²/2 を、壁と両端から離れた所で直線に当て、壁の位置(u = 0.5)へ延ばす
    pts = {-1: ([], []), 1: ([], [])}
    for j in range(ny):
        for i in range(c['nw'] + GAP, nx):
            u, v = (i - ic) + (j - jc), (i - ic) - (j - jc)
            if abs(v) > 4 or not (3 <= abs(u - 0.5) <= c['a'] - 3):
                continue
            s = 1 if u > 0 else -1
            pts[s][0].append(u - 0.5)
            pts[s][1].append(0.5 * (m1[j][i] / c['Sy']) ** 2)
    (a1, b1), (a2, b2) = linfit(*pts[-1]), linfit(*pts[1])
    q = -K * 0.5 * (b1 + b2) / (dx / math.sqrt(2.0))     # 単位幅の流量(u の 1 は Δ/√2)
    leff = q / (a1 - a2)
    exp = (2.0 - d) / math.sqrt(2.0)
    print(f'  45-degree wall: q = {q:.4e} m2/s, slopes on the two sides differ by {100 * abs(b1 / b2 - 1):.2f} %')
    verdict(abs(leff / c['lam'] / exp - 1.0) <= 0.03, f'45-degree wall: effective leakance / lambda = {leff / c["lam"]:.4f}, '
            f'expected (2 - d)/sqrt(2) = {exp:.4f} (tolerance 3 %)')


# ----------------------------------------------------------------------
# 壁のない面だけの壁(none)
# ----------------------------------------------------------------------
def check_none(res):
    c = mk.PLAN
    ic, jc, half = mk.plan_diag(c)
    nx, ny = ic + half + 1, 2 * half + 1
    off = os.path.join(os.path.dirname(res), 'result_off')
    raw = lambda r, k: open(os.path.join(r, f'Hg{k:04d}.bil'), 'rb').read()
    ks = [k for k, _ in read_times(res)]
    print(f'Check_gwwall none: {res} and {off}, {len(ks)} maps')
    ndiff = sum(raw(res, k) != raw(off, k) for k in ks)
    verdict(ndiff == 0, f'a wall whose crest is below the aquifer base: {ndiff} of {len(ks)} maps differ from the run '
            'without f_gwwall')
    # 流れのない計算どうしの一致では意味がないので、水位を与えるセルのほかで水位が動いていることも見る
    with open(os.path.join(mk.OUT, 'plan_rw.txt')) as f:
        fixed = [[int(v) > 0 for v in line.split()] for line in f]
    m0, m1 = read_map(res, 'Hg', ks[0], nx, ny), read_map(res, 'Hg', ks[-1], nx, ny)
    move = max(abs(m1[j][i] - m0[j][i]) for j in range(ny) for i in range(nx) if not fixed[j][i]) / c['Sy']
    verdict(move >= 0.5, f'the level moves by up to {move:.2f} m during the run (at least 0.5 m)')


# ----------------------------------------------------------------------
# 貯留と越流(fill)
# ----------------------------------------------------------------------
def fill_exact(c):
    """構成 fill の厳密解の水位: 壁を立てる前の定常と、越流しているときの定常"""
    K, dx, Wr, n, n1 = c['K'], c['dx'], c['W'], c['n'], c['n1']
    # 壁を立てる前: セルの面を通る流量 = その先のセルの涵養
    nat = [c['h0']]
    for i in range(1, n):
        nat.append(math.sqrt(nat[-1] ** 2 + 2.0 * dx / K * Wr * dx * (n - i)))
    # 越流の定常: 壁の面を通る流量 = 内陸側の涵養。壁の海側は壁を立てる前と同じに戻る
    hd, qin = nat[n1 - 1], Wr * dx * (n - n1)
    hu = bisect(lambda x: K * (x * x - hd * hd) / (2.0 * dx) * wall_factor(x, c['crest'], 0.0, K / dx) - qin, c['crest'], c['ground'])
    end = nat[:n1] + [hu]
    for i in range(n1 + 1, n):
        end.append(math.sqrt(end[-1] ** 2 + 2.0 * dx / K * Wr * dx * (n - i)))
    return nat, end


def check_fill(res):
    c = mk.FILL
    dx, Wr, Sy, n, n1 = c['dx'], c['W'], c['Sy'], c['n'], c['n1']
    res0 = res + '0'
    lev = lambda r, k: [q[1] / Sy for q in read_map(r, 'Hg', k, W, n)]
    nat, end = fill_exact(c)
    h = lev(res0, read_times(res0)[-1][0])
    e = max(abs(x - y) for x, y in zip(h, nat))
    print(f'Check_gwwall fill: {res0} -> {res}')
    # (側方流は、そのステップの涵養を入れた後の水位で計算するので、出力の水位は W·dt/Sy = 1e-4 m 低い)
    verdict(e <= 5e-4, f'before the wall: levels within {e:.1e} m of the steady solution with recharge (tolerance 5e-4 m)')
    tms = read_times(res)
    ser = [(t, lev(res, k)) for k, t in tms]
    vol = lambda q: Sy * dx * sum(q[n1:])
    v0 = vol(ser[0][1])
    qin = Wr * dx * (n - n1)
    verdict(max(abs(x - y) for x, y in zip(ser[0][1], h)) <= 1e-6, 'the run with the wall starts from the saved state')
    # 天端に達するまで: 内陸側の貯留の増分 = 涵養
    below = [q for q in ser if q[1][n1] < c['crest']]
    worst = max(abs((vol(q) - v0) - qin * t) / (qin * below[-1][0]) for t, q in below)
    verdict(worst <= 1e-5, f'until the level at the wall reaches the crest ({below[-1][0] / 86400:.1f} days): the inland storage '
            f'grows by the recharge (max difference {worst:.1e} of the total)')
    q = ser[-1][1]
    e = max(abs(x - y) for x, y in zip(q, end))
    verdict(e <= 5e-4, f'overflow, steady: levels within {e:.1e} m of the exact solution (tolerance 5e-4 m; level at the wall '
            f'{q[n1]:.4f} m = crest + {q[n1] - c["crest"]:.4f} m, exact {end[n1]:.4f} m)')
    lo = min(q2[n1 - 1] for _, q2 in ser)
    print(f'  info level just seaward of the wall: {nat[n1 - 1]:.3f} m before, lowest {lo:.3f} m while filling')


# ----------------------------------------------------------------------
# 塩水(salt・barrier)
# ----------------------------------------------------------------------
def check_salt(res):
    c = mk.SALT
    b = -c['base']
    mu = (1 + 1j) * math.sqrt(2.0 * math.pi / mk.TM2 * c['Sy'] / (2.0 * c['K'] * (1.0 + c['eps']) * b))
    strips = []
    edge = (3.0 - DR) / 3.0                  # 海のセルとの通しやすさの、幅 3 列の平均(縁の列は 1 − d/2)
    for m, (lam, crest, nw) in enumerate(c['strips']):
        # 海のセルの中心から先頭のセルの中心までの抵抗 (Δ + 海岸線の壁)/edge のうち、先頭のセルの半分を除いた分
        rhalf = (c['dx'] + (c['K'] / lam if nw == 0 else 0.0)) / edge - 0.5 * c['dx']
        if crest < c['base']:
            label, a = 'no wall', 0.0
        elif crest < 0.0:
            r = (0.0 - crest) / b            # 天端より上の割合(平均水位で)。λ = 0 では F = r
            label, a = f'impervious wall, crest {crest:.0f} m', c['dx'] * (1.0 / r - 1.0)
        elif lam > 0.0:
            label, a = f'leaky wall on the coast (K/lambda = {c["K"] / lam:.0f} m)', 0.0     # 抵抗は rhalf に入っている
        else:
            label, a = 'impervious wall', None
        strips.append((label, nw, c['nland'] - nw, a, rhalf, m * (W + GAP)))
    check_periodic('salt', res, c, strips, mu, c['nsea'], 'Hg', 0.01, 0.02, 0.05)
    nstr = len(strips)
    nx, ny = nstr * W + (nstr - 1) * GAP, c['nsea'] + c['nland']
    worst = 0.0
    for k, _ in read_times(res):
        hg, hs = read_map(res, 'Hg', k, nx, ny), read_map(res, 'Hgs', k, nx, ny)
        for j in range(c['nsea'], ny):
            worst = max(worst, max(abs(x - y) for x, y in zip(hg[j], hs[j])))
    verdict(worst <= 1e-6, f'the aquifer stays all salt: max |Hg - Hgs| = {worst:.1e} m')


def barrier_theory(c):
    """構成 barrier の、壁のないときの Dupuit–Ghyben–Herzberg の定常解: セルの中心の水位 η と界面の標高(帯水層の底で
    頭打ち)、くさびの先端のあるセル。海のセルの中心(η = 0)から、各面の流量 = その先の涵養で η をたどる。淡水の
    厚さは、界面の深さ η/ε が帯水層の底に達するまで (1 + 1/ε)η、その先は D + η"""
    D = -c['base']
    thick = lambda h: min((1.0 + 1.0 / c['eps']) * h, D + h)
    eta, e = [], 0.0
    for i in range(c['nland']):
        q = c['W'] * c['dx'] * (c['nland'] - i)
        e = bisect(lambda u: c['K'] * 0.5 * (thick(e) + thick(u)) * (u - e) / c['dx'] - q, e, c['ground'])
        eta.append(e)
    zeta = [max(-v / c['eps'], -D) for v in eta]
    return eta, zeta, next(i for i, z in enumerate(zeta) if z <= -D)


def check_barrier(res):
    c = mk.BARRIER
    K, dx, Sy, Wr, D, n = c['K'], c['dx'], c['Sy'], c['W'], -c['base'], c['nland']
    nx, ny = 2 * W + GAP, c['nsea'] + n
    k, t = read_times(res)[-1]
    hg, hs = read_map(res, 'Hg', k, nx, ny), read_map(res, 'Hgs', k, nx, ny)
    eta, zeta, toe = barrier_theory(c)
    n1 = c['n1']
    print(f'Check_gwwall barrier: {res} at t = {t / 86400:.0f} days; wall at {n1 * dx:.0f} m from the coast, '
          f'toe without the wall at {toe * dx:.0f}-{(toe + 1) * dx:.0f} m')
    print('     x (m)   level (m): wall, no wall, theory    interface (m): wall, no wall, theory')
    lev = [[c['base'] + hg[c['nsea'] + i][s * (W + GAP) + 1] / Sy for i in range(n)] for s in (0, 1)]
    ifc = [[c['base'] + hs[c['nsea'] + i][s * (W + GAP) + 1] / Sy for i in range(n)] for s in (0, 1)]
    for i in range(0, toe + 4):
        print(f'   {"|" if i == n1 else " "} {(i + 0.5) * dx:6.1f}   {lev[0][i]:8.4f} {lev[1][i]:8.4f} {eta[i]:8.4f}      '
              f'{ifc[0][i]:8.3f} {ifc[1][i]:8.3f} {zeta[i]:8.3f}')
    for s, label, nn in ((0, 'with the wall (sea side)', n1), (1, 'without a wall (up to the toe)', toe)):
        ei = max(abs(ifc[s][i] - zeta[i]) for i in range(nn))
        verdict(ei <= 0.05 * D, f'{label}: interface within {ei:.2f} m of the Dupuit-Ghyben-Herzberg solution '
                f'(tolerance {0.05 * D:.1f} m = 5 % of the depth)')
    # 壁の面: 天端より上の淡水だけが流れる。q = K h_e Δη/Δ·F、F = (η_u − 天端)/(η_u + D)、h_e = 両側の全厚の平均
    q = Wr * dx * (n - n1)
    crest = c['strips'][0][1]
    ed, eu = lev[0][n1 - 1], lev[0][n1]
    ex = bisect(lambda x: K * (D + 0.5 * (x + ed)) * (x - ed) / dx * wall_factor(x + D, crest + D, 0.0, K / dx) - q, ed, c['ground'])
    verdict(abs(eu - ex) <= 0.02 * (ex - ed), f'level step at the wall {eu - ed:.4f} m, expected {ex - ed:.4f} m for the fresh water '
            f'passing above the crest (tolerance 2 %)')
    inland = max(hs[c['nsea'] + i][w] for i in range(n1, n) for w in range(W))
    free = Sy * dx * sum((ifc[1][i] - c['base']) for i in range(n1, n))
    verdict(inland == 0.0, f'no salt passes the wall: max Hgs on the inland side = {inland:.1e} m '
            f'(without a wall {free:.2f} m2 of salt water per metre of coast is there)')


def main():
    checks = dict(tide=check_tide, steady=check_steady, bed=check_bed, plan=check_plan, none=check_none, fill=check_fill,
                  salt=check_salt, barrier=check_barrier)
    if len(sys.argv) != 3 or sys.argv[1] not in checks:
        print('usage: Check_gwwall.py {' + '|'.join(checks) + '} <result dir>')
        return 2
    checks[sys.argv[1]](sys.argv[2].rstrip('/'))
    print(f'Check_gwwall {sys.argv[1]}: {"PASS" if RC[0] == 0 else "FAIL"}')
    return RC[0]


if __name__ == '__main__':
    sys.exit(main())
