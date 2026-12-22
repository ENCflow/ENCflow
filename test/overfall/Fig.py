#!/usr/bin/env python3
"""test/overfall の図: 格子の段を越える・落ちる流れ(&list_enc の f_overfall)。

  python3 Fig.py        → figs/setup.svg(配置)・figs/result.svg(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の幾何(make_overfall.py)から描く。結果図は ./Run.sh の結果(result_<構成>/)を、検定
(Check_overfall.py)と同じ関数で読む。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_overfall as M  # noqa: E402
import Check_overfall as C  # noqa: E402

OV_LABEL = {0: T('f_overfall = 0(既定)', 'f_overfall = 0 (default)'), 1: 'f_overfall = 1'}
OV_COLOR = {0: F.SERIES[1], 1: F.SERIES[0]}
MARK = ('o', 's', '^')                    # 限界水深 h_c/Δx = 0.02・0.1・0.4


def channel(ax, c, title):
    """水路の縦断(セルごとに平らな地盤と、初期の水)。"""
    z, h, _, _, _ = M.column(c)
    x = (np.arange(M.NROW) - M.NPOOL + 0.5)
    z = np.array(z) - M.ZC
    F.section(ax, x[:15], z[:15] / M.DX, (z + np.array(h))[:15] / M.DX, zmin=-1.6)
    ax.set_xlim(-M.NPOOL, 7)
    ax.set_ylim(-1.6, 0.75)
    ax.set_xlabel(T('流れの向きの距離 (セル)', 'distance along the flow (cells)'))
    ax.set_ylabel(T('標高 ÷ Δx(天端が 0)', 'elevation / Δx (crest at 0)'))
    ax.set_title(title)


def setup():
    fig = F.plt.figure(figsize=(12.4, 7.0))
    gs = fig.add_gridspec(2, 8, height_ratios=[1.0, 1.05], hspace=0.42, wspace=1.35)
    a, b = fig.add_subplot(gs[0, :4]), fig.add_subplot(gs[0, 4:])
    c, d, e, f = (fig.add_subplot(gs[1, k:k + 2]) for k in (0, 2, 4, 6))

    base = dict(kind='free', p=0.5, d=1.0, hc=4.0, dir=1)
    channel(a, dict(base, n=1), T('(a) steps: 1 セルの天端(自由越流)', '(a) steps: one-cell crest (free overflow)'))
    a.plot([-M.NPOOL, 1.0], [0.6, 0.6], color=F.THEORY, lw=0.8, ls=(0, (4, 2)))
    F.dim(a, (-1.5, 0.0), (-1.5, 0.6), 'E', offset=(0.45, 0))
    F.dim(a, (-3.5, -0.5), (-3.5, 0.0), 'P', offset=(0.45, 0))
    F.dim(a, (1.35, -1.0), (1.35, 0.0), 'D', offset=(0.4, -0.25))
    F.arrow(a, (-7.4, 0.25), (-5.6, 0.25), 'q', text_xy=(-6.5, 0.3))
    F.label(a, 4.4, -0.3, T('この先は勾配 0.1。\n下流端のセルは常に空', 'slope 0.1 beyond;\nthe last cell is kept empty'), ha='center', va='center')
    channel(b, dict(base, n=3), T('(b) steps: 3 セルの天端', '(b) steps: three-cell crest'))
    F.arrow(b, (-7.4, 0.25), (-5.6, 0.25), 'q', text_xy=(-6.5, 0.3))

    # (c) 斜めの堤防(26.6°)
    kind = M.oblique_kind(1)
    col = {'P': F.WATER, 'C': F.WALL, 'B': F.GROUND}
    for j in range(M.N_OB):
        for i in range(M.N_OB):
            F.rect(c, i, M.N_OB - 1 - j, 1, 1, col[kind[j][i]])
    c.set_xlim(0, M.N_OB)
    c.set_ylim(0, M.N_OB)
    c.set_aspect('equal')
    F.label(c, 6, 16, T('池', 'pool'), ha='center', va='center')
    F.label(c, 25, 16, T('盆地\n(乾いた床)', 'basin\n(dry)'), ha='center', va='center')
    c.set_xlabel(T('セル(Δx = 10 m)', 'cell (Δx = 10 m)'))
    c.set_title(T('(c) oblique: 厚さ 1 セルの堤防\n(26.6° の領域)', '(c) oblique: one-cell levee\n(the 26.6° block)'))

    # (d) 一様な急斜面と段の見分け
    x = np.arange(8) + 0.5
    zs = -1.0 * np.arange(8)
    F.section(d, x, zs, zs + 0.3, zmin=-8.6)
    d.set_xlim(0, 8)
    d.set_ylim(-8.6, 1.4)
    d.set_xlabel(T('流れの向きの距離 (セル)', 'distance along the flow (cells)'))
    d.set_ylabel(T('標高 ÷ Δx', 'elevation / Δx'))
    d.set_title(T('(d) steps: 一様な急斜面\n(勾配 1、水深 3 m)', '(d) steps: uniform steep slope\n(slope 1, depth 3 m)'))

    # (e) 凹凸のある緩い斜面
    z = np.array(M.rough_bed())[5] - M.ZC
    x = np.arange(M.NX_RG) + 0.5
    F.section(e, x, z, np.maximum(-M.S_RG * M.DX * np.arange(M.NX_RG) + M.H_RG, z), zmin=-3.8)
    e.set_xlim(0, M.NX_RG)
    e.set_ylim(-3.8, 1.5)
    e.set_xlabel(T('流れの向きの距離 (セル)', 'distance along the flow (cells)'))
    e.set_ylabel(T('標高 (m)', 'elevation (m)'))
    e.set_title(T('(e) rough: 凹凸 ±0.3 m の斜面\n(1 行の縦断。勾配 0.01)', '(e) rough: slope with ±0.3 m bumps\n'
                  '(one row, slope 0.01)'))

    # (f) 急な谷(1 本目の谷の、谷底のまわりのセル。数字は地盤の高さ)
    ds, dr = M.VALLEYS[0][:2]
    for j in range(4):
        for i in range(-2, 3):
            z = dr * abs(i) - ds * (j - 1)
            F.rect(f, i - 0.5, j - 0.5, 1, 1, F.WATER if i == 0 else F.GROUND, ec='white', lw=1.0)
            F.label(f, i, j + 0.28, '%+.1f' % z if z else '0', ha='center', va='center')
    for i in (-1, 1):
        F.arrow(f, (0.14 * i, 1.0), (0.86 * i, 1.86), color=F.FLOW, lw=1.6)
    F.arrow(f, (0, 1.0), (0, 1.95), color=F.FLOW, lw=1.6)
    f.set_xlim(-2.5, 2.5)
    f.set_ylim(3.5, -0.5)
    f.set_aspect('equal')
    f.set_xticks(range(-2, 3))
    f.set_xticklabels([str(abs(i)) for i in range(-2, 3)])
    f.set_yticks([])
    f.set_xlabel(T('谷底からの距離 (セル)', 'distance from the valley floor (cells)'))
    f.set_ylabel(T('下流は下', 'downstream is down'))
    f.set_title(T('(f) valley: 谷底のまわりのセル\n(数字は地盤の高さ (m))', '(f) valley: cells around the floor\n'
                  '(numbers: ground level (m))'))
    F.save(fig, 'setup.svg')


def curves(ax, st, n, var, title):
    """C と、落差(var = 'd'。P/Δx = 0.5)か壁の高さ(var = 'p'。D/Δx = 1)の関係。"""
    xs = M.DROPS if var == 'd' else (0.5,) + M.WALLS
    F.band(ax, C.C_LO, C.C_HI)
    ax.axhline(1.0, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    for ov in (0, 1):
        for hc, mk in zip(M.HCS, MARK):
            y = []
            for v in xs:
                p, d = (0.5, v) if var == 'd' else (v, 1.0)
                y += [r['C'] for r in st[ov] if r['kind'] == 'free' and r['dir'] > 0
                      and (r['n'], r['p'], r['d'], r['hc']) == (n, p, d, hc)]
            ax.plot(xs, y, color=OV_COLOR[ov], lw=1.2, marker=mk, ms=5, mec='white', mew=0.6)
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_ylim(0.08, 11)
    ax.set_yticks([0.1, 0.2, 0.5, 1, 2, 5, 10])
    ax.set_yticklabels(['0.1', '0.2', '0.5', '1', '2', '5', '10'])
    ax.minorticks_off()
    ax.set_xticks(xs)
    ax.set_xticklabels(['%g' % v for v in xs])
    F.grid(ax)
    ax.set_xlabel(T('天端の先の落差 D/Δx', 'drop beyond the crest D/Δx') if var == 'd'
                  else T('手前の壁の高さ P/Δx', 'wall height in front P/Δx'))
    ax.set_ylabel(T('流量の比 C', 'discharge ratio C'))
    ax.set_title(title)


def result():
    from matplotlib.lines import Line2D
    st = [C.steps(0), C.steps(1)]
    ob = [C.oblique(0), C.oblique(1)]
    fig, ax = F.figure(2, 3, width=12.0, height=7.4)
    fig.subplots_adjust(hspace=0.40, wspace=0.30)
    curves(ax[0, 0], st, 1, 'd', T('(a) 1 セルの天端(P/Δx = 0.5)', '(a) one-cell crest (P/Δx = 0.5)'))
    curves(ax[0, 1], st, 1, 'p', T('(b) 1 セルの天端(D/Δx = 1)', '(b) one-cell crest (D/Δx = 1)'))
    curves(ax[1, 0], st, 3, 'd', T('(c) 3 セルの天端(P/Δx = 0.5)', '(c) three-cell crest (P/Δx = 0.5)'))
    curves(ax[1, 1], st, 3, 'p', T('(d) 3 セルの天端(D/Δx = 1)', '(d) three-cell crest (D/Δx = 1)'))
    hd = [Line2D([], [], color=OV_COLOR[ov], lw=1.6, label=OV_LABEL[ov]) for ov in (0, 1)]
    hd += [Line2D([], [], color=F.TEXT2, lw=0, marker=mk, ms=5, label='h_c/Δx = %g' % (hc / M.DX))
           for hc, mk in zip(M.HCS, MARK)]
    ax[1, 0].legend(handles=hd, loc='lower left', fontsize=7.5)

    # (e) 潜り
    p = ax[0, 2]
    t = np.linspace(0.3, 1.0, 400)
    p.plot(t, [C.submerged(x) for x in t], color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
           label=T('S(越えた後に速度水頭をすべて失う)', 'S (velocity head lost behind the crest)'))
    for ov in (0, 1):
        for n, mk, ls in ((1, 'o', '-'), (3, 's', (0, (1, 1)))):
            s = sorted((r['r'] * 1.5 * r['hc'] / r['E'], r['C']) for r in st[ov] if r['kind'] == 'sub' and r['n'] == n)
            p.plot([q[0] for q in s], [q[1] for q in s], color=OV_COLOR[ov], lw=1.2, ls=ls, marker=mk, ms=5,
                   mec='white', mew=0.6, label=T('%d セル、f_overfall = %d', '%d-cell crest, f_overfall = %d') % (n, ov))
    F.grid(p)
    p.set_xlim(0.3, 1.0)
    p.set_ylim(0, 3.0)
    p.set_xlabel(T('下流の水位 ÷ 上流の全水頭 t/E', 'downstream level / upstream head t/E'))
    p.set_ylabel(T('流量の比 C', 'discharge ratio C'))
    p.legend(loc='upper left', fontsize=7.5)
    p.set_title(T('(e) 潜り(P = D = 0.5Δx)', '(e) submerged (P = D = 0.5Δx)'))

    # (f) 斜めの堤防
    p = ax[1, 2]
    F.band(p, C.OB_LO, C.OB_HI, label=T('判定の幅', 'range of the check'))
    for ov in (0, 1):
        p.plot([r['angle'] for r in ob[ov]], [r['C'] for r in ob[ov]], color=OV_COLOR[ov], lw=1.2, marker='o', ms=6,
               mec='white', mew=0.6, label=OV_LABEL[ov])
    p.axhline(1.0, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    F.grid(p)
    p.set_xlim(-3, 48)
    p.set_xticks([0, 26.6, 45])
    p.set_ylim(0, 3.0)
    p.set_xlabel(T('堤防の法線と格子の軸のなす角 (度)', 'angle between the levee normal and the grid axis (deg)'))
    p.set_ylabel(T('堤防の長さあたりの流量の比 C', 'discharge ratio C per levee length'))
    p.legend(loc='center right', fontsize=7.5)
    p.set_title(T('(f) 斜めの堤防(厚さ 1 セル)', '(f) oblique levees (one cell thick)'))
    F.save(fig, 'result.svg')


if __name__ == '__main__':
    setup()
    result()
