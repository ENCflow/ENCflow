#!/usr/bin/env python3
"""test/bmi_drift の図: 物体・船の力の数え方と、BMI でつなぐ池(配置図)、理論値との比べ(結果図)。

  python3 Fig.py        → figs/setup.svg・figs/setup_ships.svg・figs/result.svg・figs/result_ships.svg・figs/result_trials.svg
  python3 Fig.py en     → en/figs/ に英語ラベル版

結果図は、./Run.sh の後に残る wrk_check.npz(Check_bmi_drift.py が書く)と wrk_ships.npz(Check_ships.py が書く)から描く。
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
from drift_ships import ARM  # noqa: E402
from matplotlib.patches import Arc, Polygon  # noqa: E402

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


def hull(ax, x, y, deg, length, width, **kw):
    """船(平面)。船首をとがらせて描く(計算では長方形)"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    p = np.array([(-0.5, -0.38), (-0.44, -0.5), (0.28, -0.5), (0.42, -0.3), (0.5, 0.0), (0.42, 0.3), (0.28, 0.5), (-0.44, 0.5), (-0.5, 0.38)]) * (length, width)
    kw = dict(dict(fc=BODY, ec=BODY_LINE, lw=1.2, zorder=4), **kw)
    ax.add_patch(Polygon(np.stack([x + c * p[:, 0] - s * p[:, 1], y + s * p[:, 0] + c * p[:, 1]], 1), closed=True, **kw))


def setup_ships():
    fig = F.plt.figure(figsize=(11.0, 3.9))
    gs = fig.add_gridspec(1, 2, wspace=0.08, width_ratios=(1.05, 1.0))

    # (a) 平面: 船の軸と、流れの力の着力点
    ax = fig.add_subplot(gs[0])
    ax.set_title(T('(a) 平面: 船の軸と、横の抗力の着力点', '(a) Plan: axes of the ship and where the lateral drag acts'), fontsize=9.5)
    ax.set_aspect('equal')
    ax.set_xlim(-3.1, 3.3)
    ax.set_ylim(-2.0, 2.05)
    deg, length, width = 22.0, 3.6, 0.72
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    at = lambda u, v: (c * u - s * v, s * u + c * v)  # noqa: E731
    ax.plot(*zip(at(-2.0, 0), at(2.75, 0)), color=F.TEXT2, lw=0.8, ls=(0, (6, 3, 1, 3)), zorder=5)
    hull(ax, 0, 0, deg, length, width, zorder=2)
    flow = -28.0                                          # 流れの向かう向き(東から)。船首から見て −50 度
    for y in (0.75, 0.05):
        q = (-2.95, y)
        F.arrow(ax, q, (q[0] + 0.95 * math.cos(math.radians(flow)), q[1] + 0.95 * math.sin(math.radians(flow))), None, F.FLOW, lw=2.0)
    F.label(ax, -3.05, 1.0, T('流れ V', 'flow V'), ha='left', va='bottom', bbox=None)
    r = 1.55                                              # θ: 船首の向きと、流れの向かう向きの間の角
    ax.plot([0, 1.95 * math.cos(math.radians(flow))], [0, 1.95 * math.sin(math.radians(flow))], color=F.FLOW, lw=0.8, ls=(0, (4, 3)), zorder=6)
    ax.add_patch(Arc((0, 0), 2 * r, 2 * r, theta1=flow, theta2=deg, color=F.TEXT2, lw=0.9, zorder=6))
    F.label(ax, 1.62, -0.1, 'θ', ha='left', va='center', fontsize=10)
    e = (ARM[0] + ARM[1] * (deg - flow)) * length
    F.arrow(ax, at(e, 0), at(e, -1.25), None, F.SERIES[1], lw=2.4)
    F.label(ax, at(e, -1.25)[0] + 0.06, at(e, -1.25)[1] - 0.03, T('横の抗力', 'lateral drag'), ha='left', va='top')
    F.arrow(ax, at(0, 0), at(0.75, 0), None, F.SERIES[1], lw=1.8)
    F.label(ax, *at(0.98, 0.5), T('縦の抗力(小さい)', 'longitudinal drag (small)'), ha='center', va='bottom')
    ax.plot(0, 0, marker='o', ms=4.5, color=F.TEXT, mec='white', mew=0.6, zorder=8)
    F.dim(ax, at(e, 0.62), at(0, 0.62), T('(−0.291 + 0.00353 θ) L', '(−0.291 + 0.00353 θ) L'), offset=(-0.35, 0.2))
    for u in (e, 0):
        ax.plot(*zip(at(u, 0.05), at(u, 0.7)), color=F.TEXT2, lw=0.7, zorder=6)
    F.label(ax, *at(2.8, 0.06), T('船首', 'bow'), ha='center', va='bottom')
    ax.set_xticks([])
    ax.set_yticks([])

    # (b) 断面: 係留索・杭の桟橋・水位
    ax = fig.add_subplot(gs[1])
    ax.set_title(T('(b) 断面: 係留索の長さと、船の上下', '(b) Section: length of a line and heave of the ship'), fontsize=9.5)
    ax.set_xlim(0, 10)
    ax.set_ylim(-1.0, 5.65)
    F.rect(ax, 0, -1.0, 10, 1.0, F.GROUND)
    ax.plot([0, 10], [0, 0], color=F.GROUND_LINE, lw=0.9)
    F.rect(ax, 0, 0, 10, 2.6, F.WATER)
    ax.plot([0, 10], [2.6, 2.6], color=F.WATER_LINE, lw=1.3)
    F.rect(ax, 2.0, 0.9, 2.9, 2.75, BODY, ec=BODY_LINE, lw=1.4, zorder=4)
    F.rect(ax, 7.1, 3.35, 2.9, 0.45, '#cfcbc3', ec=F.WALL, lw=1.0, zorder=4)
    for x in (7.5, 8.6, 9.7):
        F.rect(ax, x - 0.09, 0, 0.18, 3.35, '#cfcbc3', ec=F.WALL, lw=0.8, zorder=3.5)
    F.label(ax, 8.55, 1.35, T('杭の桟橋(open = 1)\n水は通る', 'open pier (open = 1)\nwater passes'), ha='center', va='center')
    ax.plot([4.9, 7.6], [3.65, 4.25], color=F.SERIES[0], lw=2.0, zorder=6)
    ax.plot([7.6, 7.6], [3.8, 4.25], color=F.WALL, lw=3.0, zorder=6)
    F.label(ax, 6.2, 4.3, T('係留索', 'mooring line'), ha='center', va='bottom')
    F.dim(ax, (5.15, 2.6), (5.15, 3.65), 'bz', offset=(0.32, 0.0))
    F.dim(ax, (9.1, 0.0), (9.1, 4.25), 'z', offset=(0.0, 0.9))
    ax.plot([7.6, 9.25], [4.25, 4.25], color=F.TEXT2, lw=0.7, ls=(0, (3, 2)), zorder=5)
    F.dim(ax, (1.65, 0.9), (1.65, 2.6), T('喫水 T', 'draft T'), offset=(-0.75, 0.0))
    F.dim(ax, (0.4, 0.0), (0.4, 2.6), T('水深 d', 'depth d'), offset=(0.3, -0.75))
    F.arrow(ax, (3.45, 3.95), (3.45, 5.0), None, F.FLOW, lw=1.8)
    F.label(ax, 3.45, 5.05, T('水位が上がると、船が上がり、綱が張る', 'rising water lifts the ship and\ntightens the line'), ha='center', va='bottom', linespacing=1.1)
    ax.set_xticks([])
    ax.set_yticks([])
    F.save(fig, 'setup_ships.svg')


def result_ships():
    q = np.load(os.path.join(HERE, 'wrk_ships.npz'))
    fig, ax = F.figure(2, 2, width=11.0, height=7.4)
    fig.subplots_adjust(wspace=0.22, hspace=0.36)

    # (a) 設計基準の計算例
    a = ax[0, 0]
    a.set_title(T('(a) 横からの流れの力(C1。1.5 m/s)', '(a) Force of a flow from the side (C1, 1.5 m/s)'), fontsize=10)
    r = np.linspace(0, 1, 200)
    c0 = 0.8489
    a.plot(r, 0.5 * 1.026 * 1.5 ** 2 * 124.36 * 4.389 * (c0 + (3.2 - c0) * r ** 2) / 1e3, color=F.THEORY, lw=0.9, label=T('式', 'formula'))
    a.plot(q['C1'][0], q['C1'][2] / 1e3, ls='none', marker='x', ms=8, mew=1.6, color=F.SERIES[1], label=T('設計基準の計算例(表 4-6)', 'worked example of the manual (Table 4-6)'), zorder=5)
    a.plot(q['C1'][0], q['C1'][1] / 1e3, ls='none', marker='o', ms=5, color=F.SERIES[0], mec='white', mew=0.6, label=T('見本の計算', 'sample'), zorder=4)
    a.set_xlabel(T('喫水 / 水深', 'draft / depth'))
    a.set_ylabel(T('力 (MN)', 'force (MN)'))
    a.set_xlim(0, 1)
    a.set_ylim(0, 2.2)
    a.legend(fontsize=8, frameon=False, loc='upper left')

    # (b) 動き出しの加速度
    a = ax[0, 1]
    a.set_title(T('(b) 放した船の、動き出しの加速度(C2)', '(b) First acceleration of a released ship (C2)'), fontsize=10)
    d, line = q['C2'], q['C2_line']
    for k, (f, c, m, name) in enumerate(((10.0, F.SERIES[0], 'o', T('縦 × 10', 'longitudinal × 10')), (1.0, F.SERIES[1], 's', T('横', 'lateral')),
                                         (100.0, F.SERIES[2], '^', T('回転 × 長さ', 'turning × length')))):
        a.plot(line[0], 100 * f * line[1 + k], color=F.THEORY, lw=0.9, label=T('式', 'formula') if k == 0 else None, zorder=2)
        a.plot(d[0], 100 * f * d[1 + k], ls='none', marker=m, ms=5.2, color=c, mec='white', mew=0.6, label=name, zorder=4)
    a.axhline(0, color=F.TEXT2, lw=0.6)
    a.set_xlabel(T('船首の向きと、流れの向かう向きの間の角 θ (度)', 'angle θ between the heading and the flow (deg)'))
    a.set_ylabel(T('加速度 (cm/s²)', 'acceleration (cm/s²)'))
    a.set_xlim(0, 180)
    a.set_xticks(range(0, 181, 30))
    a.legend(fontsize=8, frameon=False, loc='lower right')

    # (c) 揺れの周期
    a = ax[1, 0]
    a.set_title(T('(c) 綱につながれた船の揺れ(C5)', '(c) Free oscillation of a moored ship (C5)'), fontsize=10)
    x = np.linspace(0, 2.1, 300)
    a.plot(x, np.cos(2 * np.pi * x), color=F.THEORY, lw=0.9, label=T('理論', 'theory'))
    for k, (c, m, name) in enumerate(((F.SERIES[0], 'o', T('前後', 'surge')), (F.SERIES[1], 's', T('左右', 'sway')), (F.SERIES[2], '^', T('回頭', 'yaw')))):
        t, y = q['C5_%d' % k]
        j = np.arange(9 + 5 * k, len(t), 15)
        a.plot(t[j] / q['C5'][1][k], y[j], ls='none', marker=m, ms=5, color=c, mec='white', mew=0.6,
               label=T('%s(理論の周期 %.1f 秒)', '%s (theory %.1f s)') % (name, q['C5'][1][k]), zorder=4)
    a.set_xlabel(T('時間 / 理論の周期', 'time / theoretical period'))
    a.set_ylabel(T('ずれ / 初めのずれ', 'displacement / initial displacement'))
    a.set_xlim(0, 2.1)
    a.set_ylim(-1.15, 1.75)
    a.legend(fontsize=8, frameon=False, loc='upper right', ncol=2)

    # (d) 水位の上昇と綱の張力
    a = ax[1, 1]
    a.set_title(T('(d) 水位の上昇と、綱の張力(C6)', '(d) Rising water and tension of a line (C6)'), fontsize=10)
    t, y, th = q['C6']
    n = np.nonzero(y > 0)[0].max()
    lev = 0.05 * t
    a.axhline(200, color=F.TEXT2, lw=0.8, ls=(0, (5, 3)))
    F.note(a, 0.1, 203, T('綱の強さ', 'strength of the line'), va='bottom')
    a.plot(np.append(lev[:n + 1], [lev[n], 7]), np.append(th[:n + 1], [0, 0]) / 1e3, color=F.THEORY, lw=0.9, label=T('理論', 'theory'))
    j = np.arange(59, 1400, 60)
    a.plot(lev[j], y[j] / 1e3, ls='none', marker='o', ms=5, color=F.SERIES[0], mec='white', mew=0.6, label=T('計算', 'computed'), zorder=4)
    F.label(a, lev[n] + 0.12, 100, T('切れる', 'parts'), ha='left', va='center', bbox=None)
    a.set_xlabel(T('水位の上昇 (m)', 'rise of the water level (m)'))
    a.set_ylabel(T('張力 (kN)', 'tension (kN)'))
    a.set_xlim(0, 7)
    a.set_ylim(-5, 240)
    a.legend(fontsize=8, frameon=False, loc='center left')
    for a in ax.flat:
        F.grid(a)
        a.tick_params(labelsize=8.5)
    F.save(fig, 'result_ships.svg')


def result_trials():
    q = np.load(os.path.join(HERE, 'wrk_ships.npz'))
    fig, ax = F.figure(1, 3, width=11.0, height=3.9)
    fig.subplots_adjust(wspace=0.3, bottom=0.14, top=0.9)

    # (a) 風の力
    a = ax[0]
    a.set_title(T('(a) 風の力(E1)', '(a) Force of the wind (E1)'), fontsize=9.5)
    d, line = q['E1'], q['E1_line']
    for k, (f, c, m, name) in enumerate(((3.0, F.SERIES[0], 'o', T('縦 × 3', 'longitudinal × 3')), (1.0, F.SERIES[1], 's', T('横', 'lateral')),
                                         (3.0, F.SERIES[2], '^', T('回転 ÷ 長さ × 3', 'turning ÷ length × 3')))):
        a.plot(line[0], f * line[1 + k], color=F.THEORY, lw=0.9, label=T('式', 'formula') if k == 0 else None, zorder=2)
        a.plot(d[0][::2], f * d[1 + k][::2], ls='none', marker=m, ms=5, color=c, mec='white', mew=0.6, label=name, zorder=4)
    a.plot(*q['E1_table'][:, 1::2], ls='none', marker='x', ms=6, mew=1.4, color=F.TEXT, label=T('設計基準の数値(図 4-4)', 'values of the manual (Fig. 4-4)'), zorder=5)
    a.axhline(0, color=F.TEXT2, lw=0.6)
    a.set_xlabel(T('船首の向きと、風の向かう向きの間の角 φ (度)', 'angle φ between heading and wind (deg)'))
    a.set_ylabel(T('力 / (½ρₐW² × 横の面積)', 'force / (½ρₐW² × side area)'))
    a.set_xlim(0, 180)
    a.set_xticks(range(0, 181, 30))
    a.set_ylim(-0.6, 1.75)
    a.legend(fontsize=7.5, frameon=False, loc='upper left', ncol=1)

    # (b) 風だけで流される速さ
    a = ax[1]
    a.set_title(T('(b) 20 m/s の横風で流される速さ(E2)', '(b) Drift in a 20 m/s side wind (E2)'), fontsize=9.5)
    a.plot(*q['E2_line'], color=F.THEORY, lw=0.9, label=T('理論', 'theory'))
    a.plot(q['E2'][0], q['E2'][1], ls='none', marker='o', ms=5.5, color=F.SERIES[0], mec='white', mew=0.6, label=T('計算', 'computed'))
    a.set_xlabel(T('喫水 / 水深', 'draft / depth'))
    a.set_ylabel(T('速さ (m/s)', 'speed (m/s)'))
    a.set_xlim(0, 1)
    a.set_ylim(0, 1)
    a.legend(fontsize=8, frameon=False, loc='lower left')

    # (c) 回の独立
    a = ax[2]
    a.set_title(T('(c) 8 回を 1 度に計算した軌跡(E3)', '(c) Tracks of 8 trials in one run (E3)'), fontsize=9.5)
    a.set_aspect('equal')
    p, one = q['E3'], q['E3_alone']
    body(a, 8.0, 0.0, 10.0, 0.6, 8.0, fc='#cfcbc3', ec=F.WALL, lw=0.9, zorder=3)
    for i in range(p.shape[1]):                           # 軌跡と、終わりの位置
        kept = i // 3 in (0, 2)
        c, k = F.SERIES[0] if kept else '#aab4c0', 4 if kept else 2
        a.plot(p[:, i, 0], p[:, i, 1], color=c, lw=1.4 if kept else 0.9, zorder=k,
               label={0: T('1・3 回目', 'trials 1 and 3'), 3: T('ほかの 6 回', 'the other 6 trials')}.get(i))
        body(a, *p[-1, i, :2], math.degrees(p[-1, i, 2]), *((0.6, 0.6) if i % 3 == 2 else (2.0, 0.4)), fc='none', ec=c, lw=1.2 if kept else 0.8, zorder=k)
    a.plot(one[::60, :, 0].ravel(), one[::60, :, 1].ravel(), ls='none', marker='o', ms=4.6, mfc='none', mec=F.SERIES[1], mew=1.2, zorder=5,
           label=T('1 回分だけの計算', 'one trial at a time'))
    F.label(a, 8.35, -4.05, T('杭の桟橋', 'open pier'), ha='right', va='bottom', bbox=None, fontsize=8)
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_xlim(-1, 9.4)
    a.set_ylim(-4.4, 6.6)
    a.legend(fontsize=7.5, frameon=False, loc='upper left')
    for a in ax.flat:
        F.grid(a)
        a.tick_params(labelsize=8)
    F.save(fig, 'result_trials.svg')


setup()
setup_ships()
result()
result_ships()
result_trials()
