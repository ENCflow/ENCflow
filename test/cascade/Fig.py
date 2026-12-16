#!/usr/bin/env python3
"""test/cascade の図: 落差と平らな区間が交互に続く急な河道で、流れの水頭が上流端の水位を超えないこと。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は ./Run.sh が切り出した入力(cs_z.txt・cs_rw.txt)と make_cascade.py の定数から描く。結果図は ./Run.sh の
結果(result_<構成>/ の期間最大水深 H9999.txt・期間最大流速 V9999.txt と、下流の測線の流量 fluxes/flux0001.csv)を
読み、超過は検定(Check_cascade.py)と同じ式(河床 + 期間最大流速の速度水頭 − 流量を与えるセルの期間最大の水位。
期間最大水深が H_WET 以上のセル)で数える。本川の道筋 PATH は、河道マスクの線を流量を与えるセルから東辺までたどった
セルの並び(縦断の図だけに使う)。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from make_cascade import (NX, NY, DX, IX0, IY0, Q_LO, Q_HI, T_RISE, T_SPIN, T_RAMP, T_END, CASES,  # noqa: E402
                          SOURCE, PROBES, FLUX)
from Check_cascade import read, GG, H_WET, JUDGE, TOL_EXCESS, TOL_MASS  # noqa: E402

TERRAIN = LinearSegmentedColormap.from_list('terrain_light', ['#f3efe6', '#d8ccb4', '#a8987c', '#6f6453'])
NAMES = list(CASES)
LAB = {'c2': T('c2(頭打ち 2・側方面 0)', 'c2 (cap 2, lateral 0)'), 'c3': T('c3(3・0)', 'c3 (3, 0)'),
       'c3j': T('c3j(3・1)', 'c3j (3, 1)'), 'c4': T('c4(既定の組み合わせ)', 'c4 (default set)')}
# 本川の道筋(切り出しの中のセル番号。河道マスクの線に沿う): 流量を与えるセル → 東辺
PATH = [(4, 52), (5, 51), (6, 50), (7, 50), (8, 49), (9, 49), (10, 49), (10, 48), (11, 47), (12, 47), (13, 46),
        (14, 45), (15, 44), (15, 43), (15, 42), (15, 41), (15, 40), (15, 39), (15, 38), (16, 37), (17, 37), (18, 36),
        (19, 35), (20, 34), (19, 33), (19, 32), (18, 31), (17, 30), (16, 30), (15, 30), (14, 29), (13, 28), (12, 28),
        (11, 27), (10, 27), (9, 26), (8, 25), (8, 24), (9, 23), (9, 22), (10, 21), (10, 20), (9, 19), (8, 18), (9, 17),
        (10, 16), (11, 16), (12, 15), (13, 15), (14, 14), (15, 14), (16, 14), (17, 13), (18, 13), (19, 13), (20, 12),
        (21, 12), (22, 11), (23, 10), (24, 10), (25, 10), (26, 9), (27, 8), (28, 8), (29, 7), (30, 7), (31, 7), (32, 7),
        (33, 6), (34, 6), (35, 6), (36, 5), (37, 5), (38, 5), (39, 4), (40, 4), (41, 4), (42, 4), (43, 4)]


def grid(name):
    return np.array(read(os.path.join(HERE, name)))


def xy(i, j):
    """セル (i, j)(切り出しの中の番号。行は北から)の中心(北が上。m)"""
    return (i - 0.5) * DX, (NY - j + 0.5) * DX


def path_s():
    s = [0.0]
    for (a, b), (c, d) in zip(PATH[:-1], PATH[1:]):
        s.append(s[-1] + DX * np.hypot(c - a, d - b))
    return np.array(s)


def low_bank(z, rw):
    """道筋の各セルの、8 方向の隣のうち河道マスクの外のセルの地盤の最小(低い方の岸)"""
    out = []
    for i, j in PATH:
        v = [z[jj - 1, ii - 1] for ii in range(i - 1, i + 2) for jj in range(j - 1, j + 2)
             if 1 <= ii <= NX and 1 <= jj <= NY and (ii, jj) != (i, j) and rw[jj - 1, ii - 1] == 0]
        out.append(min(v) if v else np.nan)
    return np.array(out)


def source_q(t):
    return np.interp(t, (0.0, T_RISE, T_SPIN, T_SPIN + T_RAMP, T_END), (0.0, Q_LO, Q_LO, Q_HI, Q_HI))


def setup():
    z, rw = grid('cs_z.txt'), grid('cs_rw.txt')
    fig = F.plt.figure(figsize=(11.0, 8.2))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.0], width_ratios=[1.15, 1.0], hspace=0.36, wspace=0.25)
    a = fig.add_subplot(gs[:, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 1])

    # (a) 平面
    xe, ye = np.arange(NX + 1) * DX, np.arange(NY + 1) * DX
    im = a.pcolormesh(xe, ye, z[::-1], cmap=TERRAIN, shading='flat', vmin=260, vmax=1100)
    for j in range(1, NY + 1):
        for i in range(1, NX + 1):
            if rw[j - 1, i - 1] > 0:
                F.rect(a, (i - 1) * DX, (NY - j) * DX, DX, DX, 'none', ec=F.WATER_LINE, lw=0.7, zorder=3)
    px = [xy(i, j)[0] for i, j in PATH]
    py = [xy(i, j)[1] for i, j in PATH]
    a.plot(px, py, color=F.FLOW, lw=1.0, zorder=4)
    xs, ys = xy(*SOURCE)
    a.plot([xs], [ys], marker='*', ms=11, color=F.SERIES[1], mec='white', mew=0.6, zorder=7)
    F.label(a, xs + 60, ys - 40, T('流量を与えるセル', 'inflow cell'), ha='left', va='top')
    i1, j1, i2, j2 = FLUX
    a.plot([(i1 - 0.5) * DX] * 2, [(NY - j1) * DX, (NY - j2 + 1) * DX], color=F.TEXT, lw=2.2, zorder=6)
    F.label(a, (i1 - 0.5) * DX + 40, (NY - j1) * DX - 30, T('測線', 'transect'), ha='left', va='top')
    for n, (i, j) in enumerate(PROBES[1:]):
        F.probe(a, *xy(i, j))
        dy = -25 if n == 0 else 25      # 番号は河道の線を避けて置く(プローブ 2 は北西へ流れる区間)
        F.note(a, xy(i, j)[0] - 25, xy(i, j)[1] + dy, str(n + 2), ha='right', va='top' if dy < 0 else 'bottom',
               color=F.TEXT, fontsize=8)
    xo, yo = xy(NX, 4)
    F.arrow(a, (NX * DX + 10, yo), (NX * DX + 200, yo))
    F.note(a, NX * DX + 105, yo - 60, T('東辺の自由流出', 'free outflow (east edge)'), ha='center', va='top', rotation=90,
           color=F.TEXT, fontsize=8)
    a.set_xlim(-20, NX * DX + 220)
    a.set_ylim(-20, NY * DX + 20)
    a.set_aspect('equal')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    cb = fig.colorbar(im, ax=a, orientation='horizontal', shrink=0.55, pad=0.09, aspect=30)
    cb.set_label(T('地盤高 (m)', 'ground (m)'))
    a.set_title(T('(a) 平面(43 × 55 セル、Δx = 50 m)\n青枠は河道マスク、線は本川の道筋、点はプローブ',
                  '(a) Plan (43 × 55 cells, Δx = 50 m)\nblue: channel mask, line: main path, dots: probes'), fontsize=10)

    # (b) 本川の道筋に沿う河床と、低い方の岸
    s = path_s()
    zb = np.array([z[j - 1, i - 1] for i, j in PATH])
    lb = low_bank(z, rw)
    F.section(b, s, zb, None, zmin=250.0)
    xs_, ls_ = F.steps(s, lb)
    b.plot(xs_, ls_, color=F.SERIES[1], lw=1.0, ls=(0, (2, 1.5)), label=T('低い方の岸(隣の河道外のセルの最小)', 'lower bank (lowest neighbour outside the channel)'))
    for k, lab in ((PATH.index((15, 41)), T('落差の続く区間', 'drops')), (PATH.index((12, 28)), T('落差', 'drops')),
                   (PATH.index((28, 8)), T('落差', 'drops'))):
        F.label(b, s[k] + 15, zb[k] - 4, lab, ha='left', va='top')
    k3 = PATH.index((17, 13))
    F.label(b, s[k3], 262, T('折り返しと斜めの区間(河床 293.8 m・290.5 m)', 'meander and diagonal reach (bed 293.8 m, 290.5 m)'),
            ha='center', va='bottom')
    b.set_xlim(-30, s[-1] + 30)
    b.set_ylim(250, 400)
    b.set_xlabel(T('本川の道筋に沿う距離 (m)', 'distance along the main path (m)'))
    b.set_ylabel(T('地盤高 (m)', 'ground (m)'))
    b.set_title(T('(b) 本川の道筋に沿う河床(1 セル幅の河道)', '(b) Bed along the main path (one-cell-wide channel)'))
    b.legend(loc='upper right', fontsize=8)

    # (c) 流入の流量
    t = np.linspace(0, T_END, 341)
    c.plot(t, source_q(t), color=F.FLOW, lw=1.6)
    c.set_xlim(0, T_END)
    c.set_ylim(0, 9000)
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    c.set_ylabel('Q (m³/s)')
    c.set_title(T('(c) 流量を与えるセルの湧き出し(流速 0 で入る)', '(c) Source at the inflow cell (enters at zero velocity)'))
    F.grid(c)
    F.save(fig, 'setup.webp')


def excess(name, z):
    hm = grid(os.path.join('result_%s' % name, 'H9999.txt'))
    vm = grid(os.path.join('result_%s' % name, 'V9999.txt'))
    si, sj = SOURCE
    eta_s = z[sj - 1, si - 1] + hm[sj - 1, si - 1]
    ex = z + vm ** 2 / (2.0 * GG) - eta_s
    ex = np.where(hm >= H_WET, ex, np.nan)
    return eta_s, ex, vm, hm


def flux(name):
    fl = read(os.path.join(HERE, 'result_%s' % name, 'fluxes', 'flux0001.csv'))
    return np.array([r[1] for r in fl]), np.array([abs(r[2]) for r in fl])


def result():
    z = grid('cs_z.txt')
    fig = F.plt.figure(figsize=(11.4, 10.4))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.0, 1.0, 1.0], hspace=0.42, wspace=0.2)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[2, 0])
    e = fig.add_subplot(gs[2, 1])
    s = path_s()
    zb = np.array([z[j - 1, i - 1] for i, j in PATH])
    tt = np.linspace(0, T_END, 341)

    # (a) 下流の測線の流量(計算の全体)
    for n, name in enumerate(NAMES):
        t, q = flux(name)
        last = name == NAMES[-1]
        a.plot(t, q, color=F.SERIES[n], lw=1.4 if last else 0.7, label=LAB[name], zorder=4 if last else 3)
    a.plot(tt, source_q(tt), color=F.THEORY, lw=1.1, ls=(0, (4, 2)), label=T('与えた流量', 'given inflow'), zorder=5)
    a.axvspan(T_END - 10, T_END, color=F.WINDOW, lw=0, zorder=0)
    a.set_xlim(0, T_END)
    a.set_ylim(0, 14000)
    a.set_xlabel(T('時刻 (分)', 'time (min)'))
    a.set_ylabel('Q (m³/s)')
    a.set_title(T('(a) 下流の測線の流量(9.75 s ごとの記録。黄色: 判定 1 の平均の区間)',
                  '(a) Discharge at the downstream transect (record every 9.75 s; yellow: window of item 1)'))
    a.legend(loc='upper left', fontsize=7.5, ncol=1)
    F.grid(a)

    # (b) 終わりの 30 分
    for n, name in enumerate(NAMES):
        t, q = flux(name)
        m = q[t >= T_END - 10.0].mean()
        b.plot(t, q, color=F.SERIES[n], lw=1.3 if name == NAMES[-1] else 0.8,
               label='%s: %s m³/s (%+.2f %%)' % (name, format(int(round(m)), ','), 100.0 * (m / Q_HI - 1.0)))
    b.axvspan(T_END - 10, T_END, color=F.WINDOW, lw=0, zorder=0)
    F.band(b, Q_HI * (1 - TOL_MASS), Q_HI * (1 + TOL_MASS))
    b.legend(loc='lower right', fontsize=7, title=T('終わりの 10 分の平均', 'mean of the last 10 min'), title_fontsize=7)
    b.set_xlim(140, T_END)
    b.set_ylim(7000, 8400)
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel('Q (m³/s)')
    b.set_title(T('(b) 判定 1: 140〜170 分(灰色: 8,000 m³/s ±1 %)', '(b) Item 1: 140 to 170 min (grey: 8,000 m³/s ±1 %)'))
    F.grid(b)

    # (c) 判定 2: 超過の最大
    for n, name in enumerate(NAMES):
        eta_s, ex, vm, hm = excess(name, z)
        k = np.nanargmax(ex)
        jj, ii = np.unravel_index(k, ex.shape)
        v = ex[jj, ii]
        judged = name in JUDGE
        c.plot([n], [v], marker='o', ms=8, color=F.SERIES[n], mfc=F.SERIES[n] if judged else 'white', mec=F.SERIES[n],
               mew=1.5, ls='none', zorder=5)
        F.note(c, n + 0.12, v, '%+.1f m\n(%d, %d)' % (v, ii + IX0, jj + IY0), va='center', color=F.TEXT, fontsize=7.5)
    F.band(c, -5, TOL_EXCESS)
    c.axhline(0.0, color=F.THEORY, lw=0.8)
    c.set_xticks(range(len(NAMES)))
    c.set_xticklabels(NAMES)
    c.set_xlim(-0.5, len(NAMES) - 0.3)
    c.set_ylim(-5, 50)
    c.set_ylabel(T('超過の最大 (m)', 'largest excess (m)'))
    c.set_title(T('(c) 判定 2: 河床 + 速度水頭 − 流量を与えるセルの水位', '(c) Item 2: bed + velocity head − level at the inflow cell'))
    F.note(c, -0.4, TOL_EXCESS + 0.8, T('許容 < %.0f m(c3・c3j・c4)。白抜きの c2 は記録' % TOL_EXCESS,
                                       'allowed < %.0f m (c3, c3j, c4); open c2 is recorded' % TOL_EXCESS), va='bottom')
    F.grid(c, axis='y')

    # (d) 道筋に沿う「河床 + 速度水頭」
    for n, name in enumerate(NAMES):
        eta_s, ex, vm, hm = excess(name, z)
        head = np.array([z[j - 1, i - 1] + vm[j - 1, i - 1] ** 2 / (2 * GG) if hm[j - 1, i - 1] >= H_WET else np.nan
                         for i, j in PATH])
        xs_, hs_ = F.steps(s, head)
        d.plot(xs_, hs_, color=F.SERIES[n], lw=1.3 - 0.15 * n, label=LAB[name])
        d.axhline(eta_s, color=F.SERIES[n], lw=0.7, ls=(0, (4, 2)))
    xs_, zs_ = F.steps(s, zb)
    d.fill_between(xs_, 250, zs_, color=F.GROUND, lw=0, zorder=0)
    d.plot(xs_, zs_, color=F.GROUND_LINE, lw=0.8)
    etas = [excess(name, z)[0] for name in NAMES]
    F.label(d, 20, 396, T('破線: 流量を与えるセルの期間最大の水位(%.1f〜%.1f m)', 'dashed: largest level at the inflow cell (%.1f to %.1f m)')
            % (min(etas), max(etas)), ha='left', va='bottom', fontsize=7.5)
    d.set_xlim(-30, s[-1] + 30)
    d.set_ylim(250, 420)
    d.set_xlabel(T('本川の道筋に沿う距離 (m)', 'distance along the main path (m)'))
    d.set_ylabel(T('河床 + 速度水頭 (m)', 'bed + velocity head (m)'))
    d.set_title(T('(d) 本川の道筋に沿う水頭の下限(期間最大流速から)', '(d) Lower bound of the head along the main path'))
    d.legend(loc='lower left', fontsize=7)
    F.grid(d)

    # (e) 道筋に沿う期間最大流速と、損失なしの上限
    eta_hi = max(etas)
    vlim = np.sqrt(2 * GG * np.maximum(eta_hi - zb, 0.0))
    xs_, vl_ = F.steps(s, vlim)
    e.plot(xs_, vl_, color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
           label=T('損失なしの上限 √(2g(η_in − z_b))。η_in = %.1f m' % eta_hi, 'lossless bound √(2g(η_in − z_b)), η_in = %.1f m' % eta_hi))
    for n, name in enumerate(NAMES):
        eta_s, ex, vm, hm = excess(name, z)
        v = np.array([vm[j - 1, i - 1] for i, j in PATH])
        xs_, vs_ = F.steps(s, v)
        e.plot(xs_, vs_, color=F.SERIES[n], lw=1.3 - 0.15 * n, label=LAB[name])
    e.set_xlim(-30, s[-1] + 30)
    e.set_ylim(0, 60)
    e.set_xlabel(T('本川の道筋に沿う距離 (m)', 'distance along the main path (m)'))
    e.set_ylabel(T('期間最大流速 (m/s)', 'largest speed (m/s)'))
    e.set_title(T('(e) 本川の道筋に沿う期間最大流速', '(e) Largest speed along the main path'))
    e.legend(loc='upper left', fontsize=7)
    F.grid(e)
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
