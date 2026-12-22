#!/usr/bin/env python3
"""test/nhbore の図: 水位の段差から分裂する波状段波(undular bore)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/bore.webp(分裂と先頭波)・figs/result_log.webp(判定する Log.txt)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt と初期水面の式(src/user_initial.f90 の bore_profile: x0 = 100 m、遷移幅 4 m)から描く。
bore.webp は ./Run.sh の結果(result/。非静水圧、a/H = 0.1)の水深分布の中央行を Bore.py の load・analyze で
読み、比較の構成の結果 result_h/(./encflow param_h.txt。静水圧)と result_20/(./encflow param20.txt。
a/H = 0.2)があれば重ねる(なければその系列を描かない)。先頭波の速さの後半(t ≥ t_end/2)の当てはめは、Bore.py と
同じく前面が x = XMAX = 440 m(東の壁の 10 m 手前)を越えた出力を除く。result_log.webp は result/Log.txt を
reference/Log.txt と比べる(Compare_ref.sh と同じ、印字の最終桁を単位にした差。全列を比べ、差 0 だけが合格)。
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
from Bore import load, analyze, G, H, XMAX  # noqa: E402

X0, LT = 100.0, 4.0                      # 段差の位置と tanh の遷移幅 (m)(user_initial.f90 の bore_profile と対)
SQGH = np.sqrt(G * H)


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


def eta0(x, arel):
    """初期水面 η(x) = (a/2)(1 − tanh((x − x0)/L))(bore_profile)。"""
    return 0.5 * arel * H * (1.0 - np.tanh((x - X0) / LT))


def u0(eta):
    """右へ進む単純波の流速 u = 2(√(g(H+η)) − √(gH))。"""
    return 2.0 * (np.sqrt(G * (H + eta)) - SQGH)


# ---------------------------------------------------------------- 配置図
def setup():
    p = param(os.path.join(HERE, 'param.txt'))
    lx, ly, nx, ny = p['lx'], p['ly'], int(p['nx']), int(p['ny'])
    dx = lx / nx
    fig = F.plt.figure(figsize=(11.0, 5.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[0.6, 1.25], width_ratios=[1.0, 1.0, 0.9], hspace=0.42, wspace=0.34)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, :2])
    c = fig.add_subplot(gs[1, 2])

    # (a) 平面(y は 10 倍に引き伸ばして描く)
    ys = 10.0
    F.rect(a, 0, 0, lx, ly * ys, F.WATER)
    F.rect(a, 0, 0, X0, ly * ys, F.WINDOW, alpha=0.9, zorder=2)
    for xs, ysg in (([0, lx], [0, 0]), ([0, lx], [ly * ys, ly * ys]), ([0, 0], [0, ly * ys]), ([lx, lx], [0, ly * ys])):
        a.plot(xs, ysg, color=F.WALL, lw=2.4, solid_capstyle='butt', zorder=4)
    F.label(a, X0 / 2, ly * ys / 2, T('初期に a だけ高い区間\n(x < 100 m)', 'raised by a at the start\n(x < 100 m)'),
            ha='center', va='center')
    F.arrow(a, (X0 + 8, ly * ys * 0.22), (X0 + 48, ly * ys * 0.22), color=F.FLOW)
    F.label(a, X0 + 52, ly * ys * 0.22, T('前面が右へ進む', 'the front travels east'), ha='left', va='center')
    for k, (i, j) in enumerate(p['probes'], 1):
        F.probe(a, (i - 0.5) * dx, (j - 0.5) * (ly / ny) * ys, 'P%d' % k)
    F.dim(a, (0, -14), (lx, -14), T('450 m(1800 セル、Δx = 0.25 m)', '450 m (1800 cells, Δx = 0.25 m)'))
    F.dim(a, (lx + 9, 0), (lx + 9, ly * ys), T('8 m\n32 セル', '8 m\n32 cells'), offset=(17, 0))
    F.note(a, lx, ly * ys + 6, T('四辺とも壁(閉じた水路)。y は 10 倍に拡大', 'walls on all four sides (closed channel); y stretched 10×'),
           ha='right', va='bottom')
    a.set_xlim(-8, lx + 40)
    a.set_ylim(-24, ly * ys + 14)
    a.set_aspect('auto')
    a.axis('off')
    a.set_title(T('(a) 平面', '(a) Plan'))

    # (b) 縦断(初期)
    xc = (np.arange(nx) + 0.5) * dx
    F.section(b, xc, np.zeros(nx), H + eta0(xc, 0.1), zmin=-0.12, cells=False)
    b.plot(xc, H + eta0(xc, 0.2), color=F.WATER_LINE, lw=1.0, ls=(0, (4, 2)), zorder=4)
    F.label(b, 4, H + 0.2 + 0.025, 'param20.txt: a/H = 0.2', ha='left', va='bottom')
    F.dim(b, (300, 0), (300, H), 'H = 1 m')
    F.dim(b, (60, H), (60, H + 0.1), 'a = 0.1 m', offset=(26, 0))
    F.label(b, 330, 0.25, T('平らな床・摩擦なし', 'flat bed, no friction'), ha='left', va='center')
    F.label(b, 125, 0.62, T('初期水面 η = (a/2)(1 − tanh((x − x₀)/L))、L = 4 m\n'
                            '初期流速 u = 2(√(g(H+η)) − √(gH))(右へ進む単純波)\n'
                            '段差の上の流速 u(a) = %.3f m/s(a/H = 0.1)、%.3f m/s(0.2)' % (u0(0.1), u0(0.2)),
                            'initial surface η = (a/2)(1 − tanh((x − x₀)/L)), L = 4 m\n'
                            'initial velocity u = 2(√(g(H+η)) − √(gH)) (simple wave travelling east)\n'
                            'velocity on the step u(a) = %.3f m/s (a/H = 0.1), %.3f m/s (0.2)' % (u0(0.1), u0(0.2))),
            ha='left', va='center', linespacing=1.5)
    b.axvline(X0, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)), zorder=5)
    F.label(b, X0 + 3, 0.80, 'x₀ = 100 m', ha='left', va='center')
    for k, (i, j) in enumerate(p['probes'], 1):
        b.plot([(i - 0.5) * dx] * 2, [1.0, 1.06], color=F.TEXT, lw=0.8, zorder=6)
        F.note(b, (i - 0.5) * dx + 2, 1.075, 'P%d' % k, ha='left', va='bottom', color=F.TEXT)
    b.set_xlim(0, lx)
    b.set_ylim(-0.12, 1.36)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 縦断(t = 0)', '(b) Longitudinal section (t = 0)'))
    F.grid(b)

    # (c) 段差の拡大: 初期水面(a/H = 0.1 と 0.2)
    xz = np.linspace(80, 120, 401)
    for k, arel in enumerate((0.1, 0.2)):
        c.plot(xz, eta0(xz, arel), color=F.SERIES[k], lw=1.3,
               label=('param.txt: a/H = 0.1' if arel == 0.1 else 'param20.txt: a/H = 0.2'))
    F.dim(c, (X0 - LT, 0.05), (X0 + LT, 0.05), '2L = 8 m', offset=(0, 0.012))
    c.set_xlim(80, 120)
    c.set_ylim(-0.01, 0.275)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('初期水面 η (m)', 'initial surface η (m)'))
    c.set_title(T('(c) 段差の拡大', '(c) Close-up of the step'))
    c.legend(loc='upper right')
    F.grid(c)
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果: 分裂と先頭波
RUNS = [('result', 0, T('非静水圧 a/H = 0.1(param.txt)', 'non-hydrostatic a/H = 0.1 (param.txt)')),
        ('result_h', 1, T('静水圧 a/H = 0.1(param_h.txt)', 'hydrostatic a/H = 0.1 (param_h.txt)')),
        ('result_20', 2, T('非静水圧 a/H = 0.2(param20.txt)', 'non-hydrostatic a/H = 0.2 (param20.txt)'))]


def lead_speed(r, xmax=XMAX):
    """先頭波の位置 x_1(t) の差分の速さ(隣り合う出力の間)と、後半(t ≥ t_end/2)の 1 次の当てはめの速さ。"""
    ok = np.isfinite(r[:, 2]) & (r[:, 1] < xmax)
    t, x = r[ok, 0], r[ok, 2]
    tm = 0.5 * (t[1:] + t[:-1])
    v = np.diff(x) / np.diff(t)
    late = t >= r[-1, 0] * 0.5
    fit = np.polyfit(t[late], x[late], 1)[0] if late.sum() >= 3 else np.nan
    return tm, v, fit


def bore():
    fig = F.plt.figure(figsize=(11.0, 7.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1.0], hspace=0.42, wspace=0.25)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    have = [(d, k, lab) for d, k, lab in RUNS if os.path.isdir(os.path.join(HERE, d))]

    # (a) 中央行の水面 η/a を 20 s ごとに縦にずらす(非静水圧 0.1 と静水圧)
    for d, k, lab in have:
        if d == 'result_20':
            continue
        prof = load(os.path.join(HERE, d))
        a0 = prof[0][1].max() - H
        x = (np.arange(len(prof[0][1])) + 0.5) * 0.25
        shown = [pp for pp in prof if np.isfinite(pp[0]) and abs(pp[0] / 20.0 - round(pp[0] / 20.0)) < 1e-6 and pp[0] <= 80]
        for n, (t, h) in enumerate(shown):
            off = -2.6 * n
            a.plot(x, (h - H) / a0 + off, color=F.SERIES[k], lw=1.0, label=lab if n == 0 else None, zorder=3 - k)
            if d == 'result':
                F.note(a, 449, off + 0.35, 't = %.0f s' % t, ha='right', va='bottom', color=F.TEXT)
                a.axhline(off, color=F.GRID, lw=0.6, zorder=0)
    a.set_xlim(0, 450)
    a.set_ylim(-11.6, 3.0)
    a.set_yticks([0, 1, 2])
    a.set_xlabel('x (m)')
    a.set_ylabel(T('η / a(20 s ごとに 2.6 ずつ下げる)', 'η / a (shifted down by 2.6 every 20 s)'))
    a.set_title(T('(a) 中央行の水面。段差の前面が波の列に分かれる(非静水圧)/ 段波のまま進む(静水圧)',
                  '(a) Surface along the centre row: the front splits into a wave train (NH) / stays a bore (hydrostatic)'))
    a.legend(loc='upper right', ncol=2)

    # (b) 先頭波の高さ η_1/a
    a2 = 2.0
    b.axhline(a2, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('KdV の漸近値 2a', 'KdV asymptote 2a'))
    out = {}
    for d, k, lab in have:
        a0, r = analyze(os.path.join(HERE, d))
        ok = np.isfinite(r[:, 3]) & (r[:, 1] < XMAX)
        b.plot(r[ok, 0], r[ok, 3], ls='-', lw=1.0, marker='o', ms=3.5, mec='white', mew=0.6, color=F.SERIES[k], label=lab)
        out[d] = (a0, r)
    b.set_xlim(0, 100)
    b.set_ylim(0.8, 2.8)
    b.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    b.set_ylabel(T('先頭波の高さ η₁ / a', 'leading-wave height η₁ / a'))
    b.set_title(T('(b) 先頭波の成長', '(b) Growth of the leading wave'))
    b.legend(loc='upper left', fontsize=7)
    F.grid(b)

    # (c) 先頭波の速さ(隣り合う出力の位置の差)と理論
    lines = [(1.0 + 0.1, '-', T('2a の孤立波 √(gH)(1 + a/H)', 'solitary wave of 2a: √(gH)(1 + a/H)')),
             (np.sqrt((1.1) * (2.1) / 2.0), (0, (4, 2)), T('段波 √(g h₂(h₁+h₂)/(2h₁))', 'bore √(g h₂(h₁+h₂)/(2h₁))'))]
    for v, ls, lab in lines:
        c.axhline(v, color=F.THEORY, lw=1.0, ls=ls, label=lab + ' (a/H = 0.1)')
    for v, ls in ((1.2, '-'), (np.sqrt(1.2 * 2.2 / 2.0), (0, (4, 2)))):
        c.axhline(v, color=F.THEORY, lw=0.7, ls=ls)
    F.note(c, 99, 1.2 + 0.004, 'a/H = 0.2', ha='right', va='bottom')
    F.note(c, 99, np.sqrt(1.2 * 2.2 / 2.0) + 0.004, 'a/H = 0.2', ha='right', va='bottom')
    fits = {}
    for d, k, lab in have:
        a0, r = out[d]
        tm, v, fit = lead_speed(r)
        c.plot(tm, v / SQGH, ls='-', lw=1.0, marker='o', ms=3.5, mec='white', mew=0.6, color=F.SERIES[k])
        fits[d] = fit / SQGH
    c.set_xlim(0, 100)
    c.set_ylim(1.0, 1.26)
    c.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    c.set_ylabel(T('先頭波の速さ / √(gH)', 'leading-wave speed / √(gH)'))
    c.set_title(T('(c) 先頭波の速さ(5 s ごとの位置の差)', '(c) Leading-wave speed (from positions 5 s apart)'))
    c.legend(loc='lower right', fontsize=7)
    F.grid(c)
    F.save(fig, 'bore.webp')

    for d, (a0, r) in out.items():
        i50 = np.argmin(np.abs(r[:, 0] - 50.0))
        i90 = np.argmin(np.abs(r[:, 0] - 90.0))
        print('%-10s a0/H = %.3f  eta1/a(50 s) = %.3f  eta1/a(90 s) = %.3f  peaks(90 s) = %d  speed(later half) = %.4f sqrt(gH)'
              % (d, a0 / H, r[i50, 3], r[i90, 3], int(r[i90, 4]), fits[d]))
    missing = [d for d, k, lab in RUNS if not os.path.isdir(os.path.join(HERE, d))]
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
        ax.plot(tr, col(ref, i), ls='none', marker='o', ms=5.5, mfc='none', mec=F.TEXT2, mew=0.8, label='reference')
        ax.plot(t, col(run, i), ls='-', lw=1.0, color=F.SERIES[0], label=T('計算', 'run'))
        ax.set_xlim(0, 100)
        ax.set_xlabel(T('時刻 t (s)', 'time t (s)'))
        ax.set_ylabel(ylab)
        ax.set_title(title)
        ax.legend(loc='lower right')
        F.grid(ax)
    a.axhline(H + 2 * 0.1, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    F.note(a, 2, H + 2 * 0.1 + 0.004, T('H + 2a(KdV の漸近値)', 'H + 2a (KdV asymptote)'), ha='left', va='bottom')
    a.annotate(T('t = 1 s: 西の壁際の 1 列が\n一時的に盛り上がる(本文)', 't = 1 s: the column at the west wall\nrises for a moment (see text)'),
               xy=(1.2, 1.137), xytext=(36, 1.126), fontsize=8, color=F.TEXT2, ha='left', va='center',
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.7, mutation_scale=7, shrinkA=2, shrinkB=2))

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
    for w, y, name in zip(worst, yy, COLS):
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
        bore()
        result_log()
    else:
        print('result/ not found; run ./Run.sh first (only the setup figure was drawn)')
