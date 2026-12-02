#!/usr/bin/env python3
"""examples/tidal_aquifer の説明図(計算結果を使わない)。

  python3 plot_setup.py        → figs/mechanism.png・figs/setup.png(日本語)
  python3 plot_setup.py en     → en/figs/(英語)

  mechanism.png  実際の沿岸帯水層と地下ダムの模式図(データを使わない。縮尺は誇張)
  setup.png      計算の設定(gen_case.py が書く data/ の入力だけから描く。make の後に使える)
"""
import math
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

# plot_results.py と同じ色
C_FRESH, C_SALT, C_WALL = '#9ecae1', '#1f4e9c', '0.35'
C_DRY = '#e8d9b5'            # 地下水面より上の石灰岩
C_MUD = '#b9a78c'            # 泥岩(不透水の基盤)
C_WT = '#2c7fb8'             # 地下水面・振動
C_TXT = '0.15'

# gen_case.py と同じ値
DX, NSEA = 20.0, 2
GROUND, BASE, CREST = 5.0, -15.0, 1.0
TM2 = 12.42 * 3600.0


def arrow(ax, x0, y0, x1, y1, color, lw=1.6, style='-|>'):
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle=style, color=color, lw=lw, shrinkA=0, shrinkB=0))


def hydrograph(ax, xc, yc, amp, lag, color=C_WT, w=0.9, h=1.4, label=None):
    """井戸の上に小さな水位の時間変化(2 周期)を描く。amp は 0〜1、lag は位相の遅れ (rad)"""
    t = np.linspace(0.0, 4.0 * math.pi, 120)
    ax.plot([xc - w / 2, xc + w / 2], [yc, yc], color='0.6', lw=0.5)
    ax.plot(xc - w / 2 + w * t / t[-1], yc + 0.5 * h * amp * np.sin(t - lag), color=color, lw=1.3)
    if label:
        ax.text(xc, yc + 0.5 * h + 0.25, label, fontsize=7.5, ha='center', va='bottom', color=C_TXT)


def ground_and_base(ax, x, ground, base):
    ax.fill_between(x, base - 2.2, base, color=C_MUD, hatch='..', edgecolor='0.55', lw=0)
    ax.fill_between(x, base, ground, color=C_DRY)
    ax.plot(x, ground, color='k', lw=1.0)
    ax.plot(x, np.full_like(x, base), color='k', lw=0.6)


# ---------------------------------------------------------------------------------------------
def panel_natural(ax):
    """(a) 止水壁のない沿岸帯水層: 潮汐が内陸へ減りながら遅れて伝わる"""
    xs, x1 = 2.0, 12.0                         # 海岸の位置、右端(模式の距離)
    x = np.linspace(xs, x1, 400)
    ground = np.full_like(x, 3.0)
    base = np.full_like(x, -9.0)
    ground_and_base(ax, x, ground, base)
    # 海(潮位の幅)
    ax.fill_between([0, xs], -11.2, 0.0, color=C_SALT, alpha=0.9)
    ax.fill_between([0, xs], 0.0, 0.8, color=C_SALT, alpha=0.35)
    ax.fill_between([0, xs], -0.8, 0.0, color=C_SALT, alpha=0.9)
    arrow(ax, 1.0, -0.8, 1.0, 0.8, 'w', lw=1.2, style='<|-|>')
    ax.text(1.0, 1.0, T('満潮', 'high tide'), fontsize=8, ha='center', va='bottom')
    ax.text(1.0, -2.0, T('干潮', 'low tide'), fontsize=8, ha='center', va='top', color='w')
    # 地下水面(平均)と振動の幅(内陸ほど小さい)
    k = 0.55
    mean = 0.15 + 0.12 * (x - xs)
    env = 0.8 * np.exp(-k * (x - xs))
    zeta = np.maximum(-9.0, -mean / 0.025 * 0.0 - 1.4 - 2.4 * (x - xs) ** 0.8)
    ax.fill_between(x, np.maximum(zeta, base), mean, color=C_FRESH)
    ax.fill_between(x, base, np.maximum(zeta, base), color=C_SALT, alpha=0.9)
    ax.fill_between(x, mean - env, mean + env, color=C_WT, alpha=0.35, lw=0)
    ax.plot(x, mean + env, color=C_WT, lw=0.8, ls='--')
    ax.plot(x, mean - env, color=C_WT, lw=0.8, ls='--')
    ax.plot(x, mean, color=C_WT, lw=1.2)
    # 井戸と水位の時間変化
    for xw, lab in ((3.0, T('海岸の近く', 'near the coast')), (5.5, T('内陸', 'inland')),
                    (8.5, T('さらに内陸', 'farther inland'))):
        ax.plot([xw, xw], [mean[np.argmin(abs(x - xw))] - 2.5, 3.6], color='0.25', lw=2.0)
        a = math.exp(-k * (xw - xs))
        hydrograph(ax, xw, 5.3, a, k * (xw - xs) * 1.1, label=lab)
    ax.text(10.6, 5.3, T('井戸の水位\n(2 周期)', 'well level\n(2 cycles)'), fontsize=7.5, ha='center',
            va='center', color=C_TXT)
    ax.text(5.8, -2.9, T('地下水面の上下の幅(破線)は内陸ほど狭く、ピークは遅れる',
                         'the range of the water table (dashed) narrows inland and the peaks come later'),
            fontsize=8, color=C_WT)
    ax.text(3.3, -7.6, T('塩水くさび', 'saltwater wedge'), fontsize=8, color='w')
    ax.text(9.0, -5.2, T('淡水(雨の涵養)', 'fresh water (recharge)'), fontsize=8, color=C_TXT)
    ax.text(9.0, 2.0, T('琉球石灰岩(帯水層)', 'Ryukyu limestone (aquifer)'), fontsize=8, color=C_TXT)
    ax.text(9.0, -10.7, T('泥岩(不透水)', 'mudstone (impermeable)'), fontsize=8, color=C_TXT)
    for xr in (6.5, 8.0, 9.5):
        arrow(ax, xr, 4.4, xr, 3.2, '#5b9bd5', lw=1.0)
    ax.text(9.65, 4.0, T('雨', 'rain'), fontsize=8, color='#5b9bd5', va='center')
    ax.set_xlim(0, 12)
    ax.set_ylim(-11.2, 7.2)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(T('(a) 沿岸帯水層の潮汐応答', '(a) Tidal response of a coastal aquifer'), loc='left', fontsize=10)


def panel_dam(ax):
    """(b) 地下ダム(塩水浸入阻止型): 止水壁、越流、残った塩水、壁を挟む井戸"""
    xs, xw, x1 = 2.0, 5.0, 12.0
    x = np.linspace(xs, x1, 500)
    ground = np.full_like(x, 3.0)
    base = np.full_like(x, -9.0)
    ground_and_base(ax, x, ground, base)
    crest = 0.4
    ax.fill_between([0, xs], -11.2, 0.0, color=C_SALT, alpha=0.9)
    ax.fill_between([0, xs], 0.0, 0.8, color=C_SALT, alpha=0.35)
    ax.fill_between([0, xs], -0.8, 0.0, color=C_SALT, alpha=0.9)
    arrow(ax, 1.0, -0.8, 1.0, 0.8, 'w', lw=1.2, style='<|-|>')
    ax.text(1.0, 1.0, T('潮汐', 'tide'), fontsize=8, ha='center', va='bottom')
    sea = x < xw
    land = x > xw + 0.25
    # 海側: 低い地下水面と、壁で止まった塩水くさび
    mean_s = 0.1 + 0.05 * (x - xs)
    zeta_s = np.maximum(-9.0, -1.4 - 2.2 * (x - xs) ** 0.8)
    ax.fill_between(x, np.maximum(zeta_s, base), mean_s, where=sea, color=C_FRESH)
    ax.fill_between(x, base, np.maximum(zeta_s, base), where=sea, color=C_SALT, alpha=0.9)
    env = 0.7 * np.exp(-0.45 * (x - xs))
    ax.fill_between(x, mean_s - env, mean_s + env, where=sea, color=C_WT, alpha=0.25, lw=0)
    # 内陸側: 天端より高い貯留域の地下水面と、残った塩水(壁に近いほど上面が高い)
    mean_l = crest + 0.35 + 0.08 * (x - xw)
    zeta_l = np.minimum(crest, -1.2 - 1.6 * np.clip(x - xw - 0.25, 0.0, None) ** 0.7)
    zeta_l = np.where(x - xw - 0.25 < 0.05, crest, zeta_l)
    ax.fill_between(x, np.maximum(zeta_l, base), mean_l, where=land, color=C_FRESH)
    ax.fill_between(x, base, np.maximum(zeta_l, base), where=land, color=C_SALT, alpha=0.9)
    ax.plot(x[sea], mean_s[sea], color=C_WT, lw=1.2)
    ax.plot(x[land], mean_l[land], color=C_WT, lw=1.2)
    # 止水壁(泥岩まで)
    ax.add_patch(plt.Rectangle((xw, -10.4), 0.25, crest + 10.4, color=C_WALL, zorder=3))
    ax.plot([xw - 0.3, xw + 0.55], [crest, crest], color='k', lw=0.6, ls='--')
    ax.text(xw + 0.12, -10.9, T('止水壁(泥岩まで)', 'cutoff wall (into the mudstone)'), fontsize=8, ha='center',
            va='top')
    ax.text(xw - 0.8, crest - 0.55, T('天端', 'crest'), fontsize=7.5, ha='right', va='top')
    arrow(ax, xw + 0.7, mean_l[np.argmin(abs(x - xw - 0.7))] + 0.05, xw - 0.35, crest + 0.15, C_WT, lw=1.6)
    ax.text(xw + 0.75, 1.5, T('越流(雨季)', 'overflow (wet season)'), fontsize=8, color=C_WT)
    arrow(ax, xw + 1.6, -4.6, xw + 0.4, crest - 0.3, '#e8f1fb', lw=1.4)
    ax.text(xw + 1.7, -6.2, T('残った塩水: 壁に近いほど上面が高く、\n天端より上に押し上げられた分は越える',
                             'residual salt: its top rises toward the wall,\nand the part pushed above the crest spills over'),
            fontsize=7.5, color='w')
    ax.text(3.0, -8.2, T('海の塩水', 'seawater'), fontsize=8, color='w')
    ax.text(7.4, -0.8, T('貯留域(淡水)', 'reservoir (fresh water)'), fontsize=8, color=C_TXT)
    # 井戸: 海側は振動、内陸側はほとんど振動しない。揚水井
    for xw2, a, lab in ((xw - 0.7, 0.55, T('海側の井戸', 'seaward well')), (xw + 0.95, 0.03, T('内陸側の井戸', 'inland well'))):
        ax.plot([xw2, xw2], [-1.5, 3.6], color='0.25', lw=2.0)
        hydrograph(ax, xw2, 5.3, a, 0.8, label=lab)
    xp = 10.2
    ax.plot([xp, xp], [-3.0, 3.6], color='0.25', lw=2.0)
    arrow(ax, xp, 3.6, xp, 5.2, '#d95f02', lw=1.8)
    ax.text(xp + 0.15, 4.6, T('揚水(乾季)', 'pumping (dry season)'), fontsize=8, color='#d95f02')
    ax.set_xlim(0, 12)
    ax.set_ylim(-11.2, 7.2)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(T('(b) 地下ダム(塩水浸入阻止型。天端が地下水面の近く)', '(b) Subsurface dam (saltwater-intrusion barrier; crest near the water table)'),
                 loc='left', fontsize=10)


def panel_monitor(ax, case):
    """(c)(d)(e) 止水壁を挟む井戸の潮汐応答の 3 つの状態(小さな断面と、2 本の井戸の水位)"""
    x = np.linspace(0, 6, 300)
    ground = np.full_like(x, 3.0)
    base = np.full_like(x, -6.0)
    ground_and_base(ax, x, ground, base)
    xw, crest = 2.9, 0.0
    lvl_s = -0.3
    lvl_l = 0.5 if case == 'overflow' else -0.6
    ax.fill_between(x, base, lvl_s, where=x < xw, color=C_FRESH)
    ax.fill_between(x, base, lvl_l, where=x > xw + 0.2, color=C_FRESH)
    ax.fill_between(x, base, -3.5 - 0.4 * x, where=x < xw, color=C_SALT, alpha=0.9)
    if case == 'gap':
        ax.add_patch(plt.Rectangle((xw, -6.0), 0.2, crest + 6.0, facecolor='#c9c9c9', zorder=3, hatch='////',
                                   edgecolor='0.35', lw=0))
        ax.text(xw + 0.1, -7.0, T('欠けた所', 'gap'), fontsize=7.5, ha='center')
        lvl_l = lvl_s
    else:
        ax.add_patch(plt.Rectangle((xw, -6.0), 0.2, crest + 6.0, color=C_WALL, zorder=3))
    if case == 'overflow':
        arrow(ax, xw + 0.9, 0.55, xw - 0.4, -0.15, C_WT, lw=1.4)
    for xx in (xw - 0.8, xw + 1.0):
        ax.plot([xx, xx], [-2.5, 3.5], color='0.25', lw=1.6)
    amp_l = {'quiet': 0.0, 'overflow': 0.12, 'gap': 0.45}[case]
    hydrograph(ax, xw - 0.8, 5.0, 0.6, 0.6, w=1.3, h=1.6, label=T('海側', 'seaward'))
    hydrograph(ax, xw + 1.0, 5.0, amp_l, 0.9, w=1.3, h=1.6, label=T('内陸側', 'inland'))
    title, note = {
        'quiet': (T('(c) 越流していない・健全な壁', '(c) No overflow, intact wall'),
                  T('内陸側はほとんど振動しない\n(壁の透水性に応じた小さな振幅)', 'the inland well hardly oscillates\n(small amplitude set by the wall permeability)')),
        'overflow': (T('(d) 越流している期間', '(d) During overflow'),
                     T('天端を越える水の層を通って\n小さな振動が伝わる', 'a small oscillation passes through\nthe layer of water over the crest')),
        'gap': (T('(e) 壁の一部が欠けた・損傷した', '(e) Gap or damage in the wall'),
                T('欠けた所の近くでは\n内陸側も大きく振動する', 'near the gap the inland well\nalso oscillates strongly')),
    }[case]
    ax.text(3.0, -8.3, note, fontsize=7.5, ha='center', va='top', color=C_TXT)
    ax.set_xlim(0, 6)
    ax.set_ylim(-10.6, 7.0)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(title, loc='left', fontsize=9.5)


def mechanism():
    fig = plt.figure(figsize=(13.0, 11.0))
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 0.95], hspace=0.22, wspace=0.06, top=0.95)
    panel_natural(fig.add_subplot(gs[0, :]))
    panel_dam(fig.add_subplot(gs[1, :]))
    for i, case in enumerate(('quiet', 'overflow', 'gap')):
        panel_monitor(fig.add_subplot(gs[2, i]), case)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c, alpha=a) for c, a in
               ((C_FRESH, 1.0), (C_SALT, 0.9), (C_DRY, 1.0), (C_MUD, 1.0), (C_WALL, 1.0))]
    labels = [T('淡水', 'fresh water'), T('塩水(海・帯水層)', 'salt water (sea, aquifer)'),
              T('地下水面より上の石灰岩', 'limestone above the water table'), T('泥岩(不透水)', 'mudstone (impermeable)'),
              T('止水壁', 'cutoff wall')]
    fig.legend(handles, labels, loc='upper center', ncol=5, fontsize=9, frameon=False, bbox_to_anchor=(0.5, 0.995))
    fig.savefig(os.path.join(OUT, 'mechanism.png'), dpi=110, bbox_inches='tight')
    plt.close(fig)


# ---------------------------------------------------------------------------------------------
def load(name):
    return np.loadtxt(os.path.join('data', name))


def tide_points(name):
    """&list_tide の tival(分, m)"""
    ts, vs = [], []
    with open(os.path.join('data', name)) as f:
        for line in f:
            if 'tival' in line:
                a, b = line.split('=')[1].split(',')
                ts.append(float(a))
                vs.append(float(b))
    return np.array(ts), np.array(vs)


def setup():
    z = load('sec_z.txt')[1]
    sw = load('sec_sw.txt')[1]
    sd_dam = load('sec_sd_dam.txt')[1]
    sd_nat = load('sec_sd_natural.txt')[1]
    nx = len(z)
    xl = (np.arange(nx) - NSEA + 0.5) * DX                 # 陸の西端からのセルの中心の距離(海のセルは負)
    land = sw == 0
    base_dam = z - sd_dam
    iwall = int(np.argmax((base_dam - (z - sd_nat)) > 0.5))
    pump = np.loadtxt(os.path.join('data', 'pump_cells.txt'), dtype=int)
    pcols = sorted(set(pump[:, 0] - 1))
    sw_p = load('plan_sw.txt')
    sd_gap = load('plan_sd_gap.txt')
    z_p = load('plan_z.txt')
    tmin, tval = tide_points('tide_30d.txt')

    fig = plt.figure(figsize=(13.0, 8.2))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.05], width_ratios=[1.2, 1], hspace=0.32, wspace=0.18)
    ax = fig.add_subplot(gs[0, :])
    edges = np.concatenate([[xl[0] - DX / 2], xl + DX / 2])
    step = lambda v: np.repeat(v, 2)
    xs = np.repeat(edges, 2)[1:-1]
    base_nat = z - sd_nat
    ax.fill_between(xs, step(np.where(land, base_nat, np.nan)) - 1.5, step(np.where(land, base_nat, np.nan)),
                    color=C_MUD, lw=0)
    ax.fill_between(xs, step(np.where(land, base_nat, np.nan)), step(np.where(land, z, np.nan)), color=C_DRY, lw=0)
    ax.fill_between(xs, step(np.where(land, base_nat, np.nan)), 0.0, color=C_FRESH, lw=0)
    ax.add_patch(plt.Rectangle((edges[0], BASE - 1.5), edges[NSEA] - edges[0], 1.5 - BASE, color=C_SALT, alpha=0.85, lw=0))
    ax.add_patch(plt.Rectangle((edges[0], -0.5), edges[NSEA] - edges[0], 1.0, color='w', alpha=0.35, lw=0))
    ax.plot(xs, step(np.where(land, z, np.nan)), color='k', lw=1.0)
    ax.add_patch(plt.Rectangle((edges[iwall], BASE), DX, base_dam[iwall] - BASE, color=C_WALL, zorder=3))
    ax.axhline(base_dam[iwall], color=C_TXT, lw=0.6, ls='--', xmax=0.5)
    ax.text(xl[iwall] + 25, base_dam[iwall] + 0.25, T('天端 +1.0 m(止水壁のある計算だけ。土層厚 = 地表 − 天端)',
                                                       'crest +1.0 m (runs with the wall only; soil depth = ground − crest)'),
            fontsize=8, color=C_TXT)
    ax.add_patch(plt.Rectangle((edges[pcols[0]], 5.25), edges[pcols[-1] + 1] - edges[pcols[0]], 0.7, color='#d95f02',
                               alpha=0.7, lw=0))
    ax.text(0.5 * (edges[pcols[0]] + edges[pcols[-1] + 1]), 6.3, T('揚水のセル(dam_dry。合計 300 m³/日 = 5 mm/日)',
                                                                  'pumping cells (dam_dry; 300 m³/day in total = 5 mm/day)'),
            fontsize=8, ha='center', color='#d95f02')
    for xw in (xl[iwall - 1], xl[iwall + 1]):
        ax.plot([xw, xw], [-6, 5.6], color='0.2', lw=1.0)
    ax.annotate(T('止水壁を挟む井戸の組(壁から 10 m)', 'well pair across the wall (10 m from the wall)'),
                xy=(xl[iwall + 1], 5.6), xytext=(xl[iwall + 1] + 60, 7.6), fontsize=8,
                arrowprops=dict(arrowstyle='->', color=C_TXT, lw=0.8))
    ax.text(0.5 * (edges[0] + edges[NSEA]), -8, T('海', 'sea'), fontsize=8, ha='center', va='center', color='w')
    ax.text(1200, -7, T('帯水層(底 −15 m、K = 1×10⁻² m/s、有効間隙率 0.2)', 'aquifer (base −15 m, K = 1×10⁻² m/s, specific yield 0.2)'),
            fontsize=8.5, ha='center', color=C_TXT)
    ax.text(1200, 3.4, T('地表 +5 m(涵養 800 mm/年)', 'ground +5 m (recharge 800 mm/year)'), fontsize=8.5, ha='center', color=C_TXT)
    ax.text(1985, -14.5, T('東端は流れのない境界(分水界)', 'east end: no-flow boundary (divide)'), fontsize=8, ha='right', color=C_TXT)
    ax.set_xlim(edges[0], edges[-1])
    ax.set_ylim(BASE - 1.5, 9.5)
    ax.set_xlabel(T('陸の西端(海岸)からの距離 (m)', 'distance from the west edge of the land (coast) (m)'))
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ax.set_title(T('(a) 断面(102 × 3 セル、Δx = 20 m)。初めの地下水位 0 m と止水壁の列',
                   '(a) Cross-section (102 × 3 cells, Δx = 20 m): initial water table 0 m and the wall column'),
                 loc='left', fontsize=10)

    ax = fig.add_subplot(gs[1, 0])
    ny, nxp = sw_p.shape
    img = np.where(sw_p > 0, 0, 1).astype(float)
    wall = ((z_p - sd_gap) > BASE + 0.5) & (sw_p == 0)
    ext = [-NSEA * DX, (nxp - NSEA) * DX, -ny / 2 * DX, ny / 2 * DX]
    from matplotlib.colors import ListedColormap
    ax.imshow(img, extent=ext, origin='upper', cmap=ListedColormap([C_SALT, C_FRESH]), vmin=0, vmax=1, aspect='equal')
    ys = (ny // 2 - np.arange(ny)) * DX
    for j in range(ny):
        for i in range(nxp):
            if wall[j, i]:
                ax.add_patch(plt.Rectangle(((i - NSEA) * DX, ys[j] - DX / 2), DX, DX, color=C_WALL, lw=0))
    gap = [j for j in range(ny) if not wall[j].any()]
    ax.annotate(T('欠けた所 60 m', 'gap 60 m'), xy=((iwall - NSEA + 0.5) * DX, 0), xytext=(430, 260), fontsize=8,
                arrowprops=dict(arrowstyle='->', color=C_TXT, lw=0.8))
    ax.annotate(T('海(西端の 2 列)', 'sea (2 western columns)'), xy=(-20, -420), xytext=(70, -470), fontsize=8,
                arrowprops=dict(arrowstyle='->', color=C_TXT, lw=0.8))
    ax.set_xlabel(T('海岸からの距離 (m)', 'distance from the coast (m)'))
    ax.set_ylabel(T('海岸に沿った距離 (m)', 'distance along the coast (m)'))
    ax.set_title(T('(b) 平面(plan_gap、32 × 61 セル)', '(b) Plan (plan_gap, 32 × 61 cells)'), loc='left', fontsize=10)

    ax = fig.add_subplot(gs[1, 1])
    th = tmin / 60.0
    sel = th <= 2.0 * TM2 / 3600.0 + 1e-6
    tt = np.linspace(0, 2.0 * TM2 / 3600.0, 400)
    ax.plot(tt, 0.5 * np.sin(2 * math.pi * tt * 3600.0 / TM2), color='0.6', lw=0.8, label=T('M2 分潮の正弦', 'M2 sine'))
    ax.plot(th[sel], tval[sel], 'o-', ms=2.6, lw=1.0, color=C_SALT, label=T('入力の折れ線(1 周期 36 点)', 'input polyline (36 points per cycle)'))
    ax.axhline(0.0, color='0.7', lw=0.6)
    ax.set_xlabel(T('時間 (h)', 'time (h)'))
    ax.set_ylabel(T('潮位 (m)', 'sea level (m)'))
    ax.set_title(T('(c) 潮位(M2 分潮、振幅 0.5 m。最初の 2 周期)', '(c) Tide (M2, amplitude 0.5 m; first 2 cycles)'),
                 loc='left', fontsize=10)
    ax.set_ylim(-0.6, 0.85)
    ax.legend(fontsize=8, frameon=False, loc='upper center', ncol=2)
    ax.grid(alpha=0.25)
    fig.savefig(os.path.join(OUT, 'setup.png'), dpi=110, bbox_inches='tight')
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)
    mechanism()
    setup()


if __name__ == '__main__':
    main()
