#!/usr/bin/env python3
"""test/rockfall の図: 崩落と崖錐(f_rockfall)。

  python3 Fig.py        → figs/setup.webp・figs/setup_cone.svg(配置)、figs/rockfall.webp・figs/cone.svg(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

事前に ./Run.sh を実行しておく。配置図は make_init.py の定数と zinit.txt・zcone.txt から、結果図は各構成の
result*/Z9998.txt(地盤高)と Ht9998.txt(崖錐の厚さ。どちらも印字 4 桁)の中央の行(j = 21)を描く。
海へ出た体積は Screen_sea.log の台帳から読む。崖錐の溶食は result_talus0 → result_talus1 の Ht を
Check_talus.py と同じ式と比べる。円錐(rf_iso。§176)は save_cone*/state.dat の終端の z を
Check_cone.py の load_z で読み、斜面の勾配を同じ slope で測る。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import NX, NY, DX, ZTOP, HALF, XSEA, CONE_N, CONE_DX, CONE_H, CONE_S  # noqa: E402
import Check_cone as CC  # noqa: E402

HC, PHI = 4.0, 35.0
TANPHI = np.tan(np.radians(PHI))
JROW = 21                      # 断面を取る行(台地の中央)
TALUS = '#e8c27a'              # 崖錐の塗り
W_DIS, FRES = 0.6666667, 0.2   # 崖錐の溶食(Run.sh が Check_talus.py に渡す値)


def par(fn, name):
    with open(os.path.join(HERE, fn), encoding='utf-8') as fp:
        for ln in fp:
            m = re.match(r'\s*%s\s*=\s*([-+0-9.eE]+)' % re.escape(name), ln.split('!')[0])
            if m:
                return float(m.group(1))
    return None


def load(tag, var):
    return np.loadtxt(os.path.join(HERE, 'result' + tag, '%s9998.txt' % var))


def sea_ledger():
    """海セル版の台帳「rockfall exported to sea cells」(Screen_sea.log。Check_rockfall.py と同じく全行の和)。
    ログがなければ陸の体積減少を Z9998(印字 4 桁)から求める。"""
    fn = os.path.join(HERE, 'Screen_sea.log')
    if os.path.exists(fn):
        with open(fn, errors='ignore') as fp:
            v = re.findall(r'exported to sea cells =\s*([0-9.Ee+-]+)', fp.read())
        if v:
            return sum(float(x) for x in v)
    sw = np.loadtxt(os.path.join(HERE, 'sw_sea.txt')) > 0
    dz = load('_sea', 'Z') - np.loadtxt(os.path.join(HERE, 'zinit_sea.txt'))
    return -dz[~sw].sum() * DX * DX


def xc():
    return (np.arange(NX) + 0.5) * DX


def draw_section(ax, z, ht, z0, zmin, sea=None):
    """中央の行の断面: 基盤(z − ht)・崖錐・初期の輪郭。sea は海セルの列の真偽。"""
    x = xc()
    F.section(ax, x, z - ht, zmin=zmin)
    xs, top = F.steps(x, z)
    _, bot = F.steps(x, z - ht)
    ax.fill_between(xs, bot, top, where=top > bot + 1e-9, color=TALUS, lw=0, zorder=2)
    ax.plot(*F.steps(x, z0), color=F.THEORY, lw=0.9, ls=(0, (3, 2)), zorder=5)
    if sea is not None:
        xe = np.where(sea)[0]
        if xe.size:
            F.rect(ax, 0, zmin, (xe.max() + 1) * DX, -zmin, F.WATER, zorder=2.5)
    ax.set_xlim(0, NX * DX)
    ax.set_xlabel('x (m)')
    ax.set_ylabel('z (m)')


def setup():
    fig = F.plt.figure(figsize=(11.0, 4.3))
    gs = fig.add_gridspec(1, 3, width_ratios=[0.95, 1.15, 1.15], wspace=0.28)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])
    z0 = np.loadtxt(os.path.join(HERE, 'zinit.txt'))
    i0 = int(np.where(z0[JROW - 1] > 0)[0].min())          # 台地の西端のセル(0 始まり)
    i1 = int(np.where(z0[JROW - 1] > 0)[0].max())
    npl = i1 - i0 + 1

    # (a) 平面
    F.rect(a, 0, 0, NX * DX, NY * DX, F.GROUND, ec=F.WALL, lw=2.0)
    F.rect(a, i0 * DX, i0 * DX, npl * DX, npl * DX, F.HIGH, ec=F.GROUND_LINE, lw=0.8, zorder=2)
    F.rect(a, 0, 0, XSEA, NY * DX, F.WATER, alpha=0.55, zorder=1.5, hatch='//', ec=F.WATER_LINE, lw=0.0)
    a.plot([0, NX * DX], [(JROW - 0.5) * DX] * 2, color=F.SERIES[1], lw=1.0, ls=(0, (4, 2)), zorder=3)
    F.label(a, (i0 + npl / 2) * DX, (i0 + npl / 2 + 4) * DX,
            T('台地 z = %g m\n%d × %d セル' % (ZTOP, npl, npl), 'plateau z = %g m\n%d × %d cells' % (ZTOP, npl, npl)),
            ha='center', va='center')
    F.label(a, 5, 33, T('海セル\n(海セル版\nだけ)', 'sea cells\n(sea\nversion\nonly)'), ha='center', va='center',
            fontsize=7.5)
    F.label(a, 36, (JROW - 0.5) * DX + 1.0, T('断面', 'section'), ha='center', va='bottom', color=F.SERIES[1])
    F.label(a, 25, 4.5, T('平地 z = 0', 'plain z = 0'), ha='center', va='center')
    a.set_xlim(0, NX * DX)
    a.set_ylim(0, NY * DX)
    a.set_aspect('equal')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面(41 × 41 セル、四周は壁)', '(a) Plan (41 × 41 cells, walls)'))

    # (b) 中央の行の断面と規則
    x = xc()
    F.section(b, x, z0[JROW - 1], zmin=-1.0)
    xf = i0 * DX
    xr = (i1 + 1) * DX
    F.dim(b, (xr + 1.0, ZTOP), (xr + 1.0, ZTOP - HC), '', offset=(0, 0))
    F.note(b, xr + 1.6, ZTOP - HC / 2, '$H_c$ = 4 m', ha='left', va='center', color=F.TEXT)
    F.dim(b, (xr + 6.0, 0), (xr + 6.0, ZTOP), '', offset=(0, 0))
    F.note(b, xr + 6.6, 3.0, T('自由面\n10 m', 'free\nface\n10 m'), ha='left', va='center', color=F.TEXT)
    xt = np.linspace(xf - 9.0, xf, 10)
    b.plot(xt, TANPHI * (xt - (xf - 9.0)), color=F.SERIES[3], lw=1.2, ls=(0, (4, 2)))
    F.note(b, 0.5, 6.6, T('崖錐の\n安息角 35°\n(勾配 0.70)', 'talus\nangle of\nrepose 35°\n(0.70)'), ha='left',
           va='bottom', color=F.TEXT, fontsize=7.5)
    F.rect(b, xf, ZTOP + 0.3, 7 * DX, 0.5, F.SERIES[0], alpha=0.5, zorder=4)
    F.note(b, xf + 3.5, ZTOP + 1.0, T('窓版の窓(7 セル)', 'window (7 cells)'), ha='center', va='bottom',
           color=F.TEXT)
    F.label(b, 20.5, 5.0, T('土層 sd₀ = 20 m\n(全層が動ける)', 'soil sd₀ = 20 m\n(all movable)'), ha='center',
            va='center')
    b.set_xlim(0, NX * DX)
    b.set_ylim(-1.0, 13.5)
    b.set_xlabel('x (m)')
    b.set_ylabel('z (m)')
    b.set_title(T('(b) 中央の行の断面(初期)', '(b) Section along the middle row (initial)'))

    # (c) 張り出し版
    zu = z0[JROW - 1]
    F.section(c, x, np.minimum(zu, 8.0), zmin=-1.0)
    xs, top = F.steps(x, zu)
    c.fill_between(xs, np.minimum(top, 8.0), top, where=top > 8.0, color=F.HIGH, lw=0, zorder=2)
    c.plot([0, NX * DX], [8.0, 8.0], color=F.GROUND_LINE, lw=0.6, ls=':')
    F.label(c, 20.5, 9.0, T('キャップ z ≥ 8 m(侵食性 ×0.1)', 'cap z ≥ 8 m (erodibility ×0.1)'), ha='center',
            va='center')
    F.label(c, 20.5, 4.0, T('軟層(×1)', 'soft layer (×1)'), ha='center', va='center')
    for xx in np.arange(2.0, NX * DX, 4.0):
        F.arrow(c, (xx, 13.0), (xx, 11.2), color=F.FLOW, lw=1.0)
    F.note(c, 20.5, 13.2, T('降雨 10 mm/h(全量浸透)+ 乾式侵食', 'rain 10 mm/h (all infiltrates) + dry erosion'),
           ha='center', va='bottom', color=F.TEXT, fontsize=7.5)
    F.rect(c, xf - 1.0, -0.5, 1.0, 0.5, F.SERIES[1], alpha=0.6, zorder=4)
    F.arrow(c, (xf - 6.0, -2.0), (xf - 1.1, -0.55), color=F.TEXT2, lw=0.9)
    F.note(c, xf - 9.5, -2.2, T('脚部が $u_c$ = 0.5 m 削られると\n縁の柱が落ちる', 'the edge column falls when the\nfoot is cut by $u_c$ = 0.5 m'),
           ha='left', va='top', color=F.TEXT, fontsize=7.5)
    F.note(c, 32.0, 6.0, T('$H_c$ = 15 m\n(面の高さでは\n崩れない)', '$H_c$ = 15 m\n(no collapse\nby height)'),
           ha='left', va='center', color=F.TEXT, fontsize=7.5)
    c.set_xlim(0, NX * DX)
    c.set_ylim(-5.0, 15.0)
    c.set_xlabel('x (m)')
    c.set_ylabel('z (m)')
    c.set_title(T('(c) 張り出し版の層と降雨', '(c) Layers and rain of the undercut version'))
    F.save(fig, 'setup.webp')


def result():
    fig, axs = F.figure(2, 3, width=11.0, height=7.4)
    fig.subplots_adjust(hspace=0.45, wspace=0.28)
    z0 = np.loadtxt(os.path.join(HERE, 'zinit.txt'))[JROW - 1]
    j = JROW - 1
    panels = [('', T('(a) 標準(隣接セルの段差、60 s)', '(a) Standard (adjacent step, 60 s)')),
              ('_rc', T('(b) 窓版 rf_rc = 3 m(60 s)', '(b) Window rf_rc = 3 m (60 s)')),
              ('_face', T('(c) 支え方式 rf_fface = 0(150 s)', '(c) Support rf_fface = 0 (150 s)')),
              ('_uc', T('(d) 張り出し版 rf_uc = 0.5 m', '(d) Undercut rf_uc = 0.5 m')),
              ('_sea', T('(e) 海セル版(西が海、60 s)', '(e) Sea version (sea to the west, 60 s)'))]
    out = {}
    for ax, (tag, title) in zip(axs.ravel(), panels):
        z = load(tag, 'Z')
        ht = load(tag, 'Ht')
        out[tag] = (z, ht)
        zmin = -3.5 if tag == '_uc' else -1.0
        sea = None
        z0r = z0
        if tag == '_sea':
            sw = np.loadtxt(os.path.join(HERE, 'sw_sea.txt'))[j] > 0
            sea = sw
            z0r = np.loadtxt(os.path.join(HERE, 'zinit_sea.txt'))[j]
        draw_section(ax, z[j], ht[j], z0r, zmin, sea=sea)
        ax.set_ylim(zmin, 12.5)
        ax.set_title(title)
        F.grid(ax, axis='y')
    a, b, c, d, e, f = axs.ravel()
    # 注記(印字 4 桁の値)
    za, hta = out[''][0][j], out[''][1][j]
    F.note(a, 9.8, za[10] + 0.1, '%.2f' % za[10], ha='right', va='bottom', color=F.TEXT, fontsize=7)
    F.note(a, 8.8, za[9] + 0.1, '%.2f' % za[9], ha='right', va='bottom', color=F.TEXT, fontsize=7)
    zu = out['_uc'][0][j]
    F.note(d, 20.5, 10.2, T('台地面 %.2f m' % zu[20], 'plateau top %.2f m' % zu[20]), ha='center', va='bottom', color=F.TEXT)
    F.label(d, 4.0, zu[0] + 0.5, T('平地 %.2f m' % zu[0], 'plain %.2f m' % zu[0]), ha='left', va='bottom')
    for k in (10, 11):
        F.note(d, 9.8, zu[k] + 0.2, '%.2f' % zu[k], ha='right', va='bottom', color=F.TEXT, fontsize=7)
    vsea = sea_ledger()
    F.note(e, 5.0, 2.0, T('海セル\n(z = 0)\n海へ出た分\n%.2f m³' % vsea, 'sea cells\n(z = 0)\nto the sea\n%.2f m³' % vsea),
           ha='center', va='bottom', color=F.TEXT, fontsize=7.5)
    # 凡例(a だけ)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    hd = [Patch(fc=F.GROUND, ec=F.GROUND_LINE, label=T('地盤(z − ht)', 'ground (z − ht)')),
          Patch(fc=TALUS, label=T('崖錐 ht', 'talus ht')),
          Line2D([], [], color=F.THEORY, lw=0.9, ls=(0, (3, 2)), label=T('初期', 'initial'))]
    a.legend(handles=hd, loc='upper left', fontsize=7)

    # (f) 崖錐の溶食
    ht0 = load('_talus0', 'Ht')
    ht1 = load('_talus1', 'Ht')
    m = ht0 > 0
    hh = np.linspace(0, ht0.max() * 1.05, 50)
    f.plot(hh, np.maximum(hh - W_DIS, 0.0), color=F.THEORY, lw=1.0,
           label=T('理論 max(ht₀ − W, 0)', 'theory max(ht₀ − W, 0)'))
    ex = m & (ht0 < W_DIS)
    f.plot(ht0[ex], ht1[ex], 'o', ms=4, mfc='none', mec=F.SERIES[1], mew=1.0,
           label=T('尽きたセル %d' % ex.sum(), 'exhausted cells %d' % ex.sum()))
    rm = ht0 > W_DIS
    f.plot(ht0[rm], ht1[rm], 'o', ms=4, mfc='none', mec=F.SERIES[0], mew=1.0,
           label=T('残るセル %d' % rm.sum(), 'remaining cells %d' % rm.sum()))
    f.axvline(W_DIS, color=F.TEXT2, lw=0.7, ls=':')
    F.note(f, W_DIS + 0.03, 0.75, 'W = 0.667 m', ha='left', va='bottom')
    e1 = np.abs(ht1 - np.maximum(ht0 - W_DIS, 0.0)).max()
    dz = np.abs((load('_talus1', 'Z') - load('_talus0', 'Z')) + (1.0 - FRES) * W_DIS).max()
    F.note(f, 0.05, 1.55, T('最大差 %.1e m\n地表の低下 (1 − $f_{res}$) W = %.3f m\n(差 %.1e m)'
                            % (e1, (1 - FRES) * W_DIS, dz),
                            'max diff. %.1e m\nsurface lowering (1 − $f_{res}$) W = %.3f m\n(diff. %.1e m)'
                            % (e1, (1 - FRES) * W_DIS, dz)), ha='left', va='top', color=F.TEXT)
    f.set_xlim(0, ht0.max() * 1.05)
    f.set_ylim(-0.05, 1.6)
    f.set_xlabel(T('溶食前の崖錐 ht₀ (m)', 'talus before dissolution ht₀ (m)'))
    f.set_ylabel(T('溶食後の崖錐 ht₁ (m)', 'talus after dissolution ht₁ (m)'))
    f.legend(loc='lower right', fontsize=7.5)
    F.grid(f)
    f.set_title(T('(f) 崖錐の溶食(600 更新)', '(f) Dissolution of the talus (600 updates)'))
    F.save(fig, 'rockfall.webp')
    print('uc: plain %.4f m, top %.4f m; talus dissolution max diff %.2e m, surface diff %.2e m' % (zu[0], zu[20], e1, dz))


# 円錐の構成(Run.sh が Check_cone.py に渡す値): 名前、H_c (m)、r_c (m。0 = 隣接版)、rf_iso、題
CONES = (('cone', 1.0, 1.0, 1, T('等方の窓 $r_c$ = 1 m', 'isotropic window, $r_c$ = 1 m')),
         ('cone_sq', 1.0, 1.0, 0, T('従来の窓 $r_c$ = 1 m', 'legacy window, $r_c$ = 1 m')),
         ('cone_adj', 1.0, 0.0, 1, T('等方の隣接版', 'isotropic, adjacent')),
         ('cone_adjsq', 1.0, 0.0, 0, T('従来の隣接版', 'legacy, adjacent')),
         ('cone_rc14', 1.4, 1.4, 1, T('等方の窓 $r_c$ = 1.4 m', 'isotropic window, $r_c$ = 1.4 m')))


def iso_h(theta, rc, dx):
    """勾配 1 の平面の斜面(theta (deg) の向きに下る)で、等方の窓(§176.2)が測る自由面の高さ H_w/r_c。
    窓の半幅は n = ⌈r_c/Δx⌉。限界の勾配は S_C/iso_h(隣接版は r_c = Δx の窓と同じ)。"""
    t = np.radians(theta)
    n = max(1, math.ceil(rc / dx - 1.0e-6))
    h = np.zeros_like(t)
    for di in range(-n, n + 1):
        for dj in range(-n, n + 1):
            d = math.hypot(di, dj) * dx
            if d > 0.0:
                h = np.maximum(h, (di * np.cos(t) + dj * np.sin(t)) * dx * min(1.0, rc / d) / rc)
    return h


def setup_cone():
    fig = F.plt.figure(figsize=(11.0, 4.0))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.55, 1.0], wspace=0.12)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    z0 = np.loadtxt(os.path.join(HERE, 'zcone.txt'))
    jc = (CONE_N - 1) // 2
    x = (np.arange(CONE_N) - jc) * CONE_DX
    half = CONE_N * CONE_DX / 2.0

    # (a) 中央の行の断面(初期)と勾配の目安
    F.section(a, x, z0[jc], zmin=-2.0)
    r0 = CONE_H / CONE_S
    F.dim(a, (1.5, 0.0), (1.5, CONE_H), T('高さ\n40 m', 'height\n40 m'), offset=(3.2, -4.0))
    F.dim(a, (-r0, -1.0), (0.0, -1.0), T('半径 20 m', 'radius 20 m'), offset=(0.0, 0.0), fontsize=7.5)
    F.label(a, -21.0, 12.0, T('初期の円錐\n勾配 2(63°)', 'initial cone\nslope 2 (63°)'), ha='center', va='center')
    F.label(a, -31.0, 2.5, T('平地 z = 0', 'plain z = 0'), ha='center', va='center')
    # 勾配の目安(左上): 水平 L に対して L と 0.70 L 上がる線
    x0, y0, L = -39.0, 26.0, 12.0
    a.plot([x0, x0 + L], [y0, y0], color=F.TEXT2, lw=0.8)
    a.plot([x0, x0 + L], [y0, y0 + L], color=F.SERIES[0], lw=1.4)
    a.plot([x0, x0 + L], [y0, y0 + L * TANPHI], color=F.SERIES[3], lw=1.4, ls=(0, (4, 2)))
    F.note(a, x0 + L + 0.6, y0 + L - 0.8, T('45°: 限界の勾配\n$S_C$ = $H_c$/$r_c$ = 1', '45°: critical slope\n$S_C$ = $H_c$/$r_c$ = 1'),
           ha='left', va='bottom', color=F.TEXT, fontsize=7.5)
    F.note(a, x0 + L + 0.6, y0 + L * TANPHI + 0.6, T('35°: 崖錐の\n安息角(0.70)', '35°: talus angle\nof repose (0.70)'),
           ha='left', va='top', color=F.TEXT, fontsize=7.5)
    F.note(a, x0 + L / 2, y0 - 0.8, T('終端で期待する勾配', 'slopes expected at the end'), ha='center', va='top',
           color=F.TEXT, fontsize=7.5)
    a.set_xlim(-half, half)
    a.set_ylim(-2.0, 44.0)
    a.set_aspect('equal')
    a.set_xlabel(T('頂からの距離 x (m)', 'distance from the apex x (m)'))
    a.set_ylabel('z (m)')
    a.set_title(T('(a) 頂を通る行の断面(初期。81 × 81 セル、Δx = 1 m)',
                  '(a) Section through the apex (initial; 81 × 81 cells, Δx = 1 m)'))

    # (b) 窓の平面: 北東へ下る平面の斜面で、隅のセルの落差をどう測るか
    F.rect(b, -1.5, -1.5, 3.0, 3.0, F.WINDOW, zorder=1)
    F.cellgrid(b, -2.5, 2.5, -2.5, 2.5, color=F.GROUND_LINE, lw=0.5)
    for c in np.arange(-4.0, 4.01, 1.0):                 # 等高線 x + y = c(北東へ下る。5 × 5 セルの中だけ)
        xs = np.array([max(-2.5, c - 2.5), min(2.5, c + 2.5)])
        b.plot(xs, c - xs, color=F.HIGH, lw=0.8, ls=(0, (2, 2)), zorder=2)
    from matplotlib.patches import Circle
    b.add_patch(Circle((0, 0), 1.0, fc='none', ec=F.SERIES[0], lw=1.4, zorder=5))
    b.plot([0, 1], [0, 1], color=F.SERIES[1], lw=1.4, zorder=6)
    b.plot([0, 1], [0, 0], color=F.TEXT2, lw=1.0, zorder=6)
    b.plot([1 / math.sqrt(2.0)], [1 / math.sqrt(2.0)], marker='o', ms=5, color=F.SERIES[0], mec='white', mew=0.8,
           zorder=7)
    F.probe(b, 0.0, 0.0)
    F.probe(b, 1.0, 1.0, color=F.SERIES[1])
    F.label(b, -0.15, -0.3, 'c', ha='right', va='top', fontsize=9)
    F.label(b, 1.1, 1.08, 'm', ha='left', va='bottom', fontsize=9)
    F.label(b, -0.25, 1.22, r'$d_m$ = $\sqrt{2}\,r_c$', ha='center', va='center', fontsize=8, color=F.SERIES[1])
    F.label(b, 0.55, -0.12, '$r_c$', ha='center', va='top', fontsize=8)
    F.arrow(b, (-2.2, -2.2), (-1.6, -1.6), color=F.FLOW, lw=1.2)
    F.note(b, -1.45, -2.3, T('下り', 'down'), ha='left', va='center', color=F.FLOW, fontsize=7.5)
    F.note(b, 2.85, 2.35, T('窓(3 × 3 セル)\n半径 $r_c$ = Δx の円', 'window (3 × 3 cells)\ncircle of radius $r_c$ = Δx'),
           ha='left', va='top', color=F.TEXT, fontsize=7.5)
    F.note(b, 2.85, 1.15, T('従来: $H_w$ = $z_c$ − min $z_m$\n隅 m は $\\sqrt{2}$ $r_c$ 先なので\n対角に下る斜面を $\\sqrt{2}$ 倍に測る',
                            'legacy: $H_w$ = $z_c$ − min $z_m$\ncorner m lies $\\sqrt{2}$ $r_c$ away, so a\nslope down the diagonal reads $\\sqrt{2}$×'),
           ha='left', va='top', color=F.TEXT, fontsize=7.5)
    F.note(b, 2.85, -0.55, T('等方: 落差 × min(1, $r_c$/$d_m$)\n= 円の上の点(●)の落差\n隣接版($r_c$ = 0)は対角の\nエッジの閾値を $H_c\\sqrt{2}$ にする',
                             'isotropic: drop × min(1, $r_c$/$d_m$)\n= the drop at the point on the circle (●)\nadjacent ($r_c$ = 0): the threshold of\na diagonal edge is $H_c\\sqrt{2}$'),
           ha='left', va='top', color=F.TEXT, fontsize=7.5)
    b.set_xlim(-2.6, 7.6)
    b.set_ylim(-2.6, 2.6)
    b.set_aspect('equal')
    b.set_xticks([])
    b.set_yticks([])
    for sp in b.spines.values():
        sp.set_visible(False)
    b.set_title(T('(b) 自由面の高さの測り方(破線は等高線)', '(b) How the free-face height is measured (dashed: contours)'))
    F.save(fig, 'setup_cone.svg')


def result_cone():
    fig, axs = F.figure(2, 3, width=11.0, height=7.6)
    fig.subplots_adjust(hspace=0.32, wspace=0.26)
    jc = (CONE_N - 1) // 2
    x = (np.arange(CONE_N) - jc) * CONE_DX
    levels = [2.0, 6.0, 10.0, 14.0, 18.0, 22.0]
    th = np.arange(0.0, 45.01, 3.75)
    f = axs.ravel()[5]
    out = []
    for k, (ax, (tag, hc, rc, iso, title)) in enumerate(zip(axs.ravel(), CONES)):
        z = CC.load_z(os.path.join(HERE, 'save_' + tag))
        sc = hc / (rc if rc > 0.0 else CONE_DX)
        za = np.array(z)
        ax.contour(x, x, za, levels=levels, colors=F.SERIES[k], linewidths=1.0, zorder=3)
        from matplotlib.patches import Circle
        for lev in levels:
            if lev < za.max():
                r = sum(CC.radius(z, ang, lev) for ang in (0, 90, 180, 270)) / 4.0
                ax.add_patch(Circle((0, 0), r, fc='none', ec=F.THEORY, lw=0.6, ls=(0, (3, 2)), zorder=4))
        s = [sum(CC.slope(z, a) for a in (t, 90 - t, 90 + t, 180 - t, 180 + t, 270 - t, 270 + t, 360 - t)) / 8.0 / sc
             for t in th]
        out.append(s)
        F.label(ax, 0.0, -27.5, T('勾配/$S_C$: 軸 %.3f・対角 %.3f' % (s[0], s[-1]),
                                  'slope/$S_C$: axis %.3f, diagonal %.3f' % (s[0], s[-1])), ha='center', va='bottom',
                fontsize=7.5)
        ax.set_xlim(-30, 30)
        ax.set_ylim(-30, 30)
        ax.set_aspect('equal')
        ax.set_xlabel('x (m)')
        ax.set_ylabel('y (m)')
        ax.set_title('(%s) %s' % ('abcde'[k], title))
        F.grid(ax)
        print('%-10s top %.2f m, slope/S_C at %s deg: %s' % (tag, za.max(), ' '.join('%g' % t for t in th[::2]),
                                                            ' '.join('%.3f' % v for v in s[::2])))
    F.note(axs.ravel()[0], 0.0, 28.5, T('等高線 2, 6, …, 22 m', 'contours at 2, 6, …, 22 m'), ha='center', va='top',
           color=F.TEXT, fontsize=7.5)

    # (f) 斜面の勾配と向き(軸 0°、対角 45°。8 方位の対称な向きの平均)
    tt = np.linspace(0.0, 45.0, 181)
    hd = [f.plot(th, out[k], marker='o', ms=3.5, lw=1.0, color=F.SERIES[k], label='(%s) %s' % ('abcde'[k], c[4]))[0]
          for k, c in enumerate(CONES)]
    from matplotlib.lines import Line2D
    hd.append(Line2D([], [], color=F.THEORY, lw=0.6, ls=(0, (3, 2)),
                     label=T('(a)〜(e) 等高線の軸方向の半径の円', '(a)–(e) circle at the axis radius of the contour')))
    hd.append(f.plot(tt, 1.0 / (np.cos(np.radians(tt)) + np.sin(np.radians(tt))), color=F.THEORY, lw=1.0,
                     ls=(0, (5, 2)), label=T('従来の理論 1/(cos θ + sin θ)', 'legacy theory 1/(cos θ + sin θ)'))[0])
    hd.append(f.plot(tt, 1.0 / iso_h(tt, 1.0, CONE_DX), color=F.THEORY, lw=1.0,
                     label=T('等方の理論(窓の半幅 1)', 'isotropic theory (window half-width 1)'))[0])
    hd.append(f.plot(tt, 1.0 / iso_h(tt, 1.4, CONE_DX), color=F.THEORY, lw=1.0, ls=':',
                     label=T('等方の理論(半幅 2。$r_c$ = 1.4 m)', 'isotropic theory (half-width 2; $r_c$ = 1.4 m)'))[0])
    hd.append(F.band(f, 1.0 - CC.TOL_S, 1.0 + CC.TOL_S, label=T('等方の判定の幅 ±3 %', 'isotropic tolerance ±3 %')))
    f.set_xlim(0, 45)
    f.set_xticks([0, 15, 22.5, 30, 45])
    f.set_xticklabels(['0\n' + T('軸', 'axis'), '15', '22.5', '30', '45\n' + T('対角', 'diag.')])
    f.set_ylim(0.66, 1.13)
    f.set_xlabel(T('斜面の下る向き θ (deg)', 'direction of the slope θ (deg)'))
    f.set_ylabel(T('斜面の勾配 / $S_C$', 'slope / $S_C$'))
    F.grid(f)
    f.set_title(T('(f) 終端の斜面の勾配と向き', '(f) Final slope vs direction'))
    fig.legend(handles=hd, loc='upper center', bbox_to_anchor=(0.5, 0.0), ncol=4, fontsize=7.5, frameon=False)
    F.save(fig, 'cone.svg')


if __name__ == '__main__':
    setup()
    result()
    setup_cone()
    result_cone()
