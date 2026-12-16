#!/usr/bin/env python3
"""test/bedfines の図: 河床の細粒分の帳簿(f_bedfines)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)と param の値から描く。箱の初期の水塊は src/user_initial.f90 の wave_hump と
同じ式(半径 15 m の円形コサイン、中心で +1.0 m)。
結果図は ./Run.sh の結果(save_<構成>/state.dat・geomorph_fines.dat と result_feed/Sf000[12].txt)を読み、検定
(Check_bedfines.py)と同じ量を描く: 箱の中心の行の Δz・Δs_f、箱の固体と細粒分の総量(判定 2b・2c の和は
Check_bedfines.py と同じく Python の sum で足す)、feed の在庫と堆積の縦断(判定 4)、bfeed の Δz・Δs_f の縦断と
入口(判定 6)。水路の縦断は水路の 10 行(行 6〜15)の平均。
"""
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import NX, NY, DX, J1, J2, S, H0, SD0, I_FIX, I_RAMP, I_END, I_DOWN, z_of, sd_of, sdfeed_of  # noqa: E402

NB = 101                          # 箱のセル数(param_*.txt の nx = ny、Δx = 1 m)
H0_BOX, HUMP_L, HUMP_A = 0.5, 30.0, 0.5   # param の h0、wave_hump の ll・hh(水塊は中心で +2 hh)
PORO = 0.4                        # fluv_porosity(Check_bedfines.py の PORO)
SF0_MIX = 0.5 * 10.0              # mix の初期の在庫 fines_frac0 × sd0
LA_BFEED, FRAC_BFEED = 20.0, 0.5  # param_bfeed.txt の fines_la・fines_frac0
Q_IN, CS_IN = 1.7, 0.002          # param_feed.txt の inflow_val・inflow_cs
CH = slice(J1 - 1, J2)            # 水路の行(0 始まりの添字)
CONF = ('off', 'all', 'mix', 'coarse')
COL = {c: F.SERIES[k] for k, c in enumerate(CONF)}


def read_rec(f):
    n = struct.unpack('<i', f.read(4))[0]
    p = f.read(n)
    assert struct.unpack('<i', f.read(4))[0] == n
    return p


def read_rle(f):
    n, nrun = struct.unpack('<2q', read_rec(f))
    runs = struct.unpack('<%dq' % (2 * nrun), read_rec(f))
    raw = read_rec(f)
    packed = struct.unpack('<%dd' % (len(raw) // 8), raw)
    out = np.zeros(n)
    i = k = 0
    for r in range(nrun):
        i += runs[2 * r]
        lit = runs[2 * r + 1]
        out[i:i + lit] = packed[k:k + lit]
        i += lit
        k += lit
    return out


def load(tag, nx, ny):
    """save_<tag>/state.dat の z・sd・hs と geomorph_fines.dat の sf(帳簿なしなら None)。"""
    d = os.path.join(HERE, 'save_%s' % tag)
    with open(os.path.join(d, 'state.dat'), 'rb') as f:
        h, z, rsh, hg, sd, hs = [read_rle(f).reshape(ny, nx) for _ in range(6)]
    sf = None
    if os.path.exists(os.path.join(d, 'geomorph_fines.dat')):
        with open(os.path.join(d, 'geomorph_fines.dat'), 'rb') as f:
            sf = read_rle(f).reshape(ny, nx)
    return z, sd, hs, sf


def pysum(a):
    """Check_bedfines.py と同じ足し方(ファイルの並びの Python の sum)。"""
    return sum(np.asarray(a).ravel().tolist())


def channel_z0():
    return np.array([[z_of(i, j) for i in range(1, NX + 1)] for j in range(1, NY + 1)])


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 0.78], width_ratios=[1.0, 1.25, 1.05], hspace=0.36,
                          wspace=0.28)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])
    d = fig.add_subplot(gs[1, 0:2])
    e = fig.add_subplot(gs[1, 2])

    # (a) 箱の平面と初期の水深
    L = NB * 1.0
    xc = np.arange(NB) + 0.5
    X, Y = np.meshgrid(xc, xc)
    R = np.hypot(X - L / 2, Y - L / 2)
    hb = H0_BOX + np.where(R < HUMP_L / 2, HUMP_A * np.cos(R / HUMP_L * 2 * math.pi) + HUMP_A, 0.0)
    F.rect(a, 0, 0, L, L, F.WATER)
    a.contour(X, Y, hb, levels=[0.75, 1.0, 1.25], colors=F.WATER_LINE, linewidths=0.8)
    F.label(a, L / 2, L / 2 - 18, T('水塊: 中心で h = 1.5 m\n(等値線 0.75・1.00・1.25 m)',
                                    'water hump: h = 1.5 m at the centre\n(contours 0.75, 1.00, 1.25 m)'),
            ha='center', va='top', fontsize=7)
    a.plot([0, L, L, 0, 0], [0, 0, L, L, 0], color=F.WALL, lw=2.4, zorder=4)
    a.plot([0, L], [L / 2, L / 2], color=F.TEXT2, lw=0.8, ls=(0, (1, 2)), zorder=3)
    F.label(a, 3, L / 2 + 2.5, T('中心の行 j = 51', 'centre row j = 51'), ha='left', va='bottom', fontsize=7)
    F.label(a, L / 2, 9, T('静水 h0 = 0.5 m', 'still water h0 = 0.5 m'), ha='center', va='center', fontsize=7.5)
    F.label(a, L / 2, L - 8, T('四辺は壁(閉じた系)', 'walls on all sides\n(closed system)'), ha='center', va='center',
            fontsize=7.5)
    F.dim(a, (0, -6), (L, -6), T('101 m(101 セル)', '101 m (101 cells)'))
    a.set_xlim(-3, L + 3)
    a.set_ylim(-11, L + 3)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 箱(off・all・mix・coarse)の平面\n等値線は初期の水深',
                  '(a) Box (off, all, mix, coarse), plan\ncontours: initial depth'))

    # (b) 箱の中心を通る断面
    eta = hb[NB // 2]
    zmin = -0.55
    F.section(b, xc, np.zeros(NB), eta, zmin=zmin, cells=False)
    F.rect(b, 0, zmin, L, -zmin, 'none', ec=F.GROUND_LINE, lw=0.0, zorder=2, hatch='....')
    b.plot([0, 0], [zmin, 1.75], color=F.WALL, lw=2.4, zorder=5)
    b.plot([L, L], [zmin, 1.75], color=F.WALL, lw=2.4, zorder=5)
    F.label(b, L / 2, -0.28, T('可動層 s_d0 = 10 m(下は省略)、平坦な河床 z0 = 0',
                               'soil s_d0 = 10 m (truncated), flat bed z0 = 0'),
            ha='center', va='center', fontsize=7.5)
    F.dim(b, (10, 0), (10, H0_BOX), 'h0 = 0.5 m', offset=(7.5, 0))
    F.dim(b, (L / 2 - 3.5, H0_BOX), (L / 2 - 3.5, H0_BOX + 2 * HUMP_A), '+1.0 m', offset=(-6.5, 0))
    F.dim(b, (L / 2, 1.62), (L / 2 + HUMP_L / 2, 1.62), T('半径 15 m', 'radius 15 m'), offset=(0, 0.0))
    F.note(b, L - 4, H0_BOX + 0.06, T('t = 0 の水面', 'surface at t = 0'), ha='right', va='bottom')
    b.set_xlim(-2, L + 2)
    b.set_ylim(zmin, 1.85)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('高さ (m)', 'height (m)'))
    b.set_title(T('(b) 箱の中心の断面(鉛直を拡大)', '(b) Section through the box centre\n(vertical exaggerated)'))

    # (c) 1 セルの柱の帳簿(模式)
    c.set_xlim(0, 10)
    c.set_ylim(0, 10)
    c.axis('off')
    x0, x1, xm = 3.0, 7.0, 5.0          # 柱の左端・右端・細粒分と粗粒分の境
    yb, yt, yw = 0.9, 5.6, 7.8          # 柱の下端・河床・水面
    F.rect(c, x0, yt, x1 - x0, yw - yt, F.WATER)
    c.plot([x0, x1], [yw, yw], color=F.WATER_LINE, lw=1.2)
    F.label(c, 6.0, 6.7, T('水\n(h_s)', 'water\n(h_s)'), ha='center', va='center', fontsize=7.5)
    F.rect(c, x0, yb, xm - x0, yt - yb, '#efe6d2', ec=F.GROUND_LINE, lw=0.8)
    F.rect(c, xm, yb, x1 - xm, yt - yb, F.HIGH, ec=F.GROUND_LINE, lw=0.8, hatch='..')
    F.label(c, (x0 + xm) / 2, 1.7, T('s_f\n細粒分', 's_f\nfines'), ha='center', va='center', fontsize=7.5)
    F.label(c, (xm + x1) / 2, 1.7, T('s_d − s_f\n粗粒分', 's_d − s_f\ncoarse'), ha='center', va='center',
            fontsize=7.5)
    F.rect(c, x0, yt - 0.8, x1 - x0, 0.8, 'none', ec=F.TEXT, lw=0.9, ls=(0, (3, 2)), zorder=4)
    F.note(c, x1 + 0.15, yt - 0.4, T('L_a: 混合厚\nf = min(1,\n  s_f/min(L_a, s_d))',
                                    'L_a: mixing\nthickness\nf = min(1,\n  s_f/min(L_a, s_d))'),
           ha='left', va='center', fontsize=7)
    F.dim(c, (x0 - 0.3, yb), (x0 - 0.3, yt), 's_d', offset=(0, -2.0), fontsize=7.5)
    F.arrow(c, (3.6, 4.6), (3.6, 6.95), color=F.SERIES[1], lw=1.4)
    F.arrow(c, (4.4, 6.95), (4.4, 4.6), color=F.SERIES[0], lw=1.4)
    F.label(c, 3.6, 7.05, 'E', ha='center', va='bottom', fontsize=7.5)
    F.label(c, 4.4, 7.05, 'D', ha='center', va='bottom', fontsize=7.5)
    F.note(c, 0.0, 9.6, T('E = f w_f C_eq: 巻き上げ(s_f から、s_f まで)', 'E = f w_f C_eq: entrainment (from s_f, up to s_f)'),
           ha='left', va='center', fontsize=7, color=F.TEXT)
    F.note(c, 0.0, 9.0, T('D = w_f β C: 沈降(s_f へ)', 'D = w_f β C: settling (into s_f)'), ha='left', va='center',
           fontsize=7, color=F.TEXT)
    F.arrow(c, (0.3, 3.3), (x0 - 0.05, 3.3), color=F.FLOW, lw=1.4)
    F.arrow(c, (x1 + 0.05, 3.3), (9.7, 3.3), color=F.FLOW, lw=1.4)
    F.note(c, 0.0, 3.05, T('掃流砂の流入\n(細粒分は\n供給側の ff)', 'bed load in\n(fines at the\nsupplier ff)'),
           ha='left', va='top', fontsize=7)
    F.note(c, 10.0, 3.05, T('流出: 細粒分は\nこのセルの ff', 'out: fines\nat this\ncell ff'), ha='right',
           va='top', fontsize=7)
    F.note(c, 5.0, 0.2, T('層序は持たない(柱の厚さの内訳)', 'no stratigraphy (a split of the column)'),
           ha='center', va='bottom', fontsize=7)
    c.set_title(T('(c) 1 セルの帳簿(模式)', '(c) Ledger of one cell\n(schematic)'))

    # (d) 水路の平面(北が上。行 j は y = NY − j .. NY − j + 1)
    Lc, W = NX * DX, NY * DX
    y0, y1 = (NY - J2) * DX, (NY - J1 + 1) * DX
    F.rect(d, 0, 0, Lc, W, F.HIGH)
    F.rect(d, 0, y0, Lc, y1 - y0, F.WATER)
    F.rect(d, 0, y0, I_FIX * DX, y1 - y0, 'none', ec=F.TEXT2, lw=0.6, zorder=3, hatch='////')
    F.rect(d, (I_DOWN - 1) * DX, y0, (NX - I_DOWN + 1) * DX, y1 - y0, 'none', ec=F.TEXT2, lw=0.6, zorder=3,
           hatch='////')
    d.plot([0, 0, Lc, Lc], [y0, 0, 0, y0], color=F.WALL, lw=2.4, zorder=4)
    d.plot([0, 0, Lc, Lc], [y1, W, W, y1], color=F.WALL, lw=2.4, zorder=4)
    d.plot([Lc, Lc], [y0, y1], color=F.WALL, lw=1.0, ls=(0, (2, 2)), zorder=4)
    for yy in np.arange(y0 + 1, y1, 2.0):
        F.arrow(d, (-3.6, yy), (-0.25, yy))
        F.arrow(d, (Lc + 0.25, yy), (Lc + 3.6, yy))
    F.label(d, -3.9, (y0 + y1) / 2, T('区間流入\nQ = %.1f m³/s\n(行 6〜15)' % Q_IN,
                                       'segment inflow\nQ = %.1f m³/s\n(rows 6–15)' % Q_IN),
            ha='right', va='center', fontsize=7.5)
    F.label(d, Lc + 3.9, (y0 + y1) / 2, T('自由流出', 'free\noutflow'), ha='left', va='center', fontsize=7.5)
    F.label(d, 27.0, (y0 + y1) / 2 + 2.2,
            T('feed: 流入に細粒分の濃度 %.3f(浮遊砂のみ)' % CS_IN, 'feed: fines at C = %.3f in the inflow '
              '(suspended load only)' % CS_IN), ha='center', va='center', fontsize=7.5)
    F.label(d, 27.0, (y0 + y1) / 2 - 2.2,
            T('bfeed: 容量給砂(掃流砂のみ。給砂は流入セルの組成)', 'bfeed: capacity feed (bed load only)\n'
              'with the composition of the inflow cell'), ha='center', va='center', fontsize=7.5)
    F.label(d, I_FIX * DX / 2, y1 + 1.2, T('feed のみ\n非侵食', 'non-erodible\nin feed only'), ha='center',
            va='bottom', fontsize=6.5)
    F.label(d, (I_DOWN - 1 + NX) / 2 * DX, y1 + 1.2, T('非侵食', 'non-erodible'), ha='center', va='bottom',
            fontsize=6.5)
    F.label(d, 27.0, W - 2.5, T('乾いた河岸(河床 +2 m)', 'dry bank (bed +2 m)'), ha='center', va='center',
            fontsize=7.5)
    F.label(d, 27.0, 2.5, T('乾いた河岸(河床 +2 m)', 'dry bank (bed +2 m)'), ha='center', va='center', fontsize=7.5)
    F.dim(d, (0, -1.4), (Lc, -1.4), T('60 m(Δx = 1 m)', '60 m (Δx = 1 m)'))
    F.dim(d, (51.0, y0), (51.0, y1), '10 m', offset=(0, 0))
    d.set_xlim(-12.5, Lc + 9.5)
    d.set_ylim(-2.6, W + 0.4)
    d.set_aspect('equal')
    d.axis('off')
    d.set_title(T('(d) 水路(feed・bfeed)の平面。勾配 %.3f で西が高い、初期水深 %.1f m。斜線は土層厚 0' % (S, H0),
                  '(d) Channel (feed, bfeed), plan: slope %.3f (higher in the west),\ndepth %.1f m at t = 0; '
                  'hatched: soil thickness 0' % (S, H0)))

    # (e) 水路の土層厚と在庫の縦断
    ii = np.arange(1, NX + 1)
    xcc = (ii - 0.5) * DX
    sdi = np.array([sd_of(i, J1) for i in ii])
    sdf = np.array([sdfeed_of(i, J1) for i in ii])
    for xv in (I_FIX, I_RAMP, I_END - 1, I_DOWN - 1):
        e.axvline(xv * DX, color=F.GRID, lw=0.8, zorder=0)
    xs, ss = F.steps(xcc, sdi)
    e.plot(xs, ss, color=F.SERIES[0], lw=1.6, label=T('feed: s_d0(s_f0 = 0)', 'feed: s_d0 (s_f0 = 0)'))
    xs, ss = F.steps(xcc, sdf)
    e.plot(xs, ss, color=F.SERIES[1], lw=1.2, ls=(0, (4, 2)), label=T('bfeed: s_d0', 'bfeed: s_d0'))
    xs, ss = F.steps(xcc, FRAC_BFEED * sdf)
    e.plot(xs, ss, color=F.SERIES[1], lw=1.0, ls=(0, (1, 1.5)), label=T('bfeed: s_f0 = 0.5 s_d0',
                                                                       'bfeed: s_f0 = 0.5 s_d0'))
    e.plot([0, Lc], [LA_BFEED, LA_BFEED], color=F.THEORY, lw=0.8, ls=(0, (6, 3)), zorder=1)
    F.note(e, Lc - 0.5, LA_BFEED - 0.5, T('bfeed の L_a = 20 m\n(どのセルの s_d より厚い)',
                                         'L_a = 20 m in bfeed\n(thicker than s_d in every cell)'), ha='right',
           va='top', fontsize=7)
    e.annotate(T('ランプ(列 51〜54)', 'ramp (columns 51–54)'), xy=(52.3, 3.0),
               xytext=(47.5, 2.6), ha='right', va='center', fontsize=7, color=F.TEXT2,
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.7, mutation_scale=7))
    e.set_xlim(0, Lc)
    e.set_ylim(0, 28.0)
    e.set_xlabel('x (m)')
    e.set_ylabel(T('厚さ (m)', 'thickness (m)'))
    e.set_title(T('(e) 土層厚 s_d0 と在庫 s_f0(全行で同じ)', '(e) Soil s_d0 and stock s_f0\n(same in all rows)'))
    e.legend(loc='upper left', fontsize=7)
    F.grid(e)
    F.save(fig, 'setup.webp')


def result():
    fig = F.plt.figure(figsize=(11.0, 8.2))
    gs = fig.add_gridspec(2, 2, hspace=0.44, wspace=0.24)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])

    box = {t: load(t, NB, NB) for t in CONF}

    # (a) 箱の中心の行(j = 51)の Δz と Δs_f
    xc = np.arange(NB) + 0.5
    jr = NB // 2
    a.axhline(0, color=F.TEXT2, lw=0.6)
    a.plot(xc, box['off'][0][jr] * 1e3, color=COL['off'], lw=2.4, label=T('off(帳簿なし)Δz', 'off (no ledger) Δz'))
    a.plot(xc, box['all'][0][jr] * 1e3, color=COL['all'], lw=1.0, ls=(0, (4, 2)),
           label=T('all(細粒 100 %)Δz', 'all (100 % fines) Δz'))
    a.plot(xc, box['mix'][0][jr] * 1e3, color=COL['mix'], lw=1.4, label=T('mix Δz', 'mix Δz'))
    a.plot(xc[::2], (box['mix'][3][jr] - SF0_MIX)[::2] * 1e3, ls='none', marker='o', ms=3.2, mfc='none',
           mec=COL['mix'], mew=0.8, label=T('mix Δs_f', 'mix Δs_f'))
    a.plot(xc, box['coarse'][0][jr] * 1e3, color=COL['coarse'], lw=1.4, label=T('coarse Δz', 'coarse Δz'))
    a.set_xlim(12, 89)
    a.set_ylim(-3.6, 1.0)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('8 s の変化 (mm)', 'change at 8 s (mm)'))
    a.set_title(T('(a) 箱の中心の行の河床 Δz と在庫 Δs_f', '(a) Bed Δz and stock Δs_f along the box centre row'))
    a.legend(loc='lower center', ncol=3, fontsize=7)
    F.note(a, 50.5, 0.62, T('all は off と同じ値(state.dat がバイト一致)\nmix は Δs_f = Δz(f = 1 で粗粒分は動かない)',
                            'all equals off (state.dat byte-identical)\nmix: Δs_f = Δz (f = 1, coarse part does not move)'),
           ha='center', va='center', fontsize=7)
    F.grid(a)

    # (b) 箱の固体と細粒分の総量(m³。セルは 1 m²)
    terms = ['Σh_s', '(1 − λ)\nΣ(z − z0)', '(1 − λ)\nΣ(s_f − s_f0)']
    sf0 = {'off': None, 'all': 10.0, 'mix': SF0_MIX, 'coarse': 0.0}
    w = 0.19
    vals = {}
    for k, t in enumerate(CONF):
        z, sd, hs, sf = box[t]
        v = [pysum(hs), (1.0 - PORO) * pysum(z)]
        v.append(np.nan if sf is None else (1.0 - PORO) * pysum(sf - sf0[t]))
        vals[t] = v
        xb = np.arange(3) + (k - 1.5) * w
        b.bar(xb, v, width=w * 0.92, color=COL[t], label=t, zorder=3)
    b.axhline(0, color=F.TEXT2, lw=0.6, zorder=4)
    b.set_xticks(np.arange(3))
    b.set_xticklabels(terms)
    b.set_ylim(-1.25, 1.25)
    b.set_ylabel(T('8 s の総量 (m³)', 'total at 8 s (m³)'))
    b.set_title(T('(b) 箱の固体と細粒分の収支(全 10,201 セル)', '(b) Budget of solids and fines in the box (10,201 cells)'))
    F.grid(b, axis='y')
    b.legend(loc='lower left', ncol=2, fontsize=7)
    z, sd, hs, sf = box['mix']
    solids = pysum(hs) + (1.0 - PORO) * pysum(z)
    fines = pysum(hs) + (1.0 - PORO) * pysum(sf - SF0_MIX)
    F.note(b, 0.55, 0.62, T('mix の残差(判定 2b・2c)\n  Σh_s + (1 − λ)Σ(z − z0) = %.2e m³\n  Σh_s + (1 − λ)Σ(s_f − s_f0) = %.2e m³\n'
                            'coarse: h_s と s_f は厳密に 0(判定 3)' % (solids, fines),
                            'residuals of mix (criteria 2b, 2c)\n  Σh_s + (1 − λ)Σ(z − z0) = %.2e m³\n'
                            '  Σh_s + (1 − λ)Σ(s_f − s_f0) = %.2e m³\ncoarse: h_s and s_f exactly 0 (criterion 3)'
                            % (solids, fines)), ha='left', va='center', fontsize=7.5, color=F.TEXT)
    F.note(b, -0.45, 0.98, T('Σh_s = %.4f(mix %.4f)' % (vals['off'][0], vals['mix'][0]),
                             'Σh_s = %.4f (mix %.4f)' % (vals['off'][0], vals['mix'][0])), ha='left', va='center',
           fontsize=7)
    F.note(b, 2.0 - 1.5 * w, -0.1, T('off は\n帳簿なし', 'off has\nno ledger'), ha='center', va='top', fontsize=6.5)

    # (c) feed: 在庫と堆積の縦断(水路の 10 行の平均)
    z0c = channel_z0()
    xcc = (np.arange(1, NX + 1) - 0.5) * DX
    z, sd, hs, sf = load('feed', NX, NY)
    dz = z - z0c
    for x0, x1 in ((0, I_FIX * DX), ((I_DOWN - 1) * DX, NX * DX)):
        F.rect(c, x0, 0, x1 - x0, 8.0, 'none', ec=F.GRID, lw=0.0, zorder=0, hatch='////')
    for k, ls in ((1, (0, (1, 1.5))), (2, (0, (4, 2)))):
        s_t = np.loadtxt(os.path.join(HERE, 'result_feed', 'Sf%04d.txt' % k))
        c.plot(xcc, s_t[CH].mean(axis=0) * 1e3, color=F.SERIES[1], lw=1.0, ls=ls,
               label=T('s_f(%d 分)' % (10 * k), 's_f (%d min)' % (10 * k)))
    c.plot(xcc, sf[CH].mean(axis=0) * 1e3, color=F.SERIES[1], lw=1.6, label=T('s_f(30 分)', 's_f (30 min)'))
    c.plot(xcc[::2], dz[CH].mean(axis=0)[::2] * 1e3, ls='none', marker='o', ms=3.4, mfc='none', mec=F.SERIES[0],
           mew=0.9, label=T('z − z0(30 分)', 'z − z0 (30 min)'))
    c.set_xlim(0, NX * DX)
    c.set_ylim(0, 8.0)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('水路の 10 行の平均 (mm)', 'mean of the 10 channel rows (mm)'))
    c.set_title(T('(c) feed: 粗粒の河床に積もった細粒分の在庫と堆積', '(c) feed: stock of fines and deposit on the coarse bed'))
    c.legend(loc='lower center', ncol=2, fontsize=7)
    F.note(c, 30, 7.85, T('(4a) min(z − z0) = %.2e m\n(4b) max|s_f − (z − z0)| = %.2e m\n(4c) max s_f = %.3f mm'
                          '(セルの最大)' % (dz.min(), np.abs(sf - dz).max(), sf.max() * 1e3),
                          '(4a) min(z − z0) = %.2e m\n(4b) max|s_f − (z − z0)| = %.2e m\n(4c) max s_f = %.3f mm '
                          '(largest cell)' % (dz.min(), np.abs(sf - dz).max(), sf.max() * 1e3)),
           ha='center', va='top', fontsize=7, color=F.TEXT)
    F.note(c, 2.5, 0.25, T('非侵食', 'non-\nerodible'), ha='center', va='bottom', fontsize=6.5)
    F.note(c, 57.0, 0.25, T('非侵食', 'non-\nerodible'), ha='center', va='bottom', fontsize=6.5)
    F.grid(c)

    # (d) bfeed: Δz と Δs_f の縦断(水路の 10 行の平均)
    z, sd, hs, sf = load('bfeed', NX, NY)
    sd0 = np.array([[sdfeed_of(i, j) for i in range(1, NX + 1)] for j in range(1, NY + 1)])
    dz = (z - z0c)
    dsf = sf - FRAC_BFEED * sd0
    d.axvspan((I_END - 1) * DX + 1.0, (I_DOWN - 1) * DX, color=F.WINDOW, lw=0, zorder=0)
    F.rect(d, (I_DOWN - 1) * DX, -22, (NX - I_DOWN + 1) * DX, 54, 'none', ec=F.GRID, lw=0.0, zorder=0, hatch='////')
    d.axhline(0, color=F.TEXT2, lw=0.6)
    mdz = dz[CH].mean(axis=0) * 1e3
    mdsf = dsf[CH].mean(axis=0) * 1e3
    xs, vs = F.steps(xcc, mdz)
    d.plot(xs, vs, color=F.SERIES[0], lw=1.5, label=T('Δz', 'Δz'))
    xs, vs = F.steps(xcc, mdsf)
    d.plot(xs, vs, color=F.SERIES[1], lw=1.5, label=T('Δs_f', 'Δs_f'))
    xs, vs = F.steps(xcc, FRAC_BFEED * mdz)
    d.plot(xs, vs, color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
           label=T('0.5 Δz(ff = s_f/s_d = 0.5)', '0.5 Δz (ff = s_f/s_d = 0.5)'))
    d.plot([xcc[0]], [0], marker='o', ms=5, color=F.TEXT, mec='white', ls='none', zorder=6)
    F.label(d, 1.5, -7.0, T('(6a)(6b) 入口 i = 1:\nmax|Δz| = %.2e m、max|Δs_f| = %.2e m'
                            % (np.abs(dz[CH, 0]).max(), np.abs(dsf[CH, 0]).max()),
                            '(6a)(6b) inlet i = 1:\nmax|Δz| = %.2e m, max|Δs_f| = %.2e m'
                            % (np.abs(dz[CH, 0]).max(), np.abs(dsf[CH, 0]).max())),
            ha='left', va='top', fontsize=7)
    F.note(d, 1.5, -17.0, T('(6d) max|Δz| = %.1f mm、max|Δs_f| = %.1f mm(どちらもランプのセル)\n'
                            '(6e) 全セルの max|s_f − 0.5 s_d| = %.1e m\n      (ランプと非侵食の列の堆積も)'
                            % (np.abs(dz).max() * 1e3, np.abs(dsf).max() * 1e3, np.abs(sf - FRAC_BFEED * sd).max()),
                            '(6d) max|Δz| = %.1f mm, max|Δs_f| = %.1f mm (both in ramp cells)\n'
                            '(6e) max|s_f − 0.5 s_d| over all cells = %.1e m\n'
                            '      (ramp and deposit on the non-erodible columns included)'
                            % (np.abs(dz).max() * 1e3, np.abs(dsf).max() * 1e3, np.abs(sf - FRAC_BFEED * sd).max())),
           ha='left', va='center', fontsize=7, color=F.TEXT)
    F.note(d, 57.0, 7.5, T('非侵食', 'non-\nerodible'), ha='center', va='top', fontsize=6.5)
    d.set_xlim(0, NX * DX)
    d.set_ylim(-22, 8)
    d.set_xlabel('x (m)')
    d.set_ylabel(T('10 分の変化、水路の 10 行の平均 (mm)', 'change at 10 min, mean of channel rows (mm)'))
    d.set_title(T('(d) bfeed: 掃流砂に同伴する細粒分', '(d) bfeed: fines carried with the bed load'))
    d.legend(loc='upper center', ncol=3, fontsize=7)
    F.grid(d)
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
