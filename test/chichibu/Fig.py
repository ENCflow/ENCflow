#!/usr/bin/env python3
"""test/chichibu の図: 秩父流域 100 m 格子の実地形の回帰ケース(param.txt)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result_log.webp(判定する Log.txt の値)・
                          figs/chichibu.webp(洪水の広がりと流量)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(data_chichibu の標高・流域マスク・河道マスク)と param.txt の測線・プローブ・降雨から描く。
本流の縦断は、窪地処理済みの標高の落水線(8 近傍の最急勾配と、平坦面の Priority-Flood。utils/river_flowline と
同じ手順)を、測線 1 の河道セルから流域の出口までたどったもの。結果図は ./Run.sh の結果(result/)と
reference/Log.txt を読む。test/chichibu_cond の Fig.py も、この関数(read_param・mainstem など)を使う。
"""
import glob
import heapq
import math
import os
import re
import sys

import numpy as np

sys.dont_write_bytecode = True   # figlib の __pycache__ を作らない
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from matplotlib.colors import BoundaryNorm, LightSource, LinearSegmentedColormap, ListedColormap  # noqa: E402

DATA = os.path.join(HERE, 'data_chichibu')
NB = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))   # (dj, di): 北西から南東へ
TERRAIN = LinearSegmentedColormap.from_list('terrain_light', ['#f3efe6', '#d8ccb4', '#a8987c', '#6f6453'])


# ---------------------------------------------------------------- 入力
def read_param(path):
    """param.txt の値(! の後はコメント)。配列は (列, 番号) をキーにした辞書。"""
    val, arr = {}, {}
    for line in open(path, encoding='utf-8'):
        line = line.split('!', 1)[0].strip()
        m = re.match(r'(\w+)\(:,\s*(\d+)\)\s*=\s*(.+)', line)
        if m:
            arr.setdefault(m.group(1), {})[int(m.group(2))] = [float(v) for v in m.group(3).split(',')]
            continue
        m = re.match(r'(\w+)\s*=\s*(.+)', line)
        if m:
            val[m.group(1)] = m.group(2).strip().strip('\'"')
    for k, d in arr.items():
        val[k] = [d[n] for n in sorted(d)]
    return val


def seconds(s):
    """"2.5 sec"・"6 hour" などの時間の文字列 → 秒。"""
    num, unit = s.split()
    return float(num) * {'sec': 1.0, 'min': 60.0, 'hour': 3600.0}[unit]


def load_inputs(param_path, data_dir):
    p = read_param(param_path)
    z = np.loadtxt(os.path.join(data_dir, p['fn_z']))
    mask = np.loadtxt(os.path.join(data_dir, p['fn_mask'])) > 0
    rw = (np.loadtxt(os.path.join(data_dir, p['fn_rw'])) > 0) & mask
    return p, z, mask, rw


# ---------------------------------------------------------------- 本流の縦断
def d8(z, mask):
    """各セルの流下先 (j, i)(0 始まり。流下先がなければ −1)。8 近傍の最急勾配で決め、低い隣のないセル
    (窪地処理で埋めた平坦面)は、流域の縁から低い順に広げる Priority-Flood で先に取り出された隣へ流す。"""
    ny, nx = z.shape
    down = -np.ones((ny, nx, 2), int)
    low = np.zeros((ny, nx), bool)
    for j in range(ny):
        for i in range(nx):
            if not mask[j, i]:
                continue
            best = 0.0
            for dj, di in NB:
                jj, ii = j + dj, i + di
                if 0 <= jj < ny and 0 <= ii < nx and mask[jj, ii] and z[jj, ii] < z[j, i]:
                    s = (z[j, i] - z[jj, ii]) / (math.sqrt(2.0) if dj and di else 1.0)
                    if s > best:
                        best = s
                        down[j, i] = (jj, ii)
            low[j, i] = best > 0.0
    seen = np.zeros((ny, nx), bool)
    pq, k = [], 0
    for j in range(ny):
        for i in range(nx):
            if mask[j, i] and any(not (0 <= j + dj < ny and 0 <= i + di < nx) or not mask[j + dj, i + di]
                                  for dj, di in NB):
                seen[j, i] = True
                heapq.heappush(pq, (z[j, i], k, j, i))
                k += 1
    while pq:
        _, _, j, i = heapq.heappop(pq)
        for dj, di in NB:
            jj, ii = j + dj, i + di
            if 0 <= jj < ny and 0 <= ii < nx and mask[jj, ii] and not seen[jj, ii]:
                seen[jj, ii] = True
                if not low[jj, ii]:
                    down[jj, ii] = (j, i)
                heapq.heappush(pq, (z[jj, ii], k, jj, ii))
                k += 1
    return down


def mainstem(z, mask, start):
    """start(セル番号 (i, j)。1 始まり)から落水線を出口までたどる → (i, j の配列(1 始まり), 流下距離 s (m))。"""
    down = d8(z, mask)
    c = (start[1] - 1, start[0] - 1)
    path = [c]
    while down[c][0] >= 0:
        c = (int(down[c][0]), int(down[c][1]))
        path.append(c)
    jj = np.array([p[0] for p in path])
    ii = np.array([p[1] for p in path])
    step = np.hypot(np.diff(ii), np.diff(jj)) * 100.0
    return ii + 1, jj + 1, np.concatenate([[0.0], np.cumsum(step)])


def along(path, i, j):
    """縦断のうち、セル (i, j) を通る所の s (m)。通らなければ、いちばん近いセルの s。"""
    pi, pj, s = path
    k = int(np.argmin((pi - i) ** 2 + (pj - j) ** 2))
    return s[k]


def crossing(path, line):
    """測線(右岸 i, j, 左岸 i, j)が本流と交わる所の s (m)。"""
    i1, j1, i2, j2 = [int(v) for v in line]
    pi, pj, s = path
    on = [k for k in range(len(pi)) if min(i1, i2) <= pi[k] <= max(i1, i2) and min(j1, j2) <= pj[k] <= max(j1, j2)]
    return s[on[0]] if on else np.nan


# ---------------------------------------------------------------- 降雨
def intensity(t_s, prval):
    """降雨強度 (mm/h)。prval の折れ線。"""
    return np.interp(np.asarray(t_s) / 60.0, [p[0] for p in prval], [p[1] for p in prval])


def rain_exact(t_s, prval):
    """累積雨量 (mm)。折れ線の積分。"""
    tt = np.linspace(0, 3600 * 6, 6 * 3600 + 1)
    r = intensity(tt, prval)
    cum = np.concatenate([[0.0], np.cumsum(0.5 * (r[1:] + r[:-1]))]) / 3600.0
    return np.interp(np.asarray(t_s, float), tt, cum)


def rain_held(t_s, prval, dt, dtp=60.0):
    """計算が与える累積雨量 (mm)。強度を dtp ごとに、更新するステップの終わりの時刻で評価して保つ。"""
    out = []
    for tk in np.atleast_1d(np.asarray(t_s, float)):
        n = int(tk // dtp)
        acc = sum(float(intensity(m * dtp + dt, prval)) * dtp for m in range(n))
        acc += float(intensity(n * dtp + dt, prval)) * (tk - n * dtp)
        out.append(acc / 3600.0)
    return np.array(out)


# ---------------------------------------------------------------- 結果
def read_log(path):
    """Log.txt の時刻の行 → 配列(列: 時刻 s、S m、Runge %、ex_flux、Cn_max、h_max、V_max、Q_max)と、行の文字列。"""
    rows, toks = [], []
    for ln in open(path):
        p = ln.split()
        if len(p) < 9 or ':' not in p[0]:
            continue
        h, m, s = p[0].split(':')
        rows.append([int(h) * 3600 + int(m) * 60 + float(s), float(p[2]), float(p[3].rstrip('%')), float(p[4]),
                     float(p[5]), float(p[6]), float(p[7]), float(p[8])])
        toks.append(p)
    return np.array(rows), toks


def quanta(a, b):
    """Compare_ref.sh と同じ: 印字の最終桁を単位にした差(四捨五入した整数)。"""
    def q(s):
        s = s.rstrip('%')
        mant, _, ex = s.lower().partition('e')
        d = len(mant) - mant.index('.') - 1 if '.' in mant else 0
        return 10.0 ** ((int(ex) if ex else 0) - d)
    out = []
    for x, y in zip(a, b):
        if x.rstrip('%').replace('.', '').replace('-', '').isdigit():
            out.append(int(abs(float(x.rstrip('%')) - float(y.rstrip('%'))) / min(q(x), q(y)) + 0.5))
        else:
            out.append(0 if x == y else 99)
    return out


def read_csv(path):
    return np.loadtxt(path, delimiter=',', comments='#')


def read_grid(path):
    return np.loadtxt(path)


# ---------------------------------------------------------------- 図の部品
def plan(ax, z, mask, rw, path=None, shade=True):
    """流域の平面(列 i が右、行 j が下 = 北が上)。標高の陰影、流域の縁、河道のセル、本流。"""
    ny, nx = z.shape
    ext = (0.5, nx + 0.5, ny + 0.5, 0.5)
    zz = np.where(mask, z, np.nan)
    if shade:
        ls = LightSource(azdeg=315, altdeg=45)
        zf = np.where(mask, z, np.nanmin(zz))
        rgb = ls.shade(zf, cmap=TERRAIN, vert_exag=0.05, dx=100.0, dy=100.0, blend_mode='soft',
                       vmin=np.nanmin(zz), vmax=np.nanmax(zz))
        rgb = np.round(rgb * 24.0) / 24.0          # 色の段を減らして図(可逆 WebP)を小さくする
        rgb[~mask] = (1.0, 1.0, 1.0, 1.0)
        ax.imshow(rgb, extent=ext, interpolation='nearest', aspect='equal')
    ax.contour(np.arange(1, nx + 1), np.arange(1, ny + 1), mask.astype(float), levels=[0.5], colors=[F.WALL],
               linewidths=0.8)
    jj, ii = np.where(rw)
    ax.plot(ii + 1, jj + 1, ls='none', marker='s', ms=0.55, color=F.WATER_LINE, mew=0)
    if path is not None:
        ax.plot(path[0], path[1], color=F.FLOW, lw=1.4)
    ax.set_xlim(0.5, nx + 0.5)
    ax.set_ylim(ny + 0.5, 0.5)
    return ext


def scalebar(ax, x0, y0, km=10, dx=100.0):
    n = km * 1000.0 / dx
    ax.plot([x0, x0 + n], [y0, y0], color=F.TEXT, lw=2.0, solid_capstyle='butt')
    F.note(ax, x0 + n / 2, y0 - 4, '%d km' % km, ha='center', va='bottom', color=F.TEXT)


def transects(ax, p, labels=True, lw=2.6):
    for k, (i1, j1, i2, j2) in enumerate(p['flxy']):
        ax.plot([i1, i2], [j1, j2], color=F.SERIES[k], lw=lw, solid_capstyle='butt', zorder=7)
        if labels:
            if k == len(p['flxy']) - 1:
                F.label(ax, max(i1, i2) + 5, (j1 + j2) / 2, T('測線 %d', 'T%d') % (k + 1), ha='left', va='center')
            else:
                F.label(ax, i1 + 2, min(j1, j2) - 4, T('測線 %d', 'T%d') % (k + 1), ha='center', va='bottom')
    for k, (i, j) in enumerate(p['pbxy']):
        F.probe(ax, i, j)
        if labels:
            F.label(ax, i, j + 6, 'P%d' % (k + 1), ha='center', va='top')


def plan_legend(ax, loc='upper left'):
    from matplotlib.lines import Line2D
    hs = [Line2D([], [], ls='none', marker='s', ms=4, color=F.WATER_LINE, mew=0),
          Line2D([], [], color=F.FLOW, lw=1.4),
          Line2D([], [], color=F.SERIES[0], lw=2.6),
          Line2D([], [], ls='none', marker='o', ms=5, color=F.TEXT, mec='white'),
          Line2D([], [], color=F.WALL, lw=0.8)]
    ls = [T('河道のセル(fn_rw)', 'channel cells (fn_rw)'), T('本流(落水線)', 'main stem (flow line)'),
          T('測線(流量。色は測線ごと)', 'transects (discharge; one colour each)'), T('プローブ(水深)', 'probes (depth)'),
          T('流域の縁(外は壁)', 'basin edge (walls outside)')]
    ax.legend(hs, ls, loc=loc, framealpha=0.9, facecolor='white', edgecolor='none')


def profile_axis(ax, path, z, p, zc=None, ztitle=None):
    """本流の縦断(河床)と測線の位置。"""
    pi, pj, s = path
    zb = z[pj - 1, pi - 1]
    ax.fill_between(s / 1000, 0, zb, color=F.GROUND, lw=0, zorder=1, step='mid')
    ax.step(s / 1000, zb, where='mid', color=F.GROUND_LINE, lw=1.0, zorder=3, label=ztitle)
    if zc is not None:
        ax.step(s / 1000, zc[pj - 1, pi - 1], where='mid', color=F.TEXT2, lw=0.9, ls=(0, (3, 2)), zorder=4)
    for k, line in enumerate(p['flxy']):
        sk = crossing(path, line) / 1000
        ax.axvline(sk, color=F.SERIES[k], lw=1.0, ls=(0, (4, 2)), zorder=2)
    return zb


# ---------------------------------------------------------------- 配置図
def setup():
    p, z, mask, rw = load_inputs(os.path.join(HERE, 'param.txt'), DATA)
    zc = np.loadtxt(os.path.join(DATA, 'Chichibu_100m_cond.txt'))
    start = [int(v) for v in p['pbxy'][0]]
    path = mainstem(z, mask, start)
    pi, pj, s = path
    prval = [tuple(v) for v in p['prval']]
    dt = seconds(p['dt_c'])
    out = (int(pi[-1]), int(pj[-1]))
    zb = z[pj - 1, pi - 1]
    nflat = int(np.sum(np.diff(zb) == 0.0))
    nflat_c = int(np.sum(np.diff(zc[pj - 1, pi - 1]) == 0.0))

    fig = F.plt.figure(figsize=(11.0, 10.2))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.9, 1.0, 1.0], width_ratios=[1.55, 1.0], hspace=0.42, wspace=0.2)
    ax = fig.add_subplot(gs[0, :])
    bx = fig.add_subplot(gs[1, :])
    cx = fig.add_subplot(gs[2, 0])
    dx = fig.add_subplot(gs[2, 1])

    # (a) 平面
    plan(ax, z, mask, rw, path=(pi, pj))
    transects(ax, p)
    ax.plot([out[0]], [out[1]], marker='s', ms=6, color=F.WALL, mec='white', zorder=8)
    F.label(ax, out[0] + 6, out[1], T('出口の河道セル (%d, %d)\n(閉じている)' % out,
                                     'outlet channel cell (%d, %d)\n(closed)' % out), ha='left', va='center')
    F.label(ax, 300, 140, T('流域 %s セル(%.1f km²)' % (format(int(mask.sum()), ','), mask.sum() * 0.01),
                            'basin: %s cells (%.1f km²)' % (format(int(mask.sum()), ','), mask.sum() * 0.01)), ha='center')
    plan_legend(ax)
    scalebar(ax, 20, 290)
    ax.set_xlabel(T('列 i(東へ。Δx = 100 m)', 'column i (east; Δx = 100 m)'))
    ax.set_ylabel(T('行 j(南へ)', 'row j (south)'))
    ax.set_title(T('(a) 平面: 窪地処理済みの標高(陰影)・河道のセル・測線(色の線)・プローブ(点)',
                   '(a) Plan: depression-filled elevation (shaded), channel cells, transects (coloured), probes (dots)'))

    # (b) 本流の縦断
    profile_axis(bx, path, z, p, zc=zc, ztitle=T('河床(このケース。窪地処理済み)', 'bed (this case; depression-filled)'))
    bx.plot([], [], color=F.TEXT2, lw=0.9, ls=(0, (3, 2)), label=T('河床を整えた標高(test/chichibu_cond)',
                                                                  'conditioned bed (test/chichibu_cond)'))
    for k, line in enumerate(p['flxy']):
        sk = crossing(path, line) / 1000
        F.label(bx, sk + 0.3, 1270, T('測線 %d', 'T%d') % (k + 1), ha='left', va='center')
    F.label(bx, s[-1] / 1000 - 0.3, 330, T('出口(閉じている)', 'outlet (closed)'), ha='right', va='center')
    bx.set_xlim(-1, s[-1] / 1000 + 1)
    bx.set_ylim(0, 1400)
    bx.set_xlabel(T('測線 1 からの流下距離 s (km)', 'distance downstream of transect 1, s (km)'))
    bx.set_ylabel(T('標高 (m)', 'elevation (m)'))
    bx.set_title(T('(b) 本流の縦断(%.1f km。窪地処理でできた平坦なつながり %d 本 / %d 本)'
                   % (s[-1] / 1000, nflat, len(s) - 1),
                   '(b) Long profile of the main stem (%.1f km; %d of %d links are flat after depression filling)'
                   % (s[-1] / 1000, nflat, len(s) - 1)))
    bx.legend(loc='center right')
    F.grid(bx)

    # (c) 縦断の拡大(平坦な区間と段差)
    s1, s2 = 20.0, 30.0
    k = (s / 1000 >= s1) & (s / 1000 <= s2)
    sc = s[k] / 1000
    cx.fill_between(sc, 0, zb[k], color=F.GROUND, lw=0, step='mid')
    cx.step(sc, zb[k], where='mid', color=F.GROUND_LINE, lw=1.1, label=T('窪地処理済み(このケース)', 'depression-filled (this case)'))
    cx.step(sc, zc[pj[k] - 1, pi[k] - 1], where='mid', color=F.TEXT2, lw=0.9, ls=(0, (3, 2)),
            label=T('河床を整えた標高', 'conditioned bed'))
    for kk, line in enumerate(p['flxy']):
        sk = crossing(path, line) / 1000
        if s1 <= sk <= s2:
            cx.axvline(sk, color=F.SERIES[kk], lw=1.0, ls=(0, (4, 2)))
    cx.set_xlim(s1, s2)
    lo = min(zb[k].min(), zc[pj[k] - 1, pi[k] - 1].min())
    cx.set_ylim(lo - 10, zb[k].max() + 10)
    cx.set_xlabel('s (km)')
    cx.set_ylabel(T('標高 (m)', 'elevation (m)'))
    cx.set_title(T('(c) 縦断の拡大(セルごとに平らに描く)', '(c) Close-up of the profile (each cell drawn flat)'))
    cx.legend(loc='upper right')
    F.note(cx, s1 + 0.2, lo - 6, T('平坦なつながり: このケース %d 本、整えた標高 %d 本(本流全体)' % (nflat, nflat_c),
                                   'flat links on the whole main stem: %d here, %d conditioned' % (nflat, nflat_c)),
           ha='left', va='bottom')
    F.grid(cx)

    # (d) 降雨
    tm = np.linspace(0, 100, 1001)
    dx.plot(tm, intensity(tm * 60, prval), color=F.THEORY, lw=1.6, label=T('与えた強度(折れ線)', 'given intensity (piecewise linear)'))
    tk = np.arange(0, 3600, 60.0)
    held = intensity(tk + dt, prval)
    dx.step(np.append(tk, 3600) / 60, np.append(held, held[-1]), where='post', color=F.SERIES[0], lw=1.0,
            label=T('計算が 1 分ごとに保つ強度', 'intensity held for each minute'))
    F.note(dx, 63, 120, T('総雨量 %.0f mm\n流域一様\n浸透・遮断なし' % float(rain_exact(3600, prval)),
                          'total %.0f mm\nuniform over the basin\nno infiltration\nor interception' % float(rain_exact(3600, prval))),
           ha='left', va='center')
    dx.set_xlim(0, 100)
    dx.set_ylim(0, 230)
    dx.set_xlabel(T('時刻 (分)', 'time (min)'))
    dx.set_ylabel(T('降雨強度 (mm/h)', 'rain intensity (mm/h)'))
    dx.set_title(T('(d) 降雨(計算は 6 時間)', '(d) Rain (the run lasts 6 hours)'))
    dx.legend(loc='upper right')
    F.grid(dx)
    F.save(fig, 'setup.webp')
    print('main stem: %d cells, %.2f km, outlet %s, flat links %d (conditioned %d)' % (len(s), s[-1] / 1000, out, nflat, nflat_c))
    for k, line in enumerate(p['flxy']):
        print('transect %d at s = %.2f km' % (k + 1, crossing(path, line) / 1000))


# ---------------------------------------------------------------- 結果: 判定する Log.txt の値
def result_log(case_dir=HERE, label_case=None):
    """result/Log.txt を reference/Log.txt と、領域平均の貯留高 S を降った雨と比べる。"""
    p = read_param(os.path.join(case_dir, 'param.txt'))
    prval = [tuple(v) for v in p['prval']]
    dt = seconds(p['dt_c'])
    run, rtok = read_log(os.path.join(case_dir, 'result', 'Log.txt'))
    ref, ftok = read_log(os.path.join(case_dir, 'reference', 'Log.txt'))
    th = run[:, 0] / 3600.0

    fig, axs = F.figure(2, 4, width=11.6, height=6.4, gridspec_kw=dict(wspace=0.42, hspace=0.55))
    (ax, bx, cx, dx), (ex, fx, gx, hx) = axs

    def runref(a, col, ylabel, title, scale=1.0):
        a.plot(ref[:, 0] / 3600, ref[:, col] * scale, ls='none', marker='o', ms=7, mfc='none', mec=F.TEXT2, mew=0.9,
               label='reference')
        a.plot(th, run[:, col] * scale, ls='-', lw=0.9, marker='o', ms=2.6, color=F.SERIES[0], label=T('計算', 'run'))
        a.set_xlim(0, 6.1)
        a.set_xticks(range(7))
        a.set_xlabel(T('時刻 (h)', 'time (h)'))
        a.set_ylabel(ylabel)
        a.set_title(title)
        F.grid(a)

    # (a) S と雨
    tt = np.linspace(0, 6 * 3600, 721)
    ax.plot(tt / 3600, rain_exact(tt, prval), color=F.THEORY, lw=1.2, label=T('降った雨 P', 'rain fallen P'))
    runref(ax, 1, T('S (mm)', 'S (mm)'), T('(a) 領域平均の貯留高 S', '(a) Domain-mean storage S'), scale=1000.0)
    ax.set_ylim(0, 115)
    ax.legend(loc='lower right')

    # (b) S − P と、1 分ごとに保つ強度からの予測
    tt = np.linspace(0, 6 * 3600, 2161)
    pred = rain_held(tt, prval, dt) - rain_exact(tt, prval)
    bx.axhline(0, color=F.TEXT2, lw=0.8)
    bx.plot(tt / 3600, pred, color=F.THEORY, lw=1.2, label=T('予測(1 分ごとに保つ強度)', 'prediction (held intensity)'))
    dev = run[:, 1] * 1000 - rain_exact(run[:, 0], prval)
    bx.plot(th, dev, ls='none', marker='o', ms=3.2, color=F.SERIES[0], label=T('計算', 'run'))
    bx.set_xlim(0, 1.5)
    bx.set_ylim(-2.0, 0.6)
    bx.set_xlabel(T('時刻 (h)', 'time (h)'))
    bx.set_ylabel(T('S − P (mm)', 'S − P (mm)'))
    bx.set_title(T('(b) 水収支の残り', '(b) Water-balance residual'))
    bx.legend(loc='upper right')
    F.grid(bx)
    resid = np.max(np.abs(run[:, 1] * 1000 - rain_held(run[:, 0], prval, dt)))

    runref(cx, 5, 'h_max (m)', T('(c) 最大水深', '(c) Largest depth'))
    cx.set_ylim(0, None)
    cx.legend(loc='lower right')
    runref(dx, 6, 'V_max (m/s)', T('(d) 最大流速', '(d) Largest velocity'))
    dx.set_ylim(0, None)
    runref(ex, 7, 'Q_max (m²/s)', T('(e) 最大単位幅流量', '(e) Largest unit discharge'))
    ex.set_ylim(0, None)
    runref(fx, 4, 'Cn_max', T('(f) 最大クーラン数', '(f) Largest Courant number'))
    fx.set_ylim(0, 1.0)
    runref(gx, 2, 'Runge (%)', T('(g) 再計算したエッジの割合', '(g) Edges recomputed (RK)'))
    gx.set_yscale('symlog', linthresh=1.0)
    gx.set_ylim(0, 150)

    # (h) 判定の値: 列ごとの、reference との差の最大(印字の最終桁の数)
    names = ['S', 'Runge', 'ex_flux', 'Cn_max', 'h_max', 'V_max', 'Q_max']
    cols = [2, 3, 4, 5, 6, 7, 8]
    worst = []
    for c in cols:
        worst.append(max(quanta([a[c] for a in rtok], [b[c] for b in ftok]) or [0]))
    yy = np.arange(len(names))[::-1]
    F.band(hx, -0.5, 0.5, axis='x', label=T('許容(差 0 だけ)', 'tolerance\n(no difference)'))
    hx.scatter(worst, yy, s=30, color=F.SERIES[0], zorder=4, label=T('計算', 'run'))
    hx.set_yticks(yy)
    hx.set_yticklabels(names, fontsize=8)
    hx.set_xlim(-0.5, 3.5)
    hx.set_xticks([0, 1, 2, 3])
    hx.set_ylim(-0.7, len(names) - 0.3)
    hx.set_xlabel(T('最大の差(最終桁の数)', 'largest difference (last digits)'))
    hx.set_title(T('(h) reference との差', '(h) Difference from reference'))
    hx.legend(loc='upper right', fontsize=7)
    F.grid(hx, axis='x')
    if label_case:
        fig.suptitle(label_case, x=0.01, ha='left', fontsize=10)
    F.save(fig, 'result_log.webp')
    same = len(rtok) == len(ftok) and all(a == b for a, b in zip(rtok, ftok))
    print('Log rows: run %d, reference %d; all tokens identical: %s; worst quanta per column %s'
          % (len(rtok), len(ftok), same, dict(zip(names, worst))))
    print('max |S - held-rain balance| = %.3e mm' % resid)
    return run


# ---------------------------------------------------------------- 結果: 洪水の広がりと流量
def file_times(rdir):
    """FILENUMBER.csv → {番号: 時刻 s}。"""
    out = {}
    for ln in open(os.path.join(rdir, 'FILENUMBER.csv')):
        if ln.startswith('#'):
            continue
        f = [v.strip() for v in ln.split(',')]
        out[int(f[0])] = float(f[2])
    return out


def flood(case_dir=HERE, data_dir=DATA, other=None, fname='chichibu.webp', zpath=None, this=None):
    """最大水深の分布・測線の流量・プローブの水深・本流の水面の縦断。other = (結果の場所, 名前) を破線で重ねる
    (this はこのケースの実線の名前)。本流は zpath(既定はこのケースの標高)の落水線。"""
    p, z, mask, rw = load_inputs(os.path.join(case_dir, 'param.txt'), data_dir)
    rdir = os.path.join(case_dir, 'result')
    start = [int(v) for v in p['pbxy'][0]]
    path = mainstem(z if zpath is None else zpath, mask, start)
    pi, pj, s = path
    hmax = read_grid(os.path.join(rdir, 'H9999.txt'))
    times = file_times(rdir)
    out = (int(pi[-1]), int(pj[-1]))

    fig = F.plt.figure(figsize=(11.0, 10.6))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.75, 1.0, 1.05], width_ratios=[1.35, 1.0], hspace=0.42, wspace=0.2)
    ax = fig.add_subplot(gs[0, :])
    bx = fig.add_subplot(gs[1, 0])
    cx = fig.add_subplot(gs[1, 1])
    dx = fig.add_subplot(gs[2, :])

    # (a) 期間最大の水深(H9999)
    ny, nx = z.shape
    ext = (0.5, nx + 0.5, ny + 0.5, 0.5)
    base = np.where(mask, 1.0, np.nan)
    ax.imshow(base, extent=ext, cmap=LinearSegmentedColormap.from_list('b', ['#f3f1ec', '#f3f1ec']),
              interpolation='nearest', aspect='equal')
    hm = np.where(mask & (hmax > 0.01), hmax, np.nan)
    lev = [0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0]          # 半桁ごとの階級(30 m を超える所は最も濃い色)
    cols = F.plt.get_cmap('Blues')(np.linspace(0.22, 1.0, len(lev)))
    cmap = ListedColormap(cols[:-1])
    cmap.set_over(cols[-1])
    im = ax.imshow(hm, extent=ext, cmap=cmap, norm=BoundaryNorm(lev, len(lev) - 1), interpolation='nearest',
                   aspect='equal')
    ax.contour(np.arange(1, nx + 1), np.arange(1, ny + 1), mask.astype(float), levels=[0.5], colors=[F.WALL],
               linewidths=0.8)
    transects(ax, p)
    ax.plot([out[0]], [out[1]], marker='s', ms=6, color=F.WALL, mec='white', zorder=8)
    F.label(ax, out[0] - 8, out[1] - 4, T('出口(閉じている)\n最大 %.1f m' % hmax[out[1] - 1, out[0] - 1],
                                         'outlet (closed)\nmax %.1f m' % hmax[out[1] - 1, out[0] - 1]), ha='right', va='center')
    ax.set_xlim(0.5, nx + 0.5)
    ax.set_ylim(ny + 0.5, 0.5)
    scalebar(ax, 20, 290)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01, extend='max', ticks=lev)
    cb.ax.set_yticklabels(['%g' % v for v in lev])
    cb.set_label(T('6 時間の最大水深 (m)', 'largest depth over 6 h (m)'))
    cb.outline.set_visible(False)
    ax.set_xlabel(T('列 i(東へ)', 'column i (east)'))
    ax.set_ylabel(T('行 j(南へ)', 'row j (south)'))
    ax.set_title(T('(a) 6 時間の最大水深(H9999。1 cm 未満は塗らない)', '(a) Largest depth over 6 hours (H9999; below 1 cm not shaded)'))

    # (b) 測線の流量
    peaks = []
    for k in range(len(p['flxy'])):
        d = read_csv(os.path.join(rdir, 'fluxes', 'flux%04d.csv' % (k + 1)))
        bx.plot(d[:, 0], d[:, 2], color=F.SERIES[k], lw=1.5, label=T('測線 %d', 'transect %d') % (k + 1))
        m = int(np.argmax(d[:, 2]))
        peaks.append((k + 1, d[m, 2], d[m, 0]))
        if other is not None and os.path.exists(os.path.join(other[0], 'fluxes', 'flux%04d.csv' % (k + 1))):
            r = read_csv(os.path.join(other[0], 'fluxes', 'flux%04d.csv' % (k + 1)))
            bx.plot(r[:, 0], r[:, 2], color=F.SERIES[k], lw=1.0, ls=(0, (4, 2)))
    if other is not None:
        bx.plot([], [], color=F.TEXT2, lw=1.5, label=this)
        bx.plot([], [], color=F.TEXT2, lw=1.0, ls=(0, (4, 2)), label=other[1])
    bx.set_xlim(0, 6)
    bx.set_ylim(0, None)
    bx.set_xlabel(T('時刻 (h)', 'time (h)'))
    bx.set_ylabel(T('流量 Q (m³/s)', 'discharge Q (m³/s)'))
    bx.set_title(T('(b) 測線の流量', '(b) Discharge at the transects'))
    bx.legend(loc='upper right')
    F.grid(bx)

    # (c) プローブの水深
    pmax = []
    for k in range(len(p['pbxy'])):
        d = read_csv(os.path.join(rdir, 'probes', 'probe%04d.csv' % (k + 1)))
        cx.plot(d[:, 0], d[:, 3], color=F.SERIES[k], lw=1.5, label='P%d' % (k + 1))
        m = int(np.argmax(d[:, 3]))
        pmax.append((k + 1, d[m, 3], d[m, 0]))
        if other is not None and os.path.exists(os.path.join(other[0], 'probes', 'probe%04d.csv' % (k + 1))):
            r = read_csv(os.path.join(other[0], 'probes', 'probe%04d.csv' % (k + 1)))
            cx.plot(r[:, 0], r[:, 3], color=F.SERIES[k], lw=1.0, ls=(0, (4, 2)))
    if other is not None:
        cx.plot([], [], color=F.TEXT2, lw=1.5, label=this)
        cx.plot([], [], color=F.TEXT2, lw=1.0, ls=(0, (4, 2)), label=other[1])
    cx.set_xlim(0, 6)
    cx.set_ylim(0, None)
    cx.set_xlabel(T('時刻 (h)', 'time (h)'))
    cx.set_ylabel(T('水深 h (m)', 'depth h (m)'))
    cx.set_title(T('(c) プローブの水深(測線 1・2 の河道のセル)', '(c) Depth at the probes (channel cells of T1, T2)'))
    cx.legend(loc='upper right')
    F.grid(cx)

    # (d) 本流の水面の縦断: 最大と、2・4・6 時間
    zb = z[pj - 1, pi - 1]
    dx.fill_between(s / 1000, 0, zb, color=F.GROUND, lw=0, step='mid', zorder=1)
    dx.step(s / 1000, zb, where='mid', color=F.GROUND_LINE, lw=0.9, zorder=3, label=T('河床', 'bed'))
    dx.step(s / 1000, zb + hmax[pj - 1, pi - 1], where='mid', color=F.TEXT2, lw=1.0, ls=(0, (1.5, 1.5)), zorder=4,
            label=T('最大の水位(H9999)', 'highest water level (H9999)'))
    pond = {}
    for kk, hh in enumerate((2, 4, 6)):
        num = min(times, key=lambda n: abs(times[n] - hh * 3600.0) if n < 9000 else 1e30)
        h = read_grid(os.path.join(rdir, 'H%04d.txt' % num))
        eta = zb + h[pj - 1, pi - 1]
        dx.step(s / 1000, np.where(h[pj - 1, pi - 1] > 0.01, eta, np.nan), where='mid', color=F.SERIES[kk + 4], lw=1.0,
                zorder=5, label=T('%d 時間の水位', 'water level at %d h') % hh)
        pond[hh] = eta[-1]
    s0 = 30.0
    for k, line in enumerate(p['flxy']):
        sk = crossing(path, line) / 1000
        if sk >= s0:
            dx.axvline(sk, color=F.SERIES[k], lw=1.0, ls=(0, (4, 2)), zorder=2)
            F.label(dx, sk - 0.2, 280, T('測線 %d', 'T%d') % (k + 1), ha='right', va='center')
    s4 = crossing(path, p['flxy'][-1])
    dx.set_xlim(s0, s[-1] / 1000 + 0.5)
    lo = zb[s >= 30000].min()
    dx.set_ylim(lo - 15, 300)
    dx.set_xlabel(T('測線 1 からの流下距離 s (km)', 'distance downstream of transect 1, s (km)'))
    dx.set_ylabel(T('標高 (m)', 'elevation (m)'))
    dx.set_title(T('(d) 本流の水面の縦断(下流の 30 km から出口まで。出口が閉じているので池ができる)',
                   '(d) Water surface along the main stem (s ≥ 30 km; the closed outlet makes a pond)'))
    dx.legend(loc='upper right')
    F.grid(dx)
    F.save(fig, fname)

    for k, q, t in peaks:
        print('transect %d: peak %.1f m3/s at %.3f h (%.1f min)' % (k, q, t, t * 60))
    for k, h, t in pmax:
        print('probe %d: max depth %.3f m at %.3f h' % (k, h, t))
    print('outlet cell %s: max depth %.2f m, bed %.3f m' % (out, hmax[out[1] - 1, out[0] - 1], z[out[1] - 1, out[0] - 1]))
    i4 = int(np.argmin(np.abs(s - s4)))
    print('transect 4 main-stem cell (%d, %d): bed %.2f m' % (pi[i4], pj[i4], zb[i4]))
    for hh, e in pond.items():
        up = np.where(zb > e)[0]
        print('pond level at %d h: %.2f m; reaches upstream to s = %.2f km' % (hh, e, s[up[-1] + 1] / 1000 if len(up) else 0))
    # 池の水位が測線 4 の河床を超える時刻
    nums = sorted(n for n in times if n < 9000)
    for n in nums:
        h = read_grid(os.path.join(rdir, 'H%04d.txt' % n))
        e = zb[-1] + h[pj[-1] - 1, pi[-1] - 1]
        if e > zb[i4]:
            print('pond level %.2f m first exceeds the T4 bed at %.0f min (file %d)' % (e, times[n] / 60, n))
            break
    return peaks, pmax


def main():
    setup()
    if os.path.exists(os.path.join(HERE, 'result', 'Log.txt')):
        result_log()
        flood()
    else:
        print('result/Log.txt not found; run ./Run.sh first (only the setup figure was drawn)')


if __name__ == '__main__':
    main()
