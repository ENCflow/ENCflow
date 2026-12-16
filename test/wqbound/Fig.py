#!/usr/bin/env python3
"""test/wqbound の図: 水質の台帳の系外との出入りと、水位規定セル。

  python3 Fig.py        → figs/setup.webp(配置)・figs/wqbound.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param.txt・param_rev.txt と data_wqbound/ の地盤高・海域マスク)から描く。
結果図は ./Run.sh の結果(result/・result_rev/ の wq.csv と濃度の分布 C*.txt)を読み、
検定(Check_wqbound.py)と同じ量 — 台帳の閉合残差・各経路の累積・逆流の濃度の上限と
規定セルの西隣の濃度 — を描く。
"""
import csv
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

TOL = 1.0e-6                     # Check_wqbound.py の TOL(閉合の相対残差・濃度の上限)
TOL_BC = 1.0e-3                  # Check_wqbound.py の境界濃度の許容(mg/L)
IN_COLS = ["in_point_g", "in_area_g", "in_map_g", "in_rain_g", "in_gwc_g", "in_bldup_g",
           "in_edge_g", "in_stage_g"]
OUT_COLS = ["decay_g", "to_gwc_g", "out_sea_g", "out_edge_g", "out_stage_g"]
MASS_COLS = ["mass_surface_g", "mass_gw_g", "mass_pool_g", "mass_dam_g", "mass_rs_g"]


def nml(name):
    """param ファイルの `名前 = 値, 値` の行を辞書にする(コメントと &・/ の行は読まない)。"""
    d = {}
    for line in open(os.path.join(HERE, name), encoding='utf-8'):
        s = line.split('!')[0].strip()
        if '=' not in s or s.startswith('&'):
            continue
        k, v = s.split('=', 1)
        d[k.replace(' ', '')] = [x.strip().strip("'\"") for x in v.split(',') if x.strip()]
    return d


def series(p, key, n):
    """時系列 key(:,k,n) の (時刻 min, 値) の配列。"""
    out, k = [], 1
    while '%s(:,%d,%d)' % (key, k, n) in p:
        out.append([float(x) for x in p['%s(:,%d,%d)' % (key, k, n)]])
        k += 1
    return np.array(out)


P = nml('param.txt')
R = nml('param_rev.txt')
NX, NY, DX = int(P['nx'][0]), int(P['ny'][0]), float(P['dx'][0])
NXR, DXR = int(R['nx'][0]), float(R['dx'][0])
Z = np.loadtxt(os.path.join(HERE, 'data_wqbound', P['fn_z'][0]))      # 行 1 が北
SW = np.loadtxt(os.path.join(HERE, 'data_wqbound', P['fn_sw'][0]))
INFLOW = [tuple(int(v) for v in P['inflow_cell(:,%d,1)' % k]) for k in (1, 2)]
Q_IN = float(P['inflow_val(:,1,1)'][1])
C_IN = float(P['wq_in_conc(1)'][0])
PT = tuple(int(v) for v in P['wq_pt_cell(:,1,1)'])
PT_LOAD = float(P['wq_pt_load(1)'][0])
STAGE = tuple(int(v) for v in P['stage_cell(:,1,1)'])
SRC = series(R, 'src_val', 1)               # (分, m3/s)
STG = series(R, 'stage_val', 1)             # (分, m)
STAGE_R = tuple(int(v) for v in R['stage_cell(:,1,1)'])
C0_R, CB_R = float(R['wq_c0'][0]), float(R['wq_stage_conc(1)'][0])
Z0_R, H0_R = float(R['z0'][0]), float(R['h0'][0])


def domain():
    """f_masktype = 2 の領域: 陸の全セルと、陸に 8 近傍で接する 1 セル幅の海セル(geoinfo の章)。"""
    land = SW <= 0
    pad = np.pad(land, 1)
    near = np.zeros_like(land)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            near |= pad[1 + dj:1 + dj + NY, 1 + di:1 + di + NX]
    return land, (~land) & near


def ledger(d):
    rows = list(csv.reader(open(os.path.join(HERE, d, 'wq.csv'))))
    head = rows[0]
    return {k: np.array([float(r[i]) for r in rows[1:]]) for i, k in enumerate(head)}


def closure(w):
    """Check_wqbound.py closure と同じ相対残差(行ごと)。"""
    m0 = sum(w[c][0] for c in MASS_COLS)
    ins = sum(w[c] for c in IN_COLS)
    outs = sum(w[c] for c in OUT_COLS)
    res = m0 + ins - outs - sum(w[c] for c in MASS_COLS)
    return np.abs(res) / np.maximum(m0 + ins, 1.0)


def conc_frames(d):
    """濃度の分布 C0000…(C9998・C9999 を除く)を、番号の順に 1 次元の配列で返す。"""
    out, k = [], 0
    while os.path.exists(os.path.join(HERE, d, 'C%04d.txt' % k)):
        out.append(np.loadtxt(os.path.join(HERE, d, 'C%04d.txt' % k)).ravel())
        k += 1
    return np.array(out)


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.05, 1.0], width_ratios=[1.0, 1.15, 0.85],
                          hspace=0.42, wspace=0.30)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[1, 2])

    # (a) param.txt の平面(北が上。セル (i, j) の中心は x = (i − 0.5)Δx、y = (NY − j + 0.5)Δx)
    land, sea = domain()
    L, W = NX * DX, NY * DX
    zl = np.where(land, Z, np.nan)
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list('ground', ['#f7f4ee', F.GROUND, F.HIGH])
    im = a.imshow(zl, extent=(0, L, 0, W), origin='upper', cmap=cmap, vmin=0.0, vmax=0.7,
                  interpolation='nearest', aspect='equal', zorder=0)
    xc = (np.arange(NX) + 0.5) * DX
    yc = W - (np.arange(NY) + 0.5) * DX
    cs = a.contour(xc, yc, zl, levels=np.arange(0.1, 0.7, 0.1), colors=[F.GROUND_LINE], linewidths=0.6, zorder=1)
    a.clabel(cs, fmt='%.1f m', fontsize=7, inline_spacing=2)
    for j in range(NY):
        for i in range(NX):
            if sea[j, i]:
                F.rect(a, i * DX, W - (j + 1) * DX, DX, DX, F.WATER, zorder=1)
            elif not land[j, i]:
                F.rect(a, i * DX, W - (j + 1) * DX, DX, DX, 'white', ec=F.GRID, lw=0.4, hatch='////', zorder=1)
    isea = np.where(sea.any(axis=0))[0]
    iout = np.where((~land & ~sea).any(axis=0))[0]
    F.label(a, (isea.mean() + 0.5) * DX, W / 2, T('海\nセル', 'sea\ncells'), ha='center', va='center')
    F.label(a, (iout.mean() + 0.5) * DX, W / 2, T('領域外', 'outside'), ha='center', va='center', rotation=90)
    # 壁(西の辺のうち流入の区間を除く所と、南の辺)
    jin = sorted(j for (_, j) in INFLOW)
    y_in0, y_in1 = W - jin[-1] * DX, W - (jin[0] - 1) * DX
    a.plot([0, 0], [0, y_in0], color=F.WALL, lw=2.4, solid_capstyle='butt', zorder=4)
    a.plot([0, 0], [y_in1, W], color=F.WALL, lw=2.4, solid_capstyle='butt', zorder=4)
    a.plot([0, (isea.min()) * DX], [0, 0], color=F.WALL, lw=2.4, solid_capstyle='butt', zorder=4)
    # 区間流入
    for yy in (y_in0 + 0.25 * (y_in1 - y_in0), y_in0 + 0.75 * (y_in1 - y_in0)):
        F.arrow(a, (-34, yy), (-2, yy))
    F.label(a, -36, y_in1 + 3, T('区間流入 %.1f m³/s\n濃度 %g mg/L' % (Q_IN, C_IN),
                                 'inflow %.1f m³/s\nat %g mg/L' % (Q_IN, C_IN)), ha='left', va='bottom')
    # 北の辺の自由流出
    for xx in np.arange(25, isea.min() * DX, 50):
        F.arrow(a, (xx, W + 1), (xx, W + 11))
    F.label(a, isea.min() * DX, W + 13, T('北の辺: 自由流出(out_edge)', 'north edge: free outflow (out_edge)'),
            ha='right', va='bottom')
    # 点源と水位規定セル
    xp, yp = (PT[0] - 0.5) * DX, W - (PT[1] - 0.5) * DX
    a.plot([xp], [yp], marker='*', ms=12, color=F.SERIES[1], mec='white', mew=0.6, zorder=6)
    F.label(a, xp + 6, yp + 4, T('点源 %g g/s' % PT_LOAD, 'point source %g g/s' % PT_LOAD), ha='left', va='bottom')
    xs, ys = (STAGE[0] - 1) * DX, W - STAGE[1] * DX
    F.rect(a, xs, ys, DX, DX, 'white', ec=F.WALL, lw=1.4, zorder=5)
    a.plot([xs + 2, xs + DX - 2], [ys + 2, ys + DX - 2], color=F.WALL, lw=0.8, zorder=6)
    a.plot([xs + 2, xs + DX - 2], [ys + DX - 2, ys + 2], color=F.WALL, lw=0.8, zorder=6)
    F.label(a, xs - 4, ys + DX / 2 + 4, T('水位規定セル (%d, %d)\nη = −999 m の排水口(out_stage)' % STAGE,
                                         'water-level cell (%d, %d)\ndrain, η = −999 m (out_stage)' % STAGE),
            ha='right', va='bottom')
    F.label(a, (isea.min() + 0.5) * DX, -4, T('海セル(out_sea)。潮位なし: z = 0、h = 0',
                                              'sea cells (out_sea); no tide: z = 0, h = 0'), ha='right', va='top')
    a.set_xlim(-40, L + 5)
    a.set_ylim(-14, W + 24)
    a.set_yticks([0, 40, 80])
    a.set_ylabel('y (m)')
    a.set_xlabel(T('x (m)  ― 地盤は東へ 1/667 で下り、北の行ほど高い(1 行 0.01 m)。Δx = Δy = %g m、n = 0.03'
                   % DX, 'x (m)  ― the ground falls east at 1/667 and rises 0.01 m per row to the north. '
                   'Δx = Δy = %g m, n = 0.03' % DX))
    a.set_title(T('(a) param.txt の平面(%d × %d セル。初めは乾いている。色と等高線は地盤高)' % (NX, NY),
                  '(a) param.txt, plan (%d × %d cells, dry at the start; colour and contours: ground level)'
                  % (NX, NY)))
    cb = fig.colorbar(im, ax=a, fraction=0.015, pad=0.01)
    cb.set_label(T('地盤高 (m)', 'ground (m)'))
    cb.set_ticks([0.0, 0.2, 0.4, 0.6])
    cb.outline.set_visible(False)

    # (b) param.txt の縦断(北の行と南の行の地盤)
    xcl = (np.arange(NX) + 0.5) * DX
    for j, col, ls, lab in ((NY - 1, F.SERIES[0], '-', T('南の行(行 %d)' % NY, 'south row (row %d)' % NY)),
                            (0, F.SERIES[1], (0, (4, 2)), T('北の行(行 1)', 'north row (row 1)'))):
        zz = np.where(land[j], Z[j], 0.0)       # 海セルの地盤は 0 に置かれる
        xs_, zs_ = F.steps(xcl, zz)
        b.plot(xs_, zs_, color=col, lw=1.4, ls=ls, label=lab)
    b.axhline(0.0, color=F.WATER_LINE, lw=0.9)
    b.axvspan(isea.min() * DX, (isea.max() + 1) * DX, color=F.WATER, lw=0, zorder=0)
    F.note(b, 5, 0.012, T('海面 0 m', 'sea level 0 m'), va='bottom')
    b.annotate('', xy=((STAGE[0] - 0.5) * DX, Z[STAGE[1] - 1, STAGE[0] - 1] + 0.005),
               xytext=((STAGE[0] - 0.5) * DX, 0.36),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8, mutation_scale=8))
    F.note(b, (STAGE[0] - 0.5) * DX, 0.37, T('水位規定\nセル', 'water-level\ncell'), ha='center', va='bottom')
    b.set_xlim(0, NX * DX)
    b.set_ylim(-0.05, 0.75)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('地盤高 (m)', 'ground level (m)'))
    b.set_title(T('(b) param.txt の縦断', '(b) param.txt, long profile'))
    b.legend(loc='upper right')
    F.grid(b)

    # (c) param_rev.txt の縦断
    L2 = NXR * DXR
    xr = (np.arange(NXR) + 0.5) * DXR
    zb = np.full(NXR, Z0_R)
    eta = zb + H0_R
    F.section(c, xr, zb, eta, zmin=Z0_R - 0.35, cells=False)
    eta_hi = STG[:, 1].max()
    F.rect(c, (STAGE_R[0] - 1) * DXR, Z0_R, DXR, eta_hi - Z0_R, 'white', ec=F.WALL, lw=1.2, zorder=5)
    c.plot([0, L2], [eta_hi, eta_hi], color=F.WATER_LINE, lw=0.9, ls=(0, (4, 2)), zorder=5)
    F.note(c, 60, eta_hi + 0.04, T('規定水位を %.1f m に上げた後の水面' % eta_hi,
                                   'water level after the stage rises to %.1f m' % eta_hi), va='bottom')
    F.label(c, L2 / 2 - 20, Z0_R + 0.5 * H0_R, T('初期 C = %g mg/L' % C0_R, 'initial C = %g mg/L' % C0_R),
            ha='center', va='center')
    F.arrow(c, (DXR / 2, eta_hi + 0.55), (DXR / 2, 0.06))
    F.label(c, DXR * 1.6, eta_hi + 0.52, T('湧き出し %.1f m³/s(清水)' % SRC[0, 1],
                                           'source %.1f m³/s (clean water)' % SRC[0, 1]), ha='left', va='center')
    F.label(c, L2 - 2, eta_hi + 0.30, T('水位規定セル\n境界濃度 %g mg/L' % CB_R, 'water-level cell\nboundary %g mg/L' % CB_R),
            ha='right', va='center')
    F.dim(c, (0, Z0_R - 0.2), (L2, Z0_R - 0.2), T('%d セル × %g m' % (NXR, DXR), '%d cells × %g m' % (NXR, DXR)))
    F.dim(c, (L2 * 0.8, Z0_R), (L2 * 0.8, Z0_R + H0_R), '%g m' % H0_R, offset=(14, 0))
    c.set_xlim(-4, L2 + 4)
    c.set_ylim(Z0_R - 0.35, eta_hi + 0.75)
    c.set_xlabel(T('西端からの距離 (m)', 'distance from the west end (m)'))
    c.set_ylabel(T('高さ (m)', 'elevation (m)'))
    c.set_title(T('(c) param_rev.txt の縦断(%d × 1 セル)' % NXR, '(c) param_rev.txt, section (%d × 1 cells)' % NXR))

    # (d) param_rev.txt の規定水位と湧き出しの時刻
    t = np.linspace(0, 120, 601)
    son = SRC[SRC[:, 1] > 0, 0]
    d.axvspan(son.min(), son.max(), color=F.WINDOW, lw=0, zorder=0)
    F.note(d, (son.min() + son.max()) / 2, 0.60, T('湧き出し\n%.1f m³/s' % SRC[0, 1], 'source\n%.1f m³/s' % SRC[0, 1]),
           ha='center', va='center', color=F.TEXT)
    d.plot(t, np.interp(t, STG[:, 0], STG[:, 1]), color=F.THEORY, lw=1.6)
    F.note(d, 92, 0.46, T('規定水位', 'stage'), ha='left', va='top', color=F.TEXT)
    d.set_xlim(0, 120)
    d.set_ylim(-0.1, 0.75)
    d.set_xticks([0, 30, 60, 90, 120])
    d.set_xlabel(T('時刻 (分)', 'time (min)'))
    d.set_ylabel(T('規定水位 (m)', 'stage level (m)'))
    d.set_title(T('(d) param_rev.txt の外力', '(d) param_rev.txt, forcing'))
    F.grid(d)
    F.save(fig, 'setup.webp')


def result():
    w = ledger('result')
    v = ledger('result_rev')
    fig = F.plt.figure(figsize=(11.6, 7.6))
    gs = fig.add_gridspec(2, 6, hspace=0.48, wspace=1.15)
    a = fig.add_subplot(gs[0, :4])
    b = fig.add_subplot(gs[0, 4:])
    c = fig.add_subplot(gs[1, :2])
    d = fig.add_subplot(gs[1, 2:4])
    e = fig.add_subplot(gs[1, 4:])

    # (a) param.txt の台帳
    t = w['time_s'] / 60.0
    for k, (col, lab) in enumerate((('in_edge_g', T('区間流入から入った量 in_edge', 'in_edge: entered by the inflow')),
                                    ('in_point_g', T('点源 in_point', 'in_point: point source')),
                                    ('out_stage_g', T('水位規定セルへ out_stage', 'out_stage: to the water-level cell')),
                                    ('out_sea_g', T('海セルへ out_sea', 'out_sea: to the sea cells')),
                                    ('out_edge_g', T('北の辺から out_edge', 'out_edge: through the north edge')),
                                    ('mass_surface_g', T('地表の質量 mass_surface', 'mass_surface: on the surface')))):
        a.plot(t, w[col], color=F.SERIES[k], lw=1.6 if col != 'mass_surface_g' else 2.4, marker='o', ms=3,
               label=lab, zorder=3)
    bal = (sum(w[c_] for c_ in IN_COLS) - sum(w[c_] for c_ in OUT_COLS) + sum(w[c_][0] for c_ in MASS_COLS))
    a.plot(t, bal, color=F.THEORY, lw=1.0, ls=(0, (3, 2)), label=T('初期の質量 + 入力 − 流出', 'initial + inputs − outflows'),
           zorder=4)
    a.set_xlim(0, 61)
    a.set_ylim(-80, 3800)
    a.set_xlabel(T('時刻 (分)', 'time (min)'))
    a.set_ylabel(T('累積・現在の質量 (g)', 'cumulative / current mass (g)'))
    a.set_title(T('(a) param.txt の台帳 wq.csv', '(a) param.txt, ledger wq.csv'))
    a.legend(loc='upper left', ncol=2)
    F.grid(a)

    # (b) 閉合残差(判定 1・3)
    floor = 1e-12
    F.band(b, floor, TOL, label=T('許容 1e-6 以下', 'tolerance ≤ 1e-6'))
    for k, (ww, lab) in enumerate(((w, 'param.txt'), (v, 'param_rev.txt'))):
        r = closure(ww)
        b.plot(ww['time_s'] / 60.0, np.maximum(r, 3e-12), color=F.SERIES[k], lw=1.0, marker='o', ms=3.5,
               label=lab + T('(最大 %.1e)' % r.max(), ' (max %.1e)' % r.max()), zorder=3)
    F.note(b, 2, 5e-12, T('0 は 3e-12 に描く', 'zeros drawn at 3e-12'), va='bottom', fontsize=7)
    b.set_yscale('log')
    b.set_ylim(1e-12, 1e-4)
    b.set_xlim(-2, 122)
    b.set_xticks([0, 30, 60, 90, 120])
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel(T('閉合の相対残差', 'relative closure residual'))
    b.set_title(T('(b) 台帳の閉合', '(b) Ledger closure'))
    b.legend(loc='upper left')
    F.grid(b)

    # (c) param_rev.txt の濃度の縦断(規定セルは除く)
    cf = conc_frames('result_rev')
    xr = (np.arange(NXR) + 0.5) * DXR
    n_in = STAGE_R[0] - 1
    F.band(c, C0_R, C0_R * (1 + TOL))
    c.axhline(C0_R, color=F.THEORY, lw=0.9)
    c.axhline(CB_R, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    F.note(c, 4, C0_R + 0.025, T('初期濃度 = 上限 %g mg/L' % C0_R, 'initial = upper bound %g mg/L' % C0_R), va='bottom')
    F.note(c, 4, CB_R + 0.025, T('境界濃度 %g mg/L' % CB_R, 'boundary %g mg/L' % CB_R), va='bottom')
    for k, (n, lab) in enumerate(((6, T('60 分', '60 min')), (8, T('80 分', '80 min')), (12, T('120 分', '120 min')))):
        c.plot(xr[:n_in], cf[n][:n_in], color=F.SERIES[k], lw=1.5, label=lab)
    c.set_xlim(0, NXR * DXR)
    c.set_ylim(-0.03, 1.12)
    c.set_xlabel(T('西端からの距離 (m)', 'distance from the west end (m)'))
    c.set_ylabel(T('濃度 C (mg/L)', 'concentration C (mg/L)'))
    c.set_title(T('(c) param_rev.txt の濃度', '(c) param_rev.txt, concentration'))
    c.legend(loc='lower right')
    F.grid(c)

    # (d) 判定 4・5 の値: 全セルの最大濃度と、規定セルの西隣の濃度
    tm = np.arange(len(cf)) * 10.0
    d.axhline(C0_R, color=F.THEORY, lw=0.9)
    d.errorbar([tm[-1]], [CB_R], yerr=[[TOL_BC], [TOL_BC]], color=F.TEXT2, lw=0, elinewidth=6, alpha=0.35)
    d.plot(tm, cf.max(axis=1), color=F.SERIES[0], lw=1.2, marker='o', ms=4, label=T('全セルの最大', 'largest over the cells'))
    d.plot(tm, cf[:, n_in - 1], color=F.SERIES[1], lw=1.2, marker='s', ms=4,
           label=T('規定セルの西隣 (i = %d)' % (n_in), 'next to the water-level cell (i = %d)' % (n_in)))
    F.note(d, 2, C0_R + 0.025, T('上限 %g mg/L' % C0_R, 'upper bound %g mg/L' % C0_R), va='bottom')
    F.note(d, 118, CB_R - 0.05, T('終わりに %g ± %g' % (CB_R, TOL_BC), 'end: %g ± %g' % (CB_R, TOL_BC)),
           ha='right', va='top')
    d.set_xlim(-3, 123)
    d.set_ylim(-0.03, 1.12)
    d.set_xticks([0, 30, 60, 90, 120])
    d.set_xlabel(T('時刻 (分)', 'time (min)'))
    d.set_ylabel(T('濃度 (mg/L)', 'concentration (mg/L)'))
    d.set_title(T('(d) 逆流の濃度(10 分ごと)', '(d) Reverse flow (every 10 min)'))
    d.legend(loc='lower left')
    F.grid(d)

    # (e) param_rev.txt の台帳
    tv = v['time_s'] / 60.0
    son = SRC[SRC[:, 1] > 0, 0]
    t_lo = STG[STG[:, 1] == STG[:, 1].min(), 0].max()     # 規定水位を上げ始める時刻
    t_hi = STG[STG[:, 1] == STG[:, 1].max(), 0].min()     # 上げ終わる時刻
    for k, (col, lab) in enumerate((('out_stage_g', 'out_stage'), ('in_stage_g', 'in_stage'),
                                    ('mass_surface_g', 'mass_surface'))):
        e.plot(tv, v[col], color=F.SERIES[k], lw=1.4, marker='o', ms=2.5, label=lab)
    e.axvspan(son.min(), son.max(), color=F.WINDOW, lw=0, zorder=0, label=T('湧き出しの期間', 'source on'))
    e.axvspan(t_lo, t_hi, color=F.BAND, lw=0, zorder=0, label=T('規定水位を上げる期間', 'stage rising'))
    e.set_xlim(0, 120)
    e.set_ylim(-60, 4300)
    e.set_xticks([0, 30, 60, 90, 120])
    e.set_xlabel(T('時刻 (分)', 'time (min)'))
    e.set_ylabel(T('累積・現在の質量 (g)', 'cumulative / current mass (g)'))
    e.set_title(T('(e) param_rev.txt の台帳', '(e) param_rev.txt, ledger'))
    e.legend(loc='upper right', frameon=True, framealpha=1.0, facecolor='white', edgecolor='none')
    F.grid(e)
    F.save(fig, 'wqbound.webp')


if __name__ == '__main__':
    setup()
    if os.path.exists(os.path.join(HERE, 'result_rev', 'wq.csv')):
        result()
    else:
        print(T('result_rev/wq.csv がありません。先に ./Run.sh を実行してください(配置図だけ描きました)',
                'result_rev/wq.csv not found; run ./Run.sh first (only the setup figure was drawn)'))
