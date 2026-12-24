#!/usr/bin/env python3
"""test/uniflow の図: 乾いた地盤に挟まれた直線水路の等流と、仮想壁面に沿う一様な流れ。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)・figs/setup_wall.svg・figs/result_wall.svg(壁の構成)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)から描く。結果図は ./Run.sh の結果(result_*)を読み、
検定(Check_uniflow.py)と同じ区間(x = 400〜700 m)と同じ Manning の値で正規化する。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import NX, NY, DX, S, N, BANK, H0, Q_UNIT, X1, X2, rows, S_SC, H_SC  # noqa: E402
from make_init import WNX, WNY, WDX, WS, WT, WX1, WX2, STRIPS, strip_rows, wall_strip, wall_velocity  # noqa: E402

VN = Q_UNIT / H0                         # Manning の等流の流速 (m/s)
VN_SC = Q_UNIT / H_SC
CONF = {'0': T('振り替えなし(0)', 'no reassignment (0)'),
        '2': T('全エッジ(2)', 'all edges (2)'),
        '3': T('局所の平面から測る(3、既定)', 'local plane (3, default)')}
TAG = {'0': 'off', '2': 'on', '3': 'on3'}
COL = {'0': F.SERIES[1], '2': F.SERIES[0], '3': F.SERIES[2]}


def load(rdir, name, k=3):
    return np.loadtxt(os.path.join(HERE, rdir, '%s%04d.txt' % (name, k)))


def setup():
    fig = F.plt.figure(figsize=(11.0, 6.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.35], width_ratios=[1.15, 1.0], hspace=0.45, wspace=0.18)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])

    # (a) 平面(幅 5 セルの構成。y は 10 倍に引き伸ばして描く)
    W = 5
    j1, j2 = rows(W)
    ys = 10.0
    F.rect(a, 0, 0, NX * DX, NY * ys, F.HIGH)
    F.rect(a, 0, (NY - j2) * ys, NX * DX, W * ys, F.WATER)
    F.rect(a, X1, (NY - j2) * ys, X2 - X1, W * ys, F.WINDOW, alpha=0.9, zorder=2)
    a.plot([X1, X1], [-12, NY * ys + 12], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    a.plot([X2, X2], [-12, NY * ys + 12], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    F.label(a, (X1 + X2) / 2, (NY - j2) * ys + W * ys / 2,
            T('計測区間 x = 400〜700 m', 'measurement x = 400–700 m'), ha='center', va='center')
    F.arrow(a, (-95, (NY - j2 + W / 2) * ys), (-5, (NY - j2 + W / 2) * ys), color=F.FLOW)
    F.label(a, -100, (NY - j2 + W / 2) * ys + 34, T('区間流入\nQ = q·W', 'inflow\nQ = q·W'), ha='left', va='bottom')
    F.arrow(a, (NX * DX + 5, (NY - j2 + W / 2) * ys), (NX * DX + 95, (NY - j2 + W / 2) * ys), color=F.FLOW)
    F.label(a, NX * DX + 100, (NY - j2 + W / 2) * ys + 34, T('自由流出', 'free\noutflow'), ha='right', va='bottom')
    a.annotate('', xy=(NX * DX, -26), xytext=(NX * DX - H0 / S, -26),
               arrowprops=dict(arrowstyle='<|-|>', color=F.TEXT2, lw=0.8, mutation_scale=7))
    F.note(a, NX * DX - H0 / S / 2, -44, T('下流端の低下背水(約 h/S = 250 m)', 'drawdown near the outlet (≈ h/S = 250 m)'),
           ha='center', va='top')
    F.label(a, 30, NY * ys - 22, T('乾いた地盤(河床 +2 m)', 'dry ground (bed +2 m)'), ha='left', va='center')
    F.label(a, 30, 22, T('乾いた地盤(河床 +2 m)', 'dry ground (bed +2 m)'), ha='left', va='center')
    F.label(a, 150, (NY - j2 + W / 2) * ys, T('水路 W = 5 セル', 'channel W = 5 cells'), ha='center', va='center')
    a.set_xlim(-110, NX * DX + 110)
    a.set_ylim(-70, NY * ys + 15)
    a.set_yticks([])
    a.spines['left'].set_visible(False)
    a.set_xlabel(T('x (m)  ― 勾配 S = 0.002 で西(左)が高い。長さ 1000 m、Δx = Δy = 1 m、n = 0.03',
                   'x (m)  ― slope S = 0.002, higher in the west (left). Length 1000 m, Δx = Δy = 1 m, n = 0.03'))
    a.set_title(T('(a) 平面(幅 5 セルの構成。幅 1 セルの構成は中央の 1 行だけが水路。縦は引き伸ばしてある)',
                  '(a) Plan (W = 5 cells; with W = 1 only the middle row is the channel. Vertical scale stretched)'))

    # (b) 横断(下流から見る。セルごとに平らな地盤)
    for k, (W, x0) in enumerate(((1, 0.0), (5, 9.0))):
        jj1, jj2 = rows(W)
        js = np.arange(jj1 - 3, jj2 + 4)
        yc = x0 + (js - js[0]) * DX + 0.5
        zb = np.where((js >= jj1) & (js <= jj2), 0.0, BANK)
        eta = np.where((js >= jj1) & (js <= jj2), H0, BANK)
        F.section(b, yc, zb, eta, zmin=-0.6)
        F.label(b, yc.mean(), 2.55, 'W = %d' % W, ha='center', va='bottom')
        F.dim(b, (yc[3] - 0.5, -0.32), (yc[3 + W - 1] + 0.5, -0.32), T('%d m' % W, '%d m' % W))
    F.dim(b, (12.25, 0.0), (12.25, H0), 'h_n = 0.5 m', offset=(0.45, 0.0), ha='left')
    F.dim(b, (0.35, 0.0), (0.35, BANK), '+2 m', offset=(0.55, 0.0))
    b.set_xlim(-0.2, 21.4)
    b.set_ylim(-0.6, 3.0)
    b.set_xticks([])
    b.spines['bottom'].set_visible(False)
    b.set_ylabel(T('水路の河床からの高さ (m)', 'height above the channel bed (m)'))
    b.set_title(T('(b) 横断(水深は Manning の等流水深 h_n。白線はセルの境)',
                  '(b) Cross-section (depth h_n; white lines: cell edges)'))

    # (c) 1 つのセルの 8 方向のエッジと、乾いた河岸で塞がれる向き(上が北)
    for k, (x0, blocked, name) in enumerate((
            (0.0, {'N', 'NE', 'NW', 'S', 'SE', 'SW'}, T('幅 1 の水路のセル', 'cell of a W = 1 channel')),
            (4.4, {'N', 'NE', 'NW'}, T('幅 5 の水路の北の河岸の行', 'north bank row of a W = 5 channel')))):
        for r in range(3):
            for q in range(3):
                wet = (r == 1) if k == 0 else (r <= 1)
                F.rect(c, x0 + q, r, 1, 1, F.WATER if wet else F.HIGH, ec='white', lw=1.2)
        F.links(c, x0 + 1.5, 1.5, d=1.0, blocked=blocked)
        F.label(c, x0 + 1.5, 3.12, name, ha='center', va='bottom')
    F.note(c, 3.7, -0.12,
           T('点線と ×: 乾いた高い地盤へ向かうので流れを運ばないエッジ\n'
             '振り替え(f_opening_dynamic = 2・3)は、塞がれた斜めの分の通過幅を\n'
             '同じ辺の軸方向のエッジへ返す(軸エッジ 0.414Δ → 幅 1 の水路で Δ)',
             'dotted with ×: edges toward dry high ground carry no flow\n'
             'reassignment (f_opening_dynamic = 2, 3) gives the blocked diagonal share\n'
             'of the passage width back to the axis edge (0.414Δ → Δ for W = 1)'),
           ha='center', va='top')
    c.set_xlim(-0.2, 7.6)
    c.set_ylim(-1.35, 3.55)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(c) ENC 格子の 8 方向のエッジ(水色: 水路、灰色: 乾いた地盤)',
                  '(c) The 8 ENC edges of a cell (blue: channel, grey: dry ground)'))
    F.save(fig, 'setup.webp')


def section_mean(rdir, W):
    """計測区間の行ごとの平均の h・V と、中央の行の縦断 h(x)。"""
    h = load(rdir, 'H')
    v = load(rdir, 'V')
    j1, j2 = rows(W)
    i1, i2 = int(X1 / DX), int(X2 / DX)
    hrow = h[j1 - 1:j2, i1:i2].mean(axis=1)
    vrow = v[j1 - 1:j2, i1:i2].mean(axis=1)
    return hrow, vrow, h[(j1 + j2) // 2 - 1, :]


def result():
    fig, (a, b, c) = F.figure(1, 3, width=12.2, height=4.0, gridspec_kw=dict(width_ratios=[1.35, 1.0, 1.15]))
    xc = (np.arange(NX) + 0.5) * DX

    # (a) 縦断: 幅 1 の水深 / Manning の等流水深
    F.rect(a, X1, 0.0, X2 - X1, 2.0, F.WINDOW, zorder=0)
    for key in ('0', '3'):
        _, _, prof = section_mean('result_w1_%s' % TAG[key], 1)
        a.plot(xc, prof / H0, color=COL[key], lw=1.6, label=T('勾配 0.002・', 'slope 0.002, ') + CONF[key])
    _, _, prof = section_mean('result_w1_sc', 1)
    a.plot(xc, prof / H_SC, color=F.SERIES[3], lw=1.6, label=T('勾配 0.05(射流)・全エッジ(2)', 'slope 0.05 (supercritical), all edges (2)'))
    F.note(a, 550, 1.42, T('計測区間', 'measurement'), ha='center')
    F.note(a, 975, 1.18, T('自由流出の下流端へ\n水面が下がる', 'the surface drops\ntoward the free outflow'),
           ha='right', va='top')
    a.set_xlim(0, 1000)
    a.set_ylim(0.45, 1.5)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('水深 / Manning の等流水深', 'depth / Manning depth'))
    a.set_title(T('(a) 幅 1 の水路の縦断', '(a) Long profile, W = 1'))
    a.legend(loc='lower left')
    F.grid(a)

    # (b) 横断: 幅 5 の行ごとの流速 / Manning の流速
    F.band(b, 0.995, 1.005, label=T('許容 ±0.5 %', 'tolerance ±0.5 %'))
    pos = np.arange(5) - 2.0
    marks = {'0': 'o', '2': 's', '3': 'o'}
    for key in ('0', '2', '3'):
        _, vrow, _ = section_mean('result_w5_%s' % TAG[key], 5)
        b.plot(pos, vrow / VN, color=COL[key], lw=1.4 if key != '2' else 1.0,
               ls='-' if key != '2' else (0, (3, 2)), marker=marks[key], ms=6 if key != '2' else 7,
               mfc=COL[key] if key != '2' else 'none', mec='white' if key != '2' else COL[key], label=CONF[key])
    b.set_xticks(pos)
    b.set_xticklabels([T('河岸', 'bank'), '', T('中央', 'middle'), '', T('河岸', 'bank')])
    b.set_xlim(-2.4, 2.4)
    b.set_ylim(0.7, 1.12)
    b.set_xlabel(T('幅 5 の水路の行(北の河岸 → 南の河岸)', 'row of the W = 5 channel (north bank → south bank)'))
    b.set_ylabel(T('流速 / Manning の流速', 'velocity / Manning velocity'))
    b.set_title(T('(b) 幅 5 の水路の横断(計測区間の平均)', '(b) Across the W = 5 channel (window mean)'))
    b.legend(loc='lower center')
    F.grid(b)

    # (c) 判定の値: 行ごとの最大のずれ(対数)と許容
    labels, dh, dv, cols = [], [], [], []
    for W in (1, 5):
        for key in ('0', '2', '3'):
            hrow, vrow, _ = section_mean('result_w%d_%s' % (W, TAG[key]), W)
            labels.append(T('幅 %d・設定 %s', 'W = %d, setting %s') % (W, key))
            dh.append(np.max(np.abs(hrow / H0 - 1.0)))
            dv.append(np.max(np.abs(vrow / VN - 1.0)))
            cols.append(COL[key])
    yy = np.arange(len(labels))[::-1].astype(float)
    c.axvline(0.005, color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    F.note(c, 0.0056, yy[0] + 0.55, T('許容 0.5 %', 'tolerance 0.5 %'), ha='left', va='center')
    floor = 3e-5
    c.scatter(np.maximum(dh, floor), yy + 0.14, s=34, marker='o', c=cols, edgecolors='white', linewidths=0.6,
              label=T('水深', 'depth'), zorder=4)
    c.scatter(np.maximum(dv, floor), yy - 0.14, s=38, marker='D', c=cols, edgecolors='white', linewidths=0.6,
              label=T('流速', 'velocity'), zorder=4)
    for y0, val in zip(yy, dh):
        if val < floor:
            F.note(c, floor * 1.15, y0 + 0.14, T('< 3e-5', '< 3e-5'), va='center', fontsize=7)
    for y0 in (yy[0], yy[3]):
        F.note(c, 0.0042, y0, T('既知の不足 →\n(判定は項目 4)', 'known shortfall →\n(judged by item 4)'),
               ha='right', va='center', fontsize=7)
    c.set_xscale('log')
    c.set_xlim(2e-5, 1.0)
    c.set_yticks(yy)
    c.set_yticklabels(labels, fontsize=8)
    c.set_ylim(-0.7, len(labels) - 0.3)
    c.set_xlabel(T('計測区間の行ごとの最大のずれ |x/x_n − 1|', 'largest deviation over the rows |x/x_n − 1|'))
    c.set_title(T('(c) Manning からのずれ(色は振り替えの設定)', '(c) Deviation from Manning (colour = setting)'))
    leg = c.legend(loc='lower right', handletextpad=0.3)
    for hnd in leg.legend_handles:
        hnd.set_facecolor(F.TEXT2)
    F.grid(c, axis='x')
    fig.tight_layout()
    F.save(fig, 'result.webp')


# 壁の構成(developer.md §229)。帯の名前と、帯の境の壁
STRIP_NAME = {'land': T('陸', 'land'), 'river': T('川', 'river'), 'plot': T('水田の区画', 'paddy plot'), 'sea': T('海側', 'sea side')}
WALL_NAME = {'river': T('堤防', 'levee'), 'plot': T('畦畔', 'ridge'), 'sea': T('海岸堤防', 'seawall')}


def wall_lines(ax, y0, y1, names=True, dy=0.0):
    """帯の境の壁(横軸は行の番号)。"""
    for k, (j1, _) in enumerate(strip_rows()):
        if k == 0:
            continue
        ax.plot([j1 - 0.5] * 2, [y0, y1], color=F.WALL, lw=2.6, solid_capstyle='butt', zorder=6)
        if names:
            kind = STRIPS[k][0] if STRIPS[k][0] != 'land' else STRIPS[k - 1][0]
            F.label(ax, j1 - 0.5, y1 + dy, WALL_NAME[kind], ha='center', va='bottom')


def setup_wall():
    fig, (a, b) = F.figure(1, 2, width=12.2, height=4.0, gridspec_kw=dict(width_ratios=[1.0, 1.9], wspace=0.12))
    # (a) 平面
    lx, ly = WNX * WDX, WNY * WDX
    for (kind, _, _, _, _), (j1, j2) in zip(STRIPS, strip_rows()):
        y0, y1 = ly - j2 * WDX, ly - (j1 - 1) * WDX
        F.rect(a, 0, y0, lx, y1 - y0, F.WATER if kind != 'land' else '#dcebfb')
        F.label(a, 60, (y0 + y1) / 2, STRIP_NAME[kind], ha='left', va='center')
        F.arrow(a, (420, (y0 + y1) / 2), (560, (y0 + y1) / 2))
        if j1 > 1:
            a.plot([0, lx], [y1, y1], color=F.WALL, lw=2.4, solid_capstyle='butt', zorder=4)
    F.rect(a, WX1, 0, WX2 - WX1, ly, F.WINDOW, alpha=0.85, zorder=2)
    F.label(a, (WX1 + WX2) / 2, ly / 2, T('計測\n区間', 'measured\nwindow'), ha='center', va='center')
    F.note(a, lx + 15, ly / 2, T('自由流出', 'free outflow'), ha='left', va='center', rotation=90)
    a.set_xlim(-10, lx + 70)
    a.set_ylim(0, ly)
    a.set_xlabel(T('x (m)  ― 勾配 0.01 で西(左)が高い', 'x (m)  ― slope 0.01, higher in the west (left)'))
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面(太線: 仮想壁面)', '(a) Plan (thick lines: virtual walls)'))
    # (b) 横断(下流から見る)
    j = np.arange(1, WNY + 1)
    zb = np.array([STRIPS[wall_strip(q)][2] for q in j])
    F.section(b, j, zb, zb + np.array([STRIPS[wall_strip(q)][3] for q in j]), zmin=-3.6)
    wall_lines(b, -3.6, 2.4, dy=0.05)
    for (kind, _, _, h, n), (j1, j2) in zip(STRIPS, strip_rows()):
        z = STRIPS[wall_strip(j1)][2]
        F.label(b, (j1 + j2) / 2, z - 0.3, '%s\nh = %.1f m\nn = %.2f' % (STRIP_NAME[kind], h, n), ha='center', va='top')
    F.note(b, 6.0, 1.7, T('壁の天端は\n図の上の外\n(8 m 以上)', 'the wall crests\nare off the top\n(8 m or more)'), ha='center', va='center')
    b.set_xlim(0.4, WNY + 0.6)
    b.set_ylim(-4.4, 3.0)
    b.set_xlabel(T('行(北 → 南)', 'row (north → south)'))
    b.set_ylabel(T('地盤と水面(陸の帯から。m)', 'ground and water surface (m)'))
    b.set_title(T('(b) 横断(白線はセルの境。水深は帯ごとに一定で、静止から始める)', '(b) Cross-section (white lines: cell edges; constant depth in each strip, starts at rest)'))
    F.save(fig, 'setup_wall.svg')


def result_wall():
    def bil(tag, name):
        return np.fromfile(os.path.join(HERE, 'result_%s' % tag, '%s9998.bil' % name), '<f4').reshape(WNY, WNX).astype(float)
    i1, i2 = int(WX1 / WDX), int(WX2 / WDX)
    j = np.arange(1, WNY + 1)
    q = np.array([wall_velocity(wall_strip(x), WT)[1] * STRIPS[wall_strip(x)][3] for x in j])
    fig, a = F.figure(1, 1, width=9.6, height=3.9)
    a.axhline(1.0, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('一様流の解', 'uniform-flow solution'))
    for tag, col, mk, name in (('wall_off', F.SERIES[1], 'o', T('f_wall_length = 0(以前の扱い)', 'f_wall_length = 0 (former treatment)')),
                               ('wall', F.SERIES[0], 's', T('既定(1)', 'default (1)'))):
        r = bil(tag, 'm')[:, i1:i2].mean(axis=1) / q
        for k, (j1, j2) in enumerate(strip_rows()):
            a.plot(j[j1 - 1:j2], r[j1 - 1:j2], color=col, lw=1.2, marker=mk, ms=5.5, mec='white', mew=0.6, label=name if k == 0 else None)
        print('%-9s q/q_exact %.4f..%.4f' % (tag, r.min(), r.max()))
    wall_lines(a, 0.70, 1.055, dy=0.003)
    for (kind, _, _, _, _), (j1, j2) in zip(STRIPS, strip_rows()):
        F.label(a, (j1 + j2) / 2, 0.713, STRIP_NAME[kind], ha='center', va='bottom')
    a.set_xlim(0.4, WNY + 0.6)
    a.set_ylim(0.70, 1.085)
    a.set_xlabel(T('行(北 → 南)', 'row (north → south)'))
    a.set_ylabel(T('単位幅流量 / 一様流の解', 'unit discharge / uniform-flow solution'))
    a.set_title(T('壁に沿う流れの行ごとの流量(太線: 仮想壁面)', 'Discharge of each row of the flow along the walls (thick lines: virtual walls)'), pad=16)
    a.legend(loc='upper center', bbox_to_anchor=(0.5, -0.16), ncol=3)
    F.grid(a, axis='y')
    F.save(fig, 'result_wall.svg')


if __name__ == '__main__':
    setup()
    result()
    setup_wall()
    result_wall()
