#!/usr/bin/env python3
"""test/gwseep の図: 水質の地下経路(浸透 → 側方流動 → 湧出)の台帳。

  python3 Fig.py        → figs/setup.webp(配置)・figs/gwseep.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param.txt・param_rg.txt・data_gwseep/z.txt)から描く。結果図は ./Run.sh の結果
(result/wq.csv・result_rg/wq.csv・result/C0002.txt・H0002.txt・result_rg/C9998.txt・H9998.txt)を読み、
検定(Check_gwseep.py)と同じ量(最後の行の閉合・総質量・不動化と、R = 1 の地表の濃度)と、判定しない
R = 1e12 の濃度の分布を描く。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402


def read_param(path):
    """param*.txt から図に要る値を読む(コメントを除く)。"""
    txt = '\n'.join(line.split('!')[0] for line in open(path, encoding='utf-8'))

    def num(key, default=None):
        m = re.search(r'\b%s\s*=\s*([-0-9.eE+]+)' % re.escape(key), txt)
        return float(m.group(1)) if m else default
    return dict(C0=num('wq_c0'), H0=num('h0'), DX=num('dx'), DY=num('dy'), TT=num('tt'), SD=num('sd0'),
                SY=num('sy0'), KSV=num('gw_ksv_mmh'), KSH=num('gw_ksh_mmh'), PSIF=num('gw_psif'),
                RG=num('wq_rg', 1.0))


P = read_param(os.path.join(HERE, 'param.txt'))
PR = read_param(os.path.join(HERE, 'param_rg.txt'))
C0, H0, DX, DY, SD, SY = P['C0'], P['H0'], P['DX'], P['DY'], P['SD'], P['SY']
Z = np.loadtxt(os.path.join(HERE, 'data_gwseep', 'z.txt'))       # (ny, nx)、1 行目が j = 1(北)
NY, NX = Z.shape
SLOPE = (Z[0, 0] - Z[0, -1]) / ((NX - 1) * DX)
M0 = C0 * H0 * NX * NY * DX * DY          # 初期の総質量 (g)
TOL = 1.0e-6                              # Check_gwseep.py の相対許容(判定 2・3)
CTOL = 1.0e-5                             # Check_gwseep.py の濃度の相対許容(判定 4)


def read_wq(sub):
    path = os.path.join(HERE, sub, 'wq.csv')
    names = open(path).readline().strip().split(',')
    a = np.loadtxt(path, delimiter=',', skiprows=1)
    return {n: a[:, k] for k, n in enumerate(names)}


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.0], width_ratios=[1.25, 1.0], hspace=0.40, wspace=0.16)
    a = fig.add_subplot(gs[0, 0])
    c = fig.add_subplot(gs[0, 1])
    b = fig.add_subplot(gs[1, :])

    # (a) 平面(北が上。セルは 1 m)
    F.rect(a, 0, 0, NX * DX, NY * DY, F.GROUND)
    F.rect(a, 0, 0, NX * DX, NY * DY, F.WATER, alpha=0.55)
    F.cellgrid(a, 0, NX * DX, 0, NY * DY, DX, DY, color='white', lw=0.4)
    a.plot([0, NX * DX, NX * DX, 0, 0], [0, 0, NY * DY, NY * DY, 0], color=F.WALL, lw=2.4, zorder=6)
    F.arrow(a, (3.0, 15.5), (13.0, 15.5), color=F.TEXT2, lw=1.0)
    F.label(a, 3.0, 16.3, T('勾配 %.1f で東へ下る' % SLOPE, 'downslope to the east, %.1f' % SLOPE), ha='left', va='bottom')
    F.label(a, 1.0, 5.0, T('全セルに水深 %.2f m、C0 = %.0f mg/L\n(総質量 %.0f g)。四周は壁' % (H0, C0, M0),
                           'h = %.2f m, C0 = %.0f mg/L on every cell\n(%.0f g in all). Walls on all sides' % (H0, C0, M0)),
            ha='left', va='center')
    for i in (1, 11, 21, 31, NX):
        F.note(a, (i - 0.5) * DX if i > 1 else 0.0, NY * DY + 0.4, 'z = %.1f' % Z[0, i - 1],
               ha='center' if i > 1 else 'left', va='bottom', fontsize=7)
    F.dim(a, (0, -1.6), (NX * DX, -1.6), '%.0f m' % (NX * DX))
    F.dim(a, (NX * DX + 2.4, 0), (NX * DX + 2.4, NY * DY), '%.0f m' % (NY * DY))
    a.set_xlim(-0.6, NX * DX + 4.2)
    a.set_ylim(-3.0, NY * DY + 2.2)
    a.set_aspect('equal')
    a.set_xticks([0, 10, 20, 30, 40])
    a.set_yticks([0, 10, 20])
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面(%d × %d セル、Δx = Δy = %.0f m。z は地盤高 m)' % (NX, NY, DX),
                  '(a) Plan (%d × %d cells, Δx = Δy = %.0f m; z = ground level in m)' % (NX, NY, DX)))

    # (c) 物質の経路(台帳 wq.csv の列)
    def box(x, y, w, h, title, body):
        F.rect(c, x, y, w, h, 'white', ec=F.TEXT2, lw=1.0, zorder=2)
        c.text(x + w / 2, y + h - 0.25, title, ha='center', va='top', fontsize=9, color=F.TEXT, zorder=3)
        c.text(x + w / 2, y + 0.25, body, ha='center', va='bottom', fontsize=7.5, color=F.TEXT2, zorder=3)
    box(2.0, 5.4, 6.0, 2.0, T('地表の水', 'surface water'),
        T('mass_surface(初期 %.0f g)' % M0, 'mass_surface (initially %.0f g)' % M0))
    box(2.0, 0.4, 6.0, 2.4, T('土層の地下水', 'groundwater in the soil layer'),
        T('mass_gw(初期 0)\n側方流動: 地下の濃度 × 1/R', 'mass_gw (initially 0)\nlateral flow: groundwater C × 1/R'))
    kw = dict(arrowstyle='-|>', color=F.FLOW, lw=1.4, mutation_scale=11)
    c.annotate('', xy=(3.6, 2.85), xytext=(3.6, 5.35), arrowprops=kw)
    c.annotate('', xy=(6.4, 5.35), xytext=(6.4, 2.85), arrowprops=kw)
    F.label(c, 3.4, 4.1, T('to_gw 浸透\n地表の濃度', 'to_gw infiltration\nsurface C'), ha='right', va='center')
    F.label(c, 6.6, 4.1, T('seep 湧出\n地下の濃度 × 1/R', 'seep seepage\ngroundwater C × 1/R'), ha='left', va='center')
    rg = ('%.0e' % PR['RG']).replace('e+', 'e')
    F.note(c, 5.0, -0.1, T('R = wq_rg: param.txt は %.0f、param_rg.txt は %s\n'
                          '閉じた領域で減衰なし: 2 つの貯留の和が保たれる' % (P['RG'], rg),
                          'R = wq_rg: %.0f in param.txt, %s in param_rg.txt\n'
                          'closed domain, no decay: the sum of the two stores is kept' % (P['RG'], rg)),
           ha='center', va='top', fontsize=8.5)
    c.set_xlim(-0.2, 10.4)
    c.set_ylim(-1.5, 8.0)
    c.axis('off')
    c.set_title(T('(c) 物質の経路(台帳 wq.csv の列)', '(c) Paths of the mass (columns of wq.csv)'))

    # (b) 縦断(どの行も同じ地形)
    j = NY // 2
    xc = (np.arange(NX) + 0.5) * DX
    zb = Z[j - 1, :]
    zmin = F.section(b, xc, zb, zb + H0, zmin=-0.45)
    xs, zs = F.steps(xc, zb)
    b.fill_between(xs, zs - SD, zs, facecolor='none', hatch='....', edgecolor=F.GROUND_LINE, lw=0, zorder=2.5)
    b.plot([0, 0], [zmin, 4.3], color=F.WALL, lw=2.4, zorder=6)
    b.plot([NX * DX, NX * DX], [zmin, 4.3], color=F.WALL, lw=2.4, zorder=6)
    for x in (6.5, 16.5, 26.5):
        zz = Z[j - 1, int(x)]
        b.annotate('', xy=(x, zz - 0.17), xytext=(x, zz + 0.45),
                   arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.2, mutation_scale=9), zorder=7)
    F.label(b, 17.3, Z[j - 1, 16] + 0.55, T('浸透 K_sv = %.0f mm/h(ψ_f = %.0f: 一定)' % (P['KSV'], P['PSIF']),
                                          'infiltration K_sv = %.0f mm/h (ψ_f = %.0f: constant)' % (P['KSV'], P['PSIF'])),
            ha='left', va='bottom')
    b.annotate('', xy=(31.0, Z[j - 1, 31] - 0.1), xytext=(22.0, Z[j - 1, 22] - 0.1),
               arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.2, mutation_scale=9), zorder=7)
    F.label(b, 21.5, Z[j - 1, 26] - 0.75, T('側方流動 K_sh = %s mm/h(非線形 Boussinesq)' % format(int(P['KSH']), ','),
                                          'lateral flow K_sh = %s mm/h (nonlinear Boussinesq)' % format(int(P['KSH']), ',')),
            ha='left', va='top')
    b.annotate('', xy=(38.5, 0.75), xytext=(38.5, 0.05),
               arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.2, mutation_scale=9), zorder=7)
    F.label(b, 39.6, 0.85, T('土層が満ちた所で湧出', 'seepage where the\nsoil layer is full'), ha='right', va='bottom')
    F.label(b, 1.0, 1.25,
            T('土層 %.1f m(点の網。比産出率 %.1f → 貯留の容量 %.2f m)\nその下は不透水の基盤' % (SD, SY, SD * SY),
              'soil layer %.1f m (dotted; specific yield %.1f → storage capacity %.2f m)\nimpermeable base below it'
              % (SD, SY, SD * SY)), ha='left', va='center')
    F.label(b, 12.0, 3.5, T('初期水深 %.2f m(全域。この縮尺では線)\n表面の水は斜面を流れ下り、下流の端にたまる' % H0,
                            'initial depth %.2f m everywhere (a line at this scale)\nthe surface water runs down the slope '
                            'and gathers at the low end' % H0), ha='left', va='bottom')
    b.annotate('', xy=(10.0, zb[9] + 0.07), xytext=(12.4, 3.47),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8, mutation_scale=8))
    b.set_xlim(-0.5, NX * DX + 0.5)
    b.set_ylim(zmin, 4.4)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('高さ (m)', 'elevation (m)'))
    b.set_title(T('(b) 縦断(どの行も同じ。四周は壁で、水も物質も外へ出ない)',
                  '(b) Long section (the same on every row; walls all round, so neither water nor mass leaves)'))
    F.grid(b, axis='y')
    F.save(fig, 'setup.webp')


def result():
    w = read_wq('result')
    r = read_wq('result_rg')
    t = w['time_s'] / 60.0
    tr = r['time_s'] / 60.0
    fig = F.plt.figure(figsize=(11.0, 7.8))
    gs = fig.add_gridspec(2, 2, hspace=0.42, wspace=0.24)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    sub = gs[1, 1].subgridspec(1, 2, wspace=0.95)
    d = fig.add_subplot(sub[0, 0])
    e = fig.add_subplot(sub[0, 1])

    # (a) 貯留の質量(R = 1)
    tot = w['mass_surface_g'] + w['mass_gw_g']
    a.axhline(M0, color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    a.plot(t, w['mass_surface_g'], color=F.SERIES[0], lw=1.4, marker='o', ms=4, label=T('地表 mass_surface', 'surface mass_surface'))
    a.plot(t, w['mass_gw_g'], color=F.SERIES[1], lw=1.4, marker='o', ms=4, label=T('地下 mass_gw', 'groundwater mass_gw'))
    a.plot(t, w['to_gw_g'] - w['seep_g'], color=F.SERIES[2], lw=0, marker='D', ms=7, mfc='none', mew=1.2,
           label='to_gw − seep')
    a.plot(t, tot, color=F.SERIES[3], lw=0, marker='s', ms=6, mfc='none', mew=1.2,
           label=T('2 つの和', 'sum of the two'))
    F.note(a, 45, M0 + 120, T('初期の総質量 %.0f g' % M0, 'initial total %.0f g' % M0), ha='center', va='bottom')
    a.set_xlim(-2, 92)
    a.set_ylim(-150, 4700)
    a.set_xticks(range(0, 91, 15))
    a.set_xlabel(T('時刻 (分)', 'time (min)'))
    a.set_ylabel(T('質量 (g)', 'mass (g)'))
    a.set_title(T('(a) 貯留の質量(R = 1。破線: 初期の総質量)', '(a) Mass in each store (R = 1; dashed: initial total)'))
    a.legend(loc='center right', bbox_to_anchor=(1.0, 0.45))
    F.grid(a)

    # (b) 累積の移動量(R = 1 と R = 1e12)
    b.plot(t, w['to_gw_g'], color=F.SERIES[0], lw=1.4, marker='o', ms=4, label=T('浸透 to_gw(R = 1)', 'infiltration to_gw (R = 1)'))
    b.plot(t, w['seep_g'], color=F.SERIES[1], lw=1.4, marker='o', ms=4, label=T('湧出 seep(R = 1)', 'seepage seep (R = 1)'))
    b.plot(tr, r['to_gw_g'], color=F.SERIES[2], lw=1.4, marker='o', ms=4, label=T('浸透 to_gw(R = 1e12)', 'infiltration to_gw (R = 1e12)'))
    b.plot(tr, r['seep_g'], color=F.SERIES[3], lw=1.4, marker='o', ms=4, label=T('湧出 seep(R = 1e12)', 'seepage seep (R = 1e12)'))
    b.plot(tr, r['mass_gw_g'], color=F.THEORY, lw=0, marker='x', ms=7, label=T('地下 mass_gw(R = 1e12)', 'groundwater mass_gw (R = 1e12)'))
    F.note(b, 89, w['to_gw_g'][-1] + 25, T('90 分で初期の総質量の %.0f %%' % (100 * w['to_gw_g'][-1] / M0),
                                           '%.0f %% of the initial total at 90 min' % (100 * w['to_gw_g'][-1] / M0)),
           ha='right', va='bottom')
    b.set_xlim(-2, 92)
    b.set_ylim(-30, 1000)
    b.set_xticks(range(0, 91, 15))
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel(T('累積の質量 (g)', 'cumulative mass (g)'))
    b.set_title(T('(b) 累積の移動量(R = 1e12 は 30 分まで)', '(b) Cumulative transfers (R = 1e12 runs for 30 min)'))
    b.legend(loc='center right')
    F.grid(b)

    # (c) 判定の量(相対。印字の桁で 0 のものは床に置く)
    floor = 1e-15
    res = [(np.abs(w['to_gw_g'] - w['seep_g'] - w['mass_gw_g']) / np.maximum(w['to_gw_g'], 1e-30), t,
            T('|to_gw − seep − mass_gw| / to_gw(判定 2)', '|to_gw − seep − mass_gw| / to_gw (item 2)'), 'o', True),
           (np.abs(tot - M0) / M0, t, T('|2 つの和 − 初期| / 初期(判定 2)', '|sum − initial| / initial (item 2)'), 's', True),
           (np.abs(r['mass_gw_g'] - r['to_gw_g']) / np.maximum(r['to_gw_g'], 1e-30), tr,
            T('|mass_gw − to_gw| / to_gw、R = 1e12(判定 3)', '|mass_gw − to_gw| / to_gw, R = 1e12 (item 3)'), 'D', True),
           (r['seep_g'] / np.maximum(r['to_gw_g'], 1e-30), tr,
            T('seep / to_gw、R = 1e12(判定 3)', 'seep / to_gw, R = 1e12 (item 3)'), '^', False)]
    F.band(c, 3e-17, TOL, label=T('許容(相対 1e-6。判定は最後の行)', 'tolerance (relative 1e-6; the last row is judged)'))
    for n, (v, tt, name, mk, printed) in enumerate(res):
        v, tt = v[1:], tt[1:]                   # t = 0 は 0 で割るので除く
        if printed:                             # 印字の 8 桁の差で 0 になるもの(浮動小数の残り 1e-16 を含む)
            v = np.where(v < 1e-12, floor * 10 ** (0.15 * (n - 1.0)), v)
        c.plot(tt, v, color=F.SERIES[n], lw=0, marker=mk, ms=5, mfc='white' if n >= 2 else F.SERIES[n], label=name)
    F.note(c, 50, floor * 3.5, T('印字の 8 桁で 0 の点は 1e-15 に置く(少しずらす)',
                                 'zero to the printed 8 digits: drawn at 1e-15 (offset slightly)'),
           ha='center', va='bottom')
    c.set_yscale('log')
    c.set_xlim(5, 95)
    c.set_ylim(3e-17, 1e-2)
    c.set_xticks(range(10, 91, 10))
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    c.set_ylabel(T('相対の値', 'relative value'))
    c.set_title(T('(c) 判定 2・3 の量(時刻ごと)', '(c) Quantities of items 2 and 3 (each output)'))
    c.legend(loc='upper left', fontsize=7.5)
    F.grid(c, axis='y')

    # (d) 判定 4 の地表の濃度(R = 1。色の幅は許容)、(e) R = 1e12 の濃度(判定しない)。
    # どちらも湛水した下流の端を拡大
    x0 = 33.0
    dc = CTOL * C0
    div = LinearSegmentedColormap.from_list('div', [F.SERIES[0], '#d9d9d9', F.SERIES[1]])   # 中央(100)が灰
    for ax, sub_, name, vmin, vmax, ticks, fmt, cmap, title in (
            (d, 'result', 'C0002', C0 - dc, C0 + dc, [C0 - dc, C0, C0 + dc], '%.3f', div,
             T('(d) C、R = 1\n(%.0f 分。判定 4)' % (P['TT'] / 60), '(d) C, R = 1\n(%.0f min; item 4)' % (P['TT'] / 60))),
            (e, 'result_rg', 'C9998', 0.0, 100.0, [0, 50, 100], '%.0f', 'viridis',
             T('(e) C、R = 1e12\n(%.0f 分)' % (PR['TT'] / 60), '(e) C, R = 1e12\n(%.0f min)' % (PR['TT'] / 60)))):
        cc = np.loadtxt(os.path.join(HERE, sub_, name + '.txt'))
        hh = np.loadtxt(os.path.join(HERE, sub_, name.replace('C', 'H') + '.txt'))
        wet = hh > 1e-3                        # 判定 4 と同じ: 水深が dd(1 mm)以下のセルは C = 0 と出力される
        im = ax.imshow(np.where(wet, cc, np.nan), extent=[0, NX * DX, 0, NY * DY], origin='upper', cmap=cmap,
                       vmin=vmin, vmax=vmax, interpolation='nearest')
        ax.plot([x0, NX * DX, NX * DX, x0], [0, 0, NY * DY, NY * DY], color=F.WALL, lw=2.0, zorder=6)
        cb = fig.colorbar(im, ax=ax, shrink=0.9, pad=0.08, ticks=ticks)
        cb.ax.set_yticklabels([fmt % v for v in ticks])
        cb.set_label('C (mg/L)')
        ax.set_xlim(x0, NX * DX)
        ax.set_ylim(0, NY * DY)
        ax.set_aspect('equal')
        ax.set_xticks([34, 37, 40])
        ax.set_yticks([0, 10, 20])
        ax.set_xlabel('x (m)')
        ax.set_title(title, fontsize=9)
        F.note(ax, 0.0, -0.17, T('水深 1 mm 超のセル %d:\n%.4f〜%.4f' % (wet.sum(), cc[wet].min(), cc[wet].max()),
                                 '%d cells deeper than 1 mm:\n%.4f–%.4f' % (wet.sum(), cc[wet].min(), cc[wet].max())),
               ha='left', va='top', fontsize=7.5, transform=ax.transAxes)
    d.set_ylabel('y (m)')
    F.save(fig, 'gwseep.webp')


if __name__ == '__main__':
    setup()
    result()
