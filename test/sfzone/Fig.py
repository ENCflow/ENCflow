#!/usr/bin/env python3
"""test/sfzone の図: 貯留関数法の区画のタンク・出口・雨・基底流と、解析解・参照解との比較。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)・figs/result_checks.webp(判定の値)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param*.txt と data_sfzone/)から描く。結果図は ./Run.sh の結果(result・result_<構成>)を読み、
参照解(線形貯留の厳密解・細かい刻みの RK4・遅らせた雨・蒸発散のなぞり・有効雨量の閉じた形)は Check_sfzone.py の
関数で計算する。判定の値の図は、検定の関数をそのまま回して表示する値を集め、許容で割って並べる(受水セルの水深と
有効雨量の閉じた形だけは、検定と同じ式で値を計算する)。
"""
import contextlib
import io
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
import Check_sfzone as C  # noqa: E402

H = 3600.0
ZC = {1: F.SERIES[0], 2: F.SERIES[1], 3: F.SERIES[2]}      # 区画の色(全図で共通)
ONAME = {1: 'O_a', 2: 'O_b', 3: 'O_c'}
NSTEP = 8640                    # 12 h / 5 s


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
    with open(path('data_sfzone', fname)) as f:
        return np.array([[float(v) for v in line.split()] for line in f if line.split()])


def table_of(p):
    rows, k = [], 1
    while 'prval(1:2,%d)' % k in p:
        rows.append(p['prval(1:2,%d)' % k])
        k += 1
    return rows


def rain_steps_plot(table, tmax_min):
    tm = np.arange(0, tmax_min + 1)
    return tm, np.interp(tm, [r[0] for r in table], [r[1] for r in table])


def tint(color, a):
    r, g, b = to_rgb(color)
    return (1 - a + a * r, 1 - a + a * g, 1 - a + a * b)


def zones(res):
    """sfm_zone.csv を {区画: 配列} と見出しで返す。"""
    hz, z = C.read_csv(path(res, 'sfm_zone.csv'))
    z = np.array(z)
    return hz, {k: z[z[:, hz.index('zone')] == k] for k in sorted(set(z[:, hz.index('zone')].astype(int)))}


def reference(rates, lag=None):
    """区画ごとの参照解(各ステップ末の S [m]。区画 2 は線形貯留の厳密解、ほかは RK4)。lag は区画ごとのステップ数。"""
    out = {}
    for z in (1, 2, 3):
        k, p, q0 = C.TANK[z]
        r = C.lagged(rates, lag[z], q0) if lag else rates
        out[z] = np.array(C.linear_storage(k, q0, r) if p == 1.0 else C.reference_storage(k, p, q0, r))
    return out


def probe_diff(res):
    """受水セルの水深 − 期待値(検定の (a) と同じ式。最後の記録)。"""
    hz, zz = zones(res)
    iv = hz.index('vsurface(m3)')
    R = C.rain_total(zz[1][-1, hz.index('time(s)')])
    v1, v2 = zz[1][-1, iv], zz[2][-1, iv]
    exp_ = {1: R + (0.6 * v1 + v2) / C.A, 2: R + 0.4 * v1 / C.A, 3: R}
    return {k: C.read_probe(path(res, 'probes', 'probe%04d.csv' % k))[-1][3] - exp_[k] for k in (1, 2, 3)}


def closed_form(R, a1, smax, a2):
    rf = smax / a1
    return (1.0 - a1) * np.minimum(R, rf) + (1.0 - a2) * np.maximum(R - rf, 0.0)


# ---------------------------------------------------------------- 配置図
def setup():
    p = nml('param.txt')
    pb = nml('param_bflow.txt')
    pm_ = nml('param_mosaic.txt')
    mask = raster('mask.txt')
    zone = raster('zone.txt')
    pm = raster('prmap.txt')
    vzm = raster(pm_['fn_vz_zone'])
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

    def zone_y(z):
        jj = np.where((zone == z).any(axis=1))[0]
        return (ny - (jj.min() + jj.max()) / 2 - 1) * dx + dx / 2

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
        a.text(x0 + dx / 2, y0 + dx / 2, ONAME[k].replace('_', ''), ha='center', va='center', fontsize=8, color=F.TEXT)
    for k in (1, 2, 3):
        kk, pp, q0 = p['sfm_k(%d)' % k][0], p['sfm_p(%d)' % k][0], p['sfm_q0_mmh(%d)' % k][0]
        n = int((zone == k).sum())
        q0s = T('q0 = %g mm/h' % q0, 'q0 = %g mm/h' % q0) if q0 > 0 else T('q0 = 0(乾いた状態)', 'q0 = 0 (dry)')
        F.label(a, 2.5 * dx, zone_y(k), T('区画 %d(%d セル)\nK = %g、P = %g\n%s' % (k, n, kk, pp, q0s),
                                          'zone %d (%d cells)\nK = %g, P = %g\n%s' % (k, n, kk, pp, q0s)),
                ha='center', va='center', fontsize=7.5)
    # 構成 mosaic で VZ の区画になる範囲(破線)
    jv = np.where((vzm > 0).any(axis=1))[0]
    iv = np.where((vzm > 0).any(axis=0))[0]
    F.rect(a, iv.min() * dx, (ny - jv.max() - 1) * dx, (iv.max() - iv.min() + 1) * dx, (jv.max() - jv.min() + 1) * dx,
           'none', ec=F.TEXT2, lw=1.0, ls=(0, (3, 2)), zorder=4)
    # 出口(配分率)。区画 2 → O_a は受水セルの列の外側を回して描く(区画 1 の矢印と交差しないように)
    w1 = p['sfm_out_w(1:2,1)']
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
    F.note(a, 0, -3, T('列 6 と灰色のセルは領域外。O_a・O_b・O_c は\n周りを領域外に囲まれた受水セル(地表水は動かない)。\n'
                       'O_c は雨だけを受ける対照。破線の範囲は、構成 mosaic\nでは VZ の区画(系外流出)',
                       'Column 6 and the grey cells are outside the domain.\nO_a, O_b and O_c are receiving cells surrounded by\n'
                       'outside cells (surface water does not move). O_c gets\nonly rain (control). The dashed area is a VZ zone\n'
                       '(outflow out of the system) in configuration mosaic'),
           ha='left', va='top')
    F.dim(a, (0, ny * dx + 3), (dx, ny * dx + 3), 'Δ = 10 m', offset=(0, 2.5))
    a.set_xlim(-1, nx * dx + 16)
    a.set_ylim(-30, ny * dx + 9)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面・タンク・出口の配分率', '(a) Plan, tanks and outlet weights'))

    # (b) 3 つのタンクの貯留と流出強度の関係
    q = np.logspace(-2, 2, 200)
    for k in (1, 2, 3):
        kk, pp, q0 = p['sfm_k(%d)' % k][0], p['sfm_p(%d)' % k][0], p['sfm_q0_mmh(%d)' % k][0]
        b.plot(q, kk * q ** pp, color=ZC[k], lw=1.6,
               label=T('区画 %d: S = %g q^%g' % (k, kk, pp), 'zone %d: S = %g q^%g' % (k, kk, pp)))
        if q0 > 0:
            b.plot([q0], [kk * q0 ** pp], marker='o', ms=5, color=ZC[k], mec='white', zorder=5)
        b.plot([10.0], [kk * 10.0 ** pp], marker='s', ms=5, mfc='white', mec=F.THEORY, mew=1.0, zorder=5)
    F.note(b, 0.012, 160, T('● 初期の q0(区画 3 は 0)\n□ 定常 r = 10 mm/h の S = K r^P',
                            '● initial q0 (0 in zone 3)\n□ steady S = K r^P at r = 10 mm/h'),
           ha='left', va='center', fontsize=7.5)
    b.set_xscale('log')
    b.set_yscale('log')
    b.set_xlim(1e-2, 100)
    b.set_ylim(0.1, 600)
    b.set_xlabel(T('流出強度 q (mm/h)', 'outflow rate q (mm/h)'))
    b.set_ylabel(T('貯留 S (mm)', 'storage S (mm)'))
    F.grid(b)
    b.legend(loc='lower right', fontsize=7.5)
    b.set_title(T('(b) 3 つのタンクの貯留関数', '(b) Storage functions of the 3 tanks'))

    # (c) 降雨(全セル一様)と、ほかの外力
    tt = p['tt'][0]
    tm, rr = rain_steps_plot(table_of(p), tt / 60)
    c.fill_between(tm / 60, 0, rr, step='post', color=F.WATER, lw=0)
    c.step(tm / 60, rr, where='post', color=F.WATER_LINE, lw=1.2)
    total = C.rain_total(tt) * 1000
    F.note(c, 3.5, 44, T('全セル一様\n合計 %.1f mm' % total, 'uniform on all cells\ntotal %.1f mm' % total),
           ha='left', va='center', color=F.TEXT)
    F.note(c, 3.5, 26, T('steady・et_steady:\n10 mm/h を 48 h\net・et_steady:\n可能蒸発散 2 mm/h',
                         'steady, et_steady:\n10 mm/h for 48 h\net, et_steady: potential\nevapotranspiration 2 mm/h'),
           ha='left', va='center', fontsize=7.5)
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
        F.note(d, -1.5, zone_y(k), T('区画 %d' % k, 'zone %d' % k), ha='right', va='center', color=F.TEXT)
    F.note(d, 0, -3, T('strictfail も同じ雨。区画ごとの平均は\nどれも 24 mm/day(= 1 mm/h)',
                       'strictfail uses the same rain. Every\nzone mean is 24 mm/day (= 1 mm/h)'),
           ha='left', va='top')
    d.set_xlim(-14, nx * dx + 1)
    d.set_ylim(-14, ny * dx + 1)
    d.set_aspect('equal')
    d.axis('off')
    d.set_title(T('(d) avg の雨の分布 (mm/day)', '(d) Rain map of avg (mm/day)'))

    # (e) bflow の基底流(区分線形。範囲外は端の値を保持)
    s1 = [tuple(pb['sfm_base(:,%d,1)' % k]) for k in range(1, 5)]
    s3 = [tuple(float(v) for v in line.split()[:2]) for line in open(path('data_sfzone', pb['fn_sfm_base(3)']))
          if line.split()]
    for zno, s in ((1, s1), (3, s3)):
        tx = [0.0] + [q_[0] for q_ in s] + [tt / 60]
        qy = [s[0][1]] + [q_[1] for q_ in s] + [s[-1][1]]
        e.plot(np.array(tx) / 60, qy, color=ZC[zno], lw=1.6,
               label=T('区画 %d%s' % (zno, '(namelist)' if zno == 1 else '(base3.txt)'),
                       'zone %d %s' % (zno, '(namelist)' if zno == 1 else '(base3.txt)')))
        e.plot([q_[0] / 60 for q_ in s], [q_[1] for q_ in s], ls='none', marker='o', ms=4, color=ZC[zno], mec='white')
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
    tt = p['tt'][0]
    rates = C.rain_steps(NSTEP)
    tstep = np.arange(NSTEP + 1) * C.DT
    ref = reference(rates)
    fig, ax = F.figure(2, 3, 11.0, 7.0, gridspec_kw=dict(hspace=0.42, wspace=0.32))
    a, b, c, d, e, f = ax.ravel()

    hz, zz = zones('result')
    it, iS, iq = hz.index('time(s)'), hz.index('S(mm)'), hz.index('q(mm/h)')

    # (a) 貯留(基本)と参照解
    for k in (1, 2, 3):
        a.plot(zz[k][:, it] / H, zz[k][:, iS], color=ZC[k], lw=1.5, label=T('区画 %d' % k, 'zone %d' % k))
        sel = np.arange(0, NSTEP + 1, 360)
        a.plot(tstep[sel] / H, ref[k][sel] * 1000, ls='none', marker='o', ms=3.8, mfc='white', mec=F.THEORY, mew=0.9,
               label=T('参照解', 'reference') if k == 1 else None)
    t1 = 11400.0
    a.axvline(t1 / H, color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    F.note(a, t1 / H + 0.6, 77, T('← 以後は逓減の解析解とも比べる', '← also the analytic recession from here'),
           ha='left', va='center', fontsize=7.5)
    a.set_xlim(0, tt / H)
    a.set_ylim(0, 80)
    a.set_xticks(np.arange(0, tt / H + 1, 2))
    a.set_xlabel(T('時刻 (h)', 'time (h)'))
    a.set_ylabel(T('貯留 S (mm)', 'storage S (mm)'))
    F.grid(a)
    hh, ll = a.get_legend_handles_labels()
    order = [0, 2, 3, 1]            # 3 区画のあとに参照解
    a.legend([hh[i] for i in order], [ll[i] for i in order], loc='center right', bbox_to_anchor=(1.0, 0.6), fontsize=7)
    a.set_title(T('(a) 貯留(基本)', '(a) Storage (base)'))

    # (b) 流出強度(基本と遅れ時間)
    tm, rr = rain_steps_plot(table_of(p), tt / 60)
    b.fill_between(tm / 60, 0, rr, step='post', color=F.WATER, lw=0, label=T('雨', 'rain'))
    hl, zl = zones('result_lag')
    pl = nml('param_lag.txt')
    for k in (1, 2, 3):
        b.plot(zz[k][:, it] / H, zz[k][:, iq], color=ZC[k], lw=1.5, label=T('区画 %d' % k, 'zone %d' % k))
    for k in (1, 2, 3):
        b.plot(zl[k][:, it] / H, zl[k][:, iq], color=ZC[k], lw=1.2, ls=(0, (3, 2)),
               label=T('lag(T_L = %g・%g・%g h)' % tuple(C.NLAG[z] * C.DT / H for z in (1, 2, 3)),
                       'lag (T_L = %g, %g, %g h)' % tuple(C.NLAG[z] * C.DT / H for z in (1, 2, 3))) if k == 1 else None)
    assert abs(pl['sfm_tl_h(1)'][0] - C.NLAG[1] * C.DT / H) < 1e-9
    b.set_xlim(0, tt / H)
    b.set_ylim(0, 55)
    b.set_xticks(np.arange(0, tt / H + 1, 2))
    b.set_xlabel(T('時刻 (h)', 'time (h)'))
    b.set_ylabel(T('流出強度 q (mm/h)', 'outflow rate q (mm/h)'))
    F.grid(b)
    b.legend(loc='upper right', fontsize=7)
    b.set_title(T('(b) 流出強度(実線 基本、破線 lag)', '(b) Outflow rate (solid base, dashed lag)'))

    # (c) 貯留の相対誤差(基本と dt_sfm = 60 s)
    hs, zs = zones('result_sync')
    F.band(c, 1e-12, 1e-4)
    for k in (1, 2, 3):
        n = np.rint(zz[k][:, it] / C.DT).astype(int)
        c.plot(zz[k][:, it] / H, np.abs(zz[k][:, iS] / 1000 / ref[k][n] - 1), color=ZC[k], lw=1.3,
               label=T('区画 %d(基本)' % k, 'zone %d (base)' % k))
    for k in (1, 2, 3):
        n = np.rint(zs[k][:, it] / C.DT).astype(int)
        c.plot(zs[k][:, it] / H, np.abs(zs[k][:, iS] / 1000 / ref[k][n] - 1), color=ZC[k], lw=1.0, ls=(0, (3, 2)),
               label=T('dt_sfm = 60 s', 'dt_sfm = 60 s') if k == 1 else None)
    for tol, txt in ((1e-6, T('区画 2(基本)', 'zone 2 (base)')), (1e-5, T('区画 1・3(基本)', 'zones 1, 3 (base)')),
                     (1e-4, 'dt_sfm = 60 s')):
        c.axhline(tol, color=F.THEORY, lw=0.8, ls=(0, (4, 2)))
        F.note(c, 12.25, tol, T('許容 %s\n%s' % (('%.0e' % tol).replace('e-0', 'e-'), txt),
                                'tolerance %s\n%s' % (('%.0e' % tol).replace('e-0', 'e-'), txt)),
               ha='left', va='center', fontsize=7, clip_on=False)
    c.set_yscale('log')
    c.set_xlim(0, tt / H)
    c.set_ylim(1e-11, 1e-3)
    c.set_xticks(np.arange(0, tt / H + 1, 2))
    c.set_xlabel(T('時刻 (h)', 'time (h)'))
    c.set_ylabel(T('|S / S_ref − 1|', '|S / S_ref − 1|'))
    F.grid(c)
    c.legend(loc='lower right', fontsize=6.8)
    c.set_title(T('(c) 貯留の相対誤差', '(c) Relative error of the storage'))

    # (d) 一定の雨 10 mm/h の定常(蒸発散なし・あり)
    hst, zst = zones('result_steady')
    het, zet = zones('result_et_steady')
    q3 = None
    lo, hi = 0.0, 10.0
    for _ in range(200):            # r = q + E S/S_lim、S = K q^P(区画 3。Check_sfzone.py と同じ)
        q3 = 0.5 * (lo + hi)
        if q3 + 2.0 * (20.0 * q3 ** 0.4) / 100.0 > 10.0:
            hi = q3
        else:
            lo = q3
    for k in (1, 2, 3):
        d.plot(zst[k][:, it] / H, zst[k][:, iq], color=ZC[k], lw=1.5, label=T('区画 %d' % k, 'zone %d' % k))
        d.plot(zet[k][:, it] / H, zet[k][:, iq], color=ZC[k], lw=1.2, ls=(0, (3, 2)))
    for yv, txt in ((10.0, T('r = 10', 'r = 10')), (8.0, T('r − E = 8(区画 1・2)', 'r − E = 8 (zones 1, 2)')),
                    (q3, T('%.3f(区画 3)' % q3, '%.3f (zone 3)' % q3))):
        d.axhline(yv, color=F.THEORY, lw=0.8)
        F.note(d, 47.5, yv + (0.18 if yv != 8.0 else -0.18), txt, ha='right', va='bottom' if yv != 8.0 else 'top',
               fontsize=7)
    F.note(d, 9.0, 1.0, T('実線 steady、破線 et_steady(可能蒸発散 2 mm/h)',
                          'solid: steady, dashed: et_steady\n(potential ET 2 mm/h)'), ha='left', va='center', fontsize=7)
    d.set_xlim(0, 48)
    d.set_ylim(0, 11)
    d.set_xticks(np.arange(0, 49, 8))
    d.set_xlabel(T('時刻 (h)', 'time (h)'))
    d.set_ylabel(T('流出強度 q (mm/h)', 'outflow rate q (mm/h)'))
    F.grid(d)
    d.legend(loc='center right', fontsize=7)
    d.set_title(T('(d) 一定の雨 10 mm/h(48 h)', '(d) Constant rain of 10 mm/h (48 h)'))

    # (e) 有効雨量(降雨遮断の 2 段の遮断率)と閉じた形
    R = np.cumsum(np.array(rates) * C.DT)
    tr = tstep[1:]
    e.plot(tr / H, R * 1000, color=F.THEORY, lw=0.9, ls=(0, (2, 2)), label=T('雨の積算 R', 'accumulated rain R'))
    for res, (a1, smax, a2), col, lab in (('result_ic', (0.5, 20.0, 0.0), F.SERIES[3], 'ic'),
                                          ('result_ic2', (1.0, 10.0, 0.3), F.SERIES[4], 'ic2')):
        e.plot(tr / H, closed_form(R, a1, smax / 1000, a2) * 1000, color=F.THEORY, lw=0.9,
               label=T('閉じた形', 'closed form') if lab == 'ic' else None)
        hi_, zi = zones(res)
        iv, ia = hi_.index('vin(m3)'), hi_.index('area(m2)')
        e.plot(zi[1][::3, it] / H, zi[1][::3, iv] / zi[1][0, ia] * 1000, ls='none', marker='o', ms=4, color=col,
               mec='white', mew=0.6, label=T('%s の計算' % lab, '%s computed' % lab))
    F.note(e, 3.6, 87, T('ic: a1 = 0.5、smax = 20 mm、a2 = 0\n(木村の f1 = 0.5・R_sa = 40 mm)',
                         'ic: a1 = 0.5, smax = 20 mm, a2 = 0\n(Kimura f1 = 0.5, R_sa = 40 mm)'),
           ha='left', va='bottom', fontsize=7)
    F.note(e, 3.6, 60, T('ic2: a1 = 1、smax = 10 mm、a2 = 0.3', 'ic2: a1 = 1, smax = 10 mm, a2 = 0.3'),
           ha='left', va='top', fontsize=7)
    e.set_xlim(0, tt / H)
    e.set_ylim(0, 110)
    e.set_xticks(np.arange(0, tt / H + 1, 2))
    e.set_xlabel(T('時刻 (h)', 'time (h)'))
    e.set_ylabel(T('累積 (mm)', 'cumulative (mm)'))
    F.grid(e)
    e.legend(loc='lower right', bbox_to_anchor=(1.0, 0.04), fontsize=6.8)
    e.set_title(T('(e) 有効雨量(区画の入力 / 面積)', '(e) Effective rain (zone input / area)'))

    # (f) タンクから引いた蒸発散(et)とステップごとのなぞり
    he, ze = zones('result_et')
    iev, ia = he.index('vevap(m3)'), he.index('area(m2)')
    for k in (1, 2, 3):
        kk, pp, q0 = C.TANK[k]
        el, nl = C.ET_ZONE[k]
        _, ev = C.replica_et(kk, pp, q0, C.lagged(rates, nl, q0) if nl > 0 else rates, el)
        sel = np.arange(0, NSTEP + 1, 120)
        f.plot(tstep[sel] / H, np.array(ev)[sel] * 1000, color=F.THEORY, lw=0.9,
               label=T('なぞり(進める → 引く)', 'replica (advance, then draw)') if k == 1 else None)
        f.plot(ze[k][::3, it] / H, ze[k][::3, iev] / ze[k][0, ia] * 1000, ls='none', marker='o', ms=3.8, color=ZC[k],
               mec='white', mew=0.6,
               label=T('区画 %d(S_lim = %s)' % (k, '%g mm' % (el * 1e3) if el > 0 else 'なし'),
                       'zone %d (S_lim = %s)' % (k, '%g mm' % (el * 1e3) if el > 0 else 'none')))
    f.plot([0, tt / H], [0, C.ET_E * tt * 1000], color=F.TEXT2, lw=0.8, ls=(0, (1, 2)),
           label=T('可能蒸発散 E t', 'potential E t'))
    f.set_xlim(0, tt / H)
    f.set_ylim(0, 26)
    f.set_xticks(np.arange(0, tt / H + 1, 2))
    f.set_xlabel(T('時刻 (h)', 'time (h)'))
    f.set_ylabel(T('累積の蒸発散 (mm)', 'cumulative ET (mm)'))
    F.grid(f)
    f.legend(loc='upper left', fontsize=6.8)
    f.set_title(T('(f) タンクから引いた蒸発散(et)', '(f) ET drawn from the tanks (et)'))
    F.save(fig, 'result.webp')


# ---------------------------------------------------------------- 判定の値
NUM = re.compile(r'[-+]?\d\.\d+e[-+]\d+')


def check_lines(func, *args):
    """Check_sfzone.py の検定関数を回し、ok / FAIL の行を返す(検定はケース直下からの相対パスで読む)。"""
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
    """keys をすべて含む行の、k 番目の e 表記の数値(行が複数なら最大)。"""
    v = [float(NUM.findall(s)[k]) for s in lines if all(key in s for key in keys)]
    if not v:
        raise KeyError(keys)
    return max(v)


def fmt_tol(t):
    return ('%.1e' % t).replace('.0e', 'e')


def draw_checks(ax, items, floor):
    rows = [(g, name, v, tol) for g, its in items for name, v, tol in its]
    n = len(rows)
    F.band(ax, floor / 3, 1.0, axis='x')
    ax.axvline(1.0, color=F.THEORY, lw=0.9)
    y = np.arange(n)[::-1]
    prev = None
    for yy, (g, name, v, tol) in zip(y, rows):
        r = v / tol
        if v == 0.0:
            ax.plot([floor], [yy], marker='o', ms=5.5, mfc='white', mec=F.SERIES[0], mew=1.2, ls='none', zorder=5)
            F.note(ax, floor * 1.7, yy, T('0(完全一致)', '0 (exact)'), ha='left', va='center', color=F.TEXT, fontsize=7)
        else:
            ax.plot([floor / 3, r], [yy, yy], color=F.SERIES[0], lw=0.8, alpha=0.5)
            ax.plot([r], [yy], marker='o', ms=5.5, color=F.SERIES[0], mec='white', mew=0.8, ls='none', zorder=5)
            txt = '%.2e / %s' % (v, fmt_tol(tol))
            if r > 1e-5:
                F.label(ax, r / 1.7, yy, txt, ha='right', va='center', fontsize=7)
            else:
                F.note(ax, r * 1.7, yy, txt, ha='left', va='center', color=F.TEXT, fontsize=7)
        if g != prev:
            ax.axhline(yy + 0.5, color=F.GRID, lw=0.8)
            ax.text(1.03, yy + 0.35, g, transform=ax.get_yaxis_transform(), ha='left', va='top', fontsize=8,
                    color=F.TEXT)
            prev = g
    ax.set_yticks(y)
    ax.set_yticklabels([r[1] for r in rows], fontsize=7.5)
    ax.set_xscale('log')
    ax.set_xlim(floor / 3, 3)
    ax.set_ylim(-0.7, n - 0.3)
    ax.tick_params(axis='y', length=0)
    F.grid(ax, 'x')
    return [r for r in rows]


def checks():
    base = check_lines(C.check_base, 'result')
    avg = check_lines(C.check_avg, 'result_avg')
    bfl = check_lines(C.check_bflow, 'result', 'result_bflow')
    syn = check_lines(C.check_sync, 'result', 'result_sync')
    psy = check_lines(C.check_partial, 'result_sync', 'result_psync_restart')
    lag = check_lines(C.check_lag, 'result', 'result_lag')
    lgs = check_lines(C.check_lag, 'result', 'result_lag_sync', 1e-4)
    lps = check_lines(C.check_partial, 'result_lag_sync', 'result_lag_prestart')
    et = check_lines(C.check_et, 'result_et')
    ets = check_lines(C.check_et_steady, 'result_et_steady')
    ic = check_lines(C.check_ic, 'result_ic', 0.5, 20.0, 0.0)
    ic2 = check_lines(C.check_ic, 'result_ic2', 1.0, 10.0, 0.3)
    icf = check_lines(C.check_ic, 'result_icfix', 0.3, 20.0, 0.3)
    std = check_lines(C.check_steady, 'result_steady')
    mos = check_lines(C.check_mosaic, 'result', 'result_mosaic')
    others = check_lines(C.check_restart, 'result', 'result_restart') + \
        check_lines(C.check_dflt, 'result', 'result_dflt', path('Screen_dflt.log'))
    every = base + avg + bfl + syn + psy + lag + lgs + lps + et + ets + ic + ic2 + icf + std + mos + others
    fails = [s for s in every if s.startswith('  FAIL')]

    pd = probe_diff('result')
    icv = []
    for res, (a1, smax, a2) in (('result_ic', (0.5, 20.0, 0.0)), ('result_ic2', (1.0, 10.0, 0.3)),
                                ('result_icfix', (0.3, 20.0, 0.3))):
        hi_, zi = zones(res)
        got = zi[1][-1, hi_.index('vin(m3)')] / zi[1][-1, hi_.index('area(m2)')]
        exp_ = float(closed_form(C.rain_total(zi[1][-1, hi_.index('time(s)')]), a1, smax / 1000, a2))
        icv.append(abs(got - exp_) / exp_)

    def lagrows(lines, tol, tag):
        return [(T('%s入力 = 遅れなし' % tag, '%sinput = no lag' % tag), value(lines, ['zone input vin']), 1e-12),
                (T('%s貯留 − 参照解' % tag, '%sstorage − reference' % tag), value(lines, ['for the lagged rain'], 0), tol),
                (T('%s流出 − 参照解' % tag, '%soutflow − reference' % tag), value(lines, ['for the lagged rain'], 1),
                 2 * tol),
                (T('%s移動中の水 vlag' % tag, '%sin-transit water vlag' % tag), value(lines, ['in-transit water']), 1e-12),
                (T('%s収支残差' % tag, '%sbalance residual' % tag), value(lines, ['zone water balance']), 1e-12),
                (T('%sS_total の台帳' % tag, '%sS_total ledger' % tag), value(lines, ['(lag) Log S_total']), 2e-12)]

    left = [
        (T('基本', 'base'), [
            (T('(0) 区画の入力', '(0) zone input'), value(base, ['(0)']), 1e-12),
            (T('(1) 区画 2 − 線形貯留の厳密解', '(1) zone 2 − exact linear reservoir'), value(base, ['(1)']), 1e-6),
            (T('(2) 区画 1・3 の貯留 − RK4', '(2) zones 1, 3 storage − RK4'), value(base, ['(2) zone'], 0), 1e-5),
            (T('(2) 区画 1・3 の流出 − RK4', '(2) zones 1, 3 outflow − RK4'), value(base, ['(2) zone'], 1), 2e-5),
            (T('(3) 逓減 − 解析解', '(3) recession − analytic'), value(base, ['(3) zone']), 1e-5),
            (T('(4) q 列 = (S/K)^(1/P)', '(4) column q = (S/K)^(1/P)'), value(base, ['(4)']), 1e-12),
            (T('(5) 収支残差', '(5) balance residual'), value(base, ['(5)']), 1e-12),
            (T('(a) 受水セルの水深 − 期待値', '(a) receiving-cell depth − expected'),
             max(abs(v) for v in pd.values()), 1.5e-5),
            (T('(b) 地表水の総量', '(b) surface water volume'), value(base, ['(b)']), 1e-12),
            (T('(c) S_total の台帳', '(c) S_total ledger'), value(base, ['(c)']), 2e-12)]),
        ('avg', [
            (T('区画の入力', 'zone input'), value(avg, ['zone-mean rainfall']), 1e-12),
            (T('S_total の台帳', 'S_total ledger'), value(avg, ['Log S_total']), 2e-12)]),
        ('bflow', [
            (T('(e) 累積の基底流 − 厳密な積分', '(e) cumulative baseflow − exact'), value(bfl, ['(e) cumulative']), 1e-12),
            (T('(g) 出口 = 流出 + 基底流', '(g) outlet = outflow + baseflow'), value(bfl, ['(g)']), 1e-13),
            (T('(h) S_total の台帳', '(h) S_total ledger'), value(bfl, ['(h)']), 2e-12)]),
        ('sync', [
            (T('貯留 − 参照解', 'storage − reference'), value(syn, ['synchronisation times']), 1e-4),
            (T('入力 = 毎ステップ同期', 'input = every-step sync'), value(syn, ['same input']), 1e-12),
            (T('収支残差', 'balance residual'), value(syn, ['zone water balance']), 1e-12),
            (T('S_total の台帳', 'S_total ledger'), value(syn, ['(sync)']), 2e-12)]),
        (T('途中の\n保存', 'partial\nsave'), [
            (T('sync: 貯留 − 連続計算', 'sync: storage − continuous'), value(psy, ['storage after the restart']), 1e-4),
            (T('sync: 入力の引き継ぎ', 'sync: input carried over'), value(psy, ['carried over']), 1e-12),
            (T('sync: 収支残差', 'sync: balance residual'), value(psy, ['zone water balance']), 1e-12),
            (T('lag 60 s: 貯留 − 連続計算', 'lag 60 s: storage − continuous'), value(lps, ['storage after the restart']),
             1e-4),
            (T('lag 60 s: 入力の引き継ぎ', 'lag 60 s: input carried over'), value(lps, ['carried over']), 1e-12),
            (T('lag 60 s: 収支残差', 'lag 60 s: balance residual'), value(lps, ['zone water balance']), 1e-12)]),
    ]
    right = [
        ('lag', lagrows(lag, 1e-6, '')),
        ('lag\n60 s', lagrows(lgs, 1e-4, '')),
        ('et', [
            (T('貯留 − なぞり', 'storage − replica'), value(et, ['step-by-step reference'], 0), 2e-6),
            (T('累積の蒸発散 − なぞり', 'cumulative ET − replica'), value(et, ['step-by-step reference'], 1), 2e-6),
            (T('収支残差', 'balance residual'), value(et, ['zone water balance']), 1e-12),
            (T('S_total の台帳', 'S_total ledger'), value(et, ['Log S_total']), 1e-10)]),
        ('et_\nsteady', [
            (T('区画 1・2: q − (r − E)', 'zones 1, 2: q − (r − E)'), value(ets, ['-> r - E']), 2e-4),
            (T('区画 3: q − 定常解', 'zone 3: q − steady solution'), value(ets, ['zone 3']), 2e-4)]),
        ('ic\nic2\nicfix', [
            (T('入力 = 有効雨量 × 面積', 'input = effective rain × area'),
             max(value(r, ['effective rainfall after']) for r in (ic, ic2, icf)), 1e-12),
            (T('累積の有効雨量 − 閉じた形', 'cumulative effective rain − closed form'), max(icv), 1e-12),
            (T('貯留 − 参照解', 'storage − reference'),
             max(value(r, ['reference solution for the effective']) for r in (ic, ic2, icf)), 1e-6),
            (T('S_total の台帳', 'S_total ledger'), max(value(r, ['Log S_total']) for r in (ic, ic2, icf)), 2e-12)]),
        ('steady', [
            (T('q − r', 'q − r'), value(std, ['at 48 h'], 0), 1e-6),
            (T('S − K r^P', 'S − K r^P'), value(std, ['at 48 h'], 1), 1e-6)]),
        ('mosaic', [
            (T('S_total の台帳', 'S_total ledger'), value(mos, ['Log S_total']), 2e-12 + 1e-11 * 43200)]),
    ]
    floor = 1e-8
    fig, (al, ar) = F.figure(1, 2, 11.0, 7.8, gridspec_kw=dict(wspace=0.95, top=0.95, bottom=0.08))
    draw_checks(al, left, floor)
    draw_checks(ar, right, floor)
    for axx in (al, ar):
        axx.set_xlabel(T('判定の値 / 許容(対数。数字は「値 / 許容」)', 'check value / tolerance (log). Labels: value / tolerance'))
    fig.text(0.5, 0.005, T('灰色の帯が合格の範囲(値 / 許容 < 1)', 'grey band: pass (value / tolerance < 1)'),
             ha='center', va='bottom', fontsize=8.5, color=F.TEXT)
    fig.suptitle(T('Check_sfzone.py の判定の値(すべて許容の内%s。複数の区画・構成の項目は最大を示す。'
                   '一致の判定と停止の確認は図にない)' % ('' if not fails else '。不合格あり'),
                   'Check values of Check_sfzone.py (all within the tolerance%s; items over several zones or '
                   'configurations show the maximum; identity and stop checks are not shown)'
                   % ('' if not fails else '; FAILURES')), fontsize=9.5, y=0.995)
    F.save(fig, 'result_checks.webp')


if __name__ == '__main__':
    setup()
    result()
    checks()
