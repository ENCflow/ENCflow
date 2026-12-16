#!/usr/bin/env python3
"""test/fluxline の図: 一様な流れを横切る流量測線の角度掃引。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は測線の入力(make_init.py が書く record_stair.txt・record_xy.txt)から描く。水路の定数は
make_init.py の代入文を実行せずに読む(make_init.py は読み込むと入力を書き出すため)。セル番号指定の
測線で数えるエッジは、両端のセル番号から developer.md §24.2 の規則(踏面の短手正側の面を A 側から
B 側へ横切るエッジ)で選ぶ。結果図は ./Run.sh の結果(result_stair・result_xy の fluxes/flux*.csv と
H9998.bil・V9998.bil)を読み、検定(Check_fluxline.py)と同じ量(単位幅流量 q、端の不足 δ、比)を計算する。
"""
import ast
import glob
import math
import os
import re
import sys

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from Check_fluxline import NX, NY, Q_IN, DIAG, read_bil, read_flux  # noqa: E402

C_XY, C_ST = F.SERIES[0], F.SERIES[1]     # 実座標指定・セル番号指定
NB = [(1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1)]   # (di, dj)。dj < 0 が北


def make_init_constants():
    """make_init.py の定数の代入文(S, Z0, H0 = ... など)を、実行せずに読む。"""
    with open(os.path.join(HERE, 'make_init.py'), encoding='utf-8') as f:
        tree = ast.parse(f.read())
    out = {}
    for node in tree.body:
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1):
            continue
        try:
            v = ast.literal_eval(node.value)
        except ValueError:
            continue
        t = node.targets[0]
        if isinstance(t, ast.Name):
            out[t.id] = v
        elif isinstance(t, ast.Tuple):
            out.update({e.id: x for e, x in zip(t.elts, v)})
    return out


def read_record(name):
    """record_*.txt の flxy(:,n) = a, b, c, d を読む。"""
    rows = []
    with open(os.path.join(HERE, name)) as f:
        for line in f:
            m = re.match(r'\s*flxy\(:,\s*(\d+)\)\s*=\s*(.+)$', line)
            if m:
                rows.append([float(v) for v in m.group(2).split(',')])
    return rows


def cx(i):
    return i - 0.5


def cy(j):
    return NY - j + 0.5


def stair_cells(iR, jR, iL, jL):
    """踏面のセル列({長手の番号: 短手の番号})と、長手が y(行方向)か。Check_fluxline.py と同じ丸め。"""
    di, dj = iL - iR, jL - jR
    if abs(dj) > abs(di):
        return {j: int(math.floor(iR + (j - jR) * di / dj + 0.5)) for j in range(min(jR, jL), max(jR, jL) + 1)}, True
    return {i: int(math.floor(jR + (i - iR) * dj / di + 0.5)) for i in range(min(iR, iL), max(iR, iL) + 1)}, False


def side(tr, ylong, i, j):
    """A 側(踏面とその短手負側)・B 側(短手正側)・None(長手の範囲の外)。developer.md §24.2。"""
    if ylong:
        return None if j not in tr else ('A' if i <= tr[j] else 'B')
    return None if i not in tr else ('A' if j <= tr[i] else 'B')


def crossing(tr, ylong):
    """A 側と B 側を結ぶエッジのうち東西の成分を持つもの: (A のセル, B のセル, 一様な東向きの流れで運ぶ割合)。

    割合は軸のエッジが 1 − d、斜めのエッジが d/2(東向きの流量を A → B に運ぶなら正)。南北のエッジは
    一様な東向きの流れでは 0 なので除く。
    """
    cells = [(tr[j], j) for j in tr] if ylong else [(i, tr[i]) for i in tr]
    lo = min(c[0] for c in cells) - 2
    hi = max(c[0] for c in cells) + 2
    out = []
    for i in range(lo, hi + 1):
        for j in range(1, NY + 1):
            if side(tr, ylong, i, j) != 'A':
                continue
            for di, dj in NB:
                ii, jj = i + di, j + dj
                if di == 0 or not (1 <= jj <= NY) or side(tr, ylong, ii, jj) != 'B':
                    continue
                out.append(((i, j), (ii, jj), di * ((1.0 - DIAG) if dj == 0 else DIAG / 2.0)))
    return out


def face_line(tr, ylong):
    """踏面の短手正側の面(A 側と B 側の境)の折れ線。"""
    xs, ys = [], []
    if ylong:
        for j in sorted(tr, reverse=True):          # 南の端から北へ
            x = float(tr[j])                         # 踏面のセルの東の辺
            xs += [x, x]
            ys += [NY - j, NY - j + 1]
    else:
        for i in sorted(tr):                         # 西の端から東へ
            y = float(NY - tr[i])                    # 踏面のセルの南の辺
            xs += [i - 1, i]
            ys += [y, y]
    return xs, ys


def edge(ax, p, q, counted=True):
    x0, y0, x1, y1 = cx(p[0]), cy(p[1]), cx(q[0]), cy(q[1])
    if counted:
        ax.plot([x0, x1], [y0, y1], color=F.FLOW, lw=1.1, solid_capstyle='round', zorder=6)
    else:
        ax.plot([x0, x1], [y0, y1], color=F.TEXT2, lw=0.9, ls=(0, (2, 2)), zorder=6)
        ax.plot([(x0 + x1) / 2], [(y0 + y1) / 2], marker='x', ms=6, mew=1.5, color=F.WALL, zorder=7)


def zoom_base(ax, box):
    x0, x1, y0, y1 = box
    F.rect(ax, x0, y0, x1 - x0, y1 - y0, F.WATER, alpha=0.35, zorder=0)
    F.cellgrid(ax, x0, x1, y0, y1, color='white', lw=0.9)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect('equal', adjustable='box')
    ax.set_xticks(np.arange(x0, x1 + 0.1, 2 if x1 - x0 <= 8 else 2))
    ax.tick_params(labelsize=7.5)


def zoom_stair(ax, tline, box, uncounted):
    """セル番号指定の測線 1 本の踏面・面・数えるエッジ・数えないエッジ。"""
    iR, jR, iL, jL = (int(v) for v in tline)
    tr, ylong = stair_cells(iR, jR, iL, jL)
    zoom_base(ax, box)
    x0, x1, y0, y1 = box
    inside = lambda c: x0 < cx(c[0]) < x1 and y0 < cy(c[1]) < y1
    for k, v in tr.items():
        i, j = (v, k) if ylong else (k, v)
        if inside((i, j)):
            F.rect(ax, i - 1, NY - j, 1, 1, F.WINDOW, ec='white', lw=0.9, zorder=1)
    for a, b, _ in crossing(tr, ylong):
        if inside(a) and inside(b):
            edge(ax, a, b)
    for a, b in uncounted:
        edge(ax, a, b, counted=False)
    xs, ys = face_line(tr, ylong)
    ax.plot(xs, ys, color=C_ST, lw=2.6, solid_capstyle='butt', zorder=5)
    ax.plot([cx(iR), cx(iL)], [cy(jR), cy(jL)], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)), zorder=8)
    return tr, ylong


def plan(ax, lines, color, text, wall_phi):
    F.rect(ax, 0, 0, NX, NY, F.WATER, zorder=0)
    for y in (0, NY):
        ax.plot([0, NX], [y, y], color=F.WALL, lw=2.4, solid_capstyle='butt', zorder=4)
    for x0, y0, x1, y1 in lines:
        ax.plot([x0, x1], [y0, y1], color=color, lw=0.9, zorder=3)
    for y in (4.5, 10.5, 16.5):
        F.arrow(ax, (-44, y), (-3, y))
        F.arrow(ax, (NX + 3, y), (NX + 44, y))
    F.label(ax, 4, 10.5, text, ha='left', va='center', fontsize=7.5)
    for x, phi in wall_phi:
        F.note(ax, x, NY + 1.0, '%g°' % phi, ha='center', va='bottom', fontsize=7.5)
    ax.set_xlim(-50, NX + 50)
    ax.set_ylim(-3.5, 26)
    ax.set_yticks([0, NY])
    ax.set_ylabel('y (m)')


def manning_n():
    """param_stair.txt の粗度 rn0。"""
    with open(os.path.join(HERE, 'param_stair.txt'), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*rn0\s*=\s*([0-9.eE+-]+)', line)
            if m:
                return float(m.group(1))
    return float('nan')


def setup():
    c = make_init_constants()
    global RN
    RN = manning_n()
    st = read_record('record_stair.txt')
    xy = read_record('record_xy.txt')
    st_lines = [(cx(a), cy(b), cx(cc), cy(d)) for a, b, cc, d in st]
    fig = F.plt.figure(figsize=(11.0, 8.0))
    outer = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.85], hspace=0.2)
    top = outer[0].subgridspec(2, 1, hspace=0.12)
    a1 = fig.add_subplot(top[0])
    a2 = fig.add_subplot(top[1], sharex=a1)
    bot = outer[1].subgridspec(1, 3, width_ratios=[0.52, 1.75, 0.52], wspace=0.2)
    b, cax, d = (fig.add_subplot(bot[k]) for k in range(3))

    # (a) 平面: 上がセル番号指定、下が実座標指定
    walls_st = [(l[2], math.degrees(math.atan2(abs(l[2] - l[0]), abs(l[3] - l[1])))) for l in st_lines
                if abs(l[3] - l[1]) > NY - 1.5]
    walls_xy = [(l[2], math.degrees(math.atan2(abs(l[2] - l[0]), abs(l[3] - l[1])))) for l in xy
                if abs(l[3] - l[1]) > NY - 1e-3]
    pick = lambda ws: [(x, round(p, 1)) for x, p in ws if round(p) in (0, 45, 85)]
    n_st = [sum(1 for l in st_lines if abs(l[3] - l[1]) > NY - 1.5), sum(1 for l in st_lines if 0 < abs(l[3] - l[1]) < NY - 1.5),
            sum(1 for l in st_lines if l[3] == l[1])]
    n_xy = [sum(1 for l in xy if abs(l[3] - l[1]) > NY - 1e-3), sum(1 for l in xy if 1e-9 < abs(l[3] - l[1]) < NY - 1e-3),
            sum(1 for l in xy if l[3] == l[1])]
    plan(a1, st_lines, C_ST, T('セル番号指定 %d 本\n壁から壁 %d・内部 %d\n平行 %d',
                               'cell indices: %d\nwall to wall %d,\ninterior %d, parallel %d') % ((len(st),) + tuple(n_st)),
         pick(walls_st))
    plan(a2, xy, C_XY, T('実座標指定 %d 本\n壁から壁 %d・内部 %d\n平行 %d',
                         'real coordinates: %d\nwall to wall %d,\ninterior %d, parallel %d') % ((len(xy),) + tuple(n_xy)),
         pick(walls_xy))
    F.label(a1, -24, 19.0, T('流入', 'inflow'), ha='center', va='bottom')
    F.label(a1, NX + 24, 19.0, T('自由流出', 'free outflow'), ha='center', va='bottom')
    F.note(a1, NX - 4, NY + 1.0, T('南北の縁は壁', 'walls along the north and south edges'), ha='right', va='bottom')
    a1.tick_params(labelbottom=False)
    a2.set_xlabel('x (m)')
    F.label(a1, NX - 6, 10.5, T('勾配 %g・n = %g\n西の辺の全幅から Q_in = %.3f m³/s\n(等流水深 %g m)',
                                'slope %g, n = %g\nQ_in = %.3f m³/s over the west edge\n(normal depth %g m)')
            % (c['S'], RN, Q_IN, c['H0']), ha='right', va='center', fontsize=7.5)
    a1.set_title(T('(a) 平面(y を引き伸ばして描く)。上: セル番号指定、下: 実座標指定。数字は壁から壁の測線の角度 φ',
                   '(a) Plan (y stretched). Top: cell indices, bottom: real coordinates. '
                   'Numbers: angle φ of wall-to-wall transects'))

    # (b) セル番号指定・行方向・内部(#13)
    t13 = st[12]
    box_b = (97.0, 104.0, 3.0, 18.0)
    tr13, _ = stair_cells(*(int(v) for v in t13))
    js = sorted(tr13)
    unc_b = [((tr13[js[0]], js[0]), (tr13[js[0]] + 1, js[0] - 1)), ((tr13[js[0]], js[0] - 1), (tr13[js[0]] + 1, js[0])),
             ((tr13[js[-1]], js[-1]), (tr13[js[-1]] + 1, js[-1] + 1)), ((tr13[js[-1]], js[-1] + 1), (tr13[js[-1]] + 1, js[-1]))]
    zoom_stair(b, t13, box_b, unc_b)
    F.label(b, 97.6, 11.0, 'A', ha='center', va='center', fontsize=9)
    F.label(b, 103.4, 11.0, 'B', ha='center', va='center', fontsize=9)
    F.arrow(b, (97.3, 17.4), (99.6, 17.4))
    F.note(b, 99.8, 17.4, T('流れ', 'flow'), va='center')
    phi13 = math.degrees(math.atan2(abs(t13[2] - t13[0]), abs(t13[3] - t13[1])))
    b.set_title(T('(b) セル番号指定・行方向\n内部 #13\n(φ = %.1f°、n = %d)', '(b) Cell indices, rows\ninterior #13\n(φ = %.1f°, n = %d)')
                % (phi13, len(tr13)))
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    tot = sum(s for _, _, s in crossing(tr13, True))

    # (c) セル番号指定・列方向・壁から壁(#6)の北端
    t6 = st[5]
    box_c = (110.0, 124.0, 13.0, NY)
    tr6, _ = stair_cells(*(int(v) for v in t6))
    ie = max(tr6)
    unc_c = [((ie, 1), (ie + 1, 1)), ((ie, 1), (ie + 1, 2))]
    zoom_stair(cax, t6, box_c, unc_c)
    cax.plot([box_c[0], box_c[1]], [NY, NY], color=F.WALL, lw=3.0, solid_capstyle='butt', zorder=9, clip_on=False)
    cax.plot([ie, ie], [box_c[2], NY], color=F.TEXT2, lw=0.9, ls=(0, (1, 2)), zorder=4)
    F.note(cax, ie + 0.1, box_c[2] + 0.15, T('長手の範囲の東端', 'east end of the long range'), ha='left', va='bottom')
    F.arrow(cax, (ie + 0.75, NY - 0.5), (box_c[1] - 0.2, NY - 0.5))
    F.label(cax, ie + 0.6, NY - 1.55, T('壁沿いの行の流れ q_end は\n面を横切らない', 'the wall row (q_end) passes\nwithout crossing the face'),
            ha='left', va='top')
    F.label(cax, box_c[0] + 0.15, NY - 0.12, T('北の壁', 'north wall'), ha='left', va='top')
    F.label(cax, 111.3, 19.6, 'A', ha='center', va='center', fontsize=9)
    F.label(cax, 121.5, 14.2, 'B', ha='center', va='center', fontsize=9)
    phi6 = math.degrees(math.atan2(abs(t6[2] - t6[0]), abs(t6[3] - t6[1])))
    cax.set_title(T('(c) セル番号指定・列方向\n壁から壁 #6(φ = %.0f°、列 %d〜%d)の北端',
                    '(c) Cell indices, along columns\nnorth end of wall-to-wall #6 (φ = %.0f°, columns %d–%d)')
                  % (phi6, min(tr6), max(tr6)))
    cax.set_xlabel('x (m)')

    # (d) 実座標指定・内部(#13)
    x0, y0, x1, y1 = xy[12]
    zoom_base(d, box_b)
    ts = sorted(set([0.0, 1.0] + [(k - x0) / (x1 - x0) for k in range(98, 104) if min(x0, x1) < k < max(x0, x1)]
                    + [(k - y0) / (y1 - y0) for k in range(3, 19) if y0 < k < y1]))
    for ta, tb in zip(ts[:-1], ts[1:]):
        xm, ym = x0 + (x1 - x0) * (ta + tb) / 2, y0 + (y1 - y0) * (ta + tb) / 2
        F.rect(d, math.floor(xm), math.floor(ym), 1, 1, F.WINDOW, ec='white', lw=0.9, zorder=1)
    d.plot([x0, x1], [y0, y1], color=C_XY, lw=2.6, solid_capstyle='butt', zorder=5)
    tx, ty = [x0 + (x1 - x0) * t for t in ts], [y0 + (y1 - y0) * t for t in ts]
    d.plot(tx, ty, ls='none', marker='o', ms=3.6, color=C_XY, mec='white', mew=0.7, zorder=6)
    L = math.hypot(x1 - x0, y1 - y0)
    nx_, ny_ = (y1 - y0) / L, -(x1 - x0) / L               # 進行方向の右(東)向きの法線
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    F.arrow(d, (xm, ym), (xm + 1.6 * nx_, ym + 1.6 * ny_), color=F.TEXT)
    F.note(d, xm + 1.75 * nx_, ym + 1.6 * ny_ + 0.25, 'n̂', color=F.TEXT, fontsize=9, ha='left', va='bottom')
    F.dim(d, (103.3, y0), (103.3, y1), T('%.1f m', '%.1f m') % (y1 - y0), offset=(0.0, 0.0), rotation=90, fontsize=7.5)
    F.arrow(d, (97.3, 17.4), (99.6, 17.4))
    F.note(d, 99.8, 17.4, T('流れ', 'flow'), va='center')
    phi_xy = math.degrees(math.atan2(abs(x1 - x0), abs(y1 - y0)))
    d.set_title(T('(d) 実座標指定\n内部 #13\n(φ = %.0f°)', '(d) Real coordinates\ninterior #13\n(φ = %.0f°)') % phi_xy)
    d.set_xlabel('x (m)')

    handles = [Patch(fc=F.WINDOW, ec=F.GRID, label=T('踏面のセル・線分が通るセル', 'tread cells / cells the segment crosses')),
               Line2D([], [], color=C_ST, lw=2.6, label=T('セル番号指定の面(A 側と B 側の境)', 'cell-index face (between sides A and B)')),
               Line2D([], [], color=C_XY, lw=2.6, marker='o', ms=3.6, mec='white',
                      label=T('実座標指定の線分(点はセルの境)', 'real-coordinate segment (dots: cell boundaries)')),
               Line2D([], [], color=F.FLOW, lw=1.1, label=T('数えるエッジ(A → B)', 'counted edges (A → B)')),
               Line2D([], [], color=F.TEXT2, lw=0.9, ls=(0, (2, 2)), marker='x', mec=F.WALL, ms=6,
                      label=T('数えないエッジ', 'edges not counted')),
               Line2D([], [], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)), label=T('両端のセル中心を結ぶ線', 'line between the end-cell centres'))]
    fig.legend(handles=handles, loc='lower center', ncol=3, bbox_to_anchor=(0.5, 0.03), fontsize=8)
    F.save(fig, 'setup.webp')
    print('setup: #13 counted edges carry %.4f rows of flux in uniform flow (n - d = %.4f)' % (tot, len(tr13) - DIAG))


def load(mode):
    """Check_fluxline.py と同じ量を測線ごとに計算する。"""
    rdir = os.path.join(HERE, 'result_' + mode)
    h = read_bil(rdir, 'H9998.bil')
    vv = read_bil(rdir, 'V9998.bil')
    qc = lambda i, j: h[(j - 1) * NX + i - 1] * vv[(j - 1) * NX + i - 1]
    out = []
    for fn in sorted(glob.glob(os.path.join(rdir, 'fluxes', 'flux*.csv'))):
        head, rows = read_flux(fn)
        r = dict(no=int(os.path.basename(fn)[4:8]), Q=rows[-1][2], dQ=abs(rows[-1][2] - rows[-2][2]),
                 t=np.array([v[1] * 60.0 for v in rows]), Qt=np.array([v[2] for v in rows]))
        iR, jR, iL, jL = head['ij']
        xR, yR, xL, yL = head['xy']
        if mode == 'stair':
            di, dj = iL - iR, jL - jR
            r['phi'] = math.degrees(math.atan2(abs(di), abs(dj)))
            if dj == 0:
                r['kind'] = 'parallel'
                out.append(r)
                continue
            tr, ylong = stair_cells(iR, jR, iL, jL)
            cells = [(tr[j], j) for j in tr] if ylong else [(i, tr[i]) for i in tr]
            q = sum(qc(i, j) for i, j in cells) / len(cells)
            full = sorted((jR, jL)) == [1, NY]
            r.update(q=q, n=abs(dj) + 1, kind=('wall' if full else 'interior') + ('_y' if ylong else '_x'))
            if full and not ylong:
                r['qend'] = qc(iL if jL == 1 else iR, 1)
                r['r'] = (Q_IN - r['Q']) / r['qend']
            elif not full and ylong:
                r['delta'] = r['n'] - r['Q'] / q
            elif not full:
                r['r'] = r['Q'] / (q * abs(dj))
        else:
            dx, dy = xL - xR, yL - yR
            r['phi'] = math.degrees(math.atan2(abs(dx), abs(dy)))
            if abs(dy) < 1e-9:
                r['kind'] = 'parallel'
                out.append(r)
                continue
            full = abs(dy) > NY - 1e-3
            r['kind'] = 'wall' if full else 'interior'
            if not full:
                ns = 400
                pts = [(xR + dx * (k + 0.5) / ns, yR + dy * (k + 0.5) / ns) for k in range(ns)]
                q = sum(qc(int(math.floor(x)) + 1, int(math.floor(NY - y)) + 1) for x, y in pts) / ns
                r.update(q=q, r=r['Q'] / (q * abs(dy)))
        out.append(r)
    return out


def sel(rs, kind):
    return [r for r in rs if r['kind'] == kind]


def result():
    st, xy = load('stair'), load('xy')
    fig, ax = F.figure(2, 3, width=11.0, height=6.9)
    fig.subplots_adjust(wspace=0.42, hspace=0.5)
    L_XY, L_ST = T('実座標指定', 'real coordinates'), T('セル番号指定', 'cell indices')

    # (a) 壁から壁の流量
    a = ax[0, 0]
    wx, wy, wxl = sel(xy, 'wall'), sel(st, 'wall_y'), sel(st, 'wall_x')
    a.axhline(Q_IN, color=F.THEORY, lw=1.0, label=T('流入量 Q_in', 'inflow Q_in'))
    a.plot([r['phi'] for r in wxl], [Q_IN - r['qend'] for r in wxl], color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
           label=T('Q_in − q_end Δ', 'Q_in − q_end Δ'))
    a.plot([r['phi'] for r in wx], [r['Q'] for r in wx], 'o', color=C_XY, ms=5, mec='white', mew=0.6, label=L_XY)
    a.plot([r['phi'] for r in wy + wxl], [r['Q'] for r in wy + wxl], 's', color=C_ST, ms=4.6, mec='white', mew=0.6,
           label=L_ST)
    a.axvline(45, color=F.TEXT2, lw=0.8, ls=(0, (1, 2)))
    F.note(a, 46.5, 9.80, T('列方向 →', 'along columns →'), ha='left', va='center')
    F.note(a, 66, 9.43, T('壁沿いの 1 行分少ない', 'one wall row less'), ha='center', va='bottom')
    a.set_ylim(9.30, 9.96)
    a.set_title(T('(a) 壁から壁の測線の流量', '(a) Discharge of wall-to-wall transects'))
    a.set_ylabel('Q (m³/s)')
    a.legend(loc='center left', fontsize=7.5)

    # (b) 壁から壁(項目 1)
    b = ax[0, 1]
    F.band(b, -5e-4, 5e-4, label=T('許容 ±5e-4', 'tolerance ±5e-4'))
    b.axhline(0.0, color=F.THEORY, lw=0.8)
    b.plot([r['phi'] for r in wx], [r['Q'] - Q_IN for r in wx], 'o', color=C_XY, ms=5, mec='white', mew=0.6, label=L_XY)
    b.plot([r['phi'] for r in wy], [r['Q'] - Q_IN for r in wy], 's', color=C_ST, ms=4.6, mec='white', mew=0.6,
           label=T('セル番号指定(行方向)', 'cell indices (along rows)'))
    b.set_ylim(-8e-4, 8e-4)
    b.set_title(T('(b) 壁から壁: Q − Q_in(項目 1)', '(b) Wall to wall: Q − Q_in (item 1)'))
    b.set_ylabel('Q − Q_in (m³/s)')
    b.legend(loc='upper right', fontsize=7.5)

    # (c) 壁から壁・列方向(項目 2)
    c = ax[0, 2]
    F.band(c, 0.99, 1.01, label=T('許容 ±0.01', 'tolerance ±0.01'))
    c.axhline(1.0, color=F.THEORY, lw=0.8)
    c.plot([r['phi'] for r in wxl], [r['r'] for r in wxl], 's', color=C_ST, ms=4.6, mec='white', mew=0.6,
           label=T('セル番号指定(列方向)', 'cell indices (along columns)'))
    c.set_ylim(0.985, 1.015)
    c.set_xlim(40, 90)
    c.set_title(T('(c) 壁から壁・列方向(項目 2)', '(c) Wall to wall, along columns (item 2)'))
    c.set_ylabel('(Q_in − Q) / (q_end Δ)')
    c.legend(loc='upper right', fontsize=7.5)

    # (d) 内部・行方向の端の不足 δ(項目 3)
    d = ax[1, 0]
    iy = sel(st, 'interior_y')
    F.band(d, 0.55, 0.62, label=T('許容 0.55〜0.62', 'tolerance 0.55–0.62'))
    d.axhline(DIAG, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label='d = 2/(2+√2)')
    for n, mk, sh in ((11, 'o', 0.0), (7, '^', -1.8), (15, 'v', 1.8)):    # n = 7・15 は φ = 0。横にずらして描く
        rs = [r for r in iy if r['n'] == n]
        d.plot([r['phi'] + sh for r in rs], [r['delta'] for r in rs], mk, color=C_ST, ms=5.2, mec='white', mew=0.6,
               label='n = %d' % n)
    dl = [r['delta'] for r in iy]
    F.note(d, 44, 0.632, T('ばらつき %.4f(許容 0.005)', 'spread %.4f (tolerance 0.005)') % (max(dl) - min(dl)),
           ha='right', va='bottom')
    d.set_ylim(0.53, 0.68)
    d.set_xlim(-3, 45)
    d.set_title(T('(d) 内部・行方向: 端の不足 δ(項目 3)', '(d) Interior, rows: end deficit δ (item 3)'))
    d.set_ylabel('δ = n − Q / q̄')
    d.legend(loc='upper left', fontsize=7.5, ncol=2)

    # (e) 内部の比(項目 4・5)
    e = ax[1, 1]
    ix, ixl = sel(xy, 'interior'), sel(st, 'interior_x')
    F.band(e, 1 - 2e-4, 1 + 2e-4, label=T('実座標指定の許容 ±2e-4', 'tolerance ±2e-4 (real coordinates)'))
    e.axhline(1.0, color=F.THEORY, lw=0.8)
    e.plot([r['phi'] for r in ix], [r['r'] for r in ix], 'o', color=C_XY, ms=5, mec='white', mew=0.6,
           label=T('実座標指定: Q / (q̄ ΔY)', 'real coordinates: Q / (q̄ ΔY)'))
    e.plot([r['phi'] for r in ixl], [r['r'] for r in ixl], 's', color=C_ST, ms=4.6, mec='white', mew=0.6,
           label=T('セル番号指定(列方向): Q / (q̄ |Δj| Δ)', 'cell indices (columns): Q / (q̄ |Δj| Δ)'))
    F.note(e, 88, 0.99966, T('セル番号指定の許容 ±0.005 は図の外', 'cell-index tolerance ±0.005 is off the scale'),
           ha='right', va='bottom')
    e.set_ylim(0.99962, 1.00042)
    e.ticklabel_format(axis='y', useOffset=False)
    e.set_title(T('(e) 内部: 理論値との比(項目 4・5)', '(e) Interior: ratio to theory (items 4, 5)'))
    e.set_ylabel(T('比', 'ratio'))
    e.legend(loc='upper left', fontsize=7.5)

    # (f) 時間変化(項目 7)
    f = ax[1, 2]
    f.axvspan(2100, 2400, color=F.WINDOW, lw=0, zorder=0, label=T('判定する最後の 2 行', 'last two lines (judged)'))
    f.axhline(Q_IN, color=F.THEORY, lw=1.0)
    for rs, col, lab in ((sel(xy, 'wall'), C_XY, L_XY), (sel(st, 'wall_y') + sel(st, 'wall_x'), C_ST, L_ST)):
        for k, r in enumerate(rs):
            f.plot(r['t'][1:], r['Qt'][1:], color=col, lw=0.8, alpha=0.85, label=lab if k == 0 else None)
    dq = max(r['dQ'] for r in sel(xy, 'wall') + sel(st, 'wall_y') + sel(st, 'wall_x'))
    F.note(f, 2350, 9.62, T('差の最大 %.4f m³/s\n(許容 2e-4)', 'largest change %.4f m³/s\n(tolerance 2e-4)') % dq,
           ha='right', va='center')
    f.set_ylim(9.30, 10.2)
    f.set_xlim(0, 2500)
    f.set_title(T('(f) 壁から壁の流量の時間変化(項目 7)', '(f) Wall-to-wall discharge in time (item 7)'))
    f.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    f.set_ylabel('Q (m³/s)')
    f.legend(loc='upper right', fontsize=7.5)

    for k in (a, b, c, d, e):
        k.set_xlabel(T('角度 φ (°)', 'angle φ (°)'))
    for k in (a, b, d, e):
        k.set_xlim(-3, 88) if k is not d else None
    for k in ax.flat:
        F.grid(k)
    F.save(fig, 'result.webp')

    ps = sel(st, 'parallel')[0]['Q'], sel(xy, 'parallel')[0]['Q']
    print('wall xy Q %.4f-%.4f; stair y-long Q %.4f-%.4f; x-long Q %.4f-%.4f r %.4f-%.4f qend %.4f-%.4f'
          % (min(r['Q'] for r in wx), max(r['Q'] for r in wx), min(r['Q'] for r in wy), max(r['Q'] for r in wy),
             min(r['Q'] for r in wxl), max(r['Q'] for r in wxl), min(r['r'] for r in wxl), max(r['r'] for r in wxl),
             min(r['qend'] for r in wxl), max(r['qend'] for r in wxl)))
    print('delta %.4f-%.4f; xy interior r %.6f-%.6f; stair x-long interior r %.5f-%.5f; parallel %.4f %.4f; dQ %.4f'
          % (min(dl), max(dl), min(r['r'] for r in ix), max(r['r'] for r in ix), min(r['r'] for r in ixl),
             max(r['r'] for r in ixl), ps[0], ps[1], dq))


def main():
    setup()
    if all(os.path.isdir(os.path.join(HERE, 'result_' + m, 'fluxes')) for m in ('stair', 'xy')):
        result()
    else:
        print('result_stair/ or result_xy/ is missing: run ./Run.sh first (only setup.webp is drawn)')


if __name__ == '__main__':
    main()
