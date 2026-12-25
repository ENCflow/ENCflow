#!/usr/bin/env python3
"""test/gateflow の図: 壁の口を通る流れ(&list_enc の f_opening_dynamic = 4)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.svg(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の幾何(make_gateflow.py)から描く。結果図は ./Run.sh の結果(result_<格子>_v<値>/)と fv_ref.csv を、検定
(Check_gateflow.py)と同じ関数で読む。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_gateflow as M  # noqa: E402
import Check_gateflow as C  # noqa: E402

LABEL = {3: T('3(既定)', '3 (default)'), 4: '4'}
COLOR = {3: F.SERIES[1], 4: F.SERIES[0]}
DOWN = '#e1eefc'                          # 口の先(初めは乾いた床)
SHOWN = (0, 2)                            # 配置図に描く、26.6° の口の置き方(ずらす量)


def raster(ax, b, crop=None):
    """水路を、セルの並びのまま描く(壁・上流の水・下流・水頭を測るセル)。y は南が下。crop = (中心の列, 中心の行, 半幅) なら
    その範囲だけを描き、角の規則が閉じる斜めのエッジに × を付ける。"""
    b = dict(b, wall=1.5) if b['kind'] in ('gate', 'stub') else b      # 壁のセルも一覧に入れる(描くだけ)
    cs = M.cells(b)
    n2 = b['v'][0] ** 2 + b['v'][1] ** 2
    box = [min(k[0] for k in cs), max(k[0] for k in cs) + 1, min(k[1] for k in cs), max(k[1] for k in cs) + 1]
    if crop:
        box = [crop[0] - crop[2], crop[0] + crop[2], crop[1] - crop[2], crop[1] + crop[2]]
    ax.set_xlim(box[0], box[1])
    ax.set_ylim(box[3], box[2])
    ax.set_aspect('equal')
    for (i, j), d in cs.items():
        if not (box[0] <= i < box[1] and box[2] <= j < box[3]):
            continue
        if b['kind'] == 'channel':
            col = F.HIGH if d['z'] > 0.5 else F.WATER
        elif d['wall']:
            col = F.WALL
        elif d['meas'] and not crop:
            col = F.WINDOW
        else:
            col = F.WATER if d['s'] < 2 * b.get('a', 1) * n2 else DOWN
        F.rect(ax, i, j, 1, 1, col, ec='white', lw=0.4)
    if crop:
        for x, y in closed(cs):
            if box[0] < x < box[1] and box[2] < y < box[3]:
                ax.plot([x], [y], marker='x', ms=7, mew=1.8, color=F.SERIES[1], zorder=7)
    return cs


def closed(cs):
    """角の規則が閉じる斜めのエッジの中点。領域外の壁では、重み c は 0 か 1 で、「P が塞がり、Q・A'・B' が開いていて、Q の
    反対側(2Q − A と 2Q − B)の両方は塞がっていない」とき 1(m_swflow_enc の corner_weight)。"""
    def op(i, j):
        return (i, j) in cs and not cs[i, j]['wall']
    out = []
    for i, j in cs:
        for di in (1, -1):
            a, b = (i, j), (i + di, j + 1)
            if not (op(*a) and op(*b)):
                continue
            for p, q in (((b[0], a[1]), (a[0], b[1])), ((a[0], b[1]), (b[0], a[1]))):
                bey = [op(2 * c[0] - o[0], 2 * c[1] - o[1]) for c, o in ((a, q), (b, q), (q, a), (q, b))]
                if not op(*p) and op(*q) and bey[0] and bey[1] and (bey[2] or bey[3]):
                    out.append(((a[0] + b[0] + 1) / 2, (a[1] + b[1] + 1) / 2))
    return out


def throat(b):
    """口の中心のセル(列, 行)。"""
    cs = M.cells(b)
    k = [c for c, d in cs.items() if 0 <= d['s'] < 2 * b['a'] * (b['v'][0] ** 2 + b['v'][1] ** 2)]
    return round(sum(c[0] for c in k) / len(k) + 0.5), round(sum(c[1] for c in k) / len(k) + 0.5)


def corner(ax, closed, title):
    """口の角の 4 セル(A・P・Q・B)と、隣のセルを結ぶエッジ。closed なら斜めのエッジを閉じて、軸のエッジを太くする。"""
    pos = {'A': (0, 0), 'P': (1, 0), 'Q': (0, 1), 'B': (1, 1)}
    for i in range(-1, 3):
        for j in range(-1, 3):
            F.rect(ax, i, j, 1, 1, F.WALL if (i, j) in ((1, 0), (1, -1)) else F.WATER, ec='white', lw=1.0)
    ctr = {k: (x + 0.5, y + 0.5) for k, (x, y) in pos.items()}
    for s, e in (('A', 'Q'), ('Q', 'B')):
        ax.plot([ctr[s][0], ctr[e][0]], [ctr[s][1], ctr[e][1]], color=F.FLOW, lw=4.6 if closed else 2.0,
                solid_capstyle='round', zorder=6)
    x, y = zip(ctr['A'], ctr['B'])
    if closed:
        ax.plot(x, y, color=F.TEXT2, lw=1.0, ls=(0, (2, 2)), zorder=6)
        ax.plot([1.0], [1.0], marker='x', ms=9, mew=2.0, color=F.WALL, zorder=7)
    else:
        ax.plot(x, y, color=F.SERIES[1], lw=3.0, solid_capstyle='round', zorder=6)
    for k in 'AQB':
        ax.plot(*ctr[k], marker='o', ms=6, color=F.FLOW, mec='white', mew=0.8, zorder=8)
    off = {'A': (-0.26, -0.24), 'P': (0, 0), 'Q': (-0.26, 0.26), 'B': (0.27, 0.26)}
    for k, (x, y) in ctr.items():
        ax.text(x + off[k][0], y + off[k][1], k, ha='center', va='center', fontsize=11,
                color='white' if k == 'P' else F.TEXT, zorder=10)
    F.arrow(ax, (0.5, -0.85), (0.5, -0.15), lw=1.6)
    F.arrow(ax, (2.05, 1.5), (2.75, 1.5), lw=1.6)
    ax.set_xlim(-1, 3)
    ax.set_ylim(3, -1)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(title)


def clean(ax, title):
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(title)


def setup():
    fig = F.plt.figure(figsize=(12.6, 6.9))
    gs = fig.add_gridspec(2, 20, height_ratios=[1.12, 1.0], hspace=0.30, wspace=0.9)
    a, b, c = fig.add_subplot(gs[0, :10]), fig.add_subplot(gs[0, 10:15]), fig.add_subplot(gs[0, 15:])
    d, e, f, g, h = (fig.add_subplot(gs[1, k:k + 4]) for k in (0, 4, 8, 12, 16))

    # (a) gate の水路(口 3 セル、壁の厚さ 1 セル)
    raster(a, M.gate((1, 0), 3, 1))
    F.arrow(a, (-2.6, 7.5), (-0.3, 7.5), 'Q', text_xy=(-1.6, 7.0))
    F.arrow(a, (25.3, 7.5), (27.6, 7.5))
    F.dim(a, (0, 16.0), (15, 16.0), '5b')
    F.dim(a, (16, 16.0), (25, 16.0), '3b')
    F.dim(a, (-3.6, 0), (-3.6, 15), '5b')
    F.dim(a, (17.2, 6), (17.2, 9), 'b', offset=(0.9, 0))
    F.label(a, 18.2, 2.0, T('壁(領域外のセル)', 'wall (cells outside\nthe domain)'), ha='left', va='center')
    ax_line(a, (16.2, 2.0), (18.1, 2.0))
    F.label(a, 4.5, 7.5, T('ここで E を\n測る', 'E measured\nhere'), ha='center', va='center')
    F.label(a, 21.4, 12.4, T('乾いた床へ流れ去る', 'free outflow\nonto a dry bed'), ha='center', va='center')
    a.set_xlim(-4.6, 28.0)
    a.set_ylim(17, -0.6)
    clean(a, T('(a) gate: 格子に沿う水路(口 b = 3 セル、壁の厚さ 1 セル)', '(a) gate: channel along the grid (b = 3 cells, one-cell wall)'))

    corner(b, False, T('(b) 口の角: 3(既定)\n斜めのエッジ A–B が角を切る', '(b) corner, value 3 (default):\nthe edge A–B cuts the corner'))
    corner(c, True, T('(c) 口の角: 4\nA–B を閉じ、幅を A–Q・Q–B へ移す', '(c) corner, value 4: A–B is closed,\nits width goes to A–Q and Q–B'))

    # (d)(e)(f) 斜めの口。同じ形を、格子の上でずらして置く
    k = [M.gate((2, 1), 2, 2, shift=(s, 0)) for s in SHOWN]
    raster(d, k[0])
    clean(d, T('(d) oblique: 26.6°、\nb = 4.5 セル', '(d) oblique: 26.6°,\nb = 4.5 cells'))
    for ax, x, name in ((e, k[0], 'e'), (f, k[1], 'f')):
        raster(ax, x, crop=throat(x) + (7,))
        clean(ax, T('(%s) %s\n(× は 4 が閉じるエッジ)', '(%s) %s\n(×: edges closed by 4)') % (
            name, T('(d) の口', 'opening of (d)') if name == 'e' else T('ずらして置いた口', 'shifted opening')))

    # (g)(h) 角の規則が働かないはずの形
    raster(g, next(k for k in M.GEOM['plain'] if k['kind'] == 'channel' and k['v'] == (2, 1)))
    clean(g, T('(g) plain: まっすぐな水路の\n階段状の岸(濃い所が高い岸)', '(g) plain: stepped banks of a\nstraight channel (dark: high)'))
    raster(h, next(k for k in M.GEOM['plain'] if k['kind'] == 'stub'))
    clean(h, T('(h) plain: 岸から 1 セルだけ\n突き出た壁', '(h) plain: walls sticking out\nby one cell'))
    F.save(fig, 'setup.webp')


def ax_line(ax, p0, p1):
    ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=F.TEXT2, lw=0.8, zorder=9)


def result():
    from matplotlib.lines import Line2D
    ref = C.reference()
    gt = {v: C.gates('gate', v, ref) for v in (3, 4)}
    ob = {v: C.gates('oblique', v, ref) for v in (3, 4)}
    ht = {v: C.gates('height', v, ref) for v in (3, 4)}
    fig, ax = F.figure(1, 3, width=12.4, height=4.3)
    fig.subplots_adjust(wspace=0.28)

    # (a) 格子に沿う口
    p = ax[0]
    r0 = [c for _, c in ref[C.NB_REF]]
    F.band(p, min(r0) * (1 - C.TOL_C), max(r0) * (1 + C.TOL_C))
    p.axhspan(min(r0), max(r0), color=F.THEORY, lw=0, alpha=0.55, zorder=1)
    ws = sorted(set(c for c, _ in M.SIZES))
    for v in (3, 4):
        for thin, mk, ls in ((True, 'o', '-'), (False, 's', (0, (3, 1.5)))):
            y = [next(r['C'] for r in gt[v][:len(M.SIZES)] if r['c'] == w and r['a'] == (1 if thin else w)) for w in ws]
            p.plot(range(len(ws)), y, color=COLOR[v], lw=1.4, ls=ls, marker=mk, ms=6, mec='white', mew=0.7)
    p.set_xticks(range(len(ws)))
    p.set_xticklabels(['%d' % w for w in ws])
    p.set_ylim(0.7, 1.6)
    F.grid(p)
    p.set_xlabel(T('口の幅 (セル)', 'width of the opening (cells)'))
    p.set_ylabel(T('流量係数 C', 'discharge coefficient C'))
    hd = [Line2D([], [], color=COLOR[v], lw=1.6, label='f_opening_dynamic = ' + LABEL[v]) for v in (3, 4)]
    hd += [Line2D([], [], color=F.TEXT2, lw=1.2, marker='o', ms=5, label=T('壁の厚さ 1 セル', 'one-cell wall')),
           Line2D([], [], color=F.TEXT2, lw=1.2, ls=(0, (3, 1.5)), marker='s', ms=5, label=T('壁の厚さ = 口の幅', 'wall as thick as the opening')),
           Line2D([], [], color=F.THEORY, lw=4, alpha=0.55, label=T('細かい格子の解', 'fine-grid solution')),
           Line2D([], [], color=F.BAND, lw=7, label=T('判定の幅', 'range of the check'))]
    p.legend(handles=hd, loc='upper right', fontsize=7.5)
    p.set_title(T('(a) 格子に沿う口', '(a) openings along the grid'))

    # (b) 斜めの口: 置き方ごとの値(点)と平均(横棒)
    p = ax[1]
    F.band(p, 1 - C.TOL_C, 1 + C.TOL_C, label=T('平均の判定の幅', 'range for the mean'))
    p.axhline(1.0, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    grp = sorted(set((round(r['angle'], 1), round(r['width'], 2)) for r in ob[4]))
    for v, dx in ((3, 0.16), (4, -0.16)):
        for n, key in enumerate(grp):
            y = [r['C'] / r['ref'] for r in ob[v] if (round(r['angle'], 1), round(r['width'], 2)) == key]
            p.plot([n + dx] * len(y), y, color=COLOR[v], lw=0, marker='o', ms=5.5, mec='white', mew=0.6,
                   label='f_opening_dynamic = ' + LABEL[v] if n == 0 else None, zorder=4)
            if len(y) > 1:
                p.plot([n + dx - 0.12, n + dx + 0.12], [sum(y) / len(y)] * 2, color=F.TEXT, lw=1.6, zorder=5,
                       label=T('5 通りの置き方の平均', 'mean of the five positions') if n == 0 and v == 4 else None)
    p.set_xticks(range(len(grp)))
    p.set_xticklabels([T('%.1f°\n%.1f セル', '%.1f°\n%.1f cells') % k for k in grp], fontsize=8)
    p.set_ylim(0.85, 1.35)
    F.grid(p, axis='y')
    p.set_xlabel(T('口の軸と格子のなす角、口の幅', 'angle between the axis and the grid, width of the opening'))
    p.set_ylabel(T('流量係数 ÷ 細かい格子の解', 'C / fine-grid solution'))
    p.legend(loc='upper left', fontsize=7.5)
    p.set_title(T('(b) 斜めの口', '(b) oblique openings'))

    # (c) 壁の高さ
    p = ax[2]
    for v in (3, 4):
        r = [k for k in ht[v] if k['wall'] is not M.MASK]
        p.plot([k['wall'] * M.E0 for k in r], [k['E'] for k in r], color=COLOR[v], lw=1.4, marker='o', ms=6, mec='white',
               mew=0.7, label='f_opening_dynamic = ' + LABEL[v])
        e = next(k['E'] for k in ht[v] if k['wall'] is M.MASK)
        p.axhline(e, color=COLOR[v], lw=1.0, ls=(0, (4, 2)))
    p.plot([], [], color=F.TEXT2, lw=1.0, ls=(0, (4, 2)), label=T('壁を領域外のセルで表した計算', 'wall of cells outside the domain'))
    x = [0.0, 0.62]
    p.plot(x, x, color=F.GROUND_LINE, lw=0.9, ls=(0, (1, 1.5)))
    F.label(p, 0.315, 0.3, T('水頭 = 壁の高さ', 'head = wall height'), ha='left', va='center', color=F.TEXT2)
    p.set_xlim(0, 0.65)
    p.set_ylim(0.15, 0.45)
    F.grid(p)
    p.set_xlabel(T('壁の高さ (m)', 'height of the wall (m)'))
    p.set_ylabel(T('上流の全水頭 E (m)', 'upstream total head E (m)'))
    p.legend(loc='lower right', fontsize=7.5)
    p.set_title(T('(c) 壁の高さ', '(c) height of the wall'))
    F.save(fig, 'result.svg')


if __name__ == '__main__':
    setup()
    if 'setup' not in sys.argv[1:]:
        result()
