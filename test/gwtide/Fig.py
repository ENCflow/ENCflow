#!/usr/bin/env python3
"""test/gwtide の図: 沿岸帯水層の潮汐応答の計算と解析解。

  python3 Fig.py        → figs/gwtide.png(日本語)
  python3 Fig.py en     → en/figs/gwtide.png(英語)

Run.sh の結果(result_semi・result_wall・result_nonlin)を読む。検定と同じ定数・読み方(Check_gwtide.py)。
"""
import cmath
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import Check_gwtide as C  # noqa: E402

C_MODEL = '#257de0'     # 計算
C_ALT = '#f47230'       # 計算(2 つ目の系列)
C_THEORY = '0.15'       # 解析解
C_REF = '0.55'          # 参考の線


def fits(case):
    base, amp, dx, nland = C.CASES[case]
    ts, eta = C.series(case, f'result_{case}')
    f = [C.harmonic(ts, e) for e in eta]
    x = np.array([(r + 1) * dx for r in range(nland)])
    mean = np.array([v[0] for v in f])
    a = np.array([v[1] for v in f])
    lag = np.array(C.unwrap([v[2] for v in f]))
    return x, mean, a, lag


def main():
    out = os.path.join('en', 'figs') if EN else 'figs'
    os.makedirs(out, exist_ok=True)
    fig, axs = plt.subplots(2, 2, figsize=(10.5, 7.6))

    # (a)(b) 半無限の帯水層
    base, amp, dx, nland = C.CASES['semi']
    d = C.K * (1.0 + C.EPS) * (0.0 - base) / C.SY
    k = math.sqrt(C.OMEGA / (2.0 * d))
    x, mean, a, lag = fits('semi')
    xx = np.linspace(0.0, x[-1], 400)
    sel = x <= 8.0 / k
    ax = axs[0, 0]
    ax.semilogy(xx[xx <= 8.0 / k], np.exp(-k * xx[xx <= 8.0 / k]), color=C_THEORY, lw=1.2,
                label=T('解析解 e^(−kx)(Jacob・Ferris)', 'solution e^(−kx) (Jacob, Ferris)'))
    ax.semilogy(x[sel], a[sel] / amp, 'o', ms=3.5, color=C_MODEL, label=T('計算', 'model'))
    ax.set_xlabel(T('海からの距離 x (m)', 'distance from the sea x (m)'))
    ax.set_ylabel(T('振幅 / 潮位の振幅', 'amplitude / tidal amplitude'))
    ax.set_title(T('(a) 半無限の帯水層: 振幅の減衰', '(a) Semi-infinite aquifer: amplitude decay'), loc='left', fontsize=10)
    ax.legend(fontsize=8.5, frameon=False)
    ax.grid(alpha=0.25, which='both')

    ax = axs[0, 1]
    ax.plot(xx[xx <= 8.0 / k], k * xx[xx <= 8.0 / k], color=C_THEORY, lw=1.2,
            label=T('解析解 kx', 'solution kx'))
    ax.plot(x[sel], lag[sel], 'o', ms=3.5, color=C_MODEL, label=T('計算', 'model'))
    ax.set_xlabel(T('海からの距離 x (m)', 'distance from the sea x (m)'))
    ax.set_ylabel(T('位相の遅れ (rad)', 'phase lag (rad)'))
    ax.set_title(T('(b) 半無限の帯水層: 位相の遅れ', '(b) Semi-infinite aquifer: phase lag'), loc='left', fontsize=10)
    ax.legend(fontsize=8.5, frameon=False)
    ax.grid(alpha=0.25)

    # (c) 閉じた帯水層(反射)
    base, amp, dx, nland = C.CASES['wall']
    kap = complex(k, k)
    length = (nland + 0.5) * dx
    x, mean, a, lag = fits('wall')
    xx = np.linspace(0.0, length, 300)
    h = np.array([abs(cmath.cosh(kap * (length - v)) / cmath.cosh(kap * length)) for v in xx])
    ax = axs[1, 0]
    ax.plot(xx, np.exp(-k * xx), '--', color=C_REF, lw=1.0, label=T('閉じていない帯水層の解', 'open aquifer'))
    ax.plot(xx, h, color=C_THEORY, lw=1.2, label=T('解析解(端で反射)', 'solution (reflection at the end)'))
    ax.plot(x, a / amp, 'o', ms=3.5, color=C_MODEL, label=T('計算', 'model'))
    ax.axvline(length, color='0.3', lw=2.5)
    ax.text(length, 0.93, T(' 流れのない端', ' no-flow end'), ha='right', va='top', fontsize=8.5, color='0.3',
            rotation=90)
    ax.set_xlabel(T('海からの距離 x (m)', 'distance from the sea x (m)'))
    ax.set_ylabel(T('振幅 / 潮位の振幅', 'amplitude / tidal amplitude'))
    ax.set_ylim(0.0, 1.0)
    ax.set_title(T('(c) 内陸の端で閉じた帯水層', '(c) Aquifer closed at the inland end'), loc='left', fontsize=10)
    ax.legend(fontsize=8.5, frameon=False, loc='upper center')
    ax.grid(alpha=0.25)

    # (d) 非線形の平均水位の上昇
    base, amp, dx, nland = C.CASES['nonlin']
    b0 = 0.0 - base
    x, mean, a, lag = fits('nonlin')
    lim = math.sqrt(b0 * b0 + amp * amp / 2.0) - b0
    m_th = np.sqrt(b0 * b0 + amp * amp / 2.0 - a * a / 2.0) - b0
    ax = axs[1, 1]
    ax.axhline(lim * 100.0, color=C_REF, lw=1.0, ls='--',
               label=T('内陸の極限 √(b0²+A²/2) − b0', 'inland limit √(b0²+A²/2) − b0'))
    ax.plot(x, m_th * 100.0, color=C_THEORY, lw=1.2,
            label=T('b² の時間平均が一定の関係(計算の振幅から)', 'time-mean b² uniform (from the model amplitude)'))
    ax.plot(x, mean * 100.0, 'o', ms=3.5, color=C_ALT, label=T('計算の平均水位', 'model mean water table'))
    ax.set_xlabel(T('海からの距離 x (m)', 'distance from the sea x (m)'))
    ax.set_ylabel(T('平均水位 (cm、平均潮位から)', 'mean water table (cm above mean sea level)'))
    ax.set_ylim(0.0, 6.0)
    ax.set_title(T('(d) 振幅 / 厚さ = 0.2 の平均水位の上昇', '(d) Mean water-table rise, amplitude / thickness = 0.2'),
                 loc='left', fontsize=10)
    ax.legend(fontsize=8.5, frameon=False, loc='lower right')
    ax.grid(alpha=0.25)

    fig.tight_layout()
    path = os.path.join(out, 'gwtide.png')
    fig.savefig(path, dpi=130)
    print(f'Fig.py: wrote {path}')


if __name__ == '__main__':
    main()
