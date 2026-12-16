#!/usr/bin/env python3
"""test/kdpart の図: 溶存態と粒子態の平衡分配(Kd)と粒子態の沈降の台帳。

  python3 Fig.py        → figs/setup.webp(配置)・figs/kdpart.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param.txt・param_hi.txt)と、初期の水の山の式(src/user_initial.f90 の wave_hump: 半径 15 m の
コサイン形で中心が +1 m)から描く。結果図は ./Run.sh の結果(result/・result_hi/ の wq.csv・C9998.txt・
B9998.txt)を読み、検定(Check_kdpart.py)と同じ量(最後の行の閉合、Kd を上げたときの settle と to_gw)を描く。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from matplotlib.colors import LogNorm  # noqa: E402


def read_param(path):
    """param*.txt から図に要る値を読む(コメントを除く)。"""
    txt = '\n'.join(line.split('!')[0] for line in open(path, encoding='utf-8'))
    num = lambda key: float(re.search(r'\b%s\s*=\s*([-0-9.eE+]+)' % re.escape(key), txt).group(1))
    src = re.search(r'wq_pt_cell\(:,1,1\)\s*=\s*(\d+)\s*,\s*(\d+)', txt)
    return dict(NX=int(num('nx')), NY=int(num('ny')), DX=num('lx') / num('nx'), H0=num('h0'), SD=num('sd0'),
                TT=num('tt'), KSV=num('gw_ksv_mmh'), LOAD=num('wq_pt_load(1)'), KD=num('wq_kd'),
                D50=num('susp_d50'), SRC=(int(src.group(1)), int(src.group(2))))


P = read_param(os.path.join(HERE, 'param.txt'))
PH = read_param(os.path.join(HERE, 'param_hi.txt'))
NX, NY, DX, H0 = P['NX'], P['NY'], P['DX'], P['H0']
IS, JS = P['SRC']
XS, YS = (IS - 0.5) * DX, (JS - 0.5) * DX          # 点源のセルの中心
M_IN = P['LOAD'] * P['TT']                          # 投入の総量 (g)
HUMP_L, HUMP_A = 30.0, 0.5                          # wave_hump の ll・hh(半径 ll/2、高さ 2·hh)
TOL = 1.0e-6                                        # Check_kdpart.py の相対許容
RUNS = (('result', P['KD']), ('result_hi', PH['KD']))


def kd_label(kd):
    return 'Kd = %s L/kg' % (('%.0e' % kd).replace('e+0', 'e') if kd >= 1e4 else '%.0f' % kd)


def hump(x, y):
    """wave_hump の初期水位の上乗せ(m)。"""
    r = np.hypot(x - NX * DX / 2, y - NY * DX / 2)
    return np.where(r < HUMP_L / 2, HUMP_A * (np.cos(r / HUMP_L * 2 * np.pi) + 1.0), 0.0)


def read_wq(sub):
    path = os.path.join(HERE, sub, 'wq.csv')
    names = open(path).readline().strip().split(',')
    a = np.loadtxt(path, delimiter=',', skiprows=1)
    return {n: a[:, k] for k, n in enumerate(names)}


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 0.85], width_ratios=[1.0, 1.15], hspace=0.38, wspace=0.12)
    a = fig.add_subplot(gs[0, 0])
    c = fig.add_subplot(gs[0, 1])
    b = fig.add_subplot(gs[1, :])

    # (a) 平面(色は初期水深)
    xc = (np.arange(NX) + 0.5) * DX
    X, Y = np.meshgrid(xc, xc)
    im = a.imshow(H0 + hump(X, Y), extent=[0, NX * DX, 0, NY * DX], origin='lower', cmap='Blues', vmin=0.0,
                  vmax=1.6, interpolation='nearest')
    a.plot([0, NX * DX, NX * DX, 0, 0], [0, 0, NY * DX, NY * DX, 0], color=F.WALL, lw=2.4, zorder=6)
    th = np.linspace(0, 2 * np.pi, 200)
    a.plot(NX * DX / 2 + HUMP_L / 2 * np.cos(th), NY * DX / 2 + HUMP_L / 2 * np.sin(th), color=F.TEXT2, lw=0.8,
           ls=(0, (3, 2)))
    F.probe(a, XS, YS)
    F.label(a, XS + 2, YS + 17, T('点源 (%d, %d)\n%.0f g/s × %.0f s = %.0f g' % (IS, JS, P['LOAD'], P['TT'], M_IN),
                                  'point source (%d, %d)\n%.0f g/s × %.0f s = %.0f g' % (IS, JS, P['LOAD'], P['TT'], M_IN)),
            ha='left', va='bottom')
    a.annotate('', xy=(XS + 0.6, YS + 0.6), xytext=(XS + 3.5, YS + 16.5),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8, mutation_scale=8))
    F.label(a, 3, 11, T('平らな床 z = 0、水深 %.1f m。四周は壁\n点線: 水の山(半径 %.0f m、中心で %.1f m)'
                        % (H0, HUMP_L / 2, H0 + 2 * HUMP_A),
                        'flat bed z = 0, depth %.1f m; walls all round\ndotted: water hump (radius %.0f m,\n%.1f m at the centre)'
                        % (H0, HUMP_L / 2, H0 + 2 * HUMP_A)), ha='left', va='center')
    F.dim(a, (0, -6), (NX * DX, -6), '%.0f m' % (NX * DX))
    cb = fig.colorbar(im, ax=a, shrink=0.8, pad=0.02)
    cb.set_label(T('初期水深 (m)', 'initial depth (m)'))
    a.set_xlim(-2, NX * DX + 2)
    a.set_ylim(-10, NY * DX + 2)
    a.set_aspect('equal')
    a.set_xticks([0, 25, 50, 75, 100])
    a.set_yticks([0, 25, 50, 75, 100])
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面(%d × %d セル、Δx = %.0f m)' % (NX, NY, DX), '(a) Plan (%d × %d cells, Δx = %.0f m)' % (NX, NY, DX)))

    # (c) 物質の経路(台帳 wq.csv の列)
    def box(x, y, w, h, title, body):
        F.rect(c, x, y, w, h, 'white', ec=F.TEXT2, lw=1.0, zorder=2)
        c.text(x + w / 2, y + h - 0.25, title, ha='center', va='top', fontsize=9, color=F.TEXT, zorder=3)
        c.text(x + w / 2, y + 0.22, body, ha='center', va='bottom', fontsize=7.5, color=F.TEXT2, zorder=3)
    box(3.0, 7.0, 4.0, 1.5, T('点源', 'point source'), 'in_point')
    box(2.0, 3.9, 6.0, 2.0, T('地表の水', 'surface water'),
        T('mass_surface\n溶存 f_d + 粒子態 1 − f_d', 'mass_surface\ndissolved f_d + particulate 1 − f_d'))
    box(-0.2, 0.0, 4.2, 2.0, T('地下', 'groundwater'), 'mass_gw')
    box(6.0, 0.0, 4.2, 2.0, T('表面蓄積プール', 'surface pool'), T('mass_pool(分布 B)', 'mass_pool (map B)'))
    kw = dict(arrowstyle='-|>', color=F.FLOW, lw=1.4, mutation_scale=11)
    c.annotate('', xy=(5.0, 5.95), xytext=(5.0, 6.95), arrowprops=kw)
    c.annotate('', xy=(2.0, 2.05), xytext=(3.4, 3.85), arrowprops=kw)
    c.annotate('', xy=(8.0, 2.05), xytext=(6.6, 3.85), arrowprops=kw)
    F.label(c, 5.3, 6.45, T('%.0f g/s' % P['LOAD'], '%.0f g/s' % P['LOAD']), ha='left', va='center')
    F.label(c, 2.45, 3.2, T('to_gw: 溶存分 f_d\nだけが浸透', 'to_gw: only the\ndissolved f_d\ninfiltrates'),
            ha='right', va='center')
    F.label(c, 7.55, 3.2, T('settle: 粒子態 1 − f_d が\n浮遊砂の w_f で沈む', 'settle: particulate\n1 − f_d sinks at w_f\nof the sediment'),
            ha='left', va='center')
    F.note(c, 5.0, -0.35, T('f_d = 1 / (1 + K_d C_ss)。%s と %s\n洗い出し(再懸濁)は使わない'
                           % (kd_label(P['KD']), kd_label(PH['KD'])),
                           'f_d = 1 / (1 + K_d C_ss); %s and %s\nno washoff (resuspension)'
                           % (kd_label(P['KD']), kd_label(PH['KD']))), ha='center', va='top', fontsize=8)
    c.set_xlim(-0.6, 10.6)
    c.set_ylim(-1.5, 8.8)
    c.axis('off')
    c.set_title(T('(c) 物質の経路(台帳 wq.csv の列)', '(c) Paths of the mass (columns of wq.csv)'))

    # (b) 中心を通る断面(行 j = JS)
    zb = np.zeros(NX)
    eta = H0 + hump(xc, np.full(NX, YS))
    zmin = F.section(b, xc, zb, eta, zmin=-0.75, cells=False)
    b.fill_between([0, NX * DX], [-0.75, -0.75], [0, 0], facecolor='none', hatch='....', edgecolor=F.GROUND_LINE,
                   lw=0, zorder=2.5)
    b.plot([0, 0], [zmin, 2.0], color=F.WALL, lw=2.4, zorder=6)
    b.plot([NX * DX, NX * DX], [zmin, 2.0], color=F.WALL, lw=2.4, zorder=6)
    b.annotate('', xy=(XS, H0 + 2 * HUMP_A + 0.02), xytext=(XS, 1.92),
               arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.4, mutation_scale=10), zorder=7)
    F.label(b, XS + 1.5, 1.8, T('点源 %.0f g/s' % P['LOAD'], 'point source %.0f g/s' % P['LOAD']), ha='left', va='center')
    for x0, x1 in ((40.0, 27.0), (61.0, 74.0)):
        b.annotate('', xy=(x1, 0.72), xytext=(x0, 0.72),
                   arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.2, mutation_scale=9), zorder=7)
    F.label(b, 76.0, 1.2, T('水の山が崩れて四方へ広がり、\n床の砂を巻き上げる(浮遊砂)',
                            'the hump collapses and spreads in all\ndirections, lifting sand from the bed'),
            ha='left', va='center')
    for x in (12.0, 88.0):
        b.annotate('', xy=(x, -0.2), xytext=(x, 0.35),
                   arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.2, mutation_scale=9), zorder=7)
    F.label(b, 13.0, 0.25, T('浸透 K_sv = %.0f mm/h(一定)' % P['KSV'], 'infiltration K_sv = %.0f mm/h (constant)' % P['KSV']),
            ha='left', va='center')
    F.label(b, 50.5, -0.45, T('可動層・土層 %.0f m(下へ続く)。浮遊砂 d50 = %.1f mm' % (P['SD'], P['D50'] * 1e3),
                              'movable and soil layer %.0f m (continues below); suspended sand d50 = %.1f mm'
                              % (P['SD'], P['D50'] * 1e3)), ha='center', va='center')
    b.set_xlim(-1, NX * DX + 1)
    b.set_ylim(zmin, 2.1)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('高さ (m)', 'elevation (m)'))
    b.set_title(T('(b) 中心を通る断面(行 j = %d。初期)' % JS, '(b) Section through the centre (row j = %d; initial)' % JS))
    F.grid(b, axis='y')
    F.save(fig, 'setup.webp')


def result():
    W = {sub: read_wq(sub) for sub, _ in RUNS}
    fig = F.plt.figure(figsize=(11.0, 8.0))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 0.95], hspace=0.38)
    top = gs[0].subgridspec(1, 2, wspace=0.26)
    a = fig.add_subplot(top[0, 0])
    b = fig.add_subplot(top[0, 1])
    bot = gs[1].subgridspec(1, 7, width_ratios=[1, 1, 0.06, 0.5, 1, 1, 0.06], wspace=0.12)
    maps = [fig.add_subplot(bot[0, k]) for k in (0, 1, 4, 5)]
    cax = [fig.add_subplot(bot[0, 2]), fig.add_subplot(bot[0, 6])]

    # (a) 貯留の質量(mass_gw = to_gw、mass_pool = settle)
    styles = (('-', 'o', None), ((0, (4, 2)), 's', 'white'))
    stores = (('mass_surface_g', T('地表 mass_surface', 'surface mass_surface')),
              ('mass_pool_g', T('プール mass_pool = settle', 'pool mass_pool = settle')),
              ('mass_gw_g', T('地下 mass_gw = to_gw', 'groundwater mass_gw = to_gw')))
    for (sub, kd), (ls, mk, mfc) in zip(RUNS, styles):
        w = W[sub]
        t = w['time_s']
        for n, (col, name) in enumerate(stores):
            a.plot(t[1:], w[col][1:], color=F.SERIES[n], lw=1.3, ls=ls, marker=mk, ms=4.5,
                   mfc=mfc or F.SERIES[n], label=name if sub == 'result' else None)
    t = W['result']['time_s']
    a.plot(t[1:], W['result']['in_point_g'][1:], color=F.THEORY, lw=0, marker='+', ms=8,
           label=T('投入 in_point = %.0f g/s × t' % P['LOAD'], 'input in_point = %.0f g/s × t' % P['LOAD']))
    a.plot([], [], color=F.TEXT2, lw=1.3, ls='-', marker='o', ms=4.5, label=kd_label(P['KD']))
    a.plot([], [], color=F.TEXT2, lw=1.3, ls=(0, (4, 2)), marker='s', ms=4.5, mfc='white', label=kd_label(PH['KD']))
    lo, hi = W['result'], W['result_hi']
    F.note(a, 8.3, 1.6e-6, T('%.0f s(判定 3):\nsettle %.3f → %.1f g\nto_gw %.4f → %.4f g'
                            % (P['TT'], lo['settle_g'][-1], hi['settle_g'][-1], lo['to_gw_g'][-1], hi['to_gw_g'][-1]),
                            'at %.0f s (item 3):\nsettle %.3f → %.1f g\nto_gw %.4f → %.4f g'
                            % (P['TT'], lo['settle_g'][-1], hi['settle_g'][-1], lo['to_gw_g'][-1], hi['to_gw_g'][-1])),
           ha='right', va='bottom')
    a.set_yscale('log')
    a.set_xlim(0.5, 8.5)
    a.set_ylim(1e-6, 1e7)
    a.set_xlabel(T('時刻 (s)', 'time (s)'))
    a.set_ylabel(T('質量 (g)', 'mass (g)'))
    a.set_title(T('(a) 貯留の質量(実線 %s、破線 %s)' % (kd_label(P['KD']), kd_label(PH['KD'])),
                  '(a) Stored mass (solid %s, dashed %s)' % (kd_label(P['KD']), kd_label(PH['KD']))))
    a.legend(loc='upper left', ncol=2, fontsize=7.5, columnspacing=1.0, handlelength=2.4)
    F.grid(a, axis='y')

    # (b) 閉合の残差(判定 2)
    floor = 1e-12
    F.band(b, 1e-13, TOL, label=T('許容(相対 1e-6。判定は最後の行)', 'tolerance (relative 1e-6; the last row is judged)'))
    for n, ((sub, kd), (ls, mk, mfc)) in enumerate(zip(RUNS, styles)):
        w = W[sub]
        tot = w['mass_surface_g'] + w['mass_gw_g'] + w['mass_pool_g']
        r = np.abs(tot[1:] - w['in_point_g'][1:]) / w['in_point_g'][1:]
        b.plot(w['time_s'][1:], np.maximum(r, floor), color=F.SERIES[n], lw=0, marker=mk, ms=6,
               mfc=mfc or F.SERIES[n], label=T('|和 − in_point| / in_point、', '|sum − in_point| / in_point, ') + kd_label(kd))
    F.note(b, 4.5, 2e-12, T('和 = mass_surface + mass_gw + mass_pool\n差は印字の 8 桁目の丸めの大きさ',
                            'sum = mass_surface + mass_gw + mass_pool\nthe differences are of the size of the 8th printed digit'),
           ha='center', va='bottom')
    b.set_yscale('log')
    b.set_xlim(0.5, 8.5)
    b.set_ylim(1e-13, 1e-3)
    b.set_xlabel(T('時刻 (s)', 'time (s)'))
    b.set_ylabel(T('相対の残差', 'relative residual'))
    b.set_title(T('(b) 台帳の閉合(判定 2)', '(b) Closure of the ledger (item 2)'))
    b.legend(loc='upper left', fontsize=7.5)
    F.grid(b, axis='y')

    # (c)〜(f) 最後の出力の濃度 C と表面蓄積プール B(点源のまわりを拡大)
    half = 8.5
    letters = ('c', 'd', 'e', 'f')
    spec = (('C9998', 'C', 'mg/L', LogNorm(1e-2, 1e3)), ('B9998', 'B', 'kg/ha', LogNorm(1e-4, 1e2)))
    k = 0
    for fn, sym, unit, norm in spec:
        for sub, kd in RUNS:
            ax = maps[k]
            v = np.loadtxt(os.path.join(HERE, sub, fn + '.txt'))
            im = ax.imshow(np.where(v > 0, v, np.nan), extent=[0, NX * DX, 0, NY * DX], origin='upper', cmap='viridis',
                           norm=norm, interpolation='nearest')
            ax.plot([XS], [YS], marker='+', ms=7, mew=1.2, color='white' if sym == 'C' else F.TEXT, zorder=5)
            ax.set_xlim(XS - half, XS + half)
            ax.set_ylim(YS - half, YS + half)
            ax.set_aspect('equal')
            ax.set_xticks([45, 50, 55])
            ax.set_yticks([45, 50, 55])
            if k % 2:
                ax.set_yticklabels([])
            if k == 0:
                ax.set_ylabel('y (m)')
            ax.set_xlabel('x (m)')
            ax.set_title('(%s) %s、%s' % (letters[k], sym, kd_label(kd)) if not F.EN else
                         '(%s) %s, %s' % (letters[k], sym, kd_label(kd)), fontsize=8.5)
            F.note(ax, 0.03, 0.03, T('最大 %.3g' % v.max(), 'max %.3g' % v.max()), transform=ax.transAxes,
                   ha='left', va='bottom', color=F.TEXT, fontsize=7.5)
            k += 1
        cb = fig.colorbar(im, cax=cax[0 if sym == 'C' else 1])
        cb.set_label('%s (%s)' % (sym, unit))
    F.save(fig, 'kdpart.webp')


if __name__ == '__main__':
    setup()
    result()
