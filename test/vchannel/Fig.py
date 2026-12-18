#!/usr/bin/env python3
"""test/vchannel の図: 一様な V 字水路の流れ(流れの向き 0°・22.5°・45°)と、横断方向の流速分布の厳密解。

  python3 Fig.py        → figs/setup.webp(配置)・figs/vchannel.webp(20 秒後の流速の横断分布)・
                          figs/result.webp(判定の値と許容の幅)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は make_init.py の定数と式(zc・depth0・CONFIGS。ファイルは書かない)から描く。結果図は ./Run.sh の結果
(result_<構成>_<向き>/)を読み、厳密解と判定の値は Check_vchannel.py の関数(u_exact・collect)で計算する。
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

import make_init as M  # noqa: E402
import Check_vchannel as C  # noqa: E402

N, DX = M.N, M.DX
MARKS = ('o', 's', '^')


def setup():
    fig = F.plt.figure(figsize=(11.0, 8.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1.0], width_ratios=[1.0, 1.0], hspace=0.38, wspace=0.25)
    ax = fig.add_subplot(gs[0, 0])
    bx = fig.add_subplot(gs[0, 1])
    cx = fig.add_subplot(gs[1, 0])
    dx = fig.add_subplot(gs[1, 1])

    # (a) 平面: 3 つの向きの、動き出す雪(水)の区間と、流量を取る区間
    half = M.LDOM / 2
    F.rect(ax, -half, -half, M.LDOM, M.LDOM, '#f7f6f2', ec=F.WALL, lw=1.2, zorder=0)
    from matplotlib.patches import Polygon
    for k, (name, theta) in enumerate(M.THETAS):
        c, si = math.cos(math.radians(theta)), math.sin(math.radians(theta))

        def xy(s, n):
            return s * c - n * si, s * si + n * c       # make_init.sn の逆

        wid = math.sqrt((M.A + M.D / M.WALL) ** 2 - M.A ** 2)      # 厚さが 0 になる |n|
        body = [xy(M.S0, -wid), xy(M.S0 + M.LS, -wid), xy(M.S0 + M.LS, wid), xy(M.S0, wid)]
        ax.add_patch(Polygon(body, closed=True, fc=F.SERIES[k], ec='none', alpha=0.55, zorder=2,
                             label='%g°(%s)' % (theta, name) if not F.EN else '%g° (%s)' % (theta, name)))
        for (s1, s2), hatch in ((C.WIN, '////'), (C.WIN_FR, '....')):
            win = [xy(s1, -60), xy(s2, -60), xy(s2, 60), xy(s1, 60)]
            ax.add_patch(Polygon(win, closed=True, fill=False, ec=F.SERIES[k], lw=0.9, hatch=hatch, zorder=3))
        F.arrow(ax, xy(M.S0 + M.LS + 40, 0), xy(M.S0 + M.LS + 200, 0), color=F.SERIES[k], lw=1.4)
    from matplotlib.patches import Patch
    hs = [Patch(fc=F.SERIES[k], alpha=0.55) for k in range(3)]
    hs += [Patch(fill=False, ec=F.TEXT2, hatch='////'), Patch(fill=False, ec=F.TEXT2, hatch='....')]
    ls = [T('%g°(data_%s)', '%g° (data_%s)') % (theta, name) for name, theta in M.THETAS]
    ls += [T('流量を取る区間(20 秒後。s = %.0f〜%.0f m、|n| ≤ 60 m)' % C.WIN, 'discharge window (20 s; s = %.0f to %.0f m, |n| ≤ 60 m)' % C.WIN),
           T('摩擦なしの流速を取る区間(1 秒後。s = %.0f〜%.0f m)' % C.WIN_FR, 'frictionless window (1 s; s = %.0f to %.0f m)' % C.WIN_FR)]
    ax.legend(hs, ls, loc='upper left', fontsize=7.5, frameon=True, facecolor='white', edgecolor='none', framealpha=0.9)
    F.note(ax, half - 30, -half + 30, T('辺はすべて壁(流れは届かない)', 'all edges are walls (never reached)'),
           ha='right', va='bottom', color=F.TEXT)
    F.note(ax, 330, 120, T('流下の向き', 'downstream'), ha='left', va='center', color=F.TEXT)
    ax.set_xlim(-half, half)
    ax.set_ylim(-half, half)
    ax.set_aspect('equal')
    ax.set_xlabel(T('x (m。東へ。原点は領域の中心)', 'x (m; east; origin at the centre)'))
    ax.set_ylabel('y (m)')
    ax.set_title(T('(a) 平面: 沢筋の向き 0°・22.5°・45°\n(%d × %d セル、Δx = %.0f m)' % (N, N, DX),
                   '(a) Plan: thalweg at 0°, 22.5°, 45°\n(%d × %d cells, Δx = %.0f m)' % (N, N, DX)))

    # (b) 横断(0° の格子のセル中心)
    nc = np.arange(-47.5, 48.0, DX)
    zc = np.array([M.zc(n) for n in nc])
    d0 = np.array([max(M.D - M.zc(n), 0.0) for n in nc])
    F.section(bx, nc, zc, eta=zc + d0, zmin=-1.0)
    nn = np.linspace(-48, 48, 400)
    bx.plot(nn, [M.zc(n) for n in nn], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)),
            label=T('谷の形 z_c(n)(セル中心で評価して段に)', 'valley shape z_c(n) (evaluated at cell centres)'))
    F.dim(bx, (0.0, 0.09), (0.0, M.D), '%.2f m' % max(d0), offset=(6, 0))
    w = 2 * math.sqrt((M.A + M.D / M.WALL) ** 2 - M.A ** 2)
    F.dim(bx, (-w / 2, M.D + 0.6), (w / 2, M.D + 0.6), T('幅 %.0f m(%.0f セル)' % (w, w / DX), 'width %.0f m (%.0f cells)' % (w, w / DX)))
    F.note(bx, 30, 7.5, T('壁の勾配 %.1f' % M.WALL, 'wall slope\n%.1f' % M.WALL), ha='left', va='center', color=F.TEXT)
    bx.set_xlim(-48, 48)
    bx.set_ylim(-1, 12)
    bx.set_xlabel(T('沢筋からの横断距離 n (m)', 'distance from the thalweg n (m)'))
    bx.set_ylabel(T('沢筋の床からの高さ (m)', 'height above the thalweg (m)'))
    bx.set_title(T('(b) 横断: 表面が水平な厚さ max(%.0f − z_c, 0)' % M.D,
                   '(b) Cross-section: level surface, depth max(%.0f − z_c, 0)' % M.D))
    bx.legend(loc='upper left', fontsize=7.5)

    # (c) 縦断: 動き出す区間と、流量を取る区間
    ss = np.linspace(-700, 700, 1401)
    dd = np.array([M.depth0(s, 0.0) for s in ss])
    cx.fill_between(ss, 0, dd, color=F.WATER, lw=0, step='mid', label=T('t = 0 の厚さ(谷底)', 'thickness at t = 0 (thalweg)'))
    cx.plot(ss, dd, color=F.WATER_LINE, lw=1.0)
    for (s1, s2), lab, hatch in ((C.WIN, T('流量の区間', 'discharge\nwindow'), '////'),
                                 (C.WIN_FR, T('摩擦なしの区間', 'frictionless\nwindow'), '....')):
        cx.add_patch(F.plt.Rectangle((s1, 0), s2 - s1, 7.0, fill=False, ec=F.TEXT2, lw=0.8, hatch=hatch))
        F.label(cx, (s1 + s2) / 2, 7.4, lab, ha='center', va='bottom')
    F.arrow(cx, (60, 3.0), (300, 3.0), color=F.FLOW)
    F.note(cx, 320, 3.0, T('流下(斜面の勾配 S = %.1f)' % M.S, 'downstream (slope S = %.1f)' % M.S), ha='left', va='center', color=F.TEXT)
    F.dim(cx, (M.S0, -0.8), (M.S0 + M.LS, -0.8), T('長さ %.0f m' % M.LS, 'length %.0f m' % M.LS))
    cx.set_xlim(-700, 700)
    cx.set_ylim(-1.6, 9.5)
    cx.set_xlabel(T('沢筋に沿う距離 s (m。下流が正。基盤 z = %.0f − %.1f s + z_c(n))' % (M.Z0, M.S),
                    'distance along the thalweg s (m; downstream positive; bed z = %.0f − %.1f s + z_c(n))' % (M.Z0, M.S)))
    cx.set_ylabel(T('厚さ (m)', 'thickness (m)'))
    cx.set_title(T('(c) 縦断: 区間全体が t = 0 に一斉に動く', '(c) Along the thalweg: the whole reach starts at t = 0'))
    cx.legend(loc='upper right', fontsize=7.5)
    F.grid(cx)

    # (d) 厳密解: 谷底(厚さ最大)の流速の時間変化
    t = np.linspace(0, M.TEND, 401)
    h0 = max(d0)
    for cfg, lab, ls in (('vo', T('Voellmy 則(μ = %.2f、ξ = %.0f m/s²)' % (M.MU, M.XI),
                                  'Voellmy (μ = %.2f, ξ = %.0f m/s²)' % (M.MU, M.XI)), '-'),
                         ('w', T('マニング則(n = %.1f)' % M.RN, 'Manning (n = %.1f)' % M.RN), (0, (5, 2))),
                         ('fr', T('摩擦なし(u = g S t)', 'frictionless (u = g S t)'), (0, (1.5, 1.5)))):
        dx.plot(t, [C.u_exact(h0, tk, cfg) for tk in t], color=F.THEORY, lw=1.4, ls=ls, label=lab)
    dx.axvline(1.0, color=F.TEXT2, lw=0.8)
    dx.axvline(M.TEND, color=F.TEXT2, lw=0.8)
    F.note(dx, 1.3, 33, T('1 秒(摩擦なしを見る)', '1 s (frictionless)'), ha='left', va='center')
    F.note(dx, M.TEND - 0.3, 33, T('20 秒(流量を見る)', '20 s (discharge)'), ha='right', va='center')
    dx.set_xlim(0, M.TEND + 0.5)
    dx.set_ylim(0, 36)
    dx.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    dx.set_ylabel(T('沢筋方向の流速 u (m/s)', 'along-thalweg velocity u (m/s)'))
    dx.set_title(T('(d) 厳密解: 谷底(h = %.2f m)の流速' % h0, '(d) Exact solution: velocity at the thalweg (h = %.2f m)' % h0))
    dx.legend(loc='lower right', fontsize=7.5)
    F.grid(dx)
    F.save(fig, 'setup.webp')


def lateral(cfg, name, theta, dn=5.0):
    """区間の中央の、横断方向の分布: (n のビンの中心, 流動深の平均, 沢筋方向の流速)。"""
    rdir = "result_%s_%s" % (cfg, name)
    k, t = C.last_output(rdir)

    def grid(nm):
        a = np.fromfile(os.path.join(rdir, "%s%04d.bil" % (nm, k)), "<f4").reshape(N, N)
        return a[::-1].astype(float)          # 行 0 を南端に
    d = grid("H") + (0.0 if cfg.startswith("w") else np.maximum(grid("Hs"), 0.0))
    u, v = grid("u"), grid("v")
    x = (np.arange(N) + 0.5) * DX - M.LDOM / 2
    X, Y = np.meshgrid(x, x)
    c, si = math.cos(math.radians(theta)), math.sin(math.radians(theta))
    s, n = X * c + Y * si, -X * si + Y * c
    us = u * c - v * si                        # 出力の v は南向きが正
    m = (s >= C.WIN[0]) & (s <= C.WIN[1])
    edges = np.arange(-40.0, 40.0 + dn, dn)
    idx = np.digitize(n[m], edges) - 1
    ok = (idx >= 0) & (idx < len(edges) - 1)
    cnt = np.maximum(np.bincount(idx[ok], minlength=len(edges) - 1), 1)
    dm = np.bincount(idx[ok], weights=d[m][ok], minlength=len(edges) - 1) / cnt
    qm = np.bincount(idx[ok], weights=(d * us)[m][ok], minlength=len(edges) - 1) / cnt
    return edges[:-1] + dn / 2, dm, np.where(dm > 0.02, qm / np.maximum(dm, 1e-9), np.nan), t


def profiles(res):
    fig, axes = F.figure(1, 3, width=11.0, height=4.0, gridspec_kw=dict(wspace=0.28))
    panels = (("vo", T("(a) Voellmy 則・既定(vo)", "(a) Voellmy, default (vo)")),
              ("vo0", T("(b) Voellmy 則・f_opening_dynamic = 0(vo0)", "(b) Voellmy, f_opening_dynamic = 0 (vo0)")),
              ("w", T("(c) 水(マニング則)・既定(w)", "(c) Water (Manning), default (w)")))
    for ax, (cfg, title) in zip(axes, panels):
        nn = np.linspace(-40.0, 40.0, 401)
        h0 = np.maximum(M.D - M.WALL * (np.sqrt(nn ** 2 + M.A ** 2) - M.A), 0.0)
        ue = np.array([C.u_exact(h, M.TEND, cfg) for h in h0])
        ax.plot(nn, np.where(h0 > 0, ue, np.nan), color=F.THEORY, lw=1.5, label=T("厳密解", "exact"))
        for k, (name, theta) in enumerate(M.THETAS):
            nc, dm, us, t = lateral(cfg, name, theta)
            q = res[(cfg, name)][0]
            ax.plot(nc, us, MARKS[k], color=F.SERIES[k], ms=5.5, mfc='none', mew=1.2,
                    label=T("%g°(%.3f)" % (theta, q), "%g° (%.3f)" % (theta, q)))
        ax.set_title(title, fontsize=9.5)
        ax.set_xlabel(T("横断方向の距離 n (m)", "cross-thalweg distance n (m)"))
        ax.set_xlim(-40, 40)
        ax.set_ylim(0, 27 if cfg.startswith('vo') else 21)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, fontsize=7.5,   # 印と重ならないよう、軸の下に
                  title=T("印は向き(括弧は流量の比)", "markers: orientation (discharge ratio)"), title_fontsize=7.5)
        F.grid(ax)
    axes[0].set_ylabel(T("沢筋方向の流速 (m/s。流動深で重み付けた 5 m 幅の平均)",
                         "along-thalweg velocity (m/s; depth-weighted 5 m bins)"))
    F.save(fig, 'vchannel.webp')


def judged(res):
    fig = F.plt.figure(figsize=(11.0, 3.9))
    gs = fig.add_gridspec(1, 6, width_ratios=[1.0, 0.75, 1.0, 1.0, 1.0, 1.25], wspace=0.55)
    axs = [fig.add_subplot(gs[0, k]) for k in range(6)]
    oris = [name for name, _ in M.THETAS]
    labs = ['%g°' % th for _, th in M.THETAS]

    def dots(a, vals, lo, hi, title, xl=None):
        F.band(a, lo, hi, label=T('許容', 'tolerance'))
        for k, v in enumerate(vals):
            a.plot([k], [v], marker=MARKS[k % 3], ms=6, color=F.SERIES[k], ls='none')
        a.set_xticks(range(len(vals)))
        a.set_xticklabels(xl or labs, fontsize=8)
        a.set_xlim(-0.6, len(vals) - 0.4)
        pad = 0.3 * (hi - lo)
        a.set_ylim(lo - pad, hi + pad)
        a.set_title(title, fontsize=9)
        F.grid(a, axis='y')

    lo, hi = C.TOL['fr']
    dots(axs[0], [res[('fr', n)][1] for n in oris], lo, hi, T('(1) 摩擦なし\nu ÷ g S t(1 秒)', '(1) frictionless\nu ÷ g S t (1 s)'))
    axs[0].legend(loc='lower left', fontsize=7)
    tol = C.TOL['n4']
    a = axs[1]
    F.band(a, 1 - tol, 1 + tol)
    for k, cfg in enumerate(('vo4', 'w4')):
        a.plot([k], [res[(cfg, 'r0')][0]], marker='o', ms=6, color=F.SERIES[0], ls='none')
    a.set_xticks([0, 1])
    a.set_xticklabels(['vo4', 'w4'], fontsize=8)
    a.set_xlim(-0.6, 1.6)
    a.set_ylim(1 - 1.6 * tol, 1 + 1.6 * tol)
    a.set_title(T('(2) 4 近傍・0°\n流量の比', '(2) 4-neighbour, 0°\ndischarge ratio'), fontsize=9)
    F.grid(a, axis='y')
    spreads = []
    for a, (no, cfg) in zip(axs[2:5], ((3, 'vo'), (4, 'vo0'), (5, 'w'))):
        lo, hi, sp = C.TOL[cfg]
        qs = [res[(cfg, n)][0] for n in oris]
        dots(a, qs, lo, hi, T('(%d) %s\n流量の比', '(%d) %s\ndischarge ratio') % (no, cfg))
        spreads.append(((max(qs) - min(qs)) / (sum(qs) / len(qs)), sp))
    a = axs[5]
    for k, ((v, sp), cfg) in enumerate(zip(spreads, ('vo', 'vo0', 'w'))):
        a.fill_between([k - 0.35, k + 0.35], 0, sp, color=F.BAND, lw=0)
        a.plot([k], [v], marker='D', ms=5.5, color=F.TEXT, ls='none')
    a.set_xticks(range(3))
    a.set_xticklabels(['(3) vo', '(4) vo0', '(5) w'], fontsize=8)
    a.set_xlim(-0.6, 2.6)
    a.set_ylim(0, 0.12)
    a.set_title(T('(3)〜(5) 向きによる幅\n(最大 − 最小)/平均', '(3)–(5) spread over\norientations (max − min)/mean'), fontsize=9)
    F.grid(a, axis='y')
    F.save(fig, 'result.webp')
    for (v, sp), cfg in zip(spreads, ('vo', 'vo0', 'w')):
        print('%s: ratios %s, spread %.4f (tol %.2f)' % (cfg, ' '.join('%.4f' % res[(cfg, n)][0] for n in oris), v, sp))
    print('fr: %s' % ' '.join('%.4f' % res[('fr', n)][1] for n in oris))
    print('vo4 %.4f, w4 %.4f' % (res[('vo4', 'r0')][0], res[('w4', 'r0')][0]))
    for cfg in ('vo', 'vo0', 'w'):
        print('%s: centre-velocity ratios %s, flow widths %s m' % (cfg, ' '.join('%.3f' % res[(cfg, n)][1] for n in oris),
                                                                  ' '.join('%.0f' % res[(cfg, n)][2] for n in oris)))


def main():
    setup()
    os.chdir(HERE)
    if all(os.path.exists('result_%s_%s' % (cfg, n)) for cfg, (_t, _m, oris) in M.CONFIGS.items() for n in oris):
        res = C.collect()
        profiles(res)
        judged(res)
    else:
        print('result_<configuration>_<orientation>/ is missing; run ./Run.sh first (only the setup figure was drawn)')


if __name__ == '__main__':
    main()
