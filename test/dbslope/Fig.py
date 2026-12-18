#!/usr/bin/env python3
"""test/dbslope の図: 30° の斜面の帯の、混合体流動の等流(5 つの抵抗則 × f_gravity_correction 1・2)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)と解析解(Check_dbslope.py の analytic)から描く。結果図は ./Run.sh の結果
(result_<case>/ の最後の出力の H・Hs)を読み、検定(Check_dbslope.py)と同じ窓(x = 60〜100 m)・同じ量
(混合体の鉛直の深さ h_t = h + hs の平均・変動係数・濃度)を、同じ許容と比べる。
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
import make_init as mi  # noqa: E402
import Check_dbslope as C  # noqa: E402

LAWS = list(mi.LAWS)                       # voellmy, egashira, stony, collective, collective2
COL = {law: F.SERIES[k] for k, law in enumerate(LAWS)}
NAME = {'voellmy': 'Voellmy',
        'egashira': T('江頭', 'Egashira'),
        'stony': T('石礫型', 'stony type'),
        'collective': T('掃流状集合流動 (d/h)¹', 'collective flow (d/h)¹'),
        'collective2': T('掃流状集合流動 (d/h)²', 'collective flow (d/h)²')}
TH = math.radians(mi.THETA)


def load(name, what):
    rdir = os.path.join(HERE, 'result_' + name)
    k = C.last_frame(rdir)
    return np.loadtxt(os.path.join(rdir, '%s%04d.txt' % (what, k)))


def setup():
    fig = F.plt.figure(figsize=(11.0, 6.9))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.62, 1.0], width_ratios=[1.25, 1.0], hspace=0.38, wspace=0.12)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])

    # (a) 平面(y は 3 倍に引き伸ばす。北が上)
    L, W, ys = mi.NX * mi.DX, mi.NY * mi.DX, 3.0
    F.rect(a, 0, 0, L, W * ys, F.GROUND)
    F.rect(a, C.X0, 0, C.X1 - C.X0, W * ys, F.WINDOW, zorder=1.5)
    for x0, y0, x1, y1 in ((0, 0, L, 0), (0, W * ys, L, W * ys), (L, 0, L, W * ys)):
        a.plot([x0, x1], [y0, y1], color=F.WALL, lw=2.4, solid_capstyle='butt', zorder=4)
    a.plot([0, 0], [0, W * ys], color=F.FLOW, lw=1.2, zorder=4)
    for j in range(mi.NY):
        yc = (j + 0.5) * ys
        F.arrow(a, (-9.0, yc), (-0.6, yc), lw=1.0)
    F.label(a, -11, W * ys + 1.0, T('区間流入: 西辺の 8 セルに水 4 m³/s と土砂(流入の値の濃度のまま)',
                                    'segment inflow: 4 m³/s of water with sediment into the 8 cells of the west side '
                                    '(the concentration stays at the inflow value)'),
            ha='left', va='bottom')
    F.label(a, (C.X0 + C.X1) / 2, W * ys / 2, T('判定の窓\nx = 60〜100 m', 'judging window\nx = 60–100 m'),
            ha='center', va='center')
    F.label(a, L - 2, W * ys / 2, T('東辺も壁\n(水がたまる)', 'east side is a wall\n(the flow piles up)'),
            ha='right', va='center')
    a.annotate('', xy=(40, W * ys / 2), xytext=(12, W * ys / 2),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=1.0, mutation_scale=9))
    F.note(a, 26, W * ys / 2 + 1.2, T('下り(30°)', 'downslope (30°)'), ha='center', va='bottom')
    F.label(a, 125, -1.2, T('壁(周囲)', 'walls (all around)'), ha='center', va='top')
    a.set_xlim(-14, L + 3)
    a.set_ylim(-6, W * ys + 5.5)
    a.set_yticks([0, W * ys])
    a.set_yticklabels(['0', '8'])
    a.set_ylabel('y (m)')
    a.set_xlabel(T('x (m)  ― 150 m × 8 m(Δx = 1 m)、4 近傍(p_diagratio = 0)、dt = 0.02 s、90 s',
                   'x (m)  ― 150 m × 8 m (Δx = 1 m), 4 neighbours (p_diagratio = 0), dt = 0.02 s, 90 s'))
    a.set_title(T('(a) 平面(縦は 3 倍に引き伸ばしてある)', '(a) Plan (vertical scale stretched 3 times)'))

    # (b) 縦断(縦横同じ縮尺)
    x = np.array([0.0, L])
    z = mi.G * (L - x)
    b.fill_between(x, -6, z, color=F.GROUND, lw=0, zorder=1)
    b.plot(x, z, color=F.GROUND_LINE, lw=0.9, zorder=3)
    xw = np.array([C.X0, C.X1])
    b.plot(xw, mi.G * (L - xw), color=F.SERIES[3], lw=4.0, solid_capstyle='butt', zorder=4)
    F.label(b, 86, mi.G * (L - 80) + 2, T('判定の窓', 'judging window'), ha='left', va='bottom')
    b.plot([L, L], [-6, 14], color=F.WALL, lw=2.4, zorder=4)
    F.arrow(b, (-16, mi.G * L + 8), (-2, mi.G * L + 1.5), lw=1.2)
    F.label(b, -15, mi.G * L + 9.5, T('流入', 'inflow'), ha='left', va='bottom')
    t = np.linspace(math.pi - TH, math.pi, 30)
    b.plot(L + 30 * np.cos(t), 30 * np.sin(t), color=F.TEXT2, lw=0.8)
    F.note(b, L - 36, 6.5, 'θ = 30°', ha='right', va='center', color=F.TEXT)
    F.dim(b, (L + 7, 0), (L + 7, mi.G * L), '', color=F.TEXT2)
    F.label(b, L + 9, mi.G * L / 2, '%.1f m' % (mi.G * L), ha='left', va='center')
    F.note(b, 62, 97, T('流れの深さは 0.2〜0.44 m\n(この縮尺では見えない。(c) に拡大)',
                        'flow depth 0.2–0.44 m\n(not visible at this scale; enlarged in (c))'), ha='left', va='top')
    b.set_xlim(-20, L + 30)
    b.set_ylim(-6, mi.G * L + 16)
    b.set_aspect('equal')
    b.set_xlabel('x (m)')
    b.set_ylabel('z (m)')
    b.set_title(T('(b) 縦断(勾配 tan 30° = 0.577。縦横同じ縮尺)', '(b) Long section (gradient tan 30° = 0.577; true scale)'))
    F.grid(b)

    # (c) 斜面の上の層の拡大(模式):鉛直の深さ h と地盤に直角な厚さ h cos θ、水平の速さ V と斜面に沿う速さ V_s
    s, cs = math.sin(TH), math.cos(TH)
    hn = 1.0                                       # 地盤に直角な厚さ(模式の単位)
    tng = np.array([cs, -s])                       # 斜面に沿う下りの単位ベクトル
    nrm = np.array([s, cs])                        # 地盤の法線(上向き)
    p0 = np.array([0.0, 0.0])
    Ls = 6.0
    bed = np.array([p0 - 0.6 * tng, p0 + Ls * tng])
    top = bed + hn * nrm
    c.fill([bed[0][0], bed[1][0], bed[1][0], bed[0][0]], [bed[0][1], bed[1][1], -3.6, -3.6],
           color=F.GROUND, lw=0, zorder=1)
    c.fill([bed[0][0], bed[1][0], top[1][0], top[0][0]], [bed[0][1], bed[1][1], top[1][1], top[0][1]],
           color='#e2d2b8', lw=0, zorder=2)
    c.plot(bed[:, 0], bed[:, 1], color=F.GROUND_LINE, lw=1.0, zorder=3)
    c.plot(top[:, 0], top[:, 1], color=F.WATER_LINE, lw=1.0, zorder=3)
    # 鉛直の深さ h(地盤から真上の表面まで)
    pb = p0 + 0.8 * tng
    h_vert = hn / cs
    F.dim(c, (pb[0], pb[1]), (pb[0], pb[1] + h_vert), '')
    F.label(c, pb[0] - 0.12, pb[1] + h_vert / 2 + 0.05, T('鉛直の深さ h', 'vertical depth h'), ha='right', va='center')
    # 地盤に直角な厚さ h cos θ
    pn = p0 + 5.3 * tng
    q1 = pn + hn * nrm
    F.dim(c, (pn[0], pn[1]), (q1[0], q1[1]), '')
    F.label(c, q1[0] + 0.25, q1[1] + 0.05, T('地盤に直角な\n厚さ h cos θ', 'bed-normal\nthickness h cos θ'), ha='left',
            va='bottom')
    # 速さ:斜面に沿う V_s と、その水平成分 V = V_s cos θ(速度の三角形)
    pm = p0 + 1.9 * tng + 0.45 * hn * nrm
    vs = 2.0
    tip = pm + vs * tng
    c.annotate('', xy=tip, xytext=pm,
               arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.6, mutation_scale=11, shrinkA=0, shrinkB=0),
               zorder=6)
    c.annotate('', xy=(pm[0] + vs * cs, pm[1]), xytext=pm,
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=1.3, mutation_scale=10, shrinkA=0, shrinkB=0),
               zorder=6)
    c.plot([tip[0], tip[0]], [pm[1], tip[1]], color=F.TEXT2, lw=0.7, ls=(0, (2, 2)), zorder=5)
    F.label(c, tip[0] - 0.25, tip[1] - 0.3, T('斜面に沿う速さ V_s', 'along-slope speed V_s'), ha='right', va='top')
    F.label(c, pm[0] + vs * cs + 0.12, pm[1] + 0.05, T('水平の速さ V = V_s cos θ', 'horizontal speed V = V_s cos θ'),
            ha='left', va='bottom')
    # θ
    pa = p0 + Ls * tng
    t = np.linspace(math.pi - TH, math.pi, 30)
    c.plot(pa[0] + 1.3 * np.cos(t), pa[1] + 1.3 * np.sin(t), color=F.TEXT2, lw=0.8)
    c.plot([pa[0] - 2.2, pa[0]], [pa[1], pa[1]], color=F.TEXT2, lw=0.6, ls=(0, (2, 2)))
    F.note(c, pa[0] - 1.55, pa[1] + 0.22, 'θ', color=F.TEXT)
    F.note(c, -0.6, -4.0,
           T('ENCflow の変数は水平の速さ V と鉛直の深さ h。\n'
             '2 は抵抗を V_s と h cos θ で評価し直す(1 は V と h のまま)',
             'ENCflow carries the horizontal speed V and the vertical depth h.\n'
             'Setting 2 re-evaluates the resistance with V_s and h cos θ (1 keeps V and h)'),
           ha='left', va='top', color=F.TEXT)
    c.set_xlim(-0.9, 7.2)
    c.set_ylim(-5.2, 2.2)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(c) 斜面の上の層(模式。厚さは誇張)', '(c) The layer on the slope (schematic; thickness exaggerated)'))
    F.save(fig, 'setup.webp')


def result():
    fig, (a, b, c) = F.figure(1, 3, width=11.0, height=4.6, gridspec_kw=dict(width_ratios=[1.45, 1.1, 0.9]))
    xc = (np.arange(mi.NX) + 0.5) * mi.DX

    # (a) 混合体の鉛直の深さ h_t の縦断(行の平均)。黒の短い線は窓の中の解析解
    F.rect(a, C.X0, 0.0, C.X1 - C.X0, 2.0, F.WINDOW, zorder=0)
    for law in LAWS:
        for gc, ls in ((2, '-'), (1, (0, (4, 2)))):
            name = mi.case_name(law, gc)
            ht = (load(name, 'H') + load(name, 'Hs')).mean(axis=0)
            a.plot(xc, ht, color=COL[law], lw=1.4, ls=ls, label=NAME[law] if gc == 2 else None)
            ha = C.analytic(law, gc)[0]
            a.plot([C.X0, C.X1], [ha, ha], color=F.THEORY, lw=0.9, zorder=4)
    a.plot([], [], color=F.THEORY, lw=0.9, label=T('解析解(窓の中)', 'analytic (in the window)'))
    a.plot([], [], color=F.TEXT2, lw=1.2, label=T('実線: 2(斜面に沿う)', 'solid: 2 (along the slope)'))
    a.plot([], [], color=F.TEXT2, lw=1.2, ls=(0, (4, 2)), label=T('破線: 1(水平の形)', 'dashed: 1 (horizontal form)'))
    F.note(a, (C.X0 + C.X1) / 2, 0.172, T('判定の窓', 'window'), ha='center', va='bottom')
    F.note(a, 146, 0.172, T('東端の壁に\nたまる流れ', 'flow piling up\nat the east wall'), ha='right', va='bottom',
           color=F.TEXT)
    a.set_xlim(0, mi.NX * mi.DX)
    a.set_ylim(0.16, 0.64)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('混合体の鉛直の深さ h_t = h + h_s (m)', 'vertical mixture depth h_t = h + h_s (m)'))
    a.set_title(T('(a) 90 s の縦断(8 行の平均)', '(a) Long profile at 90 s (mean of the 8 rows)'))
    a.legend(loc='upper left', ncol=2, fontsize=6.8, framealpha=0.95, columnspacing=1.0, handlelength=2.2)
    F.grid(a)

    # (b) 判定 1 の 3 つの値を許容で割ったもの(対数)。色は抵抗則、形は量
    labels, rows = [], []
    for law in LAWS:
        for gc in (1, 2):
            name = mi.case_name(law, gc)
            ha, _, cc = C.analytic(law, gc)
            m, cv, cm = C.measure(name)
            labels.append(name)
            rows.append((law, abs(m / ha - 1.0) / C.TOL_ANA, cv / C.TOL_CV, abs(cm - cc) / C.TOL_C))
    yy = np.arange(len(rows))[::-1].astype(float)
    floor = 1e-3
    b.axvline(1.0, color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    F.note(b, 1.08, yy[0] + 0.6, T('許容', 'tolerance'), ha='left', va='center')
    for (law, e, v, dc), y0 in zip(rows, yy):
        b.plot([floor, 1.0], [y0, y0], color=F.GRID, lw=0.6, zorder=1)
        b.scatter([max(e, floor)], [y0 + 0.2], s=30, marker='o', color=COL[law], edgecolors='white', linewidths=0.5,
                  zorder=4)
        b.scatter([max(v, floor)], [y0], s=30, marker='D', color=COL[law], edgecolors='white', linewidths=0.5, zorder=4)
        b.scatter([max(dc, floor)], [y0 - 0.2], s=34, marker='s', color=COL[law], edgecolors='white', linewidths=0.5,
                  zorder=4)
    for lab, mk in ((T('深さの誤差 / 0.5 %', 'depth error / 0.5 %'), 'o'),
                    (T('変動係数 / 0.02', 'coeff. of variation / 0.02'), 'D'),
                    (T('濃度の差 / 1e-3', 'concentration diff. / 1e-3'), 's')):
        b.scatter([], [], s=30, marker=mk, color=F.TEXT2, label=lab)
    b.set_xscale('log')
    b.set_xlim(floor * 0.7, 400)
    b.set_yticks(yy)
    b.set_yticklabels(labels, fontsize=7.5)
    b.set_ylim(-0.8, len(rows) - 0.2)
    b.set_xlabel(T('判定 1 の値 / 許容(1 未満で合格。1e-3 未満は左端)', 'value of item 1 / tolerance (pass below 1; below 1e-3 at the left)'))
    b.set_title(T('(b) 判定 1 の余裕', '(b) Margins of item 1'))
    b.legend(loc='center right', fontsize=7, handletextpad=0.2, framealpha=0.95)
    F.grid(b, axis='x')

    # (c) 判定 2: 2 と 1 の深さの比(解析解と計算)
    yl = np.arange(len(LAWS))[::-1].astype(float)
    c.axvline(1.0 + C.DISC_MIN, color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    F.note(c, 1.0 + C.DISC_MIN + 0.004, yl[0] + 0.55, T('判定 2 の下限 1.05', 'item 2 bound 1.05'), ha='left',
           va='center')
    for law, y0 in zip(LAWS, yl):
        ra = C.analytic(law, 2)[0] / C.analytic(law, 1)[0]
        rm = C.measure(mi.case_name(law, 2))[0] / C.measure(mi.case_name(law, 1))[0]
        c.plot([ra], [y0], marker='o', ms=11, mfc='none', mec=F.THEORY, mew=1.0, ls='none', zorder=3)
        c.plot([rm], [y0], marker='o', ms=5, color=COL[law], mec='white', mew=0.6, ls='none', zorder=4)
        F.note(c, ra + 0.008, y0 + 0.28, '%.3f' % ra, ha='left', va='center', color=F.TEXT)
    c.plot([], [], marker='o', ms=9, mfc='none', mec=F.THEORY, ls='none', label=T('解析解', 'analytic'))
    c.plot([], [], marker='o', ms=5, color=F.TEXT2, ls='none', label=T('計算', 'computed'))
    c.set_yticks(yl)
    c.set_yticklabels([NAME[law] for law in LAWS], fontsize=7.5)
    c.set_ylim(-0.6, len(LAWS) - 0.2)
    c.set_xlim(1.0, 1.26)
    c.set_xlabel(T('深さの比 h_t(2) / h_t(1)', 'depth ratio h_t(2) / h_t(1)'))
    c.set_title(T('(c) 判定 2: 2 と 1 の区別', '(c) Item 2: telling 2 from 1'))
    c.legend(loc='lower right', fontsize=7.5)
    F.grid(c, axis='x')
    fig.tight_layout()
    F.save(fig, 'result.webp')


def main():
    os.chdir(HERE)                       # Check_dbslope.measure は result_<case>/ を相対パスで読む
    setup()
    if all(os.path.isdir(os.path.join(HERE, 'result_' + mi.case_name(l, g))) for l, g in mi.CASES):
        result()
    else:
        print('result_<case>/ not found; run ./Run.sh first (only the setup figure was drawn)')


if __name__ == '__main__':
    main()
