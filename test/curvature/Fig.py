#!/usr/bin/env python3
"""test/curvature の図: 凹円弧を流れる Voellmy 流の曲率項(f_dbcurv)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/profile.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py・Check_curvature.py)から描く。結果図は ./Run.sh の
最終状態(save_off/state.dat・save_on/state.dat)を読み、Check_curvature.py の定数・関数
(読み込み・等流深・定常 1 次元 ODE・区間の平均)で判定の値を計算し直す。
"""
import ast
import math
import os
import sys
from types import SimpleNamespace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_init as mi  # noqa: E402


def load_check():
    """Check_curvature.py の定数(大文字の名前)と関数だけを取り込む(検定の本体は実行しない)。"""
    path = os.path.join(HERE, 'Check_curvature.py')
    tree = ast.parse(open(path, encoding='utf-8').read(), path)
    keep = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)):
            keep.append(node)
        elif isinstance(node, ast.Assign) and all(
                isinstance(t, ast.Name) and t.id.isupper() or
                isinstance(t, ast.Tuple) and all(isinstance(e, ast.Name) and e.id.isupper() for e in t.elts)
                for t in node.targets):
            keep.append(node)
    ns = {'__name__': 'Check_curvature', '__file__': path}
    exec(compile(ast.Module(body=keep, type_ignores=[]), path, 'exec'), ns)
    return SimpleNamespace(**ns)


C = load_check()
XC = (np.arange(mi.NX) + 0.5) * mi.DX
HNA, HNB = C.hnorm(mi.ST1), C.hnorm(mi.ST2)
WINS = (('A', C.WA), ('C', C.WC), ('B', C.WB))


def curv_factor(xs, hs):
    """曲率項の倍率 F = max(0, 1 + a_c/g_n)(Check_curvature.ode_profile と同じ式)。"""
    out = []
    for x, h in zip(xs, hs):
        zp, zpp = C.zderiv(x)
        ge = C.G / (1.0 + zp * zp)
        u = C.QM / h
        out.append(max(0.0, 1.0 + u * u * zpp / math.sqrt(1.0 + zp * zp) / math.sqrt(C.G * ge)))
    return np.array(out)


def ode(curv):
    xs, hs = C.ode_profile(curv, C.WA[0], HNA, mi.LX)
    return np.array(xs), np.array(hs)


def load_rows(sdir):
    """最終状態の混合流動深 h_t = h + hs を行ごとに返す(配列 [行, 列])。"""
    names = ('h', 'z', 'hrs', 'hg', 'sd', 'hs')
    with open(os.path.join(HERE, sdir, 'state.dat'), 'rb') as f:
        a = {k: np.array(C.read_rle_array(f, mi.NX * mi.NY)).reshape(mi.NY, mi.NX) for k in names}
    return a['h'] + a['hs']


def shade_windows(ax, y0, y1, text_y=None):
    for name, (w0, w1) in WINS:
        F.rect(ax, w0, y0, w1 - w0, y1 - y0, F.WINDOW, zorder=0)
        if text_y is not None:
            F.note(ax, (w0 + w1) / 2, text_y, T('区間 ', 'window ') + name, ha='center', va='bottom')


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(3, 2, height_ratios=[2.3, 0.95, 1.45], width_ratios=[2.25, 1.0],
                          hspace=0.62, wspace=0.12)
    a = fig.add_subplot(gs[0, 0])
    c = fig.add_subplot(gs[1, 0], sharex=a)
    d = fig.add_subplot(gs[2, 0], sharex=a)
    b = fig.add_subplot(gs[:, 1])
    xs = np.linspace(0.0, mi.LX, 1101)
    zs = np.array([mi.z_of(x) for x in xs])

    # (a) 縦断(縦横の縮尺は違う。角度は (b) が実寸)
    shade_windows(a, -8, 140, text_y=None)
    a.fill_between(xs, -8, zs, color=F.GROUND, lw=0, zorder=1)
    a.plot(xs, zs, color=F.GROUND_LINE, lw=1.0, zorder=3)
    arc = (xs >= mi.XA) & (xs <= mi.XB)
    a.plot(xs[arc], zs[arc], color=F.TEXT, lw=2.2, zorder=4)
    for name, (w0, w1) in WINS:
        F.label(a, (w0 + w1) / 2, mi.z_of((w0 + w1) / 2) + 13, T('区間 ', 'window ') + name, ha='center',
                va='center', fontsize=7.5)
    F.arrow(a, (-24, mi.z_of(0) + 9), (-2, mi.z_of(0) + 1), color=F.FLOW)
    F.label(a, 3, mi.z_of(0) + 5, T('区間流入 Q = %.0f m³/s(水)\n土砂 cs = %.1f → q_m = %.1f m²/s'
                                      % (C.QIN, C.CSIN, C.QM),
                                      'inflow Q = %.0f m³/s (water)\nsediment cs = %.1f → q_m = %.1f m²/s'
                                      % (C.QIN, C.CSIN, C.QM)), ha='left', va='bottom')
    F.arrow(a, (mi.LX + 1, 1.0), (mi.LX + 22, 1.0), color=F.FLOW)
    F.label(a, mi.LX + 22, 6, T('自由流出', 'free\noutflow'), ha='right', va='bottom')
    F.label(a, 22, 66, T('斜面 A\ntanθ = %.1f(45°)' % mi.ST1, 'slope A\ntanθ = %.1f (45°)' % mi.ST1),
            ha='center', va='center')
    F.label(a, (mi.XA + mi.XB) / 2, 24, T('凹円弧 R = %.0f m' % mi.R, 'concave arc R = %.0f m' % mi.R),
            ha='center', va='center')
    F.label(a, 172, 6, T('斜面 B  tanθ = %.1f(16.7°)' % mi.ST2, 'slope B  tanθ = %.1f (16.7°)' % mi.ST2),
            ha='center', va='center')
    for xv, txt in ((mi.XA, 'x = %.0f' % mi.XA), (mi.XB, 'x = %.1f' % mi.XB)):
        a.plot([xv, xv], [-8, mi.z_of(xv)], color=F.TEXT2, lw=0.7, ls=(0, (3, 2)), zorder=2)
    F.note(a, mi.XA - 1, -5, 'x = %.0f' % mi.XA, ha='right', va='bottom')
    F.note(a, mi.XB + 1, -5, 'x = %.1f' % mi.XB, ha='left', va='bottom')
    a.set_xlim(-28, mi.LX + 26)
    a.set_ylim(-8, 140)
    a.set_ylabel('z (m)')
    a.tick_params(labelbottom=False)
    a.set_title(T('(a) 縦断(縦横の縮尺は違う)。東端 x = %.0f m で z = 0。Voellmy μ = %.1f、ξ = %.0f m/s²'
                  % (mi.LX, C.MU, C.XI),
                  '(a) Long section (unequal scales); z = 0 at the east end x = %.0f m. Voellmy μ = %.1f, ξ = %.0f m/s²'
                  % (mi.LX, C.MU, C.XI)))

    # (c) 平面(縦は引き伸ばしてある)
    shade_windows(c, 0, mi.NY * mi.DX)
    F.rect(c, 0, 0, mi.LX, mi.NY * mi.DX, F.WATER, zorder=0.5, alpha=0.55)
    for name, (w0, w1) in WINS:
        F.rect(c, w0, 0, w1 - w0, mi.NY * mi.DX, F.WINDOW, zorder=0.8, alpha=0.9)
    for j in range(1, mi.NY):
        c.plot([0, mi.LX], [j, j], color='white', lw=0.6, zorder=1)
    for yv in (0.0, mi.NY * mi.DX):
        c.plot([0, mi.LX], [yv, yv], color=F.WALL, lw=2.4, zorder=3, solid_capstyle='butt')
    c.plot([0, 0], [0, mi.NY * mi.DX], color=F.FLOW, lw=2.4, zorder=3)
    F.arrow(c, (-24, mi.NY / 2), (-2, mi.NY / 2), color=F.FLOW)
    F.arrow(c, (mi.LX + 1, mi.NY / 2), (mi.LX + 22, mi.NY / 2), color=F.FLOW)
    F.label(c, 112, mi.NY / 2, T('%d × %d セル、Δx = Δy = %.0f m、p_diagratio = 0(4 近傍)。北と南の辺は壁'
                                  % (mi.NX, mi.NY, mi.DX),
                                  '%d × %d cells, Δx = Δy = %.0f m, p_diagratio = 0 (4 neighbours); walls N and S'
                                  % (mi.NX, mi.NY, mi.DX)), ha='center', va='center')
    F.note(c, 2, mi.NY + 1.2, T('西端の 8 セルに区間流入', 'segment inflow on the 8 west cells'), ha='left', va='bottom')
    c.set_ylim(-1.0, mi.NY + 4.6)
    c.set_yticks([0, mi.NY])
    c.set_ylabel('y (m)')
    c.tick_params(labelbottom=False)
    c.set_title(T('(c) 平面(縦は引き伸ばしてある)', '(c) Plan (vertical scale stretched)'))

    # (d) 曲率項の倍率(定常 ODE の on の解から)
    xo, ho = ode(True)
    fo = curv_factor(xo, ho)
    shade_windows(d, 0.85, 1.62)
    d.axhline(1.0, color=F.TEXT2, lw=0.7, ls=(0, (3, 2)))
    d.plot(xo, fo, color=F.THEORY, lw=1.3)
    k0 = np.argmax(fo)
    kb = np.searchsorted(xo, mi.XB) - 1
    F.note(d, xo[k0] + 3, fo[k0], T('円弧の始まりで %.2f' % fo[k0], '%.2f at the start of the arc' % fo[k0]),
           ha='left', va='center')
    F.note(d, xo[kb] + 3, fo[kb] + 0.04, T('円弧の終わりで %.2f' % fo[kb], '%.2f at the end of the arc' % fo[kb]),
           ha='left', va='bottom')
    F.note(d, 218, 1.025, T('直線部では z″ = 0 なので F = 1', 'F = 1 on the straight slopes (z″ = 0)'),
           ha='right', va='bottom')
    d.set_ylim(0.85, 1.62)
    d.set_xlabel('x (m)')
    d.set_ylabel('F')
    F.grid(d, axis='y')
    d.set_title(T('(d) 降伏摩擦の倍率 F = 1 + a_c/g_n(定常 ODE の on の解で評価)',
                  '(d) Yield-friction factor F = 1 + a_c/g_n (on the steady ODE solution, on)'))

    # (b) 円弧の形(縦横の縮尺は同じ)
    xb = np.linspace(40, 128, 600)
    zb = np.array([mi.z_of(x) for x in xb])
    b.fill_between(xb, 20, zb, color=F.GROUND, lw=0, zorder=1)
    b.plot(xb, zb, color=F.GROUND_LINE, lw=1.0, zorder=3)
    sel = (xb >= mi.XA) & (xb <= mi.XB)
    b.plot(xb[sel], zb[sel], color=F.TEXT, lw=2.2, zorder=4)
    b.plot([mi.CX], [mi.CZ], marker='o', ms=4, color=F.TEXT, zorder=6)
    F.note(b, mi.CX - 2, mi.CZ + 2.5, T('円弧の中心', 'centre of the arc'), ha='right', va='bottom')
    for xa, za in ((mi.XA, mi.ZA), (mi.XB, mi.ZB)):
        b.plot([mi.CX, xa], [mi.CZ, za], color=F.TEXT2, lw=0.8, ls=(0, (4, 2)), zorder=5)
        b.plot([xa], [za], marker='o', ms=4.5, color=F.TEXT, mec='white', zorder=6)
    F.label(b, (mi.CX + mi.XA) / 2 - 1, (mi.CZ + mi.ZA) / 2 + 2, 'R = %.0f m' % mi.R, ha='right', va='center',
            rotation=45)
    F.label(b, mi.XA - 2, mi.ZA - 1, T('接点\nx = %.0f m' % mi.XA, 'tangent\nx = %.0f m' % mi.XA), ha='right', va='top')
    F.label(b, mi.XB + 1, mi.ZB - 3, T('接点\nx = %.1f m' % mi.XB, 'tangent\nx = %.1f m' % mi.XB), ha='left', va='top')
    # 遠心加速度(地盤へ押しつける向き = 中心から外向き)
    xp = 72.0
    zp = mi.z_of(xp)
    nx_, nz_ = xp - mi.CX, zp - mi.CZ
    nn = math.hypot(nx_, nz_)
    b.annotate('', xy=(xp + 9 * nx_ / nn, zp + 9 * nz_ / nn), xytext=(xp, zp),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT, lw=1.2, mutation_scale=10), zorder=7)
    F.label(b, 63, 34, T('$a_c = u_s^2/R$\n地盤に直角な\n荷重が増える', '$a_c = u_s^2/R$\nadds to the load\nnormal to the bed'),
            ha='center', va='top')
    b.set_xlim(40, 128)
    b.set_ylim(20, 122)
    b.set_aspect('equal')
    b.set_xlabel('x (m)')
    b.set_ylabel('z (m)')
    b.set_title(T('(b) 凹円弧(縦横同じ縮尺)', '(b) Concave arc (equal scales)'))
    F.save(fig, 'setup.webp')


def result():
    ht = {k: load_rows('save_' + k) for k in ('off', 'on')}
    mean = {k: v.mean(axis=0) for k, v in ht.items()}
    oo = {'off': ode(False), 'on': ode(True)}
    wm = {k: {n: C.cell_window_mean(list(mean[k]), w) for n, w in WINS} for k in mean}
    wo = {k: C.ode_cell_window_mean(list(oo[k][0]), list(oo[k][1]), C.WC) for k in oo}
    col = {'off': F.SERIES[0], 'on': F.SERIES[1]}
    lab = {'off': T('曲率項なし(off)', 'curvature term off'), 'on': T('曲率項あり(on)', 'curvature term on')}

    fig = F.plt.figure(figsize=(11.0, 9.6))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.25, 1.1, 1.0], hspace=0.5, wspace=0.2)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[2, :])

    # (a) 全長の縦断
    shade_windows(a, 0.0, 0.78, text_y=0.705)
    for hn, (w0, w1) in ((HNA, C.WA), (HNB, C.WB)):
        F.rect(a, w0, hn * (1 - C.TOL_N), w1 - w0, 2 * C.TOL_N * hn, F.BAND, zorder=0.5)
    a.plot([], [], color=F.BAND, lw=6, label=T('項目 1・2 の許容(等流深 ±5 %)', 'items 1, 2 tolerance (uniform depth ±5 %)'))
    a.fill_between(XC, ht['off'].min(axis=0), ht['off'].max(axis=0), color=col['off'], alpha=0.18, lw=0,
                   label=T('off の行の最小〜最大', 'off: row minimum to maximum'))
    for k in ('off', 'on'):
        a.plot(XC, mean[k], color=col[k], lw=1.3, label=lab[k] + T('、全行平均', ', mean of all rows'))
    a.plot(oo['off'][0], oo['off'][1], color=F.THEORY, lw=1.0, label=T('定常 ODE(off)', 'steady ODE (off)'))
    a.plot(oo['on'][0], oo['on'][1], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('定常 ODE(on)', 'steady ODE (on)'))
    F.note(a, 42.5, 0.2, T('等流深 A %.4f m' % HNA, 'uniform depth A %.4f m' % HNA), ha='center', va='top')
    F.note(a, 214, HNB * (1 - C.TOL_N) - 0.01, T('等流深 B %.4f m' % HNB, 'uniform depth B %.4f m' % HNB),
           ha='right', va='top')
    a.axvline(mi.XA, color=F.TEXT2, lw=0.6, ls=':')
    a.axvline(mi.XB, color=F.TEXT2, lw=0.6, ls=':')
    a.set_xlim(0, mi.LX)
    a.set_ylim(0.0, 0.78)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('混合流動深 h_t (m)', 'mixture depth h_t (m)'))
    a.set_title(T('(a) 定常の混合流動深(80 s)。点線は円弧の両端', '(a) Steady mixture depth (80 s); dotted: ends of the arc'))
    a.legend(loc='lower right', ncol=2)
    F.grid(a)

    # (b) 円弧のまわりの拡大
    shade_windows(b, 0.25, 0.68)
    for k in ('off', 'on'):
        b.plot(XC, mean[k], color=col[k], lw=0, marker='o', ms=3.2, label=lab[k])
        b.plot(oo[k][0], oo[k][1], color=F.THEORY, lw=1.0, ls='-' if k == 'off' else (0, (4, 2)),
               label=T('定常 ODE(%s)', 'steady ODE (%s)') % k)
    b.axvline(mi.XA, color=F.TEXT2, lw=0.6, ls=':')
    b.axvline(mi.XB, color=F.TEXT2, lw=0.6, ls=':')
    F.note(b, (C.WC[0] + C.WC[1]) / 2, 0.26, T('区間 C', 'window C'), ha='center', va='bottom')
    b.set_xlim(50, 130)
    b.set_ylim(0.25, 0.68)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('混合流動深 h_t (m)', 'mixture depth h_t (m)'))
    b.set_title(T('(b) 円弧のまわり(全行平均)', '(b) Around the arc (mean of all rows)'))
    b.legend(loc='lower right')
    F.grid(b)

    # (c) 曲率項による厚化 on − off
    d_enc = mean['on'] - mean['off']
    xo = oo['off'][0]
    d_ode = np.interp(xo, oo['on'][0], oo['on'][1]) - oo['off'][1]
    r = (wm['on']['C'] - wm['off']['C']) / (wo['on'] - wo['off'])
    shade_windows(c, -0.002, 0.023)
    lo, hi = C.RATIO_LO * (wo['on'] - wo['off']), C.RATIO_HI * (wo['on'] - wo['off'])
    F.rect(c, C.WC[0], lo, C.WC[1] - C.WC[0], hi - lo, F.BAND, zorder=0.5)
    c.plot([], [], color=F.BAND, lw=6, label=T('項目 4 の許容', 'item 4 tolerance'))
    c.plot(XC, d_enc, color=F.SERIES[0], lw=0.9, marker='o', ms=3.0, label=T('ENCflow on − off', 'ENCflow on − off'))
    c.plot(xo, d_ode, color=F.THEORY, lw=1.1, label=T('ODE on − off', 'ODE on − off'))
    c.plot(C.WC, [wm['on']['C'] - wm['off']['C']] * 2, color=F.SERIES[0], lw=2.0, solid_capstyle='butt')
    c.plot(C.WC, [wo['on'] - wo['off']] * 2, color=F.THEORY, lw=2.0, ls=(0, (2, 1)), solid_capstyle='butt')
    F.note(c, 129, 0.0222, T('区間 C の平均(太い線)\nENCflow %.4f m、ODE %.4f m\n比 r = %.2f'
                             % (wm['on']['C'] - wm['off']['C'], wo['on'] - wo['off'], r),
                             'window C means (thick lines)\nENCflow %.4f m, ODE %.4f m\nratio r = %.2f'
                             % (wm['on']['C'] - wm['off']['C'], wo['on'] - wo['off'], r)),
           ha='right', va='top')
    c.axhline(0.0, color=F.TEXT2, lw=0.6)
    c.axvline(mi.XA, color=F.TEXT2, lw=0.6, ls=':')
    c.axvline(mi.XB, color=F.TEXT2, lw=0.6, ls=':')
    c.set_xlim(50, 130)
    c.set_ylim(-0.002, 0.023)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('厚化 h_t(on) − h_t(off) (m)', 'thickening h_t(on) − h_t(off) (m)'))
    c.set_title(T('(c) 曲率項による厚化', '(c) Thickening by the curvature term'))
    c.legend(loc='upper left')
    F.grid(c)

    # (d) 判定の値と許容(対数)
    items = []
    for k in ('off', 'on'):
        items.append((T('1 等流 A(%s)', '1 uniform A (%s)') % k, abs(wm[k]['A'] - HNA) / HNA, C.TOL_N, col[k]))
    for k in ('off', 'on'):
        items.append((T('2 等流 B(%s)', '2 uniform B (%s)') % k, abs(wm[k]['B'] - HNB) / HNB, C.TOL_N, col[k]))
    items.append((T("2′ B の on と off の差", "2′ B, on minus off"), abs(wm['on']['B'] - wm['off']['B']) / HNB,
                  C.TOL_SAME, F.THEORY))
    for k in ('off', 'on'):
        items.append((T('3 区間 C と ODE(%s)', '3 window C vs ODE (%s)') % k, abs(wm[k]['C'] - wo[k]) / wo[k],
                      C.TOL_C, col[k]))
    items.append((T('4 厚化の比 |r − 1|', '4 thickening ratio |r − 1|'), abs(r - 1.0),
                  C.RATIO_HI - 1.0 if r >= 1.0 else 1.0 - C.RATIO_LO, F.THEORY))
    rows = ht['off'][:, (XC >= C.WA[0]) & (XC <= C.WA[1])].mean(axis=1)
    spread = (rows.max() - rows.min()) / rows.mean()
    yy = np.arange(len(items) + 1)[::-1].astype(float)
    xmin = 1e-5
    for y0, (name, val, tol, cc) in zip(yy, items):
        F.rect(d, xmin, y0 - 0.32, tol - xmin, 0.64, F.BAND, zorder=0.5)
        d.plot([tol, tol], [y0 - 0.32, y0 + 0.32], color=F.TEXT2, lw=0.8)
        d.plot([val], [y0], marker='o', ms=6.5, color=cc, mec='white', mew=0.7, ls='none', zorder=4)
        F.note(d, val * 1.25, y0 + 0.02, '%.2g' % val, ha='left', va='center', fontsize=7.5)
    d.plot([spread], [yy[-1]], marker='o', ms=6.5, mfc='white', mec=col['off'], mew=1.2, ls='none', zorder=4)
    F.note(d, spread * 1.15, yy[-1], T('%.2f(判定しない。判定は全行平均)' % spread,
                                       '%.2f (not judged; the criteria use the mean of all rows)' % spread),
           ha='left', va='center', fontsize=7.5)
    d.plot([], [], color=F.BAND, lw=6, label=T('許容(右端の縦線がしきい値)', 'tolerance (the vertical tick is the limit)'))
    d.plot([], [], marker='o', color=col['off'], ls='none', label='off')
    d.plot([], [], marker='o', color=col['on'], ls='none', label='on')
    d.plot([], [], marker='o', color=F.THEORY, ls='none', label=T('on と off から', 'from on and off'))
    d.set_xscale('log')
    d.set_xlim(xmin, 2.0)
    d.set_yticks(yy)
    d.set_yticklabels([it[0] for it in items] + [T('参考: 区間 A の行の幅(off)', 'ref.: row spread in window A (off)')],
                      fontsize=8)
    d.set_ylim(-0.7, len(items) + 0.6)
    d.set_xlabel(T('相対誤差(項目 4 は |r − 1|。r の許容は 0.7〜1.4)', 'relative error (item 4: |r − 1|; r must lie in 0.7–1.4)'))
    d.set_title(T('(d) 判定の値と許容', '(d) Judged values and tolerances'))
    d.legend(loc='upper left', bbox_to_anchor=(0.80, 1.0))
    F.grid(d, axis='x')
    F.save(fig, 'profile.webp')


if __name__ == '__main__':
    setup()
    result()
