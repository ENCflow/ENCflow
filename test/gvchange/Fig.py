#!/usr/bin/env python3
"""test/gvchange の図: 空隙率を変える手続き m_state_set_gv の単体検定。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

検定プログラム test_setgv.f90 は判定の差を印字しない(PASS・FAIL の行だけ)。そこで、どちらの図も
test_setgv.f90 から初期値の式・係数 cm・許容 tol・呼び出しの並びを読み、m_state_set_gv
(src/m_state.f90)と同じ手順を Python(倍精度)でなぞって描く。図の値は検定プログラムの出力ではない。
./Run.sh を回さなくても描ける。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

NX = NY = 3
# m_state_set_gv が r = gv_old/gv_new 倍する柱状量のうち、この検定が確保するもの
# (hsk・wd・wj・hbd・wbd は確保しないので、手続きの allocated 判定で飛ばされる)
SCALED = ('h', 'hs', 'hrs', 'hd', 'cq', 'hss')
FLOOR = 1.0e-18          # 差 0 を対数軸に置く位置


def parse():
    """test_setgv.f90 から、初期値の式・cm・tol・m_state_set_gv の呼び出し・検定の並びを読む。"""
    src = open(os.path.join(HERE, 'test_setgv.f90'), encoding='utf-8').read()
    exprs = re.findall(r'^\s*s%(\w+)\(i,j\)\s*=\s*([^!\n]+)', src, re.M)
    cm = float(re.search(r'^\s*cm\s*=\s*([-+.\deE]+)', src, re.M).group(1))
    tol = float(re.search(r'^\s*tol\s*=\s*([-+.\deE]+)', src, re.M).group(1))
    calls = re.findall(r'call m_state_set_gv\(p, s, (\d+), (\d+), ([^)]+\)?)\)', src)
    vol = re.findall(r'call chk\("(\w+)\s*", i, j, s%\w+\(i,j\) \* s%gv\(i,j\)', src)
    return [(n, e.strip()) for n, e in exprs], cm, tol, [(int(i), int(j), a.strip()) for i, j, a in calls], vol


def ev(expr, i, j, v, cm):
    """Fortran の式(s%x(i,j) を含む)をセル (i, j) の値 v で評価する。"""
    py = re.sub(r's%(\w+)\(i,j\)', r'v["\1"]', expr)
    return float(eval(py, {}, {'i': i, 'j': j, 'cm': cm, 'v': v}))


def build(exprs, cm):
    st = {}
    for j in range(1, NY + 1):
        for i in range(1, NX + 1):
            v = {}
            for name, ex in exprs:
                v[name] = ev(ex, i, j, v, cm)
            for k, x in v.items():
                st.setdefault(k, {})[(i, j)] = x
    return st


def set_gv(st, i, j, gvnew, cm):
    """m_state_set_gv(src/m_state.f90)と同じ手順(断面形 σ のセルはこの検定にない)。"""
    if gvnew == st['gv'][(i, j)]:
        return
    r = st['gv'][(i, j)] / gvnew
    for k in SCALED:
        st[k][(i, j)] = st[k][(i, j)] * r
    st['af'][(i, j)] = st['af'][(i, j)] / r
    st['gv'][(i, j)] = gvnew
    st['lm'][(i, j)] = gvnew + (1.0 - gvnew) * cm
    st['e'][(i, j)] = st['z'][(i, j)] + st['h'][(i, j)]


def run():
    """初期状態、呼び出しの後の状態、検定の量(相対差)を返す。"""
    exprs, cm, tol, calls, vol = parse()
    st0 = build(exprs, cm)
    st = {k: dict(v) for k, v in st0.items()}
    changed = []
    for i, j, arg in calls:
        m = re.fullmatch(r's%gv\((\d+),(\d+)\)', arg)
        gvnew = st['gv'][(int(m.group(1)), int(m.group(2)))] if m else float(arg)
        if gvnew != st['gv'][(i, j)]:
            changed.append((i, j, st['gv'][(i, j)], gvnew))
        set_gv(st, i, j, gvnew, cm)
    ex = dict(exprs)
    rel = {}
    for (i, j) in st['h']:
        for k in vol:
            a, b = st[k][(i, j)] * st['gv'][(i, j)], st0[k][(i, j)] * st0['gv'][(i, j)]
            rel[(k + '·gv', i, j)] = abs(a - b) / max(abs(a), abs(b), 1.0e-30)
        cur = {k: st[k][(i, j)] for k in st}
        for k in ('lm', 'e', 'af'):
            a, b = st[k][(i, j)], ev(ex[k], i, j, cur, cm)
            rel[(k, i, j)] = abs(a - b) / max(abs(a), abs(b), 1.0e-30)
    return st0, st, changed, rel, cm, tol, calls, vol


def column(ax, x0, z, gv, h, top, title, lab_h):
    """セルの横断の模式: 地盤 z、家屋の占める (1 − gv)、空隙の水深 h。"""
    F.rect(ax, x0, -0.3, 1.0, z + 0.3, F.GROUND)
    ax.plot([x0, x0 + 1.0], [z, z], color=F.GROUND_LINE, lw=0.9, zorder=3)
    F.rect(ax, x0 + gv, z, 1.0 - gv, top - z, F.HIGH, zorder=2)
    F.rect(ax, x0, z, gv, h, F.WATER, zorder=2)
    ax.plot([x0, x0 + gv], [z + h, z + h], color=F.WATER_LINE, lw=1.2, zorder=4)
    ax.plot([x0, x0, x0 + 1.0, x0 + 1.0], [top, -0.3, -0.3, top], color=F.TEXT2, lw=0.6, ls=(0, (3, 2)), zorder=3)
    F.dim(ax, (x0 - 0.12, z), (x0 - 0.12, z + h), lab_h, offset=(-0.04, 0.0), ha='right')
    F.dim(ax, (x0, -0.17), (x0 + gv, -0.17), 'gv = %.2f' % gv)
    if gv < 0.9:
        F.label(ax, x0 + gv + (1.0 - gv) / 2, z + (top - z) * 0.62, T('家屋(1 − gv)', 'buildings (1 − gv)'),
                ha='center', va='center', rotation=90, bbox=None)
    F.label(ax, x0 + 0.5, top + 0.08, title, ha='center', va='bottom', fontsize=9)


def setup(st0, st, changed, cm):
    fig = F.plt.figure(figsize=(11.0, 4.3))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 2.2], wspace=0.06)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])

    # (a) 3 × 3 セルの gv
    marks = {}
    for n, (i, j, g0, g1) in enumerate(changed):
        marks[(i, j)] = (g0, g1, n)
    for j in range(1, NY + 1):
        for i in range(1, NX + 1):
            ch = (i, j) in marks
            F.rect(a, i - 1, j - 1, 1, 1, F.WINDOW if ch else 'white', ec=F.TEXT2, lw=0.8)
            F.note(a, i - 0.95, j - 0.08, '(%d, %d)' % (i, j), ha='left', va='top')
            if ch:
                g0, g1, n = marks[(i, j)]
                F.label(a, i - 0.5, j - 0.42, 'gv %.2f\n→ %.2f' % (g0, g1), ha='center', va='center',
                        fontsize=9, bbox=None)
            else:
                F.label(a, i - 0.5, j - 0.5, 'gv %.2f' % st0['gv'][(i, j)], ha='center', va='center',
                        fontsize=9, bbox=None)
    F.note(a, 1.5, 1.12, T('① 同じ値(no-op)\n② 0.95 へ', '① same (no-op)\n② to 0.95'),
           ha='center', va='bottom', fontsize=7.5)
    F.note(a, 0.5, 2.12, T('③ 1.0 へ', '③ to 1.0'), ha='center', va='bottom', fontsize=7.5)
    a.set_xlim(-0.05, 3.05)
    a.set_ylim(-0.05, 3.05)
    a.set_aspect('equal')
    a.set_xticks([0.5, 1.5, 2.5])
    a.set_xticklabels(['1', '2', '3'])
    a.set_yticks([0.5, 1.5, 2.5])
    a.set_yticklabels(['1', '2', '3'])
    a.set_xlabel(T('i(列)', 'i (column)'))
    a.set_ylabel(T('j(行)', 'j (row)'))
    a.tick_params(length=0)
    for s in a.spines.values():
        s.set_visible(False)
    a.set_title(T('(a) 3 × 3 セルの空隙率 gv', '(a) Void ratio gv of the 3 × 3 cells'))

    # (b) セル (2,2) の横断の模式(変更前・変更後)
    i, j, g0, g1 = changed[0]
    z = st0['z'][(i, j)]
    h0, h1 = st0['h'][(i, j)], st['h'][(i, j)]
    top = z + 1.75
    xa, xb = 0.95, 4.05
    column(b, xa, z, g0, h0, top, T('変更前', 'before'), 'h = %.3f m' % h0)
    column(b, xb, z, g1, h1, top, T('変更後', 'after'), 'h = %.3f m' % h1)
    for x0, g, h in ((xa, g0, h0), (xb, g1, h1)):
        F.label(b, x0 + g / 2, z + h / 2, 'h·gv\n%.4f m' % (h * g), ha='center', va='center', fontsize=7.5)
    F.arrow(b, (2.4, 1.55), (3.5, 1.55), color=F.FLOW)
    F.note(b, 2.95, 1.63, 'm_state_set_gv\n(p, s, %d, %d, %.2f)' % (i, j, g1), ha='center', va='bottom', color=F.TEXT)
    F.note(b, 2.95, 1.47, T('柱状量 × r\nr = gv_old / gv_new\n= %.4f', 'columns × r\nr = gv_old / gv_new\n= %.4f') % (g0 / g1),
           ha='center', va='top')
    txt = T('セル (%d, %d) の導出量\n'
            'e = z + h:  %.3f → %.3f m\n'
            'af ÷ r:  %.3f → %.3f\n'
            'lm = gv + (1 − gv)·cm:  %.2f → %.2f\n'
            '(cm = %.1f、z = %.2f m)',
            'Derived fields of cell (%d, %d)\n'
            'e = z + h:  %.3f → %.3f m\n'
            'af ÷ r:  %.3f → %.3f\n'
            'lm = gv + (1 − gv)·cm:  %.2f → %.2f\n'
            '(cm = %.1f, z = %.2f m)') % (
        i, j, st0['e'][(i, j)], st['e'][(i, j)], st0['af'][(i, j)], st['af'][(i, j)],
        st0['lm'][(i, j)], st['lm'][(i, j)], cm, z)
    F.label(b, 5.3, 1.2, txt, ha='left', va='center', fontsize=8)
    b.set_xlim(-0.1, 7.7)
    b.set_ylim(-0.35, top + 0.3)
    b.axis('off')
    a.set_anchor('N')
    b.set_anchor('N')
    b.set_title(T('(b) セル (%d, %d) の横断の模式(体積 = 柱状量 × gv × セルの面積)' % (i, j),
                  '(b) Section of cell (%d, %d) (volume = column × gv × cell area)' % (i, j)))
    F.save(fig, 'setup.webp')


def bars(ax, st0, st, i, j, title):
    names = ['gv', 'h', 'h·gv', 'e', 'af', 'lm']
    before = [st0['gv'][(i, j)], st0['h'][(i, j)], st0['h'][(i, j)] * st0['gv'][(i, j)], st0['e'][(i, j)],
              st0['af'][(i, j)], st0['lm'][(i, j)]]
    after = [st['gv'][(i, j)], st['h'][(i, j)], st['h'][(i, j)] * st['gv'][(i, j)], st['e'][(i, j)],
             st['af'][(i, j)], st['lm'][(i, j)]]
    x = np.arange(len(names))
    ax.bar(x - 0.19, before, 0.36, color=F.SERIES[0], label=T('変更前', 'before'))
    ax.bar(x + 0.19, after, 0.36, color=F.SERIES[1], label=T('変更後', 'after'))
    F.note(ax, x[2], max(before[2], after[2]) + 0.03, '%.4f' % after[2], ha='center', va='bottom', fontsize=7,
           color=F.TEXT)
    ax.set_xticks(x)
    ax.set_xticklabels(names)
    ax.set_ylim(0, 1.65)
    F.grid(ax, 'y')
    ax.set_ylabel(T('値(h・h·gv・e は m)', 'value (m for h, h·gv, e)'))
    ax.legend(loc='upper left', ncol=2)
    ax.set_title(title)


def result(st0, st, changed, rel, tol, vol):
    fig, ax = F.figure(1, 3, width=11.0, height=3.9, gridspec_kw=dict(width_ratios=[1.0, 1.0, 1.3], wspace=0.38))
    (i1, j1, g10, g11), (i2, j2, g20, g21) = changed[0], changed[1]
    bars(ax[0], st0, st, i1, j1, T('(a) セル (%d, %d): gv %.2f → %.2f' % (i1, j1, g10, g11),
                                   '(a) Cell (%d, %d): gv %.2f → %.2f' % (i1, j1, g10, g11)))
    bars(ax[1], st0, st, i2, j2, T('(b) セル (%d, %d): gv %.2f → %.2f' % (i2, j2, g20, g21),
                                   '(b) Cell (%d, %d): gv %.2f → %.2f' % (i2, j2, g20, g21)))

    c = ax[2]
    keys = [k + '·gv' for k in vol] + ['lm', 'e', 'af']
    cells = [(i, j) for j in range(1, NY + 1) for i in range(1, NX + 1)]
    groups = [((i1, j1),), ((i2, j2),), tuple(p for p in cells if p not in ((i1, j1), (i2, j2)))]
    labs = [T('セル (%d, %d)' % (i1, j1), 'cell (%d, %d)' % (i1, j1)),
            T('セル (%d, %d)' % (i2, j2), 'cell (%d, %d)' % (i2, j2)),
            T('ほかの 7 セル', 'other 7 cells')]
    F.band(c, FLOOR / 3, tol, label=T('許容(相対差 ≦ %.0e)' % tol, 'tolerance (relative difference ≤ %.0e)' % tol))
    c.axhline(tol, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    for g, (grp, lab) in enumerate(zip(groups, labs)):
        xs, ys = [], []
        for kx, k in enumerate(keys):
            for n, (i, j) in enumerate(grp):
                xs.append(kx + (g - 1) * 0.25 + (n - (len(grp) - 1) / 2) * 0.025)
                ys.append(max(rel[(k, i, j)], FLOOR))
        c.plot(xs, ys, 'o', ms=4.5, color=F.SERIES[g], mec='white', mew=0.5, ls='none', label=lab)
    c.set_yscale('log')
    c.set_ylim(FLOOR / 3, 1e-12)
    c.set_yticks([FLOOR, 1e-17, 1e-16, 1e-15, 1e-14, 1e-13])
    c.set_yticklabels([T('0(一致)', '0 (equal)'), '1e-17', '1e-16', '1e-15', '1e-14', '1e-13'])
    c.minorticks_off()
    c.set_xticks(range(len(keys)))
    c.set_xticklabels(keys, rotation=40, ha='right')
    F.grid(c, 'y')
    c.set_ylabel(T('相対差', 'relative difference'))
    c.legend(loc='upper left', ncol=2, fontsize=7.5)
    c.set_title(T('(c) 判定の量(Fig.py が倍精度で同じ計算をした値)', '(c) Checked quantities (same steps in double precision by Fig.py)'),
                fontsize=9)
    F.save(fig, 'result.webp')


def main():
    st0, st, changed, rel, cm, tol, calls, vol = run()
    setup(st0, st, changed, cm)
    result(st0, st, changed, rel, tol, vol)


if __name__ == '__main__':
    main()
