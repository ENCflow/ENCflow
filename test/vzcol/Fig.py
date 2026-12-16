#!/usr/bin/env python3
"""test/vzcol の図: VZ の共有参照柱 1 本(Richards 式・小杉式・区画の読み出し)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)・figs/result_checks.webp(判定の値)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param*.txt と data_vzcol/ の土層厚)から描く。結果図は ./Run.sh の結果(result・result_fixed・
result_hydro)を読む。判定の値の図は、検定(Check_vzcol.py)の関数をそのまま回し、表示する値と同じ値を
許容で割って並べる。
"""
import contextlib
import io
import os
import re
import sys

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_vzcol as C  # noqa: E402

H = 3600.0
MMH = 3.6e6                     # m/s → mm/h


def path(*p):
    return os.path.join(HERE, *p)


def nml(fname, key):
    """param ファイルの「key = 値, 値, ...」を数値の並びで返す(! 以降の注記は除く)。"""
    pat = re.compile(r'\s*' + re.escape(key) + r'\s*=\s*(.*)')
    with open(path(fname), encoding='utf-8') as f:
        for line in f:
            m = pat.match(line.split('!')[0])
            if m:
                return [float(v) for v in m.group(1).replace(',', ' ').split()]
    return None


def raster(fname):
    with open(path('data_vzcol', fname)) as f:
        return np.array([[float(v) for v in line.split()] for line in f if line.split()])


def rain_table(fname):
    rows, k = [], 1
    while True:
        v = nml(fname, 'prval(1:2,%d)' % k)
        if v is None:
            return rows
        rows.append(v)
        k += 1


def rain_steps(table, tmax_min):
    """降雨表を 1 分ごとの更新(線形補間の値をその 1 分のあいだ使う)で階段にする(mm/h)。"""
    tm = np.arange(0, tmax_min + 1)
    tt, rr = [r[0] for r in table], [r[1] for r in table]
    return tm, np.interp(tm, tt, rr)


def psi_of_k(k):
    """K(ψ) = k となる ψ(二分法。初期の一様 ψ0 は K(ψ0) = q0)。"""
    lo, hi = -50.0, -1e-9
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if C.kosugi(mid)[1] < k:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def quadrature(z, L, q):
    """固定圧下端の定常解 dψ/dζ = 1 − q/K(ψ)、ψ(L) = 0 を、Check_vzcol.py と同じ RK4(400 歩)で z まで積分する。"""
    def f(p):
        return 1.0 - q / C.kosugi(min(p, 0.0))[1]
    n = 400
    h = (z - L) / n
    p = 0.0
    for _ in range(n):
        k1 = f(p)
        k2 = f(p + 0.5 * h * k1)
        k3 = f(p + 0.5 * h * k2)
        k4 = f(p + h * k3)
        p += h * (k1 + 2 * k2 + 2 * k3 + k4) / 6.0
    return p


def prof(rdir, k=1):
    return np.array(C.read_prof(path(rdir, 'vzprof_1_%04d.csv' % k)))


# ---------------------------------------------------------------- 配置図
def setup():
    fig = F.plt.figure(figsize=(11.0, 6.8))
    gs = fig.add_gridspec(2, 3, width_ratios=[0.78, 1.5, 1.35], height_ratios=[1, 1],
                          hspace=0.42, wspace=0.26)
    a = fig.add_subplot(gs[:, 0])
    b = fig.add_subplot(gs[:, 1])
    c = fig.add_subplot(gs[0, 2])
    d = fig.add_subplot(gs[1, 2])

    sd = raster('sd.txt')
    sd0 = raster('sd_zero.txt')
    ny, nx = sd.shape
    dx = nml('param.txt', 'dx')[0]

    # (a) 平面: 土層厚(行 1 が北 = 上)
    cmap = LinearSegmentedColormap.from_list('sd', ['#f7f4ee', '#b3a995'])
    for j in range(ny):
        for i in range(nx):
            x0, y0 = i * dx, (ny - 1 - j) * dx
            F.rect(a, x0, y0, dx, dx, cmap(sd[j, i] / sd.max()), ec='white', lw=1.0)
            a.text(x0 + dx / 2, y0 + dx / 2, '%.4g' % sd[j, i], ha='center', va='center', fontsize=8,
                   color=F.TEXT)
            if sd0[j, i] == 0.0:
                F.rect(a, x0 + 0.6, y0 + 0.6, dx - 1.2, dx - 1.2, 'none', ec=F.WALL, lw=1.3, zorder=4,
                       ls=(0, (3, 2)))
    F.arrow(a, (nx * dx + 1.5, ny * dx / 2), (nx * dx + 9, ny * dx / 2))
    F.label(a, nx * dx + 1.0, ny * dx / 2 + 2.5, T('系外へ\n排水', 'drained\nout of\nthe system'),
            ha='left', va='bottom')
    F.dim(a, (0, ny * dx + 3.0), (dx, ny * dx + 3.0), T('Δ = 10 m', 'Δ = 10 m'), offset=(0, 2.6))
    F.note(a, 0, -3.0, T('数字は土層厚 d (m)。\n全 24 セルが区画 1 で、\n柱 1 本を参照する。\n破線の 3 セルは param_sd0\nで 0 m にするセル',
                         'Numbers: soil depth d (m).\nAll 24 cells are zone 1\nand use one column.\nThe 3 dashed cells are\nset to 0 m in param_sd0'),
           ha='left', va='top')
    a.set_xlim(-1, nx * dx + 14)
    a.set_ylim(-30, ny * dx + 9)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面(3 × 8 セル)', '(a) Plan (3 × 8 cells)'))

    # (b) 柱の模式図(深さは共通の縮尺)
    out = nml('param.txt', 'vz_out_depth')
    w = 0.7
    xb, xf, xh = 0.0, 2.35, 3.95
    for fname, x0 in (('param.txt', xb), ('param_fixed.txt', xf), ('param_hydro.txt', xh)):
        L = nml(fname, 'vz_depth(1)')[0]
        F.rect(b, x0, 0, w, L, F.GROUND, ec=F.GROUND_LINE, lw=0.8)
        for zz in np.arange(0.1, L - 1e-9, 0.1):
            b.plot([x0, x0 + w], [zz, zz], color='white', lw=0.5, zorder=2)

    def layers(fname):
        return round(nml(fname, 'vz_depth(1)')[0] / nml(fname, 'vz_dz(1)')[0])

    # 基本: 上端の雨・下端の自由排水・出力深さ・読み出し深さ
    Lb = nml('param.txt', 'vz_depth(1)')[0]
    F.label(b, xb + w / 2, -0.45, T('基本: %g m・%d 層' % (Lb, layers('param.txt')),
                                   'base: %g m, %d layers' % (Lb, layers('param.txt'))), ha='center', va='bottom')
    F.arrow(b, (xb + w / 2, -0.32), (xb + w / 2, -0.02))
    F.note(b, xb + w / 2 + 0.08, -0.16, T('雨', 'rain'), ha='left', va='center', color=F.TEXT)
    F.arrow(b, (xb + w / 2, Lb + 0.02), (xb + w / 2, Lb + 0.30))
    F.note(b, xb + w / 2 + 0.08, Lb + 0.17, T('自由排水 f = K(ψ)', 'free drainage f = K(ψ)'), ha='left',
           va='center', color=F.TEXT)
    for zz in out:
        b.plot([xb - 0.1, xb + w], [zz, zz], color=F.SERIES[0], lw=1.0, zorder=3)
        F.note(b, xb - 0.13, zz, '%g' % zz, ha='right', va='center', fontsize=7.5, color=F.TEXT)
    F.note(b, xb - 0.13, 0.25, T('出力\n深さ', 'output\ndepths'), ha='right', va='center', fontsize=7.5)
    for zz in sd.ravel():
        b.plot([xb + w, xb + w + 0.13], [zz, zz], color=F.WALL, lw=0.8, zorder=3)
    F.note(b, xb + w + 0.18, 1.62, T('24 セルの\n土層厚\n(読み出し\nの深さ)', 'soil depths\nof the 24\ncells (read-\nout depths)'),
           ha='left', va='center', fontsize=7.5)
    # fixed: 上端 10 mm/h、下端 ψ = 0
    rf = nml('param_fixed.txt', 'prval(1:2,1)')[1]
    Lf = nml('param_fixed.txt', 'vz_depth(1)')[0]
    F.arrow(b, (xf + w / 2, -0.32), (xf + w / 2, -0.02))
    F.note(b, xf + w / 2 + 0.08, -0.16, '%g mm/h' % rf, ha='left', va='center', color=F.TEXT)
    b.plot([xf - 0.05, xf + w + 0.05], [Lf, Lf], color=F.WATER_LINE, lw=2.2, zorder=4)
    F.note(b, xf + w / 2, Lf + 0.06,
           T('ψ = 0(固定圧)\n\nfixed: %g m・%d 層\n10 日後の定常' % (Lf, layers('param_fixed.txt')),
             'ψ = 0 (fixed)\n\nfixed: %g m,\n%d layers\nsteady after 10 d' % (Lf, layers('param_fixed.txt'))),
           ha='center', va='top', color=F.TEXT)
    # hydro: 雨なし、下端 ψ = 0、初期は静水圧
    Lh = nml('param_hydro.txt', 'vz_depth(1)')[0]
    b.plot([xh - 0.05, xh + w + 0.05], [Lh, Lh], color=F.WATER_LINE, lw=2.2, zorder=4)
    F.note(b, xh + w / 2, -0.16, T('雨なし', 'no rain'), ha='center', va='center', color=F.TEXT)
    F.note(b, xh + w / 2, Lh + 0.06,
           T('ψ = 0(地下水面)\n\nhydro: %g m・%d 層\n初期 ψ = ζ − 0.5\n1 日' % (Lh, layers('param_hydro.txt')),
             'ψ = 0 (water\ntable)\n\nhydro: %g m,\n%d layers\ninitial\nψ = ζ − 0.5\n1 day' % (Lh, layers('param_hydro.txt'))),
           ha='center', va='top', color=F.TEXT)
    b.set_xlim(-0.75, 5.0)
    b.set_ylim(Lb + 0.4, -0.6)
    b.set_xticks([])
    b.spines['bottom'].set_visible(False)
    b.set_ylabel(T('深さ ζ (m)', 'depth ζ (m)'))
    b.set_yticks([0, 0.5, 1, 1.5, 2, 2.5, 3])
    b.set_title(T('(b) 計算柱(深さは共通の縮尺)', '(b) Computational columns (common depth scale)'))

    # (c) 小杉式: 有効飽和度と比透水係数
    psi = -np.logspace(-2.3, 1.7, 400)
    se = np.array([(C.kosugi(p)[0] - C.THR) / (C.THS - C.THR) for p in psi])
    kr = np.array([C.kosugi(p)[1] / C.KS for p in psi])
    c.plot(-psi, se, color=F.SERIES[0], lw=1.6, label='$S_e$')
    c.plot(-psi, kr, color=F.SERIES[1], lw=1.6, label='$K/K_s$')
    ks_mmh = C.KS * MMH
    for r, txt in ((C.Q0 * MMH, T('K = q0 = 1 mm/h\n(初期)', 'K = q0 = 1 mm/h\n(initial)')),
                   (rf, T('10 mm/h\n(fixed)', '10 mm/h\n(fixed)')),
                   (50.0, T('50 mm/h\n(雨の最大)', '50 mm/h\n(peak rain)'))):
        p = psi_of_k(r / MMH)
        c.plot([1e-3, -p], [r / ks_mmh, r / ks_mmh], color=F.TEXT2, lw=0.7, ls=(0, (2, 2)))
        c.plot([-p, -p], [1e-7, r / ks_mmh], color=F.TEXT2, lw=0.7, ls=(0, (2, 2)))
        F.note(c, 5.6e-3, r / ks_mmh / 1.25, txt, ha='left', va='top', fontsize=7.5)
        F.note(c, -p * 1.08, 3e-5, '%.3f' % -p, ha='left', va='bottom', fontsize=7.5, rotation=90)
    c.plot([-C.PSIM], [0.5], marker='o', ms=5, color=F.SERIES[0], mec='white', zorder=5)
    F.note(c, -C.PSIM * 1.2, 0.62, T('ψm = −0.5 m で $S_e$ = 0.5', '$S_e$ = 0.5 at ψm = −0.5 m'),
           ha='left', va='bottom', fontsize=7.5)
    c.set_xscale('log')
    c.set_yscale('log')
    c.set_xlim(5e-3, 50)
    c.set_ylim(1e-6, 5)
    c.set_xlabel(T('−ψ (m)', '−ψ (m)'))
    c.set_ylabel(T('$S_e$、$K/K_s$', '$S_e$, $K/K_s$'))
    F.grid(c)
    c.legend(loc='lower left')
    c.set_title(T('(c) 小杉式(Ks = 100 mm/h、θs = 0.5、θr = 0.1、σ = 1.5)',
                  '(c) Kosugi model (Ks = 100 mm/h, θs = 0.5, θr = 0.1, σ = 1.5)'))

    # (d) 降雨(1 分ごとの更新)
    table = rain_table('param.txt')
    tt = nml('param.txt', 'tt')[0]
    dtf = nml('param.txt', 'dt_file')[0]
    tm, rr = rain_steps(table, tt / 60)
    th = tm / 60.0
    F.rect(d, 0, 0, 1.0, 60, F.WINDOW, zorder=0)
    F.note(d, 3.25, 4, T('← 判定 (a) の定常期(t ≤ 1 h、雨 = q0 = 1 mm/h)',
                         '← steady phase of check (a) (t ≤ 1 h, rain = q0 = 1 mm/h)'),
           ha='left', va='bottom', color=F.TEXT, fontsize=7.5)
    d.fill_between(th, 0, rr, step='post', color=F.WATER, lw=0)
    d.step(th, rr, where='post', color=F.WATER_LINE, lw=1.2)
    for t_out in np.arange(dtf, tt + 1, dtf):
        d.axvline(t_out / H, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    total = C.expected_f0(tt) * 1000
    F.note(d, 6.25, 50, T('雨量の合計 %.1f mm\n(61〜180 分は 50 mm/h)\n\n破線: 鉛直分布の出力(6 h・12 h)' % total,
                          'total rain %.1f mm\n(50 mm/h from 61 to 180 min)\n\ndashed: profile output (6 h, 12 h)' % total),
           ha='left', va='top', color=F.TEXT)
    d.set_xlim(0, tt / H)
    d.set_ylim(0, 60)
    d.set_xticks(np.arange(0, tt / H + 1, 2))
    d.set_xlabel(T('時刻 (h)', 'time (h)'))
    d.set_ylabel(T('雨 (mm/h)', 'rain (mm/h)'))
    F.grid(d, 'y')
    d.set_title(T('(d) 降雨(基本。表を線形補間して 1 分ごとに更新)',
                  '(d) Rainfall (base; table interpolated, updated every minute)'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果図
def result():
    fig, ax = F.figure(2, 2, 11.0, 7.4, gridspec_kw=dict(hspace=0.38, wspace=0.22))
    a, b, c, d = ax.ravel()

    head, col = C.read_csv(path('result', 'vz_column.csv'))
    col = np.array(col)
    t = col[:, head.index('time(s)')]
    deps = C.depth_cols(head)

    # (a) 各深さの排水の速さ(記録間隔 600 s の差分)
    table = rain_table('param.txt')
    tm, rr = rain_steps(table, t[-1] / 60)
    a.fill_between(tm / 60, 1e-3, rr, step='post', color=F.WATER, lw=0, label=T('雨(上端の流束)', 'rain (top flux)'))
    for k, dd in enumerate(deps):
        D = col[:, head.index('D@%.4f(m)' % dd)]
        rate = np.diff(np.concatenate([[0.0], D])) / np.diff(np.concatenate([[0.0], t])) * MMH
        a.step(np.concatenate([[0.0], t]) / H, np.concatenate([[rate[0]], rate]), where='pre',
               color=F.SERIES[k], lw=1.3, label='ζ = %g m' % dd)
    a.plot([0, t[-1] / H], [C.Q0 * MMH] * 2, color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
           label=T('q0(定常期の理論値)', 'q0 (steady-phase theory)'))
    a.set_yscale('log')
    a.set_ylim(0.5, 300)
    a.set_xlim(0, t[-1] / H)
    a.set_xticks(np.arange(0, t[-1] / H + 1, 2))
    a.set_xlabel(T('時刻 (h)', 'time (h)'))
    a.set_ylabel(T('排水の速さ ΔD/Δt (mm/h)', 'drainage rate ΔD/Δt (mm/h)'))
    F.grid(a)
    a.legend(loc='upper right', ncol=2, fontsize=7.5)
    a.set_title(T('(a) 出力深さの排水(10 分ごとの差分)と雨', '(a) Drainage at the output depths (10-min differences) and rain'))

    # (b) 圧力水頭の鉛直分布
    psi0 = psi_of_k(C.Q0)
    L = nml('param.txt', 'vz_depth(1)')[0]
    b.plot([psi0, psi0], [0, L], color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
           label=T('初期 ψ0 = %.3f m(K = q0)' % psi0, 'initial ψ0 = %.3f m (K = q0)' % psi0))
    for k, (n, lab) in enumerate(((1, '6 h'), (2, '12 h'))):
        p = prof('result', n)
        b.plot(p[:, 1], p[:, 0], color=F.SERIES[k], lw=1.5, label=T('t = ' + lab, 't = ' + lab))
    b.set_ylim(L, 0)
    b.set_xlabel(T('圧力水頭 ψ (m)', 'pressure head ψ (m)'))
    b.set_ylabel(T('深さ ζ (m)', 'depth ζ (m)'))
    F.grid(b)
    b.legend(loc='lower right', fontsize=7.5)
    b.set_title(T('(b) 基本の鉛直分布(層の中心の ψ)', '(b) Profiles of the base run (ψ at layer centres)'))

    # (c) 固定圧下端の定常解と静水圧の静止解
    pf = prof('result_fixed')
    Lf = pf[-1, 4]
    qf = nml('param_fixed.txt', 'prval(1:2,1)')[1] / MMH
    quad = np.array([quadrature(z, Lf, qf) for z in pf[:, 0]])
    ph = prof('result_hydro')
    wt = nml('param_hydro.txt', 'vz_wt0(1)')[0]
    c.plot(quad, pf[:, 0], color=F.THEORY, lw=1.0, label=T('求積(RK4)', 'quadrature (RK4)'))
    c.plot(pf[::4, 1], pf[::4, 0], ls='none', marker='o', ms=4, color=F.SERIES[0], mec='white', mew=0.5,
           label=T('fixed の計算(4 層ごと)', 'fixed, computed (every 4th layer)'))
    c.plot(ph[:, 0] - wt, ph[:, 0], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label='ψ = ζ − 0.5')
    c.plot(ph[:, 1], ph[:, 0], ls='none', marker='s', ms=4, color=F.SERIES[1], mec='white', mew=0.5,
           label=T('hydro の計算', 'hydro, computed'))
    c.set_ylim(Lf, 0)
    c.set_xlim(-0.55, 0.02)
    c.set_xlabel(T('圧力水頭 ψ (m)', 'pressure head ψ (m)'))
    c.set_ylabel(T('深さ ζ (m)', 'depth ζ (m)'))
    F.grid(c)
    c.legend(loc='lower left', fontsize=7.5)
    c.set_title(T('(c) 下端が固定圧の柱: 定常解と静止解', '(c) Columns with a fixed-pressure bottom'))

    # (d) 求積との差(判定の許容 ±5e-4 m)
    tol = 5e-4
    F.band(d, -tol * 1e3, tol * 1e3, label=T('許容 ±0.5 mm', 'tolerance ±0.5 mm'), axis='x')
    d.plot((pf[:, 1] - quad) * 1e3, pf[:, 0], color=F.SERIES[0], lw=1.4,
           label=T('fixed: 計算 − 求積', 'fixed: computed − quadrature'))
    d.plot((ph[:, 1] - (ph[:, 0] - wt)) * 1e3, ph[:, 0], color=F.SERIES[1], lw=1.4,
           label=T('hydro: 計算 − (ζ − 0.5)', 'hydro: computed − (ζ − 0.5)'))
    d.axvline(0, color=F.TEXT2, lw=0.6)
    imax = np.argmax(np.abs(pf[:, 1] - quad))
    F.note(d, (pf[imax, 1] - quad[imax]) * 1e3 - 0.03, pf[imax, 0],
           T('最大 %.2f mm' % (abs(pf[imax, 1] - quad[imax]) * 1e3), 'max %.2f mm' % (abs(pf[imax, 1] - quad[imax]) * 1e3)),
           ha='right', va='center', color=F.TEXT)
    d.set_ylim(Lf, 0)
    d.set_xlim(-0.6, 0.6)
    d.set_xlabel(T('ψ の差 (mm)', 'difference in ψ (mm)'))
    d.set_ylabel(T('深さ ζ (m)', 'depth ζ (m)'))
    F.grid(d)
    d.legend(loc='lower right', fontsize=7.5)
    d.set_title(T('(d) 定常解・静止解との差(層厚 1 cm と 2.5 cm)', '(d) Difference from the steady and static solutions'))
    F.save(fig, 'result.webp')


# ---------------------------------------------------------------- 判定の値
NUM = re.compile(r'[-+]?\d\.\d+e[-+]\d+')


def fmt_tol(t):
    s = '%.1e' % t
    return s.replace('.0e', 'e')


def check_lines(func, *args):
    """Check_vzcol.py の検定関数を回し、ok / FAIL の行を返す(検定はケース直下からの相対パスで読む)。"""
    buf = io.StringIO()
    cwd = os.getcwd()
    os.chdir(HERE)
    try:
        with contextlib.redirect_stdout(buf):
            func(*args)
    finally:
        os.chdir(cwd)
    return [s for s in buf.getvalue().splitlines() if s.startswith('  ok') or s.startswith('  FAIL')]


def value(lines, keys, k=0):
    """keys の文字列をすべて含む行の k 番目の数値(複数の行なら最大)。"""
    v = [float(NUM.findall(s)[k]) for s in lines if all(key in s for key in keys)]
    return max(v)


def checks():
    base = check_lines(C.check_base, 'result')
    fixed = check_lines(C.check_fixed, 'result_fixed')
    tight = check_lines(C.check_pair, 'result', 'result_tight', 2e-3, 'tight')
    avg = check_lines(C.check_pair, 'result', 'result_avg', 1e-12, 'avg')
    sd0 = check_lines(C.check_sd0, 'result_sd0')
    hydro = check_lines(C.check_hydro, 'result_hydro')
    items = [
        (T('基本', 'base'), [
            (T('(a) 定常期の累積流束 = q0·t', '(a) steady phase: flux = q0·t'), value(base, ['(a)', 'flux']), 1e-9),
            (T('(a) 定常期の貯留の変化', '(a) steady phase: storage change'), value(base, ['(a)', 'storage']), 1e-12),
            (T('(b) 深さ別の保存則(予算比)', '(b) depth-wise balance (budget ratio)'), value(base, ['(b)']), 1.0),
            (T('(c) θ(ψ)', '(c) θ(ψ)'), value(base, ['Kosugi theta']), 1e-12),
            (T('(c) K(ψ)', '(c) K(ψ)'), value(base, ['Kosugi theta'], 1), 1e-10),
            (T('(c) 式 (21) K_r(S_e)', '(c) eq. (21) K_r(S_e)'), value(base, ['eq. (21)']), 1e-8),
            (T('(d) 区画の貯留 = セルの和', '(d) zone storage = cell sum'), value(base, ['(d) t=', 'storage']), 1e-12),
            (T('(d) 区画の排水 = セルの和', '(d) zone drainage = cell sum'), value(base, ['(d) t=', 'drainage']), 1e-11),
            (T('(d) 区画の収支残差(予算比)', '(d) zone residual (budget ratio)'), value(base, ['(d) zone water']), 1.0),
            (T('(e) F0 = 降雨表の雨量', '(e) F0 = rainfall table'), value(base, ['(e) column input']), 1e-12),
            (T('(e) S_total の台帳', '(e) S_total ledger'), value(base, ['(e) Log S_total']), 5e-14 + C.MB_RATE * 43200)]),
        ('fixed', [
            (T('ψ − 求積', 'ψ − quadrature'), value(fixed, ['quadrature']), 5e-4),
            (T('下端流束 = 上端流束', 'bottom flux = top flux'), value(fixed, ['bottom flux']), 1e-6)]),
        ('tight', [(T('累積流束の差', 'difference in cumulative fluxes'), value(tight, ['cumulative fluxes']), 2e-3)]),
        ('avg', [(T('累積流束の差', 'difference in cumulative fluxes'), value(avg, ['cumulative fluxes']), 1e-12)]),
        ('sd0', [
            (T('区画の貯留 = セルの和', 'zone storage = cell sum'), value(sd0, ['(sd0) t=', 'storage']), 1e-12),
            (T('区画の排水 = セルの和', 'zone drainage = cell sum'), value(sd0, ['(sd0) t=', 'drainage']), 1e-11),
            (T('区画の収支残差(予算比)', 'zone residual (budget ratio)'), value(sd0, ['(sd0) zone water']), 1.0)]),
        ('hydro', [
            (T('ψ − (ζ − 0.5)', 'ψ − (ζ − 0.5)'), value(hydro, ['hydrostatic']), 1e-12),
            (T('界面の累積流束', 'cumulative face fluxes'), value(hydro, ['stay 0']), 1e-12)]),
    ]
    fails = [s for s in base + fixed + tight + avg + sd0 + hydro if s.startswith('  FAIL')]

    floor = 1e-10
    rows = []
    for g, its in items:
        for name, v, tol in its:
            rows.append((g, name, v, tol))
    n = len(rows)
    fig, ax = F.figure(1, 1, 11.0, 5.6)
    F.band(ax, floor / 3, 1.0, axis='x')
    ax.axvline(1.0, color=F.THEORY, lw=0.9)
    F.note(ax, 1.15, n - 0.6, T('許容(灰色の帯が合格の範囲)', 'tolerance (grey band: pass)'), ha='left', va='center',
           color=F.TEXT)
    y = np.arange(n)[::-1]
    prev = None
    for yy, (g, name, v, tol) in zip(y, rows):
        r = v / tol
        if v == 0.0:
            ax.plot([floor], [yy], marker='o', ms=6, mfc='white', mec=F.SERIES[0], mew=1.3, ls='none', zorder=5)
            F.note(ax, floor * 1.6, yy, T('0(完全一致)', '0 (exact)'), ha='left', va='center', color=F.TEXT)
        else:
            ax.plot([floor / 3, r], [yy, yy], color=F.SERIES[0], lw=0.8, alpha=0.5)
            ax.plot([r], [yy], marker='o', ms=6, color=F.SERIES[0], mec='white', mew=0.8, ls='none', zorder=5)
            txt = '%.2e / %s' % (v, fmt_tol(tol)) if tol != 1.0 else '%.2e' % v
            if r > 0.05:            # 許容の線に近い値は点の左に書く
                F.label(ax, r / 1.6, yy, txt, ha='right', va='center', fontsize=7.5)
            else:
                F.note(ax, r * 1.6, yy, txt, ha='left', va='center', color=F.TEXT, fontsize=7.5)
        if g != prev:
            ax.axhline(yy + 0.5, color=F.GRID, lw=0.8)
            ax.text(-0.355, yy, g, transform=ax.get_yaxis_transform(), ha='left', va='center', fontsize=8.5,
                    color=F.TEXT)
            prev = g
    ax.set_yticks(y)
    ax.set_yticklabels([r[1] for r in rows], fontsize=8)
    ax.set_xscale('log')
    ax.set_xlim(floor / 3, 30)
    ax.set_ylim(-0.7, n - 0.3)
    ax.tick_params(axis='y', length=0)
    ax.set_xlabel(T('判定の値 / 許容(対数。右端の数字は「値 / 許容」。予算比の項目は値そのものが比)',
                    'check value / tolerance (log). Labels: value / tolerance; the budget-ratio items are ratios already'))
    F.grid(ax, 'x')
    ax.set_title(T('Check_vzcol.py の判定の値(すべて許容の内%s)' % ('' if not fails else '。不合格あり'),
                   'Check values of Check_vzcol.py (all within the tolerance%s)' % ('' if not fails else '; FAILURES')))
    F.save(fig, 'result_checks.webp')


if __name__ == '__main__':
    setup()
    result()
    checks()
