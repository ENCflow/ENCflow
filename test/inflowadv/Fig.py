#!/usr/bin/env python3
"""test/inflowadv の図: 区間流入の外縁セルに接するエッジの規則(f_inflow_edge = 2)の 4 つの判定。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)から描く。結果図は ./Run.sh の結果(result_<構成>/)を読み、検定
(Check_inflowadv.py)と同じ量(行 30 の流量、エネルギー水頭 z + h + V²/2g、steep の水深とフルード数)を
同じ許容と比べる。許容は Check_inflowadv.py の代入文から読む(Check_inflowadv.py は import すると
検定が走るため)。
"""
import ast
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


def check_constants():
    """Check_inflowadv.py の最上位の代入文のうち、定数だけ(TOL_*・J_JET・G)を評価して返す。"""
    out = {}
    tree = ast.parse(open(os.path.join(HERE, 'Check_inflowadv.py'), encoding='utf-8').read())
    for node in tree.body:
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1):
            continue
        tg = node.targets[0]
        names = [tg] if isinstance(tg, ast.Name) else list(getattr(tg, 'elts', []))
        if not names or not all(isinstance(n, ast.Name) for n in names):
            continue
        try:
            val = ast.literal_eval(node.value)
        except ValueError:
            continue
        vals = [val] if isinstance(tg, ast.Name) else list(val)
        out.update({n.id: v for n, v in zip(names, vals)})
    return out


K = check_constants()
G = K['G']
OSC = ('osc5', 'osc3', 'jet3')
COL = {'osc5': F.SERIES[0], 'osc3': F.SERIES[1], 'jet3': F.SERIES[2]}
QIN = {'osc5': 5 * mi.Q_PER_COL, 'osc3': 3 * mi.Q_PER_COL, 'jet3': 700.0}   # param_*.txt の inflow_val


def last_output(rdir):
    return max(int(f[1:5]) for f in os.listdir(rdir) if f.startswith('H') and f[1:5].isdigit()
               and int(f[1:5]) < 9000)


def load(case, name, k):
    return np.loadtxt(os.path.join(HERE, 'result_' + case, '%s%04d.txt' % (name, k)), ndmin=2)


def flux_series(case):
    d = np.loadtxt(os.path.join(HERE, 'result_' + case, 'fluxes', 'flux0001.csv'), delimiter=',', comments='#')
    return d[:, 1], d[:, 2]          # 時刻 (min)、流量 (m3/s)


# ---------------------------------------------------------------- 配置図

def rule_panel(a):
    """西辺の区間流入(3 セル)の外縁セルに接するエッジの分類(模式)。"""
    ncol, nrow, s1, s2 = 3, 5, 2, 4

    def cen(i, j):
        return (i - 0.5, nrow - j + 0.5)

    def inflow(i, j):
        return i == 1 and s1 <= j <= s2

    for i in range(1, ncol + 1):
        for j in range(1, nrow + 1):
            F.rect(a, i - 1, nrow - j, 1, 1, F.WATER if inflow(i, j) else 'white', ec=F.GRID, lw=0.8, zorder=1)
    kinds = {'in': [], 'along': [], 'leave': [], 'other': []}
    for i in range(1, ncol + 1):
        for j in range(1, nrow + 1):
            for di, dj in ((1, 0), (0, 1), (1, 1), (1, -1)):
                i2, j2 = i + di, j + dj
                if not (1 <= i2 <= ncol and 1 <= j2 <= nrow):
                    continue
                p, q = inflow(i, j), inflow(i2, j2)
                if p and q:
                    k = 'along'
                elif p or q:
                    jo = j2 if p else j          # 流入セルでない側を流入の辺へ射影した行
                    k = 'in' if s1 <= jo <= s2 else 'leave'
                else:
                    k = 'other'
                kinds[k].append((cen(i, j), cen(i2, j2)))
    style = {'other': (F.GRID, 1.0, 2), 'in': (F.SERIES[0], 2.4, 4), 'along': (F.SERIES[1], 2.4, 4),
             'leave': (F.SERIES[2], 2.4, 4)}
    for k in ('other', 'in', 'along', 'leave'):
        colr, lw, zo = style[k]
        for (x0, y0), (x1, y1) in kinds[k]:
            a.plot([x0, x1], [y0, y1], color=colr, lw=lw, solid_capstyle='round', zorder=zo)
    for i in range(1, ncol + 1):
        for j in range(1, nrow + 1):
            x, y = cen(i, j)
            a.plot([x], [y], marker='o', ms=4.5, color=F.TEXT2, mec='white', mew=0.7, zorder=6)
    for j in range(s1, s2 + 1):
        y = nrow - j + 0.5
        F.arrow(a, (-0.75, y), (-0.04, y), lw=1.3)
    a.plot([0, 0], [nrow - s2, nrow - s1 + 1], color=F.FLOW, lw=2.0, zorder=5)
    a.plot([0, 0], [nrow - s1 + 1, nrow], color=F.WALL, lw=2.4, zorder=5)
    a.plot([0, 0], [0, nrow - s2], color=F.WALL, lw=2.4, zorder=5)
    F.label(a, -0.8, nrow - (s1 + s2) / 2 + 0.5 + 1.15, T('区間流入', 'segment\ninflow'), ha='left', va='bottom')
    for lab, k in ((T('内側へ向かう: 移流項 0 + 流速の上限', 'into the segment: no advection + speed cap'), 'in'),
                   (T('面に沿う: 移流項あり', 'along the face: advection kept'), 'along'),
                   (T('区間の端から外へ出る: 移流項あり', 'leaving the segment ends: advection kept'), 'leave'),
                   (T('流入セルに接しない', 'not touching an inflow cell'), 'other')):
        a.plot([], [], color=style[k][0], lw=style[k][1], label=lab)
    a.fill([], [], color=F.WATER, label=T('流入セル(区間流入の面を持つ外縁セル)', 'inflow cell (outer cell with an inflow face)'))
    a.legend(loc='upper center', bbox_to_anchor=(0.45, -0.01), fontsize=7.5, frameon=False, handlelength=1.8)
    a.set_xlim(-0.9, ncol + 0.1)
    a.set_ylim(-0.1, nrow + 0.1)
    a.set_aspect('equal')
    a.set_anchor('N')
    a.axis('off')
    a.set_title(T('(a) エッジの規則(模式。設定 2)', '(a) Edge rule (schematic; setting 2)'), loc='left')


def osc_panel(b):
    """osc5・osc3・jet3 の平面(縦は縮めてある)。"""
    ys = 0.25
    L = mi.NY_O * mi.DX_O * ys
    dxr = mi.DX_O * ys                       # 1 行の高さ(図の単位)
    for x0, w, name in ((0.0, 5, T('osc5\n700 m³/s', 'osc5\n700 m³/s')),
                        (75.0, 3, T('osc3 420 m³/s\njet3 700 m³/s', 'osc3 420 m³/s\njet3 700 m³/s'))):
        W = w * mi.DX_O
        F.rect(b, x0, 0, W, L, F.WATER)
        for i in range(1, w):
            b.plot([x0 + i * mi.DX_O] * 2, [0, L], color='white', lw=0.7, zorder=2)
        for xx in (x0, x0 + W):
            b.plot([xx, xx], [0, L], color=F.WALL, lw=2.2, zorder=4)
        b.plot([x0, x0 + W], [L, L], color=F.WALL, lw=2.2, zorder=4)
        for i in range(1, w + 1):
            xc = x0 + (i - 0.5) * mi.DX_O
            if 1 < i < w:
                F.arrow(b, (xc, L + 22), (xc, L + 1), lw=1.2)
            else:
                b.plot([xc], [L + 7], marker='x', ms=6, mew=1.5, color=F.WALL, zorder=6)
        b.plot([x0, x0 + W], [L - 30 * dxr + dxr / 2] * 2, color=F.TEXT, lw=1.3, ls=(0, (3, 2)), zorder=5)
        b.plot([x0, x0 + W], [0, 0], color=F.SERIES[0], lw=3.0, solid_capstyle='butt', zorder=5)
        F.rect(b, x0, L - 10 * dxr, W, 9 * dxr, F.WINDOW, zorder=3)
        F.label(b, x0 + W / 2, L + 26, name, ha='center', va='bottom')
    xr = 112.0
    F.note(b, xr, L - 5 * dxr, T('← 行 2〜10\n(判定 3)', '← rows 2–10\n(item 3)'), ha='left', va='center',
           color=F.TEXT)
    F.note(b, xr, L - 30 * dxr, T('← 行 30 の測線\n(判定 1)', '← flux line,\nrow 30 (item 1)'), ha='left',
           va='center', color=F.TEXT)
    F.note(b, xr, 0, T('← 行 80: 水位 0.9 m', '← row 80: stage 0.9 m'), ha='left', va='center',
           color=F.TEXT)
    F.note(b, xr, L + 9, T('× 角セルは閉じる', '× corner cells closed'), ha='left', va='bottom', color=F.TEXT)
    b.annotate('', xy=(62, L * 0.40), xytext=(62, L * 0.62),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=1.0, mutation_scale=9))
    F.note(b, 62, L * 0.64, T('流れ', 'flow'), ha='center', va='bottom')
    b.set_xlim(-6, 160)
    b.set_ylim(-52, L + 52)
    b.set_aspect('equal')
    b.set_anchor('N')
    b.axis('off')
    b.set_title(T('(b) osc5・osc3・jet3(縦は 1/4)', '(b) osc5, osc3, jet3 (vertical 1/4)'), loc='left')
    F.note(b, -4, -12, T('80 行、Δx = 10 m、河床 −3.0 → −3.8 m\n(勾配 1/1000)、n = 0.03、初期水深 4.7 m、\n120 分',
                         '80 rows, Δx = 10 m, bed −3.0 → −3.8 m\n(slope 1/1000), n = 0.03, initial depth\n4.7 m, 120 min'),
           ha='left', va='top', color=F.TEXT)


def side_panel(c):
    """side の平面(縦横同じ縮尺)。"""
    nx, ny, d = mi.NX_S, mi.NY_S, mi.DX_S
    Lx, Ly = nx * d, ny * d

    def yb(j):                                # 行 j の下端の y(北が上)
        return (ny - j) * d

    F.rect(c, 0, 0, Lx, Ly, F.HIGH)
    F.rect(c, 0, yb(mi.J2), Lx, (mi.J2 - mi.J1 + 1) * d, F.WATER, zorder=1.5)
    F.rect(c, 0, 0, d, yb(mi.J2), F.GROUND, zorder=1.5)
    F.cellgrid(c, 0, Lx, 0, Ly, d, d, color='white', lw=0.5)
    c.plot([0, Lx], [Ly, Ly], color=F.WALL, lw=2.4, zorder=4)
    c.plot([0, 0], [yb(mi.J1 - 1), Ly], color=F.WALL, lw=2.4, zorder=4)
    c.plot([0, 0], [0, yb(mi.J2)], color=F.WALL, lw=2.4, zorder=4)
    c.plot([0, 0], [yb(mi.J2), yb(mi.J1 - 1)], color=F.FLOW, lw=2.0, zorder=4)
    for xx, yy in (((Lx, Lx), (0, Ly)), ((0, Lx), (0, 0))):
        c.plot(xx, yy, color=F.TEXT2, lw=1.0, ls=(0, (3, 2)), zorder=4)
    for j in range(mi.J1, mi.J2 + 1):
        y = yb(j) + d / 2
        F.arrow(c, (-5.0, y), (-0.3, y), lw=1.2)
        F.arrow(c, (Lx + 0.3, y), (Lx + 4.5, y), lw=1.0)
    F.arrow(c, (d / 2, -0.3), (d / 2, -4.5), lw=1.0)
    jm = (mi.J1 + mi.J2) // 2
    for j, txt in ((jm, T('(1,%d) 区間の中ほど' % jm, '(1,%d) middle of the segment' % jm)),
                   (mi.J2 + 1, T('(1,%d) 側溝の最初のセル' % (mi.J2 + 1), '(1,%d) first cell of the ditch' % (mi.J2 + 1)))):
        F.probe(c, d / 2, yb(j) + d / 2)
        F.label(c, d / 2 + 1.0, yb(j) + d / 2, txt, ha='left', va='center')
    F.label(c, Lx / 2 + 3, yb(mi.J1 - 1) - 0.3,
            T('主水路(流入 行 %d〜%d)' % (mi.J1, mi.J2), 'main channel (inflow rows %d–%d)' % (mi.J1, mi.J2)),
            ha='center', va='top')
    c.annotate('', xy=(d / 2 + 0.4, 6.0), xytext=(6.0, 6.0),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8, mutation_scale=8), zorder=9)
    F.label(c, 6.3, 6.0, T('側溝(主水路より %.1f m 低い。\n南へ勾配 %g)' % (mi.DROP, mi.SS),
                           'ditch (%.1f m below the main channel;\nslope %g to the south)' % (mi.DROP, mi.SS)),
            ha='left', va='center')
    F.label(c, Lx * 0.6, Ly * 0.42, T('河岸(主水路の河床 + %g m。乾いている)' % mi.BANK,
                                      'banks (main-channel bed + %g m; dry)' % mi.BANK), ha='center', va='center')
    F.note(c, Lx + 0.5, -1.5, T('自由流出', 'free outflow'), ha='right', va='top')
    c.set_xlim(-6.5, Lx + 5.5)
    c.set_ylim(-6.5, Ly + 1.5)
    c.set_aspect('equal')
    c.set_anchor('N')
    c.set_xlabel(T('x (m) ― 16 列 × 20 行、Δx = 2 m、n = 0.03、流入 %g m³/s、600 s' % mi.Q_S,
                   'x (m) ― 16 × 20 cells, Δx = 2 m, n = 0.03, inflow %g m³/s, 600 s' % mi.Q_S))
    c.set_ylabel('y (m)')
    c.set_title(T('(c) side: 流入区間の端の横溢', '(c) side: spill at the end of the segment'), loc='left')


def steep_panel(e):
    """steep の平面(縦横同じ縮尺)。"""
    nx, ny, d = mi.NX_T, mi.NY_T, mi.DX_T
    Lx, Ly = nx * d, ny * d
    hn = mi.hn_steep()
    q = mi.Q_T / (ny * d)
    fr = q / hn / math.sqrt(G * hn)
    F.rect(e, 0, 0, Lx, Ly, F.WATER)
    F.rect(e, 0, 0, d, Ly, F.WINDOW, zorder=1.6)
    F.rect(e, 30 * d, 0, 20 * d, Ly, F.WINDOW, zorder=1.5)
    F.dim(e, (0, Ly + 2.2), (10 * d, Ly + 2.2), '')
    F.cellgrid(e, 0, Lx, 0, Ly, d, d, color='white', lw=0.4)
    for yy in (0, Ly):
        e.plot([0, Lx], [yy, yy], color=F.WALL, lw=2.4, zorder=4)
    e.plot([0, 0], [0, Ly], color=F.FLOW, lw=2.0, zorder=4)
    e.plot([Lx, Lx], [0, Ly], color=F.TEXT2, lw=1.0, ls=(0, (3, 2)), zorder=4)
    for j in range(ny):
        F.arrow(e, (-5.5, (j + 0.5) * d), (-0.3, (j + 0.5) * d), lw=1.1)
    F.arrow(e, (d / 2, Ly + 4.0), (d / 2, Ly + 0.3), lw=1.0)
    F.arrow(e, (d / 2, -4.0), (d / 2, -0.3), lw=1.0)
    F.arrow(e, (Lx + 0.3, Ly / 2), (Lx + 6.0, Ly / 2), lw=1.0)
    F.label(e, 10 * d + 1.0, Ly + 2.2, T('列 1〜10: すべて射流(判定 4)', 'columns 1–10: all supercritical (item 4)'),
            ha='left', va='center')
    c1 = T('列 1: 流入列の水深(判定 4)', 'column 1: depth of the inflow column (item 4)')
    e.annotate('', xy=(d / 2 + 0.3, Ly / 2), xytext=(8.0, Ly / 2),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8, mutation_scale=8), zorder=9)
    F.label(e, 8.3, Ly / 2, c1, ha='left', va='center')
    F.label(e, 40 * d, Ly / 2, T('列 31〜50: 下流の水深(判定 4)', 'columns 31–50: downstream depth (item 4)'),
            ha='center', va='center')
    F.note(e, d + 0.6, -2.0, T('角セル (1,1)・(1,8) は北・南の面からも流入', 'the corner cells (1,1) and (1,8) also take '
                                                                  'inflow through the north and south faces'),
           ha='left', va='center', color=F.TEXT)
    F.note(e, Lx + 1.0, Ly / 2 + 1.0, T('自由\n流出', 'free\noutflow'), ha='left', va='bottom')
    e.set_xlim(-7, Lx + 9)
    e.set_ylim(-5, Ly + 5)
    e.set_aspect('equal')
    e.set_xlabel(T('x (m) ― 流入 %g m³/s(単位幅 %g m²/s)、Manning の等流水深 h_n = %.3f m、フルード数 %.2f'
                   % (mi.Q_T, q, hn, fr),
                   'x (m) ― inflow %g m³/s (%g m²/s per unit width), Manning uniform depth h_n = %.3f m, '
                   'Froude number %.2f' % (mi.Q_T, q, hn, fr)))
    e.set_ylabel('y (m)')
    e.set_title(T('(d) steep: 射流の区間流入(60 列 × 8 行、Δx = 2 m、勾配 1/20、n = 0.03、4 近傍、600 s)',
                  '(d) steep: supercritical segment inflow (60 × 8 cells, Δx = 2 m, slope 1/20, n = 0.03, '
                  '4 neighbours, 600 s)'), loc='left')


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 0.42], width_ratios=[0.8, 0.95, 1.0], hspace=0.32,
                          wspace=0.22)
    rule_panel(fig.add_subplot(gs[0, 0]))
    osc_panel(fig.add_subplot(gs[0, 1]))
    side_panel(fig.add_subplot(gs[0, 2]))
    steep_panel(fig.add_subplot(gs[1, :]))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果図

def head_rows(case):
    """osc 系の行ごとのエネルギー水頭 z + h + V²/2g の最大(行 1 から)。"""
    k = last_output(os.path.join(HERE, 'result_' + case))
    h, v = load(case, 'H', k), load(case, 'V', k)
    ny, nx = h.shape
    z = np.array([[mi.z_osc(i + 1, j + 1) for i in range(nx)] for j in range(ny)])
    return (z + h + v ** 2 / (2 * G)).max(axis=1), k


def result():
    fig = F.plt.figure(figsize=(11.0, 8.4))
    gs = fig.add_gridspec(2, 6, hspace=0.45, wspace=1.15, height_ratios=[1.0, 0.95])
    a = fig.add_subplot(gs[0, 0:3])
    b = fig.add_subplot(gs[0, 3:6])
    c = fig.add_subplot(gs[1, 0:2])
    d = fig.add_subplot(gs[1, 2:4])
    e = fig.add_subplot(gs[1, 4:6])

    # (a) 判定 1: 行 30 の流量
    tq = K['TOL_Q'] * 100
    F.band(a, -tq, tq, label=T('平均流量の許容 ±%g %%' % tq, 'tolerance of the mean ±%g %%' % tq))
    a.axvspan(60, 120, color=F.WINDOW, lw=0, zorder=0)
    txt = []
    for case in ('osc5', 'osc3'):
        t, q = flux_series(case)
        a.plot(t, 100 * (q / QIN[case] - 1), color=COL[case], lw=1.2, label=case)
        late = t >= 60.0
        qm = q[late].mean()
        res = np.array([q[n] - q[n - 5:n + 6].mean() for n in range(5, len(q) - 5) if t[n] >= 60.0])
        txt.append('%s: %s %.3f %%, %s %.3f %%' % (case, T('残差の標準偏差', 'residual s.d.'),
                                                   100 * np.sqrt(np.mean(res ** 2)) / qm,
                                                   T('最大', 'max'), 100 * np.abs(res).max() / qm))
    F.note(a, 62, 0.52, '\n'.join(txt) + '\n' + T('(上限 %g %%・%g %%)' % (100 * K['TOL_OSC'], 100 * K['TOL_OSC_MAX']),
                                               '(limits %g %%, %g %%)' % (100 * K['TOL_OSC'], 100 * K['TOL_OSC_MAX'])),
           ha='left', va='top', color=F.TEXT, fontsize=7.5)
    F.note(a, 90, 0.64, T('判定の区間 60〜120 分', 'checked 60–120 min'), ha='center', va='top')
    F.note(a, 21, 0.25, T('初めの調整(軸の外まで振れる)', 'initial adjustment (off the axis)'), ha='left', va='center')
    a.set_xlim(0, 120)
    a.set_ylim(-0.7, 0.7)
    a.set_xlabel(T('時刻 (分)', 'time (min)'))
    a.set_ylabel(T('行 30 の流量 / 流入量 − 1 (%)', 'discharge on row 30 / inflow − 1 (%)'))
    a.set_title(T('(a) 判定 1: 流量が振動しない', '(a) Item 1: no oscillation'), loc='left')
    a.legend(loc='lower right', fontsize=7.5)
    F.grid(a)

    # (b) 判定 2: side の列 1 のエネルギー水頭
    k = last_output(os.path.join(HERE, 'result_side'))
    h, v, z = load('side', 'H', k), load('side', 'V', k), load('side', 'Z', 0)
    jj = np.arange(1, h.shape[0] + 1)
    zz, hh, vv = z[:, 0], h[:, 0], v[:, 0]
    wet = hh > 1e-3
    E = zz + hh + vv ** 2 / (2 * G)
    jm = (mi.J1 + mi.J2) // 2
    xs, zs = F.steps(jj, zz)
    zlo = zs.min() - 0.5
    b.axvspan(mi.J1 - 0.5, mi.J2 + 0.5, color=F.WINDOW, lw=0, zorder=0)
    b.fill_between(xs, zlo, zs, color=F.GROUND, lw=0, zorder=1)
    b.plot(xs, zs, color=F.GROUND_LINE, lw=0.9, zorder=2, label=T('河床 z', 'bed z'))
    b.plot(jj[wet], (zz + hh)[wet], color=F.WATER_LINE, lw=1.2, marker='.', ms=4, zorder=3,
           label=T('水位 η', 'water level η'))
    b.plot(jj[wet], E[wet], color=F.SERIES[1], lw=1.4, marker='o', ms=3.5, zorder=4,
           label=T('エネルギー水頭 η + V²/2g', 'energy head η + V²/2g'))
    lim = E[jm - 1] + K['TOL_E']
    b.fill_between([jm, mi.J2 + 1], E[jm - 1], lim, color=F.BAND, lw=0, zorder=0.5)
    b.plot([jm, mi.J2 + 1.6], [lim, lim], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=3)
    F.note(b, mi.J1 - 0.4, lim + 0.06, T('上限: (1,%d) + %g m' % (jm, K['TOL_E']), 'limit: (1,%d) + %g m' % (jm, K['TOL_E'])),
           ha='left', va='bottom', color=F.TEXT)
    de = E[mi.J2] - E[jm - 1]
    F.note(b, mi.J2 + 2.0, E[mi.J2] + 0.27, T('(1,%d) − (1,%d) = %+.3f m' % (mi.J2 + 1, jm, de),
                                             '(1,%d) − (1,%d) = %+.3f m' % (mi.J2 + 1, jm, de)),
           ha='left', va='bottom', color=F.TEXT)
    for j in (jm, mi.J2 + 1):
        b.plot([j], [E[j - 1]], marker='o', ms=9, mfc='none', mec=F.THEORY, mew=1.0, zorder=5)
    F.note(b, (mi.J1 + mi.J2) / 2, zlo + 0.08, T('流入区間', 'inflow\nsegment'), ha='center', va='bottom')
    F.note(b, 14.5, zlo + 0.08, T('側溝(南へ)', 'ditch (to the south)'), ha='center', va='bottom')
    b.set_xlim(0.5, jj[-1] + 0.5)
    b.set_ylim(zlo, max(E[wet].max(), lim) + 1.0)
    b.set_xticks([1, 4, 8, 12, 16, 20])
    b.set_xlabel(T('列 1 の行 j(北 → 南)', 'row j of column 1 (north → south)'))
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 判定 2: side の列 1(%d s)' % (k * 60), '(b) Item 2: column 1 of side (%d s)' % (k * 60)),
                loc='left')
    b.legend(loc='upper right', fontsize=7.5)
    F.grid(b)

    # (c) 判定 3: 行ごとのエネルギー水頭の最大 − 流入行の最大
    jl = K['J_JET']
    c.fill_between([2, jl], 0, K['TOL_EJ'], color=F.BAND, lw=0, zorder=0,
                   label=T('許容 +%g m(行 2〜%d)' % (K['TOL_EJ'], jl), 'tolerance +%g m (rows 2–%d)' % (K['TOL_EJ'], jl)))
    c.plot([2, jl], [K['TOL_EJ']] * 2, color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    nshow = 20
    for case in OSC:
        er, k3 = head_rows(case)
        jj = np.arange(1, nshow + 1)
        c.plot(jj, er[:nshow] - er[0], color=COL[case], lw=1.3, marker='o', ms=3.2, label=case)
    c.axhline(0, color=F.TEXT2, lw=0.6)
    c.set_xlim(0.5, nshow + 0.5)
    c.set_ylim(-2.45, 0.35)
    c.set_xticks([1, 5, 10, 15, 20])
    c.set_xlabel(T('行 j(行 1 が流入行)', 'row j (row 1 is the inflow row)'))
    c.set_ylabel(T('行の最大の E − 流入行の最大の E (m)', 'row max of E − inflow-row max of E (m)'))
    c.set_title(T('(c) 判定 3: 流入直下(120 分)', '(c) Item 3: below the inflow (120 min)'), loc='left')
    c.legend(loc='center right', fontsize=7, bbox_to_anchor=(1.0, 0.6))
    F.grid(c)

    # (d)(e) 判定 4: steep の水深とフルード数
    k = last_output(os.path.join(HERE, 'result_steep'))
    h, v = load('steep', 'H', k), load('steep', 'V', k)
    hn = mi.hn_steep()
    xc = (np.arange(h.shape[1]) + 0.5) * mi.DX_T
    hr = h.mean(axis=0) / hn
    d.fill_between([0, mi.DX_T], 1 - K['TOL_HIN'], 1 + K['TOL_HIN'], color=F.BAND, lw=0, zorder=0,
                   label=T('許容(列 1 ±%.1f %%、列 31〜50 ±%g %%)' % (100 * K['TOL_HIN'], 100 * K['TOL_HN']),
                           'tolerance (column 1 ±%.1f %%,\ncolumns 31–50 ±%g %%)' % (100 * K['TOL_HIN'], 100 * K['TOL_HN'])))
    d.fill_between([30 * mi.DX_T, 50 * mi.DX_T], 1 - K['TOL_HN'], 1 + K['TOL_HN'], color=F.BAND, lw=0, zorder=0)
    d.axhline(1.0, color=F.THEORY, lw=0.9, label=T('Manning の等流水深 %.3f m' % hn, 'Manning normal depth %.3f m' % hn))
    xs, ys_ = F.steps(xc, hr)
    d.plot(xs, ys_, color=F.SERIES[0], lw=1.3, label=T('計算(8 行の平均)', 'computed (mean of the 8 rows)'))
    hu = h[:, 30:50].mean() / hn
    F.note(d, 3.0, hr[0] + 0.002, T('列 1: %.3f' % hr[0], 'column 1: %.3f' % hr[0]), ha='left', va='bottom',
           color=F.TEXT)
    F.note(d, 80, 1 + K['TOL_HN'] + 0.004, T('列 31〜50: %.4f' % hu, 'columns 31–50: %.4f' % hu),
           ha='center', va='bottom', color=F.TEXT)
    d.set_xlim(0, xc[-1] + mi.DX_T / 2)
    d.set_ylim(0.93, 1.07)
    d.set_xlabel('x (m)')
    d.set_ylabel(T('水深 / 等流水深', 'depth / normal depth'))
    d.set_title(T('(d) 判定 4: steep の水深(600 s)', '(d) Item 4: depth in steep (600 s)'), loc='left')
    d.legend(loc='lower right', fontsize=7)
    F.grid(d)

    fr = v / np.sqrt(G * np.maximum(h, 1e-3))
    e.axvspan(0, K['J_JET'] * mi.DX_T, color=F.WINDOW, lw=0, zorder=0)
    e.axhline(K['TOL_FR'], color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    F.note(e, 22, K['TOL_FR'] + 0.04, T('下限 1(列 1〜10)', 'lower bound 1 (columns 1–10)'), ha='left', va='bottom',
           color=F.TEXT)
    xs, ys_ = F.steps(xc, fr.max(axis=0))
    e.plot(xs, ys_, color=F.SERIES[1], lw=1.8, label=T('行の最大', 'maximum over the rows'))
    xs, ys_ = F.steps(xc, fr.min(axis=0))
    e.plot(xs, ys_, color=F.SERIES[0], lw=1.0, label=T('行の最小', 'minimum over the rows'))
    q = mi.Q_T / (mi.NY_T * mi.DX_T)
    fru = q / hn / math.sqrt(G * hn)
    e.axhline(fru, color=F.TEXT2, lw=0.8, ls=(0, (1, 2)))
    F.note(e, xc[-1], fru + 0.04, T('等流 %.2f' % fru, 'normal flow %.2f' % fru), ha='right', va='bottom')
    F.note(e, 1.0, 0.35, T('列 1〜10 の最小 %.3f' % fr[:, :K['J_JET']].min(),
                           'minimum in columns 1–10: %.3f' % fr[:, :K['J_JET']].min()),
           ha='left', va='bottom', color=F.TEXT)
    e.set_xlim(0, xc[-1] + mi.DX_T / 2)
    e.set_ylim(0, max(3.0, fr.max() + 0.2))
    e.set_xlabel('x (m)')
    e.set_ylabel(T('フルード数 V/√(gh)', 'Froude number V/√(gh)'))
    e.set_title(T('(e) 判定 4: steep のフルード数', '(e) Item 4: Froude number in steep'), loc='left')
    e.legend(loc='upper right', fontsize=7)
    F.grid(e)
    F.save(fig, 'result.webp')


def main():
    setup()
    if all(os.path.isdir(os.path.join(HERE, 'result_' + c)) for c in OSC + ('side', 'steep')):
        result()
    else:
        print(T('result_<構成>/ がありません。先に ./Run.sh を実行してください(配置図だけ描きました)',
                'result_<configuration>/ is missing; run ./Run.sh first (only the setup figure was drawn)'))


if __name__ == '__main__':
    main()
