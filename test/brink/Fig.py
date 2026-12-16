#!/usr/bin/env python3
"""test/brink の図: 池の出口の段落ちと、屈曲直後の辺の風上値(f_advection_bend)。

  python3 Fig.py        → figs/setup.webp・figs/setup_wide.webp(配置)・figs/result.webp・figs/result_wide.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力を作る make_brink.py の定数と関数から描き、理論の水面形も make_brink.py の数値積分(段落ちの限界流、
H2・H3、跳水の運動量関数)を使う。結果図は ./Run.sh の結果(result_<構成>/ のプローブ・測線・最終の水深)を、
検定(Check_brink.py)のクラス・関数で読み、同じ量(各段の終わりの水深・エネルギー水頭・跳水の位置、合流部の池の
終わりの 10 分の水深の振れ幅)を描く。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_brink as M  # noqa: E402

_argv = sys.argv
sys.argv = [_argv[0], 'old']            # Check_brink.py は引数で組を選ぶ(読み込みのためだけに old を渡す)
import Check_brink as C  # noqa: E402
sys.argv = _argv
os.chdir(HERE)                          # Check_brink.py のクラスは result_* をケースのディレクトリから読む

TIMES = [t for t, _ in C.levels()]      # 各段の終わり(40・80・120 分)
STAGE = [T('1 段目(2,000 m³/s)', 'stage 1 (2,000 m³/s)'), T('2 段目(4,000 m³/s)', 'stage 2 (4,000 m³/s)'),
         T('3 段目(6,000 m³/s)', 'stage 3 (6,000 m³/s)')]
Q2 = M.Q_LEVELS[1] / M.DX                # 図に使う 2 段目の単位幅流量 (m²/s)


def theory_brink(q):
    """段落ちの水路の、池と棚のセル中心の理論の水深(列 3〜I_BRINK + N_APRON)"""
    out = {}
    for i in range(3, M.I_BRINK + M.N_APRON + 1):
        x = (i - M.I_BRINK - 0.5) * M.DX
        out[i] = M.pool_depth(q, -x) if x < 0 else M.apron_depth(q, x)
    return out


def theory_lower(q):
    """落差の先の池の、下の池のセル(1〜N_MID)の理論の水深と、理論の跳水の位置"""
    xj = M.jump_position(q)
    h = []
    for c in range(1, M.N_MID + 1):
        x = (c - 0.5) * M.DX
        h.append(M.apron_depth(q, x) if xj is not None and x < xj else M.pool_depth(q, (M.N_MID - c + 0.5) * M.DX))
    return np.array(h), xj


def plan_cells(ax, cols, rows, wet, x0=0.0):
    """平面の小さな切り出し: wet(列, 行)が真のセルを水、ほかを岸として塗る(北が上)"""
    for i in cols:
        for j in rows:
            w = wet(i, j)
            F.rect(ax, i - 0.5, -j - 0.5, 1.0, 1.0, F.WATER if w else F.HIGH, ec='white', lw=0.8)
    ax.set_xlim(cols[0] - 0.5, cols[-1] + 0.5)
    ax.set_ylim(-rows[-1] - 0.5, -rows[0] + 0.5)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def flow_path(ax, cells, hi=()):
    """水路のセルの並びに沿う流れの矢印(斜めの連結は色を変える)"""
    for (i1, j1), (i2, j2) in zip(cells[:-1], cells[1:]):
        diag = j1 != j2
        F.arrow(ax, (i1 + 0.18 * (i2 - i1), -j1 - 0.18 * (j2 - j1)), (i2 - 0.18 * (i2 - i1), -j2 + 0.18 * (j2 - j1)),
                color=F.SERIES[1] if diag else F.FLOW, lw=1.8 if diag else 1.2)


def setup():
    fig = F.plt.figure(figsize=(11.0, 9.6))
    gs = fig.add_gridspec(3, 4, height_ratios=[1.0, 1.0, 0.72], hspace=0.5, wspace=0.12)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, :])
    pl = [fig.add_subplot(gs[2, k]) for k in range(4)]

    # (a) 段落ちの水路の縦断(直線)と、2 段目の理論の水面形
    cols = list(range(3, M.NX + 1))
    xc = np.array([(i - M.I_BRINK - 0.5) * M.DX for i in cols])
    zb = np.array([M.bed_brink(i) for i in cols])
    th = theory_brink(Q2)
    eta = np.array([M.bed_brink(i) + th[i] if i in th else M.bed_brink(i) for i in cols])
    F.section(a, xc, zb, eta, zmin=0.0)
    hc = M.hcrit(Q2)
    F.arrow(a, (-1035, 34), (-985, 31.5))
    F.label(a, -1040, 34.3, T('湧き出し(2 セル)', 'source (2 cells)'), ha='left', va='bottom')
    xt = (24 - M.I_BRINK - 0.5) * M.DX
    a.plot([xt, xt], [17, 30], color=F.TEXT, lw=2.0, zorder=6)
    F.label(a, xt + 15, 29, T('測線', 'transect'), ha='left', va='top')
    for x in C.X_POOL:
        F.probe(a, -x, 20 + M.pool_depth(Q2, x))
    F.label(a, -725, 20 + M.pool_depth(Q2, 725) + 1.2, T('判定 2・7 の位置(段落ちから 75〜725 m 上流)',
                                                        'positions of items 2 and 7 (75 to 725 m upstream of the brink)'),
            ha='left', va='bottom')
    F.label(a, -500, 12, T('池(水平、20 セル。H2 の低下背水)', 'pond (level, 20 cells; H2 drawdown)'), ha='center')
    F.label(a, 125, 8.5, T('棚(5 セル)\n射流(H3)', 'apron (5 cells)\nsupercritical (H3)'), ha='center')
    F.label(a, 560, 3.0, T('流出区間(勾配 2 %)', 'outflow reach (slope 2 %)'), ha='center')
    F.dim(a, (-12, 17), (-12, 20), T('段差 3 m', 'drop 3 m'), offset=(-75, 0))
    a.plot([0], [20 + hc], marker='o', ms=4.5, color=F.THEORY, zorder=8)
    F.label(a, -20, 20 + hc - 2.2, T('段落ちで限界水深 $h_c$ = %.1f m' % hc, 'critical depth $h_c$ = %.1f m at the brink' % hc),
            ha='right', va='top')
    F.arrow(a, (845, 6.5), (930, 6.5))
    F.label(a, 935, 6.5, T('自由流出', 'free outflow'), ha='left', va='center')
    a.set_xlim(-1060, 1060)
    a.set_ylim(0, 37)
    a.set_xlabel(T('段落ちからの距離 (m)(負は上流)', 'distance from the brink (m; negative upstream)'))
    a.set_ylabel(T('標高 (m)', 'elevation (m)'))
    a.set_title(T('(a) 段落ちの水路(st・dg。39 × 12 セル、Δx = 50 m)。水色は 2 段目(80 m²/s)の理論の水面',
                  '(a) Brink channel (st, dg; 39 × 12 cells, Δx = 50 m). Blue: theoretical surface at stage 2 (80 m²/s)'))

    # (b) 落差の先の池の水路の縦断(直線)と、2 段目の理論の水面形・跳水
    cols = list(range(3, M.NX_PL + 1))
    xc = np.array([(i - M.I_DROP1 - 0.5) * M.DX for i in cols])
    zb = np.array([M.bed_pool(i) for i in cols])
    hl, xj = theory_lower(Q2)
    eta = []
    for i in cols:
        x = (i - M.I_DROP1 - 0.5) * M.DX
        if i <= M.I_DROP1:
            eta.append(20 + M.pool_depth(Q2, -x))
        elif i <= M.I_DROP2:
            eta.append(17 + hl[i - M.I_DROP1 - 1])
        elif i <= M.I_DROP2 + M.N_APRON:
            eta.append(14 + M.apron_depth(Q2, x - M.N_MID * M.DX))
        else:
            eta.append(M.bed_pool(i))
    F.section(b, xc, zb, np.array(eta), zmin=0.0)
    b.axvline(xj, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), zorder=6)
    F.label(b, xj + 15, 35.5, T('跳水(理論 %.0f m)' % xj, 'hydraulic jump (theory %.0f m)' % xj), ha='left', va='top')
    F.label(b, 150, 19.8, T('射流(H3)', 'supercritical (H3)'), ha='center')
    F.label(b, 700, 22.0, T('常流(H2)', 'subcritical (H2)'), ha='center')
    F.label(b, -300, 12.5, T('上の池(12 セル)', 'upper pond (12 cells)'), ha='center')
    F.label(b, 500, 11.0, T('下の池(水平、20 セル)', 'lower pond (level, 20 cells)'), ha='center')
    F.dim(b, (-12, 17), (-12, 20), T('段差 3 m', 'drop 3 m'), offset=(-75, 0))
    F.dim(b, (988, 14), (988, 17), T('段差 3 m', 'drop 3 m'), offset=(-75, 0))
    F.label(b, 30, 3.0, T('足元のセル', 'foot cell'), ha='left')
    F.arrow(b, (-635, 34), (-585, 31.5))
    F.label(b, -640, 34.3, T('湧き出し', 'source'), ha='left', va='bottom')
    xt = (36 - M.I_DROP1 - 0.5) * M.DX
    b.plot([xt, xt], [14, 27], color=F.TEXT, lw=2.0, zorder=6)
    F.label(b, xt + 15, 26, T('測線', 'transect'), ha='left', va='top')
    b.set_xlim(-660, 1860)
    b.set_ylim(0, 37)
    b.set_xlabel(T('1 つ目の段差からの距離 (m)', 'distance from the first drop (m)'))
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 落差の先の池の水路(ps・pf・pb。51 × 12 セル)。水色は 2 段目の理論の水面',
                  '(b) Channel with a pond below the drop (ps, pf, pb; 51 × 12 cells). Blue: theory at stage 2'))

    # (c)〜(f) 水路が斜めに 1 行ずれる所の平面
    specs = [
        ('straight', M.row_brink, range(18, 26), M.I_BRINK, T('(c) st: 直線', '(c) st: straight')),
        ('diag', M.row_brink, range(18, 26), M.I_BRINK, T('(d) dg: 段落ちの直前で斜め', '(d) dg: diagonal before the brink')),
        ('pfoot', M.row_pool, range(11, 19), M.I_DROP1, T('(e) pf: 足元のセルの直後で斜め', '(e) pf: diagonal after the foot')),
        ('pbrink', M.row_pool, range(11, 19), M.I_DROP1, T('(f) pb: 段差の直前で斜め', '(f) pb: diagonal before the drop')),
    ]
    rows = list(range(4, 10))
    for ax, (kind, rowf, cr, idrop, title) in zip(pl, specs):
        cr = list(cr)
        plan_cells(ax, cr, rows, lambda i, j, k=kind, f=rowf: j == f(i, k))
        cells = [(i, rowf(i, kind)) for i in cr]
        flow_path(ax, cells)
        jd = rowf(idrop, kind)
        ax.plot([idrop + 0.5, idrop + 0.5], [-jd - 0.5, -jd + 0.5], color=F.WALL, lw=3.0, zorder=7)
        F.label(ax, idrop + 0.5, -jd + 0.6, T('段差', 'drop'), ha='center', va='bottom', fontsize=7.5)
        ax.set_title(title, fontsize=9)
    F.note(pl[0], 17.5, -9.9, T('水色: 水路のセル、灰色: 岸(河床 + 200 m)、橙の矢印: 斜めの連結',
                                'blue: channel cells, grey: banks (bed + 200 m), orange arrow: diagonal link'),
           ha='left', va='top', color=F.TEXT, fontsize=8)
    F.save(fig, 'setup.webp')


def junction_plan(ax, kind, title):
    """合流部の池の平面(Δx = 100 m。北が上)"""
    c = M.cells_junction(kind)
    pond = {M.JP_A: 'A', M.JP_B: 'B', M.JP_C: 'C', M.JP_D: 'D', M.JP_E: 'E', M.JP_F: 'F'}
    shelf = {}
    if kind == 'jpond':
        shelf = {(M.JP_A[0], M.JP_A[1] + 1): 'S', (M.JP_D[0], M.JP_D[1] + 1): 'N'}
    main = M.main_junction(kind)
    for i in range(1, M.NX_JP + 1):
        for j in range(1, M.NY_JP + 1):
            if (i, j) in pond:
                col = F.WATER
            elif (i, j) in shelf:
                col = '#d9e8f7'
            elif (i, j) in c:
                col = '#e8f1fb'
            else:
                col = F.HIGH
            F.rect(ax, i - 0.5, -j - 0.5, 1.0, 1.0, col, ec='white', lw=0.8)
    for ij, nm in list(pond.items()) + list(shelf.items()):
        ax.text(ij[0], -ij[1], nm, ha='center', va='center', fontsize=9.5, color=F.TEXT, zorder=8)
    for ij in [(i, M.JP_W[1]) for i in range(1, M.JP_W[0] + 1)]:
        ax.text(ij[0], -ij[1], 'W', ha='center', va='center', fontsize=7.5, color=F.TEXT2, zorder=8)
    for ij in main:
        ax.text(ij[0], -ij[1], 'M', ha='center', va='center', fontsize=7.5, color=F.TEXT2, zorder=8)
    # 流入と流出
    F.arrow(ax, (0.2, -M.JP_W[1] - 1.1), (1.0, -M.JP_W[1] - 0.45))
    F.label(ax, 0.6, -M.JP_W[1] - 1.2, T('西の水路の湧き出し', 'source of the west channel'), ha='left', va='top', fontsize=7.5)
    i0, j0 = main[-1]
    F.arrow(ax, (i0 + 0.9, -j0 - 0.9), (i0 + 0.35, -j0 - 0.35))
    F.label(ax, i0 + 1.0, -j0 - 0.95, T('本流の湧き出し', 'source of the main channel'), ha='left', va='top', fontsize=7.5)
    F.arrow(ax, (M.NX_JP + 0.55, -M.JP_A[1]), (M.NX_JP + 1.5, -M.JP_A[1]))
    ax.plot([13, 13], [-0.5, -M.NY_JP - 0.5], color=F.TEXT, lw=1.8, zorder=7)
    F.label(ax, 13.1, -1.0, T('測線', 'transect'), ha='left', va='center', fontsize=7.5)
    F.note(ax, M.JP_W[0] + 0.5, -M.JP_W[1] + 0.75, T('段差 15 m', 'drop 15 m'), ha='right', va='bottom', color=F.TEXT,
           fontsize=7.5)
    F.note(ax, M.JP_F[0] + 0.5, -M.JP_F[1] + 0.75, T('段差 26 m', 'drop 26 m'), ha='left', va='bottom', color=F.TEXT,
           fontsize=7.5)
    jm = main[0]
    if kind == 'jpond':
        F.note(ax, jm[0] - 0.6, -jm[1], T('段差 36 m', 'drop 36 m'), ha='right', va='center', color=F.TEXT, fontsize=7.5)
    else:
        F.note(ax, jm[0] + 0.6, -jm[1], T('段差 36 m', 'drop 36 m'), ha='left', va='center', color=F.TEXT, fontsize=7.5)
    ax.set_xlim(0.5, M.NX_JP + 1.6)
    ax.set_ylim(-M.NY_JP - 0.5, -0.5)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title(title, fontsize=9.5)


def setup_wide():
    fig = F.plt.figure(figsize=(11.0, 8.0))
    gs = fig.add_gridspec(2, 1, height_ratios=[0.72, 1.0], hspace=0.1)
    g1 = gs[0].subgridspec(1, 2, width_ratios=[1.6, 1.0], wspace=0.1)
    g2 = gs[1].subgridspec(1, 2, wspace=0.06)
    a = fig.add_subplot(g1[0])
    b = fig.add_subplot(g1[1])
    c = fig.add_subplot(g2[0])
    d = fig.add_subplot(g2[1])

    # (a) 東と北東のリンクが交互に並ぶ水路(全体)
    cells = M.path_stair()
    wet = {(i, j) for i, j, _ in cells}
    nys = M.ny_stair()
    ka, kb = int(0.4 * len(cells)), int(0.8 * len(cells))
    seg = {(i, j) for i, j, _ in cells[ka:kb]}
    for i in range(1, M.NX_ST + 1):
        for j in range(1, nys + 1):
            F.rect(a, i - 0.5, -j - 0.5, 1.0, 1.0, F.WATER if (i, j) in wet else F.HIGH, ec='none')
    for i, j in seg:
        F.rect(a, i - 0.5, -j - 0.5, 1.0, 1.0, 'none', ec=F.TEXT, lw=0.7, zorder=4)
    F.arrow(a, (-4.5, -cells[0][1]), (0.3, -cells[0][1]))
    F.label(a, -4.5, -cells[0][1] - 1.5, T('区間流入\n200 m³/s', 'section inflow\n200 m³/s'), ha='left', va='top', fontsize=7.5)
    F.arrow(a, (M.NX_ST + 0.7, -cells[-1][1]), (M.NX_ST + 5.0, -cells[-1][1]))
    F.label(a, 44, -34, T('黒枠: 判定 10・11 の区間(路の 40〜80 %)', 'black outline: reach of items 10 and 11\n(40 to 80 % of the path)'),
            ha='left', va='center', fontsize=7.5)
    a.set_xlim(-5, M.NX_ST + 5.5)
    a.set_ylim(-nys - 0.5, -0.5)
    a.set_aspect('equal')
    a.set_xticks([])
    a.set_yticks([])
    for sp in a.spines.values():
        sp.set_visible(False)
    a.set_title(T('(a) sr: 東と北東のリンクが交互に並ぶ 1 セル幅の水路\n(80 × 39 セル、勾配 0.005、n = 0.03)',
                  '(a) sr: one-cell channel of alternating east and north-east links\n(80 × 39 cells, slope 0.005, n = 0.03)'),
                fontsize=9.5)

    # (b) 幅 2 セルの直線の水路(上流端の部分)
    cols = list(range(1, 13))
    plan_cells(b, cols, list(range(1, M.NY_WD + 1)), lambda i, j: j in M.ROWS_WD)
    j4 = M.ROWS_WD[0]
    b.plot([5, 6], [-(j4 - 1), -j4], color=F.TEXT2, lw=1.0, ls=(0, (2, 2)), zorder=6)
    b.plot([5.5], [-(j4 - 0.5)], marker='x', ms=7, mew=1.6, color=F.WALL, zorder=7)
    F.arrow(b, (6, -j4), (7, -(j4 + 1)), color=F.SERIES[1], lw=1.8)
    b.plot([6], [-j4], marker='o', ms=5, color=F.SERIES[1], mec='white', mew=0.8, zorder=8)
    F.arrow(b, (-0.4, -4.5), (0.4, -4.5))
    F.label(b, 0.6, -6.6, T('区間流入 400 m³/s(2 セル)', 'section inflow 400 m³/s (2 cells)'), ha='left', va='center',
            fontsize=7.5)
    F.label(b, 6.0, -1.6, T('岸沿いの斜めのリンク(橙)は、\n同じ線の風上側が壁(×)', 'a diagonal link along the bank (orange)\nhas a wall upwind on its line (×)'),
            ha='left', va='center', fontsize=7.5)
    b.set_xlim(-0.6, 12.5)
    b.set_title(T('(b) wd: 幅 2 セルの直線の水路(80 × 8 セルの上流端)', '(b) wd: straight channel two cells wide (west end of 80 × 8)'),
                fontsize=9.5)

    # (c)(d) 合流部の池
    junction_plan(c, 'jpond', T('(c) jp: 合流部の池。本流が斜めに入る\n(18 × 13 セル、Δx = 100 m)',
                               '(c) jp: junction pond, main stream entering diagonally\n(18 × 13 cells, Δx = 100 m)'))
    junction_plan(d, 'jtee', T('(d) jt: 本流が南からまっすぐ入る\n(同じ大きさ)', '(d) jt: main stream entering straight from the south\n(same size)'))
    F.note(c, 0.6, -M.NY_JP - 0.6, T('濃い水色: 池(河床 100 m)、淡い水色: 水路と、池より 9 m(S)・6 m(N)高い棚、灰色: 岸(+300 m)',
                                     'dark blue: pond (bed 100 m), light blue: channels and shelves 9 m (S) and 6 m (N) above the pond, grey: banks (+300 m)'),
           ha='left', va='top', color=F.TEXT, fontsize=7.5)
    F.save(fig, 'setup_wide.webp')


def result():
    fig = F.plt.figure(figsize=(11.4, 11.6))
    gs = fig.add_gridspec(3, 2, hspace=0.42, wspace=0.2)
    a, b = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
    c, d = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
    e, f = fig.add_subplot(gs[2, 0]), fig.add_subplot(gs[2, 1])
    t2 = TIMES[1]
    cases = {n: C.Case(n) for n in ('st0', 'dg1', 'dg0', 'dg2')}
    lab = {'st0': T('st0(直線。st1・新しい組も同じ)', 'st0 (straight; st1 and the new group are identical)'),
           'dg1': T('dg1(斜め、1)', 'dg1 (diagonal, 1)'), 'dg0': T('dg0(斜め、0)', 'dg0 (diagonal, 0)')}

    # (a) 段落ちの水路の水面(2 段目の終わり)
    cols = list(range(3, M.NX + 1))
    xc = np.array([(i - M.I_BRINK - 0.5) * M.DX for i in cols])
    zb = np.array([M.bed_brink(i) for i in cols])
    F.section(a, xc, zb, None, zmin=0.0)
    th = theory_brink(cases['st0'].q(t2))
    xt = np.array([(i - M.I_BRINK - 0.5) * M.DX for i in th])
    a.plot(xt, [M.bed_brink(i) + th[i] for i in th], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), marker='.', ms=3,
           label=T('1 次元の理論(H2・H3)', '1-D theory (H2, H3)'), zorder=6)
    for n, name in enumerate(('st0', 'dg1', 'dg0')):
        cs = cases[name]
        xs_, es_ = F.steps(xc, [M.bed_brink(i) + cs.h(i, t2) for i in cols])
        a.plot(xs_, es_, color=F.SERIES[n], lw=1.3 - 0.2 * n, label=lab[name], zorder=5)
    a.set_xlim(-1000, 850)
    a.set_ylim(0, 36)
    a.set_xlabel(T('段落ちからの距離 (m)', 'distance from the brink (m)'))
    a.set_ylabel(T('水位 (m)', 'water level (m)'))
    a.set_title(T('(a) 段落ちの水路の水位(2 段目の終わり、80 分)', '(a) Water level in the brink channel (end of stage 2, 80 min)'))
    a.legend(loc='lower left', fontsize=7.5)
    F.grid(a)

    # (b) 池から棚へのエネルギー水頭(2 段目の終わり)
    ip = C.col_pool(C.X_EPOOL)
    cols_e = list(range(ip, M.I_BRINK + M.N_APRON + 1))
    xe = np.array([(i - M.I_BRINK - 0.5) * M.DX for i in cols_e])
    F.band(b, -6, C.TOL_E)
    b.axhline(C.E_EXCESS, color=F.THEORY, lw=0.8, ls=(0, (4, 2)))
    F.note(b, -470, C.E_EXCESS + 0.4, T('判定 9: dg0 の棚の先頭 > +5 m', 'item 9: dg0 apron cell 1 > +5 m'), va='bottom')
    F.note(b, -470, C.TOL_E + 0.4, T('判定 6: dg1 の棚の 1〜4 番目 ≤ +0.2 m', 'item 6: dg1 apron cells 1-4 ≤ +0.2 m'), va='bottom')
    for n, name in enumerate(('st0', 'dg1', 'dg0')):
        cs = cases[name]
        e0 = cs.energy(ip, t2)
        de = [cs.energy(i, t2) - e0 for i in cols_e]
        b.plot(xe, de, color=F.SERIES[n], lw=1.2, marker='o', ms=3.5, label=lab[name])
    b.axvline(0, color=F.TEXT2, lw=0.6)
    F.note(b, 8, -5.5, T('段落ち', 'brink'), ha='left', va='bottom')
    b.set_xlim(-500, 260)
    b.set_ylim(-6, 26)
    b.set_xlabel(T('段落ちからの距離 (m)', 'distance from the brink (m)'))
    b.set_ylabel(T('エネルギー水頭の差 (m)', 'energy head difference (m)'))
    b.set_title(T('(b) エネルギー水頭 − 池(475 m 上流)の値(2 段目の終わり)', '(b) Energy head − pond value 475 m upstream (end of stage 2)'))
    b.legend(loc='upper left', fontsize=7.5, bbox_to_anchor=(0.0, 0.92))
    F.grid(b)

    # (c)(d) 理論との比(st0、dg1・dg2)
    xpool = [-x for x in C.X_POOL]
    xapr = [(k - 0.5) * M.DX for k in range(1, C.N_CHK + 1)]
    for ax, names, pool_tol, apr_lo, apr_hi, title in (
            (c, ('st0',), None, C.APRON_LO, C.APRON_HI,
             T('(c) st0 の水深 ÷ 理論 − 1(判定 2・3。灰色: 許容)', '(c) st0 depth / theory − 1 (items 2, 3; grey: allowance)')),
            (d, ('dg1', 'dg2'), C.TOL_POOL_DG, 1.0, C.APRON_HI_DG,
             T('(d) dg1・dg2 の水深 ÷ 理論 − 1(判定 7・8)', '(d) dg1, dg2 depth / theory − 1 (items 7, 8)'))):
        if pool_tol is None:
            F.rect(ax, -760, -100 * C.TOL_POOL, 660, 200 * C.TOL_POOL, F.BAND, zorder=0)
            F.rect(ax, -100, -100 * C.TOL_POOL75, 50, 200 * C.TOL_POOL75, F.BAND, zorder=0)
        else:
            F.rect(ax, -760, -100 * pool_tol, 660, 200 * pool_tol, F.BAND, zorder=0)
        F.rect(ax, 0, 100 * (apr_lo - 1), 200, 100 * (apr_hi - apr_lo), F.BAND, zorder=0)
        for m, name in enumerate(names):
            cs = cases[name]
            for k, t in enumerate(TIMES):
                q = cs.q(t)
                xs = [x for x in xpool if pool_tol is None or -x >= 100.0]
                yp = [100 * (cs.h(C.col_pool(-x), t) / M.pool_depth(q, -x) - 1) for x in xs]
                ya = [100 * (cs.h(M.I_BRINK + kk, t) / M.apron_depth(q, (kk - 0.5) * M.DX) - 1) for kk in range(1, C.N_CHK + 1)]
                kw = dict(color=F.SERIES[k], marker='o' if m == 0 else 's', ms=4.5, lw=1.0,
                          mfc=F.SERIES[k] if m == 0 else 'white', ls='-' if m == 0 else (0, (3, 2)))
                ax.plot(xs, yp, label=('%s: %s' % (name, STAGE[k])) if m == 0 else None, **kw)
                ax.plot(xapr, ya, **kw)
        ax.axhline(0, color=F.THEORY, lw=0.8)
        ax.axvline(0, color=F.TEXT2, lw=0.6)
        ax.set_xlim(-760, 210)
        ax.set_xlabel(T('段落ちからの距離 (m)(左: 池、右: 棚の 1〜4 番目)', 'distance from the brink (m; left: pond, right: apron cells 1-4)'))
        ax.set_ylabel(T('水深 ÷ 理論 − 1 (%)', 'depth / theory − 1 (%)'))
        ax.set_title(title)
        F.grid(ax)
    c.set_ylim(-8, 15)
    d.set_ylim(-8, 32)
    c.legend(loc='upper left', fontsize=7)
    hd, lb = d.get_legend_handles_labels()
    d.legend(hd, lb, loc='upper left', fontsize=7)
    F.note(d, -740, -6.5, T('白抜き・破線は dg2(新しい組。f_advection_bend = 2)', 'open markers, dashed: dg2 (new group, f_advection_bend = 2)'),
           ha='left', va='bottom', color=F.TEXT)

    # (e) 下の池の水深(2 段目の終わり)
    pcs = {n: C.PoolCase(n) for n in ('ps1', 'pf1', 'pf0', 'pb1', 'pb0', 'pf2', 'pb2')}
    xm = np.array([(k - 0.5) * M.DX for k in range(1, M.N_MID + 1)])
    hl, xj = theory_lower(pcs['ps1'].q(t2))
    e.plot(xm, hl, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), marker='.', ms=3,
           label=T('1 次元の理論(跳水 %.0f m)' % xj, '1-D theory (jump at %.0f m)' % xj), zorder=6)
    plab = {'ps1': T('ps1(直線)', 'ps1 (straight)'), 'pf1': T('pf1(足元の直後が斜め、1)', 'pf1 (diagonal after the foot, 1)'),
            'pf0': T('pf0(同、0)', 'pf0 (same, 0)'), 'pb1': T('pb1(段差の直前が斜め、1)', 'pb1 (diagonal before the drop, 1)'),
            'pb0': T('pb0(同、0)', 'pb0 (same, 0)')}
    for n, name in enumerate(('ps1', 'pf1', 'pf0', 'pb1', 'pb0')):
        e.plot(xm, pcs[name].mid(t2), color=F.SERIES[n], lw=1.2, marker='o', ms=3, label=plab[name])
    hc = M.hcrit(pcs['ps1'].q(t2))
    e.axhline(hc, color=F.TEXT2, lw=0.7, ls=(0, (1, 2)))
    F.note(e, 440, hc + 0.15, T('限界水深 %.2f m' % hc, 'critical depth %.2f m' % hc), ha='left', va='bottom')
    e.set_xlim(0, 1000)
    e.set_ylim(0, 13.5)
    e.set_xlabel(T('足元からの距離 (m)(下の池の 20 セル)', 'distance from the foot (m; 20 cells of the lower pond)'))
    e.set_ylabel(T('水深 (m)', 'depth (m)'))
    e.set_title(T('(e) 下の池の水深(2 段目の終わり)', '(e) Depth in the lower pond (end of stage 2)'))
    e.legend(loc='lower right', fontsize=7, ncol=2)
    F.grid(e)

    # (f) 跳水の位置
    qs = [pcs['ps1'].q(t) for t in TIMES]
    xth = [M.jump_position(q) for q in qs]
    xx = np.arange(3)
    for k in range(3):
        F.rect(f, k - 0.42, xth[k] - C.JUMP_UP, 0.84, C.JUMP_UP + C.JUMP_DN, F.BAND, zorder=0)
    f.plot(xx, xth, color=F.THEORY, lw=0, marker='_', ms=22, mew=1.6, label=T('理論', 'theory'), zorder=6)
    off = {'ps1': -0.24, 'pf1': -0.12, 'pf0': 0.0, 'pb1': 0.12, 'pb0': 0.24}
    for n, name in enumerate(('ps1', 'pf1', 'pf0', 'pb1', 'pb0')):
        ys = []
        for t in TIMES:
            x = pcs[name].jump(t)
            ys.append(1000.0 if x is None else x)
        f.plot(xx + off[name], ys, color=F.SERIES[n], lw=0, marker='o', ms=6, label=plab[name], zorder=7)
        if name in ('pf1', 'pb1'):
            alt = {'pf1': 'pf2', 'pb1': 'pb2'}[name]
            y2 = [pcs[alt].jump(t) for t in TIMES]
            f.plot(xx + off[name] + 0.05, y2, color=F.SERIES[n], lw=0, marker='o', ms=6, mfc='white', zorder=7)
    f.axhline(1000, color=F.TEXT2, lw=0.6, ls=(0, (1, 2)))
    F.note(f, -0.45, 985, T('1,000 m = 下の池の外(pb0 の 2・3 段目)', '1,000 m = outside the lower pond (pb0, stages 2 and 3)'),
           ha='left', va='top')
    F.note(f, -0.45, 930, T('白抜き: 新しい組の pf2・pb2', 'open: pf2, pb2 of the new group'), ha='left', va='top')
    f.set_xticks(xx)
    f.set_xticklabels(['%s\nq = %.0f m²/s' % (STAGE[k].split('(')[0], qs[k]) for k in range(3)], fontsize=8)
    f.set_xlim(-0.5, 2.5)
    f.set_ylim(-30, 1050)
    f.set_ylabel(T('跳水の位置(足元から。m)', 'jump position (from the foot, m)'))
    f.set_title(T('(f) 跳水の位置(灰色: 判定 12 の許容。理論の −150〜+25 m)', '(f) Jump position (grey: item 12, theory −150 to +25 m)'))
    f.legend(loc='center right', fontsize=7, bbox_to_anchor=(1.0, 0.68))
    F.grid(f, axis='y')
    F.save(fig, 'result.webp')


def result_wide():
    fig = F.plt.figure(figsize=(11.4, 8.4))
    gs = fig.add_gridspec(2, 2, hspace=0.4, wspace=0.22)
    a, b = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
    c, d = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
    role = {'0': F.SERIES[0], '1': F.SERIES[1], '0n': F.SERIES[2], '2': F.SERIES[3]}

    # (a) 等流の水路の、路に沿う最終の水深(sr: 1 セル幅の階段状、wd: 幅 2 セルの直線)
    cells = M.path_stair()
    ka, kb = int(0.4 * len(cells)), int(0.8 * len(cells))
    F.band(a, ka + 0.5, kb + 0.5, axis='x')
    hn = (M.Q_ST / M.DX * M.N_ST_MAN / M.S_ST ** 0.5) ** 0.6
    a.axhspan(hn * (1 - C.TOL_WD), hn * (1 + C.TOL_WD), color=F.TEXT2, alpha=0.25, lw=0, zorder=1)
    a.axhline(hn, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), zorder=2)
    F.note(a, 9, hn + 0.006, T('マニングの等流の水深 %.3f m(wd。判定 19 は ±0.2 %%)' % hn,
                               'Manning normal depth %.3f m (wd; item 19: ±0.2 %%)' % hn), ha='left', va='bottom')
    kk = np.arange(1, len(cells) + 1)
    for name, key, kw in (('sr0', '0', dict(lw=1.3)), ('sr1', '1', dict(lw=1.1)),
                          ('sr2', '2', dict(lw=0, marker='o', ms=3.0, mfc='white'))):
        hh = C.last_depth('result_' + name)
        a.plot(kk, [hh[j - 1][i - 1] for i, j, _ in cells], color=role[key], label=name, **kw)
    for name, key, kw in (('wd0', '0', dict(lw=1.3)), ('wd1', '1', dict(lw=0, marker='s', ms=3.0, mfc='white'))):
        hh = C.last_depth('result_' + name)
        a.plot(kk, [np.mean([hh[j - 1][i - 1] for j in M.ROWS_WD]) for i in range(1, M.NX_WD + 1)],
               color=role[key], label=name, **kw)
    F.note(a, (ka + kb) / 2 + 0.5, 1.597, T('判定 10・11 の区間\n(路の 40〜80 %)', 'reach of items 10, 11\n(40 to 80 % of the path)'),
           ha='center', va='top')
    F.note(a, 8, 1.553, T('sr(1 セル幅、東と北東が交互)', 'sr (one cell, east and north-east alternate)'), ha='left', va='bottom')
    F.note(a, 78, hn - 0.008, T('wd(幅 2 セル)', 'wd (two cells wide)'), ha='right', va='top')
    a.set_xlim(0, 81)
    a.set_ylim(1.30, 1.60)
    a.set_xlabel(T('路に沿うセルの番号(上流端から)', 'cell number along the path (from the upstream end)'))
    a.set_ylabel(T('水深 (m)', 'depth (m)'))
    a.set_title(T('(a) 等流の水路の水深(計算の終わり)', '(a) Depth in the uniform-flow channels (end of run)'))
    a.legend(loc='center', fontsize=7.5, ncol=5, bbox_to_anchor=(0.5, 0.45))
    F.grid(a)

    # (b)(c) 合流部の池の湾の奥 A の水深の時系列
    wins = [(t - C.T_WIN, t) for t, _, _ in C.stages()]
    for ax, names, title in (
            (b, (('jp0', '0'), ('jp1', '1'), ('jp0n', '0n'), ('jp2', '2')),
             T('(b) jp(本流が斜めに入る池)の A の水深', '(b) Depth at A, jp (main stream entering diagonally)')),
            (c, (('jt0', '0'), ('jt1', '1'), ('jt0n', '0n'), ('jt2', '2')),
             T('(c) jt(本流が南からまっすぐ入る)の A の水深', '(c) Depth at A, jt (main stream entering straight)'))):
        for w0, w1 in wins:
            F.band(ax, w0, w1, axis='x')
        for name, key in names:
            rows = C.JunctionCase(name).pb[0]
            ax.plot([r[1] for r in rows], [r[3] for r in rows], color=role[key], lw=0.9 if key in ('0', '1') else 0.8,
                    label=name, zorder=4 if key in ('1', '2') else 3)
        ax.set_xlim(0, 120)
        ax.set_xticks(range(0, 121, 20))
        ax.set_xlabel(T('時刻 (分)', 'time (min)'))
        ax.set_ylabel(T('水深 (m)', 'depth (m)'))
        ax.set_title(title)
        ax.legend(loc='upper left', fontsize=7.5, ncol=2)
        F.grid(ax)
    b.set_ylim(0, 3.2)
    c.set_ylim(0, 5.2)
    F.note(b, 119, 0.12, T('灰色: 振れ幅を取る各段の終わりの 10 分', 'grey: last 10 min of each stage, where the range is taken'),
           ha='right', va='bottom')

    # (d) 各段の終わりの 10 分の、池の 4 セルの水深の振れ幅の最大
    floor = 1.0e-5
    xs = np.arange(3)
    groups = [('jp0', '0', 'o'), ('jp1', '1', 'o'), ('jp0n', '0n', 'o'), ('jp2', '2', 'o'),
              ('jt0', '0', 's'), ('jt1', '1', 's'), ('jt0n', '0n', 's'), ('jt2', '2', 's')]
    for k, (name, key, mk) in enumerate(groups):
        jc = C.JunctionCase(name)
        r = [max(v for _, v in jc.stat(t)) for t, _, _ in C.stages()]
        x = xs - 0.28 + 0.08 * k
        y = [max(v, floor) for v in r]
        d.plot(x, y, lw=0, marker=mk, ms=6.0, color=role[key], mfc=role[key] if mk == 's' else 'white', mew=1.4,
               label=name, zorder=5)
    for yv, txt in ((C.RANGE_JP, T('判定 20・21 の上限 0.05 m(jp)', 'items 20, 21: at most 0.05 m (jp)')),
                    (C.RANGE_JT, T('判定 23 の上限 0.10 m(jt1)', 'item 23: at most 0.10 m (jt1)')),
                    (C.RANGE_JP_DEF, T('判定 22 の下限 0.3 m(jt0。A の振れ幅)', 'item 22: more than 0.3 m (jt0, at A)'))):
        d.axhline(yv, color=F.THEORY, lw=0.8, ls=(0, (4, 2)), zorder=2)
        F.note(d, 2.47, yv * 1.12, txt, ha='right', va='bottom')
    d.set_yscale('log')
    d.set_ylim(0.6e-5, 6.0)
    d.set_xlim(-0.5, 2.5)
    d.set_xticks(xs)
    d.set_xticklabels([T('1 段目\n30〜40 分', 'stage 1\n30-40 min'), T('2 段目\n70〜80 分', 'stage 2\n70-80 min'),
                       T('3 段目\n110〜120 分', 'stage 3\n110-120 min')], fontsize=8)
    d.set_ylabel(T('水深の振れ幅の最大 (m)', 'largest depth range (m)'))
    d.set_title(T('(d) 池の 4 セル(A〜D)の水深の振れ幅', '(d) Depth range in the four pond cells (A-D)'))
    d.legend(loc='center right', fontsize=7, ncol=2, bbox_to_anchor=(1.0, 0.45))
    d.set_xlabel(T('○: jp、■: jt。出力の桁(10⁻⁵ m)未満は下端に描く', '○: jp, ■: jt; values below the output resolution (10⁻⁵ m) are drawn at the bottom'),
                 fontsize=8)
    F.grid(d, axis='y')
    F.save(fig, 'result_wide.webp')


if __name__ == '__main__':
    setup()
    setup_wide()
    result()
    result_wide()
