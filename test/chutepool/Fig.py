#!/usr/bin/env python3
"""test/chutepool の図: 落差を落ちた射流が、折れて深い池へ落ち込む所と、池の中の測線の流量。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は ./Run.sh が切り出した入力(cp_z.txt・cp_rw.txt)と make_chutepool.py の定数から描く。結果図は ./Run.sh の
結果(result_<構成>/ の fluxes・probes の 10 秒ごとの記録と、終わりの水深 H0001.txt)を読み、池の流量の揺れは
検定(Check_chutepool.py)の関数 osc と同じ量を描く。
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
from make_chutepool import (NX, NY, DX, IX0, IY0, Q_LO, Q_HI, T_RISE, T_SPIN, T_RAMP, T_END, CASES,  # noqa: E402
                            SOURCE, PROBES, FLUX)
from Check_chutepool import read, osc, T_FROM, TOL_DEV  # noqa: E402

TERRAIN = LinearSegmentedColormap.from_list('terrain_light', ['#f3efe6', '#d8ccb4', '#a8987c', '#6f6453'])
G = 9.8
NAMES = list(CASES)
LAB = {'c2': T('c2(f_dry_head_cap = 2)', 'c2 (f_dry_head_cap = 2)'), 'c3': T('c3(3)', 'c3 (3)'),
       'c4': T('c4(既定の組み合わせ)', 'c4 (default set)')}
# 本川の道筋(切り出しの中のセル番号。河道マスクの線に沿う): 上流端 → 落差 → 池 → 池の出口の落差 → 北辺
PATH = [(1, 7), (1, 8), (2, 9), (3, 10), (4, 11), (5, 12), (5, 13), (4, 14), (5, 15), (6, 15), (7, 15), (8, 15),
        (9, 15), (10, 14), (11, 14), (12, 13), (13, 12), (14, 11), (15, 11), (16, 12), (17, 13), (18, 14), (19, 15),
        (20, 14), (21, 13), (22, 13), (23, 12), (24, 12), (25, 11), (25, 10), (25, 9), (25, 8), (26, 7), (27, 6),
        (27, 5), (26, 4), (25, 4), (24, 3), (23, 2), (22, 2), (21, 1)]


def grid(name):
    return np.array([[float(v) for v in ln.split()] for ln in open(os.path.join(HERE, name)) if ln.strip()])


def xy(i, j):
    """セル (i, j)(切り出しの中の番号。行は北から)の中心(北が上。m)"""
    return (i - 0.5) * DX, (NY - j + 0.5) * DX


def path_s():
    s = [0.0]
    for (a, b), (c, d) in zip(PATH[:-1], PATH[1:]):
        s.append(s[-1] + DX * np.hypot(c - a, d - b))
    return np.array(s)


def source_q(t):
    return np.interp(t, (0.0, T_RISE, T_SPIN, T_SPIN + T_RAMP, T_END), (0.0, Q_LO, Q_LO, Q_HI, Q_HI))


def setup():
    z, rw = grid('cp_z.txt'), grid('cp_rw.txt')
    fig = F.plt.figure(figsize=(11.0, 8.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.3, 0.9], width_ratios=[1.5, 1.0], hspace=0.32, wspace=0.12)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    gr = gs[1, :].subgridspec(1, 2, width_ratios=[0.62, 2.0], wspace=0.22)
    c = fig.add_subplot(gr[0])
    d = fig.add_subplot(gr[1])

    # (a) 平面
    xe, ye = np.arange(NX + 1) * DX, np.arange(NY + 1) * DX
    im = a.pcolormesh(xe, ye, z[::-1], cmap=TERRAIN, shading='flat', vmin=300, vmax=860)
    for j in range(1, NY + 1):
        for i in range(1, NX + 1):
            if rw[j - 1, i - 1] > 0:
                F.rect(a, (i - 1) * DX, (NY - j) * DX, DX, DX, 'none', ec=F.WATER_LINE, lw=0.8, zorder=3)
    xs, ys = xy(*SOURCE)
    F.arrow(a, (-280, ys), (-10, ys))
    F.label(a, -290, ys + 90, T('流入', 'inflow'), ha='left', va='bottom')
    xo, yo = xy(21, 1)
    F.arrow(a, (xo, NY * DX + 10), (xo, NY * DX + 260))
    F.label(a, xo - 60, NY * DX + 150, T('北辺の自由流出', 'free outflow (north edge)'), ha='right', va='center')
    i1, j1, i2, j2 = FLUX
    a.plot([(i1 - 0.5) * DX] * 2, [(NY - j1) * DX, (NY - j2 + 1) * DX], color=F.TEXT, lw=2.2, zorder=6)
    for n, (i, j) in enumerate(PROBES):
        F.probe(a, *xy(i, j))
    F.label(a, *xy(9, 17), T('落差', 'drop'), ha='center', va='center')
    F.label(a, *xy(19, 12), T('池', 'pool'), ha='center', va='center')
    F.label(a, xy(25, 9)[0] - 70, xy(25, 9)[1], T('池の出口の落差', 'pool outlet drop'), ha='right', va='center')
    F.label(a, (i1 - 0.5) * DX, (NY - j2 + 1) * DX + 40, T('測線', 'transect'), ha='center', va='bottom')
    a.set_xlim(-320, NX * DX + 20)
    a.set_ylim(-20, NY * DX + 300)
    a.set_aspect('equal')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    cb = fig.colorbar(im, ax=a, shrink=0.75, pad=0.02)
    cb.set_label(T('地盤高 (m)', 'ground (m)'))
    a.set_title(T('(a) 平面(32 × 21 セル、Δx = 100 m。青枠は河道マスク)', '(a) Plan (32 × 21 cells, Δx = 100 m; blue: channel mask)'))

    # (b) 落差のまわりの拡大(セルの地盤高)
    ib0, ib1, jb0, jb1 = 7, 12, 12, 16
    for j in range(jb0, jb1 + 1):
        for i in range(ib0, ib1 + 1):
            x0, y0 = (i - 1) * DX, (NY - j) * DX
            v = z[j - 1, i - 1]
            col = TERRAIN((v - 300) / 560.0)
            F.rect(b, x0, y0, DX, DX, col, ec='white', lw=1.0)
            if rw[j - 1, i - 1] > 0:
                F.rect(b, x0, y0, DX, DX, 'none', ec=F.WATER_LINE, lw=1.0, zorder=3)
            b.text(x0 + DX / 2, y0 + DX * 0.2, '%.1f' % v, ha='center', va='center', fontsize=8, color=F.TEXT, zorder=5)
    for (p, q), col in ((((8, 15), (9, 15)), F.FLOW), (((9, 15), (10, 14)), F.FLOW), (((10, 14), (11, 14)), F.FLOW),
                        (((11, 14), (12, 13)), F.FLOW)):
        (xa, ya), (xb, yb) = xy(*p), xy(*q)
        b.annotate('', xy=(xb, yb + 12), xytext=(xa, ya + 12),
                   arrowprops=dict(arrowstyle='-|>', color=col, lw=2.0, shrinkA=10, shrinkB=10, mutation_scale=13), zorder=6)
    (xa, ya), (xb, yb) = xy(9, 15), xy(10, 15)
    b.annotate('', xy=(xb, yb + 12), xytext=(xa, ya + 12),
               arrowprops=dict(arrowstyle='-|>', color=F.SERIES[1], lw=1.8, ls=(0, (2, 2)), shrinkA=10, shrinkB=10,
                               mutation_scale=13), zorder=6)
    for n, (i, j) in enumerate(PROBES):
        if ib0 <= i <= ib1 and jb0 <= j <= jb1:
            x, y = xy(i, j)
            F.label(b, x - DX * 0.44, y + DX * 0.44, str(n + 1), ha='left', va='top', fontsize=8)
    b.set_xlim((ib0 - 1) * DX, ib1 * DX)
    b.set_ylim((NY - jb1) * DX, (NY - jb0 + 1) * DX)
    b.set_aspect('equal')
    b.set_xticks([])
    b.set_yticks([])
    for s in b.spines.values():
        s.set_visible(False)
    b.set_title(T('(b) 落差のまわり(地盤高 m。数字はプローブ)', '(b) Around the drop (ground in m; numbers: probes)'))
    b.text(0.0, -0.03, T('青: 本川の流れ。橙の点線: 落差の下のセルから正面の斜面への辺',
                         'blue: main flow. Dotted orange: edge from the cell below the drop to the slope ahead'),
           transform=b.transAxes, fontsize=7.5, color=F.TEXT2, va='top')

    # (c) 流入の流量
    t = np.linspace(0, T_END, 421)
    c.plot(t, source_q(t), color=F.FLOW, lw=1.6)
    c.set_xlim(0, T_END)
    c.set_ylim(0, 5600)
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    c.set_ylabel('Q (m³/s)')
    c.set_title(T('(c) 流入の流量', '(c) Inflow discharge'))
    F.grid(c)

    # (d) 本川の道筋に沿う地盤高
    s = path_s()
    zb = np.array([z[j - 1, i - 1] for i, j in PATH])
    F.section(d, s, zb, None, zmin=300.0)
    k_drop = PATH.index((9, 15))
    zs = z[15 - 1, 10 - 1]
    d.plot([s[k_drop]], [zs], marker='s', ms=6, color=F.HIGH, mec=F.GROUND_LINE, zorder=6)
    F.label(d, s[k_drop] + 60, zs + 3, T('正面の斜面のセル %.1f m(道筋の外)', 'slope cell ahead %.1f m (off the path)') % zs,
            ha='left', va='bottom')
    F.label(d, s[k_drop - 1], 400, T('13 m の落差', '13 m drop'), ha='center', va='bottom')
    k0, k1 = PATH.index((12, 13)), PATH.index((25, 9))
    d.annotate('', xy=(s[k1], 352), xytext=(s[k0], 352),
               arrowprops=dict(arrowstyle='<|-|>', color=F.TEXT2, lw=0.8, mutation_scale=7))
    F.label(d, 0.5 * (s[k0] + s[k1]), 352, T('池(河道マスクの線は池の中で蛇行する)', 'pool (the mask line meanders)'),
            ha='center', va='center')
    k2 = PATH.index((25, 8))
    F.label(d, s[k2] + 40, 352, T('池の出口の落差', 'pool outlet drop'), ha='left', va='center')
    F.label(d, 30, 304, T('上流端(流入)', 'upstream end (inflow)'), ha='left', va='bottom')
    F.label(d, s[-1] - 30, 304, T('北辺', 'north edge'), ha='right', va='bottom')
    d.set_xlim(-60, s[-1] + 60)
    d.set_ylim(300, 410)
    d.set_xlabel(T('本川の道筋に沿う距離 (m)', 'distance along the main path (m)'))
    d.set_ylabel(T('地盤高 (m)', 'ground (m)'))
    d.set_title(T('(d) 本川の道筋に沿う地盤高(図 (a) の河道マスクの線)', '(d) Ground along the main path (channel-mask line in (a))'))
    F.save(fig, 'setup.webp')


def heads(name):
    """落差の下のセル(プローブ 1)の速度水頭、3 が数える入ってくる流れの水頭、正面の斜面の地盤 − 水位"""
    p1 = read(os.path.join(HERE, 'result_%s' % name, 'probes', 'probe0001.csv'))
    p2 = read(os.path.join(HERE, 'result_%s' % name, 'probes', 'probe0002.csv'))
    zs = p2[0][2]
    t, vh, va, gap = [], [], [], []
    for r in p1:
        z, h, vel, q = r[2], r[3], r[6], r[7]
        if h < 0.05:
            continue
        hc = (q * q / G) ** (1.0 / 3.0)
        fr2 = q * q / (G * h ** 3)
        t.append(r[1])
        vh.append(vel * vel / (2 * G))
        va.append(1.5 * hc - h if fr2 > 1.0 else q * q / (2 * G * h * h))
        gap.append(zs - (z + h))
    return np.array(t), np.array(vh), np.array(va), np.array(gap)


def result():
    fig, axs = F.figure(2, 2, width=11.4, height=7.6)
    a, b, c, d = axs.ravel()
    tt = np.linspace(0, T_END, 421)
    a.plot(tt, source_q(tt), color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('与えた流量(上流端)', 'given inflow (upstream end)'))
    for n, name in enumerate(NAMES):
        fl = read(os.path.join(HERE, 'result_%s' % name, 'fluxes', 'flux0001.csv'))
        t = [r[1] for r in fl]
        q = [r[2] for r in fl]
        a.plot(t, q, color=F.SERIES[n], lw=1.5 - 0.3 * n, label=LAB[name])
        k = [i for i in range(len(t)) if t[i] >= T_FROM]
        tm = [t[i] for i in k[3:-3]]
        dv = [q[i] - sum(q[i - 3:i + 4]) / 7.0 for i in k[3:-3]]
        b.plot(tm, dv, color=F.SERIES[n], lw=0.9, label=LAB[name] + T('  最大 %.0f', '  max %.0f') % osc(t, q)[0])
    a.set_xlim(0, T_END)
    a.set_ylim(0, 5600)
    a.set_xlabel(T('時刻 (分)', 'time (min)'))
    a.set_ylabel('Q (m³/s)')
    a.set_title(T('(a) 池の中の測線の流量(10 秒ごと)', '(a) Discharge at the pool transect (every 10 s)'))
    a.legend(loc='lower right', fontsize=8)
    F.grid(a)
    F.band(b, -TOL_DEV, TOL_DEV)
    b.axhline(0.0, color=F.THEORY, lw=0.6)
    b.set_xlim(T_FROM, T_END)
    b.set_ylim(-140, 100)
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel(T('ずれ (m³/s)', 'deviation (m³/s)'))
    b.set_title(T('(b) 判定 2: 1 分の移動平均(7 点)からのずれ', '(b) Item 2: deviation from the 1-min moving average (7 points)'))
    b.legend(loc='lower center', fontsize=7.5, ncol=3)
    F.note(b, T_FROM + 2, 84, T('許容 ±%.0f m³/s' % TOL_DEV, 'allowed ±%.0f m³/s' % TOL_DEV), va='bottom')
    F.grid(b)

    # (c) 落差の下のセルの水頭(c3)
    t, vh, va, gap = heads('c3')
    c.plot(t, gap, color=F.THEORY, lw=1.2, ls=(0, (4, 2)), label=T('正面の斜面の地盤 − 水位', 'slope ground − level'))
    c.plot(t, vh, color=F.SERIES[0], lw=1.4, label=T('速度水頭 |V|²/2g', 'velocity head |V|²/2g'))
    c.plot(t, va, color=F.SERIES[1], lw=1.4, label=T('3 が数える高さ(限界流の比エネルギー − 水深)', 'height counted by 3 (critical specific energy − depth)'))
    t4, _, va4, gap4 = heads('c4')
    c.plot(t4, va4, color=F.SERIES[1], lw=0.9, ls=(0, (1, 1.5)), label=T('同じ高さの c4', 'the same for c4'))
    c.set_xlim(0, T_END)
    c.set_ylim(0, 16)
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    c.set_ylabel(T('高さ (m)', 'height (m)'))
    c.set_title(T('(c) 落差の下のセル(プローブ 1。c3)', '(c) Cell below the drop (probe 1; c3)'))
    c.legend(loc='lower right', fontsize=7.5)
    F.grid(c)

    # (d) 終わり(210 分)の水位の縦断
    z = grid('cp_z.txt')
    s = path_s()
    zb = np.array([z[j - 1, i - 1] for i, j in PATH])
    xs_, zs_ = F.steps(s, zb)
    d.fill_between(xs_, 300, zs_, color=F.GROUND, lw=0, zorder=1)
    d.plot(xs_, zs_, color=F.GROUND_LINE, lw=0.9, zorder=3)
    for n, name in enumerate(NAMES):
        h = grid(os.path.join('result_%s' % name, 'H0001.txt'))
        eta = np.array([z[j - 1, i - 1] + h[j - 1, i - 1] for i, j in PATH])
        xe_, ee_ = F.steps(s, eta)
        d.plot(xe_, ee_, color=F.SERIES[n], lw=1.5 - 0.3 * n, zorder=4 + n, label=LAB[name])
    d.set_xlim(-60, s[-1] + 60)
    d.set_ylim(300, 410)
    d.set_xlabel(T('本川の道筋に沿う距離 (m)', 'distance along the main path (m)'))
    d.set_ylabel(T('水位・地盤高 (m)', 'level, ground (m)'))
    d.set_title(T('(d) 210 分(5,000 m³/s)の水位の縦断', '(d) Water level along the main path at 210 min (5,000 m³/s)'))
    d.legend(loc='upper right', fontsize=8)
    F.grid(d)
    fig.tight_layout()
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
