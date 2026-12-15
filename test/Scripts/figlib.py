#!/usr/bin/env python3
"""検証ケース(test/<case>)の README の図の共通部品。

各ケースの Fig.py から使う(matplotlib・numpy のみ。計算本体の外で、CI では回さない):

    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Scripts'))
    import figlib as F

    fig, ax = F.figure(1, 2, width=11.0, height=4.0)
    ax[0].set_title(F.T('(a) 平面', '(a) Plan'))
    ...
    F.save(fig, 'setup.svg')     # 引数なし: figs/setup.svg、引数 en: en/figs/setup.svg

規約(developer.md §35.19・§34.10):
- 配置図は figs/setup.*(2 枚以上なら setup_*.*)、結果図はそれ以外の名前にする。
- 形式は名前の拡張子で選ぶ: 線・点・文字だけの図は .svg、地図・場など面を塗る図(imshow・pcolormesh・
  contourf・陰影図)と点や線の極端に多い図は .webp(可逆)。迷ったら .svg で保存し、save が止めたら .webp に
  する(書き方は figsave.py)。.png は旧来の図のため(新しい図には使わない)。
- 日本語版は `python3 Fig.py`、英語版は `python3 Fig.py en`。描画処理とデータは共通で、
  切り替わるのはラベル(T)と出力先(save)だけ(docs/multilingual.md)。
- 色は dataviz の既定。分類色は SERIES の順に使う(順を飛ばさない)。理論・解析解は THEORY、
  許容の幅は BAND、格子線は GRID。配置図の地盤・水・壁は GROUND・WATER・WALL。
- 文字は TEXT・TEXT2 で書き、系列の色では書かない。2 本以上の系列には凡例を付ける。
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figsave  # noqa: E402

EN = 'en' in sys.argv[1:]
DPI = 120


def T(ja, en):
    """日本語版と英語版のラベルを切り替える。"""
    return en if EN else ja


# dataviz の既定の色(分類色は固定の順。色覚の多様性で隣り合う色が区別できる順)
SERIES = ('#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647')
THEORY = '#262626'      # 理論・解析解の線
TEXT = '#191919'
TEXT2 = '#666666'
GRID = '#e4e3df'
BAND = '#e9e9e9'        # 許容の幅
WATER = '#b6d5f8'       # 水(配置図)
WATER_LINE = '#257de0'  # 水面
GROUND = '#ddd7cb'      # 地盤
GROUND_LINE = '#8c8578'
HIGH = '#bdb5a6'        # 乾いた高い地盤・河岸
WALL = '#4d4a45'        # 壁・閉じた境界
FLOW = '#1757ac'        # 流入・流出の矢印
WINDOW = '#fbeccb'      # 計測区間などの範囲

matplotlib.rcParams.update({
    'font.family': ['DejaVu Sans'] if EN else ['IPAGothic', 'DejaVu Sans'],
    'font.size': 9,
    'axes.titlesize': 10,
    'axes.titlelocation': 'left',
    'axes.labelsize': 9,
    'axes.unicode_minus': False,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'axes.edgecolor': TEXT2,
    'axes.labelcolor': TEXT,
    'xtick.color': TEXT2,
    'ytick.color': TEXT2,
    'xtick.labelcolor': TEXT,
    'ytick.labelcolor': TEXT,
    'legend.fontsize': 8,
    'legend.frameon': False,
    'savefig.facecolor': 'white',
})


def figure(nrows=1, ncols=1, width=11.0, height=4.0, **kw):
    """図と軸を作る(plt.subplots と同じ。大きさはインチ)。"""
    return plt.subplots(nrows, ncols, figsize=(width, height), **kw)


def figdir():
    """出力先: Fig.py のあるケースの figs/(引数 en なら en/figs/)。"""
    base = os.path.dirname(os.path.abspath(sys.argv[0]))
    return os.path.join(base, 'en', 'figs') if EN else os.path.join(base, 'figs')


def save(fig, name, dpi=DPI):
    """図を figdir()/name に書いて閉じ、書いたパスを返す(形式は拡張子で選ぶ。figsave.save)。"""
    path = os.path.join(figdir(), name)
    try:
        figsave.save(fig, path, dpi=dpi, bbox_inches='tight', pad_inches=0.1)
    finally:
        plt.close(fig)
    print(path)
    return path


def grid(ax, axis='both'):
    """控えめな格子線。"""
    ax.grid(color=GRID, lw=0.6, axis=axis)
    ax.set_axisbelow(True)


def band(ax, lo, hi, label=None, axis='y'):
    """許容の幅(lo〜hi)を淡く塗る。axis='x' なら縦の帯。"""
    if axis == 'y':
        return ax.axhspan(lo, hi, color=BAND, lw=0, zorder=0, label=label)
    return ax.axvspan(lo, hi, color=BAND, lw=0, zorder=0, label=label)


def note(ax, x, y, text, **kw):
    """小さな補足の文字(TEXT2)。"""
    kw.setdefault('fontsize', 8)
    kw.setdefault('color', TEXT2)
    return ax.text(x, y, text, **kw)


def label(ax, x, y, text, **kw):
    """図の中の名前の文字(TEXT。白い下地で線に重ねても読める)。"""
    kw.setdefault('fontsize', 8)
    kw.setdefault('color', TEXT)
    kw.setdefault('bbox', dict(fc='white', ec='none', pad=0.6, alpha=0.85))
    kw.setdefault('zorder', 10)
    return ax.text(x, y, text, **kw)


def arrow(ax, p0, p1, text=None, color=FLOW, lw=1.6, text_xy=None, **kw):
    """p0 から p1 への矢印(流入・流出など)。text は text_xy(既定は p0 の位置)に書く。"""
    ax.annotate('', xy=p1, xytext=p0,
                arrowprops=dict(arrowstyle='-|>', color=color, lw=lw, shrinkA=0, shrinkB=0,
                                mutation_scale=11))
    if text:
        kw.setdefault('ha', 'center')
        kw.setdefault('va', 'bottom')
        label(ax, *(text_xy or p0), text, **kw)


def dim(ax, p0, p1, text, offset=(0.0, 0.0), color=TEXT2, **kw):
    """寸法線(両矢印)と、その中央の値。"""
    ax.annotate('', xy=p1, xytext=p0,
                arrowprops=dict(arrowstyle='<|-|>', color=color, lw=0.8, shrinkA=0, shrinkB=0,
                                mutation_scale=7))
    kw.setdefault('ha', 'center')
    kw.setdefault('va', 'center')
    label(ax, (p0[0] + p1[0]) / 2 + offset[0], (p0[1] + p1[1]) / 2 + offset[1], text, **kw)


def probe(ax, x, y, text=None, color=TEXT, **kw):
    """計測点(プローブ)の印と名前。"""
    ax.plot([x], [y], marker='o', ms=5, color=color, mec='white', mew=0.8, ls='none', zorder=5)
    if text:
        kw.setdefault('ha', 'left')
        kw.setdefault('va', 'bottom')
        label(ax, x, y, ' ' + text, **kw)


def steps(xc, v):
    """セル中心 xc の値 v を、セルごとに平らな階段(描画用の折れ線)にする。"""
    xc = np.asarray(xc, float)
    v = np.asarray(v, float)
    d = np.diff(xc)
    xe = np.concatenate([[xc[0] - d[0] / 2], (xc[:-1] + xc[1:]) / 2, [xc[-1] + d[-1] / 2]])
    return np.repeat(xe, 2)[1:-1], np.repeat(v, 2)


def section(ax, xc, zb, eta=None, zmin=None, cells=True, ground=GROUND):
    """断面図: 地盤 zb を塗り、水位 eta が地盤を超える所に水を塗る。

    xc はセル中心の座標。cells=True なら各セルを平らに描き、セルの境を細い線で示す
    (ラスタの地形はセルごとに一定なので、配置図は階段で描く)。
    """
    zb = np.asarray(zb, float)
    if zmin is None:
        zmin = zb.min() - 0.25 * max(zb.max() - zb.min(), 1.0)
    if cells:
        xs, zs = steps(xc, zb)
    else:
        xs, zs = np.asarray(xc, float), zb
    ax.fill_between(xs, zmin, zs, color=ground, lw=0, zorder=1)
    ax.plot(xs, zs, color=GROUND_LINE, lw=0.9, zorder=3)
    if eta is not None:
        es = steps(xc, eta)[1] if cells else np.asarray(eta, float)
        wet = es > zs + 1e-12
        ax.fill_between(xs, zs, es, where=wet, color=WATER, lw=0, zorder=2, interpolate=False)
        ew = np.where(wet, es, np.nan)
        ax.plot(xs, ew, color=WATER_LINE, lw=1.2, zorder=4)
    if cells:
        d = np.diff(np.asarray(xc, float))
        xe = np.concatenate([[xc[0] - d[0] / 2], (np.asarray(xc[:-1]) + np.asarray(xc[1:])) / 2,
                             [xc[-1] + d[-1] / 2]])
        top = np.maximum(zb, zb if eta is None else np.asarray(eta, float))
        tops = np.concatenate([[top[0]], np.maximum(top[:-1], top[1:]), [top[-1]]])
        ax.vlines(xe, zmin, tops, color='white', lw=0.6, zorder=3.5)
    return zmin


def cellgrid(ax, x0, x1, y0, y1, dx=1.0, dy=1.0, color=GRID, lw=0.5):
    """矩形 [x0, x1] × [y0, y1] にセルの格子線を引く。"""
    for x in np.arange(x0, x1 + 0.5 * dx, dx):
        ax.plot([x, x], [y0, y1], color=color, lw=lw, zorder=3)
    for y in np.arange(y0, y1 + 0.5 * dy, dy):
        ax.plot([x0, x1], [y, y], color=color, lw=lw, zorder=3)


def rect(ax, x0, y0, w, h, color, ec='none', lw=0.0, zorder=1, **kw):
    """塗りつぶした矩形(地盤・水・範囲の帯など)。"""
    from matplotlib.patches import Rectangle
    p = Rectangle((x0, y0), w, h, fc=color, ec=ec, lw=lw, zorder=zorder, **kw)
    ax.add_patch(p)
    return p


def links(ax, xc, yc, d=1.0, blocked=(), widths=None, color=FLOW, lw=1.4):
    """ENC 格子の 1 つのセルの 8 方向のエッジ(セル中心から隣のセル中心への線)を描く。

    blocked は塞がれた向き('E','NE','N','NW','W','SW','S','SE')の集合で、点線と × で描く。
    widths は向きごとの線の太さの倍率(通過幅の大小を見せるとき)。
    """
    dirs = {'E': (1, 0), 'NE': (1, 1), 'N': (0, 1), 'NW': (-1, 1),
            'W': (-1, 0), 'SW': (-1, -1), 'S': (0, -1), 'SE': (1, -1)}
    for k, (ix, iy) in dirs.items():
        x1, y1 = xc + ix * d, yc + iy * d
        w = lw * (widths.get(k, 1.0) if widths else 1.0)
        if k in blocked:
            ax.plot([xc, x1], [yc, y1], color=TEXT2, lw=0.9, ls=(0, (2, 2)), zorder=6)
            ax.plot([(xc + x1) / 2], [(yc + y1) / 2], marker='x', ms=6, mew=1.4, color=WALL, zorder=7)
        else:
            ax.plot([xc, x1], [yc, y1], color=color, lw=w, solid_capstyle='round', zorder=6)
    ax.plot([xc], [yc], marker='o', ms=5, color=color, mec='white', mew=0.8, zorder=8)
