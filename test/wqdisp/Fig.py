#!/usr/bin/env python3
"""test/wqdisp の図: 水質の分散(流れの方向 wq_disp_l・横断の方向 wq_disp_t)。

  python3 Fig.py        → figs/setup.svg(配置)・figs/result.svg(一様流と広がりの速さ)・figs/result_edge.svg(側方 Neumann の辺)・
                          figs/result_river.svg(10 km の川)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の条件(make_wqdisp.py)から描く。結果図は ./Run.sh の結果(result_<構成>/)を、検定
(Check_wqdisp.py)と同じ関数で読む。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_wqdisp as M  # noqa: E402
import Check_wqdisp as C  # noqa: E402

ON, OFF = F.SERIES[0], F.TEXT2                      # 分散あり・なし
LON, LAT = F.SERIES[0], F.SERIES[1]                 # 流れの方向・横断の方向


def panel(ax, title, xlabel, ylabel):
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    F.grid(ax)


def ellipse(ax, center, sl, st, deg, n=2.0, **kw):
    """流れの方向の標準偏差 sl、横断の方向の標準偏差 st の雲の、n 倍の楕円"""
    a, q = math.radians(deg), np.linspace(0, 2 * math.pi, 181)
    x, y = n * sl * np.cos(q), n * st * np.sin(q)
    ax.plot(center[0] + x * math.cos(a) - y * math.sin(a), center[1] + x * math.sin(a) + y * math.cos(a), **kw)


# ---------------------------------------------------------------------
# 配置図
# ---------------------------------------------------------------------
def setup():
    fig, (a, b, c) = F.figure(1, 3, width=11.0, height=4.1, gridspec_kw=dict(width_ratios=[1.1, 1.3, 0.85]))

    # (a) 一様流: 3 つの向きの雲
    t = C.times('u22')[-1]
    dl, dt, _d = C.coef('u22')
    sl, st = (math.sqrt(M.SIG0 ** 2 + 2 * d * t) for d in (dl, dt))
    for k, tag in enumerate(('u00', 'u22', 'u45')):
        g = M.FLOW[tag]
        ang = math.radians(g['deg'])
        x0, y0 = 0.0, [0.0, 200.0, 420.0][k]
        x1, y1 = x0 + M.U * t * math.cos(ang), y0 + M.U * t * math.sin(ang)
        ellipse(a, (x0, y0), M.SIG0, M.SIG0, 0, color=F.TEXT2, lw=1.2)
        ellipse(a, (x1, y1), sl, st, g['deg'], color=ON, lw=1.4)
        F.arrow(a, (x0, y0), (x1, y1))
        F.label(a, -330, y0, '%s: %g°\n%s' % (tag, g['deg'], T('セル %g m × %g m', '%g m × %g m cells') % (g['dx'], g['dy'])),
                ha='left', va='center')
    F.note(a, -330, 625, T('灰色: 初めの雲(2σ)、矢印: 流れの向き\n青: 80 秒後の理論(2σ)', 'gray: initial cloud (2σ), arrow: flow\nblue: theory after 80 s (2σ)'),
           ha='left', va='center')
    a.set_xlim(-340, 215)
    a.set_ylim(-90, 660)
    a.set_aspect('equal')
    a.set_title(T('(a) 一様流(水深 2 m、流速 1 m/s)', '(a) uniform flow (2 m deep, 1 m/s)'))
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')

    # (b) 1 セル幅の川 5 本
    cells, (nx, ny) = M.river_cells()
    dx = M.RIV['dx']
    names = dict(wide=T('幅 10 m', '10 m wide'), narrow=T('幅 5 m', '5 m wide'), levee=T('堤防つき、幅 10 m', 'with levees, 10 m wide'),
                 bend=T('曲がる川、幅 5 m', 'bending, 5 m wide'), diag=T('斜めの川、幅 5 m', 'diagonal, 5 m wide'))
    lev = cells['levee'][0][1]
    F.rect(b, 0, (ny - lev - 3) * dx, nx * dx, 7 * dx, F.WATER)
    for name, _pat, w, _bank in M.RIVERS:
        x, y = [(i - 0.5) * dx for i, _j, _s in cells[name]], [(ny - j + 0.5) * dx for _i, j, _s in cells[name]]
        b.plot(x, y, color=F.WATER_LINE, lw=2.6 if w == 0 else 1.6)
        k = min(range(len(x)), key=lambda q: abs(cells[name][q][2] - M.RIV['up']))
        b.plot([x[k]], [y[k]], marker='o', ms=5, color=F.TEXT, mec='white', mew=0.8, zorder=6)
    for q in (0.5, -0.5):
        b.plot([0, nx * dx], [(ny - lev + 0.5 + q) * dx] * 2, color=F.WALL, lw=1.0, zorder=5)
    for name, y in (('wide', 1440), ('narrow', 1355), ('levee', 1270), ('bend', 1180), ('diag', 895)):
        e = cells[name][-1]
        b.plot([nx * dx, nx * dx + 70], [(ny - e[1] + 0.5) * dx, y], color=F.TEXT2, lw=0.6)
        F.note(b, nx * dx + 85, y, names[name], ha='left', va='center', color=F.TEXT)
    b.plot([nx * dx] * 2, [0, ny * dx], color=F.TEXT2, lw=0.8)
    F.note(b, nx * dx + 85, 150, T('黒い点: 雲の中心\n流れは西から東へ\n東の辺から流出', 'dots: center of the cloud\nflow from west to east\noutflow at the east edge'), ha='left', va='center')
    b.set_xlim(0, nx * dx + 690)
    b.set_ylim(0, 1500)
    b.set_xticks(range(0, 801, 200))
    b.set_aspect('equal')
    b.set_title(T('(b) river: 1 セル幅の川', '(b) river: rivers one cell wide'))
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')

    # (c) 10 km の川 3 本
    cells, (nx, ny) = M.long_cells()
    dx = M.LNG['dx'] / 1000
    for k, (name, (_h, src, probes)) in enumerate(M.place_long().items()):
        xy = lambda q: ((q[0] - 0.5) * dx, (ny - q[1] + 0.5) * dx)
        p = np.array([xy(q) for q in cells[name]])
        c.plot(p[:, 0], p[:, 1], color=F.WATER_LINE, lw=1.8, zorder=2)
        c.plot(*xy(src), marker='v', ms=8, color=F.SERIES[1], mec='white', mew=0.8, ls='none', zorder=6,
               label=T('流れ込み(10 分間)', 'release (10 min)') if k == 0 else None)
        c.plot(*zip(*(xy(q) for q in probes)), marker='o', ms=5, color=F.TEXT, mec='white', mew=0.8, ls='none', zorder=6,
               label=T('2.5・5・10 km 先', '2.5, 5, 10 km below') if k == 0 else None)
    F.note(c, 0.3, 16.75, T('まっすぐな川', 'straight'), ha='left', va='top', color=F.TEXT)
    F.note(c, 0.3, 11.9, T('曲がる川', 'bending'), ha='left', va='top', color=F.TEXT)
    F.note(c, 5.6, 4.2, T('斜めの川', 'diagonal'), ha='left', va='top', color=F.TEXT)
    c.legend(loc='lower right')
    c.set_xlim(0, nx * dx)
    c.set_ylim(0, ny * dx + 0.4)
    c.set_aspect('equal')
    c.set_title(T('(c) long: 10 km の川', '(c) long: rivers of 10 km'))
    c.set_xlabel('x (km)')
    c.set_ylabel('y (km)')
    fig.tight_layout()
    F.save(fig, 'setup.svg')


# ---------------------------------------------------------------------
# 一様流と、広がりの速さ
# ---------------------------------------------------------------------
def draw_cloud(ax):
    """u22 の 80 秒後の雲(分散あり・なし)と、理論の 2 次のモーメントの正規分布"""
    c = M.FLOW['u22']
    k = len(C.times('u22')) - 1
    t = C.times('u22')[k]
    dl, dt, _d = C.coef('u22')
    x = (np.arange(1, c['nx'] + 1) - c['i0']) * c['dx']
    y = (c['j0'] - np.arange(1, c['ny'] + 1)) * c['dy']
    lv = (math.exp(-2.0), math.exp(-0.5))
    off = C.moments('u22off', 'u22', k)
    for case, col, mom in (('u22off', OFF, off), ('u22', ON, (off[0] + 2 * dl * t, off[1] + 2 * dt * t))):
        g = np.array(C.grid(case, 'C', k, c['nx'], c['ny']))
        peak = 100.0 * M.SIG0 ** 2 / math.sqrt(mom[0] * mom[1])       # 同じ量・同じ広がりの正規分布の山の高さ
        ax.contour(x, y, g / peak, levels=lv, colors=[col], linewidths=1.6)
        a = math.radians(c['deg'])
        cen = (M.U * t * math.cos(a), M.U * t * math.sin(a))
        for n in (1.0, 2.0):
            ellipse(ax, cen, math.sqrt(mom[0]), math.sqrt(mom[1]), c['deg'], n, color=F.THEORY, lw=1.0, ls=(0, (4, 3)), zorder=5)
    h = [ax.plot([], [], color=col, lw=lw, ls=ls)[0] for col, lw, ls in ((ON, 1.6, '-'), (OFF, 1.6, '-'), (F.THEORY, 1.0, (0, (4, 3))))]
    ax.legend(h, [T('分散あり', 'with the dispersion'), T('分散なし', 'without'), T('理論(1σ・2σ)', 'theory (1σ, 2σ)')], loc='upper left')
    ax.set_aspect('equal')
    ax.set_xlim(-60, 210)
    ax.set_ylim(-75, 185)
    F.arrow(ax, (110, -55), (110 + 50 * math.cos(math.radians(22.5)), -55 + 50 * math.sin(math.radians(22.5))),
            T('流れ', 'flow'), text_xy=(104, -58), ha='right', va='center')
    panel(ax, T('(a) 22.5° の流れの 80 秒後の雲(u22)', '(a) Cloud after 80 s, flow at 22.5° (u22)'), 'x (m)', 'y (m)')


def draw_rates(ax):
    """構成ごとの広がりの速さ K(計算の印と、理論の縦線)"""
    rows = []
    for tag, geo in (('u00', 'u00'), ('u22', 'u22'), ('u45', 'u45'), ('iso', 'u22'), ('over', 'u22')):
        t = C.times(tag)
        k = [p - q for p, q in zip(C.growth(tag, geo, t)[-1], C.growth(geo + 'off', geo, t)[-1])]
        dl, dt, dc = C.coef(tag)
        f = C.LIMIT / C.snum(tag, geo) if tag == 'over' else 1.0
        rows.append((tag, k[0], k[1], dl * f + dc, dt * f + dc))
    cells, (nx, ny) = M.river_cells()
    t = C.times('river')
    n, dl = len(t) - 1, C.coef('river')[0]
    lab = dict(wide=T('river 幅 10 m', 'river 10 m'), narrow=T('river 幅 5 m', 'river 5 m'), levee=T('river 堤防', 'river levee'),
               bend=T('river 曲がる', 'river bend'), diag=T('river 斜め', 'river diagonal'))
    for name, *_r in M.RIVERS:
        v = [C.along(c, cells[name], q, nx, ny) for c in ('river', 'riveroff') for q in (n - 1, n)]
        rows.append((lab[name], ((v[1] - v[0]) - (v[3] - v[2])) / (2 * (t[n] - t[n - 1])), None, dl, None))
    for y, (_n, kl, kt, wl, wt) in enumerate(rows):
        ax.plot([wl, wl], [y - 0.36, y + 0.36], color=F.THEORY, lw=1.4, zorder=3, label=T('理論', 'theory') if y == 0 else None)
        ax.plot([kl], [y], ls='none', marker='o', ms=7, color=LON, mec='white', mew=0.8, zorder=5, label=T('流れの方向', 'along the flow') if y == 0 else None)
        if kt is not None:
            ax.plot([wt, wt], [y - 0.36, y + 0.36], color=F.THEORY, lw=1.4, zorder=3)
            ax.plot([kt], [y], ls='none', marker='s', ms=6, color=LAT, mec='white', mew=0.8, zorder=5, label=T('横断の方向', 'across the flow') if y == 0 else None)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 36)
    ax.legend(loc='lower right')
    ax.set_title(T('(b) 広がりの速さ(あり − なし)', '(b) Rate of spreading (with minus without)'))
    ax.set_xlabel(T('K = モーメントの増分 ÷ 2Δt (m²/s)', 'K = growth of the moment / 2Δt (m²/s)'))
    F.grid(ax, 'x')


def draw_sharp(ax):
    """角ばった雲の、広がりの速さ ÷ 与えた係数"""
    t = C.times('sharp')
    dl, dt, _d = C.coef('sharp')
    k = C.growth('sharp', 'sharp', t)
    x = [(p + q) / 2 for p, q in zip(t, t[1:])]
    ax.axhline(1.0, color=F.THEORY, lw=1.2, label=T('理論', 'theory'))
    ax.plot(x, [r[1] / dt for r in k], color=LAT, lw=2, marker='s', ms=6, mec='white', mew=0.8, label=T('横断の方向 ÷ D_T', 'across the flow / D_T'))
    ax.plot(x, [r[0] / dl for r in k], color=LON, lw=2, marker='o', ms=7, mec='white', mew=0.8, label=T('流れの方向 ÷ D_L', 'along the flow / D_L'))
    ax.set_xlim(0, 80)
    ax.set_ylim(0, 2.8)
    ax.legend(loc='upper right')
    panel(ax, T('(c) 角ばった雲(sharp、D_L/D_T = 24.7)', '(c) Sharp cloud (sharp, D_L/D_T = 24.7)'), T('時刻 (秒)', 'time (s)'), T('広がりの速さの比', 'ratio of the rates'))


def result():
    fig, ax = F.figure(1, 3, width=11.0, height=4.0, gridspec_kw=dict(width_ratios=[1.15, 1.1, 0.95]))
    draw_cloud(ax[0])
    draw_rates(ax[1])
    draw_sharp(ax[2])
    fig.tight_layout()
    F.save(fig, 'result.svg')


# ---------------------------------------------------------------------
# 側方 Neumann の辺
# ---------------------------------------------------------------------
def result_edge():
    c, t = M.FLOW['edge'], C.times('edge')
    n = len(t) - 1
    read = lambda case, k: np.array(C.grid(case, 'C', k, c['nx'], c['ny']))
    first, on, off = read('edge', 0), read('edge', n), read('edgeoff', n)
    x = (np.arange(c['nx']) + 0.5) * c['dx']
    y = (c['ny'] - np.arange(c['ny']) - 0.5) * c['dy']
    lx, ly = c['nx'] * c['dx'], c['ny'] * c['dy']
    fig, (a, b) = F.figure(1, 2, width=9.4, height=4.1, gridspec_kw=dict(width_ratios=[1.15, 1.0]))

    # (a) 等値線: 初めと 80 秒後
    lv = (10, 50, 90, 110, 150, 190)                     # 100 は、前線から離れた平らな所の値なので引かない
    a.contour(x, y, first, levels=lv, colors=[OFF], linewidths=0.7)
    q = a.contour(x, y, on, levels=lv, colors=[ON], linewidths=1.5)
    a.clabel(q, fmt='%g', fontsize=8)
    F.rect(a, 0, 0, lx, ly, 'none', ec=F.TEXT, lw=1.4)
    F.note(a, lx / 2, ly + 10, T('4 辺とも側方 Neumann(型 3)', 'side Neumann on all four edges (type 3)'), ha='center', va='bottom')
    ang = math.radians(c['deg'])
    F.arrow(a, (45, 40), (45 + 95 * math.cos(ang), 40 + 95 * math.sin(ang)), T('流れ', 'flow'), text_xy=(150, 70), ha='left', va='center')
    a.plot([], [], color=OFF, lw=0.7, label=T('初め', 'at the start'))
    a.plot([], [], color=ON, lw=1.5, label=T('80 秒後', 'after 80 s'))
    a.legend(loc='lower right', bbox_to_anchor=(0.975, 0.06))
    a.set_xlim(-10, lx + 10)
    a.set_ylim(-10, ly + 45)
    a.set_aspect('equal')
    a.set_title(T('(a) 濃度の等値線 (mg/L)', '(a) Contours of the concentration (mg/L)'))
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')

    # (b) 北の辺に接する行の前線と、理論
    var = C.front(off[0], c['dx']) + 2 * C.edge_coef(t[0], t[n])[0] * (t[n] - t[0])
    w = off[0][:-1] - off[0][1:]
    mean = float((w * (x[:-1] + x[1:]) / 2).sum() / w.sum())
    th = [M.DC / 2 * math.erfc((v - mean) / math.sqrt(2 * var)) for v in x]
    mid = c['ny'] // 2
    b.plot(x, first[0], color=OFF, lw=1.0, ls=(0, (1, 2)), label=T('初め', 'at the start'))
    b.plot(x, off[0], color=OFF, lw=1.2, label=T('分散なし', 'without dispersion'))
    b.plot(x, on[0], color=ON, lw=2.4, label=T('分散あり', 'with dispersion'))
    b.plot(x[::4], (on[mid] - on[mid][-1] + on[0][-1])[::4], ls='none', marker='o', ms=5, mfc='white', mec=ON, mew=1.2, zorder=6,
           label=T('分散あり、中央の行', 'the same, middle row'))
    b.plot(x, th, color=F.THEORY, lw=1.1, ls=(0, (4, 3)), label=T('理論', 'theory'))
    b.legend(loc='upper right')
    b.set_xlim(0, lx)
    b.set_ylim(0, 105)
    panel(b, T('(b) 北の辺に接する行の濃度(80 秒後)', '(b) Row at the north edge after 80 s'), 'x (m)', T('濃度 (mg/L)', 'concentration (mg/L)'))
    fig.tight_layout()
    F.save(fig, 'result_edge.svg')


# ---------------------------------------------------------------------
# 10 km の川
# ---------------------------------------------------------------------
def result_river():
    u, d, c0, t0, dur = C.long_theory()
    fig, axs = F.figure(1, 3, width=11.0, height=3.7, sharey=True)
    title = dict(straight=T('(a) まっすぐな川', '(a) Straight river'), bend=T('(b) 曲がる川(東・東・北東)', '(b) Bending river (E, E, NE)'),
                 diag=T('(c) 斜めの川', '(c) Diagonal river'))
    n = 0
    for ax, (name, (_h, src, probes)) in zip(axs, M.place_long().items()):
        for q, p in enumerate(probes):
            n += 1
            on, off = np.array(C.probe('long', n)), np.array(C.probe('longoff', n))
            ts = np.arange(0.0, 12601.0, 30.0)
            ex = [c0 * C.exact(p[2] - src[2], x - t0, u, d, dur) for x in ts]
            ax.plot(off[:, 0] / 60, off[:, 1], color=OFF, lw=1.0, label=T('分散なし', 'without the dispersion') if q == 0 else None)
            ax.plot(on[:, 0] / 60, on[:, 1], color=ON, lw=2.0, label=T('分散あり', 'with the dispersion') if q == 0 else None)
            ax.plot(ts / 60, ex, color=F.THEORY, lw=1.1, ls=(0, (4, 3)), label=T('解析解', 'analytical') if q == 0 else None)
            m = off[off[:, 1].argmax()]
            F.note(ax, m[0] / 60, m[1] + 0.3, '%g km' % (M.LNG['probes'][q] / 1000), ha='center', va='bottom')
        panel(ax, title[name], T('時刻 (分)', 'time (min)'), T('濃度 (mg/L)', 'concentration (mg/L)') if ax is axs[0] else '')
        ax.set_xlim(20, 210)
        ax.set_ylim(0, 23)
    axs[1].legend(loc='upper right')
    fig.tight_layout()
    F.save(fig, 'result_river.svg')


if __name__ == '__main__':
    setup()
    result()
    result_edge()
    result_river()
