#!/usr/bin/env python3
"""test/fluvroute の図: 掃流砂を浅水流の辺の水の流量に沿って配る fluv_route の 6 つの構成。

  python3 Fig.py        → figs/setup.webp・figs/setup_depth.svg・figs/setup_steep.svg(配置)・figs/result_cross.webp・
                          figs/result_uni_box.webp・figs/result_depth.svg・figs/result_steep.svg(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)から描く。結果図は ./Run.sh の結果を読み、検定(Check_fluvroute.py)と同じ量を
描く: 急勾配の水路の谷底の地盤高の 2 階差分の rms(result_cross*/Z*.txt)、一様な流れの 60 分の河床変化の差
(result_uni*/Z0000・Z0002.txt)、閉じた箱の土砂の体積(save_box1/state.dat の z)、段のある水路の段の下にたまった砂と
まっすぐな水路の横への配り直し(save_step*・save_para*/state.dat の z)、急な水路の河床の変化(save_steep*/state.dat の z)。しきい値と区間は
Check_fluvroute.py の定数の行から読む(Check は import すると判定を回すので import しない)。
"""
import os
import re
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import (NX_U, NY_U, DX, S_U, SD0, NX_C, NY_C, W_CROSS, CROSS, WALL,  # noqa: E402
                       NX_B, NY_B, DX_B, Z_B, H_HI, H_LO, SD_B, NX_S, NY_S, DX_S, S_S, N_S, Q_S, X_STEP, H_STEP, H0_S,
                       NX_P, NY_P, DX_P, S_P, N_P, D_P, B_P, para_n, q_para, NX_T, NY_T, DX_T, S_T, W_T, HS_T, N_T,
                       steep_q, z_of)


def check_constants():
    """Check_fluvroute.py の定数の行(区間・しきい値)だけを読む。"""
    ns = {}
    for line in open(os.path.join(HERE, 'Check_fluvroute.py'), encoding='utf-8'):
        if re.match(r'^(UNI_I1|TOL_UNI|ALT_ROUTE|ALT_I1|TOL_VOL|TOL_STEP|T_STEP|PARA_X1|TOL_PARA|TOL_STEEP)\b', line):
            exec(line.split('#')[0], ns)
    return ns


C = check_constants()
JC, HALF = (NY_C + 1) // 2, W_CROSS // 2
ROWS_FLOOR = slice(JC - HALF - 1, JC + HALF)            # 谷底の行 5〜11(0 始まりの添字)
COL = {0: F.SERIES[0], 1: F.SERIES[1]}
NAME = {0: T('fluv_route = 0(幾何の通過幅)', 'fluv_route = 0 (geometric widths)'),
        1: T('fluv_route = 1(辺の水の流量)', 'fluv_route = 1 (edge water fluxes)')}


def Z(tag, k):
    return np.loadtxt(os.path.join(HERE, 'result_%s' % tag, 'Z%04d.txt' % k))


def read_rec(f):
    n = struct.unpack('<i', f.read(4))[0]
    payload = f.read(n)
    assert struct.unpack('<i', f.read(4))[0] == n, 'record marker mismatch'
    return payload


def read_rle(f, ntot):
    """state.dat の RLE 配列(Check_fluvroute.py の read_rle_array と同じ形式)。"""
    n, nrun = struct.unpack('<2q', read_rec(f))
    assert n == ntot
    runs = struct.unpack('<%dq' % (2 * nrun), read_rec(f))
    raw = read_rec(f)
    packed = struct.unpack('<%dd' % (len(raw) // 8), raw)
    out = np.zeros(n)
    i = k = 0
    for r in range(nrun):
        i += runs[2 * r]
        lit = runs[2 * r + 1]
        out[i:i + lit] = packed[k:k + lit]
        i += lit
        k += lit
    return out


def state_z(tag, nx, ny):
    with open(os.path.join(HERE, 'save_%s' % tag, 'state.dat'), 'rb') as f:
        read_rle(f, nx * ny)
        z = read_rle(f, nx * ny)
    return z.reshape(ny, nx)


def alt_rms(z, per_column=False):
    """谷底の行の流下方向の 2 階差分の rms(Check_fluvroute.py の (2)。列 ALT_I1+1〜ALT_I2−1)。"""
    i1, i2 = C['ALT_I1'], C['ALT_I2'] - 1
    zz = z[ROWS_FLOOR]
    a = zz[:, i1:i2] - 0.5 * (zz[:, i1 - 1:i2 - 1] + zz[:, i1 + 1:i2 + 1])
    if per_column:
        return np.sqrt((a ** 2).mean(axis=0))
    return np.sqrt((a ** 2).mean())


def setup():
    fig = F.plt.figure(figsize=(11.0, 8.6))
    gs = fig.add_gridspec(3, 2, height_ratios=[0.8, 0.95, 1.35], width_ratios=[1.0, 1.0], hspace=0.62, wspace=0.25)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, :])
    c = fig.add_subplot(gs[2, 0])
    d = fig.add_subplot(gs[2, 1])

    # (a) uni: 平面(縦を誇張)
    L, Wd = NX_U * DX, NY_U * DX
    F.rect(a, 0, 0, L, Wd, F.WATER)
    for y in (0, Wd):
        a.plot([0, L], [y, y], color=F.TEXT2, lw=1.0, ls=(0, (4, 3)), zorder=3)
    i1, i2 = C['UNI_I1'], C['UNI_I2']
    F.rect(a, (i1 - 1) * DX, 0, (i2 - i1 + 1) * DX, Wd, 'none', ec=F.TEXT, lw=1.0, ls=(0, (3, 2)), zorder=4)
    F.arrow(a, (-170, Wd / 2), (-8, Wd / 2))
    F.label(a, -176, Wd / 2 + 8, T('区間流入\n西の 9 セル\nQ = 180 m³/s\n均等に配る', 'inflow\nall 9 west cells\nQ = 180 m³/s\nsplit equally'),
            ha='left', va='bottom', fontsize=7.5)
    F.arrow(a, (L + 8, Wd / 2), (L + 170, Wd / 2))
    F.label(a, L + 178, Wd / 2 + 10, T('自由流出', 'free outflow'), ha='right', va='bottom')
    F.label(a, (i1 + i2 - 1) / 2 * DX, Wd / 2,
            T('判定 1 の比較の列 %d〜%d' % (i1, i2), 'columns %d–%d compared in check 1' % (i1, i2)), ha='center', va='center')
    F.label(a, 20, Wd / 2, T('勾配 %.2f、n = 0.035、土層厚 %.0f m\nMPM、d50 = 2 cm、容量給砂' % (S_U, SD0),
                             'slope %.2f, n = 0.035, soil %.0f m\nMPM, d50 = 2 cm, capacity feed' % (S_U, SD0)), ha='left', va='center')
    F.note(a, L / 2, Wd + 6, T('北・南の辺は側方 Neumann(外にも同じ水路が続く)',
                               'north and south edges: lateral Neumann (the same channel continues outside)'),
           ha='center', va='bottom')
    a.set_xlim(-180, L + 180)
    a.set_ylim(-10, Wd + 45)
    a.set_xticks(np.arange(0, L + 1, 200))
    a.set_yticks([0, Wd])
    a.set_xlabel(T('x (m)  ― Δx = %.0f m、%d × %d セル。初期水深 0.66 m' % (DX, NX_U, NY_U),
                   'x (m)  ― Δx = %.0f m, %d × %d cells; initial depth 0.66 m' % (DX, NX_U, NY_U)))
    a.set_ylabel('y (m)')
    a.set_title(T('(a) uni0・uni1: 横断方向に一様な流れ(平面。縦を誇張)', '(a) uni0, uni1: flow uniform across (plan; vertical scale exaggerated)'))

    # (b) cross: 平面(縦を誇張)
    L, Wd = NX_C * DX, NY_C * DX
    y0 = (NY_C - (JC + HALF)) * DX
    y1 = (NY_C - (JC - HALF) + 1) * DX
    F.rect(b, 0, 0, L, Wd, F.HIGH)
    F.rect(b, 0, y0, L, y1 - y0, F.WATER)
    for y in (0, Wd):
        b.plot([0, L], [y, y], color=F.WALL, lw=2.0, zorder=3)
    ia, ib = C['ALT_I1'] + 1, C['ALT_I2'] - 1
    F.rect(b, (ia - 1) * DX, y0, (ib - ia + 1) * DX, y1 - y0, 'none', ec=F.TEXT, lw=1.0, ls=(0, (3, 2)), zorder=4)
    F.arrow(b, (-280, (y0 + y1) / 2), (-10, (y0 + y1) / 2))
    F.label(b, -292, (y0 + y1) / 2 + 12, T('区間流入\n谷底の 7 セル\nQ = 200 m³/s\n通水能按分', 'inflow\n7 floor cells\nQ = 200 m³/s\nby conveyance'),
            ha='left', va='bottom', fontsize=7.5)
    F.arrow(b, (L + 10, (y0 + y1) / 2), (L + 280, (y0 + y1) / 2))
    F.label(b, L + 292, (y0 + y1) / 2 + 12, T('自由流出', 'free outflow'), ha='right', va='bottom')
    F.label(b, (ia + ib - 1) / 2 * DX, (y0 + y1) / 2,
            T('判定 2 の rms をとる谷底(行 %d〜%d、列 %d〜%d)' % (JC - HALF, JC + HALF, ia, ib),
              'floor where check 2 takes the rms (rows %d–%d, columns %d–%d)' % (JC - HALF, JC + HALF, ia, ib)),
            ha='center', va='center')
    F.label(b, L / 2, (Wd + y1) / 2, T('谷壁(31°、土層なし)', 'valley wall (31°, no soil)'), ha='center', va='center')
    F.label(b, L / 2, y0 / 2, T('谷壁(31°、土層なし)', 'valley wall (31°, no soil)'), ha='center', va='center')
    b.set_xlim(-300, L + 300)
    b.set_ylim(-15, Wd + 15)
    b.set_xticks(np.arange(0, L + 1, 250))
    b.set_yticks([0, y0, y1, Wd])
    b.set_xlabel(T('x (m)  ― Δx = %.0f m、%d × %d セル。勾配 %.2f。北・南の辺は壁' % (DX, NX_C, NY_C, S_U),
                   'x (m)  ― Δx = %.0f m, %d × %d cells; slope %.2f; walls at the north and south edges' % (DX, NX_C, NY_C, S_U)))
    b.set_ylabel('y (m)')
    b.set_title(T('(b) cross0・cross1: 急勾配の谷(平面。縦を誇張)', '(b) cross0, cross1: steep valley (plan; vertical scale exaggerated)'))

    # (c) cross: 横断(北が左)。高さは谷の中心の河床から
    jj = np.arange(1, NY_C + 1)
    dj = np.abs(jj - JC)
    zr = np.where(dj <= HALF, CROSS * dj * DX, CROSS * HALF * DX + WALL * (dj - HALF) * DX)
    eta = np.where(dj <= HALF, zr + 0.5, zr)
    yc = (jj - 0.5) * DX
    F.section(c, yc, zr, eta, zmin=-SD0 - 0.4)
    xs2, zs2 = F.steps(yc, np.where(dj <= HALF, zr - SD0, zr))
    c.plot(xs2, zs2, color=F.GROUND_LINE, lw=0.8, ls=(0, (3, 2)), zorder=4)
    F.dim(c, ((JC - HALF - 1) * DX, 2.0), ((JC + HALF) * DX, 2.0), T('谷底 %d セル = %.0f m' % (W_CROSS, W_CROSS * DX),
                                                                      'floor %d cells = %.0f m' % (W_CROSS, W_CROSS * DX)))
    F.note(c, (JC - 0.5) * DX, 1.3, T('横断勾配 %.2f(中心へ)' % CROSS, 'cross slope %.2f (to the centre)' % CROSS),
           ha='center', va='bottom', color=F.TEXT)
    F.dim(c, ((JC - 0.5) * DX, 0.0), ((JC - 0.5) * DX, 0.5), '0.5 m', offset=(9, 0.0))
    F.dim(c, ((JC + 1.5) * DX, CROSS * 2 * DX - SD0), ((JC + 1.5) * DX, CROSS * 2 * DX), T('土層 %.0f m' % SD0, 'soil %.0f m' % SD0),
          offset=(14, 0))
    F.note(c, 4, 2.9, T('谷壁: 1 セルで\n+%.0f m(上は省略)' % (WALL * DX), 'wall: +%.0f m\nper cell (top cut)' % (WALL * DX)),
           ha='left', va='top', color=F.TEXT, fontsize=7.5)
    c.set_xlim(0, NY_C * DX)
    c.set_ylim(-SD0 - 0.4, 3.0)
    c.set_xticks([0, (JC - HALF - 1) * DX, (JC + HALF) * DX, NY_C * DX])
    c.set_xticklabels([T('北 0', 'N 0'), '%d' % ((JC - HALF - 1) * DX), '%d' % ((JC + HALF) * DX),
                       T('%d 南' % (NY_C * DX), '%d S' % (NY_C * DX))])
    c.set_xlabel(T('北端からの距離 (m)', 'distance from the north edge (m)'))
    c.set_ylabel(T('谷の中心の河床からの高さ (m)', 'height above the valley centre (m)'))
    c.set_title(T('(c) cross: 横断(初期水深 0.5 m)', '(c) cross: cross-section (initial depth 0.5 m)'))

    # (d) box1: 縦断(閉じた箱のダム破壊流)
    L = NX_B * DX_B
    xh = L / 2
    xs = np.array([0.0, xh, xh, L])
    F.section(d, xs, np.full(4, Z_B), np.array([Z_B + H_HI, Z_B + H_HI, Z_B + H_LO, Z_B + H_LO]),
              zmin=Z_B - SD_B - 0.5, cells=False)
    d.plot([0, L], [Z_B - SD_B] * 2, color=F.GROUND_LINE, lw=0.8, ls=(0, (3, 2)), zorder=4)
    for x in (0, L):
        d.plot([x, x], [Z_B - SD_B - 0.5, Z_B + H_HI + 0.6], color=F.WALL, lw=3.0, zorder=5)
    F.dim(d, (100, Z_B), (100, Z_B + H_HI), '%.0f m' % H_HI, offset=(14, 0))
    F.dim(d, (300, Z_B), (300, Z_B + H_LO), '%.1f m' % H_LO, offset=(16, 0))
    F.dim(d, (200, Z_B - SD_B), (200, Z_B), T('土層 %.0f m' % SD_B, 'soil %.0f m' % SD_B), offset=(26, 0))
    F.note(d, 200, Z_B + H_HI + 0.25, T('%d × %d セル、Δx = %.0f m、4 辺とも壁\n芦田・道上、d50 = 2 mm' % (NX_B, NY_B, DX_B),
                                       '%d × %d cells, Δx = %.0f m, walls on all 4 edges\nAshida–Michiue, d50 = 2 mm' % (NX_B, NY_B, DX_B)),
           ha='center', va='bottom', color=F.TEXT)
    d.set_xlim(-10, L + 10)
    d.set_ylim(Z_B - SD_B - 0.5, Z_B + H_HI + 1.1)
    d.set_xlabel('x (m)')
    d.set_ylabel(T('高さ (m)', 'elevation (m)'))
    d.set_title(T('(d) box1: 閉じた箱の水深の段(縦断)', '(d) box1: depth step in a closed box (long section)'))
    F.save(fig, 'setup.webp')


def result_cross():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.0, 1.0, 1.75], width_ratios=[1.0, 0.016], hspace=0.62, wspace=0.03)
    axm = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[1, 0])]
    cax = fig.add_subplot(gs[0:2, 1])
    gb = gs[2, :].subgridspec(1, 2, width_ratios=[1.45, 1.0], wspace=0.28)
    c = fig.add_subplot(gb[0, 0])
    d = fig.add_subplot(gb[0, 1])
    xa, xb = C['ALT_I1'] * DX, (C['ALT_I2'] - 1) * DX           # rms の区間(列 ALT_I1+1〜ALT_I2−1)の両端の x
    im = None
    rms = {}
    for r, ax in ((0, axm[0]), (1, axm[1])):
        z4, z0 = Z('cross%d' % r, 4), Z('cross%d' % r, 0)
        rms[r] = alt_rms(z4)
        im = ax.imshow(z4 - z0, extent=(0, NX_C * DX, 0, NY_C * DX), origin='upper', cmap='RdBu_r',
                       vmin=-0.4, vmax=0.4, interpolation='nearest', aspect='auto')
        for x in (xa, xb):
            ax.axvline(x, color=F.TEXT, lw=0.8, ls=(0, (3, 2)))
        ax.set_ylabel('y (m)')
        ax.set_yticks([0, 150, 300])
        ax.set_xlim(0, NX_C * DX)
        ax.set_title(T('(%s) cross%d: 2 時間後の河床の変化(判定 2 の区間の rms %.4f m)',
                       '(%s) cross%d: bed change after 2 h (rms in the check-2 window %.4f m)') % ('ab'[r], r, rms[r]))
    F.note(axm[0], (xa + xb) / 2, 296, T('← 判定 2 の rms の区間(破線の間。谷底の行 %d〜%d)→' % (JC - HALF, JC + HALF),
                                       '← check-2 rms window (between the dashed lines; floor rows %d–%d) →'
                                       % (JC - HALF, JC + HALF)),
           ha='center', va='top', color=F.TEXT)
    axm[1].set_xlabel('x (m)')
    cb = fig.colorbar(im, cax=cax)
    cb.set_label(T('河床の変化 Δz (m)', 'bed change Δz (m)'))

    # (c) 列ごとの 2 階差分の rms(谷底の 7 行。2 時間後)
    floor = 1.0e-5
    xc = (np.arange(NX_C) + 0.5) * DX
    c.axvspan(xa, xb, color=F.WINDOW, lw=0, zorder=0)
    for r in (0, 1):
        zz = Z('cross%d' % r, 4)[ROWS_FLOOR]
        a = zz[:, 1:-1] - 0.5 * (zz[:, :-2] + zz[:, 2:])
        v = np.sqrt((a ** 2).mean(axis=0))
        c.plot(xc[1:-1], np.maximum(v, floor), color=COL[r], lw=1.2, marker='o', ms=2.6, zorder=3,
               label=NAME[r] + T('  区間の rms %.4f m' % rms[r], '  window rms %.4f m' % rms[r]))
    c.set_yscale('log')
    c.set_xlim(0, NX_C * DX)
    c.set_ylim(floor * 0.7, 0.6)
    F.note(c, (xa + xb) / 2, 0.42, T('判定 2 の区間(列 %d〜%d)' % (C['ALT_I1'] + 1, C['ALT_I2'] - 1),
                                    'check-2 window (columns %d–%d)' % (C['ALT_I1'] + 1, C['ALT_I2'] - 1)),
           ha='center', va='top')
    c.set_xlabel(T('x (m)  ― 0 は下端に描く(出力は小数 4 桁)', 'x (m)  ― 0 drawn at the bottom (output has 4 decimals)'))
    c.set_ylabel(T('2 階差分の rms (m)', 'rms of the 2nd difference (m)'))
    c.set_title(T('(c) 2 時間後の列ごとの 2 階差分の rms(谷底の 7 行)', '(c) rms of the 2nd difference per column at 2 h (7 floor rows)'))
    c.legend(loc='upper center', bbox_to_anchor=(0.5, 0.88), fontsize=7.5)
    F.grid(c)

    # (d) 判定 2 の区間の rms の時間変化(判定は 2 時間)
    th = np.arange(1, 5) * 0.5
    for r in (0, 1):
        v = [alt_rms(Z('cross%d' % r, k)) for k in range(1, 5)]
        d.plot(th, v, color=COL[r], lw=1.4, marker='o', ms=4, label=NAME[r], zorder=3)
        F.note(d, 2.05, v[-1], '%.4f m' % v[-1], ha='left', va='center', color=F.TEXT)
    d.axhline(C['ALT_GEOM'], color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    d.axhline(C['ALT_ROUTE'], color=F.THEORY, lw=0.9, ls=(0, (1, 1.5)))
    F.note(d, 0.42, C['ALT_GEOM'] - 0.001, T('0 の下限 %.2f m' % C['ALT_GEOM'], 'lower limit for 0: %.2f m' % C['ALT_GEOM']),
           ha='left', va='top')
    F.note(d, 2.38, C['ALT_ROUTE'] + 0.001, T('1 の上限 %.3f m' % C['ALT_ROUTE'], 'upper limit for 1: %.3f m' % C['ALT_ROUTE']),
           ha='right', va='bottom')
    d.set_xlim(0.4, 2.4)
    d.set_xticks(th)
    d.set_ylim(0, 0.048)
    d.set_xlabel(T('時刻 (時間)', 'time (h)'))
    d.set_ylabel(T('区間の 2 階差分の rms (m)', 'window rms of the 2nd difference (m)'))
    d.set_title(T('(d) 判定 2 の区間の rms の時間変化', '(d) Window rms in time (check 2)'))
    d.legend(loc='upper left', bbox_to_anchor=(0.0, 0.88), fontsize=7.5)
    F.grid(d)
    F.save(fig, 'result_cross.webp')


def result_uni_box():
    fig, (a, b, c) = F.figure(1, 3, width=12.0, height=3.9, gridspec_kw=dict(width_ratios=[1.0, 1.0, 1.05]))
    xc = (np.arange(NX_U) + 0.5) * DX
    i1, i2 = C['UNI_I1'], C['UNI_I2']
    dz = {r: Z('uni%d' % r, 2) - Z('uni%d' % r, 0) for r in (0, 1)}

    # (a) 60 分の河床変化(9 行の平均)
    a.axvspan((i1 - 1) * DX, i2 * DX, color=F.WINDOW, lw=0, zorder=0)
    for r, ls in ((0, '-'), (1, (0, (4, 2)))):
        m = np.abs(dz[r][:, i1 - 1:i2]).mean()
        a.plot(*F.steps(xc, dz[r].mean(axis=0)), color=COL[r], lw=1.3, ls=ls, zorder=3,
               label=NAME[r] + T('  区間平均 |Δz| %.4f m' % m, '  mean |Δz| %.4f m' % m))
    a.axhline(0, color=F.TEXT2, lw=0.6)
    F.note(a, (i1 + i2 - 1) / 2 * DX, 0.0205, T('比較の列 %d〜%d' % (i1, i2), 'columns %d–%d' % (i1, i2)), ha='center', va='top')
    a.set_xlim(0, NX_U * DX)
    a.set_ylim(-0.009, 0.022)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('60 分の河床変化 Δz (m)(9 行の平均)', 'bed change in 60 min Δz (m) (mean of the 9 rows)'))
    a.set_title(T('(a) uni: 河床の変化', '(a) uni: bed change'))
    a.legend(loc='lower center', fontsize=7)
    F.grid(a)

    # (b) 2 つの配分の差(列ごとの 9 行の最大)
    diff = np.abs(dz[1] - dz[0]).max(axis=0)
    floor = 1.0e-5
    a_in = diff[i1 - 1:i2].max()
    b.axvspan((i1 - 1) * DX, i2 * DX, color=F.WINDOW, lw=0, zorder=0)
    b.fill_between([(i1 - 1) * DX, i2 * DX], floor, C['TOL_UNI'], color=F.BAND, lw=0, zorder=0.5,
                   label=T('判定 1 の許容(< %.0e m)' % C['TOL_UNI'], 'check 1 tolerance (< %.0e m)' % C['TOL_UNI']))
    b.plot(*F.steps(xc, np.maximum(diff, floor)), color=F.SERIES[0], lw=1.3, zorder=3,
           label=T('max |Δz₁ − Δz₀|(0 は下端に描く)', 'max |Δz₁ − Δz₀| (0 drawn at the bottom)'))
    F.note(b, (i1 + i2 - 1) / 2 * DX, 3.0e-3, T('列 %d〜%d の最大\n%.1e m' % (i1, i2, a_in), 'max in columns %d–%d\n%.1e m' % (i1, i2, a_in)),
           ha='center', va='bottom', color=F.TEXT)
    F.note(b, 135, 0.0115, T('← 流入口の近くの最大 %.1e m' % diff.max(), '← largest near the inlet %.1e m' % diff.max()),
           ha='left', va='bottom', color=F.TEXT)
    b.set_yscale('log')
    b.set_xlim(0, NX_U * DX)
    b.set_ylim(floor * 0.8, 0.1)
    b.set_xlabel(T('x (m)  ― 出力は小数 4 桁(1e-4 m 未満は読めない)', 'x (m)  ― output has 4 decimals (below 1e-4 m unreadable)'))
    b.set_ylabel(T('2 つの配分の河床変化の差 (m)', 'difference of the bed change (m)'))
    b.set_title(T('(b) uni: fluv_route = 1 と 0 の差(判定 1)', '(b) uni: fluv_route = 1 minus 0 (check 1)'))
    b.legend(loc='upper right', fontsize=7)
    F.grid(b)

    # (c) box1: 5 分後の河床の変化と体積
    zb = state_z('box1', NX_B, NY_B)
    dzb = zb - Z_B
    s, sa = dzb.sum(), np.abs(dzb).sum()
    im = c.imshow(dzb * 1000, extent=(0, NX_B * DX_B, 0, NY_B * DX_B), origin='upper', cmap='RdBu_r',
                  vmin=-4.5, vmax=4.5, interpolation='nearest', aspect='equal')
    from mpl_toolkits.axes_grid1 import make_axes_locatable
    cb = fig.colorbar(im, cax=make_axes_locatable(c).append_axes('right', size='4%', pad=0.08))
    cb.set_label(T('河床の変化 Δz (mm)', 'bed change Δz (mm)'))
    c.set_xlabel(T('x (m)\nΣ(z − z₀) = %.1e m·セル、Σ|z − z₀| = %.3f m·セル\n相対 %.1e(許容 %.0e)、max |Δz| = %.4f m'
                   % (s, sa, abs(s) / sa, C['TOL_VOL'], np.abs(dzb).max()),
                   'x (m)\nΣ(z − z₀) = %.1e m·cell, Σ|z − z₀| = %.3f m·cell\nrelative %.1e (tolerance %.0e), max |Δz| = %.4f m'
                   % (s, sa, abs(s) / sa, C['TOL_VOL'], np.abs(dzb).max())))
    c.set_ylabel('y (m)')
    c.set_title(T('(c) box1: 5 分後の河床の変化(判定 3)', '(c) box1: bed change after 5 min (check 3)'))
    fig.tight_layout()
    F.save(fig, 'result_uni_box.webp')


def setup_depth():
    """水深の変わる 2 つの水路(step・para)の配置。"""
    fig, (a, b) = F.figure(1, 2, width=11.0, height=3.9, gridspec_kw=dict(width_ratios=[1.25, 1.0]))
    # (a) step: 縦断
    x = (np.arange(NX_S) + 0.5) * DX_S
    zb = np.array([z_of('step', i + 1, 1) for i in range(NX_S)])
    eta = 10.0 - S_S * x + H0_S
    eta[x > X_STEP] = 10.0 - S_S * X_STEP + H0_S
    F.section(a, x, zb, eta, zmin=3.4, cells=False)
    F.dim(a, (150, 10.0 - S_S * 150), (150, 10.0 - S_S * 150 + H0_S), '%.1f m' % H0_S, offset=(34, 0))
    F.dim(a, (640, zb[-1]), (640, eta[-1]), '%.1f m' % (H0_S + H_STEP), offset=(34, 0))
    F.arrow(a, (20, 10.9), (110, 10.9))
    F.note(a, 20, 12.15, T('区間流入 %.1f m²/s(西の全 %d セル。均等)' % (Q_S, NY_S), 'inflow %.1f m²/s (all %d west cells, split equally)' % (Q_S, NY_S)),
           ha='left', va='bottom', color=F.TEXT)
    F.note(a, NX_S * DX_S - 8, 12.15, T('東の辺: 規定水位', 'east edge: fixed water level'), ha='right', va='bottom', color=F.TEXT)
    F.note(a, 30, 6.6, T('幅 %.0f m(%d 行)、南北は壁\n勾配 %.3f、n = %.2f\nMPM、d50 = 2 mm、容量給砂' % (NY_S * DX_S, NY_S, S_S, N_S),
                         '%.0f m wide (%d rows), walls N and S\nslope %.3f, n = %.2f\nMPM, d50 = 2 mm, capacity feed' % (NY_S * DX_S, NY_S, S_S, N_S)),
           ha='left', va='center', color=F.TEXT)
    a.set_xlim(0, NX_S * DX_S)
    a.set_ylim(3.4, 13.0)
    a.set_xlabel(T('x (m)  ― Δx = %.0f m、%d × %d セル' % (DX_S, NX_S, NY_S), 'x (m)  ― Δx = %.0f m, %d × %d cells' % (DX_S, NX_S, NY_S)))
    a.set_ylabel(T('高さ (m)', 'elevation (m)'))
    a.set_title(T('(a) step0・step1: 途中で深くなる水路(縦断)', '(a) step0, step1: channel that deepens (long section)'))
    # (b) para: 横断
    n = np.array([para_n(j + 1) for j in range(NY_P)])
    zr = D_P * (n / B_P) ** 2
    act = np.abs(n) <= 42.0
    F.section(b, n[act], zr[act], np.where(np.abs(n[act]) < B_P, D_P, zr[act]), zmin=-1.2)
    F.dim(b, (0, 0.0), (0, D_P), '%.0f m' % D_P, offset=(4, 0))
    F.dim(b, (-B_P, D_P + 0.45), (B_P, D_P + 0.45), T('水面の幅 %.0f m' % (2 * B_P), 'surface width %.0f m' % (2 * B_P)))
    F.note(b, 0, -0.62, T('流れは紙面に直交。勾配 %.3f、n = %.2f、等流 %.0f m³/s\nMPM、d50 = 2 mm、容量給砂、河床勾配の項なし' % (S_P, N_P, q_para()),
                          'flow normal to the page; slope %.3f, n = %.2f, uniform flow %.0f m³/s\nMPM, d50 = 2 mm, capacity feed, no bed-slope term' % (S_P, N_P, q_para())),
           ha='center', va='center', color=F.TEXT)
    b.set_xlim(-42.5, 42.5)
    b.set_ylim(-1.2, 4.3)
    b.set_xlabel(T('軸からの距離 (m)  ― Δx = %.0f m、長さ %.0f m' % (DX_P, NX_P * DX_P), 'distance from the axis (m)  ― Δx = %.0f m, %.0f m long' % (DX_P, NX_P * DX_P)))
    b.set_ylabel(T('中央の河床からの高さ (m)', 'height above the bed at the axis (m)'))
    b.set_title(T('(b) para0・para1: まっすぐな水路(横断)', '(b) para0, para1: straight channel (cross-section)'))
    fig.tight_layout()
    F.save(fig, 'setup_depth.svg')


def result_depth():
    """判定 4(段の下にたまった砂)と判定 5(まっすぐな水路の横への配り直し)。"""
    fig, (a, b) = F.figure(1, 2, width=11.0, height=4.1, gridspec_kw=dict(width_ratios=[1.15, 1.0]))
    # (a) step: 段のまわりの河床の縦断(9 行の平均)
    x = (np.arange(NX_S) + 0.5) * DX_S
    z0 = np.array([z_of('step', i + 1, 1) for i in range(NX_S)])
    i0 = int(round(X_STEP / DX_S))
    a.plot(*F.steps(x, z0), color=F.GROUND_LINE, lw=1.1, zorder=2, label=T('初め', 'initial'))
    for r, ls in ((0, '-'), (1, (0, (4, 2)))):
        z = state_z('step%d' % r, NX_S, NY_S)
        v = (z - z0)[:, i0:].sum(axis=1).mean() * DX_S
        a.plot(*F.steps(x, z.mean(axis=0)), color=COL[r], lw=1.6, ls=ls, zorder=3,
               label=NAME[r] + T('  段の下に %.1f m²' % v, '  %.1f m² below the step' % v))
    a.set_xlim(240, 520)
    a.set_ylim(5.2, 10.6)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('河床の高さ (m)(9 行の平均)', 'bed elevation (m) (mean of the 9 rows)'))
    a.set_title(T('(a) step: 地形 40 時間後の河床の縦断(判定 4)', '(a) step: bed after 40 h of bed time (check 4)'))
    a.legend(loc='lower left', fontsize=7.5)
    F.grid(a)
    # (b) para: 横への配り直し(断面の平均の変化を引いた、行ごとの平均)
    rows = [j for j in range(NY_P) if abs(para_n(j + 1)) < B_P]
    n = np.array([para_n(j + 1) for j in rows])
    zp = np.array([[z_of('para', i + 1, j + 1) for i in range(NX_P)] for j in rows])
    i1, i2 = int(round(C['PARA_X1'] / DX_P)), int(round(C['PARA_X2'] / DX_P))
    b.axhspan(-C['TOL_PARA'] * 100, C['TOL_PARA'] * 100, color=F.BAND, lw=0, zorder=0,
              label=T('1 の rms の上限 ±%.0f cm' % (C['TOL_PARA'] * 100), 'upper limit of the rms for 1: ±%.0f cm' % (C['TOL_PARA'] * 100)))
    b.axhline(0, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('横へ動かない(理論)', 'no lateral movement (theory)'))
    for r in (0, 1):
        dz = (state_z('para%d' % r, NX_P, NY_P)[rows] - zp)[:, i1:i2]
        ni = int(round(C['PARA_DX'] / DX_P))
        q = dz.reshape(len(rows), -1, ni)
        q = q - q.mean(axis=(0, 2), keepdims=True)
        b.plot(n, q.mean(axis=(1, 2)) * 100, color=COL[r], lw=1.4, marker='o', ms=4, zorder=3,
               label=NAME[r] + '  rms %.1f cm' % (np.sqrt((q ** 2).mean()) * 100))
    b.set_xlim(-B_P, B_P)
    b.set_ylim(-14, 10)
    b.set_xlabel(T('軸からの距離 (m)(左右の端が水際)', 'distance from the axis (m) (the water edges are at both ends)'))
    b.set_ylabel(T('横への配り直し (cm)', 'lateral redistribution (cm)'))
    b.set_title(T('(b) para: 1 時間後(x = %.0f〜%.0f m の平均。判定 5)' % (C['PARA_X1'], C['PARA_X2']),
                  '(b) para: after 1 h (mean of x = %.0f–%.0f m; check 5)' % (C['PARA_X1'], C['PARA_X2'])))
    b.legend(loc='upper center', fontsize=7.5, ncol=2)
    F.grid(b)
    fig.tight_layout()
    F.save(fig, 'result_depth.svg')


def steep_name(k):
    """steep の水路 k の名前(勾配。セルより狭い水路は川幅も)"""
    w = T('(川幅 %.0f m)' % W_T[k], ' (%.0f m wide)' % W_T[k]) if W_T[k] < DX_T else ''
    return T('勾配 1/%.0f' % (1 / S_T[k]), 'slope 1/%.0f' % (1 / S_T[k])) + w


def setup_steep():
    """急な水路 4 本(steep)の配置(平面。縦を誇張)。"""
    fig, a = F.figure(1, 1, width=9.6, height=3.3)
    L, W = NX_T * DX_T, NY_T * DX_T
    F.rect(a, 0, 0, L, W, F.GROUND)
    for k, s in enumerate(S_T):
        j = 2 * (k + 1)
        y = W - (j - 0.5) * DX_T
        F.rect(a, 0, y - W_T[k] / 2, L, W_T[k], F.WATER)
        F.arrow(a, (-75, y), (-6, y))
        F.arrow(a, (L + 6, y), (L + 75, y))
        F.label(a, L / 2, y, steep_name(k) + T('、水深 %.2f m、流量 %.1f m³/s', ', depth %.2f m, discharge %.1f m³/s') % (HS_T / s, steep_q(j)),
                ha='center', va='center')
    F.note(a, -80, W + 4, T('区間流入と平衡給砂', 'inflow with equilibrium feed'), ha='left', va='bottom', color=F.TEXT)
    F.note(a, L + 80, W + 4, T('自由流出', 'free outflow'), ha='right', va='bottom', color=F.TEXT)
    F.note(a, L / 2, W + 4, T('水路の間は計算しないセル', 'no computation between the channels'), ha='center', va='bottom')
    a.set_xlim(-90, L + 90)
    a.set_ylim(-3, W + 18)
    a.set_yticks([0, W])
    a.set_ylabel('y (m)')
    a.set_xlabel(T('x (m)  ― Δx = %.0f m、%d × %d セル。n = %.2f、芦田・道上、河床勾配の項あり' % (DX_T, NX_T, NY_T, N_T),
                   'x (m)  ― Δx = %.0f m, %d × %d cells; n = %.2f, Ashida–Michiue, with the bed-slope term' % (DX_T, NX_T, NY_T, N_T)))
    a.set_title(T('steep: 急なまっすぐな水路 4 本(平面。縦を誇張)', 'steep: four steep straight channels (plan; vertical scale exaggerated)'))
    fig.tight_layout()
    F.save(fig, 'setup_steep.svg')


def result_steep():
    """判定 6(自由流出の辺から等流のまま砂が出る)。"""
    fig, ax = F.figure(1, 2, width=11.0, height=3.7, sharey=True)
    x = (np.arange(NX_T) + 0.5) * DX_T
    tol = C['TOL_STEEP'] * 1000
    for a, c, lab in ((ax[0], 'steep1', T('(a) steep1(粒径 1 cm)', '(a) steep1 (10 mm)')),
                      (ax[1], 'steepm1', T('(b) steepm1(粒径 5 mm と 2 cm の混合)', '(b) steepm1 (mixture of 5 mm and 20 mm)'))):
        z = state_z(c, NX_T, NY_T)
        a.axhspan(-tol, tol, color=F.BAND, lw=0, zorder=0, label=T('判定 6 の許容 ±%.0f mm' % tol, 'check 6 tolerance ±%.0f mm' % tol))
        a.axhline(0, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('動かない(理論)', 'no change (theory)'))
        for k in range(len(S_T)):
            j = 2 * (k + 1)
            d = (z[j - 1] - np.array([z_of('steep', i + 1, j) for i in range(NX_T)])) * 1000
            i1 = C['STEEP_I1'] if W_T[k] < DX_T else 1          # 判定する区間(実線)
            if i1 > 1:
                a.plot(*F.steps(x[:i1 - 1], d[:i1 - 1]), color=F.SERIES[k], lw=0.9, ls=(0, (1.5, 1.5)), zorder=3)
            a.plot(*F.steps(x[i1 - 1:], d[i1 - 1:]), color=F.SERIES[k], lw=1.5, zorder=3, label=steep_name(k))
        a.set_xlim(0, NX_T * DX_T)
        a.set_ylim(-1.5 * tol, 2.0 * tol)                       # 上の余白に凡例を置く
        a.set_xlabel(T('x (m)(右端が自由流出の辺)', 'x (m) (the right end is the free-outflow edge)'))
        a.set_title(lab)
        F.grid(a)
    ax[0].set_ylabel(T('河床の変化 (mm)', 'bed change (mm)'))
    ax[1].legend(loc='upper right', fontsize=7.5, ncol=2)
    fig.tight_layout()
    F.save(fig, 'result_steep.svg')


if __name__ == '__main__':
    setup()
    setup_depth()
    setup_steep()
    result_cross()
    result_uni_box()
    result_depth()
    result_steep()
