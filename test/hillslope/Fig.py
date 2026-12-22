#!/usr/bin/env python3
"""test/hillslope の図と数表: 斜面流の出口流量を、運動学的波の解析解・移流項の扱い・格子の違いで比べる。

  python3 Fig.py        → figs/setup.webp(配置)、figs/plane.webp・stair.webp・vcat.webp(結果)と数表
  python3 Fig.py en     → en/figs/ に英語ラベル版(数表は同じ)

先に README の「実行」の手順で Make_hillslope.py plane・stairplane・vcat を回して入力を作り、11 本の param_*.txt を
計算しておく。配置図は入力(z_*.txt・rn_*.txt)と param_*.txt(格子・測線・雨・粗度)から描く。結果図と数表は
result_*/fluxes/flux0001.csv(出口の手前の測線の流量。1 分ごと)から計算する。このケースは自動の合否判定をしない。
数表の量の定義は README の「判定」の式と同じ。
"""
import os
import re
import sys

import numpy as np

sys.dont_write_bytecode = True   # figlib の __pycache__ を作らない

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

PLANES = (('p05', 's1'), ('p05', 's3'), ('p20', 's1'), ('p20', 's3'))
STAIRS = ('noadv', 's1', 's3')
VCATS = ('c100', 'f10')


# ---------------------------------------------------------------- 入力と結果
def param(name):
    """param_<name>.txt の格子・測線・雨・粗度・基礎式。"""
    s = open(os.path.join(HERE, 'param_%s.txt' % name)).read()

    def num(key):
        m = re.search(r'^\s*%s\s*=\s*([-+\d.eE]+)' % key, s, re.M)
        return float(m.group(1)) if m else None
    fl = [int(v) for v in re.search(r'flxy\(:,1\)\s*=\s*([\d,\s]+?)\s*$', s, re.M).group(1).split(',')]
    rain = [[float(v) for v in m.split(',')]
            for m in re.findall(r'prval\(:,\d+\)\s*=\s*([-+\d.eE,\s]+?)\s*$', s, re.M)]
    nx, ny, lx, ly = int(num('nx')), int(num('ny')), num('lx'), num('ly')
    dx = lx / nx
    return dict(nx=nx, ny=ny, lx=lx, ly=ly, dx=dx, dt=num('dt'), tt=num('tt'), rn0=num('rn0'),
                col=fl[0], xt=fl[0] * dx,     # 測線の面: 列 ix の東の境界(ENC のセル番号指定、行の向きの測線)
                P=rain[0][1] / 1000.0 / 3600.0,                       # 降雨強度 (m/s)
                tr=max(t for t, v in rain if v > 0) * 60.0,           # 雨の終わり (s)
                fz=re.search(r"fn_z\s*=\s*'([^']+)'", s).group(1),
                scheme=int(num('f_advection_scheme')), goveq=int(num('f_govequation')))


def raster(fn):
    p = os.path.join(HERE, fn)
    return np.loadtxt(p) if os.path.isfile(p) else None


def flux(run):
    """result_<run>/fluxes/flux0001.csv → 時刻 (min) と測線の流量 Q (m³/s)。終わっていない計算は None。"""
    p = os.path.join(HERE, 'result_%s' % run, 'fluxes', 'flux0001.csv')
    if not os.path.isfile(p):
        return None
    a = np.loadtxt(p, delimiter=',', comments='#', ndmin=2)
    if a.shape[0] == 0 or abs(a[-1, 1] - param(run)['tt'] / 60.0) > 1e-6:
        return None
    return a[:, 1], a[:, 2]


def kinematic(name):
    """平面斜面の運動学的波: 勾配は入力の地形、粗度・雨・測線の位置は param から。"""
    p = param('%s_s1' % name)
    z = raster(p['fz'])
    S0 = (z[0, 0] - z[0, 1]) / p['dx']
    alpha = np.sqrt(S0) / p['rn0']
    L, W, P = p['xt'], p['ly'], p['P']
    te = (L / (alpha * P ** (2.0 / 3.0))) ** 0.6

    def Q(tmin):
        t = np.asarray(tmin, float) * 60.0
        return np.where(t < te, alpha * (P * t) ** (5.0 / 3.0) * W, P * L * W)
    return dict(S0=S0, n=p['rn0'], alpha=alpha, P=P, L=L, W=W, te=te, Qe=P * L * W, Q=Q,
                k=9.8 * S0 * L / (P * L / (P * L / alpha) ** 0.6) ** 2)   # k = g S0 L / u_e²


def first(t, q, level):
    """1 分ごとの流量が初めて level 以上になる時刻 (min)。"""
    i = np.flatnonzero(q >= level)
    return t[i[0]] if i.size else np.nan


def sci(x):
    """3.1e-05 → 3.1 × 10⁻⁵(図の文字)。"""
    m, e = ('%.1e' % x).split('e')
    return r'%s$\times10^{%d}$' % (m, int(e))


def maxdiff(t, a, b, ref):
    d = a - b
    k = int(np.argmax(np.abs(d)))
    return abs(d[k]) / ref, t[k]


# ---------------------------------------------------------------- 数表(README の「判定」の量)
def table():
    print('== (1)-(3) plane and stepped slopes: comparison with the analytic kinematic-wave solution (Q_e = P L W) ==')
    print('%-12s %8s %9s %6s %7s %6s %7s %10s %6s' % ('run', 'Q_e', 'r_e', 't50', 't50kw', 't90', 't90kw',
                                                       'eps_kw', 't'))
    for name, s in PLANES + tuple(('sp05', v) for v in STAIRS):
        f = flux('%s_%s' % (name, s))
        if f is None:
            continue
        t, q = f
        kw = kinematic('p05' if name == 'sp05' else name)
        line = '%-12s %8.3f %9.5f %6.0f' % ('%s_%s' % (name, s), kw['Qe'], q[-1] / kw['Qe'], first(t, q, 0.5 * kw['Qe']))
        if name == 'sp05':           # 階段斜面には解析解がない(到達時刻だけ)
            print(line + ' %7s %6.0f %7s %10s %6s' % ('-', first(t, q, 0.9 * kw['Qe']), '-', '-', '-'))
            continue
        e, te = maxdiff(t, q, kw['Q'](t), kw['Qe'])
        print(line + ' %7.1f %6.0f %7.1f %10.4f %6.0f' % (0.5 ** 0.6 * kw['te'] / 60, first(t, q, 0.9 * kw['Qe']),
                                                          0.9 ** 0.6 * kw['te'] / 60, e, te))
    for name in ('p05', 'p20'):
        kw = kinematic(name)
        print('kinematic %s: S0 = %.2f, alpha = %.4f, t_e = %.2f min, Q_e = %.3f m3/s, k = gS0L/u_e^2 = %.0f'
              % (name, kw['S0'], kw['alpha'], kw['te'] / 60, kw['Qe'], kw['k']))
    print('== (4) difference between the treatments of the advection term: eps_ab = max|Q_a - Q_b| / Q_ref ==')
    pairs = [('p05_s3', 'p05_s1', 'p05'), ('p20_s3', 'p20_s1', 'p20'), ('sp05_s3', 'sp05_s1', 'p05'),
             ('sp05_noadv', 'sp05_s1', 'p05'), ('sp05_noadv', 'sp05_s3', 'p05'),
             ('c100_s3', 'c100_s1', 'c100'), ('f10_s3', 'f10_s1', 'f10')]
    for a, b, ref in pairs:
        fa, fb = flux(a), flux(b)
        if fa is None or fb is None:
            continue
        qref = kinematic(ref)['Qe'] if ref[0] == 'p' else vref(ref)[0]
        e, te = maxdiff(fa[0], fa[1], fb[1], qref)
        print('%-11s - %-10s  Q_ref %8.3f  eps %.2e  (t = %.0f min)' % (a, b, qref, e, te))
    print('== (5) V-shaped catchment: normalised by the area A_up upstream of the transect (Q_e = P A_up) ==')
    print('%-9s %8s %7s %8s %9s %10s %8s %9s %8s' % ('run', 'A_up', 'Q_e', 'Q_peak', 't_peak', 'Q_peak/Q_e',
                                                     'V_180', 'V/(Q_e t_r)', 'Q(180)'))
    peaks = {}
    for name in VCATS:
        qe, a, tr = vref(name)
        for s in ('s1', 's3'):
            f = flux('%s_%s' % (name, s))
            if f is None:
                continue
            t, q = f
            k = int(np.argmax(q))
            vol = np.trapezoid(q, t * 60.0)
            peaks[(name, s)] = (q[k], q[k] / qe, vol / (qe * tr))
            print('%-9s %8.0f %7.3f %8.4f %9.0f %10.4f %8.0f %9.4f %8.4f' % (
                '%s_%s' % (name, s), a, qe, q[k], t[k], q[k] / qe, vol, vol / (qe * tr), q[-1]))
    for s in ('s1', 's3'):
        if ('c100', s) in peaks and ('f10', s) in peaks:
            c, f = peaks[('c100', s)], peaks[('f10', s)]
            print('grid ratio 10 m / 100 m (%s): Q_peak %.4f, Q_peak/Q_e %.4f, V/(Q_e t_r) %.4f'
                  % (s, f[0] / c[0], f[1] / c[1], f[2] / c[2]))


def vref(name):
    """V 字集水域の測線の平衡流量 P A_up と、上流の面積 A_up、雨の継続 t_r。"""
    p = param('%s_s1' % name)
    a = p['xt'] * p['ly']
    return p['P'] * a, a, p['tr']


# ---------------------------------------------------------------- 図 1: 配置
def walls(ax, x0, x1, y0, y1, open_east=True):
    """閉じた辺(壁)と、東の辺の自由流出。"""
    kw = dict(color=F.WALL, lw=2.6, solid_capstyle='butt', zorder=6)
    ax.plot([x0, x1], [y1, y1], **kw)
    ax.plot([x0, x1], [y0, y0], **kw)
    ax.plot([x0, x0], [y0, y1], **kw)
    if not open_east:
        ax.plot([x1, x1], [y0, y1], **kw)


def outflow(ax, x1, ys, d):
    for y in ys:
        F.arrow(ax, (x1 - 0.2 * d, y), (x1 + 0.9 * d, y), lw=1.4)


def transect(ax, x, y0, y1, ls='-', lw=2.2):
    ax.plot([x, x], [y0, y1], color=F.TEXT, lw=lw, ls=ls, solid_capstyle='butt', zorder=7)


def setup():
    pp, ps, pc, pf = param('p05_s1'), param('sp05_s1'), param('c100_s1'), param('f10_s1')
    z05, z20, zs = raster(pp['fz']), raster(param('p20_s1')['fz']), raster(ps['fz'])
    zc, zf, rf = raster(pc['fz']), raster(pf['fz']), raster('rn_f10.txt')
    if any(v is None for v in (z05, z20, zs, zc, zf, rf)):
        print('setup.webp: no input (run Make_hillslope.py plane, stairplane and vcat first)')
        return
    fig = F.plt.figure(figsize=(11.0, 8.4))
    gs = fig.add_gridspec(2, 3, width_ratios=[0.62, 0.56, 1.40], height_ratios=[1.0, 1.0], wspace=0.22, hspace=0.36)
    ax = [fig.add_subplot(gs[0, 0:2]), fig.add_subplot(gs[0, 2]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 2])]
    lax = fig.add_subplot(gs[1, 1])                       # (c) の凡例の置き場
    lax.axis('off')

    # (a) 平面斜面・階段斜面の平面
    a, d, W, Lx = ax[0], pp['dx'], pp['ly'], pp['lx']
    F.rect(a, 0, 0, Lx, W, F.GROUND, zorder=1)
    F.cellgrid(a, 0, Lx, 0, W, dx=d, dy=d, color='white', lw=0.6)
    walls(a, 0, Lx, 0, W)
    outflow(a, Lx, (0.25 * W, 0.5 * W, 0.75 * W), d)
    transect(a, pp['xt'], 0, W)
    s05, s20 = (z05[0, 0] - z05[0, -1]) / (Lx - d), (z20[0, 0] - z20[0, -1]) / (Lx - d)
    F.arrow(a, (0.34 * Lx, 0.80 * W), (0.76 * Lx, 0.80 * W), color=F.TEXT2, lw=1.2)
    F.label(a, 0.55 * Lx, 0.84 * W, T('東へ下る(勾配 %.2f・%.2f、階段)' % (s05, s20),
                                      'downhill to the east\n(gradient %.2f, %.2f, stepped)' % (s05, s20)),
            ha='center', va='bottom')
    F.label(a, 0.55 * Lx, 0.60 * W, T('雨 %.0f mm/h(全域、4 時間)' % (pp['P'] * 3.6e6),
                                      'rain %.0f mm/h (everywhere, 4 h)' % (pp['P'] * 3.6e6)),
            ha='center', va='center')
    F.label(a, 0.55 * Lx, 0.47 * W, T('n = %.2f、Δx = %.0f m' % (pp['rn0'], d), 'n = %.2f, Δx = %.0f m' % (pp['rn0'], d)),
            ha='center', va='center')
    F.dim(a, (0, 0.18 * W), (pp['xt'], 0.18 * W), 'L = %.0f m' % pp['xt'])
    F.dim(a, (0.08 * Lx, 0), (0.08 * Lx, W), 'W = %.0f m' % W, rotation=90)
    F.label(a, pp['xt'] - 0.03 * Lx, 0.03 * W, T('測線(列 %d の東の面)' % pp['col'], 'transect (east face of column %d)' % pp['col']),
            ha='right', va='bottom')
    F.label(a, Lx + 0.02 * Lx, 0.93 * W, T('自由流出', 'free\noutflow'), ha='left', va='center')
    a.set_xlim(-0.04 * Lx, Lx * 1.17)
    a.set_ylim(-0.04 * W, W * 1.04)
    a.set_aspect('equal')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面斜面・階段斜面の平面(20 × 20 セル)', '(a) Plan of the plane and stepped slopes (20 × 20 cells)'))

    # (b) 縦断
    b = ax[1]
    xc = (np.arange(pp['nx']) + 0.5) * d
    zmin = F.section(b, xc, zs[0], zmin=0.0)
    b.plot(xc, z05[0], color=F.TEXT2, lw=1.2, ls=(0, (4, 2)), marker='o', ms=3, zorder=5)
    b.plot(xc, zs[0], color=F.GROUND_LINE, lw=0, marker='o', ms=3, zorder=5)
    b.axvline(pp['xt'], color=F.TEXT, lw=1.6, zorder=6)
    F.arrow(b, (Lx - 0.3 * d, zs[0][-1] + 6), (Lx + 0.9 * d, zs[0][-1] + 6), lw=1.4)
    F.label(b, pp['xt'] - 0.15 * d, 60, T('測線', 'transect'), ha='right', va='center')
    F.label(b, Lx + 0.1 * d, zs[0][-1] + 12, T('自由流出', 'free outflow'), ha='left', va='bottom')
    i0 = 6                                         # 段の寸法を書く位置(列 7〜8 の踊り場)
    step = zs[0][i0] - zs[0][i0 + 2]
    F.dim(b, (i0 * d, zs[0][i0] + 3), ((i0 + 2) * d, zs[0][i0] + 3), '%.0f m' % (2 * d), offset=(0, 3.2))
    F.dim(b, ((i0 + 2.25) * d, zs[0][i0 + 2]), ((i0 + 2.25) * d, zs[0][i0]), '%.0f m' % step, offset=(0.55 * d, 0))
    b.legend(handles=[
        Line2D([], [], color=F.TEXT2, lw=1.2, ls=(0, (4, 2)), marker='o', ms=3,
               label=T('平面斜面 %.2f(p05)' % s05, 'plane slope %.2f (p05)' % s05)),
        F.plt.Rectangle((0, 0), 1, 1, fc=F.GROUND, ec=F.GROUND_LINE, lw=0.9,
                        label=T('階段斜面(sp05)。2 セルごとに %.0f m の段差' % step,
                                'stepped slope (sp05): a %.0f m step every 2 cells' % step))],
        loc='upper left', bbox_to_anchor=(0.25, 1.0), fontsize=8)
    F.note(b, 0.25 * Lx * 1.12 + 0.02 * Lx, 99.5, T('平面斜面 %.2f(p20)は同じ形で、落差が %.0f 倍(図の外)' % (s20, s20 / s05),
                                                   'the plane slope %.2f (p20) has the same shape,\nwith %.0f times the drop (off the plot)'
                                                   % (s20, s20 / s05)), va='top')
    b.set_xlim(0, Lx * 1.12)
    b.set_ylim(zmin, 118)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 z (m)', 'elevation z (m)'))
    F.grid(b)
    b.set_title(T('(b) 縦断(どの行も同じ)', '(b) Longitudinal profile (the same in every row)'))

    # (c) V 字集水域の平面
    c = ax[2]
    Lc, Bc = pc['lx'], pc['ly']
    cmap = LinearSegmentedColormap.from_list('hs', ['#f3efe6', F.HIGH])
    c.imshow(zf, origin='upper', extent=(0, Lc, 0, Bc), cmap=cmap, interpolation='nearest', zorder=1)
    band = np.where(rf > 0.1, 1.0, np.nan)
    c.imshow(band, origin='upper', extent=(0, Lc, 0, Bc), cmap=LinearSegmentedColormap.from_list('w', [F.WATER, F.WATER]),
             interpolation='nearest', zorder=2)
    xf = (np.arange(pf['nx']) + 0.5) * pf['dx']
    yf = Bc - (np.arange(pf['ny']) + 0.5) * pf['dx']
    cs = c.contour(xf, yf, zf, levels=np.arange(70, 160, 10), colors=[F.GROUND_LINE], linewidths=0.6, zorder=3)
    c.clabel(cs, fmt='%.0f', fontsize=6.5, inline_spacing=2)
    F.cellgrid(c, 0, Lc, 0, Bc, dx=pc['dx'], dy=pc['dx'], color='white', lw=0.7)
    walls(c, 0, Lc, 0, Bc)
    outflow(c, Lc, (0.5 * Bc,), pc['dx'])
    transect(c, pc['xt'], 0, Bc)
    transect(c, pf['xt'], 0, Bc, ls=(0, (2.5, 1.5)), lw=1.8)
    gx = (zf[0, -1] - zf[0, 0]) / (xf[-1] - xf[0])       # 東向きの地盤の勾配(-0.02)
    gy = (zf[0, 0] - zf[1, 0]) / pf['dx']                # 北の斜面の、北向きの地盤の勾配(0.05。南の斜面は逆向き)
    isband = rf[:, 0] > 0.5 * (rf.max() + rf.min())
    wb = isband.sum() * pf['dx']                         # 河道帯の幅
    ws = (Bc - wb) / 2                                   # 片側の斜面の幅
    nb, ns = rf[isband, 0].max(), rf[~isband, 0].max()   # 河道帯と斜面の粗度
    for (x0, y0, sg) in ((150, 1450, -1), (550, 1450, -1), (150, 250, 1), (550, 250, 1)):
        u = np.array([-gx, sg * gy]) / np.hypot(gx, gy) * 160
        F.arrow(c, (x0, y0), (x0 + u[0], y0 + u[1]), color=F.TEXT2, lw=1.0)
    c.set_xlim(-30, Lc * 1.15)
    c.set_ylim(-30, Bc + 30)
    c.set_aspect('equal')
    c.set_xlabel('x (m)')
    c.set_ylabel('y (m)')
    c.set_title(T('(c) V 字集水域の平面(白線は 100 m の格子)', '(c) Plan of the V-shaped catchment (white: 100 m grid)'))
    lax.legend(handles=[
        F.plt.Rectangle((0, 0), 1, 1, fc=F.WATER, label=T('河道帯 n = %g' % nb, 'channel band n = %g' % nb)),
        F.plt.Rectangle((0, 0), 1, 1, fc='#e2dccf', label=T('斜面 n = %g' % ns, 'slopes n = %g' % ns)),
        Line2D([], [], color=F.TEXT, lw=2.2, label=T('測線: 100 m 格子\n(x = %.0f m)' % pc['xt'],
                                                     'transect: 100 m grid\n(x = %.0f m)' % pc['xt'])),
        Line2D([], [], color=F.TEXT, lw=1.8, ls=(0, (2.5, 1.5)),
               label=T('測線: 10 m 格子\n(x = %.0f m)' % pf['xt'], 'transect: 10 m grid\n(x = %.0f m)' % pf['xt'])),
        Line2D([], [], color=F.TEXT2, lw=1.0, marker='>', ms=4, label=T('斜面の下りの向き', 'downslope direction'))],
        loc='center left', bbox_to_anchor=(0.0, 0.5), fontsize=7.5, handlelength=1.8)

    # (d) V 字集水域の横断
    e = ax[3]
    ic = int(np.argmin(np.abs((np.arange(pc['nx']) + 0.5) * pc['dx'] - 450.0)))
    jf = int(np.argmin(np.abs(xf - (ic + 0.5) * pc['dx'] - 5.0)))
    yc = (np.arange(pc['ny']) + 0.5) * pc['dx']           # 南の端から(行は北から並ぶので反転する)
    zmin = F.section(e, yc, zc[::-1, ic], zmin=zc[:, ic].min() - 8)
    yfs = (np.arange(pf['ny']) + 0.5) * pf['dx']
    xs, zz = F.steps(yfs, zf[::-1, jf])
    e.plot(xs, zz, color=F.TEXT, lw=0.9, zorder=5)
    mid = Bc / 2
    F.rect(e, mid - wb / 2, zmin, wb, 1.4, F.WATER, zorder=4)
    F.dim(e, (mid - wb / 2, zmin + 4.5), (mid + wb / 2, zmin + 4.5), '%.0f m' % wb, offset=(0, 3.0))
    sl = T('斜面 %.0f m、勾配 %.2f' % (ws, gy), 'slope %.0f m, gradient %.2f' % (ws, gy))
    F.dim(e, (0, zmin + 50), (ws, zmin + 50), sl, offset=(0, 3.5))
    F.dim(e, (Bc - ws, zmin + 50), (Bc, zmin + 50), sl, offset=(0, 3.5))
    F.label(e, mid + wb / 2 + 15, zmin + 1.0, T('河道帯(縦断勾配 %.2f)' % -gx, 'channel band (gradient %.2f along x)' % -gx),
            ha='left', va='bottom', color=F.TEXT2)
    e.legend(handles=[
        F.plt.Rectangle((0, 0), 1, 1, fc=F.GROUND, ec=F.GROUND_LINE, lw=0.9,
                        label=T('100 m 格子(x = %.0f m の列)' % ((ic + 0.5) * pc['dx']),
                                '100 m grid (column at x = %.0f m)' % ((ic + 0.5) * pc['dx']))),
        Line2D([], [], color=F.TEXT, lw=0.9, label=T('10 m 格子(x = %.0f m の列)' % xf[jf],
                                                     '10 m grid (column at x = %.0f m)' % xf[jf]))],
        loc='upper center', fontsize=7.5, ncol=2)
    e.set_xlim(0, Bc)
    e.set_ylim(zmin, zc[:, ic].max() + 22)
    e.set_xlabel(T('y (m。南の端から)', 'y (m from the south edge)'))
    e.set_ylabel(T('標高 z (m)', 'elevation z (m)'))
    F.grid(e)
    e.set_title(T('(d) V 字集水域の横断', '(d) Cross-section of the V-shaped catchment'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 図 2: 平面斜面
def plane():
    fig, ax = F.figure(2, 2, width=11.0, height=6.6, sharex=True, gridspec_kw=dict(height_ratios=[1.6, 1.0]))
    for col, name in enumerate(('p05', 'p20')):
        kw = kinematic(name)
        tk = np.linspace(0, 150, 601)
        a, b = ax[0, col], ax[1, col]
        a.plot(tk, kw['Q'](tk), color=F.THEORY, lw=1.0, label=T('運動学的波の解析解', 'kinematic wave (analytical)'))
        a.axhline(kw['Qe'], color=F.TEXT2, lw=0.8, ls=(0, (1, 2)))
        for k, (s, ls) in enumerate((('s1', '-'), ('s3', (0, (4, 2))))):
            f = flux('%s_%s' % (name, s))
            if f is None:
                continue
            t, q = f
            lab = T('スキーム %s' % s[1], 'scheme %s' % s[1])
            a.plot(t, q, color=F.SERIES[k], lw=1.4, ls=ls, label=lab)
            b.plot(t, 100 * (q - kw['Q'](t)) / kw['Qe'], color=F.SERIES[k], lw=1.4, ls=ls, label=lab)
            if s == 's1':
                t90 = first(t, q, 0.9 * kw['Qe'])
                e, te = maxdiff(t, q, kw['Q'](t), kw['Qe'])
                a.plot([t90], [0.9 * kw['Qe']], marker='o', ms=4, color=F.TEXT, zorder=6)
                F.label(a, t90 + 3, 0.9 * kw['Qe'] - 4,
                        T('$t_{90}$ = %.0f 分(解析 %.1f 分)' % (t90, 0.9 ** 0.6 * kw['te'] / 60),
                          '$t_{90}$ = %.0f min (analytical %.1f min)' % (t90, 0.9 ** 0.6 * kw['te'] / 60)),
                        ha='left', va='top')
                F.label(b, te + 3, -100 * e, T('最大の差 %.1f %%(%.0f 分)' % (-100 * e, te),
                                               'largest difference %.1f %% (%.0f min)' % (-100 * e, te)),
                        ha='left', va='center')
        f1, f3 = flux('%s_s1' % name), flux('%s_s3' % name)
        if f1 is not None and f3 is not None:
            e31, _ = maxdiff(f1[0], f3[1], f1[1], kw['Qe'])
            F.note(b, 148, 1.2, T('スキーム 3 − 1 の差は最大 %s $Q_e$' % sci(e31),
                                  'scheme 3 − 1: at most %s $Q_e$' % sci(e31)), ha='right', va='bottom')
        for x in (a, b):
            x.axvline(kw['te'] / 60, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
            F.grid(x)
        F.note(a, kw['te'] / 60 + 1.5, 15, '$t_e$ = %.1f %s' % (kw['te'] / 60, T('分', 'min')), va='bottom')
        F.note(a, 2, kw['Qe'] + 3, '$Q_e = PLW$ = %.1f m³/s' % kw['Qe'], va='bottom')
        a.set_ylim(0, 235)
        b.set_ylim(-14, 4)
        b.axhline(0, color=F.THEORY, lw=0.8)
        a.set_title(T('(%s) 勾配 %.2f の出口の流量' % ('ab'[col], kw['S0']),
                      '(%s) Outlet discharge, gradient %.2f' % ('ab'[col], kw['S0'])))
        b.set_title(T('(%s) 解析解との差(勾配 %.2f)' % ('cd'[col], kw['S0']),
                      '(%s) Difference from the analytical solution (gradient %.2f)' % ('cd'[col], kw['S0'])))
        b.set_xlabel(T('時間 t (分)', 'time t (min)'))
        a.legend(loc='lower right')
    ax[0, 0].set_ylabel(T('測線の流量 Q (m³/s)', 'discharge at the transect Q (m³/s)'))
    ax[1, 0].set_ylabel(r'$(Q - Q^{kw})/Q_e$ (%)')
    ax[0, 0].set_xlim(0, 150)
    fig.tight_layout()
    F.save(fig, 'plane.webp')


# ---------------------------------------------------------------- 図 3: 階段斜面
def stair():
    kw = kinematic('p05')
    fig, ax = F.figure(1, 2, width=11.0, height=4.0, gridspec_kw=dict(width_ratios=[1.35, 1.0]))
    a, b = ax
    lab = {'noadv': T('移流項なし(f_govequation = 1)', 'no advection term (f_govequation = 1)'),
           's1': T('スキーム 1', 'scheme 1'), 's3': T('スキーム 3', 'scheme 3')}
    ls = {'noadv': '-', 's1': (0, (4, 2)), 's3': (0, (1, 1.5))}
    q = {}
    for k, s in enumerate(STAIRS):
        f = flux('sp05_%s' % s)
        if f is None:
            continue
        t, q[s] = f
        a.plot(t, q[s], color=F.SERIES[k], lw=1.5, ls=ls[s], label=lab[s])
    fp = flux('p05_s3')
    if fp is not None:
        a.plot(fp[0], fp[1], color=F.TEXT2, lw=0.9, label=T('参考: 平面斜面 0.05(スキーム 3)', 'reference: plane slope 0.05 (scheme 3)'))
    a.axhline(kw['Qe'], color=F.TEXT2, lw=0.8, ls=(0, (1, 2)))
    F.note(a, 2, kw['Qe'] + 3, '$Q_e = PLW$ = %.1f m³/s' % kw['Qe'], va='bottom')
    if 's1' in q:
        t50 = first(t, q['s1'], 0.5 * kw['Qe'])
        a.plot([t50], [0.5 * kw['Qe']], marker='o', ms=4, color=F.TEXT, zorder=6)
        F.label(a, t50 + 4, 0.5 * kw['Qe'], T('$t_{50}$ = %.0f 分' % t50, '$t_{50}$ = %.0f min' % t50), ha='left', va='center')
    a.set_xlim(0, 240)
    a.set_ylim(0, 235)
    a.set_xlabel(T('時間 t (分)', 'time t (min)'))
    a.set_ylabel(T('測線の流量 Q (m³/s)', 'discharge at the transect Q (m³/s)'))
    a.legend(loc='lower right')
    F.grid(a)
    a.set_title(T('(a) 階段斜面の出口の流量', '(a) Outlet discharge of the stepped slope'))
    short = {'noadv': T('移流項なし', 'no advection term'), 's3': T('スキーム 3', 'scheme 3')}
    if all(s in q for s in STAIRS):
        for k, s in ((0, 'noadv'), (2, 's3')):
            b.plot(t, 100 * (q[s] - q['s1']) / kw['Qe'], color=F.SERIES[k], lw=1.4, ls=ls[s],
                   label=T('%s − スキーム 1', '%s − scheme 1') % short[s])
    b.axhline(0, color=F.THEORY, lw=0.8)
    b.set_xlim(0, 240)
    b.set_xlabel(T('時間 t (分)', 'time t (min)'))
    b.set_ylabel(r'$(Q_a - Q_{1})/Q_e$ (%)')
    b.legend(loc='lower right')
    F.grid(b)
    b.set_title(T('(b) スキーム 1 との差', '(b) Difference from scheme 1'))
    fig.tight_layout()
    F.save(fig, 'stair.webp')


# ---------------------------------------------------------------- 図 4: V 字集水域
def vcat():
    fig, ax = F.figure(1, 3, width=11.0, height=3.9, gridspec_kw=dict(width_ratios=[1.0, 1.0, 0.8]))
    a, b, c = ax
    for k, name in enumerate(VCATS):
        qe, area, tr = vref(name)
        grid = param('%s_s1' % name)['dx']
        q = {}
        for s, ls in (('s1', '-'), ('s3', (0, (4, 2)))):
            f = flux('%s_%s' % (name, s))
            if f is None:
                continue
            t, q[s] = f
            lab = T('Δx = %.0f m、スキーム %s' % (grid, s[1]), 'Δx = %.0f m, scheme %s' % (grid, s[1]))
            a.plot(t, q[s], color=F.SERIES[k], lw=1.4, ls=ls, label=lab)
            b.plot(t, q[s] / qe, color=F.SERIES[k], lw=1.4, ls=ls, label=lab)
        if len(q) == 2:
            c.plot(t, 100 * (q['s3'] - q['s1']) / qe, color=F.SERIES[k], lw=1.4, label='Δx = %.0f m' % grid)
        a.axhline(qe, color=F.SERIES[k], lw=0.8, ls=(0, (1, 2)))
        F.note(a, 2, qe + 0.04, '$PA_{up}$ = %.2f m³/s (Δx = %.0f m)' % (qe, grid), va='bottom')
    tr = vref('c100')[2] / 60
    for x in (a, b, c):
        x.axvspan(0, tr, color=F.WINDOW, alpha=0.5, lw=0, zorder=0)
        x.set_xlim(0, 180)
        x.set_xlabel(T('時間 t (分)', 'time t (min)'))
        F.grid(x)
    pr = param('c100_s1')['P'] * 3.6e6
    F.note(b, 3, 1.035, T('雨 %.1f mm/h は %.0f 分まで(塗った範囲)' % (pr, tr), 'rain %.1f mm/h until %.0f min (shaded)' % (pr, tr)),
           va='bottom')
    b.axhline(1.0, color=F.TEXT2, lw=0.8, ls=(0, (1, 2)))
    c.axhline(0.0, color=F.THEORY, lw=0.8)
    a.set_ylim(0, 5.6)
    b.set_ylim(0, 1.12)
    c.set_ylim(-0.6, 0.7)
    a.set_ylabel(T('測線の流量 Q (m³/s)', 'discharge at the transect Q (m³/s)'))
    b.set_ylabel(r'$Q / (P A_{up})$')
    c.set_ylabel(r'$(Q_3 - Q_1)/(P A_{up})$ (%)')
    h, l = a.get_legend_handles_labels()
    fig.legend(h, l, loc='lower center', ncol=4, bbox_to_anchor=(0.5, 0.0))
    c.legend(loc='upper right')
    a.set_title(T('(a) 出口の流量', '(a) Outlet discharge'))
    b.set_title(T('(b) $PA_{up}$ で割った流量', '(b) Discharge divided by $PA_{up}$'))
    c.set_title(T('(c) スキーム 3 − 1', '(c) Scheme 3 − scheme 1'))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    F.save(fig, 'vcat.webp')


if __name__ == '__main__':
    setup()
    plane()
    stair()
    vcat()
    table()
