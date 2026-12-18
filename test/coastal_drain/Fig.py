#!/usr/bin/env python3
"""test/coastal_drain の図を描く。

  python3 Fig.py       # figs/ に日本語版を描く
  python3 Fig.py en    # en/figs/ に英語版を描く

- figs/setup.webp         : 配置図。(a) 平面(ポルダー・海・幹線の管路・吐口・機場・プローブ)、(b) 管路の行の
                           縦断(地盤・海セル・管路の管底と管頂・潮位)、(c) 管路の水頭と貯留の関係、(d) 機場の
                           運転の折れ線。param.txt と data_cd/ から描く
- figs/coastal_drain.webp : 結果。(a) プローブ 3 点の水位と陸の平均水位(Log.txt)、(b) その拡大(静振)、(c) 幹線の
                           管路セルの貯留 hgc と解析の平衡、(d) 機場の流量(台帳)

結果の図は ./Run.sh の後に描く(result/ を読む)。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402


def namelist(path):
    """param.txt の「名前 = 値」を辞書にする(注釈を除く。配列の要素は名前に添字を含める)。"""
    vals = {}
    for line in open(os.path.join(HERE, path), encoding='utf-8'):
        line = line.split('!')[0].strip()
        m = re.match(r"(\w+(?:\([^)]*\))?)\s*=\s*(.+)$", line)
        if m:
            vals[m.group(1).replace(' ', '')] = m.group(2).strip().strip("'")
    return vals


def pair(s):
    return [float(v) for v in s.split(',')]


P = namelist('param.txt')
DATA = os.path.join(HERE, P['dir_data'])
NX, NY, DX = int(P['nx']), int(P['ny']), float(P['dx'])
LX, LY = NX * DX, NY * DX
Z = np.loadtxt(os.path.join(DATA, P['fn_z']))
SW = np.loadtxt(os.path.join(DATA, P['fn_sw'])) > 0
CAP = np.loadtxt(os.path.join(DATA, P['fn_gwc_cap']))
BOT = np.loadtxt(os.path.join(DATA, P['fn_gwc_bot']))
OUTF = np.loadtxt(os.path.join(DATA, P['fn_gwc_outfall']))
INLET = np.loadtxt(os.path.join(DATA, P['fn_gwc_inlet']))
SY, SSLOT = float(P['gwc_sy']), float(P['gwc_slot_sy'])
TIDE = pair(P['tival(1:2,1)'])[1]
HSEA0 = float(P['hsea0'])
H0 = float(P['h0'])
PIN = [int(v) for v in pair(P['pump_in_cell(1:2,1,1)'])]
POUT = [int(v) for v in pair(P['pump_out_cell(1:2,1,1)'])]
RULE = sorted(pair(v) for k, v in P.items() if k.startswith('pump_rule('))
PROBES = [[int(v) for v in pair(P[f'pbxy(:,{n})'])] for n in (1, 2, 3)]
COND = CAP > 0
JC = int(np.nonzero(COND.any(axis=1))[0][0])          # 管路の行(0 始まり)
IC = np.nonzero(COND[JC])[0]                          # 管路の列(0 始まり)
ZG = float(Z[~SW].mean())                             # ポルダーの地盤
ZB = float(BOT[COND].mean())                          # 管底
CAPV = float(CAP[COND].mean())
CROWN = ZB + CAPV / SY                                # 管頂の水頭
HGC_EQ = CAPV + (TIDE - CROWN) * SSLOT                # 解析の平衡(水頭 = 潮位)
JO, IO = [int(v[0]) for v in np.nonzero(OUTF > 0)]    # 吐口のセル(0 始まり)


def xy(i, j):
    """セル (i, j)(1 始まり。j = 1 が北の行)の中心の座標"""
    return (i - 0.5) * DX, (NY - j + 0.5) * DX


def head(hgc):
    """管路の水頭(折れ線。gwflow_models.md §6)"""
    hgc = np.asarray(hgc, float)
    return np.where(hgc <= CAPV, ZB + hgc / SY, CROWN + (hgc - CAPV) / SSLOT)


def rule(x):
    xs, qs = zip(*RULE)
    return np.interp(x, xs, qs)


# ---------------------------------------------------------------- 図 1 配置図
def fig_setup():
    fig = F.plt.figure(figsize=(11.0, 7.2))
    gs = fig.add_gridspec(2, 2, width_ratios=[2.15, 1.0], height_ratios=[1.0, 0.95], wspace=0.25, hspace=0.42)
    ax = fig.add_subplot(gs[0, 0])
    ax.set_title(T('(a) 平面', '(a) Plan'))
    F.rect(ax, 0, 0, LX, LY, F.GROUND)
    isea = np.nonzero(SW.any(axis=0))[0]
    F.rect(ax, isea[0] * DX, 0, (isea[-1] + 1 - isea[0]) * DX, LY, F.WATER, zorder=2)
    F.cellgrid(ax, 0, LX, 0, LY, DX, DX, color='white', lw=0.4)
    yc = (NY - JC - 1) * DX
    F.rect(ax, IC[0] * DX, yc, (IC[-1] + 1 - IC[0]) * DX, DX, '#7d8fa8', zorder=4)
    ax.plot([0, LX, LX, 0, 0], [0, 0, LY, LY, 0], color=F.WALL, lw=2.2, zorder=6)
    F.label(ax, 0.30 * LX, yc - 7,
            T(f'幹線の管路(i = {IC[0] + 1}〜{IC[-1] + 1}、j = {JC + 1})', f'trunk conduit (i = {IC[0] + 1}–{IC[-1] + 1}, j = {JC + 1})'),
            ha='center', va='top')
    xo, yo = xy(IO + 1, JO + 1)
    ax.plot([xo], [yo], marker='s', ms=8, mfc='none', mec=F.TEXT, mew=1.4, zorder=7)
    F.arrow(ax, (xo + 3, yo), (xo + 22, yo), lw=1.6)
    F.label(ax, xo - 4, yo + 13, T('吐口(フラップ)', 'outfall (flap)'), ha='right', va='bottom')
    xi, yi = xy(*PIN)
    xq, yq = xy(*POUT)
    ax.annotate('', xy=(xq + 4, yq - 3), xytext=(xi - 2, yi + 6),
                arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.5, ls='--', mutation_scale=11,
                                connectionstyle='arc3,rad=0.18', shrinkA=0, shrinkB=0), zorder=8)
    F.label(ax, 0.47 * LX, 0.88 * LY, T('機場: 管路 → 西の低地', 'pump: conduit → west lowland'),
            ha='center', va='center')
    for n, (i, j) in enumerate(PROBES, 1):
        x, y = xy(i, j)
        F.probe(ax, x, y, f'P{n}', color=F.TEXT)
    F.label(ax, 0.5 * (isea[0] * DX + LX), 0.25 * LY,
            T(f'海\n潮位 {TIDE:g} m\n({int(SW.sum())} セル)', f'sea\ntide {TIDE:g} m\n({int(SW.sum())} cells)'), ha='center', va='center')
    F.label(ax, 8, 0.22 * LY,
            T(f'ポルダー  地盤 {ZG:g} m、初期水深 {H0:g} m', f'polder  ground {ZG:g} m, initial depth {H0:g} m'), ha='left', va='center')
    F.dim(ax, (0, -14), (LX, -14), f'{LX:g} m')
    F.dim(ax, (LX + 12, 0), (LX + 12, LY), f'{LY:g} m')
    F.dim(ax, (isea[0] * DX, LY + 10), (LX, LY + 10), f'{LX - isea[0] * DX:g} m')
    ax.set_xlim(-6, LX + 30)
    ax.set_ylim(-24, LY + 18)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')

    # (b) 管路の行の縦断
    ax = fig.add_subplot(gs[1, 0])
    ax.set_title(T(f'(b) 管路の行(j = {JC + 1})の縦断。t = 0', f'(b) Section along the conduit row (j = {JC + 1}), t = 0'))
    xc = (np.arange(NX) + 0.5) * DX
    zb = np.where(SW[JC], TIDE - HSEA0, Z[JC])
    eta = np.where(SW[JC], TIDE, Z[JC] + H0)
    F.section(ax, xc, zb, eta, zmin=-2.6)
    F.rect(ax, IC[0] * DX, ZB, (IC[-1] + 1 - IC[0]) * DX, CROWN - ZB, 'white', ec=F.WALL, lw=0.9, zorder=4)
    F.label(ax, 0.45 * LX, 0.5 * (ZB + CROWN),
            T(f'管路(管底 {ZB:g} m、管頂の水頭 {CROWN:g} m、初期は空)', f'conduit (invert {ZB:g} m, crown head {CROWN:g} m, empty at start)'),
            ha='center', va='center')
    ax.axhline(TIDE, color=F.THEORY, lw=0.8, ls='--')
    F.note(ax, 4, TIDE + 0.1, T(f'潮位 {TIDE:g} m', f'tide {TIDE:g} m'), ha='left', va='bottom')
    F.label(ax, 0.62 * LX, ZG + H0 + 0.32, T(f'地盤 {ZG:g} m、水深 {H0:g} m', f'ground {ZG:g} m, depth {H0:g} m'), ha='center', va='bottom')
    xs0 = np.nonzero(SW[JC])[0][0] * DX
    F.dim(ax, (xs0 + 6, TIDE - HSEA0), (xs0 + 6, TIDE), f'hsea0 = {HSEA0:g} m', offset=(19, 0), ha='center')
    F.arrow(ax, ((IO + 1) * DX - 2, CROWN - 0.3), ((IO + 1) * DX + 12, CROWN - 0.3), lw=1.4)
    F.label(ax, (IO + 1) * DX - 4, CROWN - 0.7, T('吐口', 'outfall'), ha='right', va='center')
    ax.set_xlim(0, LX)
    ax.set_ylim(-2.6, 1.3)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('標高・水頭 (m)', 'elevation, head (m)'))

    # (c) 水頭と貯留の関係
    ax = fig.add_subplot(gs[0, 1])
    ax.set_title(T('(c) 管路の水頭 H と貯留 hgc', '(c) Conduit head H and storage hgc'))
    hg = np.linspace(0, 0.14, 400)
    ax.plot(hg, head(hg), color=F.THEORY, lw=1.2)
    ax.axvline(CAPV, color=F.TEXT2, lw=0.8, ls=':')
    ax.axhline(TIDE, color=F.TEXT2, lw=0.8, ls='--')
    ax.plot([HGC_EQ], [TIDE], 'o', ms=6, color=F.SERIES[0], mec='white', zorder=5)
    F.label(ax, HGC_EQ - 0.005, TIDE - 0.08, T(f'平衡\nhgc = {HGC_EQ:.3f} m', f'equilibrium\nhgc = {HGC_EQ:.3f} m'), ha='right', va='top')
    F.note(ax, CAPV - 0.006, 0.98, T(f'満管 c = {CAPV:g} m', f'full c = {CAPV:g} m'), ha='center', va='center', rotation=90)
    F.note(ax, 0.064, ZB + 0.12, T(f'不圧: 傾き 1/s_y = {1 / SY:g}', f'free surface: slope 1/s_y = {1 / SY:g}'),
           ha='center', va='top')
    F.note(ax, 0.045, 1.1, T(f'満管の後(スロット):\n傾き 1/s_slot = {1 / SSLOT:g}', f'beyond full (slot):\nslope 1/s_slot = {1 / SSLOT:g}'),
           ha='center', va='center')
    ax.set_xlim(0, 0.14)
    ax.set_ylim(ZB - 0.1, 1.5)
    ax.set_xlabel(T('貯留 hgc (m)', 'storage hgc (m)'))
    ax.set_ylabel(T('水頭 H (m)', 'head H (m)'))
    F.grid(ax)

    # (d) 機場の運転の折れ線
    ax = fig.add_subplot(gs[1, 1])
    ax.set_title(T('(d) 機場の運転(基準 = 取水セルの hgc)', '(d) Pump rule (reference: hgc of the intake cell)'))
    hg = np.linspace(0, 0.14, 400)
    ax.plot(hg, rule(hg), color=F.THEORY, lw=1.2)
    xs, qs = zip(*RULE)
    ax.plot(xs, qs, 'o', ms=5, color=F.THEORY, mec='white', zorder=5)
    ax.axvline(HGC_EQ, color=F.SERIES[0], lw=0.9, ls='--')
    F.note(ax, HGC_EQ - 0.003, 0.012, T('平衡の hgc', 'equilibrium hgc'), ha='right', rotation=90)
    F.note(ax, xs[0] + 0.012, qs[0] + 0.004, T(f'{xs[0]:g} m 以下で停止', f'off at or below {xs[0]:g} m'), ha='left')
    F.note(ax, xs[-1] + 0.004, qs[-1] - 0.009, T(f'{xs[-1]:g} m 以上で {qs[-1]:g} m³/s', f'{qs[-1]:g} m³/s at or above {xs[-1]:g} m'), ha='left')
    ax.set_xlim(0, 0.14)
    ax.set_ylim(-0.003, 0.065)
    ax.set_xlabel(T('貯留 hgc (m)', 'storage hgc (m)'))
    ax.set_ylabel(T('流量 Q (m³/s)', 'discharge Q (m³/s)'))
    F.grid(ax)
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 図 2 結果
def read_log():
    t, s = [], []
    for line in open(os.path.join(HERE, 'result', 'Log.txt')):
        f = line.split()
        if f and ':' in f[0] and f[0][0].isdigit():
            h, m, sec = f[0].split(':')
            t.append((int(h) * 3600 + int(m) * 60 + float(sec)) / 60.0)
            s.append(float(f[2]))
    return np.array(t), np.array(s)


def fig_result():
    res = os.path.join(HERE, 'result')
    fig, ax = F.figure(2, 2, width=11.0, height=7.4, gridspec_kw={'hspace': 0.42, 'wspace': 0.26})
    names = [T('P1 吐口のセル', 'P1 outfall cell'), T('P2 機場の取水セル', 'P2 pump intake cell'),
             T('P3 機場の放流先(西の低地)', 'P3 pump outlet (west lowland)')]
    probes = [np.loadtxt(os.path.join(res, 'probes', f'probe{n:04d}.csv'), delimiter=',', comments='#') for n in (1, 2, 3)]
    tl, ssurf = read_log()
    for k, a in enumerate(ax[0]):
        a.axhline(TIDE, color=F.THEORY, lw=0.9, ls='--', label=T(f'潮位 {TIDE:g} m', f'tide {TIDE:g} m'))
        for n, (d, lab) in enumerate(zip(probes, names)):
            a.plot(d[:, 1], d[:, 2] + d[:, 3], lw=1.1, color=F.SERIES[n], label=lab)
        a.plot(tl, ZG + ssurf, 'o', ms=4, color=F.SERIES[3], mec='white',
               label=T(f'陸の平均水位 {ZG:g} m + S_surf(Log.txt、5 分ごと)', f'mean land level {ZG:g} m + S_surf (Log.txt, every 5 min)'))
        a.set_xlim(0, 120) if k == 0 else a.set_xlim(20, 120)
        a.set_xlabel(T('時刻 (分)', 'time (min)'))
        a.set_ylabel(T('水位 z + h (m)', 'water level z + h (m)'))
        F.grid(a)
    ax[0, 0].set_title(T('(a) 水位(海が入ってポルダーが潮位まで満ちる)', '(a) Water level (the sea fills the polder up to the tide)'))
    ax[0, 0].set_ylim(0.2, 0.62)
    ax[0, 0].legend(loc='lower right', fontsize=7.5)
    b = ax[0, 1]
    b.set_title(T('(b) (a) の拡大: 続く静振', '(b) Close-up of (a): the seiche that continues'))
    b.set_ylim(TIDE - 0.008, TIDE + 0.009)
    d3 = probes[2]
    m = d3[:, 1] >= 20
    tt, ee = d3[m, 1], d3[m, 2] + d3[m, 3] - (d3[m, 2] + d3[m, 3]).mean()
    zc = [tt[k] + (tt[k + 1] - tt[k]) * ee[k] / (ee[k] - ee[k + 1]) for k in range(len(ee) - 1) if ee[k] * ee[k + 1] < 0]
    per = 2 * np.mean(np.diff(zc))
    lw = (np.nonzero(SW.any(axis=0))[0][0]) * DX
    t4 = 4 * lw / np.sqrt(9.8 * (TIDE - ZG)) / 60
    F.label(b, 118, TIDE - 0.0075,
            T(f'P3 の周期 {per:.1f} 分(4L/√(gh) = {t4:.1f} 分、L = {lw:g} m、h = {TIDE - ZG:g} m)\n'
              'Log.txt の 5 分ごとの S_surf は、この振動を交互の値として拾う',
              f'period at P3 {per:.1f} min (4L/√(gh) = {t4:.1f} min, L = {lw:g} m, h = {TIDE - ZG:g} m)\n'
              'the 5-min S_surf of Log.txt picks up this oscillation as alternating values'),
            ha='right', va='bottom', fontsize=7.5)

    c = ax[1, 0]
    c.set_title(T('(c) 幹線の管路セルの貯留 hgc', '(c) Storage hgc of the trunk conduit cells'))
    times = []
    for line in open(os.path.join(res, 'FILENUMBER.csv')):
        f = [s.strip() for s in line.split(',')]
        if f[0].isdigit() and 0 < int(f[0]) < 9000:
            times.append((int(f[0]), float(f[2]) / 60))
    xs = (IC + 0.5) * DX
    c.axhline(HGC_EQ, color=F.THEORY, lw=1.0, ls='--',
              label=T(f'解析の平衡 {HGC_EQ:.3f} m', f'analytical equilibrium {HGC_EQ:.3f} m'))
    c.axhline(CAPV, color=F.TEXT2, lw=0.8, ls=':')
    F.note(c, xs[0], CAPV + 0.0006, T(f'満管 c = {CAPV:g} m', f'full c = {CAPV:g} m'), ha='left', va='bottom')
    marks = ['o', 's', '^', 'D']
    for k, (n, tm) in enumerate(times):
        h = np.loadtxt(os.path.join(res, f'Hgc{n:04d}.txt'))
        c.plot(xs, h[JC, IC], marks[k % 4], ms=5 + (len(times) - k), mfc='none', mew=1.1, color=F.SERIES[k],
               ls='none', label=T(f'{tm:.0f} 分', f'{tm:.0f} min'))
    c.set_xlim(0, LX)
    c.set_ylim(0.095, 0.14)
    c.set_xlabel('x (m)')
    c.set_ylabel('hgc (m)')
    F.grid(c)
    c.legend(loc='upper right', fontsize=7.5, ncol=3)

    d = ax[1, 1]
    d.set_title(T('(d) 機場の流量(構造物の台帳)', '(d) Pump discharge (structure ledger)'))
    a = np.loadtxt(os.path.join(res, 'structures', 'pump0001.csv'), delimiter=',', comments='#')
    d.plot(a[:, 1], a[:, 4], color=F.SERIES[1], lw=2.4, alpha=0.6, label=T('目標の流量 Qtarget', 'target Qtarget'))
    d.plot(a[:, 1], a[:, 2], color=F.SERIES[0], lw=1.1, label=T('前の行からの平均の流量 Q', 'mean discharge since the previous line Q'))
    F.label(d, 60, 0.03,
            T(f'取水セルの hgc は 2 分以後 {a[2:, 5].min():.3f}〜{a[2:, 5].max():.3f} m\n'
              f'(> {RULE[-1][0]:g} m)で、機場は {RULE[-1][1]:g} m³/s で回り続ける\n'
              f'120 分の累積 V = {a[-1, 3]:.0f} m³(域内の循環)',
              f'hgc of the intake cell is {a[2:, 5].min():.3f}–{a[2:, 5].max():.3f} m after 2 min\n'
              f'(> {RULE[-1][0]:g} m), so the pump keeps running at {RULE[-1][1]:g} m³/s\n'
              f'cumulative V = {a[-1, 3]:.0f} m³ at 120 min (circulation inside the domain)'),
            ha='center', va='center', fontsize=7.5)
    d.set_xlim(0, 120)
    d.set_ylim(-0.003, 0.065)
    d.set_xlabel(T('時刻 (分)', 'time (min)'))
    d.set_ylabel(T('流量 (m³/s)', 'discharge (m³/s)'))
    F.grid(d)
    d.legend(loc='lower right', fontsize=7.5)
    F.save(fig, 'coastal_drain.webp')


def main():
    fig_setup()
    if os.path.isfile(os.path.join(HERE, 'result', 'Log.txt')):
        fig_result()
    else:
        print('result/Log.txt is missing; the result figure is not drawn (run ./Run.sh first)')


if __name__ == '__main__':
    main()
