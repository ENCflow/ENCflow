#!/usr/bin/env python3
"""test/wallflow の図: 仮想壁面を越える流量と壁の長さ(&list_enc の f_wall_length)。

  python3 Fig.py        → figs/setup.svg(配置)・figs/result.svg(結果)・figs/edge.svg(型 3 の辺を横切る壁)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の幾何(make_wallflow.py)から描く。結果図は ./Run.sh の結果(result_<構成>/)を、検定
(Check_wallflow.py)と同じ関数で読む。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_wallflow as M  # noqa: E402
import Check_wallflow as C  # noqa: E402

AXIS, DIAG = F.SERIES[0], F.SERIES[1]     # 配置図: 軸の辺・斜めの辺
NEW, OLD, FOUR = F.SERIES[0], F.SERIES[1], F.SERIES[2]        # 結果図: f_wall_length = 1・0、4 近傍
MARK = {'wide': 'o', 'one8': 's', 'one4': 'D', 'sea': '^', 'ridge': 'v'}
KIND = {'wide': T('幅の広い川の堤防', 'levee, wide river'), 'one8': T('幅 1 セルの川(角でつながる)', 'one-cell river, corners'),
        'one4': T('幅 1 セルの川(辺でつながる)', 'one-cell river, sides'), 'sea': T('海岸堤防', 'seawall'),
        'ridge': T('水田の畦畔', 'paddy ridge')}
SLOPE = {(0, 1): '0°', (1, 3): '18.4°', (1, 2): '26.6°', (1, 1): '45°'}


def plan(ax, p, a0, a1, c0, c1, opened=(), hide=()):
    """区画の一部の平面図: 水と陸のセル、階段の壁、壁をまたぐ辺。opened: 破堤したサイト(セルの組)。"""
    wet = {(a, c): p.water(a, c) for a in range(a0, a1) for c in range(c0, c1)}
    for (a, c), w in wet.items():
        F.rect(ax, c - 0.5, a - 0.5, 1, 1, F.WATER if w else F.GROUND, ec='white', lw=0.8)
    open_faces = {frozenset(s) for s in opened}
    for (a, c), w in wet.items():
        for da, dc in ((0, 1), (1, 0)):
            q = (a + da, c + dc)
            if q in wet and wet[q] != w and frozenset(((a, c), q)) not in open_faces:
                x, y = ((c + 0.5, c + 0.5), (a - 0.5, a + 0.5)) if dc else ((c - 0.5, c + 0.5), (a + 0.5, a + 0.5))
                ax.plot(x, y, color=F.WALL, lw=2.6, solid_capstyle='butt', zorder=5)
        for da, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
            q = (a + da, c + dc)
            if q not in wet or (a, c, da, dc) in hide:
                continue
            corner = da and dc and wet[(a + da, c)] == wet[(a, c + dc)] != w and wet[q] == w
            if corner and not w:                                  # 川をまたいで陸どうしを結ぶ辺(閉じる)
                ax.plot((c, q[1]), (a, q[0]), color=F.TEXT2, lw=1.0, ls=(0, (2, 2)), zorder=6)
                ax.plot([c + dc / 2], [a + da / 2], marker='x', ms=6, mew=1.6, color=F.TEXT, zorder=7)
            elif wet[q] != w and not opened:
                ax.plot((c, q[1]), (a, q[0]), color=DIAG if da and dc else AXIS, lw=1.6, solid_capstyle='round', zorder=6)
            elif wet[q] != w:
                n = sum(frozenset(s) in open_faces for s in (((a, c), (a + da, c)), ((a, c + dc), q), ((a, c), (a, c + dc)),
                                                              ((a + da, c), q))) if da and dc else 0
                if da and dc and n:
                    ax.plot((c, q[1]), (a, q[0]), color=DIAG, lw=1.6 if n == 2 else 1.0,
                            ls='-' if n == 2 else (0, (3, 1.5)), zorder=6)
                elif frozenset(((a, c), q)) in open_faces:
                    ax.plot((c, q[1]), (a, q[0]), color=AXIS, lw=1.6, solid_capstyle='round', zorder=6)
    ax.set_xlim(c0 - 0.5, c1 - 0.5)
    ax.set_ylim(a1 - 0.5, a0 - 0.5)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def wall(ax, x, z0, z1):
    ax.plot([x, x], [z0, z1], color=F.WALL, lw=2.6, solid_capstyle='butt', zorder=6)


def cross(ax, zb, eta, walls, zmin, zmax, title, ylabel=True):
    x = np.arange(len(zb)) + 0.5
    F.section(ax, x, zb, eta, zmin=zmin)
    for xw, z0, z1 in walls:
        wall(ax, xw, z0, z1)
    ax.set_xlim(0, len(zb))
    ax.set_ylim(zmin, zmax)
    ax.set_xlabel(T('壁に直角な向き (セル)', 'across the wall (cells)'))
    if ylabel:
        ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ax.set_title(title)


def setup():
    from matplotlib.lines import Line2D
    fig = F.plt.figure(figsize=(12.0, 7.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.35, 1.0], hspace=0.38, wspace=0.24)
    a, b, c, d, e, f = (fig.add_subplot(gs[k // 3, k % 3]) for k in range(6))
    panel = {(p.kind, p.t): p for p in M.OVER if not p.turn}
    plan(a, panel['wide', (1, 2)], 6, 13, 3, 12)
    F.label(a, 4.4, 11.6, T('川', 'river'), ha='center', va='center')
    F.label(a, 10.0, 7.2, T('陸', 'land'), ha='center', va='center')
    a.set_title(T('(a) 幅の広い川(θ = 26.6°)', '(a) wide river (θ = 26.6°)'))
    a.legend(handles=[Line2D([], [], color=F.WALL, lw=2.6, label=T('堤防(セルの境の壁)', 'levee (wall on cell faces)')),
                      Line2D([], [], color=AXIS, lw=1.6, label=T('軸の辺(長さの分担 0.414Δ)', 'edge along an axis (share 0.414Δ)')),
                      Line2D([], [], color=DIAG, lw=1.6, label=T('斜めの辺(同 0.293Δ)', 'diagonal edge (share 0.293Δ)'))],
             loc='upper center', bbox_to_anchor=(0.5, -0.01), ncol=1)
    plan(b, panel['one8', (1, 1)], 6, 13, 7, 16)
    F.label(b, 8.0, 11.6, T('陸', 'land'), ha='center', va='center')
    F.label(b, 14.4, 7.2, T('陸', 'land'), ha='center', va='center')
    b.set_title(T('(b) 幅 1 セルの川(θ = 45°。角でつながる)', '(b) one-cell river (θ = 45°, joined at corners)'))
    b.legend(handles=[Line2D([], [], color=F.TEXT2, lw=1.0, ls=(0, (2, 2)), marker='x', ms=6, mew=1.6, mec=F.TEXT,
                             label=T('閉じる辺(陸どうしが川をまたぐ)', 'closed (land to land across the river)')),
                      Line2D([], [], color=AXIS, lw=1.6, label=T('軸の辺(分担 0.707Δ。閉じた分を足す)',
                                                                 'edge along an axis (share 0.707Δ)'))],
             loc='upper center', bbox_to_anchor=(0.5, -0.01), ncol=1)
    g = panel['gap', (0, 1)]
    sites = M.gap_sites(g)[1][1]
    plan(c, g, 12, 18, 0, 8, opened=sites)
    F.label(c, 1.0, 16.6, T('川', 'river'), ha='center', va='center')
    F.label(c, 6.0, 16.6, T('陸', 'land'), ha='center', va='center')
    c.set_title(T('(c) 2 サイトの破堤口(θ = 0°)', '(c) breach of 2 sites (θ = 0°)'))
    c.legend(handles=[Line2D([], [], color=AXIS, lw=1.6, label=T('開いた軸の辺(サイト)', 'open edge along an axis (site)')),
                      Line2D([], [], color=DIAG, lw=1.6, label=T('全部が開いた斜めの辺', 'diagonal edge, fully open')),
                      Line2D([], [], color=DIAG, lw=1.0, ls=(0, (3, 1.5)),
                             label=T('半分だけ開いた斜めの辺', 'diagonal edge, half open'))],
             loc='upper center', bbox_to_anchor=(0.5, -0.01), ncol=1)

    zb = [M.Z_WATER] * 4 + [M.Z_LAND] * 4
    cross(d, zb, [M.CREST + M.H1] * 4 + [0.0] * 4, [(4, M.Z_LAND, M.CREST)], -3.0, 3.4,
          T('(d) over: 堤防・海岸堤防の断面', '(d) over: section of the levee and seawall'))
    d.plot([4, 5.2], [M.CREST, M.CREST], color=F.TEXT2, lw=0.7, ls=(0, (3, 2)))
    d.plot([4, 5.2], [M.CREST + M.H1] * 2, color=F.TEXT2, lw=0.7, ls=(0, (3, 2)))
    F.label(d, 5.3, M.CREST + M.H1 / 2, T('越流水深 0.5 m', 'head 0.5 m'), ha='left', va='center')
    F.label(d, 6.2, 0.7, T('乾いた陸', 'dry land'), ha='center', va='center')
    zb = [0.0] * 4 + [M.Z_WATER] + [0.0] * 4
    cross(e, zb, [M.H_LEAK] * 4 + [M.Z_WATER + 1.0] + [0.0] * 4, [(4, 0.0, 10.0), (5, 0.0, 10.0)], -3.0, 11.0,
          T('(e) hold: 高い堤防の川(漏れ)', '(e) hold: river with high levees (leak)'), False)
    F.label(e, 2.0, 2.4, T('水をためた側', 'ponded side'), ha='center', va='center')
    F.label(e, 7.2, 2.4, T('対岸', 'other side'), ha='center', va='center')
    zb = [M.Z_WATER] * 4 + [M.Z_LAND] * 4
    cross(f, zb, [M.H_SUB] * 4 + [M.H_SUB + M.D_SUB] * 4, [(4, 0.0, M.CR_SUB)], -3.0, 7.0,
          T('(f) hold: 深く沈んだ海岸堤防', '(f) hold: deeply submerged seawall'), False)
    F.label(f, 2.0, -0.4, T('海', 'sea'), ha='center', va='center')
    F.label(f, 6.0, 1.6, T('陸(冠水)', 'land (flooded)'), ha='center', va='center')
    F.save(fig, 'setup.svg')


def result():
    from matplotlib.lines import Line2D
    fig, ax = F.figure(2, 2, width=11.0, height=8.2)
    fig.subplots_adjust(hspace=0.36, wspace=0.24)
    new, old, four = C.over('over_wl1'), C.over('over_wl0'), C.over('over_r0')

    # (a) 壁の長さあたりの流量
    p = ax[0, 0]
    th = np.linspace(0.0, 45.0, 91)
    tn = np.tan(np.radians(th))
    p.plot(th, [C.r0((x, 1.0)) for x in tn], color=F.THEORY, lw=1.0)
    p.plot(th, [C.r0((x, 1.0), 0.0) for x in tn], color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    for res, col in ((old, OLD), (four, FOUR), (new, NEW)):
        for q, v in res:
            if q.kind in MARK and not q.turn:
                x = np.degrees(np.arctan(q.t[0] / q.t[1]))
                p.plot([x], [v], marker=MARK[q.kind], ms=6, color=col, mec='white', mew=0.6, ls='none', zorder=5)
    F.grid(p)
    p.set_xlim(-2, 47)
    p.set_xticks([0, 18.4, 26.6, 45])
    p.set_ylim(0.8, 2.85)
    p.set_xlabel(T('壁と格子の軸の角度 θ (度)', 'angle between the wall and the grid axis θ (deg)'))
    p.set_ylabel(T('壁の長さあたりの流量 ÷ 越流の式', 'discharge per wall length / weir formula'))
    hd = [Line2D([], [], color=c, lw=0, marker='o', ms=6, label=t) for c, t in
          ((NEW, T('f_wall_length = 1(既定)', 'f_wall_length = 1 (default)')), (OLD, 'f_wall_length = 0'),
           (FOUR, T('1、p_diagratio = 0(4 近傍)', '1 with p_diagratio = 0 (4-neighbour)')))]
    hd += [Line2D([], [], color=F.THEORY, lw=1.0, label=T('理論(既定の辺の幅)', 'theory (default edge widths)')),
           Line2D([], [], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('理論(4 近傍)', 'theory (4-neighbour)'))]
    p.add_artist(p.legend(handles=hd, loc='upper left', fontsize=7.5))
    p.legend(handles=[Line2D([], [], color=F.TEXT2, lw=0, marker=MARK[k], ms=5, label=KIND[k]) for k in MARK],
             loc='upper right', fontsize=7.5)
    p.set_title(T('(a) まっすぐな壁の越流', '(a) overflow of straight walls'))

    # (b) 破堤口
    p = ax[0, 1]
    n = [g[0] for g in M.GAPS]
    ls = {(0, 1): '-', (1, 2): (0, (4, 2)), (1, 1): (0, (1, 1.2))}
    for res, col in ((old, OLD), (new, NEW)):
        for q, v in res:
            if q.kind == 'gap':
                p.plot(range(3), v, color=col, lw=1.4, ls=ls[q.t], marker='o', ms=6, mec='white', mew=0.6, zorder=5)
    p.axhline(1.0, color=F.THEORY, lw=0.9)
    F.grid(p, 'y')
    p.set_xticks(range(3))
    p.set_xticklabels([str(k) for k in n])
    p.set_xlim(-0.3, 2.3)
    p.set_ylim(0.8, 2.6)
    p.set_xlabel(T('続けて開いたサイトの数', 'number of adjoining open sites'))
    p.set_ylabel(T('開口の長さあたりの流量 ÷ 越流の式', 'discharge per opening length / weir formula'))
    hd = [Line2D([], [], color=c, lw=1.4, marker='o', ms=6, label=t) for c, t in
          ((NEW, 'f_wall_length = 1'), (OLD, 'f_wall_length = 0'))]
    hd += [Line2D([], [], color=F.TEXT2, lw=1.4, ls=ls[t], label='θ = ' + SLOPE[t]) for t in ls]
    p.legend(handles=hd, loc='upper right', fontsize=7.5)
    p.set_title(T('(b) 破堤口', '(b) breaches'))

    # (c) 漏れ
    p = ax[1, 0]
    x = np.arange(4)
    for k, (f, col) in enumerate(((0, OLD), (1, NEW))):
        v = [100.0 * C.leak('hold_wl%d' % f)[t] for t in M.SLOPES]
        p.bar(x + (k - 0.5) * 0.36, v, width=0.32, color=col, label='f_wall_length = %d' % f, zorder=3)
        for xx, y in zip(x + (k - 0.5) * 0.36, v):
            F.note(p, xx, y + 0.6, '%.0f' % y, ha='center', va='bottom', color=F.TEXT)
    F.grid(p, 'y')
    p.set_xticks(x)
    p.set_xticklabels([SLOPE[t] for t in M.SLOPES])
    p.set_ylim(0, 32)
    p.set_xlabel(T('川と格子の軸の角度 θ', 'angle between the river and the grid axis θ'))
    p.set_ylabel(T('対岸に出た水 ÷ ためた水 (%)', 'water on the other side / ponded water (%)'))
    p.legend(loc='upper left', fontsize=7.5)
    p.set_title(T('(c) 幅 1 セルの川を越える漏れ(100 秒後)', '(c) leak across the one-cell river (after 100 s)'))

    # (d) 沈んだ海岸堤防
    p = ax[1, 1]
    for f, col in ((0, OLD), (1, NEW)):
        d = C.gap_series('hold_wl%d' % f)[:81]
        p.plot(np.arange(len(d)) * 0.25, d, color=col, lw=1.2, label='f_wall_length = %d' % f)
    p.axhline(0.0, color=F.THEORY, lw=0.8)
    F.grid(p)
    p.set_xlim(0, 20)
    p.set_ylim(-1.2, 1.5)
    p.set_xlabel(T('時刻 (秒。1 ステップ 0.25 秒)', 'time (s; one step is 0.25 s)'))
    p.set_ylabel(T('水位差 海 − 陸 (m)', 'level difference sea − land (m)'))
    p.legend(loc='upper right', fontsize=7.5, ncol=2)
    p.set_title(T('(d) 深く沈んだ海岸堤防の両側の水位差', '(d) level difference across the submerged seawall'))
    F.save(fig, 'result.svg')


def edge():
    """型 3 の辺を横切る壁: 辺の外の鏡像のセルと境界の面、壁で囲んだ水路を通る流れ。"""
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    fig, ax = F.figure(1, 2, width=11.0, height=4.6, gridspec_kw=dict(width_ratios=[1.0, 1.45]))
    fig.subplots_adjust(wspace=0.2)

    # (a) 平面: 上の 1 行が辺の外(鏡像)
    p = ax[0]
    for c in range(4):
        for a in range(3):
            F.rect(p, c, a, 1, 1, F.WATER if c < 2 else F.GROUND, ec='white', lw=0.8)
        F.rect(p, c, -1, 1, 1, F.WATER if c < 2 else F.GROUND, ec=F.TEXT2, lw=0.8, alpha=0.45, ls=(0, (3, 2)))
    p.plot([2, 2], [0, 3], color=F.WALL, lw=2.6, solid_capstyle='butt', zorder=5)
    p.plot([2, 2], [-1, 0], color=F.WALL, lw=2.6, ls=(0, (1.6, 1.0)), zorder=5)
    p.plot([0, 4], [0, 0], color=F.TEXT, lw=1.6, zorder=4)
    for x0, y0, x1, y1 in ((1.5, 0.5, 2.5, -0.5), (2.5, 0.5, 1.5, -0.5)):       # 壁をまたぐ境界の面
        p.plot([x0, x1], [y0, y1], color=DIAG, lw=1.6, solid_capstyle='round', zorder=6)
    for x0, y0, x1, y1 in ((1.5, 0.5, 2.5, 1.5), (2.5, 0.5, 1.5, 1.5), (1.5, 1.5, 2.5, 2.5), (2.5, 1.5, 1.5, 2.5)):
        p.plot([x0, x1], [y0, y1], color=DIAG, lw=1.0, ls=(0, (1, 1.2)), zorder=6)
    for a in range(3):
        p.plot([1.5, 2.5], [a + 0.5] * 2, color=AXIS, lw=1.6, solid_capstyle='round', zorder=6)
    F.label(p, 0.5, 2.5, T('川・海', 'river, sea'), ha='center', va='center')
    F.label(p, 3.5, 2.5, T('陸', 'land'), ha='center', va='center')
    F.label(p, 0.62, -0.5, T('鏡像のセル', 'mirror cells'), ha='center', va='center')
    F.label(p, 3.45, 0.22, T('型 3 の辺', 'type 3 edge'), ha='center', va='center')
    p.set_xlim(-0.05, 4.05)
    p.set_ylim(3.05, -1.05)
    p.set_aspect('equal')
    p.axis('off')
    p.set_title(T('(a) 型 3 の辺を横切る壁の平面', '(a) wall across a type 3 edge (plan)'))
    p.legend(handles=[Line2D([], [], color=DIAG, lw=1.6, label=T('壁をまたぐ境界の面(長さの分担 0.293Δ)',
                                                                 'boundary face across the wall (share 0.293Δ)')),
                      Line2D([], [], color=DIAG, lw=1.0, ls=(0, (1, 1.2)), label=T('内部の斜めの辺(同 0.293Δ)',
                                                                                   'interior diagonal edge (share 0.293Δ)')),
                      Line2D([], [], color=AXIS, lw=1.6, label=T('軸の辺(同 0.414Δ)', 'edge along an axis (share 0.414Δ)'))],
             loc='upper center', bbox_to_anchor=(0.5, 0.02), ncol=1)

    # (b) 水路に沿う流速
    p = ax[1]
    x = np.arange(M.N_EDGE) + 0.5
    mark = {'one8': ('o', AXIS, 13), 'riv3': ('s', DIAG, 8), 'sea3': ('^', F.SERIES[2], 4)}      # 重なるので大きさを変えた白抜き
    name = {'one8': T('幅 1 セルの川(堤防)', 'river of one cell (levees)'), 'riv3': T('幅 3 セルの川(堤防)', 'river of three cells (levees)'),
            'sea3': T('幅 3 セルの水路(海岸堤防)', 'canal of three cells (seawalls)')}
    for kind, _, v, _ in C.canal('flow_ns'):
        v = np.array(v)
        if kind == 'open':
            p.plot(x, v[:, 0], color=F.THEORY, lw=1.0, zorder=3, label=T('壁のない広い水面', 'open water without walls'))
            continue
        m, col, ms = mark[kind]
        for c in range(v.shape[1]):
            p.plot(x, v[:, c], ls='none', marker=m, ms=ms, mfc='none', mec=col, mew=1.3, zorder=5,
                   label=name[kind] if c == 0 else None)
    F.grid(p)
    p.set_xlim(0, M.N_EDGE)
    p.set_ylim(0, 1.1)
    p.set_xlabel(T('流入する側の型 3 の辺からの距離 (セル)', 'distance from the type 3 edge where the flow enters (cells)'))
    p.set_ylabel(T('水路に沿う流速 (m/s)', 'velocity along the canal (m/s)'))
    p.legend(loc='lower center', fontsize=8)
    p.set_title(T('(b) 壁で囲んだ水路と広い水面の流速(2 秒後)', '(b) velocity in walled canals and in open water (after 2 s)'))
    F.save(fig, 'edge.svg')


if __name__ == '__main__':
    setup()
    result()
    edge()
