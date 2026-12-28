#!/usr/bin/env python3
"""test/wfsed の図: 沿岸の波浪場による土砂の攪拌と輸送(fn_geomorph の f_wfsed)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result_beach.webp・figs/result_formula.webp・
                          figs/result_shore.webp・figs/result_bluff.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の地形(z.txt)と param*.txt の値から描く。結果図は ./Run.sh の結果(result*/ の
最終出力 9998 の bil と Screen_stir.log の沈降速度)を読み、Check_wfsed.py と同じ量を組み立てて描く:
海浜(基本)の中央の行 j = 4 の沿岸漂砂・岸沖の輸送・地形の変化と CERC、独立に組み立てた式
(Soulsby 1997 の平衡濃度と掃流砂の流砂量、Ruessink ら 2012 の u_a、砕波の乱れ k_b)との差、
高波浪(storm)と低波浪(calm)の岸沖の輸送の向き、崩れる砂の崖(bluff)の地形。y の成分(v・Qby・Qsy)は南向きが正なので、
図では北向きの沿岸漂砂(−Qby・−Qsy)を正に描く。セルの番号 i は 1 始まり(x = (i − 0.5)Δx)。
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
from Check_wfsed import (NX, NY, NXB, JC, G, RHO, SGRAV, D50, TAUSC, ESA, BETA, read_bil,  # noqa: E402
                         wavenumber, taumax, wave_vec, asym_velocity, screen_value)

DX = 10.0                                  # 海浜の格子幅(param.txt)
DXB = 5.0                                  # 掃流砂の水路の格子幅(param_bed.txt)
XC = (np.arange(NX) + 0.5) * DX            # セル中心の x (m)
XB = (np.arange(NX) + 0.5) * DXB
S = F.SERIES
FLOOR = 1e-12                              # 対数軸で 0 の差を描く下端


def res(tag):
    return os.path.join(HERE, 'result' if tag == 'base' else 'result_' + tag)


def bil(tag, name, k='9998'):
    return np.array(read_bil(res(tag), name, k), dtype=float)


def wet_shade(ax, x0, x1, label=None):
    return ax.axvspan(x0, x1, color=F.WINDOW, lw=0, zorder=0, label=label)


# ---------------------------------------------------------------- 配置図
def plan_frame(ax, length, width, ex, ticks):
    ax.set_xlim(-30, length + 20)
    ax.set_aspect(ex)
    ax.set_yticks(ticks)
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')


def setup():
    z = np.loadtxt(os.path.join(HERE, 'z.txt'))[JC]
    xs = float(np.interp(0.0, z, XC))           # 汀線(z = 0)
    slope = (z[1] - z[0]) / DX
    L, W = NX * DX, NY * DX
    ex = 3.0
    fig = F.plt.figure(figsize=(11.0, 8.4))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.45, 0.9, 0.9], width_ratios=[1.25, 1.0], hspace=0.55, wspace=0.16)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1:, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[2, 1])

    # (a) 海浜の平面(北が上。縦を 3 倍に誇張)
    F.rect(a, 0, 0, xs, W, F.WATER, zorder=1)
    F.rect(a, xs, 0, L - xs, W, F.GROUND, zorder=1)
    F.rect(a, 0, (NY - JC - 1) * DX, xs, DX, F.WINDOW, zorder=2)
    F.label(a, 600, (NY - JC - 0.5) * DX, T('判定に使う中央の行 j = 4(beach・asym・shore・turb)',
                                            'central row j = 4 used by beach, asym, shore and turb'),
            ha='center', va='center')
    for y in (0.0, W):
        a.plot([0, L], [y, y], color=F.WALL, lw=1.3, ls=(0, (4, 2)), zorder=4)
    F.note(a, L, W + 4, T('北・南: 側方 Neumann(浮遊砂は勾配 0、掃流砂は容量給砂)',
                          'N and S: lateral Neumann (zero gradient; capacity feed for bed load)'),
           ha='right', va='bottom')
    a.plot([0, 0], [0, W], color=F.FLOW, lw=2.0, zorder=4)
    ang = math.radians(20.0)
    for y0 in (10, 34, 58):
        F.arrow(a, (20, y0), (20 + 110 * math.cos(ang), y0 + 110 * math.sin(ang) / ex), color=F.FLOW, lw=1.3)
    F.label(a, 150, 9, T('入射: 不規則波 $H_{m0}$ = 1 m, T = 8 s, 進行方向 20°(北向きの沿岸流)',
                         'incident: random waves $H_{m0}$ = 1 m, T = 8 s, direction 20° (northward current)'),
            ha='left', va='center')
    F.note(a, 0, W + 4, T('西: 波の入射・流れの長波放射', 'W: incident waves, long-wave radiation'),
           ha='left', va='bottom')
    a.axvline(xs, color=F.GROUND_LINE, lw=0.9, zorder=3)
    F.note(a, xs + 8, W / 2, T('陸\n(波は吸収)', 'land\n(waves\nabsorbed)'), ha='left', va='center')
    F.dim(a, (0, -14), (xs, -14), T('汀線まで %.0f m(%d × %d セル, Δx = Δy = %.0f m)' % (xs, NX, NY, DX),
                                    '%.0f m to the shoreline (%d × %d cells, Δx = Δy = %.0f m)' % (xs, NX, NY, DX)))
    plan_frame(a, L, W, ex, [0, 40, 80])
    a.set_ylim(-24, W + 16)
    a.set_title(T('(a) 海浜の平面(基本・closed・storm・calm・turb・rt。縦を 3 倍に誇張)',
                  '(a) Plan of the beach (base, closed, storm, calm, turb, rt; vertical scale ×3)'))

    # (b) 岸沖の断面
    zmin = F.section(b, XC, z, eta=np.where(z < 0, 0.0, np.nan), zmin=-15.0, cells=False)
    b.plot([0, L], [-5.0, -5.0], color=S[0], lw=1.2, ls=(0, (5, 2)), zorder=5,
           label=T('stir: 平坦な海底 z = −5 m', 'stir: flat bed at z = −5 m'))
    b.plot([0, NX * DXB], [-2.0, -2.0], color=S[1], lw=1.2, ls=(0, (2, 1.5)), zorder=5,
           label=T('bed: 平坦な水路の底 z = −2 m(長さ 600 m)', 'bed: flat channel bed at z = −2 m (600 m long)'))
    F.dim(b, (30.0, 0.0), (30.0, z[0]), T('%.2f m(x = %.0f m)' % (-z[0], XC[0]), '%.2f m (x = %.0f m)' % (-z[0], XC[0])),
          offset=(130, 0))
    F.label(b, 380, (380 - xs) * slope - 1.8, T('勾配 1/%.0f' % (1 / slope), 'slope 1/%.0f' % (1 / slope)),
            ha='left', va='center')
    F.label(b, xs, 1.4, T('汀線 x = %.0f m' % xs, 'shoreline x = %.0f m' % xs), ha='center', va='bottom')
    b.set_xlim(0, L)
    b.set_ylim(zmin, 3.6)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 z (m)', 'elevation z (m)'))
    b.legend(loc='lower right')
    F.grid(b)
    b.set_title(T('(b) 岸沖の断面(静水位 0 m)', '(b) Cross-shore section (still water level 0 m)'))

    # (c) stir の平面(平坦 5 m、流れなし)
    F.rect(c, 0, 0, L, W, F.WATER, zorder=1)
    for x0, y0, x1, y1 in ((0, 0, L, 0), (0, W, L, W), (L, 0, L, W)):
        c.plot([x0, x1], [y0, y1], color=F.WALL, lw=1.6, zorder=4)
    c.plot([0, 0], [0, W], color=F.FLOW, lw=2.0, zorder=4)
    for y0 in (14, 40, 66):
        F.arrow(c, (20, y0), (150, y0), color=F.FLOW, lw=1.3)
    F.label(c, 180, W / 2, T('$H_{m0}$ = 0.5 m, T = 8 s, 0°\n流れなし(wf_flow = 0。流れの辺は壁)\n浮遊砂だけ、$u_a$ なし',
                             '$H_{m0}$ = 0.5 m, T = 8 s, 0°\nno flow (wf_flow = 0; walls for the flow)\n'
                             'suspended load only, no $u_a$'),
            ha='left', va='center')
    F.note(c, L - 10, W / 2, T('東: 波は吸収', 'E: waves\nabsorbed'), ha='right', va='center')
    plan_frame(c, L, W, ex, [0, 80])
    c.set_ylim(-8, W + 8)
    c.set_title(T('(c) stir: 水深 5 m の平坦な海底(%d × %d セル)' % (NX, NY),
                  '(c) stir: flat bed at 5 m depth (%d × %d cells)' % (NX, NY)))

    # (d) bed の平面(一様な流れ + 斜めの波)
    Lb, Wb = NX * DXB, NY * DXB
    F.rect(d, 0, 0, Lb, Wb, F.WATER, zorder=1)
    F.rect(d, 0, 0, DXB, Wb, F.WINDOW, zorder=2)
    for y in (0.0, Wb):
        d.plot([0, Lb], [y, y], color=F.WALL, lw=1.3, ls=(0, (4, 2)), zorder=4)
    d.plot([0, 0], [0, Wb], color=F.WALL, lw=2.6, zorder=4)
    d.plot([Lb, Lb], [0, Wb], color=F.FLOW, lw=2.0, zorder=4)
    ang = math.radians(30.0)
    for y0 in (6, 24):
        F.arrow(d, (30, y0), (30 + 50 * math.cos(ang), y0 + 50 * math.sin(ang) / ex), color=F.FLOW, lw=1.2)
    F.label(d, 95, Wb / 2, T('$H_{m0}$ = 0.5 m, T = 6 s, 30°\n掃流砂だけ、$u_a$ なし', '$H_{m0}$ = 0.5 m, T = 6 s, 30°\n'
                             'bed load only, no $u_a$'), ha='left', va='center')
    F.arrow(d, (400, Wb / 2), (540, Wb / 2), color=F.WALL, lw=1.6)
    F.label(d, 470, Wb / 2 + 4, T('流れ 0.45 m/s', 'current 0.45 m/s'), ha='center', va='bottom')
    F.note(d, 0, Wb + 3, T('西: 壁・湧き出し 40 m³/s(列 i = 1)', 'W: wall, source 40 m³/s (i = 1)'),
           ha='left', va='bottom')
    F.note(d, Lb, Wb + 3, T('東: 長波放射(流出)', 'E: radiation (outflow)'), ha='right', va='bottom')
    F.note(d, Lb, -4, T('北・南: 側方 Neumann', 'N and S: lateral Neumann'), ha='right', va='top')
    plan_frame(d, Lb, Wb, ex, [0, 40])
    d.set_xlim(-15, Lb + 10)
    d.set_ylim(-14, Wb + 12)
    d.set_title(T('(d) bed: 水深 2 m の平坦な水路(%d × %d セル、Δx = %.0f m)' % (NX, NY, DXB),
                  '(d) bed: flat channel at 2 m depth (%d × %d cells, Δx = %.0f m)' % (NX, NY, DXB)))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 海浜の沿岸漂砂
def beach_fields(tag):
    a = {n: bil(tag, n) for n in ('H', 'Wh', 'Wa', 'Wb', 'Qbx', 'Qby', 'Qsx', 'Qsy', 'Z')}
    a['Z0'] = bil(tag, 'Z', '0000')
    return a


def longshore_total(a, j=JC):
    return float((a['Qby'][j] + a['Qsy'][j]).sum() * DX)


def cerc(a, period=8.0, j=JC):
    """Check_wfsed.py beach と同じ CERC(Komar & Inman 1970、K = 0.77、砕波点 = 波高の最大のセル)"""
    ibk = int(np.argmax(a['Wh'][j]))
    hrms = a['Wh'][j][ibk] / math.sqrt(2.0)
    hb = a['H'][j][ibk]
    om = 2.0 * math.pi / period
    k = wavenumber(om, hb)
    cg = 0.5 * (1.0 + 2.0 * k * hb / math.sinh(2.0 * k * hb)) * om / k
    al = math.radians(a['Wa'][j][ibk])
    il = 0.77 * RHO * G * hrms * hrms / 8.0 * cg * math.sin(al) * math.cos(al)
    return il / (SGRAV * RHO * G), ibk


def result_beach():
    a = beach_fields('base')
    t = beach_fields('turb')
    j = JC
    wb = a['Wb'][j]
    dmax = wb.max()
    surf = np.where(wb > 0.05 * dmax)[0]
    i0 = int(np.where(wb > 1e-3 * dmax)[0][0])
    ib = int(np.argmax(wb))
    qb, qs = -a['Qby'][j], -a['Qsy'][j]           # 北向きを正に
    q = qb + qs
    ipk = int(np.argmax(q))
    xa, xb = XC[surf[0]] - DX / 2, XC[surf[-1]] + DX / 2
    wet = a['Wh'][j] > 0.0
    x0, x1 = 600.0, 1110.0
    m = (XC >= x0) & (XC <= x1)

    fig, ax = F.figure(2, 2, width=11.0, height=7.0)
    fig.subplots_adjust(hspace=0.42, wspace=0.22)
    ax = ax.ravel()

    # (a) 沿岸漂砂の岸沖分布
    e = 1e4
    wet_shade(ax[0], xa, xb, label=T('砕波帯($D_b$ > 最大の 5 %)', 'surf zone ($D_b$ > 5 % of max)'))
    off = XC < XC[i0] - DX / 2
    ax[0].fill_between(XC[off & m], -0.05 * q[ipk] * e, 0.05 * q[ipk] * e, color=F.BAND, lw=0,
                       label=T('許容(沖: ピークの ±5 %)', 'tolerance (offshore: ±5 % of the peak)'))
    ax[0].plot(*F.steps(XC[m], q[m] * e), color=S[0], lw=1.3, label=T('合計', 'total'))
    ax[0].plot(*F.steps(XC[m], qs[m] * e), color=S[1], lw=1.0, label=T('浮遊砂 −Qsy', 'suspended −Qsy'))
    ax[0].plot(*F.steps(XC[m], qb[m] * e), color=S[2], lw=1.0, label=T('掃流砂 −Qby', 'bed load −Qby'))
    ax[0].axvline(XC[ib], color=F.TEXT2, lw=0.8, ls=':')
    F.note(ax[0], XC[ib] + 4, 4.22, T('$D_b$ 最大 i = %d' % (ib + 1), 'max $D_b$ i = %d' % (ib + 1)),
           ha='left', va='top')
    F.probe(ax[0], XC[ipk], q[ipk] * e)
    F.note(ax[0], XC[ipk] - 8, 4.22, T('ピーク i = %d' % (ipk + 1), 'peak i = %d' % (ipk + 1)),
           ha='right', va='top')
    F.note(ax[0], x0 + 8, 2.0, T('沖の境 i < %d(x < %.0f m)' % (i0 + 1, XC[i0] - DX / 2),
                                 'offshore: i < %d (x < %.0f m)' % (i0 + 1, XC[i0] - DX / 2)),
           ha='left', va='bottom')
    ax[0].set_xlim(x0, x1)
    ax[0].set_ylim(-0.3, 4.3)
    ax[0].set_xlabel('x (m)')
    ax[0].set_ylabel(T('北向きの沿岸漂砂 (10$^{-4}$ m²/s)', 'northward longshore transport (10$^{-4}$ m²/s)'))
    ax[0].legend(loc='upper left', fontsize=7.5)
    F.grid(ax[0])
    ax[0].set_title(T('(a) 沿岸漂砂の岸沖分布(基本、1 時間後)', '(a) Cross-shore distribution of longshore transport (base, 1 h)'))

    # (b) 総量と CERC・乱れの比
    qt = -longshore_total(a)
    qtt = -longshore_total(t)
    qc, ibk = cerc(a)
    b = ax[1]
    b.fill_betweenx([0.75, 1.25], 0.2 * qc, 5.0 * qc, color=F.BAND, lw=0,
                    label=T('許容: CERC の 0.2〜5 倍・基本の 1〜1.5 倍', 'tolerance: 0.2–5 × CERC, 1–1.5 × base'))
    b.fill_betweenx([-0.25, 0.25], qt, 1.5 * qt, color=F.BAND, lw=0)
    b.plot([qc], [1.0], marker='D', ms=7, color=F.THEORY, ls='none', label=T('CERC(砕波点 i = %d)' % (ibk + 1),
                                                                          'CERC (breaker i = %d)' % (ibk + 1)))
    b.plot([qt], [1.0], marker='o', ms=7, color=S[0], ls='none', label=T('計算: 基本', 'model: base'))
    b.plot([qt], [0.0], marker='o', ms=7, color=S[0], ls='none')
    b.plot([qtt], [0.0], marker='s', ms=7, color=S[1], ls='none', label=T('計算: 砕波の乱れあり(turb)',
                                                                       'model: breaking turbulence (turb)'))
    F.note(b, qt * 1.08, 1.12, T('%.2e m³/s\n= CERC × %.2f' % (qt, qt / qc), '%.2e m³/s\n= CERC × %.2f' % (qt, qt / qc)),
           ha='left', va='bottom')
    F.note(b, qc / 1.08, 1.12, '%.2e m³/s' % qc, ha='right', va='bottom')
    F.note(b, qtt * 1.08, 0.12, T('%.2e m³/s = 基本 × %.3f' % (qtt, qtt / qt), '%.2e m³/s = base × %.3f' % (qtt, qtt / qt)),
           ha='left', va='bottom')
    b.set_xscale('log')
    b.set_xlim(3e-3, 0.3)
    b.set_ylim(-0.6, 2.2)
    b.set_yticks([0.0, 1.0])
    b.set_yticklabels([T('turb と基本', 'turb vs base'), T('基本と CERC', 'base vs CERC')])
    b.set_xlabel(T('沿岸漂砂の総量(北向き、岸沖に積分) (m³/s)', 'total longshore transport (northward, integrated cross-shore) (m³/s)'))
    b.legend(loc='upper left', fontsize=7.5, ncol=2)
    F.grid(b, axis='x')
    b.set_title(T('(b) 総量と CERC(Komar & Inman 1970)', '(b) Total against CERC (Komar & Inman 1970)'))

    # (c) 岸沖の輸送(岸向きが正)
    qxb, qxs = a['Qbx'][j], a['Qsx'][j]
    qx = qxb + qxs
    wet_shade(ax[2], xa, xb)
    ax[2].axhline(0.0, color=F.TEXT2, lw=0.7)
    e2 = 1e5
    ax[2].plot(*F.steps(XC[m], qx[m] * e2), color=S[0], lw=1.3, label=T('合計', 'total'))
    ax[2].plot(*F.steps(XC[m], qxs[m] * e2), color=S[1], lw=1.0, label=T('浮遊砂 Qsx', 'suspended Qsx'))
    ax[2].plot(*F.steps(XC[m], qxb[m] * e2), color=S[2], lw=1.0, label=T('掃流砂 Qbx', 'bed load Qbx'))
    F.note(ax[2], x0 + 8, -9.2, T('砕波帯の和 %.2e m²/s\n(< 0: 沖向き = 戻り流れ)' % qx[surf].sum(),
                                  'sum over the surf zone %.2e m²/s\n(< 0: offshore = undertow)' % qx[surf].sum()),
           ha='left', va='bottom')
    ax[2].set_xlim(x0, x1)
    ax[2].set_ylim(-9.5, 2.0)
    ax[2].set_xlabel('x (m)')
    ax[2].set_ylabel(T('岸沖の輸送(岸向き +) (10$^{-5}$ m²/s)', 'cross-shore transport (onshore +) (10$^{-5}$ m²/s)'))
    ax[2].legend(loc='center left', fontsize=7.5)
    F.grid(ax[2])
    ax[2].set_title(T('(c) 岸沖の輸送(基本)', '(c) Cross-shore transport (base)'))

    # (d) 地形の変化
    dz = (a['Z'] - a['Z0'])
    dzr = dz.max(axis=0) - dz.min(axis=0)
    wet_shade(ax[3], xa, xb)
    ax[3].axhline(0.0, color=F.TEXT2, lw=0.7)
    ax[3].plot(*F.steps(XC[m], dz[j][m] * 1e3), color=S[0], lw=1.3, label=T('中央の行 j = 4', 'central row j = 4'))
    idep, iero = int(np.argmax(dz[j])), int(np.argmin(dz[j]))
    F.probe(ax[3], XC[idep], dz[j][idep] * 1e3)
    F.note(ax[3], XC[idep], dz[j][idep] * 1e3 + 0.35, T('最大の堆積 i = %d\n%+.4f m' % (idep + 1, dz[j][idep]),
                                                    'max deposition i = %d\n%+.4f m' % (idep + 1, dz[j][idep])),
           ha='center', va='bottom')
    F.probe(ax[3], XC[iero], dz[j][iero] * 1e3)
    F.note(ax[3], XC[iero], dz[j][iero] * 1e3 - 0.35, T('最大の侵食 i = %d  %+.4f m' % (iero + 1, dz[j][iero]),
                                                    'max erosion i = %d  %+.4f m' % (iero + 1, dz[j][iero])),
           ha='center', va='top')
    F.note(ax[3], x0 + 8, -5.9, T('8 行の差の最大 %.1e m\n(許容 1e-5 m)' % dzr.max(),
                                  'max row difference %.1e m\n(tolerance 1e-5 m)' % dzr.max()),
           ha='left', va='top')
    F.note(ax[3], x0 + 8, -3.3, T('沖の一様な低下 ≈ 水中の浮遊砂 −hs/(1 − λ)', 'uniform lowering offshore ≈ sand in suspension −hs/(1 − λ)'),
           ha='left', va='top')
    ax[3].set_xlim(x0, x1)
    ax[3].set_ylim(-7.6, 3.0)
    ax[3].set_xlabel('x (m)')
    ax[3].set_ylabel(T('地形の変化 Δz (mm)', 'bed change Δz (mm)'))
    ax[3].legend(loc='upper left', fontsize=7.5)
    F.grid(ax[3])
    ax[3].set_title(T('(d) 1 時間の地形の変化(基本)', '(d) Bed change in 1 h (base)'))
    F.save(fig, 'result_beach.webp')


# ---------------------------------------------------------------- 独立に組み立てた式との差
def stir_values():
    hs, h, wu = bil('stir', 'Hs'), bil('stir', 'H'), bil('stir', 'Wu')
    wf = screen_value(os.path.join(HERE, 'Screen_stir.log'), r"settling velocity \(Rubey\) =\s*([0-9.Ee+-]+)")
    om, dtg, n = 2.0 * math.pi / 8.0, 5.0, 360
    err = np.zeros_like(h)
    ceq = np.zeros_like(h)
    for jj in range(NY):
        for i in range(NX):
            tmax, _ = taumax(0.0, wu[jj][i], om, 0.0)
            ceq[jj][i] = ESA * (tmax / TAUSC - 1.0) if tmax > TAUSC else 0.0
            r = wf * dtg / h[jj][i]
            cn = ceq[jj][i] / BETA * (1.0 - (1.0 - BETA * r) ** n)
            err[jj][i] = abs(hs[jj][i] / h[jj][i] - cn) / cn
    return hs / h, ceq, err, wf, h


def bed_values(period=6.0, rn=0.02):
    u, v, h = bil('bed', 'u'), bil('bed', 'v'), bil('bed', 'H')
    wu, wa = bil('bed', 'Wu'), bil('bed', 'Wa')
    qm = np.hypot(bil('bed', 'Qbx'), bil('bed', 'Qby'))
    om = 2.0 * math.pi / period
    qcoef = math.sqrt(SGRAV * G * D50 ** 3)
    qb = np.zeros_like(h)
    qc = np.zeros_like(h)
    for jj in range(NY):
        for i in range(NX):
            U = math.hypot(u[jj][i], v[jj][i])
            tc = rn * rn * U * U / (SGRAV * D50 * h[jj][i] ** (1.0 / 3.0))
            wx, wy = wave_vec(wa[jj][i])
            cphi = abs(u[jj][i] * wx + v[jj][i] * wy) / U
            tmax, _ = taumax(tc, wu[jj][i], om, cphi)
            qb[jj][i] = 8.0 * (tmax - TAUSC) ** 1.5 * qcoef * math.sqrt(tc / tmax)
            qc[jj][i] = 8.0 * (tc - TAUSC) ** 1.5 * qcoef if tc > TAUSC else 0.0
    return qm, qb, qc


def asym_values(period=8.0):
    h, wh, wu, ua = bil('base', 'H'), bil('base', 'Wh'), bil('base', 'Wu'), bil('base', 'Wua')
    om = 2.0 * math.pi / period
    ref = np.full_like(h, np.nan)
    for jj in range(NY):
        for i in range(NX):
            if wu[jj][i] <= 1e-3 or h[jj][i] < 0.2:
                continue
            k = wavenumber(om, h[jj][i])
            ref[jj][i] = asym_velocity(wh[jj][i] / math.sqrt(2.0), k, h[jj][i], wu[jj][i])
    return ua, ref


def turb_values(period=8.0, beta=0.1):
    h, wh, wr = bil('turb', 'H'), bil('turb', 'Wh'), bil('turb', 'Wr')
    wkb, wu, wb = bil('turb', 'Wkb'), bil('turb', 'Wu'), bil('turb', 'Wb')
    j = JC
    om = 2.0 * math.pi / period
    kb = np.full(NX, np.nan)
    ur = np.full(NX, np.nan)
    for i in range(NX):
        hh = h[j][i]
        if wh[j][i] <= 0.0 or hh < 0.1:
            continue
        k = wavenumber(om, hh)
        c = om / k
        kb[i] = 0.0
        if wr[j][i] > 0.0:
            ks = (2.0 * beta * G * wr[j][i] / c / RHO) ** (2.0 / 3.0)
            x = hh / math.sqrt(2.0 * wr[j][i] * period / (RHO * c))
            if x <= 50.0:
                kb[i] = ks / (math.exp(x) - 1.0)
        kh = k * hh
        ur[i] = wh[j][i] / math.sqrt(2.0) * om / (2.0 * math.sqrt(2.0) * math.sinh(kh)) if kh <= 20.0 else 0.0
    return wkb[j], kb, wu[j], ur, wb[j], h[j]


def logerr(ax, x, e, color, label=None, marker='o'):
    ax.plot(x, np.maximum(e, FLOOR), color=color, lw=0, marker=marker, ms=2.4, label=label)


def err_frame(ax, tol, xlim, ylabel=None):
    ax.set_yscale('log')
    ax.set_ylim(FLOOR / 3, 3e-3)
    F.band(ax, FLOOR / 3, tol, label=T('許容 %g' % tol, 'tolerance %g' % tol))
    ax.set_xlim(*xlim)
    ax.set_xlabel('x (m)')
    if ylabel:
        ax.set_ylabel(ylabel)
    F.grid(ax)


def result_formula():
    fig, ax = F.figure(2, 4, width=11.0, height=6.4)
    fig.subplots_adjust(hspace=0.5, wspace=0.42)

    # stir: 平衡濃度へ緩和
    c, ceq, es, wf, h = stir_values()
    j = JC
    tt = np.arange(0, 361) * 5.0
    r = wf * 5.0 / h[j][NX // 2]
    cn = ceq[j][NX // 2] / BETA * (1.0 - (1.0 - BETA * r) ** (tt / 5.0))
    a = ax[0][0]
    a.axhline(ceq[j][NX // 2] / BETA * 1e5, color=F.THEORY, lw=0.8, ls=(0, (4, 2)),
              label=T('平衡 $C_{eq}/β$', 'equilibrium $C_{eq}/β$'))
    a.plot(tt, cn * 1e5, color=F.THEORY, lw=1.0, label=T('E-D の緩和(式)', 'E-D relaxation (formula)'))
    a.plot([1800.0] * (NX * NY), c.ravel() * 1e5, color=S[0], lw=0, marker='o', ms=4,
           label=T('計算(全セル)', 'model (all cells)'))
    a.set_xlim(0, 1900)
    a.set_ylim(0, 4.6)
    a.set_xlabel(T('時刻 (s)', 'time (s)'))
    a.set_ylabel(T('浮遊砂の濃度 C (10$^{-5}$)', 'suspended concentration C (10$^{-5}$)'))
    a.legend(loc='lower right', fontsize=7)
    F.grid(a)
    a.set_title(T('(a) stir: 濃度', '(a) stir: concentration'))
    b = ax[1][0]
    logerr(b, XC, es[j], S[0], T('中央の行', 'central row'))
    err_frame(b, 1e-5, (0, NX * DX), T('相対差', 'relative difference'))
    F.note(b, 30, 1e-3 / 1.6, T('全セルの最大 %.1e' % es.max(), 'max over all cells %.1e' % es.max()), ha='left', va='top')
    b.legend(loc='lower right', fontsize=7)
    b.set_title(T('(e) stir: |C − c$_n$| / c$_n$', '(e) stir: |C − c$_n$| / c$_n$'))

    # bed: 掃流砂の流砂量
    qm, qb, qc = bed_values()
    a = ax[0][1]
    win = (XB >= 20 * DXB) & (XB <= 110 * DXB)
    wet_shade(a, 20 * DXB, 110 * DXB, label=T('判定の範囲', 'checked range'))
    a.plot(XB, qb[j] * 1e5, color=F.THEORY, lw=1.0, label=T('式(Soulsby + MPM)', 'formula (Soulsby + MPM)'))
    a.plot(XB[::3], qm[j][::3] * 1e5, color=S[0], lw=0, marker='o', ms=2.6, label=T('計算', 'model'))
    a.plot(XB, qc[j] * 1e5, color=S[1], lw=1.0, ls=(0, (4, 2)), label=T('流れだけ(MPM)', 'current only (MPM)'))
    fmin = (qb[:, win] / qc[:, win]).min()
    F.note(a, 60, 0.08, T('波で ≥ %.2f 倍\n(許容 > 1.5)' % fmin, 'waves: ≥ %.2f ×\n(tolerance > 1.5)' % fmin),
           ha='left', va='bottom')
    a.set_xlim(0, NX * DXB)
    a.set_ylim(0, 1.9)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('掃流砂 $q_b$ (10$^{-5}$ m²/s)', 'bed load $q_b$ (10$^{-5}$ m²/s)'))
    a.legend(loc='upper right', fontsize=7)
    F.grid(a)
    a.set_title(T('(b) bed: 掃流砂', '(b) bed: bed load'))
    b = ax[1][1]
    eb = np.abs(qm - qb) / qb
    for jj in range(NY):
        logerr(b, XB[win], eb[jj][win], S[0], T('8 行', '8 rows') if jj == 0 else None)
    err_frame(b, 1e-5, (0, NX * DXB))
    F.note(b, 15, 1e-3 / 1.6, T('最大 %.1e' % eb[:, win].max(), 'max %.1e' % eb[:, win].max()), ha='left', va='top')
    b.legend(loc='lower right', fontsize=7)
    b.set_title(T('(f) bed: 流砂量の相対差', '(f) bed: relative difference'))

    # asym: 岸向きの速度 u_a
    ua, ref = asym_values()
    a = ax[0][2]
    x0, x1 = 300.0, 1110.0
    a.plot(XC, ref[j], color=F.THEORY, lw=1.0, label=T('式(Ruessink ら)', 'formula (Ruessink et al.)'))
    a.plot(XC[::2], ua[j][::2], color=S[0], lw=0, marker='o', ms=2.6, label=T('計算 Wua', 'model Wua'))
    im = int(np.nanargmax(ua[j]))
    F.note(a, 1085, 0.0015, T('最大 %.4f m/s\n(i = %d)' % (ua[j][im], im + 1), 'max %.4f m/s\n(i = %d)' % (ua[j][im], im + 1)),
           ha='right', va='bottom')
    a.set_xlim(x0, x1)
    a.set_ylim(0, 0.075)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('岸向きの速度 $u_a$ (m/s)', 'onshore velocity $u_a$ (m/s)'))
    a.legend(loc='upper left', fontsize=7)
    F.grid(a)
    a.set_title(T('(c) asym: $u_a$(基本)', '(c) asym: $u_a$ (base)'))
    b = ax[1][2]
    ea = np.abs(ua - ref) / np.abs(ref)
    for jj in range(NY):
        logerr(b, XC, ea[jj], S[0], T('8 行', '8 rows') if jj == 0 else None)
    err_frame(b, 2e-4, (x0, x1))
    F.note(b, x0 + 15, 1e-3 / 1.6, T('最大 %.1e(%d セル)' % (np.nanmax(ea), np.isfinite(ea).sum()),
                                     'max %.1e (%d cells)' % (np.nanmax(ea), np.isfinite(ea).sum())), ha='left', va='top')
    b.legend(loc='lower right', fontsize=7)
    b.set_title(T('(g) asym: $u_a$ の相対差', '(g) asym: relative difference'))

    # turb: 底面の乱れ k_b
    wkb, kb, wu, ur, wb, hh = turb_values()
    a = ax[0][3]
    x0, x1 = 800.0, 1110.0
    ib = int(np.argmax(wb))
    ik = int(np.nanargmax(kb))
    a.plot(XC, kb * 1e3, color=F.THEORY, lw=1.0, label=T('式 $k_s$/(exp(h/$L_{mix}$) − 1)', 'formula $k_s$/(exp(h/$L_{mix}$) − 1)'))
    a.plot(XC, wkb * 1e3, color=S[0], lw=0, marker='o', ms=2.6, label=T('計算 Wkb', 'model Wkb'))
    a.axvline(XC[ib], color=F.TEXT2, lw=0.8, ls=':')
    F.note(a, XC[ib] - 4, 21.6, T('$D_b$ 最大\ni = %d' % (ib + 1), 'max $D_b$\ni = %d' % (ib + 1)), ha='right', va='top')
    F.note(a, XC[ik] - 8, wkb[ik] * 1e3, T('i = %d\nh = %.2f m' % (ik + 1, hh[ik]), 'i = %d\nh = %.2f m' % (ik + 1, hh[ik])),
           ha='right', va='center')
    a.set_xlim(x0, x1)
    a.set_ylim(0, 22)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('底面の乱れ $k_b$ (10$^{-3}$ m²/s²)', 'near-bed turbulence $k_b$ (10$^{-3}$ m²/s²)'))
    a.legend(loc='center left', fontsize=7)
    F.grid(a)
    a.set_title(T('(d) turb: $k_b$', '(d) turb: $k_b$'))
    b = ax[1][3]
    ok = np.isfinite(kb)
    logerr(b, XC[ok], np.abs(wkb - kb)[ok] / np.nanmax(kb), S[0], T('|Wkb − $k_b$| / max $k_b$', '|Wkb − $k_b$| / max $k_b$'))
    logerr(b, XC[ok], np.abs(wu - ur)[ok] / np.nanmax(ur), S[1], T('|Wu − $u_{rms}$| / max $u_{rms}$',
                                                                   '|Wu − $u_{rms}$| / max $u_{rms}$'), marker='s')
    err_frame(b, 1e-4, (0, NX * DX))
    F.note(b, 30, FLOOR * 2.2, T('0 は下端に描く', '0 drawn at the bottom'), ha='left', va='bottom')
    b.legend(loc='upper left', fontsize=7)
    b.set_title(T('(h) turb: 差 / 最大', '(h) turb: difference / max'))
    F.save(fig, 'result_formula.webp')


# ---------------------------------------------------------------- 高波浪と低波浪
def result_shore():
    fig, ax = F.figure(1, 3, width=11.0, height=3.7)
    fig.subplots_adjust(wspace=0.32)
    j = JC
    x0, x1 = 0.0, 1120.0
    out = {}
    for k, (tag, name) in enumerate((('storm', T('高波浪 storm($H_{m0}$ = 2 m, T = 8 s)', 'storm ($H_{m0}$ = 2 m, T = 8 s)')),
                                     ('calm', T('低波浪 calm($H_{m0}$ = 0.6 m, T = 12 s)', 'calm ($H_{m0}$ = 0.6 m, T = 12 s)')))):
        wb, wh = bil(tag, 'Wb')[j], bil(tag, 'Wh')[j]
        qx = bil(tag, 'Qsx')[j] + bil(tag, 'Qbx')[j]
        i0 = int(np.where(wb > 0.05 * wb.max())[0][0])
        wave = np.where(wh > 0.0)[0]
        if tag == 'storm':
            cells = [i for i in wave if i >= 20]
            lab = T('判定の範囲: 沖向き(< 0)', 'checked range: offshore (< 0)')
        else:
            zone = [i for i in wave if i < i0 - 4]
            qref = max(abs(qx[i]) for i in zone)
            cells = [i for i in zone if abs(qx[i]) > 0.01 * qref]
            lab = T('判定の範囲: 岸向き(> 0)', 'checked range: onshore (> 0)')
        a = ax[k]
        e = 1e5 if tag == 'storm' else 1e6
        wet_shade(a, XC[cells[0]] - DX / 2, XC[cells[-1]] + DX / 2, label=lab)
        a.axhline(0.0, color=F.TEXT2, lw=0.7)
        a.plot(*F.steps(XC[wave], qx[wave] * e), color=S[0], lw=1.2, label=T('岸沖の輸送 Qbx + Qsx', 'cross-shore transport Qbx + Qsx'))
        a.axvline(XC[i0] - DX / 2, color=F.TEXT2, lw=0.8, ls=':')
        ys = 0.5 if tag == 'storm' else -35.0
        F.note(a, XC[i0] - DX / 2 - 6, ys, T('砕波帯 →\ni ≥ %d' % (i0 + 1), 'surf zone →\ni ≥ %d' % (i0 + 1)),
               ha='right', va='bottom' if tag == 'storm' else 'center')
        a.set_xlim(x0, x1)
        a.set_xlabel('x (m)')
        a.set_ylabel(T('岸沖の輸送(岸向き +) (10$^{-%d}$ m²/s)' % (5 if tag == 'storm' else 6),
                       'cross-shore transport (onshore +) (10$^{-%d}$ m²/s)' % (5 if tag == 'storm' else 6)))
        a.legend(loc='lower left', fontsize=7.5)
        F.grid(a)
        a.set_title('(%s) %s' % ('ab'[k], name))
        out[tag] = (qx, cells, i0)
        dz = bil(tag, 'Z')[j] - bil(tag, 'Z', '0000')[j]
        out[tag] += (dz,)
    qs, cs, _, _ = out['storm']
    ax[0].set_ylim(-30, 5)
    F.note(ax[0], 30, -21, T('i = %d〜%d で最大 %.2e m²/s' % (cs[0] + 1, cs[-1] + 1, qs[cs].max()),
                             'i = %d–%d: max %.2e m²/s' % (cs[0] + 1, cs[-1] + 1, qs[cs].max())), ha='left', va='bottom')
    qcm, cc, _, _ = out['calm']
    ax[1].set_ylim(-60, 15)
    F.note(ax[1], 30, -20, T('i = %d〜%d(%d セル)で最小 %.2e m²/s' % (cc[0] + 1, cc[-1] + 1, len(cc), qcm[cc].min()),
                             'i = %d–%d (%d cells): min %.2e m²/s' % (cc[0] + 1, cc[-1] + 1, len(cc), qcm[cc].min())),
           ha='left', va='center')
    # (c) 地形の変化
    a = ax[2]
    a.axhline(0.0, color=F.TEXT2, lw=0.7)
    for k, tag in enumerate(('storm', 'calm')):
        dz = out[tag][3]
        a.plot(*F.steps(XC, dz * 1e3), color=S[k], lw=1.2, label=T('高波浪 storm', 'storm') if k == 0 else T('低波浪 calm', 'calm'))
    a.set_xlim(500, x1)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('地形の変化 Δz (mm)', 'bed change Δz (mm)'))
    a.legend(loc='center left', fontsize=7.5)
    F.grid(a)
    a.set_title(T('(c) 30 分の地形の変化(判定しない)', '(c) Bed change in 30 min (not checked)'))
    F.save(fig, 'result_shore.webp')


# ---------------------------------------------------------------- 崩れる砂の崖
def result_bluff():
    """(a) 初期と (b) 300 秒後の地盤高の平面、(c) 行 5 の断面(0・100・300 秒と、100 秒の水面)"""
    d, dx, jr = res('bluff'), 5.0, 4
    xc = (np.arange(NXB) + 0.5) * dx
    z = {k: np.array(read_bil(d, 'Z', k, NXB, NY), dtype=float) for k in ('0000', '0001', '0003')}
    h1 = np.array(read_bil(d, 'H', '0001', NXB, NY), dtype=float)
    fig = F.plt.figure(figsize=(11.0, 5.4), dpi=F.DPI)
    gs = fig.add_gridspec(2, 2, height_ratios=(1.0, 1.75), hspace=0.42, wspace=0.10,
                          left=0.065, right=0.90, top=0.95, bottom=0.09)
    x0 = 100.0
    ext = [0, NXB * dx, NY * dx, 0]
    for k, (key, name) in enumerate((('0000', T('(a) 初期の地盤高(白は静水面の高さ)', '(a) Initial bed level (white: still water level)')),
                                     ('0003', T('(b) 300 秒後', '(b) After 300 s')))):
        a = fig.add_subplot(gs[0, k])
        im = a.imshow(z[key], extent=ext, cmap='BrBG_r', vmin=-5.0, vmax=5.0, interpolation='nearest', aspect='auto')
        a.axhline((jr + 0.5) * dx, color=F.TEXT, lw=0.8, ls='--')
        a.set_xlim(x0, NXB * dx)
        a.set_xlabel('x (m)')
        if k == 0:
            a.set_ylabel(T('y (m)(北端から)', 'y from the north (m)'))
            F.arrow(a, (104, 9), (119, 6.4), color='white')
            a.text(112, 13, T('波', 'waves'), color='white', ha='center', va='center', fontsize=9)
        else:
            a.tick_params(labelleft=False)
        a.set_title(name)
    cax = fig.add_axes([0.915, 0.625, 0.014, 0.325])
    fig.colorbar(im, cax=cax, label=T('地盤高 (m)', 'bed level (m)'))
    a = fig.add_subplot(gs[1, :])
    eta = np.where(h1[jr] > 0.001, z['0001'][jr] + h1[jr], np.nan)
    F.section(a, xc, z['0001'][jr], eta=eta, zmin=-6.0)
    a.plot(*F.steps(xc, z['0000'][jr]), color=F.THEORY, lw=1.2, ls='--', label=T('地盤高: 初期', 'bed level: initial'))
    a.plot(*F.steps(xc, z['0001'][jr]), color=S[1], lw=1.8, label=T('地盤高: 100 秒後(塗った面と水面もこの時刻)', 'bed level: after 100 s (shaded ground and water too)'))
    a.plot(*F.steps(xc, z['0003'][jr]), color=S[2], lw=1.4, label=T('地盤高: 300 秒後', 'bed level: after 300 s'))
    # 100 秒後に、水のあるセルのうち、隣との水深の比がいちばん大きい浅いセル
    wet = [i for i in range(1, NXB - 1) if 0.001 < h1[jr][i] < 0.3]
    i = max(wet, key=lambda m: max(h1[jr][m - 1], h1[jr][m + 1]) / h1[jr][m])
    dn = max(h1[jr][i - 1], h1[jr][i + 1])
    F.note(a, xc[i], z['0001'][jr][i] + 0.75, T('水深 %.0f cm のセルが、水深 %.1f m のセルの隣にできる' % (h1[jr][i] * 100, dn),
                                                 'a cell %.0f cm deep forms next to a cell %.1f m deep' % (h1[jr][i] * 100, dn)),
           ha='center', va='bottom')
    a.annotate('', xy=(xc[i], z['0001'][jr][i] + h1[jr][i] + 0.05), xytext=(xc[i], z['0001'][jr][i] + 0.8),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=1.0))
    a.set_xlim(x0, NXB * dx)
    a.set_ylim(-6.0, 3.0)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('高さ (m)', 'elevation (m)'))
    a.legend(loc='lower right', fontsize=8, frameon=True, framealpha=0.9, edgecolor='none')
    a.set_title(T('(c) 行 j = 5 の断面', '(c) Section along the row j = 5'))
    F.save(fig, 'result_bluff.webp')


def main():
    setup()
    need = ['result', 'result_stir', 'result_bed', 'result_storm', 'result_calm', 'result_turb']
    if all(os.path.isdir(res('base' if t == 'result' else t[7:])) for t in need):
        result_beach()
        result_formula()
        result_shore()
        if os.path.isdir(res('bluff')):
            result_bluff()
    else:
        print('result*/ not found: skipping the result figures (run ./Run.sh first)')


if __name__ == '__main__':
    main()
