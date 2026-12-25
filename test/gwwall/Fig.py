#!/usr/bin/env python3
"""test/gwwall の図: 薄い止水壁(f_gwwall)の計算を、理論と比べる。

  python3 Fig.py        → figs/setup.svg(配置)・figs/tide.svg(潮汐応答)・figs/flow.svg(定常・平面・貯留・塩水くさび)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は make_input.py の定数から描く。結果図は ./Run.sh の結果(result_*)を読み、検定(Check_gwwall.py)と同じ定数・
読み方・理論で値を計算する。
"""
import contextlib
import io
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_gwwall as C  # noqa: E402
import make_input as mk  # noqa: E402

W, GAP = mk.W, mk.GAP
CUT = F.SERIES[1]            # 止水壁の線
BAND = (0, (4, 2))
LEG = dict(frameon=True, facecolor='white', edgecolor='none', framealpha=0.9, borderpad=0.2)   # 壁の点線に重なる凡例の下地


def path(*a):
    return os.path.join(HERE, *a)


def strip_label(ax, x, y, text, **kw):
    kw.setdefault('fontsize', 7.5)
    kw.setdefault('ha', 'left')
    kw.setdefault('va', 'top')
    return F.label(ax, x, y, text, **kw)


# ---------------------------------------------------------------- 配置
def ground(ax, x0, x1, base, top, wt=None, sub=2.0):
    F.rect(ax, x0, base, x1 - x0, top - base, F.GROUND)
    F.rect(ax, x0, base - sub, x1 - x0, sub, F.HIGH)
    if wt is not None:
        ax.plot([x0, x1], [wt, wt], color=F.WATER_LINE, lw=1.0, zorder=3)


def setup_tide(ax):
    c = mk.TIDE
    dx, base = c['dx'], c['base']
    xw = (c['nsea'] - 0.5) * dx
    ground(ax, dx / 2, 200, base, c['ground'], 0.0, sub=3.0)
    F.rect(ax, -dx / 2, base, dx, -1.0 - base, F.GROUND)
    F.rect(ax, -dx / 2, base - 3.0, dx, 3.0, F.HIGH)
    F.rect(ax, -dx / 2, -1.0, dx, 1.0, F.WATER)
    ax.plot([xw, xw], [base, c['ground']], color=CUT, lw=2.6, zorder=5, solid_capstyle='butt')
    strip_label(ax, 60, -4, T('K = 1e-3 m/s、Sy = %g\n帯 1: 半透水の壁(K/λ = %g m)\n帯 2: 不透の壁\n帯 3: 壁なし'
                              % (c['Sy'], c['K'] / c['strips'][0][0]),
                              'K = 1e-3 m/s, Sy = %g\nstrip 1: leaky wall (K/λ = %g m)\nstrip 2: impervious wall\n'
                              'strip 3: no wall' % (c['Sy'], c['K'] / c['strips'][0][0])))
    F.dim(ax, (0, -33), (xw, -33), '%g m' % xw, fontsize=7.5)
    F.note(ax, 2, 4.5, T('水位 ±%g m(M2 分潮)' % c['amp'], 'level ±%g m (M2 tide)' % c['amp']), color=F.TEXT, fontsize=7.5)
    F.note(ax, 198, -38.5, T('→ %g m で閉じる' % ((c['nsea'] + c['nland'] - 0.5) * dx),
                             '→ closed at %g m' % ((c['nsea'] + c['nland'] - 0.5) * dx)), ha='right', fontsize=7.5)
    ax.set_xlim(-12, 200)
    ax.set_ylim(base - 3, 9)
    ax.set_xlabel(T('水位を与えるセルの中心からの距離 (m)', 'distance from the centre of the forced cell (m)'))
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ax.set_title(T('(a) tide: 潮汐応答', '(a) tide: tidal response'))


def setup_steady(ax):
    c = mk.STEADY
    dx, L = c['dx'], c['dx'] * (c['n'] - 1)
    xw = (c['n1'] - 0.5) * dx
    ground(ax, dx / 2, L - dx / 2, 0.0, c['ground'], None, sub=1.2)
    for x, h in ((0.0, c['h1']), (L, c['h2'])):
        F.rect(ax, x - dx / 2, 0.0, dx, h, F.WATER)
        F.rect(ax, x - dx / 2, -1.2, dx, 1.2, F.HIGH)
        F.label(ax, x, h + 0.3, '%g m' % h, ha='center', va='bottom', bbox=None)
    ax.plot([xw, xw], [0.0, c['crest']], color=CUT, lw=2.6, zorder=5, solid_capstyle='butt')
    ax.plot([xw, xw], [c['crest'], c['ground']], color=CUT, lw=1.4, ls=(0, (2, 2)), zorder=5)
    F.label(ax, xw + 1.5, c['crest'] + 0.2, T('天端 %g m(帯 2・3)' % c['crest'], 'crest %g m (strips 2, 3)' % c['crest']),
            va='bottom', fontsize=7.5)
    strip_label(ax, xw + 1.5, 9.4,
                T('帯 1: 半透水(K/λ = %g m)\n帯 2: 不透\n帯 3: 半透水\n帯 4: 壁なし\n帯 5: 帯 1 を x 方向に\nbed: 水位 %g m の端に壁と\n'
                  '河床の抵抗(K/λb = %g m)' % (c['K'] / c['lam'], c['h1'], c['K'] / c['bed']),
                  'strip 1: leaky (K/λ = %g m)\nstrip 2: impervious\nstrip 3: leaky\nstrip 4: no wall\nstrip 5: strip 1 along x\n'
                  'bed: wall and river bed\n(K/λb = %g m) at the\n%g m end' % (c['K'] / c['lam'], c['K'] / c['bed'], c['h1'])))
    ax.set_xlim(-dx / 2 - 1, L + dx / 2 + 1)
    ax.set_ylim(-1.2, c['ground'] + 1.5)
    ax.set_xlabel(T('水位を固定した端からの距離 (m)', 'distance from the fixed-level end (m)'))
    ax.set_title(T('(b) steady・bed: 定常の流れと越流', '(b) steady, bed: steady flow and overflow'))


def read_int(name):
    return np.loadtxt(path(mk.OUT, name), dtype=int)


def setup_plan(ax):
    c = mk.PLAN
    ic, jc, half = mk.plan_diag(c)
    nx, ny, dx = ic + half + 1, 2 * half + 1, c['dx']
    mask, zone = read_int('plan_mask.txt'), read_int('plan_zone.txt')
    lev = np.where(mask > 0, 1, 0)
    for name, v in (('plan_up.txt', 2), ('plan_down.txt', 3)):
        for i, j in np.loadtxt(path(mk.OUT, name), dtype=int):
            lev[j - 1, i - 1] = v
    from matplotlib.collections import PatchCollection
    from matplotlib.patches import Rectangle
    for v, col in ((1, F.GROUND), (2, F.WATER_LINE), (3, F.WATER)):
        cells = [Rectangle((i * dx, j * dx), dx, dx) for j in range(ny) for i in range(nx) if lev[j, i] == v]
        ax.add_collection(PatchCollection(cells, fc=col, ec='white', lw=0.4, zorder=1))
    seg = []
    for j in range(ny):
        for i in range(nx):
            if not mask[j, i]:
                continue
            if i + 1 < nx and mask[j, i + 1] and zone[j, i] != zone[j, i + 1]:
                seg.append((((i + 1) * dx, j * dx), ((i + 1) * dx, (j + 1) * dx)))
            if j + 1 < ny and mask[j + 1, i] and zone[j, i] != zone[j + 1, i]:
                seg.append(((i * dx, (j + 1) * dx), ((i + 1) * dx, (j + 1) * dx)))
    from matplotlib.collections import LineCollection
    ax.add_collection(LineCollection(seg, colors=CUT, linewidths=2.2, zorder=5))
    F.label(ax, 0, c['nr'] * dx + 3, T('流れに平行な\n不透の壁', 'impervious wall\nalong the flow'), va='top', fontsize=7.5, bbox=None)
    F.label(ax, (ic + 7.5) * dx, 5, T('45° の半透水の壁\n(K/λ = %g m)' % (c['K'] / c['lam']),
                                       'leaky 45° wall\n(K/λ = %g m)' % (c['K'] / c['lam'])), va='top', fontsize=7.5, bbox=None)
    F.label(ax, 0, ny * dx - 14, T('濃い青: 水位 %g m に固定\n淡い青: %g m に固定' % (c['h1'], c['h2']),
                                   'dark blue: level fixed at %g m\npale blue: %g m' % (c['h1'], c['h2'])), va='top', fontsize=7.5, bbox=None)
    ax.set_xlim(-4, nx * dx + 4)
    ax.set_ylim(ny * dx + 3, -3)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.set_title(T('(c) plan: 平面の流れ(5 m セル)', '(c) plan: flow in plan (5-m cells)'))


def setup_fill(ax):
    c = mk.FILL
    dx, L, xw = c['dx'], c['dx'] * c['n'] - c['dx'] / 2, (c['n1'] - 0.5) * c['dx']
    ground(ax, dx / 2, L, 0.0, c['ground'], None, sub=1.0)
    F.rect(ax, -dx / 2, 0.0, dx, c['h0'], F.WATER)
    F.rect(ax, -dx / 2, -1.0, dx, 1.0, F.HIGH)
    ax.plot([xw, xw], [0.0, c['crest']], color=CUT, lw=2.6, zorder=5, solid_capstyle='butt')
    ax.plot([L, L], [0.0, c['ground']], color=F.WALL, lw=2.0, zorder=5)
    F.label(ax, xw + 6, c['crest'], T('不透の壁、天端 %g m' % c['crest'], 'impervious wall, crest %g m' % c['crest']), va='center', fontsize=7.5)
    F.label(ax, 0, c['h0'] + 0.25, '%g m' % c['h0'], ha='center', va='bottom', bbox=None)
    for x in (60, 130, 200, 270):
        F.arrow(ax, (x, c['ground'] + 2.4), (x, c['ground'] + 0.2), lw=1.2)
    F.note(ax, 100, c['ground'] + 2.5, T('涵養 W = 1e-7 m/s', 'recharge W = 1e-7 m/s'), color=F.TEXT, ha='left', va='bottom', fontsize=7.5)
    strip_label(ax, xw + 6, 5.0, T('fill0: 壁のない定常状態\nfill: 壁を立てて再開する', 'fill0: steady state without the wall\nfill: restart with the wall'))
    ax.set_xlim(-10, L + 8)
    ax.set_ylim(-1.0, c['ground'] + 4.5)
    ax.set_xlabel(T('水位を固定した端からの距離 (m)', 'distance from the fixed-level end (m)'))
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ax.set_title(T('(d) fill0・fill: 貯留と越流', '(d) fill0, fill: storage and overflow'))


def setup_salt(ax):
    c = mk.SALT
    dx, base, xw = c['dx'], c['base'], c['n1'] * c['dx']
    ground(ax, 0.0, 130, base, c['ground'], 0.0, sub=1.6)
    F.rect(ax, -2 * dx, -5.0, 2 * dx, 5.0, F.WATER)
    F.rect(ax, -2 * dx, base - 1.6, 2 * dx, -5.0 - base + 1.6, F.HIGH)
    ax.plot([0, 0], [base, c['ground']], color=CUT, lw=2.6, zorder=5, solid_capstyle='butt')
    ax.plot([xw, xw], [base, -10.0], color=CUT, lw=2.6, zorder=5, solid_capstyle='butt')
    ax.plot([xw, xw], [-10.0, c['ground']], color=CUT, lw=1.4, ls=(0, (2, 2)), zorder=5)
    F.label(ax, 3, -13.5, T('帯 1: 海岸線の\n半透水の壁\n(K/λ = 100 m)', 'strip 1:\nleaky wall on\nthe coast\n(K/λ = 100 m)'), va='center', fontsize=7.5)
    F.label(ax, xw + 3, -10.5, T('帯 2: 不透の壁\n帯 3: 壁なし\n帯 4: 不透の壁、\n  天端 −10 m', 'strip 2: impervious wall\nstrip 3: no wall\n'
                                 'strip 4: impervious wall,\n  crest −10 m'), va='center', fontsize=7.5)
    F.note(ax, -2 * dx, 3.0, T('潮位 ±%g m(M2)、帯水層はすべて塩水' % c['amp'], 'sea level ±%g m (M2); the aquifer is all salt water' % c['amp']),
           color=F.TEXT, fontsize=7.5)
    ax.set_xlim(-2 * dx - 2, 130)
    ax.set_ylim(base - 1.6, 5.5)
    ax.set_xlabel(T('海岸線からの距離 (m)', 'distance from the coastline (m)'))
    ax.set_title(T('(e) salt: 塩水の帯水層の潮汐', '(e) salt: tide in an all-salt aquifer'))


def setup_barrier(ax):
    c = mk.BARRIER
    dx, base, xw, L = c['dx'], c['base'], c['n1'] * c['dx'], c['nland'] * c['dx']
    ground(ax, 0.0, 100, base, c['ground'], None, sub=1.6)
    F.rect(ax, -2 * dx, -5.0, 2 * dx, 5.0, F.WATER)
    F.rect(ax, -2 * dx, base - 1.6, 2 * dx, -5.0 - base + 1.6, F.HIGH)
    _, z, _ = C.barrier_theory(c)
    ax.plot(np.concatenate([[0.0], (np.arange(c['nland']) + 0.5) * dx]), np.concatenate([[0.0], z]), color=F.TEXT2, lw=1.1, ls=(0, (3, 2)), zorder=4)
    ax.plot([xw, xw], [base, -10.0], color=CUT, lw=2.6, zorder=5, solid_capstyle='butt')
    F.label(ax, xw + 2, -7.0, T('帯 1: 不透の壁、天端 −10 m\n帯 2: 壁なし', 'strip 1: impervious wall, crest −10 m\nstrip 2: no wall'), va='center', fontsize=7.5)
    F.label(ax, 57, -16.5, T('点線: 壁がないときの界面(解)', 'dashed: interface\nwithout the wall\n(solution)'), va='center', fontsize=7.5)
    for xx in (20, 50, 80):
        F.arrow(ax, (xx, c['ground'] + 3.0), (xx, c['ground'] + 0.2), lw=1.2)
    F.note(ax, 100, c['ground'] + 3.2, T('涵養 W = 8e-7 m/s、奥行き %g m' % L, 'recharge W = 8e-7 m/s, %g m long' % L), color=F.TEXT, ha='right',
           va='bottom', fontsize=7.5)
    ax.set_xlim(-2 * dx - 2, 100)
    ax.set_ylim(base - 1.6, 9.0)
    ax.set_xlabel(T('海岸線からの距離 (m)', 'distance from the coastline (m)'))
    ax.set_title(T('(f) barrier: 塩水くさびの抑止', '(f) barrier: stopping the salt wedge'))


def setup():
    fig, ax = F.figure(2, 3, width=12.6, height=7.2)
    fig.subplots_adjust(hspace=0.42, wspace=0.2)
    setup_tide(ax[0, 0])
    setup_steady(ax[0, 1])
    setup_plan(ax[0, 2])
    setup_fill(ax[1, 0])
    setup_salt(ax[1, 1])
    setup_barrier(ax[1, 2])
    F.save(fig, 'setup.svg')


# ---------------------------------------------------------------- 潮汐応答
def periodic_case(c, res, var, first, strips, mu):
    """検定と同じ読み方で、帯ごとの (名前, 距離, 計算の複素振幅, 理論の複素振幅, 壁の位置) を返す"""
    ny, nstr = c['nsea'] + c['nland'], len(c['strips'])
    nx = nstr * W + (nstr - 1) * GAP
    tms = [q for q in C.read_times(res) if q[1] >= (c['ncyc'] - 4) * mk.TM2 - 1.0][-(4 * mk.NPC):]
    maps = [np.array(C.read_map(res, var, k, nx, ny)) for k, _ in tms]
    hf = C.Harmonic([t for _, t in tms], mk.TM2)
    out = []
    for name, n1, n2, a, rhalf, i0 in strips:
        sea, inland = C.periodic(mu, rhalf, n1, n2, c['dx'], a)
        ser = np.array([m[first:first + n1 + n2, i0:i0 + W].mean(axis=1) for m in maps]) / c['Sy']
        num = np.array([hf.fit(ser[:, j]) for j in range(n1 + n2)]) / c['amp']
        out.append((name, num, np.array(sea + inland), n1))
    return out


def lag(z):
    with np.errstate(invalid='ignore'):
        p = -np.angle(z)
    return np.where(p < -1e-3, p + 2.0 * math.pi, p) / (2.0 * math.pi) * mk.TM2 / 3600.0


def draw_periodic(axa, axl, data, x, names, xmax, wall):
    for m, (_, num, th, n1) in enumerate(data):
        col = F.SERIES[m]
        for ax, f in ((axa, np.abs), (axl, lag)):
            show = np.abs(th) > 1e-6
            for a, b in ((0, n1), (n1, len(th))):
                s = slice(a, b)
                if b > a and show[s].any():
                    ax.plot(x[s], f(th[s]), color=F.THEORY, lw=0.9, zorder=3)
            keep = (x <= xmax) & show if ax is axl else x <= xmax
            ax.plot(x[keep], f(num[keep]), ls='none', marker='osD^'[m], ms=3.6, color=col, mec='white', mew=0.4, zorder=4, label=names[m])
    axa.plot([], [], color=F.THEORY, lw=0.9, label=T('理論', 'theory'))
    for ax in (axa, axl):
        for xw in wall:
            ax.axvline(xw, color=CUT, lw=1.0, ls=(0, (2, 2)), zorder=2)
        ax.set_xlim(0, xmax)
        F.grid(ax)
    axa.set_ylim(0, 1.05)
    axl.set_ylim(0, 5)
    axa.set_ylabel(T('振幅 ÷ 潮位の振幅', 'amplitude / tide amplitude'))
    axl.set_ylabel(T('位相の遅れ (h)', 'phase lag (h)'))


def tide():
    fig, ax = F.figure(2, 2, width=11.0, height=7.4)
    fig.subplots_adjust(hspace=0.36, wspace=0.2)
    c = mk.TIDE
    mu = (1 + 1j) * math.sqrt(2.0 * math.pi / mk.TM2 * c['Sy'] / (2.0 * c['K'] * -c['base']))
    n1 = c['nsea'] - 1
    strips = [(m, n1, c['nland'], {0: c['K'] / c['strips'][0][0], 1: None, 2: 0.0}[m], 0.5 * c['dx'], m * (W + GAP)) for m in range(3)]
    d = periodic_case(c, path('result_tide'), 'Hg', 1, strips, mu)
    x = (np.arange(n1 + c['nland']) + 1.0) * c['dx']
    names = [T('帯 1: 半透水の壁', 'strip 1: leaky wall'), T('帯 2: 不透の壁', 'strip 2: impervious wall'), T('帯 3: 壁なし', 'strip 3: no wall')]
    draw_periodic(ax[0, 0], ax[0, 1], d, x, names, 250, [(c['nsea'] - 0.5) * c['dx']])
    ax[0, 0].set_title(T('(a) tide: 振幅の比', '(a) tide: amplitude ratio'))
    ax[0, 1].set_title(T('(b) tide: 位相の遅れ', '(b) tide: phase lag'))
    ax[0, 0].legend(loc='upper right', **LEG)
    for a in ax[0]:
        a.set_xlabel(T('水位を与えるセルの中心からの距離 (m)', 'distance from the centre of the forced cell (m)'))

    c = mk.SALT
    mu = (1 + 1j) * math.sqrt(2.0 * math.pi / mk.TM2 * c['Sy'] / (2.0 * c['K'] * (1.0 + c['eps']) * -c['base']))
    edge, strips = (3.0 - C.DR) / 3.0, []
    for m, (lam, crest, nw) in enumerate(c['strips']):
        rhalf = (c['dx'] + (c['K'] / lam if nw == 0 else 0.0)) / edge - 0.5 * c['dx']
        a = {0: 0.0, 1: None, 2: 0.0, 3: c['dx'] * (-c['base'] / -crest - 1.0) if crest else 0.0}[m]
        strips.append((m, nw, c['nland'] - nw, a, rhalf, m * (W + GAP)))
    d = periodic_case(c, path('result_salt'), 'Hg', c['nsea'], strips, mu)
    x = (np.arange(c['nland']) + 0.5) * c['dx']
    names = [T('帯 1: 海岸線の半透水の壁', 'strip 1: leaky wall on the coast'), T('帯 2: 50 m に不透の壁', 'strip 2: impervious wall at 50 m'),
             T('帯 3: 壁なし', 'strip 3: no wall'), T('帯 4: 50 m に不透の壁、天端 −10 m', 'strip 4: impervious wall at 50 m, crest −10 m')]
    draw_periodic(ax[1, 0], ax[1, 1], d, x, names, 200, [c['n1'] * c['dx']])
    ax[1, 0].set_title(T('(c) salt: 振幅の比', '(c) salt: amplitude ratio'))
    ax[1, 1].set_title(T('(d) salt: 位相の遅れ', '(d) salt: phase lag'))
    ax[1, 0].legend(loc='upper right', **LEG)
    for a in ax[1]:
        a.set_xlabel(T('海岸線からの距離 (m)', 'distance from the coastline (m)'))
    F.save(fig, 'tide.svg')


# ---------------------------------------------------------------- 定常・平面・貯留・塩水くさび
def flow_steady(ax):
    c = mk.STEADY
    n, nstr = c['n'], len(mk.STRIPS)
    nx, ny = max(nstr * (W + GAP) - GAP, n), n + GAP + W
    res = path('result_steady')
    m1 = np.array(C.read_map(res, 'Hg', C.read_times(res)[-1][0], nx, ny)) / c['Sy']
    x = np.arange(n) * c['dx']
    names = [T('帯 1: 半透水', 'strip 1: leaky'), T('帯 2: 不透、天端 10 m', 'strip 2: impervious, crest 10 m'),
             T('帯 3: 半透水、天端 10 m', 'strip 3: leaky, crest 10 m'), T('帯 4: 壁なし', 'strip 4: no wall')]
    for m, strip in enumerate(mk.STRIPS):
        lam, crest = mk.strip_wall(c, strip)
        prof, _ = C.steady_profile(c, lam, crest, c['n1'], None)
        for s in (slice(0, c['n1']), slice(c['n1'], n)):
            ax.plot(x[s], np.array(prof)[s], color=F.THEORY, lw=0.9, zorder=3)
        ax.plot(x, m1[:n, m * (W + GAP) + 1], ls='none', marker='osD^'[m], ms=4.0, color=F.SERIES[m], mec='white', mew=0.4, zorder=4, label=names[m])
    ax.plot([], [], color=F.THEORY, lw=0.9, label=T('厳密解', 'exact solution'))
    ax.axvline((c['n1'] - 0.5) * c['dx'], color=CUT, lw=1.0, ls=(0, (2, 2)), zorder=2)
    ax.set_ylim(7.6, 12.6)
    ax.set_xlabel(T('水位を固定した端からの距離 (m)', 'distance from the fixed-level end (m)'))
    ax.set_ylabel(T('地下水位 (m)', 'water table (m)'))
    ax.set_title(T('(a) steady: 地下水位', '(a) steady: water table'))
    ax.legend(loc='upper right', fontsize=7, handlelength=1.3, handletextpad=0.5, **LEG)
    F.grid(ax)


def flow_plan(ax):
    c = mk.PLAN
    ic, jc, half = mk.plan_diag(c)
    nx, ny = ic + half + 1, 2 * half + 1
    res = path('result_plan')
    m1 = np.array(C.read_map(res, 'Hg', C.read_times(res)[-1][0], nx, ny)) / c['Sy']
    pts = []
    for j in range(ny):
        for i in range(c['nw'] + GAP, nx):
            u, v = (i - ic) + (j - jc), (i - ic) - (j - jc)
            if abs(v) <= 4 and -c['a'] <= u <= c['a'] + 1:
                pts.append((u - 0.5, 0.5 * m1[j, i] ** 2))
    pts = np.array(pts)
    s = c['dx'] / math.sqrt(2.0)
    ax.plot(pts[:, 0] * s, pts[:, 1], ls='none', marker='o', ms=3.2, color=F.SERIES[0], mec='white', mew=0.3, zorder=4, label=T('計算(中央の帯のセル)', 'model (cells of the central band)'))
    fits = []
    for sg in (-1, 1):
        k = (pts[:, 0] * sg >= 2.4) & (np.abs(pts[:, 0]) <= c['a'] - 3)
        a, b = C.linfit(list(pts[k, 0]), list(pts[k, 1]))
        fits.append((a, b))
        u = np.array([0.0, sg * (c['a'] + 0.5)])
        ax.plot(u * s, a + b * u, color=F.THEORY, lw=0.9, zorder=3, label=T('壁へ延ばした直線', 'lines extended to the wall') if sg < 0 else None)
    q = -c['K'] * 0.5 * (fits[0][1] + fits[1][1]) / s
    r = q / (fits[0][0] - fits[1][0]) / c['lam']
    ax.axvline(0, color=CUT, lw=1.0, ls=(0, (2, 2)), zorder=2)
    F.note(ax, 0.98, 0.72, T('壁の漏水係数 ÷ λ\n= %.3f(期待値 %.3f)' % (r, (2.0 - C.DR) / math.sqrt(2.0)),
                             'leakance of the\nwall / λ = %.3f\n(expected %.3f)' % (r, (2.0 - C.DR) / math.sqrt(2.0))),
           transform=ax.transAxes, ha='right', va='top', color=F.TEXT)
    ax.set_xlabel(T('45° の壁からの距離 (m)', 'distance from the 45° wall (m)'))
    ax.set_ylabel(T('h²/2 (m²)', 'h²/2 (m²)'))
    ax.set_title(T('(b) plan: 45° の壁の漏れ', '(b) plan: leakage through the 45° wall'))
    ax.legend(loc='upper right', fontsize=7, **LEG)
    F.grid(ax)


def flow_fill(axt, axp):
    c = mk.FILL
    n, n1 = c['n'], c['n1']
    nat, end = (np.array(v) for v in C.fill_exact(c))

    def lev(res, k):
        return np.array(C.read_map(path(res), 'Hg', k, W, n))[:, 1] / c['Sy']
    tms = C.read_times(path('result_fill'))
    ser = np.array([lev('result_fill', k) for k, _ in tms])
    t = np.array([q[1] for q in tms]) / 86400.0
    names = [T('壁の内陸側のセル', 'cell inland of the wall'), T('壁の海側のセル', 'cell seaward of the wall')]
    for m, j in enumerate((n1, n1 - 1)):
        axt.plot(t, ser[:, j], color=F.SERIES[m], lw=1.5, label=names[m], zorder=4)
        axt.plot([t[0], t[-1]], [end[j]] * 2, color=F.THEORY, lw=0.9, ls=BAND, zorder=3, label=T('越流の定常解', 'steady overflow (exact)') if m == 0 else None)
    axt.axhline(c['crest'], color=CUT, lw=1.0, ls=(0, (2, 2)), zorder=2)
    F.note(axt, t[-1], c['crest'] - 0.05, T('天端 %g m' % c['crest'], 'crest %g m' % c['crest']), ha='right', va='top', color=F.TEXT)
    axt.set_xlim(0, t[-1])
    axt.set_xlabel(T('壁を立ててからの日数', 'days after the wall is built'))
    axt.set_ylabel(T('地下水位 (m)', 'water table (m)'))
    axt.set_title(T('(c) fill: 壁の両側の水位', '(c) fill: level on both sides of the wall'))
    axt.legend(loc='center right', fontsize=7)
    F.grid(axt)
    x = np.arange(n) * c['dx']
    q0 = lev('result_fill0', C.read_times(path('result_fill0'))[-1][0])
    for m, (h, ex, lab) in enumerate(((q0, nat, T('壁を立てる前', 'before the wall')), (ser[-1], end, T('壁を立てて %.0f 日後' % t[-1], '%.0f days after the wall' % t[-1])))):
        for s in ((slice(0, n),) if m == 0 else (slice(0, n1), slice(n1, n))):
            axp.plot(x[s], ex[s], color=F.THEORY, lw=0.9, zorder=3, label=T('厳密解', 'exact solution') if m == 0 else None)
        axp.plot(x, h, ls='none', marker='os'[m], ms=3.6, color=F.SERIES[m], mec='white', mew=0.4, zorder=4, label=lab)
    axp.axvline((n1 - 0.5) * c['dx'], color=CUT, lw=1.0, ls=(0, (2, 2)), zorder=2)
    axp.set_xlabel(T('水位を固定した端からの距離 (m)', 'distance from the fixed-level end (m)'))
    axp.set_ylabel(T('地下水位 (m)', 'water table (m)'))
    axp.set_title(T('(d) fill: 定常の地下水位', '(d) fill: steady water table'))
    axp.legend(loc='center right', fontsize=7)
    F.grid(axp)


def flow_barrier(axh, axi):
    c = mk.BARRIER
    n, nx, ny = c['nland'], 2 * W + GAP, c['nsea'] + c['nland']
    res = path('result_barrier')
    k = C.read_times(res)[-1][0]
    hg = np.array(C.read_map(res, 'Hg', k, nx, ny))[c['nsea']:] / c['Sy'] + c['base']
    hs = np.array(C.read_map(res, 'Hgs', k, nx, ny))[c['nsea']:] / c['Sy'] + c['base']
    x = (np.arange(n) + 0.5) * c['dx']
    eta, zeta, _ = C.barrier_theory(c)
    names = [T('帯 1: 壁あり', 'strip 1: with the wall'), T('帯 2: 壁なし', 'strip 2: no wall')]
    for ax, dat, th in ((axh, hg, eta), (axi, hs, zeta)):
        ax.plot(x, th, color=F.THEORY, lw=0.9, zorder=3, label=T('壁なしの解', 'solution without a wall'))
        for m in (0, 1):
            ax.plot(x, dat[:, m * (W + GAP) + 1], ls='none', marker='os'[m], ms=3.6, color=F.SERIES[m], mec='white', mew=0.4, zorder=4, label=names[m])
        ax.axvline(c['n1'] * c['dx'], color=CUT, lw=1.0, ls=(0, (2, 2)), zorder=2)
        ax.set_xlim(0, 100)
        ax.set_xlabel(T('海岸線からの距離 (m)', 'distance from the coastline (m)'))
        F.grid(ax)
    axh.set_ylim(0, 0.75)
    axh.set_ylabel(T('地下水位 (m)', 'water table (m)'))
    axh.set_title(T('(e) barrier: 地下水位', '(e) barrier: water table'))
    axh.legend(loc='lower right', fontsize=7)
    axi.set_ylabel(T('淡水と塩水の界面 (m)', 'fresh-salt interface (m)'))
    axi.set_title(T('(f) barrier: 界面の標高', '(f) barrier: interface elevation'))
    axi.legend(loc='upper right', fontsize=7)


def flow():
    fig, ax = F.figure(2, 3, width=12.6, height=7.4)
    fig.subplots_adjust(hspace=0.36, wspace=0.26)
    flow_steady(ax[0, 0])
    flow_plan(ax[0, 1])
    flow_fill(ax[0, 2], ax[1, 0])
    flow_barrier(ax[1, 1], ax[1, 2])
    F.save(fig, 'flow.svg')


if __name__ == '__main__':
    if not os.path.isfile(path(mk.OUT, 'plan_mask.txt')):
        with contextlib.redirect_stdout(io.StringIO()):
            os.chdir(HERE)
            mk.main()
    setup()
    tide()
    flow()
