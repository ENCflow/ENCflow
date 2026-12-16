#!/usr/bin/env python3
"""test/gwmound の図: 長方形の浸透域の下の地下水の盛り上がりの計算を Hantush (1967) の解と比べる。

  python3 Fig.py        → figs/setup.webp(配置)・figs/gwmound.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(make_input.py の定数と param_mound.txt)と、検定(Check_gwmound.py)の浸透域・判定の点から描く。
断面の 5 日の盛り上がりは Hantush の解(入力だけで決まる)を縦に誇張して描く。
結果図は ./Run.sh の結果(result_mound の Hg*.bil)を読み、検定と同じ定数・読み方・解(b̄ を反復)で、
盛り上がりの断面・中心の時間変化と、判定 1 の 9 点 × 6 時刻のずれを描く。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_gwmound as C  # noqa: E402
import make_input as M  # noqa: E402

RES = os.path.join(HERE, 'result_mound')
DAY = 86400.0
EXAG = 10.0                              # 配置図の断面の盛り上がりの縦の誇張


def nml(name):
    """param ファイルの名前 → 値の文字列(グループは区別しない。コメントを除く)。"""
    out = {}
    for line in open(os.path.join(HERE, name), encoding='utf-8'):
        s = line.split('!')[0].strip()
        if '=' in s and not s.startswith('&'):
            k, v = s.split('=', 1)
            out[k.strip()] = v.strip().strip("'")
    return out


def sci(v):
    """1e-04 → 1e-4 の形の短い指数表記。"""
    return re.sub(r'e([+-])0*(\d)', r'e\1\2', '%.0e' % v)


def area_box():
    """浸透域の縁(浸透域の中心からの m): x0, x1, y0, y1(y は南向き)。make_input.py の列・行から。"""
    return ((M.I1 - 1) * M.DX - C.X0, M.I2 * M.DX - C.X0, (M.J1 - 1) * M.DX - C.Y0, M.J2 * M.DX - C.Y0)


def hg(n):
    """出力 n 番目の盛り上がり Hg/Sy − h_i の分布(行 = 北から、列 = 西から)。"""
    return np.array(C.read_bil(os.path.join(RES, 'Hg%04d.bil' % n)), float).reshape(C.NY, C.NX) / C.SY - C.HI


def sol_line(r, t, b, axis):
    """解の断面(axis = 'x': y = 5 m の行、'y': x = 5 m の列)。r ≥ 0 で計算し、左右対称に広げる。"""
    v = [C.mound(x, 5.0, t, b) if axis == 'x' else C.mound(5.0, x, t, b) for x in r]
    return np.concatenate([-r[::-1], r]), np.concatenate([v[::-1], v])


# ---------------------------------------------------------------------------------------------------- 配置図
def setup():
    p = nml('param_mound.txt')
    z0, sd, sat0 = float(p['z0']), float(p['sd0']), float(p['gw_sat0'])
    ksv, ksh, dt = float(p['gw_ksv_mmh']), float(p['gw_ksh_mmh']), float(p['dt'])
    tt = float(p['tt']) / DAY
    t_stop = float(re.findall(r'[-\d.]+', p['prval(1:2,2)'])[0]) * 60.0 / DAY     # 倍率 1 の最後の時刻
    w_mmh = M.W_MMD / 24.0
    hi = sd * sat0                                       # 初めの飽和帯厚(底 0 m)
    x0, x1, y0, y1 = area_box()
    half = M.NX * M.DX / 2.0
    lenx = math.sqrt(4.0 * C.K * C.HI / C.SY * tt * DAY)   # 拡散の長さ √(4vt)、v = K h_i / Sy

    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.3, 1.0], width_ratios=[1.0, 1.0, 1.05], hspace=0.38, wspace=0.34)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])
    d = fig.add_subplot(gs[1, :])

    # (a) 平面: 領域の全体
    F.rect(a, -half, -half, 2 * half, 2 * half, F.GROUND, zorder=0)
    F.rect(a, -half, -half, 2 * half, 2 * half, 'none', ec=F.WALL, lw=2.2, zorder=4)
    F.rect(a, x0, y0, x1 - x0, y1 - y0, F.WATER, ec=F.WATER_LINE, lw=0.8, zorder=3)
    th = np.linspace(0, 2 * np.pi, 200)
    a.plot(lenx * np.cos(th), lenx * np.sin(th), color=F.TEXT2, lw=0.8, ls=(0, (4, 2)), zorder=3)
    F.label(a, 0, -lenx - 25, T('15 日の拡散の長さ\n√(4vt) = %.0f m' % lenx, 'diffusion length at day 15\n√(4vt) = %.0f m' % lenx),
            ha='center', va='bottom', fontsize=7.5)
    bx0, bx1 = -120.0, 240.0                             # (b) の範囲
    F.rect(a, bx0, bx0, bx1 - bx0, bx1 - bx0, 'none', ec=F.TEXT2, lw=0.7, zorder=3, ls=':')
    F.note(a, bx1 + 12, bx1, '(b)', va='bottom', fontsize=8)
    F.dim(a, (0, 330), (half, 330), '%.0f m' % half)
    F.label(a, 0, half - 40, T('縁は無流束(4 辺)', 'no-flux edges (all 4 sides)'), ha='center', va='bottom', fontsize=7.5)
    F.label(a, 0, 90, T('浸透域', 'recharge area'), ha='center', va='top', fontsize=7.5)
    a.set_xlim(-half - 30, half + 30)
    a.set_ylim(half + 30, -half - 30)
    a.set_aspect('equal')
    a.set_xlabel(T('浸透域の中心からの x (m。東向き)', 'x from the area centre (m, east)'))
    a.set_ylabel(T('中心からの y (m。南向き)', 'y from the centre (m, south)'))
    F.label(a, 0, -half + 45, T('%d × %d セル(Δx = Δy = %.0f m)' % (M.NX, M.NY, M.DX),
                                '%d × %d cells (Δx = Δy = %.0f m)' % (M.NX, M.NY, M.DX)), ha='center', va='center', fontsize=7.5)
    a.set_title(T('(a) 平面(領域の全体)', '(a) Plan (whole domain)'))

    # (b) 平面: 浸透域の近くと判定の 9 点
    F.rect(b, bx0, bx0, bx1 - bx0, bx1 - bx0, F.GROUND, zorder=0)
    F.cellgrid(b, bx0, bx1, bx0, bx1, dx=M.DX, dy=M.DX, color='white', lw=0.35)
    F.rect(b, x0, y0, x1 - x0, y1 - y0, F.WATER, ec=F.WATER_LINE, lw=0.8, zorder=4)
    b.plot([0, bx1], [5, 5], color=F.TEXT2, lw=0.6, ls=':', zorder=4)
    b.plot([5, 5], [0, bx1], color=F.TEXT2, lw=0.6, ls=':', zorder=4)
    for (x, y) in C.POINTS:
        F.probe(b, x, y)
    F.label(b, 150, -22, T('x 方向の 5 点(y = 5 m)\nx = 5・25・55・105・205 m', '5 points in x (y = 5 m)\nx = 5, 25, 55, 105, 205 m'),
            ha='center', va='bottom', fontsize=7)
    F.label(b, 16, 150, T('y 方向の 3 点(x = 5 m)\ny = 45・95・195 m', '3 points in y (x = 5 m)\ny = 45, 95, 195 m'),
            ha='left', va='center', fontsize=7)
    F.label(b, 63, 52, '(55, 45)', ha='left', va='top', fontsize=7)
    F.dim(b, (x0, -64), (x1, -64), '%.0f m' % (x1 - x0), fontsize=7)
    F.dim(b, (-46, y0), (-46, y1), '%.0f m' % (y1 - y0), fontsize=7)
    F.label(b, -62, 150, T('浸透域\n%d 列 × %d 行\n雨 %.0f mm/h\nを全量浸透' % (M.I2 - M.I1 + 1, M.J2 - M.J1 + 1, w_mmh),
                           'recharge\narea\n%d × %d cells\nrain %.0f mm/h\ninfiltrates' % (M.I2 - M.I1 + 1, M.J2 - M.J1 + 1, w_mmh)),
            ha='center', va='center', fontsize=7)
    b.annotate('', xy=(x0 + 6, y1 - 2), xytext=(-62, 112),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.7, mutation_scale=7, shrinkA=0, shrinkB=0))
    b.set_xlim(bx0, bx1)
    b.set_ylim(bx1, bx0)
    b.set_aspect('equal')
    b.set_xlabel(T('中心からの x (m)', 'x from the centre (m)'))
    b.set_ylabel(T('中心からの y (m。南向き)', 'y from the centre (m, south)'))
    b.set_title(T('(b) 浸透域と判定の 9 点', '(b) Recharge area and 9 check points'))

    # (c) 涵養と判定の時刻
    c.step([0, t_stop, t_stop, tt], [w_mmh, w_mmh, 0, 0], where='post', color=F.FLOW, lw=1.4)
    c.fill_between([0, t_stop], [w_mmh, w_mmh], color=F.WATER, lw=0, zorder=0)
    for td in C.CHECK_T:
        c.axvline(td, color=F.TEXT2, lw=0.7, ls=':')
        F.note(c, td, 2.62, '%d' % td, ha='center', va='bottom', fontsize=7.5)
    F.note(c, tt / 2 + 1.5, 2.95, T('判定の時刻(日)', 'check times (day)'), ha='center', va='bottom', fontsize=7.5)
    F.label(c, t_stop / 2, w_mmh + 0.12, 'w = %.0f mm/h' % w_mmh, ha='center', va='bottom', fontsize=7.5)
    F.label(c, t_stop + 0.5, 1.25,
            T('雨 %.0f mm/日 を 0〜%.0f 日\n浸透能 %.0f mm/h > 雨\n(Green-Ampt、ψf = 0)\n出力 %.0f 時間ごと\ndt = %.0f s'
              % (M.W_MMD, t_stop, ksv, C.DT_FILE / 3600, dt),
              'rain %.0f mm/day, day 0–%.0f\ncapacity %.0f mm/h > rain\n(Green-Ampt, ψf = 0)\noutput every %.0f h\ndt = %.0f s'
              % (M.W_MMD, t_stop, ksv, C.DT_FILE / 3600, dt)), ha='left', va='center', fontsize=7.5)
    c.set_xlim(0, tt)
    c.set_ylim(0, 3.4)
    c.set_xlabel(T('時刻 (日)', 'time (day)'))
    c.set_ylabel(T('浸透域の涵養 (mm/h)', 'recharge on the area (mm/h)'))
    c.set_title(T('(c) 涵養と判定の時刻', '(c) Recharge and check times'))
    F.grid(c, axis='y')

    # (d) 断面: 浸透域の中心を通る x 方向
    zt = z0
    F.rect(d, -half, 0, 2 * half, hi, F.WATER, zorder=0)
    F.rect(d, -half, hi, 2 * half, zt - hi, F.GROUND, zorder=0)
    d.plot([-half, half], [zt, zt], color=F.GROUND_LINE, lw=1.0)
    d.plot([-half, half], [hi, hi], color=F.WATER_LINE, lw=1.0)
    d.plot([-half, half], [0, 0], color=F.WALL, lw=2.0)
    for xe in (-half, half):
        d.plot([xe, xe], [0, zt], color=F.WALL, lw=2.2)
    xs = np.arange(0.0, half + 1.0, 5.0)
    b5 = C.bbar_iter(C.T0)
    s5 = np.array([C.mound(x, 0.0, C.T0, b5) for x in xs])
    d.plot(np.concatenate([-xs[::-1], xs]), hi + EXAG * np.concatenate([s5[::-1], s5]), color=F.WATER_LINE,
           lw=1.2, ls=(0, (4, 2)))
    F.label(d, 70, hi + EXAG * s5[0] - 0.2,
            T('5 日の盛り上がり(Hantush の解。中心 %.2f m を縦に %.0f 倍)' % (s5[0], EXAG),
              'mound at day 5 (Hantush; %.2f m at the centre, ×%.0f vertical)' % (s5[0], EXAG)),
            ha='left', va='bottom', fontsize=7.5)
    for xa in (-20.0, 0.0, 20.0):
        F.arrow(d, (xa, zt + 3.2), (xa, zt + 0.25), lw=1.1)
    F.dim(d, (x0, zt + 3.9), (x1, zt + 3.9), '')
    F.label(d, x1 + 12, zt + 3.4, T('浸透域 %.0f m(雨 %.0f mm/h、0〜%.0f 日、全量が浸透)' % (x1 - x0, w_mmh, t_stop),
                                    'recharge area %.0f m (rain %.0f mm/h, day 0–%.0f, all infiltrates)' % (x1 - x0, w_mmh, t_stop)),
            ha='left', va='center', fontsize=7.5)
    for sgn in (-1, 1):
        F.arrow(d, (sgn * 45, 11.0), (sgn * 190, 11.0), lw=1.2)
    F.label(d, 0, 8.3, T('側方流(非線形 Boussinesq、K = %s m/s、Sy = %.1f)' % (sci(ksh / 3.6e6), C.SY),
                         'lateral flow (nonlinear Boussinesq, K = %s m/s, Sy = %.1f)' % (sci(ksh / 3.6e6), C.SY)),
            ha='center', va='center', fontsize=7.5)
    F.dim(d, (-half + 25, 0), (-half + 25, zt), T('土層厚 %.0f m' % sd, 'soil %.0f m' % sd), offset=(42, 0), fontsize=7.5)
    F.dim(d, (-half + 130, 0), (-half + 130, hi), 'h_i = %.0f m' % hi, offset=(40, -3), fontsize=7.5)
    F.dim(d, (-half + 130, hi), (-half + 130, zt), '%.0f m' % (zt - hi), offset=(22, 0), fontsize=7.5)
    F.label(d, -330, zt - 1.3, T('地表 %.0f m(平ら)' % zt, 'surface %.0f m (flat)' % zt), ha='center', va='top', fontsize=7.5)
    F.label(d, -330, hi - 0.6, T('初めの地下水位 %.0f m(gw_sat0 = %.1f)' % (hi, sat0), 'initial water table %.0f m (gw_sat0 = %.1f)' % (hi, sat0)),
            ha='center', va='top', fontsize=7.5)
    F.label(d, 330, 0.6, T('帯水層の底 0 m(不透水)', 'aquifer base 0 m (impermeable)'), ha='center', va='bottom', fontsize=7.5)
    F.label(d, half - 15, 16.5, T('無流束', 'no flux'), ha='right', va='center', fontsize=7.5)
    F.dim(d, (0, -2.6), (half, -2.6), '%.0f m' % half)
    d.set_xlim(-half - 20, half + 20)
    d.set_ylim(-4.2, zt + 5.0)
    d.set_xlabel(T('浸透域の中心からの x (m)', 'x from the centre of the recharge area (m)'))
    d.set_ylabel(T('標高 (m)', 'elevation (m)'))
    d.set_title(T('(d) 浸透域の中心を通る x 方向の断面(縦を誇張)', '(d) Section in x through the centre of the recharge area (vertical exaggerated)'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------------------------------------------- 結果図
def result():
    times = C.CHECK_T
    col = {td: F.SERIES[k] for k, td in enumerate(times)}
    smax = C.mound(0.0, 0.0, C.T0, C.bbar_iter(C.T0))
    tol = C.TOL_S * smax
    x0, x1, y0, y1 = area_box()
    jc = int((C.Y0 + 5.0) // C.DX)                 # y = 5 m の行(0 から)
    ic = int((C.X0 + 5.0) // C.DX)                 # x = 5 m の列(0 から)
    xc = (np.arange(C.NX) + 0.5) * C.DX - C.X0     # セルの中心(中心からの m)
    yc = (np.arange(C.NY) + 0.5) * C.DX - C.Y0
    r = np.arange(0.0, 300.1, 2.5)

    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], hspace=0.42, wspace=0.28)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])
    e = fig.add_subplot(gs[1, 0])
    f = fig.add_subplot(gs[1, 1:])

    # (a)(b) 断面
    win = np.abs(xc) <= 300
    for ax, axis, lo, hi_ in ((a, 'x', x0, x1), (b, 'y', y0, y1)):
        ax.axvspan(lo, hi_, color=F.WINDOW, lw=0, zorder=0)
        for k, td in enumerate(times):
            t = td * DAY
            bb = C.bbar_iter(t)
            xx, ss = sol_line(r, t, bb, axis)
            ax.plot(xx, ss, color=F.THEORY, lw=0.9, label=T('Hantush の解', 'Hantush') if k == 0 else None, zorder=2)
            m = hg(int(round(t / C.DT_FILE)))
            vals = m[jc, :] if axis == 'x' else m[:, ic]
            ax.plot((xc if axis == 'x' else yc)[win], vals[win], ls='none', marker='o', ms=3.0, color=col[td],
                    mec='white', mew=0.4, label=T('%d 日' % td, 'day %d' % td), zorder=3)
        F.note(ax, (lo + hi_) / 2, 0.385, T('浸透域', 'recharge area'), ha='center', va='bottom', fontsize=7.5)
        ax.set_xlim(-300, 300)
        ax.set_ylim(0, 0.42)
        F.grid(ax)
        ax.legend(loc='upper right', fontsize=7, handlelength=1.4, labelspacing=0.3)
    a.set_xlabel(T('浸透域の中心からの x (m)', 'x from the centre (m)'))
    a.set_ylabel(T('盛り上がり h − h_i (m)', 'mound h − h_i (m)'))
    a.set_title(T('(a) x 方向の断面(y = 5 m の行)', '(a) Section in x (row y = 5 m)'))
    b.set_xlabel(T('浸透域の中心からの y (m)', 'y from the centre (m)'))
    b.set_title(T('(b) y 方向の断面(x = 5 m の列)', '(b) Section in y (column x = 5 m)'))
    for ax in (a, b):
        F.note(ax, -290, 0.30, T('点 = 計算\n線 = 解', 'dots = model\nlines = solution'), va='bottom', fontsize=7)

    # (c) 中心の時間変化
    ts = np.linspace(0.0, 15.0, 151)
    sa = [C.mound(5.0, 5.0, t * DAY, C.bbar_iter(t * DAY)) for t in ts]
    s0 = [C.mound(5.0, 5.0, t * DAY, C.HI) for t in ts]
    nn = np.arange(0, int(round(15 * DAY / C.DT_FILE)) + 1)
    sm = [hg(n)[jc, ic] for n in nn]
    c.plot(ts, sa, color=F.THEORY, lw=1.2, label=T('解($\\bar{b}$ を反復)', 'solution ($\\bar{b}$ iterated)'))
    c.plot(ts, s0, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('解($\\bar{b} = h_i$)', 'solution ($\\bar{b} = h_i$)'))
    c.plot(nn * C.DT_FILE / DAY, sm, ls='none', marker='o', ms=3.0, color=F.SERIES[0], mec='white', mew=0.4,
           label=T('計算(6 時間ごと)', 'model (every 6 h)'))
    c.axvline(C.T0 / DAY, color=F.TEXT2, lw=0.7, ls=':')
    F.note(c, C.T0 / DAY + 0.25, 0.02, T('涵養を止める', 'recharge stops'), fontsize=7.5)
    c.set_xlim(0, 15)
    c.set_ylim(0, 0.42)
    c.set_xlabel(T('時刻 (日)', 'time (day)'))
    c.set_ylabel(T('盛り上がり (m)', 'mound (m)'))
    c.set_title(T('(c) 中心(x = y = 5 m)の成長と減衰', '(c) Growth and decay at x = y = 5 m'))
    F.grid(c)
    c.legend(loc='upper right', fontsize=7)

    # (d)(e) 判定 1 のずれ
    pts = []
    for td in times:
        t = td * DAY
        bb = C.bbar_iter(t)
        n = int(round(t / C.DT_FILE))
        for (x, y) in C.POINTS:
            d = C.model_mound(RES, n, x, y) - C.mound(x, y, t, bb)
            pts.append((td, x, y, math.hypot(x, y), d / smax * 100.0))
    mk = {'x': 'o', 'y': 's', 'xy': '^'}

    def kind(x, y):
        return 'xy' if (x > 5 and y > 5) else ('y' if y > 5 else 'x')

    worst = max(pts, key=lambda q: abs(q[4]))
    for ax in (e, f):
        for td in times:
            for kd in ('x', 'y', 'xy'):
                q = [p for p in pts if p[0] == td and kind(p[1], p[2]) == kd]
                if kd != 'xy' and ax is f:
                    qq = sorted(q + ([p for p in pts if p[0] == td and p[1] == p[2] == 5] if kd == 'y' else []),
                                key=lambda p: p[3])
                    ax.plot([p[3] for p in qq], [p[4] for p in qq], color=col[td], lw=0.6,
                            ls='-' if kd == 'x' else (0, (3, 2)), zorder=2)
                ax.plot([p[3] for p in q], [p[4] for p in q], ls='none', marker=mk[kd], ms=4.2 if ax is f else 3.4,
                        color=col[td], mec='white', mew=0.4, zorder=3)
        ax.axhline(0, color=F.TEXT2, lw=0.6)
        ax.set_xlim(0, 215)
        ax.set_xlabel(T('浸透域の中心からの距離 (m)', 'distance from the centre (m)'))
        F.grid(ax)
    F.band(e, -C.TOL_S * 100, C.TOL_S * 100, label=T('許容 ±%.0f %%' % (C.TOL_S * 100), 'tolerance ±%.0f %%' % (C.TOL_S * 100)))
    e.set_ylim(-2.6, 2.6)
    e.set_ylabel(T('計算 − 解(解の最大値の %)', 'model − solution (% of the peak)'))
    e.set_title(T('(d) 判定 1 のずれと許容', '(d) Criterion 1 and tolerance'))
    e.legend(loc='upper right', fontsize=7)
    f.set_ylim(-0.2, 0.2)
    f.set_title(T('(e) (d) の拡大(許容 ±2 % は枠の外)', '(e) Close-up of (d) (the ±2 % tolerance is outside the frame)'))
    F.label(f, worst[3] + 4, worst[4] + 0.003,
            T('最大 %+.2f %%(%d 日、x = %d m、y = %d m)= 許容の %.2f 倍' % (worst[4], worst[0], worst[1], worst[2], abs(worst[4]) / (C.TOL_S * 100)),
              'largest %+.2f %% (day %d, x = %d m, y = %d m) = %.2f of the tolerance'
              % (worst[4], worst[0], worst[1], worst[2], abs(worst[4]) / (C.TOL_S * 100))),
            ha='left', va='bottom', fontsize=7.5)
    hs = [F.plt.Line2D([], [], ls='none', marker='o', ms=6, color=col[td], label=T('%d 日' % td, 'day %d' % td))
          for td in times]
    hs += [F.plt.Line2D([], [], ls='-', marker='o', ms=4.2, color=F.TEXT2, lw=0.6, label=T('x 方向の点(y = 5 m)', 'points in x (y = 5 m)')),
           F.plt.Line2D([], [], ls=(0, (3, 2)), marker='s', ms=4.2, color=F.TEXT2, lw=0.6, label=T('y 方向の点(x = 5 m)', 'points in y (x = 5 m)')),
           F.plt.Line2D([], [], ls='none', marker='^', ms=4.2, color=F.TEXT2, label='(55, 45)')]
    f.legend(handles=hs, loc='lower right', fontsize=7, ncol=3, columnspacing=1.0, handlelength=2.2)
    print('tol %.5f m; worst %+.3f %% at day %d (%d, %d)' % (tol, worst[4], worst[0], worst[1], worst[2]))
    F.save(fig, 'gwmound.webp')


if __name__ == '__main__':
    setup()
    result()
