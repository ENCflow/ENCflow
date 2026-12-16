#!/usr/bin/env python3
"""test/bldgdrag の図: 家屋のある水路の等流(家屋の抗力項と辺の通過率の検定)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)から描く。結果図は ./Run.sh の結果(result_shallow・result_deep・
result_dense の H0002・V0002)を読み、検定(Check_bldgdrag.py)と同じ区間(x = 300〜900 m)と同じ理論値
(make_init.py の uniform_depth)で正規化する。図 (c) の誤りの式・抗力なし・家屋なしの水深は、make_init.py の
定数で解いた理論値(計算はしていない)。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import NX, NY, DX, S, N, G, W, X1, X2, BANK, CONFIGS, rows, uniform_depth, manning_depth, nodrag_depth, drag_coef  # noqa: E402

CFG = list(CONFIGS)                     # shallow, deep, dense
FRAC5 = 0.5                             # Check_bldgdrag.py の項目 5 の下限 FRAC_DRAG
TOL_U = 0.005                           # Check_bldgdrag.py の項目 4 の許容


def bisect(f):
    lo, hi = 1.0e-3, 100.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if f(mid) > 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def wrong_depths(c):
    """比べる等流水深(理論値): 抗力の係数に水深を掛けた誤りの式(developer.md §107)、
    辺の流量に空隙率を掛けない誤りの連続式 q = V h(developer.md §148)、抗力なし(空隙率だけ)。"""
    fr = lambda h: c['gv'] * G * N * N * h ** (-4.0 / 3.0)  # noqa: E731
    hx = bisect(lambda h: (fr(h) + drag_coef(c) * h) * (c['q'] / (c['gv'] * h)) ** 2 - c['gv'] * G * S)
    hq = bisect(lambda h: (fr(h) + drag_coef(c)) * (c['q'] / h) ** 2 - c['gv'] * G * S)
    hn = nodrag_depth(c)                                                                  # 抗力なし(空隙率だけ)
    return hx, hq, hn


def load(cfg, name, k=2):
    return np.loadtxt(os.path.join(HERE, 'result_%s' % cfg, '%s%04d.txt' % (name, k)))


def setup():
    fig = F.plt.figure(figsize=(11.0, 6.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.25], width_ratios=[1.15, 1.0], hspace=0.5, wspace=0.28)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    j1, j2 = rows()
    L = NX * DX

    # (a) 平面(y は 4 倍に引き伸ばす)
    ys = 4.0
    y0, y1 = (NY - j2) * DX * ys, (NY - j1 + 1) * DX * ys      # 北が上(行 1 が上)
    F.rect(a, 0, 0, L, NY * DX * ys, F.HIGH)
    F.rect(a, 0, y0, L, y1 - y0, F.WATER)
    F.rect(a, X1, y0, X2 - X1, y1 - y0, F.WINDOW, alpha=0.9, zorder=2)
    for x in np.arange(20.0, L, 40.0):
        for yy in (y0 + 0.28 * (y1 - y0), y0 + 0.72 * (y1 - y0)):
            xs = x + (20.0 if yy > y0 + 0.5 * (y1 - y0) else 0.0)
            if xs < L - 10:
                F.rect(a, xs - 5, yy - 5 * ys / 2.2, 10, 10 * ys / 2.2, F.GROUND_LINE, zorder=3)
    F.label(a, (X1 + X2) / 2, y1 + 22, T('計測区間 x = 300〜900 m', 'measurement x = 300–900 m'), ha='center', va='bottom')
    a.plot([X1, X1], [y0, y1 + 20], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    a.plot([X2, X2], [y0, y1 + 20], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    F.arrow(a, (-170, (y0 + y1) / 2), (-5, (y0 + y1) / 2), color=F.FLOW)
    F.label(a, -175, y1 + 8, T('区間流入\nQ = q·W·Δx', 'inflow\nQ = q·W·Δx'), ha='left', va='bottom')
    F.arrow(a, (L + 5, (y0 + y1) / 2), (L + 170, (y0 + y1) / 2), color=F.FLOW)
    F.label(a, L + 175, y1 + 8, T('自由流出', 'free\noutflow'), ha='right', va='bottom')
    F.label(a, 1150, y1 + 22, T('乾いた地盤(河床 +%g m)' % BANK, 'dry ground (bed +%g m)' % BANK), ha='center', va='bottom')
    F.label(a, 1150, y0 - 22, T('幅 W = %d セル(%g m)の水路の全体に家屋(空隙率 gv・平均寸法 B)を一様に置く(模式)' % (W, W * DX),
                                'buildings (void ratio gv, mean size B) uniform over the whole channel, W = %d cells (%g m) wide (schematic)' % (W, W * DX)),
            ha='center', va='top')
    a.set_xlim(-190, L + 190)
    a.set_ylim(-10, NY * DX * ys + 10)
    a.set_yticks([])
    a.spines['left'].set_visible(False)
    a.set_xlabel(T('x (m)  ― 勾配 S = %g で西(左)が高い。長さ %g m、Δx = Δy = %g m、n = %g' % (S, L, DX, N),
                   'x (m)  ― slope S = %g, higher in the west (left). Length %g m, Δx = Δy = %g m, n = %g' % (S, L, DX, N)))
    a.set_title(T('(a) 平面(縦は 4 倍に引き伸ばしてある)', '(a) Plan (vertical scale stretched 4 times)'))

    # (b) 横断(下流から見る。gv = 0.7 の構成)
    cs = CONFIGS['deep']
    js = np.arange(1, NY + 1)
    yc = (js - 0.5) * DX
    zb = np.where((js >= j1) & (js <= j2), 0.0, BANK)
    hu = {k: uniform_depth(v) for k, v in CONFIGS.items()}
    eta = np.where((js >= j1) & (js <= j2), hu['deep'], BANK)
    F.section(b, yc, zb, eta, zmin=-2.0)
    for j in range(j1, j2 + 1):
        wb = (1.0 - cs['gv']) * DX
        F.rect(b, (j - 0.5) * DX - wb / 2, 0.0, wb, 7.5, F.GROUND_LINE, zorder=5)
    b.plot([(j1 - 1) * DX, j2 * DX], [hu['shallow']] * 2, color=F.WATER_LINE, lw=1.0, ls=(0, (3, 2)), zorder=6)
    F.label(b, (j1 - 1) * DX + 1, hu['deep'] + 0.35,
            T('deep の h_u = %.2f m' % hu['deep'], 'h_u of deep = %.2f m' % hu['deep']), ha='left', va='bottom')
    F.label(b, j2 * DX + 0.5, hu['shallow'] + 0.15,
            T('shallow の h_u = %.2f m' % hu['shallow'], 'h_u of shallow = %.2f m' % hu['shallow']), ha='left', va='bottom')
    F.label(b, (j1 + j2) / 2 * DX - DX / 2, 8.6, T('家屋(セルの面積の 1 − gv。模式)', 'buildings (1 − gv of the cell area; schematic)'),
            ha='center', va='bottom')
    F.dim(b, ((j1 - 1) * DX, -1.2), (j2 * DX, -1.2), 'W = %g m' % (W * DX))
    b.set_xlim(0, NY * DX)
    b.set_ylim(-2.0, BANK + 1.5)
    b.set_xlabel(T('y (m)', 'y (m)'))
    b.set_ylabel(T('河床からの高さ (m)', 'height above the bed (m)'))
    b.set_title(T('(b) 横断(gv = 0.7 の構成。下流から見る)', '(b) Cross-section (gv = 0.7; looking downstream)'))

    # (c) 等流での抵抗の内訳(理論値)
    yk = np.arange(len(CFG))[::-1]
    for k, cfg in zip(yk, CFG):
        cc = CONFIGS[cfg]
        h = hu[cfg]
        fric = cc['gv'] * G * N * N * h ** (-4.0 / 3.0)
        drag = drag_coef(cc)
        sf = fric / (fric + drag)
        c.barh(k, sf, 0.55, color=F.SERIES[0], label=T('底面の摩擦(マニング)', 'bed friction (Manning)') if k == yk[0] else None)
        c.barh(k, 1 - sf, 0.55, left=sf, color=F.SERIES[1],
               label=T('家屋の抗力', 'building drag') if k == yk[0] else None)
        F.note(c, 1.03, k, 'gv %g, B %g m, cd %g, kk %g\nq = %g m²/s, h_u = %.3f m' % (cc['gv'], cc['bb'], cc['cd'], cc['kk'],
                                                                                     cc['q'], h),
               ha='left', va='center', color=F.TEXT)
        F.note(c, sf / 2 if sf > 0.2 else sf + 0.02, k, '%.0f %%' % (100 * sf), ha='center' if sf > 0.2 else 'left',
               va='center', color=F.TEXT, fontsize=7.5, bbox=dict(fc='white', ec='none', pad=0.5, alpha=0.8))
    c.set_yticks(yk)
    c.set_yticklabels(CFG)
    c.set_xlim(0, 1)
    c.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    c.set_xticklabels(['0', '25', '50', '75', '100'])
    c.set_xlabel(T('等流での抵抗の内訳 (%)', 'share of the resistance in uniform flow (%)'))
    c.legend(loc='lower center', bbox_to_anchor=(0.5, 1.0), ncol=2)
    c.set_title(T('(c) 構成(make_init.py の理論値)', '(c) Configurations (theory from make_init.py)'), pad=22)
    F.save(fig, 'setup.webp')


def result():
    fig, ax = F.figure(1, 3, width=11.0, height=4.0, gridspec_kw=dict(width_ratios=[1.35, 1.0, 1.0], wspace=0.34))
    j1, j2 = rows()
    i1, i2 = int(X1 / DX), int(X2 / DX)
    x = (np.arange(NX) + 0.5) * DX

    # (a) 縦断(行平均の水深 / h_u)
    a = ax[0]
    a.axvspan(X1, X2, color=F.WINDOW, lw=0, zorder=0)
    F.band(a, 1 - TOL_U, 1 + TOL_U, label=T('項目 4 の許容 ±0.5 %', 'item 4 tolerance ±0.5 %'))
    for k, cfg in enumerate(CFG):
        c = CONFIGS[cfg]
        h = load(cfg, 'H')
        a.plot(x, h[j1 - 1:j2].mean(axis=0) / uniform_depth(c), color=F.SERIES[k], lw=1.3, label=cfg)
    F.note(a, (X1 + X2) / 2, 1.032, T('計測区間', 'measurement'), ha='center', va='bottom')
    F.grid(a)
    a.set_xlim(0, NX * DX)
    a.set_ylim(0.7, 1.05)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('水深 / 理論の等流水深 h_u(行平均)', 'depth / theoretical uniform depth h_u (row mean)'))
    a.legend(loc='lower left')
    a.set_title(T('(a) 縦断(最後の出力)', '(a) Longitudinal profile (last output)'))

    # (b) 計測区間の行ごとの h/h_u・V/V_u
    b = ax[1]
    F.band(b, -TOL_U, TOL_U, label=T('許容 ±0.005', 'tolerance ±0.005'))
    for k, cfg in enumerate(CFG):
        c = CONFIGS[cfg]
        hu = uniform_depth(c)
        vu = c['q'] / (c['gv'] * hu)
        h = load(cfg, 'H')
        v = load(cfg, 'V')
        hr = np.array([h[j - 1][i1:i2].mean() for j in range(j1, j2 + 1)]) / hu - 1
        vr = np.array([v[j - 1][i1:i2].mean() for j in range(j1, j2 + 1)]) / vu - 1
        off = np.linspace(-0.09, 0.09, W)
        b.plot(k - 0.15 + off, hr, 'o', ms=4.5, color=F.SERIES[0], mec='white', mew=0.5,
               label=T('水深 h/h_u − 1', 'depth h/h_u − 1') if k == 0 else None)
        b.plot(k + 0.15 + off, vr, 's', ms=4.5, color=F.SERIES[1], mec='white', mew=0.5,
               label=T('流速 V/V_u − 1', 'velocity V/V_u − 1') if k == 0 else None)
    b.axhline(0, color=F.THEORY, lw=0.8)
    F.grid(b, 'y')
    b.set_xticks(range(len(CFG)))
    b.set_xticklabels(CFG)
    b.set_xlim(-0.6, len(CFG) - 0.4)
    b.set_ylim(-0.008, 0.008)
    b.set_ylabel(T('理論値からのずれ(4 行それぞれ)', 'deviation from theory (each of the 4 rows)'))
    b.legend(loc='upper left', fontsize=7.5)
    b.set_title(T('(b) 計測区間の行ごとの平均(項目 4)', '(b) Row means in the window (item 4)'))

    # (c) 等流水深の比較(計算・家屋なし・誤りの式の理論値)
    cax = ax[2]
    for k, cfg in enumerate(CFG):
        c = CONFIGS[cfg]
        hu = uniform_depth(c)
        h = load(cfg, 'H')
        hmean = h[j1 - 1:j2, i1:i2].mean() / hu
        hm = manning_depth(c['q']) / hu
        hx, hq, hn = (d / hu for d in wrong_depths(c))
        cax.plot([k - 0.36, k + 0.36], [hn + FRAC5 * (1.0 - hn)] * 2, color=F.TEXT2, lw=1.0, ls=(0, (3, 2)),
                 label=T('項目 5 の下限', 'item 5 lower limit') if k == 0 else None)
        cax.plot(k, hmean, 'o', ms=6, color=F.SERIES[0], mec='white', mew=0.6, ls='none',
                 label=T('計算(計測区間の平均)', 'computed (window mean)') if k == 0 else None)
        cax.plot(k - 0.24, hm, 'v', ms=6, color=F.SERIES[1], mec='white', mew=0.6, ls='none',
                 label=T('家屋なし(マニング)', 'no buildings (Manning)') if k == 0 else None)
        cax.plot(k + 0.12, hx, '^', ms=6, color=F.SERIES[2], mec='white', mew=0.6, ls='none',
                 label=T('抗力 × 水深の誤りの式', 'drag × depth (wrong)') if k == 0 else None)
        cax.plot(k - 0.12, hq, 'D', ms=5, color=F.SERIES[3], mec='white', mew=0.6, ls='none',
                 label=T('流量に gv を掛けない誤りの式', 'no gv in the edge flux (wrong)') if k == 0 else None)
        cax.plot(k + 0.24, hn, 'X', ms=6, color=F.SERIES[4], mec='white', mew=0.6, ls='none',
                 label=T('抗力なし(空隙率だけ)', 'no drag (void ratio only)') if k == 0 else None)
    F.band(cax, 1 - TOL_U, 1 + TOL_U)
    cax.set_yscale('log')
    cax.set_ylim(0.18, 30.0)
    cax.set_yticks([0.25, 0.5, 1, 2, 4, 8])
    cax.set_yticklabels(['0.25', '0.5', '1', '2', '4', '8'])
    cax.minorticks_off()
    F.grid(cax, 'y')
    cax.set_xticks(range(len(CFG)))
    cax.set_xticklabels(CFG)
    cax.set_xlim(-0.6, len(CFG) - 0.4)
    cax.set_ylabel(T('等流水深 / h_u', 'uniform depth / h_u'))
    cax.legend(loc='upper left', fontsize=7, ncol=1)
    cax.set_title(T('(c) 項目 4・5 が見分けるもの', '(c) What items 4 and 5 separate'))
    F.save(fig, 'result.webp')


def main():
    setup()
    result()


if __name__ == '__main__':
    main()
