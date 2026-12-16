#!/usr/bin/env python3
"""test/splashstrata の図: 水平層理(spl_strata)の侵食性倍率を掛けた乾式斜面侵食。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は ./Run.sh が書く初期の地盤高 result/Z0000.txt と param.txt の層理の表から描く。結果図は
result/Sd0000.txt − result/Sd9998.txt の列平均(= 侵食深 Δz。Check_analytic.py と同じ量)を、
解析解 Δz = f(z) P (kr + kt S) T_geo と比べる。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

with open(os.path.join(HERE, 'param.txt'), encoding='utf-8') as fp:
    PARAM = [ln.split('!')[0] for ln in fp]


def par(name):
    """param.txt の 'name = 値' を数値で返す(最初の 1 つ)。"""
    for ln in PARAM:
        m = re.match(r'\s*%s\s*=\s*([-+0-9.eE]+)' % re.escape(name), ln)
        if m:
            return float(m.group(1))
    raise KeyError(name)


NX, NY, DX = int(par('nx')), int(par('ny')), par('lx') / par('nx')
PR = 30.0 / 3.6e6                         # 降雨 30 mm/h (m/s)(param.txt の prval)
KR, KT = par('spl_kr'), par('spl_kt')
TGEO = par('tt') * par('morfac')
STRATA = sorted((float(m.group(1)), float(m.group(2))) for m in
                (re.match(r'\s*spl_strata\(1:2,\d+\)\s*=\s*([-+0-9.eE]+)\s*,\s*([-+0-9.eE]+)', ln) for ln in PARAM) if m)
XB, ST = 30.0, 0.4                        # slope_break の遷緩点と勾配(src/user_geoinfo.f90)

z0 = np.loadtxt(os.path.join(HERE, 'result', 'Z0000.txt'))       # z0[j, i]
dz = (np.loadtxt(os.path.join(HERE, 'result', 'Sd0000.txt'))
      - np.loadtxt(os.path.join(HERE, 'result', 'Sd9998.txt')))
xc = (np.arange(NX) + 0.5) * DX
zc = z0[0]


def factor(z):
    f = np.ones_like(z)
    for zk, fk in STRATA:
        f = np.where(z >= zk, fk, f)
    return f


FAC = factor(zc)
S = np.where(xc < XB - 1.0, ST, np.where(xc < XB, ST * 0.5, 0.0))   # 最急降下(遷緩点の列は面の勾配 0.2)
DZ_RAIN = FAC * PR * KR * TGEO
DZ_RILL = FAC * PR * KT * S * TGEO
DZ_TH = DZ_RAIN + DZ_RILL
# 列クラス(Check_analytic.py と同じ分け方)
CLASSES = [(T('硬層(倍率 0)', 'hard layer (factor 0)'), xc <= 4.5),
           (T('倍率 0.5 の層', 'factor-0.5 layer'), (xc >= 5.5) & (xc <= 14.5)),
           (T('倍率 1 の斜面', 'factor-1 slope'), (xc >= 15.5) & (xc <= 28.5)),
           (T('遷緩点の列', 'slope-break column'), (xc > 28.5) & (xc < 30.0)),
           (T('平坦部', 'flat part'), xc >= 30.0)]
LAYER_COL = {0.0: '#a39a89', 0.5: F.HIGH, 1.0: F.GROUND}


def setup():
    fig = F.plt.figure(figsize=(11.0, 6.0))
    gs = fig.add_gridspec(2, 1, height_ratios=[2.6, 1.15], hspace=0.38)
    a = fig.add_subplot(gs[0])
    b = fig.add_subplot(gs[1])

    # (a) 縦断: 地盤を層ごとに塗る
    xs, zs = F.steps(xc, zc)
    zmin = -1.5
    tops = [zk for zk, _ in STRATA[1:]] + [99.0]
    for (zk, fk), zt in zip(STRATA, tops):
        lo = max(zk, zmin)
        top = np.minimum(zs, zt)
        a.fill_between(xs, lo, top, where=top > lo, color=LAYER_COL[fk], lw=0, zorder=1)
    a.fill_between(xs, zmin, np.minimum(zs, STRATA[0][0]), color=LAYER_COL[1.0], lw=0, zorder=1)
    a.plot(xs, zs, color=F.GROUND_LINE, lw=0.9, zorder=3)
    for zk, fk in STRATA[1:]:
        a.plot([0, NX * DX], [zk, zk], color=F.TEXT2, lw=0.7, ls=(0, (3, 2)), zorder=2)
        F.note(a, NX * DX - 0.3, zk + 0.15, T('層の下端 z = %g m' % zk, 'layer bottom z = %g m' % zk), ha='right',
               va='bottom')
    F.label(a, 10.5, 12.4, T('層 3: z ≥ 10 m、倍率 0\n(削れないキャップロック)', 'layer 3: z ≥ 10 m, factor 0\n(cap rock, does not erode)'),
            ha='left', va='center')
    a.annotate('', xy=(2.2, 10.7), xytext=(10.3, 12.2),
               arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.7))
    F.label(a, 6.3, 7.7, T('層 2: 倍率 0.5\n6 ≤ z < 10 m', 'layer 2: factor 0.5\n6 ≤ z < 10 m'), ha='center', va='center')
    F.label(a, 12.0, 2.6, T('層 1: 倍率 1\n0 ≤ z < 6 m(最下層より下も 1)', 'layer 1: factor 1\n0 ≤ z < 6 m (also 1 below the lowest layer)'),
            ha='center', va='center')
    for xx in np.arange(4.0, NX * DX, 6.0):
        F.arrow(a, (xx, 15.6), (xx, 13.6), color=F.FLOW, lw=1.1)
    F.label(a, NX * DX / 2, 15.9, T('一様降雨 P = 30 mm/h(Green-Ampt 72 mm/h で全量が浸透し、常に h = 0)',
                                     'uniform rain P = 30 mm/h (all infiltrates at Green-Ampt 72 mm/h; h = 0 throughout)'),
            ha='center', va='bottom')
    F.dim(a, (0, -0.8), (XB, -0.8), T('斜面 tanθ = 0.4(30 m)', 'slope tanθ = 0.4 (30 m)'))
    F.dim(a, (XB, -0.8), (NX * DX, -0.8), T('平坦(20 m)', 'flat (20 m)'))
    F.note(a, XB + 0.4, 0.5, T('遷緩点 x = 30 m', 'slope break x = 30 m'), ha='left', va='bottom')
    a.set_xlim(0, NX * DX)
    a.set_ylim(zmin, 18.5)
    a.set_xlabel('x (m)')
    a.set_ylabel('z (m)')
    a.set_title(T('(a) 縦断(y 方向に一様)と水平層理', '(a) Longitudinal section (uniform in y) and horizontal strata'))

    # (b) 平面: 列クラス(y は 2 倍に引き伸ばして描く)
    ys = 2.0
    short = [T('倍率 0\nx ≤ 4.5', 'factor 0\nx ≤ 4.5'), T('倍率 0.5\nx = 5.5〜14.5', 'factor 0.5\nx = 5.5–14.5'),
             T('倍率 1 の斜面\nx = 15.5〜28.5', 'factor-1 slope\nx = 15.5–28.5'), T('遷緩点の列 x = 29.5', 'slope break x = 29.5'),
             T('平坦部(倍率 1、S = 0)\nx = 30.5〜49.5', 'flat (factor 1, S = 0)\nx = 30.5–49.5')]
    for k, ((name, sel), lab) in enumerate(zip(CLASSES, short)):
        i0, i1 = np.where(sel)[0][[0, -1]]
        F.rect(b, i0 * DX, 0, (i1 - i0 + 1) * DX, NY * DX * ys, F.SERIES[k], alpha=0.35)
        xm = (i0 + i1 + 1) * DX / 2
        if i1 == i0:
            F.note(b, xm, NY * DX * ys + 0.6, lab, ha='center', va='bottom')
        else:
            F.label(b, xm, NY * DX * ys / 2, lab, ha='center', va='center')
    for x in np.arange(0, NX * DX + 0.5, DX):
        b.plot([x, x], [0, NY * DX * ys], color='white', lw=0.4, zorder=3)
    for y in np.arange(0, NY * DX + 0.5, DX):
        b.plot([0, NX * DX], [y * ys, y * ys], color='white', lw=0.4, zorder=3)
    F.dim(b, (0, -2.4), (NX * DX, -2.4), T('lx = 50 m(50 列)', 'lx = 50 m (50 columns)'))
    F.dim(b, (NX * DX + 1.0, 0), (NX * DX + 1.0, NY * DX * ys), T('ly = 12 m\n(12 行)', 'ly = 12 m\n(12 rows)'),
          offset=(2.3, 0.0))
    b.set_xlim(-0.5, NX * DX + 5.5)
    b.set_ylim(-4.5, NY * DX * ys + 4.0)
    b.axis('off')
    b.set_title(T('(b) 平面: 判定の列クラス(各列は 12 行の平均で判定。y を 2 倍に描く)',
                  '(b) Plan: column classes of the check (each column judged by its 12-row mean; y drawn 2×)'))
    F.save(fig, 'setup.webp')


def result():
    fig, ax = F.figure(1, 2, width=11.0, height=4.0, gridspec_kw=dict(width_ratios=[1.75, 1.0], wspace=0.45))
    a, b = ax

    # (a) 侵食深の縦断
    for k, (name, sel) in enumerate(CLASSES):
        i0, i1 = np.where(sel)[0][[0, -1]]
        a.axvspan(i0 * DX, (i1 + 1) * DX, color=F.SERIES[k], alpha=0.12, lw=0, zorder=0)
    xs, ts = F.steps(xc, DZ_TH * 1e3)
    a.plot(xs, ts, color=F.THEORY, lw=1.0, label=T('解析解 $f(z)\\,P\\,(k_r + k_t S)\\,T_{geo}$', 'analytical $f(z)\\,P\\,(k_r + k_t S)\\,T_{geo}$'))
    a.plot(xc, dz.mean(axis=0) * 1e3, 'o', ms=3.8, color=F.SERIES[0], mec='white', mew=0.5,
           label=T('計算(12 行の平均、印字値)', 'computed (mean of 12 rows, printed)'))
    for (name, sel), y in zip(CLASSES, (0.15, 1.05, 1.95, 1.2, 0.75)):
        i0, i1 = np.where(sel)[0][[0, -1]]
        if i0 == i1:
            F.note(a, (i1 + 1) * DX + 0.6, y, '%.1f mm' % (DZ_TH[sel][0] * 1e3), ha='left', va='center')
        else:
            F.note(a, (i0 + i1 + 1) * DX / 2, y, '%.1f mm' % (DZ_TH[sel][0] * 1e3), ha='center', va='bottom')
    a.set_xlim(0, NX * DX)
    a.set_ylim(-0.1, 2.3)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('侵食深 Δz (mm)', 'erosion depth Δz (mm)'))
    a.legend(loc='lower right', bbox_to_anchor=(1.0, 0.04))
    F.grid(a)
    a.set_title(T('(a) 侵食深の縦断(色は列クラス、図 1 (b) と同じ)', '(a) Erosion depth along x (colours: column classes as in Fig. 1 (b))'))

    # (b) 解析解の内訳(雨滴項とリル項)と計算
    names = [n for n, _ in CLASSES]
    rain = [DZ_RAIN[sel][0] * 1e3 for _, sel in CLASSES]
    rill = [DZ_RILL[sel][0] * 1e3 for _, sel in CLASSES]
    comp = [dz.mean(axis=0)[sel].mean() * 1e3 for _, sel in CLASSES]
    yy = np.arange(len(names))[::-1]
    b.barh(yy, rain, height=0.55, color=F.SERIES[0], alpha=0.75, label=T('雨滴項 $f\\,P\\,k_r\\,T_{geo}$', 'raindrop term $f\\,P\\,k_r\\,T_{geo}$'))
    b.barh(yy, rill, left=rain, height=0.55, color=F.SERIES[1], alpha=0.75,
           label=T('リル項 $f\\,P\\,k_t\\,S\\,T_{geo}$', 'rill term $f\\,P\\,k_t\\,S\\,T_{geo}$'))
    b.plot(comp, yy, 'D', ms=5, color=F.SERIES[2], mec='white', mew=0.6, label=T('計算(クラスの平均)', 'computed (class mean)'))
    for y, (n, sel) in zip(yy, CLASSES):
        F.note(b, -0.05, y, '%s\nf = %g, S = %g' % (n, FAC[sel][0], S[sel][0]), ha='right', va='center', fontsize=7.5)
    b.set_yticks([])
    b.set_xlim(0, 2.6)
    b.set_ylim(-0.8, len(names) - 0.2)
    b.set_xlabel(T('侵食深 Δz (mm)', 'erosion depth Δz (mm)'))
    b.legend(loc='lower right', fontsize=7.5)
    F.grid(b, axis='x')
    b.set_title(T('(b) 解析解の内訳', '(b) Parts of the analytical value'))
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
