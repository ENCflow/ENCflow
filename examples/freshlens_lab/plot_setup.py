#!/usr/bin/env python3
"""examples/freshlens_lab の説明図(計算結果を使わない)。

  python3 plot_setup.py        → figs/mechanism.png・figs/setup.png(日本語)
  python3 plot_setup.py en     → en/figs/(英語)

  mechanism.png  淡水レンズのしくみと、ENCflow での表し方の模式図(データを使わない。縮尺は誇張)。
                 淡水レンズの 2 つの例題のうち、しくみの説明はこの図にまとめる(freshlens_island では繰り返さない)
  setup.png      水槽・センサ・採水点と計算の格子(gen_case.py の data/ と obs/ の観測の位置だけから描く)
"""
import csv
import os
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

EN = len(sys.argv) > 1 and sys.argv[1] == 'en'
matplotlib.rcParams['font.family'] = ['DejaVu Sans'] if EN else ['IPAGothic', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False
T = (lambda ja, en: en) if EN else (lambda ja, en: ja)
OUT = os.path.join('en', 'figs') if EN else 'figs'

C_FRESH, C_SALT = '#9ecae1', '#1f4e9c'      # plot_results.py と同じ
C_SAND = '#e8d9b5'                            # 水面より上の砂・石灰岩
C_BASE = '#b9a78c'                            # 不透水の底
C_WT = '#2c7fb8'
C_TXT = '0.15'
C_RAIN = '#5b9bd5'
H = 0.85                                      # 貯留槽の水位 (m)
W = 2.2                                       # 仕切板の間 (m)
COLX = {'A': 0.1, 'B': 0.2, 'C': 0.3, 'D': 0.5, 'E': 0.7, 'F': 0.9, 'G': 1.1}


def arrow(ax, x0, y0, x1, y1, color, lw=1.6, style='-|>', ms=10):
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle=style, color=color, lw=lw, shrinkA=0, shrinkB=0, mutation_scale=ms))


def clean(ax):
    ax.set_xticks([])
    ax.set_yticks([])


# ---------------------------------------------------------------------------------------------
def panel_utube(ax):
    """(a) Ghyben–Herzberg の釣り合い: U 字管の淡水の柱と塩水の柱"""
    # 塩水で満たした U 字管(左の腕は上に淡水が乗る)
    lw = 0.9
    xl, xr = 1.0, 4.0
    ybot, ytop = 0.0, 9.6
    sea = 6.0                     # 右の腕(海)の水面
    zint = 3.0                    # 左の腕の界面(海面から 3.0 下 = 40h)
    h = 6.0 + 0.075 * 3.0 / 0.075 * 0.0 + 0.6   # 左の水面(誇張: h = 0.6、40h = 3.0 は図の都合で 5 倍)
    for x in (xl, xr):
        ax.add_patch(plt.Rectangle((x, ybot + 1.2), lw, ytop - 1.2, fill=False, ec='0.3', lw=1.2))
    ax.add_patch(plt.Rectangle((xl, ybot), xr - xl + lw, 1.2, fill=False, ec='0.3', lw=1.2))
    ax.add_patch(plt.Rectangle((xl, ybot), xr - xl + lw, 1.2, color=C_SALT, lw=0))
    ax.add_patch(plt.Rectangle((xr, 1.2), lw, sea - 1.2, color=C_SALT, lw=0))
    ax.add_patch(plt.Rectangle((xl, 1.2), lw, zint - 1.2, color=C_SALT, lw=0))
    ax.add_patch(plt.Rectangle((xl, zint), lw, h - zint, color=C_FRESH, lw=0))
    ax.axhline(sea, xmin=0.05, xmax=0.95, color='0.45', lw=0.8, ls='--')
    ax.text(5.6, sea + 0.1, T('海面', 'sea level'), fontsize=8, va='bottom', color='0.3')
    # 寸法
    arrow(ax, 0.55, sea, 0.55, h, C_TXT, lw=0.9, style='<|-|>', ms=7)
    ax.text(0.45, (sea + h) / 2, 'h', fontsize=10, ha='right', va='center', style='italic')
    arrow(ax, 0.55, zint, 0.55, sea, C_TXT, lw=0.9, style='<|-|>', ms=7)
    ax.text(0.45, (zint + sea) / 2, T('40h', '40h'), fontsize=10, ha='right', va='center', style='italic')
    ax.text(xl + lw / 2, h + 0.25, T('淡水', 'fresh'), fontsize=8.5, ha='center', va='bottom')
    ax.text(xr + lw / 2, sea + 0.25 + 0.4, T('海水', 'seawater'), fontsize=8.5, ha='center', va='bottom')
    ax.text(5.6, 3.3, T('同じ深さの圧力が釣り合う:\nρf (h + 40h) = ρs · 40h\n→ ρs/ρf = 1.025 のとき 40h\n   (水槽の 3 % 食塩水では 50h)\n(図の h は 8 倍に誇張)',
                        'pressures balance at the same depth:\nρf (h + 40h) = ρs · 40h\n→ 40h for ρs/ρf = 1.025\n   (50h for the 3 % NaCl of the tank)\n(h is exaggerated 8× in the figure)'),
            fontsize=8, va='center', color=C_TXT)
    ax.set_xlim(0, 10.5)
    ax.set_ylim(-0.4, 10.2)
    clean(ax)
    ax.set_title(T('(a) 淡水は塩水に浮く(Ghyben–Herzberg の関係)', '(a) Fresh water floats on salt water (Ghyben–Herzberg)'),
                 loc='left', fontsize=10)


def panel_lens(ax):
    """(b) 雨が地下水面を持ち上げ、淡水は海へ流れ出し、その 40 倍の深さまで塩水を押し下げる"""
    x = np.linspace(-5, 5, 401)
    L = 4.2
    r = np.clip(1 - (x / L) ** 2, 0, None)
    eta = 0.55 * np.sqrt(r)
    zeta = -4.4 * np.sqrt(r)
    land = np.abs(x) <= L
    ax.fill_between(x, -6.0, -5.2, color=C_BASE, lw=0)
    ax.fill_between(x, -5.2, 1.4, where=land, color=C_SAND, lw=0)
    ax.fill_between(x, -5.2, 0.0, where=~land, color=C_SALT, lw=0, alpha=0.9)
    ax.fill_between(x, -5.2, np.where(land, zeta, 0), where=land, color=C_SALT, lw=0, alpha=0.9)
    ax.fill_between(x, np.where(land, zeta, 0), np.where(land, eta, 0), where=land, color=C_FRESH, lw=0)
    ax.plot(x[land], eta[land], color=C_WT, lw=1.2)
    ax.plot([-L, L], [1.4, 1.4], color='k', lw=0.8)
    for xr in (-2.5, -1.0, 0.5, 2.0):
        arrow(ax, xr, 2.5, xr, 1.5, C_RAIN, lw=1.0, ms=8)
    ax.text(2.6, 2.3, T('雨(涵養)', 'rain (recharge)'), fontsize=8, color=C_RAIN)
    # 流れの線(中央から海岸へ、下へ回り込んで海岸の近くで海へ)
    for s in (0.35, 0.65):
        for sgn in (-1, 1):
            xs = np.linspace(0.3, L * 0.98, 60) * sgn
            ys = (eta[np.searchsorted(x, xs)] if sgn > 0 else eta[np.searchsorted(x, xs)]) * (1 - s) + \
                np.interp(xs, x, zeta) * s * 0.85
            ax.plot(xs, ys, color=C_WT, lw=0.7, alpha=0.8)
            arrow(ax, xs[-8], ys[-8], xs[-2], ys[-2], C_WT, lw=0.7, ms=7)
    ax.text(0, -2.0, T('淡水は海岸へ流れ出す\n(定常では 雨 = 海への流出)', 'fresh water flows out to the coast\n(steady: rain = outflow to the sea)'),
            fontsize=8, ha='center', color=C_TXT)
    ax.text(0, -4.9, T('塩水(地下水面の高さの 40 倍の深さまで押し下げられる)', 'salt water (pushed down 40 times the height of the water table)'),
            fontsize=8, ha='center', color='w')
    arrow(ax, -0.2, 0.0, -0.2, 0.55, C_TXT, lw=0.8, style='<|-|>', ms=6)
    ax.text(-0.35, 0.27, 'h', fontsize=9, ha='right', va='center', style='italic')
    ax.axhline(0, color='0.45', lw=0.7, ls='--', xmin=0.0, xmax=0.08)
    ax.axhline(0, color='0.45', lw=0.7, ls='--', xmin=0.92, xmax=1.0)
    ax.text(-4.9, 0.15, T('海', 'sea'), fontsize=8, color='w')
    ax.set_xlim(-5, 5)
    ax.set_ylim(-6.0, 3.0)
    clean(ax)
    ax.set_title(T('(b) 雨が淡水レンズを作る(縦は横の 10 倍ほどに誇張)', '(b) Rain builds a freshwater lens (vertical exaggeration ~10×)'),
                 loc='left', fontsize=10)


def panel_cells(ax):
    """(c) ENCflow のセル: 淡水と塩水の 2 つの厚さ(鋭い界面)と、海のセル"""
    n = 7
    eta = [0.0, 0.55, 0.95, 1.15, 1.25, 1.3, 1.32]
    zeta = [0.0, -2.6, -4.0, -4.6, -4.95, -5.0, -5.0]
    base = -5.0
    for i in range(n):
        x0 = i * 1.0
        if i == 0:
            ax.add_patch(plt.Rectangle((x0, base), 1.0, 0.4 - base, color=C_SALT, alpha=0.9, lw=0))
            ax.text(x0 + 0.5, 1.3, T('海の\nセル\n(規定\n水頭)', 'sea\ncell\n(fixed\nhead)'), fontsize=7,
                    ha='center', va='center', color=C_TXT)
            continue
        ax.add_patch(plt.Rectangle((x0, base), 1.0, max(zeta[i], base) - base, color=C_SALT, alpha=0.9, lw=0))
        ax.add_patch(plt.Rectangle((x0, max(zeta[i], base)), 1.0, eta[i] - max(zeta[i], base), color=C_FRESH, lw=0))
        ax.add_patch(plt.Rectangle((x0, eta[i]), 1.0, 2.2 - eta[i], color=C_SAND, lw=0))
    for i in range(n + 1):
        ax.plot([i, i], [base, 2.2], color='0.35', lw=0.6)
    ax.plot([0, n], [base, base], color='k', lw=0.8)
    ax.fill_between([0, n], base - 0.7, base, color=C_BASE, lw=0)
    i = 3
    ax.annotate(T('地下水面 η', 'water table η'), xy=(i + 0.5, eta[i]), xytext=(i - 0.3, 2.8), fontsize=8,
                arrowprops=dict(arrowstyle='->', color=C_TXT, lw=0.7))
    ax.annotate(T('界面 ζ(鋭い境)', 'interface ζ (sharp)'), xy=(i + 0.5, zeta[i]), xytext=(i + 1.4, -2.2), fontsize=8,
                arrowprops=dict(arrowstyle='->', color=C_TXT, lw=0.7))
    ax.text(5.5, 0.0, T('淡水の厚さ', 'fresh\nthickness'), fontsize=7.5, ha='center', va='center')
    ax.text(5.5, -5.0 + 0.0 + 0.5, '', fontsize=7)
    arrow(ax, 4.6, -0.6, 2.4, -0.6, C_WT, lw=1.6)
    ax.text(3.5, -0.35, T('合計の流れ K·b·∇η', 'total flow K·b·∇η'), fontsize=7.5, ha='center', color=C_WT)
    arrow(ax, 2.9, -4.5, 1.15, -4.5, '#e8f1fb', lw=1.4)
    ax.text(3.05, -3.75, T('塩水 zone の流れ\n(浮力の項を含む)', 'salt-zone flow\n(with the buoyancy term)'), fontsize=7.5, ha='left', va='center', color=C_TXT)
    ax.text(n + 0.15, 1.0, T('各セルの未知数は\n2 つの厚さだけ\n(Hg と Hgs)。\n層の中の水平流は\n一様(Dupuit 近似)',
                             'unknowns of a cell:\nonly two thicknesses\n(Hg and Hgs);\nhorizontal flow\nuniform in a layer\n(Dupuit)'),
            fontsize=7.5, va='center', color=C_TXT)
    ax.set_xlim(-0.2, n + 2.6)
    ax.set_ylim(base - 0.8, 3.4)
    clean(ax)
    ax.set_title(T('(c) ENCflow のセル(淡塩2層)', '(c) ENCflow cells (fresh and salt water layers)'), loc='left', fontsize=10)


def panel_tank(ax):
    """(d) 水槽の実験: 雨の淡水の前線が下がり、塩水は仕切板の下部から貯留槽へ押し出される"""
    ax.add_patch(plt.Rectangle((-1.3, 0), 0.25, 1.05, color='0.75', lw=0))
    ax.add_patch(plt.Rectangle((1.05, 0), 0.25, 1.05, color='0.75', lw=0))
    ax.add_patch(plt.Rectangle((-1.3, 0), 0.25, H, color=C_SALT, alpha=0.9, lw=0))
    ax.add_patch(plt.Rectangle((1.05, 0), 0.25, H, color=C_SALT, alpha=0.9, lw=0))
    ax.add_patch(plt.Rectangle((-1.05, 0), 2.1, 1.05, color=C_SAND, lw=0))
    x = np.linspace(-1.05, 1.05, 200)
    for depth, a in ((0.72, 0.55), (0.55, 0.8), (0.42, 1.0)):
        front = depth - 0.05 * np.cos(np.pi * x / 2.1)
        ax.plot(x, front, color=C_WT, lw=0.9, alpha=a, ls='--')
    ax.fill_between(x, 0, 0.42 - 0.05 * np.cos(np.pi * x / 2.1), color=C_SALT, alpha=0.9, lw=0)
    ax.fill_between(x, 0.42 - 0.05 * np.cos(np.pi * x / 2.1), H + 0.02, color=C_FRESH, lw=0)
    for xr in np.linspace(-0.8, 0.8, 5):
        arrow(ax, xr, 1.22, xr, 1.07, C_RAIN, lw=1.0, ms=7)
    ax.text(0.0, 1.25, T('雨 68 mm/h を 4.5 時間', 'rain 68 mm/h for 4.5 h'), fontsize=8, ha='center', va='bottom', color=C_RAIN)
    for sgn in (-1, 1):
        arrow(ax, sgn * 0.85, 0.12, sgn * 1.15, 0.12, '#e8f1fb', lw=1.3, ms=7)
        arrow(ax, sgn * 0.9, 0.78, sgn * 1.15, 0.84, C_WT, lw=1.0, ms=7)
    ax.text(0.0, 0.62, T('淡水の前線は時間とともに下がる(破線)', 'the fresh front descends with time (dashed)'),
            fontsize=7.5, ha='center', color=C_TXT)
    ax.text(0.0, 0.17, T('塩水は仕切板の下部から押し出される', 'salt water is pushed out below the partitions'),
            fontsize=7.5, ha='center', color='w')
    ax.text(-1.175, 0.95, T('貯留槽\n水位 0.85 m', 'reservoir\nlevel 0.85 m'), fontsize=7, ha='center', va='bottom')
    ax.text(1.175, 0.95, T('貯留槽', 'reservoir'), fontsize=7, ha='center', va='bottom')
    ax.set_xlim(-1.4, 1.4)
    ax.set_ylim(-0.05, 1.45)
    clean(ax)
    ax.set_title(T('(d) この例題の水槽で起きること(石田ら 2016)', '(d) What happens in the tank of this example (Ishida et al. 2016)'),
                 loc='left', fontsize=10)


def mechanism():
    fig = plt.figure(figsize=(13.0, 9.6))
    gs = fig.add_gridspec(2, 2, width_ratios=[0.85, 1.15], hspace=0.2, wspace=0.08, top=0.95)
    panel_utube(fig.add_subplot(gs[0, 0]))
    panel_lens(fig.add_subplot(gs[0, 1]))
    panel_cells(fig.add_subplot(gs[1, 0]))
    panel_tank(fig.add_subplot(gs[1, 1]))
    handles = [plt.Rectangle((0, 0), 1, 1, color=c, alpha=a) for c, a in
               ((C_FRESH, 1.0), (C_SALT, 0.9), (C_SAND, 1.0), (C_BASE, 1.0))]
    labels = [T('淡水', 'fresh water'), T('塩水', 'salt water'), T('水面より上の砂・石灰岩', 'sand or limestone above the water table'),
              T('不透水の底', 'impermeable base')]
    fig.legend(handles, labels, loc='upper center', ncol=4, fontsize=9, frameon=False, bbox_to_anchor=(0.5, 0.995))
    fig.savefig(os.path.join(OUT, 'mechanism.png'), dpi=110, bbox_inches='tight')
    plt.close(fig)


# ---------------------------------------------------------------------------------------------
def setup():
    rows4 = [r for r in csv.reader(open('obs/table4_resistance.csv', encoding='utf-8')) if r and not r[0].startswith('#')]
    heights = [float(r[0]) for r in rows4[1:]]
    rows2 = [r for r in csv.reader(open('obs/table2_ec.csv', encoding='utf-8')) if r and not r[0].startswith('#')]
    samp = [(r[0], float(r[1]), float(r[2])) for r in rows2[1:]]
    sw = np.loadtxt(os.path.join('data', 'sw_tank.txt'))

    fig = plt.figure(figsize=(13.0, 5.4))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.75, 1], wspace=0.15)
    ax = fig.add_subplot(gs[0, 0])
    ax.add_patch(plt.Rectangle((-0.12, 0), 0.12, 1.05, color='0.8', lw=0))
    ax.add_patch(plt.Rectangle((W, 0), 0.12, 1.05, color='0.8', lw=0))
    ax.add_patch(plt.Rectangle((-0.12, 0), 0.12, H, color=C_SALT, alpha=0.9, lw=0))
    ax.add_patch(plt.Rectangle((W, 0), 0.12, H, color=C_SALT, alpha=0.9, lw=0))
    ax.add_patch(plt.Rectangle((0, 0), W, 1.05, color=C_SAND, lw=0))
    ax.add_patch(plt.Rectangle((0, 0), W, H, color=C_SALT, alpha=0.35, lw=0))
    ax.axhline(H, color='0.3', lw=0.8, ls='--')
    ax.text(W + 0.13, H + 0.02, T('貯留槽の\n水位 0.85 m', 'reservoir\nlevel 0.85 m'), fontsize=7.5, va='bottom')
    for c, xc in COLX.items():
        ax.plot([xc] * len(heights), heights, 'o', ms=2.6, color=C_TXT)
        ax.text(xc, 1.08, c, fontsize=9, ha='center', va='bottom', weight='bold')
    ax.plot([], [], 'o', ms=3, color=C_TXT, label=T('抵抗値センサ(Table 4。列 A〜G、G が中心)', 'resistance sensors (Table 4; columns A–G, G at the centre)'))
    for name, xs, ys in samp:
        ax.plot(xs, ys, 's', ms=5, mfc='w', mec='#c0392b', mew=1.2)
    ax.plot([], [], 's', ms=5, mfc='w', mec='#c0392b', mew=1.2, label=T('採水点(Table 2)', 'sampling points (Table 2)'))
    ax.axvline(W / 2, color='0.4', lw=0.8, ls=':')
    ax.text(W / 2 + 0.02, 1.0, T('中心(左右対称)', 'centre (symmetric)'), fontsize=8, color='0.3')
    ax.text(0.02, 0.95, T('仕切板', 'partition'), fontsize=8, rotation=90, va='top')
    ax.text(W - 0.05, 0.95, T('仕切板', 'partition'), fontsize=8, rotation=90, va='top', ha='right')
    ax.text(1.65, 0.45, T('豊浦砂(K = 1.7×10⁻⁴ m/s)。\n初めは 0.85 m まで塩水\n(濃度 3 %)', 'Toyoura sand (K = 1.7×10⁻⁴ m/s);\nsalt water (3 %) up to\n0.85 m at first'),
            fontsize=8.5, ha='center', color=C_TXT)
    for xr in np.linspace(0.3, 1.9, 6):
        arrow(ax, xr, 1.42, xr, 1.3, C_RAIN, lw=1.0, ms=7)
    ax.text(W / 2, 1.45, T('雨 68 mm/h を 4.5 時間(定常の計算は 6.8 mm/h を 600 時間)',
                         'rain 68 mm/h for 4.5 h (the steady run: 6.8 mm/h for 600 h)'), fontsize=8.5, ha='center',
            va='bottom', color=C_RAIN)
    ax.set_xlim(-0.15, W + 0.42)
    ax.set_ylim(0, 1.58)
    ax.set_xlabel(T('仕切板からの距離 (m)', 'distance from the partition (m)'))
    ax.set_ylabel(T('底からの高さ (m)', 'height above the bottom (m)'))
    ax.legend(fontsize=8, loc='lower right', facecolor='white', framealpha=0.9, edgecolor='none')
    ax.set_title(T('(a) 模擬帯水層(幅 2.2 m・奥行き 0.8 m・高さ 1.05 m)', '(a) Model aquifer (width 2.2 m, depth 0.8 m, height 1.05 m)'),
                 loc='left', fontsize=10)

    ax = fig.add_subplot(gs[0, 1])
    ny, nx = sw.shape
    img = np.where(sw > 0, 0, 1).astype(float)
    from matplotlib.colors import ListedColormap
    ax.imshow(img, cmap=ListedColormap([C_SALT, C_FRESH]), vmin=0, vmax=1, aspect='equal',
              extent=[0, nx * 0.05, ny * 0.05, 0])
    for i in (0, 1, nx - 2, nx - 1):
        ax.add_patch(plt.Rectangle((i * 0.05, 0.05), 0.05, (ny - 2) * 0.05, fill=False, hatch='///', ec='0.35', lw=0))
    ax.set_xlabel(T('奥行き (m。列 16)', 'depth of the tank (m; 16 columns)'))
    ax.set_ylabel(T('水槽の幅方向 (m。行 45、両端の行が貯留槽)', 'across the tank (m; 45 rows, end rows = reservoirs)'))
    ax.set_title(T('(b) 計算の格子(Δx = 0.05 m。平面の帯)', '(b) Computational grid (Δx = 0.05 m; a plan strip)'), loc='left', fontsize=10)
    ax.text(nx * 0.05 / 2, ny * 0.05 / 2, T('斜線: 列平均から除く\n角の列', 'hatched: corner columns\nleft out of the\ncolumn mean'),
            fontsize=8, ha='center', va='center', color=C_TXT,
            bbox=dict(facecolor='white', edgecolor='none', alpha=0.85))
    fig.savefig(os.path.join(OUT, 'setup.png'), dpi=110, bbox_inches='tight')
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)
    mechanism()
    setup()


if __name__ == '__main__':
    main()
