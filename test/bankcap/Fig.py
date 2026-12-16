#!/usr/bin/env python3
"""test/bankcap の図: 薄く濡れた河岸と、水位の低い掘込河道。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result_bank.webp・figs/result_cross.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_bankcap.py)から描く。結果図は ./Run.sh の結果(result_*)を読み、
検定(Check_bankcap.py)と同じ量(河岸の列の水深、氾濫原の水量、河道の水深、毎ステップの記録)を描く。
測線の流量の符号は、計測の章の規約どおり「始点から終点へ向かって右側が正」で、この測線
(西から東へ)では南向き、つまり氾濫原から河道へが正。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_bankcap import (NX, NY, DX, S, G, D_BANK, D_TER, J_FP2, J_CH1, J_CH2, W,  # noqa: E402
                          N_CH, N_FP, Q, H0, U0, FILM)

CAPS = (1, 2, 3, 4)
COL = {1: F.SERIES[1], 2: F.SERIES[0], 3: F.SERIES[2], 4: F.SERIES[3]}
NAME = {1: T('1(登る対照)', '1 (climbing control)'), 2: '2', 3: '3', 4: T('4(既定)', '4 (default)')}
CROSS = {2: 'cross', 3: 'cross3', 4: 'cross4'}
MARGIN = {2: 0.3, 3: 0.3, 4: 0.41}       # Check_bankcap.py の MARGIN・MARGIN4
I1, I2 = 21, 60                          # Check_bankcap.py の河道の水深を平均する列(x = 100〜300 m)
Q_BANKFULL = W * DX * D_BANK ** (5 / 3) * np.sqrt(S) / N_CH   # 水位が河岸に届く等流の流量(約 240 m3/s)


def H(tag, k):
    return np.loadtxt(os.path.join(HERE, 'result_' + tag, 'H%04d.txt' % k))


def record(tag, kind, n):
    """計測の記録(kind = 'probe' か 'flux')の n 番目を読む。"""
    sub = {'probe': 'probes', 'flux': 'fluxes'}[kind]
    return np.loadtxt(os.path.join(HERE, 'result_' + tag, sub, '%s%04d.csv' % (kind, n)),
                      delimiter=',', comments='#')


def inflow(t_min, cross):
    """区間流入の流量 (m3/s)。cross は 0 → 10 → 20 分に 137.3 → 330 → 137.3、以後一定。"""
    if not cross:
        return np.full_like(t_min, Q)
    return np.interp(t_min, [0, 10, 20, 9999], [Q, 330.0, Q, Q])


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.25], width_ratios=[1.45, 1.0], hspace=0.42, wspace=0.22)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])

    # (a) 平面(北が上。y は南端から)
    L, Wd = NX * DX, NY * DX
    y_ch0, y_ch1 = (NY - J_CH2) * DX, (NY - J_CH1 + 1) * DX     # 河道 20〜40 m
    F.rect(a, 0, y_ch1, L, Wd - y_ch1, F.GROUND)                 # 氾濫原
    F.rect(a, 0, y_ch0, L, y_ch1 - y_ch0, F.WATER)               # 河道
    F.rect(a, 0, 0, L, y_ch0, F.HIGH)                            # 台地
    F.rect(a, 0, y_ch1, L, DX, F.WINDOW, zorder=1.5)             # 河岸の列(行 8)
    F.rect(a, (I1 - 1) * DX, y_ch0, (I2 - I1 + 1) * DX, y_ch1 - y_ch0, 'none', ec=F.TEXT2, lw=0.8,
           ls=(0, (3, 2)), zorder=3)
    a.plot([97.5, 297.5], [y_ch1, y_ch1], color=F.THEORY, lw=2.0, zorder=4, solid_capstyle='butt')
    F.probe(a, 197.5, y_ch1 - DX / 2, T('河道のセル (40, 9)', 'channel cell (40, 9)'), va='top')
    F.probe(a, 197.5, y_ch1 + DX / 2, T('河岸のセル (40, 8)', 'bank cell (40, 8)'), va='bottom')
    F.label(a, 300, y_ch1 + 1.0, T('河岸の線(x = 100〜300 m)\nを横切る流量を毎ステップ記録',
                                   'flux across the bank line\n(x = 100–300 m) every step'), ha='left', va='bottom')
    F.label(a, 295, y_ch0 + 1.5, T('河道の水深を平均する区間', 'window for the channel depth'), ha='right', va='bottom')
    F.label(a, 8, Wd - 6, T('氾濫原: 河床 + 3.5 m、n = 0.05(濡れた構成は 2 cm の水膜)',
                            'floodplain: bed + 3.5 m, n = 0.05 (2 cm film in the wet configurations)'),
            ha='left', va='top')
    F.label(a, 8, y_ch1 + DX / 2, T('河岸の列(行 8)', 'bank row (row 8)'), ha='left', va='center')
    F.label(a, 8, 10, T('台地: 河床 + 7 m', 'plateau: bed + 7 m'), ha='left', va='center')
    F.label(a, 8, (y_ch0 + y_ch1) / 2 - 2, T('河道: 幅 20 m(4 セル)、n = 0.03', 'channel: 20 m wide (4 cells), n = 0.03'),
            ha='left', va='center')
    F.arrow(a, (-48, (y_ch0 + y_ch1) / 2), (-4, (y_ch0 + y_ch1) / 2))
    F.label(a, -50, y_ch1 + 3, T('区間流入', 'inflow'), ha='left', va='bottom')
    F.arrow(a, (L + 4, (y_ch0 + y_ch1) / 2), (L + 48, (y_ch0 + y_ch1) / 2))
    F.label(a, L + 50, y_ch1 + 3, T('自由流出', 'free outflow'), ha='right', va='bottom')
    a.set_xlim(-55, L + 55)
    a.set_ylim(-3, Wd + 3)
    a.set_aspect('equal')
    a.set_yticks([0, 20, 40, 80])
    a.set_ylabel('y (m)')
    a.set_xlabel(T('x (m)  ― 勾配 S = 0.002 で西(左)が高い。Δx = Δy = 5 m',
                   'x (m)  ― slope S = 0.002, higher in the west (left); Δx = Δy = 5 m'))
    a.set_title(T('(a) 平面(北が上)', '(a) Plan (north up)'))

    # (b) 横断(北が左)。高さは河道の河床から
    js = np.arange(1, NY + 1)
    yc = (js - 0.5) * DX
    zb = np.where(js <= J_FP2, D_BANK, np.where(js <= J_CH2, 0.0, D_TER))
    eta = np.where(js <= J_FP2, D_BANK, np.where(js <= J_CH2, H0, D_TER))
    F.section(b, yc, zb, eta, zmin=-0.8)
    xe0, xe1 = (J_CH1 - 1) * DX, J_CH2 * DX
    vh = U0 ** 2 / (2 * G)
    b.plot([xe0, xe1], [H0 + vh, H0 + vh], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=5)
    b.plot([xe0 - 6, xe0], [D_BANK, D_BANK], color=F.TEXT2, lw=0.6, ls=(0, (1, 2)), zorder=5)
    F.label(b, xe1 + 0.6, H0 + vh, T('エネルギー頭 η + V²/2g', 'energy head η + V²/2g'), ha='left', va='center')
    F.dim(b, (xe0 + 2.0, H0), (xe0 + 2.0, H0 + vh), T('流速水頭 0.38 m', 'velocity head 0.38 m'),
          offset=(-2.6, -0.06), ha='right')
    F.dim(b, (xe0 + 2.0, H0 + vh), (xe0 + 2.0, D_BANK), T('届かない 0.62 m', 'short by 0.62 m'),
          offset=(-2.6, 0.0), ha='right')
    F.dim(b, (xe1 - 2.0, 0.0), (xe1 - 2.0, H0), 'h_n = 2.50 m', offset=(-0.8, 0.0), ha='right')
    F.dim(b, (2.5, 0.0), (2.5, D_BANK), '3.5 m', offset=(0.8, 0.0), ha='left')
    F.note(b, 20, D_BANK + 0.12, T('2 cm の水膜(濡れた構成)', '2 cm film (wet configurations)'), ha='center', va='bottom')
    F.label(b, (xe0 + xe1) / 2, 0.75, T('V = 2.75 m/s(紙面の奥へ)', 'V = 2.75 m/s (into the page)'), ha='center',
            va='center')
    F.note(b, 70, 4.75, T('台地 +7 m\n(上は省略)', 'plateau +7 m\n(top cut)'), ha='center', va='top', color=F.TEXT)
    b.set_xlim(0, NY * DX)
    b.set_ylim(-0.6, 5.0)
    b.set_xticks([0, 20, 40, 60, 80])
    b.set_xticklabels([T('北 0', 'N 0'), '20', '40', '60', T('80 南', '80 S')])
    b.set_xlabel(T('北端からの距離 (m)', 'distance from the north edge (m)'))
    b.set_ylabel(T('河道の河床からの高さ (m)', 'height above the channel bed (m)'))
    b.set_title(T('(b) 横断(水位は河岸より 1.0 m 低い)', '(b) Cross-section (water 1.0 m below the bank)'))
    b.set_yticks([0, 1, 2, 3, 4, 5])

    # (c) 流入の流量
    t = np.linspace(0, 30, 301)
    c.axhline(Q_BANKFULL, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    F.note(c, 29.5, Q_BANKFULL + 4, T('水位が河岸に届く等流の流量(約 240 m³/s)', 'bankfull uniform flow (≈ 240 m³/s)'),
           ha='right', va='bottom')
    c.plot(t, inflow(t, True), color=F.THEORY, lw=1.6, label=T('水位が河岸を横切る構成(30 分)', 'crossing configurations (30 min)'))
    tt = t[t <= 15]
    c.plot(tt, inflow(tt, False), color=F.TEXT2, lw=1.6, ls=(0, (4, 2)),
           label=T('濡れた・乾いた河岸の構成(15 分)', 'wet- and dry-bank configurations (15 min)'))
    c.set_xlim(0, 30)
    c.set_ylim(0, 360)
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    c.set_ylabel(T('流入の流量 (m³/s)', 'inflow (m³/s)'))
    c.set_title(T('(c) 西端の流入', '(c) Inflow at the west end'))
    c.legend(loc='lower right')
    F.grid(c)
    F.save(fig, 'setup.webp')


def result_bank():
    fig, (a, b, c) = F.figure(1, 3, width=12.2, height=3.9, gridspec_kw=dict(width_ratios=[1.0, 1.0, 1.25]))

    # (a) 河岸の列の期間最大水深(H9999 の行 8 の最大)
    yy = np.arange(len(CAPS))[::-1]
    vals = [H('wet%d' % k, 9999)[J_FP2 - 1].max() for k in CAPS]
    a.barh(yy, vals, height=0.55, color=[COL[k] for k in CAPS], zorder=3)
    for y0, v in zip(yy, vals):
        F.note(a, v + 0.003, y0, '%.4f m' % v, va='center', color=F.TEXT)
    a.axvline(FILM, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=4)
    F.note(a, FILM + 0.002, len(CAPS) - 0.45, T('初期の水膜 2 cm', 'initial film 2 cm'), ha='left', va='center')
    a.set_yticks(yy)
    a.set_yticklabels(['f_dry_head_cap = ' + NAME[k] for k in CAPS])
    a.set_xlim(0, 0.19)
    a.set_ylim(-0.6, len(CAPS) - 0.2)
    a.set_xlabel(T('河岸の列の期間最大水深 (m)', 'largest depth in the bank row (m)'))
    a.set_title(T('(a) 濡れた河岸: 登る水', '(a) Wet bank: water climbing'))
    F.grid(a, axis='x')

    # (b) 氾濫原の水量(出力のたび)
    t = np.arange(4) * 300.0
    style = {1: dict(lw=1.6), 2: dict(lw=2.4), 3: dict(lw=0, marker='o', ms=7, mfc='none', mew=1.4),
             4: dict(lw=0, marker='x', ms=7, mew=1.4)}
    for k in CAPS:
        vol = [H('wet%d' % k, n)[:J_FP2].sum() * DX * DX for n in range(4)]
        b.plot(t, vol, color=COL[k], label='f_dry_head_cap = ' + NAME[k], zorder=3, **style[k])
    b.set_xlim(-30, 930)
    b.set_ylim(150, 340)
    b.set_xticks(t)
    b.set_xlabel(T('時刻 (s)', 'time (s)'))
    b.set_ylabel(T('氾濫原の水量 (m³)', 'water on the floodplain (m³)'))
    b.set_title(T('(b) 濡れた河岸: 氾濫原の水量', '(b) Wet bank: floodplain volume'))
    b.legend(loc='lower left')
    F.grid(b)

    # (c) 河道の水深の縦断(終了時、河道の 4 行の平均)
    xc = (np.arange(NX) + 0.5) * DX
    F.rect(c, (I1 - 1) * DX, 0, (I2 - I1 + 1) * DX, 10, F.WINDOW, zorder=0)
    F.band(c, 0.99, 1.01, label=T('許容 ±1 %(乾いた河岸)', 'tolerance ±1 % (dry bank)'))
    c.axhline(1.0, color=F.THEORY, lw=0.9, zorder=2)
    for tag, k, ls, lab in (('dry2', 2, '-', T('乾いた河岸(1〜4 は重なる)', 'dry bank (1–4 overlap)')),
                            ('wet2', 2, (0, (4, 2)), T('濡れた河岸 2(1・3 は重なる)', 'wet bank 2 (1 and 3 overlap)')),
                            ('wet4', 4, (0, (4, 2)), T('濡れた河岸 4', 'wet bank 4'))):
        h = H(tag, 3)[J_CH1 - 1:J_CH2].mean(axis=0)
        c.plot(xc, h / H0, color=COL[k], lw=1.6, ls=ls, label=lab, zorder=3)
    F.note(c, 200, 1.027, T('平均する区間', 'averaging window'), ha='center')
    F.note(c, 12, 1.006, T('等流水深 2.50 m', 'uniform depth 2.50 m'), ha='left', va='bottom')
    c.set_xlim(0, NX * DX)
    c.set_ylim(0.86, 1.04)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('河道の水深 / 等流水深', 'channel depth / uniform depth'))
    c.set_title(T('(c) 終了時の河道の水深', '(c) Channel depth at the end'))
    c.legend(loc='lower left')
    F.grid(c)
    fig.tight_layout()
    F.save(fig, 'result_bank.webp')


def result_cross():
    fig, axs = F.figure(2, 2, width=11.6, height=6.6, sharex=True)
    (a, b), (c, d) = axs
    over = None
    for k in (2, 3, 4):
        tag = CROSS[k]
        fl = record(tag, 'flux', 1)
        p1 = record(tag, 'probe', 1)        # 河岸に接する河道のセル
        p2 = record(tag, 'probe', 2)        # 河岸の列のセル
        t = fl[:, 1] * 60.0
        q = fl[:, 2]
        rise = (p1[:, 2] + p1[:, 3]) - p2[:, 2]          # 河道の水位 − 河岸の地盤
        if over is None:
            w = np.where(rise > 0)[0]
            over = (t[w[0]], t[w[-1]])
        lab = 'f_dry_head_cap = ' + NAME[k]
        a.plot(t, rise, color=COL[k], lw=1.3, label=lab)
        b.plot(t, p2[:, 3], color=COL[k], lw=1.3, label=lab)
        i_near = np.argmax(rise > -MARGIN[k])
        b.plot([t[i_near]], [p2[i_near, 3]], marker='o', ms=6, color=COL[k], mec='white', mew=0.8, zorder=5)
        c.plot(t, q, color=COL[k], lw=1.1, label=lab)
        load = (q < 0.0) & (rise > 0.0)          # 判定 9 が積算する量(水位が河岸より高い間の、載る向きの流量)
        c.fill_between(t, q, 0.0, where=load, color=COL[k], alpha=0.16, lw=0, zorder=1)
        d2 = np.abs(q[2:] - 2.0 * q[1:-1] + q[:-2])
        nb = 25                                   # 5 秒(25 ステップ)ごとの最大
        m = (len(d2) // nb) * nb
        env = d2[:m].reshape(-1, nb).max(axis=1)
        te = t[1:-1][:m].reshape(-1, nb)
        xs, ys = F.steps(te.mean(axis=1), np.maximum(env, 1e-5))
        d.plot(xs, ys, color=COL[k], lw=1.1, label=lab)
    for ax in (a, b, c, d):
        ax.axvspan(*over, color=F.WINDOW, lw=0, zorder=0)
        F.grid(ax)
    a.axhline(0.0, color=F.THEORY, lw=0.9)
    a.axhspan(-0.41, 0.0, color=F.BAND, lw=0, zorder=0.5)
    F.note(a, 20, 0.04, T('河岸の地盤の高さ', 'bank level'), va='bottom')
    F.note(a, 20, -0.03, T('判定 10 の余裕(0.3 m。4 は 0.41 m)', 'margin of item 10 (0.3 m; 0.41 m for 4)'),
           ha='left', va='top')
    F.note(a, over[0] + 10, 0.62, T('水位が河岸より高い間', 'water above the bank'), va='bottom')
    a.set_ylim(-1.15, 0.7)
    a.set_ylabel(T('河道の水位 − 河岸の地盤 (m)', 'channel water level − bank level (m)'))
    a.set_title(T('(a) 河道の水位(河岸に接するセル)', '(a) Channel water level (cell next to the bank)'))
    a.legend(loc='lower center')

    b.axhline(FILM, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    F.note(b, 20, FILM + 0.015, T('初期の水膜 2 cm', 'initial film 2 cm'), va='bottom')
    F.note(b, 30, 0.33, T('● 水位が余裕の下端に届いた時刻\n  (この前は水膜を超えない)',
                         '● time the water reaches the margin\n  (the film must not grow before it)'), va='bottom')
    b.set_ylim(-0.02, 0.62)
    b.set_ylabel(T('河岸のセルの水深 (m)', 'depth in the bank cell (m)'))
    b.set_title(T('(b) 河岸に載る水', '(b) Water on the bank'))

    c.axhline(0.0, color=F.THEORY, lw=0.9)
    F.note(c, 1790, 15.2, T('+: 氾濫原から河道へ戻る', '+: floodplain back to channel'), ha='right', va='top')
    F.note(c, 1790, -9.0, T('−: 河道から氾濫原へ載る', '−: channel onto floodplain'), ha='right', va='bottom')
    F.note(c, 700, -5.0, T('塗った面積: 判定 9 の載る量\n(水位が河岸より高い間)',
                           'shaded area: volume loaded, item 9\n(while the water is above the bank)'),
           ha='left', va='center')
    c.set_ylim(-11, 19.5)
    c.set_xlabel(T('時刻 (s)', 'time (s)'))
    c.set_ylabel(T('河岸の線を横切る流量 (m³/s)', 'flux across the bank line (m³/s)'))
    c.set_title(T('(c) 河岸の線を横切る流量(x = 100〜300 m)', '(c) Flux across the bank line (x = 100–300 m)'))

    d.axhline(2.0, color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    F.note(d, 1790, 2.4, T('許容 2.0 m³/s', 'tolerance 2.0 m³/s'), ha='right', va='bottom')
    d.axvspan(0, 60, color=F.BAND, lw=0, zorder=0.6)
    F.note(d, 65, 2e-5, T('初めの 60 秒は判定しない', 'first 60 s not judged'), va='bottom')
    F.note(d, 1790, 0.35, T('流量の出力は小数 4 桁\n(1e-4 未満の差は読めない)', 'flux written with 4 decimals\n(differences below 1e-4 unresolved)'),
           ha='right', va='top')
    d.set_yscale('log')
    d.set_ylim(1e-5, 30)
    d.set_xlim(0, 1800)
    d.set_xlabel(T('時刻 (s)', 'time (s)'))
    d.set_ylabel(T('|Δ²Q|(5 秒ごとの最大) (m³/s)', '|Δ²Q| (max over 5 s) (m³/s)'))
    d.set_title(T('(d) 毎ステップの流量の 2 階差分', '(d) Step-to-step second difference of the flux'))
    fig.tight_layout()
    F.save(fig, 'result_cross.webp')


if __name__ == '__main__':
    setup()
    result_bank()
    result_cross()
