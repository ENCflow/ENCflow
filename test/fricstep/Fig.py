#!/usr/bin/env python3
"""test/fricstep の README の図(Run.sh の後に実行する)。

  python3 Fig.py        日本語の図(figs/)
  python3 Fig.py en     英語の図(en/figs/)

  setup.svg    4 つの構成の縦断(模式)
  result.svg   流れ始めの流速(厳密解との比べ)、薄い流れの 1 ステップごとの流速、雨の斜面の流出、段の斜面の最下段の水深
依存: numpy, matplotlib(図の保存は test/Scripts/figsave.py)。計算本体の外で、CI では回さない
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
import make_init as mi  # noqa: E402
import Check_fricstep as C  # noqa: E402

T, S, plt = F.T, F.SERIES, F.plt
L0 = T('0(既定)', '0 (default)')
L1 = T('1(4 段の再計算)', '1 (four-stage recomputation)')


def slope(ax, x0, x1, z0, z1, depth):
    """斜面の上の水の層(模式)。"""
    x = np.array([x0, x1])
    z = np.array([z0, z1])
    ax.fill_between(x, z, z + depth, color=F.WATER, lw=0, zorder=2)
    ax.plot(x, z + depth, color=F.WATER_LINE, lw=1.2, zorder=4)
    ax.fill_between(x, -0.4, z, color=F.GROUND, lw=0, zorder=1)
    ax.plot(x, z, color=F.GROUND_LINE, lw=0.9, zorder=3)


def fig_setup():
    fig, axs = plt.subplots(1, 3, figsize=(13.2, 3.7))
    ax = axs[0]
    slope(ax, 0, 10, 2.6, 0.6, 0.7)
    for k, (x, v, lab) in enumerate(((1.4, -1.3, T('上り', 'uphill')), (4.0, 0.0, T('静止', 'at rest')),
                                     (6.1, 0.55, T('半分', 'half')), (8.1, 1.6, T('3 倍', '3 times')))):
        y = 2.6 - 0.2 * x + 0.35
        if v:
            F.arrow(ax, (x, y), (x + v, y - 0.2 * v))
        else:
            ax.plot([x], [y], marker='o', ms=5, color=F.FLOW, zorder=6)
        F.label(ax, x + (0.35 * v if k != 3 else 0.5), y + 0.62 + (0.1 if k == 0 else 0.0), lab, ha='center', va='bottom')
    F.label(ax, 5.0, 0.55, T('重力が加速する分 G = g S\n摩擦が減らす分 K u²', 'gravity accelerates by G = g S\nfriction takes away K u²'), ha='center', va='center')
    ax.set_title(T('(a) 一様な斜面(st・th)', '(a) Uniform slope (st, th)'))
    ax.set_xlabel(T('斜面に沿う向き(模式)', 'along the slope (sketch)'))
    ax = axs[1]
    slope(ax, 0, 10, 3.0, 0.3, 0.0)
    x = np.linspace(0, 10, 101)
    z = 3.0 - 0.27 * x
    ax.fill_between(x, z, z + 0.14 * x ** 0.6, color=F.WATER, lw=0, zorder=2)
    ax.plot(x, z + 0.14 * x ** 0.6, color=F.WATER_LINE, lw=1.2, zorder=4)
    for a in np.arange(0.7, 10, 1.25):
        F.arrow(ax, (a, 4.0), (a, 3.55), color=F.TEXT2, lw=1.0)
    F.label(ax, 5.0, 4.12, T('雨 2・10 mm/h', 'rain 2, 10 mm/h'), ha='center', va='bottom')
    F.arrow(ax, (9.6, 0.75), (11.0, 0.38))
    F.label(ax, 10.75, 1.2, T('自由流出', 'free outflow'), ha='center', va='bottom')
    F.label(ax, 3.2, 0.9, T('勾配 0.5・0.2、長さ 4 km', 'slope 0.5, 0.2; 4 km long'), ha='center', va='center')
    ax.set_xlim(-0.2, 11.9)
    ax.set_title(T('(b) 雨の斜面(rn)', '(b) Slope under rain (rn)'))
    ax.set_xlabel(T('斜面に沿う向き(水深は誇張)', 'along the slope (depth exaggerated)'))
    ax = axs[2]
    xc = (np.arange(mi.TR_N) + 0.5) * mi.TR_DX
    z = np.repeat(mi.TR_Z, 2)
    F.section(ax, xc, z, z + np.array([12, 12, 12, 12, 12, 12, 75, 75.0]), zmin=0.0)
    for a in np.arange(50, 800, 100):
        F.arrow(ax, (a, 1690), (a, 1590), color=F.TEXT2, lw=1.0)
    F.label(ax, 400, 1715, T('雨 4 mm/h を 6 時間', 'rain 4 mm/h for 6 hours'), ha='center', va='bottom')
    F.label(ax, 690, 660, T('水がたまる\n(水深は誇張)', 'water collects here\n(depth exaggerated)'), ha='center', va='bottom')
    ax.set_ylim(0, 1900)
    ax.set_xlim(-10, 810)
    ax.set_title(T('(c) 段の斜面(tr)', '(c) Slope of four steps (tr)'))
    ax.set_xlabel(T('距離 (m)', 'distance (m)'))
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    for ax in axs[:2]:
        ax.set_ylim(-0.4, 4.7)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.spines['left'].set_visible(False)
    fig.tight_layout(w_pad=1.8)
    F.save(fig, 'setup.svg')


def fig_result():
    fig, axs = plt.subplots(2, 2, figsize=(11.6, 7.6))
    # (a) 流れ始め
    ax = axs[0, 0]
    x = np.linspace(0, 10 * mi.ST_DT / mi.uniform(mi.ST_H, mi.ST_S, mi.ST_N)[1], 401)
    for k, f in enumerate(mi.ST_F0):
        ax.plot(x, [mi.exact(mi.ST_F0[f], a) for a in x], color=F.THEORY, lw=1.2, zorder=3, label=T('厳密解', 'exact solution') if not k else None)
        for suf, col, mk, lab, ms in (('', S[0], 'o', L0, 5), ('_ad', S[1], 's', L1, 4)):
            p = C.along('st_22_%s%s' % (f, suf))
            ax.plot([a[0] for a in p], [a[1] for a in p], ls='none', marker=mk, ms=ms, color=col, mec='white', mew=0.5,
                    zorder=5 if suf == '' else 4, label=lab if not k else None)
    for y, lab in ((2.55, T('3 倍の速さから', 'from 3 times')), (0.68, T('半分から', 'from half')), (-1.75, T('上りの流れから', 'from an uphill flow'))):
        F.label(ax, 0.42 if y > 1 else 0.28 if y < 0 else 0.02, y if y != 0.68 else 0.98, lab, ha='left', va='center')
    F.label(ax, 0.75, 0.32, T('静止から', 'from rest'), ha='left', va='center')
    ax.set_xlabel(T('時間 / 摩擦で落ち着く時間 T', 'time / time scale of the friction T'))
    ax.set_ylabel(T('流速 / 等流の流速', 'velocity / uniform-flow velocity'))
    ax.set_title(T('(a) 一様な斜面の流れ始め(向き 22.5°、Δt = 0.49 T)', '(a) Start of the flow on a uniform slope (22.5°, Δt = 0.49 T)'))
    ax.legend(loc='lower right')
    # (b) 薄い流れ
    ax = axs[0, 1]
    ax.axhline(1.0, color=F.THEORY, lw=1.2, zorder=3, label=T('厳密解(等流)', 'exact solution (uniform flow)'))
    for d, ls in ((10, '-'), (60, (0, (4, 2)))):
        for suf, col, mk, lab in (('', S[0], 'o', L0), ('_ad', S[1], 's', T('1', '1'))):
            p = C.along('th_22_%d%s' % (d, suf))
            ax.plot(range(len(p)), [a[1] for a in p], color=col, lw=1.6, ls=ls, marker=mk, ms=4.5, mec='white', mew=0.5, zorder=5 if suf == '' else 4,
                    label=lab + T('、Δt = %d 秒' % d, ', Δt = %d s' % d))
    ax.set_ylim(-0.05, 1.25)
    ax.set_xlabel(T('ステップ', 'step'))
    ax.set_ylabel(T('流速 / 等流の流速', 'velocity / uniform-flow velocity'))
    ax.set_title(T('(b) 水深 4 mm の薄い流れ(勾配 0.5、静止から)', '(b) Thin flow 4 mm deep (slope 0.5, from rest)'))
    ax.legend(loc=(0.5, 0.1), handlelength=3.4)
    # (c) 雨の斜面
    ax = axs[1, 0]
    s, r = mi.RN_SETS['b']
    r /= 3.6e6
    th = math.atan(s)
    t = np.linspace(0, 3, 301)
    k = math.sqrt(math.sin(th)) * math.cos(th) ** (5.0 / 3.0) / mi.RN_N
    ax.plot(t, np.minimum(k * (r * t * 3600) ** (5.0 / 3.0) / (r * 39 * mi.RN_DX), 1.0), color=F.THEORY, lw=1.2, zorder=3,
            label=T('運動学的波の解', 'kinematic-wave solution'))
    for c, col, ls, lab in (('rn_b_60', S[0], '-', L0), ('rn_b_60_ad', S[1], '-', L1)):
        q = C.read_csv(c, 'fluxes', 1)
        ax.plot([a[0] for a in q], [abs(a[2]) / (r * 39 * mi.RN_DX * mi.RN_NY * mi.RN_DX) for a in q], color=col, lw=1.8, ls=ls, zorder=4,
                label=lab + T('、Δt = 60 秒', ', Δt = 60 s'))
    ax.set_xlim(0, 3)
    ax.set_xlabel(T('時間 (h)', 'time (h)'))
    ax.set_ylabel(T('流出 / 雨の量', 'outflow / rain'))
    ax.set_title(T('(c) 雨の斜面の流出(勾配 0.5、10 mm/h)', '(c) Outflow from the slope under rain (slope 0.5, 10 mm/h)'))
    ax.legend(loc='center right')
    # (d) 段の斜面
    ax = axs[1, 1]
    for c, col, ls, lab in (('tr_30', S[0], '-', L0 + T('、Δt = 30 秒', ', Δt = 30 s')), ('tr_2', S[2], (0, (4, 2)), L0 + T('、Δt = 2 秒', ', Δt = 2 s')),
                            ('tr_30_ad', S[1], '-', T('1、Δt = 30 秒', '1, Δt = 30 s')), ('tr_2_ad', S[3], (0, (4, 2)), T('1、Δt = 2 秒', '1, Δt = 2 s'))):
        p = C.read_csv(c, 'probes', 2)
        ax.plot([a[0] for a in p], [1000 * a[3] for a in p], color=col, lw=1.8, ls=ls, label=lab)
    ax.set_xlabel(T('時間 (h)', 'time (h)'))
    ax.set_ylabel(T('最下段の水深 (mm)', 'depth on the lowest step (mm)'))
    ax.set_title(T('(d) 段の斜面の、最下段にたまる水', '(d) Water collecting on the lowest of four steps'))
    ax.legend(loc='lower right')
    for ax in axs.flat:
        F.grid(ax)
    fig.tight_layout(h_pad=1.8, w_pad=1.8)
    F.save(fig, 'result.svg')


if __name__ == '__main__':
    os.chdir(HERE)
    fig_setup()
    if os.path.isdir('result_tr_2_ad'):
        fig_result()
    else:
        print('result_<case>/ not found; run ./Run.sh first')
