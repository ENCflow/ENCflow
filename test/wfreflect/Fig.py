#!/usr/bin/env python3
"""test/wfreflect の図: 沿岸の波浪場の反射の辺(wf_bc_side = 3)。

  python3 Fig.py        → figs/setup_uniform.svg・figs/setup_sym.webp(配置)と
                          figs/result_uniform.webp・figs/result_sym.webp・figs/result_coupled.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param*.txt の値と地形(z_full.txt)から描く。結果図は ./Run.sh の結果(result/・result_chan/・
result_full/・result_half/・result_halfn/・result_fullf/・result_halff/・result_halffn/・result_fullz/・
result_halfz/ の bil)を読み、水路の北東のビンの岸沿いの平均と幾何光学の三角波は Check_wfreflect.py の
case_chan と同じ手順で計算する。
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
from Check_wfreflect import CONF, UDX, UDY, SNX, SNY, SNH  # noqa: E402

S = F.SERIES
SDX = 5.0                                  # 対称な地形の格子間隔 (m)(make_z.py)
NODATA = -9999.0


def pval(fn, key):
    """param ファイルの key の値(カンマ区切りなら全部)。"""
    with open(os.path.join(HERE, fn), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*([^!]+)' % re.escape(key), line)
            if m:
                return [float(v) for v in m.group(1).split(',')]
    return None


def bil(res, name, nx, ny):
    """bil(単精度・行は北から)→ (ny, nx) の配列。欠測は nan。"""
    a = np.fromfile(os.path.join(HERE, res, name + '.bil'), dtype='<f4').reshape(ny, nx).astype(float)
    return np.where(a == NODATA, np.nan, a)


def kind_name(t):
    return {0: T('吸収', 'absorbing'), 1: T('入射', 'incident'), 2: T('側方 Neumann', 'lateral Neumann'),
            3: T('反射', 'reflecting')}[t]


def side_line(ax, p0, p1, t):
    """辺の型ごとの線: 入射は青の太線、反射は壁の太線、側方 Neumann は破線、吸収は細線。"""
    if t == 1:
        ax.plot(*zip(p0, p1), color=F.FLOW, lw=2.6, solid_capstyle='butt', zorder=6)
    elif t == 3:
        ax.plot(*zip(p0, p1), color=F.WALL, lw=3.0, solid_capstyle='butt', zorder=6)
    elif t == 2:
        ax.plot(*zip(p0, p1), color=F.TEXT2, lw=1.1, ls=(0, (4, 2.5)), zorder=6)
    else:
        ax.plot(*zip(p0, p1), color=F.TEXT2, lw=0.8, zorder=6)


def ray(ax, pts, color=F.TEXT, lw=0.9, head=True, ls='-'):
    """幾何光学の光線(折れ線。最後の区間に矢じり)。"""
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, zorder=7)
    if head:
        ax.annotate('', xy=pts[-1], xytext=pts[-2],
                    arrowprops=dict(arrowstyle='-|>', color=color, lw=lw, shrinkA=0, shrinkB=0, mutation_scale=9),
                    zorder=7)


def zigzag(x0, y0, th, width, xend):
    """北・南の壁で折り返す光線の頂点(西から東へ。x = xend まで)。"""
    pts = [(x0, y0)]
    x, y, s = x0, y0, math.tan(th)
    up = True
    while True:
        yt = width if up else 0.0
        xt = x + abs(yt - y) / s
        if xt >= xend:
            pts.append((xend, y + (xend - x) * s * (1 if up else -1)))
            return pts
        pts.append((xt, yt))
        x, y, up = xt, yt, not up


# ---------------------------------------------------------------- 配置図(一様水深と鏡像の規則)
def strip(ax, conf, title, rays):
    nx, ny = conf['nx'], conf['ny']
    L, W = nx * UDX, ny * UDY
    w, e, n, s = conf['sides']
    F.rect(ax, 0, 0, L, W, F.WATER, zorder=0)
    side_line(ax, (0, 0), (0, W), w)
    side_line(ax, (L, 0), (L, W), e)
    side_line(ax, (0, W), (L, W), n)
    side_line(ax, (0, 0), (L, 0), s)
    rays(ax, L, W)
    lab = dict(ha='center', va='center', fontsize=7.5)
    F.label(ax, L / 2, W + 26, T('北: %s' % kind_name(n), 'N: %s' % kind_name(n)), **lab)
    F.label(ax, L / 2, -26, T('南: %s' % kind_name(s), 'S: %s' % kind_name(s)), **lab)
    F.label(ax, -18, W / 2, T('西: %s' % kind_name(w), 'W: %s' % kind_name(w)), rotation=90, **lab)
    F.label(ax, L + 18, W / 2, T('東: %s' % kind_name(e), 'E: %s' % kind_name(e)), rotation=90, **lab)
    ax.set_xlim(-45, L + 45)
    ax.set_ylim(-48, W + 48)
    ax.set_aspect('equal')
    ax.set_xticks(np.arange(0, L + 1, 200))
    ax.set_yticks([0, W])
    ax.tick_params(labelsize=7.5)
    ax.set_title(title, fontsize=9)


def setup_uniform():
    th = math.radians(CONF['basin']['dir'])
    fig = F.plt.figure(figsize=(11.0, 6.3))
    gs = fig.add_gridspec(3, 2, width_ratios=[1.95, 1.0], hspace=0.42, wspace=0.12, left=0.04, right=0.99,
                          top=0.95, bottom=0.1)
    a = [fig.add_subplot(gs[k, 0]) for k in range(3)]
    d = fig.add_subplot(gs[:, 1])

    def basin_rays(ax, L, W):
        pts = zigzag(0.0, 40.0, th, W, L)
        ray(ax, pts)
        xe, ye = pts[-1]                                  # 東の壁で折り返す(210° へ)
        back = (xe - 0.6 * ye / math.tan(th), ye - 0.6 * ye)
        ray(ax, [(xe, ye), back], color=F.TEXT, lw=0.9, ls=(0, (3, 2)))
        for x0 in (60, 330):
            F.arrow(ax, (x0 - 30 * math.cos(th), 100 - 30 * math.sin(th)),
                    (x0 + 30 * math.cos(th), 100 + 30 * math.sin(th)), color=F.FLOW, lw=1.3)

    def chan_rays(ax, L, W):
        ray(ax, zigzag(0.0, 40.0, th, W, L))
        for x0 in (60, 330):
            F.arrow(ax, (x0 - 30 * math.cos(th), 100 - 30 * math.sin(th)),
                    (x0 + 30 * math.cos(th), 100 + 30 * math.sin(th)), color=F.FLOW, lw=1.3)

    def wall_rays(ax, L, W):
        for y1 in (70.0, 100.0, 130.0):
            p0 = (L - 120 * math.cos(th), y1 - 120 * math.sin(th))
            ray(ax, [p0, (L, y1)])
            ray(ax, [(L, y1), (L - 120 * math.cos(th), y1 + 120 * math.sin(th))], ls=(0, (3, 2)))
        for x0 in (120, 450):
            F.arrow(ax, (x0 - 30 * math.cos(th), 100 - 30 * math.sin(th)),
                    (x0 + 30 * math.cos(th), 100 + 30 * math.sin(th)), color=F.FLOW, lw=1.3)

    strip(a[0], CONF['basin'], T('(a) 水槽 param.txt(%d × %d セル、Δx = Δy = %.0f m、水深 %.0f m)'
                                 % (CONF['basin']['nx'], CONF['basin']['ny'], UDX, 10.0),
                                 '(a) Basin, param.txt (%d × %d cells, Δx = Δy = %.0f m, depth %.0f m)'
                                 % (CONF['basin']['nx'], CONF['basin']['ny'], UDX, 10.0)), basin_rays)
    strip(a[1], CONF['chan'], T('(b) 水路 param_chan.txt(東は吸収)。param_chanr.txt は反時計回りに 90° 回したもの',
                                '(b) Channel, param_chan.txt (east absorbs); param_chanr.txt is it rotated 90° counterclockwise'),
          chan_rays)
    strip(a[2], CONF['wall'], T('(c) 直立壁 param_wall.txt(北・南は側方 Neumann)。param_wallw.txt は東西の鏡映',
                                '(c) Vertical wall, param_wall.txt (N, S lateral Neumann); param_wallw.txt is its east-west mirror'),
          wall_rays)
    fig.text(0.04, 0.005, T('規則波 H0 = 1 m、T = 8 s、30°(青の矢印)。黒の線は幾何光学の光線(破線は壁で返る光線)',
                            'Regular waves H0 = 1 m, T = 8 s, 30° (blue arrows). Black lines: rays (dashed: back from a wall)'),
             ha='left', va='bottom', fontsize=7.5, color=F.TEXT2)

    # (d) 鏡像の規則(北の辺)
    from matplotlib.patches import Rectangle
    for c in range(4):
        for r, (y0, fc, ls) in enumerate(((0.0, F.WATER, '-'), (1.0, F.WATER, '-'), (2.0, 'white', (0, (2, 2))))):
            d.add_patch(Rectangle((c, y0), 1, 1, fc=fc, ec=F.TEXT2, lw=0.7, ls=ls, zorder=1))
    d.plot([-0.2, 4.2], [2, 2], color=F.WALL, lw=3.0, solid_capstyle='butt', zorder=6)
    F.note(d, 3.95, 2.05, T('北の辺(反射)', 'north side (reflecting)'), ha='right', va='bottom', fontsize=7.5)
    F.note(d, 0.0, 3.06, T('格子の外(仮想の送り手。点線)', 'outside the grid (virtual senders; dotted)'), ha='left',
           va='bottom', fontsize=7.5)
    for (c, r), txt, ha in (((1, 1), 'A', 'left'), ((2, 1), 'B', 'right'), ((1, 0), T('A の像', "A's image"), 'left'),
                            ((2, 0), T('B の像', "B's image"), 'right')):
        x = c + (0.08 if ha == 'left' else 0.92)
        y = 1.08 if r == 1 else 2.92
        F.label(d, x, y, txt, ha=ha, va='bottom' if r == 1 else 'top', fontsize=8)
    # A のビン +θ が北東の対角で出る / B のビン −θ が南東の対角で入る(値は A のビン +θ)
    d.annotate('', xy=(2.5, 2.5), xytext=(1.5, 1.5),
               arrowprops=dict(arrowstyle='-|>', color=S[0], lw=1.8, shrinkA=3, shrinkB=3, mutation_scale=11),
               zorder=8)
    d.annotate('', xy=(2.5, 1.5), xytext=(1.5, 2.5),
               arrowprops=dict(arrowstyle='-|>', color=S[1], lw=1.8, shrinkA=3, shrinkB=3, mutation_scale=11),
               zorder=8)
    d.plot([2.0], [2.0], marker='o', ms=5, color=F.TEXT, mec='white', mew=0.8, zorder=9)
    for k, (col, txt) in enumerate(((S[0], T('A のビン θ が北東の対角で格子の外へ出る',
                                               "A's bin θ leaves the grid by the NE diagonal")),
                                    (S[1], T('B のビン −θ が南東の対角で入る(値は A のビン θ)',
                                             "B's bin −θ enters by the SE diagonal (value: A's bin θ)")))):
        y = -0.28 - 0.42 * k
        d.annotate('', xy=(0.42, y), xytext=(0.0, y),
                   arrowprops=dict(arrowstyle='-|>', color=col, lw=1.8, shrinkA=0, shrinkB=0, mutation_scale=10))
        F.note(d, 0.55, y, txt, ha='left', va='center', fontsize=7.5, color=F.TEXT)
    d.text(-0.15, -1.15, T('鏡映(ビンとリンク)\n'
                          '・北・南の辺: θ → −θ。リンク NE ↔ SE、N ↔ S、NW ↔ SW\n'
                          '・東・西の辺: θ → π − θ。リンク E ↔ W、NE ↔ NW、SE ↔ SW\n'
                          '・像のセルは格子の内側に寄せたセル(軸のリンクで\n'
                          '  出た分は同じセルへ、対角で出た分は隣へ戻る)\n'
                          '・角(2 つの辺をまたぐ): どちらも反射なら像へ戻し、\n'
                          '  片方が反射でなければその辺の型で扱う(台帳は流出)\n'
                          '・反射は境界の流入・流出に数えず、台帳の列\n'
                          '  reflected_W に出す(反射の辺があるときだけ)',
                          'Mirror maps (bins and links)\n'
                          '- north and south sides: θ → −θ; links NE ↔ SE, N ↔ S, NW ↔ SW\n'
                          '- east and west sides: θ → π − θ; links E ↔ W, NE ↔ NW, SE ↔ SW\n'
                          '- the image cell is the cell clamped into the grid\n'
                          '  (what leaves by an axis link returns to the same cell,\n'
                          '  by a diagonal to the neighbour)\n'
                          '- corners (crossing two sides): both reflecting returns\n'
                          '  the image; otherwise the other side\'s type applies\n'
                          '  (booked as outflow in the ledger)\n'
                          '- reflection is not boundary in/outflow; the ledger shows\n'
                          '  it in reflected_W (only with a reflecting side)'),
           ha='left', va='top', fontsize=7.5, color=F.TEXT, linespacing=1.45)
    d.set_xlim(-0.3, 4.3)
    d.set_ylim(-4.75, 3.4)
    d.set_aspect('equal')
    d.axis('off')
    d.set_title(T('(d) 鏡像の規則(北の辺の例。A・B は格子の 1 行目のセル)',
                  '(d) The image rule (north side; A, B are cells of the first row)'), fontsize=9)
    F.save(fig, 'setup_uniform.svg')


# ---------------------------------------------------------------- 配置図(対称な地形)
def setup_sym():
    z = np.loadtxt(os.path.join(HERE, 'z_full.txt'))
    hm0, = pval('param_full.txt', 'wf_hm0')
    sp, = pval('param_full.txt', 'wf_spread')
    tp, = pval('param_full.txt', 'wf_trep')
    sides = [int(v) for v in pval('param_full.txt', 'wf_bc_side')]
    L, W = SNX * SDX, SNY * SDX
    xc = (np.arange(SNX) + 0.5) * SDX
    yc = W - (np.arange(SNY) + 0.5) * SDX
    fig, ax = F.figure(1, 2, width=11.0, height=4.6, gridspec_kw=dict(width_ratios=[1.0, 1.25]))
    a, b = ax
    from matplotlib.colors import ListedColormap
    depth = np.ma.masked_where(z >= 0.0, -z)
    im = a.imshow(depth, extent=[0, L, 0, W], origin='upper', cmap='Blues', vmin=0.0, vmax=4.5,
                  interpolation='nearest')
    a.imshow(np.ma.masked_where(z < 0.0, np.ones_like(z)), extent=[0, L, 0, W], origin='upper',
             cmap=ListedColormap([F.HIGH]), interpolation='nearest')
    cs = a.contour(xc, yc, z, levels=[-3.0, -2.0, -1.0], colors=F.TEXT2, linewidths=0.6)
    a.clabel(cs, fmt='%.0f m', fontsize=6.5, inline_spacing=2)
    a.contour(xc, yc, z, levels=[0.0], colors=F.GROUND_LINE, linewidths=1.0)
    side_line(a, (0, 0), (0, W), sides[0])
    side_line(a, (L, 0), (L, W), sides[1])
    side_line(a, (0, W), (L, W), sides[2])
    side_line(a, (0, 0), (L, 0), sides[3])
    a.plot([0, L], [W / 2, W / 2], color=F.TEXT, lw=0.9, ls=(0, (4, 2)), zorder=7)
    F.rect(a, 1.5, W / 2 + 1.5, L - 3, W / 2 - 3, 'none', ec=S[1], lw=1.6, zorder=8)
    F.label(a, 130, W - 22, T('半分の領域(48 × 24 セル)\n南の辺 = 対称の線', 'half domain (48 × 24 cells)\nsouth side = symmetry line'),
            ha='center', va='center', fontsize=7.5)
    F.label(a, 60, W / 2 - 14, T('浅瀬(+1.2 m)', 'shoal (+1.2 m)'), ha='center', va='top', fontsize=7.5)
    F.label(a, 222, 40, T('陸', 'land'), ha='center', va='center', fontsize=7.5)
    for y0 in (40, 200):
        F.arrow(a, (-38, y0), (-6, y0), color=F.FLOW, lw=1.3)
    F.note(a, -4, -14, T('西: %s(東向き)' % kind_name(sides[0]), 'W: %s (eastward)' % kind_name(sides[0])),
           ha='left', va='top', fontsize=7.5)
    F.note(a, L / 2, W + 5, T('北: %s' % kind_name(sides[2]), 'N: %s' % kind_name(sides[2])), ha='center',
           va='bottom', fontsize=7.5)
    F.note(a, L, -14, T('南: %s' % kind_name(sides[3]), 'S: %s' % kind_name(sides[3])), ha='right', va='top',
           fontsize=7.5)
    F.note(a, L - 18, W / 2 + 40, T('東: %s' % kind_name(sides[1]), 'E: %s' % kind_name(sides[1])), rotation=90,
           ha='center', va='center', fontsize=7.5)
    cb = fig.colorbar(im, ax=a, fraction=0.046, pad=0.03)
    cb.set_label(T('水深 (m)', 'depth (m)'))
    a.set_xlim(-42, L + 4)
    a.set_ylim(-30, W + 20)
    a.set_aspect('equal')
    a.set_xticks(np.arange(0, L + 1, 60))
    a.set_yticks(np.arange(0, W + 1, 60))
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面(%d × %d セル、Δx = Δy = %.0f m)' % (SNX, SNY, SDX),
                  '(a) Plan (%d × %d cells, Δx = Δy = %.0f m)' % (SNX, SNY, SDX)))

    # (b) 岸沖の断面: 対称の線に接する行(浅瀬の頂部を通る)と北の辺の行(一様勾配)
    zmin = F.section(b, xc, z[SNH - 1], eta=np.where(z[SNH - 1] < 0, 0.0, np.nan), zmin=-4.6, cells=True)
    b.plot(*F.steps(xc, z[0]), color=F.TEXT2, lw=0.9, ls=(0, (3, 2)), zorder=5,
           label=T('北の辺の行 j = 1(一様勾配 1/50)', 'row j = 1 at the north side (plane slope 1/50)'))
    b.plot([], [], color=F.GROUND_LINE, lw=0.9, label=T('対称の線に接する行 j = %d(浅瀬)' % SNH,
                                                        'row j = %d next to the symmetry line (shoal)' % SNH))
    b.set_xlim(0, L)
    b.set_ylim(zmin, 1.6)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 z (m)', 'elevation z (m)'))
    F.grid(b, axis='y')
    b.legend(loc='upper left', fontsize=7.5)
    F.label(b, 200, 0.25, T('汀線 x = 200 m', 'shoreline x = 200 m'), ha='center', va='bottom', fontsize=7.5)
    b.set_title(T('(b) 岸沖の断面', '(b) Cross-shore sections'))
    fig.tight_layout()
    F.save(fig, 'setup_sym.webp')


# ---------------------------------------------------------------- 結果図(一様水深)
def chan_bins():
    """Check_wfreflect.py case_chan と同じ: 北東のビンの岸沿いの平均(波高と平均波向から)と三角波。"""
    conf = CONF['chan']
    nx, ny = conf['nx'], conf['ny']
    wh = bil('result_chan', 'Wh0001', nx, ny)
    wa = np.radians(bil('result_chan', 'Wa0001', nx, ny))
    wa = np.arctan2(np.sin(wa), np.cos(wa))
    th0 = math.radians(conf['dir'])
    width = ny * UDY
    x = (np.arange(nx) + 0.5) * UDX
    ep = (wh ** 2 * 0.5 * (1.0 + np.tan(wa) / math.tan(th0))).mean(axis=0)
    s = (x * math.tan(th0)) % (2.0 * width)
    tri = np.abs(1.0 - s / width)
    return x, ep, tri


def wave_map(ax, wh, wa, L, W, vmax, step=(4, 4), every=None):
    im = ax.imshow(wh, extent=[0, L, 0, W], origin='upper', cmap='viridis', vmin=0.0, vmax=vmax,
                   interpolation='nearest')
    ny, nx = wh.shape
    dx, dy = L / nx, W / ny
    sj, si = step
    jj, ii = np.meshgrid(np.arange(sj // 2, ny, sj), np.arange(si // 2, nx, si), indexing='ij')
    ang = np.radians(wa[jj, ii])
    ax.quiver((ii + 0.5) * dx, W - (jj + 0.5) * dy, np.cos(ang), np.sin(ang), color='white', angles='xy',
              scale_units='xy', scale=1.0 / (0.7 * min(si * dx, sj * dy)), width=0.0035, headwidth=4,
              headlength=4, headaxislength=3.6, pivot='middle', zorder=5)
    return im


def result_uniform():
    fig = F.plt.figure(figsize=(11.0, 6.4))
    gs = fig.add_gridspec(3, 2, width_ratios=[1.0, 0.025], height_ratios=[1.0, 1.0, 1.55], hspace=0.55,
                          wspace=0.03, left=0.06, right=0.94, top=0.95, bottom=0.08)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[2, 0])
    cax = fig.add_subplot(gs[0:2, 1])
    for ax, res, name, title in ((a, 'result', 'basin', T('(a) 水槽(東・北・南が反射)の有義波高と平均波向',
                                                           '(a) Basin (E, N, S reflect): wave height and mean direction')),
                                 (b, 'result_chan', 'chan', T('(b) 水路(北・南が反射、東は吸収)',
                                                              '(b) Channel (N, S reflect; E absorbs)'))):
        conf = CONF[name]
        nx, ny = conf['nx'], conf['ny']
        wh = bil(res, 'Wh0001', nx, ny)
        wa = bil(res, 'Wa0001', nx, ny)
        im = wave_map(ax, wh, wa, nx * UDX, ny * UDY, 2.0, step=(5, 5))
        ax.set_aspect('equal')
        ax.set_xticks(np.arange(0, nx * UDX + 1, 200))
        ax.set_yticks([0, ny * UDY])
        ax.set_ylabel('y (m)')
        ax.set_title(title, fontsize=9)
    a.set_xticklabels([])
    b.set_xlabel('x (m)')
    cb = fig.colorbar(im, cax=cax)
    cb.set_label(T('H (m)', 'H (m)'))
    # (c) 水路の北東のビン
    x, ep, tri = chan_bins()
    th0 = math.radians(CONF['chan']['dir'])
    width = CONF['chan']['ny'] * UDY
    c.plot(x, tri, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('幾何光学の三角波(周期 2W/tan θ0 = %.0f m)'
                                                                     % (2 * width / math.tan(th0)),
                                                                     'geometric optics: triangle wave (period 2W/tan θ0 = %.0f m)'
                                                                     % (2 * width / math.tan(th0))))
    c.plot(x, ep, color=S[0], lw=1.6, label=T('計算(波高と平均波向から分けた北東のビン)',
                                              'model (north-east bin from H and the mean direction)'))
    d = ep - tri
    rms = math.sqrt(float((d ** 2).mean()))
    k = int(np.argmin(np.where(x < 2.0 * width / math.tan(th0), ep, 9.0)))
    c.plot([x[k]], [ep[k]], marker='o', ms=5, mfc='none', mec=F.TEXT, mew=1.0)
    c.annotate(T('最も暗い x = %.0f m(平均 %.3f)\n幾何光学: W/tan θ0 = %.0f m(0)'
                 % (x[k], ep[k], width / math.tan(th0)),
                 'darkest at x = %.0f m (mean %.3f)\ngeometric optics: W/tan θ0 = %.0f m (0)'
                 % (x[k], ep[k], width / math.tan(th0))), xy=(x[k], ep[k]), xytext=(x[k] + 60, 0.42),
               ha='left', va='bottom', fontsize=7.5, color=F.TEXT,
               arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.8, shrinkA=0, shrinkB=4))
    F.note(c, 1190, 1.24, T('rms の差 %.3f(判定 < 0.1)、最大 %.3f(折り返しの角)' % (rms, np.abs(d).max()),
                            'rms difference %.3f (check < 0.1), max %.3f (at the corners)' % (rms, np.abs(d).max())),
           ha='right', va='top', fontsize=7.5)
    c.set_xlim(0, CONF['chan']['nx'] * UDX)
    c.set_ylim(-0.05, 1.28)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('北東のビンの横断の平均 / $E_0$', 'north-east bin, mean across / $E_0$'))
    c.legend(loc='upper left', fontsize=7.5)
    F.grid(c)
    c.set_title(T('(c) 水路の北東向き(30° のビン)の横断の平均', '(c) Channel: the north-east (30°) bin averaged across'),
                fontsize=9)
    F.save(fig, 'result_uniform.webp')


# ---------------------------------------------------------------- 結果図(対称な地形の波浪場)
def result_sym():
    L, W = SNX * SDX, SNY * SDX
    wf = bil('result_full', 'Wh0000', SNX, SNY)
    af = bil('result_full', 'Wa0000', SNX, SNY)
    wh = bil('result_half', 'Wh0000', SNX, SNH)
    ah = bil('result_half', 'Wa0000', SNX, SNH)
    wn = bil('result_halfn', 'Wh0000', SNX, SNH)
    an = bil('result_halfn', 'Wa0000', SNX, SNH)
    fig = F.plt.figure(figsize=(11.0, 6.6))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.12], wspace=0.36, left=0.06, right=0.985, top=0.95,
                          bottom=0.08)
    gl = gs[0, 0].subgridspec(2, 2, height_ratios=[2.0, 1.0], width_ratios=[1.0, 0.04], hspace=0.32, wspace=0.05)
    gr = gs[0, 1].subgridspec(2, 1, hspace=0.3)
    a = fig.add_subplot(gl[0, 0])
    b = fig.add_subplot(gl[1, 0])
    c = fig.add_subplot(gr[0])
    d = fig.add_subplot(gr[1])
    im = wave_map(a, wf, af, L, W, 1.2, step=(4, 4))
    a.plot([0, L], [W / 2, W / 2], color='white', lw=0.9, ls=(0, (4, 2)))
    dn = wn - wf[:SNH]
    i0 = int(np.nanargmax(np.nanmax(np.abs(dn), axis=0)))
    xcol = (i0 + 0.5) * SDX
    for ax in (a, b):
        ax.plot([xcol, xcol], [0, W], color=F.TEXT, lw=0.8, ls=(0, (1, 1.5)))
    F.label(a, xcol + 4, 8, T('列 i = %d' % (i0 + 1), 'column i = %d' % (i0 + 1)), ha='left', va='bottom',
            fontsize=7.5)
    F.label(a, L - 6, W / 2 + 4, T('対称の線', 'symmetry line'), ha='right', va='bottom', fontsize=7.5)
    a.set_aspect('equal')
    a.set_xticks(np.arange(0, L + 1, 60))
    a.set_yticks(np.arange(0, W + 1, 60))
    a.set_xticklabels([])
    a.set_ylabel('y (m)')
    cb = fig.colorbar(im, cax=fig.add_subplot(gl[0, 1]))
    cb.set_label(T('$H_{m0}$ (m)(矢印は平均波向)', '$H_{m0}$ (m) (arrows: mean direction)'))
    a.set_title(T('(a) 全体の有義波高(開始時、静水)', '(a) Whole domain (start, still water)'), fontsize=9)
    imd = b.imshow(dn, extent=[0, L, W / 2, W], origin='upper', cmap='RdBu_r', vmin=-0.18, vmax=0.18,
                   interpolation='nearest')
    b.set_xlim(0, L)
    b.set_ylim(W / 2, W)
    b.set_aspect('equal')
    b.set_xticks(np.arange(0, L + 1, 60))
    b.set_yticks([120, 180, 240])
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    F.label(b, L - 6, W - 6, T('反射の線: 9 つの場すべて差 0', 'reflecting line: all 9 fields differ by 0'),
            ha='right', va='top', fontsize=7.5)
    cb2 = fig.colorbar(imd, cax=fig.add_subplot(gl[1, 1]))
    cb2.set_label(T('差 (m)', 'difference (m)'))
    b.set_title(T('(b) 半分(側方 Neumann)の $H_{m0}$ − 全体の北半分', '(b) $H_{m0}$: half (lateral Neumann) − whole (north half)'),
                fontsize=9)
    # (c)(d) 列 i0 の南北の断面: 全体と、半分を対称の線で折り返したもの
    y = W - (np.arange(SNY) + 0.5) * SDX
    for ax, full, half, neu, lab, ang in ((c, wf, wh, wn, T('$H_{m0}$ (m)', '$H_{m0}$ (m)'), False),
                                          (d, af, ah, an, T('平均波向 (°)', 'mean direction (°)'), True)):
        f = full[:, i0].copy()
        hh = np.concatenate([half[:, i0], half[::-1, i0]])
        nn = np.concatenate([neu[:, i0], neu[::-1, i0]])
        if ang:                                               # 波向は −180〜180° に(南の半分は鏡映で符号を反転)
            f = (f + 180.0) % 360.0 - 180.0
            hh = (hh + 180.0) % 360.0 - 180.0
            nn = (nn + 180.0) % 360.0 - 180.0
            hh[SNH:] *= -1.0
            nn[SNH:] *= -1.0
        ax.plot(y, f, color=S[0], lw=1.6, label=T('全体', 'whole domain'))
        ax.plot(y, hh, ls='none', marker='o', ms=3.6, mfc='none', mec=S[1], mew=1.0,
                label=T('半分(反射の線)とその鏡映', 'half (reflecting line) and its mirror'))
        ax.plot(y, nn, color=S[2], lw=1.3, ls=(0, (4, 2)), label=T('半分(側方 Neumann)とその鏡映',
                                                                   'half (lateral Neumann) and its mirror'))
        ax.axvline(W / 2, color=F.TEXT2, lw=0.8, ls=(0, (1, 1.5)))
        ax.set_xlim(0, W)
        ax.set_ylabel(lab)
        F.grid(ax)
    F.note(c, W / 2 + 3, c.get_ylim()[1], T('対称の線', 'symmetry line'), ha='left', va='top', fontsize=7)
    c.set_title(T('(c) 列 i = %d(x = %.1f m)の南北の断面' % (i0 + 1, xcol),
                  '(c) South-north section at column i = %d (x = %.1f m)' % (i0 + 1, xcol)), fontsize=9)
    c.set_xticklabels([])
    d.legend(loc='lower left', fontsize=7.5)
    d.set_xlabel(T('y (m)(南 → 北)', 'y (m) (south → north)'))
    d.set_title(T('(d) 同じ断面の平均波向(東から反時計回り)', '(d) Mean direction on the same section (from east, ccw)'),
                fontsize=9)
    F.save(fig, 'result_sym.webp')


# ---------------------------------------------------------------- 結果図(流れとの連成)
def flow_diff(full, half):
    """全体の北半分と半分の流速の差の rms(水深 0.3 m 超のセル)を、全体の流速の rms に対する比で返す。"""
    out = []
    hf = bil(full, 'H9998', SNX, SNY)[:SNH]
    hh = bil(half, 'H9998', SNX, SNH)
    deep = (hf > 0.3) & (hh > 0.3)
    for n in ('u', 'v'):
        f = bil(full, n + '9998', SNX, SNY)[:SNH]
        h = bil(half, n + '9998', SNX, SNH)
        out.append(math.sqrt(float(((h - f)[deep] ** 2).mean())) / math.sqrt(float((f[deep] ** 2).mean())))
    return out


def flow_map(ax, res, ny, title, vmax, scale):
    L = SNX * SDX
    u = bil(res, 'u9998', SNX, ny)[:SNH]
    v = bil(res, 'v9998', SNX, ny)[:SNH]
    sp = np.hypot(u, v)
    im = ax.imshow(sp, extent=[0, L, SNH * SDX, 2 * SNH * SDX], origin='upper', cmap='Oranges', vmin=0.0,
                   vmax=vmax, interpolation='nearest')
    jj, ii = np.meshgrid(np.arange(1, SNH, 2), np.arange(1, SNX, 2), indexing='ij')
    q = ax.quiver((ii + 0.5) * SDX, 2 * SNH * SDX - (jj + 0.5) * SDX, u[jj, ii], -v[jj, ii], color=F.TEXT,
                  angles='xy', scale_units='xy', scale=scale, width=0.004, headwidth=3.5, headlength=4,   # v は南が正
                  headaxislength=3.5, zorder=5)
    ax.set_aspect('equal')
    ax.set_xlim(0, L)
    ax.set_ylim(SNH * SDX, 2 * SNH * SDX)
    ax.set_xticks(np.arange(0, L + 1, 60))
    ax.set_yticks([120, 180, 240])
    ax.set_title(title, fontsize=9)
    return im, q, u


def result_coupled():
    L = SNX * SDX
    fig = F.plt.figure(figsize=(11.0, 6.1))
    gs = fig.add_gridspec(2, 3, hspace=0.42, wspace=0.22, left=0.06, right=0.985, top=0.93, bottom=0.2)
    ax = [[fig.add_subplot(gs[r, k]) for k in range(3)] for r in range(2)]
    vmax, scale = 0.6, 0.04                    # 矢印: 0.04 m/s が 1 m(0.2 m/s で 1 セル = 5 m)
    runs = [(ax[0][0], 'result_fullf', SNY, T('(a) 双方向: 全体の北半分', '(a) Two-way: whole domain, north half'), None),
            (ax[0][1], 'result_halff', SNH, T('(b) 双方向: 半分(反射の線)', '(b) Two-way: half (reflecting line)'),
             'result_fullf'),
            (ax[0][2], 'result_halffn', SNH, T('(c) 双方向: 半分(側方 Neumann)', '(c) Two-way: half (lateral Neumann)'),
             'result_fullf'),
            (ax[1][0], 'result_fullz', SNY, T('(d) 外力を固定: 全体の北半分', '(d) Frozen forcing: whole, north half'), None),
            (ax[1][1], 'result_halfz', SNH, T('(e) 外力を固定: 半分(反射の線)', '(e) Frozen forcing: half (reflecting line)'),
             'result_fullz')]
    prof = {}
    keys = []
    for a, res, ny, title, ref in runs:
        im, q, u = flow_map(a, res, ny, title, vmax, scale)
        keys.append(q)
        prof[res] = u[SNH - 1]
        if ref:
            du, dv = flow_diff(ref, res)
            F.label(a, L - 4, 2 * SNH * SDX - 4, T('全体との差の rms: u %.0f %%、v %.0f %%' % (100 * du, 100 * dv),
                                                   'rms difference from the whole: u %.0f%%, v %.0f%%'
                                                   % (100 * du, 100 * dv)), ha='right', va='top', fontsize=7)
    ax[0][0].quiverkey(keys[0], 0.95, 0.88, 0.2, '0.2 m/s', labelpos='W', coordinates='axes', color=F.TEXT,
                       fontproperties=dict(size=7.5))
    for r in range(2):
        ax[r][0].set_ylabel('y (m)')
    for k in range(3):
        ax[1][k].set_xlabel('x (m)')
    cax = fig.add_axes([0.06, 0.07, 0.6, 0.022])
    cb = fig.colorbar(im, cax=cax, orientation='horizontal', extend='max')
    cb.set_label(T('流速の大きさ (m/s)(t = 600 s。矢印は流速)', 'speed (m/s) (t = 600 s; arrows: velocity)'))
    # (f) 対称の線に接する行の岸沖の流速
    f = ax[1][2]
    x = (np.arange(SNX) + 0.5) * SDX
    f.plot(x, prof['result_fullf'], color=S[0], lw=1.6, label=T('全体(双方向)', 'whole (two-way)'))
    f.plot(x, prof['result_halff'], color=S[1], lw=1.6, label=T('半分・反射の線(双方向)', 'half, reflecting (two-way)'))
    f.plot(x, prof['result_halffn'], color=S[2], lw=1.3, label=T('半分・側方 Neumann(双方向)',
                                                                 'half, lateral Neumann (two-way)'))
    f.plot(x, prof['result_fullz'], color=S[0], lw=1.2, ls=(0, (4, 2)), label=T('全体(外力を固定)', 'whole (frozen)'))
    f.plot(x, prof['result_halfz'], color=S[1], lw=1.2, ls=(0, (4, 2)), label=T('半分(外力を固定)', 'half (frozen)'))
    f.axhline(0.0, color=F.TEXT2, lw=0.6)
    f.set_xlim(0, L)
    f.set_xlabel('x (m)')
    f.set_ylabel(T('岸沖の流速 u (m/s)', 'cross-shore velocity u (m/s)'))
    F.grid(f)
    f.legend(loc='upper left', bbox_to_anchor=(-0.02, -0.32), ncol=2, fontsize=7)
    f.set_title(T('(f) 対称の線に接する行 j = %d の u' % SNH, '(f) u on row j = %d next to the line' % SNH), fontsize=9)
    F.save(fig, 'result_coupled.webp')


if __name__ == '__main__':
    setup_uniform()
    setup_sym()
    result_uniform()
    result_sym()
    result_coupled()
