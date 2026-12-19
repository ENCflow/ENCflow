#!/usr/bin/env python3
"""test/splash の侵食深の検定(./Run.sh・./Run_MPI.sh が回帰テストのあとに呼ぶ。単独でも回せる)。

全セル(12 行 × 50 列)の侵食深 Sd0000 − Sd9998 と地盤高の低下 Z0000 − Z9998 を、地形更新ごとに勾配を取り直す
1 次元の再計算 Δz_1D(erosion_updated。eval_splash と同じ最急降下の勾配)と比べ、

    max |Δz − Δz_1D| <= 0.05 mm + 1e-9 m

なら合格。全行が同じ断面なので、南北の隣は下りがなく、斜めの下りは東西の隣への下りの 1/√2 倍で効かない。
勾配は東西の隣だけで決まり、1 次元の再計算は境界の行も含めて全セルに当てはまる。

0.05 mm は Sd・Z の印字(1e-4 m 単位)の丸めの幅(量子の半分)。初期の Sd(sd0 = 5 m)と Z(0.2 m の倍数)は
印字で丸まらないので(Sd0000・Z0000 がそれぞれ sd0 と初期の地形に合うことも確かめる)、差の誤差は 1 時間後の
出力の丸め 1 回分になる。1e-9 m は、文字列から読んだ値の引き算と再計算の丸めの余裕(平坦部の 0.45 mm は
丸めのちょうど境目に当たり、差は 0.05 mm になる)。合格は、計算の侵食深が再計算と 1 量子(0.1 mm)以内で
合うことを意味する。

排出量(終了時に標準エラーへ出る splash exported sediment volume)は判定せず、予測値を表示するだけ。
Fig.py はこの再計算を読み込んで図に使う。標準ライブラリだけで動く(夜間の CI に numpy はない)。
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ST, XB = 0.4, 30.0          # slope_break の勾配 tanθ と遷緩点の x(src/user_geoinfo.f90 の geoinfo_slope_break)
Q = 1.0e-4                  # Sd・Z の印字の量子 (m)
TOL = 0.5 * Q + 1.0e-9      # 許容 (m)


def params(path=os.path.join(HERE, 'param.txt')):
    """param.txt から再計算に使う値を読む(行頭の key = 値)。"""
    txt = open(path, encoding='utf-8').read()

    def val(key):
        m = re.search(r'^\s*%s\s*=\s*([^!\s]+)' % re.escape(key), txt, re.M)
        if not m:
            raise KeyError(key)
        return float(m.group(1).strip("'\""))

    rain = float(re.search(r'prval\(1:2,1\)\s*=\s*0\s*,\s*([0-9.]+)', txt).group(1))     # mm/h(一定)
    return dict(nx=int(val('nx')), ny=int(val('ny')), dx=val('lx') / val('nx'), dy=val('ly') / val('ny'),
                tt=val('tt'), dtg=val('dt_geomorph'), morfac=val('morfac'), kr=val('spl_kr'), kt=val('spl_kt'),
                hexp=val('spl_h'), poro=val('fluv_porosity'), sd0=val('sd0'), pr=rain * 1e-3 / 3600.0)


def initial_z(p):
    """初期の地形(列の中心 x = (i − 0.5) Δx で z = 0.4 (30 − x)、x ≥ 30 m で 0)。"""
    return [ST * (XB - (i + 0.5) * p['dx']) if (i + 0.5) * p['dx'] < XB else 0.0 for i in range(p['nx'])]


def slope(z, dx):
    """最急降下の勾配: 東西の隣への下りの最大(上り・領域外は数えない)。"""
    n = len(z)
    s = [0.0] * n
    for i in range(n):
        if i > 0:
            s[i] = max(s[i], (z[i] - z[i - 1]) / dx)
        if i < n - 1:
            s[i] = max(s[i], (z[i] - z[i + 1]) / dx)
    return s


def erosion_updated(p=None):
    """地形更新ごとに勾配を取り直す 1 次元の再計算の侵食深 (m。西から東へ列ごと)。

    更新は tt / dt_geomorph 回で、1 回に P (kr + kt S^h) dt_geomorph morfac / (1 − λ) 下げる。"""
    p = p or params()
    z0 = initial_z(p)
    z = list(z0)
    dts = p['dtg'] * p['morfac']
    for _ in range(int(round(p['tt'] / p['dtg']))):
        s = slope(z, p['dx'])
        z = [zi - p['pr'] * (p['kr'] + p['kt'] * si ** p['hexp']) * dts / (1.0 - p['poro']) for zi, si in zip(z, s)]
    return [a - b for a, b in zip(z0, z)]


def read_field(name):
    rows = []
    with open(os.path.join(HERE, 'result', name), encoding='utf-8') as f:
        for line in f:
            if line.strip():
                rows.append([float(v) for v in line.split()])
    return rows


def main():
    p = params()
    nx, ny = p['nx'], p['ny']
    dz1 = erosion_updated(p)
    z0 = initial_z(p)
    fields = {k: read_field(k + '.txt') for k in ('Sd0000', 'Sd9998', 'Z0000', 'Z9998')}
    for k, f in fields.items():
        if len(f) != ny or any(len(r) != nx for r in f):
            print('%s.txt is not %d rows × %d columns: FAIL' % (k, ny, nx))
            return 1
    # 初期の出力が丸まらないこと(差の誤差を 1 回の丸めに限る前提)
    e0 = max(max(abs(v - p['sd0']) for v in r) for r in fields['Sd0000'])
    e0 = max(e0, max(max(abs(v - z0[i]) for i, v in enumerate(r)) for r in fields['Z0000']))
    if e0 > 1.0e-9:
        print('Sd0000, Z0000 differ from sd0 and the initial topography by %.3e m (more than 1e-9 m): FAIL' % e0)
        return 1
    err = column_errors(fields, dz1, nx, ny)
    # 列の分類ごとの表示(x = 28.5 m は東の隣が遷緩点の列で、勾配が計算の間にわずかに減る)
    groups = (('slope interior (x = 0.5-27.5 m)', range(0, 28)), ('x = 28.5 m', [28]),
              ('slope-break column (x = 29.5 m)', [29]), ('flat part (x = 30.5-49.5 m)', range(30, nx)))
    sd0, sd1 = fields['Sd0000'], fields['Sd9998']
    for label, cols in groups:
        cols = list(cols)
        pv = [sd0[j][i] - sd1[j][i] for i in cols for j in range(ny)]
        print('%s: printed Δz %.4f-%.4f mm, recomputed %.4f-%.4f mm, max difference Sd %.4f mm, Z %.4f mm'
              % (label, min(pv) * 1e3, max(pv) * 1e3, min(dz1[i] for i in cols) * 1e3, max(dz1[i] for i in cols) * 1e3,
                 max(err['Sd'][i] for i in cols) * 1e3, max(err['Z'][i] for i in cols) * 1e3))
    vol = (1.0 - p['poro']) * sum(dz1) * p['dx'] * p['dy'] * ny
    print('predicted exported volume (not checked; compare with the value printed to standard error at the end): %.6f m3' % vol)
    emax = max(max(err['Sd']), max(err['Z']))
    ok = emax <= TOL
    print('max |Δz − Δz_1D| = %.6e m (all %d cells, Sd and Z; tolerance 0.05 mm + 1e-9 m): %s'
          % (emax, nx * ny, 'PASS' if ok else 'FAIL'))
    return 0 if ok else 1


def column_errors(fields, dz1, nx, ny):
    """列ごとの |Δz − Δz_1D| の最大(12 行の最大。Sd と Z のそれぞれ)。Fig.py も使う。"""
    err = {}
    for name, a, b in (('Sd', 'Sd0000', 'Sd9998'), ('Z', 'Z0000', 'Z9998')):
        err[name] = [max(abs(fields[a][j][i] - fields[b][j][i] - dz1[i]) for j in range(ny)) for i in range(nx)]
    return err


if __name__ == '__main__':
    sys.exit(main())
