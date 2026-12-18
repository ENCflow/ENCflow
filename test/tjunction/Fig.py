#!/usr/bin/env python3
"""test/tjunction の図: 1 セル幅の T 字の合流の、合流のすぐ上流の本川の水深と 1 次元の理論。

  python3 Fig.py        → figs/setup.webp・figs/setup_junction.webp(配置)・figs/result.webp・figs/result_profile.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力を作るスクリプト(make_tjunction.py)の形の関数と定数から描く(ファイルは書かない)。結果図は ./Run.sh の
結果(result_<構成>/probes/ のプローブの水深)を読み、検定(Check_tjunction.py)と同じ関数で、合流の 1 セル上流 J−1 の
水深・2 つの理論(運動量・損失なし)・理論の間の位置 p・濡れた岸と乾いた岸の差を描く。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_tjunction as mt  # noqa: E402
import Check_tjunction as ck  # noqa: E402

FILM = F.SERIES[1]          # 濡れた岸の水膜のセル(配置図)


# ---------------------------------------------------------------- 配置図の部品
def kinds(geom):
    """基本の形のセルの種類(0 岸、1 本川、2 支川)を [行 j−1][列 i−1] で返す"""
    nx, ny = mt.size(geom)
    k = np.zeros((ny, nx), int)
    for j in range(1, ny + 1):
        for i in range(1, nx + 1):
            if geom == 'ax':
                if j == mt.JM:
                    k[j - 1, i - 1] = 1
                elif i == mt.IT and j < mt.JM:
                    k[j - 1, i - 1] = 2
            else:
                if i == j:
                    k[j - 1, i - 1] = 1
                elif 1 <= i - mt.KJ <= mt.MT and j == mt.KJ - (i - mt.KJ):
                    k[j - 1, i - 1] = 2
    return k


def xy(geom, i, j):
    """セル (i, j)(1 始まり。行 1 が北)の中心の、図の座標(セル単位。y は南から)"""
    ny = mt.size(geom)[1]
    return i - 0.5, ny - j + 0.5


def plan(ax, geom, i0=1, i1=None, j0=1, j1=None, grid=False):
    """平面の一部(列 i0〜i1、行 j0〜j1)を描く。岸は HIGH、本川・支川は WATER"""
    from matplotlib.colors import to_rgb
    nx, ny = mt.size(geom)
    i1 = i1 or nx
    j1 = j1 or ny
    k = kinds(geom)
    col = {0: to_rgb(F.HIGH), 1: to_rgb(F.WATER), 2: to_rgb(F.WATER)}
    img = np.array([[col[v] for v in row] for row in k])
    ax.imshow(img, extent=(0, nx, 0, ny), origin='upper', interpolation='nearest', zorder=1)
    if grid:
        F.cellgrid(ax, i0 - 1, i1, ny - j1, ny - j0 + 1, color='white', lw=0.6)
    ax.set_xlim(i0 - 1, i1)
    ax.set_ylim(ny - j1, ny - j0 + 1)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ('left', 'bottom'):
        ax.spines[s].set_visible(False)


def films(ax, geom, lw=1.0):
    for (i, j) in mt.layout(geom)[2]:
        x, y = xy(geom, i, j)
        F.rect(ax, x - 0.5, y - 0.5, 1, 1, 'none', ec=FILM, lw=lw, hatch='////', zorder=4)


def probes(ax, geom, labels=True, ms=4):
    pb = mt.layout(geom)[3]
    for n, (i, j) in enumerate(pb):
        x, y = xy(geom, i, j)
        ax.plot([x], [y], marker='o', ms=ms, color=F.TEXT, mec='white', mew=0.6, ls='none', zorder=7)
    return pb


def setup():
    """配置 1: 2 つの形の平面(全体)"""
    fig = F.plt.figure(figsize=(11.0, 4.3))
    gs = fig.add_gridspec(1, 2, width_ratios=[2.35, 1.0], wspace=0.06)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])

    # (a) 格子の軸に沿う合流
    g = 'ax'
    nx, ny = mt.size(g)
    plan(a, g)
    films(a, g, lw=0.6)
    probes(a, g, ms=2.5)
    (s1, s2, film, pb, fl) = mt.layout(g)
    for (i, j), lab in ((s1, T('Q₁ 本川の湧き出し', 'Q₁ main-channel source')),
                        (s2, T('Q₂ 支川の湧き出し', 'Q₂ tributary source'))):
        x, y = xy(g, i, j)
        F.rect(a, x - 0.5, y - 0.5, 1, 1, 'none', ec=F.FLOW, lw=1.6, zorder=6)
    x, y = xy(g, *s1)
    F.label(a, x + 1.0, y + 1.3, T('Q₁: 本川の湧き出し', 'Q₁: main-channel source'), ha='left', va='bottom')
    x, y = xy(g, *s2)
    F.label(a, x + 1.0, y - 0.2, T('Q₂: 支川の湧き出し', 'Q₂: tributary source'), ha='left', va='center')
    (i1, j1), (i2, j2) = fl
    xa, ya = xy(g, i1, j1)
    xb, yb = xy(g, i2, j2)
    a.plot([xa, xb], [ya - 0.5, yb + 0.5], color=F.TEXT, lw=1.6, zorder=6)
    F.label(a, xa, yb + 0.9, T('測線(合流の 30 セル下流)', 'transect (30 cells below)'), ha='center', va='bottom')
    xj, yj = xy(g, mt.IT, mt.JM)
    F.arrow(a, (nx - 0.2, yj), (nx + 3.0, yj))
    F.note(a, nx - 0.6, yj - 3.2, T('自由流出', 'free outflow'), ha='right', va='top', color=F.TEXT)   # (b) と測線に掛からない所
    F.label(a, xj - 1.0, yj - 3.6, T('合流のセル J = (40, 13)\nプローブ: 本川 J−6〜J+6・支川 4 セル\n斜線: 濡れた岸の水膜のセル(wet)',
                                    'junction cell J = (40, 13)\nprobes: main J−6 to J+6, tributary 4 cells\nhatched: bank film cells (wet)'),
            ha='right', va='top')
    F.label(a, 2.0, 2.5, T('岸: 河床 + 30 m(水は登らない)', 'banks: bed + 30 m (never wetted by the flow)'),
            ha='left', va='center')
    a.set_xlim(0, nx + 3.4)
    a.set_title(T('(a) 格子の軸に沿う合流(80 × 25 セル、Δx = 50 m、勾配 0.002、n = 0.03)',
                  '(a) Junction along the grid axes (80 × 25 cells, Δx = 50 m, slope 0.002, n = 0.03)'))

    # (b) 45° 回した合流
    g = 'rot'
    nx, ny = mt.size(g)
    plan(b, g)
    films(b, g, lw=0.5)
    probes(b, g, ms=1.8)
    (s1, s2, film, pb, fl) = mt.layout(g)
    for (i, j) in (s1, s2):
        x, y = xy(g, i, j)
        F.rect(b, x - 1.0, y - 1.0, 2, 2, 'none', ec=F.FLOW, lw=1.4, zorder=6)
    x, y = xy(g, *s1)
    F.label(b, x + 3, y - 1, 'Q₁', ha='left', va='top')
    x, y = xy(g, *s2)
    F.label(b, x + 2.5, y, 'Q₂', ha='left', va='center')
    (i1, j1), (i2, j2) = fl
    xa, ya = xy(g, i1, j1)
    xb, yb = xy(g, i2, j2)
    b.plot([xa - 0.5, xb + 0.5], [ya, yb], color=F.TEXT, lw=1.6, zorder=6)
    F.label(b, xb + 1.5, yb, T('測線', 'transect'), ha='left', va='center')
    xj, yj = xy(g, mt.KJ, mt.KJ)
    F.label(b, xj + 4, yj + 5, T('合流のセル\nJ = (35, 35)', 'junction\nJ = (35, 35)'), ha='left', va='bottom')
    F.arrow(b, (nx - 0.5, 0.5), (nx + 6, 0.5))
    F.note(b, nx - 1, 3.0, T('自由流出', 'free outflow'), ha='right', va='bottom', color=F.TEXT)
    b.set_xlim(0, nx + 6.5)
    b.set_title(T('(b) 45° 回した合流(100 × 100 セル)', '(b) Junction rotated by 45° (100 × 100 cells)'))
    F.save(fig, 'setup.webp')


def link(ax, geom, c0, c1, color=F.FLOW, lw=1.6, ls='-'):
    x0, y0 = xy(geom, *c0)
    x1, y1 = xy(geom, *c1)
    ax.plot([x0, x1], [y0, y1], color=color, lw=lw, ls=ls, solid_capstyle='round', zorder=6)


def junction_zoom(ax, geom, i0, i1, j0, j1):
    """合流の周りの拡大: セル、水膜のセル、河道のセルの間のエッジ(セル中心を結ぶ線)、プローブの名前"""
    plan(ax, geom, i0, i1, j0, j1, grid=True)
    films(ax, geom, lw=1.0)
    k = kinds(geom)
    cells = [(i, j) for j in range(j0, j1 + 1) for i in range(i0, i1 + 1) if k[j - 1, i - 1] > 0]
    trib_last = (mt.IT, mt.JM - 1) if geom == 'ax' else (mt.KJ + 1, mt.KJ - 1)
    for (i, j) in cells:
        for di, dj in ((1, 0), (0, 1), (1, 1), (1, -1)):
            q = (i + di, j + dj)
            if q in cells:
                hi = trib_last in ((i, j), q) and (k[q[1] - 1, q[0] - 1] == 1 or k[j - 1, i - 1] == 1)
                link(ax, geom, (i, j), q, color=F.SERIES[1] if hi else F.FLOW, lw=2.4 if hi else 1.3)
    for (i, j) in cells:
        x, y = xy(geom, i, j)
        ax.plot([x], [y], marker='o', ms=4, color=F.FLOW, mec='white', mew=0.6, zorder=8)


def setup_junction():
    """配置 2: 合流の周りの拡大(エッジ)と、理論の区間(縦断の模式)"""
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.72], width_ratios=[1.25, 1.0], hspace=0.32, wspace=0.12)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, :])

    # (a) 軸に沿う合流の拡大
    g = 'ax'
    junction_zoom(a, g, 35, 46, 9, 15)
    for d, lab in ((-1, 'J−1'), (0, 'J'), (1, 'J+1'), (2, 'J+2'), (6, 'J+6')):
        x, y = xy(g, mt.IT + d, mt.JM)
        if d >= 0 or d == -1:
            F.label(a, x, y - 0.32, lab, ha='center', va='top', fontsize=8)
    x, y = xy(g, mt.IT, mt.JM - 1)
    F.label(a, x + 0.55, y + 0.9, T('支川の最後のセル', 'last tributary cell'), ha='left', va='center')
    F.label(a, 34.2, 10.5, T('橙: 支川の最後のセルから本川へのエッジ(直交 1・斜め 2)',
                                      'orange: edges from the last tributary cell (1 orthogonal, 2 diagonal)'),
            ha='left', va='center')
    a.set_title(T('(a) 軸に沿う合流の周り(列 35〜46、行 9〜15)', '(a) Around the junction along the axes (columns 35–46, rows 9–15)'))

    # (b) 45° 回した合流の拡大
    g = 'rot'
    junction_zoom(b, g, 30, 41, 29, 40)
    for d, lab in ((-1, 'J−1'), (0, 'J'), (1, 'J+1'), (2, 'J+2')):
        x, y = xy(g, mt.KJ + d, mt.KJ + d)
        F.label(b, x - 0.45, y - 0.45, lab, ha='right', va='top', fontsize=8)
    F.label(b, 36.3, 100 - 34 + 0.5 + 1.3, T('支川の最後のセル', 'last tributary cell'), ha='left', va='center')
    b.set_title(T('(b) 45° 回した合流の周り(支川は本川に直交するエッジ 1 本で入る)',
                  '(b) Rotated junction (the tributary enters by one edge normal to the main channel)'), fontsize=9)

    # (c) 理論の区間(縦断の模式。本川に沿う)
    xs = np.arange(-2, 6)            # セルの番号(J = 0)
    ds = 1.0
    zb = -0.12 * xs
    h = np.where(xs <= 0, 1.0, 0.82) + 0.02 * (xs <= 0) * (-xs)
    eta = zb + h
    F.section(c, xs * ds, zb, eta, zmin=-1.2)
    c.add_patch(F.plt.Rectangle((-1.0, -0.62), 3.0, 2.2, fill=False, ec=F.TEXT, lw=1.0, ls=(0, (4, 3)), zorder=6))
    for d, lab in ((-1, 'J−1'), (0, 'J'), (1, 'J+1'), (2, 'J+2')):
        F.note(c, d, -1.05, lab, ha='center', va='bottom', color=F.TEXT, fontsize=9)
    F.dim(c, (-1.0, zb[1] + 0.02), (-1.0, eta[1] - 0.02), '$h_1$', offset=(-0.25, 0.0))
    F.dim(c, (2.0, zb[4] + 0.02), (2.0, eta[4] - 0.02), '$h_3$', offset=(0.25, 0.0))
    F.arrow(c, (-2.4, 0.55), (-1.6, 0.55), T('$q_1$(本川)', '$q_1$ (main)'), text_xy=(-2.0, 0.65))
    F.arrow(c, (3.0, 0.3), (3.8, 0.3), T('$q_3 = (Q_1 + Q_2)/B$', '$q_3 = (Q_1 + Q_2)/B$'), text_xy=(3.4, 0.4))
    F.arrow(c, (0.0, 1.85), (0.0, 1.15), T('$Q_2$(支川。本川の向きの運動量 0)', '$Q_2$ (tributary; no momentum along the main channel)'),
            text_xy=(0.0, 1.9))
    F.dim(c, (-1.0, -0.75), (2.0, -0.75), T('$L = 3\\,\\Delta s$(河床勾配と摩擦を台形で積分)',
                                           '$L = 3\\,\\Delta s$ (bed slope and friction by the trapezoidal rule)'))
    c.set_xlim(-2.6, 5.6)
    c.set_ylim(-1.2, 2.3)
    c.set_xticks([])
    c.set_yticks([])
    for s in ('left', 'bottom'):
        c.spines[s].set_visible(False)
    c.set_title(T('(c) 理論の区間: 合流の 2 セル下流 J+2 の計算の水深 $h_3$ から、J−1 の水深 $h_1$ を解く(本川に沿う縦断の模式)',
                  '(c) Control volume of the theory: solve the depth $h_1$ at J−1 from the computed depth $h_3$ at J+2 (sketch along the main channel)'))
    F.save(fig, 'setup_junction.webp')


# ---------------------------------------------------------------- 結果
def results():
    """6 つの組 × 3 つの流量比 × 岸の J−1 の水深・理論・位置 p(Check_tjunction.group と同じ計算)"""
    out = {}
    for pre, geom, lat in mt.GROUPS:
        dl, width = mt.spacing(geom)
        q3 = mt.QTOT / width
        for tag in ck.TAGS:
            q1, q2 = mt.CASES[tag]
            for bank in ('dry', 'wet'):
                d = os.path.join(HERE, 'result_%s%s_%s' % (pre, tag, bank))
                pr = [ck.probe(d, n) for n in range(1, 18)]
                h = [pr[n][0] for n in (5, 6, 7, 8)]
                hm, he = ck.theory(h, q1 / width, q3, dl)
                out[(pre, tag, bank)] = dict(h=h[0], hm=hm, he=he, p=(h[0] - he) / (hm - he),
                                             prof=[pr[n][0] for n in range(13)], trib=[pr[n][0] for n in range(13, 17)])
    return out


GROUP_NAME = {0: T('f_advection_lateral = 0', 'f_advection_lateral = 0'),
              1: T('f_advection_lateral = 1', 'f_advection_lateral = 1'),
              4: T('4 つの値の組み合わせ', 'four-value combination')}
TAG_NAME = {'m800': T('800・200', '800, 200'), 'm500': T('500・500', '500, 500'), 'm200': T('200・800', '200, 800')}


def result(res):
    """位置 p と、濡れた岸 − 乾いた岸"""
    fig, axs = F.figure(1, 3, width=11.0, height=4.1, gridspec_kw=dict(width_ratios=[1.0, 1.0, 1.0], wspace=0.28))
    for ax, geom in zip(axs[:2], ('ax', 'rot')):
        groups = [g for g in mt.GROUPS if g[1] == geom]
        for k, (pre, _, lat) in enumerate(groups):
            x0 = 4 * k
            if lat >= 1:
                lo, hi = (ck.P_BAND4 if lat == 4 else ck.P_BAND)[geom]
                ax.fill_between([x0 - 0.5, x0 + 2.5], lo, hi, color=F.BAND, lw=0, zorder=0,
                                label=T('判定 (6) の幅', 'band of check (6)') if k == 1 else None)
            for n, tag in enumerate(ck.TAGS):
                for bank, col, mk, dxo in (('dry', F.SERIES[0], 'o', -0.12), ('wet', F.SERIES[1], 's', 0.12)):
                    r = res[(pre, tag, bank)]
                    ax.plot([x0 + n + dxo], [r['p']], marker=mk, ms=6, color=col, ls='none', zorder=5,
                            label=(T('乾いた岸', 'dry banks') if bank == 'dry' else T('濡れた岸', 'wet banks'))
                            if (k == 0 and n == 0) else None)
            F.note(ax, x0 + 1, -0.47, ('lateral\n= %d' % lat) if lat < 4 else T('4 つの値の\n組み合わせ', 'four-value\ncombination'),
                   ha='center', va='top', color=F.TEXT)     # lateral は f_advection_lateral(長い名前は組の幅に収まらない)
        ax.axhline(0.0, color=F.THEORY, lw=0.9, ls=(0, (4, 3)))
        ax.axhline(1.0, color=F.THEORY, lw=0.9)
        F.note(ax, 10.4, 1.02, T('運動量の理論', 'momentum'), ha='right', va='bottom', color=F.TEXT)
        F.note(ax, 10.4, 0.02, T('損失なし', 'no loss'), ha='right', va='bottom', color=F.TEXT)
        ax.set_xticks([4 * k + n for k in range(3) for n in range(3)])
        ax.set_xticklabels(['800\n200', '500\n500', '200\n800'] * 3, fontsize=7)
        ax.set_xlim(-0.7, 10.7)
        ax.set_ylim(-0.25, 1.75)
        F.grid(ax, axis='y')
        ax.set_ylabel(T('位置 p = (h − h_E)/(h_M − h_E)', 'position p = (h − h_E)/(h_M − h_E)'))
        ax.set_title(T('(a) 軸に沿う合流', '(a) Junction along the axes') if geom == 'ax'
                     else T('(b) 45° 回した合流', '(b) Rotated junction'))
        ax.legend(loc='upper right', fontsize=7)
        ax.set_xlabel(T('本川・支川の流量 (m³/s)', 'main, tributary discharge (m³/s)'), labelpad=26)
    ax = axs[2]
    F.band(ax, -ck.TOL_WD, ck.TOL_WD, label=T('判定 (5) の幅 ±0.02 m', 'band of check (5) ±0.02 m'))
    for k, (pre, geom, lat) in enumerate(mt.GROUPS):
        col = F.SERIES[2 + [0, 1, 4].index(lat)]       # (a)(b) の乾いた岸・濡れた岸の色(0・1)の次から
        mk = 'o' if geom == 'ax' else '^'
        dwd = [res[(pre, t, 'wet')]['h'] - res[(pre, t, 'dry')]['h'] for t in ck.TAGS]
        ax.plot([0, 1, 2], dwd, marker=mk, ms=5, color=col, lw=1.0, ls='-' if geom == 'ax' else '--',
                label='%s、%s' % (T('軸', 'axes') if geom == 'ax' else T('45°', '45°'), GROUP_NAME[lat])
                if not F.EN else '%s, %s' % ('axes' if geom == 'ax' else '45°', GROUP_NAME[lat]))
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels(['800\n200', '500\n500', '200\n800'], fontsize=7)
    ax.set_xlim(-0.3, 2.3)
    ax.set_xlabel(T('本川・支川の流量 (m³/s)', 'main, tributary discharge (m³/s)'))
    ax.set_ylabel(T('濡れた岸 − 乾いた岸の J−1 の水深 (m)', 'wet − dry depth at J−1 (m)'))
    ax.set_title(T('(c) 岸の水膜による違い', '(c) Effect of the bank film'))
    F.grid(ax, axis='y')
    ax.legend(loc='upper left', fontsize=6.5)
    F.save(fig, 'result.webp')


def result_profile(res):
    """本川・支川が同じ流量(500・500)の、本川に沿う水深と理論"""
    fig, axs = F.figure(2, 3, width=11.0, height=6.4, sharey='row',
                        gridspec_kw=dict(hspace=0.45, wspace=0.08))
    for r, geom in enumerate(('ax', 'rot')):
        dl, width = mt.spacing(geom)
        q3 = mt.QTOT / width
        hn = (q3 * mt.RN / mt.S0 ** 0.5) ** 0.6
        groups = [g for g in mt.GROUPS if g[1] == geom]
        for c, (pre, _, lat) in enumerate(groups):
            ax = axs[r, c]
            x = np.arange(-6, 7)
            for bank, col, mk in (('dry', F.SERIES[0], 'o'), ('wet', F.SERIES[1], 's')):
                v = res[(pre, 'm500', bank)]
                ax.plot(x, v['prof'], color=col, lw=1.1, marker=mk, ms=3.5,
                        label=T('乾いた岸', 'dry banks') if bank == 'dry' else T('濡れた岸', 'wet banks'))
            v = res[(pre, 'm500', 'dry')]
            ax.plot([-1], [v['hm']], marker='_', ms=16, mew=2.0, color=F.THEORY, ls='none',
                    label=T('運動量の理論 h_M', 'momentum theory h_M'))
            ax.plot([-1], [v['he']], marker='_', ms=16, mew=1.0, color=F.THEORY, ls='none',
                    label=T('損失なしの理論 h_E', 'no-loss theory h_E'))
            ax.plot([-1, -1], [v['he'], v['hm']], color=F.THEORY, lw=0.8)
            ax.axhline(hn, color=F.THEORY, lw=0.8, ls=(0, (4, 3)),
                       label=T('合流の下流の等流水深', 'normal depth below the junction'))
            ax.axvline(0, color=F.GRID, lw=1.0, zorder=0)
            F.grid(ax)
            ax.set_xticks(x[::2])
            ax.set_title('%s、%s' % (T('軸に沿う合流', 'along the axes') if geom == 'ax' else T('45° 回した合流', 'rotated'),
                                     GROUP_NAME[lat]) if not F.EN else '%s: %s' % ('Along the axes' if geom == 'ax' else 'Rotated',
                                                                                    GROUP_NAME[lat]), fontsize=9)
            if c == 0:
                ax.set_ylabel(T('水深 (m)', 'depth (m)'))
            if r == 1 and c == 1:          # 3 つのパネルで共通(長いので中央に 1 つ)
                ax.set_xlabel(T('合流のセル J からのセルの数(本川。負が上流)', 'cells from the junction J (main channel; negative upstream)'))
    h, lab = axs[0, 0].get_legend_handles_labels()       # 凡例は図の上に 1 つ(どのパネルでも線が右上まで来るため)
    fig.legend(h, lab, loc='lower center', bbox_to_anchor=(0.5, 0.93), ncol=5, fontsize=8, frameon=False)
    F.save(fig, 'result_profile.webp')


if __name__ == '__main__':
    setup()
    setup_junction()
    if os.path.isdir(os.path.join(HERE, 'result_m500_dry')):
        res = results()
        result(res)
        result_profile(res)
    else:
        print('no result_*: run this after ./Run.sh to draw the result figures too')
