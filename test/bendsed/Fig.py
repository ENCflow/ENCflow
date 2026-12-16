#!/usr/bin/env python3
"""test/bendsed の図: 90° 湾曲水路の流砂方向補正(河床勾配項と平衡二次流項)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数と地形(make_init.py)から描く。結果図は ./Run.sh の結果(save_*/state.dat と
Run.sh が作る zinit_*.txt)を読み、検定(Check_bendsed.py)と同じ円弧区間(両端 2 m を除く)と
同じ内岸・外岸の分け方(make_init.py の n > 0 が内岸側)で集計する。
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
import make_init as mi  # noqa: E402

S_LO, S_HI = mi.S_ARC0 + 2.0, mi.S_ARC1 - 2.0    # Check_bendsed.py の集計区間
CONTRAST = 0.05                                  # Check_bendsed.py の CONTRAST
XC, YC = mi.L1, mi.Y0 + mi.R                     # 円弧の中心(物理座標。x 東、y 北)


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


def dz_of(tag):
    """save_<tag>/state.dat の z と、本体が読んだ zinit(6 桁)との差 Δz(行 = j、北 → 南の順)。"""
    turn = tag.split('_')[0]
    z0 = np.loadtxt(os.path.join(HERE, 'zinit_%s.txt' % turn))
    with open(os.path.join(HERE, 'save_%s' % tag, 'state.dat'), 'rb') as f:
        read_rle(f)                                   # h
        z = read_rle(f).reshape(mi.NY, mi.NX)
    return z - z0


def geometry(turn):
    """セルごとの (s, n)。河岸は nan。"""
    mi.turn = turn
    s = np.full((mi.NY, mi.NX), np.nan)
    n = np.full((mi.NY, mi.NX), np.nan)
    for j in range(1, mi.NY + 1):
        for i in range(1, mi.NX + 1):
            c = mi.cell(i, j)
            if c is not None:
                s[j - 1, i - 1], n[j - 1, i - 1] = c
    return s, n


def setup():
    fig = F.plt.figure(figsize=(11.0, 5.2))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.5, 1.0], height_ratios=[1.0, 1.15], hspace=0.38, wspace=0.10)
    a = fig.add_subplot(gs[:, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 1])

    # (a) 平面(left の構成。北が上)
    s, n = geometry('left')
    kind = np.where(np.isnan(s), 0, 1)
    kind[(s >= S_LO) & (s <= S_HI)] = 2
    cmap = F.matplotlib.colors.ListedColormap([F.HIGH, F.WATER, F.WINDOW])
    a.imshow(kind, cmap=cmap, vmin=-0.5, vmax=2.5, extent=[0, mi.NX * mi.DX, 0, mi.NY * mi.DX],
             origin='upper', interpolation='nearest')
    th = np.linspace(-math.pi / 2, 0.0, 100)
    a.plot(XC + mi.R * np.cos(th), YC + mi.R * np.sin(th), color=F.TEXT2, lw=0.8, ls=(0, (4, 3)))
    a.plot([0, XC], [mi.Y0, mi.Y0], color=F.TEXT2, lw=0.8, ls=(0, (4, 3)))
    a.plot([XC + mi.R, XC + mi.R], [YC, mi.NY * mi.DX], color=F.TEXT2, lw=0.8, ls=(0, (4, 3)))
    for sv in (S_LO, S_HI):                       # 集計区間の両端(半径方向の線)
        ang = -math.pi / 2 + (sv - mi.S_ARC0) / mi.R
        r0, r1 = mi.R - mi.W / 2 - 1.0, mi.R + mi.W / 2 + 1.0
        a.plot([XC + r0 * math.cos(ang), XC + r1 * math.cos(ang)],
               [YC + r0 * math.sin(ang), YC + r1 * math.sin(ang)], color=F.TEXT, lw=0.9)
    ang = -math.pi / 4
    pin = (XC + (mi.R - 3.0) * math.cos(ang), YC + (mi.R - 3.0) * math.sin(ang))
    pout = (XC + (mi.R + 3.0) * math.cos(ang), YC + (mi.R + 3.0) * math.sin(ang))
    a.annotate(T('内岸側 n > 0', 'inner side, n > 0'), xy=pin, xytext=(55, 20), fontsize=8, color=F.TEXT,
               ha='center', va='center', arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.7),
               bbox=dict(fc='white', ec='none', pad=0.6, alpha=0.85))
    a.annotate(T('外岸側 n < 0', 'outer side, n < 0'), xy=pout, xytext=(84, 13), fontsize=8, color=F.TEXT,
               ha='center', va='center', arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.7),
               bbox=dict(fc='white', ec='none', pad=0.6, alpha=0.85))
    F.label(a, 72, 3.0, T('集計する円弧区間', 'judged arc'), ha='center', va='center')
    F.arrow(a, (-9, mi.Y0), (-0.3, mi.Y0), color=F.FLOW)
    F.label(a, -10.5, mi.Y0 + 4.0, T('区間流入\nQ = 6 m³/s', 'inflow\nQ = 6 m³/s'), ha='left', va='bottom')
    F.arrow(a, (XC + mi.R, mi.NY * mi.DX + 0.3), (XC + mi.R, mi.NY * mi.DX + 6), color=F.FLOW)
    F.label(a, XC + mi.R - 3.0, mi.NY * mi.DX + 3.5, T('自由流出(北辺)', 'free outflow (north edge)'),
            ha='right', va='center')
    F.dim(a, (0, -2.2), (mi.L1, -2.2), 'L1 = %.0f m' % mi.L1)
    F.dim(a, (XC + mi.R + mi.W / 2 + 2.2, YC), (XC + mi.R + mi.W / 2 + 2.2, mi.NY * mi.DX),
          'L2 = %.0f m' % mi.L2, rotation=90)
    ang = math.radians(-20.0)
    F.dim(a, (XC, YC), (XC + mi.R * math.cos(ang), YC + mi.R * math.sin(ang)), 'R = %.0f m' % mi.R)
    F.dim(a, (20, mi.Y0 - mi.W / 2), (20, mi.Y0 + mi.W / 2), 'W = %.0f m' % mi.W, offset=(4.3, 0.0))
    F.label(a, 22, 30, T('乾いた河岸(河床 +2 m)', 'dry bank (bed +2 m)'), ha='center', va='center')
    a.plot([XC], [YC], marker='+', color=F.TEXT2, ms=7)
    a.set_xlim(-11, mi.NX * mi.DX + 6)
    a.set_ylim(-5, mi.NY * mi.DX + 7)
    a.set_aspect('equal')
    a.set_xlabel(T('x (m)  ― 河床勾配 0.002(路長に沿う)、Δx = 1 m', 'x (m)  ― bed slope 0.002 along the channel, Δx = 1 m'))
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面(left。right は上下反転の鏡像で、南辺へ抜ける)',
                  '(a) Plan (left; right is its north–south mirror and exits south)'))

    # (b) 横断(直線部 x = 30.5 m の列。下流 = 東を向いて見る。左が北 = 内岸側)
    i = 31
    zfile = os.path.join(HERE, 'zinit_left.txt')
    if os.path.exists(zfile):
        zcol = np.loadtxt(zfile)[:, i - 1]
    else:
        zcol = np.array([mi.z_of(i, j) for j in range(1, mi.NY + 1)])
    js = np.arange(mi.NY - 15, mi.NY + 1)              # 南端から 16 行
    y = mi.NY - js + 0.5
    zb = zcol[js - 1] - (mi.Z0 - mi.S0 * (i - 0.5))
    eta = np.where(zb < 1.0, mi.H0, zb)
    F.section(b, -y, zb, eta, zmin=-0.5)
    b.set_xticks([-15, -11, -6, -1])
    b.set_xticklabels(['15', '11', '6', '1'])
    F.dim(b, (-11.0, -0.28), (-1.0, -0.28), 'W = 10 m')
    F.dim(b, (-0.7, 0.0), (-0.7, mi.H0), 'h₀ = 0.6 m', offset=(0.25, 0.0), ha='left')
    F.dim(b, (-14.0, 0.0), (-14.0, mi.BANK), '+2 m')
    F.note(b, -10.6, 1.25, T('← 北(内岸側 n > 0)', '← north (inner side, n > 0)'), ha='left', va='center')
    F.note(b, -1.4, 0.85, T('南(外岸側)→', 'south (outer side) →'), ha='right', va='center')
    b.set_xlim(-16.0, 0.0)
    b.set_ylim(-0.5, 2.5)
    b.set_xlabel('y (m)')
    b.set_ylabel(T('河床からの高さ (m)', 'height above the bed (m)'))
    b.set_title(T('(b) 横断(直線部 x = 30.5 m。下流を向いて見る)',
                  '(b) Cross-section (straight reach, x = 30.5 m, looking downstream)'))

    # (c) 流砂の向き: t̂ + r n̂ − γ∇z(湾曲の 1 点。外岸が深くなった後、平衡の前)
    rc = 4.0
    th = np.linspace(-0.62, 0.62, 80)
    for rr in (rc - 1.2, rc + 1.2):
        c.plot(rr * np.sin(th), rr * np.cos(th) - rc, color=F.GROUND_LINE, lw=1.0)
    c.plot(rc * np.sin(th), rc * np.cos(th) - rc, color=F.TEXT2, lw=0.7, ls=(0, (4, 3)))
    F.note(c, -1.75, -1.25, T('内岸', 'inner bank'), ha='center', va='top')
    F.note(c, -1.75, 1.05, T('外岸', 'outer bank'), ha='center', va='bottom')
    p = np.array([0.0, 0.0])
    vt, vr, vg = np.array([1.6, 0.0]), np.array([0.0, -0.75]), np.array([0.0, 0.38])
    for v, col, lw in ((vt, F.THEORY, 1.6), (vr, F.SERIES[0], 1.6), (vg, F.SERIES[1], 1.6)):
        c.annotate('', xy=p + v, xytext=p, arrowprops=dict(arrowstyle='-|>', color=col, lw=lw, shrinkA=0, shrinkB=0))
    vs = vt + vr + vg
    c.annotate('', xy=p + vs, xytext=p, arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=1.0, ls=(0, (3, 2)),
                                                        shrinkA=0, shrinkB=0))
    c.plot(*p, marker='o', ms=4, color=F.TEXT, zorder=5)
    F.label(c, 1.68, 0.0, T('t̂(流向)', 't̂ (flow)'), ha='left', va='center')
    F.label(c, 0.1, -0.78, T('r n̂(二次流。内岸へ)', 'r n̂ (secondary flow, inward)'), ha='left', va='center')
    F.label(c, 0.1, 0.42, T('−γ∇z(斜面を下る。外岸へ)', '−γ∇z (down the slope, outward)'), ha='left',
            va='center')
    F.label(c, 1.68, -0.42, T('合成の向き', 'resulting direction'), ha='left', va='center')
    F.note(c, 4.0, -0.9, T('平衡では横断の成分が\n打ち消し合う: ∂z/∂n = r/γ', 'at equilibrium the transverse\n'
                            'parts cancel: ∂z/∂n = r/γ'), ha='right', va='top')
    c.set_xlim(-2.6, 4.0)
    c.set_ylim(-1.95, 1.4)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(c) 流砂の向き(補正あり。外岸が深くなった後)', '(c) Bed-load direction (with the correction)'))
    F.save(fig, 'setup.webp')


def transverse(dz, s, n, edges):
    m = (s >= S_LO) & (s <= S_HI)
    nn, vv = n[m], dz[m]
    mid = 0.5 * (edges[:-1] + edges[1:])
    prof = np.array([vv[(nn >= a) & (nn < b)].mean() for a, b in zip(edges[:-1], edges[1:])])
    outer, inner = vv[nn <= 0].mean(), vv[nn > 0].mean()
    return mid, prof, outer, inner


def result():
    fig = F.plt.figure(figsize=(11.4, 4.6))
    gs = fig.add_gridspec(2, 4, width_ratios=[1.0, 1.0, 0.12, 1.35], height_ratios=[1.0, 0.045],
                          wspace=0.1, hspace=0.42)
    axm = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])]
    cax = fig.add_subplot(gs[1, 0:2])
    c = fig.add_subplot(gs[:, 3])
    s, n = geometry('left')
    lim = 0.3
    im = None
    for ax, tag, name in ((axm[0], 'left_on', T('(a) 補正あり(left_on)', '(a) With the correction (left_on)')),
                          (axm[1], 'left_off', T('(b) 補正なし(left_off)', '(b) Without (left_off)'))):
        dz = dz_of(tag)
        show = np.where(np.isnan(s), np.nan, dz)
        ax.imshow(np.ones_like(dz), cmap=F.matplotlib.colors.ListedColormap([F.HIGH]),
                  extent=[0, mi.NX, 0, mi.NY], origin='upper')
        im = ax.imshow(show, cmap='RdBu_r', vmin=-lim, vmax=lim, extent=[0, mi.NX, 0, mi.NY], origin='upper',
                       interpolation='nearest')
        for sv in (S_LO, S_HI):
            ang = -math.pi / 2 + (sv - mi.S_ARC0) / mi.R
            r0, r1 = mi.R - mi.W / 2 - 0.5, mi.R + mi.W / 2 + 0.5
            ax.plot([XC + r0 * math.cos(ang), XC + r1 * math.cos(ang)],
                    [YC + r0 * math.sin(ang), YC + r1 * math.sin(ang)], color=F.TEXT, lw=0.8)
        th = np.linspace(-math.pi / 2, 0.0, 80)
        ax.plot(XC + mi.R * np.cos(th), YC + mi.R * np.sin(th), color=F.TEXT2, lw=0.6, ls=(0, (4, 3)))
        ax.set_xlim(40, mi.NX)
        ax.set_ylim(0, mi.NY)
        ax.set_aspect('equal')
        ax.set_xlabel('x (m)')
        ax.set_title(name)
    axm[0].set_ylabel('y (m)')
    axm[1].set_yticklabels([])
    F.note(axm[0], 41.5, 49.5, T('600 s 後\n点線: 中心線\n実線: 集計区間の端', 'after 600 s\ndotted: centreline\n'
                                 'solid: ends of the arc'), ha='left', va='top')
    cb = fig.colorbar(im, cax=cax, extend='both', orientation='horizontal')
    cb.set_label(T('Δz (m)  青: 洗掘、赤: 堆積', 'Δz (m)  blue: scour, red: deposition'))
    cb.outline.set_visible(False)

    # (c) 円弧区間の横断分布(1 m の帯の平均)と、判定の外岸側・内岸側の平均
    edges = np.arange(-5.0, 5.01, 1.0)
    c.axhline(0.0, color=F.TEXT2, lw=0.6)
    names = (T('補正あり', 'with the correction'), T('補正なし(対照)', 'without (control)'))
    crit = (T('判定 < −%.2f' % CONTRAST, 'criterion < −%.2f' % CONTRAST), T('判定 > 0', 'criterion > 0'))
    short = ('with', 'without')
    for k, tag in enumerate(('left_on', 'left_off')):
        dz = dz_of(tag)
        mid, prof, outer, inner = transverse(dz, s, n, edges)
        col = F.SERIES[k]
        c.plot(mid, prof, color=col, lw=1.6, marker='o', ms=5, mec='white', label=names[k])
        c.plot([-5, 0], [outer, outer], color=col, lw=1.0, ls=(0, (4, 2)))
        c.plot([0, 5], [inner, inner], color=col, lw=1.0, ls=(0, (4, 2)))
        if k == 0:
            F.note(c, -0.2, outer - 0.005, T('外岸側の平均\n%+.3f m' % outer, 'outer mean\n%+.3f m' % outer),
                   ha='left', va='top')
            F.note(c, 4.9, inner + 0.006, T('内岸側の平均 %+.3f m' % inner, 'inner mean %+.3f m' % inner),
                   ha='left', va='bottom')
        F.label(c, 0.0, -0.100 - 0.017 * k, T('%s: 外岸 − 内岸 = %+.4f m(%s)' % (names[k], outer - inner, crit[k]),
                                              '%s: outer − inner = %+.4f m (%s)' % (short[k], outer - inner, crit[k])),
                ha='center', va='center')
    c.set_xlim(5.4, -5.4)
    c.set_ylim(-0.13, 0.12)
    c.set_xlabel(T('中心線からの距離 n (m)  ← 内岸側 | 外岸側 →', 'distance from the centreline n (m)  '
                   '← inner | outer →'))
    c.set_ylabel(T('円弧区間の平均 Δz (m)', 'mean Δz over the arc (m)'))
    c.set_title(T('(c) 円弧区間の横断分布(1 m ごとの平均)', '(c) Across the arc (1 m bins)'))
    c.legend(loc='upper right')
    F.grid(c)
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
