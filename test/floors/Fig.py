#!/usr/bin/env python3
"""test/floors の図を描く。

  python3 Fig.py       # figs/ に日本語版を描く
  python3 Fig.py en    # en/figs/ に英語版を描く

- figs/setup.webp  : 配置図。(a) 1 枚の格子に並べた 3 つの階(地上 G・地下 1 階 B1・地下 2 階 B2)と階段 2 本、
                    構成 2 のカルバート・斜路・開度ルールの基準セル。(b) 構成 1 の j = 8 の縦断(床・入口の天端・
                    階段)。(c) 構成 2 の j = 3 の縦断(斜路・開度ルールの水位)。param.txt・param_gate.txt と
                    data_floors/ から描く
- figs/floors.webp : 構成 1 の結果(ユーザーガイドの「複数の階をつなぐ」も載せる)。(a) 1 枚の格子と t = 60 分の
                    水深。(b) 階ごとの水量(流量の台帳)と、解析解・常微分方程式。(c) 階段の目標流量 ÷ 同じ越流水深の
                    本間公式(C = 0.35)の流量(判定 1)。(d) 解析解・常微分方程式との相対差と許容の幅(判定 4・5)
- figs/gate.webp   : 構成 2 の結果。(a) 開度ルールの基準セルの水位と B1 の平均水位(判定 g1・g2)。(b) カルバートの
                    流量(判定 g3)

結果の図は ./Run.sh の後に描く(result/・result_gate/・result_gate_ref1/ を読む)。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402


def namelist(path):
    """param*.txt の「名前 = 値」を辞書にする(注釈を除く。配列の要素は名前に添字を含める)。"""
    vals = {}
    for line in open(os.path.join(HERE, path), encoding='utf-8'):
        line = line.split('!')[0].strip()
        m = re.match(r"(\w+(?:\([^)]*\))?)\s*=\s*(.+)$", line)
        if m:
            vals[m.group(1).replace(' ', '')] = m.group(2).strip().strip("'")
    return vals


def cell(v):
    return tuple(int(x) for x in v.split(','))


P = namelist('param.txt')
PG = namelist('param_gate.txt')
DATA = os.path.join(HERE, P['dir_data'])
NX, NY = int(P['nx']), int(P['ny'])
DX = float(P['lx']) / NX
MASK = np.loadtxt(os.path.join(DATA, P['fn_mask']))
Z = np.loadtxt(os.path.join(DATA, P['fn_z']))
ZR = np.loadtxt(os.path.join(DATA, PG['fn_z']))
HI = np.loadtxt(os.path.join(DATA, P['fn_hinit']))
G = 9.8
# 階のブロック(マスクの列の連なり)と床の標高
cols = np.nonzero(MASK.max(axis=0) > 0)[0]
BLOCKS = []
for c in cols:
    if BLOCKS and c == BLOCKS[-1][1] + 1:
        BLOCKS[-1][1] = c
    else:
        BLOCKS.append([c, c])
FLOOR = [float(Z[0, a]) for a, _ in BLOCKS]
AREA = [float(MASK[:, a:b + 1].sum()) * DX * DX for a, b in BLOCKS]
H0 = float(HI[HI > 0].mean())
# 階段(構成 1)
ST = []
for k in (1, 2):
    ST.append(dict(cin=cell(P[f'culv_in_cell(:,1,{k})']), cout=cell(P[f'culv_out_cell(:,1,{k})']),
                   b=float(P[f'culv_width({k})']), zin=float(P[f'culv_zin({k})']), zout=float(P[f'culv_zout({k})']),
                   cw=float(P.get(f'culv_cw({k})', 0.35))))
# 構成 2
GC_IN, GC_OUT = cell(PG['culv_in_cell(:,1,1)']), cell(PG['culv_out_cell(:,1,1)'])
GREF = cell(PG['culv_gate_cell(:,1)'])
GOPEN = float(PG['culv_gate_rule(:,1,1)'].split(',')[0])
GCLOSE = float(PG['culv_gate_rule(:,2,1)'].split(',')[0])
LX, LY = NX * DX, NY * DX
NAMES = [T('地上 G', 'ground G'), T('地下 1 階 B1', 'basement 1 B1'), T('地下 2 階 B2', 'basement 2 B2')]
SHORT = ['G', 'B1', 'B2']
OUTSIDE = '#efefef'


def cx(i):
    """セル i(1 始まり)の中心の x"""
    return (i - 0.5) * DX


def cy(j):
    """セル j(1 始まり。j = 1 が北の行)の中心の y"""
    return (NY - j + 0.5) * DX


def honma(c, b, h1):
    return c * b * math.sqrt(2 * G) * np.maximum(h1, 0.0) ** 1.5


def plan(ax, field=None, cmap=None, vmax=None, gate=True):
    """1 枚の格子の平面。field があれば水深を塗る"""
    ext = (0, LX, 0, LY)
    if field is None:
        for (a, b), fl in zip(BLOCKS, FLOOR):
            col = F.WATER if fl == FLOOR[0] else F.GROUND
            F.rect(ax, a * DX, 0, (b - a + 1) * DX, LY, col)
        im = None
    else:
        img = np.ma.masked_where(MASK == 0, field)
        cm = F.plt.get_cmap(cmap).copy()
        cm.set_bad(OUTSIDE)
        im = ax.imshow(img, cmap=cm, vmin=0, vmax=vmax, extent=ext, origin='upper', interpolation='nearest')
    for k in range(len(BLOCKS) - 1):
        x0, x1 = (BLOCKS[k][1] + 1) * DX, BLOCKS[k + 1][0] * DX
        F.rect(ax, x0, 0, x1 - x0, LY, OUTSIDE, ec=F.TEXT2, lw=0.0, hatch='////', zorder=2)
    for (a, b) in BLOCKS:
        F.cellgrid(ax, a * DX, (b + 1) * DX, 0, LY, DX, DX, color='white', lw=0.35)
        ax.plot([a * DX, (b + 1) * DX, (b + 1) * DX, a * DX, a * DX], [0, 0, LY, LY, 0], color=F.WALL, lw=1.6, zorder=6)
    for k, s in enumerate(ST):
        F.arrow(ax, (cx(s['cin'][0]), cy(s['cin'][1])), (cx(s['cout'][0]), cy(s['cout'][1])), color=F.FLOW, lw=1.8)
    if gate:
        ax.annotate('', xy=(cx(GC_OUT[0]), cy(GC_OUT[1])), xytext=(cx(GC_IN[0]), cy(GC_IN[1])),
                    arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=1.2, ls='--', shrinkA=0, shrinkB=0,
                                    mutation_scale=10), zorder=7)
        F.probe(ax, cx(GREF[0]), cy(GREF[1]))
    ax.set_xlim(-1, LX + 1)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    return im


# ---------------------------------------------------------------- 図 1 配置図
def section(ax, zrow, j, water, xmax):
    """j 行の縦断。マスクの外の列は斜線で塗る"""
    zmin = min(FLOOR) - 1.0
    for i in range(NX):
        x0 = i * DX
        if x0 >= xmax:
            break
        if MASK[j - 1, i] == 0:
            F.rect(ax, x0, zmin, DX, 2.2 - zmin, OUTSIDE, ec=F.TEXT2, lw=0.0, hatch='////', zorder=1)
        else:
            F.rect(ax, x0, zmin, DX, zrow[i] - zmin, F.GROUND, zorder=1)
            ax.plot([x0, x0 + DX], [zrow[i]] * 2, color=F.GROUND_LINE, lw=0.9, zorder=3)
            if water[i] > 0:
                F.rect(ax, x0, zrow[i], DX, water[i], F.WATER, zorder=2)
                ax.plot([x0, x0 + DX], [zrow[i] + water[i]] * 2, color=F.WATER_LINE, lw=1.2, zorder=4)
    ax.set_xlim(0, xmax)
    ax.set_ylim(zmin, 2.2)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))


def crest(ax, i, z, text, side='left', dy=0.35):
    x0 = (i - 1) * DX
    ax.plot([x0, x0 + DX], [z, z], color=F.WALL, lw=3.0, solid_capstyle='butt', zorder=6)
    ha = 'right' if side == 'left' else 'left'
    xt = x0 - 0.5 if side == 'left' else x0 + DX + 0.5
    F.label(ax, xt, z + dy, text, ha=ha, va='bottom', fontsize=7.5)


def fig_setup():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.15], width_ratios=[1.45, 1.0], hspace=0.38, wspace=0.18)
    a = fig.add_subplot(gs[0, :])
    a.set_title(T('(a) 平面(1 枚の格子、Δx = 2 m)。斜線 = 領域マスクの外', '(a) Plan (one grid, Δx = 2 m). Hatched = outside the region mask'))
    plan(a)
    for k, ((b0, b1), fl) in enumerate(zip(BLOCKS, FLOOR)):
        xm = 0.5 * (b0 + b1 + 1) * DX
        F.label(a, xm, LY + 1.0, T(f'{NAMES[k]}(床 {fl:g} m)', f'{NAMES[k]} (floor {fl:g} m)'), ha='center', va='bottom')
    F.label(a, 0.5 * (BLOCKS[0][0] + BLOCKS[0][1] + 1) * DX, cy(12), T(f'初期水深 {H0:g} m', f'initial depth {H0:g} m'),
            ha='center', va='center')
    for k, s in enumerate(ST):
        xm = 0.5 * (cx(s['cin'][0]) + cx(s['cout'][0]))
        F.label(a, xm, cy(s['cin'][1]) - 2.6, T(f'階段 {k + 1}', f'stair {k + 1}'), ha='center', va='top', fontsize=7.5)
    F.label(a, cx(GC_OUT[0]) + 1.5, cy(GC_OUT[1]), T('構成 2 のカルバート\n(破線)と斜路の上端', 'configuration 2:\nculvert (dashed) to\nthe top of the ramp'),
            ha='left', va='center', fontsize=7)
    F.label(a, cx(GREF[0]) - 1.2, cy(GREF[1]), T(f'構成 2 の開度の\n基準セル {GREF}', f'configuration 2:\ngate reference cell {GREF}'),
            ha='right', va='center', fontsize=7)
    F.dim(a, (0, -3.0), (LX, -3.0), f'{LX:g} m')
    F.dim(a, (BLOCKS[0][0] * DX, -6.5), ((BLOCKS[0][1] + 1) * DX, -6.5), f'{AREA[0] ** 0.5:g} m')
    F.dim(a, (-3.0, 0), (-3.0, LY), f'{LY:g} m', rotation=90)
    a.set_xlim(-6, LX + 1)
    a.set_ylim(-9, LY + 4.5)

    b = fig.add_subplot(gs[1, 0])
    j = ST[0]['cin'][1]
    b.set_title(T(f'(b) 構成 1 の縦断(j = {j})', f'(b) Configuration 1, section along j = {j}'))
    section(b, Z[j - 1], j, HI[j - 1], LX)
    s1, s2 = ST
    crest(b, s1['cin'][0], s1['zin'], T(f'入口の天端 {s1["zin"]:g} m\n(段差 0.1 m)', f'crest {s1["zin"]:g} m\n(step 0.1 m)'), dy=0.75)
    crest(b, s2['cin'][0], s2['zin'], T(f'止水板の天端 {s2["zin"]:g} m', f'stop-board crest {s2["zin"]:g} m'))
    for k, s in enumerate(ST):
        F.arrow(b, (cx(s['cin'][0]), s['zin'] + 0.15), (cx(s['cout'][0]), s['zout'] + 0.25), lw=1.5)
        F.note(b, cx(s['cout'][0]) + 1.2, s['zout'] + (2.6 if k == 0 else 0.5),
               T(f'階段 {k + 1}\nB = {s["b"]:g} m、C = {s["cw"]:g}', f'stair {k + 1}\nB = {s["b"]:g} m, C = {s["cw"]:g}'),
               ha='left', va='bottom')
    b.set_yticks(np.arange(-10, 2.1, 2))

    c = fig.add_subplot(gs[1, 1])
    jg = GC_IN[1]
    xmax = (BLOCKS[1][1] + 1) * DX
    c.set_title(T(f'(c) 構成 2 の縦断(j = {jg})と開度ルール', f'(c) Configuration 2, section along j = {jg}, and the gate rule'))
    section(c, ZR[jg - 1], jg, HI[jg - 1], xmax)
    crest(c, GC_IN[0], float(PG['culv_zin(1)']), T('天端 0.1 m', 'crest 0.1 m'), dy=0.75)
    F.arrow(c, (cx(GC_IN[0]), float(PG['culv_zin(1)']) + 0.15), (cx(GC_OUT[0]), float(PG['culv_zout(1)']) + 0.25), lw=1.5)
    F.label(c, cx(GC_OUT[0]) + 2.0, -1.6, T('斜路 −1 → −4 m\n(上端が出口)', 'ramp −1 → −4 m\n(outlet at the top)'), ha='left',
            va='center', fontsize=7.5)
    x0 = BLOCKS[1][0] * DX
    for z, ls in ((GOPEN, '--'), (GCLOSE, '-')):
        c.plot([x0, xmax], [z, z], color=F.THEORY, lw=0.9, ls=ls, zorder=5)
    F.note(c, xmax - 0.5, GCLOSE + 0.12, T(f'{GOPEN:.2f} 〜 {GCLOSE:.2f} m', f'{GOPEN:.2f} to {GCLOSE:.2f} m'), ha='right', va='bottom',
           fontsize=7)
    F.note(c, xmax - 0.5, 2.0, T(f'開度ルール:\n基準セル {GREF}(j = {GREF[1]} の行)\nの水位が {GOPEN:.2f} m まで全開、\n{GCLOSE:.2f} m で閉じる',
                                 f'gate rule: fully open\nwhile the level at the\nreference cell {GREF}\n(row j = {GREF[1]}) is up to\n{GOPEN:.2f} m, closed at {GCLOSE:.2f} m'),
           ha='right', va='top', fontsize=7)
    c.set_ylim(-6.0, 2.2)
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果の読み込み
def ledger(res, k):
    rows = [list(map(float, ln.split(','))) for ln in open(os.path.join(HERE, res, 'structures', 'culvert%04d.csv' % k))
            if not ln.startswith('#') and ln.strip()]
    return np.array(rows)


def logs(res):
    s = []
    for ln in open(os.path.join(HERE, res, 'Log.txt')):
        f = ln.split()
        if len(f) >= 3 and ':' in f[0] and f[1].endswith('%'):
            s.append(float(f[2]))
    return np.array(s)


def maps(res):
    out = []
    for ln in open(os.path.join(HERE, res, 'FILENUMBER.csv')):
        if ln.startswith('#'):
            continue
        f = [x.strip() for x in ln.split(',')]
        if int(f[0]) < 9998:
            out.append((int(f[0]), float(f[2])))
    return out


def analytic(tsec):
    """G が平らな池のまま階段 1 から完全越流で排水するときの越流水深(Check_floors.py の (4))"""
    s = ST[0]
    k1 = s['cw'] * s['b'] * math.sqrt(2 * G) / AREA[0]
    h10 = H0 - s['zin']
    return h10 / (1 + k1 * np.asarray(tsec, float) * math.sqrt(h10) / 2) ** 2


def ode(tend):
    """B1 の水量の常微分方程式 dV_B1/dt = Q1(t) − Q2(V_B1) を 1 s の RK4 で解く(Check_floors.py の (5))。
    1 s ごとの V_B1 と V2(階段 2 の累積体積)を返す"""
    s1, s2 = ST
    h10 = H0 - s1['zin']

    def q1(t):
        return float(honma(s1['cw'], s1['b'], analytic(t)))

    def q2(v):
        return float(honma(s2['cw'], s2['b'], FLOOR[1] + v / AREA[1] - s2['zin']))

    vb1, vb2, t = 0.0, 0.0, 0.0
    o1, o2 = [0.0], [0.0]
    for _ in range(int(round(tend))):
        f = lambda tt, v: q1(tt) - q2(v)  # noqa: E731
        a1 = f(t, vb1)
        a2 = f(t + 0.5, vb1 + 0.5 * a1)
        a3 = f(t + 0.5, vb1 + 0.5 * a2)
        a4 = f(t + 1.0, vb1 + a3)
        vn = vb1 + (a1 + 2 * a2 + 2 * a3 + a4) / 6.0
        vb2 += AREA[0] * (float(analytic(t)) - float(analytic(t + 1.0))) - (vn - vb1)
        vb1 = vn
        t += 1.0
        o1.append(vb1)
        o2.append(vb2)
    del h10
    return np.array(o1), np.array(o2)


# ---------------------------------------------------------------- 図 2 構成 1 の結果
def fig_floors():
    L1, L2 = ledger('result', 1), ledger('result', 2)
    t = L1[:, 1]
    tsec = np.arange(int(round(t[-1] * 60)) + 1)
    va = AREA[0] * (H0 - ST[0]['zin'] - analytic(tsec))
    o1, o2 = ode(t[-1] * 60)
    s = logs('result')
    # 判定 3(分布 H から求めた階ごとの水量と台帳)
    worst3 = 0.0
    v1 = {round(r[1] * 60): r[3] for r in L1}
    v2 = {round(r[1] * 60): r[3] for r in L2}
    for n, ts in maps('result'):
        h = np.loadtxt(os.path.join(HERE, 'result', 'H%04d.txt' % n))
        vol = [h[:, a:b + 1].sum() * DX * DX for a, b in BLOCKS]
        exp = [AREA[0] * H0 - v1[round(ts)], v1[round(ts)] - v2[round(ts)], v2[round(ts)]]
        worst3 = max(worst3, max(abs(x - y) for x, y in zip(vol, exp)))

    fig = F.plt.figure(figsize=(11.0, 7.0))
    gs = fig.add_gridspec(2, 3, height_ratios=[0.78, 1.25], hspace=0.32, wspace=0.34)
    a = fig.add_subplot(gs[0, :])
    n60 = [n for n, ts in maps('result') if abs(ts - 3600) < 1][0]
    hmap = np.loadtxt(os.path.join(HERE, 'result', 'H%04d.txt' % n60))
    im = plan(a, hmap, 'Blues', 0.5, gate=False)
    a.set_title(T('(a) 1 枚の格子と t = 60 分の水深。斜線 = 領域マスクの外、矢印 = 階段',
                  '(a) One grid and the depth at t = 60 min. Hatched = outside the mask, arrows = stairs'))
    for k, ((b0, b1), fl) in enumerate(zip(BLOCKS, FLOOR)):
        F.label(a, 0.5 * (b0 + b1 + 1) * DX, LY + 1.0, T(f'{NAMES[k]}(床 {fl:g} m)', f'{NAMES[k]} (floor {fl:g} m)'),
                ha='center', va='bottom')
    a.set_ylim(-1, LY + 5)
    cb = fig.colorbar(im, cax=a.inset_axes([1.015, 0.0, 0.015, 0.86]))
    cb.set_label(T('水深 (m)', 'depth (m)'))

    b = fig.add_subplot(gs[1, 0])
    b.set_title(T('(b) 階ごとの水量', '(b) Volume on each floor'))
    b.plot(tsec / 60, AREA[0] * H0 - va, color=F.THEORY, lw=0.9, label=T('解析解・常微分方程式', 'analytic / ODE'))
    b.plot(tsec / 60, o1, color=F.THEORY, lw=0.9)
    b.plot(tsec / 60, o2, color=F.THEORY, lw=0.9)
    vols = [AREA[0] * H0 - L1[:, 3], L1[:, 3] - L2[:, 3], L2[:, 3]]
    for k in range(3):
        b.plot(t[::3], vols[k][::3], 'o', ms=3.5, color=F.SERIES[k], mec='white', mew=0.5,
               label=T(f'{SHORT[k]}(台帳)', f'{SHORT[k]} (ledger)'))
    sb = ST[1]['zin'] - FLOOR[1]
    b.axhline(sb * AREA[1], color=F.TEXT2, lw=0.7, ls=':')
    F.note(b, 1.5, sb * AREA[1] + 4, f'{sb * AREA[1]:.0f} m³', ha='left', va='bottom', fontsize=7)
    ds = np.abs(s - s[0]).max()
    F.note(b, 118, 345, T(f'判定 2: S の変化 {ds:.2g} m\n判定 3: 最大 {worst3:.3f} m³', f'criterion 2: change of S {ds:.2g} m\ncriterion 3: at most {worst3:.3f} m³'),
           ha='right', va='top', fontsize=7)
    b.set_xlim(0, t[-1])
    b.set_ylim(0, 470)
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel(T('水量 (m³)', 'volume (m³)'))
    F.grid(b)
    b.legend(loc='upper right', fontsize=7)

    c = fig.add_subplot(gs[1, 1])
    c.set_title(T('(c) 階段の流量 ÷ 本間公式の流量', '(c) Stair discharge ÷ Honma formula'))
    c.axhline(1.0, color=F.THEORY, lw=0.9)
    c.axhline(ST[1]['cw'] / 0.35, color=F.THEORY, lw=0.9, ls='--')
    F.note(c, 1.1e-3, 1.0 - 0.012, T('C = 0.35(比 1)', 'C = 0.35 (ratio 1)'), ha='left', va='top', fontsize=7)
    F.note(c, 1.1e-3, ST[1]['cw'] / 0.35 + 0.008, T(f'C = {ST[1]["cw"]:g}(比 {ST[1]["cw"] / 0.35:.2f})', f'C = {ST[1]["cw"]:g} (ratio {ST[1]["cw"] / 0.35:.2f})'),
           ha='left', va='bottom', fontsize=7)
    n = 0
    for k, Lk in enumerate((L1, L2)):
        hx = Lk[1:, 5] - ST[k]['zin']
        sel = hx > 1e-3
        n += int((Lk[1:, 4] > 0).sum())
        c.plot(hx[sel], Lk[1:, 4][sel] / honma(0.35, ST[k]['b'], hx[sel]), 'o', ms=3.2, color=F.SERIES[k], mec='none',
               label=T(f'階段 {k + 1}({SHORT[k]} → {SHORT[k + 1]})', f'stair {k + 1} ({SHORT[k]} → {SHORT[k + 1]})'))
    F.note(c, 0.45, 0.93, T(f'判定 1: 流れのある {n} 行が\n印字の桁で式に一致', f'criterion 1: {n} flowing lines\nmatch within the printed digits'),
           ha='right', va='bottom', fontsize=7)
    c.set_xscale('log')
    c.set_xlim(1e-3, 0.5)
    c.set_ylim(0.9, 1.2)
    c.set_xlabel(T('越流水深 h₁ = 入口のセルの水位 − 天端 (m)', 'overflow depth h₁ = level at the inlet cell − crest (m)'), fontsize=8)
    c.set_ylabel(T('目標流量 ÷ 本間公式(C = 0.35)', 'target ÷ Honma formula (C = 0.35)'))
    F.grid(c)
    c.legend(loc='upper left', fontsize=7)

    d = fig.add_subplot(gs[1, 2])
    d.set_title(T('(d) 解析解・常微分方程式との相対差', '(d) Relative difference from analytic / ODE'))
    F.band(d, -2, 2, label=T('判定 5 の許容 ±2 %', 'tolerance of criterion 5: ±2 %'))
    for y in (-1, 1):
        d.axhline(y, color=F.TEXT2, lw=0.8, ls='--', label=T('判定 4 の許容 ±1 %', 'tolerance of criterion 4: ±1 %') if y < 0 else None)
    va_l = AREA[0] * (H0 - ST[0]['zin'] - analytic(t * 60))
    r4 = 100 * (L1[1:, 3] - va_l[1:]) / va_l[1:]
    o2_l = o2[np.round(t * 60).astype(int)]
    m5 = L2[:, 3] > 10
    r5 = 100 * (L2[m5, 3] - o2_l[m5]) / o2_l[m5]
    d.axhline(0, color=F.THEORY, lw=0.8)
    d.plot(t[1:], r4, color=F.SERIES[0], lw=1.1, label=T(f'判定 4: G の排水(最大 {np.abs(r4).max():.2f} %)', f'criterion 4: G drain (max {np.abs(r4).max():.2f} %)'))
    d.plot(t[m5], r5, color=F.SERIES[2], lw=1.1, label=T(f'判定 5: B2 の水量(最大 {np.abs(r5).max():.2f} %)', f'criterion 5: B2 volume (max {np.abs(r5).max():.2f} %)'))
    d.set_xlim(0, t[-1])
    d.set_ylim(-2.6, 2.6)
    d.set_xlabel(T('時刻 (分)', 'time (min)'))
    d.set_ylabel(T('相対差 (%)', 'relative difference (%)'))
    F.grid(d)
    d.legend(loc='upper right', fontsize=6.5)
    F.save(fig, 'floors.webp')


# ---------------------------------------------------------------- 図 3 構成 2 の結果
def fig_gate():
    Lg = ledger('result_gate', 1)
    Lr = ledger('result_gate_ref1', 1)
    t = Lg[:, 1]
    lv, tm = [], []
    for n, ts in maps('result_gate'):
        h = np.loadtxt(os.path.join(HERE, 'result_gate', 'H%04d.txt' % n))
        lv.append(FLOOR[1] + h[GREF[1] - 1, GREF[0] - 1])
        tm.append(ts / 60)
    lv = np.array(lv)
    fig, ax = F.figure(1, 2, width=11.0, height=3.9, gridspec_kw={'wspace': 0.28})
    a = ax[0]
    a.set_title(T('(a) 開度ルールの基準セルの水位', '(a) Water level at the gate reference cell'))
    F.rect(a, 0, GOPEN, t[-1], GCLOSE - GOPEN, F.WINDOW, zorder=0)
    a.axhline(GCLOSE, color=F.THEORY, lw=0.9)
    a.axhline(GOPEN, color=F.THEORY, lw=0.9, ls='--')
    F.note(a, 2, GCLOSE + 0.003, T(f'{GCLOSE:.2f} m: 閉じる', f'{GCLOSE:.2f} m: closed'), ha='left', va='bottom', fontsize=7)
    F.note(a, 2, GOPEN - 0.003, T(f'{GOPEN:.2f} m: 全開', f'{GOPEN:.2f} m: fully open'), ha='left', va='top', fontsize=7)
    F.note(a, 118, -4.80, T(f'判定 g1: 基準セルの水位が {GCLOSE:.2f} m + 1.05 mm を越えない\n判定 g2: 終わりの水位が {GOPEN:.2f} m より上',
                            f'criterion g1: level at the reference cell\nnever above {GCLOSE:.2f} m + 1.05 mm\ncriterion g2: level at the end above {GOPEN:.2f} m'),
           ha='right', va='top', fontsize=7)
    b0, b1 = BLOCKS[1]
    aflat = float(((ZR[:, b0:b1 + 1] == FLOOR[1]) & (MASK[:, b0:b1 + 1] > 0)).sum()) * DX * DX   # 斜路を除く平らな床
    a.plot(t, FLOOR[1] + Lg[:, 3] / aflat, color=F.SERIES[1], lw=1.0, ls='--',
           label=T(f'B1 の平均水位(台帳の V ÷ 平らな床 {aflat:g} m²)', f'mean level of B1 (ledger V ÷ flat floor {aflat:g} m²)'))
    a.plot(tm, lv, 'o-', ms=4, lw=1.0, color=F.SERIES[0], label=T(f'基準セル {GREF}(分布 H、10 分ごと)', f'reference cell {GREF} (map H, every 10 min)'))
    km = int(np.argmax(lv))
    F.note(a, 118, GCLOSE + 0.004, T(f'最大 {lv.max():.4f} m({tm[km]:.0f} 分)', f'max {lv.max():.4f} m ({tm[km]:.0f} min)'),
           ha='right', va='bottom', fontsize=7)
    a.set_xlim(0, t[-1])
    a.set_ylim(-5.0, -4.68)
    a.set_xlabel(T('時刻 (分)', 'time (min)'))
    a.set_ylabel(T('水位 (m)', 'water level (m)'))
    F.grid(a)
    a.legend(loc='lower right', fontsize=7)

    b = ax[1]
    b.set_title(T('(b) カルバートの流量(台帳の Q)', '(b) Culvert discharge (Q of the ledger)'))
    qmax = Lg[1:, 2].max()
    F.band(b, 1e-5, 0.01 * qmax, label=T('判定 g3: 終わりは最大の 1 % 未満', 'criterion g3: below 1 % of the maximum at the end'))
    b.plot(t[1:], Lg[1:, 2], color=F.SERIES[0], lw=1.2, label=T('culv_gate_ref = 2(基準セル)', 'culv_gate_ref = 2 (reference cell)'))
    F.note(b, 118, 2e-1, T(f'culv_gate_ref = 1(斜路の上端が基準): 全時刻 Q = {abs(Lr[:, 2]).max():g}\n(初めから閉じたまま。判定 g6)',
                           f'culv_gate_ref = 1 (top of the ramp as reference): Q = {abs(Lr[:, 2]).max():g} at all times\n(closed from the start; criterion g6)'),
           ha='right', va='top', fontsize=7)
    F.note(b, 118, 1.4e-4, T(f'終わり {Lg[-1, 2]:.1e} m³/s(最大の {100 * Lg[-1, 2] / qmax:.1f} %)',
                                      f'end {Lg[-1, 2]:.1e} m³/s ({100 * Lg[-1, 2] / qmax:.1f} % of the maximum)'), ha='right', va='bottom',
           fontsize=7.5)
    b.set_yscale('log')
    b.set_xlim(0, t[-1])
    b.set_ylim(1e-4, 1.0)
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel('Q (m³/s)')
    F.grid(b)
    b.legend(loc='lower left', bbox_to_anchor=(0.0, 0.17), fontsize=7)
    F.save(fig, 'gate.webp')


def main():
    fig_setup()
    if os.path.isfile(os.path.join(HERE, 'result', 'Log.txt')):
        fig_floors()
    else:
        print('result/Log.txt not found, so the result figure of configuration 1 is not drawn (run ./Run.sh first)')
    if os.path.isfile(os.path.join(HERE, 'result_gate', 'Log.txt')) and os.path.isdir(os.path.join(HERE, 'result_gate_ref1')):
        fig_gate()
    else:
        print('result_gate/ not found, so the result figure of configuration 2 is not drawn (run ./Run.sh first)')


if __name__ == '__main__':
    main()
