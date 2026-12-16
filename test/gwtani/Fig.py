#!/usr/bin/env python3
"""test/gwtani の図: 谷(Tani)型のシナリオ(急勾配・薄い土層の斜面の地下水)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/gwtani.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(data_gwtani/ の z_*.txt・sd_*.txt・h_init.txt。make_data.py が書く)と
param_l2only.txt の層2の厚さから描く。結果図は ./Run.sh の結果(result_*/ の Hg*.bil・Hg2*.bil)を
Check_gwtani.py の関数(analyse・vertical_cells・frames・read_bil)で読み、検定と同じ量・範囲・
しきい値で描く。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
os.chdir(HERE)                      # Check_gwtani.py は data_gwtani/・result_*/ を相対パスで読む
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_gwtani as C  # noqa: E402

NY, DY, SB, SY, R, DT = C.NY, C.DY, C.SB, C.SY, C.R, C.DT
CONF = (  # (構成, 地形, 色, 記号, ラベル)
    ('uni_thin', 'uni_thin', F.SERIES[0], 'o', T('1: 一様に薄い 0.38 m', '1: uniformly thin 0.38 m')),
    ('uni_thick', 'uni_thick', F.SERIES[1], 's', T('2: 一様に厚い 2.0 m', '2: uniformly thick 2.0 m')),
    ('thin_toe', 'thin_toe', F.SERIES[2], '^', T('3: 下端へ薄く 3.0 → 0.3 m', '3: thinning downslope 3.0 → 0.3 m')),
    ('thin_toe_k2', 'thin_toe', F.SERIES[3], 'v', T('4: 構成 3 で K を半分', '4: case 3 with K halved')),
)
L2 = ('l2only', F.SERIES[4], 'D', T('5: 層2だけの側方流(2.0 m 一様)', '5: layer-2 lateral flow only (2.0 m uniform)'))


def param_value(fn, key):
    """param ファイルから key = 値 の最初の数値を読む。"""
    with open(os.path.join(HERE, fn)) as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*([-+0-9.eE]+)' % key, line)
            if m:
                return float(m.group(1))
    raise KeyError(key)


def column(fn):
    return np.loadtxt(os.path.join(HERE, 'data_gwtani', fn))


def setup():
    sd = {g: column('sd_%s.txt' % g) for g in ('uni_thin', 'uni_thick', 'thin_toe')}
    z = column('z_thin_toe.txt')
    h0 = column('h_init.txt')[-1]                 # 渓流のセルの初期水深
    d_drain = sd['thin_toe'][-1]                  # 渓流のセルの土層厚
    d2 = param_value('param_l2only.txt', 'gw2_depth')
    s = (np.arange(NY + 1) + 0.5) * DY            # セル中心の分水界からの距離(41 行目は渓流)
    se = np.arange(NY + 2) * DY                   # セルの境

    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1.0], width_ratios=[1.0, 1.05], hspace=0.42, wspace=0.12)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])

    # (a) 縦断: 基盤の面からの高さで描く(基盤は勾配 0.5 の平面。土層厚が見えるよう基盤を水平に直す)
    ymin = -3.6
    F.rect(a, 0, ymin, NY * DY, -ymin, F.HIGH, zorder=0)
    F.rect(a, 0, -d2, NY * DY, d2, F.HIGH, ec=F.GROUND_LINE, lw=0.0, hatch='////', zorder=0.5, alpha=0.0)
    a.fill_between([0, NY * DY], -d2, 0, facecolor='none', edgecolor=F.GROUND_LINE, hatch='////', lw=0, zorder=0.6)
    xs, ys = F.steps(s[:NY], sd['thin_toe'][:NY])
    a.fill_between(xs, 0, ys, color=F.GROUND, lw=0, zorder=1)
    for key, col, ls, lab in (('thin_toe', F.SERIES[2], '-', T('構成 3・4・R0〜R2: 3.0 → 0.3 m', 'cases 3, 4, R0–R2: 3.0 → 0.3 m')),
                              ('uni_thick', F.SERIES[1], '-', T('構成 2・5: 一様 2.0 m', 'cases 2, 5: uniform 2.0 m')),
                              ('uni_thin', F.SERIES[0], '-', T('構成 1: 一様 0.38 m', 'case 1: uniform 0.38 m'))):
        xs, ys = F.steps(s[:NY], sd[key][:NY])
        a.plot(xs, ys, color=col, lw=1.6, ls=ls, label=lab, zorder=4)
    a.plot([0, NY * DY], [0, 0], color=F.GROUND_LINE, lw=1.0, zorder=3)
    # 渓流のセル(地表 = 基盤面の延長、土層 2 m を最初のステップで満たす)
    F.rect(a, NY * DY, -d_drain, DY, d_drain, F.WATER, ec=F.GROUND_LINE, lw=0.8, zorder=2)
    F.rect(a, NY * DY, ymin, DY, -d_drain - ymin, F.HIGH, zorder=2)
    F.rect(a, NY * DY, 0, DY, h0 - d_drain * SY, F.WATER, zorder=2)
    a.plot([NY * DY, (NY + 1) * DY], [h0 - d_drain * SY] * 2, color=F.WATER_LINE, lw=1.2, zorder=4)
    # 境界・雨・流れ
    a.plot([0, 0], [ymin, 3.45], color=F.WALL, lw=2.4, zorder=5)
    F.label(a, 1.5, 3.62, T('分水界(北端): 側方流の無流束', 'divide (north end): no lateral flux'), ha='left', va='bottom')
    for x0 in np.arange(12.5, 190, 15.0):
        F.arrow(a, (x0, 5.35), (x0, 4.8), color=F.FLOW, lw=1.0)
    F.label(a, 100, 5.45, T('一定の雨 r = 10 mm/h を 66.7 h(飽和するまで全量浸透)',
                            'constant rain r = 10 mm/h for 66.7 h (all of it infiltrates until saturation)'),
            ha='center', va='bottom')
    F.arrow(a, (40, 1.0), (100, 1.0), color=F.FLOW, lw=1.4)
    F.label(a, 70, 1.1, T('地下水の側方流(土層の底 = 基盤の上)', 'lateral groundwater flow (on the bedrock)'),
            ha='center', va='bottom', fontsize=7.5)
    F.arrow(a, ((NY + 1) * DY + 1, 0.05), ((NY + 1) * DY + 13, 0.05), color=F.FLOW, lw=1.4)
    F.label(a, (NY + 1) * DY + 14, 0.25, T('南辺: 地表水の\n自由流出', 'south edge:\nfree surface\noutflow'),
            ha='right', va='bottom', fontsize=7.5)
    F.label(a, NY * DY + DY / 2, -2.75, T('渓流のセル 41\n土層 2 m を初期水深\n0.5 m で満たす',
                                          'stream cell 41\n2 m soil filled by\n0.5 m initial depth'),
            ha='right', va='center', fontsize=7.5)
    F.label(a, 100, -1.5, T('層2(構成 5・R0〜R2): 基盤の面から %.0f m 下まで' % d2,
                            'layer 2 (cases 5, R0–R2): down to %.0f m below the bedrock plane' % d2),
            ha='center', va='center')
    F.label(a, 100, -3.32, T('基盤(構成 1〜4 は不透水の底)', 'bedrock (impermeable bottom in cases 1–4)'),
            ha='center', va='center', fontsize=7.5)
    F.dim(a, (4.0, 0.0), (4.0, 3.0), T('3.0 m', '3.0 m'), offset=(5.0, 0.6))
    a.set_xlim(-6, (NY + 1) * DY + 16)
    a.set_ylim(ymin, 6.2)
    a.set_xlabel(T('分水界からの距離 s (m)  ― セル i = 1〜40 が斜面(Δ = 5 m)、41 が渓流',
                   'distance from the divide s (m)  ― cells i = 1–40 form the slope (Δ = 5 m), 41 is the stream'))
    a.set_ylabel(T('基盤の面からの高さ (m)', 'height above the bedrock plane (m)'))
    a.set_yticks([-3, -2, -1, 0, 1, 2, 3])
    a.legend(loc='lower center', bbox_to_anchor=(0.6, 0.69), ncol=3, title=T('地表(土層厚 s_d)', 'ground surface (soil depth s_d)'),
             title_fontsize=8)
    a.set_title(T('(a) 縦断(基盤の面を水平に直し、土層の厚さを引き伸ばして描く)',
                  '(a) Long section (the bedrock plane is drawn level and the soil depth is stretched)'))
    top = a.secondary_xaxis('top', functions=(lambda x: x / DY + 0.5, lambda i: (i - 0.5) * DY))
    top.set_xticks([1, 10, 20, 30, 40])
    top.tick_params(labelsize=7.5)
    top.set_xlabel(T('セル i', 'cell i'), fontsize=8, labelpad=2)

    # (b) 実際の縮尺: 基盤の勾配 0.5 で 200 m に 100 m 下がる(構成 3 の土層)
    zb = z - sd['thin_toe']
    xs, zs = F.steps(s, z)
    xb, zbs = F.steps(s, zb)
    b.fill_between(xb, 0, zbs, color=F.HIGH, lw=0, zorder=1)
    b.fill_between(xs, zbs, zs, color=F.GROUND_LINE, lw=0, zorder=2)
    b.plot(xb, zbs, color=F.GROUND_LINE, lw=0.8, zorder=3)
    F.rect(b, NY * DY, z[-1] - 0.0, DY, 2.5, F.WATER, zorder=4)
    for x0 in (20, 60, 100, 140, 180):
        zt = np.interp(x0, s, z)
        F.arrow(b, (x0, zt + 22), (x0, zt + 8), color=F.FLOW, lw=1.0)
    F.dim(b, (0, 6), (NY * DY, 6), '200 m')
    zb_top = zb[0] + SB * s[0]                     # 分水界(s = 0)の基盤の標高
    F.dim(b, (NY * DY + 14, zb_top), (NY * DY + 14, zb_top - SB * NY * DY), '%.0f m' % (SB * NY * DY))
    F.note(b, 100, 100, T('基盤の勾配 S_b = 0.5\n(土層は 0.3〜3.0 m で\nこの縮尺ではほぼ線)',
                        'bedrock gradient S_b = 0.5\n(the 0.3–3.0 m soil is\nalmost a line\nat this scale)'),
           ha='left', va='bottom')
    F.note(b, NY * DY + 7, 7, T('渓流', 'stream'), ha='left', va='center')
    b.set_xlim(-5, NY * DY + 26)
    b.set_ylim(0, 150)
    b.set_aspect('equal')
    b.set_xlabel('s (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 実際の縮尺の斜面(構成 3)', '(b) The slope at true scale (case 3)'))

    # (c) 平面: 幅 1 セルの帯の ENC のエッジ(上が北 = 分水界の側)
    for r in range(3):
        F.rect(c, 1, r, 1, 1, F.GROUND, ec='white', lw=1.2)
        for q in (0, 2):
            F.rect(c, q, r, 1, 1, 'white', ec=F.GRID, lw=0.8, hatch='xx')
    F.links(c, 1.5, 1.5, d=1.0, blocked={'E', 'W', 'NE', 'NW', 'SE', 'SW'})
    for q in (0.5, 2.5):
        F.label(c, q, 0.6, T('領\n域\n外', 'outside'), ha='center', va='center', rotation=T(0, 90), fontsize=7.5,
                linespacing=1.0)
    F.label(c, 1.5, 3.12, T('斜面の帯', 'slope strip'), ha='center', va='bottom')
    F.arrow(c, (1.5, -0.15), (1.5, -0.75), color=F.FLOW, lw=1.2)
    F.note(c, 1.62, -0.5, T('下流(南)', 'downslope (south)'), ha='left', va='center')
    F.note(c, 3.35, 2.95,
           T('斜面は幅 1 セルの南北の帯(1 × 40 セル\n+ 渓流 1 セル)。斜めと東西のエッジは\n'
             '領域の外へ向かうので塞がれる。\n\n'
             '振り替え(f_gw_opening = 1、既定)は\n塞がれた斜めの通過幅を軸のエッジへ返す:\n'
             '軸の通過幅 (1 − d)Δ = 0.67Δ → Δ\n(d = gw_diagratio = 1/3)。\n\n'
             '構成 5 は、この振り替えが層2だけの\n側方流にも効くことを確かめる。',
             'The slope is a north–south strip one cell\nwide (1 × 40 cells + 1 stream cell). The\n'
             'diagonal and east–west edges point out of\nthe domain and are blocked.\n\n'
             'The transfer (f_gw_opening = 1, default)\ngives the blocked diagonal width back to\n'
             'the axis edge: axis width\n(1 − d)Δ = 0.67Δ → Δ (d = gw_diagratio = 1/3).\n\n'
             'Case 5 checks that the transfer also\napplies to layer-2-only lateral flow.'),
           ha='left', va='top', color=F.TEXT)
    c.set_xlim(-0.1, 8.6)
    c.set_ylim(-0.9, 3.5)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(c) 平面: 1 つのセルの 8 方向のエッジ(上が北)', '(c) Plan: the 8 edges of one cell (north up)'))
    F.save(fig, 'setup.webp')


def tsat_all(case, geom):
    """Check_gwtani.analyse の飽和の時刻(セル i → s)・判定するセル・定常の状態。"""
    sd, cap, g, data, sat, tsat = C.analyse(case, 'result_' + case)
    pred = [i for i in range(1, NY) if g * i * DY >= sd[i - 1]]
    vc = C.vertical_cells(sd, g, pred)
    return sd, cap, g, data, sat, tsat, pred, vc


def result():
    fig, axs = F.figure(2, 2, width=11.0, height=8.0)
    a, b, c, d = axs[0, 0], axs[0, 1], axs[1, 0], axs[1, 1]
    cells = np.arange(1, NY + 1)
    res = {case: tsat_all(case, geom) for case, geom, *_ in CONF}
    off = {'uni_thin': -0.2, 'uni_thick': -0.1, 'thin_toe': 0.0, 'thin_toe_k2': 0.2, 'l2only': 0.1}

    # (a) 飽和の時刻と鉛直到達時間 T_v = s_d s_y / r
    for key, ls, lab in (('uni_thin', '-', T('T_v = s_d·s_y/r(構成 1)', 'T_v = s_d·s_y/r (case 1)')),
                         ('thin_toe', (0, (4, 2)), T('T_v(構成 3・4)', 'T_v (cases 3, 4)'))):
        cap = np.array(res[key][1])
        a.plot(cells, cap / R / 3600.0, color=F.THEORY, lw=1.0, ls=ls, label=lab, zorder=2)
    for case, geom, col, mk, lab in CONF:
        sd, cap, g, data, sat, tsat, pred, vc = res[case]
        if not tsat:
            continue
        ii = sorted(i for i in tsat if i <= NY)
        judged = [i for i in ii if i in vc]
        other = [i for i in ii if i not in vc]
        a.plot(judged, [tsat[i] / 3600.0 for i in judged], ls='none', marker=mk, ms=5.5, color=col,
               mec='white', mew=0.6, label=lab, zorder=4)
        a.plot(other, [tsat[i] / 3600.0 for i in other], ls='none', marker=mk, ms=5.5, mfc='white', mec=col,
               mew=1.0, zorder=4)
    F.note(a, 12.6, 0.8, T('塗り: 判定するセル(t_ss ≥ 1.4 T_v、セル 38 まで)\n白抜き: 判定しないセル\n'
                            '構成 2 はどのセルも飽和しない',
                            'filled: judged cells (t_ss ≥ 1.4 T_v, up to cell 38)\nopen: not judged\n'
                            'case 2 never saturates'), ha='left', va='bottom')
    a.set_xlim(12, 41)
    a.set_ylim(0, 36)
    a.set_xlabel(T('セル i(分水界から数える。Δ = 5 m)', 'cell i (counted from the divide, Δ = 5 m)'))
    a.set_ylabel(T('飽和の時刻 (h)', 'time of saturation (h)'))
    a.set_title(T('(a) 飽和の時刻と鉛直到達時間', '(a) Time of saturation and vertical arrival time'))
    a.legend(loc='lower left', bbox_to_anchor=(0.0, 0.30), ncol=1)
    F.grid(a)

    # (b) 判定の値: t_sat / T_v − 1(許容 ±3 %)
    F.band(b, -3.0, 3.0, label=T('許容 ±3 %(項目 2)', 'tolerance ±3 % (item 2)'))
    b.axhline(0.0, color=F.THEORY, lw=0.8)
    ytop = 15.0
    for case, geom, col, mk, lab in CONF:
        sd, cap, g, data, sat, tsat, pred, vc = res[case]
        if not tsat:
            continue
        for i in sorted(tsat):
            rel = (tsat[i] / (cap[i - 1] / R) - 1.0) * 100.0
            x = i + off[case]
            filled = i in vc
            if rel > ytop:
                b.plot([x], [ytop - 0.45], ls='none', marker='^', ms=6, mfc='white', mec=col, mew=1.0, zorder=4)
                F.note(b, x - 0.35, ytop - 0.45, '%+.0f %%' % rel, ha='right', va='center', fontsize=7)
                continue
            b.plot([x], [rel], ls='none', marker=mk, ms=5.5, color=col if filled else 'white', mec='white' if filled else col,
                   mew=0.6 if filled else 1.0, zorder=4)
    for case, geom, col, mk, lab in CONF:
        if case != 'uni_thick':
            b.plot([], [], ls='none', marker=mk, ms=5.5, color=col, mec='white', label=lab)
    F.note(b, 40.6, 6.0, T('セル 39・40: 渓流に接し\n判定しない', 'cells 39, 40: next to\nthe stream, not judged'),
           ha='right', va='center')
    F.note(b, 16.8, 13.2, T('飽和域の上端に近いセルは\n分水界から伝わる変化が先に届き\n飽和が遅れる(判定しない)',
                           'cells near the top of the saturated zone\nare reached first by the change from\n'
                           'the divide and saturate late (not judged)'), ha='left', va='top')
    b.set_xlim(12, 41)
    b.set_ylim(-6, ytop)
    b.set_xlabel(T('セル i', 'cell i'))
    b.set_ylabel(T('t_sat / T_v − 1 (%)', 't_sat / T_v − 1 (%)'))
    b.set_title(T('(b) 飽和の時刻の T_v からのずれ', '(b) Deviation of the saturation time from T_v'))
    b.legend(loc='lower left')
    F.grid(b)

    # (c) 定常(最後の出力)の飽和帯厚と予測 h = g i Δ・土層厚
    gk = {}
    for case, geom, col, mk, lab in CONF:
        sd, cap, g, data, sat, tsat, pred, vc = res[case]
        gk[case] = g
        hg = np.array(data[-1][1][:NY])
        c.plot(cells[:NY - 1], hg[:NY - 1] / SY, ls='none', marker=mk, ms=4.5, color=col, mec='white', mew=0.5,
               label=lab, zorder=4)
        c.plot([NY], [hg[NY - 1] / SY], ls='none', marker=mk, ms=4.5, mfc='white', mec=col, mew=1.0, zorder=4)
    c.plot(cells, gk['uni_thin'] * cells * DY, color=F.THEORY, lw=1.0, label=T('予測 h = g i Δ(K)', 'prediction h = g i Δ (K)'))
    c.plot(cells, gk['thin_toe_k2'] * cells * DY, color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
           label=T('予測 h = g i Δ(K/2)', 'prediction h = g i Δ (K/2)'))
    for key, lab in (('uni_thin', T('土層厚 s_d', 'soil depth s_d')), ('thin_toe', None)):
        xs, ys = F.steps(cells, res[key][0])
        c.plot(xs, ys, color=F.GROUND_LINE, lw=1.0, ls=(0, (1, 1.5)), label=lab, zorder=1)
    F.note(c, 39.0, 0.06, T('セル 40(白抜き): 渓流へ抜ける浸出面。比べない', 'cell 40 (open): seepage face to the stream, not compared'),
           ha='right', va='bottom', fontsize=7.5)
    c.set_xlim(0, 41)
    c.set_ylim(0, 3.9)
    c.set_xlabel(T('セル i', 'cell i'))
    c.set_ylabel(T('飽和帯厚 h = h_g / s_y (m)', 'saturated thickness h = h_g / s_y (m)'))
    c.set_title(T('(c) 定常(66.7 h)の飽和帯厚', '(c) Saturated thickness at steady state (66.7 h)'))
    c.legend(loc='upper right', ncol=2)
    F.grid(c)

    # (d) 判定の値: h_g / (s_y g i Δ) − 1(許容 ±1.5e-3)と、出力の時点の差 −r dt / (s_y g i Δ)
    lim = 3.0
    F.band(d, -1.5, 1.5, label=T('許容 ±1.5e-3(項目 3・5)', 'tolerance ±1.5e-3 (items 3, 5)'))
    d.axhline(0.0, color=F.GRID, lw=0.8)
    ii = np.linspace(1, 39, 400)
    d.plot(ii, -R * DT / (SY * gk['uni_thin'] * ii * DY) * 1e3, color=F.THEORY, lw=1.0,
           label=T('−r·dt / (s_y g i Δ)(K)', '−r·dt / (s_y g i Δ) (K)'))
    d.plot(ii, -R * DT / (SY * gk['thin_toe_k2'] * ii * DY) * 1e3, color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
           label=T('−r·dt / (s_y g i Δ)(K/2)', '−r·dt / (s_y g i Δ) (K/2)'))

    def devplot(case, hg, sy, g, i_hi, i_sat, col, mk, lab):
        for i in range(1, i_sat):              # 予測で飽和しないセルだけ(飽和したセルに h = g i Δ は当てはまらない)
            v = (hg[i - 1] / (sy * g * i * DY) - 1.0) * 1e3
            x = i + off[case]
            filled = i <= i_hi
            if abs(v) > lim:
                d.plot([x], [math.copysign(lim - 0.12, v)], ls='none', marker='^' if v > 0 else 'v', ms=5,
                       mfc='white', mec=col, mew=0.9, zorder=4)
                continue
            d.plot([x], [v], ls='none', marker=mk, ms=4.5, color=col if filled else 'white',
                   mec='white' if filled else col, mew=0.5 if filled else 0.9, zorder=4)
        d.plot([], [], ls='none', marker=mk, ms=4.5, color=col, mec='white', label=lab)

    for case, geom, col, mk, lab in CONF:
        sd, cap, g, data, sat, tsat, pred, vc = res[case]
        i_hi = min((pred[0] - 4) if pred else NY, NY - 7)
        devplot(case, data[-1][1], SY, g, i_hi, pred[0] if pred else NY, col, mk, lab)
    sy2, k2 = param_value('param_l2only.txt', 'gw2_sy'), param_value('param_l2only.txt', 'gw2_ksh_mmh') / 1000.0 / 3600.0
    g2 = (SB - math.sqrt(SB * SB - 4.0 * R / k2)) / 2.0
    l2 = [(t, C.read_bil(os.path.join('result_l2only', 'Hg2%04d.bil' % k))) for k, t in C.frames('result_l2only') if 0 < k < 9000]
    devplot('l2only', l2[-1][1], sy2, g2, NY - 7, NY, L2[1], L2[2], L2[3])
    d.plot([], [], ls='none', marker='v', ms=5, mfc='white', mec=F.TEXT2, mew=0.9,
           label=T('白抜き・▲▼: 判定しないセル(▲▼ は軸の外)', 'open, ▲▼: cells not judged (▲▼ off scale)'))
    d.set_xlim(0, 40)
    d.set_ylim(-lim, lim)
    d.set_xlabel(T('セル i(塗り: 判定する範囲。飽和域の上端の 4 セル上・セル 33 まで)',
                   'cell i (filled: judged range, 4 cells above the saturated zone and up to cell 33)'))
    d.set_ylabel(T('h_g / (s_y g i Δ) − 1  (×10⁻³)', 'h_g / (s_y g i Δ) − 1  (×10⁻³)'))
    d.set_title(T('(d) 定常の地下貯留の予測からのずれ', '(d) Deviation of the steady storage from the prediction'))
    d.legend(loc='upper left', ncol=2, fontsize=7)
    F.grid(d)
    fig.tight_layout()
    F.save(fig, 'gwtani.webp')


if __name__ == '__main__':
    setup()
    result()
