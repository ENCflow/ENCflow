#!/usr/bin/env python3
"""test/vshaped の図: V 字流域の降雨流出(格子 20 m、向き 0° と 45°)と運動学的波の理論解。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(流量と判定の値)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は make_init.py の幾何(build・records。ファイルは書かない)から描く。結果図は ./Run.sh の結果
(result_r0/・result_r45/)を読み、理論解と判定の値は Check_vshaped.py の関数(theory・check_case)で計算する。
"""
import math
import os
import sys

import numpy as np

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402

import make_init as M  # noqa: E402
import Check_vshaped as C  # noqa: E402

CASES = (('r0', 0.0), ('r45', 45.0))
# 区分(make_init.kind_of): 0 領域外、1 斜面、2 水路、3 水路の延長、4 海、5 下流の区間の斜面
KCOL = ['#ffffff', F.GROUND, '#6aa6ea', F.WATER, F.FLOW, '#efece6']
LINES = ((F.TEXT, '-'), (F.TEXT, (0, (2.5, 1.5))))      # 出口の測線・斜面の脚の測線


def geometry(theta):
    nx, ny, cells = M.build(theta)
    kind = np.zeros((ny, nx), int)          # 行 0 が南端
    for (i, j), (k, s, n) in cells.items():
        kind[j, i] = k
    return nx, ny, kind, M.records(theta, nx, ny, cells)


def xy(i, r, ny):
    """セル番号(西端の列・北端の行が 1)→ セル中心の座標 (m。南西の隅が原点)。"""
    return (i - 0.5) * M.DX, (ny - r + 0.5) * M.DX


def ground(s, n):
    """make_init.write と同じ地盤高(流域と下流の区間)。"""
    if abs(n) < M.W / 2:
        return M.Z_OUT + M.S_C * (M.L - s)
    return M.Z_OUT + M.S_C * M.L + M.D_UP + M.S_S * (abs(n) - M.W / 2) + M.S_O * (M.L - s)


def mapper(theta):
    th = math.radians(theta)
    c, sn = math.cos(th), math.sin(th)
    _, _, ox, oy, _, _, _ = M.frame(theta)
    return lambda s, n: (s * c + n * sn + ox, -s * sn + n * c + oy)


def plan(ax, theta, title, lw=2.0, cells=False):
    nx, ny, kind, rec = geometry(theta)
    ax.imshow(kind, origin='lower', extent=(0, nx * M.DX, 0, ny * M.DX), cmap=ListedColormap(KCOL),
              vmin=-0.5, vmax=5.5, interpolation='nearest')
    if cells:
        F.cellgrid(ax, 0, nx * M.DX, 0, ny * M.DX, dx=M.DX, dy=M.DX, color='white', lw=0.6)
    catch = ((kind == 1) | (kind == 2)).astype(float)
    xc = (np.arange(nx) + 0.5) * M.DX
    yc = (np.arange(ny) + 0.5) * M.DX
    ax.contour(xc, yc, (kind > 0).astype(float), levels=[0.5], colors=[F.WALL], linewidths=1.0)
    ax.contour(xc, yc, catch, levels=[0.5], colors=[F.TEXT2], linewidths=0.8, linestyles=[(0, (3, 2))])
    outlet, foot, p1, p2 = rec
    for (line, (col, ls)) in zip((outlet, foot), LINES):
        (x1, y1), (x2, y2) = xy(line[0], line[1], ny), xy(line[2], line[3], ny)
        ax.plot([x1, x2], [y1, y2], color=col, lw=lw, ls=ls, solid_capstyle='butt', zorder=6)
    for name, (i, r) in (('P1', p1), ('P2', p2)):
        x, y = xy(i, r, ny)
        F.probe(ax, x, y, name)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.set_title(title)
    return nx, ny, rec


def setup():
    fig = F.plt.figure(figsize=(11.0, 11.8))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.45, 0.85, 0.8], hspace=0.4, wspace=0.18)
    ax = fig.add_subplot(gs[0, 0])
    bx = fig.add_subplot(gs[0, 1])
    cx = fig.add_subplot(gs[1, 0])
    dx = fig.add_subplot(gs[1, 1])
    ex = fig.add_subplot(gs[2, :])

    for a, theta, title in ((ax, 0.0, T('(a) 0°(param_r0.txt。%d × %d セル)', '(a) 0° (param_r0.txt; %d × %d cells)')),
                            (bx, 45.0, T('(b) 45°(param_r45.txt。%d × %d セル)', '(b) 45° (param_r45.txt; %d × %d cells)'))):
        nx, ny, rec = plan(a, theta, title % geometry(theta)[:2])
        at = mapper(theta)
        off = M.WH + 70.0
        F.dim(a, at(0.0, off), at(M.L, off), 'L = %.0f m' % M.L)
        F.dim(a, at(-50.0, M.W / 2), at(-50.0, M.WH), 'B = %.0f m' % M.B)
        a.set_xlim(-180, nx * M.DX + 120)
        a.set_ylim(-120, ny * M.DX + 140)
        if theta == 45.0:
            i, r = rec[2]
            x, y = xy(i, r, ny)
            a.add_patch(F.plt.Rectangle((x - 150, y - 150), 300, 300, fill=False, ec=F.TEXT, lw=0.9, zorder=7))
            F.note(a, x + 160, y - 150, T('(d) の範囲', 'area of (d)'), ha='left', va='bottom', color=F.TEXT)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    hs = [Patch(color=KCOL[1]), Patch(color=KCOL[2]), Patch(color=KCOL[5]), Patch(color=KCOL[3]), Patch(color=KCOL[4]),
          Line2D([], [], color=F.TEXT2, lw=0.8, ls=(0, (3, 2))), Line2D([], [], color=F.WALL, lw=1.0),
          Line2D([], [], color=LINES[0][0], lw=2.0, ls=LINES[0][1]), Line2D([], [], color=LINES[1][0], lw=2.0, ls=LINES[1][1]),
          Line2D([], [], ls='none', marker='o', ms=5, color=F.TEXT, mec='white')]
    ls = [T('斜面(n = %.3f)' % M.N_S, 'hillslope (n = %.3f)' % M.N_S),
          T('水路(幅 %.0f m = 1 セル、n = %.2f)' % (M.W, M.N_C), 'channel (%.0f m = 1 cell, n = %.2f)' % (M.W, M.N_C)),
          T('下流の区間の斜面(%.0f m)' % M.L_EXT, 'hillslope of the downstream reach (%.0f m)' % M.L_EXT),
          T('水路の延長', 'channel extension'),
          T('海(水深 %.0f m に固定。吸い込み)' % M.H_SEA, 'sea (depth fixed at %.0f m; a sink)' % M.H_SEA),
          T('流域(収支の範囲)', 'catchment (balance)'),
          T('領域の縁(外は壁)', 'domain edge (walls outside)'),
          T('出口の測線(流量。全幅)', 'outlet transect (discharge; full width)'),
          T('斜面の脚の測線(流量)', 'hillslope-foot transect (discharge)'),
          T('プローブ(水深。判定に使わない)', 'probes (depth; not judged)')]
    fig.legend(hs, ls, loc='upper center', bbox_to_anchor=(0.5, 1.0), ncol=4, fontsize=8, frameon=False)

    # (c) 横断(流域の中ほど s = L/2)
    nn = np.arange(-M.WH + M.DX / 2, M.WH, M.DX)
    zz = np.array([ground(M.L / 2, n) for n in nn])
    xs, zs = F.steps(nn, zz)
    cx.fill_between(xs, 0, zs, color=F.GROUND, lw=0)
    cx.plot(xs, zs, color=F.GROUND_LINE, lw=0.9)
    ztoe = M.Z_OUT + M.S_C * M.L + M.D_UP
    F.dim(cx, (M.W / 2, 76.0), (M.WH, 76.0), 'B = %.0f m' % M.B)
    F.note(cx, 420, ztoe + M.S_S * 410 + 3, T('勾配 %.2f' % M.S_S, 'slope %.2f' % M.S_S), ha='center', va='bottom',
           color=F.TEXT, rotation=0)
    F.label(cx, 40, M.Z_OUT + M.S_C * M.L / 2, T('水路(幅 %.0f m)' % M.W, 'channel (%.0f m)' % M.W), ha='left', va='center')
    cx.set_xlim(-M.WH - 20, M.WH + 20)
    cx.set_ylim(0, 82)
    cx.set_xlabel(T('水路の軸からの横断距離 n (m)', 'distance from the channel axis n (m)'))
    cx.set_ylabel(T('標高 (m)', 'elevation (m)'))
    cx.set_title(T('(c) 横断(s = %.0f m。斜面は水路の方向に勾配なし)' % (M.L / 2),
                   '(c) Cross-section at s = %.0f m (hillslopes level along the channel)' % (M.L / 2)))
    F.grid(cx)

    # (d) 45° の出口の近く(セル): 水路のセルは角で接する
    nx, ny, rec = plan(dx, 45.0, T('(d) 45° の出口の近く(水路は斜めの 1 列。角で接する)',
                                   '(d) 45° near the outlet (one diagonal row; cells touch at corners)'),
                       lw=2.4, cells=True)
    i, r = rec[2]
    x, y = xy(i, r, ny)
    dx.set_xlim(x - 150, x + 150)
    dx.set_ylim(y - 150, y + 150)
    dx.title.set_fontsize(9)
    for t in dx.texts:
        t.set_clip_on(True)

    # (e) 縦断(水路の床と斜面の脚)
    s_end = M.L + M.L_EXT + (M.N_EXT + M.N_SEA) * M.DX
    sc = np.arange(M.DX / 2, s_end, M.DX)
    zc = np.where(sc < M.L + M.L_EXT + M.N_EXT * M.DX, M.Z_OUT + M.S_C * (M.L - sc), 0.0)
    xs, zs = F.steps(sc, zc)
    ex.axvspan(M.L, M.L + M.L_EXT, color=F.WINDOW, lw=0, zorder=0)
    ex.fill_between(xs, -2, zs, color=F.GROUND, lw=0)
    ex.plot(xs, zs, color=F.GROUND_LINE, lw=1.0, label=T('水路の床', 'channel bed'))
    sea = sc >= M.L + M.L_EXT + M.N_EXT * M.DX
    ex.fill_between(sc[sea][[0, -1]] + np.array([-M.DX / 2, M.DX / 2]), 0, M.H_SEA, color=F.WATER, lw=0)
    ex.plot([0, M.L + M.L_EXT], [ztoe, ztoe], color=F.TEXT2, lw=1.0, ls=(0, (4, 2)),
            label=T('斜面の脚(%.0f m。尾根は %.0f m)' % (ztoe, ztoe + M.S_S * M.B),
                    'hillslope foot (%.0f m; ridges at %.0f m)' % (ztoe, ztoe + M.S_S * M.B)))
    ex.axvline(M.L - M.DX / 2, color=LINES[0][0], lw=1.6)
    F.label(ex, M.L - M.DX / 2 + 8, 35, T('出口の測線(0°)', 'outlet transect (0°)'), ha='left', va='center')
    F.dim(ex, (35.0, M.Z_OUT + M.S_C * (M.L - 10.0)), (35.0, ztoe), '%.0f m' % M.D_UP, offset=(28, 0))
    F.dim(ex, (960.0, M.Z_OUT + M.S_C * 40.0), (960.0, ztoe), '%.0f m' % (ztoe - M.Z_OUT - M.S_C * 40.0), offset=(0, 0))
    F.note(ex, M.L + M.L_EXT / 2, 22, T('下流の区間\n(同じ断面。雨も降る)', 'downstream reach\n(same section; rain too)'),
           ha='center', va='center', color=F.TEXT)
    F.note(ex, s_end - 30, 6.0, T('延長 %d・海 %d セル' % (M.N_EXT, M.N_SEA), 'extension %d, sea %d cells' % (M.N_EXT, M.N_SEA)),
           ha='right', va='bottom', color=F.TEXT)
    F.dim(ex, (0.0, 4.0), (M.L, 4.0), T('流域 L = %.0f m(水路の勾配 %.2f)' % (M.L, M.S_C),
                                         'catchment L = %.0f m (channel slope %.2f)' % (M.L, M.S_C)))
    ex.set_xlim(-20, s_end + 20)
    ex.set_ylim(-2, 40)
    ex.set_xlabel(T('水路に沿う距離 s (m。上流端が 0)', 'distance along the channel s (m; 0 at the upstream end)'))
    ex.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ex.set_title(T('(e) 縦断。雨 %.1f mm/h を %.0f 分(全域。下流の区間にも)、計算 %.0f 時間、Δt = %.0f s'
                   % (C.I * 3.6e6, C.T_R / 60, C.T_END / 3600, 2.0),
                   '(e) Long profile. Rain %.1f mm/h for %.0f min (everywhere, the downstream reach too); %.0f h run, Δt = %.0f s'
                   % (C.I * 3.6e6, C.T_R / 60, C.T_END / 3600, 2.0)))
    ex.legend(loc='upper center', ncol=2)
    F.grid(ex)
    fig.subplots_adjust(top=0.92)
    F.save(fig, 'setup.webp')


def result():
    os.chdir(HERE)
    th = C.theory()
    tt = np.array([r[0] for r in th])
    qh = np.array([r[1] for r in th])
    qo = np.array([r[2] for r in th])
    res = {name: C.check_case('result_' + name, th) for name, _ in CASES}
    t50_th = res['r0']['t50_th']

    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 5, height_ratios=[1.35, 1.0], hspace=0.55, wspace=0.6)
    ax = fig.add_subplot(gs[0, 0:3])
    bx = fig.add_subplot(gs[0, 3:5])
    small = [fig.add_subplot(gs[1, k]) for k in range(5)]

    # (a) 出口
    F.band(ax, t50_th - C.TOL['t50'], t50_th + C.TOL['t50'], axis='x',
           label=T('t50 の許容(理論 ± %.0f 分)' % C.TOL['t50'], 't50 tolerance (theory ± %.0f min)' % C.TOL['t50']))
    ax.plot(tt, qo, color=F.THEORY, lw=1.6, label=T('理論解(運動学的波)', 'theory (kinematic wave)'))
    for k, (name, theta) in enumerate(CASES):
        t, q = C.read_flux(os.path.join('result_' + name, 'fluxes', 'flux0001.csv'))
        ax.plot(t, q, color=F.SERIES[k], lw=1.1, label='%g°' % theta)
    ax.axhline(0.5 * C.Q_TH, color=F.TEXT2, lw=0.8, ls=(0, (1.5, 1.5)))
    F.note(ax, 178, 0.5 * C.Q_TH + 0.08, T('理論のピークの半分', 'half of the theoretical peak'), ha='right', va='bottom')
    ax.set_xlim(0, 180)
    ax.set_ylim(0, 5.4)
    ax.set_xlabel(T('時刻 (分)', 'time (min)'))
    ax.set_ylabel(T('流量 Q (m³/s)', 'discharge Q (m³/s)'))
    ax.set_title(T('(a) 出口の流量(ピーク %.2f m³/s = i (2BL + WL))' % C.Q_TH,
                   '(a) Outlet discharge (peak %.2f m³/s = i (2BL + WL))' % C.Q_TH))
    ax.legend(loc='upper right')
    F.grid(ax)

    # (b) 斜面の脚
    bx.plot(tt, qh, color=F.THEORY, lw=1.6, label=T('理論解', 'theory'))
    for k, (name, theta) in enumerate(CASES):
        t, q = C.read_flux(os.path.join('result_' + name, 'fluxes', 'flux0002.csv'))
        bx.plot(t, q, color=F.SERIES[k], lw=1.1, label='%g°' % theta)
    bx.set_xlim(0, 180)
    bx.set_ylim(0, 2.8)
    bx.set_xlabel(T('時刻 (分)', 'time (min)'))
    bx.set_ylabel(T('流量 (m³/s)', 'discharge (m³/s)'))
    bx.set_title(T('(b) 斜面の脚(左岸側 × %.0f m)' % M.L, '(b) Hillslope foot (left bank × %.0f m)' % M.L))
    bx.legend(loc='upper right')
    F.grid(bx)

    # (c) 判定の値と許容の幅
    items = (('nrmse', T('NRMSE 出口', 'NRMSE outlet'), 0.0, C.TOL['nrmse'], lambda r: r['nrmse']),
             ('nrmse_h', T('NRMSE 斜面', 'NRMSE hillslope'), 0.0, C.TOL['nrmse_h'], lambda r: r['nrmse_h']),
             ('ratio', T('格子比', 'grid ratio'), 1 - C.TOL['ratio'], 1 + C.TOL['ratio'], lambda r: r['grid_ratio']),
             ('t50', T('t50 − 理論 (分)', 't50 − theory (min)'), -C.TOL['t50'], C.TOL['t50'], lambda r: r['t50'] - r['t50_th']),
             ('closure', T('収支', 'balance'), 1 - C.TOL['closure'], 1 + C.TOL['closure'], lambda r: r['closure']))
    for a, (key, lab, lo, hi, fn) in zip(small, items):
        F.band(a, lo, hi, label=T('許容', 'tolerance'))
        for k, (name, theta) in enumerate(CASES):
            a.plot([k], [fn(res[name])], marker='o', ms=6, color=F.SERIES[k], ls='none', label='%g°' % theta)
        pad = 0.35 * (hi - lo)
        a.set_ylim(lo - pad, hi + pad)
        a.set_xlim(-0.6, 1.6)
        a.set_xticks([0, 1])
        a.set_xticklabels(['0°', '45°'])
        a.set_title(lab, fontsize=9)
        F.grid(a, axis='y')
    small[0].set_ylim(0, C.TOL['nrmse'] * 1.35)
    small[1].set_ylim(0, C.TOL['nrmse_h'] * 1.35)
    small[0].legend(loc='upper left', fontsize=7)
    fig.text(0.07, 0.425, T('(c) 判定の値(Check_vshaped.py)。灰色の帯が許容の幅', '(c) Judged values (Check_vshaped.py); grey band = tolerance'),
             fontsize=10, ha='left', va='bottom')
    F.save(fig, 'result.webp')
    for name, theta in CASES:
        r = res[name]
        print('%g deg: area %.4f km2, NRMSE outlet %.4f, hillslope %.4f, peak %.3f, grid ratio %.4f, t50 %.0f (theory %.0f), '
              'closure %.4f, %s' % (theta, r['area'], r['nrmse'], r['nrmse_h'], r['peak'], r['grid_ratio'], r['t50'],
                                    r['t50_th'], r['closure'], 'PASS' if r['pass'] else 'FAIL'))


def main():
    setup()
    if all(os.path.exists(os.path.join(HERE, 'result_' + n, 'fluxes', 'flux0001.csv')) for n, _ in CASES):
        result()
    else:
        print('result_r0/ and result_r45/ are missing; run ./Run.sh first (only the setup figure was drawn)')


if __name__ == '__main__':
    main()
