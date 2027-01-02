#!/usr/bin/env python3
"""test/nhbottom の図: 動く底面の加速度項(f_nh_bottom)。

  python3 Fig.py        → figs/setup.webp(構成 1・3 の配置)・figs/setup_landslide.webp(構成 2 の配置)・
                          figs/uplift.webp(区間隆起と線形理論)・figs/landslide.webp(海底地滑り。Landslide.py)・
                          figs/result_log.webp(判定する Log.txt)と数表
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は uplift.txt・param.txt・Theory.py の定数と、構成 2 の入力(z.txt・submarine.txt・param_ls_b.txt)から描く。
uplift.webp は ./Run.sh の結果(result/。NH + 加速度項)と、./Run_theory.sh が作る result_h/(静水圧)・result_n/
(NH、加速度項なし)を、各モデルの線形理論(Theory.py)と比べ、Check_nhbottom.py と同じ量(プローブ 3 の先頭波の
最大水位とその時刻、加速度項の効果の比)を許容の幅とともに描く(result_h・result_n がなければその系列を描かない)。
landslide.webp は Landslide.py が描く(result_ls_* があるとき)。result_log.webp は result/Log.txt と、あれば
result_bm/Log.txt(./Run_bm.sh)を reference/Log.txt と比べる(Compare_ref.sh と同じ、印字の最終桁を単位にした差。
許容は計算ごとで、./Run.sh は全列を比べて差 0 だけが合格、./Run_bm.sh は ULP = 1 で Runge の列を比べない)。
計算本体の外。numpy・matplotlib。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from Theory import Theory, XC, B, ZETA0, TC, H, LX  # noqa: E402
import Check_nhbottom as C  # noqa: E402

CASES = [('result', 'nh1', 0, ('NH + 加速度項(param.txt)', 'NH + acceleration term (param.txt)')),
         ('result_h', 'hydro', 1, ('静水圧(param_h.txt)', 'hydrostatic (param_h.txt)')),
         ('result_n', 'nh0', 2, ('NH、加速度項なし(param_n.txt)', 'NH, no acceleration term (param_n.txt)'))]
TOL = {'hydro': 0.05, 'nh0': 0.02, 'nh1': 0.02}       # Check_nhbottom.py の CASES の許容
J = 15                                                 # 断面に使う行(32 行の中央付近)


def param(path):
    """param.txt の「名前 = 数値」と pbxy(:,k) = i, j を読む。"""
    p, probes = {}, []
    for ln in open(path, encoding='utf-8'):
        s = ln.split('!', 1)[0]
        m = re.match(r'\s*pbxy\(:,\s*(\d+)\)\s*=\s*(\d+)\s*,\s*(\d+)', s)
        if m:
            probes.append((int(m.group(2)), int(m.group(3))))
            continue
        m = re.match(r'\s*(\w+)\s*=\s*([-+0-9.eE]+)\s*$', s)
        if m:
            p[m.group(1)] = float(m.group(2))
    p['probes'] = probes
    return p


def filters(kh, model):
    """連続(Λ = k²)の底面フィルタ F(kH)。β = H²/4 なので βk² = (kH)²/4。"""
    bk = kh ** 2 / 4.0
    return {'hydro': np.ones_like(kh), 'nh0': np.ones_like(kh), 'nh1raw': (1 - bk) / (1 + bk),
            'nh1': 1.0 / (1 + bk) ** 2, 'exact': 1.0 / np.cosh(kh)}[model]


# ---------------------------------------------------------------- 配置図(構成 1・3)
def setup():
    p = param(os.path.join(HERE, 'param.txt'))
    lx, ly, nx, ny = p['lx'], p['ly'], int(p['nx']), int(p['ny'])
    dx = lx / nx
    fig = F.plt.figure(figsize=(11.0, 6.0))
    gs = fig.add_gridspec(2, 3, height_ratios=[0.55, 1.2], width_ratios=[1.15, 0.8, 1.05], hspace=0.45, wspace=0.36)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[1, 2])

    # (a) 平面(y は 5 倍に引き伸ばして描く)
    ys = 5.0
    F.rect(a, 0, 0, lx, ly * ys, F.WATER)
    F.rect(a, XC - B, 0, 2 * B, ly * ys, F.GROUND, zorder=2)
    for xs, ysg in (([0, lx], [0, 0]), ([0, lx], [ly * ys, ly * ys]), ([0, 0], [0, ly * ys]), ([lx, lx], [0, ly * ys])):
        a.plot(xs, ysg, color=F.WALL, lw=2.4, solid_capstyle='butt', zorder=4)
    F.label(a, XC - B - 6, ly * ys * 0.25, T('隆起区間 |x − 500| < 20 m', 'uplift |x − 500| < 20 m'), ha='right', va='center')
    for k, (i, j) in enumerate(p['probes'], 1):
        F.probe(a, (i - 0.5) * dx, (j - 0.5) * (ly / ny) * ys, 'P%d' % k + (T('(判定)', ' (judged)') if k == C.PROBE else ''))
    F.label(a, 150, ly * ys * 0.5, T('水深 H = 10 m(平ら・摩擦なし)', 'depth H = 10 m (flat, no friction)'), ha='center', va='center')
    F.dim(a, (0, -28), (lx, -28), T('1000 m(800 セル、Δx = 1.25 m = H/8)', '1000 m (800 cells, Δx = 1.25 m = H/8)'))
    F.dim(a, (lx + 14, 0), (lx + 14, ly * ys), T('40 m\n32 セル', '40 m\n32 cells'), offset=(30, 0))
    F.note(a, lx, ly * ys + 10, T('四辺とも壁。y は 5 倍に拡大', 'walls on all four sides; y stretched 5×'), ha='right', va='bottom')
    a.set_xlim(-10, lx + 75)
    a.set_ylim(-48, ly * ys + 30)
    a.axis('off')
    a.set_title(T('(a) 平面(構成 1・3)', '(a) Plan (configurations 1 and 3)'))

    # (b) 隆起区間の縦断(隆起の後)
    xx = np.linspace(420, 580, 1601)
    zb = np.where(np.abs(xx - XC) < B, ZETA0, 0.0)
    F.section(b, xx, zb, np.full_like(xx, H) + zb, zmin=-1.6, cells=False)
    F.dim(b, (440, 0), (440, H), 'H = 10 m')
    b.annotate('', xy=(XC, ZETA0 + 0.05), xytext=(XC, 2.4), arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.2, mutation_scale=9))
    F.label(b, XC, 2.5, T('ζ₀ = 0.2 m を 1 s で持ち上げる\nz_b = ζ₀ r(t)、r = (1 − cos(πt/t_c))/2',
                          'raised by ζ₀ = 0.2 m in 1 s\nz_b = ζ₀ r(t), r = (1 − cos(πt/t_c))/2'), ha='center', va='bottom')
    F.dim(b, (XC - B, -0.8), (XC + B, -0.8), '2b = 40 m')
    b.set_xlim(420, 580)
    b.set_ylim(-1.6, 10.8)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 隆起区間の縦断(t ≥ 1 s)', '(b) Section across the uplift (t ≥ 1 s)'))
    F.grid(b)

    # (c) 隆起の時間関数 r(t)
    tt = np.linspace(0, 2.0, 401)
    r = np.where(tt < TC, 0.5 * (1 - np.cos(np.pi * tt / TC)), 1.0)
    c.plot(tt, r, color=F.SERIES[0], lw=1.4)
    F.note(c, 1.08, 0.45, T('t_c = 1 s\nb/√(gH) = 2 s より\n短い(衝撃的)', 't_c = 1 s,\nshorter than\nb/√(gH) = 2 s'),
           ha='left', va='center', color=F.TEXT, linespacing=1.4)
    c.set_xlim(0, 2.0)
    c.set_ylim(-0.05, 1.1)
    c.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    c.set_ylabel('r(t)')
    c.set_title(T('(c) 隆起の時間関数', '(c) Uplift time function'))
    F.grid(c)

    # (d) 隆起の波数スペクトルと、水面へ写すフィルタ F(kH)
    kh = np.linspace(0.0, 4.0, 801)
    spec = np.abs(np.sinc(kh * (B / H) / np.pi))
    d.fill_between(kh, 0, spec, color=F.WINDOW, lw=0, label=T('隆起のスペクトル |sin kb / kb|', 'uplift spectrum |sin kb / kb|'))
    d.plot(kh, filters(kh, 'hydro'), color=F.SERIES[1], lw=1.2, label=T('静水圧・NH 加速度項なし: 1', 'hydrostatic, NH without the term: 1'))
    d.plot(kh, filters(kh, 'nh1'), color=F.SERIES[0], lw=1.4, label=T('NH + 加速度項 1/(1 + βk²)²', 'NH + term 1/(1 + βk²)²'))
    d.plot(kh, filters(kh, 'nh1raw'), color=F.SERIES[2], lw=1.1, ls=(0, (4, 2)),
           label=T('素朴な源項 (1 − βk²)/(1 + βk²)', 'naive source (1 − βk²)/(1 + βk²)'))
    d.plot(kh, filters(kh, 'exact'), color=F.THEORY, lw=1.1, ls=(0, (1, 1.5)), label=T('厳密 1/cosh kH', 'exact 1/cosh kH'))
    d.axhline(0, color=F.TEXT2, lw=0.6)
    d.set_xlim(0, 4.0)
    d.set_ylim(-0.65, 2.0)
    d.set_xlabel('kH')
    d.set_ylabel(T('フィルタ F', 'filter F'))
    d.set_title(T('(d) 底面の動きを水面へ写すフィルタ', '(d) Filter from the bottom motion to the surface'))
    d.legend(loc='upper right', fontsize=6.5)
    F.grid(d)
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 配置図(構成 2: 海底地滑り)
def setup_landslide():
    p = param(os.path.join(HERE, 'param_ls_b.txt'))
    lx, ly, nx, ny = p['lx'], p['ly'], int(p['nx']), int(p['ny'])
    dx = lx / nx
    jc = p['probes'][0][1]                            # 中央の行(P1〜P5 の行。北から数える)
    z = np.loadtxt(os.path.join(HERE, 'z.txt'))
    s = np.loadtxt(os.path.join(HERE, 'submarine.txt'))
    xw = np.argmax(z[jc - 1] < 0) * dx                # 汀線
    margin = (1 + int(np.ceil(-2 * z.min() / dx))) * dx   # 開いた辺に沿って静水圧のまま残る縁の幅(辺のセル + 2H/Δx)
    fig, (a, b) = F.figure(1, 2, width=11.0, height=4.0, gridspec_kw=dict(width_ratios=[1.3, 1.0], wspace=0.2))
    xe = np.arange(nx + 1) * dx
    ye = np.arange(ny + 1) * dx
    zz = z[::-1, :]                                   # 行 0 = 南(y の小さい方)
    ss = s[::-1, :]
    from matplotlib.colors import ListedColormap
    a.pcolormesh(xe, ye, (zz < 0).astype(float), cmap=ListedColormap([F.GROUND, F.WATER]), shading='flat', zorder=1)
    a.pcolormesh(xe, ye, np.where(ss > 0, 1.0, np.nan), cmap=ListedColormap([F.HIGH]), shading='flat', zorder=2)
    xc = (np.arange(nx) + 0.5) * dx
    yc = (np.arange(ny) + 0.5) * dx
    cs = a.contour(xc, yc, zz, levels=[-30, -20, -10, 0, 20, 40, 60], colors=F.TEXT2, linewidths=0.6, zorder=3)
    a.clabel(cs, fmt='%d', fontsize=7)
    a.plot([0, 0], [0, ly], color=F.WALL, lw=2.4, zorder=4)
    for xs, ysg in (([lx, lx], [0, ly]), ([0, lx], [0, 0]), ([0, lx], [ly, ly])):
        a.plot(xs, ysg, color=F.FLOW, lw=1.4, ls=(0, (4, 2)), zorder=4)
    F.label(a, lx - 4, 6, T('東・南・北: 放射境界(破線)', 'east, south, north: radiation (dashed)'), ha='right', va='bottom')
    F.label(a, 6, ly - 6, T('西: 壁', 'west: wall'), ha='left', va='top')
    F.label(a, 255, ly / 2 + 34, T('土塊 19,110 m³', 'slide mass 19,110 m³'), ha='center', va='bottom')
    a.add_patch(F.plt.Rectangle((xw, margin), lx - margin - xw, ly - 2 * margin, fill=False, ec=F.TEXT, lw=1.2,
                                ls=(0, (5, 3)), zorder=5))
    F.label(a, lx - margin - 5, ly - margin - 5, T('非静水圧で解く範囲', 'solved non-hydrostatically'), ha='right', va='top')
    for k, (i, j) in enumerate(p['probes'], 1):
        F.probe(a, (i - 0.5) * dx, (ny - j + 0.5) * dx, 'P%d' % k)
    a.set_xlim(0, lx)
    a.set_ylim(0, ly)
    a.set_aspect('equal')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面(等高線は地盤高 m、灰は可動化する土塊)', '(a) Plan (contours: bed elevation in m; grey: the slide mass)'))

    # (b) 中央の行の縦断
    jr = ny - jc
    zr = zz[jr]
    sr = ss[jr]
    xs_, zs_ = F.steps(xc, zr)
    F.section(b, xs_, zs_, np.maximum(0.0, zs_), zmin=-45, cells=False)
    b.fill_between(F.steps(xc, zr)[0], F.steps(xc, zr)[1], F.steps(xc, zr + sr)[1], where=F.steps(xc, sr)[1] > 0,
                   color=F.HIGH, lw=0, zorder=3.6, label=T('土塊(t = 1 s に可動化)', 'slide mass (mobilised at t = 1 s)'))
    for k, (i, j) in enumerate(p['probes'], 1):
        if j != jc:
            continue
        xp = (i - 0.5) * dx
        b.plot([xp] * 2, [max(0.0, zr[i - 1]), max(0.0, zr[i - 1]) + 6], color=F.TEXT, lw=0.8, zorder=6)
        F.note(b, xp, max(0.0, zr[i - 1]) + 7, 'P%d' % k, ha='center', va='bottom', color=F.TEXT)
    F.label(b, 330, -20, T('湖(水深 40 m)', 'lake (depth 40 m)'), ha='left', va='center')
    F.label(b, 70, 30, T('斜面 tanθ = 0.4', 'slope tanθ = 0.4'), ha='left', va='center')
    b.set_xlim(0, lx)
    b.set_ylim(-45, 85)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 中央の行の縦断(Δx = 5 m)', '(b) Section along the centre row (Δx = 5 m)'))
    b.legend(loc='upper right')
    F.grid(b)
    F.save(fig, 'setup_landslide.webp')


# ---------------------------------------------------------------- 結果: 区間隆起と線形理論
def times(rdir):
    return {int(ln.split(',')[0]): float(ln.split(',')[2]) for ln in open(os.path.join(rdir, 'FILENUMBER.csv'))
            if not ln.startswith('#')}


def surf(rdir, t):
    tm = times(rdir)
    k = min(tm, key=lambda q: abs(tm[q] - t))
    return np.loadtxt(os.path.join(rdir, 'E%04d.txt' % k))[J] - H


def uplift():
    have = [c for c in CASES if os.path.isdir(os.path.join(HERE, c[0]))]
    th = {m: Theory(m) for m in ('hydro', 'nh0', 'nh1', 'exact')}
    xg = (np.arange(800) + 0.5) * 1.25
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.05], hspace=0.45, wspace=0.32)
    axs = [fig.add_subplot(gs[0, k]) for k in range(3)]
    d = fig.add_subplot(gs[1, :2])
    e = fig.add_subplot(gs[1, 2])

    for ax, t, xl in zip(axs, (1.0, 5.0, 20.0), (60, 120, 250)):
        for rdir, m, k, lab in have:
            ax.plot(xg - XC, surf(os.path.join(HERE, rdir), t), color=F.SERIES[k], lw=1.2, label='ENCflow ' + T(*lab))
            ax.plot(th[m].x - XC, th[m].surface(t), color=F.SERIES[k], lw=0.9, ls=(0, (4, 2)))
        ax.plot(th['exact'].x - XC, th['exact'].surface(t), color=F.THEORY, lw=0.9, ls=(0, (1, 1.5)))
        ax.set_xlim(-xl, xl)
        ax.set_xlabel('x − x_c (m)')
        ax.set_ylabel('η (m)')
        ax.set_title('(%s) t = %.0f s' % ('abc'[axs.index(ax)], t))
        F.grid(ax)
    axs[0].set_ylim(-0.03, 0.24)

    # (d) プローブ 3(セル i = 560 の中心 x = C.XP = 699.375 m)の水面: ENCflow(実線)と各モデルの線形理論(破線)
    tt = C.TT
    res = {}
    for rdir, m, k, lab in have:
        t, ee = C.probe(os.path.join(HERE, rdir))
        et = th[m].probe(C.XP, tt)
        d.plot(t, ee, color=F.SERIES[k], lw=1.2, label=T(*lab))
        d.plot(tt, et, color=F.SERIES[k], lw=0.9, ls=(0, (4, 2)))
        i, jj = int(np.argmax(ee)), int(np.argmax(et))
        res[m] = (ee[i], t[i], et[jj], tt[jj])
    ex = th['exact'].probe(C.XP, tt)
    d.plot(tt, ex, color=F.THEORY, lw=0.9, ls=(0, (1, 1.5)), label=T('厳密(線形ポテンシャル流)', 'exact (linear potential flow)'))
    d.plot([], [], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)), label=T('破線: 各モデルの線形理論(Theory.py)', 'dashed: linear theory of each model (Theory.py)'))
    d.set_xlim(15, 40)
    d.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    d.set_ylabel('η (m)')
    d.set_title(T('(d) P3(x = %.1f m)の水面' % C.XP, '(d) Surface at P3 (x = %.1f m)' % C.XP))
    d.legend(loc='upper right', fontsize=7)
    F.grid(d)

    # (e) 判定の値: 先頭波の最大水位の、各モデルの理論に対する比(許容の幅)と時刻の差
    rows = [(m, k, lab) for rdir, m, k, lab in have]
    yy = list(range(len(rows) + 1))[::-1]
    for (m, k, lab), y in zip(rows, yy):
        tol = TOL[m]
        F.rect(e, -tol * 100, y - 0.32, 2 * tol * 100, 0.64, F.BAND, zorder=0)
        r = res[m][0] / res[m][2]
        e.plot([(r - 1) * 100], [y], ls='none', marker='o', ms=6, color=F.SERIES[k], zorder=4)
        F.label(e, -6.3, y + 0.36, 'Δt = %+.2f s' % (res[m][1] - res[m][3]), ha='left', va='center')
    labels = [{'nh1': 'NH + ' + T('加速度項', 'term'), 'hydro': T('静水圧', 'hydrostatic'), 'nh0': T('NH 項なし', 'NH no term')}[m]
              for m, k, lab in rows]
    if 'nh1' in res and 'nh0' in res:
        enc = res['nh1'][0] / res['nh0'][0]
        thr = res['nh1'][2] / res['nh0'][2]
        y = yy[-1]
        F.rect(e, -C.EFFECT_TOL * 100, y - 0.32, 2 * C.EFFECT_TOL * 100, 0.64, F.BAND, zorder=0)
        e.plot([(enc / thr - 1) * 100], [y], ls='none', marker='D', ms=5.5, color=F.TEXT, zorder=4)
        F.label(e, -6.3, y + 0.36, T('理論の比 %.4f' % thr, 'theory %.4f' % thr), ha='left', va='center')
        labels.append(T('効果の比', 'effect ratio'))
    e.axvline(0, color=F.TEXT2, lw=0.6)
    e.set_yticks(yy[:len(labels)])
    e.set_yticklabels(labels)
    e.set_xlim(-6.5, 6.5)
    e.set_ylim(-0.6, len(rows) + 0.75)
    e.set_xlabel(T('理論に対する差 (%)(灰: 許容)', 'difference from the theory (%) (grey: tolerance)'))
    e.set_title(T('(e) 判定の値(Check_nhbottom.py)', '(e) Judged values (Check_nhbottom.py)'))
    F.grid(e, axis='x')
    F.save(fig, 'uplift.webp')

    je = int(np.argmax(ex))
    print('| Case | η_max ENCflow (m) | t (s) | η_max theory (m) | t (s) | ENC/theory | theory/exact |')
    for rdir, m, k, lab in have:
        e1, t1, e2, t2 = res[m]
        print('| %s | %.4f | %.2f | %.4f | %.2f | %.3f | %.3f |' % (lab[1], e1, t1, e2, t2, e1 / e2, e2 / ex[je]))
    print('| exact | — | — | %.4f | %.2f | — | 1 |' % (ex[je], tt[je]))
    if 'nh1' in res and 'nh0' in res:
        print('effect: ENC %.4f, theory %.4f, ratio %.4f; NH+term vs exact %+.1f %%, NH no term vs exact %+.1f %%, hydro vs exact %s'
              % (enc, thr, enc / thr, (res['nh1'][0] / ex[je] - 1) * 100, (res['nh0'][0] / ex[je] - 1) * 100,
                 ('%+.1f %%' % ((res['hydro'][0] / ex[je] - 1) * 100)) if 'hydro' in res else '-'))
    missing = [c[0] for c in CASES if not os.path.isdir(os.path.join(HERE, c[0]))]
    if missing:
        print('note: %s not found, so those series are not drawn (see "How to run" in the README; ./Run_theory.sh)' % ', '.join(missing))


# ---------------------------------------------------------------- 結果: 判定する Log.txt の値
COLS = ['S', 'Runge', 'ex_flux', 'Cn_max', 'h_max', 'V_max', 'Q_max']   # Log.txt のトークン 3〜9
# reference との比べ方(計算ごとの ULP と、比べない列の番号)。./Run.sh は Compare_ref.sh の既定(差 0 だけが合格、除く列なし)。
# ./Run_bm.sh だけは ULP=1 SKIPCOLS=4(隆起の与え方が違う別の計算を、ドライバの reference と比べるため)
RULES = {'result': (0, ()), 'result_bm': (1, (4,))}


def read_log(path):
    """Log.txt の時刻の行 → (時刻 s の配列、トークンの並び)。"""
    t, toks = [], []
    for ln in open(path):
        q = ln.split()
        if len(q) < 9 or ':' not in q[0]:
            continue
        hh, mm, ss = q[0].split(':')
        t.append(int(hh) * 3600 + int(mm) * 60 + float(ss))
        toks.append(q)
    return np.array(t), toks


def quantum(s):
    """Compare_ref.sh の tokquantum: 印字の最終桁 1 つ分の大きさ。"""
    s = s.rstrip('%').lower().replace('d', 'e')
    mant, _, ex = s.partition('e')
    d = len(mant) - mant.index('.') - 1 if '.' in mant else 0
    return 10.0 ** ((int(ex) if ex else 0) - d)


def nquanta(a, b):
    """Compare_ref.sh と同じ: 差を細かい方の量子で割って四捨五入した整数。"""
    x, y = a.rstrip('%'), b.rstrip('%')
    return int(abs(float(x) - float(y)) / min(quantum(x), quantum(y)) + 0.5)


def result_log():
    from matplotlib.patches import Patch
    tr, ref = read_log(os.path.join(HERE, 'reference', 'Log.txt'))
    runs = [('result', 0, T('計算(./Run.sh)', 'run (./Run.sh)'))]
    if os.path.isfile(os.path.join(HERE, 'result_bm', 'Log.txt')):
        runs.append(('result_bm', 1, T('fn_bedmotion(./Run_bm.sh)', 'fn_bedmotion (./Run_bm.sh)')))
    logs = {r: read_log(os.path.join(HERE, r, 'Log.txt')) for r, k, lab in runs}
    fig, (a, b, c) = F.figure(1, 3, width=11.0, height=3.6, gridspec_kw=dict(width_ratios=[1.0, 1.0, 0.8], wspace=0.38))

    def col(toks, i):
        return np.array([float(q[i].rstrip('%')) for q in toks])

    for ax, i, ylab, title in ((a, 6, 'h_max (m)', T('(a) 最大水深 h_max', '(a) Largest depth h_max')),
                               (b, 8, 'Q_max (m²/s)', T('(b) 最大単位幅流量 Q_max', '(b) Largest unit discharge Q_max'))):
        ax.plot(tr, col(ref, i), ls='none', marker='o', ms=5.0, mfc='none', mec=F.TEXT2, mew=0.8, label='reference')
        for r, k, lab in runs:
            t, toks = logs[r]
            ax.plot(t, col(toks, i), ls='-' if k == 0 else (0, (4, 2)), lw=1.0, color=F.SERIES[k], label=lab)
        ax.set_xlim(0, 40)
        ax.set_xlabel(T('時刻 t (s)', 'time t (s)'))
        ax.set_ylabel(ylab)
        ax.set_title(title)
        ax.legend(loc='upper right', fontsize=7)
        F.grid(ax)

    # (c) 列ごとの reference との差の最大(最終桁の数)。灰色の帯は計算ごとの許容(0 から RULES の ULP まで)で、
    #     その計算が比べない列には帯を付けず、点を白抜きで描く。凡例は行の下の空きに置く(ylim の下端を広げてある)
    yy = np.arange(len(COLS))[::-1]
    out = {}
    for n, (r, k, lab) in enumerate(runs):
        ulp, skip = RULES[r]
        t, toks = logs[r]
        ys = yy + (0.15 if n == 0 else -0.15) * (len(runs) > 1)
        worst = np.array([max(nquanta(x[i], y[i]) for x, y in zip(toks, ref)) for i in range(2, 2 + len(COLS))])
        ok = np.array([(i + 1) not in skip for i in range(2, 2 + len(COLS))])
        for y in ys[ok]:
            F.rect(c, -0.5, y - 0.15, ulp + 1.0, 0.3, F.BAND, zorder=0)
        c.scatter(worst[ok], ys[ok], s=26, color=F.SERIES[k], zorder=4, label=lab)
        c.scatter(worst[~ok], ys[~ok], s=26, facecolors='white', edgecolors=F.SERIES[k], zorder=4)
        for w, y in zip(worst[~ok], ys[~ok]):
            F.note(c, w + 0.2, y, T('比べない', 'not compared'), ha='left', va='center')
        F.note(c, ulp + 0.6, ys[0], 'ULP = %d' % ulp, ha='left', va='center')
        out[r] = (dict(zip(COLS, worst)), ulp, [COLS[i - 3] for i in skip])
    c.set_yticks(yy)
    c.set_yticklabels(COLS)
    c.set_xlim(-0.5, 3.5)
    c.set_xticks([0, 1, 2, 3])
    c.set_ylim(-1.9, len(COLS) - 0.3)
    c.set_xlabel(T('最大の差(最終桁の数)', 'largest difference (last digits)'))
    c.set_title(T('(c) reference との差', '(c) Difference from reference'))
    hs, labs = c.get_legend_handles_labels()
    c.legend(hs + [Patch(fc=F.BAND, ec='none')], labs + [T('許容', 'tolerance')], loc='lower right', fontsize=6.5)
    F.grid(c, axis='x')
    F.save(fig, 'result_log.webp')
    for r, (w, ulp, skipped) in out.items():
        t, toks = logs[r]
        nd = {name: sum(1 for x, y in zip(toks, ref) if nquanta(x[i], y[i]) > 0) for i, name in enumerate(COLS, 2)}
        print('%s: rows %d (reference %d); ULP = %d, columns not compared %s; worst quanta %s; rows whose value differs %s'
              % (r, len(toks), len(ref), ulp, skipped or '-', {q: int(v) for q, v in w.items()}, {q: v for q, v in nd.items() if v} or '-'))


if __name__ == '__main__':
    setup()
    setup_landslide()
    if os.path.isdir(os.path.join(HERE, 'result')):
        uplift()
        result_log()
    else:
        print('result/ not found; run ./Run.sh first (only the setup figures were drawn)')
    if all(os.path.isdir(os.path.join(HERE, 'result_ls_' + s)) for s in ('h', 'n', 'b')):
        import Landslide
        Landslide.main()
    else:
        print('result_ls_h, result_ls_n or result_ls_b not found, so landslide.webp is not drawn (see "How to run" in the README)')
