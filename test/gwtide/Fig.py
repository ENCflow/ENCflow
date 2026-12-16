#!/usr/bin/env python3
"""test/gwtide の図: 沿岸帯水層の潮汐応答(振幅の減衰・位相の遅れ・閉じた端の反射・平均水位の上昇)と解析解。

  python3 Fig.py        → figs/setup.webp(4 構成の縦断・海岸の近くのセル・潮位)・figs/gwtide.webp(結果と判定の値)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力を作る make_input.py の定数(帯水層の底・地表・振幅・陸の行数・周期数・止水壁)と Check_gwtide.py の
定数(Δx・K・ε・Sy)から描く。結果図は ./Run.sh の結果(result_semi/・result_wall/・result_dam/・result_nonlin/ の
Hg と FILENUMBER.csv)を読み、Check_gwtide.py と同じ関数(series・harmonic・unwrap)で最後の 2 周期を解析する。
"""
import cmath
import math
import os
import sys

import numpy as np

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

import make_input as M  # noqa: E402
import Check_gwtide as C  # noqa: E402

COL = {'semi': F.SERIES[0], 'wall': F.SERIES[1], 'dam': F.SERIES[2], 'nonlin': F.SERIES[3]}


def diffusivity(case):
    base = C.CASES[case][0]
    d = C.K * (1.0 + C.EPS) * (0.0 - base) / C.SY
    return d, math.sqrt(C.OMEGA / (2.0 * d))


def analyse(case):
    """陸の各セルの x(海のセルの中心から)、平均、振幅、位相の遅れ(Check_gwtide.py と同じ当てはめ)。"""
    base, amp, dx, nland = C.CASES[case]
    ts, eta = C.series(case, os.path.join(HERE, 'result_' + case))
    fits = [C.harmonic(ts, e) for e in eta]
    x = np.array([(r + 1) * dx for r in range(nland)])
    return (x, np.array([f[0] for f in fits]), np.array([f[1] for f in fits]),
            np.array(C.unwrap([f[2] for f in fits])), ts, eta)


def closed(x, k, length):
    """内陸の端 x = L で閉じた帯水層の解の、振幅の比と位相の遅れ。"""
    kap = complex(k, k)
    h = np.array([cmath.cosh(kap * (length - v)) / cmath.cosh(kap * length) for v in x])
    return np.abs(h), -np.angle(h)


def section(ax, case, title, xmax):
    """1 つの構成の縦断(海 2 行と陸。帯水層は海面まで全層が塩水)。"""
    base, ground, amp, nland, ncyc = M.CASES[case]
    dx = C.CASES[case][2]
    zlo, zhi = base - 2.0, ground + 2.4
    xl = -(M.NSEA - 0.5) * dx                         # 海の北端
    xc = 0.5 * dx                                     # 陸の外縁
    xe = (nland + 0.5) * dx                           # 陸の南端
    F.rect(ax, xl, zlo, xc - xl, -5.0 - zlo, F.HIGH)
    F.rect(ax, xl, -5.0, xc - xl, 0.0 + 5.0, F.WATER)
    F.rect(ax, xc, zlo, xe - xc, base - zlo, F.HIGH)
    F.rect(ax, xc, base, xe - xc, 0.0 - base, F.WATER)
    F.rect(ax, xc, 0.0, xe - xc, ground, F.GROUND)
    ax.plot([xc, xc, xe], [-5.0, ground, ground], color=F.GROUND_LINE, lw=0.9, zorder=3)
    ax.plot([xc, xe], [base, base], color=F.WALL, lw=1.3, zorder=3)
    F.rect(ax, xl, -amp, xc - xl, 2 * amp, F.WATER_LINE, zorder=2, alpha=0.55)
    ax.plot([xe, xe], [base, ground], color=F.WALL, lw=2.6, zorder=4)
    if case == 'dam':
        xw0, xw1 = xc + M.DAM_ROW * dx, xc + (M.DAM_ROW + 1) * dx
        F.rect(ax, xw0, base, dx, M.DAM_CREST - base, F.WALL, zorder=3)
        F.rect(ax, xw0, M.DAM_CREST, dx, ground - M.DAM_CREST, F.GROUND, zorder=3)
        F.label(ax, xw1 + 6, 0.5 * (base + M.DAM_CREST) - 1.0,
                T('止水壁: 底を天端 +%.1f m まで上げた 1 行\n(満潮位 +%.1f m より高い)。内陸 %d 行'
                  % (M.DAM_CREST, amp, nland - M.DAM_ROW - 1),
                  'cutoff wall: 1 row, base raised to +%.1f m\n(above high water +%.1f m); %d inland rows'
                  % (M.DAM_CREST, amp, nland - M.DAM_ROW - 1)),
                ha='left', va='center', fontsize=7.5)
    F.note(ax, xe - 4, base + 0.3, T('流れのない端', 'no-flow end'), ha='right', va='bottom', color=F.TEXT)
    F.label(ax, xc + 6, ground + 0.25,
            T('底 %.0f m・地表 +%.0f m、Δx = %.0f m、陸 %d 行、振幅 %.1f m、%d 周期'
              % (base, ground, dx, nland, amp, ncyc),
              'base %.0f m, ground +%.0f m, Δx = %.0f m, %d land rows, amplitude %.1f m, %d cycles'
              % (base, ground, dx, nland, amp, ncyc)), ha='left', va='bottom', fontsize=7.5)
    ax.set_xlim(xl - 6, xmax)
    ax.set_ylim(zlo, zhi)
    ax.set_title(title)
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    return dx, xe


def setup():
    fig = F.plt.figure(figsize=(11.0, 8.6))
    gs = fig.add_gridspec(4, 2, width_ratios=[2.15, 1.0], hspace=0.62, wspace=0.18)
    axs = [fig.add_subplot(gs[r, 0]) for r in range(4)]
    e = fig.add_subplot(gs[0:2, 1])
    f = fig.add_subplot(gs[2:4, 1])

    d, k = diffusivity('semi')
    dx, xe = section(axs[0], 'semi', T('(a) semi: 半無限の帯水層(陸の長さ = %.0f/k)' % ((M.CASES['semi'][3] + 0.5) * 10 * k),
                                       '(a) semi: semi-infinite aquifer (land length = %.0f/k)'
                                       % ((M.CASES['semi'][3] + 0.5) * 10 * k)), 1490)
    a = axs[0]
    F.rect(a, 0.5 / k, -19.6, 4.5 / k, 2.2, F.WINDOW, zorder=3)
    F.note(a, 0.5 / k + 6, -18.5, T('判定 1 の当てはめ 0.5/k〜5/k', 'fit of criterion 1: 0.5/k to 5/k'), ha='left',
           va='center', color=F.TEXT, zorder=4)
    F.dim(a, (0.0, -12.0), (1.0 / k, -12.0), '1/k = %.0f m' % (1.0 / k), offset=(95, 0), ha='left')
    F.dim(a, (0.0, -6.0), (5.0 / k, -6.0), T('判定 2: x ≤ 5/k', 'criterion 2: x ≤ 5/k'), offset=(0, 0))
    F.label(a, -2.0 * dx, 1.3, T('潮位 A sin ωt', 'tide A sin ωt'), ha='left', va='bottom', fontsize=7.5)
    section(axs[1], 'wall', T('(b) wall: 内陸の端で閉じた帯水層', '(b) wall: aquifer closed at the inland end'), 545)
    section(axs[2], 'dam', T('(c) dam: wall の南に止水壁と内陸の帯水層', '(c) dam: wall plus a cutoff wall and an inland aquifer'),
            545)
    section(axs[3], 'nonlin', T('(d) nonlin: 振幅 / 厚さ = 0.2', '(d) nonlin: amplitude / thickness = 0.2'), 545)
    axs[3].set_xlabel(T('海のセルの中心からの距離 x (m)', 'distance x from the centre of the sea cell (m)'))
    handles = [Patch(color=F.WATER, label=T('海水で飽和(初めから全層が塩水)', 'saturated with sea water (all salt from the start)')),
               Patch(color=F.WATER_LINE, alpha=0.55, label=T('潮位の変動幅 ±A', 'tidal range ±A')),
               Patch(color=F.GROUND, label=T('土層(不飽和)', 'soil (unsaturated)')),
               Patch(color=F.HIGH, label=T('帯水層の下・海底の下', 'below the aquifer and the sea bed')),
               Patch(color=F.WALL, label=T('流れのない端・止水壁', 'no-flow end, cutoff wall'))]
    fig.legend(handles=handles, loc='lower center', ncol=3, bbox_to_anchor=(0.36, 0.0), fontsize=8)

    # (e) 海岸の近くのセル(真ん中の列の縦断。x の原点)
    dx = 1.0
    for i, kind in ((-1, 'sea'), (0, 'sea'), (1, 'land'), (2, 'land'), (3, 'land')):
        x0 = i - 0.5
        if kind == 'sea':
            F.rect(e, x0, 0.0, 1.0, 1.0, F.WATER)
        else:
            F.rect(e, x0, 0.0, 1.0, 0.8, F.WATER)
            F.rect(e, x0, 0.8, 1.0, 0.5, F.GROUND)
        e.plot([x0, x0], [0.0, 1.3 if kind == 'land' else 1.0], color='white', lw=1.2, zorder=3)
        e.plot([i], [0.4], marker='o', ms=5, color=F.TEXT, zorder=5)
    e.plot([0.5, 0.5], [0.0, 1.3], color=F.GROUND_LINE, lw=1.2, zorder=4)
    F.arrow(e, (0.08, 0.55), (0.92, 0.55), color=F.FLOW, lw=1.4)
    F.arrow(e, (1.08, 0.55), (1.92, 0.55), color=F.FLOW, lw=1.4)
    F.label(e, 0.5, 1.75, T('海側境界: 海のセルの中心の水頭(潮位)と\n陸のセルの水頭の差で交換',
                            'sea boundary: exchange driven by\nthe head difference between the\nsea-cell centre (tide) and the land cell'),
            ha='center', va='bottom', fontsize=7.5)
    e.annotate('', xy=(0.5, 0.62), xytext=(0.5, 1.72), arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.7))
    F.label(e, 1.5, -0.42, T('側方流(非線形 Boussinesq)', 'lateral flow (nonlinear Boussinesq)'), ha='center', va='top',
            fontsize=7.5)
    e.annotate('', xy=(1.5, 0.5), xytext=(1.5, -0.38), arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.7))
    F.label(e, 0.5, 1.33, T('陸の外縁', 'land edge'), ha='center', va='bottom', fontsize=7.5)
    F.label(e, -1.0, 1.05, T('海', 'sea'), ha='center', va='bottom')
    F.label(e, 2.5, 1.33, T('陸', 'land'), ha='center', va='bottom')
    e.set_xticks([-1, 0, 1, 2, 3])
    e.set_xticklabels(['−Δx', '0', 'Δx', '2Δx', '3Δx'])
    e.set_yticks([])
    e.spines['left'].set_visible(False)
    e.set_xlim(-1.6, 3.6)
    e.set_ylim(-1.0, 2.7)
    e.set_xlabel(T('x(原点 = 陸に接する海のセルの中心)', 'x (origin = centre of the sea cell next to land)'))
    e.set_title(T('(e) 海岸の近くのセル(点 = セルの中心)', '(e) Cells near the coast (dots: centres)'))

    # (f) 潮位と解析する区間
    base, ground, amp, nland, ncyc = M.CASES['semi']
    t = np.arange(M.NPC * ncyc + 1) / M.NPC                   # 周期
    f.axvspan(ncyc - 2, ncyc, color=F.WINDOW, lw=0, label=T('解析する最後の 2 周期\n(出力は 1/%d 周期ごと)' % M.NPC,
                                                            'the last 2 cycles analysed\n(outputs every 1/%d cycle)' % M.NPC))
    f.plot(t, amp * np.sin(2 * np.pi * t), color=F.SERIES[0], lw=1.0, label=T('semi・wall・dam(A = %.1f m)' % amp,
                                                                              'semi, wall, dam (A = %.1f m)' % amp))
    f.set_xlim(0, ncyc)
    f.set_ylim(-1.4, 1.3)
    f.set_xlabel(T('時間(M2 分潮の周期 %.2f h の数)' % (M.TM2 / 3600), 'time (cycles of the M2 tide, %.2f h)' % (M.TM2 / 3600)))
    f.set_ylabel(T('潮位 (m)', 'tide (m)'))
    F.grid(f)
    f.legend(loc='upper left', fontsize=7.5, ncol=1)
    nl = M.CASES['nonlin']
    F.note(f, 0.1, -1.3, T('nonlin は A = %.1f m で %d 周期(最後の 2 周期を解析)' % (nl[2], nl[4]),
                          'nonlin: A = %.1f m, %d cycles (last 2 analysed)' % (nl[2], nl[4])), ha='left', va='bottom')
    f.set_title(T('(f) 潮位(1 周期 %d 点の折れ線)' % M.NPC, '(f) Tide (polyline of %d points per cycle)' % M.NPC))
    F.save(fig, 'setup.webp')


def result():
    fig, axs = F.figure(3, 2, width=11.0, height=10.4)
    fig.subplots_adjust(hspace=0.42, wspace=0.24)
    a, b = axs[0]
    c, d = axs[1]
    e, f = axs[2]
    res = {case: analyse(case) for case in ('semi', 'wall', 'dam', 'nonlin')}

    # (a)(b) 半無限の帯水層
    D, k = diffusivity('semi')
    base, amp, dx, nland = C.CASES['semi']
    x, mean, ampl, lag, _, _ = res['semi']
    xx = np.linspace(0.0, x[-1], 600)
    for ax in (a, b):
        ax.axvspan(0.5 / k, 5.0 / k, color=F.WINDOW, lw=0, zorder=0,
                   label=T('判定 1 の当てはめ 0.5/k〜5/k', 'fit of criterion 1: 0.5/k to 5/k'))
    a.semilogy(xx, np.exp(-k * xx), color=F.THEORY, lw=1.1, label=T('解 $e^{-kx}$(Jacob・Ferris)', 'solution $e^{-kx}$ (Jacob, Ferris)'))
    a.semilogy(x, ampl / amp, 'o', ms=2.6, color=COL['semi'], label=T('計算(semi)', 'computed (semi)'))
    a.set_ylim(1e-6, 1.5)
    a.set_ylabel(T('振幅 / 潮位の振幅', 'amplitude / tidal amplitude'))
    a.set_title(T('(a) semi: 振幅の減衰', '(a) semi: amplitude decay'))
    F.note(a, 9.0 / k, 3e-4, T('振幅 0.1 mm 未満で\n解から離れる', 'departs below\n0.1 mm amplitude'), ha='left', va='bottom',
           color=F.TEXT)
    b.plot(xx, k * xx, color=F.THEORY, lw=1.1, label=T('解 $kx$', 'solution $kx$'))
    b.plot(x, lag, 'o', ms=2.6, color=COL['semi'], label=T('計算(semi)', 'computed (semi)'))
    b.set_ylabel(T('位相の遅れ (rad)', 'phase lag (rad)'))
    b.set_title(T('(b) semi: 位相の遅れ', '(b) semi: phase lag'))
    for ax in (a, b):
        ax.set_xlim(0, (nland + 0.5) * dx)
        ax.set_xlabel(T('海のセルの中心からの距離 x (m)', 'distance x from the centre of the sea cell (m)'))
        ax.legend(loc='upper right' if ax is a else 'upper left', fontsize=7.5)
        F.grid(ax)

    # (c)(d) 判定 2・3 の誤差
    F.band(c, -100 * C.TOL['amp'], 100 * C.TOL['amp'], label=T('判定 2・3 の幅 ±%.1f %%' % (100 * C.TOL['amp']),
                                                              'criteria 2, 3: ±%.1f %%' % (100 * C.TOL['amp'])))
    F.band(d, -C.TOL['phase'], C.TOL['phase'], label=T('判定 2・3 の幅 ±%.2f rad' % C.TOL['phase'],
                                                      'criteria 2, 3: ±%.2f rad' % C.TOL['phase']))
    for case, name in (('semi', T('semi(x ≤ 5/k)', 'semi (x ≤ 5/k)')), ('wall', 'wall'),
                       ('dam', T('dam(止水壁の海側)', 'dam (seaward of the wall)'))):
        x, mean, ampl, lag, _, _ = res[case]
        _, k = diffusivity(case)
        dxc = C.CASES[case][2]
        if case == 'semi':
            sel = x <= 5.0 / k
            ath, lth = amp * np.exp(-k * x[sel]), k * x[sel]
        else:
            nopen = C.CASES[case][3] if case == 'wall' else C.DAM_ROW
            sel = np.arange(len(x)) < nopen
            ra, rl = closed(x[sel], k, (nopen + 0.5) * dxc)
            ath, lth = amp * ra, rl
        ms = 4.5 if case == 'dam' else 3.0
        mk = 'x' if case == 'dam' else 'o'
        c.plot(x[sel], 100 * (ampl[sel] / ath - 1), marker=mk, ms=ms, lw=0.8, color=COL[case], label=name)
        d.plot(x[sel], lag[sel] - lth, marker=mk, ms=ms, lw=0.8, color=COL[case], label=name)
    c.set_ylim(-2.4, 2.4)
    d.set_ylim(-0.032, 0.032)
    c.set_ylabel(T('振幅 / 解 − 1 (%)', 'amplitude / solution − 1 (%)'))
    d.set_ylabel(T('位相の遅れ − 解 (rad)', 'phase lag − solution (rad)'))
    c.set_title(T('(c) 振幅の誤差', '(c) Amplitude error'))
    d.set_title(T('(d) 位相の遅れの誤差', '(d) Phase-lag error'))
    for ax in (c, d):
        ax.set_xlim(0, 5.0 / diffusivity('semi')[1] + 10)
        ax.set_xlabel(T('海のセルの中心からの距離 x (m)', 'distance x from the centre of the sea cell (m)'))
        ax.legend(loc='lower right', fontsize=7.5, ncol=2)
        F.grid(ax)

    # (e) 閉じた帯水層と止水壁
    _, k = diffusivity('wall')
    dxw = C.CASES['wall'][2]
    length = (C.CASES['wall'][3] + 0.5) * dxw
    xx = np.linspace(0.0, length, 300)
    e.plot(xx, np.exp(-k * xx), color=F.TEXT2, lw=1.0, ls=(0, (4, 2)), label=T('閉じていない帯水層の解', 'open aquifer'))
    e.plot(xx, closed(xx, k, length)[0], color=F.THEORY, lw=1.1, label=T('閉じた端で反射する解', 'solution with reflection'))
    x, mean, ampl, lag, _, _ = res['wall']
    e.plot(x, ampl / amp, 'o', ms=3.0, color=COL['wall'], label=T('計算(wall)', 'computed (wall)'))
    x, mean, ampl, lag, _, _ = res['dam']
    keep = np.arange(len(x)) != C.DAM_ROW
    e.plot(x[keep], ampl[keep] / amp, 'x', ms=4.5, color=COL['dam'], label=T('計算(dam)', 'computed (dam)'))
    F.rect(e, length, 0.0, dxw, 1.0, F.WALL, zorder=3)
    F.label(e, length + dxw + 4, 0.55, T('wall の流れのない端・\ndam の止水壁(x = %.0f m)' % length,
                                       'no-flow end of wall,\ncutoff wall of dam (x = %.0f m)' % length), ha='left', va='center')
    F.note(e, length + dxw + 4, 0.06, T('dam の内陸側: 振幅 0', 'inland side of dam: amplitude 0'), ha='left', va='bottom',
           color=F.TEXT)
    e.set_xlim(0, x[-1] + dxw)
    e.set_ylim(0, 1.0)
    e.set_xlabel(T('海のセルの中心からの距離 x (m)', 'distance x from the centre of the sea cell (m)'))
    e.set_ylabel(T('振幅 / 潮位の振幅', 'amplitude / tidal amplitude'))
    e.legend(loc='upper right', fontsize=7.5)
    F.grid(e)
    e.set_title(T('(e) wall・dam: 閉じた端での反射', '(e) wall, dam: reflection at the closed end'))

    # (f) 非線形の平均水位の上昇
    base, amp_n, dxn, nl = C.CASES['nonlin']
    b0 = 0.0 - base
    lim = math.sqrt(b0 * b0 + amp_n * amp_n / 2.0) - b0
    x, mean, ampl, lag, ts, eta = res['nonlin']
    b2 = np.array([np.mean((np.array(v) - base) ** 2) for v in eta])
    spread = (b2.max() - b2.min()) / (amp_n * amp_n / 2.0)
    F.band(f, 100 * lim * (1 - C.TOL['mean']), 100 * lim * (1 + C.TOL['mean']),
           label=T('判定 4 の幅 ±%.0f %%(内陸の端)' % (100 * C.TOL['mean']), 'criterion 4: ±%.0f %% (inland end)' % (100 * C.TOL['mean'])))
    f.axhline(100 * lim, color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
              label=T('内陸の極限 $\\sqrt{b_0^2 + A^2/2} - b_0$', 'inland limit $\\sqrt{b_0^2 + A^2/2} - b_0$'))
    f.plot(x, 100 * (np.sqrt(b0 * b0 + amp_n * amp_n / 2.0 - ampl ** 2 / 2.0) - b0), color=F.THEORY, lw=1.1,
           label=T('⟨b²⟩ が一様の関係(計算の振幅から)', 'uniform ⟨b²⟩ (from the computed amplitude)'))
    f.plot(x, 100 * mean, 'o', ms=3.0, color=COL['nonlin'], label=T('計算の平均水位(nonlin)', 'computed mean (nonlin)'))
    F.label(f, x[-1], 100 * mean[-1] - 0.5, '%.2f cm(%+.2f %%)' % (100 * mean[-1], 100 * (mean[-1] / lim - 1)),
            ha='right', va='top')
    F.note(f, 5, 0.25, T('判定 5: ⟨b²⟩ の幅 = A²/2 の %.2f %%' % (100 * spread), 'criterion 5: spread of ⟨b²⟩ = %.2f %% of A²/2'
                         % (100 * spread)), ha='left', va='bottom', color=F.TEXT)
    f.set_xlim(0, (nl + 0.5) * dxn)
    f.set_ylim(0.0, 7.5)
    f.set_xlabel(T('海のセルの中心からの距離 x (m)', 'distance x from the centre of the sea cell (m)'))
    f.set_ylabel(T('平均水位 (cm。平均潮位から)', 'mean water table (cm above mean sea level)'))
    f.legend(loc='center right', bbox_to_anchor=(1.0, 0.36), fontsize=7.2)
    F.grid(f)
    f.set_title(T('(f) nonlin: 平均水位の上昇', '(f) nonlin: rise of the mean water table'))
    F.save(fig, 'gwtide.webp')


if __name__ == '__main__':
    setup()
    result()
