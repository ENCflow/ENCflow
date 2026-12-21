#!/usr/bin/env python3
"""test/dryfront の図: 乾いた水平な床のダム崩壊(前縁のエッジの流速 f_front_velocity)。

  python3 Fig.py        → figs/setup.svg(配置)・figs/result.svg(結果)・figs/circle.webp(円形の水深の場)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数と Ritter の解(make_init.py)から描く。結果図は ./Run.sh の結果(result_<幾何>_fv<値> の
H000k.bil・u000k.bil。k = 1〜4 が t = 0.25〜1 s)を読み、検定(Check_dryfront.py)と同じ平均の取り方
(axis は全行、diag は中央の 5 本の斜めの列)と同じ前縁の定義(水深 ≥ dd のセルの中心の s の最大)で描く。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import (G, H0, C0, DX, DD, L_R, L_D, W_AX, M_DG, R0, N_CI, NX_AX, N_DG, A_LO, A_DAM, A_HI,  # noqa: E402
                       OUT_STEP, axis_s, diag_s, ritter, ritter_front)
from Check_dryfront import TOL_ISO, N_DIR, HALF_DEG  # noqa: E402

FV = (0, 1)
FV_LABEL = {0: T('f_front_velocity = 0(既定)', 'f_front_velocity = 0 (default)'),
            1: T('f_front_velocity = 1', 'f_front_velocity = 1')}
FV_COLOR = {0: F.SERIES[1], 1: F.SERIES[0]}
OUTS = (1, 2, 3, 4)                     # H0001〜H0004 = t 0.25〜1 s


def load(geom, fv, name, k):
    n = {'axis': (NX_AX, W_AX), 'diag': (N_DG, N_DG), 'circle': (N_CI, N_CI)}[geom]
    path = os.path.join(HERE, 'result_%s_fv%d' % (geom, fv), '%s%04d.bil' % (name, k))
    return np.fromfile(path, dtype='<f4').astype(float).reshape(n[1], n[0])


def line(geom, fv, name, k):
    """水路に沿う座標 s と、平均した値(axis: 全行、diag: |i − j| ≤ 2 の斜めの列の同じ a のセル)。"""
    a = load(geom, fv, name, k)
    if geom == 'axis':
        return np.array([axis_s(i) for i in range(1, NX_AX + 1)]), a.mean(axis=0)
    j, i = np.mgrid[1:N_DG + 1, 1:N_DG + 1]
    sel = (np.abs(i - j) <= 2) & (i + j >= A_LO) & (i + j <= A_HI)
    aa = (i + j)[sel]
    keys = np.unique(aa)
    vals = np.array([a[sel][aa == q].mean() for q in keys])
    return np.array([diag_s(q) for q in keys]), vals


def front(s, h, hq=DD):
    wet = np.nonzero(h >= hq)[0]
    return s[wet.max()] if len(wet) else np.nan


def ritter_line(s, t):
    h = np.array([ritter(x, t)[0] for x in s])
    u = np.array([ritter(x, t)[1] for x in s])
    return h, u


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[0.55, 1.0], hspace=0.42, wspace=0.32)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[1, 2])

    # (a) axis: 水路の平面(幅は 5 倍に誇張)
    ex = 5.0
    wy = W_AX * DX * ex
    F.rect(a, -L_R, 0, L_R, wy, F.WATER)
    F.rect(a, 0, 0, L_D, wy, F.GROUND)
    a.plot([-L_R, L_D], [0, 0], color=F.WALL, lw=2.0)
    a.plot([-L_R, L_D], [wy, wy], color=F.WALL, lw=2.0)
    a.plot([-L_R, -L_R], [0, wy], color=F.WALL, lw=2.0)
    a.plot([L_D, L_D], [0, wy], color=F.WALL, lw=2.0)
    a.plot([0, 0], [-0.12, wy + 0.12], color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    F.label(a, -L_R / 2, wy / 2, T('貯水 h₀ = 0.2 m(静水)', 'reservoir h₀ = 0.2 m (at rest)'), ha='center', va='center')
    F.label(a, L_D / 2, wy / 2, T('乾いた水平な床(z = 0、摩擦なし)', 'dry horizontal bed (z = 0, no friction)'),
            ha='center', va='center')
    F.note(a, 0.03, wy + 0.16, T('ダム(t = 0 に取り去る)', 'dam (removed at t = 0)'), ha='left', va='bottom')
    F.dim(a, (-L_R, -0.3), (L_D, -0.3), T('6 m(600 セル、Δx = 1 cm)', '6 m (600 cells, Δx = 1 cm)'),
          offset=(0, -0.12))
    F.note(a, L_D + 0.06, wy / 2, T('幅 0.2 m\n(20 セル。図は\n幅を 5 倍)', 'width 0.2 m\n(20 cells; drawn\n5× wider)'),
           ha='left', va='center')
    a.set_xlim(-2.3, 4.9)
    a.set_ylim(-0.6, wy + 0.4)
    a.set_aspect('equal')
    a.set_xlabel(T('ダムからの距離 s (m)', 'distance from the dam s (m)'))
    a.set_yticks([])
    for side in ('left', 'top', 'right'):
        a.spines[side].set_visible(False)
    a.set_title(T('(a) axis: 格子の軸に沿う水路(側壁は領域の端)', '(a) axis: channel along the grid axis '
                  '(side walls at the domain edges)'))

    # (b) diag: 格子に 45° の水路(帯の輪郭を直線で近似して描く。北が上。セル (i, j) の中心は
    #   x = (i − 0.5)Δx、y = L − (j − 0.5)Δx)
    L = N_DG * DX

    def xy(a, d):
        i, j = (a + d) / 2.0, (a - d) / 2.0
        return (i - 0.5) * DX, L - (j - 0.5) * DX

    def band(a1, a2):
        pts = [xy(a1, -M_DG - 0.5), xy(a2, -M_DG - 0.5), xy(a2, M_DG + 0.5), xy(a1, M_DG + 0.5)]
        return [p[0] for p in pts], [p[1] for p in pts]

    F.rect(b, 0, 0, L, L, F.WALL)
    b.fill(*band(A_LO - 0.5, A_DAM + 0.5), color=F.WATER, lw=0)
    b.fill(*band(A_DAM + 0.5, A_HI + 0.5), color=F.GROUND, lw=0)
    b.plot(*zip(xy(A_DAM + 0.5, -M_DG - 3), xy(A_DAM + 0.5, M_DG + 3)), color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    b.set_xlim(0, L)
    b.set_ylim(0, L)
    b.set_aspect('equal')
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    F.note(b, 0.15, 0.35, T('領域外(マスク)= 壁', 'outside the mask = wall'), ha='left', va='center', color='white')
    F.label(b, 0.78, 3.62, T('貯水', 'reservoir'), ha='center', va='center')
    F.label(b, 2.9, 1.5, T('乾いた床', 'dry bed'), ha='center', va='center')
    b.set_title(T('(b) diag: 格子に 45° の水路\n(29 本の斜めの列、幅 0.205 m)',
                  '(b) diag: channel at 45° to the grid\n(29 diagonal lines, 0.205 m wide)'))

    # (c) circle: 円柱の水
    Lc = N_CI * DX
    F.rect(c, -Lc / 2, -Lc / 2, Lc, Lc, F.GROUND)
    th = np.linspace(0, 2 * np.pi, 361)
    c.fill(R0 * np.cos(th), R0 * np.sin(th), color=F.WATER)
    r_end = R0 + 2 * C0 * 0.5
    c.plot(r_end * np.cos(th), r_end * np.sin(th), color=F.THEORY, lw=0.8, ls=(0, (4, 2)),
           label=T('R₀ + 2c₀t(t = 0.5 s)', 'R₀ + 2c₀t (t = 0.5 s)'))
    for k in range(N_DIR):
        ang = np.radians(k * 360.0 / N_DIR)
        c.plot([R0 * np.cos(ang), 2.0 * np.cos(ang)], [R0 * np.sin(ang), 2.0 * np.sin(ang)], color=F.TEXT2, lw=0.4,
               label=T('前縁の半径を測る 16 の向き', 'the 16 directions of the front radius') if k == 0 else None)
    F.label(c, 0, 0, T('h₀ = 0.2 m\nR₀ = 0.5 m', 'h₀ = 0.2 m\nR₀ = 0.5 m'), ha='center', va='center')
    c.legend(loc='upper center', bbox_to_anchor=(0.5, -0.17), fontsize=7.5)
    c.set_xlim(-Lc / 2, Lc / 2)
    c.set_ylim(-Lc / 2, Lc / 2)
    c.set_aspect('equal')
    c.set_xlabel('x (m)')
    c.set_ylabel('y (m)')
    c.set_title(T('(c) circle: 円柱の水(壁なし)\n4.2 m 四方(420 × 420 セル)', '(c) circle: cylinder of water (no walls)\n'
                  '4.2 m square (420 × 420 cells)'))

    # (d) Ritter の解
    s = np.linspace(-2.0, 3.0, 2001)
    for k, t in enumerate((0.5, 1.0)):
        h, _ = ritter_line(s, t)
        d.plot(s, h, color=F.SERIES[k], lw=1.3, label='t = %g s' % t)
        d.plot([ritter_front(DD, t)], [DD], 'o', ms=4, color=F.SERIES[k], mec='white', mew=0.5)
    d.axhline(DD, color=F.TEXT2, lw=0.6, ls=(0, (2, 2)))
    F.note(d, -1.9, DD * 1.25, T('dd = 1 mm(前縁の判定)', 'dd = 1 mm (front)'), ha='left', va='bottom')
    d.set_yscale('log')
    d.set_ylim(1e-4, 0.3)
    d.set_xlim(-2.0, 3.0)
    F.grid(d)
    d.set_xlabel('s (m)')
    d.set_ylabel(T('水深 h (m。対数)', 'depth h (m, log scale)'))
    d.legend(loc='lower left', fontsize=8)
    d.set_title(T('(d) Ritter の解(点: 水深 dd の位置)', '(d) Ritter solution (dots: depth dd)'))
    F.save(fig, 'setup.svg')


def result():
    fig, ax = F.figure(2, 3, width=12.0, height=7.6)
    fig.subplots_adjust(hspace=0.42, wspace=0.33)
    t_end = OUTS[-1] * OUT_STEP

    # (a)(b) axis と diag の水深の縦断(t = 1 s)
    for p, geom, ttl in ((ax[0, 0], 'axis', T('(a) axis の水深(t = 1 s。20 行の平均)',
                                                '(a) axis depth (t = 1 s, mean of the 20 rows)')),
                         (ax[0, 1], 'diag', T('(b) diag の水深(t = 1 s。中央の 5 本の斜めの列)',
                                              '(b) diag depth (t = 1 s, 5 central diagonal lines)'))):
        for fv in FV:
            s, h = line(geom, fv, 'H', OUTS[-1])
            p.plot(*F.steps(s, h), color=FV_COLOR[fv], lw=1.1, label=FV_LABEL[fv])
        sr = np.linspace(-2.0, 3.0, 2001)
        p.plot(sr, ritter_line(sr, t_end)[0], color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
               label=T('Ritter の解', 'Ritter solution'))
        F.grid(p)
        p.set_xlim(-2.0, 3.0)
        p.set_ylim(0, 0.21)
        p.set_xlabel(T('ダムからの距離 s (m)', 'distance from the dam s (m)'))
        p.set_ylabel(T('水深 h (m)', 'depth h (m)'))
        p.legend(loc='upper right', fontsize=7.5)
        p.set_title(ttl, fontsize=9.5)

    # (c) 前縁付近の水深(対数。t = 1 s)
    p = ax[0, 2]
    for geom, ls in (('axis', '-'), ('diag', (0, (1, 1)))):
        for fv in FV:
            s, h = line(geom, fv, 'H', OUTS[-1])
            m = s > 0.5
            hp = np.where(h[m] > 0, h[m], np.nan)
            p.plot(*F.steps(s[m], hp), color=FV_COLOR[fv], lw=1.0, ls=ls,
                   label='%s, fv = %d' % (geom, fv))
    sr = np.linspace(0.5, 2 * C0 * t_end, 2001)
    p.plot(sr, ritter_line(sr, t_end)[0], color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('Ritter の解', 'Ritter'))
    p.axhline(DD, color=F.TEXT2, lw=0.6, ls=(0, (2, 2)))
    F.note(p, 0.55, DD * 1.2, 'dd', ha='left', va='bottom')
    p.set_yscale('log')
    p.set_ylim(1e-4, 0.2)
    p.set_xlim(0.5, 3.0)
    F.grid(p)
    p.set_xlabel('s (m)')
    p.set_ylabel(T('水深 h (m。対数)', 'depth h (m, log scale)'))
    p.legend(loc='upper right', fontsize=7)
    p.set_title(T('(c) 前縁付近(t = 1 s)', '(c) Near the front (t = 1 s)'),
                fontsize=9.5)

    # (d) axis の流速(t = 1 s)
    p = ax[1, 0]
    for fv in FV:
        s, hh = line('axis', fv, 'H', OUTS[-1])
        _, u = line('axis', fv, 'u', OUTS[-1])
        u = np.where(hh >= DD, u, np.nan)
        p.plot(*F.steps(s, u), color=FV_COLOR[fv], lw=1.1, label=FV_LABEL[fv])
    sr = np.linspace(-C0 * t_end, 2 * C0 * t_end * 0.9999, 2001)
    p.plot(sr, ritter_line(sr, t_end)[1], color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('Ritter の解', 'Ritter solution'))
    F.grid(p)
    p.set_xlim(-2.0, 3.0)
    p.set_ylim(0, 3.0)
    p.set_xlabel(T('ダムからの距離 s (m)', 'distance from the dam s (m)'))
    p.set_ylabel(T('流速 u (m/s。水深 ≥ dd のセル)', 'velocity u (m/s, cells with depth ≥ dd)'))
    p.legend(loc='upper left', fontsize=7.5)
    p.set_title(T('(d) axis の流速(t = 1 s)', '(d) axis velocity (t = 1 s)'), fontsize=9.5)

    # (e) 前縁の位置の時間変化
    p = ax[1, 1]
    tt = np.array([k * OUT_STEP for k in OUTS])
    for geom, mk in (('axis', 'o'), ('diag', 's')):
        for fv in FV:
            sf = []
            for k in OUTS:
                s, h = line(geom, fv, 'H', k)
                sf.append(front(s, h))
            p.plot(tt, sf, marker=mk, ms=4.5, color=FV_COLOR[fv], lw=1.0, mec='white', mew=0.5,
                   ls='-' if geom == 'axis' else (0, (1, 1)), label='%s, fv = %d' % (geom, fv))
    tl = np.linspace(0, 1.05, 50)
    p.plot(tl, [ritter_front(DD, t) for t in tl], color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
           label=T('Ritter の解(水深 dd)', 'Ritter (depth dd)'))
    p.plot(tl, 2 * C0 * tl, color=F.TEXT2, lw=0.7, ls=(0, (1, 2)), label=T('2c₀t(先端)', '2c₀t (tip)'))
    F.grid(p)
    p.set_xlim(0, 1.05)
    p.set_ylim(0, 3.0)
    p.set_xlabel('t (s)')
    p.set_ylabel(T('前縁 s_f (m。水深 ≥ dd の最も先のセル)', 'front s_f (m, farthest cell with depth ≥ dd)'))
    p.legend(loc='upper left', fontsize=7)
    p.set_title(T('(e) 前縁の位置', '(e) Front position'), fontsize=9.5)

    # (f) circle: 向きごとの前縁の半径(t = 0.5 s)
    p = ax[1, 2]
    xc = (np.arange(1, N_CI + 1) - 0.5 - N_CI / 2) * DX
    X, Y = np.meshgrid(xc, xc)
    R = np.hypot(X, Y)
    TH = np.degrees(np.arctan2(Y, X)) % 360.0
    angs = np.arange(N_DIR) * 360.0 / N_DIR
    for fv in FV:
        h = load('circle', fv, 'H', 2)
        rf = []
        for th in angs:
            m = (np.abs((TH - th + 180.0) % 360.0 - 180.0) <= HALF_DEG) & (h >= DD) & (R > R0)
            rf.append(R[m].max())
        rf = np.array(rf)
        spread = (rf.max() - rf.min()) / (rf.mean() - R0)
        p.plot(np.append(angs, 360), np.append(rf, rf[0]), marker='o', ms=4, color=FV_COLOR[fv], lw=1.0,
               mec='white', mew=0.5,
               label=(T('f_front_velocity = 0(既定。ばらつき %.1f %%)', 'f_front_velocity = 0 (default, spread %.1f %%)')
                      if fv == 0 else T('f_front_velocity = 1(ばらつき %.1f %%)', 'f_front_velocity = 1 (spread %.1f %%)'))
               % (100 * spread))
    F.grid(p)
    p.set_xlim(0, 360)
    p.set_xticks(np.arange(0, 361, 45))
    p.set_ylim(1.1, 1.6)
    p.set_xlabel(T('向き (°)', 'direction (°)'))
    p.set_ylabel(T('前縁の半径 r_f (m。水深 ≥ dd)', 'front radius r_f (m, depth ≥ dd)'))
    p.legend(loc='upper left', fontsize=7.5)
    p.set_title(T('(f) circle の前縁の半径(t = 0.5 s。許容 %d %%)' % round(100 * TOL_ISO),
                  '(f) circle front radius (t = 0.5 s, tolerance %d %%)' % round(100 * TOL_ISO)), fontsize=9.5)
    F.save(fig, 'result.svg')


def circle_map():
    fig, ax = F.figure(1, 2, width=10.0, height=4.9)
    fig.subplots_adjust(wspace=0.12)
    Lc = N_CI * DX / 2
    th = np.linspace(0, 2 * np.pi, 361)
    for p, fv in zip(ax, FV):
        h = load('circle', fv, 'H', 2)
        hm = np.where(h >= DD, h, np.nan)
        im = p.imshow(hm, extent=(-Lc, Lc, -Lc, Lc), origin='upper', cmap='Blues', vmin=0, vmax=0.08,
                      interpolation='nearest')
        p.contour(np.linspace(-Lc, Lc, N_CI), np.linspace(Lc, -Lc, N_CI), h, levels=[DD], colors=[F.TEXT],
                  linewidths=0.6)
        r_end = R0 + 2 * C0 * 0.5
        p.plot(r_end * np.cos(th), r_end * np.sin(th), color=F.THEORY, lw=0.7, ls=(0, (4, 2)))
        p.set_xlim(-2.0, 2.0)
        p.set_ylim(-2.0, 2.0)
        p.set_aspect('equal')
        p.set_xlabel('x (m)')
        p.set_title(FV_LABEL[fv], fontsize=9.5)
    ax[0].set_ylabel('y (m)')
    ax[1].set_yticklabels([])
    cb = fig.colorbar(im, ax=list(ax), shrink=0.85, pad=0.02)
    cb.set_label(T('水深 h (m。dd 未満は白)', 'depth h (m, white below dd)'))
    fig.suptitle(T('circle の水深(t = 0.5 s)。黒線: 水深 dd、破線: R₀ + 2c₀t',
                   'circle depth (t = 0.5 s). Black line: depth dd; dashed: R₀ + 2c₀t'), fontsize=10)
    F.save(fig, 'circle.webp')


def main():
    setup()
    result()
    circle_map()


if __name__ == '__main__':
    main()
