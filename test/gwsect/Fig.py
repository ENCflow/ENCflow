#!/usr/bin/env python3
"""test/gwsect の図: 断面形 σ のセルでの地表と地下・水源の水の受け渡し。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(data_gwsect/ の z.txt・rw.txt・width.txt・outfall.txt)と param*.txt の値から描く。
結果図は ./Run.sh の結果(result/・result_nowidth/・result_gwc/・result_snow/・result_evap/・
result_evap_nowidth/ の Log.txt・wq.csv・evap.csv・H*.bil・C*.bil・Z0000.bil)を読み、判定の値は
Check_gwsect.py と同じ式で計算する(Log.txt・evap.csv の読み方は Check_gwsect.py の関数を使う)。
"""
import csv
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_gwsect as C  # noqa: E402

NX, NY = C.NX, C.NY
DX = 10.0
AREA = NX * NY * DX * DX                 # 有効セルの総面積 (m2)。Run.sh の AREA と同じ
PET = 48.0                               # param_evap*.txt の evap0 (mm/day)。Run.sh の PET と同じ


def param_value(fn, key):
    with open(os.path.join(HERE, fn)) as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*([-+0-9.eE]+)' % key, line)
            if m:
                return float(m.group(1))
    raise KeyError(key)


MS = param_value('param.txt', 'p_sect_m')        # 断面の形状指数 m
DS = param_value('param.txt', 'depth_rw')        # 遷移深さ D = 掘り込み深さ (m)
RUNS = (  # (結果, 判定の分布番号, 色, ラベル)
    ('result', 6, F.SERIES[0], T('σ + 河道幅(param.txt)', 'σ + width (param.txt)')),
    ('result_nowidth', 6, F.SERIES[1], T('σ のみ(param_nowidth)', 'σ only (param_nowidth)')),
    ('result_gwc', 4, F.SERIES[2], T('管路層(param_gwc)', 'conduit layer (param_gwc)')),
    ('result_snow', 6, F.SERIES[3], T('融雪(param_snow)', 'snowmelt (param_snow)')),
)


def grid(fn):
    return np.loadtxt(os.path.join(HERE, 'data_gwsect', fn))


def log_table(d):
    """Log.txt の (時刻 h, S_surf, S_grnd, S_total)。"""
    out = []
    for line in open(os.path.join(HERE, d, 'Log.txt')):
        p = line.split()
        if len(p) < 5 or ':' not in p[0] or not p[0][0].isdigit():
            continue
        hh, mm, ss = p[0].split(':')
        out.append((float(hh) + float(mm) / 60 + float(ss) / 3600, float(p[2]), float(p[3]), float(p[4])))
    return np.array(out)


def wq_last(d):
    rows = list(csv.reader(open(os.path.join(HERE, d, 'wq.csv'))))
    return dict(zip(rows[0], (float(x) for x in rows[-1]))), rows


def bil(d, name, k):
    return np.fromfile(os.path.join(HERE, d, '%s%04d.bil' % (name, k)), '<f4').reshape(NY, NX)


def sect_v(h, m=MS, d=DS):
    """矩形換算水深 v_h(h)(channel_models.md §3 の式)。"""
    h = np.asarray(h, dtype=float)
    return np.where(h < d, d / (m + 1) * (np.minimum(h, d) / d) ** (m + 1), h - m / (m + 1) * d)


def sect_h(v, m=MS, d=DS):
    """v_h の逆変換(水位としての水深 h)。"""
    v = np.asarray(v, dtype=float)
    vd = d / (m + 1)
    return np.where(v < vd, d * ((m + 1) * np.minimum(v, vd) / d) ** (1 / (m + 1)), v + m / (m + 1) * d)


def setup():
    z = grid('z.txt')
    rw = grid('rw.txt')
    wd = grid('width.txt')
    of = grid('outfall.txt')
    jc = int(np.argmax(rw[0])) + 1                # 河道の列(1 始まり)
    wch = wd[0, jc - 1]                           # 河道幅 (m)
    sd0 = param_value('param.txt', 'sd0')
    oj, oi = np.argwhere(of > 0)[0]
    oca = of[oj, oi]

    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1.0], width_ratios=[1.0, 1.15], hspace=0.3, wspace=0.18)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])

    # (a) 平面: 地盤高と河道の列、河道幅の帯、吐口(上が北 = ファイルの 1 行目)
    zmax = z.max()
    for j in range(NY):
        for i in range(NX):
            x0, y0 = i * DX, (NY - 1 - j) * DX
            tone = 0.15 + 0.85 * z[j, i] / zmax
            col = np.array(F.matplotlib.colors.to_rgb(F.GROUND)) * (1 - tone) + np.array(F.matplotlib.colors.to_rgb(F.HIGH)) * tone
            F.rect(a, x0, y0, DX, DX, col, ec='white', lw=0.6)
            if rw[j, i] > 0:
                F.rect(a, x0, y0, DX, DX, 'white', ec='white', lw=0.6, zorder=1.5)
                ylo = y0 if (j + 1 < NY and rw[j + 1, i] > 0) else y0 + DX / 2
                yhi = y0 + DX if (j - 1 >= 0 and rw[j - 1, i] > 0) else y0 + DX / 2
                F.rect(a, x0 + (DX - wd[j, i]) / 2, ylo, wd[j, i], yhi - ylo, F.WATER, zorder=2)
    for i in range(NX):
        F.note(a, i * DX + DX / 2, NY * DX + 1.5, '%g' % z[0, i], ha='center', va='bottom', fontsize=7)
    F.note(a, -1.5, NY * DX + 1.5, 'z (m)', ha='right', va='bottom', fontsize=7)
    a.plot([0, NX * DX, NX * DX, 0, 0], [0, 0, NY * DX, NY * DX, 0], color=F.WALL, lw=2.0, zorder=5)
    xo, yo = oi * DX + DX / 2, (NY - 1 - oj) * DX + DX / 2
    a.plot([xo], [yo], marker='s', ms=7, mfc='white', mec=F.WALL, mew=1.4, zorder=6)
    F.label(a, xo + 7, yo - 0.5, T('陸側吐口(管路層の構成)\nC_d A = %.2f m²' % oca,
                                   'land outfall (conduit case)\nC_d A = %.2f m²' % oca), ha='left', va='center', fontsize=7)
    F.label(a, jc * DX - DX / 2, NY * DX / 2 + 8, T('σ の河道\n幅 %g m' % wch, 'σ channel\n%g m wide' % wch),
            ha='center', va='center', fontsize=7)
    ye = (NY - 0.5) * DX
    a.plot([jc * DX - DX / 2 + 1.3, NX * DX + 6], [ye, ye - 4], color=F.TEXT2, lw=0.6, zorder=6)
    F.label(a, NX * DX + 7, ye - 4, T('河道の端のセル\nw_frac = %g' % (wch * DX / 2 / DX ** 2),
                                       'channel end cell\nw_frac = %g' % (wch * DX / 2 / DX ** 2)),
            ha='left', va='center', fontsize=7)
    F.label(a, 30, NY * DX / 2, T('斜面(勾配 5 %)', 'slope (5 %)'), ha='center', va='center')
    F.note(a, NX * DX / 2, -3, T('四周は閉じた壁。河道幅なしの 2 構成は\n列 10 の全幅が σ の河道',
                                 'closed walls on all sides. In the 2 cases without\nthe width, the whole column 10 is the σ channel'),
           ha='center', va='top')
    a.set_xlim(-14, NX * DX + 38)
    a.set_ylim(-15, NY * DX + 7)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面(12 × 8 セル、Δ = 10 m。上が北)', '(a) Plan (12 × 8 cells, Δ = 10 m; north up)'))

    # (b) 横断(西 → 東。列 6〜12): 地表・土層・地下水の流れ・掘り込んだ σ の河道
    xc = (np.arange(NX) + 0.5) * DX
    zr = z[0].copy()
    zr[jc - 1] -= DS                               # 河道の床 = 地盤高 − 掘り込み
    xs, zs = F.steps(xc, zr)
    zb0 = -1.4
    b.fill_between(xs, zs - sd0, zs, color=F.GROUND, lw=0, zorder=1)
    b.fill_between(xs, zb0, zs - sd0, color=F.HIGH, lw=0, zorder=1)
    x0 = (jc - 1) * DX
    zbed = zr[jc - 1]
    hland = min(zr[jc - 2], zr[jc])                 # 隣の列の高さ
    for xa in (x0, x0 + (DX + wch) / 2):
        b.fill_between([xa, xa + (DX - wch) / 2], zbed, hland, facecolor='white', edgecolor=F.GROUND_LINE,
                       hatch='xx', lw=0, zorder=2.4)
    xx = np.linspace(-wch / 2, wch / 2, 41)
    ybed = zbed + DS * np.abs(2 * xx / wch) ** (1 / MS)
    b.fill_between(x0 + DX / 2 + xx, zbed - 0.02, ybed, color=F.GROUND, lw=0, zorder=2.5)
    b.fill_between(x0 + DX / 2 + xx, ybed, zbed + 0.35, where=ybed < zbed + 0.35, color=F.WATER, lw=0, zorder=2.6)
    b.plot(x0 + DX / 2 + xx, ybed, color=F.GROUND_LINE, lw=0.8, zorder=2.7)
    b.plot(xs, np.where((xs > x0) & (xs < x0 + DX), np.nan, zs), color=F.GROUND_LINE, lw=0.9, zorder=3)
    for i in range(6, NX):
        if i == jc - 1:
            continue
        xm = xc[i]
        sgn = 1 if i < jc - 1 else -1
        F.arrow(b, (xm - 3.2 * sgn, zr[i] - 0.25), (xm + 3.2 * sgn, zr[i] - 0.25), color=F.FLOW, lw=1.1)
    F.arrow(b, (x0 + DX / 2, zbed - 0.55), (x0 + DX / 2, zbed + 0.05), color=F.FLOW, lw=1.3)
    for xr in (55, 75, 115):
        zt = np.interp(xr, xc, zr)
        F.arrow(b, (xr, zt + 0.75), (xr, zt + 0.3), color=F.FLOW, lw=0.9)
    F.label(b, 75, np.interp(75, xc, zr) + 0.82, T('雨(一様)・積雪の融解', 'rain (uniform), snowmelt'), ha='center',
            va='bottom', fontsize=7.5)
    F.label(b, 62, 0.25, T('地下水の側方流(土層の中)', 'lateral groundwater flow (in the soil)'), ha='center', va='center',
            fontsize=7.5)
    F.label(b, x0 + DX / 2 + 1.5, zbed + 1.55, T('湧出(地下 → 河道)', 'seepage (subsurface → channel)'), ha='left',
            va='bottom', fontsize=7.5)
    b.plot([x0 + DX / 2 + 0.3, x0 + DX / 2 + 2.0], [zbed + 0.3, zbed + 1.5], color=F.TEXT2, lw=0.6)
    F.dim(b, (x0 - 1.5, zbed), (x0 - 1.5, zbed + DS), T('D = %g m' % DS, 'D = %g m' % DS), offset=(-5.2, 0.0))
    F.dim(b, (x0, zb0 + 0.3), (x0 + DX, zb0 + 0.3), 'Δ = %g m' % DX)
    F.dim(b, (52.0, zr[5] - sd0), (52.0, zr[5]), T('土層 %.1f m' % sd0, 'soil %.1f m' % sd0), offset=(4.6, 0.0))
    b.set_xlim(50, NX * DX)
    b.set_ylim(zb0, 2.75)
    b.set_xlabel(T('x (m)  西 → 東(列 6〜12。西は勾配 5 % で z = 4.5 m まで)',
                   'x (m)  west → east (columns 6–12; to the west the 5 % slope rises to z = 4.5 m)'))
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 横断(列 10 の河道は %g m 掘り込む。×: 計算にない陸の部分)' % DS,
                  '(b) Cross-section (channel in column 10 cut %g m; ×: not in the model)' % DS))
    F.grid(b, axis='y')

    # (c) 河道の断面(拡大): 幅 2 m の σ 断面と、セル全幅の σ 断面。水深 h0 の水面幅と矩形換算水深
    h0 = 0.3
    zb = zbed
    for k, (x0c, wsec, lab) in enumerate(((0.0, wch, T('河道幅 %g m(5 構成)' % wch, 'width %g m (5 cases)' % wch)),
                                          (14.0, DX, T('河道幅なし(2 構成)', 'no width (2 cases)')))):
        lo, hi = x0c - DX / 2, x0c + DX / 2
        F.rect(c, lo - 2.0, zb - 0.25, 2.0, hland - zb + 0.25, F.GROUND, zorder=1)
        F.rect(c, hi, zb - 0.25, 2.0, hland - zb + 0.25, F.GROUND, zorder=1)
        c.plot([lo - 2.0, lo, lo], [hland, hland, zb + DS], color=F.GROUND_LINE, lw=0.9, zorder=3)
        c.plot([hi + 2.0, hi, hi], [hland, hland, zb + DS], color=F.GROUND_LINE, lw=0.9, zorder=3)
        if wsec < DX:
            for xa in (lo, x0c + wsec / 2):
                c.fill_between([xa, xa + (DX - wsec) / 2], zb - 0.25, hland, facecolor='white', edgecolor=F.GROUND_LINE,
                               hatch='xx', lw=0, zorder=1.5)
        xx = np.linspace(-wsec / 2, wsec / 2, 201)
        ybed = zb + DS * np.abs(2 * xx / wsec) ** (1 / MS)
        c.fill_between(x0c + xx, zb - 0.25, ybed, color=F.GROUND, lw=0, zorder=2)
        c.plot(x0c + xx, ybed, color=F.GROUND_LINE, lw=0.9, zorder=3)
        c.plot([x0c - wsec / 2] * 2, [zb + DS, hland], color=F.GROUND_LINE, lw=0.9, zorder=3)
        c.plot([x0c + wsec / 2] * 2, [zb + DS, hland], color=F.GROUND_LINE, lw=0.9, zorder=3)
        bw = wsec * (h0 / DS) ** MS                 # 水面幅 W σ(h0)
        xw = np.linspace(-bw / 2, bw / 2, 101)
        c.fill_between(x0c + xw, zb + DS * np.abs(2 * xw / wsec) ** (1 / MS), zb + h0, color=F.WATER, lw=0, zorder=2.5)
        c.plot([x0c - bw / 2, x0c + bw / 2], [zb + h0, zb + h0], color=F.WATER_LINE, lw=1.0, zorder=3)
        vh = float(sect_v(h0))
        c.plot([x0c - wsec / 2, x0c + wsec / 2, x0c + wsec / 2, x0c - wsec / 2, x0c - wsec / 2],
               [zb, zb, zb + vh, zb + vh, zb], color=F.THEORY, lw=0.9, ls=(0, (3, 2)), zorder=4)
        F.note(c, x0c, hland + 0.36, lab, ha='center', va='bottom', color=F.TEXT, fontsize=8)
        F.note(c, x0c, hland + 0.1, T('水面幅 W σ(h) = %.2f m' % bw, 'surface width W σ(h) = %.2f m' % bw),
               ha='center', va='bottom', fontsize=7)
        c.plot([x0c, x0c], [hland + 0.09, zb + h0 + 0.01], color=F.TEXT2, lw=0.6, zorder=3)
    F.dim(c, (14.0 - DX / 2 - 0.6, zb), (14.0 - DX / 2 - 0.6, zb + DS), 'D = %g m' % DS, offset=(-1.9, 0.0))
    F.dim(c, (14.0 + DX / 2 + 0.6, zb), (14.0 + DX / 2 + 0.6, zb + h0), 'h = %g m' % h0, offset=(1.8, 0.0))
    F.label(c, 7.0, zb - 0.17, T('破線: 矩形換算水深 v_h = %.3f m(同じ断面積)' % float(sect_v(h0)),
                                 'dashed: rectangular-equivalent depth v_h = %.3f m (same area)' % float(sect_v(h0))),
            ha='center', va='center', fontsize=7)
    c.set_xlim(-DX / 2 - 3.6, 14.0 + DX / 2 + 3.6)
    c.set_ylim(zb - 0.27, hland + 0.62)
    c.set_xlabel(T('セルの中の位置 (m)(縦は拡大)', 'position across the cell (m) (vertical exaggeration)'))
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    c.set_xticks([-5, 0, 5, 9, 14, 19])
    c.set_xticklabels(['−5', '0', '5', '−5', '0', '5'])
    c.set_title(T('(c) 列 10 の σ 断面(σ(h) = (h/D)^%g)' % MS, '(c) σ section of column 10 (σ(h) = (h/D)^%g)' % MS))
    F.note(c, -DX / 2 - 3.3, hland + 0.58, T('×: 計算にない陸の部分', '×: land part not in the model'), ha='left', va='top',
           fontsize=7)

    # (d) 矩形換算水深 v_h(h) と、水を足すときの正しい受け渡し(体積で足す)と水深で足す誤り
    hh = np.linspace(0.0, 0.8, 401)
    d.plot(hh, sect_v(hh), color=F.SERIES[0], lw=1.8, label=T('σ の断面(m = %g)' % MS, 'σ section (m = %g)' % MS))
    d.plot(hh, hh, color=F.SERIES[1], lw=1.2, ls=(0, (4, 2)), label=T('矩形の断面(m = 0)', 'rectangular section (m = 0)'))
    h1, dv = 0.2, 0.05
    v1 = float(sect_v(h1))
    h2 = float(sect_h(v1 + dv))
    vn = float(sect_v(h1 + dv))
    for hp, vp in ((h1, v1), (h2, v1 + dv), (h1 + dv, vn)):
        d.plot([hp, hp, 0.0], [0.0, vp, vp], color=F.TEXT2, lw=0.6, ls=(0, (1, 2)), zorder=2)
    d.plot([h1], [v1], ls='none', marker='o', ms=4.5, color=F.TEXT2, zorder=5)
    d.plot([h2], [v1 + dv], ls='none', marker='o', ms=5.5, color=F.SERIES[0], zorder=5)
    d.plot([h1 + dv], [vn], ls='none', marker='o', ms=5.5, mfc='white', mec=F.SERIES[0], zorder=5)
    F.note(d, h2 + 0.012, v1 + dv + 0.004, '①', ha='left', va='bottom', color=F.TEXT)
    F.note(d, h1 + dv + 0.012, vn - 0.004, '②', ha='left', va='top', color=F.TEXT)
    F.note(d, 0.015, 0.785,
           T("h = %g m に Δv = %g m を足す\n"
             "① 体積で足す: h' = v⁻¹(v(h) + Δv) = %.3f m\n"
             "② 水深で足す: h + Δv = %.2f m\n"
             "    体積は %.3f m しか増えない\n\n"
             "v_h = D/(m+1) (h/D)^(m+1)  (h < D)\n"
             "v_h = h − m D/(m+1)  (h ≥ D)\n"
             "傾き dv_h/dh = σ(h)",
             "add Δv = %g m to h = %g m\n"
             "① add the volume: h' = v⁻¹(v(h) + Δv) = %.3f m\n"
             "② add to the depth: h + Δv = %.2f m;\n"
             "    the volume grows by only %.3f m\n\n"
             "v_h = D/(m+1) (h/D)^(m+1)  (h < D)\n"
             "v_h = h − m D/(m+1)  (h ≥ D)\n"
             "slope dv_h/dh = σ(h)")
           % ((h1, dv, h2, h1 + dv, vn - v1) if T(1, 0) else (dv, h1, h2, h1 + dv, vn - v1)),
           ha='left', va='top', fontsize=7.5, color=F.TEXT)
    d.axvline(DS, color=F.TEXT2, lw=0.6, ls=(0, (1, 2)))
    F.note(d, DS + 0.01, 0.785, 'h = D', ha='left', va='top', fontsize=7)
    d.set_xlim(0, 0.8)
    d.set_ylim(-0.07, 0.8)
    d.set_xlabel(T('水位としての水深 h (m)', 'water-level depth h (m)'))
    d.set_ylabel(T('矩形換算水深 v_h (m)', 'rectangular-equivalent depth v_h (m)'))
    d.set_title(T('(d) 矩形換算水深と、地表へ水を足す受け渡し', '(d) Rectangular-equivalent depth and adding water'))
    d.legend(loc='lower right')
    F.grid(d)
    F.save(fig, 'setup.webp')


def judged():
    """判定の値(Check_gwsect.py と同じ式)。(項目, ラベル, 値, 許容) の並び。"""
    def conserve(dd, t0=1.5):
        rows = [r for r in C.log_rows(os.path.join(HERE, dd)) if r[0] >= t0]
        s0 = rows[0][1]
        return max(abs(s - s0) for _, s in rows) / s0

    def rain(dd):
        v, _ = wq_last(dd)
        expect = v['in_rain_g'] / AREA
        s = C.log_rows(os.path.join(HERE, dd))[-1][1]
        return abs(s - expect) / expect

    def conc(dd, k):
        cc, hh = bil(dd, 'C', k), bil(dd, 'H', k)
        wet = hh > 1e-3
        return float(np.max(np.abs(cc[wet] - 1.0)))

    def ledger(dd):
        _, rows = wq_last(dd)
        head = rows[0]
        worst = 0.0
        for r in rows[1:]:
            v = dict(zip(head, (float(x) for x in r)))
            inp = v['in_rain_g'] + v['in_gwc_g']
            mass = sum(v[k] for k in ('mass_surface_g', 'mass_gw_g', 'mass_pool_g', 'mass_dam_g', 'mass_rs_g'))
            if inp > 0:
                worst = max(worst, abs(inp - v['to_gwc_g'] - mass) / inp)
        return worst

    def evap(dd, t0=0.5):
        rate = PET * 1e-3 / 86400.0 * AREA
        rows = [r for r in C.evap_rows(os.path.join(HERE, dd)) if r[0] >= t0 * 3600.0 - 1e-6]
        ta, va = rows[0]
        return max(abs((v - va) - rate * (t - ta)) / (rate * (t - ta)) for t, v in rows[1:])

    def evbal(dd):
        v, _ = wq_last(dd)
        rn = v['in_rain_g'] / AREA
        et = C.evap_rows(os.path.join(HERE, dd))[-1][1] / AREA
        s = C.log_rows(os.path.join(HERE, dd))[-1][1]
        return abs(s + et - rn) / rn

    W, N, G, S = T('σ + 幅', 'σ + width'), T('σ のみ', 'σ only'), T('管路層', 'conduit'), T('融雪', 'snowmelt')
    EW, EN = T('蒸発散 σ + 幅', 'ET σ + width'), T('蒸発散 σ のみ', 'ET σ only')
    out = [(1, W, conserve('result'), 1e-10), (1, N, conserve('result_nowidth'), 1e-10),
           (1, G, conserve('result_gwc'), 1e-10), (1, S, conserve('result_snow', 0.0), 1e-10)]
    out += [(2, W, rain('result'), 1e-6), (2, N, rain('result_nowidth'), 1e-6), (2, G, rain('result_gwc'), 1e-6)]
    out += [(3, W, conc('result', 6), 1e-3), (3, N, conc('result_nowidth', 6), 1e-3), (3, G, conc('result_gwc', 4), 1e-3)]
    out += [(4, W, ledger('result'), 1e-6), (4, N, ledger('result_nowidth'), 1e-6), (4, G, ledger('result_gwc'), 1e-6),
            (4, EW, ledger('result_evap'), 1e-6), (4, EN, ledger('result_evap_nowidth'), 1e-6)]
    out += [(5, EW, evap('result_evap'), 1e-6), (5, EN, evap('result_evap_nowidth'), 1e-6)]
    out += [(6, EW, evbal('result_evap'), 1e-6), (6, EN, evbal('result_evap_nowidth'), 1e-6)]
    return out


def result():
    fig, axs = F.figure(2, 2, width=11.0, height=8.2)
    a, b, c, d = axs[0, 0], axs[0, 1], axs[1, 0], axs[1, 1]

    # (a) 総水量の時間変化と雨の総量(融雪は積雪を含む総水量と、地表の水)
    for dname, k, col, lab in RUNS:
        lt = log_table(dname)
        sty = dict(lw=2.6, ms=4.5, marker='o') if dname == 'result' else \
            dict(lw=1.2, ms=2.5, ls=(0, (4, 2)), zorder=4, marker='o') if dname == 'result_nowidth' else \
            dict(lw=1.6, ls=(0, (6, 2, 1, 2)), zorder=5) if dname == 'result_snow' else dict(lw=1.4, ms=3.5, marker='o')
        a.plot(lt[:, 0], lt[:, 3] * 1e3, color=col, label=lab + T(': 総水量', ': total'), **sty)
    lt = log_table('result_snow')
    a.plot(lt[:, 0], lt[:, 1] * 1e3, color=F.SERIES[3], lw=1.0, ls=(0, (1, 1.5)),
           label=T('融雪: 地表の水(融けた分)', 'snowmelt: surface water (melted)'))
    for dname in ('result', 'result_gwc'):
        v, _ = wq_last(dname)
        rn = v['in_rain_g'] / AREA * 1e3
        a.axhline(rn, color=F.THEORY, lw=0.8, ls=(0, (3, 2)), zorder=1)
        F.note(a, 6.0, rn + 1.0, T('雨の総量 %.3f mm', 'rain total %.3f mm') % rn, ha='right', va='bottom', fontsize=7.5)
    swe0 = param_value('param_snow.txt', 'snow_swe0')
    F.note(a, 6.0, swe0 - 3.0, T('融雪の総水量(積雪 + 地表の水)は\n初めから %g mm で一定', 'snowmelt total (snowpack + surface water)\nstays at %g mm from the start') % swe0,
           ha='right', va='top', fontsize=7.5)
    F.note(a, 4.3, 47.0, T('σ のみは σ + 幅と重なる', 'σ only overlaps σ + width'), ha='left', va='top', fontsize=7.5)
    a.set_xlim(0, 6.05)
    a.set_ylim(0, 72)
    a.set_xlabel(T('時刻 (h)', 'time (h)'))
    a.set_ylabel(T('領域平均の水量 (mm)', 'domain-mean water (mm)'))
    a.set_title(T('(a) 総水量(Log.txt の S_total)と雨の総量(台帳)', '(a) Total water (S_total in Log.txt) and rain total (ledger)'))
    a.legend(loc='upper left', fontsize=7, ncol=2)
    F.grid(a)

    # (b) 谷底の水面(行の平均。判定の時刻)
    zg = bil('result', 'Z', 0)[0].astype(float)
    xc = (np.arange(NX) + 0.5) * DX
    xs, zs = F.steps(xc, zg)
    b.fill_between(xs, -0.8, zs, color=F.GROUND, lw=0, zorder=1)
    b.plot(xs, zs, color=F.GROUND_LINE, lw=0.9, zorder=2)
    for dname, k, col, lab in RUNS:
        h = bil(dname, 'H', k).mean(axis=0)
        eta = np.where(h > 5e-3, zg + h, np.nan)
        xe, ee = F.steps(xc, eta)
        b.plot(xe, ee, color=col, lw=1.8, zorder=4,
               label=lab + T('(%d h): h = %.3f m', ' (%d h): h = %.3f m') % (k, h[9]))
    b.axhline(zg[9] + DS, xmin=(90 - 70) / 50, xmax=(100 - 70) / 50, color=F.TEXT2, lw=0.7, ls=(0, (1, 2)), zorder=3)
    F.note(b, 99.5, zg[9] + DS - 0.03, T('h = D', 'h = D'), ha='right', va='top', fontsize=7)
    b.set_xlim(70, 120)
    b.set_ylim(-0.7, 2.1)
    b.set_xlabel(T('x (m)  西 → 東(列 8〜12)', 'x (m)  west → east (columns 8–12)'))
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 谷底の水面(行の平均。h は列 10 の水深)', '(b) Valley-floor water surface (row mean; h: depth in column 10)'))
    F.note(b, 71, 2.06, T('水深 5 mm を超えるセルの水面。列 10 の地盤は河道の床(掘り込み 0.5 m)。\n'
                          'h は水位としての水深で、体積は矩形換算水深 v_h(h) に比例する',
                          'surface of cells deeper than 5 mm. Column 10 shows the channel bed\n'
                          '(cut 0.5 m). h is the water-level depth; the volume follows v_h(h)'),
           ha='left', va='top', fontsize=7.5)
    b.legend(loc='upper left', bbox_to_anchor=(0.0, 0.88), fontsize=7.5)
    F.grid(b, axis='y')

    # (c) 蒸発散の内訳(σ + 河道幅 と σ のみ)と PET × 時間
    F.rect(c, 0, 0, 2.0, 9.0, F.WINDOW, zorder=0)
    F.note(c, 1.0, 8.5, T('雨 50 mm/h', 'rain 50 mm/h'), ha='center', va='center')
    t = None
    for dname, ls, tag in (('result_evap', '-', T('σ + 幅', 'σ + width')),
                           ('result_evap_nowidth', (0, (4, 2)), T('σ のみ', 'σ only'))):
        ev = {}
        for r in csv.DictReader(open(os.path.join(HERE, dname, 'evap.csv'))):
            for key in ('time_s', 'ev_total_m3', 'ev_surface_m3', 'ev_gw_m3'):
                ev.setdefault(key, []).append(float(r[key]))
        t = np.array(ev['time_s']) / 3600.0
        c.plot(t, np.array(ev['ev_total_m3']) / AREA * 1e3, color=F.SERIES[0], lw=1.6, ls=ls,
               label=T('蒸発散の総量(%s)', 'total ET (%s)') % tag)
        c.plot(t, np.array(ev['ev_surface_m3']) / AREA * 1e3, color=F.SERIES[1], lw=1.2, ls=ls,
               label=T('うち地表水から(%s)', 'from surface water (%s)') % tag)
        c.plot(t, np.array(ev['ev_gw_m3']) / AREA * 1e3, color=F.SERIES[2], lw=1.2, ls=ls,
               label=T('うち地下水から(%s)', 'from groundwater (%s)') % tag)
    c.plot(t, PET / 24.0 * t, color=F.THEORY, lw=0.9, ls=(0, (1, 1.5)), label=T('PET × 時間(2 mm/h)', 'PET × time (2 mm/h)'))
    c.axvline(0.5, color=F.TEXT2, lw=0.8, ls=(0, (1, 2)))
    F.note(c, 0.55, 4.6, T('判定は 0.5 h から', 'judged from 0.5 h'), ha='left', va='center')
    c.set_xlim(0, 4.0)
    c.set_ylim(0, 9.0)
    c.set_xlabel(T('時刻 (h)', 'time (h)'))
    c.set_ylabel(T('領域平均の蒸発散 (mm)', 'domain-mean ET (mm)'))
    c.set_title(T('(c) 蒸発散(param_evap・param_evap_nowidth。evap.csv)', '(c) Evapotranspiration (param_evap, param_evap_nowidth; evap.csv)'))
    c.legend(loc='upper left', bbox_to_anchor=(0.0, 0.92), fontsize=7)
    F.grid(c)

    # (d) 判定の値と許容(対数)
    rows = judged()
    floor = 1e-17
    names = {1: T('1 保存', '1 conservation'), 2: T('2 総水量 = 雨', '2 total = rain'),
             3: T('3 濃度 − 1', '3 concentration − 1'), 4: T('4 台帳の閉合', '4 ledger closure'),
             5: T('5 蒸発散 = PET×面積×時間', '5 ET = PET×area×time'), 6: T('6 総水量+蒸発散 = 雨', '6 total + ET = rain')}
    yy = np.arange(len(rows))[::-1].astype(float)
    for y0, (item, lab, val, tol) in zip(yy, rows):
        d.plot([tol], [y0], marker='|', ms=12, mew=1.6, color=F.THEORY, zorder=3)
        d.plot([max(val, floor)], [y0], marker='o', ms=5.5, color=F.SERIES[0], mec='white', mew=0.6, zorder=4)
        if val < floor:
            F.note(d, floor * 2.5, y0, T('0(一致)', '0 (identical)'), va='center', fontsize=7)
    d.plot([], [], ls='none', marker='|', ms=10, mew=1.6, color=F.THEORY, label=T('許容', 'tolerance'))
    d.plot([], [], ls='none', marker='o', ms=6, color=F.SERIES[0], mec='white', label=T('判定の値', 'judged value'))
    d.set_xscale('log')
    d.set_xlim(3e-18, 1e-1)
    d.set_yticks(yy)
    d.set_yticklabels(['%s(%s)' % (names[i], lab) if T(1, 0) else '%s (%s)' % (names[i], lab) for i, lab, _, _ in rows],
                      fontsize=7)
    d.set_ylim(-0.7, len(rows) - 0.3)
    d.set_xlabel(T('相対のずれ(項目 3 は mg/L)', 'relative deviation (item 3 in mg/L)'))
    d.set_title(T('(d) 判定の値と許容', '(d) Judged values and tolerances'))
    d.legend(loc='lower right')
    F.grid(d, axis='x')
    fig.tight_layout()
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
