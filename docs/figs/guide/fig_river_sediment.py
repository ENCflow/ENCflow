"""riversed_*: figures for docs/users_guide/river_sediment.md (ja/en), the primer on river sediment and bed change.

Six figures, no ENCflow output: (1) bed load, suspended load and wash load, with computed concentration profiles, (2) the map
of grain size and friction velocity that separates them, (3) how steeply transport grows with velocity and how far the flow
travels before it is loaded, (4) where the bed rises and falls, (5) armouring, (6) the order of one ENCflow step.
Curves are evaluated for the example river of the page: function `river`.

Regenerate only this page with make_guide_figs.py river_sediment.
`python3 fig_river_sediment.py` prints the estimates quoted in the page.
"""
import math
import numpy as np
from _primer import (W, G, S_REL, GRID, WHITE, PANEL, SOIL, SOIL_EDGE, ROCK, DEPOSIT, MUD, BLUE, ORANGE, INK, MUTED, RULE, WATER,
                     canvas, plot_axes, text, line, arrow, kblock, title, quiet, poly, rect, grain, badge, dim, ripple, draw_all,
                     rubey, shields)

T = {
    'ja': {
        # 1 modes
        'm_title': '土砂の 3 つの運ばれ方',
        'm_sub': '(a) 流れを横から見た模式図。(b) 例の川(水深 2 m、摩擦速度 0.08 m/s)で、濃度が高さによってどう違うかの試算(ラウスの式)。',
        'm_names': ['掃流砂', '浮遊砂', 'ウォッシュロード'],
        'm_rows': [('粒', ['礫、粗い砂', '細かい砂', 'シルト、粘土']),
                   ('動き方', ['河床を転がり、滑り、跳ねる', '渦に支えられて浮き、河床の粒と入れ替わる', '水と一緒に流れ、河床へほとんど戻らない']),
                   ('量を決めるもの', ['その場の流れの強さ', '流れの強さ。決まるまでに、流れる距離が要る', '上流から来る量'])],
        'm_a': '(a) 動き方', 'm_b': '(b) 高さによる濃度の違い', 'm_flow': '流れ',
        'm_x': '濃度(河床の近くを 1 とした比)', 'm_y': '河床からの高さ / 水深',
        'm_curves': ['シルト\n0.02 mm', '細かい砂\n0.1 mm', '細かい砂\n0.2 mm', '中くらいの砂 0.5 mm'],
        # 2 regime
        'r_title': '粒径と流れの強さで、運ばれ方が決まる',
        'r_sub': '(a)(b) は 2 つの競争の模式図。(c) は、動き出す境目(無次元掃流力 0.05)と、沈降速度(Rubey の式)から求めた区分の試算。',
        'r_a': '(a) 動くか、止まっているか', 'r_a1': '掃流力', 'r_a2': '重さによる抵抗',
        'r_an': '掃流力が、重さによる抵抗の\n約 0.05 倍を超えると動き出す',
        'r_b': '(b) 浮くか、転がるか', 'r_b1': '渦の強さ\n(摩擦速度)', 'r_b2': '沈降速度',
        'r_bn': '沈降速度が、渦の強さの\n1 倍より大きいと転がり、\n3 分の 1 より小さいと、\n水と一緒に流れる',
        'r_c': '(c) 運ばれ方の区分', 'r_x': '粒径 (mm)', 'r_y': '摩擦速度 (m/s)',
        'r_zone': ['止まっている', '掃流砂', '両方', '浮遊砂', '水と一緒に流れる'],
        'r_line': ['例の川(ふだん)', '例の川(出水)', '急な谷川'],
        'r_class': ['シルト', '砂', '礫', '石'],
        # 3 capacity
        'c_title': '運ばれる量は、流速に敏感で、決まるまでに距離が要る',
        'c_sub': '例の川の試算。(a) は出水(水深 4 m、流速 1.6 m/s)を 1 とした比。掃流砂は MPM 式、浮遊砂は van Rijn の簡易式。(b) は、ふだんの流れ。',
        'c_a': '(a) 流速が変わると、運べる量はどれだけ変わるか', 'c_ax': '流速(出水の流速を 1 とした比)', 'c_ay': '運べる量の比',
        'c_al': ['礫 10 mm\n(掃流砂)', '細かい砂 0.2 mm\n(浮遊砂)', '粗い砂 1 mm\n(掃流砂)'],
        'c_an': '流速が 1 割増えると、\n粗い砂は 1.4 倍、\n細かい砂は 1.5 倍、\n礫は 2 倍',
        'c_b': '(b) 澄んだ水が砂の河床へ入ってから、濃くなるまで', 'c_bx': '流れた距離 (m)', 'c_by': '濃度 / 運べる量の濃度',
        'c_bl': ['細かい砂 0.2 mm', '細かい砂 0.1 mm', 'シルト 0.02 mm'],
        # 4 bed
        'b_title': '河床は、出入りの差の分だけ上がり下がりする',
        'b_sub': '模式図。茶色の矢印は、運ばれる土砂の量。入る矢印が太ければたまり、出る矢印が太ければ掘れる。',
        'b_scenes': [('川幅が広がる(上から見た図)', '流れが遅くなる → たまる'), ('川幅が狭まる(上から見た図)', '流れが速くなる → 掘れる'),
                     ('谷の出口で、勾配が緩む', '流れが弱くなる → たまる(扇状地)'), ('ダムの上流', '深く、遅くなる → 礫は入口に、泥は奥にたまる'),
                     ('ダムの下流', '土砂が来ない → 掘れる'), ('河床の砂利を掘った穴', '穴にたまり、上流と下流が掘れる')],
        'b_key': ['たまった所', '掘れた所(破線は、もとの河床)', '運ばれる土砂の量'],
        # 5 armour
        'a_title': '細かい粒が先に抜けて、河床の表面が粗くなる(アーマー化)',
        'a_sub': '模式図。上流から土砂が来ず、礫を動かすには弱い流れが続くとき。',
        'a_steps': [('はじめ', '大小の粒が混ざっている'), ('細かい粒が運び去られる', '河床が下がりながら、表面に粗い粒が残る'),
                    ('粗い粒が表面を覆う', '下の細かい粒が守られ、掘れる速さが落ちる')],
        'a_flow': '流れ',
        # 6 step
        's_title': 'ENCflow の 1 回の更新: 流れ → 掃流砂 → 浮遊砂 → 河床',
        's_sub': '模式図。2〜4 は、流れの計算の何ステップかに 1 回(dt_geomorph の間隔)行う。',
        's_steps': [('流れを解く', '水深と流速を求める。\n浮いた砂は、水と\n同じ流量で隣へ運ぶ'), ('掃流砂を運ぶ', 'セルの間ごとに、運べる\n量を求める。その量が、\nすぐに流れるとみなす'),
                    ('浮遊砂を入れ替える', 'セルごとに、巻き上がる\n量と沈む量の差を、\n水の側と河床の間で移す'),
                    ('河床を動かす', '出入りの差の分だけ、\n河床が上がり下がりする。\n土層厚も変わる')],
        's_back': '変わった河床の上で、次の流れを解く(河床の変化は、morfac 倍に速められる)',
        's_z': '河床', 's_sd': '土層(掘れる)', 's_rock': '岩(掘れない)',
    },
    'en': {
        'm_title': 'Three ways a river carries sediment',
        'm_sub': '(a) Schematic side view. (b) Estimate for the example river (depth 2 m, friction velocity 0.08 m/s): concentration against height (Rouse).',
        'm_names': ['Bed load', 'Suspended load', 'Wash load'],
        'm_rows': [('Grains', ['gravel, coarse sand', 'fine sand', 'silt, clay']),
                   ('Motion', ['roll, slide and hop along the bed', 'held up by eddies, exchanged with grains of the bed', 'travel with the water, hardly return to the bed']),
                   ('Amount set by', ['strength of the flow on the spot', 'strength of the flow, reached after some distance', 'supply from upstream'])],
        'm_a': '(a) Motion', 'm_b': '(b) Concentration against height', 'm_flow': 'flow',
        'm_x': 'concentration (near the bed = 1)', 'm_y': 'height above the bed / depth',
        'm_curves': ['silt\n0.02 mm', 'fine sand\n0.1 mm', 'fine sand\n0.2 mm', 'medium sand 0.5 mm'],
        'r_title': 'Grain size and strength of the flow decide how a grain travels',
        'r_sub': '(a)(b) Two contests, schematic. (c) Estimate from the threshold of motion (Shields number 0.05) and the settling velocity (Rubey).',
        'r_a': '(a) At rest or moving?', 'r_a1': 'bed shear stress', 'r_a2': 'resistance by weight',
        'r_an': 'Grains start to move when the\nbed shear stress exceeds about\n0.05 times the resistance by weight',
        'r_b': '(b) Rolling or floating?', 'r_b1': 'eddies\n(friction\nvelocity)', 'r_b2': 'settling\nvelocity',
        'r_bn': 'Settling faster than the friction\nvelocity: the grain rolls.\nSlower than a third of it: the\ngrain travels with the water',
        'r_c': '(c) How grains travel', 'r_x': 'grain size (mm)', 'r_y': 'friction velocity (m/s)',
        'r_zone': ['at rest', 'bed load', 'both', 'suspended', 'with the water'],
        'r_line': ['example, usual', 'example, flood', 'steep torrent'],
        'r_class': ['silt', 'sand', 'gravel', 'cobbles'],
        'c_title': 'Transport is sensitive to velocity, and takes a distance to build up',
        'c_sub': 'Estimates for the example river. (a) Ratio to the flood (depth 4 m, 1.6 m/s). Bed load: MPM; suspended load: simplified van Rijn. (b) Usual flow.',
        'c_a': '(a) How capacity changes with velocity', 'c_ax': 'velocity (flood velocity = 1)', 'c_ay': 'ratio of capacity',
        'c_al': ['gravel 10 mm\n(bed load)', 'fine sand 0.2 mm\n(suspended)', 'coarse sand 1 mm\n(bed load)'],
        'c_an': '10 % more velocity:\ncoarse sand x 1.4,\nfine sand x 1.5,\ngravel x 2',
        'c_b': '(b) Clear water entering a sandy reach', 'c_bx': 'distance travelled (m)', 'c_by': 'concentration / that at capacity',
        'c_bl': ['fine sand 0.2 mm', 'fine sand 0.1 mm', 'silt 0.02 mm'],
        'b_title': 'The bed rises or falls by the difference between in and out',
        'b_sub': 'Schematic. Brown arrows: amount of sediment carried. A thick arrow in means deposition, a thick arrow out means erosion.',
        'b_scenes': [('Widening river (plan view)', 'flow slows down: deposition'), ('Narrowing river (plan view)', 'flow speeds up: erosion'),
                     ('Valley outlet, gentler slope', 'flow weakens: deposition (alluvial fan)'), ('Upstream of a dam', 'deep and slow: gravel at the inlet, mud beyond'),
                     ('Downstream of a dam', 'no sediment arrives: erosion'), ('Gravel pit in the bed', 'the pit fills, both sides are eroded')],
        'b_key': ['deposit', 'eroded (dashed: former bed)', 'sediment carried'],
        'a_title': 'Fine grains leave first and the surface of the bed becomes coarse (armouring)',
        'a_sub': 'Schematic. No sediment arrives from upstream, and the flow is too weak to move the coarse grains.',
        'a_steps': [('Start', 'grains of all sizes are mixed'), ('Fine grains are carried away', 'the bed falls, coarse grains stay on the surface'),
                    ('Coarse grains cover the surface', 'fine grains below are protected, erosion slows down')],
        'a_flow': 'flow',
        's_title': 'One update of ENCflow: flow, bed load, suspended load, bed',
        's_sub': 'Schematic. Steps 2 to 4 are taken once every few time steps of the flow (interval dt_geomorph).',
        's_steps': [('Solve the flow', 'Depth and velocity. Sand\nin suspension moves with\nthe same water flux'), ('Move bed load', 'Capacity on every link\nbetween cells, assumed\nto move at once'),
                    ('Exchange with the bed', 'In every cell: entrainment\nminus settling moves\nbetween water and bed'),
                    ('Move the bed', 'Bed and erodible layer rise\nor fall by the difference\nbetween in and out')],
        's_back': 'the next flow is solved on the changed bed (the change can be accelerated by morfac)',
        's_z': 'bed', 's_sd': 'erodible layer', 's_rock': 'rock (not erodible)',
    },
}
KAPPA = 0.4
DEPTH_BLUES = ['#8db8ec', '#5b97de', '#2a78d6', '#164a8c']


# ================================================================ estimates quoted in the page
def river():
    """The example river: usual flow and flood on the same slope and roughness.  {name: (h, V, ustar)}, slope, n, width."""
    h0, v0, us0, width = 2.0, 1.0, 0.08, 30.0
    slope = us0 ** 2 / (G * h0)
    n = us0 * h0 ** (1 / 6) / (v0 * math.sqrt(G))
    h1 = 4.0
    v1, us1 = h1 ** (2 / 3) * math.sqrt(slope) / n, math.sqrt(G * h1 * slope)
    return {'usual': (h0, v0, us0), 'flood': (h1, v1, us1)}, slope, n, width


def mpm(theta, crit=0.05):
    """Dimensionless bed load, Meyer-Peter & Mueller (1948), threshold 0.05."""
    return 8 * np.maximum(theta - crit, 0) ** 1.5


def qbed(ustar, d):
    """Bed load (m2/s of solid per metre of width)."""
    return mpm(shields(ustar, d)) * math.sqrt(S_REL * G * d ** 3)


def qsus(v, h, d, alpha=0.012, nu=1.0e-6):
    """Suspended sand (m2/s of solid), simplified formula of van Rijn (no waves), as f_esform = 4 in src/m_sedform.f90."""
    ucr = 0.19 * d ** 0.1 * math.log10(2 * h / d) if d <= 0.5e-3 else 8.5 * d ** 0.6 * math.log10(2 * h / d)
    m = np.maximum(v - ucr, 0) / math.sqrt(S_REL * G * d)
    return alpha * v * d * m ** 2.4 * (d * (S_REL * G / nu ** 2) ** (1 / 3)) ** -0.6


def rouse(z, p, a=0.05):
    """Concentration at relative height z over that at height a."""
    return ((1 - z) / z * a / (1 - a)) ** p


# ---------------------------------------------------------------- 1. three modes
def build_modes(lang):
    t = T[lang]
    fig, ax = canvas(856, W)
    title(ax, t['m_title'], t['m_sub'])
    text(ax, 48, 126, t['m_a'], 10.5, weight='bold')
    x0, w, gap, top, bed, bot = 48, 306, 18, 176, 470, 530
    rng = np.random.default_rng(3)
    for k, name in enumerate(t['m_names']):
        x = x0 + k * (w + gap)
        rect(ax, x, top, w, bed - top, WATER, z=1)
        rect(ax, x, bed, w, bot - bed, SOIL, z=2)
        line(ax, [(x, bed), (x + w, bed)], SOIL_EDGE, 1.2, z=6)
        ripple(ax, x, x + w, top, amp=3, wave=51)
        arrow(ax, [(x + 20, top + 34), (x + 96, top + 34)], BLUE, 2.0, size=13)
        text(ax, x + 106, top + 34, t['m_flow'], 9, color=MUTED, va='center')
        for i in range(17):                                          # grains of the bed
            grain(ax, x + 10 + 18 * i, bed + 8, 8 if i % 3 else 9, z=7)
        if k == 0:                                                   # rolling, sliding, hopping
            for gx, gy, r in ((56, 10, 11), (150, 30, 9), (246, 12, 12)):
                grain(ax, x + gx, bed - gy, r, face='#d9b88a', z=9)
            th = np.linspace(0, math.pi, 24)
            line(ax, np.column_stack([x + 150 - 44 * np.cos(th), bed - 8 - 40 * np.sin(th)]), SOIL_EDGE, 1.1, ls=(0, (4, 3)))
            arrow(ax, [(x + 74, bed - 14), (x + 100, bed - 14)], SOIL_EDGE, 1.5, size=10)
            arrow(ax, [(x + 264, bed - 14), (x + 292, bed - 14)], SOIL_EDGE, 1.5, size=10)
        if k == 1:                                                   # exponential decrease upwards, eddies
            n = 0
            while n < 90:
                gx, u = rng.uniform(8, w - 8), rng.uniform()
                gy = -62 * math.log(1 - u * (1 - math.exp(-230 / 62)))
                if gy < 6:
                    continue
                grain(ax, x + gx, bed - gy, 2.6, z=8, lw=.5); n += 1
            for cx, cy, r in ((90, 100, 34), (214, 130, 38)):
                a = np.linspace(-0.2, 1.55 * math.pi, 40)
                p = np.column_stack([x + cx + r * np.cos(a), bed - cy - r * np.sin(a)])
                line(ax, p[:-3], BLUE, 1.6, z=9)
                arrow(ax, [tuple(p[-5]), tuple(p[-1])], BLUE, 1.6, size=11)
            arrow(ax, [(x + 150, bed - 6), (x + 150, bed - 52)], SOIL_EDGE, 1.5, size=10)
            arrow(ax, [(x + 170, bed - 52), (x + 170, bed - 6)], SOIL_EDGE, 1.5, size=10)
        if k == 2:
            for gx, gy in zip(rng.uniform(6, w - 6, 150), rng.uniform(6, bed - top - 12, 150)):
                grain(ax, x + gx, bed - gy, 1.3, face=MUD, z=8, lw=.3)
        text(ax, x + w / 2, bot + 16, name, 12, weight='bold', ha='center')
    y = bot + 62
    for label, cells in t['m_rows']:
        line(ax, [(x0, y - 8), (x0 + 3 * w + 2 * gap, y - 8)], RULE, 1.0)
        text(ax, x0, y, label, 8.6, color=MUTED)
        hh = 0
        for k, c in enumerate(cells):
            tx = kblock(ax, x0 + k * (w + gap) + 4, y + 26, c, w - 10, 9.3)
            hh = max(hh, tx.get_text().count('\n') + 1)
        y += 34 + 27 * hh + 6
    # (b) Rouse profiles
    text(ax, 1070, 126, t['m_b'], 10.5, weight='bold')
    pa = plot_axes(fig, 1130, 176, 312, 480)
    us = river()[0]['usual'][2]
    z = np.linspace(0.05, 0.995, 300)
    for d, col, lab, (lx, ly) in zip((0.02e-3, 0.1e-3, 0.2e-3, 0.5e-3), DEPTH_BLUES, t['m_curves'],
                                     ((0.70, 0.90), (0.60, 0.60), (0.16, 0.44), (0.30, 0.021))):
        pa.plot(rouse(z, rubey(d) / (KAPPA * us)), z, color=col, lw=2.2)
        pa.text(lx, ly, lab, fontsize=8.8, color=INK, va='center', linespacing=1.3)
    pa.set(xlim=(0, 1.05), ylim=(0, 1), xlabel=t['m_x'], ylabel=t['m_y'], xticks=[0, .5, 1], yticks=[0, .5, 1])
    pa.xaxis.label.set_size(9); pa.yaxis.label.set_size(9)
    quiet(pa, 'both')
    return fig


# ---------------------------------------------------------------- 2. regime map
def build_regime(lang):
    t = T[lang]
    fig, ax = canvas(850, W)
    title(ax, t['r_title'], t['r_sub'])
    # (a) threshold
    text(ax, 48, 130, t['r_a'], 10.5, weight='bold')
    x, bed = 48, 330
    rect(ax, x, 176, 400, bed - 176, WATER, z=1)
    rect(ax, x, bed, 400, 34, SOIL, z=2)
    for i in range(9):
        grain(ax, x + 24 + 44 * i, bed + 2, 21, z=6)
    grain(ax, x + 178, bed - 34, 23, face='#d9b88a', z=9, lw=1.2)
    for yy, ln in ((228, 84), (256, 70), (284, 52)):
        arrow(ax, [(x + 40, yy), (x + 40 + ln, yy)], BLUE, 2.0, size=12)
    text(ax, x + 40, 186, t['r_a1'], 9.2)
    arrow(ax, [(x + 178, bed - 34), (x + 178, bed + 44)], INK, 2.0, size=13, z=12)
    text(ax, x + 214, bed - 66, t['r_a2'], 9.2)
    text(ax, x, 378, t['r_an'], 9.5)
    # (b) suspension
    text(ax, 48, 478, t['r_b'], 10.5, weight='bold')
    y0 = 520
    rect(ax, x, y0, 400, 170, WATER, z=1)
    rect(ax, x, y0 + 170, 400, 16, SOIL, z=2)
    cx, cy, r = x + 172, y0 + 92, 54
    a = np.linspace(-0.45 * math.pi, 1.15 * math.pi, 50)
    p = np.column_stack([cx + r * np.cos(a), cy - r * np.sin(a)])
    line(ax, p[:-3], BLUE, 2.0, z=6)
    arrow(ax, [tuple(p[-5]), tuple(p[-1])], BLUE, 2.0, size=13)
    grain(ax, x + 276, cy, 11, face='#d9b88a', z=9, lw=1.2)
    arrow(ax, [(x + 276, cy + 12), (x + 276, cy + 64)], INK, 2.0, size=13, z=12)
    arrow(ax, [(x + 250, cy + 34), (x + 250, cy - 46)], BLUE, 2.0, size=13, z=12)
    text(ax, x + 14, y0 + 10, t['r_b1'], 9.2)
    text(ax, x + 298, cy + 26, t['r_b2'], 9.2)
    text(ax, x, y0 + 200, t['r_bn'], 9.5)
    # (c) map
    text(ax, 530, 130, t['r_c'], 10.5, weight='bold')
    pa = plot_axes(fig, 610, 212, 840, 536)
    d = np.logspace(-5, -1, 400)                                      # m
    ws = np.array([rubey(v) for v in d])
    crit = np.sqrt(0.05 * S_REL * G * d)
    lo, hi = 0.01, 1.0
    cap = lambda v: np.clip(v, lo, hi)
    fills = ['#e4edf9', '#c3d9f4', '#9dc1ec', '#7dace4']
    mm = d * 1e3
    pa.fill_between(mm, lo, cap(crit), color='#eeeff1', lw=0, zorder=1)
    bounds = [crit, np.maximum(ws, crit), np.maximum(ws / (KAPPA * 1.2), crit), np.maximum(ws / (KAPPA * 0.8), crit), np.full_like(d, hi)]
    for k, f in enumerate(fills):
        pa.fill_between(mm, cap(bounds[k]), cap(bounds[k + 1]), color=f, lw=0, zorder=1)
    for b, lw in zip(bounds[1:4], (1.8, 1.0, 1.0)):
        ok = b > crit * 1.0001
        pa.plot(mm[ok], np.where(b[ok] <= hi, b[ok], np.nan), color=BLUE, lw=lw, zorder=3)
    ok = d >= 0.07e-3
    pa.plot(mm[ok], np.where(crit[ok] <= hi, crit[ok], np.nan), color=INK, lw=2.0, zorder=4)
    flows = river()[0]
    torrent = math.sqrt(G * 1.0 / 50)
    for us, lab in ((flows['usual'][2], t['r_line'][0]), (flows['flood'][2], t['r_line'][1]), (torrent, t['r_line'][2])):
        pa.axhline(us, color=INK, lw=1.0, ls=(0, (5, 4)), zorder=5)
        pa.text(92, us * 1.05, lab, fontsize=8.6, color=INK, ha='right', va='bottom', zorder=8)
    for dd in (0.02, 0.2, 0.5, 1, 10):
        pa.plot(dd, flows['usual'][2], 'o', ms=7.5, mfc=ORANGE, mec=WHITE, mew=1.2, zorder=9)
    zones = [(12, 0.0165), (5.6, 0.158), None, None, (0.037, 0.30)]
    for (zx, zy), lab in zip([z for z in zones if z], [t['r_zone'][0], t['r_zone'][1], t['r_zone'][4]]):
        pa.text(zx, zy, lab, fontsize=11, color=INK, weight='bold', ha='center', va='center', zorder=8)
    for (zx, zy), (ax_, ay_), lab in (((0.70, 0.62), (1.02, 0.215), t['r_zone'][2]), ((0.21, 0.62), (0.47, 0.166), t['r_zone'][3])):
        pa.annotate(lab, (ax_, ay_), (zx, zy), fontsize=11, weight='bold', color=INK, ha='center', va='center', zorder=9,
                    arrowprops=dict(arrowstyle='-', color=MUTED, lw=1.0, shrinkA=2, shrinkB=0))
    pa.set(xscale='log', yscale='log', xlim=(0.01, 100), ylim=(lo, hi), xlabel=t['r_x'], ylabel=t['r_y'])
    pa.set_xticks([0.01, 0.1, 1, 10, 100], ['0.01', '0.1', '1', '10', '100'])
    pa.set_yticks([0.01, 0.1, 1], ['0.01', '0.1', '1'])
    pa.minorticks_off()
    pa.xaxis.label.set_size(9.5); pa.yaxis.label.set_size(9.5)
    quiet(pa)
    # size classes above the axes
    px = lambda v: 610 + (math.log10(v) + 2) / 4 * 840
    for a_, b_, lab in ((0.01, 0.075, t['r_class'][0]), (0.075, 2, t['r_class'][1]), (2, 75, t['r_class'][2])):
        dim(ax, (px(a_), 200), (px(b_), 200))
        text(ax, (px(a_) + px(b_)) / 2, 169, lab, 9, color=MUTED, ha='center')
    return fig


# ---------------------------------------------------------------- 3. capacity
def build_capacity(lang):
    t = T[lang]
    fig, ax = canvas(660, W)
    title(ax, t['c_title'], t['c_sub'])
    flows = river()[0]
    h1, v1, us1 = flows['flood']
    text(ax, 48, 130, t['c_a'], 10.5, weight='bold')
    pa = plot_axes(fig, 118, 180, 520, 390)
    f = np.linspace(0.5, 1.5, 201)
    g = np.array([float(qbed(us1 * k, 10e-3)) for k in f]) / float(qbed(us1, 10e-3))
    s = np.array([float(qsus(v1 * k, h1, 0.2e-3)) for k in f]) / float(qsus(v1, h1, 0.2e-3))
    c = np.array([float(qbed(us1 * k, 1e-3)) for k in f]) / float(qbed(us1, 1e-3))
    for y, col, lab, dy in zip((g, s, c), ('#8c5a2b', BLUE, '#c9954f'), t['c_al'], (0, 0, 0)):
        pa.plot(f, y, color=col, lw=2.4)
        pa.text(1.515, y[-1] + dy, lab, fontsize=8.8, color=INK, va='center', linespacing=1.3)
    pa.plot([1], [1], 'o', ms=7, mfc=INK, mec=WHITE, mew=1.2, zorder=9)
    pa.set(xlim=(0.5, 1.5), ylim=(0, 10), xlabel=t['c_ax'], ylabel=t['c_ay'], xticks=[.5, .75, 1, 1.25, 1.5], yticks=[0, 2, 4, 6, 8, 10])
    pa.text(0.53, 9.6, t['c_an'], fontsize=9.2, color=INK, va='top', linespacing=1.45)
    quiet(pa, 'both')
    text(ax, 850, 130, t['c_b'], 10.5, weight='bold')
    pb = plot_axes(fig, 920, 180, 400, 390)
    h0, v0, _ = flows['usual']
    x = np.linspace(0, 1000, 401)
    for d, col, lab in zip((0.2e-3, 0.1e-3, 0.02e-3), (DEPTH_BLUES[3], DEPTH_BLUES[2], DEPTH_BLUES[0]), t['c_bl']):
        y = 1 - np.exp(-x * rubey(d) / (h0 * v0))
        pb.plot(x, y, color=col, lw=2.4)
        pb.text(1015, y[-1] + (0.035 if d > 0.15e-3 else -0.035 if d > 0.05e-3 else 0), lab, fontsize=8.8, color=INK, va='center')
    pb.set(xlim=(0, 1000), ylim=(0, 1.05), xlabel=t['c_bx'], ylabel=t['c_by'], xticks=[0, 250, 500, 750, 1000], yticks=[0, .5, 1])
    quiet(pb, 'both')
    for p in (pa, pb):
        p.xaxis.label.set_size(9.3); p.yaxis.label.set_size(9.3)
    return fig


# ---------------------------------------------------------------- 4. where the bed rises and falls
SCOUR = '#f3d6c7'


def flux(ax, x, y, big, down=0):
    lw, ln, size = (6.0, 74, 23) if big else (2.0, 56, 13)
    arrow(ax, [(x, y), (x + ln, y + down)], SOIL_EDGE, lw, size=size, z=14)


def build_bed(lang):
    t = T[lang]
    fig, ax = canvas(850, W)
    title(ax, t['b_title'], t['b_sub'])
    cw, ch, gx, gy = 452, 296, 24, 28
    for k, (head, note) in enumerate(t['b_scenes']):
        x, y = 48 + (k % 3) * (cw + gx), 136 + (k // 3) * (ch + gy)
        rect(ax, x, y, cw, ch, WHITE, GRID, 1.1, z=0)
        text(ax, x + 16, y + 12, head, 10.2, weight='bold')
        text(ax, x + 16, y + ch - 40, note, 9.4)
        X = lambda v: x + v
        Y = lambda v: y + v
        P = lambda pts: [(X(a), Y(b)) for a, b in pts]
        if k in (0, 1):                                               # plan views
            wide, slim = (72, 168), (100, 140)
            a, b = (slim, wide) if k == 0 else (wide, slim)
            mid = 134
            sm = lambda u, v: [(170, u), (186, u + (v - u) * .2), (214, u + (v - u) * .8), (230, v)]
            up = [(0, a[0])] + sm(a[0], b[0]) + [(cw, b[0])]
            lo = [(0, a[1])] + sm(a[1], b[1]) + [(cw, b[1])]
            off = 14
            shift = lambda pts: [(p, q + off) for p, q in pts]
            up, lo = shift(up), shift(lo)
            rect(ax, x + 1, y + 50, cw - 2, 176, SOIL, z=1)
            poly(ax, P(up) + P(lo)[::-1], WATER, z=2)
            for e in (up, lo):
                line(ax, P(e), SOIL_EDGE, 1.4, z=6)
            if k == 0:
                e = np.linspace(0, 2 * math.pi, 40)
                poly(ax, [(X(286 + 52 * math.cos(q)), Y(mid + 32 * math.sin(q))) for q in e], DEPOSIT, SOIL_EDGE, 1.0, z=5)
            else:
                e = np.linspace(0, 2 * math.pi, 40)
                poly(ax, [(X(286 + 56 * math.cos(q)), Y(mid + 15 * math.sin(q))) for q in e], SCOUR, SOIL_EDGE, 1.0, z=5, ls=(0, (4, 3)))
            flux(ax, X(42), Y(mid), k == 0)
            flux(ax, X(364), Y(mid), k == 1)
            continue
        base = 236
        if k == 2:                                                    # slope break
            bed = [(0, 104), (190, 194), (cw, 212)]
            poly(ax, P(bed + [(cw, base), (0, base)]), SOIL, z=2)
            dep = [(110, 156), (190, 173), (330, 198), (410, 209), (190, 194)]
            poly(ax, P(dep), DEPOSIT, SOIL_EDGE, 1.0, z=3)
            surf = [(0, 92), (110, 144), (190, 161), (330, 187), (cw, 199)]
            poly(ax, P(surf + [(cw, 212), (410, 209), (330, 198), (190, 173), (110, 156), (0, 104)]), WATER, z=4)
            line(ax, P(surf), BLUE, 1.6, z=6)
            line(ax, P(bed), SOIL_EDGE, 1.3, ls=(0, (4, 3)), z=7)
            arrow(ax, P([(40, 78), (106, 109)]), SOIL_EDGE, 6.0, size=23, z=14)
            flux(ax, X(384), Y(172), False)
        if k == 3:                                                    # upstream of a dam
            bed = [(0, 112), (372, 214), (cw, 220)]
            poly(ax, P(bed + [(cw, base), (0, base)]), SOIL, z=2)
            lev = 100
            poly(ax, P([(0, 104), (24, lev), (364, lev), (364, 212), (0, 112)]), WATER, z=3)
            line(ax, P([(0, 98), (24, lev), (364, lev)]), BLUE, 1.6, z=7)
            poly(ax, P([(0, 111), (30, 107), (132, 110), (172, 158), (80, 134)]), DEPOSIT, SOIL_EDGE, 1.0, z=5)
            poly(ax, P([(172, 159), (250, 170), (364, 196), (364, 212), (250, 181)]), MUD, SOIL_EDGE, .8, z=5)
            poly(ax, P([(364, 84), (380, 84), (404, 218), (364, 214)]), '#8f9297', z=8)
            flux(ax, X(20), Y(78), True)
            flux(ax, X(392), Y(76), False)
        if k == 4:                                                    # downstream of a dam
            old, new = 150, [(94, 150), (112, 186), (150, 202), (250, 192), (380, 164), (cw, 154)]
            poly(ax, P([(0, 220), (100, 220)] + new + [(cw, base), (0, base)]), SOIL, z=2)
            poly(ax, P([(80, 122), (cw, 130)] + new[::-1]), WATER, z=3)
            poly(ax, P([(94, old), (cw, old)] + new[::-1]), SCOUR, z=4)
            line(ax, P([(88, 122), (cw, 130)]), BLUE, 1.6, z=7)
            line(ax, P(new), SOIL_EDGE, 1.3, z=7)
            line(ax, P([(94, old), (cw, old)]), SOIL_EDGE, 1.3, ls=(0, (4, 3)), z=7)
            poly(ax, P([(0, 74), (60, 74), (60, 222), (0, 222)]), WATER, z=3)
            line(ax, P([(0, 74), (60, 74)]), BLUE, 1.6, z=7)
            poly(ax, P([(60, 60), (76, 60), (106, 222), (60, 222)]), '#8f9297', z=8)
            flux(ax, X(364), Y(98), True)
        if k == 5:                                                    # pit
            old = [(0, 146), (cw, 158)]
            new = [(0, 150), (96, 162), (134, 176), (176, 206), (286, 210), (320, 178), (cw, 170)]
            poly(ax, P(new + [(cw, base), (0, base)]), SOIL, z=2)
            poly(ax, P([(0, 146), (134, 150), (134, 176), (96, 162), (0, 150)]), SCOUR, z=3)
            poly(ax, P([(320, 154), (cw, 158), (cw, 170), (320, 178)]), SCOUR, z=3)
            poly(ax, P([(0, 124), (cw, 134)] + new[::-1]), WATER, z=1)
            line(ax, P([(0, 124), (cw, 134)]), BLUE, 1.6, z=7)
            poly(ax, P([(134, 176), (196, 186), (232, 208), (176, 206)]), DEPOSIT, SOIL_EDGE, 1.0, z=5)
            line(ax, P(new), SOIL_EDGE, 1.3, z=6)
            line(ax, P(old), SOIL_EDGE, 1.3, ls=(0, (4, 3)), z=7)
            line(ax, P([(134, 150), (150, 218), (298, 220), (320, 154)]), SOIL_EDGE, 1.0, ls=(0, (2, 3)), z=7)
            flux(ax, X(38), Y(100), True)
            flux(ax, X(226), Y(182), False)
            flux(ax, X(364), Y(108), True)
    y = 136 + 2 * ch + gy + 32
    x = 48
    for (kind, lab), dx in zip(zip('dsa', t['b_key']), ((200, 380, 0) if lang == 'ja' else (170, 372, 0))):
        if kind == 'd':
            rect(ax, x, y - 11, 34, 22, DEPOSIT, SOIL_EDGE, 1.0, z=4)
        elif kind == 's':
            rect(ax, x, y - 11, 34, 22, SCOUR, SOIL_EDGE, 1.0, z=4, ls=(0, (4, 3)))
        else:
            arrow(ax, [(x - 8, y), (x + 40, y)], SOIL_EDGE, 5.0, size=19)
        text(ax, x + 48, y, lab, 9.3, va='center')
        x += dx
    return fig


# ---------------------------------------------------------------- 5. armouring
def pack(rng, x0, y0, x1, y1, counts, placed=None):
    """Random non-overlapping circles.  counts: [(radius, number)], large first."""
    out = list(placed or [])
    for r, n in counts:
        done = tries = 0
        while done < n and tries < 6000:
            tries += 1
            cx, cy, rr = rng.uniform(x0 + r, x1 - r), rng.uniform(y0 + r, y1 - r), r * rng.uniform(.85, 1.1)
            if all((cx - a) ** 2 + (cy - b) ** 2 > (rr + c + .6) ** 2 for a, b, c in out):
                out.append((cx, cy, rr)); done += 1
    return out


def build_armor(lang):
    t = T[lang]
    fig, ax = canvas(560, W)
    title(ax, t['a_title'], t['a_sub'])
    w, gap, top, bed, bot = 440, 42, 142, 250, 420
    rng = np.random.default_rng(11)
    for k, (head, note) in enumerate(t['a_steps']):
        x = 48 + k * (w + gap)
        drop = (0, 20, 32)[k]
        surf = bed + drop
        rect(ax, x, top, w, bot - top, WATER, z=1)
        rect(ax, x, surf, w, bot - surf, SOIL, z=2)
        ripple(ax, x, x + w, top, amp=3, wave=55)
        arrow(ax, [(x + 22, top + 38), (x + 104, top + 38)], BLUE, 2.2, size=14)
        text(ax, x + 116, top + 38, t['a_flow'], 9, color=MUTED, va='center')
        if k:
            line(ax, [(x, bed), (x + w, bed)], SOIL_EDGE, 1.2, ls=(0, (4, 3)), z=9)
        if k == 0:
            circ = pack(rng, x, surf - 3, x + w, bot, [(17, 20), (9, 60), (4.2, 420)])
        else:
            row = 46 if k == 1 else 44
            layer = pack(rng, x, surf - 6, x + w, surf + row, [(17, 9 if k == 1 else 12), (9, 16 if k == 1 else 14), (4.2, 26 if k == 1 else 0)])
            circ = pack(rng, x, surf + row - 6, x + w, bot, [(17, 12), (9, 36), (4.2, 250)], layer)
        for cx, cy, r in circ:
            grain(ax, cx, cy, r, face='#b98f5c' if r > 13 else '#cfae82' if r > 6.5 else '#e9d6b4', lw=.7, z=6)
        if k == 1:
            for gx, gy in ((120, 26), (176, 44), (238, 22), (292, 52), (340, 28), (388, 40), (70, 14)):
                grain(ax, x + gx, bed - gy, 4.2, face='#e9d6b4', lw=.7, z=8)
            arrow(ax, [(x + 300, bed - 84), (x + 392, bed - 84)], SOIL_EDGE, 3.0, size=16)
        badge(ax, x + 16, bot + 38, str(k + 1), INK, r=16, size=9.5)
        text(ax, x + 42, bot + 38, head, 10.6, weight='bold', va='center')
        kblock(ax, x + 2, bot + 66, note, w - 6, 9.4)
        if k < 2:
            arrow(ax, [(x + w + 5, 330), (x + w + gap - 5, 330)], INK, 2.0, size=13)
    return fig


# ---------------------------------------------------------------- 6. one step of ENCflow
def build_step(lang):
    t = T[lang]
    fig, ax = canvas(690, W)
    title(ax, t['s_title'], t['s_sub'])
    w, gap, y0 = 316, 44, 146
    xs = [48 + k * (w + gap) for k in range(4)]
    for k, (x, (head, note)) in enumerate(zip(xs, t['s_steps'])):
        rect(ax, x, y0, w, 420, WHITE, GRID, 1.2, z=0)
        badge(ax, x + 28, y0 + 32, str(k + 1), INK, r=16, size=9.8)
        text(ax, x + 54, y0 + 32, head, 11 if lang == 'ja' else 10.4, weight='bold', va='center')
        text(ax, x + 18, y0 + 306, note, 9.4, color=MUTED)
        if k < 3:
            arrow(ax, [(x + w + 5, y0 + 180), (x + w + gap - 5, y0 + 180)], INK, 2.0, size=13)
        # two cells
        a, m, b, ws, rock = x + 22, x + w / 2, x + w - 22, y0 + 96, y0 + 288
        zl, zr = (y0 + 206, y0 + 222)
        if k == 3:
            zl, zr = zl + 14, zr - 14
        for xa, xb, z in ((a, m, zl), (m, b, zr)):
            rect(ax, xa, ws, xb - xa, z - ws, WATER, z=1)
            rect(ax, xa, z, xb - xa, rock - 22 - z, SOIL, z=2)
            rect(ax, xa, rock - 22, xb - xa, 22, ROCK, z=2)
            line(ax, [(xa, z), (xb, z)], SOIL_EDGE, 1.8, z=6)
        line(ax, [(a, ws), (b, ws)], BLUE, 1.6, z=6)
        line(ax, [(m, ws - 12), (m, rock)], GRID, 1.4, ls=(0, (4, 3)), z=5)
        if k == 0:
            arrow(ax, [(m - 52, ws + 34), (m + 52, ws + 34)], BLUE, 3.0, size=17)
            for gx, gy in ((-96, 52), (-70, 74), (-40, 60), (-22, 82), (26, 58), (52, 80), (84, 66), (104, 90), (8, 96), (-112, 92)):
                grain(ax, m + gx, ws + gy, 3.0, z=8, lw=.5)
            arrow(ax, [(m - 40, ws + 70), (m + 40, ws + 70)], SOIL_EDGE, 1.6, size=11)
        if k == 1:
            arrow(ax, [(m - 58, zl - 10), (m + 58, zl - 10)], SOIL_EDGE, 5.0, size=20)
            for gx in (-104, -80, 78, 104):
                grain(ax, m + gx, (zl if gx < 0 else zr) - 9, 8, z=8)
            arrow(ax, [(m - 40, ws + 34), (m + 40, ws + 34)], BLUE, 2.0, size=13)
        if k == 2:
            for xa, z in ((a + 40, zl), (m + 40, zr)):
                arrow(ax, [(xa, z - 4), (xa, ws + 26)], SOIL_EDGE, 2.4, size=14)
                arrow(ax, [(xa + 44, ws + 26), (xa + 44, z - 4)], SOIL_EDGE, 2.4, size=14)
            for gx, gy in ((-120, 40), (-52, 60), (-28, 88), (22, 44), (112, 70), (126, 100), (-128, 84)):
                grain(ax, m + gx, ws + gy, 3.0, z=8, lw=.5)
        if k == 3:
            rect(ax, a, y0 + 206, m - a, 14, SCOUR, z=5)
            rect(ax, m, zr, b - m, 14, DEPOSIT, z=5)
            for xa, xb, yy in ((a, m, y0 + 206), (m, b, y0 + 222)):
                line(ax, [(xa, yy), (xb, yy)], SOIL_EDGE, 1.2, ls=(0, (4, 3)), z=7)
            arrow(ax, [((a + m) / 2, y0 + 176), ((a + m) / 2, y0 + 204)], INK, 1.6, size=11)
            arrow(ax, [((m + b) / 2, y0 + 250), ((m + b) / 2, y0 + 224)], INK, 1.6, size=11)
        if k == 0:
            text(ax, a + 8, zl + 8, t['s_sd'], 8.6, color=INK)
            text(ax, a + 8, rock - 11, t['s_rock'], 8.2, color=INK, va='center')
    yy = y0 + 420 + 46
    line(ax, [(xs[3] + w / 2, y0 + 426), (xs[3] + w / 2, yy), (xs[0] + w / 2, yy)], INK, 2.0)
    arrow(ax, [(xs[0] + w / 2, yy), (xs[0] + w / 2, y0 + 428)], INK, 2.0, size=13)
    text(ax, W / 2, yy + 12, t['s_back'], 9.6, ha='center')
    return fig


FIGS = [('riversed_modes', build_modes), ('riversed_regime', build_regime), ('riversed_capacity', build_capacity),
        ('riversed_bed', build_bed), ('riversed_armor', build_armor), ('riversed_step', build_step)]


def draw(lang):
    return draw_all(FIGS, lang)


if __name__ == '__main__':
    flows, slope, n, width = river()
    print('slope 1/%.0f, Manning n %.4f' % (1 / slope, n))
    grain_n = lambda d: (2.5 * d) ** (1 / 6) / (7.66 * math.sqrt(G))
    for name, (h, v, us) in flows.items():
        print('%-5s h %.1f m, V %.2f m/s, u* %.3f m/s, Q %.0f m3/s, largest moving grain h I/(s 0.05) = %.1f mm'
              % (name, h, v, us, width * h * v, h * slope / (S_REL * 0.05) * 1e3))
        for d in (0.5e-3, 1e-3, 10e-3):
            part = min(1.0, (grain_n(d) / n) ** 2)
            day = 86400 * width
            print('   bed load  %5.2f mm: Shields %.3f, %6.0f m3/day of solid; grain friction only (n %.4f, share %.2f) %6.0f'
                  % (d * 1e3, shields(us, d), qbed(us, d) * day, grain_n(d), part, qbed(us * math.sqrt(part), d) * day))
        for d in (0.1e-3, 0.2e-3):
            q = float(qsus(v, h, d))
            print('   suspended %5.2f mm: %6.0f m3/day of solid, %.2f g/L' % (d * 1e3, q * 86400 * width, q / (v * h) * 2650))
    h, v, us = flows['usual']
    for d in (0.02e-3, 0.1e-3, 0.2e-3, 0.5e-3, 1e-3, 10e-3):
        print('   %5.2f mm: settling %.2e m/s, Rouse number %.2f, adaptation length %.0f m' % (d * 1e3, rubey(d), rubey(d) / (KAPPA * us), h * v / rubey(d)))
    h, v, us = flows['flood']
    for f in (0.9, 1.1, 1.5, 2.0):
        print('   velocity x %.1f: 1 mm bed load x %.2f, 0.2 mm suspended x %.2f, 10 mm bed load x %.2f'
              % (f, qbed(us * f, 1e-3) / qbed(us, 1e-3), qsus(v * f, h, 0.2e-3) / qsus(v, h, 0.2e-3), qbed(us * f, 10e-3) / qbed(us, 10e-3)))
    for h, i, name in ((1.0, 1 / 50, 'steep torrent'), (3.0, 1 / 500, 'gravel river'), (4.0, 1 / 3000, 'example flood'), (10.0, 1 / 10000, 'large lowland river')):
        print('   %-20s h %4.1f m, I 1/%.0f: u* %.3f m/s, moves grains up to %.0f mm' % (name, h, 1 / i, math.sqrt(G * h * i), h * i / (S_REL * 0.05) * 1e3))
