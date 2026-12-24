#!/usr/bin/env python3
"""test/diffusion の図: 運動方程式の拡散項のガウス形ジェット・ベンチマーク。

  python3 Fig.py        → figs/setup.webp(配置)・figs/profile.webp(結果)・figs/walls.svg(仮想壁面の構成)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt・param_fine.txt の値(領域・格子・時間刻み・ν・プローブ)と、Check_analytic.py の定数
(U0・σ²・ν・yc。user_initial.f90 の jet_gaussian と対)から描く。結果の図は ./Run.sh の結果(result/ と
result_fine/ のプローブ CSV、result/ の流速 u の分布)を読み、Check_analytic.py と同じ解析解と比べる。
(c) の点線は、セルの流速をエッジの流速から作り直すときの平滑化 (p_d/4)Δ²∂²u/∂y² の見積もり
(developer.md §20)。walls.svg は param_wall.txt・param_still.txt の幾何(make_walls.py)と、result_wall/ の
プローブ CSV・流速 u の分布から描く。
"""
import glob
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
sys.path.insert(0, HERE)
import Check_analytic as C  # noqa: E402
import make_walls as W  # noqa: E402

G = 9.8                                  # 重力加速度(ENCflow の値)
PD = 2.0 / (2.0 + math.sqrt(2.0))        # p_diagratio の既定(param.txt に書いていない)


def param(name, path):
    """param*.txt の `name = 値` を数で返す(コメントの行を除く)。"""
    for line in open(os.path.join(HERE, path), encoding='utf-8'):
        s = line.split('!')[0].strip()
        m = re.match(r'%s\s*=\s*([-+0-9.eEdD]+)\s*$' % re.escape(name), s)
        if m:
            return float(m.group(1))
    raise KeyError(name)


def probes_xy(path):
    """&list_record の pbxy(1:2,k) = ix, iy"""
    out = []
    for line in open(os.path.join(HERE, path), encoding='utf-8'):
        m = re.match(r'\s*pbxy\(1:2,\s*\d+\)\s*=\s*(\d+)\s*,\s*(\d+)', line.split('!')[0])
        if m:
            out.append((int(m.group(1)), int(m.group(2))))
    return out


U0, SIGMA2, NU, YC, TOL = C.U0, C.SIGMA2, C.NU, C.YC, C.TOL
SIGMA = math.sqrt(SIGMA2)
LX, LY = param('lx', 'param.txt'), param('ly', 'param.txt')
NX, NY = int(param('nx', 'param.txt')), int(param('ny', 'param.txt'))
DT, TT, H0 = param('dt', 'param.txt'), param('tt', 'param.txt'), param('h0', 'param.txt')
NU_P = param('p_diffusion_nu', 'param.txt')
DX = LX / NX
NX2, DT2 = int(param('nx', 'param_fine.txt')), param('dt', 'param_fine.txt')
DX2 = LX / NX2
PROBES = probes_xy('param.txt')
C0 = math.sqrt(G * H0)
WSUM = 4 * (1 - PD) + 4 * PD / 2          # 9 点ラプラシアンの重みの和 × Δ²(= 4 − 2 p_d)


def numax(dx, dt):
    return dx * dx / (WSUM * dt)


def uana(r, t):
    s2 = SIGMA2 + 2.0 * NU * np.asarray(t, float)
    return U0 * np.sqrt(SIGMA2 / s2) * np.exp(-np.asarray(r, float) ** 2 / (2.0 * s2))


def uana_yy(r, t):
    """解析解の ∂²u/∂y²"""
    s2 = SIGMA2 + 2.0 * NU * np.asarray(t, float)
    return uana(r, t) * (np.asarray(r, float) ** 2 / s2 - 1.0) / s2


def read_probes(res, dy):
    """[(r, t(s), u)]。r は Check_analytic.py と同じ |(iy − 0.5) dy − yc|。"""
    out = []
    for fn in sorted(glob.glob(os.path.join(HERE, res, 'probes', 'probe*.csv'))):
        iy, t, u = None, [], []
        for line in open(fn):
            if line.startswith('#'):
                if line.startswith('# iy'):
                    iy = int(line.split(',')[1])
                continue
            c = line.split(',')
            if len(c) < 5:
                continue
            t.append(float(c[1]) * 60.0)
            u.append(float(c[4]))
        out.append((abs((iy - 0.5) * dy - YC), np.array(t), np.array(u)))
    return out


def setup():
    fig = F.plt.figure(figsize=(11.0, 4.0))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.6, 1.0, 0.8], wspace=0.28)
    a, b, c = (fig.add_subplot(gs[0, k]) for k in range(3))

    # (a) 平面: 初期の流速(x に一様、y にガウス形)・中央の列・プローブ
    y = LY - (np.arange(NY) + 0.5) * DX
    u0 = uana(np.abs(y - YC), 0.0)
    cmap = F.matplotlib.colors.LinearSegmentedColormap.from_list('u', ['#f3f8fe', F.WATER_LINE])
    a.imshow(np.tile(u0[:, None], (1, 8)), extent=(0, LX, 0, LY), origin='upper', aspect='auto',
             cmap=cmap, vmin=0.0, vmax=U0, zorder=0)
    for x0, y0, x1, y1 in ((0, 0, LX, 0), (LX, 0, LX, LY), (LX, LY, 0, LY), (0, LY, 0, 0)):
        a.plot([x0, x1], [y0, y1], color=F.WALL, lw=3.0, solid_capstyle='projecting', zorder=4)
    xc = (PROBES[0][0] - 0.5) * DX
    a.plot([xc, xc], [0, LY], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)), zorder=3)
    for k, (ix, iy) in enumerate(PROBES):
        yp = LY - (iy - 0.5) * DX
        F.probe(a, xc, yp, 'r = %.0f m' % abs(yp - YC), color=F.SERIES[k])
    reach = C0 * TT
    for xr in (reach, LX - reach):
        a.plot([xr, xr], [0, LY], color=F.TEXT2, lw=0.8, ls=(0, (1, 2)), zorder=3)
    F.label(a, reach + 2, LY - 4, T('壁から %.0f m\n(長波が %.1f s で\n進む距離)' % (reach, TT),
                                    '%.0f m from\nthe wall\n(long wave\nin %.1f s)' % (reach, TT)),
            ha='left', va='top')
    for yy in (YC - 8, YC, YC + 8):
        F.arrow(a, (150, yy), (174, yy))
    F.label(a, 162, YC + 12, T('u は x に一様、v = 0\n(濃さ = 初期の流速)', 'u uniform in x, v = 0\n(shade = initial velocity)'),
            ha='center', va='bottom')
    F.label(a, 4, 4, T('%d × %d セル、Δx = Δy = %.0f m' % (NX, NY, DX), '%d × %d cells, Δx = Δy = %.0f m' % (NX, NY, DX)),
            ha='left', va='bottom')
    F.label(a, xc + 3, LY - 4, T('中央の列\n(x = %.1f m)' % xc, 'middle column\n(x = %.1f m)' % xc), ha='left', va='top')
    a.set_xlim(-3, LX + 3)
    a.set_ylim(-3, LY + 3)
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面 %.0f m × %.0f m(4 辺とも壁、平らで摩擦なし)' % (LX, LY),
                  '(a) Plan, %.0f m × %.0f m (walls, flat, frictionless)' % (LX, LY)))

    # (b) 中央の列の断面: 初期のガウス形と t = TT の解析解
    yy = np.linspace(0, LY, 801)
    b.plot(yy, uana(np.abs(yy - YC), 0.0), color=F.WATER_LINE, lw=1.6, label=T('初期(t = 0)', 'initial (t = 0)'))
    b.plot(yy, uana(np.abs(yy - YC), TT), color=F.THEORY, lw=1.2, ls=(0, (4, 2)),
           label=T('解析解(t = %.1f s)' % TT, 'analytical (t = %.1f s)' % TT))
    for k, (ix, iy) in enumerate(PROBES):
        yp = LY - (iy - 0.5) * DX
        F.probe(b, yp, float(uana(abs(yp - YC), 0.0)), None, color=F.SERIES[k])
    ue = U0 * math.exp(-0.5)
    F.dim(b, (YC - SIGMA, ue), (YC + SIGMA, ue), '2σ = %.0f m' % (2 * SIGMA))
    F.label(b, YC, U0 * 1.03, 'U0 = %.2f m/s' % U0, ha='center', va='bottom')
    F.note(b, 2, 0.045, T('点: プローブ', 'dots: probes'), ha='left', va='bottom', color=F.TEXT)
    b.set_xlim(0, LY)
    b.set_ylim(-0.002, U0 * 1.45)
    b.set_xlabel('y (m)')
    b.set_ylabel(T('流速 u (m/s)', 'velocity u (m/s)'))
    b.legend(loc='upper left')
    b.set_title(T('(b) 中央の列の流速', '(b) Velocity along the middle column'))

    # (c) 拡散項の 9 点ラプラシアンの重み
    for q in range(3):
        for r in range(3):
            F.rect(c, q, r, 1, 1, F.WATER if (q, r) == (1, 1) else '#eef5fd', ec=F.TEXT2, lw=0.6)
    wa, wd = 1 - PD, PD / 2
    F.links(c, 1.5, 1.5, d=1.0, widths={k: (wa if len(k) == 1 else wd) / wd * 1.1 for k in
                                         ('E', 'N', 'W', 'S', 'NE', 'NW', 'SW', 'SE')})
    F.label(c, 2.55, 1.62, '%.3f' % wa, ha='center', va='bottom')
    F.label(c, 2.55, 2.62, '%.3f' % wd, ha='center', va='bottom')
    F.note(c, 1.5, -0.12,
           T('重み l/(A r) × Δ²: 軸 1 − p_d、斜め p_d/2\n和 4 − 2p_d = %.2f\n'
             'ν_max = Δx²/((4 − 2p_d) Δt)\n= %.2f m²/s(Δx = %.0f m)、%.2f m²/s(%.1f m)\nν = %.0f m²/s'
             % (WSUM, numax(DX, DT), DX, numax(DX2, DT2), DX2, NU_P),
             'weight l/(A r) × Δ²: axis 1 − p_d, diagonal p_d/2\nsum 4 − 2p_d = %.2f\n'
             'ν_max = Δx²/((4 − 2p_d) Δt)\n= %.2f m²/s (Δx = %.0f m), %.2f m²/s (%.1f m)\nν = %.0f m²/s'
             % (WSUM, numax(DX, DT), DX, numax(DX2, DT2), DX2, NU_P)),
           ha='center', va='top', color=F.TEXT)
    c.set_xlim(-0.6, 3.6)
    c.set_ylim(-2.5, 3.1)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(c) 拡散項の 8 方向の重み', '(c) Weights of the diffusion term'))
    F.save(fig, 'setup.webp')


def profile():
    coarse = read_probes('result', DX)
    fine = read_probes('result_fine', DX2) if os.path.isdir(os.path.join(HERE, 'result_fine', 'probes')) else []
    fig, axs = F.figure(2, 2, width=11.0, height=7.6)
    a, b, c, d = axs.ravel()

    # (a) プローブの流速 u(t)
    tt = np.linspace(0, TT, 300)
    for k, (r, t, u) in enumerate(coarse):
        a.plot(tt, uana(r, tt), color=F.THEORY, lw=0.9, zorder=2)
        a.plot(t[::2], u[::2], 'o', ms=4.5, mfc='none', mec=F.SERIES[k], mew=1.1, zorder=3,
               label='r = %.0f m' % r)
        F.note(a, TT + 0.15, float(uana(r, TT)), 'r = %.0f m' % r, ha='left', va='center', color=F.TEXT)
    for k, (r, t, u) in enumerate(fine):
        a.plot(t[1::2], u[1::2], 'x', ms=4.5, color=F.SERIES[k], mew=1.0, zorder=3)
    a.plot([], [], color=F.THEORY, lw=0.9, label=T('解析解', 'analytical'))
    a.plot([], [], 'o', ms=4.5, mfc='none', mec=F.TEXT2, label='Δx = %.0f m' % DX)
    if fine:
        a.plot([], [], 'x', ms=4.5, color=F.TEXT2, label='Δx = %.1f m' % DX2)
    h, lab = a.get_legend_handles_labels()
    a.legend(h[len(coarse):], lab[len(coarse):], loc='upper right', ncol=3, bbox_to_anchor=(1.0, 1.0))
    a.set_xlim(0, TT * 1.12)
    a.set_ylim(0, U0 * 1.12)
    a.set_xlabel('t (s)')
    a.set_ylabel(T('流速 u (m/s)', 'velocity u (m/s)'))
    F.grid(a)
    a.set_title(T('(a) プローブの流速', '(a) Velocity at the probes'))

    # (b) 中央の列の断面(Δx = 1 m)
    times = {}
    for line in open(os.path.join(HERE, 'result', 'FILENUMBER.csv')):
        if line.startswith('#'):
            continue
        p = line.split(',')
        if int(p[0]) < 9000:
            times[int(p[0])] = float(p[2])
    y = LY - (np.arange(NY) + 0.5) * DX
    ix = PROBES[0][0] - 1
    yy = np.linspace(0, LY, 801)
    for k, n in enumerate(sorted(times)):
        u = np.loadtxt(os.path.join(HERE, 'result', 'u%04d.txt' % n))[:, ix]
        b.plot(yy - YC, uana(np.abs(yy - YC), times[n]), color=F.SERIES[k], lw=1.2,
               label=T('t = %.2f s' % times[n], 't = %.2f s' % times[n]))
        b.plot(y[::2] - YC, u[::2], 'o', ms=3.8, mfc='none', mec=F.SERIES[k], mew=1.0)
    b.plot([], [], 'o', ms=3.8, mfc='none', mec=F.TEXT2, label=T('計算(Δx = %.0f m)' % DX, 'computed (Δx = %.0f m)' % DX))
    b.plot([], [], color=F.TEXT2, lw=1.2, label=T('解析解', 'analytical'))
    b.set_xlim(-45, 45)
    b.set_xlabel('y − yc (m)')
    b.set_ylabel(T('流速 u (m/s)', 'velocity u (m/s)'))
    b.legend(loc='upper right')
    F.grid(b)
    b.set_title(T('(b) 中央の列の断面', '(b) Section along the middle column'))

    # (c) 誤差の時間変化と、セルの流速の作り直しによる平滑化の見積もり
    for grid_, dy, ls, mk in ((coarse, DX, '-', 'o'), (fine, DX2, (0, (4, 2)), 'x')):
        for k, (r, t, u) in enumerate(grid_):
            e = u - uana(r, t)
            c.plot(t, e * 1e5, color=F.SERIES[k], lw=1.1, ls=ls)
            tp = np.linspace(t[1], TT, 200)
            c.plot(tp, PD / 4 * dy * dy * uana_yy(r, tp) * 1e5, color=F.SERIES[k], lw=0.9, ls=(0, (1, 1.5)))
    c.axhline(0, color=F.TEXT2, lw=0.6)
    c.plot([], [], color=F.TEXT2, lw=1.1, label=T('計算 − 解析解(Δx = %.0f m)' % DX, 'computed − analytical (Δx = %.0f m)' % DX))
    if fine:
        c.plot([], [], color=F.TEXT2, lw=1.1, ls=(0, (4, 2)),
               label=T('同(Δx = %.1f m)' % DX2, 'the same (Δx = %.1f m)' % DX2))
    c.plot([], [], color=F.TEXT2, lw=0.9, ls=(0, (1, 1.5)),
           label=T('平滑化の見積もり (p_d/4)Δ²∂²u/∂y²', 'smoothing estimate (p_d/4)Δ²∂²u/∂y²'))
    c.legend(loc='lower right')
    c.set_xlim(0, TT)
    c.set_xlabel('t (s)')
    c.set_ylabel(T('誤差 (10⁻⁵ m/s)', 'error (10⁻⁵ m/s)'))
    F.grid(c)
    c.set_title(T('(c) 誤差の時間変化(色は (a) のプローブ)', '(c) Error in time (colours: probes of (a))'))

    # (d) 判定: プローブごとの最大の誤差と許容値
    rows = [('%.0f m' % DX, coarse), ('%.1f m' % DX2, fine)]
    xs, k0 = [], 0
    for g, (lab, grid_) in enumerate(rows):
        for k, (r, t, u) in enumerate(grid_):
            err = np.abs(u - uana(r, t)).max()
            x = g * 5 + k
            d.bar(x, err, 0.75, color=F.SERIES[k], zorder=3)
            F.note(d, x, err * 1.15, '%.1e' % err, ha='center', va='bottom', color=F.TEXT, fontsize=7)
            xs.append((x, 'r = %.0f' % round(r)))
        if grid_:
            F.label(d, g * 5 + 1.5, 2.0e-4, 'Δx = ' + lab, ha='center', va='bottom')
        k0 += 1
    d.axhline(TOL, color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
              label=T('許容 %.0e m/s(U0 の %.0f %%)' % (TOL, 100 * TOL / U0),
                      'tolerance %.0e m/s (%.0f %% of U0)' % (TOL, 100 * TOL / U0)))
    d.axhline(5e-6, color=F.TEXT2, lw=0.9, ls=(0, (1, 1.5)),
              label=T('印字の丸め 5e-06 m/s(最終桁の半分)', 'print rounding 5e-06 m/s (half the last digit)'))
    d.legend(loc='upper left')
    d.set_yscale('log')
    d.set_ylim(1e-6, 1e-2)
    d.set_xticks([x for x, _ in xs])
    d.set_xticklabels([s for _, s in xs], fontsize=8)
    d.set_xlim(-0.8, 9.6)
    d.set_xlabel(T('プローブ(m)', 'probe (m)'))
    d.set_ylabel(T('最大の誤差 |計算 − 解析解| (m/s)', 'largest error |computed − analytical| (m/s)'))
    F.grid(d, axis='y')
    d.set_title(T('(d) 判定(Check_analytic.py)', '(d) Check (Check_analytic.py)'))
    fig.tight_layout()
    F.save(fig, 'profile.webp')
    for name, grid_, dy in (('dx=%g' % DX, coarse, DX), ('dx=%g' % DX2, fine, DX2)):
        for r, t, u in grid_:
            e = u - uana(r, t)
            res = (e - PD / 4 * dy * dy * uana_yy(r, t))[1:]
            print('%-7s r=%6.2f  max|e| %.3e (t = %.2f s)  max|e - smoothing| (t > 0) %.2e'
                  % (name, r, np.abs(e).max(), t[np.argmax(np.abs(e))], np.abs(res).max()))
    print('nu_max %.2f / %.2f m2/s; smoothing at the centre at t = 0: %.2e / %.2e m/s'
          % (numax(DX, DT), numax(DX2, DT2), PD / 4 * DX ** 2 * U0 / SIGMA2, PD / 4 * DX2 ** 2 * U0 / SIGMA2))


def walls():
    """仮想壁面のある 2 つの構成: still の平面、wall の断面と誤差"""
    fig = F.plt.figure(figsize=(12.0, 4.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[0.95, 1.25, 1.1], wspace=0.28)
    a, b, c = (fig.add_subplot(gs[0, k]) for k in range(3))

    # (a) param_still の平面
    dx = param('dx', 'param_still.txt')
    lx, ly = W.NX_STILL * dx, W.NY_STILL * dx
    top = lambda j: ly - (j - 1) * dx                      # 行 j の北の辺
    F.rect(a, 0, 0, lx, ly, F.GROUND)
    boxes = ((0, lx, W.RIVER, T('川', 'river')), (dx, lx - dx, W.PLOT, T('水田', 'paddy')), (0, lx, W.SEA, T('海側', 'sea side')))
    for x0, x1, (j0, j1), name in boxes:
        y0, y1, xm = top(j1 + 1), top(j0), lx / 2
        F.rect(a, x0, y0, xm - x0, y1 - y0, '#8fbdf0')
        F.rect(a, xm, y0, x1 - xm, y1 - y0, F.WATER)
        ym = (y0 + y1) / 2
        F.arrow(a, (xm - 7, ym), (xm + 7, ym))
        F.label(a, x0 + 1.5, ym, name, ha='left', va='center')
    for j in (W.RIVER[1] + 1, W.SEA[0]):
        a.plot([0, lx], [top(j)] * 2, color=F.WALL, lw=3.0, solid_capstyle='butt', zorder=4)
    x0, x1, y0, y1 = dx, lx - dx, top(W.PLOT[1] + 1), top(W.PLOT[0])
    a.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], color=F.WALL, lw=1.8, zorder=4)
    for y in (0, ly):
        a.plot([0, lx], [y, y], color=F.WALL, lw=3.0, solid_capstyle='projecting', zorder=4)
    for x in (0, lx):
        a.plot([x, x], [0, ly], color=F.TEXT2, lw=1.0, ls=(0, (4, 2)), zorder=4)
    for y, name in ((top(W.RIVER[1] + 1), T('堤防', 'levee')), (y1, T('畦畔', 'ridge')), (top(W.SEA[0]), T('海岸堤防', 'seawall'))):
        F.note(a, lx + 1.5, y, name, ha='left', va='center', color=F.TEXT)
    for j0, j1 in ((W.RIVER[1] + 1, W.PLOT[0] - 1), (W.PLOT[1] + 1, W.SEA[0] - 1)):
        F.label(a, lx / 2, (top(j0) + top(j1 + 1)) / 2, T('陸の静水(水位 %.1f m)' % W.E_STILL, 'land: still water (%.1f m)' % W.E_STILL),
                ha='center', va='center')
    F.note(a, lx / 4, ly + 1.5, T('水位 %.1f m' % (W.E_STILL + W.E_STEP), 'level %.1f m' % (W.E_STILL + W.E_STEP)), ha='center', va='bottom', color=F.TEXT)
    F.note(a, 3 * lx / 4, ly + 1.5, '%.1f m' % W.E_STILL, ha='center', va='bottom', color=F.TEXT)
    F.note(a, lx / 2, -2.0, T('破線: 側方 Neumann の辺(型 3)', 'dashed: lateral Neumann edges (type 3)'), ha='center', va='top', color=F.TEXT)
    a.set_xlim(-2, lx + 16)
    a.set_ylim(-7, ly + 7)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) param_still.txt の平面', '(a) Plan of param_still.txt'))

    # (b) param_wall の中央の列の断面
    d = YC - W.J_WALL * DX
    y = YC - (np.arange(W.NY_WALL) + 0.5) * DX             # 中心から北へ測った距離
    times = {}
    for line in open(os.path.join(HERE, 'result_wall', 'FILENUMBER.csv')):
        if not line.startswith('#') and int(line.split(',')[0]) < 9000:
            times[int(line.split(',')[0])] = float(line.split(',')[2])
    ix = PROBES[0][0] - 1
    for k, n in enumerate(sorted(times)[1:]):
        u = np.loadtxt(os.path.join(HERE, 'result_wall', 'u%04d.txt' % n))[:, ix]
        for y0, y1 in ((-45, d - 1e-6), (d + 1e-6, 45)):
            yy = np.linspace(y0, y1, 300)
            b.plot(yy, [C.uwall(q, times[n], d) for q in yy], color=F.SERIES[k], lw=1.3,
                   label='t = %.2f s' % times[n] if y0 < 0 else None)
        b.plot(y, u, 'o', ms=3.0, mfc='none', mec=F.SERIES[k], mew=0.8, zorder=3)
    yy = np.linspace(-45, 45, 400)
    b.plot([], [], color=F.TEXT, lw=1.3, label=T('壁で反射する解析解', 'reflected at the wall'))
    b.plot([], [], 'o', ms=3.0, mfc='none', mec=F.TEXT, mew=0.8, label=T('計算', 'computed'))
    b.plot(yy, uana(np.abs(yy), max(times.values())), color=F.TEXT2, lw=1.0, ls=(0, (4, 2)),
           label=T('壁のない解(%.1f s)' % TT, 'without the wall (%.1f s)' % TT))
    b.axvline(d, color=F.WALL, lw=2.4, zorder=1)
    F.note(b, d + 1.5, U0 * 1.5, T('壁(y − yc = %.1f m)' % d, 'wall (y − yc = %.1f m)' % d), ha='left', va='top', color=F.TEXT)
    b.set_xlim(-45, 45)
    b.set_ylim(0, U0 * 1.56)
    b.set_xlabel('y − yc (m)')
    b.set_ylabel(T('流速 u (m/s)', 'velocity u (m/s)'))
    b.legend(loc='upper left')
    F.grid(b)
    b.set_title(T('(b) param_wall.txt の中央の列', '(b) Middle column of param_wall.txt'))

    # (c) param_wall のプローブの誤差
    for k, (fn, iy, rows) in enumerate(C.read_probes(os.path.join(HERE, 'result_wall', 'probes'))):
        s = YC - (iy - 0.5) * DX
        t = np.array([r[0] for r in rows])
        e = np.array([u - C.uwall(s, q, d) for q, u in rows])
        c.plot(t, e * 1e5, color=F.SERIES[k], lw=1.2, label='y − yc = %.0f m' % s)
        print('wall    y-yc=%6.2f  max|e| %.3e (t = %.2f s)  max|e| (t > 3 s) %.1e  last %.5f (reflected %.5f, no wall %.5f)'
              % (s, np.abs(e).max(), t[np.argmax(np.abs(e))], np.abs(e[t > 3]).max(), rows[-1][1], C.uwall(s, t[-1], d), C.uana(s, t[-1])))
    c.axhline(0, color=F.TEXT2, lw=0.6)
    for q in (-TOL, TOL):
        c.axhline(q * 1e5, color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
                  label=T('許容(U0 の %.0f %%)' % (100 * TOL / U0), 'tolerance (%.0f %% of U0)' % (100 * TOL / U0)) if q > 0 else None)
    c.set_xlim(0, TT)
    c.set_ylim(-65, 65)
    c.set_xlabel('t (s)')
    c.set_ylabel(T('計算 − 解析解 (10⁻⁵ m/s)', 'computed − analytical (10⁻⁵ m/s)'))
    c.legend(loc='upper right', bbox_to_anchor=(1.0, 0.86))
    F.grid(c)
    c.set_title(T('(c) param_wall.txt のプローブの誤差', '(c) Error at the probes of param_wall.txt'))
    F.save(fig, 'walls.svg')


if __name__ == '__main__':
    setup()
    if os.path.isdir(os.path.join(HERE, 'result', 'probes')):
        profile()
    else:
        print('result/ not found; run ./Run.sh first (only the setup figure was drawn)')
    if os.path.isdir(os.path.join(HERE, 'result_wall', 'probes')):
        walls()
