#!/usr/bin/env python3
"""test/splashlc の図: 曲率の相関長 spl_lc による谷の波長選択。

  python3 Fig.py        → figs/setup.webp(配置)・figs/splashlc.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

事前に ./Run.sh を実行しておく。配置図は make_terrain.py が書く z.txt・sw.txt と、その定数(波長・振幅)から描く。
結果図は result_g・result_l の Z0000(初期)・Z9998(最終)を読み、Check_select.py と同じ崖面帯の列と
フーリエ振幅の定義で成長比を求める。理論の曲線は線形段階の成長率 σ(k)(ユーザーガイドの式)を、
y 方向のモードについて描く。
"""
import os
import re
import sys

import numpy as np
from matplotlib.ticker import NullFormatter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

DX = 1.0
LAM1, LAM2 = 4.0, 20.0                    # make_terrain.py・Check_select.py の 2 波長
AMP0, XE0, HP, SLOPE = 0.3, 20.0, 15.0, 1.5
ELL = 2.0                                 # param_l.txt の spl_lc
NPASS = int(round(4 * (ELL / DX) ** 2))   # 平滑化のパス数(画面の表示 16 と同じ)
TAU = min(ELL ** 2 / (2 * NPASS), DX ** 2 / 8)
ZTOP = 16.5                               # 地図の色の上限(台地 15 m が白にならないように)


def cliff_cols(z, hp=HP):
    """Check_select.py と同じ: 列平均が 0.5 < z < hp − 0.5 の列(崖面帯)。"""
    return [c for c in range(z.shape[1]) if 0.5 < z[:, c].mean() < hp - 0.5]


def amp_k(z, cols):
    """崖面帯の列ごとの y 方向フーリエ振幅の平均(全波数)。Check_select.py の amp と同じ定義。"""
    ny = z.shape[0]
    a = np.array([2.0 * np.abs(np.fft.rfft(z[:, c] - z[:, c].mean())) / ny for c in cols])
    return a.mean(axis=0)


def load(tag, k):
    return np.loadtxt(os.path.join(HERE, 'result_%s' % tag, 'Z%04d.txt' % k))


def dzmax_note():
    with open(os.path.join(HERE, 'param_g.txt'), encoding='utf-8') as fp:
        for ln in fp:
            m = re.match(r'\s*spl_dzmax\s*=\s*([-+0-9.eE]+)', ln.split('!')[0])
            if m:
                return float(m.group(1))
    return 0.0


def setup():
    z = np.loadtxt(os.path.join(HERE, 'z.txt'))
    sw = np.loadtxt(os.path.join(HERE, 'sw.txt'))
    ny, nx = z.shape
    xc = (np.arange(nx) + 0.5) * DX
    yc = (np.arange(ny) + 0.5) * DX
    fig = F.plt.figure(figsize=(11.0, 4.8))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.05, 1.2, 0.75], wspace=0.3)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])

    # (a) 平面: 台地・崖・海、判定の範囲
    zm = np.where(sw > 0, np.nan, z)
    im = a.imshow(zm, origin='lower', extent=[0, nx * DX, 0, ny * DX], cmap='terrain', vmin=0, vmax=ZTOP,
                  interpolation='nearest')
    sea = np.where(sw > 0, 1.0, np.nan)
    a.imshow(sea, origin='lower', extent=[0, nx * DX, 0, ny * DX], cmap='Blues', vmin=0, vmax=3,
             interpolation='nearest')
    c0 = cliff_cols(z)
    F.rect(a, 0, 0, 12, ny * DX, F.WINDOW, ec=F.TEXT2, lw=0.8, alpha=0.9, zorder=2)
    F.label(a, 6, ny * DX / 2, T('台地の内部\nx ≤ 12 m\n(無傷を判定)', 'plateau\ninterior\nx ≤ 12 m\n(judged\nintact)'),
            ha='center', va='center')
    a.plot([c0[0] * DX] * 2, [0, ny * DX], color=F.SERIES[0], lw=1.0, ls=(0, (3, 2)))
    a.plot([(c0[-1] + 1) * DX] * 2, [0, ny * DX], color=F.SERIES[0], lw=1.0, ls=(0, (3, 2)))
    F.label(a, (c0[0] + c0[-1] + 1) / 2 * DX, ny * DX + 0.8, T('崖面帯(初期)', 'cliff-face band (initial)'),
            ha='center', va='bottom')
    F.label(a, 42, 20, T('海\n(sw = 1)', 'sea\n(sw = 1)'), ha='center', va='center')
    a.set_xlim(0, nx * DX)
    a.set_ylim(0, ny * DX + 4)
    a.set_aspect('equal')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面(初期の z)', '(a) Plan (initial z)'))
    cb = fig.colorbar(im, ax=a, shrink=0.6, pad=0.03)
    cb.ax.set_title('z (m)', fontsize=8)

    # (b) 縦断(行 j = 20)
    jr = ny // 2 - 1
    F.section(b, xc, z[jr], zmin=-2.0)
    F.rect(b, 0, -2.0, nx * DX, 2.0, F.WATER, zorder=0.5)
    b.plot([0, nx * DX], [0, 0], color=F.WATER_LINE, lw=1.0, zorder=4)
    for xx in np.arange(3.0, nx * DX, 6.0):
        F.arrow(b, (xx, 21.5), (xx, 18.6), color=F.FLOW, lw=1.1)
    F.label(b, nx * DX / 2, 21.8, T('降雨 10 mm/h(Green-Ampt 36 mm/h で全量が浸透、h = 0)',
                                     'rain 10 mm/h (all infiltrates at Green-Ampt 36 mm/h; h = 0)'), ha='center',
            va='bottom', fontsize=7.5)
    F.note(b, 34, 9.5, T('崖 tanθ = 1.5(56°)', 'cliff tanθ = 1.5 (56°)'), ha='left', va='center')
    F.note(b, 41, 0.5, T('海(sw = 1)\n侵食基準面 spl_zbase = 0', 'sea (sw = 1)\nbase level spl_zbase = 0'), ha='center',
           va='bottom')
    F.dim(b, (0, 16.2), (XE0, 16.2), T('崖縁 x ≈ 20 m(擾乱 ±0.6 m)', 'cliff edge x ≈ 20 m (±0.6 m)'),
          offset=(0, 1.3))
    b.set_xlim(0, nx * DX)
    b.set_ylim(-2.0, 25)
    b.set_xlabel('x (m)')
    b.set_ylabel('z (m)')
    b.set_title(T('(b) 縦断(y = 19.5 m の行)', '(b) Longitudinal section (row y = 19.5 m)'))

    # (c) 崖縁の擾乱
    yy = np.linspace(0, ny * DX, 401)
    m1 = AMP0 * np.sin(2 * np.pi * yy / LAM1)
    m2 = AMP0 * np.sin(2 * np.pi * yy / LAM2)
    c.plot(m1 + m2, yy, color=F.THEORY, lw=1.0, label=T('崖縁 $x_e$ − 20 m', 'cliff edge $x_e$ − 20 m'))
    c.plot(m1, yy, color=F.SERIES[0], lw=0.8, ls=(0, (2, 1.5)), label=T('λ₁ = 4 m(振幅 0.3 m)', 'λ₁ = 4 m (amp. 0.3 m)'))
    c.plot(m2, yy, color=F.SERIES[1], lw=0.8, ls=(0, (4, 2)), label=T('λ₂ = 20 m(振幅 0.3 m)', 'λ₂ = 20 m (amp. 0.3 m)'))
    c.set_xlim(-0.9, 0.9)
    c.set_ylim(0, ny * DX)
    c.set_xlabel(T('x 方向のずれ (m)', 'offset in x (m)'))
    c.set_ylabel('y (m)')
    c.legend(loc='upper center', bbox_to_anchor=(0.5, -0.16), fontsize=7.5)
    F.grid(c)
    c.set_title(T('(c) 崖縁の 2 波長の擾乱', '(c) Two-wavelength edge perturbation'))
    F.save(fig, 'setup.webp')


def logaxis(ax):
    """波長の対数軸: 主目盛だけに数字を書く。"""
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xticks([2, 4, 10, 20, 40])
    ax.set_xticklabels(['2', '4', '10', '20', '40'])
    ax.xaxis.set_minor_formatter(NullFormatter())


def result():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 0.9], hspace=0.42, wspace=0.34)
    sw = np.loadtxt(os.path.join(HERE, 'sw.txt'))
    res = {}
    names = {'g': T('構成 g(格子の κ、30 分)', 'config. g (grid κ, 30 min)'),
             'l': T('構成 l(ℓ = 2 m、1 時間)', 'config. l (ℓ = 2 m, 1 hour)')}
    for k, tag in enumerate('gl'):
        z0, z1 = load(tag, 0), load(tag, 9998)
        ny, nx = z0.shape
        c0, c1 = cliff_cols(z0), cliff_cols(z1)
        a0, a1 = amp_k(z0, c0), amp_k(z1, c1)
        k1, k2 = int(round(ny * DX / LAM1)), int(round(ny * DX / LAM2))
        res[tag] = (a0, a1, a1[k1] / a0[k1], a1[k2] / a0[k2], ny, k1, k2)
        ax = fig.add_subplot(gs[0, k])
        im = ax.imshow(np.where(sw > 0, np.nan, z1), origin='lower', extent=[0, nx * DX, 0, ny * DX], cmap='terrain',
                       vmin=0, vmax=ZTOP, interpolation='nearest')
        ax.imshow(np.where(sw > 0, 1.0, np.nan), origin='lower', extent=[0, nx * DX, 0, ny * DX], cmap='Blues',
                  vmin=0, vmax=3, interpolation='nearest')
        ax.set_xlim(10, 40)
        ax.set_aspect('equal')
        ax.set_xlabel('x (m)')
        ax.set_ylabel('y (m)')
        ax.set_title(T('(%s) 最終の z: ' % 'ab'[k], '(%s) Final z: ' % 'ab'[k]) + names[tag])
        cb = fig.colorbar(im, ax=ax, shrink=0.8)
        cb.ax.set_title('z (m)', fontsize=8)

    # (c) 線形段階の成長率 σ(k)/D_a(y 方向のモード)
    ax = fig.add_subplot(gs[0, 2])
    lam = np.linspace(2.0, 40.0, 800)
    kk = 2 * np.pi / lam
    u = 1 - np.cos(kk * DX)
    ax.plot(lam, 2 * u / DX ** 2, color=F.SERIES[0], lw=1.2, label=T('格子の κ(9 点)', 'grid κ (9-point)'))
    ax.plot(lam, 2 * u / DX ** 2 * (1 - TAU * 2 * u / DX ** 2) ** NPASS, color=F.SERIES[1], lw=1.2,
            label=T('ℓ = 2 m(16 パスの平滑化)', 'ℓ = 2 m (16 smoothing passes)'))
    ax.plot(lam, kk ** 2 * np.exp(-ELL ** 2 * kk ** 2 / 2), color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
            label=T('ℓ = 2 m(連続のガウス核)', 'ℓ = 2 m (continuous Gaussian)'))
    for lv in (LAM1, LAM2):
        ax.axvline(lv, color=F.TEXT2, lw=0.7, ls=':')
    lst = 2 * np.pi * ELL / np.sqrt(2)
    smax = (2 * np.pi / lst) ** 2 * np.exp(-1.0)
    ax.plot([lst, lst], [0.05, smax * 0.85], color=F.TEXT2, lw=0.7, ls=(0, (1, 1.5)))
    F.note(ax, LAM1 * 1.04, 1.25e-3, 'λ₁ = 4 m', ha='left', va='bottom')
    F.note(ax, LAM2 * 1.04, 1.25e-3, 'λ₂ = 20 m', ha='left', va='bottom')
    F.note(ax, lst, 0.045, T('極大\nλ* ≈ 4.4ℓ\n= %.1f m' % lst, 'peak\nλ* ≈ 4.4ℓ\n= %.1f m' % lst), ha='center',
           va='top')
    logaxis(ax)
    ax.set_xlim(2, 40)
    ax.set_ylim(1e-3, 5)
    ax.set_xlabel(T('波長 λ (m)', 'wavelength λ (m)'))
    ax.set_ylabel('$\\sigma\\,/\\,D_a$ (1/m²)')
    ax.legend(loc='upper right', fontsize=7.5)
    F.grid(ax)
    ax.set_title(T('(c) 線形段階の成長率(理論)', '(c) Linear growth rate (theory)'))

    # (d)(e) 崖面帯の y 方向スペクトル(初期と最終)
    for k, tag in enumerate('gl'):
        a0, a1, g1, g2, ny, k1, k2 = res[tag]
        ax = fig.add_subplot(gs[1, k])
        wl = ny * DX / np.arange(1, a0.size)
        ax.plot(wl, a1[1:], 'o-', ms=3, lw=0.9, color=F.SERIES[k], label=T('最終', 'final'))
        ax.plot([LAM1, LAM2], [a0[k1], a0[k2]], 'o', ms=6, mfc='white', mec=F.THEORY, mew=1.0,
                label=T('初期', 'initial'))
        for lv, gv in ((LAM1, g1), (LAM2, g2)):
            ax.axvline(lv, color=F.TEXT2, lw=0.7, ls=':')
            F.note(ax, lv * 1.06, 6.5, '×%.2f' % gv, ha='left', va='top', color=F.TEXT)
        logaxis(ax)
        ax.set_xlim(1.8, 45)
        ax.set_ylim(3e-3, 8)
        ax.set_xlabel(T('波長 (m)', 'wavelength (m)'))
        ax.set_ylabel(T('振幅 A (m)', 'amplitude A (m)'))
        ax.legend(loc='lower right')
        F.grid(ax)
        ax.set_title(T('(%s) 崖面帯のスペクトル: ' % 'de'[k], '(%s) Cliff-band spectrum: ' % 'de'[k]) + tag)

    # (f) 成長比と判定のしきい値
    ax = fig.add_subplot(gs[1, 2])
    xs = np.array([0, 1])
    g = [res['g'][2], res['g'][3]]
    lv = [res['l'][2], res['l'][3]]
    ax.bar(xs - 0.18, g, width=0.34, color=F.SERIES[0], label=T('構成 g', 'config. g'))
    ax.bar(xs + 0.18, lv, width=0.34, color=F.SERIES[1], label=T('構成 l', 'config. l'))
    for x0, v in zip(list(xs - 0.18) + list(xs + 0.18), g + lv):
        F.note(ax, x0, v + 0.12, '×%.2f' % v, ha='center', va='bottom', color=F.TEXT)
    ax.axhline(1.5, color=F.THEORY, lw=0.9, ls=(0, (3, 2)),
               label=T('しきい値 1.5', 'threshold 1.5'))
    ax.set_xticks(xs)
    ax.set_xticklabels(['λ₁ = 4 m', 'λ₂ = 20 m'])
    ax.set_xlim(-0.55, 1.55)
    ax.set_ylim(0, 8.2)
    ax.set_ylabel(T('成長比 A(最終) / A(初期)', 'growth ratio A(final) / A(initial)'))
    ax.legend(loc='upper right', fontsize=7.5)
    F.grid(ax, axis='y')
    ax.set_title(T('(f) 成長比(判定の値)', '(f) Growth ratios (judged values)'))
    F.save(fig, 'splashlc.webp')
    print('growth g: x%.3f (4 m), x%.3f (20 m); l: x%.3f (4 m), x%.3f (20 m); spl_dzmax = %g m'
          % (res['g'][2], res['g'][3], res['l'][2], res['l'][3], dzmax_note()))


if __name__ == '__main__':
    setup()
    result()
