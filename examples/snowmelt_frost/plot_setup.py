#!/usr/bin/env python3
"""examples/snowmelt_frost の模式図と設定の図(計算結果を使わない)。

  python3 plot_setup.py        → figs/mechanism.svg・figs/setup.webp(日本語)
  python3 plot_setup.py en     → en/figs/(英語)

mechanism.svg は実際の現象の模式図(縮尺は誇張)、setup.webp は gen_case.py が書く data/ と param_*.txt の降雪の
時系列だけから描く。
"""
import os
import re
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


def _find_figsave():
    """test/Scripts/figsave.py を親のディレクトリからたどって import する(見つからなければ None)。"""
    d = os.path.dirname(os.path.abspath(__file__))
    while True:
        p = os.path.join(d, 'test', 'Scripts')
        if os.path.isfile(os.path.join(p, 'figsave.py')):
            sys.path.insert(0, p)
            import figsave
            return figsave
        if os.path.dirname(d) == d:
            return None
        d = os.path.dirname(d)


FIGSAVE = _find_figsave()


def save(fig, name, dpi=110):
    """図を保存して閉じる(.svg か可逆の .webp。figsave.py が見つからなければ .png)。"""
    path = os.path.join(OUT, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=dpi)
    else:
        path = os.path.splitext(path)[0] + '.png'
        fig.savefig(path, dpi=dpi)
    plt.close(fig)


C_SOIL = '#c8b48c'      # 土層
C_ROCK = '#9a8f80'      # 基盤
C_SNOW = '#f4f7fb'      # 積雪
C_SNOWEDGE = '#9aa8b8'
C_FROST = '#7fb2e5'     # 凍った土
C_WATER = '#257de0'     # 川・融雪水
C_ARROW_S = '#d4580f'   # 地表の流れ
C_ARROW_G = '#2a9d55'   # 土層の中の流れ
C_TEXT = '0.15'


def surface(x):
    return 6.0 - 3.5 * x / 9.0


def panel(ax, snow, frost, arrows_surf, arrows_soil, arrows_in, title, melt=True):
    """模式の斜面: x = 0 が尾根、x = 9〜10 が川。snow: 積雪の厚さ、frost: 凍った層の厚さ(土層 1.4 の中)"""
    x = np.linspace(0.0, 9.0, 100)
    ys = surface(x)
    soil = 1.4
    ax.add_patch(Polygon(np.c_[np.r_[x, 10.0, 10.0, 0.0], np.r_[ys - soil, ys[-1] - soil, -0.5, -0.5]],
                         closed=True, fc=C_ROCK, ec='none'))
    ax.add_patch(Polygon(np.c_[np.r_[x, x[::-1]], np.r_[ys, ys[::-1] - soil]], closed=True, fc=C_SOIL, ec='none'))
    if frost > 0:
        ax.add_patch(Polygon(np.c_[np.r_[x, x[::-1]], np.r_[ys, ys[::-1] - frost]], closed=True, fc=C_FROST, ec='none',
                             hatch='///', alpha=0.85))
    if snow > 0:
        ax.add_patch(Polygon(np.c_[np.r_[x, x[::-1]], np.r_[ys + snow, ys[::-1]]], closed=True, fc=C_SNOW,
                             ec=C_SNOWEDGE, lw=0.8))
    # 川(谷底の水路)
    yb = ys[-1]
    ax.add_patch(Polygon([[9.0, yb], [10.0, yb], [10.0, yb - 0.6], [9.0, yb - 0.6]], closed=True, fc=C_WATER, ec='none'))
    ax.add_patch(Polygon([[9.0, yb - soil], [10.0, yb - soil], [10.0, yb - 0.6], [9.0, yb - 0.6]], closed=True,
                         fc=C_SOIL, ec='none'))
    for (x0, x1) in arrows_surf:
        ax.add_patch(FancyArrowPatch((x0, surface(x0) + 0.15), (x1, surface(x1) + 0.15), arrowstyle='-|>',
                                     mutation_scale=12, color=C_ARROW_S, lw=2.0))
    for (x0, x1) in arrows_soil:
        ax.add_patch(FancyArrowPatch((x0, surface(x0) - 0.9), (x1, surface(x1) - 0.9), arrowstyle='-|>',
                                     mutation_scale=11, color=C_ARROW_G, lw=1.6))
    for x0 in arrows_in:
        ax.add_patch(FancyArrowPatch((x0, surface(x0) + 0.25), (x0, surface(x0) - 0.6), arrowstyle='-|>',
                                     mutation_scale=10, color=C_ARROW_G, lw=1.4))
    if melt:
        for x0 in (1.5, 4.0, 6.5):
            ax.text(x0, surface(x0) + snow + 0.25, T('融雪', 'melt'), ha='center', fontsize=7.5, color=C_WATER)
    ax.text(9.5, yb + 0.35, T('川', 'river'), ha='center', fontsize=8, color=C_WATER)
    ax.set_xlim(-0.2, 10.2)
    ax.set_ylim(-0.6, 7.6)
    ax.set_axis_off()
    ax.set_title(title, fontsize=9.5, loc='left')


def mechanism():
    fig, axs = plt.subplots(2, 2, figsize=(10.5, 6.4))
    panel(axs[0, 0], 0.5, 0.0, [], [(1.0, 3.5), (4.5, 7.0), (7.4, 8.8)], [1.5, 4.0, 6.5],
          T('(a) 凍っていない地面: 融雪水はしみ込み、土層の中を\nゆっくり川へ出る', '(a) unfrozen ground: meltwater soaks in and reaches\nthe river slowly through the soil'))
    panel(axs[0, 1], 0.5, 0.9, [(1.0, 3.5), (4.0, 6.5), (7.0, 8.9)], [], [],
          T('(b) 凍った地面: 融雪水は凍った地面の上を流れ、\nすぐに川へ出る', '(b) frozen ground: meltwater flows over the frozen\nground and reaches the river at once'))
    panel(axs[1, 0], 1.3, 0.25, [], [], [],
          T('(c) 寒くなる前に雪が積もる冬: 雪が断熱して、\n地面は浅くしか凍らない', '(c) snow before the cold: the snow insulates,\nand the ground freezes only shallowly'), melt=False)
    panel(axs[1, 1], 1.3, 1.1, [], [], [],
          T('(d) 地面が冷えてから雪が積もる冬: 深く凍った地面を\n雪が覆い、春の融雪まで解けにくい', '(d) snow after the cold: the snow covers deeply\nfrozen ground, which thaws late in spring'), melt=False)
    for ax, txt in ((axs[1, 0], T('薄い凍った層', 'thin frozen layer')), (axs[1, 1], T('厚い凍った層', 'thick frozen layer'))):
        ax.annotate(txt, xy=(5.5, surface(5.5) - 0.15), xytext=(5.9, 6.6), fontsize=8, color=C_TEXT,
                    arrowprops=dict(arrowstyle='->', color='0.3'))
        ax.annotate(T('積雪', 'snow'), xy=(2.5, surface(2.5) + 0.8), xytext=(0.6, 7.0), fontsize=8, color=C_TEXT,
                    arrowprops=dict(arrowstyle='->', color='0.3'))
    fig.tight_layout()
    save(fig, 'mechanism.svg')


def read_meteo(path):
    d, t = [], []
    for ln in open(path):
        m = re.match(r'\s*tempval\(1:2,\d+\)\s*=\s*([-\d.]+),\s*([-\d.]+)', ln)
        if m:
            d.append(float(m.group(1)))
            t.append(float(m.group(2)))
    return np.array(d), np.array(t)


def snow_window(param):
    pts = []
    for ln in open(param):
        m = re.match(r'\s*prval\(1:2,\d+\)\s*=\s*([-\d.]+),\s*([-\d.]+)', ln)
        if m:
            pts.append((float(m.group(1)) / 1440.0, float(m.group(2))))
    on = [p[0] for p in pts if p[1] > 0]
    return min(on), max(on)


def setup():
    fig = plt.figure(figsize=(11.0, 4.3))
    gs = fig.add_gridspec(1, 3, width_ratios=[0.8, 1.0, 1.25])
    ax = fig.add_subplot(gs[0])
    z = np.loadtxt('data/z.txt')
    mask = np.loadtxt('data/mask.txt')
    zm = np.where(mask > 0, z, np.nan)
    ny, nx = z.shape
    ext = (0, nx * 50, 0, ny * 50)               # 南端の行が y = 0(北が上)
    im = ax.imshow(zm, extent=ext, cmap='terrain', vmin=60, vmax=300, origin='upper')
    yc = (ny - np.arange(ny) - 0.5) * 50
    xc = (np.arange(nx) + 0.5) * 50
    ax.contour(xc, yc, zm, levels=np.arange(100, 300, 20), colors='0.3', linewidths=0.5)
    ax.plot([10.5 * 50], [(ny - 0.5) * 50], 's', color='k', ms=6, label=T('出口(排水口)', 'outlet (drain)'))
    ax.plot([0, nx * 50], [(ny - 1) * 50 - 0.0, (ny - 1) * 50 - 0.0], '-', color='#d62728', lw=1.4,
            label=T('地表の流れの測線', 'transect (surface flow)'))
    ax.plot([10.5 * 50], [(ny - 1.5) * 50], 'o', color='#257de0', ms=5, label=T('谷底のプローブ', 'valley probe'))
    ax.plot([5.5 * 50], [(ny - 15.5) * 50], '^', color='#257de0', ms=5, label=T('斜面のプローブ', 'hillslope probe'))
    ax.set_xlabel(T('東西 (m)', 'x (m)'))
    ax.set_ylabel(T('南北 (m)', 'y (m)'))
    cb = fig.colorbar(im, ax=ax, shrink=0.75)
    cb.set_label(T('標高 (m)', 'elevation (m)'))
    ax.legend(fontsize=6.5, loc='lower left')
    ax.set_title(T('(a) 模擬流域(50 m 格子)', '(a) model catchment (50 m grid)'), fontsize=10, loc='left')

    ax = fig.add_subplot(gs[1])
    d, t = read_meteo('data/meteo_spring.txt')
    ax.plot(d, t, color='#d4580f', lw=1.6, label=T('出口の標高 100 m', 'outlet, 100 m'))
    ax.plot(d, t - 0.65 * 1.725, color='#d4580f', lw=1.0, ls='--', label=T('尾根の最も高い所 272 m', 'highest ridge, 272 m'))
    ax.axhline(0, color='0.5', lw=0.6)
    ax.set_xlim(0, 60)
    ax.set_xlabel(T('日', 'day'))
    ax.set_ylabel(T('気温 (℃)', 'air temperature (°C)'))
    ax.text(1, 14.3, T('初めの積雪水量 200 mm(一様)\n凍った地面のケースは初めの\n凍結指数 30 ℃·日',
                      'initial snow water equivalent 200 mm\n(uniform); frozen cases start with\na freezing index of 30 °C·day'),
            fontsize=7.5, va='top')
    ax.set_ylim(-6, 15)
    ax.legend(fontsize=7.5, loc='lower right')
    ax.set_title(T('(b) 段階 A: 融雪期の気温', '(b) stage A: temperature in the melt season'), fontsize=10, loc='left')

    ax = fig.add_subplot(gs[2])
    d, t = read_meteo('data/meteo_winter.txt')
    ax.plot(d, t, color='#d4580f', lw=1.6, label=T('出口の標高 100 m', 'outlet, 100 m'))
    ax.plot(d, t - 0.65 * 1.725, color='#d4580f', lw=1.0, ls='--', label=T('尾根の最も高い所 272 m', 'highest ridge, 272 m'))
    ax.axhline(0, color='0.5', lw=0.6)
    for param, col, lab in (('param_winter_early_snow.txt', '#257de0', T('降雪 200 mm(寒くなる前)', 'snowfall 200 mm (before the cold)')),
                            ('param_winter_late_snow.txt', '#7a3db8', T('降雪 200 mm(冷えてから)', 'snowfall 200 mm (after the cold)'))):
        a, b = snow_window(param)
        ax.axvspan(a, b, color=col, alpha=0.18, lw=0, label=lab)
    for k, m in enumerate(T(['11月', '12月', '1月', '2月', '3月', '4月', '5月'],
                            ['Nov', 'Dec', 'Jan', 'Feb', 'Mar', 'Apr', 'May'])):
        ax.text([0, 30, 61, 92, 120, 151, 181][k] + 2, 13.2, m, fontsize=7, color='0.4')
    ax.set_xlim(0, 200)
    ax.set_ylim(-11, 15)
    ax.set_xlabel(T('11 月 1 日からの日数', 'days from 1 November'))
    ax.legend(fontsize=7, loc='upper center', bbox_to_anchor=(0.5, 0.93))
    ax.set_title(T('(c) 段階 B: 冬から春の気温と降雪', '(c) stage B: temperature and snowfall'),
                 fontsize=10, loc='left')
    fig.tight_layout()
    save(fig, 'setup.webp')


def main():
    os.makedirs(OUT, exist_ok=True)
    mechanism()
    setup()
    print(f'plot_setup: wrote {OUT}/mechanism.svg, {OUT}/setup.webp')


if __name__ == '__main__':
    main()
