"""河道の解説(docs/users_guide/channel_models.md)の説明の図。

Regenerate only these figures with make_guide_figs.py channel_models.

channel_crest(図 1): 堤防の天端の基準と壁の立つエッジ。m_geoinfo の setup_bank(f_bank_datum = 0: 河床 + 高さ、
  1: 8 近傍の堤内地のセル(河道・海のセルを除く)の地盤 + 高さを平均・最小・最大で 1 つに、2: 標高。天端は河道の
  セルごとに 1 つ。堤内地に接しない河道のセルは天端なし)と、m_swflow_enc_channel の is_wall(天端 > 両側の地盤の
  高い方のエッジだけが壁)に合わせる。(b) の標高は説明のための例。
channel_wall_length(図 2): 壁の長さの数え方(&list_enc の f_wall_length。m_swflow_enc_channel の wall_length_init・closed_corner・
  axis_wall_weight・diag_wall_weight)。辺が壁に沿って受け持つ長さは、軸の辺 (1 − r)Δ = 0.414Δ、斜めの辺 rΔ/2 = 0.293Δ
  (r = p_diagratio の既定 2 − √2)。角でつながる幅 1 セルの川では、陸どうしの斜めの辺を閉じ、軸の辺 4 本に rΔ/4 = 0.146Δ
  ずつ足す。(c) の線は辺を数えた式(1: cosθ + 0.414 sinθ、0: 広い川 0.414(3cosθ + sinθ)、角でつながる 1 セルの川
  1.243cosθ)、点は test/wallflow の Check_wallflow.py の値。
channel_width_cells(図 3): 河道幅のセルの平面積率と通過幅の上限。build_wfrac・lch_cell(L_ch = 河道の 8 近傍への
  半距離の和。まっすぐ Δ、端 Δ/2、45° √2Δ)、build_channel_frw(河道—河道エッジの q = min(W_e/面長, 1)。面長は軸
  Δ、斜め Δ²/dr = 0.707Δ。海のセルとの面も同じ。河道—堤内地のエッジには掛けない)、qb_bound(開いた辺境界の面に共通の
  q_b = min(W/W_n, 1)。流入の面は 1)に合わせる。
channel_section(図 4): 断面形 σ。sect_sigma・sect_v(σ = (h/D)^m、下限 0.01。v_h は §3 の式)。グラフは式そのもの。
channel_breach_diag(図 5): 破堤の斜めエッジの連動。breach_crest_halves(f_br_diag = 1 で、サイトの面の端を受け持つ斜めエッジの、
  サイトの側の半分も下げる。f_wall_length = 1)と、ENC の辺の分け方(既定 p_diagratio = 0.586: 法線は辺の中央 0.414Δ、
  斜めは角を挟む辺の端 0.293Δ ずつ)。(b) の値は examples/levee_breach の README の補足の表(sweep_width.py。§203)。
データ不要。
"""
import numpy as np
from _terms import *
from matplotlib.patches import FancyArrowPatch

LEFT, RIGHT = 48, 1752
WALL = ORANGE
CHAN_F, CHAN_E = '#cfe0f6', '#2a78d6'
LAND_F = '#efebe4'
SEA_F = '#a9d3ed'
HATCH_E = '#b9b4aa'


def bullets(ax, x, y, items, width, size=9.4, gap=6):
    """「・」付きの段落を順に置き、最後の下端の y を返す。"""
    for s in items:
        text(ax, x, y, '•', size, MUTED)
        y = mparagraph(ax, x + 16, y, s, width - 16, size, INK) + gap
    return y


def fit_height(fig, ax, h):
    """説明用キャンバスの高さを h ピクセルに詰める(1 データ単位 = 1 ピクセルのまま)。
    グラフの軸は上端からの位置と高さ(ピクセル)を保つ(fig_advection_donor と同じ)。"""
    h0 = fig.get_size_inches()[1] * fig.dpi
    boxes = [(a, a.get_position()) for a in fig.axes if a is not ax]
    fig.set_size_inches(fig.get_size_inches()[0], h / fig.dpi)
    ax.set_ylim(h, 0)
    for a, bx in boxes:
        top = (1 - bx.y1) * h0; hp = bx.height * h0
        a.set_position([bx.x0, 1 - (top + hp) / h, bx.width, hp / h])


def footer(ax, y, s):
    line(ax, [(LEFT, y), (RIGHT, y)], RULE, .9)
    text(ax, LEFT, y + 12, s, 9.0, MUTED)
    return y + 48


def wall_dashes(ax, p, q, color=WALL, lw=2.4, ls='-', z=8):
    """斜めエッジの壁(章の図 1 と同じ: 中心を結ぶ線の上の 2 本の短い線)。"""
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = q - p
    for lo, hi in ((.24, .43), (.57, .76)):
        a, b = p + lo * d, p + hi * d
        line(ax, [a, b], color, lw, ls=ls, z=z)


def style_axes(g):
    g.grid(True, color=RULE, lw=.6)
    g.set_axisbelow(True)


# ---------------------------------------------------------------- 図 1 天端の基準と壁の立つエッジ
T1 = {'ja': {
    'title': '堤防の天端の決まり方(f_bank_datum)と、壁の立つエッジ',
    'pa': '(a) 天端の基準(横断面。3 つとも同じ天端 11.3 m になる指定の例)',
    'd': ['f_bank_datum = 0:  河床 + 高さ', 'f_bank_datum = 1(既定):  堤内地の地盤 + 高さ',
          'f_bank_datum = 2:  標高そのもの'],
    'h': ['h = 3.3 m', 'h = 1.0 m', 'h = 11.3 m'],
    'bed': '河床 8.0', 'landL': '堤内地 10.0', 'landR': '堤内地 10.6', 'crest': '天端 11.3',
    'mean': '平均 10.3', 'aggr': 'f_bank_aggr = 1(最小)なら天端 11.0、2(最大)なら 11.6',
    'abs': '標高 0 m から',
    'pb': '(b) 壁の立つエッジ(平面。f_bank_datum = 1、平均で集約。数字は地盤の標高 m)',
    'b': ['bank0 = 1.0 m', 'bank0 = 0'],
    'cr': ['天端\n11.0', '天端\n10.0'],
    'chan': '河道', 'scope': '中央の河道のセルの 8 つのエッジだけを描いています。',
    'k': [('wall', '壁(天端 > 両側の地盤の高い方)'), ('nowall', '壁なし(地盤の段差として通常の浅水計算)')],
    'notes': ['天端は河道のセルごとに 1 つで、そのセルの全部の壁エッジに使います。f_bank_datum = 1 は、8 近傍の堤内地の'
              'セル(河道・海のセルを除く。対角を含む)の「地盤 + 高さ」を、平均(f_bank_aggr = 0)・最小(1)・最大(2)で'
              '1 つにします。堤内地に接しない河道のセルは天端を持ちません。',
              '壁は、天端が両側の地盤(河道の側は河床、堤内地の側は地盤)の高い方より高いエッジだけに立ちます。それ以下の'
              'エッジは地盤の段差として通常の浅水計算で流れます。',
              'bank0 = 0 でも堤防は有効で、平均より低い堤内地のセルへのエッジには壁が立ちます(右)。堤防なしは bank0 も '
              'fn_bank も書かないことで指定します。'],
    'foot': '模式図。標高の値は説明のための例です。'},
 'en': {
    'title': 'How the levee crest is set (f_bank_datum) and which edges get a wall',
    'pa': '(a) Reference of the crest (cross-section; three settings that give the same crest of 11.3 m)',
    'd': ['f_bank_datum = 0:  bed + height', 'f_bank_datum = 1 (default):  landside ground + height',
          'f_bank_datum = 2:  the elevation itself'],
    'h': ['h = 3.3 m', 'h = 1.0 m', 'h = 11.3 m'],
    'bed': 'bed 8.0', 'landL': 'landside 10.0', 'landR': 'landside 10.6', 'crest': 'crest 11.3',
    'mean': 'mean 10.3', 'aggr': 'crest 11.0 with f_bank_aggr = 1 (minimum), 11.6 with 2 (maximum)',
    'abs': 'from elevation 0 m',
    'pb': '(b) Edges that get a wall (plan; f_bank_datum = 1, mean aggregation; numbers are ground elevations in m)',
    'b': ['bank0 = 1.0 m', 'bank0 = 0'],
    'cr': ['crest\n11.0', 'crest\n10.0'],
    'chan': 'channel', 'scope': 'Only the eight edges of the middle channel cell are drawn.',
    'k': [('wall', 'wall (crest > the higher ground of the two sides)'),
          ('nowall', 'no wall (a ground step in the ordinary shallow-water computation)')],
    'notes': ['Each channel cell has one crest, used for all of its wall edges. f_bank_datum = 1 combines "ground + '
              'height" of the landside cells among the eight neighbours (channel and sea cells excluded; diagonals '
              'included) into one value by the mean (f_bank_aggr = 0), the minimum (1) or the maximum (2). A channel '
              'cell that touches no landside cell has no crest.',
              'A wall stands only on edges where the crest is higher than the higher ground of the two sides (the bed '
              'on the channel side, the ground on the landside). Other edges carry flow as a ground step in the '
              'ordinary shallow-water computation.',
              'bank0 = 0 still turns the levee on: edges toward landside cells lower than the mean get a wall (right). '
              'For no levee, give neither bank0 nor fn_bank.'],
    'foot': 'Schematic. The elevations are illustrative values.'}}

ZB, ZL, ZR, ZC = 8.0, 10.0, 10.6, 11.3
ZMIN, ZMAX = 6.8, 12.3


def crest_section(ax, x0, y0, cw, hz, datum, t):
    """横断面 1 つ(堤内地・河道・堤内地の 3 セル)。x0, y0: 左上。cw: 格子幅 px。hz: 高さ px。"""
    sc = hz / (ZMAX - ZMIN)
    X = lambda u: x0 + u * cw
    Y = lambda z: y0 + (ZMAX - z) * sc
    ground = [(0, ZL), (1, ZL), (1, ZB), (2, ZB), (2, ZR), (3, ZR)]
    pts = [(X(u), Y(z)) for u, z in ground]
    ax.add_patch(Polygon(pts + [(X(3), Y(ZMIN)), (X(0), Y(ZMIN))], closed=True, fc=SOIL, ec='none', zorder=1))
    line(ax, pts, BED, 1.3, z=3)
    ax.add_patch(Rectangle((X(1), Y(9.0)), cw, Y(ZB) - Y(9.0), fc=WATER, ec='none', zorder=2))
    line(ax, [(X(1), Y(9.0)), (X(2), Y(9.0))], BLUE, 1.0, z=3)
    for u in (1, 2):
        ax.plot([X(u), X(u)], [Y(ZB), Y(ZC)], color=WALL, lw=3.6, solid_capstyle='butt', zorder=6)
    line(ax, [(X(.82), Y(ZC)), (X(2.18), Y(ZC))], WALL, 1.0, ls=(0, (4, 3)), z=5)
    text(ax, X(2.2), Y(ZC), t['crest'], 9.0, WALL, va='center')
    text(ax, X(1.66), Y(ZB) + 6, t['bed'], 8.8, BED, ha='center')
    text(ax, X(.5), Y(ZL) + 18, t['landL'], 8.8, BED, ha='center')
    text(ax, X(2.5), Y(ZR) + 18, t['landR'], 8.8, BED, ha='center')
    xa = X(1.28)
    if datum == 0:
        arrow(ax, [(xa, Y(ZB) - 2), (xa, Y(ZC) + 2)], INK, 1.6, size=10)
        text(ax, xa + 10, Y((ZB + ZC) / 2 + .2), t['h'][0], 9.2, INK, va='center')
    elif datum == 1:
        zm = (ZL + ZR) / 2
        line(ax, [(X(.15), Y(zm)), (X(2.85), Y(zm))], INK, .9, ls=(0, (2, 2)), z=5)
        text(ax, X(.15), Y(zm) - 4, t['mean'], 8.8, INK, va='bottom')
        arrow(ax, [(xa, Y(zm) - 1), (xa, Y(ZC) + 2)], INK, 1.6, size=9)
        text(ax, xa + 10, Y((zm + ZC) / 2) + 2, t['h'][1], 9.2, INK, va='center')
        text(ax, X(0), Y(ZMIN) + 14, t['aggr'], 8.8, MUTED)
    else:
        yb = Y(ZMIN) + 34
        arrow(ax, [(xa, yb), (xa, Y(ZC) + 2)], INK, 1.6, size=10, z=9)
        # 縦軸の省略(≈)
        ax.add_patch(Rectangle((xa - 10, yb - 19), 20, 14, fc='white', ec='none', zorder=9.5))
        for dy in (-4, 4):
            line(ax, [(xa - 9, yb - 12 + dy + 3), (xa + 9, yb - 12 + dy - 3)], INK, 1.0, z=10)
        text(ax, xa + 12, yb - 6, t['abs'], 8.8, MUTED, va='center')
        text(ax, xa + 10, Y(9.6), t['h'][2], 9.2, INK, va='center')
    return Y(ZMIN)


PLAN_Z = {(0, 0): 10.6, (1, 0): 10.2, (2, 0): 9.8, (0, 2): 10.2, (1, 2): 9.8, (2, 2): 9.4}   # (列, 行) 行 0 が上


def crest_plan(ax, x0, y0, cs, bank0, t, k):
    zc = sum(PLAN_Z.values()) / len(PLAN_Z) + bank0
    for (i, j), z in PLAN_Z.items():
        rect(ax, x0 + i * cs, y0 + j * cs, cs, cs, LAND_F, 'none', zorder=1)
        dy = -cs * .30 if j == 0 else cs * .30
        dx = {0: -cs * .2, 1: 0, 2: cs * .2}[i]
        text(ax, x0 + (i + .5) * cs + dx, y0 + (j + .5) * cs + dy, f'{z:.1f}', 9.6, BED, ha='center', va='center')
    for i in range(3):
        rect(ax, x0 + i * cs, y0 + cs, cs, cs, CHAN_F, 'none', zorder=1)
    grid(ax, x0, y0, 3, 3, cs)
    c = np.array([x0 + 1.5 * cs, y0 + 1.5 * cs])
    text(ax, c[0], c[1], t['cr'][k], 8.6, CHAN_E, ha='center', va='center', weight='bold')
    text(ax, x0 + .5 * cs, y0 + 1.5 * cs, t['chan'], 8.6, CHAN_E, ha='center', va='center')
    text(ax, x0 + 2.5 * cs, y0 + 1.5 * cs, t['chan'], 8.6, CHAN_E, ha='center', va='center')
    for (i, j), z in PLAN_Z.items():
        wall = zc > max(ZB, z)
        if i == 1:      # 法線エッジ: 共有する辺
            ys = y0 + cs if j == 0 else y0 + 2 * cs
            if wall:
                ax.plot([x0 + cs, x0 + 2 * cs], [ys, ys], color=WALL, lw=4.4, solid_capstyle='butt', zorder=8)
            else:
                line(ax, [(x0 + cs, ys), (x0 + 2 * cs, ys)], MUTED, 1.4, ls=(0, (2, 3)), z=8)
        else:           # 斜めエッジ: 中心を結ぶ線
            q = np.array([x0 + (i + .5) * cs, y0 + (j + .5) * cs])
            if wall:
                wall_dashes(ax, c, q, lw=3.0)
            else:
                wall_dashes(ax, c, q, MUTED, 1.4, ls=(0, (2, 2)))
    return zc


def build_crest(lang):
    t = T1[lang]
    fig, ax = canvas(1500)
    text(ax, LEFT, 30, t['title'], 12.5, weight='bold')
    text(ax, LEFT, 84, t['pa'], 10.6, weight='bold')
    cw, hz, pw = 160, 250, 570
    ybot = 0
    for k in range(3):
        x0 = LEFT + 40 + k * pw
        text(ax, x0 - 10, 128, t['d'][k], 9.8, INK, weight='bold')
        ybot = max(ybot, crest_section(ax, x0, 170, cw, hz, k, t))
    y = ybot + 70
    text(ax, LEFT, y, t['pb'], 10.6, weight='bold')
    cs = 96
    yp = y + 86
    for k, b0 in enumerate((1.0, 0.0)):
        x0 = LEFT + 40 + k * 420
        text(ax, x0, yp - 40, t['b'][k], 9.8, INK, weight='bold')
        crest_plan(ax, x0, yp, cs, b0, t, k)
    text(ax, LEFT + 40, yp + 3 * cs + 14, t['scope'], 8.8, MUTED)
    # 凡例と説明(右)
    xn = LEFT + 40 + 2 * 420 + 10
    ky = yp - 36
    for key, lab in t['k']:
        if key == 'wall':
            ax.plot([xn, xn + 34], [ky + 12, ky + 12], color=WALL, lw=4.4, solid_capstyle='butt', zorder=8)
        else:
            line(ax, [(xn, ky + 12), (xn + 34, ky + 12)], MUTED, 1.4, ls=(0, (2, 3)))
        a = mparagraph(ax, xn + 48, ky, lab, RIGHT - xn - 48, 9.2)
        ky = a + 10
    y = bullets(ax, xn, ky + 14, t['notes'], RIGHT - xn, 9.2)
    y = max(y, yp + 3 * cs + 50)
    fit_height(fig, ax, footer(ax, y + 10, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 2 壁の長さの数え方
T5 = {'ja': {
    'title': '壁をまたぐ辺が受け持つ壁の長さ(f_wall_length)と、壁の長さあたりの越流量',
    'pa': '(a) 格子の軸に沿う壁(平面)', 'pb': '(b) 角だけでつながる幅 1 セルの川(平面)', 'pc': '(c) 壁の長さあたりの越流量 ÷ 式の値',
    'land': '陸', 'chan': '川',
    'ax': '軸の辺 0.414Δ', 'dg': '斜めの辺 2 本 2 × 0.293Δ',
    'sum1': '1 セル分: 0.414Δ + 2 × 0.293Δ = Δ', 'sum0': 'f_wall_length = 0(通過幅の全部): 3 × 0.414Δ = 1.243Δ',
    'cl': '閉じる辺(陸と陸を、川をまたいでつなぐ)', 'add': '閉じた角の分: 軸の辺 4 本に 0.146Δ ずつ',
    'wall': '壁', 'kax': '軸の辺', 'kdg': '斜めの辺',
    'gx': '壁と格子の軸の角度 θ(度)', 'gy': '比',
    'l1': 'f_wall_length = 1(既定)', 'l0': '0、幅の広い川', 'l8': '0、角でつながる\n幅 1 セルの川',
    'ref': '越流の式の値',
    'foot': '(a)(b) は模式図。(c) の線は辺を数えた理論値、点は検証ケース test/wallflow の計算(○ 幅の広い川、◇ 角でつながる幅 1 セルの川)。'},
 'en': {
    'title': 'Length of the wall carried by each edge (f_wall_length), and the overflow per length of the wall',
    'pa': '(a) A wall along a grid axis (plan)', 'pb': '(b) One-cell river joined at corners (plan)',
    'pc': '(c) Overflow per length of the wall ÷ weir formula',
    'land': 'land', 'chan': 'river',
    'ax': 'axis edge 0.414Δ', 'dg': '2 diagonal edges 2 × 0.293Δ',
    'sum1': 'per cell: 0.414Δ + 2 × 0.293Δ = Δ', 'sum0': 'f_wall_length = 0 (full widths): 3 × 0.414Δ = 1.243Δ',
    'cl': 'closed edge (joins land to land across the river)', 'add': 'share of the closed corner: 0.146Δ to each of 4 axis edges',
    'wall': 'wall', 'kax': 'axis edge', 'kdg': 'diagonal edge',
    'gx': 'angle θ between the wall and a grid axis (degrees)', 'gy': 'ratio',
    'l1': 'f_wall_length = 1 (default)', 'l0': '0, wide river', 'l8': '0, one-cell river\njoined at corners',
    'ref': 'value of the weir formula',
    'foot': '(a) and (b) are schematic. (c) Lines: theory from counting the edges; points: computations of the verification '
            'case test/wallflow (○ wide river, ◇ one-cell river joined at corners).'}}

R_DG = 2 - 2 ** .5                      # p_diagratio の既定
AX_L, DG_L = 1 - R_DG, R_DG / 2         # 軸の辺・斜めの辺が受け持つ壁の長さ / Δ
# test/wallflow の Check_wallflow.py の over_wl1・over_wl0(0・18.4・26.6・45°)。順に 幅の広い川、角でつながる 1 セルの川
WF_T = (0.0, 18.4349, 26.5651, 45.0)
WF_1 = ((0.999, 1.078, 1.078, 0.999), (0.997, 1.076, 1.076, 0.996))
WF_0 = ((1.240, 1.307, 1.294, 1.170), (1.238, 1.175, 1.107, 0.875))


def bracket(ax, x1, x2, y, color, dy=8):
    """壁に沿う長さの括弧(下向き)。"""
    line(ax, [(x1, y), (x1, y + dy), (x2, y + dy), (x2, y)], color, 1.4, z=9)


def wall_axis_plan(ax, x0, y0, cs, t):
    """(a) 上の行が陸、下の行が川。壁は 2 行の境。"""
    n = 4
    for i in range(n):
        rect(ax, x0 + i * cs, y0, cs, cs, LAND_F, 'none', zorder=1)
        rect(ax, x0 + i * cs, y0 + cs, cs, cs, CHAN_F, 'none', zorder=1)
    grid(ax, x0, y0, n, 2, cs)
    yl = y0 + cs
    ax.plot([x0, x0 + n * cs], [yl, yl], color=WALL, lw=5.0, solid_capstyle='butt', zorder=7)
    for i in range(n):                                  # 軸の辺
        x = x0 + (i + .5) * cs
        arrow(ax, [(x, yl + .30 * cs), (x, yl - .30 * cs)], CHAN_E, 1.7, size=10, z=9)
    for i in range(1, n):                               # 角を通る斜めの辺 2 本
        x = x0 + i * cs
        for d in (-1, 1):
            arrow(ax, [(x - d * .30 * cs, yl + .30 * cs), (x + d * .30 * cs, yl - .30 * cs)], GREEN, 1.4, size=8, z=9)
    text(ax, x0 - 10, y0 + .5 * cs, t['land'], 9.0, BED, ha='right', va='center')
    text(ax, x0 - 10, y0 + 1.5 * cs, t['chan'], 9.0, CHAN_E, ha='right', va='center')
    # 受け持つ長さ: 軸の辺は辺の中央 0.414Δ、斜めの辺 2 本は角の両側 0.293Δ ずつ
    yb = y0 + 2 * cs + 10
    x = x0 + .5 * cs
    bracket(ax, x - AX_L / 2 * cs, x + AX_L / 2 * cs, yb, CHAN_E)
    for a in (x - AX_L / 2 * cs, x + AX_L / 2 * cs):
        line(ax, [(a, yl), (a, yb)], CHAN_E, .8, ls=(0, (2, 2)), z=5)
    text(ax, x, yb + 13, t['ax'], 9.0, CHAN_E, ha='center')
    x = x0 + 3 * cs
    bracket(ax, x - DG_L * cs, x + DG_L * cs, yb, GREEN)
    for a in (x - DG_L * cs, x + DG_L * cs):
        line(ax, [(a, yl), (a, yb)], GREEN, .8, ls=(0, (2, 2)), z=5)
    text(ax, x, yb + 13, t['dg'], 9.0, GREEN, ha='center')
    return yb + 44


def wall_corner_plan(ax, x0, y0, cs, t):
    """(b) 対角に並ぶ河道セル。川と陸の境が壁。真ん中の角で、閉じる辺と、配る先の軸の辺 4 本を示す。"""
    n = 4
    for j in range(n):
        for i in range(n):
            rect(ax, x0 + i * cs, y0 + j * cs, cs, cs, CHAN_F if i == j else LAND_F, 'none', zorder=1)
    grid(ax, x0, y0, n, n, cs)
    for i in range(n):                                  # 河道セルの、陸との境
        X, Y = x0 + i * cs, y0 + i * cs
        for p, q, on in (((X, Y), (X + cs, Y), i > 0), ((X, Y), (X, Y + cs), i > 0),
                         ((X, Y + cs), (X + cs, Y + cs), i < n - 1), ((X + cs, Y), (X + cs, Y + cs), i < n - 1)):
            if on:
                ax.plot([p[0], q[0]], [p[1], q[1]], color=WALL, lw=5.0, solid_capstyle='butt', zorder=7)
    c = (x0 + 2 * cs, y0 + 2 * cs)                      # 真ん中の角
    line(ax, [(c[0] - .5 * cs, c[1] + .5 * cs), (c[0] + .5 * cs, c[1] - .5 * cs)], MUTED, 1.6, ls=(0, (4, 3)), z=9)
    for d in (-1, 1):
        line(ax, [(c[0] - 9, c[1] - d * 9), (c[0] + 9, c[1] + d * 9)], INK, 2.4, z=12)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):   # 角から軸の辺 4 本へ
        arrow(ax, [(c[0] + dx * 15, c[1] + dy * 15), (c[0] + dx * .74 * cs, c[1] + dy * .74 * cs)], GREEN, 2.6, size=13, z=11)
    text(ax, x0 + .5 * cs, y0 + 3.5 * cs, t['land'], 9.0, BED, ha='center', va='center')
    text(ax, x0 + 3.5 * cs, y0 + .5 * cs, t['land'], 9.0, BED, ha='center', va='center')
    text(ax, x0 + .5 * cs, y0 + .5 * cs, t['chan'], 9.0, CHAN_E, ha='center', va='center')
    text(ax, x0 + 3.5 * cs, y0 + 3.5 * cs, t['chan'], 9.0, CHAN_E, ha='center', va='center')
    return y0 + n * cs


def build_wall_length(lang):
    t = T5[lang]
    fig, ax = canvas(1000)
    text(ax, LEFT, 30, t['title'], 12.5, weight='bold')
    yp = 84
    # (a)
    xa, cs = LEFT + 44, 116
    text(ax, LEFT, yp, t['pa'], 10.6, weight='bold')
    y = wall_axis_plan(ax, xa, yp + 50, cs, t)
    y = mparagraph(ax, LEFT, y + 14, t['sum1'], 530, 9.8, INK) + 6
    ya = mparagraph(ax, LEFT, y, t['sum0'], 530, 9.2, MUTED)
    # (b)
    xb, cb = 670, 84
    text(ax, xb - 20, yp, t['pb'], 10.6, weight='bold')
    y = wall_corner_plan(ax, xb, yp + 50, cb, t) + 18
    for col, ls, s in ((MUTED, (0, (4, 3)), t['cl']), (GREEN, '-', t['add'])):
        if ls == '-':
            arrow(ax, [(xb, y + 13), (xb + 34, y + 13)], col, 2.6, size=13)
        else:
            line(ax, [(xb, y + 13), (xb + 34, y + 13)], col, 1.6, ls=ls)
            for d in (-1, 1):
                line(ax, [(xb + 10, y + 13 - d * 7), (xb + 24, y + 13 + d * 7)], INK, 2.0, z=12)
        y = mparagraph(ax, xb + 46, y, s, 390, 9.2, INK) + 6
    yb = y
    # (c)
    xc = 1190
    text(ax, xc - 60, yp, t['pc'], 10.6, weight='bold')
    g = plot_axes(fig, xc, yp + 50, RIGHT - xc, 400)
    th = np.linspace(0, 45, 91)
    r = np.radians(th)
    g.axhline(1.0, color=INK, lw=1.0, zorder=1)
    g.plot(th, AX_L * (3 * np.cos(r) + np.sin(r)), color=WALL, lw=2.0, zorder=3)
    g.plot(th, 3 * AX_L * np.cos(r), color=WALL, lw=2.0, ls=(0, (5, 3)), zorder=3)
    g.plot(th, np.cos(r) + AX_L * np.sin(r), color=BLUE, lw=2.0, zorder=3)
    for v, col in ((WF_0, WALL), (WF_1, BLUE)):
        g.plot(WF_T, v[1], 'D', ms=8.5, mfc='white', mec=col, mew=1.4, zorder=4, ls='none')
        g.plot(WF_T, v[0], 'o', ms=5.5, color=col, zorder=5, ls='none')
    g.set(xlim=(-1.5, 46.5), ylim=(.8, 1.4), xticks=[0, 15, 30, 45], yticks=[.8, .9, 1.0, 1.1, 1.2, 1.3, 1.4])
    g.set_xlabel(t['gx'], fontsize=9.6)
    g.set_ylabel(t['gy'], fontsize=9.6)
    style_axes(g)
    g.text(35, 1.285, t['l0'], fontsize=9.4, color=WALL, weight='bold', ha='center', va='bottom')
    g.text(28.5, .945, t['l8'], fontsize=9.4, color=WALL, weight='bold', ha='center', va='top')
    g.text(22.5, 1.012, t['l1'], fontsize=9.4, color=BLUE, weight='bold', ha='center', va='bottom')
    g.text(.6, .993, t['ref'], fontsize=9.0, color=INK, ha='left', va='top')
    fit_height(fig, ax, footer(ax, max(ya, yb, yp + 50 + 400 + 66) + 10, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 3 河道幅のセル
T2 = {'ja': {
    'title': r'河道幅のセル: 平面積率 $f_w$ と、通水のキャップ $q$',
    'pa': r'(a) セルの中の河道の長さ $L_{\mathrm{ch}}$ と平面積率 $f_w$(平面。幅 $W = 0.25\Delta$ の例)',
    'ex': ['まっすぐな河道', '上流端・下流端のセル', '45° の河道'],
    'half': ['Δ/2', 'Δ/2', '0.71Δ'],
    'lch': [r'$L_{\mathrm{ch}} = \Delta/2 + \Delta/2 = \Delta$', r'$L_{\mathrm{ch}} = \Delta/2$',
            r'$L_{\mathrm{ch}} = 2 \times 0.71\Delta = 1.41\Delta$'],
    'fw': [r'$f_w = 0.25$', r'$f_w = 0.125$', r'$f_w = 0.35$'],
    'k': [('cell', '河道のセル(rw > 0)'),
          ('strip', r'幅 $W$ の河道(中央のセルの中の面積 $W\,L_{\mathrm{ch}} = f_w\,\Delta^2$)'),
          ('lch', r'$L_{\mathrm{ch}}$: 隣の河道のセルへの距離の半分の和')],
    'notes': [r'$f_w = \min(W\,L_{\mathrm{ch}} / \Delta^2,\ 1)$ を貯留に使います(セルの水量 = $f_w\,\Delta^2 h$)。',
              r'上流端・下流端のセルは $L_{\mathrm{ch}} = \Delta/2$ なので、$f_w$ が 1(解像と同じ)になるのは '
              r'$W \geq 2\Delta$ のときです。',
              r'隣に河道のセルがない孤立したセルは $L_{\mathrm{ch}} = \Delta$ です。1 セルの中の蛇行は表しません'
              '(河道長が短く、流量・流速が過大になります)。'],
    'pb': r'(b) 通水のキャップ $q$(エッジの流量に掛ける係数。$W_e$ は両側のセルの正の幅の小さい方)',
    'rows': [('axis', '河道 — 河道(軸の辺)', r'$q = \min(W_e / \Delta,\ 1)$',
              r'面長は辺の長さ(x 法線の辺は $\Delta y$、y 法線の辺は $\Delta x$)'),
             ('diag', '河道 — 河道(斜め)', r'$q = \min(W_e / 0.707\Delta,\ 1)$',
              r'面長は $\Delta x\,\Delta y / \Delta r$(正方形のセルで $0.707\Delta$)'),
             ('sea', '河道 — 海のセル(河口)', '上の 2 つと同じ', '同じ幅の河道が海へ続くとみなします'),
             ('land', '河道 — 堤内地', r'$q = 1$(キャップなし)', '堤防の壁と地盤の段差が流れを決めます'),
             ('out', '開いた辺境界(流出)', r'$q_b = \min(W / W_n,\ 1)$',
              r'$W_n$ は開いた面の長さを河道の流向へ射影した和(軸の向きに出る河道で $\Delta$、斜めで '
              r'$0.707\Delta$)。流出の合計は $W\,u\,h$ になります'),
             ('in', '区間流入の面', r'$q = 1$', '規定の流量どおりに入ります')],
    'foot': '模式図。'},
 'en': {
    'title': r'Channel-width cells: the plan-area fraction $f_w$ and the conveyance cap $q$',
    'pa': r'(a) Channel length in the cell $L_{\mathrm{ch}}$ and the plan-area fraction $f_w$ (plan; width '
          r'$W = 0.25\Delta$)',
    'ex': ['straight channel', 'upstream or downstream end cell', '45° channel'],
    'half': ['Δ/2', 'Δ/2', '0.71Δ'],
    'lch': [r'$L_{\mathrm{ch}} = \Delta/2 + \Delta/2 = \Delta$', r'$L_{\mathrm{ch}} = \Delta/2$',
            r'$L_{\mathrm{ch}} = 2 \times 0.71\Delta = 1.41\Delta$'],
    'fw': [r'$f_w = 0.25$', r'$f_w = 0.125$', r'$f_w = 0.35$'],
    'k': [('cell', 'channel cell (rw > 0)'),
          ('strip', r'channel of width $W$ (area inside the middle cell $W\,L_{\mathrm{ch}} = f_w\,\Delta^2$)'),
          ('lch', r'$L_{\mathrm{ch}}$: sum of half distances to neighbouring channel cells')],
    'notes': [r'$f_w = \min(W\,L_{\mathrm{ch}} / \Delta^2,\ 1)$ is used for storage (water volume of the cell = '
              r'$f_w\,\Delta^2 h$).',
              r'An end cell has $L_{\mathrm{ch}} = \Delta/2$, so $f_w$ reaches 1 (as in a resolved channel) only for '
              r'$W \geq 2\Delta$.',
              r'An isolated cell with no neighbouring channel cell takes $L_{\mathrm{ch}} = \Delta$. Meandering inside '
              'a cell is not represented (the channel length is too short, and discharge and velocity are '
              'overestimated).'],
    'pb': r'(b) Conveyance cap $q$ (factor on the edge discharge; $W_e$ is the smaller positive width of the two '
          'cells)',
    'rows': [('axis', 'channel — channel (axis side)', r'$q = \min(W_e / \Delta,\ 1)$',
              r'the face length is the side length ($\Delta y$ for an x-normal side, $\Delta x$ for a y-normal side)'),
             ('diag', 'channel — channel (diagonal)', r'$q = \min(W_e / 0.707\Delta,\ 1)$',
              r'the face length is $\Delta x\,\Delta y / \Delta r$ ($0.707\Delta$ for square cells)'),
             ('sea', 'channel — sea cell (river mouth)', 'same as the two above',
              'treated as a channel of the same width continuing into the sea'),
             ('land', 'channel — landside', r'$q = 1$ (no cap)', 'the levee wall and the ground step govern the flow'),
             ('out', 'open side boundary (outflow)', r'$q_b = \min(W / W_n,\ 1)$',
              r'$W_n$ is the sum of the open face lengths projected on the channel direction ($\Delta$ for a channel '
              r'leaving along an axis, $0.707\Delta$ for a diagonal one); the total outflow is $W\,u\,h$'),
             ('in', 'inflow face of a section inflow', r'$q = 1$', 'water enters at the prescribed discharge')],
    'foot': 'Schematic.'}}

WSTRIP = '#8db7ea'
EXW = [  # (河道のセル, 河道の中心線(セル単位。y は下向き), 中央のセルの L_ch の線分の端)
    ([(0, 1), (1, 1), (2, 1)], [(0, 1.5), (3, 1.5)], [(1, 1.5), (2, 1.5)]),
    ([(0, 1), (1, 1)], [(0, 1.5), (1.5, 1.5)], [(1, 1.5), (1.5, 1.5)]),
    ([(0, 2), (1, 1), (2, 0)], [(0, 3), (3, 0)], [(1, 2), (2, 1)]),
]


def strip(ax, a, b, w, color=WSTRIP, z=3):
    """a から b への中心線に沿う幅 w の帯。"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    n = np.array([-d[1], d[0]]) / np.hypot(*d) * w / 2
    ax.add_patch(Polygon([a + n, b + n, b - n, a - n], closed=True, fc=color, ec='none', zorder=z))


def width_plan(ax, x0, y0, cs, k, t):
    cells, cl, seg = EXW[k]
    for i in range(3):
        for j in range(3):
            rect(ax, x0 + i * cs, y0 + j * cs, cs, cs, CHAN_F if (i, j) in cells else LAND_F, 'none', zorder=1)
    grid(ax, x0, y0, 3, 3, cs)
    P = lambda u, v: np.array([x0 + u * cs, y0 + v * cs], float)
    strip(ax, P(*cl[0]), P(*cl[1]), .25 * cs)
    c = P(1.5, 1.5)
    a, b = P(*seg[0]), P(*seg[1])
    line(ax, [a, b], BLUE, 3.0, z=6)
    d = (b - a) / np.hypot(*(b - a))
    nrm = np.array([d[1], -d[0]])        # 上向き側の法線(y は下向き)
    for p in (a, b):
        line(ax, [p - 7 * nrm, p + 7 * nrm], BLUE, 1.6, z=6)
    ax.plot(*c, 'o', ms=5, color=INK, zorder=7)
    halves = [(a, c), (c, b)] if k != 1 else [(a, c)]
    for p, q in halves:
        m = (p + q) / 2 + (30 if k == 2 else 17) * nrm
        text(ax, m[0], m[1], t['half'][k], 9.2, BLUE, ha='center', va='center')


def edge_icon(ax, x, y, kind, s=36):
    """(b) の表の図柄。x, y: 左上。図柄の下端の y を返す。"""
    if kind == 'diag':
        for (i, j), f in {(0, 1): CHAN_F, (1, 0): CHAN_F, (0, 0): LAND_F, (1, 1): LAND_F}.items():
            rect(ax, x + i * s, y + j * s, s, s, f, 'none', zorder=1)
        grid(ax, x, y, 2, 2, s)
        strip(ax, (x, y + 2 * s), (x + 2 * s, y), .25 * s)
        c = np.array([x + s, y + s])
        e = np.array([1, 1]) / np.sqrt(2) * .707 * s / 2
        line(ax, [c - e, c + e], INK, 3.0, z=7)
        return y + 2 * s
    y1 = y + s / 2
    rect(ax, x, y1, s, s, CHAN_F, 'none', zorder=1)
    if kind in ('axis', 'sea', 'land'):
        rect(ax, x + s, y1, s, s, {'axis': CHAN_F, 'sea': SEA_F, 'land': LAND_F}[kind], 'none', zorder=1)
        grid(ax, x, y1, 2, 1, s)
        strip(ax, (x, y1 + s / 2), (x + (2 * s if kind == 'axis' else s), y1 + s / 2), .25 * s)
        if kind == 'land':
            line(ax, [(x + s, y1), (x + s, y1 + s)], MUTED, 1.4, ls=(0, (2, 2)), z=7)
        else:
            line(ax, [(x + s, y1), (x + s, y1 + s)], INK, 3.0, z=7)
    else:
        grid(ax, x, y1, 1, 1, s)
        strip(ax, (x, y1 + s / 2), (x + s, y1 + s / 2), .25 * s)
        for k in range(6):
            yy = y1 - 6 + k * (s + 12) / 5
            line(ax, [(x + s + 2, yy + 8), (x + s + 12, yy - 2)], HATCH_E, .9, z=2)
        line(ax, [(x + s, y1 - 8), (x + s, y1 + s + 8)], INK, 2.4, z=7)
        cy = y1 + s / 2
        if kind == 'out':
            arrow(ax, [(x + s / 2, cy), (x + s + 26, cy)], BLUE, 1.6, size=9)
        else:
            arrow(ax, [(x + s + 26, cy), (x + s / 2, cy)], BLUE, 1.6, size=9)
    return y1 + s


def build_width(lang):
    t = T2[lang]
    fig, ax = canvas(1500)
    text(ax, LEFT, 30, t['title'], 12.5, weight='bold')
    text(ax, LEFT, 84, t['pa'], 10.6, weight='bold')
    cs, yp = 96, 176
    for k in range(3):
        x0 = LEFT + 40 + k * (3 * cs + 100)
        text(ax, x0, yp - 40, t['ex'][k], 9.8, INK, weight='bold')
        width_plan(ax, x0, yp, cs, k, t)
        text(ax, x0, yp + 3 * cs + 14, t['lch'][k], 9.4, INK)
        text(ax, x0, yp + 3 * cs + 42, t['fw'][k], 9.8, INK)
    xn = LEFT + 40 + 3 * (3 * cs + 100) - 30
    ky = yp - 40
    for key, lab in t['k']:
        if key == 'cell':
            rect(ax, xn, ky + 2, 34, 22, CHAN_F, RULE, .8)
        elif key == 'strip':
            rect(ax, xn, ky + 7, 34, 11, WSTRIP, 'none')
        else:
            line(ax, [(xn, ky + 12), (xn + 34, ky + 12)], BLUE, 3.0)
        ky = mparagraph(ax, xn + 48, ky, lab, RIGHT - xn - 48, 9.2) + 10
    y = bullets(ax, xn, ky + 12, t['notes'], RIGHT - xn, 9.2)
    y = max(y, yp + 3 * cs + 70) + 40
    text(ax, LEFT, y, t['pb'], 10.6, weight='bold')
    y += 50
    xk, xq, xd = LEFT + 170, LEFT + 560, LEFT + 900
    for kind, kname, q, note in t['rows']:
        yb = edge_icon(ax, LEFT + 40, y, kind)
        yt = y + 26
        text(ax, xk, yt, kname, 9.6, INK, weight='bold')
        text(ax, xq, yt, q, 9.6, INK)
        yn = mparagraph(ax, xd, yt, note, RIGHT - xd, 9.2, MUTED)
        y = max(yb, yn) + 22
        line(ax, [(LEFT + 40, y - 11), (RIGHT, y - 11)], RULE, .6)
    fit_height(fig, ax, footer(ax, y + 6, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 4 断面形 σ
T3 = {'ja': {
    'title': r'断面形: 湿潤幅率 $\sigma(h) = (h/D)^m$ と矩形換算水深 $v_h$',
    'pa': r'(a) 断面(横断面。水深 $h = 0.5D$ の水。$W$ はセルの河道幅)',
    'm': [r'$m = 0$(矩形)', r'$m = 0.5$(放物線的)', r'$m = 1$(三角形的)'],
    'vh': [r'$v_h = 0.50D$', r'$v_h = 0.24D$', r'$v_h = 0.13D$'],
    'D': r'$D$', 'W': r'$W$', 'h': r'$h$', 'rect': r'$h \geq D$ は矩形',
    'notes': [r'$\sigma(h)$ は水深 $h$ での水面幅の割合です。流束は流速 × 断面積($W\,v_h$)、水位は $v_h$ から $h$ への'
              '逆変換で求めます。',
              r'$h \geq D$ では $\sigma = 1$ の矩形で、$v_h = h - mD/(m + 1)$ です。$D$ は天端 − 河床(堤防があるとき)'
              'か depth_rw です。',
              r'同じ $v_h$(体積)でも $m$ が大きいほど水深が深くなります: $h < D$ で $h / v_h = (m + 1)(D/h)^m$'
              r'($h = 0.5D$、$m = 1$ で 4 倍)。',
              r'$\sigma$ には下限 0.01 があります(水深がごく浅いとき)。'],
    'pb': r'(b) 湿潤幅率 $\sigma(h)$', 'pc': r'(c) 矩形換算水深 $v_h$(断面積 ÷ $W$)',
    'bx': r'水深 $h / D$', 'sy': r'$\sigma$', 'vy': r'$v_h / D$', 'hd': r'$h = D$', 'ha': '(a) の水深',
    'all': r'$h \geq D$ ではどの $m$ でも $\sigma = 1$',
    'foot': '(a) は模式図。(b)(c) は §3 の式そのもの。'},
 'en': {
    'title': r'Cross-section shape: wetted-width fraction $\sigma(h) = (h/D)^m$ and rectangular-equivalent depth $v_h$',
    'pa': r'(a) Sections (cross-section; water at depth $h = 0.5D$; $W$ is the channel width of the cell)',
    'm': [r'$m = 0$ (rectangle)', r'$m = 0.5$ (parabola-like)', r'$m = 1$ (triangle-like)'],
    'vh': [r'$v_h = 0.50D$', r'$v_h = 0.24D$', r'$v_h = 0.13D$'],
    'D': r'$D$', 'W': r'$W$', 'h': r'$h$', 'rect': r'$h \geq D$: rectangle',
    'notes': [r'$\sigma(h)$ is the fraction of the water-surface width at depth $h$. The flux is velocity × '
              r'cross-section area ($W\,v_h$), and the water level comes from inverting $v_h(h)$.',
              r'For $h \geq D$ the section is rectangular ($\sigma = 1$) and $v_h = h - mD/(m + 1)$. $D$ is the crest '
              'minus the bed (with a levee) or depth_rw.',
              r'For the same $v_h$ (volume), a larger $m$ gives a deeper water: $h / v_h = (m + 1)(D/h)^m$ for '
              r'$h < D$ (4 times at $h = 0.5D$, $m = 1$).',
              r'$\sigma$ has a floor of 0.01 (for very shallow water).'],
    'pb': r'(b) Wetted-width fraction $\sigma(h)$', 'pc': r'(c) Rectangular-equivalent depth $v_h$ (area ÷ $W$)',
    'bx': r'depth $h / D$', 'sy': r'$\sigma$', 'vy': r'$v_h / D$', 'hd': r'$h = D$', 'ha': 'depth in (a)',
    'all': r'$\sigma = 1$ for every $m$ when $h \geq D$',
    'foot': '(a) is schematic. (b) and (c) plot the formulas of §3.'}}

M3 = (0.0, 0.5, 1.0)
MCOL = ('#8a8a8a', BLUE, ORANGE)


def sigma(hd, m):
    return np.where(hd >= 1, 1.0, np.maximum(np.power(np.maximum(hd, 0), m), .01))


def vhd(hd, m):
    return np.where(hd >= 1, hd - m / (m + 1), np.power(np.maximum(hd, 0), m + 1) / (m + 1))


def section_panel(ax, x0, y0, k, t, W=170, Dp=150, top=46):
    """断面 1 つ。x0, y0: 左上(W の寸法線の上)。下端の y を返す。"""
    m = M3[k]
    xc = x0 + 60 + W / 2
    ytop = y0 + 30
    ybed = ytop + top + Dp
    zs = np.linspace(0, 1, 61)
    hw = W / 2 * (np.ones_like(zs) if m == 0 else zs ** m)
    left = [(xc - w, ybed - z * Dp) for z, w in zip(zs, hw)]
    right = [(xc + w, ybed - z * Dp) for z, w in zip(zs, hw)]
    prof_l = [(xc - W / 2, ytop)] + left[::-1]
    prof_r = right + [(xc + W / 2, ytop)]
    if m == 0:
        prof_l = [(xc - W / 2, ytop), (xc - W / 2, ybed)]
        prof_r = [(xc + W / 2, ybed), (xc + W / 2, ytop)]
    xl, xr = xc - W / 2 - 46, xc + W / 2 + 46
    soil = [(xl, ytop)] + prof_l + prof_r + [(xr, ytop), (xr, ybed + 26), (xl, ybed + 26)]
    ax.add_patch(Polygon(soil, closed=True, fc=SOIL, ec='none', zorder=1))
    line(ax, [(xl, ytop)] + prof_l + prof_r + [(xr, ytop)], BED, 1.3, z=3)
    # 水(h = 0.5D)
    zw = .5
    sel = zs <= zw + 1e-9
    wl = [(xc - w, ybed - z * Dp) for z, w in zip(zs[sel], hw[sel])]
    wr = [(xc + w, ybed - z * Dp) for z, w in zip(zs[sel], hw[sel])]
    hwz = W / 2 * (1 if m == 0 else zw ** m)
    if m == 0:
        wpoly = [(xc - W / 2, ybed), (xc + W / 2, ybed), (xc + W / 2, ybed - zw * Dp), (xc - W / 2, ybed - zw * Dp)]
    else:
        wpoly = wl[::-1] + wr
    ax.add_patch(Polygon(wpoly, closed=True, fc=WATER, ec='none', zorder=2))
    line(ax, [(xc - hwz, ybed - zw * Dp), (xc + hwz, ybed - zw * Dp)], BLUE, 1.2, z=4)
    # D の高さ(破線)と寸法
    yD = ybed - Dp
    line(ax, [(xc - W / 2 - 30, yD), (xc + W / 2 + 30, yD)], MUTED, .9, ls=(0, (3, 2)), z=4)
    xdim = xc - W / 2 - 22
    ax.add_patch(FancyArrowPatch((xdim, ybed), (xdim, yD), arrowstyle='<->', mutation_scale=9, color=INK, lw=1,
                                 shrinkA=0, shrinkB=0, zorder=6))
    text(ax, xdim - 8, (ybed + yD) / 2, t['D'], 9.6, INK, ha='right', va='center')
    xh = xc + W / 2 + 22
    ax.add_patch(FancyArrowPatch((xh, ybed), (xh, ybed - zw * Dp), arrowstyle='<->', mutation_scale=9, color=BLUE,
                                 lw=1, shrinkA=0, shrinkB=0, zorder=6))
    text(ax, xh + 8, ybed - zw * Dp / 2, t['h'], 9.6, BLUE, va='center')
    ax.add_patch(FancyArrowPatch((xc - W / 2, y0 + 12), (xc + W / 2, y0 + 12), arrowstyle='<->', mutation_scale=9,
                                 color=INK, lw=1, shrinkA=0, shrinkB=0, zorder=6))
    text(ax, xc, y0 + 6, t['W'], 9.6, INK, ha='center', va='bottom')
    text(ax, xc, ytop + top / 2, t['rect'], 8.6, MUTED, ha='center', va='center')
    text(ax, xc, ybed + 40, t['vh'][k], 9.4, INK, ha='center', weight='bold')
    return ybed + 66


def slabel(g, x, y, s, color, dx=.08):
    """系列のラベル: 色の短い線 + 文字(文字は本文の色)。"""
    g.plot([x, x + dx], [y, y], color=color, lw=2.4, solid_capstyle='butt', clip_on=False, zorder=5)
    g.text(x + dx * 1.35, y, s, fontsize=9.2, color=INK, ha='left', va='center', clip_on=False)


def build_section(lang):
    t = T3[lang]
    fig, ax = canvas(1400)
    text(ax, LEFT, 30, t['title'], 12.5, weight='bold')
    text(ax, LEFT, 84, t['pa'], 10.6, weight='bold')
    pw = 330
    ybot = 0
    for k in range(3):
        x0 = LEFT + 10 + k * pw
        xs = x0 + 60
        line(ax, [(xs, 134), (xs + 30, 134)], MCOL[k], 2.4)
        text(ax, xs + 40, 124, t['m'][k], 9.8, INK, weight='bold')
        ybot = max(ybot, section_panel(ax, x0, 180, k, t))
    xn = LEFT + 10 + 3 * pw + 40
    bullets(ax, xn, 140, t['notes'], RIGHT - xn, 9.2)
    yg = ybot + 30
    text(ax, LEFT, yg, t['pb'], 10.6, weight='bold')
    text(ax, LEFT + 860, yg, t['pc'], 10.6, weight='bold')
    hd = np.linspace(0, 1.5, 601)
    g1 = plot_axes(fig, LEFT + 80, yg + 50, 640, 320)
    g2 = plot_axes(fig, LEFT + 940, yg + 50, 640, 320)
    for g in (g1, g2):
        g.axvline(1.0, color=MUTED, lw=1.0, ls=(0, (2, 2)), zorder=1)
        g.axvline(.5, color=RULE, lw=1.0, ls=(0, (2, 2)), zorder=1)
        style_axes(g)
        g.set_xlim(0, 1.5)
        g.set_xlabel(t['bx'], fontsize=9.6)
    for m, col in reversed(list(zip(M3, MCOL))):
        g1.plot(hd, sigma(hd, m) if m > 0 else np.ones_like(hd), color=col, lw=2.0, zorder=3)
    for m, col in zip(M3, MCOL):
        g2.plot(hd, vhd(hd, m), color=col, lw=2.0, zorder=3)
        g2.plot([.5], [float(vhd(np.array(.5), m))], 'o', color=col, ms=7, zorder=4)
    g1.set_ylim(0, 1.15)
    g2.set_ylim(0, 1.6)
    g1.set_ylabel(t['sy'], fontsize=9.6)
    g2.set_ylabel(t['vy'], fontsize=9.6)
    g1.text(1.02, 1.12, t['hd'], fontsize=8.8, color=MUTED, ha='left', va='top')
    g2.text(1.02, 1.57, t['hd'], fontsize=8.8, color=MUTED, ha='left', va='top')
    g2.text(.52, 1.57, t['ha'], fontsize=8.8, color=MUTED, ha='left', va='top')
    slabel(g1, .06, 1.06, r'$m = 0$', MCOL[0])
    slabel(g1, .10, .70, r'$m = 0.5$', MCOL[1])
    slabel(g1, .62, .40, r'$m = 1$', MCOL[2])
    g1.text(1.04, .96, t['all'], fontsize=8.8, color=INK, ha='left', va='top')
    for m, col in zip(M3, MCOL):
        slabel(g2, 1.54, float(vhd(np.array(1.5), m)), rf'$m = {m:g}$', col)
    fit_height(fig, ax, footer(ax, yg + 50 + 320 + 70, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 5 破堤の斜めエッジの連動
T4 = {'ja': {
    'title': '破堤の斜めエッジの連動(f_br_diag)と、破堤口の流量',
    'pa': '(a) 開く範囲(平面。破堤幅 3 セル。太線は堤防の線)',
    'p0': 'f_br_diag = 0(法線エッジだけ)', 'p1': 'f_br_diag = 1(既定)',
    'land': '堤内地', 'chan': '河道', 'site': '破堤サイト',
    'open0': '開く長さ 3 × 0.414Δ = 1.24Δ', 'open1': '開く長さ 3Δ',
    'share': '1 セルの辺の分け方: 斜め 0.293Δ | 法線 0.414Δ | 斜め 0.293Δ(角の両側に半分ずつまたがる斜めエッジ 2 本)',
    'k': [('open', '開いた部分(実効天端まで下がる)'), ('wall', '壁のまま'), ('diag', '下がる斜めエッジ'), ('half', '半分だけ下がる斜めエッジ')],
    'pb': '(b) 破堤口の流量 ÷ 解像した堤防の流量',
    'bx': '破堤幅(セル)', 'by': '流量の比',
    'l0': 'f_br_diag = 0', 'l1': 'f_br_diag = 1(既定)',
    'ref': '解像した堤防の流量(= 1)', 'ref414': '法線エッジの割合 0.414',
    'notes': ['ENC 格子は、辺の中央 0.414Δ を法線エッジに、角を挟む辺の端 0.293Δ ずつを斜めエッジに配ります(既定 '
              'p_diagratio = 0.586。通過幅の調整 §2)。f_br_diag = 0 では破堤サイトの法線エッジだけが下がり、斜めエッジは壁のまま'
              '残ります。',
              'f_br_diag = 1 では、サイトの辺の端を受け持つ斜めエッジも、同じ実効天端まで下がります。破堤口の両端の斜めエッジは、'
              '残る堤防にもまたがるので、サイトの側の半分だけが下がります。開く長さは破堤幅と同じです。',
              '流量は examples/levee_breach の補足(格子幅 10 m、越流水深 1.5〜1.7 m、100 分の流量)の計測値です。'],
    'foot': '(a) は模式図。(b) は計測値(解説 §4 の表)。'},
 'en': {
    'title': 'Diagonal coupling of breaches (f_br_diag) and the breach discharge',
    'pa': '(a) What opens (plan; breach 3 cells wide; the thick line is the levee line)',
    'p0': 'f_br_diag = 0 (normal edges only)', 'p1': 'f_br_diag = 1 (default)',
    'land': 'landside', 'chan': 'channel', 'site': 'breach sites',
    'open0': 'opened length 3 × 0.414Δ = 1.24Δ', 'open1': 'opened length 3Δ',
    'share': 'shares of one cell side: diagonal 0.293Δ | normal 0.414Δ | diagonal 0.293Δ (two diagonal edges, each half on either side of the corner)',
    'k': [('open', 'opened part (lowered to the effective crest)'), ('wall', 'still a wall'),
          ('diag', 'lowered diagonal edge'), ('half', 'diagonal edge lowered over half its length')],
    'pb': '(b) Breach discharge ÷ discharge of the resolved levee',
    'bx': 'breach width (cells)', 'by': 'discharge ratio',
    'l0': 'f_br_diag = 0', 'l1': 'f_br_diag = 1 (default)',
    'ref': 'discharge of the resolved levee (= 1)', 'ref414': 'normal-edge share 0.414',
    'notes': ['The ENC grid gives the middle 0.414Δ of a side to the normal edge and the end parts of 0.293Δ at each '
              'corner to the diagonal edges (default p_diagratio = 0.586; passage widths §2). With f_br_diag = 0 only the '
              'normal edges of the breach sites are lowered and the diagonal edges stay walls.',
              'With f_br_diag = 1 the diagonal edges that carry the end parts of a site side are lowered to the same '
              'effective crest. The diagonal edges at both ends of the breach also cover the levee that remains, so '
              'only the half on the side of the site is lowered. The opened length equals the breach width.',
              'The discharges are measured in the supplement of examples/levee_breach (grid spacing 10 m, overflow '
              'depth 1.5–1.7 m, discharge at 100 min).'],
    'foot': '(a) is schematic. (b) shows measured values (table in §4).'}}

NB_COL, SITES = 7, (2, 3, 4)
PD2 = .586 / 2


def breach_plan(ax, x0, y0, cs, diag, t):
    """上の行が堤内地、下の行が河道。堤防の線は 2 行の境(y0 + cs)。"""
    for i in range(NB_COL):
        rect(ax, x0 + i * cs, y0, cs, cs, LAND_F, 'none', zorder=1)
        rect(ax, x0 + i * cs, y0 + cs, cs, cs, CHAN_F, 'none', zorder=1)
    grid(ax, x0, y0, NB_COL, 2, cs)
    for i in SITES:
        rect(ax, x0 + i * cs + 3, y0 + 3, cs - 6, 2 * cs - 6, 'none', MUTED, 1.0, zorder=3, ls=(0, (3, 2)))
    yl = y0 + cs
    # 堤防の線: 各辺を 斜め | 法線 | 斜め に分け、開いた部分を青にする
    for i in range(NB_COL):
        parts = ((0, PD2, 'L'), (PD2, 1 - PD2, 'N'), (1 - PD2, 1, 'R'))
        for a, b, kind in parts:
            # サイトの辺は、法線エッジの分と、f_br_diag = 1 なら両端の斜めエッジの分も開く。となりの辺は壁のまま
            op = i in SITES and (kind == 'N' or diag)
            col, lw = (BLUE, 5.0) if op else (WALL, 5.0)
            ax.plot([x0 + (i + a) * cs + (1.5 if a > 0 else 0), x0 + (i + b) * cs - (1.5 if b < 1 else 0)],
                    [yl, yl], color=col, lw=lw, solid_capstyle='butt', zorder=8)
    # 下がる斜めエッジ(f_br_diag = 1): 河道のセルの中心から堤内地のセルの中心へ向かう矢印(角を通る)
    if diag:
        for i in range(NB_COL):
            for di in (-1, 1):
                l = i + di
                if not 0 <= l < NB_COL or not (i in SITES or l in SITES):
                    continue
                p = np.array([x0 + (i + .5) * cs, y0 + 1.5 * cs])
                q = np.array([x0 + (l + .5) * cs, y0 + .5 * cs])
                half = not (i in SITES and l in SITES)     # 破堤口の両端: サイトの側の半分だけが下がる
                arrow(ax, [p + .14 * (q - p), p + .84 * (q - p)], BLUE, 1.2, size=7, z=9, ls=(0, (3, 2)) if half else '-')
    for i in SITES:
        p = (x0 + (i + .5) * cs, y0 + 1.5 * cs - 6)
        arrow(ax, [p, (p[0], y0 + .5 * cs + 6)], BLUE, 1.6, size=9, z=9)
    text(ax, x0 - 10, y0 + .5 * cs, t['land'], 9.0, BED, ha='right', va='center')
    text(ax, x0 - 10, y0 + 1.5 * cs, t['chan'], 9.0, CHAN_E, ha='right', va='center')


def build_breach(lang):
    t = T4[lang]
    fig, ax = canvas(1400)
    text(ax, LEFT, 30, t['title'], 12.5, weight='bold')
    text(ax, LEFT, 84, t['pa'], 10.6, weight='bold')
    cs = 88
    xs = (LEFT + 110, LEFT + 110 + NB_COL * cs + 130)
    yp = 175
    for k, diag in enumerate((False, True)):
        x0 = xs[k]
        text(ax, x0, yp - 42, t['p1' if diag else 'p0'], 9.8, INK, weight='bold')
        breach_plan(ax, x0, yp, cs, diag, t)
        text(ax, x0, yp + 2 * cs + 16, t['open1' if diag else 'open0'], 9.4, BLUE if diag else INK, weight='bold')
    text(ax, xs[0], yp + 2 * cs + 52, t['share'], 9.0, MUTED)
    # 凡例
    ky = yp + 2 * cs + 92
    x = xs[0]
    rend = fig.canvas.get_renderer()
    for key, lab in t['k']:
        if key == 'open':
            ax.plot([x, x + 34], [ky + 12, ky + 12], color=BLUE, lw=5.0, solid_capstyle='butt', zorder=8)
        elif key == 'wall':
            ax.plot([x, x + 34], [ky + 12, ky + 12], color=WALL, lw=5.0, solid_capstyle='butt', zorder=8)
        else:
            arrow(ax, [(x + 4, ky + 22), (x + 30, ky + 2)], BLUE, 1.2, size=7, ls=(0, (3, 2)) if key == 'half' else '-')
        a = text(ax, x + 44, ky + 2, lab, 9.2)
        bb = a.get_window_extent(rend)
        x = ax.transData.inverted().transform((bb.x1, bb.y0))[0] + 36
    # (b) グラフ
    yg = ky + 70
    text(ax, LEFT, yg, t['pb'], 10.6, weight='bold')
    g = plot_axes(fig, LEFT + 90, yg + 50, 700, 380)
    n = [1, 2, 3, 5]
    q0 = [12.7 / 34.3, 25.0 / 64.6, 37.1 / 92.2, 60.4 / 138.1]
    q1 = [33.6 / 34.3, 63.4 / 64.6, 88.8 / 92.2, 132.8 / 138.1]
    g.axhline(1.0, color=INK, lw=1.0, ls='-', zorder=1)
    g.axhline(.414, color=MUTED, lw=1.0, ls=(0, (2, 2)), zorder=1)
    g.plot(n, q0, '-o', color=WALL, lw=2.0, ms=7, zorder=3)
    g.plot(n, q1, '-o', color=BLUE, lw=2.0, ms=7, zorder=3)
    # 値は両端の点だけ(表は解説 §4)
    g.annotate(f'{q1[0]:.2f}', (n[0], q1[0]), xytext=(0, -16), textcoords='offset points', fontsize=8.8,
               color=INK, ha='center')
    g.annotate(f'{q1[-1]:.2f}', (n[-1], q1[-1]), xytext=(0, -16), textcoords='offset points', fontsize=8.8,
               color=INK, ha='center')
    g.annotate(f'{q0[0]:.2f}', (n[0], q0[0]), xytext=(0, -16), textcoords='offset points', fontsize=8.8,
               color=INK, ha='center')
    g.annotate(f'{q0[-1]:.2f}', (n[-1], q0[-1]), xytext=(0, 9), textcoords='offset points', fontsize=8.8,
               color=INK, ha='center')
    g.set(xlim=(.5, 5.6), ylim=(0, 1.2), xticks=[1, 2, 3, 4, 5])
    g.set_xlabel(t['bx'], fontsize=9.6)
    g.set_ylabel(t['by'], fontsize=9.6)
    style_axes(g)
    g.text(.56, 1.0 + .02, t['ref'], fontsize=9.0, color=INK, ha='left', va='bottom')
    g.text(.56, .414 + .02, t['ref414'], fontsize=9.0, color=MUTED, ha='left', va='bottom')
    # 系列のラベル(凡例の代わりに線の横)
    g.text(3.0, .905, t['l1'], fontsize=9.4, color=BLUE, ha='left', va='top', weight='bold')
    g.text(3.0, .37, t['l0'], fontsize=9.4, color=WALL, ha='left', va='top', weight='bold')
    xn = LEFT + 880
    y = bullets(ax, xn, yg + 50, t['notes'], RIGHT - xn, 9.2)
    y = max(y, yg + 50 + 380 + 60)
    fit_height(fig, ax, footer(ax, y + 10, t['foot']))
    return fig


def draw(lang):
    if lang not in T1:
        raise ValueError('lang must be ja or en')
    with drawing_style():
        out = export(build_crest(lang), 'channel_crest', lang)
        export(build_wall_length(lang), 'channel_wall_length', lang)
        export(build_width(lang), 'channel_width_cells', lang)
        export(build_section(lang), 'channel_section', lang)
        export(build_breach(lang), 'channel_breach_diag', lang)
    return out
