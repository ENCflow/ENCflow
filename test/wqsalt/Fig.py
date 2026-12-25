#!/usr/bin/env python3
"""test/wqsalt の図: 塩分まわりの水質の追加(水平の混合・析出と溶解・海から入る水の濃度・初期濃度の分布)と、
可能蒸発散の時系列入力を確かめる 16 の構成。

  python3 Fig.py        → figs/setup.webp(混合と初期濃度の 10 構成の配置)・figs/setup_salt.webp(析出・溶解・海・
                          蒸発散の構成の配置と外力)・figs/result.webp(理論・式との比較)・figs/result_check.webp
                          (全判定の値と許容)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param_<名前>.txt と data_wqsalt/ の入力から描く。結果図は ./Run.sh の結果(result_<名前>/)を読み、
Check_wqsalt.py と同じ量を同じ式で求めて描く(引数は Check_cases.sh の行から読む)。sat の出力の濃度の超過、
evts の周期の途中の累積と積分の差、inf の「上限なし」の線は判定しない参考の量。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Circle, Patch  # noqa: E402
import Check_wqsalt as CK  # noqa: E402

DATA = os.path.join(HERE, 'data_wqsalt')
PRECIP = '#f4f1ea'        # 析出物(配置図。点の網で描く)
VWALL = F.SERIES[1]       # 仮想壁面(河道の堤防・海岸堤防・水田の畦畔。配置図)
# Check_wqsalt.py の許容(関数の中の値を写す)
TOL = {'var': CK.TOL_VAR, 'mass': CK.TOL_MASS, 'ledger': 1.0e-12, 'uniform': 1.0e-5, 'spread_wall': 0.05,
       'gv': 1.0e-5, 'sat': 3.0e-7, 'dis': 1.0e-6, 'dis_close': 3.0e-7, 'disk': 1.0e-9, 'rain': 0.03,
       'inf': 2.0e-6, 'inf_ledger': 3.0e-7, 'sea': 1.0e-5, 'sea_ledger': 3.0e-7, 'c0map': 1.0e-5,
       'evts': 3.0e-7, 'evts_s': 1.0e-12}


# ---------------------------------------------------------------- 入力の読み取り
def nml(name):
    """param ファイルの `名前(添字) = 値, 値` と `名前 = 値` を読む。添字の ':' と '1:2' は捨てる。"""
    out = {}
    for line in open(os.path.join(HERE, name), encoding='utf-8'):
        s = line.split('!')[0].strip()
        m = re.match(r'^(\w+)\s*(\(([^)]*)\))?\s*=\s*(.+)$', s)
        if not m:
            continue
        key = tuple(int(p) for p in (m.group(3) or '').split(',') if p.strip() and ':' not in p)
        vals = []
        for v in m.group(4).split(','):
            v = v.strip().strip('\'"')
            try:
                vals.append(float(v))
            except ValueError:
                vals.append(v)
        out.setdefault(m.group(1), {})[key] = vals
    return out


def g(p, name, key=()):
    """スカラーの値。"""
    return p[name][key][0]


def series(p, name, k=None):
    """時系列 name(:,n) または name(:,n,k) の (時刻, 値) の並び。"""
    d = p[name]
    keys = sorted(kk for kk in d if (k is None and len(kk) == 1) or (k is not None and kk[-1:] == (k,)))
    return np.array([d[kk][:2] for kk in keys], float)


def dur(s):
    """'1d'・'6h'・'30m'・'30s' を秒にする。"""
    return float(s[:-1]) * {'d': 86400.0, 'h': 3600.0, 'm': 60.0, 's': 1.0}[s[-1]]


def txt(name):
    """data_wqsalt/ の格子ファイル(行は北から南)。"""
    return np.array([[float(v) for v in line.split()] for line in open(os.path.join(DATA, name))])


def check_args():
    """Check_cases.sh の `$C <検定> <結果> <引数…>` の行を {結果: (検定, [結果, 引数…])} にする。"""
    out = {}
    for line in open(os.path.join(HERE, 'Check_cases.sh'), encoding='utf-8'):
        m = re.match(r'^\$C\s+(\w+)\s+(\S+)\s+([^|]*?)\s*\|\|', line.strip())
        if m:
            out[m.group(2)] = (m.group(1), [m.group(2)] + m.group(3).split())
    return out


def frames(res):
    """FILENUMBER.csv の (番号, 時刻 s)。9998・9999 は除く。"""
    out = []
    for line in open(os.path.join(HERE, res, 'FILENUMBER.csv')):
        if line.startswith('#') or not line.strip():
            continue
        p = [s.strip() for s in line.split(',')]
        if int(p[0]) < 9998:
            out.append((int(p[0]), float(p[2])))
    return out


def bil(res, name, nx, ny):
    return np.array(CK.read_bil(os.path.join(HERE, res, name), nx, ny), float)


def ledger(res, name='wq.csv'):
    """CSV を {列名: 配列} にする。"""
    head, data = CK.read_csv(os.path.join(HERE, res, name))
    a = np.array(data, float)
    return {h: a[:, n] for n, h in enumerate(head)}


def sci(v, digits=1):
    """'2.6e-9' のような短い指数表記(0 は '0')。"""
    if v == 0:
        return '0'
    m, e = ('%.*e' % (digits, v)).split('e')
    return '%se%d' % (m.replace('-', '−'), int(e))


# ---------------------------------------------------------------- 配置図の部品
def frame(ax, w, h):
    """閉じた領域の壁。"""
    ax.plot([0, w, w, 0, 0], [0, 0, h, h, 0], color=F.WALL, lw=1.6, zorder=5)


def plan_axes(ax, w, h, pad=10.0):
    ax.set_aspect('equal')
    ax.set_xlim(-pad, w + pad)
    ax.set_ylim(-pad, h + pad)
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')


def center(i, j, ny, dx, dy):
    """セル (i, j)(1 始まり。j は北から)の中心の座標。"""
    return (i - 0.5) * dx, (ny - j + 0.5) * dy


def source(ax, x, y, text=None, **kw):
    """点源の印。"""
    ax.plot([x], [y], marker='*', ms=11, color=F.FLOW, mec='white', mew=0.6, ls='none', zorder=8)
    if text:
        F.label(ax, x, y, text, **kw)


def injection(p):
    """点源 1 の (g/s, 投入の秒数, 総量 g)。時系列は (経過日, g/s)。"""
    s = series(p, 'wq_pt_series', 1)
    rate = s[0, 1]
    ton = s[1, 0] * 86400.0
    return rate, ton, rate * ton


def walls_section(ax, w, top, bottom):
    ax.plot([0, 0], [bottom, top], color=F.WALL, lw=2.0, zorder=6)
    ax.plot([w, w], [bottom, top], color=F.WALL, lw=2.0, zorder=6)


# ---------------------------------------------------------------- 配置図 1: 混合と初期濃度
def s_mix(ax):
    p = nml('param_mix.txt')
    nx, ny, dx, dy = int(g(p, 'nx')), int(g(p, 'ny')), g(p, 'dx'), g(p, 'dy')
    d, h0, tt = g(p, 'wq_diff'), g(p, 'h0'), g(p, 'tt')
    i, j = (int(v) for v in p['wq_pt_cell'][(1, 1)][:2])
    rate, ton, tot = injection(p)
    w, h = nx * dx, ny * dy
    F.rect(ax, 0, 0, w, h, F.WATER)
    frame(ax, w, h)
    x, y = center(i, j, ny, dx, dy)
    r3 = 3.0 * math.sqrt(2.0 * d * tt)
    ax.add_patch(Circle((x, y), r3, fill=False, ec=F.THEORY, ls='--', lw=0.9, zorder=6))
    source(ax, x, y)
    F.label(ax, x, y + r3 + 15, T('%.0f s の 3σ = %.0f m' % (tt, r3), '3σ at %.0f s = %.0f m' % (tt, r3)),
            ha='center', va='bottom')
    F.label(ax, x, y - r3 - 20, T('投入 %.0f g/s × %.0f s' % (rate, ton), 'injection %.0f g/s × %.0f s' % (rate, ton)),
            ha='center', va='top')
    F.note(ax, 25, h - 25, T('%d × %d セル(Δx = %.0f m)\n水深 %.0f m の静水\nD = %g m²/s' % (nx, ny, dx, h0, d),
                             '%d × %d cells (Δx = %.0f m)\nstill water %.0f m deep\nD = %g m²/s' % (nx, ny, dx, h0, d)),
           va='top', ha='left')
    plan_axes(ax, w, h, pad=20)
    ax.set_xticks([0, 400, 800])
    ax.set_yticks([0, 400, 800])
    ax.set_title(T('(a) mix: 静水の中心に投入', '(a) mix: injection at the centre'))


def s_mixflow(ax):
    p = nml('param_mixflow.txt')
    nx, dx = int(g(p, 'nx')), g(p, 'dx')
    hs = txt(g(p, 'fn_hinit'))[0]
    xc = (np.arange(nx) + 0.5) * dx
    w = nx * dx
    F.section(ax, xc, np.zeros(nx), eta=hs, zmin=-0.25)
    walls_section(ax, w, 1.55, -0.25)
    F.dim(ax, (0.12 * w, 0), (0.12 * w, hs[0]), '%.1f m' % hs[0], offset=(0.06 * w, 0))
    F.dim(ax, (0.88 * w, 0), (0.88 * w, hs[-1]), '%.1f m' % hs[-1], offset=(-0.06 * w, 0))
    F.label(ax, w / 2, 1.42, T('C = %g mg/L(全域で一様)、D = %g m²/s' % (g(p, 'wq_c0'), g(p, 'wq_diff')),
                               'C = %g mg/L (uniform), D = %g m²/s' % (g(p, 'wq_c0'), g(p, 'wq_diff'))), ha='center')
    F.note(ax, 0.75 * w, hs[-1] + 0.08, T('段から揺れる', 'the step sloshes'), ha='center', va='bottom')
    ax.set_xlim(-10, w + 10)
    ax.set_ylim(-0.25, 1.6)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('高さ (m)', 'elevation (m)'))
    ax.set_title(T('(b) mixflow: 段のある水深で揺らす', '(b) mixflow: sloshing from a step'))


def ridge_section(ax, p, jrow):
    """mixwall・c0map の断面(行 jrow。1 始まり)。"""
    nx, dx = int(g(p, 'nx')), g(p, 'dx')
    z = txt(g(p, 'fn_z'))[jrow - 1]
    e0 = g(p, 'e0')
    xc = (np.arange(nx) + 0.5) * dx
    w = nx * dx
    F.section(ax, xc, z, eta=np.full(nx, e0), zmin=-0.3)
    walls_section(ax, w, 2.3, -0.3)
    ir = int(np.argmax(z))
    F.label(ax, xc[ir], z[ir] + 0.08, T('乾いた尾根\n(高さ %.0f m)' % z[ir], 'dry ridge\n(%.0f m high)' % z[ir]),
            ha='center', va='bottom')
    ax.set_xlim(-10, w + 10)
    ax.set_ylim(-0.3, 3.0)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('高さ (m)', 'elevation (m)'))
    return xc, w, e0, ir


def s_mixwall(ax):
    p = nml('param_mixwall.txt')
    i, j = (int(v) for v in p['wq_pt_cell'][(1, 1)][:2])
    xc, w, e0, ir = ridge_section(ax, p, j)
    rate, ton, tot = injection(p)
    x = xc[i - 1]
    F.arrow(ax, (x, 1.75), (x, e0 + 0.04), text=T('投入 %.0f kg' % (tot / 1000), 'injection %.0f kg' % (tot / 1000)),
            text_xy=(x + 6, 1.75), ha='left', va='center')
    F.label(ax, xc[ir] / 2, 0.5, T('水位 %.0f m\nD = %g m²/s' % (e0, g(p, 'wq_diff')),
                                   'level %.0f m\nD = %g m²/s' % (e0, g(p, 'wq_diff'))), ha='center', va='center')
    F.label(ax, (xc[ir] + w) / 2, 0.5, T('物質は来ない\n(濃度 0 のまま)', 'no substance\n(stays at 0)'),
            ha='center', va='center')
    ax.set_title(T('(c) mixwall: 乾いた尾根で仕切る(行 %d)' % j, '(c) mixwall: dry ridge (row %d)' % j))


def s_mixgv(ax):
    p = nml('param_mixgv.txt')
    nx, ny, dx, dy = int(g(p, 'nx')), int(g(p, 'ny')), g(p, 'dx'), g(p, 'dy')
    gv = txt(g(p, 'fn_gv'))
    i, j = (int(v) for v in p['wq_pt_cell'][(1, 1)][:2])
    rate, ton, tot = injection(p)
    w, h = nx * dx, ny * dy
    F.rect(ax, 0, 0, w, h, F.WATER)
    for jj in range(ny):
        for ii in range(nx):
            if gv[jj, ii] < 1.0:
                F.rect(ax, ii * dx, (ny - 1 - jj) * dy, dx, dy, 'none', ec=F.TEXT2, lw=0, hatch='////', zorder=1.5)
    frame(ax, w, h)
    x, y = center(i, j, ny, dx, dy)
    source(ax, x, y)
    F.label(ax, x + 8, y, T('投入 %.0f kg' % (tot / 1000), 'injection %.0f kg' % (tot / 1000)), ha='left',
            va='center')
    F.label(ax, w * 0.25, h * 0.2, T('空隙率 %.1f' % gv[0, 0], 'porosity %.1f' % gv[0, 0]), ha='center')
    F.label(ax, w * 0.75, h * 0.2, T('空隙率 %.1f' % gv[0, -1], 'porosity %.1f' % gv[0, -1]), ha='center')
    F.note(ax, 0, h + 14, T('水位 %.0f m の静水、D = %g m²/s' % (g(p, 'e0'), g(p, 'wq_diff')),
                            'still water, level %.0f m, D = %g m²/s' % (g(p, 'e0'), g(p, 'wq_diff'))),
           ha='left', va='bottom')
    plan_axes(ax, w, h)
    ax.set_ylim(-10, h + 40)
    ax.set_title(T('(d) mixgv: 東半分の空隙率を下げる', '(d) mixgv: lower porosity in the east half'))


def s_mixwd(ax):
    p = nml('param_mixwd.txt')
    nx, ny, dx, dy = int(g(p, 'nx')), int(g(p, 'ny')), g(p, 'dx'), g(p, 'dy')
    rw = txt(g(p, 'fn_rw'))
    wid = txt(g(p, 'fn_width'))
    i, j = (int(v) for v in p['wq_pt_cell'][(1, 1)][:2])
    rate, ton, tot = injection(p)
    w, h = nx * dx, ny * dy
    F.rect(ax, 0, 0, w, h, F.WATER)
    cols = sorted(set(int(c) for c in np.nonzero(rw > 0)[1]))
    for jj in range(ny):
        for ii in cols:
            x0, y0 = ii * dx, (ny - 1 - jj) * dy
            F.rect(ax, x0, y0, dx, dy, F.HIGH, zorder=1.2)
            F.rect(ax, x0 + (dx - wid[jj, ii]) / 2, y0, wid[jj, ii], dy, F.WATER, zorder=1.3)
    frame(ax, w, h)
    x, y = center(i, j, ny, dx, dy)
    source(ax, x, y)
    F.label(ax, x + 8, y, T('投入 %.0f kg' % (tot / 1000), 'injection %.0f kg' % (tot / 1000)), ha='left',
            va='center')
    ic = cols[0]
    wf = wid[ny // 2, ic] / dx
    amap = os.path.join(HERE, 'result_mixwd', 'A0000.bil')
    end = ''
    if os.path.exists(amap):
        a = bil('result_mixwd', 'A0000.bil', nx, ny)
        end = T('\n(両端のセル %.1f)' % a[0, ic], '\n(%.1f in the end cells)' % a[0, ic])
    F.label(ax, (ic + 1) * dx + 4, h * 0.3, T('列 %d: 幅 %.0f m の河道\n平面積率 %.1f%s' % (ic + 1, wid[ny // 2, ic], wf, end),
                                             'column %d:\nchannel %.0f m wide\narea fraction %.1f%s'
                                             % (ic + 1, wid[ny // 2, ic], wf, end)), ha='left', va='center')
    F.note(ax, 0, h + 14, T('水位 %.0f m の静水、D = %g m²/s' % (g(p, 'e0'), g(p, 'wq_diff')),
                            'still water, level %.0f m, D = %g m²/s' % (g(p, 'e0'), g(p, 'wq_diff'))),
           ha='left', va='bottom')
    plan_axes(ax, w, h)
    ax.set_ylim(-10, h + 40)
    ax.set_title(T('(e) mixwd: 河道の列で仕切る', '(e) mixwd: a column of channel cells'))


RIVER = (('東西の川', 'east-west river'), ('曲がる川', 'winding river'), ('斜めの川', 'diagonal river'))


def river_band(ax, cells, ny, dx, wid, **kw):
    """1 セル幅の川の水面。セルの中心を結ぶ折れ線のまわりの幅 wid の帯(両端はセルの半分だけ延ばす)"""
    pts = [center(i + 1, j + 1, ny, dx, dx) for i, j in cells]
    ext = [[1.5 * p[k] - 0.5 * q[k] for k in (0, 1)] for p, q in ((pts[0], pts[1]), (pts[-1], pts[-2]))]
    pts = [ext[0]] + pts + [ext[1]]
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        r = wid / 2 / math.hypot(x1 - x0, y1 - y0)
        px, py = -(y1 - y0) * r, (x1 - x0) * r
        ax.fill([x0 + px, x1 + px, x1 - px, x0 - px], [y0 + py, y1 + py, y1 - py, y0 - py], color=F.WATER, lw=0, **kw)
    for x, y in pts[1:-1]:
        ax.add_patch(Circle((x, y), wid / 2, fc=F.WATER, ec='none', **kw))


def s_mixriv(ax, zoom):
    """mixriv の平面図(ax)と、曲がる川・斜めの川の拡大(zoom)"""
    p = nml('param_mixriv.txt')
    nx, ny, dx = int(g(p, 'nx')), int(g(p, 'ny')), g(p, 'dx')
    rw, wid = txt(g(p, 'fn_rw')), txt(g(p, 'fn_width')).max()
    lines = CK.rivers([[1.0 if v > 0 else 0.0 for v in r] for r in rw])
    w, hh = nx * dx, ny * dx
    F.rect(ax, 0, 0, w, hh, F.HIGH)
    frame(ax, w, hh)
    rate, ton, tot = injection(p)
    for k, cells in enumerate(lines):
        river_band(ax, cells, ny, dx, 2.0 * wid, zorder=1.3)
        i, j = (int(v) for v in p['wq_pt_cell'][(1, k + 1)][:2])
        x, y = center(i, j, ny, dx, dx)
        source(ax, x, y)
        F.label(ax, x + 14, y - 14, T(*RIVER[k]), ha='left', va='top')
    F.label(ax, 0.05 * w, 0.42 * hh, T('乾いた地面\n(高さ 2 m)', 'dry land\n(2 m high)'), ha='left', va='center')
    F.note(ax, 0, hh + 12, T('深さ %.0f m の静水、D = %g m²/s\n投入は %.0f kg ずつ' % (g(p, 'e0'), g(p, 'wq_diff'), tot / 1000),
                             'still water %.0f m deep, D = %g m²/s\ninjections of %.0f kg each'
                             % (g(p, 'e0'), g(p, 'wq_diff'), tot / 1000)), ha='left', va='bottom')
    plan_axes(ax, w, hh)
    ax.set_ylim(-10, hh + 95)
    ax.set_title(T('(j) mixriv: セルより狭い川の中', '(j) mixriv: rivers narrower than the cell'))
    for a, k, m in zip(zoom, (1, 2), (17, 15)):
        cells = lines[k]
        cx, cy = center(cells[m][0] + 1, cells[m][1] + 1, ny, dx, dx)
        x0, x1, y0, y1 = cx - 2.5 * dx, cx + 2.5 * dx, cy - 1.5 * dx, cy + 1.5 * dx
        F.rect(a, x0, y0, x1 - x0, y1 - y0, F.HIGH, zorder=1)
        river_band(a, cells, ny, dx, wid, zorder=2)
        for u in range(6):
            a.plot([x0 + u * dx] * 2, [y0, y1], color='white', lw=1.0, zorder=3)
        for v in range(4):
            a.plot([x0, x1], [y0 + v * dx] * 2, color='white', lw=1.0, zorder=3)
        pts = [center(q[0] + 1, q[1] + 1, ny, dx, dx) for q in cells]
        a.plot([q[0] for q in pts], [q[1] for q in pts], '-o', color=F.SERIES[1], lw=1.4, ms=5, zorder=5)
        half = [math.hypot(pts[n + 1][0] - pts[n][0], pts[n + 1][1] - pts[n][1]) / 2 for n in range(len(pts) - 1)]
        for n in range(m - 1, m + 2):
            if y0 < pts[n][1] < y1:
                F.label(a, pts[n][0], pts[n][1] - 0.2 * dx, '%.3f' % (wid * (half[n - 1] + half[n]) / dx ** 2),
                        ha='center', va='top')
        a.set_aspect('equal')
        a.set_xlim(x0, x1)
        a.set_ylim(y0, y1)
        a.set_xlabel('x (m)')
        a.set_ylabel('y (m)')
        a.set_title(T('(j) の拡大: %s' % RIVER[k][0], '(j) close-up: %s' % RIVER[k][1]))


def s_c0map(ax):
    p = nml('param_c0map.txt')
    c0 = txt(g(p, 'fn_wq_c0'))
    xc, w, e0, ir = ridge_section(ax, p, 1)
    F.label(ax, xc[ir] / 2, 0.5, T('初期 %g mg/L' % c0[0, 0], 'initial %g mg/L' % c0[0, 0]), ha='center')
    F.label(ax, (xc[ir] + w) / 2, 0.5, T('初期 %g mg/L' % c0[0, -1], 'initial %g mg/L' % c0[0, -1]), ha='center')
    F.note(ax, 5, 2.95, T('水位 %.0f m の静水、D = %g m²/s' % (e0, g(p, 'wq_diff')),
                          'still water, level %.0f m, D = %g m²/s' % (e0, g(p, 'wq_diff'))),
           ha='left', va='top')
    ax.set_title(T('(f) c0map: 尾根の両側に違う初期濃度', '(f) c0map: different initial values'))


def vwall_plan(ax, p, title):
    """mixbank・mixsea・mixplot の平面図の共通部分(水・外周の壁・点源・注記)。"""
    nx, ny, dx, dy = int(g(p, 'nx')), int(g(p, 'ny')), g(p, 'dx'), g(p, 'dy')
    i, j = (int(v) for v in p['wq_pt_cell'][(1, 1)][:2])
    rate, ton, tot = injection(p)
    w, h = nx * dx, ny * dy
    F.rect(ax, 0, 0, w, h, F.WATER)
    frame(ax, w, h)
    x, y = center(i, j, ny, dx, dy)
    source(ax, x, y)
    F.label(ax, x + 8, y, T('投入 %.0f kg' % (tot / 1000), 'injection %.0f kg' % (tot / 1000)), ha='left',
            va='center')
    F.note(ax, 0, h + 14, T('水位 %.0f m の静水、D = %g m²/s' % (g(p, 'e0'), g(p, 'wq_diff')),
                            'still water, level %.0f m, D = %g m²/s' % (g(p, 'e0'), g(p, 'wq_diff'))),
           ha='left', va='bottom')
    plan_axes(ax, w, h)
    ax.set_ylim(-10, h + 40)
    ax.set_title(title)
    return nx, ny, dx, dy, w, h


def vwall_line(ax, x0, y0, x1, y1):
    """仮想壁面の辺。"""
    ax.plot([x0, x1], [y0, y1], color=VWALL, lw=2.4, solid_capstyle='butt', zorder=6)


def s_mixbank(ax):
    p = nml('param_mixbank.txt')
    nx, ny, dx, dy, w, h = vwall_plan(ax, p, T('(g) mixbank: 河道の両岸の堤防で仕切る',
                                               '(g) mixbank: levees on both banks'))
    ic = int(np.nonzero(txt(g(p, 'fn_rw'))[0] > 0)[0][0])
    F.rect(ax, ic * dx, 0, dx, h, F.WATER_LINE, zorder=1.2, alpha=0.45)
    vwall_line(ax, ic * dx, 0, ic * dx, h)
    vwall_line(ax, (ic + 1) * dx, 0, (ic + 1) * dx, h)
    F.label(ax, (ic + 1) * dx + 5, h * 0.22, T('列 %d: 河道のセル\n両岸に堤防(天端 %.0f m)' % (ic + 1, g(p, 'bank0')),
                                               'column %d: channel\nlevees (crest %.0f m)' % (ic + 1, g(p, 'bank0'))),
            ha='left', va='center')
    F.label(ax, ((ic + 1) * dx + w) / 2 + 20, h * 0.72, T('物質は来ない\n(濃度 0 のまま)', 'no substance\n(stays at 0)'),
            ha='center', va='center')


def s_mixsea(ax):
    p = nml('param_mixsea.txt')
    nx, ny, dx, dy, w, h = vwall_plan(ax, p, T('(h) mixsea: 海岸堤防で海側と仕切る',
                                               '(h) mixsea: seawall against the sea side'))
    i0 = int(np.nonzero(txt(g(p, 'fn_seaside'))[0] > 0)[0][0])
    F.rect(ax, i0 * dx, 0, w - i0 * dx, h, 'none', ec=F.TEXT2, lw=0, hatch='\\\\', zorder=1.5)
    vwall_line(ax, i0 * dx, 0, i0 * dx, h)
    F.label(ax, i0 * dx - 5, h * 0.22, T('海岸堤防\n(天端 %.0f m)' % g(p, 'seawall0'),
                                         'seawall\n(crest %.0f m)' % g(p, 'seawall0')), ha='right', va='center')
    F.label(ax, (i0 * dx + w) / 2, h * 0.6, T('海側マスク\n物質は来ない\n(濃度 0 のまま)',
                                              'sea-side mask\nno substance\n(stays at 0)'),
            ha='center', va='center')


def s_mixplot(ax):
    p = nml('param_mixplot.txt')
    nx, ny, dx, dy, w, h = vwall_plan(ax, p, T('(i) mixplot: 水田の区画の畦畔で仕切る',
                                               '(i) mixplot: bunds of paddy plots'))
    pid = txt(g(p, 'fn_pd_plot'))
    for j in range(ny):                  # 外周の水田でないセル(水はある)
        for i in range(nx):
            if pid[j, i] <= 0:
                F.rect(ax, i * dx, (ny - 1 - j) * dy, dx, dy, 'none', ec=F.TEXT2, lw=0, hatch='....', zorder=1.5)
    for j in range(ny):                  # 畦畔(区画番号が違う 4 近傍の境)
        for i in range(nx):
            if i + 1 < nx and pid[j, i] != pid[j, i + 1]:
                vwall_line(ax, (i + 1) * dx, (ny - 1 - j) * dy, (i + 1) * dx, (ny - j) * dy)
            if j + 1 < ny and pid[j, i] != pid[j + 1, i]:
                vwall_line(ax, i * dx, (ny - 1 - j) * dy, (i + 1) * dx, (ny - 1 - j) * dy)
    F.label(ax, w * 0.25, h * 0.25, T('区画 1', 'plot 1'), ha='center', va='center')
    F.label(ax, w * 0.75, h * 0.5, T('区画 2\n物質は来ない\n(濃度 0 のまま)', 'plot 2\nno substance\n(stays at 0)'),
            ha='center', va='center')
    F.label(ax, w / 2 + 5, h * 0.2, T('畦畔(高さ %.0f m)' % g(p, 'pd_hlev'), 'bund (%.0f m high)' % g(p, 'pd_hlev')),
            ha='left', va='center')


def setup():
    fig, ax = F.figure(4, 3, width=11.0, height=13.0, gridspec_kw=dict(hspace=0.5, wspace=0.32))
    s_mix(ax[0, 0])
    s_mixflow(ax[0, 1])
    s_mixwall(ax[0, 2])
    s_mixgv(ax[1, 0])
    s_mixwd(ax[1, 1])
    s_c0map(ax[1, 2])
    s_mixbank(ax[2, 0])
    s_mixsea(ax[2, 1])
    s_mixplot(ax[2, 2])
    s_mixriv(ax[3, 0], (ax[3, 1], ax[3, 2]))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 配置図 2: 析出・溶解・海・蒸発散
def s_sat(ax):
    p = nml('param_sat.txt')
    h0, c0, cs = g(p, 'h0'), g(p, 'wq_c0'), g(p, 'wq_csat')
    e = g(p, 'evap0') / 1000.0 / 86400.0
    tt = dur(g(p, 'tt_c'))
    t = np.linspace(0.0, tt, 721)
    ax.plot(t / 3600, np.maximum(h0 - e * t, 0.0), color=F.WATER_LINE, lw=1.6)
    hs = c0 * h0 / cs
    ts, td = (h0 - hs) / e, h0 / e
    ax.axhline(hs, color=F.TEXT2, ls='--', lw=0.8)
    for tv in (ts, td):
        ax.axvline(tv / 3600, color=F.TEXT2, ls=':', lw=0.8)
    F.label(ax, 0.15, hs - 0.02, T('析出が始まる水深\n$C_0 h_0/C_s$ = %.3f m\n($C_0$ = %g g/L、$C_s$ = %g g/L)'
                                  % (hs, c0 / 1000, cs / 1000),
                                  'depth where precipitation\nstarts, $C_0 h_0/C_s$ = %.3f m\n($C_0$ = %g g/L, $C_s$ = %g g/L)'
                                  % (hs, c0 / 1000, cs / 1000)), va='top', color=F.TEXT2)
    F.label(ax, ts / 3600, 0.38, T('析出の始まり %.2f h' % (ts / 3600), 'precip. starts %.2f h' % (ts / 3600)),
            rotation=90, ha='center', va='center')
    F.label(ax, td / 3600, 0.38, T('干上がり %.0f h' % (td / 3600), 'dry at %.0f h' % (td / 3600)),
            rotation=90, ha='center', va='center')
    ax.set_xlim(0, tt / 3600)
    ax.set_ylim(0, 0.55)
    ax.set_xlabel(T('時刻 (h)', 'time (h)'))
    ax.set_ylabel(T('水深 (m)', 'depth (m)'))
    F.grid(ax)
    ax.set_title(T('(a) sat: 蒸発 %.1f m/h' % (e * 3600), '(a) sat: evaporation %.1f m/h' % (e * 3600)))


def precip_band(ax, x0, w, b, scale, bottom=True, vmin=0.004):
    """析出物の帯(b kg/m2 を厚さ b × scale で模式に描く)。bottom なら z = 0 の下、でなければ上。"""
    t = max(b * scale, vmin)
    F.rect(ax, x0, -t if bottom else 0.0, w, t, PRECIP, ec=F.GROUND_LINE, lw=0.6, hatch='....', zorder=3.6)
    return t


def s_dis(ax):
    p = nml('param_disk.txt')
    nx, dx = int(g(p, 'nx')), g(p, 'dx')
    h0, cs = g(p, 'h0'), g(p, 'wq_csat')
    k = g(p, 'wq_kdis') / 86400.0
    pool = txt(g(p, 'fn_wq_bd0')) / 1.0e4                 # kg/ha → kg/m2
    xc = (np.arange(nx) + 0.5) * dx
    w = nx * dx
    F.section(ax, xc, np.zeros(nx), eta=np.full(nx, h0), zmin=-0.15, cells=False)
    walls_section(ax, w, 0.36, -0.15)
    jrow = int(p['pbxy'][(1,)][1])
    half = nx // 2
    for x0, b in ((0.0, pool[jrow - 1, 0]), (half * dx, pool[jrow - 1, -1])):
        precip_band(ax, x0, half * dx, b, 6.0e-4)
        F.label(ax, x0 + half * dx / 2, -0.088, '%.0f kg/m²' % b, ha='center', va='center')
    for n in (1, 2):
        i, j = (int(v) for v in p['pbxy'][(n,)][:2])
        F.probe(ax, (i - 0.5) * dx, h0 / 2, 'P%d' % n)
    F.dim(ax, (w * 0.5, 0), (w * 0.5, h0), '%.1f m' % h0, offset=(0.07 * w, 0))
    F.note(ax, w / 2, 0.34, T('真水。$C_s$ = %g g/L\ndis: 瞬時に溶ける\ndisk: k = %s m/s' % (cs / 1000, sci(k, 0)),
                              'fresh water; $C_s$ = %g g/L\ndis: instantaneous\ndisk: k = %s m/s'
                              % (cs / 1000, sci(k, 0))), ha='center', va='top')
    F.note(ax, w / 2, -0.147, T('底の析出物(模式)', 'bed precipitate (schematic)'), ha='center', va='bottom')
    ax.set_xlim(-5, w + 5)
    ax.set_ylim(-0.15, 0.36)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('高さ (m)', 'elevation (m)'))
    ax.set_title(T('(b) dis・disk: 底の析出物(行 %d)' % jrow, '(b) dis, disk: precipitate (row %d)' % jrow))


def s_inf(ax):
    p = nml('param_inf.txt')
    nx, dx = int(g(p, 'nx')), g(p, 'dx')
    cap = g(p, 'gw_capacity')
    pool = txt(g(p, 'fn_wq_bd0')) / 1.0e4
    w = nx * dx
    half = nx // 2
    wells = [tuple(int(v) for v in p['gwp_cell'][(1, k)][:2]) for k in (1, 2)]
    jrow = wells[0][1]
    soil = 0.22                                           # 土層の描く厚さ(模式)
    F.rect(ax, 0, -soil, w, soil, F.GROUND, zorder=1)
    ax.plot([0, w], [0, 0], color=F.GROUND_LINE, lw=0.9, zorder=3)
    ax.plot([0, w], [-soil, -soil], color=F.GROUND_LINE, lw=0.6, ls='--', zorder=3)
    walls_section(ax, w, 0.42, -soil)
    bw_, be_ = pool[jrow - 1, 0], pool[jrow - 1, -1]
    for x0, b in ((0.0, bw_), (half * dx, be_)):
        precip_band(ax, x0, half * dx, b, 4.0e-4, bottom=False, vmin=0.008)
    F.label(ax, w / 2, -soil / 2, T('土層(バケツ型)\n容量 %.1f m' % cap, 'soil layer (bucket)\ncapacity %.1f m' % cap),
            ha='center', va='center')
    F.note(ax, 0, -soil - 0.02, T('析出物: 西 %g・東 %g kg/m²\nR = %g。縦は模式' % (bw_, be_, g(p, 'wq_rg')),
                                  'precipitate: west %g,\neast %g kg/m²; R = %g\n(vertical not to scale)'
                                  % (bw_, be_, g(p, 'wq_rg'))), ha='left', va='top')
    for x in np.linspace(0.12, 0.88, 6) * w:
        ax.annotate('', xy=(x, 0.17), xytext=(x, 0.3),
                    arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.0, mutation_scale=8))
    rain = series(p, 'prval')
    F.label(ax, w / 2, 0.33, T('雨 %g mm/h × %.0f h' % (rain[0, 1], rain[1, 0] / 60),
                               'rain %g mm/h × %.0f h' % (rain[0, 1], rain[1, 0] / 60)), ha='center', va='bottom')
    for (i, j) in wells:
        x = (i - 0.5) * dx
        ax.plot([x, x], [-soil * 0.85, 0.0], color=F.SERIES[1], lw=2.0, zorder=4)
        ax.annotate('', xy=(x, 0.12), xytext=(x, 0.0),
                    arrowprops=dict(arrowstyle='-|>', color=F.SERIES[1], lw=1.6, mutation_scale=10))
    F.label(ax, (wells[0][0] - 0.5) * dx, -soil * 0.85, T('井戸', 'well'), ha='center', va='top')
    F.label(ax, (wells[1][0] - 0.5) * dx, -soil * 0.85, T('井戸', 'well'), ha='center', va='top')
    ax.set_xlim(-5, w + 5)
    ax.set_ylim(-soil - 0.19, 0.42)
    ax.set_yticks([])
    ax.set_xlabel('x (m)')
    ax.set_title(T('(c) inf: 断面(行 %d)' % jrow, '(c) inf: section (row %d)' % jrow))


def s_inf_forcing(ax):
    p = nml('param_inf.txt')
    area = g(p, 'dx') * g(p, 'dy')
    tt = dur(g(p, 'tt_c'))
    rain = series(p, 'prval')
    pump = series(p, 'gwp_val', 1)
    tr = np.clip(rain[:, 0], 0, tt / 60)
    ax.plot(tr / 60, rain[:, 1], color=F.SERIES[0], lw=1.6, label=T('雨(全セル)', 'rain (all cells)'))
    tp = np.clip(pump[:, 0], 0, tt / 60)
    ax.plot(tp / 60, pump[:, 1] / area * 3.6e6, color=F.SERIES[1], lw=1.6,
            label=T('揚水(井戸のセル)', 'pumping (well cells)'))
    F.note(ax, (pump[2, 0] + pump[3, 0]) / 2 / 60, pump[2, 1] / area * 3.6e6 + 2,
           T('流量 ÷ セル面積', 'rate ÷ cell area'), ha='center', va='bottom')
    ax.set_xlim(0, tt / 3600)
    ax.set_ylim(0, 60)
    ax.set_xlabel(T('時刻 (h)', 'time (h)'))
    ax.set_ylabel('mm/h')
    ax.legend(loc='upper right')
    F.grid(ax)
    ax.set_title(T('(d) inf: 雨と揚水', '(d) inf: rain, pumping'))


def s_sea(ax):
    p = nml('param_sea.txt')
    nx, dx = int(g(p, 'nx')), g(p, 'dx')
    z0 = g(p, 'z0')
    sw = txt(g(p, 'fn_sw'))[0]
    tide = series(p, 'tival')
    xc = (np.arange(nx) + 0.5) * dx
    w = nx * dx
    F.section(ax, xc, np.full(nx, z0), zmin=0.0, cells=False)
    hmax, hend = tide[:, 1].max(), tide[-1, 1]
    for i in np.nonzero(sw > 0)[0]:
        F.rect(ax, i * dx, z0, dx, hmax - z0, F.WATER, zorder=2)
        F.rect(ax, i * dx, 0, dx, hmax, 'none', ec=F.WATER_LINE, lw=0, hatch='\\\\\\\\', zorder=2.5)
    ax.plot([0, w], [hmax, hmax], color=F.WATER_LINE, ls='--', lw=0.9, zorder=4)
    ax.plot([0, w], [hend, hend], color=F.WATER_LINE, ls=':', lw=1.1, zorder=4)
    F.label(ax, w * 0.98, hmax + 0.04, T('満ち潮 %.0f m' % hmax, 'high tide %.0f m' % hmax), ha='right', va='bottom')
    F.label(ax, w * 0.98, hend + 0.04, T('%.1f m に下げる' % hend, 'lowered to %.1f m' % hend), ha='right',
            va='bottom')
    F.arrow(ax, (dx * 0.5, 1.6), (dx * 6.0, 1.6))
    F.label(ax, dx * 6.5, 1.6, T('%g g/L の水が入る' % (g(p, 'wq_sea_conc') / 1000),
                                 'water enters at %g g/L' % (g(p, 'wq_sea_conc') / 1000)), ha='left', va='center')
    F.label(ax, -3, hmax + 0.12, T('海セル(潮位)', 'sea cell (tide)'), ha='left', va='bottom')
    F.note(ax, w / 2, z0 / 2, T('陸: 地盤高 %.0f m、はじめは乾いている' % z0, 'land: %.0f m high, dry at the start' % z0),
           ha='center', va='center')
    ax.plot([w, w], [0, 2.4], color=F.WALL, lw=2.0, zorder=6)
    ax.set_xlim(-5, w + 5)
    ax.set_ylim(0, 2.4)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('高さ (m)', 'elevation (m)'))
    ax.set_title(T('(e) sea: 西端の海と乾いた陸', '(e) sea: sea at the west end, dry land'))


def s_tide(ax):
    p = nml('param_sea.txt')
    tide = series(p, 'tival')
    z0 = g(p, 'z0')
    tt = g(p, 'tt')
    tf = g(p, 'dt_file')
    ax.plot(tide[:, 0], tide[:, 1], color=F.SERIES[0], lw=1.6, label=T('潮位', 'tide level'))
    ax.axhline(z0, color=F.GROUND_LINE, ls='--', lw=0.9, label=T('陸の地盤高', 'land elevation'))
    for k, t in enumerate(np.arange(tf, tt + 1, tf)):
        ax.axvline(t / 60, color=F.TEXT2, ls=':', lw=0.8, label=T('判定する分布の時刻', 'maps that are judged')
                   if k == 0 else None)
    ax.set_xlim(0, tt / 60)
    ax.set_ylim(0, 2.4)
    ax.set_xlabel(T('時刻 (分)', 'time (min)'))
    ax.set_ylabel(T('潮位 (m)', 'tide level (m)'))
    ax.legend(loc='lower right')
    F.grid(ax)
    ax.set_title(T('(f) sea: 潮位', '(f) sea: tide level'))


def pet_series(p):
    """evts の可能蒸発散の (時刻 s, mm/day) を返す関数と周期・計算時間。"""
    ev = series(p, 'evap_val')
    cyc = dur(g(p, 't_cycle_c'))
    tt = dur(g(p, 'tt_c'))

    def pet(t):
        return np.interp((np.asarray(t, float) % cyc) / 86400.0, ev[:, 0], ev[:, 1])
    return pet, cyc, tt


def s_evts(ax):
    p = nml('param_evts.txt')
    pet, cyc, tt = pet_series(p)
    t = np.linspace(0, tt, 1441)
    ax.plot(t / 3600, pet(t), color=F.SERIES[0], lw=1.6)
    ax.fill_between(t / 3600, 0, pet(t), color=F.SERIES[0], alpha=0.15, lw=0)
    tc = t[t <= cyc]
    per = np.sum(0.5 * (pet(tc[1:]) + pet(tc[:-1])) * np.diff(tc)) / 86400.0   # 1 周期の量 (mm)
    for k in range(int(round(tt / cyc))):
        F.label(ax, (k + 0.5) * cyc / 3600, 30, T('%.0f mm' % per, '%.0f mm' % per), ha='center')
    for k, tv in enumerate(np.arange(cyc, tt + 1, cyc)):
        ax.axvline(tv / 3600, color=F.TEXT2, ls=':', lw=0.8, label=T('判定の時刻', 'judged times') if k == 0 else None)
    ax.set_xlim(0, tt / 3600)
    ax.set_ylim(0, 115)
    ax.set_xticks(np.arange(0, tt / 3600 + 1, 6))
    ax.set_xlabel(T('時刻 (h)', 'time (h)'))
    ax.set_ylabel(T('可能蒸発散 (mm/day)', 'PET (mm/day)'))
    ax.legend(loc='upper right')
    F.grid(ax)
    ax.set_title(T('(g) evts: 周期 %.0f h の三角形' % (cyc / 3600), '(g) evts: triangle, cycle %.0f h' % (cyc / 3600)))


def setup_salt():
    fig = F.plt.figure(figsize=(11.0, 6.6))
    gs = fig.add_gridspec(2, 12, hspace=0.55, wspace=2.2)
    s_sat(fig.add_subplot(gs[0, 0:3]))
    s_dis(fig.add_subplot(gs[0, 3:6]))
    s_inf(fig.add_subplot(gs[0, 6:9]))
    s_inf_forcing(fig.add_subplot(gs[0, 9:12]))
    s_sea(fig.add_subplot(gs[1, 0:4]))
    s_tide(fig.add_subplot(gs[1, 4:8]))
    s_evts(fig.add_subplot(gs[1, 8:12]))
    F.save(fig, 'setup_salt.webp')


# ---------------------------------------------------------------- 判定の量(Check_wqsalt.py と同じ式)
def v_mix(a):
    res, nx, ny, dx, d = a[0], int(a[1]), int(a[2]), float(a[3]), float(a[4])
    t1, n1, t2, n2 = float(a[5]), int(a[6]), float(a[7]), int(a[8])
    mo = {n: CK.moments(CK.read_bil(os.path.join(HERE, res, 'C%04d.bil' % n), nx, ny), dx)
          for n, t in frames(res) if t > 0}
    want = 2.0 * d * (t2 - t1)
    L = ledger(res)
    return dict(mo=mo, d=d, t1=t1, n1=n1, t2=t2, n2=n2, want=want,
                vx=abs(mo[n2][3] - mo[n1][3] - want) / want, vy=abs(mo[n2][4] - mo[n1][4] - want) / want,
                cov=abs(mo[n2][5] - mo[n1][5]) / want, dm=abs(mo[n2][0] - mo[n1][0]) / mo[n1][0],
                led=abs(L['mass_surface_g'][-1] - L['in_point_g'][-1]) / L['in_point_g'][-1])


def v_river(a):
    """川ごとの、出力ごとの川に沿った分散と、判定の量"""
    res, nx, ny, dx, d = a[0], int(a[1]), int(a[2]), float(a[3]), float(a[4])
    t1, n1, t2, n2 = float(a[5]), int(a[6]), float(a[7]), int(a[8])
    c, h = {}, CK.read_bil(os.path.join(HERE, res, 'H%04d.bil' % n2), nx, ny)
    frac = CK.read_bil(os.path.join(HERE, res, 'A0000.bil'), nx, ny)
    lines = CK.rivers(h)
    times = {n: t for n, t in frames(res) if t > 0}
    for n in times:
        c[n] = CK.read_bil(os.path.join(HERE, res, 'C%04d.bil' % n), nx, ny)
    mo = {n: [CK.river_moments(c[n], h, frac, q, dx) for q in lines] for n in times}
    want = 2.0 * d * (t2 - t1)
    L = ledger(res)
    inp = L['in_point_g'][-1]
    return dict(mo=mo, t=times, var=[abs(q2[1] - q1[1] - want) / want for q1, q2 in zip(mo[n1], mo[n2])],
                dm=max(abs(q2[0] - q1[0]) / q1[0] for q1, q2 in zip(mo[n1], mo[n2])),
                dry=np.abs(np.array(c[n2])[np.array(h) <= 0.01]).max(),
                led=abs(L['mass_surface_g'][-1] - inp) / inp, mass=abs(sum(q[0] for q in mo[n2]) - inp) / inp)


def v_uniform(a):
    res, nx, ny, c0 = a[0], int(a[1]), int(a[2]), float(a[3])
    dev = 0.0
    for n in [int(v) for v in a[4:]]:
        c, h = bil(res, 'C%04d.bil' % n, nx, ny), bil(res, 'H%04d.bil' % n, nx, ny)
        dev = max(dev, np.abs(c - c0)[h > 0.01].max() / c0)
    return dict(dev=dev)


def v_wall(a):
    res, nx, ny, dx, ir, n = a[0], int(a[1]), int(a[2]), float(a[3]), int(a[4]), int(a[5])
    c, h = bil(res, 'C%04d.bil' % n, nx, ny), bil(res, 'H%04d.bil' % n, nx, ny)
    inp = ledger(res)['in_point_g'][-1]
    west = c[:, :ir - 1]
    return dict(east=np.abs(c[:, ir:]).max(), spread=(west.max() - west.min()) / west.mean(),
                mass=abs((c * h).sum() * dx * dx - inp) / inp, c=c, ir=ir)


def v_vwall(a):
    res, nx, ny, dx = a[0], int(a[1]), int(a[2]), float(a[3])
    i0, i1, j0, j1, n = (int(x) for x in a[4:9])
    c, h = bil(res, 'C%04d.bil' % n, nx, ny), bil(res, 'H%04d.bil' % n, nx, ny)
    inp = ledger(res)['in_point_g'][-1]
    inside = np.zeros((ny, nx), dtype=bool)
    inside[j0 - 1:j1, i0 - 1:i1] = True
    reg = c[inside]
    return dict(out=np.abs(c[~inside]).max(), spread=(reg.max() - reg.min()) / reg.mean(),
                mass=abs((c * h).sum() * dx * dx - inp) / inp)


def v_gv(a):
    res, nx, ny, dx, n = a[0], int(a[1]), int(a[2]), float(a[3]), int(a[4])
    c, h = bil(res, 'C%04d.bil' % n, nx, ny), bil(res, 'H%04d.bil' % n, nx, ny)
    gv = bil(res, 'A0000.bil', nx, ny)
    L = ledger(res)
    inp, msur = L['in_point_g'][-1], L['mass_surface_g'][-1]
    vol = (gv * h).sum() * dx * dx
    mean = c.mean()
    return dict(spread=(c.max() - c.min()) / mean, conc=abs(mean - inp / vol) / (inp / vol),
                led=abs(msur - inp) / inp, mass=abs((c * gv * h).sum() * dx * dx - inp) / inp)


def sat_formula(t, area, h0, c0, csat, e, dt, dd):
    m0 = c0 * h0 * area
    hb = h0 - e * np.maximum(t - dt, 0.0)
    want = np.where(hb > dd, np.minimum(m0, csat * hb * area), 0.0)
    return np.where(t == 0.0, m0, want)


def v_sat(a):
    res = a[0]
    area, h0, c0, csat, e, dt, dd = [float(v) for v in a[1:8]]
    L = ledger(res)
    t = L['time_s']
    m0 = c0 * h0 * area
    want = sat_formula(t, area, h0, c0, csat, e, dt, dd)
    h = h0 - e * t
    wet = h > dd
    excess = (L['mass_surface_g'][wet] / (h[wet] * area) / csat - 1.0)
    k = int(np.argmax(excess))
    return dict(L=L, m0=m0, args=(area, h0, c0, csat, e, dt, dd),
                worst=np.abs(L['mass_surface_g'] - want).max() / m0,
                close=np.abs(L['mass_surface_g'] + L['mass_pool_g'] - m0).max() / m0,
                led=np.abs(L['precip_g'] - L['dissol_g'] - L['mass_pool_g']).max() / m0,
                nsat=int(((want > 0) & (want < m0)).sum()), ndry=int((want == 0).sum()),
                excess=excess[k], t_ex=t[wet][k], h_ex=h[wet][k])


def v_dis(a):
    res, nx, ny, n = a[0], int(a[1]), int(a[2]), int(a[3])
    csat, h0, bw, be = [float(v) for v in a[4:8]]
    c, b = bil(res, 'C%04d.bil' % n, nx, ny), bil(res, 'B%04d.bil' % n, nx, ny)
    ec = eb = 0.0
    cval = []
    for cols, b0 in ((slice(0, nx // 2), bw), (slice(nx // 2, nx), be)):
        cw = min(csat, b0 * 1000.0 / h0)
        bwant = (b0 - cw * h0 / 1000.0) * 1.0e4
        ec = max(ec, np.abs(c[:, cols] - cw).max() / csat)
        eb = max(eb, np.abs(b[:, cols] - bwant).max() / (bw * 1.0e4))
        cval.append(c[:, cols].mean())
    L = ledger(res)
    m0 = (bw + be) / 2.0 * 1000.0 * nx * ny * 100.0
    tn = dict(frames(res))[n]
    return dict(ec=ec, eb=eb, close=abs(L['mass_surface_g'][-1] + L['mass_pool_g'][-1] - m0) / m0, cval=cval, t=tn)


def v_disk(a):
    res = a[0]
    csat, h0, k, bw, be, dtr = [float(v) for v in a[1:7]]
    out = dict(csat=csat, h0=h0, k=k, probes=[])
    for num, b0 in ((1, bw), (2, be)):
        p = CK.read_probe(os.path.join(HERE, res, 'probes', 'probe%04d.csv' % num))
        cend = min(csat, b0 * 1000.0 / h0)
        t = np.round(np.array(p['t(min)']) * 60.0 / dtr) * dtr
        c = np.array(p['C(mg/L)'])
        want = np.minimum(csat * (1.0 - np.exp(-k * t / h0)), cend)
        out['probes'].append(dict(t=t, c=c, cend=cend, worst=np.abs(c - want).max() / csat))
    return out


def inf_track(m_in, w0, csat, rr, dpump, nstep, cap=True):
    """井戸のセルの地下の質量の推移(Check_wqsalt.py の式。cap=False は上限なしの参考)。"""
    m, w = m_in, w0
    fx = dpump / nstep
    out = [m]
    for _ in range(nstep):
        c = m / w
        m -= (min(c, csat) if cap else c) / rr * fx
        w -= fx
        out.append(m)
    return np.array(out)


def v_inf(a):
    res, nx, ny, n = a[0], int(a[1]), int(a[2]), int(a[3])
    csat, nominal, bw, be, rr, dpump = [float(v) for v in a[4:10]]
    nstep, iw, jw, ie, je = [int(v) for v in a[10:15]]
    cg, hg, b = bil(res, 'Cg%04d.bil' % n, nx, ny), bil(res, 'Hg%04d.bil' % n, nx, ny), bil(res, 'B%04d.bil' % n, nx, ny)
    rain = hg[0, 0]
    cap = csat * rain
    e1 = e2 = e3 = 0.0
    removed = removed_nocap = 0.0
    tracks = []
    for cols, b0, (ip, jp) in ((range(0, nx // 2), bw, (iw, jw)), (range(nx // 2, nx), be, (ie, je))):
        m_in = min(b0 * 1000.0, cap)
        tr = inf_track(m_in, rain, csat, rr, dpump, nstep)
        tn = inf_track(m_in, rain, csat, rr, dpump, nstep, cap=False)
        tracks.append((tr, tn))
        m = tr[-1]
        removed += (m_in - m) * 100.0
        removed_nocap += (m_in - tn[-1]) * 100.0
        for j in range(ny):
            for i in cols:
                pumped = (i + 1, j + 1) == (ip, jp)
                e1 = max(e1, abs(cg[j, i] - (m if pumped else m_in)) / cap)
                e2 = max(e2, abs(hg[j, i] - (rain - dpump if pumped else rain)) / rain)
                e3 = max(e3, abs(b[j, i] / 10.0 - (b0 * 1000.0 - m_in)) / (bw * 1000.0))
    L = ledger(res)
    out = L['out_intake_g'][-1]
    m0 = (bw + be) / 2.0 * 1000.0 * nx * ny * 100.0
    tot = L['mass_surface_g'][-1] + L['mass_pool_g'][-1] + L['mass_gw_g'][-1] + out
    return dict(L=L, tracks=tracks, rain=rain, rain_err=abs(rain - nominal) / nominal, e1=e1, e2=e2, e3=e3,
                out=abs(out - removed) / removed, removed=removed, removed_nocap=removed_nocap,
                close=abs(tot - m0) / m0,
                dis=abs(L['dissol_g'][-1] - L['to_gw_g'][-1]) / L['to_gw_g'][-1], nstep=nstep)


def v_sea(a):
    res, nx, ny, csea = a[0], int(a[1]), int(a[2]), float(a[3])
    dev = 0.0
    for n in [int(v) for v in a[4:]]:
        c, h = bil(res, 'C%04d.bil' % n, nx, ny), bil(res, 'H%04d.bil' % n, nx, ny)
        land = np.abs(c[:, 1:] - csea)[h[:, 1:] > 0.01]
        dev = max(dev, land.max() / csea, np.abs(c[:, 0] - csea).max() / csea)
    L = ledger(res)
    worst = np.abs(L['in_sea_g'] - L['out_sea_g'] - L['mass_surface_g']).max() / L['in_sea_g'].max()
    return dict(L=L, dev=dev, led=worst)


def v_c0map(a):
    res, nx, ny, ir, cw, ce = a[0], int(a[1]), int(a[2]), int(a[3]), float(a[4]), float(a[5])
    dev = 0.0
    for n in [int(v) for v in a[6:]]:
        c = bil(res, 'C%04d.bil' % n, nx, ny)
        dev = max(dev, np.abs(c[:, :ir - 1] - cw).max() / cw, np.abs(c[:, ir:] - ce).max() / ce)
    return dict(dev=dev)


def v_evts(a):
    res, area, h0, total = a[0], float(a[1]), float(a[2]), float(a[3])
    L = ledger(res, 'evap.csv')
    t, v = L['time_s'], L['ev_total_m3']
    tend = t[-1]
    errs = []
    for frac in (0.5, 1.0):
        k = int(np.argmin(np.abs(t - frac * tend)))
        errs.append(abs(v[k] - frac * total * area) / (total * area))
    s_last = None
    for line in open(os.path.join(HERE, res, 'Log.txt')):
        p = line.split()
        if len(p) >= 3 and p[0].count(':') == 2 and p[1].endswith('%'):
            s_last = float(p[2])
    return dict(L=L, half=errs[0], end=errs[1], s=abs(s_last - (h0 - total)), area=area)


def values():
    A = check_args()
    return dict(mix=v_mix(A['result_mix'][1]), mixflow=v_uniform(A['result_mixflow'][1]),
                mixwall=v_wall(A['result_mixwall'][1]), mixbank=v_vwall(A['result_mixbank'][1]),
                mixsea=v_vwall(A['result_mixsea'][1]), mixplot=v_vwall(A['result_mixplot'][1]),
                mixgv=v_gv(A['result_mixgv'][1]),
                mixwd=v_gv(A['result_mixwd'][1]), mixriv=v_river(A['result_mixriv'][1]), sat=v_sat(A['result_sat'][1]), dis=v_dis(A['result_dis'][1]),
                disk=v_disk(A['result_disk'][1]), inf=v_inf(A['result_inf'][1]), sea=v_sea(A['result_sea'][1]),
                c0map=v_c0map(A['result_c0map'][1]), evts=v_evts(A['result_evts'][1]))


# ---------------------------------------------------------------- 結果図 1: 理論・式との比較
def r_mix(ax, v, riv):
    ts = {n: t for n, t in frames('result_mix')}
    ns = sorted(v['mo'])
    t = np.array([ts[n] for n in ns])
    vx = np.array([v['mo'][n][3] for n in ns])
    vy = np.array([v['mo'][n][4] for n in ns])
    s1 = v['mo'][v['n1']][3]
    tl = np.linspace(t[0] - 50, t[-1] + 50, 2)
    ax.plot(tl, s1 + 2.0 * v['d'] * (tl - v['t1']), color=F.THEORY, lw=1.0,
            label=T('理論 $\\sigma^2(t_1) + 2D(t - t_1)$', 'theory $\\sigma^2(t_1) + 2D(t - t_1)$'))
    ax.plot(t, vx, 'o', ms=7, mfc='none', mew=1.4, color=F.SERIES[0], label=T('x 方向', 'x direction'))
    ax.plot(t, vy, '+', ms=9, mew=1.4, color=F.SERIES[1], label=T('y 方向', 'y direction'))
    for k, (mk, ms) in enumerate((('s', 11), ('D', 15), ('o', 24))):
        ax.plot([riv['t'][n] for n in sorted(riv['mo'])], [riv['mo'][n][k][1] for n in sorted(riv['mo'])], mk, ms=ms,
                mfc='none', mew=1.2, color=F.SERIES[2 + k], label='mixriv: ' + T(*RIVER[k]))
    F.note(ax, 0.97, 0.05, T('増分の相対差\nmix %s\nmixriv %s 以下' % (sci(max(v['vx'], v['vy'])), sci(max(riv['var']))),
                             'relative difference\nof the increment:\nmix %s, mixriv ≤ %s'
                             % (sci(max(v['vx'], v['vy'])), sci(max(riv['var'])))),
           transform=ax.transAxes, ha='right', va='bottom')
    ax.set_xlabel(T('時刻 (s)', 'time (s)'))
    ax.set_ylabel(T('分布の分散 (m²)', 'variance of the map (m²)'))
    ax.set_ylim(100, 1000)
    ax.legend(loc='upper left', markerscale=0.45)
    F.grid(ax)
    ax.set_title(T('(a) mix・mixriv: 分散の増え方', '(a) mix, mixriv: growth of the variance'))


def r_sat(ax, v):
    L = v['L']
    area = v['args'][0]
    t = L['time_s']
    tf = np.arange(0.0, t[-1] + 1.0, v['args'][5])
    mf = sat_formula(tf, *v['args'])
    ax.plot(tf / 3600, mf / area / 1000, color=F.THEORY, lw=1.0, label=T('式(水柱)', 'formula (column)'))
    ax.plot(tf / 3600, (v['m0'] - mf) / area / 1000, color=F.THEORY, lw=1.0, ls='--',
            label=T('式(析出物)', 'formula (precipitate)'))
    ax.plot(t / 3600, L['mass_surface_g'] / area / 1000, 'o', ms=4, color=F.SERIES[0],
            label=T('水柱の物質', 'in the water column'))
    ax.plot(t / 3600, L['mass_pool_g'] / area / 1000, 's', ms=3.6, color=F.SERIES[1],
            label=T('析出物', 'precipitate'))
    F.note(ax, 0.03, 0.42, T('出力の濃度は $C_s$ を最大\n%.1f %% 超える(%.2f h、\n水深 %.1f cm。判定しない)'
                             % (100 * v['excess'], v['t_ex'] / 3600, 100 * v['h_ex']),
                             'output concentration\nexceeds $C_s$ by up to\n%.1f %% (%.2f h, depth\n%.1f cm; not judged)'
                             % (100 * v['excess'], v['t_ex'] / 3600, 100 * v['h_ex'])),
           transform=ax.transAxes, ha='left', va='center')
    ax.set_xlabel(T('時刻 (h)', 'time (h)'))
    ax.set_ylabel('kg/m²')
    ax.set_xlim(0, t[-1] / 3600)
    ax.legend(loc='center left', bbox_to_anchor=(0.0, 0.8))
    F.grid(ax)
    ax.set_title(T('(b) sat: 水柱と析出物の物質', '(b) sat: water column and precipitate'))


def r_disk(ax, v, vd):
    tf = np.linspace(0, 6000, 601)
    names = (T('disk 西(P1)', 'disk west'), T('disk 東(P2)', 'disk east'))
    for n, pr in enumerate(v['probes']):
        want = np.minimum(v['csat'] * (1.0 - np.exp(-v['k'] * tf / v['h0'])), pr['cend'])
        ax.plot(tf / 60, want / 1000, color=F.THEORY, lw=1.0,
                label=T('解析解', 'analytic') if n == 0 else None)
        ax.plot(pr['t'] / 60, pr['c'] / 1000, 'o' if n == 0 else 's', ms=3.8, color=F.SERIES[n], label=names[n],
                zorder=4)
    for n, c in enumerate(vd['cval']):
        ax.plot([vd['t'] / 60], [c / 1000], '^', ms=7, color=F.SERIES[n], mec=F.TEXT, mew=0.6, zorder=5,
                label=T('dis(瞬時)', 'dis (instant.)') if n == 0 else None)
    F.note(ax, 0.97, 0.6, T('差の最大 / $C_s$\n西 %s・東 %s' % (sci(v['probes'][0]['worst']), sci(v['probes'][1]['worst'])),
                             'max difference / $C_s$\nwest %s, east %s'
                             % (sci(v['probes'][0]['worst']), sci(v['probes'][1]['worst']))),
           transform=ax.transAxes, ha='right', va='center')
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 320)
    ax.set_xlabel(T('時刻 (分)', 'time (min)'))
    ax.set_ylabel(T('濃度 (g/L)', 'concentration (g/L)'))
    ax.legend(loc='lower right')
    F.grid(ax)
    ax.set_title(T('(c) dis・disk: 析出物の溶解', '(c) dis, disk: dissolution'))


def r_inf(ax, v):
    p = nml('param_inf.txt')
    dt = g(p, 'dt')
    pump = series(p, 'gwp_val', 1)
    t0 = pump[1, 0] * 60.0                               # 揚水の始まり(s)
    area = g(p, 'dx') * g(p, 'dy')
    tt = dur(g(p, 'tt_c'))
    tn = t0 + dt * np.arange(v['nstep'] + 1)
    cap = sum((tr[0] - tr) for tr, _ in v['tracks']) * area / 1000
    nocap = sum((tn_[0] - tn_) for _, tn_ in v['tracks']) * area / 1000
    ext = lambda y: (np.concatenate([[0, t0], tn, [tt]]) / 3600, np.concatenate([[0, 0], y, [y[-1]]]))  # noqa: E731
    F.rect(ax, t0 / 3600, 0, (tn[-1] - t0) / 3600, 480, F.WINDOW, zorder=0)
    ax.plot(*ext(nocap), color=F.TEXT2, lw=1.0, ls='--', label=T('上限なしの場合(式の参考)', 'without the cap (formula, reference)'))
    ax.plot(*ext(cap), color=F.THEORY, lw=1.0, label=T('式(濃度の上限 $C_s$)', 'formula (cap $C_s$)'))
    L = v['L']
    ax.plot(L['time_s'] / 3600, L['out_intake_g'] / 1000, 'o', ms=5, color=F.SERIES[0],
            label=T('台帳 out_intake_g', 'ledger out_intake_g'), zorder=4)
    F.note(ax, (t0 + tn[-1]) / 2 / 3600, 12, T('揚水', 'pumping'), ha='center', va='bottom')
    F.note(ax, 0.03, 0.45, T('2 本の合計\n%.1f kg\n(上限なしなら %.1f kg)' % (v['removed'] / 1000, v['removed_nocap'] / 1000),
                             'total of 2 wells\n%.1f kg (%.1f kg\nwithout the cap)'
                             % (v['removed'] / 1000, v['removed_nocap'] / 1000)),
           transform=ax.transAxes, ha='left', va='center')
    ax.set_xlim(0, tt / 3600)
    ax.set_ylim(0, 480)
    ax.set_xlabel(T('時刻 (h)', 'time (h)'))
    ax.set_ylabel(T('井戸が運び出した累積 (kg)', 'cumulative removal by wells (kg)'))
    ax.legend(loc='upper left')
    F.grid(ax)
    ax.set_title(T('(d) inf: 井戸の運び出し', '(d) inf: removal by the wells'))


def r_sea(ax, v):
    L = v['L']
    t = L['time_s'] / 60
    ax.plot(t, L['in_sea_g'] / 1e6, color=F.SERIES[0], lw=1.4, label=T('海から入った量 in_sea_g', 'entered from the sea in_sea_g'))
    ax.plot(t, L['out_sea_g'] / 1e6, color=F.SERIES[1], lw=1.4, label=T('海へ出た量 out_sea_g', 'left to the sea out_sea_g'))
    ax.plot(t, (L['in_sea_g'] - L['out_sea_g']) / 1e6, color=F.THEORY, lw=1.0, ls='--',
            label=T('入 − 出', 'in − out'))
    ax.plot(t, L['mass_surface_g'] / 1e6, 'o', ms=3.5, color=F.SERIES[2],
            label=T('地表の質量 mass_surface_g', 'surface mass mass_surface_g'))
    F.note(ax, 0.97, 0.04, T('差の最大 / 入った量 = %s' % sci(v['led']), 'max difference / entered = %s' % sci(v['led'])),
           transform=ax.transAxes, ha='right', va='bottom')
    ax.set_xlim(0, t[-1])
    ax.set_ylim(0, 1600)
    ax.set_xlabel(T('時刻 (分)', 'time (min)'))
    ax.set_ylabel(T('質量 (t)', 'mass (t)'))
    ax.legend(loc='upper left', ncol=1)
    F.grid(ax)
    ax.set_title(T('(e) sea: 台帳', '(e) sea: ledger'))


def r_evts(ax, v):
    p = nml('param_evts.txt')
    pet, cyc, tt = pet_series(p)
    dt = g(p, 'dt')
    area = v['area']
    tf = np.arange(0.0, tt + 1.0, 1.0)
    integ = np.concatenate([[0.0], np.cumsum(0.5 * (pet(tf[1:]) + pet(tf[:-1])))]) / 86400.0   # mm
    L = v['L']
    t = L['time_s']
    got = L['ev_total_m3'] / area * 1000.0
    want = np.interp(t, tf, integ)
    ax.plot(tf / 3600, dt / 2.0 * pet(tf) / 86400.0, color=F.THEORY, lw=1.0,
            label=T('$(\\Delta t/2)\\,\\mathrm{PET}(t)$', '$(\\Delta t/2)\\,\\mathrm{PET}(t)$'))
    ax.plot(t / 3600, got - want, 'o', ms=5, color=F.SERIES[0], label=T('累積 − 積分', 'cumulative − integral'))
    for k, tv in enumerate(np.arange(cyc, tt + 1, cyc)):
        ax.axvline(tv / 3600, color=F.TEXT2, ls=':', lw=0.8, label=T('判定の時刻', 'judged times') if k == 0 else None)
    F.note(ax, 0.02, 0.98, T('累積(evap.csv)\n%.0f h: %.6f mm\n%.0f h: %.6f mm' % (cyc / 3600, np.interp(cyc, t, got),
                                                                               tt / 3600, got[-1]),
                            'cumulative (evap.csv)\n%.0f h: %.6f mm\n%.0f h: %.6f mm' % (cyc / 3600, np.interp(cyc, t, got),
                                                                                        tt / 3600, got[-1])),
           transform=ax.transAxes, ha='left', va='top')
    ax.set_xlim(0, tt / 3600)
    ax.set_ylim(-0.004, 0.095)
    ax.set_xticks(np.arange(0, tt / 3600 + 1, 6))
    ax.set_xlabel(T('時刻 (h)', 'time (h)'))
    ax.set_ylabel(T('累積蒸発量 − 積分 (mm)', 'cumulative evaporation − integral (mm)'))
    ax.legend(loc='upper left', bbox_to_anchor=(0.0, 0.78))
    F.grid(ax)
    ax.set_title(T('(f) evts: 累積と積分の差', '(f) evts: cumulative minus integral'))


def result(v):
    fig, ax = F.figure(2, 3, width=11.0, height=7.0, gridspec_kw=dict(hspace=0.45, wspace=0.32))
    r_mix(ax[0, 0], v['mix'], v['mixriv'])
    r_sat(ax[0, 1], v['sat'])
    r_disk(ax[0, 2], v['disk'], v['dis'])
    r_inf(ax[1, 0], v['inf'])
    r_sea(ax[1, 1], v['sea'])
    r_evts(ax[1, 2], v['evts'])
    F.save(fig, 'result.webp')


# ---------------------------------------------------------------- 結果図 2: 全判定の値と許容
def rows_left(v):
    m, w = v['mix'], v['mixwall']
    out = [(T('mix: x 方向の分散の増分', 'mix: increment of variance, x'), m['vx'], TOL['var']),
           (T('mix: y 方向の分散の増分', 'mix: increment of variance, y'), m['vy'], TOL['var']),
           (T('mix: 共分散の増分', 'mix: increment of covariance'), m['cov'], TOL['var']),
           (T('mix: 分布の質量の変化', 'mix: change of the map mass'), m['dm'], TOL['mass']),
           (T('mix: 台帳(地表 − 投入)', 'mix: ledger (surface − injected)'), m['led'], TOL['ledger']),
           (T('mixflow: 濃度のずれ', 'mixflow: deviation of C'), v['mixflow']['dev'], TOL['uniform']),
           (T('mixwall: 尾根の東の濃度', 'mixwall: concentration east'), w['east'], 0.0),
           (T('mixwall: 西の濃度の幅', 'mixwall: spread of C, west'), w['spread'], TOL['spread_wall']),
           (T('mixwall: 分布の質量 − 投入', 'mixwall: map mass − injected'), w['mass'], TOL['mass'])]
    for c in ('mixbank', 'mixsea', 'mixplot'):
        b = v[c]
        out += [(T('%s: 壁の外の濃度' % c, '%s: concentration outside' % c), b['out'], 0.0),
                (T('%s: 中の濃度の幅' % c, '%s: spread of C, inside' % c), b['spread'], TOL['spread_wall']),
                (T('%s: 分布の質量 − 投入' % c, '%s: map mass − injected' % c), b['mass'], TOL['mass'])]
    for c in ('mixgv', 'mixwd'):
        g_ = v[c]
        out += [(T('%s: 濃度の幅' % c, '%s: spread of C' % c), g_['spread'], TOL['gv']),
                (T('%s: 濃度 − 投入 ÷ 体積' % c, '%s: C − injected ÷ volume' % c), g_['conc'], TOL['gv']),
                (T('%s: 台帳(地表 − 投入)' % c, '%s: ledger (surface − injected)' % c), g_['led'], TOL['ledger']),
                (T('%s: 分布の質量 − 投入' % c, '%s: map mass − injected' % c), g_['mass'], TOL['mass'])]
    r = v['mixriv']
    out += [(T('mixriv: %sの分散の増分' % ja, 'mixriv: variance, %s' % en), q, TOL['var'])
            for (ja, en), q in zip(RIVER, r['var'])]
    return out + [(T('mixriv: 川ごとの質量の変化', 'mixriv: change of the river mass'), r['dm'], TOL['mass']),
                  (T('mixriv: 陸の濃度', 'mixriv: concentration on the land'), r['dry'], 0.0),
                  (T('mixriv: 台帳(地表 − 投入)', 'mixriv: ledger (surface − injected)'), r['led'], TOL['ledger']),
                  (T('mixriv: 分布の質量 − 投入', 'mixriv: map mass − injected'), r['mass'], TOL['mass'])]


def rows_right(v):
    s, d, k, i, e = v['sat'], v['dis'], v['disk'], v['inf'], v['evts']
    return [(T('c0map: 濃度のずれ', 'c0map: deviation of C'), v['c0map']['dev'], TOL['c0map']),
            (T('sea: 濃度のずれ(陸・海)', 'sea: deviation of C (land, sea)'), v['sea']['dev'], TOL['sea']),
            (T('sea: 台帳(入 − 出 − 地表)', 'sea: ledger (in − out − surface)'), v['sea']['led'], TOL['sea_ledger']),
            (T('sat: 水柱の物質 − 式', 'sat: water column − formula'), s['worst'], TOL['sat']),
            (T('sat: 水柱 + 析出物 − 初期量', 'sat: column + precipitate − initial'), s['close'], TOL['sat']),
            (T('sat: 析出 − 溶解 − 析出物', 'sat: precip − dissol − precipitate'), s['led'], TOL['sat']),
            (T('dis: 濃度 − 式', 'dis: concentration − formula'), d['ec'], TOL['dis']),
            (T('dis: 残った析出物 − 式', 'dis: precipitate left − formula'), d['eb'], TOL['dis']),
            (T('dis: 水柱 + 析出物 − 初期量', 'dis: column + precipitate − initial'), d['close'], TOL['dis_close']),
            (T('disk: 西のプローブ − 解析解', 'disk: west probe − analytic'), k['probes'][0]['worst'], TOL['disk']),
            (T('disk: 東のプローブ − 解析解', 'disk: east probe − analytic'), k['probes'][1]['worst'], TOL['disk']),
            (T('inf: 浸透した雨 − 名目', 'inf: infiltrated rain − nominal'), i['rain_err'], TOL['rain']),
            (T('inf: 地下の質量 Cg − 式', 'inf: groundwater mass Cg − formula'), i['e1'], TOL['inf']),
            (T('inf: 地下貯留 Hg − 式', 'inf: groundwater storage Hg − formula'), i['e2'], TOL['inf']),
            (T('inf: 析出物 B − 式', 'inf: precipitate B − formula'), i['e3'], TOL['inf']),
            (T('inf: 井戸の運び出し − 式', 'inf: removal by wells − formula'), i['out'], TOL['inf_ledger']),
            (T('inf: 全体の閉合', 'inf: closure of the whole'), i['close'], TOL['inf_ledger']),
            (T('inf: 溶解 − 浸透', 'inf: dissolution − infiltration'), i['dis'], TOL['inf_ledger']),
            (T('evts: 累積 − 式(周期の終わり)', 'evts: cumulative − formula (cycle end)'), e['half'], TOL['evts']),
            (T('evts: 累積 − 式(計算の終わり)', 'evts: cumulative − formula (end)'), e['end'], TOL['evts']),
            (T('evts: 貯留高 − 式(m)', 'evts: storage height − formula (m)'), e['s'], TOL['evts_s'])]


def check_panel(ax, rows, title):
    floor, top = -21, 1
    for n, (lab, val, tol) in enumerate(rows):
        if tol > 0:
            ax.barh(n, np.log10(tol) - floor, left=floor, height=0.62, color=F.BAND, zorder=1)
        x = np.log10(val) if val > 0 else floor + 0.6
        ax.plot([x], [n], 'o', ms=5.5, color=F.SERIES[0], mfc=F.SERIES[0] if val > 0 else 'white', mew=1.2, zorder=4)
        ttxt = (T('許容 0', 'tol. 0') if tol == 0 else T('許容 %s' % sci(tol, 0), 'tol. %s' % sci(tol, 0)))
        F.note(ax, max(x, np.log10(tol) if tol > 0 else floor) + 0.5, n, '%s(%s)' % (sci(val), ttxt) if not F.EN
               else '%s (%s)' % (sci(val), ttxt), ha='left', va='center', fontsize=7)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows], fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlim(floor, top + 6.5)
    ticks = list(range(-20, 1, 5))
    ax.set_xticks(ticks)
    ax.set_xticklabels(['1e%d' % t if t else '1' for t in ticks])
    ax.set_xlabel(T('判定の値(対数。白丸は 0)', 'judged value (log; open circle = 0)'))
    F.grid(ax, axis='x')
    ax.set_title(title)


def result_check(v):
    fig, ax = F.figure(1, 2, width=11.0, height=8.0, gridspec_kw=dict(wspace=1.05))
    check_panel(ax[0], rows_left(v), T('(a) 水平の混合', '(a) Horizontal mixing'))
    check_panel(ax[1], rows_right(v), T('(b) 初期濃度・海・析出・溶解・浸透・蒸発散',
                                        '(b) Initial values, sea, precipitation, dissolution,\ninfiltration, evaporation'))
    ax[1].legend(handles=[Patch(fc=F.BAND, ec='none'),
                          Line2D([], [], ls='none', marker='o', color=F.SERIES[0])],
                 labels=[T('許容(行ごと)', 'tolerance (per row)'), T('判定の値', 'judged value')],
                 loc='upper left', bbox_to_anchor=(-0.9, -0.1), ncol=2)
    F.save(fig, 'result_check.webp')


if __name__ == '__main__':
    setup()
    setup_salt()
    if os.path.exists(os.path.join(HERE, 'result_evts', 'evap.csv')):
        vals = values()
        result(vals)
        result_check(vals)
    else:
        print('result_evts/evap.csv not found; run ./Run.sh first (only the setup figures were drawn)')
