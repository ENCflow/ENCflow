#!/usr/bin/env python3
"""test/stencil9 の図: 9 点のクリープ・曲率の等方性と壁際の振り替え。

  python3 Fig.py        → figs/setup.webp(配置)・figs/stencil9.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

事前に make(z_*.txt を作る)と ./Run.sh を実行しておく。結果図は save_<構成>/state.dat(倍精度)の z を
Check_stencil9.py と同じ読み方・同じ式で読み、判定と同じ値を描く。
"""
import math
import os
import struct
import sys

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

A, SIG, N, C = 1.0, 2.0, 81, 41            # z_hill2.txt(make_terrain.py)
D = 1.0                                     # creep_d
CA = 100.0                                  # spl_ca
TOL_GAUSS = 5.0e-3
TOL9 = {'creep': 0.3, 'k0': 0.5, 'k2': 0.5}         # 9 点の差の上限 (%)
MIN5 = {'creep': 1.0, 'k0': 2.0, 'k2': 2.0}         # 5 点の差の下限 (%)
JUDGE5 = {'creep': 50, 'k0': 25, 'k2': 25}          # 5 点の対照を判定する r²(もう一方は表示だけ)
PAIRS = [(25.0, (5, 0), (4, 3)), (50.0, (7, 1), (5, 5))]


def read_rec(f):
    n = struct.unpack('<i', f.read(4))[0]
    payload = f.read(n)
    assert struct.unpack('<i', f.read(4))[0] == n, 'record marker mismatch'
    return payload


def read_rle(f, ntot):
    n, nrun = struct.unpack('<2q', read_rec(f))
    assert n == ntot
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


def load_z(tag, nx, ny):
    """save_<tag>/state.dat の z。返り値は z[j-1, i-1]。"""
    with open(os.path.join(HERE, 'save_' + tag, 'state.dat'), 'rb') as f:
        read_rle(f, nx * ny)
        z = read_rle(f, nx * ny)
    return z.reshape(ny, nx)


def load_txt(fn):
    return np.loadtxt(os.path.join(HERE, fn), ndmin=2)


def at(v, i, j):
    return v[j - 1, i - 1]


def iso_values():
    """Check_stencil9.py の hill・splash と同じ式の (diagonal − axis)/ref (%)。"""
    out = {}
    s2 = SIG ** 2 + 2.0 * D * 4.0
    ref_c = lambda r2: A * SIG ** 2 / s2 * math.exp(-r2 / (2.0 * s2))
    for tag, st in (('hill_c5', 5), ('hill_c9', 9)):
        v = load_z(tag, N, N) - 10.0
        for r2, a, b in PAIRS:
            out[('creep', st, r2)] = 100 * (at(v, C + b[0], C + b[1]) - at(v, C + a[0], C + a[1])) / ref_c(r2)
    z0 = load_txt('z_hill2.txt')
    for lc, key, tags in ((0.0, 'k0', (('hill_s5', 5), ('hill_s9', 9))), (2.0, 'k2', (('hill_lc_s5', 5), ('hill_lc_s9', 9)))):
        se2 = SIG ** 2 + lc ** 2
        amp = SIG ** 2 / se2
        ref = lambda r2: amp * math.exp(-r2 / (2 * se2)) * (r2 / se2 ** 2 - 2 / se2)
        for tag, st in tags:
            z = load_z(tag, N, N)
            dzf = at(z0, 11, 11) - at(z, 11, 11)
            kap = ((z0 - z) / dzf - 1.0) / CA
            for r2, a, b in PAIRS:
                out[(key, st, r2)] = 100 * (at(kap, C + b[0], C + b[1]) - at(kap, C + a[0], C + a[1])) / ref(r2)
    return out


def setup():
    fig = F.plt.figure(figsize=(11.0, 4.3))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.15, 0.85, 1.15], wspace=0.25)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])

    # (a) 解像しきれない丘と比べるセル
    z = load_txt('z_hill2.txt') - 10.0
    h = 9
    sub = z[C - 1 - h:C + h, C - 1 - h:C + h]
    im = a.imshow(sub, origin='lower', extent=[-h - 0.5, h + 0.5, -h - 0.5, h + 0.5], cmap='Greys', vmin=0, vmax=1.6,
                  interpolation='nearest')
    cb = fig.colorbar(im, ax=a, shrink=0.7, pad=0.02)
    cb.set_label('z − 10 (m)')
    th = np.linspace(0, 2 * np.pi, 200)
    for r2 in (25, 50):
        a.plot(math.sqrt(r2) * np.cos(th), math.sqrt(r2) * np.sin(th), color=F.TEXT2, lw=0.7, ls=(0, (3, 2)))
    for r2, ax_, dg in PAIRS:
        F.rect(a, ax_[0] - 0.5, ax_[1] - 0.5, 1, 1, 'none', ec=F.SERIES[0], lw=1.6, zorder=4)
        F.rect(a, dg[0] - 0.5, dg[1] - 0.5, 1, 1, 'none', ec=F.SERIES[1], lw=1.6, zorder=4)
        F.rect(a, -ax_[1] - 0.5, ax_[0] - 0.5, 1, 1, 'none', ec=F.SERIES[2], lw=1.2, ls=(0, (2, 1)), zorder=4)
    F.label(a, 5.0, -1.2, '(5, 0)', ha='center', va='top', fontsize=7)
    F.label(a, 7.0, 2.0, '(7, 1)', ha='center', va='bottom', fontsize=7)
    F.label(a, 4.0, 3.6, '(4, 3)', ha='center', va='bottom', fontsize=7)
    F.label(a, 5.6, 5.6, '(5, 5)', ha='left', va='bottom', fontsize=7)
    F.note(a, -8.8, -8.8, T('r² = 25・50 の円(破線)\n青: 格子軸寄り  橙: 斜め\n緑の点線: 対称の確認',
                            'circles r² = 25, 50 (dashed)\nblue: near axis  orange: diagonal\ngreen dotted: symmetry'),
           ha='left', va='bottom', color=F.TEXT, bbox=dict(fc='white', ec='none', alpha=0.85, pad=1.5))
    a.set_xlim(-h - 0.5, h + 0.5)
    a.set_ylim(-h - 0.5, h + 0.5)
    a.set_aspect('equal')
    a.set_xlabel(T('i − 41(セル)', 'i − 41 (cells)'))
    a.set_ylabel(T('j − 41(セル)', 'j − 41 (cells)'))
    a.set_title(T('(a) σ = 2Δ の丘と比べるセル', '(a) σ = 2Δ hill and compared cells'))

    # (b) 9 点の重み
    for q in range(3):
        for r in range(3):
            F.rect(b, q, r, 1, 1, F.GROUND if (q, r) == (1, 1) else '#f4f1ea', ec=F.TEXT2, lw=0.6)
    wa, wd = 2.0 / 3.0, 1.0 / 6.0
    F.links(b, 1.5, 1.5, d=1.0, widths={k: (wa if len(k) == 1 else wd) / wd * 0.45 for k in
                                         ('E', 'N', 'W', 'S', 'NE', 'NW', 'SW', 'SE')})
    F.label(b, 2.55, 1.58, '2/3', ha='center', va='bottom')
    F.label(b, 2.55, 2.58, '1/6', ha='center', va='bottom')
    F.note(b, 1.5, -0.15, T('重み × Δ²(d = 1/3)\n軸 1 − d = 2/3、斜め d/2 = 1/6\n5 点(d = 0): 軸 1、斜め 0',
                            'weight × Δ² (d = 1/3)\naxis 1 − d = 2/3, diagonal d/2 = 1/6\n5-point (d = 0): axis 1, diagonal 0'),
           ha='center', va='top', color=F.TEXT)
    b.set_xlim(-0.3, 3.3)
    b.set_ylim(-1.6, 3.2)
    b.set_aspect('equal')
    b.axis('off')
    b.set_title(T('(b) 9 点のラプラシアン', '(b) 9-point Laplacian'))

    # (c) 幅 1 セルの帯: 塞がれた斜めの配分の振り替え
    for r in range(3):
        F.rect(c, 1, r, 1, 1, F.GROUND, ec='white', lw=1.2)
        for q in (0, 2):
            F.rect(c, q, r, 1, 1, 'white', ec=F.GRID, lw=0.8, hatch='xx')
    F.links(c, 1.5, 1.5, d=1.0, blocked={'E', 'W', 'NE', 'NW', 'SE', 'SW'})
    F.label(c, 0.5, 2.5, T('壁', 'wall'), ha='center', va='center')
    F.label(c, 2.5, 2.5, T('壁', 'wall'), ha='center', va='center')
    F.note(c, 3.25, 2.9,
           T('塞がれた斜め d/2 を\n同じ界面の南北の\n軸エッジへ振り替え\n(軸の通過幅\n1 − d → 1)',
             'blocked diagonal d/2\nmoved to the N–S axis\nedge of the same face\n(axis width\n1 − d → 1)'),
           ha='left', va='top', color=F.TEXT)
    F.note(c, 1.5, -0.15, T('幅 1 セルの帯(幅 3 も同様)', 'strip 1 cell wide (width 3 likewise)'),
           ha='center', va='top', color=F.TEXT)
    c.set_xlim(-0.1, 6.2)
    c.set_ylim(-0.7, 3.2)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(c) 帯の壁際の振り替え', '(c) Reassignment at the walls of a strip'))
    F.save(fig, 'setup.webp')


def result():
    v = iso_values()
    fig, axs = F.figure(2, 2, width=11.0, height=7.6)
    fig.subplots_adjust(hspace=0.42, wspace=0.25)
    a, b, c, d = axs.ravel()
    groups = [('creep', T('クリープ', 'creep')), ('k0', T('曲率 ℓ = 0', 'curvature ℓ = 0')),
              ('k2', T('曲率 ℓ = 2 m', 'curvature ℓ = 2 m'))]
    w = 0.36
    for ax, st in ((a, 5), (b, 9)):
        for g, (key, name) in enumerate(groups):
            for m, r2 in enumerate((25, 50)):
                x = g + (m - 0.5) * (w + 0.04)
                val = v[(key, st, r2)]
                judged = (st == 9) or (JUDGE5[key] == r2)
                ax.bar(x, val, width=w, color=F.SERIES[m], alpha=1.0 if judged else 0.35,
                       hatch=None if judged else '///', ec=F.SERIES[m], lw=0.6,
                       label=('r² = %d' % r2) if g == 0 else None)
                F.note(ax, x, val, ' %+.2f' % val if st == 5 else ' %+.3f' % val, ha='center',
                       va='bottom' if val >= 0 else 'top', color=F.TEXT, fontsize=7)
            lim = TOL9[key] if st == 9 else MIN5[key]
            x0, x1 = g - 0.45, g + 0.45
            if st == 9:
                ax.fill_between([x0, x1], -lim, lim, color=F.BAND, lw=0, zorder=0,
                                label=T('許容(9 点)', 'tolerance (9-point)') if g == 0 else None)
            else:
                for s in (-1, 1):
                    ax.plot([x0, x1], [s * lim] * 2, color=F.THEORY, lw=0.9, ls=(0, (3, 2)),
                            label=T('下限 |差| > 1 %・2 %', 'lower bound |diff.| > 1 %, 2 %') if (g == 0 and s == 1) else None)
        ax.axhline(0, color=F.TEXT2, lw=0.6)
        ax.set_xticks(range(3))
        ax.set_xticklabels([n for _, n in groups])
        ax.set_xlim(-0.55, 2.55)
        F.grid(ax, axis='y')
        ax.set_ylabel(T('(斜め − 軸寄り) / 解析値 (%)', '(diagonal − axis) / analytic (%)'))
    a.set_ylim(-17, 6)
    b.set_ylim(-0.7, 0.7)
    hd = [Patch(fc=F.SERIES[0], ec=F.SERIES[0], label='r² = 25'), Patch(fc=F.SERIES[1], ec=F.SERIES[1], label='r² = 50'),
          Patch(fc='white', ec=F.TEXT2, hatch='///', label=T('判定しない値', 'not judged')),
          Line2D([], [], color=F.THEORY, lw=0.9, ls=(0, (3, 2)), label=T('下限 |差| > 1 %・2 %', 'lower bound |diff.| > 1 %, 2 %'))]
    a.legend(handles=hd, loc='lower left', fontsize=7.5)
    b.legend(loc='lower left', fontsize=7.5, ncol=3)
    a.set_title(T('(a) 5 点(d = 0、対照): 格子の向きの差', '(a) 5-point (d = 0, control): grid-direction difference'))
    b.set_title(T('(b) 9 点(d = 1/3): 格子の向きの差', '(b) 9-point (d = 1/3): grid-direction difference'))

    # (c) 帯の減衰
    kk = math.pi / 40.0
    lam = D * 2.0 * (1.0 - math.cos(kk))
    gex = (1.0 - lam * 0.1) ** 1000
    jj = np.arange(1, 41)
    z0 = np.cos(np.pi * (jj - 0.5) / 40.0)
    c.plot(jj, z0, color=F.TEXT2, lw=0.9, label=T('初期 z₀', 'initial z₀'))
    c.plot(jj, gex * z0, color=F.THEORY, lw=1.0, label=T('厳密な離散解 (1 − λΔt)^N', 'exact discrete (1 − λΔt)^N'))
    for nx, rr, ls in ((1, 1 - 1 / 3., (0, (4, 2))), (3, (2 * (1 - 1 / 6.) + 1) / 3, (0, (1, 1.5)))):
        c.plot(jj, (1.0 - lam * 0.1 * rr) ** 1000 * z0, color=F.TEXT2, lw=0.8, ls=ls,
               label=T('振り替えなし(幅 %d、%.3f 倍)' % (nx, rr), 'no reassignment (width %d, ×%.3f)' % (nx, rr)))
    errs = []
    for m, nx in enumerate((1, 3)):
        zz = load_z('strip%d_c9' % nx, nx, 40)
        z0t = load_txt('z_strip%d.txt' % nx)
        mask = np.abs(z0t) > 1e-3
        errs.append(np.max(np.abs(zz[mask] / z0t[mask] - gex) / gex))
        c.plot(jj[::2] + 0.25 * m, zz[::2, 0], 'o', ms=4.5, mfc='none', mec=F.SERIES[m], mew=1.1,
               label=T('計算 幅 %d(相対差 %.1e)' % (nx, errs[-1]), 'computed width %d (rel. diff. %.1e)' % (nx, errs[-1])))
    c.set_xlim(0, 41)
    c.set_ylim(-1.05, 1.25)
    c.set_xlabel(T('セル j(帯に沿って、m)', 'cell j (along the strip, m)'))
    c.set_ylabel('z (m)')
    c.legend(loc='lower left', fontsize=7)
    F.grid(c)
    c.set_title(T('(c) 帯の cos モードの 100 s 後', '(c) Cosine mode of the strips after 100 s'))

    # (d) よく解像した丘の解析解との差
    zg = load_z('gauss_c9', 101, 101)
    I, J = np.meshgrid(np.arange(1, 102), np.arange(1, 102))
    s2 = 100.0 + 2.0 * D * 50.0
    ana = 100.0 / s2 * np.exp(-((I - 51) ** 2 + (J - 51) ** 2) / (2.0 * s2))
    err = np.abs(zg - ana)
    r = np.hypot(I - 51, J - 51)
    wall = (I == 1) | (I == 101) | (J == 1) | (J == 101)
    F.band(d, 1e-8, TOL_GAUSS, label=T('許容 < 5e-3 m', 'tolerance < 5e-3 m'))
    d.plot(r[~wall], err[~wall], '.', ms=1.5, color=F.SERIES[0], label=T('内部のセル', 'interior cells'))
    d.plot(r[wall], err[wall], '.', ms=2.5, color=F.SERIES[1], label=T('壁に接するセル', 'cells next to the wall'))
    k = np.unravel_index(err.argmax(), err.shape)
    F.note(d, r[k] - 1, err[k] * 1.3, T('最大 %.2e m\n(%d, %d)' % (err[k], I[k], J[k]),
                                        'max %.2e m\n(%d, %d)' % (err[k], I[k], J[k])),
           ha='right', va='bottom', color=F.TEXT)
    F.note(d, 1.5, err[50, 50] * 1.4, T('中心 %+.2e m' % (zg[50, 50] - ana[50, 50]),
                                        'centre %+.2e m' % (zg[50, 50] - ana[50, 50])),
           ha='left', va='bottom', color=F.TEXT)
    d.set_yscale('log')
    d.set_ylim(1e-8, 2e-2)
    d.set_xlim(0, 72)
    d.set_xlabel(T('中心からの距離 r (m)', 'distance from the centre r (m)'))
    d.set_ylabel(r'$|z - z_{ana}|$ (m)')
    d.legend(loc='lower right', fontsize=7.5, frameon=True, facecolor='white', edgecolor='none', framealpha=1.0)
    F.grid(d)
    d.set_title(T('(d) よく解像した丘(σ = 10Δ)の 50 s 後', '(d) Well-resolved hill (σ = 10Δ) after 50 s'))
    F.save(fig, 'stencil9.webp')
    for key, _ in groups:
        print(key, ' '.join('%d-point r2=%d: %+.3f %%' % (st, r2, v[(key, st, r2)]) for st in (5, 9) for r2 in (25, 50)))
    print('strip rel. diff: %.2e (width 1), %.2e (width 3); exact %.9f' % (errs[0], errs[1], gex))
    print('gauss: max |err| %.4e at (%d, %d); centre %+.3e' % (err[k], I[k], J[k], zg[50, 50] - ana[50, 50]))


if __name__ == '__main__':
    setup()
    result()
