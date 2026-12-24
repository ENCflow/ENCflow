#!/usr/bin/env python3
"""test/rivsect の図: 岸が斜めの川を数セルで表したときの、等流の流量と、列ごとのマニングの式。

  python3 Fig.py        → figs/setup.svg(配置)・figs/cause.svg(流量が足りなくなる 2 つの原因)・
                          figs/rivsect.svg(流量の比)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図と原因の図は make_init.py の定数と式(zc・grid。ファイルは書かない)から描く。結果の図は ./Run.sh の結果
(result_<断面>_<向き>_<構成>/)を読み、流量の比と許容の幅は Check_rivsect.py の関数(measure)と値で描く。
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
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

import make_init as M  # noqa: E402
import Check_rivsect as C  # noqa: E402

BLUE = LinearSegmentedColormap.from_list('depth', ['#e8f1fc', '#7fb2ee', '#1757ac'])
SEC = {'flat': T('床が平ら(flat)', 'flat bed (flat)'), 'trap': T('台形(trap)', 'trapezoid (trap)'), 'vee': T('V 字(vee)', 'V shape (vee)')}


def setup():
    fig = F.plt.figure(figsize=(11.0, 9.0))
    gs = fig.add_gridspec(3, 3, height_ratios=[1.0, 0.62, 0.62], hspace=0.42, wspace=0.24)

    # (a)〜(c) 平面: 測る断面のまわりの、V 字の断面のセルの水深
    half = 27.5
    for k, (ori, (a, b)) in enumerate(M.ORIENT):
        ax = fig.add_subplot(gs[0, k])
        c = math.hypot(a, b)
        for j in range(-6, 7):
            for i in range(-6, 7):
                n = (a * j - b * i) * M.DX / c
                z = M.zc('vee', n)
                h = -1.0 if z is None else M.DEPTH['vee'] - z
                fc = BLUE(h / M.DEPTH['vee']) if h > 0 else (F.GROUND if z is not None else 'white')
                F.rect(ax, (i - 0.5) * M.DX, (j - 0.5) * M.DX, M.DX, M.DX, fc, ec='white', lw=0.7)
        for sgn in (-1, 1):                                # 水際
            p = [(t * a - sgn * M.B / 2 * b) / c for t in (-60, 60)], [(t * b + sgn * M.B / 2 * a) / c for t in (-60, 60)]
            ax.plot(*p, color=F.WATER_LINE, lw=1.1)
        F.arrow(ax, (-9 * a / c, -9 * b / c), (9 * a / c, 9 * b / c), color=F.TEXT, lw=1.8)
        ax.plot([-15 * b / c, 15 * b / c], [15 * a / c, -15 * a / c], color=F.TEXT, lw=1.1, ls=(0, (4, 2)))
        ax.set_xlim(-half, half)
        ax.set_ylim(-half, half)
        ax.set_aspect('equal')
        ax.set_xlabel(T('x (m。東へ)', 'x (m, east)'))
        if k == 0:
            ax.set_ylabel(T('y (m。北へ)', 'y (m, north)'))
        ax.set_title(T('(%s) 平面: 川の向き %.4g°(%s)', '(%s) Plan: river at %.4g° (%s)') % ('abc'[k], round(C.ANGLE[ori], 1), ori))
        ax.tick_params(length=2)

    # (d)〜(f) 横断(0° の向きのセル)
    for k, sec in enumerate(M.DEPTH):
        ax = fig.add_subplot(gs[1, k])
        nc = np.arange(-20.0, 20.1, M.DX)
        zb = np.array([M.DEPTH[sec] + 1.2 if M.zc(sec, n) is None else min(M.zc(sec, n), M.DEPTH[sec] + 1.2) for n in nc])
        F.section(ax, nc, zb, eta=np.full(nc.size, M.DEPTH[sec]), zmin=-0.5)
        if sec != 'flat':
            nn = np.linspace(-22.5, 22.5, 451)
            zz = np.array([M.DEPTH[sec] + 1.2 if M.zc(sec, n) is None else M.zc(sec, n) for n in nn])
            ax.plot(nn, np.minimum(zz, M.DEPTH[sec] + 1.2), color=F.TEXT2, lw=0.9, ls=(0, (3, 2)))
        w = 25.0 if sec == 'flat' else M.B
        F.dim(ax, (-w / 2, M.DEPTH[sec] + 0.45), (w / 2, M.DEPTH[sec] + 0.45), '%.0f m' % w)
        F.dim(ax, (0.0, 0.0), (0.0, M.DEPTH[sec]), '%.2f m' % M.DEPTH[sec], offset=(5.2, 0))
        ax.set_xlim(-22.5, 22.5)
        ax.set_ylim(-0.5, 3.6)
        ax.set_xlabel(T('横断の距離 n (m)', 'distance across n (m)'))
        if k == 0:
            ax.set_ylabel(T('川底からの高さ (m)', 'height (m)'))
        ax.set_title('(%s) %s' % ('def'[k], SEC[sec]))

    # (g) 縦断: 両端の影響が届く範囲
    ax = fig.add_subplot(gs[2, :])
    s = np.array([-M.LU, M.LD])
    h = M.DEPTH['vee']
    bed = -M.S * s
    ax.fill_between(s, bed - 1.5, bed, color=F.GROUND, lw=0)
    ax.fill_between(s, bed, bed + h, color=F.WATER, lw=0)
    ax.plot(s, bed + h, color=F.WATER_LINE, lw=1.2)
    ax.plot(s, bed, color=F.GROUND_LINE, lw=0.9)
    for x in s:
        ax.plot([x, x], [-M.S * x, -M.S * x + h + 2.0], color=F.WALL, lw=3.0, solid_capstyle='butt')
    top = -M.S * 0 + h
    ax.plot([0, 0], [-0.2, top + 2.2], color=F.TEXT, lw=1.2, ls=(0, (4, 2)))
    F.label(ax, 0, top + 2.3, T('流量を測る断面 s = 0', 'measured section s = 0'), ha='center', va='bottom')
    F.arrow(ax, (-140, h / 2 + 0.4), (140, h / 2 - 0.4), color=F.TEXT, lw=1.8)
    F.arrow(ax, (-M.LU + 40, 7.9), (-330, 4.0), color=F.TEXT2, lw=1.0)
    F.label(ax, -1010, 6.9, T('上流の端で水面が下がる影響', 'drawdown from the upstream wall'), ha='center', va='bottom')
    F.arrow(ax, (M.LD - 30, 1.4), (330, 3.2), color=F.TEXT2, lw=1.0)
    F.label(ax, 640, 3.4, T('下流の端に水がたまる影響', 'backwater from the\ndownstream wall') if F.EN else '下流の端に水がたまる影響', ha='center', va='bottom')
    ax.set_xlim(-M.LU - 40, M.LD + 40)
    ax.set_ylim(-5.0, 11.0)
    ax.set_xlabel(T('川に沿う距離 s (m。下流が正)', 'distance along the river s (m, downstream positive)'))
    ax.set_ylabel(T('高さ (m)', 'height (m)'))
    ax.set_title(T('(g) 縦断: 静止した水を一斉に動かし、両端の影響が届く前(%.0f 秒まで)の中央で測る' % M.TEND,
                   '(g) Along the river: still water is released at once; measured before the ends matter (up to %.0f s)' % M.TEND))
    F.save(fig, 'setup.svg')


def cause():
    fig, axes = F.figure(1, 3, width=11.0, height=3.9, gridspec_kw=dict(wspace=0.22))
    hs, hd = 1.3, 2.3                                      # 岸側の浅いセルと、中央の深いセルの水深 (m)
    he = {0: hs, 1: 2 * hs * hd / (hs + hd)}               # 既定の、浅 → 深、深 → 浅(調和平均)のエッジ水深
    hm = min((hs + hd) / 2, 2 * hs)                        # エッジ水深をそろえる設定(どちらの向きも同じ)
    for k, ax in enumerate(axes[:2]):
        F.section(ax, np.array([0.0, 5.0]), np.array([hd - hs, 0.0]), eta=np.array([hd, hd]), zmin=-0.4)
        F.rect(ax, 1.9, hd - he[k], 1.2, he[k], '#f47230', zorder=6, alpha=0.75)
        x0, x1 = (0.2, 4.8) if k == 0 else (4.8, 0.2)
        F.arrow(ax, (x0, hd - he[k] / 2), (x1, hd - he[k] / 2), color=F.TEXT, lw=1.6)
        F.dim(ax, (3.45, hd - he[k]), (3.45, hd), '%.2f m' % he[k], offset=(0.75, -0.25))
        ax.plot([1.5, 3.5], [hd - hm, hd - hm], color=F.TEXT, lw=1.4, ls=(0, (4, 2)), zorder=9)
        F.label(ax, 3.65, hd - hm - 0.04, T('平均 %.2f m' % hm, 'mean %.2f m' % hm), ha='left', va='center', zorder=10)
        ax.set_xlim(-2.5, 7.5)
        ax.set_ylim(-0.4, 3.2)
        ax.set_xticks([])
        F.note(ax, 0, 0.35, T('岸側のセル\n水深 %.1f m' % hs, 'bank side\ndepth %.1f m' % hs), ha='center', va='center', color=F.TEXT, zorder=8)
        F.note(ax, 6.0, 0.95, T('中央のセル\n水深 %.1f m' % hd, 'middle\ndepth %.1f m' % hd), ha='center', va='center', color=F.TEXT, zorder=8)
        ax.set_title((T('(a) 岸 → 中央: 浅い側の水深で流す', '(a) Bank to middle: shallower depth') if k == 0 else
                      T('(b) 中央 → 岸: 調和平均の水深で流す', '(b) Middle to bank: harmonic mean')))
    axes[0].set_ylabel(T('高さ (m)', 'height (m)'))
    ax = axes[2]
    for j in range(5):                                     # 平面: 岸で折れ返る斜めの流れ
        for i in range(6):
            wet = j <= 3
            F.rect(ax, i - 0.5, j - 0.5, 1, 1, BLUE([0.75, 0.55, 0.38, 0.2][j]) if wet else F.GROUND, ec='white', lw=0.8)
    for q in ((0, 0), (1, 1), (2, 2)):
        F.arrow(ax, q, (q[0] + 1, q[1] + 1), color='#f47230', lw=2.4)
    F.arrow(ax, (3, 3), (4, 2), color='#f47230', lw=1.0)
    F.arrow(ax, (4, 2), (5, 1), color='#f47230', lw=1.4)
    ax.plot([3], [3], marker='x', ms=11, mew=2.4, color=F.WALL, zorder=9)
    F.label(ax, 3.0, 4.0, T('岸(乾いたセル)', 'bank (dry cells)'), ha='center', va='center')
    F.label(ax, 4.58, 3.0, T('ここで勢いが\n失われる', 'momentum\nis lost here'), ha='center', va='center')
    F.arrow(ax, (-0.3, 3.0), (1.1, 3.0), color=F.TEXT, lw=1.6)
    F.label(ax, 0.4, 3.27, T('川の流れ', 'river flow'), ha='center', va='bottom')
    ax.set_xlim(-0.5, 5.5)
    ax.set_ylim(-0.5, 4.5)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title(T('(c) 平面: 斜めのリンクで岸に着いた水', '(c) Plan: diagonal flow reaching the bank'))
    F.save(fig, 'cause.svg')


def result(res):
    fig, axes = F.figure(1, 3, width=11.0, height=4.0, sharey=True, gridspec_kw=dict(wspace=0.08))
    style = {'def': dict(marker='o', color=F.SERIES[0], label=T('既定', 'default')),
             'edge': dict(marker='D', color=F.SERIES[2], label=T('エッジ水深をそろえる設定', 'matched edge depth')),
             'noadv': dict(marker='s', color=F.SERIES[1], mfc='white', mew=1.5, label=T('移流項なし', 'no advection term'))}
    for ax, sec in zip(axes, M.DEPTH):
        modes = [m for m in style if (sec, 'r0', m, M.DX) in res]
        for m, mode in enumerate(modes):
            xs = [k + (0.28 if len(modes) == 3 else 0.36) * (m - (len(modes) - 1) / 2) for k in range(3)]
            r = [res[(sec, o, mode, M.DX)][0] for o, _ in M.ORIENT]
            low = C.LOWER.get((sec, mode), (None, None, None))
            for k, x in enumerate(xs):
                lo, hi = (low[k], C.UPPER) if low[k] is not None else (1 - C.TOL_FLAT, 1 + C.TOL_FLAT)
                if (sec, mode) == ('flat', 'edge'):         # 判定は、既定との差
                    lo, hi = (res[(sec, M.ORIENT[k][0], 'def', M.DX)][0] + d for d in (-C.TOL_SAME, C.TOL_SAME))
                F.rect(ax, x - 0.12, lo, 0.24, hi - lo, F.BAND, zorder=0, label=T('判定の幅', 'accepted range') if k == 0 and m == 0 else None)
            ax.plot(xs, r, ls='none', ms=6.5, zorder=4, **style[mode])
            for x, v in zip(xs, r):                         # 値は点の下(マニングの式の線に掛かるときは上)
                up = v > 0.99
                F.label(ax, x, v + (0.016 if up else -0.016), '%.2f' % v, ha='center', va='bottom' if up else 'top')
        ax.axhline(1.0, color=F.THEORY, lw=1.3, zorder=2, label=T('マニングの式', 'Manning'))
        ax.set_xticks(range(3))
        ax.set_xticklabels(['%.4g°' % round(C.ANGLE[o], 1) for o, _ in M.ORIENT])
        ax.set_xlim(-0.6, 2.6)
        ax.set_ylim(0.55, 1.1)
        ax.set_xlabel(T('格子に対する川の向き', 'river direction to the grid'))
        ax.set_title(SEC[sec])
        F.grid(ax, axis='y')
    axes[0].set_ylabel(T('流量 ÷ 列ごとのマニングの式', 'discharge / column-by-column Manning'))
    h, lab = axes[2].get_legend_handles_labels()
    fig.legend(h, lab, loc='lower center', ncol=5, bbox_to_anchor=(0.5, -0.07))
    F.save(fig, 'rivsect.svg')


def main():
    setup()
    cause()
    os.chdir(HERE)
    if all(os.path.exists('result_%s/H9999.bil' % M.name(r)) for r in M.RUNS):
        res = {r: C.measure(r) for r in M.RUNS}
        result(res)
        C.table(M.RUNS, res)
    else:
        print('result_<section>_<direction>_<mode>/ not found; run ./Run.sh first (only the setup and cause figures were drawn)')


if __name__ == '__main__':
    main()
