#!/usr/bin/env python3
"""test/gwbank の検定: 洪水による河岸貯留を解析解と比べる(developer.md §157)。

  python3 Check_gwbank.py {open|leak} <結果のディレクトリ>

河道の水位 η(t) = η0 + s(t)、s(t) = (h0/2)(1 − cos 2πt/τ)(0 <= t <= τ、その後 0)に対する、半無限の
帯水層(拡散係数 D = K b / Sy)の線形の解を、単位の段の応答の Duhamel 積分で求める。

  open(河床の抵抗なし。Cooper & Rorabaugh 1963): 河岸で h = s(t)
      段の応答  h1(x, t) = erfc(ξ)、ξ = x / (2√(Dt))
  leak(半透水性の河岸。Hall & Moench 1972): 河岸で −T ∂h/∂x = (T/a)(s − h)、a = K/λ = 20 m
      段の応答  h1(x, t) = erfc(ξ) − exp(−ξ²)·erfcx(ξ + β)、β = √(Dt)/a(Carslaw & Jaeger の放射境界)

x は河道のセルの中心から測る(水位規定の河道のセルの中心の水頭と河岸のセルの水頭の差で交換するので、
実効の河岸は河道のセルの中心)。比べる貯留 V(t)(河道 1 m あたりの m²)は、計算では河岸のセルの
(Hg − t = 0 の Hg) の和 × Δy、解では Sy ∫ h dx を河道のセルの縁(x = Δy/2)から外へ積分したもの(x < Δy/2 は
河道のセルで、計算の貯留に入らない)。

合否(どちらの構成も同じ基準。誤差の見積もり: 非線形の透水量係数 h0/(2b) ≈ 0.6 %、空間の離散化
(Δy/ℓ)² ≈ 0.3 %(ℓ = √(Dτ/2) = 92 m)、時間刻みと水位の折れ線は 0.1 % 以下):
  - V(t) の解とのずれが、すべての出力時刻で解の最大値の 1 % 以内
  - 地下水位の上昇 h(x, t) のずれが、x = 5〜200 m・t = 6〜120 h の 25 点で 0.005 m(h0 の 1 %)以内
参考として、V を河道のセルの中心から積分した解とのずれ(実効の河岸の取り違えで生じる量)と、
貯留の最大値・その時刻・終了時(5τ)に残る割合を表示する(判定しない)。
分布は bil(float32)で読む。CI のランナーで回すので標準ライブラリだけで書く(developer.md §10)。
"""
import math
import os
import struct
import sys

NX, NY, DY = 1, 201, 5.0          # 格子(北端の 1 行が河道)
SY, K, B = 0.2, 1e-3, 39.0         # 有効間隙率・透水係数 (m/s)・飽和帯厚 (m)
D = K * B / SY                     # 拡散係数 (m²/s)
H0, TAU = 0.5, 86400.0             # 洪水の水位の上昇量 (m)・継続時間 (s)
HG0 = 0.975 * 40.0 * SY            # 河岸のセルの初めの Hg (m)
A_LEAK = 1e-3 / 5e-5               # leak の a = K/λ (m)
TOL_V = 0.01                       # V: 解の最大値に対する許容
TOL_H = 0.005                      # 地下水位の上昇: 許容 (m)
PROFILE_T = (21600.0, 43200.0, 86400.0, 172800.0, 432000.0)   # 6・12・24・48・120 時間
PROFILE_X = (5.0, 25.0, 50.0, 100.0, 200.0)                   # 河道のセルの中心からの距離 (m)
NSIMP = 400                        # Duhamel 積分の Simpson の区間数


def erfcx(z):
    """exp(z²)·erfc(z)(z >= 0)。大きな z は漸近展開"""
    if z < 25.0:
        return math.exp(z * z) * math.erfc(z)
    z2 = 2.0 * z * z
    s = term = 1.0
    for k in range(1, 10):
        term *= -(2 * k - 1) / z2
        s += term
    return s / (z * math.sqrt(math.pi))


def stage_rate(u):
    """河道の水位の上昇の速さ ds/dt (m/s)"""
    if 0.0 <= u <= TAU:
        return H0 * math.pi / TAU * math.sin(2.0 * math.pi * u / TAU)
    return 0.0


def duhamel(f1, t):
    """∫0^min(t,τ) s'(u) f1(t − u) du。u = t − w² で端の √ の特異性を消して Simpson で積分する"""
    if t <= 0.0:
        return 0.0
    wlo, whi = math.sqrt(max(t - TAU, 0.0)), math.sqrt(t)
    h = (whi - wlo) / NSIMP
    tot = 0.0
    for i in range(NSIMP + 1):
        w = wlo + i * h
        c = 1.0 if i in (0, NSIMP) else (4.0 if i % 2 else 2.0)
        tot += c * stage_rate(t - w * w) * f1(w * w) * 2.0 * w
    return tot * h / 3.0


def step_storage(a):
    """単位の段に対する河岸貯留(河道のセルの中心から積分。m²/m)"""
    def f(t):
        if t <= 0.0:
            return 0.0
        if a is None:
            return 2.0 * SY * math.sqrt(D * t / math.pi)
        b = math.sqrt(D * t) / a
        return SY * a * (erfcx(b) - 1.0 + 2.0 * b / math.sqrt(math.pi))
    return f


def step_head(x, a):
    """単位の段に対する地下水位の上昇"""
    def f(t):
        if t <= 0.0:
            return 0.0
        xi = x / (2.0 * math.sqrt(D * t))
        if a is None:
            return math.erfc(xi)
        return math.erfc(xi) - math.exp(-xi * xi) * erfcx(xi + math.sqrt(D * t) / a)
    return f


def storage_edge(a, t):
    """河道のセルの縁(x = Δy/2)より外の河岸貯留の解と、河道のセルの中心から積分した値"""
    total = duhamel(step_storage(a), t)
    hs = [duhamel(step_head(x, a), t) for x in (0.0, DY / 4.0, DY / 2.0)]
    inner = SY * (DY / 2.0) / 6.0 * (hs[0] + 4.0 * hs[1] + hs[2])   # 0 <= x <= Δy/2(Simpson)
    return total - inner, total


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


def read_column(path):
    """float32 の bil を列の平均で読む(先頭行が北端 = 河道)"""
    with open(path, 'rb') as f:
        data = f.read()
    v = struct.unpack('<%df' % (NX * NY), data[:4 * NX * NY])
    return [sum(v[j * NX:(j + 1) * NX]) / NX for j in range(NY)]


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('open', 'leak'):
        print('usage: Check_gwbank.py {open|leak} <result dir>')
        return 2
    case, res = sys.argv[1], sys.argv[2]
    a = None if case == 'open' else A_LEAK
    rows = []
    # 貯留の基準は t = 0 の出力(float32 に丸めた初めの Hg。丸めの差を消す)。なければ HG0
    p0 = os.path.join(res, 'Hg0000.bil')
    base = read_column(p0) if os.path.exists(p0) else [HG0] * NY
    for k, t in read_times(res):
        p = os.path.join(res, 'Hg%04d.bil' % k)
        if not os.path.exists(p):
            continue
        col = read_column(p)
        vnum = sum(c - b for c, b in zip(col[1:], base[1:])) * DY
        vana, vtot = storage_edge(a, t)
        rows.append((t, vnum, vana, vtot, col))
    if not rows:
        print(f'Check_gwbank {case}: no Hg output in {res}')
        return 1
    vmax = max(r[2] for r in rows)
    label = 'Cooper & Rorabaugh (no bed resistance)' if a is None else f'Hall & Moench (a = K/lambda = {a:.0f} m)'
    print(f'Check_gwbank {case}: {res} vs {label}, D = {D:.4f} m2/s, {len(rows)} outputs')
    print('     t (h)   V model   V exact  diff/Vmax   [V exact from the channel-cell centre: diff/Vmax]')
    rc = 0
    emax = (0.0, 0.0)
    for t, vn, va, vt, _ in rows:
        e = (vn - va) / vmax
        if abs(e) > abs(emax[0]):
            emax = (e, t)
        if abs(t % 21600.0) < 1e-6:
            print(f'   {t / 3600:7.1f}  {vn:8.4f}  {va:8.4f}  {100 * e:+7.3f} %   [{100 * (vn - vt) / vmax:+7.3f} %]')
    ok = abs(emax[0]) <= TOL_V
    rc |= 0 if ok else 1
    print(f'  {"ok  " if ok else "FAIL"} max |V model - V exact| = {100 * abs(emax[0]):.3f} % of the exact maximum '
          f'{vmax:.4f} m2/m (at t = {emax[1] / 3600:.1f} h; tolerance {100 * TOL_V:.1f} %)')
    rn = max(rows, key=lambda r: r[1])
    ra = max(rows, key=lambda r: r[2])
    print(f'  info peak storage: model {rn[1]:.4f} m2/m at {rn[0] / 3600:.1f} h, exact {ra[2]:.4f} m2/m at '
          f'{ra[0] / 3600:.1f} h; left at 5 tau: model {100 * rows[-1][1] / rn[1]:.1f} %, '
          f'exact {100 * rows[-1][2] / ra[2]:.1f} % of the peak')
    # 地下水位の上昇(河岸のセルの中心 x = (j − 1)·Δy)
    worst = (0.0, 0.0, 0.0)
    for tt in PROFILE_T:
        sel = [r for r in rows if abs(r[0] - tt) < 1e-6]
        if not sel:
            print(f'  FAIL no output at t = {tt:.0f} s')
            rc = 1
            continue
        col = sel[0][4]
        line = []
        for x in PROFILE_X:
            j = int(round(x / DY))          # 0 始まりの行(河道 = 0)
            hn = (col[j] - base[j]) / SY
            he = duhamel(step_head(x, a), tt)
            if abs(hn - he) > abs(worst[0]):
                worst = (hn - he, x, tt)
            line.append(f'{x:4.0f} m {hn:+.4f}/{he:+.4f}')
        print(f'   head rise t = {tt / 3600:5.1f} h (model/exact): ' + '  '.join(line))
    ok = abs(worst[0]) <= TOL_H
    rc |= 0 if ok else 1
    print(f'  {"ok  " if ok else "FAIL"} max |head model - exact| = {abs(worst[0]):.4f} m (x = {worst[1]:.0f} m, '
          f't = {worst[2] / 3600:.0f} h; tolerance {TOL_H} m)')
    print(f'Check_gwbank {case}: {"PASS" if rc == 0 else "FAIL"}')
    return rc


if __name__ == '__main__':
    sys.exit(main())
