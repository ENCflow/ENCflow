#!/usr/bin/env python3
"""test/wash の図: 一様な雨と閉領域の段波の下の斜面浸食(雨滴侵食 + 面状侵食)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/wash.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt の値(水の山の形は src/user_initial.f90 の initial_wave_hump)から描く。結果図は ./Run.sh の
結果 save_serial/state.dat(Run.sh が save/ を複製したもの。./Run_MPI.sh は save/ だけを上書きする)を読み、
判定の値を ../suspend/Check_suspend.py と同じ式で計算する。流れのない遠方の hs は、雨滴侵食と沈降だけの
連続の解と、1 ステップごとの陽的な再帰式(沈降 → 雨滴の注入。水深は雨で増える)と比べる。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, os.path.join(HERE, '..', 'suspend'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_suspend as C  # noqa: E402

MOUND_L, MOUND_A = 30.0, 1.0    # 水の山: 直径 30 m、高さ 1 m(user_initial.f90 の ll = 30、2 hh = 1)


def nml(key, path='param.txt'):
    """param.txt から 1 つの値を読む(行頭の key = 値)。"""
    with open(os.path.join(HERE, path), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*([^!\s]+)' % re.escape(key), line)
            if m:
                return float(m.group(1).strip("'\""))
    raise KeyError(key)


H0, DT, TT = nml('h0'), nml('dt'), nml('tt')
KR, KF, BETA = nml('wash_kr'), nml('wash_kf'), nml('susp_beta')
RAIN = float(re.search(r'prval\(1:2,1\)\s*=\s*0\s*,\s*([0-9.]+)',
                       open(os.path.join(HERE, 'param.txt'), encoding='utf-8').read()).group(1))   # mm/h
P = RAIN * 1e-3 / 3600.0        # m/s
WF = C.rubey_wf(C.D50)          # susp_wf を与えないので Rubey 式


def mound(x, y):
    r = np.hypot(x - C.NX / 2.0, y - C.NY / 2.0)
    return np.where(r < MOUND_L / 2, MOUND_A / 2 * (np.cos(2 * np.pi * r / MOUND_L) + 1.0), 0.0)


def rain_marks(ax, x0, x1, y0, n, dy):
    for x in np.linspace(x0, x1, n):
        ax.plot([x, x - 0.25 * dy], [y0 + dy, y0], color=F.WATER_LINE, lw=0.8, zorder=6)


# ---------------------------------------------------------------- 配置図
def setup():
    fig = F.plt.figure(figsize=(11.0, 3.9))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.85, 1.45], wspace=0.22)
    a, b, c = (fig.add_subplot(gs[0, k]) for k in range(3))

    # (a) 平面
    F.rect(a, 0, 0, C.NX, C.NY, F.WATER, zorder=1)
    th = np.linspace(0, 2 * np.pi, 200)
    for rr in (MOUND_L / 2, MOUND_L / 4):
        a.fill(C.NX / 2 + rr * np.cos(th), C.NY / 2 + rr * np.sin(th), color=F.WATER_LINE, alpha=0.35, lw=0, zorder=2)
    a.plot([0, C.NX, C.NX, 0, 0], [0, 0, C.NY, C.NY, 0], color=F.WALL, lw=3.0, zorder=5)
    a.plot([0, C.NX], [C.NY / 2, C.NY / 2], color=F.TEXT2, lw=0.9, ls=(0, (4, 3)), zorder=4)
    F.label(a, 3, C.NY / 2 + 3, T('中央行', 'central row'), ha='left', va='bottom')
    F.label(a, C.NX / 2, C.NY / 2 - MOUND_L / 2 - 3, T('水の山 +1 m\n(半径 15 m)', 'water mound +1 m\n(radius 15 m)'),
            ha='center', va='top')
    F.label(a, C.NX / 2, 86, T('一様な雨 %g mm/h' % RAIN, 'uniform rain %g mm/h' % RAIN), ha='center')
    F.note(a, C.NX / 2, 104, T('四周は壁', 'walls on all sides'), ha='center', va='bottom')
    F.dim(a, (0, -9), (C.NX, -9), '%d m' % C.NX)
    a.set_xlim(-4, C.NX + 4)
    a.set_ylim(-15, C.NY + 9)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面', '(a) Plan'))

    # (b) 中央行の断面
    xc = np.arange(C.NX) + 0.5
    eta = H0 + mound(xc, np.full_like(xc, C.NY / 2.0))
    zmin = F.section(b, xc, np.zeros_like(xc), eta, zmin=-0.45, cells=False)
    for xw in (0.0, float(C.NX)):
        b.plot([xw, xw], [zmin, 2.05], color=F.WALL, lw=3.0, zorder=6)
    rain_marks(b, 4, 97, 1.72, 24, 0.16)
    F.note(b, 72, 1.93, T('雨 %g mm/h(t = 0 から)' % RAIN, 'rain %g mm/h (from t = 0)' % RAIN), ha='center', va='bottom',
           color=F.TEXT)
    F.dim(b, (12, 0), (12, H0), 'h₀ = %.1f m' % H0, offset=(7.5, 0))
    F.dim(b, (C.NX / 2 + 4, H0), (C.NX / 2 + 4, H0 + MOUND_A), '+1 m', offset=(4.5, 0))
    F.label(b, C.NX / 2, -0.24, T('可動層 sd₀ = %g m、空隙率 λ = %.1f、z₀ = 0、n = 0.03' % (C.SD0, C.PORO),
                                 'erodible layer sd₀ = %g m, λ = %.1f, z₀ = 0, n = 0.03'
                                 % (C.SD0, C.PORO)), ha='center', va='center', bbox=None)
    b.set_xlim(-3, C.NX + 3)
    b.set_ylim(zmin, 2.15)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 中央行の断面(t = 0)。%g s まで計算する' % TT, '(b) Central-row section (t = 0); run for %g s' % TT))

    # (c) 1 つのセルの土砂のやり取り
    F.rect(c, 0, 0, 10, 4.2, F.WATER, zorder=1)
    F.rect(c, 0, -2.0, 10, 2.0, F.GROUND, zorder=1)
    c.plot([0, 10], [0, 0], color=F.GROUND_LINE, lw=1.0, zorder=3)
    c.plot([0, 10], [4.2, 4.2], color=F.WATER_LINE, lw=1.2, zorder=3)
    rain_marks(c, 0.6, 9.4, 4.6, 10, 0.7)
    F.note(c, 5.0, 5.45, T('雨 P', 'rain P'), ha='center', va='bottom', color=F.TEXT)
    for x, name in ((0.9, 'E_r'), (2.0, 'E_f'), (3.1, 'E_s')):
        F.arrow(c, (x, -1.2), (x, 2.6), lw=1.4)
        F.note(c, x, 2.75, name, ha='center', va='bottom', color=F.TEXT, fontsize=8)
    F.arrow(c, (4.2, 2.6), (4.2, -1.2), color=F.SERIES[1], lw=1.4)
    F.note(c, 4.2, 2.75, 'D', ha='center', va='bottom', color=F.TEXT, fontsize=8)
    F.note(c, 4.9, 2.1, T('E_r = k_r P(雨滴侵食)\nE_f = k_f (τ*/τ*c − 1)(面状侵食)\n'
                          'E_s = w_f C_eq(巻き上げ)\nD = w_f β C(沈降)',
                          'E_r = k_r P (raindrop)\nE_f = k_f (τ*/τ*c − 1) (sheet)\n'
                          'E_s = w_f C_eq (entrainment)\nD = w_f β C (settling)'),
           va='center', color=F.TEXT, fontsize=7.5, linespacing=1.6)
    F.note(c, 0.3, 3.75, T('水柱 hs(移流)', 'water column hs (advected)'), va='center', color=F.TEXT)
    F.note(c, 0.3, -1.65, T('河床 z・土層 sd', 'bed z, soil sd'), va='center', color=F.TEXT)
    c.set_xlim(0, 10)
    c.set_ylim(-2.0, 6.2)
    c.axis('off')
    c.set_title(T('(c) セルの土砂のやり取り', '(c) Sediment exchange in a cell'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果
def farfield(hfinal):
    """雨滴侵食と沈降だけのときの t = TT の hs: 連続の解と、陽的な再帰式。"""
    tau = H0 / (BETA * WF)
    cont = KR * P * tau * (1.0 - math.exp(-TT / tau))
    x = 0.0
    for k in range(int(round(TT / DT))):
        hh = H0 + P * (k + 1) * DT          # その時刻の雨を足した水深
        x += WF * (0.0 - BETA * x / hh) * DT  # calc_suspend: 沈降(静水で C_eq = 0)
        x += KR * P * DT                     # calc_wash: 雨滴侵食の注入
    return cont, x


def result():
    h, z, hrs, hg, sd, hs = [np.array(a).reshape(C.NY, C.NX) for a in
                             C.read_state(os.path.join(HERE, 'save_serial'), C.NX * C.NY)]
    vals = dict(solids=sum(hs.ravel().tolist()) + (1.0 - C.PORO) * sum((z - C.Z0).ravel().tolist()),
                ident=np.abs((sd - C.SD0) - (z - C.Z0)).max(), hs=hs.max(), dz=np.abs(z - C.Z0).max())
    cont, disc = farfield(h[0, 0])

    fig = F.plt.figure(figsize=(11.0, 8.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1.0], hspace=0.36, wspace=0.40)
    a, b = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
    c, d = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
    ext = (0, C.NX, 0, C.NY)
    th = np.linspace(0, 2 * np.pi, 200)
    for ax, fld, cmap, ttl, cl in (
            (a, np.maximum(-(z - C.Z0), 0.0) * 1e3, 'Oranges',
             T('(a) 侵食深 −(z − z₀)(t = %g s)' % TT, '(a) Erosion depth −(z − z₀) (t = %g s)' % TT),
             T('侵食深 (mm)', 'erosion depth (mm)')),
            (b, hs * 1e3, 'Blues', T('(b) 浮遊砂 hs(t = %g s)' % TT, '(b) Suspended sediment hs (t = %g s)' % TT),
             'hs (mm)')):
        im = ax.imshow(fld, origin='upper', extent=ext, cmap=cmap, vmin=0.0, interpolation='nearest')
        cb = fig.colorbar(im, ax=ax, shrink=0.86, pad=0.02)
        cb.set_label(cl)
        ax.plot(C.NX / 2 + MOUND_L / 2 * np.cos(th), C.NY / 2 + MOUND_L / 2 * np.sin(th), color=F.TEXT2, lw=0.8,
                ls=(0, (2, 2)))
        ax.set_xlabel('x (m)')
        ax.set_ylabel('y (m)')
        ax.set_title(ttl)
    F.note(a, 2, 3, T('点線: 初期の水の山の縁(半径 15 m)', 'dotted: edge of the initial mound (radius 15 m)'),
           color=F.TEXT)

    # (c) 中心からの距離ごとの平均(対数)
    yy, xx = np.mgrid[0:C.NY, 0:C.NX]
    r = np.hypot(xx + 0.5 - C.NX / 2, yy + 0.5 - C.NY / 2)
    rb = np.arange(0, 71)
    er = np.array([(-(z - C.Z0))[(r >= r0) & (r < r0 + 1)].mean() for r0 in rb])
    hm = np.array([hs[(r >= r0) & (r < r0 + 1)].mean() for r0 in rb])
    c.plot(rb + 0.5, er, color=F.SERIES[0], lw=1.4, label=T('侵食深 −(z − z₀)', 'erosion depth −(z − z₀)'))
    c.plot(rb + 0.5, hm, color=F.SERIES[1], lw=1.4, ls=(0, (4, 2)), label='hs')
    c.axhline(cont, xmin=0.52, color=F.THEORY, lw=0.9, ls=(0, (1, 1.5)),
              label=T('雨滴侵食だけの連続の解', 'raindrop-only continuous solution'))
    c.axhline(cont / (1.0 - C.PORO), xmin=0.52, color=F.THEORY, lw=0.9, ls=(0, (1, 1.5)))
    c.axvspan(0, MOUND_L / 2, color=F.WINDOW, lw=0, zorder=0)
    F.note(c, 7.5, 4e-3, T('初期の\n水の山', 'initial\nmound'), ha='center', va='center')
    F.note(c, 69, 2.6e-6, T('遠方 hs: 計算 %.4e m\n  再帰式 %.4e m(比 − 1 = %.0e)\n  連続の解 %.4e m'
                            % (hs[0, 0], disc, hs[0, 0] / disc - 1.0, cont),
                            'far-field hs: run %.4e m\n  recursion %.4e m (ratio − 1 = %.0e)\n  continuous %.4e m'
                            % (hs[0, 0], disc, hs[0, 0] / disc - 1.0, cont)),
           ha='right', va='bottom', color=F.TEXT, fontsize=7.5)
    c.set_yscale('log')
    c.set_xlim(0, 71)
    c.set_ylim(2e-7, 3e-2)
    c.set_xlabel(T('中心からの距離 r (m)', 'distance from the centre r (m)'))
    c.set_ylabel(T('同じ r の平均 (m)', 'mean at the same r (m)'))
    c.set_title(T('(c) 中心からの距離ごとの平均(対数)', '(c) Mean by distance from the centre (log)'))
    c.legend(loc='upper right')
    F.grid(c)

    # (d) 判定の値
    lo, hi = 1e-17, 1e-1
    items = [('solids', '<', C.TOL_SUM, T('(1) 固体総量\n|Σhs + (1−λ)Σ(z−z₀)|', '(1) total solids\n|Σhs + (1−λ)Σ(z−z₀)|')),
             ('ident', '<', C.TOL_SD, T('(2) 共動更新\nmax|(sd−sd₀) − (z−z₀)|', '(2) co-update\nmax|(sd−sd₀) − (z−z₀)|')),
             ('hs', '>', C.MIN_HS, T('(3) 活性 max hs', '(3) max hs')),
             ('dz', '>', C.MIN_DZ, T('(3) 活性 max|z − z₀|', '(3) max|z − z₀|'))]
    for k, (key, op, thr, name) in enumerate(items):
        y = len(items) - 1 - k
        x0, x1 = (lo, thr) if op == '<' else (thr, hi)
        F.rect(d, x0, y - 0.32, x1 - x0, 0.64, F.BAND, zorder=0)
        d.plot([thr, thr], [y - 0.36, y + 0.36], color=F.THEORY, lw=1.0)
        F.note(d, thr * (0.6 if op == '<' else 1.6), y + 0.40, '%s %.0e' % (op, thr),
               ha='right' if op == '<' else 'left', va='center')
        v = vals[key]
        if v == 0.0:
            d.plot([lo * 1.6], [y], marker='<', ms=6, color=F.SERIES[0], ls='none')
            F.note(d, lo * 3.0, y, T('= 0(厳密)', '= 0 (exact)'), va='center', color=F.TEXT)
        else:
            d.plot([v], [y], marker='o', ms=6, color=F.SERIES[0], mec='white', mew=0.6, ls='none')
            F.note(d, v, y - 0.22, '%.2e' % v, ha='center', va='top', color=F.TEXT)
    d.set_xscale('log')
    d.set_xlim(lo, hi)
    d.set_ylim(-0.6, len(items) - 0.35)
    d.set_yticks(range(len(items)))
    d.set_yticklabels([it[3] for it in items][::-1], fontsize=8)
    d.set_xlabel(T('値(m・セル、m)', 'value (m·cell, m)'))
    d.set_title(T('(d) 判定の値。灰色が合格の範囲', '(d) Judged values; grey = pass region'))
    F.grid(d, 'x')
    F.save(fig, 'wash.webp')
    print('solids %.3e  co-update %.3e  max hs %.3e m  max|dz| %.3e m' % (vals['solids'], vals['ident'], vals['hs'],
                                                                         vals['dz']))
    print('far field hs %.7e  recursion %.7e (ratio-1 %.1e)  continuous %.7e (ratio-1 %.2e)'
          % (hs[0, 0], disc, hs[0, 0] / disc - 1, cont, hs[0, 0] / cont - 1))
    ir = np.argmax(er)
    print('erosion peak r = %.1f m (%.3e m), hs peak r = %.1f m (%.3e m)' % (rb[ir] + 0.5, er[ir], rb[np.argmax(hm)] + 0.5,
                                                                          hm.max()))


def main():
    setup()
    if os.path.exists(os.path.join(HERE, 'save_serial', 'state.dat')):
        result()
    else:
        print('save_serial/state.dat not found; run ./Run.sh first (only the setup figure was drawn)')


if __name__ == '__main__':
    main()
