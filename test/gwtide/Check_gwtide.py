#!/usr/bin/env python3
"""gwtide の検定: 沿岸帯水層の潮汐応答を解析解と比べる(developer.md §155)。

  python3 Check_gwtide.py semi   result_semi     半無限の帯水層(Jacob 1950・Ferris 1951)
  python3 Check_gwtide.py wall   result_wall     内陸の端で閉じた帯水層(端での反射を含む解)
  python3 Check_gwtide.py dam    result_dam      地下ダムの止水壁を挟む潮汐応答(壁の海側は wall と同じ解、内陸側は動かない)
  python3 Check_gwtide.py nonlin result_nonlin   振幅の大きい潮汐の平均水位の上昇(Philip 1973)

帯水層は全層が塩水なので、淡塩2層の地下の塩水 zone と合計の側方流を合わせた流量は K(1+ε)·b·∇η
(ε = (ρs − ρf)/ρf。塩水の水頭を淡水の水頭に直した分)になり、線形化した拡散係数は
D = K(1+ε)b/Sy。潮位 A·sin(ωt) に対する解は、海からの距離 x で

  semi:  h = A·e^{−kx}·sin(ωt − kx)、k = √(ω/(2D))(振幅の減衰と位相の遅れが同じ k)
  wall:  h = A·Re[cosh(κ(L−x))/cosh(κL)·e^{iωt}]、κ = (1+i)k(x = L で流れがない)

x は、海に接する陸のセルの隣の海のセルの中心から測る(海側境界は、海のセルの中心の水頭と陸のセルの
水頭の差で交換するので、実効の海岸は海のセルの中心にある)。L は海のセルの中心から陸の南端の面まで。

各セルの水位の時系列(最後の 2 周期。分布出力は 1/72 周期ごと)に、平均・基本の周期・その 2 倍の周期の
正弦を最小二乗で当てはめ、基本の周期の振幅と位相の遅れを求める。判定:

  semi   (1) 振幅の対数と位相の遅れの、海からの距離に対する傾き(x = 0.5/k〜5/k で当てはめ)が k の
             ±1 %(潮汐法で振幅からと位相から逆算した拡散係数が、与えた D の ±2 %)
         (2) x ≤ 5/k の各セルの振幅が解の ±1.5 %、位相の遅れが ±0.02 rad
  wall   (3) 陸の各セルの振幅が解の ±1.5 %、位相の遅れが ±0.02 rad
  dam    (3) 止水壁の海側の各セルについて (3) と同じ(L は海のセルの中心から壁の面まで)
         (6) 止水壁と内陸側のセルの地下の貯留 Hg が、解析した出力のすべてで初期(最初の解析の出力)とビット一致
             (壁の手前の地下水位が天端に届かないので、壁のセルは乾いたまま水を通さない)
  nonlin (4) 内陸の端の平均水位が √(b0² + A²/2) − b0 の ±3 %
         (5) 飽和厚の二乗の時間平均の、海に接するセルから内陸の端までの差が A²/2 の 3 % 以内
             (時間平均の流量が 0 の周期的な定常で、b² の平均がどこでも等しいこと)

分布は bil(float32)で読む。CI のランナーで回すので標準ライブラリだけで書く(developer.md §10)。
"""
import cmath
import math
import os
import struct
import sys

# 使い方の表示(端末に出す文は英語。developer.md §34.2)。冒頭の docstring は日本語の説明として残す
USAGE = """Check_gwtide.py: checks of gwtide: the tidal response of a coastal aquifer against analytical solutions
(developer.md §155)

  python3 Check_gwtide.py semi   result_semi     semi-infinite aquifer (Jacob 1950, Ferris 1951)
  python3 Check_gwtide.py wall   result_wall     aquifer closed at the inland end (with the reflection at the end)
  python3 Check_gwtide.py dam    result_dam      tidal response across the cutoff wall of a subsurface dam
                                                 (sea side: the wall solution; inland side: no motion)
  python3 Check_gwtide.py nonlin result_nonlin   rise of the mean water level under a large tide (Philip 1973)
"""

NX = 3            # 列数(東西)。真ん中の列を使う
NSEA = 2          # 海の行数(北端)
SY = 0.2          # 有効間隙率
K = 36000.0 / 3.6e6       # 側方の透水係数 (m/s)
EPS = 0.025               # (ρs − ρf)/ρf
TM2 = 12.42 * 3600.0      # M2 分潮の周期 (s)
OMEGA = 2.0 * math.pi / TM2

CASES = {
    #         底 (m)  振幅 (m)  Δx (m)  陸の行数
    'semi': (-20.0, 0.5, 10.0, 145),
    'wall': (-20.0, 0.5, 10.0, 30),
    'dam': (-20.0, 0.5, 10.0, 51),
    'nonlin': (-5.0, 1.0, 5.0, 60),
}
DAM_ROW = 30      # 構成 dam の止水壁の行(陸の先頭から数えて 0 始まり。make_input.py と同じ)

TOL = {
    'slope': 0.01,      # (1) 傾き / k − 1
    'amp': 0.015,       # (2)(3) 振幅 / 解 − 1
    'phase': 0.02,      # (2)(3) 位相の遅れの差 (rad)
    'mean': 0.03,       # (4) 内陸の端の平均水位 / 解 − 1
    'b2': 0.03,         # (5) b² の平均の差 / (A²/2)
}


def frames(res):
    """分布出力の番号と時刻(9000 番台の統計を除く)"""
    out = []
    with open(os.path.join(res, 'FILENUMBER.csv')) as f:
        next(f)
        for line in f:
            r = [c.strip() for c in line.split(',')]
            if len(r) >= 3 and int(r[0]) < 9000:
                out.append((int(r[0]), float(r[2])))
    return out


def read_column(path, ny):
    """float32 の bil の真ん中の列(先頭行が北端)"""
    with open(path, 'rb') as f:
        data = f.read()
    v = struct.unpack('<%df' % (NX * ny), data[:4 * NX * ny])
    return [v[j * NX + NX // 2] for j in range(ny)]


def solve(a, b):
    """小さな線形方程式 a x = b をガウスの消去法で解く(部分ピボット)"""
    n = len(b)
    m = [list(a[i]) + [b[i]] for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        for r in range(c + 1, n):
            f = m[r][c] / m[c][c]
            for q in range(c, n + 1):
                m[r][q] -= f * m[c][q]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (m[r][n] - sum(m[r][q] * x[q] for q in range(r + 1, n))) / m[r][r]
    return x


def harmonic(ts, ys):
    """y = m + s·(t − t̄)/T + a cos ωt + b sin ωt + c cos 2ωt + d sin 2ωt の最小二乗。平均、振幅、位相の
    遅れ(rad)を返す(潮位 A sin ωt に対して y の基本の周期の成分を A' sin(ωt − φ) と書いたときの A' と φ)。
    一次の傾き s は、内陸でまだ続いている平均水位のゆっくりした変化(初期の静止状態からの移り変わり)を
    吸収するために入れる(潮汐の解析で傾向を除くのと同じ)。入れないと、海から 4/k より遠いセルで、その
    変化が基本の周期の成分に漏れて位相が 0.02 rad ずれる"""
    tm = sum(ts) / len(ts)
    basis = [lambda t: 1.0, lambda t: (t - tm) / TM2,
             lambda t: math.cos(OMEGA * t), lambda t: math.sin(OMEGA * t),
             lambda t: math.cos(2 * OMEGA * t), lambda t: math.sin(2 * OMEGA * t)]
    n = len(basis)
    ata = [[sum(basis[p](t) * basis[q](t) for t in ts) for q in range(n)] for p in range(n)]
    aty = [sum(basis[p](t) * y for t, y in zip(ts, ys)) for p in range(n)]
    c = solve(ata, aty)
    amp = math.hypot(c[2], c[3])
    lag = -math.atan2(c[2], c[3])      # a cos + b sin = A' sin(ωt + ψ)、ψ = atan2(a, b)、遅れ φ = −ψ
    return c[0], amp, lag


def series(case, res):
    """最後の 2 周期の各陸のセルの水位の時系列(時刻のリストと、行ごとの水位のリスト)"""
    base, amp, dx, nland = CASES[case]
    ny = NSEA + nland
    fr = frames(res)
    t_end = fr[-1][1]
    sel = [(k, t) for k, t in fr if t > t_end - 2.0 * TM2 + 1.0]
    ts = [t for _, t in sel]
    cols = [read_column(os.path.join(res, 'Hg%04d.bil' % k), ny) for k, _ in sel]
    eta = [[base + cols[n][NSEA + r] / SY for n in range(len(sel))] for r in range(nland)]
    return ts, eta


def linfit(xs, ys):
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return sxy / sxx


def unwrap(phis):
    out = [phis[0]]
    for p in phis[1:]:
        q = p
        while q - out[-1] > math.pi:
            q -= 2.0 * math.pi
        while q - out[-1] < -math.pi:
            q += 2.0 * math.pi
        out.append(q)
    return out


def check_semi(res):
    base, amp, dx, nland = CASES['semi']
    ts, eta = series('semi', res)
    d = K * (1.0 + EPS) * (0.0 - base) / SY
    k = math.sqrt(OMEGA / (2.0 * d))
    fits = [harmonic(ts, e) for e in eta]
    xs = [(r + 1) * dx for r in range(nland)]
    lags = unwrap([f[2] for f in fits])
    ok = True
    sel = [r for r in range(nland) if 0.5 / k <= xs[r] <= 5.0 / k]
    sa = -linfit([xs[r] for r in sel], [math.log(fits[r][1]) for r in sel])
    sp = linfit([xs[r] for r in sel], [lags[r] for r in sel])
    da = OMEGA / (2.0 * sa * sa)
    dp = OMEGA / (2.0 * sp * sp)
    print(f'semi: D = K(1+eps)b/Sy = {d:.4f} m2/s, 1/k = {1.0 / k:.2f} m')
    for name, s, dd in (('amplitude', sa, da), ('phase', sp, dp)):
        rel = s / k - 1.0
        flag = 'ok  ' if abs(rel) <= TOL['slope'] else 'FAIL'
        ok = ok and abs(rel) <= TOL['slope']
        print(f'  {flag} (1) slope of the {name:9s} = {s:.6f} 1/m (k = {k:.6f}, {rel:+.2%}); '
              f'tidal method D = {dd:.4f} m2/s ({dd / d - 1.0:+.2%})')
    emax = 0.0
    pmax = 0.0
    for r in range(nland):
        if xs[r] > 5.0 / k:
            break
        a_th = amp * math.exp(-k * xs[r])
        emax = max(emax, abs(fits[r][1] / a_th - 1.0))
        pmax = max(pmax, abs(lags[r] - k * xs[r]))
    for name, v, tol, unit in (('amplitude', emax, TOL['amp'], ''), ('phase lag', pmax, TOL['phase'], ' rad')):
        flag = 'ok  ' if v <= tol else 'FAIL'
        ok = ok and v <= tol
        vs = f'{v:.2%}' if not unit else f'{v:.4f}{unit}'
        print(f'  {flag} (2) max |{name} error| for x <= 5/k = {vs} (tolerance {tol if unit else f"{tol:.1%}"}{unit})')
    return ok


def check_wall(res, case='wall', nopen=None):
    """(3): 閉じた面までの nopen 行(既定は陸の全行)の振幅と位相の遅れを、閉じた帯水層の解と比べる"""
    base, amp, dx, nland = CASES[case]
    if nopen is None:
        nopen = nland
    ts, eta = series(case, res)
    eta = eta[:nopen]
    d = K * (1.0 + EPS) * (0.0 - base) / SY
    k = math.sqrt(OMEGA / (2.0 * d))
    kap = complex(k, k)
    length = (nopen + 0.5) * dx
    fits = [harmonic(ts, e) for e in eta]
    lags = unwrap([f[2] for f in fits])
    emax = 0.0
    pmax = 0.0
    for r in range(nopen):
        x = (r + 1) * dx
        h = amp * cmath.cosh(kap * (length - x)) / cmath.cosh(kap * length)
        emax = max(emax, abs(fits[r][1] / abs(h) - 1.0))
        pmax = max(pmax, abs(lags[r] + cmath.phase(h)))
    hend = amp * abs(1.0 / cmath.cosh(kap * length))
    print(f'{case}: L = {length:.1f} m = {length * k:.2f}/k; amplitude at the closed end {fits[-1][1]:.4f} m '
          f'(solution {abs(amp * cmath.cosh(kap * (length - nopen * dx)) / cmath.cosh(kap * length)):.4f} m; '
          f'{hend / (amp * math.exp(-k * length)):.2f} times the open aquifer at the end)')
    ok = True
    for name, v, tol, unit in (('amplitude', emax, TOL['amp'], ''), ('phase lag', pmax, TOL['phase'], ' rad')):
        flag = 'ok  ' if v <= tol else 'FAIL'
        ok = ok and v <= tol
        vs = f'{v:.2%}' if not unit else f'{v:.4f}{unit}'
        print(f'  {flag} (3) max |{name} error| over the land cells = {vs} (tolerance {tol if unit else f"{tol:.1%}"}{unit})')
    return ok


def check_dam(res):
    """(3) 止水壁の海側を閉じた帯水層の解と比べ、(6) 止水壁と内陸側の Hg が動かないことを確かめる"""
    ok = check_wall(res, 'dam', DAM_ROW)
    base, amp, dx, nland = CASES['dam']
    ny = NSEA + nland
    fr = frames(res)
    t_end = fr[-1][1]
    sel = [k for k, t in fr if t > t_end - 2.0 * TM2 + 1.0]
    first = None
    moved = 0
    for k in sel:
        with open(os.path.join(res, 'Hg%04d.bil' % k), 'rb') as f:
            data = f.read()
        inland = data[4 * NX * (NSEA + DAM_ROW):4 * NX * ny]
        if first is None:
            first = inland
        elif inland != first:
            moved += 1
    vals = struct.unpack('<%df' % (NX * (nland - DAM_ROW)), first)
    flag = 'ok  ' if moved == 0 else 'FAIL'
    print(f'  {flag} (6) Hg of the wall row and the {nland - DAM_ROW - 1} inland rows identical in all {len(sel)} '
          f'analysed outputs ({moved} differ); wall row Hg = {vals[NX // 2]:.4f}, '
          f'inland water table = {base + vals[NX + NX // 2] / SY:+.4f} m')
    return ok and moved == 0


def check_nonlin(res):
    base, amp, dx, nland = CASES['nonlin']
    ts, eta = series('nonlin', res)
    b0 = 0.0 - base
    mean_th = math.sqrt(b0 * b0 + amp * amp / 2.0) - b0
    means = [sum(e) / len(e) for e in eta]
    b2 = [sum((v - base) ** 2 for v in e) / len(e) for e in eta]
    ok = True
    rel = means[-1] / mean_th - 1.0
    flag = 'ok  ' if abs(rel) <= TOL['mean'] else 'FAIL'
    ok = ok and abs(rel) <= TOL['mean']
    print(f'nonlin: A/b0 = {amp / b0:.2f}; mean water table at the closed end {means[-1]:.5f} m, '
          f'solution sqrt(b0^2 + A^2/2) - b0 = {mean_th:.5f} m')
    print(f'  {flag} (4) mean water-table rise at the closed end: {rel:+.2%} (tolerance {TOL["mean"]:.0%})')
    spread = (max(b2) - min(b2)) / (amp * amp / 2.0)
    flag = 'ok  ' if spread <= TOL['b2'] else 'FAIL'
    ok = ok and spread <= TOL['b2']
    print(f'  {flag} (5) spread of <b^2> along the aquifer = {spread:.2%} of A^2/2 '
          f'(<b^2> from {min(b2):.4f} to {max(b2):.4f} m2; b0^2 + A^2/2 = {b0 * b0 + amp * amp / 2.0:.4f} m2)')
    print(f'       mean water table next to the sea {means[0]:.5f} m (amplitude there {harmonic(ts, eta[0])[1]:.4f} m)')
    return ok


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in CASES:
        print(USAGE)
        sys.exit(2)
    case, res = sys.argv[1], sys.argv[2]
    ok = {'semi': check_semi, 'wall': check_wall, 'dam': check_dam, 'nonlin': check_nonlin}[case](res)
    print(f'=== gwtide {case}: {"PASS" if ok else "FAIL"} ===')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
