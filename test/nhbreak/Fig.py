#!/usr/bin/env python3
"""test/nhbreak の図: 砕波性孤立波の海浜遡上(非静水圧補正の砕波スイッチ)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/runup.webp(遡上)・figs/result_log.webp(判定する Log.txt)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt、斜面の式(Runup.py の z_of = src/user_geoinfo.f90 の beach_slope)、孤立波の式
(src/user_initial.f90 の solitary_profile: x0 = 50 m)から描く。runup.webp は ./Run.sh の結果(result/。
非静水圧 + 砕波スイッチ)の水深分布を読み、比較の構成の結果 result_h/(./encflow param_h.txt。静水圧)、
result_x_base_ns/(python3 Diag.py --run base_ns。スイッチなし)、result_nb/(./encflow param_nb.txt。
非砕波の小さな波)があれば重ねる(なければその系列を描かない)。遡上高は湿潤前縁(中央行で h > 1 cm、
param_nb は 1 mm)の地盤高 − H で、2 s ごとの出力と、全ステップの最大水深(H9999.txt)の 2 通りで測る。
砕波セルは出力の水面に砕波スイッチの規則(8 近傍への |Δη|/距離の最大 > 0.2、縁 8 セル)を当てた目安。
result_log.webp は result/Log.txt を reference/Log.txt と比べる(Compare_ref.sh と同じ、印字の最終桁を
単位にした差。全列を比べ、差 0 だけが合格)。計算本体の外。numpy・matplotlib。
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
from Runup import z_of, H, XT, COT, HTHR  # noqa: E402

DX = 0.25
X0 = 50.0                                 # 孤立波の初期の波頂(solitary_profile と対)
XS = XT + H * COT                         # 静水汀線 x = 169.85 m
LAW_B = 0.918 * 0.28 ** 0.606             # Synolakis (1987) の砕波の遡上則(a/H = 0.28)
LAW_NB = 2.831 * np.sqrt(COT) * 0.0185 ** 1.25   # 同、非砕波の遡上則(a/H = 0.0185)
SLOPE, MARGIN, HMIN, DD = 0.2, 8, 0.05, 0.001     # param.txt の nh_break_slope・nh_break_margin・nh_hmin、既定の dd
RUNS = [('result', 0, '-', T('非静水圧 + 砕波スイッチ(param.txt)', 'NH + breaking switch (param.txt)'), HTHR),
        ('result_h', 1, '-', T('静水圧(param_h.txt)', 'hydrostatic (param_h.txt)'), HTHR),
        ('result_x_base_ns', 2, (0, (4, 2)), T('非静水圧、スイッチなし(Diag.py base_ns)', 'NH, no switch (Diag.py base_ns)'), HTHR),
        ('result_nb', 3, '-', T('非砕波 a/H = 0.0185(param_nb.txt)', 'non-breaking a/H = 0.0185 (param_nb.txt)'), 0.001)]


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


def solitary(x, a, h=H):
    k = np.sqrt(3 * a / (4 * h ** 3))
    return a / np.cosh(k * (x - X0)) ** 2


def file_times(rdir):
    out = {}
    for ln in open(os.path.join(rdir, 'FILENUMBER.csv')):
        if ln.startswith('#'):
            continue
        c = ln.split(',')
        out[int(c[0])] = float(c[2])
    return out


def snapshots(rdir):
    """(時刻, 水深の 2 次元配列) の並び(9998・9999 と時刻のない番号を除く)。"""
    times = file_times(rdir)
    out = []
    for f in sorted(glob.glob(os.path.join(rdir, 'H[0-9][0-9][0-9][0-9].txt'))):
        k = int(os.path.basename(f)[1:5])
        if k >= 9998 or k not in times:
            continue
        out.append((times[k], np.loadtxt(f)))
    return out


def front(h_row, x, thr):
    """湿潤前縁(h > thr の最も東のセル)の位置と遡上高 R = z − H。"""
    wet = np.where(h_row > thr)[0]
    xf = x[wet[-1]] if len(wet) else np.nan
    return xf, z_of(xf) - H


def breaking_cells(h, x):
    """砕波スイッチ(型 3)の規則を出力の水面に当てた目安: 砕波セルと、縁を含む静水圧のセル(どちらも 2 次元の真偽)。"""
    ny, nx = h.shape
    eta = h + z_of(x)[None, :]
    wet = h >= DD
    bb = np.zeros_like(h)
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        w = DX * np.hypot(di, dj)
        sh = np.zeros_like(h)
        shw = np.zeros_like(wet)
        ys, yd = slice(max(dj, 0), ny + min(dj, 0)), slice(max(-dj, 0), ny + min(-dj, 0))
        xs, xd = slice(max(di, 0), nx + min(di, 0)), slice(max(-di, 0), nx + min(-di, 0))
        sh[yd, xd] = eta[ys, xs]
        shw[yd, xd] = wet[ys, xs]
        bb = np.maximum(bb, np.where(shw, np.abs(sh - eta) / w, 0.0))
    act = h >= HMIN
    brk = (bb > SLOPE) & act
    m = brk.copy()
    for _ in range(MARGIN):
        mm = m.copy()
        mm[1:, :] |= m[:-1, :]
        mm[:-1, :] |= m[1:, :]
        mm[:, 1:] |= m[:, :-1]
        mm[:, :-1] |= m[:, 1:]
        mm[1:, 1:] |= m[:-1, :-1]
        mm[:-1, :-1] |= m[1:, 1:]
        mm[1:, :-1] |= m[:-1, 1:]
        mm[:-1, 1:] |= m[1:, :-1]
        m = mm & act
    return brk, m


# ---------------------------------------------------------------- 配置図
def setup():
    p = param(os.path.join(HERE, 'param.txt'))
    lx, ly, nx, ny = p['lx'], p['ly'], int(p['nx']), int(p['ny'])
    dx = lx / nx
    xc = (np.arange(nx) + 0.5) * dx
    z = z_of(xc)
    fig = F.plt.figure(figsize=(11.0, 5.8))
    gs = fig.add_gridspec(2, 3, height_ratios=[0.6, 1.25], width_ratios=[1.0, 1.0, 0.95], hspace=0.42, wspace=0.34)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, :2])
    c = fig.add_subplot(gs[1, 2])

    # (a) 平面(y は 10 倍に引き伸ばして描く)
    ys = 10.0
    F.rect(a, 0, 0, XS, ly * ys, F.WATER)
    F.rect(a, XS, 0, lx - XS, ly * ys, F.GROUND)
    F.rect(a, XT, 0, XS - XT, ly * ys, F.WATER, zorder=2, alpha=0.5, ec='none')
    for xs, ysg in (([0, lx], [0, 0]), ([0, lx], [ly * ys, ly * ys]), ([0, 0], [0, ly * ys]), ([lx, lx], [0, ly * ys])):
        a.plot(xs, ysg, color=F.WALL, lw=2.4, solid_capstyle='butt', zorder=4)
    a.plot([XT, XT], [0, ly * ys], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)), zorder=3)
    a.plot([X0, X0], [0, ly * ys], color=F.WATER_LINE, lw=2.0, zorder=3)
    F.arrow(a, (X0 + 3, ly * ys * 0.22), (X0 + 30, ly * ys * 0.22), color=F.FLOW)
    F.label(a, X0 - 3, ly * ys * 0.22, T('孤立波の波頂\nx₀ = 50 m', 'solitary-wave\ncrest x₀ = 50 m'), ha='right', va='center')
    F.label(a, 100, ly * ys * 0.8, T('水深 H = 1 m(平ら)', 'depth H = 1 m (flat)'), ha='center', va='center')
    F.label(a, XT - 2, ly * ys * 0.22, T('斜面の脚 x = 150 m', 'toe x = 150 m'), ha='right', va='center')
    F.label(a, XS + 4, ly * ys * 0.8, T('乾いた斜面 1:19.85(静水汀線 x = %.2f m)' % XS, 'dry slope 1:19.85 (shoreline x = %.2f m)' % XS),
            ha='left', va='center')
    for k, (i, j) in enumerate(p['probes'], 1):
        F.probe(a, (i - 0.5) * dx, (j - 0.5) * (ly / ny) * ys, 'P%d' % k)
    F.dim(a, (0, -14), (lx, -14), T('260 m(1040 セル、Δx = 0.25 m)', '260 m (1040 cells, Δx = 0.25 m)'))
    F.dim(a, (lx + 6, 0), (lx + 6, ly * ys), T('8 m\n32 セル', '8 m\n32 cells'), offset=(12, 0))
    F.note(a, lx, ly * ys + 6, T('四辺とも壁。y は 10 倍に拡大', 'walls on all four sides; y stretched 10×'), ha='right', va='bottom')
    a.set_xlim(-6, lx + 28)
    a.set_ylim(-24, ly * ys + 14)
    a.axis('off')
    a.set_title(T('(a) 平面', '(a) Plan'))

    # (b) 縦断(初期)
    F.section(b, xc, z, np.maximum(H + solitary(xc, 0.28), z), zmin=-0.25, cells=False)
    F.dim(b, (12, 0), (12, H), 'H = 1 m')
    F.dim(b, (X0 + 14, H), (X0 + 14, H + 0.28), 'a = 0.28 m', offset=(26, 0))
    b.plot([XS - 3, XS + LAW_B * COT + 12], [H + LAW_B] * 2, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=6)
    F.label(b, XS + LAW_B * COT + 14, H + LAW_B, T('実験則の遡上高 R = %.3f H' % LAW_B, 'run-up law R = %.3f H' % LAW_B),
            ha='left', va='center')
    F.label(b, 205, 1.6, T('斜面 1:19.85', 'slope 1:19.85'), ha='left', va='center')
    F.label(b, 100, 0.5, T('孤立波 η = a sech²(k(x − x₀))、k = √(3a/(4H³))\n流速 u = cη/(H + η)、c = √(g(H + a))',
                          'solitary wave η = a sech²(k(x − x₀)), k = √(3a/(4H³))\nvelocity u = cη/(H + η), c = √(g(H + a))'),
            ha='center', va='center', linespacing=1.5)
    for k, (i, j) in enumerate(p['probes'], 1):
        xp = (i - 0.5) * dx
        b.plot([xp] * 2, [max(H, z_of(xp)), max(H, z_of(xp)) + 0.12], color=F.TEXT, lw=0.8, zorder=6)
        F.note(b, xp, max(H, z_of(xp)) + 0.14, 'P%d' % k, ha='center', va='bottom', color=F.TEXT)
    b.set_xlim(0, lx)
    b.set_ylim(-0.25, 2.3)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 縦断(t = 0)', '(b) Longitudinal section (t = 0)'))
    F.grid(b)

    # (c) 汀線付近の拡大と、静水圧に切り替える条件
    m = (xc > 135) & (xc < 200)
    F.section(c, xc[m], z[m], np.maximum(H, z[m]), zmin=0.0, cells=False)
    c.plot([XS, 200], [H + LAW_B] * 2, color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    F.note(c, 199, H + LAW_B + 0.03, T('実験則の遡上高', 'run-up law'), ha='right', va='bottom')
    for k, (i, j) in enumerate(p['probes'], 1):
        F.probe(c, (i - 0.5) * dx, max(H, z_of((i - 0.5) * dx)), 'P%d' % k)
    c.plot([XS], [H], ls='none', marker='v', ms=6, color=F.WATER_LINE, zorder=6)
    F.label(c, 199, H - 0.12, T('静水汀線\nx = %.2f m' % XS, 'still shoreline\nx = %.2f m' % XS), ha='right', va='top')
    F.label(c, 136.5, 2.45, T('遡上高 R = 湿潤前縁の z − H\n(中央行で h > 1 cm)', 'run-up R = z − H of the wet front\n(h > 1 cm on the centre row)'),
            ha='left', va='top')
    c.set_xlim(135, 200)
    c.set_ylim(0.0, 2.6)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    c.set_title(T('(c) 汀線付近', '(c) Near the shoreline'))
    F.grid(c)
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果: 遡上
def runup():
    have = [r for r in RUNS if os.path.isdir(os.path.join(HERE, r[0]))]
    data = {d: snapshots(os.path.join(HERE, d)) for d, *_ in have}
    fig = F.plt.figure(figsize=(11.0, 7.0))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], hspace=0.45, wspace=0.3)
    a = fig.add_subplot(gs[0, :2])
    b = fig.add_subplot(gs[0, 2])
    cs = [fig.add_subplot(gs[1, k]) for k in range(3)]

    # (a) 遡上高 R(t)/H(2 s ごとの出力)
    a.axhline(LAW_B, color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
              label=T('砕波の遡上則 0.918 (a/H)^0.606 = %.3f' % LAW_B, 'breaking run-up law 0.918 (a/H)^0.606 = %.3f' % LAW_B))
    summary = []
    for dname, k, ls, lab, thr in have:
        x = (np.arange(data[dname][0][1].shape[1]) + 0.5) * DX
        jc = data[dname][0][1].shape[0] // 2
        r = np.array([(t, front(h[jc], x, thr)[1]) for t, h in data[dname]])
        hmax = np.loadtxt(os.path.join(HERE, dname, 'H9999.txt'))
        rall = front(hmax[jc], x, thr)[1]
        rows = [front(hmax[j], x, thr)[1] for j in range(hmax.shape[0])]
        summary.append((dname, k, lab, r[:, 1].max(), r[np.argmax(r[:, 1]), 0], rall, min(rows), max(rows)))
        if dname != 'result_nb':
            a.plot(r[:, 0], r[:, 1] / H, color=F.SERIES[k], lw=1.1, ls=ls, marker='o', ms=3.0, mec='white', mew=0.5, label=lab)
    a.set_xlim(20, 60)
    a.set_ylim(-0.25, 0.85)
    a.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    a.set_ylabel('R(t) / H')
    a.set_title(T('(a) 遡上高 R(t) = 湿潤前縁の地盤高 − H(2 s ごとの出力)', '(a) Run-up R(t) = ground elevation of the wet front − H (outputs every 2 s)'))
    a.legend(loc='upper left', fontsize=7)
    F.grid(a)

    # (b) 最大遡上高: 2 s ごとの出力(白抜き)と全ステップの最大水深(塗り)
    names = [s[2] for s in summary]
    yy = np.arange(len(summary))[::-1]
    for (dname, k, lab, rsnap, tsnap, rall, rlo, rhi), y in zip(summary, yy):
        b.plot([rlo / H, rhi / H], [y, y], color=F.SERIES[k], lw=2.0, alpha=0.35, solid_capstyle='round')
        b.plot([rsnap / H], [y], ls='none', marker='o', ms=6, mfc='white', mec=F.SERIES[k], mew=1.2)
        b.plot([rall / H], [y], ls='none', marker='o', ms=5, color=F.SERIES[k])
        law = LAW_NB if dname == 'result_nb' else LAW_B
        b.plot([law, law], [y - 0.35, y + 0.35], color=F.THEORY, lw=1.2)
    b.set_yticks(yy)
    tick = dict(zip([r[0] for r in RUNS], ['param.txt', 'param_h.txt', 'base_ns', 'param_nb.txt']))
    b.set_yticklabels([tick[q[0]] for q in summary])
    b.set_xlim(0.0, 0.85)
    b.set_ylim(-0.6, len(summary) + 1.1)
    b.set_xlabel(T('最大遡上高 R_max / H', 'maximum run-up R_max / H'))
    b.set_title(T('(b) 最大遡上高と遡上則(縦線)', '(b) Maximum run-up and the laws (bars)'))
    b.plot([], [], ls='none', marker='o', ms=6, mfc='white', mec=F.TEXT2, label=T('2 s ごとの出力', 'outputs every 2 s'))
    b.plot([], [], ls='none', marker='o', ms=5, color=F.TEXT2, label=T('全ステップ(中央行)', 'all steps (centre row)'))
    b.plot([], [], color=F.TEXT2, lw=2.0, alpha=0.35, label=T('全ステップ(全 32 行の範囲)', 'all steps (range of the 32 rows)'))
    b.plot([], [], color=F.THEORY, lw=1.2, label=T('遡上則', 'run-up law'))
    b.legend(loc='upper left', fontsize=7, ncol=2, columnspacing=0.8, handletextpad=0.4)
    F.grid(b, axis='x')

    # (c) 斜面付近の水面(中央行)と、砕波と判定されるセル(param.txt。目安)
    for c, ts in zip(cs, (30.0, 34.0, 42.0)):
        x = (np.arange(data['result'][0][1].shape[1]) + 0.5) * DX
        z = z_of(x)
        sel = (x > 140) & (x < 190)
        c.fill_between(x[sel], -0.1, z[sel], color=F.GROUND, lw=0, zorder=1)
        c.plot(x[sel], z[sel], color=F.GROUND_LINE, lw=0.9, zorder=2)
        for dname, k, ls, lab, thr in have:
            if dname == 'result_nb':
                continue
            t, h = min(data[dname], key=lambda q: abs(q[0] - ts))
            jc = h.shape[0] // 2
            ws = np.where(h[jc] > HTHR, h[jc] + z, np.nan)
            c.plot(x[sel], ws[sel], color=F.SERIES[k], lw=1.1, ls=ls, zorder=4)
            if dname == 'result':
                brk, mrg = breaking_cells(h, x)
                xm = x[mrg[jc]]
                xb = x[brk[jc]]
                if len(xm):
                    c.axvspan(xm.min() - DX / 2, xm.max() + DX / 2, color=F.WINDOW, lw=0, zorder=0)
                if len(xb):
                    c.plot(xb, (h[jc] + z)[brk[jc]] + 0.08, ls='none', marker='|', ms=7, mew=1.2, color=F.TEXT, zorder=5)
        c.axhline(H, color=F.TEXT2, lw=0.6, ls=(0, (1, 2)), zorder=1)
        c.set_xlim(140, 190)
        c.set_ylim(-0.1, 1.9)
        c.set_xlabel('x (m)')
        c.set_title(T('(%s) t = %.0f s' % ('cde'[cs.index(c)], ts), '(%s) t = %.0f s' % ('cde'[cs.index(c)], ts)))
        F.grid(c)
    cs[0].set_ylabel(T('水面・地盤 (m)', 'surface / ground (m)'))
    F.note(cs[1], 141, 1.82, T('黄の帯: 静水圧にしたセル(砕波と縁)\n| : 砕波と判定したセル(param.txt、目安)',
                               'yellow band: cells set hydrostatic\n(breaking + margin)\n| : cells judged breaking\n(param.txt, estimate)'),
           ha='left', va='top', color=F.TEXT)
    F.save(fig, 'runup.webp')

    print('run-up laws: breaking %.4f, non-breaking (a/H = 0.0185) %.4f' % (LAW_B, LAW_NB))
    for dname, k, lab, rsnap, tsnap, rall, rlo, rhi in summary:
        print('%-17s R_max/H snapshots %.3f (t = %.0f s), all steps centre row %.3f, rows %.3f..%.3f'
              % (dname, rsnap / H, tsnap, rall / H, rlo / H, rhi / H))
    for t, h in data['result']:
        x = (np.arange(h.shape[1]) + 0.5) * DX
        brk, mrg = breaking_cells(h, x)
        if brk.any():
            jc = h.shape[0] // 2
            xb = x[brk[jc]]
            print('  breaking cells (estimate) t = %4.1f s: %3d cells; centre row %s'
                  % (t, brk.sum(), ('x = %.2f..%.2f m' % (xb.min(), xb.max())) if len(xb) else '-'))
    missing = [r[0] for r in RUNS if not os.path.isdir(os.path.join(HERE, r[0]))]
    if missing:
        print('note: %s not found, so those series are not drawn (README, section "How to run")' % ', '.join(missing))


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

    for ax, i, ylab, title, loc in ((a, 6, 'h_max (m)', T('(a) 最大水深 h_max', '(a) Largest depth h_max'), 'upper right'),
                                    (b, 7, 'V_max (m/s)', T('(b) 最大流速 V_max', '(b) Largest velocity V_max'), 'upper left')):
        ax.plot(tr, col(ref, i), ls='none', marker='o', ms=5.0, mfc='none', mec=F.TEXT2, mew=0.8, label='reference')
        ax.plot(t, col(run, i), ls='-', lw=1.0, color=F.SERIES[0], label=T('計算', 'run'))
        ax.set_xlim(0, 60)
        ax.set_xlabel(T('時刻 t (s)', 'time t (s)'))
        ax.set_ylabel(ylab)
        ax.set_title(title)
        ax.legend(loc=loc)
        F.grid(ax)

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
        runup()
        result_log()
    else:
        print('result/ not found; run ./Run.sh first (only the setup figure was drawn)')
