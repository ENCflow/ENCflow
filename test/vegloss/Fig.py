#!/usr/bin/env python3
"""test/vegloss の図: 木の流出と倒伏(fn_vegloss)。

  python3 Fig.py        → figs/setup.svg(配置と判定の決まり)・figs/result.svg(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)から描く。結果の図は ./Run.sh の結果(save_<構成>/・result_<構成>/)を読み、式の値は
Check_vegloss.py・make_init.py と同じ関数で計算する。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_vegloss as C  # noqa: E402
import make_init as M  # noqa: E402

COL = F.SERIES[:5]                       # 水路 A〜E
TREES, TRUNK = '#5b8c5a', '#7a5c3e'      # 樹冠、幹と根
KM = M.DX / 1000.0
YK = (np.arange(M.NY) + 0.5) * KM        # 流下距離 (km。セル中心)
SHOWN = ((0, 3), (0, 8), (1, 4), (1, 7), (1, 10), (2, 3))    # 図 (b) に描く記録の地点(水路, 行)


def lab(k):
    return T('水路 ', 'channel ') + 'ABCDE'[k]


# ---------------------------------------------------------------- 配置図
def tree(ax, x, z, s=1.0, tilt=0.0, zorder=5):
    """幹・樹冠・根の略図(x: 根元、z: 根元の高さ)"""
    c, sn = np.cos(tilt), np.sin(tilt)

    def r(px, pz):
        return x + s * (c * px + sn * pz), z + s * (-sn * px + c * pz)
    ax.plot(*zip(r(0, 0), r(0, 1.9)), color=TRUNK, lw=3.2, solid_capstyle='butt', zorder=zorder)
    th = np.linspace(0, 2 * np.pi, 60)
    ax.fill(*r(0.42 * np.cos(th), 2.25 + 0.62 * np.sin(th)), color=TREES, lw=0, zorder=zorder + 1)
    for a in (-0.55, -0.28, 0.0, 0.28, 0.55):
        ax.plot(*zip(r(0, 0), r(a, -0.62 + 0.5 * abs(a))), color=TRUNK, lw=1.3, zorder=zorder)


def setup():
    fig = F.plt.figure(figsize=(11.0, 4.7))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.35, 1.0], wspace=0.06)
    a, b = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])
    rng = np.random.default_rng(3)

    # (a) 5 本の水路の平面(幅は誇張)
    ln = M.NY * KM
    for k in range(5):
        y0 = 4.0 - k
        F.rect(a, 0, y0 - 0.28, ln, 0.56, F.WATER, zorder=1)
        for s in (-0.28, 0.28):
            a.plot([0, ln], [y0 + s] * 2, color=F.WALL, lw=1.2, zorder=3)
        if k < 4:
            x = 0.1 + (ln - 0.12) * rng.random(110)
            a.plot(x, y0 - 0.22 + 0.44 * rng.random(110), ls='none', marker='o', ms=2.9, color=TREES, zorder=2)
        F.arrow(a, (-0.42, y0), (-0.03, y0))
        F.note(a, -0.47, y0, lab(k), ha='right', va='center', color=F.TEXT)
    F.note(a, ln / 2, 4.31, T('A〜D に木、E は構成 scour・turb では木なし', 'trees in A to D; none in E of scour and turb'),
           ha='center', va='bottom', color=F.TEXT)
    for (j1, j2), y, s in ((M.ROWS['moment'], -0.62, T('根の強さ・深さを与える行(moment・turb)', 'rows with root strength (moment, turb)')),
                           (M.ROWS['scour'], -1.0, T('同(scour)', 'the same (scour)'))):
        F.rect(a, (j1 - 1) * KM, y - 0.15, (j2 - j1 + 1) * KM, 0.3, F.WINDOW, ec=F.GROUND_LINE, lw=0.6)
        F.note(a, (j1 - 1 + j2) / 2 * KM, y, s, ha='center', va='center', color=F.TEXT)
    y, j1, j2 = -1.38, C.SEG.start + 1, C.SEG.stop
    F.rect(a, (j1 - 1) * KM, y - 0.15, (j2 - j1 + 1) * KM, 0.3, F.WINDOW, ec=F.GROUND_LINE, lw=0.6)
    F.note(a, (j1 - 1) * KM - 0.06, y, T('等流・モーメント・濃度を判定する行', 'flow, moment and load judged here'), ha='right', va='center', color=F.TEXT)
    F.note(a, ln + 0.06, 2.0, T('南端:\n水位規定\n(scour は\n自由流出)', 'south end:\nfixed stage\n(scour: free\noutflow)'), ha='left', va='center')
    F.dim(a, (0, -1.82), (ln, -1.82), T('%g m(幅 1 セル = %g m。図の幅は誇張)', '%g m (one cell wide = %g m; width exaggerated)')
          % (ln * 1000, M.DX))
    a.set_xlim(-1.15, ln + 1.0)
    a.set_ylim(-2.05, 4.75)
    a.axis('off')
    a.set_title(T('(a) 水路 A〜E の平面', '(a) Plan of channels A to E'))

    # (b) 判定の決まり
    zb, zs, z0 = 0.0, 1.55, 0.36                  # 今の河床、水面、始めの河床
    F.rect(b, 0, zb, 6.4, zs, F.WATER, zorder=1)
    F.rect(b, 0, -1.25, 6.4, 1.25, F.GROUND, zorder=1)
    b.plot([0, 6.4], [zs, zs], color=F.WATER_LINE, lw=1.2, zorder=3)
    b.plot([0, 6.4], [zb, zb], color=F.GROUND_LINE, lw=1.2, zorder=3)
    b.plot([0, 6.4], [z0, z0], color=F.GROUND_LINE, lw=1.0, ls='--', zorder=3)
    tree(b, 2.9, z0)
    for z in (0.55, 0.9, 1.25):
        F.arrow(b, (0.35, z), (1.15, z))
    F.label(b, 1.25, 0.9, T('流速 U', 'speed U'), ha='left', va='center')
    F.label(b, 1.0, z0 - 0.18, T('始めの河床', 'initial bed'), ha='center', va='center')
    F.dim(b, (4.35, zb), (4.35, z0), '')
    F.label(b, 4.45, 0.18, T('掘れた深さ Δz', 'scour Δz'), ha='left', va='center')
    F.dim(b, (3.75, z0 - 0.62), (3.75, z0), '')
    F.label(b, 3.85, -0.20, T('根の深さ D$_{root}$', 'root depth D$_{root}$'), ha='left', va='center')
    F.dim(b, (6.05, zb), (6.05, zs), 'h')
    F.note(b, 3.2, -0.66, T('流出: Δz ≧ D$_{root}$', 'washed out: Δz ≥ D$_{root}$'), ha='center', va='center', color=F.TEXT)
    F.note(b, 3.2, -0.98, T('倒伏: M > M$_c$ (1 - Δz/D$_{root}$)', 'overturned: M > M$_c$ (1 - Δz/D$_{root}$)'), ha='center', va='center', color=F.TEXT)
    F.note(b, 5.0, 2.62, T('M: 流れの抗力が\n根元に働かせるモーメント\n(木 1 本あたり)', 'M: moment of the flow\ndrag at the foot\n(per tree)'),
           ha='center', va='center')
    b.set_xlim(-0.1, 6.5)
    b.set_ylim(-1.35, 3.6)
    b.axis('off')
    b.set_title(T('(b) 木が失われる決まり', '(b) When the trees are lost'))
    F.save(fig, 'setup.svg')


# ---------------------------------------------------------------- 結果の図
def judged():
    """判定の値の一覧(名前、値、許容)。Check_vegloss.py と同じ式"""
    rows = []
    for cfg in ('moment', 'moment0'):
        fsub, conf = M.CONF[cfg]
        h, v, vm = C.saved(cfg, 'state', 1)[0], C.bil(cfg, 'V9998'), C.bil(cfg, 'Vm9999')
        eq = []
        for k, i in enumerate(M.COLS):
            hn = M.depth(C.final_layers(conf[k]), M.q_of(cfg, k), fsub)
            eq.append((k, max(C.rel(h[C.SEG, i - 1], hn), C.rel(v[C.SEG, i - 1], M.q_of(cfg, k) / hn))))
        rows.append((T('等流(%s)', 'uniform flow (%s)') % cfg, eq, C.TOL_UNI))
        rows.append((T('モーメント(%s)', 'moment ratio (%s)') % cfg, [(k, C.rel(vm[C.SEG, M.COLS[k] - 1], conf[k]['ratio'])) for k in (0, 2, 3)], C.TOL_M))
    rows.append((T('濃度(turb)', 'concentration (turb)'), [(k, e[2]) for k, e in enumerate(turb())], C.TOL_EQ))
    return rows


def turb():
    """水路ごとの (濃度、式の値、相対差)"""
    conf = M.CONF['turb'][1]
    st = C.saved('turb', 'state', 6)
    h, hs, v = st[0], st[5], C.bil('turb', 'V9998')
    out = []
    for k, i in enumerate(M.COLS):
        ct = conf[k]['ct'] * (M.RB ** (2.0 / 3.0) if conf[k]['ratio'] > 1.0 else 1.0)
        hh, u = h[C.SEG, i - 1], v[C.SEG, i - 1]
        ts = (C.NS ** 2 * u ** 2 / hh ** (1.0 / 3.0) + ct * u ** 2 / C.GG) / (C.SG * C.D50) * (1.0 + M.S ** 2) ** (7.0 / 6.0)
        ce = C.ceq_itakura(ts)
        out.append((float((hs[C.SEG, i - 1] / hh).mean()), float(ce.mean()), C.rel(hs[C.SEG, i - 1] / hh, ce)))
    return out


def result():
    fig = F.plt.figure(figsize=(11.0, 7.9))
    gs = fig.add_gridspec(2, 1, hspace=0.36)
    top, bot = gs[0].subgridspec(1, 2, wspace=0.2), gs[1].subgridspec(1, 2, wspace=0.46)
    a, b, c, d = (fig.add_subplot(g) for g in (top[0], top[1], bot[0], bot[1]))

    # (a) moment: モーメントの比の期間最大の、流下方向の分布
    conf = M.CONF['moment'][1]
    vm, vs = C.bil('moment', 'Vm9999'), C.bil('moment', 'Vs9998')
    r = C.managed('moment')
    for k in range(4):
        i = M.COLS[k] - 1
        a.axhline(conf[k]['ratio'], color=F.THEORY, lw=1.0, zorder=3, label=T('等流の式の値', 'formula, uniform flow') if k == 0 else None)
        kept = bool((vs[r, i] == 1.0).all())
        a.plot(YK[r][k % 2::2], vm[r, i][k % 2::2], ls='none', marker='o' if kept else 'X', ms=4.6 if kept else 6.0, color=COL[k],
               mec='white', mew=0.4, zorder=5, label=lab(k) + (T(': 残った', ': stand') if kept else T(': 倒れた', ': lost')))
    a.axhline(1.0, color=F.SERIES[7], lw=1.6, zorder=2, label=T('根の強さ', 'root strength'))
    a.set_xlim(0, M.NY * KM)
    a.set_ylim(0.4, 1.32)
    a.set_xlabel(T('流下距離 (km)', 'distance downstream (km)'))
    a.set_ylabel(T('モーメント / 根の強さ(期間の最大)', 'moment / root strength (maximum)'))
    h, lb = a.get_legend_handles_labels()
    o = [1, 2, 3, 4, 0, 5]
    a.legend([h[k] for k in o], [lb[k] for k in o], loc='center', bbox_to_anchor=(0.5, 0.36), ncol=2)
    a.set_title(T('(a) moment: 根の強さを超えた B だけが倒れる', '(a) moment: only B, above its root strength, is lost'))
    F.grid(a)

    # (b) scour: 掘れた深さとモーメントの平面を、木がたどった道
    conf = M.CONF['scour'][1]
    b.plot([0, 1], [1, 0], color=F.SERIES[7], lw=1.8, zorder=3, label=T('木が失われる線', 'the trees are lost'))
    for n, (k, j) in enumerate(C.PROBES):
        if (k, j) not in SHOWN:
            continue
        with open('result_scour/probes/probe%04d.csv' % (n + 1)) as f:
            q = np.array([[float(x) for x in s.split(',')] for s in f if not s.startswith('#')])
        cc, mc = conf[k], M.mc_of('scour', k) * conf[k]['nt']
        x = np.maximum(0.0, q[0, 2] - q[:, 2]) / (cc['dr'] or 0.3)
        y = np.array([M.moment(cc['layers'], hh, u) if hh > 0.0 else 0.0 for hh, u in zip(q[:, 3], q[:, 6])]) / mc if mc > 0.0 else 0.0 * x
        w = np.nonzero((x if cc['dr'] > 0.0 else 0.0 * x) + y >= 1.0)[0]
        e = w[0] + 1 if len(w) else len(x)
        s = slice(int(1200 / C.DT), e)                               # 始めの 20 分(流量が増えるあいだ)は描かない
        b.plot(x[s][::20], y[s][::20], color=COL[k], lw=1.2, zorder=4)
        if len(w):
            b.plot(x[e - 1], y[e - 1], marker='X', ms=7, color=COL[k], mec='white', mew=0.5, zorder=6, ls='none')
        else:
            F.note(b, 1.43, y[-1] + 0.03, T('%.1f まで掘れても残る →' % x[-1], 'still standing at %.1f →' % x[-1]), ha='right', va='bottom')
    for k, s in ((0, T('水路 A(根の深さだけ)', 'channel A (root depth only)')), (1, T('水路 B(両方)', 'channel B (both)')),
                 (2, T('水路 C(根の強さだけ)', 'channel C (root strength only)'))):
        b.plot([], [], color=COL[k], lw=1.6, label=s)
    b.plot([], [], marker='X', ls='none', ms=7, color=F.TEXT2, label=T('失われた時', 'when lost'))
    b.set_xlim(-0.02, 1.45)
    b.set_ylim(-0.03, 1.25)
    b.set_xlabel(T('掘れた深さ / 根の深さ 0.3 m', 'scour / root depth of 0.3 m'))
    b.set_ylabel(T('モーメント / 根の強さ', 'moment / root strength'))
    b.legend(loc='upper right')
    b.set_title(T('(b) scour: 掘れていくセルがたどった道', '(b) scour: paths of the cells as the bed is scoured'))
    F.grid(b)

    # (c) turb: 平衡の濃度
    for k, (cc, ce, _) in enumerate(turb()):
        c.bar(k, 100 * cc, width=0.62, color=COL[k])
        c.plot([k - 0.4, k + 0.4], [100 * ce] * 2, color=F.THEORY, lw=1.6, label=T('式の平衡の濃度', 'formula') if k == 0 else None)
        F.note(c, k, 100 * cc + 0.03, '%.2f' % (100 * cc), ha='center', va='bottom', color=F.TEXT)
    c.set_xticks(range(5), [T('A\n立っている', 'A\nstanding'), T('B\n倒れた', 'B\nlost'), T('C(密)\n立っている', 'C (dense)\nstanding'),
                            T('D(密)\n倒れた', 'D (dense)\nlost'), T('E\n木なし', 'E\nno trees')], fontsize=8)
    c.set_ylim(0, 1.9)
    c.set_ylabel(T('浮遊砂の体積濃度 (%)', 'suspended sand by volume (%)'))
    c.legend(loc='upper right')
    c.set_title(T('(c) turb: 木が倒れると流速が増え、乱れの分は減る', '(c) turb: losing trees raises the speed, cuts the wakes'))
    F.grid(c, 'y')

    # (d) 判定の値と許容
    rows = judged()
    for y, (_, vals, tol) in enumerate(rows):
        for k, v in vals:
            d.plot([v], [y], marker='o', ms=6, ls='none', mec='white', mew=0.7, color=COL[k])
        d.plot([tol, tol], [y - 0.36, y + 0.36], color=F.SERIES[7], lw=2.0)
    for k in range(5):
        d.plot([], [], marker='o', ms=6, ls='none', color=COL[k], label=lab(k))
    d.plot([], [], color=F.SERIES[7], lw=2.0, label=T('許容', 'limit'))
    d.set_xscale('log')
    d.set_xlim(1e-10, 1e-2)
    d.set_yticks(range(len(rows)), [x[0] for x in rows])
    d.invert_yaxis()
    d.set_xlabel(T('式との差(相対)', 'relative difference from the formula'))
    d.legend(loc='upper left', ncol=1)
    d.set_title(T('(d) 判定の値と許容', '(d) Judged values and limits'))
    F.grid(d, 'x')
    F.save(fig, 'result.svg')


if __name__ == '__main__':
    setup()
    result()
