#!/usr/bin/env python3
"""test/breachflow の図: 全壊した破堤口の流れと土砂(&list_channel_breach の f_br_flow)。

  python3 Fig.py        → figs/setup.svg(配置)・figs/result.svg(結果)・figs/bed.webp(平面の破堤の河床)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の幾何(make_breachflow.py)から描く。結果図は ./Run.sh の結果(result_<構成>/)を、検定
(Check_breachflow.py)と同じ関数で読む。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_breachflow as M  # noqa: E402
import Check_breachflow as C  # noqa: E402

FL_LABEL = {1: T('f_br_flow = 1(既定)', 'f_br_flow = 1 (default)'), 0: 'f_br_flow = 0'}
FL_COLOR = {1: F.SERIES[0], 0: F.SERIES[1]}
LEVEE = T('堤防を地形で表した計算', 'levee given as terrain')
LAND = '#efe9dd'


def strip(ax, p, level_r, level_l, title):
    """1 セル幅の水路の縦断(川 5 セル、堤内地 5 セル)。高さは破堤口の底から測る。"""
    n = 5
    x = np.arange(-n, n) + 0.5
    z = np.where(x < 0, -p, 0.0)
    F.section(ax, x, z, np.where(x < 0, level_r, level_l), zmin=-p - 1.0)
    ax.plot([0, 0], [0.0, 3.9], color=F.WALL, lw=1.4, ls=(0, (2, 2)), zorder=6)
    F.label(ax, 0.15, 3.55, T('全壊した堤防', 'fully breached levee'), va='center')
    ax.set_xlim(-n, n)
    ax.set_ylim(-p - 1.0, 4.0)
    ax.set_xlabel(T('流れの向きの距離 (セル)', 'distance along the flow (cells)'))
    ax.set_ylabel(T('破堤口の底からの高さ (m)', 'height above the breach floor (m)'))
    ax.set_title(title)


def setup():
    fig = F.plt.figure(figsize=(12.4, 7.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.25], hspace=0.36, wspace=0.2)
    a, b = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
    c, d = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])

    strip(a, 3.0, 2.0, 0.55, T('(a) free: 落ちる流れ', '(a) free: free overflow'))
    F.arrow(a, (-4.8, -1.3), (-3.6, -1.3), 'q', text_xy=(-4.2, -1.1))
    F.dim(a, (-1.5, 0.0), (-1.5, 2.0), 'E', offset=(0.3, 0.0))
    F.dim(a, (-0.5, -3.0), (-0.5, 0.0), 'p', offset=(-0.3, 0.0))
    F.label(a, 3.4, 1.3, T('東の端のセルは常に空', 'the last cell is kept empty'), ha='center')
    strip(b, 3.0, 3.1, 2.6, T('(b) sub: 沈んだ流れ', '(b) sub: submerged flow'))
    F.arrow(b, (-4.8, -1.3), (-3.6, -1.3), 'q', text_xy=(-4.2, -1.1))
    F.dim(b, (2.5, 0.0), (2.5, 2.6), 't', offset=(0.25, 0.0))
    F.dim(b, (-0.5, -3.0), (-0.5, 0.0), 'p', offset=(-0.3, 0.0))
    b.plot([-5, 1.4], [3.1, 3.1], color=F.THEORY, lw=0.8, ls=(0, (4, 2)), zorder=6)
    F.dim(b, (1.2, 2.6), (1.2, 3.1), 'ΔE', offset=(0.45, 0.02))

    # (c) 水路を横切る全壊した堤防(流れの向き 1 の 2 本)
    top = 2 * (M.NW_PS + 2)
    for n, m in enumerate((0, 2)):
        y0 = n * (M.NW_PS + 2)
        for j in range(M.NW_PS):
            i = M.pass_line(m, j)
            F.rect(c, 0, y0 + j, i, 1, F.WATER)
            F.rect(c, i, y0 + j, M.NX_PS - i, 1, LAND)
        F.rect(c, M.A_BUMP - 3.5, y0, 8, M.NW_PS, '#e3c88f', zorder=2, alpha=0.75)
        F.rect(c, M.NX_PS - M.N_POOL, y0, M.N_POOL, M.NW_PS, '#c9d3dd', zorder=2)
        for a1, b1, a2, b2 in M.pass_sites(m):
            if b1 == b2:
                c.plot([a2, a2], [y0 + b1, y0 + b1 + 1], color=F.WALL, lw=2.4, zorder=6)
            else:
                c.plot([a1, a1 + 1], [y0 + b1, y0 + b1], color=F.WALL, lw=2.4, zorder=6)
        F.arrow(c, (1.0, y0 + M.NW_PS / 2), (6.0, y0 + M.NW_PS / 2))
        F.label(c, 0.4, y0 - 0.75, T('壁が流れに直角', 'wall across the flow') if n == 0 else T('壁が斜め(26.6°)', 'oblique wall (26.6°)'),
                va='center')
    F.label(c, M.A_BUMP + 0.5, 3.0, T('砂の山\n(0.2 m)', 'sand hump\n(0.2 m)'), ha='center', va='center')
    F.label(c, M.NX_PS - M.N_POOL / 2, 3.0, T('池', 'pool'), ha='center', va='center')
    F.label(c, 27.5, 3.0, T('堤内地の側', 'land side'), ha='center', va='center')
    c.set_xlim(0, M.NX_PS)
    c.set_ylim(top - 1.6, -1.6)
    c.set_aspect(1.35)
    c.set_yticks([])
    c.set_xlabel(T('流れの向きの距離 (セル)', 'distance along the flow (cells)'))
    c.set_title(T('(c) pass: 河床の動く水路を横切る、全壊した堤防(太い線)', '(c) pass: a fully breached levee (thick line) across a channel\n'
                  'with a moving bed'))

    # (d) 川沿いの堤防の破堤
    lx, ly = M.NX_PL * M.DX, M.NY_PL * M.DX
    w = M.NR_PL * M.DX
    y1, y2 = M.BR_ROWS[0] * M.DX, (M.BR_ROWS[-1] + 1) * M.DX
    F.rect(d, 0, 0, w, ly, F.WATER)
    F.rect(d, w, 0, lx - w, ly, LAND)
    d.plot([w, w], [0, y1], color=F.WALL, lw=2.6)
    d.plot([w, w], [y2, ly], color=F.WALL, lw=2.6)
    d.plot([w, w], [y1, y2], color=F.SERIES[7], lw=2.6, ls=(0, (1.2, 1.0)))
    F.arrow(d, (w / 2, 20), (w / 2, 90), 'Q', text_xy=(w / 2, 112))
    F.arrow(d, (w - 15, (y1 + y2) / 2), (w + 45, (y1 + y2) / 2))
    F.label(d, w + 58, (y1 + y2) / 2, T('破堤口 50 m\n(10〜15 分に壊れる)', 'breach, 50 m\n(opens from 10 to 15 min)'), va='center')
    F.label(d, w + 8, 28, T('堤防(仮想壁面。高さ 3 m)', 'levee (virtual wall, 3 m high)'), va='center')
    d.annotate('', xy=(w / 2, 300), xytext=(w + 56, 300), arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.8), zorder=8)
    F.probe(d, w / 2, 300, color=F.TEXT2)
    F.label(d, w + 58, 300, T('川(堤内地より 3 m 低い)', 'river (3 m below the land)'), va='center')
    F.label(d, 290, 100, T('堤内地\n(乾いた地面)', 'land\n(dry)'), ha='center', va='center')
    x9 = 8.5 * M.DX
    d.plot([x9, x9], [0, ly], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)))
    F.label(d, x9 + 8, 368, T('流量を測る線', 'line where the discharge is taken'), va='center')
    d.set_xlim(0, lx)
    d.set_ylim(ly, 0)
    d.set_aspect('equal')
    d.set_xlabel(T('東への距離 (m)', 'distance to the east (m)'))
    d.set_ylabel(T('南への距離 (m)', 'distance to the south (m)'))
    d.set_title(T('(d) plan: 川沿いの堤防の破堤と洗掘', '(d) plan: breach and scour of a levee along a river'))
    F.save(fig, 'setup.svg')


def result():
    fig, ((a, b), (c, d)) = F.figure(2, 2, width=12.0, height=8.2)
    fig.subplots_adjust(hspace=0.36, wspace=0.24)
    # (a) 落ちる流れの係数
    F.band(a, C.C_LO, C.C_HI)
    a.axhline(M.MU, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    for f in (0, 1):
        r = C.free("free_f%d" % f, M.FREE)
        for e, mk, dx in zip((0.5, 2.0, 4.0), ('o', 's', '^'), (-0.09, 0.0, 0.09)):
            k = [n for n, v in enumerate(M.FREE) if v[1] == e]
            a.plot([M.FREE[n][0] + dx for n in k], [r[n][0] for n in k], color=FL_COLOR[f], marker=mk, ms=6, mec='white', mew=0.6,
                   lw=1.0 if f == 0 else 0.0)
    a.set_ylim(0.25, 0.37)
    a.set_xticks([-3, -1, 0, 1, 3, 6])
    a.set_xlabel(T('堤内地の地盤 − 川底 p (m)', 'land level minus river bed p (m)'))
    a.set_ylabel(T('流量の係数 C', 'discharge coefficient C'))
    a.set_title(T('(a) free: 落ちる流れの流量の係数', '(a) free: discharge coefficient of the free overflow'))
    key = [F.plt.Line2D([], [], color=FL_COLOR[f], lw=3, label=FL_LABEL[f]) for f in (1, 0)]
    key += [F.plt.Rectangle((0, 0), 1, 1, fc=F.BAND, lw=0, label=T('許容', 'tolerance'))]
    key += [F.plt.Line2D([], [], color=F.TEXT2, lw=0, marker=mk, ms=6, label='E = %.1f m' % e) for e, mk in zip((0.5, 2.0, 4.0), ('o', 's', '^'))]
    a.legend(handles=key, loc='lower right', ncol=2, columnspacing=1.4)
    F.grid(a)
    # (b) 沈んだ流れの水頭の差
    x = np.array([0.03, 2.0])
    b.plot(x, x, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('理論', 'theory'))
    b.fill_between(np.geomspace(0.03, 2.0, 60), np.maximum(np.geomspace(0.03, 2.0, 60) - C.TOL_SUB, 1e-3),
                   np.geomspace(0.03, 2.0, 60) + C.TOL_SUB, color=F.BAND, lw=0, label=T('許容', 'tolerance'))
    for f in (0, 1):
        r = C.sub(f)
        b.plot([v[1] for v in r], [v[0] for v in r], ls='none', marker='o', ms=6, mec='white', mew=0.6, color=FL_COLOR[f], label=FL_LABEL[f])
    b.set_xscale('log')
    b.set_yscale('log')
    for s in (b.xaxis, b.yaxis):
        s.set_major_locator(F.plt.FixedLocator([0.05, 0.1, 0.2, 0.5, 1, 2]))
        s.set_major_formatter(F.plt.FuncFormatter(lambda v, _: '%g' % v))
        s.set_minor_locator(F.plt.NullLocator())
    b.set_xlim(0.035, 2.0)
    b.set_ylim(0.035, 2.0)
    b.set_xlabel(T('理論の水頭の差 (m)', 'head difference of the theory (m)'))
    b.set_ylabel(T('計算の水頭の差 (m)', 'computed head difference (m)'))
    b.set_title(T('(b) sub: 川の全水頭 − 堤内地の水位', '(b) sub: river head minus land water level'))
    b.legend(loc='upper left')
    F.grid(b)
    # (c) 斜めの全壊した堤防を通った砂(水路の中央の行)
    m, j = 2, M.NW_PS // 2
    row = m * (M.NW_PS + 1) + j
    xs = np.arange(M.NX_PS) + 0.5
    z0 = np.array(C.grid('pass_none', 'Z', 0, M.NX_PS, M.NY_PS)[row]) + M.S_PS * M.DX * np.arange(M.NX_PS)
    c.plot(xs, z0, color=F.TEXT2, lw=1.2, ls=(0, (2, 2)), label=T('初めの河床', 'initial bed'))
    for w, lab, st in (('none', T('堤防なし', 'no levee'), dict(color=F.SERIES[1], lw=3.2, alpha=0.55)),
                       ('wall', T('全壊した堤防(f_br_flow = 1)', 'fully breached levee (f_br_flow = 1)'), dict(color=F.SERIES[0], lw=1.4))):
        z = np.array(C.grid('pass_' + w, 'Z', C.END, M.NX_PS, M.NY_PS)[row]) + M.S_PS * M.DX * np.arange(M.NX_PS)
        c.plot(xs, z, label=lab, **st)
    xw = M.pass_line(m, j)
    c.axvline(xw, color=F.WALL, lw=1.4)
    F.label(c, xw + 0.4, 0.52, T('堤防', 'levee'), va='center')
    c.axvspan(*C.I_PASS, color=F.WINDOW, lw=0, zorder=0, alpha=0.6)
    F.note(c, C.I_PASS[0] + 0.4, 0.46, T('比べる区間', 'compared reach'))
    c.set_xlim(0, M.NX_PS - M.N_POOL - 0.5)
    c.set_ylim(-2.9, 0.65)
    c.set_xlabel(T('流れの向きの距離 (セル)', 'distance along the flow (cells)'))
    c.set_ylabel(T('河床(水路の勾配を除く)(m)', 'bed without the channel slope (m)'))
    c.set_title(T('(c) pass: 斜めの堤防がある水路の河床(20 時間分の掃流砂の後)', '(c) pass: bed with the oblique levee (20 h of bed load)'))
    c.legend(loc='lower right', frameon=True, facecolor='white', edgecolor='none', framealpha=1.0)
    F.grid(c)
    # (d) 平面の破堤の流量
    for n, lab, col in (('levee', LEVEE, F.THEORY), ('f1', FL_LABEL[1], FL_COLOR[1]), ('f0', FL_LABEL[0], FL_COLOR[0])):
        ts = np.array(C.outflow('plan_' + n))
        d.plot(ts[:, 0] / 60, ts[:, 1], color=col, lw=1.6, label=lab)
    d.axvspan(M.T_BR[0] / 60, M.T_BR[1] / 60, color=F.BAND, lw=0, zorder=0)
    F.note(d, sum(M.T_BR) / 120, 345, T('破堤', 'breaching'), ha='center')
    d.set_xlim(0, 50)
    d.set_ylim(0, 370)
    d.set_xlabel(T('時刻 (分)', 'time (min)'))
    d.set_ylabel(T('堤内地へ出る流量 (m³/s)', 'discharge to the land (m³/s)'))
    d.set_title(T('(d) plan: 破堤口の流量', '(d) plan: discharge of the breach'))
    d.legend(loc='lower right')
    F.grid(d)
    F.save(fig, 'result.svg')


def bed():
    fig, ax = F.figure(1, 3, width=12.0, height=4.4, sharey=True)
    fig.subplots_adjust(wspace=0.08, right=0.9)
    nx, ny = M.NX_PL, M.NY_PL
    names = (('levee', T('(a) 堤防を地形で表した計算', '(a) levee given as terrain')),
             ('f1', T('(b) 仮想壁面、f_br_flow = 1(既定)', '(b) virtual wall, f_br_flow = 1 (default)')),
             ('f0', T('(c) 仮想壁面、f_br_flow = 0', '(c) virtual wall, f_br_flow = 0')))
    lv = [-8, -6, -5, -4, -3.4, -2.6, -2, -1.5, -1, -0.5, -0.1, 0.1, 0.5]
    cm = F.plt.get_cmap('YlGnBu_r', len(lv) - 1)
    norm = F.matplotlib.colors.BoundaryNorm(lv, cm.N)
    w = M.NR_PL * M.DX
    y1, y2 = M.BR_ROWS[0] * M.DX, (M.BR_ROWS[-1] + 1) * M.DX
    for k, (n, t) in enumerate(names):
        z = np.array([list(r) for r in C.grid('plan_' + n, 'Z', C.END, nx, ny)])
        sl = np.array([[M.plan_land(max(i, M.NR_PL), j) for i in range(nx)] for j in range(ny)])
        zz = np.ma.masked_greater(z - sl, 1.0)                 # 残った堤防は塗らない
        im = ax[k].imshow(zz, extent=(0, nx * M.DX, ny * M.DX, 0), cmap=cm, norm=norm, interpolation='nearest')
        ax[k].set_facecolor(F.HIGH)
        if n != 'levee':
            for ya, yb in ((0, y1), (y2, ny * M.DX)):
                ax[k].plot([w, w], [ya, yb], color=F.WALL, lw=2.4)
        ax[k].set_xlim(0, 200)
        ax[k].set_ylim(320, 90)
        ax[k].set_aspect('equal')
        ax[k].set_title(t)
        ax[k].set_xlabel(T('東への距離 (m)', 'distance to the east (m)'))
        F.label(ax[k], 10, 310, T('最低 %.1f m', 'lowest %.1f m') % C.plan(n)[2])
    ax[0].set_ylabel(T('南への距離 (m)', 'distance to the south (m)'))
    cb = fig.colorbar(im, cax=fig.add_axes((0.915, 0.16, 0.014, 0.68)), ticks=lv, spacing='uniform')
    cb.set_label(T('河床の高さ(堤内地の初めの地盤から)(m)', 'bed level above the initial land (m)'))
    F.save(fig, 'bed.webp')


if __name__ == '__main__':
    setup()
    result()
    bed()
