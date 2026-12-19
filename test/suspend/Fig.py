#!/usr/bin/env python3
"""test/suspend の図: 閉領域の段波の浮遊砂(構成 1・2)と、等流の水路の巻き上げと沈降の釣り合い(構成 3・4)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/suspend.webp(構成 1・2)・figs/result_eq.webp(構成 3・4)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(param*.txt・make_eq.py・Check_suspend.py。水の山の形は src/user_initial.f90 の
initial_wave_hump)から描く。結果の図は ./Run.sh の結果を読む: 構成 1 は save_serial/、構成 2 は save/ の
state.dat(Run.sh は 2 つを同じ save/ に書き、構成 1 を save_serial/ に複製する。./Run_MPI.sh は save/ を
構成 1 の MPI の結果で上書きするので、Run.sh の直後に描く)、構成 3・4 は save_eq*/state.dat と result_eq*/ の
bil。判定の値は Check_suspend.py と同じ式で計算する。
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
import Check_suspend as C  # noqa: E402
import make_eq as M  # noqa: E402

MOUND_L, MOUND_A = 30.0, 1.0    # 水の山: 直径 30 m、高さ 1 m(user_initial.f90 の ll = 30、2 hh = 1)


def nml(path, key):
    """param*.txt から 1 つの値を読む(行頭の key = 値)。"""
    with open(os.path.join(HERE, path), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*([^!\s]+)' % key, line)
            if m:
                return float(m.group(1).strip("'\""))
    raise KeyError(key)


def mound(x, y):
    r = np.hypot(x - C.NX / 2.0, y - C.NY / 2.0)
    return np.where(r < MOUND_L / 2, MOUND_A / 2 * (np.cos(2 * np.pi * r / MOUND_L) + 1.0), 0.0)


def state(d, nx, ny):
    """state.dat の (h, z, hrs, hg, sd, hs) を (ny, nx) の配列で返す(行 0 = j = 1)。"""
    return [np.array(a).reshape(ny, nx) for a in C.read_state(os.path.join(HERE, d), nx * ny)]


# ---------------------------------------------------------------- 配置図
def setup():
    h0 = nml('param.txt', 'h0')
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.0], hspace=0.38)
    top = gs[0].subgridspec(1, 2, width_ratios=[1.0, 2.1], wspace=0.18)
    bot = gs[1].subgridspec(1, 2, width_ratios=[2.6, 1.0], wspace=0.22)
    a, b = fig.add_subplot(top[0]), fig.add_subplot(top[1])
    c, d = fig.add_subplot(bot[0]), fig.add_subplot(bot[1])

    # (a) 構成 1・2 の平面
    F.rect(a, 0, 0, C.NX, C.NY, F.WATER, zorder=1)
    th = np.linspace(0, 2 * np.pi, 200)
    for rr, al in ((MOUND_L / 2, 0.35), (MOUND_L / 4, 0.35)):
        a.fill(C.NX / 2 + rr * np.cos(th), C.NY / 2 + rr * np.sin(th), color=F.WATER_LINE, alpha=al, lw=0, zorder=2)
    a.plot([0, C.NX, C.NX, 0, 0], [0, 0, C.NY, C.NY, 0], color=F.WALL, lw=3.0, zorder=5)
    a.plot([0, C.NX], [C.NY / 2, C.NY / 2], color=F.TEXT2, lw=0.9, ls=(0, (4, 3)), zorder=4)
    F.label(a, 3, C.NY / 2 + 3, T('中央行(断面)', 'central row (section)'), ha='left', va='bottom')
    F.label(a, C.NX / 2, C.NY / 2 - MOUND_L / 2 - 3, T('水の山 +1 m\n(半径 15 m)', 'water mound +1 m\n(radius 15 m)'),
            ha='center', va='top')
    F.label(a, C.NX / 2, 88, T('静水 h₀ = %.1f m' % h0, 'still water h₀ = %.1f m' % h0), ha='center')
    F.note(a, C.NX / 2, 104, T('四周は壁', 'walls on all sides'), ha='center', va='bottom')
    F.dim(a, (0, -9), (C.NX, -9), '%d m' % C.NX)
    a.set_xlim(-4, C.NX + 4)
    a.set_ylim(-15, C.NY + 9)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 構成 1・2: 閉領域の平面', '(a) Configs. 1, 2: plan'))

    # (b) 構成 1・2 の中央行の断面
    xc = np.arange(C.NX) + 0.5
    eta = h0 + mound(xc, np.full_like(xc, C.NY / 2.0))
    zmin = F.section(b, xc, np.zeros_like(xc), eta, zmin=-0.45, cells=False)
    for xw in (0.0, float(C.NX)):
        b.plot([xw, xw], [zmin, 1.75], color=F.WALL, lw=3.0, zorder=6)
    F.dim(b, (12, 0), (12, h0), 'h₀ = %.1f m' % h0, offset=(7.5, 0))
    F.dim(b, (C.NX / 2 + 4, h0), (C.NX / 2 + 4, h0 + MOUND_A), '+1 m', offset=(4.5, 0))
    F.dim(b, (C.NX / 2 - MOUND_L / 2, 1.62), (C.NX / 2, 1.62), '15 m')
    F.label(b, C.NX / 2, -0.24, T('可動層 sd₀ = %g m(空隙率 λ = %.1f)、地盤高 z₀ = 0、粗度 n = 0.03'
                                 % (C.SD0, C.PORO),
                                 'erodible layer sd₀ = %g m (porosity λ = %.1f), bed z₀ = 0, roughness n = 0.03'
                                 % (C.SD0, C.PORO)), ha='center', va='center', bbox=None)
    b.set_xlim(-3, C.NX + 3)
    b.set_ylim(zmin, 1.85)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 中央行の断面(t = 0)。8 s 後まで計算する', '(b) Central-row section (t = 0); run for 8 s'))

    # (c) 構成 3・4 の水路の縦断
    yd = np.arange(M.NY) + 0.5                       # 流下距離 = セル中心(北端 = 0)
    zb = M.Z0 - M.S * yd
    c.fill_between(yd, zb - 0.9, zb, color=F.GROUND, lw=0, zorder=1)
    c.plot(yd, zb, color=F.GROUND_LINE, lw=0.9, zorder=3)
    c.fill_between(yd, zb, zb + M.H0, color=F.WATER, lw=0, zorder=2)
    c.plot(yd, zb + M.H0, color=F.WATER_LINE, lw=1.2, zorder=4)
    c.plot(yd, zb + M.BANK, color=F.HIGH, lw=1.2, ls=(0, (5, 3)), zorder=3)
    F.note(c, 600, M.Z0 - M.S * 600 + M.BANK + 0.18, T('両側の乾いた地盤の天端(河床 +%g m)' % M.BANK,
                                                      'top of the dry banks (bed +%g m)' % M.BANK))
    F.arrow(c, (-62, M.Z0 + 1.9), (-2, M.Z0 + 0.6),
            T('清水の区間流入 Q = %.6f m³/s' % C.EQ_Q, 'clear-water inflow Q = %.6f m³/s' % C.EQ_Q),
            text_xy=(-70, M.Z0 + 2.1), ha='left', va='bottom')
    F.arrow(c, (M.NY - 30, M.Z0 - M.S * M.NY + 0.25), (M.NY + 45, M.Z0 - M.S * M.NY + 0.25),
            T('自由流出', 'free outflow'), text_xy=(M.NY - 40, M.Z0 - M.S * M.NY + 0.55), ha='center')
    F.label(c, 470, M.Z0 - M.S * 470 - 1.05, T('河床勾配 S = %g、n = %g、可動層 sd₀ = %g m'
                                              % (M.S, M.N, C.SD0),
                                              'bed slope S = %g, n = %g, erodible layer sd₀ = %g m'
                                              % (M.S, M.N, C.SD0)), ha='center', va='top', bbox=None)
    F.label(c, 150, M.Z0 - M.S * 150 + M.H0 + 0.12, T('等流水深 h_n = %.1f m' % M.H0,
                                                     'uniform depth h_n = %.1f m' % M.H0),
            ha='left', va='bottom')
    bars = [(C.EQ_ADAPT, 7.25, T('適応 10〜60 m(項目 (2))', 'adaptation 10–60 m (item (2))')),
            (C.EQ_UNI, 6.65, T('等流・定常 20〜350 m(項目 (0))', 'uniform 20–350 m (item (0))')),
            (C.EQ_PLATEAU, 6.05, T('平衡 250〜350 m(項目 (1))', 'equilibrium 250–350 m (item (1))'))]
    for (j1, j2), yb, txt in bars:
        F.rect(c, j1 - 1, yb - 0.17, j2 - j1 + 1, 0.34, F.WINDOW, ec=F.GROUND_LINE, lw=0.6, zorder=4)
        F.note(c, j2 + 12, yb, txt, va='center', color=F.TEXT)
    F.note(c, 880, 6.3, T('400 m より下流は\n下流端の水面低下\n(判定しない)',
                          'below 400 m: drawdown\ntoward the outlet\n(not judged)'), ha='center', va='center')
    c.set_xlim(-75, M.NY + 60)
    c.set_ylim(5.6, 13.0)
    c.set_xlabel(T('流下距離 (m)(北端の流入から)', 'distance downstream (m) from the inflow at the north end'))
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    c.set_title(T('(c) 構成 3・4: 幅 1 セルの水路の縦断(Δy = 1 m、%d セル)' % M.NY,
                  '(c) Configurations 3, 4: long profile of the 1-cell channel (Δy = 1 m, %d cells)' % M.NY))
    F.grid(c, 'y')

    # (d) 構成 3・4 の水路の横断
    xs = np.arange(M.NX) + 0.5
    zr = np.array([M.BANK, 0.0, M.BANK])
    F.section(d, xs, zr, np.array([M.BANK, M.H0, M.BANK]), zmin=-0.7)
    F.dim(d, (1.0, -0.35), (2.0, -0.35), 'Δx = 1 m')
    F.dim(d, (2.62, 0), (2.62, M.BANK), '+%g m' % M.BANK, offset=(0.0, 0.25))
    F.dim(d, (1.5, 0), (1.5, M.H0), '%.1f m' % M.H0, offset=(0.0, 0.62))
    F.note(d, 0.5, M.BANK + 0.12, T('乾いた地盤', 'dry ground'), ha='center', va='bottom')
    F.note(d, 2.5, M.BANK + 0.12, T('乾いた地盤', 'dry ground'), ha='center', va='bottom')
    d.set_xlim(-0.1, 3.1)
    d.set_ylim(-0.7, 2.75)
    d.set_xlabel('x (m)')
    d.set_ylabel(T('河床からの高さ (m)', 'height above the bed (m)'))
    d.set_title(T('(d) 水路の横断', '(d) Channel cross-section'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 構成 1・2
def conservation_values(st):
    h, z, hrs, hg, sd, hs = st
    # Check_suspend.py と同じ順の逐次の和(numpy の和は丸めの順が違い、0 が ±1e-16 になる)
    return dict(solids=sum(hs.ravel().tolist()) + (1.0 - C.PORO) * sum((z - C.Z0).ravel().tolist()),
                ident=np.abs((sd - C.SD0) - (z - C.Z0)).max(),
                hs=hs.max(), dz=np.abs(z - C.Z0).max())


def result_bore():
    cfg = [('save_serial', T('構成 1(線形式)', 'config. 1 (linear)')),
           ('save', T('構成 2(板倉・岸)', 'config. 2 (Itakura–Kishi)'))]
    sts = [state(dd, C.NX, C.NY) for dd, _ in cfg]
    vals = [conservation_values(st) for st in sts]

    fig = F.plt.figure(figsize=(11.0, 8.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1.0], hspace=0.36, wspace=0.40)
    a, b = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
    c, d = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
    ext = (0, C.NX, 0, C.NY)
    th = np.linspace(0, 2 * np.pi, 200)
    h1, z1, _, _, _, hs1 = sts[0]
    for ax, fld, cmap, ttl, cl in (
            (a, np.maximum(-(z1 - C.Z0), 0.0) * 1e3, 'Oranges',
             T('(a) 構成 1: 侵食深 −(z − z₀)(t = 8 s)', '(a) Config. 1: erosion depth −(z − z₀) (t = 8 s)'),
             T('侵食深 (mm)', 'erosion depth (mm)')),
            (b, hs1 * 1e3, 'Blues',
             T('(b) 構成 1: 浮遊砂 hs(t = 8 s)', '(b) Config. 1: suspended sediment hs (t = 8 s)'),
             T('hs (mm)', 'hs (mm)'))):
        im = ax.imshow(fld, origin='upper', extent=ext, cmap=cmap, vmin=0.0, interpolation='nearest')
        cb = fig.colorbar(im, ax=ax, shrink=0.86, pad=0.02)
        cb.set_label(cl)
        ax.plot(C.NX / 2 + MOUND_L / 2 * np.cos(th), C.NY / 2 + MOUND_L / 2 * np.sin(th), color=F.TEXT2, lw=0.8,
                ls=(0, (2, 2)))
        ax.plot([0, C.NX], [C.NY / 2, C.NY / 2], color=F.TEXT2, lw=0.7, ls=(0, (4, 3)))
        ax.set_xlabel('x (m)')
        ax.set_ylabel('y (m)')
        ax.set_title(ttl)
    F.note(a, 2, 3, T('点線: 初期の水の山の縁(半径 15 m)', 'dotted: edge of the initial mound (radius 15 m)'),
           color=F.TEXT)

    # (c) 中央行の断面
    xc = np.arange(C.NX) + 0.5
    jc = C.NY // 2
    for k, (st, (_, lab)) in enumerate(zip(sts, cfg)):
        z, hs = st[1], st[5]
        c.plot(xc, -(z[jc] - C.Z0) * 1e3, color=F.SERIES[k], lw=1.3, label=T('%s 侵食深' % lab, '%s erosion depth' % lab))
        c.plot(xc, hs[jc] * 1e3, color=F.SERIES[k], lw=1.1, ls=(0, (4, 2)), label='%s hs' % lab)
    c.axvspan(C.NX / 2 - MOUND_L / 2, C.NX / 2 + MOUND_L / 2, color=F.WINDOW, lw=0, zorder=0)
    F.note(c, C.NX / 2, 2.75, T('初期の水の山', 'initial mound'), ha='center')
    c.set_xlim(0, C.NX)
    c.set_ylim(0, 4.6)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('侵食深・hs (mm)', 'erosion depth, hs (mm)'))
    c.set_title(T('(c) 中央行の断面(t = 8 s)', '(c) Central row (t = 8 s)'))
    c.legend(loc='upper left', ncol=1, fontsize=7.5)
    F.grid(c)

    # (d) 判定の値(対数)。合格の範囲を灰色で塗る
    lo, hi = 1e-17, 1e-1
    items = [('solids', '<', C.TOL_SUM, T('(1) 固体総量\n|Σhs + (1−λ)Σ(z−z₀)|', '(1) total solids\n|Σhs + (1−λ)Σ(z−z₀)|')),
             ('ident', '<', C.TOL_SD, T('(2) 共動更新\nmax|(sd−sd₀) − (z−z₀)|', '(2) co-update\nmax|(sd−sd₀) − (z−z₀)|')),
             ('hs', '>', C.MIN_HS, T('(3) 活性 max hs', '(3) max hs')),
             ('dz', '>', C.MIN_DZ, T('(3) 活性 max|z − z₀|', '(3) max|z − z₀|'))]
    for r, (key, op, thr, name) in enumerate(items):
        y = len(items) - 1 - r
        x0, x1 = (lo, thr) if op == '<' else (thr, hi)
        F.rect(d, x0, y - 0.32, x1 - x0, 0.64, F.BAND, zorder=0)
        d.plot([thr, thr], [y - 0.36, y + 0.36], color=F.THEORY, lw=1.0)
        F.note(d, thr * (0.6 if op == '<' else 1.6), y + 0.40, '%s %.0e' % (op, thr),
               ha='right' if op == '<' else 'left', va='center')
        for k, mk in enumerate(('o', 's')):
            v = vals[k][key]
            yy = y + (0.12 if k == 0 else -0.12)
            if v == 0.0:
                d.plot([lo * 1.6], [yy], marker='<', ms=6, color=F.SERIES[k], ls='none')
                F.note(d, lo * 3.0, yy, T('= 0(厳密)', '= 0 (exact)'), va='center', color=F.TEXT)
            else:
                d.plot([abs(v)], [yy], marker=mk, ms=6, color=F.SERIES[k], mec='white', mew=0.6, ls='none',
                       label=cfg[k][1] if r == 2 else None)
    d.set_xscale('log')
    d.set_xlim(lo, hi)
    d.set_ylim(-0.6, len(items) - 0.35)
    d.set_yticks(range(len(items)))
    d.set_yticklabels([it[3] for it in items][::-1], fontsize=8)
    d.set_xlabel(T('値(m・セル、m)', 'value (m·cell, m)'))
    d.set_title(T('(d) 判定の値。灰色が合格の範囲', '(d) Judged values; grey = pass region'))
    d.legend(loc='lower left', bbox_to_anchor=(0.0, 0.17))
    F.grid(d, 'x')
    F.save(fig, 'suspend.webp')
    for (dd, _), v in zip(cfg, vals):
        print('%-12s solids %.3e  co-update %.3e  max hs %.3e m  max|dz| %.3e m' % (dd, v['solids'], v['ident'],
                                                                                v['hs'], v['dz']))


# ---------------------------------------------------------------- 構成 3・4
def eq_values(case):
    """Check_suspend.check_equilibrium と同じ量を返す(水路の列 i = 2、j = 1..1000)。"""
    cs = C.EQ_CASES[case]
    wf = cs['wf'] if cs['wf'] > 0.0 else C.rubey_wf(C.D50)
    beta = cs['beta']
    h, z, hrs, hg, sd, hs = [a[:, 1] for a in state(cs['save'], C.EQ_NX, C.EQ_NY)]
    rd = lambda name, k: np.array(C.read_bil(os.path.join(HERE, cs['res']), name, k)).reshape(C.EQ_NY, C.EQ_NX)[:, 1]
    vv, hs2, hs3 = rd('V', 9998), rd('Hs', 2), rd('Hs', 3)
    j = np.arange(1, C.EQ_NY + 1)
    sel = lambda r: (j >= r[0]) & (j <= r[1])
    vn = C.EQ_Q / C.EQ_HN
    taus = C.taus_of(vv, h)                       # 斜面に沿うせん断を含む(Check と同じ式)
    ceq = np.array([C.ceq_of(cs, t, wf) for t in taus])
    dev_c = (hs / h) / (ceq / beta) - 1.0
    heq = hs[sel(C.EQ_PLATEAU)].mean()
    j1, j2 = C.EQ_ADAPT
    lam = math.log((heq - hs[j1 - 1]) / (heq - hs[j2 - 1])) / (j2 - j1)
    hm = h[sel(C.EQ_ADAPT)].mean()
    b = wf * beta * C.EQ_DT / hm
    cc = C.EQ_Q * C.EQ_DT / (hm * C.EQ_DY)
    k = b / (2.0 * cc * (1.0 - b))
    lam_d = -math.log((1.0 - k) / (1.0 + k))
    lam_c = wf * beta * C.EQ_DY / C.EQ_Q
    rates = np.log((heq - hs[j1 - 1:j2 - 1]) / (heq - hs[j1:j2]))
    return dict(j=j, h=h, hs=hs, dev_h=h / C.EQ_HN - 1.0, dev_c=dev_c, heq=heq, lam=lam, lam_d=lam_d, lam_c=lam_c,
                eh=np.abs(h[sel(C.EQ_UNI)] / C.EQ_HN - 1.0).max(), ev=np.abs(vv[sel(C.EQ_UNI)] / vn - 1.0).max(),
                es=np.abs(hs2[:C.EQ_UNI[1]] / hs3[:C.EQ_UNI[1]] - 1.0).max(),
                eq=np.abs(dev_c[sel(C.EQ_PLATEAU)]).max(), spread=(rates.max() - rates.min()) / lam,
                ceq_mid=ceq[(C.EQ_PLATEAU[0] + C.EQ_PLATEAU[1]) // 2 - 1], wf=wf, beta=beta)


def result_eq():
    cases = [('eq', T('構成 3(線形式、β = 1.5)', 'config. 3 (linear, β = 1.5)'), T('構成 3', 'config. 3')),
             ('eq_ik', T('構成 4(板倉・岸、β = 1)', 'config. 4 (Itakura–Kishi, β = 1)'), T('構成 4', 'config. 4'))]
    ev = [eq_values(cs) for cs, _, _ in cases]
    fig, axs = F.figure(2, 2, width=11.0, height=7.8, gridspec_kw=dict(wspace=0.30, hspace=0.42))
    (a, b), (c, d) = axs
    j1, j2 = C.EQ_ADAPT

    # (a) 平衡までの不足の減り方(対数)
    for k, (v, (_, lab, _)) in enumerate(zip(ev, cases)):
        dfc = (v['heq'] - v['hs']) / v['heq']
        n = 200
        xx = np.arange(n) + 0.5
        a.plot(xx, dfc[:n], color=F.SERIES[k], lw=1.4, label=lab)
        a.plot(xx, dfc[j1 - 1] * np.exp(-v['lam_d'] * (xx - (j1 - 0.5))), color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
               label=T('離散の予測', 'discrete prediction') if k == 0 else None)
        a.plot(xx, dfc[j1 - 1] * np.exp(-v['lam_c'] * (xx - (j1 - 0.5))), color=F.THEORY, lw=0.9, ls=(0, (1, 1.5)),
               label=T('連続の解', 'continuous solution') if k == 0 else None)
    a.axvspan(j1 - 1, j2, color=F.WINDOW, lw=0, zorder=0)
    F.note(a, (j1 + j2) / 2, 1.6e-6, T('判定\n10〜60 m', 'judged\n10–60 m'), ha='center', va='bottom')
    a.set_yscale('log')
    a.set_xlim(0, 200)
    a.set_ylim(1e-6, 2.0)
    a.set_xlabel(T('流下距離 (m)', 'distance downstream (m)'))
    a.set_ylabel(T('平衡までの不足 1 − hs/hs_eq', 'deficit 1 − hs/hs_eq'))
    a.set_title(T('(a) 清水の流入点からの適応(t = 3600 s)', '(a) Adaptation from the clear-water inflow (t = 3600 s)'))
    a.legend(loc='upper right')
    F.grid(a)

    # (b) セルごとの減衰率 / 離散の予測
    F.band(b, 1.0 - C.TOL_RATE, 1.0 + C.TOL_RATE, label=T('許容 1 ± 1e-3(10〜60 m の平均)',
                                                          'limit 1 ± 1e-3 (mean over 10–60 m)'))
    b.axhline(1.0, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('離散の予測', 'discrete prediction'))
    n = 120
    for k, (v, (_, lab, short)) in enumerate(zip(ev, cases)):
        dfc = v['heq'] - v['hs']
        rate = np.log(dfc[:n] / dfc[1:n + 1]) / v['lam_d']
        b.plot(np.arange(1, n + 1), rate, color=F.SERIES[k], lw=1.2, marker='o', ms=2.5, label=short)
        b.axhline(v['lam_c'] / v['lam_d'], color=F.THEORY, lw=0.9, ls=(0, (1, 1.5)),
                  label=T('連続の解', 'continuous solution') if k == 0 else None)
        F.note(b, 118, v['lam_c'] / v['lam_d'] + (0.0012 if k == 1 else -0.0012), short, ha='right',
               va='bottom' if k == 1 else 'top')
    b.axvspan(j1, j2, color=F.WINDOW, lw=0, zorder=0)
    F.note(b, 9, 0.9815, T('← 流入点の近くの面は 1 次風上\n  (最初の 2 面は 0.62・0.89 で図の外)',
                          '← faces next to the inflow are first-order\n  upwind (the first two, 0.62 and 0.89, are off below)'),
           va='center')
    b.set_xlim(0, n)
    b.set_ylim(0.96, 1.008)
    b.set_xlabel(T('流下距離 (m)(セル j と j + 1 の間の面)', 'distance downstream (m) (face between cells j and j + 1)'))
    b.set_ylabel(T('セルごとの減衰率 / 離散の予測', 'decay rate per cell / discrete prediction'))
    b.set_title(T('(b) 不足の減衰率', '(b) Decay rate of the deficit'))
    b.legend(loc='lower right', ncol=1, fontsize=7.5)
    F.grid(b)

    # (c) 水路の全体: 等流と平衡からのずれ
    for k, (v, (_, lab, short)) in enumerate(zip(ev, cases)):
        xx = v['j'] - 0.5
        b_h, = c.plot(xx, np.abs(v['dev_h']), color=F.SERIES[k], lw=1.2, label='%s |h/h_n − 1|' % short)
        c.plot(xx, np.abs(v['dev_c']), color=F.SERIES[k], lw=1.0, ls=(0, (4, 2)), label='%s |C/(C_eq/β) − 1|' % short)
    F.band(c, 1e-9, C.TOL_EQ, label=T('許容 1e-5', 'limit 1e-5'))
    for (r1, r2), yb, txt in ((C.EQ_UNI, 3e-2, T('等流 20〜350 m', 'uniform 20–350 m')),
                              (C.EQ_PLATEAU, 3e-3, T('平衡 250〜350 m', 'equilibrium 250–350 m'))):
        c.plot([r1 - 1, r2], [yb, yb], color=F.TEXT2, lw=2.0, solid_capstyle='butt')
        F.note(c, (r1 + r2) / 2, yb * 1.6, txt, ha='center', va='bottom', color=F.TEXT)
    c.set_yscale('log')
    c.set_xlim(0, 1000)
    c.set_ylim(1e-8, 30.0)
    c.set_xlabel(T('流下距離 (m)', 'distance downstream (m)'))
    c.set_ylabel(T('ずれ(絶対値)', 'deviation (absolute)'))
    c.set_title(T('(c) 等流と平衡からのずれ(t = 3600 s)', '(c) Deviation from uniform flow and equilibrium (t = 3600 s)'))
    c.legend(loc='upper right', ncol=2, fontsize=7)
    F.grid(c)

    # (d) 判定の値 / 許容
    items = [('eh', C.TOL_UNI, T('(0) 等流 h', '(0) uniform h')),
             ('ev', C.TOL_UNI, T('(0) 等流 V', '(0) uniform V')),
             ('es', C.TOL_STEADY, T('(0) 定常 hs', '(0) steady hs')),
             ('eq', C.TOL_EQ, T('(1) 平衡 C', '(1) equilibrium C')),
             ('rate', C.TOL_RATE, T('(2) 減衰率の比', '(2) ratio of rates')),
             ('spread', 1.0e-4, T('(2) 一様な比', '(2) geometric decay'))]
    F.band(d, 1e-4, 1.0, axis='x')
    d.axvline(1.0, color=F.THEORY, lw=1.0)
    for r, (key, tol, name) in enumerate(items):
        y = len(items) - 1 - r
        for k, (v, mk) in enumerate(zip(ev, ('o', 's'))):
            val = abs(v['lam'] / v['lam_d'] - 1.0) if key == 'rate' else v[key]
            d.plot([val / tol], [y + (0.12 if k == 0 else -0.12)], marker=mk, ms=6, color=F.SERIES[k], mec='white',
                   mew=0.6, ls='none', label=cases[k][2] if r == 0 else None)
    d.set_xscale('log')
    d.set_xlim(1e-3, 3.0)
    d.set_ylim(-0.6, len(items) - 0.4)
    d.set_yticks(range(len(items)))
    d.set_yticklabels([it[2] for it in items][::-1], fontsize=8)
    d.set_xlabel(T('判定の値 / 許容(1 未満で合格。灰色)', 'judged value / limit (pass below 1, grey)'))
    d.set_title(T('(d) 判定の余裕', '(d) Margins of the checks'))
    d.legend(loc='lower left', fontsize=8)
    F.grid(d, 'x')
    F.save(fig, 'result_eq.webp')
    for (cs, _, _), v in zip(cases, ev):
        print('%-6s eh %.1e ev %.1e es %.1e eq %.1e rate %.7f pred %.7f ratio %.6f cont %.7f (ratio %.5f) spread %.1e '
              'C_eq %.6e' % (cs, v['eh'], v['ev'], v['es'], v['eq'], v['lam'], v['lam_d'], v['lam'] / v['lam_d'],
                             v['lam_c'], v['lam'] / v['lam_c'], v['spread'], v['ceq_mid']))


def main():
    setup()
    if all(os.path.exists(os.path.join(HERE, dd, 'state.dat')) for dd in ('save_serial', 'save')):
        result_bore()
    else:
        print('state.dat in save_serial/ or save/ is missing; run ./Run.sh first')
    if all(os.path.exists(os.path.join(HERE, dd, 'state.dat')) for dd in ('save_eq', 'save_eq_ik')):
        result_eq()
    else:
        print('state.dat in save_eq/ or save_eq_ik/ is missing; run ./Run.sh first')


if __name__ == '__main__':
    main()
