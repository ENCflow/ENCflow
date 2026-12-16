#!/usr/bin/env python3
"""test/steepwave の図: 水面の勾配の項の可変の重力 g′(f_gravity_correction = 3)の 3 つの構成。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数と関数(make_init.py)から描く。結果図は ./Run.sh の結果(result_wave_g*/probes/ の
プローブの時系列と、result_bump_g*/ の H0001・H0002)を読み、検定(Check_steepwave.py)と同じ関数(山の時刻・
山の位置・長波の走時)で同じ量を求めて、同じ許容と比べる。lake の値(すべて 0)は README の表に書く。
"""
import math
import os
import sys

import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Arc

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_init as mi  # noqa: E402
import Check_steepwave as C  # noqa: E402

G = mi.G
GCS = (0, 2, 3)
COL = {0: F.SERIES[0], 2: F.SERIES[1], 3: F.SERIES[2]}
NAME = {0: T('0(補正なし)', '0 (no correction)'),
        2: T('2(既定。$g_e = g\\cos^2\\theta$)', '2 (default; $g_e = g\\cos^2\\theta$)'),
        3: T("3($g'$)", "3 ($g'$)")}
TH = math.radians(mi.BUMP_THETA)
C0 = math.sqrt(G * math.cos(TH) * mi.BUMP_HN)          # 薄層の式の波速(斜面に沿う)
SHOW_PROBES = (0, 3, 5)                                 # 時系列を描くプローブ(P1・P4・P6)


# ---------------- 配置図 ----------------
def lake_plan(ax):
    n, dx = mi.LAKE_N, mi.LAKE_DX
    c = n * dx / 2
    ph = math.radians(mi.LAKE_PHI)
    xc = (np.arange(n) + 0.5) * dx
    X, Y = np.meshgrid(xc, xc)                          # 行 0 が南(y は北が正)
    Z = -mi.LAKE_S * ((X - c) * math.cos(ph) + (Y - c) * math.sin(ph))
    e = np.arange(n + 1) * dx
    ax.pcolormesh(e, e, (Z < 0).astype(float), cmap=ListedColormap([F.GROUND, F.WATER]),
                  vmin=0, vmax=1, shading='flat', zorder=1)
    cs = ax.contour(X, Y, Z, levels=[-20, -15, -10, -5, 5, 10, 15, 20], colors=F.GROUND_LINE,
                    linewidths=0.6, zorder=2)
    ax.clabel(cs, fmt='%+g', fontsize=6.5)
    ax.contour(X, Y, Z, levels=[0], colors=F.WATER_LINE, linewidths=1.4, zorder=3)
    ax.plot([0, n * dx, n * dx, 0, 0], [0, 0, n * dx, n * dx, 0], color=F.WALL, lw=2.2, zorder=4)
    d = np.array([math.cos(ph), math.sin(ph)])
    F.arrow(ax, tuple(np.array([c, c]) - 4 * d), tuple(np.array([c, c]) + 9 * d), lw=1.4)
    F.label(ax, c + 9.5 * d[0], c + 9 * d[1] + 1.2, T('下り向き\n(x 軸から 30°)', 'downslope\n(30° from x)'),
            ha='left', va='bottom', fontsize=7.5)
    F.label(ax, 3, 36.5, T('乾いた湖岸', 'dry shore'), fontsize=7.5)
    F.label(ax, 25, 3, T('湖(水位 0)', 'lake (level 0)'), fontsize=7.5)
    ax.set_xlim(-0.5, n * dx + 0.5)
    ax.set_ylim(-0.5, n * dx + 0.5)
    ax.set_aspect('equal')
    ax.set_anchor('N')
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('y (m、北が正)', 'y (m, north positive)'))
    ax.set_title(T('(a) lake: 急な湖岸の静止した湖(平面)', '(a) lake: lake at rest, steep shore (plan)'))
    F.note(ax, 0.0, -0.2, T('勾配 1(45°)の平面。等高線は地盤高 z (m)。周囲は壁。\n8 近傍、Δx = 1 m、マニング 0.03、60 s。値 2・3',
                             'plane of gradient 1 (45°); contours: bed z (m); walls around.\n8 neighbours, Δx = 1 m, '
                             'Manning 0.03, 60 s; settings 2, 3'), va='top', fontsize=7.5, transform=ax.transAxes)


def wave_section(ax):
    L = mi.WAVE_NX * mi.WAVE_DX
    x = np.linspace(0.0, L, 1601)
    zb = np.array([mi.wave_bed(v) for v in x])
    F.section(ax, x, zb, eta=np.zeros_like(x), zmin=-46.0, cells=False)
    ex = 200.0 * mi.WAVE_A * np.exp(-((x - mi.WAVE_XC) / mi.WAVE_SIG) ** 2)
    m = ex > 0.02
    ax.fill_between(x[m], 0.0, ex[m], color=F.WATER, lw=0, zorder=2)
    ax.plot(x[m], ex[m], color=F.WATER_LINE, lw=1.2, zorder=4)
    F.label(ax, mi.WAVE_XC, 5.6, T('初期の水位の山: 高さ 2 cm・幅 25 m(縦は 200 倍)',
                                   'initial hump of the water level: 2 cm high, 25 m wide (×200 vertically)'),
            ha='center', va='bottom', fontsize=7.5)
    for k, xp in enumerate(mi.WAVE_PROBES):
        F.probe(ax, xp, 0.0)
        ax.text(xp, 1.0 + (1.6 if k in (2,) else 0.0), str(k + 1), ha='center', va='bottom', fontsize=7.5,
                color=F.TEXT, zorder=10)
    F.label(ax, 600, 5.6, T('プローブ 1〜6(水位の時系列)', 'probes 1–6 (water-level series)'),
            ha='left', va='bottom', fontsize=7.5)
    F.dim(ax, (120, -mi.WAVE_H0), (120, 0), T('深さ 40 m', 'depth 40 m'), fontsize=7.5)
    F.label(ax, 470, -24, T('勾配 0.5(26.6°)', 'gradient 0.5 (26.6°)'), ha='left', va='center', fontsize=7.5)
    F.label(ax, 640, -12, T('深さ 4 m の浅瀬', 'shallow shelf, depth 4 m'), ha='center', va='center', fontsize=7.5)
    for xw in (0.0, L):
        ax.plot([xw, xw], [-46, 2.0], color=F.WALL, lw=2.2, zorder=5)
    ax.set_xlim(-10, L + 10)
    ax.set_ylim(-46, 12)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('高さ (m)', 'elevation (m)'))
    ax.set_title(T('(b) wave: 急な湖底を渡る長波(縦断。南北は壁、幅 32 m)',
                   '(b) wave: long wave crossing a steep lake bed (section; walls N and S, 32 m wide)'))
    F.note(ax, 0.0, -0.2, T('8 近傍、Δx = 2 m、400 × 16 セル、摩擦なし、40 s。値 0・2・3。'
                         'プローブの x = ' + '・'.join('%g' % v for v in mi.WAVE_PROBES) + ' m',
                         '8 neighbours, Δx = 2 m, 400 × 16 cells, no friction, 40 s; settings 0, 2, 3. '
                         'probe x = ' + ', '.join('%g' % v for v in mi.WAVE_PROBES) + ' m'),
           va='top', fontsize=7.5, transform=ax.transAxes)


def bump_slope(ax):
    L = mi.BUMP_NX * mi.BUMP_DX
    x = np.array([0.0, L])
    zb = np.array([mi.bump_bed(v) for v in x])
    zmin = 40.0
    ax.fill_between(x, zmin, zb, color=F.GROUND, lw=0, zorder=1)
    ax.plot(x, zb, color=F.GROUND_LINE, lw=0.9, zorder=3)
    ax.plot(x, zb + 6.0, color=F.WATER_LINE, lw=2.4, zorder=4, solid_capstyle='butt')
    xb = mi.BUMP_X0
    ax.plot([xb], [mi.bump_bed(xb) + 6.0], marker='o', ms=6, color=F.WATER_LINE, mec='white', mew=0.8, zorder=6)
    F.label(ax, xb + 25, mi.bump_bed(xb) + 30, T('山(x = 300 m)', 'hump (x = 300 m)'), ha='left', va='bottom',
            fontsize=7.5)
    F.label(ax, 20, 250, T('層: 地盤に直角な厚さ 1 m\n(線の太さは誇張)',
                                            'layer: 1 m normal to the bed\n(line width exaggerated)'),
            ha='left', va='top', fontsize=7.5)
    ax.plot([0, 0], [mi.bump_bed(0), mi.bump_bed(0) + 40], color=F.WALL, lw=2.4, zorder=5)
    F.label(ax, 8, mi.bump_bed(0) + 30, T('壁', 'wall'), ha='left', va='center', fontsize=7.5)
    F.arrow(ax, (L - 30, mi.bump_bed(L) + 30), (L + 30, mi.bump_bed(L) - 4))
    F.label(ax, L + 25, mi.bump_bed(L) + 85, T('自由流出', 'free\noutflow'), ha='right', va='bottom', fontsize=7.5)
    xa, za = 380.0, mi.bump_bed(380.0)
    ax.plot([xa, xa + 170], [za, za], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)), zorder=4)
    ax.add_patch(Arc((xa, za), 260, 260, theta1=-30, theta2=0, color=F.TEXT2, lw=0.8, zorder=4))
    F.note(ax, xa + 138, za - 42, '30°', fontsize=8)
    ax.set_xlim(-15, L + 45)
    ax.set_ylim(zmin, 560)
    ax.set_aspect('equal')
    ax.set_anchor('N')
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('高さ (m)', 'elevation (m)'))
    ax.set_title(T('(c) bump: 摩擦のない 30° の斜面(縦断)', '(c) bump: frictionless 30° slope (section)'))
    F.note(ax, 0.0, -0.3, T('4 近傍、Δx = 0.5 m、1400 × 4 セル、\n摩擦なし、6 s(3 s ごとに出力)。値 0・2・3',
                          '4 neighbours, Δx = 0.5 m, 1400 × 4 cells,\nno friction, 6 s (output every 3 s); '
                          'settings 0, 2, 3'), va='top', fontsize=7.5, transform=ax.transAxes)


def hump(s, t):
    """薄層の式の線形の解(層と一緒に動く座標): 初めの山が ±C0 で進む 2 つの半分の山に分かれる。"""
    f = lambda u: mi.BUMP_A * np.exp(-(u / mi.BUMP_SIG) ** 2)  # noqa: E731
    return 0.5 * (f(s - C0 * t) + f(s + C0 * t))


def bump_profile(ax):
    s = np.linspace(-32, 32, 1281)
    d0 = hump(s, 0.0) * 100
    ax.fill_between(s, 0, d0, color=F.WATER, lw=0, zorder=1)
    ax.plot(s, d0, color=F.WATER_LINE, lw=1.4, zorder=3, label=T('初めの山(t = 0)', 'initial hump (t = 0)'))
    for t, ls in ((3.0, (0, (2, 2))), (6.0, (0, (5, 2)))):
        ax.plot(s, hump(s, t) * 100, color=F.THEORY, lw=1.0, ls=ls, zorder=4,
                label=T('薄層の式の解 t = %g s' % t, 'thin-layer solution, t = %g s' % t))
    s6 = C0 * 6.0
    F.dim(ax, (-s6, 0.62), (s6, 0.62), T('間隔 $2\\sqrt{g\\cos\\theta\\,h_n}\\,t$ = %.1f m(t = 6 s)' % (2 * s6),
                                         'separation $2\\sqrt{g\\cos\\theta\\,h_n}\\,t$ = %.1f m (t = 6 s)' % (2 * s6)),
          fontsize=7.5)
    F.arrow(ax, (3.0, 0.32), (11.0, 0.32), lw=1.2)
    F.arrow(ax, (-3.0, 0.32), (-11.0, 0.32), lw=1.2)
    F.label(ax, 7.0, 0.36, T('下り', 'down'), ha='center', va='bottom', fontsize=7.5)
    F.label(ax, -7.0, 0.36, T('上り', 'up'), ha='center', va='bottom', fontsize=7.5)
    ax.set_xlim(-32, 32)
    ax.set_ylim(0, 1.12)
    ax.set_xlabel(T('層と一緒に動く、斜面に沿う座標 s (m。下り向きが正)',
                    'slope-parallel coordinate s moving with the layer (m, downslope positive)'))
    ax.set_ylabel(T('層厚からの増分 $h_n - 1$ m (cm)', 'excess thickness $h_n - 1$ m (cm)'))
    ax.set_title(T('(d) bump: 地盤に直角な厚さの山(高さ 1 cm・幅 4 m)',
                   '(d) bump: hump of the bed-normal thickness (1 cm high, 4 m wide)'))
    F.note(ax, -31, 1.08, T('層全体は $g\\sin\\theta$ = %.1f m/s² で加速し、6 s で斜面に沿って %.0f m 進む。\n'
                            '比べるのは 2 つの山の間隔(層の移動は打ち消される)' % (G * math.sin(TH), 0.5 * G * math.sin(TH) * 36),
                            'the whole layer accelerates at $g\\sin\\theta$ = %.1f m/s²\nand moves %.0f m along the slope '
                            'in 6 s;\nthe check uses the separation of the two humps\n(the layer motion cancels)'
                            % (G * math.sin(TH), 0.5 * G * math.sin(TH) * 36)),
           va='top', fontsize=7.5)
    ax.legend(loc='upper right', fontsize=7.5)
    F.grid(ax)


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 0.85], width_ratios=[1.0, 1.0, 1.0], hspace=0.42, wspace=0.28)
    lake_plan(fig.add_subplot(gs[0, 0]))
    wave_section(fig.add_subplot(gs[0, 1:]))
    bump_slope(fig.add_subplot(gs[1, 0]))
    bump_profile(fig.add_subplot(gs[1, 1:]))
    F.save(fig, 'setup.webp')


# ---------------- 結果図 ----------------
def probe_series(gc, k):
    d = np.loadtxt(os.path.join('result_' + mi.case_name('wave', gc), 'probes', 'probe%04d.csv' % (k + 1)),
                   delimiter=',', comments='#')
    return d[:, 1] * 60.0, d[:, 2] + d[:, 3]


def wave_times():
    """Check_steepwave.check_wave と同じ量: プローブ 1 からの山の到達時刻の差と、長波の走時。"""
    xs = mi.WAVE_PROBES
    t0 = C.wave_travel(mi.WAVE_XC, xs[0])
    ana = [C.wave_travel(xs[0], x) for x in xs]
    tp, dt = {}, {}
    for gc in GCS:
        r = 'result_' + mi.case_name('wave', gc)
        tp[gc] = [C.wave_peak(r, k + 1, t0 + a) for k, a in enumerate(ana)]
        dt[gc] = [t - tp[gc][0] for t in tp[gc]]
    return ana, tp, dt


def bump_frames(gc):
    """(t, s, h_n) を 3 s・6 s について返す(Check_steepwave.check_bump と同じ中央の行)。"""
    c = math.cos(TH)
    out = []
    for k in (1, 2):
        h = np.loadtxt(os.path.join('result_' + mi.case_name('bump', gc), 'H%04d.txt' % k))[mi.BUMP_NY // 2]
        x = (np.arange(h.size) + 0.5) * mi.BUMP_DX
        out.append((k * mi.BUMP_OUT, (x - mi.BUMP_X0) / c, h * c))
    return out


def result():
    ana, tp, dt = wave_times()
    fig = F.plt.figure(figsize=(11.0, 7.8))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.25, 1.0], hspace=0.42, wspace=0.22)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])

    # (a) プローブの水位の時系列
    for gc in GCS:
        for j, k in enumerate(SHOW_PROBES):
            t, e = probe_series(gc, k)
            a.plot(t, e * 100, color=COL[gc], lw=1.5 if gc != 3 else 1.1, ls='-' if gc != 3 else (0, (4, 2)),
                   zorder=4 if gc == 3 else 3, label=NAME[gc] if j == 0 else None)
    for j, k in enumerate(SHOW_PROBES):
        ta = tp[0][0] + ana[k]
        a.axvline(ta, color=F.THEORY, lw=0.9, ls=(0, (1, 2)), zorder=2,
                  label=T('長波の走時', 'long-wave travel time') if j == 0 else None)
        dep = -mi.wave_bed(mi.WAVE_PROBES[k])
        # P1 だけ線の左に書く(右に書くと P4 の線・文字と重なる)
        F.label(a, ta + (0.4 if j else -0.4), -0.93,
                T('P%d\n深さ %g m' % (k + 1, dep), 'P%d\ndepth %g m' % (k + 1, dep)),
                ha='left' if j else 'right', va='bottom', fontsize=7)
    F.note(a, 31.0, 1.12, T('西端の壁で\n反射した半分', 'west half\nreflected\nat the wall'), ha='center',
           va='bottom', fontsize=7)
    a.set_xlim(0, mi.WAVE_TT)
    a.set_ylim(-1.0, 2.6)
    a.set_xlabel(T('時刻 (s)', 'time (s)'))
    a.set_ylabel(T('水位 η (cm)', 'water level η (cm)'))
    a.set_title(T('(a) wave: プローブ 1・4・6 の水位', '(a) wave: water level at probes 1, 4 and 6'))
    a.legend(loc='upper left', fontsize=7.5)
    F.grid(a)

    # (b) 到達時刻の差の、長波の走時に対する比
    xs = np.array(mi.WAVE_PROBES[1:])
    F.band(b, 1 - C.TOL_WAVE_ANA, 1 + C.TOL_WAVE_ANA, label=T('3 の許容 ±2 %', 'tolerance for 3, ±2 %'))
    b.axhline(1.0, color=F.THEORY, lw=1.0, zorder=2, label=T('長波の走時 $\\int dx/\\sqrt{gh}$',
                                                             'long-wave travel time $\\int dx/\\sqrt{gh}$'))
    mk = {0: dict(marker='o', ms=8, mfc='none', mew=1.4), 2: dict(marker='s', ms=5), 3: dict(marker='o', ms=4)}
    for gc in GCS:
        r = np.array(dt[gc][1:]) / np.array(ana[1:])
        b.plot(xs, r, color=COL[gc], lw=1.0, zorder=4, label=NAME[gc], **mk[gc])
    eref = max(abs(dt[3][k] / dt[0][k] - 1.0) for k in range(1, len(mi.WAVE_PROBES)))
    F.note(b, 418, 1.112, T('3 と 0 の差の最大 %.2f %%(許容 %.1f %%)' % (100 * eref, 100 * C.TOL_WAVE_REF),
                            'largest difference of 3 from 0: %.2f %% (tolerance %.1f %%)'
                            % (100 * eref, 100 * C.TOL_WAVE_REF)), va='top', fontsize=7.5)
    b.set_xticks(xs)
    b.set_xticklabels(['%g\n(%g)' % (v, -mi.wave_bed(v)) for v in xs], fontsize=7.5)
    b.set_xlim(410, 562)
    b.set_ylim(0.915, 1.115)
    b.set_xlabel(T('プローブの x (m)(括弧は深さ m)', 'probe x (m) (depth in m in brackets)'))
    b.set_ylabel(T('到達時刻の差 / 長波の走時', 'arrival-time difference / long-wave travel time'))
    b.set_title(T('(b) wave: プローブ 1 からの到達時刻の差', '(b) wave: arrival time after probe 1'))
    b.legend(loc='lower right', fontsize=7, ncol=2)
    F.grid(b)

    # (c) bump: 6 s の厚さの山(2 つの山の中点を原点に)
    s = np.linspace(-32, 32, 1281)
    c.plot(s, hump(s, 6.0) * 100, color=F.THEORY, lw=1.1, ls=(0, (5, 2)), zorder=5,
           label=T('薄層の式の解(線形)', 'thin-layer solution (linear)'))
    for gc in GCS:
        t, sc, hn = bump_frames(gc)[1]
        pk = C.bump_peaks(hn, sc)
        mid = 0.5 * (pk[0] + pk[1])
        m = np.abs(sc - mid) <= 34
        c.plot(sc[m] - mid, (hn[m] - mi.BUMP_HN) * 100, color=COL[gc], lw=1.4, zorder=4, label=NAME[gc])
    c.set_xlim(-32, 32)
    c.set_ylim(-0.12, 0.92)
    c.set_xlabel(T('2 つの山の中点からの、斜面に沿う距離 (m。下り向きが正)',
                   'slope-parallel distance from the midpoint of the two humps (m, downslope positive)'))
    c.set_ylabel(T('層厚からの増分 $h_n - 1$ m (cm)', 'excess thickness $h_n - 1$ m (cm)'))
    c.set_title(T('(c) bump: t = 6 s の 2 つの山', '(c) bump: the two humps at t = 6 s'))
    c.legend(loc='upper center', fontsize=7.5, ncol=2)
    F.grid(c)

    # (d) bump: 間隔の広がる速さの、薄層の式に対する比
    F.band(d, 1 - C.TOL_BUMP, 1 + C.TOL_BUMP, label=T('3 の許容 ±2 %', 'tolerance for 3, ±2 %'))
    expect = {0: 1 / math.cos(TH) ** 2, 2: 1 / math.cos(TH), 3: 1.0}
    for j, gc in enumerate(GCS):
        d.plot([j - 0.28, j + 0.28], [expect[gc]] * 2, color=F.THEORY, lw=1.2, zorder=4,
               label=T('理屈($1/\\cos^2\\theta$・$1/\\cos\\theta$・1)', 'expected ($1/\\cos^2\\theta$, $1/\\cos\\theta$, 1)')
               if j == 0 else None)
    for j, gc in enumerate(GCS):
        (t1, s1, h1), (t2, s2, h2) = bump_frames(gc)
        p1, p2 = C.bump_peaks(h1, s1), C.bump_peaks(h2, s2)
        ratio = ((p2[1] - p2[0]) - (p1[1] - p1[0])) / mi.BUMP_OUT / (2 * C0)
        d.plot([j], [ratio], marker='o', ms=8, color=COL[gc], ls='none', zorder=5, label=NAME[gc])
        F.label(d, j + 0.1, ratio + 0.012, '%.3f' % ratio, ha='left', va='bottom', fontsize=7.5)
    d.set_xticks(range(len(GCS)))
    d.set_xticklabels([str(gc) for gc in GCS])
    d.set_xlim(-0.6, 2.6)
    d.set_ylim(0.95, 1.42)
    d.set_xlabel('f_gravity_correction')
    d.set_ylabel(T('間隔の広がる速さ / $2\\sqrt{g\\cos\\theta\\,h_n}$', 'separation speed / $2\\sqrt{g\\cos\\theta\\,h_n}$'))
    d.set_title(T('(d) bump: 2 つの山の間隔の広がる速さ', '(d) bump: speed at which the humps separate'))
    d.legend(loc='upper right', fontsize=7.5)
    F.grid(d, axis='y')
    F.save(fig, 'result.webp')


def main():
    os.chdir(HERE)
    setup()
    if all(os.path.isdir('result_' + mi.case_name(cfg, gc)) for cfg, gc in mi.CASES):
        result()
    else:
        print(T('result_<case>/ がないので結果図は描かない(先に ./Run.sh)', 'no result_<case>/, so no result figure (run ./Run.sh first)'))


if __name__ == '__main__':
    main()
