#!/usr/bin/env python3
"""test/suspbeta の図: 沈降の係数 β を濃度の鉛直分布から求める浮遊砂(f_suspbeta)・砂粒の粗度(sed_rn)・
van Rijn の巻き上げ関数(f_esform = 3)・川の流砂量の式の平衡濃度(f_esform = 4)。

  python3 Fig.py        → figs/setup.svg(配置)・figs/result.svg(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py・Check_suspbeta.py)から描く。結果の図は ./Run.sh の結果(save_<構成>/state.dat と
result_<構成>/ の bil)を読み、判定の値は Check_suspbeta.py と同じ関数で計算する。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_suspbeta as C  # noqa: E402
import make_init as M  # noqa: E402

COL = F.SERIES[:3]                       # 水路 A・B・C
YD = np.arange(M.NY) + 0.5               # 流下距離(セル中心)


# ---------------------------------------------------------------- 配置図
def setup():
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.05], hspace=0.42)
    top = gs[0].subgridspec(1, 2, width_ratios=[1.0, 2.0], wspace=0.16)
    bot = gs[1].subgridspec(1, 2, width_ratios=[1.5, 1.0], wspace=0.22)
    a, b = fig.add_subplot(top[0]), fig.add_subplot(top[1])
    c, d = fig.add_subplot(bot[0]), fig.add_subplot(bot[1])

    # (a) 3 本の水路の横断(河床からの高さ。岸は途中まで)
    zr, eta = np.full(M.NX, 0.26), np.full(M.NX, 0.26)
    for i, h, _ in M.CH:
        zr[i - 1], eta[i - 1] = 0.0, h
    F.section(a, np.arange(M.NX) + 0.5, zr, eta, zmin=-0.05)
    for k, (i, h, n) in enumerate(M.CH):
        F.label(a, i - 0.5, h + 0.012, 'h$_n$ = %g m\nn = %.3f' % (h, n), ha='center', va='bottom', fontsize=7.5)
        F.label(a, i - 0.5, 0.275, T('水路 ', 'channel ') + 'ABC'[k], ha='center', va='bottom', fontsize=8.5)
    a.set_xlim(-0.1, M.NX + 0.1)
    a.set_ylim(-0.05, 0.31)
    a.set_xlabel(T('x (m)(1 セル = 1 m。間の乾いた地盤は +%g m で、図は途中まで)' % M.BANK,
                   'x (m); one cell = 1 m; dry ground +%g m, cut' % M.BANK))
    a.set_ylabel(T('河床からの高さ (m)', 'height above the bed (m)'))
    a.set_title(T('(a) 水路 A・B・C の横断', '(a) Cross-section of channels A, B, C'))

    # (b) 水路の縦断と判定の区間
    zb = M.Z0 - M.S * YD
    b.fill_between(YD, zb - 0.2, zb, color=F.GROUND, lw=0, zorder=1)
    b.plot(YD, zb, color=F.GROUND_LINE, lw=0.9, zorder=3)
    b.fill_between(YD, zb, zb + 0.1, color=F.WATER, lw=0, zorder=2)
    b.plot(YD, zb + 0.1, color=F.WATER_LINE, lw=1.2, zorder=4)
    F.arrow(b, (-24, M.Z0 + 0.05), (-1, M.Z0 + 0.05), T('区間流入 q', 'inflow q'), text_xy=(-25, M.Z0 + 0.09), ha='left')
    ze = M.Z0 - M.S * M.NY + 0.05
    F.arrow(b, (M.NY, ze), (M.NY + 22, ze), T('自由流出', 'free outflow'), text_xy=(M.NY + 24, ze + 0.07), ha='right')
    F.label(b, 200, M.Z0 - M.S * 200 - 0.11, T('河床勾配 S = %g' % M.S, 'bed slope S = %g' % M.S), ha='center', bbox=None)
    for r, y, txt in ((C.J_EQ, 9.30, T('平衡(項目 1)', 'equilibrium (item 1)')),
                      (C.J_ADAPT[2], 9.19, T('適応(項目 2。水路 C)', 'adaptation (item 2, channel C)')),
                      (C.J_FEED, 9.08, T('給砂(項目 3)・等流と定常(項目 0。10 m から)',
                                         'feed (item 3); uniform, steady (item 0, from 10 m)'))):
        F.rect(b, r[0] - 1, y - 0.03, r[1] - r[0] + 1, 0.06, F.WINDOW, ec=F.GROUND_LINE, lw=0.6, zorder=4)
        F.note(b, r[1] + 4, y, txt, va='center', color=F.TEXT)
    b.set_xlim(-28, M.NY + 28)
    b.set_ylim(9.0, 10.28)
    b.set_xlabel(T('流下距離 (m)', 'distance downstream (m)'))
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 水路の縦断(水深 0.1 m の A・C)と判定の区間', '(b) Long profile (A and C, 0.1 m deep) and the judged sections'))

    # (c) 濃度の鉛直分布 c/C = β exp(−a z/h)
    zt = np.linspace(0, 1, 200)
    us = [math.sqrt(M_G * h * M.S) for _, h, _ in M.CH]
    aa = [0.005 / (0.2 * C.KAPPA * u) for u in us]
    curves = ((0.0, F.TEXT2, T('a → 0(鉛直に一様)', 'a → 0 (uniform)')),
              (aa[0], COL[0], T('a = %.2f(bp の A・C)' % aa[0], 'a = %.2f (A, C of bp)' % aa[0])),
              (aa[1], COL[1], T('a = %.2f(bp の B)' % aa[1], 'a = %.2f (B of bp)' % aa[1])),
              (6.0, COL[2], T('a = 6(弱い流れの例)', 'a = 6 (example of a weak flow)')))
    for a1, col, txt in curves:
        be = 1.0 if a1 == 0 else float(C.beta_of(a1))
        c.plot(be * np.exp(-a1 * zt), zt, color=col, lw=1.8, ls='--' if a1 == 0 else '-', label=txt + '  β = %.2f' % be)
        c.plot([be], [0], marker='o', ms=6, color=col, mec='white', mew=0.8, clip_on=False, zorder=6)
    c.set_xlim(0, 6.3)
    c.set_ylim(0, 1)
    c.set_xlabel(T('濃度と水深平均の濃度の比 c/C(河床の値が β)', 'concentration over its depth mean, c/C (the value at the bed is β)'))
    c.set_ylabel(T('河床からの高さ z/h', 'height above the bed, z/h'))
    c.legend(loc='upper right')
    c.set_title(T('(c) 濃度の鉛直分布と沈降の係数 β', '(c) Vertical concentration profile and the settling coefficient β'))
    F.grid(c)

    # (d) 池の平面
    F.rect(d, 0, 0, M.PN, M.PN, F.WATER, zorder=1)
    F.rect(d, 0, 0, M.PEDGE, M.PN, F.HIGH, zorder=2)
    F.rect(d, 0, M.PN - M.PEDGE, M.PN, M.PEDGE, F.HIGH, zorder=2)
    th = np.linspace(0, 2 * np.pi, 200)
    for rr in (M.PRAD, M.PRAD / 2):
        x, y = 17.5 + rr * np.cos(th), M.PN - 17.5 + rr * np.sin(th)
        inside = (x > M.PEDGE) & (y < M.PN - M.PEDGE)
        d.fill(np.where(inside, x, np.maximum(x, M.PEDGE)), np.where(inside, y, np.minimum(y, M.PN - M.PEDGE)),
               color=F.WATER_LINE, alpha=0.3, lw=0, zorder=3)
    d.plot([M.PN, 0, 0, M.PN], [0, 0, M.PN, M.PN], color=F.WALL, lw=3.0, zorder=5)
    F.label(d, 18, M.PN - 17.5, T('水の山\n+%g m' % M.PAMP, 'water mound\n+%g m' % M.PAMP), ha='center', va='center')
    F.label(d, 23, 4, T('静水の深さ %g m' % M.PH0, 'still water, %g m deep' % M.PH0), ha='center')
    F.label(d, M.PN / 2, M.PN - 3, T('岸(+%g m、土層)' % M.PBANK, 'bank (+%g m, soil layer)' % M.PBANK), ha='center', va='center')
    F.arrow(d, (M.PN - 4, 14), (M.PN + 5, 14), T('自由流出', 'free\noutflow'), text_xy=(M.PN + 1, 15.5), ha='left')
    F.dim(d, (0, -2.5), (M.PN, -2.5), '%d m' % M.PN)
    d.set_xlim(-2, M.PN + 11)
    d.set_ylim(-4.5, M.PN + 1)
    d.set_aspect('equal')
    d.axis('off')
    d.set_title(T('(d) 池の平面(pool・pmix)。n = 0.025', '(d) Plan of the pool (pool, pmix); n = 0.025'))
    F.save(fig, 'setup.svg')


M_G = C.GG


# ---------------------------------------------------------------- 結果の図
def result():
    ds = {tag: [C.channel(tag, k) for k in range(3)] for tag in C.CFG}
    fig, ax = F.figure(2, 2, width=11.0, height=7.8)
    fig.subplots_adjust(hspace=0.36, wspace=0.24)
    a, b, c, d = ax.flat

    # (a) β(a) と計算の値
    x = np.logspace(-3, 2.3, 400)
    a.plot(x, C.beta_of(x), color=F.THEORY, lw=1.4, label=T('β = a/(1 − e$^{−a}$)', 'β = a/(1 − e$^{−a}$)'))
    a.plot(x, np.ones_like(x), color=F.TEXT2, lw=0.9, ls=':')
    a.plot(x[x > 1], x[x > 1], color=F.TEXT2, lw=0.9, ls=':', label=T('漸近形 1 と a', 'asymptotes 1 and a'))
    same = [tag for tag in ds if tag not in ('lo', 'hi')]     # a(水深・勾配・w_f・c_k)が同じ構成は、点が重なるので同じ印
    for t, (tags, mk) in enumerate(((same, 'o'), (['lo'], 'v'), (['hi'], '^'))):
        for tag in tags:
            xa = [q['a'][C.seg(C.jeq(tag))].mean() for q in ds[tag]]
            yb = [(q['ceq'] / q['c'])[C.seg(C.jeq(tag))].mean() for q in ds[tag]]
            a.plot(xa, yb, ls='none', marker=mk, ms=8, color=F.SERIES[t], mec='white', mew=0.8, zorder=5 + t,
                   label=T('構成 ', 'config. ') + T('・', ', ').join(tags) if tag == tags[0] else None)
    a.set_xscale('log')
    a.set_yscale('log')
    a.set_xlabel(T('a = w$_f$/(c$_k$ κ u$_*$)', 'a = w$_f$/(c$_k$ κ u$_*$)'))
    a.set_ylabel(T('平衡の C$_{eq}$F/C(計算)と β(式)', 'C$_{eq}$F/C at equilibrium (computed) and β (formula)'))
    a.legend(loc='upper left')
    npt = sum(len(q) for q in ds.values())
    a.set_title(T('(a) 平衡の濃度から求めた β(%d 点)' % npt, '(a) β from the equilibrium concentration (%d points)' % npt))
    F.grid(a)

    # (b) 適応: 入口からの C/(C_eq/β)
    for k, q in enumerate(ds['bp']):
        r = q['c'] * q['beta'] / q['ceq']
        b.plot(YD[:60], r[:60], ls='none', marker='o', ms=4.5, color=COL[k], mec='white', mew=0.5,
               label=T('bp 水路 ', 'bp, channel ') + 'ABC'[k])
        _, ld, _ = C.rates(q, k)
        j0 = C.J_ADAPT[k][0]
        jj = np.arange(1, 61)
        b.plot(jj - 0.5, 1.0 - (1.0 - r[j0 - 1]) * np.exp(-ld * (jj - j0)), color=COL[k], lw=1.0)
    q = ds['rn'][0]
    b.plot(YD[:60], (q['c'] * q['beta'] / q['ceq'])[:60], color=F.SERIES[3], lw=1.6,
           label=T('rn(平衡の給砂)水路 A', 'rn (equilibrium feed), channel A'))
    b.set_ylim(0, 1.06)
    b.set_xlim(0, 60)
    b.set_xlabel(T('流下距離 (m)', 'distance downstream (m)'))
    b.set_ylabel(T('濃度と平衡の濃度の比 Cβ/C$_{eq}$', 'concentration over its equilibrium, Cβ/C$_{eq}$'))
    b.legend(loc='lower right')
    b.set_title(T('(b) 清水の流入からの適応(線は離散の予測)', '(b) Adaptation from clear water (lines: discrete prediction)'))
    F.grid(b)

    # (c) 判定の値と許容
    rows = []
    for tag, chans in ds.items():
        rows.append((T('平衡 ', 'equilibrium ') + tag,
                     [np.abs((q['c'] * q['beta'] / q['ceq'])[C.seg(C.jeq(tag))] - 1).max() for q in chans], C.TOL_EQ))
    rows.append((T('適応の率 bp', 'decay rate bp'),
                 [abs(np.divide(*C.rates(q, k)[:2]) - 1) for k, q in enumerate(ds['bp'])], C.TOL_RATE))
    for tag in C.FEED:
        rows.append((T('平衡の給砂 ', 'equilibrium feed ') + tag,
                     [np.abs((q['c'] * q['beta'] / q['ceq'])[C.seg(C.J_FEED)] - 1).max() for q in ds[tag]], C.TOL_FEED))
    for p in ('pool', 'pmix'):
        u, v = C.pool(p + '_rn'), C.pool(p + '_tf')
        rows.append((T('等価 %s(m)' % p, 'equivalence %s (m)' % p),
                     [max(float(np.abs(u[m] - v[m]).max()) for m in (0, 1, 4))], C.TOL_PAIR))
    for y, (_, vals, tol) in enumerate(rows):
        for k, v in enumerate(vals):
            c.plot([max(v, 1e-17)], [y], marker='o', ms=6, ls='none', mec='white', mew=0.7,
                   color=COL[k] if len(vals) == 3 else F.TEXT)
        c.plot([tol, tol], [y - 0.36, y + 0.36], color=F.SERIES[7], lw=2.0)
    for k in range(3):
        c.plot([], [], marker='o', ms=6, ls='none', color=COL[k], label=T('水路 ', 'channel ') + 'ABC'[k])
    c.plot([], [], color=F.SERIES[7], lw=2.0, label=T('許容', 'limit'))
    c.set_xscale('log')
    c.set_xlim(1e-17, 1e-1)
    c.set_yticks(range(len(rows)), [r[0] for r in rows])
    c.invert_yaxis()
    c.set_xlabel(T('式・組の相手との差(相対。等価の 2 行は m)', 'difference from the formula or the twin run (relative; m in the last two rows)'))
    c.legend(loc='upper left', bbox_to_anchor=(0.0, 0.72))
    c.set_title(T('(c) 判定の値と許容', '(c) Judged values and limits'))
    F.grid(c, 'x')

    # (d) 池の組の河床の変化(山の中心を通る行)
    z0 = np.loadtxt('zpool.txt')
    xm = np.arange(M.PN) + 0.5
    for t, (p, name) in enumerate((('pool', T('pool(単一粒径)', 'pool (single size)')),
                                   ('pmix', T('pmix(混合粒径。× 20)', 'pmix (mixed sizes, × 20)')))):
        fac = 1000.0 * (20.0 if p == 'pmix' else 1.0)
        u, v = C.pool(p + '_rn')[1] - z0, C.pool(p + '_tf')[1] - z0
        d.plot(xm, fac * u[17], color=F.SERIES[t], lw=1.6, label=name + ' sed_rn')
        d.plot(xm, fac * v[17], ls='none', marker='o', ms=4.0, mfc='none', mec=F.TEXT, mew=0.8,
               label='fluv_taufac' if t == 1 else None)
    d.axvspan(0, M.PEDGE, color=F.HIGH, alpha=0.35, lw=0, zorder=0)
    F.note(d, M.PEDGE / 2, 0.97, T('岸', 'bank'), ha='center', va='top', transform=d.get_xaxis_transform())
    d.set_xlim(0, M.PN)
    d.set_xlabel('x (m)')
    d.set_ylabel(T('河床の変化 (mm)', 'bed change (mm)'))
    d.legend(loc='lower left', bbox_to_anchor=(0.17, 0.02))
    d.set_title(T('(d) sed_rn = n$_s$(線)と fluv_taufac = (n$_s$/n)²(丸)の組',
                  '(d) Pairs: sed_rn = n$_s$ (lines), fluv_taufac = (n$_s$/n)² (circles)'))
    F.grid(d)
    F.save(fig, 'result.svg')


if __name__ == '__main__':
    setup()
    result()
