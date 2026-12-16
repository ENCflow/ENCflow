#!/usr/bin/env python3
"""test/icevap の図: 降雨遮断・蒸発散の既定値の同値検定(最小入力と既定値の明示)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param_<tag>.txt・param_<tag>x.txt・data_icevap/z.txt)から描く。最小入力で省く既定値は、
param_<tag>x.txt にだけ書いてある値を数える。結果図は ./Run.sh の画面の記録(Screen.log)と結果
(result_<tag>/・result_<tag>x/ の Log.txt・H0001.txt、構成 g の evap.csv)を読む。理論の線は、既定値
(param_<tag>x.txt に明示した値)から計算する。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

TAGS = 'efg'
NAME = {'e': T('e 固定遮断率', 'e fixed interception ratio'),
        'f': T('f 初期損失', 'f initial loss'),
        'g': T('g 一定蒸発散', 'g constant evapotranspiration')}
COL = dict(zip(TAGS, F.SERIES))
UNIT = {'ic_alpha': '', 'ic_smax_mm': ' mm', 'evap0': ' mm/day'}


def nml(path):
    """param ファイルの (グループ, 名前) → 値の文字列(コメントを除く)。"""
    out, grp = {}, None
    for line in open(path, encoding='utf-8'):
        s = line.split('!')[0].strip()
        if not s:
            continue
        if s.startswith('&'):
            grp = s[1:].strip()
        elif s == '/':
            grp = None
        elif grp and '=' in s:
            k, v = s.split('=', 1)
            out[(grp, k.strip())] = v.strip().strip("'")
    return out


def par(tag):
    return nml(os.path.join(HERE, 'param_%s.txt' % tag))


def explicit(tag):
    """param_<tag>x.txt にだけある値(既定値の明示)の一覧 [(名前, 値)]。"""
    mini, full = par(tag), par(tag + 'x')
    return [(k[1], float(v)) for k, v in full.items() if k not in mini]


def given(tag):
    """両方の入力に書く、モデルの選択と外力・初期の値。"""
    p = par(tag)
    out = []
    for (grp, name), v in p.items():
        if name in ('f_icmodel', 'f_evmodel'):
            out.append('%s = %s' % (name, v))
    if ('list_precip', 'prval(1:2,1)') in p:
        out.append(T('雨 %g mm/h(一様・一定)', 'rain %g mm/h (uniform, steady)') % rain_mmh(p))
    else:
        out.append(T('初期水深 h0 = %g m', 'initial depth h0 = %g m') % float(p[('list_initial', 'h0')]))
    return out


def rain_mmh(p):
    return float(p[('list_precip', 'prval(1:2,1)')].split(',')[1])


def read_log(tag):
    """Log.txt の (時刻 s, S m)。"""
    rows = []
    for line in open(os.path.join(HERE, 'result_%s' % tag, 'Log.txt'), encoding='utf-8'):
        q = line.split()
        if len(q) > 3 and q[0].count(':') == 2:
            h, m, s = q[0].split(':')
            rows.append((int(h) * 3600 + int(m) * 60 + float(s), float(q[2])))
    return np.array(rows)


def read_evap(tag):
    """evap.csv の (時刻 s, 累積蒸発量 m3)。"""
    d = np.genfromtxt(os.path.join(HERE, 'result_%s' % tag, 'evap.csv'), delimiter=',', names=True)
    return d['time_s'], d['ev_total_m3']


def screen_lines():
    """Screen.log の run ごとの既定値の行: {run: [(名前, 表示値, default か)]}。"""
    runs, cur = {}, None
    for line in open(os.path.join(HERE, 'Screen.log'), encoding='utf-8', errors='replace'):
        m = re.match(r'reading list_sysparam in param_(\w+)\.txt', line)
        if m:
            cur = m.group(1)
            runs.setdefault(cur, [])
            continue
        m = re.match(r'\s*(?:intercept|evap): (\w+) = (\S+)', line)
        if cur and m and m.group(1) in UNIT:
            runs[cur].append((m.group(1), float(m.group(2)), line.rstrip().endswith('(default)')))
    return runs


def num(v):
    return '%g' % v


def setup():
    pe, pg = par('e'), par('g')
    nx, ny = int(pe[('list_geoinfo', 'nx')]), int(pe[('list_geoinfo', 'ny')])
    dx = float(pe[('list_geoinfo', 'dx')])
    h0 = float(pg[('list_initial', 'h0')])
    rain = rain_mmh(pe)
    tt = float(pe[('list_sysparam', 'tt')])
    z = np.loadtxt(os.path.join(HERE, 'data_icevap', 'z.txt'))
    slope = (z[0, 0] - z[0, -1]) / ((nx - 1) * dx)

    fig = F.plt.figure(figsize=(11.0, 8.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.0], width_ratios=[1.0, 1.15], hspace=0.32, wspace=0.16)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, :])

    # (a) 平面: 閉じた一様斜面
    F.rect(a, 0, 0, nx * dx, ny * dx, F.GROUND, zorder=0)
    xc = (np.arange(nx) + 0.5) * dx
    yc = (np.arange(ny) + 0.5) * dx
    a.contour(xc, yc[::-1], z, levels=np.arange(0.5, 4.0, 0.5), colors=F.GROUND_LINE, linewidths=0.6)
    for lev in np.arange(0.5, 4.0, 0.5):
        xl = np.interp(-lev, -z[0], xc)
        F.note(a, xl, ny * dx + 0.6, '%.1f' % lev, ha='center', va='bottom', fontsize=7)
    F.note(a, nx * dx + 0.6, ny * dx + 0.6, 'm', ha='left', va='bottom', fontsize=7)
    F.rect(a, 0, 0, nx * dx, ny * dx, 'none', ec=F.WALL, lw=2.4, zorder=5)
    F.arrow(a, (14, 10.5), (26, 10.5), color=F.FLOW)
    F.label(a, 20, 12.6, T('下り勾配', 'downslope'), ha='center', va='bottom')
    F.label(a, 20, 6.2, T('e・f: 全セルに雨 %g mm/h(初めは乾いている)' % rain,
                          'e, f: rain of %g mm/h on every cell (initially dry)' % rain), ha='center', va='center')
    F.label(a, 20, 3.4, T('g: 全セルに初期水深 %g cm(雨なし)' % (h0 * 100),
                          'g: initial depth %g cm in every cell (no rain)' % (h0 * 100)), ha='center', va='center')
    F.dim(a, (0, -2.2), (nx * dx, -2.2), '%g m (%d %s)' % (nx * dx, nx, T('セル', 'cells')))
    F.dim(a, (-2.2, 0), (-2.2, ny * dx), '%g m' % (ny * dx), rotation=90)
    F.note(a, nx * dx / 2, -3.6, T('太線: 閉じた壁(4 辺とも)。細線: 地盤高の等高線',
                                   'thick line: closed walls on all 4 sides; thin lines: ground contours'),
           ha='center', va='top')
    a.set_xlim(-4.5, nx * dx + 2)
    a.set_ylim(-5.6, ny * dx + 2.4)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面(Δx = Δy = %g m)' % dx, '(a) Plan (Δx = Δy = %g m)' % dx))

    # (b) 縦断: 地盤・雨(e・f)・初期の水(g)
    zr = z[0]
    xs, zs = F.steps(xc, zr)
    zmin = -0.6
    b.fill_between(xs, zmin, zs, color=F.GROUND, lw=0, zorder=1)
    b.plot(xs, zs, color=F.GROUND_LINE, lw=0.9, zorder=3)
    b.plot(xs, zs + h0, color=F.WATER_LINE, lw=1.4, zorder=4)
    for xw in (0.0, nx * dx):
        b.plot([xw, xw], [zmin, zr.max() + 1.0], color=F.WALL, lw=2.4, zorder=5)
    for xa in np.arange(4.0, nx * dx, 6.0):
        ztop = np.interp(xa, xc, zr)
        F.arrow(b, (xa, ztop + 0.95), (xa, ztop + 0.35), color=F.FLOW, lw=1.0)
    F.label(b, 25.0, np.interp(25.0, xc, zr) + 1.15, T('e・f: 雨 %g mm/h(0〜%g s)' % (rain, tt),
                                                        'e, f: rain %g mm/h (0–%g s)' % (rain, tt)),
            ha='left', va='bottom')
    b.annotate(T('g: 水面(初期水深 %g cm)' % (h0 * 100), 'g: water surface (initial depth %g cm)' % (h0 * 100)),
               xy=(7.5, np.interp(7.5, xc, zr) + h0), xytext=(1.0, 1.2), ha='left', va='center', fontsize=8,
               color=F.TEXT, bbox=dict(fc='white', ec='none', pad=0.6, alpha=0.85), zorder=10,
               arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.7, shrinkA=0, shrinkB=1))
    F.note(b, nx * dx - 0.8, zr.max() + 0.75, T('勾配 %.1f' % slope, 'slope %.1f' % slope), ha='right')
    F.note(b, nx * dx - 0.8, -0.35, T('水は斜面を下り、東の壁際にたまる',
                                      'the water runs down and collects at the east wall'), ha='right', va='center')
    b.set_xlim(-1.5, nx * dx + 1.5)
    b.set_ylim(zmin, zr.max() + 1.1)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 縦断(どの行も同じ。両端は壁)', '(b) Long section (every row is the same; walls at both ends)'))
    F.grid(b)

    # (c) 構成ごとの仕組みと値
    c.set_xlim(0, 3)
    c.set_ylim(0, 1)
    c.axis('off')
    c.set_title(T('(c) 3 つの構成の仕組みと値(縮尺なし)', '(c) Mechanism and values of the 3 configurations (not to scale)'))
    head = {'e': T('e 固定遮断率(f_icmodel = 1)', 'e fixed interception ratio (f_icmodel = 1)'),
            'f': T('f 初期損失(f_icmodel = 2)', 'f initial loss (f_icmodel = 2)'),
            'g': T('g 一定蒸発散(f_evmodel = 1)', 'g constant evapotranspiration (f_evmodel = 1)')}
    for k, tag in enumerate(TAGS):
        x0 = k + 0.04
        F.label(c, x0, 0.98, head[tag], ha='left', va='top', fontsize=8.5, bbox=None)
        w, gtop = 0.30, 0.22
        F.rect(c, x0, 0.08, w, gtop - 0.08, F.GROUND, ec=F.GROUND_LINE, lw=0.6)
        F.note(c, x0 + w / 2, 0.13, T('地表', 'ground'), ha='center', va='center', fontsize=7)
        if tag == 'e':
            F.rect(c, x0, 0.52, w, 0.07, F.HIGH, ec=F.GROUND_LINE, lw=0.6)
            F.note(c, x0 + w / 2, 0.555, T('遮断', 'interception'), ha='center', va='center', fontsize=7)
            F.arrow(c, (x0 + w / 2, 0.84), (x0 + w / 2, 0.60), color=F.FLOW, lw=1.4)
            F.note(c, x0 + w / 2 + 0.02, 0.76, 'R', ha='left', va='center', fontsize=8, color=F.TEXT)
            F.arrow(c, (x0 + w / 2, 0.51), (x0 + w / 2, gtop + 0.01), color=F.FLOW, lw=1.4)
            F.note(c, x0 + w / 2 + 0.02, 0.36, '(1 − α) R', ha='left', va='center', fontsize=8, color=F.TEXT)
            F.arrow(c, (x0 + 0.02, 0.52), (x0 - 0.03, 0.43), color=F.TEXT2, lw=1.0)
            F.note(c, x0 - 0.02, 0.40, T('損失 αR', 'loss αR'), ha='left', va='top', fontsize=7.5)
        elif tag == 'f':
            bx, by, bw, bh = x0 + 0.04, 0.44, w - 0.08, 0.17
            c.plot([bx, bx, bx + bw, bx + bw], [by + bh, by, by, by + bh], color=F.GROUND_LINE, lw=1.0)
            F.rect(c, bx, by, bw, bh * 0.7, F.WATER, ec='none')
            F.note(c, bx + bw / 2, by + bh * 0.35, r'$S_c \leq S_\mathrm{max}$', ha='center', va='center', fontsize=8,
                   color=F.TEXT)
            F.arrow(c, (bx + bw * 0.3, 0.86), (bx + bw * 0.3, by + bh * 0.75), color=F.FLOW, lw=1.4)
            F.note(c, bx + bw * 0.3 + 0.02, 0.79, 'R', ha='left', va='center', fontsize=8, color=F.TEXT)
            F.arrow(c, (bx + bw, by + bh * 0.95), (bx + bw + 0.03, gtop + 0.01), color=F.FLOW, lw=1.2)
            F.note(c, bx + bw + 0.045, 0.36, T('満杯の後は\n素通し R', 'after filling\nall of R'),
                   ha='left', va='center', fontsize=7.5)
        else:
            F.rect(c, x0, gtop, w, 0.06, F.WATER, ec=F.WATER_LINE, lw=0.6)
            F.note(c, x0 + w / 2, gtop + 0.03, 'h', ha='center', va='center', fontsize=7.5, color=F.TEXT)
            for xa in (x0 + 0.07, x0 + w / 2, x0 + w - 0.07):
                F.arrow(c, (xa, gtop + 0.08), (xa, 0.52), color=F.TEXT2, lw=1.2)
            F.note(c, x0 + w / 2, 0.56, T('蒸発 E(h > 0 のセル)', 'evaporation E (cells with h > 0)'),
                   ha='center', va='bottom', fontsize=7.5)
        # 値の一覧
        y = 0.84
        for n, v in explicit(tag):
            F.label(c, x0 + w + 0.06, y, '%s = %s%s' % (n, num(v), UNIT.get(n, '')), ha='left', va='top',
                    fontsize=7.8, bbox=dict(fc=F.WINDOW, ec='none', pad=0.8))
            y -= 0.075
        for s in given(tag):
            F.label(c, x0 + w + 0.06, y, s, ha='left', va='top', fontsize=7.8, bbox=None)
            y -= 0.075
    F.label(c, 0.04, -0.02, T('黄色の地: 最小入力で省く既定値(Run.sh が "(default)" の表示を数える)。地なし: 両方の入力に書く値',
                             'yellow box: default omitted from the minimal input (Run.sh counts the "(default)" lines); '
                             'plain: given in both inputs'),
            ha='left', va='top', bbox=dict(fc=F.WINDOW, ec='none', pad=0.8))
    F.note(c, 0.04, -0.085,
           T('どの構成も地下水・流出の境界はなく、水は領域の中にとどまる(遮断した雨と蒸発した水だけが出ていく)',
             'no groundwater and no outflow boundary in any configuration: water stays in the domain '
             '(only intercepted rain and evaporated water leave)'),
           ha='left', va='top')
    F.save(fig, 'setup.webp')


def result():
    pex, pfx, pgx = par('ex'), par('fx'), par('gx')
    R = rain_mmh(pex) / 3.6e6                                    # m/s
    alpha = float(pex[('list_intercept_fixed', 'ic_alpha')])
    smax = float(pfx[('list_intercept_initloss', 'ic_smax_mm')]) / 1000.0
    E = float(pgx[('list_evap', 'evap0')]) / 1000.0 / 86400.0    # m/s
    h0 = float(pgx[('list_initial', 'h0')])
    nx, ny = int(pgx[('list_geoinfo', 'nx')]), int(pgx[('list_geoinfo', 'ny')])
    dx, dy = float(pgx[('list_geoinfo', 'dx')]), float(pgx[('list_geoinfo', 'dy')])
    area = nx * ny * dx * dy
    tt = float(pgx[('list_sysparam', 'tt')])
    tc = np.linspace(0.0, tt, 301)

    fig, ax = F.figure(2, 2, width=11.0, height=8.2)
    a, b, c, d = ax[0, 0], ax[0, 1], ax[1, 0], ax[1, 1]

    # (a) 遮断の 2 構成: 領域平均の貯留 S と理論
    a.plot(tc, R * tc * 1e3, color=F.TEXT2, lw=1.0, ls=(0, (1, 2)), label=T('遮断なし Rt', 'no interception Rt'))
    a.plot(tc, (1 - alpha) * R * tc * 1e3, color=F.THEORY, lw=1.0, ls=(0, (5, 2)),
           label=T('理論 e: (1 − α)Rt', 'theory e: (1 − α)Rt'))
    a.plot(tc, np.maximum(R * tc - smax, 0.0) * 1e3, color=F.THEORY, lw=1.0, ls=(0, (5, 2, 1, 2)),
           label=T(r'理論 f: max(Rt − $S_\mathrm{max}$, 0)', r'theory f: max(Rt − $S_\mathrm{max}$, 0)'))
    dmax = 0.0
    for tag, th in (('e', lambda t: (1 - alpha) * R * t), ('f', lambda t: np.maximum(R * t - smax, 0.0))):
        L, Lx = read_log(tag), read_log(tag + 'x')
        a.plot(L[:, 0], L[:, 1] * 1e3, ls='none', color=COL[tag], marker='o', ms=5, label=NAME[tag], zorder=3)
        a.plot(Lx[:, 0], Lx[:, 1] * 1e3, ls='none', marker='o', ms=10, mfc='none', mec=COL[tag], mew=1.0, zorder=4)
        dmax = max(dmax, np.abs(L[:, 1] - th(L[:, 0])).max())
        F.note(a, L[-1, 0] + 12, L[-1, 1] * 1e3 + (0.12 if tag == 'e' else -0.12), '%.2f mm' % (L[-1, 1] * 1e3),
               ha='left', va='center', clip_on=False)
    F.note(a, tt + 12, R * tt * 1e3, '%.2f mm' % (R * tt * 1e3), ha='left', va='center', clip_on=False)
    a.plot([], [], ls='none', marker='o', ms=8, mfc='none', mec=F.TEXT2, label=T('白抜きの印: 明示の run', 'open markers: explicit run'))
    F.note(a, 0.98 * tt, 0.4, T('Log の S と理論の差の最大 %.0e m\n(Log は 14 桁)' % dmax,
                                'largest |S − theory| in Log: %.0e m\n(Log has 14 digits)' % dmax),
           ha='right', va='bottom')
    a.set_xlim(0, tt)
    a.set_ylim(0, R * tt * 1e3 * 1.08)
    a.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    a.set_ylabel(T('領域平均の貯留 S (mm)', 'domain-mean storage S (mm)'))
    a.set_title(T('(a) 遮断の構成 e・f: 貯留 S(Log.txt)', '(a) Interception, e and f: storage S (Log.txt)'))
    a.legend(loc='upper left', fontsize=7.5)
    F.grid(a)

    # (b) 蒸発散の構成 g: 累積蒸発量(evap.csv)・収支(Log.txt)・全セルが濡れているときの理論
    t, V = read_evap('g')
    tx, Vx = read_evap('gx')
    L = read_log('g')
    b.plot(tc, E * tc * 1e3, color=F.THEORY, lw=1.0, ls=(0, (5, 2)), label=T('理論(全セルが濡れている): Et', 'theory (all cells wet): Et'))
    b.plot(t, V / area * 1e3, color=COL['g'], lw=1.4, marker='o', ms=3.5, label=T('evap.csv: 累積蒸発量 / 面積', 'evap.csv: cumulative evaporation / area'), zorder=3)
    b.plot(tx, Vx / area * 1e3, ls='none', marker='o', ms=7, mfc='none', mec=COL['g'], mew=0.9, zorder=4,
           label=T('白抜きの印: 明示の run', 'open markers: explicit run'))
    b.plot(L[:, 0], (h0 - L[:, 1]) * 1e3, ls='none', marker='D', ms=6, mfc='none', mec=F.TEXT, mew=1.0, zorder=5,
           label=T('Log.txt: h0 − S(閉じた領域の収支)', 'Log.txt: h0 − S (closed-domain balance)'))
    F.note(b, tt + 12, E * tt * 1e3 + 0.0012, T('%.5f mm\n(理論)', '%.5f mm\n(theory)') % (E * tt * 1e3),
           ha='left', va='center', clip_on=False)
    F.note(b, tt + 12, V[-1] / area * 1e3 - 0.0014, '%.5f mm\n(%.1f %%)' % (V[-1] / area * 1e3, 100 * V[-1] / (E * area * tt)),
           ha='left', va='center', clip_on=False)
    b.set_xlim(0, tt)
    b.set_ylim(0, E * tt * 1e3 * 1.08)
    b.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    b.set_ylabel(T('累積蒸発量(水深換算)(mm)', 'cumulative evaporation as depth (mm)'))
    b.set_title(T('(b) 蒸発散の構成 g: 累積蒸発量', '(b) Evapotranspiration, g: cumulative evaporation'))
    b.legend(loc='upper left', fontsize=7.5)
    F.grid(b)
    # 差し込み: 1 分ごとの蒸発の速さをセル数に換算(1 セル = Δx Δy の面積が E で蒸発)
    ins = b.inset_axes([0.60, 0.10, 0.37, 0.30])
    ncell = np.diff(V) / (E * np.diff(t) * dx * dy)
    ins.step(t[1:], ncell, where='pre', color=COL['g'], lw=1.2)
    ins.axhline(nx * ny, color=F.THEORY, lw=0.8, ls=(0, (5, 2)))
    ins.set_xlim(0, tt)
    ins.set_ylim(nx * ny - 32, nx * ny + 8)
    ins.tick_params(labelsize=7)
    ins.set_title(T('蒸発しているセルの数(1 分ごと)', 'evaporating cells (per minute)'), fontsize=7.5)
    F.grid(ins)

    # (c) 900 s の水深の縦断(行の平均。対数軸)
    xc = (np.arange(nx) + 0.5) * dx
    floor = 1e-4
    for tag in TAGS:
        h = np.loadtxt(os.path.join(HERE, 'result_%s' % tag, 'H0001.txt'))
        hx = np.loadtxt(os.path.join(HERE, 'result_%sx' % tag, 'H0001.txt'))
        m, mx = h.mean(axis=0), hx.mean(axis=0)
        pos = m > 0
        c.plot(xc, np.where(pos, m, np.nan), color=COL[tag], lw=1.3, label=NAME[tag], zorder=3)
        c.plot(xc[mx > 0], mx[mx > 0], ls='none', marker='o', ms=4, mfc='none', mec=COL[tag], mew=0.8, zorder=4)
        if (~pos).any():
            c.plot(xc[~pos], np.full((~pos).sum(), floor * 1.25), ls='none', marker='v', ms=6, color=COL[tag], zorder=4)
            F.note(c, xc[~pos].mean(), floor * 1.6, T('g: 出力の桁で 0\n(列 %d〜%d)' % (np.where(~pos)[0][0] + 1, np.where(~pos)[0][-1] + 1),
                                                       'g: 0 at the output digits\n(columns %d–%d)' % (np.where(~pos)[0][0] + 1, np.where(~pos)[0][-1] + 1)),
                   ha='right', va='bottom', fontsize=7.5)
    c.plot([], [], ls='none', marker='o', ms=4, mfc='none', mec=F.TEXT2, label=T('白抜きの印: 明示の run', 'open markers: explicit run'))
    F.note(c, 2.0, 2e-3 * 1.6, T('斜面に薄い膜が残る', 'thin films remain on the slope'), ha='left', va='bottom', fontsize=7.5)
    F.note(c, 33.0, 0.5, T('東の壁際の池', 'pond at the east wall'), ha='right', va='center', fontsize=7.5)
    c.set_yscale('log')
    c.set_xlim(0, nx * dx)
    c.set_ylim(floor, 1.0)
    c.set_xlabel(T('x (m)(右が下流の壁)', 'x (m) (the downstream wall is on the right)'))
    c.set_ylabel(T('水深 (m)', 'depth (m)'))
    c.set_title(T('(c) 900 s の水深(H0001.txt の行の平均。対数軸)', '(c) Depth at 900 s (row mean of H0001.txt; log axis)'))
    c.legend(loc='upper left', fontsize=7.5)
    F.grid(c)

    # (d) "(default)" の行数: 最小入力の run と明示の run、期待値(param_<tag>x.txt の明示値の数)
    runs = screen_lines()
    yy = np.arange(len(TAGS))[::-1].astype(float)
    total, expect, allok = 0, 0, True
    for y0, tag in zip(yy, TAGS):
        lines = runs.get(tag, [])
        linesx = runs.get(tag + 'x', [])
        exp = dict(explicit(tag))
        ndef = sum(1 for _, _, isdef in lines if isdef)
        ndefx = sum(1 for _, _, isdef in linesx if isdef)
        ok = all(abs(v - exp.get(n, np.nan)) <= 5e-5 * max(1.0, abs(v)) for n, v, _ in lines + linesx)
        allok = allok and ok and len(lines) == len(exp) and len(linesx) == len(exp)
        d.barh(y0 + 0.17, ndef, height=0.3, color=F.SERIES[0], label=T('最小入力の run', 'minimal input') if tag == 'e' else None)
        d.barh(y0 - 0.17, max(ndefx, 0.02), height=0.3, color=F.SERIES[1],
               label=T('既定値を明示した run', 'explicit defaults') if tag == 'e' else None)
        d.plot([len(exp)] * 2, [y0 - 0.38, y0 + 0.38], color=F.THEORY, lw=1.6,
               label=T('期待(明示した既定値の数)', 'expected (number of explicit defaults)') if tag == 'e' else None)
        shown = ', '.join('%s = %s%s' % (n, num(v), UNIT[n]) for n, v, isdef in lines if isdef)
        F.note(d, ndef + 0.05, y0 + 0.17, '%d  (%s)' % (ndef, shown), va='center', fontsize=7.5)
        F.note(d, max(ndefx, 0.02) + 0.05, y0 - 0.17, '%d' % ndefx, va='center', fontsize=7.5)
        total += ndef
        expect += len(exp)
    d.set_yticks(yy)
    d.set_yticklabels(list(TAGS))
    d.set_xlim(0, 3.2)
    d.set_xticks([0, 1, 2, 3])
    d.set_ylim(-0.8, len(TAGS) + 0.2)
    d.set_xlabel(T('"(default)" の行数', 'number of "(default)" lines'))
    d.set_ylabel(T('構成', 'configuration'))
    d.set_title(T('(d) 既定値の表示(合計 %d、期待 %d)' % (total, expect),
                  '(d) Defaults displayed (total %d, expected %d)' % (total, expect)))
    if allok:
        F.note(d, 3.15, -0.62, T('明示の run も同じ値を "(default)" なしで表示',
                                 'the explicit runs print the same values without "(default)"'),
               ha='right', va='center', fontsize=7.5)
    d.legend(loc='upper right', fontsize=7.5)
    F.grid(d, axis='x')
    fig.tight_layout()
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
