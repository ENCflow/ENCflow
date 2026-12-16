#!/usr/bin/env python3
"""test/repose の図: 乾いた 45° の砂山が安息角 30° まで崩れる(f_repose)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)から描く。結果図は ./Run.sh の結果(save/state.dat と zinit.txt)を読み、
検定(Check_repose.py)と同じ量(体積の和、軸・対角のエッジの最大勾配、頂上の高さ)を描く。理論の線は、
初期と同じ体積をもつ連続の 30° の円錐(頂上 H₀ (tanφ/tanα)^(2/3))。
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
from make_init import NX, NY, DX, ZTOP, SLOPE0, z_of  # noqa: E402

PHI = 30.0                                    # Check_repose.py・param.txt の安息角
TANP = math.tan(math.radians(PHI))
TOL_SLOPE, MIN_DROP = 1.0e-4, 0.5             # Check_repose.py の許容
H_EQ = ZTOP * (TANP / SLOPE0) ** (2.0 / 3.0)   # 同じ体積の連続の 30° の円錐の頂上
C = NY // 2                                   # 頂上のセル(0 始まりの添字)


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


def final_z():
    with open(os.path.join(HERE, 'save', 'state.dat'), 'rb') as f:
        read_rle(f)
        return read_rle(f).reshape(NY, NX)


def initial_z():
    p = os.path.join(HERE, 'zinit.txt')
    if os.path.exists(p):
        return np.loadtxt(p)
    return np.array([[z_of(i, j) for i in range(1, NX + 1)] for j in range(1, NY + 1)])


def max_slopes(z):
    ax = max(np.abs(np.diff(z, axis=1)).max(), np.abs(np.diff(z, axis=0)).max()) / DX
    dg = max(np.abs(z[1:, 1:] - z[:-1, :-1]).max(), np.abs(z[1:, :-1] - z[:-1, 1:]).max()) / (math.sqrt(2) * DX)
    return ax, dg


def values_map(ax, z, half, title, fmt='%.2f', vmax=ZTOP, fs=7):
    sub = z[C - half:C + half + 1, C - half:C + half + 1]
    ax.imshow(sub, cmap='Oranges', vmin=0, vmax=vmax * 1.25, extent=[-half - 0.5, half + 0.5, -half - 0.5, half + 0.5],
              origin='upper', interpolation='nearest')
    for jj in range(sub.shape[0]):
        for ii in range(sub.shape[1]):
            v = sub[jj, ii]
            txt = '0' if v <= 0 else ((fmt % v) if v >= 0.01 else '%.3f' % v)
            ax.text(ii - half, half - jj, txt, ha='center', va='center', fontsize=fs, color=F.TEXT)
    F.cellgrid(ax, -half - 0.5, half + 0.5, -half - 0.5, half + 0.5, color='white', lw=0.8)
    ax.set_xticks(range(-half, half + 1, 2))
    ax.set_yticks(range(-half, half + 1, 2))
    ax.set_xlabel(T('頂上からのセル数(東 →)', 'cells from the apex (east →)'))
    ax.set_title(title)


def setup():
    fig = F.plt.figure(figsize=(11.0, 3.9))
    gs = fig.add_gridspec(1, 3, width_ratios=[0.85, 1.0, 1.25], wspace=0.28)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])
    z0 = initial_z()

    # (a) 領域の全体
    a.imshow(z0, cmap='Oranges', vmin=0, vmax=ZTOP * 1.25, extent=[0, NX * DX, 0, NY * DX], origin='upper')
    F.rect(a, 0, 0, NX * DX, NY * DX, 'none', ec=F.WALL, lw=2.4, zorder=4)
    F.rect(a, NX / 2 - 4.5, NY / 2 - 4.5, 9, 9, 'none', ec=F.TEXT, lw=0.9, zorder=5)
    F.note(a, NX / 2, NY / 2 - 5.5, T('(b) の範囲', 'area of (b)'), ha='center', va='top')
    F.note(a, 1.5, NY - 1.5, T('四周は壁。水なし', 'walls on all sides; no water'), ha='left', va='top')
    a.set_xlim(0, NX * DX)
    a.set_ylim(0, NY * DX)
    a.set_aspect('equal')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 領域(41 × 41 セル、Δx = 1 m)', '(a) Domain\n(41 × 41 cells, Δx = 1 m)'))

    # (b) 頂上の付近のセルの初期の地盤高
    values_map(b, z0, 4, T('(b) 初期の地盤高 (m)(45° の円錐)', '(b) Initial ground level (m) (45° cone)'))
    b.set_ylabel(T('頂上からのセル数(北 ↑)', 'cells from the apex (north ↑)'))

    # (c) 頂上を通る東西の断面と崩落の規則
    k = np.arange(-6, 7)
    F.section(c, k * DX, z0[C, C + k], zmin=-0.3)
    xr = np.linspace(-H_EQ / TANP, H_EQ / TANP, 3)
    c.plot([-ZTOP / SLOPE0, 0, ZTOP / SLOPE0], [0, ZTOP, 0], color=F.TEXT2, lw=0.9, ls=(0, (2, 2)))
    c.plot(xr, H_EQ - TANP * np.abs(xr), color=F.THEORY, lw=1.0, ls=(0, (5, 3)))
    F.note(c, 1.75, 2.35, T('初期の側面 45°', 'initial flank 45°'), ha='left', va='center')
    F.note(c, 3.1, 0.62, T('安息角 30° の面', 'face at the angle\nof repose 30°'), ha='left', va='center')
    F.dim(c, (-5.0, 0.0), (-5.0, ZTOP), '3 m', offset=(0.0, 0.0))
    F.note(c, -6.4, 4.25, T('規則: 隣のセルとの高さの差が tanφ·d を超えた分 e の\nrelax·e/16 を 1 更新に移す(8 方向。d = Δx・√2 Δx)',
                            'rule: the excess e of the height difference\nto a neighbour over tanφ·d moves by '
                            'relax·e/16\nper update (8 directions; d = Δx, √2 Δx)'), ha='left', va='top', color=F.TEXT)
    c.set_xlim(-6.6, 6.6)
    c.set_ylim(-0.3, 4.35)
    c.set_xlabel(T('頂上からの距離(東西, m)', 'distance from the apex (west–east, m)'))
    c.set_ylabel(T('地盤高 (m)', 'ground level (m)'))
    c.set_title(T('(c) 頂上を通る断面(初期)と規則', '(c) Section through the apex (initial) and the rule'))
    F.save(fig, 'setup.webp')


def result():
    fig = F.plt.figure(figsize=(11.0, 3.9))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.05, 1.05, 1.2], wspace=0.28)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])
    z0, z1 = initial_z(), final_z()
    sax, sdg = max_slopes(z1)
    dsum = sum(sum(float(v) for v in row) for row in (z1 - z0))   # Check_repose.py (1) と同じ順の和

    k = np.arange(-6, 7)
    for ax, dist, prof0, prof1, name in (
            (a, k * DX, z0[C, C + k], z1[C, C + k], T('(a) 頂上を通る東西の断面(軸方向)', '(a) West–east section (axis)')),
            (b, k * math.sqrt(2) * DX, np.array([z0[C + q, C + q] for q in k]),
             np.array([z1[C + q, C + q] for q in k]), T('(b) 頂上を通る対角の断面', '(b) Diagonal section'))):
        F.section(ax, dist, prof1, zmin=-0.3)
        xs, zs0 = F.steps(dist, prof0)
        ax.plot(xs, zs0, color=F.TEXT2, lw=1.0, ls=(0, (2, 2)), label=T('初期', 'initial'))
        rr = np.linspace(-H_EQ / TANP, H_EQ / TANP, 3)
        ax.plot(rr, H_EQ - TANP * np.abs(rr), color=F.THEORY, lw=1.1, ls=(0, (5, 3)),
                label=T('同じ体積の 30° の円錐(頂上 %.3f m)' % H_EQ, 'equal-volume 30° cone (apex %.3f m)' % H_EQ))
        ax.plot([], [], color=F.GROUND_LINE, lw=1.2, label=T('60 s 後(計算)', 'after 60 s (computed)'))
        ax.axhline(ZTOP - MIN_DROP, color=F.TEXT2, lw=0.7, ls=(0, (1, 2)))
        F.note(ax, dist[-1] - 0.15, ZTOP - MIN_DROP + 0.04, T('判定 3: 頂上 < %.1f m' % (ZTOP - MIN_DROP),
                                                             'criterion 3:\napex < %.1f m' % (ZTOP - MIN_DROP)),
               ha='right', va='bottom', fontsize=7.5)
        ax.set_xlim(dist[0], dist[-1])
        ax.set_ylim(-0.3, 3.4)
        ax.set_ylabel(T('地盤高 (m)', 'ground level (m)'))
        ax.set_title(name)
        ax.legend(loc='upper left', fontsize=7)
        F.grid(ax)
    a.set_xlabel(T('頂上からの距離 (m)', 'distance from the apex (m)'))
    b.set_xlabel(T('頂上からの距離(対角, m)', 'distance from the apex (diagonal, m)'))
    F.note(a, 0.25, z1[C, C] + 0.05, '%.3f m' % z1[C, C], ha='left', va='bottom', color=F.TEXT)

    values_map(c, z1, 4, T('(c) 60 s 後の地盤高 (m)', '(c) Ground level after 60 s (m)'), fs=6.3)
    c.set_ylabel(T('頂上からのセル数(北 ↑)', 'cells from the apex (north ↑)'))
    F.note(c, 4.6, -6.1, T('最大勾配: 軸 %.7f、対角 %.7f\ntan30° = %.7f(判定 2 は + 1e-4 まで)\nΣ(z − z₀) = %.1e m'
                          % (sax, sdg, TANP, dsum),
                          'largest slope: axis %.7f, diagonal %.7f\ntan30° = %.7f (criterion 2 allows + 1e-4)\n'
                          'Σ(z − z₀) = %.1e m' % (sax, sdg, TANP, dsum)),
           ha='right', va='top', color=F.TEXT)
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
