"""debrisflow_*: figures for docs/users_guide/debris_flow.md (ja/en), the primer on slope failures and debris flows.

Seven figures, no ENCflow output: (1) the three kinds of sediment disaster and how many occurred in Japan in ten years,
(2) failing, flowing and stopping along one valley, with the slopes used as a guide for each reach, (3) why rain makes a slope
fail, (4) three ways a debris flow starts and the water it needs, (5) the concentration a slope can carry and the speed of
the front, (6) where a debris flow stops, (7) the chain of calculations in ENCflow.
The curves are the formulas quoted in the page: the factor of safety of an infinite slope, the equilibrium concentration of a
stony debris flow (Takahashi; on gentle slopes the smaller value for grains gathered near the bed) and the front speed of the
Japanese design guideline (NILIM Technical Note 904).

Regenerate only this page with make_guide_figs.py debris_flow.
`python3 fig_debris_flow.py` prints the estimates quoted in the page.
"""
import math
import numpy as np
from _primer import (W, G, GRID, WHITE, PANEL, VIOLET, SOIL, SOIL_EDGE, ROCK, DEPOSIT, MUD, BLUE, ORANGE, INK, MUTED, RULE, WATER,
                     S_REL, canvas, plot_axes, text, line, arrow, kblock, title, quiet, poly, rect, grain, badge, dim, ripple, draw_all)
from fig_river_banks import Clipped

MIX = '#cdc7ea'                 # sediment and water as one mixture (fill)
FIELD = '#eef0e6'               # flat land seen from above
RHO_S, RHO_M = 2600., 1200.     # guideline values

T = {
    'ja': {
        # 1 types
        't_title': '土砂災害の 3 つの型',
        't_sub': '上の図は模式図。下の棒は、2016〜2025 年に日本で起きた件数(国土交通省の集計。合計 15,029 件)。',
        't_rows': [('がけ崩れ', '急な斜面の土が、急に崩れ落ちる。\n被害は、がけのすぐ下'),
                   ('地すべり', '広い範囲の地面が、深い所の面に沿って、\nゆっくり動く'),
                   ('土石流', '土と水が混ざった流れが、谷を一気に下る。\n被害は、崩れた所から離れた、谷の出口')],
        't_n': ['10,907 件(73 %)', '995 件(7 %)', '3,127 件(21 %)'], 't_surf': 'すべり面',
        # 2 zones
        'z_title': '土石流は、崩れて、流れて、止まる',
        'z_sub': '上は谷に沿った縦断の模式図(傾きは実際の角度)。下の帯は、砂防の計画で使う目安(国総研資料 904 号)。',
        'z_steps': [('崩れる', '雨水がしみ込んで、\n土を支える力が減る'), ('流れる', '土と水が一体になって下り、\n谷底の土を削って太る'),
                    ('止まる', '緩く、広くなった所で、\n土砂を落として止まる')],
        'z_ang': ['斜面 35°', '谷 15°', '扇状地 5°', '平地 1°'], 'z_x': '谷底の勾配(度)',
        'z_bands': ['崩れ、動き出す所(発生区間)', '流れ下る所(流下区間)', 'たまる所(堆積区間)', 'ふつうの川の流れで運ぶ所(掃流区間)'],
        # 3 slope
        's_title': '土の中に水がたまると、土を支える力が減る',
        's_sub': '厚さ 1 m の土の層。土の重さ 18 kN/m³、内部摩擦角 35°、粘着力 3 kPa。(b) は、式で計算した値。',
        's_a': '(a) 斜面の土に働く力', 's_dry': '水がないとき', 's_wet': '下から 0.65 m まで水がたまったとき',
        's_drive': '滑らせる力', 's_hold': '支える力(摩擦と粘着力)', 's_lift': '水が、粒を持ち上げる',
        's_fs': ['安全率 1.35', '安全率 1.00'],
        's_b': '(b) 水のたまり方と安全率', 's_bx': '土の層のうち、水で満ちた割合(%)', 's_by': '安全率', 's_fail': '崩れる',
        's_c': '(c) 谷の形をした所に、水が集まる', 's_cn': '上から見た斜面(実線は等高線、矢印は土の中の水の動き)',
        's_hol': '先に崩れる',
        # 4 start
        'm_title': '土石流の始まり方と、必要な水',
        'm_sub': '(a) は模式図。(b) は、土の粒 0.6 m³ が、濃度の違う流れになるときの体積。',
        'm_a': '(a) 3 つの始まり方',
        'm_types': [('崩れた土が、そのまま流れる', '崩れる間に土の骨組みが壊れ、\n間隙の水が粒を支える'), ('谷底の土砂が、出水で動き出す', '急な谷に水が集まり、\n底の土砂を層ごと動かす'),
                    ('せき止めた土砂が、切れる', '谷をふさいだ土砂を水が越え、\n一気に削って流れる')],
        'm_b': '(b) 水で増える体積', 'm_rows': ['崩れる前の土', '濃度 0.45 の土石流', '濃度 0.30 の土石流'],
        'm_s': '土の粒 0.6', 'm_p': 'すき間の水 0.4', 'm_add': '加わった水', 'm_u': 'm³',
        # 5 concentration and speed
        'c_title': '谷の勾配が、支えられる濃度と、流れの速さを決める',
        'c_sub': '(a) は平衡濃度の式(内部摩擦角 35°。破線は、石の多い流れの式を、緩い所まで延ばしたもの)。(b) は、砂防の計画で使う速さの式(先頭の抵抗係数 0.10)。',
        'c_a': '(a) 支えられる濃度', 'c_b': '(b) 先頭の速さ', 'c_x': '谷底の勾配(度)', 'c_y': '濃度(土の粒の体積の割合)', 'c_v': '速さ (m/s)',
        'c_dep': 'これより濃い流れは、\n土砂を落とす', 'c_ero': 'これより薄い流れは、\n底を削って濃くなる', 'c_cap': '上限(積もった土の 0.9 倍)',
        'c_h': ['深さ 1 m', '2 m', '3 m'],
        # 6 stopping
        'p_title': '勾配が緩み、谷が開けた所で止まる',
        'p_sub': '模式図。(a) は縦断、(b) は上から見た図。',
        'p_a': '(a) 縦断', 'p_b': '(b) 上から見た図',
        'p_1': '勾配が緩むと、支えられる濃度が下がり、\n余った土砂が底にたまる', 'p_2': '広がると、薄く、遅くなる',
        'p_3': '水と細かい泥は、さらに先まで流れる', 'p_4': '後から来た流れは、たまった土砂をよけて、向きを変える',
        'p_front': '大きな石が集まる先頭', 'p_out': '谷の出口', 'p_dep': '土砂がたまる所',
        # 7 step
        'e_title': 'ENCflow の計算のつながり: 雨から、土砂が止まるまで',
        'e_sub': '模式図。上の段は斜面、下の段は谷。すべてを使う必要はなく、途中から始めることも、途中で止めることもできる。',
        'e_steps': [('雨がしみ込む', '浸透の速さまで、\n雨を土に入れる'), ('地下の水がたまる', '岩の上にたまり、\n低い所へ集まる'),
                    ('崩れるかを調べる', 'セルごとに、安全率を\n求める'), ('土が流れに変わる', '1 を下回った所の土を、\n水と混ぜる'),
                    ('一体で流れる', '土と水を、同じ速さで\n動かす。抵抗の式を選ぶ'), ('底を削る・ためる', '濃度と勾配から、\n出入りの量を求める'), ('止まる', '遅くなった土砂を、\n地面に戻す')],
        'e_flags': ['fn_precip、fn_gwflow', 'f_gwlateral = 1', 'f_slide = 2(判定だけ)', 'f_slide = 1、fn_dbinit', 'f_dbres', 'f_dbed', 'f_dbstop'],
        'e_fs': '安全率 < 1', 'e_use': '使い方の例',
        'e_uses': [('崩れやすい斜面を探す', '1 → 2 → 3'), ('崩れた土砂の行き先を見る', '4 → 5 → 6 → 7'), ('雨から通して計算する', '1 → … → 7')],
    },
    'en': {
        't_title': 'Three kinds of sediment disaster',
        't_sub': 'Sketches above. Bars below: number in Japan, 2016-2025 (Ministry of Land, Infrastructure, Transport and Tourism; 15,029 in all).',
        't_rows': [('Shallow slope failure', 'Soil on a steep slope suddenly gives way.\nThe damage is right below it'),
                   ('Landslide', 'A wide area moves slowly along a surface\ndeep in the ground'),
                   ('Debris flow', 'Soil and water rush down a valley together.\nThe damage is far away, at its mouth')],
        't_n': ['10,907 (73 %)', '995 (7 %)', '3,127 (21 %)'], 't_surf': 'slip surface',
        'z_title': 'A debris flow fails, flows and stops',
        'z_sub': 'Top: sketch along a valley (true angles). Bottom: ranges used as a guide in Japanese erosion-control planning (NILIM Technical Note 904).',
        'z_steps': [('Fails', 'Rain soaks in and weakens\nthe grip of the soil'), ('Flows', 'Soil and water run as one\nand grow by scouring the bed'),
                    ('Stops', 'Where it is gentle and wide,\nthe sediment settles')],
        'z_ang': ['hillslope 35°', 'valley 15°', 'fan 5°', 'plain 1°'], 'z_x': 'Slope of the valley floor (degrees)',
        'z_bands': ['Failure and first movement', 'Running down', 'Deposition', 'Ordinary transport by the river'],
        's_title': 'Water in the soil weakens the grip that holds a slope',
        's_sub': 'A soil layer 1 m thick: weight 18 kN/m³, friction angle 35°, cohesion 3 kPa. (b) is computed from the formula.',
        's_a': '(a) Forces on the soil', 's_dry': 'No water', 's_wet': 'Water up to 0.65 m above the rock',
        's_drive': 'driving force', 's_hold': 'friction and cohesion', 's_lift': 'water lifts the grains',
        's_fs': ['factor of safety 1.35', 'factor of safety 1.00'],
        's_b': '(b) Water in the soil and factor of safety', 's_bx': 'Share of the soil layer filled with water (%)', 's_by': 'Factor of safety', 's_fail': 'fails',
        's_c': '(c) Water gathers in hollows', 's_cn': 'Slope from above (lines: contours, arrows: water moving in the soil)',
        's_hol': 'fails first',
        'm_title': 'How a debris flow starts, and the water it needs',
        'm_sub': '(a) is a sketch. (b) shows the volume when 0.6 m³ of grains becomes flows of different concentration.',
        'm_a': '(a) Three ways to start',
        'm_types': [('Failed soil keeps flowing', 'The soil skeleton breaks and\nthe pore water carries the grains'), ('Flood moves the valley bed', 'Water gathers in a steep valley and\nmoves the bed as a layer'),
                    ('A blockage gives way', 'Water overtops the soil that blocks\nthe valley and cuts through it')],
        'm_b': '(b) Volume added by water', 'm_rows': ['Soil before failure', 'Debris flow, 0.45', 'Debris flow, 0.30'],
        'm_s': 'grains 0.6', 'm_p': 'pore water 0.4', 'm_add': 'added water', 'm_u': 'm³',
        'c_title': 'The slope sets the concentration it can carry and the speed',
        'c_sub': '(a) Equilibrium formula, friction angle 35° (dashed: the stony-flow form on gentle slopes). (b) Speed formula used in planning (resistance 0.10).',
        'c_a': '(a) Concentration it can carry', 'c_b': '(b) Speed of the front', 'c_x': 'Slope of the valley floor (degrees)', 'c_y': 'Concentration (share of grains by volume)', 'c_v': 'Speed (m/s)',
        'c_dep': 'thicker than this:\nit drops sediment', 'c_ero': 'thinner than this:\nit scours the bed', 'c_cap': 'upper limit (0.9 of the deposit)',
        'c_h': ['1 m deep', '2 m', '3 m'],
        'p_title': 'It stops where the slope eases and the valley opens',
        'p_sub': 'Sketches. (a) Long section, (b) from above.',
        'p_a': '(a) Long section', 'p_b': '(b) From above',
        'p_1': 'On a gentler slope the flow carries less,\nand the rest settles on the bed', 'p_2': 'Spreading makes it thin and slow',
        'p_3': 'Water and fine mud run farther', 'p_4': 'Later surges turn aside around the deposit',
        'p_front': 'front rich in boulders', 'p_out': 'valley mouth', 'p_dep': 'deposit',
        'e_title': 'The chain of calculations in ENCflow, from rain to rest',
        'e_sub': 'Sketches. Upper row: hillslope; lower row: valley. You can start or stop anywhere along the chain.',
        'e_steps': [('Rain soaks in', 'up to the rate the soil\ncan take in'), ('Groundwater builds up', 'on the rock, and gathers\nin low places'),
                    ('Check for failure', 'factor of safety in\nevery cell'), ('Soil joins the flow', 'where it falls below 1,\nsoil mixes with water'),
                    ('Moves as one', 'soil and water at one speed;\nchoose the resistance'), ('Scours and settles', 'from the concentration\nand the slope'), ('Stops', 'slow sediment goes back\nto the ground')],
        'e_flags': ['fn_precip, fn_gwflow', 'f_gwlateral = 1', 'f_slide = 2 (check only)', 'f_slide = 1, fn_dbinit', 'f_dbres', 'f_dbed', 'f_dbstop'],
        'e_fs': 'factor < 1', 'e_use': 'Ways to use it',
        'e_uses': [('Find slopes prone to failure', '1 → 2 → 3'), ('See where failed soil goes', '4 → 5 → 6 → 7'), ('Compute from the rain', '1 → … → 7')],
    },
}


# ---------------------------------------------------------------- formulas
def factor_of_safety(slope, wet, c=3000., phi=35., gamma=18000., depth=1.0):
    """Infinite slope: the lower share `wet` of a soil layer `depth` (m) thick is filled with water."""
    a = math.radians(slope)
    normal = (gamma * depth - 1000 * G * wet * depth) * math.cos(a) ** 2
    return (c + normal * math.tan(math.radians(phi))) / (gamma * depth * math.sin(a) * math.cos(a))


def c_equilibrium(slope, phi=35., cap=0.54, s=S_REL):
    """Concentration of a stony debris flow in equilibrium with the slope (Takahashi)."""
    t, p = np.tan(np.radians(slope)), math.tan(math.radians(phi))
    return np.minimum(t / (s * (p - t)), cap)


def c_gentle(slope):
    """The same, with 6.7 c^2 where that is smaller: on gentle slopes the grains gather near the bed (Takahashi and others, 1991)."""
    c = c_equilibrium(slope)
    return np.minimum(c, 6.7 * c ** 2)


def front_speed(slope, depth, kn=0.10):
    return depth ** (2 / 3) * np.sqrt(np.sin(np.radians(slope))) / kn


# ---------------------------------------------------------------- parts
def house(ax, x, y, s=1.0, tilt=0.0, z=9):
    """House standing on (x, y)."""
    a = math.radians(tilt)
    r = lambda u, v: (x + s * (u * math.cos(a) - v * math.sin(a)), y - s * (u * math.sin(a) + v * math.cos(a)))
    poly(ax, [r(-13, 0), r(13, 0), r(13, 17), r(-13, 17)], WHITE, INK, 1.2, z=z)
    poly(ax, [r(-17, 17), r(17, 17), r(0, 32)], MUTED, INK, 1.2, z=z)


def along(pts, n=200):
    """Resample a polyline to n points of equal spacing."""
    p = np.asarray(pts, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    q = np.linspace(0, d[-1], n)
    return np.column_stack([np.interp(q, d, p[:, 0]), np.interp(q, d, p[:, 1])])


def flow_body(ax, bed, i0, i1, thick, face=MIX, edge=VIOLET, boulders=True, z=6):
    """Debris flow lying on bed[i0:i1] (moving to larger i) with a blunt, thicker front."""
    p = np.asarray(bed[i0:i1], float)
    q = np.linspace(0, 1, len(p))
    h = thick * (0.55 + 0.45 * q ** 2) * np.minimum(1, np.minimum(q / 0.25, 1) ** 0.6) * np.sqrt(np.clip((1 - q) / 0.045, 0, 1))
    t = np.gradient(p, axis=0)
    n = np.column_stack([t[:, 1], -t[:, 0]]) / np.hypot(*t.T)[:, None]
    top = p + n * h[:, None]
    poly(ax, np.vstack([p, top[::-1]]), face, 'none', z=z)
    line(ax, top, edge, 1.8, z=z + 1)
    if boulders:
        for a, b, r in ((0.955, 0.30, 0.20), (0.90, 0.24, 0.17), (0.925, 0.66, 0.17), (0.86, 0.62, 0.15), (0.81, 0.22, 0.13), (0.77, 0.6, 0.11)):
            k = int(a * (len(p) - 1))
            grain(ax, *(p[k] + n[k] * h[k] * b), thick * r, face='#b9b0a2', edge=INK, z=z + 2)
    return p, n, h


# ---------------------------------------------------------------- 1. three kinds
def build_types(lang):
    t = T[lang]
    fig, ax = canvas(612, W)
    title(ax, t['t_title'], t['t_sub'])
    w, h, gap, y = 452, 250, 24, 128
    for k in range(3):
        x = 48 + k * (w + gap)
        X = lambda v: x + v
        with Clipped(ax, x, y, w, h):
            rect(ax, x, y, w, h, WHITE, z=0)
            if k == 0:
                g0 = [(0, 34), (108, 40), (256, 204), (452, 210)]
                poly(ax, [(X(a), y + b) for a, b in g0] + [(X(452), y + h), (X(0), y + h)], ROCK, z=2)
                soil = [(0, 22), (112, 26), (262, 194), (300, 200), (300, 206), (256, 204), (108, 40), (0, 34)]
                poly(ax, [(X(a), y + b) for a, b in soil], SOIL, z=3)
                line(ax, [(X(300), y + 205.5), (X(452), y + 210)], SOIL_EDGE, 1.4, z=5)
                line(ax, [(X(a), y + b) for a, b in ((0, 22), (112, 26), (262, 194), (300, 205.5))], SOIL_EDGE, 1.2, ls=(0, (4, 3)), z=5)
                poly(ax, [(X(a), y + b) for a, b in ((146, 82), (166, 80), (236, 158), (242, 190), (222, 168))], DEPOSIT, SOIL_EDGE, 1.3, z=6)
                poly(ax, [(X(a), y + b) for a, b in ((236, 184), (262, 176), (300, 188), (338, 206), (256, 204))], DEPOSIT, SOIL_EDGE, 1.3, z=6)
                arrow(ax, [(X(196), y + 76), (X(262), y + 150)], ORANGE, 2.8, size=17, z=10)
                house(ax, X(352), y + 207, 1.15, tilt=-8)
                house(ax, X(408), y + 208, 1.15)
            if k == 1:
                g0 = [(0, 52), (120, 72), (340, 164), (452, 188)]
                poly(ax, [(X(a), y + b) for a, b in g0] + [(X(452), y + h), (X(0), y + h)], ROCK, z=2)
                q = np.linspace(0, 1, 60)
                slip = [(82 + 262 * a, 66 + 100 * a + 76 * math.sin(math.pi * a) ** 1.0) for a in q]
                block = [(82, 66)] + slip + [(344, 166), (398, 174), (356, 150), (222, 104), (112, 84), (96, 82)]
                poly(ax, [(X(a), y + b) for a, b in block], SOIL, SOIL_EDGE, 1.3, z=4)
                line(ax, [(X(a), y + b) for a, b in slip], INK, 1.8, ls=(0, (5, 3)), z=6)
                line(ax, [(X(a), y + b) for a, b in g0], SOIL_EDGE, 1.2, ls=(0, (4, 3)), z=5)
                house(ax, X(196), y + 98, 1.0, tilt=-24)
                house(ax, X(292), y + 128, 1.0, tilt=-20)
                arrow(ax, [(X(178), y + 138), (X(252), y + 166)], ORANGE, 2.8, size=17, z=10)
                text(ax, X(228), y + 214, t['t_surf'], 9.2, ha='center', va='center')
                line(ax, [(X(220), y + 204), (X(212), y + 186)], MUTED, 1.0, z=8)
            if k == 2:
                bed = along([(0, 42), (120, 92), (290, 148), (380, 172), (452, 184)], 300)
                P = np.column_stack([x + bed[:, 0], y + bed[:, 1]])
                poly(ax, list(P) + [(X(452), y + h), (X(0), y + h)], ROCK, z=2)
                line(ax, P, SOIL_EDGE, 1.4, z=4)
                flow_body(ax, P, 34, 224, 42)
                arrow(ax, [(X(176), y + 58), (X(262), y + 88)], VIOLET, 2.8, size=17, z=10)
                house(ax, X(386), y + 174, 1.0)
                house(ax, X(428), y + 181, 1.0)
        rect(ax, x, y, w, h, 'none', GRID, 1.1, z=12)
        head, note = t['t_rows'][k]
        text(ax, x, y + h + 18, head, 11.5, weight='bold')
        text(ax, x, y + h + 54, note, 9.3)
        yb = y + h + 130
        n = (10907, 995, 3127)[k]
        rect(ax, x, yb, w * n / 10907., 22, (ORANGE, ORANGE, VIOLET)[k], z=3)
        text(ax, x, yb + 32, t['t_n'][k], 9.6)
    return fig


# ---------------------------------------------------------------- 2. zones along a valley
def build_zones(lang):
    t = T[lang]
    fig, ax = canvas(904, W)
    title(ax, t['z_title'], t['z_sub'])
    x0, y0, w, h = 48, 122, 1404, 444
    # true angles; lengths in pixels along x
    seg = ((35, 236), (15, 470), (5, 420), (1, 278))
    pts = [(x0, y0 + 46)]
    for a, d in seg:
        pts.append((pts[-1][0] + d, pts[-1][1] + d * math.tan(math.radians(a))))
    pts = np.array(pts)
    with Clipped(ax, x0, y0, w, h):
        rect(ax, x0, y0, w, h, WHITE, z=0)
        bed = along(pts, 1400)
        poly(ax, list(bed) + [(x0 + w, y0 + h), (x0, y0 + h)], ROCK, z=2)
        # soil layer with a scar
        s = bed[:250]
        a = math.radians(35)
        nn = np.array([math.sin(a), -math.cos(a)]) * 17
        q = np.arange(250)
        for i0, i1 in ((0, 70), (176, 230)):
            poly(ax, np.vstack([s[i0:i1], (s[i0:i1] + nn)[::-1]]), SOIL, SOIL_EDGE, 1.1, z=3)
        line(ax, (s + nn)[70:176], SOIL_EDGE, 1.1, ls=(0, (4, 3)), z=4)
        poly(ax, np.vstack([s[104:196], (s + 1.05 * nn)[104:196][::-1]]), DEPOSIT, SOIL_EDGE, 1.3, z=5)
        arrow(ax, [tuple((s + 3.0 * nn)[96]), tuple((s + 3.0 * nn)[180])], ORANGE, 2.8, size=17, z=10)
        flow_body(ax, bed, 380, 640, 40)
        mid = (bed[600] + np.array([10, -66]), bed[690] + np.array([10, -66]))
        arrow(ax, [tuple(mid[0]), tuple(mid[1])], VIOLET, 2.8, size=17, z=10)
        # deposit on the fan
        i0, i1 = 742, 1040
        p = bed[i0:i1]
        r = np.linspace(0, 1, len(p))
        th = 30 * np.sin(np.pi * r ** 0.8) ** 0.8
        poly(ax, np.vstack([p, np.column_stack([p[:, 0], p[:, 1] - th])[::-1]]), DEPOSIT, SOIL_EDGE, 1.3, z=5)
        for k in (0.35, 0.5, 0.62, 0.75):
            j = int(k * (len(p) - 1))
            grain(ax, p[j, 0], p[j, 1] - th[j] * 0.52, 7, face='#b9b0a2', edge=INK, z=7)
        for i in (1085, 1135, 1235):
            house(ax, bed[i, 0], bed[i, 1], 0.95)
        line(ax, bed, SOIL_EDGE, 1.4, z=4)
        for (i, lab, dx, dy) in ((120, t['z_ang'][0], -44, 54), (470, t['z_ang'][1], 0, 46), (900, t['z_ang'][2], 0, 40), (1290, t['z_ang'][3], 0, 34)):
            text(ax, max(bed[i, 0] + dx, x0 + 60), bed[i, 1] + dy, lab, 9.6, ha='center', va='center', color=INK)
        for q0 in pts[1:4]:
            line(ax, [(q0[0], q0[1] + 6), (q0[0], y0 + h)], WHITE, 1.4, z=3)
    rect(ax, x0, y0, w, h, 'none', GRID, 1.1, z=12)
    for k, (bx, by) in enumerate(((330, y0 + 22), (742, y0 + 108), (1092, y0 + 170))):
        badge(ax, bx + 15, by + 15, str(k + 1), INK)
        text(ax, bx + 42, by + 1, t['z_steps'][k][0], 11.5, weight='bold')
        text(ax, bx + 42, by + 36, t['z_steps'][k][1], 9.3)
    # slope ranges
    px, pw, top = 560, 880, 606
    X = lambda d: px + pw * d / 35.
    rows = ((15, 35, ORANGE), (10, 20, VIOLET), (2, 15, DEPOSIT), (0, 2, BLUE))
    for k, (a, b, c) in enumerate(rows):
        yy = top + k * 50
        text(ax, px - 26, yy + 14, t['z_bands'][k], 9.6, ha='right', va='center')
        rect(ax, X(a), yy, X(b) - X(a), 28, c, z=4)
        if k == 0:
            arrow(ax, [(X(34), yy + 14), (X(36.2), yy + 14)], ORANGE, 2.8, size=16, z=5)
    for d in (0, 2, 10, 15, 20, 30):
        line(ax, [(X(d), top - 8), (X(d), top + 4 * 50)], RULE, 1.0, z=1)
        text(ax, X(d), top + 4 * 50 + 16, '%d' % d, 9.2, ha='center', va='center', color=MUTED)
    text(ax, X(17.5), top + 4 * 50 + 48, t['z_x'], 9.6, ha='center', va='center')
    return fig


# ---------------------------------------------------------------- 3. why rain makes a slope fail
def build_slope(lang):
    t = T[lang]
    fig, ax = canvas(1020, W)
    title(ax, t['s_title'], t['s_sub'])
    text(ax, 48, 126, t['s_a'], 10.5, weight='bold')
    w, h, y = 690, 330, 164
    a = math.radians(35)
    for k in range(2):
        x = 48 + k * (w + 24)
        with Clipped(ax, x, y, w, h):
            rect(ax, x, y, w, h, WHITE, z=0)
            # bed line through (x+40, y+58) at 35 degrees
            b0 = np.array([x - 60, y + 96 - 110 * math.tan(a) + 20])
            e, n = np.array([math.cos(a), math.sin(a)]), np.array([math.sin(a), -math.cos(a)])
            L, D = 1000, 84
            p0, p1 = b0, b0 + e * L
            poly(ax, [p0, p1, (p1[0], y + h + 400), (p0[0], y + h + 400)], ROCK, z=2)
            poly(ax, [p0, p1, p1 + n * D, p0 + n * D], SOIL, z=3)
            if k == 1:
                poly(ax, [p0, p1, p1 + n * D * .65, p0 + n * D * .65], WATER, z=4)
                line(ax, [p0 + n * D * .65, p1 + n * D * .65], BLUE, 1.7, z=6)
            line(ax, [p0, p1], SOIL_EDGE, 1.6, z=6)
            line(ax, [p0 + n * D, p1 + n * D], SOIL_EDGE, 1.6, z=6)
            # one block of soil, its driving force and its resistance
            c0, c1 = b0 + e * 232, b0 + e * 372
            for c in (c0, c1):
                line(ax, [c, c + n * D], INK, 1.5, z=8)
            line(ax, [c0, c1], INK, 1.5, z=8)
            line(ax, [c0 + n * D, c1 + n * D], INK, 1.5, z=8)
            cm = (c0 + c1) / 2
            f = 150.
            arrow(ax, [tuple(cm + n * D * 1.24 - e * f / 2), tuple(cm + n * D * 1.24 + e * f / 2)], ORANGE, 3.2, size=19, z=12)
            g = f * (1.35, 1.0)[k]
            arrow(ax, [tuple(cm - n * 20 + e * g / 2), tuple(cm - n * 20 - e * g / 2)], INK, 3.2, size=19, z=12)
            if k == 1:
                for q in (0.25, 0.5, 0.75):
                    b = c0 + (c1 - c0) * q
                    arrow(ax, [tuple(b + n * 3), tuple(b + n * D * .56)], BLUE, 2.0, size=13, z=11)
        rect(ax, x, y, w, h, 'none', GRID, 1.1, z=13)
        text(ax, x + w - 16, y + 18, (t['s_dry'], t['s_wet'])[k], 10.2, weight='bold', ha='right')
        text(ax, x + w - 16, y + 50, t['s_fs'][k], 10.2, ha='right')
        text(ax, x + 304, y + 104, t['s_drive'], 9.4, va='center')
        text(ax, x + 20, y + 292, t['s_hold'], 9.4, va='center')
        if k == 1:
            text(ax, x + 392, y + 172, t['s_lift'], 9.4, va='center')
            line(ax, [(x + 386, y + 174), (x + 262, y + 188)], MUTED, 1.0, z=13)
    # (b) curves
    y1 = 528
    text(ax, 48, y1, t['s_b'], 10.5, weight='bold')
    pa = plot_axes(fig, 126, y1 + 44, 560, 340)
    m = np.linspace(0, 1, 60)
    for sl in (25, 30, 35, 40):
        v = [factor_of_safety(sl, q) for q in m]
        on = sl == 35
        pa.plot(100 * m, v, color=ORANGE if on else MUTED, lw=2.6 if on else 1.6, zorder=6 if on else 5)
        pa.text(102, v[-1] + {35: .02, 40: -.03}.get(sl, 0), '%d°' % sl, fontsize=9.6 if on else 9, weight='bold' if on else 'normal', color=INK, va='center')
    pa.axhspan(0.5, 1.0, color='#fbe9e1', lw=0, zorder=1)
    pa.axhline(1.0, color=INK, lw=1.2, zorder=4)
    pa.text(3, 0.60, t['s_fail'], fontsize=10, weight='bold', color=INK, va='center')
    pa.plot([65.1], [1.0], 'o', ms=9, mfc=ORANGE, mec=WHITE, mew=1.4, zorder=9)
    pa.set(xlim=(0, 100), ylim=(0.5, 2.0), xlabel=t['s_bx'], ylabel=t['s_by'])
    pa.set_yticks([0.5, 1.0, 1.5, 2.0])
    pa.xaxis.label.set_size(9.5); pa.yaxis.label.set_size(9.5)
    quiet(pa)
    # (c) hollow from above
    text(ax, 800, y1, t['s_c'], 10.5, weight='bold')
    cx, cy, cw, ch = 800, y1 + 44, 652, 340
    with Clipped(ax, cx, cy, cw, ch):
        rect(ax, cx, cy, cw, ch, FIELD, z=0)
        xx = np.linspace(0, 1, 200)
        dent = lambda u: 74 * np.exp(-0.5 * ((u - .5) / .115) ** 2)
        for k in range(-2, 9):
            yy = cy + 22 + 46 * k
            line(ax, np.column_stack([cx + cw * xx, yy - dent(xx) * min(1, max(0, (k + 2) / 5.))]), SOIL_EDGE, 1.1, z=3)
        poly(ax, [(cx + cw * (.5 + .085 * math.cos(q)), cy + 214 + 88 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 60)], '#f6c3ab', ORANGE, 1.6, z=2)
        for u, v0, du in ((.16, 40, .0), (.84, 40, .0)):
            arrow(ax, [(cx + cw * u, cy + v0), (cx + cw * u, cy + v0 + 78)], BLUE, 1.8, size=13, z=8)
            arrow(ax, [(cx + cw * u, cy + v0 + 180), (cx + cw * u, cy + v0 + 258)], BLUE, 1.8, size=13, z=8)
        for s in (-1, 1):
            for v0 in (54, 138, 222):
                arrow(ax, [(cx + cw * (.5 + s * .235), cy + v0), (cx + cw * (.5 + s * .115), cy + v0 + 52)], BLUE, 2.2, size=15, z=8)
        arrow(ax, [(cx + cw * .5, cy + 28), (cx + cw * .5, cy + 104)], BLUE, 2.4, size=16, z=8)
        text(ax, cx + cw * .5, cy + 216, t['s_hol'], 9.8, weight='bold', ha='center', va='center')
    rect(ax, cx, cy, cw, ch, 'none', GRID, 1.1, z=13)
    text(ax, cx, cy + ch + 14, t['s_cn'], 9.2, color=MUTED)
    return fig


# ---------------------------------------------------------------- 4. how it starts
def build_start(lang):
    t = T[lang]
    fig, ax = canvas(836, W)
    title(ax, t['m_title'], t['m_sub'])
    text(ax, 48, 126, t['m_a'], 10.5, weight='bold')
    w, h, gap, y = 452, 214, 24, 164
    for k in range(3):
        x = 48 + k * (w + gap)
        P = lambda pts: [(x + a, y + b) for a, b in pts]
        with Clipped(ax, x, y, w, h):
            rect(ax, x, y, w, h, WHITE, z=0)
            if k == 0:
                bed = [(0, 20), (190, 134), (452, 190)]
                poly(ax, P(bed) + P([(452, h), (0, h)]), ROCK, z=2)
                poly(ax, P([(0, 20), (44, 46.4), (58, 24), (8, -6), (0, -6)]), SOIL, SOIL_EDGE, 1.1, z=3)
                line(ax, P([(58, 24), (196, 108)]), SOIL_EDGE, 1.1, ls=(0, (4, 3)), z=4)
                poly(ax, P([(76, 65.6), (90, 44), (148, 78), (162, 90), (160, 116)]), DEPOSIT, SOIL_EDGE, 1.3, z=6)
                arrow(ax, P([(116, 30), (186, 74)]), ORANGE, 2.8, size=17, z=10)
                line(ax, P(bed), SOIL_EDGE, 1.4, z=5)
                b = along(P(bed), 300)
                flow_body(ax, b, 128, 244, 36)
                arrow(ax, P([(290, 98), (372, 116)]), VIOLET, 2.8, size=17, z=10)
            if k == 1:
                bed = [(0, 50), (452, 172)]
                sl = 122 / 452.
                poly(ax, P([(0, 88), (452, 210), (452, h), (0, h)]), ROCK, z=2)
                poly(ax, P([(0, 50), (452, 172), (452, 210), (0, 88)]), SOIL, SOIL_EDGE, 1.1, z=3)
                poly(ax, P([(0, 50), (452, 172), (452, 146), (0, 24)]), WATER, z=3)
                line(ax, P([(0, 24), (452, 146)]), BLUE, 1.8, z=6)
                poly(ax, P([(196, 50 + 196 * sl), (400, 50 + 400 * sl), (400, 72 + 400 * sl), (196, 72 + 196 * sl)]), DEPOSIT, SOIL_EDGE, 1.2, z=5)
                for a, b in ((214, 60), (244, 63), (272, 60), (302, 62), (332, 60), (362, 62), (228, 40), (286, 42), (346, 40)):
                    grain(ax, x + a, y + b + a * sl, 8, face='#b9b0a2', edge=INK, z=7)
                arrow(ax, P([(110, 14), (196, 37)]), BLUE, 2.8, size=17, z=10)
                arrow(ax, P([(300, 64), (386, 87)]), VIOLET, 2.8, size=17, z=10)
            if k == 2:
                poly(ax, P([(0, 128), (452, 176), (452, h), (0, h)]), ROCK, z=2)
                poly(ax, P([(0, 56), (196, 56), (196, 149), (0, 128)]), WATER, z=3)
                line(ax, P([(0, 56), (186, 56)]), BLUE, 1.8, z=6)
                poly(ax, P([(108, 139.5), (184, 60), (222, 60), (324, 162.4)]), SOIL, SOIL_EDGE, 1.2, z=5)
                poly(ax, P([(186, 56), (212, 57), (236, 66), (304, 134), (324, 162.4), (296, 159.4), (204, 72)]), MIX, z=6)
                line(ax, P([(186, 56), (212, 57), (236, 66), (304, 134)]), VIOLET, 1.8, z=7)
                b = along(P([(296, 159.4), (452, 176)]), 160)
                flow_body(ax, b, 0, 124, 34)
                arrow(ax, P([(258, 58), (322, 120)]), VIOLET, 2.8, size=17, z=10)
        rect(ax, x, y, w, h, 'none', GRID, 1.1, z=12)
        badge(ax, x + 15, y + h + 30, str(k + 1), INK)
        text(ax, x + 42, y + h + 16, t['m_types'][k][0], 10.2, weight='bold')
        text(ax, x + 42, y + h + 46, t['m_types'][k][1], 9.2)
    # (b) volumes
    y1 = 512
    text(ax, 48, y1, t['m_b'], 10.5, weight='bold')
    x0, sc = 330, 500.
    for k, c in enumerate((0.6, 0.45, 0.30)):
        yy = y1 + 54 + k * 76
        tot = 0.6 / c
        text(ax, x0 - 24, yy + 22, t['m_rows'][k], 9.8, ha='right', va='center')
        parts = [(0.6, SOIL_EDGE), (0.4, WATER)] + ([(tot - 1.0, BLUE)] if tot > 1.001 else [])
        xx = x0
        for v, col in parts:
            rect(ax, xx, yy, v * sc - 3, 44, col, z=3)
            xx += v * sc
        text(ax, xx + 14, yy + 22, ('%.2f ' if tot > 1.001 else '%.1f ') % tot + t['m_u'], 10.2, weight='bold', va='center')
        if k == 0:
            text(ax, x0 + 0.3 * sc, yy + 22, t['m_s'], 9.4, color=WHITE, ha='center', va='center')
            text(ax, x0 + 0.8 * sc, yy + 22, t['m_p'], 9.4, ha='center', va='center')
        else:
            v = tot - 1
            text(ax, x0 + (1 + v / 2) * sc, yy + 22, ('%s %.2f' % (t['m_add'], v)) if k == 2 or lang == 'ja' else '+%.2f' % v, 9.4, color=WHITE, ha='center', va='center')
    return fig


# ---------------------------------------------------------------- 5. concentration and speed
def build_conc(lang):
    t = T[lang]
    fig, ax = canvas(700, W)
    title(ax, t['c_title'], t['c_sub'])
    text(ax, 48, 126, t['c_a'], 10.5, weight='bold')
    pa = plot_axes(fig, 126, 174, 590, 424)
    s = np.linspace(0, 24, 400)
    c = c_gentle(s)
    pa.fill_between(s, c, 0.62, color='#f2e7d5', lw=0, zorder=1)
    pa.fill_between(s, 0, c, color='#e4edf9', lw=0, zorder=1)
    pa.plot(s, c, color=VIOLET, lw=2.6, zorder=5)
    low = s < 8.6
    pa.plot(s[low], c_equilibrium(s[low]), color=VIOLET, lw=1.4, ls=(0, (4, 3)), zorder=4)
    for d in (5, 10, 15):
        v = float(c_gentle(d))
        pa.plot([d], [v], 'o', ms=8.5, mfc=ORANGE, mec=WHITE, mew=1.4, zorder=8)
        pa.text(d + 0.45, v - 0.022, '%.2f' % v, fontsize=9.6, weight='bold', color=INK, va='center', zorder=9)
    pa.text(4.2, 0.43, t['c_dep'], fontsize=9.8, color=INK, ha='left', va='center')
    pa.text(16.1, 0.15, t['c_ero'], fontsize=9.8, color=INK, ha='left' if lang == 'ja' else 'left', va='center')
    pa.text(23.8, 0.567, t['c_cap'], fontsize=9, color=MUTED, ha='right', va='center')
    pa.annotate('', (8.5, 0.215), (8.5, 0.365), arrowprops=dict(arrowstyle='-|>', color=INK, lw=1.8, mutation_scale=15))
    pa.annotate('', (15.4, 0.345), (15.4, 0.19), arrowprops=dict(arrowstyle='-|>', color=INK, lw=1.8, mutation_scale=15))
    pa.set(xlim=(0, 24), ylim=(0, 0.62), xlabel=t['c_x'], ylabel=t['c_y'])
    pa.set_xticks([0, 5, 10, 15, 20])
    pa.set_yticks([0, 0.2, 0.4, 0.6])
    pa.xaxis.label.set_size(9.5); pa.yaxis.label.set_size(9.5)
    quiet(pa)
    text(ax, 806, 126, t['c_b'], 10.5, weight='bold')
    pb = plot_axes(fig, 872, 174, 500, 424)
    s = np.linspace(0.05, 20, 300)
    for k, d in enumerate((1, 2, 3)):
        v = front_speed(s, d)
        pb.plot(s, v, color=VIOLET, lw=(1.5, 2.6, 1.5)[k], zorder=5)
        pb.text(20.3, v[-1], t['c_h'][k], fontsize=9.6, weight='bold' if d == 2 else 'normal', color=INK, va='center')
    for d in (5, 10, 15):
        v = float(front_speed(d, 2))
        pb.plot([d], [v], 'o', ms=8.5, mfc=ORANGE, mec=WHITE, mew=1.4, zorder=8)
        pb.text(d + 0.3, v - 0.72, '%.1f' % v, fontsize=9.6, weight='bold', color=INK, va='center', zorder=9)
    pb.set(xlim=(0, 20), ylim=(0, 13), xlabel=t['c_x'], ylabel=t['c_v'])
    pb.set_xticks([0, 5, 10, 15, 20])
    pb.set_yticks([0, 4, 8, 12])
    pb.xaxis.label.set_size(9.5); pb.yaxis.label.set_size(9.5)
    quiet(pb, 'y')
    return fig


# ---------------------------------------------------------------- 6. where it stops
def build_stop(lang):
    t = T[lang]
    fig, ax = canvas(900, W)
    title(ax, t['p_title'], t['p_sub'])
    text(ax, 48, 126, t['p_a'], 10.5, weight='bold')
    x0, y0, w, h = 48, 164, 1404, 268
    with Clipped(ax, x0, y0, w, h):
        rect(ax, x0, y0, w, h, WHITE, z=0)
        raw = [(x0, y0 + 60), (x0 + 470, y0 + 60 + 470 * math.tan(math.radians(13)))]
        raw.append((x0 + w, raw[-1][1] + (w - 470) * math.tan(math.radians(3))))
        bed = along(raw, 1400)
        poly(ax, list(bed) + [(x0 + w, y0 + h), (x0, y0 + h)], ROCK, z=2)
        line(ax, bed, SOIL_EDGE, 1.4, z=4)
        flow_body(ax, bed, 60, 330, 44)
        arrow(ax, [(x0 + 190, y0 + 34), (x0 + 286, y0 + 56)], VIOLET, 2.8, size=17, z=10)
        i0, i1 = 452, 900
        p = bed[i0:i1]
        r = np.linspace(0, 1, len(p))
        th = 40 * np.clip(np.minimum(r / 0.10, 1), 0, 1) ** 0.7 * (1 - 0.30 * r) * np.sqrt(np.clip((1 - r) / 0.05, 0, 1))
        poly(ax, np.vstack([p, np.column_stack([p[:, 0], p[:, 1] - th])[::-1]]), DEPOSIT, SOIL_EDGE, 1.3, z=5)
        for q, b, rr in ((.965, .34, 9), (.93, .62, 8), (.90, .25, 8), (.86, .6, 7), (.80, .3, 6), (.70, .55, 6), (.58, .3, 5), (.45, .5, 5), (.3, .4, 5), (.18, .5, 4)):
            j = int(q * (len(p) - 1))
            grain(ax, p[j, 0], p[j, 1] - th[j] * b, rr, face='#b9b0a2', edge=INK, z=7)
        p = bed[895:1400]
        poly(ax, np.vstack([p, np.column_stack([p[:, 0], p[:, 1] - 7 * np.linspace(1, .35, len(p))])[::-1]]), '#b7c6d8', z=5)
        line(ax, np.column_stack([p[:, 0], p[:, 1] - 7 * np.linspace(1, .35, len(p))]), BLUE, 1.6, z=6)
        arrow(ax, [(x0 + 1040, y0 + 166), (x0 + 1130, y0 + 171)], BLUE, 2.6, size=16, z=10)
        text(ax, x0 + 470, y0 + 250, t['p_out'], 9.4, ha='center', va='center')
        arrow(ax, [(x0 + 470, y0 + 236), (x0 + 470, y0 + 176)], INK, 1.4, size=11, z=9)
        text(ax, x0 + 850, y0 + 74, t['p_front'], 9.4, ha='left', va='center')
        line(ax, [(x0 + 890, y0 + 88), (x0 + 884, y0 + 148)], MUTED, 1.0, z=9)
    rect(ax, x0, y0, w, h, 'none', GRID, 1.1, z=12)
    text(ax, x0 + 460, y0 + 22, t['p_1'], 9.6)
    # (b) from above
    y1 = 456
    text(ax, 48, y1, t['p_b'], 10.5, weight='bold')
    x0, y0, w, h = 48, y1 + 38, 1404, 330
    cy = y0 + h / 2
    with Clipped(ax, x0, y0, w, h):
        rect(ax, x0, y0, w, h, FIELD, z=0)
        for s in (-1, 1):                                    # valley sides
            poly(ax, [(x0, cy + s * 34), (x0 + 440, cy + s * 34), (x0 + 486, cy + s * h), (x0, cy + s * h)], '#d9d5cb', SOIL_EDGE, 1.2, z=3)
            for k in range(1, 5):
                line(ax, [(x0, cy + s * (34 + 32 * k)), (x0 + 446 + 6 * k, cy + s * (34 + 32 * k))], '#bfb9ab', 0.9, z=4)
        rect(ax, x0, cy - 34, 460, 68, '#dcd3c3', z=2)
        q = np.linspace(0, 1, 100)
        # thin sheet of water and mud, then the deposit
        up = [(x0 + 452 + 960 * a, cy - 30 - 128 * a ** 0.6) for a in q]
        lo = [(x0 + 452 + 960 * a, cy + 30 + 128 * a ** 0.6) for a in q]
        poly(ax, up + lo[::-1], '#cfdbe8', z=2)
        half = (28 + 76 * np.sin(np.pi / 2 * np.minimum(q / 0.62, 1)) ** 1.3) * np.sqrt(np.clip(1 - (np.maximum(q - 0.62, 0) / 0.38) ** 2, 0, 1))
        px, wob = x0 + 446 + 480 * q, 7 * np.sin(9 * q)
        poly(ax, list(zip(px, cy + wob - half)) + list(zip(px, cy + wob + half))[::-1], DEPOSIT, SOIL_EDGE, 1.3, z=5)
        poly(ax, [(x0, cy - 20), (x0 + 452, cy - 20), (x0 + 452, cy + 20), (x0, cy + 20)], MIX, z=6)
        for s in (-1, 1):
            line(ax, [(x0, cy + s * 20), (x0 + 452, cy + s * 20)], VIOLET, 1.6, z=7)
        arrow(ax, [(x0 + 250, cy), (x0 + 372, cy)], VIOLET, 2.8, size=18, z=10)
        for s in (-1, 1):
            arrow(ax, [(x0 + 470, cy + s * 8), (x0 + 590, cy + s * 58)], VIOLET, 2.4, size=15, z=10)
        arrow(ax, [(x0 + 470, cy), (x0 + 610, cy)], VIOLET, 2.4, size=15, z=10)
        curve = [(x0 + 548 + 340 * a, cy - 66 - 60 * math.sin(math.pi * a * 0.5)) for a in q]
        for s, d in ((-1, 0), (1, 0)):
            c = [(px, cy + s * (cy - py)) if s > 0 else (px, py) for px, py in curve]
            line(ax, c[:-6], BLUE, 2.0, z=10)
            arrow(ax, [c[-8], c[-1]], BLUE, 2.0, size=15, z=10)
        arrow(ax, [(x0 + 940, cy), (x0 + 1050, cy)], BLUE, 2.0, size=15, z=10)
        for a, b in ((1000, -96), (1082, -44), (1092, 62), (1152, -100), (1172, 12), (1180, 102), (1240, -52), (1262, 52), (1320, -98), (1344, 6), (1330, 108), (990, 92)):
            rect(ax, x0 + a, cy + b - 9, 24, 18, WHITE, INK, 1.1, z=9)
        text(ax, x0 + 780, cy, t['p_dep'], 10, weight='bold', ha='center', va='center')
    rect(ax, x0, y0, w, h, 'none', GRID, 1.1, z=12)
    text(ax, x0 + 500, y0 + 14, t['p_2'], 9.6)
    text(ax, x0 + 500, y0 + h - 32, t['p_4'], 9.6)
    text(ax, x0 + w - 14, y0 + 14, t['p_3'], 9.6, ha='right')
    return fig


# ---------------------------------------------------------------- 7. chain of calculations
def build_step(lang):
    t = T[lang]
    fig, ax = canvas(900, W)
    title(ax, t['e_title'], t['e_sub'])
    w, h, gap = 330, 350, 28
    for k in range(7):
        r, c = (0, k) if k < 4 else (1, k - 4)
        x = 48 + c * (w + gap)
        y = 122 + r * (h + 38)
        rect(ax, x, y, w, h, WHITE, GRID, 1.3, z=0)
        badge(ax, x + 26, y + 30, str(k + 1), INK)
        text(ax, x + 52, y + 30, t['e_steps'][k][0], 10.5, weight='bold', va='center')
        if k not in (3, 6):
            arrow(ax, [(x + w + 3, y + 150), (x + w + gap - 3, y + 150)], INK, 2.0, size=13, z=9)
        if k == 3:
            line(ax, [(x + w / 2, y + h + 2), (x + w / 2, y + h + 18), (48 + w / 2, y + h + 18)], INK, 2.0, z=9)
            arrow(ax, [(48 + w / 2, y + h + 18), (48 + w / 2, y + h + 37)], INK, 2.0, size=12, z=9)
        bx, by, bw, bh = x + 22, y + 62, w - 44, 158
        P = lambda pts: [(bx + a, by + b) for a, b in pts]
        sl = 0.30
        with Clipped(ax, bx, by, bw, bh):
            rect(ax, bx, by, bw, bh, '#f6f8fa', z=0)
            soil = lambda top, z0=60: P([(0, top), (bw, top + bw * sl), (bw, z0 + 52 + bw * sl), (0, z0 + 52)])
            if k < 4:
                poly(ax, P([(0, 104), (bw, 104 + bw * sl), (bw, 400), (0, 400)]), ROCK, z=2)
                poly(ax, P([(0, 58), (bw, 58 + bw * sl), (bw, 104 + bw * sl), (0, 104)]), SOIL, z=3)
                wet = (0, 20, 32, 32)[k]
                if wet:
                    poly(ax, P([(0, 104 - wet), (bw, 104 - wet + bw * sl), (bw, 104 + bw * sl), (0, 104)]), WATER, z=4)
                    line(ax, P([(0, 104 - wet), (bw, 104 - wet + bw * sl)]), BLUE, 1.5, z=5)
                line(ax, P([(0, 58), (bw, 58 + bw * sl)]), SOIL_EDGE, 1.5, z=6)
                line(ax, P([(0, 104), (bw, 104 + bw * sl)]), SOIL_EDGE, 1.2, z=6)
                for j in (1, 2):
                    a = bw * j / 3
                    line(ax, P([(a, 0), (a, bh)]), GRID, 1.2, ls=(0, (5, 4)), z=7)
            if k == 0:
                for a in (30, 78, 126, 174, 222, 270):
                    line(ax, P([(a, 6 + (a % 3) * 6), (a - 6, 30 + (a % 3) * 6)]), BLUE, 1.8, z=9)
                for a in (48, 143, 238):
                    arrow(ax, P([(a, 50 + a * sl), (a, 90 + a * sl)]), BLUE, 2.2, size=14, z=10)
            if k == 1:
                for a in (74, 170):
                    arrow(ax, P([(a, 95 + a * sl), (a + 54, 95 + (a + 54) * sl)]), BLUE, 2.2, size=14, z=10)
            if k == 2:
                a0, a1 = bw / 3, 2 * bw / 3
                poly(ax, P([(a0, 58 + a0 * sl), (a1, 58 + a1 * sl), (a1, 104 + a1 * sl), (a0, 104 + a0 * sl)]), 'none', ORANGE, 2.6, z=11)
                text(ax, bx + bw / 2, by + 34, t['e_fs'], 9.8, weight='bold', ha='center', va='center')
                line(ax, P([(bw / 2, 48), (bw / 2, 76 + bw / 2 * sl)]), MUTED, 1.0, z=12)
            if k == 3:
                a0, a1 = bw / 3, 2 * bw / 3
                poly(ax, P([(a0, 58 + a0 * sl), (a1, 58 + a1 * sl), (a1, 104 + a1 * sl), (a0, 104 + a0 * sl)]), '#f6f8fa', z=8)
                poly(ax, P([(a0, 40 + a0 * sl), (a1, 40 + a1 * sl), (a1, 104 + a1 * sl), (a0, 104 + a0 * sl)]), MIX, VIOLET, 1.8, z=9)
                for i in range(11):
                    a = a0 + 9 + (a1 - a0 - 18) * ((i * 0.6180) % 1)
                    grain(ax, bx + a, by + 48 + 48 * ((i * 0.7549 + 0.2) % 1) + a * sl, 4.5, z=10)
            if k >= 4:
                m = (0.26, 0.26, 0.09)[k - 4]
                gy = (80, 72, 92)[k - 4]
                poly(ax, P([(0, gy), (bw, gy + bw * m), (bw, 400), (0, 400)]), SOIL if k == 5 else ROCK, z=2)
                if k == 5:
                    poly(ax, P([(0, gy + 40), (bw, gy + 40 + bw * m), (bw, 400), (0, 400)]), ROCK, z=3)
                line(ax, P([(0, gy), (bw, gy + bw * m)]), SOIL_EDGE, 1.5, z=6)
                d = 44
                if k < 6:
                    poly(ax, P([(0, gy), (bw, gy + bw * m), (bw, gy - d + bw * m), (0, gy - d)]), MIX, z=4)
                    line(ax, P([(0, gy - d), (bw, gy - d + bw * m)]), VIOLET, 1.8, z=6)
                    for i in range(15):
                        a = 8 + (bw - 16) * ((i * 0.6180) % 1)
                        grain(ax, bx + a, by + gy - 8 - 29 * ((i * 0.7549 + 0.3) % 1) + a * m, 4.5, z=7)
            if k == 4:
                arrow(ax, P([(110, gy - 22 + 110 * m), (196, gy - 22 + 196 * m)]), VIOLET, 3.0, size=18, z=10)
            if k == 5:
                for a, up in ((70, True), (112, True), (188, False), (230, False)):
                    q0, q1 = P([(a, gy + 18 + a * m), (a, gy - 28 + a * m)])
                    arrow(ax, [q0, q1] if up else [q1, q0], SOIL_EDGE, 2.8, size=15, z=10)
            if k == 6:
                q = np.linspace(0, 1, 80)
                L = 210
                th = 42 * (1 - 0.25 * q) * np.sqrt(np.clip((1 - q) / 0.12, 0, 1))
                poly(ax, P(list(zip(L * q, gy + L * q * m)) + list(zip(L * q, gy + L * q * m - th))[::-1]), DEPOSIT, SOIL_EDGE, 1.4, z=5)
                for a, b, r in ((186, 14, 8), (168, 24, 7), (150, 11, 7), (120, 22, 6), (92, 13, 5), (60, 25, 5), (30, 14, 5)):
                    grain(ax, bx + a, by + gy + a * m - b, r, face='#b9b0a2', edge=INK, z=7)
                line(ax, P([(L, gy + L * m - 5), (bw, gy + bw * m - 3)]), BLUE, 1.8, z=7)
        rect(ax, bx, by, bw, bh, 'none', RULE, 1.0, z=12)
        text(ax, x + 22, y + 234, t['e_steps'][k][1], 9.2, color=MUTED)
        text(ax, x + 22, y + h - 28, t['e_flags'][k], 9.0, va='center', weight='bold')
    x, y = 48 + 3 * (w + gap) + 8, 122 + h + 38
    text(ax, x, y + 18, t['e_use'], 10.5, weight='bold')
    for k, (what, steps) in enumerate(t['e_uses']):
        text(ax, x, y + 66 + 88 * k, what, 9.6)
        text(ax, x, y + 96 + 88 * k, steps, 9.6, weight='bold')
    return fig


FIGS = [('debrisflow_types', build_types), ('debrisflow_zones', build_zones), ('debrisflow_slope', build_slope), ('debrisflow_start', build_start),
        ('debrisflow_conc', build_conc), ('debrisflow_stop', build_stop), ('debrisflow_step', build_step)]


def draw(lang):
    return draw_all(FIGS, lang)


if __name__ == '__main__':
    for sl in (25, 30, 35, 40):
        dry, wet = factor_of_safety(sl, 0), factor_of_safety(sl, 1)
        print('slope %d deg: factor of safety dry %.2f, filled %.2f, falls to 1 when %.0f %% is filled' % (sl, dry, wet, 100 * (dry - 1) / (dry - wet)))
    m = (factor_of_safety(35, 0) - 1) / (factor_of_safety(35, 0) - factor_of_safety(35, 1))
    print('  35 deg: water %.2f m = %.0f mm of rain (drainable porosity 0.2), %.1f h at 30 mm/h' % (m, 200 * m, 200 * m / 30))
    for p in (30, 35, 40):
        print('  no cohesion, friction %d deg: fails above %.1f deg when filled' % (p, math.degrees(math.atan((1 - 1000 * G / 18000) * math.tan(math.radians(p))))))
    for sl in (3, 5, 10, 15, 20):
        cd = RHO_M * math.tan(math.radians(sl)) / ((RHO_S - RHO_M) * (math.tan(math.radians(35)) - math.tan(math.radians(sl))))
        print('valley %d deg: equilibrium concentration %.2f (stony formula %.2f, guideline values %.2f), front speed %s m/s for 1, 2, 3 m'
              % (sl, c_gentle(sl), c_equilibrium(sl), cd, ', '.join('%.1f' % front_speed(sl, d) for d in (1, 2, 3))))
    for c in (0.54, 0.45, 0.30, 0.20):
        print('soil with 0.6 of grains to concentration %.2f: %.2f m3 of water added, %.2f m3 in all, density %.2f' % (c, 0.6 / c - 1, 0.6 / c, 1 + S_REL * c))
    print('failure 20 m x 40 m x 1 m = 800 m3; 500 m of valley at 0.3, 2.5, 9.9 m3/m: %d, %d, %d m3' % (150, 1250, 4950))
