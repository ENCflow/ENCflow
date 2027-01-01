#!/usr/bin/env python3
"""test/freshlens の図: 島の定常の淡水レンズと Dupuit–Ghyben–Herzberg の厳密解。

  python3 Fig.py        → figs/setup.webp(島の平面・初めの状態の断面・レンズの模式)、
                          figs/freshlens.webp(放流ポテンシャルの当てはめと断面)、
                          figs/freshlens_detail.webp(地下水位・淡水が底まで届く範囲・収束の次数・塩水の体積)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(make_input.py が書く data_freshlens/ の海域マスク。なければ make_input.py を走らせる)と param_*.txt の
値から描く。結果図は ./Run.sh の結果(result_circle/・result_circle2/・result_ellipse/ の Hg・Hgs と salt.csv)を読み、
判定の値は Check_freshlens.py の関数(fit_slope)と定数で計算する。
"""
import csv
import math
import os
import re
import runpy
import sys

import numpy as np

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from matplotlib.patches import Patch, Ellipse  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

import Check_freshlens as C  # noqa: E402

os.chdir(HERE)             # Check_freshlens はケースの直下からの相対パスで読む

SALT = F.FLOW              # 塩水(海を含む)
FRESH = F.WATER            # 淡水
RAIN = F.WATER_LINE        # 涵養の矢印
OUTSIDE = '#f6f5f2'        # 領域の外(沖の海。計算しない)
COL = {'circle': F.SERIES[0], 'ellipse': F.SERIES[1], 'circle2': F.SERIES[2]}
NAME = {'circle': T('構成 1(円)', 'case 1 (circle)'), 'ellipse': T('構成 2(楕円)', 'case 2 (ellipse)'),
        'circle2': T('構成 1b(円、Δx = 0.2 m)', 'case 1b (circle, Δx = 0.2 m)')}
D = C.H - C.BASE
PHIT = (1.0 + C.GAM) * C.GAM * D * D / 2.0      # くさびの先端の Φ


def param(name, case='circle'):
    """param_<case>.txt の name = 値 の値(注釈を除いた文字列)。"""
    with open(os.path.join(HERE, 'param_%s.txt' % case), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*' + re.escape(name) + r'\s*=\s*([^!]*)', line)
            if m:
                return m.group(1).strip()
    raise KeyError(name)


SURF = float(param('z0'))                                     # 地表 (m)
RECH = {c: float(param('prval(:,1)', c).split(',')[-1]) for c in ('circle', 'ellipse')}   # mm/h


def mask(case):
    """海域マスク(1 = 海、先頭行が北端)。なければ make_input.py で書く。"""
    path = os.path.join(HERE, 'data_freshlens', 'sw_%s.txt' % case)
    if not os.path.isfile(path):
        runpy.run_path(os.path.join(HERE, 'make_input.py'), run_name='__main__')
    return np.loadtxt(path).astype(int)


def neighbours_any(a):
    """8 近傍(格子の外を含む)のどれかが真のセル。"""
    p = np.pad(a, 1, constant_values=True)
    out = np.zeros_like(a)
    ny, nx = a.shape
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            if dj or di:
                out |= p[1 + dj:1 + dj + ny, 1 + di:1 + di + nx]
    return out


def geometry(case):
    """陸・当てはめのセル(海に接しない陸)・計算領域の海(陸に 8 近傍で接する海)と、セル中心の座標(北が +y)。"""
    A, B, nx, ny, rmmh, frame, dx = C.CASES[case]
    sea = mask(case) != 0
    land = ~sea
    inner = land & ~neighbours_any(sea)
    seadom = sea & _touch_land(land)
    x = (np.arange(nx) - nx // 2) * dx
    y = (ny // 2 - np.arange(ny)) * dx
    return dict(A=A, B=B, dx=dx, nx=nx, ny=ny, land=land, inner=inner, seadom=seadom, x=x, y=y)


def _touch_land(land):
    """陸に 8 近傍で接するセル(格子の外は陸でない)。"""
    p = np.pad(land, 1, constant_values=False)
    ny, nx = land.shape
    out = np.zeros_like(land)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            if dj or di:
                out |= p[1 + dj:1 + dj + ny, 1 + di:1 + di + nx]
    return out


def exact(phi):
    """放流ポテンシャル Φ から厳密解の水位 η と界面 ζ。"""
    phi = np.maximum(np.asarray(phi, float), 0.0)
    eta = np.where(phi <= PHIT, C.H + np.sqrt(2.0 * C.GAM * phi / (1.0 + C.GAM)),
                   C.BASE + np.sqrt(2.0 * phi + (1.0 + C.GAM) * D * D))
    zeta = np.where(phi <= PHIT, C.H - (eta - C.H) / C.GAM, C.BASE)
    return eta, zeta


def result(case):
    """Check_freshlens.fit_slope の値に、セルの配列(先頭行が北端)を足したもの。"""
    d = C.fit_slope(case, 'result_' + case)
    g = geometry(case)
    shape = (g['ny'], g['nx'])
    for key in ('eta', 'zeta', 'phi', 'rho2'):
        a = np.zeros(shape)
        for c in d['cells']:
            a[c['j'], c['i']] = c[key]
        d[key] = a
    d['zone2'] = np.zeros(shape, bool)
    for c in d['cells']:
        d['zone2'][c['j'], c['i']] = c['land'] and c['zone2']
    d.update(g)
    return d


def ledger(case):
    """塩水の台帳 salt.csv の時刻 (h) と地下の塩水の体積 (m³)。"""
    with open(os.path.join(HERE, 'result_' + case, 'salt.csv')) as f:
        rows = list(csv.DictReader(f))
    return (np.array([float(r['time_s']) for r in rows]) / 3600.0,
            np.array([float(r['vol_gw_m3']) for r in rows]))


def cells_plan(ax, g, colour):
    """平面のセルを colour(g) の色で塗る。"""
    dx = g['dx']
    for j in range(g['ny']):
        for i in range(g['nx']):
            col = colour(j, i)
            ec = F.GRID if col == OUTSIDE else 'white'
            F.rect(ax, g['x'][i] - dx / 2, g['y'][j] - dx / 2, dx, dx, col, ec=ec, lw=0.5, zorder=1)
    ax.set_aspect('equal')
    ax.set_xlim(g['x'][0] - dx / 2 - 0.02, g['x'][-1] + dx / 2 + 0.02)
    ax.set_ylim(g['y'][-1] - dx / 2 - 0.02, g['y'][0] + dx / 2 + 0.02)
    ax.set_xlabel(T('東西 x (m)', 'east-west x (m)'))
    ax.set_ylabel(T('南北 y (m)', 'north-south y (m)'))


def outline(ax, g, rho=1.0, **kw):
    kw.setdefault('color', F.THEORY)
    kw.setdefault('lw', 1.2)
    ax.add_patch(Ellipse((0, 0), 2 * g['A'] * rho, 2 * g['B'] * rho, fc='none', zorder=4, **kw))


def plan_colour(g):
    def colour(j, i):
        if g['land'][j, i]:
            return F.WINDOW if g['inner'][j, i] else F.HIGH
        return SALT if g['seadom'][j, i] else OUTSIDE
    return colour


def setup():
    fig = F.plt.figure(figsize=(11.0, 8.4))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.12, 1.0], hspace=0.26, bottom=0.12)
    top = gs[0].subgridspec(1, 2, width_ratios=[27, 49], wspace=0.14)
    bot = gs[1].subgridspec(1, 2, width_ratios=[1.0, 1.0], wspace=0.12)
    a = fig.add_subplot(top[0])
    b = fig.add_subplot(top[1])
    c = fig.add_subplot(bot[0])
    d = fig.add_subplot(bot[1])

    # (a) 構成 1 の円の島
    g = geometry('circle')
    cells_plan(a, g, plan_colour(g))
    outline(a, g)
    a.plot([g['x'][0], g['x'][-1]], [0, 0], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)), zorder=5)
    F.label(a, 0.0, 0.03, T('断面((c)・図 2 (c))', 'section ((c), Figure 2 (c))'), ha='center', va='bottom', fontsize=7.5)
    F.label(a, 0.78, 0.92, 'r = a = %.1f m' % g['A'], ha='left', va='bottom', fontsize=7.5)
    F.dim(a, (g['x'][-2] - g['dx'] / 2, g['y'][-1] - 0.0), (g['x'][-2] + g['dx'] / 2, g['y'][-1] - 0.0),
          '', color=F.TEXT)
    F.note(a, g['x'][-2] - 0.08, g['y'][-1] + 0.07, 'Δx = %.1f m' % g['dx'], ha='right', va='center', color=F.TEXT)
    a.set_title(T('(a) 構成 1: 円の島(陸 %d セル)' % g['land'].sum(), '(a) Case 1: circular island (%d land cells)'
                  % g['land'].sum()))

    # (b) 構成 2 の楕円の島
    g = geometry('ellipse')
    cells_plan(b, g, plan_colour(g))
    outline(b, g)
    rho_toe = math.sqrt(1.0 - PHIT / (RECH['ellipse'] / 3.6e6 / (2.0 * C.K * (1.0 / g['A'] ** 2 + 1.0 / g['B'] ** 2))))
    outline(b, g, rho_toe, ls=(0, (4, 2)), lw=1.1)
    b.plot([g['x'][0], g['x'][-1]], [0, 0], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)), zorder=5)
    F.label(b, -1.2, 0.03, T('断面(図 2 (d))', 'section (Figure 2 (d))'), ha='center', va='bottom', fontsize=7.5)
    F.label(b, 1.75, 0.98, 'A = %.1f m, B = %.1f m' % (g['A'], g['B']), ha='left', va='bottom', fontsize=7.5)
    F.label(b, 0.0, -0.62, T('破線: 淡水が底まで届く範囲の境(厳密解、ρ = %.2f)' % rho_toe,
                             'dashed: edge of fresh water down to the base (exact, ρ = %.2f)' % rho_toe),
            ha='center', va='center', fontsize=7.5)
    b.set_title(T('(b) 構成 2: 楕円の島(陸 %d セル)' % g['land'].sum(), '(b) Case 2: elliptical island (%d land cells)'
                  % g['land'].sum()))

    # (c) 構成 1 の東西の断面(初めの状態)と定常の界面(厳密解)
    g = geometry('circle')
    jc = g['ny'] // 2
    dx = g['dx']
    for i in range(g['nx']):
        x0 = g['x'][i] - dx / 2
        if g['land'][jc, i]:
            F.rect(c, x0, C.BASE, dx, C.H - C.BASE, SALT, zorder=1)
            F.rect(c, x0, C.H, dx, SURF - C.H, F.GROUND, zorder=1)
        elif g['seadom'][jc, i]:
            F.rect(c, x0, C.BASE, dx, C.H - C.BASE, SALT, zorder=1)
    xl = g['x'][g['land'][jc]]
    c.vlines(np.arange(g['x'][0] - dx / 2, g['x'][-1] + dx, dx)[1:-1], C.BASE, SURF, color='white', lw=0.4, zorder=2)
    c.plot([xl[0] - dx / 2, xl[-1] + dx / 2], [SURF, SURF], color=F.GROUND_LINE, lw=0.9, zorder=3)
    c.plot([g['x'][1] - dx / 2, g['x'][-2] + dx / 2], [C.BASE, C.BASE], color=F.WALL, lw=1.4, zorder=3)
    xs = np.linspace(-g['A'], g['A'], 301)
    Cc = RECH['circle'] / 3.6e6 / (2.0 * C.K * (2.0 / g['A'] ** 2))
    ee, zz = exact(Cc * (1.0 - (xs / g['A']) ** 2))
    c.plot(xs, zz, color='white', lw=2.6, zorder=4)
    c.plot(xs, zz, color=F.THEORY, lw=1.2, ls=(0, (4, 2)), zorder=5)
    F.label(c, 0.0, 0.25, T('定常の界面 ζ(厳密解)', 'steady interface ζ (exact)'), ha='center', va='center')
    for xa in xl[1::4]:
        F.arrow(c, (xa, SURF + 0.28), (xa, SURF + 0.03), color=RAIN, lw=1.2)
    F.label(c, 0.0, SURF + 0.30, T('涵養 R(構成 1・1b: %.1f mm/h、構成 2: %.0f mm/h)' % (RECH['circle'], RECH['ellipse']),
                                   'recharge R (cases 1, 1b: %.1f mm/h; case 2: %.0f mm/h)' % (RECH['circle'], RECH['ellipse'])),
            ha='center', va='bottom')
    F.label(c, 0.0, C.H - 0.12, T('塩水(初めは海面まで全層)', 'salt water (at the start, up to sea level)'),
            ha='center', va='center', color='white', bbox=dict(fc=SALT, ec='none', pad=0.5))
    F.label(c, g['x'][0] - dx / 2, C.H + 0.05, T('海 H = %.2f m' % C.H, 'sea H = %.2f m' % C.H), ha='left', va='bottom')
    F.dim(c, (xl[-3], C.BASE), (xl[-3], SURF), T('土層\n%.2f m' % (SURF - C.BASE), 'soil\n%.2f m' % (SURF - C.BASE)))
    F.label(c, 0.0, C.BASE - 0.03, T('帯水層の底 0 m(不透水)', 'aquifer base 0 m (impermeable)'), ha='center', va='top')
    c.set_xlim(g['x'][0] - dx / 2, g['x'][-1] + dx / 2)
    c.set_ylim(-0.17, SURF + 0.5)
    c.set_xlabel(T('東西 x (m)', 'east-west x (m)'))
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    c.set_title(T('(c) 構成 1 の東西の断面(初めの状態)', '(c) East-west section of case 1 (at the start)'))

    # (d) レンズの模式(縦を誇張。γ を大きくして描く)
    gam, Hs, Cs, L = 0.25, 0.6, 0.1, 1.0
    phit = (1 + gam) * gam * Hs * Hs / 2
    xs = np.linspace(-L, L, 401)
    phi = Cs * (1 - (xs / L) ** 2)
    eta = np.where(phi <= phit, Hs + np.sqrt(2 * gam * phi / (1 + gam)), np.sqrt(2 * phi + (1 + gam) * Hs * Hs))
    zeta = np.where(phi <= phit, Hs - (eta - Hs) / gam, 0.0)
    top_ = 0.98
    d.fill_between([-1.35, -L], 0, Hs, color=SALT, lw=0)
    d.fill_between([L, 1.35], 0, Hs, color=SALT, lw=0)
    d.fill_between(xs, 0, zeta, color=SALT, lw=0)
    d.fill_between(xs, zeta, eta, color=FRESH, lw=0)
    d.fill_between(xs, eta, top_, color=F.GROUND, lw=0)
    d.plot(xs, eta, color=F.WATER_LINE, lw=1.2)
    d.plot([-1.35, 1.35], [0, 0], color=F.WALL, lw=1.4)
    d.plot([-1.35, -L], [Hs, Hs], color=F.WATER_LINE, lw=1.0)
    d.plot([L, 1.35], [Hs, Hs], color=F.WATER_LINE, lw=1.0)
    d.plot([-L, L], [Hs, Hs], color=F.TEXT2, lw=0.8, ls=(0, (4, 2)))
    xt = L * math.sqrt(1 - phit / Cs)
    for s in (-1, 1):
        d.plot([s * xt], [0.0], marker='o', ms=4.5, color=F.TEXT, mec='white', zorder=6)
    F.label(d, -1.33, -0.05, T('先端 $\\Phi = (1+\\gamma)\\gamma(H-b)^2/2$', 'toe $\\Phi = (1+\\gamma)\\gamma(H-b)^2/2$'),
            ha='left', va='top')
    d.annotate('', xy=(-xt, -0.01), xytext=(-xt, -0.06), arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.8))
    F.label(d, 0.0, 0.33, T('淡水が底まで届く\n$\\Phi = ((\\eta-b)^2 - (1+\\gamma)(H-b)^2)/2$',
                            'fresh water down to the base\n$\\Phi = ((\\eta-b)^2 - (1+\\gamma)(H-b)^2)/2$'),
            ha='center', va='center', bbox=dict(fc=FRESH, ec='none', pad=0.5))
    F.label(d, 1.33, -0.05, T('界面が底より上(くさび)\n$\\Phi = (1+\\gamma)(\\eta-H)^2/(2\\gamma)$、$\\zeta = H - (\\eta-H)/\\gamma$',
                              'interface above the base (wedge)\n$\\Phi = (1+\\gamma)(\\eta-H)^2/(2\\gamma)$, $\\zeta = H - (\\eta-H)/\\gamma$'),
            ha='right', va='top')
    d.annotate('', xy=(0.86, 0.22), xytext=(0.86, -0.04), arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.8))
    F.label(d, -1.32, Hs + 0.03, '$H$', ha='left', va='bottom')
    F.label(d, -0.28, eta[200] - 0.005, '$\\eta$', ha='center', va='top', bbox=dict(fc=FRESH, ec='none', pad=0.3))
    F.label(d, -0.86, 0.36, '$\\zeta$', ha='center', va='center', bbox=dict(fc=FRESH, ec='none', pad=0.3))
    F.label(d, 1.32, 0.02, '$b$', ha='right', va='bottom', color='white', bbox=dict(fc=SALT, ec='none', pad=0.3))
    F.label(d, -L, top_ - 0.02, T('海岸 $\\Phi = 0$', 'coast $\\Phi = 0$'), ha='center', va='top')
    d.plot([-L, -L], [Hs, top_ - 0.09], color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    for xa in np.linspace(-0.7, 0.7, 5):
        F.arrow(d, (xa, top_ + 0.13), (xa, top_ + 0.01), color=RAIN, lw=1.2)
    F.label(d, 0.0, top_ + 0.14, T('涵養 R', 'recharge R'), ha='center', va='bottom')
    d.set_xlim(-1.35, 1.35)
    d.set_ylim(-0.36, top_ + 0.3)
    d.set_xticks([])
    d.set_yticks([])
    for sp in ('left', 'bottom'):
        d.spines[sp].set_visible(False)
    d.set_title(T('(d) 定常のレンズと放流ポテンシャル Φ(模式。縦を誇張)', '(d) Steady lens and discharge potential Φ (sketch, exaggerated)'))

    handles = [Patch(color=SALT, label=T('塩水(海を含む。海は陸に接する 1 セル幅だけ計算)',
                                         'salt water (incl. the sea; only the sea 1 cell wide next to land is computed)')),
               Patch(color=FRESH, label=T('淡水', 'fresh water')),
               Patch(color=F.GROUND, label=T('土層(不飽和)', 'soil (unsaturated)')),
               Patch(color=F.HIGH, label=T('海に接する陸のセル(当てはめの外)', 'land cells next to the sea (not fitted)')),
               Patch(color=F.WINDOW, label=T('当てはめのセル(判定 1〜3)', 'cells used in the fit (criteria 1–3)')),
               Patch(fc=OUTSIDE, ec=F.GRID, label=T('領域の外(沖の海)', 'outside the domain (open sea)')),
               Line2D([], [], color=F.THEORY, lw=1.2, label=T('島の輪郭(実線)', 'island outline (solid)'))]
    fig.legend(handles=handles, loc='lower center', ncol=3, bbox_to_anchor=(0.5, -0.01), fontsize=8)
    F.save(fig, 'setup.webp')


def section(ax, d, title, Cc):
    """東西の断面(真ん中の行): 計算の塩水・淡水をセルごとに塗り、厳密解の η・ζ を線で重ねる。"""
    jc = d['ny'] // 2
    dx = d['dx']
    for i in range(d['nx']):
        x0 = d['x'][i] - dx / 2
        if d['land'][jc, i]:
            z = max(d['zeta'][jc, i], C.BASE)
            e = max(d['eta'][jc, i], z)
            F.rect(ax, x0, C.BASE, dx, z - C.BASE, SALT, zorder=1)
            F.rect(ax, x0, z, dx, e - z, FRESH, zorder=1)
            F.rect(ax, x0, e, dx, SURF - e, F.GROUND, zorder=1)
        elif d['seadom'][jc, i]:
            F.rect(ax, x0, C.BASE, dx, C.H - C.BASE, SALT, zorder=1)
    ax.vlines(np.arange(d['x'][0] - dx / 2, d['x'][-1] + dx, dx)[1:-1], C.BASE, SURF, color='white', lw=0.3, zorder=2)
    xs = np.linspace(-d['A'], d['A'], 401)
    ee, zz = exact(Cc * (1.0 - (xs / d['A']) ** 2))
    for v, ls in ((zz, '-'), (ee, '-')):
        ax.plot(xs, v, color='white', lw=2.4, zorder=4)
        ax.plot(xs, v, color=F.THEORY, lw=1.1, ls=ls, zorder=5)
    ax.plot([d['x'][1] - dx / 2, d['x'][-2] + dx / 2], [C.BASE, C.BASE], color=F.WALL, lw=1.4, zorder=3)
    ax.set_xlim(d['x'][0] - dx / 2, d['x'][-1] + dx / 2)
    ax.set_ylim(-0.03, SURF + 0.02)
    ax.set_xlabel(T('東西 x (m)', 'east-west x (m)'))
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ax.set_title(title)


def lens(R):
    """図 2: 放流ポテンシャルの当てはめと東西の断面(判定 1〜4)。"""
    fig, ax = F.figure(2, 2, width=11.0, height=7.4)
    fig.subplots_adjust(hspace=0.36, wspace=0.2)
    a, b, c, d = ax.ravel()

    # (a) Φ/C と ρ²(両方の島。厳密解は共通の直線)
    for case in ('circle', 'ellipse'):
        r = R[case]
        inner = r['inner']
        coast = r['land'] & ~inner
        a.plot(r['rho2'][inner], r['phi'][inner] / r['C'], 'o', ms=2.6, color=COL[case], mew=0,
               label=T('%s 当てはめのセル(%d)' % (NAME[case], inner.sum()), '%s, fitted cells (%d)' % (NAME[case], inner.sum())))
        a.plot(r['rho2'][coast], r['phi'][coast] / r['C'], 'o', ms=3.4, mfc='none', mec=COL[case], mew=0.8,
               label=T('%s 海に接するセル(%d)' % (NAME[case], coast.sum()), '%s, cells next to the sea (%d)' % (NAME[case], coast.sum())))
    rr = np.linspace(0, 1.05, 50)
    a.plot(rr, 1 - rr, color=F.THEORY, lw=1.3, label=T('厳密解 Φ/C = 1 − ρ²', 'exact Φ/C = 1 − ρ²'), zorder=0)
    a.set_xlim(0, 1.05)
    a.set_ylim(-0.02, 1.08)
    a.set_xlabel(T('ρ² = x²/A² + y²/B²', 'ρ² = x²/A² + y²/B²'))
    a.set_ylabel(T('放流ポテンシャル Φ / C', 'discharge potential Φ / C'))
    a.set_title(T('(a) 放流ポテンシャル(600 時間・60 時間)', '(a) Discharge potential (600 h, 60 h)'))
    a.legend(loc='upper right', fontsize=7.5)
    F.grid(a)

    # (b) 厳密解からの差と当てはめの直線(判定 1・2)
    for case in ('circle', 'ellipse'):
        r = R[case]
        inner = r['inner']
        dev = r['phi'] / r['C'] - (1 - r['rho2'])
        b.plot(r['rho2'][inner], dev[inner] * 100, 'o', ms=2.6, color=COL[case], mew=0,
               label=T('%s: c1/C = %.4f(%+.2f %%)、残差 / C = %.1e' % (NAME[case], r['c1'] / r['C'], (r['c1'] / r['C'] - 1) * 100,
                                                                    r['rms'] / r['C']),
                       '%s: c1/C = %.4f (%+.2f %%), residual / C = %.1e' % (NAME[case], r['c1'] / r['C'],
                                                                          (r['c1'] / r['C'] - 1) * 100, r['rms'] / r['C'])))
        b.plot(rr, (r['c0'] / r['C'] - r['c1'] / r['C'] * rr - (1 - rr)) * 100, color=COL[case], lw=1.3, ls=(0, (4, 2)))
    b.plot([], [], color=F.TEXT2, lw=1.3, ls=(0, (4, 2)), label=T('当てはめの直線', 'fitted line'))
    b.axhline(0, color=F.THEORY, lw=1.0, label=T('厳密解', 'exact'))
    b.set_xlim(0, 1.05)
    b.set_ylim(-3.1, 6.4)
    b.set_xlabel(T('ρ²', 'ρ²'))
    b.set_ylabel(T('(Φ − 厳密解) / C (%)', '(Φ − exact) / C (%)'))
    b.set_title(T('(b) 厳密解からの差(当てはめのセル)', '(b) Difference from the exact solution (fitted cells)'))
    b.legend(loc='lower right', fontsize=7.5)
    F.grid(b)

    # (c)(d) 東西の断面
    for ax_, case, ttl in ((c, 'circle', T('(c) 構成 1 の東西の断面(600 時間)', '(c) East-west section of case 1 (600 h)')),
                           (d, 'ellipse', T('(d) 構成 2 の東西の断面(60 時間)', '(d) East-west section of case 2 (60 h)'))):
        r = R[case]
        section(ax_, r, ttl, r['C'])
        ce = r['centre']
        eta_c = float(exact(r['C'])[0])
        F.label(ax_, 0.0, 0.985, T('中央の η − H: 計算 %.2f cm、厳密解 %.2f cm(%+.1f %%)'
                                   % ((ce['eta'] - C.H) * 100, (eta_c - C.H) * 100, ((ce['eta'] - C.H) / (eta_c - C.H) - 1) * 100),
                                   'central η − H: computed %.2f cm, exact %.2f cm (%+.1f %%)'
                                   % ((ce['eta'] - C.H) * 100, (eta_c - C.H) * 100, ((ce['eta'] - C.H) / (eta_c - C.H) - 1) * 100)),
                ha='center', va='top', bbox=dict(fc=F.GROUND, ec='none', pad=0.5))
    F.label(c, 0.0, 0.2, T('界面 ζ: 中央で計算 %.3f m、厳密解 %.3f m' % (R['circle']['centre']['zeta'], float(exact(R['circle']['C'])[1])),
                           'interface ζ at the centre: computed %.3f m, exact %.3f m' % (R['circle']['centre']['zeta'],
                                                                                        float(exact(R['circle']['C'])[1]))),
            ha='center', va='center', color='white', bbox=dict(fc=SALT, ec='none', pad=0.5))
    F.label(d, 0.0, 0.42, T('淡水が底まで届く', 'fresh water down to the base'), ha='center', va='center',
            bbox=dict(fc=FRESH, ec='none', pad=0.5))
    F.label(d, 1.62, 0.27, T('塩水のくさび', 'salt wedge'), ha='center', va='center', fontsize=7.5)
    d.annotate('', xy=(2.07, 0.12), xytext=(1.85, 0.24), arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.8))
    F.save(fig, 'freshlens.webp')


def detail(R):
    """図 3: 地下水位の盛り上がり・淡水が底まで届く範囲・収束の次数・塩水の体積が落ち着くまで(判定 5・6 ほか)。"""
    fig = F.plt.figure(figsize=(11.0, 7.8))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.2, 1.0], hspace=0.36, wspace=0.2)
    e, f, g, h = [fig.add_subplot(gs[k // 2, k % 2]) for k in range(4)]

    # (a) 東西の断面の η − H の厳密解との比(判定に使わない)
    for case in ('circle', 'ellipse'):
        r = R[case]
        jc = r['ny'] // 2
        xs, vs = [], []
        for i in range(r['nx']):
            if not r['land'][jc, i]:
                continue
            x = r['x'][i]
            ee = float(exact(r['C'] * (1 - (x / r['A']) ** 2))[0])
            if ee - C.H < 1e-9:
                continue
            xs.append(x / r['A'])
            vs.append(((r['eta'][jc, i] - C.H) / (ee - C.H) - 1) * 100)
        e.plot(xs, vs, 'o-', ms=3, lw=0.9, color=COL[case], label=NAME[case])
    e.axhline(0, color=F.THEORY, lw=1.0, label=T('厳密解', 'exact'))
    e.set_xlim(-1.05, 1.05)
    e.set_ylim(-1, 10)
    e.set_xlabel(T('x / A(東西の断面)', 'x / A (east-west section)'))
    e.set_ylabel(T('η − H の厳密解との差 (%)', 'η − H relative to the exact solution (%)'))
    e.set_title(T('(a) 地下水位の盛り上がり(判定に使わない)', '(a) Rise of the water table (not judged)'))
    e.legend(loc='upper center', fontsize=7.5)
    F.grid(e)

    # (b) 構成 2: 淡水が底まで届くセルと厳密解の範囲(判定 5)
    r = R['ellipse']
    rho2_toe = 1.0 - PHIT / r['C']
    extra = r['zone2'] & (r['rho2'] >= rho2_toe)

    def colour(j, i):
        if r['land'][j, i]:
            return FRESH if r['zone2'][j, i] else F.GROUND
        return SALT if r['seadom'][j, i] else OUTSIDE
    cells_plan(f, r, colour)
    outline(f, r)
    outline(f, r, math.sqrt(rho2_toe), ls=(0, (4, 2)), lw=1.2)
    jj, ii = np.nonzero(extra)
    f.plot(r['x'][ii], r['y'][jj], '.', ms=3.5, color=F.TEXT, zorder=6)
    want = int(((r['rho2'] < rho2_toe) & r['land']).sum())
    got = int(r['zone2'].sum())
    F.label(f, 0.0, 0.0, T('計算 %d セル / 厳密解の範囲 %d セル(%+.1f %%)' % (got, want, (got / want - 1) * 100),
                           'computed %d cells / exact %d cells (%+.1f %%)' % (got, want, (got / want - 1) * 100)),
            ha='center', va='center', fontsize=7.5)
    f.set_title(T('(b) 構成 2: 淡水が底まで届くセル(判定 5)', '(b) Case 2: cells with fresh water down to the base (criterion 5)'))
    f.legend(handles=[Patch(color=FRESH, label=T('淡水が底まで届く(界面が底から 2 mm 以内)', 'fresh water down to the base (within 2 mm)')),
                      Patch(color=F.GROUND, label=T('界面が底より上', 'interface above the base')),
                      Line2D([], [], color=F.THEORY, lw=1.2, ls=(0, (4, 2)), label=T('厳密解の範囲の境', 'exact edge')),
                      Line2D([], [], color=F.TEXT, marker='.', ls='none', label=T('厳密解の範囲の外で底まで届くセル(%d)' % extra.sum(),
                                                                                    'extra cells outside the exact edge (%d)' % extra.sum()))],
             loc='upper center', bbox_to_anchor=(0.5, -0.17), ncol=2, fontsize=7.5)
    f.set_anchor('N')

    # (c) 収束の次数(判定 1・6)
    e1 = R['circle']['c1'] / R['circle']['C'] - 1
    e2 = R['circle2']['c1'] / R['circle2']['C'] - 1
    lo, hi = C.TOL['order']
    tol1 = C.TOL['slope']['circle']
    g.fill_between([0.088, 0.112], -tol1 * 100, tol1 * 100, color=F.BAND, lw=0, label=T('判定 1 の許容(±4 %)', 'criterion 1 tolerance (±4 %)'))
    g.fill_between([0.188, 0.212], hi * e1 * 100, lo * e1 * 100, color=F.BAND, lw=0)
    F.note(g, 0.218, (hi + lo) / 2 * e1 * 100, T('判定 6 の範囲\n(誤差の比 %.1f〜%.0f)' % (lo, hi), 'criterion 6 range\n(error ratio %.1f–%.0f)' % (lo, hi)),
           ha='left', va='center', color=F.TEXT)
    xx = np.array([0.0, 0.22])
    g.plot(xx, e1 / 0.1 * xx * 100, color=F.THEORY, lw=1.0, ls=(0, (2, 2)), label=T('一次の収束(Δx に比例)', 'first order (proportional to Δx)'))
    g.plot([0.1, 0.2], [e1 * 100, e2 * 100], color=F.TEXT2, lw=0.8, zorder=3)
    g.plot([0.1], [e1 * 100], 'o', ms=6, color=COL['circle'], label=T('構成 1(Δx = 0.1 m)', 'case 1 (Δx = 0.1 m)'), zorder=4)
    g.plot([0.2], [e2 * 100], 'o', ms=6, color=COL['circle2'], label=T('構成 1b(Δx = 0.2 m)', 'case 1b (Δx = 0.2 m)'), zorder=4)
    F.label(g, 0.114, e1 * 100 + 0.2, '%+.2f %%' % (e1 * 100), ha='left', va='bottom')
    F.label(g, 0.186, e2 * 100 - 0.35, T('%+.2f %%(比 %.2f)' % (e2 * 100, e2 / e1), '%+.2f %% (ratio %.2f)' % (e2 * 100, e2 / e1)),
            ha='right', va='top')
    g.axhline(0, color=F.THEORY, lw=1.0)
    g.set_xlim(0, 0.3)
    g.set_ylim(-10, 5)
    g.set_xlabel(T('格子幅 Δx (m)', 'grid spacing Δx (m)'))
    g.set_ylabel(T('傾きの誤差 c1/C − 1 (%)', 'slope error c1/C − 1 (%)'))
    g.set_title(T('(c) 円の島の傾きの誤差と格子(判定 1・6)', '(c) Slope error of the circle and grid spacing (criteria 1, 6)'))
    g.legend(loc='upper right', fontsize=7.5)
    F.grid(g)

    # (d) 地下の塩水の体積が落ち着くまで(salt.csv)
    for case in ('circle', 'ellipse'):
        t, v = ledger(case)
        rel = (v[1:-1] - v[-1]) / v[-1]
        h.plot(t[1:-1], rel, 'o-', ms=3, lw=0.9, color=COL[case], label=NAME[case])
        F.label(h, t[-2], rel[-1] / 1.8, '%.0e' % rel[-1], ha='center', va='top', fontsize=7.5)
    h.set_xscale('log')
    h.set_yscale('log')
    h.set_xlim(4, 900)
    h.set_ylim(1e-7, 30)
    h.set_xlabel(T('時刻 (h)', 'time (h)'))
    h.set_ylabel(T('最後の出力の体積との差 / 最後の体積', '(volume − last volume) / last volume'))
    h.set_title(T('(d) 地下の塩水の体積が落ち着くまで', '(d) Settling of the subsurface salt volume'))
    h.legend(loc='upper right', fontsize=7.5)
    F.grid(h)
    F.save(fig, 'freshlens_detail.webp')


if __name__ == '__main__':
    setup()
    RES = {c: result(c) for c in ('circle', 'circle2', 'ellipse')}
    lens(RES)
    detail(RES)
