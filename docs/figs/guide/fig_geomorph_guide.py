"""geoguide_*: figures for docs/users_guide/geomorph_guide.md (ja/en), the entrance page to sediment and landform change.

Three figures, no ENCflow output: (1) the journey of sediment from the hillslope to the sea with the phenomena met on the
way, (2) the four questions common to every phenomenon, (3) the time it takes to change the ground by one metre.
The bars of (3) come from published rates and from estimates made for this page: function `one_metre`.

Regenerate only this page with make_guide_figs.py geomorph_guide.
`python3 fig_geomorph_guide.py` prints the numbers behind (3).
"""
import math
import numpy as np
from _primer import (W, G, S_REL, GRID, WHITE, VIOLET, SOIL, SOIL_EDGE, ROCK, DEPOSIT, MUD, BLUE, ORANGE, INK, MUTED, RULE,
                     WATER, BED, canvas, plot_axes, text, line, arrow, kblock, title, quiet, poly, rect, grain, badge, dim,
                     ripple, draw_all, shields)

T = {
    'ja': {
        # 1 journey
        'j_title': '土砂の旅: 山の斜面から海まで、運び手が入れ替わる',
        'j_sub': '山から海までを横から見た模式図(縦方向を拡大)。丸の色はその現象で土砂を動かすもの、丸の中の文字は説明のある入門のページ。',
        'j_zones': ['山の斜面', '渓流・谷', '貯水池', '川', '河口', '海岸'],
        'j_items': [
            [('E', 'flow', '雨による斜面の侵食'), ('E', 'rock', '岩の風化・溶食'), ('E', 'grav', '土のクリープ'), ('C', 'grav', '斜面の崩壊')],
            [('C', 'mix', '土石流・ラハール'), ('C', 'mix', '天然ダムの決壊'), ('E', 'flow', '岩盤の下刻')],
            [('A', 'flow', '堆砂(礫・砂)'), ('A', 'flow', '泥の堆積'), ('A', 'flow', '排砂')],
            [('A', 'flow', '掃流砂・浮遊砂'), ('A', 'flow', '川底の上昇・低下'), ('B', 'flow', '砂州・蛇行'), ('B', 'grav', '河岸の崩れ'),
             ('B', 'flow', '破堤と落堀')],
            [('D', 'flow', 'デルタ・河口砂州'), ('D', 'flow', '泥の広がり')],
            [('D', 'flow', '沿岸漂砂'), ('D', 'flow', '岸沖の砂の動き'), ('D', 'flow', '津波が運ぶ砂'), ('C', 'grav', '地滑り津波')]],
        'j_movers': [('flow', '水の流れ・波'), ('grav', '重力(落ちる・ずれる)'), ('mix', '土砂と水が一体の流れ'), ('rock', '岩や土そのものの変化')],
        'j_pages': [('A', '川の土砂と河床の変化'), ('B', '砂州・蛇行・河岸と堤防'), ('C', '斜面の崩壊と土石流'),
                    ('D', '海岸と河口の土砂'), ('E', '斜面の侵食と長期の地形')],
        'j_mov': '動かすもの', 'j_pg': '入門のページ', 'j_size': '粒の大きさ', 'j_sizes': ['岩塊・巨礫', '礫', '砂', '泥(シルト・粘土)'],
        # 2 questions
        'q_title': 'どの現象にも共通の 4 つの問い',
        'q_sub': '式は現象ごとに違うが、答える順番は同じ。地面が変わると流れと傾きが変わり、1 に戻る(帰還)。',
        'q_steps': [('1', '何が動かすか', '水が底をこする力、\n重力、波。岩が土に\n変わることもある'),
                    ('2', 'いつ動き出すか', '動かす力が、とどめる\n力(重さ・摩擦・粘り・\n根)を超えたとき'),
                    ('3', 'どれだけ運ばれるか', '運べる量と、ある量の\n小さい方。運べる量に\n届くまでの遅れもある'),
                    ('4', '地面はどう変わるか', '入る土砂 − 出る土砂。\n多く運ばれるだけでは\n変わらない')],
        'q_push': '動かす力', 'q_hold': 'とどめる力', 'q_cap': '運べる量', 'q_sup': 'ある量', 'q_in': '入る', 'q_out': '出る', 'q_up': '差の分だけ\n上がる',
        'q_back': '地形が変わると、流れの集まり方と斜面の傾きが変わる',
        # 3 one metre
        'm_title': '地面の高さが 1 m 変わるのに、どれだけかかるか',
        'm_sub': '現象ごとの速さから求めた時間(対数目盛)。棒は速さの幅、右の文字は速さの出どころ。',
        'm_rows': [('土石流が止まって積もる', 'mix', '試算: 厚さ 2 m の先端が 1〜10 m/s で停止'),
                   ('出水中の川底(砂)', 'flow', '試算: 流砂量が 100 m で 1〜2 割変わる所'),
                   ('ダムのすぐ下流の川底の低下', 'flow', '米国の 21 のダムの下流の測量'),
                   ('耕した畑の土の侵食', 'flow', '世界の 448 の計測の中央値と平均'),
                   ('流域の平均の侵食', 'rock', '宇宙線がつくる核種による 1149 流域'),
                   ('むき出しの岩の侵食', 'rock', '同じ方法による 450 地点')],
        'm_ticks': ['1 秒', '1 分', '1 時間', '1 日', '1 年', '100 年', '1 万年', '100 万年'],
        'm_x': '1 m 変わるのにかかる時間',
        'm_bands': [('そのままの時間で計算する', '1 回の出水・1 回の土石流'), ('変化を速めて計算する', '年〜百年の河床・汀線'),
                    ('代表の出水や雨の\nくり返しとみなす', '千年より長い地形の発達')],
    },
    'en': {
        'j_title': 'The journey of sediment: from the hillslope to the sea, one carrier hands over to the next',
        'j_sub': 'Schematic side view from the mountains to the sea (vertical scale exaggerated). Disc colour: what moves the sediment. Letter: the primer that explains it.',
        'j_zones': ['Hillslope', 'Torrent, valley', 'Reservoir', 'River', 'River mouth', 'Coast'],
        'j_items': [
            [('E', 'flow', 'erosion by rain'), ('E', 'rock', 'rock weathering'), ('E', 'grav', 'soil creep'), ('C', 'grav', 'slope failure')],
            [('C', 'mix', 'debris flow, lahar'), ('C', 'mix', 'landslide dams'), ('E', 'flow', 'bedrock incision')],
            [('A', 'flow', 'gravel, sand delta'), ('A', 'flow', 'settling mud'), ('A', 'flow', 'flushing')],
            [('A', 'flow', 'bed, suspended load'), ('A', 'flow', 'bed rise and fall'), ('B', 'flow', 'bars, meanders'), ('B', 'grav', 'bank collapse'),
             ('B', 'flow', 'levee breach, scour')],
            [('D', 'flow', 'delta, mouth bar'), ('D', 'flow', 'spreading mud')],
            [('D', 'flow', 'longshore drift'), ('D', 'flow', 'cross-shore sand'), ('D', 'flow', 'tsunami sand'), ('C', 'grav', 'landslide tsunami')]],
        'j_movers': [('flow', 'flowing water, waves'), ('grav', 'gravity (falls, slides)'), ('mix', 'sediment-water mixture'), ('rock', 'rock and soil themselves')],
        'j_pages': [('A', 'River sediment and bed'), ('B', 'Bars, banks, levees'), ('C', 'Slope failure, debris flow'),
                    ('D', 'Coast and river mouth'), ('E', 'Slopes, long-term landscape')],
        'j_mov': 'moved by', 'j_pg': 'primer', 'j_size': 'grain size', 'j_sizes': ['rock blocks, boulders', 'gravel', 'sand', 'mud (silt, clay)'],
        'q_title': 'Four questions common to every phenomenon',
        'q_sub': 'The equations differ, but the order of the answers does not. Once the ground changes, flow and slope change: back to 1 (feedback).',
        'q_steps': [('1', 'What moves it?', 'Water dragging on the\nbed, gravity, waves; or\nrock turning into soil'),
                    ('2', 'When does it start?', 'When the driving force\nexceeds weight, friction,\ncohesion and roots'),
                    ('3', 'How much moves?', 'The smaller of capacity\nand supply, often with\na lag before capacity'),
                    ('4', 'Rise or fall?', 'Sediment in − sediment\nout. A large transport\nalone changes nothing')],
        'q_push': 'drive', 'q_hold': 'hold', 'q_cap': 'capacity', 'q_sup': 'supply', 'q_in': 'in', 'q_out': 'out', 'q_up': 'rises by the\ndifference',
        'q_back': 'A changed ground changes where the flow gathers and how steep the slopes are',
        'm_title': 'How long does it take to change the ground by one metre?',
        'm_sub': 'Time derived from the rate of each process (logarithmic axis). Bars: range of the rate. Right: where the rate comes from.',
        'm_rows': [('Debris flow coming to rest', 'mix', 'estimate: a 2 m deep front at 1-10 m/s stops'),
                   ('River bed in flood (sand)', 'flow', 'estimate: transport changes 10-20 % over 100 m'),
                   ('Bed lowering just below a dam', 'flow', 'surveys below 21 dams in the USA'),
                   ('Soil erosion on ploughed fields', 'flow', 'median and mean of 448 measurements worldwide'),
                   ('Mean erosion of drainage basins', 'rock', '1149 basins, cosmogenic nuclides'),
                   ('Erosion of bare rock', 'rock', '450 outcrops, same method')],
        'm_ticks': ['1 s', '1 min', '1 h', '1 day', '1 yr', '100 yr', '10 kyr', '1 Myr'],
        'm_x': 'time needed to change the ground by 1 m',
        'm_bands': [('simulate in real time', 'one flood, one debris flow'), ('speed up the bed change', 'years to a century'),
                    ('repeat a typical flood or rain', 'beyond a thousand years')],
    },
}

MOVER = {'flow': BLUE, 'grav': ORANGE, 'mix': VIOLET, 'rock': MUTED}
YEAR = 365.25 * 86400.0


# ================================================================ estimates quoted in the page
def one_metre():
    """[(key, shortest, longest time in s for a 1 m change of the ground)]."""
    # sand bed of the example river in flood: depth 4 m, slope 1/3000, 0.5 mm sand, Meyer-Peter & Mueller (1948),
    # transport changing by 10-20 % over 100 m of river, porosity 0.4
    d, h, slope = 0.5e-3, 4.0, 1 / 3000
    th = shields(math.sqrt(G * h * slope), d)
    qb = 8 * (th - 0.047) ** 1.5 * math.sqrt(S_REL * G * d ** 3)
    bed = [0.6 * 100.0 / (f * qb) for f in (0.2, 0.1)]
    # debris-flow front, 2 m deep, volume concentration 0.45, deposit 0.6: a deposit of 1.5 m forms while a stretch of
    # ten depths (20 m) of the front runs in at 1-10 m/s
    deb = [20.0 / v / (2.0 * 0.45 / 0.6) for v in (10.0, 1.0)]
    # Williams & Wolman (1984): up to 7.5 m, mostly within the first one or two decades; 1 m in 20 years as the slow end
    dam = [YEAR * 10.0 / 7.5, YEAR * 20.0]
    farm = [YEAR * 1000.0 / r for r in (3.939, 1.537)]           # Montgomery (2007), mm/yr
    basin = [YEAR * 1e6 / r for r in (218.0, 54.0)]              # Portenga & Bierman (2011), m/Myr
    rock = [YEAR * 1e6 / r for r in (12.0, 5.4)]
    return [('debris', *deb), ('flood', *bed), ('dam', *dam), ('farm', *farm), ('basin', *basin), ('rock', *rock)], th, qb


# ---------------------------------------------------------------- 1. journey
def build_journey(lang):
    t = T[lang]
    fig, ax = canvas(1125, W)
    title(ax, t['j_title'], t['j_sub'])
    x0, x1, base = 40, 1460, 700
    edges = [40, 285, 500, 735, 985, 1215, 1460]
    top = [(40, 236), (96, 205), (150, 262), (232, 398), (296, 446), (392, 494), (500, 536), (596, 560), (640, 604), (700, 612),
           (704, 612)]
    down = [(728, 612), (760, 618), (985, 636), (1070, 642), (1150, 652), (1212, 676), (1300, 716), (1460, 738)]
    base = 770
    # ground
    poly(ax, top + down + [(1460, base), (40, base)], SOIL, z=2)
    rockline = [(40, 262), (96, 232), (150, 288), (232, 420), (296, 452), (392, 499), (500, 548), (640, 650), (760, 662), (985, 690),
                (1150, 716), (1300, 748), (1460, 762)]
    poly(ax, rockline + [(1460, base), (40, base)], ROCK, z=3)
    line(ax, top, SOIL_EDGE, 1.6, z=6)
    line(ax, down, SOIL_EDGE, 1.6, z=6)
    # reservoir: water, coarse delta, fine bottom layer
    lev = 545
    poly(ax, [(520, lev), (704, lev), (704, 612), (640, 604), (596, 560), (540, 546)], WATER, z=3)
    line(ax, [(532, lev), (704, lev)], BLUE, 1.6, z=7)
    poly(ax, [(500, 536), (596, 560), (640, 604), (612, 606), (560, 580)], DEPOSIT, SOIL_EDGE, .8, z=4)
    poly(ax, [(612, 606), (640, 596), (704, 598), (704, 612), (640, 616)], MUD, z=5)
    poly(ax, [(704, 530), (716, 530), (734, 616), (704, 616)], '#8f9297', z=8)                 # dam
    # river and sea
    sea = 640
    poly(ax, [(730, 612), (760, 618), (985, 636), (1070, 642), (1070, sea - 6), (985, 622), (760, 604), (734, 600)], WATER, z=5)
    line(ax, [(734, 600), (760, 604), (985, 622), (1068, sea - 5)], BLUE, 1.6, z=7)
    poly(ax, [(1040, sea)] + [p for p in down if p[0] >= 1070] + [(1460, sea)], WATER, z=3)
    poly(ax, [(985, 636), (1070, 642), (1150, 652), (1212, 676), (1160, 690), (1060, 668)], DEPOSIT, SOIL_EDGE, .8, z=4)
    poly(ax, [(1212, 676), (1300, 716), (1460, 738), (1460, 744), (1300, 726), (1190, 690)], MUD, z=4)
    ripple(ax, 1068, 1460, sea, amp=5, wave=44)
    # rain and slope
    for k in range(9):
        xx = 66 + 24 * k
        yy = 128 + 9 * (k % 3)
        line(ax, [(xx, yy), (xx - 7, yy + 26)], BLUE, 1.2, z=6)
    poly(ax, [(150, 262), (178, 296), (206, 340), (222, 380), (232, 398), (216, 386), (182, 340), (160, 296)], '#c98b62', z=7)   # failed soil
    arrow(ax, [(196, 292), (238, 366)], ORANGE, 2.0, size=12)
    # debris-flow surge in the torrent
    surge = [(330, 463), (344, 452), (372, 458), (404, 470), (420, 486), (418, 507), (392, 494)]
    poly(ax, surge, '#8d7fc7', VIOLET, 1.1, z=7)
    for gx, gy, gr in ((412, 490, 9), (398, 482, 8), (384, 474, 7), (368, 471, 5), (354, 466, 4)):
        grain(ax, gx, gy, gr, z=9)
    arrow(ax, [(424, 468), (474, 494)], VIOLET, 2.0, size=12)
    # grains in the river, sand at the mouth
    for gx, gy, gr in ((790, 612, 5), (822, 616, 5), (868, 618, 4), (912, 623, 4), (948, 626, 3)):
        grain(ax, gx, gy, gr, z=9)
    for gx, gy in ((840, 607), (890, 611), (930, 614), (968, 620), (1010, 628)):
        grain(ax, gx, gy, 2, face=MUD, z=9)
    arrow(ax, [(800, 588), (872, 594)], BLUE, 1.8, size=12)
    arrow(ax, [(1112, 624), (1172, 624)], BLUE, 1.8, size=12)
    arrow(ax, [(1420, 616), (1330, 616)], BLUE, 1.8, size=12)
    # zones
    for x in edges[1:-1]:
        line(ax, [(x, 140), (x, 1042)], RULE, 1.0, ls=(0, (4, 4)), z=1)
    xs = [(a + b) / 2 for a, b in zip(edges, edges[1:])]
    for k, (a, name) in enumerate(zip(edges, t['j_zones'])):
        text(ax, a + 14, 792, name, 11.5, weight='bold')
        for i, (page, mover, label) in enumerate(t['j_items'][k]):
            yy = 852 + i * 40
            badge(ax, a + 27, yy, page, MOVER[mover], r=14, size=8.6)
            text(ax, a + 50, yy, label, 9.3, va='center')
    # keys
    y = 1076
    line(ax, [(40, 1048), (1460, 1048)], RULE, 1.0)
    text(ax, 48, y, t['j_mov'], 9.3, color=MUTED, va='center')
    x = 190 if lang == 'ja' else 170
    step = (205, 262, 268, 0) if lang == 'ja' else (244, 250, 262, 0)
    for (m, label), dx in zip(t['j_movers'], step):
        badge(ax, x, y, '', MOVER[m], r=9)
        text(ax, x + 18, y, label, 9.3, va='center')
        x += dx
    text(ax, 48, y + 30, t['j_pg'], 9.3, color=MUTED, va='center')
    x = 190 if lang == 'ja' else 130
    step = (252, 270, 236, 214, 0) if lang == 'ja' else (256, 240, 286, 250, 0)
    for (m, label), dx in zip(t['j_pages'], step):
        text(ax, x, y + 30, m, 9.3, weight='bold', va='center', ha='center')
        text(ax, x + 16, y + 30, label, 9.3, va='center')
        x += dx
    return fig


# ---------------------------------------------------------------- 2. the four questions
def build_questions(lang):
    t = T[lang]
    fig, ax = canvas(690, W)
    title(ax, t['q_title'], t['q_sub'])
    w, gap, x0, y0 = 316, 44, 52, 150
    xs = [x0 + k * (w + gap) for k in range(4)]
    for k, (x, (n, head, note)) in enumerate(zip(xs, t['q_steps'])):
        rect(ax, x, y0, w, 402, WHITE, GRID, 1.2, z=1)
        badge(ax, x + 30, y0 + 34, n, INK, r=17, size=10)
        text(ax, x + 58, y0 + 34, head, 11.5 if lang == 'ja' else 11, weight='bold', va='center')
        text(ax, x + 22, y0 + 292, note, 9.5, color=MUTED)
        if k < 3:
            arrow(ax, [(x + w + 5, y0 + 200), (x + w + gap - 5, y0 + 200)], INK, 2.0, size=13)
    # 1 forces on a grain and on a soil block
    x = xs[0]
    poly(ax, [(x + 20, y0 + 262), (x + 20, y0 + 238), (x + 164, y0 + 238), (x + 296, y0 + 118), (x + 296, y0 + 262)], SOIL, z=2)
    line(ax, [(x + 20, y0 + 238), (x + 164, y0 + 238), (x + 296, y0 + 118)], SOIL_EDGE, 1.4)
    grain(ax, x + 96, y0 + 221, 16)
    for i, (yy, ln) in enumerate(((150, 78), (176, 64), (202, 40))):
        arrow(ax, [(x + 24, y0 + yy), (x + 24 + ln, y0 + yy)], BLUE, 1.8, size=11)
    poly(ax, [(x + 208, y0 + 198), (x + 262, y0 + 149), (x + 246, y0 + 131), (x + 192, y0 + 180)], '#c98b62', ORANGE, 1.0, z=7)
    arrow(ax, [(x + 227, y0 + 164), (x + 227, y0 + 232)], ORANGE, 2.0, size=12)
    # 2 balance
    x = xs[1]
    cx, cy = x + w / 2, y0 + 128
    line(ax, [(cx, cy), (cx, cy + 118)], INK, 2.2)
    line(ax, [(cx - 44, cy + 118), (cx + 44, cy + 118)], INK, 2.2)
    a, b = (cx - 88, cy + 26), (cx + 88, cy - 26)
    line(ax, [a, b], INK, 2.2)
    for (px, py), c, lab in ((a, BLUE, t['q_push']), (b, MUTED, t['q_hold'])):
        line(ax, [(px, py), (px - 30, py + 46)], INK, 1.0)
        line(ax, [(px, py), (px + 30, py + 46)], INK, 1.0)
        poly(ax, [(px - 42, py + 46), (px + 42, py + 46), (px + 28, py + 60), (px - 28, py + 60)], c, z=7)
        text(ax, px, py + 66, lab, 9, ha='center')
    # 3 capacity and supply
    x = xs[2]
    for px, hh, c, lab in ((x + 96, 128, BLUE, t['q_cap']), (x + 216, 78, DEPOSIT, t['q_sup'])):
        rect(ax, px - 38, y0 + 230 - hh, 76, hh, c, z=4)
        text(ax, px, y0 + 238, lab, 9, ha='center')
    line(ax, [(x + 40, y0 + 230), (x + 272, y0 + 230)], MUTED, 1.2)
    line(ax, [(x + 40, y0 + 152), (x + 272, y0 + 152)], INK, 1.4, ls=(0, (4, 3)), z=9)
    # 4 control volume
    x = xs[3]
    poly(ax, [(x + 20, y0 + 262), (x + 20, y0 + 214), (x + 296, y0 + 214), (x + 296, y0 + 262)], SOIL, z=2)
    poly(ax, [(x + 96, y0 + 214), (x + 124, y0 + 192), (x + 192, y0 + 192), (x + 220, y0 + 214)], DEPOSIT, SOIL_EDGE, 1.0, z=4)
    line(ax, [(x + 20, y0 + 214), (x + 296, y0 + 214)], SOIL_EDGE, 1.3, ls=(0, (4, 3)), z=5)
    for xx in (x + 96, x + 220):
        line(ax, [(xx, y0 + 96), (xx, y0 + 240)], GRID, 1.2, ls=(0, (4, 3)))
    arrow(ax, [(x + 26, y0 + 150), (x + 92, y0 + 150)], SOIL_EDGE, 5.0, size=20)
    arrow(ax, [(x + 226, y0 + 150), (x + 282, y0 + 150)], SOIL_EDGE, 2.2, size=13)
    text(ax, x + 52, y0 + 110, t['q_in'], 9.5, ha='center')
    text(ax, x + 254, y0 + 110, t['q_out'], 9.5, ha='center')
    text(ax, x + 158, y0 + 106, t['q_up'], 9.2, ha='center')
    # feedback
    yy = y0 + 402 + 52
    line(ax, [(xs[3] + w / 2, y0 + 402 + 6), (xs[3] + w / 2, yy), (xs[0] + w / 2, yy)], INK, 2.0)
    arrow(ax, [(xs[0] + w / 2, yy), (xs[0] + w / 2, y0 + 402 + 8)], INK, 2.0, size=13)
    text(ax, W / 2, yy + 14, t['q_back'], 10, ha='center')
    return fig


# ---------------------------------------------------------------- 3. one metre of change
def build_metre(lang):
    t = T[lang]
    rows, _, _ = one_metre()
    fig, ax = canvas(800, W)
    title(ax, t['m_title'], t['m_sub'])
    left, right, top, step = 370, 1090, 262, 66
    lo, hi = -1.2, math.log10(3e6 * YEAR)
    px = lambda s: left + (math.log10(s) - lo) / (hi - lo) * (right - left)
    bottom = top + step * len(rows)
    ticks = [1, 60, 3600, 86400, YEAR, 100 * YEAR, 1e4 * YEAR, 1e6 * YEAR]
    # how to calculate
    bands = [(10 ** lo, 0.3 * YEAR), (0.3 * YEAR, 300 * YEAR), (300 * YEAR, 10 ** hi)]
    for k, ((a, b), (head, note)) in enumerate(zip(bands, t['m_bands'])):
        xa, xb = px(a) + 2, px(b) - 2
        rect(ax, xa, 142, xb - xa, bottom - 142, '#f2f5f9' if k % 2 == 0 else '#fbfbfc', z=0)
        kblock(ax, xa + 10, 150, head, xb - xa - 16, 9.2, weight='bold')
        kblock(ax, xa + 10, 206, note, xb - xa - 16, 8.4, color=MUTED)
    for s, lab in zip(ticks, t['m_ticks']):
        line(ax, [(px(s), top - 6), (px(s), bottom)], RULE, 1.0, z=1)
        text(ax, px(s), bottom + 12, lab, 8.8, color=MUTED, ha='center')
    line(ax, [(left, bottom), (right, bottom)], GRID, 1.2)
    text(ax, (left + right) / 2, bottom + 48, t['m_x'], 9.5, ha='center')
    for i, ((_, a, b), (name, mover, src)) in enumerate(zip(rows, t['m_rows'])):
        y = top + step * i + step / 2
        text(ax, left - 18, y, name, 10, ha='right', va='center')
        rect(ax, px(a), y - 13, max(px(b) - px(a), 8), 26, MOVER[mover], z=6)
        kblock(ax, right + 26, y - 20, src, 352, 8.8, color=MUTED)
    return fig


FIGS = [('geoguide_journey', build_journey), ('geoguide_questions', build_questions), ('geoguide_metre', build_metre)]


def draw(lang):
    return draw_all(FIGS, lang)


if __name__ == '__main__':
    rows, th, qb = one_metre()
    print('sand bed in flood: Shields number %.3f, bed load %.3e m2/s' % (th, qb))
    for k, a, b in rows:
        print('%-7s 1 m in %.3g - %.3g s = %.3g - %.3g days = %.3g - %.3g yr' % (k, a, b, a / 86400, b / 86400, a / YEAR, b / YEAR))
