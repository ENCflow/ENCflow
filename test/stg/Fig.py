#!/usr/bin/env python3
"""test/stg の図: STG 格子(旧互換)の閉じた斜面の雨。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)から描く。結果図は ./Run.sh の結果(result_stg/ の float32 の bil と Log.txt)を
読み、検定(Check_stg.py)と同じ量(計算するセルの水量、外周、東端と西端の列の平均水深)を描く。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import NX, NY, DX, S0, WALL, P, TT, SEA_I, SEAWALL0, POND_I, POND_J  # noqa: E402
from Check_stg import TOL  # noqa: E402

RES = os.path.join(HERE, 'result_stg')
NC = (NX - 2) * (NY - 2)                         # 計算するセルの数(外周の 1 列を除く)
V_RAIN = P / 1000.0 / 3600.0 * TT * DX * DX * NC  # そこに降った雨の量 (m3)
MASK_I, MASK_J = NX - 4, NY - 4                  # make_init.py の領域マスクが外すセル: i > NX − 5、j > NY − 5


def zb(i):
    """セル列 i(1 始まり)の地盤高。外周は壁。"""
    return WALL if i in (1, NX) else S0 * DX * (NX - i)


def setup():
    fig = F.plt.figure(figsize=(11.0, 6.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.3, 1.0], width_ratios=[1.75, 1.0], hspace=0.32, wspace=0.12)
    a = fig.add_subplot(gs[0, 0])
    c = fig.add_subplot(gs[0, 1])
    b = fig.add_subplot(gs[1, :])

    # (a) 平面(北が上。y は南端から)。内側は地盤高の濃淡、外周は壁
    L, W = NX * DX, NY * DX
    z = np.array([[zb(i) for i in range(1, NX + 1)] for _ in range(NY)])
    inner = np.where(z < WALL, z, np.nan)
    cmap = F.matplotlib.colors.LinearSegmentedColormap.from_list('ground', ['#f4f1ea', F.GROUND, F.GROUND_LINE])
    im = a.imshow(inner, extent=(0, L, 0, W), origin='upper', cmap=cmap, vmin=0, vmax=8, interpolation='nearest')
    for j in range(1, NY + 1):
        for i in range(1, NX + 1):
            if i in (1, NX) or j in (1, NY):
                F.rect(a, (i - 1) * DX, (NY - j) * DX, DX, DX, F.WALL, ec='white', lw=0.3, zorder=2)
    F.cellgrid(a, DX, L - DX, DX, W - DX, dx=DX, dy=DX, color='white', lw=0.3)
    # 計算する範囲
    F.rect(a, DX, DX, (NX - 2) * DX, (NY - 2) * DX, 'none', ec=F.FLOW, lw=1.4, ls=(0, (4, 2)), zorder=5)
    # 領域マスクで外すセル(p_stgmask.txt)
    xm0 = (MASK_I - 1) * DX
    hm = (NY - MASK_J + 1) * DX
    F.rect(a, xm0, 0.0, (NX - MASK_I + 1) * DX, hm, 'none', ec=F.SERIES[1], lw=1.6, hatch='////', zorder=6)
    F.label(a, 2 * DX, W - 2 * DX - 3, T('計算するセル i = 2〜%d、j = 2〜%d(%d × %d = %d セル)'
                                         % (NX - 1, NY - 1, NX - 2, NY - 2, NC),
                                         'computed cells i = 2–%d, j = 2–%d (%d × %d = %d cells)'
                                         % (NX - 1, NY - 1, NX - 2, NY - 2, NC)), ha='left', va='top')
    F.arrow(a, (70, W / 2), (330, W / 2), color=F.TEXT2, lw=1.0)
    F.label(a, L / 2, W / 2 + 6, T('東へ勾配 %.2f で下る' % S0, 'falls to the east at %.2f' % S0), ha='center', va='bottom')
    F.label(a, 2 * DX, W - 5 * DX, T('雨 %.0f mm/h を %d 分間、全セル一様' % (P, TT // 60),
                                     'rain %.0f mm/h for %d min on every cell' % (P, TT // 60)), ha='left', va='top')
    F.label(a, L / 2, W / 2 - 10, T('外周の 1 列(黒)は標高 %.0f m の壁。\nSTG は計算せず、雨も入らない' % WALL,
                                    'outer ring (black): wall at %.0f m;\nSTG does not compute it, and no rain falls on it'
                                    % WALL), ha='center', va='top')
    F.label(a, xm0 - 4, hm / 2 + 2, T('斜線: p_stgmask.txt の領域マスクが\n外すセル(南東の隅の 5 × 5)',
                                      'hatched: cells outside the domain\nmask of p_stgmask.txt (south-east 5 × 5)'),
            ha='right', va='center')
    # 海岸堤防の海側の列(p_stgwall.txt)とため池(p_stgpond.txt)
    F.rect(a, (SEA_I - 1) * DX, DX, DX, (NY - 2) * DX, F.WATER, ec=F.WATER_LINE, lw=1.2, zorder=4)
    F.label(a, (SEA_I - 1) * DX - 4, 160, T('p_stgwall.txt の海側の列 i = %d\n(隣の陸のセルに天端 %.1f m の堤防)→'
                                            % (SEA_I, SEAWALL0),
                                            'seaside column i = %d of p_stgwall.txt\n(seawall with crest %.1f m '
                                            'on the land next to it) →' % (SEA_I, SEAWALL0)), ha='right', va='center')
    F.rect(a, (POND_I - 2) * DX, (NY - POND_J - 1) * DX, 3 * DX, 3 * DX, F.WATER, ec=F.SERIES[0], lw=1.6, zorder=4)
    F.label(a, (POND_I + 1) * DX + 4, (NY - POND_J + 0.5) * DX, T('← p_stgpond.txt のため池(3 × 3)',
                                                                  '← pond of p_stgpond.txt (3 × 3)'),
            ha='left', va='center')
    a.set_xlim(-3, L + 3)
    a.set_ylim(-3, W + 3)
    a.set_aspect('equal')
    a.set_yticks([0, 80, 160, 240])
    a.set_xticks(np.arange(0, L + 1, 100))
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面 %d × %d セル、Δx = Δy = %.0f m(北が上)' % (NX, NY, DX),
                  '(a) Plan, %d × %d cells, Δx = Δy = %.0f m (north up)' % (NX, NY, DX)))
    cb = fig.colorbar(im, ax=a, fraction=0.035, pad=0.02, shrink=0.8)
    cb.set_label(T('地盤高 (m)', 'ground elevation (m)'))
    cb.outline.set_visible(False)

    # (c) STG の格子: 水深はセル中心、流量 M・N はセルの辺(4 方向の連結)
    for q in range(3):
        for r in range(3):
            F.rect(c, q, r, 1, 1, F.WATER if (q, r) == (1, 1) else '#eef5fd', ec=F.TEXT2, lw=0.6)
    c.plot([1.5], [1.5], marker='o', ms=6, color=F.FLOW, mec='white', zorder=5)
    F.label(c, 1.42, 1.62, 'h(i, j)', ha='right', va='bottom', fontsize=8)
    arrows = ((0.80, 1.5, 1.20, 1.5, 'M(i−1, j)', 0.62, 1.28, 'center'),
              (1.80, 1.5, 2.20, 1.5, 'M(i, j)', 2.38, 1.28, 'center'),
              (1.5, 1.20, 1.5, 0.80, 'N(i, j)', 1.62, 0.72, 'left'),
              (1.5, 2.20, 1.5, 1.80, 'N(i, j−1)', 1.62, 2.28, 'left'))
    for (x0, y0, x1, y1, lab, lx, ly, ha) in arrows:
        c.annotate('', xy=(x1, y1), xytext=(x0, y0),
                   arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.4, mutation_scale=10))
        F.label(c, lx, ly, lab, ha=ha, va='center', fontsize=7.5)
    F.note(c, 1.5, -0.1,
           T('水深 h はセル中心、単位幅流量 M・N は\nセルの辺に置く(スタガード格子)。\n'
             '連結は東西南北の 4 方向で、斜めの辺はない。\n行 j は北から南へ数える',
             'depth h at the cell centre, unit discharges\nM and N on the cell sides (staggered grid).\n'
             'Four neighbours, no diagonal links.\nRows j are counted from north to south'),
           ha='center', va='top', color=F.TEXT)
    c.set_xlim(-0.1, 3.1)
    c.set_ylim(-1.25, 3.05)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(c) STG の変数の置き方', '(c) Where STG stores its variables'))

    # (b) 縦断(行の向き。壁は上を省略)
    i = np.arange(1, NX + 1)
    xc = (i - 0.5) * DX
    zz = np.array([zb(k) for k in i])
    F.section(b, xc, zz, zmin=-0.8)
    b.set_ylim(-0.8, 10.5)
    F.note(b, 13, 10.3, T('← 壁 %.0f m(上は省略)' % WALL, '← wall %.0f m (top cut)' % WALL), ha='left', va='top',
           color=F.TEXT)
    F.note(b, L - 13, 10.3, T('壁 %.0f m(上は省略) →' % WALL, 'wall %.0f m (top cut) →' % WALL), ha='right', va='top',
           color=F.TEXT)
    F.dim(b, (xc[0] + DX / 2, 8.9), (xc[-1] - DX / 2, 8.9), T('計算するセル %d 列' % (NX - 2), '%d computed columns' % (NX - 2)))
    for xr in np.linspace(30, 290, 14):
        zt = zb(int(xr // DX) + 1)
        b.annotate('', xy=(xr, zt + 0.35), xytext=(xr, zt + 1.6),
                   arrowprops=dict(arrowstyle='-|>', color=F.WATER_LINE, lw=0.8, mutation_scale=7))
    F.label(b, 105, 9.95 - 2.0, T('雨 %.0f mm/h' % P, 'rain %.0f mm/h' % P), ha='center', va='center')
    F.dim(b, (xc[1] - 3, zb(2)), (xc[1] - 3, zb(NX - 1)), '', color=F.TEXT2)
    F.label(b, xc[1] + 2, 3.6, T('%.1f m の落差\n(勾配 %.2f × %.0f m)' % (zb(2) - zb(NX - 1), S0, (NX - 3) * DX),
                                 '%.1f m drop\n(slope %.2f × %.0f m)' % (zb(2) - zb(NX - 1), S0, (NX - 3) * DX)),
            ha='left', va='center')
    F.note(b, xc[-2] + 4, 1.4, T('水は東の壁の前に\nたまる(図 2)', 'water ponds at\nthe east wall (Figure 2)'),
           ha='right', va='bottom', color=F.TEXT)
    b.set_xlim(0, L)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 縦断(どの行も同じ。粗度 n = 0.03、初めは乾いている)',
                  '(b) Long section (every row is the same; roughness n = 0.03; dry at the start)'))
    F.save(fig, 'setup.webp')


def read_bil(name):
    a = np.fromfile(os.path.join(RES, name), dtype='<f4')
    return a.reshape(NY, NX).astype(float)


def read_log():
    """Log.txt の行: 時刻 (s) と S (m)。"""
    rows = []
    for ln in open(os.path.join(RES, 'Log.txt')):
        p = ln.split()
        if len(p) < 8 or ':' not in p[0]:
            continue
        h, m, s = p[0].split(':')
        rows.append((int(h) * 3600 + int(m) * 60 + float(s), float(p[2])))
    return np.array(rows)


def last_bil():
    names = sorted(n for n in os.listdir(RES) if n.startswith('H') and n.endswith('.bil') and int(n[1:5]) < 9000)
    return names[-1]


def result():
    h = read_bil(last_bil())
    inner = h[1:-1, 1:-1]
    vol = inner.sum() * DX * DX
    rel = abs(vol - V_RAIN) / V_RAIN
    east, west = h[1:-1, -2].mean(), h[1:-1, 1].mean()
    spread = np.max(inner.max(axis=0) - inner.min(axis=0))
    log = read_log()

    fig, (a, b, c) = F.figure(1, 3, width=12.0, height=3.9, gridspec_kw=dict(width_ratios=[1.25, 1.0, 1.05]))
    i = np.arange(1, NX + 1)
    xc = (i - 0.5) * DX

    # (a) 計算するセルの列ごとの平均水深(終了時。どの行も同じ)
    hcol = inner.mean(axis=0)
    xs, ys = F.steps(xc[1:-1], hcol)
    a.plot(xs, ys, color=F.SERIES[0], lw=1.6, label=T('計算(終了時、列の平均)', 'run (end, column mean)'))
    for x0, v, lab, ha in ((xc[1], west, T('西端の列 %.4f m', 'west column %.4f m') % west, 'left'),
                           (xc[-2], east, T('東端の列 %.4f m', 'east column %.4f m') % east, 'right')):
        a.plot([x0], [v], marker='o', ms=6, color=F.SERIES[0], mec='white', zorder=5)
        F.note(a, x0 + (14 if ha == 'left' else -8), v * (0.82 if ha == 'left' else 1.0), lab, ha=ha,
               va='center', color=F.TEXT)
    a.set_yscale('log')
    a.set_xlim(0, NX * DX)
    a.set_ylim(1e-3, 1.0)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('水深 (m、対数)', 'depth (m, log scale)'))
    a.set_title(T('(a) 終了時の水深の縦断(%d 分)' % (TT // 60), '(a) Depth along x at the end (%d min)' % (TT // 60)))
    F.note(a, 20, 0.15, T('どの行も同じ(行の間の差 0 m)', 'every row is the same (difference 0 m)') if spread == 0.0
           else T('行の間の差は最大 %.1e m' % spread, 'largest difference between rows %.1e m' % spread),
           ha='left', va='bottom')
    F.grid(a)

    # (b) 東の壁の前の水面(断面の拡大)
    k0 = NX - 8
    z = np.array([zb(k) for k in i])
    eta = z + h[NY // 2 - 1]
    F.section(b, xc[k0:], np.minimum(z[k0:], 1.6), np.minimum(eta[k0:], 1.6), zmin=-0.05)
    lev = eta[-2]
    F.note(b, xc[-3], lev + 0.04, T('水位 %.3f m' % lev, 'water level %.3f m' % lev), ha='center', va='bottom',
           color=F.TEXT)
    F.note(b, xc[-2] + 3, 1.55, T('壁 %.0f m(上は省略)→' % WALL, 'wall %.0f m (top cut) →' % WALL), ha='right',
           va='top', color=F.TEXT)
    b.set_xlim(xc[k0] - DX / 2, NX * DX)
    b.set_ylim(-0.05, 1.6)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 東の壁の前にたまる水(中央の行)', '(b) Water ponding at the east wall (middle row)'))

    # (c) 判定の値: 計算するセルの水量の相対誤差(対数)と許容
    items = [(rel, T('計算(終了時の水量)', 'run (volume at the end)'), F.SERIES[0]),
             (1.0 / NC, T('参考: 1 セル分の雨が漏れた場合', 'for scale: rain on 1 cell lost'), F.TEXT2),
             (2.0 ** -24, T('参考: float32 の丸めの大きさ', 'for scale: float32 rounding'), F.TEXT2)]
    yy = np.arange(len(items))[::-1].astype(float)
    c.axvline(TOL, color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    F.note(c, TOL * 1.3, yy[0] + 0.45, T('許容 %.0e' % TOL, 'tolerance %.0e' % TOL), ha='left', va='center')
    for y0, (v, lab, col) in zip(yy, items):
        c.plot([v], [y0], marker='o' if col != F.TEXT2 else 'D', ms=7 if col != F.TEXT2 else 5, color=col,
               mec='white', zorder=5)
        F.note(c, v * 1.6, y0, '%.1e' % v, ha='left', va='center', color=F.TEXT)
    c.set_xscale('log')
    c.set_xlim(1e-9, 1e-1)
    c.set_yticks(yy)
    c.set_yticklabels([it[1] for it in items], fontsize=8)
    c.set_ylim(-0.6, len(items) - 0.4)
    c.set_xlabel(T('|V / V_rain − 1|(V_rain = %.0f m³)' % V_RAIN, '|V / V_rain − 1| (V_rain = %.0f m³)' % V_RAIN))
    c.set_title(T('(c) 水量の保存(判定 2)', '(c) Conservation of the volume (item 2)'))
    F.grid(c, axis='x')
    fig.tight_layout()
    F.save(fig, 'result.webp')

    print('V = %.6f m3, V_rain = %.6f m3, rel = %.3e, east %.4f west %.4f, row spread %.3e, pond level %.4f m'
          % (vol, V_RAIN, rel, east, west, spread, lev))
    print('Log S:', ' '.join('%.0f:%.4f' % (t, s) for t, s in log),
          ' expected S = P t (n_c / n_cells):', ' '.join('%.5f' % (P / 3.6e6 * t * NC / (NX * NY)) for t in log[:, 0]))


if __name__ == '__main__':
    setup()
    if os.path.isdir(RES):
        result()
    else:
        print('result_stg/ not found; run ./Run.sh first (only the setup figure was drawn)')
