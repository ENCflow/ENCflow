#!/usr/bin/env python3
"""test/drifters の図: 漂流物の行き先の確率(fn_drifters)。

  python3 Fig.py        → figs/setup.svg(配置)・figs/result.svg(理論との比べ)・figs/result_map.webp(地図)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の条件(make_drifters.py)から描く。結果図は ./Run.sh の結果(result_<構成>/)を、検定
(Check_drifters.py)と同じ関数で読む。
"""
import math
import os
import sys

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_drifters as M  # noqa: E402
import Check_drifters as C  # noqa: E402

A, B, G3 = F.SERIES[0], F.SERIES[1], F.SERIES[2]
SEQ = LinearSegmentedColormap.from_list('seq', ['#f4f8fe', '#b6d5f8', '#6faaf0', '#257de0', '#14509b', '#0a2b57'])


def panel(ax, title, xlabel, ylabel):
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    F.grid(ax)


def ring(ax, center, r, **kw):
    q = np.linspace(0, 2 * math.pi, 181)
    ax.plot(center[0] + r * np.cos(q), center[1] + r * np.sin(q), **kw)


# ---------------------------------------------------------------------
# 配置図
# ---------------------------------------------------------------------
def setup():
    fig, ax = F.figure(2, 3, width=12.0, height=7.0)

    # (a) 一様流の円い雲
    a, c = ax[0, 0], M.CLOUD
    ang, t = math.radians(c['deg']), 80.0
    sig = math.sqrt(c['sig'] ** 2 + 2.0 * C.chan_k() * t)
    p0 = ((c['i0'] - 0.5) * c['dx'], (c['ny'] - c['j0'] + 0.5) * c['dy'])
    p1 = (p0[0] + c['u'] * t * math.cos(ang), p0[1] + c['u'] * t * math.sin(ang))
    ring(a, p0, 2 * c['sig'], color=F.TEXT2, lw=1.2)
    ring(a, p1, 2 * sig, color=A, lw=1.4)
    F.arrow(a, p0, p1)
    F.note(a, p0[0] - 60, p0[1] - 75, T('灰色: 初めの雲(2σ)\n矢印: 流れの向き(22.5°)\n青: 80 秒後の理論(2σ)',
                                        'gray: initial cloud (2σ)\narrow: flow (22.5°)\nblue: theory after 80 s (2σ)'), ha='left', va='top')
    a.set_xlim(385, 660)
    a.set_ylim(210, 500)
    a.set_aspect('equal')
    a.set_title(T('(a) cloud: 一様流(水深 2 m、流速 1 m/s)', '(a) cloud: uniform flow (2 m deep, 1 m/s)'))
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')

    # (b) 静かな池の、出発点を通る東西の断面
    a, c = ax[0, 1], M.POOL
    h = M.pool_depth()[c['start'][1] - 1]
    x = np.arange(c['nx'] + 1) * c['dx']
    z = -np.array(h)
    a.fill_between(np.repeat(x, 2)[1:-1], np.repeat(z, 2), 0.0, color=F.WATER, lw=0, zorder=1)
    a.fill_between(np.repeat(x, 2)[1:-1], np.repeat(z, 2), -4.2, color=F.GROUND, lw=0, zorder=1)
    a.plot(np.repeat(x, 2)[1:-1], np.repeat(z, 2), color=F.GROUND_LINE, lw=1.0)
    a.plot([0, x[-1]], [0, 0], color=F.WATER_LINE, lw=1.4)
    for d, col, y in ((c['drafts'][0], B, 0.85), (c['drafts'][1], G3, 0.4)):
        a.plot([0, x[-1]], [-d, -d], color=col, lw=1.2, ls=(0, (5, 3)))
        F.note(a, 238, -d - 0.08 if d > 0.6 else -d + 0.02, T('喫水 %.1f m', 'draft %.1f m') % d, ha='right', va='top' if d > 0.6 else 'bottom', color=F.TEXT)
    xs = (c['start'][0] - 0.5) * c['dx']
    a.plot([xs], [0.12], marker='v', ms=8, color=F.TEXT, mec='white', mew=0.8, zorder=6)
    F.note(a, xs, 0.3, T('出発点(群 2・3・4)', 'start (groups 2, 3, 4)'), ha='center', va='bottom', color=F.TEXT)
    xm = 0.5 * (c['shoal'][0] + c['shoal'][1]) * c['dx']
    F.note(a, xm - 5, -4.05, T('浅瀬 %.1f m', 'shoal %.1f m') % c['shoal_h'], ha='center', va='bottom', color=F.TEXT)
    a.set_xlim(0, x[-1])
    a.set_ylim(-4.2, 0.9)
    panel(a, T('(b) pool: 静かな池の断面', '(b) pool: section of the still pool'), 'x (m)', T('標高 (m)', 'elevation (m)'))

    # (c) 干潟
    a, c = ax[0, 2], M.FLAT
    lx, ls = c['nx'] * c['dx'], (c['nx'] - c['land']) * c['dx']
    a.fill([0, ls, ls, lx, lx, 0], [0, 0, c['land_z'], c['land_z'], -0.5, -0.5], color=F.GROUND, lw=0)
    for lev, x1, txt in ((c['h0'], ls, T('はじめ %.1f m', 'start %.1f m')), (c['low'], ls, T('いちばん低いとき %.1f m', 'lowest %.1f m')),
                         (c['high'], lx, T('終わり %.1f m', 'end %.1f m'))):
        a.plot([0, x1], [lev, lev], color=F.WATER_LINE, lw=1.4)
        F.note(a, 6, lev + 0.04, txt % lev, ha='left', va='bottom', color=F.TEXT)
    for (q0, q1), y, col, txt in (((ls - c['x0'][1], ls - c['x0'][0]), 1.35, A, T('船(群 1)', 'ships\n(group 1)')),
                                  ((ls - c['xsea'][1], ls - c['xsea'][0]), 1.35, G3, T('船(群 3)', 'ships\n(group 3)')),
                                  ((lx - c['xcar'][1], lx - c['xcar'][0]), c['land_z'] + 0.1, B, T('車(群 2)', 'cars\n(group 2)'))):
        a.plot([q0, q1], [y, y], color=col, lw=5, solid_capstyle='butt', zorder=5)
        F.note(a, 0.5 * (q0 + q1), y - 0.12 if y < 2 else y + 0.12, txt, ha='center', va='top' if y < 2 else 'bottom', color=F.TEXT)
    a.set_xlim(0, lx)
    a.set_ylim(-0.5, 3.6)
    panel(a, T('(c) flat: 干潟と陸の断面', '(c) flat: section of the tidal flat and the land'), T('沖の端からの距離 (m)', 'distance from the open side (m)'),
          T('標高 (m)', 'elevation (m)'))

    # (d) 水路と区域
    a, c = ax[1, 0], M.CHAN
    ly, y0 = c['ny'] * c['dy'], (c['ny'] - c['wide']) * c['dy']            # 広い水路の北と南の縁
    yn = (c['ny'] - c['narrow'] + 0.5) * c['dy']                            # 細い水路の中心
    F.rect(a, 0, y0, c['nx'] * c['dx'], ly - y0, F.WATER)
    a.plot([0, c['nx'] * c['dx']], [yn, yn], color=F.WATER_LINE, lw=1.6, solid_capstyle='butt', zorder=1)
    for (i1, i2), col, txt in ((c['z1'], A, T('区域 1', 'zone 1')), (c['z2'], G3, T('区域 2', 'zone 2'))):
        F.rect(a, (i1 - 1) * c['dx'], 0, (i2 - i1 + 1) * c['dx'], ly, col, zorder=2)
        F.note(a, 0.5 * (i1 - 1 + i2) * c['dx'], ly + 12, txt, ha='center', va='bottom', color=F.TEXT)
    xs = (c['i0'] - 0.5) * c['dx']
    a.plot([xs, xs], [0, ly], color=F.TEXT, lw=2.0, zorder=5)
    F.note(a, xs, ly + 12, T('出発の列', 'start'), ha='center', va='bottom', color=F.TEXT)
    F.arrow(a, (250, 0.5 * (y0 + ly)), (450, 0.5 * (y0 + ly)))
    F.note(a, 1190, -12, T('南の細い線: 幅 %g m の水路', 'thin line: channel %g m wide') % c['width'], ha='right', va='top', color=F.TEXT)
    F.dim(a, (xs, -30), ((c['z1'][0] - 1) * c['dx'], -30), '%.1f m' % ((c['z1'][0] - 1) * c['dx'] - xs))
    a.set_xlim(0, c['nx'] * c['dx'])
    a.set_ylim(-230, 230)
    a.set_yticks([0, ly])
    a.set_title(T('(d) chan: 一様流の水路(平面。水深 2 m、流速 1 m/s)', '(d) chan: channel (plan; 2 m deep, 1 m/s)'))
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')

    # (e) 越流
    a, c = ax[1, 1], M.WEIR
    xc0, xc1 = (c['icrest'] - 1) * c['dx'], (c['icrest'] - 1 + c['thick']) * c['dx']
    up, lx = c['crest'] + c['h1'], c['nx'] * c['dx']
    a.fill([0, xc0, xc0, 0], [0, 0, up, up], color=F.WATER, lw=0)
    a.fill([xc1, lx, lx, xc1], [0, 0, c['tail'], c['tail']], color=F.WATER, lw=0)
    a.plot([0, xc0], [up, up], color=F.WATER_LINE, lw=1.4)
    a.plot([xc0, xc1], [up, c['tail']], color=F.WATER_LINE, lw=1.4)
    a.plot([xc1, lx], [c['tail'], c['tail']], color=F.WATER_LINE, lw=1.4)
    a.fill([0, xc0, xc0, xc1, xc1, lx, lx, 0], [0, 0, c['crest'], c['crest'], 0, 0, -0.4, -0.4], color=F.GROUND, lw=0)
    a.plot([xc0, xc0], [0, c['crest']], color=F.WALL, lw=1.6)
    for x, d, col in ((95, c['drafts'][0], A), (112, c['drafts'][1], B)):
        F.rect(a, x - 6, up - d, 12, d + 0.12, col, zorder=5)
        F.note(a, x, up + 0.17 if d < 0.5 else up - d - 0.06, T('喫水\n%.1f m', 'draft\n%.1f m') % d, ha='center', va='bottom' if d < 0.5 else 'top', color=F.TEXT)
    F.note(a, xc1 + 6, 1.0, T('北の水路: 尾根\n南の水路: 堤防\nどちらも天端 %.1f m', 'north: ridge\nsouth: levee\ncrest %.1f m') % c['crest'], ha='left', va='center', color=F.TEXT)
    F.note(a, 165, 2.75, T('越流水深 %.1f m', 'overflow depth %.1f m') % c['h1'], ha='left', va='bottom', color=F.TEXT)
    F.arrow(a, (20, 1.0), (60, 1.0))
    a.set_xlim(0, lx)
    a.set_ylim(-0.4, 3.4)
    panel(a, T('(e) weir: 越流する水路の断面', '(e) weir: section of the overflowed channels'), 'x (m)', T('標高 (m)', 'elevation (m)'))

    # (f) 分かれる水路
    a, c = ax[1, 2], M.FORK
    dx, dy, ny = c['dx'], c['dy'], c['ny']
    F.rect(a, 0, 0, c['nx'] * dx, ny * dy, F.WATER)
    x0, y1 = (c['isplit'] - 1) * dx, (ny - c['jwall'] + 1) * dy
    F.rect(a, x0, 0, c['nx'] * dx - x0, y1 - dy, '#8fbdf2', zorder=2)
    F.rect(a, x0, y1 - dy, c['nx'] * dx - x0, dy, F.WALL, zorder=3)
    zx = (c['zone'][0] - 1) * dx
    F.rect(a, zx, y1, c['nx'] * dx - zx, ny * dy - y1, A, zorder=4)
    F.rect(a, zx, 0, c['nx'] * dx - zx, y1 - dy, B, zorder=4)
    F.rect(a, 0, 0, dx, ny * dy, F.TEXT, zorder=4)
    F.arrow(a, (30, 50), (100, 50))
    F.note(a, 10, 104, T('水の湧き出し・出発の列', 'source and start'), ha='left', va='bottom', color=F.TEXT)
    F.note(a, 0.5 * (x0 + zx), 0.5 * (y1 + ny * dy), T('粗度 %.2f', 'roughness %.2f') % c['n'][0], ha='center', va='center', color=F.TEXT)
    F.note(a, 0.5 * (x0 + zx), 0.5 * (y1 - dy), T('粗度 %.2f', 'roughness %.2f') % c['n'][1], ha='center', va='center', color=F.TEXT)
    F.note(a, 400, 104, T('北の出口(青)・南の出口(橙)', 'north exit (blue), south exit (orange)'), ha='right', va='bottom', color=F.TEXT)
    a.set_xlim(0, c['nx'] * dx)
    a.set_ylim(-40, 150)
    a.set_yticks([0, 50, 100])
    a.set_title(T('(f) fork: 分かれる水路(平面)', '(f) fork: channel with two branches (plan)'))
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    fig.tight_layout()
    F.save(fig, 'setup.svg')


# ---------------------------------------------------------------------
# 理論との比べ
# ---------------------------------------------------------------------
def series(tab, g, key):
    return np.array([(t, r[key]) for t, r in tab[g]]).T


def result():
    fig, ax = F.figure(2, 3, width=12.0, height=7.0)
    th = dict(color=F.THEORY, lw=1.1, ls=(0, (4, 3)), zorder=6)

    # (a) 雲の広がり
    a, c = ax[0, 0], M.CLOUD
    lon, lat = M.cloud_coords()
    t = np.arange(5) * 20.0
    for tag, g, k, mk, lab in (('cloud', 3, 3, 'o', T('流れの方向', 'along the flow')), ('cloud', 4, 3, 's', T('横断の方向', 'across the flow'))):
        m = [C.moments(C.grid(tag, 'Pf1_%04d' % q), lon, lat) for q in range(5)]
        a.plot(t, [v[g] - m[0][g] for v in m], marker=mk, ms=6, lw=1.4, color=(A, B)[g - 3], mec='white', mew=0.8, label=lab)
    a.plot(t, 2.0 * C.chan_k() * t, label=T('理論 2Kt', 'theory 2Kt'), **th)
    a.legend(loc='upper left')
    panel(a, T('(a) cloud: 分散の増分(群 1)', '(a) cloud: growth of the variance (group 1)'), T('時刻 (s)', 'time (s)'), T('増分 (m²)', 'growth (m²)'))

    # (b) 静かな池: 水深に比例
    a, c = ax[0, 1], M.POOL
    h = np.array(M.pool_depth())
    for g, col, mk, lab in ((2, A, 'o', T('群 2(喫水 1.0 m)', 'group 2 (draft 1.0 m)')), (3, B, 's', T('群 3(喫水 0.5 m)', 'group 3 (draft 0.5 m)'))):
        v = 100.0 * np.array(C.grid('pool', 'Pf%d_0003' % g))
        use = v > 0.0
        a.plot(h[use], v[use], ls='none', marker=mk, ms=3.6, color=col, mec='white', mew=0.4, label=lab)
        q = np.array([c['drafts'][g - 2], 3.9])
        a.plot(q, q * 100.0 / h[use].sum(), label=T('理論(水深に比例)', 'theory (in proportion to the depth)') if g == 3 else None, **th)
    a.legend(loc='upper left')
    a.set_xlim(0, 4)
    a.set_ylim(0, None)
    panel(a, T('(b) pool: 9000 秒後の分布', '(b) pool: distribution after 9000 s'), T('セルの水深 (m)', 'depth of the cell (m)'),
          T('いる確率(% / セル)', 'probability (% per cell)'))

    # (c) 干潟: 座礁・浮き直し
    a, c = ax[0, 2], M.FLAT
    tab = C.table('flat')
    for g, key, col, lab in ((1, 'stranded', A, T('船(群 1): 座礁', 'stranded (1)')),
                             (2, 'waiting', B, T('車(群 2): 未出発', 'waiting (2)')),
                             (3, 'left', G3, T('船(群 3): 流出', 'left (3)'))):
        q = series(tab, g, key)
        a.plot(q[0] / 60.0, q[1] / (c['ncar'] if g == 2 else 1.0), color=col, lw=1.6, label=lab)
    edge = (c['nx'] - c['land'] - 1) * c['dx']
    for k, q in enumerate((C.flat_time(c['draft'], 0), C.flat_time(c['draft'], 1), C.flat_time(c['land_z'] + c['car'], 2),
                           C.flat_time(c['h0'] * 0.5 * sum(c['xsea']) / edge, 0))):
        a.plot([q / 60.0] * 2, [0, 1], label=T('理論', 'theory') if k == 0 else None, **th)
    a.legend(loc='center', bbox_to_anchor=(0.665, 0.5), handlelength=1.2, fontsize=7.5)
    a.set_ylim(0, 1.05)
    panel(a, T('(c) flat: 座礁・浮き直し・流出', '(c) flat: stranding, refloating, leaving'), T('時刻 (分)', 'time (min)'), T('割合', 'share'))

    # (d) 初めて着く時刻
    a, c = ax[1, 0], M.CHAN
    tab = C.table('chan')
    dist = (c['z1'][0] - 1 - (c['i0'] - 0.5)) * c['dx']
    q = np.arange(0.0, 1401.0, 10.0)
    for g, key, col, lab in ((1, 'arrived', A, T('群 1、区域 1', 'group 1, zone 1')),
                             (3, 'arrived', B, T('群 3、区域 1', 'group 3, zone 1')),
                             (2, 'zone2', G3, T('群 2、区域 2', 'group 2, zone 2'))):
        s = series(tab, g, key)
        a.plot(s[0], s[1], color=col, lw=1.6, label=lab)
        if g == 1:
            s = series(tab, 7, key)
            a.plot(s[0][::4], s[1][::4], ls='none', marker='o', ms=4, mfc='white', mec=A, mew=1.0, zorder=7,
                   label=T('群 7(幅 %g m)、区域 1', 'group 7 (%g m wide)') % c['width'])
    a.plot(q, [C.first_arrival(v, dist, c['u'], C.chan_k()) for v in q], label=T('解析解', 'analytical'), **th)
    a.plot(q, [C.first_arrival(v - c['delay'], dist, c['u'], C.chan_k()) for v in q], **th)
    a.plot(q, [C.chan_zone2(v) for v in q], **th)
    a.legend(loc='upper right', bbox_to_anchor=(1.0, 0.9), handlelength=1.4)
    a.set_xlim(200, 1400)
    a.set_ylim(0, 1.05)
    panel(a, T('(d) chan: 区域に着いた・いる確率', '(d) chan: arrived in zone 1, being in zone 2'), T('時刻 (s)', 'time (s)'), T('確率', 'probability'))

    # (e) 越流
    a, c = ax[1, 1], M.WEIR
    tab = C.table('weir')
    for g, col, ls, lab in ((1, A, '-', T('尾根、喫水 0.1 m', 'ridge, draft 0.1 m')), (3, B, '-', T('堤防、喫水 0.1 m', 'levee, draft 0.1 m')),
                            (2, A, (0, (1, 1.2)), T('尾根、喫水 0.8 m', 'ridge, draft 0.8 m')), (4, B, (0, (3, 1.5)), T('堤防、喫水 0.8 m', 'levee, draft 0.8 m'))):
        s = series(tab, g, 'left')
        a.plot(s[0] / 60.0, s[1], color=col, lw=1.8 if ls == '-' else 3.0, ls=ls, label=lab)
    a.legend(loc='center right')
    a.set_ylim(-0.03, 1.05)
    panel(a, T('(e) weir: 越えて下流へ出た割合', '(e) weir: share that has passed downstream'), T('時刻 (分)', 'time (min)'), T('割合', 'share'))

    # (f) 分かれ道
    a = ax[1, 2]
    tab = C.table('fork')
    q1, q2 = C.fork_flow()
    for g, col, lab, w in ((1, A, T('北の出口に着いた', 'arrived at the north exit'), q1), (2, B, T('南の出口に着いた', 'arrived at the south exit'), q2)):
        s = series(tab, g, 'arrived')
        a.plot(s[0], s[1], color=col, lw=1.6, label=lab)
        a.plot([0, 1200], [w / (q1 + q2)] * 2, label=T('流量の比', 'share of the discharge') if g == 2 else None, **th)
    a.legend(loc='lower right')
    a.set_xlim(0, 1200)
    a.set_ylim(0, 0.7)
    panel(a, T('(f) fork: 出口に着く確率', '(f) fork: probability of reaching the exits'), T('時刻 (s)', 'time (s)'), T('確率', 'probability'))
    fig.tight_layout()
    F.save(fig, 'result.svg')


# ---------------------------------------------------------------------
# 地図
# ---------------------------------------------------------------------
def field(ax, case, name, scale, vmax, label, dry, ext, pad=0.17, fraction=0.05):
    a = np.array(C.grid(case, name)) * scale
    im = ax.imshow(np.where(dry, np.nan, a), extent=ext, cmap=SEQ, vmin=0, vmax=vmax, interpolation='nearest', zorder=2)
    ax.set_facecolor(F.HIGH)
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    cb = ax.figure.colorbar(im, ax=ax, orientation='horizontal', pad=pad, fraction=fraction, aspect=30)
    cb.set_label(label)
    cb.outline.set_visible(False)
    return im


def maps():
    fig, ax = F.figure(2, 3, width=12.0, height=6.6, gridspec_kw=dict(height_ratios=[1.45, 1.0]))
    c = M.POOL
    h = np.array(M.pool_depth())
    ext = (0, c['nx'] * c['dx'], 0, c['ny'] * c['dy'])
    im = ax[0, 0].imshow(np.where(h > 0, h, np.nan), extent=ext, cmap=SEQ, vmin=0, vmax=4, interpolation='nearest')
    ax[0, 0].set_facecolor(F.HIGH)
    cb = fig.colorbar(im, ax=ax[0, 0], orientation='horizontal', pad=0.17, fraction=0.05, aspect=30)
    cb.set_label(T('水深 (m)', 'depth (m)'))
    cb.outline.set_visible(False)
    xs, ys = (c['start'][0] - 0.5) * c['dx'], (c['ny'] - c['start'][1] + 0.5) * c['dy']
    ax[0, 0].plot([xs], [ys], marker='o', ms=7, color=F.SERIES[1], mec='white', mew=1.0)
    F.label(ax[0, 0], xs + 6, ys, T('出発点', 'start'), ha='left', va='center')
    ax[0, 0].set_title(T('(a) pool: 水深と出発点', '(a) pool: depth and start'))
    ax[0, 0].set_xlabel('x (m)')
    ax[0, 0].set_ylabel('y (m)')
    for a, g, txt in ((ax[0, 1], 2, T('(b) 9000 秒後、喫水 1.0 m', '(b) after 9000 s, draft 1.0 m')), (ax[0, 2], 3, T('(c) 9000 秒後、喫水 0.5 m', '(c) after 9000 s, draft 0.5 m'))):
        field(a, 'pool', 'Pf%d_0003' % g, 100.0, None, T('いる確率(% / セル)', 'probability (% per cell)'), h <= 0, ext)
        a.set_title(txt)

    c = M.FORK
    ext = (0, c['nx'] * c['dx'], 0, c['ny'] * c['dy'])
    dry = np.zeros((c['ny'], c['nx']), bool)
    dry[c['jwall'] - 1, c['isplit'] - 1:] = True
    for a, k in ((ax[1, 0], 1), (ax[1, 1], 2), (ax[1, 2], 3)):
        field(a, 'fork', 'Pf3_%04d' % k, 100.0, 0.3, T('いる確率(% / セル)', 'probability (% per cell)'), dry, ext, pad=0.32, fraction=0.09)
        a.set_title(T('(%s) fork: %d 秒後', '(%s) fork: after %d s') % ('cdef'[k], 100 * k))
    for a in ax.flat:
        a.set_aspect('equal')
    fig.tight_layout()
    F.save(fig, 'result_map.webp')


if __name__ == '__main__':
    setup()
    result()
    maps()
