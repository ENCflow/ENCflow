#!/usr/bin/env python3
"""test/gwmound の図: 長方形の浸透域の下の地下水の盛り上がりの計算と Hantush (1967) の解。

  python3 Fig.py        → figs/gwmound.png(日本語)
  python3 Fig.py en     → en/figs/gwmound.png(英語)

Run.sh の結果(result_mound)を読む。検定と同じ定数・読み方・解(Check_gwmound.py)。
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

EN = len(sys.argv) > 1 and sys.argv[1] == 'en'
matplotlib.rcParams['font.family'] = ['DejaVu Sans'] if EN else ['IPAGothic', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False
matplotlib.rcParams['axes.spines.top'] = False
matplotlib.rcParams['axes.spines.right'] = False
T = (lambda ja, en: en) if EN else (lambda ja, en: ja)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import Check_gwmound as C  # noqa: E402

RES = 'result_mound'
DAYS = (1, 2, 5, 10, 15)
COLORS = ('#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac')   # dataviz の既定の分類色の順
C_THEORY = '0.15'


def main():
    out = os.path.join('en', 'figs') if EN else 'figs'
    os.makedirs(out, exist_ok=True)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.0, 4.2))
    # (a) x 方向の断面(中心の行 y = +5 m)
    xs = np.arange(-295.0, 300.0, 10.0)
    xa = np.linspace(-300.0, 300.0, 241)
    for td, col in zip(DAYS, COLORS):
        t = td * 86400.0
        n = int(round(t / C.DT_FILE))
        b = C.bbar_iter(t)
        sm = [C.model_mound(RES, n, x, 5.0) for x in xs]
        sa = [C.mound(x, 5.0, t, b) for x in xa]
        a1.plot(xa, sa, color=col, lw=1.6, label=T('%d 日' % td, 'day %d' % td))
        a1.plot(xs, sm, ls='none', marker='o', ms=3.5, color=col, markeredgecolor='white', markeredgewidth=0.5)
    a1.axvspan(-C.L, C.L, color='0.92', zorder=0)
    a1.text(0, 0.355, T('浸透域', 'recharge area'), ha='center', fontsize=8, color='0.35')
    a1.set_xlim(-300, 300)
    a1.set_ylim(0, 0.37)
    a1.set_xlabel(T('浸透域の中心からの x (m)', 'x from the center of the recharge area (m)'))
    a1.set_ylabel(T('盛り上がり h − h_i (m)', 'mound h − h_i (m)'))
    a1.set_title(T('(a) 断面(線: Hantush の解、点: 計算)', '(a) Section (line: Hantush, dots: model)'),
                 fontsize=10, loc='left')
    a1.legend(fontsize=8, frameon=False)
    a1.grid(color='#e4e3df', lw=0.6)
    # (b) 中心の時間変化
    ts = np.arange(0.0, 15.01, 0.25)
    sm = [C.model_mound(RES, int(round(t * 86400.0 / C.DT_FILE)), 5.0, 5.0) for t in ts]
    sa = [C.mound(5.0, 5.0, t * 86400.0, C.bbar_iter(t * 86400.0)) for t in ts]
    s0 = [C.mound(5.0, 5.0, t * 86400.0, C.HI) for t in ts]
    a2.plot(ts, sa, color=C_THEORY, lw=1.6, label=T('Hantush の解(平均の飽和帯厚を反復)', 'Hantush (mean thickness iterated)'))
    a2.plot(ts, s0, color=C_THEORY, lw=1.0, ls=(0, (4, 2)), label=T('Hantush の解(初めの飽和帯厚 h_i)', 'Hantush (initial thickness h_i)'))
    a2.plot(ts, sm, ls='none', marker='o', ms=3.5, color=COLORS[0], markeredgecolor='white', markeredgewidth=0.5,
            label=T('計算', 'model'))
    a2.axvline(5.0, color='0.6', lw=0.8, ls=':')
    a2.text(5.1, 0.02, T('涵養を止める', 'recharge stops'), fontsize=8, color='0.35')
    a2.set_xlim(0, 15)
    a2.set_ylim(0, 0.37)
    a2.set_xlabel(T('時刻 (日)', 'time (day)'))
    a2.set_ylabel(T('中心の盛り上がり (m)', 'mound at the center (m)'))
    a2.set_title(T('(b) 中心(x = y = 5 m)の成長と減衰', '(b) Growth and decay at the center (x = y = 5 m)'),
                 fontsize=10, loc='left')
    a2.legend(fontsize=8, frameon=False)
    a2.grid(color='#e4e3df', lw=0.6)
    fig.tight_layout()
    fig.savefig(os.path.join(out, 'gwmound.png'), dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    main()
