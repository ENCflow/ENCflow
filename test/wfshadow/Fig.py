#!/usr/bin/env python3
"""test/wfshadow の図: 防波堤の陰と斜めの壁の囲いでの沿岸の波浪場(2 次元)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result_map.webp・figs/result_profile.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の地形(z.txt)と param*.txt の値から描く。結果図は ./Run.sh の結果(result/ と result_aligned/ の
Wh0001.bil)を読み、Check_wfshadow.py の関数(沖の波のビン別エネルギー・伝播順の掃引で解く離散の定常解・波高)で
判定と同じ量を組み立てて描く。幾何光学解は Check_wfshadow.py の case_base の中の visible と同じ手順で計算する。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from Check_wfshadow import NX, NY, DX, DY, NTH, RHO, G, read_bil, cos_power, incident, sweep, height  # noqa: E402

S = F.SERIES
FLOOR = 1e-10                      # 対数軸の下端(差 0 をここに描く)
TOL_SWEEP = 2e-4                   # Check_wfshadow.py base の許容(m)
GO_ROWS = range(20, 59, 2)         # Check_wfshadow.py の幾何光学解の比較の行・列(表示のみ)
GO_COLS = range(10, 91, 4)
ROWS = (40, 30)                    # 結果の断面の行(防波堤の陰だけ / 菱形の内側を通る)


def pval(fn, key):
    """param ファイルの key の値(カンマ区切りなら全部)。"""
    with open(os.path.join(HERE, fn)) as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*([^!]+)' % re.escape(key), line)
            if m:
                return [float(v) for v in m.group(1).split(',')]
    return None


Z = np.loadtxt(os.path.join(HERE, 'z.txt'))          # 1 行目が北の端(行 j = 1)
LAND = Z > 0.0
XE = np.arange(NX + 1) * DX                          # 列の境の x (m)
XC = (np.arange(NX) + 0.5) * DX
YC = (NY - np.arange(NY) - 0.5) * DY                 # 行 j = 1..NY の中心の y (m)。北が上


def ytop(j):
    """行 j(1 始まり)の北の縁の y (m)。"""
    return (NY - j + 1) * DY


def structures():
    """地形から防波堤(陸のセルが最も多い行)と菱形(残りの陸)の寸法を読む。"""
    jb = int(np.argmax(LAND.sum(axis=1))) + 1
    ib = np.nonzero(LAND[jb - 1])[0] + 1
    rest = [(i + 1, j + 1) for j, i in zip(*np.nonzero(LAND)) if j + 1 != jb]
    ic = round(sum(i for i, _ in rest) / len(rest))
    jc = round(sum(j for _, j in rest) / len(rest))
    r = abs(rest[0][0] - ic) + abs(rest[0][1] - jc)
    return jb, int(ib[0]), int(ib[-1]), ic, jc, r


def shadow_low():
    """格子方向(北向き)の波の幾何学的な陰: 列ごとの最も南の陸のセルの行(陸がなければ 0)。"""
    jw = np.zeros(NX, int)
    for i in range(NX):
        js = np.nonzero(LAND[:, i])[0]
        if len(js):
            jw[i] = js[-1] + 1
    return jw


def aligned_exact(h0):
    """格子方向の波の厳密解: 列ごとに南の辺から最初の陸まで H0、その北は 0。"""
    jw = shadow_low()
    hx = np.full((NY, NX), h0)
    for i in range(NX):
        if jw[i]:
            hx[:jw[i], i] = 0.0
    hx[LAND] = 0.0
    return hx


def visible(i, j, th):
    """Check_wfshadow.py の case_base の visible と同じ: セル中心から逆向きに直進して南の辺へ抜ければ見える。"""
    x, y = i - 0.5, j - 0.5
    dxs, dys = -math.cos(th), math.sin(th)
    step = 0.05
    while True:
        x += dxs * step
        y += dys * step
        if y >= NY:
            return True
        ii = min(max(int(math.floor(x)) + 1, 1), NX)
        jj = int(math.floor(y)) + 1
        if jj >= 1 and LAND[jj - 1, ii - 1]:
            return False


def h_go(eb, dth, i, j):
    tot = sum(eb[m] * dth for m in range(NTH) if eb[m] > 0.0 and visible(i, j, m * dth))
    return math.sqrt(2.0) * math.sqrt(8.0 * tot / (RHO * G))


def base_case():
    hm0, = pval('param.txt', 'wf_hm0')
    dr, = pval('param.txt', 'wf_dir')
    sp, = pval('param.txt', 'wf_spread')
    eb, dth = incident(hm0, dr, sp)
    e = sweep(eb)
    ref = np.zeros((NY, NX))
    for j in range(1, NY + 1):
        for i in range(1, NX + 1):
            if not LAND[j - 1, i - 1]:
                ref[j - 1, i - 1] = height([e[m][j][i] for m in range(NTH)], dth)
    wh = np.array(read_bil(os.path.join(HERE, 'result', 'Wh0001.bil')))
    return hm0, eb, dth, wh, ref


# ---------------------------------------------------------------- 配置図
def setup():
    jb, ib1, ib2, ic, jc, r = structures()
    hm0, = pval('param.txt', 'wf_hm0')
    dr, = pval('param.txt', 'wf_dir')
    sp, = pval('param.txt', 'wf_spread')
    sides = [int(v) for v in pval('param.txt', 'wf_bc_side')]          # W, E, N, S
    kind = {0: T('吸収', 'absorbing'), 1: T('入射', 'incident'), 2: T('側方 Neumann', 'lateral Neumann')}
    L, W = NX * DX, NY * DY
    jw = shadow_low()

    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[3.0, 1.0], width_ratios=[1.5, 1.0, 1.0], hspace=0.3, wspace=0.3,
                          left=0.06, right=0.985, top=0.95, bottom=0.07)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])
    gd = gs[1, :].subgridspec(1, 2, wspace=0.16)
    d = fig.add_subplot(gd[0])
    e = fig.add_subplot(gd[1])

    # (a) 平面
    from matplotlib.patches import Polygon
    F.rect(a, 0, 0, L, W, F.WATER, zorder=0)
    for i0, i1 in ((0, ib2), (ic - r - 1, ic + r)):          # 陰の列の範囲(0 始まり)
        pts = [(XE[i0], W)]
        for i in range(i0, i1):
            pts += [(XE[i], ytop(jw[i])), (XE[i + 1], ytop(jw[i]))]
        pts.append((XE[i1], W))
        a.add_patch(Polygon(pts, closed=True, fill=False, ec='white', lw=0, hatch='///', zorder=1))
    for j, i in zip(*np.nonzero(LAND)):
        F.rect(a, XE[i], ytop(j + 1) - DY, DX, DY, F.WALL, zorder=3)
    for jr in ROWS:
        y = YC[jr - 1]
        a.plot([0, L], [y, y], color=F.TEXT, lw=0.7, ls=(0, (1, 1.5)), zorder=5)
        F.label(a, L - 8, y, T('行 j = %d' % jr, 'row j = %d' % jr), ha='right', va='center', fontsize=7)
    a.plot([0, L], [0, 0], color=F.FLOW, lw=2.4, zorder=6)
    for x0 in (90, 210, 790, 910):
        F.arrow(a, (x0, -95), (x0, -12), color=F.FLOW, lw=1.3)
    F.label(a, 500, -60, T('南: %s(%.0f°、北向き)' % (kind[sides[3]], dr), 'S: %s (%.0f°, northward)' % (kind[sides[3]], dr)),
            ha='center', va='center')
    for x in (0, L):
        a.plot([x, x], [0, W], color=F.WALL, lw=1.3, ls=(0, (4, 2)), zorder=6)
    F.note(a, -12, 20, T('西: %s' % kind[sides[0]], 'W: %s' % kind[sides[0]]), rotation=90, ha='right', va='bottom')
    F.note(a, L + 12, 20, T('東: %s' % kind[sides[1]], 'E: %s' % kind[sides[1]]), rotation=90, ha='left', va='bottom')
    a.plot([0, L], [W, W], color=F.TEXT2, lw=1.0, zorder=6)
    F.note(a, L / 2, W + 8, T('北: %s(出ていく波は自由に出る)' % kind[sides[2]],
                              'N: %s (outgoing waves leave freely)' % kind[sides[2]]), ha='center', va='bottom')
    F.label(a, 250, ytop(jb) + 14, T('防波堤(行 %d、列 %d〜%d)' % (jb, ib1, ib2),
                                     'breakwater (row %d, i = %d-%d)' % (jb, ib1, ib2)),
            ha='center', va='bottom', fontsize=7.5)
    F.label(a, 250, 530, T('陰(格子方向の波で H = 0)', 'shadow (aligned waves: H = 0)'), ha='center',
            va='center', fontsize=7.5)
    F.label(a, XE[ic - r - 1] - 8, YC[jc - 1] + 55, T('菱形の壁', 'diamond walls'), ha='right', va='center',
            fontsize=7.5)
    F.dim(a, (0, 340), (XE[ib2], 340), '%.0f m' % XE[ib2])
    F.dim(a, (XE[ic - r - 1], 900), (XE[ic + r], 900), '%.0f m' % (XE[ic + r] - XE[ic - r - 1]))
    a.set_xlim(-60, L + 60)
    a.set_ylim(-110, W + 60)
    a.set_aspect('equal')
    a.set_xticks(np.arange(0, L + 1, 250))
    a.set_yticks(np.arange(0, W + 1, 250))
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面(%d × %d セル、Δx = Δy = %.0f m、水深 %.0f m)' % (NX, NY, DX, -Z.min()),
                  '(a) Plan (%d × %d cells, Δx = Δy = %.0f m, depth %.0f m)' % (NX, NY, DX, -Z.min())))

    # (b) 菱形の拡大(角だけで接する壁と、閉じる対角)
    m = 3
    i0, i1 = ic - r - m, ic + r + m                    # 1 始まりの列の範囲
    j0, j1 = jc - r - m, jc + r + m
    for j in range(j0, j1 + 1):
        for i in range(i0, i1 + 1):
            x, y = XE[i - 1], ytop(j) - DY
            dist = abs(i - ic) + abs(j - jc)
            col = F.WALL if LAND[j - 1, i - 1] else (F.WINDOW if dist < r else F.WATER)
            F.rect(b, x, y, DX, DY, col, zorder=1)
    F.cellgrid(b, XE[i0 - 1], XE[i1], ytop(j1) - DY, ytop(j0), dx=DX, dy=DY, color='white', lw=0.5)
    # SE の壁の角: 陸 (ic+r, jc) と (ic+r-1, jc+1) が角だけで接する。外 (ic+r, jc+1) → 内 (ic+r-1, jc) の対角は閉じる
    p0 = (XC[ic + r - 1], YC[jc])                       # 外のセル (ic+r, jc+1) の中心
    p1 = (XC[ic + r - 2], YC[jc - 1])                   # 内のセル (ic+r-1, jc) の中心
    b.annotate('', xy=p1, xytext=p0, arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.4, shrinkA=0, shrinkB=0,
                                                     mutation_scale=10, ls=(0, (2, 1.5))), zorder=6)
    b.plot([(p0[0] + p1[0]) / 2], [(p0[1] + p1[1]) / 2], marker='x', ms=8, mew=2.0, color='#ffffff', zorder=7)
    b.plot([(p0[0] + p1[0]) / 2], [(p0[1] + p1[1]) / 2], marker='x', ms=7, mew=1.3, color=F.TEXT, zorder=8)
    pm = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    b.annotate(T('両脇が陸の対角は\n閉じる(×)', 'a diagonal with land\non both sides is\nclosed (×)'), xy=(pm[0] + 2, pm[1] - 3),
               xytext=(XE[i1] - 3, ytop(j1) - DY + 4), ha='right', va='bottom', fontsize=7.5, color=F.TEXT,
               bbox=dict(fc='white', ec='none', pad=0.6, alpha=0.85), zorder=10,
               arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.8, shrinkA=0, shrinkB=3))
    F.label(b, XC[ic - 1], YC[jc - 1], T('内側 %d セル\n判定: H = 0' % sum(
        1 for jj in range(1, NY + 1) for ii in range(1, NX + 1) if abs(ii - ic) + abs(jj - jc) < r),
        '%d inner cells\ncheck: H = 0' % sum(
        1 for jj in range(1, NY + 1) for ii in range(1, NX + 1) if abs(ii - ic) + abs(jj - jc) < r)),
        ha='center', va='center', fontsize=7.5)
    F.note(b, XE[i0 - 1], ytop(j0) + 4, T('|i − %d| + |j − %d| = %d が陸(+%.0f m)' % (ic, jc, r, Z.max()),
                                          '|i − %d| + |j − %d| = %d is land (+%.0f m)' % (ic, jc, r, Z.max())),
           ha='left', va='bottom', fontsize=7.5)
    b.set_xlim(XE[i0 - 1], XE[i1])
    b.set_ylim(ytop(j1) - DY, ytop(j0) + 22)
    b.set_aspect('equal')
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    b.set_title(T('(b) 菱形の囲い(角だけで接する 1 セル厚の壁)', '(b) Diamond of corner-touching walls'), fontsize=9)

    # (c) 沖の波の方向分布(ビン別エネルギー)
    e0 = RHO * G * hm0 * hm0 / 16.0
    eb, dth = incident(hm0, dr, sp)
    th = np.arange(NTH) * 360.0 / NTH
    fr = np.array(eb) * dth / e0
    nz = fr > 0
    c.bar(th[nz], fr[nz], width=0.75 * 360.0 / NTH, color=S[0], zorder=2,
          label=T('基本(σθ = %.0f°)' % sp, 'base (σθ = %.0f°)' % sp))
    spa, = pval('param_aligned.txt', 'wf_spread')
    eba, _ = incident(hm0, dr, spa)
    fa = np.array(eba) * dth / e0
    ka = int(np.argmax(fa))
    c.plot([th[ka], th[ka]], [0, 0.25], color=S[1], lw=2.4, zorder=1, solid_capstyle='butt',
           label=T('aligned(σθ = 0)', 'aligned (σθ = 0)'))
    F.note(c, th[ka] + 4, 0.247, T('aligned: ビン %d(%.0f°)に\n%.0f %%(上端を省略)' % (ka + 1, th[ka], 100 * fa[ka]),
                                    'aligned: %.0f %% in bin %d\n(%.0f°; top cut off)' % (100 * fa[ka], ka + 1, th[ka])),
           ha='left', va='top', fontsize=7.5)
    s = cos_power(math.radians(sp))
    F.note(c, 3, 0.205, T('基本: cos^s 分布\ns = %.2f\n(Kuik ら 1988 の定義)\n%d ビンに入射\nΔθ = %.0f°(N_θ = %d)'
                          % (s, int(nz.sum()), 360.0 / NTH, NTH),
                          'base: cos^s\ndistribution\ns = %.2f (definition\nof Kuik et al. 1988)\nincident in %d bins\nΔθ = %.0f° (N_θ = %d)'
                          % (s, int(nz.sum()), 360.0 / NTH, NTH)), ha='left', va='top', fontsize=7.5)
    c.set_xlim(0, 180)
    c.set_ylim(0, 0.25)
    c.set_xticks(np.arange(0, 181, 45))
    c.set_xlabel(T('進行方向 θ(東から反時計回り, °)', 'direction θ (counterclockwise from east, °)'))
    c.set_ylabel(T('ビンのエネルギー / $E_0$', 'bin energy / $E_0$'))
    c.legend(loc='upper left', fontsize=7)
    F.grid(c, axis='y')
    c.set_title(T('(c) 沖の波のビン別エネルギー', '(c) Offshore energy per directional bin'))

    # (d)(e) 南北の断面
    for ax, icol, title in ((d, (ib1 + ib2) // 2, T('(d) 列 i = %d の南北断面(防波堤)', '(d) South-north section, column i = %d (breakwater)')),
                            (e, ic, T('(e) 列 i = %d の南北断面(菱形の中心)', '(e) South-north section, column i = %d (diamond centre)'))):
        yc = YC[::-1]                                  # 南から北へ
        zc = Z[::-1, icol - 1]
        zmin = F.section(ax, yc, zc, eta=np.where(zc < 0, 0.0, np.nan), zmin=-12.0, cells=True)
        ax.set_xlim(0, W)
        ax.set_ylim(zmin, 6.5)
        ax.set_xlabel(T('y (m)(南 → 北)', 'y (m) (south → north)'))
        ax.set_ylabel(T('標高 z (m)', 'elevation z (m)'))
        ax.set_yticks([-10, -5, 0, 3])
        F.grid(ax, axis='y')
        ax.set_title(title % icol)
        F.arrow(ax, (40, 4.6), (200, 4.6), color=F.FLOW, lw=1.2)
        F.note(ax, 210, 4.6, T('波の進行', 'waves'), ha='left', va='center')
    F.dim(d, (60, 0), (60, Z.min()), '%.0f m' % -Z.min(), offset=(55, 0))
    F.label(d, ytop(jb) - DY / 2, 3.6, T('防波堤 +%.0f m' % Z.max(), 'breakwater +%.0f m' % Z.max()), ha='center',
            va='bottom', fontsize=7.5)
    yw0, yw1 = ytop(jc + r) - DY / 2, ytop(jc - r) - DY / 2
    F.label(e, yw0, 3.6, T('南の壁', 'south wall'), ha='center', va='bottom', fontsize=7.5)
    F.label(e, yw1, 3.6, T('北の壁', 'north wall'), ha='center', va='bottom', fontsize=7.5)
    F.label(e, (yw0 + yw1) / 2, -5, T('囲われた水域', 'enclosed water'), ha='center', va='center', fontsize=7.5)
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果図
def result_map(hm0, wh, ref):
    wa = np.array(read_bil(os.path.join(HERE, 'result_aligned', 'Wh0001.bil')))
    hx = aligned_exact(hm0)
    dif = np.abs(wh - ref)
    dif[LAND] = 0.0
    jm, im = np.unravel_index(np.argmax(dif), dif.shape)
    ext = [0, NX * DX, 0, NY * DY]
    from matplotlib.colors import LogNorm, ListedColormap

    fig = F.plt.figure(figsize=(11.0, 4.25))
    gs = fig.add_gridspec(1, 9, width_ratios=[1, 0.1, 1, 0.07, 0.05, 0.28, 1, 0.07, 0.05], wspace=0.0, left=0.05,
                          right=0.93, top=0.92, bottom=0.1)
    ax = [fig.add_subplot(gs[0, k]) for k in (0, 2, 6)]
    wallmap = ListedColormap([F.WALL])
    for k, (dat, title) in enumerate(((wh, T('(a) 基本: 有義波高(方向分散 20°)', '(a) Base: significant wave height')),
                                      (wa, T('(b) aligned: 有義波高(単一方向)', '(b) Aligned: significant wave height')))):
        im_h = ax[k].imshow(np.ma.masked_where(LAND, dat), extent=ext, origin='upper', cmap='viridis', vmin=0.0,
                            vmax=hm0, interpolation='nearest')
        ax[k].set_title(title, fontsize=9)
    jw = shadow_low()
    for i0, i1 in ((0, 50), (66, 83)):
        xs, ys = [XE[i0]], [NY * DY]
        for i in range(i0, i1):
            xs += [XE[i], XE[i + 1]]
            ys += [ytop(jw[i]), ytop(jw[i])]
        xs.append(XE[i1])
        ys.append(NY * DY)
        ax[1].plot(xs, ys, color='white', lw=0.9, ls=(0, (3, 2)))
    lit = (~LAND) & (hx > 0)
    shd = (~LAND) & (hx == 0)
    F.label(ax[1], 250, 700, T('陰 %d セル\nH = 0(厳密)' % shd.sum(), '%d shadow cells\nH = 0 (exact)' % shd.sum()),
            ha='center', va='center', fontsize=7.5)
    F.label(ax[1], 500, 150, T('陰の外 %d セル: H = %.0f m(厳密)' % (lit.sum(), hm0),
                               '%d lit cells: H = %.0f m (exact)' % (lit.sum(), hm0)), ha='center', va='center', fontsize=7.5)
    cb = fig.colorbar(im_h, cax=fig.add_subplot(gs[0, 4]))
    cb.set_label(T('$H_{m0}$ (m)', '$H_{m0}$ (m)'))
    for jr in ROWS:
        ax[0].plot([0, NX * DX], [YC[jr - 1]] * 2, color='white', lw=0.7, ls=(0, (1, 1.5)))
        F.note(ax[0], 990, YC[jr - 1] + 8, T('行 %d' % jr, 'row %d' % jr), ha='right', va='bottom', color='white',
               fontsize=7)
    im_d = ax[2].imshow(np.ma.masked_where(LAND, np.maximum(dif, FLOOR)), extent=ext, origin='upper', cmap='magma_r',
                        norm=LogNorm(vmin=1e-9, vmax=TOL_SWEEP), interpolation='nearest')
    ax[2].plot([XC[im]], [YC[jm]], marker='o', ms=9, mfc='none', mec=S[0], mew=1.6)
    F.label(ax[2], XC[im] + 40, YC[jm] + 70, T('最大 %.1e m\n(i = %d, j = %d)' % (dif[jm, im], im + 1, jm + 1),
                                               'max %.1e m\n(i = %d, j = %d)' % (dif[jm, im], im + 1, jm + 1)),
            ha='left', va='bottom', fontsize=7.5)
    ax[2].set_title(T('(c) 基本: 掃引解との差', '(c) Base: difference from the sweep'), fontsize=9)
    cb2 = fig.colorbar(im_d, cax=fig.add_subplot(gs[0, 8]), extend='min')
    cb2.set_label(T('|H − $H^{\\mathrm{sw}}$| (m)(上端 = 許容 2e-4 m)', '|H − $H^{\\mathrm{sw}}$| (m) (top = tolerance 2e-4 m)'))
    for k, a in enumerate(ax):
        a.imshow(np.ma.masked_where(~LAND, np.ones_like(Z)), extent=ext, origin='upper', cmap=wallmap,
                 interpolation='nearest')
        a.set_xticks([0, 500, 1000])
        a.set_yticks([0, 500, 1000])
        a.set_xlabel('x (m)')
        if k == 0:
            a.set_ylabel('y (m)')
        else:
            a.set_yticklabels([])
    F.save(fig, 'result_map.webp')
    return wa, hx, dif, (im + 1, jm + 1)


def result_profile(hm0, eb, dth, wh, ref, wa, hx, dif, arg):
    fig, ax = F.figure(1, 3, width=11.0, height=3.9, gridspec_kw=dict(width_ratios=[1.0, 1.0, 0.82]))
    jb, ib1, ib2, ic, jc, r = structures()
    for k, jr in enumerate(ROWS):
        a = ax[k]
        go = np.array([h_go(eb, dth, i, jr) for i in range(1, NX + 1)])
        row = jr - 1
        wet = ~LAND[row]
        if jr < jb:
            a.axvspan(0, XE[ib2], color=F.WINDOW, lw=0, zorder=0,
                      label=T('防波堤の幾何学的な陰', 'breakwater shadow'))
        xs, ys = F.steps(XC, np.where(wet, hx[row], np.nan))
        a.plot(xs, ys, color=F.THEORY, lw=0.9, ls=(0, (1, 1.2)), label=T('aligned の厳密解', 'aligned: exact'), zorder=5)
        xs, ys = F.steps(XC, np.where(wet, wa[row], np.nan))
        a.plot(xs, ys, color=S[1], lw=2.4, label='aligned', zorder=3)
        a.plot(XC, np.where(wet, wh[row], np.nan), color=S[0], lw=1.4, label=T('基本', 'base'), zorder=4)
        a.plot(XC[wet][::3], ref[row][wet][::3], ls='none', marker='o', ms=3.6, mfc='none', mec=F.THEORY, mew=0.8,
               label=T('掃引解(3 セルおき)', 'sweep (every 3rd cell)'), zorder=6)
        a.plot(XC, np.where(wet, go, np.nan), color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
               label=T('幾何光学解(表示のみ)', 'geometric optics (info)'), zorder=5)
        for i in np.nonzero(LAND[row])[0]:
            F.rect(a, XE[i], -0.05, DX, 1.15, F.WALL, zorder=2)
        a.set_xlim(0, NX * DX)
        a.set_ylim(-0.03, 1.12)
        a.set_xlabel('x (m)')
        F.grid(a)
        if k == 0:
            a.set_ylabel(T('有義波高 $H_{m0}$ (m)', 'significant wave height $H_{m0}$ (m)'))
            dd = np.abs(wh[row] - go)
            q = int(np.argmax(np.where(wet, dd, 0)))
            F.note(a, 20, 0.30, T('幾何光学解との差の最大\n%.3f m(x = %.0f m)' % (dd[q], XC[q]),
                                  'max difference from\ngeometric optics\n%.3f m (x = %.0f m)' % (dd[q], XC[q])),
                   ha='left', va='bottom', fontsize=7.5)
            a.set_title(T('(a) 行 j = %d(防波堤の %d セル北)' % (jr, jb - jr),
                          '(a) Row j = %d (%d cells north of the breakwater)' % (jr, jb - jr)))
            a.legend(loc='upper left', fontsize=7)
        else:
            inner = [i for i in range(1, NX + 1) if abs(i - ic) + abs(jr - jc) < r]
            gin = max(go[i - 1] for i in inner)
            F.note(a, 15, 1.08,
                   T('菱形の内側(列 %d〜%d):\n基本・aligned は H = 0、\n幾何光学解は最大 %.3f m\n(光線が壁の角を\n通り抜ける)'
                     % (inner[0], inner[-1], gin),
                     'inside the diamond\n(columns %d-%d): base and\naligned give H = 0;\ngeometric optics up\nto %.3f m (rays slip\nthrough the corners)'
                     % (inner[0], inner[-1], gin)), ha='left', va='top', fontsize=7.5)
            a.annotate('', xy=(XC[ic - 1], 0.16), xytext=(330, 0.80),
                       arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8, shrinkA=2, shrinkB=2, mutation_scale=8))
            a.set_title(T('(b) 行 j = %d(菱形の内側を通る)' % jr, '(b) Row j = %d (through the diamond)' % jr))
    # (c) 掃引解との差の分布(全波浪セル)
    c = ax[2]
    wet = ~LAND
    v = np.maximum(dif[wet], FLOOR)
    bins = np.logspace(-10, -3, 36)
    ymax = 800
    F.band(c, FLOOR * 0.8, TOL_SWEEP, label=T('許容 < 2e-4 m', 'tolerance < 2e-4 m'), axis='x')
    c.hist(v, bins=bins, color=S[0], label=T('基本の波浪セル(%d)' % wet.sum(), 'base wave cells (%d)' % wet.sum()))
    nlow = int((dif[wet] <= FLOOR).sum())
    nzero = int((dif[wet] == 0.0).sum())
    F.note(c, bins[1] * 1.2, ymax * 0.98, T('左端の柱(1e-10 以下):\n%d セル(上端を省略。\n差 0 の %d セルを含む)' % (nlow, nzero),
                                           'left bar (1e-10 or less):\n%d cells (top cut off;\nincludes %d zeros)' % (nlow, nzero)),
           ha='left', va='top', fontsize=7.5)
    c.axvline(dif.max(), color=F.TEXT, lw=0.9, ls=(0, (3, 2)))
    F.note(c, dif.max() * 1.25, ymax * 0.6, T('最大\n%.1e m\n(i = %d,\nj = %d)' % (dif.max(), arg[0], arg[1]),
                                              'max\n%.1e m\n(i = %d,\nj = %d)' % (dif.max(), arg[0], arg[1])),
           ha='left', va='top', fontsize=7.5)
    F.note(c, bins[1] * 1.2, ymax * 0.6, T('中央値\n%.1e m' % np.median(dif[wet]), 'median\n%.1e m' % np.median(dif[wet])),
           ha='left', va='top', fontsize=7.5)
    c.set_xscale('log')
    c.set_xlim(8e-11, 1e-3)
    c.set_ylim(0, ymax)
    c.set_xlabel(T('|H − $H^{\\mathrm{sw}}$| (m)', '|H − $H^{\\mathrm{sw}}$| (m)'))
    c.set_ylabel(T('セル数', 'number of cells'))
    c.legend(loc='upper left', bbox_to_anchor=(0.06, 0.8), fontsize=7)
    F.grid(c, axis='y')
    c.set_title(T('(c) 掃引解との差の分布', '(c) Distribution of the difference'))
    fig.tight_layout()
    F.save(fig, 'result_profile.webp')


if __name__ == '__main__':
    setup()
    hm0, eb, dth, wh, ref = base_case()
    wa, hx, dif, arg = result_map(hm0, wh, ref)
    result_profile(hm0, eb, dth, wh, ref, wa, hx, dif, arg)
