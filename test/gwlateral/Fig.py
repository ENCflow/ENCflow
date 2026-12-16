#!/usr/bin/env python3
"""test/gwlateral の図: 地下水の側方流(非線形 Boussinesq)を線形化した拡散の解と比べる。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param*.txt と、make_init.py が書く data_gwlateral/ の初期水深)から描く。結果図は ./Run.sh の結果
(result/・result_strip/・result_strip_open/・result_line_open/ の Hg*.bil)を読み、検定(Check_gwlateral.py)と
同じ関数・定数で 2 次モーメントと起伏の振幅を計算する。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_gwlateral as C  # noqa: E402

STRIPS = ('strip', 'strip_open', 'line_open')
LABEL = {'strip': T('構成 2: 3 列、振り替えなし', 'config 2: 3 columns, no transfer'),
         'strip_open': T('構成 3: 3 列、振り替えあり', 'config 3: 3 columns, transfer'),
         'line_open': T('構成 4: 1 列、振り替えあり', 'config 4: 1 column, transfer')}
GG = 9.8                     # 重力加速度(&list_sysparam の gg の既定。param*.txt は指定しない)
COL = {'gauss': F.SERIES[0], 'strip': F.SERIES[1], 'strip_open': F.SERIES[2], 'line_open': F.SERIES[3]}


def nml(path):
    """param ファイルの名前 → 値の文字列(グループは区別しない。コメントを除く)。"""
    out = {}
    for line in open(path, encoding='utf-8'):
        s = line.split('!')[0].strip()
        if '=' in s and not s.startswith('&'):
            k, v = s.split('=', 1)
            out[k.strip()] = v.strip().strip("'")
    return out


def path(*a):
    return os.path.join(HERE, *a)


def r2_of(e, nx, ny):
    """起伏 e(行が j)の 2 次モーメント <r^2>(中心は領域の中央。検定と同じ)。"""
    x = np.arange(nx) + 0.5 - nx * 0.5
    y = np.arange(ny) + 0.5 - ny * 0.5
    X, Y = np.meshgrid(x, y)
    return float((e * (X * X + Y * Y)).sum() / e.sum())


def amp_of(e, nx, ny):
    """起伏 e の cos(π s/L) の成分の振幅(検定と同じ射影)。"""
    w = np.cos(math.pi * (np.arange(ny) + 0.5) / ny)
    return float(2.0 * (e * w[:, None]).sum() / (nx * ny))


def setup():
    p1 = nml(path('param.txt'))
    p2 = nml(path('param_strip.txt'))
    n = int(p1['nx'])
    dx = float(p1['dx'])
    sd0, sy0 = float(p1['sd0']), float(p1['sy0'])
    ksh = float(p1['gw_ksh_mmh']) / 1000.0 / 3600.0
    h0 = np.loadtxt(path('data_gwlateral', 'h_gauss.txt'))
    H0, A = h0.min(), h0.max() - h0.min()
    hbar = H0 / sy0
    D = ksh * hbar / sy0
    tt = float(p1['tt'])
    sig0 = math.sqrt(r2_of(h0 - H0, n, n) / 2.0)
    sig1 = math.sqrt(sig0 ** 2 + 2.0 * D * tt)

    fig = F.plt.figure(figsize=(11.0, 8.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.08], width_ratios=[1.0, 1.15, 1.25], hspace=0.36, wspace=0.28)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1:])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])
    e = fig.add_subplot(gs[1, 2])

    # (a) 構成 1 の平面
    L = n * dx
    F.rect(a, 0, 0, L, L, F.GROUND, zorder=0)
    xc = (np.arange(n) + 0.5) * dx
    a.contour(xc, xc, (h0 - H0) * 1000.0, levels=[1.0, 2.0, 3.0], colors=F.WATER_LINE, linewidths=0.8)
    th = np.linspace(0, 2 * math.pi, 200)
    a.plot(L / 2 + sig1 * np.cos(th), L / 2 + sig1 * np.sin(th), color=F.TEXT2, lw=0.9, ls=(0, (3, 2)))
    F.rect(a, 0, 0, L, L, 'none', ec=F.WALL, lw=2.4, zorder=5)
    F.label(a, L / 2, L / 2 + sig1 + 3, T('1800 s の σ = %.0f m' % sig1, 'σ = %.0f m at 1800 s' % sig1),
            ha='center', va='bottom')
    F.label(a, L / 2 + 6, L / 2 - 8, T('初期の小山\nσ = %.0f m' % sig0, 'initial mound\nσ = %.0f m' % sig0),
            ha='left', va='top')
    F.dim(a, (0, -7), (L, -7), '%g m (%d %s)' % (L, n, T('セル', 'cells')))
    F.note(a, L / 2, -14, T('太線: 無流束の壁', 'thick line: no-flux walls'), ha='center', va='top')
    a.set_xlim(-3, L + 3)
    a.set_ylim(-20, L + 3)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 構成 1 の平面(青線: 起伏 1・2・3 mm)', '(a) Plan of config 1 (blue: 1, 2, 3 mm)'))

    # (b) 構成 1 の中央の断面(地下水面の起伏は誇張)
    ex = 25.0
    eta = (h0[n // 2] - H0) / sy0          # 地下水面の盛り上がり (m)
    zt = -sd0 + hbar + ex * eta
    xs, zs = F.steps(xc, zt)
    b.fill_between(xs, -sd0, zs, color=F.WATER, lw=0, zorder=1)
    b.fill_between(xs, zs, 0.0, color=F.GROUND, lw=0, zorder=1)
    b.plot(xs, zs, color=F.WATER_LINE, lw=1.2, zorder=3)
    b.plot([0, L], [0, 0], color=F.GROUND_LINE, lw=0.9)
    F.rect(b, 0, -sd0 - 0.25, L, 0.25, F.HIGH, zorder=1)
    for xw in (0.0, L):
        b.plot([xw, xw], [-sd0 - 0.25, 0.25], color=F.WALL, lw=2.4, zorder=5)
    F.dim(b, (8, -sd0), (8, -sd0 + hbar), T('飽和帯厚 h̄ = %g m' % hbar, 'saturated thickness h̄ = %g m' % hbar),
          offset=(2, 0), ha='left')
    F.dim(b, (100, -sd0), (100, 0), 'sd0 = %g m' % sd0, offset=(2, 0), ha='left')
    F.label(b, L / 2 + 8, -sd0 + hbar + ex * eta.max() * 0.6,
            T('地下水面の盛り上がり %.0f cm\n(hg で %g mm。%g 倍に誇張)' % (eta.max() * 100, A * 1000, ex),
              'water-table mound %.0f cm\n(%g mm of hg; exaggerated %g×)' % (eta.max() * 100, A * 1000, ex)),
            ha='left', va='center')
    F.note(b, 30, -sd0 - 0.125, T('平坦な不透水の基盤', 'flat impermeable base'), ha='center', va='center', color=F.TEXT)
    F.note(b, L - 2, 0.06, T('地表(z = 0)', 'ground (z = 0)'), ha='right', va='bottom')
    b.set_xlim(-2, L + 2)
    b.set_ylim(-sd0 - 0.3, 0.35)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 構成 1 の中央の断面(sy0 = %g、K_sh = %g m/s → D = K_sh h̄ / sy0 = %g m²/s)' % (sy0, ksh, D),
                  '(b) Section through the centre of config 1 (sy0 = %g, K_sh = %g m/s → D = K_sh h̄ / sy0 = %g m²/s)'
                  % (sy0, ksh, D)))
    F.grid(b, axis='y')

    # (c) 帯の平面(構成 2・3 は 3 × 40、構成 4 は 1 × 40)。色は初期の起伏
    ny = int(p2['ny'])
    hs = np.loadtxt(path('data_gwlateral', 'h_strip.txt'))[:, 0]
    cm = F.plt.matplotlib.colors.LinearSegmentedColormap.from_list('w', ['#eaf2fd', F.WATER_LINE])
    for x0, nxs, lab in ((0.0, 3, T('構成 2・3\n3 × %d' % ny, 'configs 2, 3\n3 × %d' % ny)),
                         (5.0, 1, T('構成 4\n1 × %d' % ny, 'config 4\n1 × %d' % ny))):
        img = np.repeat(((hs - H0) / A)[:, None], nxs, axis=1)
        c.imshow(img, extent=(x0, x0 + nxs, 0, ny), origin='upper', cmap=cm, vmin=-1, vmax=1, aspect='auto', zorder=1)
        F.cellgrid(c, x0, x0 + nxs, 0, ny, color='white', lw=0.4)
        F.rect(c, x0, 0, nxs, ny, 'none', ec=F.WALL, lw=2.0, zorder=5)
        F.label(c, x0 + nxs / 2, ny + 0.8, lab, ha='center', va='bottom', bbox=None)
    F.note(c, 8.6, ny - 0.5, T('北(s = 0)\n起伏 +%g mm' % (A * 1000), 'north (s = 0)\n+%g mm' % (A * 1000)), ha='left', va='top')
    F.note(c, 8.6, 0.5, T('南(s = L)\n起伏 −%g mm' % (A * 1000), 'south (s = L)\n−%g mm' % (A * 1000)), ha='left', va='bottom')
    F.dim(c, (-1.0, 0), (-1.0, ny), 'L = %g m' % (ny * dx), rotation=90)
    c.set_xlim(-2.2, 12.5)
    c.set_ylim(-1, ny + 6)
    c.axis('off')
    c.set_title(T('(c) 帯の平面(色: 初期の起伏)', '(c) Strips (colour: initial state)'))

    # (d) 帯の初期の起伏の縦断
    s = (np.arange(ny) + 0.5) * dx
    d.plot(s, (hs - H0) * 1000.0, color=F.SERIES[0], lw=1.4, marker='o', ms=2.6)
    d.axhline(0, color=F.TEXT2, lw=0.6)
    F.note(d, 1, -1.4, T('hg = H0 + A cos(π s / L)\nH0 = %g m(飽和帯厚 %g m)\nA = %g mm' % (H0, hbar, A * 1000),
                         'hg = H0 + A cos(π s / L)\nH0 = %g m\n(saturated thickness %g m)\nA = %g mm' % (H0, hbar, A * 1000)),
           ha='left', va='top')
    d.set_xlim(0, ny * dx)
    d.set_ylim(-4.6, 4.6)
    d.set_xlabel(T('北端からの距離 s (m)', 'distance from the north end s (m)'))
    d.set_ylabel(T('地下貯留の起伏 hg − H0 (mm)', 'undulation of storage hg − H0 (mm)'))
    d.set_title(T('(d) 帯の初期の起伏(四周は無流束の壁)', '(d) Initial undulation of the strips (no-flux walls)'))
    F.grid(d)

    # (e) 壁際のセルのエッジと振り替え
    dg = float(C.DIAGRATIO)
    for k, (x0, blocked, wid, name) in enumerate((
            (0.0, set(), None, T('内部', 'interior')),
            (3.1, {'E', 'NE', 'SE'}, None, T('東の壁際の列', 'east wall column')),
            (6.2, {'E', 'W', 'NE', 'NW', 'SE', 'SW'}, None, T('1 列の帯', '1-column strip')))):
        for r in range(3):
            for q in range(3):
                inside = not ((k == 1 and q == 2) or (k == 2 and q != 1))
                F.rect(e, x0 + q * 0.9, r * 0.9, 0.9, 0.9, F.WATER if inside else F.HIGH, ec='white', lw=1.0)
        F.links(e, x0 + 1.35, 1.35, d=0.9, blocked=blocked)
        F.label(e, x0 + 1.35, 2.85, name, ha='center', va='bottom', bbox=None)
    F.note(e, 4.6, -0.15,
           T('南北の通水能(内部 = 1)\n'
             '振り替えなし: 壁際の列 1 − d/2 = %.3f、1 列の帯 1 − d = %.3f\n'
             '振り替えあり(f_gw_opening = 1): どちらも 1\n'
             '(塞がれた斜めの通過幅を軸のエッジに足す。d = gw_diagratio = 1/3)' % (1 - dg / 2, 1 - dg),
             'north–south conductance (interior = 1)\n'
             'no transfer: wall column 1 − d/2 = %.3f, 1-column strip 1 − d = %.3f\n'
             'transfer (f_gw_opening = 1): 1 for both\n'
             '(blocked diagonal widths go to the axis edges; d = gw_diagratio = 1/3)' % (1 - dg / 2, 1 - dg)),
           ha='center', va='top')
    e.set_xlim(-0.2, 9.0)
    e.set_ylim(-2.4, 3.4)
    e.set_aspect('equal')
    e.axis('off')
    e.set_title(T('(e) 8 方向のエッジ(点線と ×: 壁で塞がれる)', '(e) The 8 edges (dotted with ×: blocked by a wall)'))
    F.save(fig, 'setup.webp')


def result():
    fig, axs = F.figure(2, 2, width=11.0, height=7.6)
    (a, b), (c, d) = axs
    D = C.D

    # (a) 構成 1: 2 次モーメントの伸び
    n = C.CASES['gauss'][1]
    h0 = np.loadtxt(path('data_gwlateral', 'h_gauss.txt'))
    r20 = r2_of(h0 - h0.min(), n, n)
    ts, r2 = [0.0], [r20]
    fields = {}
    for k, t in C.frames(path('result')):
        g = np.array(C.read_bil(path('result'), k, n, n))
        ts.append(t)
        r2.append(r2_of(g - C.H0F, n, n))
        fields[t] = g
    ts, r2 = np.array(ts), np.array(r2)
    tl = np.linspace(0, ts[-1], 50)
    a.fill_between(tl, r20 + 4 * D * tl * 0.995, r20 + 4 * D * tl * 1.005, color=F.BAND, lw=0,
                   label=T('傾きの許容 ±0.5 %', 'slope tolerance ±0.5 %'))
    a.plot(tl, r20 + 4 * D * tl, color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
           label=T('理論 <r²>(0) + 4D t', 'theory <r²>(0) + 4D t'))
    a.plot(ts, r2, ls='none', marker='o', ms=5, color=COL['gauss'], mec='white', mew=0.6,
           label=T('計算(t = 0 は初期の入力)', 'computed (t = 0 is the initial input)'))
    sel = (ts >= 300 - 1e-6) & (ts <= 1800 + 1e-6)
    slope = np.polyfit(ts[sel], r2[sel], 1)[0]
    off = r2[1:] - (r20 + 4 * D * ts[1:])
    dt1 = float(nml(path('param.txt'))['dt'])
    jump = 4.0 * GG * h0.min() * dt1 ** 2       # 最初のステップの地表流の広がりの見積もり 4 g h Δt²
    F.note(a, 1800, 15, T('300〜1800 s の傾き %.6f m²/s = 4D × %.5f(判定)\n'
                          '計算 − 理論 = %+.2f〜%+.2f m²(t > 0 の全出力。判定の外)\n'
                          '最初のステップで浸透の前に地表流が 1 回動く広がり\n'
                          '4 g h Δt² = %.2f m² の程度'
                          % (slope, slope / (4 * D), off.min(), off.max(), jump),
                          'slope over 300–1800 s: %.6f m²/s = 4D × %.5f (judged)\n'
                          'computed − theory = %+.2f to %+.2f m² at every t > 0\n'
                          '(not judged): surface flow moves once before the\n'
                          'infiltration in step 1, about 4 g h Δt² = %.2f m²'
                          % (slope, slope / (4 * D), off.min(), off.max(), jump)),
           ha='right', va='bottom')
    a.set_xlim(0, 1850)
    a.set_ylim(0, 420)
    a.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    a.set_ylabel(T('2 次モーメント <r²> (m²)', 'second moment <r²> (m²)'))
    a.set_title(T('(a) 構成 1: 小山の広がり', '(a) Config 1: spreading of the mound'))
    a.legend(loc='upper left')
    F.grid(a)

    # (b) 構成 1: 全セルの起伏と中心からの距離(連続の解: ガウス形のまま広がる)
    x = np.arange(n) + 0.5 - n * 0.5
    X, Y = np.meshgrid(x, x)
    R = np.sqrt(X * X + Y * Y).ravel()
    s02 = r20 / 2.0
    A0 = (h0 - h0.min()).max()
    rr = np.linspace(0, 45, 300)
    near = R <= 45
    for m, t in enumerate((300.0, 900.0, 1800.0)):
        s2 = s02 + 2 * D * t
        b.plot(R[near], ((fields[t] - C.H0F).ravel() * 1000.0)[near], ls='none', marker='.', ms=2.2,
               color=F.SERIES[m], label=T('計算 %g s(全セル)' % t, 'computed %g s (all cells)' % t))
        b.plot(rr, A0 * 1000.0 * s02 / s2 * np.exp(-rr ** 2 / (2 * s2)), color=F.THEORY, lw=0.9,
               label=T('連続の解(ガウス形)', 'continuum solution (Gaussian)') if m == 2 else None)
    c300 = float(fields[300.0][n // 2, n // 2] - C.H0F) / (A0 * (s02 / (s02 + 2 * D * 300.0)))
    F.note(b, 16, 1.02, T('300 s の中心は連続の解の %.3f 倍\n(最初のステップの地表流の広がり。(a) の注)' % c300,
                          'centre at 300 s: %.3f × the continuum solution\n(spreading by the surface flow in step 1; see (a))' % c300),
           ha='left', va='center')
    b.set_xlim(0, 45)
    b.set_ylim(0, 1.5)
    b.set_xlabel(T('中心からの距離 r (m)', 'distance from the centre r (m)'))
    b.set_ylabel(T('起伏 hg − H0 (mm)', 'undulation hg − H0 (mm)'))
    b.set_title(T('(b) 構成 1: 起伏の分布(どの向きのセルも 1 本の線に乗る)', '(b) Config 1: profiles (cells in every direction fall on one line)'))
    b.legend(loc='upper right')
    F.grid(b)

    # (c) 帯: 起伏の振幅の減衰
    kk = math.pi / C.CASES['strip'][2]
    fw = (2 * (1 - C.DIAGRATIO / 2) + 1) / 3
    lam = {}
    for tag in STRIPS:
        rdir, nx, ny = C.CASES[tag]
        amps = [(t, amp_of(np.array(C.read_bil(path(rdir), k, nx, ny)) - C.H0F, nx, ny)) for k, t in C.frames(path(rdir))]
        tt = np.array([t for t, _ in amps])
        aa = np.array([v for _, v in amps])
        lam[tag] = math.log(aa[0] / aa[-1]) / (tt[-1] - tt[0])
        c.plot(tt, aa * 1000.0, ls='none', marker='os^'[STRIPS.index(tag)], ms=5.5 if tag != 'line_open' else 4,
               color=COL[tag], mec='white', mew=0.5, label=LABEL[tag], zorder=4)
        if tag == 'strip':
            t1, a1 = tt[0], aa[0]
        if tag == 'strip_open':
            t1o, a1o = tt[0], aa[0]
    tl = np.linspace(0, 3600, 50)
    c.plot(tl, a1o * 1000.0 * np.exp(-D * kk * kk * (tl - t1o)), color=F.THEORY, lw=1.0,
           label=T('D k²(内部の理論)', 'D k² (interior theory)'))
    c.plot(tl, a1 * 1000.0 * np.exp(-D * kk * kk * fw * (tl - t1)), color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
           label=T('D k² × %.4f(壁際の列の欠けの予測)' % fw, 'D k² × %.4f (prediction with the wall columns)' % fw))
    c.set_yscale('log')
    c.set_xlim(0, 3700)
    c.set_ylim(1.2, 4.5)
    c.set_yticks([1.5, 2, 3, 4])
    c.set_yticklabels(['1.5', '2', '3', '4'])
    c.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    c.set_ylabel(T('cos(π s/L) の振幅 (mm、対数)', 'amplitude of cos(π s/L) (mm, log)'))
    c.set_title(T('(c) 構成 2〜4: 帯の起伏の減衰(線は 600 s の点から)', '(c) Configs 2–4: decay along the strips (lines from the 600 s point)'))
    c.legend(loc='lower left')
    F.grid(c)

    # (d) 判定の比と許容
    F.band(d, 0.995, 1.005, label=T('許容 ±0.5 %', 'tolerance ±0.5 %'))
    names = [T('構成 1\n傾き / 4D', 'config 1\nslope / 4D'), T('構成 2\nλ / 予測', 'config 2\nλ / prediction'),
             T('構成 3\nλ / D k²', 'config 3\nλ / D k²'), T('構成 4\nλ / D k²', 'config 4\nλ / D k²')]
    pred = {'strip': D * kk * kk * fw, 'strip_open': D * kk * kk, 'line_open': D * kk * kk}
    eig = 2.0 * (1.0 - math.cos(kk)) / (kk * kk)            # 格子上のコサインの固有値 / k²(Δs = 1 m)
    vals = [slope / (4 * D)] + [lam[t] / pred[t] for t in STRIPS]
    vals_h = [None] + [lam[t] / (pred[t] * eig) for t in STRIPS]
    xs = np.arange(4)
    d.plot(xs, vals, ls='none', marker='o', ms=7, color=F.SERIES[0], mec='white', mew=0.6,
           label=T('判定の比', 'ratio judged'), zorder=4)
    d.plot(xs[1:], vals_h[1:], ls='none', marker='o', ms=7, mfc='none', mec=F.SERIES[1], mew=1.2,
           label=T('格子上の固有値 D k² × %.5f との比(参考)' % eig, 'ratio to the grid eigenvalue D k² × %.5f (reference)' % eig),
           zorder=5)
    for xv, v in zip(xs, vals):
        F.note(d, xv + 0.12, v, '%.5f' % v, va='center', fontsize=7.5)
    F.note(d, 1.0, 0.9932, T('構成 2 を内部の理論 D k² と比べると %.4f\n(壁際の列の欠け。図の外)' % (lam['strip'] / (D * kk * kk)),
                             'config 2 against the interior theory D k²: %.4f\n(wall-column deficit; off the scale)'
                             % (lam['strip'] / (D * kk * kk))),
           ha='center', va='bottom', fontsize=7.5)
    d.annotate('', xy=(1.0, 0.9921), xytext=(1.0, 0.9931),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8, mutation_scale=8))
    d.set_xticks(xs)
    d.set_xticklabels(names, fontsize=8)
    d.set_xlim(-0.5, 3.6)
    d.set_ylim(0.992, 1.0075)
    d.set_ylabel(T('計算 / 理論', 'computed / theory'))
    d.set_title(T('(d) 判定の値(項目 2・3)', '(d) The values judged (items 2, 3)'))
    d.legend(loc='upper right')
    F.grid(d, axis='y')
    fig.tight_layout()
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
