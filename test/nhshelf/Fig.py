#!/usr/bin/env python3
"""test/nhshelf の図: 棚に乗り上げる孤立波のソリトン分裂。

  python3 Fig.py        → figs/setup.webp(配置)・figs/fission.webp(分裂)・figs/result_log.webp(判定する Log.txt)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt、地形の式(Fission.py の z_of = src/user_geoinfo.f90 の shelf_slope)、孤立波の式
(src/user_initial.f90 の solitary_profile: x0 = 50 m)から描く。fission.webp は ./Run.sh の結果(result/。
非静水圧、底面勾配項あり、エッジ水深は両側平均)の水深分布の中央行とプローブを読み、比較の構成の結果
result_v1/(./encflow param_v1.txt。勾配項なし)、result_h/(./encflow param_h.txt。静水圧)、result_hc1/・
result_hc2/(param.txt の f_hcap_upwind を 1・2 にした計算。作り方は README の「実行」の節)があれば重ねる
(なければその系列を描かない)。
理論は KdV のソリトン分裂(棚の上の波の数と高さ)と Green の法則。result_log.webp は result/Log.txt を
reference/Log.txt と比べる(Compare_ref.sh と同じ、印字の最終桁を単位にした差。全列を比べ、差 0 だけが合格)。
計算本体の外。numpy・matplotlib。
"""
import glob
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from Fission import z_of, H1, H2, A0  # noqa: E402

G = 9.8                                  # 重力加速度(ENCflow の既定 gg)
X0 = 50.0                                # 孤立波の初期の波頂(solitary_profile と対)
XS1, XS2 = 120.0, 130.0                  # 斜面の区間(shelf_slope と対)
RUNS = [('result', 0, '-', T('非静水圧、勾配項あり(param.txt)', 'NH with slope terms (param.txt)')),
        ('result_h', 1, '-', T('静水圧(param_h.txt)', 'hydrostatic (param_h.txt)')),
        ('result_v1', 2, (0, (4, 2)), T('非静水圧、勾配項なし(param_v1.txt)', 'NH without slope terms (param_v1.txt)')),
        ('result_hc1', 3, '-', T('非静水圧、エッジ水深を上流側水深で頭打ち(f_hcap_upwind = 1)',
                                 'NH, edge depth capped by the upwind depth (f_hcap_upwind = 1)')),
        ('result_hc2', 4, (0, (1, 1.5)), T('非静水圧、エッジ水深が上流側水深(f_hcap_upwind = 2)',
                                          'NH, edge depth = upwind depth (f_hcap_upwind = 2)'))]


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


def solitary(x, a=A0, h=H1):
    """孤立波 η = a sech²(k(x − x0))、k = √(3a/(4H³))。"""
    k = np.sqrt(3 * a / (4 * h ** 3))
    return a / np.cosh(k * (x - X0)) ** 2


def kdv_fission(a1=A0, h1=H1, h2=H2):
    """KdV の逆散乱: 棚の上の固有値 s(s(s+1) = 2(h1/h2)^(9/4))、波の数 N と高さ a_n = a1 (h2/h1)² (s − n)²。"""
    s = 0.5 * (-1.0 + np.sqrt(1.0 + 8.0 * (h1 / h2) ** 2.25))
    n = np.arange(int(np.ceil(s)))
    return s, a1 * (h2 / h1) ** 2 * (s - n) ** 2


GREEN = A0 * (H1 / H2) ** 0.25           # Green の法則で棚に移った波の高さ


# ---------------------------------------------------------------- 結果の読み込み
def file_times(rdir):
    out = {}
    for ln in open(os.path.join(rdir, 'FILENUMBER.csv')):
        if ln.startswith('#'):
            continue
        c = ln.split(',')
        out[int(c[0])] = float(c[2])
    return out


def profiles(rdir):
    """(時刻, 中央行の η = h + z − H1) の並び(9998・9999 と時刻のない番号を除く)。"""
    times = file_times(rdir)
    out = []
    for f in sorted(glob.glob(os.path.join(rdir, 'H[0-9][0-9][0-9][0-9].txt'))):
        k = int(os.path.basename(f)[1:5])
        if k >= 9998 or k not in times:
            continue
        a = np.loadtxt(f)
        h = a[a.shape[0] // 2, :]
        x = (np.arange(len(h)) + 0.5) * 0.25
        out.append((times[k], x, h + z_of(x) - H1))
    return out


def crests(x, eta, xmin=135.0, thr=0.1 * A0, merge=2.0):
    """棚の上(x > 135 m)の極大(η > 0.1 a0、2 m 以内は高い方に統合)→ 位置と高さ(東から)。Fission.py と同じ。"""
    pk = [i for i in range(1, len(eta) - 1) if x[i] > xmin and eta[i] > thr and eta[i] >= eta[i - 1] and eta[i] > eta[i + 1]]
    merged = []
    for i in pk:
        if merged and x[i] - x[merged[-1]] < merge:
            if eta[i] > eta[merged[-1]]:
                merged[-1] = i
        else:
            merged.append(i)
    return [(x[i], eta[i]) for i in merged[::-1]]


def lead(x, eta, thr=0.01):
    """最前の極大(η > 0.01 m)の位置と高さ。"""
    pk = [i for i in range(1, len(eta) - 1) if eta[i] > thr and eta[i] >= eta[i - 1] and eta[i] > eta[i + 1]]
    return (x[pk[-1]], eta[pk[-1]]) if pk else (np.nan, np.nan)


def probe(rdir, k):
    d = np.loadtxt(os.path.join(rdir, 'probes', 'probe%04d.csv' % k), delimiter=',', comments='#')
    return d[:, 0] * 3600.0, d[:, 2] + d[:, 3] - H1


# ---------------------------------------------------------------- 配置図
def setup():
    p = param(os.path.join(HERE, 'param.txt'))
    lx, ly, nx, ny = p['lx'], p['ly'], int(p['nx']), int(p['ny'])
    dx = lx / nx
    xc = (np.arange(nx) + 0.5) * dx
    fig = F.plt.figure(figsize=(11.0, 5.8))
    gs = fig.add_gridspec(2, 3, height_ratios=[0.6, 1.25], width_ratios=[1.0, 1.0, 0.9], hspace=0.42, wspace=0.34)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, :2])
    c = fig.add_subplot(gs[1, 2])

    # (a) 平面(y は 10 倍に引き伸ばして描く)
    ys = 10.0
    F.rect(a, 0, 0, lx, ly * ys, F.WATER)
    F.rect(a, XS1, 0, XS2 - XS1, ly * ys, F.GROUND, zorder=2)
    F.rect(a, XS2, 0, lx - XS2, ly * ys, F.WATER, zorder=2, alpha=0.55, ec='none')
    for xs, ysg in (([0, lx], [0, 0]), ([0, lx], [ly * ys, ly * ys]), ([0, 0], [0, ly * ys]), ([lx, lx], [0, ly * ys])):
        a.plot(xs, ysg, color=F.WALL, lw=2.4, solid_capstyle='butt', zorder=4)
    F.label(a, 85, ly * ys * 0.80, T('水深 H₁ = 1 m', 'depth H₁ = 1 m'), ha='center', va='center')
    F.label(a, 255, ly * ys * 0.80, T('棚 水深 H₂ = 0.5 m', 'shelf, depth H₂ = 0.5 m'), ha='center', va='center')
    F.label(a, XS2 + 2, ly * ys * 0.22, T('斜面 1:20(x = 120〜130 m)', 'slope 1:20 (x = 120–130 m)'), ha='left', va='center')
    a.plot([X0, X0], [0, ly * ys], color=F.WATER_LINE, lw=2.0, zorder=3)
    F.arrow(a, (X0 + 3, ly * ys * 0.22), (X0 + 40, ly * ys * 0.22), color=F.FLOW)
    F.label(a, X0 - 3, ly * ys * 0.22, T('孤立波の波頂\nx₀ = 50 m', 'solitary-wave\ncrest x₀ = 50 m'), ha='right', va='center')
    for k, (i, j) in enumerate(p['probes'], 1):
        F.probe(a, (i - 0.5) * dx, (j - 0.5) * (ly / ny) * ys, 'P%d' % k)
    F.dim(a, (0, -14), (lx, -14), T('400 m(1600 セル、Δx = 0.25 m)', '400 m (1600 cells, Δx = 0.25 m)'))
    F.dim(a, (lx + 9, 0), (lx + 9, ly * ys), T('8 m\n32 セル', '8 m\n32 cells'), offset=(17, 0))
    F.note(a, lx, ly * ys + 6, T('四辺とも壁(閉じた水路)。y は 10 倍に拡大', 'walls on all four sides (closed channel); y stretched 10×'),
           ha='right', va='bottom')
    a.set_xlim(-8, lx + 40)
    a.set_ylim(-24, ly * ys + 14)
    a.axis('off')
    a.set_title(T('(a) 平面', '(a) Plan'))

    # (b) 縦断(初期)
    z = z_of(xc)
    F.section(b, xc, z, H1 + solitary(xc), zmin=-0.12, cells=False)
    F.dim(b, (25, 0), (25, H1), 'H₁ = 1 m')
    F.dim(b, (370, 0.5), (370, H1), 'H₂ = 0.5 m')
    F.dim(b, (X0 + 14, H1), (X0 + 14, H1 + A0), 'a = 0.1 m', offset=(24, 0))
    F.label(b, 133, 0.30, T('斜面 1:20(10 m で 0.5 m 上がる)', 'slope 1:20 (rises 0.5 m over 10 m)'), ha='left', va='center')
    F.label(b, 225, 0.76, T('孤立波 η = a sech²(k(x − x₀))、k = √(3a/(4H₁³))\n'
                            '流速 u = cη/(H₁ + η)、c = √(g(H₁ + a)) = %.2f m/s' % np.sqrt(G * (H1 + A0)),
                            'solitary wave η = a sech²(k(x − x₀)), k = √(3a/(4H₁³))\n'
                            'velocity u = cη/(H₁ + η), c = √(g(H₁ + a)) = %.2f m/s' % np.sqrt(G * (H1 + A0))),
            ha='center', va='center', linespacing=1.5)
    for k, (i, j) in enumerate(p['probes'], 1):
        b.plot([(i - 0.5) * dx] * 2, [1.0, 1.05], color=F.TEXT, lw=0.8, zorder=6)
        F.note(b, (i - 0.5) * dx + 2, 1.06, 'P%d' % k, ha='left', va='bottom', color=F.TEXT)
    b.set_xlim(0, lx)
    b.set_ylim(-0.12, 1.25)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 縦断(t = 0)', '(b) Longitudinal section (t = 0)'))
    F.grid(b)

    # (c) 格子と波の幅: 入射の孤立波(水深 1 m)と、棚の上の KdV の先頭の波(水深 0.5 m)をセル中心の値の階段で描く
    s_, amp = kdv_fission()
    xr = (np.arange(-24, 24) + 0.5) * dx
    for k, (aa, hh, lab) in enumerate(((A0, H1, T('入射 a = 0.1 m(水深 1 m)', 'incident, a = 0.1 m, depth 1 m')),
                                       (amp[0], H2, T('棚の先頭(KdV)%.3f m(水深 0.5 m)' % amp[0],
                                                      'KdV leader, %.3f m, depth 0.5 m' % amp[0])))):
        kk = np.sqrt(3 * aa / (4 * hh ** 3))
        xs, vs = F.steps(xr, 1.0 / np.cosh(kk * xr) ** 2)
        c.plot(xs, vs, color=F.SERIES[k], lw=1.2, label=lab)
        hw = np.arccosh(np.sqrt(2.0)) / kk
        print('half width at half maximum: %.2f m = %.1f cells (%s)' % (hw, hw / dx, 'incident' if k == 0 else 'shelf leader'))
    c.set_xlim(-6, 6)
    c.set_ylim(-0.03, 1.36)
    c.set_xlabel(T('波頂からの距離 (m)\n1 段 = 1 セル(Δx = 0.25 m)', 'distance from the crest (m)\none step = one cell (Δx = 0.25 m)'))
    c.set_ylabel(T('η / 波の高さ', 'η / wave height'))
    c.set_title(T('(c) 格子と波の幅', '(c) The grid and the wave width'))
    c.legend(loc='upper left', fontsize=7)
    F.grid(c)
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果: 分裂
def fission():
    have = [r for r in RUNS if os.path.isdir(os.path.join(HERE, r[0]))]
    data = {d: profiles(os.path.join(HERE, d)) for d, *_ in have}
    s, amp = kdv_fission()
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.25, 1.0], width_ratios=[1.05, 1.0, 1.0], hspace=0.42, wspace=0.34)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[1, 2])

    # (a) 非静水圧(param.txt)の η/a0 を 20 s ごとに縦にずらす
    a.axvspan(XS1, XS2, color=F.WINDOW, lw=0, zorder=0)
    shown = [q for q in data['result'] if abs(q[0] / 20.0 - round(q[0] / 20.0)) < 1e-6]
    for n, (t, x, eta) in enumerate(shown):
        off = -1.25 * n
        a.axhline(off, color=F.GRID, lw=0.6, zorder=0)
        a.plot(x, eta / A0 + off, color=F.SERIES[0], lw=1.0)
        F.note(a, 2, off + 0.2, 't = %.0f s' % t, ha='left', va='bottom', color=F.TEXT)
    F.note(a, (XS1 + XS2) / 2, 1.35, T('斜面', 'slope'), ha='center', va='bottom', color=F.TEXT)
    a.set_xlim(0, 400)
    a.set_ylim(-1.25 * (len(shown) - 1) - 0.5, 1.75)
    a.set_yticks([0, 1])
    a.set_xlabel('x (m)')
    a.set_ylabel(T('η / a₀(20 s ごとに 1.25 ずつ下げる)', 'η / a₀ (shifted down by 1.25 every 20 s)'))
    a.set_title(T('(a) 非静水圧(param.txt)の中央行の水面。斜面を越えると先頭の波と後ろの列に分かれる',
                  '(a) Surface along the centre row, NH (param.txt): past the slope the wave splits into a leader and a train'))

    # (b) 最終時刻の棚の上の水面(3 構成)と、KdV の分裂の波の高さ
    for dname, k, ls, lab in have:
        t, x, eta = data[dname][-1]
        b.plot(x, eta, color=F.SERIES[k], lw=1.1, ls=ls, label=lab)
    for n, an in enumerate(amp):
        b.axhline(an, color=F.THEORY, lw=0.8, ls=(0, (4, 2)), zorder=1)
        F.note(b, 301, an + 0.002, T('KdV の %d 番目' % (n + 1), 'KdV no. %d' % (n + 1)), ha='left', va='bottom')
    b.set_xlim(300, 400)
    b.set_ylim(-0.03, 0.235)
    b.set_xlabel('x (m)')
    b.set_ylabel('η (m)')
    b.set_title(T('(b) t = %.0f s の棚の上の水面' % data['result'][-1][0], '(b) Surface on the shelf at t = %.0f s' % data['result'][-1][0]))
    hs, ls_ = b.get_legend_handles_labels()
    fig.legend(hs, ls_, loc='upper center', bbox_to_anchor=(0.5, 0.0), ncol=2, fontsize=8, frameon=False)
    F.grid(b)

    # (c) 先頭の山の高さ(出力ごと)と位置
    c.axvspan(XS1, XS2, color=F.WINDOW, lw=0, zorder=0)
    c.axhline(amp[0], color=F.THEORY, lw=1.0, ls='-', label=T('KdV の先頭の波 %.3f m' % amp[0], 'KdV leading soliton %.3f m' % amp[0]))
    c.axhline(GREEN, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('Green の法則 %.3f m' % GREEN, "Green's law %.3f m" % GREEN))
    c.axhline(A0, color=F.THEORY, lw=0.8, ls=(0, (1, 2)), label=T('入射 a₀ = %.1f m' % A0, 'incident a₀ = %.1f m' % A0))
    for dname, k, ls, lab in have:
        pts = np.array([lead(x, eta) for t, x, eta in data[dname]])
        c.plot(pts[:, 0], pts[:, 1], color=F.SERIES[k], lw=1.0, ls=ls, marker='o', ms=3.2, mec='white', mew=0.5)
    c.set_xlim(40, 400)
    c.set_ylim(0.0, 0.235)
    c.set_xlabel(T('先頭の山の位置 (m)(10 s ごと)', 'position of the leading crest (m) (every 10 s)'))
    c.set_ylabel(T('先頭の山の高さ η (m)', 'height of the leading crest η (m)'))
    c.set_title(T('(c) 先頭の山の高さ', '(c) Height of the leading crest'))
    c.legend(loc='lower left', fontsize=7)
    F.grid(c)

    # (d) P1(斜面の手前)の水面: 入射波と、斜面からの反射波
    for dname, k, ls, lab in have:
        t, e = probe(os.path.join(HERE, dname), 1)
        d.plot(t, e * 1000.0, color=F.SERIES[k], lw=1.0, ls=ls)
    d.set_xlim(0, 120)
    d.set_ylim(-4, 12)
    d.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    d.set_ylabel('η (mm)')
    d.set_title(T('(d) P1(x = 110 m)の水面', '(d) Surface at P1 (x = 110 m)'))
    F.note(d, 23, 11.3, T('入射波(100 mm。上は切れている)', 'incident wave (100 mm; clipped)'), ha='left', va='top')
    F.note(d, 26, 7.0, T('斜面からの反射', 'reflection\nfrom the slope'), ha='left', va='bottom')
    F.note(d, 92, 7.0, T('西の壁で\n返った反射', 'the reflection\nback from the\nwest wall'), ha='center', va='bottom')
    F.grid(d)
    F.save(fig, 'fission.webp')

    print('KdV fission: s = %.4f, N = %d, a_n = %s m; Green a2 = %.4f m' % (s, len(amp), np.round(amp, 4), GREEN))
    for dname, k, ls, lab in have:
        t, x, eta = data[dname][-1]
        cr = crests(x, eta)
        pts = np.array([lead(x, eta) for t, x, eta in data[dname]])
        i = np.nanargmax(pts[:, 1])
        tp, ep = probe(os.path.join(HERE, dname), 1)
        refl = ep[(tp >= 22.0) & (tp < 40.0)].max()
        print('%-10s t = %.0f s: %d crests on the shelf %s; leading crest max %.4f m at x = %.1f m; '
              'P1 reflection (22-40 s) %.4f m; probe maxima %s'
              % (dname, t, len(cr), [(round(float(xx), 2), round(float(ee), 4)) for xx, ee in cr], pts[i, 1], pts[i, 0], refl,
                 [round(float(probe(os.path.join(HERE, dname), kk)[1].max()), 4) for kk in (1, 2, 3)]))
    missing = [r[0] for r in RUNS if not os.path.isdir(os.path.join(HERE, r[0]))]
    if missing:
        print('note: %s not found, so those series are not drawn (see "How to run" in the README)' % ', '.join(missing))


# ---------------------------------------------------------------- 結果: 判定する Log.txt の値
COLS = ['S', 'Runge', 'ex_flux', 'Cn_max', 'h_max', 'V_max', 'Q_max']   # Log.txt のトークン 3〜9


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


def result_log(ulp=0, skip=()):
    """ulp・skip は Compare_ref.sh の既定(Run.sh は変えない): 差 0 だけが合格、除く列なし。"""
    t, run = read_log(os.path.join(HERE, 'result', 'Log.txt'))
    tr, ref = read_log(os.path.join(HERE, 'reference', 'Log.txt'))
    fig, (a, b, c) = F.figure(1, 3, width=11.0, height=3.6, gridspec_kw=dict(width_ratios=[1.0, 1.0, 0.8], wspace=0.38))

    def col(toks, i):
        return np.array([float(q[i].rstrip('%')) for q in toks])

    for ax, i, ylab, title in ((a, 6, 'h_max (m)', T('(a) 最大水深 h_max', '(a) Largest depth h_max')),
                               (b, 7, 'V_max (m/s)', T('(b) 最大流速 V_max', '(b) Largest velocity V_max'))):
        ax.plot(tr, col(ref, i), ls='none', marker='o', ms=5.0, mfc='none', mec=F.TEXT2, mew=0.8, label='reference')
        ax.plot(t, col(run, i), ls='-', lw=1.0, color=F.SERIES[0], label=T('計算', 'run'))
        ax.axvspan(t[0], t[0], color='none')
        ax.set_xlim(0, 120)
        ax.set_xlabel(T('時刻 t (s)', 'time t (s)'))
        ax.set_ylabel(ylab)
        ax.set_title(title)
        ax.legend(loc='lower left' if i == 6 else 'lower right')
        F.grid(ax)
    F.note(a, 73, 1.05, T('t ≳ 25 s は水深 1 m の側の水深\n(反射波を含む)。棚の上の波\n(水深 0.5 m)は h_max に出ない',
                          't ≳ 25 s: depth on the 1 m side\n(with the reflection); the wave on\nthe 0.5 m shelf is not in h_max'),
           ha='center', va='center')

    # (c) 列ごとの reference との差の最大(最終桁の数)
    worst = []
    for k, name in enumerate(COLS):
        i = k + 2
        if (i + 1) in skip:
            worst.append(np.nan)
            continue
        worst.append(max(nquanta(x[i], y[i]) for x, y in zip(run, ref)))
    yy = np.arange(len(COLS))[::-1]
    F.band(c, -0.5, ulp + 0.5, axis='x', label=T('許容(差 0 だけ。ULP = %d)' % ulp, 'tolerance (no difference; ULP = %d)' % ulp))
    ok = np.isfinite(worst)
    c.scatter(np.array(worst)[ok], yy[ok], s=28, color=F.SERIES[0], zorder=4, label=T('計算', 'run'))
    for w, y in zip(worst, yy):
        if not np.isfinite(w):
            F.note(c, 0.0, y, T('判定しない', 'not judged'), ha='left', va='center')
    c.set_yticks(yy)
    c.set_yticklabels(COLS)
    c.set_xlim(-0.5, 3.5)
    c.set_xticks([0, 1, 2, 3])
    c.set_ylim(-0.7, len(COLS) - 0.3)
    c.set_xlabel(T('最大の差(最終桁の数)', 'largest difference (last digits)'))
    c.set_title(T('(c) reference との差', '(c) Difference from reference'))
    F.note(c, ulp + 0.6, yy[0], T('灰色の帯 = 許容\n(差 0 だけ。ULP = %d)' % ulp, 'grey band = tolerance\n(no difference; ULP = %d)' % ulp),
           ha='left', va='center')
    F.grid(c, axis='x')
    F.save(fig, 'result_log.webp')
    s = col(run, 2)
    print('Log rows: run %d, reference %d; worst quanta %s; S min/max %.14f / %.14f'
          % (len(run), len(ref), dict(zip(COLS, worst)), s.min(), s.max()))


if __name__ == '__main__':
    setup()
    if os.path.isdir(os.path.join(HERE, 'result')):
        fission()
        result_log()
    else:
        print('result/ is missing; run ./Run.sh first (only the setup figure was drawn)')
