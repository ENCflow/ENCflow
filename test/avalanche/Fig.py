#!/usr/bin/env python3
"""test/avalanche の図: 流れ型雪崩(等価流体 Voellmy + 速度比例連行)の連行・停止と、一様な斜面の一斉発生。

  python3 Fig.py        → figs/setup.webp(配置)・figs/avalanche.webp(構成 1)・figs/sheet.webp(構成 2〜5)
  python3 Fig.py en     → en/figs/ に英語ラベル版

./Run.sh の後に回す。構成 1 は save/state.dat と dbinit.txt、構成 2〜5 は result_sh*/u0001.bil と
save_sh*/state.dat を読む。常微分方程式の解は Check_sheet.py と同じ式・定数で解く(Check_sheet.py は import すると
判定を回して終わるので、ここに同じものを書く)。
"""
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

SNOW = '#e3ecf5'                         # 走路の雪(配置図)
SLAB = '#8db8e3'                         # 動き出す雪

# 構成 1(param.txt・make_init.py・Check_avalanche.py と同じ)
NX, NY, DX = 60, 20, 1.0
ST, XB = 0.4, 30.0
SD0, PORO, D0 = 0.5, 0.1, 0.5
REL_I, REL_J = (3, 10), (8, 13)
MIN_ENT, FRAC_GROW, FRAC_STOP = 0.05, 0.2, 0.3
TOL_SUM, TOL_SD = 1.0e-9, 1.0e-10

# 構成 2〜5(param_sh*.txt・make_init.py sheet・Check_sheet.py と同じ)
NX2, NY2, DX2 = 300, 20, 2.0
S, D, LAYER = 0.5, 0.5, 3.0
G, MU, XI = 9.8, 0.2, 1500.0
DELTE, ER, HENT = 0.02, 0.02, 0.6
TEND, IC, JC, TOL_ODE = 8.0, 150, 10, 0.01
SHEETS = (('sh0', T('2 速度比例・運動量なし', '2 velocity-prop., no momentum'), 4, False),
          ('shm', T('3 速度比例・運動量あり', '3 velocity-prop., momentum'), 4, True),
          ('shh', T('4 Hungr の則・運動量あり', '4 Hungr law, momentum'), 5, True),
          ('sht', T('5 流動深の下限(連行なし)', '5 minimum depth (no entrainment)'), 0, True))
LS = ('-', (0, (5, 2)), (0, (1.5, 1.5)), (0, (6, 2, 1.5, 2)))


def read_rec(f):
    n = struct.unpack('<i', f.read(4))[0]
    p = f.read(n)
    f.read(4)
    return p


def read_rle(f, ntot):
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


def load_state(savedir, nx, ny):
    """state.dat の配列(行 0 が j = 1)。"""
    with open(os.path.join(HERE, savedir, 'state.dat'), 'rb') as f:
        return {k: read_rle(f, nx * ny).reshape(ny, nx) for k in ('h', 'z', 'hrs', 'hg', 'sd', 'hs')}


def ode(law, mom, dt=1.0e-4):
    """Check_sheet.py の常微分方程式(時刻の列 t と u・h_t・x を返す)。"""
    c2 = 1.0 / (1.0 + S * S)
    u, h, x, ent = 0.0, D, 0.0, 0.0
    ts, us, hs, xs = [0.0], [u], [h], [x]
    n = int(round(TEND / dt))
    for k in range(n):
        e = 0.0
        if ent < LAYER:
            e = DELTE * u if law == 4 else (ER * h * u if law == 5 else 0.0)
        a = G * c2 * (S - MU) - G * u * u / (XI * h * c2) - (u * e / h if mom else 0.0)
        x += u * dt
        u += a * dt
        h += e * dt
        ent += e * dt
        if (k + 1) % 100 == 0:
            ts.append((k + 1) * dt)
            us.append(u)
            hs.append(h)
            xs.append(x)
    return np.array(ts), np.array(us), np.array(hs), np.array(xs)


def setup():
    fig = F.plt.figure(figsize=(11.0, 6.6))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.0], height_ratios=[1.0, 0.9], hspace=0.55, wspace=0.18)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])

    # (a) 構成 1 の平面
    F.rect(a, 0, 0, XB, NY * DX, SNOW)
    F.rect(a, XB, 0, NX * DX - XB, NY * DX, SNOW)
    x0, x1 = (REL_I[0] - 1) * DX, REL_I[1] * DX
    y0, y1 = NY * DX - REL_J[1] * DX, NY * DX - (REL_J[0] - 1) * DX
    F.rect(a, x0, y0, x1 - x0, y1 - y0, SLAB, ec=F.FLOW, lw=0.8, zorder=2)
    a.plot([XB, XB], [0, NY * DX], color=F.TEXT2, lw=0.9, ls=(0, (3, 2)))
    a.plot([0, NX * DX, NX * DX, 0, 0], [0, 0, NY * DX, NY * DX, 0], color=F.WALL, lw=2.0)
    F.label(a, (x0 + x1) / 2, y1 + 0.6, T('発生区(D = 0.5 m)', 'release area (D = 0.5 m)'), ha='center', va='bottom')
    F.arrow(a, (x1 + 0.6, (y0 + y1) / 2), (x1 + 8.0, (y0 + y1) / 2), color=F.FLOW)
    F.label(a, 15.0, 2.2, T('斜面 tanθ = 0.4', 'slope tanθ = 0.4'), ha='center', va='center')
    F.label(a, 45.0, 2.2, T('平坦', 'flat'), ha='center', va='center')
    F.label(a, XB, NY * DX + 0.6, T('遷緩点 x = 30 m', 'slope break x = 30 m'), ha='center', va='bottom')
    F.label(a, 45.0, 13.0, T('走路の雪 sd₀ = 0.5 m(全域)', 'snow cover sd₀ = 0.5 m (everywhere)'),
            ha='center', va='center')
    F.dim(a, (0, -2.2), (NX * DX, -2.2), '60 m')
    F.dim(a, (NX * DX + 2.0, 0), (NX * DX + 2.0, NY * DX), '20 m', offset=(0.4, 0), ha='left')
    a.set_xlim(-1, NX * DX + 7)
    a.set_ylim(-4.5, NY * DX + 3.2)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 構成 1 の平面(Δx = 1 m、四辺は壁)', '(a) Plan of run 1 (Δx = 1 m, walls on all sides)'))

    # (b) 構成 1 の縦断(中央の行)
    xs = np.linspace(0, NX * DX, 601)
    zs = np.where(xs < XB, ST * (XB - xs), 0.0)
    b.fill_between(xs, -1.2, zs - SD0, color=F.GROUND, lw=0)
    b.plot(xs, zs - SD0, color=F.GROUND_LINE, lw=0.9)
    b.fill_between(xs, zs - SD0, zs, color=SNOW, lw=0)
    rel = (xs >= x0) & (xs <= x1)
    b.fill_between(xs[rel], zs[rel] - D0, zs[rel], color=SLAB, lw=0)
    b.plot(xs, zs, color=F.TEXT2, lw=0.7)
    b.axvline(XB, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    F.label(b, 6.0, ST * (XB - 6.0) + 1.0, T('発生区: t = 1 s に流動化\n(破断深 D = sd₀ = 0.5 m)',
                                             'release: fluidized at t = 1 s\n(depth D = sd₀ = 0.5 m)'),
            ha='left', va='bottom')
    F.label(b, 33.0, 7.0, T('走路の雪 0.5 m\n(連行できる層 = 土層厚 sd)',
                            'snow cover 0.5 m\n(entrainable layer = soil depth sd)'),
            ha='left', va='bottom')
    F.label(b, 45.0, 1.4, T('平坦部で停止・堆積', 'stops and deposits on the flat'), ha='center', va='bottom')
    b.set_xlim(0, NX * DX)
    b.set_ylim(-1.2, 15.5)
    b.set_aspect(2.0)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 z (m)(z − sd = 地山)', 'elevation z (m) (z − sd = ground)'))
    b.set_title(T('(b) 構成 1 の縦断(縦は 2 倍に引き伸ばしてある)', '(b) Long section of run 1 (vertical × 2)'))
    F.grid(b)

    # (c) 構成 2〜5 の平面
    L2, W2 = NX2 * DX2, NY2 * DX2
    F.rect(c, 0, 0, L2, W2, SLAB)
    c.plot([0, L2, L2, 0, 0], [0, 0, W2, W2, 0], color=F.WALL, lw=2.0)
    xc, yc = (IC - 0.5) * DX2, (NY2 - JC + 0.5) * DX2
    F.probe(c, xc, yc, T('中央のセル (150, 10)', 'centre cell (150, 10)'))
    c.plot([198.0, 400.0, 400.0, 198.0, 198.0], [0, 0, W2, W2, 0], color=F.TEXT, lw=0.9, ls=(0, (3, 2)), zorder=3)
    F.note(c, 299.0, -16.0, T('構成 5 の連行なしの判定: i = 100〜200 の全行', 'run 5 no-entrainment check: i = 100–200, all rows'),
           ha='center', va='top', fontsize=7.5)
    F.arrow(c, (40.0, W2 / 2), (110.0, W2 / 2), color=F.FLOW)
    F.label(c, 75.0, W2 + 6.0, T('下り(勾配 S = 0.5)', 'downslope (S = 0.5)'), ha='center', va='bottom')
    F.dim(c, (0, -40.0), (L2, -40.0), '600 m')
    F.dim(c, (L2 + 10.0, 0), (L2 + 10.0, W2), '40 m', offset=(4.0, 0), ha='left')
    c.set_xlim(-10, L2 + 60)
    c.set_ylim(-52, W2 + 30)
    c.set_aspect(2.0)
    c.axis('off')
    c.set_title(T('(c) 構成 2〜5 の平面(Δx = 2 m、四辺は壁。縦は 2 倍)', '(c) Plan of runs 2–5 (Δx = 2 m, walls; vertical × 2)'))

    # (d) 構成 2〜5 の断面(中央付近を拡大)
    xs = np.linspace(-12, 12, 2)
    zb = -S * xs
    d.fill_between(xs, zb - 1.5, zb, color=F.GROUND, lw=0)
    d.plot(xs, zb, color=F.GROUND_LINE, lw=0.9)
    d.fill_between(xs, zb, zb + LAYER, color=SNOW, lw=0)
    d.fill_between(xs, zb + LAYER, zb + LAYER + D, color=SLAB, lw=0)
    d.plot(xs, zb + LAYER, color=F.TEXT2, lw=0.6, ls=(0, (3, 2)))
    F.dim(d, (8.5, -S * 8.5), (8.5, -S * 8.5 + LAYER), T('連行できる雪 3 m', 'entrainable snow 3 m'),
          offset=(0.5, 0), ha='left')
    F.dim(d, (-9.0, S * 9.0 + LAYER), (-9.0, S * 9.0 + LAYER + D), T('D = 0.5 m(t = 0 に動き出す)',
                                                                    'D = 0.5 m (released at t = 0)'),
          offset=(0.5, 1.4), ha='left')
    ang = math.atan(S)
    p = (-2.5, S * 2.5 + LAYER + D + 0.9)
    F.arrow(d, p, (p[0] + 4.0 * math.cos(ang), p[1] - 4.0 * math.sin(ang)), color=F.FLOW)
    F.label(d, p[0] + 2.2, p[1] + 0.4, 'u', ha='center', va='bottom')
    F.note(d, -11.5, -9.2,
           T('流れに沿う変化がないので、中央の u と流動深 h_t = h + hs は\n時間だけの常微分方程式に従う(Voellmy μ = 0.2、ξ = 1500 m/s²)',
             'with no change along the flow, u and the flow depth h_t = h + hs at the centre\nfollow an ordinary differential equation in time (Voellmy μ = 0.2, ξ = 1500 m/s²)'),
           ha='left', va='top', fontsize=7.5)
    d.set_xlim(-12, 12)
    d.set_ylim(-10.8, 10.5)
    d.set_aspect('equal')
    d.axis('off')
    d.set_title(T('(d) 構成 2〜5 の断面(中央付近)', '(d) Section of runs 2–5 (near the centre)'))
    F.save(fig, 'setup.webp')


def avalanche():
    st = load_state('save', NX, NY)
    x = (np.arange(NX) + 0.5) * DX
    z0 = np.tile(np.where(x < XB, ST * (XB - x), 0.0), (NY, 1))
    dz = st['z'] - z0
    rel = np.zeros((NY, NX), bool)
    rel[REL_J[0] - 1:REL_J[1], REL_I[0] - 1:REL_I[1]] = True
    ent = np.where(rel, np.nan, SD0 - st['sd'])
    ext = (0, NX * DX, 0, NY * DX)
    x0, x1 = (REL_I[0] - 1) * DX, REL_I[1] * DX
    y0, y1 = NY * DX - REL_J[1] * DX, NY * DX - (REL_J[0] - 1) * DX

    fig = F.plt.figure(figsize=(11.0, 6.6))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.0], hspace=0.45, wspace=0.28)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])

    # (a) 連行された雪の厚さ(発生区の外)
    im = a.imshow(np.where(ent > 1e-4, ent, np.nan), origin='lower', extent=ext, cmap='Blues', vmin=0, vmax=SD0,
                  interpolation='nearest')
    F.rect(a, x0, y0, x1 - x0, y1 - y0, 'none', ec=F.TEXT2, lw=0.9, zorder=3, hatch='///')
    F.note(a, (x0 + x1) / 2, y1 + 0.4, T('発生区', 'release'), ha='center', va='bottom')
    a.axvline(XB, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    cb = fig.colorbar(im, ax=a, fraction=0.03, pad=0.02)
    cb.set_label(T('sd₀ − sd (m)', 'sd₀ − sd (m)'))
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 連行された雪の厚さ(発生区の外)', '(a) Entrained snow, outside the release area'))

    # (b) 雪面の変化
    im = b.imshow(dz, origin='lower', extent=ext, cmap='RdBu_r', vmin=-0.6, vmax=0.6, interpolation='nearest')
    b.axvline(XB, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    cb = fig.colorbar(im, ax=b, fraction=0.03, pad=0.02)
    cb.set_label('z − z₀ (m)')
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    b.set_title(T('(b) 雪面の変化(青: 削られた、赤: 堆積)', '(b) Change of the snow surface'))

    # (c) 縦断(全行平均)
    c.axhline(0.0, color=F.TEXT2, lw=0.6)
    c.plot(x, dz.mean(axis=0), color=F.SERIES[0], lw=1.6, label=T('z − z₀(雪面の変化)', 'z − z₀ (snow surface)'))
    c.plot(x, (st['sd'] - SD0).mean(axis=0), color=F.SERIES[1], lw=1.2, ls=(0, (4, 2)),
           label=T('sd − sd₀(連行できる層の変化)', 'sd − sd₀ (entrainable layer)'))
    c.axvline(XB, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    F.note(c, XB + 0.6, 0.36, T('遷緩点', 'slope break'), ha='left', va='center')
    F.note(c, 2.0, 0.28, T('2 本が重なる = 共動更新(判定 2)', 'the two lines coincide = co-update (check 2)'),
           ha='left', va='center')
    c.set_xlim(0, NX * DX)
    c.set_ylim(-0.4, 0.4)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('全行平均 (m)', 'mean over all rows (m)'))
    c.set_title(T('(c) 縦断(全行平均)', '(c) Long profile (mean over all rows)'))
    c.legend(loc='lower left')
    F.grid(c)

    # (d) 固体の台帳と判定 (3)〜(5)
    released = (1.0 - PORO) * D0 * (REL_I[1] - REL_I[0] + 1) * (REL_J[1] - REL_J[0] + 1)
    sdout = np.where(rel, SD0, st['sd'])
    # Check_avalanche.py と同じ順の逐次の和(丸めの桁まで同じ値にする)
    entrained = (1.0 - PORO) * sum(v for v in (SD0 - sdout).ravel().tolist() if v > 0.0)
    remain = sum(st['hs'].ravel().tolist())
    solids = remain + (1.0 - PORO) * sum(dz.ravel().tolist())
    ident = np.abs((st['sd'] - SD0) - dz).max()
    path = (~rel) & (np.tile(x, (NY, 1)) < XB)
    pmin = (st['sd'] - SD0)[path].min()
    names = [T('放出した固体', 'released solids'), T('連行した固体', 'entrained solids'),
             T('流れに残る固体 Σhs', 'solids still flowing Σhs')]
    vals = [released, entrained, remain]
    yy = np.arange(3)[::-1] + 1.2
    d.barh(yy, vals, color=[F.SERIES[0], F.SERIES[1], F.SERIES[2]], height=0.55)
    d.plot([FRAC_GROW * released] * 2, [yy[1] - 0.38, yy[1] + 0.38], color=F.THEORY, lw=1.2)
    F.note(d, FRAC_GROW * released + 0.8, yy[1] + 0.42, T('判定 4 の下限 0.2 × 放出', 'check 4 minimum 0.2 × released'),
           ha='left', va='bottom', fontsize=7.5)
    d.plot([FRAC_STOP * (released + entrained)] * 2, [yy[2] - 0.38, yy[2] + 0.38], color=F.THEORY, lw=1.2)
    F.note(d, FRAC_STOP * (released + entrained) + 0.8, yy[2] + 0.42,
           T('判定 5 の上限 0.3 × (放出 + 連行)', 'check 5 maximum 0.3 × (released + entrained)'),
           ha='left', va='bottom', fontsize=7.5)
    for y, v in zip(yy, vals):
        F.note(d, v + 0.8, y - 0.1, '%.1f' % v, ha='left', va='center', color=F.TEXT, fontsize=8)
    F.note(d, 0.8, 0.62,
           T('連行 / 放出 = %.2f\n(1) 台帳 %.1e(許容 1e-9)\n(2) 共動更新 %.1e m(許容 1e-10)\n'
             '(3) 走路の min(sd − sd₀) = %.3f m(要 < −0.05)' % (entrained / released, abs(solids), ident, pmin),
             'entrained / released = %.2f\n(1) ledger %.1e (tol. 1e-9)\n(2) co-update %.1e m (tol. 1e-10)\n'
             '(3) path min(sd − sd₀) = %.3f m (need < −0.05)' % (entrained / released, abs(solids), ident, pmin)),
           ha='left', va='top', color=F.TEXT, fontsize=7.5)
    d.set_yticks(yy)
    d.set_yticklabels(names)
    d.set_xlim(0, 48)
    d.set_ylim(-0.45, 3.85)
    d.set_xlabel(T('固体の体積 (m³。セル面積 1 m² × 厚さ)', 'solid volume (m³; 1 m² cells × thickness)'))
    d.set_title(T('(d) 固体の台帳と判定(t = 60 s)', '(d) Solid ledger and checks (t = 60 s)'))
    F.grid(d, 'x')
    F.save(fig, 'avalanche.webp')


def sheet():
    fig, axs = F.figure(2, 2, width=11.0, height=7.6, gridspec_kw=dict(hspace=0.45, wspace=0.28))
    a, b, c, d = axs[0, 0], axs[0, 1], axs[1, 0], axs[1, 1]
    xc = (np.arange(NX2) + 0.5) * DX2
    devs = []
    for k, (tag, name, law, mom) in enumerate(SHEETS):
        ts, us, hs, xs = ode(law, mom)
        u = np.fromfile(os.path.join(HERE, 'result_' + tag, 'u0001.bil'), '<f4').reshape(NY2, NX2)
        st = load_state('save_' + tag, NX2, NY2)
        ht = st['h'][JC - 1, IC - 1] + st['hs'][JC - 1, IC - 1]
        uc = u[NY2 - JC, IC - 1]
        a.plot(ts, us, color=F.THEORY, lw=1.0, ls=LS[k])
        a.plot([TEND], [uc], ls='none', marker='o', ms=6, color=F.SERIES[k], mec='white', mew=0.6, label=name)
        b.plot(ts, hs, color=F.THEORY, lw=1.0, ls=LS[k])
        b.plot([TEND], [ht], ls='none', marker='o', ms=6, color=F.SERIES[k], mec='white', mew=0.6, label=name)
        devs.append((100 * (uc / us[-1] - 1), 100 * (ht / hs[-1] - 1)))
        if law == 5:
            growth = (math.log(ht / D) / ER, xs[-1])
        d.plot(xc, u[NY2 - JC] / us[-1], color=F.SERIES[k], lw=1.1, label=name)
    for ax, ttl, yl in ((a, T('(a) 中央の流速(線: 常微分方程式の解、点: 8 s の計算)',
                              '(a) Velocity at the centre (lines: ODE, dots: computed at 8 s)'), T('u (m/s)', 'u (m/s)')),
                        (b, T('(b) 中央の流動深(線: 解、点: 計算)', '(b) Flow depth at the centre (lines: ODE, dots: computed)'),
                         T('h_t = h + hs (m)', 'h_t = h + hs (m)'))):
        ax.set_xlim(0, TEND + 0.4)
        ax.set_xlabel(T('時刻 (s)', 'time (s)'))
        ax.set_ylabel(yl)
        ax.set_title(ttl)
        F.grid(ax)
    a.plot([], [], color=F.THEORY, lw=1.0, label=T('解(線の形が構成)', 'ODE (dash = run)'))
    a.legend(loc='upper left', fontsize=7.5)
    b.set_ylim(0.4, 1.9)

    # (c) 判定の値
    F.band(c, -100 * TOL_ODE, 100 * TOL_ODE, label=T('許容 ±1 %', 'tolerance ±1 %'))
    xx = np.arange(len(SHEETS))
    c.plot(xx - 0.12, [v[0] for v in devs], ls='none', marker='o', ms=6, color=F.SERIES[0], mec='white', mew=0.6,
           label=T('流速 u', 'velocity u'))
    c.plot(xx + 0.12, [v[1] for v in devs], ls='none', marker='s', ms=6, color=F.SERIES[1], mec='white', mew=0.6,
           label=T('流動深 h_t', 'flow depth h_t'))
    c.plot([2.36], [100 * (growth[0] / growth[1] - 1)], ls='none', marker='D', ms=6, color=F.SERIES[2],
           mec='white', mew=0.6, label=T('ln(h_t/D)/E_r と進んだ距離', 'ln(h_t/D)/E_r vs distance'))
    c.axhline(0.0, color=F.THEORY, lw=0.9)
    c.set_xticks(xx)
    c.set_xticklabels([T('構成 %d', 'run %d') % (k + 2) for k in xx])
    c.set_xlim(-0.5, len(SHEETS) - 0.5)
    c.set_ylim(-1.5, 1.5)
    c.set_ylabel(T('計算 / 解 − 1 (%)', 'computed / ODE − 1 (%)'))
    c.set_title(T('(c) 8 s の解からのずれ(判定 a・c)', '(c) Deviation from the ODE at 8 s (checks a, c)'))
    c.legend(loc='upper right', fontsize=7.5)
    F.grid(c, 'y')

    # (d) 中央の行の流速の分布
    F.band(d, 1 - TOL_ODE, 1 + TOL_ODE)
    d.axvline((IC - 0.5) * DX2, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    F.note(d, (IC - 0.5) * DX2 + 6, 1.07, T('中央のセル', 'centre cell'), ha='left', va='center')
    F.note(d, 110, 0.78, T('← 上流端の壁から層が離れる', '← the layer leaves the upstream wall'), ha='left', va='center')
    d.set_xlim(0, NX2 * DX2)
    d.set_ylim(0.5, 1.12)
    d.set_xlabel('x (m)')
    d.set_ylabel(T('u(中央の行)/ 解', 'u (centre row) / ODE'))
    d.set_title(T('(d) 8 s の流速の縦断(灰色: ±1 %)', '(d) Velocity along the centre row at 8 s (grey: ±1 %)'))
    d.legend(loc='lower right', fontsize=7.5)
    F.grid(d)
    F.save(fig, 'sheet.webp')


if __name__ == '__main__':
    setup()
    avalanche()
    sheet()
