#!/usr/bin/env python3
"""test/wallpond の図: 河道の堤防・海岸堤防の仮想壁面の向こうの湛水と、壁の手前の河道の水位。

  python3 Fig.py        → figs/setup.webp・figs/setup_shapes.webp・figs/setup_nh.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力を作るスクリプト(make_wallpond.py)の形の関数と定数から描く(ファイルは書かない)。結果図は ./Run.sh の
結果(result_<ケース>/ の E0002・E0003・H0003)と、Run.sh が作る入力 d_<ケース>/(kind・z・h0)を読み、
検定(Check_wallpond.py)と同じ量(河道セルの水位の差の最大、池の水位、2 → 3 時間の変化、区間の中ほどの水深)を描く。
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
import make_wallpond as mw  # noqa: E402
from Check_wallpond import TOL_SAME, TOL_POND, TOL_STEADY, TOL_HN, NH_PAIRS, is_nh  # noqa: E402

POND = '#d9e9fb'          # 池(堤内地の湛水)
CHAN_KIND, LEVEE_KIND, LAND_KIND = 1, 2, 5


# ---------------------------------------------------------------- 配置図の部品
def kind_rgb(kind, pond=False):
    """種類の表(1 河道・2 解像した堤防・5 堤内地・0 領域の外)を色の画像にする"""
    from matplotlib.colors import to_rgb
    col = {0: 'white', CHAN_KIND: F.WATER, LEVEE_KIND: F.HIGH, LAND_KIND: POND if pond else F.GROUND}
    return np.array([[to_rgb(col[v]) for v in row] for row in kind])


def draw_plan(ax, kind, dx, pond=False, walls=True):
    """平面(北が上。x は西端から、y は南端から m)。仮想壁面は河道と堤内地の境の辺に太線で描く"""
    k = np.array(kind)
    ny, nx = k.shape
    ax.imshow(kind_rgb(kind, pond), extent=(0, nx * dx, 0, ny * dx), origin='upper', interpolation='nearest',
              zorder=1)
    if walls:
        segs = []
        for j in range(ny):
            for i in range(nx):
                if k[j, i] != CHAN_KIND:
                    continue
                x0, y0 = i * dx, (ny - 1 - j) * dx
                for di, dj, seg in ((1, 0, ((x0 + dx, y0), (x0 + dx, y0 + dx))), (-1, 0, ((x0, y0), (x0, y0 + dx))),
                                    (0, -1, ((x0, y0 + dx), (x0 + dx, y0 + dx))), (0, 1, ((x0, y0), (x0 + dx, y0)))):
                    ii, jj = i + di, j + dj
                    if 0 <= ii < nx and 0 <= jj < ny and k[jj, ii] == LAND_KIND:
                        segs.append(seg)
        for (a, b) in segs:
            ax.plot([a[0], b[0]], [a[1], b[1]], color=F.WALL, lw=1.6, solid_capstyle='butt', zorder=4)
    ax.set_aspect('equal')
    return nx, ny


def ends(ax, kind, dx, label_in=True, inflow_side='left'):
    """上流端(区間流入)と下流端(水位規定)のセルに印を付ける"""
    k = np.array(kind)
    ny, nx = k.shape
    jin = [j for j in range(ny) if k[j, 0] == CHAN_KIND]
    jout = [j for j in range(ny) if k[j, nx - 1] == CHAN_KIND]
    for j in jin:
        F.rect(ax, 0, (ny - 1 - j) * dx, dx, dx, 'none', ec=F.FLOW, lw=1.4, zorder=5)
    for j in jout:
        F.rect(ax, (nx - 1) * dx, (ny - 1 - j) * dx, dx, dx, 'none', ec=F.SERIES[1], lw=1.4, zorder=5)
    return jin, jout


def xsec(ax, cells, title):
    """横断の模式(高さは区間の中ほどの河床から m)。cells は (幅 m, 地盤, 水位 or None, 種類) の並び"""
    x = 0.0
    for (w, z, e, kd) in cells:
        if kd == 'out':
            F.rect(ax, x, -0.6, w, 12.2, 'white', ec=F.GRID, lw=0.0, hatch='////', zorder=1)
        else:
            ax.fill_between([x, x + w], -0.6, z, color=F.HIGH if kd == 'levee' else F.GROUND, lw=0, zorder=1)
            ax.plot([x, x + w], [z, z], color=F.GROUND_LINE, lw=0.9, zorder=3)
            if e is not None and e > z:
                ax.fill_between([x, x + w], z, e, color=F.WATER if kd == 'chan' else POND, lw=0, zorder=2)
                ax.plot([x, x + w], [e, e], color=F.WATER_LINE, lw=1.1, zorder=4)
        x += w
    xe = 0.0
    for n in range(len(cells) - 1):
        xe += cells[n][0]
        a, b = cells[n], cells[n + 1]
        if 'out' not in (a[3], b[3]) and a[1] != b[1]:
            ax.plot([xe, xe], [min(a[1], b[1]), max(a[1], b[1])], color=F.GROUND_LINE, lw=0.9, zorder=3)
    ax.set_xlim(0, x)
    ax.set_ylim(-0.6, 11.6)
    ax.set_xticks([])
    ax.set_yticks([0, 5, 10])
    ax.spines['bottom'].set_visible(False)
    ax.set_title(title, fontsize=9)
    return x


def wall(ax, x, top):
    ax.plot([x, x], [0.0, top], color=F.WALL, lw=2.4, solid_capstyle='butt', zorder=6)


# ---------------------------------------------------------------- 配置図
def setup():
    """配置 1: 格子に沿う直線の河道(ax2)の平面と、堤内地の表し方の違い(横断)"""
    fig = F.plt.figure(figsize=(11.0, 8.4))
    gs = fig.add_gridspec(3, 3, height_ratios=[1.1, 1.0, 1.0], hspace=0.5, wspace=0.16)
    a = fig.add_subplot(gs[0, :])

    kind, sal, nx, ny, L = mw.geom_axis(2, 'dry')
    draw_plan(a, kind, mw.DX)
    ends(a, kind, mw.DX)
    hn2 = mw.hn(1000.0 / 200.0)
    F.arrow(a, (-420, 500), (-30, 500))
    F.label(a, -440, 640, T('区間流入\n1,000 m³/s', 'segment inflow\n1,000 m³/s'), ha='left', va='bottom')
    F.arrow(a, (nx * mw.DX + 30, 500), (nx * mw.DX + 420, 500), color=F.SERIES[1])
    F.label(a, nx * mw.DX + 440, 640, T('水位規定\n(等流水深)', 'prescribed stage\n(normal depth)'), ha='right',
            va='bottom')
    F.note(a, 120, 950, T('太線: 仮想壁面(fn_bank。天端 = 河床 + 10 m で、越流しない)。白: 領域の外',
                          'thick lines: virtual walls (fn_bank; crest = bed + 10 m, never overtopped). White: outside'),
           ha='left', va='center', color=F.TEXT)
    F.label(a, 120, 760, T('堤内地: 幅 300 m、水平な地盤(区間の中ほどの河床 + 1 m)。wet の構成は水深 1.5 m の静かな池',
                           'landside: 300 m wide, level ground (mid-reach bed + 1 m); a still pond 1.5 m deep when wet'),
            ha='left', va='center')
    F.label(a, 120, 500, T('河道: 2 セル(幅 200 m)、n = 0.03', 'channel: 2 cells (200 m), n = 0.03'),
            ha='left', va='center')
    c0, c1 = 0.4 * nx * mw.DX, 0.6 * nx * mw.DX
    F.rect(a, c0, 400, c1 - c0, 200, 'none', ec=F.TEXT, lw=0.9, ls=(0, (3, 2)), zorder=5)
    F.label(a, (c0 + c1) / 2, 250, T('等流水深 %.2f m と比べる区間(40〜60 %%)' % hn2,
                                     'window compared with the normal depth %.2f m (40–60 %%)' % hn2),
            ha='center', va='center')
    a.set_xlim(-470, nx * mw.DX + 470)
    a.set_ylim(-20, ny * mw.DX + 20)
    a.set_yticks([0, 500, 1000])
    a.set_ylabel('y (m)')
    a.set_xlabel(T('x (m)  ― 勾配 1/1000 で西(左)が高い。Δx = Δy = 100 m、長さ 4 km、3 時間',
                   'x (m)  ― slope 1/1000, higher in the west (left); Δx = Δy = 100 m, 4 km long, 3 hours'))
    a.set_title(T('(a) 格子に沿う直線の河道 ax2 の平面(北が上)。青枠: 区間流入のセル、橙枠: 水位規定のセル',
                  '(a) Plan of the straight channel ax2 along the grid (north up). Blue: inflow cells, orange: stage cells'))

    # (b)〜(g) 横断の模式(区間の中ほど。高さは河床から)
    zl = 1.0
    pond = zl + mw.HP
    h2, h1 = hn2, mw.hn(1000.0 / 80.0)
    land = lambda e=None: (100.0, zl, e, 'land')   # noqa: E731
    chan = lambda e: (100.0, 0.0, e, 'chan')       # noqa: E731
    out = (100.0, 0.0, None, 'out')
    lev = (100.0, mw.CREST, None, 'levee')
    panels = [
        (T('(b) mask: 堤内地を計算しない', '(b) mask: landside not computed'),
         [out] * 3 + [chan(h2)] * 2 + [out] * 3, [], None),
        (T('(c) dry: 仮想壁面 + 乾いた堤内地', '(c) dry: virtual walls + dry landside'),
         [land()] * 3 + [chan(h2)] * 2 + [land()] * 3, [300, 500], mw.CREST),
        (T('(d) wet: 仮想壁面 + 湛水', '(d) wet: virtual walls + pond'),
         [land(pond)] * 3 + [chan(h2)] * 2 + [land(pond)] * 3, [300, 500], mw.CREST),
        (T('(e) levee: 解像した堤防 + 湛水', '(e) levee: resolved levee + pond'),
         [land(pond)] * 3 + [lev] + [chan(h2)] * 2 + [lev] + [land(pond)] * 3, [], None),
        (T('(f) ax1: 1 セルのサブグリッド河道', '(f) ax1: one-cell subgrid channel'),
         [land(pond)] * 3 + [chan(h1)] + [land(pond)] * 3, [300, 400], mw.CREST),
        (T('(g) ax2_sdry・ax2_swet: 海岸堤防', '(g) ax2_sdry, ax2_swet: seawalls'),
         [land(pond)] * 3 + [chan(h2)] * 2 + [land(pond)] * 3, [300, 500], 11.6),
    ]
    for n, (title, cells, walls, top) in enumerate(panels):
        ax = fig.add_subplot(gs[1 + n // 3, n % 3])
        width = xsec(ax, cells, title)
        for xw in walls:
            wall(ax, xw, top)
        if n % 3 == 0:
            ax.set_ylabel(T('河床からの高さ (m)', 'height above the bed (m)'))
        if n == 0:
            for xo in (150, 650):
                F.label(ax, xo, 6.0, T('領域の外', 'outside'), ha='center', va='center')
            F.dim(ax, (400, 0.0), (400, h2), '', ha='center')
            F.label(ax, 400, h2 + 0.5, 'h_n = %.2f m' % h2, ha='center', va='bottom')
        if n == 1:
            F.label(ax, 400, 10.5, T('仮想壁面(河床 + 10 m)', 'virtual walls (bed + 10 m)'), ha='center',
                    va='center')
            F.note(ax, 150, zl + 0.3, T('地盤 +1 m', 'ground +1 m'), ha='center', va='bottom', color=F.TEXT)
        if n == 2:
            F.note(ax, 150, pond + 0.3, T('池 1.5 m', 'pond 1.5 m'), ha='center', va='bottom', color=F.TEXT)
            F.note(ax, 400, h2 + 0.3, '%.2f m' % h2, ha='center', va='bottom', color=F.TEXT)
        if n == 3:
            F.note(ax, 350, mw.CREST + 0.3, T('堤防のセル(+10 m)', 'levee cells (+10 m)'), ha='center',
                   va='bottom', color=F.TEXT)
        if n == 4:
            F.label(ax, 560, 6.6, T('幅 80 m(fn_width)\nh_n = %.2f m' % h1, 'width 80 m (fn_width)\nh_n = %.2f m' % h1),
                    ha='center', va='bottom')
            F.note(ax, 150, pond + 0.3, T('dry・wet', 'dry, wet'), ha='center', va='bottom', color=F.TEXT)
        if n == 5:
            F.label(ax, 400, 10.4, T('海岸堤防の天端 35 m(河床 + 17 m)', 'seawall crest 35 m (bed + 17 m)'),
                    ha='center', va='center')
            F.label(ax, 400, 5.2, T('海側マスクの帯\n(fn_seaside)', 'sea-side strip\n(fn_seaside)'), ha='center',
                    va='center')
            F.note(ax, 150, pond + 0.3, T('sdry は乾く', 'dry in sdry'), ha='center', va='bottom', color=F.TEXT)
    F.save(fig, 'setup.webp')


def step_zoom(ax, kind, dx, i0, j0, n, title, face, donor, arrows):
    """平面の一部(列 i0〜、行 j0〜 の n × n セル)を拡大し、面と、面の線の上流の隣(壁の向こう)を示す"""
    k = np.array(kind)
    sub = k[j0:j0 + n, i0:i0 + n]
    draw_plan(ax, sub.tolist(), 1.0, pond=True)
    F.cellgrid(ax, 0, n, 0, n, color='white', lw=0.6)
    for (p0, p1) in arrows:
        F.arrow(ax, p0, p1, lw=1.4)
    (fx0, fy0), (fx1, fy1) = face
    ax.annotate('', xy=(fx1, fy1), xytext=(fx0, fy0),
                arrowprops=dict(arrowstyle='-|>', color=F.SERIES[1], lw=2.4, mutation_scale=14, shrinkA=0, shrinkB=0),
                zorder=8)
    dx_, dy_ = donor
    ax.plot([dx_], [dy_], marker='o', ms=11, mfc='none', mec=F.SERIES[1], mew=1.8, zorder=8)
    ax.plot([dx_], [dy_], marker='x', ms=7, color=F.WALL, mew=1.6, zorder=9)
    ax.set_xlim(0, n)
    ax.set_ylim(0, n)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ('left', 'bottom'):
        ax.spines[s].set_visible(False)
    ax.set_title(title, fontsize=9)


def setup_shapes():
    """配置 2: 斜めの河道 dg1(45° の 1 セルの階段)と ob2(26.6° の太らせた帯)の平面と、段の拡大"""
    fig = F.plt.figure(figsize=(11.0, 9.6))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.45, 1.0], height_ratios=[1.0, 0.92], hspace=0.46, wspace=0.10)
    a = fig.add_subplot(gs[0, 0])
    c = fig.add_subplot(gs[0, 1])
    b = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])
    nz = 5

    kd, _, nxd, nyd, Ld = mw.geom_diag('dry')
    draw_plan(a, kd, mw.DX)
    ends(a, kd, mw.DX)
    a.set_title(T('(a) dg1: 45° の直線を 4 連結の 1 セルの階段で\n表す河道(300 m³/s)',
                  '(a) dg1: 45° channel as a four-connected\none-cell staircase (300 m³/s)'))
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    i0, j0 = 12, 20
    F.rect(a, i0 * mw.DX, (nyd - j0 - nz) * mw.DX, nz * mw.DX, nz * mw.DX, 'none', ec=F.TEXT, lw=1.0,
           ls=(0, (3, 2)), zorder=6)
    F.note(a, (i0 + nz + 0.4) * mw.DX, (nyd - j0 - 0.5) * mw.DX, T('(c) の拡大', 'zoom (c)'), ha='left', va='top',
           color=F.TEXT)
    F.label(a, (nxd + 3) * mw.DX, (nyd - 2) * mw.DX,
            T('太線: 仮想壁面(fn_bank)\n青枠: 区間流入のセル\n橙枠: 水位規定のセル\n灰: 堤内地(幅 300 m)\n'
              '構成 o4・o3l0・o0・s1 で\ndry・wet を回す',
              'thick lines: virtual walls (fn_bank)\nblue: inflow cells\norange: stage cells\n'
              'grey: landside (300 m wide)\nrun dry and wet with\nconfigurations o4, o3l0, o0, s1'),
            ha='left', va='top')
    a.set_xlim(0, (nxd + 30) * mw.DX)
    a.set_ylim(0, nyd * mw.DX)
    a.set_xticks(np.arange(0, nxd * mw.DX + 1, 1000))
    a.spines['bottom'].set_bounds(0, nxd * mw.DX)

    ko, _, nxo, nyo, Lo = mw.geom_oblique('dry')
    draw_plan(b, ko, mw.DX)
    ends(b, ko, mw.DX)
    b.set_title(T('(b) ob2: 26.6° の幅 200 m の河道を、段で 2 行を共有するように\n太らせた帯で表す(1,000 m³/s。構成 o4)',
                  '(b) ob2: 26.6° channel 200 m wide as a band that shares\n2 rows at each step (1,000 m³/s; configuration o4)'))
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    io, jo = 16, 13
    F.rect(b, io * mw.DX, (nyo - jo - nz) * mw.DX, nz * mw.DX, nz * mw.DX, 'none', ec=F.TEXT, lw=1.0,
           ls=(0, (3, 2)), zorder=6)
    F.note(b, (io + nz + 0.4) * mw.DX, (nyo - jo - nz - 0.3) * mw.DX, T('(d) の拡大', 'zoom (d)'), ha='left',
           va='top', color=F.TEXT)

    yc = lambda j: nz - 1 - j + 0.5    # noqa: E731
    # (c) dg1 の段: 東向きの面の、線の上流の隣は壁の向こうの堤内地
    sub = np.array(kd)[j0:j0 + nz, i0:i0 + nz]
    chan_cells = [(i, j) for j in range(nz) for i in range(nz) if sub[j, i] == CHAN_KIND]
    pi, pj = [(i, j) for (i, j) in chan_cells
              if (i + 1, j) in chan_cells and (i, j - 1) in chan_cells and 0 < i < nz - 2][0]
    step_zoom(c, kd, mw.DX, i0, j0, nz,
              T('(c) dg1 の段: 東向きの面(橙の矢印)の風上の\n供給元を選ぶとき、面の線の上流の隣(○×)は\n'
                '壁の向こう。池で濡れていても乾いたと数える',
                '(c) dg1 step: in choosing the upwind donor\nof the east face (orange), the upstream\n'
                'neighbour on its line (○×) is behind the wall\nand counts as dry even under the pond'),
              ((pi + 0.5, yc(pj)), (pi + 1.5, yc(pj))), (pi - 0.5, yc(pj)),
              [((pi + 0.5, yc(pj - 1) + 0.35), (pi + 0.5, yc(pj) + 0.2))])
    # (d) ob2 の段: 北の縁の河道のセルで、西の隣が堤内地のもの
    sub = np.array(ko)[jo:jo + nz, io:io + nz]
    draw = [(i, j) for j in range(nz) for i in range(nz) if sub[j, i] == CHAN_KIND]
    qi, qj = sorted((i, j) for (i, j) in draw if 0 < i < nz - 1 and sub[j, i - 1] == LAND_KIND)[0]
    step_zoom(d, ko, mw.DX, io, jo, nz,
              T('(d) ob2 の段: 南から側方面を横切って入る水を\n「合流」と数えるかを、面の線の上流の隣(○×)\n'
                'の水深で決めるとき、壁の向こうは水深 0 と数える',
                '(d) ob2 step: the lateral-face rule decides\nwhether water entering from the south is a\n'
                'merge from the depth of the upstream neighbour\non the line (○×); a walled one counts as 0'),
              ((qi + 0.5, yc(qj)), (qi + 1.5, yc(qj))), (qi - 0.5, yc(qj)),
              [((qi + 0.5, yc(qj) - 1.2), (qi + 0.5, yc(qj) - 0.25))])
    F.note(d, nz / 2, -0.25, T('淡い水色: wet の構成の池(水深 1.5 m)。濃い水色: 河道',
                               'pale blue: the pond in the wet runs (1.5 m deep); blue: channel'),
           ha='center', va='top', color=F.TEXT)
    F.save(fig, 'setup_shapes.webp')


def setup_nh():
    """配置 3: 非静水圧補正の短い波の構成 nh(Δx = 1 m の帯と両側の陸。帯は河道か海側マスク)"""
    fig = F.plt.figure(figsize=(11.0, 6.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.0], width_ratios=[1.5, 1.0], hspace=0.62, wspace=0.22)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    dx = mw.NH_DX
    kind, nx, ny = mw.geom_nh()
    j0 = 1 + mw.NH_NFP
    ys0, ys1 = (ny - j0 - mw.NH_NCH) * dx, (ny - j0) * dx       # 帯の南端・北端(m)

    # (a) 平面
    draw_plan(a, kind, dx, pond=True)
    a.plot([mw.NH_X0, mw.NH_X0], [ys0, ys1], color=F.TEXT, lw=1.0, ls=(0, (3, 2)), zorder=6)
    a.plot([mw.NH_X0, mw.NH_X0], [ys1, ys1 + 1.2], color=F.TEXT, lw=0.8, zorder=6)
    F.label(a, mw.NH_X0 + 0.5, ys1 + 1.2, T('山の中心 x = %.0f m' % mw.NH_X0, 'centre of the hump x = %.0f m' % mw.NH_X0),
            ha='left', va='center')
    F.label(a, 30.0, (ys0 + ys1) / 2, T('帯 2 セル: dry・wet は河道(仮想壁面 fn_bank)、sdry・swet は海側マスク(海岸堤防 seawall0)',
                                        'strip of 2 cells: a channel in dry, wet (virtual walls fn_bank); '
                                        'sea-side cells in sdry, swet (seawalls seawall0)'),
            ha='center', va='center')
    F.label(a, 36.0, ys1 + 2.6, T('陸 5 セル: wet・swet は水深 %.1f m の池、dry・sdry は乾いている' % mw.NH_HP,
                                  'land of 5 cells: a pond %.1f m deep in wet, swet; dry in dry, sdry' % mw.NH_HP),
            ha='center', va='center')
    F.label(a, 30.0, ys0 - 2.5, T('太線: 壁(天端 %.0f m で越流しない)。枠は閉じた壁(境界条件を置かない)。白: 領域の外'
                                  % mw.NH_CREST,
                                  'thick lines: walls (crest %.0f m, never overtopped). The frame is closed (no boundary '
                                  'conditions). White: outside' % mw.NH_CREST),
            ha='center', va='center')
    a.set_xlim(0, nx * dx)
    a.set_ylim(0, ny * dx)
    a.set_yticks([0, 7, 14])
    a.set_ylabel('y (m)')
    a.set_xlabel(T('x (m)  ― Δx = Δy = %.0f m、地盤はどこも 0 m、粗度 %.2f、Δt = %.2f s、%.0f 秒'
                   % (dx, mw.NH_RN, mw.NH_DT, mw.NH_TT),
                   'x (m)  ― Δx = Δy = %.0f m, ground 0 m everywhere, n = %.2f, Δt = %.2f s, %.0f s'
                   % (dx, mw.NH_RN, mw.NH_DT, mw.NH_TT)))
    a.set_title(T('(a) 非静水圧補正(f_nonhydrostatic = 1)の短い波の構成 nh の平面(北が上)',
                  '(a) Plan of the short-wave configuration nh with the non-hydrostatic correction '
                  '(f_nonhydrostatic = 1; north up)'))

    # (b) 帯の初めの水位(縦断)
    xc = (np.arange(nx) + 0.5) * dx
    h0 = np.array([mw.nh_depth(x) for x in xc])
    F.section(b, xc, np.zeros(nx), eta=h0, zmin=-0.3)
    b.plot([0, nx * dx], [mw.NH_HP, mw.NH_HP], color=F.WATER_LINE, lw=1.0, ls=(0, (4, 2)), zorder=5)
    F.label(b, 48.0, mw.NH_HP - 0.08, T('池の水位 %.1f m(wet・swet)' % mw.NH_HP, 'pond level %.1f m (wet, swet)' % mw.NH_HP),
            ha='center', va='top')
    F.dim(b, (mw.NH_X0 + 4.0, mw.NH_H), (mw.NH_X0 + 4.0, mw.NH_H + mw.NH_A), '', ha='center')
    F.label(b, mw.NH_X0 + 5.0, mw.NH_H + mw.NH_A / 2, T('山 %.1f m\n(幅 %.0f m のガウス形)' % (mw.NH_A, mw.NH_W),
                                                       'hump %.1f m\n(Gaussian, width %.0f m)' % (mw.NH_A, mw.NH_W)),
            ha='left', va='center')
    F.dim(b, (30.0, 0.0), (30.0, mw.NH_H), T('水深 %.0f m' % mw.NH_H, 'depth %.0f m' % mw.NH_H), offset=(0.0, 0.25))
    b.set_xlim(0, nx * dx)
    b.set_ylim(-0.3, 1.6)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('高さ (m)', 'elevation (m)'))
    b.set_title(T('(b) 帯の初めの水位(縦断)。枠の閉じた水路を\n山が 2 つに分かれて往復する',
                  '(b) Initial level along the strip. The hump splits into two\nwaves that run up and down the closed strip'),
                fontsize=9)

    # (c) 横断(山の中心。北が左)
    yc = (np.arange(ny - 2) + 0.5) * dx
    kc = [kind[j][0] for j in range(1, ny - 1)]
    eta = np.array([mw.nh_depth(mw.NH_X0) if k_ == CHAN_KIND else mw.NH_HP for k_ in kc])
    F.section(c, yc, np.zeros(ny - 2), eta=eta, zmin=-0.3)
    for yw in (mw.NH_NFP * dx, (mw.NH_NFP + mw.NH_NCH) * dx):
        c.plot([yw, yw], [0.0, 1.85], color=F.WALL, lw=2.4, solid_capstyle='butt', zorder=6)
    F.label(c, 7.6, 1.7, T('壁(天端 %.0f m は図の上の外)' % mw.NH_CREST, 'walls (crest %.0f m, above the frame)' % mw.NH_CREST),
            ha='left', va='center')
    F.note(c, 2.5, mw.NH_HP + 0.06, T('池 %.1f m' % mw.NH_HP, 'pond %.1f m' % mw.NH_HP), ha='center', va='bottom',
           color=F.TEXT)
    F.note(c, (mw.NH_NFP + 1.0) * dx, mw.NH_H + mw.NH_A + 0.06, T('帯', 'strip'), ha='center', va='bottom',
           color=F.TEXT)
    c.set_xlim(0, (ny - 2) * dx)
    c.set_ylim(-0.3, 1.9)
    c.set_xticks([0, 5, 7, 12])
    c.set_xlabel(T('北端からの距離 (m)', 'distance from the north end (m)'))
    c.set_ylabel(T('高さ (m)', 'elevation (m)'))
    c.set_title(T('(c) 横断(x = %.0f m。wet・swet)' % mw.NH_X0, '(c) Cross-section (x = %.0f m; wet, swet)' % mw.NH_X0),
                fontsize=9)
    F.save(fig, 'setup_nh.webp')


# ---------------------------------------------------------------- 結果図
def rgrid(name, f):
    return np.loadtxt(os.path.join(HERE, 'result_%s' % name, f), ndmin=2)


def dgrid(name, f):
    return np.loadtxt(os.path.join(HERE, 'd_%s' % name, f), ndmin=2)


def chan_levels(name):
    """河道セルの水位(3 時間)を、行の順(北から)・列の順に並べた配列(Check_wallpond.chan_levels と同じ並び)"""
    kind = dgrid(name, 'kind.txt').astype(int)
    return rgrid(name, 'E0003.txt')[kind == CHAN_KIND]


def results():
    """判定 1〜5 の量(m)"""
    names = [c[0] for c in mw.CASES]
    pairs = [('ax2_dry', 'ax2_wet'), ('ax1_dry', 'ax1_wet')] + \
            [('dg1_%s_dry' % o, 'dg1_%s_wet' % o) for o in mw.OPTS] + \
            [('ax2_sdry', 'ax2_swet'), ('dg1_o4_sdry', 'dg1_o4_swet'), ('ob2_dry', 'ob2_wet')] + NH_PAIRS
    same = [(wet, dry, np.max(np.abs(chan_levels(wet) - chan_levels(dry)))) for dry, wet in pairs]
    same += [(o, 'ax2_dry', np.max(np.abs(chan_levels(o) - chan_levels('ax2_dry'))))
             for o in ('ax2_mask', 'ax2_levee', 'ax2_sdry')]
    pond = []
    for n in names:
        if not (n.endswith('wet') or n.endswith('_levee')):
            continue
        kind = dgrid(n, 'kind.txt').astype(int)
        e3, e2 = rgrid(n, 'E0003.txt'), rgrid(n, 'E0002.txt')
        lev0 = dgrid(n, 'z.txt') + dgrid(n, 'h0.txt')
        p = kind == LAND_KIND
        pond.append((n, np.max(np.abs(e3[p] - lev0[p])), np.max(np.abs(e3[p] - e2[p]))))
    steady = []
    for n in names:
        if is_nh(n):
            continue
        kind = dgrid(n, 'kind.txt').astype(int)
        c = kind == CHAN_KIND
        steady.append((n, np.max(np.abs(rgrid(n, 'E0003.txt')[c] - rgrid(n, 'E0002.txt')[c]))))
    return same, pond, steady


def result():
    same, pond, steady = results()
    fig = F.plt.figure(figsize=(11.0, 12.0))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.15, 1.0, 0.75], width_ratios=[1.0, 1.0], hspace=0.46, wspace=0.42)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])
    e = fig.add_subplot(gs[2, 0])
    f = fig.add_subplot(gs[2, 1])

    def dots(ax, labels, vals, tol, title, xlabel, series=None):
        y = np.arange(len(labels))[::-1]
        F.band(ax, 0.0, tol * 1000, axis='x')
        ax.axvline(tol * 1000, color=F.TEXT2, lw=0.8)
        if series is None:
            ax.plot(np.array(vals) * 1000, y, 'o', ms=5, color=F.SERIES[0], ls='none', zorder=5)
        else:
            for k, (vv, lab, mk) in enumerate(series):
                ax.plot(np.array(vv) * 1000, y, mk, ms=5, color=F.SERIES[k], mfc=F.SERIES[k] if mk == 'o' else 'white',
                        ls='none', zorder=5, label=lab)
        ax.set_yticks(y)
        ax.set_yticklabels(labels, fontsize=7.5)
        ax.set_xlim(-0.05 * tol * 1000, tol * 1000 * 1.25)
        ax.set_ylim(-0.7, len(labels) - 0.3)
        ax.set_xlabel(xlabel)
        ax.set_title(title, fontsize=9)
        F.grid(ax, axis='x')

    # (a) 判定 1・2: 河道セルの水位の差の最大
    dots(a, ['%s − %s' % (w, d_) for w, d_, v in same], [v for w, d_, v in same], TOL_SAME,
         T('(a) 判定 1・2: 河道セルの水位の差の最大\n(灰の帯: 許容 %.0f mm)' % (TOL_SAME * 1000),
           '(a) Items 1, 2: largest difference in channel level\n(grey band: tolerance %.0f mm)' % (TOL_SAME * 1000)),
         T('差 (mm)', 'difference (mm)'))
    a.axhline(2.5, color=F.GRID, lw=0.8)
    F.note(a, TOL_SAME * 1000 * 1.22, 1.0, T('判定 2', 'item 2'), ha='right', va='center', color=F.TEXT)
    F.note(a, TOL_SAME * 1000 * 1.22, (len(same) + 2) / 2, T('判定 1', 'item 1'), ha='right', va='center', color=F.TEXT)

    # (b) 判定 3: 池の水位
    dots(b, [n for n, v0, v1 in pond], None, TOL_POND,
         T('(b) 判定 3: 池の水位の変化(灰の帯: 許容 %.0f mm)' % (TOL_POND * 1000),
           '(b) Item 3: change of the pond level (grey band: %.0f mm)' % (TOL_POND * 1000)),
         T('池のセルの最大 (mm)', 'largest over the pond cells (mm)'),
         series=[([v0 for n, v0, v1 in pond], T('初めの水位(地盤 + 池の水深)との差', 'difference from the initial level '
                                                '(ground + pond depth)'), 'o'),
                 ([v1 for n, v0, v1 in pond], T('2 → 3 回目の出力の変化', 'change from the 2nd to the 3rd output'), 's')])
    b.legend(loc='lower right', fontsize=7)

    # (c) 判定 4: 定常
    dots(c, [n for n, v in steady], [v for n, v in steady], TOL_STEADY,
         T('(c) 判定 4: 河道の水位の 2 → 3 時間の変化の最大\n(灰の帯: 許容 %.0f mm)' % (TOL_STEADY * 1000),
           '(c) Item 4: largest change in channel level from 2 to 3 hours\n(grey band: tolerance %.0f mm)'
           % (TOL_STEADY * 1000)),
         T('変化 (mm)', 'change (mm)'))
    c.tick_params(axis='y', labelsize=6.5)

    # (d) 判定 5: 水深の縦断と等流水深
    for k, (dry, wet) in enumerate((('ax2_dry', 'ax2_wet'), ('ax1_dry', 'ax1_wet'))):
        inf = {}
        for line in open(os.path.join(HERE, 'd_%s' % dry, 'info.txt')):
            key, v = line.split()
            inf[key] = v
        hn = mw.hn(float(inf['q']) / float(inf['chan_w']))
        for n, ls, lw in ((dry, '-', 1.8), (wet, (0, (4, 2)), 1.0)):
            kind = dgrid(n, 'kind.txt').astype(int)
            dep = rgrid(n, 'E0003.txt') - dgrid(n, 'z.txt')
            m = np.ma.masked_where(kind != CHAN_KIND, dep).mean(axis=0)
            x = (np.arange(kind.shape[1]) + 0.5) * mw.DX
            lab = {'ax2_dry': T('ax2(乾いた堤内地)', 'ax2 (dry landside)'), 'ax2_wet': T('ax2(湛水)', 'ax2 (pond)'),
                   'ax1_dry': T('ax1(乾いた堤内地)', 'ax1 (dry landside)'), 'ax1_wet': T('ax1(湛水)', 'ax1 (pond)')}[n]
            d.plot(x, m / hn, color=F.SERIES[k], ls=ls, lw=lw, label=lab)
    nx = int(4000 / mw.DX)
    F.band(d, 1 - TOL_HN, 1 + TOL_HN)
    d.axvspan(0.4 * nx * mw.DX, 0.6 * nx * mw.DX, color=F.WINDOW, lw=0, zorder=0.5)   # 判定する区間(帯の上に塗る)
    d.set_xlim(0, nx * mw.DX)
    d.set_ylim(0.96, 1.04)
    d.set_xlabel(T('x (m)', 'x (m)'))
    d.set_ylabel(T('水深 / 等流水深', 'depth / normal depth'))
    d.set_title(T('(d) 判定 5: 河道の水深(列の平均)/ マニングの等流水深\n(灰の帯 ±1 %。黄の区間 40〜60 % の平均で判定)',
                  '(d) Item 5: channel depth (column mean) / Manning normal depth\n(grey band ±1 %; judged on the mean '
                  'over the yellow 40–60 %)'), fontsize=9)
    F.grid(d)
    d.legend(loc='lower left', fontsize=7, ncol=2)

    # (e)・(f) nh: 帯の水位の縦断と池の水位(非静水圧補正の射影が壁を越えない)
    kind = dgrid('nh_sdry', 'kind.txt').astype(int)
    xc = (np.arange(kind.shape[1]) + 0.5) * mw.NH_DX
    strip = kind == CHAN_KIND
    rows = np.where(strip.any(axis=1))[0]
    for k, n in enumerate((1, 2, 3)):
        for case, ls, lw, col in (('nh_sdry', '-', 1.8, F.SERIES[k]), ('nh_swet', (0, (3, 2)), 0.9, F.THEORY)):
            ev = rgrid(case, 'E%04d.txt' % n)[rows, :].mean(axis=0)
            lab = (T('%.0f 秒(sdry: 乾いた陸)' % (n * mw.NH_DT_FILE), '%.0f s (sdry: dry land)' % (n * mw.NH_DT_FILE))
                   if case == 'nh_sdry' else (T('swet(池)', 'swet (pond)') if n == 3 else None))
            e.plot(xc, ev, color=col, ls=ls, lw=lw, label=lab)
    e.axhline(mw.NH_H, color=F.GRID, lw=0.8, zorder=0)
    e.set_xlim(0, kind.shape[1] * mw.NH_DX)
    e.set_ylim(0.965, 1.17)   # 上に凡例の場所を空ける
    e.set_xlabel('x (m)')
    e.set_ylabel(T('帯の水位 (m)', 'strip level (m)'))
    e.set_title(T('(e) nh(海岸堤防): 帯の水位(2 行の平均)。破線の池の構成 swet が\n実線の乾いた陸の構成 sdry に重なる',
                  '(e) nh (seawalls): strip level (mean of the 2 rows). The pond run swet\n(dashed) lies on the dry-land run '
                  'sdry (solid)'), fontsize=9)
    F.grid(e)
    e.legend(loc='upper right', fontsize=7, ncol=2)
    land = kind == LAND_KIND
    north = [j for j in range(kind.shape[0]) if land[j].any() and j < rows.min()]
    F.band(f, (mw.NH_HP - TOL_POND) * 1000, (mw.NH_HP + TOL_POND) * 1000)
    for k, case in enumerate(('nh_wet', 'nh_swet')):
        ev = rgrid(case, 'E0003.txt')[north, :].mean(axis=0)
        lab = {'nh_wet': T('nh_wet(仮想壁面)', 'nh_wet (virtual walls)'),
               'nh_swet': T('nh_swet(海岸堤防)', 'nh_swet (seawalls)')}[case]
        f.plot(xc, ev * 1000, color=F.SERIES[k], lw=1.8 if k == 0 else 1.0, ls='-' if k == 0 else (0, (4, 2)), label=lab)
    f.set_xlim(0, kind.shape[1] * mw.NH_DX)
    f.set_ylim((mw.NH_HP - 1.5 * TOL_POND) * 1000, (mw.NH_HP + 1.5 * TOL_POND) * 1000)
    f.set_xlabel('x (m)')
    f.set_ylabel(T('池の水位 (mm)', 'pond level (mm)'))
    f.set_title(T('(f) nh: 池の水位(%.0f 秒。北側の陸の 5 行の平均)\n灰の帯: 判定 3 の許容 ±%.0f mm'
                  % (mw.NH_TT, TOL_POND * 1000),
                  '(f) nh: pond level (%.0f s; mean of the 5 northern land rows)\ngrey band: tolerance of item 3, ±%.0f mm'
                  % (mw.NH_TT, TOL_POND * 1000)), fontsize=9)
    F.grid(f)
    f.legend(loc='upper right', fontsize=7)
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    setup_shapes()
    setup_nh()
    if all(os.path.exists(os.path.join(HERE, 'result_%s' % c[0], 'E0003.txt')) for c in mw.CASES):
        result()
