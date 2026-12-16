#!/usr/bin/env python3
"""test/bankspill の図: 1 セル幅の河道の脇と屈曲の正面にある河岸のくぼみへの、あふれ始め。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp・figs/result_items.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_bankspill.py)から描く。結果図は ./Run.sh の結果(result_*/probes・fluxes の
毎分の記録)を読み、検定(Check_bankspill.py)の関数 pocket で、あふれ始めの時刻と、その直前の水位・エネルギー水頭、
1 分の水深の増加、くぼみの水位 − エネルギー水頭 を求める(判定と同じ量)。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_bankspill import (NX, NY, DX, JC, IJ, IS, S0, RN, B, TER, H_LO, H_HI, T_SPIN, T_RAMP, T_HOLD, T_END,  # noqa: E402
                            PROBES, I_FLUX, BASE, CAPS, G, bed, is_channel, qn)
from Check_bankspill import (read, pocket, RISE, TOL_S, TOL_E, TOL_JUMP, TOL_OVER, TOL_DT_H)  # noqa: E402

CAPLAB = {2: '2', 3: '3', 4: T('4(既定の組み合わせ)', '4 (default set)')}


def xy(i, j):
    """セル (i, j) の中心(北が上。m)"""
    return (i - 0.5) * DX, (NY - j + 0.5) * DX


def ground(i, j):
    if is_channel(i, j):
        return bed(i)
    if (i, j) in ((IS, JC - 1), (IJ, JC)):
        return bed(i) + B
    return bed(i) + TER


def cellfill(ax, i, j, ys=1.0):
    if is_channel(i, j):
        return F.WATER
    if (i, j) in ((IS, JC - 1), (IJ, JC)):
        return F.GROUND
    return F.HIGH


def source_q(t):
    """上流端の湧き出しの流量 (m3/s)。t は分"""
    qa, qb = qn(H_LO), qn(H_HI)
    tt = (0.0, T_SPIN, T_SPIN + T_RAMP, T_SPIN + T_RAMP + T_HOLD, T_SPIN + 2 * T_RAMP + T_HOLD, T_END)
    qq = (qa, qa, qb, qb, qa, qa)
    return np.interp(t, tt, qq)


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[0.78, 1.0], width_ratios=[1.15, 0.9, 1.0], hspace=0.42, wspace=0.32)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[1, 2])

    # (a) 平面(全体。縦は 2 倍)
    ys = 2.0
    for j in range(1, NY + 1):
        for i in range(1, NX + 1):
            x0, y0 = (i - 1) * DX, (NY - j) * DX * ys
            F.rect(a, x0, y0, DX, DX * ys, cellfill(a, i, j), ec='white', lw=0.4)
    for (i, j), name in (((IS, JC - 1), T('くぼみ S', 'hollow S')), ((IJ, JC), T('くぼみ H', 'hollow H'))):
        x0, y0 = (i - 1) * DX, (NY - j) * DX * ys
        F.rect(a, x0, y0, DX, DX * ys, 'none', ec=F.TEXT, lw=1.2, zorder=4)
        F.label(a, x0 + DX / 2, y0 + DX * ys + 90, name, ha='center', va='bottom')
    for n, (i, j) in enumerate(PROBES):
        x, y = xy(i, j)
        F.probe(a, x, (y - DX / 2) * ys + DX * ys / 2)
    yl, yh = (NY - (JC + 2) + 0.0) * DX * ys, (NY - JC + 1.0) * DX * ys
    a.plot([(I_FLUX - 0.5) * DX] * 2, [yl, yh], color=F.TEXT, lw=1.6, zorder=6)
    F.label(a, (I_FLUX - 0.5) * DX, yl - 60, T('下流の測線(列 50)', 'downstream transect (column 50)'), ha='center', va='top')
    x1, y1 = xy(1, JC)
    F.arrow(a, (-700, (y1 - DX / 2) * ys + DX * ys / 2), (-20, (y1 - DX / 2) * ys + DX * ys / 2))
    F.label(a, -720, (y1 - DX / 2) * ys + DX * ys + 60, T('湧き出し', 'source'), ha='left', va='bottom')
    xe, ye = xy(NX, JC + 1)
    F.arrow(a, (NX * DX + 20, (ye - DX / 2) * ys + DX * ys / 2), (NX * DX + 700, (ye - DX / 2) * ys + DX * ys / 2))
    F.label(a, NX * DX + 720, (ye - DX / 2) * ys + DX * ys + 60, T('自由流出', 'free outflow'), ha='right', va='bottom')
    F.label(a, 4500, 7 * DX * ys - DX, T('台地(河床 + 25 m)', 'terrace (bed + 25 m)'), ha='center', va='center')
    F.label(a, (IJ - 0.5) * DX, 1.5 * DX * ys, T('屈曲: 列 31 で南東へ 1 行ずれる', 'bend: one row to the south-east at column 31'),
            ha='center', va='center')
    a.set_xlim(-800, NX * DX + 800)
    a.set_ylim(-60, NY * DX * ys + 60)
    a.set_yticks([])
    a.spines['left'].set_visible(False)
    a.set_xticks(np.arange(0, NX * DX + 1, 2000))
    a.set_xticklabels(['%d' % (v / 1000) for v in np.arange(0, NX * DX + 1, 2000)])
    a.set_xlabel(T('x (km)  ― 1 セル幅の河道、Δx = Δy = 200 m、河床勾配 0.0015(西が高い)、n = 0.03',
                   'x (km)  ― one-cell-wide channel, Δx = Δy = 200 m, bed slope 0.0015 (higher in the west), n = 0.03'))
    a.set_title(T('(a) 平面(60 × 8 セル。北が上。縦は 2 倍に引き伸ばしてある。点はプローブ)',
                  '(a) Plan (60 × 8 cells; north up; vertical scale stretched 2×; dots are probes)'))

    # (b) 屈曲の拡大(列 28〜34、行 2〜7)と、くぼみ H を通る辺
    i0, i1, j0, j1 = 28, 34, 2, 7
    for j in range(j0, j1 + 1):
        for i in range(i0, i1 + 1):
            x0, y0 = (i - 1) * DX, (NY - j) * DX
            F.rect(b, x0, y0, DX, DX, cellfill(b, i, j), ec='white', lw=0.8)
    xh, yh_ = xy(IJ, JC)
    F.rect(b, xh - DX / 2, yh_ - DX / 2, DX, DX, 'none', ec=F.TEXT, lw=1.2, zorder=4)
    chan = (((i0, JC), (IJ - 1, JC)), ((IJ - 1, JC), (IJ, JC + 1)), ((IJ, JC + 1), (i1, JC + 1)))
    short = (((IJ - 1, JC), (IJ, JC)), ((IJ, JC), (IJ, JC + 1)), ((IJ, JC), (IJ + 1, JC + 1)))
    for segs, col in ((chan, F.FLOW), (short, F.SERIES[1])):
        for p, q in segs:
            (xa, ya), (xb, yb) = xy(*p), xy(*q)
            b.annotate('', xy=(xb, yb), xytext=(xa, ya),
                       arrowprops=dict(arrowstyle='-|>', color=col, lw=2.0, shrinkA=7, shrinkB=7, mutation_scale=13), zorder=6)
    for n, (i, j) in enumerate(PROBES):
        if i0 <= i <= i1:
            x, y = xy(i, j)
            F.probe(b, x, y)
            dx_, dy_, ha = {3: (-25, 25, 'right'), 4: (25, 25, 'left'), 5: (-25, -25, 'right')}[n]
            F.label(b, x + dx_, y + dy_, str(n + 1), ha=ha, va='bottom' if dy_ > 0 else 'top')
    F.label(b, xh, yh_ + DX * 0.55, T('くぼみ H', 'hollow H'), ha='center', va='bottom')
    F.note(b, (i0 - 1) * DX + 30, (NY - j1) * DX + 30,
           T('青: 河道の流れ\n橙: くぼみ H を通る近道', 'blue: channel flow\norange: shortcut through hollow H'),
           ha='left', va='bottom', color=F.TEXT, linespacing=1.4)
    b.set_xlim((i0 - 1) * DX, i1 * DX)
    b.set_ylim((NY - j1) * DX, (NY - j0 + 1) * DX)
    b.set_aspect('equal')
    b.set_xticks(np.arange((i0 - 1) * DX, i1 * DX + 1, 400))
    b.set_xticklabels(['%.1f' % (v / 1000) for v in np.arange((i0 - 1) * DX, i1 * DX + 1, 400)])
    b.set_yticks([])
    b.spines['left'].set_visible(False)
    b.set_xlabel('x (km)')
    b.set_title(T('(b) 屈曲の拡大(数字はプローブ)', '(b) Close-up of the bend (numbers: probes)'))

    # (c) くぼみ S を通る横断(列 15。北が左。高さは河床から)
    rows = np.arange(1, NY + 1)
    yc = (rows - 0.5) * DX
    zb = np.array([ground(IS, j) - bed(IS) for j in rows])
    F.section(c, yc, zb, None, zmin=-1.0)
    for h, ls, lab in ((H_LO, (0, (4, 2)), T('等流 %.1f m(%.0f m³/s)', 'normal %.1f m (%.0f m³/s)') % (H_LO, qn(H_LO))),
                       (H_HI, '-', T('等流 %.1f m(%.0f m³/s)', 'normal %.1f m (%.0f m³/s)') % (H_HI, qn(H_HI)))):
        c.plot([(JC - 1) * DX, JC * DX], [h, h], color=F.WATER_LINE, lw=1.4, ls=ls)
        F.label(c, JC * DX + 30, h, lab, va='center')
    F.rect(c, (JC - 1) * DX, 0, DX, H_LO, F.WATER, zorder=1.5)
    F.dim(c, ((JC - 1) * DX - 40, 0.0), ((JC - 1) * DX - 40, B), T('河床 + %.1f m', 'bed + %.1f m') % B, offset=(-20, 0), ha='right')
    F.label(c, (JC - 1.5) * DX, B + 1.6, T('くぼみ S', 'hollow S'), ha='center', va='bottom')
    F.label(c, (JC + 2.0) * DX, 12.0, T('台地(河床 + 25 m)', 'terrace (bed + 25 m)'), ha='center', va='center')
    c.set_xlim(0, NY * DX)
    c.set_ylim(-1.0, 14.0)
    c.set_xlabel(T('北端からの距離 (m)', 'distance from the north edge (m)'))
    c.set_ylabel(T('河床からの高さ (m)', 'height above the bed (m)'))
    c.set_title(T('(c) くぼみ S の横断(列 15)', '(c) Cross-section at column 15'))

    # (d) 流量の上げ下げと等流水深
    t = np.linspace(0, T_END, 601)
    q = source_q(t)
    hn = (q * RN / (DX * np.sqrt(S0))) ** 0.6
    d.plot(t, hn, color=F.SERIES[0], lw=1.6, label=T('上流端の流量の等流水深', 'normal depth of the inflow'))
    d.axhline(B, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('くぼみの地盤 7.2 m', 'hollow ground 7.2 m'))
    d.axvspan(0, T_SPIN, color=F.WINDOW, lw=0, zorder=0)
    F.note(d, T_SPIN / 2, 5.0, T('助走', 'spin-up'), ha='center', va='bottom')
    for tt, qq in ((T_SPIN, qn(H_LO)), (T_SPIN + T_RAMP + T_HOLD / 2, qn(H_HI))):
        F.note(d, tt, (qq * RN / (DX * np.sqrt(S0))) ** 0.6 + 0.12, '%.0f m³/s' % qq, ha='center', va='bottom', color=F.TEXT)
    d.set_xlim(0, T_END)
    d.set_ylim(4.5, 8.6)
    d.set_xlabel(T('時刻 (分)', 'time (min)'))
    d.set_ylabel(T('河床からの高さ (m)', 'height above the bed (m)'))
    d.set_title(T('(d) 流量の上げ下げ', '(d) Rising and falling discharge'))
    d.legend(loc='lower center', fontsize=7.5)
    F.grid(d)
    F.save(fig, 'setup.webp')


def results():
    out = {}
    z_s, z_h = bed(IS) + B, bed(IJ) + B
    for pre, cap in CAPS:
        for n in BASE:
            name = pre + n
            d = os.path.join(HERE, 'result_' + name)
            s = pocket(d, 1, 3, z_s, IS - 1)
            h = pocket(d, 4, 5, z_h, IJ - 1)
            fl = read(d, 'fluxes', 1)
            q = np.array([r[2] for r in fl])
            tq = np.array([r[1] for r in fl])
            ch = read(d, 'probes', 4)
            eu = np.array([bed(IJ - 1) + r[3] + r[4] ** 2 / (2 * G) for r in ch]) - z_h   # 東向きの成分だけ
            out[name] = dict(cap=cap, s=s, h=h, q=q, tq=tq, eu=eu, z_h=z_h)
    return out


def result(res):
    fig, axs = F.figure(1, 3, width=12.2, height=4.8, sharey=True)
    for ax, (pre, cap) in zip(axs, CAPS):
        for n, (dt, lab) in enumerate((('wet_dt6', T('Δt = 6 s', 'Δt = 6 s')), ('wet_dt15', T('Δt = 1.5 s', 'Δt = 1.5 s')))):
            r = res[pre + dt]
            h = r['h']
            t = np.array(h['t'])
            ax.plot(t, np.array(h['hp']), color=F.SERIES[n], lw=1.6 if n == 0 else 1.2,
                    label=T('くぼみ H の水位(%s)', 'level in hollow H (%s)') % lab)
            k = h['open']
            ax.plot([t[k]], [h['hp'][k]], marker='o', ms=5, color=F.SERIES[n], mec='white', mew=0.8, zorder=5)
            if n == 1:
                ax.plot(t, np.array(h['eng']) - r['z_h'], color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
                        label=T('上流のエネルギー水頭 η + |V|²/2g(判定に使う)', 'upstream energy head η + |V|²/2g (judged)'))
                ax.plot(t, r['eu'], color=F.TEXT2, lw=0.9, ls=(0, (1, 1.5)),
                        label=T('参考: 東向きの成分の η + u²/2g', 'reference: η + u²/2g with the eastward component'))
                ax.plot(t, np.array(h['lev']) - r['z_h'], color=F.TEXT2, lw=1.0, ls='-', alpha=0.6,
                        label=T('上流の水位 η', 'upstream level η'))
        ax.axhline(0.0, color=F.GROUND_LINE, lw=0.8)
        ax.axvspan(T_SPIN + T_RAMP, T_SPIN + T_RAMP + T_HOLD, color=F.WINDOW, lw=0, zorder=0)
        F.note(ax, 198, 0.05, T('くぼみの地盤', 'hollow ground'), ha='right', va='bottom')
        ax.set_xlim(80, 200)
        ax.set_ylim(-1.6, 3.6)
        ax.set_xlabel(T('時刻 (分)', 'time (min)'))
        ax.set_title(T('(%s) f_dry_head_cap = %s', '(%s) f_dry_head_cap = %s') % ('abc'[CAPS.index((pre, cap))], CAPLAB[cap]))
        F.grid(ax)
    axs[0].set_ylabel(T('くぼみ H の地盤からの高さ (m)', 'height above the ground of hollow H (m)'))
    F.note(axs[2], 172, -1.45, T('黄色: 流量の保持', 'yellow: discharge held'), ha='center', va='bottom')
    hs, ls = axs[0].get_legend_handles_labels()
    fig.legend(hs, ls, loc='lower center', ncol=3, fontsize=8, bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    F.save(fig, 'result.webp')


def result_items(res):
    fig, axs = F.figure(2, 3, width=11.4, height=6.6)
    axs = axs.ravel()
    names = [pre + n for pre, _ in CAPS for n in BASE]
    xs = np.arange(len(names)) + np.repeat(np.arange(len(CAPS)), len(BASE)) * 1.0
    mk = {'wet': 'o', 'dry': 's'}

    def dots(ax, vals, judged=lambda cap: True):
        for x, name, v in zip(xs, names, vals):
            dt6 = name.endswith('dt6')
            col = F.SERIES[0] if dt6 else F.SERIES[1]
            cap = res[name]['cap']
            m = mk['wet' if 'wet' in name else 'dry']
            if judged(cap):
                ax.plot([x], [v], marker=m, ms=6, color=col, mec='white', mew=0.6, ls='none', zorder=5)
            else:
                ax.plot([x], [v], marker=m, ms=6, mfc='white', mec=col, mew=1.3, ls='none', zorder=5)
        centers = [xs[k * len(BASE):(k + 1) * len(BASE)].mean() for k in range(len(CAPS))]
        ax.set_xticks(centers)
        ax.set_xticklabels([str(cap) for _, cap in CAPS])
        ax.set_xlim(xs[0] - 0.8, xs[-1] + 0.8)
        for k in range(1, len(CAPS)):
            ax.axvline(xs[k * len(BASE)] - 1.0, color=F.GRID, lw=0.8)
        F.grid(ax, axis='y')

    strict = lambda cap: cap >= 3  # noqa: E731
    # (a) 判定 2: S のあふれ始めの水位
    a = axs[0]
    F.band(a, -TOL_S, TOL_S)
    dots(a, [res[n]['s']['d_open'] for n in names])
    a.axhline(0.0, color=F.THEORY, lw=0.8)
    a.set_ylim(-0.3, 0.3)
    a.set_ylabel(T('η − z_p (m)', 'η − z_p (m)'))
    a.set_title(T('(a) 判定 2: S のあふれ始めの隣の水位', '(a) Item 2: level next to S at onset'))
    # (b) 判定 6: H のあふれ始めの水位(時間刻みによる違い)
    b = axs[1]
    dots(b, [res[n]['h']['d_open'] for n in names], strict)
    for k, (pre, cap) in enumerate(CAPS):
        dd = max(abs(res[pre + 'wet_dt6']['h']['d_open'] - res[pre + 'wet_dt15']['h']['d_open']),
                 abs(res[pre + 'dry_dt6']['h']['d_open'] - res[pre + 'dry_dt15']['h']['d_open']))
        dt_ = max(abs(res[pre + 'wet_dt6']['h']['t_open'] - res[pre + 'wet_dt15']['h']['t_open']),
                  abs(res[pre + 'dry_dt6']['h']['t_open'] - res[pre + 'dry_dt15']['h']['t_open']))
        F.note(b, xs[k * len(BASE):(k + 1) * len(BASE)].mean(), 0.06, T('差 %.3f m\n%.0f 分', 'diff. %.3f m\n%.0f min') % (dd, dt_),
               ha='center', va='bottom', color=F.TEXT, fontsize=7.5)
    b.axhline(0.0, color=F.THEORY, lw=0.8)
    b.set_ylim(-0.95, 0.25)
    b.set_ylabel(T('η − z_p (m)', 'η − z_p (m)'))
    b.set_title(T('(b) 判定 6: H のあふれ始めの上流の水位', '(b) Item 6: upstream level at onset at H'))
    F.note(b, xs[0] - 0.6, -0.92, T('許容: Δt 6 s と 1.5 s の差 < %.2f m・1 分以内' % TOL_DT_H,
                                     'allowed: Δt 6 s vs 1.5 s differ < %.2f m, ≤ 1 min' % TOL_DT_H), va='bottom')
    # (c) 判定 4: H のあふれ始めの上流のエネルギー水頭
    c = axs[2]
    F.band(c, -TOL_E, 2.0)
    dots(c, [res[n]['h']['e_open'] for n in names])
    c.axhline(0.0, color=F.THEORY, lw=0.8)
    c.set_ylim(-0.3, 1.6)
    c.set_ylabel(T('η + |V|²/2g − z_p (m)', 'η + |V|²/2g − z_p (m)'))
    c.set_title(T('(c) 判定 4: H のあふれ始めのエネルギー水頭', '(c) Item 4: energy head at onset at H'))
    # (d) 判定 7: 1 分の水深の増加
    d = axs[3]
    F.band(d, 0.0, TOL_JUMP)
    dots(d, [res[n]['h']['jump'] for n in names], strict)
    d.set_ylim(0.0, 1.0)
    d.set_ylabel(T('1 分の水深の増加の最大 (m)', 'largest rise of depth in 1 min (m)'))
    d.set_title(T('(d) 判定 7: H へ一度に入る水', '(d) Item 7: water entering H at once'))
    d.set_xlabel('f_dry_head_cap')
    # (e) 判定 8: くぼみの水位 − 上流のエネルギー水頭
    e = axs[4]
    F.band(e, -1.0, TOL_OVER)
    dots(e, [res[n]['h']['over'] for n in names], strict)
    e.axhline(0.0, color=F.THEORY, lw=0.8)
    e.set_ylim(-0.8, 0.4)
    e.set_ylabel(T('くぼみの水位 − エネルギー水頭 (m)', 'hollow level − energy head (m)'))
    e.set_title(T('(e) 判定 8: H の水位の上限', '(e) Item 8: upper bound of the level in H'))
    e.set_xlabel('f_dry_head_cap')
    # (f) 記録: 下流の流量の 1 分の変化の乱れ
    f = axs[5]
    rough = []
    for n in names:
        q, tq = res[n]['q'], res[n]['tq']
        rough.append(max(abs(q[m + 1] - 2 * q[m] + q[m - 1]) for m in range(1, len(q) - 1) if tq[m] > T_SPIN + 5))
    dots(f, rough, lambda cap: False)
    f.set_ylim(0, 280)
    f.set_ylabel(T('|Δ²Q| の最大 (m³/s)', 'largest |Δ²Q| (m³/s)'))
    f.set_title(T('(f) 記録: 下流の流量の 1 分の乱れ', '(f) Recorded: roughness of downstream Q'))
    f.set_xlabel('f_dry_head_cap')
    # 凡例(記号の意味)
    hs = [F.plt.Line2D([], [], marker='o', ms=6, color=F.SERIES[0], ls='none'),
          F.plt.Line2D([], [], marker='o', ms=6, color=F.SERIES[1], ls='none'),
          F.plt.Line2D([], [], marker='o', ms=6, color=F.TEXT2, ls='none'),
          F.plt.Line2D([], [], marker='s', ms=6, color=F.TEXT2, ls='none'),
          F.plt.Line2D([], [], marker='o', ms=6, mfc='white', mec=F.TEXT2, mew=1.3, ls='none')]
    fig.legend(hs, [T('Δt = 6 s', 'Δt = 6 s'), T('Δt = 1.5 s', 'Δt = 1.5 s'), T('濡れたくぼみ', 'wet hollow'),
                    T('乾いたくぼみ', 'dry hollow'), T('白抜き: 記録(判定しない)', 'open marker: recorded, not judged')],
               loc='lower center', ncol=5, fontsize=8, bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    F.save(fig, 'result_items.webp')


if __name__ == '__main__':
    setup()
    res = results()
    result(res)
    result_items(res)
