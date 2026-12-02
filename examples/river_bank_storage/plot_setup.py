#!/usr/bin/env python3
"""examples/river_bank_storage の模式図と設定の図(計算結果を使わない)。

  python3 plot_setup.py        → figs/mechanism.png・figs/setup.png(日本語)
  python3 plot_setup.py en     → en/figs/(英語)

mechanism.png は実際の河岸貯留の模式図(縮尺は誇張)、setup.png は gen_case.py が書く data/ だけから描く。
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, FancyArrowPatch

EN = len(sys.argv) > 1 and sys.argv[1] == 'en'
matplotlib.rcParams['font.family'] = ['DejaVu Sans'] if EN else ['IPAGothic', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False
T = (lambda ja, en: en) if EN else (lambda ja, en: ja)
OUT = os.path.join('en', 'figs') if EN else 'figs'

C_GROUND = '#c8b48c'     # 地盤(不飽和)
C_AQ = '#e9dfc7'         # 帯水層の飽和帯(地下水)
C_RIVER = '#257de0'      # 川の水
C_RIVERGW = '#9cc3f0'    # 河岸に入った川の水
C_WT = '#1b3f8b'         # 地下水位
C_ARROW = '#d4580f'      # 流れ
C_TEXT = '0.15'


def panel(ax, stage, wt, rw_x, arrows, title, well=None):
    """模式の断面: x = 0〜1 が河道(河岸は x = 1 の鉛直な面)、河岸は右。帯水層の底は y = 0、河床は y = 2.2、
    地表は y = 6。stage: 河道の水位、wt(x): 地下水位、rw_x: 川の水が河岸に届く距離"""
    bed, top = 2.2, 6.0
    x = np.linspace(1.0, 10.0, 400)
    ax.add_patch(Polygon([[0, 0], [10, 0], [10, top], [1.0, top], [1.0, bed], [0, bed]], closed=True,
                         fc=C_GROUND, ec='none'))
    y = wt(x)
    ax.fill_between(x, 0, y, color=C_AQ, lw=0)
    ax.fill_between([0, 1.0], [0, 0], [bed, bed], color=C_AQ, lw=0)
    if rw_x > 0:
        xs = x[x <= 1.0 + rw_x]
        ax.fill_between(xs, 0, wt(xs), color=C_RIVERGW, lw=0)
    ax.add_patch(Polygon([[0, bed], [1.0, bed], [1.0, stage], [0, stage]], closed=True, fc=C_RIVER, ec='none',
                         alpha=0.9))
    ax.plot(x, y, color=C_WT, lw=1.6)
    ax.plot([0, 10], [0, 0], color='0.3', lw=1.0)
    for (x0, y0, x1, y1) in arrows:
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle='-|>', mutation_scale=12, color=C_ARROW, lw=1.6))
    if well is not None:
        ax.plot([well, well], [0.6, top + 0.5], color='0.25', lw=2.2)
        ax.text(well, top + 0.6, T('井戸', 'well'), ha='center', va='bottom', fontsize=8, color=C_TEXT)
    ax.text(0.5, top + 0.25, T('川', 'river'), ha='center', fontsize=8, color=C_RIVER)
    ax.set_xlim(0, 10)
    ax.set_ylim(-0.3, 7.4)
    ax.set_axis_off()
    ax.set_title(title, fontsize=9.5, loc='left')


def mechanism():
    fig, axs = plt.subplots(2, 2, figsize=(10.5, 6.6))
    base = 2.8
    panel(axs[0, 0], base, lambda x: np.full_like(x, base), 0.0, [],
          T('(a) 平水: 地下水位は川の水位とそろう', '(a) normal stage: the water table matches the river'))
    panel(axs[0, 1], 5.0, lambda x: base + 2.2 * np.exp(-(x - 1.0) / 1.6), 0.9,
          [(1.15, 4.0, 2.4, 3.7), (1.15, 1.6, 2.4, 1.6)],
          T('(b) 洪水の水位: 川の水が河岸へ入る\n(地下水位の上昇は遠くまで、川の水は河岸の近くだけ)',
            '(b) flood stage: river water enters the bank\n(the water-table rise reaches far, river water stays near)'))
    panel(axs[1, 0], base, lambda x: base + 1.1 * np.exp(-((x - 3.2) / 2.4) ** 2) * (1.0 - np.exp(-(x - 1.0) / 0.5)), 0.7,
          [(2.7, 3.4, 1.3, 3.0), (4.4, 3.6, 6.2, 3.3)],
          T('(c) 水位が下がった後: 河岸の水は川へ戻り、\n地下水位の山は遠くへ広がる(戻りは遅い)',
            '(c) after the flood: bank water returns to the river,\nand the mound of the water table spreads away (slowly)'))
    panel(axs[1, 1], base, lambda x: base + (0.9 * np.exp(-((x - 3.6) / 2.4) ** 2) - 0.8 * np.exp(-((x - 2.4) / 0.6) ** 2))
          * (1.0 - np.exp(-(x - 1.0) / 0.5)),
          0.7, [(1.25, 2.4, 2.1, 2.2), (3.5, 3.2, 2.7, 2.6)],
          T('(d) 河岸の井戸: 戻る水と、川から\n引き込まれる水を汲む', '(d) a bank well: it pumps returning water and\nwater drawn in from the river'),
          well=2.4)
    fig.tight_layout()
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(os.path.join(OUT, 'mechanism.png'), dpi=110)
    plt.close(fig)


def read_col(path):
    return np.loadtxt(path).reshape(-1)


def setup():
    fig, axs = plt.subplots(1, 2, figsize=(10.5, 3.8), gridspec_kw={'width_ratios': [1.3, 1.0]})
    ax = axs[0]
    z = read_col('data/z_wide.txt')
    sd = read_col('data/sd_wide.txt')
    dy = 5.0
    x = np.arange(len(z)) * dy
    n = 61                                   # 0〜300 m
    xe = np.concatenate([[x[0] - dy / 2], (x[:n] + dy / 2)])
    zs = np.repeat(z[:n], 2)
    bs = np.repeat(z[:n] - sd[:n], 2)
    xs = np.repeat(xe, 2)[1:-1]
    ax.fill_between(xs, bs, zs, color=C_GROUND, lw=0, label=T('土層(帯水層を含む)', 'soil layer (with the aquifer)'))
    ax.fill_between(xs, bs, np.minimum(zs, 20.0), color=C_AQ, lw=0, label=T('初めの地下水(水位 20 m)', 'initial groundwater (20 m)'))
    ax.fill_between([-dy / 2, dy / 2], [19.0, 19.0], [20.0, 20.0], color=C_RIVER, lw=0, label=T('河道(平水 20 m)', 'river (normal 20 m)'))
    ax.axhline(23.0, color=C_RIVER, ls='--', lw=1.0)
    ax.text(150, 23.25, T('洪水のピークの水位 23 m', 'flood peak stage 23 m'), color=C_RIVER, fontsize=8)
    ax.axvline(200.0 + dy / 2, color='0.3', lw=1.2, ls=':')
    ax.text(196, 7.5, T('狭い谷の谷壁(200 m)', 'wall of the narrow valley (200 m)'), fontsize=8, rotation=90, va='bottom',
            ha='right')
    ax.plot([30, 30], [2, 26], color='0.25', lw=2.0)
    ax.text(32, 25.5, T('井戸の列(30 m)', 'row of wells (30 m)'), fontsize=8)
    ax.annotate(T('広い谷は 3000 m まで', 'the wide valley continues to 3000 m'), xy=(300, 12), xytext=(205, 14),
                fontsize=8, arrowprops=dict(arrowstyle='->', color='0.3'))
    ax.set_xlim(-10, 300)
    ax.set_ylim(-2, 27)
    ax.set_xlabel(T('河道のセルの中心からの距離 (m)', 'distance from the centre of the channel cell (m)'))
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ax.legend(fontsize=7.5, loc='lower right')
    ax.set_title(T('(a) 断面(Δy = 5 m、1 列)', '(a) cross section (Δy = 5 m, one column)'), fontsize=10, loc='left')

    ax = axs[1]
    for tag, col, lab in (('1d', '#257de0', T('1 日の洪水', 'one-day flood')),
                          ('30d', '#f47230', T('30 日の高い水位', '30-day high stage'))):
        d = np.loadtxt(f'data/stage_{tag}.txt')
        ax.plot(d[:, 0] / 1440.0, d[:, 1], color=col, lw=1.6, label=lab)
    ax.axvspan(40, 130, color='0.85', lw=0, label=T('揚水(gravel_30d_pump 等)', 'pumping (gravel_30d_pump etc.)'))
    ax.set_xlim(0, 130)
    ax.set_ylim(19.5, 23.5)
    ax.set_xlabel(T('時刻 (日)', 'time (days)'))
    ax.set_ylabel(T('河道の水位 (m)', 'river stage (m)'))
    ax.legend(fontsize=8, loc='upper right')
    ax.set_title(T('(b) 河道の水位(10 日目から)と揚水の期間', '(b) river stage (from day 10) and pumping period'),
                 fontsize=10, loc='left')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'setup.png'), dpi=110)
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)
    mechanism()
    setup()
    print(f'plot_setup: wrote {OUT}/mechanism.png, {OUT}/setup.png')


if __name__ == '__main__':
    main()
