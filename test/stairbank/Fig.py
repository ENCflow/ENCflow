#!/usr/bin/env python3
"""test/stairbank の図: 格子に斜めの 1 セル幅の河道と、脇の高いセル(段・角のセル)。

  python3 Fig.py        → figs/setup.webp・figs/setup_step.webp(配置)、figs/result.webp・figs/result_series.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力を作るスクリプト(make_stairbank.py)の形・流量の段・プローブ・測線から描く(ファイルは書かない)。
結果図は ./Run.sh の結果(result_<構成>/ の probes・fluxes・Log.txt・H9999.txt)を読み、検定(Check_stairbank.py)の
関数で同じ量(各段の終わり 10 分の水深と測線の流量、領域の最大流速、壁のセルに載った水深)を描く。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_stairbank as mb  # noqa: E402
import Check_stairbank as ck  # noqa: E402

os.chdir(HERE)            # Check_stairbank の関数は result_<構成>/ を相対パスで読む

SHELF = F.GROUND          # 段・角のセル(河床 + 10 m)
WALLC = F.HIGH            # 壁(河床 + 60 m。水は届かない)


def cats(geom):
    """セルの種類(0 = 壁、1 = 河道、2 = 段・角のセル)の配列 [行(北から)][列] と、形の量"""
    nx, ny, z, rw, path, side = mb.build(geom)
    shelf = mb.GEOMS[mb.geom_of(geom)][1]
    k = np.zeros((ny, nx), int)
    ch = set(path)
    for j in range(1, ny + 1):
        for i in range(1, nx + 1):
            if (i, j) in ch:
                k[j - 1, i - 1] = 1
            elif shelf and min(max(abs(p[0] - i), abs(p[1] - j)) for p in path) == 1:
                k[j - 1, i - 1] = 2
    for i, j in side:
        k[j - 1, i - 1] = 2
    return k, nx, ny, path, side


def xy(ny, i, j):
    """1 始まりのセル (i, j)(行 1 が北)の中心の、図の座標"""
    return i - 0.5, ny - j + 0.5


def plan(ax, geom, i0=1, i1=None, j0=1, j1=None, grid_lw=0.35):
    """平面(セル単位。北が上)。i0〜i1 列・j0〜j1 行だけを描く"""
    from matplotlib.colors import to_rgb
    k, nx, ny, path, side = cats(geom)
    i1 = i1 or nx
    j1 = j1 or ny
    col = {0: WALLC, 1: F.WATER, 2: SHELF}
    img = np.array([[to_rgb(col[v]) for v in row] for row in k])
    ax.imshow(img, extent=(0, nx, 0, ny), origin='upper', interpolation='nearest', zorder=1)
    F.cellgrid(ax, 0, nx, 0, ny, color='white', lw=grid_lw)
    ax.set_xlim(i0 - 1, i1)
    ax.set_ylim(ny - j1, ny - j0 + 1)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ('left', 'bottom'):
        ax.spines[s].set_visible(False)
    return k, nx, ny, path, side


def marks(ax, geom, kmid, label_all=True):
    """流量を与えるセル・水深を見るセル・測線・自由流出"""
    k, nx, ny, path, side = cats(geom)
    sx, sy = xy(ny, *path[1])
    ax.plot([sx], [sy], marker='s', ms=6, color=F.FLOW, mec='white', mew=0.8, zorder=6)
    pb, ks = mb.probes(geom)
    px, py = xy(ny, *pb[kmid])
    F.probe(ax, px, py)
    ti, tj0, ti2, tj1 = mb.transect(geom)
    ax.plot([ti, ti], [0, ny], color=F.TEXT, lw=1.0, ls=(0, (4, 2)), zorder=5)
    ex, ey = xy(ny, *path[-1])
    F.arrow(ax, (ex - 0.2, ey), (ex + 2.2, ey), lw=1.6)
    ax.set_xlim(ax.get_xlim()[0], nx + 2.6)
    return (sx, sy), (px, py), ti, (ex, ey)


def setup():
    fig = F.plt.figure(figsize=(11.0, 8.6))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.0, 0.36, 0.62], width_ratios=[1.3, 1.0], hspace=0.32, wspace=0.08)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, :])
    d = fig.add_subplot(gs[2, :])

    # (a) 階段の河道(段あり)
    plan(a, 'zs')
    (sx, sy), (px, py), ti, (ex, ey) = marks(a, 'zs', 1)
    nyz = cats('zs')[2]
    a.set_title(T('(a) zs・zs4: 階段の河道(東・北東が交互)。zw・zw4 は段のない形',
                  '(a) zs, zs4: staircase channel (E and NE alternate);\nzw, zw4 are the same without shelves'), fontsize=9)
    F.label(a, sx + 1.0, sy - 2.6, T('流量を与えるセル', 'discharge cell'), ha='left', va='center')
    F.label(a, px + 1.6, py - 1.2, T('水深を見るセル', 'depth cell'), ha='left', va='top')
    F.label(a, ti + 0.6, nyz - 2.0, T('測線', 'transect'), ha='left', va='center')
    F.label(a, ex - 1.0, ey + 1.6, T('自由流出', 'free outflow'), ha='right', va='bottom')
    F.dim(a, (2, nyz - 1.6), (22, nyz - 1.6), '1 km')

    # (b) 対角の河道(段あり)
    plan(b, 'ds')
    (sx, sy), (px, py), ti, (ex, ey) = marks(b, 'ds', 1)
    nyd = cats('ds')[2]
    b.set_title(T('(b) ds・ds4: 対角の河道(北東向き)。\ndw・dw4 は段のない形',
                  '(b) ds, ds4: diagonal channel (NE);\ndw, dw4 are the same without shelves'), fontsize=9)
    F.label(b, sx + 1.0, sy - 2.4, T('流量を与えるセル', 'discharge cell'), ha='left', va='center')
    F.label(b, px + 1.6, py - 1.0, T('水深を見るセル', 'depth cell'), ha='left', va='top')
    F.label(b, ti + 0.6, 2.0, T('測線', 'transect'), ha='left', va='center')
    F.label(b, ex - 0.6, ey + 1.6, T('自由流出', 'free outflow'), ha='right', va='bottom')

    # (c) 階段が 1 つの河道(角のセル A・B)
    k, nx, ny, path, side = plan(c, 'sab')
    (sx, sy), (px, py), ti, (ex, ey) = marks(c, 'sab', 2)
    c.set_title(T('(c) sw・sa・sab(末尾に 4 を付けた構成も): 階段が 1 つの河道。\n'
                  'sw は脇が壁だけ、sa は角のセル A を、sab は A と B を開ける(拡大は図 2)',
                  '(c) sw, sa, sab (and the configurations ending in 4): a channel with one step.\n'
                  'sw has walls only, sa opens the corner cell A, sab opens A and B (close-up in Figure 2)'), fontsize=9)
    for name, (i, j) in zip(('A', 'B'), side):
        x, y = xy(ny, i, j)
        F.note(c, x, y, name, ha='center', va='center', color=F.TEXT, fontsize=8, zorder=8)
    F.label(c, px + 1.3, py + 0.15, T('Q(水深を見るセル)', 'Q (depth cell)'), ha='left', va='bottom')
    F.label(c, sx + 0.9, sy + 0.1, T('流量を与えるセル', 'discharge cell'), ha='left', va='bottom')

    # 凡例(セルの種類)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    hs = [Patch(fc=F.WATER, ec='none', label=T('河道のセル(1 セル幅、8 連結)', 'channel cell (one cell wide, 8-connected)')),
          Patch(fc=SHELF, ec='none', label=T('段・角のセル(河床 + 10 m)', 'shelf / corner cell (bed + 10 m)')),
          Patch(fc=WALLC, ec='none', label=T('壁(河床 + 60 m。水は届かない)', 'wall (bed + 60 m, never reached)')),
          Line2D([], [], color=F.TEXT, lw=1.0, ls=(0, (4, 2)),
                 label=T('測線(列の東の境界を横切る流量)', 'transect (discharge across the east side of the column)'))]
    c.legend(handles=hs, loc='upper center', bbox_to_anchor=(0.5, -0.08), ncol=4, fontsize=8)

    # (d) 与える流量の段
    pts = mb.hydrograph()
    t = [p[0] for p in pts]
    q = [p[1] for p in pts]
    for n, t1 in enumerate(mb.T_ENDS):
        d.axvspan(t1 - ck.T_WIN, t1, color=F.WINDOW, lw=0, zorder=0,
                  label=T('各段の終わり 10 分(平均を取る区間)', 'last 10 minutes of each stage (averaging window)')
                  if n == 0 else None)
    d.plot(t, q, color=F.FLOW, lw=1.4, label=T('与える流量', 'imposed discharge'))
    half = len(mb.STAGES) // 2
    for n, (t1, qq) in enumerate(zip(mb.T_ENDS, mb.STAGES)):
        mk = '↑' if n < half else ('' if n == half else '↓')
        F.note(d, t1 - mb.T_STAGES[n] / 2 + 2.5, qq + 350, '%s%s' % (format(int(qq), ','), mk), ha='center',
               va='bottom', color=F.TEXT)
    d.set_xlim(0, mb.T_END)
    d.set_ylim(0, 12000)
    d.set_xticks(np.arange(0, mb.T_END + 1, 30))
    d.set_xlabel(T('時刻 (分)', 'time (min)'))
    d.set_ylabel(T('流量 (m³/s)', 'discharge (m³/s)'))
    d.set_title(T('(d) 与える流量: 30 分ずつの段(移りは 5 分、最後の 2,000 m³/s は 90 分)。↑ 上げるとき、↓ 下げるとき',
                  '(d) Imposed discharge: 30-minute stages (5-minute transitions, the last 2,000 m³/s lasts 90 minutes).'
                  ' ↑ rising, ↓ falling'), fontsize=9)
    F.grid(d)
    d.legend(loc='upper right')
    F.save(fig, 'setup.webp')


def setup_step():
    fig, (a, b) = F.figure(1, 2, width=11.0, height=4.3, gridspec_kw=dict(width_ratios=[1.35, 1.0], wspace=0.18))

    # (a) 階段の拡大(sab): P・Q・A・B と、A・B が線の上流側・線の先になる辺
    k, nx, ny, path, side = plan(a, 'sab', 22, 31, 2, 7, grid_lw=0.8)
    P, Q = path[mb.K_STEP], path[mb.K_STEP + 1]
    A, B = side
    for name, cell in (('P', P), ('Q', Q), ('A', A), ('B', B)):
        x, y = xy(ny, *cell)
        F.note(a, x - 0.32, y + 0.3, name, ha='center', va='center', color=F.TEXT, fontsize=10, fontweight='bold',
               zorder=9)
    # 流路の連結(河道のセルの中心を結ぶ)
    for n in range(mb.K_STEP - 3, mb.K_STEP + 5):
        p0, p1 = xy(ny, *path[n]), xy(ny, *path[n + 1])
        a.plot([p0[0], p1[0]], [p0[1], p1[1]], color=F.TEXT2, lw=1.0, zorder=5)
        a.plot([p0[0]], [p0[1]], marker='o', ms=3.5, color=F.TEXT2, zorder=6)
    # Q から東へ出る辺と、その線の上流側の隣 A
    q0, q1 = xy(ny, *Q), xy(ny, Q[0] + 1, Q[1])
    a.annotate('', xy=q1, xytext=q0, arrowprops=dict(arrowstyle='-|>', color=F.SERIES[1], lw=2.4, mutation_scale=13),
               zorder=7)
    ax_, ay_ = xy(ny, *A)
    a.annotate('', xy=(q0[0] - 0.15, q0[1]), xytext=(ax_ + 0.1, ay_),
               arrowprops=dict(arrowstyle='-|>', color=F.SERIES[1], lw=1.2, ls=(0, (3, 2)), mutation_scale=10), zorder=7)
    # P へ東向きに入る辺と、その線の先 B
    p0, p1 = xy(ny, P[0] - 1, P[1]), xy(ny, *P)
    a.annotate('', xy=p1, xytext=p0, arrowprops=dict(arrowstyle='-|>', color=F.SERIES[0], lw=2.4, mutation_scale=13),
               zorder=7)
    bx, by = xy(ny, *B)
    a.annotate('', xy=(bx - 0.1, by), xytext=(p1[0] + 0.15, p1[1]),
               arrowprops=dict(arrowstyle='-|>', color=F.SERIES[0], lw=1.2, ls=(0, (3, 2)), mutation_scale=10), zorder=7)
    F.label(a, 21.2, 6.5, T('橙: Q から東へ出る辺。線の上流側の隣は A(点線)',
                            'orange: edge leaving Q eastward; its upstream neighbour on the line is A (dotted)'),
            ha='left', va='center')
    F.label(a, 21.2, 1.5, T('青: P へ東向きに入る辺。線の先は B(点線)',
                            'blue: edge entering P eastward; the cell ahead on its line is B (dotted)'),
            ha='left', va='center')
    F.label(a, 21.2, 2.5, T('灰の線: 河道の連結(流れは西から東。P → Q は対角)',
                            'grey line: channel links (flow from west to east; P → Q is diagonal)'),
            ha='left', va='center')
    a.set_title(T('(a) sab の階段の拡大(sa は B が壁、sw は A も B も壁)',
                  '(a) Close-up of the step of sab (B is a wall in sa; A and B are walls in sw)'), fontsize=9)

    # (b) 測線の列で切った横断(zs。南北方向)。高さは河道のセルの河床から
    nxs, nys, z, rw, path_s, side_s = mb.build('zs')
    ti = mb.transect('zs')[0]
    col = [z[j - 1][ti - 1] for j in range(1, nys + 1)]
    jc = [j for j in range(1, nys + 1) if rw[j - 1][ti - 1] == 1][0]
    zb = col[jc - 1]
    js = np.arange(jc - 5, jc + 6)
    yc = (js - jc) * mb.DX
    rel = np.array([col[j - 1] - zb for j in js])
    F.section(b, yc, rel, zmin=-6.0)
    b.set_ylim(-6, 24)
    b.set_xlim(yc.min() - 25, yc.max() + 25)
    b.axhline(mb.H_SHELF, color=F.TEXT2, lw=0.8, ls=(0, (4, 3)), zorder=4)
    F.label(b, -mb.DX * 1.4, mb.H_SHELF + 1.0, T('段の高さ。水位がこれを\n超えると段に水が載る',
                                                  'shelf height: above this level\nwater spills onto the shelves'),
            ha='left', va='bottom')
    F.dim(b, (-mb.DX * 1.5 + 6, 0), (-mb.DX * 1.5 + 6, mb.H_SHELF), '10 m', offset=(0, 0))
    F.label(b, mb.DX * 3.5, 21.0, T('壁: 河床 + 60 m(上は切って描く)', 'wall: bed + 60 m (clipped)'), ha='center',
            va='center')
    F.label(b, 0, -3.0, T('河道のセル', 'channel cell'), ha='center', va='center')
    F.note(b, mb.DX * 1.0, 6.0, T('段', 'shelf'), ha='center', va='center', color=F.TEXT)
    b.set_xlabel(T('河道のセルからの南北の距離 (m。南が正)', 'north–south distance from the channel cell (m, south positive)'))
    b.set_ylabel(T('河道のセルの河床からの高さ (m)', 'height above the channel bed (m)'))
    b.set_title(T('(b) zs の測線の列で切った横断(南北)', '(b) North–south section of zs along the transect column'),
                fontsize=9)
    F.grid(b, axis='y')
    F.save(fig, 'setup_step.webp')


# ---------------------------------------------------------------- 結果図
CASES = [g + r for r in ('', '4') for g in mb.SHAPES]
HALF = len(mb.STAGES) // 2


def kmid(c):
    """水深を見るプローブの番号(Check_stairbank と同じ: 階段・対角は流路の中ほど、1 つの階段は直後のセル Q)"""
    return 2 if c.startswith('s') else 1


def results():
    tab = {c: ck.stage_table(c) for c in CASES}
    vm = {c: ck.vmax(c) for c in CASES}
    hw = {c: ck.wall_depth(c) for c in CASES}
    return tab, vm, hw


def depths(tab, c):
    """水深を見るセルの、各段の終わり 10 分の水深"""
    return np.array([r[3][kmid(c)][0] for r in tab[c]])


def result():
    tab, vm, hw = results()
    q = np.array(mb.STAGES) / 1000.0
    fig = F.plt.figure(figsize=(11.0, 8.4))
    gs = fig.add_gridspec(2, 12, height_ratios=[1.0, 0.9], hspace=0.5, wspace=1.6)
    tops = [fig.add_subplot(gs[0, 3 * k:3 * k + 3]) for k in range(4)]
    bots = [fig.add_subplot(gs[1, 4 * k:4 * k + 4]) for k in range(3)]
    groups = [('zw', 'zs', T('(a) 階段の河道', '(a) staircase')), ('dw', 'ds', T('(b) 対角の河道', '(b) diagonal')),
              ('sw', 'sa', T('(c) 角のセル A', '(c) corner cell A')), ('sw', 'sab', T('(d) 角のセル A・B', '(d) corner cells A, B'))]
    for ax, (w, o, title) in zip(tops, groups):
        for k, (c, lab) in enumerate(((w, T('%s(壁だけ)' % w, '%s (walls only)' % w)),
                                      (o, T('%s(古い値)' % o, '%s (old values)' % o)),
                                      (o + '4', T('%s4(4 つの値)' % o, '%s4 (four values)' % o)))):
            h = depths(tab, c)
            col = F.SERIES[k]
            ax.plot(q[:HALF + 1], h[:HALF + 1], '-o', color=col, ms=4, lw=1.3, label=lab)
            ax.plot(q[HALF:], h[HALF:], '--o', color=col, ms=4, lw=1.0, mfc='white')
        ax.set_xlim(1.0, 11.0)
        ax.set_xticks([2, 4, 6, 8, 10])
        ax.set_xlabel(T('流量 (1,000 m³/s)', 'discharge (1,000 m³/s)'))
        ax.set_title(title, fontsize=9)
        F.grid(ax)
        ax.legend(loc='upper left', fontsize=6.5)
    tops[0].set_ylabel(T('水深 (m)', 'depth (m)'))
    ymax = max(t.get_ylim()[1] for t in tops)
    for t in tops:
        t.set_ylim(0, ymax)
    F.note(tops[3], 10.8, 1.0, T('実線・塗り: 上げるとき\n破線・白抜き: 下げるとき', 'solid, filled: rising\ndashed, open: falling'),
           ha='right', va='bottom', color=F.TEXT)

    opens = ('zs', 'ds', 'sa', 'sab')
    xs = np.arange(len(opens))
    old_lab, new_lab = T('古い値(記録)', 'old values (recorded)'), T('4 つの値(判定)', 'four values (judged)')

    # (e) 上げ下げの差の最大(水深を見るセル)
    e = bots[0]
    for k, (suf, lab, mk) in enumerate((('', old_lab, 's'), ('4', new_lab, 'o'))):
        v = [np.max(np.abs(depths(tab, g + suf)[:HALF] - depths(tab, g + suf)[::-1][:HALF])) for g in opens]
        e.plot(xs + (k - 0.5) * 0.18, v, mk, ms=6, color=F.SERIES[k + 1], mfc=F.SERIES[k + 1] if k else 'white',
               ls='none', label=lab, zorder=5)
    F.band(e, 0, ck.TOL_UPDN4)
    e.axhline(ck.TOL_UPDN4, color=F.TEXT2, lw=0.8)
    e.set_ylabel(T('|上げ − 下げ| の最大 (m)', 'max |rising − falling| (m)'))
    e.set_title(T('(e) 判定 9: 上げ下げの水深の差\n(灰の帯 < %.1f m)' % ck.TOL_UPDN4,
                  '(e) Item 9: rising − falling depth\n(grey band < %.1f m)' % ck.TOL_UPDN4), fontsize=9)

    # (f) 最大流速の比
    f = bots[1]
    for k, (suf, lab, mk) in enumerate((('', old_lab, 's'), ('4', new_lab, 'o'))):
        v = [vm[g + suf] / vm[mb.WALL_OF[g] + suf] for g in opens]
        f.plot(xs + (k - 0.5) * 0.18, v, mk, ms=6, color=F.SERIES[k + 1], mfc=F.SERIES[k + 1] if k else 'white',
               ls='none', label=lab, zorder=5)
        for x, g in zip(xs, opens):
            if hw[g + suf] >= ck.TOL_WALL:
                F.note(f, x + (k - 0.5) * 0.18 - 0.12, vm[g + suf] / vm[mb.WALL_OF[g] + suf],
                       T('壁のセルに %.1f m(期間の最大)' % hw[g + suf], '%.1f m on wall cells (run maximum)' % hw[g + suf]),
                       ha='right', va='center', color=F.TEXT)
    F.band(f, 0, ck.R_VMAX)
    f.axhline(ck.R_VMAX, color=F.TEXT2, lw=0.8)
    f.set_ylim(0, 2.4)
    f.set_ylabel(T('最大流速 / 壁だけの形', 'max velocity / walls only'))
    f.set_title(T('(f) 判定 10: 領域の最大流速の比\n(灰の帯 ≤ %.1f。壁のセルの水深 < %.2f m も判定)' % (ck.R_VMAX, ck.TOL_WALL),
                  '(f) Item 10: ratio of the largest velocity\n(grey ≤ %.1f; wall depth < %.2f m also judged)'
                  % (ck.R_VMAX, ck.TOL_WALL)), fontsize=9)

    # (g) 流量の標準偏差の最大 / 与えた流量
    g_ = bots[2]
    for k, (suf, lab, mk) in enumerate((('', old_lab, 's'), ('4', new_lab, 'o'))):
        v = [max(r[2] / r[0] for r in tab[g + suf]) * 100 for g in opens]
        g_.plot(xs + (k - 0.5) * 0.18, v, mk, ms=6, color=F.SERIES[k + 1], mfc=F.SERIES[k + 1] if k else 'white',
                ls='none', label=lab, zorder=5)
    F.band(g_, 0, ck.TOL_SIGMA4 * 100)
    g_.axhline(ck.TOL_SIGMA4 * 100, color=F.TEXT2, lw=0.8)
    g_.set_ylim(0, None)
    g_.set_ylabel(T('σ / 与えた流量 の最大 (%)', 'max σ / imposed discharge (%)'))
    g_.set_title(T('(g) 判定 11: 測線の流量の標準偏差\n(灰の帯 < %.0f %%)' % (ck.TOL_SIGMA4 * 100),
                   '(g) Item 11: std. dev. of transect discharge\n(grey band < %.0f %%)' % (ck.TOL_SIGMA4 * 100)),
                fontsize=9)
    for ax in bots:
        ax.set_xticks(xs)
        ax.set_xticklabels(opens)
        ax.set_xlim(-0.5, len(opens) - 0.5)
        F.grid(ax, axis='y')
    bots[0].legend(loc='upper left', fontsize=7)
    F.save(fig, 'result.webp')


def series(c, kind):
    """probe(水深を見るセル Q)か flux(測線)の時系列: (時刻 分, 値)"""
    if kind == 'probe':
        rows = ck.read('result_%s/probes/probe%04d.csv' % (c, kmid(c) + 1))
        return np.array([r[1] for r in rows]), np.array([r[3] for r in rows])
    rows = ck.read('result_%s/fluxes/flux0001.csv' % c)
    return np.array([r[1] for r in rows]), np.array([r[2] for r in rows])


def result_series():
    fig, ax = F.figure(2, 2, width=11.0, height=7.2, sharex=True, gridspec_kw=dict(hspace=0.3, wspace=0.12))
    pts = mb.hydrograph()
    for k, suf in enumerate(('', '4')):
        for row, kind in enumerate(('probe', 'flux')):
            a = ax[row, k]
            for n, t1 in enumerate(mb.T_ENDS):
                a.axvspan(t1 - ck.T_WIN, t1, color=F.WINDOW, lw=0, zorder=0)
            for m, g in enumerate(('sw', 'sa', 'sab')):
                t, v = series(g + suf, kind)
                a.plot(t, v / (1.0 if kind == 'probe' else 1000.0), color=F.SERIES[m], lw=0.9, label=g + suf)
            if kind == 'flux':
                a.plot([p[0] for p in pts], [p[1] / 1000.0 for p in pts], color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
                       label=T('与えた流量', 'imposed discharge'))
                a.set_xlabel(T('時刻 (分)', 'time (min)'))
            F.grid(a)
            a.legend(loc='upper right', fontsize=7)
        ax[0, k].set_title(T('(a) 古い値の組み合わせ: 階段の直後のセル Q の水深' if not suf else
                             '(b) 4 つの値の組み合わせ: Q の水深',
                             '(a) Old values: depth at Q (just after the step)' if not suf else
                             '(b) Four values: depth at Q'), fontsize=9)
        ax[1, k].set_title(T('(c) 古い値の組み合わせ: 測線の流量' if not suf else '(d) 4 つの値の組み合わせ: 測線の流量',
                             '(c) Old values: transect discharge' if not suf else '(d) Four values: transect discharge'),
                           fontsize=9)
    ax[0, 0].set_ylabel(T('水深 (m)', 'depth (m)'))
    ax[1, 0].set_ylabel(T('流量 (1,000 m³/s)', 'discharge (1,000 m³/s)'))
    for row in range(2):
        lo = min(ax[row, 0].get_ylim()[0], ax[row, 1].get_ylim()[0])
        hi = max(ax[row, 0].get_ylim()[1], ax[row, 1].get_ylim()[1])
        for k in range(2):
            ax[row, k].set_ylim(min(lo, 0), hi)
    for k in range(2):
        ax[1, k].set_xlim(0, mb.T_END)
        ax[1, k].set_xticks(np.arange(0, mb.T_END + 1, 60))
    F.save(fig, 'result_series.webp')

if __name__ == '__main__':
    setup()
    setup_step()
    if all(os.path.exists(os.path.join(HERE, 'result_%s' % c, 'H9999.txt')) for c in CASES):
        result()
        result_series()
