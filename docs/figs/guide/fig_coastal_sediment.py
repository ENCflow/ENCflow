"""coastsed_*: figures for docs/users_guide/coastal_sediment.md (ja/en), the primer on sand along the coast and at river mouths.

Eight figures, no ENCflow output: (1) where the sand of a beach comes from and goes to, (2) how waves move sand on the sea bed,
(3) drift along the shore driven by oblique waves, (4) why a shoreline moves, (5) storm and calm profiles and the equilibrium
profile, (6) how a river mouth grows into a delta, (7) sand carried by a tsunami, (8) the three routes of calculation in ENCflow.
The curves are the formulas quoted in the page: linear waves, the threshold of motion (Soulsby 1997), the deep-water form of the
CERC formula (Ashton and Murray 2006), the one-line solution at a groin (Larson, Hanson and Kraus 1987) and Dean's profile.

Regenerate only this page with make_guide_figs.py coastal_sediment.
`python3 fig_coastal_sediment.py` prints the estimates quoted in the page.
"""
import math
import numpy as np
from matplotlib.patches import Ellipse
from _primer import (W, G, GRID, WHITE, PANEL, VIOLET, SOIL, SOIL_EDGE, ROCK, DEPOSIT, MUD, BLUE, ORANGE, INK, MUTED, RULE, WATER,
                     S_REL, canvas, plot_axes, text, line, arrow, kblock, title, quiet, poly, rect, grain, badge, dim, ripple, draw_all,
                     rubey)
from fig_river_banks import Clipped
from fig_debris_flow import house, along

SAND, FIELD, SEA, SHOAL = '#ecdcb9', '#e6ead9', '#d5e5f6', '#e6eff9'
NU = 1.0e-6

T = {
    'ja': {
        # 1 overview
        'o_title': '浜の砂は、いつも出入りしている',
        'o_sub': '上から見た模式図。陸は上、海は下。青い線は波の峰、茶色の矢印は砂の動き。',
        'o_items': ['崖が削れて、砂になる', '川が、砂と泥を運んでくる', '波が、岸に沿って運ぶ(沿岸漂砂)', '波が、沖と岸の間を動かす(岸沖漂砂)',
                    '防波堤の手前に、砂がたまる', '防波堤の先では、砂が足りず、浜がやせる', '深い所へ落ちた砂は、戻らない', '細かい泥は、沖へ広がる'],
        'o_wave': '波', 'o_land': '陸', 'o_sea': '海',
        # 2 waves
        'w_title': '波は砂を起こし、流れが運ぶ',
        'w_sub': '(a)・(c) は模式図。(b) は、波の線形理論と、0.2 mm の砂が動き出す条件(Soulsby 1997)で計算した値。',
        'w_a': '(a) 沖から岸へ',
        'w_z': [('沖', '水は、その場で輪を描く。\n底には届かない'), ('浅い所', '輪がつぶれ、底の水が\n行ったり来たりする'), ('砕ける所', '波が崩れて乱れ、\n流れが起こる')],
        'w_b': '(b) 底の水の速さ', 'w_bx': '水深 (m)', 'w_by': '底を往復する速さ (m/s)',
        'w_l': ['波高 1 m\n周期 8 秒', '波高 3 m・周期 10 秒'], 'w_m': ['21 m より浅い所で、\n砂が動く', '55 m より浅い所で、\n砂が動く'],
        'w_c': '(c) 起こす役と、運ぶ役',
        'w_r': [('波だけ', '砂は浮くが、行って戻る'), ('弱い流れだけ', '砂は、動かない'), ('波と流れ', '波が浮かせた砂を、\n流れが運ぶ')],
        # 3 longshore
        'l_title': '斜めに来る波が、砂を岸に沿って運ぶ',
        'l_sub': '(a) は上から見た模式図。(b)・(c) は、沖の波で書いた CERC の式で計算した値(周期 8 秒)。',
        'l_a': '(a) 岸に沿う流れと、砂の道', 'l_surf': '波が砕ける所', 'l_cur': '岸に沿う流れ', 'l_zig': '打ち上げられて斜めに上り、まっすぐ下る',
        'l_ang': '波の角度', 'l_crest': '波の峰', 'l_beach': '浜',
        'l_b': '(b) 角度と、運ばれる量', 'l_bx': '沖の波の角度(度)', 'l_by': '運ばれる砂(m³/日)', 'l_max': '42° で最大', 'l_hh': '波高 1 m',
        'l_c': '(c) 波高と、運ばれる量(角度 10°)', 'l_rows': ['波高 0.5 m', '波高 1 m', '波高 2 m'], 'l_unit': 'm³/日',
        # 4 shoreline
        's_title': '汀線は、入る砂と出る砂の差で動く',
        's_sub': '(a)・(c) は上から見た模式図。(b) は、汀線を 1 本の線で表す式の解(年 20 万 m³ の砂が動く海岸。動く深さの幅 8 m)。',
        's_a': '(a) 同じ区間に、入る砂と出る砂',
        's_3': [('入る = 出る', '汀線は動かない'), ('入る < 出る', '後退する'), ('入る > 出る', '前進する')],
        's_b': '(b) 突堤のまわりの汀線', 's_bx': '突堤からの距離 (km)', 's_by': '汀線の動き (m。上が沖)', 's_yr': ['1 年', '3 年', '10 年'],
        's_up': '砂が来る側は、前進', 's_dn': '先の側は、後退', 's_dir': '砂の動く向き', 's_gr': '突堤',
        's_c': '(c) 汀線の出っ張り', 's_c2': [('波の角度が 42° より小さい', '出っ張りは、ならされる'), ('波の角度が 42° より大きい', '出っ張りは、育って伸びる')],
        # 5 profile
        'p_title': '嵐で沖へ、おだやかな波で岸へ',
        'p_sub': '(a) は断面の模式図(縦を誇張)。(b) は Dean の平衡断面の式で計算した値。',
        'p_a': '(a) 同じ浜の、2 つの姿',
        'p_1': 'おだやかな波のあと: 浜が広い', 'p_2': '嵐のあと: 浜が削れ、沖に砂の高まりができる', 'p_off': '底の近くを、沖へ戻る流れ(嵐)',
        'p_on': '前に傾いた波が、岸へ押す(おだやかな波)', 'p_bar': '沖の砂の高まり', 'p_berm': '浜の段',
        'p_b': '(b) 粒の大きさと、海底の形', 'p_bx': '汀線からの距離 (m)', 'p_by': '水深 (m)', 'p_d': ['0.2 mm', '0.5 mm', '1 mm'],
        'p_close': 'ここより深い所の高さは、\n年間の大波でもほとんど変わらない',
        # 6 delta
        'd_title': '川が海に出ると、砂が先に落ちて、流れが分かれる',
        'd_sub': '上から見た模式図。上が陸、下が海。',
        'd_a': '(a) 河口に砂がたまる順',
        'd_1': [('広がって、遅くなる', '砂は近くに落ち、泥は沖へ流れる'), ('浅瀬が育つ', '落ちた砂が、水面の近くまで高まる'), ('流れが分かれる', '浅瀬が島になり、流れは両側へ分かれる。\nその先でも、同じことをくり返す')],
        'd_b': '(b) 形を決めるもの',
        'd_2': [('川が強い', '川の砂が、波の配る力より多い。\n流路に沿って、張り出す'), ('波が強い', '波が砂を両側へ配る。\n前の縁が、なめらかになる'),
                ('潮が強い', '流れが往復する。河口が広がり、\n流れの向きに砂州が並ぶ')],
        'd_mud': '泥', 'd_sand': '砂', 'd_wave': '波', 'd_tide': '潮',
        # 7 tsunami
        't_title': '津波は、数分から数十分で、浜を削り、砂を陸へ運ぶ',
        't_sub': '断面の模式図(縦を誇張)。左が海。点線は、津波の前の地面。',
        't_3': [('押し寄せる', '速く深い流れが、浜と砂丘を削る'), ('奥で弱まる', '流れが遅くなり、砂が落ちる。奥ほど薄い'), ('引いていく', '戻る流れが、浜の近くを、もう一度削る')],
        't_sand': '砂の層', 't_edge': '浸水の端', 't_dune': '砂丘',
        # 8 step
        'e_title': 'ENCflow の 3 つの道',
        'e_sub': '左から右へ計算する。右端の、地面の更新は共通。',
        'e_head': ['与えるもの', '計算するもの', '砂の動き', '地面'],
        'e_rows': [('A 岸に沿う砂の量', 'fn_wave', ['沖の波\n(波高・周期・\n向き)', '波は解かない。\n汀線の向きだけを読む', 'CERC の式の量を、\n砕ける帯に配る']),
                   ('B 波の砕ける所', 'fn_wavefield、f_wfsed', ['沖の波と、\n海底の地形', '波高と向き、\n波が起こす流れ', '波が起こした砂を、\n流れと波が運ぶ']),
                   ('C 川と津波', 'f_fluvial、f_suspend', ['川の流量と土砂、\n沖の水位', '水の流れ', '転がる砂と、\n浮く砂・泥'])],
        'e_bed': '入る量と出る量の差だけ、\n地面が上がり、下がる', 'e_back': '変わった地形の上で、次の時間を計算する',
    },
    'en': {
        'o_title': 'Sand is always coming to and leaving a beach',
        'o_sub': 'Schematic view from above. Land at the top, sea at the bottom. Blue lines are wave crests, brown arrows show how sand moves.',
        'o_items': ['Cliffs wear away into sand', 'Rivers bring sand and mud', 'Waves carry it along the shore (longshore drift)', 'Waves move it offshore and back (cross-shore)',
                    'Sand piles up before a breakwater', 'Beyond it the beach is starved and shrinks', 'Sand that falls into deep water is lost', 'Fine mud spreads offshore'],
        'o_wave': 'waves', 'o_land': 'land', 'o_sea': 'sea',
        'w_title': 'Waves stir the sand, currents carry it',
        'w_sub': '(a) and (c) are schematic. (b) is computed from linear wave theory and the threshold of motion of 0.2 mm sand (Soulsby 1997).',
        'w_a': '(a) From deep water to the shore',
        'w_z': [('Deep water', 'Water moves in circles and\ndoes not reach the bed'), ('Shallow water', 'The circles flatten: water at\nthe bed runs to and fro'), ('Surf zone', 'Breaking brings turbulence\nand currents')],
        'w_b': '(b) Speed of the water at the bed', 'w_bx': 'water depth (m)', 'w_by': 'to-and-fro speed at the bed (m/s)',
        'w_l': ['1 m high\n8 s', 'height 3 m, period 10 s'], 'w_m': ['sand moves where\nshallower than 21 m', 'sand moves where\nshallower than 55 m'],
        'w_c': '(c) One stirs, the other carries',
        'w_r': [('Waves only', 'Sand is lifted but\ngoes to and fro'), ('Weak current only', 'Sand does not move'), ('Waves and current', 'The current carries\nwhat the waves lift')],
        'l_title': 'Oblique waves carry sand along the shore',
        'l_sub': '(a) is a schematic view from above. (b) and (c) are computed with the CERC formula written with deep-water waves (period 8 s).',
        'l_a': '(a) The longshore current and the path of the sand', 'l_surf': 'surf zone', 'l_cur': 'longshore current', 'l_zig': 'washed up at an angle, straight back down',
        'l_ang': 'wave angle', 'l_crest': 'wave crests', 'l_beach': 'beach',
        'l_b': '(b) Angle and amount carried', 'l_bx': 'deep-water wave angle (degrees)', 'l_by': 'sand carried (m³/day)', 'l_max': 'largest at 42°', 'l_hh': 'height 1 m',
        'l_c': '(c) Wave height and amount carried (angle 10°)', 'l_rows': ['height 0.5 m', 'height 1 m', 'height 2 m'], 'l_unit': 'm³/day',
        's_title': 'A shoreline moves by the difference between sand in and sand out',
        's_sub': '(a), (c): schematic views from above. (b): solution of the one-line model (200,000 m³/yr of drift; active height 8 m).',
        's_a': '(a) Sand entering and leaving the same reach',
        's_3': [('in = out', 'The shoreline stays'), ('in < out', 'It retreats'), ('in > out', 'It advances')],
        's_b': '(b) The shoreline around a groin', 's_bx': 'distance from the groin (km)', 's_by': 'shift of the shoreline (m, seaward up)', 's_yr': ['1 yr', '3 yr', '10 yr'],
        's_up': 'advance (up-drift side)', 's_dn': 'retreat (down-drift side)', 's_dir': 'direction of the drift', 's_gr': 'groin',
        's_c': '(c) A bulge of the shoreline', 's_c2': [('Wave angle below 42°', 'The bulge is smoothed out'), ('Wave angle above 42°', 'The bulge grows and stretches')],
        'p_title': 'Offshore in a storm, back in calm weather',
        'p_sub': '(a) is a schematic section (height exaggerated). (b) is computed with Dean\'s equilibrium profile.',
        'p_a': '(a) Two faces of the same beach',
        'p_1': 'After calm waves: a wide beach', 'p_2': 'After a storm: the beach is cut back and a bar forms offshore', 'p_off': 'return flow near the bed (storm)',
        'p_on': 'leaning waves push sand ashore (calm)', 'p_bar': 'offshore bar', 'p_berm': 'berm',
        'p_b': '(b) Grain size and the shape of the sea bed', 'p_bx': 'distance from the shoreline (m)', 'p_by': 'water depth (m)', 'p_d': ['0.2 mm', '0.5 mm', '1 mm'],
        'p_close': 'Below this depth the bed hardly\nchanges even in the largest waves of a year',
        'd_title': 'Where a river meets the sea, sand falls first and the flow divides',
        'd_sub': 'Schematic views from above. Land at the top, sea at the bottom.',
        'd_a': '(a) How sand settles at a river mouth',
        'd_1': [('It spreads and slows', 'Sand falls nearby,\nmud drifts offshore'), ('A shoal grows', 'The sand rises\nclose to the surface'), ('The flow divides', 'It passes on both sides, and\nthe same happens further out')],
        'd_b': '(b) What sets the shape',
        'd_2': [('River strong', 'More sand from the river than\nthe waves can move: it juts\nout along the channels'), ('Waves strong', 'Waves spread the sand to both\nsides: the front is smooth'),
                ('Tide strong', 'The flow runs both ways:\nthe mouth widens and bars\nline up with the flow')],
        'd_mud': 'mud', 'd_sand': 'sand', 'd_wave': 'waves', 'd_tide': 'tide',
        't_title': 'A tsunami scours the beach and carries sand inland within minutes',
        't_sub': 'Schematic sections (height exaggerated). Sea on the left. Dotted line: the ground before the tsunami.',
        't_3': [('Rushing in', 'Fast, deep flow scours the beach and the dune'), ('Slowing inland', 'The flow slows and sand settles, thinner further inland'), ('Draining back', 'The return flow scours the shore again')],
        't_sand': 'sand layer', 't_edge': 'edge of flooding', 't_dune': 'dune',
        'e_title': 'Three routes in ENCflow',
        'e_sub': 'Each row is computed from left to right. The update of the bed on the right is shared.',
        'e_head': ['What you give', 'What is computed', 'How sand moves', 'The bed'],
        'e_rows': [('A Sand moved along the shore', 'fn_wave', ['Waves in deep\nwater (height,\nperiod,\ndirection)', 'Waves are not\nsolved: only the\ndirection of the\nshoreline is read', 'The CERC amount\nis spread over\nthe surf zone']),
                   ('B Inside the surf zone', 'fn_wavefield, f_wfsed', ['Waves in deep\nwater, and\nthe sea bed', 'Wave height and\ndirection, and\nthe currents\nthey drive', 'Currents and\nwaves carry the\nsand that the\nwaves stir up']),
                   ('C Rivers and tsunamis', 'f_fluvial, f_suspend', ['River discharge,\nsediment and\nsea level', 'The flow of water', 'Rolling sand,\nsuspended sand\nand mud'])],
        'e_bed': 'The bed rises or falls by the\ndifference between in and out', 'e_back': 'The next step is computed on the changed ground',
    },
}


# ---------------------------------------------------------------- estimates
def wavenumber(period, h):
    w = 2 * math.pi / period
    k = w * w / G
    for _ in range(200):
        k = 0.5 * k + 0.5 * w * w / (G * np.tanh(k * h))
    return k


def shoaled(h0, period, h):
    """Wave height at depth h from a deep-water height (linear shoaling, limited to 0.78 h) and the wavenumber."""
    k = wavenumber(period, h)
    n = 0.5 * (1 + 2 * k * h / np.sinh(2 * k * h))
    cg = n * 2 * math.pi / (period * k)
    return np.minimum(h0 * np.sqrt(G * period / (4 * math.pi) / cg), 0.78 * h), k


def bed_speed(h0, period, h):
    """Amplitude of the to-and-fro speed at the bed (m/s)."""
    hh, k = shoaled(h0, period, h)
    return math.pi * hh / (period * np.sinh(k * h))


def shields_wave(h0, period, h, d):
    """Dimensionless wave stress on grains of diameter d (friction factor of Soulsby 1997, at most 0.3)."""
    u = bed_speed(h0, period, h)
    a = u * period / (2 * math.pi)
    fw = np.minimum(1.39 * (a / (d / 12)) ** -0.52, 0.3)
    return 0.5 * fw * u * u / (S_REL * G * d)


def shields_critical(d):
    s = d * (S_REL * G / NU ** 2) ** (1 / 3)
    return 0.30 / (1 + 1.2 * s) + 0.055 * (1 - math.exp(-0.020 * s))


def depth_of_motion(h0, period, d):
    h = np.linspace(120, 0.5, 24000)
    return float(h[np.argmax(shields_wave(h0, period, h, d) > shields_critical(d))])


def cerc(h0, period, angle):
    """Longshore drift (m3/s, bulk) from deep-water waves (Ashton and Murray 2006, K2 = 0.34)."""
    a = np.radians(angle)
    return 0.34 * h0 ** 2.4 * period ** 0.2 * np.cos(a) ** 1.2 * np.sin(a)


def breaker_height(h0, period):
    return 0.39 * G ** 0.2 * (period * h0 * h0) ** 0.4


def erfc(x):
    return np.vectorize(math.erfc)(x)


def groin(x, years, drift=2.0e5, angle=5.0, height=8.0):
    """Advance (m) of the shoreline updrift of a groin that stops all sand (Larson, Hanson and Kraus 1987, eq. 64)."""
    a = math.radians(angle)
    et = 2 * drift / math.sin(2 * a) / height * years
    x = np.abs(x)
    return 2 * math.tan(a) * (np.sqrt(et / math.pi) * np.exp(-x * x / (4 * et)) - 0.5 * x * erfc(x / (2 * math.sqrt(et))))


def dean_a(d):
    """Profile parameter A (m^(1/3)) from the settling velocity in cm/s (Dean 1991)."""
    return 0.067 * (100 * rubey(d)) ** 0.44


def closure_depth(h, period):
    """Hallermeier's inner closure depth (m) from the wave height exceeded 12 hours a year."""
    return 2.28 * h - 68.5 * h * h / (G * period ** 2)


# ---------------------------------------------------------------- drawing helpers
def smooth(pts, n=400):
    """Smooth curve through points (monotone x, cosine blend between them)."""
    p = np.asarray(pts, float)
    x = np.linspace(p[0, 0], p[-1, 0], n)
    y = np.empty(n)
    for i, v in enumerate(x):
        j = min(max(int(np.searchsorted(p[:, 0], v)) - 1, 0), len(p) - 2)
        r = (v - p[j, 0]) / (p[j + 1, 0] - p[j, 0])
        y[i] = p[j, 1] + (p[j + 1, 1] - p[j, 1]) * (1 - math.cos(math.pi * min(max(r, 0), 1))) / 2
    return np.column_stack([x, y])


def ring(ax, x, y, a, b, color=BLUE, lw=1.6, z=7, face='none'):
    p = Ellipse((x, y), 2 * a, 2 * b, facecolor=face, edgecolor=color, linewidth=lw, zorder=z)
    ax.add_patch(p)
    return p


def crests(ax, x0, x1, y0, y1, angle, gap, color='#8fb4e3', lw=1.6, z=3):
    """Straight crests of waves that travel up the panel, turned by angle (deg) to the right (clipped by the caller).
    gap is the wavelength; a crest is at right angles to the direction of travel, so it falls to the right."""
    s, step = math.tan(math.radians(angle)), gap / math.cos(math.radians(angle))
    c = y1
    while c > y0 - s * (x1 - x0):
        line(ax, [(x0, c), (x1, c + s * (x1 - x0))], color, lw, z=z)
        c -= step


def wave_arrow(ax, x, y, angle, length, lw=3.2, size=19):
    """Direction of travel of waves turned by angle (deg) to the right of straight up."""
    a = math.radians(angle)
    arrow(ax, [(x, y), (x + length * math.sin(a), y - length * math.cos(a))], BLUE, lw, size=size, z=11)


def sand_arrow(ax, pts, lw=4.2, size=20, z=11):
    if len(pts) > 2:
        line(ax, pts[:-1], SOIL_EDGE, lw, z=z)
    arrow(ax, [pts[-2], pts[-1]], SOIL_EDGE, lw, size=size, z=z)


# ---------------------------------------------------------------- 1. where the sand comes from and goes to
def build_overview(lang):
    t = T[lang]
    fig, ax = canvas(924, W)
    title(ax, t['o_title'], t['o_sub'])
    x0, y0, w, h = 48, 122, 1404, 560
    P = lambda a, b: (x0 + a, y0 + b)
    shore = smooth([P(0, 212), P(200, 212), P(260, 250), P(400, 262), P(470, 300), P(530, 330), P(590, 300), P(680, 262), P(820, 262), P(1000, 300),
                    P(1096, 338)], 700)
    shore2 = smooth([P(1112, 206), P(1200, 222), P(1310, 246), P(1404, 256)], 300)
    with Clipped(ax, x0, y0, w, h):
        rect(ax, x0, y0, w, h, SEA, z=0)
        rect(ax, x0, y0 + 430, w, h, '#c3d8ef', z=1)
        crests(ax, x0, x0 + w, y0 + 200, y0 + h, 17, 56, z=2)
        near = np.vstack([shore, shore2])
        poly(ax, [(px, py + 34) for px, py in near] + [(x0 + w, y0), (x0, y0)], SHOAL, z=3)
        for q in (18, 30):
            line(ax, [(px, py + q) for px, py in near], WHITE, 1.8, z=4)
        poly(ax, list(near) + [(x0 + w, y0), (x0, y0)], SAND, z=5)
        inland = [(px, py - (6 if px < x0 + 210 else (34 if px < x0 + 1100 else 20))) for px, py in near]
        poly(ax, inland + [(x0 + w, y0), (x0, y0)], FIELD, z=6)
        line(ax, near[:700], SOIL_EDGE, 1.5, z=7)
        line(ax, near[700:], SOIL_EDGE, 1.5, z=7)
        # cliff
        poly(ax, [P(0, 206), P(200, 206), P(236, 224), P(214, 168), P(0, 164)], ROCK, SOIL_EDGE, 1.2, z=8)
        for a in range(14, 206, 24):
            line(ax, [P(a, 168), P(a - 3, 202)], SOIL_EDGE, 1.1, z=9)
        # river
        riv = smooth([(y0 - 10, x0 + 470), (y0 + 110, x0 + 500), (y0 + 210, x0 + 512), (y0 + 336, x0 + 530)], 120)
        wid = np.linspace(17, 26, len(riv))
        poly(ax, [(b - d, a) for (a, b), d in zip(riv, wid)] + [(b + d, a) for (a, b), d in zip(riv, wid)][::-1], '#b9d2ef', z=9)
        for s in (-1, 1):
            line(ax, [(b + s * d, a) for (a, b), d in zip(riv, wid)], SOIL_EDGE, 1.2, z=10)
        # mud plume
        for k, c in enumerate(('#b9b7ad', '#a9a698')):
            ax.add_patch(Ellipse(P(552 + 12 * k, 424), 250 - 90 * k, 120 - 44 * k, facecolor=c, alpha=0.40, edgecolor='none', zorder=4))
        # breakwater
        poly(ax, [P(1096, 180), P(1112, 180), P(1112, 420), P(1158, 452), P(1149, 466), P(1096, 428)], '#8f8b83', INK, 1.2, z=12)
        for a, b in ((1170, 150), (1240, 172), (1320, 190), (720, 170), (820, 160), (330, 150)):
            house(ax, *P(a, b), s=1.0, z=12)
        # canyon
        poly(ax, [P(862, 560), P(884, 470), P(900, 400), P(922, 372), P(944, 402), P(962, 476), P(996, 560)], '#8fb0d6', z=4)
        # sand arrows
        sand_arrow(ax, [P(120, 216), P(170, 262)])
        sand_arrow(ax, [P(498, 70), P(508, 170)])
        sand_arrow(ax, [P(262, 292), P(400, 306)])
        sand_arrow(ax, [P(650, 312), P(800, 298)])
        sand_arrow(ax, [P(960, 330), P(1070, 366)])
        for a, b in (((818, 300), (818, 380)), ((844, 380), (844, 300))):
            sand_arrow(ax, [P(*a), P(*b)], lw=3.0, size=15)
        sand_arrow(ax, [P(905, 356), P(926, 452)])
        sand_arrow(ax, [P(1190, 262), P(1310, 288)])
        line(ax, smooth([P(1112, 262), P(1404, 262)], 50), MUTED, 1.3, ls=(0, (4, 4)), z=11)
        wave_arrow(ax, *P(150, 520), 17, 160, lw=3.4, size=20)
    rect(ax, x0, y0, w, h, 'none', GRID, 1.2, z=14)
    text(ax, *P(206, 440), t['o_wave'], 10.5, va='center')
    text(ax, *P(26, 40), t['o_land'], 10.5, va='center', weight='bold')
    text(ax, *P(26, 520), t['o_sea'], 10.5, va='center', weight='bold')
    for k, (a, b) in enumerate(((120, 184), (452, 60), (330, 338), (868, 334), (1056, 286), (1240, 312), (968, 440), (540, 440))):
        badge(ax, *P(a, b), str(k + 1), INK)
    for k, s in enumerate(t['o_items']):
        c, r = divmod(k, 4)
        px, py = 66 + 716 * c, 722 + 50 * r
        badge(ax, px, py, str(k + 1), INK)
        text(ax, px + 32, py, s, 10.2, va='center')
    return fig


# ---------------------------------------------------------------- 2. how waves move sand
def build_waves(lang):
    t = T[lang]
    fig, ax = canvas(1010, W)
    title(ax, t['w_title'], t['w_sub'])
    text(ax, 48, 126, t['w_a'], 10.5, weight='bold')
    x0, y0, w, h = 48, 160, 1404, 300
    sea = y0 + 78
    bed = smooth([(x0, y0 + 300), (x0 + 360, y0 + 292), (x0 + 1130, y0 + 122), (x0 + 1310, sea - 8), (x0 + w, y0 + 44)], 900)
    with Clipped(ax, x0, y0, w, h):
        rect(ax, x0, y0, w, h, WHITE, z=0)
        x = np.linspace(x0, x0 + 1300, 1300)
        amp = 13 + 13 * np.clip((x - x0 - 500) / 560, 0, 1) - 20 * np.clip((x - x0 - 1085) / 170, 0, 1)
        phase = np.cumsum(2 * np.pi / (190 - 96 * np.clip((x - x0 - 300) / 900, 0, 1)))
        eta = sea - amp * (np.cos(phase) + 0.22 * np.clip((x - x0 - 500) / 500, 0, 1) * np.cos(2 * phase))
        by = np.interp(x, bed[:, 0], bed[:, 1])
        eta = np.minimum(eta, by)
        poly(ax, list(zip(x, eta)) + [(px, py) for px, py in bed[::-1] if px <= x[-1]], SEA, z=2)
        line(ax, list(zip(x, eta)), BLUE, 2.0, z=5)
        poly(ax, list(bed) + [(x0 + w, y0 + h), (x0, y0 + h)], SAND, z=4)
        line(ax, bed, SOIL_EDGE, 1.5, z=6)
        for cx in (150, 330):
            for k, r in enumerate((21, 13, 7, 3.4)):
                ring(ax, x0 + cx, sea + 30 + (0, 44, 80, 108)[k], r, r)
        for cx, n in ((640, 4), (860, 3)):
            b = np.interp(x0 + cx, bed[:, 0], bed[:, 1])
            for k in range(n):
                f = (k + 0.35) / n
                ring(ax, x0 + cx, sea + 12 + (b - sea - 22) * f, 30 - 2 * k, max(20 * (1 - f), 1.6))
        rng = np.random.default_rng(3)
        for cx, up, n in ((640, 10, 7), (860, 22, 14)):
            b = np.interp(x0 + cx, bed[:, 0], bed[:, 1])
            for i in range(n):
                a = x0 + cx - 44 + 88 * ((i * 0.618) % 1)
                grain(ax, a, np.interp(a, bed[:, 0], bed[:, 1]) - 4 - up * ((i * 0.755) % 1), 3.0, z=8)
        for i in range(34):
            a = x0 + 1060 + 190 * ((i * 0.618) % 1)
            b, e = np.interp(a, bed[:, 0], bed[:, 1]), np.interp(a, x, eta)
            grain(ax, a, b - 4 - max(b - e - 12, 2) * ((i * 0.755) % 1), 3.0, z=8)
        for a, b in ((1064, -21), (1082, -27), (1100, -20), (1116, -13), (1132, -12)):
            ring(ax, x0 + a, sea + b, 8, 6, color='#9fb8d6', lw=1.2, z=9, face=WHITE)
    rect(ax, x0, y0, w, h, 'none', GRID, 1.1, z=12)
    for k, a in enumerate((66, 560, 1010)):
        text(ax, x0 + a, y0 + h + 14, t['w_z'][k][0], 10.2, weight='bold')
        kblock(ax, x0 + a, y0 + h + 44, t['w_z'][k][1], 420, 9.4)
    # (b)
    y1 = 592
    text(ax, 48, y1, t['w_b'], 10.5, weight='bold')
    pa = plot_axes(fig, 122, y1 + 46, 560, 296)
    d = np.linspace(2.0, 70, 500)
    for k, (h0, per) in enumerate(((1, 8), (3, 10))):
        u = bed_speed(h0, per, d)
        pa.plot(d, u, color=BLUE, lw=(2.6, 1.8)[k], ls=('-', (0, (6, 3)))[k], zorder=5)
        m = depth_of_motion(h0, per, 2e-4)
        pa.plot([m], [float(bed_speed(h0, per, np.array([m]))[0])], 'o', ms=8.5, mfc=ORANGE, mec=WHITE, mew=1.4, zorder=8)
        pa.annotate(t['w_m'][k], (m, float(bed_speed(h0, per, np.array([m]))[0]) + 0.05), (m + (-1, 1)[k], (0.78, 0.86)[k]), fontsize=9.2, ha=('left', 'center')[k], va='bottom',
                    arrowprops=dict(arrowstyle='-', color=MUTED, lw=1.0))
    pa.text(1.0, 0.17, t['w_l'][0], fontsize=9.2, color=INK, ha='left', va='center')
    pa.text(12.4, 1.52, t['w_l'][1], fontsize=9.2, color=INK, ha='left', va='center')
    pa.set(xlim=(0, 70), ylim=(0, 2.4), xlabel=t['w_bx'], ylabel=t['w_by'])
    pa.set_xticks([0, 10, 20, 30, 40, 50, 60, 70]); pa.set_yticks([0, 0.5, 1, 1.5, 2])
    pa.xaxis.label.set_size(9.5); pa.yaxis.label.set_size(9.5)
    quiet(pa, 'y')
    # (c)
    text(ax, 790, y1, t['w_c'], 10.5, weight='bold')
    pw, ph = 208, 176
    for k in range(3):
        px, py = 790 + k * (pw + 19), y1 + 40
        with Clipped(ax, px, py, pw, ph):
            rect(ax, px, py, pw, ph, SEA, z=0)
            rect(ax, px, py + ph - 40, pw, 40, SAND, z=2)
            line(ax, [(px, py + ph - 40), (px + pw, py + ph - 40)], SOIL_EDGE, 1.4, z=5)
            by = py + ph - 40
            for i in range(11):
                grain(ax, px + 12 + i * 18.4, by - 4, 4, z=6)
            if k != 1:
                ripple(ax, px, px + pw, py + 26, 10, 104, z=6)
                for i in range(12):
                    grain(ax, px + 14 + (pw - 28) * ((i * 0.618) % 1), by - 14 - 58 * ((i * 0.755 + .1) % 1), 4, z=7)
                ax.annotate('', (px + 48, by - 86), (px + 160, by - 86), arrowprops=dict(arrowstyle='<|-|>', color=BLUE, lw=2.4, mutation_scale=15), zorder=10)
            else:
                line(ax, [(px, py + 26), (px + pw, py + 26)], BLUE, 1.8, z=6)
            if k:
                for a, b in (((40, 60), (40, 40)) if k == 1 else ((40, 52), (110, 52), (40, 22), (110, 22))):
                    if k == 1:
                        continue
                    arrow(ax, [(px + a, by - b), (px + a + 52, by - b)], SOIL_EDGE, 2.8, size=14, z=11)
                if k == 1:
                    arrow(ax, [(px + 60, by - 60), (px + 150, by - 60)], BLUE, 2.4, size=15, z=10)
                    arrow(ax, [(px + 60, by - 30), (px + 118, by - 30)], BLUE, 2.4, size=15, z=10)
        rect(ax, px, py, pw, ph, 'none', GRID, 1.1, z=12)
        text(ax, px, py + ph + 14, t['w_r'][k][0], 10, weight='bold')
        kblock(ax, px, py + ph + 44, t['w_r'][k][1], pw + 8, 9.2)
    return fig


# ---------------------------------------------------------------- 3. drift along the shore
def build_longshore(lang):
    t = T[lang]
    fig, ax = canvas(860, W)
    title(ax, t['l_title'], t['l_sub'])
    text(ax, 48, 126, t['l_a'], 10.5, weight='bold')
    x0, y0, w, h = 48, 162, 800, 640
    ys = y0 + 168                       # shoreline
    with Clipped(ax, x0, y0, w, h):
        rect(ax, x0, y0, w, h, SEA, z=0)
        rect(ax, x0, ys, w, 150, SHOAL, z=1)
        rect(ax, x0, y0, w, 168, SAND, z=2)
        rect(ax, x0, y0, w, 52, FIELD, z=3)
        line(ax, [(x0, ys), (x0 + w, ys)], SOIL_EDGE, 1.6, z=6)
        # crests turn towards the shore line as the water gets shallower (sin of the angle ~ wave speed ~ sqrt of depth)
        off = 24.0
        gapx = 72 / math.sin(math.radians(off))
        for c in np.arange(-9, 6) * gapx:
            px, py, pts = x0 + c, 6.0, []
            while px < x0 + w + 20 and py < 560:
                pts.append((px, ys + py))
                a = math.asin(math.sin(math.radians(off)) * math.sqrt(min(py / 420, 1.0)))
                px, py = px + 4, py + 4 * math.tan(a)
            if len(pts) > 1:
                line(ax, pts, '#8fb4e3', 1.8, z=4)
        # angle at the offshore end
        bx, by = x0 + 110, y0 + 610
        wave_arrow(ax, bx, by, off, 190, lw=3.6, size=20)
        line(ax, [(bx, by), (bx, by - 196)], MUTED, 1.4, ls=(0, (4, 4)), z=10)
        th = np.linspace(0, math.radians(off - 2), 30)
        line(ax, [(bx + 128 * math.sin(a), by - 128 * math.cos(a)) for a in th], INK, 1.6, z=11)
        # zigzag
        zx, zy = x0 + 126, ys + 8
        for k in range(4):
            a, b, c = (zx + 108 * k, zy), (zx + 108 * k + 94, zy - 62), (zx + 108 * (k + 1), zy)
            line(ax, [a, b], SOIL_EDGE, 2.6, z=10)
            arrow(ax, [b, c], SOIL_EDGE, 2.6, size=13, z=10)
            grain(ax, *a, 6, z=12)
        arrow(ax, [(x0 + 330, ys + 84), (x0 + 590, ys + 84)], BLUE, 5.0, size=26, z=11)
    rect(ax, x0, y0, w, h, 'none', GRID, 1.1, z=14)
    text(ax, x0 + 20, y0 + 66, t['l_beach'], 10, va='center', weight='bold')
    text(ax, x0 + 120, y0 + 66, t['l_zig'], 9.4, va='center')
    wide = lang == 'en'
    rect(ax, x0 + 324, ys + 109, 196 if wide else 150, 30, SHOAL, z=8)
    text(ax, x0 + 330, ys + 112, t['l_cur'], 10.2, weight='bold')
    rect(ax, x0 + w - 110 - (0 if wide else 22), ys + 112, 100 + (0 if wide else 22), 28, SHOAL, z=8)
    rect(ax, x0 + w - 130 + (0 if wide else 36), y0 + h - 40, 118 - (0 if wide else 36), 28, SEA, z=8)
    line(ax, [(x0, ys + 150), (x0 + w, ys + 150)], WHITE, 1.6, ls=(0, (6, 5)), z=5)
    text(ax, x0 + w - 18, ys + 126, t['l_surf'], 9.4, color=MUTED, ha='right', va='center')
    text(ax, x0 + 206, y0 + 440, t['l_ang'], 9.8, va='center')
    text(ax, x0 + w - 18, y0 + h - 26, t['l_crest'], 9.4, color=MUTED, ha='right', va='center')
    # (b)
    text(ax, 896, 126, t['l_b'], 10.5, weight='bold')
    pa = plot_axes(fig, 1000, 172, 440, 300)
    a = np.linspace(0, 89.9, 500)
    q = cerc(1, 8, a) * 86400
    m = a[np.argmax(q)]
    pa.axvspan(m, 90, color='#fbe9e2', lw=0, zorder=0)
    pa.plot(a, q, color=BLUE, lw=2.6, zorder=5)
    pa.plot([m], [q.max()], 'o', ms=8.5, mfc=ORANGE, mec=WHITE, mew=1.4, zorder=8)
    pa.text(m, q.max() * 1.09, t['l_max'], fontsize=9.8, weight='bold', color=INK, ha='center', va='center')
    pa.set(xlim=(0, 90), ylim=(0, 25500), xlabel=t['l_bx'], ylabel=t['l_by'])
    pa.set_xticks([0, 15, 30, 45, 60, 75, 90]); pa.set_yticks([0, 10000, 20000]); pa.set_yticklabels(['0', '10,000', '20,000'])
    pa.xaxis.label.set_size(9.5); pa.yaxis.label.set_size(9.5)
    pa.text(3, 23700, t['l_hh'], fontsize=9, color=MUTED, va='center')
    quiet(pa, 'y')
    # (c)
    y1 = 580
    text(ax, 896, y1, t['l_c'], 10.5, weight='bold')
    v = [float(cerc(hh, 8, 10)) * 86400 for hh in (0.5, 1, 2)]
    for k in range(3):
        py = y1 + 52 + 56 * k
        text(ax, 1020, py + 14, t['l_rows'][k], 9.6, ha='right', va='center')
        ln = 270 * v[k] / v[2]
        rect(ax, 1034, py, ln, 28, BLUE, z=4)
        text(ax, 1034 + ln + 10, py + 14, '{:,}'.format(int(round(v[k], -2))) + ' ' + t['l_unit'], 9.6, va='center', weight='bold')
    return fig


# ---------------------------------------------------------------- 4. why the shoreline moves
def build_shoreline(lang):
    t = T[lang]
    fig, ax = canvas(1060, W)
    title(ax, t['s_title'], t['s_sub'])
    text(ax, 48, 126, t['s_a'], 10.5, weight='bold')
    pw, ph, gap = 452, 170, 24
    for k in range(3):
        x0, y0 = 48 + k * (pw + gap), 162
        ys = y0 + 84
        with Clipped(ax, x0, y0, pw, ph):
            rect(ax, x0, y0, pw, ph, SEA, z=0)
            u = np.linspace(0, 1, 160)
            bump = (0, -26, 26)[k] * np.exp(-((u - 0.5) / 0.17) ** 2)
            line0 = [(x0 + pw * a, ys) for a in u]
            now = [(x0 + pw * a, ys + b) for a, b in zip(u, bump)]
            poly(ax, now + [(x0 + pw, y0), (x0, y0)], SAND, z=2)
            line(ax, now, SOIL_EDGE, 1.8, z=5)
            if k:
                line(ax, line0, MUTED, 1.3, ls=(0, (4, 4)), z=6)
            for a in (0.27, 0.73):
                line(ax, [(x0 + pw * a, y0 + 16), (x0 + pw * a, y0 + ph - 12)], MUTED, 1.0, ls=(0, (2, 3)), z=4)
            lw = ((7, 7), (3.4, 9), (9, 3.4))[k]
            sand_arrow(ax, [(x0 + pw * 0.17, ys + 50), (x0 + pw * 0.17 + 92, ys + 50)], lw=lw[0], size=16 + 1.6 * lw[0])
            sand_arrow(ax, [(x0 + pw * 0.64, ys + 50), (x0 + pw * 0.64 + 92, ys + 50)], lw=lw[1], size=16 + 1.6 * lw[1])
        rect(ax, x0, y0, pw, ph, 'none', GRID, 1.1, z=12)
        text(ax, x0, y0 + ph + 16, t['s_3'][k][0], 10.2, weight='bold')
        text(ax, x0 + 170, y0 + ph + 16, t['s_3'][k][1], 9.8)
    # (b)
    y1 = 410
    text(ax, 48, y1, t['s_b'], 10.5, weight='bold')
    pa = plot_axes(fig, 126, y1 + 44, 800, 470)
    x = np.linspace(0, 4, 500)
    for k, yr in enumerate((1, 3, 10)):
        y = groin(x * 1000, yr)
        col, lw = ('#9db9dd', '#5f92d6', BLUE)[k], (2.0, 2.2, 2.6)[k]
        pa.plot(-x, y, color=col, lw=lw, zorder=5)
        pa.plot(x, -y, color=col, lw=lw, zorder=5)
        pa.text(-0.07, y[0] + 9, t['s_yr'][k] + '  %.0f m' % y[0], fontsize=9.2, weight='bold', color=INK, ha='right', va='bottom', zorder=9,
                bbox=dict(fc=WHITE, ec='none', pad=0.6, alpha=0.85))
    pa.axhline(0, color=MUTED, lw=1.2, ls=(0, (4, 4)), zorder=3)
    pa.plot([0, 0], [-190, 232], color=INK, lw=4, zorder=7)
    pa.text(0.08, 226, t['s_gr'], fontsize=9.6, weight='bold', color=INK, ha='left', va='center')
    pa.text(-3.9, 150, t['s_up'], fontsize=9.8, color=INK, ha='left', va='center')
    pa.text(1.1, -150, t['s_dn'], fontsize=9.8, color=INK, ha='left', va='center')
    pa.annotate('', (2.9, 108), (1.1, 108), arrowprops=dict(arrowstyle='-|>', color=SOIL_EDGE, lw=4, mutation_scale=22))
    pa.text(2.0, 128, t['s_dir'], fontsize=9.6, color=INK, ha='center', va='bottom')
    pa.set(xlim=(-4, 4), ylim=(-200, 250), xlabel=t['s_bx'], ylabel=t['s_by'])
    pa.set_yticks([-200, -100, 0, 100, 200]); pa.set_xticks([-4, -2, 0, 2, 4]); pa.set_xticklabels(['4', '2', '0', '2', '4'])
    pa.xaxis.label.set_size(9.5); pa.yaxis.label.set_size(9.5)
    quiet(pa, 'y')
    # (c)
    text(ax, 990, y1, t['s_c'], 10.5, weight='bold')
    pw, ph = 462, 196
    for k in range(2):
        x0, y0 = 990, y1 + 40 + k * (ph + 92)
        ys = y0 + 62
        with Clipped(ax, x0, y0, pw, ph):
            rect(ax, x0, y0, pw, ph, SEA, z=0)
            crests(ax, x0, x0 + pw, y0 + 20, y0 + ph + 10, (12, 58)[k], 30, z=1, lw=1.4)
            u = np.linspace(0, 1, 260)
            start = 34 * np.exp(-((u - 0.44) / 0.10) ** 2)
            if k == 0:
                mid, end = 21 * np.exp(-((u - 0.45) / 0.16) ** 2), 10 * np.exp(-((u - 0.46) / 0.26) ** 2)
                shapes = [[(x0 + pw * a, ys + b) for a, b in zip(u, s)] for s in (start, mid, end)]
            else:
                def spit(hh, lean, wd):
                    v = np.linspace(0, 1, 260)
                    s = np.sin(np.pi * v) ** 1.5
                    return [(x0 + pw * a + lean * b, ys + hh * b) for a, b in zip(v, np.exp(-((v - 0.42) / wd) ** 2))]
                shapes = [[(x0 + pw * a, ys + b) for a, b in zip(u, start)], spit(56, 34, 0.085), spit(84, 84, 0.075)]
            poly(ax, shapes[2] + [(x0 + pw, y0), (x0, y0)], SAND, z=2)
            line(ax, shapes[2], SOIL_EDGE, 2.0, z=6)
            line(ax, shapes[0], MUTED, 1.4, ls=(0, (4, 4)), z=7)
            wave_arrow(ax, x0 + 34, y0 + ph - 14, (12, 58)[k], 78, lw=3.2, size=18)
        rect(ax, x0, y0, pw, ph, 'none', GRID, 1.1, z=12)
        text(ax, x0, y0 + ph + 12, t['s_c2'][k][0], 10, weight='bold')
        text(ax, x0, y0 + ph + 42, t['s_c2'][k][1], 9.6)
    return fig


# ---------------------------------------------------------------- 5. storm and calm profiles
def build_profile(lang):
    t = T[lang]
    fig, ax = canvas(960, W)
    title(ax, t['p_title'], t['p_sub'])
    text(ax, 48, 126, t['p_a'], 10.5, weight='bold')
    x0, y0, w, h = 48, 162, 1404, 350
    sea = y0 + 150
    calm = smooth([(x0, y0 + 332), (x0 + 420, y0 + 286), (x0 + 760, y0 + 226), (x0 + 960, y0 + 170), (x0 + 1050, y0 + 108), (x0 + 1090, y0 + 96),
                   (x0 + 1240, y0 + 102), (x0 + 1300, y0 + 74), (x0 + w, y0 + 64)], 900)
    storm = smooth([(x0, y0 + 332), (x0 + 330, y0 + 296), (x0 + 520, y0 + 222), (x0 + 640, y0 + 246), (x0 + 800, y0 + 232), (x0 + 1100, y0 + 158),
                    (x0 + 1232, y0 + 128), (x0 + 1294, y0 + 78), (x0 + w, y0 + 64)], 900)
    with Clipped(ax, x0, y0, w, h):
        rect(ax, x0, y0, w, h, WHITE, z=0)
        low = np.maximum(calm[:, 1], storm[:, 1])
        poly(ax, [(x0, sea), (x0 + w, sea), (x0 + w, y0 + h), (x0, y0 + h)], SEA, z=1)
        poly(ax, list(zip(calm[:, 0], low)) + [(x0 + w, y0 + h), (x0, y0 + h)], SAND, z=3)
        a = storm[:, 1] < calm[:, 1]
        for lab in (a, ~a):
            i = np.flatnonzero(lab)
            for seg in np.split(i, np.flatnonzero(np.diff(i) > 1) + 1):
                if len(seg) > 4:
                    poly(ax, list(calm[seg]) + list(storm[seg][::-1]), DEPOSIT if lab is a else '#f7ede0', z=4)
        line(ax, calm, SOIL_EDGE, 2.0, ls=(0, (6, 4)), z=6)
        line(ax, storm, INK, 2.2, z=7)
        line(ax, [(x0, sea), (x0 + 1050, sea)], BLUE, 1.6, z=5)
        arrow(ax, [(x0 + 860, y0 + 204), (x0 + 600, y0 + 210)], BLUE, 3.0, size=18, z=10)
        arrow(ax, [(x0 + 120, y0 + 232), (x0 + 380, y0 + 214)], BLUE, 3.0, size=18, z=10)
    rect(ax, x0, y0, w, h, 'none', GRID, 1.1, z=12)
    text(ax, x0 + 1096, y0 + 40, t['p_berm'], 9.4, ha='center', va='center')
    line(ax, [(x0 + 1096, y0 + 54), (x0 + 1100, y0 + 92)], MUTED, 1.0, z=9)
    text(ax, x0 + 520, y0 + 316, t['p_bar'], 9.4, ha='center', va='center')
    line(ax, [(x0 + 520, y0 + 302), (x0 + 520, y0 + 250)], MUTED, 1.0, z=9)
    text(ax, x0 + 530, y0 + 176, t['p_off'], 9.4, va='center')
    text(ax, x0 + 40, y0 + 188, t['p_on'], 9.4, va='center')
    line(ax, [(x0 + 24, y0 + 30), (x0 + 74, y0 + 30)], SOIL_EDGE, 2.0, ls=(0, (6, 4)), z=9)
    text(ax, x0 + 88, y0 + 30, t['p_1'], 9.8, va='center')
    line(ax, [(x0 + 24, y0 + 64), (x0 + 74, y0 + 64)], INK, 2.2, z=9)
    text(ax, x0 + 88, y0 + 64, t['p_2'], 9.8, va='center')
    # (b)
    y1 = 548
    text(ax, 48, y1, t['p_b'], 10.5, weight='bold')
    pa = plot_axes(fig, 122, y1 + 46, 1180, 288)
    x = np.linspace(0, 500, 500)
    for k, d in enumerate((2e-4, 5e-4, 1e-3)):
        y = dean_a(d) * x ** (2 / 3)
        pa.plot(x, y, color=SOIL_EDGE, lw=(2.8, 2.0, 1.5)[k], zorder=5)
        pa.text(505, y[-1], t['p_d'][k], fontsize=9.6, weight='bold', color=INK, va='center')
    pa.axhline(closure_depth(3, 10), color=BLUE, lw=1.4, ls=(0, (5, 4)), zorder=4)
    pa.text(6, 9.75, t['p_close'], fontsize=9.2, color=INK, va='top')
    pa.annotate('', (18, closure_depth(3, 10) + 0.15), (18, 9.55), arrowprops=dict(arrowstyle='-', color=MUTED, lw=1.0))
    pa.set(xlim=(0, 500), ylim=(12, 0), xlabel=t['p_bx'], ylabel=t['p_by'])
    pa.set_xticks([0, 100, 200, 300, 400, 500]); pa.set_yticks([0, 2, 4, 6, 8, 10, 12])
    pa.xaxis.label.set_size(9.5); pa.yaxis.label.set_size(9.5)
    quiet(pa, 'y')
    return fig


# ---------------------------------------------------------------- 6. river mouths and deltas
def river(ax, pts, w, mouth=9, z=7):
    """River line with banks; the water runs `mouth` pixels past the banks so that the river opens into the sea."""
    p = np.asarray(pts, float)
    d = (p[-1] - p[-2]) / np.hypot(*(p[-1] - p[-2]))
    for q, wd, c, k in ((np.vstack([p[:-1], p[-1] - 2 * d]), w + 3.2, SOIL_EDGE, z), (np.vstack([p[:-1], p[-1] + mouth * d]), w, '#b9d2ef', z + 1)):
        n = np.zeros_like(q)
        t = np.gradient(q, axis=0)
        n[:, 0], n[:, 1] = -t[:, 1], t[:, 0]
        n /= np.hypot(n[:, 0], n[:, 1])[:, None]
        poly(ax, np.vstack([q + n * wd / 2, (q - n * wd / 2)[::-1]]), c, z=k)


def build_delta(lang):
    t = T[lang]
    fig, ax = canvas(1020, W)
    title(ax, t['d_title'], t['d_sub'])
    pw, ph, gap = 452, 264, 24
    dash = (0, (4, 3))
    for row, (head, items, y) in enumerate(((t['d_a'], t['d_1'], 126), (t['d_b'], t['d_2'], 574))):
        text(ax, 48, y, head, 10.5, weight='bold')
        for k in range(3):
            x0, y0 = 48 + k * (pw + gap), y + 36
            cx, ys = x0 + pw / 2, y0 + 74
            P = lambda *pts: [(cx + a, ys + b) for a, b in pts]
            with Clipped(ax, x0, y0, pw, ph):
                rect(ax, x0, y0, pw, ph, SEA, z=0)
                if row == 0:
                    for q, c in ((1.0, '#c9cfd2'), (0.62, '#b9bdbb')):
                        r = np.linspace(0, 1, 60)
                        half = 17 + (150 * q) * r ** 0.8
                        poly(ax, list(zip(cx - half, ys + 192 * r)) + list(zip(cx + half, ys + 192 * r))[::-1], c, z=1, alpha=0.75)
                    rect(ax, x0, y0, pw, 74, FIELD, z=3)
                    line(ax, [(x0, ys), (x0 + pw, ys)], SOIL_EDGE, 1.5, z=4)
                    rect(ax, cx - 17, y0, 34, 78, '#b9d2ef', z=5)
                    for q in (-1, 1):
                        line(ax, [(cx + q * 17, y0), (cx + q * 17, ys)], SOIL_EDGE, 1.3, z=6)
                    arrow(ax, [(cx, y0 + 12), (cx, y0 + 58)], BLUE, 3.4, size=18, z=10)
                    if k == 0:
                        for q in (-1, 0, 1):
                            arrow(ax, P((q * 16, 12), (q * 74, 112)), BLUE, 2.4, size=15, z=10)
                        for i in range(26):
                            r = 18 + 74 * ((i * 0.618) % 1)
                            a = math.radians(38 + 104 * ((i * 0.755 + .2) % 1))
                            grain(ax, cx + r * math.cos(a), ys + 10 + r * math.sin(a), 3.6, z=7)
                        text(ax, cx + 62, ys + 30, t['d_sand'], 9.4, va='center')
                        text(ax, cx + 118, ys + 166, t['d_mud'], 9.4, va='center')
                    elif k == 1:
                        ax.add_patch(Ellipse((cx, ys + 90), 118, 78, facecolor=DEPOSIT, edgecolor=SOIL_EDGE, linewidth=1.2, linestyle=dash, zorder=6))
                        for q in (-1, 1):
                            arrow(ax, P((q * 14, 12), (q * 92, 112)), BLUE, 2.8, size=16, z=10)
                    else:
                        r = np.linspace(0, 1, 60)
                        half = 47 * np.sin(np.pi * r ** 1.25) ** 0.75
                        yy = ys + 34 + 84 * r
                        poly(ax, list(zip(cx - half, yy)) + list(zip(cx + half, yy))[::-1], SAND, SOIL_EDGE, 1.4, z=7)
                        half = 26 * np.sin(np.pi * r ** 1.25) ** 0.75
                        yy = ys + 54 + 48 * r
                        poly(ax, list(zip(cx - half, yy)) + list(zip(cx + half, yy))[::-1], FIELD, z=8)
                        for q in (-1, 1):
                            line(ax, P((q * 10, 10), (q * 44, 40), (q * 64, 72)), BLUE, 2.8, z=9)
                            arrow(ax, P((q * 64, 72), (q * 78, 112)), BLUE, 2.8, size=16, z=10)
                            ax.add_patch(Ellipse((cx + q * 88, ys + 150), 62, 36, facecolor=DEPOSIT, edgecolor=SOIL_EDGE, linewidth=1.1, linestyle=dash, zorder=6))
                            for f in (-1, 1):
                                arrow(ax, P((q * 88 + f * 12, 122), (q * 88 + f * 46, 160)), BLUE, 1.8, size=12, z=10)
                else:
                    ys = y0 + 88
                    if k < 2:
                        a = np.linspace(-pw / 2, pw / 2, 500)
                        g = lambda c, wd: np.exp(-((a - c) / wd) ** 2)
                        if k == 0:
                            b = np.max([70 * g(-84, 30), 142 * g(0, 32), 92 * g(82, 30), 34 * g(0, 110)], axis=0)
                            b = np.convolve(np.pad(b, 14, mode='edge'), np.ones(29) / 29, mode='valid')
                        else:
                            b = 96 * np.cos(np.pi / 2 * np.clip(np.abs(a) / 205, 0, 1)) ** 1.6
                        body = np.column_stack([cx + a, ys + b])
                        poly(ax, list(body) + [(x0 + pw, y0), (x0, y0)], SAND, z=3)
                        poly(ax, [(px, ys - 22 + 0.74 * (py - ys)) for px, py in body] + [(x0 + pw, y0), (x0, y0)], FIELD, z=4)
                        line(ax, body, SOIL_EDGE, 1.6, z=6)
                        tip = lambda c: float(np.interp(c, a, b))
                        if k == 0:
                            river(ax, P((0, -100), (0, -8)), 13)
                            for c in (-84, 82):
                                river(ax, P((0, -8), (0.45 * c, 14), (0.86 * c, 0.55 * tip(c)), (c, tip(c))), 8)
                                arrow(ax, P((c * 1.02, tip(c) + 8), (c * 1.16, tip(c) + 40)), SOIL_EDGE, 2.8, size=14, z=11)
                            river(ax, P((0, -8), (0, tip(0))), 10)
                            arrow(ax, P((0, tip(0) + 6), (0, tip(0) + 34)), SOIL_EDGE, 2.8, size=14, z=11)
                        else:
                            river(ax, P((0, -100), (0, tip(0))), 13)
                            for q in (-1, 1):
                                sand_arrow(ax, P((q * 30, 112), (q * 150, 62)), lw=3.4, size=17)
                            for q in (134, 150, 166):
                                line(ax, [(x0 + 30, ys + q), (x0 + pw - 30, ys + q)], '#8fb4e3', 1.8, z=2)
                            arrow(ax, [(x0 + 60, ys + 170), (x0 + 60, ys + 104)], BLUE, 3.0, size=18, z=10)
                            text(ax, x0 + 76, ys + 114, t['d_wave'], 9.4, va='center')
                    else:
                        r = np.linspace(0, 1, 120)
                        half = 14 + 128 * r ** 2.2
                        yv = y0 + (ph - 40) * r
                        for q in (-1, 1):
                            poly(ax, list(zip(cx + q * half, yv)) + [(cx + q * half[-1] + q * 6, y0 + ph - 36), (cx + q * pw, y0 + ph - 36), (cx + q * pw, y0)], SAND, SOIL_EDGE, 1.4, z=3)
                            poly(ax, list(zip(cx + q * (half + 24), yv)) + [(cx + q * pw, y0 + ph - 40), (cx + q * pw, y0)], FIELD, z=4)
                        for a, b, l in ((-52, 176, 74), (0, 150, 92), (50, 180, 70), (-22, 224, 50), (30, 232, 46)):
                            ax.add_patch(Ellipse((cx + a, y0 + b), 15, l, facecolor=DEPOSIT, edgecolor=SOIL_EDGE, linewidth=1.1, zorder=6))
                        ax.annotate('', (cx + 84, y0 + 158), (cx + 84, y0 + 250), arrowprops=dict(arrowstyle='<|-|>', color=BLUE, lw=3.0, mutation_scale=17), zorder=10)
                        text(ax, cx + 100, y0 + 242, t['d_tide'], 9.4, va='center')
                        arrow(ax, [(cx, y0 + 10), (cx, y0 + 62)], BLUE, 2.6, size=15, z=10)
            rect(ax, x0, y0, pw, ph, 'none', GRID, 1.1, z=12)
            text(ax, x0, y0 + ph + 12, items[k][0], 10.2, weight='bold')
            kblock(ax, x0, y0 + ph + 42, items[k][1], pw, 9.4)
    return fig


# ---------------------------------------------------------------- 7. tsunami
def build_tsunami(lang):
    t = T[lang]
    fig, ax = canvas(930, W)
    title(ax, t['t_title'], t['t_sub'])
    w, h = 1404, 196
    for k in range(3):
        x0, y0 = 48, 122 + k * (h + 74)
        text(ax, x0 + 34, y0 + 14, t['t_3'][k][0], 10.5, weight='bold', va='center')
        badge(ax, x0 + 14, y0 + 14, str(k + 1), INK)
        text(ax, x0 + (190 if lang == 'ja' else 220), y0 + 14, t['t_3'][k][1], 9.8, va='center')
        y0 += 34
        P = lambda pts: [(x0 + a, y0 + b) for a, b in pts]
        before = smooth(P([(0, 172), (300, 134), (400, 104), (470, 98), (520, 52), (580, 50), (640, 100), (760, 108), (1404, 84)]), 900)
        after = smooth(P([(0, 172), (260, 142), (380, 122), (470, 112), (530, 84), (590, 82), (640, 108), (760, 111), (1404, 84)]), 900)
        last = smooth(P([(0, 168), (200, 150), (330, 142), (440, 122), (530, 92), (590, 86), (640, 108), (760, 111), (1404, 84)]), 900)
        g = (before, after, last)[k]
        x = g[:, 0] - x0
        with Clipped(ax, x0, y0, w, h):
            rect(ax, x0, y0, w, h, WHITE, z=0)
            if k == 0:
                end = 850
                q = np.clip((x - 640) / (end - 640), 0, 1)
                top = np.where(x < 640, 34, g[:, 1] - y0 - 66 * (1 - q) ** 0.42)
            elif k == 1:
                top = 58 + 21 * np.clip((x - 640) / 640, 0, 1)
                end = 1290
            else:
                top = np.where(x < 640, 112 - 30 * np.clip((x - 380) / 220, 0, 1), 82 + 12 * np.clip((x - 640) / 60, 0, 1) - 4 * np.clip((x - 700) / 500, 0, 1))
                end = 1230
            use = (x <= end) & (y0 + top < g[:, 1])
            for seg in np.split(np.flatnonzero(use), np.flatnonzero(np.diff(np.flatnonzero(use)) > 1) + 1):
                if len(seg) > 3:
                    poly(ax, [(x0 + x[i], y0 + top[i]) for i in seg] + [tuple(g[i]) for i in seg[::-1]], '#bcd3ee', z=2)
                    line(ax, [(x0 + x[i], y0 + top[i]) for i in seg], BLUE, 2.0, z=5)
            poly(ax, list(g) + [(x0 + w, y0 + h), (x0, y0 + h)], SAND, z=3)
            line(ax, g, SOIL_EDGE, 1.8, z=6)
            if k:
                line(ax, [q for q in before if q[0] < x0 + 680], MUTED, 1.4, ls=(0, (2, 3)), z=7)
                th = 13 * np.clip(1 - (x - 640) / 490, 0, 1) ** 0.8 * np.clip((x - 640) / 40, 0, 1)
                i = np.flatnonzero(th > 0)
                poly(ax, [(x0 + x[j], g[j, 1] - th[j]) for j in i] + [tuple(g[j]) for j in i[::-1]], '#b08d57', SOIL_EDGE, 1.0, z=8)
            rng = 34 if k == 0 else (26 if k == 1 else 22)
            for i in range(rng):
                a = (380 + 440 * ((i * 0.618) % 1)) if k == 0 else ((640 + 520 * ((i * 0.618) % 1)) if k == 1 else (90 + 330 * ((i * 0.618) % 1)))
                gy = np.interp(x0 + a, g[:, 0], g[:, 1])
                ty = y0 + np.interp(a, x, top)
                if gy - ty > 12:
                    grain(ax, x0 + a, gy - 6 - (gy - ty - 12) * (0.75 if k == 0 else 0.55) * ((i * 0.755) % 1), 3.2, z=9)
            if k == 0:
                for a, b in ((150, 74), (330, 62), (690, 74)):
                    arrow(ax, P([(a, b), (a + 110, b)]), BLUE, 3.4, size=20, z=11)
            elif k == 1:
                arrow(ax, P([(420, 76), (500, 76)]), BLUE, 2.6, size=16, z=11)
                arrow(ax, P([(960, 80), (1030, 80)]), BLUE, 2.0, size=14, z=11)
            else:
                for a, b in ((470, 99), (250, 124)):
                    arrow(ax, P([(a, b), (a - 100, b + 9)]), BLUE, 3.0, size=18, z=11)
        rect(ax, x0, y0, w, h, 'none', GRID, 1.1, z=12)
        if k == 0:
            text(ax, x0 + 550, y0 + 22, t['t_dune'], 9.4, ha='center', va='center')
        if k == 1:
            text(ax, x0 + 1290, y0 + 40, t['t_edge'], 9.4, ha='center', va='center')
            line(ax, [(x0 + 1290, y0 + 52), (x0 + 1288, y0 + 82)], MUTED, 1.0, z=11)
        if k == 2:
            text(ax, x0 + 820, y0 + 48, t['t_sand'], 9.4, ha='center', va='center')
            line(ax, [(x0 + 820, y0 + 60), (x0 + 806, y0 + 100)], MUTED, 1.0, z=11)
    return fig


# ---------------------------------------------------------------- 8. routes in ENCflow
def build_step(lang):
    t = T[lang]
    fig, ax = canvas(960, W)
    title(ax, t['e_title'], t['e_sub'])
    cw, ch, gx, gy = 300, 196, 34, 58
    xs = [48 + k * (cw + gx) for k in range(3)]
    for k in range(3):
        text(ax, xs[k] + cw / 2, 130, t['e_head'][k], 10, ha='center', va='center', color=MUTED)
    bx, bw = 48 + 3 * (cw + gx) + 10, 392
    text(ax, bx + bw / 2, 130, t['e_head'][3], 10, ha='center', va='center', color=MUTED)
    for r, (name, flag, cells) in enumerate(t['e_rows']):
        y = 160 + r * (ch + gy)
        text(ax, 48, y + 14, name, 10.8, weight='bold', va='center')
        text(ax, 48 + (300 if lang == 'ja' else 380), y + 14, flag, 9.4, va='center', color=MUTED)
        y += 34
        for k in range(3):
            rect(ax, xs[k], y, cw, ch - 22, WHITE, GRID, 1.3, z=0)
            kblock(ax, xs[k] + 128, y + 26, cells[k], cw - 132, 9.4)
            ix, iy = xs[k] + 14, y + 30
            with Clipped(ax, ix, iy, 100, 108):
                rect(ax, ix, iy, 100, 108, '#f3f6fa', z=1)
                if k == 0 and r < 2:
                    crests(ax, ix, ix + 100, iy, iy + 108, 20, 20, z=3, lw=1.8)
                    wave_arrow(ax, ix + 36, iy + 94, 20, 76, lw=3.0, size=17)
                elif k == 0:
                    poly(ax, [(ix, iy), (ix + 100, iy), (ix + 100, iy + 50), (ix, iy + 50)], FIELD, z=2)
                    rect(ax, ix, iy + 50, 100, 60, SEA, z=2)
                    line(ax, [(ix + 50, iy), (ix + 50, iy + 56)], SOIL_EDGE, 12, z=3)
                    line(ax, [(ix + 50, iy), (ix + 50, iy + 56)], '#b9d2ef', 9, z=4)
                    arrow(ax, [(ix + 50, iy + 8), (ix + 50, iy + 80)], BLUE, 2.8, size=16, z=6)
                elif k == 1:
                    rect(ax, ix, iy, 100, 108, SEA, z=2)
                    u = np.linspace(0, 1, 60)
                    sh = [(ix + 100 * a, iy + 40 + 12 * math.sin(5.2 * a)) for a in u]
                    poly(ax, sh + [(ix + 100, iy), (ix, iy)], SAND, z=3)
                    line(ax, sh, SOIL_EDGE, 1.6, z=5)
                    if r == 0:
                        for a in (0.22, 0.52, 0.82):
                            px, py = ix + 100 * a, iy + 40 + 12 * math.sin(5.2 * a)
                            s = 12 * 5.2 / 100 * math.cos(5.2 * a)
                            n = math.hypot(1, s)
                            arrow(ax, [(px, py), (px - 34 * s / n, py + 34 / n)], INK, 1.8, size=12, z=8)
                    elif r == 1:
                        for q in range(4):
                            line(ax, [(ix + 100 * a, iy + 58 + 14 * q + 12 * math.sin(5.2 * a) * (1 - q / 4) - 14 * a * q / 3) for a in u], '#8fb4e3', 2.6 - 0.5 * (3 - q) * 0.4, z=4)
                        arrow(ax, [(ix + 14, iy + 64), (ix + 84, iy + 54)], BLUE, 3.2, size=17, z=8)
                    else:
                        for a, b in ((20, 62), (20, 84)):
                            arrow(ax, [(ix + a, iy + b), (ix + a + 62, iy + b)], BLUE, 2.8, size=16, z=8)
                else:
                    rect(ax, ix, iy, 100, 108, SEA, z=2)
                    if r:
                        rect(ax, ix, iy + 80, 100, 30, SAND, z=3)
                        line(ax, [(ix, iy + 80), (ix + 100, iy + 80)], SOIL_EDGE, 1.5, z=5)
                    n = (0, 10, 13)[r]
                    if r == 0:
                        rect(ax, ix, iy, 100, 108, SEA, z=4)
                        rect(ax, ix, iy, 100, 38, SAND, z=5)
                        rect(ax, ix, iy + 38, 100, 32, SHOAL, z=5)
                        line(ax, [(ix, iy + 38), (ix + 100, iy + 38)], SOIL_EDGE, 1.6, z=6)
                        sand_arrow(ax, [(ix + 14, iy + 55), (ix + 86, iy + 55)], lw=5, size=20)
                    else:
                        for i in range(8):
                            grain(ax, ix + 8 + 12 * i, iy + 76, 4, z=6)
                        for i in range(n):
                            grain(ax, ix + 8 + 84 * ((i * 0.618) % 1), iy + 66 - 46 * ((i * 0.755 + .2) % 1), 3.6, z=7)
                        if r == 1:
                            ripple(ax, ix, ix + 100, iy + 12, 6, 50, z=6)
                        arrow(ax, [(ix + 16, iy + 46), (ix + 84, iy + 46)], SOIL_EDGE, 3.0, size=16, z=9)
            rect(ax, ix, iy, 100, 108, 'none', RULE, 1.0, z=12)
            if k < 2:
                arrow(ax, [(xs[k] + cw + 4, y + 86), (xs[k + 1] - 4, y + 86)], INK, 2.0, size=13, z=9)
            else:
                arrow(ax, [(xs[k] + cw + 4, y + 86), (bx - 4, y + 86)], INK, 2.0, size=13, z=9)
    y, hh = 194, 3 * ch + 2 * gy - 22 - 34 + 34
    rect(ax, bx, y, bw, hh, WHITE, GRID, 1.3, z=0)
    ix, iy, iw, ih = bx + 26, y + (hh - 264 - 90) / 2, bw - 52, 264
    with Clipped(ax, ix, iy, iw, ih):
        rect(ax, ix, iy, iw, ih, '#f3f6fa', z=1)
        old = smooth([(ix, iy + 172), (ix + iw * 0.36, iy + 160), (ix + iw * 0.7, iy + 140), (ix + iw, iy + 96)], 200)
        new = smooth([(ix, iy + 172), (ix + iw * 0.3, iy + 128), (ix + iw * 0.55, iy + 146), (ix + iw * 0.8, iy + 150), (ix + iw, iy + 96)], 200)
        poly(ax, [(ix, iy + 84), (ix + iw, iy + 84)] + list(new[::-1]), SEA, z=2)
        line(ax, [(ix, iy + 84), (ix + iw * 0.985, iy + 84)], BLUE, 1.8, z=5)
        poly(ax, list(new) + [(ix + iw, iy + ih), (ix, iy + ih)], SAND, z=3)
        up = new[:, 1] < old[:, 1]
        poly(ax, list(new[up]) + list(old[up][::-1]), DEPOSIT, z=4)
        line(ax, old, MUTED, 1.5, ls=(0, (4, 4)), z=6)
        line(ax, new, SOIL_EDGE, 2.0, z=7)
        arrow(ax, [(ix + iw * 0.27, iy + 176), (ix + iw * 0.27, iy + 136)], SOIL_EDGE, 3.0, size=16, z=9)
        arrow(ax, [(ix + iw * 0.80, iy + 116), (ix + iw * 0.80, iy + 158)], SOIL_EDGE, 3.0, size=16, z=9)
    rect(ax, ix, iy, iw, ih, 'none', RULE, 1.0, z=12)
    kblock(ax, bx + 26, iy + ih + 26, t['e_bed'], bw - 50, 9.8)
    by = y + hh + 34
    line(ax, [(bx + bw / 2, y + hh + 3), (bx + bw / 2, by), (48 + cw / 2 + cw + gx, by)], INK, 2.0, z=9)
    arrow(ax, [(48 + cw / 2 + cw + gx, by), (48 + cw / 2 + cw + gx, by - 32)], INK, 2.0, size=13, z=9)
    text(ax, (bx + bw / 2 + 48 + cw / 2 + cw + gx) / 2, by + 20, t['e_back'], 9.6, ha='center', va='center')
    return fig


FIGS = [('coastsed_overview', build_overview), ('coastsed_waves', build_waves), ('coastsed_longshore', build_longshore), ('coastsed_shoreline', build_shoreline),
        ('coastsed_profile', build_profile), ('coastsed_delta', build_delta), ('coastsed_tsunami', build_tsunami), ('coastsed_step', build_step)]


def draw(lang):
    return draw_all(FIGS, lang)


if __name__ == '__main__':
    for per in (6, 8, 10, 12):
        print('period %d s: deep-water wavelength %.0f m, half of it %.0f m' % (per, G * per ** 2 / (2 * math.pi), G * per ** 2 / (4 * math.pi)))
    for h0, per in ((0.5, 5), (1, 8), (3, 10)):
        print('H0 %.1f m, T %d s:' % (h0, per), ', '.join('%g mm moves in less than %.0f m' % (1000 * d, depth_of_motion(h0, per, d)) for d in (2e-4, 5e-4, 2e-2)),
              '; bed speed at 10 m %.2f, at 5 m %.2f m/s' % tuple(float(bed_speed(h0, per, np.array([z]))[0]) for z in (10, 5)))
    a = np.linspace(0, 90, 9001)
    q = cerc(1, 8, a)
    print('CERC: largest at %.1f deg' % a[np.argmax(q)])
    for h0, ang in ((0.5, 10), (1, 5), (1, 10), (2, 10)):
        v = float(cerc(h0, 8, ang)) * 86400
        print('  H0 %.1f m, T 8 s, %d deg: %.0f m3/day = %.0f x 10^4 m3/yr; breaks in %.1f m' % (h0, ang, v, v * 365 / 1e4, breaker_height(h0, 8) / 0.78))
    print('  twice the height: %.1f times' % 2 ** 2.4)
    print('groin (200,000 m3/yr, 5 deg, 8 m):', ', '.join('%d yr %.0f m' % (y, float(groin(np.array([0.0]), y)[0])) for y in (1, 3, 10)))
    for d in (2e-4, 5e-4, 1e-3):
        print('grain %g mm: settling %.1f cm/s, A %.3f, depth 100 m off %.1f m, distance to 5 m deep %.0f m' % (1000 * d, 100 * rubey(d), dean_a(d), dean_a(d) * 100 ** (2 / 3), (5 / dean_a(d)) ** 1.5))
    for h, per in ((3, 10), (6, 11)):
        print('closure depth for %.0f m, %d s: %.1f m' % (h, per, closure_depth(h, per)))
