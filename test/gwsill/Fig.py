#!/usr/bin/env python3
"""test/gwsill の図: 止水壁(帯水層の底を天端まで上げたセル)の内陸側に残った塩水と、帯水層の底の段の敷居。

  python3 Fig.py        → figs/setup.webp(配置と辺の規則の模式)・figs/gwsill.webp(結果と判定の値)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(make_input.py が書く data_gwsill/ の地盤高・土層厚・海域マスク・初期の塩水)と param_sill.txt の
値から描く(data_gwsill/ がなければ make_input.py で書く)。結果図は ./Run.sh の結果(result_sill/・result_nosill/
の Hg・Hgs と FILENUMBER.csv)を読み、判定の値は Check_gwsill.py の関数(frames・column・state)と定数で計算する。
"""
import os
import re
import sys

import numpy as np

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

import make_input as M  # noqa: E402
import Check_gwsill as C  # noqa: E402

SALT = F.FLOW              # 塩水(海を含む)
FRESH = F.WATER            # 淡水
RAIN = F.WATER_LINE        # 涵養の矢印
CASES = (('sill', F.SERIES[0], T('sill(f_salt_sill = 1)', 'sill (f_salt_sill = 1)')),
         ('nosill', F.SERIES[1], T('nosill(f_salt_sill = 0。既定)', 'nosill (f_salt_sill = 0, default)')))
YEAR = 365.25 * 86400.0
MID = M.NX // 2            # 判定に使う真ん中の列
JN = C.JWALL + 1           # 壁の隣の内陸のセル(0 始まりの行)


def param(name, path='param_sill.txt'):
    """param ファイルの name = 値 の値(注釈を除いた文字列)。"""
    with open(os.path.join(HERE, path), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*' + re.escape(name) + r'\s*=\s*([^!]*)', line)
            if m:
                return m.group(1).strip()
    raise KeyError(name)


def inputs():
    """入力の真ん中の列(先頭行が北端): 地盤高・帯水層の底・海域マスク・初期の塩水の上面。"""
    d = os.path.join(HERE, M.OUT)
    if not os.path.isfile(os.path.join(d, 'hgs0.txt')):
        cwd = os.getcwd()
        os.chdir(HERE)
        M.main()
        os.chdir(cwd)
    z = np.loadtxt(os.path.join(d, 'z.txt'))[:, MID]
    sd = np.loadtxt(os.path.join(d, 'sd.txt'))[:, MID]
    sw = np.loadtxt(os.path.join(d, 'sw.txt'))[:, MID]
    hgs0 = np.loadtxt(os.path.join(d, 'hgs0.txt'))[:, MID]
    base = z - sd
    return z, base, sw > 0, base + hgs0 / M.SY


Z, BASE, SEA, ZETA0 = inputs()
XC = (np.arange(C.NY) - M.NSEA + 0.5) * C.DX          # 海岸線(海と陸の境)からの距離 (m)。行 0 が北端の海
TIDE = float(param('ti0'))
RECHARGE = float(param('prval(:,1)').split(',')[-1]) * 24 * 365.25    # mm/h → mm/年
K = float(param('gw_ksh_mmh')) / 1000.0 / 3600.0                     # m/s
XW0, XW1 = XC[C.JWALL] - C.DX / 2, XC[C.JWALL] + C.DX / 2           # 止水壁の行の両端


def series(case):
    """出力ごとの時刻(年)、壁の隣のセルの ζ − 天端、内陸の塩水の Φs の幅、内陸の塩水(初めに対する比)。"""
    res = os.path.join(HERE, 'result_' + case)
    fr = C.frames(res)
    t, dz, span, frac = [], [], [], []
    for k, tk in fr:
        eta, zeta, hgs, salt = C.state(res, k)
        if k == fr[0][0]:
            salt0 = salt
        ps = [eta[j] + C.EPS * zeta[j] for j in range(JN, C.NY) if hgs[j] > 1.0e-3]
        t.append(tk / YEAR)
        dz.append(zeta[JN] - C.CREST)
        span.append(max(ps) - min(ps))
        frac.append(salt / salt0)
    return np.array(t), np.array(dz), np.array(span), np.array(frac)


def profile(case, k=None):
    """出力 k(既定は最後)の真ん中の列の地下水位 η と塩水の上面 ζ(帯水層の底は入力から)。"""
    res = os.path.join(HERE, 'result_' + case)
    if k is None:
        k = C.frames(res)[-1][0]
    hg = np.array(C.column(res, 'Hg', k))
    hgs = np.array(C.column(res, 'Hgs', k))
    return BASE + hg / M.SY, BASE + hgs / M.SY


def cells_x(j):
    return XC[j] - C.DX / 2, C.DX


def setup():
    fig = F.plt.figure(figsize=(11.0, 8.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.3, 2.5], width_ratios=[1.75, 1.0], hspace=0.3, wspace=0.16)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    x0, x1 = XC[0] - C.DX / 2, XC[-1] + C.DX / 2
    W = M.NX * C.DX

    # (a) 平面(北が左。帯の 3 列)
    for j in range(C.NY):
        if SEA[j]:
            col = SALT
        elif j == C.JWALL:
            col = F.WALL
        elif j > C.JWALL:
            col = F.WINDOW
        else:
            col = F.GROUND
        F.rect(a, XC[j] - C.DX / 2, 0, C.DX, W, col, zorder=1)
    F.cellgrid(a, x0, x1, 0, W, dx=C.DX, dy=C.DX, color='white', lw=0.8)
    F.probe(a, XC[JN], (MID + 0.5) * C.DX, T('壁の隣のセル(判定 1・2・4)', 'cell next to the wall (criteria 1, 2, 4)'),
            va='center')
    F.label(a, x0, W + 4, T('海 %d 行(潮位 %.0f m の固定)' % (M.NSEA, TIDE), 'sea, %d rows (tide fixed at %.0f m)' % (M.NSEA, TIDE)),
            ha='left', va='bottom')
    F.label(a, (XC[M.NSEA] + XC[C.JWALL - 1]) / 2, W - 4, T('海側の帯水層 %d 行' % M.NSEAWARD, 'seaward aquifer, %d rows' % M.NSEAWARD),
            ha='center', va='top', bbox=dict(fc=F.GROUND, ec='none', pad=0.6))
    F.label(a, XC[C.JWALL], W + 4, T('止水壁 1 行(底 = 天端 %.1f m)' % M.CREST, 'cutoff wall, 1 row (base = crest %.1f m)' % M.CREST),
            ha='left', va='bottom')
    F.label(a, (XC[JN] + XC[-1]) / 2 + 20, W - 4,
            T('内陸の帯水層 %d 行(判定 3 の範囲)' % M.NINLAND, 'inland aquifer, %d rows (range of criterion 3)' % M.NINLAND),
            ha='center', va='top', bbox=dict(fc=F.WINDOW, ec='none', pad=0.6))
    F.dim(a, (XC[-2] - C.DX / 2, -7), (XC[-2] + C.DX / 2, -7), 'Δx = %.0f m' % C.DX, offset=(0, -8))
    a.set_xlim(x0 - 4, x1 + 4)
    a.set_ylim(-22, W + 16)
    a.set_aspect('equal')
    a.set_yticks([0, W])
    a.set_xlabel(T('海岸線(海と陸の境)からの距離 (m)  —  左が北。南北に長い %d 列 × %d 行の帯' % (M.NX, C.NY),
                   'distance from the coastline (sea-land boundary) (m)  —  north is to the left; a strip of %d columns × %d rows'
                   % (M.NX, C.NY)))
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面(涵養 %.0f mm/年は陸の全域)' % round(RECHARGE, -2),
                  '(a) Plan (recharge %.0f mm/yr on all land)' % round(RECHARGE, -2)))

    # (b) 縦断(真ん中の列)。初めの状態
    zlo, zhi = -23.0, 9.0
    for j in range(C.NY):
        xl, w = cells_x(j)
        if SEA[j]:
            F.rect(b, xl, zlo, w, Z[j] - zlo, F.HIGH, zorder=1)
            F.rect(b, xl, Z[j], w, TIDE - Z[j], SALT, zorder=1)
            continue
        F.rect(b, xl, zlo, w, BASE[j] - zlo, F.WALL if j == C.JWALL else F.HIGH, zorder=1)
        F.rect(b, xl, BASE[j], w, ZETA0[j] - BASE[j], SALT, zorder=1)
        F.rect(b, xl, ZETA0[j], w, Z[j] - ZETA0[j], F.GROUND, zorder=1)
    xs, zs = F.steps(XC, Z)
    b.plot(xs, zs, color=F.GROUND_LINE, lw=0.9, zorder=3)
    xs, bs = F.steps(XC[M.NSEA:], BASE[M.NSEA:])
    b.plot(xs, bs, color=F.WALL, lw=1.4, zorder=3)
    b.vlines(np.arange(x0, x1 + 1, C.DX), zlo, np.r_[Z[0], np.maximum(Z[:-1], Z[1:]), Z[-1]],
             color='white', lw=0.5, zorder=2)
    for xa in XC[M.NSEA + 1::3]:
        F.arrow(b, (xa, Z[-1] + 3.4), (xa, Z[-1] + 0.4), color=RAIN, lw=1.3)
    F.label(b, XC[-4], Z[-1] + 3.6, T('涵養 %.0f mm/年' % round(RECHARGE, -2), 'recharge %.0f mm/yr' % round(RECHARGE, -2)),
            ha='center', va='bottom')
    F.label(b, XC[0] - 6, TIDE + 0.6, T('潮位 %.0f m(固定)' % TIDE, 'tide %.0f m (fixed)' % TIDE), ha='left', va='bottom')
    F.label(b, (XC[JN] + XC[-3]) / 2, -8.0, T('塩水(初めは陸の全域で\n海面 0 m まで)', 'salt water (at the start\nup to sea level 0 m\non all land)'),
            ha='center', va='center', color='white', bbox=dict(fc=SALT, ec='none', pad=0.6))
    F.label(b, (XC[M.NSEA] + XC[C.JWALL - 1]) / 2, 2.5, T('土層(不飽和)', 'soil (unsaturated)'), ha='center', va='center')
    F.dim(b, (XC[-2], BASE[-2]), (XC[-2], Z[-2]), T('土層厚\n%.0f m' % (Z[-2] - BASE[-2]), 'soil\n%.0f m' % (Z[-2] - BASE[-2])))
    F.label(b, XC[C.JWALL] + 14, -16.5,
            T('止水壁: 帯水層の底を\n天端 %.1f m まで上げたセル\n(土層厚 %.0f m)' % (M.CREST, Z[C.JWALL] - BASE[C.JWALL]),
              'cutoff wall: aquifer base\nraised to the crest %.1f m\n(soil %.0f m)' % (M.CREST, Z[C.JWALL] - BASE[C.JWALL])),
            ha='left', va='center')
    b.annotate('', xy=(XC[C.JWALL] + 3, -15.0), xytext=(XC[C.JWALL] + 14, -15.0),
               arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.8))
    F.label(b, x1 - 2, BASE[-1] - 1.0, T('帯水層の底 %.0f m(不透水)' % BASE[-1], 'aquifer base %.0f m (impermeable)' % BASE[-1]),
            ha='right', va='top')
    F.probe(b, XC[JN], ZETA0[JN], T('壁の隣のセル', 'cell next to the wall'), va='top')
    b.set_xlim(x0 - 4, x1 + 4)
    b.set_ylim(zlo, zhi)
    b.set_xlabel(T('海岸線からの距離 (m)', 'distance from the coastline (m)'))
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 縦断(真ん中の列。初めの状態)', '(b) Longitudinal section (middle column, at the start)'))

    # (c) 壁へ入る辺を通る塩水の厚さ(模式)
    yb, yc, ys, ye, yw, ytop = 0.0, 3.0, 3.8, 4.6, 4.4, 6.0    # 底・天端・塩水の上面・水位・壁のセルの水位・地表
    F.rect(c, 0, yb, 1, yc - yb, F.WALL, zorder=1)
    F.rect(c, 0, yc, 1, yw - yc, FRESH, zorder=1)
    F.rect(c, 1, yb, 1, ys - yb, SALT, zorder=1)
    F.rect(c, 1, ys, 1, ye - ys, FRESH, zorder=1)
    F.rect(c, 1, yc, 1, ys - yc, 'none', ec='white', lw=0.0, hatch='////', zorder=2)
    for xx, top in ((0, yw), (1, ye)):
        F.rect(c, xx, top, 1, ytop - top, F.GROUND, zorder=1)
    c.plot([0, 1], [yw, yw], color=F.WATER_LINE, lw=1.2, zorder=3)
    c.plot([1, 2], [ye, ye], color=F.WATER_LINE, lw=1.2, zorder=3)
    c.plot([0, 2], [yc, yc], color=F.TEXT2, lw=0.8, ls=(0, (4, 2)), zorder=3)
    c.plot([0, 2], [yb, yb], color=F.WALL, lw=1.4, zorder=3)
    c.vlines([1], yb, ytop, color='white', lw=1.0, zorder=3)
    for yy in (0.75, 0.95):                         # 帯水層の下部は省略(二重線)
        c.plot([-0.02, 2.02], [yy, yy], color='white', lw=2.2, zorder=3)
    F.arrow(c, (1.62, (ys + ye) / 2), (0.55, (ys + ye) / 2), color=F.TEXT, lw=1.3)
    F.label(c, 1.08, ye + 0.42, T('合計の流れ(淡水 + 塩水)', 'total flow (fresh + salt)'), ha='center', va='center')
    F.label(c, 0.5, ytop - 0.3, T('壁のセル', 'wall cell'), ha='center', va='center', bbox=dict(fc=F.GROUND, ec='none', pad=0.5))
    F.label(c, 1.5, ytop - 0.3, T('内陸のセル(上流側)', 'inland cell\n(upstream)'), ha='center', va='center',
            bbox=dict(fc=F.GROUND, ec='none', pad=0.5))
    F.dim(c, (2.18, yb), (2.18, ye), '$b$')
    F.dim(c, (2.48, yb), (2.48, ys), '$b_s$')
    F.dim(c, (1.2, yb), (1.2, yc), '$d$', offset=(0, 0.75))
    F.dim(c, (1.85, yc), (1.85, ys), r'$b_s - d$')
    F.note(c, 0.5, 1.8, T('止水壁', 'wall'), ha='center', color='white', fontsize=8.5)
    F.note(c, 1.62, 1.75, T('天端より下\nの塩水', 'salt below\nthe crest'), ha='center', va='center', color='white', fontsize=8)
    F.label(c, 0.04, yc + 0.1, T('天端', 'crest'), ha='left', va='bottom', bbox=dict(fc=FRESH, ec='none', pad=0.3))
    F.note(c, 0.5, yb - 0.25, T('帯水層の底', 'aquifer base'), ha='center', va='top', color=F.TEXT)
    F.note(c, -0.05, -0.85, T('通る水の塩水の割合: 既定 0 は $b_s/b$、\n1 は天端より上の水の割合 $(b_s - d)/(b - d)$',
                              'salt fraction of the water that passes:\ndefault 0: $b_s/b$;  1: $(b_s - d)/(b - d)$ (above the crest)'),
           ha='left', va='top', color=F.TEXT, fontsize=8)
    c.set_xlim(-0.08, 2.75)
    c.set_ylim(-1.8, ytop)
    c.set_xticks([])
    c.set_yticks([])
    for sp in ('left', 'bottom'):
        c.spines[sp].set_visible(False)
    c.set_title(T('(c) 壁へ入る辺を通る塩水(模式)', '(c) Salt passing into the wall cell (sketch)'))

    handles = [Patch(color=SALT, label=T('塩水(海を含む)', 'salt water (incl. the sea)')),
               Patch(color=FRESH, label=T('淡水', 'fresh water')),
               Patch(color=F.GROUND, label=T('土層(不飽和)', 'soil (unsaturated)')),
               Patch(color=F.WALL, label=T('止水壁(天端より下は不透水)', 'cutoff wall (impermeable below the crest)')),
               Patch(color=F.HIGH, label=T('帯水層の下(不透水)', 'below the aquifer (impermeable)')),
               Patch(facecolor=SALT, edgecolor='white', hatch='////',
                     label=T('壁を越えられる塩水(f_salt_sill = 1)', 'salt that may cross the wall (f_salt_sill = 1)'))]
    fig.legend(handles=handles, loc='lower center', ncol=3, bbox_to_anchor=(0.5, 0.0), fontsize=8)
    F.save(fig, 'setup.webp')


def section(ax, case, title):
    eta, zeta = profile(case)
    zlo, zhi = -6.0, 1.0
    for j in range(C.NY):
        xl, w = cells_x(j)
        if SEA[j]:
            F.rect(ax, xl, zlo, w, Z[j] - zlo, F.HIGH, zorder=1)
            F.rect(ax, xl, Z[j], w, TIDE - Z[j], SALT, zorder=1)
            continue
        lo = max(BASE[j], zlo)
        if BASE[j] > zlo:
            F.rect(ax, xl, zlo, w, BASE[j] - zlo, F.WALL, zorder=1)
        top = max(zeta[j], lo)
        F.rect(ax, xl, lo, w, top - lo, SALT, zorder=1)
        F.rect(ax, xl, top, w, max(eta[j], top) - top, FRESH, zorder=1)
        F.rect(ax, xl, max(eta[j], top), w, zhi - max(eta[j], top), F.GROUND, zorder=1)
    land = ~SEA
    xs, es = F.steps(XC[land], eta[land])
    ax.plot(xs, es, color=F.WATER_LINE, lw=1.1, zorder=4)
    ax.vlines(np.arange(XC[0] - C.DX / 2, XC[-1] + C.DX, C.DX), zlo, zhi, color='white', lw=0.4, zorder=3)
    ax.axhline(M.CREST, color=F.TEXT, lw=0.8, ls=(0, (4, 2)), zorder=5)
    ax.axhline(0.0, color=F.TEXT2, lw=0.8, ls=':', zorder=5)
    F.note(ax, XC[-1] + C.DX / 2 - 3, M.CREST + 0.1, T('天端 %.1f m' % M.CREST, 'crest %.1f m' % M.CREST),
           ha='right', va='bottom', color=F.TEXT,
           bbox=dict(fc='white', ec='none', pad=0.4, alpha=0.85), zorder=6)
    F.note(ax, XC[M.NSEA] - C.DX / 2 + 3, -0.1, T('初めの塩水の上面 0 m', 'initial salt surface 0 m'), ha='left', va='top',
           bbox=dict(fc='white', ec='none', pad=0.4, alpha=0.85), zorder=6)
    ax.set_xlim(XC[0] - C.DX / 2, XC[-1] + C.DX / 2)
    ax.set_ylim(zlo, zhi)
    ax.set_xlabel(T('海岸線からの距離 (m)', 'distance from the coastline (m)'))
    ax.set_title(title)
    return eta, zeta


def result():
    fig = F.plt.figure(figsize=(11.0, 7.8))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], hspace=0.5, wspace=0.3)
    gtop = gs[0, :].subgridspec(1, 2, wspace=0.06)
    a = fig.add_subplot(gtop[0, 0])
    b = fig.add_subplot(gtop[0, 1], sharey=a)
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])
    e = fig.add_subplot(gs[1, 2])

    ser = {case: series(case) for case, _, _ in CASES}
    tend = ser['sill'][0][-1]
    eta_s, zeta_s = section(a, 'sill', T('(a) sill(f_salt_sill = 1)、%.1f 年後' % tend,
                                         '(a) sill (f_salt_sill = 1) after %.1f years' % tend))
    eta_n, zeta_n = section(b, 'nosill', T('(b) nosill(f_salt_sill = 0。既定)、%.1f 年後' % tend,
                                           '(b) nosill (f_salt_sill = 0, default) after %.1f years' % tend))
    a.set_ylabel(T('標高 (m)', 'elevation (m)'))
    F.note(a, XC[M.NSEA] - C.DX / 2 + 3, -5.9, T('帯水層の底 %.0f m は下に省略' % BASE[-1], 'aquifer base %.0f m below the frame' % BASE[-1]),
           ha='left', va='bottom', color='white', zorder=6)
    F.plt.setp(b.get_yticklabels(), visible=False)
    for ax, zeta in ((a, zeta_s), (b, zeta_n)):
        F.label(ax, XC[JN] + 12, zeta[JN] - 0.3, T('壁の隣 ζ = %+.3f m' % zeta[JN], 'next to the wall ζ = %+.3f m' % zeta[JN]),
                ha='left', va='top')
    handles = [Patch(color=SALT, label=T('塩水', 'salt water')), Patch(color=FRESH, label=T('淡水', 'fresh water')),
               Patch(color=F.WALL, label=T('止水壁', 'cutoff wall')),
               Line2D([], [], color=F.WATER_LINE, lw=1.1, label=T('地下水位 η', 'water table η'))]
    b.legend(handles=handles, loc='lower right', ncol=2, fontsize=7.5, frameon=True, facecolor='white', edgecolor='none',
             framealpha=0.9)

    # (c) 壁の隣のセルの塩水の上面 − 天端
    F.band(c, -C.TOL['crest'], C.TOL['crest'], label=T('判定 1・2 の幅 ±%.2f m' % C.TOL['crest'],
                                                        'criteria 1, 2: ±%.2f m' % C.TOL['crest']))
    c.axhline(-C.TOL['drop'], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)),
              label=T('判定 4: −%.1f m 以下' % C.TOL['drop'], 'criterion 4: at most −%.1f m' % C.TOL['drop']))
    for case, col, name in CASES:
        t, dz, _, _ = ser[case]
        c.plot(t, dz, color=col, lw=1.4, marker='o', ms=3.5, label=name)
        F.label(c, t[-1] - 0.03, dz[-1] + (0.08 if case == 'sill' else -0.08), '%+.4f m' % dz[-1], ha='right',
                va='bottom' if case == 'sill' else 'top')
    c.set_xlabel(T('時間 (年)', 'time (years)'))
    c.set_ylabel(T('ζ − 天端 (m)(壁の隣のセル)', 'ζ − crest (m) (cell next to the wall)'))
    c.set_ylim(-1.15, 1.15)
    c.legend(loc='upper right', fontsize=7.2)
    F.grid(c)
    c.set_title(T('(c) 壁の隣の塩水の上面', '(c) Salt surface next to the wall'))

    # (d) 内陸の塩水の Φs の幅
    ylo = 1.0e-6
    F.band(d, ylo, C.TOL['phis'], label=T('判定 3 の幅 %.3f m 以下' % C.TOL['phis'],
                                           'criterion 3: at most %.3f m' % C.TOL['phis']))
    for case, col, name in CASES:
        t, _, span, _ = ser[case]
        d.plot(t[1:], span[1:], color=col, lw=1.4, marker='o', ms=3.5, label=name)
    d.set_yscale('log')
    d.set_ylim(ylo, 2.0e-2)
    d.set_xlim(0, tend + 0.05)
    t, _, span, _ = ser['sill']
    F.label(d, t[-1] - 0.02, 2.4e-6, T('sill の最後 %.0e m' % span[-1], 'sill at the end %.0e m' % span[-1]), ha='right', va='top')
    d.set_xlabel(T('時間 (年)', 'time (years)'))
    d.set_ylabel(T('Φs = η + εζ の最大 − 最小 (m)', 'max − min of Φs = η + εζ (m)'))
    d.legend(loc='upper right', fontsize=7.2)
    F.grid(d)
    d.set_title(T('(d) 内陸の塩水の Φs の幅', '(d) Spread of Φs in the inland salt'))

    # (e) 内陸の塩水の量
    above = (0.0 - M.CREST) / (0.0 - M.BASE)          # 初めの内陸の塩水のうち天端より上の割合
    e.axhline(100 * (1 - above), color=F.TEXT2, lw=0.9, ls=':',
              label=T('初めに天端より上の塩水(%.0f %%)を除いた量' % (100 * above),
                      'start minus the salt above the crest (%.0f %%)' % (100 * above)))
    for case, col, name in CASES:
        t, _, _, frac = ser[case]
        e.plot(t, 100 * frac, color=col, lw=1.4, marker='o', ms=3.5, label=name)
        F.label(e, t[-1] - 0.03, 100 * frac[-1] + 0.4, '%.1f %%' % (100 * frac[-1]), ha='right', va='bottom')
    e.set_ylim(76, 101.5)
    e.set_xlim(-0.05, tend + 0.05)
    e.set_xlabel(T('時間 (年)', 'time (years)'))
    e.set_ylabel(T('内陸の塩水(初めに対する %)', 'inland salt (% of the start)'))
    e.legend(loc='lower left', fontsize=7.2)
    F.grid(e)
    e.set_title(T('(e) 内陸に残った塩水', '(e) Salt left inland'))
    F.save(fig, 'gwsill.webp')


if __name__ == '__main__':
    setup()
    result()
