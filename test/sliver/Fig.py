#!/usr/bin/env python3
"""test/sliver の図: 幅が 0 に近いサブグリッド河道のセル(占有率の細片)を添えた河道と、添えない河道。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力を作るスクリプト(make_sliver.py)の形の関数と定数から描く(ファイルは書かない)。結果図は ./Run.sh の
結果(result_<ケース>/ の E0002・E0003・H0003)と、Run.sh が作る入力 d_<ケース>/(kind・info)を読み、検定
(Check_sliver.py)と同じ量(細片のあるなしの河道の水位の差、2 → 3 時間の変化、区間の中ほどの水深)を描く。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_sliver as ms  # noqa: E402
from Check_sliver import TOL_DG, TOL_AX_REL, TOL_STEADY, TOL_HN  # noqa: E402

SLIVER = F.SERIES[1]       # 細片の色(配置図)
Q = {'dg': 300.0, 'ax': 1000.0}
W = {'dg': ms.DX / math.sqrt(2), 'ax': 2 * ms.DX}     # 等流水深を数える幅(Check_sliver.py の chan_w)


def plan(ax, kind, i0, j0, ni, nj, title):
    """平面の一部(列 i0〜i0+ni−1、行 j0〜j0+nj−1。行 0 が北)をセル単位で描く"""
    from matplotlib.colors import to_rgb
    col = {0: 'white', 1: F.WATER, 3: SLIVER}
    k = np.array(kind)[j0:j0 + nj, i0:i0 + ni]
    img = np.array([[to_rgb(col[v]) for v in row] for row in k])
    ax.imshow(img, extent=(0, ni, 0, nj), origin='upper', interpolation='nearest', zorder=1)
    F.cellgrid(ax, 0, ni, 0, nj, color=F.GRID, lw=0.6)
    ax.set_xlim(0, ni)
    ax.set_ylim(0, nj)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ('left', 'bottom'):
        ax.spines[s].set_visible(False)
    ax.set_title(title, fontsize=9)
    return k


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.0))
    gs = fig.add_gridspec(2, 3, width_ratios=[1.0, 1.0, 1.05], height_ratios=[1.25, 0.95], hspace=0.22, wspace=0.16)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])
    d = fig.add_subplot(gs[1, :])

    # (a) dg の全体(tiny)
    kd, _, nxd, nyd, Ld = ms.geom_dg(True)
    plan(a, kd, 0, 0, nxd, nyd, T('(a) dg: 45° の 1 列に 1 セルの河道(全体)', '(a) dg: 45° channel, one cell per column'))
    jin = [j for j in range(nyd) if kd[j][0] == 1][0]
    jout = [j for j in range(nyd) if kd[j][nxd - 1] == 1][0]
    F.rect(a, 0, nyd - 1 - jin, 1, 1, 'none', ec=F.FLOW, lw=1.6, zorder=5)
    F.rect(a, nxd - 1, nyd - 1 - jout, 1, 1, 'none', ec=F.WALL, lw=1.6, zorder=5)
    F.rect(a, 0, nyd - 8, 7, 7, 'none', ec=F.TEXT, lw=0.9, ls=(0, (3, 2)), zorder=5)
    F.note(a, 7.6, nyd - 6.0, T('(b) の拡大', 'zoom (b)'), ha='left', va='center', color=F.TEXT)
    F.label(a, 21, 33, T('40 列 × 42 行\nΔx = 100 m\n勾配 1/1000\n300 m³/s', '40 × 42 cells\nΔx = 100 m\nslope 1/1000\n300 m³/s'),
            ha='left', va='center')
    F.arrow(a, (11.5, nyd - 2.6), (1.15, nyd - 1.5 - jin + 1), color=F.TEXT2, lw=0.8)
    F.note(a, 11.7, nyd - 2.6, T('区間流入(西端の 1 セル)', 'segment inflow (1 west cell)'), ha='left', va='center',
           color=F.TEXT)
    F.arrow(a, (nxd - 8.5, 5.0), (nxd - 1.15, nyd - 1.5 - jout + 1), color=F.TEXT2, lw=0.8)
    F.note(a, nxd - 8.7, 5.0, T('水位規定', 'stage'), ha='right', va='center', color=F.TEXT)

    # (b) dg の段の拡大: 斜めの辺と、その側方の 2 セル(細片)
    plan(b, kd, 0, 1, 7, 7, T('(b) dg の拡大: 斜めの辺の側方は細片', '(b) dg zoom: slivers beside each diagonal edge'))
    for n in range(6):
        x0, y0 = n + 0.5, 7 - n - 0.5
        if n < 5:
            F.arrow(b, (x0 + 0.12, y0 - 0.12), (x0 + 0.88, y0 - 0.88), lw=1.3)
    F.label(b, 3.3, 5.7, T('橙: 細片(幅 0.01 m)\ntiny だけ。none は領域の外(白)',
                           'orange: sliver, 0.01 m wide\n(tiny only; outside in none)'), ha='left', va='center')
    F.label(b, 0.2, 0.9, T('水色: 解像したセル(幅 9999 m)', 'blue: resolved cell (width 9999 m)'), ha='left', va='center')

    # (c) ax の拡大(西端の 7 列)
    ka, _, nxa, nya, La = ms.geom_ax(True)
    plan(c, ka, 0, 0, 7, nya, T('(c) ax: 格子に沿う 2 行の河道と、北の細片の行',
                                 '(c) ax: two channel rows and a sliver row'))
    for r in (1, 2):
        F.arrow(c, (0.2, nya - r - 0.5), (6.8, nya - r - 0.5), lw=1.3)
    F.label(c, 3.5, nya - 0.5, T('細片の行(tiny だけ)', 'sliver row (tiny only)'), ha='center', va='center')
    F.label(c, 3.5, 0.5, T('領域の外', 'outside'), ha='center', va='center')
    F.note(c, 3.5, -0.25, T('40 列 × 4 行、1,000 m³/s(西端の 2 セルに区間流入)',
                            '40 × 4 cells, 1,000 m³/s (segment inflow, 2 west cells)'),
           ha='center', va='top', color=F.TEXT)
    c.set_ylim(-1.1, nya)

    # (d) 通過幅の振り替え: 斜めの辺(dg)と軸の辺(ax)。線の太さは通過幅
    pd = 2.0 / (2.0 + math.sqrt(2.0))
    ldiag = pd / 2 * math.sqrt(2)
    r_nat = math.sqrt(0.5) / ldiag           # 斜めの自然幅 / 既定の通過幅
    thin = {'N': 0.15, 'W': 0.15, 'E': 0.15, 'S': 0.15}
    cases = [
        (0.0, T('none: 側方は領域の外\n→ 塞がりとして斜めの辺へ返す', 'none: sides are outside\n→ blocked, given to the diagonal'),
         {'NE', 'N', 'W', 'E', 'S', 'SW'}, {'SE': r_nat, 'NW': r_nat}, False),
        (5.0, T('tiny: 細片を「開いている」と数えると\n→ 返らない(0.414Δ のまま)',
                'tiny, slivers counted as open\n→ nothing returned (stays 0.414Δ)'),
         {'NE', 'SW'}, dict(thin), True),
        (10.0, T('tiny: 規則(幅が比べる側の 5 % 未満)\n→ 領域の外と同じに数えて返す',
                 'tiny with the rule (width < 5 %)\n→ counted as outside, returned'),
         {'NE', 'SW'}, dict(thin, SE=r_nat, NW=r_nat), True),
    ]
    for x0, name, blocked, widths, tiny in cases:
        for r in range(3):
            for q in range(3):
                kk = 0
                if (q, r) in ((0, 2), (1, 1), (2, 0)):
                    kk = 1
                if tiny and (q, r) in ((1, 2), (0, 1), (2, 1), (1, 0)):
                    kk = 3
                colr = {0: 'white', 1: F.WATER, 3: SLIVER}[kk]
                F.rect(d, x0 + q, r, 1, 1, colr, ec=F.GRID, lw=0.8)
        F.links(d, x0 + 1.5, 1.5, d=1.0, blocked=blocked, widths=widths)
        F.label(d, x0 + 1.5, 3.15, name, ha='center', va='bottom')
    F.note(d, 13.6, 1.5,
           T('線の太さ: 通過幅\n×: 流れを運ばない辺\n細片への辺は、細片の幅の\nキャップ(min(W/面長, 1))で\nほぼ閉じている',
             'line width: passage width\n×: edges carrying no flow\nedges to a sliver are almost\nclosed by its width cap\n(min(W/face, 1))'),
           ha='left', va='center', color=F.TEXT)
    d.set_xlim(-0.2, 17.4)
    d.set_ylim(-0.3, 4.35)
    d.set_aspect('equal')
    d.axis('off')
    d.set_title(T('(d) dg の斜めの辺の開口の振り替え(水色: 河道、橙: 細片、白: 領域の外)',
                  '(d) Reassignment of openings for a diagonal edge of dg (blue: channel, orange: sliver, white: outside)'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果図
def rgrid(name, f):
    return np.loadtxt(os.path.join(HERE, 'result_%s' % name, f), ndmin=2)


def info(name):
    d = {}
    for line in open(os.path.join(HERE, 'd_%s' % name, 'info.txt')):
        k, v = line.split()
        d[k] = v
    return d


def kindof(name):
    return np.loadtxt(os.path.join(HERE, 'd_%s' % name, 'kind.txt'), ndmin=2).astype(int)


def result():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.0], width_ratios=[1.0, 1.0], hspace=0.45, wspace=0.25)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])

    # (a) dg: 河道セルの水位の差(添えた − 添えない)。1 列に 1 セルなので列の順に並べる
    kn, kt = kindof('dg_none'), kindof('dg_tiny')
    en, et = rgrid('dg_none', 'E0003.txt'), rgrid('dg_tiny', 'E0003.txt')
    cols = [np.where(kn[:, i] == 1)[0][0] for i in range(kn.shape[1])]
    s_dg = (np.arange(kn.shape[1]) + 0.5) * ms.DX * math.sqrt(2)
    diff = np.array([et[j, i] - en[j, i] for i, j in enumerate(cols)])
    F.band(a, -TOL_DG * 1000, TOL_DG * 1000)
    a.plot(s_dg, diff * 1000, 'o-', ms=3, lw=1.0, color=F.SERIES[0])
    a.axhline(0, color=F.TEXT2, lw=0.6)
    a.set_xlim(0, s_dg[-1] + ms.DX)
    a.set_ylim(-3.0, 3.0)
    a.set_xlabel(T('流路に沿う距離 (m)', 'distance along the channel (m)'))
    a.set_ylabel(T('水位の差 (mm)', 'level difference (mm)'))
    a.set_title(T('(a) 判定 1・dg: 河道セルの水位の差(dg_tiny − dg_none、3 時間)\n灰の帯: 許容 ±%.0f mm'
                  % (TOL_DG * 1000),
                  '(a) Item 1, dg: channel level difference (dg_tiny − dg_none, 3 h)\ngrey band: tolerance ±%.0f mm'
                  % (TOL_DG * 1000)), fontsize=9)
    F.grid(a)

    # (b) ax: 河道の 2 行それぞれの水位の差
    kn, kt = kindof('ax_none'), kindof('ax_tiny')
    en, et = rgrid('ax_none', 'E0003.txt'), rgrid('ax_tiny', 'E0003.txt')
    nx = kn.shape[1]
    x = (np.arange(nx) + 0.5) * ms.DX
    hn_ax = ms.hn(float(info('ax_none')['q']) / float(info('ax_none')['chan_w']))
    tol = TOL_AX_REL * hn_ax
    F.band(b, -tol * 1000, tol * 1000)
    b.axvspan(0, int(0.2 * nx) * ms.DX, color=F.WINDOW, lw=0, zorder=0.5)      # 判定の外の列(帯の上に塗る)
    b.axvspan(int(0.8 * nx) * ms.DX, nx * ms.DX, color=F.WINDOW, lw=0, zorder=0.5)
    rows = [j for j in range(kn.shape[0]) if kn[j, 0] == 1]
    for k, j in enumerate(rows):
        lab = T('北の行(細片の隣)', 'north row (next to the slivers)') if k == 0 else T('南の行', 'south row')
        b.plot(x, (et[j] - en[j]) * 1000, lw=1.2, color=F.SERIES[k], label=lab)
    b.axhline(0, color=F.TEXT2, lw=0.6)
    b.set_xlim(0, nx * ms.DX)
    b.set_ylim(-65, 45)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('水位の差 (mm)', 'level difference (mm)'))
    b.set_title(T('(b) 判定 2・ax: 河道の水位の差(ax_tiny − ax_none、3 時間)\n灰の帯: 許容 ±%.0f mm(等流水深の 1 %%)。'
                  '黄の区間は判定の外' % (tol * 1000),
                  '(b) Item 2, ax: channel level difference (ax_tiny − ax_none, 3 h)\ngrey band: ±%.0f mm (1 %% of the '
                  'normal depth); yellow: not judged' % (tol * 1000)), fontsize=9)
    F.grid(b)
    b.legend(loc='lower right', fontsize=7.5)

    # (c) 判定 4: 細片のない構成の水深 / 等流水深(と細片のある構成)
    for k, geo in enumerate(('dg', 'ax')):
        hn = ms.hn(float(info('%s_none' % geo)['q']) / float(info('%s_none' % geo)['chan_w']))
        for name, ls, lw in (('%s_none' % geo, '-', 1.8), ('%s_tiny' % geo, (0, (4, 2)), 1.0)):
            kk = kindof(name)
            h3 = rgrid(name, 'H0003.txt')
            m = np.ma.masked_where(kk != 1, h3).mean(axis=0)
            xr = (np.arange(kk.shape[1]) + 0.5) / kk.shape[1]
            c.plot(xr * 100, m / hn, color=F.SERIES[k], ls=ls, lw=lw, label=name)
    c.axvspan(40, 60, color=F.WINDOW, lw=0, zorder=0)
    F.band(c, 1 - TOL_HN, 1 + TOL_HN)
    c.set_xlim(0, 100)
    c.set_ylim(0.95, 1.05)
    c.set_xlabel(T('区間の位置(列の割合 %)', 'position in the reach (fraction of columns, %)'))
    c.set_ylabel(T('水深 / 等流水深', 'depth / normal depth'))
    c.set_title(T('(c) 判定 4: 河道の水深(列の平均)/ マニングの等流水深\n灰の帯 ±1 %。none の黄の区間 40〜60 % の平均で判定',
                  '(c) Item 4: channel depth (column mean) / Manning normal depth\ngrey band ±1 %; judged on the mean '
                  'of none over the yellow 40–60 %'), fontsize=9)
    F.grid(c)
    c.legend(loc='lower left', fontsize=7.5, ncol=2)

    # (d) 判定 3: 定常
    names = [cc[0] for cc in ms.CASES]
    vals = []
    for name in names:
        kk = kindof(name)
        e3, e2 = rgrid(name, 'E0003.txt'), rgrid(name, 'E0002.txt')
        vals.append(np.max(np.abs(e3[kk == 1] - e2[kk == 1])))
    y = np.arange(len(names))[::-1]
    F.band(d, 0, TOL_STEADY * 1000, axis='x')
    d.axvline(TOL_STEADY * 1000, color=F.TEXT2, lw=0.8)
    d.plot(np.array(vals) * 1000, y, 'o', ms=6, color=F.SERIES[0], ls='none', zorder=5)
    d.set_yticks(y)
    d.set_yticklabels(names)
    d.set_xlim(-0.1, TOL_STEADY * 1000 * 1.25)
    d.set_ylim(-0.7, len(names) - 0.3)
    d.set_xlabel(T('河道セルの最大 (mm)', 'largest over the channel cells (mm)'))
    d.set_title(T('(d) 判定 3: 河道の水位の 2 → 3 時間の変化\n灰の帯: 許容 %.0f mm' % (TOL_STEADY * 1000),
                  '(d) Item 3: change in channel level from 2 to 3 hours\ngrey band: tolerance %.0f mm'
                  % (TOL_STEADY * 1000)), fontsize=9)
    F.grid(d, axis='x')
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    if all(os.path.exists(os.path.join(HERE, 'result_%s' % c[0], 'E0003.txt')) for c in ms.CASES):
        result()
