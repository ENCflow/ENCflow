#!/usr/bin/env python3
"""test/scalarflux の図: スカラーを運ぶ流量の組み替え(f_scalar_flux)と、浮遊砂の横の混合(susp_disp_t)。

  python3 Fig.py        → figs/setup.svg(雲・溝・横の混合の配置)・figs/setup_pond.webp(池の配置)・
                          figs/setup_stream.svg(水面より高い岸に挟まれた川)・figs/result.svg(雲の広がり・溝の河床・横の混合)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の条件(make_scalarflux.py と data_scalarflux/)から描く。結果図は ./Run.sh の結果(result_<構成>/・
save_<構成>/)を、検定(Check_scalarflux.py)と同じ関数で読む。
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
import make_scalarflux as M  # noqa: E402
import Check_scalarflux as C  # noqa: E402

ON, OFF = F.SERIES[0], F.SERIES[1]                  # 組み替えあり・なし
SQ2 = math.sqrt(2.0)


def panel(ax, title, xlabel, ylabel, axis='both'):
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    F.grid(ax, axis)


def data(name):
    return np.loadtxt(os.path.join(M.OUT, name))


# ---------------------------------------------------------------------
# 配置図
# ---------------------------------------------------------------------
def setup():
    fig, ((a, b), (c, d)) = F.figure(2, 2, width=9.6, height=8.0, gridspec_kw=dict(height_ratios=[1.25, 1.0]))

    # (a) 一様流の雲
    q = np.linspace(0, 2 * math.pi, 181)
    half = 210.0
    a.plot(2 * M.CSIG * np.cos(q), 2 * M.CSIG * np.sin(q), color=F.TEXT2, lw=1.4)
    for deg in M.CDEG + M.CMORE:
        t = math.radians(deg)
        e = np.array([math.cos(t), math.sin(t)])
        F.arrow(a, tuple(e * 45), tuple(e * M.CU * M.CTT), lw=1.2)
        F.label(a, *(e * (M.CU * M.CTT + 20)), '%g°' % deg, ha='center', va='center')
    a.set_xlim(-half, half)
    a.set_ylim(half, -half)
    a.set_aspect('equal')
    a.set_title(T('(a) 雲: 一様な流れ', '(a) Clouds in uniform flow'))
    a.set_xlabel('x (m)')
    a.set_ylabel(T('y (m、下が南)', 'y (m, south is down)'))
    F.note(a, -half + 12, -half + 10, T('水域は 800 m 四方(雲のまわりだけを示す)\n4 辺とも側方 Neumann',
                                         'the water is 800 m square (only the middle is shown)\nside Neumann on the four edges'), ha='left', va='top')
    F.note(a, -half + 12, half - 10, T('灰色: 初めの雲(2σ)\n矢印: 流れの向きと 100 秒間の移動', 'gray: initial cloud (2σ)\narrows: flow direction and travel in 100 s'), ha='left', va='bottom')

    # (b) trench45 の平面(溝の線と判定の区間)
    n = M.TN45
    p = [(0, -M.TW45), (n, n - M.TW45), (n, n), (n - M.TW45, n), (0, M.TW45), (0, 0)]
    b.fill(*zip(*p), color=F.WATER, lw=0)
    s1, s2 = (np.array(C.WIN45) - 1) / 2
    w = [(s1 + (k + 0.5) / 2, s1 - (k + 0.5) / 2) for k in (-M.TW45, M.TW45)] + [(s2 + (k + 0.5) / 2, s2 - (k + 0.5) / 2) for k in (M.TW45, -M.TW45)]
    b.fill(*zip(*w), color=F.SERIES[3], lw=0, zorder=2)
    b.plot([0, n], [0, n], color=F.WATER_LINE, lw=1.6, zorder=3)
    F.label(b, s2 + 11, s2 - 14, T('判定の区間', 'judged part'), ha='left', va='center')
    F.arrow(b, (22, 58), (50, 86), T('流れ', 'flow'), text_xy=(20, 56), ha='right', va='center')
    b.set_xlim(0, n)
    b.set_ylim(n, 0)
    b.set_aspect('equal')
    b.set_title(T('(b) 溝: 45° の水路(trench45)', '(b) Trench at 45° (trench45)'))
    b.set_xlabel(T('列', 'column'))
    b.set_ylabel(T('行', 'row'))

    # (c) 溝の横断
    x = np.arange(-M.TW45, M.TW45 + 1)
    z = np.where(x == 0, -(M.TH2 - M.TH), 0.0)
    F.section(c, x, z, np.full(x.size, M.TH), zmin=-0.45)
    F.dim(c, (-3, 0), (-3, M.TH), '%g m' % M.TH, offset=(-0.75, 0))
    F.dim(c, (0, -(M.TH2 - M.TH)), (0, M.TH), '%g m' % M.TH2, offset=(0.95, 0.1))
    c.set_xlim(-M.TW45 - 0.5, M.TW45 + 0.5)
    c.set_ylim(-0.45, 0.62)
    c.set_title(T('(c) 溝の横断(流れは紙面に直角)', '(c) Section across the trench'))
    c.set_xlabel(T('溝から数えた列(1 列 = 1 セル)', 'line counted from the trench (one cell each)'))
    c.set_ylabel(T('床からの高さ (m)', 'height above the bed (m)'))

    # (d) 横の混合
    lx, ly = M.MNX * M.TDX, M.MNY * M.TDX
    F.rect(d, 0, 0, lx, ly, F.WATER)
    ym = (M.MNY - M.MROW + 0.5) * M.TDX
    F.rect(d, 0, ym - M.TDX / 2, lx, M.TDX, '#8dbbf0')
    F.rect(d, (C.WINM[0] - 1) * M.TDX, 0, (C.WINM[1] - C.WINM[0] + 1) * M.TDX, ly, 'none', ec=F.SERIES[3], lw=1.8, zorder=4)
    F.arrow(d, (-65, ym + 62), (0, ym + 62))
    F.arrow(d, (-65, ym - 62), (0, ym - 62))
    F.arrow(d, (-65, ym), (0, ym), color=F.SERIES[7], lw=2.2)
    F.note(d, -72, ym, T('濃度\n2 倍', 'twice the\nconc.'), ha='right', va='center', color=F.TEXT)
    F.note(d, lx / 2, ly + 6, T('側方 Neumann', 'side Neumann'), ha='center', va='bottom')
    F.note(d, lx / 2, -6, T('側方 Neumann', 'side Neumann'), ha='center', va='top')
    F.label(d, (C.WINM[0] + C.WINM[1] - 1) / 2 * M.TDX, ly - 24, T('判定の区間', 'judged part'), ha='center', va='center')
    d.set_xlim(-190, lx + 5)
    d.set_ylim(-60, ly + 60)
    d.set_yticks([0, 100, 200])
    d.set_xticks([0, 200, 400, 600])
    d.set_aspect('equal')
    d.set_title(T('(d) 横の混合(mix)', '(d) Lateral mixing (mix)'))
    d.set_xlabel('x (m)')
    d.set_ylabel('y (m)')
    fig.tight_layout()
    F.save(fig, 'setup.svg')


def setup_pond():
    z, h, rw, gv = (data('%s_pond.txt' % n) for n in ('z', 'h', 'rw', 'gv'))
    x, y = np.arange(M.PNX + 1) * M.PDX, np.arange(M.PNY + 1) * M.PDY
    fig, (a, b) = F.figure(1, 2, width=10.6, height=3.9)
    eta0 = np.where(h > 0, z + h, np.nan)
    case = 'pond'
    h1 = np.array(C.bil(case, 'H', 9998, M.PNX))
    eta1 = np.where(h1 > 1e-3, z + h1, np.nan)
    lv = F.plt.Normalize(0.0, 1.7)
    for ax, eta, title in ((a, eta0, T('(a) 初めの水位', '(a) Water level at the start')),
                           (b, eta1, T('(b) 300 秒後の水位(pond)', '(b) Water level after 300 s (pond)'))):
        ax.pcolormesh(x, y, z, cmap='Greys', vmin=-3.0, vmax=4.5, rasterized=True)
        m = ax.pcolormesh(x, y, eta, cmap='Blues', norm=lv, rasterized=True)
        for j, i in zip(*np.nonzero(rw)):
            F.rect(ax, i * M.PDX, j * M.PDY, M.PDX, M.PDY, 'none', ec=F.WALL, lw=1.1, zorder=4)
        for j, i in zip(*np.nonzero(gv < 1.0)):
            F.rect(ax, i * M.PDX, j * M.PDY, M.PDX, M.PDY, 'none', ec=F.SERIES[1], lw=0.6, zorder=3)
        ax.set_aspect('equal')
        ax.set_ylim(y[-1], 0)
        ax.set_title(title)
        ax.set_xlabel('x (m)')
    a.set_ylabel(T('y (m、下が南)', 'y (m, south is down)'))
    i1, j1 = 11, 10                              # 破堤口の辺の、北側のセル(param_pond.txt の br_cell)
    a.plot([(i1 - 1) * M.PDX, i1 * M.PDX], [j1 * M.PDY] * 2, color=F.SERIES[7], lw=3.5, zorder=6)
    a.plot([(i1 - 0.5) * M.PDX, 165], [j1 * M.PDY, 38], color=F.SERIES[7], lw=0.9, zorder=6)
    F.label(a, 168, 34, T('2 分で消える堤防', 'levee removed in 2 min'), ha='left', va='center')
    cb = fig.colorbar(m, ax=(a, b), fraction=0.025, pad=0.02)
    cb.set_label(T('水位 (m)。灰色は乾いた地盤', 'water level (m); gray: dry ground'))
    F.save(fig, 'setup_pond.webp')


def setup_stream():
    n = M.SN
    h, z = (np.array(a) for a in C.state('stream', n)[:2])
    fig, (a, b) = F.figure(1, 2, width=10.0, height=4.4, gridspec_kw=dict(width_ratios=[1.0, 1.25]))

    # (a) 平面
    F.rect(a, 0, 0, n, n, F.GROUND)
    for j, i in zip(*np.nonzero(h > 1.0e-3)):
        F.rect(a, i, j, 1, 1, F.WATER_LINE if i == j else F.WATER)
    F.cellgrid(a, 0, n, 0, n, color='white')
    F.arrow(a, (-1.6, -1.6), (0.3, 0.3))
    F.arrow(a, (-2.6, 7.0), (-0.1, 7.0))
    F.label(a, -1.9, -1.5, T('川の水\n100 mg/L', 'stream water\n100 mg/L'), ha='right', va='center')
    F.label(a, -2.8, 7.0, T('岸の水\n0 mg/L', 'bank water\n0 mg/L'), ha='right', va='center')
    k = 7                                        # 川をまたぐリンク: 南西の岸のセル (行 k + 1, 列 k) から北東の岸のセル (行 k, 列 k + 1) へ
    F.arrow(a, (k + 0.5, k + 1.5), (k + 1.5, k + 0.5), color=F.SERIES[1], lw=2.4)
    F.note(a, n - 0.4, 0.5, T('北東の岸', 'north-eastern bank'), ha='right', va='top')
    F.note(a, 0.6, n - 0.5, T('南西の岸', 'south-western bank'), ha='left', va='bottom')
    a.set_xlim(-0.2, n)
    a.set_ylim(n, -0.2)
    a.set_aspect('equal')
    a.set_xticks([0, 4, 8, 12, 16])
    a.set_yticks([0, 4, 8, 12, 16])
    a.set_title(T('(a) 平面(1 マス = 10 m)', '(a) Plan (one square = 10 m)'), pad=14)
    a.set_xlabel(T('列(縦の目盛りは行。下が南)', 'column (vertical axis: row, south is down)'))

    # (b) 断面: 川のセル (9, 9) と、川からの距離が同じ向きに並ぶ両岸のセル。高さは川の床から
    m, half = 8, 4
    cells = [(m - w // 2, m + (w + 1) // 2) for w in range(-half, half + 1)]          # (行, 列)。列 − 行 = w
    zb = np.array([z[c] + M.SSL * (sum(c) - 2 * m) * M.SDX / SQ2 for c in cells]) - z[m, m]        # 川に沿う勾配の分を除く
    eta = zb + np.array([h[c] for c in cells])
    x = np.arange(-half, half + 1)
    F.section(b, x, zb, eta, zmin=-0.3)
    F.dim(b, (0, 0), (0, h[m, m]), '%.2f m' % h[m, m], offset=(0.0, 0.0))
    F.dim(b, (-0.62, eta[half]), (-0.62, zb[half - 1]), '%.2f m' % (zb[half - 1] - eta[half]), offset=(-0.75, -0.02))
    b.annotate('', xy=(1, eta[half + 1] + 0.03), xytext=(-1, eta[half - 1] + 0.03),
               arrowprops=dict(arrowstyle='-|>', color=F.SERIES[1], lw=2.2, shrinkA=0, shrinkB=0, mutation_scale=13, connectionstyle='arc3,rad=-0.25'))
    F.label(b, 0.1, 1.22, T('川をまたぐ斜めのリンク', 'diagonal link across the stream'), ha='center', va='bottom')
    F.note(b, -half - 0.4, eta[0] + 0.04, T('薄い水(数 mm)', 'thin water (a few mm)'), ha='left', va='bottom')
    b.set_xlim(-half - 0.5, half + 0.5)
    b.set_ylim(-0.3, 1.55)
    b.set_xticks(x)
    b.set_title(T('(b) 川を横切る断面(10 分後)', '(b) Section across the stream (after 10 minutes)'), pad=14)
    b.set_xlabel(T('川から数えた列(右が北東)', 'line counted from the stream (right: north-east)'))
    b.set_ylabel(T('川の床からの高さ (m)', 'height above the bed of the stream (m)'))
    fig.tight_layout()
    F.save(fig, 'setup_stream.svg')


# ---------------------------------------------------------------------
# 結果
# ---------------------------------------------------------------------
def draw_clouds(ax):
    """向き 22.5° の雲の 100 秒後の形(組み替えなし・あり)"""
    deg = 22.5
    t = math.radians(deg)
    x = (np.arange(M.CN) + 0.5 - M.CN / 2) * 10.0
    cen = np.array([math.cos(t), math.sin(t)]) * M.CU * M.CTT
    q = np.linspace(0, 2 * math.pi, 181)
    ax.plot(2 * M.CSIG * np.cos(q), 2 * M.CSIG * np.sin(q), color=F.TEXT2, lw=1.2, label=T('初めの雲(2σ)', 'initial cloud (2σ)'))
    for case, col, name in (('c01_022', OFF, T('組み替えなし', 'option off')), ('c11_022', ON, T('組み替えあり', 'option on'))):
        m = C.moments(case, C.LAST)
        g = np.array(C.bil(case, 'C', C.LAST, M.CN))
        peak = 100.0 * M.CSIG ** 2 / math.sqrt(m[3] * m[4])
        ax.contour(x, x, g / peak, levels=(math.exp(-2.0), math.exp(-0.5)), colors=[col], linewidths=1.8)
        dn, dl = C.spread(M.CLOUD[case][0], deg, 10.0, 10.0)
        sl, sn = (math.sqrt(M.CSIG ** 2 + 2 * v * M.CTT) for v in (dl, dn))
        for n in (1, 2):
            u, v = n * sl * np.cos(q), n * sn * np.sin(q)
            ax.plot(cen[0] + u * math.cos(t) - v * math.sin(t), cen[1] + u * math.sin(t) + v * math.cos(t), color=F.THEORY, lw=0.9, ls=(0, (4, 3)), zorder=5)
        ax.plot([], [], color=col, lw=1.8, label=name)
    ax.plot([], [], color=F.THEORY, lw=0.9, ls=(0, (4, 3)), label=T('理論(1σ・2σ)', 'theory (1σ, 2σ)'))
    F.arrow(ax, (-40, 88), (-40 + 60 * math.cos(t), 88 + 60 * math.sin(t)), T('流れ', 'flow'), text_xy=(-46, 88), ha='right', va='center')
    ax.set_aspect('equal')
    ax.set_xlim(-75, 185)
    ax.set_ylim(150, -90)
    ax.legend(loc='upper left', ncol=2)
    panel(ax, T('(a) 22.5° の流れの 100 秒後の雲(1 次風上)', '(a) Clouds after 100 s, flow at 22.5° (first-order upwind)'), 'x (m)', 'y (m)')


def draw_angle(ax):
    """流れを横切る方向の数値拡散と、流れの向き"""
    th = np.linspace(0, 45, 181)
    ud = M.CU * 10.0
    for flux, col, name in ((0, OFF, T('組み替えなし', 'option off')), (1, ON, T('組み替えあり', 'option on'))):
        ax.plot(th, [C.spread(flux, v, 10.0, 10.0)[0] / ud for v in th], color=F.THEORY, lw=1.2, zorder=2,
                label=T('理論(1 次風上)', 'theory (first-order upwind)') if flux == 0 else None)
        for scheme, mk, fc, sname in ((1, 'o', col, T('1 次風上', 'first-order upwind')), (3, 's', 'white', 'MUSCL')):
            ax.plot(M.CDEG, [C.growth('c%d%d_%03d' % (flux, scheme, int(v)))[0] / ud for v in M.CDEG], ls='none', marker=mk, ms=7, mfc=fc, mec=col,
                    mew=1.6, zorder=5, clip_on=False, label='%s, %s' % (name, sname) if F.EN else '%s、%s' % (name, sname))
    ax.set_xlim(0, 45)
    ax.set_ylim(0, 0.46)
    ax.set_xticks([0, 10, 22.5, 35, 45])
    ax.legend(loc='upper right', ncol=1)
    panel(ax, T('(b) 流れを横切る方向の数値拡散', '(b) Numerical diffusion across the flow'), T('格子の軸と流れの角度 (°)', 'angle between the flow and the grid axis (°)'), 'D / (U Δ)')


def draw_trench(ax):
    """溝の構成の、180〜360 秒の河床の変化"""
    for base, ls, mk, nm in (('trench0', '-', 'o', T('軸の向き', 'grid axis')), ('trench45', (0, (4, 2)), 's', '45°')):
        for case, col, name in ((base + 'off', OFF, T('組み替えなし', 'option off')), (base, ON, T('組み替えあり', 'option on'))):
            p = C.profile(case)
            ax.plot(list(p), list(p.values()), color=col, lw=2, ls=ls, marker=mk, ms=6, mec='white', mew=0.8, zorder=4 if col == ON else 3,
                    label=('%s, %s' if F.EN else '%s、%s') % (name, nm))
    ax.axhline(0, color=F.TEXT2, lw=0.8)
    ax.set_xticks(range(-M.TW45, M.TW45 + 1))
    ax.legend(loc='lower left')
    panel(ax, T('(c) 溝の河床の変化(180〜360 秒)', '(c) Bed change of the trench (180-360 s)'), T('溝から数えた列', 'line counted from the trench'),
          T('河床の変化 (m)', 'bed change (m)'))


def draw_mix(ax):
    """余分な砂の横断分散"""
    d, th, u, _us = C.mixing('mix')
    x = (np.arange(M.MNX) + 0.5) * M.TDX
    i1, i2 = C.WINM
    k = M.MWF / M.MH
    F.band(ax, (i1 - 1) * M.TDX, i2 * M.TDX, T('判定の区間', 'judged part'), axis='x')
    for case, col, name in (('mixoff', OFF, T('組み替えなし', 'option off')), ('mix', ON, T('組み替えあり', 'option on'))):
        v = np.sqrt(C.plume(case)[0])[:-1]
        ax.plot(x[:-1], v, color=col, lw=2, label=name)
    v0 = C.plume('mix')[0][i1 - 1]
    ax.plot(x[i1 - 1:i2], np.sqrt(v0 + 2 * th * (x[i1 - 1:i2] - x[i1 - 1]) / (u + k * M.TDX)), color=F.THEORY, lw=1.2, ls=(0, (4, 3)), zorder=5,
            label=T('理論(D = 0.6 h u*)', 'theory (D = 0.6 h u*)'))
    ax.set_xlim(0, M.MNX * M.TDX)
    ax.set_ylim(0, None)
    ax.legend(loc='upper left')
    panel(ax, T('(d) 余分な砂の横の広がり(標準偏差)', '(d) Lateral spread of the extra sand (standard deviation)'), T('流入からの距離 (m)', 'distance from the inflow (m)'), 'σ (m)')


def result():
    fig, ax = F.figure(2, 2, width=11.0, height=8.0)
    draw_clouds(ax[0, 0])
    draw_angle(ax[0, 1])
    draw_trench(ax[1, 0])
    draw_mix(ax[1, 1])
    fig.tight_layout()
    F.save(fig, 'result.svg')


if __name__ == '__main__':
    setup()
    setup_pond()
    setup_stream()
    result()
