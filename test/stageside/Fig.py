#!/usr/bin/env python3
"""test/stageside の図: 境界として与えたセルの列(水位規定セル・湧き出し・海のセル)を通る水と、側方 Neumann の辺。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)・figs/turn.webp(行と列を入れ替えた水の山)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は設定(param_s3.txt・param_q3.txt・param_t3.txt・param_r3.txt)と検定(Check_stageside.py)の定数・河床の式から描く。結果図は ./Run.sh の結果(result_<構成>/ の単精度の
バイナリ H・u・v の 9998 = 60 分と u0002 = 40 分)を、検定と同じ関数で読み、同じ量(縦断の水位とエネルギー水頭、40 分と
60 分の流速の差、行の間の差、規則の違う 2 構成の差)を描く。色は東端の列の種類(s・q・t・r)で分ける。水の山の図は、
make_stageside.py の底と初期の水位の式と、result_mx4/・result_my4/ の 60 秒の H・u・v から描く。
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
import Check_stageside as ck  # noqa: E402
import make_stageside as mk  # noqa: E402

os.chdir(HERE)            # Check_stageside.read は result_<構成>/ を相対パスで読む

CONFIGS = tuple(c for c, _ in ck.CONFIGS)
GROUPS = ('s', 'q', 't', 'r')                       # 東端の列の種類(どれも、規則の違う 3・4 の 2 構成)
COL = {g: F.SERIES[n] for n, g in enumerate(GROUPS)}
NAME = {'s': T('s(水位規定セルから)', 's (from stage cells)'),
        'q': T('q(湧き出しから)', 'q (from a source)'),
        't': T('t(海から流れ込む)', 't (from the sea)'),
        'r': T('r(海へ流れ出す)', 'r (into the sea)')}
FLOOR = 1e-10             # 対数軸で 0 を描く高さ
SEA = '#8fb9ea'           # 海のセル(配置図)


def param(name):
    """param_<name>.txt の「キー = 値」を辞書で返す(コメントを除く。添字付きのキーは、そのまま)"""
    out = {}
    for line in open(os.path.join(HERE, 'param_%s.txt' % name)):
        line = line.split('!')[0].strip()
        m = re.match(r'([A-Za-z_][\w(),:]*)\s*=\s*(.+)$', line)
        if m:
            out[m.group(1).replace(' ', '')] = m.group(2).strip().strip("'")
    return out


PS, PQ, PT, PR = (param(g + '3') for g in GROUPS)
NX, NY = int(PS['nx']), int(PS['ny'])
DX = float(PS['dx'])
ETA_S = float(PS['stage_eta(1)'])
ETA_T = float(PT['tival(1:2,2)'].split(',')[1])
ETA_R = float(PR['tival(1:2,2)'].split(',')[1])
Q_SRC = float(PQ['src_val(:,2,1)'].split(',')[1])
XC = (np.arange(NX) + 0.5) * DX
ZB = np.array([ck.bed(i) for i in range(NX)])


def plan(a, west, title, given, sides, flow):
    """平面(南北は 3 倍に引き伸ばす)。west = True なら西端の列も与えたセル(r)。flow = +1 で東向き"""
    ys = 3.0
    L, W = NX * DX, NY * DX
    F.rect(a, 0, 0, L, W * ys, F.WATER)
    F.rect(a, L - DX, 0, DX, W * ys, SEA if west else F.WINDOW, ec=F.TEXT, lw=1.0, zorder=2)
    if west:
        F.rect(a, 0, 0, DX, W * ys, F.WINDOW, ec=F.TEXT, lw=1.0, zorder=2)
        a.plot([0, 0], [-DX * ys, (W + DX) * ys], color=F.WALL, lw=3.0, zorder=4)
    for j in range(1, NY):
        a.plot([0, L], [j * DX * ys] * 2, color='white', lw=0.4, zorder=1.5)
    for i in range(1, NX):
        a.plot([i * DX] * 2, [0, W * ys], color='white', lw=0.3, zorder=1.5)
    # 側方 Neumann の辺の外の鏡像の行(破線)
    for y0 in (W * ys, -DX * ys):
        F.rect(a, 0, y0, L, DX * ys, F.WATER, alpha=0.35, ec=F.TEXT2, lw=0.6, ls=(0, (3, 2)), zorder=1)
    a.plot([L, L], [-DX * ys, (W + DX) * ys], color=F.WALL, lw=3.0, zorder=4)
    x0, x1 = (L - 40, L - 140) if flow < 0 else (L - 150, L - 50)
    for yy in (0.3, 0.7):
        F.arrow(a, (x0, W * ys * yy), (x1, W * ys * yy), lw=1.4)
    F.label(a, L - 160, W * ys * 0.5, T('西へ流れる', 'flows west') if flow < 0 else T('東へ流れる', 'flows east'),
            ha='right', va='center')
    F.label(a, L + 8, W * ys * 0.5, T('東の辺: 壁', 'east edge:\nwall'), ha='left', va='center')
    F.label(a, -8, W * ys * 0.5, sides, ha='right', va='center')
    F.label(a, 60, (W + DX / 2) * ys, T('北の辺: 側方 Neumann(破線は辺の外の鏡像の行)',
                                         'north edge: lateral Neumann (dashed: mirrored row outside the edge)'),
            ha='left', va='center')
    F.label(a, 60, -DX / 2 * ys, T('南の辺: 側方 Neumann', 'south edge: lateral Neumann'), ha='left', va='center')
    for x, tx, txt, ha in given:
        F.arrow(a, (tx, (W + DX * 1.9) * ys), (x, W * ys - 6), color=F.TEXT2, lw=0.8)
        F.label(a, tx + (4 if ha == 'left' else -4), (W + DX * 1.9) * ys, txt, ha=ha, va='center')
    a.set_xlim(-120, L + 70)
    a.set_ylim(-DX * ys * 1.4, (W + DX * 2.7) * ys)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(title)


def setup():
    fig = F.plt.figure(figsize=(11.0, 8.0))
    gs = fig.add_gridspec(3, 2, height_ratios=[0.66, 0.66, 1.0], width_ratios=[1.45, 1.0], hspace=0.28, wspace=0.16)
    a0 = fig.add_subplot(gs[0, :])
    a1 = fig.add_subplot(gs[1, :])
    b = fig.add_subplot(gs[2, 0])
    c = fig.add_subplot(gs[2, 1])
    L, W = NX * DX, NY * DX

    # (a) 東端の列から西へ流れる構成(s・q・t)
    plan(a0, False, T('(a) s・q・t: 平面(幅 %.0f m = %d 行、長さ %.0f m = %d 列。南北は 3 倍に引き伸ばして描く)' % (W, NY, L, NX),
                      '(a) s, q, t: plan (width %.0f m = %d rows, length %.0f m = %d columns; north–south stretched 3 times)'
                      % (W, NY, L, NX)),
         [(L - DX / 2, L - 70,
           T('東端の 1 列: 水位規定セル +%.1f m(s)、湧き出し %.0f m³/s(q)、海のセル(潮位 +%.1f m。t)' % (ETA_S, Q_SRC, ETA_T),
             'east column: stage cells +%.1f m (s), source %.0f m³/s (q) or sea cells at +%.1f m (t)'
             % (ETA_S, Q_SRC, ETA_T)), 'right')],
         T('西の辺: 長波放射\n(基準水位 0)', 'west edge:\nradiation\n(level 0)'), -1)
    # (b) 西端の湧き出しから東の海へ流れる構成(r)
    plan(a1, True, T('(b) r: 平面(水路は (a) と同じ)', '(b) r: plan (same channel as (a))'),
         [(L - DX / 2, L - 40, T('東端の 1 列: 海のセル(潮位 %.0f m のまま)' % ETA_R,
                                 'east column: sea cells (level kept at %.0f m)' % ETA_R), 'right'),
          (DX / 2, 40, T('西端の 1 列: 湧き出し %.0f m³/s' % Q_SRC, 'west column: source %.0f m³/s' % Q_SRC), 'left')],
         T('西の辺: 壁', 'west edge:\nwall'), 1)

    # (c) 縦断(初期の静水と、与えた水位)
    F.section(b, XC, ZB, eta=np.zeros(NX), zmin=-3.6, cells=False)
    b.plot([L - DX, L], [ETA_S, ETA_S], color=F.SERIES[0], lw=2.2, zorder=6)
    F.arrow(b, (L - 60, ETA_S + 0.42), (L - DX, ETA_S + 0.03), color=F.TEXT2, lw=0.8)
    F.label(b, L - 62, ETA_S + 0.42, T('規定水位 +%.1f m(s)・潮位 +%.1f m(t)' % (ETA_S, ETA_T),
                                       'stage +%.1f m (s), sea level +%.1f m (t)' % (ETA_S, ETA_T)), ha='right',
            va='center')
    F.label(b, 260, 0.25, T('初期: 静水(水位 0)', 'initial: still water (level 0)'), ha='center', va='bottom')
    F.label(b, 40, ZB[0] - 0.35, T('河床 %.1f m' % ck.bed(-0.5), 'bed %.1f m' % ck.bed(-0.5)), ha='left', va='top')
    F.label(b, L - 40, ZB[-1] - 0.35, T('%.1f m' % ck.bed(NX - 0.5), '%.1f m' % ck.bed(NX - 0.5)), ha='right',
            va='top')
    b.set_xlim(0, L)
    b.set_ylim(-3.6, 1.0)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(c) 縦断: 河床は一様に上がる(粗度 %s、Δt = %s s、%d 分)' % (PS['rn0'], PS['dt'], int(float(PS['tt'])) // 60),
                  '(c) Profile: the bed rises uniformly (n = %s, Δt = %s s, %d min)' % (PS['rn0'], PS['dt'],
                                                                                   int(float(PS['tt'])) // 60)))
    F.grid(b)

    # (d) 北東の角の拡大: 与えたセルの列と、側方 Neumann の辺の外の鏡像
    i0 = NX - 3
    for j in range(0, 4):                   # j = 0 は辺の外の鏡像の行(行 1 の写し)
        for i in range(i0, NX + 1):
            given = (i == NX)
            fc = F.WINDOW if given else F.WATER
            y = -j
            if j == 0:
                F.rect(c, i - 1, 0, 1, 1, fc, ec=F.TEXT2, lw=0.8, ls=(0, (3, 2)), alpha=0.55, zorder=1)
            else:
                F.rect(c, i - 1, y, 1, 1, fc, ec='white', lw=1.0, zorder=1)
    c.plot([i0 - 1, NX], [0, 0], color=F.TEXT2, lw=1.4, zorder=4)
    c.plot([NX, NX], [-3, 1], color=F.WALL, lw=3.0, zorder=4)
    for jj in (-0.5, -1.5, -2.5):
        F.arrow(c, (NX - 0.65, jj), (NX - 1.35, jj), lw=1.3)
    F.arrow(c, (NX - 0.65, 0.5), (NX - 1.35, 0.5), lw=1.0, color=F.TEXT2)
    # 辺を横切る斜めの面: 行 1 のセルと、辺の外(鏡像)の与えたセルの間
    c.plot([NX - 1.5, NX - 0.5], [-0.5, 0.5], color=F.TEXT, lw=1.2, ls=(0, (4, 2)), marker='o', ms=4, zorder=5)
    F.label(c, i0 - 0.95, 0.5, T('辺の外: 行 1 の鏡像', 'outside:\nmirror of row 1'), ha='left', va='center',
            fontsize=T(8, 7.5))
    F.label(c, i0 - 0.95, -0.04, T('側方 Neumann の辺\n(境界面)', 'lateral Neumann\nedge (boundary\nface)'), ha='left',
            va='top', fontsize=7.5)
    F.note(c, NX - 0.5, -3.25, T('列 %d\n(与えたセル)' % NX, 'col. %d\n(given)' % NX), ha='center', va='top',
           color=F.TEXT, fontsize=T(8, 7))
    F.note(c, NX - 1.5, -3.25, T('列 %d' % (NX - 1), 'col. %d' % (NX - 1)), ha='center', va='top', color=F.TEXT,
           fontsize=T(8, 7))
    F.note(c, NX + 0.12, -1.5, T('壁', 'wall'), ha='left', va='center', color=F.TEXT)
    c.set_xlim(i0 - 1.05, NX + 0.7)
    c.set_ylim(-4.1, 1.15)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(d) 北東の角の拡大: 境界面(破線は斜めの面)も\n内部の面と同じ式で、辺の外は鏡像のセルを読む\n(与えたセルの水位と印も)',
                  '(d) North-east corner: boundary faces (dashed: a\ndiagonal one) use the interior equations and read\n'
                  'the mirror cell outside, also for a given cell'), fontsize=9)
    F.save(fig, 'setup.webp')


def load(c):
    """(水深 H, u, v の 60 分, u の 40 分) を [行][列] の配列で。ないなら None"""
    vals = [ck.read(c, 'H', '9998'), ck.read(c, 'u', '9998'), ck.read(c, 'v', '9998'), ck.read(c, 'u', '0002')]
    if None in vals:
        return None
    return [np.array(v, float) for v in vals]


def result():
    R = {c: load(c) for c in CONFIGS}
    j = NY // 2 - 1                            # 検定が値を印字する行(4 行目)
    ncol = {g: NX if g in 'sq' else NX - 1 for g in GROUPS}      # t・r の東端の列は海のセル(解かない)
    eta = {g: ZB + R[g + '4'][0][j] for g in GROUPS}
    head = {g: eta[g] + R[g + '4'][1][j] ** 2 / (2 * ck.G) for g in GROUPS}
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], hspace=0.46, wspace=0.32)
    a, r, b = (fig.add_subplot(gs[0, k]) for k in range(3))
    cs = [fig.add_subplot(gs[1, k]) for k in range(3)]

    # (a) s・q・t の縦断の水位
    for g, lw, ls in (('s', 3.0, '-'), ('q', 2.0, '-'), ('t', 1.3, (0, (4, 2)))):
        a.plot(XC[:ncol[g]], eta[g][:ncol[g]], color=COL[g], lw=lw, ls=ls, label=NAME[g])
    a.axhline(ETA_S, color=F.THEORY, lw=0.8, ls=(0, (2, 2)))
    F.label(a, 20, ETA_S + 0.0008, T('規定水位(s)・潮位(t) +%.1f m' % ETA_S, 'stage (s), sea level (t) +%.1f m' % ETA_S),
            ha='left', va='bottom')
    a.set_ylim(0.185, 0.235)
    a.legend(loc='upper left', fontsize=7.5)
    a.set_title(T('(a) 60 分の水位(4 行目): s・q・t', '(a) Water level at 60 min (row 4): s, q, t'))

    # (b) r の縦断の水位
    r.plot(XC[:ncol['r']], eta['r'][:ncol['r']], color=COL['r'], lw=2.0, label=NAME['r'])
    r.axhline(ETA_R, color=F.THEORY, lw=0.8, ls=(0, (2, 2)))
    F.label(r, 20, ETA_R + 0.0008, T('東の海の潮位 %.0f m' % ETA_R, 'level of the sea in the east %.0f m' % ETA_R), ha='left',
            va='bottom')
    r.set_ylim(-0.005, 0.06)
    r.legend(loc='upper right', fontsize=7.5)
    r.set_title(T('(b) 60 分の水位(4 行目): r', '(b) Water level at 60 min (row 4): r'))
    for ax in (a, r):
        ax.set_xlim(0, NX * DX)
        ax.set_xlabel('x (m)')
        ax.set_ylabel(T('水位 (m)', 'water level (m)'))
        F.grid(ax)

    # (c) 東端の近く: 水位とエネルギー水頭
    n0 = NX - 8
    for g, lw in (('s', 2.6), ('q', 1.6), ('t', 1.2)):
        xs, es = F.steps(XC[n0:ncol[g]], eta[g][n0:ncol[g]])
        b.plot(xs, es, color=COL[g], lw=lw, label=T('%s の水位' % g, '%s: level' % g))
        b.plot(XC[n0:NX - 1], head[g][n0:NX - 1], color=COL[g], lw=1.0, ls=(0, (4, 2)), marker='o', ms=3,
               label=T('%s のエネルギー水頭' % g, '%s: energy head' % g))
    b.axhline(ETA_S, color=F.THEORY, lw=0.8, ls=(0, (2, 2)))
    e119 = head['s'][NX - 2]
    F.dim(b, (XC[NX - 2] - 1.5, ETA_S), (XC[NX - 2] - 1.5, e119), '', color=F.TEXT)
    F.label(b, XC[NX - 2] - 3.0, ETA_S + 0.35 * (e119 - ETA_S), 's: +%.4f m' % (e119 - ETA_S), ha='right',
            va='center')
    b.set_xlim(XC[n0] - DX / 2, NX * DX)
    b.set_ylim(0.195, 0.262)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('高さ (m)', 'height (m)'))
    b.set_title(T('(c) 東端の近く(列 %d〜%d)' % (n0 + 1, NX), '(c) Near the east end (columns %d–%d)' % (n0 + 1, NX)))
    F.grid(b)
    b.legend(loc='upper left', ncol=2, fontsize=7, columnspacing=1.0)

    def logax(ax, tol, title, ylabel, top=1e-3):
        ax.set_yscale('log')
        ax.set_ylim(FLOOR / 3, top)
        F.band(ax, FLOOR / 3, tol)
        ax.axhline(tol, color=F.TEXT2, lw=0.8)
        ax.set_xlim(0, NX * DX)
        ax.set_xlabel('x (m)')
        ax.set_ylabel(ylabel)
        ax.set_title(title, fontsize=9)
        F.grid(ax)

    def pair(g, f):
        """列ごとの量 f(構成) を、規則の違う 2 構成の大きい方で"""
        return np.maximum(np.maximum(f(g + '3'), f(g + '4')), FLOOR)

    # (d) 定常: 40 分と 60 分の流速の差(列ごとの、行の最大)
    c0 = cs[0]
    for g in GROUPS:
        c0.plot(XC, pair(g, lambda c: np.max(np.abs(R[c][1] - R[c][3]), axis=0)), color=COL[g], lw=1.0, label=g)
    logax(c0, ck.TOL_STEADY, T('(d) 判定 2: 40 分と 60 分の流速の差\n(灰の帯: < %.0e m/s。r は破線の %.0e まで)'
                               % (ck.TOL_STEADY, ck.TOL_STEADY_R),
                               '(d) Item 2: velocity change 40 → 60 min\n(grey: < %.0e m/s; r: up to the dashed %.0e)'
                               % (ck.TOL_STEADY, ck.TOL_STEADY_R)),
          T('差の最大 (m/s)', 'max difference (m/s)'), top=2e-2)
    c0.axhline(ck.TOL_STEADY_R, color=COL['r'], lw=1.0, ls=(0, (4, 2)))
    c0.legend(loc='upper left', ncol=4, fontsize=7.5)

    # (e) 岸沿いに一様: 行の間の差(u・h)と |v|(列ごと)
    c1 = cs[1]
    c1.axvspan(0, (ck.I_UNI - 1) * DX, color=F.WINDOW, lw=0, zorder=0.5)     # 判定の外の列(帯の上に塗る)
    for g in GROUPS:
        c1.plot(XC, pair(g, lambda c: np.maximum(np.ptp(R[c][1], axis=0),
                                                 np.maximum(np.ptp(R[c][0], axis=0), np.max(np.abs(R[c][2]), axis=0)))),
                color=COL[g], lw=1.0, label=g)
    logax(c1, ck.TOL_UNI, T('(e) 判定 3: 行の間の差 u・h と |v| の大きい方\n(灰の帯: < %.0e。黄は判定の外の列 1〜%d)'
                            % (ck.TOL_UNI, ck.I_UNI - 1),
                            '(e) Item 3: row spread of u, h; |v|\n(grey: < %.0e; yellow: cols '
                            '1–%d not judged)' % (ck.TOL_UNI, ck.I_UNI - 1)),
          T('列ごとの最大 (m/s・m)', 'max per column (m/s, m)'))
    c1.legend(loc='upper right', ncol=4, fontsize=7.5)

    # (f) 規則の違う 2 構成の差(水深と流速の大きい方)
    c2 = cs[2]
    for g in GROUPS:
        d = [np.max(np.abs(R[g + '4'][k] - R[g + '3'][k]), axis=0) for k in (0, 1)]
        c2.plot(XC, np.maximum(np.maximum(d[0], d[1]), FLOOR), color=COL[g], lw=1.0, label='%s4 − %s3' % (g, g))
    logax(c2, ck.TOL_SAME, T('(f) 判定 4: 4 つの値と古い値の差\n(h と u の大きい方。灰の帯: < %.0e)' % ck.TOL_SAME,
                             '(f) Item 4: four values minus old values\n(larger of h and u; grey: < %.0e)' % ck.TOL_SAME),
          T('列ごとの最大 (m・m/s)', 'max per column (m, m/s)'))
    c2.legend(loc='upper left', ncol=2, fontsize=7.5)
    for ax in cs:
        F.note(ax, 0.99, 0.02, T('0 は下端に描く', 'zeros drawn at the bottom'), transform=ax.transAxes, ha='right',
               va='bottom')
    F.save(fig, 'result.webp')


def turn():
    """水の山の 2 構成: 上は底と初期の水位、下は 60 秒の水位と流速。左は mx4、右は行と列を入れ替えた my4"""
    zb, h0 = (np.array(a) for a in mk.mound())
    dx = mk.DX
    tag = ck.MTAGS[1]                        # 60 秒
    fig = F.plt.figure(figsize=(9.0, 9.4), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, width_ratios=[mk.MX, mk.MY])
    ims = [None, None]
    for k, (c, z, h) in enumerate((('mx4', zb, h0), ('my4', zb.T, h0.T))):
        ny, nx = z.shape
        ext = [0, nx * dx, ny * dx, 0]       # 行 1 が北(上)
        x, y = (np.arange(nx) + 0.5) * dx, (np.arange(ny) + 0.5) * dx
        H, u, v = (np.array(ck.read(c, q, tag, nx, ny)) for q in 'Huv')
        a, b = fig.add_subplot(gs[0, k]), fig.add_subplot(gs[1, k])
        ims[0] = a.imshow(z, extent=ext, cmap='Greys_r', vmin=-2.4, vmax=-0.7, interpolation='nearest')
        cs = a.contour(x, y, z + h, levels=[0.1, 0.3, 0.5], colors=F.WATER_LINE, linewidths=1.4)
        a.clabel(cs, fmt='%.1f', fontsize=8)
        a.set_title(T('(%s) %s: 底の高さと、初期の水位(青い線、m)', '(%s) %s: bed and initial level (blue, m)') % ('ab'[k], c))
        ims[1] = b.imshow(z + H, extent=ext, cmap='RdBu_r', vmin=-0.3, vmax=0.3, interpolation='nearest')
        s = 2
        q = b.quiver(x[::s], y[::s], u[::s, ::s], v[::s, ::s], color=F.TEXT, angles='xy', scale=9.0, width=0.004)
        b.quiverkey(q, 0.86, 1.03, 0.5, '0.5 m/s', labelpos='E', fontproperties={'size': 8})
        b.set_title(T('(%s) %s: 60 秒の水位と流速', '(%s) %s: level, velocity at 60 s') % ('cd'[k], c))
        for ax in (a, b):
            ax.set_aspect('equal')
            ax.set_xlim(0, nx * dx)
            ax.set_ylim(ny * dx, 0)
            for sp in ax.spines.values():    # 4 辺とも側方 Neumann(破線)
                sp.set_visible(True)
                sp.set_linestyle((0, (4, 3)))
                sp.set_color(F.TEXT)
                sp.set_linewidth(1.2)
            ax.set_xlabel('x (m)')
            ax.set_ylabel(T('y (m、南向き)', 'y (m, southward)'))
    fig.colorbar(ims[0], ax=fig.axes[0:4:2], shrink=0.75, label=T('底の高さ (m)', 'bed elevation (m)'))
    fig.colorbar(ims[1], ax=fig.axes[1:4:2], shrink=0.75, label=T('水位 (m)', 'water level (m)'))
    F.save(fig, 'turn.webp')


if __name__ == '__main__':
    setup()
    if all(os.path.exists(os.path.join(HERE, 'result_%s' % c)) for c in CONFIGS):
        result()
    if all(os.path.exists(os.path.join(HERE, 'result_%s' % c)) for c in ('mx4', 'my4')):
        turn()
