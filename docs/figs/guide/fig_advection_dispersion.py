"""advdisp_*: teaching diagrams for docs/users_guide/advection_dispersion.md (ja/en).

Seven figures, no ENCflow output: (1) sketch of advection, diffusion and dispersion, (2) the terms of the
advection-dispersion equation, (3) a random walk (diffusion), (4) a particle model of an open channel with the
logarithmic velocity profile (shear dispersion), (5) the distances over which a river mixes, (6) three schemes for
one-dimensional advection, (7) how the 8-link transport works.  The numbers are estimates made for this page:
functions `random_walk`, `shear_walk`, `rivers`, `advect`, `scenes` and `pulse_peak`.

Regenerate only this page with make_guide_figs.py advection_dispersion.
`python3 fig_advection_dispersion.py` prints the tables of the estimates quoted in the page.
"""
import math
from functools import lru_cache
import numpy as np
from matplotlib.collections import PathCollection
from matplotlib.markers import MarkerStyle
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle
from _terms import canvas, plot_axes, export, text, line, arrow, block, INK, MUTED, RULE, BLUE, ORANGE, WATER, BED

W = 1500
GRID, WHITE, PANEL = '#c7d0d7', '#ffffff', '#f7f8fa'
VIOLET = '#4a3aa7'                                         # passes the CVD check against BLUE and ORANGE
KAPPA, USTAR = 0.41, 0.08       # von Karman constant; friction velocity / mean velocity of the example river

T = {
    'ja': {
        # 1 sketch
        's_title': '移流・拡散・分散の違い',
        's_sub': '川を横から見た断面(縦方向を拡大)。染料の帯を流し、同じ時間だけ流れた後の姿を比べる模式図。色が濃いほど濃度が高い。',
        's_rows': [('移流', '水と一緒に運ばれる。\n形も濃さも変わらない。'),
                   ('移流 + 拡散', 'でたらめな動きが、濃い所から\n薄い所へならす。'),
                   ('移流 + 分散', '速い水と遅い水の差が引き伸ばし、\n上下の混合が帯をぼかす。')],
        's_time': ['流した直後', 'しばらく後', 'さらに後'],
        's_u': '流速', 's_same': '帯の中心は、3 つとも同じ速さで進みます(点線)。違うのは、広がり方だけです。',
        # 2 terms
        't_title': '移流分散方程式の項と、それぞれの働き',
        't_sub': '流れに沿う 1 次元の形。下のグラフは、その項だけが働いたときの濃度の変わり方(破線: 前、実線: 後)。',
        't_names': [('時間変化の項', '(非定常項・貯留項)', 'その場所の濃度が\n時間とともに変わる'),
                    ('移流項', '(対流項)', '濃度の違う水が\n流れてくる'),
                    ('拡散・分散の項', '(混合項)', '濃い所から\n薄い所へならされる'),
                    ('反応と発生の項', '(生成・消滅項、ソース項)', '分解して減る、\n加わって増える')],
        't_plots': ['1 か所で測った時系列', '形を保って下流へ動く', '低く、広くなる(量は同じ)', 'その場で減る(図)・増える'],
        't_x': '流れに沿う距離', 't_t': '時間',
        't_left': '結果', 't_right': '濃度を変える 3 つの原因',
        # 3 random walk
        'd_title': '拡散: でたらめな動きでも、全体は決まった速さで広がる',
        'd_sub': '同じ場所に置いた 4000 個の点を、1 歩ごとにでたらめな向きへ動かした模擬(試算)。点は 600 個だけを描く。青い線は 1 個の点の道すじ。',
        'd_time': '時間 {0}', 'd_sig': '広がりの幅 σ = {0}', 'd_circle': '半径 2σ の円\n(点の約 86 %)',
        'd_y': '点の割合(距離 1 あたり)', 'd_x': '初めの位置からの距離(時間 1 の σ を 1 とした目盛り)',
        'd_leg': ['模擬の点の割合', '正規分布(拡散の式の答え)'],
        'd_foot': '時間が 4 倍になるたびに、幅は 2 倍(時間の平方根)、1 方向に見た山の高さは半分になります。',
        # 4 shear dispersion
        'h_title': '分散: 流速の差と上下の混合が、前後への広がりに変わる',
        'h_sub': '水深 h の川に、上から下まで一様に入れた 2 万個の粒子の模擬(試算)。平均の流速で動く人から見た図で、右が下流。',
        'h_prof': '流速の分布', 'h_fast': '水面の近くは速い', 'h_slow': '川底の近くは遅い',
        'h_dist': ['水深の 10 倍流れた所', '水深の 100 倍流れた所', '水深の 1000 倍流れた所'],
        'h_note': ['流速の差で帯が傾く。上下には\nまだ混ざっていない', '上下に混ざり始める。上流側に\n長い裾が残る', '上下にそろい、前後に\n正規分布の形で広がる'],
        'h_z': '高さ ÷ 水深', 'h_c': '水深平均の濃度', 'h_x': '平均の位置からの距離 ÷ 水深',
        'h_leg': ['模擬の粒子', '分散係数 5.93 h u* の正規分布'],
        'h_foot': '流速は対数則、上下の混合係数は 0.41 u* z (1 − z/h)、u* は平均の流速の 0.08 倍。横軸の幅は図ごとに違います。',
        # 5 stages
        'r_title': '川に入った物質が混ざる 3 つの段階と、その距離',
        'r_sub': '岸から入った物質が、流入の地点からどれだけ流れると次の段階へ移るかの見積もり(横軸は対数目盛)。',
        'r_stage': ['1 水深の方向に混ざる途中', '2 川幅の方向に混ざる途中', '3 断面でほぼそろった後'],
        'r_model': ['3 次元の計算が要る', '平面 2 次元の計算が合う', '1 次元の計算でも足りる'],
        'r_rivers': [('小さな川', '幅 3 m・水深 0.3 m'), ('まっすぐな運河', '幅 24 m・水深 1.6 m'),
                     ('例の川', '幅 30 m・水深 2 m'), ('大きな川', '幅 190 m・水深 2.7 m')],
        'r_x': '流入の地点からの距離', 'r_ticks': ['10 m', '100 m', '1 km', '10 km', '100 km', '1000 km'],
        'r_foot': '前提は本文 5 節の表。桁の目安で、川幅の方向の混合の強さによって、2 と 3 の境は 2 倍以上変わります。',
        # 6 numerics
        'n_title': '同じ問題を 3 つの計算法で解くと',
        'n_sub': '長さ 1 km の一様な濃度の水が、流速 1 m/s で 10 km 流れた後。拡散はなく、正しい答えは形が変わらない(破線)。',
        'n_panels': [('1 次風上', 'なだらかになる(数値拡散)'), ('2 次精度・限定器なし', '波打ち、負の濃度が出る'),
                     ('2 次精度・限定器つき', '両方を抑える')],
        'n_y': '濃度(初めを 1 とした値)', 'n_x': '中心からの距離 (km)', 'n_leg': ['計算', '厳密解'],
        'n_max': '最大 {0}', 'n_min': '最小 {0}',
        'n_foot': '格子の幅 50 m、時間刻み 10 秒(クーラン数 0.2)の試算。2 次精度・限定器なしは Lax–Wendroff 法、限定器は van Leer。',
        # 7 ENCflow
        'e_title': 'ENCflow の計算: 水を運ぶリンクが、そのまま物質を運ぶ',
        'e_a': '(a) 8 本のリンクの流量', 'e_b': '(b) 面の濃度の決め方(リンクに沿った断面)',
        'e_acap': '水深を更新する式と同じリンクの流量 Q に、面の濃度 C を掛けて物質を運ぶ。矢印の太さは Q の大きさ。',
        'e_flow': '流れ', 'e_cell': 'このセルの\n水と物質が\n増減する',
        'e_cells': ['もう 1 つ\n上流', '上流\n(風上)', '下流'], 'e_c': 'セルの濃度',
        'e_face': '面の濃度 C', 'e_up': '1 次風上なら、ここ', 'e_q': '流量 Q',
        'e_bcap': '上流のセルの濃度に、3 つのセルから求めた勾配を、限定器で抑えて足す。山や谷の頂点では足さない。',
        'e_c_t': '(c) 1 ステップの順序',
        'e_steps': [('水を解く', 'リンクの流量と、新しい水深を求める'), ('物質を運ぶ', '同じ流量で移流。混合と分散の流束も足す'),
                    ('地下とやり取り', '浸み込む水・湧き出す水に同伴させる'), ('増やす・減らす', '負荷を足し、減衰・沈降の分を引く'),
                    ('濃度を求める', '物質の量 ÷ 水深。乾いたセルは 0')],
        'e_foot': '計算が持ち運ぶのは濃度ではなく、セルの水の柱が含む物質の量(g/m²)です。水と物質を同じ流量で数えるので、一様な濃度は一様のままです。',
    },
    'en': {
        's_title': 'How advection, diffusion and dispersion differ',
        's_sub': 'A river seen from the side (vertical scale exaggerated). Schematic: a band of dye after the same travel times. Darker = more concentrated.',
        's_rows': [('Advection', 'Carried along with the water.\nShape and strength unchanged.'),
                   ('Advection + diffusion', 'Random motion evens out\nhigh and low concentration.'),
                   ('Advection + dispersion', 'Fast and slow water stretch the\nband; vertical mixing blurs it.')],
        's_time': ['just released', 'a while later', 'later still'],
        's_u': 'velocity', 's_same': 'The centre of the band moves at the same speed in all three (dotted lines). Only the way it spreads differs.',
        't_title': 'The terms of the advection-dispersion equation and what each one does',
        't_sub': 'One-dimensional form along the flow. The small graphs show the effect of that term alone (dashed: before, solid: after).',
        't_names': [('rate of change', '(unsteady term, storage)', 'concentration at a\npoint changes in time'),
                    ('advection term', '(convective term)', 'water of a different\nconcentration arrives'),
                    ('diffusion / dispersion', '(mixing term)', 'high and low values\nare evened out'),
                    ('reactions and sources', '(source / sink terms)', 'lost by decay,\ngained from inputs')],
        't_plots': ['record at one station', 'moves downstream, same shape', 'lower and wider, same mass', 'shrinks in place (or grows)'],
        't_x': 'distance along the flow', 't_t': 'time',
        't_left': 'the result', 't_right': 'the three causes that change the concentration',
        'd_title': 'Diffusion: random steps, yet the crowd spreads at a fixed rate',
        'd_sub': 'Simulation: 4000 points start at one spot and take steps in random directions; 600 are drawn. Blue line: the path of one point.',
        'd_time': 'time {0}', 'd_sig': 'spread σ = {0}', 'd_circle': 'circle of radius 2σ\n(about 86 % of points)',
        'd_y': 'share of points per unit', 'd_x': 'distance from the starting spot (unit: σ at time 1)',
        'd_leg': ['simulated points', 'normal distribution (solution of the diffusion equation)'],
        'd_foot': 'Each time the elapsed time quadruples, the width doubles (square root of time) and the peak seen along one axis halves.',
        'h_title': 'Dispersion: velocity differences plus vertical mixing become a spread along the flow',
        'h_sub': 'Simulation: 20,000 particles released uniformly over the depth h, seen by an observer moving with the mean flow; downstream is to the right.',
        'h_prof': 'velocity profile', 'h_fast': 'fast near the surface', 'h_slow': 'slow near the bed',
        'h_dist': ['after 10 depths', 'after 100 depths', 'after 1000 depths'],
        'h_note': ['the profile tilts the band;\nno vertical mixing yet', 'vertical mixing sets in; a long\ntail remains upstream', 'mixed over the depth; spreads\nalong the flow as a normal curve'],
        'h_z': 'height / depth', 'h_c': 'depth-averaged conc.', 'h_x': 'distance from the mean position / depth',
        'h_leg': ['simulated particles', 'normal curve with dispersion coefficient 5.93 h u*'],
        'h_foot': 'Logarithmic velocity profile, vertical mixing coefficient 0.41 u* z (1 − z/h), u* = 0.08 × mean velocity. The horizontal ranges differ between the panels.',
        'r_title': 'The three stages of mixing in a river and how far they reach',
        'r_sub': 'Estimated distance at which a substance entering at the bank passes to the next stage (logarithmic axis).',
        'r_stage': ['1 mixing over the depth', '2 mixing over the width', '3 nearly uniform cross-section'],
        'r_model': ['needs a 3-D model', 'suits a 2-D plan model', 'a 1-D model is enough'],
        'r_rivers': [('Small stream', '3 m wide, 0.3 m deep'), ('Straight canal', '24 m wide, 1.6 m deep'),
                     ('Example river', '30 m wide, 2 m deep'), ('Large river', '190 m wide, 2.7 m deep')],
        'r_x': 'distance from the point of entry', 'r_ticks': ['10 m', '100 m', '1 km', '10 km', '100 km', '1000 km'],
        'r_foot': 'Assumptions: the table in section 5 of the page. Orders of magnitude; the boundary between 2 and 3 varies by a factor of two or more with the mixing strength.',
        'n_title': 'The same problem solved with three schemes',
        'n_sub': 'A 1 km stretch of uniform concentration after 10 km of travel at 1 m/s. No diffusion: the exact answer keeps its shape (dashed).',
        'n_panels': [('First-order upwind', 'smeared (numerical diffusion)'), ('Second order, no limiter', 'ripples and negative values'),
                     ('Second order with limiter', 'both suppressed')],
        'n_y': 'concentration (initial = 1)', 'n_x': 'distance from the centre (km)', 'n_leg': ['computed', 'exact'],
        'n_max': 'max {0}', 'n_min': 'min {0}',
        'n_foot': 'Estimates with 50 m cells and 10 s steps (Courant number 0.2). Second order without limiter: Lax–Wendroff. Limiter: van Leer.',
        'e_title': 'In ENCflow the links that carry the water also carry the substance',
        'e_a': '(a) Flow on the 8 links', 'e_b': '(b) Face concentration (section along a link)',
        'e_acap': 'The link flow Q that updates the depth is multiplied by the face concentration C to carry the substance. Arrow width = size of Q.',
        'e_flow': 'flow', 'e_cell': 'water and\nsubstance of\nthis cell change',
        'e_cells': ['second cell\nupstream', 'upstream\n(upwind)', 'downstream'], 'e_c': 'cell concentration',
        'e_face': 'face value C', 'e_up': 'first-order upwind: here', 'e_q': 'flow Q',
        'e_bcap': 'A gradient from the three cells, held down by the limiter, is added to the upstream value. At a peak or a trough nothing is added.',
        'e_c_t': '(c) Order within one time step',
        'e_steps': [('Solve the water', 'link flows and the new depth'), ('Move the substance', 'the same flows carry it; mixing fluxes are added'),
                    ('Ground exchange', 'goes with infiltrating and seeping water'), ('Add and remove', 'add loads, subtract decay and settling'),
                    ('Concentration', 'amount ÷ depth; dry cells are 0')],
        'e_foot': 'The model stores the amount of substance in the water column of each cell (g/m²), not the concentration. Water and substance are counted with the same flows, so a uniform concentration stays uniform.',
    },
}


# ================================================================ estimates quoted in the page
@lru_cache(maxsize=None)
def random_walk(n=4000, per=20, times=(1, 4, 16), seed=3):
    """Steps of equal length in random directions; the spread along one axis is sqrt(time).

    Returns ({time: (n, 2) positions}, path of one point).
    """
    rng = np.random.default_rng(seed)
    step = math.sqrt(2.0 / per)
    pos = np.zeros((n, 2))
    out, path = {}, [(0.0, 0.0)]
    for k in range(1, times[-1] * per + 1):
        a = rng.uniform(0, 2 * np.pi, n)
        pos = pos + step * np.column_stack([np.cos(a), np.sin(a)])
        path.append(tuple(pos[0]))
        if k % per == 0 and k // per in times:
            out[k // per] = pos.copy()
    return out, np.array(path)


@lru_cache(maxsize=None)
def shear_walk(n=20000, dt=0.05, ratio=USTAR, dist=(10, 100, 1000), seed=1):
    """Particles in an open channel: logarithmic profile, eddy diffusivity kappa u* z (1 - z/h) in both directions.

    Units: depth h = 1 and friction velocity u* = 1; ratio = u*/U.  The vertical random walk is a Brownian motion on
    the unit sphere (height z = (1 - cos th)/2), whose diffusivity is exactly kappa z (1 - z): no boundaries to treat.
    Returns {distance in depths: (x - U t, z)}.
    """
    rng = np.random.default_rng(seed)
    c = 1 - 2 * (np.arange(n) + 0.5) / n
    r = np.stack([np.sqrt(1 - c * c), np.zeros(n), c])
    vel = lambda z: (1 + np.log(np.maximum(z, 1e-12))) / KAPPA          # deviation from the depth-averaged velocity
    z, x = (1 - r[2]) / 2, np.zeros(n)
    steps = {int(round(d * ratio / dt)): d for d in dist}
    out = {}
    for it in range(1, max(steps) + 1):
        g = rng.standard_normal((3, n)) * math.sqrt(2 * KAPPA * dt)
        g -= (g * r).sum(0) * r
        a = np.sqrt((g * g).sum(0))
        r = r * np.cos(a) + g * np.sinc(a / np.pi)
        r /= np.sqrt((r * r).sum(0))
        zn = np.clip((1 - r[2]) / 2, 0, 1)
        ez = KAPPA * 0.5 * (z * (1 - z) + zn * (1 - zn))
        x = x + 0.5 * (vel(z) + vel(zn)) * dt + np.sqrt(2 * ez * dt) * rng.standard_normal(n)
        z = zn
        if it in steps:
            out[steps[it]] = (x.copy(), z.copy())
    return out


def rivers():
    """[(key, width, depth, velocity, h u*, transverse mixing / (h u*), end of stage 1, end of stage 2)] in m, s.

    Stage 1 ends after 100 depths, stage 2 after 0.4 u W^2 / eps_t (source at the bank; Fischer et al. 1979).
    The canal and the large river have the sizes of examples/canal_tracer and examples/missouri_dye.
    """
    out = []
    for key, w, h, u, hu, a in (('stream', 3.0, 0.3, 0.4, 0.018, 0.6), ('canal', 24.0, 1.6, 0.66, 0.064, 0.24),
                                ('example', 30.0, 2.0, 1.0, 0.16, 0.6), ('large', 190.0, 2.7, 1.75, 0.19, 0.6)):
        out.append((key, w, h, u, hu, a, 100 * h, 0.4 * u * w * w / (a * hu)))
    return out


def advect(scheme, width=1000.0, dx=50.0, cr=0.2, dist=10000.0, n=400):
    """Advection of a rectangular pulse with u = 1 m/s.  'up1' first-order upwind, 'lw' Lax-Wendroff,
    'lim' van Leer limited face value with a forward Euler step.  Returns (x, computed, exact)."""
    x = (np.arange(n) + 0.5) * dx - 0.5 * n * dx
    exact = (np.abs(x) < 0.5 * width).astype(float)
    c = np.roll(exact, -int(round(dist / dx)))
    for _ in range(int(round(dist / dx / cr))):
        up, dn = np.roll(c, 1), np.roll(c, -1)
        if scheme == 'up1':
            f = c
        elif scheme == 'lw':
            f = c + 0.5 * (1 - cr) * (dn - c)
        else:
            a, d = c - up, dn - c
            s = np.where(a + d == 0, 1.0, a + d)
            f = c + np.where(a * d > 0, a * d / s, 0.0)
        c = c - cr * (f - np.roll(f, 1))
    return x, c, exact


def scenes():
    """[(key, L, u, D, travel time L/u, spread sqrt(2 D L/u), Peclet number u L/D)] in m, s."""
    day = 86400.0
    data = (('river, along the flow', 10e3, 1.0, 60.0), ('lake', 10e3, 0.02, 8.0), ('groundwater', 10.0, 1 / day, 1 / day))
    return [(k, L, u, D, L / u, math.sqrt(2 * D * L / u), u * L / D) for k, L, u, D in data]


def pulse_peak(ratio):
    """Peak left of a rectangular pulse of duration T after a spread sigma_t in time; ratio = T / sigma_t."""
    return math.erf(ratio / (2 * math.sqrt(2)))


# ================================================================ drawing helpers
def title(ax, t, sub=None):
    text(ax, 48, 34, t, 14, weight='bold')
    if sub:
        text(ax, 48, 82, sub, 9.5, color=MUTED)


def ramp(c):
    """Concentration 0..1 -> one-hue orange ramp (light to dark)."""
    stops = [(0.0, (253, 236, 226)), (0.35, (247, 182, 148)), (0.7, (235, 104, 52)), (1.0, (190, 70, 24))]
    c = min(max(c, 0.0), 1.0)
    for (a, p), (b, q) in zip(stops, stops[1:]):
        if c <= b:
            f = (c - a) / (b - a)
            return '#%02x%02x%02x' % tuple(int(round(u + f * (v - u))) for u, v in zip(p, q))


def points(ax, x, y, size, color, alpha=1.0, z=4):
    """Many small dots as one collection (a single marker path in the SVG)."""
    path = MarkerStyle('o').get_path().transformed(MarkerStyle('o').get_transform())
    c = PathCollection([path], sizes=[size], offsets=np.column_stack([x, y]), offset_transform=ax.transData,
                       facecolor=color, edgecolor='none', alpha=alpha, zorder=z)
    c.set_transform(ax.figure.dpi_scale_trans.frozen().scale(1 / 72.0))
    ax.add_collection(c, autolim=False)


def quiet(pa, grid=None):
    for k in ('left', 'bottom'):
        pa.spines[k].set_color(GRID)
    pa.tick_params(color=GRID, labelcolor=MUTED, labelsize=8.5)
    if grid:
        pa.grid(axis=grid, color=RULE, lw=0.8, zorder=0)
        pa.set_axisbelow(True)


def key(ax, x, y, color, label, ls='-', size=9.5, lw=2.0):
    line(ax, [(x, y), (x + 44, y)], color, lw, ls=ls)
    return text(ax, x + 58, y, label, size, va='center')


# ---------------------------------------------------------------- 1. sketch
def build_sketch(lang):
    t = T[lang]
    fig, ax = canvas(860, W)
    title(ax, t['s_title'], t['s_sub'])
    xa, xb, hs = 440, 1452, 136
    xc = [640, 890, 1210]                                   # centre of the band at the three times
    tops = [186, 396, 606]
    half = 26
    levels = np.linspace(0.04, 0.96, 24)
    zz = np.linspace(0.0, 1.0, 25)
    shape = np.array([(1 + math.log(max(z, 0.02))) for z in zz])       # logarithmic profile (deviation)

    def band(y0, centre, sigma, tilt):
        """Nested polygons of a band of half width `half` blurred by sigma and shifted by tilt * profile."""
        q = np.linspace(0, 700, 2801)
        if sigma <= 0:
            curves = [(half, 1.0)]
        else:
            er = np.vectorize(math.erf)
            c = 0.5 * (er((q + half) / (math.sqrt(2) * sigma)) - er((q - half) / (math.sqrt(2) * sigma)))
            curves = [(q[np.nonzero(c >= v)[0][-1]], v) for v in levels if c[0] >= v]
        for w, v in curves:
            left = [(centre + tilt * s - w, y0 + hs * (1 - z)) for z, s in zip(zz, shape)]
            right = [(centre + tilt * s + w, y0 + hs * (1 - z)) for z, s in zip(zz, shape)]
            if tilt == 0:
                left, right = [left[0], left[-1]], [right[0], right[-1]]
            ax.add_patch(Polygon(left + right[::-1], closed=True, fc=ramp(v), ec='none', zorder=4))

    for r, (y0, (name, note)) in enumerate(zip(tops, t['s_rows'])):
        ax.add_patch(Rectangle((xa, y0), xb - xa, hs, fc=WATER, ec='none', zorder=2))
        ax.add_patch(Rectangle((xa, y0 + hs), xb - xa, 10, fc=BED, ec='none', zorder=3))
        line(ax, [(xa, y0), (xb, y0)], BLUE, 1.4, z=5)
        text(ax, 48, y0 + 14, name, 13, weight='bold')
        text(ax, 48, y0 + 58, note, 9.5, color=MUTED)
        for f in (0.12, 0.31, 0.5, 0.69, 0.88):             # velocity arrows, f = height above the bed
            ln = 62 if r < 2 else 62 * (1 + 0.34 * (1 + math.log(f)))
            arrow(ax, [(xa + 18, y0 + hs * (1 - f)), (xa + 18 + ln, y0 + hs * (1 - f))], BLUE, 1.5, size=9)
        if r == 0:
            for x in xc:
                band(y0, x, 0, 0)
        elif r == 1:
            for x, s in zip(xc, (0, 26, 48)):
                band(y0, x, s, 0)
        else:
            for x, s, k in zip(xc, (0, 15, 88), (0, 46, 26)):
                band(y0, x, s, k)
    text(ax, xa + 18, tops[0] - 30, t['s_u'], 9.5, color=MUTED)
    for x, lab in zip(xc, t['s_time']):
        line(ax, [(x, tops[0] - 4), (x, tops[2] + hs + 14)], INK, 1.0, ls=(0, (1, 3)), z=7)
        text(ax, x, tops[0] - 34, lab, 10, ha='center')
    text(ax, 48, 806, t['s_same'], 10)
    return fig


# ---------------------------------------------------------------- 2. terms
EQ = [r'$\frac{\partial C}{\partial t}$', r'$u\,\frac{\partial C}{\partial x}$',
      r'$D\,\frac{\partial^2 C}{\partial x^2}$', r'$S$']


def build_terms(lang):
    t = T[lang]
    fig, ax = canvas(790, W)
    title(ax, t['t_title'], t['t_sub'])
    xs, ws = [190, 540, 910, 1275], [220, 220, 250, 220]
    cols = [('#eef0f2', '#8b9096'), (WATER, BLUE), ('#fbe3d6', ORANGE), ('#e4e0f4', VIOLET)]
    y0, bh = 140, 128
    for x, w, eq, (fill, edge) in zip(xs, ws, EQ, cols):
        ax.add_patch(FancyBboxPatch((x - w / 2, y0), w, bh, boxstyle='round,pad=0,rounding_size=10', fc=fill, ec=edge, lw=1.8, zorder=3))
        text(ax, x, y0 + bh / 2, eq, 21, ha='center', va='center')
    for a, b, s in ((0, 1, '+'), (1, 2, '='), (2, 3, '+')):
        text(ax, (xs[a] + ws[a] / 2 + xs[b] - ws[b] / 2) / 2, y0 + bh / 2, s, 20, ha='center', va='center')
    for x, (name, alias, mean) in zip(xs, t['t_names']):
        text(ax, x, y0 + bh + 20, name, 12, ha='center', weight='bold')
        text(ax, x, y0 + bh + 54, alias, 8.5, color=MUTED, ha='center')
        text(ax, x, y0 + bh + 84, mean, 9.5, ha='center')
    yb = y0 + bh + 160                                      # what follows from what
    for a, b, lab, col in ((0, 0, t['t_left'], '#8b9096'), (1, 3, t['t_right'], INK)):
        xl, xr = xs[a] - ws[a] / 2, xs[b] + ws[b] / 2
        line(ax, [(xl, yb - 10), (xl, yb), (xr, yb), (xr, yb - 10)], col, 1.3)
        text(ax, (xl + xr) / 2, yb + 9, lab, 9.5, ha='center')
    q = np.linspace(0, 10, 201)
    bell = lambda m, s, a=1.0: a * np.exp(-0.5 * ((q - m) / s) ** 2)
    data = [(None, 0.84 * bell(4.4, 1.1) + 0.27 * bell(6.2, 1.7)), (bell(2.8, 0.9), bell(6.8, 0.9)), (bell(5, 0.9), bell(5, 1.8, 0.5)), (bell(5, 0.9), bell(5, 0.9, 0.55))]
    pw, ph, yp = 250, 150, 530
    for x, (before, after), lab, (fill, edge), k in zip(xs, data, t['t_plots'], cols, range(4)):
        pa = plot_axes(fig, x - pw / 2, yp, pw, ph)
        if before is not None:
            pa.plot(q, before, color=MUTED, lw=1.5, ls=(0, (4, 3)), zorder=3)
        pa.fill_between(q, 0, after, color=edge, alpha=0.12, lw=0, zorder=2)
        pa.plot(q, after, color=edge if k else INK, lw=2.0, zorder=4)
        pa.set(xlim=(0, 10), ylim=(0, 1.15), xticks=[], yticks=[])
        quiet(pa)
        text(ax, x, yp + ph + 12, t['t_x'] if k else t['t_t'], 8.5, color=MUTED, ha='center')
        text(ax, x, yp + ph + 42, lab, 10, ha='center')
        text(ax, x - pw / 2 - 8, yp - 6, 'C', 9.5, color=MUTED, ha='right')
        if k == 1:
            pa.annotate('', xy=(6.0, 1.07), xytext=(3.2, 1.07), arrowprops=dict(arrowstyle='-|>', color=MUTED, lw=1.2))
    return fig


# ---------------------------------------------------------------- 3. random walk
def build_diffusion(lang):
    t = T[lang]
    fig, ax = canvas(960, W)
    title(ax, t['d_title'], t['d_sub'])
    pos, path = random_walk()
    times = sorted(pos)
    pw, gap, x0, y0 = 400, 66, 110, 178
    lim = 10.0
    for c, tm in enumerate(times):
        px, sig = x0 + c * (pw + gap), math.sqrt(tm)
        text(ax, px, 134, t['d_time'].format(tm), 12, weight='bold')
        text(ax, px + pw, 137, t['d_sig'].format(int(sig)), 10.5, ha='right')
        pa = plot_axes(fig, px, y0, pw, pw)
        p = pos[tm][:600]
        points(pa, p[:, 0], p[:, 1], 4.0, ORANGE, 0.8)
        pa.add_patch(Circle((0, 0), 2 * sig, fc='none', ec=INK, lw=1.4, ls=(0, (5, 3)), zorder=6))
        q = path[:tm * 20 + 1]
        pa.plot(q[:, 0], q[:, 1], color=BLUE, lw=1.1, zorder=7)
        pa.plot(*q[-1], 'o', ms=6.5, mfc=BLUE, mec=WHITE, mew=1.4, zorder=8)
        pa.set(xlim=(-lim, lim), ylim=(-lim, lim), xticks=[], yticks=[])
        for s in ('top', 'right', 'left', 'bottom'):
            pa.spines[s].set_visible(True)
            pa.spines[s].set_color(GRID)
        if c == 0:
            pa.text(0, 3.0, t['d_circle'], ha='center', va='bottom', fontsize=9, linespacing=1.4, zorder=9)
        pb = plot_axes(fig, px, y0 + pw + 34, pw, 170)
        edges = np.linspace(-lim, lim, 41)
        n, _ = np.histogram(pos[tm][:, 0], edges)
        wb = edges[1] - edges[0]
        pb.bar(0.5 * (edges[1:] + edges[:-1]), n / len(pos[tm]) / wb, wb * 0.86, color='#f4b295', zorder=3)
        g = np.linspace(-lim, lim, 241)
        pb.plot(g, np.exp(-0.5 * (g / sig) ** 2) / (sig * math.sqrt(2 * math.pi)), color=INK, lw=1.6, zorder=4)
        pb.set(xlim=(-lim, lim), ylim=(0, 0.46), xticks=[-8, -4, 0, 4, 8], yticks=[0, 0.1, 0.2, 0.3, 0.4])
        if c:
            pb.set_yticklabels([])
        quiet(pb, 'y')
    text(ax, 52, y0 + pw + 34 + 85, t['d_y'], 9.5, color=MUTED, ha='center', va='center', rotation=90)
    yb = y0 + pw + 34 + 170
    text(ax, x0 + 1.5 * pw + gap, yb + 36, t['d_x'], 9.5, color=MUTED, ha='center')
    ax.add_patch(Rectangle((x0, yb + 83), 44, 16, fc='#f4b295', ec='none', zorder=5))
    a = text(ax, x0 + 58, yb + 91, t['d_leg'][0], 9.5, va='center')
    key(ax, x0 + 330, yb + 91, INK, t['d_leg'][1], lw=1.6)
    text(ax, 48, yb + 128, t['d_foot'], 10)
    return fig


# ---------------------------------------------------------------- 4. shear dispersion
def build_shear(lang):
    t = T[lang]
    fig, ax = canvas(850, W)
    title(ax, t['h_title'], t['h_sub'])
    out = shear_walk()
    y0, ph, yb, pb_h = 232, 190, 480, 180
    # velocity profile
    px, pw = 104, 160
    pa = plot_axes(fig, px, y0, pw, ph)
    z = np.linspace(0.004, 1, 120)
    u = 1 + USTAR / KAPPA * (1 + np.log(z))
    pa.fill_betweenx(z, 0, u, color=WATER, lw=0, zorder=2)
    pa.plot(u, z, color=BLUE, lw=2, zorder=4)
    for f in (0.06, 0.25, 0.5, 0.75, 0.96):
        pa.annotate('', xy=(1 + USTAR / KAPPA * (1 + math.log(f)), f), xytext=(0, f),
                    arrowprops=dict(arrowstyle='-|>', color=BLUE, lw=1.4, shrinkA=0, shrinkB=0), zorder=5)
    pa.set(xlim=(0, 1.32), ylim=(0, 1), xticks=[], yticks=[0, 0.5, 1])
    quiet(pa)
    text(ax, px, 142, t['h_prof'], 11, weight='bold')
    text(ax, px, y0 - 34, t['h_fast'], 9, color=MUTED)
    text(ax, px, y0 + ph + 10, t['h_slow'], 9, color=MUTED)
    text(ax, 42, y0 + ph / 2, t['h_z'], 9.5, color=MUTED, ha='center', va='center', rotation=90)
    x0, pw, gap = 330, 348, 38
    lims, ticks = (8, 32, 100), ([-8, -4, 0, 4, 8], [-30, -15, 0, 15, 30], [-100, -50, 0, 50, 100])
    for c, (d, lim, tk) in enumerate(zip(sorted(out), lims, ticks)):
        px = x0 + c * (pw + gap)
        x, zz = out[d]
        text(ax, px, 142, t['h_dist'][c], 11, weight='bold')
        text(ax, px, 174, t['h_note'][c], 9, color=MUTED)
        pa = plot_axes(fig, px, y0, pw, ph)
        pa.set_facecolor(WATER)
        k = np.abs(x) < lim
        pick = np.nonzero(k)[0][::len(x) // 700]
        points(pa, x[pick], zz[pick], 3.6, '#c94f1f', 0.85)
        pa.set(xlim=(-lim, lim), ylim=(0, 1), xticks=[], yticks=[])
        pa.spines['bottom'].set_color(BED)
        pa.spines['bottom'].set_linewidth(3)
        pa.spines['left'].set_visible(False)
        pb = plot_axes(fig, px, yb, pw, pb_h)
        sig = math.sqrt(2 * 5.93 * USTAR * d)
        edges = np.linspace(-lim, lim, 49)
        n, _ = np.histogram(x, edges)
        wb = edges[1] - edges[0]
        g = np.linspace(-lim, lim, 241)
        norm = np.exp(-0.5 * (g / sig) ** 2) / (sig * math.sqrt(2 * math.pi))
        dens = n / len(x) / wb
        top = max(dens.max(), norm.max())
        pb.bar(0.5 * (edges[1:] + edges[:-1]), dens / top, wb * 0.88, color='#f4b295', zorder=3)
        pb.plot(g, norm / top, color=INK, lw=1.6, ls=(0, (5, 3)), zorder=4)
        pb.set(xlim=(-lim, lim), ylim=(0, 1.08), xticks=tk, yticks=[])
        quiet(pb)
        if c == 0:
            text(ax, px - 22, yb + pb_h / 2, t['h_c'], 9.5, color=MUTED, ha='center', va='center', rotation=90)
    text(ax, x0 + 1.5 * pw + gap, yb + pb_h + 36, t['h_x'], 9.5, color=MUTED, ha='center')
    yl = yb + pb_h + 92
    ax.add_patch(Rectangle((x0, yl - 8), 44, 16, fc='#f4b295', ec='none', zorder=5))
    text(ax, x0 + 58, yl, t['h_leg'][0], 9.5, va='center')
    key(ax, x0 + 300, yl, INK, t['h_leg'][1], ls=(0, (5, 3)), lw=1.6)
    block(ax, 48, yl + 36, t['h_foot'], W - 96, 9, color=MUTED)
    return fig


# ---------------------------------------------------------------- 5. stages of mixing in rivers
STAGE = ['#cfe0f6', '#7fb0ea', '#1c5cab']                   # one hue, light to dark: ordered stages


def dist_label(d):
    if d < 1000:
        return f'{float(f"{d:.2g}"):.0f} m'
    return f'{float(f"{d / 1000:.2g}"):g} km'


def build_stages(lang):
    t = T[lang]
    fig, ax = canvas(750, W)
    title(ax, t['r_title'], t['r_sub'])
    x0, x1, y0, rh, bh = 330, 1440, 250, 88, 38
    lo, hi = 1.0, 6.0
    px = lambda d: x0 + (math.log10(d) - lo) / (hi - lo) * (x1 - x0)
    for k, lab in enumerate(t['r_ticks']):
        x = x0 + k * (x1 - x0) / 5
        line(ax, [(x, y0 - 14), (x, y0 + 4 * rh)], RULE, 0.8, z=1)
        text(ax, x, y0 + 4 * rh + 12, lab, 9, color=MUTED, ha='center')
    text(ax, (x0 + x1) / 2, y0 + 4 * rh + 44, t['r_x'], 9.5, color=MUTED, ha='center')
    # legend: the three stages, with the kind of model that suits each
    for k, (a, b) in enumerate(zip(t['r_stage'], t['r_model'])):
        x = 330 + k * 385
        ax.add_patch(Rectangle((x, 146), 24, 24, fc=STAGE[k], ec='none', zorder=4))
        text(ax, x + 38, 142, a, 10)
        text(ax, x + 38, 172, b, 9, color=MUTED)
    for r, ((name, size), row) in enumerate(zip(t['r_rivers'], rivers())):
        y = y0 + r * rh + 8
        text(ax, x0 - 24, y - 6, name, 11, ha='right', weight='bold')
        text(ax, x0 - 24, y + 24, size, 9, color=MUTED, ha='right')
        e1, e2 = px(row[6]), px(row[7])
        for a, b, col in ((x0, e1 - 1.5, STAGE[0]), (e1 + 1.5, e2 - 1.5, STAGE[1]), (e2 + 1.5, x1, STAGE[2])):
            ax.add_patch(Rectangle((a, y), b - a, bh, fc=col, ec='none', zorder=4))
        for e, v in ((e1, row[6]), (e2, row[7])):
            text(ax, e, y + bh + 7, dist_label(v), 9.5, ha='center', bbox=dict(boxstyle='square,pad=0.12', fc=WHITE, ec='none'))
        for a, b, s, c in ((x0, e1, '1', INK), (e1, e2, '2', INK), (e2, x1, '3', WHITE)):
            text(ax, (a + b) / 2, y + bh / 2, s, 10, ha='center', va='center', color=c)
    block(ax, 48, 700, t['r_foot'], W - 96, 9, color=MUTED)
    return fig


# ---------------------------------------------------------------- 6. numerical schemes
def build_numerics(lang):
    t = T[lang]
    fig, ax = canvas(690, W)
    title(ax, t['n_title'], t['n_sub'])
    x0, pw, gap, y0, ph = 118, 414, 44, 214, 320
    for c, (sch, (name, note)) in enumerate(zip(('up1', 'lw', 'lim'), t['n_panels'])):
        px = x0 + c * (pw + gap)
        text(ax, px, 138, name, 12, weight='bold')
        text(ax, px, 172, note, 9.5, color=MUTED)
        pa = plot_axes(fig, px, y0, pw, ph)
        x, comp, exact = advect(sch)
        km = x / 1000
        xe = np.array([-2.5, -0.5, -0.5, 0.5, 0.5, 2.5])
        pa.axhline(0, color=GRID, lw=1.0, zorder=2)
        pa.plot(km, comp, color=BLUE, lw=2.0, zorder=5)
        pa.plot(xe, [0, 0, 1, 1, 0, 0], color=INK, lw=1.4, ls=(0, (5, 3)), zorder=6)
        pa.set(xlim=(-2.5, 2.5), ylim=(-0.45, 1.4), xticks=[-2, -1, 0, 1, 2], yticks=[0, 0.5, 1])
        if c:
            pa.set_yticklabels([])
        quiet(pa, 'y')
        i, j = int(np.argmax(comp)), int(np.argmin(comp))
        if sch == 'up1':
            pa.text(0.62, comp[i], t['n_max'].format(f'{comp[i]:.2f}'), ha='left', va='bottom', fontsize=9.5)
        elif sch == 'lw':
            pa.text(km[i] + 0.12, comp[i] + 0.02, t['n_max'].format(f'{comp[i]:.2f}'), ha='left', va='bottom', fontsize=9.5)
            pa.text(km[j] - 0.12, comp[j], t['n_min'].format(f'{comp[j]:.2f}'.replace('-', '−')), ha='right', va='center', fontsize=9.5)
        else:
            pa.text(0, comp[i] + 0.05, t['n_max'].format(f'{comp[i]:.2f}'), ha='center', va='bottom', fontsize=9.5)
    text(ax, 48, y0 + ph / 2, t['n_y'], 9.5, color=MUTED, ha='center', va='center', rotation=90)
    text(ax, x0 + 1.5 * pw + gap, y0 + ph + 34, t['n_x'], 9.5, color=MUTED, ha='center')
    yl = y0 + ph + 84
    key(ax, x0, yl, BLUE, t['n_leg'][0])
    key(ax, x0 + 210, yl, INK, t['n_leg'][1], ls=(0, (5, 3)), lw=1.4)
    block(ax, 48, yl + 28, t['n_foot'], W - 96, 9, color=MUTED)
    return fig


# ---------------------------------------------------------------- 7. transport on the 8 links
def build_enc(lang):
    t = T[lang]
    fig, ax = canvas(980, W)
    title(ax, t['e_title'])
    # (a) 3 x 3 cells with the flow on the links
    text(ax, 48, 92, t['e_a'], 12, weight='bold')
    d, gx, gy = 128, 110, 150
    for i in range(4):
        line(ax, [(gx + i * d, gy), (gx + i * d, gy + 3 * d)], GRID, 1.0, z=2)
        line(ax, [(gx, gy + i * d), (gx + 3 * d, gy + i * d)], GRID, 1.0, z=2)
    ax.add_patch(Rectangle((gx + d, gy + d), d, d, fc=WATER, ec='none', zorder=1))
    mid = lambda i, j: (gx + (i + 0.5) * d, gy + (j + 0.5) * d)
    c0 = mid(1, 1)
    ang = math.radians(24)                                  # flow towards the lower right
    ux, uy = math.cos(ang), math.sin(ang)
    for i in range(3):
        for j in range(3):
            p = mid(i, j)
            ax.plot(*p, 'o', ms=5, color=MUTED, zorder=9)
            if (i, j) == (1, 1):
                continue
            ex, ey = p[0] - c0[0], p[1] - c0[1]
            ln = math.hypot(ex, ey)
            q = (ux * ex + uy * ey) / ln                    # flow along the link, positive outwards
            a, b = (c0, p) if q > 0 else (p, c0)
            s0, s1 = 0.18, 0.80
            pa, pb = [(a[0] + s * (b[0] - a[0]), a[1] + s * (b[1] - a[1])) for s in (s0, s1)]
            if abs(q) > 0.05:
                arrow(ax, [pa, pb], BLUE, 0.8 + 4.2 * abs(q), size=8 + 10 * abs(q), z=7)
    arrow(ax, [(gx + 3 * d + 26, gy + 26), (gx + 3 * d + 26 + 92 * ux, gy + 26 + 92 * uy)], MUTED, 1.6, size=12)
    text(ax, gx + 3 * d + 62, gy + 4, t['e_flow'], 9.5, color=MUTED)
    text(ax, gx + 3 * d + 22, gy + 1.5 * d, t['e_cell'], 9.5, va='center')
    line(ax, [(gx + 3 * d + 16, gy + 1.5 * d + 18), (gx + 2 * d - 6, gy + 1.5 * d + 34)], MUTED, 0.9, z=10)
    block(ax, 48, gy + 3 * d + 24, t['e_acap'], 610, 9.5, color=MUTED)
    # (b) face value along a link
    xo = 750
    text(ax, xo, 92, t['e_b'], 12, weight='bold')
    bx, bw, base, top = xo + 40, 190, 470, 180
    vals = [0.86, 0.60, 0.22]
    hh = lambda v: base - v * (base - top)
    for k, (v, lab) in enumerate(zip(vals, t['e_cells'])):
        x = bx + k * bw
        ax.add_patch(Rectangle((x + 1.5, hh(v)), bw - 3, base - hh(v), fc='#fbe3d6', ec='none', zorder=2))
        line(ax, [(x + 1.5, hh(v)), (x + bw - 1.5, hh(v))], ORANGE, 2.2, z=5)
        text(ax, x + bw / 2, base + 12, lab, 9.5, color=MUTED, ha='center')
        ax.plot(x + bw / 2, hh(v), 'o', ms=7, mfc=ORANGE, mec=WHITE, mew=1.4, zorder=8)
    line(ax, [(bx, base), (bx + 3 * bw, base)], GRID, 1.2, z=3)
    text(ax, bx + 8, hh(vals[0]) - 34, t['e_c'], 9.5)
    xf = bx + 2 * bw
    a_, d_ = vals[1] - vals[0], vals[2] - vals[1]
    vf = vals[1] + a_ * d_ / (a_ + d_)
    line(ax, [(xf, base), (xf, top + 6)], INK, 1.1, ls=(0, (4, 3)), z=6)
    line(ax, [(xf - bw / 2, hh(vals[1])), (xf, hh(vf))], INK, 1.4, z=7)
    ax.plot(xf, hh(vals[1]), 'o', ms=8, mfc=WHITE, mec=MUTED, mew=1.5, zorder=9)
    ax.plot(xf, hh(vf), 'D', ms=8.5, mfc=INK, mec=WHITE, mew=1.4, zorder=10)
    text(ax, xf + 16, hh(vals[1]) - 10, t['e_up'], 9, color=MUTED, va='center')
    text(ax, xf + 20, hh(vf) + 2, t['e_face'], 10.5, va='center', weight='bold')
    arrow(ax, [(xf - 52, top - 6), (xf + 58, top - 6)], BLUE, 3.0, size=16)
    text(ax, xf + 70, top - 6, t['e_q'], 10, va='center')
    block(ax, xo, gy + 3 * d + 24, t['e_bcap'], W - 48 - xo, 9.5, color=MUTED)
    # (c) order within a step
    yc = 700
    line(ax, [(48, yc - 26), (W - 48, yc - 26)], RULE, 1.0)
    text(ax, 48, yc - 6, t['e_c_t'], 12, weight='bold')
    n, gap = 5, 26
    bw = (W - 96 - (n - 1) * gap) / n
    for k, (name, what) in enumerate(t['e_steps']):
        x = 48 + k * (bw + gap)
        ax.add_patch(FancyBboxPatch((x, yc + 40), bw, 132, boxstyle='round,pad=0,rounding_size=8',
                                    fc=PANEL if k != 1 else '#edf4fc', ec=GRID if k != 1 else BLUE, lw=1.2, zorder=3))
        text(ax, x + 16, yc + 54, f'{k + 1}  {name}', 10.5, weight='bold')
        block(ax, x + 16, yc + 90, what, bw - 30, 9.5)
        if k:
            arrow(ax, [(x - gap + 3, yc + 106), (x - 3, yc + 106)], MUTED, 1.4, size=10)
    block(ax, 48, yc + 200, t['e_foot'], W - 96, 9.5, color=MUTED)
    return fig


FIGS = [('advdisp_sketch', build_sketch), ('advdisp_terms', build_terms), ('advdisp_diffusion', build_diffusion),
        ('advdisp_shear', build_shear), ('advdisp_stages', build_stages), ('advdisp_numerics', build_numerics),
        ('advdisp_enc', build_enc)]


def draw(lang):
    from _schematic import drawing_style
    if lang not in T:
        raise ValueError('lang must be ja or en')
    with drawing_style():
        for stem, build in FIGS:
            last = export(build(lang), stem, lang)
    return last


if __name__ == '__main__':
    pos, _ = random_walk()
    print('random walk: time, spread along one axis, share inside 2 sigma')
    for tm, p in sorted(pos.items()):
        print(f'  {tm:3d}  {p.std():.2f}  {(np.hypot(*p.T) < 2 * math.sqrt(tm)).mean():.3f}')
    print('shear dispersion: distance / depth, spread / depth, theory sqrt(2 * 5.93 h u* t), ratio, skewness')
    for d, (x, z) in sorted(shear_walk().items()):
        th = math.sqrt(2 * 5.93 * USTAR * d)
        print(f'  {d:5d}  {x.std():6.2f}  {th:6.2f}  {x.std() / th:.2f}  {((x - x.mean()) ** 3).mean() / x.std() ** 3:5.2f}')
    print('rivers: width, depth, velocity, h u*, transverse mixing / (h u*), end of stage 1 (m), end of stage 2 (m)')
    for k, w, h, u, hu, a, e1, e2 in rivers():
        print(f'  {k:7s} {w:5.0f} {h:4.1f} {u:5.2f} {hu:.4f} {a:.2f} {e1:7.0f} {e2:9.0f}')
    print('schemes after 200 cells: pulse length in cells, max and min of upwind / Lax-Wendroff / limited')
    for cells in (2, 4, 6, 10, 20):
        r = [advect(s, width=50.0 * cells)[1] for s in ('up1', 'lw', 'lim')]
        print(f'  {cells:3d}  ' + '  '.join(f'{c.max():.2f} {c.min():.2f}' for c in r))
    print('scenes: length (m), velocity (m/s), coefficient (m2/s), travel time (h), spread (m), spread / length, Peclet number')
    for k, L, u, D, tt, s, pe in scenes():
        print(f'  {k:22s} {L:8.0f} {u:.2e} {D:.2e} {tt / 3600:9.1f} {s:8.2f} {s / L:.3f} {pe:7.0f}')
    print('peak left of a pulse: duration / sigma_t, peak')
    print('  ' + ', '.join(f'{r:g}: {pulse_peak(r):.2f}' for r in (0.5, 1, 2, 3, 4, 6)))
