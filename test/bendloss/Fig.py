#!/usr/bin/env python3
"""test/bendloss の図: 1 セル幅水路の 90° 屈曲と、横流入のある水路の空間変化流。

  python3 Fig.py        → figs/setup.webp・figs/setup_lateral.webp(配置)・figs/bendloss.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

./Run.sh(引数なし)の後に回す。配置図は Run.sh が作る入力(path_*.csv・z_lat*.txt・mask_lat1.txt)
から描く。結果図は Run.sh の結果(result_straight・result_zigzag・result_lat1r_s3・result_lat2r_s3)を読む。
  - 屈曲: Check_bendloss.py と同じく、最後の出力の水深を path_*.csv の路上のセルで読み、各区間の中央
    40 セル(区間の 20〜59 番目)で平均する。
  - 横流入: Check_lateral.py と同じく、河道の行の最後の出力の水深と流量から横流入 q_L を直線で当てはめ、
    x0 の等流水深から空間変化流の常微分方程式(c = 2)を下流へ積分した水深と比べる(同じ式を下に写す。
    Check_lateral.py は import すると引数を読んで走るので、import しない)。
"""
import csv
import glob
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

# Check_bendloss.py・Make_channel.py の定数(屈曲の実験)
G, DX, S, N, QU = 9.8, 10.0, 0.005, 0.03, 4.0
HN = (QU * N / math.sqrt(S)) ** 0.6       # Manning の等流水深 1.373 m
UN = QU / HN
# Check_lateral.py・Make_lateral.py の定数(横流入の実験)
S0, STEP, SLOPE, P_RAIN = 0.02, 5.0, 0.02, 1440.0
LAT = {'lat1r': 3, 'lat2r': 11}            # 河道の行
I0, I1 = 20, 380                           # 当てはめと積分の区間(列。0 始まり)
TOL = 0.02                                 # Run.sh の Check_lateral.py --tol
KM = (80, 180, 280)                        # 判定する位置(I0 からの列数。1・2・3 km)


def last(d, pre):
    fs = sorted(f for f in glob.glob(os.path.join(HERE, d, pre + '[0-9][0-9][0-9][0-9].txt'))
                if int(re.findall(r'(\d{4})\.txt', f)[0]) < 9000)
    return np.loadtxt(fs[-1])


def path(kind):
    with open(os.path.join(HERE, 'path_%s.csv' % kind)) as f:
        return [(int(r['k']), int(r['i']), int(r['j'])) for r in csv.DictReader(f)]


def ode(h0, x, Q, qL, c):
    """Check_lateral.py の ode と同じ(RK4。射流なので下流へ積分)。"""
    h = np.empty_like(x)
    h[0] = h0

    def f(hh, QQ):
        A = DX * hh
        Fr2 = QQ ** 2 / (G * DX ** 2 * hh ** 3)
        Sf = N ** 2 * QQ ** 2 / (DX ** 2 * hh ** (10 / 3))
        return (S0 - Sf - c * QQ * qL / (G * A ** 2)) / (1 - Fr2)

    for i in range(1, len(x)):
        dx = x[i] - x[i - 1]
        Qm = 0.5 * (Q[i - 1] + Q[i])
        k1 = f(h[i - 1], Q[i - 1])
        k2 = f(h[i - 1] + dx / 2 * k1, Qm)
        k3 = f(h[i - 1] + dx / 2 * k2, Qm)
        k4 = f(h[i - 1] + dx * k3, Q[i])
        h[i] = h[i - 1] + dx / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return h


def lateral(kind):
    """横流入の結果と、x0 の等流水深から積分した理論(c = 2・c = 1)。Check_lateral.py と同じ手順。"""
    jc = LAT[kind]
    d = 'result_%s_s3' % kind
    H = last(d, 'H')[jc - 1]
    M = last(d, 'm')[jc - 1]
    x = (np.arange(H.size) + 0.5) * DX
    Q = M * DX
    qL = np.polyfit(x[I0:I1], Q[I0:I1], 1)[0]
    Qf = Q[I0] + qL * (x[I0:I1] - x[I0])
    hn0 = (Q[I0] / DX * N / math.sqrt(S0)) ** 0.6
    h2 = ode(hn0, x[I0:I1], Qf, qL, 2)
    h1 = ode(hn0, x[I0:I1], Qf, qL, 1)
    ratio = [H[I0 + k] / h2[k] for k in KM]
    return dict(x=x, H=H, Q=Q, qL=qL, xs=x[I0:I1], h2=h2, h1=h1, ratio=ratio)


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.36, 1.6], width_ratios=[1.25, 1.0], hspace=0.22, wspace=0.12)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])

    # (a) 直線水路(400 × 5 セル。中央の行だけが水路。y は 8 倍に引き伸ばす)
    ys = 8.0
    ps = path('straight')
    nx, ny = 400, 5
    F.rect(a, 0, 0, nx * DX, ny * DX * ys, F.WALL, alpha=0.18)
    j = ps[0][2]
    y0 = (ny - j) * DX * ys
    F.rect(a, 0, y0, nx * DX, DX * ys, F.WATER)
    F.arrow(a, (-230, y0 + DX * ys / 2), (-10, y0 + DX * ys / 2))
    F.label(a, -235, y0 - 6, T('区間流入\n40 m³/s', 'inflow\n40 m³/s'), ha='left', va='top')
    F.arrow(a, (nx * DX + 10, y0 + DX * ys / 2), (nx * DX + 230, y0 + DX * ys / 2))
    F.label(a, nx * DX + 235, y0 - 6, T('自由流出', 'free\noutflow'), ha='right', va='top')
    for r in range(5):
        k0, k1 = r * 80 + 20, r * 80 + 60
        F.rect(a, k0 * DX, y0, (k1 - k0) * DX, DX * ys, F.WINDOW, ec=F.TEXT2, lw=0.6, zorder=2)
    F.label(a, 2000, ny * DX * ys - 40, T('無効セル(マスク 0。壁)。黄色: 区間平均を取るセル(各 800 m の区間の中央 400 m)',
                                          'inactive cells (mask 0; wall). Yellow: cells averaged (middle 400 m of each 800 m reach)'),
            ha='center', va='center')
    F.label(a, 2000, 40, T('勾配 0.005(路長に沿って)、n = 0.03、Δx = 10 m', 'slope 0.005 (along the channel), n = 0.03, Δx = 10 m'),
            ha='center', va='center')
    a.set_xlim(-250, nx * DX + 250)
    a.set_ylim(0, ny * DX * ys)
    a.set_yticks([])
    a.spines['left'].set_visible(False)
    a.set_xlabel(T('路長 (m)', 'distance along the channel (m)'))
    a.set_title(T('(a) 直線水路 param_straight(400 × 5 セル。縦は 8 倍に引き伸ばしてある)',
                  '(a) Straight channel param_straight (400 × 5 cells; vertical scale stretched 8×)'))

    # (b) 折れ線水路(240 × 164 セル。北が上)
    pz = path('zigzag')
    nx, ny = 240, 164
    F.rect(b, 0, 0, nx * DX, ny * DX, F.WALL, alpha=0.18)
    xs = np.array([(i - 0.5) * DX for _, i, _ in pz])
    yz = np.array([(ny - jj + 0.5) * DX for _, _, jj in pz])
    b.plot(xs, yz, color=F.WATER_LINE, lw=3.2, solid_capstyle='butt', zorder=3)
    for r in range(5):
        sel = slice(r * 80 + 20, r * 80 + 60)
        b.plot(xs[sel], yz[sel], color=F.TEXT2, lw=5.0, solid_capstyle='butt', zorder=4)
        b.plot(xs[sel], yz[sel], color=F.WINDOW, lw=3.4, solid_capstyle='butt', zorder=4.5)
    for n, k in enumerate((79, 159, 239, 319)):
        b.plot([xs[k]], [yz[k]], marker='s', ms=6, mfc='white', mec=F.TEXT, mew=1.0, zorder=5)
        dxl, dyl, ha, va = ((40, -40, 'left', 'top'), (-40, -40, 'right', 'top'),
                            (40, 40, 'left', 'bottom'), (-40, -40, 'right', 'top'))[n]
        F.label(b, xs[k] + dxl, yz[k] + dyl, T('屈曲 %d', 'bend %d') % (n + 1), ha=ha, va=va)
    F.arrow(b, (-200, yz[0]), (-15, yz[0]))
    F.label(b, -205, yz[0] - 40, T('流入\n40 m³/s', 'inflow\n40 m³/s'), ha='left', va='top')
    F.arrow(b, (nx * DX + 15, yz[-1]), (nx * DX + 200, yz[-1]))
    F.label(b, nx * DX + 205, yz[-1] - 40, T('自由流出', 'free\noutflow'), ha='right', va='top')
    F.label(b, 1750, 1250, T('無効セル(マスク 0。壁)\n\n東 → 南 → 東 → 南 → 東\n各区間 80 セル(800 m)\n路長は直線と同じ 4 km\n'
                             '黄色: 区間平均を取るセル',
                             'inactive cells (mask 0; wall)\n\neast → south → east → south → east\n80 cells (800 m) per reach\n'
                             '4 km in all, as the straight channel\nyellow: cells averaged'),
            ha='center', va='center')
    b.set_xlim(-230, nx * DX + 230)
    b.set_ylim(-180, ny * DX + 40)
    b.set_aspect('equal')
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    b.set_title(T('(b) 折れ線水路 param_zigzag(240 × 164 セル。北が上)', '(b) Zigzag channel param_zigzag (240 × 164 cells; north up)'))

    # (c) 屈曲のセルと直線のセルの 8 方向のエッジ(上が北)
    for k, (x0, wet, blocked, name, flow) in enumerate((
            (0.0, {(0, 1), (1, 1), (2, 1)}, {'N', 'NE', 'NW', 'S', 'SE', 'SW'},
             T('直線のセル', 'straight cell'), ((0.25, 1.5), (2.75, 1.5))),
            (4.2, {(0, 1), (1, 1), (1, 0)}, {'N', 'NE', 'NW', 'E', 'SE', 'SW'},
             T('屈曲のセル(西から入り南へ出る)', 'bend cell (in from west, out to south)'), ((0.25, 1.5), (1.5, 0.25))))):
        for r in range(3):
            for q in range(3):
                F.rect(c, x0 + q, r, 1, 1, F.WATER if (q, r) in wet else F.WALL, ec='white', lw=1.2,
                       alpha=1.0 if (q, r) in wet else 0.25)
        F.links(c, x0 + 1.5, 1.5, d=1.0, blocked=blocked)
        F.label(c, x0 + 1.5, 3.12, name, ha='center', va='bottom')
    F.note(c, 3.7, -0.12,
           T('点線と ×: 無効セルへ向かうので流れを運ばないエッジ。\n'
             '既定の振り替え(f_opening_dynamic = 3)は、塞がれた斜め分の\n'
             '通過幅を同じ辺の軸のエッジへ返す(0.414Δ → Δ)',
             'dotted with ×: edges toward inactive cells carry no flow.\n'
             'The default reassignment (f_opening_dynamic = 3) gives the blocked\n'
             'diagonal share back to the axis edge of the same side (0.414Δ → Δ)'),
           ha='center', va='top')
    c.set_xlim(-0.2, 7.4)
    c.set_ylim(-1.5, 3.6)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(c) ENC 格子の 8 方向のエッジ(水色: 水路、灰色: 無効セル)',
                  '(c) The 8 ENC edges (blue: channel, grey: inactive)'))
    F.save(fig, 'setup.webp')


def setup_lateral():
    fig = F.plt.figure(figsize=(11.0, 6.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.25], hspace=0.38)
    a = fig.add_subplot(gs[0])
    b = fig.add_subplot(gs[1])

    # (a) 平面(lat1。北が上。y は 4 倍に引き伸ばす)
    ys = 4.0
    z = np.loadtxt(os.path.join(HERE, 'z_lat1.txt'))
    mk = np.loadtxt(os.path.join(HERE, 'mask_lat1.txt'))
    ny, nx = z.shape
    jc = LAT['lat1r']
    for jj in range(1, ny + 1):
        y0 = (ny - jj) * DX * ys
        if mk[jj - 1, 0] == 0:
            F.rect(a, 0, y0, nx * DX, DX * ys, F.WALL, alpha=0.18)
        elif jj == jc:
            F.rect(a, 0, y0, nx * DX, DX * ys, F.WATER)
        else:
            F.rect(a, 0, y0, nx * DX, DX * ys, F.GROUND)
    yc = (ny - jc + 0.5) * DX * ys
    F.rect(a, I0 * DX, (ny - jc) * DX * ys, (I1 - I0) * DX, DX * ys, F.WINDOW, alpha=0.9, zorder=2)
    for x in np.arange(150, 4000, 300):
        F.arrow(a, (x, (ny - jc - 1.5) * DX * ys), (x, (ny - jc - 0.2) * DX * ys), color=F.FLOW, lw=1.0)
    for k in KM:
        xk = (I0 + k + 0.5) * DX
        F.probe(a, xk, yc)
        F.label(a, xk - 30, yc - DX * ys * 1.15, '%d km' % round(xk / 1000), ha='right', va='center')
    F.arrow(a, (-260, yc), (-10, yc))
    F.label(a, -265, yc + 26, T('流入 40 m³/s', 'inflow 40 m³/s'), ha='left', va='bottom')
    F.arrow(a, (nx * DX + 10, yc), (nx * DX + 260, yc))
    F.label(a, nx * DX + 265, yc + 26, T('自由流出', 'free outflow'), ha='right', va='bottom')
    F.label(a, 2000, (ny - 9) * DX * ys, T('斜面帯(河床 + 5 m から外へ 2 % で上がる。n = 0.3)。1,440 mm/h の雨',
                                           'side slope (bed + 5 m, rising outward at 2 %; n = 0.3); rain 1,440 mm/h'),
            ha='center', va='center')
    F.label(a, 600, (ny - 1) * DX * ys, T('無効セル(行 1・2)', 'inactive cells (rows 1, 2)'), ha='center',
            va='center')
    F.note(a, 2000, -14, T('矢印: 斜面帯から河道へ入る横流入(流下方向の運動量を持たない)。黄色: 横流入を当てはめ、'
                           '理論を積分する区間(x = 205〜3,795 m)',
                           'arrows: lateral inflow from the side slope into the channel (no momentum along the channel). '
                           'Yellow: fitting and integration window (x = 205–3,795 m)'),
           ha='center', va='top')
    a.set_xlim(-280, nx * DX + 280)
    a.set_ylim(-55, ny * DX * ys + 5)
    a.set_yticks([])
    a.spines['left'].set_visible(False)
    a.set_xlabel(T('x (m)  ― 河床勾配 S₀ = 0.02(西が高い)、河道の n = 0.03、Δx = Δy = 10 m',
                   'x (m)  ― bed slope S₀ = 0.02 (higher in the west), channel n = 0.03, Δx = Δy = 10 m'))
    a.set_title(T('(a) 片側の横流入 lat1r の平面(13 × 400 セル。北が上。縦は 4 倍に引き伸ばしてある)',
                  '(a) Plan of the one-sided case lat1r (13 × 400 cells; north up; vertical scale stretched 4×)'))

    # (b) 横断(lat1r と lat2r。北が左。高さは河道の河床から)
    for name, x0 in (('lat1', 0.0), ('lat2', 160.0)):
        zz = np.loadtxt(os.path.join(HERE, 'z_%s.txt' % name))[:, 0]
        nyy = zz.size
        jcc = LAT[name + 'r']
        j1 = 3 if name == 'lat1' else 1                     # lat1 の行 1・2 は無効セル
        zb = zz[j1 - 1:] - zz[jcc - 1]
        rows_ = np.arange(j1, nyy + 1)
        yc_ = x0 + (rows_ - 0.5) * DX
        eta = np.where(rows_ == jcc, 0.906, zb)
        F.section(b, yc_, zb, eta, zmin=-1.0)
        if name == 'lat1':
            F.rect(b, x0, -1.0, 2 * DX, 9.0, F.WALL, alpha=0.18, zorder=1)
            F.note(b, x0 + DX, 3.0, T('無効\nセル', 'inactive\ncells'), ha='center', va='center', color=F.TEXT)
        for jj in rows_[::2]:
            if jj == jcc:
                continue
            xa = x0 + (jj - 0.5) * DX
            za = zb[jj - j1]
            F.arrow(b, (xa, za + 1.3), (xa, za + 0.25), color=F.FLOW, lw=1.0)
        xc_ = x0 + (jcc - 0.5) * DX
        F.label(b, xc_, 8.1, T('lat1r(片側)', 'lat1r (one side)') if name == 'lat1' else T('lat2r(両側)', 'lat2r (both sides)'),
                ha='center', va='bottom')
    F.dim(b, (31.5, 0.0), (31.5, 5.0), T('段 5 m', 'step 5 m'), offset=(4.5, 0.0), ha='left')
    b.set_xlim(-5, 380)
    b.set_ylim(-1.0, 9.0)
    b.set_xticks([0, 50, 100, 160, 210, 260, 310, 370])
    b.set_xticklabels(['0', '50', '100', '0', '50', '100', '150', '210'])
    b.set_xlabel(T('北端からの距離 (m)', 'distance from the north edge (m)'))
    b.set_ylabel(T('河道の河床からの高さ (m)', 'height above the channel bed (m)'))
    b.set_title(T('(b) 横断(矢印: 雨。河道セルにも降る。河道の水は上流端の等流水深 0.91 m で描いた)',
                  '(b) Cross-sections (arrows: rain, also on the channel cell; channel water drawn at the upstream normal depth 0.91 m)'))
    F.save(fig, 'setup_lateral.webp')


def result():
    fig, (a, b, c) = F.figure(1, 3, width=12.4, height=4.2, gridspec_kw=dict(width_ratios=[1.35, 1.25, 0.8]))

    # (a) 屈曲: 路長に沿う水深(直線と折れ線)
    for r in range(5):
        F.rect(a, (r * 80 + 20) * DX / 1000, 0, 0.4, 5, F.WINDOW, zorder=0)
    for kind, col, ls, lab in (('straight', F.SERIES[0], '-', T('直線', 'straight')),
                               ('zigzag', F.SERIES[1], (0, (4, 2)), T('折れ線(屈曲 4 回)', 'zigzag (4 bends)'))):
        H = last('result_%s' % kind, 'H')
        p = path(kind)
        s = np.array([k for k, _, _ in p]) * DX / 1000
        h = np.array([H[jj - 1, ii - 1] for _, ii, jj in p])
        a.plot(s, h, color=col, lw=1.4, ls=ls, label=lab, zorder=3)
    a.axhline(HN, color=F.THEORY, lw=0.9, zorder=2, label=T('Manning の等流水深 1.373 m', 'Manning depth 1.373 m'))
    for k in range(1, 5):
        a.axvline(k * 0.8, color=F.TEXT2, lw=0.6, ls=(0, (1, 2)), zorder=1)
    F.note(a, 0.4, 1.06, T('黄色: 区間平均の範囲', 'yellow: averaging windows'), ha='center')
    a.set_xlim(0, 4)
    a.set_ylim(1.0, 2.1)
    a.set_xlabel(T('路長 (km)(点線: 屈曲)', 'distance along the channel (km; dotted: bends)'))
    a.set_ylabel(T('水深 (m)', 'depth (m)'))
    a.set_title(T('(a) 屈曲: 定常の水深(スキーム 1)', '(a) Bends: steady depth (scheme 1)'))
    a.legend(loc='upper right')
    F.grid(a)

    # (b) 横流入: 水深の縦断と理論
    res = {k: lateral(k) for k in LAT}
    for n, (kind, lab) in enumerate((('lat1r', T('片側 lat1r', 'one side lat1r')),
                                     ('lat2r', T('両側 lat2r', 'both sides lat2r')))):
        r = res[kind]
        b.plot(r['x'] / 1000, r['H'], color=F.SERIES[n], lw=1.5, label=lab + T('(スキーム 3)', ' (scheme 3)'), zorder=3)
        b.plot(r['xs'] / 1000, r['h2'], color=F.THEORY, lw=0.9, ls='-', zorder=4,
               label=T('理論(横流入の運動量 0。c = 2)', 'theory (no inflow momentum, c = 2)') if n == 0 else None)
        b.plot(r['xs'] / 1000, r['h1'], color=F.TEXT2, lw=0.9, ls=(0, (3, 2)), zorder=4,
               label=T('参考: 河道の流速で合流する横流入(c = 1)', 'reference: inflow joining at the channel velocity (c = 1)')
               if n == 0 else None)
        for k in KM:
            b.plot([r['x'][I0 + k] / 1000], [r['H'][I0 + k]], marker='o', ms=5, color=F.SERIES[n], mec='white',
                   mew=0.8, zorder=5)
    b.axvspan(r['xs'][0] / 1000, r['xs'][-1] / 1000, color=F.WINDOW, lw=0, zorder=0)
    b.set_xlim(0, 4)
    b.set_ylim(0, 3.6)
    b.set_xlabel('x (km)')
    b.set_ylabel(T('河道の水深 (m)', 'channel depth (m)'))
    b.set_title(T('(b) 横流入: 河道の水深(点は判定の位置)', '(b) Lateral inflow: channel depth (dots: judged)'))
    b.legend(loc='lower right')
    F.grid(b)

    # (c) 判定の値: 1・2・3 km の水深比
    F.band(c, 1 - TOL, 1 + TOL, label=T('許容 ±2 %', 'tolerance ±2 %'))
    c.axhline(1.0, color=F.THEORY, lw=0.9)
    for n, kind in enumerate(('lat1r', 'lat2r')):
        rr = res[kind]['ratio']
        c.plot([1, 2, 3], rr, color=F.SERIES[n], marker='o', ms=6, mec='white', mew=0.8, lw=1.2, label=kind)
    c.set_xticks([1, 2, 3])
    c.set_xlim(0.6, 3.4)
    c.set_ylim(0.96, 1.04)
    c.set_xlabel(T('位置 (km)', 'position (km)'))
    c.set_ylabel(T('計算の水深 / 理論の水深', 'computed depth / theory'))
    c.set_title(T('(c) 判定: 水深比', '(c) Pass criterion: depth ratio'))
    c.legend(loc='lower left')
    F.grid(c)
    fig.tight_layout()
    F.save(fig, 'bendloss.webp')


if __name__ == '__main__':
    setup()
    setup_lateral()
    result()
