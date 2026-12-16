#!/usr/bin/env python3
"""test/rockfall の図: 崩落と崖錐(f_rockfall)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/rockfall.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

事前に ./Run.sh を実行しておく。配置図は make_init.py の定数と zinit.txt から、結果図は各構成の
result*/Z9998.txt(地盤高)と Ht9998.txt(崖錐の厚さ。どちらも印字 4 桁)の中央の行(j = 21)を描く。
海へ出た体積は Screen_sea.log の台帳から読む。崖錐の溶食は result_talus0 → result_talus1 の Ht を
Check_talus.py と同じ式と比べる。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import NX, NY, DX, ZTOP, HALF, XSEA  # noqa: E402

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


if __name__ == '__main__':
    setup()
    result()
