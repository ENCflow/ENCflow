#!/usr/bin/env python3
"""test/saltwedge の図: 川の流れと釣り合って止まった塩水くさび・止まった水の中を進む塩水と、理論。

  python3 Fig.py        → figs/setup.svg(縦断・河口の格子 4 つ・ロック交換の初めの状態)・figs/saltwedge.svg(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は make_saltwedge.py の定数と、それが data_saltwedge/ に書いた格子から描く。結果図は ./Run.sh の結果
(result_<構成>/ の H・Hss)を読み、Check_saltwedge.py と同じ関数(grid・profile・tip・theory)で横断面の平均と
くさびの長さを求める。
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
from matplotlib.patches import Patch  # noqa: E402

import make_saltwedge as M  # noqa: E402
import Check_saltwedge as C  # noqa: E402

SALT = '#2f6fb0'        # 塩水(配置図・縦断)
SALT_SEA = '#7fb0dd'    # 海域マスク(全層が塩水)
SEA = '#a9cdeb'         # 計算する海


def wedge(case, n=None):
    """横断面ごとの (河口からの距離, 水深, 塩水の厚さ)。n は出力の番号(既定は最後)"""
    name = M.CASES[case][0]
    nx, ny, dx, sec, _ = C.grid(name)
    res = 'result_' + case
    n = C.frames(res)[-1][0] if n is None else n
    h = C.profile(sec, C.field(res, 'H', n, nx, ny))
    s = C.profile(sec, C.field(res, 'Hss', n, nx, ny))
    return np.array([d for d, _ in sec]), np.array(h), np.array(s)


def curve(q120, H):
    """河口の水深が H のときの理論の形: (距離の列, 塩水の厚さの列, 河口に残る淡水の厚さ)"""
    h1c, c = C.theory(q120 / M.B, H, m=4000)
    c = c[::40]                                       # 描画には 100 点で足りる(図のファイルを小さくする)
    return np.array([p[0] for p in c]), np.array([p[1] for p in c]), h1c


# ---------------------------------------------------------------- 配置図
def plan(ax, name, title, reach):
    """河口のまわりの格子(河口から上流へ reach m まで)"""
    kind, dx, length = M.GRIDS[name]
    x, sw = (np.array([[int(v) for v in r.split()] for r in open(os.path.join(M.OUT, '%s_%s.txt' % (k, name)))])
             for k in ('x', 'sw'))
    ny, nx = x.shape
    if kind == 'diag':
        ns = int(round(length / (dx / math.sqrt(2.0))))
        river = np.add.outer(np.arange(ny), np.arange(nx)) < ns
        j0 = ny - int(reach / dx) - 4
    else:
        nr = int(round(length / dx))
        river = np.arange(ny)[:, None] < nr
        river = np.repeat(river, nx, axis=1)
        j0 = nr - int(reach / dx)
    for j in range(j0, ny):
        for i in range(nx):
            if not x[j, i]:
                col = F.HIGH
            elif sw[j, i]:
                col = SALT_SEA
            elif river[j, i]:
                col = F.WATER
            else:
                col = SEA
            F.rect(ax, i * dx, (ny - 1 - j) * dx, dx, dx, col, ec='white', lw=0.5)
    i0 = 0 if kind != 'diag' else j0 - 1
    ax.set_xlim(i0 * dx, nx * dx)
    ax.set_ylim(0, (ny - j0) * dx)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(title, fontsize=8.5, loc='center')


def setup():
    fig = F.plt.figure(figsize=(11.0, 8.6))
    gs = fig.add_gridspec(3, 1, height_ratios=[1.15, 1.35, 0.75], hspace=0.85)
    a = fig.add_subplot(gs[0])
    sub = gs[1].subgridspec(1, 4, wspace=0.12)
    c = fig.add_subplot(gs[2])

    # (a) 縦断(構成 q200 の理論の形)
    x, s, h1c = curve(200.0, M.H)
    H, L = M.H, x[-1]
    xr, xs = 2000.0, -420.0
    F.rect(a, xs, -H - 0.7, xr - xs, 0.7, F.GROUND)
    F.rect(a, xs, -H, xr - xs, H, F.WATER)
    a.fill_between(x, -H, -H + s, color=SALT, lw=0, zorder=2)
    F.rect(a, xs, -H, -xs, H, SALT_SEA, zorder=2)
    a.plot([xs, xr], [-H, -H], color=F.GROUND_LINE, lw=0.9, zorder=3)
    a.plot([xs, xr], [0, 0], color=F.WATER_LINE, lw=1.2, zorder=3)
    a.plot([0, 0], [-H, 0.0], color='white', lw=1.4, zorder=4)
    F.dim(a, (45, -h1c), (45, 0.0), T('淡水の厚さ $h_{1c}$', 'fresh water, $h_{1c}$'), offset=(20, 0), ha='left')
    F.dim(a, (1850, -H), (1850, 0.0), T('水深 H = %g m' % H, 'depth H = %g m' % H), offset=(-15, 0), ha='right')
    F.dim(a, (0, -H - 0.35), (L, -H - 0.35), T('くさびの長さ L', 'length of the wedge, L'))
    F.label(a, 260, -3.15, T('塩水(止まっている)', 'salt water (at rest)'), color='white', bbox=None, ha='left', va='center')
    F.label(a, xs / 2, -1.9, T('海域マスク\n(全層が塩水)', 'sea mask\n(all salt)'), ha='center', va='center', bbox=None)
    F.arrow(a, (1500, -1.1), (1150, -1.1), lw=2.0)
    F.label(a, 1520, -1.1, T('川の流れ Q(淡水)', 'river flow Q (fresh)'), ha='left', va='center', bbox=None)
    a.set_xlim(xs, xr)
    a.set_ylim(-H - 0.7, 0.55)
    a.set_xlabel(T('河口からの距離 (m。上流が正)', 'distance from the mouth (m, positive upstream)'))
    a.set_ylabel(T('標高 (m)', 'elevation (m)'))
    a.set_title(T('(a) 縦断: 流れ下る淡水の下に、止まった塩水がくさびの形で残る(形は Q = 200 m³/s の理論)',
                  '(a) Section: a wedge of resting salt water below the fresh water flowing out (theory for Q = 200 m³/s)'))

    # (b) 河口のまわりの格子
    titles = (('q200', T('q150・q200・q250 など\n60 m のセル、川幅 2 セル', 'q150, q200, q250 and others\ncells of 60 m, 2 cells wide')),
              ('wide', T('wide\n120 m のセル、川幅 1 セル', 'wide\ncells of 120 m, 1 cell wide')),
              ('diag', T('diag\n45 度の川(斜めに 3 セル)', 'diag\nriver at 45° (3 diagonals)')),
              ('offshore', T('offshore\n海域マスクを 480 m 沖に', 'offshore\nsea mask 480 m offshore')))
    for k, (name, title) in enumerate(titles):
        ax = fig.add_subplot(sub[k])
        plan(ax, name, title, 480.0)
        if k == 0:
            ax.text(0.0, 1.24, T('(b) 平面: 河口のまわりの格子(向きは上が北。川は北から南へ、diag は北西から南東へ流れる)',
                                 '(b) Plan: cells around the mouth (north is up; the rivers flow south, diag flows southeast)'),
                    transform=ax.transAxes, fontsize=10, ha='left', va='bottom')
    handles = [Patch(color=F.WATER, label=T('川(計算するセル)', 'river (computed cells)')),
               Patch(color=SEA, label=T('計算する海', 'computed sea')),
               Patch(color=SALT_SEA, label=T('海域マスク', 'sea mask')),
               Patch(color=F.HIGH, label=T('計算しない陸', 'land, not computed'))]
    fig.legend(handles=handles, loc='upper center', ncol=4, bbox_to_anchor=(0.5, 0.36), fontsize=8)

    # (c) ロック交換
    F.rect(c, 0, -H - 0.7, 2000, 0.7, F.GROUND)
    F.rect(c, 0, -H, 1000, H, SALT)
    F.rect(c, 1000, -H, 1000, H, F.WATER)
    c.plot([0, 2000], [-H, -H], color=F.GROUND_LINE, lw=0.9, zorder=3)
    c.plot([1000, 1000], [-H, 0.4], color=F.WALL, lw=1.6, zorder=4)
    for xw in (0, 2000):
        c.plot([xw, xw], [-H, 0.4], color=F.WALL, lw=2.6, zorder=4)
    F.label(c, 500, -2.0, T('塩水(全層)', 'salt water'), color='white', bbox=None, ha='center', va='center')
    F.label(c, 1500, -2.0, T('淡水', 'fresh water'), bbox=None, ha='center', va='center')
    F.arrow(c, (1010, -3.4), (1180, -3.4), lw=1.8)
    F.arrow(c, (990, -0.6), (820, -0.6), lw=1.8, color='white')
    c.set_xlim(-10, 2010)
    c.set_ylim(-H - 0.7, 0.55)
    c.set_xlabel(T('水路の南端からの距離 (m)', 'distance from the south end of the channel (m)'))
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    c.set_title(T('(c) lock: 閉じた水路の仕切りを、時刻 0 に外す(20 m のセル)',
                  '(c) lock: the gate in a closed channel is removed at time 0 (cells of 20 m)'))
    F.save(fig, 'setup.svg')


# ---------------------------------------------------------------- 結果図
def result():
    fig, axs = F.figure(2, 2, width=11.0, height=8.2)
    fig.subplots_adjust(hspace=0.36, wspace=0.2)
    a, b = axs[0]
    c, d = axs[1]
    upstream = T('河口からの距離 (m。上流が正)', 'distance from the mouth (m, positive upstream)')
    thick = T('塩水の厚さ (m)', 'thickness of the salt water (m)')

    # (a) 流量を変える
    for k, (case, q) in enumerate((('q150', 150.0), ('q200', 200.0), ('q250', 250.0))):
        x, h, s = wedge(case)
        xt, st, _ = curve(q, h[0])
        a.plot(xt, st, color=F.THEORY, lw=1.1, label=T('理論', 'theory') if k == 0 else None)
        keep = x <= {'q150': 3000, 'q200': 1400, 'q250': 800}[case]
        a.plot(x[keep], s[keep], 'o', ms=4.0, color=F.SERIES[k], mec='white', mew=0.5, label='Q = %d m³/s' % q)
    a.set_xlim(0, 3000)
    a.set_ylim(0, 2.6)
    a.set_xlabel(upstream)
    a.set_ylabel(thick)
    a.legend(loc='upper right', title=T('計算(点はセルの中心)', 'computed (dots: cell centres)'), title_fontsize=8)
    a.set_title(T('(a) q150・q200・q250: 止まったくさびの形', '(a) q150, q200, q250: shape of the arrested wedge'))

    # (b) 格子・向き・マスクの位置を変える(流量は同じ)
    x, s, _ = curve(200.0, wedge('q200')[1][0])
    b.plot(x, s, color=F.THEORY, lw=1.1, label=T('理論', 'theory'))
    marks = (('q200', 'o', T('60 m のセル(q200)', 'cells of 60 m (q200)')),
             ('wide', 's', T('120 m のセル(wide)', 'cells of 120 m (wide)')),
             ('diag', 'D', T('45 度の川(diag)', 'river at 45° (diag)')),
             ('offshore', '^', T('マスクを 480 m 沖に(offshore)', 'mask 480 m offshore (offshore)')))
    for k, (case, mk, name) in enumerate(marks):
        x, h, s = wedge(case)
        keep = x <= 1500
        b.plot(x[keep], s[keep], marker=mk, ls='none', ms=4.4, color=F.SERIES[k], mec='white', mew=0.5, label=name)
    b.set_xlim(0, 1500)
    b.set_ylim(0, 2.0)
    b.set_xlabel(upstream)
    b.set_ylabel(thick)
    b.legend(loc='upper right')
    b.set_title(T('(b) 同じ流量(120 m あたり 200 m³/s)で、格子と境を変える', '(b) Same flow as q200: other grids and sea masks'))

    # (c) 先端の動き
    nx, ny, dx, sec, _ = C.grid('q200')
    xs = [v for v, _ in sec]
    Lc = curve(200.0, wedge('q200')[1][0])[0][-1]
    F.band(c, Lc - 2 * dx, Lc + 2 * dx, label=T('判定 2 の幅(理論 ±2 セル)', 'criterion 2 (theory ±2 cells)'))
    c.axhline(Lc, color=F.THEORY, lw=1.1, label=T('理論 %.0f m' % Lc, 'theory, %.0f m' % Lc))
    for k, (case, name) in enumerate((('q200', T('淡水だけの川から始める(q200)', 'started from fresh water (q200)')),
                                      ('full', T('塩水で満ちた川から始める(full)', 'started from salt water (full)')))):
        res = 'result_' + case
        fr = C.frames(res)
        L = [C.tip(xs, C.profile(sec, C.field(res, 'Hss', n, nx, ny))) for n, _ in fr]
        c.plot([t / 3600.0 for _, t in fr], L, 'o-', ms=4.4, lw=1.4, color=F.SERIES[k], mec='white', mew=0.5, label=name)
    c.set_xlim(0, 12.2)
    c.set_ylim(0, 2500)
    c.set_xlabel(T('時間 (h)', 'time (h)'))
    c.set_ylabel(T('くさびの長さ (m)', 'length of the wedge (m)'))
    c.legend(loc='upper right')
    c.set_title(T('(c) q200・full: どちらから始めても同じ所に止まる', '(c) q200, full: both starts lead to the same place'))

    # (d) ロック交換
    H = M.H
    nx, ny, dx = 2, 100, 20.0
    cel = math.sqrt(C.GP * H)
    x = np.array([(ny - j - 0.5) * dx for j in range(ny)])
    for k, (n, t) in enumerate([f for f in C.frames('result_lock') if f[1] in (600.0, 1200.0, 1800.0)]):
        s = np.array([sum(r) / nx for r in C.field('result_lock', 'Hss', n, nx, ny)])
        d.plot(x, s, color=F.SERIES[k], lw=1.6, label=T('%d 分後' % (t / 60), 'after %d min' % (t / 60)))
        for sgn, y in ((1, 0.0), (-1, H)):
            d.plot([1000 + sgn * 0.5 * cel * t], [y], marker='v' if sgn < 0 else '^', ms=7, color=F.SERIES[k], mec=F.TEXT,
                   mew=0.6, ls='none', clip_on=False, zorder=6)
    d.plot([], [], marker='^', ms=7, color='white', mec=F.TEXT, mew=0.6, ls='none',
           label=T('摩擦のない理論の先端\n(0.5√(g\'H))', "fronts without friction\n(0.5 √(g'H))"))
    d.set_xlim(0, 2000)
    d.set_ylim(0, H)
    d.set_xlabel(T('水路の南端からの距離 (m)', 'distance from the south end of the channel (m)'))
    d.set_ylabel(thick)
    d.legend(loc='upper right', bbox_to_anchor=(1.0, 0.94))
    d.set_title(T('(d) lock: 止まった水の中を進む塩水', '(d) lock: salt water advancing in still water'))
    for ax in (a, b, c, d):
        F.grid(ax)
    F.save(fig, 'saltwedge.svg')


if __name__ == '__main__':
    os.chdir(HERE)
    M.OUT = os.path.join(HERE, 'data_saltwedge')
    setup()
    result()
