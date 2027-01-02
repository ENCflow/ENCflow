#!/usr/bin/env python3
"""test/inflowdist の README の図(Run.sh の後に実行する)。

  python3 Fig.py        日本語の図(figs/)
  python3 Fig.py en     英語の図(en/figs/)

  setup.svg    流入の区間の横断面と、重みに使う深さ
  result.svg   横揺れの減りかた、配分の割合、複断面の川の流入口の水面と、水位の差が消えるまでの距離
依存: numpy, matplotlib(図の保存は test/Scripts/figsave.py)。計算本体の外で、CI では回さない
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
import make_init as mi  # noqa: E402
import Check_inflowdist as C  # noqa: E402

T, S, plt = F.T, F.SERIES, F.plt
MODE = {2: T('2(通水能按分)', '2 (conveyance)'), 1: T('1(水深按分)', '1 (depth)'), 0: T('0(均等按分)', '0 (uniform)')}
COL = {2: S[0], 1: S[2], 0: S[1]}
LEV, DEP = F.THEORY, S[1]                    # 区間の平均の水位、重みに使う深さ


def sect(ax, cells, land, title, note, tilt=1.0, ylim=None, wmax=1.0):
    """流入の区間の横断面。cells は (地盤高, 水深, 有効) を南から。破線が平均の水位、太い線が重みに使う深さ。"""
    n = len(cells)
    act = [j for j in range(n) if cells[j][2]]
    ref = np.mean([cells[j][0] + cells[j][1] for j in act])
    lev = [ref + tilt * (c[0] + c[1] - ref) if c[2] else 0.0 for c in cells]
    lo = ylim[0]
    for j, c in enumerate(cells):
        z = c[0] if c[2] else land
        ax.fill_between([j, j + 1], lo, z, color=F.GROUND, lw=0, zorder=1)
        ax.plot([j, j + 1], [z, z], color=F.GROUND_LINE, lw=1.0, zorder=3)
        if c[2]:
            ax.fill_between([j, j + 1], z, lev[j], color=F.WATER, lw=0, zorder=2)
            ax.plot([j, j + 1], [lev[j]] * 2, color=F.WATER_LINE, lw=1.4, zorder=4)
        if j and (c[2] != cells[j - 1][2] or c[0] != cells[j - 1][0]):
            zp = cells[j - 1][0] if cells[j - 1][2] else land
            ax.plot([j, j], [z, zp], color=F.GROUND_LINE, lw=1.0, zorder=3)
    w = [cells[j][1] ** (5.0 / 3.0) for j in act]
    eta = sum(a * (cells[j][0] + cells[j][1]) for a, j in zip(w, act)) / sum(w)
    ax.plot([act[0] - 0.6, act[-1] + 1.6], [eta, eta], color=LEV, lw=1.3, ls=(0, (5, 3)), zorder=6)
    for j in act:
        d = min(max(eta - cells[j][0], 0.0), C.DCAP * cells[j][1])
        if d > 0:
            ax.plot([j + 0.5] * 2, [cells[j][0], cells[j][0] + d], color=DEP, lw=2.4, solid_capstyle='butt', zorder=5)
        else:
            ax.plot([j + 0.5], [cells[j][0]], marker='x', ms=4, mew=1.2, color=DEP, zorder=7)
    ax.set_xlim(0, n)
    ax.set_ylim(*ylim)
    ax.set_xticks([])
    ax.set_title(title)
    ax.set_xlabel(note)
    return eta


def plan(ax):
    """川の平面(模式)。西の端の列に流量を入れ、東の端は水位を決めた海。"""
    nx, n0, nb = 15, 2, 8
    F.rect(ax, 0, 0, nx, nb + 2 * n0, F.GROUND, zorder=0)
    F.rect(ax, 0, n0, nx, nb, F.WATER, zorder=1)
    F.rect(ax, 0, n0, 1, nb, F.WINDOW, zorder=1)
    F.rect(ax, nx - 2, n0, 2, nb, '#8fbdf0', zorder=1)
    for j in range(nb + 1):
        ax.plot([0, nx], [n0 + j] * 2, color='white', lw=0.6, zorder=2)
    for i in range(1, nx):
        ax.plot([i, i], [n0, n0 + nb], color='white', lw=0.6, zorder=2)
    for j in range(nb):
        F.arrow(ax, (-1.5, n0 + j + 0.5), (-0.1, n0 + j + 0.5), lw=1.2)
    F.arrow(ax, (5.0, n0 + nb / 2), (8.0, n0 + nb / 2))
    ax.annotate('', (2.2, n0 + 0.4), (2.2, n0 + nb - 0.4), arrowprops=dict(arrowstyle='<->', color=DEP, lw=1.8), zorder=6)
    F.label(ax, 2.5, n0 + nb - 1.3, T('水面の横揺れ', 'sway of the surface'), ha='left', va='center')
    F.label(ax, 6.5, n0 + nb / 2 - 0.9, T('流れ', 'flow'), ha='center', va='center')
    F.label(ax, nx - 1, n0 + nb / 2, T('海', 'sea'), ha='center', va='center')
    F.label(ax, nx / 2, 1.0, T('計算外', 'outside'), ha='center', va='center')
    F.label(ax, 0.5, n0 + nb + 1.0, T('流入の区間(1 列目)', 'inflow segment (first column)'), ha='left', va='center')
    ax.set_xlim(-1.8, nx + 0.2)
    ax.set_ylim(-0.2, nb + 2 * n0 + 0.2)
    ax.set_xticks([])
    ax.set_yticks([])
    for k in ('left', 'bottom'):
        ax.spines[k].set_visible(False)
    ax.set_title(T('(a) sw・cs: 川の平面(模式)', '(a) sw, cs: plan of the river (sketch)'))


def thin(r, keep):
    """図のために、同じ形のセルの数を減らす。keep は残す行の番号。"""
    return [r[j] for j in keep]


def fig_setup():
    fig, axs = plt.subplots(2, 3, figsize=(13.0, 6.6))
    plan(axs[0, 0])
    sect(axs[0, 1], mi.geometry('sh_a_2')[0], 4.2, T('(b) sh_a・sh_f・cs: 本川と河川敷', '(b) sh_a, sh_f, cs: main channel, flood plain'),
         T('水面が平らなら、重みの深さは水深と同じ', 'level surface: the weighting depth is the water depth'), ylim=(-0.5, 5.0))
    r = mi.geometry('sh_b_2')[0]
    act = [j for j in range(len(r)) if r[j][2]]
    sect(axs[0, 2], thin(r, [0] + act[:6] + [act[10] - 1] + act[10:16] + [0]), 6.2, T('(c) sh_b: 堤防の裏の低い土地', '(c) sh_b: low land behind the levee'),
         T('浅い水は、水深の 1.5 倍で頭打ち', 'shallow water: capped at 1.5 times its depth'), ylim=(-0.5, 7.0))
    r = mi.geometry('sh_c_2')[0]
    act = [j for j in range(len(r)) if r[j][2]]
    sect(axs[1, 0], thin(r, [0] + act[:6] + [act[10] - 1] + act[10:18] + [0]), 9.0, T('(d) sh_c: 高い土地の水たまり', '(d) sh_c: puddle on high land'),
         T('川の水位より高い水たまり(×)には配らない', 'nothing goes to a puddle above the river level (×)'), ylim=(-0.5, 10.0))
    sect(axs[1, 1], mi.geometry('sh_d_2')[0], 4.2, T('(e) sh_d: 左右に傾いた水面(傾きは 20 倍)', '(e) sh_d: tilted surface (tilt × 20)'),
         T('水面が傾いても、重みの深さは左右で同じ', 'the weighting depth stays the same on both sides'), tilt=20.0, ylim=(-0.5, 5.0))
    sect(axs[1, 2], mi.geometry('sh_e_2')[0], 4.2, T('(f) sh_e: 水位の違う 2 本の川', '(f) sh_e: two rivers at different levels'),
         T('1 つの区間にまとめると、水位の低い川に多く入る', 'in one segment, the lower river takes more'), ylim=(-1.6, 5.0))
    for ax in (axs[0, 1], axs[1, 0]):
        ax.set_ylabel(T('高さ (m)', 'elevation (m)'))
    h = [plt.Line2D([], [], color=LEV, lw=1.3, ls=(0, (5, 3))), plt.Line2D([], [], color=DEP, lw=2.4),
         plt.Rectangle((0, 0), 1, 1, fc=F.WATER, ec=F.WATER_LINE), plt.Rectangle((0, 0), 1, 1, fc=F.GROUND, ec=F.GROUND_LINE)]
    fig.legend(h, [T('区間の平均の水位 η_s', 'mean level of the segment η_s'), T('重みに使う深さ d', 'weighting depth d'), T('水', 'water'), T('地盤・計算外', 'ground, outside')],
               loc='lower center', ncol=4, frameon=False)
    fig.tight_layout(h_pad=1.6, w_pad=1.6, rect=(0, 0.045, 1, 1))
    F.save(fig, 'setup.svg')


def fig_result():
    fig, axs = plt.subplots(2, 2, figsize=(11.8, 7.8))
    ax = axs[0, 0]
    for c, col in (('sw_4_2', S[0]), ('sw_8_2', S[1]), ('sw_16_2', S[2])):
        a, b = C.probe(c, 1), C.probe(c, 2)
        t = np.array([p[0] for p in a]) * 60.0
        e = np.array([q[2] + q[3] - p[2] - p[3] for p, q in zip(a, b)]) * 1000
        nb = mi.SW[c.split('_')[1]][0]
        k = np.minimum(t.astype(int), 29)
        ax.step(np.arange(31), [np.abs(e[k == m]).max() for m in list(range(30)) + [29]], where='post', color=col, lw=1.8,
                label=T('%d セル × 4 m' % nb, '%d cells × 4 m' % nb), zorder=3)
    ax.set_yscale('log')
    ax.set_ylim(1e-3, 40)
    ax.set_xlim(0, 30)
    ax.set_xlabel(T('時間 (min)', 'time (min)'))
    ax.set_ylabel(T('左右の岸の水位の差の、1 分ごとの最大 (mm)', 'largest level difference between\nthe banks in each minute (mm)'))
    ax.set_title(T('(a) 流入口の水面の横揺れ(モード 2)', '(a) Sway of the surface at the inflow (mode 2)'))
    ax.legend(loc='upper right')
    ax = axs[0, 1]
    names = {'a': T('河川敷', 'flood plain'), 'b': T('低い土地', 'low land'), 'c': T('水たまり', 'puddle'), 'd': T('右半分', 'right half'), 'e': T('もう 1 本の川', 'second river'),
             'f': T('河川敷\n(速い流れ)', 'flood plain\n(fast flow)')}
    for m, k in enumerate(mi.SH):
        for o, d in ((-0.19, 2), (0.19, 1)):
            c = 'sh_%s_%d' % (k, d)
            g = C.groups_of(c)[1]
            v = 100 * sum(C.share_run(c)[j] for j in g)
            r, dx, _, _, q, _, _, _, _ = mi.geometry(c)
            f = 100 * sum(C.share_formula(r, d, q, dx)[0][j] for j in g)
            ax.bar(m + o, v, 0.34, color=COL[d], zorder=3, label=T('計算 ', 'run, mode ') + MODE[d] if not m else None)
            ax.plot([m + o - 0.19, m + o + 0.19], [f, f], color=F.THEORY, lw=1.6, zorder=5, label=T('配分の式', 'formula') if not m and d == 1 else None)
            ax.text(m + o, max(v, f) + 1.5, '%.1f' % v, ha='center', va='bottom', fontsize=8, color=F.TEXT)
    ax.set_xticks(range(len(mi.SH)))
    ax.set_xticklabels(['%s\n%s' % ('sh_' + k, names[k]) for k in mi.SH])
    ax.set_ylim(0, 80)
    ax.set_ylabel(T('2 つ目の組に入った割合 (%)', 'share of the second group (%)'))
    ax.set_title(T('(b) 配分の割合', '(b) Share of the inflow'))
    ax.legend(loc='upper left')
    ax = axs[1, 0]
    r = mi.geometry('cs_s_2')[0]
    on = [j for j in range(len(r)) if r[j][2]]
    n = len(on)
    y = (np.arange(n) + 0.5) * mi.CS_DX
    zref = mi.CS['s'] * mi.CS_DX * (mi.CS_L - 1 - 0) + 3.0                    # 流入口の列の、等流の水位
    for d in (2, 1, 0):
        last = [C.probe('cs_s_%d' % d, k + 1)[-1] for k in range(n)]
        ax.plot(y, [100 * (p[2] + p[3] - zref) for p in last], color=COL[d], marker='o', ms=5, mec='white', mew=0.5, lw=1.6, label=T('モード ', 'mode ') + MODE[d], zorder=4)
    ax.set_ylim(-0.5, 15)
    ax.axvspan(0, 4 * mi.CS_DX, color=F.WATER, lw=0, zorder=0, alpha=0.45)
    F.label(ax, 20, 0.97, T('本川', 'main channel'), ha='center', va='top', transform=ax.get_xaxis_transform())
    F.label(ax, 80, 0.97, T('河川敷', 'flood plain'), ha='center', va='top', transform=ax.get_xaxis_transform())
    ax.set_xlabel(T('川を横切る距離 (m)', 'distance across the river (m)'))
    ax.set_ylabel(T('流入口の水位 − 等流の水位 (cm)', 'level at the inflow − uniform flow (cm)'))
    ax.set_title(T('(c) 遅い川 cs_s の、流入口の水面', '(c) Surface at the inflow of the slow river cs_s'))
    ax.legend(loc=(0.02, 0.5))
    ax = axs[1, 1]
    x = [(i - 1) * mi.CS_DX for i in mi.CS_COLS]
    for c, d, ls in (('cs_s_2', 2, '-'), ('cs_s_1', 1, '-'), ('cs_s_0', 0, '-'), ('cs_f_2', 2, (0, (4, 2))), ('cs_f_1', 1, (0, (4, 2))), ('cs_f_0', 0, (0, (4, 2)))):
        e = C.compound(c)[2]
        ax.plot(x, [100 * a for a in e], color=COL[d], ls=ls, marker='o' if c[3] == 's' else 's', ms=5, mec='white', mew=0.5, lw=1.8,
                label=(T('遅い川、モード %d', 'slow river, mode %d') if c[3] == 's' else T('速い川、モード %d', 'fast river, mode %d')) % d, zorder=4)
    ax.set_xlabel(T('流入口からの距離 (m)', 'distance from the inflow (m)'))
    ax.set_ylabel(T('本川の水位 − 河川敷の水位 (cm)', 'main channel − flood plain (cm)'))
    ax.set_title(T('(d) 本川と河川敷の水位の差', '(d) Level difference between main channel and flood plain'))
    ax.legend(loc='lower right')
    for ax in axs.flat:
        F.grid(ax)
    fig.tight_layout(h_pad=1.8, w_pad=1.8)
    F.save(fig, 'result.svg')


if __name__ == '__main__':
    os.chdir(HERE)
    fig_setup()
    if os.path.isdir('result_cs_f_0'):
        fig_result()
    else:
        print('result_<case>/ not found; run ./Run.sh first')
