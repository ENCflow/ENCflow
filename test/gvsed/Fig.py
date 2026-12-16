#!/usr/bin/env python3
"""test/gvsed の図: 家屋の空隙率(fn_gv)のセルでの土砂と水の保存。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result_budget.webp・figs/result_maps.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)から描く。結果図は ./Run.sh の結果(save_<構成>/state.dat、result_gw/evap.csv、
screen_<構成>.log の終了時の台帳と保持水の不足)を読み、Check_gvsed.py と同じ和を同じ順に足して描く(Check の表示と
同じ値になる)。定数と読み込みの関数は Check_gvsed.py から import する(Check は main() の中で判定するので、
import しても判定は回らない)。「gv の重みなし」の和は参考の値で、判定には使わない。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_gvsed as CK  # noqa: E402
from make_init import NX, NY, DX, ST, YB, SD0, RI1, RI2, RJ1, RJ2, GV_HOUSE, GV_BLOCK, z_of, gv_of  # noqa: E402

SOLID_CASES = ('su', 'db', 'mix', 'msu', 'dbgw')
WATER_CASES = ('db', 'dbgw', 'gw')
LY = NY * DX
LX = NX * DX


def path(*p):
    return os.path.join(HERE, *p)


def load(case):
    """save_<構成>/state.dat の h, z, hrs, hg, sd, hs(Check と同じ並びのリスト)。"""
    with open(path('save_%s' % case, 'state.dat'), 'rb') as f:
        return [CK.read_rle_array(f, CK.N) for _ in range(6)]


Z0 = CK.read_grid(path('z_slope.txt'))
GV = CK.read_grid(path('gv.txt'))


def grid2d(v):
    """state.dat の並び((j − 1)·NX + (i − 1))を (NY, NX) の配列にする。"""
    return np.asarray(v, float).reshape(NY, NX)


def budgets():
    """Check_gvsed.py と同じ順の和: 固体・水の残差と、参考の gv の重みなしの和。"""
    out = {}
    for c in CK.CASES:
        h, z, _hrs, hg, sd, hs = load(c)
        dz = [zi - z0i for zi, z0i in zip(z, Z0)]
        r = {'dz': dz, 'hg': hg}
        if c != 'gw':
            r['solids'] = sum(a * g for a, g in zip(hs, GV)) + (1.0 - CK.PORO) * sum(dz)
            r['solids_naive'] = sum(hs) + (1.0 - CK.PORO) * sum(dz)
        if c == 'db':
            r['water'] = sum(a * g for a, g in zip(h, GV)) + CK.PORO * CK.SATBED * sum(dz) - CK.RAIN
            r['water_naive'] = sum(h) + CK.PORO * CK.SATBED * sum(dz) - CK.RAIN
        if c == 'dbgw':
            short = 0.0
            for ln in open(path('screen_dbgw.log'), encoding='utf-8', errors='replace'):
                if CK.SHORTFALL_KEY in ln:
                    short = float(ln.split(CK.SHORTFALL_KEY)[1].split()[0])
            rest = sum(hg) + (CK.PORO - CK.SY0) * sum(dz) - CK.RAIN - CK.HG0 - short
            r['water'] = sum(a * g for a, g in zip(h, GV)) + rest
            r['water_naive'] = sum(h) + rest
            r['short'] = short
        if c == 'gw':
            rows = [[s.strip() for s in ln.split(',')] for ln in open(path('result_gw', 'evap.csv')) if ln.strip()]
            ev = float(rows[-1][rows[0].index('ev_total_m3')])
            r['ev'], r['evg'] = ev, float(rows[-1][rows[0].index('ev_gw_m3')])
            rest = sum(hg) + ev - CK.RAIN_GW - CK.HG0
            r['water'] = sum(a * g for a, g in zip(h, GV)) + rest
            r['water_naive'] = sum(h) + rest
        if c in ('mix', 'msu'):
            r['ledger'] = CK.ledger(path('screen_%s.log' % c))
        out[c] = r
    return out


def rotated_map(ax, a, **kw):
    """(NY, NX) の配列を、横軸 = 北端からの距離 y、縦軸 = x(東が上)で描く。"""
    return ax.imshow(np.asarray(a).T, origin='lower', extent=(0, LY, 0, LX), interpolation='nearest',
                     aspect='equal', **kw)


def houses(ax, color=F.TEXT):
    """散らばる家屋のセル(点)と一続きの家屋の区画(枠)。"""
    gv = grid2d(GV)
    jj, ii = np.nonzero(np.isclose(gv, GV_HOUSE))
    ax.plot((jj + 0.5) * DX, (ii + 0.5) * DX, ls='none', marker='o', ms=1.3, color=color, zorder=4)
    jb, ib = np.nonzero(np.isclose(gv, GV_BLOCK))
    F.rect(ax, jb.min() * DX, ib.min() * DX, (jb.max() - jb.min() + 1) * DX, (ib.max() - ib.min() + 1) * DX,
           'none', ec=color, lw=0.9, zorder=4)


def patch(ax, color=F.TEXT):
    """崩壊域(瞬時流動化)の破線の枠。"""
    F.rect(ax, (RJ1 - 1) * DX, (RI1 - 1) * DX, (RJ2 - RJ1 + 1) * DX, (RI2 - RI1 + 1) * DX, 'none', ec=color,
           lw=1.0, ls=(0, (3, 2)), zorder=4)


def setup():
    fig = F.plt.figure(figsize=(11.0, 6.4))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 0.95], hspace=0.42)
    a = fig.add_subplot(gs[0])
    b = fig.add_subplot(gs[1])

    # (a) 平面: 家屋の空隙率と崩壊域
    from matplotlib.colors import ListedColormap
    cat = np.zeros((NY, NX))
    for j in range(1, NY + 1):
        for i in range(1, NX + 1):
            g = gv_of(i, j)
            cat[j - 1, i - 1] = 0 if g >= 1.0 else (1 if g == GV_HOUSE else 2)
    rotated_map(a, cat, cmap=ListedColormap([F.GROUND, F.SERIES[0], F.SERIES[1]]), vmin=-0.5, vmax=2.5)
    patch(a)
    a.axvline(YB, color=F.TEXT, lw=0.9, ls=(0, (4, 2)))
    F.label(a, YB / 2, LX + 1.0, T('斜面 tanθ = %.1f' % ST, 'slope tanθ = %.1f' % ST), ha='center', va='bottom')
    F.label(a, (YB + LY) / 2, LX + 1.0, T('平坦(z = 0)', 'flat (z = 0)'), ha='center', va='bottom')
    F.arrow(a, (YB - 9, LX + 4.2), (YB + 9, LX + 4.2))
    F.note(a, YB, LX + 4.7, T('流れ(南へ)', 'flow (to the south)'), ha='center', va='bottom', color=F.TEXT)
    from matplotlib.patches import Patch
    hd = [Patch(fc=F.GROUND, label=T('地面(gv = 1)', 'ground (gv = 1)')),
          Patch(fc=F.SERIES[0], label=T('散らばる家屋のセル(gv = %.1f、%d セル)' % (GV_HOUSE, sum(np.isclose(GV, GV_HOUSE))),
                                        'scattered house cells (gv = %.1f, %d cells)' % (GV_HOUSE, sum(np.isclose(GV, GV_HOUSE))))),
          Patch(fc=F.SERIES[1], label=T('家屋の区画(gv = %.1f、%d セル)' % (GV_BLOCK, sum(np.isclose(GV, GV_BLOCK))),
                                        'house block (gv = %.1f, %d cells)' % (GV_BLOCK, sum(np.isclose(GV, GV_BLOCK))))),
          Patch(fc='none', ec=F.TEXT, ls=(0, (3, 2)),
                label=T('崩壊域 %d × %d セル(db・mix・dbgw で\n開始と同時に流動化)' % (RJ2 - RJ1 + 1, RI2 - RI1 + 1),
                        'collapse zone %d × %d cells (fluidised at\nthe start in db, mix, dbgw)' % (RJ2 - RJ1 + 1, RI2 - RI1 + 1)))]
    a.legend(handles=hd, loc='upper left', bbox_to_anchor=(1.01, 1.0), fontsize=7.5)
    a.set_xlim(0, LY)
    a.set_ylim(0, LX + 7)
    a.set_yticks([0, 10, 20])
    a.set_xlabel(T('北端からの距離 y (m)  ― %d × %d セル、Δx = %.0f m、閉領域' % (NX, NY, DX),
                   'distance from the north edge y (m)  ― %d × %d cells, Δx = %.0f m, closed domain' % (NX, NY, DX)))
    a.set_ylabel('x (m)')
    a.set_title(T('(a) 平面: 家屋の空隙率 gv(全 %d セルのうち %d セル)' % (NX * NY, sum(g < 1.0 for g in GV)),
                  '(a) Plan: building porosity gv (%d of the %d cells)' % (sum(g < 1.0 for g in GV), NX * NY)))

    # (b) 縦断: 地盤と土層
    yc = (np.arange(NY) + 0.5) * DX
    zc = np.array([z_of(j) for j in range(1, NY + 1)])
    ys, zs = F.steps(yc, zc)
    b.fill_between(ys, -2.0, zs - SD0, color=F.HIGH, lw=0, zorder=1)
    b.fill_between(ys, zs - SD0, zs, color=F.GROUND_LINE, lw=0, zorder=2)
    b.plot(ys, zs, color=F.GROUND_LINE, lw=0.9, zorder=3)
    for x in (0.0, LY):
        b.plot([x, x], [-2.0, ST * YB + 3.0], color=F.WALL, lw=2.4, zorder=4)
    for y in (6, 14, 22, 30, 38, 46, 54):
        zt = z_of(int(y / DX) + 1)
        F.arrow(b, (y, zt + 3.4), (y, zt + 1.4), color=F.WATER_LINE, lw=1.1)
    F.label(b, 24.0, z_of(25) + 3.9, T('雨 200 mm/h(gw は蒸発散 400 mm/h も)', 'rain 200 mm/h (gw: also evapotranspiration 400 mm/h)'),
            ha='left', va='bottom')
    F.label(b, YB + 0.6, 4.6, T('遷緩点 y = %.0f m' % YB, 'slope break y = %.0f m' % YB), ha='left', va='bottom')
    F.label(b, 41.0, -1.2, T('土層 %.1f m(空隙率 λ = 0.4)' % SD0, 'soil %.1f m (porosity λ = 0.4)' % SD0),
            ha='left', va='center')
    F.label(b, 8.0, 3.0, T('動かない地盤', 'fixed ground'), ha='left', va='center')
    F.label(b, 1.2, 18.0, T('壁', 'wall'), ha='left', va='center')
    F.label(b, LY - 1.2, 18.0, T('壁', 'wall'), ha='right', va='center')
    b.set_xlim(-1.0, LY + 1.0)
    b.set_ylim(-2.0, ST * YB + 4.0)
    b.set_xlabel(T('北端からの距離 y (m)', 'distance from the north edge y (m)'))
    b.set_ylabel(T('高さ z (m)', 'elevation z (m)'))
    b.set_title(T('(b) 縦断(どの列も同じ)。濃い帯が 0.3 m の土層', '(b) Long section (the same in every column); the dark band is the 0.3 m soil'))
    F.grid(b)
    pa = a.get_position()
    pb = b.get_position()
    b.set_position([pa.x0, pb.y0, pa.width, pb.height])
    F.save(fig, 'setup.webp')


def result_budget(B):
    fig, (a, b, c) = F.figure(1, 3, width=11.6, height=4.1, gridspec_kw=dict(width_ratios=[1.25, 0.95, 1.0]))
    w = 0.38

    # (a) 固体の総量
    xs = np.arange(len(SOLID_CASES))
    v = [abs(B[k]['solids']) for k in SOLID_CASES]
    vn = [abs(B[k]['solids_naive']) for k in SOLID_CASES]
    a.bar(xs - w / 2, v, w, color=F.SERIES[0], zorder=3,
          label=T('判定の和 |Σ hs·gv + (1 − λ) Σ(z − z₀)|', 'checked sum |Σ hs·gv + (1 − λ) Σ(z − z₀)|'))
    a.bar(xs + w / 2, vn, w, color=F.SERIES[1], zorder=3,
          label=T('参考: gv の重みなし |Σ hs + (1 − λ) Σ(z − z₀)|', 'reference: without gv |Σ hs + (1 − λ) Σ(z − z₀)|'))
    a.axhline(CK.TOL_SUM, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    F.note(a, len(xs) - 0.5, CK.TOL_SUM * 1.4, T('許容 %.0e' % CK.TOL_SUM, 'tolerance %.0e' % CK.TOL_SUM), ha='right', va='bottom')
    a.set_yscale('log')
    a.set_ylim(1e-16, 1e7)
    a.set_xticks(xs)
    a.set_xticklabels(['%s\n%.1e\n(%.2g)' % (k, y, yn) for k, y, yn in zip(SOLID_CASES, v, vn)], fontsize=8)
    a.set_ylabel(T('固体の総量の残差 (m·セル)', 'residual of the total solids (m·cell)'))
    a.set_xlabel(T('構成、判定の和(括弧は参考の和)', 'configuration, checked sum (reference sum in brackets)'), fontsize=8)
    a.set_title(T('(a) 固体の総量(判定 1)', '(a) Total solids (check 1)'))
    a.legend(loc='upper left', fontsize=7)
    F.grid(a, axis='y')

    # (b) 水の総量
    xs = np.arange(len(WATER_CASES))
    v = [abs(B[k]['water']) for k in WATER_CASES]
    vn = [abs(B[k]['water_naive']) for k in WATER_CASES]
    b.bar(xs - w / 2, v, w, color=F.SERIES[0], zorder=3, label=T('判定の和(地表の水は h·gv)', 'checked sum (surface water h·gv)'))
    b.bar(xs + w / 2, vn, w, color=F.SERIES[1], zorder=3, label=T('参考: 地表の水を h で数えた和', 'reference: surface water counted as h'))
    for x, tol in zip(xs, (CK.TOL_SUM, CK.TOL_SUM, CK.TOL_EV)):
        b.plot([x - 0.45, x + 0.45], [tol, tol], color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
        F.note(b, x - 0.45, tol * 1.4, T('許容 %.0e' % tol, 'tol. %.0e' % tol), ha='left', va='bottom', fontsize=7)
    b.set_yscale('log')
    b.set_ylim(1e-16, 1e7)
    b.set_xticks(xs)
    b.set_xticklabels(['%s\n%.1e\n(%.2g)' % (k, y, yn) for k, y, yn in zip(WATER_CASES, v, vn)], fontsize=8)
    b.set_ylabel(T('水の総量の残差 (m·セル)', 'residual of the total water (m·cell)'))
    b.set_xlabel(T('構成、判定の和(括弧は参考の和)', 'configuration, checked sum (reference sum in brackets)'), fontsize=8)
    b.set_title(T('(b) 水の総量(db・dbgw・gw)', '(b) Total water (db, dbgw, gw)'))
    b.legend(loc='upper left', fontsize=7)
    F.grid(b, axis='y')

    # (c) 混合粒径の交換: 河床の側と流れの側
    pairs = []
    for case, kb, kf, ncl in (('mix', 'bed_db', 'flow_db', 3), ('msu', 'bed_su', 'flow_su', 1)):
        led = B[case]['ledger']
        for cl in range(1, ncl + 1):
            pairs.append(('%s %d' % (case, cl), led[(kb, cl)], led[(kf, cl)]))
    xs = np.arange(len(pairs))
    c.bar(xs - w / 2, [p[1] for p in pairs], w, color=F.SERIES[0], zorder=3, label=T('河床の側で数えた交換', 'exchange counted on the bed side'))
    c.bar(xs + w / 2, [p[2] for p in pairs], w, color=F.SERIES[1], zorder=3, label=T('流れの側で数えた交換', 'exchange counted on the flow side'))
    for x, p in zip(xs, pairs):
        rel = abs(p[1] - p[2]) / abs(p[2])
        F.note(c, x, max(p[1], p[2]) * 1.8, '%.4g m³\n%s %.0e' % (p[2], T('相対差', 'rel. diff.'), rel),
               ha='center', va='bottom', fontsize=7, color=F.TEXT)
    c.set_yscale('log')
    c.set_ylim(1e-4, 3e2)
    c.set_xticks(xs)
    c.set_xticklabels([T('mix\n粒径階 %s' % p[0].split()[1], 'mix\nclass %s' % p[0].split()[1]) if p[0].startswith('mix')
                       else T('msu\n粒径階 1', 'msu\nclass 1') for p in pairs])
    c.set_ylabel(T('河床と流れの交換の総量 (m³)', 'total bed–flow exchange (m³)'))
    c.set_title(T('(c) 粒径階ごとの交換(判定 6)', '(c) Exchange per class (check 6)'))
    c.legend(loc='upper right', fontsize=7)
    F.grid(c, axis='y')
    fig.tight_layout()
    F.save(fig, 'result_budget.webp')


def result_maps(B):
    from mpl_toolkits.axes_grid1 import make_axes_locatable
    from matplotlib.colors import TwoSlopeNorm
    fig, ax = F.figure(3, 2, width=11.0, height=6.9)
    gv = grid2d(GV)
    house = gv < 1.0
    panels = [('su', 1000.0, 2.0, 'mm'), ('msu', 1000.0, 1.0, 'mm'), ('db', 1.0, 0.7, 'm'),
              ('mix', 1.0, 0.7, 'm'), ('dbgw', 1.0, 0.7, 'm')]
    for k, (case, scale, vmax, unit) in enumerate(panels):
        a = ax.flat[k]
        dz = grid2d(B[case]['dz'])
        dzh = np.abs(dz[house]).max()
        im = rotated_map(a, dz * scale, cmap='RdBu_r', vmin=-vmax, vmax=vmax)
        houses(a)
        if case in ('db', 'mix', 'dbgw'):
            patch(a)
        txt = ('%.2f mm' % (dzh * 1000)) if unit == 'mm' else ('%.2f m' % dzh)
        a.set_title(T('(%s) %s: 河床の変化(家屋のセルの最大 |Δz| %s)' % ('abcde'[k], case, txt),
                      '(%s) %s: bed change (largest |Δz| in house cells %s)' % ('abcde'[k], case, txt)))
        cb = fig.colorbar(im, cax=make_axes_locatable(a).append_axes('right', size='2.5%', pad=0.06))
        cb.set_label('Δz (%s)' % unit)
    a = ax.flat[5]
    dg = (grid2d(B['gw']['hg']) - CK.GW_SAT0 * CK.SY0 * CK.SD0) * 1000.0
    dgh = np.abs(dg[house]).max()
    im = rotated_map(a, dg, cmap='RdBu_r', norm=TwoSlopeNorm(vmin=-30.0, vcenter=0.0, vmax=10.0))
    houses(a)
    a.set_title(T('(f) gw: 地下の貯留の変化(家屋のセルの最大 %.1f mm)' % dgh,
                  '(f) gw: change of subsurface storage (largest in house cells %.1f mm)' % dgh))
    cb = fig.colorbar(im, cax=make_axes_locatable(a).append_axes('right', size='2.5%', pad=0.06))
    cb.set_label(T('hg − hg₀ (mm)', 'hg − hg₀ (mm)'))
    for k, a in enumerate(ax.flat):
        a.axvline(YB, color=F.TEXT2, lw=0.7, ls=(0, (4, 2)))
        a.set_yticks([0, 10, 20])
        a.set_ylabel('x (m)')
        if k >= 4:
            a.set_xlabel(T('北端からの距離 y (m)\n点・枠は家屋のセル、破線は遷緩点',
                           'distance from the north edge y (m)\ndots and frame: house cells; dashed line: slope break'))
    fig.tight_layout()
    F.save(fig, 'result_maps.webp')


if __name__ == '__main__':
    setup()
    B = budgets()
    result_budget(B)
    result_maps(B)
