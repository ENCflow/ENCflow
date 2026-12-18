#!/usr/bin/env python3
"""freshlens の検定: 淡水レンズの定常状態を Dupuit–Ghyben–Herzberg の解と比べる。

  python3 Check_freshlens.py circle  result_circle    構成 1(円の島、界面が底に届かない)
  python3 Check_freshlens.py ellipse result_ellipse   構成 2(楕円の島、界面が底に接する)
  python3 Check_freshlens.py order                    構成 1 と 1b(Δx = 0.2 m)の傾きの誤差の比(収束の次数)

判定は Strack (1976) の放流ポテンシャル Φ で行う。計算の水位 η・界面 ζ から各セルの Φ を求め
(界面が底より上: Φ = (1+γ)(η−H)²/(2γ)、淡水が底まで届く: Φ = ((η−b)² − (1+γ)(H−b)²)/2)、
楕円座標 ρ² = x²/A² + y²/B² に対して Φ = c0 − c1·ρ² を最小二乗で当てはめる。楕円の島では
厳密解が Φ = C(1 − ρ²)、C = R/(2K(1/A² + 1/B²)) なので、

  (1) 傾き c1 が C に一致する(淡水の側方流量が涵養と釣り合う)。海岸線の位置(階段状の
      海岸のどこを海岸とみなすか)に左右されない量。構成 1 の許容 4 % は、内部の辺の淡水の
      通水厚を上流側(陸側)のセルの淡水割合で評価する規則(developer.md §47.7)の一次の誤差
      (1 次元の離散の見積もりで、島の幅 / Δx = 22 のとき 2.5 %。§149.3)の 1.5 倍程度。淡水が
      底まで届く構成 2 の内部はこの誤差を持たないので 2 %
  (2) 当てはめの残差が小さい(向きによらない = 8 近傍の等方性)
  (3) 切片から求めた実効の海岸 ρ_eff = sqrt(c0/c1) が、陸のセルの外縁と海のセルの間にある
  (4) 構成 1: 界面が底より上のセル(レンズの本体)で Ghyben–Herzberg の関係
      ζ = H − (η−H)/γ が成り立つ(塩水が静止している)
  (5) 構成 2: 淡水が底まで届く範囲(くさびの先端の内側)の面積が解析解の楕円に一致する
  (6) order: 構成 1b(Δx = 0.2 m)と構成 1(0.1 m)の傾きの誤差の比が、一次の収束の 2 に近い
      (1.4〜3)

中央の水位・界面(厳密解の中央の値との差)と、構成 2 の海岸沿いのくさびの Ghyben–Herzberg からの
ずれは、合否に使わず値を示す(中央の値は (1) の傾きと (3) の海岸の位置の両方で決まり、海岸の離散化を
含む。構成 2 で界面が底より上にあるのは海岸から 1〜2 セルのくさびだけで、そこは塩水が静止しない)。

海に接する陸のセル(8 近傍のどれかが海)は、海岸の離散化の影響を直接受けるので当てはめから
外す(海岸の扱いは (3) で見る)。分布は bil(float32)で読む。CI のランナーで回すので標準ライブラリだけで書く
(developer.md §10。図化の Fig.py は numpy・matplotlib を使う)。
"""
import math
import os
import struct
import sys

# 使い方の表示(端末に出す文は英語。developer.md §34.2)。冒頭の docstring は日本語の説明として残す
USAGE = """Check_freshlens.py: checks of freshlens: the steady freshwater lens against the Dupuit-Ghyben-Herzberg solution

  python3 Check_freshlens.py circle  result_circle    case 1 (circular island; the interface stays above the bottom)
  python3 Check_freshlens.py ellipse result_ellipse   case 2 (elliptic island; the interface touches the bottom)
  python3 Check_freshlens.py order                    ratio of the slope errors of cases 1b (Δx = 0.2 m) and 1
                                                      (order of convergence)
"""

H = 0.85          # 海面 (m)
BASE = 0.0        # 帯水層の底 (m)
SY = 0.4          # 有効間隙率
K = 612.0 / 3.6e6  # 側方の透水係数 (m/s)
RHOF, RHOS = 1000.0, 1030.0
GAM = (RHOS - RHOF) / RHOF
ZONE2_EPS = 2.0e-3   # 界面が底から 2 mm 以内なら「淡水が底まで届く」(塩水の乾燥判定 salt_eps = 1 mm の 2 倍)

CASES = {
    #          A (m)  B (m)  nx  ny  R (mm/h)  最終フレーム  Δx (m)
    'circle': (1.1, 1.1, 27, 27, 6.8, 12, 0.1),
    'circle2': (1.1, 1.1, 15, 15, 6.8, 12, 0.2),
    'ellipse': (2.2, 1.1, 49, 27, 68.0, 10, 0.1),
}

TOL = {
    'slope': {'circle': 0.04, 'circle2': None, 'ellipse': 0.02},   # |c1/C − 1|(circle2 は order で見る)
    'order': (1.4, 3.0),  # 構成 1b と 1 の傾きの誤差の比
    'resid': 0.01,       # 当てはめの残差の RMS / C
    'gh': 0.005,         # 構成 1: 界面が底より上のセルの |ζ − ζ_GH| (m)
    'zone2': 0.05,       # 構成 2: 淡水が底まで届くセル数の相対差
}


def read_bil(path, nx, ny):
    """float32 の bil を行のリスト(先頭行が北端)で返す"""
    with open(path, 'rb') as f:
        data = f.read()
    v = struct.unpack('<%df' % (nx * ny), data[:4 * nx * ny])
    return [list(v[j * nx:(j + 1) * nx]) for j in range(ny)]


def read_mask(path):
    with open(path) as f:
        return [[int(t) for t in line.split()] for line in f if line.strip()]


def potential(eta, zeta):
    """Strack の放流ポテンシャル(界面が底より上 / 淡水が底まで届く)と、淡水が底まで届くか"""
    d = H - BASE
    zone2 = (zeta - BASE) <= ZONE2_EPS
    if zone2:
        return ((eta - BASE) ** 2 - (1.0 + GAM) * d * d) / 2.0, True
    return (1.0 + GAM) * (eta - H) ** 2 / (2.0 * GAM), False


def fit_slope(case, res):
    """構成 case の結果 res を読み、Φ = c0 − c1 ρ² の当てはめと各量を返す"""
    A, B, nx, ny, rmmh, frame, dx = CASES[case]
    R = rmmh / 3.6e6
    sw = read_mask(os.path.join('data_freshlens', f'sw_{case}.txt'))
    hg = read_bil(os.path.join(res, f'Hg{frame:04d}.bil'), nx, ny)
    hgs = read_bil(os.path.join(res, f'Hgs{frame:04d}.bil'), nx, ny)
    ic, jc = nx // 2, ny // 2
    cells = []
    for j in range(ny):
        for i in range(nx):
            land = sw[j][i] == 0
            coast = False
            if land:
                for dj in (-1, 0, 1):
                    for di in (-1, 0, 1):
                        jj, ii = j + dj, i + di
                        if not (0 <= jj < ny and 0 <= ii < nx) or sw[jj][ii] != 0:
                            coast = True
            x, y = (i - ic) * dx, (j - jc) * dx
            rho2 = (x / A) ** 2 + (y / B) ** 2
            eta = BASE + hg[j][i] / SY
            zeta = BASE + hgs[j][i] / SY
            phi, zone2 = potential(eta, zeta)
            cells.append(dict(i=i, j=j, land=land, inner=land and not coast, rho2=rho2, eta=eta, zeta=zeta,
                              phi=phi, zone2=zone2))
    C = R / (2.0 * K * (1.0 / A ** 2 + 1.0 / B ** 2))
    pts = [(c['rho2'], c['phi']) for c in cells if c['inner']]
    n = len(pts)
    sx = sum(p[0] for p in pts)
    sy_ = sum(p[1] for p in pts)
    sxx = sum(p[0] * p[0] for p in pts)
    sxy = sum(p[0] * p[1] for p in pts)
    slope = (n * sxy - sx * sy_) / (n * sxx - sx * sx)      # Φ = c0 + slope ρ²
    c0 = (sy_ - slope * sx) / n
    c1 = -slope
    rms = math.sqrt(sum((p[1] - (c0 - c1 * p[0])) ** 2 for p in pts) / n)
    centre = next(c for c in cells if c['i'] == ic and c['j'] == jc)
    return dict(A=A, B=B, dx=dx, cells=cells, C=C, c0=c0, c1=c1, rms=rms, n=n, centre=centre)


def main():
    if len(sys.argv) < 2 or (sys.argv[1] != 'order' and (len(sys.argv) < 3 or sys.argv[1] not in CASES)):
        print(USAGE)
        sys.exit(2)
    ok = True

    def judge(name, val, tol, text):
        nonlocal ok
        good = abs(val) <= tol
        ok &= good
        print(f'{case} {name:8s}: {text}  {"PASS" if good else "FAIL"} (tol {tol:g})')

    if sys.argv[1] == 'order':
        # (6) 構成 1b と 1 の傾きの誤差の比(一次の収束なら Δx の比 = 2)
        case = 'order'
        e = {}
        for c in ('circle', 'circle2'):
            d = fit_slope(c, f'result_{c}')
            e[c] = d['c1'] / d['C'] - 1.0
            print(f'order    : {c:8s} dx = {d["dx"]:.1f} m  c1/C - 1 = {e[c]:+.4f}')
        ratio = e['circle2'] / e['circle'] if e['circle'] != 0 else float('inf')
        lo, hi = TOL['order']
        good = lo <= ratio <= hi
        print(f'order    : error ratio (dx 0.2 / dx 0.1) = {ratio:.2f} (first order = 2; accepted {lo}-{hi})  '
              f'{"PASS" if good else "FAIL"}')
        print(f'=== Check_freshlens order {"PASS" if good else "FAIL"} ===')
        sys.exit(0 if good else 1)

    case, res = sys.argv[1], sys.argv[2]
    d = fit_slope(case, res)
    B, dx, cells, C, c0, c1 = d['B'], d['dx'], d['cells'], d['C'], d['c0'], d['c1']
    # (1)(2) Φ = c0 − c1 ρ² の当てはめ
    text = f'c1 = {c1:.6e} m2, C = {C:.6e} m2 (ratio {c1 / C:.4f}; {d["n"]} cells)'
    if TOL['slope'][case] is not None:
        judge('slope', c1 / C - 1.0, TOL['slope'][case], text)
    else:
        print(f'{case} slope   : {text}  (info)')
    judge('resid', d['rms'] / C, TOL['resid'], f'RMS residual / C = {d["rms"] / C:.2e}')
    # (3) 実効の海岸(楕円座標)。陸の外縁のセル中心 ~ 最寄りの海のセル中心 + 1 セルの範囲
    rho_eff = math.sqrt(max(c0, 0.0) / c1)
    rho_land = math.sqrt(max(c['rho2'] for c in cells if c['land']))
    rho_sea = math.sqrt(min(c['rho2'] for c in cells if not c['land']))
    inside = rho_land - 1e-9 <= rho_eff <= rho_sea + dx / B
    ok &= inside
    print(f'{case} coast   : rho_eff = {rho_eff:.4f} (outermost land cell {rho_land:.4f}, nearest sea cell '
          f'{rho_sea:.4f}; range up to {rho_sea + dx / B:.4f})  {"PASS" if inside else "FAIL"}')
    # (4) 界面が底より上のセルの Ghyben–Herzberg 関係(構成 1 は判定、ほかは値だけ)
    dgh = [c['zeta'] - (H - (c['eta'] - H) / GAM) for c in cells if c['inner'] and not c['zone2']]
    if dgh:
        mx = max(abs(v) for v in dgh)
        text = f'max |zeta - (H - (eta-H)/gamma)| = {mx:.4f} m, mean {sum(dgh) / len(dgh):+.4f} m ({len(dgh)} cells)'
        if case == 'circle':
            judge('GH', mx, TOL['gh'], text)
        else:
            print(f'{case} GH      : {text}  (info)')
    # 中央の値(値だけ示す。厳密解の中央 = Φ(0) = C)
    phit = (1 + GAM) * GAM * (H - BASE) ** 2 / 2
    eta_c_ana = (H + math.sqrt(2.0 * GAM * C / (1.0 + GAM))) if C <= phit \
        else BASE + math.sqrt(2.0 * C + (1.0 + GAM) * (H - BASE) ** 2)
    ec, zc = d['centre']['eta'], d['centre']['zeta']
    print(f'{case} center  : eta - H = {ec - H:.5f} m (exact {eta_c_ana - H:.5f} m, '
          f'{(ec - H) / (eta_c_ana - H) - 1.0:+.2%}); zeta = {zc:.4f} m '
          f'(exact {max(H - (eta_c_ana - H) / GAM, BASE):.4f} m)  (info)')
    # (5) 構成 2: 淡水が底まで届く範囲
    if case == 'ellipse':
        rho2_toe = 1.0 - phit / C
        want = sum(1 for c in cells if c['land'] and c['rho2'] < rho2_toe)
        got = sum(1 for c in cells if c['land'] and c['zone2'])
        judge('zone2', got / want - 1.0, TOL['zone2'],
              f'cells with fresh water down to the base: {got} (exact ellipse rho^2 < {rho2_toe:.4f}: {want})')
    print(f'=== Check_freshlens {case} {"PASS" if ok else "FAIL"} ===')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
