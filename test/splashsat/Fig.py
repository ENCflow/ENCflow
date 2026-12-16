#!/usr/bin/env python3
"""test/splashsat の図: 放物線の谷での凹地形増幅の飽和(spl_ksat)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は ./Run.sh が書く初期の地盤高 result/Z0000.txt と param.txt の値から描く。結果図は
result/Sd0000.txt − result/Sd9998.txt(= 侵食深 Δz。Check_analytic.py と同じ量)を、
解析解 Δz = P kr (1 + ca κ̃) T_geo と比べる。境界行と端の列の理論値は、9 点ラプラシアンで
領域外の近傍の寄与を 0 にする規約(src/m_geomorph_splash.f90 の lap9)から求める。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402


def par(name):
    """param.txt の 'name = 値' を数値で返す(最初の 1 つ)。"""
    with open(os.path.join(HERE, 'param.txt'), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*([-+0-9.eE]+)' % re.escape(name), line.split('!')[0])
            if m:
                return float(m.group(1))
    raise KeyError(name)


NX, NY, DX = int(par('nx')), int(par('ny')), par('lx') / par('nx')
A = 0.05                                  # parabolic_trough の係数 (1/m)(src/user_geoinfo.f90)
PR = 30.0 / 3.6e6                         # 降雨 30 mm/h (m/s)(param.txt の prval)
KR, CA, KS = par('spl_kr'), par('spl_ca'), par('spl_ksat')
TGEO = par('tt') * par('morfac')
PKT = PR * KR * TGEO                      # 増幅なし(Φ = 1)の侵食深 (m)
D9 = 1.0 / 3.0                            # spl_diagratio の既定(9 点)
WAX, WDG = (1 - D9) / DX**2, D9 / 2 / DX**2   # 軸・斜めの重み(Δx = Δy)


def phi(k):
    """飽和した増幅 Φ_A = 1 + ca κ/(1 + κ/κs)。"""
    return 1.0 + CA * k / (1.0 + k / KS)


KAP = 2 * A                               # 内部の曲率(9 点で 2 次式に厳密: WAX·2a + WDG·4a)
# 端の列の 9 点: N・S の軸 2 本で WAX·2a、内側の斜め 2 本で WDG·2a(領域外の 2 本は寄与 0)
KAP_EDGE = WAX * 2 * A + WDG * 2 * A
DZ_IN, DZ_EDGE, DZ_ROW = PKT * phi(KAP), PKT * phi(KAP_EDGE), PKT * phi(0.0)
DZ_NOSAT = PKT * (1 + CA * KAP)

z0 = np.loadtxt(os.path.join(HERE, 'result', 'Z0000.txt'))       # z0[j, i]
sd0 = np.loadtxt(os.path.join(HERE, 'result', 'Sd0000.txt'))
sd1 = np.loadtxt(os.path.join(HERE, 'result', 'Sd9998.txt'))
dz = sd0 - sd1
yc = (np.arange(NY) + 0.5) * DX
xc = (np.arange(NX) + 0.5) * DX


def setup():
    fig = F.plt.figure(figsize=(11.0, 4.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.55, 0.62, 0.78], wspace=0.32)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])

    # (a) 横断(y 方向。x 方向には一様)
    zmin = F.section(a, yc, z0[:, NX // 2], zmin=-2.0)
    a.set_xlim(-1, NY * DX + 1)
    a.set_ylim(zmin, 29.5)
    for yy in np.arange(3.0, NY * DX, 6.0):
        F.arrow(a, (yy, 24.0), (yy, 21.2), color=F.FLOW, lw=1.1)
    F.label(a, NY * DX / 2, 24.4, T('一様降雨 P = 30 mm/h\n(Green-Ampt 72 mm/h で全量が浸透し、常に h = 0)',
                                     'uniform rain P = 30 mm/h\n(all infiltrates at Green-Ampt 72 mm/h; h = 0 throughout)'),
            ha='center', va='bottom')
    F.label(a, NY * DX / 2, 7.0, T('$z = a\\,y\'^2$、$a$ = 0.05 1/m、$y\' = y - 20$ m\n$\\kappa = 2a$ = 0.1 1/m(全セル)',
                                    '$z = a\\,y\'^2$, $a$ = 0.05 1/m, $y\' = y - 20$ m\n$\\kappa = 2a$ = 0.1 1/m (all cells)'),
            ha='center', va='center')
    for j, col in ((0, F.SERIES[1]), (NY - 1, F.SERIES[1])):
        F.rect(a, j * DX, zmin, DX, z0[j, NX // 2] - zmin, col, zorder=2.5, alpha=0.35)
    F.label(a, 1.4, 15.0, T('境界行\nj = 1', 'boundary\nrow j = 1'), ha='left', va='center')
    F.label(a, NY * DX - 1.4, 15.0, T('境界行\nj = 40', 'boundary\nrow j = 40'), ha='right', va='center')
    F.dim(a, (0, -1.0), (NY * DX, -1.0), T('ly = 40 m(40 セル)', 'ly = 40 m (40 cells)'))
    F.dim(a, (12.0, 0.0125), (12.0, z0[0, 0]), '19.0 m', offset=(0.0, 3.0))
    a.set_xlabel('y (m)')
    a.set_ylabel('z (m)')
    a.set_title(T('(a) 横断(x 方向に一様)', '(a) Cross-section (uniform in x)'))

    # (b) 平面: 判定の範囲(内部行)と、理論値が内部と違う境界行・端の列
    F.rect(b, 0, 0, NX * DX, NY * DX, F.WINDOW)
    for j in (0, NY - 1):
        F.rect(b, 0, j * DX, NX * DX, DX, F.SERIES[1], alpha=0.45, zorder=1.6)
    for i in (0, NX - 1):
        F.rect(b, i * DX, DX, DX, (NY - 2) * DX, F.SERIES[2], alpha=0.45, zorder=1.6)
    F.cellgrid(b, 0, NX * DX, 0, NY * DX, DX, DX, color='white', lw=0.35)
    b.contour(xc, yc, z0, levels=[1, 4, 9, 16], colors=[F.GROUND_LINE], linewidths=0.6, zorder=4)
    F.label(b, NX * DX / 2, NY * DX / 2, T('判定の範囲\n内部行\nj = 2〜39\n(端の列を\n含む)', 'judged:\ninterior\nrows\nj = 2–39\n(edge columns\nincluded)'),
            ha='center', va='center')
    F.note(b, NX * DX / 2, NY * DX + 0.6, T('境界行(j = 40)', 'boundary row (j = 40)'), ha='center', va='bottom')
    F.note(b, NX * DX / 2, -0.6, T('境界行(j = 1)', 'boundary row (j = 1)'), ha='center', va='top')
    F.note(b, -0.6, NY * DX * 0.25, T('端の列 i = 1', 'edge column i = 1'), ha='right', va='center', rotation=90)
    F.note(b, NX * DX + 0.6, NY * DX * 0.25, T('端の列 i = 20', 'edge column i = 20'), ha='left', va='center',
           rotation=90)
    F.dim(b, (0, -4.0), (NX * DX, -4.0), T('lx = 20 m', 'lx = 20 m'))
    b.set_xlim(-3.2, NX * DX + 3.2)
    b.set_ylim(-6.0, NY * DX + 2.6)
    b.set_aspect('equal')
    b.axis('off')
    b.set_title(T('(b) 平面(等高線 1・4・9・16 m)', '(b) Plan (contours 1, 4, 9, 16 m)'))

    # (c) 曲率の 9 点の近傍(端の列のセル)
    F.rect(c, -1.5, -1.5, 1.0, 3.0, F.BAND, zorder=0)
    F.note(c, -1.0, -1.85, T('領域外', 'outside'), ha='center', va='top')
    F.links(c, 0.0, 0.0, blocked=('NW', 'W', 'SW'), widths={'N': 2.2, 'S': 2.2, 'E': 2.2, 'W': 2.2})
    for (x, y, t) in ((0.0, 1.12, '2/3'), (0.0, -1.12, '2/3'), (1.12, 0.0, '2/3'),
                      (1.12, 1.12, '1/6'), (1.12, -1.12, '1/6')):
        F.label(c, x, y, t, ha='center', va='center')
    F.note(c, 0.25, 1.9, T('$\\kappa = \\sum_k w_k\\,(z_k - z_c)$\n軸 2/3・斜め 1/6 (1/m²)',
                           '$\\kappa = \\sum_k w_k\\,(z_k - z_c)$\naxis 2/3, diagonal 1/6 (1/m²)'), ha='center', va='bottom')
    F.note(c, 0.25, -2.35, T('×: 領域外の近傍は寄与 0\n→ 端の列: κ = 5a/3(2a の 5/6)\n境界行: κ = 0(内側への差が負)',
                             '×: neighbours outside add 0\n→ edge column: κ = 5a/3 (5/6 of 2a)\nboundary row: κ = 0\n(inward differences are negative)'),
           ha='center', va='top')
    c.set_xlim(-1.9, 1.9)
    c.set_ylim(-4.2, 2.9)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(c) 端の列のセルの 9 点の近傍', '(c) 9-point neighbours of an edge-column cell'))
    F.save(fig, 'setup.webp')


def result():
    fig, ax = F.figure(1, 3, width=11.0, height=3.9, gridspec_kw=dict(width_ratios=[1.25, 1.0, 1.0], wspace=0.34))
    a, b, c = ax

    # (a) 横断方向の Δz(中央の列 i = 10)
    jy = np.arange(NY)
    th = np.full(NY, DZ_IN)
    th[[0, -1]] = DZ_ROW
    xs, ts = F.steps(yc, th * 1e3)
    a.plot(xs, ts, color=F.THEORY, lw=1.0, label=T('解析解(飽和あり)', 'analytical (saturated)'))
    a.plot([yc[1] - 0.5, yc[-2] + 0.5], [DZ_NOSAT * 1e3] * 2, color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
           label=T('飽和なし($1 + c_a\\kappa$)', 'no saturation ($1 + c_a\\kappa$)'))
    a.plot(yc, dz[:, NX // 2 - 1] * 1e3, 'o', ms=3.4, color=F.SERIES[0], mec='white', mew=0.5,
           label=T('計算(印字値、i = 10)', 'computed (printed, i = 10)'))
    F.label(a, 20.0, DZ_IN * 1e3 - 0.12, T('内部行 0.9 mm(Φ = 1.5)', 'interior rows 0.9 mm (Φ = 1.5)'), ha='center',
            va='top')
    F.label(a, 20.0, DZ_NOSAT * 1e3 + 0.05, T('1.2 mm(Φ = 2.0)', '1.2 mm (Φ = 2.0)'), ha='center', va='bottom')
    F.note(a, 1.2, DZ_ROW * 1e3 - 0.05, T('境界行 0.6 mm(Φ = 1)', 'boundary rows 0.6 mm (Φ = 1)'), ha='left',
           va='top')
    a.set_xlim(0, NY * DX)
    a.set_ylim(0, 1.45)
    a.set_xlabel(T('y (m)', 'y (m)'))
    a.set_ylabel(T('侵食深 Δz (mm)', 'erosion depth Δz (mm)'))
    a.legend(loc='lower center', ncol=1, bbox_to_anchor=(0.5, 0.02))
    F.grid(a)
    F.note(a, 1.0, 1.40, T('$T_{geo}$ = 18,000 s(360 回 × 50 s)', '$T_{geo}$ = 18,000 s (360 updates × 50 s)'), va='top')
    a.set_title(T('(a) 侵食深の横断', '(a) Erosion depth across the trough'))

    # (b) 増幅 Φ_A と曲率(線は直接ラベル、点は凡例)
    k = np.linspace(0, 0.3, 301)
    b.plot(k, phi(k), color=F.THEORY, lw=1.0)
    kd = k[k <= 0.15]
    b.plot(kd, 1 + CA * kd, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    b.axhline(1 + CA * KS, color=F.TEXT2, lw=0.7, ls=':')
    F.label(b, 0.295, phi(0.295) - 0.05, T('飽和あり', 'saturated'), ha='right', va='top')
    F.label(b, 0.128, 2.38, T('飽和なし', 'no saturation'), ha='right', va='center')
    F.note(b, 0.30, 1 + CA * KS + 0.03, T('上限 $1 + c_a\\kappa_s$ = 2', 'limit $1 + c_a\\kappa_s$ = 2'),
           ha='right', va='bottom')
    F.note(b, 0.30, 1.97, T('$c_a$ = 10 m、$\\kappa_s$ = 0.1 1/m\n計算の $\\Phi_A = \\Delta z / (P k_r T_{geo})$',
                            '$c_a$ = 10 m, $\\kappa_s$ = 0.1 1/m\ncomputed $\\Phi_A = \\Delta z / (P k_r T_{geo})$'),
           ha='right', va='top')
    phic = dz[1:-1, :].mean() / PKT
    phib = dz[[0, -1], :].mean() / PKT
    b.plot([KAP], [phic], 'o', ms=6, color=F.SERIES[0], mec='white', mew=0.6,
           label=T('計算: 内部行', 'computed: interior rows'))
    b.plot([0.0], [phib], 's', ms=5.5, color=F.SERIES[1], mec='white', mew=0.6,
           label=T('計算: 境界行(κ = 0)', 'computed: boundary rows'))
    b.plot([KAP_EDGE], [phi(KAP_EDGE)], 'D', ms=5, mfc='white', mec=F.SERIES[2], mew=1.2,
           label=T('理論: 端の列(κ = 5a/3)', 'theory: edge columns'))
    b.set_xlim(-0.01, 0.3)
    b.set_ylim(0.85, 2.7)
    b.set_xlabel(T('曲率 κ (1/m)', 'curvature κ (1/m)'))
    b.set_ylabel(T('増幅 $\\Phi_A$', 'amplification $\\Phi_A$'))
    b.legend(loc='lower right')
    F.grid(b)
    b.set_title(T('(b) 増幅と曲率', '(b) Amplification vs curvature'))

    # (c) 縦断方向(中央の行 j = 20)の拡大: 印字の丸めと判定の許容
    F.band(c, (DZ_IN - 5e-5) * 1e3, (DZ_IN + 5e-5) * 1e3, label=T('印字の丸めの幅 ±0.05 mm', 'print rounding ±0.05 mm'))
    c.axhspan((DZ_IN - 1e-6) * 1e3, (DZ_IN + 1e-6) * 1e3, color=F.TEXT2, lw=0, zorder=0.5,
              label=T('判定の許容 ±1e-6 m', 'tolerance ±1e-6 m'))
    th = np.full(NX, DZ_IN)
    th[[0, -1]] = DZ_EDGE
    xs, ts = F.steps(xc, th * 1e3)
    c.plot(xs, ts, color=F.THEORY, lw=1.0, label=T('理論(端の列 0.873 mm)', 'theory (edge columns 0.873 mm)'))
    c.plot(xc, dz[NY // 2 - 1, :] * 1e3, 'o', ms=3.6, color=F.SERIES[0], mec='white', mew=0.5,
           label=T('計算(印字値、j = 20)', 'computed (printed, j = 20)'))
    c.set_xlim(0, NX * DX)
    c.set_ylim(0.78, 0.97)
    c.set_xlabel(T('x (m)', 'x (m)'))
    c.set_ylabel(T('侵食深 Δz (mm)', 'erosion depth Δz (mm)'))
    c.legend(loc='lower center', fontsize=7.5)
    F.grid(c)
    c.set_title(T('(c) 縦断の拡大(端の列)', '(c) Along x, enlarged'))
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
