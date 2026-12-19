#!/usr/bin/env python3
"""test/splash の図: 地表流の出ない斜面の乾式斜面侵食(f_splash。凹地形増幅なし)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/splash.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt の値と、地形のユーザールーチン slope_break(src/user_geoinfo.f90 の geoinfo_slope_break:
z = 0.4 (30 − x)、x ≥ 30 m で 0)から描く。結果図は ./Run.sh の結果 result/ の Sd0000・Sd9998(土層厚)・Z0000・
Z9998(印字は 1e-4 m 単位)と Log.txt を読む。侵食深の理論は、勾配 S を初期の地形から取る解析形
Δz = P (kr + kt S^h) T_geo/(1 − λ)。判定(Check_splash.py)は、地形更新ごとに S を取り直す 1 次元の再計算
(eval_splash と同じ最急降下)との差を全セルで見る。図はその再計算と列ごとの差を Check_splash.py から読み込んで描き、
排出量の予測にも使う。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
sys.path.insert(0, HERE)
import Check_splash as C  # noqa: E402  (判定と同じ 1 次元の再計算と、列ごとの差)

ST, XB = 0.4, 30.0              # slope_break の勾配 tanθ と遷緩点の x(user_geoinfo.f90)
PTXT = open(os.path.join(HERE, 'param.txt'), encoding='utf-8').read()


def nml(key):
    """param.txt から 1 つの値を読む(行頭の key = 値)。"""
    m = re.search(r'^\s*%s\s*=\s*([^!\s]+)' % re.escape(key), PTXT, re.M)
    if not m:
        raise KeyError(key)
    return float(m.group(1).strip("'\""))


NX, NY = int(nml('nx')), int(nml('ny'))
DX = nml('lx') / NX
TT, DTG, MORFAC = nml('tt'), nml('dt_geomorph'), nml('morfac')
KR, KT, HEXP = nml('spl_kr'), nml('spl_kt'), nml('spl_h')
PORO, SD0, KSV = nml('fluv_porosity'), nml('sd0'), nml('gw_ksv_mmh')
RAIN = float(re.search(r'prval\(1:2,1\)\s*=\s*0\s*,\s*([0-9.]+)', PTXT).group(1))   # mm/h
P = RAIN * 1e-3 / 3600.0        # m/s
TGEO = TT * MORFAC              # 地形の時間(更新 10 s ごと × morfac)
XC = (np.arange(NX) + 0.5) * DX
Z0 = np.where(XC < XB, ST * (XB - XC), 0.0)


def slope(z):
    """最急降下の勾配(8 近傍への下りの最大。行が同じなので斜めは x の差 / √2 で、東西の差より小さい)。"""
    s = np.zeros_like(z)
    s[:-1] = np.maximum(s[:-1], (z[:-1] - z[1:]) / DX)
    s[1:] = np.maximum(s[1:], (z[1:] - z[:-1]) / DX)
    return s


def rate(s):
    return P * (KR + KT * s ** HEXP) / (1.0 - PORO)     # 河床の低下の速さ (m/s)


def theory_const():
    """勾配を初期の地形から取る解析形の侵食深 (m)。"""
    return rate(slope(Z0)) * TGEO


def theory_updated():
    """地形更新ごとに勾配を取り直す再計算の侵食深 (m)(dt_geomorph × morfac の実効時間で tt/dt_geomorph 回)。
    判定(Check_splash.py)と同じ関数。"""
    return np.array(C.erosion_updated())


def read_log():
    rows = []
    with open(os.path.join(HERE, 'result', 'Log.txt'), encoding='utf-8') as f:
        f.readline()
        for line in f:
            w = line.split()
            hms = [float(v) for v in w[0].split(':')]
            rows.append([hms[0] * 3600 + hms[1] * 60 + hms[2], float(w[2]), float(w[3]), float(w[8])])
    return np.array(rows)


def rain_marks(ax, x0, x1, y0, n, dy, slant=0.25):
    for x in np.linspace(x0, x1, n):
        ax.plot([x, x - slant * dy], [y0 + dy, y0], color=F.WATER_LINE, lw=0.8, zorder=6)


CLASS = (T('斜面の内部', 'slope interior'), T('遷緩点の列', 'slope-break column'), T('平坦部', 'flat part'))


# ---------------------------------------------------------------- 配置図
def setup():
    s0 = slope(Z0)
    dz = theory_const()
    fig = F.plt.figure(figsize=(11.0, 6.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.3, 1.0], width_ratios=[1.35, 1.0], hspace=0.42, wspace=0.18)

    # (a) 断面(1 つの行。全行が同じ)
    a = fig.add_subplot(gs[0, :])
    zmin = F.section(a, XC, Z0, zmin=-SD0 - 0.6)
    xs, zs = F.steps(XC, Z0 - SD0)
    a.plot(xs, zs, color=F.GROUND_LINE, lw=0.9, ls=(0, (4, 2)), zorder=3)
    F.note(a, 47.5, -SD0 + 0.25, T('土層の下面(sd₀ = %g m)' % SD0, 'base of the soil layer (sd₀ = %g m)' % SD0),
           ha='right', va='bottom', color=F.TEXT)
    rain_marks(a, 1.0, 49.0, 12.7, 40, 0.9, slant=0.4)
    F.label(a, 40.0, 13.75, T('一様な雨 %g mm/h(t = 0 から)' % RAIN, 'uniform rain %g mm/h (from t = 0)' % RAIN),
            ha='center', va='bottom')
    for x in (8.0, 20.0, 40.0):
        zt = np.interp(x, XC, Z0)
        F.arrow(a, (x, zt + 0.1), (x, zt - 1.6), color=F.WATER_LINE, lw=1.2)
    F.label(a, 41.0, 4.6, T('浸透能 %g mm/h > 雨 %g mm/h\n→ 雨はすべてしみ込み、地表に水が残らない(h = 0)'
                            % (KSV, RAIN),
                            'infiltration capacity %g mm/h > rain %g mm/h\n→ all rain soaks in and no water '
                            'stays on the surface (h = 0)' % (KSV, RAIN)), ha='center', va='center')
    a.axvline(XB, color=F.TEXT2, lw=0.8, ls=':', zorder=2)
    F.note(a, XB + 0.3, 1.0, T('遷緩点 x = %g m' % XB, 'slope break x = %g m' % XB), va='bottom')
    F.label(a, 12.0, 8.2, T('tanθ = %.1f' % ST, 'tanθ = %.1f' % ST), ha='center')
    yb = 16.0
    for x0, x1 in ((0.0, XB - 1.0), (XB - 1.0, XB), (XB, NX * DX)):
        a.plot([x0 + 0.1, x1 - 0.1], [yb, yb], color=F.TEXT2, lw=1.0)
        a.plot([x0 + 0.1, x0 + 0.1], [yb - 0.3, yb + 0.3], color=F.TEXT2, lw=1.0)
        a.plot([x1 - 0.1, x1 - 0.1], [yb - 0.3, yb + 0.3], color=F.TEXT2, lw=1.0)
    F.label(a, 14.5, yb + 0.35, T('%s: S = %.1f(%d 列)' % (CLASS[0], s0[0], int(XB - 1)),
                                   '%s: S = %.1f (%d columns)' % (CLASS[0], s0[0], int(XB - 1))), ha='center',
            va='bottom')
    F.label(a, XB - 0.5, yb + 0.35, T('%s: S = %.1f' % (CLASS[1], s0[29]), '%s: S = %.1f' % (CLASS[1], s0[29])),
            ha='center', va='bottom')
    F.label(a, 40.0, yb + 0.35, T('%s: S = 0(%d 列)' % (CLASS[2], NX - int(XB)),
                                   '%s: S = 0 (%d columns)' % (CLASS[2], NX - int(XB))), ha='center', va='bottom')
    a.set_xlim(0, NX * DX)
    a.set_ylim(zmin, 18.2)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('標高 (m)', 'elevation (m)'))
    a.set_title(T('(a) 断面(全 %d 行が同じ)。dt = 1 s で %g 時間、地形更新 %g s ごと × morfac %g → T_geo = %s s'
                  % (NY, TT / 3600, DTG, MORFAC, format(int(TGEO), ',')),
                  '(a) Section (all %d rows are the same); %g h with dt = 1 s, morphology updated every %g s × '
                  'morfac %g → T_geo = %s s' % (NY, TT / 3600, DTG, MORFAC, format(int(TGEO), ','))))

    # (b) 平面
    b = fig.add_subplot(gs[1, 0])
    F.rect(b, 0, 0, XB, NY * DX, F.HIGH)
    F.rect(b, XB, 0, NX * DX - XB, NY * DX, F.GROUND)
    F.cellgrid(b, 0, NX * DX, 0, NY * DX, dx=DX, dy=DX, color='white', lw=0.4)
    b.plot([XB, XB], [0, NY * DX], color=F.TEXT2, lw=0.8, ls=':', zorder=4)
    F.label(b, XB / 2, NY * DX / 2, T('斜面(東へ下る)', 'slope (falling to the east)'), ha='center', va='center')
    F.label(b, XB + (NX * DX - XB) / 2, NY * DX / 2, T('平坦部', 'flat part'), ha='center', va='center')
    F.arrow(b, (XB / 2 - 6, 2.2), (XB / 2 + 6, 2.2), color=F.TEXT2, lw=1.0)
    F.dim(b, (0, -2.2), (NX * DX, -2.2), '%g m(%d セル)' % (NX * DX, NX) if not F.EN else '%g m (%d cells)'
          % (NX * DX, NX))
    F.dim(b, (-2.0, 0), (-2.0, NY * DX), '%g m' % (NY * DX), rotation=90)
    b.set_xlim(-4.0, NX * DX + 0.5)
    b.set_ylim(-4.2, NY * DX + 3.6)
    b.set_aspect('equal')
    b.axis('off')
    F.note(b, 0.0, NY * DX + 1.0, T('Δx = %g m。領域の外は勾配の近傍に数えない' % DX,
                                    'Δx = %g m; cells outside the domain are not counted as neighbours for the slope'
                                    % DX), va='bottom', color=F.TEXT)
    b.set_title(T('(b) 平面(%d × %d セル)' % (NX, NY), '(b) Plan (%d × %d cells)' % (NX, NY)))

    # (c) 遷緩点のまわりのセルと勾配
    c = fig.add_subplot(gs[1, 1])
    sel = (XC > 25.0) & (XC < 34.0)
    F.section(c, XC[sel], Z0[sel], zmin=-0.75)
    idx = np.where(sel)[0]
    for i in idx[:-1]:
        if Z0[i] > Z0[i + 1]:
            F.arrow(c, (XC[i], Z0[i] + 0.12), (XC[i + 1], Z0[i + 1] + 0.12), color=F.FLOW, lw=1.1)
    for i in idx:
        F.note(c, XC[i], -0.2, '%.1f' % s0[i], ha='center', va='top', color=F.TEXT, fontsize=7.5)
        F.note(c, XC[i], -0.47, '%.3f' % (dz[i] * 1e3), ha='center', va='top', color=F.TEXT, fontsize=7.5)
    F.note(c, 24.9, -0.2, 'S', ha='right', va='top', color=F.TEXT, fontsize=7.5)
    F.note(c, 24.9, -0.47, T('Δz (mm)', 'Δz (mm)'), ha='right', va='top', color=F.TEXT, fontsize=7.5)
    F.label(c, 28.4, 1.75, r'$E = P\,(k_r + k_t\,S)$' + '\n' + r'$\Delta z = E\,T_{geo}\,/\,(1 - \lambda)$',
            ha='left', va='center', fontsize=8.5)
    F.note(c, 28.4, 1.22, r'$k_r$ = %g, $k_t$ = %g, λ = %g' % (KR, KT, PORO), ha='left', va='center', color=F.TEXT)
    c.set_xlim(23.4, 34.0)
    c.set_ylim(-0.8, 2.2)
    c.set_yticks([0, 0.5, 1.0, 1.5, 2.0])
    c.set_xlabel('x (m)')
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    c.set_title(T('(c) 遷緩点のまわり。矢印は最急降下の向き', '(c) Around the slope break; arrows = steepest descent'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果図
def result():
    sd0 = np.loadtxt(os.path.join(HERE, 'result', 'Sd0000.txt'))
    sd1 = np.loadtxt(os.path.join(HERE, 'result', 'Sd9998.txt'))
    dz = sd0 - sd1                              # 侵食深(印字 1e-4 m の差)
    dzm = dz.mean(axis=0)
    spread = np.abs(dz - dzm).max()
    th = theory_const()
    tu = theory_updated()
    log = read_log()
    fields = {k: C.read_field(k + '.txt') for k in ('Sd0000', 'Sd9998', 'Z0000', 'Z9998')}
    err = C.column_errors(fields, list(tu), NX, NY)
    ecol = np.maximum(err['Sd'], err['Z'])          # 列ごとの判定の差(Sd と Z の大きい方)
    imax = int(np.argmax(ecol))

    fig = F.plt.figure(figsize=(11.0, 6.9))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1.0], width_ratios=[1.25, 1.0], hspace=0.45, wspace=0.28)

    # (a) 侵食深の縦断
    a = fig.add_subplot(gs[0, :])
    xs, yu = F.steps(XC, tu * 1e3)
    a.fill_between(xs, yu - 0.05, yu + 0.05, color=F.BAND, lw=0, zorder=0,
                   label=T('判定の範囲: 再計算 ± 0.05 mm(印字は 0.1 mm 単位)',
                           'judged range: recomputation ± 0.05 mm (printed in 0.1 mm)'))
    xs, ys = F.steps(XC, th * 1e3)
    a.plot(xs, ys, color=F.THEORY, lw=1.2, ls=(0, (4, 2)),
           label=T(r'理論 $P\,(k_r + k_t S)\,T_{geo}$(S は初期の地形から)',
                   r'theory $P\,(k_r + k_t S)\,T_{geo}$ (S from the initial ground)'))
    a.plot(XC, dzm * 1e3, 'o', ms=4, color=F.SERIES[0], mec='white', mew=0.6, zorder=5,
           label=T('計算(Sd0000 − Sd9998 の行平均)', 'computed (row mean of Sd0000 − Sd9998)'))
    for i, (xt, yt, ha) in ((14, (14.5, 1.72, 'center')), (29, (28.7, 0.80, 'right')), (40, (40.0, 0.82, 'center'))):
        F.label(a, xt, yt, T('%s: 計算 %.1f mm、理論 %.3f mm' % (CLASS[[14, 29, 40].index(i)], dzm[i] * 1e3, th[i] * 1e3),
                             '%s: computed %.1f mm, theory %.3f mm' % (CLASS[[14, 29, 40].index(i)], dzm[i] * 1e3,
                                                                      th[i] * 1e3)), ha=ha, va='bottom')
    a.axvline(XB, color=F.TEXT2, lw=0.8, ls=':')
    cmax = CLASS[0 if imax < 29 else (1 if imax == 29 else 2)]
    F.note(a, 1.0, 1.39, T('判定(Check_splash.py): 全 %d セルの Sd・Z の差の最大\n%.3f mm(%s)≤ 0.05 mm + 1e-9 m\n'
                            '再計算は地形更新ごとに勾配を取り直す 1 次元の計算' % (NX * NY, ecol[imax] * 1e3, cmax),
                            'check (Check_splash.py): largest difference of Sd and Z over all %d cells\n'
                            '%.3f mm (%s) ≤ 0.05 mm + 1e-9 m\nrecomputation: 1-D, slope re-evaluated at each update'
                            % (NX * NY, ecol[imax] * 1e3, cmax)),
           ha='left', va='top', color=F.TEXT, fontsize=7.5)
    F.note(a, 1.0, 0.15, T('排出量(固体)の予測\n  勾配が初期のまま: %.6f m³\n  地形更新ごとに勾配を取り直す: %.6f m³'
                            % (th.sum() * NY * DX * DX * (1 - PORO), tu.sum() * NY * DX * DX * (1 - PORO)),
                            'exported solids, predicted\n  with the initial slope: %.6f m³\n  with the slope '
                            're-evaluated at each update: %.6f m³' % (th.sum() * NY * DX * DX * (1 - PORO),
                                                     tu.sum() * NY * DX * DX * (1 - PORO))),
           ha='left', va='bottom', color=F.TEXT, fontsize=7.5)
    a.set_xlim(0, NX * DX)
    a.set_ylim(0, 2.25)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('侵食深 Δz (mm)', 'erosion depth Δz (mm)'))
    a.legend(loc='upper right', ncol=1)
    F.grid(a)
    a.set_title(T('(a) 1 時間後(T_geo = %s s)の侵食深の縦断' % format(int(TGEO), ','),
                  '(a) Erosion depth along x after 1 h (T_geo = %s s)' % format(int(TGEO), ',')))

    # (b) 分布
    b = fig.add_subplot(gs[1, 0])
    im = b.imshow(dz * 1e3, origin='lower', extent=[0, NX * DX, 0, NY * DX], cmap='Blues', vmin=0, vmax=1.6,
                  interpolation='nearest')
    cb = fig.colorbar(im, ax=b, orientation='horizontal', fraction=0.07, pad=0.3, shrink=0.8)
    cb.set_label(T('侵食深 (mm)', 'erosion depth (mm)'))
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    F.note(b, 1.0, NY * DX + 0.8, T('行のあいだの差の最大 %.1f mm' % (spread * 1e3),
                                    'largest difference between rows %.1f mm' % (spread * 1e3)),
           va='bottom', color=F.TEXT)
    b.set_title(T('(b) 侵食深の分布(出力の印字の差)', '(b) Erosion depth (difference of the printed outputs)'), pad=16)

    # (c) 水の台帳(Run.sh が reference と照合する Log.txt)
    c = fig.add_subplot(gs[1, 1])
    tl = np.linspace(0, TT, 50)
    c.plot(tl / 60, P * tl * 1e3, color=F.THEORY, lw=1.1, ls=(0, (4, 2)), label=T('雨の累計 P t', 'cumulative rain P t'))
    c.plot(log[:, 0] / 60, log[:, 2] * 1e3, 'o', ms=4.5, color=F.SERIES[0], mec='white', mew=0.6,
           label=T('S_grnd(地下の貯留)', 'S_grnd (storage in the ground)'))
    c.plot(log[:, 0] / 60, log[:, 1] * 1e3, 's', ms=7, color=F.SERIES[1], mfc='none', mew=1.0,
           label=T('S_surf(地表の貯留)', 'S_surf (storage on the surface)'))
    c.plot(log[:, 0] / 60, log[:, 3] * 1e3, '^', ms=3.5, color=F.SERIES[2], mew=0,
           label=T('h_max(最大水深)', 'h_max (largest depth)'))
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    c.set_ylabel('mm')
    c.set_xlim(-2, TT / 60 + 2)
    c.set_ylim(-1.5, 36)
    c.legend(loc='upper left')
    F.grid(c)
    c.set_title(T('(c) Log.txt の水の台帳(reference と照合)', '(c) Water ledger in Log.txt (compared with reference)'))
    F.save(fig, 'splash.webp')
    print('row-mean dz (mm): interior %.4f, break %.4f, flat %.4f; theory %.4f / %.4f / %.4f; row spread %.1e m'
          % (dzm[14] * 1e3, dzm[29] * 1e3, dzm[40] * 1e3, th[14] * 1e3, th[29] * 1e3, th[40] * 1e3, spread))
    print('exported solids predicted: initial slope %.6f m3, slope updated %.6f m3; sum of printed dz %.6f m3'
          % (th.sum() * NY * (1 - PORO), tu.sum() * NY * (1 - PORO), dz.sum() * DX * DX * (1 - PORO)))
    print('updated-slope dz (mm) at x = 28.5, 29.5: %.4f, %.4f' % (tu[28] * 1e3, tu[29] * 1e3))
    print('check: largest |dz - dz_1D| over all cells (Sd, Z) %.6e m at x = %.1f m' % (ecol[imax], XC[imax]))


def main():
    setup()
    if os.path.exists(os.path.join(HERE, 'result', 'Sd9998.txt')):
        result()
    else:
        print('result/Sd9998.txt not found; run ./Run.sh first (only the setup figure was drawn)')


if __name__ == '__main__':
    main()
