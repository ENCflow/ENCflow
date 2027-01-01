#!/usr/bin/env python3
"""test/tidebasin の図: 海のセル・水位規定セルに面した小さな海盆の潮汐。

  python3 Fig.py        → figs/setup.svg(配置と、与える水位)・figs/result.svg(岸に沿う流れ・流量・行の間の差)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の条件(make_tidebasin.py)から描く。結果の図は ./Run.sh の結果(result_<構成>/)を、検定(Check_tidebasin.py)と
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
import make_tidebasin as M  # noqa: E402
import Check_tidebasin as C  # noqa: E402

SEA = '#7fb2ee'
NAME = {'sea_n': T('海のセル・側方 Neumann(sea_n)', 'sea cells, lateral Neumann (sea_n)'),
        'stage_n': T('水位規定セル・側方 Neumann(stage_n)', 'prescribed level, lateral Neumann (stage_n)'),
        'sea_p': T('海のセル・周期境界(sea_p)', 'sea cells, periodic (sea_p)'),
        'stage_p': T('水位規定セル・周期境界(stage_p)', 'prescribed level, periodic (stage_p)')}
STYLE = {'sea_n': '-', 'stage_n': (0, (5, 2)), 'sea_p': (0, (2, 1.5)), 'stage_p': (0, (1, 1.5))}


def setup():
    fig, (a, b, c) = F.figure(1, 3, width=11.6, height=3.5, gridspec_kw=dict(width_ratios=[1.75, 0.8, 1.15], wspace=0.34))
    # (a) 平面
    L, W, dx = M.NXB * M.DX, M.NY * M.DX, M.DX
    F.rect(a, 0, 0, L, W, F.WATER)
    F.rect(a, L, 0, M.NSEA * dx, W, SEA, ec=F.TEXT, lw=0.8, zorder=2)
    F.cellgrid(a, 0, L + M.NSEA * dx, 0, W, dx, dx, color='white', lw=0.4)
    a.plot([0, 0], [0, W], color=F.WALL, lw=3.0, zorder=5)
    a.plot([L + M.NSEA * dx] * 2, [0, W], color=F.WALL, lw=3.0, zorder=5)
    for y in (0, W):
        a.plot([0, L + M.NSEA * dx], [y, y], color=F.SERIES[1], lw=2.0, ls=(0, (4, 2)), zorder=5)
    for y in (0.28, 0.72):
        a.annotate('', xy=(L - 4, W * y), xytext=(L - 44, W * y), zorder=6,
                   arrowprops=dict(arrowstyle='<|-|>', color=F.FLOW, lw=1.6, shrinkA=0, shrinkB=0, mutation_scale=11))
    F.label(a, L / 2 - 8, W / 2, T('海盆 30 × 8 セル(5 m)\n平均の水深 2 m', 'basin, 30 × 8 cells (5 m)\nmean depth 2 m'), ha='center', va='center')
    F.label(a, -4, W / 2, T('壁', 'wall'), ha='right', va='center')
    F.label(a, L + M.NSEA * dx + 3, W / 2, T('水位を\n与える列', 'given\nlevel'), ha='left', va='center')
    F.label(a, L * 0.45, W + 6, T('北の辺: 側方 Neumann か周期境界', 'north side: lateral Neumann or periodic'), ha='center', va='center')
    F.label(a, L * 0.45, -6, T('南の辺: 同上', 'south side: the same'), ha='center', va='center')
    a.set_xlim(-16, L + 44)
    a.set_ylim(-14, W + 14)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面', '(a) Plan'))
    # (b) 底のむら
    y = np.arange(M.NY)
    b.axvline(0, color=F.TEXT2, lw=0.8)
    b.plot([100 * (M.bed(j) + M.H0) for j in y], (y + 0.5) * dx, color=F.GROUND_LINE, lw=1.4, marker='o', ms=4, mec='white', mew=0.5)
    b.set_ylim(W, 0)
    b.set_xlim(-3, 3)
    b.set_xlabel(T('底の高さ − 平均 (cm)', 'bed level − mean (cm)'))
    b.set_ylabel(T('北の辺からの距離 (m)', 'distance from the north side (m)'))
    b.set_title(T('(b) 岸に沿う底のむら', '(b) Bed along the coast'))
    F.grid(b)
    # (c) 与える水位
    t = np.linspace(0, M.TT, 241)
    c.plot(t / 60, [M.level(x) for x in t], color=F.SERIES[0], lw=1.8)
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    c.set_ylabel(T('与える水位 (m)', 'given water level (m)'))
    c.set_xticks(range(0, 61, 15))
    c.set_ylim(-1.1, 0.1)
    c.set_title(T('(c) 海のセル・水位規定セルの水位', '(c) Given water level'))
    F.grid(c)
    F.save(fig, 'setup.svg')


def result():
    fig, (a, b, c) = F.figure(1, 3, width=11.6, height=3.9, gridspec_kw=dict(wspace=0.3))
    res = {n: C.series(n) for n in M.CONFIGS}
    top = abs(C.q_theory(M.NXB - 1, M.T / 4))
    F.band(a, 0, C.TOL_V * 1e3, T('許容', 'limit'))
    F.band(c, 0, C.TOL_ROW * 100, T('許容', 'limit'))
    for k, n in enumerate(M.CONFIGS):
        t = [r[0] / 60 for r in res[n]]
        kw = dict(color=F.SERIES[k], lw=1.4, ls=STYLE[n])
        a.plot(t, [r[1] * 1e3 for r in res[n]], label=NAME[n], **kw)
        b.plot(t, [r[3] for r in res[n]], marker='osD^'[k], ms=4.5 - 0.5 * k, mec='white', mew=0.3, ls='none', color=F.SERIES[k])
        c.plot(t, [100 * (max(r[2]) - min(r[2])) / top for r in res[n]], **kw)
    tt = np.linspace(0, M.TT, 361)
    b.plot(tt / 60, [C.q_theory(M.NXB - 2, x) for x in tt], color=F.THEORY, lw=1.0, label=T('理論 −x dη/dt', 'theory −x dη/dt'), zorder=1)
    a.set_ylim(0, 4)
    c.set_ylim(0, 15)
    a.set_ylabel(T('流速の南北の成分の最大 (mm/s)', 'max velocity along the coast (mm/s)'))
    b.set_ylabel(T('単位幅の流量 (m²/s。東向きが正)', 'discharge per unit width (m²/s, east positive)'))
    c.set_ylabel(T('行の間の流量の差 (最大の流量の %)', 'difference between rows (% of the peak)'))
    a.set_title(T('(a) 岸に沿う流れ', '(a) Flow along the coast'))
    b.set_title(T('(b) 海から 2 列めを通る流量', '(b) Discharge, 2nd column from the sea'))
    c.set_title(T('(c) 海の隣の列の、行の間の差', '(c) Rows of the column by the sea'))
    for x in (a, b, c):
        x.set_xlabel(T('時刻 (分)', 'time (min)'))
        x.set_xticks(range(0, 61, 15))
        F.grid(x)
    b.set_ylim(-0.3, 0.36)
    b.legend(loc='upper left')
    fig.legend(*a.get_legend_handles_labels(), loc='upper center', bbox_to_anchor=(0.5, 0.0), ncol=3)
    F.save(fig, 'result.svg')


if __name__ == '__main__':
    setup()
    result()
