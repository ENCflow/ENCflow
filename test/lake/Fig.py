#!/usr/bin/env python3
"""test/lake の図: 湖沼(湖面のラスタ・自動の線形 HV・水位固定の湖・湖水位の地下水頭強制 dam_gw)の計算を、
定常の浸出の解(Dupuit)・そろう水位・保存則と比べる。

  python3 Fig.py        → figs/setup.webp(配置)・figs/chain.svg(構成 1 と再開)・figs/closed.svg(構成 2)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(make_input.py の定数と param_chain.txt・param_closed.txt)と、検定(Check_lake.py)の解から描く。
結果図は ./Run.sh の結果(result_chain・result_rt2・result_closed)を読み、検定と同じ読み方と解で描く。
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
import Check_lake as C  # noqa: E402
import make_input as M  # noqa: E402

def sci(v, fmt='%.0e'):
    """1e-05 → 1e-5 の形の短い指数表記。"""
    return re.sub(r'e([+-])0*(\d)', r'e\1\2', fmt % v)


KIND = {True: T('貯留', 'storage'), False: T('水位固定', 'level-held')}


def res(name):
    return os.path.join(HERE, 'result_' + name)


def rows(name, n):
    """湖 n の記録: t(時間)・H・V・Qin・Qgw の配列。"""
    r = C.read_csv(os.path.join(res(name), 'dams', 'dam%04d.csv' % n))
    out = {k: np.array([x[c] for x in r]) for k, c in (('t', 0), ('h', 1), ('v', 2), ('qin', 3), ('qgw', 6))}
    out['t'] = out['t'] / 60.0
    return out


def cell(P, key):
    return tuple(int(s) for s in P[key].split(','))


def base(ax, g, z0):
    """断面の帯水層(地盤の色)・地表・底・東西の縁。"""
    wx = g['nx'] * g['dx']
    F.rect(ax, 0, g['b'], wx, z0 - g['b'], F.GROUND, zorder=0)
    ax.plot([0, wx], [z0, z0], color=F.GROUND_LINE, lw=1.0, zorder=3)
    ax.plot([0, wx], [g['b'], g['b']], color=F.WALL, lw=2.0, zorder=3)
    for xe in (0, wx):
        ax.plot([xe, xe], [g['b'], z0], color=F.WALL, lw=2.2, zorder=3)


def strips(ax, g, lakes, z0, top=None):
    """断面の湖面の列(点線の縁)と、上の名前。"""
    for n, lk in lakes.items():
        x0, x1 = (lk['cols'][0] - 1) * g['dx'], lk['cols'][-1] * g['dx']
        for xe in (x0, x1):
            if 0 < xe < g['nx'] * g['dx']:
                ax.plot([xe, xe], [g['b'], z0], color=F.TEXT2, lw=0.6, ls=':', zorder=3)
        if top:
            xm = (x0 + x1) / 2
            ha = 'left' if x0 == 0 else ('right' if x1 == g['nx'] * g['dx'] else 'center')
            F.label(ax, x0 if ha == 'left' else (x1 if ha == 'right' else xm), z0 + 0.6, top(n, lk),
                    ha=ha, va='bottom', fontsize=7.5)


def level(ax, g, lk, h, **kw):
    """湖の水位の線(湖面の列の幅)。"""
    kw.setdefault('color', F.WATER_LINE)
    kw.setdefault('lw', 2.6)
    ax.plot([(lk['cols'][0] - 1) * g['dx'], lk['cols'][-1] * g['dx']], [h, h], solid_capstyle='butt', zorder=5, **kw)


def steady_line(g, s):
    """構成 1 の定常の地下水頭(湖 1・3 は固定水位、湖 2 は定常の水位、間は Dupuit の放物線)の折れ線。"""
    dx, x = g['dx'], s['cols']
    xs, hs = [0.0], [s['head'](x[1][1])]
    for i0, i1 in ((x[1][1], x[2][0]), (x[2][1], x[3][0])):
        ii = np.linspace(i0, i1, 101)
        xs += list((ii - 0.5) * dx)
        hs += [s['head'](i) for i in ii]
    xs.append(g['nx'] * dx)
    hs.append(s['head'](x[3][0]))
    return np.array(xs), np.array(hs)


# ---------------------------------------------------------------------------------------------------- 配置図
def setup():
    g, lmap, lakes, src = C.setup('chain')
    g2, _, lakes2, _ = C.setup('closed')
    P = C.namelist(os.path.join(HERE, 'param_chain.txt'))
    s = C.dupuit(g, lakes)
    dx, dy, nx, ny = g['dx'], g['dy'], g['nx'], g['ny']
    wx, wy = nx * dx, ny * dy
    z0 = float(P['z0'])
    hini = g['b'] + g['sat0'] * g['sd']                  # 初めの地下水位
    si, sj = cell(P, 'src_cell(:,1,1)')
    oi, oj = cell(P, 'dam_out_cell(:,1,2)')
    qsrc = sum(src.values())

    fig = F.plt.figure(figsize=(11.0, 8.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.12, 1.0], hspace=0.36, wspace=0.22)
    a = fig.add_subplot(gs[0, 0])
    d = fig.add_subplot(gs[0, 1])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])

    # (a) 平面
    F.rect(a, 0, 0, wx, wy, F.GROUND, zorder=0)
    for n, lk in lakes.items():
        F.rect(a, (lk['cols'][0] - 1) * dx, 0, len(lk['cols']) * dx, wy, F.WATER, zorder=1)
    F.cellgrid(a, 0, wx, 0, wy, dx=dx, dy=dy, color='white', lw=0.35)
    for n, lk in lakes.items():
        x0 = (lk['cols'][0] - 1) * dx
        F.rect(a, x0, 0, len(lk['cols']) * dx, wy, 'none', ec=F.WATER_LINE, lw=0.9, zorder=4)
        xm = x0 + len(lk['cols']) * dx / 2
        F.label(a, max(xm, 9.0), -6, T('湖 %d\n%s' % (n, KIND[lk['storage']]), 'lake %d\n%s' % (n, KIND[lk['storage']])),
                ha='center', va='bottom', fontsize=7.5)
    F.rect(a, 0, 0, wx, wy, 'none', ec=F.WALL, lw=2.2, zorder=5)
    F.probe(a, (si - 0.5) * dx, (sj - 0.5) * dy)
    a.annotate('', xy=((si - 0.5) * dx - 3, (sj - 0.5) * dy - 2), xytext=(196, 66),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.7, mutation_scale=7, shrinkA=0, shrinkB=0))
    F.label(a, 176, 62, T('湧き出し %g m³/s\n(湖 3 の縁のセル)' % qsrc, 'source %g m³/s\n(edge cell of lake 3)' % qsrc),
            ha='center', va='bottom', fontsize=7)
    a.plot([(oi - 0.5) * dx], [(oj - 0.5) * dy], marker='s', ms=5, mfc='white', mec=F.TEXT, mew=1.0, ls='none', zorder=6)
    a.annotate('', xy=((oi - 0.5) * dx + 3, (oj - 0.5) * dy + 3), xytext=(158, 134),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.7, mutation_scale=7, shrinkA=0, shrinkB=0))
    F.label(a, 176, 134, T('湖 2 の放流セル\n(地表より下では\n放流しない)', 'release cell of lake 2\n(no release below\nthe surface)'),
            ha='center', va='top', fontsize=7)
    xc = {n: ((lk['cols'][0] - 0.5) * dx, (lk['cols'][-1] - 0.5) * dx) for n, lk in lakes.items()}
    F.dim(a, (xc[1][1], 188), (xc[2][0], 188), 'L1 = %.0f m' % s['l1'], fontsize=7.5)
    F.dim(a, (xc[2][1], 188), (xc[3][0], 188), 'L2 = %.0f m' % s['l2'], fontsize=7.5)
    F.dim(a, (-9, 0), (-9, wy), 'W = %.0f m' % s['w'], fontsize=7.5, rotation=90)
    F.note(a, wx / 2, wy + 9, T('%d × %d セル(Δx = Δy = %.0f m)。L は列の中心の間。縁は無流束(4 辺)'
                                % (nx, ny, dx), '%d × %d cells (Δx = Δy = %.0f m); L between column centres; '
                                'no-flux edges (all 4 sides)' % (nx, ny, dx)),
           ha='center', va='top', fontsize=7.5)
    a.set_xlim(-18, wx + 6)
    a.set_ylim(wy + 30, -42)
    a.set_aspect('equal')
    a.set_xlabel(T('西の縁からの x (m。東向き)', 'x from the west edge (m, east)'))
    a.set_ylabel(T('北の縁からの y (m。南向き)', 'y from the north edge (m, south)'))
    a.set_title(T('(a) 平面: 湖沼番号ラスタ lakes.txt の湖面', '(a) Plan: lake surfaces of the raster lakes.txt'))

    # (b) 構成 1 の断面
    base(b, g, z0)
    xs, hs = steady_line(g, s)
    b.fill_between(xs, g['b'], hs, color=F.WATER, lw=0, zorder=1)
    b.plot([0, wx], [hini, hini], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)), zorder=4)
    for i0, i1 in ((s['cols'][1][1], s['cols'][2][0]), (s['cols'][2][1], s['cols'][3][0])):
        ii = np.linspace(i0, i1, 101)
        b.plot((ii - 0.5) * dx, [s['head'](i) for i in ii], color=F.THEORY, lw=1.1, zorder=4)
    strips(b, g, lakes, z0, top=lambda n, lk: T('湖 %d' % n, 'lake %d' % n))
    for n, lk in lakes.items():
        level(b, g, lk, s['h2'] if lk['storage'] else lk['hinit'])
    F.label(b, 14, 19.0, T('湖 1 の水位 %g m(固定)' % lakes[1]['hinit'], 'lake 1 level %g m (fixed)' % lakes[1]['hinit']),
            ha='left', va='center', fontsize=7)
    F.label(b, 115, s['h2'] - 0.6, T('湖 2: 初め %g m →\n定常 %.2f m' % (lakes[2]['hinit'], s['h2']),
                                     'lake 2: %g m at first\n→ %.2f m steady' % (lakes[2]['hinit'], s['h2'])),
            ha='center', va='top', fontsize=7)
    F.label(b, 216, lakes[3]['hinit'] + 0.4, T('湖 3 の水位\n%g m(固定)' % lakes[3]['hinit'],
                                               'lake 3 level\n%g m (fixed)' % lakes[3]['hinit']),
            ha='right', va='bottom', fontsize=7)
    F.label(b, 62, hini - 0.5, T('初めの地下水位 %g m' % hini, 'initial water table %g m' % hini), ha='center', va='top',
            fontsize=7)
    for x0, x1 in ((22, 88), (142, 208)):
        F.arrow(b, (x0, 4.0), (x1, 4.0), lw=1.3)
    F.label(b, 55, 5.0, T('Q = %.3f m³/s' % s['q'], 'Q = %.3f m³/s' % s['q']), ha='center', va='bottom', fontsize=7)
    F.label(b, 175, 5.0, 'Q', ha='center', va='bottom', fontsize=7)
    F.label(b, 150, 17.8, T('定常の地下水頭\n(Dupuit の放物線)', 'steady head\n(Dupuit parabola)'), ha='left', va='center',
            fontsize=7)
    F.note(b, wx / 2, -1.4, T('地表 %g m(平ら)・帯水層の底 %g m(不透水)・K = %g m/s・Sy = %g'
                              % (z0, g['b'], g['k'], g['sy']), 'surface %g m (flat), aquifer base %g m (impermeable), '
                              'K = %g m/s, Sy = %g' % (z0, g['b'], g['k'], g['sy'])),
           ha='center', va='top', fontsize=7.5)
    b.set_xlim(-4, wx + 4)
    b.set_ylim(-3.6, z0 + 5.0)
    b.set_xlabel(T('西の縁からの x (m)', 'x from the west edge (m)'))
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    F.label(b, 175, 9.0, T('dam_gw: 湖面のセルの\n地下水頭 = 湖水位', 'dam_gw: head under\na lake = lake level'),
            ha='center', va='center', fontsize=7)
    b.set_title(T('(b) 構成 1 の東西の断面と定常の地下水頭', '(b) Configuration 1, section and steady head'))

    # (c) 構成 2 の断面
    heq = closed_level(g2, lakes2)
    base(c, g2, z0)
    F.rect(c, 0, g2['b'], wx, hini - g2['b'], F.WATER, zorder=1)
    c.plot([0, wx], [heq, heq], color=F.THEORY, lw=1.1, ls=(0, (4, 2)), zorder=4)
    strips(c, g2, lakes2, z0, top=lambda n, lk: T('湖 %d' % n, 'lake %d' % n))
    for n, lk in lakes2.items():
        level(c, g2, lk, lk['hinit'])
        level(c, g2, lk, lk['hmin'], color=F.TEXT2, lw=1.0, ls=(0, (1.5, 1.5)))
    F.label(c, 14, lakes2[1]['hinit'], T('湖 1 の初めの水位 %g m' % lakes2[1]['hinit'],
                                         'lake 1 at first %g m' % lakes2[1]['hinit']),
            ha='left', va='center', fontsize=7)
    F.label(c, 216, lakes2[3]['hinit'] - 0.4, T('湖 3 の初め\n%g m' % lakes2[3]['hinit'], 'lake 3 at first\n%g m' % lakes2[3]['hinit']),
            ha='right', va='top', fontsize=7)
    F.label(c, 115, lakes2[2]['hmin'] - 0.4, T('床 %g m\n(dam_hmin)' % lakes2[2]['hmin'], 'floor %g m\n(dam_hmin)' % lakes2[2]['hmin']),
            ha='center', va='top', fontsize=7)
    F.label(c, 62, heq + 0.5, T('そろう水位 H_eq = %.2f m' % heq, 'common level H_eq = %.2f m' % heq), ha='center',
            va='bottom', fontsize=7)
    F.label(c, 62, hini - 0.5, T('初めの地下水位 %g m' % hini, 'initial water table %g m' % hini), ha='center', va='top',
            fontsize=7)
    F.note(c, wx / 2, -1.4, T('3 つとも貯留の湖(線形 HV)。湧き出し・放流なし、縁は無流束(閉じた系)',
                              'all three are storage lakes (linear HV); no source, no release, no-flux edges (closed)'),
           ha='center', va='top', fontsize=7.5)
    c.set_xlim(-4, wx + 4)
    c.set_ylim(-3.6, z0 + 5.0)
    c.set_xlabel(T('西の縁からの x (m)', 'x from the west edge (m)'))
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    c.set_title(T('(c) 構成 2 の東西の断面(初めとそろう水位)', '(c) Configuration 2 (initial and common levels)'))

    # (d) 計算の組み合わせ
    th = M.T_SAVE / 3600.0
    tend = g['tt'] / 3600.0
    runs = [(T('構成 1', 'config 1'), 'param_chain.txt', 0, tend, 0,
             T('湖面をラスタで与える(fn_dam_map)', 'lake surfaces from the raster (fn_dam_map)')),
            (T('構成 1L', 'config 1L'), 'wrk_param_list.txt', 0, tend, 0,
             T('湖面をセルの一覧で与える(fn_dam_in_cell)\n→ 構成 1 とバイト一致(判定 1)',
               'lake surfaces from cell lists (fn_dam_in_cell)\n→ bit-identical to config 1 (criterion 1)')),
            (T('再開の前半', 'restart, part 1'), 'wrk_param_rt1.txt', 0, th, 1,
             T('%g 時間で状態を保存(f_state_save)' % th, 'saves the state at %g h (f_state_save)' % th)),
            (T('再開の後半', 'restart, part 2'), 'wrk_param_rt2.txt', th, tend, 1,
             T('保存から再開(f_state_restore)\n→ %g 時間より後が構成 1 とバイト一致(判定 5)' % th,
               'restores and continues (f_state_restore)\n→ bit-identical to config 1 after %g h (criterion 5)' % th)),
            (T('構成 2', 'config 2'), 'param_closed.txt', 0, tend, 2,
             T('3 つとも貯留の湖にした閉じた系', 'closed system: all three lakes store water'))]
    for k, (name, fn, t0, t1, ci, text) in enumerate(runs):
        y = k * 1.0
        d.plot([t0, t1], [y, y], color=F.SERIES[ci], lw=5, solid_capstyle='butt', zorder=3)
        F.label(d, t0 + 1.0, y + 0.2, text, ha='left', va='top', fontsize=7)
    d.axvline(th, color=F.TEXT2, lw=0.8, ls=':')
    F.note(d, th + 0.6, -0.62, T('保存の時刻 %g 時間' % th, 'save time %g h' % th), ha='left', va='bottom', fontsize=7.5)
    d.set_yticks(range(len(runs)))
    d.set_yticklabels(['%s\n%s' % (name, fn) for name, fn, *_ in runs], fontsize=7.5)
    d.set_ylim(len(runs) - 0.25, -0.75)
    d.set_xlim(0, tend)
    d.set_xticks(np.arange(0, tend + 1, 12))
    d.set_xlabel(T('時刻 (時間)', 'time (h)'))
    F.grid(d, axis='x')
    F.note(d, tend, len(runs) - 0.35, T('dt = %g s。湖の記録 %g 分ごと・分布の出力 %g 時間ごと'
                                        % (float(P['dt']), g['recrd'] / 60, float(P['dt_file']) / 3600),
                                        'dt = %g s; lake records every %g min, maps every %g h'
                                        % (float(P['dt']), g['recrd'] / 60, float(P['dt_file']) / 3600)),
           ha='right', va='bottom', fontsize=7)
    d.set_title(T('(d) 計算の組み合わせ(./Run.sh が回す 5 本)', '(d) The five runs of ./Run.sh'))
    F.save(fig, 'setup.webp')


def closed_level(g, lakes):
    """構成 2 のそろう水位 H_eq(Check_lake.mode_closed と同じ式)。"""
    a_all = g['nx'] * g['ny'] * g['dx'] * g['dy']
    vol = sum(lk['area'] * (lk['hinit'] - lk['hmin']) for lk in lakes.values()) + g['sy'] * g['sat0'] * g['sd'] * a_all
    return (vol + sum(lk['area'] * lk['hmin'] for lk in lakes.values()) + g['sy'] * g['b'] * a_all) / \
        (sum(lk['area'] for lk in lakes.values()) + g['sy'] * a_all)


# ---------------------------------------------------------------------------------------------------- 結果図
def chain():
    g, lmap, lakes, src = C.setup('chain')
    s = C.dupuit(g, lakes)
    dx = g['dx']
    th = M.T_SAVE / 3600.0
    tend = g['tt'] / 3600.0
    ch = {n: rows('chain', n) for n in lakes}
    rt = {n: rows('rt2', n) for n in lakes}
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, hspace=0.36, wspace=0.22)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    e = fig.add_subplot(gs[1, 1])

    def restarted(r):
        k = (r['t'] > th + 1e-9) & (np.abs(np.round(r['t'] / 3.0) * 3.0 - r['t']) < 1e-6)
        return r['t'][k], k

    for ax, key in ((a, 'h'), (b, 'qgw')):
        for n, lk in lakes.items():
            ax.plot(ch[n]['t'], ch[n][key], color=F.SERIES[n - 1], lw=1.3, zorder=3,
                    label=T('湖 %d(%s)' % (n, KIND[lk['storage']]), 'lake %d (%s)' % (n, KIND[lk['storage']])))
            tt, k = restarted(rt[n])
            ax.plot(tt, rt[n][key][k], ls='none', marker='o', ms=4.0, mfc='white', mec=F.SERIES[n - 1], mew=1.0,
                    zorder=4)
        ax.axvline(th, color=F.TEXT2, lw=0.7, ls=':')
        ax.set_xlim(0, tend)
        ax.set_xticks(np.arange(0, tend + 1, 12))
        ax.set_xlabel(T('時刻 (時間)', 'time (h)'))
        F.grid(ax)
    hs = a.get_legend_handles_labels()[0]
    hs.append(F.plt.Line2D([], [], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('定常の解', 'steady solution')))
    hs.append(F.plt.Line2D([], [], ls='none', marker='o', ms=4.0, mfc='white', mec=F.TEXT2, mew=1.0,
                           label=T('再開の後半(3 時間ごと)', 'restart, part 2 (every 3 h)')))
    a.axhline(s['h2'], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=2)
    F.note(a, th + 0.6, 18.5, T('%g 時間で保存' % th, 'saved at %g h' % th), ha='left', va='bottom', fontsize=7)
    r2 = ch[2]
    F.label(a, tend - 1, s['h2'] + 0.3, T('%g 時間: %.4f m(解 %.4f m)' % (tend, r2['h'][-1], s['h2']),
                                            '%g h: %.4f m (solution %.4f m)' % (tend, r2['h'][-1], s['h2'])),
            ha='right', va='bottom', fontsize=7)
    a.set_ylim(11.0, 19.4)
    a.set_ylabel(T('湖の水位 H (m)', 'lake level H (m)'))
    a.legend(handles=hs, loc='lower right', fontsize=7, bbox_to_anchor=(1.0, 0.15))
    a.set_title(T('(a) 構成 1 の湖の水位(線 = 通し、○ = 再開)', '(a) Configuration 1, lake levels (lines: straight, ○: restarted)'))

    for v in (s['q'], 0.0, -s['q']):
        b.axhline(v, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=2)
    F.label(b, tend - 1, s['q'] + 0.12, T('Q = %.3f m³/s(解)' % s['q'], 'Q = %.3f m³/s (solution)' % s['q']),
            ha='right', va='bottom', fontsize=7)
    F.label(b, tend - 1, -s['q'] - 0.12, '−Q', ha='right', va='top', fontsize=7)
    F.label(b, tend - 1, 2.1, T('%g 時間の値: 湖 1 %.4f・湖 2 %.4f・湖 3 %.4f m³/s\n湖 3 の Qin(湧き出し)は t > 0 で %.4f m³/s'
                          % (tend, ch[1]['qgw'][-1], abs(ch[2]['qgw'][-1]), ch[3]['qgw'][-1], ch[3]['qin'][-1]),
                          'at %g h: lake 1 %.4f, lake 2 %.4f, lake 3 %.4f m³/s\nlake 3 Qin (source) %.4f m³/s for t > 0'
                          % (tend, ch[1]['qgw'][-1], abs(ch[2]['qgw'][-1]), ch[3]['qgw'][-1], ch[3]['qin'][-1])),
            ha='right', va='center', fontsize=7)
    b.set_ylim(-1.6, 5.6)
    b.set_ylabel(T('Qgw (m³/s。正 = 湖 → 地下)', 'Qgw (m³/s, positive: lake → ground)'))
    b.legend(loc='upper right', fontsize=7)
    b.set_title(T('(b) 構成 1 の湖と地下の交換 Qgw', '(b) Configuration 1, lake–groundwater exchange Qgw'))

    # (c) 地下水頭の東西の断面(中央の行)
    nums = numbers(res('chain'))
    jrow = g['ny'] // 2                                   # 中央の行(0 から)
    xc = (np.arange(g['nx']) + 0.5) * dx
    for n, lk in lakes.items():
        c.axvspan((lk['cols'][0] - 1) * dx, lk['cols'][-1] * dx, color=F.WINDOW, lw=0, zorder=0)
        x0, x1 = (lk['cols'][0] - 1) * dx, lk['cols'][-1] * dx
        ha = 'left' if x0 == 0 else ('right' if x1 == g['nx'] * dx else 'center')
        F.note(c, {'left': x0 + 1, 'right': x1 - 1, 'center': (x0 + x1) / 2}[ha], 18.9, T('湖 %d' % n, 'lake %d' % n),
               ha=ha, va='bottom', fontsize=7)
    xs, hs_ = steady_line(g, s)
    c.plot(xs, hs_, color=F.THEORY, lw=1.0, zorder=2, label=T('定常の解(Dupuit)', 'steady solution (Dupuit)'))
    c.axhline(g['b'] + g['sat0'] * g['sd'], color=F.TEXT2, lw=0.8, ls=(0, (4, 2)), label=T('初め', 'initial'))
    for k, hour in enumerate((6, 12, 24, tend)):
        nn = 9998 if hour == tend else [m for m, t in nums.items() if abs(t - hour * 3600.0) < 1e-6 and m < 9998][0]
        hg = C.read_bil(os.path.join(res('chain'), 'Hg%04d.bil' % nn), g['nx'], g['ny'])
        c.plot(xc, [g['b'] + v / g['sy'] for v in hg[jrow]], ls='none', marker='o', ms=3.4, color=F.SERIES[k],
               mec='white', mew=0.4, zorder=3, label=T('%g 時間' % hour, '%g h' % hour))
    c.set_xlim(0, g['nx'] * dx)
    c.set_ylim(11.0, 19.6)
    c.set_xlabel(T('西の縁からの x (m)', 'x from the west edge (m)'))
    c.set_ylabel(T('地下水頭 (m)', 'groundwater head (m)'))
    F.grid(c)
    c.legend(loc='upper right', fontsize=7, ncol=2, bbox_to_anchor=(1.0, 0.93))
    c.set_title(T('(c) 構成 1 の地下水頭(中央の行 j = %d)' % (jrow + 1),
                  '(c) Configuration 1, head along row j = %d' % (jrow + 1)))

    # (d) 72 時間の地下水頭と解のずれ(帯水層の全セル)
    hg = C.read_bil(os.path.join(res('chain'), 'Hg9998.bil'), g['nx'], g['ny'])
    xs_d, dv = [], []
    for j in range(g['ny']):
        for i in range(1, g['nx'] + 1):
            if lmap[j][i - 1] > 0:
                continue
            xs_d.append((i - 0.5) * dx)
            dv.append((g['b'] + hg[j][i - 1] / g['sy'] - s['head'](i)) * 1e6)
    F.band(e, -C.TOL_HEAD * 1e6, C.TOL_HEAD * 1e6, label=T('許容 ±%s m' % sci(C.TOL_HEAD), 'tolerance ±%s m' % sci(C.TOL_HEAD)))
    for n, lk in lakes.items():
        e.axvspan((lk['cols'][0] - 1) * dx, lk['cols'][-1] * dx, color=F.WINDOW, lw=0, zorder=0)
    e.axhline(0, color=F.TEXT2, lw=0.6)
    e.plot(xs_d, dv, ls='none', marker='o', ms=3.0, color=F.SERIES[0], mec='white', mew=0.3, zorder=3,
           label=T('計算 − 解(%d セル)' % len(dv), 'model − solution (%d cells)' % len(dv)))
    worst = max(abs(v) for v in dv)
    F.label(e, 120, 7.5, T('最大 |ずれ| %s m = 許容の %.2f 倍' % (sci(worst * 1e-6, '%.1e'), worst * 1e-6 / C.TOL_HEAD),
                           'largest |difference| %s m = %.2f of the tolerance'
                           % (sci(worst * 1e-6, '%.1e'), worst * 1e-6 / C.TOL_HEAD)),
            ha='center', va='center', fontsize=7)
    e.set_xlim(0, g['nx'] * dx)
    e.set_ylim(-12, 12)
    e.set_xlabel(T('西の縁からの x (m)', 'x from the west edge (m)'))
    e.set_ylabel(T('地下水頭のずれ (10⁻⁶ m)', 'head difference (10⁻⁶ m)'))
    F.grid(e)
    e.legend(loc='lower right', fontsize=7)
    e.set_title(T('(d) %g 時間の地下水頭 − 解(帯水層の全セル)' % tend,
                  '(d) Head at %g h − solution (all aquifer cells)' % tend))
    F.save(fig, 'chain.svg')


def numbers(d):
    """FILENUMBER.csv: 出力の番号 → 時刻 (s)。"""
    out = {}
    for line in open(os.path.join(d, 'FILENUMBER.csv')):
        p = [x.strip() for x in line.split(',')]
        if p[0].isdigit():
            out[int(p[0])] = float(p[2])
    return out


def closed():
    g, lmap, lakes, src = C.setup('closed')
    heq = closed_level(g, lakes)
    tend = g['tt'] / 3600.0
    cl = {n: rows('closed', n) for n in lakes}
    fig, ax = F.figure(1, 3, width=11.0, height=3.7, gridspec_kw=dict(wspace=0.36))
    a, b, c = ax
    for n, lk in lakes.items():
        a.plot(cl[n]['t'], cl[n]['h'], color=F.SERIES[n - 1], lw=1.3, zorder=3,
               label=T('湖 %d(初め %g m)' % (n, lk['hinit']), 'lake %d (%g m at first)' % (n, lk['hinit'])))
    a.axhline(heq, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=2, label=T('そろう水位 H_eq', 'common level H_eq'))
    F.label(a, tend - 1, heq + 0.25, 'H_eq = %.4f m' % heq, ha='right', va='bottom', fontsize=7)
    a.set_xlim(0, tend)
    a.set_xticks(np.arange(0, tend + 1, 12))
    a.set_ylim(10.0, 18.5)
    a.set_xlabel(T('時刻 (時間)', 'time (h)'))
    a.set_ylabel(T('湖の水位 H (m)', 'lake level H (m)'))
    F.grid(a)
    a.legend(loc='upper right', fontsize=7)
    a.set_title(T('(a) 構成 2 の湖の水位', '(a) Configuration 2, lake levels'))

    F.band(b, -C.TOL_ROW * 1e5, C.TOL_ROW * 1e5, label=T('許容 ±%s m' % sci(C.TOL_ROW), 'tolerance ±%s m' % sci(C.TOL_ROW)))
    for n, lk in lakes.items():
        r = cl[n]
        b.plot(r['t'], (r['h'] - (lk['hmin'] + r['v'] / lk['area'])) * 1e5, ls='none', marker='o', ms=2.2,
               color=F.SERIES[n - 1], mew=0, zorder=3, label=T('湖 %d' % n, 'lake %d' % n))
    b.axhline(0, color=F.TEXT2, lw=0.6)
    b.set_xlim(0, tend)
    b.set_xticks(np.arange(0, tend + 1, 12))
    b.set_ylim(-8, 8)
    b.set_xlabel(T('時刻 (時間)', 'time (h)'))
    b.set_ylabel(T('H − (hmin + V/A) (10⁻⁵ m)', 'H − (hmin + V/A) (10⁻⁵ m)'))
    F.grid(b)
    b.legend(loc='upper right', fontsize=7, ncol=2)
    F.note(b, tend / 2, -7.0, T('CSV の H は小数 4 桁(丸め ±5×10⁻⁵ m)', 'H has 4 decimals in the CSV (rounding ±5×10⁻⁵ m)'),
           ha='center', va='center', fontsize=7)
    b.set_title(T('(b) 線形 HV(記録の全行)', '(b) Linear HV, every record row'))

    logs = C.log_rows(os.path.join(res('closed'), 'Log.txt'))
    s0 = logs[0][3]
    c.plot([r[0] / 3600.0 for r in logs], [(r[3] - s0) * 1e15 for r in logs], color=F.SERIES[0], lw=0.8,
           marker='o', ms=2.6, mec='white', mew=0.3, zorder=3)
    c.axhline(0, color=F.TEXT2, lw=0.6)
    d = max(abs(r[3] - s0) for r in logs)
    F.label(c, tend / 2, 15, T('最大 |ずれ| %s m\n(許容 ±%s m は枠の外)' % (sci(d, '%.1e'), sci(C.TOL_S)),
                               'largest |difference| %s m\n(tolerance ±%s m is outside the frame)'
                               % (sci(d, '%.1e'), sci(C.TOL_S))),
            ha='center', va='center', fontsize=7)
    c.set_xlim(0, tend)
    c.set_xticks(np.arange(0, tend + 1, 12))
    c.set_ylim(-20, 20)
    c.set_xlabel(T('時刻 (時間)', 'time (h)'))
    c.set_ylabel(T('S_total − 初めの値 (10⁻¹⁵ m)', 'S_total − initial (10⁻¹⁵ m)'))
    F.grid(c)
    c.set_title(T('(c) 全水量(Log.txt の S_total)', '(c) Total water (S_total of Log.txt)'))
    F.save(fig, 'closed.svg')


if __name__ == '__main__':
    setup()
    chain()
    closed()
