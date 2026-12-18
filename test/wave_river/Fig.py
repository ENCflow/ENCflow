#!/usr/bin/env python3
"""test/wave_river の図: 河口の規則 wave_vmax(波浪の沿岸漂砂と河川流の切り分け)の検定。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(河床の差と判定の量)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力を作る make_init.py の定数と関数から描く。結果図は ./Run.sh が残す result_*/ の
テキスト出力(Z・V。最終の出力 = 水理 1800 s = 地形 5 h)を読み、Check_wave_river.py と同じ区間・同じ式で
判定の量を求め直して描く。
"""
import os
import sys

import numpy as np
from matplotlib.colors import ListedColormap, SymLogNorm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import NX, NY, DX, XL, Z0, S, JC1, JC2, XR1, XR2, fields  # noqa: E402

XM, TOL, RATIO, DEMO, VSEA = 15.0, 0.05, 0.05, 0.5, 10.0     # Check_wave_river.py と同じ
H0W, TW, DIRW, GAMMA, VMAX = 0.5, 5.0, 150.0, 0.78, 0.5       # param_*.txt の &list_wave
G = 9.8
HB = 0.39 * G ** 0.2 * (TW * H0W ** 2) ** 0.4                  # 砕波波高 H_b(沖波で書いた式)
HBG = HB / GAMMA                                               # 砕波水深 H_b/γ
XS = XL + (HBG - Z0) / S                                       # 浜で水深が H_b/γ になる x
XC = (np.arange(NX) + 0.5) * DX
YC = (np.arange(NY) + 0.5) * DX
YCH = 0.5 * (JC1 + JC2) * DX                                   # 河道の中心線の y
NORTH, MOUTH = slice(0, 10), slice(25, 55)                     # 海側の内訳: 北の壁際(行 1〜10)と河口付近(行 26〜55)


def load(tag, name, k):
    return np.loadtxt(os.path.join(HERE, 'result_%s' % tag, '%s%04d.txt' % (name, k)))


def last(tag, name='Z'):
    """Check_wave_river.py と同じ: 番号 < 9000 の最後の出力"""
    d = os.path.join(HERE, 'result_%s' % tag)
    n = len(name)
    num = [int(f[n:n + 4]) for f in os.listdir(d) if f.startswith(name) and f[n:n + 4].isdigit()]
    return load(tag, name, max(k for k in num if k < 9000))


# ---------------------------------------------------------------- 配置図
def setup():
    z, sd = fields()
    fig = F.plt.figure(figsize=(11.0, 5.3))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.45, 1.0], hspace=0.55, wspace=0.2)
    a = fig.add_subplot(gs[:, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 1])

    # (a) 平面図
    X = np.broadcast_to(XC[None, :], z.shape)
    land, chan = z > 1.0, sd > 0
    rif = chan & (X >= XR1) & (X < XR2)
    ext = (0, NX * DX, NY * DX, 0)
    a.imshow(np.where(land, 1.0, np.nan), extent=ext, cmap=ListedColormap([F.GROUND]), vmin=0, vmax=1,
             interpolation='nearest')
    sea = a.imshow(np.where(~land & ~chan, -z, np.nan), extent=ext, cmap='Blues', vmin=-0.6, vmax=2.6,
                   interpolation='nearest')
    a.imshow(np.where(chan & ~rif, 1.0, np.nan), extent=ext, cmap=ListedColormap([F.WATER_LINE]), vmin=0, vmax=1,
             interpolation='nearest')
    a.imshow(np.where(rif, 1.0, np.nan), extent=ext, cmap=ListedColormap([F.SERIES[3]]), vmin=0, vmax=1,
             interpolation='nearest')
    a.plot([XS, XS], [0, NY * DX], color=F.THEORY, lw=0.9, ls='--')
    F.rect(a, 0, JC1 * DX - 6, XL - XM, (JC2 - JC1) * DX + 12, 'none', ec=F.THEORY, lw=1.0, zorder=6, ls=':')
    F.label(a, 3, JC1 * DX - 8, T('判定 (1)(2) の区間(x < 85 m)', 'reach judged in (1), (2) (x < 85 m)'),
            ha='left', va='bottom', fontsize=7.5)
    F.arrow(a, (-27, YCH), (-2, YCH))
    F.label(a, -15, YCH - 4, T('流入\n10 m³/s', 'inflow\n10 m³/s'), ha='center', va='bottom', fontsize=7)
    F.label(a, 50, 45, T('陸地(+1.5 m、削れない)', 'land (+1.5 m, non-erodible)'), ha='center', va='center')
    F.label(a, 50, JC2 * DX + 9, T('河道(幅 10 m、河床 −1.2 m、土層 1 m)\n黄: 早瀬(x = 40〜60 m、河床 −0.5 m)',
                                   'channel (10 m wide, bed −1.2 m, 1 m of soil)\nyellow: riffle (x = 40–60 m, bed −0.5 m)'),
            ha='center', va='top', fontsize=7)
    F.label(a, 205, 32, T('海(海浜勾配 0.02、沖の水深 2 m)\nx ≥ 100 m が判定 (3) の範囲',
                          'sea (beach slope 0.02, 2 m deep offshore)\nx ≥ 100 m is the range of criterion (3)'),
            ha='center', va='center', fontsize=7.5)
    F.label(a, 297, 4, T('東辺: 長波放射(ほかの辺は壁)', 'east edge: long-wave radiation (other edges: walls)'),
            ha='right', va='top', fontsize=7)
    F.label(a, XS + 3, 188, T('水深 $H_b/\\gamma$ = %.2f m' % HBG, 'depth $H_b/\\gamma$ = %.2f m' % HBG), ha='left', va='center', fontsize=7.5)
    ux, uy = np.cos(np.radians(DIRW)), -np.sin(np.radians(DIRW))       # 北が上(y は北端からの距離)
    for k in range(3):
        px, py = 288 + k * 16 * uy, 128 - k * 16 * ux
        a.annotate('', xy=(px + 30 * ux, py + 30 * uy), xytext=(px, py),
                   arrowprops=dict(arrowstyle='-|>', color=F.SERIES[1], lw=1.6, mutation_scale=11))
    F.label(a, 218, 74, T('沖波 H₀ = 0.5 m、T = 5 s\n進行方向 150°', 'offshore waves H₀ = 0.5 m, T = 5 s\ndirection 150°'),
            ha='center', va='center', fontsize=7.5, multialignment='center')
    a.set_xlim(-30, NX * DX)
    a.set_ylim(NY * DX, 0)
    a.set_aspect('equal')
    a.set_xlabel(T('x (m)  ― 120 × 80 セル、Δx = 2.5 m', 'x (m)  ― 120 × 80 cells, Δx = 2.5 m'))
    a.set_ylabel(T('北端からの距離 y (m)', 'distance from the north edge y (m)'))
    a.set_title(T('(a) 平面(北が上。青の濃さは海の水深)', '(a) Plan (north up; blue shade = sea depth)'))
    cb = fig.colorbar(sea, ax=a, orientation='horizontal', fraction=0.05, pad=0.12, shrink=0.55)
    cb.set_label(T('海の水深 (m)', 'sea depth (m)'), fontsize=8)
    cb.ax.tick_params(labelsize=7)

    # (b) 河道の中心線に沿う縦断(初期)
    jc = (JC1 + JC2) // 2
    xm = XC <= 200.0
    F.section(b, XC[xm], z[jc, xm], eta=np.zeros(xm.sum()), zmin=-2.2, cells=False)
    b.axhline(-HBG, color=F.THEORY, lw=0.9, ls='--')
    F.label(b, 197, -HBG - 0.06, T('水位 0 から $H_b/\\gamma$ = %.2f m の深さ' % HBG, 'depth $H_b/\\gamma$ = %.2f m below level 0' % HBG),
            ha='right', va='top', fontsize=7)
    F.label(b, 2, 1.45, T('淵(水深 1.2 m > $H_b/\\gamma$): 規則なしでは波の源', 'pool (depth 1.2 m > $H_b/\\gamma$): wave source without the rule'),
            ha='left', va='center', fontsize=7)
    b.annotate('', xy=(15, -0.55), xytext=(15, 1.3), arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8, mutation_scale=8))
    F.label(b, 197, 0.6, T('早瀬(水深 0.5 m < $H_b/\\gamma$): 規則なしでは砕波帯', 'riffle (depth 0.5 m < $H_b/\\gamma$): surf zone without the rule'),
            ha='right', va='center', fontsize=7)
    b.annotate('', xy=(52, -0.4), xytext=(70, 0.47), arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8, mutation_scale=8))
    F.label(b, 128, -1.78, T('海の中の河道(x = 150 m まで)', 'channel in the sea (to x = 150 m)'), ha='center', va='center', fontsize=7)
    b.set_xlim(0, 200)
    b.set_ylim(-2.2, 1.8)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 河道の中心線の縦断(初期。水位 0)', '(b) Long section on the channel axis (initial; level 0)'))
    F.grid(b)

    # (c) 河道の外の浜の横断(y = 50 m)
    jb = int(50.0 / DX)
    zb = z[jb, xm]
    F.section(c, XC[xm], zb, eta=np.where(zb < 0, 0.0, np.nan), zmin=-2.2, cells=False)
    c.plot([XL, 200], [-HBG, -HBG], color=F.THEORY, lw=0.9, ls='--')
    F.note(c, 197, -HBG - 0.08, '$H_b/\\gamma$', ha='right', va='top', fontsize=7.5)
    c.axvspan(XL, XS, color=F.WINDOW, lw=0, zorder=0)
    F.label(c, (XL + XS) / 2, 1.0, T('砕波帯\nx = 100〜%.0f m' % XS, 'surf zone\nx = 100–%.0f m' % XS), ha='center', va='center', fontsize=7)
    F.label(c, 50, 0.55, T('陸地(土層 0)', 'land (no soil)'), ha='center', va='center', fontsize=7)
    F.label(c, 170, -0.4, T('海底: 土層 0(堆積だけ)', 'sea bed: no soil (deposition only)'), ha='center', va='center', fontsize=7)
    c.set_xlim(0, 200)
    c.set_ylim(-2.2, 1.8)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    c.set_title(T('(c) 河道の外の浜の横断(y = 50 m)', '(c) Beach profile away from the channel (y = 50 m)'))
    F.grid(c)
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果図
def values():
    """Check_wave_river.py と同じ量と、海側の内訳"""
    zn, za, zv = last('nowave'), last('novmax'), last('vmax')
    X = np.broadcast_to(XC[None, :], (NY, NX))
    ch = np.zeros((NY, NX), bool)
    ch[JC1:JC2, :] = True
    ch &= (X < XL - XM)
    sea = XC >= XL
    r = dict(zn=zn, za=za, zv=zv)
    r['d1'] = np.abs(zv - zn)[ch].max()                                  # 判定 (1)
    r['d2'] = np.abs(za - zn)[ch].max()                                  # 判定 (2)
    for key, zz in (('v', zv), ('a', za)):
        dd = np.abs(zz - zn)[:, sea] * DX * DX
        r['sea_' + key] = dd.sum()                                       # 判定 (3)(vmax)
        r['north_' + key] = dd[NORTH].sum()
        r['mouth_' + key] = dd[MOUTH].sum()
    return r


def result():
    z0, _ = fields()
    r = values()
    zn, za, zv = r['zn'], r['za'], r['zv']
    fig = F.plt.figure(figsize=(11.0, 6.8))
    gs = fig.add_gridspec(2, 3, height_ratios=[0.86, 1.0], hspace=0.36, wspace=0.34)
    maps = [fig.add_subplot(gs[0, k]) for k in range(3)]
    d = fig.add_subplot(gs[1, 0])
    e = fig.add_subplot(gs[1, 1])
    f = fig.add_subplot(gs[1, 2])

    # (a)(b)(c) 河床の差の平面(x < 200 m・y ≤ 150 m。その外の変化は 2 mm 未満)
    xs = XC < 200.0
    ext = (0, 200.0, NY * DX, 0)
    norm = SymLogNorm(linthresh=0.01, linscale=0.6, vmin=-1.5, vmax=1.5, base=10)
    lab3 = T('海側 Σ|ΔZ| dA = %.1f m³\n北の壁際 %.1f、河口付近 %.1f', 'sea side Σ|ΔZ| dA = %.1f m³\nnorth wall %.1f, near the mouth %.1f')
    items = ((maps[0], za - zn, T('(a) novmax − nowave(規則なし)', '(a) novmax − nowave (no rule)'),
              lab3 % (r['sea_a'], r['north_a'], r['mouth_a'])),
             (maps[1], zv - zn, T('(b) vmax − nowave(規則あり)', '(b) vmax − nowave (with the rule)'),
              lab3 % (r['sea_v'], r['north_v'], r['mouth_v'])),
             (maps[2], zn - z0, T('(c) nowave − 初期(河川だけ)', '(c) nowave − initial (river only)'), None))
    for ax, dz, ttl, txt in items:
        im = ax.imshow(dz[:, xs], extent=ext, cmap='RdBu_r', norm=norm, interpolation='nearest')
        ax.contour(XC[xs], YC, z0[:, xs], levels=[1.0], colors=F.GROUND_LINE, linewidths=0.6)
        ax.plot([XL - XM, XL - XM], [JC1 * DX - 8, JC2 * DX + 8], color=F.THEORY, lw=0.8, ls=':')
        if txt:
            F.label(ax, 197, 40, txt, ha='right', va='center', fontsize=7)
        ax.set_xlim(0, 200)
        ax.set_ylim(150, 0)
        ax.set_aspect('equal')
        ax.set_xlabel('x (m)')
        ax.set_title(ttl, fontsize=9.5)
    F.note(maps[0], XL - XM - 2, JC2 * DX + 9, 'x = 85 m', ha='right', va='top', fontsize=7)
    F.label(maps[2], 4, 60, T('陸地', 'land'), ha='left', va='center', fontsize=7)
    F.label(maps[2], 196, 60, T('海', 'sea'), ha='right', va='center', fontsize=7)
    maps[0].set_ylabel(T('北端からの距離 y (m)', 'distance from the north edge y (m)'))
    cax = maps[2].inset_axes([1.06, 0.0, 0.05, 1.0])
    cb = fig.colorbar(im, cax=cax, extend='both', ticks=[-1, -0.1, -0.01, 0, 0.01, 0.1, 1])
    cb.ax.set_yticklabels(['−1', '−0.1', '−0.01', '0', '0.01', '0.1', '1'])
    cb.set_label(T('河床の差 ΔZ (m)(±0.01 m の内は線形)', 'bed difference ΔZ (m) (linear within ±0.01 m)'), fontsize=8)
    cb.ax.tick_params(labelsize=7)

    # (d) 河道の縦断(河道の 4 行の平均)
    rows = slice(JC1, JC2)
    xm = XC <= 160.0
    d.plot(XC[xm], z0[rows, xm].mean(axis=0), color=F.THEORY, lw=0.9, ls='--', label=T('初期', 'initial'))
    for k, (zz, lab) in enumerate(((zn, 'nowave'), (za, 'novmax'), (zv, 'vmax'))):
        d.plot(XC[xm], zz[rows, xm].mean(axis=0), color=F.SERIES[k], lw=1.1 if k != 2 else 1.6,
               ls='-' if k != 2 else (0, (4, 2)), label=lab)
    d.axvspan(XR1, XR2, color=F.WINDOW, lw=0, zorder=0)
    F.note(d, 0.5 * (XR1 + XR2), 0.62, T('早瀬', 'riffle'), ha='center', va='bottom', fontsize=7)
    d.axvline(XL, color=F.GROUND_LINE, lw=0.8)
    F.note(d, XL + 2, 0.62, T('河口', 'mouth'), ha='left', va='bottom', fontsize=7)
    d.set_xlim(0, 160)
    d.set_ylim(-2.6, 1.0)
    d.set_xlabel('x (m)')
    d.set_ylabel(T('河床 Z(河道の 4 行の平均。m)', 'bed Z (mean of the 4 channel rows; m)'))
    d.set_title(T('(d) 河道の縦断(5 h 後)', '(d) Channel long profile (after 5 h)'), fontsize=9.5)
    d.legend(loc='lower left', fontsize=7, ncol=2)
    F.grid(d)

    # (e) 河道の河床の差(x ごとに河道の 4 行の最大。判定 (1)(2))
    xm2 = XC < XL
    floor = 5e-5
    for k, (zz, lab) in enumerate(((za, 'novmax'), (zv, 'vmax'))):
        dd = np.abs(zz - zn)[rows, :].max(axis=0)
        e.semilogy(XC[xm2], np.maximum(dd[xm2], floor), color=F.SERIES[k + 1], lw=1.2, marker='o', ms=2.5, label=lab)
    e.axhline(TOL, color=F.THEORY, lw=0.9, ls='--', label=T('(1) の許容 0.05 m', 'tolerance of (1): 0.05 m'))
    e.axhline(DEMO, color=F.TEXT2, lw=0.9, ls=':', label=T('(2) の下限 0.5 m', 'lower limit of (2): 0.5 m'))
    e.axvspan(XL - XM, XL, color=F.BAND, lw=0, zorder=0)
    F.note(e, XL - XM / 2, 0.15, T('判定\nしない', 'not\njudged'), ha='center', va='center', fontsize=7)
    F.label(e, 9, 1.8e-2, T('vmax の最大 %.4f m\n= novmax の %.3f 倍' % (r['d1'], r['d1'] / r['d2']),
                             'vmax max %.4f m\n= %.3f × novmax' % (r['d1'], r['d1'] / r['d2'])),
            ha='left', va='center', fontsize=7)
    F.note(e, 40, 8e-5, T('下端 = 出力の桁(0.1 mm)未満', 'bottom: < output digit (0.1 mm)'),
           ha='left', va='center', fontsize=6.5)
    e.set_xlim(0, XL)
    e.set_ylim(3e-5, 80.0)
    e.set_xlabel('x (m)')
    e.set_ylabel(T('|Z − Z_nowave| の河道の 4 行の最大 (m)', '|Z − Z_nowave|, max of the 4 channel rows (m)'))
    e.set_title(T('(e) 河道の河床の差(判定 (1)(2))', '(e) Channel bed difference ((1), (2))'), fontsize=9.5)
    e.legend(loc='upper left', fontsize=6.5, ncol=2)
    F.grid(e)

    # (f) 河道の流速と規則のしきい値(最終の出力)
    for k, tag in enumerate(('nowave', 'novmax', 'vmax')):
        vv = last(tag, 'V')[rows, :]
        f.plot(XC[xm2], vv[:, xm2].min(axis=0), color=F.SERIES[k], lw=1.1 if k != 2 else 1.6,
               ls='-' if k != 2 else (0, (4, 2)), label=tag)
    f.axhline(VMAX, color=F.THEORY, lw=0.9, ls='--', label='wave_vmax = 0.5 m/s')
    F.note(f, 2, 1.12, T('nowave と vmax はほぼ重なる', 'nowave and vmax nearly coincide'), ha='left', va='bottom', fontsize=7)
    f.set_xlim(0, XL)
    f.set_ylim(0, 1.6)
    f.set_xlabel('x (m)')
    f.set_ylabel(T('流速 |V| の河道の 4 行の最小 (m/s)', 'min of |V| over the 4 channel rows (m/s)'))
    f.set_title(T('(f) 河道の流速(5 h 後)', '(f) Channel velocity (after 5 h)'), fontsize=9.5)
    f.legend(loc='lower right', fontsize=7, ncol=2)
    F.grid(f)
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    if os.path.exists(os.path.join(HERE, 'result_vmax', 'Z0002.txt')):
        result()
    else:
        print('result_vmax/ not found: run ./Run.sh first (only the setup figure was drawn)')
