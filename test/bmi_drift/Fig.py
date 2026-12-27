#!/usr/bin/env python3
"""test/bmi_drift の図: 物体の力の数え方と、BMI でつなぐ池(配置図)、理論値との比べ(結果図)。

  python3 Fig.py        → figs/setup.svg・figs/result.svg
  python3 Fig.py en     → en/figs/ に英語ラベル版

結果図は、./Run.sh の後に残る wrk_check.npz(Check_bmi_drift.py が書く)から描く。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'bmi', 'python'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import drift_bodies as D  # noqa: E402  (係数だけを使う)
from matplotlib.patches import Polygon  # noqa: E402

A, M = 0.6, 14.5
LR = 2.0 * D.CM * A / D.CD
BODY, BODY_LINE = '#fbdccb', '#c2551c'


def body(ax, x, y, deg, length, width, **kw):
    """長方形の物体(平面)"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    p = [(x + c * u * length / 2 - s * v * width / 2, y + s * u * length / 2 + c * v * width / 2) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    kw = dict(dict(fc=BODY, ec=BODY_LINE, lw=1.2, zorder=4), **kw)
    ax.add_patch(Polygon(p, closed=True, **kw))
    return p


def bore(u, h=0.2):
    """速さ u の流れが壁に当たって跳ね返る段波の、壁から離れる速さ(連続の式と運動量の式)"""
    lo, hi = h, 4 * h
    for _ in range(60):
        h1 = 0.5 * (lo + hi)
        lo, hi = (h1, hi) if D.G * (h1 - h) ** 2 * (h1 + h) / 2 < h * h1 * u * u else (lo, h1)
    return h * u / (h1 - h)


def setup():
    fig = F.plt.figure(figsize=(11.0, 3.6))
    gs = fig.add_gridspec(1, 3, wspace=0.13)

    # (a) 平面: 帯に分けた物体
    ax = fig.add_subplot(gs[0])
    ax.set_title(T('(a) 平面: 力を数える線', '(a) Plan: lines for summing the forces'), fontsize=9.5)
    ax.set_aspect('equal')
    ax.set_xlim(-1.75, 1.75)
    ax.set_ylim(-1.45, 1.45)
    F.cellgrid(ax, -1.75, 1.75, -1.4, 1.4, 0.35, 0.35)
    deg, length, width, m = 25.0, 1.7, 1.0, 6
    body(ax, 0.0, 0.0, deg, length, width, zorder=3.2)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    for k in range(m):
        o = ((2 * k + 1) / m - 1) / 2
        for w in (0, 1):
            e = [(-length / 2, o * width), (length / 2, o * width)] if w == 0 else [(o * length, -width / 2), (o * length, width / 2)]
            q = [(c * u - s * v, s * u + c * v) for u, v in e]
            ax.plot(*zip(*q), color=F.SERIES[0] if w == 0 else F.SERIES[2], lw=0.9, zorder=5)
    F.arrow(ax, (-1.68, -0.62), (-0.98, -0.62), None, F.FLOW, lw=2.0)
    F.label(ax, -1.7, -0.96 if F.EN else -0.9, T('水の流速 u', 'water velocity u'), ha='left', bbox=None)
    F.arrow(ax, (0.0, 0.0), (0.0, -1.0), None, BODY_LINE, lw=1.8)
    F.label(ax, 0.07, -1.0, T('物体の速度 V', 'body velocity V'), ha='left', va='center')
    F.dim(ax, (-c * length / 2 - s * 0.66, -s * length / 2 + c * 0.66), (c * length / 2 - s * 0.66, s * length / 2 + c * 0.66), T('長さ L', 'length L'))
    F.dim(ax, (c * 1.02 + s * width / 2, s * 1.02 - c * width / 2), (c * 1.02 - s * width / 2, s * 1.02 + c * width / 2), T('幅 B', 'width B'),
          offset=(0.3, 0.0))
    ax.set_xticks([])
    ax.set_yticks([])

    # (b) 断面: 喫水と水深、力
    ax = fig.add_subplot(gs[1])
    ax.set_title(T('(b) 断面: 段波の前面が箱の下にあるとき', '(b) Section: front of a bore under a box'), fontsize=9.5)
    ax.set_xlim(0, 10)
    ax.set_ylim(-1.9, 5.3)
    ax.set_box_aspect(2.9 / 3.5)
    F.rect(ax, 0, -0.7, 10, 0.7, F.GROUND)
    ax.plot([0, 10], [0, 0], color=F.GROUND_LINE, lw=0.9)
    F.rect(ax, 0, 0, 5.0, 1.5, F.WATER)
    ax.plot([0, 5.0, 5.0], [1.5, 1.5, 0], color=F.WATER_LINE, lw=1.3)
    F.rect(ax, 3.0, 0.03, 4.0, 3.4, 'none', ec=BODY_LINE, lw=1.4, zorder=5)
    F.rect(ax, 3.0, 0.03, 4.0, 3.4, BODY, zorder=0.5, alpha=0.6)
    ax.plot([3.0, 7.0], [2.4, 2.4], color=BODY_LINE, lw=0.9, ls=(0, (4, 3)), zorder=5)
    F.label(ax, 7.15, 2.4, T('喫水\nm/(ρLB)', 'draft\nm/(ρLB)'), ha='left', va='center')
    F.dim(ax, (1.0, 0.0), (1.0, 1.5), T('水深 h', 'depth h'), offset=(1.0, 0.0))
    F.arrow(ax, (0.5, 2.6), (2.8, 2.6), None, F.FLOW, lw=2.0)
    F.label(ax, 0.3, 4.4, T('抗力 + 水圧(水面の傾き)', 'drag + pressure (surface slope)'), ha='left')
    F.arrow(ax, (9.2, -0.33), (7.2, -0.33), None, F.WALL, lw=2.0)
    F.label(ax, 9.8, -1.3, T('床の摩擦 ≤ μ(m − m_w) g', 'bed friction ≤ μ(m − m_w) g'), ha='right', va='center')
    ax.set_xticks([])
    ax.set_yticks([])

    # (c) BMI でつなぐ池
    ax = fig.add_subplot(gs[2])
    ax.set_title(T('(c) BMI でつなぐ池(param.txt)', '(c) Pool of the coupled runs (param.txt)'), fontsize=9.5)
    ax.set_aspect('equal')
    F.rect(ax, 0, 0, 20, 17, F.WATER, ec=F.WALL, lw=2.0)
    u, cw = np.array([math.sqrt(0.75), 0.5]), math.sqrt(D.G * 0.2)
    t = 4.0
    x0, y0 = (u + cw) * t
    x1, y1 = 20 - bore(u[0]) * t, 17 - bore(u[1]) * t
    F.rect(ax, x0, y0, x1 - x0, y1 - y0, '#dcebfc', ec=F.WATER_LINE, lw=0.8, zorder=2, ls=(0, (4, 3)))
    F.label(ax, (x0 + x1) / 2, y1 + 0.25, T('4 秒後も壁の影響が届かない範囲', 'not reached by the walls after 4 s'), ha='center', va='bottom', fontsize=7.5)
    d = np.linspace(0, t, 40)
    p = np.array([10.0, 8.5]) + (d - LR * np.log(1 + d / LR))[:, None] * u
    body(ax, 10.0, 8.5, 0, A, A, fc='none', ls=(0, (2, 1.5)))
    body(ax, *p[-1], 0, A, A)
    ax.plot(p[:, 0], p[:, 1], color=BODY_LINE, lw=1.2, zorder=6)
    F.label(ax, 9.2, 7.4, T('箱(0.6 m)の動き', 'path of the box (0.6 m)'), ha='left', va='top', fontsize=7.5)
    for q in ((2.6, 3.0), (2.6, 11.0), (14.5, 3.0)):
        F.arrow(ax, q, tuple(np.array(q) + 2.4 * u), None, F.FLOW, lw=1.6)
    F.label(ax, 2.4, 2.4, T('1 m/s(東から 30°)、水深 0.2 m', '1 m/s, 30° from east; depth 0.2 m'), ha='left', va='top', fontsize=7.5)
    ax.set_xlim(-0.8, 20.8)
    ax.set_ylim(-0.45, 17.45)
    ax.set_xlabel('x (m)', fontsize=8)
    ax.set_ylabel('y (m)', fontsize=8)
    ax.tick_params(labelsize=7.5)
    F.save(fig, 'setup.svg')


def result():
    q = np.load(os.path.join(HERE, 'wrk_check.npz'))
    fig, ax = F.figure(2, 2, width=11.0, height=7.4)
    fig.subplots_adjust(wspace=0.22, hspace=0.36)

    # (a) 遅れ
    a = ax[0, 0]
    a.set_title(T('(a) 流れからの遅れ(A1・A9・B1)', '(a) Lag behind the flow (A1, A9, B1)'), fontsize=10)
    X = np.linspace(0, 6, 200)
    rows = ((1, q['A1'], F.SERIES[0], T('箱 1 個', '1 box')), (2, q['A9_2'], F.SERIES[1], T('2 × 2 個', '2 × 2 boxes')),
            (3, q['A9_3'], F.SERIES[2], T('3 × 3 個', '3 × 3 boxes')))
    for n, d, c, name in rows:
        a.plot(X, n * LR * np.log(1 + X / (n * LR)), color=F.THEORY, lw=0.9, zorder=2, label=T('理論', 'theory') if n == 1 else None)
        k = np.searchsorted(d[0], np.arange(0.4, 6.01, 0.4) - 1e-9)
        a.plot(d[0][k], d[1][k], ls='none', marker='o', ms=4.6, color=c, mec='white', mew=0.6, label=name, zorder=4)
    d = q['B1']
    k = np.searchsorted(d[0], np.arange(0.5, 4.01, 0.5) - 1e-9)
    a.plot(d[0][k], d[1][k], ls='none', marker='x', ms=6.5, mew=1.5, color=F.SERIES[6], label=T('箱 1 個(BMI で連成)', '1 box (coupled by BMI)'), zorder=5)
    a.set_xlabel(T('水の移動距離 X = U t (m)', 'distance moved by the water X = U t (m)'))
    a.set_ylabel(T('遅れ (m)', 'lag (m)'))
    a.set_xlim(0, 6.2)
    a.set_ylim(0, None)
    a.legend(fontsize=8, frameon=False, loc='upper left')

    # (b) 動き始める流速
    a = ax[0, 1]
    a.set_title(T('(b) 床に乗った箱が動き始める流速(A4)', '(b) Velocity that starts to move a grounded box (A4)'), fontsize=10)
    draft = M / (D.RHO * A * A)
    r = np.linspace(0.1, 0.9999, 400)
    a.plot(r, np.sqrt(2 * D.MU * D.G * (M - D.RHO * A * A * r * draft) / (D.RHO * D.CD * r * draft * A)), color=F.THEORY, lw=0.9, label=T('理論', 'theory'))
    a.plot(q['A4'][0], q['A4'][1], ls='none', marker='o', ms=5.5, color=F.SERIES[0], mec='white', mew=0.6, label=T('計算', 'computed'))
    a.set_xlabel(T('水深 / 喫水', 'depth / draft'))
    a.set_ylabel(T('流速 (m/s)', 'velocity (m/s)'))
    a.set_xlim(0, 1.02)
    a.set_ylim(0, 5)
    a.legend(fontsize=8, frameon=False, loc='upper right')

    # (c) せん断流の回転
    a = ax[1, 0]
    a.set_title(T('(c) せん断流の中の回転(A7)', '(c) Spin in a shear flow (A7)'), fontsize=10)
    r = np.linspace(1, 6.2, 200)
    a.plot(r, 1 / (1 + r * r), color=F.THEORY, lw=0.9, label=T('理論 1/(1 + (L/B)²)', 'theory 1/(1 + (L/B)²)'))
    a.plot(q['A7'][0], q['A7'][1], ls='none', marker='o', ms=5.5, color=F.SERIES[0], mec='white', mew=0.6, label=T('計算', 'computed'))
    a.set_xlabel(T('長さ / 幅', 'length / width'))
    a.set_ylabel(T('回転の速さ / せん断の強さ', 'spin / shear rate'))
    a.set_xlim(0.8, 6.3)
    a.set_ylim(0, 0.56)
    a.legend(fontsize=8, frameon=False, loc='upper right')

    # (d) 反作用
    a = ax[1, 1]
    a.set_title(T('(d) 水が失う運動量 / 物体が受けた抗力の力積(B3)', '(d) Momentum lost by the water / drag impulse (B3)'), fontsize=10)
    F.band(a, 0.90, 1.05, T('判定の範囲', 'accepted range'))
    a.axhline(1.0, color=F.THEORY, lw=0.9, label=T('つり合い', 'balance'))
    n, v = q['B3']
    a.plot(n[:4], v[:4], ls='none', marker='o', ms=5.5, color=F.SERIES[0], mec='white', mew=0.6, label=T('動かない重い箱', 'heavy box that does not move'))
    a.plot(n[4:], v[4:], ls='none', marker='s', ms=5.5, color=F.SERIES[1], mec='white', mew=0.6, label=T('浮いた箱 4 個', '4 floating boxes'))
    a.set_xscale('log', base=2)
    a.set_xticks([2, 4, 8, 16])
    a.set_xticklabels(['2', '4', '8', '16'])
    a.set_xlim(1.6, 20)
    a.set_ylim(0.8, 1.1)
    a.set_xlabel(T('物体 1 個の幅のセル数', 'cells across one body'))
    a.set_ylabel(T('比', 'ratio'))
    a.legend(fontsize=8, frameon=False, loc='lower right')
    for a in ax.flat:
        F.grid(a)
        a.tick_params(labelsize=8.5)
    F.save(fig, 'result.svg')


setup()
result()
