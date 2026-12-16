#!/usr/bin/env python3
"""test/paddy の図: 水田貯留のタンク(表現 A)・区画の解像(表現 B)・落水口の装置の配置と、厳密解・参照解・保存則との比較。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)・figs/result_checks.webp(判定の値)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図の数値は param*.txt の値で、表現 B の区画の分布は make_plots.py の関数で一時ディレクトリに作り直して読む
(Run.sh の前でも描ける)。結果図と判定の値の図は ./Run.sh の結果(result・result_<構成>)を読む。厳密解・参照解は
Check_paddy.py の検定関数を回し、その中で比べる解(compare に渡す解)を受け取る(同じ式を書き直さない)。判定の値の図は、
検定が表示する値を集めて許容で割って並べる(表示しない値のいくつかは、検定と同じ式で計算する。図の注記に書く)。
"""
import contextlib
import io
import math
import os
import re
import sys
import tempfile

import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.patches import Circle, Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_paddy as C  # noqa: E402
import make_plots as MP  # noqa: E402

H = 3600.0
NUM = re.compile(r'[-+]?\d\.\d+e[-+]\d+')
ROAD = '#f3f1ec'                # 道路・区画でないセル(地盤 0 m)


def path(*p):
    return os.path.join(HERE, *p)


def tint(color, a):
    r, g, b = to_rgb(color)
    return (1 - a + a * r, 1 - a + a * g, 1 - a + a * b)


def rows(res):
    return C.read_csv(path(res, 'paddy.csv'))


def col(rs, key):
    return np.array([r[key] for r in rs])


# ---------------------------------------------------------------- 検定関数を回す
def run_check(func, *args):
    """検定関数を回し、表示の行と、compare に渡された解({ラベル: (列, 解, 基準, 下限)})を返す。"""
    buf = io.StringIO()
    refs = {}
    orig = C.compare

    def capture(rs, key, ref, hmin, tol, label, base=0.0):
        refs[label] = (key, dict(ref), base, hmin)
        return orig(rs, key, ref, hmin, tol, label, base)
    C.compare = capture
    cwd = os.getcwd()
    os.chdir(HERE)
    try:
        with contextlib.redirect_stdout(buf):
            func(*args)
    except SystemExit:
        pass
    finally:
        os.chdir(cwd)
        C.compare = orig
    lines = [s for s in buf.getvalue().splitlines() if s.startswith('  ok') or s.startswith('FAIL')]
    return lines, refs


CHECKS = {
    'weir': (C.check_weir, 'result'),
    'open': (C.check_open, 'result_open'),
    'sep': (C.check_sep, 'result_sep'),
    'steady': (C.check_steady, 'result_steady'),
    'spill': (C.check_spill, 'result_spill'),
    'mix': (C.check_mix, 'result_mix', 'result_mix_nopd'),
    'wash': (C.check_erosion, 'result_wash', 'wash'),
    'splash': (C.check_erosion, 'result_splash', 'splash'),
    'tw_back': (C.check_tw_back, 'result_tw_back'),
    'tw_fill': (C.check_tw_fill, 'result_tw_fill'),
    'tw_flood': (C.check_tw_flood, 'result_tw_flood'),
    'tw_drain': (C.check_tw_drain, 'result_tw_drain'),
    'b_drain': (C.check_b_drain, 'result_b_drain'),
    'b_tight': (C.check_b_tight, 'result_b_tight'),
    'b_over': (C.check_b_over, 'result_b_over'),
    'b_back': (C.check_b_even, 'result_b_back', 'b_back_e.txt', 0.20, False),
    'b_ext': (C.check_b_even, 'result_b_ext', 'b_ext_e.txt', 0.40, True),
    'b_bank': (C.check_b_bank, 'result_b_bank'),
    'b_chain': (C.check_b_chain, 'result_b_chain'),
    'b_rw': (C.check_b_rw, 'result_b_rw'),
    'b_rwc': (C.check_b_rwc, 'result_b_rwc'),
    'wq_a': (C.check_wq_a, 'result_wq_a'),
    'wq_rain': (C.check_wq_rain, 'result_wq_rain'),
    'wq_tw': (C.check_wq_tw, 'result_wq_tw'),
    'wq_b': (C.check_wq_b, 'result_wq_b'),
    'wq_vs': (C.check_wq_vs, 'result_wq_vs'),
    'sed_tw': (C.check_sed_tw, 'result_sed_tw'),
    'b_sed': (C.check_b_sed, 'result_b_sed'),
    'wq_kd': (C.check_wq_kd, 'result_wq_kd', 'result_wq_kd_off'),
    'wq_bkd': (C.check_wq_bkd, 'result_wq_bkd', 'result_wq_bkd_off'),
    'catch': (C.check_catch, 'result_catch', False),
    'catch_tw': (C.check_catch, 'result_catch_tw', True),
    'catch_wq': (C.check_wq_rain, 'result_catch_wq'),
    'catch_sp': (C.check_catch_sp, 'result_catch_sp', False),
    'catch_sp_tw': (C.check_catch_sp, 'result_catch_sp_tw', True),
}
_DONE = {}


def check(name):
    if name not in _DONE:
        func, *args = CHECKS[name]
        _DONE[name] = run_check(func, *args)
    return _DONE[name]


def value(name, keys, k=0):
    """検定 name の表示の行のうち keys をすべて含む行の、k 番目の e 表記の数値の絶対値(行が複数なら最大)。"""
    v = [abs(float(NUM.findall(s)[k])) for s in check(name)[0] if all(key in s for key in keys)]
    if not v:
        raise KeyError((name, keys))
    return max(v)


# ---------------------------------------------------------------- 配置図
def board_sketch(ax, x0, crest, width, frame_h=0.34, water=0.25):
    """落水口の枠(左右の柱)と、天端 crest・幅 width の板の正面図。板より上の背後に水(水位 water)。"""
    half = width / 2
    F.rect(ax, x0 - half, 0.0, width, water, F.WATER, zorder=1)
    F.rect(ax, x0 - half - 0.03, 0.0, 0.03, frame_h, F.WALL, zorder=3)
    F.rect(ax, x0 + half, 0.0, 0.03, frame_h, F.WALL, zorder=3)
    F.rect(ax, x0 - half, 0.0, width, crest, F.HIGH, ec=F.GROUND_LINE, lw=0.6, zorder=2)
    ax.plot([x0 - half, x0 + half], [water, water], color=F.WATER_LINE, lw=1.0, zorder=2.5)


def setup():
    tmp = tempfile.mkdtemp()
    for f in (MP.drain, MP.rw, MP.tight, MP.back):
        f(tmp)

    def ras(name):
        with open(os.path.join(tmp, name)) as f:
            return np.array([[float(v) for v in line.split()] for line in f if line.split()])

    fig = F.plt.figure(figsize=(11.0, 10.0))
    gs = fig.add_gridspec(3, 1, height_ratios=[2.7, 1.8, 3.9], hspace=0.26)
    g1 = gs[0].subgridspec(1, 2, width_ratios=[1.25, 1.0], wspace=0.16)
    g3 = gs[2].subgridspec(1, 3, width_ratios=[0.95, 1.3, 1.08], wspace=0.10)

    # ---------- (a) 表現 A のタンク(片方向)
    a = fig.add_subplot(g1[0])
    a.set_title(T('(a) 表現 A: セルの水田のタンク(片方向。base・open・sep・steady ほか)',
                  '(a) Representation A: paddy tanks of a cell (one-way; base, open, ...)'))
    hl = 0.30
    F.rect(a, -0.6, -0.09, 11.2, 0.09, F.GROUND, zorder=1)
    a.plot([-0.6, 10.6], [0, 0], color=F.GROUND_LINE, lw=0.9, zorder=3)
    for x0, x1 in [(-0.45, 0.0), (3.75, 4.1), (5.9, 6.25), (10.0, 10.45)]:
        F.rect(a, x0, 0.0, x1 - x0, hl, F.HIGH, ec=F.GROUND_LINE, lw=0.6, zorder=4)
    # 水(種類 1 は H1 = 0.22 m、種類 2 は H2 = 0.28 m、地表は h_D)
    for x0, x1, hw in ((0.0, 3.75, 0.22), (6.25, 10.0, 0.28), (4.1, 5.9, 0.015)):
        F.rect(a, x0, 0.0, x1 - x0, hw, F.WATER, zorder=2)
        a.plot([x0, x1], [hw, hw], color=F.WATER_LINE, lw=1.2, zorder=3)
    # 落水口: 畦畔の下の管。種類 1 は入口に水位調整板(天端 z)、種類 2 は入口に穴のある板
    F.rect(a, 3.75, 0.0, 0.35, 0.07, 'white', zorder=4.5)
    F.rect(a, 3.75, 0.0, 0.06, 0.03, F.WALL, zorder=4.6)
    F.rect(a, 5.9, 0.0, 0.35, 0.07, 'white', zorder=4.5)
    F.rect(a, 6.19, 0.022, 0.06, 0.048, F.WALL, zorder=4.6)
    F.arrow(a, (3.2, 0.105), (4.75, 0.022))
    F.arrow(a, (6.9, 0.03), (5.25, 0.022))
    F.label(a, 2.75, 0.258, r'$q_1 = Q_1(H_1, h_D)/A_\mathrm{plot}$', ha='center', va='center', fontsize=7.5)
    F.label(a, 8.1, 0.06, r'$q_2 = Q_2(H_2, h_D)/A_\mathrm{plot}$', ha='center', va='center', fontsize=7.5)
    F.label(a, 1.6, 0.15, T('種類 1: 通常の落水口\n', 'class 1: normal outlet\n') + r'$a_1 = a\,(1-r)$,  $H_1$',
            ha='center', va='center', fontsize=7.5)
    F.label(a, 8.1, 0.17, T('種類 2: 田んぼダム\n', 'class 2: paddy dam\n') + r'$a_2 = a\,r$,  $H_2$',
            ha='center', va='center', fontsize=7.5)
    F.note(a, 3.68, 0.033, 'z', ha='right', va='bottom', color=F.TEXT, fontsize=7.5)
    F.note(a, 5.0, 0.03, r'$h_D$', ha='center', va='bottom', color=F.TEXT, fontsize=7.5)
    # 越流(畦畔高を超えた分はすぐ地表へ)
    a.annotate('', xy=(5.45, 0.1), xytext=(6.7, 0.29), zorder=6,
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=1.0, ls=(0, (3, 2)), mutation_scale=9,
                               connectionstyle='arc3,rad=0.45'))
    F.note(a, 4.2, 0.2, T('H > 畦畔高\nの分は\nすぐ地表へ', 'excess over\nthe levee\nspills'),
           ha='left', va='center', color=F.TEXT, fontsize=6.8, zorder=7)
    for xr in (0.8, 1.9, 3.0, 4.6, 5.4, 7.2, 8.3, 9.4):
        a.annotate('', xy=(xr, 0.36), xytext=(xr, 0.44),
                   arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.0, mutation_scale=8))
    F.note(a, 5.0, 0.45, T('雨 R(水田の上はタンクへ、ほかは地表へ)', 'rain R (onto the paddies into the tanks, else onto the surface)'),
           ha='center', va='bottom', color=F.TEXT, fontsize=7.5)
    for xp in (1.0, 8.1):
        a.annotate('', xy=(xp, -0.085), xytext=(xp, -0.01),
                   arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=1.0, mutation_scale=8))
    F.note(a, 1.15, -0.06, T('減水深(系外へ)', 'percolation (out)'), ha='left', va='center', fontsize=7)
    F.note(a, 8.25, -0.06, T('減水深', 'percolation'), ha='left', va='center', fontsize=7)
    F.label(a, 5.0, -0.045, T('地表 1 − a(浅水流)', 'surface 1 − a (SWE)'), ha='center', va='center', fontsize=7)
    F.dim(a, (10.95, 0.0), (10.95, hl), T('畦畔高\n0.30 m', 'levee\n0.30 m'))
    a.set_xlim(-0.7, 11.6)
    a.set_ylim(-0.1, 0.5)
    a.axis('off')

    # ---------- (b) 双方向の階段形の断面
    b = fig.add_subplot(g1[1])
    b.set_title(T('(b) 双方向(f_pd_exchange = 1)の断面: tw_back・tw_fill',
                  '(b) Two-way (f_pd_exchange = 1): tw_back, tw_fill'))
    f_np = 0.4                       # 水田でない面積の割合 1 − a/gv(a = 0.6、gv = 1)

    def sec(x0, tank, surf, eq=None, init=None):
        F.rect(b, x0 - 0.02, -0.07, 1.04, 0.07, F.GROUND, zorder=1)
        b.plot([x0 - 0.02, x0 + 1.02], [0, 0], color=F.GROUND_LINE, lw=0.9, zorder=3)
        if surf > hl:
            F.rect(b, x0, 0.0, f_np, hl, F.WATER, zorder=2)
            F.rect(b, x0, hl, 1.0, surf - hl, F.WATER, zorder=2)
            b.plot([x0, x0 + 1.0], [surf, surf], color=F.WATER_LINE, lw=1.2, zorder=3)
        else:
            F.rect(b, x0, 0.0, f_np, surf, F.WATER, zorder=2)
            b.plot([x0, x0 + f_np], [surf, surf], color=F.WATER_LINE, lw=1.2, zorder=3)
        if tank > 0:
            F.rect(b, x0 + f_np + 0.025, 0.0, 1.0 - f_np - 0.025, tank, F.WATER, zorder=2)
            b.plot([x0 + f_np + 0.025, x0 + 1.0], [tank, tank], color=F.WATER_LINE, lw=1.2, zorder=3)
        F.rect(b, x0 + f_np, 0.0, 0.025, hl, F.HIGH, ec=F.GROUND_LINE, lw=0.6, zorder=4)
        F.rect(b, x0 + f_np, 0.0, 0.025, 0.03, F.WALL, zorder=4.5)
        if eq is not None:
            b.plot([x0, x0 + 1.0], [eq, eq], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=5)
        if init is not None:
            b.plot([x0, x0 + 1.0], [init, init], color=F.TEXT2, lw=0.9, ls=(0, (1, 2)), zorder=5)
        F.note(b, x0 + f_np / 2, -0.035, r'$f = 1 - a/g_v$' + '\n= 0.4', ha='center', va='center', fontsize=7,
               color=F.TEXT)
        F.note(b, x0 + 0.71, -0.035, 'a = 0.6', ha='center', va='center', fontsize=7, color=F.TEXT)

    sec(0.0, 0.0, 0.15, eq=0.06)
    F.label(b, 0.2, 0.175, T('地表 0.15 m', 'surface 0.15 m'), ha='center', va='bottom', fontsize=7)
    F.label(b, 0.71, 0.075, T('平衡 0.06 m\n(タンクは空から)', 'equilibrium 0.06 m\n(tank starts empty)'),
            ha='center', va='bottom', fontsize=7)
    F.arrow(b, (0.3, 0.045), (0.55, 0.045), lw=1.2)
    sec(1.35, hl, 0.338, init=0.50)
    F.label(b, 1.85, 0.515, T('初め 0.50 m(畦畔より上)', 'initial 0.50 m (above the levee)'), ha='center',
            va='bottom', fontsize=7)
    F.label(b, 1.85, 0.345, T('最初のステップの後 0.338 m', 'after the first step 0.338 m'), ha='center',
            va='bottom', fontsize=7)
    F.label(b, 2.06, 0.17, T('0.03 m → 畦畔高\n(畦畔を越えて満水)', '0.03 m → levee crest\n(filled over the levee)'),
            ha='center', va='center', fontsize=7)
    F.note(b, 1.18, 0.25, T('畦畔高\n0.30 m', 'levee\n0.30 m'), ha='center', va='center', fontsize=7)
    b.plot([1.1, 1.35], [hl, hl], color=F.TEXT2, lw=0.7, ls=':')
    b.set_xlim(-0.05, 2.4)
    b.set_ylim(-0.08, 0.58)
    b.axis('off')

    # ---------- (c) 落水口の装置(正面図、寸法 m)
    c = fig.add_subplot(gs[1])
    c.set_title(T('(c) 落水口の装置(正面図。寸法は m、青は湛水深 0.25 m の水面)。( )は使う構成',
                  '(c) Outlet devices (front views; dimensions in m; blue: ponding depth 0.25 m). '
                  'In ( ): configurations'))
    xs = [0.0, 0.74, 1.48, 2.22, 3.2]
    # 1 水位調整板(型 0)
    board_sketch(c, xs[0], 0.03, 0.30)
    F.dim(c, (xs[0] - 0.15, 0.30), (xs[0] + 0.15, 0.30), '0.30', offset=(0, 0.0))
    F.label(c, xs[0] + 0.21, 0.03, T('天端 0.03', 'crest 0.03'), ha='left', va='center', fontsize=7)
    # 2 三角の切欠き 60°(型 2)
    x0 = xs[1]
    board_sketch(c, x0, 0.29, 0.30)
    tn = math.tan(math.radians(30.0))
    c.add_patch(Polygon([(x0, 0.0), (x0 - 0.25 * tn, 0.25), (x0 + 0.25 * tn, 0.25)], closed=True,
                        fc=F.WATER, ec=F.GROUND_LINE, lw=0.6, zorder=2.6))
    c.add_patch(Polygon([(x0 - 0.25 * tn, 0.25), (x0 - 0.29 * tn, 0.29), (x0 + 0.29 * tn, 0.29),
                         (x0 + 0.25 * tn, 0.25)], closed=True, fc='white', ec=F.GROUND_LINE, lw=0.6, zorder=2.6))
    F.label(c, x0 + 0.21, 0.10, '60°', ha='left', va='center', fontsize=7)
    F.label(c, x0 + 0.21, 0.29, T('板の天端 0.29', 'board 0.29'), ha='left', va='center', fontsize=7)
    # 3 円の穴 φ0.05(型 2)
    x0 = xs[2]
    board_sketch(c, x0, 0.29, 0.30)
    c.add_patch(Circle((x0, 0.025), 0.025, fc=F.WATER, ec=F.GROUND_LINE, lw=0.6, zorder=2.6))
    F.label(c, x0 + 0.21, 0.035, T('φ 0.05\n下端 0', 'φ 0.05\nbottom 0'), ha='left', va='center', fontsize=7)
    F.label(c, x0 + 0.21, 0.29, T('板の天端 0.29', 'board 0.29'), ha='left', va='center', fontsize=7)
    # 4 長方形の穴 0.12 × 0.05(型 2)
    x0 = xs[3]
    board_sketch(c, x0, 0.29, 0.30)
    F.rect(c, x0 - 0.06, 0.03, 0.12, 0.05, F.WATER, ec=F.GROUND_LINE, lw=0.6, zorder=2.6)
    F.label(c, x0 + 0.21, 0.055, T('0.12 × 0.05\n下端 0.03', '0.12 × 0.05\nbottom 0.03'), ha='left', va='center',
            fontsize=7)
    # 5 機能分離型(型 1): 水位調整板(天端 0.03)と、穴 φ0.05 の流出量調整板(天端 0.20 の越流は sep だけ。
    #   steady・spill は pd_plate_h を与えず、越流しない)
    x0 = xs[4]
    board_sketch(c, x0 - 0.22, 0.03, 0.30)
    board_sketch(c, x0 + 0.22, 0.20, 0.30)
    c.add_patch(Circle((x0 + 0.22, 0.025), 0.025, fc=F.WATER, ec=F.GROUND_LINE, lw=0.6, zorder=2.6))
    F.label(c, x0 - 0.22, 0.355, T('水位調整板\n天端 0.03', 'board\ncrest 0.03'), ha='center', va='bottom', fontsize=6.8)
    F.label(c, x0 + 0.22, 0.355, T('流出量調整板 φ0.05\n天端 0.20(sep だけ)', 'flow-control plate φ0.05\ncrest 0.20 (sep only)'),
            ha='center', va='bottom', fontsize=6.8)
    F.note(c, x0, -0.06, r'$Q = \min(Q_\mathrm{board},\ Q_\mathrm{hole} + Q_\mathrm{plate})$', ha='center',
           va='center', color=F.TEXT, fontsize=7.5)
    names = [T('水位調整板(型 0)\n(base・tw・wq・b_back ほか)', 'water-level board (type 0)\n(base, tw, wq, b_back, ...)'),
             T('三角の切欠き 60°(型 2)\n(open の種類 1)', 'V-notch 60° (type 2)\n(open class 1)'),
             T('円の穴(型 2)\n(open の種類 2・b_drain)', 'circular hole (type 2)\n(open class 2, b_drain)'),
             T('長方形の穴(型 2)\n(sep の種類 1)', 'rectangular hole (type 2)\n(sep class 1)'),
             T('機能分離型(型 1。既定の種類 2)\n(sep の種類 2・steady・spill)',
               'separated type (type 1; default class 2)\n(sep class 2, steady, spill)')]
    for x0, nm in zip(xs, names):
        F.note(c, x0, -0.04 if x0 != xs[4] else -0.13, nm, ha='center', va='top', color=F.TEXT, fontsize=7.2)
    c.set_xlim(-0.3, 3.62)
    c.set_ylim(-0.2, 0.45)
    c.set_aspect('equal')
    c.axis('off')

    # ---------- (d)〜(f) 表現 B の区画(平面。1 マス 5 m)
    def plan(ax, pid, z, colors, outlets=None, hatch=None, free_e=False, rwcol=None):
        ny, nx = pid.shape
        d = 5.0
        for j in range(ny):
            for i in range(nx):
                p = int(round(pid[j, i]))
                if p > 0:
                    cc = colors[p]
                elif z is not None and z[j, i] < 0:
                    cc = F.WATER
                else:
                    cc = ROAD
                F.rect(ax, i * d, (ny - 1 - j) * d, d, d, cc, ec='white', lw=0.35, zorder=1)
                if hatch is not None and hatch[j, i] > 0.1:
                    F.rect(ax, i * d, (ny - 1 - j) * d, d, d, 'none', ec=F.TEXT2, lw=0.0, zorder=1.5,
                           hatch='////')
        if rwcol is not None:
            F.rect(ax, (rwcol - 1) * d + 2.0, 0, 1.0, ny * d, F.WATER_LINE, zorder=1.6, alpha=0.8)
        for j in range(ny):              # 畦畔(区画番号が違う 4 近傍の境)
            for i in range(nx):
                p = int(round(pid[j, i]))
                if i + 1 < nx:
                    q = int(round(pid[j, i + 1]))
                    if p != q and max(p, q) > 0:
                        ax.plot([(i + 1) * d] * 2, [(ny - 1 - j) * d, (ny - j) * d], color=F.WALL, lw=1.3, zorder=4)
                if j + 1 < ny:
                    q = int(round(pid[j + 1, i]))
                    if p != q and max(p, q) > 0:
                        ax.plot([i * d, (i + 1) * d], [(ny - 1 - j) * d] * 2, color=F.WALL, lw=1.3, zorder=4)
        if outlets is not None:
            vec = {1: (-1, 1), 2: (0, 1), 3: (1, 1), 4: (-1, 0), 5: (1, 0), 6: (-1, -1), 7: (0, -1), 8: (1, -1)}
            for j, i in zip(*np.nonzero(outlets)):
                vx, vy = vec[int(outlets[j, i])]
                x0, y0 = (i + 0.5) * d, (ny - 1 - j + 0.5) * d
                ax.annotate('', xy=(x0 + vx * d, y0 + vy * d), xytext=(x0, y0), zorder=6,
                            arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.6, mutation_scale=10))
        ax.plot([0, nx * d, nx * d, 0, 0], [0, 0, ny * d, ny * d, 0], color=F.WALL, lw=2.0, zorder=5)
        if free_e:
            ax.plot([nx * d, nx * d], [0, ny * d], color='white', lw=2.2, zorder=5.5)
            ax.plot([nx * d, nx * d], [0, ny * d], color=F.FLOW, lw=1.4, ls=(0, (3, 2)), zorder=5.6)
        ax.set_aspect('equal')
        ax.tick_params(labelsize=7)
        return nx * d, ny * d

    c1, c2 = tint(F.SERIES[0], 0.38), tint(F.SERIES[1], 0.38)
    d1 = fig.add_subplot(g3[0])
    pid = ras('b_drain_plot.txt')
    W, Hh = plan(d1, pid, ras('b_drain_z.txt'), {1: c1, 2: c2}, outlets=ras('b_drain_out.txt'), free_e=True)
    d1.set_title(T('(d) b_drain(16 × 32)', '(d) b_drain (16 × 32)'))
    F.label(d1, 40.0, 117.0, T('区画 1\n種類 1\n水位調整板', 'plot 1\nclass 1\nboard'), ha='center', va='center',
            fontsize=7)
    F.label(d1, 40.0, 47.0, T('区画 2\n種類 2\nφ0.05 +\n板 0.29', 'plot 2\nclass 2\nφ0.05 +\nboard 0.29'),
            ha='center', va='center', fontsize=7)
    F.dim(d1, (10.0, 152.0), (60.0, 152.0), '50 m', offset=(0, 0))
    F.dim(d1, (4.0, 95.0), (4.0, 155.0), '60 m', offset=(0, 0), rotation=90)
    F.note(d1, 82.0, 80.0, T('排水路\nz = −0.5 m\n(東の辺は\n自由流出)', 'drain\nz = −0.5 m\n(east edge:\nfree outflow)'),
           ha='left', va='center', color=F.TEXT, fontsize=7)
    F.note(d1, 82.0, 140.0, T('落水口 →\n(向き 5)', 'outlet →\n(direction 5)'), ha='left', va='center',
           color=F.TEXT, fontsize=7)
    F.note(d1, 82.0, 20.0, T('b_rw・b_rwc:\n破線の列を\n幅 1 m の河道\nのセルに', 'b_rw, b_rwc:\ndashed column\n= channel\ncells 1 m\nwide'),
           ha='left', va='center', color=F.TEXT, fontsize=7)
    d1.plot([62.5, 62.5], [0, Hh], color=F.WATER_LINE, lw=1.0, ls=(0, (2, 2)), zorder=4.5)
    d1.set_xlim(-2, W + 40)
    d1.set_ylim(-3, Hh + 3)
    d1.set_xlabel('x (m)', fontsize=7.5)
    d1.set_ylabel('y (m)', fontsize=7.5)

    d2 = fig.add_subplot(g3[1])
    pid = ras('b_tight_plot.txt')
    cols5 = {k: tint(F.SERIES[k - 1], 0.33) for k in range(1, 6)}
    W, Hh = plan(d2, pid, None, cols5, hatch=ras('b_tight_h0.txt'))
    d2.set_title(T('(e) b_tight(20 × 16。落水口なし)', '(e) b_tight (20 × 16; no outlet)'))
    for k, (x, y) in {1: (18, 30), 2: (40, 52), 3: (75, 50), 5: (62, 12)}.items():
        F.label(d2, x, y, T('区画 %d' % k, 'plot %d' % k), ha='center', va='center', fontsize=7)
    d2.annotate(T('水たまり D1・D2\n(市松の角で接する)', 'pools D1, D2\n(touch at a\ncheckerboard corner)'),
                xy=(70.0, 60.0), xytext=(103.0, 72.0), fontsize=7, color=F.TEXT, ha='left', va='center',
                arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.7))
    d2.annotate(T('区画 4 の 2 セル\n(区画 5 の中で対角)', 'two cells of plot 4\n(diagonal inside plot 5)'),
                xy=(72.0, 20.0), xytext=(103.0, 40.0), fontsize=7, color=F.TEXT, ha='left', va='center',
                arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.7))
    F.rect(d2, 2.0, -16.0, 5.0, 5.0, 'none', ec=F.TEXT2, lw=0.6, hatch='////')
    F.note(d2, 9.0, -13.5, T('初期の水深 0.2 m(ほかの区画は事前の湛水 0.05 m、\nD2 と道路は 0)。雨 20 mm/h を 1 h',
                            'initial depth 0.2 m (other plots: pre-ponding 0.05 m;\nD2 and roads: 0). Rain 20 mm/h for 1 h'),
           ha='left', va='center', color=F.TEXT, fontsize=7)
    d2.set_xlim(-2, W + 42)
    d2.set_ylim(-20, Hh + 3)
    d2.set_xlabel('x (m)', fontsize=7.5)

    d3 = fig.add_subplot(g3[2])
    pid = ras('b_back_plot.txt')
    W, Hh = plan(d3, pid, ras('b_back_z.txt'), {1: c1}, outlets=ras('b_back_out.txt'))
    d3.set_title(T('(f) b_back・b_ext(20 × 20。閉じた領域)', '(f) b_back, b_ext (20 × 20; closed)'))
    F.label(d3, 48.0, 62.0, T('区画 1(2500 m²)\n事前の湛水 0.05 m', 'plot 1 (2500 m²)\npre-ponding\n0.05 m'),
            ha='center', va='center', fontsize=7)
    F.label(d3, 52.5, 14.0, T('区画の外の水位 0.20 m(b_back)\n・0.40 m(b_ext。天端 0.30 m より上)',
                              'outside level 0.20 m (b_back),\n0.40 m (b_ext; above the crest 0.30 m)'),
            ha='center', va='center', fontsize=7)
    F.note(d3, 87.5, 92.0, T('排水路\nz = −0.5', 'drain\nz = −0.5'), ha='center', va='center', color=F.TEXT,
           fontsize=7)
    F.note(d3, 44.0, -9.0, T('b_over・b_sed・wq_b・wq_bkd も同じ地形\n(b_over・wq_b は落水口なし)',
                             'b_over, b_sed, wq_b, wq_bkd use the same ground\n(no outlet in b_over, wq_b)'),
           ha='center', va='top', color=F.TEXT, fontsize=6.8)
    d3.annotate('', xy=(8.5, 52.5), xytext=(-9.0, 52.5),
                arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.6, mutation_scale=10))
    F.note(d3, -1.0, 58.0, 'wq_bkd', ha='center', va='bottom', color=F.TEXT, fontsize=6.8)
    d3.set_xlim(-12, W + 3)
    d3.set_ylim(-22, Hh + 3)
    d3.set_xlabel('x (m)', fontsize=7.5)
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果の図
def series(ax, t, v, color, label, every=1, ms=3.6, marker='o'):
    ax.plot(t[::every], v[::every], ls='none', marker=marker, ms=ms, mfc=color, mec='white', mew=0.5,
            color=color, label=label, zorder=4)


def ref_line(ax, ref, scale=1000.0, ls='-', label=None, lw=0.9):
    ts = np.array(sorted(ref))
    ax.plot(ts / H, np.array([ref[t] for t in ts]) * scale, color=F.THEORY, lw=lw, ls=ls, label=label, zorder=3)


def rel_diff(rs, key, ref, base, hmin):
    t, e = [], []
    for r in rs:
        tt = r['time(s)']
        if tt not in ref or ref[tt] <= hmin:
            continue
        t.append(tt / H)
        e.append(max(abs(r[key] / 1000.0 - ref[tt]) / (ref[tt] - base), 1e-17))
    return np.array(t), np.array(e)


def result():
    fig, axs = F.figure(2, 3, 11.4, 7.6, gridspec_kw=dict(wspace=0.30, hspace=0.42))
    a, b, c = axs[0]
    d, e, f = axs[1]
    _, rw = check('weir')
    _, ro = check('open')
    _, rp = check('sep')
    _, rb = check('b_drain')
    R = {'w': rows('result'), 'o': rows('result_open'), 's': rows('result_sep'), 'b': rows('result_b_drain')}

    def find(refs, word):
        k = [x for x in refs if word in x]
        return refs[k[0]]
    dev = [  # (名前, 結果, 列, 比べる解, 参照解か)
        (T('水位調整板(A)', 'board weir (A)'), R['w'], 'h1(mm)', find(rw, 'exact'), False),
        (T('水位調整板(B, b_drain)', 'board weir (B, b_drain)'), R['b'], 'h1(mm)', find(rb, 'board weir'), False),
        (T('三角の切欠き 60°', 'V-notch 60°'), R['o'], 'h1(mm)', find(ro, 'V-notch vs exact'), False),
        (T('円の穴 φ0.05', 'circular hole φ0.05'), R['o'], 'h2(mm)', find(ro, 'circular'), True),
        (T('長方形の穴', 'rectangular hole'), R['s'], 'h1(mm)', find(rp, 'rectangular'), True),
        (T('機能分離型', 'separated type'), R['s'], 'h2(mm)', find(rp, 'separated'), True),
    ]
    # (a) 湛水深
    for k, (nm, rs, key, (_, ref, base, hmin), isref) in enumerate(dev):
        t = col(rs, 'time(s)') / H
        series(a, t, col(rs, key), F.SERIES[k], nm, every=6 if k != 1 else 6, ms=3.4)
        ref_line(a, ref, ls=(0, (4, 2)) if isref else '-')
    a.plot([], [], color=F.THEORY, lw=0.9, label=T('厳密解', 'exact solution'))
    a.plot([], [], color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('参照解(陽解法)', 'reference (explicit)'))
    a.set_xlim(0, 24)
    a.set_ylim(0, 260)
    a.set_xlabel(T('時間 (h)', 'time (h)'))
    a.set_ylabel(T('平均湛水深 (mm)', 'mean ponding depth (mm)'))
    a.set_title(T('(a) 1 区画の落水(湛水深 0.25 m から)', '(a) Drainage of one plot (from 0.25 m)'))
    a.legend(loc='upper right', fontsize=6.8, ncol=1)
    F.grid(a)

    # (b) 相対差
    allv = []
    short = (T('水位調整板 A', 'board A'), T('水位調整板 B', 'board B'), T('三角の切欠き', 'V-notch'),
             T('円の穴', 'circular hole'), T('長方形の穴', 'rect. hole'), T('機能分離型', 'separated'))
    for k, (nm, rs, key, (_, ref, base, hmin), isref) in enumerate(dev):
        t, ev = rel_diff(rs, key, ref, base, hmin)
        allv.append(ev.max())
        b.plot(t, ev, color=F.SERIES[k], lw=1.1, marker='o', ms=2.2, label=short[k])
    (_, refh, baseh, hminh) = find(rb, 'circular')
    t, ev = rel_diff(R['b'], 'h2(mm)', refh, baseh, hminh)
    b.plot(t, ev, color=F.SERIES[6], lw=1.1, marker='o', ms=2.2, label=T('円の穴 B(対 RK4)', 'hole B (vs RK4)'))
    for tol, txt in ((2e-3, T('許容 2e-3(厳密解・B)', 'tol 2e-3 (exact, B)')),
                     (1e-6, T('許容 1e-6(円・機能分離型)', 'tol 1e-6 (circle, separated)')),
                     (1e-7, T('許容 1e-7(長方形)', 'tol 1e-7 (rectangle)'))):
        b.axhline(tol, color=F.THEORY, lw=0.8, ls=(0, (4, 2)))
        right = tol != 1e-7             # 1e-7 の注は左端に(右は 1e-6 の注と機能分離型の線)
        F.note(b, 23.8 if right else 0.3, tol * 1.6, txt, ha='right' if right else 'left', va='bottom',
               color=F.TEXT, fontsize=6.8)
    b.set_yscale('log')
    b.set_ylim(1e-19, 1e-1)
    b.set_xlim(0, 24)
    b.set_xlabel(T('時間 (h)', 'time (h)'))
    b.set_ylabel(T('|モデル − 解| / (解 − 底)', '|model − solution| / (solution − base)'))
    b.set_title(T('(b) 厳密解・参照解との相対差', '(b) Relative difference from the solutions'))
    b.legend(loc='lower right', fontsize=6.3, ncol=1, bbox_to_anchor=(1.0, 0.0))
    F.grid(b)

    # (c) 一定の雨の平衡と越流
    rs = rows('result_steady')
    t = col(rs, 'time(s)') / H
    series(c, t, col(rs, 'h1(mm)'), F.SERIES[0], T('steady 種類 1(水位調整板)', 'steady class 1 (board)'), every=12)
    series(c, t, col(rs, 'h2(mm)'), F.SERIES[1], T('steady 種類 2(機能分離型)', 'steady class 2 (separated)'),
           every=12)
    rs2 = rows('result_spill')
    series(c, col(rs2, 'time(s)') / H, col(rs2, 'h2(mm)'), F.SERIES[2],
           T('spill 種類 2(80 mm/h を 6 h)', 'spill class 2 (80 mm/h for 6 h)'), every=3)
    r_in, perc = 20.0 / 3.6e6, 5.0 / 1000.0 / 86400.0
    k = (2.0 / 3.0) * 0.6 * math.sqrt(2 * C.G) * 0.30
    hstar = 0.03 + ((r_in - perc) * 3000.0 / k) ** (2.0 / 3.0)
    c.axhline(hstar * 1000, color=F.THEORY, lw=0.9, ls='-', label=r'$H^* = z + ((r - p)A/k)^{2/3}$')
    c.axhline(300.0, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('畦畔高 0.30 m', 'levee crest 0.30 m'))
    c.set_xlim(0, 48)
    c.set_ylim(0, 340)
    c.set_xlabel(T('時間 (h)', 'time (h)'))
    c.set_ylabel(T('平均湛水深 (mm)', 'mean ponding depth (mm)'))
    c.set_title(T('(c) 一定の雨 20 mm/h の平衡と満水の越流', '(c) Equilibrium under 20 mm/h and spill when full'))
    c.legend(loc='lower right', fontsize=6.8)
    F.grid(c)

    # (d) 双方向
    _, rt = check('tw_back')
    rs = rows('result_tw_back')
    series(d, col(rs, 'time(s)') / H, col(rs, 'h1(mm)'), F.SERIES[0],
           T('tw_back 湛水深(逆流で満ちる)', 'tw_back ponding (filled by backflow)'), every=1, ms=3.0)
    ref_line(d, find(rt, 'two-way')[1], ls=(0, (4, 2)), label=T('参照解(階段形の断面)', 'reference (stepped section)'))
    d.axhline(60.0, color=F.THEORY, lw=0.9, label=T('平衡 0.06 m', 'equilibrium 0.06 m'))
    rs = rows('result_tw_drain')
    t = col(rs, 'time(s)') / H
    series(d, t, col(rs, 'h1(mm)'), F.SERIES[1], T('tw_drain 通常の落水口', 'tw_drain normal outlets'), every=3)
    series(d, t, col(rs, 'h2(mm)'), F.SERIES[2], T('tw_drain 田んぼダム', 'tw_drain paddy dams'), every=3)
    d.set_xlim(0, 12)
    d.set_ylim(0, 450)
    d.set_xlabel(T('時間 (h)', 'time (h)'))
    d.set_ylabel(T('平均湛水深 (mm)', 'mean ponding depth (mm)'))
    d.set_title(T('(d) 双方向: 逆流の平衡と浸水が引いた後', '(d) Two-way: backflow and the recession'))
    d.legend(loc='upper right', fontsize=6.6)
    F.grid(d)

    # (e) 表現 B: 水位がそろう
    for k, (res, key, nm) in enumerate((('result_b_back', 'h1(mm)', T('b_back 区画(外 0.20 m)', 'b_back plot (outside 0.20 m)')),
                                        ('result_b_ext', 'h1(mm)', T('b_ext 区画(外 0.40 m)', 'b_ext plot (outside 0.40 m)')),
                                        ('result_b_chain', 'h1(mm)', T('b_chain 区画 A', 'b_chain plot A')),
                                        ('result_b_chain', 'h2(mm)', T('b_chain 区画 B', 'b_chain plot B')))):
        rs = rows(res)
        series(e, col(rs, 'time(s)') / H, col(rs, key), F.SERIES[k], nm, every=2 if 'ext' in res else 3, ms=3.2)
    for lv in (162.5, 312.5, 125.0):
        e.axhline(lv, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    e.plot([], [], color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('体積の保存から決まる水位', 'level from the volume balance'))
    F.note(e, 11.9, 166.0, '0.1625 m', ha='right', va='bottom', color=F.TEXT, fontsize=6.8)
    F.note(e, 11.9, 308.0, '0.3125 m', ha='right', va='top', color=F.TEXT, fontsize=6.8)
    F.note(e, 11.9, 128.0, '0.125 m', ha='right', va='bottom', color=F.TEXT, fontsize=6.8)
    e.set_xlim(0, 12)
    e.set_ylim(0, 480)
    e.set_xlabel(T('時間 (h)', 'time (h)'))
    e.set_ylabel(T('区画の平均水深 (mm)', 'mean plot depth (mm)'))
    e.set_title(T('(e) 表現 B: 逆流・畦畔を越える流入・田越し', '(e) Repr. B: backflow, inflow, chain'))
    e.legend(loc='upper right', fontsize=6.6)
    F.grid(e)

    # (f) 水質: タンクの濃度
    rs = rows('result_wq_a')
    t = col(rs, 'time(s)')
    series(f, t / H, col(rs, 'c1(mg/L)'), F.SERIES[0], T('wq_a(半減期 6 h)', 'wq_a (half-life 6 h)'), every=3)
    tt = np.linspace(0, t[-1], 200)
    f.plot(tt / H, 10.0 * 2.0 ** (-tt / 21600.0), color=F.THEORY, lw=0.9)
    rs = rows('result_wq_vs')
    t = col(rs, 'time(s)')
    vs = 0.05 / 86400.0
    for k, (key, h) in enumerate((('c1(mg/L)', 0.10), ('c2(mg/L)', 0.20))):
        series(f, t / H, col(rs, key), F.SERIES[1 + k],
               T('wq_vs 沈降 h = %.2f m' % h, 'wq_vs h = %.2f m' % h), every=12)
        f.plot(t / H, 10.0 * (1.0 - vs * C.DT / h) ** np.round(t / C.DT), color=F.THEORY, lw=0.9)
    rs = rows('result_wq_rain')
    t = col(rs, 'time(s)') / H
    series(f, t, col(rs, 'c1(mg/L)'), F.SERIES[3], T('wq_rain 種類 1', 'wq_rain class 1'),
           every=12)
    series(f, t, col(rs, 'c2(mg/L)'), F.SERIES[4], T('wq_rain 種類 2', 'wq_rain class 2'), every=12)
    f.axhline(2.0, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    f.plot([], [], color=F.THEORY, lw=0.9, label=T('厳密解', 'exact'))
    f.plot([], [], color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('雨の濃度 2 mg/L', 'rain 2 mg/L'))
    f.set_xlim(0, 48)
    f.set_ylim(0, 13.5)
    f.set_xlabel(T('時間 (h)', 'time (h)'))
    f.set_ylabel(T('タンクの濃度 (mg/L)', 'tank concentration (mg/L)'))
    f.set_title(T('(f) 水質: タンクのプールの濃度', '(f) Water quality: tank pool concentration'))
    f.legend(loc='upper right', fontsize=6.4)
    F.grid(f)
    F.save(fig, 'result.webp')


# ---------------------------------------------------------------- 判定の値の図
def derived():
    """検定が値を表示しない判定のいくつか(検定と同じ式で計算する)。"""
    out = {}
    rs = rows('result_steady')
    r_in, perc, a, hl = 20.0 / 3.6e6, 5.0 / 1000.0 / 86400.0, 3000.0, 0.30
    out['steady_h2'] = abs(rs[-1]['h2(mm)'] / 1000.0 - (hl - perc * C.DT))
    q2 = C.circle(0.6, 0.05, 0.0, hl + (r_in - perc) * C.DT)
    rate = rs[-1]['area2(m2)'] * ((r_in - perc) - q2 / a)
    dd = (rs[-1]['spill(m3)'] - rs[-2]['spill(m3)']) / (rs[-1]['time(s)'] - rs[-2]['time(s)'])
    out['steady_spill'] = abs(dd - rate) / rate
    rs = rows('result_spill')
    r_in = 80.0 / 3.6e6
    full = [r for r in rs if r['full2(-)'] == 1.0 and r['time(s)'] <= 21600.0]
    q2 = C.circle(0.6, 0.05, 0.0, hl + r_in * C.DT)
    rate = rs[0]['area2(m2)'] * (r_in - q2 / a)
    dd = (full[-1]['spill(m3)'] - full[-2]['spill(m3)']) / (full[-1]['time(s)'] - full[-2]['time(s)'])
    out['spill_spill'] = abs(dd - rate) / rate
    rs = rows('result_tw_fill')
    out['tw_fill_levee'] = abs(rs[-1]['levee_in(m3)'] - 1296.0) / 1296.0
    hv = C.read_bil(path('result_tw_fill', 'H0001.bil'), 10, 8)
    out['tw_fill_h'] = max(abs(x - 0.338) for x in hv)
    out['tw_fill_s'] = abs(C.log_s(path('result_tw_fill'))[-1] - 0.338)
    for res, tw in (('result_catch', False), ('result_catch_tw', True)):
        rs = rows(res)
        p = 20.0 / 3.6e6 * rs[-1]['time(s)']
        s = C.log_s(path(res))[-1]
        surf = s - (rs[-1]['store1(m3)'] + rs[-1]['store2(m3)']) / 8000.0
        hexp = 0.2 * p / (0.5 if tw else 1.0)
        hv = C.read_bil(path(res, 'H0001.bil'), 10, 8)
        tag = 'tw' if tw else '1'
        out['catch_surf_' + tag] = abs(surf - 0.2 * p)
        out['catch_s_' + tag] = abs(s - p)
        out['catch_h_' + tag] = max(abs(x - hexp) for x in hv)
    rs = rows('result_wq_vs')
    vs, t = 0.05 / 86400.0, rs[-1]['time(s)']
    mm = 0.0
    for cc, h in ((1, 0.10), (2, 0.20)):
        dc = abs(rs[-1]['c%d(mg/L)' % cc] - 10.0 * math.exp(-vs * t / h)) / (10.0 * math.exp(-vs * t / h))
        pred = vs * vs * t * C.DT / (2.0 * h * h)
        mm = max(mm, abs(dc - pred) / pred)
    out['wq_vs_cont'] = mm
    w = C.read_csv(path('result_wq_tw', 'wq.csv'))
    c0 = w[0]['mass_surface_g'] / ((1.0 - 0.6) * 0.15 * 8000.0)
    out['wq_tw'] = abs(rows('result_wq_tw')[-1]['c1(mg/L)'] - c0) / c0
    out['wq_rain_c1'] = max(abs(rows(res)[-1]['c1(mg/L)'] - 2.0) for res in ('result_wq_rain', 'result_catch_wq'))
    z0 = C.read_bil(path('result_sed_tw', 'Z0000.bil'), 10, 8)
    z1 = C.read_bil(path('result_sed_tw', 'Z0001.bil'), 10, 8)
    hs = C.read_bil(path('result_sed_tw', 'Hs0001.bil'), 10, 8)
    tot = sum(hs) * 100.0 + sum(z1[k] - z0[k] for k in range(80)) * 100.0 * 0.6
    out['sed_tw'] = abs(tot - 14.4) / 14.4
    rs = rows('result_b_chain')
    loss = 0.25 * 7 * 8 * 25.0 - rs[-1]['store1(m3)']
    out['b_chain_back'] = abs(rs[-1]['outflow(m3)'] - loss) / loss
    return out


def fmt_tol(t):
    return ('%.1e' % t).replace('.0e', 'e')


def draw_checks(ax, items, floor):
    rws = [(g, name, v, tol) for g, its in items for name, v, tol in its]
    n = len(rws)
    F.band(ax, floor / 3, 1.0, axis='x')
    ax.axvline(1.0, color=F.THEORY, lw=0.9)
    y = np.arange(n)[::-1]
    prev = None
    for yy, (g, name, v, tol) in zip(y, rws):
        r = v / tol
        if v == 0.0 or r < floor:
            ax.plot([floor], [yy], marker='o', ms=5.0, mfc='white', mec=F.SERIES[0], mew=1.2, ls='none', zorder=5)
            txt = T('0(完全一致)', '0 (exact)') if v == 0.0 else '%.1e / %s' % (v, fmt_tol(tol))
            F.note(ax, floor * 1.7, yy, txt, ha='left', va='center', color=F.TEXT, fontsize=6.6)
        else:
            ax.plot([floor / 3, r], [yy, yy], color=F.SERIES[0], lw=0.8, alpha=0.5)
            ax.plot([r], [yy], marker='o', ms=5.0, color=F.SERIES[0], mec='white', mew=0.8, ls='none', zorder=5)
            txt = '%.1e / %s' % (v, fmt_tol(tol))
            if r > 1e-4:
                F.label(ax, r / 1.7, yy, txt, ha='right', va='center', fontsize=6.6)
            else:
                F.note(ax, r * 1.7, yy, txt, ha='left', va='center', color=F.TEXT, fontsize=6.6)
        if g != prev:
            ax.axhline(yy + 0.5, color=F.GRID, lw=0.8)
            ax.text(1.03, yy + 0.35, g, transform=ax.get_yaxis_transform(), ha='left', va='top', fontsize=7.5,
                    color=F.TEXT)
            prev = g
    ax.set_yticks(y)
    ax.set_yticklabels([r[1] for r in rws], fontsize=7)
    ax.set_xscale('log')
    ax.set_xlim(floor / 3, 3)
    ax.set_ylim(-0.7, n - 0.3)
    ax.tick_params(axis='y', length=0)
    F.grid(ax, 'x')


def checks():
    dv = derived()
    ledger = max(value(nm, ['ledger closes']) for nm in CHECKS
                 if any('ledger closes' in s for s in check(nm)[0]))
    closure = max(value(nm, ['wq mass balance closes'], 0) for nm in CHECKS
                  if any('wq mass balance closes' in s for s in check(nm)[0]))
    fails = [s for nm in CHECKS for s in check(nm)[0] if s.startswith('FAIL')]
    left = [
        (T('装置則\n(A)', 'device\nlaws (A)'), [
            (T('水位調整板 − 厳密解', 'board weir − exact'), value('weir', ['weir vs exact']), 2e-3),
            (T('水位調整板 − 陽解法の参照解', 'board weir − explicit reference'), value('weir', ['Euler']), 1e-9),
            (T('三角の切欠き − 厳密解', 'V-notch − exact'), value('open', ['V-notch vs exact']), 2e-3),
            (T('三角の切欠き − 参照解', 'V-notch − reference'), value('open', ['V-notch vs explicit']), 1e-7),
            (T('円の穴 − 参照解(求積)', 'circular hole − reference (quadrature)'), value('open', ['circular']), 1e-6),
            (T('長方形の穴 − 参照解', 'rectangular hole − reference'), value('sep', ['rectangular']), 1e-7),
            (T('機能分離型 − 参照解', 'separated type − reference'), value('sep', ['separated type min']), 1e-6)]),
        (T('平衡・\n越流', 'equilib-\nrium,\nspill'), [
            (T('steady: 種類 1 − H*', 'steady: class 1 − H*'), value('steady', ['converges']), 5e-6),
            (T('steady: 種類 2 − (畦畔高 − 減水深)*', 'steady: class 2 − (crest − perc.)*'), dv['steady_h2'], 1e-12),
            (T('steady: 越流の速さ*', 'steady: spill rate*'), dv['steady_spill'], 1e-6),
            (T('spill: 越流の速さ*', 'spill: spill rate*'), dv['spill_spill'], 1e-6)]),
        (T('保存・\n侵食', 'conser-\nvation,\nerosion'), [
            (T('台帳の閉合(全構成の最大)', 'ledger closure (max of all)'), ledger, 1e-9),
            (T('mix: 閉じた領域の水 (m)', 'mix: water in the closed domain (m)'), value('mix', ['closed domain']), 1e-12),
            (T('wash: 地盤の下がり', 'wash: lowering of the ground'), value('wash', ['wash:']), 1e-6),
            (T('splash: 地盤の下がり', 'splash: lowering of the ground'), value('splash', ['splash:']), 1e-6)]),
        (T('双方向', 'two-way'), [
            (T('tw_back − 参照解', 'tw_back − reference'), value('tw_back', ['two-way backflow']), 1e-9),
            (T('tw_fill: 畦畔を越えた流入 1296 m³*', 'tw_fill: levee inflow 1296 m³*'), dv['tw_fill_levee'], 1e-9),
            (T('tw_fill: 地表の水深 0.338 m*', 'tw_fill: surface depth 0.338 m*'), dv['tw_fill_h'], 1e-6),
            (T('tw_fill: S = 一体の水の水深*', 'tw_fill: S = merged depth*'), dv['tw_fill_s'], 1e-12),
            (T('tw_flood: 水の収支 (m)', 'tw_flood: water balance (m)'), value('tw_flood', ['water balance']), 9e-10)]),
        (T('表現 B', 'repres-\nentation\nB'), [
            (T('b_drain: 水位調整板 − 厳密解', 'b_drain: board weir − exact'), value('b_drain', ['board weir']), 2e-3),
            (T('b_drain: 円の穴 − RK4', 'b_drain: circular hole − RK4'), value('b_drain', ['RK4']), 2e-3),
            (T('b_rw: 水位調整板 − 厳密解', 'b_rw: board weir − exact'), value('b_rw', ['board weir']), 2e-3),
            (T('b_tight: 水深の変化 − 雨 (m)', 'b_tight: depth change − rain (m)'), value('b_tight', ['every cell']), 1e-6),
            (T('b_over: 閉じた領域の水 (m)', 'b_over: water in the closed domain (m)'), value('b_over', ['closed domain']),
             1e-12),
            (T('b_back: 水位の差 (m)', 'b_back: level difference (m)'), value('b_back', ['same level']), 2e-3),
            (T('b_ext: 水位の差 (m)', 'b_ext: level difference (m)'), value('b_ext', ['same level']), 2e-3),
            (T('b_bank: 区画の水深 − 0.05 m', 'b_bank: plot depth − 0.05 m'), value('b_bank', ['plot depth']), 1e-6),
            (T('b_chain: 行き来 / A の減り*', 'b_chain: back and forth / loss of A*'), dv['b_chain_back'], 1e-3),
            (T('b_rwc: 水量 − 1500 m³ (m³)', 'b_rwc: volume − 1500 m³ (m³)'), value('b_rwc', ['water volume']), 1.5e-2)]),
    ]
    right = [
        (T('水質', 'water\nquality'), [
            (T('wq_a: 濃度 − ', 'wq_a: conc. − ') + r'$10\cdot 2^{-t/6\,\mathrm{h}}$', value('wq_a', ['2^(-t/6 h)']), 1e-9),
            (T('wq_rain: 48 h の種類 1 − 2 mg/L*', 'wq_rain: class 1 at 48 h − 2 mg/L*'), dv['wq_rain_c1'], 2e-3),
            (T('wq_tw: タンク − 地表の濃度*', 'wq_tw: tank − surface conc.*'), dv['wq_tw'], 1e-6),
            (T('wq_vs: 種類 1 − 離散式', 'wq_vs: class 1 − discrete'), value('wq_vs', ['class 1 (h']), 1e-10),
            (T('wq_vs: 種類 2 − 離散式', 'wq_vs: class 2 − discrete'), value('wq_vs', ['class 2 (h']), 1e-10),
            (T('wq_vs: 連続の解との差の予測*', 'wq_vs: predicted gap to continuous*'), dv['wq_vs_cont'], 1e-2),
            (T('wq.csv の収支(全構成の最大)', 'wq.csv balance (max of all)'), closure, 1e-6)]),
        (T('土砂', 'sedi-\nment'), [
            (T('sed_tw: 固相の保存*', 'sed_tw: solid volume*'), dv['sed_tw'], 1e-6),
            (T('b_sed: 区画の河床の変化の合計 (m)', 'b_sed: net bed change of the plot (m)'), value('b_sed', ['plot 1'], 1),
             1e-6 * value('b_sed', ['plot 1'], 0) + 1e-9)]),
        (T('二相\n分配', 'two-\nphase\npartition'), [
            (T('wq_kd: 田面に落とした物質', 'wq_kd: deposited particulate'), value('wq_kd', ['deposited on the field surface']), 1e-4),
            (T('wq_kd: 濃度の比 − 1/(1 + Kd ρs Cs)', 'wq_kd: conc. ratio − 1/(1 + Kd ρs Cs)'),
             value('wq_kd', ['tank concentration with']), 1e-3),
            (T('wq_bkd: 減水深の濃度 − c_d', 'wq_bkd: percolated conc. − c_d'), value('wq_bkd', ['only the dissolved'], 0),
             1e-3),
            (T('wq_bkd: 比 − 1/(1 + Kd ρs Cs)', 'wq_bkd: ratio − 1/(1 + Kd ρs Cs)'),
             value('wq_bkd', ['only the dissolved'], 1), 1e-3)]),
        (T('集水\n面積率', 'catch-\nment\nfraction'), [
            (T('catch: 湛水深・rain・catch', 'catch: depth, rain, catch'), value('catch', ['class mean']), 1e-9),
            (T('catch: 地表の水 (m)*', 'catch: surface water (m)*'), max(dv['catch_surf_1'], dv['catch_surf_tw']), 1e-12),
            (T('catch: S − 雨 (m)*', 'catch: S − rain (m)*'), max(dv['catch_s_1'], dv['catch_s_tw']), 1e-12),
            (T('catch: 地表の水深 H (m。単精度)*', 'catch: surface depth H (m; single)*'),
             max(dv['catch_h_1'], dv['catch_h_tw']), 1e-7),
            (T('catch_sp: 湛水深・濃度・rain・catch', 'catch_sp: depth, conc., rain, catch'),
             value('catch_sp', ['class mean']), 1e-9),
            (T('catch_sp: セルのタンクの水深(単精度)', 'catch_sp: tank depth per cell (single)'),
             value('catch_sp', ['tank depth of every']), 2e-7)]),
    ]
    floor = 1e-8
    fig, (al, ar) = F.figure(1, 2, 11.0, 8.6, gridspec_kw=dict(wspace=1.05, top=0.94, bottom=0.08))
    draw_checks(al, left, floor)
    draw_checks(ar, right, floor)
    for axx in (al, ar):
        axx.set_xlabel(T('判定の値 / 許容(対数。数字は「値 / 許容」)', 'check value / tolerance (log). Labels: value / tolerance'))
    fig.text(0.5, 0.005, T('灰色の帯が合格の範囲(値 / 許容 < 1)。* は検定が表示しない値で、検定と同じ式で計算した。'
                           '値 / 許容が 1e-8 未満は左端に置く',
                           'grey band: pass (value / tolerance < 1). *: values the check does not print, computed with '
                           'the same formula. Ratios below 1e-8 sit at the left edge'),
             ha='center', va='bottom', fontsize=8, color=F.TEXT)
    head = T('すべて許容の内', 'all pass') if not fails else T('不合格あり', 'FAILURES')
    fig.suptitle(T('Check_paddy.py の判定の値(%s。複数の構成の項目は最大を示す。'
                   '一致の判定と停止の確認は図にない)' % head,
                   'Check values of Check_paddy.py (%s; items over several configurations show the '
                   'maximum; identity and stop checks are not shown)' % head), fontsize=9.5, y=0.995)
    F.save(fig, 'result_checks.webp')


if __name__ == '__main__':
    setup()
    result()
    checks()
