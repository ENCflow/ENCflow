"""coastwave_*: figures for docs/users_guide/coastal_waves.md (ja/en), the primer on waves and currents along the coast.

Nine figures, no ENCflow output: (1) the kinds of sea waves sorted by period, (2) how the water moves under deep-water, intermediate
and long waves, (3) wave speed against depth and the map of the three classes, (4) what happens to wind waves near the shore,
(5) the mean level and the currents driven by breaking waves, (6) tsunami, storm surge and the seiche of a bay, (7) what meets at a
river mouth, (8) two effects that do not add up, (9) how ENCflow couples long and short waves.
The curves are the formulas quoted in the page: linear waves, the surf-zone balance of fig_wavefield.beach_profile, Green's law, the
steady backwater equation of a wide river, and the conservation of wave action on a current.  The crests of (4) are lines of equal
phase of the eikonal equation on a made-up sea bed.

Regenerate only this page with make_guide_figs.py coastal_waves.
`python3 fig_coastal_waves.py` prints the estimates quoted in the page.
"""
import math
import numpy as np
from matplotlib.patches import Ellipse
from _primer import (W, GRID, WHITE, SOIL_EDGE, BLUE, ORANGE, INK, MUTED, RULE, canvas, plot_axes, text, line,
                     arrow, kblock, title, quiet, poly, rect, badge, dim, ripple, draw_all)
from fig_river_banks import Clipped
from fig_debris_flow import house
from fig_coastal_sediment import SAND, FIELD, SEA, SHOAL, smooth, ring, wavenumber, shoaled, breaker_height
from fig_wavefield import beach_profile

G = 9.81
DEEPSEA, CREST, RIVER = '#c3d8ef', '#8fb4e3', '#b9d2ef'
SHORT, LONG, MIDDLE = '#fbe3d6', '#d5e5f6', '#f3f1ec'     # tints of the three classes: deep-water, long, intermediate
HOUR = 3600.0

T = {
    'ja': {
        # 1 spectrum
        's_title': '海の波は、周期で分かれる',
        's_sub': '橙は、海面に近いほど大きく動く短い波。青は、底から海面まで動く長い波(長波)。区分と波長は、水深 10 m の海での値。',
        's_head': ['波の種類と、起こすもの', '波長(水深 10 m)'],
        's_rows': [('風波', 'その場の風', 1, 10, '2〜90 m'), ('うねり', '遠くの嵐', 8, 20, '70〜190 m'),
                   ('長周期波', '風の波の、群れの強弱', 30, 300, '0.3〜3 km'), ('湾や港の揺れ', '気圧の変化、津波など', 300, 5400, '3〜50 km'),
                   ('津波', '海底の動き、地すべり', 300, 3600, '3〜40 km'), ('高潮', '台風の、低い気圧と強い風', 3 * HOUR, 24 * HOUR, '100〜900 km'),
                   ('潮汐', '月と太陽の引力', 12.42 * HOUR, 24.84 * HOUR, '440〜890 km')],
        's_ticks': ['1 秒', '10 秒', '1 分', '10 分', '1 時間', '1 日'], 's_split': '約 20 秒。ここから右は長波',
        # 2 orbits
        'o_title': '深い海では輪を描き、浅い海では行ったり来たりする',
        'o_sub': '左から右へ進む波の断面。輪は、水の粒が 1 周期に動く道すじ(波の線形理論の形。波の高さは誇張)。',
        'o_p': [('深海波', '水深が、波長の 1/2 より深い', '輪は、深いほど小さい。波長の半分の深さでは、海面の 4 %', '速さは、周期だけで決まる', '水深 50 m より深い所'),
                ('浅海波', '水深が、波長の 1/2 から 1/20', '輪は平たくつぶれ、底の水も動く', '速さは、周期と水深で決まる', '水深 50 m から 1.5 m'),
                ('長波', '水深が、波長の 1/20 より浅い', '底から海面まで、同じ幅で行き来する', '速さは、水深だけで決まる', '水深 1.5 m より浅い所')],
        'o_half': '波長の半分', 'o_ex': '周期 8 秒の波なら', 'o_ts': '周期 20 分の津波なら', 'o_no': 'なし', 'o_all': 'すべての海',
        # 3 speed
        'v_title': '浅い所では、水深が波の速さを決める',
        'v_sub': '波の線形理論で計算した値。',
        'v_a': '(a) 水深と、波の進む速さ', 'v_ax': '水深 (m)', 'v_ay': '波の進む速さ (m/s)', 'v_l': '長波の速さ', 'v_t': ['周期 15 秒', '周期 8 秒', '周期 3 秒'],
        'v_m': '点より右は深海波。\n速さは、もう変わらない',
        'v_b': '(b) 周期と水深で分けた、3 つの区分', 'v_bx': '周期', 'v_by': '水深 (m)', 'v_r': ['深海波', '浅海波', '長波'],
        'v_ticks': ['1 秒', '10 秒', '1 分', '10 分', '1 時間', '1 日'], 'v_p': ['周期 8 秒の波', '津波(20 分)', '潮汐'],
        # 4 nearshore
        'n_title': '風の波は、岸の近くで、縮み、曲がり、砕ける',
        'n_sub': '上から見た図。陸は上、海は下。青い細い線は波の峰(周期 8 秒の波を、作った海底の上で計算)、青い矢印は波のエネルギーの道すじ。',
        'n_items': ['浅くなると、波長が縮んで、高くなる(浅水変形)', '岬に集まり、湾の奥では広がる(屈折)', '高さが水深の 8 割ほどになると、砕ける(砕波)',
                    '防波堤の陰へ、弱まりながら回り込む(回折)', '直立の壁で跳ね返り、壁の前で高くなる(反射)', '砕けた波が、岸に沿う流れと、沖へ戻る流れを作る'],
        'n_land': '陸', 'n_sea': '海',
        # 5 surf
        'u_title': '砕けた波は、水位を上げ、流れを作る',
        'u_sub': '(a)・(b) は、勾配 1/50 の浜に、高さ 3 m・周期 10 秒の嵐の波(水深 12 m で)が来るときの試算。(c)〜(e) は模式図。',
        'u_a': '(a) 波の高さ', 'u_b': '(b) 平均の水位', 'u_x': '汀線からの距離 (m)。右が陸', 'u_ya': '波高 (m)', 'u_yb': '水位 (m)', 'u_brk': '砕け始める',
        'u_down': '少し下がる', 'u_up': '波打ち際で 0.43 m 上がる', 'u_nb': '砕けないとしたら',
        'u_p': [('(c) 沿岸流', '斜めに来る波が、岸に\n沿って押す'), ('(d) 離岸流', '砂州の切れ目から、\n沖へ集まって戻る'), ('(e) 戻り流れ', '波が海面の近くで運んだ水が、\n底の近くを沖へ戻る')],
        'u_bar': '砂州', 'u_beach': '浜',
        # 6 long
        'l_title': '長い波は、海の全体を動かす',
        'l_sub': '(a) の値は、周期 20 分・水深 4000 m で高さ 1 m の津波を、長波の式で計算したもの(高さは、幅が変わらず、失うエネルギーもない場合)。',
        'l_a': '(a) 津波は、浅い所で遅くなり、縮んで、高くなる', 'l_rows': ['水深', '速さ', '波長', '高さ'],
        'l_b': '(b) 高潮は、気圧と風が海面を持ち上げる', 'l_low': '低い気圧が、海面を吸い上げる', 'l_wind': '風が、岸へ吹き寄せる', 'l_v1': '1 hPa で約 1 cm',
        'l_v2': '風速の 2 乗に比例', 'l_wv': '岸の近くでは、砕けた波が、さらに水位を上げる',
        'l_c': '(c) 湾は、決まった周期で揺れる', 'l_len': '湾の長さ', 'l_node': '口では、水が出入りする', 'l_anti': '奥で、水位が大きく動く',
        'l_ex': ['長さ 5 km・水深 10 m', '長さ 10 km・水深 20 m', '長さ 50 km・水深 20 m'], 'l_exv': ['34 分', '48 分', '4.0 時間'],
        # 7 compound
        'c_title': '河口では、川と海の水が、互いを変える',
        'c_sub': '模式図。(a) は川に沿った断面(縦を誇張)、(b) は上から見た河口。番号は、下の一覧と同じ。',
        'c_a': '(a) 川に沿った断面', 'c_b': '(b) 上から見た河口', 'c_sea': '海', 'c_river': '川', 'c_town': '町', 'c_salt': '海水', 'c_flood': '海が低いとき', 'c_high': '海が高いとき',
        'c_items': ['潮が、川を上り、下る', '高い海が、洪水の水面を押し上げる', '重い海水が、川の水の下へもぐり込む', '津波が、川を上る',
                    '川の流れに向かう波が、高く、急になる', '海面が上がると、高い波が護岸まで届く', '吐口が閉じて、町に雨水がたまる', '岸に沿う流れが、川の水を曲げる'],
        # 8 sum
        'a_title': '重なったときの大きさは、足し算と違う',
        'a_sub': '(a) は、幅の広い川の定常の式で計算した値(幅 100 m、勾配 1/2000、粗度係数 0.025)。(b) は、波の線形理論で、砕けないとしたときの値。',
        'a_a': '(a) 洪水と高潮: 足し算より低い', 'a_ax': '河口からの距離 (km)', 'a_ay': '海面からの高さ (m)', 'a_l': ['洪水と高潮', '洪水だけ', '高潮だけ', '足し算'], 'a_bed': '川底',
        'a_b': '(b) 波と、向かい合う流れ: 止まる手前で高まる', 'a_bx': '向かい合う流れの速さ (m/s)', 'a_by': '波高(流れのない所との比)', 'a_t': ['周期 3 秒', '周期 5 秒', '周期 8 秒'], 'a_stop': '破線より速い\n流れの中は、\n進めない',
        # 9 ENCflow
        'e_title': 'ENCflow は、長い波を解き、短い波をならして重ねる',
        'e_sub': '同じ格子の上で、同じ水深と流速を、すべての機能が使う。',
        'e_in': '外から与えるもの', 'e_inl': ['川の流量、雨', '潮位、高潮の水位', '津波の波源', '沖の波\n(波高・周期・向き)'],
        'e_long': ('長い波と流れ', '浅水方程式', '洪水、潮汐、高潮、津波、\n砕けた波が作る流れ'),
        'e_disp': ('分散', 'f_nonhydrostatic', '短めの津波、地すべりの波'),
        'e_short': ('短い波', '波浪場 fn_wavefield', '1 波ずつでなく、平均した波高・\n向き・押す力を求める'),
        'e_down': '水深、流速', 'e_up': '波の押す力',
        'e_out': '同じ流れを使う機能', 'e_outl': ['下水道、地下水', '塩水', '土砂と地形の変化', '建物、木、瓦礫、船'],
    },
    'en': {
        's_title': 'Sea waves are sorted by their period',
        's_sub': 'Orange: short waves, moving water mostly near the surface. Blue: long waves, moving it from bed to surface. Values for 10 m of water.',
        's_head': ['Kind of wave and its cause', 'Wavelength\n(10 m of water)'],
        's_rows': [('Wind waves', 'local wind', 1, 10, '2 to 90 m'), ('Swell', 'distant storms', 8, 20, '70 to 190 m'),
                   ('Infragravity waves', 'groups of wind waves', 30, 300, '0.3 to 3 km'), ('Oscillations of bays', 'air pressure, tsunamis', 300, 5400, '3 to 50 km'),
                   ('Tsunami', 'moving sea bed, landslides', 300, 3600, '3 to 40 km'), ('Storm surge', 'low pressure and wind', 3 * HOUR, 24 * HOUR, '100 to 900 km'),
                   ('Tide', 'pull of moon and sun', 12.42 * HOUR, 24.84 * HOUR, '440 to 890 km')],
        's_ticks': ['1 s', '10 s', '1 min', '10 min', '1 h', '1 day'], 's_split': 'about 20 s: long waves to the right',
        'o_title': 'Circles in deep water, to and fro in shallow water',
        'o_sub': 'Sections of waves travelling to the right. The loops are the paths of the water over one period (linear theory; wave height exaggerated).',
        'o_p': [('Deep-water wave', 'depth > 1/2 of the wavelength', 'The circles shrink downwards: 4 % of the surface motion at half a wavelength', 'Speed set by the period alone', 'deeper than 50 m'),
                ('Intermediate wave', 'depth 1/2 to 1/20 of the wavelength', 'The circles flatten and the water at the bed moves', 'Speed set by period and depth', '50 m to 1.5 m deep'),
                ('Long wave', 'depth < 1/20 of the wavelength', 'The same to-and-fro motion from bed to surface', 'Speed set by the depth alone', 'shallower than 1.5 m')],
        'o_half': 'half a wavelength', 'o_ex': 'A wave of 8 s:', 'o_ts': 'A tsunami of 20 min:', 'o_no': 'nowhere', 'o_all': 'in every sea',
        'v_title': 'In shallow water, the depth sets the speed of a wave',
        'v_sub': 'Computed with linear wave theory.',
        'v_a': '(a) Depth and speed of travel', 'v_ax': 'water depth (m)', 'v_ay': 'speed of the wave (m/s)', 'v_l': 'long waves', 'v_t': ['period 15 s', 'period 8 s', 'period 3 s'],
        'v_m': 'Deep water to the right of\na dot: the speed no longer\nchanges',
        'v_b': '(b) Three classes by period and depth', 'v_bx': 'period', 'v_by': 'water depth (m)', 'v_r': ['Deep\nwater', 'Inter-\nmediate', 'Long waves'],
        'v_ticks': ['1 s', '10 s', '1 min', '10 min', '1 h', '1 day'], 'v_p': ['wave of 8 s', 'tsunami (20 min)', 'tide'],
        'n_title': 'Near the shore, wind waves shorten, bend and break',
        'n_sub': 'View from above, land at the top. Thin blue lines: wave crests (8 s waves computed over a made-up sea bed). Blue arrows: paths of wave energy.',
        'n_items': ['Shallower water: shorter and higher (shoaling)', 'Gather at a headland, spread in a bay (refraction)', 'Break at about 0.8 of the water depth (breaking)',
                    'Bend weakly behind a breakwater (diffraction)', 'Bounce off a vertical wall (reflection)', 'Broken waves drive currents along the shore and offshore'],
        'n_land': 'land', 'n_sea': 'sea',
        'u_title': 'Broken waves raise the water level and drive currents',
        'u_sub': '(a), (b): trial calculation for storm waves 3 m high with a period of 10 s (at 12 m depth) on a beach of slope 1/50. (c) to (e): schematic.',
        'u_a': '(a) Wave height', 'u_b': '(b) Mean water level', 'u_x': 'distance from the shoreline (m), land on the right', 'u_ya': 'wave height (m)', 'u_yb': 'level (m)', 'u_brk': 'breaking starts',
        'u_down': 'slightly lower', 'u_up': '0.43 m higher at the shoreline', 'u_nb': 'if they did not break',
        'u_p': [('(c) Longshore current', 'Oblique waves push the\nwater along the shore'), ('(d) Rip current', 'The water returns seaward\nthrough a gap in the bar'), ('(e) Return flow (undertow)', 'Water carried near the surface\nreturns seaward near the bed')],
        'u_bar': 'bar', 'u_beach': 'beach',
        'l_title': 'Long waves move the whole depth of the sea',
        'l_sub': '(a): a tsunami of 20 min, 1 m high in 4000 m of water, from the long-wave formulas (height: constant width, no loss of energy).',
        'l_a': '(a) A tsunami slows down, shortens and grows in shallow water', 'l_rows': ['Depth', 'Speed', 'Length', 'Height'],
        'l_b': '(b) Storm surge: pressure and wind raise the sea', 'l_low': 'Low pressure draws the sea up', 'l_wind': 'Wind piles water on the shore', 'l_v1': 'about 1 cm per hPa',
        'l_v2': 'as the wind speed squared', 'l_wv': 'Near the shore, broken waves raise the level further',
        'l_c': '(c) A bay rocks at its own period', 'l_len': 'length of the bay', 'l_node': 'water runs in and out', 'l_anti': 'the level moves most',
        'l_ex': ['5 km long, 10 m deep', '10 km long, 20 m deep', '50 km long, 20 m deep'], 'l_exv': ['34 min', '48 min', '4.0 h'],
        'c_title': 'At a river mouth, river water and sea water change each other',
        'c_sub': 'Schematic. (a) Section along the river (height exaggerated). (b) The mouth from above. The numbers refer to the list below.',
        'c_a': '(a) Section along the river', 'c_b': '(b) The mouth from above', 'c_sea': 'sea', 'c_river': 'river', 'c_town': 'town', 'c_salt': 'sea water', 'c_flood': 'when the sea is low', 'c_high': 'when the sea is high',
        'c_items': ['The tide runs up and down the river', 'A high sea raises the flood level', 'Heavy sea water slips under river water', 'A tsunami runs up the river',
                    'Waves meeting the outflow grow and steepen', 'With a higher sea, high waves reach the wall', 'Drains shut and rain collects in the town', 'The longshore current bends the outflow'],
        'a_title': 'Combined effects differ from the sum',
        'a_sub': '(a): steady flow in a wide river (width 100 m, slope 1/2000, roughness 0.025). (b): linear wave theory, as if the waves did not break.',
        'a_a': '(a) Flood and surge: lower than the sum', 'a_ax': 'distance from the mouth (km)', 'a_ay': 'height above sea level (m)', 'a_l': ['flood and surge', 'flood only', 'surge only', 'sum'], 'a_bed': 'river bed',
        'a_b': '(b) Waves against a current: higher until they stop', 'a_bx': 'speed of the opposing current (m/s)', 'a_by': 'wave height (ratio to still water)', 'a_t': ['period 3 s', 'period 5 s', 'period 8 s'], 'a_stop': 'no waves\nbeyond the\ndashed line',
        'e_title': 'ENCflow solves the long waves and adds the short ones as averages',
        'e_sub': 'On one grid, every feature uses the same depth and velocity.',
        'e_in': 'What you give', 'e_inl': ['River discharge, rain', 'Tide, surge level', 'Tsunami source', 'Waves offshore\n(height, period,\ndirection)'],
        'e_long': ('Long waves and currents', 'shallow water equations', 'Floods, tides, surges, tsunamis,\nwave-driven currents'),
        'e_disp': ('Dispersion', 'f_nonhydrostatic', 'Shorter tsunamis, landslide waves'),
        'e_short': ('Short waves', 'wave field fn_wavefield', 'Averages, not single waves: height,\ndirection and the push they give'),
        'e_down': 'depth, velocity', 'e_up': 'push of the waves',
        'e_out': 'Features on the same flow', 'e_outl': ['Sewers, groundwater', 'Salt water', 'Sediment and bed change', 'Buildings, trees, debris,\nships'],
    },
}


# ---------------------------------------------------------------- formulas
def speed(period, h):
    """Phase speed (m/s) of a linear wave."""
    return 2 * math.pi / (period * wavenumber(period, h))


def length(period, h):
    return 2 * math.pi / wavenumber(period, h)


def green(h, h0=4000.0):
    """Height of a long wave relative to its height at depth h0 (Green's law, constant width)."""
    return (h0 / h) ** 0.25


def bay_period(l, h):
    return 4 * l / math.sqrt(G * h)


def backwater(q, sea, lmax=3000.0, dx=1.0, slope=1 / 2000.0, bed=-2.0, n=0.025):
    """Water level of a steady flow q (m2/s) in a wide channel, going upstream from the mouth."""
    h = max(sea - bed, 1.0001 * (q * q / G) ** (1 / 3))
    def up(h):
        u = q / h
        return -(slope - (n * u) ** 2 / h ** (4 / 3)) / (1 - u * u / (G * h))
    x, out = np.arange(0, lmax + dx / 2, dx), [bed + h]
    for s in x[1:]:
        h += dx * up(h + 0.5 * dx * up(h))
        out.append(bed + slope * s + h)
    return x, np.array(out)


def on_current(period, h, u):
    """Wave height relative to still water of the same depth on a current u (m/s, negative against the waves), or None if stopped.
    Dispersion (w - k u)^2 = g k tanh(k h) and conservation of wave action, no breaking."""
    w = 2 * math.pi / period
    k0 = float(wavenumber(period, h))
    group = lambda k: 0.5 * (1 + 2 * k * h / math.sinh(min(2 * k * h, 500.0))) * math.sqrt(G * k * math.tanh(k * h)) / k
    k = k0
    for _ in range(200):                             # Newton from still water: converges to the root that starts there
        s = math.sqrt(G * k * math.tanh(k * h))
        f, df = s + k * u - w, group(k) + u
        if df <= 1e-6:
            return None
        k -= f / df
        if k <= 0 or k > 400:
            return None
    s = math.sqrt(G * k * math.tanh(k * h))
    if abs(s + k * u - w) > 1e-6 or group(k) + u <= 1e-3:
        return None
    return math.sqrt(s / w * group(k0) / (group(k) + u))


def stopping_speed(period, h):
    a, b = 0.0, 10.0
    for _ in range(50):
        m = 0.5 * (a + b)
        a, b = (m, b) if on_current(period, h, -m) else (a, m)
    return a


def eikonal(slow, start, d, sweeps=5):
    """Fast sweeping for |grad p| = slow on a grid of spacing d; start holds the known values and nan elsewhere, slow is inf in walls."""
    ny, nx = slow.shape
    p = np.where(np.isfinite(start), start, 1e9)
    fixed = np.isfinite(start)
    for s in range(sweeps):
        for jo, io in ((-1, 1), (-1, -1), (1, 1), (1, -1)):
            for j in range(ny)[::jo]:
                for i in range(nx)[::io]:
                    if fixed[j, i] or not np.isfinite(slow[j, i]):
                        continue
                    a = min(p[j, i - 1] if i else 1e9, p[j, i + 1] if i < nx - 1 else 1e9)
                    b = min(p[j - 1, i] if j else 1e9, p[j + 1, i] if j < ny - 1 else 1e9)
                    q = slow[j, i] * d
                    v = min(a, b) + q if abs(a - b) >= q else 0.5 * (a + b + math.sqrt(2 * q * q - (a - b) ** 2))
                    if v < p[j, i]:
                        p[j, i] = v
    return p


# ---------------------------------------------------------------- 1. waves by period
def build_spectrum(lang):
    t = T[lang]
    fig, ax = canvas(846, W)
    title(ax, t['s_title'])
    kblock(ax, 48, 82, t['s_sub'], 1400, 9.5, color=MUTED)
    x0, x1, y0, step = 430, 1186, 218, 82
    px = lambda s: x0 + (x1 - x0) * math.log10(s) / math.log10(1.6e5)
    text(ax, 48, y0 - 50, t['s_head'][0], 9.5, color=MUTED, va='center')
    text(ax, 1452, y0 - 50, t['s_head'][1], 9.5, color=MUTED, ha='right', va='center')
    yb = y0 + 7 * step - 6
    for s, lab in zip((1, 10, 60, 600, 3600, 86400), t['s_ticks']):
        line(ax, [(px(s), y0 - 26), (px(s), yb)], RULE, 0.9, z=1)
        text(ax, px(s), y0 - 50, lab, 9.2, color=MUTED, ha='center', va='center')
    limit = 20.5
    line(ax, [(px(limit), y0 - 26), (px(limit), yb + 10)], MUTED, 1.4, ls=(0, (4, 4)), z=3)
    text(ax, px(limit), yb + 32, t['s_split'], 9.2, color=MUTED, ha='center', va='center')
    for k, (name, cause, a, b, wl) in enumerate(t['s_rows']):
        y = y0 + k * step + 30
        line(ax, [(48, y + 41), (1452, y + 41)], RULE, 0.9, z=1)
        text(ax, 48, y - 14, name, 10.5, weight='bold', va='center')
        text(ax, 48, y + 16, cause, 9.2, color=MUTED, va='center')
        c = ORANGE if b <= limit else BLUE
        if k == 6:                                   # the tide has two lines, not a band
            for s in (a, b):
                ax.plot([px(s)], [y], 'D', ms=9, mfc=c, mec=WHITE, mew=1.2, zorder=9)
        else:
            rect(ax, px(a), y - 10, px(b) - px(a), 20, c, z=6)
        text(ax, 1452, y, wl, 10, ha='right', va='center')
    return fig


# ---------------------------------------------------------------- 2. motion of the water
def build_orbits(lang):
    t = T[lang]
    fig, ax = canvas(790, W)
    title(ax, t['o_title'], t['o_sub'])
    w, h, gap, y0 = 452, 330, 24, 134
    for k, (lam, dep, amp) in enumerate(((300.0, 236.0, 24.0), (420.0, 112.0, 17.0), (2300.0, 112.0, 17.0))):
        x0 = 48 + k * (w + gap)
        sea = y0 + (78 if k == 0 else 118)
        kk = 2 * math.pi / lam
        with Clipped(ax, x0, y0, w, h):
            rect(ax, x0, y0, w, h, WHITE, z=0)
            x = np.linspace(x0, x0 + w, 460)
            ph = kk * (x - x0) - (0.6 if k < 2 else 0.75)
            eta = sea - amp * np.cos(ph)
            poly(ax, list(zip(x, eta)) + [(x0 + w, sea + dep), (x0, sea + dep)], SEA, z=1)
            line(ax, list(zip(x, eta)), BLUE, 2.2, z=5)
            rect(ax, x0, sea + dep, w, h, SAND, z=3)
            line(ax, [(x0, sea + dep), (x0 + w, sea + dep)], SOIL_EDGE, 1.6, z=6)
            levels = (0, 38, 76, 114, 150, 190, 224) if k == 0 else (0, 28, 56, 84, 110)
            cols = (90, 340) if k == 0 else ((120, 330) if k == 1 else (226,))
            for cx in cols:
                for z in levels:
                    s = kk * (dep - z)
                    ah = amp * math.cosh(s) / math.sinh(kk * dep)
                    av = amp * math.sinh(s) / math.sinh(kk * dep)
                    ring(ax, x0 + cx, sea + z, max(ah, 1.0), max(av, 0.9), color=BLUE, lw=1.7, z=8)
            if k == 0:
                hy = sea + lam / 2
                line(ax, [(x0, hy), (x0 + w, hy)], MUTED, 1.2, ls=(0, (4, 4)), z=6)
                rect(ax, x0 + 148, hy - 34, (152 if lang == 'ja' else 158), 28, SEA, z=7)
                text(ax, x0 + 224, hy - 20, t['o_half'], 9.2, color=INK, ha='center', va='center')
            arrow(ax, [(x0 + 24, y0 + (22 if k == 0 else 46)), (x0 + 104, y0 + (22 if k == 0 else 46))], BLUE, 2.6, size=15, z=9)
        rect(ax, x0, y0, w, h, 'none', GRID, 1.1, z=12)
        name, rule, motion, spd, ex = t['o_p'][k]
        y = y0 + h + 18
        text(ax, x0, y, name, 11.5, weight='bold')
        text(ax, x0, y + 40, rule, 9.8)
        kblock(ax, x0, y + 78, motion, w - 6, 9.4)
        text(ax, x0, y + 146, spd, 9.4)
        line(ax, [(x0, y + 192), (x0 + w, y + 192)], RULE, 0.9)
        for r, (a, b) in enumerate(((t['o_ex'], ex), (t['o_ts'], t['o_all'] if k == 2 else t['o_no']))):
            text(ax, x0, y + 218 + 38 * r, a, 9.2, color=MUTED, va='center')
            text(ax, x0 + w, y + 218 + 38 * r, b, 9.6, ha='right', va='center')
    return fig


# ---------------------------------------------------------------- 3. speed and classes
def build_speed(lang):
    t = T[lang]
    fig, ax = canvas(716, W)
    title(ax, t['v_title'], t['v_sub'])
    text(ax, 48, 128, t['v_a'], 10.5, weight='bold')
    pa = plot_axes(fig, 116, 178, 560, 440)
    h = np.linspace(0.05, 100, 700)
    pa.plot(h, np.sqrt(G * h), color=MUTED, lw=1.8, ls=(0, (5, 3)), zorder=4)
    pa.text(58, 25.6, t['v_l'], fontsize=9.8, color=INK, ha='right', va='center')
    for per, lab, dy in zip((15, 8, 3), t['v_t'], (1.2, 1.3, 1.3)):
        c = speed(per, h)
        pa.plot(h, c, color=BLUE, lw=2.2, zorder=5)
        pa.text(99, c[-1] + dy, lab, fontsize=9.8, color=INK, ha='right', va='center')
        d = G * per ** 2 / (4 * math.pi)
        if d < 100:
            pa.plot([d], [float(speed(per, np.array([d]))[0])], 'o', ms=8.5, mfc=BLUE, mec=WHITE, mew=1.4, zorder=8)
    pa.text(52, 9.0, t['v_m'], fontsize=9.2, color=MUTED, ha='left', va='center', linespacing=1.4)
    pa.set(xlim=(0, 100), ylim=(0, 32), xlabel=t['v_ax'], ylabel=t['v_ay'])
    pa.set_xticks([0, 20, 40, 60, 80, 100]); pa.set_yticks([0, 5, 10, 15, 20, 25, 30])
    pa.xaxis.label.set_size(9.5); pa.yaxis.label.set_size(9.5)
    quiet(pa, 'y')
    # (b)
    text(ax, 768, 128, t['v_b'], 10.5, weight='bold')
    pb = plot_axes(fig, 862, 178, 590, 440)
    dep = np.logspace(0, math.log10(6000), 200)
    lim = lambda r: np.sqrt(2 * math.pi * (dep / r) / (G * math.tanh(2 * math.pi * r)))
    a, b = lim(0.5), lim(1 / 20)
    pb.fill_betweenx(dep, 1, np.maximum(a, 1), color=SHORT, lw=0, zorder=1)
    pb.fill_betweenx(dep, np.maximum(a, 1), b, color=MIDDLE, lw=0, zorder=1)
    pb.fill_betweenx(dep, b, 2e5, color=LONG, lw=0, zorder=1)
    for v in (a, b):
        pb.plot(v, dep, color=WHITE, lw=2.0, zorder=2)
    pb.plot([8, 8], [1, 150], color=ORANGE, lw=2.4, zorder=5)
    pb.plot([1200, 1200], [1, 4000], color=BLUE, lw=2.4, zorder=5)
    pb.plot([12.42 * HOUR] * 2, [1, 4000], color=BLUE, lw=2.4, zorder=5)
    pb.set(xscale='log', yscale='log', xlim=(1, 2e5), ylim=(6000, 1), xlabel=t['v_bx'], ylabel=t['v_by'])
    pb.set_xticks([1, 10, 60, 600, 3600, 86400]); pb.set_xticklabels(t['v_ticks']); pb.minorticks_off()
    pb.set_yticks([1, 10, 100, 1000]); pb.set_yticklabels(['1', '10', '100', '1000'])
    pb.text(3.4, 900, t['v_r'][0], fontsize=10.5, weight='bold', color=INK, ha='center', va='center')
    pb.text(105 if lang == 'ja' else 98, 1500, t['v_r'][1], fontsize=10.5, weight='bold', color=INK, ha='center', va='center')
    pb.text(7000, 9.0, t['v_r'][2], fontsize=10.5, weight='bold', color=INK, ha='center', va='center')
    pb.text(12.5, 215, t['v_p'][0], fontsize=9.4, color=INK, ha='right', va='center')
    pb.text(1050, 60, t['v_p'][1], fontsize=9.4, color=INK, ha='right', va='center')
    pb.text(12.42 * HOUR * 0.86, 1100, t['v_p'][2], fontsize=9.4, color=INK, ha='right', va='center')
    pb.xaxis.label.set_size(9.5); pb.yaxis.label.set_size(9.5)
    quiet(pb)
    return fig


# ---------------------------------------------------------------- 4. near the shore
def inside(xs, ys, pts):
    """True where the points (xs, ys) lie inside the polygon pts."""
    p = np.asarray(pts, float)
    hit = np.zeros(xs.shape, bool)
    for (xa, ya), (xb, yb) in zip(p, np.roll(p, -1, axis=0)):
        with np.errstate(divide='ignore', invalid='ignore'):
            hit ^= ((ya > ys) != (yb > ys)) & (xs < (xb - xa) * (ys - ya) / (yb - ya) + xa)
    return hit


def nearshore_field(shore, quay, wall, w, h, ext=330, d=6.0, scale=0.95, period=8.0, angle=10.0):
    """Phase of waves that enter at the lower edge of a panel of w x h px (scale m/px), turned by angle to the right."""
    xs = np.arange(-ext, w + d, d)
    ys = np.arange(0, h + d, d)
    xx, yy = np.meshgrid(xs, ys)
    land = yy < np.interp(xx, shore[:, 0], shore[:, 1])
    block = land | inside(xx, yy, wall)
    # distance from the natural shore, then depth
    dist = eikonal(np.where(yy > h, np.inf, 1.0), np.where(land & (xx < quay), 0.0, np.nan), d, sweeps=2)
    dep = np.clip(0.030 * scale * dist, 0.35, 12.0)
    dep = np.where((xx > quay) & (yy < 372), 8.0, dep)
    k = wavenumber(period, dep) * scale                          # rad per px
    k = np.where(block, np.inf, k)
    start = np.full(xx.shape, np.nan)
    k0 = float(wavenumber(period, 12.0)) * scale
    start[-1] = k0 * math.sin(math.radians(angle)) * xs
    return xs, ys, eikonal(k, start, d, sweeps=3), dep, block


def build_nearshore(lang):
    t = T[lang]
    fig, ax = canvas(966, W)
    title(ax, t['n_title'])
    kblock(ax, 48, 82, t['n_sub'], 1400, 9.5, color=MUTED)
    x0, y0, w, h = 48, 148, 1404, 620
    P = lambda a, b: (x0 + a, y0 + b)
    quay = 1016
    shore = smooth([(-330, 196), (0, 214), (110, 244), (236, 330), (350, 252), (470, 164), (640, 138), (800, 150), (930, 172), (1014, 176)], 900)
    shore = np.vstack([shore, [(1016, 176), (1740, 176)]])
    wall = [(1004, 170), (1024, 170), (1024, 360), (1240, 360), (1240, 382), (1004, 382)]
    xs, ys, ph, dep, block = nearshore_field(shore, quay, wall, w, h)
    view = (xs >= -6) & (xs <= w + 6)
    X, Y = np.meshgrid(xs[view] + x0, ys + y0)
    phv, dv, bl = ph[:, view], dep[:, view], block[:, view]
    with Clipped(ax, x0, y0, w, h):
        rect(ax, x0, y0, w, h, SEA, z=0)
        ax.contourf(X, Y, dv, levels=[9.0, 13.0], colors=[DEEPSEA], zorder=1)
        q = np.ma.masked_where(bl | (dv < 1.5), phv)
        ax.contour(X, Y, q, levels=np.arange(math.floor(phv.min() / (2 * math.pi)) * 2 * math.pi, 400, 2 * math.pi), colors=[CREST], linewidths=1.7, linestyles='solid', zorder=3)
        # surf zone along the natural shore
        s = shore[(shore[:, 0] >= -40) & (shore[:, 0] <= 1004)]
        nrm = np.gradient(s, axis=0); nrm = np.column_stack([-nrm[:, 1], nrm[:, 0]]) / np.hypot(*nrm.T)[:, None]
        off = lambda r: [(x0 + a + r * n, y0 + b + r * m) for (a, b), (n, m) in zip(s, nrm)]
        poly(ax, off(46) + [(x0 + a, y0 + b) for a, b in s[::-1]], SHOAL, z=4)
        for r in (14, 28, 42):
            line(ax, off(r), WHITE, 2.0, z=5)
        poly(ax, [P(a, b) for a, b in shore] + [(x0 + w + 400, y0 - 10), (x0 - 400, y0 - 10)], SAND, z=6)
        back = np.column_stack([shore[:, 0], shore[:, 1] - np.where(shore[:, 0] < 420, 16, np.where(shore[:, 0] < quay, 36, 0))])
        poly(ax, [P(a, b) for a, b in back] + [(x0 + w + 400, y0 - 10), (x0 - 400, y0 - 10)], FIELD, z=7)
        line(ax, [P(a, b) for a, b in s], SOIL_EDGE, 1.6, z=8)
        rect(ax, x0 + quay, y0 - 10, w, 186, '#dcdfe3', INK, 1.4, z=8)
        poly(ax, [P(a, b) for a, b in wall], '#8f8b83', INK, 1.3, z=12)
        # reflected crests before the wall (mirror image of the arriving ones)
        ys2 = 382
        jw = int(round(ys2 / 6.0)) + 1
        mirror = np.where(np.arange(len(phv))[:, None] < jw, np.nan, 2 * phv[jw] - phv)
        mask = (X < x0 + 1010) | (X > x0 + 1250) | (Y < y0 + 386) | (Y > y0 + 520)
        ax.contour(X, Y, np.ma.masked_where(mask, mirror), levels=np.arange(-200, 400, 2 * math.pi), colors=[ORANGE], linewidths=1.5, linestyles='dashed', zorder=4)
        # paths of energy: up the gradient of the phase
        gy, gx = np.gradient(np.where(ph > 1e8, np.nan, ph), 6.0)
        def path(a, b, n=900, stop=1.7):
            out = [(a, b)]
            for _ in range(n):
                i, j = (a - xs[0]) / 6.0, b / 6.0
                ii, jj = int(i), int(j)
                if not (0 <= ii < len(xs) - 1 and 0 <= jj < len(ys) - 1):
                    break
                f, g = i - ii, j - jj
                at = lambda z: (z[jj, ii] * (1 - f) + z[jj, ii + 1] * f) * (1 - g) + (z[jj + 1, ii] * (1 - f) + z[jj + 1, ii + 1] * f) * g
                u, v, dd = at(gx), at(gy), at(dep)
                if not (np.isfinite(u) and np.isfinite(v)) or dd < stop:
                    break
                r = math.hypot(u, v)
                a, b = a + 2 * u / r, b + 2 * v / r
                out.append((a, b))
            return out
        for a in (60, 160, 260, 360, 460, 560, 660, 760):
            p = [P(*c) for c in path(a, 560)]
            if len(p) > 20:
                line(ax, p[:-6], BLUE, 1.7, z=9)
                arrow(ax, [p[-8], p[-1]], BLUE, 1.7, size=13, z=10)
        # currents
        arrow(ax, [P(470, 194), P(592, 170)], ORANGE, 4.2, size=20, z=11)
        arrow(ax, [P(850, 182), P(694, 168)], ORANGE, 4.2, size=20, z=11)
        arrow(ax, [P(642, 178), P(638, 306)], ORANGE, 4.2, size=20, z=11)
        for a, b in ((60, 90), (150, 150), (430, 80), (560, 60), (700, 76), (860, 70), (1090, 90), (1190, 120), (1290, 84), (1350, 130)):
            house(ax, *P(a, b), s=1.0, z=12)
    rect(ax, x0, y0, w, h, 'none', GRID, 1.2, z=14)
    text(ax, *P(24, 32), t['n_land'], 10.5, va='center', weight='bold')
    text(ax, *P(24, 592), t['n_sea'], 10.5, va='center', weight='bold')
    for k, (a, b) in enumerate(((880, 470), (226, 402), (420, 262), (1330, 300), (1290, 446), (684, 262))):
        badge(ax, *P(a, b), str(k + 1), INK)
    for k, s in enumerate(t['n_items']):
        c, r = divmod(k, 3)
        px, py = 66 + 716 * c, y0 + h + 44 + 50 * r
        badge(ax, px, py, str(k + 1), INK)
        text(ax, px + 32, py, s, 10.2, va='center')
    return fig


# ---------------------------------------------------------------- 5. level and currents of broken waves
def build_surf(lang):
    t = T[lang]
    fig, ax = canvas(1022, W)
    title(ax, t['u_title'], t['u_sub'])
    p = beach_profile(hm0=3.0, T=10.0, th0=0.0, slope=1 / 50, x0=-600.0)
    x = p['x']
    brk = float(x[np.argmax(p['Hm0'])])
    text(ax, 48, 128, t['u_a'], 10.5, weight='bold')
    pa = plot_axes(fig, 128, 164, 1300, 188)
    pa.plot(x, p['Hsh'], color=MUTED, lw=1.8, ls=(0, (5, 3)), zorder=4)
    pa.plot(x, p['Hm0'], color=BLUE, lw=2.4, zorder=5)
    pa.set(xlim=(-600, 40), ylim=(0, 5), ylabel=t['u_ya'])
    pa.set_xticks([-600, -500, -400, -300, -200, -100, 0]); pa.set_xticklabels([]); pa.set_yticks([0, 1, 2, 3, 4])
    pa.text(-150, 4.45, t['u_nb'], fontsize=9.4, color=INK, ha='right', va='center')
    text(ax, 48, 380, t['u_b'], 10.5, weight='bold')
    pb = plot_axes(fig, 128, 416, 1300, 170)
    pb.axhline(0, color=GRID, lw=1.2, zorder=1)
    pb.plot(x, p['eta'], color=BLUE, lw=2.4, zorder=5)
    pb.plot([x[-1], 40], [x[-1] / 50, 40 / 50], color=SOIL_EDGE, lw=2.0, zorder=4)
    pb.plot([-5, x[-1]], [-0.1, x[-1] / 50], color=SOIL_EDGE, lw=2.0, zorder=4)
    pb.plot([x[-1]], [p['eta'][-1]], 'o', ms=8.5, mfc=BLUE, mec=WHITE, mew=1.4, zorder=8)
    pb.set(xlim=(-600, 40), ylim=(-0.1, 0.55), xlabel=t['u_x'], ylabel=t['u_yb'])
    pb.set_xticks([-600, -500, -400, -300, -200, -100, 0]); pb.set_yticks([0, 0.2, 0.4])
    pb.text(-8, 0.455, t['u_up'], fontsize=9.4, color=INK, ha='right', va='center')
    pb.text(-430, 0.055, t['u_down'], fontsize=9.4, color=INK, ha='center', va='center')
    for q in (pa, pb):
        q.axvline(brk, color=MUTED, lw=1.2, ls=(0, (4, 4)), zorder=2)
        q.xaxis.label.set_size(9.5); q.yaxis.label.set_size(9.5)
        quiet(q, 'y')
    pa.text(brk + 6, 0.45, t['u_brk'], fontsize=9.4, color=INK, ha='left', va='center')
    # three schematic panels
    yy, w, h, gap = 706, 452, 220, 24
    for k in range(3):
        xx = 48 + k * (w + gap)
        text(ax, xx, yy - 34, t['u_p'][k][0], 10.5, weight='bold')
        with Clipped(ax, xx, yy, w, h):
            rect(ax, xx, yy, w, h, SEA, z=0)
            if k < 2:
                rect(ax, xx, yy, w, 62, SAND, z=6)
                line(ax, [(xx, yy + 62), (xx + w, yy + 62)], SOIL_EDGE, 1.6, z=7)
                rect(ax, xx, yy + 62, w, 72, SHOAL, z=2)
            if k == 0:
                for c in range(-4, 5):                        # sin of the angle falls with the wave speed (square root of depth)
                    qx, qy, pts = xx + 112 * c, 4.0, []
                    while qx < xx + w + 8 and qy < 170:
                        pts.append((qx, yy + 62 + qy))
                        qx, qy = qx + 4, qy + 4 * math.tan(math.asin(math.sin(math.radians(32)) * math.sqrt(min(qy / 150, 1.0))))
                    line(ax, pts, CREST, 1.7, z=3)
                arrow(ax, [(xx + 66, yy + 206), (xx + 116, yy + 122)], BLUE, 3.0, size=17, z=9)
                arrow(ax, [(xx + 150, yy + 98), (xx + 390, yy + 98)], ORANGE, 5.0, size=24, z=11)
            if k == 1:
                for c in range(0, 5):
                    line(ax, [(xx, yy + 150 + 24 * c), (xx + w, yy + 150 + 24 * c)], CREST, 1.7, z=3)
                for a, b in ((0, 178), (274, 452)):
                    rect(ax, xx + a, yy + 112, b - a, 22, '#d9c390', SOIL_EDGE, 1.0, z=5)
                for a, b in (((40, 88), (182, 88)), ((412, 88), (270, 88))):
                    arrow(ax, [(xx + a[0], yy + a[1]), (xx + b[0], yy + b[1])], ORANGE, 4.0, size=19, z=11)
                arrow(ax, [(xx + 226, yy + 92), (xx + 226, yy + 200)], ORANGE, 5.0, size=24, z=11)
                for a in (90, 362):
                    arrow(ax, [(xx + a, yy + 206), (xx + a, yy + 146)], BLUE, 3.0, size=17, z=9)
            if k == 2:
                rect(ax, xx, yy, w, h, WHITE, z=0)
                gx = np.linspace(xx, xx + w, 300)
                bed = yy + 206 - (gx - xx) * 0.36
                amp = 15 * np.clip((xx + 390 - gx) / 300, 0, 1)
                phs = np.cumsum(2 * np.pi / (120 - 0.16 * (gx - xx))) * (gx[1] - gx[0])
                eta = np.minimum(yy + 66 - amp * (np.cos(phs) + 0.25 * np.cos(2 * phs)), bed)
                poly(ax, list(zip(gx, eta)) + list(zip(gx[::-1], bed[::-1])), SEA, z=2)
                line(ax, list(zip(gx, eta)), BLUE, 2.0, z=5)
                poly(ax, list(zip(gx, bed)) + [(xx + w, yy + h), (xx, yy + h)], SAND, z=4)
                line(ax, list(zip(gx, bed)), SOIL_EDGE, 1.6, z=6)
                arrow(ax, [(xx + 120, yy + 84), (xx + 214, yy + 84)], BLUE, 3.0, size=17, z=9)
                arrow(ax, [(xx + 236, yy + 104), (xx + 96, yy + 153)], ORANGE, 4.6, size=22, z=11)
        rect(ax, xx, yy, w, h, 'none', GRID, 1.1, z=14)
        if k < 2:
            text(ax, xx + 16, yy + 30, t['u_beach'], 9.4, va='center')
        if k == 1:
            text(ax, xx + 20, yy + 158, t['u_bar'], 9.4, va='center')
        text(ax, xx, yy + h + 16, t['u_p'][k][1], 9.6)
    return fig


# ---------------------------------------------------------------- 6. tsunami, storm surge, seiche
def build_long(lang):
    t = T[lang]
    fig, ax = canvas(1066, W)
    title(ax, t['l_title'])
    kblock(ax, 48, 82, t['l_sub'], 1400, 9.5, color=MUTED)
    text(ax, 48, 150, t['l_a'], 10.5, weight='bold')
    x0, y0, w, h = 48, 186, 1404, 262
    cols = (4000.0, 200.0, 50.0, 10.0)
    cx = (190, 640, 960, 1210)
    sea = y0 + 92
    bed = smooth([(x0, y0 + 240), (x0 + 380, y0 + 238), (x0 + 600, y0 + 200), (x0 + 900, y0 + 180), (x0 + 1170, y0 + 156), (x0 + 1330, sea - 4), (x0 + w, y0 + 58)], 900)
    with Clipped(ax, x0, y0, w, h):
        rect(ax, x0, y0, w, h, WHITE, z=0)
        x = np.linspace(x0, x0 + 1316, 1300)
        amp = np.interp(x - x0, [0, 380, 640, 960, 1210, 1316], [7, 7, 14, 20, 30, 33])
        lam = np.interp(x - x0, [0, 380, 640, 960, 1210, 1316], [760, 700, 250, 160, 92, 70])
        phs = np.cumsum(2 * np.pi / lam) * (x[1] - x[0])
        eta = np.minimum(sea - amp * np.cos(phs + 1.0), np.interp(x, bed[:, 0], bed[:, 1]))
        poly(ax, list(zip(x, eta)) + [(a, b) for a, b in bed[::-1] if a <= x[-1]], SEA, z=2)
        line(ax, list(zip(x, eta)), BLUE, 2.4, z=5)
        poly(ax, list(bed) + [(x0 + w, y0 + h), (x0, y0 + h)], SAND, z=4)
        line(ax, bed, SOIL_EDGE, 1.6, z=6)
        house(ax, x0 + 1378, y0 + 64, s=0.9)
        for a, n in ((40, 150), (560, 74), (890, 50), (1140, 34)):
            arrow(ax, [(x0 + a, y0 + 26), (x0 + a + n, y0 + 26)], BLUE, 3.0, size=16, z=9)
    rect(ax, x0, y0, w, h, 'none', GRID, 1.1, z=14)
    kmh = [3.6 * math.sqrt(G * d) for d in cols]
    lkm = [math.sqrt(G * d) * 1200 / 1000 for d in cols]
    vals = [['%d m' % d for d in cols], ['%d km/h' % (10 * round(v / 10) if v > 100 else round(v)) for v in kmh], ['%d km' % (10 * round(v / 10) if v > 100 else round(v)) for v in lkm],
            ['%.1f m' % green(d) for d in cols]]
    for r in range(4):
        yy = y0 + h + 30 + 38 * r
        text(ax, 48, yy, t['l_rows'][r], 9.6, color=MUTED, va='center')
        for c in range(4):
            text(ax, x0 + cx[c], yy, vals[r][c], 10.4, ha='center', va='center', weight='bold' if r == 3 else 'normal')
        if r < 3:
            line(ax, [(48, yy + 19), (1452, yy + 19)], RULE, 0.9, z=1)
    # (b) surge
    y1, wb, hb = 662, 690, 262
    text(ax, 48, y1, t['l_b'], 10.5, weight='bold')
    yy = y1 + 36
    with Clipped(ax, 48, yy, wb, hb):
        rect(ax, 48, yy, wb, hb, WHITE, z=0)
        still = yy + 168
        gx = np.linspace(48, 48 + wb, 500)
        gb = smooth([(48, yy + 252), (48 + 300, yy + 246), (48 + 560, yy + 176), (48 + 640, yy + 92), (48 + wb, yy + 80)], 500)
        dome = 24 * np.exp(-((gx - 48 - 170) / 105) ** 2)
        pile = 46 * np.clip((gx - 48 - 260) / 380, 0, 1) ** 1.6
        eta = np.minimum(still - dome - pile, gb[:, 1])
        poly(ax, list(zip(gx, eta)) + list(gb[::-1]), SEA, z=2)
        line(ax, list(zip(gx[eta < gb[:, 1]], eta[eta < gb[:, 1]])), BLUE, 2.4, z=5)
        poly(ax, list(gb) + [(48 + wb, yy + hb), (48, yy + hb)], SAND, z=4)
        line(ax, gb, SOIL_EDGE, 1.6, z=6)
        line(ax, [(48, still), (48 + 566, still)], MUTED, 1.2, ls=(0, (4, 4)), z=6)
        arrow(ax, [(48 + 170, yy + 122), (48 + 170, yy + 78)], ORANGE, 4.0, size=20, z=9)
        for k in range(2):
            arrow(ax, [(48 + 390, yy + 86 + 24 * k), (48 + 560, yy + 86 + 24 * k)], ORANGE, 4.0, size=20, z=9)
        house(ax, 48 + 664, yy + 84, s=0.9)
    rect(ax, 48, yy, wb, hb, 'none', GRID, 1.1, z=14)
    text(ax, 48 + 170, yy + 24, t['l_low'], 9.4, ha='center', va='center')
    text(ax, 48 + 170, yy + 52, t['l_v1'], 9.0, color=MUTED, ha='center', va='center')
    text(ax, 48 + 480, yy + 24, t['l_wind'], 9.4, ha='center', va='center')
    text(ax, 48 + 480, yy + 52, t['l_v2'], 9.0, color=MUTED, ha='center', va='center')
    text(ax, 48, yy + hb + 16, t['l_wv'], 9.4)
    # (c) seiche
    xc, wc = 780, 672
    text(ax, xc, y1, t['l_c'], 10.5, weight='bold')
    with Clipped(ax, xc, yy, wc, hb):
        rect(ax, xc, yy, wc, hb, WHITE, z=0)
        still = yy + 122
        a, b = xc + 150, xc + 560
        gx = np.linspace(a, b, 200)
        s = 44 * np.sin(np.pi / 2 * (gx - a) / (b - a))
        rect(ax, xc, still, wc, hb, SEA, z=1)
        poly(ax, list(zip(gx, still - s)) + [(b, still), (a, still)], SEA, z=1)
        for q, ls in ((-1, '-'), (1, (0, (5, 3)))):
            line(ax, [(xc, still)] + list(zip(gx, still + q * s)), BLUE, 2.4, ls=ls, z=5)
        poly(ax, [(xc, yy + 228), (a - 20, yy + 222), (a + 40, yy + 196), (b, yy + 196), (b, yy + 58), (xc + wc, yy + 50), (xc + wc, yy + hb), (xc, yy + hb)], SAND, SOIL_EDGE, 1.4, z=6)
        ax.annotate('', (b - 26, still - 48), (b - 26, still + 48), arrowprops=dict(arrowstyle='<|-|>', color=ORANGE, lw=3.0, mutation_scale=17), zorder=11)
        ax.annotate('', (a - 48, still + 38), (a + 66, still + 38), arrowprops=dict(arrowstyle='<|-|>', color=ORANGE, lw=3.0, mutation_scale=17), zorder=11)
        house(ax, xc + 616, yy + 54, s=0.9)
        dim(ax, (a, yy + 212), (b, yy + 212), None, INK)
    rect(ax, xc, yy, wc, hb, 'none', GRID, 1.1, z=14)
    text(ax, (a + b) / 2, yy + 234, t['l_len'], 9.2, ha='center', va='center')
    text(ax, a + 4, yy + 26, t['l_node'], 9.2, ha='center', va='center')
    text(ax, b - 10, yy + 26, t['l_anti'], 9.2, ha='right', va='center')
    for k in range(3):
        px = xc + 232 * k
        text(ax, px, yy + hb + 16, t['l_ex'][k], 9.0, color=MUTED)
        text(ax, px, yy + hb + 44, t['l_exv'][k], 10.6, weight='bold')
    return fig


# ---------------------------------------------------------------- 7. river mouth
def build_compound(lang):
    t = T[lang]
    fig, ax = canvas(1240, W)
    title(ax, t['c_title'], t['c_sub'])
    # (a) section along the river, sea on the left
    text(ax, 48, 128, t['c_a'], 10.5, weight='bold')
    x0, y0, w, h = 48, 164, 1404, 290
    low, high = y0 + 176, y0 + 104
    bed = smooth([(x0, y0 + 276), (x0 + 250, y0 + 268), (x0 + 420, y0 + 232), (x0 + 900, y0 + 206), (x0 + 1404, y0 + 142)], 900)
    gx = bed[:, 0]
    with Clipped(ax, x0, y0, w, h):
        rect(ax, x0, y0, w, h, WHITE, z=0)
        up = np.clip((gx - x0 - 420) / 984, 0, 1)
        flood = np.where(gx < x0 + 420, low, low - 82 * up ** 0.75)
        both = np.minimum(np.where(gx < x0 + 420, high, high - 16 * up ** 1.6), flood - 6)
        poly(ax, list(zip(gx, both)) + list(bed[::-1]), LONG, z=1)
        poly(ax, list(zip(gx, flood)) + list(bed[::-1]), RIVER, z=2)
        line(ax, list(zip(gx, both)), BLUE, 2.4, z=6)
        line(ax, list(zip(gx, flood)), BLUE, 1.8, ls=(0, (5, 3)), z=6)
        wedge = [(a, b) for a, b in bed if a <= x0 + 700]
        top = [(a, low + 16 + (np.interp(x0 + 700, bed[:, 0], bed[:, 1]) - low - 16) * np.clip((a - x0 - 330) / 370, 0, 1) ** 0.6) for a, _ in wedge]
        poly(ax, top + wedge[::-1], '#8fb0d6', z=3)
        line(ax, top, '#5f86b5', 1.6, z=4)
        poly(ax, list(bed) + [(x0 + w, y0 + h), (x0, y0 + h)], SAND, z=7)
        line(ax, bed, SOIL_EDGE, 1.6, z=8)
        ax.annotate('', (x0 + 470, y0 + 54), (x0 + 640, y0 + 54), arrowprops=dict(arrowstyle='<|-|>', color=BLUE, lw=3.0, mutation_scale=18), zorder=9)
        # tsunami bore
        bx = x0 + 830
        by = float(np.interp(bx, gx, both))
        q = np.linspace(0, 1, 80)
        crest = 30 * np.clip(q / 0.8, 0, 1) ** 1.5 * np.sqrt(np.clip((1 - q) / 0.05, 0, 1))
        poly(ax, [(bx - 210 + 210 * u, np.interp(bx - 210 + 210 * u, gx, both) - v) for u, v in zip(q, crest)] + [(bx - 210 + 210 * u, np.interp(bx - 210 + 210 * u, gx, both) + 1) for u in q[::-1]], BLUE, z=5)
        arrow(ax, [(bx + 20, by - 15), (bx + 92, by - 17)], BLUE, 3.0, size=17, z=9)
        arrow(ax, [(x0 + 1290, low - 50), (x0 + 1170, low - 36)], BLUE, 3.0, size=17, z=9)
        arrow(ax, [(x0 + 1002, y0 + 152), (x0 + 1002, y0 + 104)], ORANGE, 3.6, size=18, z=9)
    rect(ax, x0, y0, w, h, 'none', GRID, 1.1, z=14)
    text(ax, x0 + 24, y0 + 30, t['c_sea'], 10.5, va='center', weight='bold')
    text(ax, x0 + w - 24, y0 + 30, t['c_river'], 10.5, va='center', ha='right', weight='bold')
    text(ax, x0 + 190, y0 + 226, t['c_salt'], 9.6, va='center', ha='center')
    text(ax, x0 + 24, high - 18, t['c_high'], 9.2, va='center')
    text(ax, x0 + 660, low + 6, t['c_flood'], 9.2, va='center', ha='center')
    for k, (a, b) in ((1, (555, 28)), (2, (1034, 74)), (3, (520, 238)), (4, (786, 42))):
        badge(ax, x0 + a, y0 + b, str(k), INK)
    # (b) plan
    y1 = 494
    text(ax, 48, y1, t['c_b'], 10.5, weight='bold')
    yy, hh = y1 + 36, 470
    P = lambda a, b: (x0 + a, yy + b)
    with Clipped(ax, x0, yy, w, hh):
        rect(ax, x0, yy, w, hh, SEA, z=0)
        ys = 214                                        # shoreline
        m0, m1 = 560, 668                               # river mouth
        # outflow bent to the right by the longshore current, and waves against it
        cxs = lambda b: 614 + 0.0022 * np.maximum(b - ys, 0) ** 2
        b = np.linspace(ys, 420, 80)
        hw = np.linspace(52, 92, 80)
        poly(ax, [P(cxs(q) - r, q) for q, r in zip(b, hw)] + [P(cxs(q) + r, q) for q, r in zip(b, hw)][::-1], RIVER, z=1)
        for c in range(1, 12):
            base = ys + 26 + 30 * c
            a = np.linspace(-10, w + 10, 500)
            s = 0.10 * (a - 700)
            shape = np.exp(-((a - cxs(np.array([base]))[0]) / 82) ** 2)
            line(ax, [P(u, base + v - 0 + 0.55 * 30 * e * (1 if c < 9 else 0.5)) for u, v, e in zip(a, s * 0.6, shape)], CREST, 1.6, z=3)
        for c in range(6):
            q = ys + 66 + 15 * c
            a = np.linspace(-62, 62, 40)
            line(ax, [P(cxs(np.array([q]))[0] + u, q - 0.0032 * u * u + 10) for u in a], BLUE, 2.2, z=5)
        rect(ax, x0, yy, w, ys, FIELD, z=6)
        rect(ax, x0, yy + ys - 30, m0, 30, SAND, z=7)
        poly(ax, [P(m0, -10), P(m1, -10), P(m1, ys + 3), P(m0, ys + 3)], RIVER, z=8)
        for a in (m0, m1):
            line(ax, [P(a, 0), P(a, ys)], SOIL_EDGE, 1.6, z=9)
        line(ax, [P(0, ys), P(m0, ys)], SOIL_EDGE, 1.6, z=9)
        rect(ax, x0 + m1, yy + ys - 9, w, 12, '#8f8b83', INK, 1.1, z=9)
        # surf zone along the beach and the wall
        rect(ax, x0, yy + ys, m0, 46, SHOAL, z=2)
        for q in (12, 26, 40):
            line(ax, [P(0, ys + q), P(m0 - 6, ys + q)], WHITE, 1.8, z=4)
        arrow(ax, [P(614, 60), P(614, 160)], BLUE, 5.0, size=24, z=11)
        arrow(ax, [P(170, ys + 26), P(420, ys + 26)], ORANGE, 4.6, size=22, z=11)
        for a in (1000, 1090, 1180, 1270):
            arrow(ax, [P(a - 14, ys + 96), P(a, ys + 16)], BLUE, 3.0, size=17, z=10)
        # town with standing rain water and a drain that ends at the wall
        ax.add_patch(Ellipse(P(900, 132), 330, 92, facecolor='#8fb4e3', edgecolor='none', alpha=0.65, zorder=8))
        for a, q in ((790, 120), (850, 96), (900, 156), (960, 104), (1010, 150), (1130, 110), (1210, 140), (1300, 100), (140, 110), (270, 90), (400, 120)):
            house(ax, *P(a, q), s=1.0, z=12)
        line(ax, [P(900, 176), P(900, ys + 3)], INK, 4.0, z=10)
        line(ax, [P(884, ys + 9), P(916, ys + 9)], ORANGE, 5.0, z=12)
    rect(ax, x0, yy, w, hh, 'none', GRID, 1.1, z=14)
    text(ax, *P(24, 446), t['c_sea'], 10.5, va='center', weight='bold')
    text(ax, *P(690, 26), t['c_river'], 10.5, va='center', weight='bold')
    text(ax, *P(1380, 26), t['c_town'], 10.5, va='center', ha='right', weight='bold')
    for k, (a, b) in ((5, (738, 330)), (6, (1330, 266)), (7, (930, 196)), (8, (460, 240))):
        badge(ax, *P(a, b), str(k), INK)
    for k, s in enumerate(t['c_items']):
        c, r = divmod(k, 4)
        px, py = 66 + 716 * c, yy + hh + 44 + 48 * r
        badge(ax, px, py, str(k + 1), INK)
        text(ax, px + 32, py, s, 10.0, va='center')
    return fig


# ---------------------------------------------------------------- 8. sums
def build_sum(lang):
    t = T[lang]
    fig, ax = canvas(716, W)
    title(ax, t['a_title'])
    kblock(ax, 48, 82, t['a_sub'], 1400, 9.5, color=MUTED)
    text(ax, 48, 140, t['a_a'], 10.5, weight='bold')
    pa = plot_axes(fig, 116, 212, 560, 408)
    x, flood, both = (v[::25] for v in (*backwater(4.0, 0.0), backwater(4.0, 1.5)[1]))
    km = x / 1000
    bed = -2 + x / 2000
    pa.fill_between(km, bed, -2.6, color=SAND, lw=0, zorder=2)
    pa.plot(km, bed, color=SOIL_EDGE, lw=1.8, zorder=3)
    pa.plot(km, flood, color=BLUE, lw=1.8, ls=(0, (5, 3)), zorder=5)
    pa.plot(km, np.full_like(km, 1.5), color=MUTED, lw=1.8, ls=(0, (1.5, 2.5)), zorder=4)
    pa.plot(km, both, color=BLUE, lw=2.6, zorder=6)
    pa.plot(km, flood + 1.5, color=ORANGE, lw=2.0, ls=(0, (7, 3)), zorder=5)
    pa.set(xlim=(0, 3), ylim=(-2.6, 4.0), xlabel=t['a_ax'], ylabel=t['a_ay'])
    pa.set_xticks([0, 1, 2, 3]); pa.set_yticks([-2, -1, 0, 1, 2, 3])
    lab = dict(fontsize=9.6, color=INK, va='center')
    pa.text(2.05, 3.42, t['a_l'][3], ha='right', **lab)
    pa.text(2.10, 2.22, t['a_l'][0], ha='right', **lab)
    pa.text(2.95, 1.22, t['a_l'][2], ha='right', **lab)
    pa.text(0.72, 0.28, t['a_l'][1], ha='left', **lab)
    pa.text(2.95, -1.35, t['a_bed'], ha='right', **lab)
    text(ax, 768, 140, t['a_b'], 10.5, weight='bold')
    pb = plot_axes(fig, 846, 212, 606, 408)
    for per, lb in zip((3, 5, 8), t['a_t']):
        stop = stopping_speed(per, 3.0)
        u = stop * (1 - np.linspace(1, 0, 160) ** 2)
        u = u[u < stop - 1e-4]
        r = np.array([on_current(per, 3.0, -v) or np.nan for v in u])
        ok = np.isfinite(r) & (r <= 4.0)
        pb.plot(u[ok], r[ok], color=ORANGE, lw=2.4, zorder=5)
        pb.plot([stop, stop], [0, 4.0], color=MUTED, lw=1.2, ls=(0, (4, 4)), zorder=3)
        pb.text(stop, 4.06, lb, fontsize=9.4, color=INK, ha='center', va='bottom')
    pb.text(2.72, 0.62, t['a_stop'], fontsize=9.2, color=MUTED, ha='left', va='center', linespacing=1.4)
    pb.set(xlim=(0, 3.6), ylim=(0, 4.0), xlabel=t['a_bx'], ylabel=t['a_by'])
    pb.set_xticks([0, 1, 2, 3]); pb.set_yticks([0, 1, 2, 3, 4])
    for q in (pa, pb):
        q.xaxis.label.set_size(9.5); q.yaxis.label.set_size(9.5)
        quiet(q, 'y')
    return fig


# ---------------------------------------------------------------- 9. ENCflow
def build_encflow(lang):
    t = T[lang]
    fig, ax = canvas(890, W)
    title(ax, t['e_title'], t['e_sub'])
    y0 = 172
    text(ax, 48, y0 - 28, t['e_in'], 9.8, color=MUTED, va='center')
    text(ax, 1160, y0 - 28, t['e_out'], 9.8, color=MUTED, va='center')
    cx, cw = 440, 610
    lh = 372                                              # long waves
    rect(ax, cx, y0, cw, lh, LONG, GRID, 1.3, z=1)
    text(ax, cx + 26, y0 + 22, t['e_long'][0], 12.5, weight='bold')
    text(ax, cx + cw - 26, y0 + 28, t['e_long'][1], 9.8, color=MUTED, ha='right')
    text(ax, cx + 26, y0 + 72, t['e_long'][2], 10)
    ripple(ax, cx + 26, cx + cw - 26, y0 + 172, 9, 520, lw=2.6)
    rect(ax, cx + 26, y0 + 222, cw - 52, 124, WHITE, GRID, 1.1, z=3)
    text(ax, cx + 46, y0 + 240, t['e_disp'][0], 10.8, weight='bold')
    text(ax, cx + cw - 46, y0 + 244, t['e_disp'][1], 9.4, color=MUTED, ha='right')
    text(ax, cx + 46, y0 + 284, t['e_disp'][2], 9.8)
    sy = y0 + lh + 92
    sh = 214
    rect(ax, cx, sy, cw, sh, SHORT, GRID, 1.3, z=1)
    text(ax, cx + 26, sy + 22, t['e_short'][0], 12.5, weight='bold')
    text(ax, cx + cw - 26, sy + 28, t['e_short'][1], 9.8, color=MUTED, ha='right')
    text(ax, cx + 26, sy + 72, t['e_short'][2], 10)
    ripple(ax, cx + 26, cx + cw - 26, sy + 172, 9, 62, color=ORANGE, lw=2.4)
    a, b = y0 + lh, sy
    arrow(ax, [(cx + 170, a + 8), (cx + 170, b - 8)], BLUE, 3.6, size=20, z=9)
    text(ax, cx + 194, (a + b) / 2, t['e_down'], 10, va='center')
    arrow(ax, [(cx + 400, b - 8), (cx + 400, a + 8)], ORANGE, 3.6, size=20, z=9)
    text(ax, cx + 424, (a + b) / 2, t['e_up'], 10, va='center')
    for k, (s, yy) in enumerate(zip(t['e_inl'], (y0 + 40, y0 + 146, y0 + 252, sy + 70))):
        hh = 70 if k < 3 else 110
        rect(ax, 48, yy - 6, 292, hh, WHITE, GRID, 1.2, z=2)
        text(ax, 66, yy - 6 + hh / 2, s, 9.8, va='center')
        arrow(ax, [(346, yy - 6 + hh / 2), (cx - 8, yy - 6 + hh / 2)], INK, 2.0, size=13, z=9)
    for k, s in enumerate(t['e_outl']):
        yy = y0 + 28 + 82 * k
        rect(ax, 1160, yy, 292, 66, WHITE, GRID, 1.2, z=2)
        text(ax, 1178, yy + 33, s, 9.8, va='center')
        ax.annotate('', (cx + cw + 8, yy + 33), (1152, yy + 33), arrowprops=dict(arrowstyle='<|-|>', color=INK, lw=2.0, mutation_scale=13), zorder=9)
    return fig


FIGS = [('coastwave_spectrum', build_spectrum), ('coastwave_orbits', build_orbits), ('coastwave_speed', build_speed), ('coastwave_nearshore', build_nearshore),
        ('coastwave_surf', build_surf), ('coastwave_long', build_long), ('coastwave_compound', build_compound), ('coastwave_sum', build_sum), ('coastwave_encflow', build_encflow)]


def draw(lang):
    return draw_all(FIGS, lang)


# ---------------------------------------------------------------- estimates quoted in the page
def wind_setup(speed, h, fetch=5.0e4, drag=0.0025, rho_air=1.225, rho=1025.0):
    """Rise (m) of the sea at the end of a fetch of constant depth under a steady wind."""
    return rho_air * drag * speed ** 2 * fetch / (rho * G * h)


def runup(h0, period, beach):
    """Level exceeded by 2 % of the run-ups, set-up included (Stockdon et al. 2006)."""
    l0 = G * period ** 2 / (2 * math.pi)
    if beach / math.sqrt(h0 / l0) < 0.3:
        return 0.043 * math.sqrt(h0 * l0)
    return 1.1 * (0.35 * beach * math.sqrt(h0 * l0) + math.sqrt(h0 * l0 * (0.563 * beach ** 2 + 0.004)) / 2)


def refracted(h0, period, angle):
    """Angle (deg) at the breaking depth of a wave that comes in at angle in deep water."""
    c0 = G * period / (2 * math.pi)
    return math.degrees(math.asin(math.sin(math.radians(angle)) * speed(period, breaker_height(h0, period) / 0.78) / c0))


if __name__ == '__main__':
    for r in (1 / 2, 1 / 20, 1 / 25):
        kh = 2 * math.pi * r
        print('depth/length %.2f: speed / deep-water formula %.3f, speed / long-wave formula %.3f' % (r, math.sqrt(math.tanh(kh) / 1.0), math.sqrt(math.tanh(kh) / kh)))
    print('motion at half a wavelength: %.1f %%' % (100 * math.exp(-math.pi)))
    for per, h0 in ((8, 1.0), (10, 3.0)):
        hb = breaker_height(h0, per)
        print('waves of %g m, %d s: offshore %.0f m, %.1f m/s, group %.1f m/s; breaks %.2f m high in %.1f m; 30 deg offshore -> %.0f deg' %
              (h0, per, G * per ** 2 / (2 * math.pi), G * per / (2 * math.pi), G * per / (4 * math.pi), hb, hb / 0.78, refracted(h0, per, 30)))
        for h in (100, 50, 20, 10, 5, 3, 2):
            c = float(speed(per, h))
            print('  %3d m deep: length %.0f m, speed %.1f m/s (%.2f of the long-wave formula), height %.2f m' % (h, c * per, c, c / math.sqrt(G * h), float(shoaled(h0, per, h)[0])))
    z = np.arange(3.0, 60.0, 0.1)
    q = shoaled(1.0, 8.0, z)[0]
    print('  lowest %.2f m in %.0f m of water' % (q.min(), z[q.argmin()]))
    for h, a in ((10, 3), (20, 8), (10, 8)):
        print('%d s in %d m: length %.0f m' % (a, h, float(length(a, h))))
    cg = G * 15 / (4 * math.pi)
    print('swell of 15 s: wave %.1f m/s, group %.1f m/s = %.0f km/h, 2000 km in %.0f h' % (2 * cg, cg, 3.6 * cg, 2000 / (3.6 * cg)))
    for h0, per in ((1.0, 8.0), (3.0, 10.0)):
        for a in (0, 10, 30):
            p = beach_profile(hm0=h0, T=per, th0=a, slope=1 / 50, x0=-600.0)
            at = lambda d: float(np.interp(-d, -p['h'], p['Hm0']))
            print('beach, %g m %g s %2d deg: set-up %.2f m, lowest %.3f m, longshore %.2f m/s at %.0f m, undertow up to %.2f m/s, highest %.2f m at %.0f m; height in 2.5 / 1 m of water %.2f / %.2f m' %
                  (h0, per, a, p['eta'][-1], p['eta'].min(), np.nanmax(p['vL']), -p['x'][np.nanargmax(p['vL'])] if a else 0, np.nanmax(p['usx']), p['Hm0'].max(), -p['x'][p['Hm0'].argmax()], at(2.5), at(1.0)))
    print('run-up of the storm waves (3 m, 10 s): beach 1/50 %.1f m, 1/10 %.1f m' % (runup(3.0, 10.0, 0.02), runup(3.0, 10.0, 0.1)))
    for h in (4000, 200, 50, 10):
        c = math.sqrt(G * h)
        print('tsunami of 20 min in %d m: %.0f km/h, %.0f km long, height x %.1f' % (h, 3.6 * c, c * 1.2, green(h)))
    print('water above the mean level in one crest, 1 m high in 5 m of water: 8 s %.0f m3/m, 20 min %.0f m3/m' % (0.5 * float(length(8, 5)) / math.pi, 0.5 * math.sqrt(G * 5) * 1200 / math.pi))
    print('wind set-up over 50 km:', ', '.join('%d m/s in %d m %.2f m' % (w, h, wind_setup(w, h)) for w, h in ((30, 50), (30, 20), (30, 10), (40, 20))))
    print('seiche:', ', '.join('%g km, %g m: %.0f min' % (a / 1000, h, bay_period(a, h) / 60) for a, h in ((5000, 10), (10000, 20), (50000, 20), (1700, 3.1))))
    for sea in (0.0, 1.5):
        x, e = backwater(4.0, sea)
        print('river, sea %.1f m:' % sea, ', '.join('%.1f km %.2f' % (d, float(np.interp(1000 * d, x, e))) for d in (0, 0.5, 1, 2, 3)))
    print('slope needed at 2.0 and 3.5 m: %.1f times' % ((3.5 / 2) ** (10 / 3)))
    for u in (0.5, 1.0, 1.5, 2.0, -1.0):
        print('current %.1f m/s against waves in 3 m of water:' % u, ', '.join('%d s %s' % (per, ('%.2f' % r) if (r := on_current(per, 3.0, -u)) else 'stopped') for per in (3, 5, 8)))
    print('stopped at', ', '.join('%d s %.2f m/s' % (per, stopping_speed(per, 3.0)) for per in (3, 5, 8)))
    print('work of a 2 m grid against 10 m: %d times' % ((10 / 2) ** 3))
