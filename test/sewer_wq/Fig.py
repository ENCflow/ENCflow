#!/usr/bin/env python3
"""test/sewer_wq の図: 下水の噴出と大腸菌の広がり(水質 × 管路連続体層)の回帰。

  python3 Fig.py        → figs/setup.webp(配置)・figs/sewer_wq.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param.txt・data_sewer/*.txt)から描く。結果図は ./Run.sh の結果(result/ の Log.txt・
wq.csv・Hgc・H・プローブ)を読み、reference(reference/Log.txt・wq.csv)を白抜きの印で重ねる。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

RES = os.path.join(HERE, 'result')
REF = os.path.join(HERE, 'reference')
DATA = os.path.join(HERE, 'data_sewer')


def nml_all(key):
    """param.txt の `key = 値` の値(注釈を除いた全出現)。"""
    out = []
    with open(os.path.join(HERE, 'param.txt'), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*(.+)$' % re.escape(key), line.split('!')[0])
            if m:
                out.append(m.group(1).strip())
    return out


def num(key):
    return float(nml_all(key)[0].strip('\'"'))


DX, DY = num('dx'), num('dy')
DT = num('dt')
CONC, K20 = num('wq_gwc_conc'), num('wq_k20')
PRVAL = np.array([[float(v) for v in s.split(',')] for s in nml_all(r'prval(:,1)') + nml_all(r'prval(:,2)')
                  + nml_all(r'prval(:,3)')])                       # (分, mm/h)
PROBES = [tuple(int(v) for v in s.split(',')) for s in nml_all('pbxy(:,1)') + nml_all('pbxy(:,2)')
          + nml_all('pbxy(:,3)')]                                  # (ix, iy)。iy は北の端からの行
Z = np.loadtxt(os.path.join(DATA, 'z.txt'))
CAP = np.loadtxt(os.path.join(DATA, 'cap_T.txt'))
BOT = np.loadtxt(os.path.join(DATA, 'bot_T.txt'))
SY = np.loadtxt(os.path.join(DATA, 'sy_T.txt'))
SLOT = np.loadtxt(os.path.join(DATA, 'slot_T.txt'))
INLET = np.loadtxt(os.path.join(DATA, 'inlet.txt'))
NY, NX = Z.shape
LX, LY = NX * DX, NY * DY
TRUNK = CAP > CAP.min() * 1.5                     # 幹線のセル(容量の大きいセル)
JT = int(np.argmax(TRUNK.sum(axis=1)))            # 幹線の行(ファイルの行の番号)
EXT = [0, LX, 0, LY]


def rain_cum(t):
    """保持される雨の積算 (m)。更新(dt_prupdate = 1 分)ごとに、更新の最初のステップの終わりの時刻の
    強度を 1 分間保つ(降水の参照時刻はステップの終わり)。"""
    edges = np.arange(0.0, max(t) + 60.0, 60.0)
    rate = np.interp((edges + DT) / 60.0, PRVAL[:, 0], PRVAL[:, 1]) / 1000.0 / 3600.0
    cum = np.concatenate([[0.0], np.cumsum(rate * 60.0)])
    return np.interp(t, np.concatenate([edges, [edges[-1] + 60.0]]), cum)


def hms(s):
    h, m, sec = s.split(':')
    return int(h) * 3600 + int(m) * 60 + float(sec)


def read_log(d):
    rows = []
    with open(os.path.join(d, 'Log.txt')) as f:
        for line in f:
            if line.startswith('time'):
                continue
            c = line.split()
            rows.append([hms(c[0]), float(c[2]), float(c[3]), float(c[4])])
    return np.array(rows)


def read_wq(d):
    with open(os.path.join(d, 'wq.csv')) as f:
        names = [s.strip() for s in f.readline().split(',')]
    a = np.loadtxt(os.path.join(d, 'wq.csv'), delimiter=',', skiprows=1)
    return {n: a[:, i] for i, n in enumerate(names)}


def read_probe(k):
    with open(os.path.join(RES, 'probes', 'probe%04d.csv' % k)) as f:
        lines = f.readlines()
    head = [s.strip() for s in lines[[i for i, ln in enumerate(lines) if ln.startswith('# t(hour)')][0]][1:].split(',')]
    a = np.array([[float(v) for v in ln.split(',')] for ln in lines if not ln.startswith('#')])
    return {n: a[:, i] for i, n in enumerate(head)}


def head_of(hgc):
    """管路の水頭(セル別の折れ線)。"""
    return np.where(hgc <= CAP, BOT + hgc / SY, BOT + CAP / SY + (hgc - CAP) / SLOT)


def xy(ix, iy):
    return (ix - 0.5) * DX, LY - (iy - 0.5) * DY


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1.0], width_ratios=[1.75, 1.0], hspace=0.42, wspace=0.16)
    a = fig.add_subplot(gs[0, 0])
    c = fig.add_subplot(gs[0, 1])
    b = fig.add_subplot(gs[1, :])

    # (a) 平面: 地盤の等高線、幹線、幹線の末端の枡、計測点、壁
    F.rect(a, 0, 0, LX, LY, F.GROUND, zorder=0)
    F.cellgrid(a, 0, LX, 0, LY, DX, DY, color='white', lw=0.4)
    xc = (np.arange(NX) + 0.5) * DX
    yc = LY - (np.arange(NY) + 0.5) * DY
    cs = a.contour(xc, yc, Z, levels=[6.5, 7.0, 7.5], colors=F.GROUND_LINE, linewidths=0.8, linestyles=[(0, (4, 2))])
    for lev in cs.levels:
        F.label(a, np.interp(-lev, -Z[0], xc), LY - 8, 'z = %.1f m' % lev, ha='center', va='top', color=F.TEXT2,
                fontsize=7)
    yt = LY - (JT + 0.5) * DY
    it = np.where(TRUNK[JT])[0]
    a.plot([it[0] * DX, (it[-1] + 1) * DX], [yt, yt], color=F.WATER_LINE, lw=4.0, solid_capstyle='butt', zorder=3,
           label=T('幹線(D = 1.0 m、管底 z − 5 m)', 'trunk main (D = 1.0 m, bottom z − 5 m)'))
    for (j, i) in np.argwhere(INLET > INLET.min() * 1.5):
        a.plot([(i + 0.5) * DX], [LY - (j + 0.5) * DY], marker='s', ms=9, mfc='none', mec=F.WALL, mew=1.4, ls='none',
               zorder=4)
    a.plot([], [], marker='s', ms=8, mfc='none', mec=F.WALL, mew=1.4, ls='none',
           label=T('幹線の末端の枡 10 個(吐口の代わり)', '10 inlets at the end of the trunk (instead of an outfall)'))
    a.plot([], [], marker='s', ms=8, mfc=F.GROUND, mec='white', ls='none',
           label=T('全セル: 枝管(D = 0.4 m、管底 z − 2 m)と枡 1 個', 'every cell: branch pipes (D = 0.4 m, bottom z − 2 m), 1 inlet'))
    names = [T('1 幹線の末端', '1 trunk end'), T('2 幹線の中間', '2 trunk middle'),
             T('3 幹線から遠い枝管', '3 branches far from the trunk')]
    offs = [(-6, -9, 'right', 'top'), (4, -9, 'left', 'top'), (4, 5, 'left', 'bottom')]
    for (ix, iy), nm, (ox, oy, ha, va) in zip(PROBES, names, offs):
        px, py = xy(ix, iy)
        F.probe(a, px, py)
        F.label(a, px + ox, py + oy, nm, ha=ha, va=va)
    F.rect(a, 0, 0, LX, LY, 'none', ec=F.WALL, lw=2.2, zorder=6)
    F.dim(a, (0, -13), (LX, -13), T('%g m(%d セル、Δx = %g m)' % (LX, NX, DX), '%g m (%d cells, Δx = %g m)' % (LX, NX, DX)))
    F.dim(a, (LX + 13, 0), (LX + 13, LY), T('%g m(%d セル)' % (LY, NY), '%g m (%d cells)' % (LY, NY)), rotation=90)
    F.note(a, 4, LY + 4, T('壁(四周)', 'walls (all sides)'), va='bottom')
    a.set_xlim(-4, LX + 22)
    a.set_ylim(-24, LY + 16)
    a.set_aspect('equal')
    a.set_xticks([])
    a.set_yticks([])
    for s in a.spines.values():
        s.set_visible(False)
    a.legend(loc='upper left', bbox_to_anchor=(0.0, 0.0), ncol=1, fontsize=7.5)
    a.set_title(T('(a) 平面。東へ下る一様な斜面(勾配 0.005)', '(a) Plan. A uniform slope down to the east (0.005)'))

    # (c) 降雨
    edges = np.arange(0.0, 3600.0, 60.0)
    rate = np.interp((edges + DT) / 60.0, PRVAL[:, 0], PRVAL[:, 1])
    c.step(np.concatenate([edges / 60.0, [60.0]]), np.concatenate([rate, [rate[-1]]]), where='post',
           color=F.SERIES[0], lw=1.4)
    total = rain_cum(np.array([3600.0]))[0] * 1000.0
    F.note(c, 33, 80, T('積算 %.2f mm\n(平均の管路の容量\n %.1f mm)' % (total, CAP.mean() * 1000.0),
                        'total %.2f mm\n(mean pipe capacity\n %.1f mm)' % (total, CAP.mean() * 1000.0)), ha='left', va='center')
    c.set_xlim(0, 60)
    c.set_ylim(0, 115)
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    c.set_ylabel(T('雨量強度 (mm/h)', 'rainfall (mm/h)'))
    F.grid(c)
    c.set_title(T('(b) 一様な雨(0〜30 分に 100 mm/h)', '(b) Uniform rain (100 mm/h for 0–30 min)'))

    # (b) 幹線の行の縦断
    zr = Z[JT]
    zlo = 0.5
    xs, zs = F.steps(xc, zr)
    b.fill_between(xs, zlo, zs, color=F.GROUND, lw=0, zorder=1)
    b.plot(xs, zs, color=F.GROUND_LINE, lw=0.9, zorder=3)
    F.label(b, 30, zr[3] + 0.15, T('地盤', 'ground'), ha='left', va='bottom')
    tr = TRUNK[JT]
    D_T = (CAP[JT][tr] / SY[JT][tr]).max()
    xsb, bsb = F.steps(xc[tr], BOT[JT][tr])
    b.fill_between(xsb, bsb, bsb + D_T, color='white', lw=0, zorder=2)
    b.plot(xsb, bsb, color=F.WATER_LINE, lw=1.0, zorder=3)
    b.plot(xsb, bsb + D_T, color=F.WATER_LINE, lw=1.0, zorder=3)
    F.label(b, 150, np.interp(150, xc, BOT[JT]) + D_T / 2,
            T('幹線(管底 z − 5 m、高さ 1.0 m)', 'trunk main (bottom z − 5 m, height 1.0 m)'), ha='center', va='center',
            color=F.WATER_LINE)
    D_B = (CAP[0] / SY[0]).max()
    xsr, bsr = F.steps(xc, BOT[0])
    b.plot(xsr, bsr, color=F.SERIES[1], lw=1.0, ls=(0, (4, 2)), zorder=3)
    b.plot(xsr, bsr + D_B, color=F.SERIES[1], lw=1.0, ls=(0, (4, 2)), zorder=3)
    F.label(b, 250, np.interp(250, xc, BOT[0]) + D_B / 2,
            T('ほかの行の枝管(管底 z − 2 m、高さ 0.4 m)', 'branches in the other rows (bottom z − 2 m, height 0.4 m)'),
            ha='center', va='center', color=F.SERIES[1])
    xe = (it[-1] + 0.5) * DX
    b.plot([xe, xe], [BOT[JT][it[-1]] + D_T, zr[it[-1]]], color=F.WALL, lw=1.2, zorder=4)
    F.label(b, xe - 3, zr[it[-1]] + 0.15, T('枡 10 個', '10 inlets'), ha='right', va='bottom')
    F.note(b, 396, 0.65, T('管路は最初は空。枡は全セルにある(図は幹線の末端の枡だけ)',
                           'Pipes start empty. Every cell has an inlet (only the end of the trunk is drawn)'),
           ha='right', va='bottom')
    b.set_xlim(0, LX)
    b.set_ylim(zlo, 8.6)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    F.grid(b)
    b.set_title(T('(c) 幹線の行(y = %g m)の縦断。容量・貯留係数・管底はセル別のマップ' % yt,
                  '(c) Profile along the trunk row (y = %g m). Capacity, storage coefficients and bottom are cell maps' % yt))
    F.save(fig, 'setup.webp')


def result():
    lg, lr = read_log(RES), read_log(REF)
    wq, wr = read_wq(RES), read_wq(REF)
    tm = wq['time_s'] / 60.0
    fig, ax = F.figure(2, 3, width=11.0, height=7.6, gridspec_kw=dict(hspace=0.48, wspace=0.36))
    a, b, c = ax[0]
    d, e, f = ax[1]

    # (a) 水収支
    tt = np.linspace(0, 3600, 361)
    a.plot(tt / 60, rain_cum(tt) * 1000, color=F.THEORY, lw=1.0, label=T('雨の積算', 'cumulative rain'))
    a.axhline(CAP.mean() * 1000, color=F.TEXT2, lw=0.7, ls=(0, (1, 2)))
    F.note(a, 12.5, CAP.mean() * 1000 + 0.6, T('平均の管路の容量 %.1f mm' % (CAP.mean() * 1000),
                                               'mean pipe capacity %.1f mm' % (CAP.mean() * 1000)), ha='left', va='bottom')
    for k, (lab, mk) in enumerate(((T('地表 S_surf', 'surface S_surf'), 'o'), (T('管路 S_grnd', 'pipes S_grnd'), 's'),
                                   (T('合計 S_total', 'total S_total'), '^'))):
        a.plot(lg[:, 0] / 60, lg[:, k + 1] * 1000, mk, ms=4, color=F.SERIES[k], label=lab)
        a.plot(lr[:, 0] / 60, lr[:, k + 1] * 1000, mk, ms=8, mfc='none', mew=0.8, color=F.SERIES[k])
    a.plot([], [], 'o', ms=8, mfc='none', mew=0.8, color=F.TEXT2, label='reference')
    a.set_xlim(0, 60)
    a.set_ylim(-2, 57)
    a.set_xlabel(T('時刻 (分)', 'time (min)'))
    a.set_ylabel(T('領域平均の水深 (mm)', 'domain-mean depth (mm)'))
    a.legend(loc='upper left', fontsize=7)
    F.grid(a)
    a.set_title(T('(a) 水収支(Log.txt)', '(a) Water balance (Log.txt)'))

    # (b) 物質の台帳
    sc = 1e6
    cols = (('in_gwc_g', T('噴出 in_gwc', 'spouted in_gwc')), ('to_gwc_g', T('枡へ戻る to_gwc', 'back into inlets to_gwc')),
            ('decay_g', T('死滅 decay', 'die-off decay')), ('mass_surface_g', T('地表に残る mass_surface', 'on the surface mass_surface')))
    sel = slice(None, None, 5)
    for k, (n, lab) in enumerate(cols):
        b.plot(tm, wq[n] / sc, color=F.SERIES[k], lw=1.3, label=lab)
        b.plot(tm[sel], wr[n][sel] / sc, 'o', ms=5, mfc='none', mew=0.7, color=F.SERIES[k])
    b.plot([], [], 'o', ms=5, mfc='none', mew=0.7, color=F.TEXT2, label=T('reference(5 分ごと)', 'reference (every 5 min)'))
    b.set_xlim(0, 60)
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel(T('質量 (10⁶ 単位。1 単位 = 10⁶ CFU)', 'mass (10⁶ units; 1 unit = 10⁶ CFU)'))
    b.legend(loc='center right', fontsize=7)
    F.grid(b)
    b.set_title(T('(b) 物質の台帳(wq.csv)', '(b) Mass ledger (wq.csv)'))

    # (c) 台帳の閉合の残差と、印字 8 桁の丸めの幅
    res = wq['in_gwc_g'] - wq['to_gwc_g'] - wq['decay_g'] - wq['mass_surface_g']

    def halfq(v):
        v = np.abs(v)
        return np.where(v > 0, 0.5 * 10.0 ** (np.floor(np.log10(np.where(v > 0, v, 1.0))) - 7), 0.0)

    bound = (halfq(wq['in_gwc_g']) + halfq(wq['to_gwc_g']) + halfq(wq['decay_g']) + halfq(wq['mass_surface_g']))
    c.fill_between(tm, -bound, bound, color=F.BAND, lw=0, label=T('4 列の印字(8 桁)の丸めの和', 'sum of the print rounding (8 digits) of 4 columns'))
    c.plot(tm, res, 'o-', ms=2.5, lw=0.8, color=F.SERIES[0], label='in − to − decay − surface')
    c.axhline(0, color=F.THEORY, lw=0.8)
    c.set_xlim(0, 60)
    c.set_ylim(-1.6, 1.6)
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    c.set_ylabel(T('残差 (単位)', 'residual (units)'))
    c.legend(loc='lower left', fontsize=7)
    F.grid(c)
    c.set_title(T('(c) 台帳の閉合(判定しない)', '(c) Ledger closure (not judged)'))

    # (d) 管路の水頭の縦断(30・60 分)
    xc = (np.arange(NX) + 0.5) * DX
    zr = Z[JT]
    xs, zs = F.steps(xc, zr)
    d.fill_between(xs, 1.5, zs, color=F.GROUND, lw=0, zorder=1)
    d.plot(xs, zs, color=F.GROUND_LINE, lw=0.9, zorder=3)
    h60 = np.loadtxt(os.path.join(RES, 'H0002.txt'))
    xw, hw = F.steps(xc, h60[JT])
    d.fill_between(xw, zs, zs + hw, where=hw > 1e-4, color=F.WATER, lw=0, zorder=2)
    tr = TRUNK[JT]
    xsb, bsb = F.steps(xc[tr], (BOT + CAP / SY)[JT][tr])
    d.plot(xsb, bsb, color=F.TEXT2, lw=0.8, zorder=3)
    xsr, bsr = F.steps(xc, (BOT + CAP / SY)[0])
    d.plot(xsr, bsr, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)), zorder=3)
    F.note(d, 60, np.interp(60, xc, (BOT + CAP / SY)[JT]) + 0.12, T('幹線の管頂', 'trunk crown'), ha='left', va='bottom')
    F.note(d, 250, np.interp(250, xc, (BOT + CAP / SY)[0]) + 0.12, T('枝管の管頂', 'branch crown'), ha='left', va='bottom')
    F.note(d, 396, 8.3, T('幹線の行と枝管の行の\n水頭の差は 2 cm 以下', 'trunk and branch rows\ndiffer by 2 cm or less'),
           ha='right', va='top')
    F.label(d, 12, zr[1] + 0.1, T('地盤', 'ground'), ha='left', va='bottom')
    for k, (fn, lab) in enumerate((('Hgc0001.txt', T('30 分', '30 min')), ('Hgc0002.txt', T('60 分', '60 min')))):
        hd = head_of(np.loadtxt(os.path.join(RES, fn)))
        d.plot(xc[tr], hd[JT][tr], color=F.SERIES[k], lw=1.5, zorder=5, label=T('%s 幹線の行' % lab, '%s trunk row' % lab))
        d.plot(xc, hd[0], color=F.SERIES[k], lw=0, marker='o', ms=2.5, zorder=5,
               label=T('%s 枝管の行(北の端)' % lab, '%s branch row (north edge)' % lab))
    d.set_xlim(0, LX)
    d.set_ylim(1.5, 8.4)
    d.set_xlabel('x (m)')
    d.set_ylabel(T('標高 (m)', 'elevation (m)'))
    d.legend(loc='lower left', fontsize=6.5, ncol=1)
    F.grid(d)
    d.set_title(T('(d) 管路の水頭の縦断と 60 分の水', '(d) Pipe head along x and water at 60 min'))

    # (e) 60 分の濃度
    c60 = np.loadtxt(os.path.join(RES, 'C0002.txt'))
    im = e.imshow(np.where(c60 > 0, c60, np.nan), extent=EXT, cmap='Oranges', vmin=0, vmax=CONC,
                  interpolation='nearest', aspect='equal', zorder=1)
    cb = fig.colorbar(im, ax=e, orientation='horizontal', fraction=0.06, pad=0.2)
    cb.set_label(T('濃度 C (単位/m³)', 'concentration C (units/m³)'))
    for k, (ix, iy) in enumerate(PROBES):
        px, py = xy(ix, iy)
        F.probe(e, px, py, str(k + 1), va='bottom' if k != 0 else 'top', ha='left' if k != 0 else 'right')
    e.set_xlim(0, LX)
    e.set_ylim(0, LY)
    e.set_xlabel('x (m)')
    e.set_ylabel('y (m)')
    e.set_title(T('(e) 60 分の濃度(白は C = 0)', '(e) C at 60 min (white: C = 0)'))

    # (f) 計測点の濃度
    for k in range(len(PROBES)):
        p = read_probe(k + 1)
        f.plot(p['t(min)'], p['C(mg/L)'], color=F.SERIES[k], lw=1.3, label=T('計測点 %d' % (k + 1), 'probe %d' % (k + 1)))
    f.axhline(CONC, color=F.TEXT2, lw=0.7, ls=(0, (1, 2)))
    F.note(f, 59, CONC * 1.02, T('噴出する水の濃度 wq_gwc_conc', 'spouted water, wq_gwc_conc'), ha='right', va='bottom')
    F.note(f, 30, 1500, T('計測点 2・3 は 0 のまま', 'probes 2 and 3 stay at 0'), ha='center', va='bottom')
    f.set_xlim(0, 60)
    f.set_ylim(-300, CONC * 1.12)
    f.set_xlabel(T('時刻 (分)', 'time (min)'))
    f.set_ylabel(T('濃度 C (単位/m³)', 'concentration C (units/m³)'))
    f.legend(loc='center right', fontsize=7)
    F.grid(f)
    f.set_title(T('(f) 計測点の濃度', '(f) Concentration at the probes'))
    F.save(fig, 'sewer_wq.webp')
    i0 = int(np.argmax(wq['in_gwc_g'] > 0))
    print('first spout row t = %g s; end: in_gwc %.4e to_gwc %.4e decay %.4e surface %.4e residual %.3f (max |res| %.3f, '
          'bound %.3f); rain %.5f mm, S_total %.5f mm; max|Log-ref| %.1e, max|wq-ref| %.1e' % (
              wq['time_s'][i0], wq['in_gwc_g'][-1], wq['to_gwc_g'][-1], wq['decay_g'][-1], wq['mass_surface_g'][-1],
              res[-1], np.abs(res).max(), bound.max(), rain_cum(np.array([3600.0]))[0] * 1000, lg[-1, 3] * 1000,
              np.abs(lg - lr).max(), max(np.abs(wq[n] - wr[n]).max() for n in wq)))


if __name__ == '__main__':
    setup()
    result()
