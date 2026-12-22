#!/usr/bin/env python3
"""test/wfshoal の図: 勾配 1/80 の海浜断面での沿岸の波浪場(浅水変形・屈折・砕波・非定常・沖の時系列)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result_shoal.webp・figs/result_brk.webp・
                          figs/result_time.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の地形(z.txt)と param*.txt の値から描く。結果図は ./Run.sh の結果(result*/ の bil と
wavefield.csv)を読み、Check_wfshoal.py の関数(分散関係・散逸の式・離散の定常解の漸化式)で判定と同じ
量を組み立てて描く。岸沿いの 8 行はビット一致なので、Check と同じく北の行 j = 1 を使う。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from Check_wfshoal import (NX, NY, DX, XS, SLOPE, G, RHO, GAMMA, GAMMAX, depth, read_bil,  # noqa: E402
                           read_csv, celerity, wave_cells, d_baldock, d_janssen, d_friction, recursion)

XC = (np.arange(NX) + 0.5) * DX           # セル中心の x (m)
S = F.SERIES
FLOOR = 1e-10                             # 対数軸の下端(差 0 をここに描く)


def res(tag):
    return os.path.join(HERE, 'result' if tag == 'base' else 'result_' + tag)


def bil(tag, name):
    return np.array(read_bil(os.path.join(res(tag), name))[0])     # 北の行 j = 1


def pval(tag, key, default=None):
    """param*.txt の key の値(数値)。"""
    fn = os.path.join(HERE, 'param.txt' if tag == 'base' else 'param_%s.txt' % tag)
    with open(fn) as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*([^!]+)' % re.escape(key), line)
            if m:
                return float(m.group(1).split(',')[0].replace('d', 'e'))
    return default


def series(tag='base'):
    """param の wf_val(1:5,k): 時刻 (min)・H_m0・周期・進行方向・方向分散。"""
    fn = os.path.join(HERE, 'param.txt' if tag == 'base' else 'param_%s.txt' % tag)
    rows = []
    with open(fn) as f:
        for line in f:
            m = re.match(r'\s*wf_val\(1:5,\s*\d+\)\s*=\s*([^!]+)', line)
            if m:
                rows.append([float(v) for v in m.group(1).split(',')])
    return rows


def logclip(v):
    v = np.asarray(v, float)
    return np.where(v > FLOOR, v, FLOOR)


# ---------------------------------------------------------------- 配置図
def setup():
    z = np.loadtxt(os.path.join(HERE, 'z.txt'))[0]
    xs = float(np.interp(0.0, z, XC))                # 汀線(z = 0)
    slope = (z[1] - z[0]) / DX
    L, W = NX * DX, NY * DX
    cells = wave_cells()
    iw = cells[-1]                                   # 最後の波浪セル(h > wf_hmin)
    i1 = max(i for i in cells if depth(i) >= 1.0)    # 屈折の比較の岸側の端(h >= 1 m)
    hmin = pval('base', 'wf_hmin', 0.1)

    fig = F.plt.figure(figsize=(11.0, 6.9))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.45], width_ratios=[2.25, 1.0, 1.0], hspace=0.42,
                          wspace=0.28)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[1, 2])

    # (a) 平面(北が上。縦を 3 倍に誇張)
    ex = 3.0
    F.rect(a, 0, 0, xs, W, F.WATER, zorder=1)
    F.rect(a, xs, 0, L - xs, W, F.GROUND, zorder=1)
    F.rect(a, 0, W - DX, (iw) * DX, DX, F.WINDOW, zorder=2)
    F.label(a, 560, W - DX / 2, T('判定に使う北の行 j = 1(8 行がビット一致であることも判定)',
                                  'northern row j = 1 used by the checks (the 8 rows must also be bit-identical)'),
            ha='center', va='center')
    for y in (0.0, W):
        a.plot([0, L], [y, y], color=F.WALL, lw=1.3, ls=(0, (4, 2)), zorder=4)
    F.note(a, 1190, W + 4, T('北・南: 側方 Neumann', 'N and S: lateral Neumann'), ha='right', va='bottom')
    a.plot([0, 0], [0, W], color=F.FLOW, lw=2.2, zorder=4)
    for y0 in (14, 34, 54):
        F.arrow(a, (12, y0), (122, y0), color=F.FLOW, lw=1.3)
    F.label(a, 135, 34, T('沖の波(構成ごとの向きは (d))', 'offshore waves (direction per configuration in (d))'),
            ha='left', va='center')
    F.note(a, 0, W + 4, T('西: 入射の辺', 'W: incident side'), ha='left', va='bottom')
    a.axvline(xs, color=F.GROUND_LINE, lw=0.9, zorder=3)
    F.note(a, xs + 8, W / 2 - 6, T('陸\n(吸収)', 'land\n(absorbing)'), ha='left', va='center')
    F.dim(a, (0, -14), (xs, -14), T('汀線まで %.0f m(%d × %d セル, Δx = Δy = %.0f m)' % (xs, NX, NY, DX),
                                    '%.0f m to the shoreline (%d × %d cells, Δx = Δy = %.0f m)' % (xs, NX, NY, DX)))
    a.set_xlim(-20, L + 10)
    a.set_ylim(-24, W + 14)
    a.set_aspect(ex)
    a.set_yticks([0, 40, 80])
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面(縦を 3 倍に誇張)', '(a) Plan (vertical scale ×3)'))

    # (b) 岸沖の断面
    zmin = F.section(b, XC, z, eta=np.where(z < 0, 0.0, np.nan), zmin=-15.0, cells=False)
    F.dim(b, (XC[0], 0.0), (XC[0], z[0]), T('%.2f m' % -z[0], '%.2f m' % -z[0]), offset=(70, 0))
    F.label(b, 330, (330 - xs) * slope - 1.6, T('勾配 1/%.0f' % (1 / slope), 'slope 1/%.0f' % (1 / slope)),
            ha='left', va='center')
    F.dim(b, (0, 2.3), (iw * DX, 2.3), T('波浪セル h > %.1f m(i ≤ %d)' % (hmin, iw),
                                         'wave cells h > %.1f m (i ≤ %d)' % (hmin, iw)))
    F.dim(b, (0, 0.9), (i1 * DX, 0.9), T('屈折の比較 h ≥ 1 m(i ≤ %d)' % i1, 'refraction compared h ≥ 1 m (i ≤ %d)' % i1))
    F.rect(b, 900, -3.2, L - 900 - 5, 4.0, 'none', ec=F.TEXT2, lw=0.8, zorder=6, ls=(0, (2, 2)))
    F.note(b, 1190, -3.5, T('(c) の範囲', 'range of (c)'), ha='right', va='top')
    b.set_xlim(0, L)
    b.set_ylim(zmin, 3.4)
    b.set_yticks(np.arange(-15, 1, 5))
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 z (m)', 'elevation z (m)'))
    F.grid(b)
    b.set_title(T('(b) 岸沖の断面(静水位 0 m、流れなし)', '(b) Cross-shore section (still water 0 m, no flow)'))

    # (c) 汀線の近くの拡大(ラスタの階段)
    m = XC >= 880
    F.section(c, XC[m], z[m], eta=np.where(z[m] < 0, 0.0, np.nan), zmin=-3.2, cells=True)
    xb1 = i1 * DX                     # i1 と i1 + 1 の境
    xbw = iw * DX                     # iw と iw + 1 の境
    for xb in (xb1, xbw):
        c.plot([xb, xb], [-3.2, 1.0], color=F.TEXT2, lw=0.9, ls=(0, (3, 2)), zorder=6)
    F.label(c, xb1 - 4, 0.8, 'h = 1 m', ha='right', va='center')
    F.label(c, xbw - 4, 0.4, 'h = %.1f m' % hmin, ha='right', va='center')
    F.label(c, xs + 4, 0.95, T('汀線', 'shoreline'), ha='left', va='center')
    c.set_xlim(900, L - 5)
    c.set_ylim(-3.2, 1.3)
    c.set_xticks([900, 1000, 1100])
    c.set_xlabel('x (m)')
    c.set_ylabel(T('標高 z (m)', 'elevation z (m)'))
    F.grid(c)
    c.set_title(T('(c) 汀線の近く(セルの階段)', '(c) Near the shoreline (cells)'))

    # (d) 構成ごとの沖の波の進行方向(東 = 0°、反時計回り)
    th_shoal = pval('shoal', 'wf_dir')
    th_refr = pval('refr', 'wf_dir')
    ser = series('base')
    th0, th1 = ser[0][3], ser[1][3]
    d.set_aspect('equal')
    d.add_patch(F.plt.Circle((0, 0), 1.0, fc='none', ec=F.GRID, lw=0.8))
    d.plot([-1.15, 1.15], [0, 0], color=F.GRID, lw=0.6)
    d.plot([0, 0], [-1.15, 1.15], color=F.GRID, lw=0.6)
    F.rect(d, 1.22, -1.3, 0.25, 2.6, F.GROUND, zorder=1)
    F.note(d, 1.345, 0.0, T('岸', 'shore'), ha='center', va='center', rotation=90 if F.EN else 0)

    def ray(th, r, color, lw=1.5):
        t = math.radians(th)
        F.arrow(d, (0, 0), (r * math.cos(t), r * math.sin(t)), color=color, lw=lw)

    ray(th_shoal, 1.0, S[0])
    ray(th_refr, 1.0, S[1])
    ray(th0, 0.8, S[2], lw=1.2)
    ray(th1, 0.8, S[2], lw=1.2)
    dth = (th1 - th0 + 540.0) % 360.0 - 180.0         # 短い向きの差(+40°)
    tt = np.radians(th0 + np.linspace(0.0, dth, 40))
    d.plot(0.62 * np.cos(tt), 0.62 * np.sin(tt), color=S[2], lw=1.0, ls=(0, (2, 1.5)))
    d.plot([], [], color=S[0], lw=1.5, label=T('%.0f°: shoal・brk・brkjb・\n    unst・rt1・rt2' % th_shoal,
                                               '%.0f°: shoal, brk, brkjb,\n    unst, rt1, rt2' % th_shoal))
    d.plot([], [], color=S[1], lw=1.5, label=T('%.0f°: refr・refr80' % th_refr, '%.0f°: refr, refr80' % th_refr))
    d.plot([], [], color=S[2], lw=1.2, label=T('基本: %.0f° → %.0f°(%.0f → %.0f 分、\n    0° をまたぐ短い向き)'
                                               % (th0, th1, ser[0][0], ser[1][0]),
                                               'base: %.0f° → %.0f° (%.0f → %.0f min,\n    the short way across 0°)'
                                               % (th0, th1, ser[0][0], ser[1][0])))
    F.note(d, 0.0, 1.2, T('北 90°', 'N 90°'), ha='center', va='bottom')
    F.note(d, 1.05, 0.07, '0°', ha='left', va='bottom')
    d.set_xlim(-1.3, 1.5)
    d.set_ylim(-2.35, 1.45)
    d.axis('off')
    d.legend(loc='lower center', bbox_to_anchor=(0.5, -0.02), handlelength=1.6)
    d.set_title(T('(d) 進行方向(東から反時計回り)', '(d) Direction of travel\n(counterclockwise from east)'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 浅水変形と屈折
def shoal_values():
    """shoal の計算・離散の定常解・線形理論(Check_wfshoal.py shoal と同じ組み立て)。"""
    sig = 2.0 * math.pi / pval('shoal', 'wf_trep')
    h0 = pval('shoal', 'wf_hm0')
    e0 = RHO * G * h0 * h0 / 8.0
    cells, es, cgs, _ = recursion(e0, sig, lambda e, k, h: 0.0, lambda h: RHO * G * (GAMMA * h) ** 2 / 8.0)
    wh = bil('shoal', 'Wh0001.bil')
    n = len(cells)
    href = np.sqrt(8.0 * np.array(es) / (RHO * G))
    hlin = h0 * np.sqrt(cgs[0] / np.array(cgs))
    hgam = GAMMA * np.array([depth(i) for i in cells])
    hth = np.minimum(hlin, hgam)
    sat = hlin >= hgam
    return dict(n=n, wh=wh, href=href, hlin=hlin, hgam=hgam, hth=hth, sat=sat)


def refr_values(tag):
    """refr の波向・波高と Snell の法則・H0 Ks Kr(h >= 1 m。Check_wfshoal.py refr と同じ)。"""
    sig = 2.0 * math.pi / pval(tag, 'wf_trep')
    h0 = pval(tag, 'wf_hm0')
    a0 = math.radians(pval(tag, 'wf_dir'))
    c1, cg1, _ = celerity(sig, depth(1))
    cells = wave_cells()
    wa = bil(tag, 'Wa0001.bil')
    wh = bil(tag, 'Wh0001.bil')
    ath, hth, ii = [], [], []
    for i in cells:
        h = depth(i)
        if h < 1.0:
            continue
        c, cg, _ = celerity(sig, h)
        a = math.asin(math.sin(a0) * c / c1)
        ath.append(math.degrees(a))
        hth.append(h0 * math.sqrt(cg1 / cg) * math.sqrt(math.cos(a0) / math.cos(a)))
        ii.append(i)
    ii = np.array(ii)
    return dict(i=ii, wa=wa, wh=wh, ath=np.array(ath), hth=np.array(hth), n=len(cells))


def result_shoal():
    s = shoal_values()
    r40, r80 = refr_values('refr'), refr_values('refr80')
    n = s['n']
    xw = XC[:n]
    fig, ax = F.figure(2, 3, width=11.0, height=6.9)
    fig.subplots_adjust(hspace=0.36, wspace=0.3)
    ax = ax.ravel()
    sat = s['sat']
    i_s = int(np.argmax(sat))                 # 最初の飽和セル(0 始まり)
    xsat0 = i_s * DX

    # (a) shoal の波高
    for a in (ax[0], ax[3]):
        F.rect(a, xsat0, -1e3 if a is ax[0] else FLOOR / 10, n * DX - xsat0, 2e3 if a is ax[0] else 1.0,
               F.WINDOW, zorder=0)
    ax[0].plot(*F.steps(XC[:n + 3], s['wh'][:n + 3]), color=S[0], lw=1.2, label=T('計算 H', 'model H'))
    ax[0].plot(xw, s['hlin'], color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
               label=T('線形理論 $H_0(c_{g,1}/c_g)^{1/2}$', 'linear theory $H_0(c_{g,1}/c_g)^{1/2}$'))
    ax[0].plot(xw[sat], s['hgam'][sat], color=F.THEORY, lw=1.0, ls=':', label=T('飽和 γh', 'saturation γh'))
    F.note(ax[0], xsat0 - 8, 0.22, T('飽和\n%d セル' % sat.sum(), 'saturated\n%d cells' % sat.sum()), ha='right')
    ax[0].set_xlim(0, 1120)
    ax[0].set_ylim(0, 1.8)
    ax[0].set_xlabel('x (m)')
    ax[0].set_ylabel(T('波高 H (m)', 'wave height H (m)'))
    ax[0].legend(loc='upper left')
    F.grid(ax[0])
    ax[0].set_title(T('(a) shoal: 規則波の浅水変形と飽和', '(a) shoal: shoaling and saturation'))

    # (d) shoal の相対差(対数)
    dref = np.abs(s['wh'][:n] - s['href']) / s['href']
    dth = np.abs(s['wh'][:n] - s['hth']) / s['hth']
    F.band(ax[3], FLOOR, 2e-6, label=T('許容 2e-6', 'tolerance 2e-6'))
    ax[3].plot(xw, logclip(dref), color=S[0], lw=0, marker='o', ms=2.6, label=T('離散の定常解との差', 'vs discrete steady solution'))
    ax[3].plot(xw, logclip(dth), color=S[1], lw=0, marker='x', ms=3.0, mew=0.8,
               label=T('線形理論・γh との差', 'vs linear theory / γh'))
    ax[3].set_yscale('log')
    ax[3].set_xlim(0, 1120)
    ax[3].set_ylim(FLOOR / 3, 1e-2)
    F.note(ax[3], 1110, 6e-6, T('最大 %.2e(0 は下端に描く)' % dref.max(), 'max %.2e (0 at the bottom)' % dref.max()),
           ha='right', va='center')
    ax[3].set_xlabel('x (m)')
    ax[3].set_ylabel(T('相対差 |H − H_ref|/H_ref', 'relative difference |H − H_ref|/H_ref'))
    ax[3].legend(loc='upper left')
    F.grid(ax[3])
    ax[3].set_title(T('(d) shoal: 離散解・理論との差', '(d) shoal: difference from the references'))

    # (b) refr の波向
    xr = XC[r40['i'] - 1]
    x1m = r40['i'][-1] * DX
    for a in (ax[1], ax[2], ax[4], ax[5]):
        F.rect(a, x1m, -1e3, 1200 - x1m, 2e3, '#f4f4f4', zorder=0)
    ax[1].plot(*F.steps(xw, r40['wa'][:n]), color=S[0], lw=1.1, label=T('計算 $N_θ$ = 40', 'model $N_θ$ = 40'))
    ax[1].plot(*F.steps(xw, r80['wa'][:n]), color=S[1], lw=1.1, label=T('計算 $N_θ$ = 80', 'model $N_θ$ = 80'))
    ax[1].plot(xr, r40['ath'], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('Snell の法則', "Snell's law"))
    F.note(ax[1], x1m - 8, 31, T('灰色: h < 1 m(比較しない)', 'grey: h < 1 m (not compared)'), ha='right', va='top')
    ax[1].set_xlim(0, 1120)
    ax[1].set_ylim(0, 32)
    ax[1].set_xlabel('x (m)')
    ax[1].set_ylabel(T('平均波向 θ (°)', 'mean direction θ (°)'))
    ax[1].legend(loc='lower left')
    F.grid(ax[1])
    ax[1].set_title(T('(b) refr: 30° で入る波の屈折', '(b) refr: refraction of waves entering at 30°'))

    # (c) refr の波高
    ax[2].plot(*F.steps(xw, r40['wh'][:n]), color=S[0], lw=1.1, label=T('計算 $N_θ$ = 40', 'model $N_θ$ = 40'))
    ax[2].plot(*F.steps(xw, r80['wh'][:n]), color=S[1], lw=1.1, label=T('計算 $N_θ$ = 80', 'model $N_θ$ = 80'))
    ax[2].plot(xr, r40['hth'], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label='$H_0 K_s K_r$')
    ax[2].set_xlim(0, 1120)
    ax[2].set_ylim(0.0, 0.4)
    ax[2].set_xlabel('x (m)')
    ax[2].set_ylabel(T('波高 H (m)', 'wave height H (m)'))
    ax[2].legend(loc='upper left')
    F.grid(ax[2])
    ax[2].set_title(T('(c) refr: 波高', '(c) refr: wave height'))

    # (e) 波向の差
    e40 = r40['wa'][r40['i'] - 1] - r40['ath']
    e80 = r80['wa'][r80['i'] - 1] - r80['ath']
    F.band(ax[4], -2.0, 2.0, label=T('許容 ±2°($N_θ$ = 40)', 'tolerance ±2° ($N_θ$ = 40)'))
    ax[4].plot(*F.steps(xr, e40), color=S[0], lw=1.1, label=T('$N_θ$ = 40(最大 %.2f°)' % np.abs(e40).max(),
                                                              '$N_θ$ = 40 (max %.2f°)' % np.abs(e40).max()))
    ax[4].plot(*F.steps(xr, e80), color=S[1], lw=1.1, label=T('$N_θ$ = 80(最大 %.2f°)' % np.abs(e80).max(),
                                                              '$N_θ$ = 80 (max %.2f°)' % np.abs(e80).max()))
    ax[4].axhline(0.0, color=F.THEORY, lw=0.8)
    F.note(ax[4], 20, -2.6, T('比 %.3f(< 0.65)' % (np.abs(e80).max() / np.abs(e40).max()),
                              'ratio %.3f (< 0.65)' % (np.abs(e80).max() / np.abs(e40).max())), ha='left', va='center')
    ax[4].set_xlim(0, 1120)
    ax[4].set_ylim(-3, 3)
    ax[4].set_xlabel('x (m)')
    ax[4].set_ylabel(T('計算 − Snell (°)', 'model − Snell (°)'))
    ax[4].legend(loc='upper left')
    F.grid(ax[4])
    ax[4].set_title(T('(e) refr: 波向の差', '(e) refr: direction error'))

    # (f) 波高の差
    f40 = (r40['wh'][r40['i'] - 1] - r40['hth']) / r40['hth'] * 100
    f80 = (r80['wh'][r80['i'] - 1] - r80['hth']) / r80['hth'] * 100
    F.band(ax[5], -1.0, 1.0, label=T('許容 ±1 %($N_θ$ = 40)', 'tolerance ±1 % ($N_θ$ = 40)'))
    ax[5].plot(*F.steps(xr, f40), color=S[0], lw=1.1, label=T('$N_θ$ = 40(最大 %.2f %%)' % np.abs(f40).max(),
                                                              '$N_θ$ = 40 (max %.2f %%)' % np.abs(f40).max()))
    ax[5].plot(*F.steps(xr, f80), color=S[1], lw=1.1, label=T('$N_θ$ = 80(最大 %.2f %%)' % np.abs(f80).max(),
                                                              '$N_θ$ = 80 (max %.2f %%)' % np.abs(f80).max()))
    ax[5].axhline(0.0, color=F.THEORY, lw=0.8)
    F.note(ax[5], 20, -1.3, T('比 %.3f(< 0.65)' % (np.abs(f80).max() / np.abs(f40).max()),
                              'ratio %.3f (< 0.65)' % (np.abs(f80).max() / np.abs(f40).max())), ha='left', va='center')
    ax[5].set_xlim(0, 1120)
    ax[5].set_ylim(-1.5, 1.5)
    ax[5].set_xlabel('x (m)')
    ax[5].set_ylabel(T('(計算 − 理論)/理論 (%)', '(model − theory)/theory (%)'))
    ax[5].legend(loc='upper left')
    F.grid(ax[5])
    ax[5].set_title(T('(f) refr: 波高の差', '(f) refr: wave-height error'))
    F.save(fig, 'result_shoal.webp')


# ---------------------------------------------------------------- 砕波
def brk_values(tag, jb):
    """brk・brkjb の計算・離散の定常解・細かい刻みのエネルギー式(Check_wfshoal.py brk と同じ組み立て)。"""
    sig = 2.0 * math.pi / pval(tag, 'wf_trep')
    fr = 1.0 / pval(tag, 'wf_trep')
    hm0 = pval(tag, 'wf_hm0')
    e0 = RHO * G * hm0 * hm0 / 16.0
    fw = pval(tag, 'wf_fw', 0.0)
    dbr = d_janssen if jb else d_baldock

    def dtot(e, k, h):
        d = dbr(e, k, h, fr)
        if fw > 0.0:
            d += d_friction(e, k, h, sig, fw, 0.28)
        return d

    emax = lambda h: RHO * G * (GAMMAX * h) ** 2 / 8.0  # noqa: E731
    cells, es, cgs, ks = recursion(e0, sig, dtot, emax)
    n = len(cells)
    wh, wb, wu = (bil(tag, nm) for nm in ('Wh0001.bil', 'Wb0001.bil', 'Wu0001.bil'))
    es = np.array(es)
    h = np.array([depth(i) for i in cells])
    href = np.sqrt(2.0) * np.sqrt(8.0 * es / (RHO * G))
    db = np.array([dbr(es[q], ks[q], h[q], fr) for q in range(n)])
    hrms = np.sqrt(8.0 * es / (RHO * G))
    ub = hrms * sig / (2.0 * math.sqrt(2.0) * np.sinh(np.array(ks) * h))
    cap = es >= np.array([emax(hh) for hh in h]) * (1.0 - 1e-12)

    def rhs(x, f):
        hh = (XS - x) * SLOPE
        _, cg, k = celerity(sig, hh)
        return -dtot(max(f / cg, 0.0), k, hh)

    x, f = 0.5 * DX, cgs[0] * e0
    step = DX / 100
    hode = []
    for q, i in enumerate(cells):
        xi = (i - 0.5) * DX
        while x < xi - 1e-9:
            k1 = rhs(x, f)
            k2 = rhs(x + step / 2, f + step / 2 * k1)
            k3 = rhs(x + step / 2, f + step / 2 * k2)
            k4 = rhs(x + step, f + step * k3)
            f = f + step / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            x += step
        _, cg, _ = celerity(sig, h[q])
        e = min(f / cg, emax(h[q]))
        f = cg * e
        hode.append(math.sqrt(2.0) * math.sqrt(8.0 * e / (RHO * G)))
    return dict(n=n, h=h, hm0=hm0, wh=wh[:n], wb=wb[:n], wu=wu[:n], href=href, db=db, ub=ub, cap=cap,
                hode=np.array(hode), capline=math.sqrt(2.0) * GAMMAX * h)


def result_brk():
    b0 = brk_values('brk', False)
    b1 = brk_values('brkjb', True)
    n = b0['n']
    xw = XC[:n]
    fig, ax = F.figure(2, 3, width=11.0, height=6.9)
    fig.subplots_adjust(hspace=0.36, wspace=0.3)
    ax = ax.ravel()
    titles = (T('(a) brk: Baldock ら(1998)', '(a) brk: Baldock et al. (1998)'),
              T('(b) brkjb: Janssen & Battjes + 摩擦', '(b) brkjb: Janssen & Battjes + friction'))
    for q, (bb, a) in enumerate(((b0, ax[0]), (b1, ax[1]))):
        a.plot(*F.steps(xw, bb['wh']), color=S[0], lw=1.2, label=T('計算 $H_{m0}$', 'model $H_{m0}$'))
        a.plot(xw, bb['hode'], color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
               label=T('エネルギー式(Δx/100 の RK4)', 'energy balance (RK4, Δx/100)'))
        mm = xw >= 900
        a.plot(xw[mm], bb['capline'][mm], color=F.THEORY, lw=1.0, ls=':',
               label=T('上限 $\\sqrt{2}\\,γ_{max} h$', 'limit $\\sqrt{2}\\,γ_{max} h$'))
        xc_ = xw[bb['cap']]
        a.plot(xc_, bb['wh'][bb['cap']], color=S[0], lw=0, marker='o', ms=3.2, mfc='white', mew=0.9,
               label=T('上限に掛かるセル(%d)' % bb['cap'].sum(), 'cells at the limit (%d)' % bb['cap'].sum()))
        a.set_xlim(0, 1120)
        a.set_ylim(0, 2.0)
        a.set_xlabel('x (m)')
        a.set_ylabel(T('有義波高 $H_{m0}$ (m)', 'significant wave height $H_{m0}$ (m)'))
        a.legend(loc='lower left')
        F.grid(a)
        a.set_title(titles[q])

    # (c) 砕波散逸
    ax[2].plot(*F.steps(xw, b0['wb']), color=S[0], lw=1.1, label=T('計算 Wb(brk)', 'model Wb (brk)'))
    ax[2].plot(*F.steps(xw, b1['wb']), color=S[1], lw=1.1, label=T('計算 Wb(brkjb)', 'model Wb (brkjb)'))
    ax[2].plot(xw, b0['db'], color=F.THEORY, lw=0, marker='.', ms=2.5,
               label=T('式 $D_w(E)$(離散解の E)', 'formula $D_w(E)$ (discrete E)'))
    ax[2].plot(xw, b1['db'], color=F.THEORY, lw=0, marker='.', ms=2.5)
    ax[2].set_xlim(0, 1120)
    ax[2].set_ylim(0, 60)
    ax[2].set_xlabel('x (m)')
    ax[2].set_ylabel(T('砕波散逸 $D_w$ (W/m²)', 'breaking dissipation $D_w$ (W/m²)'))
    ax[2].legend(loc='upper left')
    F.grid(ax[2])
    ax[2].set_title(T('(c) 砕波散逸', '(c) Breaking dissipation'))

    # (d)(e) 離散解・式との相対差(対数)
    for q, (bb, a, nm) in enumerate(((b0, ax[3], 'brk'), (b1, ax[4], 'brkjb'))):
        dh = np.abs(bb['wh'] - bb['href']) / bb['href']
        m = bb['db'] > 1.0
        dwb = np.abs(bb['wb'][m] - bb['db'][m]) / bb['db'][m]
        dwu = np.abs(bb['wu'] - bb['ub']) / bb['ub']
        F.band(a, FLOOR, 1e-5, label=T('許容 1e-5', 'tolerance 1e-5'))
        a.plot(xw, logclip(dh), color=S[0], lw=0, marker='o', ms=2.4,
               label=T('$H_{m0}$: 離散解(最大 %.1e)' % dh.max(), '$H_{m0}$: discrete solution (max %.1e)' % dh.max()))
        a.plot(xw[m], logclip(dwb), color=S[1], lw=0, marker='x', ms=3.0, mew=0.8,
               label=T('Wb: $D_w$ > 1 W/m²(最大 %.1e)' % dwb.max(), 'Wb: $D_w$ > 1 W/m² (max %.1e)' % dwb.max()))
        a.plot(xw, logclip(dwu), color=S[2], lw=0, marker='+', ms=3.4, mew=0.8,
               label=T('Wu: $u_{rms}$ の式(最大 %.1e)' % dwu.max(), 'Wu: $u_{rms}$ formula (max %.1e)' % dwu.max()))
        a.set_yscale('log')
        a.set_xlim(0, 1120)
        a.set_ylim(FLOOR / 3, 1e-2)
        if min(dh.min(), dwb.min(), dwu.min()) <= FLOOR:
            F.note(a, 1110, 3e-6, T('0 は下端に描く', '0 drawn at the bottom'), ha='right', va='center')
        a.set_xlabel('x (m)')
        a.set_ylabel(T('相対差', 'relative difference'))
        a.legend(loc='upper left')
        F.grid(a)
        a.set_title(T('(%s) %s: 離散解・式との差' % ('de'[q], nm), '(%s) %s: difference from the references' % ('de'[q], nm)))

    # (f) エネルギー式との差
    F.band(ax[5], -2.0, 2.0, label=T('許容 ±2 %', 'tolerance ±2 %'))
    for q, (bb, nm) in enumerate(((b0, 'brk'), (b1, 'brkjb'))):
        e = (bb['wh'] - bb['hode']) / bb['hm0'] * 100
        k = int(np.argmax(np.abs(e)))
        ax[5].plot(*F.steps(xw, e), color=S[q], lw=1.1,
                   label=T('%s(最大 %.2f %%、h = %.2f m)' % (nm, abs(e[k]), bb['h'][k]),
                           '%s (max %.2f %%, h = %.2f m)' % (nm, abs(e[k]), bb['h'][k])))
    ax[5].axhline(0.0, color=F.THEORY, lw=0.8)
    ax[5].set_xlim(0, 1120)
    ax[5].set_ylim(-2.5, 2.5)
    ax[5].set_xlabel('x (m)')
    ax[5].set_ylabel(T('(計算 − エネルギー式)/$H_{m0,0}$ (%)', '(model − energy balance)/$H_{m0,0}$ (%)'))
    ax[5].legend(loc='lower left')
    F.grid(ax[5])
    ax[5].set_title(T('(f) 細かい刻みのエネルギー式との差', '(f) Difference from the fine-step balance'))
    F.save(fig, 'result_brk.webp')


# ---------------------------------------------------------------- 非定常・台帳・沖の時系列
def cg_travel(t_end, sig):
    """Check_wfshoal.py unst と同じ: 沖の端 x = 0 から群速度で t_end まで進んだ距離。"""
    t = x = 0.0
    xmax = (wave_cells()[-1] - 0.5) * DX
    while t < t_end and x < xmax:
        _, cg, _ = celerity(sig, (XS - x) * SLOPE)
        x += cg * 0.01
        t += 0.01
    return x, t


def front(e_ratio):
    """E/E_steady が 0.5 を下回る位置(直前のセルとの線形補間。Check_wfshoal.py unst と同じ)。"""
    for q in range(1, len(e_ratio)):
        if e_ratio[q] < 0.5:
            rp, rat = e_ratio[q - 1], e_ratio[q]
            return (q - 0.5) * DX + DX * (rp - 0.5) / (rp - rat)
    return None


def result_time():
    sig = 2.0 * math.pi / pval('unst', 'wf_trep')
    cells = wave_cells()
    n = len(cells)
    xw = XC[:n]
    whs = bil('brk', 'Wh0001.bil')[:n]
    dtf = pval('unst', 'dt_file')
    nout = int(round(pval('unst', 'tt') / dtf))
    fig = F.plt.figure(figsize=(11.0, 7.2))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.15], hspace=0.42, wspace=0.42)
    ax = [fig.add_subplot(gs[0, :]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1]), fig.add_subplot(gs[1, 2])]

    # (a) 前線
    x60, _ = cg_travel(dtf, sig)
    F.band(ax[0], x60 - 2 * DX, x60 + 2 * DX, label=T('許容(60 s の到達距離 ± 2 セル)', 'tolerance (60 s travel ± 2 cells)'),
           axis='x')
    for q, k in enumerate((1, 2)):
        w = bil('unst', 'Wh%04d.bil' % k)[:n]
        r = (w / whs) ** 2
        xf = front(r)
        xt, _ = cg_travel(k * dtf, sig)
        ax[0].plot(*F.steps(xw, r), color=S[q], lw=1.2,
                   label=T('t = %.0f s: 前線 %.1f m(群速度 %.1f m)' % (k * dtf, xf, xt),
                           't = %.0f s: front %.1f m (group velocity %.1f m)' % (k * dtf, xf, xt)))
        ax[0].axvline(xt, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
        F.probe(ax[0], xf, 0.5)
    ax[0].plot([], [], color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
               label=T('群速度で進んだ距離($\\int dx/c_g = t$)', 'travel distance at the group velocity ($\\int dx/c_g = t$)'))
    ax[0].axhline(0.5, color=F.TEXT2, lw=0.8, ls=':')
    ax[0].set_xlim(0, 1120)
    ax[0].set_ylim(-0.05, 1.12)
    ax[0].set_xlabel('x (m)')
    ax[0].set_ylabel(T('$E/E_{steady}$ = $(H/H_{steady})^2$', '$E/E_{steady}$ = $(H/H_{steady})^2$'))
    ax[0].legend(loc='center left', bbox_to_anchor=(0.0, 0.25))
    F.grid(ax[0])
    ax[0].set_title(T('(a) unst: 静穏から入る波の前線', '(a) unst: front of waves entering calm water'))

    # (b) 準定常の解への収束
    ts, dd = [], []
    for k in range(1, nout + 1):
        w = bil('unst', 'Wh%04d.bil' % k)[:n]
        ts.append(k * dtf)
        dd.append(np.max(np.abs(w - whs) / whs))
    dfin = np.max(np.abs(bil('unst', 'Wh9998.bil')[:n] - whs) / whs)
    _, tarr = cg_travel(1e9, sig)
    F.band(ax[1], FLOOR, 1e-5, label=T('許容 1e-5(最終出力)', 'tolerance 1e-5 (final)'))
    ax[1].plot(ts, logclip(dd), color=S[0], lw=1.0, marker='o', ms=3.2,
               label=T('準定常の解との差', 'vs quasi-steady'))
    ax[1].plot([pval('unst', 'tt')], [logclip(dfin)], color=S[1], lw=0, marker='s', ms=5, mfc='white', mew=1.0,
               label=T('最終出力 Wh9998(差 %.0f)' % dfin, 'final Wh9998 (%.0f)' % dfin))
    ax[1].axvline(tarr, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    F.label(ax[1], tarr - 10, 1e-8, '%.0f s' % tarr, ha='right', va='center')
    F.note(ax[1], 920, 3.3e-10, T('0 は下端に描く', '0 drawn at the bottom'), ha='right', va='bottom')
    ax[1].set_yscale('log')
    ax[1].set_xlim(0, 940)
    ax[1].set_ylim(FLOOR / 3, 10)
    ax[1].set_xlabel(T('時刻 t (s)', 'time t (s)'))
    ax[1].set_ylabel(T('相対差 |H − H_準定常|/H_準定常 の最大', 'max |H − H_qs|/H_qs'))
    ax[1].legend(loc='center right', bbox_to_anchor=(1.0, 0.62))
    F.grid(ax[1])
    ax[1].set_title(T('(b) unst: 準定常の解への到達', '(b) unst: reaching the steady state'))

    # (c) 累積の台帳
    F.band(ax[2], 1e-17, 1e-9, label=T('許容 1e-9', 'tolerance 1e-9'))
    for q, (tag, mk) in enumerate((('unst', 'o'), ('rt2', 's'))):
        rows = read_csv(os.path.join(res(tag), 'wavefield.csv'))
        t = [float(r['t_s']) for r in rows]
        v = [abs(float(r['imbalance_J'])) / float(r['in_J']) for r in rows]
        lab = (T('unst(通し計算。最大 %.1e)' % max(v), 'unst (straight run; max %.1e)' % max(v)) if q == 0 else
               T('rt2(100 s から再開。%d 行)' % len(v), 'rt2 (restarted at 100 s; %d rows)' % len(v)))
        ax[2].plot(t, v, color=S[q], lw=1.0 if q == 0 else 0, marker=mk, ms=3.4 if q == 0 else 6.0,
                   mfc=S[q] if q == 0 else 'none', mew=1.0, label=lab)
    ax[2].set_yscale('log')
    ax[2].set_xlim(0, 940)
    ax[2].set_ylim(1e-17, 1e-6)
    ax[2].set_xlabel(T('時刻 t (s)', 'time t (s)'))
    ax[2].set_ylabel(T('|貯留の変化 − 正味の入力| / 流入', '|change of storage − net input| / inflow'))
    ax[2].legend(loc='upper left')
    F.grid(ax[2])
    ax[2].set_title(T('(c) unst・rt2: 累積の台帳(J)', '(c) unst, rt2: cumulative ledger (J)'))

    # (d) 基本: 沖の波の進行方向の補間
    ser = series('base')
    rows = read_csv(os.path.join(res('base'), 'wavefield.csv'))
    tt = np.array([r[0] * 60.0 for r in ser])
    wrap = lambda d: (np.asarray(d, float) + 180.0) % 360.0 - 180.0   # noqa: E731  (−180〜180°)
    th = [ser[0][3]]
    for k in range(1, len(ser)):
        th.append(th[-1] + (ser[k][3] - ser[k - 1][3] + 540.0) % 360.0 - 180.0)
    ax[3].plot(tt, wrap(th), color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
               label=T('時系列の線形補間(短い向き)', 'linear interpolation of the series (short way)'))
    tr = np.array([float(r['t_s']) for r in rows])
    dr = wrap([float(r['dir_bc']) for r in rows])
    ax[3].plot(tr, dr, color=S[0], lw=0, marker='o', ms=5, label=T('更新時刻の dir_bc(wavefield.csv)',
                                                                   'dir_bc at the updates (wavefield.csv)'))
    for r, t_, d_ in zip(rows, tr, dr):
        txt = '%.2f m\n%.1f s' % (float(r['H_bc']), float(r['T_bc']))
        F.label(ax[3], t_ + 60, d_ - 1.5, txt, ha='left', va='top')
    ax[3].axhline(0.0, color=F.TEXT2, lw=0.8, ls=':')
    F.note(ax[3], 2450, -22, T('0° = 岸向きの法線(東)\n340° は −20° に描く', '0° = shore-normal (east)\n340° drawn as −20°'),
           ha='right', va='center')
    ax[3].set_xlim(-60, 2500)
    ax[3].set_ylim(-30, 42)
    ax[3].set_xticks([0, 600, 1200, 1800, 2400])
    ax[3].set_xlabel(T('時刻 t (s)', 'time t (s)'))
    ax[3].set_ylabel(T('沖の波の進行方向 (°)', 'offshore direction of travel (°)'))
    ax[3].legend(loc='upper left')
    F.grid(ax[3])
    ax[3].set_title(T('(d) 基本: 沖の波の時系列(600 s ごとに更新)', '(d) base: offshore series (updated every 600 s)'))
    F.save(fig, 'result_time.webp')


def main():
    setup()
    need = ['shoal', 'refr', 'refr80', 'brk', 'brkjb', 'unst', 'rt2', 'base']
    if all(os.path.isdir(res(t)) for t in need):
        result_shoal()
        result_brk()
        result_time()
    else:
        print('result*/ not found, so the result figures are not drawn (run ./Run.sh first)')


if __name__ == '__main__':
    main()
