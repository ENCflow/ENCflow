#!/usr/bin/env python3
"""test/wqwash の図: 表面の蓄積プールの蓄積と洗い出し、プールの成分(wq_pool_frac)。

  python3 Fig.py        → figs/setup.svg(配置)・figs/result.svg(理論との比べ)・figs/result_outlet.svg(流出)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の条件(make_wqwash.py)から描く。結果図は ./Run.sh の結果(result_<構成>/)を、検定
(Check_wqwash.py)と同じ関数で読む。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_wqwash as M  # noqa: E402
import Check_wqwash as C  # noqa: E402

TOTAL, FAST, SLOW, ONE = F.SERIES[0], F.SERIES[1], F.SERIES[2], F.TEXT2     # 2 成分の合計・速い成分・遅い成分・1 成分(比較)
POOL = {0.0: '#f4f1ea', 100.0: '#e0c9a6', 300.0: '#b98f55'}                      # 配置図の初期プール (kg/ha)


def panel(ax, title, xlabel, ylabel):
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    F.grid(ax)


# ---------------------------------------------------------------------
# 配置図
# ---------------------------------------------------------------------
def setup():
    fig, (a, b, c) = F.figure(1, 3, width=11.0, height=3.9, gridspec_kw=dict(width_ratios=[0.8, 1.15, 1.05]))

    # (a) rain: 平面(北が上)
    r = M.RAIN
    w, d = r['nx'] * r['dx'], r['ny'] * r['dx']
    for k, v in enumerate(M.ZONES):
        F.rect(a, k * w / 3, 0, w / 3, d, POOL[v])
        F.label(a, (k + 0.5) * w / 3, d * 0.86, '%g' % v, ha='center', va='center', bbox=dict(fc='none', ec='none'))
    F.note(a, w / 2, d * 0.95, T('初めの蓄積量 (kg/ha)', 'initial pool (kg/ha)'), ha='center', va='center')
    a.plot([0, 0, w, w], [0, d, d, 0], color=F.WALL, lw=2.6, solid_capstyle='butt', zorder=5)
    F.arrow(a, (w * 0.5, d * 0.70), (w * 0.5, d * 0.42), T('勾配 %g' % r['slope'], 'slope %g' % r['slope']), text_xy=(w * 0.5, d * 0.71))
    for x in (w / 6, w / 2, 5 * w / 6):
        F.arrow(a, (x, 1.0), (x, -10.0))
    y = 1.5 * r['dx']
    a.plot([0, w], [y, y], color=F.TEXT, lw=1.0, ls=(0, (4, 2)), zorder=6)
    F.note(a, w / 2, y + 2, T('流出を測る測線', 'transect'), ha='center', va='bottom', color=F.TEXT)
    F.note(a, w / 2, -12, T('南の辺から自由に流出', 'free outflow at the south edge'), ha='center', va='top')
    a.set_xlim(-6, w + 6)
    a.set_ylim(-22, d + 4)
    a.set_aspect('equal')
    a.set_title(T('(a) rain: 舗装の面(平面)', '(a) rain: paved plane (plan)'))
    a.set_xlabel('x (m)')
    a.set_yticks([0, 40, 80, 120])
    a.set_ylabel('y (m)')

    # (b) shear: 2 本の水路の横断面(北が右)
    s = M.SHEAR
    n = s['ny']
    zb, eta = np.zeros(n), np.zeros(n)
    for q, (r0, r1) in enumerate(s['rows']):
        eta[r0:r1] = s['h'][q]
    dry = s['rows'][0][1]
    zb[dry] = eta[dry] = 1.6
    yc = (n - 0.5 - np.arange(n)) * s['dx']
    F.section(b, yc[::-1], zb[::-1], eta[::-1], zmin=-0.25)
    F.note(b, yc[dry], 1.64, T('乾いた高まり', 'dry ridge'), ha='center', va='bottom')
    for e in (0.0, n * s['dx']):
        b.plot([e, e], [-0.25, 1.9], color=F.WALL, lw=2.6, solid_capstyle='butt', zorder=6)
    for q, (r0, r1) in enumerate(s['rows']):
        tau = 1000.0 * s['gg'] * s['h'][q] * s['slope']
        xm = yc[r0:r1].mean()
        F.label(b, xm, s['h'][q] + 0.08, T('水深 %g m\nτ = ρghS = %.2f N/m²\n(τc の %.2f 倍)', 'depth %g m\nτ = ρghS = %.2f N/m²\n(%.2f × τc)')
                % (s['h'][q], tau, tau / s['tauc']), ha='center', va='bottom')
        F.dim(b, (yc[r1 - 1] - s['dx'] / 2, -0.12), (yc[r0] + s['dx'] / 2, -0.12), '%g m' % ((r1 - r0) * s['dx']))
    b.set_xlim(-3, n * s['dx'] + 3)
    b.set_ylim(-0.25, 1.9)
    b.set_title(T('(b) shear: 2 本の水路(横断面)', '(b) shear: two channels (cross section)'))
    b.set_xlabel(T('y (m。右が北)', 'y (m, north to the right)'))
    b.set_ylabel(T('河床からの高さ (m)', 'height above the bed (m)'))

    # (c) settle: 閉じた水域の断面(模式図)
    t = M.SETTLE
    F.rect(c, 0, 0, 10, t['h'], F.WATER)
    c.plot([0, 10], [t['h']] * 2, color=F.WATER_LINE, lw=1.2, zorder=4)
    F.rect(c, 0, -0.16, 10, 0.16, F.GROUND, zorder=2)
    c.plot([0, 0], [-0.16, 0.72], color=F.WALL, lw=2.6, solid_capstyle='butt', zorder=6)
    c.plot([10, 10], [-0.16, 0.72], color=F.WALL, lw=2.6, solid_capstyle='butt', zorder=6)
    F.rect(c, 0.3, 0, 9.4 * M.FRAC[0], 0.035, FAST, zorder=5)
    F.rect(c, 0.3 + 9.4 * M.FRAC[0], 0, 9.4 * M.FRAC[1], 0.035, SLOW, zorder=5)
    F.arrow(c, (1.9, 0.36), (1.9, 0.07), T('沈降 %g m/day' % t['vs'], 'settling %g m/day' % t['vs']), text_xy=(2.2, 0.37))
    F.arrow(c, (8.1, 0.07), (8.1, 0.36), T('雨による洗い出し', 'washoff by rain'), text_xy=(7.8, 0.37))
    F.note(c, 5, 0.225, T('水柱: 初め %g mg/L\n(成分を\n区別しない)' % t['c0'], 'water column:\n%g mg/L at first\n(components not\ndistinguished)' % t['c0']),
           ha='center', va='center')
    F.note(c, 0.3, -0.02, T('速い成分\n%g %%' % (100 * M.FRAC[0]), 'fast\n%g %%' % (100 * M.FRAC[0])), ha='left', va='top', color=F.TEXT)
    F.note(c, 5.8, -0.02, T('遅い成分 %g %%' % (100 * M.FRAC[1]), 'slow %g %%' % (100 * M.FRAC[1])), ha='center', va='top', color=F.TEXT)
    F.note(c, 5, 0.62, T('12 時間後から雨 10 mm/h', 'rain of 10 mm/h after 12 h'), ha='center', va='center')
    c.set_xlim(-0.4, 10.4)
    c.set_ylim(-0.16, 0.72)
    c.set_xticks([])
    c.set_yticks([0, 0.25, 0.5])
    c.set_ylabel(T('底からの高さ (m)', 'height above the bed (m)'))
    c.set_title(T('(c) settle: 閉じた水域(模式図)', '(c) settle: closed water body (schematic)'))
    fig.tight_layout()
    F.save(fig, 'setup.svg')


# ---------------------------------------------------------------------
# 理論との比べ
# ---------------------------------------------------------------------
def draw_rain(ax):
    c = M.RAIN
    nx, ny = c['nx'], c['ny']
    r = np.linspace(0.0, M.rain_depth(c['p'], c['tt'], c['dt']), 200)
    ax.plot(1e3 * r, np.exp(-c['kr1'] * r), color=F.THEORY, lw=1.2, ls=(0, (4, 2)))
    ax.plot(1e3 * r, [C.mix(c['kr'], x) for x in r], color=F.THEORY, lw=1.2)
    for f, k in zip(M.FRAC, c['kr']):
        ax.plot(1e3 * r, f * np.exp(-k * r), color=F.THEORY, lw=0.8)
    d = C.ledger('rain')
    every = slice(0, None, 4)
    rt = [1e3 * M.rain_depth(c['p'], t, c['dt']) for t in d['time_s']]
    for name, col, mk, ms in (('mass_pool_g', TOTAL, 'o', 8), ('mass_pool1_g', FAST, 's', 5), ('mass_pool2_g', SLOW, '^', 4.5)):
        y = np.array(d[name]) / d['mass_pool_g'][0]
        ax.plot(rt[every], y[every], ls='none', marker=mk, ms=ms, color=col, mec='white', mew=0.5, zorder=5)
    ts = [k * c['dt_file'] for k in range(7)]
    b = [C.grid('rain1', 'B', k, nx, ny) for k in range(7)]
    x = [1e3 * M.rain_depth(c['p'], t, c['dt']) for t in ts]
    ax.plot(x, [g[ny // 2][nx - 1] / M.ZONES[2] for g in b], ls='none', marker='D', ms=5, color=ONE, mec='white', mew=0.5, zorder=5)
    ax.plot(x, [g[0][nx - 1] / M.ZONES[2] for g in b], ls='none', marker='D', ms=5, mfc='white', mec=ONE, mew=1.2, zorder=4)
    h = [ax.plot([], [], ls='none', marker=mk, ms=5, color=col)[0] for col, mk in ((TOTAL, 'o'), (FAST, 's'), (SLOW, '^'), (ONE, 'D'))]
    h += [ax.plot([], [], ls='none', marker='D', ms=5, mfc='white', mec=ONE, mew=1.2)[0], ax.plot([], [], color=F.THEORY, lw=1.2)[0]]
    ax.legend(h, [T('2 成分の合計', 'two components, total'), T('速い成分(500 /m)', 'fast component (500 /m)'),
                  T('遅い成分(60 /m)', 'slow component (60 /m)'), T('1 成分(60 /m)', 'one component (60 /m)'),
                  T('1 成分、上流端の行', 'one component, top row'), T('理論', 'theory')], loc='upper right')
    panel(ax, T('(a) 雨滴の項(rain・rain1)', '(a) Raindrop term (rain, rain1)'), T('積算の雨量 R (mm)', 'accumulated rain R (mm)'),
          T('残った割合 B/B₀', 'fraction left B/B₀'))
    ax.set_ylim(-0.02, 1.05)


def draw_shear(ax):
    c = M.SHEAR
    nx, ny = c['nx'], c['ny']
    ks = range(round(c['tt'] / 300.0) + 1)
    b = [C.grid('shear', 'B', k, nx, ny) for k in ks]
    v, h = C.grid('shear', 'V', ks[-1], nx, ny), C.grid('shear', 'H', ks[-1], nx, ny)
    j, i, k0 = 1, nx // 2, round(c['t0'] / 300.0)
    x = 1000.0 * c['gg'] * c['rn'] ** 2 * v[j][i] ** 2 / h[j][i] ** (1 / 3) / c['tauc'] - 1.0
    i0 = C.invert(c['kf'], b[k0][j][i] / M.ZONES[2])
    t = np.linspace(c['t0'], c['tt'], 100)
    ax.axvline(c['t0'] / 60, color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    F.note(ax, c['t0'] / 60 + 1, 0.08, T('ここから先を\n理論と比べる', 'compared with\ntheory from here'), ha='left', va='bottom')
    ax.plot(t / 60, [C.mix(c['kf'], i0 + x * (q - c['t0'])) for q in t], color=F.THEORY, lw=1.2, label=T('理論', 'theory'))
    ax.plot([0, c['tt'] / 60], [1, 1], color=F.THEORY, lw=1.2)
    ax.plot([5 * k for k in ks], [g[j][i] / M.ZONES[2] for g in b], ls='none', marker='o', ms=5, color=TOTAL, mec='white', mew=0.5,
            zorder=5, label=T('水深 1.0 m(τ = 2.45 τc)', 'depth 1.0 m (τ = 2.45 τc)'))
    ax.plot([5 * k for k in ks], [g[7][i] / M.ZONES[2] for g in b], ls='none', marker='s', ms=5, color=FAST, mec='white', mew=0.5,
            zorder=5, label=T('水深 0.3 m(τ = 0.73 τc)', 'depth 0.3 m (τ = 0.73 τc)'))
    ax.legend(loc='upper right', bbox_to_anchor=(1.0, 0.93))
    panel(ax, T('(b) せん断の項(shear)', '(b) Shear term (shear)'), T('時刻 (分)', 'time (min)'), T('残った割合 B/B₀', 'fraction left B/B₀'))
    ax.set_ylim(-0.02, 1.05)


def draw_build(ax):
    c = M.BUILD
    nx, ny, days = c['nx'], c['ny'], c['nfile'] * c['day_file']
    t = np.linspace(0, days, 100)
    ax.axhline(c['bmax'], color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    F.note(ax, 0.3, c['bmax'] + 1, T('上限 Bmax', 'upper limit Bmax'), ha='left', va='bottom')
    x = [k * c['day_file'] for k in range(c['nfile'] + 1)]
    for q, (r, col, mk) in enumerate(zip(c['rate'], (TOTAL, FAST), 'os')):
        b = [C.grid('build', 'B', k, nx, ny) for k in range(c['nfile'] + 1)]
        for m, b0 in enumerate(c['b0']):
            y = c['bmax'] - (c['bmax'] - b0) * np.exp(-r * t / c['bmax']) if b0 <= c['bmax'] else np.full(t.size, b0)
            ax.plot(t, y, color=F.THEORY, lw=1.0)
            if b0 > c['bmax'] and q:
                continue
            lab = T('上限つき、%g kg/ha/day' % r, 'with the limit, %g kg/ha/day' % r) if m == 0 else None
            ax.plot(x, [g[ny // 4 + q * ny // 2][4 * m] for g in b], ls='none', marker=mk, ms=5, color=col, mec='white', mew=0.5, zorder=5,
                    label=lab)
    b = [C.grid('buildlin', 'B', k, nx, ny) for k in range(c['nfile'] + 1)]
    ax.plot(t, c['rate1'] * t, color=F.THEORY, lw=1.0, label=T('理論', 'theory'))
    ax.plot(x, [g[0][0] for g in b], ls='none', marker='^', ms=5, color=SLOW, mec='white', mew=0.5, zorder=5,
            label=T('上限なし、%g kg/ha/day' % c['rate1'], 'no limit, %g kg/ha/day' % c['rate1']))
    F.note(ax, 0.3, 82, T('初めから上限を超えた区域は変わらない', 'the zone that starts above the limit does not change'), ha='left', va='bottom')
    ax.legend(loc='lower right')
    panel(ax, T('(c) 蓄積(build・buildlin)', '(c) Buildup (build, buildlin)'), T('日数 (日)', 'time (days)'), T('蓄積量 B (kg/ha)', 'pool B (kg/ha)'))
    ax.set_ylim(0, 108)


def draw_settle(ax):
    c = M.SETTLE
    d = C.ledger('settle')
    m0 = c['c0'] * c['h']
    area = c['nx'] * c['ny'] * c['dx'] ** 2
    ref = np.array(C.ode_settle(d['time_s'])) / m0
    h = np.array(d['time_s']) / 3600.0
    ax.axvline(12, color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    F.note(ax, 12.3, 0.97, T('ここから雨', 'rain from here'), ha='left', va='top')
    every = slice(0, None, 6)
    for k, (n, col, mk, lab) in enumerate((('mass_surface_g', TOTAL, 'o', T('水柱', 'water column')),
                                           ('mass_pool1_g', FAST, 's', T('プールの速い成分', 'pool, fast component')),
                                           ('mass_pool2_g', SLOW, '^', T('プールの遅い成分', 'pool, slow component')))):
        ax.plot(h, ref[:, k], color=F.THEORY, lw=1.0, label=T('理論(常微分方程式)', 'theory (ODEs)') if k == 0 else None)
        ax.plot(h[every], (np.array(d[n]) / area / m0)[every], ls='none', marker=mk, ms=5, color=col, mec='white', mew=0.5, zorder=5, label=lab)
    ax.legend(loc='upper left', bbox_to_anchor=(0.12, 1.0))
    panel(ax, T('(d) 沈降の戻りと減衰(settle)', '(d) Settling back and decay (settle)'), T('時刻 (時間)', 'time (h)'),
          T('初めの量に対する割合', 'fraction of the initial mass'))
    ax.set_xticks(range(0, 25, 4))
    ax.set_ylim(-0.02, 1.05)


def result():
    fig, ax = F.figure(2, 2, width=11.0, height=7.6)
    draw_rain(ax[0][0])
    draw_shear(ax[0][1])
    draw_build(ax[1][0])
    draw_settle(ax[1][1])
    fig.tight_layout()
    F.save(fig, 'result.svg')


# ---------------------------------------------------------------------
# 流出(1 回の計算と、2 回の計算の和)
# ---------------------------------------------------------------------
def flux(case):
    """測線の時刻 (分)・流量 (L/s)・物質の量 (g/s)。"""
    a = np.loadtxt(os.path.join(HERE, 'result_' + case, 'fluxes', 'flux0001.csv'), delimiter=',', comments='#')
    return a[:, 1], 1e3 * a[:, 2], a[:, 6]


def outlet():
    fig, (a, b) = F.figure(1, 2, width=11.0, height=3.9)
    c = M.RAIN
    t, q, load = flux('rain')
    p = [3.6e6 * M.rate_at(c['p'], x) for x in np.arange(0.0, 1801.0)]
    a.plot(np.arange(0.0, 1801.0) / 60, p, color=F.TEXT2, lw=1.2, label=T('雨', 'rain'))
    a.plot(t, q / 1e3 / (c['nx'] * c['ny'] * c['dx'] ** 2) * 3.6e6, color=TOTAL, lw=1.6, label=T('流出(面積で割った値)', 'outflow (per area)'))
    a.legend(loc='upper left')
    panel(a, T('(a) 雨と流出', '(a) Rain and outflow'), T('時刻 (分)', 'time (min)'), 'mm/h')
    a.set_ylim(0, 112)
    m = q > 0.0
    s = flux('raina')[2] + flux('rainb')[2]
    b.plot(t[m], load[m] / q[m] * 1e3, color=TOTAL, lw=1.6, label=T('2 成分、1 回の計算', 'two components, one run'))
    b.plot(t[m][::3], s[m][::3] / q[m][::3] * 1e3, ls='none', marker='o', ms=4.5, mfc='white', mec=F.THEORY, mew=1.0,
           label=T('成分ごとの 2 回の計算の和', 'sum of one run for each component'))
    t1, q1, l1 = flux('rain1')
    m = q1 > 0.0
    b.plot(t1[m], l1[m] / q1[m] * 1e3, color=ONE, lw=1.6, label=T('1 成分(60 /m)', 'one component (60 /m)'))
    b.legend(loc='upper right')
    panel(b, T('(b) 流れ出る水の濃度', '(b) Concentration of the outflow'), T('時刻 (分)', 'time (min)'), 'mg/L')
    b.set_ylim(0, None)
    fig.tight_layout()
    F.save(fig, 'result_outlet.svg')


if __name__ == '__main__':
    setup()
    result()
    outlet()
