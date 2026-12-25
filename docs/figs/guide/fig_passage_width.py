"""Passage-width page (docs/users_guide/passage_width.md).
Regenerate only this page with make_guide_figs.py passage_width.

図 1(passage_width): how a cell side is shared among the eight edges, why a diagonal one-cell valley stays
connected on the ENC grid, the reassignment in a one-cell channel, and how values 2 and 3 of
f_opening_dynamic measure blockage.

図 2(passage_width_reassign): 振り替えの量と塞がり率。(a) 軸エッジ c → o の通過幅を、辺の両端の角を通る斜めの
連結が塞がる数 n_b = 0・1・2 で、(b) 斜めエッジ c → o の通過幅を、側方のセル p・q が塞がる数 m_b = 0・1・2 で描く
(既定 p_d = 0.586 の値。m_swflow_enc の build_fwd: 軸は (1 − p_d)Δ + n_b (p_d/2)Δ、斜めは
L_diag + m_b (0.707Δ − L_diag)/2。n_b・m_b は両端のセルから見た塞がり率の和 ÷ 2)。(c) 塞がり率
s = clamp(dz/h_c, 0, 1)(sblk)を断面と、水深との関係のグラフで描く。グラフの形は式そのもの。

図 3(passage_width_plane): 3 が塞ぎの高さに使うセル(sblk の io, jo と kap_lat・kap_diag)。(a) 軸エッジ、
(b) 斜めエッジの平面と、(c) 流れの向きの一様な斜面・横断に傾いた平面・河岸に挟まれた河道の断面での 3 つの量。

図 4(passage_width_compare): 2 と 3 の比較(本文 §5.3 の表の値。test/rockinc の T9・T10 と
examples/benchmark/v-shaped の README の値)。データ不要。

図 5(passage_width_corner): 4 が閉じる、壁の角を切る斜めのエッジ(m_swflow_enc の corner_weight・corner_fwd)。(a) 口の角と 3、
(b) 4、(c) まっすぐな岸の階段(閉じない)、(d) 口を通る流量係数(test/gateflow の README の値)。データ不要。
"""
from _terms import *

G = {'ja': {'a': '(a) 辺の分け方(正方セル)',
            'a_axis': '法線エッジ: 辺の中央 (1 − p_d)Δ',
            'a_diag': '斜めエッジ: 角を挟む 2 辺の端\n(p_d/2)Δ ずつ。通過幅は、斜めに\n直交する向きへの投影 (p_d/2)√2Δ',
            'a_note': '既定 p_d = 0.586 で 8 本とも 0.414Δ。\n自然幅は軸 Δ、斜め 0.707Δ。\np_d = 0 は斜めに貸さない 4 近傍格子。',
            'b': '(b) 斜めに走る 1 セル幅の谷',
            'b_4nb': '4 近傍格子',
            'b_enc': 'ENC 格子',
            'b_4nb_t': '角の 1 点でしか接しないので、\n流れがとぎれる。つなぐには 4 連結の\n階段に描き直すか、格子を細かくする',
            'b_enc_t': '斜めエッジがつなぐ。振り替えで\n斜めの自然幅 0.707Δ まで流す',
            'c': '(c) 両岸が高い 1 セル幅の河道',
            'c_off': '振り替えなし',
            'c_on': '振り替えあり',
            'c_off_t': '斜めの隣は高い河岸で、斜めエッジは\n流れない。使えるのは辺の中央 0.414Δ だけ。\nエッジ流速はセル流速の 2.4 倍、\n等流水深は Manning の値より 30 % 深い',
            'c_on_t': '塞がれた端の分を軸エッジへ返す。\n通過幅は辺の全体 Δ(自然幅)で、\n等流は Manning に一致する',
            'bank': '河岸',
            'chan': '河道',
            'd': '(d) 塞がりの測り方(f_opening_dynamic の 2 と 3)',
            'd_slope': '一様な斜面(流れの向きの断面)',
            'd_bank': '両岸が高い 1 セル河道(横断面)',
            'd_slope_t': '2: z_d − z_c = SΔ を塞がりと数え、\ns = SΔ/h(何も塞いでいないのに\n斜めの配分を軸へ返す)\n3: z_d − z_o = 0 なので s = 0',
            'd_bank_t': '2・3 とも塞ぎの高さは H。\n水面が岸より低ければ s = 1、\n越えれば越えた分を斜めが運ぶ',
            'd_beside': 'd: o の真横のセル(o と同じ高さ)',
            'd_formula': '3: dz = min(z_d − z_c, z_d − z_o, κ)、s = clamp(dz / h, 0, 1)',
            'd_kappa': 'κ: 面の横断方向の 2 階差分(平面の上で 0)'},
     'en': {'a': '(a) How a side is shared (square cell)',
            'a_axis': 'axis edge: middle of the side,\n(1 − p_d)Δ',
            'a_diag': 'diagonal edge: the ends of the two\nsides at the corner, (p_d/2)Δ each;\nwidth = projection normal to the\ndiagonal, (p_d/2)√2Δ',
            'a_note': 'Default p_d = 0.586: all eight widths\nare 0.414Δ. Natural width: Δ along an\naxis, 0.707Δ along a diagonal. p_d = 0\nlends nothing to the diagonals\n(4-neighbour grid).',
            'b': '(b) A one-cell-wide valley running diagonally',
            'b_4nb': '4-neighbour grid',
            'b_enc': 'ENC grid',
            'b_4nb_t': 'the cells touch only at a corner, so\nthe flow is cut; joining them needs a\n4-connected staircase or a finer grid',
            'b_enc_t': 'the diagonal edges connect them;\nreassignment lets them carry up to\nthe diagonal natural width 0.707Δ',
            'c': '(c) A one-cell-wide channel between high banks',
            'c_off': 'no reassignment',
            'c_on': 'with reassignment',
            'c_off_t': 'the diagonal neighbours are high banks, so\nthe diagonal edges carry nothing. Only the\nmiddle 0.414Δ of the side is used: the edge\nvelocity is 2.4 times the cell velocity and\nthe uniform-flow depth is 30 % above Manning',
            'c_on_t': 'the blocked end shares go back to the axis\nedge. The passage width is the whole side Δ\n(natural width) and the uniform flow\nmatches Manning',
            'bank': 'bank',
            'chan': 'channel',
            'd': '(d) Measuring blockage (values 2 and 3 of f_opening_dynamic)',
            'd_slope': 'uniform slope (section along the flow)',
            'd_bank': 'one-cell channel between high banks (cross-section)',
            'd_slope_t': '2: counts z_d − z_c = SΔ as blockage,\ns = SΔ/h (moves the diagonal share to\nthe axis although nothing blocks)\n3: z_d − z_o = 0, so s = 0',
            'd_bank_t': 'both 2 and 3 take the blocking height\nH. With the water surface below the\nbank, s = 1; above it, the diagonal\nedges carry the excess',
            'd_beside': 'd: beside o (same height as o)',
            'd_formula': '3: dz = min(z_d − z_c, z_d − z_o, κ), s = clamp(dz / h, 0, 1)',
            'd_kappa': 'κ: second difference across the face (0 on a plane)'}}

PD = 2 / (2 + 2 ** .5)
INKC = '#282c30'
LABEL_BOX = dict(fc='white', ec='none', pad=1.2, alpha=.9)


def cell(ax, x, y, d, fill, edge='#9c9a94', lw=.8):
    rect(ax, x, y, d, d, fill, edge, lw)


def cross(ax, p, r=7, color=INKC, lw=1.6):
    line(ax, [(p[0] - r, p[1] - r), (p[0] + r, p[1] + r)], color, lw, z=12)
    line(ax, [(p[0] - r, p[1] + r), (p[0] + r, p[1] - r)], color, lw, z=12)


def side_shares(ax, x, y0, d, blocked=False, whole=False):
    """The three shares of the vertical side at x (y0 .. y0 + d)."""
    ld = PD / 2 * d
    if whole:
        line(ax, [(x, y0), (x, y0 + d)], BLUE, 5.0, z=11)
        return
    line(ax, [(x, y0 + ld), (x, y0 + d - ld)], BLUE, 5.0, z=11)
    for a, b in [(y0, y0 + ld), (y0 + d - ld, y0 + d)]:
        line(ax, [(x, a), (x, b)], ORANGE, 5.0, z=11)
        if blocked:
            cross(ax, (x, (a + b) / 2), 6)


def panel_a(ax, t):
    text(ax, 48, 30, t['a'], 13, weight='bold')
    d = 128; x0, y0 = 70, 82
    for i in range(3):
        for j in range(3):
            cell(ax, x0 + i * d, y0 + j * d, d, '#eaf2fc' if (i, j) == (1, 1) else 'white')
    cx, cy = x0 + 1.5 * d, y0 + 1.5 * d
    ld = PD / 2 * d
    xl, xr, yt, yb = x0 + d, x0 + 2 * d, y0 + d, y0 + 2 * d
    for (p, q) in [((xl, yt + ld), (xl, yb - ld)), ((xr, yt + ld), (xr, yb - ld)),
                   ((xl + ld, yt), (xr - ld, yt)), ((xl + ld, yb), (xr - ld, yb))]:
        line(ax, [p, q], BLUE, 5.0, z=11)
    for (xc, yc, sx, sy) in [(xl, yt, 1, 1), (xr, yt, -1, 1), (xl, yb, 1, -1), (xr, yb, -1, -1)]:
        line(ax, [(xc, yc + sy * ld), (xc, yc), (xc + sx * ld, yc)], ORANGE, 5.0, z=11)
    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        arrow(ax, [(cx, cy), (cx + .86 * d * dx, cy + .86 * d * dy)], BLUE, 1.4, size=9)
    for dx, dy in [(1, 1), (-1, 1), (1, -1), (-1, -1)]:
        arrow(ax, [(cx, cy), (cx + .86 * d * dx, cy + .86 * d * dy)], ORANGE, 1.3, ls='--', size=9)
    dot(ax, (cx, cy), INKC)
    legend_rows(ax, 485, 92, [(BLUE, '-', t['a_axis']), (ORANGE, '--', t['a_diag'])], 415, 62, 9.5)
    block(ax, 485, 318, t['a_note'], 415, 9.5, color=MUTED)


def valley(ax, x0, y0, d, enc):
    n = 5
    for i in range(n):
        for j in range(n):
            cell(ax, x0 + i * d, y0 + j * d, d, WATER if j == n - 1 - i else SOIL)
    centres = [(x0 + (i + .5) * d, y0 + (n - 1 - i + .5) * d) for i in range(n)]
    for a, b in zip(centres[:-1], centres[1:]):
        if enc:
            arrow(ax, [(a[0] + .12 * d, a[1] - .12 * d), (b[0] - .12 * d, b[1] + .12 * d)], ORANGE, 1.6, ls='--', size=9)
        else:
            cross(ax, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), 8)
    for p in centres:
        dot(ax, p, INKC)


def panel_b(ax, t):
    text(ax, 940, 30, t['b'], 13, weight='bold')
    d = 50
    for x0, enc in [(975, False), (1385, True)]:
        text(ax, x0 + 2.5 * d, 76, t['b_enc'] if enc else t['b_4nb'], 11, ha='center', weight='bold')
        valley(ax, x0, 106, d, enc)
        block(ax, x0 - 15, 380, t['b_enc_t'] if enc else t['b_4nb_t'], 370, 9.5)


def strip(ax, x0, y0, d, on, t):
    for i in range(4):
        for j in range(3):
            cell(ax, x0 + i * d, y0 + j * d, d, WATER if j == 1 else SOIL)
    for j, key, col in [(0, 'bank', MUTED), (1, 'chan', BLUE), (2, 'bank', MUTED)]:
        text(ax, x0 - 8, y0 + (j + .5) * d, t[key], 9, color=col, ha='right', va='center')
    c = (x0 + 1.5 * d, y0 + 1.5 * d)
    if not on:
        for dy in (-1, 1):
            line(ax, [c, (c[0] + d, c[1] + dy * d)], ORANGE, 1.2, ls='--', z=9, alpha=.75)
    side_shares(ax, x0 + 2 * d, y0 + d, d, blocked=not on, whole=on)
    arrow(ax, [(x0 + .25 * d, y0 + 1.5 * d), (x0 + 3.75 * d, y0 + 1.5 * d)], BLUE, 1.5, size=10, z=8)


def panel_c(ax, t):
    text(ax, 48, 515, t['c'], 13, weight='bold')
    d = 68
    for k, (on, key, keyt) in enumerate([(False, 'c_off', 'c_off_t'), (True, 'c_on', 'c_on_t')]):
        y0 = 600 + k * 280
        text(ax, 125, y0 - 32, t[key], 11, weight='bold', color=GREEN if on else INKC)
        strip(ax, 125, y0, d, on, t)
        block(ax, 440, y0 + 4, t[keyt], 455, 9.5)


def panel_d(ax, t):
    text(ax, 940, 515, t['d'], 13, weight='bold')
    # uniform slope, section along the flow: o (upstream) - c - n
    text(ax, 975, 562, t['d_slope'], 10.5, weight='bold')
    gy = lambda x: 652 + (x - 975) * 80 / 365
    ax.add_patch(Polygon([(975, gy(975)), (1340, gy(1340)), (1340, 775), (975, 775)], closed=True, fc=SOIL, ec='none', zorder=1))
    ax.add_patch(Polygon([(975, gy(975) - 14), (1340, gy(1340) - 14), (1340, gy(1340)), (975, gy(975))], closed=True, fc=WATER, ec='none', zorder=2))
    line(ax, [(975, gy(975)), (1340, gy(1340))], BED, 1.4)
    line(ax, [(975, gy(975) - 14), (1340, gy(1340) - 14)], BLUE, 1.2)
    for xc, lab in [(1040, 'o'), (1160, 'c'), (1280, 'n')]:
        dot(ax, (xc, gy(xc)), INKC); text(ax, xc, gy(xc) + 9, lab, 10, ha='center')
    zo, zc = gy(1040), gy(1160)
    line(ax, [(1040, zo), (1175, zo)], ORANGE, 1.1, ls=':')
    line(ax, [(1160, zo), (1160, zc)], INKC, 1.1)
    text(ax, 1166, (zo + zc) / 2 - 9, 'SΔ', 9.5, bbox=LABEL_BOX)
    line(ax, [(1040, zo - 3), (1060, 604)], ORANGE, .9)
    text(ax, 1062, 594, t['d_beside'], 8.8, color=ORANGE, bbox=LABEL_BOX)
    block(ax, 1385, 585, t['d_slope_t'], 390, 9.3)
    # one-cell channel between high banks, cross-section
    text(ax, 975, 805, t['d_bank'], 10.5, weight='bold')
    bx = [(975, 870), (1100, 870), (1100, 930), (1220, 930), (1220, 870), (1340, 870)]
    ax.add_patch(Polygon(bx + [(1340, 965), (975, 965)], closed=True, fc=SOIL, ec='none', zorder=1))
    rect(ax, 1100, 895, 120, 35, WATER, 'none')
    line(ax, bx, BED, 1.4)
    line(ax, [(1100, 895), (1220, 895)], BLUE, 1.2)
    text(ax, 1037, 850, 'd', 10.5, color=ORANGE, ha='center'); text(ax, 1280, 850, 'd', 10.5, color=ORANGE, ha='center')
    text(ax, 1160, 936, 'c', 10, ha='center')
    line(ax, [(1232, 870), (1232, 930)], INKC, 1.0); text(ax, 1238, 890, 'H', 9.5)
    line(ax, [(1113, 895), (1113, 930)], BLUE, 1.0); text(ax, 1119, 902, 'h', 9.5, color=BLUE)
    block(ax, 1385, 840, t['d_bank_t'], 390, 9.3)
    text(ax, 975, 1005, t['d_formula'], 10.5, weight='bold')
    text(ax, 975, 1040, t['d_kappa'], 9.5, color=MUTED)


def build(lang):
    t = G[lang]; fig, ax = canvas(1110)
    panel_a(ax, t); panel_b(ax, t); panel_c(ax, t); panel_d(ax, t)
    line(ax, [(905, 22), (905, 1090)], RULE, 1.0)
    line(ax, [(30, 492), (1770, 492)], RULE, 1.0)
    return fig


# ---------------------------------------------------------------------------
# 図 2(passage_width_reassign): 振り替えの量と塞がり率
# ---------------------------------------------------------------------------
LD = PD / 2                 # 辺の端の分(辺の長さに対する割合)0.293
LDG = PD / 2 * 2 ** .5      # 斜めの通過幅 0.414
NATD = 2 ** -.5             # 斜めの自然幅 0.707
S1D = (NATD - LDG) / 2      # 側方のセル 1 つあたりに返す分 0.146
FAINT = '#b9b6ae'

R = {'ja': {
 'a': '(a) 軸エッジ c → o の通過幅(平面)',
 'b': '(b) 斜めエッジ c → o の通過幅(平面)',
 'c': '(c) 塞がり率 s(水位の連続関数)',
 'bank': '河岸',
 'a_states': [('開いた所', r'$n_b = 0$', r'$0.414\Delta$'),
              ('壁際の行', r'$n_b = 1$', r'$0.414\Delta + 0.293\Delta = 0.707\Delta$'),
              ('1 セル幅の河道', r'$n_b = 2$', r'$0.414\Delta + 2 \times 0.293\Delta = \Delta$')],
 'b_states': [('開いた所', r'$m_b = 0$', r'$0.414\Delta$'),
              ('片側が塞がる', r'$m_b = 1$', r'$0.414\Delta + 0.146\Delta = 0.561\Delta$'),
              ('斜めの 1 セル幅の河道', r'$m_b = 2$', r'$0.414\Delta + 2 \times 0.146\Delta = 0.707\Delta$')],
 'legend': [(BLUE, '-', 5.0, '軸エッジの分(辺の中央)'), (ORANGE, '-', 5.0, '斜めエッジの分'),
            (GREEN, '-', 5.0, '塞がれて返した分')],
 'x_leg': '塞がれた斜めの連結',
 'fa': r'通過幅 $= (1 - p_d)\,\Delta + n_b\,(p_d/2)\,\Delta$',
 'na': ['$n_b$ は、辺の両端の角を通る斜めの連結 4 本(c から o の横の 2 セルへ、o から c の横の 2 セルへ)の'
        '塞がり率 $s$ の和 ÷ 2(0〜2)。',
        '既定 $p_d = 0.586$ では、辺の中央が $0.414\\Delta$、両端が $0.293\\Delta$ ずつ。返すのは塞がれた分だけで、'
        '自然幅 $\\Delta$ を超えない。',
        '壁際の行では、軸と斜めの配分が 0.414 : 0.586 から 0.707 : 0.293 に変わる(§7)。'],
 'fb': r'通過幅 $= L_\mathrm{diag} + m_b\,(0.707\Delta - L_\mathrm{diag})/2$',
 'nb': ['$m_b$ は、両端 c・o が共有する側方の 2 セル p・q の塞がり率 $s$ を、c から見た分と o から見た分で足して'
        ' ÷ 2(0〜2)。$L_\\mathrm{diag} = 0.414\\Delta$。',
        '両側とも塞がると、斜めの自然幅 $0.707\\Delta$(セルの面積 $\\Delta^2$ ÷ 斜めの路の長さ $\\sqrt{2}\\,\\Delta$)'
        'になる。'],
 'c_low': '① 水面が d の地盤より低い', 'c_high': '② 水面が d の地盤を越える',
 'zc': r'$z_c$', 'zd': r'$z_d$', 'dz': r'$dz$', 'hc': r'$h_c$',
 'blocked': '水柱のうち d の地盤より下: 塞がる(軸へ返す)', 'carried': 'それより上: 斜めの辺が運ぶ',
 's1': r'$s = 1$', 's2': r'$s = dz/h_c$',
 'gx': r'水深 $h_c$ ÷ 塞ぎの高さ $dz$', 'gy': r'塞がり率 $s$',
 'kink': '水面が d の地盤に届く',
 'nc': [r'$s = \mathrm{clamp}(dz/h_c,\ 0,\ 1)$。$dz$ は塞ぎの高さ(2 は $z_d - z_c$、3 は局所の平面からの'
        '盛り上がり。図 3)、$h_c$ は流れの深さ(土砂流動モデルでは $h + h_s$)。',
        '水位の連続関数なので、閾値でのちらつき・履歴・追加のパラメータがない。',
        '計算領域の外・無効セル・仮想壁面の向こうは 1、海のセルは 0。堤防の河道の側は、静的な補正が返すので 0。'],
}, 'en': {
 'a': '(a) Passage width of an axis edge c → o (plan)',
 'b': '(b) Passage width of a diagonal edge c → o (plan)',
 'c': '(c) Blockage ratio s (continuous in the water level)',
 'bank': 'bank',
 'a_states': [('open', r'$n_b = 0$', r'$0.414\Delta$'),
              ('row along a wall', r'$n_b = 1$', r'$0.414\Delta + 0.293\Delta = 0.707\Delta$'),
              ('one-cell-wide channel', r'$n_b = 2$', r'$0.414\Delta + 2 \times 0.293\Delta = \Delta$')],
 'b_states': [('open', r'$m_b = 0$', r'$0.414\Delta$'),
              ('one side blocked', r'$m_b = 1$', r'$0.414\Delta + 0.146\Delta = 0.561\Delta$'),
              ('diagonal one-cell channel', r'$m_b = 2$', r'$0.414\Delta + 2 \times 0.146\Delta = 0.707\Delta$')],
 'legend': [(BLUE, '-', 5.0, 'axis-edge share (middle of the side)'), (ORANGE, '-', 5.0, 'diagonal-edge share'),
            (GREEN, '-', 5.0, 'blocked share handed back')],
 'x_leg': 'blocked diagonal link',
 'fa': r'width $= (1 - p_d)\,\Delta + n_b\,(p_d/2)\,\Delta$',
 'na': ['$n_b$: the blockage ratios $s$ of the four diagonal links through the ends of the side (from c to the '
        'two cells beside o, from o to the two cells beside c), summed and halved (0 to 2).',
        'With the default $p_d = 0.586$, the middle is $0.414\\Delta$ and each end $0.293\\Delta$. Only the blocked '
        'shares go back, never beyond the natural width $\\Delta$.',
        'Along a wall the axis : diagonal split goes from 0.414 : 0.586 to 0.707 : 0.293 (§7).'],
 'fb': r'width $= L_\mathrm{diag} + m_b\,(0.707\Delta - L_\mathrm{diag})/2$',
 'nb': ['$m_b$ is the sum of the blockage ratios $s$ of the two side cells p and q shared by the ends c and o, seen '
        'from c and from o, divided by 2 (0 to 2). $L_\\mathrm{diag} = 0.414\\Delta$.',
        'With both sides blocked, the width becomes the diagonal natural width $0.707\\Delta$ (the cell area '
        '$\\Delta^2$ divided by the diagonal path length $\\sqrt{2}\\,\\Delta$).'],
 'c_low': "① water below d's ground", 'c_high': "② water above d's ground",
 'zc': r'$z_c$', 'zd': r'$z_d$', 'dz': r'$dz$', 'hc': r'$h_c$',
 'blocked': "below d's ground: blocked (to the axis)", 'carried': 'above it: carried by the diagonal',
 's1': r'$s = 1$', 's2': r'$s = dz/h_c$',
 'gx': r'depth $h_c$ / blocking height $dz$', 'gy': r'blockage ratio $s$',
 'kink': "water surface reaches\nd's ground",
 'nc': [r'$s = \mathrm{clamp}(dz/h_c,\ 0,\ 1)$. $dz$ is the blocking height ($z_d - z_c$ for 2; the rise above the '
        'local plane for 3, Figure 3) and $h_c$ the flow depth ($h + h_s$ with the mass-flow model).',
        'It is a continuous function of the water level: no flicker at a threshold, no history and no extra '
        'parameter.',
        'Outside the domain, inactive cells and beyond a virtual wall (levee, seawall, paddy ridge) count as 1; sea '
        'cells as 0. On the river side of a levee it is 0: the static correction hands that share back.'],
}}


def xmark(ax, p, r=6, color=INKC, lw=1.6):
    cross(ax, p, r, color, lw)


def axis_sketch(ax, t, x0, y0, d, nblk):
    """軸エッジ c → o(中の行)。上の行・下の行が塞がる数 nblk = 0, 1, 2(1 は上の行だけ)。"""
    blocked = [nblk >= 1, False, nblk >= 2]          # 行 0(北)・1(中)・2(南)
    for j in range(3):
        for i in range(2):
            cell(ax, x0 + i * d, y0 + j * d, d, SOIL if blocked[j] else WATER)
        if blocked[j]:
            text(ax, x0 + d, y0 + (j + (.2 if j == 0 else .8)) * d, t['bank'], 9, color=MUTED, ha='center',
                 va='center')
    c, o = (x0 + .5 * d, y0 + 1.5 * d), (x0 + 1.5 * d, y0 + 1.5 * d)
    arrow(ax, [(x0 + .12 * d, y0 + 1.5 * d), (x0 + 1.88 * d, y0 + 1.5 * d)], BLUE, 1.4, size=9, z=8)
    for p, lab in [(c, 'c'), (o, 'o')]:
        dot(ax, p, INKC); text(ax, p[0], p[1] + 8, lab, 10.5, ha='center')
    xs = x0 + d
    for j, (ya, yb) in [(0, (y0 + d, y0 + d + LD * d)), (2, (y0 + 2 * d - LD * d, y0 + 2 * d))]:
        corner = (xs, y0 + d) if j == 0 else (xs, y0 + 2 * d)
        far = y0 + .5 * d if j == 0 else y0 + 2.5 * d
        for a, b in [(c, (x0 + 1.5 * d, far)), (o, (x0 + .5 * d, far))]:
            line(ax, [a, b], FAINT if blocked[j] else ORANGE, 1.1, ls='--', z=9)
        if blocked[j]:
            xmark(ax, corner, 6)
        line(ax, [(xs, ya), (xs, yb)], GREEN if blocked[j] else ORANGE, 5.0, z=11)
    line(ax, [(xs, y0 + d + LD * d), (xs, y0 + 2 * d - LD * d)], BLUE, 5.0, z=11)


def diag_sketch(ax, t, x0, y0, d, m):
    """斜めエッジ c(左下)→ o(右上)。側方のセル q(左上)・p(右下)が塞がる数 m(1 は q だけ)。"""
    bq, bp = m >= 1, m >= 2
    cells = {(0, 0): ('q', bq), (1, 0): ('o', False), (0, 1): ('c', False), (1, 1): ('p', bp)}
    for (i, j), (lab, blk) in cells.items():
        cell(ax, x0 + i * d, y0 + j * d, d, SOIL if blk else WATER)
    c, o = (x0 + .5 * d, y0 + 1.5 * d), (x0 + 1.5 * d, y0 + .5 * d)
    arrow(ax, [(c[0] + .1 * d, c[1] - .1 * d), (o[0] - .1 * d, o[1] + .1 * d)], ORANGE, 1.4, ls='--', size=9, z=8)
    for (i, j), (lab, blk) in cells.items():
        p = (x0 + (i + .5) * d, y0 + (j + .5) * d)
        if lab in 'co':
            dot(ax, p, INKC)
            text(ax, p[0] + (-10 if lab == 'c' else 10), p[1], lab, 10.5, ha='right' if lab == 'c' else 'left',
                 va='center')
        else:
            text(ax, p[0], p[1] - (12 if blk else 0), lab, 10.5, ha='center', va='center')
            if blk:
                text(ax, p[0], p[1] + 12, t['bank'], 9, color=MUTED, ha='center', va='center')
    k = (x0 + d, y0 + d)                      # 共有する角
    u = (2 ** -.5, 2 ** -.5)                  # 斜めに直交する向き(p の側。キャンバスの y は下向き)
    pt = lambda s: (k[0] + s * d * u[0], k[1] + s * d * u[1])
    line(ax, [pt(-LDG / 2), pt(LDG / 2)], ORANGE, 5.0, z=11)
    if bq:
        line(ax, [pt(-LDG / 2 - S1D), pt(-LDG / 2)], GREEN, 5.0, z=11)
    if bp:
        line(ax, [pt(LDG / 2), pt(LDG / 2 + S1D)], GREEN, 5.0, z=11)


def state_caption(ax, x, y, state, size=9.6):
    name, sym, width = state
    text(ax, x, y, name + '  ' + sym, size, weight='bold')
    text(ax, x, y + 27, width, size)


def legend_lines(ax, x, y, items, size=9.4, step=30):
    """(色, 線種, 太さ, 名前) の凡例を 1 行ずつ置く(キャンバスの座標)。次の行の y を返す。"""
    for color, ls, lw, label in items:
        line(ax, [(x, y + 11), (x + 36, y + 11)], color, lw, ls=ls)
        text(ax, x + 50, y, label, size)
        y += step
    return y


def legend_grid(ax, x, y, t, col=380, step=30):
    """(a)(b) の凡例を 2 列に置く(線 3 つと、塞がれた斜めの連結の ×)。列の幅は左の列の名前の幅から決め、
    col より狭くしない。"""
    items = t['legend']
    rend = ax.figure.canvas.get_renderer()
    for k in range(0, len(items), 2):
        a = text(ax, 0, 0, items[k][3], 9.4)
        bb = a.get_window_extent(rend); a.remove()
        inv = ax.transData.inverted()
        col = max(col, 50 + inv.transform((bb.x1, bb.y0))[0] - inv.transform((bb.x0, bb.y0))[0] + 40)
    for k, (color, ls, lw, label) in enumerate(items):
        xx, yy = x + (k % 2) * col, y + (k // 2) * step
        line(ax, [(xx, yy + 11), (xx + 36, yy + 11)], color, lw, ls=ls)
        text(ax, xx + 50, yy, label, 9.4)
    xx, yy = x + col, y + step
    xmark(ax, (xx + 18, yy + 11), 6); text(ax, xx + 50, yy, t['x_leg'], 9.4)


def block_section(ax, t, x0, y0, w, high):
    """塞がり率の断面: 左が自セル c、右が塞ぎうるセル d(地盤が dz 高い)。"""
    gc, gd = y0 + 190, y0 + 110                # 地盤(キャンバスの y)
    eta = y0 + 140 if not high else y0 + 60    # 水位
    xm = x0 + w / 2
    ax.add_patch(Polygon([(x0, gc), (xm, gc), (xm, gd), (x0 + w, gd), (x0 + w, y0 + 225), (x0, y0 + 225)],
                         closed=True, fc=SOIL, ec='none', zorder=1))
    line(ax, [(x0, gc), (xm, gc), (xm, gd), (x0 + w, gd)], BED, 1.4)
    if high:
        rect(ax, x0, gd, xm - x0, gc - gd, WATER, 'none', zorder=2)
        rect(ax, x0, gd, xm - x0, gc - gd, 'none', BLUE, 0, zorder=3, hatch='///', alpha=.55)
        rect(ax, x0, eta, w, gd - eta, WATER, 'none', zorder=2)
    else:
        rect(ax, x0, eta, xm - x0, gc - eta, WATER, 'none', zorder=2)
    line(ax, [(x0, eta), (x0 + w if high else xm, eta)], BLUE, 1.3)
    text(ax, (x0 + xm) / 2, gc + 8, 'c', 10.5, ha='center')
    text(ax, (xm + x0 + w) / 2, gd + 8, 'd', 10.5, ha='center')
    vdim(ax, xm + 14, gd, gc, INKC); text(ax, xm + 22, (gd + gc) / 2, t['dz'], 10, va='center')
    xh = x0 + 26
    vdim(ax, xh, eta, gc, BLUE); text(ax, xh + 8, (eta + gc) / 2, t['hc'], 10, va='center', color=BLUE,
                                      bbox=LABEL_BOX)
    text(ax, x0 + w - 6, y0 + 8, t['s2'] if high else t['s1'], 11, ha='right', weight='bold')
    if high:
        rect(ax, x0, y0 + 240, 26, 16, WATER, 'none')
        rect(ax, x0, y0 + 240, 26, 16, 'none', BLUE, 0, hatch='///', alpha=.55)
        text(ax, x0 + 34, y0 + 239, t['blocked'], 9)
        rect(ax, x0, y0 + 268, 26, 16, WATER, 'none')
        text(ax, x0 + 34, y0 + 267, t['carried'], 9)


def vdim(ax, x, ya, yb, color, lw=1.1):
    """縦の寸法線(両端に短い横線)。"""
    line(ax, [(x, ya), (x, yb)], color, lw, z=12)
    for y in (ya, yb):
        line(ax, [(x - 4, y), (x + 4, y)], color, lw, z=12)


def s_graph(fig, ax, t, x, y, w, h):
    g = plot_axes(fig, x, y, w, h)
    xs = np.linspace(0, 5, 401)
    g.plot(xs, np.where(xs <= 1, 1.0, 1 / np.maximum(xs, 1e-9)), color=BLUE, lw=2)
    g.plot([1], [1], 'o', ms=6, color=INKC, zorder=5)
    for xv, lab in [(.6, '①'), (2.5, '②')]:
        sv = 1.0 if xv <= 1 else 1 / xv
        g.plot([xv], [sv], 'o', ms=8, mfc='white', mec=BLUE, mew=1.6, zorder=6)
        g.annotate(lab, (xv, sv), xytext=(0, 9), textcoords='offset points', ha='center', fontsize=10)
    g.annotate(t['kink'], (1, 1), xytext=(9, 0), textcoords='offset points', fontsize=9, color=INKC,
               va='center')
    g.set(xlim=(0, 5), ylim=(0, 1.12), xticks=[0, 1, 2, 3, 4, 5], yticks=[0, .5, 1])
    g.set_xlabel(t['gx'], fontsize=9.5); g.set_ylabel(t['gy'], fontsize=9.5)
    g.grid(True, color=RULE, lw=.6); g.set_axisbelow(True)


def build_reassign(lang):
    t = R[lang]; fig, ax = canvas(1205)
    # (a) 軸エッジ
    text(ax, 40, 26, t['a'], 13, weight='bold')
    d = 80
    for k in range(3):
        x0 = 70 + k * 300
        axis_sketch(ax, t, x0, 78, d, k)
        state_caption(ax, x0 - 30, 78 + 3 * d + 16, t['a_states'][k])
    y = 84
    text(ax, 1000, y, t['fa'], 11.5); y += 44
    for s in t['na']:
        y = mparagraph(ax, 1000, y, s, 760, 9.6) + 10
    legend_grid(ax, 1000, y + 6, t)
    line(ax, [(30, 420), (1770, 420)], RULE, 1.0)
    # (b) 斜めエッジ
    text(ax, 40, 440, t['b'], 13, weight='bold')
    d = 92
    for k in range(3):
        x0 = 90 + k * 300
        diag_sketch(ax, t, x0, 494, d, k)
        state_caption(ax, x0 - 50, 494 + 2 * d + 16, t['b_states'][k])
    y = 498
    text(ax, 1000, y, t['fb'], 11.5); y += 44
    for s in t['nb']:
        y = mparagraph(ax, 1000, y, s, 760, 9.6) + 10
    line(ax, [(30, 790), (1770, 790)], RULE, 1.0)
    # (c) 塞がり率
    text(ax, 40, 810, t['c'], 13, weight='bold')
    for k, high in enumerate([False, True]):
        x0 = 60 + k * 330
        text(ax, x0, 858, t['c_high'] if high else t['c_low'], 10, weight='bold')
        block_section(ax, t, x0, 890, 290, high)
    s_graph(fig, ax, t, 850, 862, 380, 250)
    y = 862
    for s in t['nc']:
        y = mparagraph(ax, 1300, y, s, 460, 9.4) + 10
    return fig


# ---------------------------------------------------------------------------
# 図 3(passage_width_plane): 3 が塞ぎの高さに使うセル
# ---------------------------------------------------------------------------
P = {'ja': {
 'a': '(a) 軸エッジ c → o(c から見た分。平面)',
 'b': '(b) 斜めエッジ c → o(平面)',
 'c': '(c) 3 つの量を断面で見る(青がいちばん小さい量 = 3 の塞ぎの高さ dz)',
 'coef': 'セルの右下の数: κ の係数',
 'fa': [r'$dz = \min(z_d - z_c,\ z_d - z_o,\ \kappa)$', r'$\kappa = z_{o+b} + z_{o-b} - 2\,z_o$'],
 'na': ['d は c の斜めの隣で、o の横のセル。$z_d - z_o$ は横に並ぶ o との差なので、流れの向きの勾配を含まない。',
        '$\\kappa$ は o の横断の 2 階差分で、平面の上では 0。反対の端 o − b を d とするときも同じ $\\kappa$ を使う。',
        'o から見た分は、c と o を入れ替えた同じ形(d は c の横、$\\kappa$ は c の横断)。2 つの分の平均が $n_b$'
        '(図 2(a))。'],
 'fb': [r'$dz = \min(z_d - z_c,\ z_d - z_o,\ \kappa)$($d$ は $p$ か $q$)', r'$\kappa = z_p + z_q - z_c - z_o$'],
 'nb': ['平面の上では $z_p + z_q = z_c + z_o$ なので $\\kappa = 0$。',
        'c から見た分と o から見た分($z_c$ と $z_o$ を入れ替えても dz は同じで、割る水深だけが違う)の平均が $m_b$'
        '(図 2(b))。'],
 'd_lab': 'd = o + b', 'ob': 'o − b',
 'c1': '① 流れの向きの一様な斜面(縦断。o の側が高い)',
 'c2': '② 横断に傾いた平面(o を通る横断)',
 'c3': '③ 高さ H の河岸に挟まれた河道(o を通る横断)',
 'beside': 'd(o の横。o と同じ高さ)',
 'same_c': 'c は o と同じ高さ',
 'res': [r'2: $S\Delta$ → 3: $0$', r'2: $S_y\Delta$ → 3: $0$', r'2: $H$ → 3: $H$'],
}, 'en': {
 'a': '(a) Axis edge c → o (as seen from c; plan)',
 'b': '(b) Diagonal edge c → o (plan)',
 'c': '(c) The three quantities in sections (blue: the smallest, i.e. the blocking height dz of 3)',
 'coef': 'lower-right numbers: coefficients in κ',
 'fa': [r'$dz = \min(z_d - z_c,\ z_d - z_o,\ \kappa)$', r'$\kappa = z_{o+b} + z_{o-b} - 2\,z_o$'],
 'na': ['d is the diagonal neighbour of c and the cell beside o. $z_d - z_o$ is the difference from o, which lies '
        'beside it, so it contains no slope along the flow.',
        '$\\kappa$ is the second difference across o and is 0 on a plane. The same $\\kappa$ serves when the other '
        'end, o − b, is d.',
        'Seen from o, the shape is the same with c and o swapped (d beside c, $\\kappa$ across c). The mean of the '
        'two is $n_b$ (Figure 2(a)).'],
 'fb': [r'$dz = \min(z_d - z_c,\ z_d - z_o,\ \kappa)$ ($d$ is $p$ or $q$)', r'$\kappa = z_p + z_q - z_c - z_o$'],
 'nb': ['On a plane $z_p + z_q = z_c + z_o$, so $\\kappa = 0$.',
        'The mean of the parts seen from c and from o (swapping $z_c$ and $z_o$ leaves dz unchanged; only the '
        'depth divided by differs) is $m_b$ (Figure 2(b)).'],
 'd_lab': 'd = o + b', 'ob': 'o − b',
 'c1': '① slope along the flow (long section; o higher)',
 'c2': '② plane tilted across the flow (cross-section at o)',
 'c3': '③ channel between banks H high (cross-section at o)',
 'beside': 'd (beside o, same height as o)',
 'same_c': 'c at the height of o',
 'res': [r'2: $S\Delta$ → 3: $0$', r'2: $S_y\Delta$ → 3: $0$', r'2: $H$ → 3: $H$'],
}}

VALS = [[(r'$z_d - z_c = S\Delta$', False), (r'$z_d - z_o = 0$', True), (r'$\kappa = 0$', True)],
        [(r'$z_d - z_c = S_y\Delta$', False), (r'$z_d - z_o = S_y\Delta$', False), (r'$\kappa = 0$', True)],
        [(r'$z_d - z_c = H$', True), (r'$z_d - z_o = H$', True), (r'$\kappa = 2H$', False)]]


def coef(ax, x, y, d, s):
    text(ax, x + d - 6, y + d - 6, s, 9, color=MUTED, ha='right', va='bottom')


def plane_axis(ax, t, x0, y0, d):
    """軸エッジ c → o の、c から見た分の参照セル(2 列 × 3 行。右の列が o の横断)。"""
    for j in range(3):
        for i in range(2):
            cell(ax, x0 + i * d, y0 + j * d, d, WATER if j == 1 else 'white')
    rect(ax, x0 + d, y0, d, d, 'none', ORANGE, 2.2, zorder=4)
    c, o = (x0 + .5 * d, y0 + 1.5 * d), (x0 + 1.5 * d, y0 + 1.5 * d)
    arrow(ax, [(x0 + .12 * d, c[1]), (x0 + 1.88 * d, c[1])], BLUE, 1.4, size=9, z=8)
    line(ax, [c, (x0 + 1.12 * d, y0 + .88 * d)], ORANGE, 1.1, ls='--', z=9)
    for p, lab in [(c, 'c'), (o, 'o')]:
        dot(ax, p, INKC); text(ax, p[0], p[1] + 8, lab, 10.5, ha='center')
    text(ax, x0 + 1.5 * d, y0 + .42 * d, t['d_lab'], 10, ha='center', va='center', color=ORANGE)
    text(ax, x0 + 1.5 * d, y0 + 2.4 * d, t['ob'], 10.5, ha='center', va='center')
    for j, s in [(0, '+1'), (1, '−2'), (2, '+1')]:
        coef(ax, x0 + d, y0 + j * d, d, s)


def plane_diag(ax, t, x0, y0, d):
    """斜めエッジ c(左下)→ o(右上)と側方のセル p・q。"""
    cells = {(0, 0): 'q', (1, 0): 'o', (0, 1): 'c', (1, 1): 'p'}
    for (i, j), lab in cells.items():
        cell(ax, x0 + i * d, y0 + j * d, d, WATER if lab in 'co' else 'white')
        if lab in 'pq':
            rect(ax, x0 + i * d, y0 + j * d, d, d, 'none', ORANGE, 2.2, zorder=4)
        coef(ax, x0 + i * d, y0 + j * d, d, '+1' if lab in 'pq' else '−1')
    c, o = (x0 + .5 * d, y0 + 1.5 * d), (x0 + 1.5 * d, y0 + .5 * d)
    arrow(ax, [(c[0] + .1 * d, c[1] - .1 * d), (o[0] - .1 * d, o[1] + .1 * d)], ORANGE, 1.4, ls='--', size=9, z=8)
    dot(ax, c, INKC); text(ax, c[0] - 10, c[1], 'c', 10.5, ha='right', va='center')
    dot(ax, o, INKC); text(ax, o[0] + 10, o[1], 'o', 10.5, va='center')
    for (i, j), lab in cells.items():
        if lab in 'pq':
            text(ax, x0 + (i + .5) * d, y0 + (j + .5) * d, lab, 10.5, ha='center', va='center', color=ORANGE)


def mini_section(ax, t, k, x0, y0):
    """(c) の断面。k = 0: 流れの向きの斜面、1: 横断に傾いた平面、2: 河岸に挟まれた河道。"""
    w, cw = 300, 100                            # 断面の幅、セルの幅
    base = y0 + 230
    if k == 0:
        za, zb = y0 + 110, y0 + 190             # 左端(上流)と右端の地盤
        gx = lambda x: za + (zb - za) * (x - x0) / w
        ax.add_patch(Polygon([(x0, gx(x0)), (x0 + w, gx(x0 + w)), (x0 + w, base), (x0, base)], closed=True,
                             fc=SOIL, ec='none', zorder=1))
        line(ax, [(x0, gx(x0)), (x0 + w, gx(x0 + w))], BED, 1.4)
        xo, xc = x0 + 75, x0 + 225
        for x, lab in [(xo, 'o'), (xc, 'c')]:
            dot(ax, (x, gx(x)), INKC); text(ax, x, gx(x) + 9, lab, 10.5, ha='center')
        line(ax, [(xo, gx(xo)), (xc + 30, gx(xo))], ORANGE, 1.2, ls=':')
        rect(ax, xo - 9, gx(xo) - 9, 18, 18, 'none', ORANGE, 1.4, zorder=8, ls='--')
        text(ax, xo - 12, gx(xo) - 16, t['beside'], 9.2, color=ORANGE, va='bottom')
        vdim(ax, xc, gx(xo), gx(xc), INKC)
        text(ax, xc + 8, (gx(xo) + gx(xc)) / 2, r'$S\Delta$', 10, va='center')
        return
    if k == 1:
        za, zb = y0 + 200, y0 + 100             # 左端(低い)と右端(高い)
        gx = lambda x: za + (zb - za) * (x - x0) / w
        ax.add_patch(Polygon([(x0, gx(x0)), (x0 + w, gx(x0 + w)), (x0 + w, base), (x0, base)], closed=True,
                             fc=SOIL, ec='none', zorder=1))
        line(ax, [(x0, gx(x0)), (x0 + w, gx(x0 + w))], BED, 1.4)
        pts = [(x0 + cw * (i + .5), lab) for i, lab in enumerate([t['ob'], 'o', 'd'])]
        for x, lab in pts:
            dot(ax, (x, gx(x)), INKC)
            if lab == 'd':
                text(ax, x, gx(x) - 9, lab, 10.5, ha='center', va='bottom', color=ORANGE)
            else:
                text(ax, x, gx(x) + 9, lab, 10.5, ha='center')
        xo, xd = pts[1][0], pts[2][0]
        line(ax, [(xo, gx(xo)), (xd + 20, gx(xo))], INKC, 1.0, ls=':')
        vdim(ax, xd + 14, gx(xd), gx(xo), INKC)
        text(ax, xd + 22, (gx(xd) + gx(xo)) / 2, r'$S_y\Delta$', 10, va='center')
        text(ax, x0, y0 + 46, t['same_c'], 9.2, color=MUTED)
        return
    zt, zbed = y0 + 110, y0 + 190               # 河岸の天端と河床
    prof = [(x0, zt), (x0 + cw, zt), (x0 + cw, zbed), (x0 + 2 * cw, zbed), (x0 + 2 * cw, zt), (x0 + w, zt)]
    ax.add_patch(Polygon(prof + [(x0 + w, base), (x0, base)], closed=True, fc=SOIL, ec='none', zorder=1))
    rect(ax, x0 + cw, zbed - 40, cw, 40, WATER, 'none', zorder=2)
    line(ax, [(x0 + cw, zbed - 40), (x0 + 2 * cw, zbed - 40)], BLUE, 1.2)
    line(ax, prof, BED, 1.4)
    for i, (lab, z) in enumerate([(t['ob'], zt), ('o', zbed), ('d', zt)]):
        x = x0 + cw * (i + .5)
        dot(ax, (x, z), INKC)
        text(ax, x, z + 9, lab, 10.5, ha='center', color=ORANGE if lab == 'd' else INKC)
    vdim(ax, x0 + 2 * cw + 14, zt, zbed, INKC)
    text(ax, x0 + 2 * cw + 22, (zt + zbed) / 2, r'$H$', 10, va='center')
    text(ax, x0, y0 + 46, t['same_c'], 9.2, color=MUTED)


def build_plane(lang):
    t = P[lang]; fig, ax = canvas(905)
    text(ax, 40, 26, t['a'], 13, weight='bold')
    plane_axis(ax, t, 70, 80, 86)
    y = 84
    for f in t['fa']:
        text(ax, 300, y, f, 11.2); y += 38
    y += 4
    for s in t['na']:
        y = mparagraph(ax, 300, y, s, 560, 9.4) + 9
    text(ax, 935, 26, t['b'], 13, weight='bold')
    plane_diag(ax, t, 965, 80, 96)
    y = 84
    for f in t['fb']:
        text(ax, 1195, y, f, 11.2); y += 38
    y += 4
    for s in t['nb']:
        y = mparagraph(ax, 1195, y, s, 570, 9.4) + 9
    mparagraph(ax, 70, 80 + 3 * 86 + 14, t['coef'], 225, 9.2, color=MUTED)
    line(ax, [(905, 22), (905, 392)], RULE, 1.0)
    line(ax, [(30, 412), (1770, 412)], RULE, 1.0)
    text(ax, 40, 432, t['c'], 13, weight='bold')
    for k in range(3):
        x0 = 60 + k * 590
        text(ax, x0 - 10, 478, t['c%d' % (k + 1)], 10, weight='bold')
        mini_section(ax, t, k, x0, 492)
        y = 742
        for s, low in VALS[k]:
            text(ax, x0, y, s, 10.5, color=BLUE if low else INKC); y += 32
        text(ax, x0, y + 4, t['res'][k], 10.5, weight='bold')
    return fig


# ---------------------------------------------------------------------------
# 図 4(passage_width_compare): 2 と 3 の比較(本文 §5.3 の表の値)
# ---------------------------------------------------------------------------
C = {'ja': {
 'a': '(a) 急勾配の等流(T9)', 'b': '(b) 面状流の局所の釣り合い(T10)', 'c': '(c) V 字流域の降雨流出',
 'ax': '勾配 S', 'ay': r'$\tau_b\,/\,\rho g h S$', 'bx': ['格子に沿う 0°', '対角の 45°'],
 'cx': '格子幅 (m)', 'cy': '出口流量の誤差',
 'leg': [(ORANGE, '-', 2.0, '2(自セル基準)'), (ORANGE, '--', 2.0, '2 の壁際の列((a))'),
         (BLUE, '-', 2.0, '3(局所の平面基準。既定)')],
 'na': '幅 5 セル、格子幅 1 m、水深 0.3 m の水路の中央。3 は中央 1.0000〜1.0001・壁際 0.9999。',
 'nb': '勾配 0.05、雨 100 mm/h。棒は流下距離 L = 10〜50 m の点の値の幅。',
 'nc': '誤差は、理論値との差の二乗平均平方根を最大流量で割った値。2 は格子を細かくすると増える'
       '(0.017・0.027・0.028)。3 は 0.019・0.020・0.017 で、最も粗い 20 m では 2 の方が小さい。',
}, 'en': {
 'a': '(a) Steep uniform flow (T9)', 'b': '(b) Local balance of sheet flow (T10)',
 'c': '(c) Rainfall-runoff of a V-shaped catchment',
 'ax': 'slope S', 'ay': r'$\tau_b\,/\,\rho g h S$', 'bx': ['along the grid, 0°', 'diagonal, 45°'],
 'cx': 'grid spacing (m)', 'cy': 'outlet discharge error',
 'leg': [(ORANGE, '-', 2.0, '2 (relative to the own cell)'), (ORANGE, '--', 2.0, '2, column at the wall ((a))'),
         (BLUE, '-', 2.0, '3 (relative to the local plane; default)')],
 'na': 'Middle of a channel 5 cells wide, grid spacing 1 m, depth 0.3 m. 3 gives 1.0000 to 1.0001 in the middle '
       'and 0.9999 at the wall.',
 'nb': 'Slope 0.05, rain 100 mm/h. Bars: range over the points at flow lengths L = 10 to 50 m.',
 'nc': 'Error: root-mean-square difference from the analytic value divided by the peak discharge. 2 grows with '
       'refinement (0.017, 0.027, 0.028). 3 gives 0.019, 0.020 and 0.017; on the coarsest 20 m grid, 2 is the '
       'smaller.',
}}

T9_S = [0.01, 0.05, 0.1, 0.2]
T9_2C = [1.0136, 1.0697, 1.1406, 1.2832]      # test/rockinc README(水路中央)
T9_2W = [1.0056, 1.0293, 1.0594, 1.1202]      # 同(壁際の列)
T9_3C = [1.0000, 1.0000, 1.0000, 1.0000]      # 1.0000〜1.0001(本文 §5.3)
T10 = {2: [(1.337, 1.379), (1.289, 1.335)], 3: [(0.957, 0.987), (0.952, 0.986)]}   # 0°・45°、L = 10〜50 m
VS_DX = [20, 10, 5]
VS_2 = [0.017, 0.027, 0.028]                  # examples/benchmark/v-shaped README(0°)
VS_3 = [0.019, 0.020, 0.017]


def style_axes(g):
    g.grid(True, color=RULE, lw=.6); g.set_axisbelow(True)


def build_compare(lang):
    t = C[lang]; fig, ax = canvas(660)
    x = 40
    rend = fig.canvas.get_renderer()
    for c, ls, lw, lab in t['leg']:
        line(ax, [(x, 33), (x + 40, 33)], c, lw, ls=ls)
        a = text(ax, x + 52, 22, lab, 9.6)
        bb = a.get_window_extent(rend)
        x = ax.transData.inverted().transform((bb.x1, bb.y0))[0] + 44
    xs = [60, 650, 1240]
    for k, key in enumerate('abc'):
        text(ax, xs[k] - 20, 70, t[key], 12, weight='bold')
    ga = plot_axes(fig, 110, 115, 460, 330)
    ga.plot(T9_S, T9_2C, '-o', color=ORANGE, lw=2, ms=6)
    ga.plot(T9_S, T9_2W, '--o', color=ORANGE, lw=2, ms=6, mfc='white')
    ga.plot(T9_S, T9_3C, '-o', color=BLUE, lw=2, ms=6)
    ga.set(xlim=(0, .21), ylim=(.9, 1.42), xticks=T9_S)
    ga.set_xlabel(t['ax'], fontsize=9.5); ga.set_ylabel(t['ay'], fontsize=10)
    style_axes(ga)
    gb = plot_axes(fig, 700, 115, 460, 330)
    for k3, (s, col) in enumerate([(2, ORANGE), (3, BLUE)]):
        for i, (lo, hi) in enumerate(T10[s]):
            xc = i + (-.12 if s == 2 else .12)
            gb.add_patch(Rectangle((xc - .07, lo), .14, hi - lo, fc=col, ec=col, alpha=.85))
    gb.axhline(1.0, color=MUTED, lw=1, ls=':')
    gb.set(xlim=(-.5, 1.5), ylim=(.9, 1.42), xticks=[0, 1])
    gb.set_xticklabels(t['bx'], fontsize=9.5); gb.set_ylabel(t['ay'], fontsize=10)
    style_axes(gb)
    gc = plot_axes(fig, 1290, 115, 460, 330)
    gc.plot(VS_DX, VS_2, '-o', color=ORANGE, lw=2, ms=6)
    gc.plot(VS_DX, VS_3, '-o', color=BLUE, lw=2, ms=6)
    gc.set(xlim=(22, 3), ylim=(0, .032), xticks=VS_DX)
    gc.set_xlabel(t['cx'], fontsize=9.5); gc.set_ylabel(t['cy'], fontsize=9.5)
    style_axes(gc)
    for xx, key in zip([60, 650, 1240], ['na', 'nb', 'nc']):
        mparagraph(ax, xx, 520, t[key], 520, 9.4)
    return fig


# ---------------------------------------------------------------------------
# 図 5(passage_width_corner): 壁の角を切る斜めのエッジ(4 の角の規則。本文 §5.4)
# ---------------------------------------------------------------------------
K = {'ja': {
 'a': '(a) 口の角: 3(既定)', 'b': '(b) 口の角: 4', 'c': '(c) まっすぐな岸の階段', 'd': '(d) 口を通る流量係数 C',
 'wall': '壁', 'bank': '岸',
 'na': '壁に沿って来た A の水が、斜めの\nエッジ A–B で角を近道して、向きを\n変える損失を受けずに口へ入る',
 'nb': 'A–B を閉じ、その幅を A–Q・Q–B へ\n移す。角を回る水は、口の向きの\n運動量を持たない水として数える',
 'nc': 'P が高くても、その隣 A′ も同じに\n高ければ角ではない。A–B は岸に沿う\n流路なので、開いたまま(3 と同じ)',
 'dx': '口の幅 (セル)', 'leg': ['3、壁の厚さ 1 セル', '3、壁の厚さ = 口の幅', '4、壁の厚さ 1 セル', '4、壁の厚さ = 口の幅',
                             '細かい格子の浅水流の解'],
}, 'en': {
 'a': '(a) Corner: 3 (default)', 'b': '(b) Corner: 4', 'c': '(c) Steps of a straight bank',
 'd': '(d) Discharge coefficient C of the opening',
 'wall': 'wall', 'bank': 'bank',
 'na': 'Water that came along the wall (A) takes\na short cut through the diagonal edge A–B\nand enters without the loss of turning',
 'nb': 'A–B is closed and its width goes to A–Q\nand Q–B. Water turning the corner brings\nno momentum along the opening',
 'nc': 'P is high, but so is A′ beside it: this is\nno corner. A–B is a flow path along the\nbank and stays open (same as 3)',
 'dx': 'width of the opening (cells)', 'leg': ['3, one-cell wall', '3, wall as thick as the opening', '4, one-cell wall',
                                            '4, wall as thick as the opening', 'fine-grid shallow-water solution'],
}}

GATE_B = [1, 2, 3, 5, 8]                      # test/gateflow README(口の幅 (セル)。壁の厚さ 1 セル、壁の厚さ = 口の幅)
GATE_C = {(3, 0): [1.457, 1.249, 1.171, 1.057, 0.983], (3, 1): [1.457, 1.011, 0.986, 0.959, 0.950],
          (4, 0): [0.802, 0.875, 0.884, 0.883, 0.890], (4, 1): [0.802, 0.861, 0.883, 0.877, 0.883]}
GATE_REF = (0.833, 0.846)                     # 細かい格子の解の範囲(壁の厚さ ÷ 口の幅 0.125〜5)
REFC = '#a9a7a1'


def corner_cells(ax, t, x0, y0, d, kind):
    """3 × 3 セル。kind = 'a'(3 の口の角)・'b'(4)・'c'(まっすぐな岸の階段)。A = (0, 1)・B = (1, 2)・P = (1, 1)・Q = (0, 2)。"""
    solid = {(1, 1), (1, 0)} if kind != 'c' else {(1, 1), (1, 0), (0, 0), (2, 1), (2, 0)}
    for i in range(3):
        for j in range(3):
            cell(ax, x0 + i * d, y0 + j * d, d, SOIL if (i, j) in solid else WATER)
    c = {k: (x0 + (i + .5) * d, y0 + (j + .5) * d) for k, (i, j) in {'A': (0, 1), 'B': (1, 2), 'P': (1, 1), 'Q': (0, 2)}.items()}
    for a, b in (('A', 'Q'), ('Q', 'B')):
        line(ax, [c[a], c[b]], BLUE, 6.5 if kind == 'b' else 2.4, z=8)
    if kind == 'b':
        line(ax, [c['A'], c['B']], MUTED, 1.2, ls='--', z=8)
        cross(ax, ((c['A'][0] + c['B'][0]) / 2, (c['A'][1] + c['B'][1]) / 2), 10, lw=2.4)
    else:
        line(ax, [c['A'], c['B']], ORANGE, 4.0, z=9)
    for k in 'AQB':
        dot(ax, c[k], INKC)
    for k, (dx, dy) in {'A': (-20, -18), 'Q': (-20, 20), 'B': (20, 20)}.items():
        text(ax, c[k][0] + dx, c[k][1] + dy, k, 11, ha='center', va='center', weight='bold')
    text(ax, c['P'][0], c['P'][1], 'P', 11, ha='center', va='center', weight='bold')
    if kind == 'c':
        text(ax, x0 + .5 * d, y0 + .5 * d, 'A′', 11, ha='center', va='center', weight='bold')
        text(ax, x0 + 1.5 * d, y0 + .5 * d, t['bank'], 10, ha='center', va='center')
    else:
        text(ax, x0 + 1.5 * d, y0 + .4 * d, t['wall'], 10, ha='center', va='center')
        arrow(ax, [(c['A'][0], y0 + .08 * d), (c['A'][0], y0 + .92 * d)], BLUE, 1.6, size=10)
        arrow(ax, [(x0 + 2.1 * d, c['B'][1]), (x0 + 2.92 * d, c['B'][1])], BLUE, 1.6, size=10)


def build_corner(lang):
    t = K[lang]; fig, ax = canvas(570)
    d = 108
    for k, kind in enumerate('abc'):
        x0 = 40 + k * 410
        text(ax, x0, 30, t[kind], 12, weight='bold')
        corner_cells(ax, t, x0, 72, d, kind)
        block(ax, x0, 420, t['n' + kind], 390, 9.4)
    text(ax, 1262, 30, t['d'], 12, weight='bold')
    g = plot_axes(fig, 1320, 195, 440, 285)
    x = list(range(len(GATE_B)))
    g.axhspan(*GATE_REF, color=REFC, lw=0)
    for (v, thick), y in GATE_C.items():
        g.plot(x, y, ls='--' if thick else '-', marker='s' if thick else 'o', color=GREEN if v == 4 else BLUE, lw=2, ms=6,
               mfc='white' if thick else None)
    g.set(xlim=(-.3, 4.3), ylim=(.7, 1.55), xticks=x)
    g.set_xticklabels(GATE_B)
    g.set_xlabel(t['dx'], fontsize=9.5)
    style_axes(g)
    y = 60
    for lab, col, ls, lw in zip(t['leg'], (BLUE, BLUE, GREEN, GREEN, REFC), ('-', '--', '-', '--', '-'), (2, 2, 2, 2, 5)):
        line(ax, [(1270, y + 11), (1310, y + 11)], col, lw, ls=ls)
        text(ax, 1322, y, lab, 9.0)
        y += 25
    return fig


def draw(lang):
    with drawing_style():
        out = export(build(lang), 'passage_width', lang)
        export(build_reassign(lang), 'passage_width_reassign', lang)
        export(build_plane(lang), 'passage_width_plane', lang)
        export(build_compare(lang), 'passage_width_compare', lang)
        export(build_corner(lang), 'passage_width_corner', lang)
    return out
