#!/usr/bin/env python3
"""test/gtif の図: GeoTIFF の読み書き(src/m_geotiff)の単体テスト。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は、読みの資産(data_gtif/ の 60 × 48 の切り出し。値は expected/f32.txt)の strip と tile の分け方(タグから
読む)、読む項目の画素型と圧縮の組み合わせ(test_gtif_reader.f90 の呼び出しと各ファイルのタグから数える)、何を
何と比べるかを描く。結果の図は、./Run.sh(test_gtif_reader)が書く wrk_*.tif(書き込みの往復の 6 ファイル)を
この Fig.py の小さな読み手(無圧縮の classic TIFF だけを読む)で読み直し、それぞれのタグの位置情報の座標で描く。
画素が書いた値(expected/ の値と、data_user/ の元のファイルの画素)と同じか、位置のタグが元のファイルと同じかも
表示する。Run.sh の判定は Fortran の読み手(gtif_read)で読み戻すので、Python で読むのは Run.sh に入れていない確認。
"""
import os
import re
import struct
import sys

import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch, Patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

TERRAIN = LinearSegmentedColormap.from_list('terrain_light', ['#f4f1ea', F.GROUND, F.HIGH, '#8c8578'])
TYPES = {1: ('B', 1), 2: ('s', 1), 3: ('H', 2), 4: ('I', 4), 5: ('II', 8), 6: ('b', 1), 7: ('B', 1), 8: ('h', 2),
         9: ('i', 4), 10: ('ii', 8), 11: ('f', 4), 12: ('d', 8)}
PIXEL = {(3, 32): 'f4', (3, 64): 'f8', (2, 8): 'i1', (2, 16): 'i2', (2, 32): 'i4', (1, 8): 'u1', (1, 16): 'u2',
         (1, 32): 'u4'}
COMP = {1: 'none', 5: 'LZW', 8: 'Deflate', 32946: 'Deflate', 32773: 'PackBits'}
ROWS = ('f32', 'f64', 'i8', 'u8', 'i16', 'u16', 'i32', 'u32')          # 被覆の表の行(画素型)
COLS = ('none', 'LZW', 'LZW+p', 'Deflate', 'Deflate+p', 'PackBits')    # 列(圧縮と予測子)


# ---------------------------------------------------------------- TIFF の小さな読み手
def tags(path):
    """classic TIFF の最初の IFD のタグ {番号: 値}。BigTIFF なら {'bigtiff': True}。"""
    b = open(path, 'rb').read()
    e = '<' if b[:2] == b'II' else '>'
    if struct.unpack(e + 'H', b[2:4])[0] == 43:
        return {'bigtiff': True}
    off = struct.unpack(e + 'I', b[4:8])[0]
    out = {'endian': e}
    for k in range(struct.unpack(e + 'H', b[off:off + 2])[0]):
        p = off + 2 + 12 * k
        tag, typ, cnt = struct.unpack(e + 'HHI', b[p:p + 8])
        fmt, size = TYPES[typ]
        nbyte = size * cnt
        data = b[p + 8:p + 12] if nbyte <= 4 else b[struct.unpack(e + 'I', b[p + 8:p + 12])[0]:][:nbyte]
        if typ == 2:
            out[tag] = data.decode('latin1').rstrip('\x00')
        else:
            out[tag] = struct.unpack(e + fmt[0] * (cnt * len(fmt)), data[:nbyte])
    return out


def scalar(t, k, default=None):
    v = t.get(k)
    return default if v is None else v[0]


def pixels(path):
    """無圧縮(Compression = 1)の strip・tile の画素を (行, 列) の配列で読む。"""
    t = tags(path)
    if scalar(t, 259) != 1:
        raise SystemExit('%s: only uncompressed TIFF is read here' % path)
    w, h = scalar(t, 256), scalar(t, 257)
    dt = np.dtype(PIXEL[(scalar(t, 339, 1), scalar(t, 258))]).newbyteorder(t['endian'])
    b = open(path, 'rb').read()
    if 322 in t:                                 # tile
        tw, th = scalar(t, 322), scalar(t, 323)
        ntx, nty = -(-w // tw), -(-h // th)
        a = np.zeros((nty * th, ntx * tw), dt)
        for k, o in enumerate(t[324]):
            r, c = divmod(k, ntx)
            a[r * th:(r + 1) * th, c * tw:(c + 1) * tw] = np.frombuffer(b, dt, tw * th, o).reshape(th, tw)
        return a[:h, :w]
    rps = scalar(t, 278, h)
    rows = [np.frombuffer(b, dt, min(rps, h - k * rps) * w, o).reshape(-1, w) for k, o in enumerate(t[273])]
    return np.vstack(rows)


def georef(t):
    """位置のタグ: 左上の隅の座標 (X0, Y0)、格子幅 (sx, sy)、EPSG(なければ None)。"""
    if 33550 not in t or 33922 not in t:
        return None
    sx, sy = t[33550][:2]
    x0, y0 = t[33922][3:5]
    epsg = None
    gk = t.get(34735)
    if gk:
        keys = {gk[4 + 4 * i]: gk[4 + 4 * i + 3] for i in range(gk[3]) if gk[4 + 4 * i + 1] == 0}
        epsg = keys.get(3072) if keys.get(1024) == 1 else keys.get(2048)
    return dict(x0=x0, y0=y0, sx=sx, sy=sy, epsg=epsg)


def kind(t):
    """画素型の名前(f32・i16 など)。"""
    fmt, bits = scalar(t, 339, 1), scalar(t, 258)
    return {1: 'u', 2: 'i', 3: 'f'}[fmt] + str(bits)


# ---------------------------------------------------------------- テストの項目(test_gtif_reader.f90 から)
def items():
    src = open(os.path.join(HERE, 'test_gtif_reader.f90'), encoding='utf-8').read()
    main = re.split(r'(?m)^contains\s*$', src)[0]
    reads = re.findall(r'call t_(real|int)\("([^"]+)", "([^"]+)", (\d+), (\d+)\)', main)
    errs = re.findall(r'call t_err_(real|int)\("([^"]+)"', main)
    metas = re.findall(r'call gtif_inquire\("([^"]+)"', src)
    writes = re.findall(r'call gtif_write\("([^"]+)"', src)
    reals = re.findall(r'call realdata_one\("([^"]+)", "([^"]+)"', src)
    return dict(reads=reads, errs=errs, metas=metas, writes=writes, reals=reals)


def coverage(reads):
    """読む項目のファイルを、画素型 × 圧縮(予測子)で数える(GDAL の資産と data_user/ の実出力を分けて)。"""
    n = np.zeros((2, len(ROWS), len(COLS)), int)
    seen = set()
    for _mode, fn, _ef, _nx, _ny in reads:
        if fn in seen:
            continue
        seen.add(fn)
        t = tags(os.path.join(HERE, fn))
        comp = COMP[scalar(t, 259)]
        if scalar(t, 317, 1) > 1:
            comp += '+p'
        n[0 if fn.startswith('data_gtif') else 1, ROWS.index(kind(t)), COLS.index(comp)] += 1
    return n


def load():
    it = items()
    total = len(it['reads']) + len(it['errs']) + len(it['metas']) + len(it['writes']) + len(it['reals'])
    print('items in test_gtif_reader.f90: read %d, error %d, meta %d, write %d + %d, total %d'
          % (len(it['reads']), len(it['errs']), len(it['metas']), len(it['writes']), len(it['reals']), total))
    e32 = np.loadtxt(os.path.join(HERE, 'expected', 'f32.txt'))
    ei32 = np.loadtxt(os.path.join(HERE, 'expected', 'i32.txt'))
    # 書き込みの往復の 6 ファイル: Python で読んだ画素と、書いた値・元のファイルの比較
    out = []
    for fn in it['writes']:                        # expected/ の値を書いた 4 ファイル
        a = pixels(os.path.join(HERE, fn))
        ref = np.rint(ei32).astype(np.int32) if a.dtype.kind == 'i' else e32.astype(np.float32)
        t = tags(os.path.join(HERE, fn))
        out.append(dict(name=fn, a=a, ref=ref, g=georef(t), src=None, gsrc=None, kind=kind(t)))
    for src, fn in it['reals']:                    # data_user/ の元のファイルを読んで書き戻した 2 ファイル
        a = pixels(os.path.join(HERE, fn))
        ref = pixels(os.path.join(HERE, src)).astype(np.float32)
        t, ts = tags(os.path.join(HERE, fn)), tags(os.path.join(HERE, src))
        out.append(dict(name=fn, a=a, ref=ref, g=georef(t), src=src, gsrc=georef(ts), kind=kind(t)))
    for d in out:
        d['ndiff'] = int(np.count_nonzero(d['a'] != d['ref'])) if d['a'].shape == d['ref'].shape else -1
        same_g = d['gsrc'] is None or d['g'] == d['gsrc']
        d['same_g'] = same_g
        g = d['g']
        print('%-20s %s %dx%d  pixels differing from the written values: %d of %d  georef: %s%s'
              % (d['name'], d['kind'], d['a'].shape[1], d['a'].shape[0], d['ndiff'], d['a'].size,
                 'none' if g is None else 'X0=%r Y0=%r sx=%r sy=%r EPSG=%s' % (g['x0'], g['y0'], g['sx'], g['sy'], g['epsg']),
                 '' if d['src'] is None else '  (same as %s: %s)' % (d['src'], same_g)))
    for d in out[-2:]:
        eu = np.loadtxt(os.path.join(HERE, 'expected_user', os.path.basename(d['src'])[:9] + '.txt'))
        print('%s: pixels == expected_user: %s' % (d['src'], bool((d['ref'] == eu.astype(np.float32)).all())))
    return dict(items=it, total=total, z=e32, writes=out, cov=coverage(it['reads']))


# ---------------------------------------------------------------- 部品
def box(ax, x, y, w, h, text, fc='white', ec=F.TEXT2, fontsize=7.6):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.008,rounding_size=0.012', fc=fc, ec=ec, lw=0.9,
                                zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fontsize, color=F.TEXT, zorder=3)


def link(ax, p0, p1, text=None, dy=0.012, style='-|>'):
    g = 0.012                                   # 箱の縁(丸めの余白)から離す
    p0, p1 = (p0[0] + g, p0[1]), (p1[0] - g, p1[1])
    ax.annotate('', xy=p1, xytext=p0, arrowprops=dict(arrowstyle=style, color=F.TEXT2, lw=0.9, shrinkA=0, shrinkB=0,
                                                      mutation_scale=9), zorder=4)
    if text:
        ax.text((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 + dy, text, ha='center', va='bottom', fontsize=7.2,
                color=F.TEXT2, zorder=3)


def terrain(ax, z, extent=None):
    return ax.imshow(z, cmap=TERRAIN, interpolation='nearest', extent=extent, zorder=0)


def cells(ax, nx, ny):
    ax.set_xlim(0.5, nx + 0.5)
    ax.set_ylim(ny + 0.5, 0.5)
    ax.set_xlabel(T('列 i', 'column i'))
    ax.set_ylabel(T('行 j(北から)', 'row j (from the north)'))


# ---------------------------------------------------------------- 配置図
def diagram(ax, data):
    it = data['items']
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    X = (0.005, 0.255, 0.42, 0.765)             # 列の左端(入力・手続き・結果・比べる相手)
    W = (0.2, 0.12, 0.2, 0.23)
    H = 0.16
    lanes = (0.79, 0.555, 0.32, 0.085)
    nfile = lambda pre: len({fn for _m, fn, *_r in it['reads'] if fn.startswith(pre)})
    meta_g = sum(1 for fn in it['metas'] if fn.startswith('data_gtif'))
    rows = [
        (T('data_gtif/ の %d ファイル(GDAL)\ndata_user/ の %d ファイル\n(QGIS・ArcGIS Pro)' % (nfile('data_gtif'), nfile('data_user')),
           'data_gtif/: %d files (GDAL)\ndata_user/: %d files\n(QGIS, ArcGIS Pro)' % (nfile('data_gtif'), nfile('data_user'))),
         T('gtif_read\n(実数・整数)', 'gtif_read\n(real, integer)'),
         T('読んだ配列(%d 項目)' % len(it['reads']), 'arrays read (%d items)' % len(it['reads'])),
         T('1: ビット一致', '1: bit-identical'), 'expected/*.txt\nexpected_user/*.txt'),
        (T('BigTIFF のファイル\n実数型を整数の配列へ', 'a BigTIFF file\na float file into an integer array'),
         'gtif_read',
         T('stat(%d 項目)' % len(it['errs']), 'stat (%d items)' % len(it['errs'])),
         T('2: 0 でない', '2: nonzero'), T('エラーで返る', 'returns an error')),
        (T('data_gtif/ の %d ファイル\ndata_user/ の %d ファイル' % (meta_g, len(it['metas']) - meta_g),
           'data_gtif/: %d files\ndata_user/: %d files' % (meta_g, len(it['metas']) - meta_g)),
         'gtif_inquire',
         T('位置・格子幅・EPSG・nodata\n(%d 項目)' % len(it['metas']), 'origin, cell size, EPSG, nodata\n(%d items)' % len(it['metas'])),
         T('3: 一致', '3: equal'), T('作ったときの値\n(make_testdata.sh・由来)', 'values at creation\n(make_testdata.sh, origin)')),
        (T('expected/ の値 + 位置情報(%d)\ndata_user/ の %d ファイル' % (len(it['writes']), len(it['reals'])),
           'expected/ values + georef (%d)\ndata_user/: %d files' % (len(it['writes']), len(it['reals']))),
         'gtif_write\n→ gtif_read',
         T('wrk_*.tif の値・位置情報\n(%d 項目)' % (len(it['writes']) + len(it['reals'])),
           'values, georef of wrk_*.tif\n(%d items)' % (len(it['writes']) + len(it['reals']))),
         T('4: ビット一致', '4: bit-identical'), T('書いた値・位置情報', 'values, georef written')),
    ]
    for y, (src, tool, res, lab, ref) in zip(lanes, rows):
        box(ax, X[0], y, W[0], H, src, fc=F.WINDOW)
        box(ax, X[1], y, W[1], H, tool, fc='#eef4fb')
        box(ax, X[2], y, W[2], H, res)
        box(ax, X[3], y, W[3], H, ref, fc=F.BAND)
        link(ax, (X[0] + W[0], y + H / 2), (X[1], y + H / 2))
        link(ax, (X[1] + W[1], y + H / 2), (X[2], y + H / 2))
        link(ax, (X[2] + W[2], y + H / 2), (X[3], y + H / 2), lab, style='<|-|>')
    F.note(ax, X[2], lanes[3] - 0.03, T('wrk_*.tif は Fig.py も Python で読み直す(図 2。Run.sh の判定には入らない)',
                                         'Fig.py also reads wrk_*.tif back in Python (Figure 2; not part of the Run.sh judgement)'),
           ha='left', va='top', fontsize=7.4)
    ax.text(0.0, 1.0, T('(d) 何を何と比べるか(数字は判定の項目。計 %d 項目)' % data['total'],
                        '(d) What is compared with what (numbers: items judged; %d items in all)' % data['total']),
            fontsize=10, color=F.TEXT, ha='left', va='bottom', transform=ax.transAxes)


def setup(data):
    z = data['z']
    ny, nx = z.shape
    ts = tags(os.path.join(HERE, 'data_gtif', 'f32_none_strip.tif'))
    tt = tags(os.path.join(HERE, 'data_gtif', 'f32_none_tile.tif'))
    rps = scalar(ts, 278)
    tw, th = scalar(tt, 322), scalar(tt, 323)
    other = {k: scalar(tags(os.path.join(HERE, 'data_gtif', f)), 278)
             for k, f in (('f64', 'f64_none_strip.tif'), ('i16', 'i16_none_strip_be.tif'), ('u8', 'u8_none_strip.tif'))}

    fig = F.plt.figure(figsize=(11.0, 8.9))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.25], width_ratios=[1.0, 1.0, 1.3], hspace=0.34, wspace=0.28)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])
    d = fig.add_subplot(gs[1, :])

    # (a) strip
    terrain(a, z, extent=(0.5, nx + 0.5, ny + 0.5, 0.5))
    k = 0
    while k * rps < ny:
        j0, j1 = k * rps, min((k + 1) * rps, ny)
        F.rect(a, 0.5, j0 + 0.5, nx, j1 - j0, 'none', ec=F.SERIES[0], lw=1.4, zorder=3)
        F.label(a, 2, j0 + 2.2, T('strip %d(%d 行)' % (k + 1, j1 - j0), 'strip %d (%d rows)' % (k + 1, j1 - j0)),
                ha='left', va='top')
        k += 1
    cells(a, nx, ny)
    a.set_title(T('(a) strip の分け方(f32。%d 行ごと)' % rps, '(a) Strips (f32; %d rows each)' % rps))
    F.label(a, nx - 1, ny - 1, T('f64 は %d 行、i16・u8 は %d 行ごと' % (other['f64'], other['i16']),
                                 'f64: %d rows each; i16, u8: %d rows' % (other['f64'], other['i16'])), ha='right', va='bottom',
            color=F.TEXT2)

    # (b) tile(端のタイルは画像の外まで埋める)
    terrain(b, z, extent=(0.5, nx + 0.5, ny + 0.5, 0.5))
    ntx, nty = -(-nx // tw), -(-ny // th)
    F.rect(b, nx + 0.5, 0.5, ntx * tw - nx, nty * th, 'none', ec=F.TEXT2, lw=0, hatch='////', zorder=1)
    F.rect(b, 0.5, ny + 0.5, nx, nty * th - ny, 'none', ec=F.TEXT2, lw=0, hatch='////', zorder=1)
    for r in range(nty):
        for q in range(ntx):
            F.rect(b, q * tw + 0.5, r * th + 0.5, tw, th, 'none', ec=F.SERIES[0], lw=1.4, zorder=3)
            F.label(b, q * tw + 2, r * th + 2.2, 'tile %d' % (r * ntx + q + 1), ha='left', va='top')
    b.set_xlim(0.5, ntx * tw + 0.5)
    b.set_ylim(nty * th + 0.5, 0.5)
    b.set_xlabel(T('列 i', 'column i'))
    b.set_ylabel(T('行 j(北から)', 'row j (from the north)'))
    b.set_title(T('(b) tile の分け方(%d × %d)' % (tw, th), '(b) Tiles (%d × %d)' % (tw, th)))
    F.label(b, 2, nty * th - 2, T('斜線: 画像(%d × %d)の\n外の埋め草' % (nx, ny), 'hatched: padding outside\nthe %d × %d image' % (nx, ny)),
            ha='left', va='bottom', color=F.TEXT2)

    # (c) 読む項目の被覆(画素型 × 圧縮。数字はファイル数: GDAL + data_user)
    cov = data['cov']
    c.set_xlim(-0.5, len(COLS) - 0.5)
    c.set_ylim(len(ROWS) - 0.5, -0.5)
    for r in range(len(ROWS)):
        for q in range(len(COLS)):
            g, u = cov[0, r, q], cov[1, r, q]
            if g + u == 0:
                continue
            F.rect(c, q - 0.47, r - 0.45, 0.94, 0.9, '#eef4fb', ec=F.TEXT2, lw=0.6, zorder=1)
            c.text(q, r, '%d + %d' % (g, u), ha='center', va='center', fontsize=8, color=F.TEXT, zorder=2)
    c.set_xticks(range(len(COLS)))
    c.set_xticklabels([T('無圧縮', 'none'), 'LZW', T('LZW\n+予測子', 'LZW\n+pred.'), 'Deflate', T('Deflate\n+予測子', 'Deflate\n+pred.'),
                       'Pack-\nBits'], fontsize=7.2)
    c.set_yticks(range(len(ROWS)))
    c.set_yticklabels(ROWS)
    c.tick_params(length=0)
    for s in c.spines.values():
        s.set_visible(False)
    c.set_title(T('(c) 読む %d ファイル(GDAL + data_user)' % cov.sum(), '(c) The %d files read (GDAL + data_user)' % cov.sum()))

    diagram(d, data)
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果の図
def draw_written(ax, d, cmap_lim, long_note):
    """書いたファイルを Python で読んだ画素を、そのタグの位置情報の座標で描く(投影は km、経緯度は度、位置なしは画素)。"""
    g = d['g']
    ny, nx = d['a'].shape
    aspect = 'equal'
    if g is None:
        ext = (0, nx, ny, 0)
        xl, yl = T('列(画素)', 'column (pixels)'), T('行(画素)', 'row (pixels)')
    elif g['epsg'] in (4326, 6668):
        ext = (g['x0'], g['x0'] + nx * g['sx'], g['y0'] - ny * g['sy'], g['y0'])
        xl, yl = T('経度 (°)', 'longitude (°)'), T('緯度 (°)', 'latitude (°)')
        aspect = 1.0 / np.cos(np.radians(g['y0'] - 0.5 * ny * g['sy']))      # 東西と南北の 1° の長さの比
    else:
        ext = (g['x0'] / 1e3, (g['x0'] + nx * g['sx']) / 1e3, (g['y0'] - ny * g['sy']) / 1e3, g['y0'] / 1e3)
        xl, yl = 'X (km)', 'Y (km)'
    im = ax.imshow(d['a'].astype(float), cmap=TERRAIN, interpolation='nearest', extent=ext, vmin=cmap_lim[0],
                   vmax=cmap_lim[1], aspect=aspect)
    ax.ticklabel_format(useOffset=False, style='plain')
    ax.set_xlabel(xl)
    ax.set_ylabel(yl)
    if d['ndiff'] == 0:
        msg = T('書いた値と同じ(%d 画素、差 0)' % d['a'].size, 'equal to the values written (%d pixels, difference 0)' % d['a'].size) \
            if long_note else T('差 0(%d 画素)' % d['a'].size, 'difference 0 (%d pixels)' % d['a'].size)
    else:
        msg = T('書いた値と違う画素 %d' % d['ndiff'], '%d pixels differ' % d['ndiff'])
    if d['src'] is not None:
        msg += T('\n位置のタグも元の tif と%s' % ('同じ' if d['same_g'] else '違う'),
                 '\ngeoreference tags %s the source tif' % ('equal to' if d['same_g'] else 'differ from'))
    F.label(ax, 0.03, 0.04, msg, transform=ax.transAxes, ha='left', va='bottom', fontsize=7.4 if long_note else 7.0)
    return im


def result(data):
    W = data['writes']
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 4, height_ratios=[1.25, 1.0], hspace=0.3, wspace=0.42)
    tops = [fig.add_subplot(gs[0, 0:2]), fig.add_subplot(gs[0, 2:4])]
    lows = [fig.add_subplot(gs[1, q]) for q in range(4)]
    real = [d for d in W if d['src'] is not None]
    synth = [d for d in W if d['src'] is None]
    lim_r = (min(float(d['a'].min()) for d in real), max(float(d['a'].max()) for d in real))
    lim_s = (min(float(d['a'].min()) for d in synth), max(float(d['a'].max()) for d in synth))
    letters = 'abcdef'
    for k, (ax, d) in enumerate(zip(tops, real)):
        im = draw_written(ax, d, lim_r, long_note=True)
        g = d['g']
        ax.set_title('(%s) %s\n%s' % (letters[k], d['name'],
                                       T('元: %s(EPSG:%s)' % (d['src'], g['epsg']), 'source: %s (EPSG:%s)' % (d['src'], g['epsg']))),
                     fontsize=9)
    cb = fig.colorbar(im, ax=tops, fraction=0.025, pad=0.02)
    cb.set_label(T('標高 (m)', 'elevation (m)'))
    cb.outline.set_visible(False)
    names = {'wrk_f32_prj.tif': T('実数・投影', 'real, projected'), 'wrk_f32_geo.tif': T('実数・経緯度', 'real, geographic'),
             'wrk_i32_prj.tif': T('整数・投影', 'integer, projected'), 'wrk_f32_nogeo.tif': T('実数・位置なし', 'real, no georef')}
    for k, (ax, d) in enumerate(zip(lows, synth)):
        im = draw_written(ax, d, lim_s, long_note=False)
        g = d['g']
        sub = names.get(d['name'], d['kind'])
        if g is not None:
            sub += '・EPSG:%s' % g['epsg'] if not F.EN else ', EPSG:%s' % g['epsg']
        ax.set_title('(%s) %s\n%s' % (letters[k + 2], d['name'], sub), fontsize=9)
        ax.tick_params(labelsize=7)
        ax.xaxis.label.set_size(8)
        ax.yaxis.label.set_size(8)
    cb = fig.colorbar(im, ax=lows, fraction=0.025, pad=0.02)
    cb.set_label(T('標高 (m)', 'elevation (m)'))
    cb.outline.set_visible(False)
    F.save(fig, 'result.webp')


def main():
    data = load()
    setup(data)
    result(data)


if __name__ == '__main__':
    main()
