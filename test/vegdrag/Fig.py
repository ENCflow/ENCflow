#!/usr/bin/env python3
"""test/vegdrag の図: 樹木・樹林の抵抗(植生の抗力)の検定。

  python3 Fig.py        → figs/setup.svg(配置)・figs/result.svg(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数と理論値(make_init.py)から描く。図 (e) の摩擦勾配の曲線は make_init.py の式で解いた理論値で、
樹冠を幹の 10 倍にした曲線は計算していない(層の構成を、等流の水深が 1 つになる値に選んだ理由を示す)。
結果図は ./Run.sh の結果(result_<構成> の最後の出力。等流は H0003・V0003、樹林帯は H0002)を読み、検定
(Check_vegdrag.py)と同じ区間・同じ理論値で正規化する。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import (NX, NY, DX, S, N, G, W, X1, X2, OUT_U, OUT_B, CONFIGS, BELTS, BELT_X, BELT_CDA, Q_B, WB, LB,  # noqa: E402
                       S_B, XD, XU, rows, belt_grid, uniform_depth, nodrag_depth, veg_coef, gvf_profile, normal_depth_b)

CFG = list(CONFIGS)          # emergent, layers, baptist, s1, porous, house
TOL_U = 0.005                # Check_vegdrag.py の項目 4 の許容
TOL_B = 0.02                 # Check_vegdrag.py の項目 9・10 の許容
DENSE = [(0.05, 1.0), (0.5, 3.0)]   # 図 (e) の比較: 樹冠を幹の 10 倍にした層(計算していない)
Q_DENSE = 1.5                       # その単位幅流量 (m²/s)。等流の水深が 3 つある


def load(cfg, name, k):
    return np.loadtxt(os.path.join(HERE, 'result_%s' % cfg, '%s%04d.txt' % (name, k)))


def friction_slope(layers, q, h):
    """単位幅流量 q の等流の摩擦勾配 S_f = n² V²/h^{4/3} + R(h) V²/g(V = q/h。空隙率なし)。"""
    v = q / h
    return N * N * v * v / h ** (4.0 / 3.0) + veg_coef(layers, h, N, 1) * v * v / G


def roots(layers, q, hs):
    """S_f(h) = S の根(曲線の符号の変わる点を線形に補間)。"""
    f = np.array([friction_slope(layers, q, h) for h in hs]) - S
    out = []
    for k in range(len(hs) - 1):
        if f[k] == 0.0 or f[k] * f[k + 1] < 0.0:
            out.append(hs[k] - f[k] * (hs[k + 1] - hs[k]) / (f[k + 1] - f[k]))
    return out


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.25], width_ratios=[1.0, 1.0, 1.05], hspace=0.55, wspace=0.42)
    a = fig.add_subplot(gs[0, :2])
    b = fig.add_subplot(gs[0, 2])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])
    e = fig.add_subplot(gs[1, 2])
    j1, j2 = rows()
    L = NX * DX

    # (a) 等流の水路の平面(y は 4 倍に引き伸ばす)
    ys = 4.0
    y0, y1 = (NY - j2) * DX * ys, (NY - j1 + 1) * DX * ys
    F.rect(a, 0, 0, L, NY * DX * ys, F.HIGH)
    F.rect(a, 0, y0, L, y1 - y0, F.WATER)
    F.rect(a, X1, y0, X2 - X1, y1 - y0, F.WINDOW, alpha=0.9, zorder=2)
    for x in np.arange(15.0, L, 30.0):
        for frac in (0.25, 0.5, 0.75):
            xs = x + (15.0 if frac == 0.5 else 0.0)
            if xs < L - 8:
                a.plot([xs], [y0 + frac * (y1 - y0)], marker='o', ms=2.6, color=F.SERIES[5], mec='none', zorder=3)
    F.label(a, (X1 + X2) / 2, y1 + 18, T('計測区間 x = 300〜900 m', 'measurement x = 300–900 m'), ha='center', va='bottom')
    for xx in (X1, X2):
        a.plot([xx, xx], [y0, y1 + 16], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    F.arrow(a, (-150, (y0 + y1) / 2), (-5, (y0 + y1) / 2), color=F.FLOW)
    F.label(a, -160, y1 + 6, T('区間流入\nQ = q·W·Δx', 'inflow\nQ = q·W·Δx'), ha='left', va='bottom')
    F.arrow(a, (L + 5, (y0 + y1) / 2), (L + 150, (y0 + y1) / 2), color=F.FLOW)
    F.label(a, L + 160, y1 + 6, T('自由流出', 'free\noutflow'), ha='right', va='bottom')
    F.label(a, 1150, y0 - 16, T('幅 W = %d セル(%g m)の水路の全体に植生(緑の点。模式)' % (W, W * DX),
                                'vegetation over the whole channel, W = %d cells (%g m) wide (green dots; schematic)' % (W, W * DX)),
            ha='center', va='top')
    a.set_xlim(-170, L + 170)
    a.set_ylim(-10, NY * DX * ys + 10)
    a.set_yticks([])
    a.spines['left'].set_visible(False)
    a.set_xlabel(T('x (m) ― 勾配 S = %g、Δx = %g m、n = %g' % (S, DX, N), 'x (m) ― slope S = %g, Δx = %g m, n = %g' % (S, DX, N)))
    a.set_title(T('(a) 等流の 6 構成の水路(縦は 4 倍)', '(a) Channel of the 6 uniform-flow configurations (vertical ×4)'))

    # (b) 樹林帯の水路の縦断(理論の 1 次元の解)
    xs = list(np.arange(XU, XD, 10.0) + 5.0)
    hd = normal_depth_b(0.0)
    prof = gvf_profile(hd, XD - 5.0, xs)
    zb = S_B * (LB - np.array(xs))
    b.fill_between(xs, zb - 0.6, zb, color=F.GROUND, lw=0)
    b.plot(xs, zb, color=F.GROUND_LINE, lw=0.9)
    b.fill_between(xs, zb, zb + np.array(prof), color=F.WATER, lw=0)
    b.plot(xs, zb + np.array(prof), color=F.WATER_LINE, lw=1.2)
    b.axvspan(BELT_X[0], BELT_X[1], color=F.SERIES[5], alpha=0.18, lw=0)
    F.label(b, sum(BELT_X) / 2, zb.max() + 1.2,
            T('樹林帯\nC_D a = %g /m' % BELT_CDA, 'forest belt\nC_D a = %g /m' % BELT_CDA), ha='center', va='bottom')
    b.set_xlim(XU - 50, XD + 50)
    b.set_ylim(zb.min() - 0.6, zb.max() + 3.0)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m。下流端からの高さ)', 'elevation (m, above the outlet)'))
    b.set_title(T('(b) 樹林帯の水路(幅 %g m、S = %g)' % (WB, S_B), '(b) Forest-belt channel (%g m wide, S = %g)' % (WB, S_B)))
    F.note(b, XU - 30, zb.max() + 2.9, T('水面は 1 次元の漸変流の理論解(q = %g m²/s)' % Q_B,
                                         'water surface: 1D gradually varied flow (q = %g m²/s)' % Q_B), ha='left', va='top')

    # (c) 層の構造と理論の等流水深
    names = [k for k in CFG if k != 'house']
    for k, cfg in enumerate(names):
        cc = CONFIGS[cfg]
        zb0 = 0.0
        cmax = 0.25
        for cda, top in cc['layers']:
            zt = 4.0 if top is None else top
            if top is None:
                F.note(c, k, 4.05, T('上端なし', 'no top'), ha='center', va='bottom', fontsize=6.5)
            F.rect(c, k - 0.32, zb0, 0.64 * cda / cmax, zt - zb0, F.SERIES[5], alpha=0.25 + 0.6 * cda / cmax, zorder=2)
            F.note(c, k - 0.30, zb0 + 0.08, '%g' % cda, ha='left', va='bottom', fontsize=7, color=F.TEXT)
            zb0 = zt
        hu = uniform_depth(cc)
        c.plot([k - 0.4, k + 0.4], [hu, hu], color=F.WATER_LINE, lw=1.6, zorder=4)
    c.plot([], [], color=F.WATER_LINE, lw=1.6, label=T('理論の等流水深 h_u', 'theoretical uniform depth h_u'))
    c.set_xticks(range(len(names)))
    c.set_xticklabels(names, rotation=30, fontsize=8)
    c.set_xlim(-0.6, len(names) - 0.4)
    c.set_ylim(0, 4.9)
    c.set_ylabel(T('地面からの高さ (m)', 'height above the ground (m)'))
    c.legend(loc='upper center', fontsize=7.5, bbox_to_anchor=(0.5, 1.0))
    c.set_title(T('(c) 層(数字は C_D a。1/m)と上端', '(c) Layers (numbers: C_D a, 1/m) and tops'))

    # (d) 等流の水深の理論値(抵抗なし h_0 と抵抗あり h_u)
    for k, cfg in enumerate(CFG):
        cc = CONFIGS[cfg]
        hu, h0 = uniform_depth(cc), nodrag_depth(cc)
        d.plot([k, k], [h0, hu], color=F.TEXT2, lw=0.8)
        d.plot(k, h0, 'v', ms=6, color=F.SERIES[1], mec='white', mew=0.6, ls='none',
               label=T('抵抗なし h_0', 'without drag h_0') if k == 0 else None)
        d.plot(k, hu, 'o', ms=6, color=F.SERIES[0], mec='white', mew=0.6, ls='none',
               label=T('抵抗あり h_u', 'with drag h_u') if k == 0 else None)
        F.note(d, k + 0.12, hu, 'q = %g' % cc['q'], ha='left', va='center', fontsize=7)
    F.grid(d, 'y')
    d.set_xticks(range(len(CFG)))
    d.set_xticklabels(CFG, rotation=30, fontsize=8)
    d.set_xlim(-0.5, len(CFG) - 0.1)
    d.set_ylim(0, 3.0)
    d.set_ylabel(T('等流水深 (m)', 'uniform depth (m)'))
    d.legend(loc='upper left', fontsize=7.5)
    d.set_title(T('(d) 理論の等流水深(q: m²/s)', '(d) Theoretical uniform depths (q: m²/s)'))

    # (e) 樹冠が密なときの摩擦勾配(層の構成を選んだ理由)
    hs = np.linspace(0.4, 4.0, 1441)
    lay = CONFIGS['layers']
    for layers, q, col, lab, up in ((lay['layers'], lay['q'], F.SERIES[0],
                                 T('layers(幹 0.1・樹冠 0.2、q = 2)', 'layers (trunk 0.1, crown 0.2, q = 2)'), True),
                                (DENSE, Q_DENSE, F.SERIES[3],
                                 T('樹冠を幹の 10 倍(0.05・0.5、q = %g)' % Q_DENSE,
                                   'crown 10× trunk (0.05, 0.5, q = %g)' % Q_DENSE), False)):
        sf = [friction_slope(layers, q, h) for h in hs]
        e.plot(hs, sf, color=col, lw=1.4, label=lab)
        rs = roots(layers, q, hs)
        for m, r in enumerate(rs):
            e.plot(r, S, 'o', ms=5, color=col, mec='white', mew=0.6, zorder=5)
            ha = 'center' if len(rs) == 1 else ('right', 'left', 'center')[min(m, 2)]
            F.note(e, r, S * (1.4 if up else 0.72), '%.2f' % r, ha=ha, va='bottom' if up else 'top', fontsize=7, color=col)
    e.axhline(S, color=F.THEORY, lw=0.8)
    F.note(e, hs[-1] - 0.05, S * 1.15, T('河床勾配 S', 'bed slope S'), ha='right', va='bottom')
    for z in (1.0, 3.0):
        e.axvline(z, color=F.TEXT2, lw=0.7, ls=(0, (3, 2)))
    F.note(e, 1.03, 5.6e-4, T('幹の上端', 'trunk top'), ha='left', va='bottom', rotation=90)
    F.note(e, 3.03, 5.6e-4, T('樹冠の上端', 'crown top'), ha='left', va='bottom', rotation=90)
    e.set_yscale('log')
    e.set_ylim(5e-4, 0.5)
    e.set_xlim(hs[0], hs[-1])
    F.grid(e)
    e.set_xlabel(T('水深 h (m)', 'depth h (m)'))
    e.set_ylabel(T('摩擦勾配 S_f', 'friction slope S_f'))
    e.legend(loc='upper right', fontsize=7)
    e.set_title(T('(e) 同じ流量の摩擦勾配と等流の水深', '(e) Friction slope at a fixed discharge'))
    F.save(fig, 'setup.svg')


def result():
    fig, ax = F.figure(1, 3, width=11.0, height=4.0, gridspec_kw=dict(width_ratios=[1.15, 1.25, 1.0], wspace=0.36))
    j1, j2 = rows()
    i1, i2 = int(X1 / DX), int(X2 / DX)

    # (a) 等流の 6 構成: 計測区間の行ごとの h/h_u・V/V_u
    a = ax[0]
    F.band(a, -TOL_U, TOL_U, label=T('項目 4 の許容 ±0.005', 'item 4 tolerance ±0.005'))
    for k, cfg in enumerate(CFG):
        c = CONFIGS[cfg]
        hu = uniform_depth(c)
        vu = c['q'] / (c['gv'] * hu)
        h, v = load(cfg, 'H', OUT_U[1]), load(cfg, 'V', OUT_U[1])
        hr = h[j1 - 1:j2, i1:i2].mean(axis=1) / hu - 1
        vr = v[j1 - 1:j2, i1:i2].mean(axis=1) / vu - 1
        off = np.linspace(-0.09, 0.09, W)
        a.plot(k - 0.15 + off, hr, 'o', ms=4.2, color=F.SERIES[0], mec='white', mew=0.5,
               label=T('水深 h/h_u − 1', 'depth h/h_u − 1') if k == 0 else None)
        a.plot(k + 0.15 + off, vr, 's', ms=4.2, color=F.SERIES[1], mec='white', mew=0.5,
               label=T('流速 V/V_u − 1', 'velocity V/V_u − 1') if k == 0 else None)
    a.axhline(0, color=F.THEORY, lw=0.8)
    F.grid(a, 'y')
    a.set_xticks(range(len(CFG)))
    a.set_xticklabels(CFG, rotation=30, fontsize=8)
    a.set_xlim(-0.6, len(CFG) - 0.4)
    a.set_ylim(-0.008, 0.008)
    a.set_ylabel(T('理論値からのずれ(4 行それぞれ)', 'deviation from theory (each of the 4 rows)'))
    a.legend(loc='upper left', fontsize=7.5)
    a.set_title(T('(a) 等流(計測区間の行ごとの平均)', '(a) Uniform flow (row means in the window)'))

    # (b) 樹林帯: 水深の縦断と 1 次元の解
    b = ax[1]
    b.axvspan(BELT_X[0], BELT_X[1], color=F.SERIES[5], alpha=0.15, lw=0)
    errs = {}
    for k, (cfg, dx) in enumerate(BELTS.items()):
        nx, ny, b1, b2 = belt_grid(dx)
        h = load(cfg, 'H', OUT_B[1])[b1 - 1:b2].mean(axis=0)
        xc = (np.arange(nx) + 0.5) * dx
        iu, idn = int(XU / dx), int(XD / dx) - 1
        xs = [float(x) for x in xc[iu:idn + 1]]
        h1d = np.array(gvf_profile(float(h[idn]), float(xc[idn]), xs))
        ia = int(BELT_X[0] / dx) - 1
        errs[cfg] = (np.array(xs), (h[iu:idn + 1] - h1d) / (h1d[ia - iu] - h[idn]))
        b.plot(*F.steps(xc, h), color=F.SERIES[k], lw=1.1, label=T('計算 Δx = %g m' % dx, 'computed Δx = %g m' % dx))
        if k == 0:
            b.plot(xs, h1d, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('1 次元の漸変流の解', '1D gradually varied flow'))
    F.label(b, sum(BELT_X) / 2, 1.43, T('樹林帯', 'forest belt'), ha='center', va='bottom')
    F.grid(b)
    b.set_xlim(XU, XD + 100)
    b.set_ylim(0.9, 1.5)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('水深 (m。水路の行の平均)', 'depth (m, mean of the channel rows)'))
    b.legend(loc='lower left', fontsize=7.5)
    b.set_title(T('(b) 樹林帯のせき上げ(最後の出力)', '(b) Backwater of the forest belt (last output)'))

    # (c) 樹林帯: 1 次元の解との差(せき上げ Δh_1D に対する割合)
    cax = ax[2]
    cax.axvspan(BELT_X[0], BELT_X[1], color=F.SERIES[5], alpha=0.15, lw=0)
    F.band(cax, -TOL_B, TOL_B, label=T('項目 9 の許容 ±0.02', 'item 9 tolerance ±0.02'))
    for k, cfg in enumerate(BELTS):
        x, e = errs[cfg]
        cax.plot(x, e, color=F.SERIES[k], lw=1.1, label='%s (Δx = %g m)' % (cfg, BELTS[cfg]))
    cax.axhline(0, color=F.THEORY, lw=0.8)
    F.grid(cax)
    cax.set_xlim(XU, XD)
    cax.set_ylim(-0.03, 0.03)
    cax.set_xlabel('x (m)')
    cax.set_ylabel(T('(h − h_1D) / Δh_1D', '(h − h_1D) / Δh_1D'))
    cax.legend(loc='lower left', fontsize=7.5)
    cax.set_title(T('(c) 1 次元の解との差', '(c) Difference from the 1D solution'))
    F.save(fig, 'result.svg')


def main():
    setup()
    result()


if __name__ == '__main__':
    main()
