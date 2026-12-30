"""漂流物の行き先の確率の章(docs/users_guide/drifters.md)の図。

Regenerate only this page with make_guide_figs.py drifters.
`python3 fig_drifters.py` prints the widths quoted in the page.

図 1(drifters_scheme): (a) 漂流物の数の内訳と移り変わり。(b)〜(d) 喫水と水深の関係の 3 つの場面(浅い岸、薄い越流、
水が引いたとき)。模式図で、計算結果ではない。
"""
import math
from _terms import *
from _schematic import curve

GRAVITY, ROUGH = 9.8, 0.025          # 広がりの目安の表の、重力加速度と Manning の粗度係数
RED = '#b5361c'

T = {'ja': {
 'a': '(a) 漂流物の数の内訳', 'b': '(b) 浅い岸へは入らない', 'c': '(c) 薄い越流では越えない', 'd': '(d) 水が引くと座礁する',
 'wait': '出発前', 'wait2': '(初めの場所。動かない)', 'float': '流れている分', 'float2': '(水と同じ速さで動き、広がる)',
 'strand': '座礁した分', 'strand2': '(動かない)', 'left': '出た数', 'left2': '(海・領域の外・ダム)', 'arr': '着いた数', 'arr2': '(着いたら終わりの区域)',
 'go': '水深 ≥ 喫水、かつ\n動き出す時刻・流速', 'down': '水深 < 喫水', 'up': '水深 ≥ 喫水',
 'sum': '5 つの和は、いつも初めの数に等しい。1 隻なら、どれも確率になる。',
 'draft': '喫水', 'shore': '水深が喫水より浅いセルの\n手前で止まる(浮いたまま、\n岸に沿っては動ける)',
 'weir': '天端の上の水深が喫水より\n浅ければ、水だけが越える', 'before': '引く前の水面', 'after': '引いた後の水面',
 'dry': '水深が喫水より浅くなった\nセルの分は、その場に残る。\n水が戻れば、また流れる'},
 'en': {
 'a': '(a) Where the drifters are counted', 'b': '(b) They do not enter a shallow shore', 'c': '(c) They do not cross a thin overflow', 'd': '(d) They strand when the water falls',
 'wait': 'waiting', 'wait2': '(at the start; not moving)', 'float': 'floating', 'float2': '(moves with the water and spreads)',
 'strand': 'stranded', 'strand2': '(not moving)', 'left': 'left', 'left2': '(sea, outside, dam)', 'arr': 'arrived', 'arr2': '(zone where they end)',
 'go': 'depth ≥ draft,\nand the time and\nspeed to start', 'down': 'depth < draft', 'up': 'depth ≥ draft',
 'sum': 'The five always add up to the number at the start. For one ship, each is a probability.',
 'draft': 'draft', 'shore': 'They stop before the cells\nshallower than the draft (still\nafloat; free to move along)',
 'weir': 'If the water over the crest is\nshallower than the draft, only\nthe water crosses', 'before': 'water level before', 'after': 'water level after',
 'dry': 'In cells that become shallower\nthan the draft they stay, and\nmove again when it returns'}}


def box(ax, x, y, w, h, title, sub, fill, edge):
    rect(ax, x, y, w, h, fill, edge, 1.4, zorder=3)
    text(ax, x + w / 2, y + h / 2 - 15, title, 11.5, ha='center', va='center', weight='bold')
    text(ax, x + w / 2, y + h / 2 + 17, sub, 8.6, MUTED, ha='center', va='center')


def hull(ax, x, y, w, draft, free=26, color='#5b6b7a', z=8):
    """喫水 draft で浮く船の断面(y = 水面)"""
    ax.add_patch(Polygon([(x - w / 2, y - free), (x + w / 2, y - free), (x + w / 2 - 8, y + draft), (x - w / 2 + 8, y + draft)],
                         closed=True, fc=color, ec=INK, lw=0.9, zorder=z))


def cross(ax, x, y, r=11):
    line(ax, [(x - r, y - r), (x + r, y + r)], RED, 3.0, z=12)
    line(ax, [(x - r, y + r), (x + r, y - r)], RED, 3.0, z=12)


def bed(ax, x0, w, tops, base, level=None):
    """セルごとの地盤(段)と水。tops = 地盤の y、level = 水面の y"""
    for k, t in enumerate(tops):
        if level is not None and t > level:
            rect(ax, x0 + k * w, level, w, t - level, WATER, zorder=1)
        rect(ax, x0 + k * w, t, w, base - t, SOIL, zorder=2)
    pts = []
    for k, t in enumerate(tops):
        pts += [(x0 + k * w, t), (x0 + (k + 1) * w, t)]
    line(ax, pts, BED, 1.6, z=5)


def build(lang):
    t = T[lang]
    fig, ax = canvas(800)
    # (a) 内訳
    text(ax, 40, 26, t['a'], 13, weight='bold')
    box(ax, 40, 130, 250, 92, t['wait'], t['wait2'], '#f3f1ec', MUTED)
    box(ax, 520, 130, 330, 92, t['float'], t['float2'], WATER, BLUE)
    box(ax, 520, 400, 330, 92, t['strand'], t['strand2'], SOIL, BED)
    box(ax, 40, 600, 330, 92, t['left'], t['left2'], '#f3f1ec', MUTED)
    box(ax, 520, 600, 330, 92, t['arr'], t['arr2'], '#e6efdc', GREEN)
    arrow(ax, [(296, 176), (514, 176)], BLUE, 2.0)
    text(ax, 405, 190, t['go'], 9.2, ha='center')
    arrow(ax, [(640, 228), (640, 394)], BED, 2.0)
    text(ax, 628, 311, t['down'], 9.2, ha='right', va='center')
    arrow(ax, [(730, 394), (730, 228)], BLUE, 2.0)
    text(ax, 742, 311, t['up'], 9.2, va='center')
    arrow(ax, [(560, 228), (560, 284), (205, 284), (205, 594)], MUTED, 1.8)
    arrow(ax, [(856, 176), (884, 176), (884, 646), (856, 646)], GREEN, 1.8)
    text(ax, 40, 728, t['sum'], 9.6, MUTED)
    # (b) 浅い岸
    x0, w, ys, base = 940, 62, 128, 250
    text(ax, x0, 26, t['b'], 13, weight='bold')
    tops = [226, 226, 222, 206, 160, 142, 134, 104]
    bed(ax, x0, w, tops, base, ys)
    line(ax, [(x0, ys), (x0 + 7 * w, ys)], BLUE, 1.6)
    hull(ax, x0 + 2.05 * w, ys, 92, 48)
    arrow(ax, [(x0 + 2.05 * w + 54, ys + 24), (x0 + 4 * w - 14, ys + 24)], ORANGE, 2.0)
    cross(ax, x0 + 4 * w, ys + 24)
    ax.annotate('', xy=(x0 + 18, ys + 48), xytext=(x0 + 18, ys), arrowprops=dict(arrowstyle='<->', color=ORANGE, lw=1.1), zorder=9)
    line(ax, [(x0 + 12, ys + 48), (x0 + 4 * w, ys + 48)], ORANGE, 0.9, ls=(0, (4, 3)))
    text(ax, x0 + 30, ys + 24, t['draft'], 9, ORANGE, va='center')
    text(ax, x0 + 8 * w + 22, 88, t['shore'], 9.2)
    # (c) 越流する堤防
    y0 = 268
    text(ax, x0, y0 + 26, t['c'], 13, weight='bold')
    base, ys = y0 + 250, y0 + 122
    bed(ax, x0, w, [y0 + 226] * 8, base)
    rect(ax, x0, ys, 4 * w, y0 + 226 - ys, WATER, zorder=1)
    rect(ax, x0 + 4 * w, y0 + 178, 4 * w, 48, WATER, zorder=1)
    rect(ax, x0 + 4 * w - 7, y0 + 140, 14, 86, '#6d5433', zorder=6)
    surf = curve((x0 + 3.2 * w, ys), [('C', (x0 + 4.0 * w, ys + 1), (x0 + 4.35 * w, y0 + 128), (x0 + 4.62 * w, y0 + 178)), ('L', (x0 + 8 * w, y0 + 178))])
    ax.add_patch(Polygon([(x0 + 4 * w - 7, ys + 1), (x0 + 4 * w + 6, ys + 7), (x0 + 4.35 * w, y0 + 145), (x0 + 4.62 * w, y0 + 178), (x0 + 4 * w + 7, y0 + 178), (x0 + 4 * w + 7, y0 + 140), (x0 + 4 * w - 7, y0 + 140)], closed=True, fc=WATER, ec='none', zorder=1))
    from matplotlib.patches import PathPatch
    ax.add_patch(PathPatch(surf, fc='none', ec=BLUE, lw=1.6, zorder=6))
    line(ax, [(x0, ys), (x0 + 3.2 * w, ys)], BLUE, 1.6)
    hull(ax, x0 + 1.9 * w, ys, 92, 48)
    arrow(ax, [(x0 + 1.9 * w + 54, ys + 30), (x0 + 4 * w - 26, ys + 30)], ORANGE, 2.0)
    cross(ax, x0 + 4 * w - 16, ys + 30)
    text(ax, x0 + 8 * w + 22, y0 + 88, t['weir'], 9.2)
    # (d) 引いた水
    y0 = 536
    text(ax, x0, y0 + 26, t['d'], 13, weight='bold')
    base, ys, yb = y0 + 250, y0 + 172, y0 + 100
    tops = [y0 + 232, y0 + 228, y0 + 218, y0 + 204, y0 + 192, y0 + 186, y0 + 180, y0 + 130]
    bed(ax, x0, w, tops, base, ys)
    line(ax, [(x0, ys), (x0 + 7 * w, ys)], BLUE, 1.6)
    line(ax, [(x0, yb), (x0 + 8 * w, yb)], BLUE, 1.2, ls='--')
    text(ax, x0 + 4, yb - 6, t['before'], 8.8, BLUE, va='bottom')
    text(ax, x0 + 4, ys - 6, t['after'], 8.8, BLUE, va='bottom')
    hull(ax, x0 + 4.5 * w, y0 + 144, 60, 48)
    text(ax, x0 + 8 * w + 22, y0 + 100, t['dry'], 9.2)
    return fig


def draw(lang):
    with drawing_style():
        return export(build(lang), 'drifters_scheme', lang)


def width(c, h, x):
    """広がりの標準偏差 √(2 K X / U)、K = c u* h、u* = √g n U / h^(1/6)(流速によらない)"""
    return math.sqrt(2.0 * c * math.sqrt(GRAVITY) * ROUGH * h ** (5.0 / 6.0) * x)


if __name__ == '__main__':
    print('standard deviation (m) of the spread after 1 km, n = %g' % ROUGH)
    for h in (2.0, 5.0, 10.0):
        print('  depth %4.1f m: ' % h + '  '.join('c = %2g: %5.0f' % (c, width(c, h, 1000.0)) for c in (2.0, 20.0, 50.0)))
    for h in (2.0, 5.0, 10.0):
        print('  K at 2 m/s, c = 20, depth %4.1f m: %.1f m2/s' % (h, 20.0 * math.sqrt(GRAVITY) * ROUGH * 2.0 * h ** (5.0 / 6.0)))
