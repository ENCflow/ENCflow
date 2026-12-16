#!/usr/bin/env python3
"""test/vzzone の図: VZ の区画・共有柱・出口・雨の分布・基底流。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)・figs/result_checks.webp(判定の値)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param*.txt と data_vzzone/)から描く。結果図は ./Run.sh の結果(result・result_bflow)を読み、
受水セルの水深を検定(Check_vzzone.py)と同じ式で求めた値と比べる。判定の値の図は、検定の関数をそのまま回して
表示する値を集め、許容で割って並べる(受水セルの水深だけは、検定と同じ式で差を計算する)。
"""
import contextlib
import io
import math
import os
import re
import sys

import numpy as np
from matplotlib.colors import LinearSegmentedColormap, to_rgb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_vzzone as C  # noqa: E402

H = 3600.0
MMH = 3.6e6                     # m/s → mm/h
ZC = {1: F.SERIES[0], 2: F.SERIES[1], 3: F.SERIES[2]}      # 区画の色(全図で共通)
OC = {1: F.SERIES[3], 2: F.SERIES[4], 3: F.SERIES[5]}      # 受水セル O_a・O_b・O_c の色
ONAME = {1: 'O_a', 2: 'O_b', 3: 'O_c'}


def path(*p):
    return os.path.join(HERE, *p)


ASSIGN = re.compile(r'([A-Za-z_]\w*(?:\([^)]*\))?)\s*=')


def nml(fname):
    """param ファイルの代入(1 行に複数あってよい)を {名前: 値の並び} で返す(! 以降の注記は除く)。"""
    out = {}
    with open(path(fname), encoding='utf-8') as f:
        for line in f:
            s = line.split('!')[0]
            ms = list(ASSIGN.finditer(s))
            for k, m in enumerate(ms):
                end = ms[k + 1].start() if k + 1 < len(ms) else len(s)
                val = s[m.end():end].strip().rstrip(',')
                try:
                    out[m.group(1).replace(' ', '')] = [float(v) for v in val.replace(',', ' ').split()]
                except ValueError:
                    out[m.group(1).replace(' ', '')] = val.strip("'")
    return out


def raster(fname):
    with open(path('data_vzzone', fname)) as f:
        return np.array([[float(v) for v in line.split()] for line in f if line.split()])


def kosugi_k(psi, p, c):
    """小杉式の透水係数 (mm/h)。p は nml の辞書、c は柱の番号。"""
    ks, psim, sig = p['vz_ks_mmh(%d)' % c][0], p['vz_psim(%d)' % c][0], p['vz_sigma(%d)' % c][0]
    if psi >= 0:
        return ks
    x = (math.log(-psi) - math.log(-psim)) / sig
    q = lambda v: 0.5 * math.erfc(v / math.sqrt(2.0))
    return ks * math.sqrt(q(x)) * q(x + sig) ** 2


def psi_of_k(k, p, c):
    lo, hi = -50.0, -1e-9
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if kosugi_k(mid, p, c) < k:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def rain_steps(table, tmax_min):
    tm = np.arange(0, tmax_min + 1)
    return tm, np.interp(tm, [r[0] for r in table], [r[1] for r in table])


def table_of(p):
    rows, k = [], 1
    while 'prval(1:2,%d)' % k in p:
        rows.append(p['prval(1:2,%d)' % k])
        k += 1
    return rows


def tint(color, a):
    r, g, b = to_rgb(color)
    return (1 - a + a * r, 1 - a + a * g, 1 - a + a * b)


def zones(res):
    """vz_zone.csv を {区画: 配列} と見出しで返す。"""
    hz, z = C.read_csv(path(res, 'vz_zone.csv'))
    z = np.array(z)
    return hz, {k: z[z[:, hz.index('zone')] == k] for k in (1, 2, 3)}


def probe_diff(res):
    """受水セルの水深 − 期待値(検定の (a) と同じ式。10 分ごとの全記録)。"""
    hz, zz = zones(res)
    it, ivs = hz.index('time(s)'), hz.index('vsurface(m3)')
    out = {}
    for k in (1, 2, 3):
        pr = np.array(C.read_probe(path(res, 'probes', 'probe%04d.csv' % k)))
        t = pr[1:, 1] * 60.0
        v1 = np.interp(t, zz[1][:, it], zz[1][:, ivs])
        v2 = np.interp(t, zz[2][:, it], zz[2][:, ivs])
        R = np.array([C.rain_total(tt) for tt in t])
        exp_ = {1: R + (0.6 * v1 + v2) / C.A, 2: R + 0.4 * v1 / C.A, 3: R}[k]
        out[k] = (t, pr[1:, 3], exp_)
    return out


# ---------------------------------------------------------------- 配置図
def setup():
    p = nml('param.txt')
    pb = nml('param_bflow.txt')
    mask = raster('mask.txt')
    zone = raster('zone.txt')
    sd = raster('sd.txt')
    pm = raster('prmap.txt')
    ny, nx = mask.shape
    dx = p['dx'][0]

    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 3, width_ratios=[1.1, 1.25, 0.9], hspace=0.45, wspace=0.32)
    a = fig.add_subplot(gs[:, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])
    d = fig.add_subplot(gs[1, 1])
    e = fig.add_subplot(gs[1, 2])

    def xy(i, j):           # セル (i, j)(1 始まり、行 1 が北)の左下の座標
        return (i - 1) * dx, (ny - j) * dx

    # (a) 平面: 区画・受水セル・出口
    for j in range(1, ny + 1):
        for i in range(1, nx + 1):
            x0, y0 = xy(i, j)
            if mask[j - 1, i - 1] == 0:
                F.rect(a, x0, y0, dx, dx, '#f3f3f1', ec='white', lw=1.0)
            elif zone[j - 1, i - 1] > 0:
                F.rect(a, x0, y0, dx, dx, tint(ZC[int(zone[j - 1, i - 1])], 0.28), ec='white', lw=1.0)
            else:
                F.rect(a, x0, y0, dx, dx, F.WATER, ec='white', lw=1.0)
    cells = {}
    for k in (1, 2, 3):
        ij = p['pbxy(:,%d)' % k]
        cells[k] = (int(ij[0]), int(ij[1]))
        x0, y0 = xy(*cells[k])
        a.text(x0 + dx / 2, y0 + dx / 2, ONAME[k].replace('_', ''), ha='center', va='center', fontsize=8,
               color=F.TEXT)
    zinfo = {}
    for k in (1, 2, 3):
        jj = np.where((zone == k).any(axis=1))[0]
        col = int(p['vz_zone_col(%d)' % k][0])
        dd = sd[zone == k]
        zinfo[k] = (jj, col)
        yc = (ny - (jj.min() + jj.max()) / 2 - 1) * dx + dx / 2
        rng = '%.4g' % dd.min() if dd.min() == dd.max() else T('%.4g〜%.4g', '%.4g–%.4g') % (dd.min(), dd.max())
        F.label(a, 2.5 * dx, yc, T('区画 %d(柱 %d)\n%d セル、土層厚 %s m' % (k, col, len(dd), rng),
                                   'zone %d (column %d)\n%d cells, soil depth %s m' % (k, col, len(dd), rng)),
                ha='center', va='center')
    # 出口(配分率)。区画 2 → O_a は受水セルの列の外側を回して描く(区画 1 の矢印と交差しないように)
    w1 = p['vz_out_w(1:2,1)']

    def zone_y(z):
        jj = zinfo[z][0]
        return (ny - (jj.min() + jj.max()) / 2 - 1) * dx + dx / 2

    xa, ya = xy(*cells[1])
    xb_, yb = xy(*cells[2])
    for (x1, y1), rad in (((xa, ya + dx * 0.5), -0.3), ((xb_, yb + dx * 0.5), 0.3)):
        a.annotate('', xy=(x1, y1), xytext=(4.6 * dx, zone_y(1)),
                   arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.4, mutation_scale=10,
                                   connectionstyle='arc3,rad=%g' % rad, shrinkA=0, shrinkB=0))
    F.label(a, 5.45 * dx, ya + dx * 0.55, '%.1f' % w1[0], ha='center', va='bottom')
    F.label(a, 5.45 * dx, yb + dx * 0.45, '%.1f' % w1[1], ha='center', va='top')
    y2 = zone_y(2)
    xr = xa + dx + 0.45 * dx
    a.plot([4.6 * dx, xr, xr], [y2, y2, ya + dx * 0.5], color=F.FLOW, lw=1.4, solid_joinstyle='round')
    F.arrow(a, (xr, ya + dx * 0.5), (xa + dx, ya + dx * 0.5))
    F.label(a, xr + 0.6, y2 + 1.5 * dx, '1.0', ha='left', va='center')
    y3 = zone_y(3)
    F.arrow(a, (4.6 * dx, y3), (xr, y3))
    F.label(a, xr + 0.6, y3, T('系外', 'out of\nthe system'), ha='left', va='center')
    F.note(a, 0, -3, T('列 6 と灰色のセルは領域外。O_a・O_b・O_c は\n周りを領域外に囲まれた受水セル(地表水は動かない)。\nO_c は雨だけを受ける対照。区画 3 は柱 1 を区画 1 と共有',
                       'Column 6 and the grey cells are outside the domain.\nO_a, O_b and O_c are receiving cells surrounded by\noutside cells (surface water does not move). O_c gets\nonly rain (control). Zone 3 shares column 1 with zone 1'),
           ha='left', va='top')
    F.dim(a, (0, ny * dx + 3), (dx, ny * dx + 3), 'Δ = 10 m', offset=(0, 2.5))
    a.set_xlim(-1, nx * dx + 16)
    a.set_ylim(-26, ny * dx + 9)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面と出口の配分率', '(a) Plan and outlet weights'))

    # (b) 2 本の柱の透水係数(凡例に初期の定常解 ψ0 も書く)
    psi = -np.logspace(-3.0, 1.5, 300)
    for cno in (1, 2):
        kk = [kosugi_k(v, p, cno) for v in psi]
        q0 = p['vz_q0_mmh(%d)' % cno][0]
        p0 = psi_of_k(q0, p, cno)
        b.plot(-psi, kk, color=F.SERIES[cno - 1], lw=1.6,
               label=T('柱 %d: Ks = %g mm/h\nψm = %g m、σ = %g\nq0 = %g mm/h、ψ0 = %.3f m',
                       'column %d: Ks = %g mm/h\nψm = %g m, σ = %g\nq0 = %g mm/h, ψ0 = %.3f m') % (
                   cno, p['vz_ks_mmh(%d)' % cno][0], p['vz_psim(%d)' % cno][0], p['vz_sigma(%d)' % cno][0],
                   q0, p0))
        b.plot([-p0], [q0], marker='o', ms=5, color=F.SERIES[cno - 1], mec='white', zorder=5)
    F.note(b, 0.46, 2.5, T('● 初期条件の ψ0\n(K(ψ0) = q0)', '● initial ψ0\n(K(ψ0) = q0)'),
           ha='left', va='center', fontsize=7.5)
    b.set_xscale('log')
    b.set_yscale('log')
    b.set_xlim(1e-3, 30)
    b.set_ylim(1e-5, 300)
    b.set_xlabel('−ψ (m)')
    b.set_ylabel(T('透水係数 K (mm/h)', 'conductivity K (mm/h)'))
    F.grid(b)
    b.legend(loc='lower left', fontsize=7)
    b.set_title(T('(b) 2 本の柱の小杉式(深さ 3 m)', '(b) Kosugi model of the 2 columns'))

    # (c) 降雨(全セル一様)
    tt = p['tt'][0]
    tm, rr = rain_steps(table_of(p), tt / 60)
    c.fill_between(tm / 60, 0, rr, step='post', color=F.WATER, lw=0)
    c.step(tm / 60, rr, where='post', color=F.WATER_LINE, lw=1.2)
    total = C.rain_total(tt) * 1000
    F.note(c, 3.5, 40, T('全セル一様\n合計 %.1f mm\n(基本・dup・保存 →\n再開・bflow)' % total,
                         'uniform on all cells\ntotal %.1f mm\n(base, dup, save/\nrestart, bflow)' % total),
           ha='left', va='center', color=F.TEXT)
    F.note(c, 3.5, 10, T('最初の 1 時間は 1 mm/h', '1 mm/h in the first hour'), ha='left', va='center')
    c.set_xlim(0, tt / H)
    c.set_ylim(0, 60)
    c.set_xticks(np.arange(0, tt / H + 1, 2))
    c.set_xlabel(T('時刻 (h)', 'time (h)'))
    c.set_ylabel(T('雨 (mm/h)', 'rain (mm/h)'))
    F.grid(c, 'y')
    c.set_title(T('(c) 降雨', '(c) Rainfall'))

    # (d) avg・strictfail の雨の分布(mm/day。時系列の倍率を掛ける)
    cmap = LinearSegmentedColormap.from_list('pr', ['#eef5fd', '#7fb2ec'])
    for j in range(1, ny + 1):
        for i in range(1, nx + 1):
            x0, y0 = xy(i, j)
            if mask[j - 1, i - 1] == 0:
                F.rect(d, x0, y0, dx, dx, '#f3f3f1', ec='white', lw=1.0)
                continue
            v = pm[j - 1, i - 1]
            F.rect(d, x0, y0, dx, dx, cmap((v - 10) / 28), ec='white', lw=1.0)
            d.text(x0 + dx / 2, y0 + dx / 2, '%g' % v, ha='center', va='center', fontsize=7, color=F.TEXT)
    for jb in (3, 5):           # 区画の境
        d.plot([0, 5 * dx], [(ny - jb) * dx] * 2, color=F.WALL, lw=1.2)
    for k in (1, 2, 3):
        jj = zinfo[k][0]
        yc = (ny - (jj.min() + jj.max()) / 2 - 1) * dx + dx / 2
        F.note(d, -1.5, yc, T('区画 %d' % k, 'zone %d' % k), ha='right', va='center', color=F.TEXT)
    F.note(d, 0, -3, T('strictfail も同じ雨。区画ごと・柱ごとの\n平均はどれも 24 mm/day(= 1 mm/h)',
                       'strictfail uses the same rain. Every zone\nand column mean is 24 mm/day (= 1 mm/h)'),
           ha='left', va='top')
    d.set_xlim(-14, nx * dx + 1)
    d.set_ylim(-14, ny * dx + 1)
    d.set_aspect('equal')
    d.axis('off')
    d.set_title(T('(d) avg の雨の分布 (mm/day)', '(d) Rain map of avg (mm/day)'))

    # (e) bflow の基底流(区分線形。範囲外は端の値を保持)
    s1 = [tuple(pb['vz_base(:,%d,1)' % k]) for k in range(1, 5)]
    s3 = [tuple(float(v) for v in line.split()[:2]) for line in open(path('data_vzzone', pb['fn_vz_base(3)']))
          if line.split()]
    for zno, s in ((1, s1), (3, s3)):
        tx = [0.0] + [q[0] for q in s] + [tt / 60]
        qy = [s[0][1]] + [q[1] for q in s] + [s[-1][1]]
        e.plot(np.array(tx) / 60, qy, color=ZC[zno], lw=1.6,
               label=T('区画 %d%s' % (zno, '(namelist)' if zno == 1 else '(base3.txt)'),
                       'zone %d %s' % (zno, '(namelist)' if zno == 1 else '(base3.txt)')))
        e.plot([q[0] / 60 for q in s], [q[1] for q in s], ls='none', marker='o', ms=4, color=ZC[zno], mec='white')
    e.plot([0, tt / H], [0, 0], color=ZC[2], lw=1.2, ls=(0, (3, 2)), label=T('区画 2(なし)', 'zone 2 (none)'))
    F.note(e, 1.75, 4.3, T('90 分に 2 → 4 mm/h の段差', 'step 2 → 4 mm/h at 90 min'), ha='left', va='center')
    e.set_xlim(0, tt / H)
    e.set_ylim(-0.3, 4.6)
    e.set_xticks(np.arange(0, tt / H + 1, 2))
    e.set_xlabel(T('時刻 (h)', 'time (h)'))
    e.set_ylabel(T('基底流 (mm/h)', 'baseflow (mm/h)'))
    F.grid(e)
    e.legend(loc='center right', bbox_to_anchor=(1.0, 0.68), fontsize=7.5)
    e.set_title(T('(e) bflow の区画の基底流', '(e) Zone baseflow of bflow'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果図
def result():
    p = nml('param.txt')
    fig, ax = F.figure(2, 2, 11.0, 7.4, gridspec_kw=dict(hspace=0.38, wspace=0.22))
    a, b, c, d = ax.ravel()
    tt = p['tt'][0]

    # (a) 受水セルの水深
    pdif = probe_diff('result')
    for k in (1, 2, 3):
        t, h, e = pdif[k]
        a.plot(t / H, h, color=OC[k], lw=1.5, label=T('%s の計算' % ONAME[k], '%s computed' % ONAME[k]))
        a.plot(t[2::3] / H, e[2::3], ls='none', marker='o', ms=4, mfc='white', mec=F.THEORY, mew=0.9,
               label=T('雨 + 配分どおりの移送量', 'rain + distributed transfers') if k == 1 else None)
    a.set_xlim(0, tt / H)
    a.set_ylim(0, 1.0)
    a.set_xticks(np.arange(0, tt / H + 1, 2))
    a.set_xlabel(T('時刻 (h)', 'time (h)'))
    a.set_ylabel(T('受水セルの水深 (m)', 'depth in the receiving cell (m)'))
    F.grid(a)
    hh, ll = a.get_legend_handles_labels()
    order = [0, 2, 3, 1]            # 計算の 3 本のあとに期待値
    a.legend([hh[i] for i in order], [ll[i] for i in order], loc='upper left', fontsize=7.5)
    a.set_title(T('(a) 受水セルの水深(基本)', '(a) Depth in the receiving cells (base)'))

    # (b) 区画の排水の速さ
    hz, zz = zones('result')
    it, ivd, iar = hz.index('time(s)'), hz.index('vdrain(m3)'), hz.index('area(m2)')
    tm, rr = rain_steps(table_of(p), tt / 60)
    b.fill_between(tm / 60, 0, rr, step='post', color=F.WATER, lw=0, label=T('雨', 'rain'))
    for k in (1, 2, 3):
        t = zz[k][:, it]
        rate = np.diff(np.concatenate([[0.0], zz[k][:, ivd]])) / 600.0 / zz[k][0, iar] * MMH
        b.step(np.concatenate([[0.0], t]) / H, np.concatenate([[rate[0]], rate]), where='pre', color=ZC[k], lw=1.4,
               label=T('区画 %d(柱 %d)' % (k, int(p['vz_zone_col(%d)' % k][0])),
                       'zone %d (column %d)' % (k, int(p['vz_zone_col(%d)' % k][0]))))
    b.set_xlim(0, tt / H)
    b.set_ylim(0, 20)
    b.set_xticks(np.arange(0, tt / H + 1, 2))
    b.set_xlabel(T('時刻 (h)', 'time (h)'))
    b.set_ylabel(T('区画の排水 (mm/h)', 'zone drainage (mm/h)'))
    F.grid(b)
    b.legend(loc='center right', bbox_to_anchor=(1.0, 0.6), fontsize=7.5)
    F.note(b, 3.2, 18.6, T('雨は 50 mm/h(軸の外)', 'rain is 50 mm/h (off the axis)'), ha='left', va='center')
    b.set_title(T('(b) 区画の排水の速さ(10 分ごとの差分)', '(b) Zone drainage rates (10-min differences)'))

    # (c) 累積の基底流と厳密な積分
    from fractions import Fraction
    pb = nml('param_bflow.txt')
    s1 = [tuple(pb['vz_base(:,%d,1)' % k]) for k in range(1, 5)]
    s3 = [tuple(float(v) for v in line.split()[:2]) for line in open(path('data_vzzone', pb['fn_vz_base(3)']))
          if line.split()]
    hb, zb = zones('result_bflow')
    ib = hb.index('vbase(m3)')
    tf = np.linspace(0, tt, 361)
    for k, s in ((1, s1), (2, None), (3, s3)):
        t = zb[k][:, it]
        c.plot(t[::2] / H, zb[k][::2, ib] / zb[k][0, iar] * 1000, ls='none', marker='o', ms=4, color=ZC[k],
               mec='white', mew=0.6, label=T('区画 %d の計算' % k, 'zone %d computed' % k))
        if s is not None:
            ex = [float(C.base_integral(s, Fraction(float(v)))) / 3.6e6 * 1000 for v in tf]
            c.plot(tf / H, ex, color=F.THEORY, lw=0.9, label=T('厳密な積分', 'exact integral') if k == 1 else None)
    c.set_xlim(0, tt / H)
    c.set_xticks(np.arange(0, tt / H + 1, 2))
    c.set_xlabel(T('時刻 (h)', 'time (h)'))
    c.set_ylabel(T('累積の基底流 (mm)', 'cumulative baseflow (mm)'))
    F.grid(c)
    hh, ll = c.get_legend_handles_labels()
    order = [0, 2, 3, 1]            # 計算の 3 区画のあとに厳密な積分
    c.legend([hh[i] for i in order], [ll[i] for i in order], loc='upper left', fontsize=7.5)
    c.set_title(T('(c) bflow の累積の基底流(区画の面積で割る)', '(c) Cumulative baseflow of bflow (per zone area)'))

    # (d) 受水セルの水深と期待値の差(判定は最後の記録だけ)
    F.band(d, -1.5e-2, 1.5e-2)
    for res, mk, lab in (('result', 'o', T('基本', 'base')), ('result_bflow', 'x', 'bflow')):
        dd = probe_diff(res)
        for k in (1, 2, 3):
            t, h, e = dd[k]
            d.plot(t / H, (h - e) * 1e3, ls='none', marker=mk, ms=3.5 if mk == 'o' else 4, color=OC[k],
                   mec='white' if mk == 'o' else OC[k], mew=0.4 if mk == 'o' else 0.9,
                   label='%s (%s)' % (ONAME[k], lab))
    d.axhline(0, color=F.TEXT2, lw=0.6)
    d.set_xlim(0, tt / H + 0.3)
    d.set_ylim(-0.02, 0.02)
    d.set_xticks(np.arange(0, tt / H + 1, 2))
    d.set_xlabel(T('時刻 (h)', 'time (h)'))
    d.set_ylabel(T('計算 − 期待値 (mm)', 'computed − expected (mm)'))
    F.grid(d)
    hh, ll = d.get_legend_handles_labels()
    order = [0, 3, 1, 4, 2, 5]      # 列 = 受水セル、行 = 基本 / bflow
    d.legend([hh[i] for i in order], [ll[i] for i in order], loc='lower left', ncol=3, fontsize=7)
    F.note(d, 0.2, 0.0175, T('灰色の帯 = 許容 ±1.5e-5 m(判定は最後の記録だけ)',
                              'grey band = tolerance ±1.5e-5 m (checked at the last record only)'),
           ha='left', va='center', color=F.TEXT)
    F.note(d, 0.2, 0.0115, T('プローブの出力は 5 桁(1e-5 m)なので、差は ±5e-6 m の丸め',
                              'probes are printed with 5 decimals (1e-5 m): ±5e-6 m rounding'),
           ha='left', va='center')
    d.set_title(T('(d) 受水セルの水深 − 期待値(10 分ごと)', '(d) Receiving-cell depth − expected (every 10 min)'))
    F.save(fig, 'result.webp')


# ---------------------------------------------------------------- 判定の値
NUM = re.compile(r'[-+]?\d\.\d+e[-+]\d+')


def check_lines(func, *args):
    """Check_vzzone.py の検定関数を回し、ok / FAIL の行を返す(検定はケース直下からの相対パスで読む)。"""
    buf = io.StringIO()
    cwd = os.getcwd()
    os.chdir(HERE)
    try:
        with contextlib.redirect_stdout(buf):
            func(*args)
    finally:
        os.chdir(cwd)
    return [s for s in buf.getvalue().splitlines() if s.startswith('  ok') or s.startswith('  FAIL')]


def value(lines, keys, k=-1):
    v = [float(NUM.findall(s)[k]) for s in lines if all(key in s for key in keys)]
    return max(v)


def fmt_tol(t):
    return ('%.1e' % t).replace('.0e', 'e')


def checks():
    tend = 43200.0
    base = check_lines(C.check_base, 'result')
    avg = check_lines(C.check_avg, 'result_avg')
    bfl = check_lines(C.check_bflow, 'result', 'result_bflow')
    bbase = check_lines(C.check_base, 'result_bflow')
    others = check_lines(C.check_dup, 'result', 'result_dup') + \
        check_lines(C.check_restart, 'result', 'result_restart') + \
        check_lines(C.check_restart, 'result_bflow', 'result_bflow_restart')
    fails = [s for s in base + avg + bfl + bbase + others if s.startswith('  FAIL')]

    def probes(res):
        dd = probe_diff(res)
        return [(T('(a) %s の水深 − 期待値' % ONAME[k], '(a) %s depth − expected' % ONAME[k]),
                 abs(dd[k][1][-1] - dd[k][2][-1]), 1.5e-5) for k in (1, 2, 3)]

    def basic(lines, res):
        return probes(res) + [
            (T('(b) 地表水の総量', '(b) surface water volume'), value(lines, ['(b)']), 1e-12),
            (T('(c) S_total の台帳', '(c) S_total ledger'), value(lines, ['(c)']), 1e-12 + C.MB_RATE * tend),
            (T('(d) 区画の収支残差(予算比)', '(d) zone residual (budget ratio)'), value(lines, ['(d)']), 1.0)]

    items = [
        (T('基本', 'base'), basic(base, 'result')),
        ('avg', [(T('区画 %d の入力' % k, 'input of zone %d' % k), value(avg, ['zone %d input' % k]), 1e-12)
                 for k in (1, 2, 3)] +
         [(T('S_total の台帳', 'S_total ledger'), value(avg, ['Log S_total']), 1e-12 + C.MB_RATE * tend)]),
        ('bflow', [(T('(e) 累積の基底流 − 厳密な積分', '(e) cumulative baseflow − exact'), value(bfl, ['(e) cumulative']), 1e-12),
                   (T('(g) 出口 = 排水 + 基底流', '(g) outlet = drainage + baseflow'), value(bfl, ['(g)']), 1e-13)]
         + basic(bbase, 'result_bflow')),
    ]
    floor = 1e-10
    rows = [(g, name, v, tol) for g, its in items for name, v, tol in its]
    n = len(rows)
    fig, ax = F.figure(1, 1, 11.0, 4.9)
    F.band(ax, floor / 3, 1.0, axis='x')
    ax.axvline(1.0, color=F.THEORY, lw=0.9)
    F.note(ax, 1.15, n - 0.6, T('許容(灰色の帯が合格の範囲)', 'tolerance (grey band: pass)'), ha='left', va='center',
           color=F.TEXT)
    y = np.arange(n)[::-1]
    prev = None
    for yy, (g, name, v, tol) in zip(y, rows):
        r = v / tol
        if v == 0.0:
            ax.plot([floor], [yy], marker='o', ms=6, mfc='white', mec=F.SERIES[0], mew=1.3, ls='none', zorder=5)
            F.note(ax, floor * 1.6, yy, T('0(完全一致)', '0 (exact)'), ha='left', va='center', color=F.TEXT)
        else:
            ax.plot([floor / 3, r], [yy, yy], color=F.SERIES[0], lw=0.8, alpha=0.5)
            ax.plot([r], [yy], marker='o', ms=6, color=F.SERIES[0], mec='white', mew=0.8, ls='none', zorder=5)
            txt = '%.2e / %s' % (v, fmt_tol(tol)) if tol != 1.0 else '%.2e' % v
            if r > 0.05:
                F.label(ax, r / 1.6, yy, txt, ha='right', va='center', fontsize=7.5)
            else:
                F.note(ax, r * 1.6, yy, txt, ha='left', va='center', color=F.TEXT, fontsize=7.5)
        if g != prev:
            ax.axhline(yy + 0.5, color=F.GRID, lw=0.8)
            ax.text(-0.36, yy, g, transform=ax.get_yaxis_transform(), ha='left', va='center', fontsize=8.5,
                    color=F.TEXT)
            prev = g
    ax.set_yticks(y)
    ax.set_yticklabels([r[1] for r in rows], fontsize=8)
    ax.set_xscale('log')
    ax.set_xlim(floor / 3, 30)
    ax.set_ylim(-0.7, n - 0.3)
    ax.tick_params(axis='y', length=0)
    ax.set_xlabel(T('判定の値 / 許容(対数。数字は「値 / 許容」。予算比の項目は値そのものが比)',
                    'check value / tolerance (log). Labels: value / tolerance; the budget-ratio items are ratios already'))
    F.grid(ax, 'x')
    ax.set_title(T('Check_vzzone.py の判定の値(すべて許容の内%s。dup・保存 → 再開・(f) は一致の判定で、図にない)'
                   % ('' if not fails else '。不合格あり'),
                   'Check values of Check_vzzone.py (all within the tolerance%s; dup, save/restart and (f) are identity checks, not shown)'
                   % ('' if not fails else '; FAILURES')))
    F.save(fig, 'result_checks.webp')


if __name__ == '__main__':
    setup()
    result()
    checks()
