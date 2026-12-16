#!/usr/bin/env python3
"""test/wqstruct の図: 16 の閉じた区画を結ぶ構造物・取水と、水と一緒に運ばれる水質の物質。

  python3 Fig.py        → figs/setup.webp(param.txt の配置)・figs/setup_gw.webp(param_gw.txt の配置)・
                          figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param.txt・param_gw.txt の構造物と取水、data_wqstruct/ の地盤高・初期水深・空隙率・
河道幅・ため池・管路の容量)から描く。結果図は ./Run.sh の結果(result・result_gw)を読み、
検定(Check_wqstruct.py。関数を import して使う)と同じ量を描く: 地表の濃度の分布、区画の平均水深の
変化、各検定の濃度の範囲、台帳の検定の相対誤差。区画の水深の変化の期待値は、構造物の公称の流量と
区画の実効面積(結果の A0000 = 空隙率 × 河道幅の係数)から、カルバートは両側の水位がそろうとして求める。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
import Check_wqstruct as CK  # noqa: E402

N = CK.N
ACELL = CK.ACELL
NAMES = CK.NAMES
DATA = os.path.join(HERE, 'data_wqstruct')
RES = os.path.join(HERE, 'result')
RES_GW = os.path.join(HERE, 'result_gw')
TOL_C = 1e-3            # Check_wqstruct.py の conc・gwconc・tank の許容
DH_MIN = 0.05           # Check_wqstruct.py の active のしきい値 (m)
AREA = 28900.0          # Run.sh の AREA(有効セルの総面積 m2)
TOL_INTAKE = {'param.txt': 1e-6, 'param_gw.txt': 1e-3}   # Run.sh の intake の許容
KIND_COL = {'pump': F.SERIES[0], 'culvert': F.SERIES[1], 'diversion': F.SERIES[2], 'sink': F.SERIES[3],
            'well': F.SERIES[4]}


# ---------------------------------------------------------------- 入力の読み取り
def nml(name):
    """param ファイルの `名前(添字) = 値, 値` と `名前 = 値` を読む。添字の ':' と '1:2' は捨てる。"""
    out = {}
    for line in open(os.path.join(HERE, name), encoding='utf-8'):
        s = line.split('!')[0].strip()
        m = re.match(r'^(\w+)\s*(\(([^)]*)\))?\s*=\s*(.+)$', s)
        if not m:
            continue
        key = tuple(int(p) for p in (m.group(3) or '').split(',') if p.strip() and ':' not in p)
        vals = []
        for v in m.group(4).split(','):
            v = v.strip().strip('\'"')
            try:
                vals.append(float(v))
            except ValueError:
                vals.append(v)
        out.setdefault(m.group(1), {})[key] = vals
    return out


def dur(s):
    """'2h'・'10m'・'30s' を秒にする。"""
    return float(s[:-1]) * {'h': 3600.0, 'm': 60.0, 's': 1.0}[s[-1]]


def cells(p, name, k):
    """構造物 k のセルの並び (i, j)。添字 (m, k) の m の順。"""
    d = p.get(name, {})
    return [tuple(int(x) for x in d[(m, kk)][:2]) for (m, kk) in sorted(d) if kk == k]


def structures(p):
    """(名前, 種類, 取水セル, 送り先セル, 流量 m3/s) の並び。送り先が空なら域外。"""
    out = []
    for (k,), q in sorted(p.get('pump_q0', {}).items()):
        out.append(('P%d' % k, 'pump', cells(p, 'pump_in_cell', k), cells(p, 'pump_out_cell', k), q[0]))
    for (_, k) in sorted(p.get('culv_in_cell', {})):
        out.append(('K%d' % k, 'culvert', cells(p, 'culv_in_cell', k), cells(p, 'culv_out_cell', k), None))
    for (k,), q in sorted(p.get('div_q0', {}).items()):
        out.append(('V%d' % k, 'diversion', cells(p, 'div_in_cell', k), cells(p, 'div_out_cell', k), q[0]))
    for n in sorted({kk for (_, kk) in p.get('src_cell', {})}):
        q = p['src_val'][(1, n)][1]
        out.append(('S%d' % n, 'sink', cells(p, 'src_cell', n), [], -q))
    for (k,), q in sorted(p.get('gwp_q0', {}).items()):
        out.append(('W%d' % k, 'well', cells(p, 'gwp_cell', k), [], q[0]))
    return out


def grid(name):
    return np.loadtxt(os.path.join(DATA, name))


def comp_of(i, j):
    """セル (i, j)(1 始まり)の区画 (r, c)。壁なら None(make_data.py と同じ規則)。"""
    if (i - 1) % 4 == 0 or (j - 1) % 4 == 0:
        return None
    return ((j - 2) // 4, (i - 2) // 4)


P = nml('param.txt')
PG = nml('param_gw.txt')
ST = structures(P)
ST_GW = structures(PG)
Z = grid('z.txt')
H0 = grid('hinit.txt')
GV = grid('gv.txt')
WIDTH = grid('width.txt')
RSCAP = grid('rscap.txt')
GWC_CAP = grid('gwc_cap.txt')


# ---------------------------------------------------------------- 配置図
def plan(ax, st, gv, title):
    ax.set_xlim(-1.2, N + 1.1)
    ax.set_ylim(N + 1.1, -0.9)
    ax.set_aspect('equal')
    for j in range(1, N + 1):
        for i in range(1, N + 1):
            if comp_of(i, j) is None:
                F.rect(ax, i - 0.5, j - 0.5, 1, 1, F.HIGH)
            elif H0[j - 1, i - 1] > 0:
                F.rect(ax, i - 0.5, j - 0.5, 1, 1, F.WATER)
            else:
                F.rect(ax, i - 0.5, j - 0.5, 1, 1, 'white')
            if gv and GV[j - 1, i - 1] < 1:
                F.rect(ax, i - 0.5, j - 0.5, 1, 1, 'none', ec=F.TEXT2, lw=0, hatch='////', zorder=1.5)
            if WIDTH[j - 1, i - 1] > 0:
                w = WIDTH[j - 1, i - 1] / 10.0
                F.rect(ax, i - w / 2, j - 0.5, w, 1, F.WATER_LINE, zorder=1.6)
    F.cellgrid(ax, 0.5, N + 0.5, 0.5, N + 0.5)
    for r in range(4):
        for c in range(4):
            i0, j0 = 4 * c + 2, 4 * r + 2
            ax.text(i0 - 0.4, j0 - 0.4, NAMES[r][c], ha='left', va='top', fontsize=9,
                    color=F.TEXT, zorder=8)
            ax.text(i0 - 0.4, j0 + 2.4, '%.1f m' % H0[j0 - 1, i0 - 1], ha='left', va='bottom', fontsize=7,
                    color=F.TEXT2, zorder=8)
    for (i, j) in zip(*np.nonzero(RSCAP.T)):
        F.rect(ax, i + 1 - 0.32, j + 1 - 0.32, 0.64, 0.64, 'white', ec=F.WATER_LINE, lw=1.2, zorder=2)
    ax.set_xticks([1, 5, 9, 13, 17])
    ax.set_yticks([1, 5, 9, 13, 17])
    ax.set_xlabel('i')
    ax.set_ylabel(T('j(南へ)', 'j (southward)'))
    for s in ('left', 'bottom'):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)
    ax.set_title(title)


def route(ax, pts, col, out=False):
    xs, ys = zip(*pts)
    if len(pts) > 2:
        ax.plot(xs[:-1], ys[:-1], color=col, lw=1.8, solid_capstyle='round', zorder=6)
    ax.annotate('', xy=pts[-1], xytext=pts[-2], zorder=7,
                arrowprops=dict(arrowstyle='-|>', color=col, lw=1.8, shrinkA=0, shrinkB=0, mutation_scale=11))
    if out:
        ax.plot([pts[-1][0]], [pts[-1][1]], 'o', ms=7, mfc='white', mec=col, mew=1.6, zorder=8)


def mark(ax, cin, cout, col):
    for (i, j) in cin:
        ax.plot([i], [j], 's', ms=6.5, mfc='white', mec=col, mew=1.5, zorder=9)
    for (i, j) in cout:
        ax.plot([i], [j], 's', ms=6.5, mfc=col, mec='white', mew=0.6, zorder=9)


def tag(ax, x, y, text, col):
    ax.text(x, y, text, fontsize=8, color=F.TEXT, ha='center', va='center', zorder=10,
            bbox=dict(boxstyle='round,pad=0.15', fc='white', ec=col, lw=0.8))


def centroid(cs):
    return (float(np.mean([c[0] for c in cs])), float(np.mean([c[1] for c in cs])))


# 矢印の経路と名前の位置(セル座標)。域外への取水は外へ向かう短い矢印 + 白丸。
# 長い P1 は格子の外の西側を回す。
def paths_param(st):
    out = {}
    for nm, kind, cin, cout, _ in st:
        a = centroid(cin)
        if nm == 'P1':
            b = centroid(cout)
            out[nm] = ([a, (-0.6, a[1]), (-0.6, b[1]), (b[0] - 0.3, b[1])], False, (-0.6, (a[1] + b[1]) / 2))
        elif not cout:
            if kind == 'diversion':          # V1: 西の外へ
                out[nm] = ([a, (0.0, a[1])], True, (1.0, a[1] - 0.8))
            elif kind == 'sink':             # S1: 吸い込み(北の壁へ)
                out[nm] = ([a, (a[0], a[1] - 2.0)], True, (a[0] + 0.75, a[1] - 1.1))
            else:                            # P2: 北の外へ
                out[nm] = ([a, (a[0], -0.4)], True, (a[0] - 0.8, 1.0))
        else:
            b = centroid(cout)
            if kind == 'culvert' and H0[cin[0][1] - 1, cin[0][0] - 1] < H0[cout[0][1] - 1, cout[0][0] - 1]:
                a, b = b, a                  # 下流側が高い = 逆流(送り先は上流側)
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = np.hypot(dx, dy)
            p0 = (a[0] + 0.35 * dx / L, a[1] + 0.35 * dy / L)
            p1 = (b[0] - 0.35 * dx / L, b[1] - 0.35 * dy / L)
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            off = (0.55, 0.0) if abs(dx) < 1e-9 else (0.0, 0.0)
            out[nm] = ([p0, p1], False, (mid[0] + off[0], mid[1] + off[1]))
    return out


def legend_plan(ax, kinds, extra):
    hs = [Line2D([], [], color=KIND_COL[k], lw=1.8) for k in kinds]
    labs = [{'pump': T('ポンプ', 'pump'), 'culvert': T('カルバート', 'culvert'), 'diversion': T('分水', 'diversion'),
             'sink': T('内部ソースの吸い込み', 'source sink'), 'well': T('井戸揚水', 'well')}[k] for k in kinds]
    hs += [Line2D([], [], ls='none', marker='s', ms=6, mfc='white', mec=F.TEXT2, mew=1.4),
           Line2D([], [], ls='none', marker='s', ms=6, mfc=F.TEXT2, mec='white'),
           Line2D([], [], ls='none', marker='o', ms=6, mfc='white', mec=F.TEXT2, mew=1.4)]
    labs += [T('取水セル', 'intake cell'), T('送り先のセル', 'receiving cell'), T('域外へ', 'out of the domain')]
    for h, lab in extra:
        hs.append(h)
        labs.append(lab)
    return hs, labs


def setup():
    """param.txt の配置: 平面(構造物・取水)と、i = 11 の縦断。"""
    fig = F.plt.figure(figsize=(11.0, 6.9))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.3, 1.0], height_ratios=[1.0, 1.0], hspace=0.35, wspace=0.12)
    a = fig.add_subplot(gs[:, 0])
    lg = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 1])

    # (a) 平面
    plan(a, ST, True, T('(a) 平面(区画の名前と初期水深、構造物・取水)',
                        '(a) Plan (compartments with initial depth; structures and withdrawals)'))
    pp = paths_param(ST)
    for nm, kind, cin, cout, q in ST:
        col = KIND_COL[kind]
        pts, out, lab = pp[nm]
        route(a, pts, col, out)
        mark(a, cin, cout, col)
        tag(a, lab[0], lab[1], nm, col)
    F.note(a, 3.0, 10.3, T('ため池', 'pond'), ha='center', va='bottom', fontsize=7, zorder=10)
    extra = [(Patch(fc=F.HIGH, ec='none'), T('壁(高さ 10 m)', 'wall (10 m high)')),
             (Patch(fc='white', ec=F.TEXT2, lw=0, hatch='////'), T('空隙率 gv < 1(B 0.5、Q の 1 セル 0.7)',
                                                                  'porosity gv < 1 (B 0.5, one cell of Q 0.7)')),
             (Patch(fc=F.WATER_LINE, ec='none'), T('河道幅 2 m のセル(wfrac = 0.2)', 'cell with a 2 m channel (wfrac = 0.2)')),
             (Patch(fc='white', ec=F.WATER_LINE, lw=1.2), T('ため池(限界貯留高 0.5 m)', 'pond (capacity 0.5 m)'))]
    hs, labs = legend_plan(a, ('pump', 'culvert', 'diversion', 'sink'), extra)
    lg.axis('off')
    lg.legend(hs, labs, loc='upper left', ncol=2, fontsize=8, handlelength=1.6, columnspacing=1.0, borderaxespad=0.0)
    lg.set_title(T('(a) の凡例', 'Legend of (a)'))

    # (b) 縦断(i = 11: D・E・N・M)
    ic = 11
    js = np.arange(1, N + 1)
    zb = Z[:, ic - 1]
    eta = zb + H0[:, ic - 1]
    F.section(c, js, zb, eta, zmin=-0.45)
    c.set_ylim(-0.45, 2.55)
    c.set_xlim(0.5, N + 0.5)
    for r in range(4):
        jc = 4 * r + 3
        F.label(c, jc, 1.62, '%s  %.1f m' % (NAMES[r][(ic - 2) // 4], H0[jc - 1, ic - 1]), ha='center', va='bottom')
    F.label(c, 0.6, 2.5, T('壁は高さ 10 m(上を切って描く)', 'walls are 10 m high (cut off)'), ha='left', va='top',
            fontsize=7.5, color=F.TEXT2)
    k1 = [s_ for s_ in ST if s_[0] == 'K1'][0]
    cw, ch = float(P['culv_width'][(1,)][0]), float(P['culv_height'][(1,)][0])
    jw = (k1[2][0][1] + k1[3][0][1]) / 2
    F.rect(c, jw - 0.5, 0.0, 1.0, ch, 'white', ec=KIND_COL['culvert'], lw=1.0, zorder=5)
    F.arrow(c, (k1[2][0][1] - 0.2, ch / 2), (k1[3][0][1] + 0.2, ch / 2), color=KIND_COL['culvert'], lw=1.4)
    F.label(c, jw, ch + 0.08, T('K1(%.1f × %.1f m)' % (cw, ch), 'K1 (%.1f × %.1f m)' % (cw, ch)), ha='center',
            va='bottom')
    v2 = [s_ for s_ in ST if s_[0] == 'V2'][0]
    jm = v2[3][0][1]
    F.arrow(c, (jm, 2.15), (jm, H0[jm - 1, ic - 1] + 0.06), color=KIND_COL['diversion'], lw=1.4)
    F.label(c, jm, 2.17, T('V2(L から)', 'V2 (from L)'), ha='center', va='bottom')
    c.set_xticks([1, 5, 9, 13, 17])
    c.set_xlabel(T('j(南へ。i = %d の列)' % ic, 'j (southward; column i = %d)' % ic))
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    c.set_title(T('(b) 縦断(i = %d)' % ic, '(b) Section (i = %d)' % ic))
    F.save(fig, 'setup.webp')


def setup_gw():
    """param_gw.txt の配置: 平面(井戸・管路から汲むポンプ)と、j = 3 の横断(地下は模式)。"""
    fig = F.plt.figure(figsize=(11.0, 4.9))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.25], wspace=0.25)
    b = fig.add_subplot(gs[0, 0])
    d = fig.add_subplot(gs[0, 1])

    # (a) 平面
    plan(b, ST_GW, False, T('(a) 平面', '(a) Plan'))
    for nm, kind, cin, cout, q in ST_GW:
        col = KIND_COL[kind]
        a0 = centroid(cin)
        if kind == 'well':
            route(b, [a0, (0.0, a0[1])], col, True)
            tag(b, 1.0, a0[1] - 1.2, nm, col)
            for (i, j) in cin:
                b.plot([i], [j], 'v', ms=6.5, mfc='white', mec=col, mew=1.5, zorder=9)
        else:
            b0 = centroid(cout)
            route(b, [a0, (a0[0], -0.4), (-0.6, -0.4), (-0.6, b0[1]), (b0[0] - 0.3, b0[1])], col)
            mark(b, [], cout, col)
            tag(b, -0.6, (b0[1] + 2) / 2 + 2, nm, col)
    for (i, j) in zip(*np.nonzero(GWC_CAP.T)):
        b.plot([i + 1], [j + 1], 'o', ms=8, mfc='white', mec=KIND_COL['pump'], mew=1.5, zorder=9)
        b.plot([i + 1], [j + 1], '+', ms=6, mec=KIND_COL['pump'], mew=1.3, zorder=10)
    b.legend([Line2D([], [], color=KIND_COL['pump'], lw=1.8), Line2D([], [], color=KIND_COL['well'], lw=1.8),
              Line2D([], [], ls='none', marker='o', ms=7, mfc='white', mec=KIND_COL['pump'], mew=1.4),
              Line2D([], [], ls='none', marker='v', ms=6, mfc='white', mec=KIND_COL['well'], mew=1.4),
              Line2D([], [], ls='none', marker='s', ms=6, mfc=F.TEXT2, mec='white')],
             [T('ポンプ(管路から)', 'pump (from the conduit)'), T('井戸揚水', 'well'),
              T('管路のセル', 'conduit cell'), T('井戸のセル', 'well cells'), T('送り先のセル', 'receiving cells')],
             loc='upper center', bbox_to_anchor=(0.5, -0.13), ncol=3, fontsize=7.5, handlelength=1.4,
             columnspacing=1.0)

    # (b) 横断(j = 3: A・C。地下は模式)
    jr = 3
    iis = np.arange(1, 10)
    zb = Z[jr - 1, :9]
    eta = zb + H0[jr - 1, :9]
    sd, sy = float(PG['sd0'][()][0]), float(PG['sy0'][()][0])
    F.section(d, iis, zb, eta, zmin=-1.35)
    for i in iis:
        if comp_of(i, jr) is not None:
            F.rect(d, i - 0.5, -sd, 1.0, sd, F.GROUND_LINE, alpha=0.35, zorder=2)
    F.dim(d, (9.75, -sd), (9.75, 0.0), '%.1f m' % sd)
    F.label(d, 10.4, -sd / 2, T('土層(有効間隙率 %.1f。\n容量 %.1f m)' % (sy, sd * sy),
                                'soil layer (effective\nporosity %.1f; capacity %.1f m)' % (sy, sd * sy)),
            ha='left', va='center')
    cap = float(GWC_CAP[GWC_CAP > 0][0])
    F.rect(d, 6.5, -1.25, 1.0, 0.45, 'white', ec=KIND_COL['pump'], lw=1.0, zorder=5)
    F.label(d, 10.0, -1.03, T('管路(容量 %.1f m、初期に満管)' % cap, 'conduit (capacity %.1f m, full at the start)' % cap),
            ha='left', va='center')
    d.plot([7.5, 9.6], [-1.03, -1.03], color=F.TEXT2, lw=0.6, zorder=4)
    d.plot([3, 3], [-0.45, 1.25], color=KIND_COL['well'], lw=1.6, zorder=6)
    F.arrow(d, (3, 1.25), (3, 1.6), color=KIND_COL['well'], lw=1.6)
    F.label(d, 3, 1.62, T('W1(域外へ)', 'W1 (out)'), ha='center', va='bottom')
    d.plot([7.0, 7.0], [-0.8, 1.25], color=KIND_COL['pump'], lw=1.6, zorder=6)
    F.arrow(d, (7.0, 1.25), (7.0, 1.6), color=KIND_COL['pump'], lw=1.6)
    F.label(d, 7.0, 1.62, T('P1(B へ)', 'P1 (to B)'), ha='center', va='bottom')
    for x0 in (2.2, 3.8, 6.2, 7.8):
        F.arrow(d, (x0, 0.55), (x0, 0.12), color=F.FLOW, lw=1.0)
    F.label(d, 10.0, 0.35, T('浸透(Green-Ampt)', 'infiltration (Green-Ampt)'), ha='left', va='center')
    F.label(d, 10.0, 0.85, T('A・C の水 1.0 m(1 mg/L)', 'water in A and C 1.0 m (1 mg/L)'), ha='left', va='center')
    d.set_xlim(0.5, 14.6)
    d.set_ylim(-1.35, 1.95)
    d.set_xticks([1, 5, 9])
    d.spines['bottom'].set_bounds(0.5, 9.5)
    d.set_xlabel(T('i(j = %d の行)' % jr, 'i (row j = %d)' % jr))
    d.set_ylabel(T('標高 (m)', 'elevation (m)'))
    d.set_title(T('(b) 横断(j = %d。地下は模式)' % jr, '(b) Section (j = %d; subsurface schematic)' % jr))
    F.save(fig, 'setup_gw.webp')


# ---------------------------------------------------------------- 結果
def expected_dh(dh_time):
    """区画ごとの平均水深の変化の期待値 (m): 公称の流量 × 時間 ÷ 実効面積。カルバートは水位がそろう。"""
    aeff = CK.field(RES, 'A', 0) * ACELL
    h0 = CK.field(RES, 'H', 0)
    area = {}
    hmean = {}
    for r in range(4):
        for c in range(4):
            area[(r, c)] = float(CK.comp(aeff, r, c).sum())
            hmean[(r, c)] = float(CK.comp(h0, r, c).mean())
    dv = {k: 0.0 for k in area}
    for nm, kind, cin, cout, q in ST:
        ka = comp_of(*cin[0])
        if kind == 'culvert':
            kb = comp_of(*cout[0])
            v = (hmean[ka] - hmean[kb]) * area[ka] * area[kb] / (area[ka] + area[kb])
            dv[ka] -= v
            dv[kb] += v
            continue
        dv[ka] -= q * dh_time
        if cout:
            dv[comp_of(*cout[0])] += q * dh_time
    return {k: dv[k] / area[k] for k in area}


def conc_range(d, k):
    c = CK.field(d, 'C', k)
    h = CK.field(d, 'H', k)
    w = h > 1e-3
    return float(c[w].min()), float(c[w].max())


def gw_range(d, k):
    cg = CK.field(d, 'Cg', k)
    hg = CK.field(d, 'Hg', k)
    w = hg > 1e-3
    r = cg[w] / hg[w]
    return float(r.min()), float(r.max())


def tank_conc(d, k, i, j):
    hrs = float(CK.field(d, 'Hrs', k)[j - 1, i - 1])
    row = [r for r in CK.ledger_rows(d) if abs(r['time_s'] - k * 3600.0) < 1e-6][0]
    return row['mass_rs_g'] / (hrs * ACELL)


def closure(d):
    rows = CK.ledger_rows(d)
    ms = ('mass_surface_g', 'mass_gw_g', 'mass_pool_g', 'mass_dam_g', 'mass_rs_g')
    ins = ('in_point_g', 'in_area_g', 'in_map_g', 'in_rain_g', 'in_gwc_g', 'in_bldup_g', 'in_edge_g', 'in_stage_g')
    outs = ('decay_g', 'to_gwc_g', 'out_sea_g', 'out_edge_g', 'out_stage_g', 'out_intake_g')
    m0 = sum(rows[0][c] for c in ms)
    return max(abs(m0 + sum(v[c] for c in ins) - sum(v[c] for c in outs) - sum(v[c] for c in ms)) / m0
               for v in rows)


def intake_rel(d):
    s = CK.log_s_total(d)
    vol = (s[0][1] - s[-1][1]) * AREA
    return abs(CK.ledger_rows(d)[-1]['out_intake_g'] - vol) / vol


def gwc_rel(d, k):
    dv = float((CK.field(d, 'Hgc', 0) - CK.field(d, 'Hgc', k)).sum()) * ACELL
    got = [r for r in CK.ledger_rows(d) if abs(r['time_s'] - k * 3600.0) < 1e-6][0]['in_gwc_g']
    return abs(got - dv) / dv


def sci(v):
    """'+1.3e-5' のような短い指数表記(0 は '0')。"""
    if v == 0:
        return '0'
    m, e = ('%+.1e' % v).split('e')
    return '%se%d' % (m.replace('-', '−'), int(e))


def result():
    fig = F.plt.figure(figsize=(11.0, 9.0))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.08], height_ratios=[1.15, 1.0], hspace=0.42, wspace=0.55)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])
    kf = 2                                     # 判定に使う最後の分布(2 時間後)
    tsec = kf * dur(P['dt_file_c'][()][0])

    # (a) param.txt の地表の濃度の 1 からのずれ
    cc = CK.field(RES, 'C', kf)
    hh = CK.field(RES, 'H', kf)
    wet = hh > 1e-3
    dev = np.where(wet, cc - 1.0, np.nan)
    cmap = LinearSegmentedColormap.from_list('div', [F.SERIES[0], '#f3f2ef', F.SERIES[7]])
    cmap.set_bad(F.HIGH)
    lim = 1e-4
    im = a.imshow(dev, cmap=cmap, vmin=-lim, vmax=lim, extent=(0.5, N + 0.5, N + 0.5, 0.5), interpolation='nearest')
    for r in range(4):
        for c_ in range(4):
            a.text(4 * c_ + 1.65, 4 * r + 1.7, NAMES[r][c_], fontsize=8, color=F.TEXT, ha='left', va='top')
    a.set_xticks([1, 5, 9, 13, 17])
    a.set_yticks([1, 5, 9, 13, 17])
    a.set_xlabel('i')
    a.set_ylabel(T('j(南へ)', 'j (southward)'))
    cb = fig.colorbar(im, ax=a, fraction=0.046, pad=0.03, ticks=[-1e-4, -5e-5, 0.0, 5e-5, 1e-4])
    cb.ax.set_yticklabels(['−1e-4', '−5e-5', '0', '+5e-5', '+1e-4'])
    cb.set_label(T('濃度 − 1 (mg/L)', 'concentration − 1 (mg/L)'))
    lo, hi = float(np.nanmin(dev)), float(np.nanmax(dev))
    F.note(a, 0.5, N + 3.3, T('水のあるセル %d: %s 〜 %s(判定 1 の許容 ±1e-3)\n灰色は壁' % (int(wet.sum()), sci(lo), sci(hi)),
                              '%d wet cells: %s to %s (criterion 1: ±1e-3)\ngrey: walls' % (int(wet.sum()), sci(lo), sci(hi))),
           ha='left', va='top', fontsize=7.5)
    a.set_title(T('(a) param.txt の 2 時間後の地表の濃度', '(a) param.txt, surface concentration at 2 h'))

    # (b) 区画の平均水深の変化(判定 5)と、公称の流量からの期待値
    h0 = CK.field(RES, 'H', 0)
    exp = expected_dh(tsec)
    order = [(r, c_) for r in range(4) for c_ in range(4)]
    y = np.arange(len(order))
    got = [float(CK.comp(hh, r, c_).mean() - CK.comp(h0, r, c_).mean()) for (r, c_) in order]
    b.barh(y, got, height=0.62, color=F.SERIES[0], label=T('計算', 'computed'),
           zorder=3)
    b.plot([exp[k] for k in order], y, ls='none', marker='|', ms=13, mew=2.0, color=F.THEORY,
           label=T('期待値(公称の流量)', 'expected (nominal flows)'), zorder=4)
    for x0 in (-DH_MIN, DH_MIN):
        b.axvline(x0, color=F.TEXT2, lw=0.9, ls=(0, (3, 2)), zorder=2)
    b.axvline(0, color=F.TEXT2, lw=0.6, zorder=2)
    F.note(b, DH_MIN + 0.02, -0.75, T('判定 5 のしきい値 ±%.2f m' % DH_MIN, 'criterion 5 threshold ±%.2f m' % DH_MIN),
           ha='left', va='center', fontsize=7.5)
    b.set_yticks(y)
    b.set_yticklabels([NAMES[r][c_] for (r, c_) in order])
    b.invert_yaxis()
    b.set_xlim(-0.65, 1.05)
    b.set_ylim(len(order) - 0.4, -1.3)
    b.set_xlabel(T('2 時間の水深の変化 (m)', 'change of the depth over 2 h (m)'))
    b.set_title(T('(b) 区画の水深の変化', '(b) Depth change of the compartments'))
    b.legend(loc='lower right')
    F.grid(b, axis='x')

    # (c) 濃度の検定の範囲(判定 1・2・6)
    rows = []
    for k in (1, 2):
        rows.append((T('param.txt 地表 %d 時間' % k, 'param.txt surface %d h' % k), conc_range(RES, k), 0))
    rows.append((T('param.txt ため池 2 時間', 'param.txt pond 2 h'), (tank_conc(RES, 2, 3, 11),) * 2, 0))
    for k in (1, 2):
        rows.append((T('param_gw.txt 地表 %d 時間' % k, 'param_gw.txt surface %d h' % k), conc_range(RES_GW, k), 1))
    for k in (1, 2):
        rows.append((T('param_gw.txt 地下 %d 時間' % k, 'param_gw.txt groundwater %d h' % k), gw_range(RES_GW, k), 1))
    F.band(c, -TOL_C, TOL_C, label=T('許容 ±1e-3', 'tolerance ±1e-3'), axis='x')
    c.axvline(0, color=F.THEORY, lw=0.9, zorder=2)
    for n, (lab, (lo, hi), s) in enumerate(rows):
        c.plot([lo - 1, hi - 1], [n, n], color=F.SERIES[s], lw=2.2, solid_capstyle='round', zorder=3)
        c.plot([lo - 1, hi - 1], [n, n], ls='none', marker='o', ms=4.5, color=F.SERIES[s], zorder=4)
        txt = sci(lo - 1) if abs(hi - lo) < 1e-9 else sci(lo - 1) + T(' 〜 ', ' to ') + sci(hi - 1)
        F.note(c, 4.6e-4, n, txt, ha='left', va='center', fontsize=7.5)
    c.set_yticks(range(len(rows)))
    c.set_yticklabels([r[0] for r in rows])
    c.invert_yaxis()
    c.set_xlim(-1.15e-3, 1.15e-3)
    c.set_xticks([-1e-3, -5e-4, 0, 5e-4, 1e-3])
    c.set_xticklabels(['−1e-3', '−5e-4', '0', '5e-4', '1e-3'])
    c.set_xlabel(T('濃度 − 1 (mg/L)。線は最小〜最大', 'concentration − 1 (mg/L); line: min to max'))
    c.set_title(T('(c) 濃度の検定(判定 1・2・6)', '(c) Concentration checks (criteria 1, 2, 6)'))
    c.legend(handles=[Patch(fc=F.BAND, ec='none'), Line2D([], [], color=F.SERIES[0], lw=2.2),
                      Line2D([], [], color=F.SERIES[1], lw=2.2)],
             labels=[T('許容 ±1e-3', 'tolerance ±1e-3'), 'param.txt', 'param_gw.txt'],
             loc='upper left', bbox_to_anchor=(0.0, -0.2), ncol=3)
    F.grid(c, axis='x')

    # (d) 台帳の検定の相対誤差(判定 3・4・7)
    floor = 1e-15
    items = [(T('param.txt 閉合', 'param.txt closure'), closure(RES), 1e-6, 0),
             (T('param.txt out_intake_g', 'param.txt out_intake_g'), intake_rel(RES), TOL_INTAKE['param.txt'], 0),
             (T('param_gw.txt 閉合', 'param_gw.txt closure'), closure(RES_GW), 1e-6, 1),
             (T('param_gw.txt out_intake_g', 'param_gw.txt out_intake_g'), intake_rel(RES_GW),
              TOL_INTAKE['param_gw.txt'], 1),
             (T('param_gw.txt in_gwc_g', 'param_gw.txt in_gwc_g'), gwc_rel(RES_GW, 2), 1e-6, 1)]
    for n, (lab, v, tol, s) in enumerate(items):
        d.barh(n, np.log10(tol) - np.log10(floor), left=np.log10(floor), height=0.6, color=F.BAND, zorder=1)
        vv = max(v, 3 * floor)
        d.plot([np.log10(vv)], [n], 'o', ms=6.5, color=F.SERIES[s], zorder=4)
        F.note(d, np.log10(tol) + 0.25, n, ('%.1e' % v if v > 0 else T('0(印字の桁で)', '0 (in print)'))
               + T('(許容 1e%d)' % round(np.log10(tol)), ' (tol. 1e%d)' % round(np.log10(tol))),
               ha='left', va='center', fontsize=7.5)
    d.set_yticks(range(len(items)))
    d.set_yticklabels([it[0] for it in items])
    d.invert_yaxis()
    d.set_xlim(np.log10(floor), 1.6)
    d.set_xticks(range(-15, 1, 3))
    d.set_xticklabels(['1e%d' % e for e in range(-15, 1, 3)])
    d.set_xlabel(T('相対誤差(0 は 3e-15 に描く)', 'relative error (zero drawn at 3e-15)'))
    d.set_title(T('(d) 台帳の検定(判定 3・4・7)', '(d) Ledger checks (criteria 3, 4, 7)'))
    d.legend(handles=[Patch(fc=F.BAND, ec='none'), Line2D([], [], ls='none', marker='o', color=F.SERIES[0]),
                      Line2D([], [], ls='none', marker='o', color=F.SERIES[1])],
             labels=[T('許容(行ごと)', 'tolerance (per row)'), 'param.txt', 'param_gw.txt'],
             loc='upper left', bbox_to_anchor=(0.0, -0.2), ncol=3)
    F.grid(d, axis='x')
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    setup_gw()
    if os.path.exists(os.path.join(RES_GW, 'wq.csv')):
        result()
    else:
        print(T('result_gw/wq.csv がありません。先に ./Run.sh を実行してください(配置図だけ描きました)',
                'result_gw/wq.csv not found; run ./Run.sh first (only the setup figure was drawn)'))
