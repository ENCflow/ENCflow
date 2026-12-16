#!/usr/bin/env python3
"""test/river_flowline の図: 河道マスクを標高の落水線に載せ直す前処理(utils/river_flowline)の検定。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

入力は test/chichibu の 4 つの格子(標高・流域マスク・元の河道マスク)、結果は ./Run.sh が書く載せ直した
マスク(wrk_<格子>.txt)・集水面積(wrk_acc_<格子>.txt)・200 m の 2 回目(wrk_200m_twice.txt)と、bil・GeoTIFF の
出力(wrk_200m.bil・wrk_200m.tif と 2 回目)。落水線の矢印と、外したセルの流下先との標高差は、
utils/river_flowline の手続き(Priority-Flood と D8、載せ直し、集水面積)を Python でなぞって求め、Run.sh の
出力と一致することを確かめてから描く(一致しなければ止まる)。bil・GeoTIFF の画素もテキストの出力と比べて
表示する(Run.sh は GeoTIFF を表示の内訳でだけ比べる)。200 m の 2 回目で外れるセルが、1 回目のマスクの各河道の
最上流(ほかのマスクのセルの流下先になっていないセル)と一致するかも表示する(図 (d) の題はそれに従う)。
これらは Run.sh の判定に入っていない確認。
"""
import heapq
import math
import os
import struct
import sys

import numpy as np
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

CHI = os.path.join(HERE, '..', 'chichibu')
GRIDS = [('50m', 'data_chichibu_50m', 'Chichibu_50m_filled.txt', 'Chichibu_50m'),
         ('100m', 'data_chichibu', 'Chichibu_100m_filled2.txt', 'Chichibu_100m'),
         ('200m', 'data_chichibu_200m', 'Chichibu_200m_filled.txt', 'Chichibu_200m'),
         ('500m', 'data_chichibu_500m', 'Chichibu_500m_filled.txt', 'Chichibu_500m')]
DK = [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]   # (di, dj)。北西から東へ・北から南へ
C_ON, C_RM, C_ADD = F.SERIES[0], F.SERIES[1], F.SERIES[2]                       # 載っていた・外した・足した
TERRAIN = LinearSegmentedColormap.from_list('terrain_light', ['#f4f1ea', F.GROUND, F.HIGH, '#8c8578'])
ZOOM = (82, 418, 14, 14)            # 100 m の拡大の窓(行 j0, 列 i0, 行数, 列数。0 始まり)


def flow_tree(z, valid):
    """Priority-Flood(縁のセルから溢れる高さの低い順)と D8(溢れる高さの最急勾配)。utils/river_flowline と同じ。"""
    ny, nx = z.shape
    rcv = -np.ones((ny, nx), int)
    zf = np.zeros_like(z)
    seen = np.zeros((ny, nx), bool)
    inside = lambda i, j: 0 <= i < nx and 0 <= j < ny and valid[j, i]
    hp, cnt = [], 0
    for j, i in zip(*np.nonzero(valid)):
        if any(not inside(i + di, j + dj) for di, dj in DK):
            seen[j, i] = True
            heapq.heappush(hp, (z[j, i], cnt, j * nx + i))
            cnt += 1
    order = []
    while hp:
        zc, _, c = heapq.heappop(hp)
        j, i = divmod(c, nx)
        zf[j, i] = zc
        order.append(c)
        for di, dj in DK:
            ii, jj = i + di, j + dj
            if inside(ii, jj) and not seen[jj, ii]:
                seen[jj, ii] = True
                rcv[jj, ii] = c
                heapq.heappush(hp, (max(z[jj, ii], zc), cnt, jj * nx + ii))
                cnt += 1
    dist = [math.sqrt(di * di + dj * dj) for di, dj in DK]
    for j, i in zip(*np.nonzero(valid)):
        best = 0.0
        for k, (di, dj) in enumerate(DK):
            ii, jj = i + di, j + dj
            if inside(ii, jj):
                s = (zf[j, i] - zf[jj, ii]) / dist[k]
                if s > best:
                    best = s
                    rcv[j, i] = jj * nx + ii
    return rcv, order


def remap(river, rcv):
    """元の河道マスクの各セルから落水線をたどり、通ったセル(出発セルは含めない)を河道にする。"""
    nx = river.shape[1]
    new = np.zeros_like(river)
    for j, i in zip(*np.nonzero(river)):
        c = rcv[j, i]
        while c >= 0:
            jc, ic = divmod(c, nx)
            if new[jc, ic]:
                break
            new[jc, ic] = True
            c = rcv[jc, ic]
    return new


def acc_area(valid, rcv, order):
    nx = valid.shape[1]
    acc = valid.astype(int)
    for c in reversed(order):
        j, i = divmod(c, nx)
        if rcv[j, i] >= 0:
            jr, ir = divmod(rcv[j, i], nx)
            acc[jr, ir] += acc[j, i]
    return acc


def read_tif_i32(fn):
    """utils/river_flowline が書く GeoTIFF(リトルエンディアン・無圧縮・1 ストリップ・Int32)の画素。"""
    with open(fn, 'rb') as f:
        b = f.read()
    off = struct.unpack('<I', b[4:8])[0]
    tags = {}
    for k in range(struct.unpack('<H', b[off:off + 2])[0]):
        tag, typ, cnt, val = struct.unpack('<HHII', b[off + 2 + 12 * k:off + 14 + 12 * k])
        tags[tag] = val & 0xFFFF if (typ == 3 and cnt == 1) else val
    nx, ny = tags[256], tags[257]
    if b[:4] != b'II*\x00' or tags[259] != 1 or tags[258] != 32 or tags[339] != 2:
        raise SystemExit('%s: not the uncompressed Int32 GeoTIFF that river_flowline writes' % fn)
    return np.frombuffer(b[tags[273]:tags[273] + 4 * nx * ny], '<i4').reshape(ny, nx)


def load():
    data = {}
    for g, d, zf, b in GRIDS:
        z = np.loadtxt(os.path.join(CHI, d, zf))
        valid = np.loadtxt(os.path.join(CHI, d, b + '_basin.txt')) > 0
        river = np.loadtxt(os.path.join(CHI, d, b + '_river.txt')) > 0
        new = np.loadtxt(os.path.join(HERE, 'wrk_%s.txt' % g)) > 0
        acc = np.loadtxt(os.path.join(HERE, 'wrk_acc_%s.txt' % g)).astype(int)
        rcv, order = flow_tree(z, valid)
        same = bool((remap(river, rcv) == new).all() and (acc_area(valid, rcv, order) == acc).all())
        print('%s: the Python version of the procedure reproduces wrk_%s.txt and wrk_acc_%s.txt: %s' % (g, g, g, same))
        if not same:
            raise SystemExit('the Python version differs from the output of utils/river_flowline; figures not drawn')
        data[g] = dict(z=z, valid=valid, river=river, new=new, acc=acc, rcv=rcv)
    d2 = data['200m']
    d2['twice'] = np.loadtxt(os.path.join(HERE, 'wrk_200m_twice.txt')) > 0
    if not (remap(d2['new'], d2['rcv']) == d2['twice']).all():
        raise SystemExit('the Python version differs from wrk_200m_twice.txt; figures not drawn')
    for a, t in (('wrk_200m', d2['new']), ('wrk_200m_twice', d2['twice'])):
        bil = np.fromfile(os.path.join(HERE, a + '.bil'), '<i4').reshape(t.shape)
        tif = read_tif_i32(os.path.join(HERE, a + '.tif'))
        print('%s: bil pixels == text: %s, GeoTIFF pixels == text: %s' % (a, bool((bil == t).all()), bool((tif == t).all())))
    return data


def classes(d):
    on, rm, add = d['river'] & d['new'], d['river'] & ~d['new'], d['new'] & ~d['river']
    return on, rm, add


def terrain(ax, d, extent=None, alpha=1.0):
    zz = np.where(d['valid'], d['z'], np.nan)
    ax.imshow(zz, cmap=TERRAIN, interpolation='nearest', extent=extent, alpha=alpha, zorder=0)


def mask_layer(ax, m, color, extent=None, zorder=2):
    ax.imshow(np.where(m, 1.0, np.nan), cmap=ListedColormap([color]), vmin=0, vmax=1, interpolation='nearest',
              extent=extent, zorder=zorder)


def drops(d):
    """外したセル(流下先のあるもの)が流下先より高い分 z − z_r (m)。"""
    _, rm, _ = classes(d)
    nx = d['z'].shape[1]
    out = []
    for j, i in zip(*np.nonzero(rm)):
        r = d['rcv'][j, i]
        if r >= 0:
            jr, ir = divmod(r, nx)
            out.append(d['z'][j, i] - d['z'][jr, ir])
    return np.array(out)


def box(ax, x, y, w, h, text, fc='white', ec=F.TEXT2, fontsize=7.6, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.008,rounding_size=0.012', fc=fc, ec=ec, lw=0.9,
                                zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fontsize, color=F.TEXT, zorder=3,
            fontweight='bold' if bold else 'normal')


def link(ax, p0, p1, text=None, dx=0.0, dy=0.012, color=F.TEXT2, style='-|>'):
    g = 0.012                                   # 箱の縁(丸めの余白)から離す
    p0, p1 = (p0[0] + g, p0[1]), (p1[0] - g, p1[1])
    ax.annotate('', xy=p1, xytext=p0, arrowprops=dict(arrowstyle=style, color=color, lw=0.9, shrinkA=0, shrinkB=0,
                                                      mutation_scale=9), zorder=4)
    if text:
        ax.text((p0[0] + p1[0]) / 2 + dx, (p0[1] + p1[1]) / 2 + dy, text, ha='center', va='bottom', fontsize=7.2,
                color=F.TEXT2, zorder=3)


def diagram(ax):
    """何を何と比べるか(判定の項目 1〜4)。"""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    X = (0.005, 0.24, 0.39, 0.0, 0.765)         # 列の左端(箱の間は矢印が見える幅をあける)
    W = (0.19, 0.115, 0.215, 0.0, 0.228)
    H = 0.2
    lanes = (0.74, 0.40, 0.06)
    tool = T('river_flowline', 'river_flowline')
    # 1 段目: テキストの 4 つの格子
    y = lanes[0]
    box(ax, X[0], y, W[0], H, T('test/chichibu の 4 つの格子\n(テキスト。50・100・200・500 m)\n標高・流域・元の河道マスク',
                                'test/chichibu, 4 grids\n(text; 50, 100, 200, 500 m)\nelevation, basin, channel mask'),
        fc=F.WINDOW)
    box(ax, X[1], y, W[1], H, tool, fc='#eef4fb')
    box(ax, X[2], y + 0.11, W[2], 0.1, T('載せ直したマスク wrk_<格子>.txt', 're-mapped mask\nwrk_<grid>.txt'), fontsize=7.2)
    box(ax, X[2], y - 0.01, W[2], 0.1, T('集水面積 wrk_acc_<格子>.txt', 'catchment area\nwrk_acc_<grid>.txt'), fontsize=7.2)
    box(ax, X[4], y + 0.11, W[4], 0.1, T('置いてあるマスク\n…_river_flowline.txt', 'stored mask\n…_river_flowline.txt'), fc=F.BAND)
    box(ax, X[4], y - 0.01, W[4], 0.1, T('領域のセル数(終点 1 つ)', 'domain cell count\n(one end point)'), fc=F.BAND)
    link(ax, (X[0] + W[0], y + H / 2), (X[1], y + H / 2))
    link(ax, (X[1] + W[1], y + H / 2), (X[2], y + 0.16))
    link(ax, (X[1] + W[1], y + H / 2), (X[2], y + 0.04))
    link(ax, (X[2] + W[2], y + 0.16), (X[4], y + 0.16), T('1: バイト一致', '1: byte-identical'), style='<|-|>')
    link(ax, (X[2] + W[2], y + 0.04), (X[4], y + 0.04), T('2: 最大値 = セル数', '2: max = cell count'),
         style='<|-|>')
    # 2 段目: bil・GeoTIFF(200 m)
    y = lanes[1]
    box(ax, X[0], y, W[0], H, T('tutorials/chichibu の 200 m\n(bil・GeoTIFF)\n標高・流域・元の河道マスク',
                                'tutorials/chichibu, 200 m\n(bil, GeoTIFF)\nelevation, basin, channel mask'), fc=F.WINDOW)
    box(ax, X[1], y, W[1], H, tool, fc='#eef4fb')
    box(ax, X[2], y + 0.11, W[2], 0.1, T('表示する内訳', 'printed breakdown'))
    box(ax, X[2], y - 0.01, W[2], 0.1, 'wrk_200m.bil')
    box(ax, X[4], y + 0.11, W[4], 0.1, T('テキストの 200 m の内訳', 'breakdown of the 200 m text run'), fc=F.BAND)
    box(ax, X[4], y - 0.01, W[4], 0.1, T('置いてある bil\nChichibu_200m_river_flowline.bil', 'stored bil\nChichibu_200m_river_flowline.bil'),
        fc=F.BAND)
    link(ax, (X[0] + W[0], y + H / 2), (X[1], y + H / 2))
    link(ax, (X[1] + W[1], y + H / 2), (X[2], y + 0.16))
    link(ax, (X[1] + W[1], y + H / 2), (X[2], y + 0.04))
    link(ax, (X[2] + W[2], y + 0.16), (X[4], y + 0.16), T('3: 同じ 3 行', '3: same 3 lines'), style='<|-|>')
    link(ax, (X[2] + W[2], y + 0.04), (X[4], y + 0.04), T('4: バイト一致', '4: byte-identical'), style='<|-|>')
    # 3 段目: 2 回目(書いたラスタを元の河道マスクとして読み直す)
    y = lanes[2]
    box(ax, X[0], y, W[0], H, T('書いたマスク\nwrk_200m.txt・.bil・.tif\nを元の河道マスクに', 'written masks\nwrk_200m.txt, .bil, .tif\nused as the channel mask'),
        fc=F.WINDOW)
    box(ax, X[1], y, W[1], H, T('river_flowline\n(2 回目)', 'river_flowline\n(second pass)'), fc='#eef4fb')
    box(ax, X[2], y + 0.05, W[2], 0.1, T('表示する内訳(bil・GeoTIFF)', 'printed breakdown (bil, GeoTIFF)'))
    box(ax, X[4], y + 0.05, W[4], 0.1, T('テキストの 2 回目の内訳', 'breakdown of the text second pass'), fc=F.BAND)
    link(ax, (X[0] + W[0], y + H / 2), (X[1], y + H / 2))
    link(ax, (X[1] + W[1], y + H / 2), (X[2], y + H / 2))
    link(ax, (X[2] + W[2], y + H / 2), (X[4], y + H / 2), T('3: 同じ 3 行', '3: same 3 lines'), style='<|-|>')
    ax.text(0.0, 1.02, T('(c) 何を何と比べるか(数字は判定の項目)', '(c) What is compared with what (numbers: items judged)'),
            fontsize=10, color=F.TEXT, ha='left', va='bottom', transform=ax.transAxes)


def setup(data):
    d = data['100m']
    ny, nx = d['z'].shape
    fig = F.plt.figure(figsize=(11.0, 8.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.78], width_ratios=[1.62, 1.0], hspace=0.16, wspace=0.08)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, :])

    # (a) 100 m の格子: 標高・流域・元の河道マスク
    terrain(a, d)
    mask_layer(a, d['river'], F.FLOW, zorder=3)
    j0, i0, hh, ww = ZOOM
    F.rect(a, i0 - 0.5, j0 - 0.5, ww, hh, 'none', ec=F.TEXT, lw=1.1, zorder=5)
    F.label(a, i0 + ww + 4, j0 + hh / 2, '(b)', ha='left', va='center')
    jo, io = np.unravel_index(np.argmax(d['acc']), d['acc'].shape)
    a.plot([io], [jo], marker='o', ms=6, color=F.TEXT, mec='white', mew=1.0, zorder=6)
    F.label(a, io + 6, jo - 4, T('終点(流出先)', 'end point (outlet)'), ha='left', va='bottom')
    a.set_xlim(-0.5, nx - 0.5)
    a.set_ylim(ny - 0.5, -0.5)
    a.set_xlabel(T('列 i', 'column i'))
    a.set_ylabel(T('行 j(北から)', 'row j (from the north)'))
    a.set_title(T('(a) 秩父の 100 m の格子(560 × 300)\n色は流域の中の標高、青は元の河道マスク(%d セル)',
                  '(a) Chichibu 100 m grid (560 × 300)\ncolour: elevation in the basin; blue: channel mask (%d cells)')
                % d['river'].sum())

    # (b) 拡大: 落水線(D8 の矢印)と載せ直し
    win = (slice(j0, j0 + hh), slice(i0, i0 + ww))
    ext = (i0 - 0.5, i0 + ww - 0.5, j0 + hh - 0.5, j0 - 0.5)
    b.imshow(d['z'][win], cmap=TERRAIN, interpolation='nearest', extent=ext, zorder=0)
    on, rm, add = classes(d)
    for m, col in ((on, C_ON), (rm, C_RM), (add, C_ADD)):
        for j, i in zip(*np.nonzero(m[win])):
            F.rect(b, i0 + i - 0.5, j0 + j - 0.5, 1, 1, col, alpha=0.55, zorder=1)
    for j in range(j0, j0 + hh):
        for i in range(i0, i0 + ww):
            r = d['rcv'][j, i]
            if r < 0:
                continue
            jr, ir = divmod(r, nx)
            b.annotate('', xy=(i + 0.42 * (ir - i), j + 0.42 * (jr - j)), xytext=(i - 0.22 * (ir - i), j - 0.22 * (jr - j)),
                       arrowprops=dict(arrowstyle='-|>', color=F.TEXT, lw=0.7, mutation_scale=6, shrinkA=0, shrinkB=0),
                       zorder=4)
    for x in np.arange(i0 - 0.5, i0 + ww, 1.0):
        b.plot([x, x], [ext[2], ext[3]], color='white', lw=0.6, zorder=3)
    for y in np.arange(j0 - 0.5, j0 + hh, 1.0):
        b.plot([ext[0], ext[1]], [y, y], color='white', lw=0.6, zorder=3)
    b.set_xlim(ext[0], ext[1])
    b.set_ylim(ext[2], ext[3])
    b.set_aspect('equal')
    b.set_xticks([])
    b.set_yticks([])
    b.set_title(T('(b) 拡大(%d × %d セル)。矢印は落水線(D8)' % (ww, hh), '(b) Zoom (%d × %d cells). Arrows: flowlines (D8)' % (ww, hh)))
    handles = [Patch(fc=C_ON, alpha=0.55, label=T('落水線に載っていたセル', 'on the flowlines')),
               Patch(fc=C_RM, alpha=0.55, label=T('外したセル', 'removed')),
               Patch(fc=C_ADD, alpha=0.55, label=T('足したセル', 'added'))]
    b.legend(handles=handles, loc='upper center', bbox_to_anchor=(0.5, -0.01), ncol=3, fontsize=7.5, handlelength=1.2,
             columnspacing=0.8)
    zr = d['z'][win]
    F.note(b, ext[0], ext[2] + 1.6, T('標高 %.0f〜%.0f m(淡いほど低い)' % (zr.min(), zr.max()),
                                     'elevation %.0f–%.0f m (paler = lower)' % (zr.min(), zr.max())),
           ha='left', va='top')

    diagram(c)
    F.save(fig, 'setup.webp')


def result(data):
    fig = F.plt.figure(figsize=(11.0, 7.8))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.55], hspace=0.42, wspace=0.18)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    dd = fig.add_subplot(gs[1, 1])

    # (a) 格子ごとの内訳(元の河道マスクのセル数を 100 %)
    xs = np.arange(len(GRIDS))
    for k, (g, *_r) in enumerate(GRIDS):
        on, rm, add = classes(data[g])
        n0 = data[g]['river'].sum()
        p_on, p_rm, p_add = 100.0 * on.sum() / n0, 100.0 * rm.sum() / n0, 100.0 * add.sum() / n0
        a.bar(k - 0.2, p_on, 0.36, color=C_ON, label=T('落水線に載っていた', 'on the flowlines') if k == 0 else None)
        a.bar(k - 0.2, p_rm, 0.36, bottom=p_on, color=C_RM, label=T('外した', 'removed') if k == 0 else None)
        a.bar(k + 0.2, p_on, 0.36, color=C_ON)
        a.bar(k + 0.2, p_add, 0.36, bottom=p_on, color=C_ADD, label=T('足した', 'added') if k == 0 else None)
        F.note(a, k - 0.2, 101.5, '%d' % n0, ha='center', va='bottom', fontsize=7)
        F.note(a, k + 0.2, p_on + p_add + 1.5, '%d' % data[g]['new'].sum(), ha='center', va='bottom', fontsize=7)
    a.set_xticks(xs)
    a.set_xticklabels([T('%s\n元 | 後', '%s\nold | new') % g.replace('m', ' m') for g, *_r in GRIDS])
    a.set_ylim(0, 122)
    a.set_ylabel(T('元の河道マスクのセル数に対する割合 (%)', 'share of the original mask cells (%)'))
    a.set_title(T('(a) 格子ごとの内訳(数字はセル数)', '(a) Breakdown per grid (numbers: cells)'))
    a.legend(loc='upper center', bbox_to_anchor=(0.5, -0.17), ncol=3, fontsize=7.5)
    F.grid(a, axis='y')

    # (b) 100 m の格子の載せ直し
    d = data['100m']
    terrain(b, d, alpha=0.55)
    on, rm, add = classes(d)
    mask_layer(b, on, C_ON)
    mask_layer(b, rm, C_RM, zorder=3)
    mask_layer(b, add, C_ADD, zorder=4)
    b.axis('off')
    b.set_title(T('(b) 100 m: 載っていた %d・外した %d・足した %d セル' % (on.sum(), rm.sum(), add.sum()),
                  '(b) 100 m: on the flowlines %d, removed %d, added %d cells' % (on.sum(), rm.sum(), add.sum())))
    b.legend(handles=[Patch(fc=C_ON, label=T('落水線に載っていた', 'on the flowlines')),
                      Patch(fc=C_RM, label=T('外した', 'removed')), Patch(fc=C_ADD, label=T('足した', 'added'))],
             loc='upper center', bbox_to_anchor=(0.5, 0.02), ncol=3, fontsize=7.5)

    # (c) 外したセルが流下先より高い分
    vals = [drops(data[g]) for g, *_r in GRIDS]
    for k, v in enumerate(vals):                 # 箱は 25〜75 % 点、ひげは 5〜95 % 点、横線は中央値
        p5, p25, p50, p75, p95 = np.percentile(v, [5, 25, 50, 75, 95])
        c.vlines(k, p5, p25, color=F.TEXT2, lw=1.0)
        c.vlines(k, p75, p95, color=F.TEXT2, lw=1.0)
        c.hlines([p5, p95], k - 0.1, k + 0.1, color=F.TEXT2, lw=1.0)
        F.rect(c, k - 0.25, p25, 0.5, p75 - p25, C_RM, ec=F.TEXT2, lw=0.8, alpha=0.6, zorder=2)
        c.hlines(p50, k - 0.25, k + 0.25, color=F.TEXT, lw=1.4, zorder=3)
        F.note(c, k + 0.3, p50, '%.1f' % p50, ha='left', va='center', fontsize=7.5)
    c.set_xlim(-0.6, len(GRIDS) - 0.4)
    c.set_xticks(xs)
    c.set_xticklabels([g.replace('m', ' m') for g, *_r in GRIDS])
    c.set_ylabel(T('流下先のセルより高い分 (m)', 'height above the receiving cell (m)'))
    c.set_title(T('(c) 外したセルの高さ(箱 25〜75 %、ひげ 5〜95 %)', '(c) Removed cells (box 25–75 %, whiskers 5–95 %)'))
    F.grid(c, axis='y')

    # (d) 200 m の 2 回目。外れるセルが、1 回目のマスクの最上流(ほかのマスクのセルの流下先になっていないセル)か
    d2 = data['200m']
    gone = d2['new'] & ~d2['twice']
    nx = d2['z'].shape[1]
    hasup = np.zeros_like(d2['new'])
    for j, i in zip(*np.nonzero(d2['new'])):
        r = d2['rcv'][j, i]
        if r >= 0:
            jr, ir = divmod(r, nx)
            hasup[jr, ir] = True
    heads = bool((gone == (d2['new'] & ~hasup)).all())
    terrain(dd, d2, alpha=0.55)
    mask_layer(dd, d2['twice'], C_ON)
    mask_layer(dd, gone, C_RM, zorder=3)
    dd.axis('off')
    n1, n2, ng = d2['new'].sum(), d2['twice'].sum(), gone.sum()
    if heads:
        dd.set_title(T('(d) 200 m の 2 回目: %d → %d セル。外れる %d セルは各河道の最上流' % (n1, n2, ng),
                       '(d) 200 m, second pass: %d → %d cells; the %d removed are the uppermost cells' % (n1, n2, ng)))
    else:
        dd.set_title(T('(d) 200 m の 2 回目: %d → %d セル(外れる %d セル)' % (n1, n2, ng),
                       '(d) 200 m, second pass: %d → %d cells (%d removed)' % (n1, n2, ng)))
    dd.legend(handles=[Patch(fc=C_ON, label=T('2 回目にも残るセル', 'kept in the second pass')),
                       Patch(fc=C_RM, label=T('2 回目で外れるセル', 'removed in the second pass'))],
              loc='upper center', bbox_to_anchor=(0.5, 0.02), ncol=2, fontsize=7.5)
    F.save(fig, 'result.webp')

    print('200m second pass: removed cells == uppermost cells of the first mask: %s' % heads)
    for (g, *_r), v in zip(GRIDS, vals):
        print('%s: removed %d with a receiver, median %.1f m, 5/25/75/95 %% = %s m'
              % (g, len(v), np.median(v), ' / '.join('%.1f' % x for x in np.percentile(v, [5, 25, 75, 95]))))


def main():
    data = load()
    setup(data)
    result(data)


if __name__ == '__main__':
    main()
