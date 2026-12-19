#!/usr/bin/env python3
"""test/secsusp の図: 浮遊砂の二次流の輸送(susp_secflow)。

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


def profile_c(a, zeta):
    """平衡の濃度分布 c(ζ)/C = a e^(−aζ)/(1 − e^(−a))(水深平均が 1)"""
    return a * np.exp(-a * zeta) / (-np.expm1(-a))


def setup():
    fig = F.plt.figure(figsize=(11.0, 5.4))
    gs = fig.add_gridspec(2, 3, width_ratios=[1.25, 0.5, 0.78], height_ratios=[1.0, 1.0],
                          hspace=0.55, wspace=0.42)
    a = fig.add_subplot(gs[:, 0])
    b = fig.add_subplot(gs[0, 1:])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[1, 2])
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
    F.save(fig, 'setup.svg')


def result():
    fig = F.plt.figure(figsize=(11.4, 7.6))
    gs = fig.add_gridspec(3, 3, width_ratios=[1.0, 1.0, 1.05], height_ratios=[1.0, 0.05, 1.0],
                          hspace=0.62, wspace=0.28)
    axm = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])]
    cax = fig.add_subplot(gs[1, 0:2])
    ap = fig.add_subplot(gs[0, 2])
    af = fig.add_subplot(gs[2, 0:2])
    at = fig.add_subplot(gs[2, 2])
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
             'off': T('off(対照)', 'off (control)')}
    for k, tag in enumerate(('on', 'ck', 'off')):
        rc, cm = C.ring_profile(tag)
        ap.plot(rc, cm, color=F.SERIES[k], lw=1.6, marker='o', ms=4, mec='white', label=names[tag])
    ap.set_yscale('log')
    ap.set_xlim(mi.RIN, mi.ROUT)
    ap.set_xlabel(T('中心からの距離 R (m)', 'distance from the centre R (m)'))
    ap.set_ylabel(T('輪の平均の C', 'ring-mean C'))
    ap.set_title(T('(c) 半径方向の分布(300 s)', '(c) Radial profile (300 s)'))
    ap.legend(loc='upper right')
    F.grid(ap)

    # (d) 内向きの流束の比 I_num/I_th
    F.band(af, 1 - C.TOL_FLUX, 1 + C.TOL_FLUX, label=T('許容 ±%.0f %%' % (100 * C.TOL_FLUX),
                                                         'tolerance ±%.0f %%' % (100 * C.TOL_FLUX)))
    af.axhline(1.0, color=F.THEORY, lw=0.8)
    for k, tag in enumerate(('on', 'ck')):
        rows = C.flux_table(tag)
        rb = np.array([r[0] for r in rows])
        ratio = np.array([r[1] / r[2] for r in rows])
        af.plot(rb, ratio, color=F.SERIES[k], lw=1.4, marker='o', ms=5, mec='white', label=names[tag])
        sel = np.isin(rb, C.RB_JUDGE)
        af.plot(rb[sel], ratio[sel], ls='none', marker='o', ms=8, mfc='none', mec=F.TEXT, mew=1.0)
    rows_off = dict((r[0], r[1]) for r in C.flux_table('off'))
    rows_on = dict((r[0], r[2]) for r in C.flux_table('on'))
    rb = np.array(C.RB_ALL)
    af.plot(rb, [rows_off[x] / rows_on[x] for x in C.RB_ALL], color=F.SERIES[2], lw=1.4, marker='o', ms=5,
            mec='white', label=T('off: I_num / I_th(on)(判定 |…| < %.2f)' % C.TOL_OFF,
                                 'off: I_num / I_th(on) (criterion |…| < %.2f)' % C.TOL_OFF))
    af.axvspan(min(C.RB_JUDGE) - 0.1, max(C.RB_JUDGE) + 0.1, color=F.WINDOW, lw=0, zorder=0)
    F.note(af, 14.5, 0.86, T('判定する円(黒丸)', 'judged circles (black rings)'), ha='center', va='top')
    af.set_xlim(12.8, 17.2)
    af.set_ylim(-0.2, 1.12)
    af.set_xlabel(T('円の半径 R_b (m)', 'circle radius R_b (m)'))
    af.set_ylabel('I_num / I_th')
    af.set_title(T('(d) 0〜300 s に円を内向きに横切った量(計算 / 理論)',
                   '(d) Amount carried inward across the circle in 0–300 s (model / theory)'))
    af.legend(loc='center right', bbox_to_anchor=(1.0, 0.36))
    F.grid(af)

    # (e) 流速と α_s の時間変化(R = 15 m の輪)
    ts, vs, al_on, al_ck = [], [], [], []
    for k in range(0, C.K2 + 1):
        q, al = C.theory_flux('on', k, 15.0)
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
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
