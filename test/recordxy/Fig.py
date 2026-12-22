#!/usr/bin/env python3
"""test/recordxy の図: 計測の CSV の見出しの座標(セル番号指定と実座標指定)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_input.py の格子・地理参照・初期水深と、Check_recordxy.py のプローブ・測線)から描く。
結果図は ./Run.sh の結果(result_{local,geo,ll}_{cell,xy} の probes/・fluxes/)を読み、検定(Check_recordxy.py)と
同じ量(見出しの座標とセルの中心の差、最初の記録の水深)を描く。
"""
import os
import sys

import numpy as np
from matplotlib.ticker import FormatStrFormatter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_input import NX, NY, DX, DY, XUL, YUL, LON0, LAT0, DLON, DLAT, h0  # noqa: E402
from Check_recordxy import GRIDS, PROBES, FLUXES, center, read_csv  # noqa: E402

LX, LY = NX * DX, NY * DY
LATS = LAT0 - NY * DLAT            # 経緯度の格子の南端 (度)
RUNS = (('local', 'cell'), ('local', 'xy'), ('geo', 'cell'), ('geo', 'xy'), ('ll', 'cell'), ('ll', 'xy'))
GRID = {'local': T('ローカル座標', 'local coordinates'), 'geo': T('地理参照(bil + hdr)', 'georeferenced (bil + hdr)'),
        'll': T('経緯度(bil + hdr)', 'lat-lon (bil + hdr)')}
SPEC = {'cell': T('セル番号指定', 'cell indices'), 'xy': T('実座標指定', 'real coordinates')}
# 結果図の平面の座標: 見出しの座標から引く値、図の上の格子の南西端、セルの大きさ
FRAME = {'local': ((0.0, 0.0), (0.0, 0.0), (DX, DY)),
         'geo': ((XUL, YUL - LY), (0.0, 0.0), (DX, DY)),
         'll': ((0.0, 0.0), (LON0, LATS), (DLON, DLAT))}


def run_label(mode, spec):
    return T('%s・%s', '%s, %s') % (GRID[mode], SPEC[spec])


def plan(ax, cmap_alpha=1.0, numbers=True, sw=(0.0, 0.0), cell=(DX, DY)):
    """格子を初期水深で塗る。sw は図の上の南西端、cell はセルの大きさ(既定はローカル座標の m)。"""
    (x0, y0), (cx, cy) = sw, cell
    x1, y1 = x0 + NX * cx, y0 + NY * cy
    hh = np.array([[h0(i, j) for i in range(1, NX + 1)] for j in range(1, NY + 1)])
    im = ax.imshow(hh, extent=(x0, x1, y0, y1), origin='upper', cmap='Blues', vmin=0.6, vmax=2.6,
                   interpolation='nearest', alpha=cmap_alpha, zorder=0, aspect='auto')
    for k in range(NX + 1):
        ax.plot([x0 + k * cx] * 2, [y0, y1], color='white', lw=0.8, zorder=1)
    for k in range(NY + 1):
        ax.plot([x0, x1], [y0 + k * cy] * 2, color='white', lw=0.8, zorder=1)
    if numbers:
        for i in range(1, NX + 1):
            F.note(ax, (i - 0.5) * DX, LY + 8, 'i = %d' % i if i == 1 else '%d' % i, ha='center', va='bottom',
                   color=F.TEXT)
        for j in range(1, NY + 1):
            F.note(ax, -10, (NY - j + 0.5) * DY, 'j = %d' % j if j == 1 else '%d' % j, ha='right', va='center',
                   color=F.TEXT)
    return im


FLUX_LABEL = {1: (160, 140, 'left'), 2: (610, 383, 'left'), 3: (420, 300, 'left')}   # 測線の名前の位置(m)


def setup():
    fig = F.plt.figure(figsize=(12.0, 5.6))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.75, 1.3], wspace=0.22)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])

    # (a) 平面: 格子・初期水深・プローブ・測線(ローカル座標。地理参照の格子は同じ並びで、北西隅の外縁が (XUL, YUL))
    im = plan(a)
    for k, ((i0, j0), (i1, j1)) in enumerate(FLUXES, 1):
        x0, y0 = center('local', i0, j0)
        x1, y1 = center('local', i1, j1)
        a.annotate('', xy=(x1, y1), xytext=(x0, y0),
                   arrowprops=dict(arrowstyle='-|>', color=F.SERIES[2], lw=1.8, shrinkA=0, shrinkB=0, mutation_scale=12),
                   zorder=4)
        a.plot([x0], [y0], marker='s', ms=6, color=F.SERIES[2], mec='white', zorder=5)
        lx, ly, ha = FLUX_LABEL[k]
        F.label(a, lx, ly, 'F%d' % k, ha=ha, va='center', fontsize=9)
    for k, (i, j) in enumerate(PROBES, 1):
        x, y = center('local', i, j)
        F.probe(a, x, y, color=F.TEXT)
        right = i < NX
        F.label(a, x + (12 if right else -12), y + (10 if j < NY else -10), 'P%d' % k, ha='left' if right else 'right',
                va='bottom' if j < NY else 'top', fontsize=9)
    F.note(a, 0, -14, T('原点 (0, 0)  地理参照 (500000, 4000000)  経緯度 (140°, %.4f°)' % LATS,
                        'origin (0, 0)  georef. (500000, 4000000)  lat-lon (140°, %.4f°)' % LATS),
           ha='left', va='top')
    F.note(a, LX, LY + 34, T('北西隅の外縁  地理参照 (%.0f, %.0f)  経緯度 (%.0f°, %.0f°)' % (XUL, YUL, LON0, LAT0),
                             'NW corner (outer edge)  georef. (%.0f, %.0f)  lat-lon (%.0f°, %.0f°)'
                             % (XUL, YUL, LON0, LAT0)), ha='right', va='bottom')
    a.set_xlim(-60, LX + 20)
    a.set_ylim(-60, LY + 70)
    a.set_aspect('equal')
    a.set_xlabel(T('ローカル座標 x (m)(東が正)', 'local x (m) (east positive)'))
    a.set_ylabel(T('ローカル座標 y (m)(北が正)', 'local y (m) (north positive)'))
    a.set_title(T('(a) 格子 8 × 12(Δx = 100 m、Δy = 50 m)。P: プローブ、F: 測線(■ 始点 R → 終点 L)',
                  '(a) Grid 8 × 12 (Δx = 100 m, Δy = 50 m). P: probe, F: transect (■ start R → end L)'))
    cb = fig.colorbar(im, ax=a, fraction=0.035, pad=0.02)
    cb.set_label(T('初期水深 1.0 + 0.01 i + 0.1 j (m)', 'initial depth 1.0 + 0.01 i + 0.1 j (m)'))
    cb.outline.set_visible(False)

    # (b) 行番号 j と実座標 y の向き(1 列を取り出す)
    b.set_xlim(0.0, 7.7)
    b.set_ylim(-5.2, NY + 1.2)
    b.axis('off')
    for j in range(1, NY + 1):
        yb = NY - j
        F.rect(b, 1.25, yb, 0.9, 1.0, F.WATER, ec='white', lw=1.0)
        F.note(b, 1.12, yb + 0.5, '%d' % j, ha='right', va='center', color=F.TEXT)
        F.note(b, 3.0, yb + 0.5, '%.0f' % ((NY - j + 0.5) * DY), ha='right', va='center', color=F.TEXT)
        F.note(b, 5.1, yb + 0.5, '%.0f' % (YUL - (j - 0.5) * DY), ha='right', va='center', color=F.TEXT)
        F.note(b, 7.5, yb + 0.5, '%.6f' % (LAT0 - (j - 0.5) * DLAT), ha='right', va='center', color=F.TEXT)
    F.note(b, 1.12, NY + 0.2, T('行 j', 'row j'), ha='right', va='bottom', color=F.TEXT)
    F.note(b, 3.0, NY + 0.2, T('ローカル y', 'local y'), ha='right', va='bottom', color=F.TEXT)
    F.note(b, 5.1, NY + 0.2, T('地理参照 y', 'georef. y'), ha='right', va='bottom', color=F.TEXT)
    F.note(b, 7.5, NY + 0.2, T('経緯度 y(度)', 'lat-lon y (deg)'), ha='right', va='bottom', color=F.TEXT)
    b.annotate('', xy=(0.25, 1.0), xytext=(0.25, NY - 1.0),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=1.0, mutation_scale=9))
    F.note(b, 0.32, NY / 2, T('j は北から', 'j from the north'), ha='left', va='center', rotation=90)
    F.note(b, 0.0, -0.5,
           T('見出しに書くセル中心の実座標\n'
             'ローカル  x = (i − 0.5) Δx\n'
             '              y = (ny − j + 0.5) Δy\n'
             '地理参照  x = xul + (i − 0.5) Δx\n'
             '              y = yul − (j − 0.5) Δy\n'
             '(xul, yul) は北西隅の外縁。経緯度の格子は\n'
             'Δx・Δy がセルの大きさの度(0.00125°・0.00045°)',
             'cell-centre coordinates in the header\n'
             'local      x = (i − 0.5) Δx\n'
             '              y = (ny − j + 0.5) Δy\n'
             'georef.   x = xul + (i − 0.5) Δx\n'
             '              y = yul − (j − 0.5) Δy\n'
             '(xul, yul): outer NW corner. On the lat-lon grid,\n'
             'Δx, Δy are the cell size in degrees (0.00125°, 0.00045°)'),
           ha='left', va='top', color=F.TEXT, fontsize=8)
    b.set_title(T('(b) 行番号 j と、セル中心の y(m。経緯度は度)', '(b) Row j and the y of the cell centre (m; lat-lon in degrees)'))
    F.save(fig, 'setup.webp')


def items(mode, rdir):
    """見出しの座標・セル番号と期待値、最初の記録の水深(プローブ)を集める。"""
    unit = GRIDS[mode]['unit']
    out = {'xy': [], 'exp': [], 'ij': [], 'ijexp': [], 'h': [], 'hexp': []}
    for k, (i, j) in enumerate(PROBES, 1):
        head, rows, cols = read_csv(os.path.join(HERE, rdir, 'probes', 'probe%04d.csv' % k))
        out['xy'] += [float(head['x(%s)' % unit][0]), float(head['y(%s)' % unit][0])]
        out['exp'] += list(center(mode, i, j))
        out['ij'] += [int(head['ix'][0]), int(head['iy'][0])]
        out['ijexp'] += [i, j]
        out['h'].append(float(rows[0].split(',')[cols.index('h(m)')]))
        out['hexp'].append(h0(i, j))
    for k, ((i0, j0), (i1, j1)) in enumerate(FLUXES, 1):
        head, rows, cols = read_csv(os.path.join(HERE, rdir, 'fluxes', 'flux%04d.csv' % k))
        out['xy'] += [float(v) for v in head['xR, yR, xL, yL(%s)' % unit]]
        out['exp'] += list(center(mode, i0, j0) + center(mode, i1, j1))
        out['ij'] += [int(v) for v in head['ixR, iyR, ixL, iyL']]
        out['ijexp'] += [i0, j0, i1, j1]
    return {k: np.array(v, float) for k, v in out.items()}


def result():
    res = {(m, s): items(m, 'result_%s_%s' % (m, s)) for m, s in RUNS}
    fig = F.plt.figure(figsize=(12.0, 8.0))
    gs = fig.add_gridspec(2, 6, wspace=1.1, hspace=0.55, height_ratios=[1.0, 1.0])
    a, b, c = (fig.add_subplot(gs[0, 2 * n:2 * n + 2]) for n in range(3))
    d = fig.add_subplot(gs[1, 0:3])
    e = fig.add_subplot(gs[1, 3:6])

    # (a)(b)(c) 見出しの座標(点・×)と、セルの中心(白丸)。南北を折り返さずに書いた場合(見分ける相手)も淡く示す
    for ax, mode in ((a, 'local'), (b, 'geo'), (c, 'll')):
        off, sw, (cx, cy) = FRAME[mode]
        plan(ax, cmap_alpha=0.35, numbers=False, sw=sw, cell=(cx, cy))
        exp = res[(mode, 'cell')]['exp'].reshape(-1, 2) - off
        ijs = res[(mode, 'cell')]['ijexp'].reshape(-1, 2)
        wrong = np.array([(sw[0] + (i - 0.5) * cx, sw[1] + (j - 0.5) * cy) for i, j in ijs])
        ax.plot(wrong[:, 0], wrong[:, 1], ls='none', marker='D', ms=4, mfc='none', mec=F.TEXT2, mew=0.8,
                label=T('南北を折り返さない (j − 0.5) Δy の位置', 'position with y = (j − 0.5) Δy (not flipped)'))
        ax.plot(exp[:, 0], exp[:, 1], ls='none', marker='o', ms=11, mfc='white', mec=F.THEORY, mew=1.0,
                label=T('セルの中心', 'cell centre'))
        for spec, mk, ms in (('cell', 'o', 5), ('xy', 'x', 7)):
            got = res[(mode, spec)]['xy'].reshape(-1, 2) - off
            ax.plot(got[:, 0], got[:, 1], ls='none', marker=mk, ms=ms, color=F.SERIES[RUNS.index((mode, spec))],
                    mew=1.4, label=run_label(mode, spec))
        mx, my = 0.2 * cx, 0.4 * cy
        ax.set_xlim(sw[0] - mx, sw[0] + NX * cx + mx)
        ax.set_ylim(sw[1] - my, sw[1] + NY * cy + my)
        if mode == 'local':
            ax.set_aspect('equal')
            ax.set_xlabel(T('x (m)', 'x (m)'))
            ax.set_ylabel(T('y (m)', 'y (m)'))
            ax.set_title(T('(a) ローカル座標の格子', '(a) Grid in local coordinates'))
        elif mode == 'geo':
            ax.set_aspect('equal')
            ax.set_xlabel(T('x − 500000 (m)', 'x − 500000 (m)'))
            ax.set_ylabel(T('y − 4000000 (m)', 'y − 4000000 (m)'))
            ax.set_title(T('(b) 地理参照の格子(絶対座標)', '(b) Georeferenced grid (absolute coordinates)'))
        else:
            ax.set_aspect((DY / DLAT) / (DX / DLON))      # 1 度の長さの比(北緯 44° でほぼ 1/cos 44°)
            ax.set_xticks([LON0, LON0 + 0.005, LON0 + 0.01])
            ax.set_yticks([LATS + 0.0004, LATS + 0.0029, LAT0])
            ax.xaxis.set_major_formatter(FormatStrFormatter('%.3f'))
            ax.yaxis.set_major_formatter(FormatStrFormatter('%.4f'))
            ax.set_xlabel(T('経度 x (度)', 'longitude x (deg)'))
            ax.set_ylabel(T('緯度 y (度)', 'latitude y (deg)'))
            ax.set_title(T('(c) 経緯度の格子(度)', '(c) Lat-lon grid (degrees)'))
    hs, ls = [], []
    for ax in (a, b, c):
        h, l = ax.get_legend_handles_labels()
        for hh, ll in zip(h, l):
            if ll not in ls:
                hs.append(hh)
                ls.append(ll)
    b.legend(hs, ls, loc='upper center', bbox_to_anchor=(0.5, -0.2), ncol=4, handletextpad=0.3, columnspacing=1.2)

    # (d) 見出しの座標とセルの中心の差を、格子ごとの許容で割った値(判定 2)。プローブ 4 点 × 2 + 測線 3 本 × 4 = 20 個。
    #     点・× の色と形は上の凡例と同じ
    labels = []
    for k in range(1, len(PROBES) + 1):
        labels += ['P%d x' % k, 'P%d y' % k]
    for k in range(1, len(FLUXES) + 1):
        labels += ['F%d xR' % k, 'F%d yR' % k, 'F%d xL' % k, 'F%d yL' % k]
    xx = np.arange(len(labels))
    F.band(d, 0.0, 1.0, label=T('許容(0.0015 m、経緯度の格子は 1.5 × 10⁻⁶ 度)',
                                'tolerance (0.0015 m; 1.5 × 10⁻⁶ deg on the lat-lon grid)'))
    for n, (mode, spec) in enumerate(RUNS):
        r = res[(mode, spec)]
        dev = np.abs(r['xy'] - r['exp']) / GRIDS[mode]['tol']
        d.plot(xx + (n - 2.5) * 0.13, dev, ls='none', marker='o' if spec == 'cell' else 'x', ms=4.5,
               color=F.SERIES[n], mew=1.2)
    d.set_xticks(xx)
    d.set_xticklabels(labels, rotation=90, fontsize=7)
    d.set_xlim(-0.8, len(labels) - 0.2)
    d.set_ylim(-0.1, 1.35)
    d.set_ylabel(T('|見出し − セル中心| ÷ 許容', '|header − centre| / tolerance'))
    d.set_title(T('(d) 見出しの座標の差(判定 2。m は小数 3 桁、度は 6 桁)', '(d) Header coordinates (item 2; 3 decimals in m, 6 in deg)'))
    d.legend(loc='upper right', fontsize=7)
    F.grid(d, axis='y')

    # (e) プローブの最初の記録の水深(判定 3)。南北を折り返したセルの初期水深も示す
    pk = np.arange(1, len(PROBES) + 1)
    hexp = res[('local', 'cell')]['hexp']
    hmir = np.array([h0(i, NY + 1 - j) for i, j in PROBES])
    e.plot(pk, hmir, ls='none', marker='D', ms=6, mfc='none', mec=F.TEXT2, mew=0.9,
           label=T('南北を折り返したセル (i, ny + 1 − j) の初期水深', 'initial depth of the mirrored cell (i, ny + 1 − j)'))
    e.plot(pk, hexp, ls='none', marker='_', ms=26, mew=2.0, color=F.THEORY,
           label=T('指定したセルの初期水深', 'initial depth of the given cell'))
    for n, (mode, spec) in enumerate(RUNS):
        e.plot(pk + (n - 2.5) * 0.07, res[(mode, spec)]['h'], ls='none', marker='o' if spec == 'cell' else 'x',
               ms=4.5, color=F.SERIES[n], mew=1.2)
    for k, (i, j) in enumerate(PROBES, 1):
        F.note(e, k, hexp[k - 1] + 0.09, '(%d, %d)' % (i, j), ha='center', va='bottom', color=F.TEXT)
    e.set_xticks(pk)
    e.set_xticklabels([T('プローブ %d' % k, 'probe %d' % k) for k in pk])
    e.set_xlim(0.4, len(PROBES) + 0.6)
    e.set_ylim(0.9, 2.5)
    e.set_ylabel(T('最初の記録(t = 0)の水深 (m)', 'depth of the first record, t = 0 (m)'))
    e.set_title(T('(e) 記録したセル(判定 3。点・× は上の凡例のとおり)', '(e) The recorded cell (item 3; markers as in the legend above)'))
    e.legend(loc='lower right', fontsize=7, markerscale=0.6)
    F.grid(e, axis='y')
    F.save(fig, 'result.webp')

    for (mode, spec), r in res.items():
        unit = GRIDS[mode]['unit']
        print('%-5s %-4s max |header - centre| = %.2e %s (%.2f of the tolerance), cells ok = %s, max |h - h0| = %.1e m'
              % (mode, spec, np.max(np.abs(r['xy'] - r['exp'])), unit,
                 np.max(np.abs(r['xy'] - r['exp'])) / GRIDS[mode]['tol'], bool(np.all(r['ij'] == r['ijexp'])),
                 np.max(np.abs(r['h'] - r['hexp']))))


def main():
    setup()
    if all(os.path.isdir(os.path.join(HERE, 'result_%s_%s' % rs)) for rs in RUNS):
        result()
    else:
        print('result_* not found; run ./Run.sh first (only the setup figure was drawn)')


if __name__ == '__main__':
    main()
