#!/usr/bin/env python3
"""test/damwq の図: ダム(完全混合)とため池の水質の台帳。

  python3 Fig.py        → figs/setup.webp(配置)・figs/damwq.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param.txt・data_damwq/z.txt・rscap.txt)から描く。結果図は ./Run.sh の結果
(result/wq.csv・result/dams/dam0001.csv・result/H0002.txt・C0002.txt)を読み、検定
(Check_damwq.py)と同じ量(最後の行の閉合、最後の濃度の出力の C > 0 のセル)と、解析値
(放流 = C0·Q0·t、ダムの質量 = C0·V、ため池 = C0 × 容量)を描く。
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


def read_param(path):
    """param.txt から図に要る値を読む(コメントを除く)。"""
    txt = '\n'.join(line.split('!')[0] for line in open(path, encoding='utf-8'))
    num = lambda key: float(re.search(r'\b%s\s*=\s*([-0-9.eE+]+)' % re.escape(key), txt).group(1))
    cells = lambda key: [(int(i), int(j)) for i, j in
                         re.findall(r'\b%s\(:,\d+,1\)\s*=\s*(\d+)\s*,\s*(\d+)' % key, txt)]
    hv = [(float(a), float(b)) for a, b in re.findall(r'dam_hv\(:,\d+,1\)\s*=\s*([-0-9.]+)\s*,\s*([-0-9.]+)', txt)]
    return dict(C0=num('wq_c0'), H0=num('h0'), Q0=num('dam_q0(1)'), DX=num('dx'), DY=num('dy'),
                TT=num('tt'), DD=0.001, cap=cells('dam_in_cell'), out=cells('dam_out_cell'), hv=hv)


P = read_param(os.path.join(HERE, 'param.txt'))
C0, H0, Q0, DX, DY, DD = P['C0'], P['H0'], P['Q0'], P['DX'], P['DY'], P['DD']
Z = np.loadtxt(os.path.join(HERE, 'data_damwq', 'z.txt'))       # (ny, nx)、1 行目が j = 1(北)
RS = np.loadtxt(os.path.join(HERE, 'data_damwq', 'rscap.txt'))
NY, NX = Z.shape
ICAP = P['cap'][0][0]                    # 捕捉列の i(全行)
IREL, JREL = P['out'][0]                 # 放流セル
ZC = Z[0, ICAP - 1]                      # 捕捉列の地盤高(ダムの最低水位)
M0 = C0 * H0 * NX * NY * DX * DY         # 初期の総質量 (g)
M_RS = C0 * RS.sum() * DX * DY           # ため池の容量ぶんの質量 (g)
LOW = Z[:, ICAP:]                        # 捕捉列より東の低い端
V_LAKE = np.clip(ZC - LOW, 0, None).sum() * DX * DY        # 捕捉列の地盤までの容量 (m3)
T_FILL = (V_LAKE - H0 * LOW.size * DX * DY) / Q0           # 放流で満ちる時刻 (s)
PJ = np.where(RS.any(axis=1))[0] + 1     # ため池の行(1 始まり)
PI = np.where(RS.any(axis=0))[0] + 1     # ため池の列


def read_wq():
    names = open(os.path.join(HERE, 'result', 'wq.csv')).readline().strip().split(',')
    a = np.loadtxt(os.path.join(HERE, 'result', 'wq.csv'), delimiter=',', skiprows=1)
    return {n: a[:, k] for k, n in enumerate(names)}


def read_dam():
    a = np.loadtxt(os.path.join(HERE, 'result', 'dams', 'dam0001.csv'), delimiter=',', comments='#')
    return dict(t=a[:, 1] * 60.0, H=a[:, 2], V=a[:, 3], Qin=a[:, 4], Qout=a[:, 5])


def ytop(j):
    """行 j(1 始まり、北から)の上端の y(南端が 0)。"""
    return (NY - j + 1) * DY


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.95], width_ratios=[1.25, 1.0], hspace=0.42, wspace=0.16)
    a = fig.add_subplot(gs[0, 0])
    c = fig.add_subplot(gs[0, 1])
    b = fig.add_subplot(gs[1, :])

    # (a) 平面(北が上。セルは 1 m)
    F.rect(a, 0, 0, NX * DX, NY * DY, F.GROUND)
    F.rect(a, ICAP * DX, 0, (NX - ICAP) * DX, NY * DY, F.WATER, alpha=0.55)
    F.rect(a, (ICAP - 1) * DX, 0, DX, NY * DY, F.WINDOW, ec=F.WALL, lw=0.8, hatch='////', zorder=2)
    F.rect(a, (PI[0] - 1) * DX, NY * DY - PJ[-1] * DY, len(PI) * DX, len(PJ) * DY, F.WATER, ec=F.WATER_LINE,
           lw=1.0, zorder=2)
    a.plot([0, NX * DX, NX * DX, 0, 0], [0, 0, NY * DY, NY * DY, 0], color=F.WALL, lw=2.4, zorder=6)
    xr, yr = (IREL - 0.5) * DX, ytop(JREL) - 0.5 * DY
    a.annotate('', xy=(xr, yr), xytext=((ICAP - 0.5) * DX, yr + 4.0),
               arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.4, connectionstyle='arc3,rad=-0.35',
                               mutation_scale=10), zorder=7)
    F.probe(a, xr, yr)
    F.label(a, 31.2, yr + 5.6, T('放流 Q0 = %.0f L/s\n→ セル (%d, %d)' % (Q0 * 1e3, IREL, JREL),
                                 'release Q0 = %.0f L/s\n→ cell (%d, %d)' % (Q0 * 1e3, IREL, JREL)),
            ha='center', va='bottom')
    F.label(a, (ICAP - 0.5) * DX, -1.2, T('捕捉列 i = %d(z = %.1f m)' % (ICAP, ZC),
                                          'capture column i = %d (z = %.1f m)' % (ICAP, ZC)),
            ha='center', va='top')
    F.label(a, (NX + ICAP) / 2 * DX, 5.0, T('低い\n端', 'low\nend'), ha='center', va='center')
    F.label(a, (PI[0] + PI[-1] - 1) / 2 * DX, ytop(PJ[0]) + 0.5,
            T('ため池 %d セル(容量 %.2f m)' % (RS.astype(bool).sum(), RS.max()),
              'pond, %d cells (capacity %.2f m)' % (RS.astype(bool).sum(), RS.max())), ha='center', va='bottom')
    F.arrow(a, (3.0, 17.0), (11.0, 17.0), color=F.TEXT2, lw=1.0)
    F.note(a, 3.0, 17.6, T('勾配 0.1 で東へ下る', 'downslope to the east, 0.1'), ha='left', va='bottom')
    F.label(a, 1.0, 2.6, T('全セルに水深 %.2f m、C0 = %.0f mg/L\n(総質量 %.0f g)。四周は壁'
                           % (H0, C0, M0),
                           'h = %.2f m, C0 = %.0f mg/L on every cell\n(%.0f g in all). Walls on all sides'
                           % (H0, C0, M0)), ha='left', va='center')
    for i in (1, 11, 21, 31, NX):
        F.note(a, (i - 0.5) * DX if i > 1 else 0.0, NY * DY + 0.4, 'z = %.1f' % Z[0, i - 1],
               ha='center' if i > 1 else 'left', va='bottom', fontsize=7)
    a.set_xlim(-0.6, NX * DX + 0.6)
    a.set_ylim(-3.6, NY * DY + 2.2)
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
    box(3.0, 5.6, 4.0, 2.1, T('地表', 'surface'), T('mass_surface\n初期 %.0f g' % M0, 'mass_surface\ninitially %.0f g' % M0))
    box(0.0, 0.3, 3.6, 2.8, T('ため池', 'pond'), T('mass_rs\nセルごとのプール\n戻り経路なし', 'mass_rs\npool of each cell\nno way back'))
    box(6.4, 0.3, 3.6, 2.8, T('ダム', 'dam'), T('mass_dam\n完全混合 M, V\n濃度 M/V', 'mass_dam\nfully mixed M, V\nconcentration M/V'))
    kw = dict(arrowstyle='-|>', color=F.FLOW, lw=1.4, mutation_scale=11)
    c.annotate('', xy=(1.8, 3.15), xytext=(3.4, 5.55), arrowprops=kw)
    c.annotate('', xy=(7.4, 3.15), xytext=(5.9, 5.55), arrowprops=kw)
    c.annotate('', xy=(6.6, 5.55), xytext=(8.6, 3.15), arrowprops=kw)
    F.label(c, 1.2, 4.55, T('to_rs\n容量まで吸収', 'to_rs\nabsorbed up\nto the capacity'), ha='center', va='center')
    F.label(c, 5.15, 4.0, T('to_dam\n捕捉列に\n届いた水', 'to_dam\nwater reaching\nthe capture\ncolumn'),
            ha='center', va='center')
    F.label(c, 9.0, 4.55, T('rel_dam\n放流 Q0\n× 濃度 M/V', 'rel_dam\nrelease Q0\n× M/V'), ha='center', va='center')
    F.note(c, 5.0, -0.2, T('閉じた領域で減衰・地下水なし:\n3 つの貯留の和が保たれる',
                          'closed domain, no decay or groundwater:\nthe sum of the three stores is kept'),
           ha='center', va='top')
    c.set_xlim(-0.2, 10.4)
    c.set_ylim(-1.5, 8.0)
    c.axis('off')
    c.set_title(T('(c) 物質の経路(台帳 wq.csv の列)', '(c) Paths of the mass (columns of wq.csv)'))

    # (b) 縦断(行 j = JREL)。下流の端は拡大して重ねる
    xc = (np.arange(NX) + 0.5) * DX
    zb = Z[JREL - 1, :]
    eta = zb + H0
    rsj = RS[JREL - 1, :]
    zmin = F.section(b, xc, zb, eta, zmin=-0.35)
    for i in np.where(rsj > 0)[0]:
        F.rect(b, i * DX, zb[i] - 0.45, DX, 0.45, F.WATER, ec=F.WATER_LINE, lw=0.6, zorder=3.6)
    F.label(b, (PI[0] - 1) * DX - 0.4, zb[PI[0] - 1] - 0.3,
            T('ため池の容量\n(地盤の下の貯留として描く)', 'pond capacity\n(drawn as storage below the ground)'),
            ha='right', va='center')
    F.rect(b, (ICAP - 1) * DX, zmin, DX, zb[ICAP - 1] - zmin, F.WINDOW, ec=F.WALL, lw=0.8, hatch='////', zorder=3.7)
    b.plot([ICAP * DX, NX * DX], [ZC, ZC], color=F.WATER_LINE, lw=1.0, ls=(0, (4, 2)), zorder=5)
    F.label(b, 39.6, 1.55,
            T('破線: 捕捉列の地盤 z = %.1f m。低い端がここまで満ちると、\n水が捕捉列に触れてダムへ戻る(循環)。'
              '低い端の容量 %.0f m³\n− 初めの水 %.0f m³ → 放流 %.0f L/s で約 %.0f 分'
              % (ZC, V_LAKE, H0 * LOW.size * DX * DY, Q0 * 1e3, T_FILL / 60),
              'dashed: capture ground z = %.1f m. When the low end fills to it,\nits water touches the capture column '
              'and returns to the dam\n(recirculation): capacity %.0f m³ − initial %.0f m³ at %.0f L/s → about %.0f min'
              % (ZC, V_LAKE, H0 * LOW.size * DX * DY, Q0 * 1e3, T_FILL / 60)), ha='right', va='bottom')
    b.annotate('', xy=(38.0, 0.47), xytext=(38.0, 1.5),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8, mutation_scale=8))
    F.label(b, (ICAP - 0.5) * DX, -0.17, T('捕捉列', 'capture'), ha='center', va='center')
    F.label(b, 21.5, 3.75, T('初期水深 %.2f m(全域。この縮尺では線)' % H0,
                             'initial depth %.2f m everywhere (a line at this scale)' % H0), ha='left', va='bottom')
    b.annotate('', xy=(19.5, zb[19] + 0.08), xytext=(22.0, 3.7),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8, mutation_scale=8))
    b.set_xlim(0, NX * DX)
    b.set_ylim(zmin, 4.3)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('高さ (m)', 'elevation (m)'))
    b.set_title(T('(b) 縦断(行 j = %d)' % JREL, '(b) Long section (row j = %d)' % JREL))
    F.grid(b, axis='y')
    F.save(fig, 'setup.webp')


def result():
    w = read_wq()
    d = read_dam()
    t = w['time_s'] / 60.0
    fig, ax = F.figure(2, 2, width=11.0, height=7.6, gridspec_kw=dict(hspace=0.42, wspace=0.24))
    a, b, c, e = ax[0, 0], ax[0, 1], ax[1, 0], ax[1, 1]
    tf = T_FILL / 60.0

    # (a) 貯留の質量
    tot = w['mass_surface_g'] + w['mass_dam_g'] + w['mass_rs_g']
    a.axhline(M0, color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    a.plot(t, w['mass_surface_g'], color=F.SERIES[0], lw=1.4, marker='o', ms=4, label=T('地表 mass_surface', 'surface mass_surface'))
    a.plot(t, w['mass_dam_g'], color=F.SERIES[1], lw=1.4, marker='o', ms=4, label=T('ダム mass_dam', 'dam mass_dam'))
    a.plot(t, w['mass_rs_g'], color=F.SERIES[2], lw=1.4, marker='o', ms=4, label=T('ため池 mass_rs', 'pond mass_rs'))
    a.plot(t, tot, color=F.SERIES[3], lw=0, marker='s', ms=5, mfc='none', label=T('3 つの和', 'sum of the three'))
    a.plot(d['t'] / 60.0, C0 * d['V'], color=F.THEORY, lw=0, marker='x', ms=6,
           label=T('C0 × V(dam0001.csv)', 'C0 × V (dam0001.csv)'))
    F.note(a, 72, M0 - 120, T('初期の総質量 %.0f g' % M0, 'initial total %.0f g' % M0), ha='center', va='top')
    a.axvline(tf, color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    F.note(a, tf + 1.0, 3250, T('%.0f 分: 低い端が満ち、\n循環が始まる' % tf, '%.0f min: the low end\nis full; recirculation' % tf),
           ha='left', va='center')
    a.set_xlim(-2, 92)
    a.set_ylim(-150, 5300)
    a.set_xticks(range(0, 91, 15))
    a.set_xlabel(T('時刻 (分)', 'time (min)'))
    a.set_ylabel(T('質量 (g)', 'mass (g)'))
    a.set_title(T('(a) 貯留の質量(破線: 初期の総質量)', '(a) Mass in each store (dashed: initial total)'))
    a.legend(loc='upper center', ncol=2, columnspacing=1.0, handlelength=1.6)
    F.grid(a)

    # (b) 累積の移動量
    b.plot(t, w['to_dam_g'], color=F.SERIES[0], lw=1.4, marker='o', ms=4, label=T('捕捉 to_dam', 'capture to_dam'))
    b.plot(t, w['rel_dam_g'], color=F.SERIES[1], lw=1.4, marker='o', ms=4, label=T('放流 rel_dam', 'release rel_dam'))
    b.plot(t, w['to_rs_g'], color=F.SERIES[2], lw=1.4, marker='o', ms=4, label=T('ため池 to_rs', 'pond to_rs'))
    tt = np.linspace(0, P['TT'], 50)
    b.plot(tt / 60.0, C0 * Q0 * tt, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('C0·Q0·t', 'C0·Q0·t'))
    b.plot([10, 90], [M_RS, M_RS], color=F.THEORY, lw=1.0, ls=(0, (1, 1.5)),
           label=T('C0 × ため池の容量 = %.0f g' % M_RS, 'C0 × pond capacity = %.0f g' % M_RS))
    b.axvline(tf, color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    F.note(b, 12.0, w['to_dam_g'][1] - 150, T('最初の出水(10 分まで)', 'first flood (by 10 min)'), ha='left', va='top')
    F.note(b, 76, 4800, T('循環: 放流と同じ\n5 L/s で戻る', 'recirculation: returns\nat the release 5 L/s'),
           ha='right', va='bottom')
    b.set_xlim(-2, 92)
    b.set_ylim(-150, 5700)
    b.set_xticks(range(0, 91, 15))
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel(T('累積の質量 (g)', 'cumulative mass (g)'))
    b.set_title(T('(b) 累積の移動量と解析値', '(b) Cumulative transfers and analytical values'))
    b.legend(loc='upper left')
    F.grid(b)

    # (c) 恒等式の残差(相対。印字の桁で 0 のものは床に置く)
    floor = 1e-12
    mdam_th = np.interp(w['time_s'], d['t'], C0 * d['V'])
    res = [(np.abs(tot - M0) / M0, T('|3 つの和 − 初期| / 初期(判定 2)', '|sum − initial| / initial (item 2)'), 'o'),
           (np.abs(w['to_dam_g'] - w['rel_dam_g'] - w['mass_dam_g']) / np.maximum(w['to_dam_g'], 1e-30),
            T('|to_dam − rel_dam − mass_dam| / to_dam(判定 2)', '|to_dam − rel_dam − mass_dam| / to_dam (item 2)'), 's'),
           (np.abs(w['rel_dam_g'] - C0 * Q0 * w['time_s']) / np.maximum(C0 * Q0 * w['time_s'], 1e-30),
            T('|rel_dam − C0·Q0·t| / C0·Q0·t', '|rel_dam − C0·Q0·t| / C0·Q0·t'), 'D'),
           (np.abs(w['mass_dam_g'] - mdam_th) / np.maximum(mdam_th, 1e-30),
            T('|mass_dam − C0·V| / C0·V', '|mass_dam − C0·V| / C0·V'), '^')]
    F.band(c, 3e-13, 1e-6, label=T('許容(相対 1e-6。判定は最後の行)', 'tolerance (relative 1e-6; the last row is judged)'))
    k0 = 1                                   # t = 0 は 0 で割るので除く
    for n, (r, name, mk) in enumerate(res):
        rr = np.where(r[k0:] < floor, floor * 10 ** (0.15 * (n - 1.5)), r[k0:])
        c.plot(t[k0:], rr, color=F.SERIES[n], lw=0, marker=mk, ms=5, mfc='white' if n >= 2 else F.SERIES[n],
               label=name)
    F.note(c, 50, floor * 3.2, T('印字の 8 桁で 0 の点は 1e-12 に置く(少しずらす)',
                                 'zero to the printed 8 digits: drawn at 1e-12 (offset slightly)'),
           ha='center', va='bottom')
    c.set_yscale('log')
    c.set_xlim(5, 95)
    c.set_ylim(3e-13, 1e-3)
    c.set_xticks(range(10, 91, 10))
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    c.set_ylabel(T('相対の残差', 'relative residual'))
    c.set_title(T('(c) 台帳の恒等式と解析値からのずれ', '(c) Residuals of the ledger identities and analytical values'))
    c.legend(loc='upper left', fontsize=7.5)
    F.grid(c, axis='y')

    # (d) 最後の出力の濃度(判定 3 は C > 0 のセル)
    h = np.loadtxt(os.path.join(HERE, 'result', 'H0002.txt'))
    cc = np.loadtxt(os.path.join(HERE, 'result', 'C0002.txt'))
    film = (h > 0) & (cc <= 0)
    e.imshow(np.where(film, 1.0, np.nan), extent=[0, NX * DX, 0, NY * DY], origin='upper',
             cmap=F.plt.matplotlib.colors.ListedColormap([F.GROUND]), vmin=0, vmax=2, interpolation='nearest')
    im = e.imshow(np.where(cc > 0, cc, np.nan), extent=[0, NX * DX, 0, NY * DY], origin='upper', cmap='viridis',
                  vmin=99.9, vmax=100.1, interpolation='nearest')
    F.rect(e, (PI[0] - 1) * DX, NY * DY - PJ[-1] * DY, len(PI) * DX, len(PJ) * DY, 'none', ec=F.WATER_LINE, lw=1.0, zorder=3)
    F.rect(e, (ICAP - 1) * DX, 0, DX, NY * DY, 'none', ec=F.WALL, lw=0.8, hatch='////', zorder=3)
    e.plot([0, NX * DX, NX * DX, 0, 0], [0, 0, NY * DY, NY * DY, 0], color=F.WALL, lw=2.0, zorder=6)
    wet = cc > 0
    F.label(e, 1.0, 3.6,
            T('灰色: 0 < h ≤ %.0f mm の薄い水(%d セル)。\n濃度を 0 と出力し、判定の外\n\n'
              'C > 0 の %d セル(低い端):\nC = %.4f〜%.4f mg/L\n許容 99.9〜100.1(色の範囲)'
              % (DD * 1e3, film.sum(), wet.sum(), cc[wet].min(), cc[wet].max()),
              'grey: thin water 0 < h ≤ %.0f mm (%d cells);\nC is written as 0, outside the judgement\n\n'
              '%d cells with C > 0 (low end):\nC = %.4f–%.4f mg/L\ntolerance 99.9–100.1 (colour range)'
              % (DD * 1e3, film.sum(), wet.sum(), cc[wet].min(), cc[wet].max())), ha='left', va='center')
    cb = fig.colorbar(im, ax=e, shrink=0.8, pad=0.02, ticks=[99.9, 99.95, 100.0, 100.05, 100.1])
    cb.ax.set_yticklabels(['99.90', '99.95', '100.00', '100.05', '100.10'])
    cb.set_label('C (mg/L)')
    e.set_xlim(0, NX * DX)
    e.set_ylim(0, NY * DY)
    e.set_aspect('equal')
    e.set_xticks([0, 10, 20, 30, 40])
    e.set_yticks([0, 10, 20])
    e.set_xlabel('x (m)')
    e.set_ylabel('y (m)')
    e.set_title(T('(d) 最後の出力(%.0f 分)の濃度(白: h = 0)' % (P['TT'] / 60), '(d) C at the last output (%.0f min; white: h = 0)' % (P['TT'] / 60)))
    F.save(fig, 'damwq.webp')


if __name__ == '__main__':
    setup()
    result()
