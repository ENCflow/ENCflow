#!/usr/bin/env python3
"""test/nhwave の図: 閉じた正方水槽の定在波(静水圧 ENC の数値分散)。

  python3 Fig.py        → figs/setup.png(配置)・figs/standing_wave.png(結果)・figs/dispersion.png(走査)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt(水槽・水深・プローブ)と、初期水位を作る user routine の定数(src/user_initial.f90 の
wave_standing_x・wave_standing_xy: モード 4、振幅 1e-3 × 水深)から描く。結果図は ./Run.sh の結果
(result/probes/probe0001.csv・result/Log.txt と reference/Log.txt)を読み、周期を Dispersion.py の
measure_period で測る。test/nhwave_nh の結果(../nhwave_nh/result)があれば、非静水圧の水位と周期も重ねる。
dispersion.png は ./Dispersion.py の走査(scan/)の結果から描き、scan/ がなければ描かない(既存の図を残す)。
非静水圧の点は scan/nh_<モード>_h<水深>_s2/(README の実行の節)の中央のセル P2(probe0002)の周期で描く
(非静水圧では壁の行の P1 が中央の行からずれる。test/nhwave_nh)。静水圧の点は Dispersion.py と同じ P1。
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
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from Dispersion import measure_period, enc_lambda_plane, enc_lambda_walls, G, M, PD  # noqa: E402

AREL = 1.0e-3                             # 初期振幅 / 水深(user_initial.f90 の arel)
DIV = LinearSegmentedColormap.from_list('div', [F.SERIES[0], '#ffffff', F.SERIES[1]])
NH_DIR = os.path.join(HERE, '..', 'nhwave_nh')
LOG_COLS = ['S', 'Runge', 'ex_flux', 'Cn_max', 'h_max', 'V_max', 'Q_max']
SKIP = {'Runge'}                          # Run.sh の SKIPCOLS = 4(Runge の列は比べない)


def read_param(path):
    """param.txt の値(! の後はコメント)。pbxy(:,k) は番号順のリスト。"""
    val, arr = {}, {}
    for line in open(path, encoding='utf-8'):
        line = line.split('!', 1)[0].strip()
        m = re.match(r'(\w+)\(:,\s*(\d+)\)\s*=\s*(.+)', line)
        if m:
            arr.setdefault(m.group(1), {})[int(m.group(2))] = [float(v) for v in m.group(3).split(',')]
            continue
        m = re.match(r'(\w+)\s*=\s*(.+)', line)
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
A = AREL * H
KX = M * math.pi / LX                     # モード (4, 0) の波数
PROBES = [((i - 0.5) * DX, LY - (j - 0.5) * DX) for i, j in P['pbxy']]   # j は北から数える


def theory(h, k, lam_p, lam_w, dt):
    """周期 (s): 連続の静水圧・ENC の半離散(平面・壁つき)・前進後退 Euler 込み・1 層 NH・厳密。"""
    beta = h * h / 4.0
    w_enc = math.sqrt(G * h * lam_p)
    return dict(cont=2 * math.pi / (math.sqrt(G * h) * k),
                plane=2 * math.pi / w_enc,
                wall=2 * math.pi / math.sqrt(G * h * lam_w),
                fb=2 * math.pi / (2.0 / dt * math.asin(w_enc * dt / 2.0)),
                nh_cont=2 * math.pi / math.sqrt(G * h * k * k / (1.0 + beta * k * k)),
                nh_plane=2 * math.pi / math.sqrt(G * h * lam_p / (1.0 + beta * lam_p)),
                nh_wall=2 * math.pi / math.sqrt(G * h * lam_w / (1.0 + beta * lam_w)),
                exact=2 * math.pi / math.sqrt(G * k * math.tanh(k * h)))


TH = theory(H, KX, enc_lambda_plane(KX, 0.0, DX), enc_lambda_walls('x', NX, DX), float(P['dt']))


def probe(csv):
    """プローブの時刻 (s) と水位の偏差 η = h − 水深(分の列を使う)。"""
    d = np.loadtxt(csv, delimiter=',', comments='#')
    return d[:, 1] * 60.0, d[:, 3] - H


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


def walls(ax, x0, y0, x1, y1, lw=3.0):
    ax.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], color=F.WALL, lw=lw, solid_joinstyle='miter', zorder=6)


def mode_plan(ax, field, title, probes=True):
    xe = np.linspace(0, LX, NX + 1)
    ye = np.linspace(0, LY, NY + 1)
    ax.pcolormesh(xe, ye, field, cmap=DIV, vmin=-1, vmax=1, shading='flat', rasterized=True)
    xc = (np.arange(NX) + 0.5) * DX
    yc = (np.arange(NY) + 0.5) * DX
    ax.contour(xc, yc, field, levels=[0.0], colors=[F.TEXT2], linewidths=0.6, linestyles='dashed')
    walls(ax, 0, 0, LX, LY)
    if probes:
        for k, (x, y) in enumerate(PROBES, 1):
            F.probe(ax, x, y, 'P%d' % k, va='top' if y > LY / 2 else 'bottom')
    ax.set_xlim(-4, LX + 4)
    ax.set_ylim(-4, LY + 4)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.set_title(title)


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.0))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.25, 1.0], width_ratios=[1.0, 1.0, 0.95], hspace=0.3, wspace=0.32)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    d = fig.add_subplot(gs[0, 2])
    c = fig.add_subplot(gs[1, :])
    xc = (np.arange(NX) + 0.5) * DX
    yc = (np.arange(NY) + 0.5) * DX
    fx = np.cos(M * math.pi * xc / LX)[None, :] * np.ones((NY, 1))
    fxy = np.cos(M * math.pi * xc / LX)[None, :] * np.cos(M * math.pi * yc / LY)[:, None]
    mode_plan(a, fx, T('(a) 平面: 初期水位(モード (4, 0))', '(a) Plan: initial level, mode (4, 0)'))
    mode_plan(b, fxy, T('(b) 走査だけの対角モード (4, 4)', '(b) Diagonal mode (4, 4), scan'), probes=False)
    sm = F.plt.cm.ScalarMappable(cmap=DIV, norm=F.plt.Normalize(-1, 1))
    cb = fig.colorbar(sm, ax=[a, b], fraction=0.025, pad=0.02, ticks=[-1, 0, 1])
    cb.set_label('η / a', fontsize=8)
    cb.outline.set_visible(False)

    # (d) 壁に接するセルの 8 方向のエッジ(北の壁の行)
    d.set_title(T('(d) 壁に接するセルのエッジ', '(d) Edges of a cell on the wall'))
    for x0 in (-1.5, -0.5, 0.5):
        for y0 in (-1.5, -0.5):
            F.rect(d, x0, y0, 1.0, 1.0, F.WATER, ec='white', lw=0.8)
    F.rect(d, -1.7, 0.5, 3.4, 0.24, F.WALL)
    w = 1.0 + 0.5 * PD / (1.0 - PD)       # 片側の斜め分を足した軸のエッジの幅の比
    F.links(d, 0.0, 0.0, d=1.0, blocked={'N', 'NE', 'NW'}, widths={'E': w * 1.25, 'W': w * 1.25})
    F.label(d, 0.0, 0.62, T('壁(計算領域の外)', 'wall (outside the domain)'), ha='center', va='bottom',
            color='white', fontsize=7.5, bbox=dict(fc=F.WALL, ec='none', pad=0.4))
    F.note(d, 0.0, -1.62, T('E・W は塞がれた斜め分を足して太い\n(f_opening_dynamic = 3)',
                            'E and W are widened by the blocked\ndiagonal parts (f_opening_dynamic = 3)'),
           ha='center', va='top', fontsize=7.5)
    d.set_xlim(-1.7, 1.7)
    d.set_ylim(-2.35, 1.05)
    d.set_aspect('equal')
    d.axis('off')

    # (c) 縦断(水面の振幅を拡大して描く)
    ex = 100.0
    x = np.linspace(0, LX, 801)
    eta = H + ex * A * np.cos(KX * x)
    zmin = -1.6
    c.fill_between([0, LX], zmin, 0, color=F.GROUND, lw=0, zorder=1)
    c.plot([0, LX], [0, 0], color=F.GROUND_LINE, lw=0.9, zorder=3)
    c.fill_between(x, 0, eta, color=F.WATER, lw=0, zorder=2)
    c.plot(x, eta, color=F.WATER_LINE, lw=1.2, zorder=4)
    c.plot([0, LX], [H, H], color=F.TEXT2, lw=0.7, ls=(0, (3, 2)), zorder=4)
    for xw in (0.0, LX):
        c.plot([xw, xw], [zmin, H + 2.6], color=F.WALL, lw=3.0, zorder=6)
    for k, (xp, yp) in enumerate(PROBES, 1):
        ep = H + ex * A * np.cos(KX * xp)
        F.probe(c, xp, ep + 0.25, 'P%d' % k, va='bottom')
    F.dim(c, (0.0, H + 2.1), (2 * math.pi / KX, H + 2.1), T('波長 50 m(50 セル)', 'wavelength 50 m (50 cells)'))
    F.dim(c, (88.0, 0.0), (88.0, H), 'H = %g m' % H)
    F.dim(c, (0.0, -0.95), (LX, -0.95), T('L = %g m(Δx = %g m)', 'L = %g m (Δx = %g m)') % (LX, DX))
    F.label(c, 75.0, H + 1.15, T('水面(振幅 a = %g mm = 10⁻³H を 100 倍に描く)' % (A * 1000),
                                 'surface (amplitude a = %g mm = 10⁻³H, drawn ×100)' % (A * 1000)),
            ha='center', va='bottom')
    F.label(c, 1.2, H - 1.4, T('壁', 'wall'), ha='left', va='center')
    F.label(c, LX - 1.2, H - 1.4, T('壁', 'wall'), ha='right', va='center')
    F.label(c, 38.0, H / 2, T('静水 u = 0 から始める(定在波)', 'starts from rest, u = 0 (standing wave)'),
            ha='center', va='center')
    F.label(c, 6.0, -0.45, T('平坦な床 z = 0、無摩擦', 'flat bed z = 0, frictionless'), ha='left', va='center')
    c.set_xlim(-3, LX + 3)
    c.set_ylim(zmin, H + 3.0)
    c.set_xlabel('x (m)')
    c.set_ylabel('z (m)')
    c.set_title(T('(c) 縦断(どの y でも同じ)', '(c) Longitudinal section (the same at every y)'))
    F.save(fig, 'setup.png')


def standing():
    t1, e1 = probe(os.path.join(HERE, 'result', 'probes', 'probe0001.csv'))
    T1 = measure_period(os.path.join(HERE, 'result', 'probes', 'probe0001.csv'))[0]
    nh_csv = os.path.join(NH_DIR, 'result', 'probes', 'probe0001.csv')
    has_nh = os.path.exists(nh_csv)
    fig = F.plt.figure(figsize=(11.0, 6.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], width_ratios=[1.25, 1.0, 1.0], hspace=0.5, wspace=0.42)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[1, 2])

    # (a) プローブ 1 の水位
    a.axhline(0, color=F.TEXT2, lw=0.6)
    a.plot(t1, e1 / A, color=F.SERIES[1], lw=1.1, label=T('静水圧 ENC(この計算)  T = %.3f s' % T1,
                                                         'hydrostatic ENC (this run)  T = %.3f s' % T1))
    if has_nh:
        tn, en = probe(nh_csv)
        Tn = measure_period(nh_csv)[0]
        a.plot(tn, en / A, color=F.SERIES[0], lw=1.1,
               label=T('非静水圧 1 層(test/nhwave_nh)  T = %.3f s' % Tn, 'non-hydrostatic, 1 layer (test/nhwave_nh)  T = %.3f s' % Tn))
    a.set_xlim(0, float(P['tt']))
    a.set_ylim(-1.35, 1.75)
    a.set_yticks([-1, -0.5, 0, 0.5, 1])
    a.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    a.set_ylabel(T('η / a(P1)', 'η / a (P1)'))
    a.set_title(T('(a) 北西の隅のセル P1 の水位(kH = %.2f、波長 50 m、a = %g mm)' % (KX * H, A * 1000),
                  '(a) Water level at the north-west corner cell P1 (kH = %.2f, wavelength 50 m, a = %g mm)' % (KX * H, A * 1000)))
    a.legend(loc='upper left', ncol=2)
    F.grid(a)

    # (b) 周期の数直線
    rows = [(T('厳密 ω² = gk tanh kH', 'exact ω² = gk tanh kH'), TH['exact']),
            (T('1 層 NH の理論', 'one-layer NH theory'), TH['nh_plane']),
            (T('静水圧の理論', 'hydrostatic theory'), TH['plane'])]
    for name, v in rows:
        b.axvline(v, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
        F.label(b, v, 2.55, name, rotation=90, ha='center', va='top', fontsize=7)
    b.plot([T1], [0.6], 'o', ms=6, color=F.SERIES[1], mec='white', mew=0.6, label=T('静水圧 ENC', 'hydrostatic ENC'))
    if has_nh:
        b.plot([Tn], [1.0], 'o', ms=6, color=F.SERIES[0], mec='white', mew=0.6, label=T('非静水圧 ENC', 'non-hydrostatic ENC'))
    b.set_xlim(5.4, 6.7)
    b.set_ylim(0.2, 2.6)
    b.set_yticks([])
    b.spines['left'].set_visible(False)
    b.set_xlabel(T('周期 T (s)', 'period T (s)'))
    b.set_title(T('(b) 周期(P1。理論は ENC の Λ)', '(b) Period (P1; theory with the ENC Λ)'))
    b.legend(loc='lower right', fontsize=7)
    F.grid(b, axis='x')

    # (c) 静水圧の周期の拡大: 連続・ENC(平面)・ENC(壁つき、振り替えなし)・計測
    vals = [(T('連続 √(gH)·k', 'continuous √(gH)·k'), TH['cont']),
            (T('ENC 平面の Λ', 'ENC Λ, plane'), TH['plane']),
            (T('ENC 壁つき(振り替えなし)', 'ENC walled, no reassignment'), TH['wall'])]
    yy = [3, 2, 1]
    for (name, v), y in zip(vals, yy):
        c.plot([v], [y], 'D', ms=5, color=F.THEORY, zorder=4)
        F.note(c, v, y + 0.28, '%s\n%.4f s' % (name, v), ha='center', va='bottom', fontsize=7)
    c.plot([T1], [0], 'o', ms=6, color=F.SERIES[1], mec='white', mew=0.6, zorder=5)
    F.note(c, T1, 0.28, T('この計算 %.4f s' % T1, 'this run %.4f s' % T1), ha='center', va='bottom', fontsize=7)
    c.axvline(T1, color=F.SERIES[1], lw=0.6, ls=':')
    c.set_xlim(5.636, 5.678)
    c.set_ylim(-0.4, 4.2)
    c.set_yticks([])
    c.spines['left'].set_visible(False)
    c.set_xlabel(T('周期 T (s)', 'period T (s)'))
    c.set_title(T('(c) 静水圧の周期の拡大', '(c) Hydrostatic period, zoomed'))
    F.grid(c, axis='x')

    worst, nrun, nref = log_worst(HERE)
    if worst is None:
        d.text(0.5, 0.5, T('行の数が違う(%d / %d)' % (nrun, nref), 'row counts differ (%d / %d)' % (nrun, nref)),
               ha='center', va='center', transform=d.transAxes)
    else:
        log_panel(d, worst, T('(d) Log.txt と reference の差(%d 行)' % nrun, '(d) Log.txt vs reference (%d rows)' % nrun))
    F.save(fig, 'standing_wave.png')
    print('P1 period %.4f s; theory: %s' % (T1, ', '.join('%s %.4f' % kv for kv in TH.items())))
    print('Log worst quanta per column:', dict(zip(LOG_COLS, worst)) if worst else (nrun, nref))


def dispersion():
    """走査(scan/)の周期から位相速度比を描く。scan/ がなければ何もしない。"""
    pts = {'hydro': [], 'nh': []}
    for d in sorted(glob.glob(os.path.join(HERE, 'scan', '*'))):
        name = os.path.basename(d)
        nh = name.startswith('nh_')
        csv = os.path.join(d, 'result', 'probes', 'probe0002.csv' if nh else 'probe0001.csv')
        if not os.path.exists(csv):
            continue
        parts = (name[3:] if nh else name).split('_')
        if nh and (len(parts) != 3 or parts[2] != 's2'):
            continue                       # nh_<モード>_h<水深>_s2 だけ
        if not nh and not name.endswith('_dt0.02_rk1_hc0'):
            continue                       # 既定の dt・適応 RK あり
        mode, h0 = parts[0], float(parts[1][1:])
        k = math.hypot(KX, KX if mode == 'xy' else 0.0)
        Tm = measure_period(csv)[0]
        if np.isfinite(Tm):
            pts['nh' if nh else 'hydro'].append((mode, k * h0, 2 * math.pi / (math.sqrt(G * h0) * k) / Tm))
    if not pts['hydro'] and not pts['nh']:
        print('dispersion.png: no scan/ results; the existing figure is kept')
        return
    kH = np.linspace(0.02, 3.0, 300)
    fig, ax = F.figure(1, 1, width=11.0, height=4.2)
    # 色はユーザーガイドの図の説明(docs/users_guide/shallow_water.md の dispersion.png)に合わせる:
    # 静水圧 = 橙、非静水圧 = 青、厳密な分散関係 = 灰色の実線。test/nhwave・nhwave_nh の他の図も同じ割り当て。
    ax.plot(kH, np.sqrt(np.tanh(kH) / kH), color=F.TEXT2, lw=1.3, label=T('厳密 ω² = gk tanh kH', 'exact ω² = gk tanh kH'))
    ax.plot(kH, 1.0 / np.sqrt(1.0 + kH ** 2 / 4.0), color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
            label=T('1 層 NH の理論 ω² = gHk²/(1 + (kH)²/4)', 'one-layer NH theory ω² = gHk²/(1 + (kH)²/4)'))
    ax.plot(kH, np.ones_like(kH), color=F.THEORY, lw=1.0, ls=':', label=T('静水圧(分散なし)', 'hydrostatic (no dispersion)'))
    for key, col, lab in (('hydro', F.SERIES[1], T('静水圧 ENC', 'hydrostatic ENC')),
                          ('nh', F.SERIES[0], T('非静水圧 ENC', 'non-hydrostatic ENC'))):
        for mode, mk in (('x', 'o'), ('xy', 's')):
            p = sorted((a, r) for m, a, r in pts[key] if m == mode)
            if not p:
                continue
            p = np.array(p)
            ax.plot(p[:, 0], p[:, 1], mk, ms=7, color=col, mec='white', mew=1.0, ls='none',
                    label=lab + T('(%s)' % ('x モード' if mode == 'x' else '対角モード'), ' (%s mode)' % ('x' if mode == 'x' else 'diagonal')))
    ax.set_xlim(0, 3.0)
    ax.set_ylim(0.45, 1.08)
    ax.set_xlabel('kH')
    ax.set_ylabel(T('位相速度比 c / √(gH)', 'phase-speed ratio c / √(gH)'))
    ax.set_title(T('分散関係(Δx = 1 m、kΔx = 0.13〜0.18。水深 h₀ を変えて kH を振る)',
                   'Dispersion relation (Δx = 1 m, kΔx = 0.13–0.18; kH varied through the depth h₀)'))
    ax.legend(loc='lower left', ncol=2)
    F.grid(ax)
    F.save(fig, 'dispersion.png')


if __name__ == '__main__':
    setup()
    standing()
    dispersion()
