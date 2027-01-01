"""overview_scope: from the mountains to the sea on one grid.  (a) places, (b) phenomena by place and kind, (c) chains."""
import math
from _overview import *

XL, XR = 138, 1466
KX = (XR - XL) / 1420.0
ICE, ICE_E, SCAR, GREY = '#f2f8fc', '#a9c3d8', '#c98b62', '#8f9297'
B, O, V, Tl, M = BLUE, ORANGE, VIOLET, TEAL, MAGENTA
T = {'ja': {
    'title': '山から海まで、続けて起こることを、1 つの格子の上で計算する',
    'sub': '(a) 横から見た模式図(縦方向を拡大)。(b) 計算できる現象を、起こる場所と種類で並べたもの。(c) 種類をまたぐ連鎖の例。',
    'zones': ['山', '谷', '川', '平地・町', '海岸', '海'],
    'rows': [
        ('雨・雪', B, [(40, 300, '降雪、積雪・融雪、氷河'), (300, 760, '降雨、葉や枝の遮断'), (760, 1290, '蒸発散')]),
        ('地表の水', B, [(40, 300, '斜面の流れ'), (300, 540, '渓流、急な出水'), (540, 760, '貯水池、川の洪水'), (760, 1110, '破堤、氾濫、内水'), (1110, 1290, '高潮、波浪'), (1290, 1460, '潮汐、津波')]),
        ('地中の水', B, [(40, 540, 'しみ込み、斜面の地下水、湧出'), (540, 760, '川との出入り'), (760, 1110, '下水道、井戸、湧水'), (1110, 1290, '海からの塩水')]),
        ('土砂・地形', O, [(40, 300, '斜面の侵食と崩壊'), (300, 540, '土石流、天然ダム'), (540, 760, '堆砂、河床変動'), (760, 1110, '洗掘、落堀、堆積'), (1110, 1460, 'デルタ、漂砂、津波の砂')]),
        ('溶けた物質', Tl, [(300, 760, '重金属、雨の中の物質'), (760, 1110, '肥料、汚れ、土の塩分'), (1110, 1290, '塩水くさび')]),
        ('流れる物', M, [(40, 540, '倒木、流木'), (540, 760, '橋の流木'), (760, 1110, '壊れた家屋の瓦礫'), (1110, 1460, '材木、船、コンテナ')]),
        ('人の施設', MUTED, [(300, 540, '砂防堰堤'), (540, 760, 'ダム、堰、橋'), (760, 1110, '堤防、水田、ポンプ、水路'), (1110, 1290, '防潮堤、水門')])],
    'chains': [
        ('天然ダムの決壊', 1, [(B, '豪雨'), (O, '斜面の崩壊'), (O, '土石流'), (O, '天然ダム'), (B, '湛水・決壊'), (B, '下流の洪水'), (M, '家屋の破壊')], XL),
        ('降灰のあとの泥流', 1, [(O, '降灰'), (B, 'しみ込みの低下'), (O, '泥流'), (O, '扇状地の堆積')], XL),
        ('豪雨と高潮が重なる町', 1, [(B, '豪雨・高潮'), (B, '下水道の逆流'), (B, '低地の浸水')], 838),
        ('津波と漂流物', -1, [(O, '海底の隆起'), (B, '津波'), (M, '家屋の破壊'), (M, '瓦礫が沖へ')], XR)],
    'kinds': [(B, '水'), (O, '土砂・地形'), (Tl, '溶けた物質'), (M, '流れる物')], 'chain': '連鎖の例'},
  'en': {
    'title': 'From the mountains to the sea: what happens in sequence is computed on one grid',
    'sub': '(a) Schematic side view (vertical scale exaggerated). (b) Phenomena that can be computed, by place and kind. (c) Examples of chains across kinds.',
    'zones': ['mountain', 'valley', 'river', 'plain, town', 'coast', 'sea'],
    'rows': [
        ('rain, snow', B, [(40, 300, 'snowpack, glaciers'), (300, 760, 'rainfall, interception by leaves'), (760, 1290, 'evapotranspiration')]),
        ('surface', B, [(40, 300, 'overland flow'), (300, 540, 'torrents, flash floods'), (540, 760, 'reservoirs, river floods'), (760, 1110, 'levee breach, inundation'), (1110, 1290, 'surge, waves'), (1290, 1460, 'tide, tsunami')]),
        ('subsurface', B, [(40, 540, 'infiltration, hillslope groundwater, seepage'), (540, 760, 'river exchange'), (760, 1110, 'sewers, wells, springs'), (1110, 1290, 'seawater intrusion')]),
        ('sediment', O, [(40, 300, 'erosion, landslides'), (300, 540, 'debris flow'), (540, 760, 'bed change, siltation'), (760, 1110, 'scour, deposition'), (1110, 1460, 'deltas, littoral drift, tsunami sand')]),
        ('solutes', Tl, [(300, 760, 'heavy metals, solutes in rain'), (760, 1110, 'fertilizer, wash-off, soil salt'), (1110, 1290, 'salt wedge')]),
        ('floating', M, [(40, 540, 'fallen trees, driftwood'), (540, 760, 'log jams'), (760, 1110, 'debris of houses'), (1110, 1460, 'timber, ships, containers')]),
        ('facilities', MUTED, [(300, 540, 'check dams'), (540, 760, 'dams, weirs, bridges'), (760, 1110, 'levees, paddies, pumps'), (1110, 1290, 'seawalls, gates')])],
    'chains': [
        ('landslide dam', 1, [(B, 'heavy rain'), (O, 'landslide'), (O, 'debris flow'), (O, 'dam'), (B, 'lake, breach'), (B, 'flood'), (M, 'houses destroyed')], XL),
        ('ash, then lahar', 1, [(O, 'ash fall'), (B, 'less infiltration'), (O, 'lahar'), (O, 'fan deposit')], XL),
        ('compound flood', 1, [(B, 'rain + surge'), (B, 'sewers flow back'), (B, 'flooding')], 876),
        ('tsunami and debris', -1, [(O, 'sea-floor uplift'), (B, 'tsunami'), (M, 'houses destroyed'), (M, 'out to sea')], XR)],
    'kinds': [(B, 'water'), (O, 'sediment, landform'), (Tl, 'solutes'), (M, 'floating objects')], 'chain': 'chains'}}


def house(ax, x, y, s=1.0, rot=0.0, wall='#efe9df', roof='#b9655a'):
    c, d = math.cos(rot), math.sin(rot)
    R = lambda px, py: (x + s * (px * c - py * d), y + s * (px * d + py * c))
    poly(ax, [R(-17, 0), R(17, 0), R(17, -22), R(-17, -22)], wall, '#a79f92', .8, z=9)
    poly(ax, [R(-22, -22), R(22, -22), R(0, -38)], roof, '#8f4b42', .8, z=9)


def tree(ax, x, y, s=1.0):
    rect(ax, x - 2 * s, y - 10 * s, 4 * s, 10 * s, '#8c7b63', z=7)
    poly(ax, [(x - 9 * s, y - 9 * s), (x + 9 * s, y - 9 * s), (x, y - 32 * s)], '#7fa58a', z=7)


def landscape(ax, dy):
    Y = lambda pts: [(x, y + dy) for x, y in pts]
    top = [(40, 258), (74, 214), (112, 172), (150, 226), (196, 268), (236, 306), (290, 366), (330, 394), (400, 420), (470, 440), (540, 458),
           (600, 474), (640, 480), (800, 490), (814, 458), (828, 458), (850, 506), (1092, 510), (1106, 474), (1118, 474), (1132, 512), (1184, 526),
           (1262, 562), (1340, 590), (1460, 606)]
    base = 650
    poly(ax, Y(top + [(1460, base), (40, base)]), SOIL, z=3)
    rock = [(40, 284), (74, 240), (112, 200), (150, 252), (196, 292), (236, 332), (290, 388), (330, 408), (400, 434), (470, 462), (540, 492), (600, 522),
            (700, 556), (850, 584), (1092, 600), (1262, 622), (1460, 636)]
    poly(ax, Y(rock + [(1460, base), (40, base)]), ROCK, z=4)
    line(ax, Y(top), SOIL_EDGE, 1.5, z=7)
    # groundwater table, seawater in the ground
    line(ax, Y([(60, 262), (112, 214), (196, 284), (290, 378), (400, 428), (540, 474), (640, 484), (850, 520), (1000, 522), (1128, 516)]), BLUE, 1.2, ls=(0, (5, 3)), z=6)
    poly(ax, Y([(1132, 513), (1184, 527), (1262, 563), (1340, 591), (1460, 607), (1460, 650), (1010, 650), (1060, 590), (1100, 544)]), TEAL, z=5, alpha=0.20)
    # snow, glacier
    poly(ax, Y([(112, 172), (150, 226), (140, 224), (128, 214), (116, 224), (104, 212), (92, 222), (74, 214)]), WHITE, ICE_E, .9, z=8)
    poly(ax, Y([(150, 226), (196, 268), (214, 285), (206, 292), (184, 274), (160, 252), (143, 234)]), ICE, ICE_E, 1.0, z=8)
    for k in range(7):
        ax.add_patch(Circle((70 + 18 * k, 138 + dy + 9 * (k % 2)), 2.6, facecolor=ICE_E, edgecolor='none', zorder=8))
    for k in range(20):
        xx, yy = 232 + 34 * k, 134 + dy + 10 * (k % 3)
        line(ax, [(xx, yy), (xx - 7, yy + 24)], BLUE, 1.2, z=6)
    # slope failure, debris flow
    poly(ax, Y([(236, 306), (290, 366), (298, 380), (282, 378), (252, 346), (240, 322)]), SCAR, SOIL_EDGE, .8, z=8)
    arrow(ax, Y([(276, 322), (318, 366)]), ORANGE, 2.0, size=12)
    poly(ax, Y([(338, 396), (350, 382), (378, 386), (404, 398), (416, 412), (414, 426), (400, 420)]), '#8d7fc7', VIOLET, 1.0, z=8)
    for gx, gy, r in ((406, 412, 7), (393, 404, 6), (380, 397, 5), (366, 392, 4)):
        grain(ax, gx, gy + dy, r, z=9)
    for x, y, s in ((60, 236, .8), (224, 296, .8), (314, 382, .8), (438, 430, .9), (456, 436, .8)):
        tree(ax, x, y + dy, s)
    # reservoir and dam, river, levee, flood
    poly(ax, Y([(476, 444), (600, 444), (600, 474), (540, 458), (476, 442)]), WATER, z=5)
    line(ax, Y([(480, 444), (600, 444)]), BLUE, 1.6, z=8)
    poly(ax, Y([(600, 430), (612, 430), (630, 478), (600, 478)]), GREY, z=9)
    poly(ax, Y([(626, 478), (640, 480), (800, 490), (806, 474), (800, 472), (640, 466), (626, 470)]), WATER, z=6)
    line(ax, Y([(626, 470), (640, 466), (805, 472)]), BLUE, 1.6, z=8)
    for x, y, a in ((694, 466, 6), (714, 470, -8), (742, 468, 4)):
        line(ax, Y([(x, y), (x + 22, y + a * .4)]), '#9a7b55', 3.2, z=10)
    for x in (770,):
        rect(ax, x, 448 + dy, 8, 42, GREY, z=9)
        rect(ax, x - 26, 442 + dy, 60, 7, GREY, z=9)
    poly(ax, Y([(848, 498), (1095, 499), (1092, 510), (850, 506)]), WATER, z=6)
    line(ax, Y([(832, 470), (848, 496), (1096, 499)]), BLUE, 1.6, z=8)
    arrow(ax, Y([(812, 444), (842, 462), (862, 488)]), BLUE, 1.8, size=11)
    house(ax, 884, 510 + dy, 1, 0.35)
    for x in (938, 986, 1038):
        house(ax, x, 510 + dy)
    for x, y, a in ((902, 496, 3), (915, 494, -4)):
        line(ax, Y([(x, y), (x + 14, y + a)]), '#b9655a', 3.0, z=10)
    # sewer
    line(ax, Y([(900, 548), (1128, 548)]), GREY, 6.0, z=7)
    for x in (962, 1012, 1066):
        line(ax, Y([(x, 511), (x, 547)]), GREY, 3.0, z=7)
    # sea, tsunami, ship, uplift
    sea = 496
    xs = np.linspace(1118, 1460, 343)
    ys = sea + 2.5 * np.sin(2 * np.pi * (xs - 1118) / 38) - 46 * np.exp(-((xs - 1332) / 34.0) ** 2)
    bed = [p for p in top if p[0] >= 1118]
    poly(ax, Y(list(zip(xs, ys)) + bed[::-1]), WATER, z=5)
    line(ax, Y(list(zip(xs, ys))), BLUE, 1.7, z=8)
    arrow(ax, Y([(1318, 436), (1262, 436)]), BLUE, 1.8, size=12)
    poly(ax, Y([(1392, 492), (1440, 492), (1432, 506), (1400, 506)]), '#7d6b8d', INK, .7, z=10)
    rect(ax, 1408, 480 + dy, 16, 12, WHITE, INK, .7, z=10)
    arrow(ax, Y([(1408, 640), (1408, 612)]), ORANGE, 2.2, size=12)
    arrow(ax, Y([(1436, 640), (1436, 614)]), ORANGE, 2.2, size=12)


def X(x):
    return XL + (x - 40) * KX


def build(lang):
    t = T[lang]
    dy = -92 if PAPER else 0
    Ht = 1250 + dy
    fig, ax = canvas(Ht, W)
    title(ax, t['title'], t['sub'])
    hl = 530 * KX
    la = fig.add_axes([XL / W, 1 - (124 + dy + hl) / Ht, (XR - XL) / W, hl / Ht])
    la.set(xlim=(40, 1460), ylim=(650, 120))
    la.axis('off'); la.px_scale = 1 / KX
    landscape(la, 0)
    edges = [X(x) for x in (40, 300, 540, 760, 1110, 1290, 1460)]
    yz = 124 + hl + 26 + dy
    for a, b, s in zip(edges, edges[1:], t['zones']):
        text(ax, (a + b) / 2, yz, s, 10.5, ha='center', va='center', weight='bold')
    for x in edges[1:-1]:
        line(ax, [(x, 122 + dy), (x, yz + 20 + 7 * 46)], RULE, 1.0, ls=(0, (4, 4)), z=1)
    text(ax, 48, 132 + dy, '(a)', 10, weight='bold')
    # (b)
    y0, rh = yz + 22, 46
    text(ax, 48, yz - 10, '(b)', 10, weight='bold')
    for r, (name, col, segs) in enumerate(t['rows']):
        y = y0 + r * rh
        text(ax, XL - 10, y + rh / 2 - 1, name, 8.8, color=INK if col == MUTED else col, ha='right', va='center', weight='bold')
        for a, b, s in segs:
            a, b = X(a), X(b)
            box(ax, a + 3, y + 3, b - a - 6, rh - 8, TINT[col], 'none', r=6, z=3)
            size = 8.6
            while width(ax, s, size) > b - a - 20 and size > 6.8:
                size -= 0.2
            text(ax, (a + b) / 2, y + rh / 2 - 1, s, size, ha='center', va='center')
    # (c)
    yc = y0 + 7 * rh + 24
    line(ax, [(48, yc - 12), (XR, yc - 12)], RULE, 1.0)
    text(ax, 48, yc + 12, '(c)', 10, weight='bold')
    rows_y = [yc + 22, yc + 76, yc + 76, yc + 130]
    for (name, sgn, chips, x), y in zip(t['chains'], rows_y):
        seq = chips
        for k, (c, s) in enumerate(seq):
            if sgn > 0:
                x2 = chip(ax, x, y, s, c, h=36)
                if k < len(seq) - 1:
                    arrow(ax, [(x2 + 4, y), (x2 + 28, y)], MUTED, 1.5, size=10)
                x = x2 + 32
            else:
                chip(ax, x, y, s, c, h=36, anchor='r')
                x1 = x - width(ax, s, 8.8) - 24
                if k < len(seq) - 1:
                    arrow(ax, [(x1 - 4, y), (x1 - 28, y)], MUTED, 1.5, size=10)
                x = x1 - 32
        if sgn > 0:
            text(ax, x - 8, y, name, 8.4, color=MUTED, va='center')
        else:
            text(ax, x + 8, y, name, 8.4, color=MUTED, va='center', ha='right')
    # key
    yk = yc + 190
    x = XL
    for c, s in t['kinds']:
        box(ax, x, yk - 11, 34, 22, TINT[c], c, lw=1.0, r=5, z=3)
        text(ax, x + 46, yk, s, 9, va='center')
        x += 46 + width(ax, s, 9) + 40
    return fig


def draw(lang):
    return render(build, 'overview_scope', lang)
