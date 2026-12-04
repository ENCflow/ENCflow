#!/usr/bin/env python3
"""test/nhcurrent の図: 一様流の上を進む線形の波の分散関係(1 層の非静水圧補正)。

  python3 Fig.py        → figs/setup.png(配置)・figs/nhcurrent.png(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt(水路・水位規定セル・プローブ)、地形の user routine の定数(src/user_geoinfo.f90 の
channel_slope: z = S (lx − x)、S = 2.25e-4)、西端の水位の時系列 stage_w.txt から描く。結果図は ./Run.sh の結果
(順流の非静水圧。result/probes の 41 点・result/Log.txt と reference/Log.txt)だけを読み、波数の測り方と理論の
波数は Current.py(CASES・probe・solve_k・enc_lambda)と同じにする。逆流・静水・静水圧の構成(param_c・param_0・
param_h・param_hc)は Run.sh が回さないので、この図には描かない(./encflow param_c.txt などの後に
python3 Current.py で表にする)。
"""
import glob
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Current as cur  # noqa: E402

SLOPE = 2.25e-4                           # 河床勾配(user_geoinfo.f90 の channel_slope)
A_SRC = 0.01                              # 規定水位の振動の振幅 (m)(stage_w.txt)
LOG_COLS = ['S', 'Runge', 'ex_flux', 'Cn_max', 'h_max', 'V_max', 'Q_max']
SKIP = {'Runge'}                          # Run.sh の SKIPCOLS = 4(Runge の列は比べない)
RES = os.path.join(HERE, 'result')


def read_param(path):
    """param.txt の値(! の後はコメント)。pbxy(:,k)・stage_cell(1:2,k,g) は番号順のリスト。"""
    val, arr = {}, {}
    for line in open(path, encoding='utf-8'):
        line = line.split('!', 1)[0].strip()
        m = re.match(r'pbxy\(:,\s*(\d+)\)\s*=\s*(.+)', line)
        if m:
            arr.setdefault('pbxy', {})[int(m.group(1))] = [int(v) for v in m.group(2).split(',')]
            continue
        m = re.match(r'stage_cell\(1:2,\s*(\d+),\s*(\d+)\)\s*=\s*(.+)', line)
        if m:
            arr.setdefault('stage%s' % m.group(2), {})[int(m.group(1))] = [int(v) for v in m.group(3).split(',')]
            continue
        m = re.match(r'(\w+(?:\(\d+\))?)\s*=\s*(.+)', line)
        if m:
            val[m.group(1)] = m.group(2).strip().strip('\'"')
    for k, d in arr.items():
        val[k] = [d[n] for n in sorted(d)]
    return val


P = read_param(os.path.join(HERE, 'param.txt'))
LX, LY = float(P['lx']), float(P['ly'])
NX, NY = int(P['nx']), int(P['ny'])
DX = LX / NX
H = float(P['h0'])
U0 = float(P['u0'])
NMAN = float(P['rn0'])
PROBES = [((i - 0.5) * DX, LY - (j - 0.5) * DX) for i, j in P['pbxy']]   # j は北から数える
MARGIN = int(math.ceil(2.0 * H / DX))     # nh_bc_margin の既定(2H/Δx)
assert abs(cur.H - H) < 1e-12 and abs(cur.DX - DX) < 1e-12 and abs(cur.U0 - U0) < 1e-12


def zb(x):
    return SLOPE * (LX - x)


def read_stage(path):
    d = np.loadtxt(path)
    return d[:, 0] * 60.0, d[:, 1]        # 時刻は分(境界条件の章)


def complex_amp(case_dir, t1, t2):
    """Current.analyze と同じ: 窓の整数周期で取る複素振幅 A(x) = (2/N) Σ η e^{−iωt}(η は窓の平均からの偏差)。"""
    files = sorted(glob.glob(os.path.join(case_dir, 'probes', 'probe*.csv')))
    n_per = int((t2 - t1) / cur.T)
    tw = n_per * cur.T
    A = []
    for f in files:
        t, h = cur.probe(f)
        sel = (t >= t1) & (t < t1 + tw)
        eta = h[sel] - h[sel].mean()
        A.append(2.0 / sel.sum() * np.sum(eta * np.exp(-1j * cur.OMEGA * t[sel])))
    return np.array(A), files, tw


def omega_r(k, model):
    lam = np.array([cur.enc_lambda(abs(v)) for v in np.atleast_1d(k)])
    if model == 'nh':
        return np.sqrt(cur.G * H * lam / (1.0 + 0.25 * H * H * lam))
    if model == 'hydro':
        return np.sqrt(cur.G * H * lam)
    kk = np.abs(np.atleast_1d(k))
    return np.sqrt(cur.G * kk * np.tanh(kk * H))


def group_velocity(k, model):
    e = 1e-5
    return float((omega_r(k + e, model) - omega_r(k - e, model))[0] / (2 * e))


def read_log(path):
    """Log.txt の時刻の行の文字列の並び(列: 時刻、進捗、S、Runge、ex_flux、Cn_max、h_max、V_max、Q_max)。"""
    return [ln.split() for ln in open(path) if len(ln.split()) >= 9 and ':' in ln.split()[0]]


def quanta(a, b):
    """Compare_ref.sh と同じ: 印字の最終桁を単位にした差(四捨五入した整数)。"""
    def q(s):
        mant, _, ex = s.rstrip('%').lower().partition('e')
        d = len(mant) - mant.index('.') - 1 if '.' in mant else 0
        return 10.0 ** ((int(ex) if ex else 0) - d)
    return int(abs(float(a.rstrip('%')) - float(b.rstrip('%'))) / min(q(a), q(b)) + 0.5)


def log_worst(case_dir):
    """列ごとの、reference との差の最大(最終桁の数)。行の数が違えば None。"""
    run = read_log(os.path.join(case_dir, 'result', 'Log.txt'))
    ref = read_log(os.path.join(case_dir, 'reference', 'Log.txt'))
    if len(run) != len(ref):
        return None, len(run), len(ref)
    worst = [max(quanta(a[c], b[c]) for a, b in zip(run, ref)) for c in range(2, 9)]
    return worst, len(run), len(ref)


def log_panel(ax, worst, title):
    """判定の値: 列ごとの、reference との差の最大と、許容(1 桁)。比べない列は白抜き。"""
    yy = np.arange(len(LOG_COLS))[::-1]
    F.band(ax, -0.5, 1.0, axis='x', label=T('許容(1 桁)', 'tolerance (1 digit)'))
    for y, name, w in zip(yy, LOG_COLS, worst):
        if name in SKIP:
            ax.plot([w], [y], 'o', ms=5.5, mfc='white', mec=F.TEXT2, mew=0.9, zorder=4)
        else:
            ax.plot([w], [y], 'o', ms=5.5, color=F.SERIES[0], mec='white', mew=0.6, zorder=4)
    ax.plot([], [], 'o', ms=5.5, color=F.SERIES[0], label=T('比べる列', 'compared'))
    ax.plot([], [], 'o', ms=5.5, mfc='white', mec=F.TEXT2, label=T('比べない列', 'not compared'))
    ax.set_yticks(yy)
    ax.set_yticklabels(LOG_COLS)
    ax.set_xlim(-0.5, 3.5)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_ylim(-0.7, len(LOG_COLS) + 0.6)
    ax.set_xlabel(T('最大の差(最終桁の数)', 'largest difference (last digits)'))
    ax.set_title(title)
    ax.legend(loc='upper right', ncol=1, fontsize=7)
    F.grid(ax, axis='x')


def hatch(ax, x0, y0, w, h):
    F.rect(ax, x0, y0, w, h, 'none', ec=F.TEXT2, lw=0.0, zorder=2, hatch='////')


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(3, 2, height_ratios=[0.85, 1.0, 1.15], width_ratios=[1.25, 1.0], hspace=0.6, wspace=0.25)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, :])
    c = fig.add_subplot(gs[2, 0])
    d = fig.add_subplot(gs[2, 1])
    ws = P['stage1'][0][0]
    es = P['stage2'][0][0]
    xm = (ws - 0.5 + MARGIN) * DX              # 西の静水圧の縁の東端
    xme = (es - 0.5 - MARGIN) * DX - DX        # 東の静水圧の縁の西端

    # (a) 平面
    F.rect(a, 0, 0, LX, LY, F.WATER, zorder=1)
    hatch(a, DX, 0, xm - DX, LY)
    hatch(a, xme, 0, (es - 1) * DX - xme, LY)
    wv = 1.0                                   # 水位規定の列(幅 Δx)を見える幅で描く
    F.rect(a, 0.0, 0, wv, LY, F.WATER_LINE, zorder=3)
    F.rect(a, LX - wv, 0, wv, LY, F.WATER_LINE, zorder=3)
    a.plot([0, LX, LX, 0, 0], [0, 0, LY, LY, 0], color=F.WALL, lw=2.2, solid_joinstyle='miter', zorder=6)
    px = [p[0] for p in PROBES]
    a.plot(px, [p[1] for p in PROBES], 'o', ms=2.2, color=F.TEXT, zorder=5)
    F.label(a, 80.0, PROBES[0][1] - 0.9, T('プローブ 41 点(x = %.3f〜%.3f m、1 m ごと)' % (px[0], px[-1]),
                                         '41 probes (x = %.3f–%.3f m, every 1 m)' % (px[0], px[-1])), ha='center', va='top')
    F.arrow(a, (118.0, 0.25 * LY), (146.0, 0.25 * LY), color=F.FLOW, lw=1.4)
    F.label(a, 148.0, 0.25 * LY, T('一様流 U₀ = %g m/s' % U0, 'uniform flow U₀ = %g m/s' % U0), ha='left', va='center')
    F.label(a, 3.5, 0.75 * LY, T('西端の水位規定セル\n(順流: 振動させて波を出す)', 'west stage cells\n(following: oscillated to make waves)'),
            ha='left', va='center', fontsize=7.5)
    F.label(a, LX - 3.5, 0.75 * LY, T('東端の水位規定セル\n(順流: 等流の水位で一定)', 'east stage cells\n(following: constant normal level)'),
            ha='right', va='center', fontsize=7.5)
    a.set_xlim(-3, LX + 3)
    a.set_ylim(-0.6, LY + 0.6)
    a.set_yticks([0, LY / 2, LY])
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面(幅の方向を拡大して描く。斜線は静水圧のまま解く縁)',
                  '(a) Plan (width exaggerated; hatched: margins kept hydrostatic)'))

    # (b) 縦断(等流: 水深 1 m の水面が床と平行)
    x = np.linspace(0, LX, 801)
    zmin = -0.35
    b.fill_between(x, zmin, zb(x), color=F.GROUND, lw=0, zorder=1)
    b.plot(x, zb(x), color=F.GROUND_LINE, lw=0.9, zorder=3)
    b.fill_between(x, zb(x), zb(x) + H, color=F.WATER, lw=0, zorder=2)
    b.plot(x, zb(x) + H, color=F.WATER_LINE, lw=1.2, zorder=4)
    b.axvspan(px[0], px[-1], color=F.WINDOW, lw=0, zorder=0)
    F.note(b, 0.5 * (px[0] + px[-1]), H + 0.2, T('計測区間', 'measuring section'), ha='center', va='bottom')
    for xw in (0.0, LX):
        b.plot([xw, xw], [zmin, H + 0.45], color=F.WALL, lw=3.0, zorder=6)
    F.dim(b, (172.0, zb(172.0)), (172.0, zb(172.0) + H), 'H = %g m' % H)
    F.arrow(b, (118.0, 0.55), (146.0, 0.55), color=F.FLOW, lw=1.4)
    F.label(b, 148.0, 0.55, 'U₀ = %g m/s' % U0, ha='left', va='center')
    F.label(b, 30.0, 0.3, T('S = %.2f×10⁻⁴、n = %g → 等流 U₀ = H^(2/3) S^(1/2) / n = %.2f m/s(Fr = %.2f)'
                            % (SLOPE * 1e4, NMAN, H ** (2 / 3) * math.sqrt(SLOPE) / NMAN, U0 / math.sqrt(cur.G * H)),
                            'S = %.2f×10⁻⁴, n = %g → normal flow U₀ = H^(2/3) S^(1/2) / n = %.2f m/s (Fr = %.2f)'
                            % (SLOPE * 1e4, NMAN, H ** (2 / 3) * math.sqrt(SLOPE) / NMAN, U0 / math.sqrt(cur.G * H))),
            ha='left', va='center')
    F.label(b, 2.5, H + 0.3, T('水位 %.4f m ± 1 cm' % (zb((ws - 0.5) * DX) + H), 'level %.4f m ± 1 cm' % (zb((ws - 0.5) * DX) + H)),
            ha='left', va='bottom')
    F.label(b, LX - 2.5, H + 0.3, T('水位 %.4f m' % (zb((es - 0.5) * DX) + H), 'level %.4f m' % (zb((es - 0.5) * DX) + H)),
            ha='right', va='bottom')
    F.dim(b, (0.0, -0.2), (LX, -0.2), T('L = %g m(%d セル、Δx = %g m = H/%d)', 'L = %g m (%d cells, Δx = %g m = H/%d)')
          % (LX, NX, DX, round(H / DX)))
    b.set_xlim(-3, LX + 3)
    b.set_ylim(zmin, H + 0.55)
    b.set_xlabel('x (m)')
    b.set_ylabel('z (m)')
    b.set_title(T('(b) 縦断(床 z = S(L − x)、西が %.3f m 高い)' % zb(0.0), '(b) Longitudinal section (bed z = S(L − x), %.3f m higher at the west)' % zb(0.0)))

    # (c) 西端の水位の時系列(stage_w.txt)
    ts, ss = read_stage(os.path.join(HERE, 'stage_w.txt'))
    base = ss[0]
    sel = ts <= 14.0
    c.axhline(A_SRC * 100, color=F.THEORY, lw=0.8, ls=(0, (4, 2)))
    c.axhline(-A_SRC * 100, color=F.THEORY, lw=0.8, ls=(0, (4, 2)))
    c.axvspan(0, 2 * cur.T, color=F.WINDOW, lw=0, zorder=0)
    c.plot(ts[sel], (ss[sel] - base) * 100, color=F.WATER_LINE, lw=1.2)
    F.note(c, cur.T, -1.32, T('立ち上げ(2 周期)', 'ramp (2 periods)'), ha='center', va='top')
    F.note(c, 13.8, A_SRC * 100 + 0.08, 'a = %g cm' % (A_SRC * 100), ha='right', va='bottom')
    F.dim(c, (4.25 * cur.T, 1.22), (5.25 * cur.T, 1.22), 'T = %.2f s' % cur.T)
    c.set_xlim(0, 14.0)
    c.set_ylim(-1.6, 1.45)
    c.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    c.set_ylabel(T('η − 等流の水位 (cm)', 'η − normal level (cm)'))
    c.set_title(T('(c) 西端の規定水位(stage_w.txt。逆流・静水は東端の stage_e.txt)',
                  '(c) West prescribed level (stage_w.txt; east stage_e.txt for opposing / still)'))
    F.grid(c)

    # (d) 西端の拡大: 水位規定セル・静水圧の縁・非静水圧のセル
    ncol = 14
    nrow = 6
    for i in range(1, ncol + 1):
        for j in range(1, nrow + 1):
            x0 = (i - 1) * DX
            y0 = LY - j * DX
            if i == ws:
                F.rect(d, x0, y0, DX, DX, F.WATER_LINE, ec='white', lw=0.6, zorder=2)
            else:
                F.rect(d, x0, y0, DX, DX, F.WATER, ec='white', lw=0.6, zorder=2)
                if i <= ws + MARGIN:
                    F.rect(d, x0, y0, DX, DX, 'none', ec=F.TEXT2, lw=0.0, zorder=3, hatch='////')
    d.plot([0, ncol * DX], [LY, LY], color=F.WALL, lw=3.0, zorder=6)
    d.plot([0, 0], [LY - nrow * DX, LY], color=F.WALL, lw=3.0, zorder=6)
    F.note(d, -0.08, LY - nrow * DX / 2, T('水位規定\nの列\n(i = %d)' % ws, 'stage\ncells\n(i = %d)' % ws),
           ha='right', va='center', fontsize=7)
    F.note(d, (ws + MARGIN / 2) * DX, LY - nrow * DX - 0.06,
           T('静水圧のまま %d セル\n(nh_bc_margin = 2H/Δx)' % MARGIN, '%d cells kept hydrostatic\n(nh_bc_margin = 2H/Δx)' % MARGIN),
           ha='center', va='top', fontsize=7)
    F.note(d, (ws + MARGIN + 2.5) * DX, LY - nrow * DX - 0.06, T('非静水圧\nで解く', 'solved\nnon-hydrostatic'),
           ha='center', va='top', fontsize=7)
    F.label(d, ncol * DX / 2, LY + 0.06, T('北の壁', 'north wall'), ha='center', va='bottom')
    d.set_xlim(-0.75, ncol * DX + 0.12)
    d.set_ylim(LY - nrow * DX - 0.62, LY + 0.32)
    d.set_aspect('equal')
    d.axis('off')
    d.set_title(T('(d) 西端の北の隅(1 セル = %g m)' % DX, '(d) North-west corner (one cell = %g m)' % DX))
    F.save(fig, 'setup.png')


def result():
    u0, sgn, t1, t2 = cur.CASES['result']
    A, files, tw = complex_amp(RES, t1, t2)
    x = np.array([(int(re.search(r'ix =,\s*(\d+)', open(f).read(400)).group(1)) - 0.5) * DX for f in files])
    ph = np.unwrap(np.angle(A))
    k_meas = abs(np.polyfit(x, ph, 1)[0])
    kth = {m: abs(cur.solve_k(u0, sgn, m)) for m in ('nh', 'hydro', 'exact')}
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], width_ratios=[1.0, 1.0, 0.92], hspace=0.5, wspace=0.42)
    a = fig.add_subplot(gs[0, :2])
    b = fig.add_subplot(gs[0, 2])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])
    e = fig.add_subplot(gs[1, 2])

    # (a) t = 70 s の水位の x 分布と、x = 60 m の振幅・位相から描いた理論の波
    t70 = 70.0
    eta70 = []
    for f in files:
        t, h = cur.probe(f)
        sel = (t >= t1) & (t < t1 + tw)
        eta70.append(h[np.argmin(np.abs(t - t70))] - h[sel].mean())
    eta70 = np.array(eta70)
    xx = np.linspace(x[0], x[-1], 801)
    for m, ls, name in (('nh', (0, (4, 2)), T('1 層 NH の理論', 'one-layer NH theory')),
                        ('hydro', ':', T('静水圧の理論', 'hydrostatic theory'))):
        th = np.abs(A[0]) * np.cos(cur.OMEGA * t70 + np.angle(A[0]) - sgn * kth[m] * (xx - x[0]))
        a.plot(xx, th * 100, color=F.THEORY, lw=0.9, ls=ls, label='%s k = %.4f /m' % (name, kth[m]))
    a.plot(x, eta70 * 100, 'o', ms=4, color=F.SERIES[0], mec='white', mew=0.6,
           label=T('この計算(41 点)', 'this run (41 probes)'))
    a.axhline(0, color=F.TEXT2, lw=0.6)
    F.note(a, x[-1], -2.12, T('理論の波は x = %.1f m の振幅と位相から描く\n振幅 |A| = %.2f〜%.2f cm(規定 1 cm)'
                            % (x[0], np.abs(A).min() * 100, np.abs(A).max() * 100),
                            'theory waves drawn from the amplitude and phase at x = %.1f m\namplitude |A| = %.2f–%.2f cm (prescribed 1 cm)'
                            % (x[0], np.abs(A).min() * 100, np.abs(A).max() * 100)),
           ha='right', va='bottom', fontsize=7.5)
    a.set_xlim(x[0] - 0.5, x[-1] + 0.5)
    a.set_ylim(-2.2, 2.35)
    a.set_xlabel('x (m)')
    a.set_ylabel('η (cm)')
    a.set_title(T('(a) 順流の非静水圧: t = %.0f s の水位' % t70, '(a) Following current, NH: water level at t = %.0f s' % t70))
    a.legend(loc='upper left', ncol=2, fontsize=7.5)
    F.grid(a)

    # (b) 波数の決まり方: 固有の角振動数 ω − U₀k と、ドップラーの線
    kk = np.linspace(0.02, 2.2, 400)
    for m, ls, name in (('nh', '-', T('1 層 NH(ENC の Λ)', 'one-layer NH (ENC Λ)')),
                        ('hydro', (0, (4, 2)), T('静水圧(ENC の Λ)', 'hydrostatic (ENC Λ)')),
                        ('exact', ':', T('厳密 gk tanh kH', 'exact gk tanh kH'))):
        b.plot(kk, omega_r(kk, m), color=F.THEORY, lw=0.9, ls=ls, label=name)
    for uu, txt, yy, va in ((U0, T('順流', 'following'), cur.OMEGA - U0 * 2.15 + 0.05, 'bottom'),
                            (0.0, T('静水', 'still'), cur.OMEGA + 0.05, 'bottom'),
                            (-U0, T('逆流', 'opposing'), cur.OMEGA + U0 * 2.15 - 0.08, 'top')):
        b.plot(kk, cur.OMEGA - uu * kk, color=F.TEXT2, lw=0.7)
        F.note(b, 2.18, yy, txt, ha='right', va=va, fontsize=7)
    b.plot([k_meas], [cur.OMEGA - U0 * k_meas], 'o', ms=6, color=F.SERIES[0], mec='white', mew=0.6, zorder=5,
           label=T('この計算(順流 NH)', 'this run (following NH)'))
    b.set_xlim(0, 2.2)
    b.set_ylim(0, 5.0)
    b.set_xlabel(T('波数 |k| (1/m)', 'wavenumber |k| (1/m)'))
    b.set_ylabel(T('ω − U₀k (rad/s)', 'ω − U₀k (rad/s)'))
    b.set_title(T('(b) 分散関係とドップラーの線', '(b) Dispersion relation and Doppler lines'))
    b.legend(loc='upper left', fontsize=7)
    F.grid(b)

    # (c) 位相の、1 層 NH の理論からのずれ
    res = -sgn * (ph - ph[0]) - kth['nh'] * (x - x[0])
    for m, ls, name in (('nh', (0, (4, 2)), T('1 層 NH', 'one-layer NH')), ('hydro', ':', T('静水圧', 'hydrostatic')),
                        ('exact', '-.', T('厳密', 'exact'))):
        c.plot(x, (kth[m] - kth['nh']) * (x - x[0]), color=F.THEORY, lw=0.9, ls=ls, label=name)
    c.plot(x, res, 'o', ms=3.5, color=F.SERIES[0], mec='white', mew=0.5,
           label=T('この計算 k = %.4f /m' % k_meas, 'this run k = %.4f /m' % k_meas))
    c.set_xlim(x[0] - 0.5, x[-1] + 0.5)
    c.set_ylim(-2.6, 1.2)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('位相のずれ (rad)', 'phase difference (rad)'))
    c.set_title(T('(c) 位相の、1 層 NH の理論からのずれ', '(c) Phase relative to the NH theory'))
    c.legend(loc='lower left', fontsize=7)
    F.grid(c)

    # (d) 両端のプローブの水位と、解析の窓・群速度で見積もる到着
    cg = group_velocity(kth['nh'], 'nh') + sgn * u0
    for n, col in ((0, F.SERIES[0]), (len(files) - 1, F.SERIES[1])):
        t, h = cur.probe(files[n])
        d.plot(t, (h - h[t < 5].mean()) * 100, color=col, lw=0.7, label='x = %.1f m' % x[n])
        ta = x[n] / cg
        d.axvline(ta, color=col, lw=0.8, ls=(0, (3, 2)))
    d.axvspan(t1, t1 + tw, color=F.WINDOW, lw=0, zorder=0)
    F.note(d, t1 + tw / 2, 1.75, T('解析の窓 %.0f〜%.1f s(%d 周期)' % (t1, t1 + tw, round(tw / cur.T)),
                                 'analysis window %.0f–%.1f s (%d periods)' % (t1, t1 + tw, round(tw / cur.T))),
           ha='center', va='bottom', fontsize=7)
    d.plot([], [], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)),
           label=T('群速度 %.2f m/s での到着' % cg, 'arrival at the group velocity %.2f m/s' % cg))
    d.set_xlim(0, float(P['tt']))
    d.set_ylim(-2.3, 2.6)
    d.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    d.set_ylabel('η (cm)')
    d.set_title(T('(d) 計測区間の両端の水位', '(d) Levels at both ends of the section'))
    d.legend(loc='lower right', fontsize=7)
    F.grid(d)

    worst, nrun, nref = log_worst(HERE)
    if worst is None:
        e.text(0.5, 0.5, T('行の数が違う(%d / %d)' % (nrun, nref), 'row counts differ (%d / %d)' % (nrun, nref)),
               ha='center', va='center', transform=e.transAxes)
    else:
        log_panel(e, worst, T('(e) Log.txt と reference の差(%d 行)' % nrun, '(e) Log.txt vs reference (%d rows)' % nrun))
    F.save(fig, 'nhcurrent.png')
    print('k_meas %.4f  k_NH %.4f  k_hyd %.4f  k_exact %.4f  k/k_NH %.4f  k/k_hyd %.4f  |A| %.4f-%.4f m  cg %.3f m/s'
          % (k_meas, kth['nh'], kth['hydro'], kth['exact'], k_meas / kth['nh'], k_meas / kth['hydro'],
             np.abs(A).min(), np.abs(A).max(), cg))
    print('Log worst quanta per column:', dict(zip(LOG_COLS, worst)) if worst else (nrun, nref))


if __name__ == '__main__':
    setup()
    result()
