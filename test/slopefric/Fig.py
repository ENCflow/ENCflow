#!/usr/bin/env python3
"""test/slopefric の図: 30° の一様な斜面の雨の薄層流の等流と、掃流砂の侵食の始まり。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)と検定の定数(Check_slopefric.py)から描く。結果図は ./Run.sh の結果
(result_<case>/ の最後の出力の H・u・v・Z)を読み、検定と同じセル(辺から MARGIN セル以上、水深 HMIN 以上)・
同じ量(h / h_解析、侵食の始まりの流下距離)を、同じ許容と比べる。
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
import make_init as mi  # noqa: E402
import Check_slopefric as C  # noqa: E402

TH = math.radians(mi.THETA)
GCOL = {1: F.SERIES[0], 2: F.SERIES[1], 3: F.SERIES[2]}
GNAME = {1: T('1(水平の形)', '1 (horizontal form)'), 2: T('2(斜面に沿う。既定)', '2 (along the slope; default)'),
         3: T('3(2 + g′)', '3 (2 + g′)')}
LC = {gc: mi.sed_lc(gc) for gc in (1, 2, 3)}


def load(case, name, k):
    """出力のテキストを読み、行 0 を南端にして返す。"""
    return np.flipud(np.loadtxt(os.path.join('result_' + case, '%s%04d.txt' % (name, k))))


# ---------------------------------------------------------------- 配置図

def plan(ax, phi, title):
    L, m = mi.L, C.MARGIN * mi.DX
    ph = math.radians(phi)
    x = np.linspace(0, L, 121)
    X, Y = np.meshgrid(x, x)
    Z = 100.0 - mi.G * (X * math.cos(ph) + Y * math.sin(ph))
    F.rect(ax, 0, 0, L, L, F.GROUND)
    ax.contour(X, Y, Z, levels=np.arange(50, 100, 5), colors=F.GROUND_LINE, linewidths=0.6, zorder=2)
    F.rect(ax, m, m, L - 2 * m, L - 2 * m, F.WINDOW, zorder=1.5, alpha=0.8)
    ax.plot([0, 0, L], [L, 0, 0], color=F.WALL, lw=2.6, zorder=5, solid_joinstyle='miter')
    ax.plot([L, L], [0, L], color=F.FLOW, lw=1.2, ls=(0, (3, 2)), zorder=5)
    ax.plot([0, L], [L, L], color=F.FLOW if phi > 0 else F.WALL, lw=1.2 if phi > 0 else 2.6,
            ls=(0, (3, 2)) if phi > 0 else '-', zorder=5)
    c0 = np.array([L * 0.5, L * 0.5]) - 9 * np.array([math.cos(ph), math.sin(ph)])
    c1 = c0 + 18 * np.array([math.cos(ph), math.sin(ph)])
    ax.annotate('', xy=c1, xytext=c0, arrowprops=dict(arrowstyle='-|>', color=F.TEXT, lw=1.6, mutation_scale=12),
                zorder=7)
    if phi in mi.SED_PHIS:
        for gc in (1, 2):
            lc = LC[gc]
            if phi == 0.0:
                ax.plot([lc, lc], [0, L], color=GCOL[gc], lw=1.3, zorder=6)
            else:
                cx, cy = lc * math.cos(ph), lc * math.sin(ph)
                ax.plot([cx, cx, L], [L, cy, cy], color=GCOL[gc], lw=1.3, zorder=6)
        if phi > 0.0:
            d = C.SED_CORNER / math.cos(ph)
            ax.fill([0, 0, L - d, L, L, d], [0, d, L, L, L - d, 0], color=F.TEXT2, alpha=0.18, lw=0, zorder=3)
            ax.plot([0, L], [0, L * math.tan(ph)], color=F.TEXT2, lw=0.8, ls=(0, (1, 2)), zorder=4)
    ax.set_xlim(-3, L + 3)
    ax.set_ylim(-3, L + 3)
    ax.set_aspect('equal')
    ax.set_xticks([0, 30, 60])
    ax.set_yticks([0, 30, 60])
    ax.set_xlabel('x (m)')
    ax.set_title(title, loc='left')


def layer(c):
    """斜面の上の層の量(模式): 鉛直の水深 h と地盤に直角な水深 h cos θ、水平の速さ V と斜面に沿う速さ V_s。"""
    s, cs = math.sin(TH), math.cos(TH)
    tng = np.array([cs, -s])
    nrm = np.array([s, cs])
    p0 = np.array([0.0, 0.0])
    Ls = 6.0
    bed = np.array([p0 - 0.6 * tng, p0 + Ls * tng])
    top = bed + nrm
    c.fill([bed[0][0], bed[1][0], bed[1][0], bed[0][0]], [bed[0][1], bed[1][1], -3.6, -3.6],
           color=F.GROUND, lw=0, zorder=1)
    c.fill([bed[0][0], bed[1][0], top[1][0], top[0][0]], [bed[0][1], bed[1][1], top[1][1], top[0][1]],
           color=F.WATER, lw=0, zorder=2)
    c.plot(bed[:, 0], bed[:, 1], color=F.GROUND_LINE, lw=1.0, zorder=3)
    c.plot(top[:, 0], top[:, 1], color=F.WATER_LINE, lw=1.0, zorder=3)
    pb = p0 + 0.8 * tng
    F.dim(c, (pb[0], pb[1]), (pb[0], pb[1] + 1.0 / cs), '')
    F.label(c, pb[0] - 0.12, pb[1] + 0.6, T('鉛直の水深 h', 'vertical depth h'), ha='right', va='center')
    pn = p0 + 5.3 * tng
    q1 = pn + nrm
    F.dim(c, (pn[0], pn[1]), (q1[0], q1[1]), '')
    F.label(c, q1[0] + 0.25, q1[1] + 0.05, T('地盤に直角な\n水深 h cos θ', 'bed-normal\ndepth h cos θ'), ha='left',
            va='bottom')
    pm = p0 + 1.9 * tng + 0.45 * nrm
    vs = 2.0
    tip = pm + vs * tng
    c.annotate('', xy=tip, xytext=pm, arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.6, mutation_scale=11,
                                                      shrinkA=0, shrinkB=0), zorder=6)
    c.annotate('', xy=(pm[0] + vs * cs, pm[1]), xytext=pm,
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=1.3, mutation_scale=10, shrinkA=0, shrinkB=0),
               zorder=6)
    c.plot([tip[0], tip[0]], [pm[1], tip[1]], color=F.TEXT2, lw=0.7, ls=(0, (2, 2)), zorder=5)
    F.label(c, tip[0] - 0.25, tip[1] - 0.3, T('斜面に沿う速さ $V_s$', 'along-slope speed $V_s$'), ha='right', va='top')
    F.label(c, pm[0] + vs * cs + 0.12, pm[1] + 0.05, T('水平の速さ $V = V_s\\cos\\theta$', 'horizontal speed $V = V_s\\cos\\theta$'),
            ha='left', va='bottom')
    pa = p0 + Ls * tng
    t = np.linspace(math.pi - TH, math.pi, 30)
    c.plot(pa[0] + 1.3 * np.cos(t), pa[1] + 1.3 * np.sin(t), color=F.TEXT2, lw=0.8)
    c.plot([pa[0] - 2.2, pa[0]], [pa[1], pa[1]], color=F.TEXT2, lw=0.6, ls=(0, (2, 2)))
    F.note(c, pa[0] - 1.55, pa[1] + 0.22, 'θ', color=F.TEXT)
    F.note(c, -0.6, -4.0, T('1 は摩擦を $V$ と $h$ で、2・3 は $V_s$ と $h\\cos\\theta$ で評価する',
                            '1 evaluates the friction with $V$ and $h$, 2 and 3 with $V_s$ and $h\\cos\\theta$'),
           ha='left', va='top', color=F.TEXT)
    c.set_xlim(-0.9, 7.2)
    c.set_ylim(-4.8, 2.2)
    c.set_aspect('equal')
    c.set_anchor('N')
    c.axis('off')
    c.set_title(T('(e) 斜面の上の層(模式。水深は誇張)', '(e) The layer on the slope (schematic; depth exaggerated)'),
                loc='left')


def section(d):
    """φ = 0° の縦断(縦横同じ縮尺)と、掃流砂の侵食の始まりの位置。"""
    L = mi.L
    x = np.array([0.0, L])
    z = 100.0 - mi.G * x
    zb = z.min() - 6
    d.fill_between(x, zb, z, color=F.GROUND, lw=0, zorder=1)
    d.plot(x, z, color=F.GROUND_LINE, lw=0.9, zorder=3)
    d.plot([0, 0], [zb, 100 + 6], color=F.WALL, lw=2.6, zorder=4)
    for xr in np.arange(3, L, 6.0):
        if min(abs(xr - LC[1]), abs(xr - LC[2])) < 3.0:
            continue
        zr = 100.0 - mi.G * xr
        d.annotate('', xy=(xr, zr + 1.2), xytext=(xr, zr + 6.0),
                   arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8, mutation_scale=7), zorder=4)
    F.note(d, 25, 100 - mi.G * 25 + 7.5, T('雨 300 mm/h(全面)', 'rain 300 mm/h (everywhere)'), ha='left',
           va='bottom', color=F.TEXT)
    F.arrow(d, (L + 0.5, 100 - mi.G * L), (L + 7, 100 - mi.G * L - 3.5), lw=1.1)
    F.note(d, L + 1, 100 - mi.G * L + 2.0, T('自由流出', 'free outflow'), ha='left', va='bottom')
    for gc in (1, 2):
        lc = LC[gc]
        zc = 100.0 - mi.G * lc
        dn = np.array([math.sin(TH), math.cos(TH)])
        p0 = np.array([lc, zc]) - 2.5 * dn
        p1 = np.array([lc, zc]) + 2.5 * dn
        d.plot([p0[0], p1[0]], [p0[1], p1[1]], color=GCOL[gc], lw=2.0, zorder=5)
        F.label(d, lc - 1.0, zc - (4.8 if gc == 1 else 8.5), T('$\\ell_c$ = %.2f m(%d)' % (lc, gc), '$\\ell_c$ = %.2f m (%d)' % (lc, gc)),
                ha='right', va='top')
    t = np.linspace(math.pi - TH, math.pi, 30)
    d.plot(L + 12 * np.cos(t), 100 - mi.G * L + 12 * np.sin(t), color=F.TEXT2, lw=0.8)
    F.note(d, L - 14, 100 - mi.G * L + 1.5, 'θ = 30°', ha='right', va='bottom', color=F.TEXT)
    d.set_xlim(-4, L + 9)
    d.set_ylim(zb, 108)
    d.set_aspect('equal')
    d.set_anchor('N')
    d.set_xlabel(T('流下方向の水平距離 ℓ (m)', 'horizontal distance downslope ℓ (m)'))
    d.set_ylabel('z (m)')
    d.set_title(T('(d) 縦断(φ = 0°。縦横同じ縮尺)', '(d) Long section (φ = 0°; true scale)'), loc='left')
    F.grid(d)


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 0.95], hspace=0.38, wspace=0.18)
    for k, phi in enumerate(mi.PHIS):
        ax = fig.add_subplot(gs[0, k])
        sed = T('、掃流砂も', ', also bedload') if phi in mi.SED_PHIS else ''
        plan(ax, phi, T('(%s) 平面 φ = %g°%s' % ('abc'[k], phi, sed), '(%s) Plan, φ = %g°%s' % ('abc'[k], phi, sed)))
        if k == 0:
            ax.set_ylabel('y (m)')
    axs = fig.axes
    F.label(axs[0], 1.5, mi.L / 2, T('壁', 'wall'), ha='left', va='center', rotation=90)
    F.label(axs[0], mi.L - 1.5, mi.L / 2, T('自由流出', 'free outflow'), ha='right', va='center', rotation=90)
    F.label(axs[0], mi.L / 2, mi.L - 1.5, T('壁', 'wall'), ha='center', va='top')
    F.label(axs[0], mi.L / 2, 7.0, T('判定 1 の範囲(辺から 5 セル以上)', 'item 1 cells (≥ 5 cells from the edges)'),
            ha='center', va='bottom', fontsize=7)
    axs[2].annotate('', xy=(9.0, 9.0), xytext=(40.0, 7.0),
                    arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8, mutation_scale=8), zorder=9)
    F.label(axs[2], 40.5, 7.0, T('判定 4 で除く\n(角の流線から 3 m)', 'excluded in item 4\n(3 m from the\ncorner streamline)'),
            ha='left', va='center', fontsize=7)
    for k in (1, 2):
        F.label(axs[k], mi.L - 1.5, mi.L / 2, T('自由流出', 'free outflow'), ha='right', va='center', rotation=90)
        F.label(axs[k], mi.L / 2, mi.L - 1.5, T('自由流出', 'free outflow'), ha='center', va='top')
    for gc in (1, 2):
        axs[1].plot([], [], color=GCOL[gc], lw=1.3,
                    label=T('侵食の始まり $\\ell_c$(%d)。掃流砂の構成' % gc, 'erosion onset $\\ell_c$ (%d), bedload runs' % gc))
    axs[1].legend(loc='upper center', bbox_to_anchor=(0.5, -0.16), fontsize=7.5, frameon=False, ncol=2)
    section(fig.add_subplot(gs[1, 0:2]))
    layer(fig.add_subplot(gs[1, 2]))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果図

def hq(case):
    k = C.last_frame('result_' + case)
    h, u, v = load(case, 'H', k), load(case, 'u', k), load(case, 'v', k)
    m = C.MARGIN
    h, u, v = h[m:-m, m:-m], u[m:-m, m:-m], v[m:-m, m:-m]
    sel = h >= C.HMIN
    return h[sel], (h * np.hypot(u, v))[sel]


def eroded_profile(phi, gc):
    """掃流砂の構成の、評価するセルの (ℓ − ℓ_c, 侵食したか)。判定と同じ除外をする。"""
    case = mi.case_name(phi, 8, gc, sed=True)
    k = C.last_frame('result_' + case)
    z0, z1 = load(case, 'Z', 0), load(case, 'Z', k)
    n = z0.shape[0]
    ph = math.radians(phi)
    out = []
    for j in range(C.MARGIN, n - C.MARGIN):
        y = (j + 0.5) * mi.DX
        for i in range(C.MARGIN, n - C.MARGIN):
            x = (i + 0.5) * mi.DX
            if phi > 0.0 and abs(x * math.sin(ph) - y * math.cos(ph)) < C.SED_CORNER:
                continue
            ell = x / math.cos(ph) if phi == 0.0 else min(x / math.cos(ph), y / math.sin(ph))
            out.append((ell - LC[gc], (z1[j, i] - z0[j, i]) < -C.DZ_EPS))
    return np.array(out)


def result():
    fig = F.plt.figure(figsize=(11.0, 8.2))
    gs = fig.add_gridspec(2, 1, hspace=0.42)
    top = gs[0].subgridspec(1, 3, width_ratios=[1.25, 1.0, 1.0], wspace=0.36)
    bot = gs[1].subgridspec(1, 2, wspace=0.2)
    a = fig.add_subplot(top[0])
    b = fig.add_subplot(top[1])
    c = fig.add_subplot(top[2])
    d = fig.add_subplot(bot[0])
    e = fig.add_subplot(bot[1])

    # (a) 判定 1・2: h / h_解析 の平均(点)と各セルの範囲(線)
    rows = []
    for phi, nb, gc in mi.CASES:
        case = mi.case_name(phi, nb, gc)
        r = np.array(C.ratios(case, gc))
        rows.append((case, gc, r.mean(), r.min(), r.max()))
    yy = np.arange(len(rows))[::-1].astype(float)
    F.band(a, 1 - C.TOL_MEAN, 1 + C.TOL_MEAN, axis='x',
           label=T('平均の許容 ±%.1f %%' % (100 * C.TOL_MEAN), 'tolerance of the mean ±%.1f %%' % (100 * C.TOL_MEAN)))
    for xv in (1 - C.TOL_CELL, 1 + C.TOL_CELL):
        a.axvline(xv, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    a.plot([], [], color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
           label=T('各セルの許容 ±%.1f %%' % (100 * C.TOL_CELL), 'tolerance of each cell ±%.1f %%' % (100 * C.TOL_CELL)))
    for (case, gc, mean, lo, hi), y0 in zip(rows, yy):
        a.plot([lo, hi], [y0, y0], color=GCOL[gc], lw=1.6, solid_capstyle='butt', zorder=3)
        a.plot([mean], [y0], marker='o', ms=5.5, color=GCOL[gc], mec='white', mew=0.7, zorder=4)
    for gc in (1, 2, 3):
        a.plot([], [], marker='o', ms=5, color=GCOL[gc], lw=1.6, label=GNAME[gc])
    a.axvline(1.0, color=F.TEXT2, lw=0.6)
    a.set_yticks(yy)
    a.set_yticklabels([r[0] for r in rows], fontsize=7.5)
    a.set_ylim(-0.8, len(rows) - 0.2)
    a.set_xlim(0.945, 1.025)                 # 左を空けて凡例を置く(データは 0.999〜1.011)
    a.set_xlabel(T('$h/h_{\\mathrm{ana}}$(点は平均、線は最小〜最大)', '$h/h_{\\mathrm{ana}}$ (dot: mean, line: min–max)'))
    a.set_title(T('(a) 判定 1・2: 等流の水深', '(a) Items 1 and 2: uniform-flow depth'), loc='left')
    a.legend(loc='upper left', fontsize=6.8, framealpha=0.95)
    F.grid(a, axis='x')

    # (b) 水深と流量の関係(φ = 45°・8 近傍の 1・2 の全評価セル)と 2 つの解析解
    qq = np.linspace(0, 0.0052, 200)
    b.plot(1000 * qq, 1000 * np.array([C.h_analytic(q, 2) for q in qq]), color=F.THEORY, lw=1.0,
           label=T('2 の式 $h\\cos\\theta = (n^2q^2/\\sin\\theta)^{3/10}$',
                   'eq. of 2: $h\\cos\\theta = (n^2q^2/\\sin\\theta)^{3/10}$'))
    b.plot(1000 * qq, 1000 * np.array([C.h_analytic(q, 1) for q in qq]), color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
           label=T('1 の式 $h = (n^2q^2/\\tan\\theta)^{3/10}$', 'eq. of 1: $h = (n^2q^2/\\tan\\theta)^{3/10}$'))
    for gc in (1, 2):
        h, q = hq(mi.case_name(45.0, 8, gc))
        b.scatter(1000 * q, 1000 * h, s=3, color=GCOL[gc], lw=0, alpha=0.6, zorder=3,
                  label=T('計算 %d(p45_n8_g%d)' % (gc, gc), 'computed %d (p45_n8_g%d)' % (gc, gc)))
    b.set_xlim(0, 5.2)
    b.set_ylim(0, 16)
    b.set_xlabel(T('水平の単位幅流量 q = h|V| (10⁻³ m²/s)', 'horizontal unit discharge q = h|V| (10⁻³ m²/s)'))
    b.set_ylabel(T('鉛直の水深 h (mm)', 'vertical depth h (mm)'))
    b.set_title(T('(b) 水深と流量(φ = 45°)', '(b) Depth and discharge (φ = 45°)'), loc='left')
    b.legend(loc='upper left', fontsize=6.8)
    F.grid(b)

    # (c) 判定 3: 2 の水深を 1 の式で測った比
    expect = math.cos(TH) ** (-1.3)
    g2 = [(phi, nb) for phi, nb, gc in mi.CASES if gc == 2]
    F.band(c, expect * (1 - 2 * C.TOL_MEAN), expect * (1 + 2 * C.TOL_MEAN),
           label=T('許容 $\\cos^{-13/10}\\theta$ ±1 %', 'tolerance $\\cos^{-13/10}\\theta$ ±1 %'))
    c.axhline(expect, color=F.THEORY, lw=1.0, label='$\\cos^{-13/10}30^\\circ$ = %.3f' % expect)
    for k, (phi, nb) in enumerate(g2):
        m1 = np.mean(C.ratios(mi.case_name(phi, nb, 2), 1))
        c.plot([k], [m1], marker='o', ms=6, color=GCOL[2], mec='white', mew=0.7, ls='none', zorder=4)
        F.note(c, k + 0.12, m1 + 0.002, '%.4f' % m1, ha='left', va='bottom', rotation=90, fontsize=7)
    c.set_xticks(range(len(g2)))
    c.set_xticklabels(['%g°\n%d' % (phi, nb) for phi, nb in g2], fontsize=7.5)
    c.set_xlim(-0.6, len(g2) - 0.4)
    c.set_ylim(expect - 0.03, expect + 0.03)
    c.set_xlabel(T('下り向き φ と近傍の数', 'direction φ and neighbours'))
    c.set_ylabel(T('2 の計算の $h/h_{\\mathrm{ana}}$(1 の式)', '$h/h_{\\mathrm{ana}}$ (eq. of 1) of run 2'))
    c.set_title(T('(c) 判定 3: 2 つの式を区別できる', '(c) Item 3: the two equations differ'), loc='left')
    c.legend(loc='lower left', fontsize=7)
    F.grid(c, axis='y')

    # (d)(e) 判定 4: 侵食したセルの割合を ℓ − ℓ_c に対して
    for ax, phi, lab in ((d, 0.0, '(d)'), (e, 45.0, '(e)')):
        ax.axvspan(-30, -C.SED_UP, color=F.BAND, lw=0, zorder=0)
        ax.axvspan(C.SED_DOWN, C.SED_DOWN2, color=F.BAND, lw=0, zorder=0)
        ax.axvline(0, color=F.THEORY, lw=1.0)
        for gc in (1, 2, 3):
            pr = eroded_profile(phi, gc)
            bins = np.arange(-30.0, 30.0 + 1e-9, 0.5)
            idx = np.digitize(pr[:, 0], bins)
            xs, fs = [], []
            for kb in np.unique(idx):
                sel = idx == kb
                xs.append(pr[sel, 0].mean())
                fs.append(pr[sel, 1].mean())
            ax.plot(xs, fs, color=GCOL[gc], lw=1.3 if gc != 3 else 1.0, ls='-' if gc != 3 else (0, (3, 2)),
                    marker='o' if gc != 3 else None, ms=2.5, label=GNAME[gc], zorder=3 + gc)
        F.note(ax, (-12 - C.SED_UP) / 2, 0.5, T('侵食なしの範囲\n($\\ell \\leq \\ell_c - %g$ m)' % C.SED_UP,
                                                'no erosion\n($\\ell \\leq \\ell_c - %g$ m)' % C.SED_UP),
               ha='center', va='center', color=F.TEXT)
        F.note(ax, (C.SED_DOWN + C.SED_DOWN2) / 2, 0.5,
               T('全セル侵食\n($\\ell_c$ + %g〜%g m)' % (C.SED_DOWN, C.SED_DOWN2),
                 'all eroded\n($\\ell_c$ + %g–%g m)' % (C.SED_DOWN, C.SED_DOWN2)),
               ha='center', va='center', color=F.TEXT)
        F.note(ax, 11.6, 0.08, T('$\\ell_c$: 1 は %.2f m、\n2・3 は %.2f m' % (LC[1], LC[2]),
                                 '$\\ell_c$ = %.2f m for 1,\n%.2f m for 2 and 3' % (LC[1], LC[2])),
               ha='right', va='bottom', fontsize=7.5)
        ax.set_xlim(-12, 12)
        ax.set_ylim(-0.05, 1.08)
        ax.set_xlabel(T('$\\ell - \\ell_c$ (m)(ℓ は流線に沿う上の端からの水平距離)',
                        '$\\ell - \\ell_c$ (m) (ℓ: horizontal distance along the flow line)'))
        ax.set_ylabel(T('侵食したセルの割合', 'fraction of eroded cells'))
        ax.set_title(T('%s 判定 4: 侵食の始まり(φ = %g°)' % (lab, phi), '%s Item 4: erosion onset (φ = %g°)' % (lab, phi)),
                     loc='left')
        F.grid(ax)
    d.legend(loc='upper left', fontsize=7)
    F.save(fig, 'result.webp')


def main():
    os.chdir(HERE)                       # Check_slopefric は result_<case>/ を相対パスで読む
    setup()
    names = [mi.case_name(*c) for c in mi.CASES] + [mi.case_name(*c, sed=True) for c in mi.CASES_SED]
    if all(os.path.isdir('result_' + n) for n in names):
        result()
    else:
        print(T('result_<case>/ がありません。先に ./Run.sh を実行してください(配置図だけ描きました)',
                'result_<case>/ is missing; run ./Run.sh first (only the setup figure was drawn)'))


if __name__ == '__main__':
    main()
