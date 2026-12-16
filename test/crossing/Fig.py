#!/usr/bin/env python3
"""test/crossing の図を描く。

  python3 Fig.py       # figs/ に日本語版を描く
  python3 Fig.py en    # en/figs/ に英語版を描く

- figs/setup.webp       : 配置図。(a) 領域全体の平面(bank の河道・堤防の仮想壁面・初期水深・カルバート)。
                         (b) 交差点のまわりの拡大(セルの番号・呑口と吐口のセル群・代表セル)。(c)〜(f) 川 Y の中心の
                         列 i = 21 の縦断(4 ケースの仕切りの違い)。make_crossing.py の定数と data_crossing/・
                         p_<case>.txt から描く
- figs/result.webp      : dem の結果(bank も同じ)。(a) 代表セルの水位と Y の両側の平均水位、2 槽の常微分方程式。
                         (b) 台帳の目標流量と、同じ行の代表セルの水位から求めた本間公式・均衡上限(判定 2)。
                         (c) 判定 2 の残差と許容の幅。(d) 台帳の閉合(判定 4)と終わりの釣り合い(判定 5)
- figs/result_leak.webp : 川 X の水深の変化(判定 1・1')。(a) 分布 H ごとの X の水深の最大の変化(4 ケース)。
                         (b)〜(d) 60 分の水深の初期からの変化(dem・bank、touch、nowall)

結果の図は ./Run.sh の後に描く(result_<case>/ と、Run.sh が make_crossing.py で書く data_crossing/・p_<case>.txt を読む)。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_crossing as M  # noqa: E402  格子・川の配置・初期水深の定数
import Check_crossing as C  # noqa: E402  判定の関数(流量則・台帳と分布 H の読み込み)
from matplotlib.colors import ListedColormap, LinearSegmentedColormap  # noqa: E402


def namelist(path):
    """p_<case>.txt の「名前 = 値」を辞書にする(注釈を除く。配列の要素は名前に添字を含める)。"""
    vals = {}
    for line in open(os.path.join(HERE, path), encoding='utf-8'):
        line = line.split('!')[0].strip()
        m = re.match(r"(\w+(?:\([^)]*\))?)\s*=\s*(.+)$", line)
        if m:
            vals[m.group(1).replace(' ', '')] = m.group(2).strip().strip("'")
    return vals


def cell(v):
    return tuple(int(x) for x in v.split(','))


P = namelist('p_bank.txt')
DATA = os.path.join(HERE, P['dir_data'])
NX, NY, DX = M.NX, M.NY, M.DX
CIN = [cell(P['culv_in_cell(:,%d,1)' % k]) for k in (1, 2, 3)]
COUT = [cell(P['culv_out_cell(:,%d,1)' % k]) for k in (1, 2, 3)]
B = float(P['culv_width(1)'])
D = float(P['culv_height(1)'])
ZIN = float(P['culv_zin(1)'])
BANK0 = float(P['bank0'])
DT = float(P['dt'])
CELL = DX * DX
A_IN, A_OUT = len(CIN) * CELL, len(COUT) * CELL
A_H = A_IN * A_OUT / (A_IN + A_OUT)
AREA_Y = len(M.YUP) * len(M.YCOLS) * CELL
ETA_EQ = (M.HUP + M.HDN) / 2.0
V_EQ = (M.HUP - ETA_EQ) * AREA_Y
G = 9.8
CASES = M.CASES
ICEN = M.YCOLS[1]                 # Y の中心の列(縦断の位置)

# 平面の色(初期水深の濃淡は 1 つの色相の明暗)
KCODE = {'l': 0, 'g': 1, 'x': 2, 'u': 3, 'd': 4}
KCOL = [F.GROUND, F.HIGH, '#86b6ef', '#3f8ae2', '#cfe2f8']
KMAP = ListedColormap(KCOL)
# 水深の変化の色(2 つの色相と灰色の中点): 減ると橙、増えると青
DIV = LinearSegmentedColormap.from_list('div', [F.SERIES[1], '#f2f2f2', F.SERIES[0]])


def kinds(case):
    return np.array([[KCODE[M.kind(i, j, case)] for i in range(1, NX + 1)] for j in range(1, NY + 1)])


def zfile(case):
    return np.loadtxt(os.path.join(DATA, 'z_%s.txt' % case))


def rwfile(case):
    if case == 'dem':
        return np.zeros((NY, NX))
    return np.loadtxt(os.path.join(DATA, 'rw_%s.txt' % case))


def hinit(case):
    return np.loadtxt(os.path.join(DATA, 'hinit_%s.txt' % ('touch' if case == 'touch' else 'dem')))


def xm(i):
    """セル i(1 始まり)の中心の x (m)"""
    return (i - 0.5) * DX


def ym(j):
    """セル j(1 始まり。j = 1 が北の行)の中心の y (m)"""
    return (NY - j + 0.5) * DX


def levee_edges(rw):
    """堤防の仮想壁面が立つ辺(河道のセルと河道でないセルの間。対角の辺は描かない)を (i, j, 向き) で返す"""
    out = []
    for j in range(1, NY + 1):
        for i in range(1, NX + 1):
            if i < NX and rw[j - 1, i - 1] != rw[j - 1, i]:
                out.append((i, j, 'E'))
            if j < NY and rw[j - 1, i - 1] != rw[j, i - 1]:
                out.append((i, j, 'S'))
    return out


# ---------------------------------------------------------------- 図 1 配置図
def plan_full(ax):
    ax.imshow(kinds('bank'), cmap=KMAP, vmin=-0.5, vmax=4.5, extent=(0, NX * DX, 0, NY * DX),
              origin='upper', interpolation='nearest')
    for (i, j, d) in levee_edges(rwfile('bank')):
        if d == 'E':
            ax.plot([i * DX, i * DX], [(NY - j) * DX, (NY - j + 1) * DX], color=F.WALL, lw=0.9, zorder=4)
        else:
            ax.plot([(i - 1) * DX, i * DX], [(NY - j) * DX] * 2, color=F.WALL, lw=0.9, zorder=4)
    ax.plot([0, NX * DX, NX * DX, 0, 0], [0, 0, NY * DX, NY * DX, 0], color=F.WALL, lw=2.0, zorder=5)
    # カルバート(途中のセルを通らないジャンプ)
    ax.annotate('', xy=(xm(COUT[0][0]), ym(COUT[0][1])), xytext=(xm(CIN[0][0]), ym(CIN[0][1])),
                arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.4, ls='--', shrinkA=0, shrinkB=0,
                                mutation_scale=10, connectionstyle='arc3,rad=-0.9'), zorder=7)
    # 拡大の範囲
    i1, i2, j1, j2 = ZOOM
    F.rect(ax, (i1 - 1) * DX, (NY - j2) * DX, (i2 - i1 + 1) * DX, (j2 - j1 + 1) * DX, 'none', ec=F.TEXT, lw=0.8,
           zorder=6, ls=(0, (3, 2)))
    F.note(ax, i2 * DX + 4, (NY - j1 + 1) * DX - 2, T('(b) の範囲', 'area of (b)'), va='top', color=F.TEXT)
    F.label(ax, 95, ym(21), T('川 X  水深 2 m', 'river X  depth 2 m'), ha='center', va='center')
    F.label(ax, xm(21) + 22, ym(6), T('川 Y の上流側\n水深 3 m', 'river Y, upstream\nreach  depth 3 m'),
            ha='left', va='center')
    F.label(ax, xm(21) + 22, ym(36), T('川 Y の下流側\n水深 0.5 m', 'river Y, downstream\nreach  depth 0.5 m'),
            ha='left', va='center')
    F.note(ax, 10, NY * DX - 12, T('四周は壁\n(外へ出ない)', 'walls on all four\nsides (closed)'), va='top', color=F.TEXT)
    F.dim(ax, (0, -16), (NX * DX, -16), T('410 m(41 セル、Δx = 10 m)', '410 m (41 cells, Δx = 10 m)'))
    F.dim(ax, (-16, 0), (-16, NY * DX), '410 m', rotation=90)
    ax.set_xlim(-30, NX * DX + 6)
    ax.set_ylim(-30, NY * DX + 6)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.set_title(T('(a) 平面(bank。dem は陸の地盤 10 m で堤防なし)', '(a) Plan (bank; dem: land at 10 m, no levee)'))


ZOOM = (13, 29, 13, 29)       # 拡大の範囲 i1, i2, j1, j2


def plan_zoom(ax):
    i1, i2, j1, j2 = ZOOM
    ax.imshow(kinds('bank'), cmap=KMAP, vmin=-0.5, vmax=4.5, extent=(0.5, NX + 0.5, NY + 0.5, 0.5),
              origin='upper', interpolation='nearest')
    for x in np.arange(i1 - 0.5, i2 + 1.0):
        ax.plot([x, x], [j1 - 0.5, j2 + 0.5], color='white', lw=0.4, zorder=3)
    for y in np.arange(j1 - 0.5, j2 + 1.0):
        ax.plot([i1 - 0.5, i2 + 0.5], [y, y], color='white', lw=0.4, zorder=3)
    for (i, j, d) in levee_edges(rwfile('bank')):
        if d == 'E':
            ax.plot([i + 0.5, i + 0.5], [j - 0.5, j + 0.5], color=F.WALL, lw=2.0, zorder=4)
        else:
            ax.plot([i - 0.5, i + 0.5], [j + 0.5, j + 0.5], color=F.WALL, lw=2.0, zorder=4)
    # 呑口・吐口のセル群と代表セル
    for cells, name, dy in ((CIN, T('A: 呑口のセル群', 'A: inlet cells'), -0.62),
                            (COUT, T('B: 吐口のセル群', 'B: outlet cells'), 0.62)):
        ii = [c[0] for c in cells]
        jj = cells[0][1]
        F.rect(ax, min(ii) - 0.5, jj - 0.5, len(ii), 1.0, 'none', ec=F.FLOW, lw=1.8, zorder=6)
        F.probe(ax, cells[0][0], cells[0][1])
        F.label(ax, max(ii) + 0.8, jj, name + ' (%d..%d, %d)' % (min(ii), max(ii), jj), ha='left', va='center')
    ax.annotate('', xy=(COUT[0][0] - 0.25, COUT[0][1] - 0.3), xytext=(CIN[0][0] - 0.25, CIN[0][1] + 0.3),
                arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.5, ls='--', shrinkA=0, shrinkB=0,
                                mutation_scale=11, connectionstyle='arc3,rad=0.55'), zorder=7)
    F.label(ax, CIN[0][0] - 4.2, (CIN[0][1] + COUT[0][1]) / 2 - 0.1,
            T('カルバート\nB = %g m, D = %g m\n(ジャンプ)' % (B, D), 'culvert\nB = %g m, D = %g m\n(jump)' % (B, D)),
            ha='center', va='center')
    F.note(ax, i1 + 0.0, M.GAP[0], T('仕切り j = %d' % M.GAP[0], 'separator j = %d' % M.GAP[0]), va='center',
           color=F.TEXT)
    F.note(ax, i1 + 0.0, M.GAP[1], T('仕切り j = %d' % M.GAP[1], 'separator j = %d' % M.GAP[1]), va='center',
           color=F.TEXT)
    F.label(ax, i2 - 0.2, M.XROWS[1], T('川 X', 'river X'), ha='right', va='center')
    ax.set_xlim(i1 - 0.5, i2 + 0.5)
    ax.set_ylim(j2 + 0.5, j1 - 0.5)
    ax.set_aspect('equal')
    ax.set_xticks(range(i1 + 1, i2 + 1, 2))
    ax.set_yticks(range(j1 + 1, j2 + 1, 2))
    ax.set_xlabel(T('列 i(西 → 東)', 'column i (west → east)'))
    ax.set_ylabel(T('行 j(北 → 南)', 'row j (north → south)'))
    ax.set_title(T('(b) 交差点のまわり(セルの番号)', '(b) Around the crossing (cell numbers)'))


SEC = (13, 29)                 # 縦断の行の範囲


def section(ax, case, title):
    j1, j2 = SEC
    jj = np.arange(j1, j2 + 1)
    z = zfile(case)[jj - 1, ICEN - 1]
    h = hinit(case)[jj - 1, ICEN - 1]
    rw = rwfile(case)[jj - 1, ICEN - 1]
    zmin = -1.7
    F.section(ax, jj, z, z + h, zmin=zmin)
    top = 6.9
    if case == 'dem':
        F.label(ax, (M.GAP[0] + M.GAP[1]) / 2, top - 0.3, T('仕切りの地盤 %g m ↑' % zfile('dem')[M.GAP[0] - 1, ICEN - 1],
                                                            'separator ground %g m ↑' % zfile('dem')[M.GAP[0] - 1, ICEN - 1]),
                ha='center', va='top')
    if case in ('bank', 'touch'):
        for k in range(len(jj) - 1):
            if rw[k] != rw[k + 1]:
                xe = jj[k] + 0.5
                ax.plot([xe, xe], [max(z[k], z[k + 1]), max(z[k], z[k + 1]) + BANK0], color=F.WALL, lw=2.2,
                        zorder=6)
        F.note(ax, M.GAP[1] + 0.75, max(z) + BANK0 - 0.1, T('堤防の仮想壁面\n天端 %g m' % (1.0 + BANK0),
                                                         'levee wall\ncrest %g m' % (1.0 + BANK0)),
               ha='left', va='top', color=F.TEXT)
    # カルバート(交差点の下を通る。途中のセルを通らない)
    jin, jout = CIN[0][1], COUT[0][1]
    ax.annotate('', xy=(jout, -0.25), xytext=(jin, -0.25),
                arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.3, ls='--', shrinkA=0, shrinkB=0,
                                mutation_scale=9, connectionstyle='arc3,rad=0.35'), zorder=7)
    F.note(ax, (jin + jout) / 2, -1.45, T('カルバート', 'culvert'), ha='center', va='bottom', color=F.TEXT)
    F.probe(ax, jin, z[jin - j1] + h[jin - j1])
    F.probe(ax, jout, z[jout - j1] + h[jout - j1])
    if case == 'touch':
        F.label(ax, M.GAP[0] + 0.5, 3.6, T('壁なし → 混ざる', 'no wall → mixes'), ha='center', va='bottom')
    if case == 'nowall':
        F.label(ax, (M.GAP[0] + M.GAP[1]) / 2, 3.6, T('仕切り 1 m < 水位 → 越える', 'separator 1 m < level → overtops'),
                ha='center', va='bottom')
    ax.set_xlim(j1 - 0.5, j2 + 0.5)
    ax.set_ylim(zmin, top)
    ax.set_xticks(range(j1 + 1, j2 + 1, 2))
    ax.set_xlabel(T('行 j(北 → 南)', 'row j (north → south)'))
    ax.set_title(title, fontsize=9)


def fig_setup():
    fig = F.plt.figure(figsize=(11.0, 9.0))
    gs = fig.add_gridspec(3, 4, height_ratios=[1.75, 0.30, 1.0], hspace=0.30, wspace=0.12)
    a = fig.add_subplot(gs[0, 0:2])
    b = fig.add_subplot(gs[0, 2:4])
    lg = fig.add_subplot(gs[1, :])
    lg.axis('off')
    plan_full(a)
    plan_zoom(b)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    hand = [Patch(fc=KCOL[0], label=T('陸(地盤 1 m。dem は 10 m)', 'land (ground 1 m; dem: 10 m)')),
            Patch(fc=KCOL[1], label=T('仕切りの行の Y の列(河道でない)', 'Y columns in a separator row (not channel)')),
            Patch(fc=KCOL[2], label=T('川 X(初期水深 2 m)', 'river X (initial depth 2 m)')),
            Patch(fc=KCOL[3], label=T('川 Y の上流側(3 m)', 'river Y, upstream reach (3 m)')),
            Patch(fc=KCOL[4], label=T('川 Y の下流側(0.5 m)', 'river Y, downstream reach (0.5 m)')),
            Line2D([], [], color=F.WALL, lw=2.0, label=T('堤防の仮想壁面(bank)', 'virtual levee wall (bank)')),
            Line2D([], [], color=F.FLOW, lw=1.4, ls='--', label=T('カルバート(呑口 → 吐口)', 'culvert (inlet → outlet)')),
            Line2D([], [], marker='o', ms=5, color=F.TEXT, mec='white', ls='none',
                   label=T('代表セル(流量を決める水位)', 'representative cell (level that sets Q)'))]
    lg.legend(handles=hand, loc='upper center', bbox_to_anchor=(0.5, 1.12), ncol=4, fontsize=8, frameon=False)
    lg.text(0.0, -0.18, T('(c)〜(f) 縦断: 川 Y の中心の列 i = %d(初期の水面)' % ICEN,
                          '(c)–(f) Longitudinal sections along the centre column of river Y, i = %d '
                          '(initial water surface)' % ICEN), transform=lg.transAxes, fontsize=9, color=F.TEXT,
            va='bottom')
    titles = {'dem': T('(c) dem\n地形で仕切る', '(c) dem\nterrain separates'),
              'bank': T('(d) bank\n堤防の仮想壁面で仕切る', '(d) bank\nlevee walls separate'),
              'touch': T('(e) touch(悪い例)\nY が X に接する', '(e) touch (bad)\nY touches X'),
              'nowall': T('(f) nowall(悪い例)\n堤防なし', '(f) nowall (bad)\nno levee')}
    first = None
    for k, case in enumerate(CASES):
        ax = fig.add_subplot(gs[2, k], sharey=first)
        first = first or ax
        section(ax, case, titles[case])
        if k == 0:
            ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
        else:
            ax.tick_params(labelleft=False)
    return F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果の読み込み
def ledger(case):
    return np.array(C.read_ledger(os.path.join(HERE, 'result_' + case, 'structures', 'culvert0001.csv')))


def htimes(case):
    """分布 H の番号と時刻 (s)(FILENUMBER.csv。9998・9999 を除く)"""
    out = []
    for line in open(os.path.join(HERE, 'result_' + case, 'FILENUMBER.csv')):
        if line.startswith('#'):
            continue
        tok = [t.strip() for t in line.split(',')]
        if len(tok) >= 3 and tok[0].isdigit() and int(tok[0]) < 9998:
            out.append((int(tok[0]), float(tok[2])))
    return out


def hmap(case, k):
    return np.array(C.read_h(os.path.join(HERE, 'result_' + case, 'H%04d.txt' % k)))


def honma(eh, el):
    """本間公式(自由 0.35・潜り 0.91。断面高に届かない)"""
    h1 = eh - ZIN
    if h1 <= 0.0:
        return 0.0
    h2 = max(el - ZIN, 0.0)
    if h2 < h1 * 2.0 / 3.0:
        return 0.35 * B * math.sqrt(2.0 * G) * h1 * math.sqrt(h1)
    return 0.91 * B * math.sqrt(2.0 * G) * h2 * math.sqrt(h1 - h2)


def ode(tend, dt=0.5):
    """2 槽の常微分方程式(Y の両側を平らな池とし、本間公式で移す。均衡上限なし)。30 s ごとの時刻と V"""
    def q(v):
        eu, ed = M.HUP - v / AREA_Y, M.HDN + v / AREA_Y
        return honma(eu, ed) if eu > ed else 0.0
    ts, vs = [0.0], [0.0]
    v, t = 0.0, 0.0
    while t < tend - 1e-9:
        k1 = q(v)
        k2 = q(v + 0.5 * dt * k1)
        k3 = q(v + 0.5 * dt * k2)
        k4 = q(v + dt * k3)
        v = min(v + dt * (k1 + 2 * k2 + 2 * k3 + k4) / 6.0, V_EQ)
        t += dt
        if abs(t / 30.0 - round(t / 30.0)) < 1e-9:
            ts.append(t)
            vs.append(v)
    return np.array(ts), np.array(vs)


def law_parts(led):
    """各行の本間公式・均衡上限・判定 2 の残差と許容(Check_crossing.py と同じ量)"""
    qh, qc, res, allow = [], [], [], []
    for r in led[1:]:
        qt, ei, eo = r[4], r[5], r[6]
        eh, el = max(ei, eo), min(ei, eo)
        qh.append(honma(eh, el))
        qc.append(0.5 * C.AH * (eh - el) / C.DT)
        di, do = C.half_ulp(ei), C.half_ulp(eo)
        cand = [C.qsigned(ei + a, eo + b) for a in (-di, 0.0, di) for b in (-do, 0.0, do)]
        dq = C.half_ulp(qt)
        law = C.qsigned(ei, eo)
        lo, hi = min(cand) - dq - 1.0e-12, max(cand) + dq + 1.0e-12
        res.append(qt - law)
        allow.append(hi - law if qt >= law else law - lo)
    return np.array(qh), np.array(qc), np.array(res), np.array(allow)


# ---------------------------------------------------------------- 図 2 dem の結果
def fig_result():
    case = 'dem'
    led = ledger(case)
    t = led[:, 1]
    fig, ax = F.figure(2, 2, width=11.0, height=7.6)
    fig.subplots_adjust(hspace=0.36, wspace=0.2)
    a, b, c, d = ax[0, 0], ax[0, 1], ax[1, 0], ax[1, 1]

    # (a) 水位
    ht = htimes(case)
    tt = np.array([s for _, s in ht]) / 60.0
    up = np.array([C.vol(hmap(case, k), M.YUP) / AREA_Y for k, _ in ht])
    dn = np.array([C.vol(hmap(case, k), M.YDN) / AREA_Y for k, _ in ht])
    to, vo = ode(t[-1] * 60.0)
    a.plot(to / 60.0, M.HUP - vo / AREA_Y, color=F.THEORY, lw=1.0, label=T('2 槽の常微分方程式(参考)',
                                                                          'two-tank ODE (reference)'))
    a.plot(to / 60.0, M.HDN + vo / AREA_Y, color=F.THEORY, lw=1.0)
    a.axhline(ETA_EQ, color=F.THEORY, lw=0.8, ls=(0, (2, 2)), label=T('釣り合い (3 + 0.5)/2 = 1.75 m',
                                                                      'equilibrium (3 + 0.5)/2 = 1.75 m'))
    a.plot(t[1:], led[1:, 5], color=F.SERIES[0], lw=0.9, label=T('代表セル (21, 18) の水位 ref_in',
                                                                 'representative cell (21, 18): ref_in'))
    a.plot(t[1:], led[1:, 6], color=F.SERIES[1], lw=0.9, label=T('代表セル (21, 24) の水位 ref_out',
                                                                 'representative cell (21, 24): ref_out'))
    a.plot(tt, up, 'o', color=F.SERIES[0], ms=5, mec='white', mew=0.7,
           label=T('Y 上流側の平均水位(分布 H)', 'mean level, upstream reach (H)'))
    a.plot(tt, dn, 's', color=F.SERIES[1], ms=5, mec='white', mew=0.7,
           label=T('Y 下流側の平均水位(分布 H)', 'mean level, downstream reach (H)'))
    a.set_xlim(0, 60)
    a.set_ylim(0.4, 3.1)
    a.set_xlabel(T('時刻 (分)', 'time (min)'))
    a.set_ylabel(T('水位 (m)', 'water level (m)'))
    a.legend(loc='upper right', ncol=1)
    F.grid(a)
    a.set_title(T('(a) Y の両側の水位(dem。bank も同じ)', '(a) Levels on both sides of river Y (dem; bank identical)'))

    # (b) 目標流量と流量則
    qh, qc, res, allow = law_parts(led)
    qt = led[1:, 4]
    b.plot(t[1:], qh, color=F.THEORY, lw=1.0, label=T('本間公式(ref_in・ref_out から)', 'Honma (from ref_in, ref_out)'))
    b.plot(t[1:], qc, color=F.THEORY, lw=1.0, ls=(0, (3, 2)),
           label=T(r'均衡上限 $0.5\,A_h\,|\Delta\eta|/\Delta t$', r'equalisation cap $0.5\,A_h\,|\Delta\eta|/\Delta t$'))
    pos = qt > 0
    b.plot(t[1:][pos], qt[pos], 'o', color=F.SERIES[0], ms=3.5, ls='none',
           label=T('台帳の目標流量 Qtarget(+: 呑口 → 吐口)', 'ledger Qtarget (+: inlet → outlet)'))
    b.plot(t[1:][~pos], -qt[~pos], 'o', mfc='white', mec=F.SERIES[0], ms=3.5, mew=0.9, ls='none',
           label=T('同じく、逆向き(−Qtarget)', 'same, reverse flow (−Qtarget)'))
    b.set_yscale('log')
    b.set_ylim(1e-5, 2e3)
    b.set_xlim(0, 60)
    ncap = int(np.sum(qc < qh))
    tsw = t[1:][np.argmax(qc < qh)]
    b.axvline(tsw - 0.25, color=F.TEXT2, lw=0.7, ls=(0, (1, 2)))
    F.note(b, tsw - 0.8, 2e-5, T('← 本間公式\n   %d 行' % (len(qt) - ncap), '← Honma\n   %d lines' % (len(qt) - ncap)),
           ha='right', va='bottom')
    F.note(b, tsw + 0.6, 2e-5, T('均衡上限 →\n%d 行' % ncap, 'cap →\n%d lines' % ncap), ha='left', va='bottom')
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel(T('流量の大きさ (m³/s)', 'discharge magnitude (m³/s)'))
    b.legend(loc='upper right', ncol=1)
    F.grid(b)
    b.set_title(T('(b) 台帳の目標流量と流量則(判定 2)', '(b) Ledger target discharge and the law (criterion 2)'))

    # (c) 判定 2 の残差
    rel = np.abs(res) / np.maximum(np.abs(qt), 1e-30)
    arel = allow / np.maximum(np.abs(qt), 1e-30)
    floor = 1e-10
    c.fill_between(t[1:], floor, arel, step='mid', color=F.BAND, lw=0, label=T('許容(台帳の印字の桁)',
                                                                                'tolerance (printed digits)'))
    c.plot(t[1:], np.maximum(rel, floor), 'o', color=F.SERIES[0], ms=3.2, ls='none',
           label=T('|Qtarget − 流量則| ÷ |Qtarget|', '|Qtarget − law| / |Qtarget|'))
    worst = int(np.argmax(np.abs(res) / allow))
    F.note(c, 1.0, 0.25, T('%d 行のうち許容の外: %d 行\n残差 ÷ 許容の最大 %.2f(%.1f 分)'
                           % (len(qt), int(np.sum(np.abs(res) > allow)), abs(res[worst]) / allow[worst], t[1:][worst]),
                           'lines outside the tolerance: %d of %d\nlargest residual / tolerance %.2f (%.1f min)'
                           % (int(np.sum(np.abs(res) > allow)), len(qt), abs(res[worst]) / allow[worst], t[1:][worst])),
           va='top')
    c.set_yscale('log')
    c.set_ylim(floor, 3.0)
    c.set_xlim(0, 60)
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    c.set_ylabel(T('相対の差', 'relative difference'))
    c.legend(loc='lower right')
    F.grid(c)
    c.set_title(T('(c) 判定 2 の残差(各行)', '(c) Residual of criterion 2 (each line)'))

    # (d) 台帳の閉合
    vled = {round(r[1] * 60.0): r[3] for r in led}
    tk, dup, ddn = [], [], []
    for k, s in ht:
        if round(s) not in vled:
            continue
        h = hmap(case, k)
        v = vled[round(s)]
        tk.append(s / 60.0)
        dup.append(M.HUP * AREA_Y - C.vol(h, M.YUP) - v)
        ddn.append(C.vol(h, M.YDN) - M.HDN * AREA_Y - v)
    F.band(d, -0.5, 0.5, label=T('許容 ±0.5 m³', 'tolerance ±0.5 m³'))
    d.axhline(0.0, color=F.THEORY, lw=0.8)
    d.plot(tk, dup, 'o-', color=F.SERIES[0], lw=0.9, ms=5, mec='white', mew=0.7,
           label=T('上流側: 初期 − H の水量 − V', 'upstream: initial − volume from H − V'))
    d.plot(tk, ddn, 's-', color=F.SERIES[1], lw=0.9, ms=5, mec='white', mew=0.7,
           label=T('下流側: H の水量 − 初期 − V', 'downstream: volume from H − initial − V'))
    last = led[-1]
    F.note(d, 1.5, -0.67, T('判定 5(60 分): V = %.2f m³(%.0f ± 1 m³)\n|ref_in − ref_out| = %.3f mm(< 5 mm)'
                            % (last[3], V_EQ, abs(last[5] - last[6]) * 1e3),
                            'criterion 5 (60 min): V = %.2f m³ (%.0f ± 1 m³)\n|ref_in − ref_out| = %.3f mm (< 5 mm)'
                            % (last[3], V_EQ, abs(last[5] - last[6]) * 1e3)), va='bottom')
    d.set_xlim(0, 60)
    d.set_ylim(-0.7, 0.7)
    d.set_xlabel(T('時刻 (分)', 'time (min)'))
    d.set_ylabel(T('水量の差 (m³)', 'volume difference (m³)'))
    d.legend(loc='upper right')
    F.grid(d)
    d.set_title(T('(d) 台帳の閉合(判定 4)', '(d) Closure of the ledger (criterion 4)'))
    return F.save(fig, 'result.webp')


# ---------------------------------------------------------------- 図 3 川 X の水深の変化
def fig_leak():
    fig = F.plt.figure(figsize=(11.0, 3.5))
    gs = fig.add_gridspec(1, 4, width_ratios=[1.3, 1.0, 1.0, 1.0], wspace=0.13)
    fig.subplots_adjust(left=0.07, right=0.92, bottom=0.14, top=0.9)
    a = fig.add_subplot(gs[0, 0])
    names = {'dem': 'dem', 'bank': 'bank', 'touch': T('touch(悪い例)', 'touch (bad)'),
             'nowall': T('nowall(悪い例)', 'nowall (bad)')}
    marks = {'dem': 'o', 'bank': 's', 'touch': '^', 'nowall': 'D'}
    F.band(a, 0.1, 1.0, label=T("判定 1' の合格域 (> 0.1 m)", "pass region of 1' (> 0.1 m)"))
    for k, case in enumerate(CASES):
        ht = htimes(case)
        dev = []
        for n, _ in ht:
            h = hmap(case, n)
            dev.append(max(abs(h[j - 1][i - 1] - M.HX) for j in M.XROWS for i in range(1, NX + 1)))
        a.plot([s / 60.0 for _, s in ht], dev, marker=marks[case], color=F.SERIES[k], lw=0.9, ms=4.5,
               ls='-' if case != 'bank' else (0, (3, 2)), mec='white', mew=0.6, label=names[case])
    F.note(a, 30, 0.2, T('dem・bank: 7 枚とも 0.0000 m\n(判定 1: ≤ 0.00005 m)', 'dem, bank: 0.0000 m in all 7\n'
                                                                            '(criterion 1: ≤ 0.00005 m)'),
           ha='center', va='bottom')
    a.set_xlim(-2, 62)
    a.set_ylim(-0.03, 1.0)
    a.set_xlabel(T('時刻 (分)', 'time (min)'))
    a.set_ylabel(T('X の水深の最大の変化 max|h − 2| (m)', 'largest change of X depth max|h − 2| (m)'))
    a.legend(loc='center right', bbox_to_anchor=(1.0, 0.56), frameon=True, facecolor='white', edgecolor='none',
             framealpha=1.0)
    F.grid(a)
    a.set_title(T('(a) 川 X の水深の変化(分布 H ごと)', '(a) Change of river X depth (each H)'))

    h0 = {case: hmap(case, 0) for case in CASES}
    kend = htimes('dem')[-1][0]
    panels = (('dem', T('(b) dem・bank(60 分)', '(b) dem, bank (60 min)')),
              ('touch', T('(c) touch(60 分)', '(c) touch (60 min)')),
              ('nowall', T('(d) nowall(60 分)', '(d) nowall (60 min)')))
    cm = DIV.copy()
    cm.set_bad(F.GROUND)
    for k, (case, title) in enumerate(panels):
        ax = fig.add_subplot(gs[0, k + 1])
        h = hmap(case, kend)
        dh = np.ma.masked_where((h <= 0.0) & (h0[case] <= 0.0), h - h0[case])
        im = ax.imshow(dh, cmap=cm, vmin=-1.5, vmax=1.5, extent=(0, NX * DX, 0, NY * DX), origin='upper',
                       interpolation='nearest')
        y0 = (NY - M.XROWS[-1]) * DX
        F.rect(ax, 0, y0, NX * DX, len(M.XROWS) * DX, 'none', ec=F.TEXT, lw=0.6, ls=(0, (2, 2)), zorder=4)
        xd = np.array([[h[j - 1][i - 1] - M.HX for i in range(1, NX + 1)] for j in M.XROWS])
        if np.abs(xd).max() < 5e-5:
            txt = T('X: 0.0000 m(変化なし)', 'X: 0.0000 m (unchanged)')
        else:
            txt = T('X: %+.2f 〜 %+.2f m' % (xd.min(), xd.max()), 'X: %+.2f to %+.2f m' % (xd.min(), xd.max()))
        F.label(ax, 6, y0 + len(M.XROWS) * DX + 6, txt, ha='left', va='bottom')
        ax.plot([0, NX * DX, NX * DX, 0, 0], [0, 0, NY * DX, NY * DX, 0], color=F.WALL, lw=1.4)
        ax.set_aspect('equal')
        ax.set_xticks([0, 200, 400])
        ax.set_yticks([0, 200, 400])
        if k > 0:
            ax.tick_params(labelleft=False)
        ax.set_xlabel('x (m)')
        ax.set_title(title)
    cax = ax.inset_axes([1.06, 0.0, 0.06, 1.0])
    cb = fig.colorbar(im, cax=cax)
    cb.set_label(T('水深の初期からの変化 (m)', 'change of depth from the start (m)'))
    cb.outline.set_visible(False)
    return F.save(fig, 'result_leak.webp')


if __name__ == '__main__':
    fig_setup()
    fig_result()
    fig_leak()
