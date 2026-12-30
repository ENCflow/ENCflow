#!/usr/bin/env python3
"""test/periodic の図: 周期境界(北と南の辺の組)。

  python3 Fig.py        → figs/setup.svg(格子の行と写し・行ずらし・計算の配置)・figs/result_theory.svg(理論との比べ)・
                          figs/result_shift.webp(行をずらした 2 つの計算)・figs/result_strip.svg(側方 Neumann との比べ)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の条件(make_periodic.py)から描く。結果の図は ./Run.sh の結果(result_<構成>_s0/ など)を、検定
(Check_periodic.py)と同じ関数で読む。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_periodic as M  # noqa: E402
import Check_periodic as C  # noqa: E402

os.chdir(HERE)
NW, NU, NY = M.NW, M.NU, M.NU + 2 * M.NW
ROW = '#eaf3fd'                              # 計算する行
SOUTH, NORTH = '#fad2bd', '#bfe8dc'          # 南の端の 3 行・北の端の 3 行(とその写し)


def panel(ax, title, xlabel, ylabel):
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    F.grid(ax)


def rows(ax, s, title):
    """格子の 22 行を縦に並べる。行の色は、もとの配置(s = 0)での場所"""
    def color(k):
        return NORTH if k < NW else SOUTH if k >= NU - NW else ROW
    for r in range(NY):                      # r は 0 始まりの行。独立な行の番号は (r − NW) を周期で折り返す
        k = (r - NW - s) % NU
        F.rect(ax, 0, r + 0.5, 10, 1.0, color(k), ec='white', lw=1.0)
        if r < NW or r >= NY - NW:
            F.rect(ax, 0, r + 0.5, 10, 1.0, 'none', ec='none', zorder=2, hatch='///', alpha=0.25)
        ax.text(5, r + 1.0, '%d' % (k + 1), ha='center', va='center', fontsize=7.5, color=F.TEXT, zorder=5)
    for y in (NW + 0.5, NY - NW + 0.5):
        ax.plot([0, 10], [y, y], color=F.WALL, lw=1.4, zorder=6)
    ax.set_xlim(-0.2, 17.5)
    ax.set_ylim(NY + 0.6, 0.4)
    ax.set_yticks([1, 3, 4, 10, 16, 19, 20, 22])
    ax.set_xticks([])
    ax.spines['bottom'].set_visible(False)
    ax.set_ylabel(T('格子の行(1 が北の端)', 'grid row (1 = north end)'))
    ax.set_title(title)


# ---------------------------------------------------------------------
# 配置図
# ---------------------------------------------------------------------
def setup():
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.0], height_ratios=[1.55, 1.0], hspace=0.34, wspace=0.2)
    a, b, c, d = (fig.add_subplot(gs[k]) for k in ((0, 0), (0, 1), (1, 0), (1, 1)))

    rows(a, 0, T('(a) もとの配置(s0)', '(a) Original arrangement (s0)'))
    for x, y0, y1 in ((11.2, 18.0, 2.0), (12.6, 5.0, 21.0)):
        a.plot([10.2, x, x], [y0, y0, y1], color=F.TEXT2, lw=1.0)
        F.arrow(a, (x, y1), (10.2, y1), color=F.TEXT2, lw=1.0)
    F.label(a, 13.2, 2.0, T('写し\n(計算しない)', 'copies\n(not computed)'), ha='left', va='center')
    F.label(a, 13.2, 11.5, T('計算する\n16 行', '16 computed\nrows'), ha='left', va='center')
    F.label(a, 13.2, 21.0, T('写し', 'copies'), ha='left', va='center')
    rows(b, M.SHIFT, T('(b) 同じ行を 7 行だけ南へ回した配置(s7)', '(b) The same rows rotated 7 rows south (s7)'))
    F.label(b, 10.6, 3.5, T('継ぎ目', 'seam'), ha='left', va='center')
    F.label(b, 10.6, 19.5, T('継ぎ目', 'seam'), ha='left', va='center')
    F.label(b, 10.6, 10.5, T('(a) の継ぎ目が\nここへ移る', 'the seam of (a)\nmoves here'), ha='left', va='center')

    # (c) 定常波: 初めの水面。写しの行を薄く塗る
    n, dy = M.WAVE_NU, 10.0
    y = (np.arange(-NW, n + NW) + 0.5) * dy
    for y0 in (-NW * dy, n * dy):
        F.rect(c, y0, -14, NW * dy, 28, '#eeece6')
    c.plot(y, 1000 * M.WAVE_A * np.sin(2 * math.pi * y / (n * dy)), color=F.WATER_LINE, lw=1.4)
    c.plot([0, n * dy], [0, 0], marker='o', ms=5, ls='none', color=F.WALL)
    F.label(c, 14, -11.8, T('継ぎ目 = 節', 'seam = node'), ha='left')
    F.label(c, -15, 11.6, T('写し', 'copies'), ha='center', fontsize=7)
    F.label(c, 415, 11.6, T('写し', 'copies'), ha='center', fontsize=7)
    c.set_ylim(-14, 14)
    c.set_xlim(-30, 430)
    panel(c, T('(c) wave: 初めの水位(水深 10 m)', '(c) wave: initial level (depth 10 m)'), T('南への距離 (m)', 'distance southward (m)'),
          T('水位 (mm)', 'level (mm)'))

    # (d) 一様な海岸の岸沖の断面
    x = (np.arange(M.STRIP_NX) + 0.5) * 5.0
    z = np.array([M.strip_z(i) for i in range(M.STRIP_NX)])
    F.section(d, x, z, eta=np.zeros(len(x)), zmin=-4.6)
    d.set_ylim(-4.6, 4.6)
    d.set_xlim(0, 200)
    F.arrow(d, (4, 1.6), (44, 1.6), T('波(1 m・7 秒。30 度の斜め)', 'waves (1 m, 7 s, oblique at 30 deg)'), text_xy=(62, 2.0))
    F.label(d, 150, 0.4, T('勾配 1/25', 'slope 1/25'), ha='left')
    d.set_title(T('(d) strip: 岸に沿って一様な海岸の断面', '(d) strip: section of the uniform coast'))
    d.set_xlabel(T('沖の辺からの距離 (m)', 'distance from the offshore side (m)'))
    d.set_ylabel(T('標高 (m)', 'elevation (m)'))
    F.save(fig, 'setup.svg')


# ---------------------------------------------------------------------
# 理論との比べ
# ---------------------------------------------------------------------
def theory():
    fig, (a, b) = F.figure(1, 2, width=11.0, height=3.7, gridspec_kw=dict(wspace=0.24))
    h0, v0, rn = 2.0, 1.5, 0.03
    t = np.linspace(0, 600, 61)
    a.plot(t, v0 / (1 + C.G * rn ** 2 * v0 * t / h0 ** (4 / 3)), color=F.THEORY, lw=1.4, label=T('厳密解', 'exact solution'))
    tk = np.arange(0, 11) * 60.0
    v = [C.bil('result_chan_s0/v%04d.bil' % k, 6)[NW][0] for k in range(11)]
    a.plot(tk, v, marker='o', ms=5, ls='none', color=F.SERIES[0], mec='white', mew=0.6, label=T('計算', 'computed'))
    a.set_ylim(0, 1.6)
    a.legend(loc='upper right')
    panel(a, T('(a) chan: 摩擦で減速する一様な流れ', '(a) chan: uniform flow slowed by friction'), T('時間 (s)', 'time (s)'),
          T('流速 (m/s)', 'velocity (m/s)'))

    s = np.array(C.wave_series('result_wave_s0'))
    om = 2 * math.pi / 400.0 * math.sqrt(C.G * 10.0)
    t = np.linspace(0, 81, 163)
    b.plot(t, np.cos(om * t), color=F.THEORY, lw=1.4, label=T('線形の長波の解', 'linear long-wave solution'))
    b.plot(s[::3, 0], s[::3, 1], marker='o', ms=4.5, ls='none', color=F.SERIES[0], mec='white', mew=0.6, label=T('計算', 'computed'))
    b.set_ylim(-1.15, 1.55)
    b.legend(loc='upper right', ncol=2)
    panel(b, T('(b) wave: 継ぎ目に節がある定常波', '(b) wave: standing wave with its node on the seam'), T('時間 (s)', 'time (s)'),
          T('sin(ky) の成分 / 初めの振幅', 'sin(ky) component / initial amplitude'))
    F.save(fig, 'result_theory.svg')


# ---------------------------------------------------------------------
# 行ずらしの試験
# ---------------------------------------------------------------------
def shifted():
    fig, axes = F.figure(2, 2, width=11.0, height=7.0, gridspec_kw=dict(wspace=0.08, hspace=0.3))
    items = (('hump', 2.0, lambda d: np.array(C.bil(d + '/H0001.bil', C.NX)), 'Blues', (0.0, 0.6), T('水深 (m)', 'depth (m)'),
              T('hump: 10 秒後の水深', 'hump: depth after 10 s')),
             ('coast', 5.0, lambda d: np.array(C.bil(d + '/Z0005.bil', C.NX)) - np.array(C.bil(d + '/Z0000.bil', C.NX)), 'RdBu', (-0.1, 0.1),
              T('地盤高の変化 (m)', 'bed change (m)'), T('coast: 300 秒後の地盤高の変化', 'coast: bed change after 300 s')))
    for r, (case, dx, read, cmap, lim, unit, title) in enumerate(items):
        for k, s in enumerate((0, M.SHIFT)):
            ax = axes[r][k]
            a = read('result_%s_s%d' % (case, s))
            im = ax.imshow(a, cmap=cmap, vmin=lim[0], vmax=lim[1], extent=(0, C.NX * dx, NY + 0.5, 0.5), aspect='auto', interpolation='nearest')
            for y in (NW + 0.5, NY - NW + 0.5):
                ax.axhline(y, color=F.WALL, lw=1.4)
            for y0, y1 in ((0.5, NW + 0.5), (NY - NW + 0.5, NY + 0.5)):
                ax.axhspan(y0, y1, facecolor='none', edgecolor=F.TEXT2, hatch='//', lw=0, alpha=0.35)
            ax.set_yticks([1, 4, 10, 16, 19, 22])
            ax.set_title(T('(%s) %s(s%d)', '(%s) %s (s%d)') % ('abcd'[2 * r + k], title, s))
            ax.set_xlabel(T('東への距離 (m)', 'distance eastward (m)'))
            if k == 0:
                ax.set_ylabel(T('格子の行(1 が北の端)', 'grid row (1 = north end)'))
            else:
                ax.tick_params(labelleft=False)
        cb = fig.colorbar(im, ax=axes[r].tolist(), pad=0.015, fraction=0.04)
        cb.set_label(unit)
        cb.outline.set_visible(False)
    F.save(fig, 'result_shift.webp')


# ---------------------------------------------------------------------
# 側方 Neumann との比べ
# ---------------------------------------------------------------------
def strip():
    nx, nu = M.STRIP_NX, M.STRIP_NU
    fig, (a, b) = F.figure(1, 2, width=11.0, height=3.7, gridspec_kw=dict(wspace=0.24))
    x = (np.arange(nx) + 0.5) * 5.0
    v = np.array(C.last('result_strip_s0', 'v', nx))
    n3 = np.array(C.last('result_strip_n3', 'v', nx))
    a.plot(x, -v[NW], color=F.SERIES[0], lw=1.8, label=T('周期(計算する 8 行がどれも同じ)', 'periodic (the 8 computed rows are identical)'))
    a.plot(x, -n3[NW + nu // 2], marker='o', ms=4, ls='none', color=F.SERIES[1], mec='white', mew=0.5,
           label=T('側方 Neumann(中ほどの行)', 'lateral Neumann (a middle row)'))
    a.set_xlim(0, 140)
    a.set_ylim(-0.05, 0.86)
    a.legend(loc='upper left')
    panel(a, T('(a) 600 秒後の沿岸流', '(a) Longshore current after 600 s'), T('沖の辺からの距離 (m)', 'distance from the offshore side (m)'),
          T('北向きの流速 (m/s)', 'northward velocity (m/s)'))

    j = np.arange(1, nu + 2 * NW + 1)
    dv = 100 * np.abs(n3 - v[NW]).max(axis=1) / np.abs(v[NW]).max()
    b.bar(j, dv, width=0.62, color=F.SERIES[1])
    b.set_xticks([1, 4, 7, 11, 14])
    b.set_ylim(0, 0.6)
    panel(b, T('(b) 側方 Neumann の計算と周期の計算の差', '(b) Lateral Neumann run against the periodic run'), T('格子の行(1 が北の端)', 'grid row (1 = north end)'),
          T('流速の差 / 最大の流速 (%)', 'velocity difference / peak (%)'))
    b.xaxis.grid(False)
    F.save(fig, 'result_strip.svg')


if __name__ == '__main__':
    setup()
    theory()
    shifted()
    strip()
