#!/usr/bin/env python3
"""test/chichibu_cond の図: test/chichibu と同じ流域・設定で、入力を河床を整えた標高と河道の粗度 0.04 に替えた回帰ケース。

  python3 Fig.py        → figs/setup.webp(2 つの回帰ケースの入力の違い)・figs/result_log.webp(判定する Log.txt の値)・
                          figs/chichibu_cond.webp(洪水の広がりと流量。test/chichibu の結果があれば破線で重ねる)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は、データ(../chichibu/data_chichibu)の 2 つの標高(このケースの Chichibu_100m_cond.txt と、test/chichibu の
Chichibu_100m_filled2.txt)と、2 つの param.txt から描く。本流は、test/chichibu と同じく、窪地処理済みの標高の落水線
(河道セルのつながりは、この落水線で決めてある)。結果図は ./Run.sh の結果(result/)と reference/Log.txt を読み、
../chichibu/result があれば重ねる。図の部品は ../chichibu/Fig.py の関数を使う。
"""
import importlib.util
import os
import sys

import numpy as np

sys.dont_write_bytecode = True   # ../chichibu/Fig.py と figlib の __pycache__ を作らない
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

_spec = importlib.util.spec_from_file_location('chichibu_fig', os.path.join(HERE, '..', 'chichibu', 'Fig.py'))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)

SIB = os.path.join(HERE, '..', 'chichibu')
DATA = os.path.join(SIB, 'data_chichibu')
LOWER = LinearSegmentedColormap.from_list('lower', ['#f0c97e', '#d98b2b', '#9c4f0e', '#4f2400'])


def setup():
    p, zc, mask, rw = C.load_inputs(os.path.join(HERE, 'param.txt'), DATA)
    q = C.read_param(os.path.join(SIB, 'param.txt'))
    zf = np.loadtxt(os.path.join(DATA, q['fn_z']))
    dz = np.where(rw, zf - zc, np.nan)
    start = [int(v) for v in p['pbxy'][0]]
    path = C.mainstem(zf, mask, start)
    pi, pj, s = path
    nf = int(np.sum(np.diff(zf[pj - 1, pi - 1]) == 0.0))
    nc = int(np.sum(np.diff(zc[pj - 1, pi - 1]) == 0.0))
    lake = rw & (np.isclose(zc, 395.0) | np.isclose(zc, 519.8))
    n_rw, n_low, n_up = int(rw.sum()), int(np.sum(dz > 0)), int(np.sum(dz < 0))
    med, big, rise = float(np.nanmedian(dz[dz > 0])), float(np.nanmax(dz)), float(-np.nanmin(dz))
    rn_this, rn_sib, rn_slope = float(p['rn0_rw']), float(q['rn0_rw']), float(p['rn0'])

    fig = F.plt.figure(figsize=(11.0, 10.0))
    gs = fig.add_gridspec(3, 4, height_ratios=[1.45, 1.0, 0.95], hspace=0.45, wspace=0.32)
    ax = fig.add_subplot(gs[0, 0:3])
    lx = fig.add_subplot(gs[0, 3])
    bx = fig.add_subplot(gs[1, :])
    cxs = [fig.add_subplot(gs[2, k]) for k in range(4)]

    # (a) 平面: 河床を下げた量
    ny, nx = zc.shape
    ext = (0.5, nx + 0.5, ny + 0.5, 0.5)
    ax.imshow(np.where(mask, 1.0, np.nan), extent=ext, interpolation='nearest', aspect='equal',
              cmap=LinearSegmentedColormap.from_list('b', ['#f3f1ec', '#f3f1ec']))
    im = ax.imshow(dz, extent=ext, cmap=LOWER, vmin=0, vmax=60, interpolation='nearest', aspect='equal')
    jj, ii = np.where(lake)
    ax.plot(ii + 1, jj + 1, ls='none', marker='s', ms=2.0, mfc='none', mec=F.WALL, mew=0.5)
    for v, (i0, j0) in ((395.0, (394, 225)), (519.8, (262, 221))):
        F.label(ax, i0, j0, T('水面 %.1f m', 'lake %.1f m') % v, ha='center', va='top', fontsize=7.5)
    ax.contour(np.arange(1, nx + 1), np.arange(1, ny + 1), mask.astype(float), levels=[0.5], colors=[F.WALL],
               linewidths=0.8)
    C.transects(ax, p)
    C.scalebar(ax, 20, 290)
    ax.set_xlim(0.5, nx + 0.5)
    ax.set_ylim(ny + 0.5, 0.5)
    ax.set_xlabel(T('列 i(東へ。Δx = 100 m)', 'column i (east; Δx = 100 m)'))
    ax.set_ylabel(T('行 j(南へ)', 'row j (south)'))
    ax.set_title(T('(a) 河道のセルの河床を下げた量(窪地処理済みの標高 − 河床を整えた標高)',
                   '(a) Lowering of the channel cells (depression-filled minus conditioned elevation)'))

    # 凡例と違いの説明
    lx.axis('off')
    from matplotlib.lines import Line2D
    hs = [Line2D([], [], ls='none', marker='s', ms=4, color='#b5651d', mew=0),
          Line2D([], [], ls='none', marker='s', ms=4, mfc='none', mec=F.WALL, mew=0.7),
          Line2D([], [], color=F.SERIES[0], lw=2.6),
          Line2D([], [], ls='none', marker='o', ms=5, color=F.TEXT, mec='white'),
          Line2D([], [], color=F.WALL, lw=0.8)]
    ls = [T('河道のセル(色 = 下げた量)', 'channel cells (colour = lowering)'),
          T('水面として平らにした\n河道のセル', 'channel cells kept flat\nas lake surfaces'),
          T('測線(流量。色は測線ごと)', 'transects (discharge;\none colour each)'),
          T('プローブ(水深)', 'probes (depth)'),
          T('流域の縁(外は壁。\n出口も閉じている)', 'basin edge (walls; the\noutlet is closed too)')]
    lx.legend(hs, ls, loc='upper left', bbox_to_anchor=(-0.05, 1.04), labelspacing=0.55)
    F.note(lx, -0.02, 0.47, T('違い 1: 河道のセル %s 個の標高\n'
                              '  下げた %s 個(中央値 %.1f m・最大 %.1f m)\n'
                              '  上げた %d 個(最大 %.2f m)\n'
                              '違い 2: 河道のセルの粗度\n'
                              '  n = %.2f(test/chichibu は %.2f)\n'
                              '同じ: ほかのセルの標高・斜面の n = %.2f・\n'
                              '  降雨・格子・設定・測線・プローブ'
                              % (format(n_rw, ','), format(n_low, ','), med, big, n_up, rise, rn_this, rn_sib, rn_slope),
                              'difference 1: elevation of the %s\n'
                              '  channel cells: %s lowered (median\n'
                              '  %.1f m, max %.1f m), %d raised (max %.2f m)\n'
                              'difference 2: channel roughness\n'
                              '  n = %.2f (test/chichibu: %.2f)\n'
                              'same: other cells, hillslope n = %.2f,\n'
                              '  rain, grid, settings, transects, probes'
                              % (format(n_rw, ','), format(n_low, ','), med, big, n_up, rise, rn_this, rn_sib, rn_slope)),
           transform=lx.transAxes, ha='left', va='top', color=F.TEXT, fontsize=8, linespacing=1.45)
    cax = lx.inset_axes([0.0, -0.06, 0.85, 0.04])
    cb = fig.colorbar(im, cax=cax, orientation='horizontal', extend='max')
    cb.set_label(T('河床を下げた量 (m)', 'bed lowering (m)'))
    cb.outline.set_visible(False)

    # (b) 本流の縦断
    zb = zc[pj - 1, pi - 1]
    bx.fill_between(s / 1000, 0, zb, color=F.GROUND, lw=0, step='mid', zorder=1)
    bx.step(s / 1000, zb, where='mid', color=F.GROUND_LINE, lw=1.0, zorder=3,
            label=T('河床を整えた標高(このケース)', 'conditioned bed (this case)'))
    bx.step(s / 1000, zf[pj - 1, pi - 1], where='mid', color=F.TEXT2, lw=0.9, ls=(0, (3, 2)), zorder=4,
            label=T('窪地処理済みの標高(test/chichibu)', 'depression-filled elevation (test/chichibu)'))
    for k, line in enumerate(p['flxy']):
        sk = C.crossing(path, line) / 1000
        bx.axvline(sk, color=F.SERIES[k], lw=1.0, ls=(0, (4, 2)), zorder=2)
        F.label(bx, sk + 0.3, 1270, T('測線 %d', 'T%d') % (k + 1), ha='left', va='center')
    bx.set_xlim(-1, s[-1] / 1000 + 1)
    bx.set_ylim(0, 1400)
    bx.set_xlabel(T('測線 1 からの流下距離 s (km)', 'distance downstream of transect 1, s (km)'))
    bx.set_ylabel(T('標高 (m)', 'elevation (m)'))
    bx.set_title(T('(b) 本流の縦断(%.1f km)。流下先と同じ高さのつながり: このケース %d 本、test/chichibu %d 本(%d 本のうち)'
                   % (s[-1] / 1000, nc, nf, len(s) - 1),
                   '(b) Long profile of the main stem (%.1f km). Links level with the next cell: %d here, %d in test/chichibu '
                   '(of %d)' % (s[-1] / 1000, nc, nf, len(s) - 1)))
    bx.legend(loc='center right')
    F.grid(bx)

    # (c) 測線の位置の谷の横断(列 i に沿う。南が右)
    for k, (cx, line) in enumerate(zip(cxs, p['flxy'])):
        i1, j1, i2, j2 = [int(v) for v in line]
        jc = [j for j in range(min(j1, j2), max(j1, j2) + 1) if rw[j - 1, i1 - 1]][0]
        js = np.arange(jc - 8, jc + 9)
        y = (js - jc) * 100.0
        xs, zs = F.steps(y, zc[js - 1, i1 - 1])
        cx.fill_between(xs, 0, zs, color=F.GROUND, lw=0)
        cx.plot(xs, zs, color=F.GROUND_LINE, lw=1.0, label=T('このケース', 'this case'))
        xs, zs = F.steps(y, zf[js - 1, i1 - 1])
        cx.plot(xs, zs, color=F.TEXT2, lw=0.9, ls=(0, (3, 2)), label='test/chichibu')
        cx.axvspan(-50, 50, color=F.WINDOW, lw=0, zorder=0, label=T('河道のセル', 'channel cell'))
        lo = zc[jc - 1, i1 - 1]
        cx.plot([(min(j1, j2) - jc - 0.5) * 100, (max(j1, j2) - jc + 0.5) * 100], [lo + 205, lo + 205],
                color=F.SERIES[k], lw=2.6, solid_capstyle='butt', label=T('測線の範囲', 'transect'))
        cx.set_xlim(-850, 850)
        cx.set_ylim(lo - 15, lo + 220)
        cx.set_xlabel(T('河道のセルから南へ (m)', 'south of the channel cell (m)'))
        if k == 0:
            cx.set_ylabel(T('標高 (m)', 'elevation (m)'))
            cx.legend(loc='lower left', fontsize=7, frameon=True, facecolor='white', edgecolor='none', framealpha=0.9)
        cx.set_title(T('(c%d) 測線 %d の谷: %.1f m 下げた', '(c%d) Valley at T%d: lowered %.1f m')
                     % (k + 1, k + 1, zf[jc - 1, i1 - 1] - lo), fontsize=9)
        F.grid(cx)
    F.save(fig, 'setup.webp')
    print('channel cells %d: lowered %d (median %.2f m, max %.2f m), raised %d (max %.2f m), kept flat as lakes %d'
          % (n_rw, n_low, med, big, n_up, rise, int(lake.sum())))
    print('main stem: %d cells, %.2f km; flat links %d here, %d in test/chichibu' % (len(s), s[-1] / 1000, nc, nf))


def main():
    setup()
    if os.path.exists(os.path.join(HERE, 'result', 'Log.txt')):
        C.result_log(case_dir=HERE)
        zf = np.loadtxt(os.path.join(DATA, C.read_param(os.path.join(SIB, 'param.txt'))['fn_z']))
        C.flood(case_dir=HERE, data_dir=DATA, other=(os.path.join(SIB, 'result'), 'test/chichibu'),
                fname='chichibu_cond.webp', zpath=zf, this=T('このケース', 'this case'))
    else:
        print('result/Log.txt is missing; run ./Run.sh first (only the setup figure was drawn)')


if __name__ == '__main__':
    main()
