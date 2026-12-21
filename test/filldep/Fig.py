#!/usr/bin/env python3
"""test/filldep の図: 窪地充填 f_fill_depres の越流点の水位と排水口の規則。

  python3 Fig.py        → figs/setup.webp(配置)・figs/basin.webp・figs/river.svg(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(make_input.py が書く data_filldep/)から、結果図は ./Run.sh の結果(result_*/H0000.bil・Z0000.bil)
から描く。読み方と理論の水位(越流点の高さ)は Check_filldep.py と同じ。
"""
import os
import sys

import numpy as np
from matplotlib.ticker import MaxNLocator

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_filldep as C  # noqa: E402
import make_input as M  # noqa: E402


def need_inputs():
    if not os.path.isdir(os.path.join(HERE, M.OUT)):
        cwd = os.getcwd()
        os.chdir(HERE)
        M.main()
        os.chdir(cwd)


def zmap(ax, z, mask=None, sea=None, vmin=None, vmax=None):
    """地盤高の地図(北が上。セルの番号の座標)。計算の外は白、海は水の色。"""
    z = np.array(z, float)
    ny, nx = z.shape
    show = np.ma.masked_array(z, mask=np.zeros_like(z, bool))
    if mask is not None:
        show.mask |= np.array(mask) == 0
    if sea is not None:
        show.mask |= np.array(sea) == 1
    im = ax.imshow(show, cmap='Oranges', vmin=vmin, vmax=vmax, origin='upper', interpolation='nearest',
                   extent=[0.5, nx + 0.5, ny + 0.5, 0.5])
    if sea is not None:
        s = np.ma.masked_array(np.ones_like(z), mask=np.array(sea) != 1)
        ax.imshow(s, cmap='Blues', vmin=0, vmax=3, origin='upper', interpolation='nearest',
                  extent=[0.5, nx + 0.5, ny + 0.5, 0.5])
    if mask is not None:
        for j in range(ny):
            for i in range(nx):
                if mask[j][i] == 0:
                    F.rect(ax, i + 0.5, j + 0.5, 1, 1, 'white', ec=F.TEXT2, lw=0.4, hatch='///', zorder=2)
    ax.set_xlim(0.5, nx + 0.5)
    ax.set_ylim(ny + 0.5, 0.5)
    ax.set_aspect('equal')
    ints(ax)
    return im


def ints(ax, axis='both'):
    """セルの番号の軸は整数の目盛りにする。"""
    if axis in ('x', 'both'):
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    if axis in ('y', 'both'):
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))


def box(ax, b, color=F.TEXT, lw=1.0, ls='-'):
    i1, i2, j1, j2 = b
    F.rect(ax, i1 - 0.5, j1 - 0.5, i2 - i1 + 1, j2 - j1 + 1, 'none', ec=color, lw=lw, ls=ls, zorder=5)


def setup():
    zb = C.text_raster('basin_z.txt')
    mk = C.text_raster('basin_mask.txt', int)
    sw = C.text_raster('basin_sea.txt', int)
    zr = C.text_raster('river_z.txt')
    zc = C.text_raster('channel_z.txt')
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 0.9], height_ratios=[1.45, 1.0], hspace=0.32, wspace=0.25)
    a = fig.add_subplot(gs[0, 0])
    c = fig.add_subplot(gs[0, 1])
    b = fig.add_subplot(gs[1, :])

    # (a) basin
    im = zmap(a, zb, mk, sw, vmin=0, vmax=8)
    i1, i2, j1, j2 = M.POND
    box(a, (i1 - 1, i2 + 1, j1 - 1, j2 + 1), F.WALL, 1.4)
    a.plot(*M.NOTCH, marker='v', ms=7, color=F.TEXT, ls='none', zorder=6)
    a.plot(*M.HOLE, marker='o', ms=5, color=F.TEXT, mfc='none', ls='none', zorder=6)
    a.plot(*M.ISLAND, marker='^', ms=6, color=F.TEXT, mfc='none', ls='none', zorder=6)
    F.label(a, i2 + 2.0, j1 - 1.2, T('A 池: 壁(斜面 + 3 m)の輪\n▼ 切れ目 3.9 m・○ 穴・△ 島',
                                     'A pond: ring wall (slope + 3 m)\n▼ notch 3.9 m, ○ hole, △ island'),
            ha='left', va='center')
    box(a, M.BOWL_B, F.TEXT, 1.0, '--')
    F.label(a, M.BOWL_B[0] - 0.5, M.BOWL_B[3] + 2.0, T('B 窪(深さ 2 m)と\n計算の外(斜線)',
                                                       'B bowl (2 m deep) and\nthe outside (hatched)'),
            ha='left', va='center')
    box(a, M.BOWL_C, F.TEXT, 1.0, '--')
    F.label(a, M.BOWL_C[0] - 0.4, M.BOWL_C[3] + 1.5, T('C 窪(深さ 2 m。西の端に接する)',
                                                       'C bowl (2 m deep, at the west edge)'),
            ha='left', va='center')
    F.label(a, 29.5, 10.5, T('海', 'sea'), ha='center', va='center', rotation=90)
    a.set_xlabel(T('列 i(東 →)', 'column i (east →)'))
    a.set_ylabel(T('行 j(南 ↓)', 'row j (south ↓)'))
    a.set_title(T('(a) basin(30 × 20、Δx = 10 m、f_fill_depres = 1)\n東へ 1/100 で下る斜面',
                  '(a) basin (30 × 20, Δx = 10 m, f_fill_depres = 1)\nslope falling east at 1/100'))
    cb = fig.colorbar(im, ax=a, shrink=0.75, pad=0.02)
    cb.set_label(T('地盤高 z (m)', 'ground z (m)'))

    # (c) river(下段)
    im = zmap(b, zr, vmin=0, vmax=9)
    b.plot([0.5, M.RX + 0.5], [M.R_ROW, M.R_ROW], color=F.FLOW, lw=0.8, ls=(0, (3, 2)), zorder=4)
    b.plot(M.R_PIT, M.R_ROW, marker='o', ms=5, color=F.TEXT, mfc='none', ls='none', zorder=6)
    h1, h2, hj = M.R_HOLLOW
    box(b, (h1, h2, hj, hj), F.TEXT, 1.0, '--')
    F.label(b, M.R_PIT + 0.8, M.R_ROW + 1.6, T('川の穴(深さ 1 m)', 'channel pit (1 m deep)'), ha='left', va='center')
    F.label(b, h1 - 0.5, hj - 1.5, T('北岸のくぼみ(深さ 1.5 m)', 'north-bank hollow (1.5 m deep)'),
            ha='left', va='center')
    F.arrow(b, (M.RX - 4, M.R_ROW + 2.2), (M.RX + 0.5, M.R_ROW), T('格子の端から出ていく', 'leaves through the edge'),
            text_xy=(M.RX - 9, M.R_ROW + 2.2), va='center')
    b.set_xlabel(T('列 i(東 →)', 'column i (east →)'))
    b.set_ylabel(T('行 j', 'row j'))
    b.set_title(T('(c) river(60 × 9、海なし)。5 行目が川(河道マスク。東へ 1/100)、両岸は 2 m 高い\n'
                  '転置した river_s(9 × 60)は川が南へ下り、南の端から出ていく',
                  '(c) river (60 × 9, no sea). Row 5 is the channel (channel mask, falling east at 1/100), '
                  'banks 2 m higher\nThe transposed river_s (9 × 60) falls south and leaves through the south edge'))
    cb = fig.colorbar(im, ax=b, shrink=0.8, pad=0.01, aspect=6, fraction=0.03)
    cb.set_label(T('地盤高 z (m)', 'ground z (m)'))

    # (b) channel の縦断(穴の付近。右上)
    j = np.arange(M.C_HOLE - 12, M.C_HOLE + 13)
    zz = np.array([zc[k - 1][1] for k in j])
    F.section(c, j, zz, zmin=zz.min() - 0.6)
    c.plot([M.C_HOLE - 12.5, M.C_HOLE + 12.5], [100.0, 100.0], color=F.WALL, lw=0)
    F.label(c, M.C_HOLE + 1.2, zz.min() + 0.15, T('穴(深さ 1 m)', 'hole (1 m deep)'), ha='left', va='center')
    F.note(c, M.C_HOLE - 12, zz.max() + 0.35,
           T('3 × 7000 セル。壁(100 m)にはさまれた幅 1 セルの水路が\n南へ 1/1000 で下り、南の端の行が海。'
             '穴から海まで 6900 セル',
             '3 × 7000 cells. A 1-cell channel between walls (100 m)\nfalls south at 1/1000; the south row is sea. '
             '6900 cells\nfrom the hole to the sea'), va='bottom')
    c.set_ylim(zz.min() - 0.6, zz.max() + 1.4)
    c.set_xlabel(T('行 j(南 →)', 'row j (south →)'))
    c.set_ylabel(T('地盤高 (m)', 'ground (m)'))
    ints(c, 'x')
    c.set_title(T('(b) channel の水路の縦断(北から 100 行目の付近)', '(b) channel: profile near row 100'))
    F.grid(c)
    F.save(fig, 'setup.webp')


def basin():
    nx, ny = M.BX, M.BY
    zb = np.array(C.text_raster('basin_z.txt'))
    mk = np.array(C.text_raster('basin_mask.txt', int))
    sw = np.array(C.text_raster('basin_sea.txt', int))
    h = np.array(C.bil('result_basin', 'H0000.bil', nx, ny))
    fig = F.plt.figure(figsize=(11.0, 10.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[2.2, 1.0], hspace=0.3, wspace=0.28)
    a = fig.add_subplot(gs[0, :])
    show = np.ma.masked_array(h, mask=(mk == 0) | (sw == 1) | (h <= 0))
    im = a.imshow(show, cmap='Blues', vmin=0, vmax=4.5, origin='upper', interpolation='nearest',
                  extent=[0.5, nx + 0.5, ny + 0.5, 0.5])
    for j in range(ny):
        for i in range(nx):
            if mk[j, i] == 0:
                F.rect(a, i + 0.5, j + 0.5, 1, 1, 'white', ec=F.TEXT2, lw=0.4, hatch='///', zorder=2)
            elif sw[j, i] == 1:
                F.rect(a, i + 0.5, j + 0.5, 1, 1, F.WATER, zorder=2)
            elif h[j, i] > 0:
                a.text(i + 1, j + 1, '%.1f' % h[j, i], ha='center', va='center', fontsize=6.5,
                       color='white' if h[j, i] > 2.4 else F.TEXT, zorder=6)
    i1, i2, j1, j2 = M.POND
    box(a, (i1 - 1, i2 + 1, j1 - 1, j2 + 1), F.WALL, 1.4)
    box(a, M.BOWL_B, F.TEXT, 1.0, '--')
    box(a, M.BOWL_C, F.TEXT, 1.0, '--')
    for jj, name in ((M.NOTCH[1], 'b'), (14, 'c'), (16, 'd')):
        a.plot([0.5, 28.5], [jj, jj], color=F.TEXT2, lw=0.7, ls=(0, (1, 2)), zorder=4)
        F.note(a, 28.7, jj, '(%s)' % name, va='center')
    F.cellgrid(a, 0.5, nx + 0.5, 0.5, ny + 0.5, color='#f0efeb', lw=0.3)
    a.set_xlim(0.5, nx + 0.5)
    a.set_ylim(ny + 0.5, 0.5)
    a.set_aspect('equal')
    ints(a)
    a.set_xlabel(T('列 i(東 →)', 'column i (east →)'))
    a.set_ylabel(T('行 j(南 ↓)', 'row j (south ↓)'))
    a.set_title(T('(a) 開始時の水深 (m)。A 池は切れ目の 3.9 m まで、B 窪は計算の外へ抜けて 0、\n'
                  'C 窪は西の端の列の地盤高まで。点線は (b)〜(d) の断面',
                  '(a) Initial depth (m). Pond A up to the notch 3.9 m, bowl B drains to the outside (0),\n'
                  'bowl C up to the ground of the west-edge column. Dotted lines: sections (b)-(d)'))
    cb = fig.colorbar(im, ax=a, shrink=0.8, pad=0.01)
    cb.set_label(T('水深 h (m)', 'depth h (m)'))

    def sec(ax, jj, i1, i2, title, level=None, lname=None):
        ii = np.arange(i1, i2 + 1)
        z = zb[jj - 1, i1 - 1:i2]
        e = z + h[jj - 1, i1 - 1:i2]
        out = mk[jj - 1, i1 - 1:i2] == 0
        z = np.where(out, np.nan, z)
        e = np.where(out, np.nan, e)
        zmin = np.nanmin(z) - 0.6
        F.section(ax, ii, np.where(out, zmin, z), np.where(out, zmin, e), zmin=zmin)
        for k in np.where(out)[0]:
            F.rect(ax, ii[k] - 0.5, zmin, 1, np.nanmax(z) + 1 - zmin, 'white', ec=F.TEXT2, lw=0.4, hatch='///', zorder=5)
        if level is not None:
            ax.plot([i1 - 0.5, i2 + 0.5], [level, level], color=F.THEORY, lw=0.9, ls=(0, (5, 3)), zorder=6,
                    label=lname)
            ax.legend(loc='upper right', fontsize=7, frameon=False)
        ax.set_ylim(zmin, np.nanmax(z) + 0.9)
        ax.set_xlabel(T('列 i', 'column i'))
        ints(ax, 'x')
        ax.set_title(title, fontsize=9)
        F.grid(ax, 'y')

    b = fig.add_subplot(gs[1, 0])
    zn = zb[M.NOTCH[1] - 1, M.NOTCH[0] - 1]
    sec(b, M.NOTCH[1], 2, 14, T('(b) 行 6: A 池(切れ目・穴を通る)', '(b) row 6: pond A (notch, hole)'),
        zn, T('切れ目の高さ %.1f m' % zn, 'notch level %.1f m' % zn))
    b.set_ylabel(T('高さ (m)', 'elevation (m)'))
    c = fig.add_subplot(gs[1, 1])
    sec(c, 14, 13, 26, T('(c) 行 14: B 窪と計算の外(斜線)', '(c) row 14: bowl B and the outside (hatched)'))
    d = fig.add_subplot(gs[1, 2])
    zc1 = zb[15, 0]
    sec(d, 16, 1, 8, T('(d) 行 16: C 窪(西の端に接する)', '(d) row 16: bowl C at the west edge'),
        zc1, T('端の列の地盤 %.1f m' % zc1, 'edge-column ground %.1f m' % zc1))
    F.save(fig, 'basin.webp')


def river():
    nx, ny = M.RX, M.RY
    z = np.array(C.text_raster('river_z.txt'))
    h1 = np.array(C.bil('result_river', 'H0000.bil', nx, ny))
    h2 = np.array(C.bil('result_river2', 'H0000.bil', nx, ny))
    z3 = np.array(C.bil('result_river3', 'Z0000.bil', nx, ny))
    zc = np.array(C.text_raster('channel_z.txt'))
    hc = np.array(C.bil('result_channel', 'H0000.bil', M.CX, M.CY))
    fig, ax = F.figure(1, 3, width=11.0, height=3.7)
    F.plt.subplots_adjust(wspace=0.3)

    r = M.R_ROW - 1
    ii = np.arange(M.R_PIT - 6, M.R_PIT + 7)
    zz = z[r, ii - 1]
    F.section(ax[0], ii, zz, zz + h1[r, ii - 1], zmin=zz.min() - 0.5)
    xs, zs = F.steps(ii, z3[r, ii - 1])
    ax[0].plot(xs, zs, color=F.SERIES[1], lw=1.2, ls=(0, (4, 2)), zorder=6, label=T('3: 持ち上げた地盤', '3: raised ground'))
    wl = z[r, M.R_PIT]
    ax[0].plot([ii[0] - 0.5, ii[-1] + 0.5], [wl, wl], color=F.THEORY, lw=0.9, ls=(0, (5, 3)), zorder=5,
               label=T('下流の隣のセルの地盤', 'ground of the downstream cell'))
    F.label(ax[0], M.R_PIT, zz.min() - 0.3, T('1・2: 水深 %.1f m' % h1[r, M.R_PIT - 1],
                                              '1, 2: depth %.1f m' % h1[r, M.R_PIT - 1]), ha='center', va='center')
    ax[0].legend(loc='upper right', fontsize=7, frameon=False)
    ax[0].set_title(T('(a) river: 川(5 行目)の縦断', '(a) river: channel profile (row 5)'), fontsize=9)
    ax[0].set_xlabel(T('列 i(東 →)', 'column i (east →)'))
    ax[0].set_ylabel(T('高さ (m)', 'elevation (m)'))

    h1i, h2i, hj = M.R_HOLLOW
    ii = np.arange(h1i - 5, h2i + 7)
    zz = z[hj - 1, ii - 1]
    F.section(ax[1], ii, zz, zz + h1[hj - 1, ii - 1], zmin=zz.min() - 0.6)
    wl = z[hj - 1, h2i]
    ax[1].plot([ii[0] - 0.5, ii[-1] + 0.5], [wl, wl], color=F.THEORY, lw=0.9, ls=(0, (5, 3)), zorder=5,
               label=T('東の縁のセルの地盤', 'ground of the east rim cell'))
    F.note(ax[1], h2i + 1.0, wl + 0.35, T('2・3 は満たさない\n(初期水深 h0 のまま)',
                                         '2 and 3 do not fill it\n(h0 is kept)'), va='center')
    ax[1].legend(loc='upper right', fontsize=7, frameon=False)
    ax[1].set_title(T('(b) river: 北岸(3 行目)のくぼみ(1)', '(b) river: north-bank hollow, row 3 (1)'), fontsize=9)
    ax[1].set_xlabel(T('列 i(東 →)', 'column i (east →)'))

    j = np.arange(M.C_HOLE - 8, M.C_HOLE + 9)
    zz = zc[j - 1, 1]
    F.section(ax[2], j, zz, zz + hc[j - 1, 1], zmin=zz.min() - 1.2)
    wl = zc[M.C_HOLE, 1]
    ax[2].plot([j[0] - 0.5, j[-1] + 0.5], [wl, wl], color=F.THEORY, lw=0.9, ls=(0, (5, 3)), zorder=5,
               label=T('下流の隣のセルの地盤', 'ground of the downstream cell'))
    F.label(ax[2], M.C_HOLE, zz.min() - 0.85, T('水深 %.2f m' % hc[M.C_HOLE - 1, 1], 'depth %.2f m' % hc[M.C_HOLE - 1, 1]),
            ha='center', va='center')
    ax[2].set_ylim(zz.min() - 1.2 - 0.1, zz.max() + 0.35)
    ax[2].legend(loc='upper right', fontsize=7, frameon=False)
    ax[2].set_title(T('(c) channel: 穴の付近(海まで 6900 セル)', '(c) channel: near the hole (6900 cells to the sea)'),
                    fontsize=9)
    ax[2].set_xlabel(T('行 j(南 →)', 'row j (south →)'))
    for a in ax:
        F.grid(a, 'y')
        ints(a, 'x')
    F.save(fig, 'river.svg')


def main():
    need_inputs()
    setup()
    basin()
    river()


if __name__ == '__main__':
    main()
