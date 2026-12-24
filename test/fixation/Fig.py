#!/usr/bin/env python3
"""test/fixation の図: 内岸砂州の定着(f_fixation)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)と param の値から描き、出水時の水面の例だけ off の結果(H・Z)を使う。
結果図は ./Run.sh の結果(result_*/Fx・Z・H・V のテキスト出力、save_*/geomorph_fixation.dat)を読み、検定
(Check_fixation.py)と同じ量(判定区間の砂州・河岸・河道のセルの定着度 a、10 分から 30 分の砂州の Δz、30 分の
流速)を描く。理論の線は、乾いている間の a = 1 − exp(−t/T_fix) と、水没後の減衰 a_on exp(−(t − t_w)/T_dec)。
"""
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import NX, NY, DX, J1, J2, JB1, JB2, S, BAR, H_LOW, I_FIX, I_RAMP, I_END, I_DOWN, sd_of  # noqa: E402

TFIX = TDEC = 360.0                  # param の fix_tfix・fix_tdec = 0.1 h
DZ_ERO, DZRESET_WEAK = 0.005, 0.002  # Check_fixation.py の DZ_ERO と weak の dz_reset
Q_LOW, Q_HIGH = 0.1, 1.7             # param の inflow_val(0〜10 分、11 分から)
IC = 38                              # 配置図の横断の列(判定区間の中)
MID = slice(I_RAMP, I_END - 1)       # 判定区間の列 I_RAMP+1..I_END−1(0 始まりの添字)
BARR = slice(JB1 - 1, JB2)           # 砂州の行
CHAN = slice(J1 - 1, JB1 - 1)        # 常に湿った河道の行


def read_rec(f):
    n = struct.unpack('<i', f.read(4))[0]
    p = f.read(n)
    assert struct.unpack('<i', f.read(4))[0] == n
    return p


def read_rle(f):
    n, nrun = struct.unpack('<2q', read_rec(f))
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


def txt(tag, name, k):
    return np.loadtxt(os.path.join(HERE, 'result_%s' % tag, '%s%04d.txt' % (name, k)))


def fix_saved(tag):
    """save_<tag>/geomorph_fixation.dat の a(終了時)。"""
    with open(os.path.join(HERE, 'save_%s' % tag, 'geomorph_fixation.dat'), 'rb') as f:
        return read_rle(f).reshape(NY, NX)


def bar_dz(tag):
    """10 分(出力 1)から 30 分(出力 3)の地盤の変化(Check_fixation.py の項目 3・8 と同じ)。"""
    return txt(tag, 'Z', 3) - txt(tag, 'Z', 1)


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.0))
    gs = fig.add_gridspec(2, 3, height_ratios=[0.82, 1.0], width_ratios=[1.15, 1.0, 1.0], hspace=0.3, wspace=0.32)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[1, 2])

    # (a) 平面(北が上。行 j は y = NY − j .. NY − j + 1)
    L, W = NX * DX, NY * DX
    y_bar0, y_bar1 = (NY - JB2) * DX, (NY - JB1 + 1) * DX
    y_ch0, y_ch1 = (NY - J2) * DX, (NY - J1 + 1) * DX
    F.rect(a, 0, 0, L, W, F.HIGH)
    F.rect(a, 0, y_bar1, L, y_ch1 - y_bar1, F.WATER)
    F.rect(a, 0, y_bar0, L, y_bar1 - y_bar0, F.GROUND)
    for x0, x1 in ((0, I_FIX * DX), ((I_DOWN - 1) * DX, L)):
        F.rect(a, x0, 0, x1 - x0, W, 'none', ec=F.TEXT2, lw=0.6, zorder=3, hatch='////')
    F.rect(a, I_RAMP * DX, y_ch0, (I_END - 1 - I_RAMP) * DX, y_ch1 - y_ch0, 'none', ec=F.TEXT, lw=1.2, zorder=5,
           ls=(0, (4, 2)))
    a.plot([0, 0, L, L], [y_ch0, 0, 0, y_ch0], color=F.WALL, lw=2.4, zorder=4)
    a.plot([0, 0, L, L], [y_ch1, W, W, y_ch1], color=F.WALL, lw=2.4, zorder=4)
    a.plot([0, 0], [y_ch0, y_ch1], color=F.WALL, lw=2.4, zorder=4)
    a.plot([L, L], [y_ch0, y_ch1], color=F.WALL, lw=1.0, ls=(0, (2, 2)), zorder=4)
    F.arrow(a, (-4.2, (y_bar1 + y_ch1) / 2), (-0.3, (y_bar1 + y_ch1) / 2))
    F.label(a, -4.4, (y_bar1 + y_ch1) / 2, T('流入\n(行 6〜12)', 'inflow\n(rows 6–12)'), ha='right', va='center')
    F.arrow(a, (L + 0.3, (y_ch0 + y_ch1) / 2), (L + 4.2, (y_ch0 + y_ch1) / 2))
    F.label(a, L + 4.4, (y_ch0 + y_ch1) / 2, T('自由流出', 'free\noutflow'), ha='left', va='center')
    F.label(a, 15, (y_bar1 + y_ch1) / 2, T('河道(低水の水深 %.2f m)' % H_LOW, 'channel (low-water depth %.2f m)' % H_LOW),
            ha='center', va='center')
    F.label(a, 15, (y_bar0 + y_bar1) / 2, T('砂州(河床 +%.1f m。低水では乾く)' % BAR,
                                             'bar (bed +%.1f m; dry at low water)' % BAR), ha='center', va='center')
    F.label(a, (I_RAMP + I_END - 1) / 2 * DX, y_ch1 - 1.0, T('判定の区間(列 %d〜%d)' % (I_RAMP + 1, I_END - 1),
                                                            'judged reach (columns %d–%d)' % (I_RAMP + 1, I_END - 1)),
            ha='center', va='center')
    F.label(a, 2.5, y_ch0 - 1.3, T('非侵食', 'non-erodible'), ha='center', va='center', fontsize=7)
    F.label(a, (I_DOWN - 1 + NX) / 2 * DX, y_ch0 - 1.3, T('非侵食', 'non-erodible'), ha='center', va='center',
            fontsize=7)
    F.label(a, 30, W - 2.5, T('乾いた河岸(河床 +2 m)', 'dry bank (bed +2 m)'), ha='center', va='center')
    F.label(a, 30, 2.5, T('乾いた河岸(河床 +2 m)', 'dry bank (bed +2 m)'), ha='center', va='center')
    a.axvline(IC - 0.5, ymin=0.08, ymax=0.92, color=F.TEXT2, lw=0.8, ls=(0, (1, 2)))
    F.note(a, IC - 0.5 + 0.4, W - 0.9, T('(b) の横断', 'section (b)'), ha='left', va='center')
    F.dim(a, (0, -1.3), (L, -1.3), T('60 m(Δx = 1 m)', '60 m (Δx = 1 m)'))
    F.dim(a, (L + 1.4, y_bar0), (L + 1.4, y_bar1), '3 m', offset=(1.9, 0.0))
    a.set_xlim(-9.5, L + 9.0)
    a.set_ylim(-2.4, W + 0.4)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面(北が上。幅 10 m の水路、河床勾配 %.3f で西が高い。斜線は土層厚 0 の列)' % S,
                  '(a) Plan (north up; channel 10 m wide, bed slope %.3f, higher in the west; hatched: columns with '
                  'soil thickness 0)' % S))

    # (b) 横断(列 IC。北 → 南)。低水(初期)と出水の例(off の 20 分)
    js = np.arange(1, NY + 1)
    yc = (js - 0.5) * DX
    zrel = np.where((js >= J1) & (js <= J2), np.where((js >= JB1) & (js <= JB2), BAR, 0.0), 2.0)
    eta_low = np.where((js >= J1) & (js < JB1), H_LOW, 0.0) + zrel
    h2, z2 = txt('off', 'H', 2)[:, IC - 1], txt('off', 'Z', 2)[:, IC - 1]
    z0c = txt('off', 'Z', 0)[:, IC - 1]
    eta_fl = np.where(h2 > 0, z2 + h2, np.nan) - (z0c - zrel)       # 初期の河床基準の高さ
    F.section(b, yc, zrel, eta_low, zmin=-0.08)
    wet = np.isfinite(eta_fl)
    xs, es = F.steps(yc, np.where(wet, eta_fl, np.nan))
    b.plot(xs, es, color=F.WATER_LINE, lw=1.0, ls=(0, (4, 2)))
    F.note(b, 9.6, np.nanmax(eta_fl) + 0.02, T('出水の水面(off、20 分)', 'flood surface (off, 20 min)'),
           ha='center', va='bottom')
    F.note(b, 7.5, H_LOW + 0.05, T('低水の水面', 'low-water\nsurface'), ha='center', va='bottom')
    F.label(b, (JB1 + JB2) / 2 - 0.5, BAR + 0.04, T('砂州', 'bar'), ha='center', va='bottom')
    F.note(b, 2.5, 0.38, T('河岸\n(+2 m)', 'bank\n(+2 m)'), ha='center', va='center')
    F.note(b, 17.5, 0.38, T('河岸\n(+2 m)', 'bank\n(+2 m)'), ha='center', va='center')
    b.set_xlim(0, NY * DX)
    b.set_ylim(-0.08, 0.45)
    b.set_xlabel(T('北端からの距離 (m)', 'distance from the north edge (m)'))
    b.set_ylabel(T('河道の河床からの高さ (m)', 'height above the channel bed (m)'))
    b.set_title(T('(b) 横断(x = %.1f m)' % ((IC - 0.5) * DX), '(b) Cross-section (x = %.1f m)' % ((IC - 0.5) * DX)))

    # (c) 流入のハイドログラフと出力の時刻
    tq = np.array([0, 10, 11, 30])
    qq = np.array([Q_LOW, Q_LOW, Q_HIGH, Q_HIGH])
    c.axvspan(10, 30, color=F.WATER, alpha=0.35, lw=0)
    c.plot(tq, qq, color=F.SERIES[0], lw=1.6)
    for tm in (10, 20, 30):
        c.axvline(tm, color=F.TEXT2, lw=0.7, ls=(0, (1, 2)))
    F.note(c, 0.5, 1.05, T('低水: 砂州が乾き、\n定着が育つ', 'low water: the bar\nis dry and fixes'),
           ha='left', va='bottom')
    F.note(c, 29.5, 1.05, T('出水: 砂州が水没', 'flood: the bar\nis submerged'), ha='right', va='bottom')
    F.note(c, 10.4, 0.18, T('出力(10・20・30 分)', 'outputs (10, 20, 30 min)'), ha='left', va='bottom')
    F.note(c, 29.5, 1.78, T('浮遊砂の構成は 11 分から濃度 0.002', 'suspended-load runs: concentration\n0.002 from 11 min'),
           ha='right', va='bottom')
    c.set_xlim(0, 30)
    c.set_ylim(0, 2.2)
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    c.set_ylabel(T('流入の流量 (m³/s)', 'inflow discharge (m³/s)'))
    c.set_title(T('(c) 流入(0.1 → 1.7 m³/s)', '(c) Inflow (0.1 → 1.7 m³/s)'))
    F.grid(c)

    # (d) 土層厚の縦断と判定の区間
    ii = np.arange(1, NX + 1)
    sd = np.array([sd_of(i, J1) for i in ii])
    xs, ss = F.steps((ii - 0.5) * DX, sd)
    d.axvspan(I_RAMP * DX, (I_END - 1) * DX, color=F.WINDOW, lw=0)
    d.plot(xs, ss, color=F.GROUND_LINE, lw=1.4)
    F.note(d, (I_RAMP + I_END - 1) / 2 * DX, 11.0, T('判定の区間', 'judged reach'), ha='center', va='bottom')
    F.note(d, 59.5, 0.4, T('非侵食', 'non-erodible'), ha='right', va='bottom')
    F.note(d, 10.0, 7.0, T('ランプ', 'ramp'), ha='center', va='bottom')
    d.set_xlim(0, NX * DX)
    d.set_ylim(0, 13)
    d.set_xlabel('x (m)')
    d.set_ylabel(T('土層厚 (m)', 'soil thickness (m)'))
    d.set_title(T('(d) 土層厚(全行で同じ)', '(d) Soil thickness (same in all rows)'))
    F.grid(d)
    F.save(fig, 'setup.webp')


def result():
    fig = F.plt.figure(figsize=(11.0, 7.8))
    gs = fig.add_gridspec(2, 2, hspace=0.42, wspace=0.24)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])

    # (a) 定着度 a の時間変化(理論と出力)
    tt = np.linspace(0, 1800, 721)
    grow = 1 - np.exp(-tt / TFIX)
    a_on = fix_saved('on')[BARR, MID]
    am = a_on.mean()
    twm = -TFIX * math.log(1 - am)                     # 平均の a_on に対応する水没時刻
    tw = -TFIX * np.log(1 - a_on)
    a.axvspan(600, 1800, color=F.WATER, alpha=0.3, lw=0)
    a.plot(tt, grow, color=F.THEORY, lw=1.0, ls=(0, (5, 3)), label=T('乾いている間の理論 1 − exp(−t/T_fix)',
                                                                     'dry theory 1 − exp(−t/T_fix)'))
    a.plot(tt, np.where(tt < twm, grow, am), color=F.SERIES[0], lw=1.0, alpha=0.8)
    a.plot(tt, np.where(tt < twm, grow, am * np.exp(-(tt - twm) / TDEC)), color=F.SERIES[1], lw=1.0, alpha=0.8)
    tk = np.array([0, 600, 1200, 1800])
    series = (('on', BARR, F.SERIES[0], T('砂州(on。水没で凍結)', 'bar (on; frozen when wet)'), 'o'),
              ('decay', BARR, F.SERIES[1], T('砂州(decay。水没で減衰)', 'bar (decay; decays when wet)'), 's'),
              ('on', slice(J1 - 2, J1 - 1), F.SERIES[2], T('河岸(乾いたまま)', 'bank (dry)'), '^'),
              ('on', CHAN, F.SERIES[3], T('河道(常に湿る)', 'channel (wet)'), 'D'))
    for tag, rows, col, name, mk in series:
        vals = [txt(tag, 'Fx', k)[rows, MID] for k in range(4)]
        mean = np.array([v.mean() for v in vals])
        lo = np.maximum(mean - np.array([v.min() for v in vals]), 0.0)
        hi = np.maximum(np.array([v.max() for v in vals]) - mean, 0.0)
        a.errorbar(tk, mean, yerr=[lo, hi], color=col, marker=mk, ms=6, mec='white', mew=0.8, ls='none', capsize=2,
                   lw=1.0, label=name, zorder=5)
    F.note(a, 1790, 0.78, T('出水(砂州は %.0f〜%.0f s に水没)' % (tw.min(), tw.max()),
                            'flood (bar submerged at %.0f–%.0f s)' % (tw.min(), tw.max())), ha='right', va='top')
    F.note(a, 1790, 0.55, T('細い線: 平均の a_on の理論\n(水没後は凍結・exp(−(t − t_w)/T_dec))',
                            'thin lines: theory for the mean a_on\n(after submersion: frozen, exp(−(t − t_w)/T_dec))'),
           ha='right', va='center')
    a.set_xlim(0, 1800)
    a.set_ylim(-0.05, 1.12)
    a.set_xlabel(T('時刻 (s)', 'time (s)'))
    a.set_ylabel(T('定着度 a', 'degree of fixation a'))
    a.set_title(T('(a) 判定区間の定着度(点: 出力の平均と範囲)', '(a) Fixation in the judged reach (points: mean and range)'))
    a.legend(loc='upper left', fontsize=7, ncol=1)
    F.grid(a)

    # (b) 砂州の 72 セルの Δz(10 → 30 分)
    tags = ('off', 'on', 'weak', 'susp_off', 'susp_on', 'susp_on2', 'susp_on3')
    a_w = fix_saved('weak')[BARR, MID].ravel()
    rng = np.random.default_rng(1)
    b.axhline(0, color=F.TEXT2, lw=0.8)
    b.axhline(-DZ_ERO * 1000, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)))
    for k, tag in enumerate(tags):
        v = bar_dz(tag)[BARR, MID].ravel() * 1000
        xj = k + rng.uniform(-0.22, 0.22, v.size)
        if tag == 'weak':
            keep = a_w > 0
            b.plot(xj[keep], v[keep], 'o', ms=3.2, color=F.SERIES[0], alpha=0.75, mew=0)
            b.plot(xj[~keep], v[~keep], 'o', ms=3.6, mfc='white', mec=F.SERIES[0], mew=0.9,
                   label=T('weak で a = 0 に戻ったセル', 'weak: cells reset to a = 0'))
        else:
            b.plot(xj, v, 'o', ms=3.2, color=F.SERIES[0], alpha=0.75, mew=0,
                   label=T('セル(72)', 'cells (72)') if k == 0 else None)
        b.plot([k - 0.3, k + 0.3], [v.mean()] * 2, color=F.TEXT, lw=1.8, label=T('平均', 'mean') if k == 0 else None)
        F.note(b, k, 214, '%+.1f' % v.mean(), ha='center', va='top', color=F.TEXT, fontsize=7.5)
    F.note(b, 2.0, 192, T('判定 3:\non は全セル ≥ 0、\noff は 10 セル以上が\n破線(−5 mm)より下',
                          'criterion 3:\non ≥ 0 in all cells;\nat least 10 cells of off below\nthe dashed line (−5 mm)'),
           ha='center', va='top', fontsize=7)
    b.set_xticks(range(len(tags)))
    b.set_xticklabels([t.replace('susp_', 'susp_\n') for t in tags], fontsize=8)   # 7 つの名前が横に触れない
    b.set_xlim(-0.6, len(tags) - 0.4)
    b.set_ylim(-75, 220)
    b.set_ylabel(T('砂州の Δz(10 → 30 分, mm)', 'Δz of the bar (10 → 30 min, mm)'))
    b.set_title(T('(b) 砂州の地盤の変化(上の数字は平均 mm)', '(b) Change of the bar (numbers: mean in mm)'))
    b.legend(loc='lower right', fontsize=7)
    F.grid(b, axis='y')

    # (c) 30 分の行ごとの流速(判定区間の平均)
    rows = np.arange(J1, J2 + 1)
    c.axvspan(JB1 - 0.5, JB2 + 0.5, color=F.GROUND, alpha=0.6, lw=0)
    for k, tag in enumerate(('off', 'on', 'rough')):
        v = txt(tag, 'V', 3)[J1 - 1:J2, MID].mean(axis=1)
        c.plot(rows, v, color=F.SERIES[k], marker='o', ms=4, lw=1.3, label=tag)
    vb_on = txt('on', 'V', 3)[BARR, MID].mean()
    vb_rough = txt('rough', 'V', 3)[BARR, MID].mean()
    F.note(c, JB1 + 1, 1.02, T('砂州', 'bar'), ha='center', va='bottom')
    F.note(c, J1 - 0.3, 0.06, T('判定 7: 砂州の V は rough/on = %.3f/%.3f = %.3f(< 0.7)'
                                % (vb_rough, vb_on, vb_rough / vb_on),
                                'criterion 7: bar V rough/on = %.3f/%.3f = %.3f (< 0.7)'
                                % (vb_rough, vb_on, vb_rough / vb_on)), ha='left', va='bottom')
    c.set_xticks(rows)
    c.set_xlim(J1 - 0.5, J2 + 0.5)
    c.set_ylim(0, 1.12)
    c.set_xlabel(T('行(6 = 北の河岸の隣、15 = 南の河岸の隣)', 'row (6 = next to the north bank, 15 = next to the south bank)'))
    c.set_ylabel(T('流速 V (m/s)', 'speed V (m/s)'))
    c.set_title(T('(c) 30 分の流速(判定区間の行の平均)', '(c) Speed at 30 min (row means over the judged reach)'))
    c.legend(loc='upper left', fontsize=7.5)
    F.grid(c)

    # (d) 行ごとの Δz(判定区間の平均)
    d.axvspan(JB1 - 0.5, JB2 + 0.5, color=F.GROUND, alpha=0.6, lw=0)
    d.axhline(0, color=F.TEXT2, lw=0.8)
    for k, tag in enumerate(('off', 'on', 'weak', 'susp_on')):
        v = bar_dz(tag)[J1 - 1:J2, MID].mean(axis=1) * 1000
        d.plot(rows, v, color=F.SERIES[k], marker='o', ms=4, lw=1.3, label=tag)
    F.note(d, JB1 + 1, 160, T('砂州', 'bar'), ha='center', va='bottom')
    d.set_xticks(rows)
    d.set_xlim(J1 - 0.5, J2 + 0.5)
    d.set_ylim(-215, 185)
    d.set_xlabel(T('行', 'row'))
    d.set_ylabel(T('Δz(10 → 30 分, mm)', 'Δz (10 → 30 min, mm)'))
    d.set_title(T('(d) 行ごとの地盤の変化(判定区間の平均)', '(d) Change of the ground by row (mean over the reach)'))
    d.legend(loc='lower left', fontsize=7.5)
    F.grid(d)
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
