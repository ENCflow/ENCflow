#!/usr/bin/env python3
"""test/wetlw の図: 湿潤侵食の剥離深の横方向拡散 wet_lw(構成 0: なし、構成 l: ℓ_w = 3 m)。

  python3 Fig.py        → figs/setup.webp(配置と核)・figs/wetlw.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param_*.txt の値(水の山の形は src/user_initial.f90 の initial_wave_hump)と、m_geomorph_wash の init_wetlw と
同じ核(5 点の平滑化を N = 4(ℓ_w/Δ)² 回、重み w = min(1/8, ℓ_w²/(2NΔ²)))から描く。結果図は ./Run.sh の結果
save_0_serial/・save_l_serial/ の state.dat(Run.sh が save_0/・save_l/ を複製したもの)を読み、判定の値を
Check_spread.py・../suspend/Check_suspend.py と同じ式で計算する。構成 0 の侵食深に同じ核を後から掛けたものも
描く(構成 l の流れは構成 0 とわずかに違い、沈降は核で配らないので、厳密には一致しない)。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, os.path.join(HERE, '..', 'suspend'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_suspend as C  # noqa: E402

MOUND_L, MOUND_A = 30.0, 1.0    # 水の山: 直径 30 m、高さ 1 m(user_initial.f90 の ll = 30、2 hh = 1)
DX = 1.0                        # lx / nx


def nml(key, path):
    with open(os.path.join(HERE, path), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*([^!\s]+)' % re.escape(key), line)
            if m:
                return float(m.group(1).strip("'\""))
    raise KeyError(key)


LW = nml('wet_lw', 'param_l.txt')
H0, TT = nml('h0', 'param_l.txt'), nml('tt', 'param_l.txt')
NSM = max(1, int(round(4.0 * (LW / DX) ** 2)))
WS = min(0.125, LW ** 2 / (2.0 * NSM * DX ** 2))


def smooth(e, n=NSM, w=WS):
    """spread_wet と同じ 5 点の平滑化(無効な近傍 = 領域外は自セルの値で鏡像)。"""
    for _ in range(n):
        p = np.pad(e, 1, mode='edge')
        e = (1.0 - 4.0 * w) * e + w * (p[1:-1, 2:] + p[1:-1, :-2] + p[2:, 1:-1] + p[:-2, 1:-1])
    return e


def rough(d):
    """Check_spread.py の格子規模の凹凸: 内部セルの 5 点ラプラシアンの 2 乗和。"""
    return float((((4.0 * d[1:-1, 1:-1] - d[1:-1, :-2] - d[1:-1, 2:] - d[:-2, 1:-1] - d[2:, 1:-1])) ** 2).sum())


def mound(x, y):
    r = np.hypot(x - C.NX / 2.0, y - C.NY / 2.0)
    return np.where(r < MOUND_L / 2, MOUND_A / 2 * (np.cos(2 * np.pi * r / MOUND_L) + 1.0), 0.0)


# ---------------------------------------------------------------- 配置図
def setup():
    fig = F.plt.figure(figsize=(11.0, 3.9))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.85, 1.45], wspace=0.25)
    a, b, c = (fig.add_subplot(gs[0, k]) for k in range(3))

    # (a) 平面
    F.rect(a, 0, 0, C.NX, C.NY, F.WATER, zorder=1)
    th = np.linspace(0, 2 * np.pi, 200)
    for rr in (MOUND_L / 2, MOUND_L / 4):
        a.fill(C.NX / 2 + rr * np.cos(th), C.NY / 2 + rr * np.sin(th), color=F.WATER_LINE, alpha=0.35, lw=0, zorder=2)
    a.plot([0, C.NX, C.NX, 0, 0], [0, 0, C.NY, C.NY, 0], color=F.WALL, lw=3.0, zorder=5)
    a.plot([0, C.NX], [C.NY / 2, C.NY / 2], color=F.TEXT2, lw=0.9, ls=(0, (4, 3)), zorder=4)
    F.label(a, 3, C.NY / 2 + 3, T('中央行', 'central row'), ha='left', va='bottom')
    F.label(a, C.NX / 2, C.NY / 2 - MOUND_L / 2 - 3, T('水の山 +1 m\n(半径 15 m)', 'water mound +1 m\n(radius 15 m)'),
            ha='center', va='top')
    F.label(a, C.NX / 2, 86, T('一様な雨 50 mm/h', 'uniform rain 50 mm/h'), ha='center')
    F.note(a, C.NX / 2, 104, T('四周は壁', 'walls on all sides'), ha='center', va='bottom')
    F.dim(a, (0, -9), (C.NX, -9), '%d m' % C.NX)
    a.set_xlim(-4, C.NX + 4)
    a.set_ylim(-15, C.NY + 9)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面(test/wash と同じ)', '(a) Plan (same as test/wash)'))

    # (b) 中央行の断面
    xc = np.arange(C.NX) + 0.5
    eta = H0 + mound(xc, np.full_like(xc, C.NY / 2.0))
    zmin = F.section(b, xc, np.zeros_like(xc), eta, zmin=-0.45, cells=False)
    for xw in (0.0, float(C.NX)):
        b.plot([xw, xw], [zmin, 2.05], color=F.WALL, lw=3.0, zorder=6)
    for x in np.linspace(4, 97, 24):
        b.plot([x, x - 0.04 * 4], [1.88, 1.72], color=F.WATER_LINE, lw=0.8, zorder=6)
    F.note(b, 72, 1.93, T('雨 50 mm/h', 'rain 50 mm/h'), ha='center', va='bottom', color=F.TEXT)
    F.dim(b, (12, 0), (12, H0), 'h₀ = %.1f m' % H0, offset=(7.5, 0))
    F.dim(b, (C.NX / 2 + 4, H0), (C.NX / 2 + 4, H0 + MOUND_A), '+1 m', offset=(4.5, 0))
    F.label(b, C.NX / 2, -0.24, T('可動層 sd₀ = %g m、空隙率 λ = %.1f、z₀ = 0、n = 0.03' % (C.SD0, C.PORO),
                                 'erodible layer sd₀ = %g m, λ = %.1f, z₀ = 0, n = 0.03' % (C.SD0, C.PORO)),
            ha='center', va='center', bbox=None, fontsize=7.5)
    b.set_xlim(-3, C.NX + 3)
    b.set_ylim(zmin, 2.15)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 中央行の断面(t = 0)。%g s まで計算する' % TT, '(b) Central-row section (t = 0); run for %g s' % TT))

    # (c) 構成 l の核: 1 セルの剥離深をどう配るか
    n = 31
    e = np.zeros((n, n))
    e[n // 2, n // 2] = 1.0
    k = smooth(e)
    xs = np.arange(n) - n // 2
    xx, yy = np.meshgrid(xs, xs)
    g = np.exp(-(xx ** 2 + yy ** 2) / (2.0 * LW ** 2)) / (2.0 * np.pi * LW ** 2) * DX ** 2
    xs_s, ks = F.steps(xs.astype(float), k[n // 2])
    c.fill_between(xs_s, 0, ks, color=F.SERIES[0], alpha=0.25, lw=0)
    c.plot(xs_s, ks, color=F.SERIES[0], lw=1.2,
           label=T('離散の核\n(%d パス、w = %.3f。中心 %.4f)' % (NSM, WS, k[n // 2, n // 2]),
                   'discrete kernel\n(%d passes, w = %.3f; centre %.4f)' % (NSM, WS, k[n // 2, n // 2])))
    xf = np.linspace(-15, 15, 301)
    c.plot(xf, np.exp(-xf ** 2 / (2.0 * LW ** 2)) / (2.0 * np.pi * LW ** 2) * DX ** 2, color=F.THEORY, lw=0.9,
           ls=(0, (4, 2)), label=T('ガウス核 σ = ℓ_w\n(中心 %.4f)' % g[n // 2, n // 2],
                                   'Gaussian, σ = ℓ_w\n(centre %.4f)' % g[n // 2, n // 2]))
    F.dim(c, (0, 0.0205), (LW, 0.0205), 'ℓ_w = %g m' % LW)
    c.axvspan(-0.5, 0.5, color=F.WINDOW, lw=0, zorder=0)
    F.note(c, 0.7, 0.0005, T('源セル', 'source cell'), va='bottom')
    c.set_xlim(-15, 15)
    c.set_ylim(0, 0.030)
    c.set_xlabel(T('源セルからの距離 (m)(中央の行)', 'distance from the source cell (m), central row'))
    c.set_ylabel(T('配る割合(セルあたり)', 'share per cell'))
    c.set_title(T('(c) 構成 l の核(ℓ_w = %g m)' % LW, '(c) Kernel of configuration l (ℓ_w = %g m)' % LW))
    c.legend(loc='upper right', fontsize=7)
    F.grid(c)
    F.save(fig, 'setup.webp')
    return k


# ---------------------------------------------------------------- 結果
def result():
    sts = [[np.array(a).reshape(C.NY, C.NX) for a in C.read_state(os.path.join(HERE, d), C.NX * C.NY)]
           for d in ('save_0_serial', 'save_l_serial')]
    dz0, dzl = -(sts[0][1] - C.Z0), -(sts[1][1] - C.Z0)
    dzk = smooth(dz0)
    r0, rl = rough(dz0), rough(dzl)
    cons = []
    for st in sts:
        h, z, hrs, hg, sd, hs = st
        cons.append((sum(hs.ravel().tolist()) + (1.0 - C.PORO) * sum((z - C.Z0).ravel().tolist()),
                     np.abs((sd - C.SD0) - (z - C.Z0)).max()))

    fig = F.plt.figure(figsize=(11.0, 8.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1.0], hspace=0.36, wspace=0.40)
    a, b = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
    c, d = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
    ext = (0, C.NX, 0, C.NY)
    vmax = dz0.max() * 1e3
    for ax, fld, ttl in ((a, dz0, T('(a) 構成 0(wet_lw なし)の侵食深', '(a) Erosion depth, configuration 0 (no wet_lw)')),
                         (b, dzl, T('(b) 構成 l(ℓ_w = %g m)の侵食深' % LW,
                                    '(b) Erosion depth, configuration l (ℓ_w = %g m)' % LW))):
        im = ax.imshow(np.maximum(fld, 0.0) * 1e3, origin='upper', extent=ext, cmap='Oranges', vmin=0.0, vmax=vmax,
                       interpolation='nearest')
        cb = fig.colorbar(im, ax=ax, shrink=0.86, pad=0.02)
        cb.set_label(T('侵食深 z₀ − z (mm)', 'erosion depth z₀ − z (mm)'))
        ax.plot([0, C.NX], [C.NY / 2, C.NY / 2], color=F.TEXT2, lw=0.7, ls=(0, (4, 3)))
        ax.set_xlabel('x (m)')
        ax.set_ylabel('y (m)')
        ax.set_title(ttl)
    F.note(a, 2, 3, T('同じ色の目盛り。t = %g s' % TT, 'same colour scale; t = %g s' % TT), color=F.TEXT)

    # (c) 中央行の断面
    xc = np.arange(C.NX) + 0.5
    jc = C.NY // 2
    c.plot(xc, dz0[jc] * 1e3, color=F.SERIES[0], lw=1.3, label=T('構成 0', 'configuration 0'))
    c.plot(xc, dzl[jc] * 1e3, color=F.SERIES[1], lw=1.3, label=T('構成 l', 'configuration l'))
    c.plot(xc, dzk[jc] * 1e3, color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
           label=T('構成 0 に核を後から掛けたもの', 'configuration 0 smoothed afterwards by the kernel'))
    c.set_xlim(0, C.NX)
    c.set_ylim(0, 7.8)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('侵食深 (mm)', 'erosion depth (mm)'))
    c.set_title(T('(c) 中央行の侵食深(t = %g s)' % TT, '(c) Erosion depth along the central row (t = %g s)' % TT))
    c.legend(loc='upper left', fontsize=7.5)
    F.grid(c)

    # (d) Check_spread.py の比(構成 l / 構成 0)
    items = [(rl / r0, (0.0, 0.5), T('(1) 格子規模の凹凸\nR_l / R_0 < 0.5', '(1) grid-scale roughness\nR_l / R_0 < 0.5')),
             (dzl.max() / dz0.max(), (0.0, 1.0), T('(2) 最大侵食深の比\n< 1', '(2) ratio of the largest\nerosion depth < 1')),
             (dzl.sum() / dz0.sum(), (0.5, 2.0), T('(3) 総侵食量の比\n0.5〜2', '(3) ratio of the total\nerosion 0.5–2'))]
    for k, (v, (lo, hi), name) in enumerate(items):
        y = len(items) - 1 - k
        F.rect(d, max(lo, 0.05), y - 0.3, hi - max(lo, 0.05), 0.6, F.BAND, zorder=0)
        for xb in (lo, hi):
            if xb > 0.05:
                d.plot([xb, xb], [y - 0.34, y + 0.34], color=F.THEORY, lw=1.0)
        d.plot([v], [y], marker='o', ms=7, color=F.SERIES[0], mec='white', mew=0.6, ls='none')
        F.note(d, v, y + 0.36, '%.3f' % v, ha='center', va='bottom', color=F.TEXT)
    pr = rough(dzk) / r0
    d.plot([pr], [2], marker='x', ms=7, mew=1.4, color=F.THEORY, ls='none')
    F.note(d, pr, 1.56, T('× 核を後から掛けた予測 %.3f' % pr, '× kernel applied afterwards %.3f' % pr), ha='center',
           va='center')
    F.note(d, 0.055, -0.62, T('保存則(両構成): 固体総量 %.1f・%.1f、共動更新 %.1e・%.1e m'
                              % (cons[0][0], cons[1][0], cons[0][1], cons[1][1]),
                              'conservation (both): total solids %.1f, %.1f; co-update %.1e, %.1e m'
                              % (cons[0][0], cons[1][0], cons[0][1], cons[1][1])), va='center', color=F.TEXT)
    d.set_xscale('log')
    d.set_xlim(0.05, 3.0)
    d.set_ylim(-0.85, len(items) - 0.3)
    d.set_yticks(range(len(items)))
    d.set_yticklabels([it[2] for it in items][::-1], fontsize=8)
    d.set_xlabel(T('構成 l / 構成 0', 'configuration l / configuration 0'))
    d.set_title(T('(d) Check_spread.py の判定。灰色が合格の範囲', '(d) Checks of Check_spread.py; grey = pass region'))
    F.grid(d, 'x')
    F.save(fig, 'wetlw.webp')
    print('roughness %.4e / %.4e (ratio %.4f, kernel prediction %.4f); max %.4e / %.4e (ratio %.4f); total ratio %.4f'
          % (r0, rl, rl / r0, pr, dz0.max(), dzl.max(), dzl.max() / dz0.max(), dzl.sum() / dz0.sum()))
    print('conservation', cons)
    print('max |dzl - K dz0| = %.3e (%.2f %% of max dzl); centre dz0 %.3e dzl %.3e'
          % (np.abs(dzl - dzk).max(), 100 * np.abs(dzl - dzk).max() / dzl.max(), dz0[jc, jc], dzl[jc, jc]))


def main():
    setup()
    if all(os.path.exists(os.path.join(HERE, d, 'state.dat')) for d in ('save_0_serial', 'save_l_serial')):
        result()
    else:
        print('state.dat of save_0_serial/ or save_l_serial/ not found: run ./Run.sh first')


if __name__ == '__main__':
    main()
