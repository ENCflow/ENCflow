"""riverbank_*: figures for docs/users_guide/river_banks.md (ja/en), the primer on bars, meanders, banks and levee breaches.

Seven figures, no ENCflow output: (1) three river forms and the three movements behind them, (2) how bars grow and the map of
width/depth ratio and slope that separates no bars, alternate bars and multiple bars, (3) the flow in a bend, (4) how sandy and
cohesive banks retreat, (5) what decides whether a river keeps its width, (6) the stages of a levee breach, the scour and the
deposit around it, (7) the two ways ENCflow represents a levee and its breach.
The map is evaluated from the criterion of Kuroki and Kishi (1984); the widths, depths and slopes of the two real rivers on it
are those given in the same paper.

Regenerate only this page with make_guide_figs.py river_banks.
`python3 fig_river_banks.py` prints the estimates quoted in the page.
"""
import math
import numpy as np
from matplotlib.patches import Rectangle
from _primer import (W, G, GRID, WHITE, PANEL, SOIL, SOIL_EDGE, ROCK, DEPOSIT, MUD, BLUE, ORANGE, INK, MUTED, RULE, WATER,
                     canvas, plot_axes, text, line, arrow, kblock, title, quiet, poly, rect, grain, badge, dim, ripple, draw_all)

T = {
    'ja': {
        # 1 forms
        'f_title': '川の形と、それを変える 3 つの動き',
        'f_sub': '模式図。上の段は、川を上から見た図。下の段は、流れの向きに見た横断。',
        'f_forms': [('まっすぐな川', '狭くて深い。河床は、ほぼ平ら'), ('蛇行する川', '曲がりの内側に砂がたまり、外側が深い'),
                    ('網状の川', '広くて浅い。砂州の間を、いくつもの筋が流れる')],
        'f_moves': [('河床に高低ができる', '砂がたまった所が砂州、掘れた所が淵'), ('岸が削れて、崩れる', '脚部が掘れると、上の土が落ちる'),
                    ('たまった砂が、陸になる', '水が引いて乾いた砂州に、草木が根を張る')],
        'f_old': 'もとの岸',
        # 2 bars
        'b_title': '川幅が水深に比べて広いと、砂州ができる',
        'b_sub': '(a)(b) は模式図。(c) の 2 本の線は、砂州のできる条件を理論から求めた区分(黒木・岸 1984)。',
        'b_a': '(a) 高まりが、次の高まりをつくる(上から見た図)',
        'b_an': '流れは高まりをよけて反対側へ寄り、そこを掘る。掘れた砂は少し先で\nたまり、また流れを反対側へ寄せる。砂州が、左右交互に並ぶ',
        'b_b': '(b) 高まりが消える川と、育つ川(横断)',
        'b_b1': '狭くて深い川: 斜面が急になり、\n砂が転がり落ちて、高まりが消える', 'b_b2': '広くて浅い川: 斜面が緩いので、\n高まりが残って育つ',
        'b_c': '(c) 砂州のできる条件', 'b_x': '川の勾配', 'b_y': '川幅 / 水深',
        'b_zone': ['砂州ができない', '砂州が左右交互に 1 列', '砂州が 2 列以上(網状)'],
        'b_pts': ['例の川(ふだん)', '例の川(出水)', '石狩川', '音更川'],
        # 3 bend
        'v_title': '曲がりでは、流れがらせんを描いて、内側に砂をためる',
        'v_sub': '模式図。(b) は、(a) の点線の所を、下流に向かって見た横断。水面の傾きと河床の高低は、誇張してある。',
        'v_a': '(a) 上から見た図', 'v_b': '(b) 横断', 'v_in': '内岸', 'v_out': '外岸', 'v_bar': '砂州', 'v_pool': '淵',
        'v_top': '水面の近くの流れ(速い)', 'v_low': '河床の近くの流れ(遅い)',
        'v_s1': '河床の近くの流れが、砂を内側へ運ぶ', 'v_s2': '重力が、砂を斜面の下(外側)へ引く',
        'v_n': '2 つがつり合う傾きで、河床の形が落ち着く', 'v_ws': '水面は、外側が少し高い',
        # 4 banks
        'k_title': '河岸は、足元(脚部)を削られて、上から崩れる',
        'k_sub': '模式図。破線は、はじめの岸。',
        'k_rows': ['砂や礫の岸', '粘る土の岸'],
        'k_steps': [[('脚部が掘れる', '流れが、岸のいちばん下の砂を運び去る'), ('斜面が急になる', '決まった角度(安息角)を超えた分が、\n少しずつ滑り落ちる'),
                     ('同じ傾きで後ろへ下がる', '落ちた砂を流れが運び去る限り、続く')],
                    [('脚部が削れて、切り立つ', '粘りがあるので、垂直に近くても立っている'), ('塊で崩れる', '高くなりすぎると、上の土が一度に落ちる'),
                     ('塊が、脚部を守る', '流れが塊を運び去るまで、後退が止まる')]],
        # 5 meander
        'm_title': '内側の砂州が陸になるかどうかで、川の行く末が変わる',
        'm_sub': '上から見た模式図。左から右へ、時間が進む。破線は、1 つ前の川の位置。',
        'm_rows': ['内側の砂州が、陸になる川', '内側の砂州が、陸にならない川'],
        'm_steps': [['外側が削れた分だけ、内側に陸が増える。\n幅を保ったまま、曲がりが育つ', '曲がりが深くなり、首が細くなる', '洪水が首を破って短絡し、三日月湖が残る'],
                    ['外側だけが下がり、川幅が広がる', '広がって浅くなり、砂州が増える', '流れが、いくつもの筋に分かれる']],
        'm_neck': '首', 'm_lake': '三日月湖',
        # 6 breach
        'r_title': '水が堤防を越えてから、まわりの地面が変わるまで',
        'r_sub': '(a)(b) は模式図。(c) は、2015 年の鬼怒川の調査(佐藤ら 2016)の数値から描いた断面で、高さは誇張してある。',
        'r_a': '(a) 堤防が切れるまで(横断)',
        'r_steps': [('水が越える', '裏の斜面を、速く流れ落ちる'), ('裏の足元が掘れる', '落ちる水が、法尻に穴を掘る'),
                    ('裏の斜面が崩れ続ける', '崩れた所が、天端まで進む'), ('切れて、広がる', '地盤まで掘れ、両側が崩れて広がる')],
        'r_river': '川', 'r_land': '堤内地',
        'r_b': '(b) 破堤口のまわり(上から見た図)', 'r_flow': '川の流れ', 'r_wide': '広がるのは、主に下流側',
        'r_hole': '落堀', 'r_splay': '砂がたまる', 'r_levee': '堤防',
        'r_c': '(c) 掘れる所と、たまる所', 'r_cx': '堤防からの距離 (m)', 'r_cy': '地面の変化 (m)',
        'r_c1': '落堀\n(深さ約 1.6 m 以上)', 'r_c2': 'あまり\nたまらない', 'r_c3': '砂の高まり\n(約 400 m で最大約 0.8 m)',
        # 7 levee in ENCflow
        'l_title': 'ENCflow の、堤防と破堤の 2 つの表し方',
        'l_sub': '模式図。上の段は切れる前、下の段は切れた後の、川を横切る断面。四角の列が、1 つずつのセル。',
        'l_a': '(a) 仮想壁面', 'l_b': '(b) 解像堤防',
        'l_an': '堤防は、河道セルと堤内地のセルの境に立つ、厚さのない壁。天端の高さの割合を、時刻とともに 1 から 0 へ下げる',
        'l_bn': '堤防は、地盤の高いセルの列。そのセルの地盤高を、時刻とともに下げる',
        'l_rows': ['切れる前', '切れた後'], 'l_wall': '天端', 'l_scour': '河床と、破堤口の地面は、流れが掘り、運ぶ(破線は、切れる前)', 'l_when': '幅と時刻は、入力で与える',
        'l_river': '川', 'l_land': '堤内地',
    },
    'en': {
        'f_title': 'Forms of rivers, and the three movements that change them',
        'f_sub': 'Schematic. Top: plan views. Bottom: cross-sections, looking along the flow.',
        'f_forms': [('Straight', 'narrow and deep, bed almost flat'), ('Meandering', 'sand inside the bends, deep water outside'),
                    ('Braided', 'wide and shallow, many threads between bars')],
        'f_moves': [('The bed becomes uneven', 'sand piles up as bars, and pools are dug'), ('The bank is cut and falls', 'the soil above falls when the toe is dug away'),
                    ('A bar becomes land', 'plants take root on a bar that dries')],
        'f_old': 'former bank',
        'b_title': 'Bars form where a river is wide for its depth',
        'b_sub': '(a)(b) Schematic. (c) The two lines are the limits obtained from theory by Kuroki and Kishi (1984).',
        'b_a': '(a) One bump makes the next one (plan view)',
        'b_an': 'The flow bends around a bump towards the other side and digs there. The\nsand settles a little further on and turns the flow back again:\nbars line up on alternate sides',
        'b_b': '(b) Bumps that vanish and bumps that grow (section)',
        'b_b1': 'Narrow and deep: steep slope,\ngrains roll down, the bump goes', 'b_b2': 'Wide and shallow: gentle slope,\nthe bump stays and grows',
        'b_c': '(c) When do bars form?', 'b_x': 'slope of the river', 'b_y': 'width / depth',
        'b_zone': ['no bars', 'one row of alternate bars', 'two or more rows (braided)'],
        'b_pts': ['example river, usual', 'example river, flood', 'Ishikari River', 'Otofuke River'],
        'v_title': 'In a bend the flow turns like a screw and piles up sand on the inside',
        'v_sub': 'Schematic. (b) Section along the dotted line of (a), looking downstream. Slope of the water surface and relief of the bed are exaggerated.',
        'v_a': '(a) Plan view', 'v_b': '(b) Cross-section', 'v_in': 'inner bank', 'v_out': 'outer bank', 'v_bar': 'bar', 'v_pool': 'pool',
        'v_top': 'flow near the surface (fast)', 'v_low': 'flow near the bed (slow)',
        'v_s1': 'flow near the bed carries sand inwards', 'v_s2': 'gravity pulls sand down the slope (outwards)',
        'v_n': 'the bed settles at the slope where the two balance', 'v_ws': 'the surface is slightly higher outside',
        'k_title': 'Banks are cut at the toe and fall from above',
        'k_sub': 'Schematic. Dashed: the bank at the start.',
        'k_rows': ['Sand and gravel', 'Cohesive soil'],
        'k_steps': [[('The toe is dug away', 'the flow removes sand from the foot'), ('The slope becomes too steep', 'what exceeds a fixed angle (angle of\nrepose) slides down little by little'),
                     ('The bank retreats, same slope', 'as long as the flow removes the sand')],
                    [('The toe is cut, the bank stands up', 'cohesion holds an almost vertical face'), ('A block falls', 'when the face is too high, the soil\nabove falls at once'),
                     ('The block protects the toe', 'no retreat until the flow has\nremoved the block')]],
        'm_title': 'Whether the inner bar becomes land decides the fate of the river',
        'm_sub': 'Schematic plan views, time runs from left to right. Dashed: the river one step before.',
        'm_rows': ['The inner bar becomes land', 'The inner bar does not become land'],
        'm_steps': [['land grows inside as fast as the outer bank\nretreats: the width is kept, the bend grows', 'the bend deepens and its neck narrows', 'a flood breaks through the neck and\nleaves an oxbow lake'],
                    ['only the outer bank retreats: the river widens', 'wide and shallow, more bars', 'the flow splits into many threads']],
        'm_neck': 'neck', 'm_lake': 'oxbow lake',
        'r_title': 'From overtopping to the change of the ground around the breach',
        'r_sub': '(a)(b) Schematic. (c) Drawn from the numbers of the 2015 Kinu River survey (Sato et al. 2016), heights exaggerated.',
        'r_a': '(a) Until the levee breaks (section)',
        'r_steps': [('Water overtops', 'and runs fast down the back slope'), ('The back toe is dug', 'falling water digs a hole there'),
                    ('The back slope keeps falling', 'the face works back to the crest'), ('It breaks and widens', 'the ground is dug, the sides fall in')],
        'r_river': 'river', 'r_land': 'land side',
        'r_b': '(b) Around the breach (plan view)', 'r_flow': 'river flow', 'r_wide': 'it widens mostly downstream',
        'r_hole': 'scour hole', 'r_splay': 'sand is deposited', 'r_levee': 'levee',
        'r_c': '(c) Where the ground is dug and where sand settles', 'r_cx': 'distance from the levee (m)', 'r_cy': 'change of the ground (m)',
        'r_c1': 'scour hole\n(1.6 m or more)', 'r_c2': 'little\ndeposit', 'r_c3': 'sand sheet\n(up to 0.8 m near 400 m)',
        'l_title': 'Two ways of representing a levee and its breach in ENCflow',
        'l_sub': 'Schematic sections across the river, before (top) and after the breach (bottom). Every column is one cell.',
        'l_a': '(a) Virtual wall', 'l_b': '(b) Resolved levee',
        'l_an': 'The levee is a wall without thickness between a channel cell and a land cell. The remaining fraction of the crest goes from 1 to 0 with time',
        'l_bn': 'The levee is a row of cells with higher ground. The ground of these cells is lowered with time',
        'l_rows': ['before', 'after'], 'l_wall': 'crest', 'l_scour': 'the flow digs and carries the ground around the breach (dashed: before)', 'l_when': 'width and time are input',
        'l_river': 'river', 'l_land': 'land side',
    },
}
DEEP, LAND, GREEN = '#9fc3ee', '#eef0e6', '#6d8f56'


# ================================================================ estimates quoted in the page
def bars(b, h, i):
    """Parameter of Kuroki and Kishi (1984): B I^0.2 / H.  No bars below about 7, two or more rows above about 30."""
    return b * i ** 0.2 / h


def breach_width(x, confluence=False):
    """Final breach width (m) for a river width x (m): MLIT manual for flood maps, 4th ed. (2015), eqs (3.15) and (3.16)."""
    return (2.0 if confluence else 1.6) * math.log10(x) ** 3.8 + (77 if confluence else 62)


def critical_height(c, phi, gamma=18.0):
    """Height (m) at which a vertical bank of cohesion c (kPa) slides on its weakest plane (no tension crack, no pore pressure)."""
    best, tan = float('inf'), math.tan(math.radians(phi))
    for a in np.radians(np.arange(phi + 1, 89.9, 0.05)):
        k = 0.5 * gamma / math.tan(a) * (math.sin(a) - math.cos(a) * tan)
        if k > 0:
            best = min(best, c / math.sin(a) / k)
    return best


# ================================================================ drawing pieces
def offset(pts, d):
    """Polyline shifted sideways by d (pixels) along its local normal."""
    p = np.asarray(pts, float)
    t = np.gradient(p, axis=0)
    n = np.column_stack([-t[:, 1], t[:, 0]]) / np.hypot(t[:, 0], t[:, 1])[:, None]
    return p + n * np.asarray(d, float).reshape(-1, 1) if np.ndim(d) else p + n * d


def channel(ax, pts, w, face=WATER, edge=SOIL_EDGE, lw=1.2, z=3, ls='-'):
    """River of width w (scalar or one value per point) around the centre line pts."""
    a, b = offset(pts, np.asarray(w) / 2), offset(pts, -np.asarray(w) / 2)
    if face != 'none':
        poly(ax, np.vstack([a, b[::-1]]), face, z=z)
    for e in (a, b):
        line(ax, e, edge, lw, ls=ls, z=z + 1)
    return a, b


def blob(ax, cx, cy, a, b, rot=0.0, face=DEPOSIT, edge=SOIL_EDGE, lw=0.9, z=5, power=1.0):
    """Tapered bar: an ellipse of half axes a and b turned by rot (degrees)."""
    q = np.linspace(0, 2 * math.pi, 60)
    x, y = a * np.cos(q), b * np.sin(q) * (1 - 0.35 * power * np.cos(q))
    r = math.radians(rot)
    return poly(ax, np.column_stack([cx + x * math.cos(r) - y * math.sin(r), cy + x * math.sin(r) + y * math.cos(r)]), face, edge, lw, z)


def meander(n, amp_deg, wave, x0, y0, half=0.5, m=400):
    """Sine-generated centre line (amplitude amp_deg) with n waves, scaled so that one wave measures `wave` pixels along x."""
    s = np.linspace(0, n, m)
    th = math.radians(amp_deg) * np.sin(2 * np.pi * (s + half))
    dx, dy = np.cos(th), np.sin(th)
    x, y = np.cumsum(dx) / m, np.cumsum(dy) / m
    k = wave * n / (x[-1] - x[0])
    return np.column_stack([x0 + (x - x[0]) * k, y0 + (y - y[0]) * k])


def lens(ax, pts, w, i0, i1, side, depth, face, edge='none', lw=0.9, z=5):
    """Bar or pool lying along one bank (side = +1 or -1 of the centre line pts, width w), `depth` pixels thick in the middle."""
    k = np.sin(np.linspace(0, math.pi, i1 - i0))
    a = offset(pts, side * w / 2)[i0:i1]
    b = offset(pts, side * w / 2)[i0:i1] - (offset(pts, side)[i0:i1] - pts[i0:i1]) * (depth * k)[:, None]
    poly(ax, np.vstack([a, b[::-1]]), face, edge, lw, z)
    return a, b


def centred(p, cx, cy):
    """Curve moved so that the middle of its box is at (cx, cy)."""
    return p + np.array([cx - (p[:, 0].min() + p[:, 0].max()) / 2, cy - (p[:, 1].min() + p[:, 1].max()) / 2])


def plants(ax, xs, y, h=11, z=9):
    for x in xs:
        for dx in (-4, 0, 4):
            line(ax, [(x, y), (x + dx, y - h)], GREEN, 1.4, z=z)


def panel(ax, x, y, w, h, face=WHITE):
    rect(ax, x, y, w, h, face, GRID, 1.1, z=0)


def clip(ax, artists, x, y, w, h):
    r = Rectangle((x, y), w, h, transform=ax.transData)
    for a in artists:
        a.set_clip_path(r)


class Clipped:
    """Clip everything drawn inside the block to a rectangle."""
    def __init__(self, ax, x, y, w, h):
        self.ax, self.box = ax, (x, y, w, h)

    def __enter__(self):
        self.before = set(self.ax.get_children())

    def __exit__(self, *exc):
        clip(self.ax, [a for a in self.ax.get_children() if a not in self.before], *self.box)


# ---------------------------------------------------------------- 1. forms and movements
def build_forms(lang):
    t = T[lang]
    fig, ax = canvas(840, W)
    title(ax, t['f_title'], t['f_sub'])
    w, h, gap, y = 452, 224, 24, 130
    for k, (head, note) in enumerate(t['f_forms']):
        x = 48 + k * (w + gap)
        text(ax, x, y, head, 11, weight='bold')
        rect(ax, x, y + 36, w, h, LAND, z=0)
        cy = y + 36 + h / 2
        with Clipped(ax, x, y + 36, w, h):
            if k == 0:
                p = np.column_stack([np.linspace(x - 10, x + w + 10, 60), np.full(60, cy)])
                channel(ax, p, 46, face=DEEP)
            if k == 1:
                p = centred(meander(2.25, 54, 222, 0, 0, half=0.0, m=450), x + w / 2, cy)
                channel(ax, p, 48)
                for j in range(4):                                    # apexes at s = 0.5, 1.0, 1.5, 2.0
                    i, side = 100 * (j + 1), 1 if j % 2 else -1       # side = +1: below the line in the picture
                    lens(ax, p, 48, i - 44, i + 44, side, 21, DEPOSIT, SOIL_EDGE, z=5)
                    lens(ax, p, 48, i - 50, i + 50, -side, 11, DEEP, z=5)
            if k == 2:
                p = np.column_stack([np.linspace(x - 10, x + w + 10, 60), np.full(60, cy)])
                channel(ax, p, 156 + 12 * np.sin(np.linspace(0, 9, 60)))
                for bx, by, a, b, r in ((60, -34, 58, 17, 4), (78, 34, 50, 15, -6), (190, -2, 62, 18, 3), (182, -54, 40, 9, 2), (206, 52, 46, 11, 2),
                                        (314, -36, 58, 17, -5), (322, 30, 54, 15, 6), (418, 2, 48, 15, 0), (412, -54, 34, 8, 0), (424, 52, 36, 10, 0)):
                    blob(ax, x + bx, cy + by, a, b, r)
            arrow(ax, [(x + 14, y + 58), (x + 74, y + 58)], BLUE, 2.0, size=13)
        text(ax, x, y + 36 + h + 12, note, 9.4)
    y = 466
    line(ax, [(48, y - 18), (W - 48, y - 18)], RULE, 1.0)
    for k, (head, note) in enumerate(t['f_moves']):
        x = 48 + k * (w + gap)
        badge(ax, x + 15, y + 15, str(k + 1), INK)
        text(ax, x + 42, y + 2, head, 11, weight='bold')
        top, bot, sea = y + 78, y + 284, y + 112
        X = lambda v: x + v
        with Clipped(ax, x, y + 44, w, bot - y - 44):
            rect(ax, x, y + 44, w, bot - y - 44, WHITE, z=0)
            if k == 0:
                bed = [(62, top + 122), (110, top + 74), (170, top + 62), (232, top + 82), (290, top + 128), (346, top + 146), (386, top + 122)]
                ground = [(0, top), (40, top)] + bed + [(412, top), (w, top)]
            if k == 1:
                bed = [(60, top + 118), (180, top + 112), (290, top + 134), (344, top + 146), (352, top + 122)]
                ground = [(0, top), (38, top)] + bed + [(340, top + 64), (336, top), (w, top)]
            if k == 2:
                bed = [(64, top + 126), (92, top + 104), (132, top + 58), (200, top + 50), (262, top + 66), (322, top + 128), (372, top + 140)]
                ground = [(0, top), (40, top)] + bed + [(410, top), (w, top)]
                sea = y + 188
            g = [(X(a), b) for a, b in ground]
            rect(ax, X(36), sea, 380 if k != 1 else 318, bot - sea, WATER, z=1)
            poly(ax, g + [(X(w), bot), (X(0), bot)], SOIL, z=2)
            line(ax, g, SOIL_EDGE, 1.4, z=5)
            if k == 0:
                line(ax, [(X(62), top + 112), (X(388), top + 112)], SOIL_EDGE, 1.2, ls=(0, (4, 3)), z=6)
                poly(ax, [(X(75), top + 109), (X(110), top + 74), (X(170), top + 62), (X(232), top + 82), (X(270), top + 111)], DEPOSIT, SOIL_EDGE, .9, z=4)
                ripple(ax, X(24), X(403), sea, amp=2.5)
            if k == 1:
                line(ax, [(X(290), top), (X(306), top + 118)], SOIL_EDGE, 1.2, ls=(0, (4, 3)), z=6)
                poly(ax, [(X(300), top + 128), (X(316), top + 92), (X(338), top + 106), (X(342), top + 134), (X(318), top + 142)], '#d4c3a7', SOIL_EDGE, 1.0, z=6)
                text(ax, X(282), top - 26, t['f_old'], 8.6, color=MUTED, ha='center')
                arrow(ax, [(X(326), top + 34), (X(322), top + 86)], ORANGE, 2.2, size=14, z=9)
                ripple(ax, X(24), X(334), sea, amp=2.5)
                arrow(ax, [(X(150), top + 78), (X(246), top + 86)], BLUE, 2.0, size=13, z=9)
            if k == 2:
                poly(ax, [(X(86), top + 109), (X(132), top + 58), (X(200), top + 50), (X(262), top + 66), (X(302), top + 109)], DEPOSIT, SOIL_EDGE, .9, z=4)
                plants(ax, [X(v) for v in (130, 152, 176, 200, 224, 248)], top + 56, 14)
                ripple(ax, X(300), X(386), sea, amp=2)
                ripple(ax, X(66), X(86), sea, amp=1.5, wave=20)
        rect(ax, x, y + 44, w, bot - y - 44, 'none', GRID, 1.1, z=12)
        text(ax, x, bot + 14, note, 9.4)
    return fig


# ---------------------------------------------------------------- 2. bars
def build_bars(lang):
    t = T[lang]
    fig, ax = canvas(840, W)
    title(ax, t['b_title'], t['b_sub'])
    x, w = 48, 640
    text(ax, x, 128, t['b_a'], 10.5, weight='bold')
    y0, h = 172, 128
    rect(ax, x, y0, w, h, WATER, z=1)
    for yy in (y0, y0 + h):
        line(ax, [(x, yy), (x + w, yy)], SOIL_EDGE, 2.2, z=6)
    cy = y0 + h / 2
    q = np.linspace(0, 1, 200)
    cl = lambda u: cy + 34 * np.sin(2 * np.pi * (u * 1.9 - 0.12))
    with Clipped(ax, x, y0, w, h):
        for k in range(4):
            u = (0.12 + 0.25 + 0.5 * k) / 1.9                          # crests of the winding line
            s = 1 if k % 2 == 0 else -1
            blob(ax, x + u * w - 22, cy - s * h / 2, 92, 44, z=3, power=0)
            blob(ax, x + u * w - 14, cy + s * h / 2, 66, 25, face=DEEP, edge='none', z=3, power=0)
        p = np.column_stack([x + q * w, cl(q)])
        for a, b in ((0.02, 0.235), (0.27, 0.49), (0.525, 0.75), (0.785, 0.985)):
            i, j = int(a * 199), int(b * 199)
            line(ax, p[i:j - 3], BLUE, 2.4, z=9)
            arrow(ax, [tuple(p[j - 5]), tuple(p[j])], BLUE, 2.4, size=15, z=10)
    text(ax, x, y0 + h + 14, t['b_an'], 9.3)
    text(ax, x, 440, t['b_b'], 10.5, weight='bold')
    y1 = 490
    for k, (ww, dep, note) in enumerate(((200, 116, t['b_b1']), (306, 58, t['b_b2']))):
        xx = x + (0 if k == 0 else 334)
        base = y1 + 160
        with Clipped(ax, xx, y1 - 6, ww, 172):
            rect(ax, xx, y1 + 160 - 24 - dep, ww, dep + 24, WATER, z=1)
            c = xx + ww * 0.32
            u = np.linspace(xx, xx + ww, 120)
            bump = 44 * np.exp(-((u - c) / (ww * 0.20)) ** 2) - 6 * np.exp(-((u - (xx + ww * .8)) / (ww * 0.16)) ** 2)
            bed = base - 18 - bump
            poly(ax, list(zip(u, bed)) + [(xx + ww, base + 4), (xx, base + 4)], SOIL, z=3)
            line(ax, list(zip(u, bed)), SOIL_EDGE, 1.5, z=5)
            ripple(ax, xx, xx + ww, y1 + 160 - 24 - dep, amp=2)
        for e in (xx, xx + ww):
            line(ax, [(e, y1 - 4), (e, base + 4)], SOIL_EDGE, 2.2, z=6)
        i = int(120 * (0.32 + 0.085)) if k == 0 else int(120 * (0.32 + 0.10))
        j = int(120 * (0.32 + 0.30)) if k == 0 else int(120 * (0.32 + 0.24))
        arrow(ax, [(u[i], bed[i] - 11), (u[j], bed[j] - 11)], ORANGE, 2.4 if k == 0 else 1.4, size=15 if k == 0 else 11, z=9)
        text(ax, xx, base + 18, note, 9.3)
    # (c) map
    text(ax, 768, 128, t['b_c'], 10.5, weight='bold')
    pa = plot_axes(fig, 852, 176, 594, 560)
    s = np.logspace(-4, math.log10(0.03), 200)
    lo, hi = 7 / s ** 0.2, 30 / s ** 0.2
    pa.fill_between(s, 5, lo, color='#e4edf9', lw=0, zorder=1)
    pa.fill_between(s, lo, hi, color='#f2e7d5', lw=0, zorder=1)
    pa.fill_between(s, hi, 400, color='#e2c9a2', lw=0, zorder=1)
    for v in (lo, hi):
        pa.plot(s, v, color=INK, lw=2.0, zorder=3)
    for (zx, zy), lab in zip(((1.7e-3, 9.5), (1.7e-3, 47), (1.7e-3, 262)), t['b_zone']):
        pa.text(zx, zy, lab, fontsize=11, weight='bold', color=INK, ha='center', va='center', zorder=8)
    i0 = 1 / 3066.
    for px, py, c in (([i0] * 2, [15, 7.5], ORANGE), ([1 / 3300] * 2, [250 / 7, 250 / 11], BLUE),
                      ([1 / 160] * 3, [100 / 1.4, 120 / 1.25, 180 / 1.0], BLUE)):
        pa.plot(px, py, 'o', ms=8, mfc=c, mec=WHITE, mew=1.3, zorder=9)
    pa.text(i0 * 1.12, 15, t['b_pts'][0], fontsize=8.8, color=INK, va='center', zorder=9)
    pa.text(i0 * 1.12, 7.5, t['b_pts'][1], fontsize=8.8, color=INK, va='center', zorder=9)
    pa.text(1 / 3300 * 1.12, 250 / 11, t['b_pts'][2], fontsize=8.8, color=INK, va='center', zorder=9)
    pa.text(1 / 160 * 1.12, 117, t['b_pts'][3], fontsize=8.8, color=INK, va='center', zorder=9)
    pa.set(xscale='log', yscale='log', xlim=(1e-4, 0.03), ylim=(5, 400), xlabel=t['b_x'], ylabel=t['b_y'])
    pa.set_xticks([1e-4, 1e-3, 1e-2], ['1/10000', '1/1000', '1/100'])
    pa.set_yticks([5, 10, 30, 100, 300], ['5', '10', '30', '100', '300'])
    pa.minorticks_off()
    pa.xaxis.label.set_size(9.5); pa.yaxis.label.set_size(9.5)
    quiet(pa)
    return fig


# ---------------------------------------------------------------- 3. bend
def build_bend(lang):
    t = T[lang]
    fig, ax = canvas(690, W)
    title(ax, t['v_title'], t['v_sub'])
    text(ax, 48, 128, t['v_a'], 10.5, weight='bold')
    x0, y0, pw, ph = 48, 168, 560, 472
    rect(ax, x0, y0, pw, ph, LAND, z=0)
    cx, cy, ri, ro = 328, 616, 150, 330                               # centre of the bend, inner and outer radius
    ang = np.linspace(math.pi, 0, 120)
    arc = lambda r, a: (cx + r * np.cos(a), cy - r * np.sin(a))
    with Clipped(ax, x0, y0, pw, ph):
        poly(ax, np.vstack([np.column_stack(arc(ro, ang)), np.column_stack(arc(ri, ang[::-1]))]), WATER, z=2)
        rect(ax, cx - ro, cy - 2, ro - ri, 80, WATER, z=2)
        rect(ax, cx + ri, cy - 2, ro - ri, 80, WATER, z=2)
        a = np.linspace(math.radians(142), math.radians(28), 80)
        k = np.sin(np.linspace(0, math.pi, 80))
        poly(ax, np.vstack([np.column_stack(arc(ro, a)), np.column_stack(arc(ro - 62 * k, a))[::-1]]), DEEP, z=3)
        poly(ax, np.vstack([np.column_stack(arc(ri, a)), np.column_stack(arc(ri + 66 * k, a))[::-1]]), DEPOSIT, SOIL_EDGE, 1.0, z=3)
        for r in (ri, ro):
            line(ax, np.column_stack(arc(r, ang)), SOIL_EDGE, 2.0, z=6)
        for a0, a1 in ((156, 122), (112, 78), (68, 34)):              # surface flow drifts outwards, near-bed flow inwards
            b = np.radians(np.linspace(a0, a1, 40))
            p = np.column_stack(arc(np.linspace(238, 286, 40), b))
            line(ax, p[:-3], BLUE, 2.6, z=9)
            arrow(ax, [tuple(p[-5]), tuple(p[-1])], BLUE, 2.6, size=16, z=9)
            p = np.column_stack(arc(np.linspace(240, 198, 40), b))
            line(ax, p[:-3], BLUE, 2.0, ls=(0, (4, 3)), z=9)
            arrow(ax, [tuple(p[-5]), tuple(p[-1])], BLUE, 2.0, size=14, z=9)
        line(ax, [arc(ri - 22, math.pi / 2), arc(ro + 22, math.pi / 2)], INK, 1.6, ls=(0, (1, 2)), z=10)
    text(ax, *arc(ro + 20, math.radians(66)), t['v_out'], 9.4, va='bottom')
    text(ax, cx, cy - ri + 46, t['v_in'], 9.4, ha='center', va='center')
    text(ax, *arc(ri + 34, math.radians(74)), t['v_bar'], 9.4, ha='center', va='center')
    text(ax, *arc(ro - 26, math.radians(76)), t['v_pool'], 9.4, ha='center', va='center')
    # (b) section seen looking downstream, as (a) flows from left to right with the outer bank at the top: outer bank left, inner right
    xb = 690
    text(ax, xb, 128, t['v_b'], 10.5, weight='bold')
    rect(ax, xb, 168, 762, 312, WHITE, GRID, 1.1, z=0)
    X = lambda v: xb + 762 - v                                      # v from the inner bank
    bed = [(0, 236), (84, 236), (112, 300), (190, 330), (330, 356), (470, 392), (580, 430), (636, 436), (664, 380), (676, 226), (762, 226)]
    b = [(X(p), q) for p, q in bed]
    poly(ax, b + [(X(762), 479), (X(0), 479)], SOIL, z=3)
    poly(ax, [(X(100), 272), (X(673), 246), (X(664), 380), (X(636), 436), (X(580), 430), (X(470), 392), (X(330), 356), (X(190), 330), (X(112), 300)], WATER, z=2)
    line(ax, [(X(100), 272), (X(673), 246)], BLUE, 1.8, z=6)
    line(ax, b, SOIL_EDGE, 1.6, z=6)
    line(ax, [(X(100), 272), (X(673), 272)], BLUE, 1.0, ls=(0, (4, 3)), z=5)
    # screw: surface -> outer, down, near bed -> inner, up
    p = np.array([(222, 292), (380, 286), (540, 284), (604, 300), (624, 346), (612, 396), (560, 404), (430, 362), (300, 330), (214, 318)], float)
    u = np.linspace(0, len(p) - 1, 200)
    sm = np.column_stack([np.interp(u, range(len(p)), p[:, i]) for i in (0, 1)])
    ker = np.hanning(25); ker /= ker.sum()
    pad = np.vstack([np.repeat(sm[:1], 12, 0), sm, np.repeat(sm[-1:], 12, 0)])
    sm = np.column_stack([np.convolve(pad[:, i], ker, 'valid') for i in (0, 1)])
    sm[:, 0] = X(sm[:, 0])
    line(ax, sm[:86], BLUE, 2.6, z=9)
    arrow(ax, [tuple(sm[62]), tuple(sm[70])], BLUE, 2.6, size=17, z=10)
    line(ax, sm[86:196], BLUE, 2.0, ls=(0, (4, 3)), z=9)
    arrow(ax, [tuple(sm[190]), tuple(sm[199])], BLUE, 2.0, size=15, z=10)
    arrow(ax, [(X(398), 392), (X(292), 366)], SOIL_EDGE, 3.0, size=17, z=11)
    arrow(ax, [(X(430), 402), (X(536), 436)], ORANGE, 3.0, size=17, z=11)
    text(ax, X(18), 182, t['v_in'], 9.4, ha='right')
    text(ax, X(744), 182, t['v_out'], 9.4)
    text(ax, X(384), 206, t['v_ws'], 9.0, color=MUTED, ha='center')
    y = 508
    for kind, lab in (('surf', t['v_top']), ('bed', t['v_low']), ('sand', t['v_s1']), ('grav', t['v_s2'])):
        col, lw, ls = {'surf': (BLUE, 2.6, '-'), 'bed': (BLUE, 2.0, (0, (4, 3))), 'sand': (SOIL_EDGE, 3.0, '-'), 'grav': (ORANGE, 3.0, '-')}[kind]
        if kind == 'bed':
            line(ax, [(xb, y), (xb + 40, y)], col, lw, ls=ls)
            arrow(ax, [(xb + 38, y), (xb + 50, y)], col, lw, size=14)
        else:
            arrow(ax, [(xb, y), (xb + 50, y)], col, lw, size=15)
        text(ax, xb + 66, y, lab, 9.4, va='center')
        y += 32
    text(ax, xb + 66, y, t['v_n'], 9.4, va='center', weight='bold')
    return fig


# ---------------------------------------------------------------- 4. banks
def build_banks(lang):
    t = T[lang]
    fig, ax = canvas(880, W)
    title(ax, t['k_title'], t['k_sub'])
    w, h, gap = 452, 206, 24
    for r in range(2):
        y = 128 + r * 372
        text(ax, 48, y, t['k_rows'][r], 11, weight='bold')
        for k, (head, note) in enumerate(t['k_steps'][r]):
            x, top, bot, sea = 48 + k * (w + gap), y + 88, y + 40 + h, y + 134
            X = lambda v: x + v
            P = lambda pts: [(X(a), b) for a, b in pts]
            with Clipped(ax, x, y + 40, w, h):
                rect(ax, x, y + 40, w, h, WHITE, z=0)
                rect(ax, x, sea, w, bot - sea, WATER, z=1)
                if r == 0:
                    start = [(0, top + 122), (150, top + 122), (330, top), (w, top)]
                    prof = [[(0, top + 122), (128, top + 122), (164, top + 134), (190, top + 120), (212, top + 80), (330, top), (w, top)],
                            [(0, top + 122), (128, top + 122), (164, top + 132), (182, top + 120), (258, top + 68), (352, top), (w, top)],
                            [(0, top + 122), (128, top + 122), (190, top + 126), (208, top + 122), (388, top), (w, top)]][k]
                else:
                    start = [(0, top + 122), (196, top + 122), (232, top), (w, top)]
                    prof = [[(0, top + 122), (170, top + 122), (232, top + 138), (264, top + 120), (258, top + 66), (240, top), (w, top)],
                            [(0, top + 122), (170, top + 122), (232, top + 138), (268, top + 128), (290, top + 64), (312, top), (w, top)],
                            [(0, top + 122), (170, top + 122), (232, top + 138), (268, top + 128), (290, top + 64), (312, top), (w, top)]][k]
                poly(ax, P(prof) + [(X(w), bot), (X(0), bot)], SOIL, z=3)
                line(ax, P(prof), SOIL_EDGE, 1.6, z=6)
                line(ax, P(start), SOIL_EDGE, 1.1, ls=(0, (4, 3)), z=7)
                ripple(ax, X(0), X(((262, 288, 320), (252, 296, 296))[r][k]), sea, amp=2.2)
                if k == 0:                                            # flow digs the toe
                    arrow(ax, P([(64, top + 92), (150, top + 100)]), BLUE, 2.4, size=15, z=9)
                    arrow(ax, P([(186 if r == 0 else 236, top + 112), (118 if r == 0 else 172, top + 106)]), SOIL_EDGE, 2.4, size=14, z=9)
                if r == 0 and k == 1:
                    for a, b in ((330, 8), (296, 32), (262, 54), (226, 80)):
                        grain(ax, X(a - 6), top + b - 10, 6, z=9)
                    arrow(ax, P([(318, top - 12), (232, top + 48)]), ORANGE, 2.4, size=15, z=9)
                if r == 0 and k == 2:
                    arrow(ax, P([(250, top + 34), (310, top + 34)]), INK, 1.8, size=13, z=9)
                    a = np.linspace(0, math.atan2(122, 180), 20)
                    line(ax, [(X(208 + 60 * math.cos(q)), top + 122 - 60 * math.sin(q)) for q in a], MUTED, 1.2, z=9)
                    line(ax, P([(208, top + 122), (282, top + 122)]), MUTED, 1.0, z=9)
                    arrow(ax, P([(186, top + 108), (112, top + 106)]), SOIL_EDGE, 2.4, size=14, z=9)
                if r == 1 and k == 1:
                    block = [(250, top + 6), (302, top + 12), (282, top + 70), (256, top + 74)]
                    poly(ax, [(X(a - 14), b + 34) for a, b in block], '#d4c3a7', SOIL_EDGE, 1.2, z=8)
                    arrow(ax, P([(280, top - 4), (268, top + 42)]), ORANGE, 2.6, size=16, z=10)
                if r == 1 and k == 2:
                    for a, b, s in ((196, top + 100, 26), (232, top + 104, 30), (214, top + 76, 24), (252, top + 80, 20)):
                        poly(ax, [(X(a), b), (X(a + s), b - 4), (X(a + s + 4), b + s), (X(a + 3), b + s + 3)], '#d4c3a7', SOIL_EDGE, 1.1, z=8)
                    arrow(ax, P([(64, top + 92), (160, top + 96)]), BLUE, 2.4, size=15, z=9)
            rect(ax, x, y + 40, w, h, 'none', GRID, 1.1, z=12)
            badge(ax, x + 15, y + 40 + h + 28, str(k + 1), INK)
            text(ax, x + 42, y + 40 + h + 14, head, 10.2, weight='bold')
            text(ax, x + 42, y + 40 + h + 44, note, 9.2)
    return fig


# ---------------------------------------------------------------- 5. fate of a meandering river
def build_meander(lang):
    t = T[lang]
    fig, ax = canvas(860, W)
    title(ax, t['m_title'], t['m_sub'])
    w, h, gap = 452, 226, 24
    for r in range(2):
        y = 126 + r * 366
        text(ax, 48, y, t['m_rows'][r], 11, weight='bold')
        for k in range(3):
            x = 48 + k * (w + gap)
            cy = y + 40 + h / 2
            with Clipped(ax, x, y + 40, w, h):
                rect(ax, x, y + 40, w, h, LAND, z=0)
                if r == 0:
                    AMPS, WAVES, cw = (44, 80, 107), (290, 200, 138), 28

                    def course(m):                                    # one and a half waves, level before and after
                        p = centred(meander(1.5, AMPS[m], WAVES[m], 0, 0, half=0.0, m=600), x + w / 2 + (14 if m else 0), cy)
                        q = np.linspace(-1, 0, 60)[:-1, None] * [[300, 0]]
                        return np.vstack([p[0] + q, p, p[-1] - q[::-1]])
                    now = course(min(k + 1, 2))
                    if k < 2:
                        old = course(k)
                        for v in (cw / 2, -cw / 2):
                            line(ax, offset(old, v), MUTED, 1.0, ls=(0, (4, 3)), z=7)
                    if k == 0:
                        for i, side in ((259, -1), (459, 1)):         # apexes at s = 0.5 and 1.0
                            u = offset(now, side)[i] - now[i]
                            c = now[i] + u * 28
                            blob(ax, c[0], c[1], 38, 13, face='#d9e3c9', edge=GREEN, z=2, power=0)
                            plants(ax, [c[0] - 17, c[0], c[0] + 17], c[1] + 6, 11)
                            arrow(ax, [tuple(now[i] - u * 15), tuple(now[i] - u * 40)], INK, 1.8, size=13, z=10)
                    if k:                                             # neck of the first loop
                        a, b = np.arange(59, 259), np.arange(259, 459)
                        dist = np.hypot(now[a, 0][:, None] - now[b, 0][None], now[a, 1][:, None] - now[b, 1][None])
                        dist[np.abs(a[:, None] - b[None]) < 120] = 1e9
                        i, j = np.unravel_index(dist.argmin(), dist.shape)
                        i, j = a[i], b[j]
                        neck = (now[i] + now[j]) / 2
                    if k < 2:
                        channel(ax, now, cw, z=3)
                    if k == 1:
                        dim(ax, (neck[0] - 15, neck[1]), (neck[0] + 15, neck[1]), '', INK)
                        text(ax, neck[0], neck[1] - 34, t['m_neck'], 9.0, ha='center', va='center')
                    if k == 2:                                        # the flood cuts across the neck
                        i0 = a[np.argmin(np.abs(now[a[:i - 58], 1] - (neck[1] - 34)))]
                        j0 = j + np.argmin(np.abs(now[j:459, 1] - (neck[1] - 34)))
                        i1 = i + np.argmin(np.abs(now[i:259, 1] - (neck[1] + 24)))
                        j1 = 259 + np.argmin(np.abs(now[259:j, 1] - (neck[1] + 24)))
                        channel(ax, now[i1:j1], cw, face='#d3dfe6', edge=MUTED, lw=1.0, z=2)
                        q = np.linspace(0, 1, 40)[:, None]
                        d = np.array([0, 44.])
                        bez = (1 - q) ** 3 * now[i0] + 3 * (1 - q) ** 2 * q * (now[i0] + d) + 3 * (1 - q) * q ** 2 * (now[j0] + d) + q ** 3 * now[j0]
                        channel(ax, np.vstack([now[:i0], bez, now[j0 + 1:]]), cw + 2, z=4)
                        arrow(ax, [tuple(bez[4]), tuple(bez[20]), tuple(bez[35])], BLUE, 2.2, size=14, z=10)
                        text(ax, now[i1:j1, 0].min() - 26, neck[1] + 66, t['m_lake'], 9.0, ha='right', va='center')
                else:
                    if k == 0:                                        # inner bank stays, outer bank retreats
                        p = centred(meander(2.25, 46, 222, 0, 0, half=0.0, m=450), x + w / 2, cy)
                        curv = np.cos(2 * np.pi * np.linspace(0, 2.25, 450))        # > 0: bends towards larger y
                        for v in (15, -15):
                            line(ax, offset(p, v), MUTED, 1.0, ls=(0, (4, 3)), z=7)
                        lo, hi = offset(p, 15 + 24 * np.clip(-curv, 0, None)), offset(p, -15 - 24 * np.clip(curv, 0, None))
                        poly(ax, np.vstack([lo, hi[::-1]]), WATER, z=3)
                        for e in (lo, hi):
                            line(ax, e, SOIL_EDGE, 1.2, z=4)
                        for j in range(4):
                            i, side = 100 * (j + 1), 1 if j % 2 else -1
                            lens(ax, p, 30, i - 40, i + 40, side, 15, DEPOSIT, SOIL_EDGE, z=5)
                            u = offset(p, side)[i] - p[i]
                            arrow(ax, [tuple(p[i] - u * 42), tuple(p[i] - u * 70)], INK, 1.8, size=13, z=10)
                    else:
                        ww = 96 if k == 1 else 150
                        p = np.column_stack([np.linspace(x - 10, x + w + 10, 60), cy + (10 if k == 1 else 4) * np.sin(np.linspace(0, 11, 60))])
                        channel(ax, p, ww + 10 * np.sin(np.linspace(0, 8, 60)), z=3)
                        bars_ = [(70, -20, 52, 15, 2), (176, 20, 54, 15, -3), (292, -18, 56, 15, 3), (398, 20, 48, 14, -3)] if k == 1 else \
                            [(54, -34, 52, 16, 4), (74, 34, 48, 14, -6), (176, 0, 58, 17, 3), (184, -52, 36, 8, 2), (200, 52, 42, 10, 2), (302, -34, 54, 16, -5),
                             (312, 30, 50, 14, 6), (412, 2, 46, 14, 0), (404, -50, 32, 8, 0), (416, 50, 34, 9, 0)]
                        for bx, by, a, b, rot in bars_:
                            blob(ax, x + bx, cy + by, a, b, rot)
            rect(ax, x, y + 40, w, h, 'none', GRID, 1.1, z=12)
            text(ax, x, y + 40 + h + 12, t['m_steps'][r][k], 9.3)
    return fig


# ---------------------------------------------------------------- 6. breach
def build_breach(lang):
    t = T[lang]
    fig, ax = canvas(1010, W)
    title(ax, t['r_title'], t['r_sub'])
    text(ax, 48, 126, t['r_a'], 10.5, weight='bold')
    w, h, gap, y = 334, 186, 23, 166
    crest, ground, bed = y + 66, y + 134, y + 144
    for k, (head, note) in enumerate(t['r_steps']):
        x = 48 + k * (w + gap)
        X = lambda v: x + v
        P = lambda pts: [(X(a), b) for a, b in pts]
        toe = [[(236, ground)], [(222, ground - 10), (232, ground + 16), (258, ground + 20), (280, ground)],
               [(176, crest + 4), (186, crest + 40), (206, ground + 10), (228, ground + 28), (266, ground + 26), (292, ground)], None][k]
        if k < 3:
            prof = [(0, bed), (52, bed), (128, crest), (170, crest)] + toe + [(w, ground)]
        else:
            prof = [(0, bed), (60, bed), (120, bed + 6), (176, ground + 34), (232, ground + 38), (286, ground + 20), (318, ground), (w, ground)]
        level = crest - 14 if k < 3 else crest + 16
        with Clipped(ax, x, y, w, h):
            rect(ax, x, y, w, h, WHITE, z=0)
            if k < 3:
                nappe = [(0, level), (120, level), (150, crest - 9), (172, crest - 6)]
                nappe += [[(238, ground - 10), (w, ground - 9)], [(226, ground - 14), (246, ground - 8), (w, ground - 9)],
                          [(192, crest + 34), (216, ground - 4), (240, ground - 8), (w, ground - 9)]][k]
            else:
                nappe = [(0, level), (96, level + 6), (190, crest + 40), (260, crest + 48), (w, crest + 52)]
            poly(ax, P(nappe) + P(prof)[::-1], WATER, z=1)
            line(ax, P(nappe), BLUE, 1.8, z=7)
            poly(ax, P(prof) + [(X(w), y + h), (X(0), y + h)], SOIL, z=3)
            line(ax, P(prof), SOIL_EDGE, 1.5, z=6)
            if k > 0:
                line(ax, P([(128, crest), (170, crest), (236, ground), (300, ground)] if k < 3 else [(52, bed), (128, crest), (170, crest), (236, ground), (318, ground)]),
                     SOIL_EDGE, 1.1, ls=(0, (4, 3)), z=7)
            arrow(ax, P([(186, crest + 4), (232, crest + 48)] if k == 0 else [(190, crest + 4), (224, ground - 24)] if k == 1 else
                        [(196, crest + 12), (222, ground - 20)] if k == 2 else [(60, crest + 58), (168, crest + 74)]), BLUE, 2.4, size=15, z=9)
            if k == 3:
                arrow(ax, P([(214, crest + 84), (290, crest + 74)]), BLUE, 2.4, size=15, z=9)
            if k == 2:
                arrow(ax, P([(160, crest + 14), (178, crest + 52)]), ORANGE, 2.4, size=14, z=9)
        rect(ax, x, y, w, h, 'none', GRID, 1.1, z=12)
        text(ax, X(12), y + 10, t['r_river'], 8.8, color=MUTED)
        text(ax, X(w - 12), y + 10, t['r_land'], 8.8, color=MUTED, ha='right')
        badge(ax, x + 15, y + h + 28, str(k + 1), INK)
        text(ax, x + 40, y + h + 14, head, 10.2, weight='bold')
        text(ax, x + 40, y + h + 44, note, 9.2)
    # (b) plan
    yb = 458
    text(ax, 48, yb, t['r_b'], 10.5, weight='bold')
    x0, y0, pw, ph = 48, yb + 40, 650, 462
    lv = y0 + 128                                                     # levee line
    with Clipped(ax, x0, y0, pw, ph):
        rect(ax, x0, y0, pw, ph, LAND, z=0)
        rect(ax, x0, y0, pw, 100, WATER, z=1)
        line(ax, [(x0, y0 + 100), (x0 + pw, y0 + 100)], SOIL_EDGE, 1.4, z=4)
        g0, g1 = x0 + 214, x0 + 396                                   # gap of the breach
        for a, b in ((x0, g0), (g1, x0 + pw)):
            rect(ax, a, lv - 11, b - a, 22, '#c9b894', SOIL_EDGE, 1.2, z=5)
        poly(ax, [(g0, y0 + 98), (g1, y0 + 98), (g1, lv + 20), (g1 + 40, lv + 90), (g1 + 88, y0 + ph + 4), (g0 - 34, y0 + ph + 4), (g0 - 4, lv + 90), (g0, lv + 20)], WATER, z=2)
        blob(ax, (g0 + g1) / 2 + 24, lv + 236, 122, 74, 8, z=3, power=0)
        blob(ax, (g0 + g1) / 2 + 6, lv + 44, 66, 50, 88, face=DEEP, edge=BLUE, lw=1.2, z=4, power=0)
        for a, b in (((x0 + 30, y0 + 50), (x0 + 150, y0 + 50)), ((x0 + 480, y0 + 50), (x0 + 600, y0 + 50))):
            arrow(ax, [a, b], BLUE, 2.6 if a[0] < x0 + 100 else 1.8, size=16, z=9)
        for p in ([(x0 + 210, y0 + 54), (g0 + 40, y0 + 88), (g0 + 70, lv + 4)], [(x0 + 290, y0 + 42), (g0 + 120, y0 + 84), (g0 + 126, lv + 4)]):
            line(ax, p, BLUE, 2.2, z=9)
            arrow(ax, [p[-2], p[-1]], BLUE, 2.2, size=15, z=9)
        cxm = (g0 + g1) / 2
        for dx, ex in ((-50, -92), (10, 16), (66, 118)):
            arrow(ax, [(cxm + dx, lv + 120), (cxm + ex, lv + 190)], BLUE, 2.2, size=15, z=9)
        arrow(ax, [(g1 + 6, lv), (g1 + 78, lv)], INK, 2.4, size=16, z=11)
        arrow(ax, [(g0 - 4, lv), (g0 - 32, lv)], INK, 1.6, size=12, z=11)
    rect(ax, x0, y0, pw, ph, 'none', GRID, 1.1, z=12)
    text(ax, x0 + 30, y0 + 12, t['r_flow'], 9.2)
    text(ax, x0 + 16, lv + 18, t['r_levee'], 9.2)
    text(ax, x0 + pw - 12, lv + 18, t['r_wide'], 9.2, ha='right')
    text(ax, cxm + 6, lv + 50, t['r_hole'], 9.4, ha='center', va='center', weight='bold')
    text(ax, cxm + 24, lv + 252, t['r_splay'], 9.4, ha='center', va='center', weight='bold')
    # (c) profile landwards of the levee, Kinu River 2015
    text(ax, 776, yb, t['r_c'], 10.5, weight='bold')
    pa = plot_axes(fig, 850, yb + 60, 596, 384)
    x = np.linspace(0, 900, 451)
    hole = -1.7 * np.where(x < 62, np.sin(np.pi * np.clip((x + 8) / 70, 0, 1)) ** 0.7, 0)
    up = np.interp(x, [0, 62, 90, 150, 200, 260, 330, 400, 480, 580, 700, 780, 900], [0, 0, .03, .05, .12, .38, .66, .80, .66, .36, .14, .04, 0])
    y = hole + np.where(x < 62, 0, up)
    pa.axhline(0, color=SOIL_EDGE, lw=1.0, ls=(0, (4, 3)), zorder=4)
    pa.fill_between(x, 0, np.minimum(y, 0), color=DEEP, lw=0, zorder=2)
    pa.fill_between(x, 0, np.maximum(y, 0), color=DEPOSIT, lw=0, zorder=2)
    pa.plot(x, y, color=SOIL_EDGE, lw=1.8, zorder=5)
    pa.text(86, -1.25, t['r_c1'], fontsize=9.2, color=INK, va='center', linespacing=1.35)
    pa.text(118, 0.42, t['r_c2'], fontsize=9.2, color=INK, ha='center', va='center', linespacing=1.35)
    pa.text(430, 1.25, t['r_c3'], fontsize=9.2, color=INK, ha='center', va='center', linespacing=1.35)
    pa.set(xlim=(0, 900), ylim=(-2.0, 1.6), xlabel=t['r_cx'], ylabel=t['r_cy'], xticks=[0, 200, 400, 600, 800], yticks=[-2, -1, 0, 1])
    pa.xaxis.label.set_size(9.3); pa.yaxis.label.set_size(9.3)
    quiet(pa, 'y')
    return fig


# ---------------------------------------------------------------- 7. levee in ENCflow
def build_levee(lang):
    t = T[lang]
    fig, ax = canvas(746, W)
    title(ax, t['l_title'], t['l_sub'])
    w, gap, n, c = 690, 24, 12, 52
    for m, (head, note) in enumerate(((t['l_a'], t['l_an']), (t['l_b'], t['l_bn']))):
        x = 48 + m * (w + gap)
        text(ax, x, 128, head, 11, weight='bold')
        kblock(ax, x, 162, note, w - 20, 9.3)
        for r in range(2):
            top, h = 250 + r * 236, 200
            base = top + h
            z = np.array([22, 22, 22, 22, 22, 66, 66, 66, 66, 66, 66, 66], float)            # ground (pixels above the base)
            level = np.array([128] * 5 + [0] * 7, float)
            if m == 1:
                z[5:7] = 146
            if r == 1:
                z = np.array([22, 22, 18, 12, 6, 8, 18, 40, 60, 72, 74, 70], float)
                level = np.array([112, 111, 109, 106, 102, 98, 95, 93, 92, 90, 88, 86], float)
            x1 = x + 48
            with Clipped(ax, x1, top, n * c, h):
                rect(ax, x1, top, n * c, h, WHITE, z=0)
                for i in range(n):
                    xx = x1 + i * c
                    rect(ax, xx, base - z[i], c, z[i], SOIL if not (m == 1 and r == 0 and i in (5, 6)) else '#c9b894', SOIL_EDGE, 0.9, z=3)
                    if level[i] > z[i]:
                        rect(ax, xx, base - level[i], c, level[i] - z[i], WATER, '#a9c4e8', 0.7, z=2)
                if r == 1:
                    for i in range(n):                                # ground before
                        old = 22 if i < 5 else 66
                        line(ax, [(x1 + i * c, base - old), (x1 + (i + 1) * c, base - old)], SOIL_EDGE, 1.2, ls=(0, (4, 3)), z=6)
                    arrow(ax, [(x1 + 3.2 * c, base - 74), (x1 + 6.6 * c, base - 62)], BLUE, 2.6, size=16, z=9)
                    if m == 1:
                        line(ax, [(x1 + 5 * c, base - 22), (x1 + 5 * c, base - 146), (x1 + 7 * c, base - 146), (x1 + 7 * c, base - 66)], SOIL_EDGE, 1.2, ls=(0, (4, 3)), z=6)
                if m == 0:
                    xx = x1 + 5 * c
                    if r == 0:
                        line(ax, [(xx, base - 22), (xx, base - 146)], INK, 4.2, z=8)
                    else:
                        line(ax, [(xx, base - 66), (xx, base - 146)], INK, 1.6, ls=(0, (3, 3)), z=8)
            rect(ax, x1, top, n * c, h, 'none', GRID, 1.1, z=12)
            text(ax, x1 + 10, top + 10, t['l_rows'][r], 9.4, weight='bold')
            if r == 0:
                text(ax, x1 + 2.5 * c, base - 142, t['l_river'], 9.2, color=MUTED, ha='center', va='center')
                text(ax, x1 + 9.6 * c, base - 142, t['l_land'], 9.2, color=MUTED, ha='center', va='center')
                text(ax, x1 + (5 if m == 0 else 6) * c, base - 164, t['l_wall'], 9.2, ha='center', va='center')
            else:
                arrow(ax, [(x1 + (5 if m == 0 else 6) * c, base - 176), (x1 + (5 if m == 0 else 6) * c, base - 124)], INK, 2.0, size=14, z=10)
                text(ax, x1 + (5 if m == 0 else 6) * c + 18, base - 170, t['l_when'], 9.2, va='center')
                text(ax, x1, base + 14, t['l_scour'], 9.2)
    return fig


FIGS = [('riverbank_forms', build_forms), ('riverbank_bars', build_bars), ('riverbank_bend', build_bend), ('riverbank_banks', build_banks),
        ('riverbank_meander', build_meander), ('riverbank_breach', build_breach), ('riverbank_levee', build_levee)]


def draw(lang):
    return draw_all(FIGS, lang)


if __name__ == '__main__':
    i0 = 1 / 3066.
    print('B I^0.2/H: example river usual %.1f, flood %.1f' % (bars(30, 2, i0), bars(30, 4, i0)))
    print('  Ishikari River 1981 (11 m) %.1f, 1979 (7 m) %.1f' % (bars(250, 11, 1 / 3300), bars(250, 7, 1 / 3300)))
    for b, h in ((100, 1.4), (120, 1.25), (180, 1.0)):
        print('  Otofuke River 1981, width %d m, depth %.2f m: %.0f' % (b, h, bars(b, h, 1 / 160)))
    for i in (1 / 100, 1 / 1000, 1 / 5000):
        print('  slope 1/%.0f: bars from B/H %.0f, two rows from %.0f' % (1 / i, 7 / i ** 0.2, 30 / i ** 0.2))
    for h, r in ((2, 200), (4, 200)):
        print('bend of radius %d m, depth %d m: near-bed flow turned by %.1f deg, %.0f m per 100 m' % (r, h, math.degrees(math.atan(7 * h / r)), 700 * h / r))
    print('superelevation at 1.0 and 1.6 m/s: %.1f and %.1f cm' % (100 * 30 / G / 200, 100 * 1.6 ** 2 * 30 / G / 200))
    for c in (5, 10):
        print('vertical bank, cohesion %d kPa, 25 deg, 18 kN/m3: %.1f m' % (c, critical_height(c, 25)))
    print('K_b for 1.5 m per year, 10 days of flood, three times the critical stress: %.1e m/s' % (1.5 / (10 * 86400) / 2))
    for head in (2.0, 3.0):
        v = math.sqrt(G * 2 / 3 * head)
        print('breach, head %.0f m: %.1f m/s, %.1f m2/s, velocity %.1f times the flood of the river, cube %.0f'
              % (head, v, 1.7 * head ** 1.5, v / 1.59, (v / 1.59) ** 3))
    for x in (30, 300):
        print('breach width for a river %d m wide: %.0f m' % (x, breach_width(x)))
