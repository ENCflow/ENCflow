#!/usr/bin/env python3
"""test/nhcurrent の図: 一様流の上を進む線形の波の分散関係(1 層の非静水圧補正)。

  python3 Fig.py        → figs/setup.png(配置)・figs/nhcurrent.png(回帰の構成の結果)・figs/dispersion.png(7 構成と理論)・
                          figs/timecenter.png(時間中心の 4 構成と、時間中心なしの同じ構成の振幅)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt(水路・水位規定セル・プローブ)、地形の user routine の定数(src/user_geoinfo.f90 の
channel_slope: z = S (lx − x)、S = 2.25e-4)、西端の水位の時系列 stage_w.txt から描く。nhcurrent.png は ./Run.sh の結果
(順流の非静水圧。result/probes の 41 点・result/Log.txt と reference/Log.txt)だけを読む。dispersion.png は
./Run_theory.sh が回す構成のうち Δt = 0.02 s の 7 構成(result・result_0・result_c・result_h・result_hc と、鉛直加速度の
移流項つきの result_adv・result_c_adv)を読み、1 つでも無ければ描かない。timecenter.png は時間中心
(f_time_center = 1)の result_tc・result_tc_dt・result_c_tc・result_c_tc_dt と、時間中心なしの result・result_dt・
result_c・result_c_dt を読み、1 つでも無ければ描かない。
波数の測り方と理論の波数は Current.py(CASES・analyze・solve_k・omega_k・enc_lambda)と同じにする。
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
# −x へ進む波の構成(逆流・静水)のプローブ: 波を出す東端から同じ距離になるよう、水路の中央で折り返した位置
PROBES_C = [((i - 0.5) * DX, LY - (j - 0.5) * DX) for i, j in read_param(os.path.join(HERE, 'param_c.txt'))['pbxy']]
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


MODEL_NAME = {'nh': T('スキームの式', 'scheme relation'),
              'nh_gal': T('流れに乗った座標の 1 層の式', 'one-layer relation in the moving frame'),
              'hydro': T('静水圧の式', 'hydrostatic relation'), 'exact': T('厳密な式', 'exact relation')}
MODEL_LS = {'nh': '-', 'nh_gal': (0, (4, 2)), 'hydro': '-.', 'exact': ':'}


def sigma(kabs, u0, sgn, model):
    """流れに乗った角振動数 ω − U₀k(波数の大きさ kabs、進む向き sgn)。"""
    return np.array([cur.omega_k(sgn * k, u0, model) - u0 * sgn * k for k in np.atleast_1d(kabs)])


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
    pc = sorted(p[0] for p in PROBES_C)
    a.plot(px, [p[1] for p in PROBES], 'o', ms=2.2, color=F.TEXT, zorder=5)
    a.plot(pc, [p[1] for p in PROBES_C], 'o', ms=2.6, mfc='white', mec=F.TEXT, mew=0.6, zorder=5)
    F.label(a, 80.0, PROBES[0][1] - 0.9, T('順流のプローブ 41 点(x = %.3f〜%.3f m)' % (px[0], px[-1]),
                                         '41 probes, following (x = %.3f–%.3f m)' % (px[0], px[-1])), ha='center', va='top')
    F.label(a, 120.0, PROBES[0][1] + 0.9, T('逆流・静水のプローブ 41 点(x = %.3f〜%.3f m)' % (pc[0], pc[-1]),
                                          '41 probes, opposing / still (x = %.3f–%.3f m)' % (pc[0], pc[-1])), ha='center', va='bottom')
    F.arrow(a, (150.0, 0.25 * LY), (172.0, 0.25 * LY), color=F.FLOW, lw=1.4)
    F.label(a, 174.0, 0.25 * LY, T('一様流 U₀ = %g m/s' % U0, 'uniform flow U₀ = %g m/s' % U0), ha='left', va='center')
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
    b.axvspan(pc[0], pc[-1], color=F.WINDOW, lw=0, zorder=0)
    F.note(b, 0.5 * (px[0] + px[-1]), H + 0.2, T('計測区間(順流)', 'measuring section (following)'), ha='center', va='bottom')
    F.note(b, 0.5 * (pc[0] + pc[-1]), H + 0.2, T('計測区間(逆流・静水)', 'measuring section (opposing / still)'),
           ha='center', va='bottom')
    for xw in (0.0, LX):
        b.plot([xw, xw], [zmin, H + 0.45], color=F.WALL, lw=3.0, zorder=6)
    F.dim(b, (186.0, zb(186.0)), (186.0, zb(186.0) + H), 'H = %g m' % H)
    F.arrow(b, (142.0, 0.62), (160.0, 0.62), color=F.FLOW, lw=1.4)
    F.label(b, 162.0, 0.62, 'U₀ = %g m/s' % U0, ha='left', va='center')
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
    u0, sgn, t1, t2, model = cur.CASES['result']
    A, files, tw = complex_amp(RES, t1, t2)
    x = np.array([cur.probe_x(f) for f in files])
    ph = np.unwrap(np.angle(A))
    k_meas = abs(np.polyfit(x, ph, 1)[0])
    kth = {m: abs(cur.solve_k(u0, sgn, m)) for m in cur.MODELS}
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], width_ratios=[1.0, 1.0, 0.92], hspace=0.5, wspace=0.42)
    a = fig.add_subplot(gs[0, :2])
    e = fig.add_subplot(gs[0, 2])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1:])

    # (a) t = 70 s の水位の x 分布と、x = 60 m の振幅・位相から描いた理論の波
    t70 = 70.0
    eta70 = []
    for f in files:
        t, h = cur.probe(f)
        sel = (t >= t1) & (t < t1 + tw)
        eta70.append(h[np.argmin(np.abs(t - t70))] - h[sel].mean())
    eta70 = np.array(eta70)
    xx = np.linspace(x[0], x[-1], 801)
    for m in ('nh', 'nh_gal', 'hydro'):
        th = np.abs(A[0]) * np.cos(cur.OMEGA * t70 + np.angle(A[0]) - sgn * kth[m] * (xx - x[0]))
        a.plot(xx, th * 100, color=F.THEORY, lw=0.9, ls=MODEL_LS[m], label='%s k = %.4f /m' % (MODEL_NAME[m], kth[m]))
    a.plot(x, eta70 * 100, 'o', ms=4, color=F.SERIES[0], mec='white', mew=0.6,
           label=T('この計算(41 点)', 'this run (41 probes)'))
    a.axhline(0, color=F.TEXT2, lw=0.6)
    F.note(a, x[-1], -2.12, T('理論の波は x = %.1f m の振幅と位相から描く\n振幅 |A| = %.2f〜%.2f cm(規定 1 cm)'
                            % (x[0], np.abs(A).min() * 100, np.abs(A).max() * 100),
                            'theory waves drawn from the amplitude and phase at x = %.1f m\namplitude |A| = %.2f–%.2f cm (prescribed 1 cm)'
                            % (x[0], np.abs(A).min() * 100, np.abs(A).max() * 100)),
           ha='right', va='bottom', fontsize=7.5)
    a.set_xlim(x[0] - 0.5, x[-1] + 0.5)
    a.set_ylim(-2.2, 2.75)
    a.set_xlabel('x (m)')
    a.set_ylabel('η (cm)')
    a.set_title(T('(a) 順流の非静水圧: t = %.0f s の水位' % t70, '(a) Following current, NH: water level at t = %.0f s' % t70))
    a.legend(loc='upper left', ncol=2, fontsize=7.5)
    F.grid(a)

    # (c) 位相の、スキームの式からのずれ
    res = -sgn * (ph - ph[0]) - kth['nh'] * (x - x[0])
    for m in cur.MODELS:
        c.plot(x, (kth[m] - kth['nh']) * (x - x[0]), color=F.THEORY, lw=0.9, ls=MODEL_LS[m], label=MODEL_NAME[m])
    c.plot(x, res, 'o', ms=3.5, color=F.SERIES[0], mec='white', mew=0.5,
           label=T('この計算 k = %.4f /m' % k_meas, 'this run k = %.4f /m' % k_meas))
    c.set_xlim(x[0] - 0.5, x[-1] + 0.5)
    c.set_ylim(-2.9, 0.9)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('位相のずれ (rad)', 'phase difference (rad)'))
    c.set_title(T('(c) 位相の、スキームの式からのずれ', '(c) Phase relative to the scheme relation'))
    c.legend(loc='lower left', fontsize=7)
    F.grid(c)

    # (d) 両端のプローブの水位と、解析の窓・群速度で見積もる到着
    cg = abs(cur.group_velocity(sgn * kth['nh'], u0, 'nh'))
    for n, col in ((0, F.SERIES[0]), (len(files) - 1, F.SERIES[1])):
        t, h = cur.probe(files[n])
        d.plot(t, (h - h[t < 5].mean()) * 100, color=col, lw=0.7, label='x = %.1f m' % x[n])
        d.axvline(x[n] / cg, color=col, lw=0.8, ls=(0, (3, 2)))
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
    d.legend(loc='lower right', fontsize=7, ncol=3)
    F.grid(d)

    worst, nrun, nref = log_worst(HERE)
    if worst is None:
        e.text(0.5, 0.5, T('行の数が違う(%d / %d)' % (nrun, nref), 'row counts differ (%d / %d)' % (nrun, nref)),
               ha='center', va='center', transform=e.transAxes)
    else:
        log_panel(e, worst, T('(b) Log.txt と reference の差(%d 行)' % nrun, '(b) Log.txt vs reference (%d rows)' % nrun))
    F.save(fig, 'nhcurrent.png')
    print('k_meas %.4f  ' % k_meas + '  '.join('k_%s %.4f (%+.2f%%)' % (m, kth[m], (k_meas / kth[m] - 1) * 100) for m in cur.MODELS)
          + '  |A| %.4f-%.4f m  cg %.3f m/s  phase at the last probe: %+.3f rad from the scheme relation'
          % (np.abs(A).min(), np.abs(A).max(), cg, res[-1]))
    print('Log worst quanta per column:', dict(zip(LOG_COLS, worst)) if worst else (nrun, nref))


# 7 構成: (結果のディレクトリ, 名前, 色(流れごと), 種類)。種類は 'nh' = 非静水圧(丸)、'adv' = 非静水圧 + 鉛直加速度の
# 移流項(菱形)、'hydro' = 静水圧(白抜きの四角)
CONFIGS = [('result', T('順流・非静水圧', 'following, NH'), F.SERIES[0], 'nh'),
           ('result_0', T('静水・非静水圧', 'still, NH'), F.SERIES[1], 'nh'),
           ('result_c', T('逆流・非静水圧', 'opposing, NH'), F.SERIES[2], 'nh'),
           ('result_adv', T('順流・移流項つき', 'following, NH + adv.'), F.SERIES[0], 'adv'),
           ('result_c_adv', T('逆流・移流項つき', 'opposing, NH + adv.'), F.SERIES[2], 'adv'),
           ('result_h', T('順流・静水圧', 'following, hydrostatic'), F.SERIES[0], 'hydro'),
           ('result_hc', T('逆流・静水圧', 'opposing, hydrostatic'), F.SERIES[2], 'hydro')]
KIND_LS = {'nh': '-', 'adv': (0, (1, 1.3)), 'hydro': (0, (4, 2))}


def dispersion():
    """Δt = 0.02 s の 7 構成(Run_theory.sh)の波数と理論、振幅の変化。"""
    missing = [n for n, _, _, _ in CONFIGS if not os.path.isdir(os.path.join(HERE, n, 'probes'))]
    if missing:
        print('dispersion.png: skipped (%s not found; run ./Run_theory.sh)' % ', '.join(missing))
        return
    rows = []
    for name, lab, col, kind in CONFIGS:
        u0, sgn, t1, t2, model = cur.CASES[name]
        x, km, amp, chg = cur.analyze(os.path.join(HERE, name), u0, sgn, t1, t2)
        kth = {m: abs(cur.solve_k(u0, sgn, m)) for m in cur.ALL_MODELS}
        dist = x if sgn > 0 else LX - x                 # 波を出す端からの距離
        rows.append(dict(name=name, lab=lab, col=col, kind=kind, u0=u0, sgn=sgn, model=model, km=km, kth=kth,
                         dist=dist, amp=amp, chg=chg))
    fig = F.plt.figure(figsize=(11.0, 5.0))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.12, 1.0, 0.95], wspace=0.38)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])

    # (a) 流れに乗った角振動数 ω − U₀k と波数。曲線が分散関係、灰色の直線が ω − U₀k(ドップラーの線)
    kk = np.linspace(0.55, 1.65, 300)
    a.plot(kk, sigma(kk, U0, +1, 'nh'), color=F.THEORY, lw=1.1, ls=MODEL_LS['nh'], label=MODEL_NAME['nh'])
    a.plot(kk, sigma(kk, U0, -1, 'nh'), color=F.THEORY, lw=1.1, ls=MODEL_LS['nh'])
    for m in ('nh_gal', 'hydro', 'exact'):
        a.plot(kk, sigma(kk, 0.0, +1, m), color=F.THEORY, lw=0.9, ls=MODEL_LS[m], label=MODEL_NAME[m])
    for uu, txt, kx in ((U0, T('順流', 'following'), 0.62), (0.0, T('静水', 'still'), 0.62), (-U0, T('逆流', 'opposing'), 0.62)):
        a.plot(kk, cur.OMEGA - uu * kk, color=F.TEXT2, lw=0.7)
        F.note(a, kx, cur.OMEGA - uu * kx + 0.03, txt, ha='left', va='bottom', fontsize=7)
    F.label(a, 1.47, float(sigma(1.47, U0, -1, 'nh')[0]) + 0.05, T('スキームの式(逆流)', 'scheme (opposing)'),
            ha='right', va='bottom', fontsize=7)
    F.label(a, 1.50, float(sigma(1.50, U0, +1, 'nh')[0]) - 0.17, T('スキームの式(順流)', 'scheme (following)'),
            ha='left', va='top', fontsize=7)
    pts = []
    for r in rows:
        sg = cur.OMEGA - r['sgn'] * r['u0'] * r['km']
        if r['kind'] == 'nh':
            pts += a.plot([r['km']], [sg], 'o', ms=6.5, color=r['col'], mec='white', mew=0.7, zorder=5, label=r['lab'])
        elif r['kind'] == 'adv':
            pts += a.plot([r['km']], [sg], 'D', ms=5.8, color=r['col'], mec='white', mew=0.7, zorder=6, label=r['lab'])
        else:
            pts += a.plot([r['km']], [sg], 's', ms=5.5, mfc='white', mec=r['col'], mew=1.4, zorder=5, label=r['lab'])
    a.set_xlim(0.55, 1.65)
    a.set_ylim(2.0, 4.3)
    a.set_xlabel(T('波数 |k| (1/m)', 'wavenumber |k| (1/m)'))
    a.set_ylabel(T('ω − U₀k (rad/s)', 'ω − U₀k (rad/s)'))
    a.set_title(T('(a) 分散関係とドップラーの線', '(a) Dispersion relations and Doppler lines'))
    lines = [h for h in a.get_lines() if h.get_label() in MODEL_NAME.values()]
    leg = a.legend(handles=lines, loc='upper left', fontsize=6.5, handlelength=2.4)
    a.add_artist(leg)
    a.legend(handles=pts, loc='lower right', bbox_to_anchor=(1.0, 0.13), fontsize=6.5, handlelength=1.2)
    F.grid(a)

    # (b) 測った波数の、各式からの差。灰色の帯が検定(Check_nhcurrent.py)の許容
    import Check_nhcurrent as chk
    yy = np.arange(len(rows))[::-1]
    for y, r in zip(yy, rows):
        tol = chk.K_TOL[r['name']] * 100
        b.fill_between([-tol, tol], y - 0.32, y + 0.32, color=F.BAND, lw=0, zorder=0)
        dev = {m: (r['km'] / r['kth'][m] - 1) * 100 for m in cur.ALL_MODELS}
        mk = {'nh': 'o', 'adv': 'D', 'hydro': 's'}[r['kind']]
        b.plot([dev[r['model']]], [y], mk, ms=7 if r['kind'] != 'adv' else 6.2, color=r['col'], mec='white', mew=0.7, zorder=5)
        if r['kind'] == 'nh':
            b.plot([dev['nh_gal']], [y], 'o', ms=6.5, mfc='white', mec=r['col'], mew=1.4, zorder=4)
        if r['kind'] == 'adv':                          # 移流項なしのスキームの式との差(流れに乗った座標の式は塗った印に重なる)
            b.plot([dev['nh']], [y], 'D', ms=5.8, mfc='white', mec=r['col'], mew=1.4, zorder=4)
        if r['kind'] != 'hydro':
            b.plot([dev['exact']], [y], 'x', ms=6, color=r['col'], mew=1.5, zorder=4)
        F.note(b, -12.6, y + 0.36, '%s  %+.2f %%' % (r['lab'], dev[r['model']]), ha='left', va='bottom', fontsize=7.5, color=F.TEXT)
    b.plot([], [], 'o', ms=6.5, color=F.TEXT2, label=T('その構成の式', 'relation of the configuration'))
    b.plot([], [], 'o', ms=6.5, mfc='white', mec=F.TEXT2, mew=1.4, label=MODEL_NAME['nh_gal'])
    b.plot([], [], 'D', ms=5.8, mfc='white', mec=F.TEXT2, mew=1.4, label=T('移流項なしのスキームの式', 'scheme relation without the terms'))
    b.plot([], [], 'x', ms=6, color=F.TEXT2, mew=1.5, label=MODEL_NAME['exact'])
    b.fill_between([], [], [], color=F.BAND, lw=0, label=T('検定の許容', 'tolerance of the check'))
    b.axvline(0, color=F.TEXT2, lw=0.6)
    b.set_xlim(-13, 5.5)
    b.set_ylim(-0.75, len(rows) + 2.2)
    b.set_yticks([])
    b.spines['left'].set_visible(False)
    b.set_xlabel(T('測った波数の、式の波数からの差 (%)', 'measured wavenumber relative to the relation (%)'))
    b.set_title(T('(b) 波数の差', '(b) Wavenumber differences'))
    b.legend(loc='upper left', fontsize=6.5, handlelength=1.6)
    F.grid(b, axis='x')

    # (c) 振幅 |A| と、波を出す端からの距離
    for r in rows:
        c.plot(r['dist'], r['amp'] * 100, color=r['col'], lw=1.2 if r['kind'] == 'hydro' else 1.6, ls=KIND_LS[r['kind']],
               label='%s (%+.0f %%)' % (r['lab'], r['chg'] * 100))
    c.set_yscale('log')
    c.set_ylim(0.1, 9.0)
    c.set_yticks([0.1, 0.2, 0.5, 1.0, 2.0])
    c.set_yticklabels(['0.1', '0.2', '0.5', '1', '2'])
    c.yaxis.set_minor_formatter(F.matplotlib.ticker.NullFormatter())
    c.set_xlim(59, 101)
    c.set_xlabel(T('波を出す端からの距離 (m)', 'distance from the wave-making end (m)'))
    c.set_ylabel(T('振幅 |A| (cm)', 'amplitude |A| (cm)'))
    c.set_title(T('(c) 振幅(括弧は 40 m での変化)', '(c) Amplitude (change over 40 m in brackets)'))
    c.legend(loc='upper left', fontsize=6.5, handlelength=2.4)
    F.grid(c)
    F.save(fig, 'dispersion.png')
    for r in rows:
        print('%-10s k_meas %.4f  ' % (r['name'], r['km'])
              + '  '.join('%s %.4f (%+.2f%%)' % (m, r['kth'][m], (r['km'] / r['kth'][m] - 1) * 100) for m in cur.ALL_MODELS)
              + '  |A| %.3f-%.3f cm  change %+.1f%%  cg %+.3f m/s'
              % (r['amp'].min() * 100, r['amp'].max() * 100, r['chg'] * 100,
                 cur.group_velocity(r['sgn'] * r['kth'][r['model']], r['u0'], r['model'])))


# 時間中心(f_time_center = 1)の図の組: (流れ, 色, 時間中心なしの Δt・Δt/2, 時間中心の Δt・Δt/2 の結果のディレクトリ)
TC_SETS = [(T('順流', 'following'), F.SERIES[0], 'result', 'result_dt', 'result_tc', 'result_tc_dt'),
           (T('逆流', 'opposing'), F.SERIES[2], 'result_c', 'result_c_dt', 'result_c_tc', 'result_c_tc_dt')]


def timecenter():
    """時間中心(f_time_center = 1)の 4 構成と、時間中心なしの同じ構成(非静水圧の順流と逆流)の振幅。"""
    missing = [n for s in TC_SETS for n in s[2:] if not os.path.isdir(os.path.join(HERE, n, 'probes'))]
    if missing:
        print('timecenter.png: skipped (%s not found; run ./Run_theory.sh)' % ', '.join(missing))
        return
    fig = F.plt.figure(figsize=(11.0, 4.7))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.0, 0.95], wspace=0.36)
    axes = [fig.add_subplot(gs[0, n]) for n in range(3)]
    c = axes[2]
    dts = (cur.DT, cur.DT / 2)
    for ax, (lab, col, n1, n2, m1, m2), tag, ylim, ticks in zip(
            axes[:2], TC_SETS, 'ab', ((0.7, 1.45), (0.13, 1.25)), ((0.7, 0.8, 0.9, 1.0, 1.2), (0.15, 0.2, 0.3, 0.5, 0.7, 1.0))):
        d = {}
        for n in (n1, n2, m1, m2):
            u0, sgn, t1, t2, model = cur.CASES[n]
            x, km, amp, chg = cur.analyze(os.path.join(HERE, n), u0, sgn, t1, t2)
            dist = x if sgn > 0 else LX - x                 # 波を出す端からの距離
            o = np.argsort(dist)
            d[n] = (dist[o], amp[o] * 100, 1.0 + chg, km)
        assert all(np.allclose(d[n][0], d[n1][0]) for n in d)
        dist = d[n1][0]
        amp0 = d[n2][1] ** 2 / d[n1][1]                     # 時間中心なしの 2 つの時間刻みから Δt = 0 へ(Current.dt0 と同じ形)
        a0 = cur.dt0(d[n1][2], d[n2][2])
        ax.plot(dist, d[n1][1], color=col, lw=1.2, ls=(0, (4, 2)),
                label=T('時間中心なし Δt = %g s(A₄₀ = %.3f)', 'not centered, Δt = %g s (A₄₀ = %.3f)') % (dts[0], d[n1][2]))
        ax.plot(dist, d[n2][1], color=col, lw=1.2, ls=(0, (1, 1.3)),
                label=T('時間中心なし Δt = %g s(%.3f)', 'not centered, Δt = %g s (%.3f)') % (dts[1], d[n2][2]))
        ax.plot(dist, amp0, color=F.THEORY, lw=0.9,
                label=T('時間中心なしを Δt = 0 に外挿(%.3f)', 'not centered, extrapolated to Δt = 0 (%.3f)') % a0)
        ax.plot(dist, d[m1][1], color=col, lw=2.0, alpha=0.75,
                label=T('時間中心 Δt = %g s(%.3f)', 'time-centered, Δt = %g s (%.3f)') % (dts[0], d[m1][2]))
        ax.plot(dist[::4], d[m2][1][::4], 'o', ms=4.6, mfc='white', mec=col, mew=1.2, zorder=5,
                label=T('時間中心 Δt = %g s(%.3f)', 'time-centered, Δt = %g s (%.3f)') % (dts[1], d[m2][2]))
        ax.set_yscale('log')
        ax.set_ylim(*ylim)
        ax.set_yticks(ticks)
        ax.set_yticklabels(['%g' % v for v in ticks])
        ax.yaxis.set_minor_formatter(F.matplotlib.ticker.NullFormatter())
        ax.set_xlim(59, 101)
        ax.set_xlabel(T('波を出す端からの距離 (m)', 'distance from the wave-making end (m)'))
        ax.set_ylabel(T('振幅 |A| (cm)', 'amplitude |A| (cm)'))
        ax.set_title(T('(%s) %sの振幅(括弧は 40 m での倍率 A₄₀)', '(%s) Amplitude, %s (A₄₀ in brackets)') % (tag, lab))
        ax.legend(loc='upper left', fontsize=6.5, handlelength=2.6)
        F.grid(ax)

        # (c) 40 m での倍率と時間刻み
        tt = np.linspace(0.0, 1.08 * dts[0], 60)
        rate = math.log(d[n1][2] / d[n2][2]) / (dts[0] - dts[1])
        c.plot(tt, a0 * np.exp(rate * tt), color=col, lw=1.0, ls=(0, (4, 2)))
        c.plot(dts, [d[n1][2], d[n2][2]], 's', ms=5.5, mfc='white', mec=col, mew=1.4, zorder=5)
        c.plot([0.0], [a0], 'D', ms=5.2, mfc='white', mec=F.THEORY, mew=1.1, zorder=6, clip_on=False)
        c.plot(dts, [d[m1][2], d[m2][2]], '-o', ms=6.2, color=col, mec='white', mew=0.7, lw=1.6, zorder=7)
        F.note(c, 0.0118, d[m1][2] * 1.035, T('%s 時間中心 %.3f・%.3f', '%s, time-centered %.3f, %.3f') % (lab, d[m2][2], d[m1][2]),
               ha='left', va='bottom', fontsize=7.5, color=F.TEXT)
        print('%s: not centered A40 %.5f (dt %g) %.5f (dt %g) -> dt 0: %.5f; time-centered %.5f %.5f (ratio %+.3f%%, vs dt 0 %+.3f%%); '
              'k %.4f %.4f %.4f %.4f; |A| at the first probe %.3f %.3f (dt 0: %.3f) %.3f %.3f cm'
              % (m1, d[n1][2], dts[0], d[n2][2], dts[1], a0, d[m1][2], d[m2][2], (d[m2][2] / d[m1][2] - 1) * 100,
                 (d[m1][2] / a0 - 1) * 100, d[n1][3], d[n2][3], d[m1][3], d[m2][3],
                 d[n1][1][0], d[n2][1][0], amp0[0], d[m1][1][0], d[m2][1][0]))
    c.plot([], [], 's', ms=5.5, mfc='white', mec=F.TEXT2, mew=1.4, ls=(0, (4, 2)), color=F.TEXT2, lw=1.0,
           label=T('時間中心なし(線は 2 点を通る指数関数)', 'not centered (line: exponential through the two points)'))
    c.plot([], [], 'D', ms=5.2, mfc='white', mec=F.THEORY, mew=1.1, ls='none', label=T('その Δt = 0 への外挿', 'its extrapolation to Δt = 0'))
    c.plot([], [], '-o', ms=6.2, color=F.TEXT2, mec='white', mew=0.7, lw=1.6, label=T('時間中心', 'time-centered'))
    c.set_yscale('log')
    c.set_ylim(0.4, 1.3)
    ticks = (0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.2)
    c.set_yticks(ticks)
    c.set_yticklabels(['%g' % v for v in ticks])
    c.yaxis.set_minor_formatter(F.matplotlib.ticker.NullFormatter())
    c.set_xlim(-0.0008, 1.1 * dts[0])
    c.set_xticks([0.0, dts[1], dts[0]])
    c.set_xticklabels(['0', '%g' % dts[1], '%g' % dts[0]])
    c.set_xlabel(T('時間刻み Δt (s)', 'time step Δt (s)'))
    c.set_ylabel(T('40 m での振幅の倍率 A₄₀', 'amplitude ratio over 40 m, A₄₀'))
    c.set_title(T('(c) 倍率と時間刻み', '(c) Ratio against the time step'))
    c.legend(loc='upper left', fontsize=6.5, handlelength=2.6)
    F.grid(c)
    F.save(fig, 'timecenter.png')


if __name__ == '__main__':
    setup()
    result()
    dispersion()
    timecenter()
