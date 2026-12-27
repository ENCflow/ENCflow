#!/usr/bin/env python3
"""test/openside の図: 開いた辺と格子の枠。

  python3 Fig.py        → figs/setup.svg(配置)・figs/result.svg(池に残る水の量と、海のある岸の流れ)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の条件(make_openside.py)から描く。結果の図は ./Run.sh の結果(result_<構成>/)を、検定(Check_openside.py)と
同じ関数で読む。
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
import make_openside as M  # noqa: E402
import Check_openside as C  # noqa: E402

OUT = '#f1f0ec'                                                   # 計算しないセル


def cells(ax, m, color):
    """セルを並べる(行は北から)。color(値) が塗りの色"""
    ny, nx = len(m), len(m[0])
    for j, r in enumerate(m):
        for i, v in enumerate(r):
            F.rect(ax, i, -j - 1, 1, 1, color(v), ec=F.GRID, lw=0.5)
    ax.plot([0, nx, nx, 0, 0], [0, 0, -ny, -ny, 0], color=F.TEXT, lw=1.2, zorder=6)
    ax.set_xlim(-0.6, nx + 0.6)
    ax.set_ylim(-ny - 0.6, 0.6)
    ax.set_aspect('equal')
    ax.axis('off')


def opened(ax, nx, ny, text):
    """東の開いた辺"""
    ax.plot([nx, nx], [0, -ny], color=F.SERIES[1], lw=3.0, zorder=7)
    ax.text(nx, 0.9, text, ha='right', va='bottom', fontsize=8, color=F.TEXT)


def setup():
    fig, axes = F.figure(2, 2, width=11.0, height=5.2, gridspec_kw=dict(wspace=0.06, hspace=0.42))
    water = lambda v: F.WATER if v else OUT                       # noqa: E731
    for ax, name, title in ((axes[0, 0], 'still_e1', T('(a) 静止した水。有効なセルは開いた辺から離れている', '(a) Still water: the valid cells are away from the open side')),
                            (axes[0, 1], 'drain_e', T('(b) 口だけで開いた辺に届く池', '(b) Basin that reaches the open side only through its mouth'))):
        m = M.mask(name)
        cells(ax, m, water)
        opened(ax, len(m[0]), len(m), T('開いた辺(東)', 'open side (east)'))
        ax.set_title(title, pad=14)
        F.label(ax, M.NV / 2, -M.NW / 2, T('有効なセル(水深 1 m)', 'valid cells (depth 1 m)'), ha='center', va='center')
        if name[:5] == 'still':
            F.label(ax, (M.NV + M.NL) / 2, -M.NW / 2, T('計算しないセル', 'cells not computed'), ha='center', va='center')
    ax = axes[1, 0]
    nx, ny = M.size('sea')
    cells(ax, [[2 if i >= nx - M.SEA_N else 1 for i in range(nx)]] * ny, lambda v: {1: F.WATER, 2: '#7fb2ee'}[v])
    F.arrow(ax, (3.2, -2.2), (6.8, -4.0), color=F.FLOW, lw=1.8)
    F.label(ax, 7.2, -2.4, T('初めの流速', 'initial velocity'), ha='left')
    F.label(ax, nx - M.SEA_N / 2, -ny / 2, T('海の\nセル', 'sea\ncells'), ha='center', va='center')
    ax.plot([0, nx], [-ny / 2] * 2, color=F.TEXT, lw=1.2, ls=(0, (4, 3)), zorder=8)
    F.label(ax, 1.0, -ny / 2 - 1.0, T('2 ランクの帯の境', 'border between 2 ranks'), ha='left', va='center')
    ax.set_title(T('(c) 海のある岸。岸に沿っては一様', '(c) Coast with sea cells, uniform along the coast'), pad=14)
    ax = axes[1, 1]
    nx, ny = M.size('line_x')
    cells(ax, [[1] * nx], water)
    F.arrow(ax, (-2.6, -0.5), (-0.1, -0.5), T('流入', 'inflow'), text_xy=(-1.4, -1.9))
    F.label(ax, nx / 2, -1.9, T('流量 %g m³/s を %g 秒間', '%g m³/s for %g s') % (M.LINE_Q, M.LINE_T), ha='center', va='bottom')
    ax.set_xlim(-3.0, nx + 0.6)
    ax.set_ylim(-M.size('sea')[1] - 0.6, 0.6)
    ax.set_title(T('(d) 1 行だけの格子への区間流入', '(d) Section inflow into a grid of one row'), pad=14)
    F.save(fig, 'setup.svg')


def result():
    fig, (a, b) = F.figure(1, 2, width=11.0, height=3.9, gridspec_kw=dict(width_ratios=[1.0, 1.25], wspace=0.24))
    # (a) 池に残る水の量(4 つの向き)
    names = {'w': T('西', 'west'), 'e': T('東', 'east'), 'n': T('北', 'north'), 's': T('南', 'south')}
    v = [C.drain(c) for c in M.DRAIN]
    a.bar(range(4), v, width=0.55, color=F.SERIES[0])
    for i, q in enumerate(v):
        a.text(i, q + 0.012, '%.4f' % q, ha='center', va='bottom', fontsize=8, color=F.TEXT)
    a.set_xticks(range(4), [names[c[-1]] for c in M.DRAIN])
    a.set_ylim(0, 1.12)
    a.set_title(T('(a) 60 秒後に池に残る水 ÷ 初めの水', '(a) Water left in the basin after 60 s over the initial water'))
    a.set_xlabel(T('口のある辺', 'side with the mouth'))
    F.grid(a, 'y')
    # (b) 海のある岸: 岸に直交する断面の流速(どの行も同じ)
    nx = M.size('sea')[0]
    n = nx - M.SEA_N                                              # 海のセルは水位を与えるだけなので、流速は描かない
    U, V = (np.array(C.field('sea', q))[:, :n] for q in 'uv')
    x = (np.arange(n) + 0.5) * M.DX
    b.axvspan(n * M.DX, nx * M.DX, color='#dbe9fa', lw=0, zorder=0)
    b.text((n + M.SEA_N / 2) * M.DX, 0.02, T('海のセル', 'sea cells'), ha='center', va='bottom', fontsize=8, transform=b.get_xaxis_transform())
    for q, k, t in ((U, 0, T('東向き', 'eastward')), (V, 1, T('南向き', 'southward'))):
        for j, r in enumerate(q):
            b.plot(x, r, color=F.SERIES[k], lw=1.3, marker='os'[k], ms=3.6, mec='white', mew=0.4, label=t if j == 0 else None)
    b.set_xlim(0, nx * M.DX)
    b.set_title(T('(b) 海のある岸の、60 秒後の流速(8 行を重ねて描く)', '(b) Velocity at the coast after 60 s (all eight rows drawn)'))
    b.set_xlabel(T('西の辺からの距離 (m)', 'distance from the west side (m)'))
    b.set_ylabel(T('流速 (m/s)', 'velocity (m/s)'))
    b.legend(loc='best')
    F.grid(b)
    F.save(fig, 'result.svg')


if __name__ == '__main__':
    setup()
    result()
