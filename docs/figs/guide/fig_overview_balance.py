"""overview_balance: cells, the budget of one cell with numbers, and the repetition in time (for beginners)."""
import math
from _overview import *

T = {'ja': {
    'title': '流れの計算は、セルごとの水の出入りの足し引きを、短い時間ごとに繰り返す',
    'sub': '数字は、10 m 四方のセルに 1 秒間に出入りする水の例。',
    'heads': ['(a) 地面をセルに区切る', '(b) 1 つのセルの出入りを数える', '(c) 短い時間ごとに繰り返す'],
    'a1': 'セル(10 m 四方)ごとに\n地盤高と水深を 1 つ持つ', 'a2': 'まわりの 8 つのセルと\n水をやりとりする',
    'in': '入る\n2.0 m³/s', 'out': '出る\n1.5 m³/s', 'h': '水深', 'z': '地盤高', 'rain': '雨',
    'calc': ['(2.0 − 1.5) m³/s × 1 秒 = 0.5 m³', '0.5 m³ ÷ 100 m² = 0.005 m', '水深は 1 秒で 5 mm 増える'],
    'steps': ['水位の差から\n流れの速さを出す', '出入りを足し引きして\n新しい水深を出す', '時刻を 1 秒進める'], 'rep': '計算の終わりまで繰り返す'},
  'en': {
    'title': 'Computing a flow: add and subtract the water of each cell, over and over, in short steps',
    'sub': 'The numbers are an example for a cell of 10 m by 10 m and a step of one second.',
    'heads': ['(a) Divide the ground into cells', '(b) Count what enters and leaves', '(c) Repeat in short steps'],
    'a1': 'each cell (10 m square) has one\nground elevation and one depth', 'a2': 'it exchanges water with the\neight cells around it',
    'in': 'in\n2.0 m³/s', 'out': 'out\n1.5 m³/s', 'h': 'depth', 'z': 'ground', 'rain': 'rain',
    'calc': ['(2.0 − 1.5) m³/s × 1 s = 0.5 m³', '0.5 m³ ÷ 100 m² = 0.005 m', 'the depth rises by 5 mm in 1 s'],
    'steps': ['get the speed from the\ndifference in water level', 'add and subtract to get\nthe new depth', 'advance the time by 1 s'], 'rep': 'repeat to the end of the run'}}


def build(lang):
    t = T[lang]
    dy = -96 if PAPER else 0
    fig, ax = canvas(640 + dy, W)
    title(ax, t['title'], t['sub'])
    xs, w, y0 = [48, 524, 1000], 452, 128 + dy
    for x, s in zip(xs, t['heads']):
        text(ax, x, y0, s, 11, weight='bold')
    # (a) plan view
    x, s = xs[0] + 92, 84
    top = y0 + 60
    shade = ['#eef4fc', '#dce9f9', '#c6dbf5', '#dce9f9', '#aecdf0', '#c6dbf5', '#eef4fc', '#dce9f9', '#c6dbf5']
    for k in range(9):
        i, j = k % 3, k // 3
        rect(ax, x + i * s, top + j * s, s, s, shade[k], WHITE, 2.2, z=2)
    cx, cy = x + 1.5 * s, top + 1.5 * s
    for k in range(8):
        th = k * math.pi / 4
        r1, r2 = (20, 62) if k % 2 == 0 else (22, 84)
        arrow(ax, [(cx + r1 * math.cos(th), cy + r1 * math.sin(th)), (cx + r2 * math.cos(th), cy + r2 * math.sin(th))], BLUE, 1.8, size=11)
    ax.add_patch(Circle((cx, cy), 9, facecolor=BLUE, edgecolor=WHITE, lw=1.4, zorder=8))
    line(ax, [(x, top + 3 * s + 14), (x + s, top + 3 * s + 14)], MUTED, 1.2)
    for xx in (x, x + s):
        line(ax, [(xx, top + 3 * s + 8), (xx, top + 3 * s + 20)], MUTED, 1.2)
    text(ax, x + s / 2, top + 3 * s + 34, '10 m', 8.8, color=MUTED, ha='center', va='center')
    text(ax, xs[0], top + 3 * s + 62, t['a1'], 9.4)
    text(ax, xs[0], top + 3 * s + 126, t['a2'], 9.4)
    # (b) one column
    x, yb = xs[1] + 122, top + 3 * s
    bw = 190
    poly(ax, [(x, yb - 84), (x + bw, yb - 84), (x + bw, yb), (x, yb)], SOIL, z=3)
    line(ax, [(x, yb - 84), (x + bw, yb - 84)], SOIL_EDGE, 1.6, z=5)
    poly(ax, [(x, yb - 184), (x + bw, yb - 184), (x + bw, yb - 84), (x, yb - 84)], WATER, z=3)
    line(ax, [(x, yb - 184), (x + bw, yb - 184)], BLUE, 1.8, z=5)
    line(ax, [(x, yb - 198), (x + bw, yb - 198)], BLUE, 1.2, ls=(0, (4, 3)), z=5)
    for xx in (x, x + bw):
        line(ax, [(xx, yb - 214), (xx, yb)], MUTED, 1.0, ls=(0, (3, 3)), z=4)
    text(ax, x + bw / 2, yb - 134, t['h'], 9.4, ha='center', va='center')
    text(ax, x + bw / 2, yb - 42, t['z'], 9.4, ha='center', va='center')
    arrow(ax, [(x - 86, yb - 134), (x + 24, yb - 134)], BLUE, 5.0, size=20)
    arrow(ax, [(x + bw - 24, yb - 134), (x + bw + 62, yb - 134)], BLUE, 3.6, size=17)
    text(ax, x - 62, yb - 180, t['in'], 9.2, ha='center', va='center')
    text(ax, x + bw + 62, yb - 180, t['out'], 9.2, ha='center', va='center')
    for k in range(4):
        xx = x + 34 + 40 * k
        line(ax, [(xx, yb - 246), (xx - 6, yb - 224)], BLUE, 1.2, z=5)
    text(ax, x + bw + 8, yb - 238, t['rain'], 9.2, va='center')
    for k, s_ in enumerate(t['calc']):
        text(ax, xs[1], yb + 36 + 32 * k, s_, 9.6, weight='bold' if k == 2 else 'normal', va='center')
    # (c) loop
    x = xs[2]
    bx, bwid, bh = x + 20, 330, 74
    ys = [top - 6, top + 102, top + 210]
    for k, (yy, s_) in enumerate(zip(ys, t['steps'])):
        box(ax, bx, yy, bwid, bh, WHITE, BLUE, 1.5, z=3)
        badge(ax, bx + 30, yy + bh / 2, k + 1, BLUE, r=15, size=9.6)
        text(ax, bx + 60, yy + bh / 2, s_, 9.6, va='center')
        if k < 2:
            arrow(ax, [(bx + bwid / 2, yy + bh + 4), (bx + bwid / 2, yy + 104)], BLUE, 2.0, size=13)
    line(ax, [(bx + bwid + 4, ys[2] + bh / 2), (bx + bwid + 46, ys[2] + bh / 2), (bx + bwid + 46, ys[0] + bh / 2)], BLUE, 2.0, z=4)
    arrow(ax, [(bx + bwid + 46, ys[0] + bh / 2), (bx + bwid + 5, ys[0] + bh / 2)], BLUE, 2.0, size=13)
    text(ax, bx + bwid / 2, ys[2] + bh + 30, t['rep'], 9.4, color=MUTED, ha='center', va='center')
    return fig


def draw(lang):
    return render(build, 'overview_balance', lang)
