#!/usr/bin/env python3
"""test/vegturb の図: 幹の後流の乱れが砂に足すせん断(fn_vegturb)。

  python3 Fig.py        → figs/setup.svg(配置)・figs/result.svg(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)から描く。結果の図は ./Run.sh の結果(save_<構成>/state.dat と result_<構成>/ の
bil)を読み、式の値は Check_vegturb.py と同じ関数で計算する。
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
import Check_vegturb as C  # noqa: E402
import make_init as M  # noqa: E402

COL = F.SERIES[:3]                       # 水路 A・B・C
YK = (np.arange(M.NY) + 0.5) * M.DX / 1000.0     # 流下距離 (km。セル中心)
YE = np.arange(M.NY + 1) * M.DX / 1000.0         # 流下距離 (km。セルの辺)
YO = M.NOPEN * M.DX / 1000.0                     # 木の始まる所 (km)
FS = (1.0 + M.S ** 2) ** (7.0 / 6.0)
TREES = '#5b8c5a'                        # 木


# ---------------------------------------------------------------- 配置図
def setup():
    fig = F.plt.figure(figsize=(11.0, 4.6))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.75, 1.0], wspace=0.12)
    a, b = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])
    rng = np.random.default_rng(1)

    # (a) 3 本の水路の平面(幅は誇張)
    ln = M.NY * M.DX / 1000.0
    for k, (nd, d) in enumerate(M.TREE):
        y0 = 2.0 - k
        F.rect(a, 0, y0 - 0.3, ln, 0.6, F.WATER, zorder=1)
        a.plot([0, ln], [y0 - 0.3] * 2, color=F.WALL, lw=1.2, zorder=3)
        a.plot([0, ln], [y0 + 0.3] * 2, color=F.WALL, lw=1.2, zorder=3)
        if nd > 0:
            m = 60 if k == 1 else 180
            a.plot(YO + (ln - YO) * rng.random(m), y0 - 0.25 + 0.5 * rng.random(m), ls='none', marker='o',
                   ms=2.4 if k == 1 else 3.6, color=TREES, zorder=2)
        F.arrow(a, (-0.42, y0), (-0.03, y0))
        F.note(a, -0.47, y0, T('水路 ', 'channel ') + 'ABC'[k], ha='right', va='center', color=F.TEXT)
        F.note(a, ln / 2, y0 + 0.33, T('木なし', 'no trees') if nd == 0 else
               T('%g 本/m²、直径 %g m: c$_t$ = %.4f、C$_D$a = %.4f 1/m', '%g stems/m², %g m thick: c$_t$ = %.4f, C$_D$a = %.4f 1/m')
               % (nd, d, M.CT[k], M.CDA[k]), ha='center', va='bottom', color=F.TEXT)
    a.plot([YO, YO], [-0.45, 2.72], color=F.TEXT2, lw=0.9, ls='--', zorder=4)
    F.note(a, YO, 2.75, T('ik・bl・mb の木はここから南', 'trees of ik, bl and mb start here'), ha='center', va='bottom')
    for r, y in ((C.OPEN, -0.62), (C.WOOD, -0.62)):
        F.rect(a, (r[0] - 1) * M.DX / 1000.0, y - 0.06, (r[1] - r[0] + 1) * M.DX / 1000.0, 0.12, F.WINDOW, ec=F.GROUND_LINE, lw=0.6)
    F.note(a, (C.WOOD[1] + 1) * M.DX / 1000.0, -0.62, T('濃度を判定する区間', 'concentration judged here'), ha='left', va='center')
    F.note(a, ln + 0.06, 1.0, T('ik・vr・mx:\n水位規定\n(等流水深)\n\nbl・mb:\n自由流出',
                                'ik, vr, mx:\nfixed stage\n(uniform\ndepth)\n\nbl, mb:\nfree outflow'), ha='left', va='center')
    F.dim(a, (0, -0.95), (ln, -0.95), T('%g m(幅 1 セル = %g m。図の幅は誇張)', '%g m (one cell wide = %g m; width exaggerated)')
          % (ln * 1000, M.DX))
    a.set_xlim(-1.05, ln + 0.75)
    a.set_ylim(-1.2, 3.05)
    a.axis('off')
    a.set_title(T('(a) 水路 A・B・C の平面', '(a) Plan of channels A, B, C'))

    # (b) 池の平面
    n = M.BN
    F.rect(b, 0, 0, n, n, F.WATER, zorder=1)
    F.rect(b, M.BX - 1, 0, n - M.BX + 1, n, F.HIGH, zorder=2)
    th = np.linspace(0, 2 * np.pi, 200)
    b.fill(14.5 + M.BRAD * np.cos(th), n - 20.5 + M.BRAD * np.sin(th), color=F.WATER_LINE, alpha=0.3, lw=0, zorder=3)
    b.plot(21.5 + 15 * np.cos(th), n - 19.5 + 15 * np.sin(th), color=TREES, lw=1.4, ls='--', zorder=4)
    b.plot([0, n, n, 0, 0], [0, 0, n, n, 0], color=F.WALL, lw=3.0, zorder=5)
    F.label(b, 10, n - 20.5, T('水の山\n+%g m' % M.BAMP, 'water mound\n+%g m' % M.BAMP), ha='center', va='center')
    F.label(b, 33.5, 5, T('段(+%g m)' % M.BSTEP, 'step (+%g m)' % M.BSTEP), ha='center')
    F.label(b, 11, 3.5, T('水面 %g m' % M.BH, 'water level %g m' % M.BH), ha='center')
    F.label(b, 21.5, n - 2.4, T('破線の中に木(c$_t$ はセルごとに 0〜0.04)', 'trees inside the dashed circle (c$_t$ 0 to 0.04)'),
            ha='center', va='center')
    F.dim(b, (0, -2.5), (n, -2.5), '%d m' % n)
    b.set_xlim(-1, n + 1)
    b.set_ylim(-4.5, n + 1)
    b.set_aspect('equal')
    b.axis('off')
    b.set_title(T('(b) 池の平面(box・cons)', '(b) Plan of the basin (box, cons)'))
    F.save(fig, 'setup.svg')


# ---------------------------------------------------------------- 結果の図
def tau_of(tag, k, wood=True):
    """構成 tag の水路 k の判定の区間の τ* の 2 つの分"""
    d, _ = C.SAND[tag]
    r = C.WOOD if wood else C.OPEN
    h = C.state(tag, M.NY, M.NX)['h'][C.seg(r), M.COLS[k] - 1]
    v = C.bil(tag, 'V9998', M.NY, M.NX)[C.seg(r), M.COLS[k] - 1]
    return (float(C.theta_friction(v, h).mean() / d * FS), float(C.theta_wakes(M.CT[k] if wood else 0.0, v).mean() / d * FS),
            float(v.mean()))


def order_legend(ax, **kw):
    """水路 A・B・C、式の順の凡例(線を先に描くと式が A の次に来るため)"""
    h, lb = ax.get_legend_handles_labels()
    n = [k for k, s in enumerate(lb) if s.startswith(T('水路', 'channel'))]
    o = n + [k for k in range(len(lb)) if k not in n]
    ax.legend([h[k] for k in o], [lb[k] for k in o], **kw)


def result():
    fig = F.plt.figure(figsize=(11.0, 7.8))
    gs = fig.add_gridspec(2, 1, hspace=0.36)
    top, bot = gs[0].subgridspec(1, 2, wspace=0.2), gs[1].subgridspec(1, 2, wspace=0.42)
    a, b, c, d = (fig.add_subplot(g) for g in (top[0], top[1], bot[0], bot[1]))

    # (a) 浮遊砂の濃度の流下方向の分布(ik)
    st = C.state('ik', M.NY, M.NX)
    dd, wf = C.SAND['ik']
    for k, i in enumerate(M.COLS):
        a.plot(YK[:75], 100 * (st['hs'] / np.maximum(st['h'], 1e-9))[:75, i - 1], ls='none', marker='o', ms=4.2, color=COL[k],
               mec='white', mew=0.4, label=T('水路 ', 'channel ') + 'ABC'[k], zorder=5)
        for x0, x1, wood in ((0, YO, False), (YO, 75 * M.DX / 1000.0, True)):
            t1, t2, _ = tau_of('ik', k, wood)
            ce = 100 * float(C.ceq_itakura(np.array([t1 + t2]), dd, wf)[0])
            a.plot([x0, x1], [ce, ce], color=F.THEORY, lw=1.1, zorder=3,
                   label=T('式の平衡の濃度', 'formula') if k == 0 and not wood else None)
    a.axvline(YO, color=F.TEXT2, lw=0.9, ls='--')
    F.note(a, YO - 0.04, 0.32, T('木なし', 'no trees'), ha='right', transform=a.get_xaxis_transform())
    F.note(a, YO + 0.04, 0.32, T('木(抗力なし)', 'trees (no drag)'), ha='left', transform=a.get_xaxis_transform())
    a.set_xlim(0, 75 * M.DX / 1000.0)
    a.set_ylim(0, None)
    a.set_xlabel(T('流下距離 (km)', 'distance downstream (km)'))
    a.set_ylabel(T('浮遊砂の体積濃度 (%)', 'suspended sand by volume (%)'))
    order_legend(a, loc='upper left')
    a.set_title(T('(a) ik: 流れは同じで、木の中だけ濃度が増える', '(a) ik: same flow, more suspended sand in the trees'))
    F.grid(a)

    # (b) τ* の 2 つの分(ik と vr)
    xs, names = [], []
    for g, tag in enumerate(('ik', 'vr')):
        for k in range(3):
            t1, t2, v = tau_of(tag, k)
            x = g * 3.7 + k
            b.bar(x, t1, width=0.72, color=F.SERIES[0], label=T('河床の摩擦(砂粒の粗度)', 'bed friction (grain roughness)') if g + k == 0 else None)
            if t2 > 0:
                b.bar(x, t2, width=0.72, bottom=t1 + 0.03, color=TREES, label=T('幹の後流の乱れ c$_t$U²', 'stem wakes, c$_t$U²') if (g, k) == (0, 1) else None)
            F.note(b, x, t1 + t2 + 0.25, '%.2f' % (t1 + t2), ha='center', va='bottom', color=F.TEXT)
            xs.append(x)
            names.append('%s\n%.2f' % ('ABC'[k], v))
    b.set_xticks(xs, names)
    b.set_ylim(0, 13.5)
    F.note(b, 0.4, 0.55, T('ik: 抗力なし\n(粒径 0.2 mm)', 'ik: no drag\n(0.2 mm sand)'), ha='center', transform=b.get_xaxis_transform(), color=F.TEXT)
    F.note(b, 4.7, 0.28, T('vr: 抗力あり\n(粒径 0.3 mm)', 'vr: with the drag\n(0.3 mm sand)'), ha='center', transform=b.get_xaxis_transform(), color=F.TEXT)
    b.set_ylabel(T('砂の無次元掃流力 τ$_*$', 'dimensionless shear on the sand, τ$_*$'))
    b.legend(loc='upper right')
    b.set_title(T('(b) 砂に働くせん断の 2 つの分(下は流速 m/s)', '(b) The two parts of the shear (below: speed, m/s)'))
    F.grid(b, 'y')

    # (c) 掃流砂の流下方向の分布(bl): 河床の変化を北から足した流砂量と、式
    z0 = np.loadtxt('zinit.txt')
    fac = 7200.0 * 1.0e-5 / ((1.0 - C.PORO) * M.DX)
    st = C.state('bl', M.NY, M.NX)
    for k, i in enumerate(M.COLS):
        q = np.append(0.0, np.cumsum(-(st['z'] - z0)[:, i - 1]) / fac)
        c.plot(YE[1:], 1000 * q[1:], ls='none', marker='o', ms=4.2, color=COL[k], mec='white', mew=0.4,
               label=T('水路 ', 'channel ') + 'ABC'[k], zorder=5)
        c.plot(YE[1:], 1000 * C.channel_transport('bl', k)[1:], color=F.THEORY, lw=1.1, zorder=6,
               label=T('水深・流速からの式の値', 'formula, from depth and speed') if k == 0 else None)
    c.axvline(YO, color=F.TEXT2, lw=0.9, ls='--')
    c.set_yscale('log')
    c.set_xlim(0, M.NY * M.DX / 1000.0)
    c.set_xlabel(T('流下距離 (km)', 'distance downstream (km)'))
    c.set_ylabel(T('掃流砂量 (10$^{-3}$ m²/s)', 'bedload (10$^{-3}$ m²/s)'))
    order_legend(c, loc='center right', bbox_to_anchor=(1.0, 0.33))
    c.set_title(T('(c) bl: 掃流砂量(南端の増加は水面の低下)', '(c) bl: bedload (rise at the south end: drawdown)'))
    F.grid(c)

    # (d) 判定の値と許容
    rows = []
    for tag, places in (('ik', ((C.OPEN, False), (C.WOOD, True))), ('vr', ((C.WOOD, True),)), ('mx', ((C.WOOD, True),))):
        dd, wf = C.SAND[tag]
        st, v = C.state(tag, M.NY, M.NX), C.bil(tag, 'V9998', M.NY, M.NX)
        for r, wood in places:
            vals = []
            for k, i in enumerate(M.COLS):
                h, u = st['h'][C.seg(r), i - 1], v[C.seg(r), i - 1]
                t = (C.theta_friction(u, h) + C.theta_wakes(M.CT[k] if wood else 0.0, u)) / dd * FS
                ce = C.ceq_vanrijn(t, dd, wf) / C.beta_of(u, h, wf) if tag == 'vr' else C.ceq_itakura(t, dd, wf) * (0.4 if tag == 'mx' else 1.0)
                vals.append(C.rel(st['hs'][C.seg(r), i - 1] / h, ce))
            rows.append((T('濃度 ', 'conc. ') + tag + ('' if wood else T('(木の手前)', ' (no trees)')), vals, C.TOL_EQ))
    for tag in ('bl', 'mb'):
        st, vals = C.state(tag, M.NY, M.NX), []
        for k, i in enumerate(M.COLS):
            dz = (st['z'] - z0)[:, i - 1]
            vals.append(float(np.abs(dz + np.diff(C.channel_transport(tag, k)) * fac).max() / np.abs(dz).max()))
        rows.append((T('河床の変化 ', 'bed change ') + tag, vals, C.TOL_QB))
    rows.append((T('河床の変化 box', 'bed change box'), [C.box_error()[0]], C.TOL_QB))
    for y, (_, vals, tol) in enumerate(rows):
        for k, v in enumerate(vals):
            d.plot([v], [y], marker='o', ms=6, ls='none', mec='white', mew=0.7, color=COL[k] if len(vals) == 3 else F.TEXT)
        d.plot([tol, tol], [y - 0.36, y + 0.36], color=F.SERIES[7], lw=2.0)
    for k in range(3):
        d.plot([], [], marker='o', ms=6, ls='none', color=COL[k], label=T('水路 ', 'channel ') + 'ABC'[k])
    d.plot([], [], color=F.SERIES[7], lw=2.0, label=T('許容', 'limit'))
    d.set_xscale('log')
    d.set_xlim(1e-9, 1e-3)
    d.set_yticks(range(len(rows)), [r[0] for r in rows])
    d.invert_yaxis()
    d.set_xlabel(T('式との差(相対)', 'relative difference from the formula'))
    d.legend(loc='center right')
    d.set_title(T('(d) 判定の値と許容', '(d) Judged values and limits'))
    F.grid(d, 'x')
    F.save(fig, 'result.svg')


if __name__ == '__main__':
    setup()
    result()
