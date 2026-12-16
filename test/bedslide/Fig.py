#!/usr/bin/env python3
"""test/bedslide の図: 動く底層(f_bedslide)の Voellmy 速度、斜面 → 湖の突入、混合体からの引き渡し。

  python3 Fig.py        → figs/setup.webp(配置)・figs/bench.webp・figs/tsunami.webp・figs/plunge.webp
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(./Run.sh が make_init.py で作る zbench.txt・zrot.txt・z.txt・db.txt)と、make_init.py・
Check_bedslide.py の定数(ファイルを実行せずに読む)から描く。結果図は ./Run.sh の結果を読む:
- bench.webp   : 構成 1・2 の t = 1 s の底層速度 Vb(result_bench・result_rot)と、Check_bedslide.py bench と
                同じ内部のセル・同じ断面通過量(save_bench・save_rot の倍精度の z)
- tsunami.webp : 構成 3 の最後の出力(60 s)の地形変化と水面、全部の出力(5 s ごと)の時刻にわたる水面の最大
                (Check_bedslide.py tsunami (4) と同じ量。result/)
- plunge.webp  : 構成 3・4 と対照の最後の出力(60 s)の堆積(result*/)と、流れの中に残る混合体 hs(save_plunge・save_mix)
"""
import ast
import math
import os
import re
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

DEBRIS = '#c9ab7f'          # 底層・崩壊土塊(配置図)
D_DIAG = 0.5857864376       # bs_diagratio の既定(src/list_geomorph.f90。param で与えていない)


def consts(name):
    """スクリプトの最上位の定数の代入だけを、実行せずに読む(make_init.py・Check_bedslide.py は
    引数を取って動くので import できない)。"""
    out = {}
    for node in ast.parse(open(os.path.join(HERE, name), encoding='utf-8').read()).body:
        if not isinstance(node, ast.Assign):
            continue
        try:
            val = ast.literal_eval(node.value)
        except ValueError:
            continue
        for t in node.targets:
            if isinstance(t, ast.Name):
                out[t.id] = val
            elif isinstance(t, ast.Tuple) and isinstance(val, tuple):
                for n, v in zip(t.elts, val):
                    out[n.id] = v
    return out


MI = consts('make_init.py')
CK = consts('Check_bedslide.py')


def nml(pfile, key):
    """param ファイルの値(コメントを除く)。"""
    for line in open(os.path.join(HERE, pfile), encoding='utf-8'):
        m = re.match(r'\s*%s\s*=\s*([^!]+)' % key, line)
        if m:
            v = m.group(1).strip().strip("'")
            try:
                return float(v)
            except ValueError:
                return v
    raise KeyError(key)


def mat(path):
    return np.loadtxt(os.path.join(HERE, path))


def frames(rdir):
    """FILENUMBER.csv の出力の番号と時刻(9998・9999 の最後の保存は除く。Check_bedslide.py と同じ)。"""
    out = []
    for line in open(os.path.join(HERE, rdir, 'FILENUMBER.csv')):
        if line.startswith('#'):
            continue
        c = line.split(',')
        if int(c[0]) < 9000:
            out.append((int(c[0]), float(c[2])))
    return out


def last(rdir, name):
    """最後の出力の分布。"""
    return mat('%s/%s%04d.txt' % (rdir, name, frames(rdir)[-1][0]))


def read_rec(f):
    n = struct.unpack('<i', f.read(4))[0]
    p = f.read(n)
    assert struct.unpack('<i', f.read(4))[0] == n
    return p


def read_rle(f, ntot):
    n, nrun = struct.unpack('<2q', read_rec(f))
    assert n == ntot
    runs = struct.unpack('<%dq' % (2 * nrun), read_rec(f))
    raw = read_rec(f)
    packed = struct.unpack('<%dd' % (len(raw) // 8), raw)
    out = np.zeros(n)
    i = k = 0
    for r in range(nrun):
        i += runs[2 * r]
        lit = runs[2 * r + 1]
        out[i:i + lit] = packed[k:k + lit]
        i += lit
        k += lit
    return out


def load_save(sdir, nx, ny):
    """state.dat(h, z, hrs, hg, sd, hs)を倍精度で読む。行の並びは分布テキストと同じ(1 行目が北)。"""
    with open(os.path.join(HERE, sdir, 'state.dat'), 'rb') as f:
        arr = [read_rle(f, nx * ny).reshape(ny, nx) for _ in range(6)]
    return dict(zip(('h', 'z', 'hrs', 'hg', 'sd', 'hs'), arr))


V = math.sqrt(CK['XI'] * CK['BD'] * (CK['ST'] - CK['MU']))


def bench_data(cfg):
    """Check_bedslide.py bench と同じ量: 内部のセルの Vb と、断面の下流側の体積から出す通過速度。"""
    if cfg == 'bench':
        nx, ny = int(MI['NXB']), int(MI['NYB'])
    else:
        nx, ny = int(MI['NXR']), int(MI['NYR'])
    vb = mat('result_%s/Vb0001.txt' % cfg)
    z0 = mat('z%s.txt' % cfg)
    z = load_save('save_' + cfg, nx, ny)['z']
    jj, ii = np.mgrid[0:ny, 0:nx]
    x, y = ii + 0.5, jj + 0.5                      # y は 1 行目(北)から南へ増える(make_init.py と同じ)
    u = (x + y) / math.sqrt(2.0)
    margin = 5 if cfg == 'bench' else 25           # Check_bedslide.py の壁からの余白(セル)
    inner = np.minimum.reduce([ii, nx - 1 - ii, jj, ny - 1 - jj]) >= margin
    if cfg == 'bench':
        win = inner & (x >= 45.0) & (x <= 55.0)    # 断面付近(Check_bedslide.py)
        beyond = x >= CK['XS']
        lsec = ny * 1.0
    else:
        win = inner & (u >= 40.0) & (u <= 50.0)
        beyond = u >= CK['US']
        lsec = (2.0 * nx - math.sqrt(2.0) * CK['US']) * math.sqrt(2.0)
    gain = float((z - z0)[beyond].sum())
    vsec = gain / (CK['BD'] * lsec * CK['TT_BENCH'])
    return dict(nx=nx, ny=ny, vb=vb, win=win, vsec=vsec, gain=gain, lsec=lsec)


def walls(ax, w, h, lw=2.4):
    ax.plot([0, w, w, 0, 0], [0, 0, h, h, 0], color=F.WALL, lw=lw, zorder=6)


# ---------------------------------------------------------------- 配置図
def setup():
    fig = F.plt.figure(figsize=(11.0, 6.6))
    gs0 = fig.add_gridspec(2, 1, height_ratios=[0.78, 1.25], hspace=0.22)
    gt = gs0[0].subgridspec(1, 2, width_ratios=[2.05, 1.0], wspace=0.16)
    gb = gs0[1].subgridspec(1, 2, width_ratios=[1.45, 1.0], wspace=0.18)
    a = fig.add_subplot(gt[0])
    b = fig.add_subplot(gt[1])
    c = fig.add_subplot(gb[0])
    d = fig.add_subplot(gb[1])

    # (a) 構成 1: 格子に沿った一様な斜面と全域の層、断面、Vb を見る内部
    lx, ly = MI['NXB'] * MI['DXB'], MI['NYB'] * MI['DXB']
    F.rect(a, 0, 0, lx, ly, DEBRIS, zorder=1)
    F.rect(a, 45, 5, 10, ly - 10, F.WINDOW, ec=F.TEXT2, lw=0.8, zorder=3)
    for zc in (0, 10, 20, 30):
        xc = lx - zc / MI['ST']
        a.plot([xc, xc], [0, ly], color=F.GROUND_LINE, lw=0.7, zorder=2)
        F.label(a, xc + (1.0 if zc > 0 else -1.0), ly * 0.86, 'z = %g m' % zc, fontsize=7,
                ha='left' if zc > 0 else 'right')
    a.plot([CK['XS']] * 2, [-1.5, ly + 1.5], color=F.TEXT, lw=1.1, ls=(0, (4, 2)), zorder=5)
    F.label(a, CK['XS'] + 1, -4.0, T('断面 x = %g m' % CK['XS'], 'section x = %g m' % CK['XS']), ha='left',
            va='center')
    F.label(a, 50, ly / 2, T('Vb を見る\n100 セル', 'Vb window\n100 cells'), ha='center', va='center',
            fontsize=7.5)
    F.arrow(a, (10, ly / 2), (30, ly / 2), color=F.FLOW)
    F.label(a, 20, ly / 2 + 1.6, T('下り tanθ = %g' % MI['ST'], 'downslope tanθ = %g' % MI['ST']), ha='center',
            va='bottom')
    walls(a, lx, ly)
    F.dim(a, (0, ly + 4), (lx, ly + 4), T('%g m(Δx = %g m)' % (lx, MI['DXB']), '%g m (Δx = %g m)' % (lx, MI['DXB'])))
    F.dim(a, (lx + 4, 0), (lx + 4, ly), '%g m' % ly, rotation=90)
    a.set_xlim(-3, lx + 9)
    a.set_ylim(-7, ly + 7)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 構成 1: 格子に沿った斜面、全域に D = %g m の層(t = 0 で動き出す)' % MI['BD'],
                  '(a) Config. 1: grid-aligned slope, layer D = %g m everywhere (released at t = 0)' % MI['BD']))

    # (b) 構成 2: 45° 回転した斜面
    n = int(MI['NXR'])
    zr = mat('zrot.txt')
    xs = (np.arange(n) + 0.5) * MI['DXR']
    F.rect(b, 0, 0, n, n, DEBRIS, zorder=1)
    cs = b.contour(xs, n - xs, zr, levels=np.arange(4, 34, 4), colors=F.GROUND_LINE, linewidths=0.7)
    cs.set_zorder(2)
    b.clabel(cs, levels=cs.levels[1::3], fmt='%g m', fontsize=6.5, inline=True)
    win = bench_data('rot')['win']
    for j, i in zip(*np.nonzero(win)):
        F.rect(b, i, n - 1 - j, 1, 1, F.WINDOW, ec=F.TEXT2, lw=0.3, zorder=3)
    c0 = math.sqrt(2.0) * CK['US'] - n                # 断面 u = US: 北を上にした y_N = x − c0
    b.plot([c0, n], [0, n - c0], color=F.TEXT, lw=1.1, ls=(0, (4, 2)), zorder=5)
    F.label(b, n - 1, n - c0 - 3, T('断面 u = %g m' % CK['US'], 'section u = %g m' % CK['US']), ha='right',
            va='top')
    F.label(b, 18, 44, T('Vb を見る 79 セル', 'Vb window: 79 cells'), ha='center', va='center', fontsize=7.5)
    b.annotate('', xy=(27.5, 31.5), xytext=(20, 41), arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.6))
    F.arrow(b, (8, 22), (20, 10), color=F.FLOW)
    F.label(b, 21, 9, T('下り(南東)', 'downslope (SE)'), ha='left', va='top')
    walls(b, n, n)
    F.dim(b, (0, n + 4), (n, n + 4), '%g m' % n)
    b.set_xlim(-2, n + 2)
    b.set_ylim(-3, n + 7)
    b.set_aspect('equal')
    b.axis('off')
    b.set_title(T('(b) 構成 2: 45° 回転した斜面(同じ層)', '(b) Config. 2: slope rotated by 45° (same layer)'))

    # (c) 構成 3・4: 中央の行の縦断
    nx3, ny3, dx3 = int(MI['NX']), int(MI['NY']), MI['DX']
    z3 = mat('z.txt')
    db = mat('db.txt')
    jc = ny3 // 2
    x3 = (np.arange(nx3) + 0.5) * dx3
    zc, dc = z3[jc], db[jc]
    zmin = MI['ZBOT'] - 14
    c.fill_between(x3, zmin, zc - dc, color=F.GROUND, lw=0, zorder=1)
    near = (dc > 0) | (np.roll(dc, 1) > 0) | (np.roll(dc, -1) > 0)      # 端のセルまで塗る(隙間を作らない)
    c.fill_between(x3, zc - dc, zc, where=near, color=DEBRIS, lw=0, zorder=2)
    c.fill_between(x3, zc, 0.0, where=zc < 0, color=F.WATER, lw=0, zorder=1)
    c.plot(x3, zc, color=F.GROUND_LINE, lw=0.9, zorder=3)
    c.plot(x3[dc > 0], (zc - dc)[dc > 0], color=F.TEXT2, lw=0.9, ls=(0, (3, 2)), zorder=3)
    c.plot(x3[zc < 0], np.zeros((zc < 0).sum()), color=F.WATER_LINE, lw=1.2, zorder=4)
    vol = db.sum() * dx3 * dx3
    F.label(c, 122, 70, T('崩壊土塊 %s m³\n(深さ ≤ %.1f m、t = 1 s で動く)' % (format(round(vol), ','), db.max()),
                          'slide mass %s m³\n(depth ≤ %.1f m, moves at t = 1 s)' % (format(round(vol), ','), db.max())),
            ha='left', va='center')
    c.annotate('', xy=(85, 49), xytext=(120, 68), arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.6))
    F.label(c, 8, 10, T('すべり面(勾配 %g)' % MI['STF'], 'slip plane (slope %g)' % MI['STF']), ha='left',
            va='center', color=F.TEXT2)
    c.annotate('', xy=(77.5, 43.5), xytext=(40, 13), arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.6))
    F.label(c, 160, 25, T('斜面 tanθ = %g' % MI['ST'], 'slope tanθ = %g' % MI['ST']), ha='left', va='center')
    F.label(c, MI['XSHORE'] + 3, 4, T('汀線 x = %g m、水面 0 m' % MI['XSHORE'], 'shoreline x = %g m, water 0 m'
                                      % MI['XSHORE']), ha='left', va='bottom')
    hpl = nml('param_plunge.txt', 'bs_hplunge')
    xpl = MI['XSHORE'] + hpl / MI['ST']
    c.plot([xpl, xpl], [-hpl, 0], color=F.TEXT, lw=1.0, zorder=5)
    F.label(c, xpl + 4, -9, T('滞水深 %g m(構成 4 の引き渡しの境)' % hpl, 'still-water depth %g m\n(config. 4 hand-over limit)'
                              % hpl), ha='left', va='center', fontsize=7.5)
    F.label(c, 450, MI['ZBOT'] + 3, T('湖底 z = %g m' % MI['ZBOT'], 'lake bed z = %g m' % MI['ZBOT']), ha='center',
            va='bottom')
    F.dim(c, (CK['XFLAT'], 12), (nx3 * dx3, 12), T('平坦湖底 x ≥ %g m(判定の範囲)' % CK['XFLAT'],
                                                   'flat lake bed x ≥ %g m (checked area)' % CK['XFLAT']),
          offset=(0, 6), fontsize=7.5)
    c.plot([0, 0], [zmin, zc[0] + 2], color=F.WALL, lw=2.4, zorder=6)
    c.plot([nx3 * dx3] * 2, [zmin, 2], color=F.WALL, lw=2.4, zorder=6)
    c.set_xlim(-8, nx3 * dx3 + 8)
    c.set_ylim(zmin, zc[0] + 8)
    c.set_xlabel('x (m)')
    c.set_ylabel('z (m)')
    F.grid(c)
    c.set_title(T('(c) 構成 3・4: 中央の行の縦断(Δx = %g m)' % dx3, '(c) Configs. 3 and 4: profile of the centre row (Δx = %g m)'
                  % dx3))

    # (d) 構成 3・4: 平面
    lx3, ly3 = nx3 * dx3, ny3 * dx3
    F.rect(d, 0, 0, MI['XSHORE'], ly3, F.GROUND, zorder=1)
    F.rect(d, MI['XSHORE'], 0, lx3 - MI['XSHORE'], ly3, F.WATER, zorder=1)
    F.rect(d, CK['XFLAT'], 0, lx3 - CK['XFLAT'], ly3, 'none', ec=F.TEXT2, lw=0.9, zorder=3, ls=(0, (3, 2)))
    dm = np.ma.masked_less_equal(db, 0.0)
    im = d.imshow(dm, origin='upper', extent=[0, lx3, 0, ly3], cmap='copper_r', vmin=0, vmax=12, zorder=2,
                  interpolation='nearest')
    d.plot([0, lx3], [ly3 - (jc + 0.5) * dx3] * 2, color=F.TEXT2, lw=0.8, ls=(0, (1, 2)), zorder=4)
    F.label(d, 470, ly3 - (jc + 0.5) * dx3 + 6, T('(c) の行', 'row of (c)'), ha='center', va='bottom', fontsize=7)
    F.label(d, 450, 22, T('平坦湖底', 'flat lake bed'), ha='center', va='center', fontsize=7.5)
    F.label(d, 250, 22, T('湖', 'lake'), ha='center', va='center', fontsize=7.5)
    F.label(d, 75, 136, T('崩壊深 D', 'release depth D'), ha='center', va='bottom', fontsize=7)
    walls(d, lx3, ly3)
    d.set_xlim(-10, lx3 + 10)
    d.set_ylim(-10, ly3 + 10)
    d.set_aspect('equal')
    d.set_xlabel('x (m)')
    d.set_ylabel('y (m)')
    cb = fig.colorbar(im, ax=d, fraction=0.025, pad=0.02)
    cb.set_label('D (m)')
    d.set_title(T('(d) 構成 3・4: 平面(四辺は壁)', '(d) Configs. 3 and 4: plan (walls on all sides)'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 構成 1・2
def bench():
    b1, b2 = bench_data('bench'), bench_data('rot')
    fig = F.plt.figure(figsize=(11.0, 7.0))
    gs0 = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.0], hspace=0.38)
    gt = gs0[0].subgridspec(1, 2, width_ratios=[2.0, 1.0], wspace=0.12)
    gb = gs0[1].subgridspec(1, 2, width_ratios=[1.0, 1.0], wspace=0.28)
    a = fig.add_subplot(gt[0])
    b = fig.add_subplot(gt[1])
    c = fig.add_subplot(gb[0])
    d = fig.add_subplot(gb[1])
    vmax = 10.0

    # (a) 構成 1 の Vb
    nx, ny = b1['nx'], b1['ny']
    im = a.imshow(b1['vb'], origin='upper', extent=[0, nx, 0, ny], cmap='Blues', vmin=0, vmax=vmax,
                  interpolation='nearest')
    F.rect(a, 45, 5, 10, ny - 10, 'none', ec=F.SERIES[3], lw=1.4, zorder=4)
    a.plot([CK['XS']] * 2, [0, ny], color=F.TEXT, lw=1.0, ls=(0, (4, 2)), zorder=4)
    F.label(a, 2, ny - 2.5, T('上流端: 薄まって遅い', 'upstream end: thinning, slower'), ha='left', va='center',
            fontsize=7.5)
    F.label(a, nx - 2, ny - 2.5, T('下流の壁: 堆積', 'downstream wall: deposit'), ha='right', va='center',
            fontsize=7.5)
    F.label(a, 50, 2.5, T('内部', 'window'), ha='center', va='center', fontsize=7.5)
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 構成 1(格子沿い): t = 1 s の底層速度 Vb(色は (b) と共通)',
                  '(a) Config. 1 (grid-aligned): layer speed Vb at t = 1 s (colours as in (b))'))

    # (b) 構成 2 の Vb
    n = b2['nx']
    im = b.imshow(b2['vb'], origin='upper', extent=[0, n, 0, n], cmap='Blues', vmin=0, vmax=vmax,
                  interpolation='nearest')
    for j, i in zip(*np.nonzero(b2['win'])):
        F.rect(b, i, n - 1 - j, 1, 1, 'none', ec=F.SERIES[3], lw=0.6, zorder=4)
    c0 = math.sqrt(2.0) * CK['US'] - n
    b.plot([c0, n], [0, n - c0], color=F.TEXT, lw=1.0, ls=(0, (4, 2)), zorder=4)
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    b.set_title(T('(b) 構成 2(45° 回転): Vb', '(b) Config. 2 (rotated 45°): Vb'))
    cb = fig.colorbar(im, ax=b, fraction=0.046, pad=0.03)
    cb.set_label('Vb (m/s)')

    # (c) 内部のセルの Vb の解析値からのずれ
    tol = 100 * CK['TOL_VB']
    F.band(c, -tol, tol, label=T('許容 ±%.1f %%' % tol, 'tolerance ±%.1f %%' % tol))
    rng = np.random.default_rng(0)
    for k, (bd, name) in enumerate(((b1, T('構成 1', 'Config. 1')), (b2, T('構成 2', 'Config. 2')))):
        dev = 100 * (bd['vb'][bd['win']] / V - 1)
        xj = k + rng.uniform(-0.18, 0.18, dev.size)
        c.plot(xj, dev, 'o', ms=3.2, color=F.SERIES[k], mec='none', alpha=0.8,
               label=T('%s(%d セル)' % (name, dev.size), '%s (%d cells)' % (name, dev.size)))
        F.note(c, k, dev.min() - 0.06, T('%.3f 〜 %.3f %%' % (dev.min(), dev.max()),
                                          '%.3f to %.3f %%' % (dev.min(), dev.max())), va='top', ha='center')
    c.axhline(0, color=F.THEORY, lw=1.0, label=T('解析値 V = %.3f m/s' % V, 'analytic V = %.3f m/s' % V))
    c.set_xlim(-0.6, 1.8)
    c.set_ylim(-0.7, 0.7)
    c.set_xticks([0, 1])
    c.set_xticklabels([T('構成 1(格子沿い)', 'Config. 1 (grid)'), T('構成 2(45°)', 'Config. 2 (45°)')])
    c.set_ylabel(T('Vb / V − 1 (%)', 'Vb / V − 1 (%)'))
    c.legend(loc='upper right')
    F.grid(c, 'y')
    c.set_title(T('(c) 判定 (2): 内部のセルの Vb', '(c) Check (2): Vb of the window cells'))

    # (d) 断面通過速度 / V
    tq = CK['TOL_Q']
    F.band(d, 1 - tq, 1 + tq, label=T('許容 ±%.0f %%' % (100 * tq), 'tolerance ±%.0f %%' % (100 * tq)))
    d.axhline(1.0, color=F.THEORY, lw=1.0, label=T('解析値 V', 'analytic V'))
    pred = 1 - D_DIAG / ny
    d.plot([-0.25, 0.25], [pred, pred], color=F.THEORY, lw=1.0, ls=(0, (3, 2)),
           label=T('壁沿いの行の不足を見込んだ値 $1 - d/n_y$', 'with the wall-row deficit $1 - d/n_y$'))
    for k, bd in enumerate((b1, b2)):
        r = bd['vsec'] / V
        d.plot([k], [r], 'o', ms=7, color=F.SERIES[k], mec='white', mew=0.8, zorder=5)
        F.note(d, k + 0.3, r, '%.3f m/s\n(%+.1f %%)' % (bd['vsec'], 100 * (r - 1)), va='center')
    d.set_xlim(-0.6, 1.8)
    d.set_ylim(0.85, 1.15)
    d.set_xticks([0, 1])
    d.set_xticklabels([T('構成 1(格子沿い)', 'Config. 1 (grid)'), T('構成 2(45°)', 'Config. 2 (45°)')])
    d.set_ylabel(T('断面の通過速度 / V', 'section passage speed / V'))
    d.legend(loc='upper right')
    F.grid(d, 'y')
    d.set_title(T('(d) 判定 (3): 断面の通過量から出す速度', '(d) Check (3): speed from the volume past the section'))
    F.save(fig, 'bench.webp')


# ---------------------------------------------------------------- 構成 3
def tsunami():
    nx3, ny3, dx3 = int(CK['NX3']), int(CK['NY3']), CK['DX3']
    lx3, ly3 = nx3 * dx3, ny3 * dx3
    x3 = (np.arange(nx3) + 0.5) * dx3
    z0, z1 = mat('result/Z0000.txt'), last('result', 'Z')
    h0, h1 = mat('result/H0000.txt'), last('result', 'H')
    e0, e1 = mat('result/E0000.txt'), last('result', 'E')
    hb1 = last('result', 'Hb')
    db = mat('db.txt')
    fr = frames('result')
    t1 = fr[-1][1]
    jc = ny3 // 2
    wet = h1 > 0.01
    flat = x3 >= CK['XFLAT']

    fig = F.plt.figure(figsize=(11.0, 7.0))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.0], hspace=0.42, wspace=0.26)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])

    # (a) 中央の行の縦断
    zmin = -55.0
    a.fill_between(x3, zmin, z0[jc] - db[jc], color=F.GROUND, lw=0, zorder=1)
    a.fill_between(x3, z0[jc] - db[jc], z0[jc], where=db[jc] > 0, color=DEBRIS, lw=0, zorder=2,
                   label=T('崩壊土塊(初期)', 'slide mass (initial)'))
    a.fill_between(x3, z1[jc], e1[jc], where=wet[jc], color=F.WATER, lw=0, zorder=1)
    a.plot(x3, z0[jc], color=F.GROUND_LINE, lw=0.9, zorder=3, label=T('初期の地表', 'initial surface'))
    a.plot(x3, z1[jc], color=F.SERIES[0], lw=1.4, zorder=4, label=T('%g s の地表' % t1, 'surface at %g s' % t1))
    a.plot(x3, np.where(hb1[jc] > 0, z1[jc], np.nan), color=F.SERIES[1], lw=1.8, zorder=5,
           label=T('%g s に動いている底層(厚さ ≤ %.2f m)' % (t1, hb1[jc].max()),
                   'layer still moving at %g s (≤ %.2f m thick)' % (t1, hb1[jc].max())))
    a.axvspan(CK['XFLAT'], lx3, color=F.WINDOW, lw=0, zorder=0)
    i = np.argmax(np.where(flat, z1[jc] - z0[jc], -1))
    F.label(a, x3[i] + 8, z1[jc, i] + 8, T('湖底の堆積 %.2f m' % (z1[jc, i] - z0[jc, i]),
                                          'lake-bed deposit %.2f m' % (z1[jc, i] - z0[jc, i])), ha='left', va='bottom')
    a.set_xlim(0, lx3)
    a.set_ylim(zmin, 90)
    a.set_xlabel('x (m)')
    a.set_ylabel('z (m)')
    a.legend(loc='upper right')
    F.grid(a)
    a.set_title(T('(a) 中央の行の縦断(色の帯は平坦湖底 x ≥ %g m)' % CK['XFLAT'],
                  '(a) Centre-row profile (shaded: flat lake bed x ≥ %g m)' % CK['XFLAT']))

    # (b) 地形変化の分布
    im = b.imshow(z1 - z0, origin='upper', extent=[0, lx3, 0, ly3], cmap='RdBu_r', vmin=-10, vmax=10,
                  interpolation='nearest')
    for xv in (MI['XSHORE'], CK['XFLAT']):
        b.plot([xv, xv], [0, ly3], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    F.label(b, MI['XSHORE'] + 4, ly3 - 12, T('汀線', 'shore'), ha='left', va='center', fontsize=7)
    F.label(b, CK['XFLAT'] + 4, ly3 - 12, T('平坦湖底', 'flat bed'), ha='left', va='center', fontsize=7)
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    cb = fig.colorbar(im, ax=b, fraction=0.025, pad=0.02)
    cb.set_label('z − z₀ (m)')
    b.set_title(T('(b) %g s の地形変化(青: 発生域、赤: 堆積)' % t1, '(b) Terrain change at %g s (blue: source; red: deposit)'
                  % t1), fontsize=T(10, 9))

    # (c) 水面: 全部の出力の時刻にわたる最大(判定 (4) の量)と、最後の時刻
    env = np.full(nx3, -np.inf)      # 各 x の、行と出力の時刻にわたる最大(水のあるセル)
    chk = (-np.inf, 0, 0.0)          # 判定 (4): 平坦湖底の最大(e, i, t)
    rup = (-np.inf, 0, 0.0, 0.0)     # 乾いていた斜面に上がった水の水面の最大(e, i, t, 深さ)
    for k, t in fr:
        hk = mat('result/H%04d.txt' % k)
        ew = np.where(hk > 0.01, mat('result/E%04d.txt' % k), -np.inf)
        env = np.maximum(env, ew.max(axis=0))
        ef = np.where(flat[None, :], ew, -np.inf)
        if ef.max() > chk[0]:
            j, i = np.unravel_index(np.argmax(ef), ef.shape)
            chk = (ef[j, i], i, t)
        ed = np.where(h0 <= 0.01, ew, -np.inf)
        if ed.max() > rup[0]:
            j, i = np.unravel_index(np.argmax(ed), ed.shape)
            rup = (ed[j, i], i, t, hk[j, i])
    env[~np.isfinite(env)] = np.nan
    eta = np.where(wet, e1, -np.inf).max(axis=0)
    eta[~np.isfinite(eta)] = np.nan
    dtf = fr[1][1] - fr[0][1]
    c.axvspan(CK['XFLAT'], lx3, color=F.WINDOW, lw=0, zorder=0)
    c.plot(x3, env, color=F.SERIES[0], lw=1.3,
           label=T('%d 枚の出力(%g s ごと)の最大' % (len(fr), dtf), 'maximum over the %d outputs (every %g s)' % (len(fr), dtf)))
    c.plot(x3, eta, color=F.SERIES[1], lw=1.1, label=T('%g s' % t1, 'at %g s' % t1))
    c.axhline(CK['MIN_ETA'], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)),
              label=T('判定 (4) のしきい値 %g m' % CK['MIN_ETA'], 'check (4) threshold %g m' % CK['MIN_ETA']))
    F.probe(c, x3[chk[1]], chk[0])
    F.label(c, x3[chk[1]] - 4, chk[0] + 0.12, T('判定の値 %.3f m(%g s)' % (chk[0], chk[2]),
                                                'checked value %.3f m (%g s)' % (chk[0], chk[2])), ha='right', va='bottom')
    c.axhline(0, color=F.GRID, lw=0.8)
    F.note(c, x3[rup[1]] + 12, rup[0], T('乾いていた斜面に上がった水\n%.2f m(%g s、深さ %.2f m)' % (rup[0], rup[2], rup[3]),
                                        'water run up onto the dry slope\n%.2f m (%g s, depth %.2f m)' % (rup[0], rup[2], rup[3])),
           ha='left', va='top')
    c.set_xlim(MI['XSHORE'] - 20, lx3)
    c.set_ylim(-1.2, 5.6)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('水面 e (m)(初期 0 m)', 'water level e (m) (initially 0 m)'))
    c.legend(loc='upper right')
    F.grid(c)
    c.set_title(T('(c) 各 x の行の最大の水面(水のあるセル)', '(c) Water level, maximum over the rows (wet cells)'))

    # (d) 水面の分布
    im = d.imshow(np.where(wet & (h0 > 0.01), e1 - e0, np.nan), origin='upper', extent=[0, lx3, 0, ly3],
                  cmap='RdBu_r', vmin=-1, vmax=1, interpolation='nearest')
    F.rect(d, 0, 0, MI['XSHORE'], ly3, F.GROUND, zorder=0)
    d.plot([CK['XFLAT']] * 2, [0, ly3], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    d.set_xlim(0, lx3)
    d.set_xlabel('x (m)')
    d.set_ylabel('y (m)')
    cb = fig.colorbar(im, ax=d, fraction=0.025, pad=0.02)
    cb.set_label('e − e₀ (m)')
    d.set_title(T('(d) %g s の水面の変位(初めから水のあるセル)' % t1, '(d) Water-level change at %g s (initially wet cells)'
                  % t1))
    F.save(fig, 'tsunami.webp')


# ---------------------------------------------------------------- 構成 4
def plunge():
    nx3, ny3, dx3 = int(CK['NX3']), int(CK['NY3']), CK['DX3']
    lx3, ly3 = nx3 * dx3, ny3 * dx3
    x3 = (np.arange(nx3) + 0.5) * dx3
    flat = x3 >= CK['XFLAT']
    poro = nml('param_plunge.txt', 'fluv_porosity')
    t1 = nml('param_plunge.txt', 'tt')
    runs = (('result', 'save', T('構成 3(最初から底層)', 'Config. 3 (layer from the start)')),
            ('result_plunge', 'save_plunge', T('構成 4(混合体 → 引き渡し → 底層)', 'Config. 4 (mixture → hand-over → layer)')),
            ('result_mix', 'save_mix', T('対照(混合体のみ)', 'Control (mixture only)')))
    dz, bulk = [], []
    for rdir, sdir, _ in runs:
        d0 = last(rdir, 'Z') - mat(rdir + '/Z0000.txt')
        hs = load_save(sdir, nx3, ny3)['hs']
        dz.append(d0)
        bulk.append(d0 + hs / (1.0 - poro))   # 流れの中の固体 hs をかさに直して足す(固体の台帳と同じ数え方)

    fig = F.plt.figure(figsize=(11.0, 6.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.3, 0.8], hspace=0.42, wspace=0.26)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])

    # (a) 行の最大の堆積厚(判定 (3)(4) の量)
    a.axvspan(CK['XFLAT'], lx3, color=F.WINDOW, lw=0, zorder=0)
    lines = []
    for k, (_, _, name) in enumerate(runs):
        a.plot(*F.steps(x3, dz[k].max(axis=0)), color=F.SERIES[k], lw=1.3, label=name)
        lines.append('%s %.3f m' % (name.split('(')[0].split(' (')[0], dz[k][:, flat].max()))
    F.note(a, 397, 4.6, T('平坦湖底の最大\n', 'max on the flat bed\n') + '\n'.join(lines), ha='right', va='top',
           color=F.TEXT)
    a.axhline(CK['MIN_DEP'], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)))
    F.note(a, 340, CK['MIN_DEP'] + 0.12, T('しきい値 %g m' % CK['MIN_DEP'], 'threshold %g m' % CK['MIN_DEP']),
           ha='left', va='bottom')
    a.set_xlim(180, 400)
    a.set_ylim(-0.3, 8.5)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('各 x の行の最大の z − z₀ (m)', 'max of z − z₀ over the rows (m)'))
    a.legend(loc='upper left')
    F.grid(a)
    a.set_title(T('(a) 判定 (3)(4): %g s の堆積厚(色の帯は平坦湖底)' % t1, '(a) Checks (3)(4): deposit at %g s (shaded: flat bed)'
                  % t1))

    # (b) 横に積分した固体のかさの変化
    for k, (_, _, name) in enumerate(runs):
        a_x = bulk[k].sum(axis=0) * dx3
        b.plot(*F.steps(x3, a_x), color=F.SERIES[k], lw=1.3, label=name)
    b.axhline(0, color=F.TEXT2, lw=0.8)
    b.axvspan(CK['XFLAT'], lx3, color=F.WINDOW, lw=0, zorder=0)
    b.axvline(MI['XSHORE'], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    F.note(b, MI['XSHORE'] + 4, -660, T('汀線', 'shoreline'), ha='left', va='bottom')
    F.label(b, 118, -430, T('← 発生域は 3 つとも同じ', '← source: same in all three'), ha='left', va='center',
            color=F.TEXT2)
    b.set_xlim(0, lx3)
    b.set_xlabel('x (m)')
    b.set_ylabel(r'$\sum_y\,(\Delta z + h_s/(1-\lambda))\,\Delta y$ (m³/m)')
    b.set_ylim(-700, 1300)
    b.legend(loc='upper right')
    F.grid(b)
    b.set_title(T('(b) 横に足した固体のかさの変化(流れの中の hs を含む)', '(b) Bulk solid change summed across (incl. hs in the flow)'))

    # (c)(d) 地図
    for ax, k, ttl in ((c, 1, T('(c) 構成 4: Δz + hs/(1−λ)(%g s)' % t1, '(c) Config. 4: Δz + hs/(1−λ) (%g s)' % t1)),
                       (d, 2, T('(d) 対照(混合体のみ): Δz + hs/(1−λ)(%g s)' % t1,
                                '(d) Control (mixture only): Δz + hs/(1−λ) (%g s)' % t1))):
        im = ax.imshow(bulk[k], origin='upper', extent=[0, lx3, 0, ly3], cmap='RdBu_r', vmin=-10, vmax=10,
                       interpolation='nearest')
        for xv in (MI['XSHORE'], CK['XFLAT']):
            ax.plot([xv, xv], [0, ly3], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
        ax.set_xlabel('x (m)')
        ax.set_ylabel('y (m)')
        if k == 2:
            cb = fig.colorbar(im, ax=[c, d], fraction=0.02, pad=0.02)
            cb.set_label(T('(m)((c)・(d) 共通)', '(m) (shared by (c) and (d))'))
        ax.set_title(ttl)
    F.save(fig, 'plunge.webp')


if __name__ == '__main__':
    setup()
    bench()
    tsunami()
    plunge()
