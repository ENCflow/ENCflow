#!/usr/bin/env python3
"""test/nhsolitary の図: 平坦な水路を進む孤立波(1 層の非静水圧補正の非線形の検証)。

  python3 Fig.py        → figs/setup.png(配置)・figs/profiles.png(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt(水路・格子・水深・プローブ)と、初期の波を作る user routine の定数(src/user_initial.f90 の
solitary_profile: x0 = 50 m、a/H = 0.1)から描く。結果図は ./Run.sh の結果(result/H00NN.txt・FILENUMBER.csv・
result/Log.txt と reference/Log.txt)だけを読み、波頂の位置と高さ・波形の比べ方は Solitary.py の load・analyze を
使う。静水圧(param_h.txt)と活性集合(param_a.txt)は Run.sh が回さないので、この図には描かない
(./encflow param_h.txt などの後に python3 Solitary.py で表にする)。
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
from Solitary import load, analyze, G  # noqa: E402

AREL = 0.1                                # a / H(user_initial.f90 の wave_solitary)
X0 = 50.0                                 # 初期の波頂の位置 (m)(solitary_profile の x0)
LOG_COLS = ['S', 'Runge', 'ex_flux', 'Cn_max', 'h_max', 'V_max', 'Q_max']
SKIP = {'Runge'}                          # Run.sh の SKIPCOLS = 4(Runge の列は比べない)
RES = os.path.join(HERE, 'result')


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
KS = math.sqrt(3.0 * A / (4.0 * H ** 3))  # KdV の孤立波の幅の係数(初期の波形)
C = math.sqrt(G * (H + A))                # 孤立波の速さ
PROBES = [((i - 0.5) * DX, LY - (j - 0.5) * DX) for i, j in P['pbxy']]   # j は北から数える
ROW = NY // 2                             # Solitary.load が読む行(北から ROW + 1 行目)


def eta0(x, a=A, ks=KS, xc=X0):
    return a / np.cosh(ks * (x - xc)) ** 2


def kdv_lead(gamma=1.0 / 8.0):
    """分散係数 gamma の KdV で、初期の a sech²(k(x − x₀))(k² = 3a/(4H³))が残す先頭の孤立波の振幅 / a。
    逆散乱の最大の固有値 s k(s(s + 1) = 1/(3γ))から 6γs²。γ = 1/6(KdV)なら 1、γ = 1/8(1 層)なら 1.094。"""
    s = 0.5 * (-1.0 + math.sqrt(1.0 + 4.0 / (3.0 * gamma)))
    return 6.0 * gamma * s * s


def read_log(path):
    """Log.txt の時刻の行の文字列の並び(列: 時刻、進捗、S、Runge、ex_flux、Cn_max、h_max、V_max、Q_max)。"""
    return [ln.split() for ln in open(path) if len(ln.split()) >= 9 and ':' in ln.split()[0]]


def seconds(s):
    hh, mm, ss = s.split(':')
    return 3600.0 * float(hh) + 60.0 * float(mm) + float(ss)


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


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(3, 2, height_ratios=[0.8, 1.0, 1.15], width_ratios=[1.45, 1.0], hspace=0.55, wspace=0.22)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, :])
    c = fig.add_subplot(gs[2, 0])
    d = fig.add_subplot(gs[2, 1])

    # (a) 平面: 初期の水位と、理論の速さで進んだ波頂の位置
    xe = np.linspace(0, LX, NX + 1)
    ye = np.linspace(0, LY, NY + 1)
    xc = (np.arange(NX) + 0.5) * DX
    cmap = LinearSegmentedColormap.from_list('eta', ['#ffffff', F.SERIES[0]])
    field = eta0(xc)[None, :] / A * np.ones((NY, 1))
    a.pcolormesh(xe, ye, field, cmap=cmap, vmin=0, vmax=1, shading='flat', rasterized=True)
    a.plot([0, LX, LX, 0, 0], [0, 0, LY, LY, 0], color=F.WALL, lw=2.5, solid_joinstyle='miter', zorder=6)
    for t in (20, 40, 60):
        xt = X0 + C * t
        a.plot([xt, xt], [0, LY], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)), zorder=4)
        F.note(a, xt, LY + 0.5, '%d s' % t, ha='center', va='bottom')
    F.note(a, X0, LY + 0.5, '0 s', ha='center', va='bottom')
    for k, (x, y) in enumerate(PROBES, 1):
        F.probe(a, x, y, 'P%d' % k, va='bottom')
    F.arrow(a, (X0 + 9.0, 0.22 * LY), (X0 + 34.0, 0.22 * LY), color=F.FLOW, lw=1.4)
    F.label(a, X0 + 36.0, 0.22 * LY, 'c = √(g(H + a)) = %.2f m/s' % C, ha='left', va='center')
    a.set_xlim(-3, LX + 3)
    a.set_ylim(-0.6, LY + 2.6)
    a.set_yticks([0, LY / 2, LY])
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面: 初期の水位 η/a と、理論の速さで進んだ波頂の位置(破線。幅方向を拡大して描く)',
                  '(a) Plan: initial level η/a and the crest positions at the theoretical speed (dashed; width exaggerated)'))

    # (b) 縦断: 平坦な床と静水面、初期の孤立波(実寸)
    x = np.linspace(0, LX, 3001)
    zmin = -0.45
    b.fill_between([0, LX], zmin, 0, color=F.GROUND, lw=0, zorder=1)
    b.plot([0, LX], [0, 0], color=F.GROUND_LINE, lw=0.9, zorder=3)
    b.fill_between(x, 0, H + eta0(x), color=F.WATER, lw=0, zorder=2)
    b.plot(x, H + eta0(x), color=F.WATER_LINE, lw=1.2, zorder=4)
    for xw in (0.0, LX):
        b.plot([xw, xw], [zmin, H + 0.45], color=F.WALL, lw=3.0, zorder=6)
    for k, (xp, yp) in enumerate(PROBES, 1):
        F.probe(b, xp, H + 0.04, 'P%d' % k, va='bottom')
    F.dim(b, (0.0, -0.25), (LX, -0.25), T('L = %g m(%d セル、Δx = %g m = H/%d)', 'L = %g m (%d cells, Δx = %g m = H/%d)')
          % (LX, NX, DX, round(H / DX)))
    F.dim(b, (275.0, 0.0), (275.0, H), 'H = %g m' % H)
    F.arrow(b, (X0 + 12.0, H + 0.2), (X0 + 40.0, H + 0.2), color=F.FLOW, lw=1.4)
    F.label(b, X0, H + 0.24, T('a = %g m(a/H = %g)' % (A, AREL), 'a = %g m (a/H = %g)' % (A, AREL)),
            ha='center', va='bottom')
    F.label(b, 150.0, H / 2, T('平坦な床 z = 0、無摩擦。四方は壁', 'flat bed z = 0, frictionless; walls on all four sides'),
            ha='center', va='center')
    b.set_xlim(-3, LX + 3)
    b.set_ylim(zmin, H + 0.5)
    b.set_xlabel('x (m)')
    b.set_ylabel('z (m)')
    b.set_title(T('(b) 縦断(どの y でも同じ。水面は実寸)', '(b) Longitudinal section (the same at every y; surface at true scale)'))

    # (c) 初期の波の拡大: セルの値と式
    xx = np.linspace(X0 - 16.0, X0 + 16.0, 801)
    sel = np.abs(xc - X0) < 16.0
    xs, es = F.steps(xc[sel], eta0(xc[sel]) / A)
    c.plot(xx, eta0(xx) / A, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('式 a sech²(k(x − x₀))', 'formula a sech²(k(x − x₀))'))
    c.plot(xs, es, color=F.WATER_LINE, lw=1.1, label=T('セルの初期値(Δx = %g m)' % DX, 'initial cell values (Δx = %g m)' % DX))
    w = 1.0 / KS
    F.dim(c, (X0 - w, 0.42), (X0 + w, 0.42), '2/k = %.1f m' % (2 * w), offset=(0, 0.0))
    F.note(c, X0 + 16.0, 0.95, T('k = √(3a/(4H³)) = %.3f /m\nu = cη/(H + η)、v = 0' % KS,
                               'k = √(3a/(4H³)) = %.3f /m\nu = cη/(H + η), v = 0' % KS), ha='right', va='top')
    c.set_xlim(X0 - 16.0, X0 + 16.0)
    c.set_ylim(-0.05, 1.12)
    c.set_xlabel('x (m)')
    c.set_ylabel('η / a')
    c.set_title(T('(c) 初期の波(x₀ = %g m のまわり)' % X0, '(c) Initial wave (around x₀ = %g m)' % X0))
    c.legend(loc='upper left', fontsize=7.5)
    F.grid(c)

    # (d) 横断: 32 行と壁、プローブと解析の行
    for j in range(NY):
        y0 = LY - (j + 1) * DX
        if j in (0, NY - 1):
            F.rect(d, 0.0, y0, 1.0, DX, F.SERIES[1], ec='white', lw=0.4, alpha=0.75)
        else:
            F.rect(d, 0.0, y0, 1.0, DX, F.WATER, ec='white', lw=0.4)
    d.plot([0, 1], [0, 0], color=F.WALL, lw=3.0)
    d.plot([0, 1], [LY, LY], color=F.WALL, lw=3.0)
    jp = int(P['pbxy'][0][1])
    yp = LY - (jp - 0.5) * DX
    ya = LY - (ROW + 0.5) * DX
    d.annotate('', xy=(1.02, yp), xytext=(1.25, yp), arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8))
    F.note(d, 1.28, yp + 0.05, T('プローブ P1〜P3 の行(北から %d 行目)' % jp, 'row of probes P1–P3 (row %d from the north)' % jp),
           va='bottom', ha='left')
    d.annotate('', xy=(1.02, ya), xytext=(1.25, ya), arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8))
    F.note(d, 1.28, ya - 0.05, T('Solitary.py が読む行(%d 行目)' % (ROW + 1), 'row read by Solitary.py (row %d)' % (ROW + 1)),
           va='top', ha='left')
    for yw, txt in ((LY - DX / 2, T('壁に接する行(斜めのエッジが欠ける)', 'row on the wall (diagonal edges missing)')),
                    (DX / 2, T('壁に接する行', 'row on the wall'))):
        d.annotate('', xy=(1.02, yw), xytext=(1.25, yw), arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8))
        F.note(d, 1.28, yw, txt, va='center', ha='left')
    F.label(d, -0.08, LY + 0.25, T('北の壁', 'north wall'), ha='left', va='bottom')
    F.label(d, -0.08, -0.25, T('南の壁', 'south wall'), ha='left', va='top')
    F.dim(d, (-0.22, 0.0), (-0.22, LY), T('幅 %g m\n%d 行' % (LY, NY), 'width %g m\n%d rows' % (LY, NY)))
    d.set_xlim(-0.75, 3.6)
    d.set_ylim(-1.3, LY + 1.3)
    d.axis('off')
    d.set_title(T('(d) 横断(1 行 = Δy = %g m)' % DX, '(d) Cross-section (one row = Δy = %g m)' % DX))
    F.save(fig, 'setup.png')


def crest_rows():
    """H00NN.txt ごとの時刻、Solitary.load の行と壁に接する行(北・南)の最大の η。"""
    times = {}
    for ln in open(os.path.join(RES, 'FILENUMBER.csv')):
        if ln.startswith('#'):
            continue
        cc = ln.split(',')
        times[int(cc[0])] = float(cc[2])
    out = []
    for f in sorted(glob.glob(os.path.join(RES, 'H[0-9][0-9][0-9][0-9].txt'))):
        k = int(os.path.basename(f)[1:5])
        if k >= 9998:
            continue
        e = np.loadtxt(f) - H
        out.append((times[k], e[ROW].max(), e[0].max(), e[-1].max()))
    return np.array(out)


def profiles():
    r = analyze(RES, DX, H)
    prof = load(RES)
    a0 = r['a0']
    xc = (np.arange(len(prof[0][1])) + 0.5) * DX
    rows = r['rows']
    fig = F.plt.figure(figsize=(11.0, 8.4))
    gs = fig.add_gridspec(3, 3, height_ratios=[1.0, 1.05, 1.0], width_ratios=[1.0, 1.0, 0.95], hspace=0.62, wspace=0.42)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, :2])
    c = fig.add_subplot(gs[1, 2])
    d = fig.add_subplot(gs[2, :2])
    e = fig.add_subplot(gs[2, 2])

    # (a) 中央の行の水面を 20 s ごとに、初期の波形を理論の速さで動かしたものと重ねる
    shown = [(t, h) for t, h in prof if abs(t / 20.0 - round(t / 20.0)) < 1e-6]
    for n, (t, h) in enumerate(shown):
        a.plot(xc, (h - H) / a0, color=F.SERIES[0], lw=1.1, label=T('この計算(北から %d 行目)' % (ROW + 1),
                                                                    'this run (row %d from the north)' % (ROW + 1)) if n == 0 else None)
        a.plot(xc, eta0(xc, a0, KS, X0 + r['c_th'] * t) / a0, color=F.THEORY, lw=0.8, ls=(0, (4, 2)),
               label=T('初期の波形を c = √(g(H + a₀)) で動かしたもの', 'initial shape moved at c = √(g(H + a₀))') if n == 0 else None)
        ic = int(np.argmax(h))
        F.note(a, xc[ic], (h[ic] - H) / a0 + 0.08, '%.0f s' % t, ha='center', va='bottom')
    for k, (xp, yp) in enumerate(PROBES, 1):
        a.axvline(xp, color=F.TEXT2, lw=0.6, ls=':')
        F.note(a, xp + 1.5, -0.24, 'P%d' % k, ha='left', va='bottom')
    a.axhline(0, color=F.TEXT2, lw=0.6)
    a.set_xlim(0, LX)
    a.set_ylim(-0.28, 1.75)
    a.set_xlabel('x (m)')
    a.set_ylabel('η / a₀')
    a.set_title(T('(a) 水面の推移(0・20・40・60 s)', '(a) Water surface at 0, 20, 40 and 60 s'))
    a.legend(loc='upper center', ncol=2)
    F.grid(a)

    # (b) 60 s の波形の拡大: 波形の比べ方(±15 m)と後続波の区間(後ろ 15〜60 m)
    tN, hN = prof[-1]
    xN = rows[-1, 1]
    aN = rows[-1, 2]
    shift = xN - X0
    h0 = prof[0][1]
    h0s = np.interp(xc - shift, xc, h0, left=H, right=H)
    b.axvspan(xN - 15.0, xN + 15.0, color=F.WINDOW, lw=0, zorder=0)
    b.axvspan(xN - 60.0, xN - 15.0, color=F.BAND, lw=0, zorder=0)
    F.note(b, xN, 1.7, T('波形の RMS 差の区間\n(±15 m)', 'shape RMS window\n(±15 m)'), ha='center', va='top')
    F.note(b, xN - 37.5, 1.7, T('後続波の区間\n(後ろ 15〜60 m)', 'trailing-wave window\n(15–60 m behind)'),
           ha='center', va='top')
    b.axhline(0, color=F.TEXT2, lw=0.6)
    xx = np.linspace(xN - 75.0, xN + 25.0, 2001)
    b.plot(xc, (h0s - H) / a0, color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
           label=T('初期の波形を波頂の移動量だけずらしたもの', 'initial shape shifted by the crest displacement'))
    b.plot(xx, eta0(xx, aN, math.sqrt(aN / H ** 3), xN) / a0, color=F.THEORY, lw=0.9, ls=':',
           label=T('1 層モデルの孤立波(同じ高さ、k² = a/H³)', 'one-layer solitary wave (same height, k² = a/H³)'))
    b.plot(xc, (hN - H) / a0, color=F.SERIES[0], lw=1.2, label=T('この計算 %.0f s' % tN, 'this run, %.0f s' % tN))
    F.note(b, xN + 6.0, 0.62, T('RMS 差 %.3f a₀\n高さ %.3f a₀' % (r['rms'], aN / a0),
                              'RMS difference %.3f a₀\nheight %.3f a₀' % (r['rms'], aN / a0)), ha='left', va='center')
    F.note(b, xN - 37.5, 0.25, T('最大 |η| = %.3f a₀' % r['trail'], 'max |η| = %.3f a₀' % r['trail']), ha='center', va='bottom')
    b.set_xlim(xN - 75.0, xN + 25.0)
    b.set_ylim(-0.15, 1.78)
    b.set_xlabel('x (m)')
    b.set_ylabel('η / a₀')
    b.set_title(T('(b) %.0f s の波形の拡大' % tN, '(b) Waveform at %.0f s, zoomed' % tN))
    b.legend(loc='upper left', bbox_to_anchor=(0.0, 0.74), fontsize=7.5)
    F.grid(b)

    # (c) 波頂の高さ: Log.txt の h_max(1 s ごと)と、中央の行・壁に接する行(5 s ごと)
    lg = read_log(os.path.join(RES, 'Log.txt'))
    tl = np.array([seconds(v[0]) for v in lg])
    hm = np.array([float(v[6]) for v in lg])
    cr = crest_rows()
    lead = kdv_lead()
    c.axhline(1.0, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    c.axhline(lead, color=F.THEORY, lw=0.9, ls=':')
    F.note(c, float(P['tt']) - 1.0, 1.0 - 0.004, T('KdV の孤立波(形を保つ)', 'KdV solitary wave (keeps its shape)'),
           ha='right', va='top', fontsize=7)
    F.note(c, 1.0, lead + 0.004, T('1 層の KdV が残す先頭の波 %.3f' % lead, 'lead wave left by the one-layer KdV, %.3f' % lead),
           ha='left', va='bottom', fontsize=7)
    c.plot(tl, (hm - H) / a0, color=F.SERIES[0], lw=1.1, label=T('Log.txt の h_max', 'h_max in Log.txt'))
    c.plot(cr[:, 0], cr[:, 1] / a0, 'o', ms=4, color=F.SERIES[0], mec='white', mew=0.6,
           label=T('%d 行目(H ファイル)' % (ROW + 1), 'row %d (H files)' % (ROW + 1)))
    c.plot(cr[:, 0], 0.5 * (cr[:, 2] + cr[:, 3]) / a0, 's', ms=4, color=F.SERIES[1], mec='white', mew=0.6,
           label=T('壁に接する行', 'rows on the walls'))
    c.set_xlim(0, float(P['tt']))
    c.set_ylim(0.895, 1.115)
    c.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    c.set_ylabel(T('波頂の高さ a(t) / a₀', 'crest height a(t) / a₀'))
    c.set_title(T('(c) 波頂の高さ', '(c) Crest height'))
    c.legend(loc='lower right', fontsize=7)
    F.grid(c)

    # (d) 波頂の位置の、理論の速さからのずれ
    sel = rows[:, 0] > 0
    dev = rows[:, 1] - (X0 + r['c_th'] * rows[:, 0])
    tt = np.linspace(0, float(P['tt']), 2)
    p1 = np.polyfit(rows[sel, 0], rows[sel, 1], 1)
    d.axhline(0, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('c = √(g(H + a₀)) = %.4f m/s' % r['c_th'],
                                                                 'c = √(g(H + a₀)) = %.4f m/s' % r['c_th']))
    d.plot(tt, np.polyval(p1, tt) - (X0 + r['c_th'] * tt), color=F.SERIES[0], lw=0.8, ls=(0, (2, 2)),
           label=T('回帰直線 c_fit = %.4f m/s(%.4f c)' % (r['c_fit'], r['c_fit'] / r['c_th']),
                   'regression line c_fit = %.4f m/s (%.4f c)' % (r['c_fit'], r['c_fit'] / r['c_th'])))
    d.plot(rows[:, 0], dev, 'o', ms=4.5, color=F.SERIES[0], mec='white', mew=0.6,
           label=T('この計算の波頂(放物線で補間)', 'crest of this run (parabolic interpolation)'))
    d.set_xlim(-1, float(P['tt']) + 1)
    d.set_ylim(-0.5, 0.75)
    d.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    d.set_ylabel(T('x_c − (x₀ + c t) (m)', 'x_c − (x₀ + c t) (m)'))
    d.set_title(T('(d) 波頂の位置の、理論の速さからのずれ(Δx = %g m)' % DX,
                  '(d) Crest position relative to the theoretical speed (Δx = %g m)' % DX))
    d.legend(loc='upper left', fontsize=7.5)
    F.grid(d)

    worst, nrun, nref = log_worst(HERE)
    if worst is None:
        e.text(0.5, 0.5, T('行の数が違う(%d / %d)' % (nrun, nref), 'row counts differ (%d / %d)' % (nrun, nref)),
               ha='center', va='center', transform=e.transAxes)
    else:
        log_panel(e, worst, T('(e) Log.txt と reference の差(%d 行)' % nrun, '(e) Log.txt vs reference (%d rows)' % nrun))
    F.save(fig, 'profiles.png')
    print('a0 %.4f  c_fit %.4f  c_th %.4f  ratio %.4f  aN/a0 %.4f  RMS %.4f  trail %.4f  lead(KdV, 1/8) %.4f'
          % (a0, r['c_fit'], r['c_th'], r['c_fit'] / r['c_th'], aN / a0, r['rms'], r['trail'], lead))
    print('crest rows (t, mid, N wall, S wall):', ' '.join('(%.0f %.4f %.4f %.4f)' % tuple(v) for v in cr[::4]))
    print('Log worst quanta per column:', dict(zip(LOG_COLS, worst)) if worst else (nrun, nref))


if __name__ == '__main__':
    setup()
    profiles()
