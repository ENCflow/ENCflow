#!/usr/bin/env python3
"""test/rectcell の図: 正方形でないセルの移流項。

  python3 Fig.py        → figs/setup.svg(配置)・figs/faces.svg(斜めのエッジの検査体積)・figs/result_bore.svg(平面のダム破壊)・
                          figs/result_ring.svg(円形のダム破壊)・figs/result_river.svg(川底が横断方向に傾く川)・
                          figs/result_bend.svg(曲がった水路)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の条件(make_rectcell.py)から、検査体積の図は幾何だけから描く。結果の図は ./Run.sh の結果(result_<構成>/)を、
検定(Check_rectcell.py)と同じ関数で読む。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_rectcell as M  # noqa: E402
import Check_rectcell as C  # noqa: E402


def panel(ax, title, xlabel, ylabel):
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    F.grid(ax)


def stoker(x, t):
    """Stoker の解の水深と流速(x = 0 が堰の位置)"""
    g = M.G
    hm, um, s = C.stoker()
    c0, xi = math.sqrt(g * M.HI), x / t
    fan = (2 * c0 - xi) / 3
    h = np.where(xi < -c0, M.HI, np.where(xi < um - math.sqrt(g * hm), fan ** 2 / g, np.where(xi < s, hm, M.HO)))
    u = np.where(xi < -c0, 0.0, np.where(xi < um - math.sqrt(g * hm), 2 * (c0 + xi) / 3, np.where(xi < s, um, 0.0)))
    return h, u


def points(lo, hi, t):
    """Stoker の解を折れ線で描く位置: 膨張波の中は細かく、ほかは折れ目と段波の前後だけ"""
    hm, um, s = C.stoker()
    c0, a, b = math.sqrt(M.G * M.HI) * t, (um - math.sqrt(M.G * hm)) * t, s * t
    x = np.concatenate([[lo], np.linspace(-c0, a, 40), [b - 1e-6, b + 1e-6, hi]])
    return x[(x >= lo) & (x <= hi)]


# ---------------------------------------------------------------------
# 配置図
# ---------------------------------------------------------------------
def setup():
    fig, axes = F.figure(2, 3, width=11.0, height=7.6, gridspec_kw=dict(width_ratios=[1.35, 1.0, 1.15], wspace=0.28, hspace=0.36))
    (a, b, c), (d, e, f) = axes

    # (a) 平面のダム破壊: 初めの水面と、終わりの時刻の解
    hw = M.BORE_L / 2
    x, h0 = np.array([-hw, 0, 0, hw]), np.array([M.HI, M.HI, M.HO, M.HO])
    a.fill_between(x, 0, h0, color=F.WATER, lw=0)
    a.plot(x, h0, color=F.WATER_LINE, lw=1.2, label=T('初め', 'initial'))
    xs = points(-hw, hw, M.BORE_T)
    a.plot(xs, stoker(xs, M.BORE_T)[0], color=F.THEORY, lw=1.4, label=T('%.0f 秒後(Stoker の解)', 'after %.0f s (Stoker)') % M.BORE_T)
    a.plot([-hw, hw], [0, 0], color=F.GROUND_LINE, lw=1.6)
    a.set_ylim(-0.4, 12.4)
    a.legend(loc='upper right')
    panel(a, T('(a) 平面のダム破壊(縦断)', '(a) Plane dam break (side view)'), T('東西の距離 (m)', 'distance eastward (m)'), T('水深 (m)', 'depth (m)'))

    # (b) 円形のダム破壊: 平面
    hw = M.RING_L / 2
    F.rect(b, -hw, -hw, 2 * hw, 2 * hw, '#eaf3fd')
    q = np.linspace(0, 2 * math.pi, 73)
    b.fill(M.RING_R * np.cos(q), M.RING_R * np.sin(q), color='#7fb2ee', lw=0)
    rf = C.ring_front(C.radial())[1]
    b.plot(rf * np.cos(q), rf * np.sin(q), color=F.THEORY, lw=1.3)
    for th in C.ANGLES:
        r = math.radians(th)
        b.plot([0, rf * math.cos(r)], [0, rf * math.sin(r)], color=F.TEXT2, lw=0.7, ls=(0, (3, 2)))
    F.label(b, 0, -28, T('水深 %.0f m', 'depth %.0f m') % M.HI, ha='center')
    F.label(b, 0, -100, T('水深 %.0f m', 'depth %.0f m') % M.HO, ha='center')
    F.label(b, -58, rf - 12, T('%.0f 秒後の段波', 'bore after %.0f s') % M.RING_T, ha='center')
    b.set_xlim(-hw, hw)
    b.set_ylim(-hw, hw)
    b.set_aspect('equal')
    b.set_title(T('(b) 円形のダム破壊(平面)', '(b) Circular dam break (plan)'))
    b.set_xlabel(T('東西の距離 (m)', 'distance eastward (m)'))
    b.set_ylabel(T('南北の距離 (m)', 'distance northward (m)'))

    # (c) 川の横断(4 m のセル)
    name = 'wedge_4x4'
    h = np.array(M.wedge_depth(name))
    n = (np.arange(len(h)) - M.WM + 0.5) * M.parse(name)[2]
    F.section(c, n, np.where(h > 0, -h, 0.9), eta=np.zeros(len(h)), zmin=-3.6)
    c.set_xlim(n[0], n[-1])
    c.set_ylim(-3.6, 1.6)
    F.label(c, 3, -1.75, '%.0f m' % M.WH[0], ha='left')
    F.label(c, 97, -3.3, '%.0f m' % M.WH[1], ha='right')
    F.dim(c, (0.0, 1.15), (M.WB, 1.15), '%.0f m' % M.WB)
    c.set_title(T('(c) 川の横断(下流を向いて見た形)', '(c) River cross-section (looking downstream)'))
    c.set_xlabel(T('北岸からの距離 (m)', 'distance from the north bank (m)'))
    c.set_ylabel(T('水面からの高さ (m)', 'height above the surface (m)'))

    # (d) 格子に斜めの一様な流れ(4 m × 2 m のセル)
    name = 'uni_4x2_50'
    (nx, ny), (_, dx, dy, _) = M.size(name), M.parse(name)
    F.rect(d, 0, 0, M.UNI_L, M.UNI_L, '#eaf3fd')
    for i in range(nx + 1):
        d.plot([i * dx] * 2, [0, M.UNI_L], color=F.GRID, lw=0.6)
    for j in range(ny + 1):
        d.plot([0, M.UNI_L], [j * dy] * 2, color=F.GRID, lw=0.6)
    _, u0, v0 = M.uni_flow(name)
    for x in (6, 18, 30, 42):
        for y in (9, 24, 39):
            F.arrow(d, (x - 4 * u0, y + 4 * v0), (x + 4 * u0, y - 4 * v0), color=F.SERIES[0], lw=1.6)
    d.set_xlim(0, M.UNI_L)
    d.set_ylim(0, M.UNI_L)
    d.set_aspect('equal')
    d.set_title(T('(d) 斜めの一様な流れ(平面。50 度の向き)', '(d) Oblique uniform flow (plan, at 50 deg)'))
    d.set_xlabel(T('東西の距離 (m)', 'distance eastward (m)'))
    d.set_ylabel(T('南北の距離 (m)', 'distance northward (m)'))

    # (e)(f) 曲がった水路(平面)。4 m × 2 m と 4 m × 1 m のセル
    for ax, name, tag in ((e, 'bend_4x2', 'e'), (f, 'bend_4x1', 'f')):
        (nx, ny), (_, dx, dy, _) = M.size(name), M.parse(name)
        cells = M.bend_line(name)[0]
        for i, j in cells:
            F.rect(ax, (i - 1) * dx, -j * dy, dx, dy, F.WATER, ec=F.WATER_LINE, lw=0.6)
        xy = [((i - 0.5) * dx, -(j - 0.5) * dy) for i, j in cells]
        ax.plot(*zip(*xy), color=F.TEXT, lw=1.0)
        F.arrow(ax, xy[-2], (xy[-1][0] + 0.9 * dx, xy[-1][1]), color=F.TEXT, lw=1.4)
        ax.plot([xy[0][0]], [xy[0][1]], marker='o', ms=5, color=F.SERIES[1], zorder=6)
        F.label(ax, xy[0][0], xy[0][1] + 1.2 * dy, T('流入', 'inflow'), ha='center')
        ax.set_xlim(0, nx * dx)
        ax.set_ylim(-ny * dy, 0)
        F.grid(ax)
        ax.set_title(T('(%s) 曲がった水路(平面。%g m × %g m)', '(%s) Bent channel (plan, %g m × %g m)') % (tag, dx, dy))
        ax.set_xlabel(T('東西の距離 (m)', 'distance eastward (m)'))
        ax.set_ylabel(T('南北の距離 (m)', 'distance northward (m)'))
    F.save(fig, 'setup.svg')


# ---------------------------------------------------------------------
# 斜めのエッジの検査体積と、側方面を横切るリンク
# ---------------------------------------------------------------------
def faces():
    fig, axes = F.figure(1, 2, width=11.0, height=3.9, gridspec_kw=dict(width_ratios=[1.0, 1.75], wspace=0.12))
    for ax, (dx, dy), title in zip(axes, ((1.0, 1.0), (2.0, 1.0)), (T('(a) 正方形のセル', '(a) Square cells'),
                                                               T('(b) 東西に長いセル(2 : 1)', '(b) Cells elongated eastward (2 : 1)'))):
        L = math.hypot(dx, dy)
        d, t = np.array([dx, dy]) / L, np.array([-dy, dx]) / L          # エッジの向きと、左の側方面の法線
        for i in range(-1, 3):                                          # セルの枠と中心
            for j in range(-1, 4):
                F.rect(ax, (i - 0.5) * dx, (j - 0.5) * dy, dx, dy, 'white', ec=F.GRID, lw=0.8)
                ax.plot([i * dx], [j * dy], marker='o', ms=3.2, color=F.GROUND_LINE, zorder=4)
        w = dx * dy / L / 2                                             # 検査体積の半分の幅
        c, n = np.array([0.0, 0.0]), np.array([dx, dy])
        quad = np.array([c - w * t, n - w * t, n + w * t, c + w * t])
        ax.fill(quad[:, 0], quad[:, 1], color=F.WINDOW, lw=0, zorder=2)
        ax.plot(*zip(c + w * t, n + w * t), color=F.TEXT, lw=2.4, zorder=5, solid_capstyle='butt')
        ax.plot(*zip(c, n), color=F.TEXT, lw=1.3, zorder=5)
        m = (c + n) / 2 + w * t
        F.arrow(ax, m, m + 0.3 * t, color=F.TEXT, lw=1.6)
        F.label(ax, *(m + 0.2 * t + 0.09 * d), 't', ha='left', va='center', fontstyle='italic')
        for p in (c, n):                                                # 側方面を横切る対角のリンク d' と、短い辺の向きの軸リンク e
            F.arrow(ax, p, p + np.array([-dx, dy]), color=F.SERIES[0], lw=1.7)
            if dx != dy:
                F.arrow(ax, p, p + np.array([0.0, dy]), color=F.SERIES[1], lw=1.7)
        p = n if dx == dy else c
        F.label(ax, *(p + 0.78 * np.array([-dx, dy]) + (0.06, 0.12)), "d'", ha='left', fontstyle='italic')
        if dx != dy:
            F.label(ax, *(n + np.array([0.1, 0.62 * dy])), 'e', ha='left', fontstyle='italic')
        for off in ((-dx, 0.0), (0.0, dy)):                             # 平行なリンク 2 本
            p = np.array(off)
            ax.plot(*zip(p, p + n), color=F.SERIES[2], lw=2.0, zorder=5)
            q = p + n / 2
            ax.plot([q[0]], [q[1]], marker='D', ms=5, color=F.SERIES[2], mec='white', mew=0.7, zorder=8)
        ax.plot([m[0]], [m[1]], marker='D', ms=5, color=F.TEXT, mec='white', mew=0.7, zorder=8)
        foot = (c + n) / 2 + 2 * w * t                                   # 面の中心から t の向きに、平行なリンクの線まで
        ax.plot(*zip(m, foot), color=F.TEXT, lw=0.9, ls=(0, (2, 2)), zorder=6)
        for k, (s, tag) in enumerate(((-dx ** 2 / L, 'Δx²/L'), (dy ** 2 / L, 'Δy²/L'))):   # 足から 2 本の中点までの距離
            F.dim(ax, foot + 0.16 * t, foot + s * d + 0.16 * t, tag, offset=tuple(0.19 * t), fontsize=7.5)
        F.label(ax, *(c + (0.05, -0.2)), 'c', ha='left', fontstyle='italic')
        F.label(ax, *(n + (0.09, -0.2)), 'n', ha='left', fontstyle='italic')
        ax.set_xlim(-1.5 * dx, 1.62 * dx)
        ax.set_ylim(-0.5 * dy, 2.62 * dy)
        ax.set_aspect('equal')
        ax.set_anchor('N')
        ax.axis('off')
        ax.set_title(title)
    h = [F.plt.Line2D([], [], color=F.TEXT, lw=2.4), F.plt.Line2D([], [], color=F.SERIES[0], lw=1.7), F.plt.Line2D([], [], color=F.SERIES[1], lw=1.7),
         F.plt.Line2D([], [], color=F.SERIES[2], lw=2.0, marker='D', ms=5, mec='white')]
    fig.legend(h, [T('側方面(t は法線)', 'lateral face (t is its normal)'), T("対角のリンク d'", "diagonal link d'"),
                   T('短い辺の向きの軸リンク e', 'axis link e along the short side'), T('平行なリンク 2 本(◆ は中点)', 'the two parallel links (diamonds: midpoints)')],
               loc='lower center', ncol=4, bbox_to_anchor=(0.5, -0.02))
    F.save(fig, 'faces.svg')


# ---------------------------------------------------------------------
# 結果
# ---------------------------------------------------------------------
def label_of(name):
    _, dx, dy, _ = M.parse(name)
    return T('%g m × %g m', '%g m × %g m') % (dx, dy)


def result_bore():
    fig, (a, b) = F.figure(1, 2, width=11.0, height=3.9)
    x = points(80.0, 225.0, M.BORE_T)
    x = np.concatenate([[80.0], x, [225.0]])
    h, u = stoker(x, M.BORE_T)
    a.plot(x, h, color=F.THEORY, lw=1.5, label=T('Stoker の解', 'solution of Stoker'), zorder=3)
    b.plot(x, u, color=F.THEORY, lw=1.5, zorder=3)
    for k, name in enumerate(('bore_2x2', 'bore_4x1', 'bore_1x4')):
        nx, ny = M.size(name)
        xc = (np.arange(nx) + 0.5) * M.parse(name)[1] - M.BORE_L / 2
        for ax, q in ((a, 'H'), (b, 'u')):
            v = np.asarray(C.field(name, q)[ny // 2])
            s = (xc > 78) & (xc < 228)
            ax.plot(xc[s], v[s], color=F.SERIES[k], lw=1.3, marker='osD'[k], ms=3.6, mec='white', mew=0.4,
                    markevery=max(1, round(4 / M.parse(name)[1])), label=label_of(name), zorder=4 + k)
    for ax in (a, b):
        ax.set_xlim(80, 225)
    a.set_ylim(0.6, 4.8)
    b.set_ylim(-0.4, 9.2)
    a.legend(loc='lower left')
    panel(a, T('(a) %.0f 秒後の水深', '(a) Depth after %.0f s') % M.BORE_T, T('堰からの距離 (m)', 'distance from the dam (m)'), T('水深 (m)', 'depth (m)'))
    panel(b, T('(b) %.0f 秒後の流速', '(b) Velocity after %.0f s') % M.BORE_T, T('堰からの距離 (m)', 'distance from the dam (m)'), T('流速 (m/s)', 'velocity (m/s)'))
    F.save(fig, 'result_bore.svg')


def result_ring():
    ref = C.radial()
    fig, axes = F.figure(1, 3, width=11.0, height=3.7, sharey=True)
    names = ('ring_2x2', 'ring_4x1', 'ring_1x4')
    res = {n: np.array(C.ring(n, ref)) * 100 for n in names}
    for i, (ax, t) in enumerate(zip(axes, (T('(a) 段波の進んだ距離', '(a) Distance travelled by the bore'), T('(b) 段波の後ろの水深', '(b) Depth behind the bore'),
                                           T('(c) 段波の後ろの流速', '(c) Velocity behind the bore')))):
        F.band(ax, -100 * C.TOL_P, 100 * C.TOL_P, label=T('許容の幅', 'tolerance') if i == 0 else None)
        ax.axhline(0.0, color=F.THEORY, lw=1.2)
        for k, n in enumerate(names):
            ax.plot(C.ANGLES, res[n][:, i], color=F.SERIES[k], lw=1.4, marker='osD'[k], ms=5, mec='white', mew=0.6, label=label_of(n) if i == 0 else None)
        panel(ax, t, T('東西の軸からの角度 (°)', 'angle from the east-west axis (deg)'), T('放射対称の解との差 (%)', 'off the radial solution (%)') if i == 0 else '')
        ax.set_xticks(C.ANGLES)
    axes[0].set_ylim(-10, 10)
    fig.legend(loc='lower center', ncol=4, bbox_to_anchor=(0.5, -0.09))
    F.save(fig, 'result_ring.svg')


def result_river():
    fig, ax = F.figure(1, 1, width=8.2, height=3.9)
    F.band(ax, 1 - C.TOL_C, 1 + C.TOL_C, label=T('許容の幅', 'tolerance'))
    ax.axhline(1.0, color=F.THEORY, lw=1.2)
    for k, name in enumerate(M.WEDGE):
        q, col = C.wedge(name)
        n = (np.arange(len(col)) + 0.5) * M.parse(name)[2]
        ax.plot(n, col, color=F.SERIES[k], lw=1.4, marker='osD'[k], ms=4.6, mec='white', mew=0.6,
                label=T('%s(全体 %.3f)', '%s (total %.3f)') % (label_of(name), q))
    ax.set_xlim(0, M.WB)
    ax.set_ylim(0.9, 1.1)
    ax.legend(loc='upper right', ncol=2)
    panel(ax, T('列ごとの流量 ÷ マニングの式の流量', 'Discharge of each column over the Manning formula'), T('北岸からの距離 (m)', 'distance from the north bank (m)'), T('比', 'ratio'))
    F.save(fig, 'result_river.svg')


def result_bend():
    fig, axes = F.figure(1, 3, width=11.0, height=3.7, sharey=True)
    title = {'bend_4x2': T('4 m × 2 m', '4 m × 2 m'), 'bend_4x1': T('4 m × 1 m', '4 m × 1 m'),
             'bend_4x1_river': T('4 m × 1 m、川幅 %g m', '4 m × 1 m, river width %g m') % M.BEND_R}
    for k, (ax, name) in enumerate(zip(axes, M.BEND)):
        s, h, ref = C.bend(name)
        ax.plot(s, ref, color=F.THEORY, lw=1.4, label=T('曲がりの損失のない不等流', 'varied flow without bend losses'))
        ax.plot(s, h, color=F.SERIES[0], lw=0, marker='o', ms=4.2, mec='white', mew=0.5, label=T('計算', 'computed'))
        ax.set_xlim(-2, s[-1] + 2)
        panel(ax, '(%s) %s' % ('abc'[k], title[name]), T('上流端からの距離 (m)', 'distance from the upstream end (m)'), T('水深 (m)', 'depth (m)') if k == 0 else '')
    axes[0].set_ylim(0.0, None)
    axes[0].legend(loc='lower left')
    F.save(fig, 'result_bend.svg')


if __name__ == '__main__':
    setup()
    faces()
    result_bore()
    result_ring()
    result_river()
    result_bend()
