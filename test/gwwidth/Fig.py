#!/usr/bin/env python3
"""test/gwwidth の図: サブグリッド河道幅のセルでの地下⇔地表の水の受け渡し。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(data_gwwidth/ の z.txt・rw.txt・width.txt・outfall.txt・rscap.txt)と param*.txt の値から描く。
結果図は ./Run.sh の結果(result/・result_nowidth/・result_gwc/・result_evap/・result_pond/ の Log.txt・wq.csv・
evap.csv・H*.bil・C*.bil)を読み、判定の値は Check_gwwidth.py と同じ式で計算する(Log.txt・evap.csv の
読み方は Check_gwwidth.py の関数を使う)。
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
import Check_gwwidth as C  # noqa: E402

NX, NY = C.NX, C.NY
DX = 10.0
AREA = NX * NY * DX * DX                 # 有効セルの総面積 (m2)。Run.sh の AREA と同じ
PET = 48.0                               # param_evap.txt・param_pond.txt の evap0 (mm/day)。Run.sh の PET と同じ
RUNS = (  # (結果, 判定の分布番号, 色, ラベル)
    ('result', 6, F.SERIES[0], T('河道幅あり(param.txt)', 'with width (param.txt)')),
    ('result_nowidth', 6, F.SERIES[1], T('河道幅なし(param_nowidth)', 'no width (param_nowidth)')),
    ('result_gwc', 4, F.SERIES[2], T('管路層(param_gwc)', 'conduit layer (param_gwc)')),
    ('result_evap', 4, F.SERIES[3], T('蒸発散(param_evap)', 'evapotranspiration (param_evap)')),
    ('result_pond', 4, F.SERIES[5], T('ため池(param_pond)', 'ponds (param_pond)')),
)


def grid(fn):
    return np.loadtxt(os.path.join(HERE, 'data_gwwidth', fn))


def param_value(fn, key):
    with open(os.path.join(HERE, fn)) as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*([-+0-9.eE]+)' % key, line)
            if m:
                return float(m.group(1))
    raise KeyError(key)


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


def wfrac_map(rw, wd):
    """河道の平面積率 w_frac = min(W L_ch / (Δx Δy), 1)。L_ch は河道の 8 近傍への半距離の和
    (developer.md §18。直線の中ほどのセルで Δ、河道の端のセルで Δ/2)。"""
    dr = np.hypot(DX, DX)
    nb = ((-1, -1, dr), (0, -1, DX), (1, -1, dr), (-1, 0, DX), (1, 0, DX), (-1, 1, dr), (0, 1, DX), (1, 1, dr))
    wf = np.ones_like(wd)
    lch = np.zeros_like(wd)
    for j in range(NY):
        for i in range(NX):
            if rw[j, i] <= 0 or wd[j, i] <= 0:
                continue
            l = sum(d / 2 for di, dj, d in nb
                    if 0 <= i + di < NX and 0 <= j + dj < NY and rw[j + dj, i + di] > 0)
            lch[j, i] = l if l > 0 else DX
            wf[j, i] = min(wd[j, i] * lch[j, i] / (DX * DX), 1.0)
    return wf, lch


def setup():
    z = grid('z.txt')
    rw = grid('rw.txt')
    wd = grid('width.txt')
    of = grid('outfall.txt')
    rs = grid('rscap.txt')
    jc = int(np.argmax(rw[0])) + 1                # 河道の列(1 始まり)
    wch = wd[0, jc - 1]                           # 河道幅 (m)
    sd0 = param_value('param.txt', 'sd0')
    sy0 = param_value('param.txt', 'sy0')
    oj, oi = np.argwhere(of > 0)[0]
    oca = of[oj, oi]
    wf, lch = wfrac_map(rw, wd)
    f_mid, f_end = wf[NY // 2, jc - 1], wf[0, jc - 1]      # 河道の中ほどと端のセルの w_frac

    fig = F.plt.figure(figsize=(11.0, 7.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.2, 1.0], width_ratios=[1.0, 1.15], hspace=0.22, wspace=0.16)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, :])

    # (a) 平面: 地盤高(数字)と河道の列、河道幅の帯、吐口(上が北 = ファイルの 1 行目)
    zmax = z.max()
    for j in range(NY):
        for i in range(NX):
            x0, y0 = i * DX, (NY - 1 - j) * DX
            tone = 0.15 + 0.85 * z[j, i] / zmax
            col = np.array(F.matplotlib.colors.to_rgb(F.GROUND)) * (1 - tone) + np.array(F.matplotlib.colors.to_rgb(F.HIGH)) * tone
            F.rect(a, x0, y0, DX, DX, col, ec='white', lw=0.6)
            if rw[j, i] > 0:
                F.rect(a, x0, y0, DX, DX, 'white', ec='white', lw=0.6, zorder=1.5)
                # 河道の帯は、隣の河道のセルへ向かう半分ずつ(L_ch。端のセルは半分の長さ)
                ylo = y0 if (j + 1 < NY and rw[j + 1, i] > 0) else y0 + DX / 2
                yhi = y0 + DX if (j - 1 >= 0 and rw[j - 1, i] > 0) else y0 + DX / 2
                F.rect(a, x0 + (DX - wd[j, i]) / 2, ylo, wd[j, i], yhi - ylo, F.WATER, zorder=2)
    for i in range(NX):
        F.note(a, i * DX + DX / 2, NY * DX + 1.5, '%g' % z[0, i], ha='center', va='bottom', fontsize=7)
    F.note(a, -1.5, NY * DX + 1.5, T('z (m)', 'z (m)'), ha='right', va='bottom', fontsize=7)
    a.plot([0, NX * DX, NX * DX, 0, 0], [0, 0, NY * DX, NY * DX, 0], color=F.WALL, lw=2.0, zorder=5)
    xo, yo = oi * DX + DX / 2, (NY - 1 - oj) * DX + DX / 2
    a.plot([xo], [yo], marker='s', ms=7, mfc='white', mec=F.WALL, mew=1.4, zorder=6)
    F.label(a, xo + 7, yo - 0.5, T('陸側吐口(管路層の構成)\nC_d A = %.2f m²' % oca,
                                   'land outfall (conduit case)\nC_d A = %.2f m²' % oca), ha='left', va='center', fontsize=7)
    for j, i in np.argwhere(rs > 0):              # ため池のセル(ため池の構成)
        a.plot([i * DX + DX / 2], [(NY - 1 - j) * DX + DX / 2], marker='o', ms=8, mfc='none', mec=F.WATER_LINE, mew=1.4, zorder=6)
    jp = np.argwhere(rs > 0)[-2][0]
    a.plot([jc * DX - DX / 2 + 3.2, NX * DX + 6], [(NY - 1 - jp) * DX + DX / 2, (NY - 1 - jp) * DX + DX / 2], color=F.TEXT2, lw=0.6, zorder=6)
    F.label(a, NX * DX + 7, (NY - 1 - jp) * DX + DX / 2,
            T('○ ため池\n(%d セル)' % (rs > 0).sum(), '○ ponds\n(%d cells)' % (rs > 0).sum()), ha='left', va='center', fontsize=7)
    F.label(a, jc * DX - DX - 4, 1.5 * DX, T('河道\n幅 %g m' % wch, 'channel\n%g m wide' % wch),
            ha='right', va='center', fontsize=7)
    a.plot([jc * DX - DX - 3.5, jc * DX - DX / 2 - 1.2], [1.5 * DX, 1.5 * DX], color=F.TEXT2, lw=0.6, zorder=6)
    ye = (NY - 0.5) * DX
    a.plot([jc * DX - DX / 2 + 1.3, NX * DX + 6], [ye, ye - 4], color=F.TEXT2, lw=0.6, zorder=6)
    F.label(a, NX * DX + 7, ye - 4, T('河道の端のセル\nL_ch = %g m\nw_frac = %g' % (lch[0, jc - 1], f_end),
                                       'channel end cell\nL_ch = %g m\nw_frac = %g' % (lch[0, jc - 1], f_end)),
            ha='left', va='center', fontsize=7)
    F.label(a, 30, NY * DX / 2, T('斜面(勾配 5 %)', 'slope (5 %)'), ha='center', va='center')
    F.note(a, NX * DX / 2, -3, T('四周は閉じた壁(流出なし)', 'closed walls on all sides (no outflow)'),
           ha='center', va='top')
    a.set_xlim(-14, NX * DX + 38)
    a.set_ylim(-9, NY * DX + 7)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面(12 × 8 セル、Δ = 10 m。上が北)', '(a) Plan (12 × 8 cells, Δ = 10 m; north up)'))

    # (b) 横断(西 → 東。列 6〜12): 地表・土層・地下水の流れ・河道
    xc = (np.arange(NX) + 0.5) * DX
    zr = z[0]
    xs, zs = F.steps(xc, zr)
    zb0 = -1.1
    b.fill_between(xs, zs - sd0, zs, color=F.GROUND, lw=0, zorder=1)
    b.fill_between(xs, zb0, zs - sd0, color=F.HIGH, lw=0, zorder=1)
    b.plot(xs, zs, color=F.GROUND_LINE, lw=0.9, zorder=3)
    x0 = (jc - 1) * DX
    zc = zr[jc - 1]
    hland = min(zr[jc - 2], zr[jc]) - zc           # 隣の列の高さ(陸の部分を描く高さ)
    for xa in (x0, x0 + (DX + wch) / 2):
        b.fill_between([xa, xa + (DX - wch) / 2], zc, zc + hland, facecolor='white', edgecolor=F.GROUND_LINE,
                       hatch='xx', lw=0, zorder=2.4)
    F.rect(b, x0 + (DX - wch) / 2, zc, wch, 0.4, F.WATER, ec=F.WATER_LINE, lw=0.8, zorder=2.5)
    for i in range(6, NX):
        if i == jc - 1:
            continue
        xm = xc[i]
        sgn = 1 if i < jc - 1 else -1
        F.arrow(b, (xm - 3.2 * sgn, zr[i] - 0.25), (xm + 3.2 * sgn, zr[i] - 0.25), color=F.FLOW, lw=1.1)
    F.arrow(b, (x0 + DX / 2, zc - 0.42), (x0 + DX / 2, zc + 0.2), color=F.FLOW, lw=1.3)
    for xr in (55, 75, 105):
        zt = np.interp(xr, xc, zr)
        F.arrow(b, (xr, zt + 0.75), (xr, zt + 0.3), color=F.FLOW, lw=0.9)
    F.label(b, 75, np.interp(75, xc, zr) + 0.82, T('雨(一様)', 'rain (uniform)'), ha='center', va='bottom', fontsize=7.5)
    F.label(b, 62, 0.25, T('地下水の側方流(土層の中)', 'lateral groundwater flow (in the soil)'), ha='center', va='center',
            fontsize=7.5)
    F.label(b, x0 + DX / 2 + 1.5, zc + 1.2, T('湧出(地下 → 河道)', 'seepage (subsurface → channel)'), ha='left',
            va='bottom', fontsize=7.5)
    b.plot([x0 + DX / 2 + 0.3, x0 + DX / 2 + 2.0], [zc + 0.45, zc + 1.15], color=F.TEXT2, lw=0.6)
    F.dim(b, (x0 + (DX - wch) / 2, zc + 0.75), (x0 + (DX + wch) / 2, zc + 0.75), 'W = %g m' % wch, offset=(0, 0.25))
    F.dim(b, (x0, -0.8), (x0 + DX, -0.8), 'Δ = %g m' % DX)
    F.dim(b, (52.0, zr[5] - sd0), (52.0, zr[5]), T('土層 %.1f m' % sd0, 'soil %.1f m' % sd0), offset=(4.6, 0.0))
    F.note(b, 51, zb0 + 0.05, T('土層の容量 %.1f m × %.1f = %.2f m' % (sd0, sy0, sd0 * sy0),
                                'soil capacity %.1f m × %.1f = %.2f m' % (sd0, sy0, sd0 * sy0)), ha='left', va='bottom')
    b.set_xlim(50, NX * DX)
    b.set_ylim(zb0, 2.75)
    b.set_xlabel(T('x (m)  西 → 東(列 6〜12。西は勾配 5 % で z = 4.5 m まで)',
                   'x (m)  west → east (columns 6–12; to the west the 5 % slope rises to z = 4.5 m)'))
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 横断(列 10 は幅 2 m の河道。×: 計算にない陸の部分)',
                  '(b) Cross-section (column 10: a 2 m channel; ×: land part not in the model)'))
    F.grid(b, axis='y')

    # (c) 体積の換算: 地下の貯留はセルの平面、河道幅のセルの地表水は河道の平面(面積を縮尺どおりに描く)
    f = f_mid
    wl, hl = 15.0, 1.2                            # 地下の増減の箱(セルの平面)
    xr0 = 34.0
    F.rect(c, 0.0, 0.0, wl, hl, F.GROUND, ec=F.GROUND_LINE, lw=0.9, zorder=2)
    F.note(c, wl / 2, -0.3, T('地下の貯留の増減 Δh_g\n(セルの平面 A)', 'subsurface storage change Δh_g\n(over the cell area A)'),
           ha='center', va='top', color=F.TEXT)
    F.rect(c, xr0, 0.0, wl * f, hl / f, F.WATER, ec=F.WATER_LINE, lw=0.9, zorder=2)
    F.note(c, xr0 + wl * f + 0.8, hl / f / 2, T('地表の水深の増減 Δh\n(河道の平面 w_frac A。\nw_frac = W L_ch / A = %g)' % f,
                                             'surface depth change Δh\n(over the channel area\nw_frac A;\nw_frac = W L_ch / A = %g)' % f),
           ha='left', va='center', color=F.TEXT)
    F.arrow(c, (wl + 0.4, 1.0), (xr0 - 0.4, 1.0), color=F.FLOW, lw=1.4)
    F.arrow(c, (xr0 - 0.4, 0.25), (wl + 0.4, 0.25), color=F.FLOW, lw=1.4)
    F.note(c, (wl + xr0) / 2, 1.35, T('地下 → 地表\n(湧出・噴出・吐口)\nΔh = Δh_g / w_frac = %g Δh_g' % (1 / f),
                                     'subsurface → surface\n(seepage, surcharge, outfall)\nΔh = Δh_g / w_frac = %g Δh_g' % (1 / f)),
           ha='center', va='bottom', color=F.TEXT)
    F.note(c, (wl + xr0) / 2, -0.1, T('地表 → 地下\n(浸透・枡への流入)\nΔh_g = w_frac Δh', 'surface → subsurface\n(infiltration, inlet flow)\nΔh_g = w_frac Δh'),
           ha='center', va='top', color=F.TEXT)
    F.note(c, 56.0, 6.2,
           T('同じ体積を受け渡す: Δh_g A = Δh w_frac A\n'
             '(箱の面積が等しい)\n\n'
             '・雨はセル全面の分を河道へ入れる\n'
             '・蒸発散は、河道の水面(w_frac)が地表水から、\n  残りの陸の部分(1 − w_frac)が地下水から\n'
             '・管路層の貯留もセルの平面の量で、同じ換算\n'
             '・ため池の貯留は河道の平面の量で、体積は\n  貯留水深 × w_frac A\n'
             '・河道の端の 2 セルは L_ch = %g m で\n  w_frac = %g(換算は %g 倍)\n\n'
             '換算が抜けると、湧き出した水は w_frac 倍に縮んで\n'
             '残りが消え、湧き水の濃度は 1/w_frac = 5 倍に見える',
             'The same volume is handed over: Δh_g A = Δh w_frac A\n'
             '(the two boxes have the same area)\n\n'
             '• rain on the whole cell enters the channel\n'
             '• ET: the channel water surface (w_frac) from surface\n  water, the land part (1 − w_frac) from groundwater\n'
             '• the conduit storage is also per cell area (same rule)\n'
             '• the pond storage is over the channel area: its volume\n  is storage depth × w_frac A\n'
             '• the 2 channel end cells: L_ch = %g m,\n  w_frac = %g (factor %g)\n\n'
             'Without the conversion, seeping water shrinks by w_frac,\n'
             'the rest is lost, and its concentration looks 5 times higher') % (lch[0, jc - 1], f_end, 1 / f_end),
           ha='left', va='top', color=F.TEXT)
    c.set_xlim(-0.5, 84)
    c.set_ylim(-2.6, 6.6)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(c) 河道幅のセルの体積の換算(家屋の空隙率がなければ g_v = 1)',
                  '(c) Volume conversion on a channel-width cell (g_v = 1 without building porosity)'))
    F.save(fig, 'setup.webp')


def judged():
    """判定の値(Check_gwwidth.py と同じ式)。(項目, ラベル, 値, 許容) の並び。"""
    out = []

    def conserve(d):
        rows = [r for r in C.log_rows(os.path.join(HERE, d)) if r[0] >= 1.5]
        s0 = rows[0][1]
        return max(abs(s - s0) for _, s in rows) / s0

    def rain(d):
        v, _ = wq_last(d)
        expect = v['in_rain_g'] / AREA
        s = C.log_rows(os.path.join(HERE, d))[-1][1]
        return abs(s - expect) / expect

    def match(d1, d2):
        s1 = C.log_rows(os.path.join(HERE, d1))[-1][1]
        s2 = C.log_rows(os.path.join(HERE, d2))[-1][1]
        return abs(s1 - s2) / s2

    def conc(d):
        p = os.path.join(HERE, d)
        return max(C.conc_dev(p, k)[3] for k in C.frames(p))

    def ledger(d):
        _, rows = wq_last(d)
        head = rows[0]
        worst = 0.0
        for r in rows[1:]:
            v = dict(zip(head, (float(x) for x in r)))
            inp = v['in_rain_g'] + v['in_gwc_g']
            mass = sum(v[k] for k in ('mass_surface_g', 'mass_gw_g', 'mass_pool_g', 'mass_dam_g', 'mass_rs_g'))
            if inp > 0:
                worst = max(worst, abs(inp - v['to_gwc_g'] - mass) / inp)
        return worst

    def evap(d, t0=0.5):
        rate = PET * 1e-3 / 86400.0 * AREA
        rows = [r for r in C.evap_rows(os.path.join(HERE, d)) if r[0] >= t0 * 3600.0 - 1e-6]
        ta, va = rows[0]
        return max(abs((v - va) - rate * (t - ta)) / (rate * (t - ta)) for t, v in rows[1:])

    def evbal(d):
        v, _ = wq_last(d)
        rn = v['in_rain_g'] / AREA
        et = C.evap_rows(os.path.join(HERE, d))[-1][1] / AREA
        s = C.log_rows(os.path.join(HERE, d))[-1][1]
        return abs(s + et - rn) / rn

    W, N, G, E = T('幅あり', 'width'), T('幅なし', 'no width'), T('管路層', 'conduit'), T('蒸発散', 'ET')
    P = T('ため池', 'ponds')
    out += [(1, W, conserve('result'), 1e-10), (1, N, conserve('result_nowidth'), 1e-10), (1, G, conserve('result_gwc'), 1e-10)]
    out += [(2, W, rain('result'), 1e-6), (2, G, rain('result_gwc'), 1e-6)]
    out += [(3, T('幅あり / 幅なし', 'width / no width'), match('result', 'result_nowidth'), 1e-10)]
    out += [(3, T('ため池 / 蒸発散', 'ponds / ET'), match('result_pond', 'result_evap'), 1e-10)]
    out += [(4, W, conc('result'), C.CTOL), (4, N, conc('result_nowidth'), C.CTOL), (4, G, conc('result_gwc'), C.CTOL)]
    out += [(5, W, ledger('result'), 1e-6), (5, G, ledger('result_gwc'), 1e-6), (5, E, ledger('result_evap'), 1e-6)]
    out += [(5, P, ledger('result_pond'), 1e-6)]
    out += [(6, E, evap('result_evap'), 1e-6), (6, P, evap('result_pond'), 1e-6)]
    out += [(7, E, evbal('result_evap'), 1e-6), (7, P, evbal('result_pond'), 1e-6)]
    return out


def result():
    fig, axs = F.figure(2, 2, width=11.0, height=7.8)
    a, b, c, d = axs[0, 0], axs[0, 1], axs[1, 0], axs[1, 1]

    # (a) 総水量の時間変化と雨の総量
    for dname, k, col, lab in RUNS:
        lt = log_table(dname)
        sty = dict(lw=2.6, ms=4.5) if dname == 'result' else dict(lw=1.2, ms=2.5, ls=(0, (4, 2)), zorder=4) \
            if dname == 'result_nowidth' else dict(ls='none', ms=8, mfc='none', mew=1.4, zorder=5) \
            if dname == 'result_pond' else dict(lw=1.4, ms=3.5)
        a.plot(lt[:, 0], lt[:, 3] * 1e3, color=col, marker='o', label=lab + T(': 総水量', ': total'), **sty)
    lt = log_table('result_evap')
    et = np.array(C.evap_rows(os.path.join(HERE, 'result_evap')))
    a.plot(lt[:, 0], (lt[:, 3] + np.interp(lt[:, 0] * 3600, et[:, 0], et[:, 1]) / AREA) * 1e3, color=F.SERIES[4],
           lw=1.4, ls=(0, (4, 2)), marker='o', ms=3.5, label=T('蒸発散: 総水量 + 蒸発散', 'ET: total + ET'))
    for dname, txt in (('result', T('雨の総量 %.3f mm', 'rain total %.3f mm')),
                       ('result_gwc', T('雨の総量 %.3f mm', 'rain total %.3f mm')),
                       ('result_evap', T('雨の総量 %.3f mm', 'rain total %.3f mm'))):
        v, _ = wq_last(dname)
        rn = v['in_rain_g'] / AREA * 1e3
        a.axhline(rn, color=F.THEORY, lw=0.8, ls=(0, (3, 2)), zorder=1)
        F.note(a, 6.0, rn + 1.2, txt % rn, ha='right', va='bottom', fontsize=7.5)
    a.set_xlim(0, 6.05)
    a.set_ylim(0, 112)
    a.set_xlabel(T('時刻 (h)', 'time (h)'))
    a.set_ylabel(T('領域平均の水量 (mm)', 'domain-mean water (mm)'))
    a.set_title(T('(a) 総水量(Log.txt の S_total)と雨の総量(台帳)', '(a) Total water (S_total in Log.txt) and rain total (ledger)'))
    F.note(a, 4.3, 46.5, T('幅なしは幅ありと重なる(項目 3)', 'no width overlaps with width (item 3)'), ha='left', va='top', fontsize=7.5)
    F.note(a, 4.12, 92.0, T('ため池ありは\nなしと重なる(項目 3)', 'ponds overlap with\nno ponds (item 3)'), ha='left', va='center', fontsize=7.5)
    a.legend(loc='upper right', bbox_to_anchor=(1.0, 0.80), fontsize=7, labelspacing=0.3)
    F.grid(a)

    # (b) 谷の横断: 判定の時刻の水面(行の平均)
    xc = (np.arange(NX) + 0.5) * DX
    z = grid('z.txt')[0]
    xs, zs = F.steps(xc, z)
    b.fill_between(xs, -0.3, zs, color=F.GROUND, lw=0, zorder=1)
    b.plot(xs, zs, color=F.GROUND_LINE, lw=0.9, zorder=2)
    for dname, k, col, lab in RUNS[:3]:
        h = bil(dname, 'H', k).mean(axis=0)
        eta = np.where(h > 5e-3, z + h, np.nan)
        xe, ee = F.steps(xc, eta)
        b.plot(xe, ee, color=col, lw=1.8, zorder=4,
               label=lab + T('(%d h): h = %.3f m', ' (%d h): h = %.3f m') % (k, h[9]))
    b.set_xlim(70, 120)
    b.set_ylim(-0.2, 1.75)
    b.set_xlabel(T('x (m)  西 → 東(列 8〜12)', 'x (m)  west → east (columns 8–12)'))
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 谷底の水面(行の平均。h は列 10 の水深)', '(b) Valley-floor water surface (row mean; h: depth in column 10)'))
    F.note(b, 71, 1.71, T('水深 5 mm を超えるセルの水面。\n河道幅ありの列 10 の水深は幅 2 m の河道の中の水深。\n河道に入りきらない水は両岸の列 9・11 にたまる',
                          'surface of cells deeper than 5 mm. With width, the depth\nin column 10 is the depth inside the 2 m channel;\nwater that does not fit fills columns 9 and 11'),
           ha='left', va='top', fontsize=7.5)
    b.legend(loc='upper left', bbox_to_anchor=(0.0, 0.80), fontsize=7.5)
    F.grid(b, axis='y')

    # (c) 蒸発散の累積と PET × 面積 × 時間
    t = et[:, 0] / 3600.0
    ev = {}
    for r in csv.DictReader(open(os.path.join(HERE, 'result_evap', 'evap.csv'))):
        for key in ('ev_surface_m3', 'ev_gw_m3'):
            ev.setdefault(key, []).append(float(r[key]))
    F.rect(c, 0, 0, 2.0, 9.0, F.WINDOW, zorder=0)
    F.note(c, 1.0, 8.5, T('雨 50 mm/h', 'rain 50 mm/h'), ha='center', va='center')
    c.plot(t, PET / 24.0 * t, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('PET × 時間(2 mm/h)', 'PET × time (2 mm/h)'))
    c.plot(t, et[:, 1] / AREA * 1e3, color=F.SERIES[0], lw=1.6, marker='o', ms=3, label=T('蒸発散の総量', 'total ET'))
    c.plot(t, np.array(ev['ev_surface_m3']) / AREA * 1e3, color=F.SERIES[1], lw=1.2, label=T('うち地表水から', 'of which from surface water'))
    c.plot(t, np.array(ev['ev_gw_m3']) / AREA * 1e3, color=F.SERIES[2], lw=1.2, label=T('うち地下水から', 'of which from groundwater'))
    c.axvline(0.5, color=F.TEXT2, lw=0.8, ls=(0, (1, 2)))
    F.note(c, 0.55, 4.6, T('判定は 0.5 h から', 'judged from 0.5 h'), ha='left', va='center')
    ep = list(csv.DictReader(open(os.path.join(HERE, 'result_pond', 'evap.csv'))))[-1]
    v = [float(ep[k]) / AREA * 1e3 for k in ('ev_surface_m3', 'ev_pond_m3', 'ev_gw_m3', 'ev_total_m3')]
    F.note(c, 3.96, 0.25, T('ため池の構成の 4 h の値: 地表水 %.2f + ため池 %.2f\n+ 地下水 %.2f = %.2f mm' % tuple(v),
                            'pond case at 4 h: surface %.2f + ponds %.2f\n+ groundwater %.2f = %.2f mm' % tuple(v)),
           ha='right', va='bottom', fontsize=7.5)
    c.set_xlim(0, 4.0)
    c.set_ylim(0, 9.0)
    c.set_xlabel(T('時刻 (h)', 'time (h)'))
    c.set_ylabel(T('領域平均の蒸発散 (mm)', 'domain-mean ET (mm)'))
    c.set_title(T('(c) 蒸発散(param_evap。evap.csv)', '(c) Evapotranspiration (param_evap, evap.csv)'))
    c.legend(loc='upper left', bbox_to_anchor=(0.0, 0.88))
    F.grid(c)

    # (d) 判定の値と許容(対数)
    rows = judged()
    floor = 1e-17
    names = {1: T('1 雨の後の保存', '1 conservation'), 2: T('2 総水量 = 雨', '2 total = rain'),
             3: T('3 対照と一致', '3 match control'), 4: T('4 濃度 − 1', '4 concentration − 1'),
             5: T('5 台帳の閉合', '5 ledger closure'), 6: T('6 蒸発散 = PET×面積×時間', '6 ET = PET×area×time'),
             7: T('7 総水量+蒸発散 = 雨', '7 total + ET = rain')}
    yy = np.arange(len(rows))[::-1].astype(float)
    for y0, (item, lab, val, tol) in zip(yy, rows):
        d.plot([tol], [y0], marker='|', ms=14, mew=1.6, color=F.THEORY, zorder=3)
        d.plot([max(val, floor)], [y0], marker='o', ms=6, color=F.SERIES[0], mec='white', mew=0.6, zorder=4)
        if val < floor:
            F.note(d, floor * 2.5, y0, T('0(一致)', '0 (identical)'), va='center', fontsize=7)
    d.plot([], [], ls='none', marker='|', ms=10, mew=1.6, color=F.THEORY, label=T('許容', 'tolerance'))
    d.plot([], [], ls='none', marker='o', ms=6, color=F.SERIES[0], mec='white', label=T('判定の値', 'judged value'))
    d.set_xscale('log')
    d.set_xlim(3e-18, 1e-1)
    d.set_yticks(yy)
    d.set_yticklabels(['%s(%s)' % (names[i], lab) if T(1, 0) else '%s (%s)' % (names[i], lab) for i, lab, _, _ in rows],
                      fontsize=7.5)
    d.set_ylim(-0.7, len(rows) - 0.3)
    d.set_xlabel(T('相対のずれ(項目 4 は mg/L)', 'relative deviation (item 4 in mg/L)'))
    d.set_title(T('(d) 判定の値と許容', '(d) Judged values and tolerances'))
    d.legend(loc='lower right')
    F.grid(d, axis='x')
    fig.tight_layout()
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
