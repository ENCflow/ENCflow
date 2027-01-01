#!/usr/bin/env python3
"""test/wave_shore の図: 波浪による沿岸漂砂(fn_wave)の直線汀線の線形理論と水没離岸堤の検定。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(線形理論)・figs/result_bar.webp(水没離岸堤)・
                          figs/result_mirror.webp(漂砂の向きの対称)・figs/result_restart.webp(再開)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力を作る make_init.py の定数と関数から描く。結果図は ./Run.sh が残す result_*/Z000k.txt
(k = 0・1・2 = 地形 0・2.5・5 h。right・left は k = 0・1 = 0・1.25 h)を読み、Check_wave_shore.py と同じ式(等深線の位置の線形補間、中央 2 波長の
sin・cos への射影、波長 10 m 未満のパワーの割合、離岸堤の 3 つの区画の集計)で判定の量を求め直して描く。再開の図は、
restart_check.sh が残す save_turn*/(露出度と地盤高。倍精度)を読む。
"""
import math
import os
import sys

import numpy as np
from matplotlib.colors import ListedColormap

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import NX, NY, NXP, NYP, DX, YL, S, A, L, XB1, XB2, YB1, YB2, HBAR, fields, beach_pair  # noqa: E402
from make_init import XT1, XT2, YT1, YT2, XI1, XI2, YI1, YI2  # noqa: E402

# Check_wave_shore.py と同じ定数
H0, TP, K2, GAMMA, G = 0.5, 5.0, 0.34, 0.78, 9.8
MORFAC, DT_FILE = 5.0, 1800.0
TOL_D, RATIO_LO, RATIO_HI = 0.35, 0.5, 1.5
PSMALL_MAX, PSMALL_MIN = 15.0, 20.0
LEE_QUIET, UP_RATIO, DOWN_RATIO = 0.5, 1.5, 1.5
HC, HC2 = 0.5, 0.8
X1, X2 = 200.0, 600.0
HB = 0.39 * G ** 0.2 * (TP * H0 ** 2) ** 0.4 / GAMMA          # 砕波水深 h_b = H_b/γ
K = 2 * math.pi / L
XC = (np.arange(NX) + 0.5) * DX
YC = (np.arange(NY) + 0.5) * DX
SEL = (XC >= X1) & (XC < X2)
TM = np.arange(3) * DT_FILE * MORFAC                           # 地形の時間 (s)
TCOL = (F.TEXT2, F.SERIES[0], F.SERIES[1])                     # 0・2.5・5 h の色


def qs_prime(alpha):
    c, s = math.cos(alpha), math.sin(alpha)
    return K2 * H0 ** 2.4 * TP ** 0.2 * c ** 0.2 * (c * c - 1.2 * s * s)


def zload(tag, n):
    return np.loadtxt(os.path.join(HERE, 'result_%s' % tag, 'Z%04d.txt' % n))


def contour(z, hc):
    """各列で水深 hc(= −z)を横切る y を線形補間で求める(Check_wave_shore.py と同じ)"""
    h = -z
    yc = np.full(NX, np.nan)
    for i in range(NX):
        col = h[:, i]
        j = np.argmax(col >= hc)
        if j == 0:
            continue
        f = (hc - col[j - 1]) / (col[j] - col[j - 1])
        yc[i] = YC[j - 1] + f * (YC[j] - YC[j - 1])
    return yc


def amplitude(z):
    """中央 2 波長の h = 0.5 m 等深線を sin(kx)・cos(kx) に射影した振幅"""
    yy = contour(z, HC)[SEL]
    xx = XC[SEL]
    yy = yy - np.nanmean(yy)
    a_s = 2.0 * np.nansum(yy * np.sin(K * xx)) / SEL.sum()
    a_c = 2.0 * np.nansum(yy * np.cos(K * xx)) / SEL.sum()
    return math.hypot(a_s, a_c)


def small_power(z):
    """h = 0.8 m 等深線の中央 2 波長の凹凸のうち、波長 10 m 未満のパワーの割合 (%)"""
    yy = contour(z, HC2)[SEL]
    yy = np.where(np.isnan(yy), np.nanmean(yy), yy)
    yy = yy - yy.mean()
    p = np.abs(np.fft.rfft(yy)) ** 2
    kk = np.fft.rfftfreq(len(yy), d=DX)
    lam = np.where(kk > 0, 1.0 / np.maximum(kk, 1e-12), np.inf)
    p[0] = 0.0
    return 100.0 * p[lam < 10.0].sum() / p.sum()


def regions():
    X = np.broadcast_to(XC[None, :], (NY, NX))
    Y = np.broadcast_to(YC[:, None], (NY, NX))
    core = (X >= XB1 + 10.0) & (X < XB2 - 10.0) & (Y >= YL) & (Y < 45.0)
    up = (X >= XB2 - 10.0) & (X < XB2 + 50.0) & (Y >= YL) & (Y < 55.0)
    down = (X >= XB1 - 100.0) & (X < XB1) & (Y >= YL) & (Y < 55.0)
    return core, up, down


def wave_arrow(ax, x0, y0, deg, color, length=40.0):
    ux, uy = math.cos(math.radians(deg)), -math.sin(math.radians(deg))   # y は北端からの距離(南へ増える)
    ax.annotate('', xy=(x0 + length * ux, y0 + length * uy), xytext=(x0, y0),
                arrowprops=dict(arrowstyle='-|>', color=color, lw=1.8, mutation_scale=12))


def plan(ax, z, x0, x1, y1):
    land = z > 0.0
    ext = (0, NX * DX, NY * DX, 0)
    ax.imshow(np.where(land, 1.0, np.nan), extent=ext, cmap=ListedColormap([F.GROUND]), vmin=0, vmax=1,
              interpolation='nearest')
    im = ax.imshow(np.where(land, np.nan, -z), extent=ext, cmap='Blues', vmin=-1.0, vmax=5.0, interpolation='nearest')
    ax.contour(XC, YC, -z, levels=[HC], colors=F.THEORY, linewidths=0.9)
    ax.contour(XC, YC, -z, levels=[HC2], colors=F.THEORY, linewidths=0.8, linestyles='--')
    ax.set_xlim(x0, x1)
    ax.set_ylim(y1, 0)
    ax.set_aspect('equal')
    return im


# ---------------------------------------------------------------- 配置図
def setup():
    z, _ = fields(False)
    zb, _ = fields(True)
    fig = F.plt.figure(figsize=(11.0, 6.9))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.95], width_ratios=[1.2, 1.0], hspace=0.42, wspace=0.22)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])

    # (a) low・high の平面
    im = plan(a, z, 0, NX * DX, NY * DX)
    F.rect(a, 0, 0, NX * DX, NY * DX, 'none', ec=F.WALL, lw=2.0, zorder=6)
    for xv in (X1, X2):
        a.plot([xv, xv], [0, NY * DX], color=F.TEXT2, lw=0.8, ls=':')
    F.label(a, 0.5 * (X1 + X2), 125, T('測定区間 x = 200〜600 m(中央の 2 波長)', 'measurement section x = 200–600 m (central 2 wavelengths)'),
            ha='center', va='center', fontsize=7.5)
    F.dim(a, (250.0, 6.0), (450.0, 6.0), T('波長 L = 200 m', 'wavelength L = 200 m'), fontsize=7.5)
    F.label(a, 640, 9, T('乾いた浜(汀線 y = 20 m ± 6 m の正弦波)', 'dry beach (shoreline y = 20 m ± 6 m sine)'), ha='center', va='center', fontsize=7.5)
    F.label(a, 120, 95, T('実線: 水深 0.5 m(振幅を測る)\n破線: 水深 0.8 m(凹凸を測る)', 'solid: depth 0.5 m (amplitude)\ndashed: depth 0.8 m (roughness)'),
            ha='center', va='center', fontsize=7.5)
    wave_arrow(a, 300, 215, 110.0, F.SERIES[0])
    F.label(a, 308, 200, T('low・bar・bar0: 進行方向 110°(α = 20°)', 'low, bar, bar0: direction 110° (α = 20°)'), ha='left', va='center', fontsize=7.5)
    wave_arrow(a, 640, 215, 150.0, F.SERIES[1])
    F.label(a, 640, 176, T('high・high0: 150°(α = 60°)', 'high, high0: 150° (α = 60°)'), ha='center', va='center', fontsize=7.5)
    F.label(a, 795, 232, T('四辺とも壁(閉領域)', 'walls on all four edges (closed)'), ha='right', va='center', fontsize=7)
    a.set_xlabel(T('x (m)  ― 320 × 96 セル、Δx = 2.5 m', 'x (m)  ― 320 × 96 cells, Δx = 2.5 m'))
    a.set_ylabel(T('北端からの距離 y (m)', 'distance from the north edge y (m)'))
    a.set_title(T('(a) low・high・high0・off・nowave の平面(北が上。青の濃さは水深)',
                  '(a) Plan of low, high, high0, off and nowave (north up; blue shade = depth)'))
    cb = fig.colorbar(im, ax=a, orientation='vertical', fraction=0.02, pad=0.01)
    cb.set_label(T('水深 (m)', 'depth (m)'), fontsize=8)
    cb.ax.tick_params(labelsize=7)

    # (b) bar・bar0 の平面(拡大)
    plan(b, zb, 230, 570, 100)
    F.rect(b, XB1, YB1, XB2 - XB1, YB2 - YB1, F.WALL, ec='none', zorder=5, alpha=0.75)
    core, up, down = (XB1 + 10, XB2 - 10, YL, 45.0), (XB2 - 10, XB2 + 50, YL, 55.0), (XB1 - 100, XB1, YL, 55.0)
    for (x0, x1, y0, y1), txt, yt in ((down, T('風下', 'downdrift'), 60), (core, T('陰の中央', 'lee centre'), 30),
                                      (up, T('風上側の縁', 'updrift edge'), 60)):
        F.rect(b, x0, y0, x1 - x0, y1 - y0, 'none', ec=F.THEORY, lw=0.9, zorder=6, ls=':')
    F.label(b, 300, 62, T('風下(侵食)', 'downdrift (erosion)'), ha='center', va='top', fontsize=7)
    F.label(b, 400, 33, T('陰の中央', 'lee centre'), ha='center', va='center', fontsize=7)
    F.label(b, 470, 62, T('風上側の縁(堆積)', 'updrift edge\n(deposition)'), ha='center', va='top', fontsize=7)
    F.label(b, 400, 89, T('水没離岸堤(天端水深 0.2 m、非侵食)', 'submerged breakwater (crest depth 0.2 m, non-erodible)'),
            ha='center', va='center', fontsize=7)
    wave_arrow(b, 545, 95, 110.0, F.SERIES[0], length=30.0)
    F.arrow(b, (540, 12), (500, 12), text=None, color=F.FLOW)
    F.label(b, 548, 12, T('沿岸漂砂', 'longshore\ntransport'), ha='left', va='center', fontsize=7)
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    b.set_title(T('(b) bar・bar0 の平面(直線汀線。拡大)', '(b) Plan of bar and bar0 (straight shoreline; zoom)'))

    # (c) 岸沖の断面(x = 400 m)
    ym = YC <= 120.0
    i4 = int(400.0 / DX)
    zs = zb[ym, i4]
    F.section(c, YC[ym], zs, eta=np.where(zs < 0, 0.0, np.nan), zmin=-2.6, cells=False)
    c.plot(YC[ym], z[ym, i4], color=F.TEXT2, lw=0.9, ls=(0, (3, 2)), zorder=5)
    c.axhline(-HB, color=F.THEORY, lw=0.9, ls='--')
    c.axvspan(YL, YL + HB / S, color=F.WINDOW, lw=0, zorder=0)
    F.label(c, 118, -HB - 0.05, T('砕波水深 $h_b$ = %.2f m' % HB, 'breaking depth $h_b$ = %.2f m' % HB), ha='right', va='top', fontsize=7)
    F.label(c, YL + 0.5 * HB / S, 0.38, T('砕波帯(幅 %.0f m)' % (HB / S), 'surf zone (%.0f m wide)' % (HB / S)), ha='center', va='center', fontsize=7)
    F.label(c, 50, -1.55, T('破線: 砂州のない浜', 'dashed: beach without the bar'), ha='center', va='center', fontsize=7)
    F.note(c, 52, -0.12, T('離岸堤', 'breakwater'), ha='left', va='bottom', fontsize=7)
    F.label(c, 100, -0.45, T('勾配 0.02', 'slope 0.02'), ha='center', va='center', fontsize=7)
    c.set_xlim(0, 120)
    c.set_ylim(-2.6, 0.7)
    c.set_xlabel(T('北端からの距離 y (m)', 'distance from the north edge y (m)'))
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    c.set_title(T('(c) 岸沖の断面(x = 400 m。水位 0)', '(c) Cross-shore section (x = 400 m; level 0)'))
    F.grid(c)
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果図(線形理論)
def result():
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 2, hspace=0.42, wspace=0.24)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])
    y05 = YL + HC / S                                         # 擾乱がないときの水深 0.5 m 等深線の位置
    amps = {}
    for ax, tag, ttl in ((a, 'low', T('(a) low(α = 20°): 水深 0.5 m 等深線の変位', '(a) low (α = 20°): displacement of the 0.5 m contour')),
                         (b, 'high', T('(b) high(α = 60°): 水深 0.5 m 等深線の変位', '(b) high (α = 60°): displacement of the 0.5 m contour'))):
        amps[tag] = []
        for n in range(3):
            z = zload(tag, n)
            amps[tag].append(amplitude(z))
            ax.plot(XC, contour(z, HC) - y05, color=TCOL[n], lw=1.0 if n else 0.9, ls='-' if n else '--',
                    label=T('%.1f h' % (TM[n] / 3600), '%.1f h' % (TM[n] / 3600)))
        ax.axvspan(X1, X2, color=F.WINDOW, lw=0, zorder=0)
        ax.set_xlim(0, NX * DX)
        ax.set_ylim((-35, 40) if tag == 'low' else (-52, 45))
        ax.set_xlabel('x (m)')
        ax.set_ylabel(T('沖向きの変位 (m)', 'offshore displacement (m)'))
        ax.set_title(ttl, fontsize=9.5)
        F.grid(ax)
    F.note(a, 400, 33, T('測定区間', 'measurement section'), ha='center', va='center', fontsize=7)
    F.note(a, 8, 33, T('西の壁に堆積', 'deposition at\nthe west wall'), ha='left', va='center', fontsize=7)
    F.note(a, 795, -31, T('東の壁で侵食', 'erosion at the east wall'), ha='right', va='center', fontsize=7)
    a.legend(loc='upper right', fontsize=7, ncol=1, title=T('地形の時間', 'morphological time'), title_fontsize=7)
    b.legend(loc='lower right', fontsize=7, ncol=3, title=T('地形の時間', 'morphological time'), title_fontsize=7)

    # (c) 振幅の時間変化と理論
    th = np.linspace(0, TM[-1], 50)
    for tag, deg, mk, lab in (('low', 20.0, 'o', T('low(α = 20°)', 'low (α = 20°)')), ('high', 60.0, 's', T('high(α = 60°)', 'high (α = 60°)'))):
        rate_th = qs_prime(math.radians(deg)) / HB * K * K
        lo, hi = ((1 - TOL_D), (1 + TOL_D)) if tag == 'low' else (RATIO_LO, RATIO_HI)
        c.fill_between(th / 3600, A * np.exp(-lo * rate_th * th), A * np.exp(-hi * rate_th * th), color=F.BAND, lw=0, zorder=0)
        c.plot(th / 3600, A * np.exp(-rate_th * th), color=F.THEORY, lw=0.9, ls='-' if tag == 'low' else '--')
        r = -np.polyfit(TM, np.log(amps[tag]), 1)[0]
        c.plot(TM / 3600, amps[tag], color=F.TEXT2, lw=0.6, zorder=3)
        for n in range(3):
            c.plot(TM[n] / 3600, amps[tag][n], marker=mk, ms=6, color=TCOL[n], mec='white', mew=0.6, ls='none', zorder=4)
        c.plot([], [], marker=mk, ms=6, color=F.TEXT2, ls='none', label=lab + T('  率/理論 %.2f' % (r / rate_th), '  rate/theory %.2f' % (r / rate_th)))
    c.plot([], [], color=F.THEORY, lw=0.9, label=T('理論 a₀ exp(−D k² t)(実線 low、破線 high)', 'theory a₀ exp(−D k² t) (solid low, dashed high)'))
    c.fill_between([], [], [], color=F.BAND, lw=0, label=T('判定の率の範囲', 'range of rates accepted'))
    c.set_yscale('log')
    c.set_xlim(-0.2, 5.4)
    c.set_ylim(0.8, 40)
    c.set_yticks([1, 2, 5, 10, 20])
    c.set_yticklabels(['1', '2', '5', '10', '20'])
    c.set_xlabel(T('地形の時間 (h)', 'morphological time (h)'))
    c.set_ylabel(T('L = 200 m 成分の振幅 (m)', 'amplitude of the L = 200 m component (m)'))
    c.set_title(T('(c) 振幅の減衰と成長(判定 1・2)', '(c) Decay and growth of the amplitude (criteria 1, 2)'), fontsize=9.5)
    c.legend(loc='upper left', fontsize=7)
    F.grid(c)

    # (d) 高角の凹凸: 物理長の平滑化(high)と従来の核(high0)
    y08 = YL + HC2 / S
    for k, (tag, lab) in enumerate((('high', T('high(wave_lsm = 5 m)', 'high (wave_lsm = 5 m)')),
                                    ('high0', T('high0(wave_lsm = 0、セル半径の核)', 'high0 (wave_lsm = 0, cell-radius kernel)')))):
        z = zload(tag, 2)
        ps = small_power(z)
        lim = T('< %.0f %%' % PSMALL_MAX, '< %.0f %%' % PSMALL_MAX) if tag == 'high' else T('≥ %.0f %%' % PSMALL_MIN, '≥ %.0f %%' % PSMALL_MIN)
        d.plot(XC[SEL], contour(z, HC2)[SEL] - y08 + (0.0 if k == 0 else -45.0), color=(F.SERIES[1], F.SERIES[2])[k], lw=1.0,
               label=lab + T(': 波長 10 m 未満 %.0f %%(%s)' % (ps, lim), ': wavelengths < 10 m %.0f %% (%s)' % (ps, lim)))
    d.set_xlim(X1, X2)
    d.set_ylim(-90, 55)
    d.set_xlabel('x (m)')
    d.set_ylabel(T('水深 0.8 m 等深線の沖向きの変位 (m)', 'offshore displacement of the 0.8 m contour (m)'))
    d.set_title(T('(d) 5 h 後の凹凸(判定 2・2b。high0 は 45 m 下げて描く)', '(d) Roughness at 5 h (criteria 2, 2b; high0 shifted by −45 m)'), fontsize=9.5)
    d.legend(loc='upper left', fontsize=7)
    F.grid(d)
    F.save(fig, 'result.webp')


# ---------------------------------------------------------------- 結果図(水没離岸堤)
def result_bar():
    core, up, down = regions()
    dz = {tag: zload(tag, 2) - zload(tag, 0) for tag in ('bar0', 'bar')}
    v = {tag: (np.abs(dz[tag][core]).sum() * DX * DX, dz[tag][up].sum() * DX * DX, dz[tag][down].sum() * DX * DX) for tag in dz}
    zb, _ = fields(True)
    fig = F.plt.figure(figsize=(11.0, 6.2))
    gs = fig.add_gridspec(2, 1, height_ratios=[0.62, 1.0], hspace=0.32)
    top = gs[0].subgridspec(1, 2, wspace=0.12)
    bot = gs[1].subgridspec(1, 2, width_ratios=[2.3, 1.0], wspace=0.22)
    maps = [fig.add_subplot(top[0, 0]), fig.add_subplot(top[0, 1])]
    c = fig.add_subplot(bot[0, 0])
    d = fig.add_subplot(bot[0, 1])
    ext = (0, NX * DX, NY * DX, 0)
    for ax, tag, ttl in ((maps[0], 'bar0', T('(a) bar0(遮蔽なし)の 5 h 後の河床の変化', '(a) Bed change of bar0 (no shadowing) at 5 h')),
                         (maps[1], 'bar', T('(b) bar(f_wave_shadow = 1)の 5 h 後の河床の変化', '(b) Bed change of bar (f_wave_shadow = 1) at 5 h'))):
        im = ax.imshow(dz[tag], extent=ext, cmap='RdBu_r', vmin=-0.6, vmax=0.6, interpolation='nearest')
        ax.contour(XC, YC, zb, levels=[0.0], colors=F.GROUND_LINE, linewidths=0.7)
        F.rect(ax, XB1, YB1, XB2 - XB1, YB2 - YB1, 'none', ec=F.WALL, lw=1.2, zorder=6)
        for x0, x1, y1 in ((XB1 + 10, XB2 - 10, 45.0), (XB2 - 10, XB2 + 50, 55.0), (XB1 - 100, XB1, 55.0)):
            F.rect(ax, x0, YL, x1 - x0, y1 - YL, 'none', ec=F.THEORY, lw=0.8, zorder=6, ls=':')
        ax.set_xlim(230, 570)
        ax.set_ylim(90, 0)
        ax.set_aspect('equal')
        ax.set_xlabel('x (m)')
        ax.set_title(ttl, fontsize=9.5)
    maps[0].set_ylabel('y (m)')
    F.label(maps[0], 400, 80, T('点線: 判定の 3 区画。実線の枠: 離岸堤', 'dotted: the 3 judged areas; solid box: breakwater'),
            ha='center', va='center', fontsize=7)
    cax = maps[1].inset_axes([1.02, 0.0, 0.025, 1.0])
    cb = fig.colorbar(im, cax=cax, extend='both')
    cb.set_label(T('Δz (m)', 'Δz (m)'), fontsize=8)
    cb.ax.tick_params(labelsize=7)

    # (c) 岸沿いの分布(y = 20〜55 m の和)
    band = (YC >= YL) & (YC < 55.0)
    for k, tag in enumerate(('bar0', 'bar')):
        c.plot(XC, dz[tag][band, :].sum(axis=0) * DX, color=F.SERIES[k], lw=1.0 if k == 0 else 1.2,
               label=(T('bar0(遮蔽なし)', 'bar0 (no shadowing)'), T('bar(遮蔽あり)', 'bar (shadowing)'))[k])
    c.axhline(0.0, color=F.TEXT2, lw=0.6)
    for (x0, x1), name, xt in (((XB1 - 100, XB1), T('風下', 'downdrift'), 300.0),
                               ((XB1 + 10, XB2 - 10), T('陰の中央', 'lee\ncentre'), 392.0),
                               ((XB2 - 10, XB2 + 50), T('風上側の縁', 'updrift\nedge'), 478.0)):
        F.band(c, x0, x1, axis='x')
        for xv in (x0, x1):
            c.axvline(xv, color=F.TEXT2, lw=0.6, ls=':')
        F.label(c, xt, 12.2, name, ha='center', va='center', fontsize=7)
    c.annotate('', xy=(150, 5.5), xytext=(235, 5.5), arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.4, mutation_scale=10))
    F.note(c, 192, 7.6, T('沿岸漂砂(西向き)', 'longshore transport (west)'), ha='center', va='center', fontsize=7)
    F.note(c, 10, -15.8, T('両端の大きな値は閉じた壁の影響(判定に使わない)', 'large values at both ends: closed walls (not judged)'),
           ha='left', va='bottom', fontsize=7)
    c.set_xlim(0, NX * DX)
    c.set_ylim(-17, 14)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('Σ Δz Δy(y = 20〜55 m。m²)', 'Σ Δz Δy (y = 20–55 m; m²)'))
    c.set_title(T('(c) 5 h 後の岸沿いの分布', '(c) Alongshore distribution at 5 h'), fontsize=9.5)
    c.legend(loc='upper right', fontsize=7)
    F.grid(c)

    # (d) 判定の 3 区画の集計(判定 5)
    names = (T('風下\nΣ Δz', 'downdrift\nΣ Δz'), T('陰の中央\nΣ |Δz|', 'lee centre\nΣ |Δz|'), T('風上側の縁\nΣ Δz', 'updrift edge\nΣ Δz'))
    keys = (2, 0, 1)
    crit = ('> %.1f' % DOWN_RATIO, '< %.1f' % LEE_QUIET, '> %.1f' % UP_RATIO)
    xs = np.arange(3)
    for k, tag in enumerate(('bar0', 'bar')):
        vals = [v[tag][key] for key in keys]
        d.bar(xs + (k - 0.5) * 0.38, vals, width=0.36, color=F.SERIES[k],
              label=(T('bar0(遮蔽なし)', 'bar0 (no shadowing)'), T('bar(遮蔽あり)', 'bar (shadowing)'))[k])
        for x, val in zip(xs + (k - 0.5) * 0.38, vals):
            d.text(x, val + (12 if val >= 0 else -12), '%.0f' % val, ha='center', va='bottom' if val >= 0 else 'top',
                   fontsize=7, color=F.TEXT)
    for x, key, cr in zip(xs, keys, crit):
        rt = ('%.2f' if key == 0 else '%.1f') % (v['bar'][key] / v['bar0'][key])   # Check_wave_shore.py の表示の桁
        F.label(d, x, 345, T('比 %s\n(%s)' % (rt, cr), 'ratio %s\n(%s)' % (rt, cr)), ha='center', va='center', fontsize=7)
    d.axhline(0.0, color=F.TEXT2, lw=0.6)
    d.set_xticks(xs)
    d.set_xticklabels(names, fontsize=7)
    d.set_xlim(-0.6, 2.6)
    d.set_ylim(-340, 400)
    d.set_ylabel(T('区画の集計 (m³)', 'sum over the area (m³)'))
    d.set_title(T('(d) 判定の 3 区画(判定 5。比 = bar/bar0)', '(d) Judged areas (criterion 5; ratio = bar/bar0)'), fontsize=9.5)
    d.legend(loc='lower right', fontsize=7)
    F.grid(d)
    F.save(fig, 'result_bar.webp')


# ---------------------------------------------------------------- 結果図(漂砂の向きの対称)
def result_mirror():
    x = (np.arange(NXP) + 0.5) * DX
    y = (np.arange(NYP) + 0.5) * DX
    z0 = {tag: zload(tag, 0) for tag in ('right', 'left')}
    dz = {tag: zload(tag, 1) - z0[tag] for tag in z0}
    diff = np.abs((dz['right'] + z0['right']) - (dz['left'] + z0['left'])[:, ::-1]).max()
    fig = F.plt.figure(figsize=(11.0, 5.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.15, 1.0], hspace=0.38)
    top = gs[0].subgridspec(1, 2, wspace=0.12)
    maps = [fig.add_subplot(top[0, 0]), fig.add_subplot(top[0, 1])]
    c = fig.add_subplot(gs[1])
    ext = (0, NXP * DX, NYP * DX, 0)
    jr = int(41.25 / DX)
    for ax, tag, deg, ttl in ((maps[0], 'right', 110.0, T('(a) right(波 110°): 漂砂は海に向かって右(西)へ', '(a) right (waves 110°): drift to the right facing the sea (west)')),
                              (maps[1], 'left', 70.0, T('(b) left(波 70°): 漂砂は海に向かって左(東)へ', '(b) left (waves 70°): drift to the left facing the sea (east)'))):
        im = ax.imshow(dz[tag], extent=ext, cmap='RdBu_r', vmin=-0.4, vmax=0.4, interpolation='nearest')
        ax.contour(x, y, z0[tag], levels=[0.0], colors=F.THEORY, linewidths=1.0)
        ax.contour(x, y, -z0[tag], levels=[HB], colors=F.THEORY, linewidths=0.8, linestyles='--')
        wave_arrow(ax, 100.0, 95.0, deg, F.SERIES[0], length=22.0)
        s = -1.0 if tag == 'right' else 1.0
        F.arrow(ax, (100.0 - 20.0 * s, 12.0), (100.0 + 20.0 * s, 12.0), text=None, color=F.SERIES[2])
        F.label(ax, 100.0, 5.5, T('漂砂', 'drift'), ha='center', va='center', fontsize=7)
        ax.set_xlim(0, NXP * DX)
        ax.set_ylim(NYP * DX, 0)
        ax.set_aspect('equal')
        ax.set_xlabel('x (m)')
        ax.set_title(ttl, fontsize=9.5)
    maps[0].set_ylabel(T('北端からの距離 y (m)', 'distance from the north edge y (m)'))
    F.label(maps[0], 113, 86, T('波', 'waves'), ha='center', va='center', fontsize=7)
    F.label(maps[1], 87, 86, T('波', 'waves'), ha='center', va='center', fontsize=7)
    cax = maps[1].inset_axes([1.02, 0.0, 0.025, 1.0])
    cb = fig.colorbar(im, cax=cax, extend='both')
    cb.set_label(T('Δz (m)', 'Δz (m)'), fontsize=8)
    cb.ax.tick_params(labelsize=7)

    c.plot(x, dz['right'][jr], color=F.SERIES[0], lw=2.6, alpha=0.55, label='right')
    c.plot(x, dz['left'][jr, ::-1], color=F.SERIES[1], lw=1.0, ls='--', label=T('left(東西を戻して重ねた)', 'left (mirrored back)'))
    c.axhline(0.0, color=F.TEXT2, lw=0.6)
    F.note(c, 10, 0.27, T('西の壁に堆積', 'deposition at the west wall'), ha='left', va='center', fontsize=7)
    F.note(c, 190, -0.27, T('東の壁で侵食', 'erosion at the east wall'), ha='right', va='center', fontsize=7)
    dt = '0 m' if diff < 5.0e-5 else '%.1e m' % diff       # 出力の桁は 1e-4 m
    F.label(c, 100, 0.27, T('全セルの差の最大 %s(判定 < 1e-3 m)' % dt, 'largest difference over all cells %s (criterion < 1e-3 m)' % dt),
            ha='center', va='center', fontsize=7.5)
    c.set_xlim(0, NXP * DX)
    c.set_ylim(-0.4, 0.42)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('Δz (m)', 'Δz (m)'))
    c.set_title(T('(c) y = 41.25 m の行(判定 6)', '(c) Row y = 41.25 m (criterion 6)'), fontsize=9.5)
    c.legend(loc='lower left', fontsize=7)
    F.grid(c)
    F.save(fig, 'result_mirror.webp')


# ---------------------------------------------------------------- 結果図(途中で保存して再開した計算)
def saved_fields(tag, name):
    """保存した状態のファイルの配列を順に返す(ゼロ抑制の圧縮。要素数と連の数 → (0 の数, 値の数) の表 → 値)"""
    out = []
    with open(os.path.join(HERE, 'save_%s' % tag, name), 'rb') as f:
        def rec(dtype):
            n = np.fromfile(f, '<i4', 1)
            if n.size == 0:
                return None
            a = np.fromfile(f, dtype, n[0] // np.dtype(dtype).itemsize)
            np.fromfile(f, '<i4', 1)
            return a
        while (head := rec('<i8')) is not None:
            runs, vals = rec('<i8').reshape(-1, 2), rec('<f8')
            a, p, k = np.zeros(head[0]), 0, 0
            for zeros, n in runs:
                p += zeros
                a[p:p + n] = vals[k:k + n]
                p, k = p + n, k + n
            out.append(a.reshape(NYP, NXP))
    return out


def result_restart():
    x = (np.arange(NXP) + 0.5) * DX
    y = (np.arange(NYP) + 0.5) * DX
    ext = (0, NXP * DX, NYP * DX, 0)
    fig = F.plt.figure(figsize=(11.0, 2.9))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.0, 1.0], wspace=0.36)
    ax = [fig.add_subplot(gs[0, k]) for k in range(3)]
    for a, tag, ttl in ((ax[0], 'turn_rt1', T('(a) 露出度 E。66 s(保存した時刻)', '(a) Exposure E at 66 s (saved here)')),
                        (ax[1], 'turn', T('(b) 露出度 E。120 s(通しの計算)', '(b) Exposure E at 120 s (straight run)'))):
        h = saved_fields(tag, 'state.dat')[0]
        e = saved_fields(tag, 'geomorph_wave.dat')[0]
        wet = h > 1.0e-3
        a.imshow(np.where(wet, np.nan, 1.0), extent=ext, cmap=ListedColormap([F.GROUND]), vmin=0, vmax=1, interpolation='nearest')
        ime = a.imshow(np.where(wet, e, np.nan), extent=ext, cmap='Blues', vmin=0.0, vmax=1.5, interpolation='nearest')
        a.set_title(ttl, fontsize=9.5)
    d = 1000.0 * (saved_fields('turn_rt0', 'state.dat')[1] - saved_fields('turn', 'state.dat')[1])
    imd = ax[2].imshow(d, extent=ext, cmap='RdBu_r', vmin=-15.0, vmax=15.0, interpolation='nearest')
    ax[2].set_title(T('(c) 露出度なしの再開と通しの河床の差', '(c) Bed: restart without E minus straight run'), fontsize=9.5)
    for a in ax:
        a.contour(x, y, beach_pair('right'), levels=[0.0], colors=F.THEORY, linewidths=0.9)      # 初期の汀線
        for x1, x2, y1, y2 in ((XT1, XT2, YT1, YT2), (XI1, XI2, YI1, YI2)):
            F.rect(a, x1, y1, x2 - x1, y2 - y1, 'none', ec=F.WALL, lw=1.0, zorder=6)
        a.set_xlim(0, NXP * DX)
        a.set_ylim(NYP * DX, 0)
        a.set_aspect('equal')
        a.set_xlabel('x (m)')
        a.tick_params(labelsize=7.5)
    ax[0].set_ylabel(T('北端からの距離 y (m)', 'y from the north edge (m)'), fontsize=8)
    wave_arrow(ax[0], 75.0, 96.0, 150.0, F.TEXT2, length=24.0)
    wave_arrow(ax[0], 125.0, 96.0, 30.0, F.SERIES[1], length=24.0)
    F.label(ax[0], 100.0, 78.0, T('60 s まで | 60 s から', 'until 60 s | from 60 s'), ha='center', va='center', fontsize=7)
    F.label(ax[1], 80.0, 50.8, T('砂州', 'bar'), ha='center', va='center', fontsize=7)
    F.label(ax[1], 142.5, 53.3, T('島', 'island'), ha='center', va='center', fontsize=7)
    F.label(ax[2], 100.0, 82.0, T('最大 %.0f mm。露出度を読み戻せば 0' % np.abs(d).max(), 'up to %.0f mm; 0 when E is restored' % np.abs(d).max()),
            ha='center', va='center', fontsize=7)
    for a, im, lab, ticks, kw in ((ax[1], ime, 'E', [0.0, 0.5, 1.0], {}), (ax[2], imd, 'mm', [-15, 0, 15], {'extend': 'both'})):
        cb = fig.colorbar(im, cax=a.inset_axes([1.03, 0.0, 0.035, 1.0]), ticks=ticks, **kw)
        cb.ax.tick_params(labelsize=7)
        a.text(1.11, 0.25 if lab == 'E' else 0.75, lab, transform=a.transAxes, ha='left', va='center', fontsize=8)
        if lab == 'E':
            cb.ax.set_ylim(0.0, 1.0)
    F.save(fig, 'result_restart.webp')


if __name__ == '__main__':
    setup()
    if os.path.exists(os.path.join(HERE, 'save_turn_rt1', 'geomorph_wave.dat')):
        result_restart()
    if os.path.exists(os.path.join(HERE, 'result_bar', 'Z0002.txt')):
        result()
        result_bar()
        result_mirror()
    else:
        print('result_*/ not found; run ./Run.sh first (only the setup figure was drawn)')
