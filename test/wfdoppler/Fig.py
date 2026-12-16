#!/usr/bin/env python3
"""test/wfdoppler の図: 流れの上の波(ドップラー効果・作用量の流束の保存・阻止・河口の噴流)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result_flux.webp・figs/result_block.webp・
                          figs/result_river.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の地形(z.txt・z_river.txt)と param*.txt の値から描く(水路の断面の水位だけは、
result/ があれば基本の構成の最終出力を描く)。結果図は ./Run.sh の結果(result*/ の最終出力 9998 の
bil と wavefield.csv)を読み、Check_wfdoppler.py の関数(分散関係 doppler・読み込み)で同じ量
(作用量の流束の保存からの相対差、阻止の点、台帳、河道の波高)を組み立てて描く。判定の行は
Check_wfdoppler.py と同じ北から 2 行目(0 始まりの行 1)。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from Check_wfdoppler import (NX, NY, G, RHO, H0, read_bil, read_csv,  # noqa: E402
                             param_value, doppler, energy)

DX = 5.0
XC = (np.arange(NX) + 0.5) * DX            # 水路のセル中心の x (m)
J = 1                                      # 判定の行(0 始まり。北から 2 行目)
RNX, RNY, RDX = 120, 80, 2.5               # 河口の噴流の格子(param_river.txt)
RX = (np.arange(RNX) + 0.5) * RDX
CH = slice(38, 42)                         # 河道の行(0 始まり。Check_wfdoppler.py の river と同じ)
S = F.SERIES


def path(*p):
    return os.path.join(HERE, *p)


def res(tag):
    return path('result' if tag == 'base' else 'result_' + tag)


def par(tag):
    return path('param.txt' if tag == 'base' else 'param_%s.txt' % tag)


def omega(tag):
    return 2.0 * math.pi / param_value(par(tag), 'wf_trep')


def fields(tag, nx=NX, ny=NY):
    d = res(tag)
    a = {n: np.array(read_bil(d, n, nx=nx, ny=ny)) for n in ('E', 'u', 'Wh')}
    a['Z'] = np.array(read_bil(d, 'Z', '0000', nx=nx, ny=ny))
    a['h'] = a['E'] - a['Z']
    return a


def solve(om, h, u):
    """Check_wfdoppler.doppler((k, σ, c_g) か阻止なら None)。流速の探索で桁あふれしたら阻止とみなす"""
    try:
        return doppler(om, h, u)
    except (OverflowError, ZeroDivisionError, ValueError):
        return None


def flux_theory(a, om, i0, wavetype, e0=None, cur=True):
    """セル i0 の作用量の流束 (c_g + U)E/σ を保つ理論のエネルギー(Check の flux_deviation と同じ。阻止は nan)。
    cur=False は流れの作用なし(U = 0 で σ = ω、エネルギーの流束 c_g E の保存 = 浅水変形だけ)"""
    uu = a['u'][J] if cur else np.zeros(NX)
    prof = [solve(om, a['h'][J, i], uu[i]) for i in range(NX)]
    k0, s0, c0 = prof[i0]
    e_ref = energy(a['Wh'][J, i0], wavetype) if e0 is None else e0
    flux = (c0 + uu[i0]) * e_ref / s0
    out = np.full(NX, np.nan)
    for i, p in enumerate(prof):
        if p is not None:
            out[i] = flux * p[1] / (p[2] + uu[i])
    return out, prof


def height(e, wavetype):
    return np.sqrt((8.0 if wavetype == 2 else 16.0) * np.asarray(e) / (RHO * G))


def u_block(om, h):
    """逆流の阻止の流速(分散関係の枝の根がなくなる最小の逆流の速さ)を 2 分法で"""
    lo, hi = 0.0, 3.0
    for _ in range(50):
        m = 0.5 * (lo + hi)
        if solve(om, h, -m) is None:
            hi = m
        else:
            lo = m
    return 0.5 * (lo + hi)


# ---------------------------------------------------------------- 配置図
def plan(ax, opposing, title):
    """水路の平面(縦を誇張)。opposing: 東端の列の湧き出しから西へ流れる逆流の構成"""
    L, W = NX * DX, NY * DX
    F.rect(ax, 0, 0, L, W, F.WATER, zorder=1)
    F.rect(ax, 0, (NY - J - 1) * DX, L, DX, F.WINDOW, zorder=2)
    xs = L - DX if opposing else 0.0
    F.rect(ax, xs, 0, DX, W, F.FLOW, zorder=3, alpha=0.6)
    ax.plot([xs + DX / 2] * NY, (np.arange(NY) + 0.5) * DX, ls='none', marker='o', ms=3.2, color=F.FLOW, mec='white',
            mew=0.6, zorder=6)
    for y in (0.0, W):
        ax.plot([0, L], [y, y], color=F.WALL, lw=1.2, ls=(0, (4, 2)), zorder=4)
    xw = L if opposing else 0.0
    ax.plot([xw, xw], [0, W], color=F.WALL, lw=2.4, zorder=5)
    if opposing:
        ax.plot([0, 0], [0, W], color=F.FLOW, lw=1.2, zorder=4)
    for y0 in (8.0, 20.0):
        F.arrow(ax, (6, y0), (86, y0), color=F.FLOW, lw=1.3)
    F.label(ax, 92, 14, T('波(東へ)', 'waves (eastward)'), ha='left', va='center')
    if opposing:
        F.arrow(ax, (575, 12), (455, 12), color=F.WALL, lw=1.3)
        F.label(ax, 449, 12, T('流れ(西へ)', 'current (westward)'), ha='right', va='center')
    else:
        F.arrow(ax, (210, 12), (330, 12), color=F.WALL, lw=1.3)
        F.label(ax, 336, 12, T('流れ(東へ)', 'current (eastward)'), ha='left', va='center')
    F.label(ax, 300, (NY - J - 0.5) * DX, T('判定の行(北から 2 行目)', 'row used by the checks (2nd from the north)'),
            ha='center', va='center')
    if opposing:
        F.note(ax, 0, W + 3, T('西: 波の入射、流れの長波放射(流出)', 'W: incident waves; long-wave radiation (outflow)'),
               ha='left', va='bottom')
        F.note(ax, L, -3, T('東: 流れの壁(湧き出しの列 q = 1.2 m²/s)、波の吸収',
                            'E: wall, source column q = 1.2 m²/s; waves absorbed'), ha='right', va='top')
    else:
        F.note(ax, 0, W + 3, T('西: 波の入射、流れの壁(湧き出しの列 q = 1.2 m²/s)',
                               'W: incident waves; wall, source column q = 1.2 m²/s'), ha='left', va='bottom')
        F.note(ax, L, -3, T('東: 流れの長波放射(流出)、波の吸収', 'E: long-wave radiation (outflow); waves absorbed'),
               ha='right', va='top')
    F.note(ax, 0, -3, T('南北: 側方 Neumann(波・流れ)', 'N, S: lateral Neumann'), ha='left', va='top')
    ax.set_xlim(-8, L + 8)
    ax.set_ylim(-16, W + 14)
    ax.set_yticks([0, 20, 40])
    ax.set_ylabel('y (m)')
    ax.set_title(title)
    for s in ('left', 'bottom'):
        ax.spines[s].set_color(F.GRID)


def setup():
    z = np.loadtxt(path('z.txt'))[J]
    zr = np.loadtxt(path('z_river.txt'))
    L, W = NX * DX, NY * DX
    eta = None
    if os.path.exists(os.path.join(res('base'), 'E9998.bil')):
        eta = np.array(read_bil(res('base'), 'E'))[J]
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.3, 1.0], width_ratios=[2.0, 1.0], hspace=0.3, wspace=0.1)
    gl = gs[0, 0].subgridspec(2, 1, hspace=0.75)
    a = fig.add_subplot(gl[0])
    b = fig.add_subplot(gl[1])
    d = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, :])

    plan(a, True, T('(a) 逆流の構成(基本・opp・opp_u・nocur・rt。縦を誇張)',
                    '(a) opposing current (base, opp, opp_u, nocur, rt; vertical scale exaggerated)'))
    plan(b, False, T('(b) 順流の構成(fol・fol72)', '(b) following current (fol, fol72)'))
    b.set_xlabel('x (m)')

    # (c) 縦断面
    zb = z
    ee = eta if eta is not None else np.zeros(NX)
    F.section(c, XC, zb, ee, zmin=-3.6)
    slope = (zb[-1] - zb[0]) / (XC[-1] - XC[0])
    F.label(c, 300, -3.25, T('河床: 西端 %.1f m → 東端 %.1f m(一様勾配 1/%.0f)' % (zb[0], zb[-1], 1.0 / slope),
                             'bed: %.1f m at the west end to %.1f m at the east end (uniform slope 1/%.0f)'
                             % (zb[0], zb[-1], 1.0 / slope)), ha='center', va='center')
    lab = (T('水位(基本の計算結果。西端の流出で約 %.2f m)' % ee[0], 'water level (base run; about %.2f m at the west '
             'outflow)' % ee[0]) if eta is not None else T('水位(./Run.sh の後に計算結果を描く)',
                                                           'water level (drawn from the results after ./Run.sh)'))
    F.label(c, 120, ee[0] + 0.12, lab, ha='left', va='bottom')
    F.dim(c, (12, zb[0]), (12, ee[0]), T('h = %.1f m' % (ee[0] - zb[0]), 'h = %.1f m' % (ee[0] - zb[0])),
          offset=(26, 0))
    F.dim(c, (588, zb[-1]), (588, ee[-1]), 'h = %.1f m' % (ee[-1] - zb[-1]), offset=(-26, 0))
    F.dim(c, (0, 0.85), (115 * DX, 0.85), T('opp: 作用量の流束の判定 セル 1〜115', 'opp: action-flux check, cells 1-115'))
    F.dim(c, (2 * DX, 1.3), (117 * DX, 1.3), T('fol・fol72: セル 3〜117', 'fol, fol72: cells 3-117'))
    xp = (110 + 0.5) * DX
    F.probe(c, xp, ee[110])
    F.label(c, xp - 6, ee[110] + 0.12, T('nocur の判定 x = %.1f m' % xp, 'nocur check x = %.1f m' % xp), ha='right',
            va='bottom')
    F.note(c, 300, 1.62, T('blk の判定の区間(阻止の点・砕波の手前)は結果で決まる(図 3)',
                           'the ranges of the blk checks (blocking point, upstream of breaking) follow from the results '
                           '(Figure 3)'), ha='center', va='bottom')
    c.set_xlim(-8, L + 8)
    c.set_ylim(-3.6, 1.95)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    c.set_title(T('(c) 水路の縦断面(120 × 8 セル, Δx = Δy = 5 m)', '(c) longitudinal section of the channel '
                  '(120 × 8 cells, Δx = Δy = 5 m)'))

    # (d) 河口の噴流の平面
    land = zr > 0.0
    chan = np.where(zr[:, 0] < 0.0)[0]                    # 陸を貫く河道の行
    y0c, y1c = (RNY - 1 - chan.max()) * RDX, (RNY - chan.min()) * RDX
    xs = RX[np.argmax(~land[0])] - RDX / 2                 # 汀線(陸の東端)
    zsea = zr[0]
    xch = RX[np.where(zr[chan[0]] <= zsea - 1e-9)[0].max()] + RDX / 2 if np.any(zr[chan[0]] < zsea - 1e-9) else xs
    Lr, Wr = RNX * RDX, RNY * RDX
    F.rect(d, 0, 0, Lr, Wr, F.WATER, zorder=1)
    F.rect(d, 0, 0, xs, y0c, F.GROUND, zorder=2)
    F.rect(d, 0, y1c, xs, Wr - y1c, F.GROUND, zorder=2)
    d.plot([xs, xs], [0, y0c], color=F.GROUND_LINE, lw=0.8, zorder=3)
    d.plot([xs, xs], [y1c, Wr], color=F.GROUND_LINE, lw=0.8, zorder=3)
    for y in (y0c, y1c):
        d.plot([xs, xch], [y, y], color=F.GROUND_LINE, lw=0.7, ls=(0, (2, 2)), zorder=3)
    for hh in (1.0, 2.0):
        xc = RX[np.argmax(-zsea >= hh - 1e-9)] - RDX / 2
        d.plot([xc, xc], [0, Wr], color=F.TEXT2, lw=0.5, ls=(0, (1, 2)), zorder=3)
        txt = (T('水深 %.0f m', 'depth %.0f m') if hh == 1.0 else '%.0f m') % hh
        F.note(d, xc + 1.5, 4, txt, ha='left', va='bottom', fontsize=7, rotation=90)
    F.rect(d, 20.0, y0c, 60.0, y1c - y0c, F.WINDOW, ec=F.TEXT2, lw=0.6, zorder=4)
    F.rect(d, 100.0, y0c, 100.0, y1c - y0c, F.WINDOW, ec=F.TEXT2, lw=0.6, zorder=4)
    F.label(d, 50, y1c + 6, T('河道 x = 20〜80 m\n(平均)', 'channel x = 20-80 m\n(mean)'), ha='center', va='bottom',
            fontsize=7)
    F.label(d, 165, y1c + 6, T('噴流 x = 100〜200 m\n(最大)', 'jet x = 100-200 m\n(max)'), ha='center', va='bottom',
            fontsize=7)
    F.arrow(d, (2, (y0c + y1c) / 2), (18, (y0c + y1c) / 2), color=F.WALL, lw=1.3)
    F.label(d, 4, y0c - 30, T('流入 12 m³/s\n(1 m/s、河床 −1.2 m)', 'inflow 12 m³/s\n(1 m/s, bed −1.2 m)'),
            ha='left', va='center', fontsize=7)
    for yy in (30.0, 170.0):
        F.arrow(d, (296, yy), (246, yy), color=F.FLOW, lw=1.3)
        for s in (-1, 1):
            ang = math.radians(20.0 * s)
            d.plot([296, 296 - 40 * math.cos(ang)], [yy, yy + 40 * math.sin(ang)], color=F.FLOW, lw=0.6,
                   ls=(0, (2, 1.5)), zorder=5)
    F.label(d, 294, 64, T('入射: 不規則波\n$H_{m0}$ = 0.2 m, T = 2.5 s\n西向き, 方向分散 20°',
                           'incident: random waves\n$H_{m0}$ = 0.2 m, T = 2.5 s\nwestward, spreading 20°'),
            ha='right', va='center', fontsize=7)
    for y in (0.0, Wr):
        d.plot([0, Lr], [y, y], color=F.WALL, lw=1.0, ls=(0, (4, 2)), zorder=6)
    d.plot([Lr, Lr], [0, Wr], color=F.FLOW, lw=1.4, zorder=6)
    d.plot([0, 0], [0, Wr], color=F.WALL, lw=2.0, zorder=6)
    F.label(d, xs / 2, 150, T('陸 +1.5 m', 'land +1.5 m'), ha='center', va='center', fontsize=7)
    F.note(d, 0, -8, T('東: 波の入射・流れの長波放射。西: 流れの壁・波の吸収。\n南北: 側方 Neumann。120 × 80 セル, Δx = 2.5 m',
                       'E: incident waves, long-wave radiation. W: wall, absorbing.\nN and S: lateral Neumann. '
                       '120 × 80 cells, Δx = 2.5 m'), ha='left', va='top', fontsize=7)
    d.set_aspect('equal')
    d.set_xlim(-6, Lr + 6)
    d.set_ylim(-34, Wr + 6)
    d.set_xticks([0, 100, 200, 300])
    d.set_yticks([0, 100, 200])
    d.set_xlabel('x (m)')
    d.set_title(T('(d) 河口の噴流(river・river_nocur)', '(d) river-mouth jet (river, river_nocur)'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果図
OPP, FOL = (0, 114), (2, 116)               # Check_wfdoppler.py の判定のセル(0 始まり)


def deviation(tag, rng):
    a = fields(tag)
    ep, prof = flux_theory(a, omega(tag), rng[0], 2)
    e = energy(a['Wh'][J], 2)
    return np.abs(e - ep) / ep, a, prof


def result_flux():
    fig, ax = F.figure(2, 3, height=6.6)
    ax = ax.ravel()
    # (a) 波高と理論
    first = True
    for tag, col, rng, name in (('opp', S[0], OPP, T('opp(逆流)', 'opp (opposing)')),
                                ('fol', S[1], FOL, T('fol(順流)', 'fol (following)'))):
        a = fields(tag)
        om = omega(tag)
        ep, _ = flux_theory(a, om, rng[0], 2)
        en, _ = flux_theory(a, om, rng[0], 2, cur=False)
        sl = slice(rng[0], rng[1] + 1)
        ax[0].plot(XC, a['Wh'][J], color=col, lw=2.4, alpha=0.75, label=name)
        ax[0].plot(XC[sl], height(ep[sl], 2), color=F.THEORY, lw=0.8,
                   label=T('理論: 作用量の流束の保存', 'theory: action-flux conservation') if first else None)
        ax[0].plot(XC[sl], height(en[sl], 2), color=F.THEORY, lw=0.8, ls=(0, (4, 2)),
                   label=T('流れの作用なし(浅水変形だけ)', 'without the current effect (shoaling only)') if first else None)
        first = False
    ax[0].set_ylabel(T('波高 H (m)', 'wave height H (m)'))
    ax[0].set_title(T('(a) 規則波の波高(T = 4 s)', '(a) height of regular waves (T = 4 s)'))
    ax[0].legend(loc='upper left')
    ax[0].set_ylim(0.044, 0.07)

    # (b) 作用量の流束の保存からの相対差
    worst = {}
    for tag, col, rng in (('opp', S[0], OPP), ('fol', S[1], FOL), ('fol72', S[2], FOL)):
        err = deviation(tag, rng)[0]
        sl = slice(rng[0] + 1, rng[1] + 1)
        ax[1].semilogy(XC[sl], np.maximum(err[sl], 1e-10), color=col, lw=1.0,
                       label={'opp': 'opp', 'fol': T('fol(40 ビン)', 'fol (40 bins)'),
                              'fol72': T('fol72(72 ビン)', 'fol72 (72 bins)')}[tag])
        worst[tag] = np.nanmax(err[rng[0]:rng[1] + 1])
    F.band(ax[1], 1e-10, 2e-4, label=T('許容 fol・fol72(2e-4)', 'tolerance fol, fol72 (2e-4)'))
    ax[1].axhline(1e-5, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)), label=T('許容 opp(1e-5)', 'tolerance opp (1e-5)'))
    F.note(ax[1], 590, 3.2e-10, T('最大の比 40 / 72 ビン = %.2f\n(判定 ≥ 0.8 × (72/40)² = %.2f)'
                                  % (worst['fol'] / worst['fol72'], 0.8 * 3.24),
                                  'ratio of the maxima 40 / 72 bins = %.2f\n(check: ≥ 0.8 × (72/40)² = %.2f)'
                                  % (worst['fol'] / worst['fol72'], 0.8 * 3.24)), ha='right', va='bottom')
    ax[1].set_ylim(1e-10, 1e-3)
    ax[1].set_ylabel(T('相対差', 'relative difference'))
    ax[1].set_title(T('(b) 作用量の流束の保存からの相対差', '(b) relative difference from action-flux conservation'))
    ax[1].legend(loc='upper left', ncol=2)

    # (c) 流れの流速と (d) σ/ω
    for tag, col, rng, name in (('opp', S[0], OPP, 'opp'), ('fol', S[1], FOL, 'fol')):
        a = fields(tag)
        ax[2].plot(XC, a['u'][J], color=col, lw=1.2, label=name)
        prof = [solve(omega(tag), a['h'][J, i], a['u'][J, i]) for i in range(NX)]
        so = np.array([p[1] / omega(tag) if p is not None else np.nan for p in prof])
        ax[3].plot(XC, so, color=col, lw=1.2, label=name)
    ax[2].axhline(0.0, color=F.TEXT2, lw=0.6)
    ax[2].set_ylabel(T('流速 U (m/s、東向きが正)', 'velocity U (m/s, eastward positive)'))
    ax[2].set_title(T('(c) 流れの流速(計算)', '(c) velocity of the current (model)'))
    F.note(ax[2], 14, 0.1, T('fol: 湧き出しのセルの u は面の平均で半分', 'fol: u of the source cell is half (face mean)'),
           ha='left', va='bottom')
    ax[2].legend(loc='lower left')
    ax[3].axhline(1.0, color=F.THEORY, lw=0.8, ls=(0, (4, 2)), label=T('流れなし(σ = ω)', 'no current (σ = ω)'))
    ax[3].set_ylabel('σ / ω')
    ax[3].set_title(T('(d) 固有角周波数の比(独立に解いた分散関係)', '(d) intrinsic frequency ratio (independent solution)'))
    ax[3].legend(loc='center left')

    # (e) 非定常の解と準定常の解 (f) 累積の台帳
    a = np.array(read_bil(res('opp_u'), 'Wh'))
    b = np.array(read_bil(res('opp'), 'Wh'))
    rel = np.where(b > 0, np.abs(a - b) / np.where(b > 0, b, 1.0), np.nan)
    ax[4].semilogy(XC, np.maximum(np.nanmax(rel, axis=0), 1e-12), color=S[3], lw=1.0,
                   label=T('opp_u(非定常、全行の最大)', 'opp_u (unsteady, max over rows)'))
    F.band(ax[4], 1e-12, 1e-6, label=T('許容 1e-6', 'tolerance 1e-6'))
    ax[4].set_ylim(1e-12, 1e-4)
    ax[4].set_xlabel('x (m)')
    ax[4].set_ylabel(T('波高の相対差', 'relative difference of H'))
    ax[4].set_title(T('(e) 40 分後の非定常の解と準定常の解(opp)', '(e) unsteady run after 40 min vs quasi-steady (opp)'))
    ax[4].legend(loc='upper left')
    rows = read_csv(os.path.join(res('opp_u'), 'wavefield.csv'))
    t = np.array([float(r['t_s']) for r in rows]) / 60.0
    im = np.array([abs(float(r['imbalance_J'])) / float(r['in_J']) for r in rows])
    ax[5].semilogy(t, np.maximum(im, 1e-19), color=S[3], lw=1.0, marker='o', ms=2.5,
                   label=T('opp_u の累積の台帳', 'cumulative ledger of opp_u'))
    F.band(ax[5], 1e-19, 1e-9, label=T('許容 1e-9', 'tolerance 1e-9'))
    ax[5].set_ylim(1e-19, 1e-7)
    ax[5].set_xlabel(T('時刻 (分)', 'time (min)'))
    ax[5].set_ylabel(T('|残差| / 流入(作用量 × ω)', '|imbalance| / inflow (action × ω)'))
    ax[5].set_title(T('(f) 流れの立ち上がりの間の台帳(opp_u)', '(f) ledger while the current spins up (opp_u)'))
    ax[5].legend(loc='upper left')
    for i in range(4):
        ax[i].set_xlabel('x (m)')
    for x in ax:
        F.grid(x)
    fig.tight_layout()
    F.save(fig, 'result_flux.webp')


def result_block():
    fig, ax = F.figure(2, 2, height=6.6)
    ax = ax.ravel()
    om = omega('base')
    a = fields('base')
    nc = fields('nocur')
    ep, prof = flux_theory(a, om, 0, 1, e0=energy(H0, 1))
    ib = next(i for i in range(NX) if prof[i] is None)
    wb = np.array(read_bil(res('base'), 'Wb'))[J]
    i1 = max(i for i in range(ib) if wb[i] <= 1e-6 * wb.max())
    xb = XC[ib]
    # (a) 波高
    ax[0].plot(XC, a['Wh'][J], color=S[0], lw=1.5, label=T('基本(流れの作用あり)', 'base (current effect on)'))
    ax[0].plot(XC, nc['Wh'][J], color=S[1], lw=1.5, label=T('nocur(流れの作用なし)', 'nocur (current effect off)'))
    ax[0].plot(XC[:ib], height(ep[:ib], 1), color=F.THEORY, lw=0.8,
               label=T('理論: 作用量の流束の保存(散逸なし)', 'theory: action-flux conservation (no dissipation)'))
    ax[0].fill_between([XC[ib + 1] - DX / 2, NX * DX], 0, 0.06 * H0, color=F.BAND, lw=0, zorder=0,
                       label=T('許容: 阻止の先 $\\leq 0.06\\,H_{m0}$', 'tolerance: $\\leq 0.06\\,H_{m0}$ beyond blocking'))
    ax[0].axvline(xb, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)))
    ax[0].axvline(XC[i1 + 1], color=F.TEXT2, lw=0.8, ls=(0, (1, 2)))
    F.note(ax[0], xb + 4, 0.113, T('阻止の点\nセル %d' % (ib + 1), 'blocking\ncell %d' % (ib + 1)), ha='left', va='top')
    F.note(ax[0], XC[i1 + 1] + 4, 0.02, T('砕波の始まり\nセル %d' % (i1 + 2), 'breaking\nstarts, cell %d' % (i1 + 2)),
           ha='left', va='bottom')
    xp = XC[110]
    ax[0].plot([xp, xp], [nc['Wh'][J, 110], a['Wh'][J, 110]], color=F.TEXT2, lw=0.8, marker='_', ms=8)
    F.note(ax[0], xp + 5, 0.03, T('nocur の判定\nx = %.1f m' % xp, 'nocur check\nx = %.1f m' % xp), ha='left',
           va='bottom')
    rest = a['Wh'][J, ib + 1:].max()
    F.note(ax[0], 598, 0.006, T('阻止の先の最大 %.4f m(許容 %.3f m)' % (rest, 0.06 * H0),
                                'max beyond blocking %.4f m (tol. %.3f m)' % (rest, 0.06 * H0)), ha='right',
           va='bottom', bbox=dict(fc='white', ec='none', pad=0.5, alpha=0.85), zorder=10)
    ax[0].set_ylim(0, 0.12)
    ax[0].set_ylabel(T('有義波高 $H_{m0}$ (m)', 'significant wave height $H_{m0}$ (m)'))
    ax[0].set_title(T('(a) 逆流の上の不規則波(T = 1.5 s)', '(a) random waves on the opposing current (T = 1.5 s)'))
    ax[0].legend(loc='upper left', fontsize=7.5)

    # (b) 固有の群速度と逆流の速さ
    cg = np.array([p[2] if p is not None else np.nan for p in prof])
    ax[1].plot(XC, -a['u'][J], color=S[0], lw=1.4, label=T('逆流の速さ −U(計算)', 'opposing speed −U (model)'))
    ax[1].plot(XC, cg, color=F.THEORY, lw=0.9, label=T('固有の群速度 $c_g$(独立に解いた分散関係)',
                                                        'intrinsic group velocity $c_g$ (independent solution)'))
    ub = G / (4.0 * om)
    ax[1].axhline(ub, color=F.THEORY, lw=0.8, ls=(0, (1, 2)),
                  label=T('深水の阻止の流速 g/(4ω) = %.3f m/s' % ub, 'deep-water blocking speed g/(4ω) = %.3f m/s' % ub))
    ax[1].axvline(xb, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)))
    ax[1].set_ylim(0.3, 1.25)
    ax[1].set_ylabel(T('速さ (m/s)', 'speed (m/s)'))
    ax[1].set_title(T('(b) 阻止: $c_g + U \\leq 0$ または根なし', '(b) blocking: $c_g + U \\leq 0$ or no root'))
    ax[1].legend(loc='upper left', fontsize=7.5)

    # (c) 作用量の流束の保存からの相対差
    e = energy(a['Wh'][J], 1)
    err = np.abs(e - ep) / ep
    ax[2].axvspan(0, XC[i1] + DX / 2, color=F.WINDOW, lw=0, zorder=0,
                  label=T('判定の区間(砕波の手前、セル 1〜%d)' % (i1 + 1), 'checked range (upstream of breaking, cells 1-%d)'
                          % (i1 + 1)))
    ax[2].fill_between([0, XC[i1] + DX / 2], 1e-6, 3e-3, color=F.BAND, lw=0, zorder=0.5,
                       label=T('許容 3e-3', 'tolerance 3e-3'))
    ax[2].semilogy(XC[:ib], np.maximum(err[:ib], 1e-6), color=S[0], lw=1.2, label=T('基本', 'base'))
    ax[2].axvline(xb, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)))
    ax[2].set_ylim(1e-6, 10.0)
    ax[2].set_xlim(ax[0].get_xlim())
    ax[2].set_xlabel('x (m)')
    ax[2].set_ylabel(T('相対差', 'relative difference'))
    ax[2].set_title(T('(c) 作用量の流束の保存からの相対差', '(c) deviation from action-flux conservation'))
    ax[2].legend(loc='upper left', fontsize=7.5)

    # (d) 台帳(作用量 × ω)
    led = read_csv(os.path.join(res('base'), 'wavefield.csv'))[-1]
    vin, vout, vbr, vbl = (float(led[k]) for k in ('in_W', 'out_W', 'breaking_W', 'blocked_W'))
    imb = float(led['imbalance_W'])
    ax[3].barh([1], [vin], color=S[0], height=0.5, label=T('流入 %.2f W' % vin, 'in %.2f W' % vin))
    left = 0.0
    for v, col, name in ((vout, S[1], T('流出', 'out')), (vbr, S[2], T('砕波', 'breaking')),
                         (vbl, S[3], T('阻止', 'blocked'))):
        ax[3].barh([0], [v], left=left, color=col, height=0.5, label='%s %.2f W' % (name, v))
        left += v
    ax[3].set_yticks([0, 1])
    ax[3].set_yticklabels([T('出・除去', 'out and removed'), T('入', 'in')])
    ax[3].set_ylim(-0.6, 2.4)
    ax[3].set_xlabel(T('最終の更新の台帳 (W)', 'ledger of the last update (W)'))
    ax[3].set_title(T('(d) 台帳(作用量 × ω):残差は流入の %.1e' % (abs(imb) / vin),
                      '(d) ledger (action × ω): imbalance %.1e of the inflow' % (abs(imb) / vin)))
    ax[3].legend(loc='upper center', ncol=2, fontsize=7.5)
    for i in (0, 1):
        ax[i].set_xlabel('x (m)')
    for x in ax[:3]:
        F.grid(x)
    F.grid(ax[3], axis='x')
    fig.tight_layout()
    F.save(fig, 'result_block.webp')


def result_river():
    hm0 = param_value(par('river'), 'wf_hm0')
    om = omega('river')
    r = fields('river', RNX, RNY)
    n = fields('river_nocur', RNX, RNY)
    land = r['Z'] > 0.0
    fig = F.plt.figure(figsize=(11.0, 7.0))
    gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 0.04], height_ratios=[1.15, 1.0], hspace=0.38, wspace=0.12)
    gb = gs[1, :].subgridspec(1, 2, wspace=0.22)
    ext = [0, RNX * RDX, 0, RNY * RDX]
    y0c, y1c = (RNY - CH.stop) * RDX, (RNY - CH.start) * RDX
    vmax = 0.4
    for k, (dat, title) in enumerate(((r, T('(a) 流れの作用あり(river)', '(a) current effect on (river)')),
                                      (n, T('(b) 流れの作用なし(river_nocur)', '(b) current effect off (river_nocur)')))):
        ax = fig.add_subplot(gs[0, k])
        ax.set_facecolor(F.GROUND)
        im = ax.imshow(np.ma.masked_where(land, dat['Wh']), extent=ext, origin='upper', cmap='viridis', vmin=0.0,
                       vmax=vmax, interpolation='nearest')
        for x0, w in ((20.0, 60.0), (100.0, 100.0)):
            F.rect(ax, x0, y0c, w, y1c - y0c, 'none', ec='white', lw=0.9, zorder=4)
        F.label(ax, 50, y1c + 8, T('河道 x = 20〜80 m', 'channel x = 20-80 m'), ha='center', va='bottom', fontsize=7)
        F.label(ax, 150, y0c - 8, T('噴流の上 x = 100〜200 m', 'on the jet x = 100-200 m'), ha='center', va='top',
                fontsize=7)
        F.label(ax, 50, 160, T('陸', 'land'), ha='center', va='center', fontsize=7)
        ax.set_title(title)
        ax.set_xlabel('x (m)')
        ax.set_ylabel('y (m)') if k == 0 else ax.set_yticklabels([])
    cb = fig.colorbar(im, cax=fig.add_subplot(gs[0, 2]))
    cb.set_label(T('有義波高 $H_{m0}$ (m)', 'significant wave height $H_{m0}$ (m)'))

    # (c) 河道の行の波高
    c = fig.add_subplot(gb[0])
    wet = ~land[CH].any(axis=0)
    hr = np.where(wet, r['Wh'][CH].mean(axis=0), np.nan)
    hn = np.where(wet, n['Wh'][CH].mean(axis=0), np.nan)
    c.axvspan(100, 200, color=F.WINDOW, lw=0, zorder=0, label=T('噴流の上 x = 100〜200 m', 'on the jet x = 100-200 m'))
    c.fill_between([20, 80], 0, 0.02 * hm0, color=F.BAND, lw=0, zorder=0.5,
                   label=T('許容: 作用ありの河道 $\\leq 0.02\\,H_{m0}$', 'tolerance: on, channel $\\leq 0.02\\,H_{m0}$'))
    c.plot([20, 80], [0.2 * hm0] * 2, color=F.TEXT2, lw=0.9, ls=(0, (4, 2)),
           label=T('判定: 作用なしの河道 $\\geq 0.2\\,H_{m0}$', 'check: off, channel $\\geq 0.2\\,H_{m0}$'))
    c.plot(RX, hr, color=S[0], lw=1.4, label=T('作用あり', 'effect on'))
    c.plot(RX, hn, color=S[1], lw=1.4, label=T('作用なし', 'effect off'))
    inch = np.array([20.0 <= x <= 80.0 for x in RX])
    injet = np.array([100.0 <= x <= 200.0 for x in RX])
    mr, mn = np.mean(r['Wh'][CH][:, inch]), np.mean(n['Wh'][CH][:, inch])
    F.note(c, 4, 0.14, T('河道 20〜80 m の平均\n作用あり %.4f m\n作用なし %.4f m' % (mr, mn),
                         'channel mean, 20-80 m\non %.4f m\noff %.4f m' % (mr, mn)), ha='left', va='bottom')
    F.note(c, 150, 0.02, T('噴流の上の最大:\n作用あり %.3f m、なし %.3f m' % (r['Wh'][CH][:, injet].max(),
                                                                 n['Wh'][CH][:, injet].max()),
                           'max on the jet:\non %.3f m, off %.3f m' % (r['Wh'][CH][:, injet].max(),
                                                                     n['Wh'][CH][:, injet].max())),
           ha='center', va='bottom')
    c.set_xlim(0, RNX * RDX)
    c.set_ylim(0, 0.45)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('波高 (m、河道の 4 行の平均)', 'wave height (m, mean of the 4 channel rows)'))
    c.set_title(T('(c) 河道と噴流の上の波高', '(c) wave height along the channel and the jet'))
    c.legend(loc='upper left', fontsize=7.5, ncol=2)

    # (d) 河道の流速と阻止の流速
    d = fig.add_subplot(gb[1])
    ur = np.where(wet, r['u'][CH].mean(axis=0), np.nan)
    hh = np.where(wet, r['h'][CH].mean(axis=0), np.nan)
    ub = np.array([u_block(om, h) if np.isfinite(h) and h > 0.05 else np.nan for h in hh])
    d.plot(RX, ur, color=S[0], lw=1.4, label=T('河道の流速 u(計算、両構成で同じ)', 'channel velocity u (model, same in '
                                               'both runs)'))
    d.plot(RX, ub, color=F.THEORY, lw=0.9, label=T('阻止の流速(T = 2.5 s、その場の水深)', 'blocking speed (T = 2.5 s, '
                                                    'local depth)'))
    d.set_xlim(0, RNX * RDX)
    d.set_ylim(0, 1.3)
    d.set_xlabel('x (m)')
    d.set_ylabel(T('速さ (m/s)', 'speed (m/s)'))
    d.set_title(T('(d) 噴流の速さと阻止の流速(西へ進む波)', '(d) jet speed and blocking speed (westward waves)'))
    d.legend(loc='lower left', fontsize=7.5)
    for x in (c, d):
        F.grid(x)
    F.save(fig, 'result_river.webp')


def main():
    setup()
    need = ('result', 'result_opp', 'result_fol', 'result_fol72', 'result_opp_u', 'result_nocur', 'result_river',
            'result_river_nocur')
    if all(os.path.isdir(path(d)) for d in need):
        result_flux()
        result_block()
        result_river()
    else:
        print('result*/ がないので結果図は描きません(先に ./Run.sh)' if not F.EN else
              'result*/ not found: run ./Run.sh first to draw the result figures')


if __name__ == '__main__':
    main()
