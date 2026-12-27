"""landscape_*: figures for docs/users_guide/landscape.md (ja/en), the primer on erosion of slopes and long-term landforms.

Eight figures, no ENCflow output: (1) who raises and who lowers the ground, and how fast, (2) how rain and overland flow detach
soil, (3) slow creep of soil, a scarp and a rounded hill, (4) soil thickness as a balance, (5) why valleys grow and what sets
their spacing, (6) a river cutting rock with its gravel, (7) retreat of cliffs and solution of limestone, (8) the two clocks and
the three surfaces in ENCflow.  The curves are the formulas quoted in the page; the maps of (5b) come from the small model in this
script (uplift, stream incision K A^0.5 S and linear creep on a 5 m grid), not from ENCflow.

Regenerate only this page with make_guide_figs.py landscape.
`python3 fig_landscape.py` prints the estimates quoted in the page.
"""
import math
import numpy as np
from matplotlib.patches import Ellipse
from _primer import (W, G, GRID, WHITE, PANEL, VIOLET, SOIL, SOIL_EDGE, ROCK, DEPOSIT, MUD, BLUE, ORANGE, INK, MUTED, RULE, WATER,
                     canvas, plot_axes, text, line, arrow, kblock, title, quiet, poly, rect, grain, badge, dim, ripple, draw_all)
from fig_river_banks import Clipped
from fig_coastal_sediment import smooth

GRASS, LIME, SKY = '#7d9a5c', '#d9dccb', '#eef4fb'
YR = 365.25 * 86400

T = {
    'ja': {
        # 1 overview
        'o_title': '地形は、持ち上がる速さと削られる速さの差で決まる',
        'o_sub': '(a) は断面の模式図。(b) は、文献の値をならべたもの(本文の表)。目盛りは、1 つ右へ行くごとに 10 倍。',
        'o_a': '(a) 地面を動かすもの',
        'o_items': ['地面が、下から持ち上がる(隆起)', '岩が崩れて、土になる(風化)', '土が、ゆっくり下る(クリープ)', '雨が、土の粒をはじき、流す',
                    '水が集まる所に、谷ができる', '川が、砂利で岩を削る(下刻)', '崖が崩れて、後ろへ下がる', '石灰岩が、水に溶ける'],
        'o_b': '(b) 速さをくらべる', 'o_bx': '1 年に変わる高さ (mm)', 'o_bx2': '100 万年では',
        'o_top': ['10 cm', '1 m', '10 m', '100 m', '1 km', '10 km'],
        'o_rows': ['隆起(日本の、過去 10 万年)', '侵食: 高い山', '侵食: 土に覆われた丘', '侵食: 古く平らな大陸', '石灰岩が溶ける', '岩から土ができる', '侵食: 草や林の土地', '侵食: 耕した畑'],
        # 2 rain
        'r_title': '雨は、粒をはじき、流れになって、土を運ぶ',
        'r_sub': '(a)・(b) は模式図。(c) は、しみ込まずに残る雨 40 mm/h、勾配 0.2、粗度 0.05 で計算した値。',
        'r_a': '(a) 斜面の上から下へ',
        'r_z': [('雨粒がはじく', '粒が飛び散る。\n坂では、下へ多く飛ぶ'), ('うすく流れる', '力が弱く、浮いた粒を\n運ぶだけ'), ('細い溝(リル)', '流れが集まり、\n底を削りはじめる'), ('深い溝(ガリー)', '溝が集まり、\n耕しても消えない')],
        'r_side': '横から', 'r_top': '上から',
        'r_b': '(b) 地面を流れる水が、できるわけ',
        'r_2': [('しみ込むより、雨が強い', 'かたい土、裸の畑。\n斜面のどこでも起こる'), ('土が、水でいっぱい', '谷の近くの低い所。\n弱い雨でも起こる')],
        'r_full': '地下水の面',
        'r_c': '(c) 流れが地面を押す力', 'r_cx': '尾根からの距離 (m)', 'r_cy': '押す力 (Pa)',
        'r_l': ['溝に集まる(10 倍)', 'うすく広がる'], 'r_th': '土が動き出す力(仮に 3 Pa)', 'r_no': '尾根の近くは、\nうすい流れでは削れない',
        # 3 creep
        'c_title': '土は、流れがなくても、ゆっくり下る',
        'c_sub': '(a) は模式図。(b)・(c) は、下る量が勾配に比例する式で計算した値(D = 0.005 m²/年)。(b)・(c) は縦を大きく描く。',
        'c_a': '(a) 持ち上がって、下りる',
        'c_s': ['霜や水で、土がふくらむ', '地面に直角に、持ち上がる', '真下に、下りる', '少しずつ、下へ進む'],
        'c_b': '(b) 高さ 5 m の段差が、丸くなる', 'c_bx': '段差からの距離 (m)', 'c_by': '高さ (m)', 'c_t': ['はじめ', '1,000 年', '1 万年', '10 万年'],
        'c_c': '(c) 例の丘: 下るほど、運ぶ土が増える', 'c_cx': '尾根からの距離 (m)', 'c_cy': '谷からの高さ (m)', 'c_q': '← 幅 1 m を、1 年に通る土の量', 'c_u': 'L', 'c_n': '運ぶ土が増える分だけ、\n下ほど急になる → 丸い丘',
        # 4 soil
        's_title': '土の厚さは、できる速さと、なくなる速さで決まる',
        's_sub': '(a) は、裸の岩で 50 mm/千年、厚さ 0.5 m ごとに 1/2.7 になる式で計算した値。(b) は断面の模式図。',
        's_a': '(a) 厚いほど、下の岩は土になりにくい', 's_ax': '土の厚さ (m)', 's_ay': '土ができる速さ(mm/千年)',
        's_e': ['削られる速さ 60', '削られる速さ 20', '削られる速さ 5'], 's_h': ['0.46 m', '1.15 m'],
        's_b': '(b) つり合う厚さ',
        's_3': [('ゆっくり削られる', '厚い土。\nつり合いは 1.15 m'), ('例の丘', 'つり合いは 0.46 m'), ('速く削られる', '土ができるより速い。\n岩がむき出しになる')],
        's_soil': '土', 's_rock': '岩',
        # 5 valley
        'v_title': '谷は、水が集まる所に育つ',
        'v_sub': '(a) は断面の模式図。(b) は、隆起・流れの侵食・クリープだけの小さな模型で計算した等高線(1 m ごと)。ENCflow の計算ではない。',
        'v_a': '(a) 掘る力と、埋める力',
        'v_2': [('水が集まり、掘る', 'くぼみには水が集まり、\nもっと深くなる'), ('土が下り、埋める', 'まわりの土がくぼみへ下り、\n浅くなる')],
        'v_b': '(b) 同じ山を、クリープの強さだけ変えて計算すると',
        'v_m': ['クリープが弱い(D = 0.002 m²/年): 谷が並ぶ', 'クリープが強い(D = 0.03 m²/年): 谷ができない'], 'v_river': '川', 'v_len': '600 m',
        'v_c': '(c) 川の縦断', 'v_cx': '川の頭からの距離 (km)', 'v_cy': '高さ (m)', 'v_cn': ['水が少ない上流は、\n急でないと削れない', '水が多い下流は、\nゆるくても削れる'],
        # 6 bedrock
        'k_title': '川は、砂利で岩を削る',
        'k_sub': '(a) は模式図。(b) は「道具と覆い」の式、(c) は流れの侵食が勾配と水の量で決まる式で計算した値。',
        'k_a': '(a) 砂利の量と、岩の削れ方',
        'k_3': [('砂利が少ない', '岩をたたく道具が足りない'), ('半分だけ覆う', '道具があり、岩も見えている。\nいちばん速く削れる'), ('砂利が多い', '砂利が岩を覆って、守る')],
        'k_b': '(b) 削れる速さ', 'k_bx': '流れてくる砂利 ÷ 運べる砂利', 'k_by': '削れる速さ(最大を 1)',
        'k_c': '(c) 下流が下がると、段が上流へ進む', 'k_cx': '河口からの距離 (km)', 'k_cy': '川底の高さ (m)', 'k_ct': ['はじめ', '1 万年', '5 万年', '20 万年'], 'k_drop': '下流が、100 m 下がる',
        # 7 cliff
        'f_title': '崖は後ろへ下がり、石灰岩は溶ける',
        'f_sub': '断面の模式図。',
        'f_a': '(a) かたい岩が載った崖',
        'f_1': [('下の軟らかい岩が削れる', '上のかたい岩が、\n張り出す'), ('支えを失って、落ちる', '崖は、立ったまま\n後ろへ下がる'), ('落ちた岩が、裾を守る', '片づくまで、\n崖は下がらない')],
        'f_b': '(b) 石灰岩の台地',
        'f_2': [('雨が、岩を溶かす', '面全体が、\n少しずつ下がる'), ('割れ目に、水が集まる', 'くぼみと穴ができ、\n水は地下へ消える'), ('溶け残る', '塔や柱のような岩が\n残る')],
        'f_hard': 'かたい岩', 'f_soft': '軟らかい岩',
        # 8 step
        'e_title': 'ENCflow の 2 つの時計と、3 つの面',
        'e_sub': '(a) の回数は説明のためのもの。(b) は、機能ごとに、断面のどの面が動くか。',
        'e_a': '(a) 水の時計と、地形の時計',
        'e_w': '水の時計', 'e_g': '地形の時計', 'e_wn': '雨と流れを、0.1 秒〜数秒ごとに計算する', 'e_gn': '何回かに 1 回、地形を更新する。\n1 回分を、morfac 倍の長さとして数える',
        'e_b': '(b) 動く面',
        'e_p': [('水の流れで削る', 'f_wash・f_suspend\nf_fluvial', '地面が下がり、土が減る'), ('流れなしで削る・下る', 'f_creep・f_splash\nf_rockfall', '地面が動く\n(f_creep は、既定では\n土の厚さを変えない)'),
                ('岩が土に変わる', 'f_wthr', '地面はそのまま。\n岩の面が下がる'), ('川が岩を削る', 'f_rockinc', '岩の面が下がる'), ('持ち上がる', 'f_uplift', '両方の面が上がる'), ('岩が溶ける', 'f_dissol', '両方の面が下がる')],
        'e_z': '地面(Z)', 'e_s': '土(Sd)', 'e_r': '岩の面(Z − Sd)', 'e_old': '点線: 動く前',
    },
    'en': {
        'o_title': 'Landforms follow the difference between uplift and erosion',
        'o_sub': '(a) is a schematic section. (b) collects values from the literature (table in the text). Each step to the right is ten times faster.',
        'o_a': '(a) What moves the ground',
        'o_items': ['The ground is raised from below (uplift)', 'Rock breaks down into soil (weathering)', 'Soil moves slowly downhill (creep)', 'Rain knocks soil grains loose and washes them away',
                    'Valleys form where water gathers', 'Rivers cut rock with their gravel (incision)', 'Cliffs collapse and retreat', 'Limestone dissolves in water'],
        'o_b': '(b) How fast', 'o_bx': 'change of height in a year (mm)', 'o_bx2': 'in a million years',
        'o_top': ['10 cm', '1 m', '10 m', '100 m', '1 km', '10 km'],
        'o_rows': ['Uplift (Japan, last 100,000 yr)', 'Erosion: high mountains', 'Erosion: soil-covered hills', 'Erosion: old, flat continents', 'Limestone dissolving', 'Rock turning into soil', 'Erosion: grass and woodland', 'Erosion: ploughed fields'],
        'r_title': 'Rain knocks grains loose, gathers into flow and carries soil away',
        'r_sub': '(a) and (b) are schematic. (c) is computed for 40 mm/h of rain that does not soak in, slope 0.2 and roughness 0.05.',
        'r_a': '(a) From the top of a slope to its foot',
        'r_z': [('Raindrop splash', 'Grains fly out, mostly\ndownhill on a slope'), ('Sheet flow', 'Too weak to cut: it only\ncarries loose grains'), ('Rills', 'Flow gathers and\nstarts to cut the bed'), ('Gullies', 'Rills join into channels\nthat ploughing cannot erase')],
        'r_side': 'from the side', 'r_top': 'from above',
        'r_b': '(b) Why water runs over the ground',
        'r_2': [('Rain faster than it soaks in', 'Hard soil and bare fields,\nanywhere on the slope'), ('Soil already full of water', 'Low ground near valleys,\neven in light rain')],
        'r_full': 'groundwater level',
        'r_c': '(c) Force of the flow on the ground', 'r_cx': 'distance from the ridge (m)', 'r_cy': 'force (Pa)',
        'r_l': ['gathered in a rill (10 times)', 'spread thinly'], 'r_th': 'force that moves the soil (assumed 3 Pa)', 'r_no': 'near the ridge a thin\nflow cannot cut',
        'c_title': 'Soil moves slowly downhill even without flowing water',
        'c_sub': '(a) is schematic. (b) and (c) are computed with transport proportional to the slope (D = 0.005 m²/yr); heights are exaggerated.',
        'c_a': '(a) Up and down again',
        'c_s': ['Frost or water swells the soil', 'It lifts square to the slope', 'It settles straight down', 'Step by step, downhill'],
        'c_b': '(b) A 5 m step becomes round', 'c_bx': 'distance from the step (m)', 'c_by': 'height (m)', 'c_t': ['start', '1,000 yr', '10,000 yr', '100,000 yr'],
        'c_c': '(c) The example hill: more soil to carry further down', 'c_cx': 'distance from the ridge (m)', 'c_cy': 'height above the valley (m)', 'c_q': '← soil passing a width of 1 m in a year', 'c_u': 'L', 'c_n': 'More soil needs a steeper\nslope: the hill is round',
        's_title': 'Soil thickness is a balance between making and losing soil',
        's_sub': '(a): 50 mm per 1000 yr on bare rock, divided by 2.7 for every 0.5 m of soil. (b): schematic sections.',
        's_a': '(a) Thicker soil slows the rock below', 's_ax': 'soil thickness (m)', 's_ay': 'soil production (mm per 1000 yr)',
        's_e': ['erosion rate 60', 'erosion rate 20', 'erosion rate 5'], 's_h': ['0.46 m', '1.15 m'],
        's_b': '(b) Thickness in balance',
        's_3': [('Slow erosion', 'Thick soil,\nbalanced at 1.15 m'), ('The example hill', 'Balanced at 0.46 m'), ('Fast erosion', 'Soil cannot keep up:\nbare rock')],
        's_soil': 'soil', 's_rock': 'rock',
        'v_title': 'Valleys grow where water gathers',
        'v_sub': '(a): schematic sections. (b): contours (every 1 m) from a small model with uplift, erosion by flow and creep only; not an ENCflow run.',
        'v_a': '(a) Digging and filling',
        'v_2': [('Water gathers and digs', 'A hollow collects water\nand becomes deeper'), ('Soil creeps in and fills', 'Soil moves in from around\nand makes it shallower')],
        'v_b': '(b) The same mountain with weak and strong creep',
        'v_m': ['Weak creep (D = 0.002 m²/yr): rows of valleys', 'Strong creep (D = 0.03 m²/yr): no valleys'], 'v_river': 'river', 'v_len': '600 m',
        'v_c': '(c) Profile along a river', 'v_cx': 'distance from the head of the river (km)', 'v_cy': 'height (m)', 'v_cn': ['little water upstream:\ncuts only where steep', 'much water downstream:\ncuts even where gentle'],
        'k_title': 'A river cuts rock with its gravel',
        'k_sub': '(a) is schematic. (b): the tools-and-cover formula. (c): erosion set by slope and amount of water.',
        'k_a': '(a) How much gravel, how much cutting',
        'k_3': [('Little gravel', 'Too few tools to hit the rock'), ('Half covered', 'Tools and bare rock: the\nfastest cutting'), ('Much gravel', 'Gravel covers and protects\nthe rock')],
        'k_b': '(b) Rate of cutting', 'k_bx': 'gravel supplied / gravel the flow can carry', 'k_by': 'rate (largest = 1)',
        'k_c': '(c) A drop downstream moves upstream as a step', 'k_cx': 'distance from the mouth (km)', 'k_cy': 'height of the bed (m)', 'k_ct': ['start', '10,000 yr', '50,000 yr', '200,000 yr'], 'k_drop': 'the lower end drops 100 m',
        'f_title': 'Cliffs retreat, limestone dissolves',
        'f_sub': 'Schematic sections.',
        'f_a': '(a) A cliff with a hard cap',
        'f_1': [('The soft rock below wears away', 'The hard rock above\noverhangs'), ('It falls', 'The cliff stays steep\nand steps back'), ('Fallen rock guards the foot', 'No further retreat until\nit is cleared away')],
        'f_b': '(b) A limestone plateau',
        'f_2': [('Rain dissolves the rock', 'The whole surface\nsinks slowly'), ('Water gathers in cracks', 'Hollows and holes form and\nwater goes underground'), ('What is left', 'Towers and pillars\nof rock remain')],
        'f_hard': 'hard rock', 'f_soft': 'soft rock',
        'e_title': 'Two clocks and three surfaces in ENCflow',
        'e_sub': 'The number of steps in (a) is only an example. (b) shows which surface each function moves.',
        'e_a': '(a) The clock of the water and the clock of the ground',
        'e_w': 'water', 'e_g': 'ground', 'e_wn': 'rain and flow every 0.1 s to a few seconds', 'e_gn': 'The ground is updated once in several steps.\nEach update counts as morfac times as long',
        'e_b': '(b) The surfaces that move',
        'e_p': [('Flowing water cuts', 'f_wash, f_suspend\nf_fluvial', 'The ground is lowered,\nthe soil gets thinner'), ('Without flowing water', 'f_creep, f_splash\nf_rockfall', 'The ground moves\n(f_creep: by default\nSd does not change)'),
                ('Rock turns into soil', 'f_wthr', 'The ground stays,\nthe rock surface sinks'), ('A river cuts rock', 'f_rockinc', 'The rock surface sinks'), ('Uplift', 'f_uplift', 'Both surfaces rise'), ('Rock dissolves', 'f_dissol', 'Both surfaces sink')],
        'e_z': 'ground (Z)', 'e_s': 'soil (Sd)', 'e_r': 'rock surface (Z − Sd)', 'e_old': 'dashed: before',
    },
}


# ---------------------------------------------------------------- estimates quoted in the page
D0 = 0.005                      # creep coefficient (m2/yr)
U0 = 0.02e-3                    # lowering of the valley of the example hill (m/yr)
P0, HS = 50e-6, 0.5             # soil production on bare rock (m/yr) and its decay depth (m)


def sheet(x, excess=40.0, slope=0.2, n=0.05, gather=1.0):
    """Depth (m), bed shear (Pa) and unit discharge (m2/s) of steady overland flow x metres below the ridge."""
    q = excess / 3.6e6 * np.asarray(x, float) * gather
    h = (q * n / math.sqrt(slope)) ** 0.6
    return h, 1000 * G * h * slope, q


def soil_balance(e):
    """Steady soil thickness (m) for an erosion rate e (m/yr); None if rock is bare."""
    return HS * math.log(P0 / e) if e < P0 else None


def scarp(x, years, height=5.0, d=D0):
    x = np.asarray(x, float)
    if years <= 0:
        return np.where(x < 0, height, 0.0)
    return height / 2 * np.vectorize(math.erfc)(x / (2 * math.sqrt(d * years)))


def hill(x, u=U0, half=50.0, d=D0):
    return u * (half ** 2 - np.asarray(x, float) ** 2) / (2 * d)


def ridges(d, k=1.0e-4, u=1.0e-4, nx=120, ny=49, dx=5.0, dt=2000.0, steps=500, seed=3):
    """Ridge between two rivers (first and last rows): uplift u, stream incision k A^0.5 S (implicit) and creep d."""
    rng = np.random.default_rng(seed)
    z = rng.random((ny, nx)) * 0.5
    z[0] = z[-1] = 0.0
    nbr = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    n = nx * ny
    idx = np.arange(n).reshape(ny, nx)
    nsub = int(math.ceil(dt * d / (0.2 * dx * dx)))
    for _ in range(steps):
        z[1:-1] += u * dt
        best, rcv, rl = np.zeros((ny, nx)), idx.copy(), np.full((ny, nx), dx)
        for a, b in nbr:
            dist = dx * math.hypot(a, b)
            s = (z - np.roll(np.roll(z, -a, 0), -b, 1)) / dist
            if a:
                s[0 if a < 0 else -1] = -1
            m = s > best
            best[m], rcv[m], rl[m] = s[m], np.roll(np.roll(idx, -a, 0), -b, 1)[m], dist
        rcv[0], rcv[-1] = idx[0], idx[-1]
        order, r, area = np.argsort(z.ravel())[::-1].tolist(), rcv.ravel().tolist(), [dx * dx] * n
        for i in order:
            if r[i] != i:
                area[r[i]] += area[i]
        f, zl = (k * np.sqrt(area) * dt / rl.ravel()).tolist(), z.ravel().tolist()
        for i in reversed(order):
            j = r[i]
            if j != i and zl[j] < zl[i]:
                zl[i] = (zl[i] + f[i] * zl[j]) / (1 + f[i])
        z = np.array(zl).reshape(ny, nx)
        z[0] = z[-1] = 0.0
        for _ in range(nsub):
            z[1:-1] += d * dt / nsub / dx ** 2 * (z[2:] + z[:-2] + np.roll(z, 1, 1)[1:-1] + np.roll(z, -1, 1)[1:-1] - 4 * z[1:-1])
    return z, np.asarray(area).reshape(ny, nx)


def river_profile(length=20.0e3, u=1.0e-3, k=1.0e-5, m=0.5, n=600):
    """Steady long profile z(x) of a river (x from the head, m) with drainage area 6.7 x^1.67 (Hack) and erosion k A^m S."""
    x = np.linspace(300.0, length, n)
    s = u / (k * (6.7 * x ** 1.67) ** m)
    z = np.concatenate([np.cumsum((s[1:] + s[:-1])[::-1] / 2 * np.diff(x)[::-1])[::-1], [0.0]])
    return x, z, s


def step_position(years, length=20.0e3, k=1.0e-5, m=0.5):
    """Distance (m) from the mouth reached by a step that travels upstream at k A^m."""
    x, dt = length, 100.0
    for _ in range(int(years / dt)):
        x -= dt * k * (6.7 * max(x, 300.0) ** 1.67) ** m
    return length - x


# ---------------------------------------------------------------- drawing helpers
def falling(ax, x0, x1, y0, y1, n=14, length=26, lean=4, color='#8fb4e3', lw=1.5, z=6, seed=1):
    """Rain streaks in a box."""
    rng = np.random.default_rng(seed)
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n + rng.uniform(-4, 4)
        y = rng.uniform(y0, y1 - length)
        line(ax, [(x, y), (x - lean, y + length)], color, lw, z=z)


def tree(ax, x, y, s=1.0, face=GRASS, z=9):
    line(ax, [(x, y), (x, y - 16 * s)], SOIL_EDGE, 2.2 * s, z=z)
    ax.add_patch(Ellipse((x, y - 24 * s), 19 * s, 25 * s, facecolor=face, edgecolor='none', zorder=z + 0.1))


def shade(ax, top, base, face, edge=None, lw=1.4, z=3):
    """Fill between a polyline and a lower level (number) or a second polyline."""
    top = [tuple(p) for p in top]
    low = [(top[-1][0], base), (top[0][0], base)] if np.isscalar(base) else [tuple(p) for p in base][::-1]
    poly(ax, top + low, face, z=z)
    if edge:
        line(ax, top, edge, lw, z=z + 0.5)


# ---------------------------------------------------------------- 1. who moves the ground, and how fast
def build_overview(lang):
    t = T[lang]
    fig, ax = canvas(1290, W)
    title(ax, t['o_title'], t['o_sub'])
    text(ax, 48, 124, t['o_a'], 10.5, weight='bold')
    x0, y0, w, h = 48, 158, 1404, 420
    P = lambda a, b: (x0 + a, y0 + b)
    g = [P(0, 206), P(44, 176), P(70, 164), P(104, 124), P(128, 110), P(160, 70), P(184, 52), P(206, 26)]
    g2 = [P(206, 26), P(230, 66), P(252, 88), P(284, 142), P(306, 168), P(344, 232), P(360, 246), P(384, 282)]
    chan = [P(384, 282), P(398, 300), P(440, 300), P(454, 282)]
    hillr = smooth([P(454, 282), P(520, 222), P(620, 176), P(720, 168), P(820, 198), P(880, 246)], 300)
    gully = [P(880, 246), P(896, 292), P(912, 252)]
    foot = smooth([P(912, 252), P(1000, 262), P(1056, 262)], 60)
    cliff = [P(1056, 262), P(1086, 236), P(1096, 226), P(1100, 128), P(1108, 100), P(1404, 100)]
    ground = [tuple(p) for p in list(g) + g2[1:] + chan[1:] + list(hillr)[1:] + gully[1:] + list(foot)[1:] + cliff[1:]]
    with Clipped(ax, x0, y0, w, h):
        rect(ax, x0, y0, w, h, SKY, z=0)
        poly(ax, ground + [P(1404, 420), P(0, 420)], ROCK, z=2)
        # soil cover of the round hill and thin soil on the mountain
        th = np.interp([p[0] for p in hillr], [x0 + 454, x0 + 560, x0 + 720, x0 + 880], [6, 22, 30, 12])
        poly(ax, list(map(tuple, hillr)) + [(px, py + d) for (px, py), d in zip(hillr, th)][::-1], DEPOSIT, z=3)
        line(ax, [(px, py + d) for (px, py), d in zip(hillr, th)], SOIL_EDGE, 1.0, ls=(0, (4, 3)), z=4)
        poly(ax, [tuple(p) for p in foot] + [P(1056, 276), P(912, 268)], DEPOSIT, z=3)
        # cap rock, talus, limestone
        poly(ax, [P(1100, 128), P(1108, 100), P(1250, 100), P(1250, 128)], '#a8a196', SOIL_EDGE, 1.0, z=3)
        poly(ax, [P(1250, 100), P(1404, 100), P(1404, 240), P(1250, 240)], LIME, SOIL_EDGE, 1.0, z=3)
        for a, b, c in ((1064, 256, 7), (1076, 246, 6), (1086, 238, 5), (1052, 258, 5)):
            grain(ax, *P(a, b), c, '#a8a196', z=6)
        for a in (1290, 1330, 1372):
            line(ax, [P(a, 100), P(a + 4, 150), P(a - 5, 196), P(a, 240)], SOIL_EDGE, 1.0, z=5)
        poly(ax, [P(1322, 100), P(1330, 126), P(1340, 100)], SKY, z=5)
        line(ax, [P(1322, 100), P(1330, 126), P(1340, 100)], INK, 1.5, z=6)
        line(ax, [p for p in ground if p[0] < x0 + 1321], INK, 1.6, z=6)
        line(ax, [P(1340, 100), P(1404, 100)], INK, 1.6, z=6)
        # river
        poly(ax, [P(390, 290), P(398, 300), P(440, 300), P(448, 290)], BLUE, z=7)
        for a in (406, 419, 432):
            grain(ax, *P(a, 297), 3.4, z=8)
        for a in (30, 62, 520, 566, 690, 770, 836, 960, 1010):
            j = min(range(len(ground)), key=lambda i: abs(ground[i][0] - x0 - a))
            tree(ax, x0 + a, ground[j][1] + 1, 0.9 if a < 100 else 1.0)
        falling(ax, x0 + 580, x0 + 940, y0 + 26, y0 + 130, n=15, seed=4)
        # arrows: uplift, creep, incision
        for a in (180, 700, 1210):
            arrow(ax, [P(a, 404), P(a, 340)], MUTED, 6, size=26, z=9)
        arrow(ax, [P(560, 224), P(506, 262)], ORANGE, 3.0, size=16, z=10)
        arrow(ax, [P(826, 230), P(866, 262)], ORANGE, 3.0, size=16, z=10)
        arrow(ax, [P(419, 304), P(419, 338)], BLUE, 3.0, size=16, z=10)
    rect(ax, x0, y0, w, h, 'none', GRID, 1.2, z=14)
    for k, (a, b) in enumerate(((220, 372), (690, 214), (532, 268), (640, 150), (896, 214), (376, 330), (1058, 170), (1286, 80))):
        badge(ax, *P(a, b), str(k + 1), INK)
    for k, s in enumerate(t['o_items']):
        c, r = divmod(k, 4)
        px, py = 66 + 716 * c, 618 + 46 * r
        badge(ax, px, py, str(k + 1), INK)
        text(ax, px + 32, py, s, 10.2, va='center')
    # (b) speeds
    y1 = 812
    text(ax, 48, y1, t['o_b'], 10.5, weight='bold')
    rows = [(0.1, 3.0, None), (0.1, 10.0, None), (0.001, 1.0, None), (0.0001, 0.01, None), (0.02, 0.1, None), (None, None, 0.017), (None, None, 0.013), (None, None, 1.5)]
    left = 420 if lang == 'ja' else 430
    pa = plot_axes(fig, left, y1 + 66, 1452 - left, 312)
    for k, (a, b, m) in enumerate(rows):
        c = MUTED if k in (0, 4, 5) else SOIL_EDGE
        if m is None:
            pa.plot([a, b], [k, k], color=c, lw=9, solid_capstyle='butt', zorder=5)
            if k == 3:
                pa.annotate('', (6.2e-5, k), (1.3e-4, k), arrowprops=dict(arrowstyle='-|>', color=c, lw=3, mutation_scale=17), zorder=6)
        else:
            pa.plot([m], [k], 'o', color=c, ms=10, zorder=6)
    pa.set_xscale('log')
    lo, hi = 5.5e-5, 20
    pa.set(xlim=(lo, hi), ylim=(7.6, -0.6), xlabel=t['o_bx'])
    pa.set_xticks([0.0001, 0.001, 0.01, 0.1, 1, 10]); pa.set_xticklabels(['0.0001', '0.001', '0.01', '0.1', '1', '10']); pa.set_yticks([])
    pa.minorticks_off()
    pa.xaxis.label.set_size(9.5)
    quiet(pa, 'x')
    pa.spines['left'].set_visible(False)
    for k, s in enumerate(t['o_rows']):
        text(ax, left - 16, y1 + 66 + 312 * (k + 0.6) / 8.2, s, 9.8, ha='right', va='center')
    for v, s in zip((1e-4, 0.001, 0.01, 0.1, 1, 10), t['o_top']):
        text(ax, left + (1452 - left) * math.log(v / lo) / math.log(hi / lo), y1 + 48, s, 9, color=MUTED, ha='center', va='center')
    text(ax, left - 16, y1 + 48, t['o_bx2'], 9, color=MUTED, ha='right', va='center')
    return fig


# ---------------------------------------------------------------- 2. rain and overland flow
def build_rain(lang):
    t = T[lang]
    fig, ax = canvas(1270, W)
    title(ax, t['r_title'], t['r_sub'])
    text(ax, 48, 124, t['r_a'], 10.5, weight='bold')
    x0, y0, w, h = 48, 158, 1404, 300
    P = lambda a, b: (x0 + a, y0 + b)
    bounds = [0, 250, 620, 1010, 1404]
    slope = lambda a: 86 + 0.118 * a + 14 * math.sin(math.pi * a / 1404)
    cut = lambda a: 0 if a < 620 else (12 * min(1, (a - 620) / 60) + 1.6 * math.sin(a / 19.) if a < 1010 else 40 + 2.5 * math.sin(a / 23.))
    bed = [P(a, slope(a) + cut(a)) for a in range(0, 1405, 4)]
    top = [P(a, slope(a)) for a in range(0, 1405, 4)]
    with Clipped(ax, x0, y0, w, h):
        rect(ax, x0, y0, w, h, SKY, z=0)
        shade(ax, top, y0 + h, SOIL, z=2)
        shade(ax, bed, y0 + h, DEPOSIT, SOIL_EDGE, 1.8, z=3)
        falling(ax, x0, x0 + w, y0 + 4, y0 + 92, n=44, seed=2)
        # splash
        for a in (66, 172):
            px, py = P(a, slope(a))
            line(ax, [(px + 5, py - 66), (px, py - 8)], '#8fb4e3', 3.0, z=7)
            for dx, hh in ((-34, 22), (-17, 34), (26, 36), (58, 25)):
                q = np.linspace(0, 0.86, 24)
                line(ax, [(px + dx * u, py - 4 * hh * u * (1 - u) - 1 + 0.118 * dx * u) for u in q], SOIL_EDGE, 1.2, ls=(0, (2, 2)), z=7)
                grain(ax, px + dx * 0.86, py - 4 * hh * 0.86 * 0.14 - 1 + 0.1 * dx, 5.0, z=8)
        # water: thin sheet, then the filled bottoms of rills and gullies
        water = [P(a, slope(a) - 1.0 - 4 * (a - 250) / 370) for a in range(250, 621, 4)]
        shade(ax, water, [P(a, slope(a)) for a in range(250, 621, 4)], BLUE, z=6)
        for r0, r1, d in ((620, 1010, 7), (1012, 1405, 13)):
            shade(ax, [P(a, slope(a) + cut(a) - d) for a in range(r0, r1, 4)], [P(a, slope(a) + cut(a)) for a in range(r0, r1, 4)], BLUE, z=6)
        line(ax, [P(a, slope(a)) for a in range(620, 1405, 4)], SOIL_EDGE, 1.2, ls=(0, (4, 3)), z=5)
    rect(ax, x0, y0, w, h, 'none', GRID, 1.2, z=14)
    text(ax, x0 + 14, y0 + h - 20, t['r_side'], 9.4, va='center', color=MUTED)
    # view from above
    yb, hb = y0 + h + 12, 150
    rng = np.random.default_rng(5)
    with Clipped(ax, x0, yb, w, hb):
        rect(ax, x0, yb, w, hb, SOIL, z=0)
        for i in range(90):
            gx, gy = rng.uniform(6, 244), rng.uniform(6, hb - 6)
            if gx > 110 or gy < hb - 36:
                grain(ax, x0 + gx, yb + gy, 2.0, z=3)
        rect(ax, x0 + 250, yb, 370, hb, '#d3dfe9', z=1)
        for k, yy in enumerate((18, 44, 66, 96, 128)):
            q = np.arange(620, 1012, 6)
            goal = (30, 30, 82, 82, 118)[k]
            c = [(x0 + a, yb + yy + (goal - yy) * max(0, (a - 800) / 210) ** 1.6 + 3 * math.sin(a / 21. + k)) for a in q]
            line(ax, c, BLUE, 2.4, z=4)
        rect(ax, x0 + 620, yb, 390, hb, SOIL, z=0.5)
        for yy, goal, lw in ((30, 72, 6), (82, 76, 7), (118, 80, 6)):
            q = np.arange(1010, 1210, 6)
            line(ax, [(x0 + a, yb + yy + (goal - yy) * ((a - 1010) / 200) ** 1.3) for a in q], BLUE, lw, z=4)
        line(ax, [(x0 + a, yb + 76 + 4 * math.sin(a / 30.)) for a in range(1200, 1406, 6)], BLUE, 12, z=5)
    rect(ax, x0, yb, w, hb, 'none', GRID, 1.2, z=14)
    text(ax, x0 + 14, yb + hb - 18, t['r_top'], 9.4, va='center', color=MUTED)
    for k in range(1, 4):
        line(ax, [(x0 + bounds[k], y0), (x0 + bounds[k], yb + hb)], MUTED, 1.0, ls=(0, (3, 4)), z=12)
    for k, (a, b) in enumerate(t['r_z']):
        px = x0 + bounds[k] + 6
        text(ax, px, yb + hb + 26, a, 10.2, weight='bold', va='center')
        kblock(ax, px, yb + hb + 46, b, bounds[k + 1] - bounds[k] - 14, 9.4)
    # (b) where the water comes from
    y1 = 790
    text(ax, 48, y1, t['r_b'], 10.5, weight='bold')
    for k, (a, b) in enumerate(t['r_2']):
        bx, by, bw, bh = 48 + 340 * k, y1 + 34, 318, 250
        with Clipped(ax, bx, by, bw, bh):
            rect(ax, bx, by, bw, bh, SKY, z=0)
            sl = [(bx + q, by + 84 + 104 * (q / bw) ** 0.9 if q < bw - 26 else by + 84 + 104 * ((bw - 26) / bw) ** 0.9 + 16) for q in range(0, bw + 1, 3)]
            shade(ax, sl, by + bh, SOIL, SOIL_EDGE, 1.7, z=2)
            falling(ax, bx + 10, bx + bw - 6, by + 4, by + 80, n=(18, 9)[k], seed=7 + k, lw=(2.0, 1.4)[k])
            river = [(px, py) for px, py in sl if px >= bx + bw - 26]
            shade(ax, [(px, py - 9) for px, py in river], [(px, py) for px, py in river], BLUE, z=6)
            if k == 0:
                shade(ax, [(px, py - 1 - 5 * (px - bx) / bw) for px, py in sl if px < bx + bw - 24], [p for p in sl if p[0] < bx + bw - 24], BLUE, z=6)
                for q in (60, 150, 240):
                    j = q // 3
                    arrow(ax, [(sl[j][0], sl[j][1] + 6), (sl[j][0], sl[j][1] + 28)], BLUE, 1.6, size=11, z=8)
            else:
                gw = [(px, max(py, by + 142 + 0.05 * (px - bx))) for px, py in sl]
                shade(ax, gw, by + bh, '#9fbfe6', z=3)
                line(ax, gw, BLUE, 1.5, ls=(0, (5, 3)), z=5)
                wet = [p for p, g0 in zip(sl, gw) if p[1] >= g0[1] - 0.5 and p[0] < bx + bw - 24]
                if wet:
                    shade(ax, [(px, py - 7) for px, py in wet], wet, BLUE, z=6)
                for q in (36, 90):
                    j = q // 3
                    arrow(ax, [(sl[j][0], sl[j][1] + 6), (sl[j][0], sl[j][1] + 34)], BLUE, 1.6, size=11, z=8)
                text(ax, bx + 12, by + 172, t['r_full'], 9, va='center')
        rect(ax, bx, by, bw, bh, 'none', GRID, 1.2, z=14)
        text(ax, bx + 2, by + bh + 24, a, 10, weight='bold', va='center')
        kblock(ax, bx + 2, by + bh + 44, b, bw, 9.4)
    # (c) force of the flow
    text(ax, 760, y1, t['r_c'], 10.5, weight='bold')
    pa = plot_axes(fig, 830, y1 + 42, 590, 330)
    x = np.linspace(0, 100, 300)
    pa.plot(x, sheet(x, gather=10)[1], color=BLUE, lw=2.8, zorder=5)
    pa.plot(x, sheet(x)[1], color=BLUE, lw=1.8, zorder=5)
    pa.axhline(3, color=SOIL_EDGE, lw=1.5, ls=(0, (5, 4)), zorder=4)
    xc = float(np.interp(3, sheet(x)[1], x))
    pa.axvspan(0, xc, color='#eef0f2', zorder=1)
    pa.set(xlim=(0, 100), ylim=(0, 40), xlabel=t['r_cx'], ylabel=t['r_cy'])
    pa.set_xticks([0, 25, 50, 75, 100]); pa.set_yticks([0, 10, 20, 30, 40])
    pa.xaxis.label.set_size(9.5); pa.yaxis.label.set_size(9.5)
    quiet(pa, 'y')
    pa.text(52, 26.4, t['r_l'][0], fontsize=9.6, ha='right', va='bottom', color=INK)
    pa.text(99, sheet(99)[1] + 0.9, t['r_l'][1], fontsize=9.6, ha='right', va='bottom', color=INK)
    pa.text(99, 2.4, t['r_th'], fontsize=9.2, ha='right', va='top', color=INK)
    pa.text(xc / 2 + 1, 38.5, t['r_no'], fontsize=9.0, ha='left' if lang == 'xx' else 'left', va='top', color=INK)
    return fig


# ---------------------------------------------------------------- 3. creep
def build_creep(lang):
    t = T[lang]
    fig, ax = canvas(1190, W)
    title(ax, t['c_title'], t['c_sub'])
    text(ax, 48, 124, t['c_a'], 10.5, weight='bold')
    for k, s in enumerate(t['c_s']):
        bx, by, bw, bh = 48 + 357 * k, 158, 333, 230
        up = (0, 34, 0, 0)[k]
        with Clipped(ax, bx, by, bw, bh):
            rect(ax, bx, by, bw, bh, SKY, z=0)
            sl = lambda q, d=0.0: (bx + q, by + 70 + 0.36 * q - d)
            shade(ax, [sl(q, 0) for q in (0, bw)], by + bh, ROCK, z=2)
            shade(ax, [sl(q, (6, 34, 0, 0)[k] * 1.06) for q in (0, bw)], [sl(q, -46) for q in (0, bw)], ('#cdd9e0', '#cdd9e0', DEPOSIT, DEPOSIT)[k], SOIL_EDGE, 1.8, z=3)
            n = (0.339, -0.941)
            xs = 118
            p0 = sl(xs)
            p1 = (p0[0] + 34 * n[0], p0[1] + 34 * n[1])
            p2 = (p1[0], sl(p1[0] - bx)[1])
            step = p2[0] - p0[0]
            if k == 0:
                grain(ax, p0[0], p0[1] - 10, 9, z=9)
                for q in (40, 200, 270):
                    a = sl(q, -22)
                    arrow(ax, [a, (a[0] + 24 * n[0], a[1] + 24 * n[1])], BLUE, 1.8, size=11, z=7)
            elif k == 1:
                line(ax, [sl(0), sl(bw)], MUTED, 1.2, ls=(0, (4, 4)), z=5)
                ax.add_patch(Ellipse((p0[0], p0[1] - 10), 18, 18, facecolor='none', edgecolor=MUTED, linewidth=1.2, linestyle=(0, (3, 2)), zorder=8))
                grain(ax, p1[0], p1[1] - 10, 9, z=9)
                arrow(ax, [(p0[0] + 4, p0[1] - 20), (p1[0] - 3, p1[1] - 2)], BLUE, 2.2, size=13, z=10)
            elif k == 2:
                line(ax, [sl(0, 36), sl(bw, 36)], MUTED, 1.2, ls=(0, (4, 4)), z=5)
                ax.add_patch(Ellipse((p1[0], p1[1] - 10), 18, 18, facecolor='none', edgecolor=MUTED, linewidth=1.2, linestyle=(0, (3, 2)), zorder=8))
                grain(ax, p2[0], p2[1] - 10, 9, z=9)
                arrow(ax, [(p1[0], p1[1] + 2), (p2[0], p2[1] - 21)], ORANGE, 2.2, size=13, z=10)
            else:
                for m in range(8):
                    px = p0[0] - 40 + m * 3.0 * step
                    if px < bx + bw - 14:
                        q = sl(px - bx)
                        grain(ax, q[0], q[1] - 10, 9, DEPOSIT if px + 3 * step > bx + bw - 14 or m == 7 else '#efe5d2', z=9 + 0.1 * m)
                q = sl(212, 36)
                arrow(ax, [(q[0] - 96, q[1] - 34), (q[0] + 24, q[1] + 9)], ORANGE, 3.0, size=17, z=10)
        rect(ax, bx, by, bw, bh, 'none', GRID, 1.2, z=14)
        badge(ax, bx + 18, by + bh + 28, str(k + 1), INK)
        text(ax, bx + 42, by + bh + 28, s, 9.8, va='center')
        if k < 3:
            arrow(ax, [(bx + bw + 2, by + bh / 2), (bx + bw + 23, by + bh / 2)], INK, 2.0, size=13, z=15)
    y1 = 494
    text(ax, 48, y1, t['c_b'], 10.5, weight='bold')
    pa = plot_axes(fig, 118, y1 + 46, 540, 520)
    x = np.linspace(-60, 60, 481)
    for k, yr in enumerate((0, 1000, 10000, 100000)):
        pa.plot(x, scarp(x, yr), color=(MUTED, ORANGE, ORANGE, ORANGE)[k], lw=(1.4, 1.4, 2.0, 2.8)[k], ls=((0, (5, 4)), '-', '-', '-')[k], zorder=5)
    for k, s in enumerate(t['c_t']):
        y = 5.55 - 0.36 * k
        pa.plot([19, 28], [y, y], color=(MUTED, ORANGE, ORANGE, ORANGE)[k], lw=(1.4, 1.4, 2.0, 2.8)[k], ls=((0, (5, 4)), '-', '-', '-')[k], zorder=5)
        pa.text(30.5, y, s, fontsize=9.6, ha='left', va='center', color=INK)
    pa.set(xlim=(-60, 60), ylim=(-0.4, 6), xlabel=t['c_bx'], ylabel=t['c_by'])
    pa.set_xticks([-60, -30, 0, 30, 60]); pa.set_yticks([0, 1, 2, 3, 4, 5, 6])
    pa.xaxis.label.set_size(9.5); pa.yaxis.label.set_size(9.5)
    quiet(pa, 'y')
    text(ax, 740, y1, t['c_c'], 10.5, weight='bold')
    pb = plot_axes(fig, 816, y1 + 46, 620, 520)
    x = np.linspace(0, 50, 200)
    pb.fill_between(x, hill(x) - 0.46, hill(x), color=DEPOSIT, zorder=2, lw=0)
    pb.fill_between(x, -1, hill(x) - 0.46, color=ROCK, zorder=1, lw=0)
    pb.plot(x, hill(x), color=INK, lw=2.0, zorder=5)
    for a in (10, 30, 49.6):
        q = 1000 * U0 * a
        y = float(hill(a)) + 0.55
        m = -U0 * a / D0
        n = 4.6 + 4.4 * q
        pb.annotate('', (a, y), (a - n, y - m * n + 0.0), arrowprops=dict(arrowstyle='-|>', color=ORANGE, lw=1.2 + 3.2 * q, mutation_scale=11 + 9 * q, shrinkA=0, shrinkB=0), zorder=7)
        pb.text(a - n / 2 + 1.0, y - m * n / 2 + 0.24, '%.1f %s' % (q, t['c_u']), fontsize=9.6, ha='left', va='bottom', color=INK)
    pb.text(12.4 if lang == 'ja' else 12.6, 5.83, t['c_q'], fontsize=9.6, ha='left', va='center', color=INK)
    pb.text(2.0, 0.55, t['c_n'], fontsize=9.6, ha='left', va='bottom', color=INK)
    pb.set(xlim=(0, 50), ylim=(-0.4, 6), xlabel=t['c_cx'], ylabel=t['c_cy'])
    pb.set_xticks([0, 10, 20, 30, 40, 50]); pb.set_yticks([0, 1, 2, 3, 4, 5, 6])
    pb.xaxis.label.set_size(9.5); pb.yaxis.label.set_size(9.5)
    quiet(pb)
    return fig


# ---------------------------------------------------------------- 4. soil thickness
def build_soil(lang):
    t = T[lang]
    fig, ax = canvas(760, W)
    title(ax, t['s_title'], t['s_sub'])
    text(ax, 48, 126, t['s_a'], 10.5, weight='bold')
    pa = plot_axes(fig, 122, 172, 560, 470)
    h = np.linspace(0, 2, 300)
    pa.plot(h, 1e6 * P0 * np.exp(-h / HS), color=MUTED, lw=2.6, zorder=5)
    for k, e in enumerate((60, 20, 5)):
        pa.axhline(e, color=SOIL_EDGE, lw=1.5, ls=(0, (5, 4)), zorder=4)
        pa.text(1.98, e + 0.8, t['s_e'][k], fontsize=9.4, ha='right', va='bottom', color=INK)
        b = soil_balance(e * 1e-6)
        if b:
            pa.plot([b], [e], 'o', color=INK, ms=8, zorder=7)
            pa.plot([b, b], [0, e], color=INK, lw=1.1, ls=(0, (2, 2)), zorder=4)
            pa.text(b - 0.03, 1.1, t['s_h'][k - 1], fontsize=9.6, ha='right', va='bottom', weight='bold', color=INK)
    pa.set(xlim=(0, 2), ylim=(0, 70), xlabel=t['s_ax'], ylabel=t['s_ay'])
    pa.set_xticks([0, 0.5, 1, 1.5, 2]); pa.set_yticks([0, 10, 20, 30, 40, 50, 60, 70])
    pa.xaxis.label.set_size(9.5); pa.yaxis.label.set_size(9.5)
    quiet(pa)
    text(ax, 760, 126, t['s_b'], 10.5, weight='bold')
    for k, (a, b) in enumerate(t['s_3']):
        bx, by, bw, bh = 760 + 234 * k, 160, 214, 380
        d = (158, 66, 0)[k]
        with Clipped(ax, bx, by, bw, bh):
            rect(ax, bx, by, bw, bh, SKY, z=0)
            y0 = by + 96
            wob = lambda q, m: 3.0 * math.sin(q / 17. + m) + 2.0 * math.sin(q / 7. + 2 * m)
            qs = range(0, bw + 1, 3)
            top = [(bx + q, y0 + 0.4 * wob(q, 1)) for q in qs]
            low = [(bx + q, y0 + d + wob(q, 3)) for q in qs] if d else [(bx + q, y0 + 2.2 * wob(q, 3)) for q in qs]
            shade(ax, low, by + bh, ROCK, SOIL_EDGE if d else INK, 1.4 if d else 2.0, z=2)
            rng = np.random.default_rng(3 + k)
            for i in range(9):
                qx, qy = bx + rng.uniform(4, bw - 30), y0 + d + 18 + (bh - 110 - d) * (i + 0.5) / 9
                line(ax, [(qx, qy), (qx + rng.uniform(18, 40), qy + rng.uniform(-9, 9))], '#a9a294', 1.2, z=3)
            if d:
                shade(ax, top, low, DEPOSIT, INK, 1.9, z=4)
                for i in range(int(d / 7)):
                    grain(ax, bx + rng.uniform(8, bw - 8), y0 + d - rng.uniform(3, d * 0.55), rng.uniform(2.5, 5), ROCK, z=6)
                for q in ((40, 108, 176), (60, 154))[k]:
                    tree(ax, bx + q, y0 + 2, (1.7, 1.25)[k], z=8)
                text(ax, bx + bw / 2, y0 + d * (0.44 if k == 0 else 0.42), t['s_soil'], 10.2, ha='center', va='center', weight='bold')
            text(ax, bx + bw / 2, by + bh - 34, t['s_rock'], 10.2, ha='center', va='center', weight='bold')
        rect(ax, bx, by, bw, bh, 'none', GRID, 1.2, z=14)
        text(ax, bx + 2, by + bh + 26, a, 10, weight='bold', va='center')
        kblock(ax, bx + 2, by + bh + 46, b, bw + 6, 9.4)
    return fig


# ---------------------------------------------------------------- 5. valleys
def contours(ax, z, x0, y0, w, h, step=1.0, color=SOIL_EDGE):
    """Contour lines of a small array drawn into a box of the canvas (row 0 at the top)."""
    from matplotlib import pyplot as plt
    ny, nx = z.shape
    f, a = plt.subplots()
    c = a.contour(np.linspace(x0, x0 + w, nx), np.linspace(y0, y0 + h, ny), z, levels=np.arange(step, z.max(), step))
    segs = [s for lev in c.allsegs for s in lev if len(s) > 5]
    plt.close(f)
    for s in segs:
        line(ax, s, color, 0.9, z=4)


def build_valley(lang):
    t = T[lang]
    fig, ax = canvas(1290, W)
    title(ax, t['v_title'], t['v_sub'])
    text(ax, 48, 126, t['v_a'], 10.5, weight='bold')
    for k, (a, b) in enumerate(t['v_2']):
        bx, by, bw, bh = 48, 160 + 280 * k, 330, 226
        with Clipped(ax, bx, by, bw, bh):
            rect(ax, bx, by, bw, bh, SKY, z=0)
            q = np.linspace(0, 1, 120)
            deep = 84
            sec = [(bx + bw * u, by + 82 + 16 * abs(2 * u - 1) ** 1.2 * -1 + deep * math.exp(-((u - 0.5) / 0.11) ** 2)) for u in q]
            old = [(bx + bw * u, by + 82 - 16 * abs(2 * u - 1) ** 1.2 + (46 if k == 0 else 116) * math.exp(-((u - 0.5) / (0.11 if k == 0 else 0.095)) ** 2)) for u in q]
            shade(ax, sec, by + bh, SOIL, INK, 2.0, z=2)
            if k == 0:
                line(ax, old, MUTED, 1.3, ls=(0, (4, 4)), z=5)
                falling(ax, bx + 6, bx + bw - 4, by + 4, by + 52, n=15, seed=11)
                for sg in (-1, 1):
                    arrow(ax, [(bx + bw * (0.5 + sg * 0.42), by + 62), (bx + bw * (0.5 + sg * 0.19), by + 78)], BLUE, 2.4, size=14, z=8)
                shade(ax, [(bx + bw * 0.45, by + 146), (bx + bw * 0.55, by + 146)], [p for p in sec if abs(p[0] - bx - bw / 2) < bw * 0.052], BLUE, z=4)
                arrow(ax, [(bx + bw / 2, by + 172), (bx + bw / 2, by + 208)], BLUE, 3.2, size=17, z=8)
            else:
                shade(ax, sec, [(px, max(py, po)) for (px, py), (_, po) in zip(sec, old)], DEPOSIT, z=3)
                line(ax, old, MUTED, 1.3, ls=(0, (4, 4)), z=5)
                for sg in (-1, 1):
                    arrow(ax, [(bx + bw * (0.5 + sg * 0.30), by + 66), (bx + bw * (0.5 + sg * 0.12), by + 112)], ORANGE, 3.0, size=16, z=8)
        rect(ax, bx, by, bw, bh, 'none', GRID, 1.2, z=14)
        text(ax, bx + bw + 20, by + 26, a, 10.2, weight='bold', va='center')
        kblock(ax, bx + bw + 20, by + 48, b, 246, 9.4)
    # (b) two runs of the small model
    text(ax, 676, 126, t['v_b'], 10.5, weight='bold')
    for k, d in enumerate((0.002, 0.03)):
        bx, by, bw, bh = 676, 192 + 280 * k, 560, 224
        z, area = ridges(d)
        text(ax, bx, by - 16, t['v_m'][k], 9.8, va='center')
        with Clipped(ax, bx, by, bw, bh):
            rect(ax, bx, by, bw, bh, '#f4eee2', z=0)
            contours(ax, z, bx, by, bw, bh)
            for yy in (by, by + bh):
                line(ax, [(bx, yy), (bx + bw, yy)], BLUE, 9, z=6)
            if k == 0:
                ny, nx = z.shape
                for j in range(1, ny - 1):
                    for i in range(nx):
                        if area[j, i] < 1100:
                            continue
                        best, tgt = 0.0, None
                        for dj in (-1, 0, 1):
                            for di in (-1, 0, 1):
                                if dj or di:
                                    v = (z[j, i] - z[j + dj, (i + di) % nx]) / math.hypot(dj, di)
                                    if v > best:
                                        best, tgt = v, (j + dj, i + di)
                        if tgt:
                            line(ax, [(bx + bw * i / (nx - 1), by + bh * j / (ny - 1)), (bx + bw * tgt[1] / (nx - 1), by + bh * tgt[0] / (ny - 1))], BLUE, 1.7, z=5)
        rect(ax, bx, by, bw, bh, 'none', GRID, 1.2, z=14)
        for yy in (by, by + bh):
            text(ax, bx + bw + 14, yy, t['v_river'], 9.4, va='center', color=MUTED)
    dim(ax, (676, 724), (1236, 724), t['v_len'], dxy=(0, 16))
    # (c) long profile
    y1 = 782
    text(ax, 48, y1, t['v_c'], 10.5, weight='bold')
    pa = plot_axes(fig, 130, y1 + 44, 1300, 360)
    x, z, s = river_profile()
    pa.fill_between(x / 1000, 0, z, color=SOIL, zorder=2, lw=0)
    pa.plot(x / 1000, z, color=BLUE, lw=3.0, zorder=5)
    pa.set(xlim=(0, 20), ylim=(0, 700), xlabel=t['v_cx'], ylabel=t['v_cy'])
    pa.set_xticks([0, 5, 10, 15, 20]); pa.set_yticks([0, 200, 400, 600])
    pa.xaxis.label.set_size(9.5); pa.yaxis.label.set_size(9.5)
    quiet(pa, 'y')
    for xx, (tx, ty), k in ((1.5, (2.9, 505), 0), (15, (13.2, 290), 1)):
        yy = float(np.interp(xx * 1000, x, z)); sl = float(np.interp(xx * 1000, x, s))
        pa.plot([xx], [yy], 'o', color=BLUE, ms=8, zorder=7)
        pa.annotate(t['v_cn'][k], (xx, yy), (tx, ty), fontsize=9.6, color=INK, va='center', arrowprops=dict(arrowstyle='-', color=MUTED, lw=1.0, shrinkB=5), zorder=8)
    return fig


# ---------------------------------------------------------------- 6. rock rivers
def build_bedrock(lang):
    t = T[lang]
    fig, ax = canvas(1140, W)
    title(ax, t['k_title'], t['k_sub'])
    text(ax, 48, 126, t['k_a'], 10.5, weight='bold')
    rng = np.random.default_rng(8)
    for k, (a, b) in enumerate(t['k_3']):
        bx, by, bw, bh = 48 + 478 * k, 160, 448, 216
        with Clipped(ax, bx, by, bw, bh):
            rect(ax, bx, by, bw, bh, SKY, z=0)
            bed = [(bx + q, by + 138 + 5 * math.sin(q / 23. + k) + 3 * math.sin(q / 9. + 2 * k)) for q in range(0, bw + 1, 3)]
            shade(ax, [(bx, by + 44), (bx + bw, by + 44)], bed, WATER, z=1)
            ripple(ax, bx, bx + bw, by + 44, 3, 60)
            shade(ax, bed, by + bh, ROCK, INK, 2.0, z=3)
            y = lambda q: bed[min(int(q // 3), len(bed) - 1)][1]
            if k == 0:
                spots = [(60, 0), (236, 0), (392, 0)]
            elif k == 1:
                spots = [(q, 0) for q in range(24, 180, 19)] + [(q, 1) for q in range(34, 160, 21)] + [(q, 0) for q in range(300, 430, 19)] + [(q, 1) for q in range(312, 410, 21)]
            else:
                spots = [(q, r) for r in range(3) for q in range(8 + 9 * (r % 2), bw, 19)]
            for q, r in spots:
                grain(ax, bx + q + rng.uniform(-2, 2), y(q) - 9 - 15 * r, 9 + rng.uniform(-1.5, 1), '#b8b1a4', z=6)
            hops = ((110, 60),) if k == 0 else (((190, 52), (244, 52)) if k == 1 else ())
            for q0, l in hops:
                u = np.linspace(0, 1, 30)
                line(ax, [(bx + q0 + l * v, y(q0 + l * v) - 9 - 4 * 34 * v * (1 - v)) for v in u], SOIL_EDGE, 1.4, ls=(0, (3, 2)), z=7)
                q1 = q0 + l
                grain(ax, bx + q0 + l * 0.6, y(q0 + l * 0.6) - 9 - 4 * 34 * 0.24, 9, '#b8b1a4', z=8)
                for an in (-150, -112, -68, -30):
                    c, sn = math.cos(math.radians(an)), math.sin(math.radians(an))
                    line(ax, [(bx + q1 + 8 * c, y(q1) + 8 * sn), (bx + q1 + 17 * c, y(q1) + 17 * sn)], ORANGE, 1.8, z=9)
            arrow(ax, [(bx + 24, by + 70), (bx + 110, by + 70)], BLUE, 2.8, size=16, z=9)
        rect(ax, bx, by, bw, bh, 'none', GRID, 1.2, z=14)
        text(ax, bx + 2, by + bh + 26, a, 10.2, weight='bold', va='center')
        kblock(ax, bx + 2, by + bh + 48, b, bw, 9.4)
    y1 = 510
    text(ax, 48, y1, t['k_b'], 10.5, weight='bold')
    pa = plot_axes(fig, 122, y1 + 44, 470, 460)
    r = np.linspace(0, 1, 200)
    pa.plot(r, 4 * r * (1 - r), color=SOIL_EDGE, lw=2.8, zorder=5)
    for k, v in enumerate((0.08, 0.5, 0.94)):
        pa.plot([v], [4 * v * (1 - v)], 'o', color=INK, ms=8, zorder=7)
        pa.text(v + (0.05, 0, -0.05)[k], 4 * v * (1 - v) + (0.0, 0.035, 0.0)[k], t['k_3'][k][0], fontsize=9.4, ha=('left', 'center', 'right')[k], va=('center', 'bottom', 'center')[k], color=INK)
    pa.set(xlim=(0, 1), ylim=(0, 1.16), xlabel=t['k_bx'], ylabel=t['k_by'])
    pa.set_xticks([0, 0.25, 0.5, 0.75, 1]); pa.set_yticks([0, 0.5, 1])
    pa.xaxis.label.set_size(9.5); pa.yaxis.label.set_size(9.5)
    quiet(pa, 'y')
    text(ax, 680, y1, t['k_c'], 10.5, weight='bold')
    pb = plot_axes(fig, 760, y1 + 44, 680, 460)
    x, z, s = river_profile()
    dist = (x[-1] - x) / 1000
    pb.plot(dist, z, color=MUTED, lw=1.4, ls=(0, (5, 4)), zorder=4)
    for k, yr in enumerate((10e3, 50e3, 200e3)):
        c = step_position(yr) / 1000
        low = dist <= c
        pb.plot(dist[low], z[low] - 100, color=BLUE, lw=(1.4, 2.0, 2.8)[k], zorder=5 + k)
        pb.plot([c, c], [np.interp(c, dist[::-1], z[::-1]) - 100, np.interp(c, dist[::-1], z[::-1])], color=BLUE, lw=(1.8, 2.2, 3.0)[k], zorder=5 + k)
        pb.text(c + (0.3 if k else -0.3), float(np.interp(c, dist[::-1], z[::-1])) + 24, t['k_ct'][k + 1], fontsize=9.6, ha='right' if k else 'left', va='bottom', color=INK)
    pb.annotate('', (0.0, -100), (0.0, 0), arrowprops=dict(arrowstyle='-|>', color=INK, lw=1.8, mutation_scale=13, shrinkA=0, shrinkB=0), zorder=9, annotation_clip=False)
    pb.annotate(t['k_drop'], (0.05, -45), (0.7, 285), fontsize=9.6, color=INK, va='center', arrowprops=dict(arrowstyle='-', color=MUTED, lw=1.0, shrinkB=2, relpos=(0.03, 0)), zorder=8)
    pb.set(xlim=(0, 20), ylim=(-130, 700), xlabel=t['k_cx'], ylabel=t['k_cy'])
    pb.set_xticks([0, 5, 10, 15, 20]); pb.set_yticks([0, 200, 400, 600])
    pb.xaxis.label.set_size(9.5); pb.yaxis.label.set_size(9.5)
    quiet(pb, 'y')
    return fig


# ---------------------------------------------------------------- 7. cliffs and limestone
def build_cliff(lang):
    t = T[lang]
    fig, ax = canvas(1010, W)
    title(ax, t['f_title'], t['f_sub'])
    hard, soft = '#a8a196', '#ddd3bf'
    text(ax, 48, 126, t['f_a'], 10.5, weight='bold')
    bw, bh = 448, 256
    rng = np.random.default_rng(21)
    for k, (a, b) in enumerate(t['f_1']):
        bx, by = 48 + 478 * k, 160
        with Clipped(ax, bx, by, bw, bh):
            rect(ax, bx, by, bw, bh, SKY, z=0)
            edge = (250, 196, 196)[k]                       # edge of the cap, seen from the left
            foot = (212, 212, 188)[k]                       # face of the soft rock
            poly(ax, [(bx, by + 92), (bx + foot + 26, by + 92), (bx + foot, by + 120), (bx + foot + 4, by + 168), (bx + foot + 34, by + 214), (bx + bw, by + 226), (bx + bw, by + bh),
                      (bx, by + bh)] if k < 2 else
                 [(bx, by + 92), (bx + 190, by + 92), (bx + 188, by + 150), (bx + 206, by + 206), (bx + 230, by + 218), (bx + bw, by + 226), (bx + bw, by + bh), (bx, by + bh)], soft, INK, 1.7, z=2)
            poly(ax, [(bx, by + 50), (bx + edge, by + 50), (bx + edge + 4, by + 92), (bx, by + 92)], hard, INK, 1.7, z=4)
            line(ax, [(bx + 112, by + 50), (bx + 116, by + 92)], INK, 0.9, z=5)
            line(ax, [(bx + 158, by + 50), (bx + 155, by + 92)], INK, 0.9, z=5)
            if k == 0:
                line(ax, [(bx + 199, by + 50), (bx + 203, by + 92)], INK, 0.9, z=5)
                for q in (124, 150, 176):
                    arrow(ax, [(bx + foot + 62, by + q), (bx + foot + 14, by + q)], BLUE, 2.0, size=13, z=8)
            if k == 1:
                line(ax, [(bx + 196, by + 50), (bx + 250, by + 50), (bx + 254, by + 92), (bx + 200, by + 92)], MUTED, 1.2, ls=(0, (4, 4)), z=5)
                poly(ax, [(bx + 262, by + 128), (bx + 312, by + 142), (bx + 300, by + 182), (bx + 250, by + 168)], hard, INK, 1.5, z=7)
                arrow(ax, [(bx + 236, by + 84), (bx + 268, by + 122)], ORANGE, 3.0, size=16, z=9)
                for q0, q1, r in ((330, 214, 8), (352, 219, 6), (300, 212, 7), (278, 208, 6)):
                    grain(ax, bx + q0, by + q1, r, hard, INK, z=7)
            if k == 2:
                poly(ax, [(bx + 190, by + 128), (bx + 230, by + 158), (bx + 290, by + 196), (bx + 372, by + 224), (bx + 230, by + 222), (bx + 206, by + 206)], '#c4bcae', SOIL_EDGE, 1.0, z=5)
                for i in range(34):
                    u = rng.uniform(0, 1)
                    px = 200 + 158 * u
                    hi, lo = np.interp(px, [190, 230, 290, 372], [130, 160, 198, 224]), np.interp(px, [190, 206, 230, 372], [180, 206, 219, 224])
                    grain(ax, bx + px, by + min(rng.uniform(hi + 5, max(lo, hi + 6)), 219), rng.uniform(4, 8), hard, INK, lw=0.8, z=7)
            text(ax, bx + 14, by + 71, t['f_hard'], 9.2, va='center')
            text(ax, bx + 14, by + 190, t['f_soft'], 9.2, va='center')
        rect(ax, bx, by, bw, bh, 'none', GRID, 1.2, z=14)
        badge(ax, bx + 16, by + bh + 28, str(k + 1), INK)
        text(ax, bx + 40, by + bh + 28, a, 10.2, weight='bold', va='center')
        kblock(ax, bx + 40, by + bh + 50, b, bw - 40, 9.4)
    y1 = 546
    text(ax, 48, y1, t['f_b'], 10.5, weight='bold')
    for k, (a, b) in enumerate(t['f_2']):
        bx, by = 48 + 478 * k, y1 + 34
        with Clipped(ax, bx, by, bw, bh):
            rect(ax, bx, by, bw, bh, SKY, z=0)
            u = list(range(0, bw + 1, 4))
            if k == 0:
                g = [by + 78 + 3 * math.sin(q / 31.) for q in u]
            elif k == 1:
                g = [by + 92 + 3 * math.sin(q / 31.) + 62 * math.exp(-((q - 132) / 30.) ** 2) + 84 * math.exp(-((q - 318) / 40.) ** 2) for q in u]
            else:
                tw = ((70, 34, 128), (208, 46, 150), (356, 30, 112))
                g = [by + 214 - sum(hh / (1 + math.exp((abs(q - c) - w) / 5.)) for c, w, hh in tw) for q in u]
            pts = [(bx + q, v) for q, v in zip(u, g)]
            line(ax, [(bx, by + 60), (bx + bw, by + 60)], MUTED, 1.2, ls=(0, (4, 4)), z=5)
            if k < 2:
                shade(ax, [(x, y - 9) for x, y in pts], pts, DEPOSIT, z=3)
            shade(ax, pts, by + bh, LIME, INK, 1.8, z=2)
            for q in (60, 132, 226, 318, 400):
                y0 = g[q // 4]
                line(ax, [(bx + q, y0), (bx + q + 6, y0 + 40), (bx + q - 5, y0 + 90), (bx + q + 2, by + bh)], SOIL_EDGE, 1.1, z=4)
            falling(ax, bx + 6, bx + bw, by + 6, by + 48, n=20, seed=31 + k)
            if k == 0:
                for q in (100, 180, 272, 360):
                    arrow(ax, [(bx + q, by + 88), (bx + q, by + 118)], BLUE, 2.0, size=13, z=8)
            if k == 1:
                poly(ax, [(bx + 60, by + 216), (bx + 130, by + 202), (bx + 230, by + 212), (bx + 330, by + 204), (bx + bw, by + 214), (bx + bw, by + 236), (bx + 330, by + 226), (bx + 230, by + 234), (bx + 130, by + 224)], BLUE, INK, 0.8, z=6)
                for q, y2 in ((132, 160), (318, 184)):
                    arrow(ax, [(bx + q, by + y2 - 4), (bx + q, by + y2 + 34)], BLUE, 2.6, size=15, z=9)
                    for sg in (-1, 1):
                        arrow(ax, [(bx + q + sg * 66, by + 92), (bx + q + sg * 24, by + 116)], BLUE, 2.0, size=13, z=9)
            if k == 2:
                for q in (120, 280, 420):
                    tree(ax, bx + q, g[q // 4], 0.9)
        rect(ax, bx, by, bw, bh, 'none', GRID, 1.2, z=14)
        badge(ax, bx + 16, by + bh + 28, str(k + 1), INK)
        text(ax, bx + 40, by + bh + 28, a, 10.2, weight='bold', va='center')
        kblock(ax, bx + 40, by + bh + 50, b, bw - 40, 9.4)
    return fig


# ---------------------------------------------------------------- 8. two clocks and three surfaces
def build_step(lang):
    t = T[lang]
    fig, ax = canvas(1010, W)
    title(ax, t['e_title'], t['e_sub'])
    text(ax, 48, 126, t['e_a'], 10.5, weight='bold')
    x0, yw, yg = 210, 196, 318
    n, m, gap = 4, 5, 19
    text(ax, 48, yw, t['e_w'], 10.2, weight='bold', va='center')
    text(ax, 48, yg, t['e_g'], 10.2, weight='bold', va='center')
    line(ax, [(x0, yw), (x0 + n * m * gap, yw)], BLUE, 2.2, z=5)
    for k in range(n * m + 1):
        big = k % m == 0
        line(ax, [(x0 + k * gap, yw - (13 if big else 7)), (x0 + k * gap, yw + (13 if big else 7))], BLUE, 2.4 if big else 1.4, z=6)
    bw = 300
    for k in range(n):
        poly(ax, [(x0 + k * m * gap, yw + 16), (x0 + (k + 1) * m * gap, yw + 16), (x0 + (k + 1) * bw, yg - 24), (x0 + k * bw, yg - 24)], ('#f3ece0', '#fbf8f2')[k % 2], z=1)
        rect(ax, x0 + k * bw, yg - 22, bw, 44, ('#e6d6bd', '#efe5d2')[k % 2], SOIL_EDGE, 1.3, z=5)
    text(ax, x0 + n * m * gap + 26, yw, t['e_wn'], 9.6, va='center')
    kblock(ax, x0, yg + 44, t['e_gn'], 1000, 9.6)
    y1 = 436
    text(ax, 48, y1, t['e_b'], 10.5, weight='bold')
    cw, ch = 448, 208
    for k, (a, flag, b) in enumerate(t['e_p']):
        r, c = divmod(k, 3)
        bx, by = 48 + 478 * c, y1 + 32 + r * (ch + 22)
        rect(ax, bx, by, cw, ch, WHITE, GRID, 1.3, z=0)
        ix, iy, iw, ih = bx + 14, by + 16, 176, ch - 32
        q = np.linspace(0, 1, 80)
        gnd = lambda u, d=0.0: iy + 66 + 22 * u - d
        z0 = [(ix + iw * u, gnd(u)) for u in q]
        r0 = [(ix + iw * u, gnd(u) + 44) for u in q]
        z1, r1 = list(z0), list(r0)
        if k == 0:
            z1 = [(px, py + 16) for px, py in z0]
        elif k == 1:
            z0 = [(ix + iw * u, iy + 62 + 44 * (0.5 - 0.5 * math.tanh((0.5 - u) * 12))) for u in q]
            z1 = [(ix + iw * u, iy + 62 + 44 * (0.5 - 0.5 * math.tanh((0.5 - u) * 4.2))) for u in q]
            r0 = r1 = [(ix + iw * u, iy + 134) for u in q]
        elif k == 2:
            r1 = [(px, py + 18) for px, py in r0]
        elif k == 3:
            notch = lambda u, d: d / (1 + math.exp((abs(u - 0.5) - 0.17) / 0.02))
            z0 = [(ix + iw * u, iy + 60 + notch(u, 46)) for u in q]
            r0 = [(ix + iw * u, iy + 60 + 26 + notch(u, 26)) for u in q]
            z1 = [(ix + iw * u, iy + 60 + notch(u, 66)) for u in q]
            r1 = [(ix + iw * u, iy + 60 + 26 + notch(u, 46)) for u in q]
        elif k == 4:
            z1, r1 = [(px, py - 18) for px, py in z0], [(px, py - 18) for px, py in r0]
        else:
            z1, r1 = [(px, py + 18) for px, py in z0], [(px, py + 18) for px, py in r0]
        with Clipped(ax, ix, iy, iw, ih):
            rect(ax, ix, iy, iw, ih, SKY, z=1)
            shade(ax, r1, iy + ih, ROCK, z=2)
            shade(ax, z1, r1, DEPOSIT, z=3)
            if z1 != z0:
                line(ax, z0, INK, 1.2, ls=(0, (4, 3)), z=6)
            if r1 != r0:
                line(ax, r0, SOIL_EDGE, 1.2, ls=(0, (4, 3)), z=6)
            line(ax, z1, INK, 2.2, z=7)
            line(ax, r1, SOIL_EDGE, 2.2, z=7)
            if k == 0:
                shade(ax, [(px, py - 6) for px, py in z1], z1, BLUE, z=6)
                for u in (0.3, 0.7):
                    arrow(ax, [(ix + iw * u, gnd(u) - 12), (ix + iw * u, gnd(u) + 17)], BLUE, 2.4, size=13, z=9)
            elif k == 1:
                arrow(ax, [(ix + iw * 0.34, iy + 46), (ix + iw * 0.72, iy + 82)], ORANGE, 2.8, size=15, z=9)
            elif k == 2:
                for u in (0.3, 0.7):
                    arrow(ax, [(ix + iw * u, gnd(u) + 34), (ix + iw * u, gnd(u) + 63)], MUTED, 2.6, size=14, z=9)
            elif k == 3:
                shade(ax, [(ix + iw * 0.36, iy + 100), (ix + iw * 0.64, iy + 100)], [p for p in z1 if ix + iw * 0.35 < p[0] < ix + iw * 0.65], BLUE, z=4)
                arrow(ax, [(ix + iw * 0.5, iy + 122), (ix + iw * 0.5, iy + 158)], BLUE, 2.6, size=14, z=9)
            else:
                for u in (0.25, 0.75):
                    e = 1 if k == 4 else -1
                    arrow(ax, [(ix + iw * u, gnd(u) + 78 + 16 * e), (ix + iw * u, gnd(u) + 78 - 20 * e)], MUTED, 3.2, size=16, z=9)
        rect(ax, ix, iy, iw, ih, 'none', RULE, 1.0, z=12)
        tx = ix + iw + 18
        text(ax, tx, by + 32, a, 10.2, weight='bold', va='center')
        kblock(ax, tx, by + 54, flag, cw - iw - 40, 9.2)
        kblock(ax, tx, by + 122, b, cw - iw - 40, 9.4)
    # key
    y = y1 + 32 + 2 * (ch + 22) + 14
    line(ax, [(60, y), (104, y)], INK, 2.2, z=5)
    text(ax, 116, y, t['e_z'], 9.6, va='center')
    line(ax, [(330, y), (374, y)], SOIL_EDGE, 2.2, z=5)
    text(ax, 386, y, t['e_r'], 9.6, va='center')
    rect(ax, 680, y - 9, 44, 18, DEPOSIT, z=5)
    text(ax, 736, y, t['e_s'], 9.6, va='center')
    line(ax, [(900, y), (944, y)], INK, 1.2, ls=(0, (4, 3)), z=5)
    text(ax, 956, y, t['e_old'], 9.6, va='center')
    return fig


FIGS = [('landscape_overview', build_overview), ('landscape_rain', build_rain), ('landscape_creep', build_creep), ('landscape_soil', build_soil),
        ('landscape_valley', build_valley), ('landscape_bedrock', build_bedrock), ('landscape_cliff', build_cliff), ('landscape_step', build_step)]


def draw(lang):
    return draw_all(FIGS, lang)


if __name__ == '__main__':
    print('example hill: height %.1f m, slope at the foot %.2f, soil %.2f m, time to adjust %.0f thousand years' %
          (hill(0), U0 * 50 / D0, soil_balance(U0), 4 * 50 ** 2 / (math.pi ** 2 * D0) / 1000))
    print('soil passing a width of 1 m:', ', '.join('%.1f L/yr at %d m' % (1000 * U0 * a, a) for a in (10, 30, 50)))
    print('soil in balance:', ', '.join('%.2f m at %g mm/kyr' % (soil_balance(e * 1e-6), e) for e in (5, 20, 40)), '; bare rock from %g' % (P0 * 1e6))
    x = np.linspace(0.5, 100, 2000)
    for g in (1, 10):
        h, tau, q = sheet(50, gather=g)
        print('sheet flow 50 m below the ridge, gathered %d times: %.1f mm deep, %.1f Pa; 3 Pa is reached at %.1f m' % (g, 1000 * h, tau, np.interp(3, sheet(x, gather=g)[1], x)))
    rain = 0.5 * 1000 * 50 / 3.6e6 * 6.5 ** 2                     # W/m2, 2 mm drops falling at 6.5 m/s (Gunn and Kinzer 1949)
    p = 1000 * G * 40 / 3.6e6 * 0.2                               # W/m2 per metre of slope length
    print('power of 50 mm/h of rain %.2f W/m2; of the flow %.3f W/m2 at 10 m, %.2f at 50 m; equal at %.0f m' % (rain, 10 * p, 50 * p, rain / p))
    for yr in (1e3, 1e4, 1e5):
        print('5 m step after %g yr: steepest slope %.3f, width sqrt(4Dt) %.1f m' % (yr, 5 / math.sqrt(4 * math.pi * D0 * yr), math.sqrt(4 * D0 * yr)))
    print('1 mm of soil = %.0f m3/ha = %.0f t/ha at 1.3 t/m3; ploughed / soil production %.0f times' % (10, 13, 1.537 / 0.017))
    print('limestone: 100 mg/L, 2500 kg/m3, 1 m/yr of water: %.3f mm/yr' % (0.1 / 2500 * 1000))
    rx, rz, rs = river_profile()
    print('river: slope %.3f at 1.5 km, %.4f at 15 km; height at the head %.0f m' % (np.interp(1500, rx, rs), np.interp(15000, rx, rs), rz[0]))
    print('step moves to', ', '.join('%.1f km in %g yr' % (step_position(y) / 1000, y) for y in (10e3, 50e3, 200e3)))
    for d in (0.002, 0.03):
        z, area = ridges(d)
        row = [z[j] for j in (6, 10, 38, 42)]
        nv = [sum(1 for i in range(120) if r[i] < r[i - 1] and r[i] <= r[(i + 1) % 120] and min(max(r[(i - k) % 120] for k in range(1, 9)), max(r[(i + k) % 120] for k in range(1, 9))) - r[i] > 0.3) for r in row]
        print('small model D %g: top %.1f m, valleys per 600 m on one side %.0f, sqrt(D/K) %.1f m' % (d, z.max(), np.mean(nv), math.sqrt(d / 1e-4)))
    print('steps of 0.1 s in 100,000 yr: %.1e' % (1e5 * YR / 0.1))
