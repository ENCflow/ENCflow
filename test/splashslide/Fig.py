#!/usr/bin/env python3
"""test/splashslide の図: 同じ崖・雨・乾式斜面侵食の係数で、固結の崖(構成 c)と未固結の崖(構成 l)を比べる。

  python3 Fig.py        → figs/setup.webp(配置)・figs/splashslide.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は make_terrain.py と同じ式(台地 9 m、崖の勾配 1.5、崖の縁に 2 つの正弦の擾乱)と param_c.txt・param_l.txt の
値から描く。結果図は ./Run.sh の結果 result_c/・result_l/ の Z0000・Z9998(Check_contrast.py が読むのと同じ印字)と、
save_c_serial/・save_l_serial/ の state.dat(Run.sh が save_* を複製したもの。./Run_MPI.sh は save_* だけを
上書きする)の流動層の土砂 hs を読む。起伏の指標は Check_contrast.py と同じ式(初めの崖面帯の列で取る)で計算し、
判定に入らない見方として、各時刻の崖面帯の列で取った指標と、崖の縁の位置(行ごとに、ある標高を横切る x)の
ばらつきも描く。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, os.path.join(HERE, '..', 'suspend'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_suspend as C  # noqa: E402   state.dat の読み方(h, z, rsh, hg, sd, hs)

NX, NY, DX = 40, 24, 2.0          # make_terrain.py と同じ
ZTOP, TAN_CLIFF = 9.0, 1.5
PC = open(os.path.join(HERE, 'param_c.txt'), encoding='utf-8').read()
PL = open(os.path.join(HERE, 'param_l.txt'), encoding='utf-8').read()


def nml(key, text=PC):
    m = re.search(r'^\s*%s\s*=\s*([^!\s]+)' % re.escape(key), text, re.M)
    if not m:
        raise KeyError(key)
    return float(m.group(1).strip("'\""))


SD0, PORO, TT = nml('sd0'), nml('fluv_porosity'), nml('tt')
RAIN = float(re.search(r'prval\(1:2,1\)\s*=\s*0\s*,\s*([0-9.]+)', PC).group(1))
KSV, PHI = nml('gw_ksv_mmh'), nml('slide_phi', PL)
XC = (np.arange(NX) + 0.5) * DX
YM = (NY - np.arange(NY) - 0.5) * DX          # ファイルの行 j の y(行は北から南。docs/users_guide/geoinfo.md)
PLATEAU_COLS = 6                               # Check_contrast.py (3) の台地内部 = 列 1〜6(x ≤ 12 m)
LEVELS = (2.0, 4.5, 7.0)                       # 崖の縁の位置を測る標高(判定に入らない見方)


def edge_init(j):
    """make_terrain.py の崖の縁 xe(行 j の y = (j + 0.5)·2 で評価する式)。"""
    y = (j + 0.5) * 2.0
    return 20.0 + 0.8 * np.sin(2 * np.pi * y * 2.0 / 24.0) + 0.5 * np.sin(2 * np.pi * y * 2.0 / 11.4)


def z_init():
    z = np.zeros((NY, NX))
    for j in range(NY):
        xe = edge_init(j)
        z[j] = np.where(XC < xe, ZTOP, np.maximum(ZTOP - TAN_CLIFF * (XC - xe), 0.0))
    return z


def zone(z):
    """Check_contrast.py の崖面帯: 列平均の標高が 0.5〜8.5 m の列(判定は初めの地形で決めた列)。"""
    return [c for c in range(NX) if 0.5 < z[:, c].mean() < 8.5]


def relief(z, cols=None):
    """Check_contrast.py の起伏の指標: 列 cols(既定はその地形の崖面帯)の y 方向の標準偏差の平均。"""
    cols = zone(z) if cols is None else cols
    return float(np.mean([z[:, c].std() for c in cols]))


def edge_x(z, lev):
    """行ごとに、標高 lev を上から下へ横切る x(セル中心の線形補間)。"""
    xs = np.full(NY, np.nan)
    for j in range(NY):
        row = z[j]
        k = np.where((row[:-1] >= lev) & (row[1:] < lev))[0]
        if len(k):
            k = k[0]
            xs[j] = XC[k] + (row[k] - lev) / (row[k] - row[k + 1]) * DX
    return xs


def load(tag):
    z0 = np.loadtxt(os.path.join(HERE, 'result_%s' % tag, 'Z0000.txt'))
    z1 = np.loadtxt(os.path.join(HERE, 'result_%s' % tag, 'Z9998.txt'))
    st = [np.array(a).reshape(NY, NX) for a in C.read_state(os.path.join(HERE, 'save_%s_serial' % tag), NX * NY)]
    return z0, z1, st


def rain_marks(ax, x0, x1, y0, n, dy, slant=0.3):
    for x in np.linspace(x0, x1, n):
        ax.plot([x, x - slant * dy], [y0 + dy, y0], color=F.WATER_LINE, lw=0.8, zorder=6)


# ---------------------------------------------------------------- 配置図
def setup():
    from matplotlib.colors import LinearSegmentedColormap
    z = z_init()
    fig = F.plt.figure(figsize=(11.0, 6.6))
    gs = fig.add_gridspec(2, 2, width_ratios=[2.2, 1.0], height_ratios=[1.0, 1.0], hspace=0.42, wspace=0.18)

    # (a) 平面
    a = fig.add_subplot(gs[0, 0])
    cmap = LinearSegmentedColormap.from_list('ground', ['#f4f2ed', F.GROUND, '#a8a08f'])
    a.imshow(z, origin='upper', extent=[0, NX * DX, 0, NY * DX], cmap=cmap, vmin=0, vmax=ZTOP,
             interpolation='nearest')
    zc = zone(z)
    F.rect(a, zc[0] * DX, 0, len(zc) * DX, NY * DX, F.WINDOW, alpha=0.6, zorder=2)
    a.contour(XC, YM, z, levels=[4.5], colors=[F.TEXT], linewidths=0.9, zorder=3)
    a.plot([PLATEAU_COLS * DX] * 2, [0, NY * DX], color=F.TEXT2, lw=0.9, ls=(0, (3, 2)), zorder=3)
    F.label(a, 0.8, NY * DX - 1.0, T('台地の内部\n(判定 3)', 'plateau\ninterior\n(check 3)'), ha='left', va='top')
    F.label(a, zc[0] * DX + 0.3, NY * DX + 1.0, T('初めの崖面帯(列 %d〜%d)' % (zc[0] + 1, zc[-1] + 1),
                                                 'initial cliff zone (columns %d–%d)' % (zc[0] + 1, zc[-1] + 1)),
            ha='left', va='bottom')
    F.label(a, 14.0, 5.0, T('台地 %g m' % ZTOP, 'plateau %g m' % ZTOP), ha='center')
    F.label(a, 56.0, NY * DX / 2, T('平地 0 m', 'flat 0 m'), ha='center')
    F.note(a, 30.0, 3.0, T('黒い線: 標高 4.5 m', 'black line: elevation 4.5 m'), color=F.TEXT, ha='left')
    a.set_xlim(0, NX * DX)
    a.set_ylim(0, NY * DX + 5.5)
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_yticks([0, 12, 24, 36, 48])
    a.set_title(T('(a) 初めの地形(%d × %d セル、Δx = %g m)' % (NX, NY, DX),
                  '(a) Initial ground (%d × %d cells, Δx = %g m)' % (NX, NY, DX)))

    # (b) 断面(擾乱のない崖の縁 x = 20 m の断面)
    b = fig.add_subplot(gs[1, 0])
    xs = np.linspace(0, NX * DX, 801)
    zs = np.where(xs < 20.0, ZTOP, np.maximum(ZTOP - TAN_CLIFF * (xs - 20.0), 0.0))
    b.fill_between(xs, -2.6, zs, color=F.GROUND, lw=0, zorder=1)
    b.fill_between(xs, -2.6, zs - SD0, color=F.HIGH, lw=0, zorder=1.5)
    b.plot(xs, zs, color=F.GROUND_LINE, lw=1.0, zorder=3)
    b.plot(xs, zs - SD0, color=F.GROUND_LINE, lw=0.8, ls=(0, (4, 2)), zorder=3)
    F.dim(b, (12.0, ZTOP - SD0), (12.0, ZTOP), T('土層 sd₀ = %g m' % SD0, 'soil sd₀ = %g m' % SD0), offset=(0, 1.3))
    F.label(b, 8.0, 3.0, T('岩盤(削れない)', 'bedrock (not eroded)'), ha='center', va='center')
    xt = 20.0 + 0.5 * ZTOP / TAN_CLIFF
    F.label(b, xt + 0.8, ZTOP / 2 + 0.5, T('崖 tanθ = %.1f(%.0f°)' % (TAN_CLIFF, np.degrees(np.arctan(TAN_CLIFF))),
                                         'cliff tanθ = %.1f (%.0f°)' % (TAN_CLIFF, np.degrees(np.arctan(TAN_CLIFF)))),
            ha='left', va='bottom')
    tphi = np.tan(np.radians(PHI))
    b.plot([20.0, 20.0 + ZTOP / tphi], [ZTOP, 0.0], color=F.SERIES[1], lw=1.1, ls=(0, (4, 2)), zorder=4)
    F.label(b, 20.0 + ZTOP / tphi + 0.8, 0.8, T('勾配 tan φ_s(φ_s = %g°)。構成 l では\nこれより急な土層が崩れる' % PHI,
                                                'slope tan φ_s (φ_s = %g°); in configuration l,\nsoil steeper than '
                                                'this fails' % PHI), ha='left', va='bottom')
    rain_marks(b, 2.0, 78.0, 11.0, 40, 0.9)
    F.label(b, 58.0, 12.1, T('雨 %g mm/h、浸透能 %g mm/h' % (RAIN, KSV), 'rain %g mm/h, infiltration capacity %g mm/h'
                             % (RAIN, KSV)), ha='center', va='bottom')
    b.set_xlim(0, NX * DX)
    b.set_ylim(-2.6, 14.4)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 擾乱のない崖の縁(x = 20 m)での断面。破線は岩盤の面', '(b) Section with the unperturbed cliff edge '
                  '(x = 20 m); dashed = bedrock surface'))

    # (c) 崖の縁の擾乱
    c = fig.add_subplot(gs[:, 1])
    jj = np.arange(NY)
    yf = np.linspace(0, NY, 400)
    c.plot(edge_init(yf - 0.5), (NY - yf) * DX, color=F.THEORY, lw=1.0)
    c.plot(edge_init(jj), YM, 'o', ms=4, color=F.SERIES[0], mec='white', mew=0.5)
    c.axvline(20.0, color=F.TEXT2, lw=0.8, ls=':')
    xe = edge_init(jj)
    F.dim(c, (xe.min(), -2.5), (xe.max(), -2.5), T('%.1f m(行の値の幅)' % (xe.max() - xe.min()),
                                                  '%.1f m (row range)' % (xe.max() - xe.min())))
    F.note(c, 18.3, 49.5, T('20 + 0.8 sin(波長 12 m) + 0.5 sin(波長 5.7 m)\n点は各行の値',
                            '20 + 0.8 sin (wavelength 12 m)\n + 0.5 sin (wavelength 5.7 m)\ndots: value of each row'),
           ha='left', va='bottom',
           color=F.TEXT, fontsize=7.5)
    c.set_xlim(18.2, 23.0)
    c.set_ylim(-5.0, NY * DX + 7.5)
    c.set_yticks([0, 12, 24, 36, 48])
    c.set_xlabel(T('崖の縁の x (m)', 'x of the cliff edge (m)'))
    c.set_ylabel('y (m)')
    c.set_title(T('(c) 崖の縁の擾乱', '(c) Perturbation of the cliff edge'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果図
def result():
    zc0, zc1, stc = load('c')
    zl0, zl1, stl = load('l')
    gc = relief(zc1, zone(zc0)) / relief(zc0)      # 判定 (1)(2): 初めの崖面帯の列で取った比
    gl = relief(zl1, zone(zl0)) / relief(zl0)
    mc = relief(zc1) / relief(zc0)                 # 各時刻の崖面帯の列で取った比(判定に入らない見方)
    ml = relief(zl1) / relief(zl0)
    ec = {lev: np.nanstd(edge_x(zc1, lev)) / np.nanstd(edge_x(zc0, lev)) for lev in LEVELS}
    el = {lev: np.nanstd(edge_x(zl1, lev)) / np.nanstd(edge_x(zl0, lev)) for lev in LEVELS}
    hs_l = stl[5]
    solids_mix = hs_l.sum() * DX * DX
    dep_l = (zl1 - zl0)[(zl1 - zl0) > 0].sum() * DX * DX

    fig = F.plt.figure(figsize=(11.0, 8.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.3, 1.0], width_ratios=[1.0, 1.0, 1.15], hspace=0.42, wspace=0.32)
    ext = [0, NX * DX, 0, NY * DX]
    xwin = (12.0, 36.0)

    # (a)(b) 地形変化の分布(x = 12〜36 m を拡大)
    for k, (z0, z1, ttl) in enumerate(((zc0, zc1, T('(a) 構成 c(固結)の z − z₀', '(a) z − z₀, configuration c')),
                                       (zl0, zl1, T('(b) 構成 l(未固結)の z − z₀', '(b) z − z₀, configuration l')))):
        ax = fig.add_subplot(gs[0, k])
        im = ax.imshow(z1 - z0, origin='upper', extent=ext, cmap='RdBu_r', vmin=-1.4, vmax=1.4,
                       interpolation='nearest')
        ax.contour(XC, YM, z0, levels=[4.5], colors=[F.TEXT2], linewidths=0.8, linestyles='dotted')
        lab = T('z − z₀ (m)(青: 侵食、赤: 堆積)\n点線: 初めの標高 4.5 m', 'z − z₀ (m) (blue: erosion, red: deposition)\n'
                'dotted: initial elevation 4.5 m')
        if k == 1:
            ax.contour(XC, YM, hs_l, levels=[0.5], colors=[F.TEXT], linewidths=1.1)
            lab += T('\n実線: 流動層の土砂 h_s = 0.5 m', '\nsolid: sediment in the flow h_s = 0.5 m')
        cb = fig.colorbar(im, ax=ax, orientation='horizontal', fraction=0.05, pad=0.17, shrink=0.95)
        cb.set_label(lab, fontsize=7.5)
        ax.set_xlim(*xwin)
        ax.set_xticks([12, 20, 28, 36])
        ax.set_xlabel('x (m)')
        ax.set_ylabel('y (m)')
        ax.set_yticks([0, 12, 24, 36, 48])
        ax.set_title(ttl)

    # (c) 崖の縁の位置(標高 4.5 m)
    f = fig.add_subplot(gs[0, 2])
    f.plot(edge_x(zc0, 4.5), YM, color=F.TEXT2, lw=1.0, ls=(0, (4, 2)), label=T('初め', 'initial'))
    f.plot(edge_x(zc1, 4.5), YM, 'o-', ms=3, lw=1.0, color=F.SERIES[0], label=T('構成 c', 'configuration c'))
    f.plot(edge_x(zl1, 4.5), YM, 's-', ms=3, lw=1.0, color=F.SERIES[1], label=T('構成 l', 'configuration l'))
    f.set_xlabel(T('標高 4.5 m を横切る x (m)', 'x crossing elevation 4.5 m (m)'))
    f.set_ylabel('y (m)')
    f.set_yticks([0, 12, 24, 36, 48])
    f.set_ylim(0, NY * DX)
    f.set_xlim(19.5, 27.5)
    f.legend(loc='upper right', fontsize=7.5)
    F.grid(f)
    f.set_title(T('(c) 崖の縁の位置', '(c) Position of the cliff edge'))

    # (d)(e) 列ごとの y 方向の標準偏差
    cols = np.arange(8, 17)
    for k, (z0, z1, ttl, col) in enumerate(((zc0, zc1, T('(d) 構成 c: 列ごとの y 方向の標準偏差',
                                                          '(d) Configuration c: std over y per column'), F.SERIES[0]),
                                            (zl0, zl1, T('(e) 構成 l: 列ごとの y 方向の標準偏差',
                                                          '(e) Configuration l: std over y per column'), F.SERIES[1]))):
        ax = fig.add_subplot(gs[1, k])
        s0 = np.array([z0[:, i].std() for i in cols])
        s1 = np.array([z1[:, i].std() for i in cols])
        ax.bar(XC[cols] - 0.42, s0, width=0.8, color=F.GRID, edgecolor=F.TEXT2, lw=0.5, label=T('初め', 'initial'))
        ax.bar(XC[cols] + 0.42, s1, width=0.8, color=col, label=T('最後', 'final'))
        for zz, yy, nm in ((z0, 1.62, T('初めの崖面帯', 'initial zone')), (z1, 1.84, T('最後の崖面帯', 'final zone'))):
            zn = zone(zz)
            ax.plot([XC[zn[0]] - 1.0, XC[zn[-1]] + 1.0], [yy, yy], color=F.TEXT2, lw=1.0)
            for xx in (XC[zn[0]] - 1.0, XC[zn[-1]] + 1.0):
                ax.plot([xx, xx], [yy - 0.05, yy + 0.05], color=F.TEXT2, lw=1.0)
            F.note(ax, XC[zn[-1]] + 1.4, yy, nm, va='center', ha='left', color=F.TEXT, fontsize=7.5)
        ax.set_xlim(XC[cols[0]] - 1.5, XC[cols[-1]] + 1.5)
        ax.set_ylim(0, 2.0)
        ax.set_xlabel(T('列の中心 x (m)', 'column centre x (m)'))
        ax.set_ylabel(T('標準偏差 (m)', 'standard deviation (m)'))
        ax.legend(loc='center right')
        F.grid(ax, axis='y')
        ax.set_title(ttl)

    # (f) 判定の値と、判定に入らない見方
    c = fig.add_subplot(gs[1, 2])
    items = [(gc, (1.15, 1.6), True, T('c: 起伏の指標(判定 1)', 'c: relief index (check 1)')),
             (gl, (0.55, 1.05), True, T('l: 起伏の指標(判定 2)', 'l: relief index (check 2)')),
             (ml, None, False, T('l: 指標の列を各時刻の崖面帯で取る', 'l: index on the zone columns of each time')),
             (ec[4.5], None, False, T('c: 縁の位置のばらつき(4.5 m)', 'c: spread of the edge position (4.5 m)')),
             (el[4.5], None, False, T('l: 縁の位置のばらつき(4.5 m)', 'l: spread of the edge position (4.5 m)'))]
    for i, (v, bandr, judged, lab) in enumerate(items):
        y = len(items) - 1 - i
        if bandr:
            c.fill_betweenx([y - 0.3, y + 0.3], bandr[0], bandr[1], color=F.BAND, lw=0)
        col = F.SERIES[0] if lab.startswith('c') else F.SERIES[1]
        c.plot([v], [y], 'o', ms=7, color=col, mfc=col if judged else 'white', mew=1.4, zorder=4)
        F.note(c, v + 0.03, y, '%.3f' % v, ha='left', va='center', color=F.TEXT)
        F.label(c, 0.57, y + 0.42, lab, ha='left', va='center', fontsize=7.5)
    c.axvline(1.0, color=F.TEXT2, lw=0.8, ls=':')
    c.set_yticks([])
    c.spines['left'].set_visible(False)
    c.set_xlim(0.55, 1.6)
    c.set_ylim(-0.5, len(items) - 0.1)
    c.set_xlabel(T('最後 / 初め', 'final / initial'))
    F.grid(c, axis='x')
    c.set_title(T('(f) 起伏の比。灰色が合格の範囲、\n白抜きは判定に入らない見方', '(f) Relief ratios; grey = pass range,\n'
                  'open = views not in the checks'))
    F.save(fig, 'splashslide.webp')

    print('relief index on the initial zone columns (checks 1, 2): c x%.3f, l x%.3f, cols %s'
          % (gc, gl, [i + 1 for i in zone(zc0)]))
    print('relief index on the zone columns of each time: c x%.3f (cols -> %s), l x%.3f (cols -> %s)'
          % (mc, [i + 1 for i in zone(zc1)], ml, [i + 1 for i in zone(zl1)]))
    print('edge-position spread ratio c: %s; l: %s' % (', '.join('%.1f m x%.2f' % (k, v) for k, v in ec.items()),
                                                       ', '.join('%.1f m x%.2f' % (k, v) for k, v in el.items())))
    print('configuration l: solids in the flow (hs) %.2f m3, deposition on the bed %.2f m3 (bulk), min sd %.4f m'
          % (solids_mix, dep_l, stl[4].min()))
    print('plateau cols 1-%d max|dz| (text): c %.4f, l %.4f; zmin c %.4f, l %.4f'
          % (PLATEAU_COLS, np.abs(zc1 - zc0)[:, :PLATEAU_COLS].max(), np.abs(zl1 - zl0)[:, :PLATEAU_COLS].max(),
             zc1.min(), zl1.min()))


def main():
    setup()
    if os.path.exists(os.path.join(HERE, 'result_l', 'Z9998.txt')) and \
            os.path.exists(os.path.join(HERE, 'save_l_serial', 'state.dat')):
        result()
    else:
        print('no results: run ./Run.sh first (only the setup figure was drawn)')


if __name__ == '__main__':
    main()
