#!/usr/bin/env python3
"""test/secsusp の図: 浮遊砂の二次流の輸送(susp_secflow)・二次流の飽和(sec_sat)・体積濃度の上限(susp_cmax)。

  python3 Fig.py        → figs/setup.svg(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)と理論の式から描く。結果図は ./Run.sh の結果(result_<構成>/ の
bil と save_<構成>/state.dat)を読み、検定(Check_secsusp.py)と同じ関数で集計する。
地図は北を上に描く(行 j は北から南の順なので、配列の 1 行目を上にする)。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_init as mi  # noqa: E402

os.chdir(HERE)                     # Check_secsusp は result_*/・save_*/ をカレントから読む
import Check_secsusp as C  # noqa: E402

L = mi.NX * mi.DX                  # 領域の一辺 (m)
A_ON, A_CK = 5.3, 1.33             # 300 s の R = 15 m の a = w_f/(c_k κ u*)(結果の節の値。図の説明用)
# Blanckaert・de Vriend(2010)の図 2b の曲線 2(河床のせん断の向きの補正 α_τ∞/α_τ0)を読み取った (β, f)。
# 独自の読み取り(β = 1.6 は図の番号と重なるので前後の対数の補間)。本体の f(β) の当てはめの元(developer.md §183)
BDV_FIG2B = ((0.0, 1.0), (0.2, 0.995), (0.3, 0.988), (0.35, 0.974), (0.4, 0.957), (0.45, 0.945), (0.5, 0.924),
             (0.55, 0.896), (0.6, 0.863), (0.65, 0.828), (0.7, 0.790), (0.75, 0.752), (0.8, 0.713), (0.85, 0.666),
             (0.9, 0.619), (0.95, 0.574), (1.0, 0.534), (1.1, 0.455), (1.2, 0.395), (1.3, 0.338), (1.4, 0.293),
             (1.5, 0.255), (1.6, 0.225), (1.7, 0.198), (1.8, 0.176), (1.9, 0.159), (2.0, 0.142), (2.1, 0.130),
             (2.2, 0.116), (2.3, 0.110), (2.4, 0.101), (2.5, 0.093))


def profile_c(a, zeta):
    """平衡の濃度分布 c(ζ)/C = a e^(−aζ)/(1 − e^(−a))(水深平均が 1)"""
    return a * np.exp(-a * zeta) / (-np.expm1(-a))


def ring_mean(tag, arr):
    """場 arr の、半径 0.5 m ごとの輪の平均(中心の半径, 平均)"""
    edges = np.arange(mi.RIN, mi.ROUT + 1e-9, mi.DX)
    rc, am = [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = C.MASK & (C.R >= lo) & (C.R < hi)
        rc.append(0.5 * (lo + hi))
        am.append(arr[sel].mean())
    return np.array(rc), np.array(am)


def setup():
    fig = F.plt.figure(figsize=(11.0, 8.0))
    gs = fig.add_gridspec(3, 3, width_ratios=[1.25, 0.5, 0.78], height_ratios=[1.0, 1.0, 1.0],
                          hspace=0.62, wspace=0.42)
    a = fig.add_subplot(gs[:, 0])
    b = fig.add_subplot(gs[0, 1:])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[1, 2])
    e = fig.add_subplot(gs[2, 1:])
    from matplotlib.patches import Wedge, Circle

    # (a) 平面(北が上。中心は (XC, L − YC) = 領域の中心)
    xc, yc = mi.XC, L - mi.YC
    a.add_patch(Wedge((xc, yc), mi.ROUT, 0, 360, width=mi.ROUT - mi.RIN, fc=F.WATER, ec='none', zorder=1))
    for rr in (mi.RIN, mi.ROUT):
        a.add_patch(Circle((xc, yc), rr, fc='none', ec=F.WALL, lw=1.6, zorder=3))
    for rb in C.RB_JUDGE:
        a.add_patch(Circle((xc, yc), rb, fc='none', ec=F.TEXT, lw=0.8, ls=(0, (4, 3)), zorder=3))
    # 流れの向き(北を上に描いて時計回り。on・off・ck)
    for ang in np.radians([90, -30, -150]):
        r0 = mi.RMID + 1.6
        p0 = (xc + r0 * math.cos(ang), yc + r0 * math.sin(ang))
        t = np.array([math.sin(ang), -math.cos(ang)])        # 時計回りの接線
        F.arrow(a, p0, (p0[0] + 3.2 * t[0], p0[1] + 3.2 * t[1]), color=F.FLOW)
    # 河床近くの二次流(中心へ)
    for ang in np.radians([45, 165, 285]):
        p0 = (xc + (mi.RMID + 0.6) * math.cos(ang), yc + (mi.RMID + 0.6) * math.sin(ang))
        p1 = (xc + (mi.RMID - 2.4) * math.cos(ang), yc + (mi.RMID - 2.4) * math.sin(ang))
        F.arrow(a, p0, p1, color=F.SERIES[1], lw=1.3)
    F.label(a, xc, yc + mi.ROUT + 0.4, T('流れ U₀ = 0.5 m/s(時計回り)', 'flow U₀ = 0.5 m/s (clockwise)'),
            ha='center', va='bottom')
    ang = math.radians(45)
    F.label(a, xc + (mi.RMID - 3.2) * math.cos(ang) - 0.3, yc + (mi.RMID - 3.2) * math.sin(ang) - 0.3,
            T('河床近くの\n二次流(中心へ)', 'near-bed\nsecondary flow\n(inward)'), ha='right', va='top')
    F.dim(a, (xc, yc), (xc - mi.RIN, yc), 'R = %.0f m' % mi.RIN, offset=(0.0, 1.1))
    ang = math.radians(-120)
    F.dim(a, (xc, yc), (xc + mi.ROUT * math.cos(ang), yc + mi.ROUT * math.sin(ang)), 'R = %.0f m' % mi.ROUT,
          offset=(-1.6, 0.0))
    F.label(a, xc + 6.6, yc - 2.6, T('判定の円\nR_b = 14・14.5・15 m', 'judged circles\nR_b = 14, 14.5, 15 m'),
            ha='center', va='center')
    a.annotate('', xy=(xc + 14.0 * math.cos(math.radians(-25)), yc + 14.0 * math.sin(math.radians(-25))),
               xytext=(xc + 7.5, yc - 3.6), arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.7))
    F.note(a, 0.0, -0.3, T('円環の外は領域マスクの外(壁)\n平らな河床 z = 0、Δx = 0.5 m',
                           'outside the ring: outside the domain mask (wall)\nflat bed z = 0, Δx = 0.5 m'),
           ha='left', va='top')
    a.plot([xc], [yc], marker='+', color=F.TEXT2, ms=7)
    a.set_xlim(0, L)
    a.set_ylim(-4.0, L + 2.2)
    a.set_aspect('equal')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面(北が上。ccw は逆回り)', '(a) Plan (north up; ccw turns the other way)'))

    # (b) 半径方向の断面(縦は誇張)と二次流の模式
    rr = np.linspace(mi.RIN, mi.ROUT, 61)
    eta = mi.H0 + mi.U0 ** 2 / mi.G * np.log(rr / mi.RMID)
    b.fill_between(rr, 0.0, eta, color=F.WATER, lw=0)
    b.plot(rr, eta, color=F.WATER_LINE, lw=1.2)
    b.fill_between([mi.RIN, mi.ROUT], -0.12, 0.0, color=F.GROUND, lw=0)
    b.plot([mi.RIN, mi.ROUT], [0.0, 0.0], color=F.GROUND_LINE, lw=0.9)
    for x0 in (mi.RIN, mi.ROUT):
        b.plot([x0, x0], [-0.12, 1.2], color=F.WALL, lw=2.0)
    for x0 in (13.6, 16.4):
        F.arrow(b, (x0 + 1.0, 0.22), (x0 - 1.0, 0.22), color=F.SERIES[1], lw=1.3)
        F.arrow(b, (x0 - 1.0, 0.80), (x0 + 1.0, 0.80), color=F.SERIES[1], lw=1.3)
    F.label(b, 15.0, 0.22, T('河床近く: 中心へ', 'near the bed: inward'), ha='center', va='center')
    F.label(b, 15.0, 0.80, T('水面近く: 外へ', 'near the surface: outward'), ha='center', va='center')
    F.note(b, 17.9, 1.035, T('水面は遠心力と釣り合って外側が %.0f mm 高い'
                             % (1000 * mi.U0 ** 2 / mi.G * math.log(mi.ROUT / mi.RIN)),
                             'the surface balances the centrifugal force: %.0f mm higher outside'
                             % (1000 * mi.U0 ** 2 / mi.G * math.log(mi.ROUT / mi.RIN))), ha='right', va='bottom')
    b.set_xlim(mi.RIN - 0.3, mi.ROUT + 0.3)
    b.set_ylim(-0.12, 1.2)
    b.set_xlabel(T('中心からの距離 R (m)', 'distance from the centre R (m)'))
    b.set_ylabel(T('河床からの高さ (m)', 'height above the bed (m)'))
    b.set_title(T('(b) 半径方向の断面(水深 h₀ = 1 m。二次流は模式)',
                  '(b) Radial section (depth h₀ = 1 m; the secondary flow is schematic)'))

    # (c) 二次流の鉛直分布(独自の簡略化: 直線)
    zeta = np.linspace(0.0, 1.0, 101)
    c.axvline(0.0, color=F.TEXT2, lw=0.6)
    c.plot(1 - 2 * zeta, zeta, color=F.SERIES[1], lw=1.6)
    F.note(c, -1.0, 0.04, T('河床で r U\n(中心へ)', 'r U at the bed\n(inward)'), ha='left', va='bottom')
    F.note(c, 0.1, 0.96, T('水深平均 0', 'depth mean 0'), ha='left', va='top')
    c.set_xlim(-1.1, 1.1)
    c.set_ylim(0.0, 1.0)
    c.set_xlabel(T('u_s / (r U)  中心へが正', 'u_s / (r U), inward positive'))
    c.set_ylabel(T('河床からの高さ ζ = z/h', 'height above the bed ζ = z/h'))
    c.set_title(T('(c) 二次流の分布', '(c) Secondary flow'))
    F.grid(c)

    # (d) 平衡の濃度分布と α_s
    for k, (aa, name) in enumerate(((A_ON, 'on'), (A_CK, 'ck'))):
        d.plot(profile_c(aa, zeta), zeta, color=F.SERIES[k], lw=1.6,
               label='%s: a = %.2g, α_s = %.2f' % (name, aa, C.alpha_s(np.array([aa]))[0]))
    d.axvline(1.0, color=F.TEXT2, lw=0.6, ls=(0, (4, 3)))

    d.set_xlim(0.0, 6.0)
    d.set_ylim(0.0, 1.0)
    d.set_xlabel(T('c(ζ) / C(破線: 水深平均 C = h_s/h)', 'c(ζ) / C (dashed: depth mean C = h_s/h)'))
    d.set_title(T('(d) 浮遊砂の濃度分布', '(d) Suspended concentration'))
    d.legend(loc='upper right', title=T('c_k: on 0.2、ck 0.8', 'c_k: on 0.2, ck 0.8'), title_fontsize=8)
    F.grid(d)

    # (e) 急な湾曲での二次流の飽和の補正 f(β)(sat)
    bb = np.linspace(0.0, 2.6, 261)
    cf = mi.G * mi.N_MANNING ** 2 / mi.H0 ** (1.0 / 3.0)
    blo = cf ** (-0.275) * math.sqrt(mi.H0 / max(C.RB_JUDGE))      # α_U = 0 のときの判定の円の β
    bhi = cf ** (-0.275) * math.sqrt(mi.H0 / min(C.RB_JUDGE))
    e.axvspan(blo, bhi, color=F.WINDOW, lw=0, zorder=0)
    F.note(e, blo - 0.03, 0.02, T('この検定の β(α_U = 0)', 'β in this test (α_U = 0)'), ha='right', va='bottom')
    e.plot([x for x, _ in BDV_FIG2B], [y for _, y in BDV_FIG2B], ls='none', marker='o', ms=4, mfc='white',
           mec=F.THEORY, mew=1.0, label=T('B・dV 2010 の図 2b の曲線 2(読み取り)', 'B&dV 2010, Fig. 2b, curve 2 (read off)'))
    e.plot(bb, (1 + (bb / mi.BSAT) ** mi.MSAT) ** (-2.0 / mi.MSAT), color=F.SERIES[0], lw=1.6,
           label=T('当てはめ f(β)(独自)', 'fit f(β) (own)'))
    big = bb > 1.0
    e.plot(bb[big], (mi.BSAT / bb[big]) ** 2, color=F.SERIES[0], lw=0.9, ls=(0, (4, 3)),
           label=T('大きい β: (β_s/β)²', 'large β: (β_s/β)²'))
    F.note(e, 2.55, 0.30, 'f(β) = [1 + (β/β_s)^m]^(−2/m)\nβ_s = %.3f, m = %.1f' % (mi.BSAT, mi.MSAT),
           ha='right', va='bottom')
    e.set_xlim(0.0, 2.6)
    e.set_ylim(0.0, 1.05)
    e.set_xlabel(T('曲げの指標 β = C_f^(−0.275) (h/R)^(1/2) (α_U + 1)^(1/4)',
                   'bend parameter β = C_f^(−0.275) (h/R)^(1/2) (α_U + 1)^(1/4)'))
    e.set_ylabel(T('r に掛ける f(β)', 'factor f(β) on r'))
    e.set_title(T('(e) 急な湾曲での二次流の飽和の補正(sat)', '(e) Saturation of the secondary flow in sharp bends (sat)'))
    e.legend(loc='upper right')
    F.grid(e)
    F.save(fig, 'setup.svg')


def result():
    fig = F.plt.figure(figsize=(11.4, 10.4))
    gs = fig.add_gridspec(4, 3, width_ratios=[1.0, 1.0, 1.05], height_ratios=[1.0, 0.05, 1.0, 0.9],
                          hspace=0.62, wspace=0.28)
    axm = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])]
    cax = fig.add_subplot(gs[1, 0:2])
    ap = fig.add_subplot(gs[0, 2])
    af = fig.add_subplot(gs[2, 0:2])
    at = fig.add_subplot(gs[2, 2])
    ac = fig.add_subplot(gs[3, 0:2])
    az = fig.add_subplot(gs[3, 2])
    norm = F.matplotlib.colors.LogNorm(vmin=1e-5, vmax=2e-3)
    im = None
    for ax, tag, name in ((axm[0], 'on', T('(a) 二次流の輸送あり(on。300 s)', '(a) With the term (on, 300 s)')),
                          (axm[1], 'off', T('(b) なし(off。300 s)', '(b) Without (off, 300 s)'))):
        h = C.read_bil(tag, 'H', C.K2)
        conc = np.where(C.MASK, C.read_bil(tag, 'Hs', C.K2) / np.where(C.MASK, h, 1.0), np.nan)
        ax.imshow(np.ones_like(conc), cmap=F.matplotlib.colors.ListedColormap([F.HIGH]),
                  extent=[0, L, 0, L], origin='upper')
        im = ax.imshow(conc, cmap='viridis', norm=norm, extent=[0, L, 0, L], origin='upper',
                       interpolation='nearest')
        ax.set_aspect('equal')
        ax.set_xlabel('x (m)')
        ax.set_title(name)
    axm[0].set_ylabel('y (m)')
    axm[1].set_yticklabels([])
    cb = fig.colorbar(im, cax=cax, extend='both', orientation='horizontal')
    cb.set_label(T('浮遊砂の水深平均の濃度 C = h_s/h(体積比)', 'depth-mean suspended concentration C = h_s/h '
                   '(volume fraction)'))
    cb.outline.set_visible(False)

    # (c) 半径方向の分布(0.5 m の輪の平均)
    names = {'on': T('on(c_k = 0.2)', 'on (c_k = 0.2)'), 'ck': T('ck(c_k = 0.8)', 'ck (c_k = 0.8)'),
             'off': T('off(対照)', 'off (control)'), 'sat': T('sat(飽和 f(β))', 'sat (saturation f(β))'),
             'cap': T('cap(上限 %g)' % mi.CMAX, 'cap (cap %g)' % mi.CMAX)}
    color = {'on': F.SERIES[0], 'ck': F.SERIES[1], 'off': F.SERIES[2], 'sat': F.SERIES[3], 'cap': F.SERIES[4]}
    for tag in ('on', 'ck', 'off', 'sat'):
        rc, cm = C.ring_profile(tag)
        ap.plot(rc, cm, color=color[tag], lw=1.6, marker='o', ms=4, mec='white', label=names[tag])
    ap.set_yscale('log')
    ap.set_xlim(mi.RIN, mi.ROUT)
    ap.set_xlabel(T('中心からの距離 R (m)', 'distance from the centre R (m)'))
    ap.set_ylabel(T('輪の平均の C', 'ring-mean C'))
    ap.set_title(T('(c) 半径方向の分布(300 s)', '(c) Radial profile (300 s)'))
    ap.legend(loc='upper right')
    F.grid(ap)

    # (d) 内向きの流束の比 I_num/I_th
    F.band(af, 1 - C.TOL_FLUX, 1 + C.TOL_FLUX, label=T('許容 ±%.0f %%(sat は ±%.0f %%)' % (100 * C.TOL_FLUX, 100 * C.TOL_FLUX_SAT),
                                                         'tolerance ±%.0f %% (sat ±%.0f %%)'
                                                         % (100 * C.TOL_FLUX, 100 * C.TOL_FLUX_SAT)))
    af.axhline(1.0, color=F.THEORY, lw=0.8)
    for tag in ('on', 'ck', 'sat'):
        rows = C.flux_table(tag)
        rb = np.array([r[0] for r in rows])
        ratio = np.array([r[1] / r[2] for r in rows])
        af.plot(rb, ratio, color=color[tag], lw=1.4, marker='o', ms=5, mec='white', label=names[tag])
        sel = np.isin(rb, C.RB_JUDGE)
        af.plot(rb[sel], ratio[sel], ls='none', marker='o', ms=8, mfc='none', mec=F.TEXT, mew=1.0)
    rows_off = dict((r[0], r[1]) for r in C.flux_table('off'))
    rows_on = dict((r[0], r[2]) for r in C.flux_table('on'))
    rb = np.array(C.RB_ALL)
    af.plot(rb, [rows_off[x] / rows_on[x] for x in C.RB_ALL], color=color['off'], lw=1.4, marker='o', ms=5,
            mec='white', label=T('off: I_num / I_th(on)(判定 |…| < %.2f)' % C.TOL_OFF,
                                 'off: I_num / I_th(on) (criterion |…| < %.2f)' % C.TOL_OFF))
    af.axvspan(min(C.RB_JUDGE) - 0.1, max(C.RB_JUDGE) + 0.1, color=F.WINDOW, lw=0, zorder=0)
    F.note(af, 14.5, 0.86, T('判定する円(黒丸)', 'judged circles (black rings)'), ha='center', va='top')
    af.set_xlim(12.8, 17.2)
    af.set_ylim(-0.2, 1.2)
    af.set_xlabel(T('円の半径 R_b (m)', 'circle radius R_b (m)'))
    af.set_ylabel('I_num / I_th')
    af.set_title(T('(d) 0〜300 s に円を内向きに横切った量(計算 / 理論)',
                   '(d) Amount carried inward across the circle in 0–300 s (model / theory)'))
    af.legend(loc='center right', bbox_to_anchor=(1.0, 0.36))
    F.grid(af)

    # (e) 流速と α_s の時間変化(R = 15 m の輪)
    ts, vs, al_on, al_ck = [], [], [], []
    for k in range(0, C.K2 + 1):
        q, al, _ = C.theory_flux('on', k, 15.0)
        h = C.read_bil('on', 'H', k)
        v = np.hypot(C.read_bil('on', 'u', k), C.read_bil('on', 'v', k))
        sel = C.MASK & (np.abs(C.R - 15.0) < mi.DX / 2)
        ts.append(k * C.DTF)
        vs.append(v[sel].mean())
        al_on.append(al.mean())
        al_ck.append(C.theory_flux('ck', k, 15.0)[1].mean())
    tt = np.linspace(0.0, C.K2 * C.DTF, 61)
    kf = mi.G * mi.N_MANNING ** 2 / mi.H0 ** (4.0 / 3.0)
    at.plot(tt, mi.U0 / (1 + mi.U0 * kf * tt), color=F.THEORY, lw=1.0, ls=(0, (4, 3)),
            label=T('V: 底面摩擦だけの減衰', 'V: bottom friction alone'))
    at.plot(ts, vs, color=F.THEORY, lw=1.6, label=T('流速 V (m/s)', 'speed V (m/s)'))
    at.plot(ts, al_on, color=F.SERIES[0], lw=1.4, label='α_s (on)')
    at.plot(ts, al_ck, color=F.SERIES[1], lw=1.4, label='α_s (ck)')
    at.set_xlim(0, C.K2 * C.DTF)
    at.set_ylim(0.0, 0.8)
    at.set_xlabel(T('時刻 (s)', 'time (s)'))
    at.set_title(T('(e) R = 15 m の流速と α_s', '(e) Speed and α_s at R = 15 m'))
    at.legend(loc='upper right')
    F.grid(at)

    # (f) 体積濃度の最大の時間変化(cap の上限)
    ks = np.arange(C.K1, C.K2 + 1)
    ac.axhline(mi.CMAX, color=F.THEORY, lw=0.9, ls=(0, (4, 3)))
    F.note(ac, 3.0, mi.CMAX * 1.03, T('上限 susp_cmax = %g' % mi.CMAX, 'cap susp_cmax = %g' % mi.CMAX),
           ha='left', va='bottom')
    for tag in ('on', 'sat', 'cap'):
        ac.plot(ks * C.DTF, [C.max_fraction(tag, k) for k in ks], color=color[tag], lw=1.6, label=names[tag])
    ac.set_xlim(0, C.K2 * C.DTF)
    ac.set_ylim(0.0, 0.0046)
    ac.set_xlabel(T('時刻 (s)', 'time (s)'))
    ac.set_ylabel(T('体積濃度 h_s/(h + h_s) の最大', 'maximum volume fraction h_s/(h + h_s)'))
    ac.set_title(T('(f) 浮遊砂の体積濃度の最大(内壁の前のセル)', '(f) Maximum suspended volume fraction (cells at the inner wall)'))
    ac.legend(loc='upper right')
    F.grid(ac)

    # (g) 300 s 後の河床変化の半径方向の分布(0.5 m の輪の平均)
    az.axhline(0.0, color=F.TEXT2, lw=0.6)
    for tag in ('on', 'off', 'sat', 'cap'):
        rc, dz = ring_mean(tag, C.read_bil(tag, 'Z', C.K2) - C.read_bil(tag, 'Z', C.K1))
        az.plot(rc, 1000 * dz, color=color[tag], lw=1.5, marker='o', ms=4, label=names[tag])
    az.set_xlim(mi.RIN, mi.ROUT)
    az.set_xlabel(T('中心からの距離 R (m)', 'distance from the centre R (m)'))
    az.set_ylabel(T('輪の平均の河床変化 (mm)', 'ring-mean bed change (mm)'))
    az.set_title(T('(g) 300 s 後の河床変化', '(g) Bed change at 300 s'))
    az.legend(loc='upper right')
    F.grid(az)
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
