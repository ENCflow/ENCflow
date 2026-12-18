#!/usr/bin/env python3
"""test/taupart の図: 急勾配礫床の抵抗分割(f_taupart)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)と param*.txt の値から描く。結果図は ./Run.sh の結果
(result*/ の H・V・Z と、画面出力 Screen_<構成>[_t2].log の開境界の台帳)を読み、検定
(Check_taupart.py)の関数で、定常の流砂量と流砂量式の容量の比、係数の曲線、河床の変化を描く。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
os.chdir(HERE)                                   # Check_taupart の関数は相対パスで読む
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_taupart as C  # noqa: E402
from make_init import NX, NY, DX, S, N, Z0, BANK, Q_UNIT, H0, X1, X2, JC  # noqa: E402

SD0 = 2.0                                        # param.txt の sd0(可動層の厚さ。全域)
CFG = {c[0]: c[1:] for c in C.CFG}               # 名前 → (D84, e, 式, f_taupart, d50)
ORDER = [c[0] for c in C.CFG]
COL = {name: F.SERIES[k] for k, name in enumerate(ORDER)}
LABEL = {'off': T('off(分割なし)', 'off (no partition)'), 'd044': 'd044', 'd19': 'd19', 'd76': 'd76',
         'd0': T('d0(D84 = 2.2 d50)', 'd0 (D84 = 2.2 d50)'), 'd19_mpm': T('d19_mpm(MPM 式)', 'd19_mpm (MPM)'),
         'te': T('te(有効掃流力)', 'te (effective shear)'), 'te_cap': T('te_cap(頭打ち)', 'te_cap (capped)')}


def rdir(name, t2=False):
    r = 'result' if name == 'off' else 'result_' + name
    return r + ('_t2' if t2 else '')


def outlet(name):
    """3000 s の出口セルの h・V と、全 τ*(斜面の倍率を含む)。"""
    d50 = CFG[name][4]
    ho = np.loadtxt(C.last_file(rdir(name, True), 'H'))[JC - 1, NX - 1]
    vo = np.loadtxt(C.last_file(rdir(name, True), 'V'))[JC - 1, NX - 1]
    ts = N ** 2 * vo ** 2 / (C.SG * d50 * ho ** (1.0 / 3.0)) * C.FAC_G2
    return ho, vo, ts


def rates(name):
    """定常の流砂量(台帳の差 / 1500 s)、係数を通した式の容量、係数なしの容量 (m3/s。幅 1 m)。"""
    d84, e, form, mode, d50 = CFG[name]
    ho, vo, ts = outlet(name)
    rate = (C.ledger('Screen_%s_t2.log' % name) - C.ledger('Screen_%s.log' % name)) / (C.T2 - C.T1)
    f = C.phi(ho / (d84 if d84 else 2.2 * d50), e) if mode == 1 else 1.0
    fe = C.te_factor(ho, ts, d50) if mode == 2 else 1.0
    unit = math.sqrt(C.SG * C.G * d50 ** 3)
    return rate, C.qbs(form, f * ts) * unit * fe, C.qbs(form, ts) * unit


def setup():
    fig = F.plt.figure(figsize=(11.0, 6.9))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.8, 1.25], width_ratios=[0.9, 1.35], hspace=0.5, wspace=0.2)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])

    # (a) 平面(北が上。行 j は北から数える。縦は引き伸ばす)
    ys = 6.0
    L = NX * DX
    yc0 = (NY - JC) * DX * ys                     # 水路の行の南の縁
    F.rect(a, 0, 0, L, NY * DX * ys, F.HIGH)
    F.rect(a, 0, yc0, L, DX * ys, F.WATER)
    F.rect(a, X1, yc0, X2 - X1, DX * ys, F.WINDOW, zorder=2)
    for xx in (X1, X2):
        a.plot([xx, xx], [-3, NY * DX * ys + 3], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    F.label(a, (X1 + X2) / 2, NY * DX * ys - 9, T('計測区間 x = 250〜400 m(1500 s の等流と河床の不変)',
                                                  'window x = 250–400 m (uniform flow and unmoved bed at 1500 s)'),
            ha='center', va='center')
    F.rect(a, L - DX * 6, yc0, DX * 6, DX * ys, F.SERIES[1], zorder=3)
    F.label(a, L - 12, yc0 - 6, T('出口セル (500, 4): 3000 s の h・V で容量を評価',
                                  'outlet cell (500, 4): capacity from h, V at 3000 s'), ha='right', va='top')
    F.arrow(a, (-60, yc0 + DX * ys / 2), (-3, yc0 + DX * ys / 2))
    F.label(a, -78, yc0 + DX * ys + 4, T('区間流入 (1, 4)\nQ = 0.4695 m³/s', 'inflow (1, 4)\nQ = 0.4695 m³/s'),
            ha='left', va='bottom')
    F.arrow(a, (L + 3, yc0 + DX * ys / 2), (L + 60, yc0 + DX * ys / 2))
    F.label(a, L + 62, yc0 + DX * ys + 4, T('自由流出\n(台帳に記録)', 'free outflow\n(ledger)'), ha='right', va='bottom')
    F.label(a, 20, NY * DX * ys - 9, T('乾いた地盤(河床 + 2 m)', 'dry ground (bed + 2 m)'), ha='left', va='center')
    F.label(a, 20, 9, T('乾いた地盤(河床 + 2 m)', 'dry ground (bed + 2 m)'), ha='left', va='center')
    F.label(a, 130, yc0 + DX * ys / 2, T('水路(行 4、幅 1 セル)', 'channel (row 4, 1 cell wide)'), ha='center', va='center')
    a.set_xlim(-80, L + 70)
    a.set_ylim(-4, NY * DX * ys + 4)
    a.set_yticks([])
    a.spines['left'].set_visible(False)
    a.set_xlabel(T('x (m)  ― 500 × 8 セル、Δx = Δy = 1 m。勾配 S = 0.05 で西(左)が高い、n = 0.03',
                   'x (m)  ― 500 × 8 cells, Δx = Δy = 1 m. Slope S = 0.05, higher in the west (left), n = 0.03'))
    a.set_title(T('(a) 平面(北が上。縦は引き伸ばしてある)', '(a) Plan (north up; vertical scale stretched)'))

    # (b) 横断(北が左。セルごとに平ら。可動層 2 m の下は動かない地盤)
    js = np.arange(1, NY + 1)
    y = (js - 0.5) * DX
    zb = np.where(js == JC, 0.0, BANK)
    eta = np.where(js == JC, H0, BANK)
    xs, zs = F.steps(y, zb)
    zmin = -SD0 - 0.6
    b.fill_between(xs, zmin, zs - SD0, color=F.HIGH, lw=0, zorder=1)
    b.fill_between(xs, zs - SD0, zs, facecolor=F.GROUND, edgecolor=F.GROUND_LINE, lw=0, zorder=1, hatch='///')
    b.plot(xs, zs, color=F.GROUND_LINE, lw=0.9, zorder=3)
    b.plot(xs, zs - SD0, color=F.GROUND_LINE, lw=0.6, ls=(0, (3, 2)), zorder=3)
    b.fill_between([JC - 1, JC], [0, 0], [H0, H0], color=F.WATER, lw=0, zorder=2)
    b.plot([JC - 1, JC], [H0, H0], color=F.WATER_LINE, lw=1.2, zorder=4)
    F.dim(b, (JC + 0.25, 0.0), (JC + 0.25, BANK), '+2 m', offset=(0.45, 0.0), ha='left')
    F.dim(b, (JC - 0.5, -SD0), (JC - 0.5, 0.0), T('可動層 2 m', 'mobile layer 2 m'), offset=(-1.2, -0.35), ha='right')
    F.label(b, JC - 0.5, H0 + 0.12, T('h_n = 0.190 m', 'h_n = 0.190 m'), ha='center', va='bottom')
    F.note(b, 7.9, -SD0 - 0.35, T('動かない地盤', 'fixed ground'), ha='right', va='center', color=F.TEXT)
    b.set_xlim(0, NY * DX)
    b.set_ylim(zmin, 2.8)
    b.set_xticks([0, 2, 4, 6, 8])
    b.set_xticklabels([T('北 0', 'N 0'), '2', '4', '6', T('8 南', '8 S')])
    b.set_xlabel(T('北端からの距離 (m)', 'distance from the north edge (m)'))
    b.set_ylabel(T('水路の河床からの高さ (m)', 'height above the channel bed (m)'))
    b.set_title(T('(b) 横断(水深 0.190 m、Fr 1.8 の射流)', '(b) Cross-section (depth 0.190 m, Fr 1.8)'))

    # (c) 縦断と、定常の流砂量の求め方
    x = (np.arange(NX) + 0.5) * DX
    zc = Z0 - S * x
    c.fill_between(x, zc - SD0 - 3.0, zc - SD0, color=F.HIGH, lw=0)
    c.fill_between(x, zc - SD0, zc, facecolor=F.GROUND, edgecolor=F.GROUND_LINE, lw=0, hatch='///')
    c.plot(x, zc, color=F.GROUND_LINE, lw=0.9)
    c.axvspan(X1, X2, color=F.WINDOW, lw=0, zorder=0.5)
    F.note(c, (X1 + X2) / 2, 11.0, T('計測区間', 'window'), ha='center', va='bottom')
    c.plot([L - 0.5], [zc[-1]], marker='o', ms=6, color=F.SERIES[1], mec='white', zorder=5)
    F.label(c, L - 8, zc[-1] + 2.2, T('出口セル', 'outlet cell'), ha='right', va='bottom')
    F.label(c, 8, 11.0, T('無給砂: 上流端から河床が下がる\n(off の 1500 s で x ≈ 160 m まで。図 2 (d))',
                          'no feed: the bed lowers from the upstream end\n(to x ≈ 160 m at 1500 s in off; Fig. 2 (d))'),
            ha='left', va='bottom')
    F.label(c, 492, 42.0, T('同じ構成を 1500 s と 3000 s で回し、\n東辺の台帳 L(t) の差から定常の流砂量\n'
                            'q_b = (L(3000) − L(1500)) / 1500 s\nを出口セルの h・V からの式と比べる',
                            'each configuration runs to 1500 s and to 3000 s;\nthe steady rate from the ledger L(t)\n'
                            'q_b = (L(3000) − L(1500)) / 1500 s\nis compared with the formula at the outlet'),
            ha='right', va='top')
    c.set_xlim(0, L)
    c.set_ylim(10, 43)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    c.set_title(T('(c) 縦断(斜線は可動層 2 m)と計測の手順', '(c) Long profile (hatched: 2 m mobile layer) and procedure'))
    F.grid(c)
    F.save(fig, 'setup.webp')


def result():
    fig, axs = F.figure(2, 2, width=11.6, height=7.8, gridspec_kw=dict(wspace=0.32, hspace=0.42))
    (a, b), (c, d) = axs

    # (a) 判定の値: 定常の流砂量 / 係数を通した式の容量
    names = [n for n in ORDER]
    yy = np.arange(len(names))[::-1].astype(float)
    F.band(a, 0.995, 1.005, axis='x')
    F.note(a, 1.0, len(ORDER) - 0.45, T('許容 ±0.5 %(灰色)', 'tolerance ±0.5 % (grey)'), ha='center', va='bottom')
    a.axvline(1.0, color=F.THEORY, lw=0.9)
    for y0, name in zip(yy, names):
        rate, qb, _ = rates(name)
        if qb > 0:
            r = rate / qb
            a.plot([r], [y0], marker='o', ms=7, color=COL[name], mec='white', mew=0.8, zorder=4, ls='none')
            F.note(a, 1.0062, y0, '%.4f' % r, va='center', color=F.TEXT)
        else:
            F.note(a, 1.0, y0, T('φτ* < τ*c: 式も台帳の差も 0', 'φτ* < τ*c: formula and ledger rate both 0'),
                   ha='center', va='center', color=F.TEXT, fontsize=7.5)
    a.set_yticks(yy)
    a.set_yticklabels([LABEL[n] for n in names])
    a.set_xlim(0.990, 1.010)
    a.set_ylim(-0.7, len(names) - 0.05)
    a.set_xlabel(T('定常の流砂量 / 出口セルの h・V からの式の容量', 'steady rate / capacity from the outlet h, V'))
    a.set_title(T('(a) 判定 2 の値', '(a) Value judged by item 2'))
    F.grid(a, axis='x')

    # (b) 抵抗分割: 係数 φ(h/D84) と、それで流砂量が何倍になるか(τ* = off の出口の値)
    xr = np.logspace(np.log10(0.1), np.log10(30.0), 300)
    _, _, ts_off = outlet('off')
    b.plot(xr, C.phi(xr, 1.5), color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('τ* に掛ける係数 φ', 'factor φ on τ*'))
    for form, lab in ((1, T('流砂量の比(芦田・道上)', 'transport ratio (A–M)')),
                      (2, T('流砂量の比(MPM)', 'transport ratio (MPM)'))):
        rr = np.array([C.qbs(form, C.phi(v, 1.5) * ts_off) / C.qbs(form, ts_off) for v in xr])
        b.plot(xr, np.where(rr > 0, rr, np.nan), color=F.THEORY, lw=1.6 if form == 1 else 0.9,
               ls='-' if form == 1 else (0, (1, 1.5)), label=lab)
    # 計算の点は構成名を点の脇に書く(凡例は曲線と d76 だけ。色は (a) と同じ)
    where = {'d044': (1.13, 0.80, 'left', 'top'), 'd19': (1.12, 0.92, 'left', 'center'),
             'd0': (1.10, 0.80, 'left', 'top'), 'd19_mpm': (0.90, 1.0, 'right', 'center')}
    for name in ('d044', 'd19', 'd0', 'd19_mpm'):
        d84, e, form, mode, d50 = CFG[name]
        ho, _, _ = outlet(name)
        rate, _, q0 = rates(name)
        xr0, yr0 = ho / (d84 if d84 else 2.2 * d50), rate / q0
        b.plot([xr0], [yr0], marker='o' if form == 1 else 'D', ms=7,
               color=COL[name], mec='white', mew=0.8, ls='none', zorder=5)
        fx, fy, ha, va = where[name]
        F.note(b, xr0 * fx, yr0 * fy, name, ha=ha, va=va, color=F.TEXT)
    ho76 = outlet('d76')[0]
    b.annotate('', xy=(ho76 / 0.76, 0.012), xytext=(ho76 / 0.76, 0.035),
               arrowprops=dict(arrowstyle='-|>', color=COL['d76'], lw=1.4, mutation_scale=10))
    F.note(b, ho76 / 0.76 * 1.08, 0.03, 'd76', ha='left', va='center', color=F.TEXT)
    b.plot([], [], marker='v', ms=7, color=COL['d76'], ls='none',
           label=T('d76: 流砂 0\n(φτ* = 0.024 < τ*c)', 'd76: 0 (φτ* = 0.024 < τ*c)'))
    b.set_xscale('log')
    b.set_yscale('log')
    b.set_xlim(0.1, 30)
    b.set_ylim(0.01, 1.5)
    b.set_xlabel(T('相対水深 h/D84', 'relative depth h/D84'))
    b.set_ylabel(T('比(分割あり / なし)', 'ratio (with / without partition)'))
    b.set_title(T('(b) f_taupart = 1: 係数と流砂量(点は計算の台帳)', '(b) f_taupart = 1: factor and transport (dots: run ledger)'))
    b.legend(loc='lower right', fontsize=7.5)
    F.grid(b)

    # (c) 有効掃流力: (u*e/u*)^3 を d50 の関数で(水深と流速は te の出口の値)
    ho, vo, _ = outlet('te')
    dd = np.logspace(-3, np.log10(0.3), 300)
    fe = []
    for d50 in dd:
        ts = N ** 2 * vo ** 2 / (C.SG * d50 * ho ** (1.0 / 3.0)) * C.FAC_G2
        fe.append(C.te_factor(ho, ts, d50))
    c.plot(dd * 1000, fe, color=F.THEORY, lw=1.6, label=T('式 (11) の係数(1 で頭打ち)', 'eq. (11) factor (capped at 1)'))
    c.fill_between([7, 14], 0.2, 0.6, color=F.BAND, lw=0, zorder=0, label=T('te の判定 0.2〜0.6', 'te check 0.2–0.6'))
    for name in ('te', 'te_cap'):
        d50 = CFG[name][4]
        rate, _, q0 = rates(name)
        c.plot([d50 * 1000], [rate / q0], marker='o', ms=7, color=COL[name], mec='white', mew=0.8, ls='none',
               zorder=5, label=LABEL[name])
    F.note(c, 1.1, 1.08, T('点は 台帳の流砂量 / 係数なしの式', 'dots: ledger rate / formula without the factor'),
           ha='left', va='top')
    c.set_xscale('log')
    c.set_xlim(1, 300)
    c.set_ylim(0, 1.12)
    c.set_xlabel(T('粒径 d50 (mm)  ― h = 0.191 m、V = 2.46 m/s、n = 0.03', 'grain size d50 (mm)  ― h = 0.191 m, V = 2.46 m/s, n = 0.03'))
    c.set_ylabel(T('流砂量に掛ける係数 (u*e/u*)³', 'factor on the transport (u*e/u*)³'))
    c.set_title(T('(c) f_taupart = 2: 有効掃流力の係数', '(c) f_taupart = 2: effective-shear factor'))
    c.legend(loc='lower right', fontsize=7.5)
    F.grid(c)

    # (d) 河床の変化の縦断(上流端の低下と出口の低下が計測区間へ近づく)
    x = (np.arange(NX) + 0.5) * DX
    i1, i2 = int(X1 / DX), int(X2 / DX)
    d.axvspan(X1, X2, color=F.WINDOW, lw=0, zorder=0)
    d.fill_between([X1, X2], -0.005, 0.005, color=F.BAND, lw=0, zorder=0.5,
                   label=T('判定 1 の |Δz| < 5 mm(1500 s)', 'item 1: |Δz| < 5 mm (1500 s)'))
    for name, t2, ls in (('off', False, (0, (4, 2))), ('off', True, '-'), ('d0', True, '-'),
                         ('te', True, '-'), ('d19', True, '-')):
        r = rdir(name, t2)
        dz = np.loadtxt(C.last_file(r, 'Z'))[JC - 1] - np.loadtxt(os.path.join(r, 'Z0000.txt'))[JC - 1]
        d.plot(x, dz, color=COL[name], lw=1.3, ls=ls,
               label='%s, %s s' % (LABEL[name], '3000' if t2 else '1500'))
    F.note(d, 4, 0.0076, T('上流端は軸の外まで下がる(3000 s の off・d0 は\n−2.0 m で可動層を削りきる)',
                           'upstream end drops off the axis\n(off, d0: −2.0 m at 3000 s, layer used up)'),
           ha='left', va='top')
    F.note(d, 496, 0.0076, T('出口セルへ下がる\n(自由流出の境界)', 'drop toward\nthe outlet edge'),
           ha='right', va='top')
    d.set_xlim(0, NX * DX)
    d.set_ylim(-0.05, 0.008)
    d.set_xlabel('x (m)')
    d.set_ylabel(T('河床の変化 Δz (m)', 'bed change Δz (m)'))
    d.set_title(T('(d) 河床の変化の縦断(計測区間は黄色)', '(d) Bed change along the channel (window in yellow)'))
    d.legend(loc='lower left', bbox_to_anchor=(0.34, 0.01), fontsize=7.2)
    F.grid(d)
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    if os.path.exists(os.path.join(HERE, 'Screen_te_cap_t2.log')):
        result()
    else:
        print('Screen_te_cap_t2.log is missing; run ./Run.sh first (only the setup figure was drawn)')
