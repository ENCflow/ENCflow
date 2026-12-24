#!/usr/bin/env python3
"""test/wfcurrent の図: 勾配 1/80 の海浜で、波浪場が流れに及ぼす作用(セットアップ・沿岸流)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result_setup.webp・figs/result_current.webp・figs/result_mask.svg(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の地形(z.txt・z_rot.txt)と param*.txt の値から描く。結果図は ./Run.sh の結果
(result_*/ の最終出力 9998 の bil)を読み、Check_wfcurrent.py と同じ量(中央の行 j = 4 の水位と
set-down・Bowen の勾配、沿岸流とセルごとの閉じた形)を組み立てて描く。y の成分(v など)は
南向きが正なので、図では北向きの沿岸流 −v を正に描く。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from Check_wfcurrent import (NX, NY, DX, JC, G, RHO, GAMMA, HMIN, read_bil,  # noqa: E402
                             wavenumber, param_value)

XC = (np.arange(NX) + 0.5) * DX           # セル中心の x (m)
SIG = 2.0 * math.pi / 8.0                 # T = 8 s
KB = 1.0 / (1.0 + 8.0 / (3.0 * GAMMA ** 2))   # Bowen ら (1968) の K


def res(tag):
    return os.path.join(HERE, 'result' if tag == 'base' else 'result_' + tag)


def fields(tag, names):
    d = res(tag)
    a = {n: np.array(read_bil(d, n)) for n in names}
    a['Z'] = np.array(read_bil(d, 'Z', '0000'))
    a['h'] = a['E'] - a['Z'] if 'E' in a else None
    return a


def rn(tag):
    return param_value(os.path.join(HERE, 'param.txt' if tag == 'base' else 'param_%s.txt' % tag), 'rn0')


# ---------------------------------------------------------------- 配置図
def setup():
    z = np.loadtxt(os.path.join(HERE, 'z.txt'))[JC]
    xs = XC[np.argmin(np.abs(z))] if np.any(z == 0) else np.interp(0.0, z, XC)   # 汀線(z = 0)
    slope = (z[1] - z[0]) / DX
    L, W = NX * DX, NY * DX
    fig = F.plt.figure(figsize=(11.0, 6.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.25], width_ratios=[4.4, 1.0], hspace=0.45, wspace=0.18)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[:, 1])

    # (a) 平面(北が上。縦を 3 倍に誇張)
    ex = 3.0
    F.rect(a, 0, 0, xs, W, F.WATER, zorder=1)
    F.rect(a, xs, 0, L - xs, W, F.GROUND, zorder=1)
    F.rect(a, 0, (NY - JC - 1) * DX, xs, DX, F.WINDOW, zorder=2)
    F.label(a, 560, (NY - JC - 0.5) * DX, T('判定に使う中央の行 j = 4', 'central row j = 4 used by the checks'),
            ha='center', va='center')
    for y in (0.0, W):
        a.plot([0, L], [y, y], color=F.WALL, lw=1.3, ls=(0, (4, 2)), zorder=4)
    F.note(a, 1150, W + 4, T('南北: 側方 Neumann(波・流れとも)', 'N and S: lateral Neumann (waves and flow)'),
           ha='right', va='bottom')
    a.plot([0, 0], [0, W], color=F.FLOW, lw=2.0, zorder=4)
    ang = math.radians(20.0)
    for y0 in (12, 36, 60):
        F.arrow(a, (20, y0), (20 + 120 * math.cos(ang), y0 + 120 * math.sin(ang) / ex), color=F.FLOW, lw=1.3)
    F.label(a, 160, 8, T('入射: 不規則波 $H_{m0}$ = 1 m, T = 8 s, 20°', 'incident: random waves $H_{m0}$ = 1 m, T = 8 s, 20°'),
            ha='left', va='center')
    F.note(a, 0, W + 4, T('西: 波の入射、流れの長波放射', 'W: incident waves, long-wave radiation for the flow'),
           ha='left', va='bottom')
    a.axvline(xs, color=F.GROUND_LINE, lw=0.9, zorder=3)
    F.note(a, xs + 6, W / 2, T('陸\n(乾き)', 'land\n(dry)'), ha='left', va='center')
    F.dim(a, (0, -14), (xs, -14), T('汀線まで %.0f m(%d × %d セル, Δx = Δy = %.0f m)' % (xs, NX, NY, DX),
                                    '%.0f m to the shoreline (%d × %d cells, Δx = Δy = %.0f m)' % (xs, NX, NY, DX)))
    a.set_xlim(-20, L + 10)
    a.set_ylim(-24, W + 14)
    a.set_aspect(ex)
    a.set_yticks([0, 40, 80])
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面(基本。縦を 3 倍に誇張)', '(a) Plan (base; vertical scale ×3)'))

    # (b) 岸沖の断面
    zmin = F.section(b, XC, z, eta=np.where(z < 0, 0.0, np.nan), zmin=-15.0, cells=False)
    b.plot([0, L], [-5.0, -5.0], color=F.SERIES[1], lw=1.2, ls=(0, (5, 2)), zorder=5,
           label=T('flat の海底(z = −5 m、東は壁)', 'bed of flat (z = −5 m, wall at the east)'))
    b.plot([L, L], [-5.0, 1.5], color=F.WALL, lw=2.5, zorder=5)
    F.dim(b, (XC[0], 0.0), (XC[0], z[0]), T('%.2f m' % -z[0], '%.2f m' % -z[0]), offset=(70, 0))
    F.label(b, 330, (330 - xs) * slope - 1.6, T('勾配 1/%.0f' % (1 / slope), 'slope 1/%.0f' % (1 / slope)),
            ha='left', va='center')
    F.label(b, xs, 1.4, T('汀線 x = %.0f m' % xs, 'shoreline x = %.0f m' % xs), ha='center', va='bottom')
    F.dim(b, (850, -1.0), (xs, -1.0), T('砕波帯', 'surf zone'))
    b.set_xlim(0, L)
    b.set_ylim(zmin, 3.0)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 z (m)', 'elevation z (m)'))
    b.legend(loc='upper left')
    F.grid(b)
    b.set_title(T('(b) 岸沖の断面(静水位 0 m)', '(b) Cross-shore section (still water level 0 m)'))

    # (c) 90° 回した格子(rot・rotdiff)
    zr = np.loadtxt(os.path.join(HERE, 'z_rot.txt'))
    ny_r, nx_r = zr.shape
    ys = L - xs                      # 回した格子の汀線(南が陸)
    F.rect(c, 0, ys, nx_r * DX, L - ys, F.WATER, zorder=1)
    F.rect(c, 0, 0, nx_r * DX, ys, F.GROUND, zorder=1)
    for x in (0.0, nx_r * DX):
        c.plot([x, x], [0, L], color=F.WALL, lw=1.3, ls=(0, (4, 2)), zorder=4)
    c.plot([0, nx_r * DX], [L, L], color=F.FLOW, lw=2.0, zorder=4)
    ang = math.radians(290.0)
    for x0 in (14, 44):
        F.arrow(c, (x0, L - 30), (x0 + 30 * math.cos(ang) * 0.6, L - 30 + 300 * math.sin(ang) * 0.6), lw=1.2)
    F.note(c, nx_r * DX / 2, L + 30, T('北: 入射・長波放射', 'N: incident,\nlong-wave radiation'), ha='center', va='bottom')
    F.note(c, nx_r * DX / 2, ys / 2, T('陸', 'land'), ha='center', va='center')
    F.note(c, nx_r * DX + 6, 600, T('東西: 側方\nNeumann', 'E and W:\nlateral\nNeumann'), ha='left', va='center')
    c.set_xlim(0, nx_r * DX)
    c.set_ylim(0, L + 160)
    c.set_xticks([0, 80])
    c.set_xlabel('x (m)')
    c.set_ylabel('y (m)')
    c.set_title(T('(c) rot・rotdiff\n(%d × %d セル)' % (nx_r, ny_r), '(c) rot, rotdiff\n(%d × %d cells)' % (nx_r, ny_r)))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- セットアップ
def result_setup():
    a = fields('setup', ['E', 'Wh'])
    j = JC
    h = a['h'][j]
    E = a['E'][j]
    H = a['Wh'][j]
    wet = h >= HMIN
    k = np.array([wavenumber(SIG, hh) if hh >= HMIN else np.nan for hh in h])
    hb = 0.88 / k * np.tanh(GAMMA * k * h / 0.88)
    ib = int(np.argmax(wet & (H >= 0.98 * hb)))          # Check の砕波の始まり(0 始まり)
    sd = -H ** 2 * k / (8.0 * np.sinh(2.0 * k * h))
    sdr = sd - sd[0]
    sb = sdr[ib - 2]
    # 砕波帯の勾配 K(Check と同じ中心差分。0.3 m <= h <= 1.5 m)
    ks, xk = [], []
    for i in range(ib + 1, NX - 1):
        if h[i] < 0.3:
            break
        if h[i] > 1.5:
            continue
        slope = (a['Z'][j][i + 1] - a['Z'][j][i - 1]) / (2.0 * DX)
        ks.append((E[i + 1] - E[i - 1]) / (2.0 * DX) / slope)
        xk.append(XC[i])
    ks, xk = np.array(ks), np.array(xk)

    fig, ax = F.figure(2, 2, width=11.0, height=6.8)
    fig.subplots_adjust(hspace=0.42, wspace=0.25)
    ax = ax.ravel()
    x0, x1 = 600, 1110
    m = wet & (XC >= x0)
    # (a) 波高
    ax[0].plot(*F.steps(XC[m], H[m]), color=F.SERIES[0], lw=1.2, label=T('計算 H', 'model H'))
    ms = m & (XC >= XC[ib])
    ax[0].plot(XC[ms], GAMMA * h[ms], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('γh(飽和砕波)', 'γh (saturated breaking)'))
    ax[0].axvline(XC[ib], color=F.TEXT2, lw=0.8, ls=':')
    F.note(ax[0], XC[ib] - 5, 0.62, T('砕波の始まり\ni = %d' % (ib + 1), 'breaking starts\ni = %d' % (ib + 1)), ha='right')
    ax[0].set_xlim(x0, x1)
    ax[0].set_ylim(0, 1.5)
    ax[0].set_xlabel('x (m)')
    ax[0].set_ylabel(T('波高 H (m)', 'wave height H (m)'))
    ax[0].legend(loc='lower left')
    F.grid(ax[0])
    ax[0].set_title(T('(a) 規則波の波高', '(a) Regular-wave height'))

    # (b) 水位の全体(set-up と Bowen の勾配)
    zz = a['Z'][j]
    i1 = int(np.argmin(np.abs(XC - xk[0])))
    mm = (XC >= xk[0] - 2 * DX) & (XC <= xk[-1] + DX)
    ax[1].plot(XC[mm], (E[i1] - E[0] + KB * (zz[mm] - zz[i1])) * 1e3, color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
               label=T('Bowen ら: 勾配 K dz/dx', 'Bowen et al.: slope K dz/dx'))
    ax[1].plot(XC[m], (E[m] - E[0]) * 1e3, color=F.SERIES[0], lw=0, marker='o', ms=2.4,
               label=T('計算 η − η(i = 1)', 'model η − η(i = 1)'))
    ax[1].axvline(XC[ib], color=F.TEXT2, lw=0.8, ls=':')
    ax[1].set_xlim(x0, x1)
    ax[1].set_xlabel('x (m)')
    ax[1].set_ylabel(T('平均水位 η (mm)', 'mean water level η (mm)'))
    ax[1].legend(loc='upper left')
    F.grid(ax[1])
    ax[1].set_title(T('(b) 砕波帯の set-up', '(b) Set-up in the surf zone'))

    # (c) 砕波帯より沖の set-down
    off = np.arange(NX) < ib - 1
    ax[2].fill_between(XC[off], (sdr - 0.02 * abs(sb))[off] * 1e3, (sdr + 0.02 * abs(sb))[off] * 1e3,
                       color=F.BAND, lw=0, label=T('許容(砕波点の set-down の 2 %)', 'tolerance (2 % of the set-down at the breaker)'))
    ax[2].plot(XC[off], sdr[off] * 1e3, color=F.THEORY, lw=1.0,
               label=T('Longuet-Higgins & Stewart', 'Longuet-Higgins & Stewart'))
    ax[2].plot(XC[off], (E[off] - E[0]) * 1e3, color=F.SERIES[0], lw=0, marker='o', ms=2.2,
               label=T('計算 η − η(i = 1)', 'model η − η(i = 1)'))
    ax[2].set_xlim(0, XC[ib])
    ax[2].set_ylim(-60, 5)
    ax[2].set_xlabel('x (m)')
    ax[2].set_ylabel(T('平均水位 η (mm)', 'mean water level η (mm)'))
    ax[2].legend(loc='lower left')
    F.grid(ax[2])
    ax[2].set_title(T('(c) 砕波帯より沖の set-down(i < %d)' % ib, '(c) Set-down offshore of breaking (i < %d)' % ib))

    # (d) 砕波帯の勾配 K
    F.band(ax[3], 0.92 * KB, 1.04 * KB, label=T('許容 −8 %〜+4 %', 'tolerance −8 % to +4 %'))
    ax[3].axhline(KB, color=F.THEORY, lw=1.0, label=T('Bowen ら K = %.4f' % KB, 'Bowen et al. K = %.4f' % KB))
    ax[3].plot(xk, ks, color=F.SERIES[0], lw=0, marker='o', ms=3.5, label=T('計算(中心差分)', 'model (central difference)'))
    ax[3].set_ylim(0.15, 0.21)
    ax[3].set_xlabel('x (m)')
    ax[3].set_ylabel(T('K = (dη/dx) / (dz/dx)', 'K = (dη/dx) / (dz/dx)'))
    ax[3].legend(loc='lower left')
    F.grid(ax[3])
    ax[3].set_title(T('(d) set-up の勾配(0.3 m ≤ h ≤ 1.5 m)', '(d) Set-up slope (0.3 m ≤ h ≤ 1.5 m)'))
    F.save(fig, 'result_setup.webp')


# ---------------------------------------------------------------- 沿岸流
def closed_form(tag):
    """Check_wfcurrent.alongshore_closed と同じ、セルごとの閉じた形 v = v_S + a(中央の行)"""
    a = fields(tag, ['E', 'u', 'v', 'Wh', 'Wu', 'Wfy', 'Wsx', 'Wsy', 'Wb'])
    j = JC
    n = rn(tag)
    h = a['h'][j]
    vp = np.full(NX, np.nan)
    for i in range(NX):
        if h[i] < HMIN or a['Wh'][j][i] <= 0.0:
            continue
        ue = a['u'][j][i] - a['Wsx'][j][i]
        aq = ue * ue + (1.16 * a['Wu'][j][i]) ** 2
        r = a['Wfy'][j][i] * h[i] ** (1.0 / 3.0) / (RHO * G * n * n)
        a2 = (-aq + math.sqrt(aq * aq + 4.0 * r * r)) / 2.0
        vp[i] = a['Wsy'][j][i] + math.copysign(math.sqrt(a2), r)
    return a['v'][j], vp, a


def result_current():
    fig, ax = F.figure(2, 2, width=11.0, height=7.0)
    fig.subplots_adjust(hspace=0.42, wspace=0.25)
    ax = ax.ravel()
    # (a) 一様水深
    v, vp, _ = closed_form('flat')
    vmax = np.max(np.abs(v))
    ax[0].fill_between(XC, -vp - 0.02 * vmax, -vp + 0.02 * vmax, color=F.BAND, lw=0,
                       label=T('許容(最大の 2 %)', 'tolerance (2 % of the maximum)'))
    ax[0].plot(XC, -vp, color=F.THEORY, lw=1.0, label=T('閉じた形 v_S + v_E', 'closed form v_S + v_E'))
    ax[0].plot(XC, -v, color=F.SERIES[0], lw=0, marker='o', ms=2.0, label=T('計算', 'model'))
    ax[0].set_xlim(0, NX * DX)
    ax[0].set_ylim(0, 0.07)
    ax[0].set_xlabel('x (m)')
    ax[0].set_ylabel(T('北向きの沿岸流 −v (m/s)', 'northward current −v (m/s)'))
    ax[0].legend(loc='lower right')
    F.grid(ax[0])
    ax[0].set_title(T('(a) flat: 水深 5 m、底面摩擦の散逸だけ', '(a) flat: depth 5 m, friction dissipation only'))

    # (b) 海浜: ローラーあり(基本)となし
    x0, x1 = 700, 1110
    vb, vpb, ab = closed_form('base')
    vl, vpl, _ = closed_form('long')
    vmb = np.max(np.abs(vb))
    m = ~np.isnan(vpb)
    ax[1].fill_between(XC[m], -vpb[m] - 0.05 * vmb, -vpb[m] + 0.05 * vmb, color=F.BAND, lw=0,
                       label=T('許容(最大の 5 %)', 'tolerance (5 % of the maximum)'))
    ax[1].plot(XC[m], -vpb[m], color=F.THEORY, lw=1.0, label=T('閉じた形(ローラーあり)', 'closed form (roller)'))
    ml = ~np.isnan(vpl)
    ax[1].plot(XC[ml], -vpl[ml], color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
               label=T('閉じた形(ローラーなし)', 'closed form (no roller)'))
    ax[1].plot(XC[m], -vb[m], color=F.SERIES[0], lw=0, marker='o', ms=2.4, label=T('計算 基本(ローラーあり)', 'model base (roller)'))
    ax[1].plot(XC[ml], -vl[ml], color=F.SERIES[1], lw=0, marker='s', ms=2.2, label=T('計算 long(ローラーなし)', 'model long (no roller)'))
    ax[1].set_xlim(x0, x1)
    ax[1].set_ylim(-0.01, 0.27)
    ax[1].set_xlabel('x (m)')
    ax[1].set_ylabel(T('北向きの沿岸流 −v (m/s)', 'northward current −v (m/s)'))
    ax[1].legend(loc='upper left')
    F.grid(ax[1])
    ax[1].set_title(T('(b) 海浜の沿岸流(勾配 1/80)', '(b) Longshore current on the 1/80 beach'))

    # (c) セルごとの差(判定の量)
    F.band(ax[2], -0.05, 0.05, label=T('許容 ±5 %(海浜)', 'tolerance ±5 % (beach)'))
    for yy in (-0.02, 0.02):
        ax[2].axhline(yy, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)))
    F.note(ax[2], 1195, 0.023, T('±2 %(flat)', '±2 % (flat)'), va='bottom', ha='right')
    for k, (tag, name) in enumerate([('flat', 'flat'), ('long', T('long(ローラーなし)', 'long (no roller)')),
                                     ('base', T('基本(ローラーあり)', 'base (roller)')),
                                     ('cur', T('cur(流れの波への作用)', 'cur (current on the waves)'))]):
        v, vp, _ = closed_form(tag)
        vm = np.max(np.abs(v))
        mm = ~np.isnan(vp) & (XC >= x0)
        ax[2].plot(XC[mm], (v[mm] - vp[mm]) / vm, color=F.SERIES[k], lw=1.0, marker='o', ms=1.8, label=name,
                   ls=(0, (4, 2)) if tag == 'cur' else '-')
    ax[2].set_xlim(x0, NX * DX)
    ax[2].set_ylim(-0.065, 0.085)
    ax[2].set_xlabel('x (m)')
    ax[2].set_ylabel(T('(v − 閉じた形) / max|v|', '(v − closed form) / max|v|'))
    ax[2].legend(loc='upper left', ncol=2)
    F.grid(ax[2])
    ax[2].set_title(T('(c) セルごとの閉じた形との差', '(c) Difference from the per-cell closed form'))

    # (d) 水平混合の効果
    for k, (tag, name) in enumerate([('base', T('基本', 'base')),
                                     ('diff', T('diff(ν = 0.5 m²/s)', 'diff (ν = 0.5 m²/s)')),
                                     ('mix', T('mix(砕波の混合 M = 1)', 'mix (breaking mixing M = 1)'))]):
        a = fields(tag, ['E', 'v'])
        vv = a['v'][JC]
        mm = (a['h'][JC] >= HMIN) & (XC >= x0)
        ax[3].plot(XC[mm], -vv[mm], color=F.SERIES[k], lw=1.2, label='%s: max %.4f m/s' % (name, np.max(np.abs(vv))))
    ax[3].set_xlim(x0, x1)
    ax[3].set_ylim(-0.01, 0.32)
    ax[3].set_xlabel('x (m)')
    ax[3].set_ylabel(T('北向きの沿岸流 −v (m/s)', 'northward current −v (m/s)'))
    ax[3].legend(loc='upper left')
    F.grid(ax[3])
    ax[3].set_title(T('(d) 水平の拡散で最大が下がり分布が広がる', '(d) Horizontal mixing lowers and widens the current'))
    F.save(fig, 'result_current.webp')


# ---------------------------------------------------------------- 計算しないセルでできた岸(mask。developer.md §230)
def result_mask():
    nxm = 123
    v = np.fromfile(os.path.join(HERE, 'result_mask', 'v9998.bil'), '<f4').reshape(NY, nxm)[:, :NX].astype(float)
    b = np.fromfile(os.path.join(HERE, 'result_flat', 'v9998.bil'), '<f4').reshape(NY, NX).astype(float)
    fig, (a, c) = F.figure(1, 2, width=10.6, height=3.9, gridspec_kw=dict(width_ratios=[1.15, 1.0], wspace=0.22))

    # (a) 北東の角の拡大: 岸の列(120)と、計算しない列(121〜)、辺の外の鏡像
    for i in range(118, 124):
        for j in range(0, 4):                      # j = 0 は辺の外(鏡像)
            col = F.GROUND if i > NX else ('#dcebfb' if j == 0 else F.WATER)
            F.rect(a, i - 0.5, -j - 0.5, 1, 1, col, ec='white', lw=1.0)
    a.plot([117.5, 123.5], [-0.5, -0.5], color=F.WALL, lw=1.6, ls=(0, (4, 2)), zorder=4)
    a.plot([NX + 0.5] * 2, [0.5, -3.5], color=F.WALL, lw=2.6, solid_capstyle='butt', zorder=4)
    for j in (1, 2, 3):
        a.plot(NX, -j, 'o', ms=5, color=F.FLOW, zorder=6)
        for di, dj in ((-1, 1), (0, 1)):           # 開いた面(北西・北)
            F.arrow(a, (NX, -j), (NX + 0.62 * di, -j + 0.62 * dj), lw=1.3)
        a.plot([NX, NX + 0.42], [-j, -j + 0.42], color=F.SERIES[7], lw=1.6, zorder=6)
        a.plot([NX + 0.42], [-j + 0.42], marker='x', ms=7, mew=2.0, color=F.SERIES[7], zorder=7)
    F.label(a, 118.0, 0, T('辺の外\n(鏡像)', 'outside\n(mirror)'), ha='center', va='center')
    F.label(a, 122.1, -1.5, T('計算しないセル\n(マスク 0)', 'cells outside\nthe mask'), ha='center', va='center')
    F.note(a, 123.6, -0.5, T('側方\nNeumann\nの辺', 'lateral\nNeumann\nedge'), ha='left', va='center')
    a.set_xlim(117.4, 124.6)
    a.set_ylim(-3.6, 0.6)
    a.set_aspect('equal')
    a.set_xticks(range(118, 124))
    a.set_yticks([0, -1, -2, -3])
    a.set_yticklabels(['0', '1', '2', '3'])
    a.set_xlabel(T('列 i', 'column i'))
    a.set_ylabel(T('行 j', 'row j'))
    a.set_title(T('(a) mask の北東の角。×: 閉じる斜めの面', '(a) NE corner of mask; ×: closed diagonal faces'))

    # (b) 岸の列の沿岸流
    j = np.arange(1, NY + 1)
    c.plot(j, -b[:, NX - 1], color=F.SERIES[0], lw=2.0, label=T('flat(岸 = 格子の東の端の壁)', 'flat (shore = east edge of the grid)'))
    c.plot(j, -v[:, NX - 1], ls='none', marker='o', ms=7, mfc='none', mec=F.SERIES[1], mew=1.6,
           label=T('mask(岸 = 計算しないセル)', 'mask (shore = cells outside the mask)'))
    c.set_ylim(0, 0.05)
    c.set_xlim(0.5, NY + 0.5)
    c.set_xlabel(T('行 j(北 → 南。1 と 8 が側方 Neumann の辺)', 'row j (north → south; 1 and 8 lie on the lateral Neumann edges)'))
    c.set_ylabel(T('岸の列の北向きの沿岸流 (m/s)', 'northward current next to the shore (m/s)'))
    c.legend(loc='upper right')
    F.grid(c)
    c.set_title(T('(b) 岸の列(120)の沿岸流', '(b) Current in the column next to the shore (120)'))
    F.save(fig, 'result_mask.svg')


def main():
    setup()
    need = ['result_setup', 'result_flat', 'result_long', 'result', 'result_cur', 'result_diff', 'result_mix', 'result_mask']
    if all(os.path.isfile(os.path.join(HERE, d, 'E9998.bil')) for d in need):
        result_setup()
        result_current()
        result_mask()
    else:
        print('result_* not found; run ./Run.sh first (only the setup figure was drawn)')


if __name__ == '__main__':
    main()
