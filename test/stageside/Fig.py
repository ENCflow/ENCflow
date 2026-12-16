#!/usr/bin/env python3
"""test/stageside の図: 境界として与えたセルの列(水位規定セル・湧き出し)から流れ出す水と、側方 Neumann の辺。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は設定(param_s3.txt・param_q3.txt)と検定(Check_stageside.py)の定数・河床の式から描く(make_stageside.py は
import すると地形を印字するので使わない)。結果図は ./Run.sh の結果(result_<構成>/ の単精度のバイナリ H・u・v の
9998 = 60 分と u0002 = 40 分)を、検定と同じ関数で読み、同じ量(縦断の水位とエネルギー水頭、40 分と 60 分の流速の差、
行の間の差、規則の違う 2 構成の差)を描く。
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

os.chdir(HERE)            # Check_stageside.read は result_<構成>/ を相対パスで読む

CONFIGS = ('s3', 's4', 'q3', 'q4')
COL = {c: F.SERIES[n] for n, c in enumerate(CONFIGS)}
NAME = {'s3': T('s3(水位規定・古い値)', 's3 (stage, old values)'),
        's4': T('s4(水位規定・4 つの値)', 's4 (stage, four values)'),
        'q3': T('q3(湧き出し・古い値)', 'q3 (source, old values)'),
        'q4': T('q4(湧き出し・4 つの値)', 'q4 (source, four values)')}
FLOOR = 1e-10             # 対数軸で 0 を描く高さ


def param(name):
    """param_<name>.txt の「キー = 値」を辞書で返す(コメントを除く。添字付きのキーは、そのまま)"""
    out = {}
    for line in open(os.path.join(HERE, 'param_%s.txt' % name)):
        line = line.split('!')[0].strip()
        m = re.match(r'([A-Za-z_][\w(),:]*)\s*=\s*(.+)$', line)
        if m:
            out[m.group(1).replace(' ', '')] = m.group(2).strip().strip("'")
    return out


PS, PQ = param('s3'), param('q3')
NX, NY = int(PS['nx']), int(PS['ny'])
DX = float(PS['dx'])
ETA_S = float(PS['stage_eta(1)'])
Q_SRC = float(PQ['src_val(:,2,1)'].split(',')[1])
T_RAMP = float(PQ['src_val(:,2,1)'].split(',')[0])
XC = (np.arange(NX) + 0.5) * DX
ZB = np.array([ck.bed(i) for i in range(NX)])


def setup():
    fig = F.plt.figure(figsize=(11.0, 6.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.62, 1.0], width_ratios=[1.45, 1.0], hspace=0.3, wspace=0.16)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])

    # (a) 平面(南北は 3 倍に引き伸ばす)
    ys = 3.0
    L, W = NX * DX, NY * DX
    F.rect(a, 0, 0, L, W * ys, F.WATER)
    F.rect(a, L - DX, 0, DX, W * ys, F.WINDOW, ec=F.TEXT, lw=1.0, zorder=2)
    for j in range(1, NY):
        a.plot([0, L], [j * DX * ys] * 2, color='white', lw=0.4, zorder=1.5)
    for i in range(1, NX):
        a.plot([i * DX] * 2, [0, W * ys], color='white', lw=0.3, zorder=1.5)
    # 側方 Neumann の辺の外の鏡像の行(破線)
    for y0 in (W * ys, -DX * ys):
        F.rect(a, 0, y0, L, DX * ys, F.WATER, alpha=0.35, ec=F.TEXT2, lw=0.6, ls=(0, (3, 2)), zorder=1)
    a.plot([L, L], [-DX * ys, (W + DX) * ys], color=F.WALL, lw=3.0, zorder=4)
    for yy in (0.3, 0.7):
        F.arrow(a, (L - 40, W * ys * yy), (L - 140, W * ys * yy), lw=1.4)
    F.label(a, L - 150, W * ys * 0.5, T('西へ流れる', 'flows west'), ha='right', va='center')
    F.label(a, L + 8, W * ys * 0.5, T('東の辺: 壁', 'east edge:\nwall'), ha='left', va='center')
    F.label(a, -8, W * ys * 0.5, T('西の辺: 長波放射\n(基準水位 0)', 'west edge:\nradiation\n(level 0)'), ha='right',
            va='center')
    F.label(a, 60, (W + DX / 2) * ys, T('北の辺: 側方 Neumann(破線は辺の外の鏡像の行)',
                                         'north edge: lateral Neumann (dashed: mirrored row outside the edge)'),
            ha='left', va='center')
    F.label(a, 60, -DX / 2 * ys, T('南の辺: 側方 Neumann', 'south edge: lateral Neumann'), ha='left', va='center')
    F.arrow(a, (L - 70, (W + DX * 1.6) * ys), (L - DX / 2, W * ys - 6), color=F.TEXT2, lw=0.8)
    F.label(a, L - 72, (W + DX * 1.6) * ys,
            T('東端の 1 列: 水位規定セル +%.1f m(s3・s4)か、湧き出し %.0f m³/s(q3・q4)' % (ETA_S, Q_SRC),
              'east column: stage cells +%.1f m (s3, s4) or source %.0f m³/s (q3, q4)' % (ETA_S, Q_SRC)),
            ha='right', va='center')
    F.dim(a, (0, -DX * ys * 2.2), (L, -DX * ys * 2.2), T('%.0f m(%d 列、Δx = %.0f m)' % (L, NX, DX),
                                                      '%.0f m (%d columns, Δx = %.0f m)' % (L, NX, DX)))
    a.set_xlim(-120, L + 70)
    a.set_ylim(-DX * ys * 3.0, (W + DX * 2.4) * ys)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面(幅 %.0f m = %d 行。南北は 3 倍に引き伸ばして描く)' % (W, NY),
                  '(a) Plan (width %.0f m = %d rows; north–south stretched 3 times)' % (W, NY)))

    # (b) 縦断(初期の静水と、規定水位)
    F.section(b, XC, ZB, eta=np.zeros(NX), zmin=-3.6, cells=False)
    b.plot([L - DX, L], [ETA_S, ETA_S], color=F.SERIES[0], lw=2.2, zorder=6)
    F.arrow(b, (L - 60, ETA_S + 0.42), (L - DX, ETA_S + 0.03), color=F.TEXT2, lw=0.8)
    F.label(b, L - 62, ETA_S + 0.42, T('規定水位 +%.1f m(s3・s4 の東端の列)' % ETA_S,
                                       'stage +%.1f m (east column of s3, s4)' % ETA_S), ha='right', va='center')
    F.label(b, 300, 0.25, T('初期: 静水(水位 0)', 'initial: still water (level 0)'), ha='center', va='bottom')
    F.label(b, 40, ZB[0] - 0.35, T('河床 %.1f m' % ck.bed(-0.5), 'bed %.1f m' % ck.bed(-0.5)), ha='left', va='top')
    F.label(b, L - 40, ZB[-1] - 0.35, T('%.1f m' % ck.bed(NX - 0.5), '%.1f m' % ck.bed(NX - 0.5)), ha='right',
            va='top')
    b.set_xlim(0, L)
    b.set_ylim(-3.6, 1.0)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 縦断: 河床は一様に上がる(粗度 %s、Δt = %s s、%d 分)' % (PS['rn0'], PS['dt'], int(float(PS['tt'])) // 60),
                  '(b) Profile: the bed rises uniformly (n = %s, Δt = %s s, %d min)' % (PS['rn0'], PS['dt'],
                                                                                   int(float(PS['tt'])) // 60)))
    F.grid(b)

    # (c) 北東の角の拡大: 与えたセルの列と、側方 Neumann の辺の外の鏡像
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
    F.label(c, i0 - 0.95, 0.5, T('辺の外: 行 1 の鏡像', 'outside: mirror of row 1'), ha='left', va='center')
    F.label(c, i0 - 0.95, -0.04, T('側方 Neumann の辺(境界面)', 'lateral Neumann edge (boundary face)'), ha='left',
            va='top', fontsize=7.5)
    F.note(c, NX - 0.5, -3.25, T('列 %d\n(与えたセル)' % NX, 'col. %d\n(given)' % NX), ha='center', va='top',
           color=F.TEXT, fontsize=8)
    F.note(c, NX - 1.5, -3.25, T('列 %d' % (NX - 1), 'col. %d' % (NX - 1)), ha='center', va='top', color=F.TEXT,
           fontsize=8)
    F.note(c, NX + 0.12, -1.5, T('壁', 'wall'), ha='left', va='center', color=F.TEXT)
    c.set_xlim(i0 - 1.05, NX + 0.7)
    c.set_ylim(-4.1, 1.15)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(c) 北東の角の拡大: 境界面も内部の面と同じ式で、\n辺の外の位置は鏡像のセルを読む(与えたセルの印も)',
                  '(c) North-east corner: boundary faces use the same\nequations as interior faces, reading the mirror cell\n'
                  'outside the edge (including the given-cell flag)'), fontsize=9)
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
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], hspace=0.42, wspace=0.3)
    a = fig.add_subplot(gs[0, :2])
    b = fig.add_subplot(gs[0, 2])
    cs = [fig.add_subplot(gs[1, k]) for k in range(3)]

    # (a) 縦断の水位とエネルギー水頭
    for c in CONFIGS:
        h, u, v, u2 = R[c]
        eta = ZB + h[j]
        head = eta + u[j] ** 2 / (2 * ck.G)
        lw, ls = (2.2, '-') if c.endswith('3') else (1.0, (0, (4, 2)))
        a.plot(XC, eta, color=COL[c], lw=lw, ls=ls, label=NAME[c])
    a.axhline(ETA_S, color=F.THEORY, lw=0.8, ls=(0, (2, 2)))
    F.label(a, 20, ETA_S + 0.001, T('規定水位 +%.1f m(s3・s4 の東端の列)' % ETA_S,
                                    'stage +%.1f m (east column of s3, s4)' % ETA_S), ha='left', va='bottom')
    a.set_xlim(0, NX * DX)
    a.set_ylim(0.185, 0.225)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('水位 (m)', 'water level (m)'))
    a.set_title(T('(a) 60 分の水位(4 行目)。4 つの値の構成(破線)は、古い値の構成(太線)に重なる',
                  '(a) Water level at 60 min (row 4)\nThe four-value runs (dashed) lie on the old-value runs (thick)'))
    F.grid(a)
    a.legend(loc='lower right', ncol=2)

    # (b) 東端の近く: 水位とエネルギー水頭
    n0 = NX - 8
    for c in ('s3', 'q3'):
        h, u, v, u2 = R[c]
        eta = ZB + h[j]
        head = eta + u[j] ** 2 / (2 * ck.G)
        xs, es = F.steps(XC[n0:], eta[n0:])
        b.plot(xs, es, color=COL[c], lw=1.6, label=T('%s の水位' % c, '%s water level' % c))
        b.plot(XC[n0:NX - 1], head[n0:NX - 1], color=COL[c], lw=1.0, ls=(0, (4, 2)), marker='o', ms=3,
               label=T('%s のエネルギー水頭' % c, '%s energy head' % c))
    b.axhline(ETA_S, color=F.THEORY, lw=0.8, ls=(0, (2, 2)))
    hs, us = R['s3'][0][j], R['s3'][1][j]
    e119 = ZB[NX - 2] + hs[NX - 2] + us[NX - 2] ** 2 / (2 * ck.G)
    F.dim(b, (XC[NX - 2] - 1.5, ETA_S), (XC[NX - 2] - 1.5, e119), '', color=F.TEXT)
    F.label(b, XC[NX - 2] - 3.0, (ETA_S + e119) / 2, '+%.4f m' % (e119 - ETA_S), ha='right', va='center')
    b.set_xlim(XC[n0] - DX / 2, NX * DX)
    b.set_ylim(0.195, 0.245)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('高さ (m)', 'height (m)'))
    b.set_title(T('(b) 東端の近く(列 %d〜%d)' % (n0 + 1, NX), '(b) Near the east end (columns %d–%d)' % (n0 + 1, NX)))
    F.grid(b)
    b.legend(loc='center left', bbox_to_anchor=(0.0, 0.66), fontsize=7)

    def logax(ax, tol, title, ylabel):
        ax.set_yscale('log')
        ax.set_ylim(FLOOR / 3, 1e-3)
        F.band(ax, FLOOR / 3, tol)
        ax.axhline(tol, color=F.TEXT2, lw=0.8)
        ax.set_xlim(0, NX * DX)
        ax.set_xlabel('x (m)')
        ax.set_ylabel(ylabel)
        ax.set_title(title, fontsize=9)
        F.grid(ax)

    # (c) 定常: 40 分と 60 分の流速の差(列ごとの、行の最大)
    c0 = cs[0]
    for c in CONFIGS:
        h, u, v, u2 = R[c]
        d = np.max(np.abs(u - u2), axis=0)
        c0.plot(XC, np.maximum(d, FLOOR), color=COL[c], lw=1.0, label=c)
    logax(c0, ck.TOL_STEADY, T('(c) 判定 2: 40 分と 60 分の流速の差\n(灰の帯: < %.0e m/s)' % ck.TOL_STEADY,
                               '(c) Item 2: velocity change 40 → 60 min\n(grey band: < %.0e m/s)' % ck.TOL_STEADY),
          T('差の最大 (m/s)', 'max difference (m/s)'))
    c0.legend(loc='upper left', ncol=2, fontsize=7)

    # (d) 岸沿いに一様: 行の間の差(u・h)と |v|(列ごと)
    c1 = cs[1]
    c1.axvspan(0, (ck.I_UNI - 1) * DX, color=F.WINDOW, lw=0, zorder=0.5)     # 判定の外の列(帯の上に塗る)
    for c in CONFIGS:
        h, u, v, u2 = R[c]
        sp = np.maximum(np.ptp(u, axis=0), np.maximum(np.ptp(h, axis=0), np.max(np.abs(v), axis=0)))
        c1.plot(XC, np.maximum(sp, FLOOR), color=COL[c], lw=1.0, label=c)
    logax(c1, ck.TOL_UNI, T('(d) 判定 3: 行の間の差 u・h と |v| の大きい方\n(灰の帯: < %.0e。黄は判定の外の列 1〜%d)'
                            % (ck.TOL_UNI, ck.I_UNI - 1),
                            '(d) Item 3: row spread of u, h; |v|\n(grey: < %.0e; yellow: cols '
                            '1–%d not judged)' % (ck.TOL_UNI, ck.I_UNI - 1)),
          T('列ごとの最大 (m/s・m)', 'max per column (m/s, m)'))
    c1.legend(loc='upper right', ncol=2, fontsize=7)

    # (e) 規則の違う 2 構成の差
    c2 = cs[2]
    for n, (p, q) in enumerate(ck.PAIRS):
        dh = np.max(np.abs(R[p][0] - R[q][0]), axis=0)
        du = np.max(np.abs(R[p][1] - R[q][1]), axis=0)
        c2.plot(XC, np.maximum(dh, FLOOR), color=F.SERIES[n], lw=1.0, label=T('%s − %s の水深' % (p, q), '%s − %s depth' % (p, q)))
        c2.plot(XC, np.maximum(du, FLOOR), color=F.SERIES[n], lw=1.0, ls=(0, (3, 2)),
                label=T('%s − %s の流速' % (p, q), '%s − %s velocity' % (p, q)))
    logax(c2, ck.TOL_SAME, T('(e) 判定 4: 4 つの値と古い値の差\n(灰の帯: < %.0e m・m/s)' % ck.TOL_SAME,
                             '(e) Item 4: four values minus old values\n(grey band: < %.0e m, m/s)' % ck.TOL_SAME),
          T('列ごとの最大 (m・m/s)', 'max per column (m, m/s)'))
    c2.legend(loc='upper left', fontsize=7)
    for ax in cs:
        F.note(ax, 0.99, 0.02, T('0 は下端に描く', 'zeros drawn at the bottom'), transform=ax.transAxes, ha='right',
               va='bottom')
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    if all(os.path.exists(os.path.join(HERE, 'result_%s' % c)) for c in CONFIGS):
        result()
