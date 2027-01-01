#!/usr/bin/env python3
"""test/chichibu_icmap の図: 窓つきの領域マスクと、遮断率の分布ファイル。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(../chichibu/data_chichibu の流域マスク・河道・遮断率の分布)から描く。結果図は ./Run.sh の結果
(result/Log.txt)と reference/Log.txt を読み、領域平均の貯留高 S を、有効雨量の水収支(1 − ᾱ)P と比べる。
窓の決め方は m_geoinfo の calc_wxy と同じ(有効セルの列・行 ± 1 が計算の窓、さらに ± ハロ 2 が確保範囲)。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

DATA = os.path.join(HERE, '..', 'chichibu', 'data_chichibu')
NX, NY = 560, 300               # param.txt の nx・ny(Δx = Δy = 100 m)
NHALO = 2                       # 帯の確保範囲のハロ(developer.md §11)
DT = 2.5                        # param.txt の dt_c (s)
DT_PRUPDATE = 60.0              # 降雨の更新間隔(dt_prupdate の既定 1 分)
PRVAL = [(0, 0.0), (30, 200.0), (60, 0.0)]    # param.txt の prval(分, mm/h)
ALPHA_MAX = 0.8                 # 遮断率 α(i) = 0.8 (i − 1)/(nx − 1)


def load(name):
    return np.loadtxt(os.path.join(DATA, name))


def window(mask):
    """計算の窓(有効セルの列・行 ± 1)と確保範囲(± ハロ)。m_geoinfo の calc_wxy と同じ規則。"""
    cols = np.where(mask.any(axis=0))[0] + 1
    rows = np.where(mask.any(axis=1))[0] + 1
    wx = (cols.min() - 1, cols.max() + 1)
    wy = (rows.min() - 1, rows.max() + 1)
    iwh = (max(1, wx[0] - NHALO), min(NX, wx[1] + NHALO))
    jwh = (max(1, wy[0] - NHALO), min(NY, wy[1] + NHALO))
    return wx, wy, iwh, jwh


def intensity(t_s):
    """降雨強度 (mm/h)。prval の折れ線。"""
    return np.interp(np.asarray(t_s) / 60.0, [p[0] for p in PRVAL], [p[1] for p in PRVAL])


def rain_exact(t_s):
    """累積雨量 (mm)。折れ線の積分。"""
    t = np.asarray(t_s, float)
    tt = np.linspace(0, 3600, 3601)
    cum = np.concatenate([[0.0], np.cumsum(0.5 * (intensity(tt[1:]) + intensity(tt[:-1])))]) / 3600.0
    return np.interp(t, tt, cum)


def rain_held(t_s):
    """計算が実際に与える累積雨量 (mm)。強度を 1 分ごとに更新して、その間は一定に保つ
    (更新するステップの強度は、そのステップの終わりの時刻で評価する)。"""
    t = np.asarray(t_s, float)
    out = np.zeros_like(t)
    for k, tk in enumerate(t):
        n_full = int(tk // DT_PRUPDATE)
        acc = sum(intensity(n * DT_PRUPDATE + DT) * DT_PRUPDATE for n in range(n_full))
        acc += intensity(n_full * DT_PRUPDATE + DT) * (tk - n_full * DT_PRUPDATE)
        out[k] = acc / 3600.0
    return out


def read_log(path):
    """Log.txt の 10 分ごとの行: 時刻 (s)、S (m)、h_max (m)、V_max (m/s)、Q_max (m2/s)。"""
    rows = []
    for ln in open(path):
        p = ln.split()
        if len(p) < 9 or ':' not in p[0]:
            continue
        h, m, s = p[0].split(':')
        rows.append([int(h) * 3600 + int(m) * 60 + float(s), float(p[2]), float(p[6]), float(p[7]), float(p[8])])
    return np.array(rows)


def alphas(mask):
    """流域平均の遮断率: 分布ファイルの値(正)と、帯が (ish − 1) 列ずれて受け取った場合(退行)。"""
    a = load('Chichibu_100m_icalpha.txt')
    _, _, iwh, _ = window(mask)
    i = np.arange(1, NX + 1)
    shifted = ALPHA_MAX * np.clip(i - iwh[0], 0, None) / (NX - 1)   # 帯の列 i が受け取った値 = α(i − (ish − 1))
    v = mask > 0
    return a, shifted, a[v].mean(), np.tile(shifted, (NY, 1))[v].mean()


def setup(mask):
    a, shifted, abar, abar_s = alphas(mask)
    rw = load('Chichibu_100m_river_flowline.txt')
    wx, wy, iwh, jwh = window(mask)

    fig = F.plt.figure(figsize=(11.0, 9.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.75, 1.0], width_ratios=[1.35, 1.0], hspace=0.30, wspace=0.22)
    ax = fig.add_subplot(gs[0, :])
    bx = fig.add_subplot(gs[1, 0])
    cx = fig.add_subplot(gs[1, 1])

    # (a) 格子全体(列 i が右、行 j が下。原点 (1, 1) は北西の隅)
    ext = (0.5, NX + 0.5, NY + 0.5, 0.5)
    inside = np.where(mask > 0, a, np.nan)
    outside = np.where(mask > 0, np.nan, a)
    cmap = F.plt.get_cmap('Greens')
    ax.imshow(outside, extent=ext, cmap=cmap, vmin=-0.4, vmax=1.6, alpha=0.35, interpolation='nearest', aspect='equal')
    im = ax.imshow(inside, extent=ext, cmap=cmap, vmin=0.0, vmax=0.8, interpolation='nearest', aspect='equal')
    jj, ii = np.where((rw > 0) & (mask > 0))
    ax.plot(ii + 1, jj + 1, ls='none', marker='s', ms=0.6, color=F.WATER_LINE, mew=0)
    ax.contour(np.arange(1, NX + 1), np.arange(1, NY + 1), mask, levels=[0.5], colors=[F.TEXT2], linewidths=0.6)
    F.rect(ax, iwh[0] - 0.5, jwh[0] - 0.5, iwh[1] - iwh[0] + 1, jwh[1] - jwh[0] + 1, 'none', ec=F.TEXT, lw=1.0,
           zorder=4, ls=(0, (4, 3)))
    ax.set_xlim(0.5, NX + 0.5)
    ax.set_ylim(NY + 0.5, 0.5)
    for (pi, pj) in ((1, 1), (iwh[0], jwh[0])):
        ax.plot([pi], [pj], marker='o', ms=6, color=F.SERIES[1], mec='white', zorder=6, clip_on=False)
    ax.annotate('', xy=(iwh[0] - 2, jwh[0] - 1), xytext=(4, 2),
                arrowprops=dict(arrowstyle='-|>', color=F.SERIES[1], lw=1.2, shrinkA=0, shrinkB=0, mutation_scale=10))
    F.label(ax, 6, 22, T('原点 (1, 1)', 'origin (1, 1)'), ha='left', va='top')
    F.label(ax, iwh[0] + 3, jwh[0] + 3, T('確保範囲の原点 (%d, %d)' % (iwh[0], jwh[0]),
                                         'origin of the allocated extent (%d, %d)' % (iwh[0], jwh[0])), ha='left', va='top')
    F.label(ax, 40, 6, T('退行では、ここまで (%d 列・%d 行) ずれた' % (iwh[0] - 1, jwh[0] - 1),
                         'the regression shifted the map by this (%d columns, %d rows)' % (iwh[0] - 1, jwh[0] - 1)),
            ha='left', va='bottom', color=F.SERIES[1], fontsize=7.5)
    F.label(ax, iwh[1] - 3, jwh[1] - 3, T('確保範囲 = 計算の窓(列 %d〜%d・行 %d〜%d)± ハロ 2' % (wx + wy),
                                         'allocated extent = computed window (columns %d–%d, rows %d–%d) ± halo 2' % (wx + wy)),
            ha='right', va='bottom')
    F.label(ax, 300, 150, T('流域(有効セル)', 'basin (active cells)'), ha='center', va='center')
    F.label(ax, 210, 262, T('河道のセル', 'channel cells'), ha='center', va='center', color=F.WATER_LINE)
    ax.set_xlabel(T('列 i(東へ)', 'column i (east)'))
    ax.set_ylabel(T('行 j(南へ)', 'row j (south)'))
    ax.set_title(T('(a) 格子 560 × 300(Δx = 100 m)と遮断率 α の分布', '(a) Grid 560 × 300 (Δx = 100 m) and the map of α'))
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    cb.set_label(T('遮断率 α', 'interception ratio α'))
    cb.outline.set_visible(False)

    # (b) 列方向の α。正しい分布と、帯が (ish − 1) 列ずれて受け取った分布
    i = np.arange(1, NX + 1)
    F.band(bx, wx[0] - 0.5, wx[1] + 0.5, axis='x')
    bx.plot(i, a[0], color=F.THEORY, lw=1.8, label=T('分布ファイル α(i) = 0.8 (i − 1)/(nx − 1)',
                                                     'map file α(i) = 0.8 (i − 1)/(nx − 1)'))
    m = i >= iwh[0]
    bx.plot(i[m], shifted[m], color=F.SERIES[1], lw=1.6, ls=(0, (5, 3)),
            label=T('窓の原点ぶんずれた場合 α(i − %d)' % (iwh[0] - 1), 'shifted by the window origin, α(i − %d)' % (iwh[0] - 1)))
    for val, col, txt, dy in ((abar, F.THEORY, T('流域平均 %.3f', 'basin mean %.3f'), 0.02),
                              (abar_s, F.SERIES[1], T('流域平均 %.3f', 'basin mean %.3f'), -0.06)):
        bx.plot([wx[0], wx[1]], [val, val], color=col, lw=0.9, ls=':')
        F.note(bx, wx[1] - 4, val + dy, txt % val, ha='right', color=F.TEXT2)
    F.note(bx, (wx[0] + wx[1]) / 2, 0.84, T('計算の窓', 'computed window'), ha='center')
    bx.set_xlim(0, NX + 1)
    bx.set_ylim(0, 0.9)
    bx.set_xlabel(T('列 i', 'column i'))
    bx.set_ylabel(T('遮断率 α', 'interception ratio α'))
    bx.set_title(T('(b) 列方向の遮断率', '(b) Interception ratio along the columns'))
    bx.legend(loc='lower right')
    F.grid(bx)

    # (c) 降雨。折れ線と、計算が 1 分ごとに保つ強度
    tm = np.linspace(0, 60, 601)
    cx.plot(tm, intensity(tm * 60), color=F.THEORY, lw=1.6, label=T('与えた強度(折れ線)', 'given intensity (piecewise linear)'))
    tk = np.arange(0, 3600, DT_PRUPDATE)
    held = intensity(tk + DT)
    cx.step(np.append(tk, 3600) / 60, np.append(held, held[-1]), where='post', color=F.SERIES[0], lw=1.0,
            label=T('計算が 1 分ごとに保つ強度', 'intensity held for each minute'))
    F.note(cx, 52, 120, T('総雨量 100 mm', 'total 100 mm'), ha='center')
    cx.set_xlim(0, 60)
    cx.set_ylim(0, 265)
    cx.set_xlabel(T('時刻 (分)', 'time (min)'))
    cx.set_ylabel(T('降雨強度 (mm/h)', 'rain intensity (mm/h)'))
    cx.set_title(T('(c) 流域一様の降雨', '(c) Rain, uniform over the basin'))
    cx.legend(loc='upper right')
    F.grid(cx)
    F.save(fig, 'setup.webp')


def result(mask):
    _, _, abar, abar_s = alphas(mask)
    run = read_log(os.path.join(HERE, 'result', 'Log.txt'))
    ref = read_log(os.path.join(HERE, 'reference', 'Log.txt'))
    fig, axs = F.figure(2, 2, width=11.0, height=7.4, gridspec_kw=dict(wspace=0.26, hspace=0.42))
    (ax, bx), (cx, dx) = axs

    # (a) 領域平均の貯留高 S と、有効雨量の水収支
    tt = np.linspace(0, 3600, 361)
    ax.plot(tt / 60, (1 - abar_s) * rain_exact(tt), color=F.SERIES[1], lw=1.4, ls=(0, (5, 3)),
            label=T('(1 − ᾱ) P、窓の原点ぶんずれた α', '(1 − ᾱ) P, α shifted by the window origin'))
    ax.plot(tt / 60, (1 - abar) * rain_exact(tt), color=F.THEORY, lw=1.4, label=T('(1 − ᾱ) P、正しい α', '(1 − ᾱ) P, correct α'))
    ax.plot(ref[:, 0] / 60, ref[:, 1] * 1000, ls='none', marker='o', ms=9, mfc='none', mec=F.TEXT2, mew=1.0,
            label='reference')
    ax.plot(run[:, 0] / 60, run[:, 1] * 1000, ls='none', marker='o', ms=4.5, color=F.SERIES[0], label=T('計算', 'run'))
    s_end = (1 - abar_s) / (1 - abar) - 1
    F.note(ax, 58, (1 - abar_s) * 100 + 1.5, '+%.0f %%' % (100 * s_end), ha='right', va='bottom', color=F.TEXT2)
    ax.set_xlim(0, 62)
    ax.set_ylim(0, 75)
    ax.set_xlabel(T('時刻 (分)', 'time (min)'))
    ax.set_ylabel(T('領域平均の貯留高 S (mm)', 'domain-mean storage S (mm)'))
    ax.set_title(T('(a) 貯留高と有効雨量', '(a) Storage and effective rain'))
    ax.legend(loc='upper left')
    F.grid(ax)

    # (b) S − (1 − ᾱ) P。1 分ごとに保つ強度の分だけずれ、1 時間でちょうど打ち消す
    tt = np.linspace(0, 3600, 721)
    pred = (1 - abar) * (rain_held(tt) - rain_exact(tt))
    bx.axhline(0, color=F.TEXT2, lw=0.8)
    bx.plot(tt / 60, pred, color=F.THEORY, lw=1.2, label=T('1 分ごとに保つ強度からの予測', 'prediction from the held intensity'))
    dev = run[:, 1] * 1000 - (1 - abar) * rain_exact(run[:, 0])
    bx.plot(run[:, 0] / 60, dev, ls='none', marker='o', ms=4.5, color=F.SERIES[0], label=T('計算', 'run'))
    bx.set_xlim(0, 62)
    bx.set_xlabel(T('時刻 (分)', 'time (min)'))
    bx.set_ylabel(T('S − (1 − ᾱ) P (mm)', 'S − (1 − ᾱ) P (mm)'))
    bx.set_title(T('(b) 水収支の残り', '(b) Residual of the water balance'))
    bx.legend(loc='upper center')
    F.grid(bx)

    # (c)(d) 判定する列のうち、最大水深と最大単位幅流量(reference は白抜き)
    for axx, col, name, unit, mk, ttl in (
            (cx, 2, T('最大水深 h_max', 'largest depth h_max'), 'm', 'o', T('(c) 最大水深', '(c) Largest depth')),
            (dx, 4, T('最大単位幅流量 Q_max', 'largest unit discharge Q_max'), 'm²/s', 's',
             T('(d) 最大単位幅流量', '(d) Largest unit discharge'))):
        axx.plot(ref[:, 0] / 60, ref[:, col], ls='none', marker='o', ms=9, mfc='none', mec=F.TEXT2, mew=1.0,
                 label='reference')
        axx.plot(run[:, 0] / 60, run[:, col], ls='-', lw=1.0, marker=mk, ms=4.5, color=F.SERIES[0], label=T('計算', 'run'))
        axx.set_xlim(0, 62)
        axx.set_ylim(0, None)
        axx.set_xlabel(T('時刻 (分)', 'time (min)'))
        axx.set_ylabel('%s (%s)' % (name, unit))
        axx.set_title(ttl)
        axx.legend(loc='upper left')
        F.grid(axx)
    F.save(fig, 'result.webp')

    print('alpha basin mean %.6f, shifted %.6f, ratio of (1 - alpha) %.4f' % (abar, abar_s, (1 - abar_s) / (1 - abar)))
    print('max |S - held-rain prediction| = %.3e mm' % np.max(np.abs(dev - (1 - abar) * (rain_held(run[:, 0]) - rain_exact(run[:, 0])))))


def main():
    mask = load('Chichibu_100m_basin.txt').astype(int)
    setup(mask)
    if os.path.exists(os.path.join(HERE, 'result', 'Log.txt')):
        result(mask)
    else:
        print('result/Log.txt not found; run ./Run.sh first (only the setup figure was drawn)')


if __name__ == '__main__':
    main()
