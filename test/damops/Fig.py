#!/usr/bin/env python3
"""test/damops の図を描く。

  python3 Fig.py       # figs/ に日本語版を描く
  python3 Fig.py en    # en/figs/ に英語版を描く

- figs/setup.webp  : 配置図。(a) 平面(孤立した 1 セルの捕捉帯 5 つ、放流を受ける閉じた池、放流先のセル、湖から引く
                    放流工)。(b) 共通の HV と水位の目安(サーチャージ・但し書きの開始・初期水位・制限水位)。
                    (c) 捕捉帯へ入れる流入。(d) 与えた放流量の時系列(ダム 3・放流工 5)。(e) 与えた貯水位の時系列
                    (ダム 4)。param.txt と data_damops/ から描く
- figs/damops.webp : 結果。(a)〜(e) ダム・放流工ごとに、流量(上段)・貯水位(中段)・判定の差(下段。許容 1.5e-4 の幅)。
                    (f) 閉じた系の体積(Log.txt の S × 有効面積と、初期貯水量 + ソースの累計体積)と、その差(許容 1e-9 m)

結果の図は ./Run.sh の後に描く(result/ を読む)。判定の量は Check_damops.py rules と同じ定義で計算する。
"""
import os
import re
import sys

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

RES = os.path.join(HERE, 'result')
TOL = 1.5e-4          # Check_damops.py の TOLQ・TOLH(f13.4 の印字 ±5e-5 に余裕)
TOLS = 1.0e-9         # Check_damops.py の S の許容 (m)
FLOOR_PLOT = 1.0e-8   # 差 0 を対数の軸に描く位置
OUTSIDE = '#efefef'   # 領域外(マスク 0)


def namelist(path):
    """param.txt の「名前 = 値」を辞書にする(注釈を除く。配列の要素は名前に添字を含める)。"""
    vals = {}
    for line in open(os.path.join(HERE, path), encoding='utf-8'):
        line = line.split('!')[0].strip()
        m = re.match(r"(\w+(?:\([^)]*\))?)\s*=\s*(.+)$", line)
        if m:
            vals[m.group(1).replace(' ', '')] = m.group(2).strip().strip("'")
    return vals


P = namelist('param.txt')
DATA = os.path.join(HERE, P['dir_data'])
NX, NY = int(P['nx']), int(P['ny'])
DX, DY = float(P['dx']), float(P['dy'])
DT = float(P['dt'])
TT = float(P['tt'])
MASK = np.loadtxt(os.path.join(DATA, P['fn_mask']))
AREA = MASK.sum() * DX * DY


def cell(v):
    return tuple(int(x) for x in v.split(','))


def pts(prefix, n):
    """prefix(:,m,n) = 時刻(分), 値 の折れ線(m = 1, 2, …)"""
    out, m = [], 1
    while '%s(:,%d,%d)' % (prefix, m, n) in P:
        a, b = [float(x) for x in P['%s(:,%d,%d)' % (prefix, m, n)].split(',')]
        out.append((a, b))
        m += 1
    return out


def fget(key, default=None):
    return float(P[key]) if key in P else default


SRC = {k: pts('src_val', k) for k in range(1, 6) if 'src_cell(:,1,%d)' % k in P}
SRC_CELL = {k: cell(P['src_cell(:,1,%d)' % k]) for k in SRC}
DAM = {}
for n in range(1, 8):
    d = dict(mode=int(P['f_dam_mode(%d)' % n]), lake=int(P.get('dam_lake(%d)' % n, 0)),
             out=cell(P['dam_out_cell(:,1,%d)' % n]), q0=fget('dam_q0(%d)' % n), rate=fget('dam_rate(%d)' % n),
             qon=fget('dam_qon(%d)' % n), qmax=fget('dam_qmax(%d)' % n), hlim=fget('dam_hlim(%d)' % n),
             hinit=fget('dam_h_init(%d)' % n), qser=pts('dam_qout_val', n), fnh=P.get('fn_dam_h_val(%d)' % n))
    if 'dam_in_cell(:,1,%d)' % n in P:
        d['inn'] = cell(P['dam_in_cell(:,1,%d)' % n])
        d['src'] = SRC[[k for k, c in SRC_CELL.items() if c == d['inn']][0]]
    DAM[n] = d
HV = pts('dam_hv', 1)                      # 全ダム共通
HMIN, HSUR = HV[0][0], HV[-1][0]
HTAD = HMIN + 0.9 * (HSUR - HMIN)          # 但し書きの開始の既定(最低 + 0.9 ×(サーチャージ − 最低))
H4 = [tuple(r) for r in np.loadtxt(os.path.join(DATA, DAM[4]['fnh']))]


def sec(series):
    return [(60.0 * t, v) for t, v in series]


def interp(series, t):
    """m_boundary の interp_series と同じ規約(線形。範囲外は端の値。同じ時刻の点が重なると、その時刻からは
    後ろの点で補間する)。series の時刻と t は同じ単位"""
    if t <= series[0][0]:
        return series[0][1]
    if t > series[-1][0]:
        return series[-1][1]
    for k in range(1, len(series)):
        if t < series[k][0]:
            (t0, q0), (t1, q1) = series[k - 1], series[k]
            return q0 + (t - t0) / (t1 - t0) * (q1 - q0)
    return series[-1][1]


def v_of_h(h):
    return interp(HV, h)


def rule(n, qin):
    """ダム n の運転則の目標放流量(床・スピルの前)"""
    d = DAM[n]
    if d['mode'] == 1:
        return d['q0']
    if d['qon'] is None:
        return d['rate'] * qin
    if qin <= d['qon']:
        return d['qon']
    return min(d['qon'] + d['rate'] * (qin - d['qon']), d['qmax'])


def read_csv(n):
    rows = []
    for line in open(os.path.join(RES, 'dams', 'dam%04d.csv' % n)):
        if line.startswith('#'):
            continue
        v = [float(x) for x in line.split(',')]
        rows.append(dict(t=v[1] * 60.0, H=v[2], V=v[3], Qin=v[4], Qout=v[5], Qsp=v[6]))
    return rows


# ---------------------------------------------------------------- 図 1 配置図
LABEL = {1: T('1 ダム: モード 1(一定量 + 床 103 m)', '1 dam: mode 1 (constant + floor 103 m)'),
         2: T('2 ダム: モード 2(一定率一定量 + 床 103 m)', '2 dam: mode 2 (Qon, rate, Qmax + floor)'),
         3: T('3 ダム: モード 4(放流量の時系列)', '3 dam: mode 4 (release series)'),
         4: T('4 ダム: モード 5(貯水位の時系列)', '4 dam: mode 5 (level series)'),
         5: T('5 放流工: 湖 3 から引く、モード 4', '5 release work from lake 3: mode 4'),
         6: T('6 ダム: モード 2(一定率)', '6 dam: mode 2 (rate only)'),
         7: T('7 放流工: 湖 6 から引く、モード 2\n   (一定率一定量 + 床 100.5 m)',
              '7 release work from lake 6: mode 2\n   (Qon, rate, Qmax + floor 100.5 m)')}


def plan(a):
    """(a) 平面(セルの番号。j = 1 が北の行)"""
    i1 = int(np.nonzero(MASK.max(axis=0) > 0)[0][1]) + 1     # 池の西端の列(捕捉帯の列の次の有効な列)
    F.rect(a, 0.5, 0.5, NX, NY, OUTSIDE, zorder=0)
    F.rect(a, i1 - 0.5, 0.5, NX - i1 + 1, NY, F.WATER, zorder=1)
    F.cellgrid(a, i1 - 0.5, NX + 0.5, 0.5, NY + 0.5, color='white', lw=0.4)
    a.plot([i1 - 0.5, NX + 0.5, NX + 0.5, i1 - 0.5, i1 - 0.5], [0.5, 0.5, NY + 0.5, NY + 0.5, 0.5], color=F.WALL,
           lw=2.0, zorder=5)
    for (i, j) in SRC_CELL.values():
        F.rect(a, i - 0.5, j - 0.5, 1, 1, F.WATER, ec=F.WALL, lw=1.4, zorder=4)
        a.annotate('', xy=(i, j - 0.5), xytext=(i, j - 1.15),
                   arrowprops=dict(arrowstyle='-|>', color=F.TEXT, lw=0.9, mutation_scale=7), zorder=7)
    for n, d in DAM.items():
        o = d['out']
        if d['lake']:
            src = DAM[d['lake']]['inn']
            a.annotate('', xy=(o[0], o[1] + 0.5), xytext=(src[0] + 0.3, src[1] + 0.5),
                       arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.2, ls='--', shrinkA=0, shrinkB=0,
                                       mutation_scale=9, connectionstyle='arc3,rad=0.12'), zorder=6)
        else:
            src = d['inn']
            F.arrow(a, (src[0] + 0.5, src[1]), (o[0] - 0.5, o[1]), color=F.FLOW, lw=1.4)
        F.rect(a, o[0] - 0.5, o[1] - 0.5, 1, 1, 'white', ec=F.FLOW, lw=1.4, zorder=6)
        F.label(a, o[0], o[1] - 0.02, '%d' % n, ha='center', va='center', fontsize=7.5, bbox=None)
    for n in range(1, 8):
        j = DAM[n]['out'][1]
        if DAM[n]['lake']:
            y = j + 0.62
        elif any(DAM[m]['lake'] and DAM[m]['out'][1] == j for m in DAM):
            y = j - 0.55
        else:
            y = j - 0.05
        F.label(a, 14.9, y, LABEL[n], ha='left', va='center', fontsize=7.5)
    a.set_xlim(0.5, NX + 0.5)
    a.set_ylim(NY + 0.5, 0.5)
    a.set_aspect('equal')
    a.set_xticks(range(2, NX + 1, 2))
    a.set_yticks(range(2, NY + 1, 2))
    a.set_xlabel(T('列 i(Δx = %g m)' % DX, 'column i (Δx = %g m)' % DX))
    a.set_ylabel(T('行 j', 'row j'))
    a.set_title(T('(a) 平面(%d × %d セル)' % (NX, NY), '(a) Plan (%d × %d cells)' % (NX, NY)))
    hs = [Patch(fc=F.WATER, ec=F.WALL, lw=1.2, label=T('捕捉帯(孤立した 1 セル)', 'capture zone (isolated cell)')),
          Line2D([], [], color=F.TEXT, marker=r'$\downarrow$', ms=8, ls='none',
                 label=T('内部ソースの流入', 'inflow by an internal source')),
          Patch(fc='white', ec=F.FLOW, lw=1.4, label=T('放流先(番号 = ダム・放流工)', 'release cell (number = dam)')),
          Line2D([], [], color=F.FLOW, lw=1.4, label=T('ダムの放流', 'dam release')),
          Line2D([], [], color=F.FLOW, lw=1.2, ls='--', label=T('湖から引く放流工', 'release work from a lake')),
          Patch(fc=F.WATER, ec='none', label=T('池(放流を受ける。平坦)', 'pond (receives releases; flat)')),
          Line2D([], [], color=F.WALL, lw=2.0, label=T('池の壁(系外へ出ない)', 'walls (nothing leaves)')),
          Patch(fc=OUTSIDE, ec='none', label=T('領域外(マスク 0)', 'outside (mask 0)'))]
    a.legend(handles=hs, loc='upper center', bbox_to_anchor=(0.5, -0.14), ncol=4, fontsize=7.5, handlelength=1.6,
             columnspacing=1.2)


def hv_panel(b):
    """(b) HV と水位の目安"""
    b.axhspan(100.5, 105.5, color=F.WINDOW, lw=0, zorder=0)
    F.note(b, 6.45, 105.35, T('このケースの水位の範囲', 'levels in this case'), ha='right', va='top')
    b.plot([v / 1e4 for _, v in HV], [h for h, _ in HV], color=F.THEORY, lw=1.2, marker='o', ms=3.5)
    b.axhline(HSUR, color=F.TEXT2, lw=0.8, ls=(0, (1, 2)))
    F.note(b, 0.15, HSUR + 0.12, T('サーチャージ %g m' % HSUR, 'surcharge %g m' % HSUR), va='bottom')
    b.axhline(HTAD, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    F.note(b, 0.15, HTAD - 0.15, T('但し書きの開始 %.1f m(既定)' % HTAD, 'emergency release\nfrom %.1f m (default)' % HTAD),
           va='top')
    marks = [(DAM[1]['hinit'], 0.0, T('ダム 1・2: 初期 = 床 103 m', 'dams 1, 2: initial = floor 103 m'), 'o'),
             (H4[0][1], 0.0, T('ダム 3・4: 初期 104 m', 'dams 3, 4: initial 104 m'), 'o'),
             (DAM[6]['hinit'], 0.3, T('ダム 6: 初期 101 m', 'dam 6: initial 101 m'), 'o'),
             (DAM[7]['hlim'], -0.15, T('放流工 7: 床 100.5 m', 'release work 7: floor 100.5 m'), 'v')]
    for h, dy, txt, mk in marks:
        v = v_of_h(h) / 1e4
        b.plot([v], [h], marker=mk, ms=5, color=F.SERIES[0], mec='white', mew=0.7, ls='none', zorder=5)
        F.label(b, v + 0.25, h + dy, txt, ha='left', va='center', fontsize=7.5)
    b.set_xlim(0, 6.6)
    b.set_ylim(99.5, 112.9)
    b.set_xlabel(T('貯水量 V (10⁴ m³)', 'storage V (10⁴ m³)'))
    b.set_ylabel(T('貯水位 H (m)', 'level H (m)'))
    F.grid(b)
    b.set_title(T('(b) 共通の HV と水位の目安', '(b) Common HV and key levels'))


def fig_setup():
    fig = F.plt.figure(figsize=(11.0, 8.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.6, 1.0], hspace=0.5, wspace=0.3)
    plan(fig.add_subplot(gs[0, 0:2]))
    hv_panel(fig.add_subplot(gs[0, 2]))

    tt = np.linspace(0, TT / 60.0, 661)
    c = fig.add_subplot(gs[1, 0])
    c.plot(tt, [interp(DAM[1]['src'], x) for x in tt], color=F.SERIES[0], lw=1.2,
           label=T('ダム 1・2・3・6(三角形)', 'dams 1, 2, 3, 6 (triangle)'))
    c.plot(tt, [interp(DAM[4]['src'], x) for x in tt], color=F.SERIES[1], lw=1.2, label=T('ダム 4(一定)', 'dam 4 (constant)'))
    c.set_ylim(0, 2.0)
    c.set_ylabel(T('流量 (m³/s)', 'discharge (m³/s)'))
    c.legend(loc='upper right')
    c.set_title(T('(c) 捕捉帯へ入れる流入', '(c) Inflow into the capture zones'))
    d = fig.add_subplot(gs[1, 1])
    d.plot(tt, [interp(DAM[3]['qser'], x) for x in tt], color=F.SERIES[0], lw=1.2,
           label=T('ダム 3 の放流量', 'release of dam 3'))
    d.plot(tt, [interp(DAM[5]['qser'], x) for x in tt], color=F.SERIES[1], lw=1.2,
           label=T('放流工 5 の取水量', 'intake of release work 5'))
    F.note(d, 31, 0.63, T('30 分の段(同じ時刻の点を重ねる)', 'step at 30 min (repeated time point)'), va='bottom')
    F.note(d, 200, 0.12, T('200 分の段', 'step at 200 min'), va='bottom', ha='center')
    d.set_ylim(-0.03, 0.85)
    d.set_ylabel(T('流量 (m³/s)', 'discharge (m³/s)'))
    d.legend(loc='upper right')
    d.set_title(T('(d) 与えた放流量の時系列(モード 4)', '(d) Given release series (mode 4)'))
    e = fig.add_subplot(gs[1, 2])
    e.plot(tt, [interp(H4, x) for x in tt], color=F.SERIES[0], lw=1.2)
    e.plot([p[0] for p in H4], [p[1] for p in H4], 'o', color=F.SERIES[0], ms=3.5)
    F.note(e, 5, 105.47, T('%s の点(ダム 4)' % DAM[4]['fnh'], 'points of %s (dam 4)' % DAM[4]['fnh']), va='top')
    e.set_ylim(103.8, 105.7)
    e.set_ylabel(T('貯水位 (m)', 'level (m)'))
    e.set_title(T('(e) 与えた貯水位の時系列(モード 5)', '(e) Given level series (mode 5)'))
    for ax in (c, d, e):
        ax.set_xlim(0, TT / 60.0)
        ax.set_xlabel(T('時刻 (分)', 'time (min)'))
        F.grid(ax)
    return F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 図 2 結果
def residuals():
    """Check_damops.py rules と同じ定義の、行ごとの差(床の行は [min(使える流入, 式), 式] からのはみ出し)"""
    dams = {n: read_csv(n) for n in range(1, 8)}
    out = {}
    for n in (1, 2, 3, 4, 6):
        src = sec(DAM[n]['src'])
        out[('in', n)] = [abs(r['Qin'] - interp(src, r['t'] - DT)) for r in dams[n][1:]]

    def floor_rule(n, rows, qin_rows=None, avail=None):
        hf = DAM[n]['hlim']
        res = []
        for k, r in enumerate(rows[1:]):
            qin = (qin_rows or rows)[k + 1]['Qin']
            q = rule(n, qin)
            if r['H'] > hf + TOL:
                res.append(abs(r['Qout'] - q))
            else:
                lo = min(avail[k + 1] if avail else qin, q)
                res.append(max(lo - r['Qout'], r['Qout'] - q, 0.0))
        return res
    out[('rule', 1)] = floor_rule(1, dams[1])
    out[('rule', 2)] = floor_rule(2, dams[2])
    out[('ser', 3)] = [abs(r['Qout'] - interp(sec(DAM[3]['qser']), r['t'])) for r in dams[3][1:]]
    out[('ser', 5)] = [abs(r['Qout'] - interp(sec(DAM[5]['qser']), r['t'])) for r in dams[5][1:]]
    h4 = sec(H4)
    out[('lev', 4)] = [abs(r['H'] - interp(h4, r['t'])) for r in dams[4][1:]]
    out[('q4', 4)] = [abs(r['Qout'] - max(r['Qin'] - (v_of_h(interp(h4, r['t'])) - v_of_h(interp(h4, r['t'] - DT))) / DT,
                                          0.0)) for r in dams[4][1:]]
    out[('rate', 6)] = [abs(r['Qout'] - DAM[6]['rate'] * r['Qin']) for r in dams[6][1:]]
    avail = [a['Qin'] - a['Qout'] for a in dams[6]]
    out[('rule', 7)] = floor_rule(7, dams[7], qin_rows=dams[6], avail=avail)
    return dams, out


def group(fig, spec, merge=False):
    """流量・貯水位・差の 3 段(merge なら上の 2 段を 1 つにする)"""
    sub = spec.subgridspec(3, 1, height_ratios=(1.6, 0.85, 0.85), hspace=0.1)
    axs = [fig.add_subplot(sub[0:2] if merge else sub[0])]
    for k in ((2,) if merge else (1, 2)):
        axs.append(fig.add_subplot(sub[k], sharex=axs[0]))
    for ax in axs[:-1]:
        ax.tick_params(labelbottom=False)
    for ax in axs:
        ax.set_xlim(0, TT / 60.0)
        F.grid(ax)
    axs[-1].set_xlabel(T('時刻 (分)', 'time (min)'))
    return axs


def resid_panel(ax, t, series):
    F.band(ax, FLOOR_PLOT * 0.1, TOL)
    for vals, color in series:
        ax.plot(t, np.maximum(vals, FLOOR_PLOT), 'o', ms=1.6, color=color, ls='none')
    ax.set_yscale('log')
    ax.set_ylim(FLOOR_PLOT * 0.5, 2e-3)
    ax.set_yticks([1e-8, 1e-6, 1e-4])
    ax.set_yticklabels([r'$\leq 10^{-8}$', r'$10^{-6}$', r'$10^{-4}$'])
    ax.minorticks_off()
    ax.set_ylabel(T('差', 'diff.'))
    worst = max(max(v) for v, _ in series)
    F.note(ax, TT / 60.0 - 4, 9e-4, T('最大 %.1e(許容 1.5e-4)' % worst, 'max %.1e (tolerance 1.5e-4)' % worst),
           ha='right', va='top', color=F.TEXT)


def level_panel(ax, t, h, floor=None, floor_label=None, given=None):
    if given is not None:
        ax.plot(t, given, color=F.THEORY, lw=1.0, ls=(0, (3, 2)), label=T('与えた水位', 'given level'), zorder=4)
    ax.plot(t, h, color=F.WALL, lw=1.1, label=T('貯水位', 'level'))
    if floor is not None:
        ax.axhline(floor, color=F.THEORY, lw=0.8, ls=(0, (1, 2)))
        F.note(ax, TT / 60.0 - 4, floor, floor_label, ha='right', va='bottom', color=F.TEXT)
    ax.set_ylabel(T('貯水位 (m)', 'level (m)'))


def fig_result():
    dams, res = residuals()
    fig = F.plt.figure(figsize=(11.0, 10.6))
    outer = fig.add_gridspec(2, 3, hspace=0.22, wspace=0.34, bottom=0.1, top=0.97)
    tm = lambda n: np.array([r['t'] / 60.0 for r in dams[n]])          # noqa: E731
    col = lambda n, key: np.array([r[key] for r in dams[n]])            # noqa: E731
    LIN, LOUT = T('流入', 'inflow'), T('放流', 'release')

    # (a) ダム 1
    q, h, r = group(fig, outer[0, 0])
    t = tm(1)
    q.plot(t, col(1, 'Qin'), color=F.SERIES[0], lw=1.0, label=LIN)
    q.plot(t, col(1, 'Qout'), color=F.SERIES[1], lw=1.2, label=LOUT)
    q.axhline(DAM[1]['q0'], color=F.THEORY, lw=0.8, ls=(0, (3, 2)), label=T('式 q0 = 0.8', 'rule q0 = 0.8'))
    F.note(q, 200, 0.72, T('0.8 を放流 25〜237 分', 'release 0.8: 25–237 min'), ha='center', va='top', color=F.TEXT)
    q.set_ylim(0, 2.0)
    q.set_ylabel(T('流量 (m³/s)', 'discharge (m³/s)'))
    q.legend(loc='upper right')
    q.set_title(T('(a) ダム 1: 一定量 0.8 + 床 103 m', '(a) Dam 1: constant 0.8 + floor 103 m'))
    level_panel(h, t, col(1, 'H'), DAM[1]['hlim'], T('床 103 m', 'floor 103 m'))
    h.set_ylim(102.85, 103.95)
    resid_panel(r, t[1:], [(res[('rule', 1)], F.SERIES[1]), (res[('in', 1)], F.SERIES[0])])

    # (b) ダム 2
    q, h, r = group(fig, outer[0, 1])
    t = tm(2)
    qin = col(2, 'Qin')
    q.plot(t, qin, color=F.SERIES[0], lw=1.0, label=LIN)
    q.plot(t, col(2, 'Qout'), color=F.SERIES[1], lw=1.2, label=LOUT)
    q.plot(t, [rule(2, x) for x in qin], color=F.THEORY, lw=0.8, ls=(0, (3, 2)), label=T('式(床より上)', 'rule (above floor)'))
    F.note(q, 165, 0.04, T('素通し: 0〜16 分と 262 分〜', 'pass-through: 0–16 min and from 262 min'), ha='center',
           va='bottom', color=F.TEXT)
    F.note(q, 72, 1.07, T('上限 1.0', 'cap 1.0'), ha='center', va='bottom', color=F.TEXT)
    F.note(q, 265, 0.67, T('Qon 0.6 で床へ', 'down to the floor\nat Qon 0.6'), ha='right', va='bottom', color=F.TEXT)
    q.set_ylim(0, 2.0)
    q.legend(loc='upper right')
    q.set_title(T('(b) ダム 2: 一定率一定量 + 床 103 m', '(b) Dam 2: Qon, rate, Qmax + floor 103 m'))
    level_panel(h, t, col(2, 'H'), DAM[2]['hlim'], T('床 103 m', 'floor 103 m'))
    h.set_ylim(102.85, 103.95)
    resid_panel(r, t[1:], [(res[('rule', 2)], F.SERIES[1]), (res[('in', 2)], F.SERIES[0])])

    # (c) ダム 3 と放流工 5
    q, h, r = group(fig, outer[0, 2])
    t = tm(3)
    q.plot(t, col(3, 'Qin'), color=F.SERIES[0], lw=1.0, label=LIN)
    q.plot(t, col(3, 'Qout'), color=F.SERIES[1], lw=1.2, label=T('放流 3', 'release 3'))
    q.plot(tm(5), col(5, 'Qout'), color=F.SERIES[2], lw=1.2, label=T('取水 5', 'intake 5'))
    q.plot(t, [interp(DAM[3]['qser'], x) for x in t], color=F.THEORY, lw=0.8, ls=(0, (3, 2)),
           label=T('与えた時系列', 'given series'))
    q.plot(t, [interp(DAM[5]['qser'], x) for x in t], color=F.THEORY, lw=0.8, ls=(0, (3, 2)))
    q.set_ylim(0, 2.0)
    q.legend(loc='upper right')
    q.set_title(T('(c) ダム 3・放流工 5: 放流量の時系列', '(c) Dam 3, work 5: release series'))
    level_panel(h, t, col(3, 'H'))
    h.set_ylim(103.85, 105.15)
    resid_panel(r, t[1:], [(res[('ser', 3)], F.SERIES[1]), (res[('ser', 5)], F.SERIES[2]), (res[('in', 3)], F.SERIES[0])])

    # (d) ダム 4
    q, h, r = group(fig, outer[1, 0])
    t = tm(4)
    q.plot(t, col(4, 'Qin'), color=F.SERIES[0], lw=1.0, label=LIN)
    q.plot(t, col(4, 'Qout'), color=F.SERIES[1], lw=1.2, label=LOUT)
    F.note(q, 5, 1.28, T('140・285 分の段: 水位が HV の\n折れ点 105 m を通る', 'steps at 140, 285 min: the\n'
                         'level crosses the HV break'), ha='left', va='bottom', color=F.TEXT)
    q.set_ylim(0, 2.8)
    q.set_ylabel(T('流量 (m³/s)', 'discharge (m³/s)'))
    q.legend(loc='upper left')
    q.set_title(T('(d) ダム 4: 貯水位の時系列', '(d) Dam 4: level series'))
    level_panel(h, t, col(4, 'H'), given=[interp(H4, x) for x in t])
    h.axhline(HV[1][0], color=F.THEORY, lw=0.8, ls=(0, (1, 2)))
    F.note(h, 5, HV[1][0] + 0.03, T('HV の折れ点 105 m', 'HV break 105 m'), ha='left', va='bottom', color=F.TEXT)
    h.set_ylim(103.8, 105.7)
    h.legend(loc='lower right', fontsize=7)
    resid_panel(r, t[1:], [(res[('q4', 4)], F.SERIES[1]), (res[('lev', 4)], F.WALL), (res[('in', 4)], F.SERIES[0])])

    # (e) ダム 6 と放流工 7
    q, h, r = group(fig, outer[1, 1])
    t = tm(6)
    qin6 = col(6, 'Qin')
    q.plot(t, qin6, color=F.SERIES[0], lw=1.0, label=LIN)
    q.plot(t, col(6, 'Qout'), color=F.SERIES[1], lw=1.2, label=T('放流 6', 'release 6'))
    q.plot(tm(7), col(7, 'Qout'), color=F.SERIES[2], lw=1.2, label=T('放流工 7', 'work 7'))
    q.plot(t, [rule(7, x) for x in qin6], color=F.THEORY, lw=0.8, ls=(0, (3, 2)), label=T('式 7', 'rule 7'))
    F.note(q, 258, 0.58, T('床では 7 は残りの\n0.4 × 流入だけ', 'at the floor, 7 takes\nthe rest, 0.4 × inflow'),
           ha='center', va='bottom', color=F.TEXT)
    q.set_ylim(0, 2.0)
    q.legend(loc='upper right')
    q.set_title(T('(e) ダム 6・放流工 7(床 100.5 m)', '(e) Dam 6, work 7 (floor 100.5 m)'))
    level_panel(h, t, col(6, 'H'), DAM[7]['hlim'], T('7 の床 100.5 m', 'floor of 7: 100.5 m'))
    h.set_ylim(100.4, 101.1)
    resid_panel(r, t[1:], [(res[('rate', 6)], F.SERIES[1]), (res[('rule', 7)], F.SERIES[2]), (res[('in', 6)], F.SERIES[0])])

    # (f) 閉じた系の体積
    v, s = group(fig, outer[1, 2], merge=True)
    ts, sv = [], []
    for line in open(os.path.join(RES, 'Log.txt')):
        p = line.split()
        if p and p[0][0].isdigit():
            hh, mm, ss = p[0].split(':')
            ts.append(int(hh) * 3600 + int(mm) * 60 + float(ss))
            sv.append(float(p[2]))
    ts, sv = np.array(ts), np.array(sv)
    v0 = sum(v_of_h(DAM[n]['hinit']) for n in (1, 2, 3, 6)) + v_of_h(H4[0][1])
    srcs = [sec(s_) for s_ in SRC.values()]
    nstep = int(round(TT / DT))
    cum = np.empty(nstep + 1)
    cum[0] = acc = v0
    for k in range(1, nstep + 1):
        acc += sum(interp(s_, k * DT) for s_ in srcs) * DT       # Check_damops.py と同じ: 各歩の終わりの流量 × dt
        cum[k] = acc
    expect = cum[np.rint(ts / DT).astype(int)] / AREA
    tmin = np.arange(nstep + 1) * DT / 60.0
    v.plot(tmin[::60], cum[::60] / 1e4, color=F.THEORY, lw=1.0, label=T('初期貯水量 + ソースの累計', 'initial storage + sources'))
    v.plot(ts / 60.0, sv * AREA / 1e4, 'o', color=F.SERIES[0], ms=4, mec='white', mew=0.6,
           label=T('S × 有効面積(Log.txt)', 'S × valid area (Log.txt)'))
    v.set_ylabel(T('体積 (10⁴ m³)', 'volume (10⁴ m³)'))
    v.legend(loc='lower right')
    v.set_title(T('(f) 閉じた系の体積', '(f) Volume of the closed system'))
    diff = np.abs(sv - expect)
    F.band(s, 1e-17, TOLS)
    s.plot(ts / 60.0, diff, 'o', color=F.SERIES[0], ms=3, mec='white', mew=0.4)
    s.set_yscale('log')
    s.set_ylim(3e-16, 3e-8)
    s.set_yticks([1e-15, 1e-12, 1e-9])
    s.minorticks_off()
    s.set_ylabel(T('差 (m)', 'diff. (m)'))
    F.note(s, TT / 60.0 - 4, 1.8e-8, T('最大 %.1e m(許容 1e-9 m)' % diff.max(), 'max %.1e m (tolerance 1e-9 m)' % diff.max()),
           ha='right', va='top', color=F.TEXT)
    fig.text(0.07, 0.045, T('各組の下段: Check_damops.py rules が判定する差(色は上段の凡例と同じ。(d) の濃い灰色は水位、'
                            '(f) は |S − 期待値|)。\n淡い灰色の帯 = 許容(H・Q は 1.5e-4、S は 1e-9 m)。差 0 は ≤ 10⁻⁸ の位置に描く。',
                            'Bottom panels: the differences judged by Check_damops.py rules (colours as in the legends above; '
                            'dark grey in (d) = level; (f) = |S − expected|).\nLight grey band = tolerance (1.5e-4 for H '
                            'and Q, 1e-9 m for S). Zero differences are drawn at ≤ 10⁻⁸.'),
             fontsize=8, color=F.TEXT2, va='top')
    return F.save(fig, 'damops.webp')


if __name__ == '__main__':
    fig_setup()
    fig_result()
