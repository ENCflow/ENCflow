#!/usr/bin/env python3
"""test/dbonset の図: 一様な斜面の層の降伏による静止と動き出し、斜面安定判定の安全率。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)と判定の範囲(Check_dbonset.py)から描く。結果図は ./Run.sh の
結果(result_<case>/ の最後の出力の u・v・Fs)を読み、Check_dbonset.py と同じ内部のセル・同じ解析解で
比べる。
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
import Check_dbonset as ck  # noqa: E402

DEBRIS = '#c9ab7f'                       # 混合体の層(配置図)
N = int(round(mi.L / mi.DX))


def vref(ratio, gc):
    """剛体の滑りの解析解 V(T) = g_e (G − μ) T(G < μ なら 0)。"""
    return max(mi.gacc(ratio, gc, ck.G) * (ratio * mi.MU - mi.MU) * mi.TT, 0.0)


def field(case, name):
    """最後の出力の行列(行 0 が南端に並べ直す)。"""
    rdir = os.path.join(HERE, 'result_' + case)
    k = ck.last_frame(rdir)
    return np.loadtxt(os.path.join(rdir, '%s%04d.txt' % (name, k)))[::-1]


def interior_speed(case):
    """Check_dbonset.py と同じ内部(壁から MARGIN 以上)の速さの一覧と平均流速の向き。"""
    rdir = os.path.join(HERE, 'result_' + case)
    k = ck.last_frame(rdir)
    u = ck.inner(ck.read_txt(os.path.join(rdir, 'u%04d.txt' % k)), ck.MARGIN)
    v = ck.inner(ck.read_txt(os.path.join(rdir, 'v%04d.txt' % k)), ck.MARGIN)
    sp = np.hypot(u, v)
    ang = math.degrees(math.atan2(-np.mean(v), np.mean(u))) if sp.mean() > 0 else float('nan')
    return sp, ang


def setup():
    fig = F.plt.figure(figsize=(11.0, 4.5))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.12, 0.78, 1.1], wspace=0.22)
    a = fig.add_subplot(gs[0])
    b = fig.add_subplot(gs[1])
    c = fig.add_subplot(gs[2])

    # (a) 平面: 1.1 μ・22.5° の等高線、壁、判定の内部、3 つの下り向き
    G = 1.1 * mi.MU
    th = math.radians(22.5)
    xs = np.linspace(0, mi.L, 121)
    X, Y = np.meshgrid(xs, xs)
    Z = 100.0 - G * (X * math.cos(th) + Y * math.sin(th))
    F.rect(a, 0, 0, mi.L, mi.L, F.GROUND)
    m = ck.MARGIN
    F.rect(a, m, m, mi.L - 2 * m, mi.L - 2 * m, F.WINDOW, zorder=2)
    a.plot([ck.FS_MARGIN, mi.L - ck.FS_MARGIN, mi.L - ck.FS_MARGIN, ck.FS_MARGIN, ck.FS_MARGIN],
           [ck.FS_MARGIN, ck.FS_MARGIN, mi.L - ck.FS_MARGIN, mi.L - ck.FS_MARGIN, ck.FS_MARGIN],
           color=F.TEXT2, lw=0.8, ls=(0, (3, 2)), zorder=3)
    cs = a.contour(X, Y, Z, levels=np.arange(70, 101, 2.5), colors=F.GROUND_LINE, linewidths=0.6)
    cs.set_zorder(3.5)
    a.clabel(cs, levels=cs.levels[2::4], fmt='%g', fontsize=6.5, inline=True)
    a.plot([0, mi.L, mi.L, 0, 0], [0, 0, mi.L, mi.L, 0], color=F.WALL, lw=2.4, zorder=4)
    x0, y0 = 30.0, 30.0
    for th_deg, name in ((0.0, '0°'), (22.5, '22.5°'), (45.0, '45°')):
        t = math.radians(th_deg)
        F.arrow(a, (x0, y0), (x0 + 9.5 * math.cos(t), y0 + 9.5 * math.sin(t)), color=F.FLOW, lw=1.5)
        F.label(a, x0 + 12.2 * math.cos(t), y0 + 12.2 * math.sin(t), name, ha='center', va='center')
    F.label(a, x0 - 1.0, y0, T('下り向き θ', 'downslope θ'), ha='right', va='center')
    F.label(a, mi.L / 2, m + 0.8, T('流れの判定の内部 24 × 24 セル', 'flow-check interior, 24 × 24 cells'),
            ha='center', va='bottom', fontsize=7.5)
    F.dim(a, (0.0, -4.5), (mi.L, -4.5), '60 m')
    F.dim(a, (mi.L + 3.5, mi.L - m), (mi.L + 3.5, mi.L), '18 m', offset=(0.6, 0.0), ha='left')
    F.note(a, mi.L / 2, -8.5,
           T('四辺は壁(閉じた境界)。等高線は 1.1 μ・22.5° の標高 (m)\n'
             '点線: 安全率の判定の内部(壁際の 1 列を除く 58 × 58 セル)',
             'walls on all sides. Contours: elevation (m) for 1.1 μ, 22.5°\n'
             'dotted: safety-factor interior (58 × 58 cells, without the edge row)'),
           ha='center', va='top', fontsize=7.5)
    a.set_xlim(-2, mi.L + 9)
    a.set_ylim(-17, mi.L + 2)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面(60 × 60 セル、Δx = 1 m)', '(a) Plan (60 × 60 cells, Δx = 1 m)'))

    # (b) 1 つのセルのエッジ: 8 近傍と 4 近傍
    for k, (x0, nb) in enumerate(((0.0, 8), (4.4, 4))):
        for r in range(3):
            for q in range(3):
                F.rect(b, x0 + q, r, 1, 1, DEBRIS, ec='white', lw=1.2, alpha=0.55)
        if nb == 8:
            F.links(b, x0 + 1.5, 1.5, d=1.0)
        else:
            for ix, iy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                b.plot([x0 + 1.5, x0 + 1.5 + ix], [1.5, 1.5 + iy], color=F.FLOW, lw=1.4,
                       solid_capstyle='round', zorder=6)
            b.plot([x0 + 1.5], [1.5], marker='o', ms=5, color=F.FLOW, mec='white', mew=0.8, zorder=8)
        F.label(b, x0 + 1.5, 3.12,
                T('8 近傍(既定)', '8 neighbours') if nb == 8 else T('4 近傍', '4 neighbours'),
                ha='center', va='bottom')
    F.note(b, 3.7, -0.15,
           T('8 近傍: p_diagratio = 0.5858(既定)\n4 近傍: p_diagratio = 0\n'
             '22.5° の下り向きはどのエッジとも\n平行でも直交でもない',
             '8 neighbours: p_diagratio = 0.5858 (default)\n4 neighbours: p_diagratio = 0\n'
             'a 22.5° downslope direction is neither\nparallel nor normal to any edge'),
           ha='center', va='top', fontsize=7.5)
    b.set_xlim(-0.6, 8.0)
    b.set_ylim(-2.3, 3.6)
    b.set_aspect('equal')
    b.axis('off')
    b.set_title(T('(b) セルのエッジ', '(b) Edges of a cell'))

    # (c) 下り向きの断面: 厚さ D の層と、駆動・降伏
    s = np.linspace(0, 16, 2)
    zg = -G * s
    c.fill_between(s, zg - 2.0, zg, color=F.GROUND, lw=0)
    c.plot(s, zg, color=F.GROUND_LINE, lw=0.9)
    c.fill_between(s, zg, zg + mi.D, color=DEBRIS, lw=0, alpha=0.85)
    c.plot(s, zg + mi.D, color=F.GROUND_LINE, lw=0.6, ls=(0, (3, 2)))
    ang = math.atan(G)
    ex, ey = math.cos(ang), -math.sin(ang)          # 下り向きの単位ベクトル
    nx, ny = math.sin(ang), math.cos(ang)            # 斜面の法線(上向き)
    p1 = (5.0 + 1.6 * nx, -G * 5.0 + 1.6 * ny)
    F.arrow(c, p1, (p1[0] + 4.0 * ex, p1[1] + 4.0 * ey), color=F.FLOW, lw=1.6)
    F.label(c, p1[0] + 1.0, p1[1] + 0.35, T('駆動 $g_e G$', 'drive $g_e G$'), ha='left', va='bottom')
    p2 = (11.5 + 0.12 * nx, -G * 11.5 + 0.12 * ny)
    F.arrow(c, p2, (p2[0] - 3.4 * ex, p2[1] - 3.4 * ey), color=F.WALL, lw=1.6)
    F.label(c, p2[0] - 3.0, p2[1] - 1.5, T('降伏(底面)$a_y = g_e \\mu$', 'yield (bed) $a_y = g_e \\mu$'),
            ha='center', va='top')
    F.dim(c, (14.6, -G * 14.6), (14.6, -G * 14.6 + mi.D), 'D = 1 m', offset=(0.5, 0.25), ha='left')
    F.note(c, 0.0, -8.9,
           T('μ = tanφ sC/(1 + sC) = %.4f(φ = 35°、s = 1.65、C = C* = 0.6)\n'
             'G < μ: 静止      G > μ: V = g_e (G − μ) t\n'
             'g_e = g(補正なし)、g cos²θ = g/(1 + G²)(補正あり _gc)' % mi.MU,
             'μ = tanφ sC/(1 + sC) = %.4f (φ = 35°, s = 1.65, C = C* = 0.6)\n'
             'G < μ: at rest      G > μ: V = g_e (G − μ) t\n'
             'g_e = g (no correction), g cos²θ = g/(1 + G²) (correction, _gc)' % mi.MU),
           ha='left', va='top', fontsize=7.5)
    c.set_xlim(-0.3, 18.5)
    c.set_ylim(-12.6, 2.6)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(c) 下り向きの断面(勾配 G = 1.1 μ)', '(c) Section along the slope (G = 1.1 μ)'))
    F.save(fig, 'setup.webp')


def result():
    fig, axs = F.figure(2, 2, width=11.0, height=8.2, gridspec_kw=dict(hspace=0.42, wspace=0.42))
    a, b, c, d = axs[0, 0], axs[0, 1], axs[1, 0], axs[1, 1]

    # (a) 2 s 後の速さと解析解
    r = np.linspace(0.8, 1.4, 241)
    for gc, ls, name in ((0, '-', T('解析解(g_e = g)', 'analytical (g_e = g)')),
                         (1, (0, (4, 2)), T('解析解(g_e = g cos²θ)', 'analytical (g_e = g cos²θ)'))):
        a.plot(r, [vref(x, gc) for x in r], color=F.THEORY, lw=1.1, ls=ls, label=name)
    for gc in mi.GCS:
        pts = []
        for ratio, theta, nb, g2 in mi.CASES:
            if g2 != gc:
                continue
            sp, _ = interior_speed(mi.case_name(ratio, theta, nb, gc))
            pts.append((ratio, sp.mean()))
        pts = np.array(pts)
        a.plot(pts[:, 0], pts[:, 1], ls='none', marker='o', ms=6, color=F.SERIES[gc], mec='white', mew=0.6,
               label=T('計算(補正なし)', 'computed (no correction)') if gc == 0 else T('計算(補正あり _gc)',
                                                                                   'computed (correction, _gc)'))
    a.axvline(1.0, color=F.TEXT2, lw=0.7, ls=(0, (2, 2)))
    F.note(a, 0.985, 1.55, T('G = μ\n(降伏の勾配)', 'G = μ\n(yield slope)'), ha='right', va='center')
    F.note(a, 0.9, 0.12, T('0.9 μ: 全構成で\n内部の速さ 0', '0.9 μ: interior\nspeed 0 everywhere'),
           ha='center', va='bottom')
    a.set_xlim(0.8, 1.4)
    a.set_ylim(-0.08, 2.4)
    a.set_xlabel(T('斜面の勾配 G / μ', 'slope G / μ'))
    a.set_ylabel(T('内部の速さの平均 (m/s)(t = 2 s)', 'mean interior speed (m/s) at t = 2 s'))
    a.set_title(T('(a) 静止と動き出し(各点に向き 3 × 近傍 2 の 6 構成が重なる)',
                  '(a) Rest and onset (6 runs per point: 3 directions × 2 stencils)'))
    a.legend(loc='upper left')
    F.grid(a)

    # (b) 解析解からのずれ(判定 (2))
    F.band(b, -100 * ck.TOL_V, 100 * ck.TOL_V, label=T('許容 ±1.5 %', 'tolerance ±1.5 %'))
    combos = [(t, n) for t in mi.THETAS for n in mi.NBS]
    xx = np.arange(len(combos))
    for gc in mi.GCS:
        for ratio, mk, ls in ((1.1, 'o', '-'), (1.3, 's', (0, (3, 2)))):
            dev = []
            for theta, nb in combos:
                sp, _ = interior_speed(mi.case_name(ratio, theta, nb, gc))
                dev.append(100.0 * (sp.mean() / vref(ratio, gc) - 1.0))
            name = '%g μ' % ratio + (T('・補正あり', ', correction') if gc else T('・補正なし', ', no correction'))
            b.plot(xx, dev, color=F.SERIES[gc], lw=1.0, ls=ls, marker=mk, ms=5, mec='white', mew=0.6, label=name)
    b.axhline(0.0, color=F.THEORY, lw=0.9)
    b.set_xticks(xx)
    b.set_xticklabels(['%g°\n%s' % (t, T('%d 近傍' % n, '%d-nb' % n)) for t, n in combos], fontsize=8)
    b.set_xlim(-0.5, len(combos) - 0.5)
    b.set_ylim(-2.0, 2.0)
    b.set_ylabel(T('内部の速さの平均 / 解析解 − 1 (%)', 'mean interior speed / analytical − 1 (%)'))
    b.set_title(T('(b) 解析解からのずれ(判定 2)', '(b) Deviation from the analytical solution (item 2)'))
    b.legend(loc='upper left', ncol=2, fontsize=7.5)
    F.grid(b, 'y')

    # (c) 速さの分布(1.3 μ・22.5°・8 近傍): 壁の乱れと判定の内部
    case = mi.case_name(1.3, 22.5, 8, 0)
    sp = np.hypot(field(case, 'u'), field(case, 'v')) / vref(1.3, 0)
    im = c.imshow(sp, origin='lower', extent=(0, mi.L, 0, mi.L), cmap='Blues', vmin=0.0, vmax=1.05,
                  interpolation='nearest')
    m = ck.MARGIN
    c.plot([m, mi.L - m, mi.L - m, m, m], [m, m, mi.L - m, mi.L - m, m], color=F.TEXT, lw=1.0)
    c.plot([0, mi.L, mi.L, 0, 0], [0, 0, mi.L, mi.L, 0], color=F.WALL, lw=2.0)
    F.label(c, mi.L / 2, mi.L - m + 1.2, T('判定の内部', 'checked interior'), ha='center', va='bottom')
    F.label(c, 47.0, 5.0, T('壁の乱れ', 'wall disturbance'), ha='center', va='center')
    cb = fig.colorbar(im, ax=c, fraction=0.046, pad=0.03)
    cb.set_label(T('速さ / 解析解', 'speed / analytical'))
    c.set_xlabel('x (m)')
    c.set_ylabel('y (m)')
    c.set_title(T('(c) t = 2 s の速さ(1.3 μ・22.5°・8 近傍・補正なし)',
                  '(c) Speed at t = 2 s (1.3 μ, 22.5°, 8-nb, no correction)'))

    # (d) 安全率の内部の最小・最大と tanφs/G(判定 (5))
    F.band(d, -100 * ck.TOL_FS, 100 * ck.TOL_FS, label=T('許容 ±0.1 %', 'tolerance ±0.1 %'))
    tphi = math.tan(math.radians(mi.FS_PHI))
    labels = []
    for k, (ratio, theta) in enumerate(mi.CASES_FS):
        fs = field(mi.fs_name(ratio, theta), 'Fs')
        inner = fs[1:-1, 1:-1]
        ref = tphi / (ratio * mi.MU)
        lo, hi = 100 * (inner.min() / ref - 1.0), 100 * (inner.max() / ref - 1.0)
        d.plot([k, k], [lo, hi], color=F.SERIES[0], lw=1.2)
        d.plot([k], [lo], ls='none', marker='o', ms=5, color=F.SERIES[0], mec='white', mew=0.6,
               label=T('内部の最小・最大', 'interior min and max') if k == 0 else None)
        d.plot([k], [hi], ls='none', marker='o', ms=5, color=F.SERIES[0], mec='white', mew=0.6)
        labels.append('%g μ\n%g°' % (ratio, theta))
    d.axhline(0.0, color=F.THEORY, lw=0.9, label=T('Fs = tanφs/G', 'Fs = tanφs/G'))
    F.note(d, 4.0, -0.135,
           T('8 方向の勾配の最大で最急勾配を求めると、22.5° の Fs は\n+8.2 %(1/cos 22.5° − 1。この目盛りの外)',
             'with the maximum of the 8 directional gradients, 22.5° gives\nFs +8.2 % (1/cos 22.5° − 1, off this scale)'),
           ha='center', va='center', fontsize=7)
    d.set_xticks(range(len(labels)))
    d.set_xticklabels(labels, fontsize=7.5)
    d.set_xlim(-0.6, len(labels) - 0.4)
    d.set_ylim(-0.17, 0.16)
    d.set_ylabel(T('安全率 / (tanφs/G) − 1 (%)', 'safety factor / (tanφs/G) − 1 (%)'))
    d.set_title(T('(d) 斜面安定判定の安全率(判定 5、φs = 30°)', '(d) Safety factor of the stability test (item 5, φs = 30°)'))
    d.legend(loc='upper left', ncol=2)
    F.grid(d, 'y')
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
