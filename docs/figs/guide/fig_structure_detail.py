"""内部水理構造物の章(docs/users_guide/structure.md)の説明の図(4 型の模式図 structure_types は fig_structure.py)。

Regenerate only these figures with make_guide_figs.py structure_detail.

structure_rules(図 2): 折れ線ルールの読み方。(a) pump_rule の線形補間と範囲外の端値保持(m_boundary の
interp_series)、(b) 近い 2 点の急なランプで書く閾値の運転と多段の運転(基準値は単調増加でなければ起動時に止まる。
init_pump)、(c) culv_gate_rule の開度(3 レジームの流量に掛ける乗率。law_culvert)。
structure_capture(図 3): 湖面(捕捉集合)の指定。(a) 4 近傍でつながる捕捉ライン、(b) 斜めにしかつながらない
ラインを対角リンクが通り抜けること(dam_apply は捕捉セルに届いた水だけを吸収する)、(c) fn_dam_map の湖沼番号。
structure_levels(図 4): ダム・湖沼の水位の区分と、但し書きの漸増(dam_operate の ramp は貯水量に比例)。
structure_release(図 5): 一定量放流方式・一定率一定量放流方式の放流(dam_operate・dam_rate_target)と、三角形の
流入に式を当てはめた時間変化(ピーク後の一定量を表さない限界)。
structure_crossing(図 7): 川の立体交差の配置(平面)。正しい配置、直に接する悪い例、斜めに接する悪い例
(developer.md §161。河道の堤防の仮想壁面は河道のセル同士の辺に立たない = §17)。
図の番号は structure.md の順(図 1 = structure_types、図 6 = test/floors の図)。データ不要。
"""
import re
from matplotlib.path import Path as MPath
from _terms import *

BAD = '#c8372d'      # 水が混ざる・すり抜けるリンク
LAND = '#efebe4'     # 陸(河道でない・湖面でない)
SEP = '#d6c7ae'      # 仕切り(河道でないセル)
RIVX = '#8fb8e8'     # 交差点を占める川 X
CAPT = '#f6cfb0'     # 捕捉集合(湖面)
OUTC = '#cfe5c0'     # 放流セル
LAKE2 = '#9cc3ec'
LAKE3 = '#c9b8e8'


def notes(ax, x, y, items, width, size=9.6, color=INK, gap=8):
    """段落を順に置き、最後の下端の y を返す。"""
    for s in items:
        y = mparagraph(ax, x, y, s, width, size, color) + gap
    return y


def unit_nbsp(s):
    """数値と単位の間を NBSP にする(mwrap が行末で分けない)。"""
    return re.sub(r'(\d) (m³/s|m³|mm|m|h)(?![A-Za-z0-9])', '\\1\u00a0\\2', s)


def bullets(ax, x, y, items, width, size=9.6, gap=6):
    """「・」付きの段落を順に置き、最後の下端の y を返す。"""
    for s in map(unit_nbsp, items):
        text(ax, x, y, '•', size, MUTED)
        y = mparagraph(ax, x + 16, y, s, width - 16, size, INK) + gap
    return y


def fit_height(fig, ax, h):
    """説明用キャンバスの高さを h ピクセルに詰める(1 データ単位 = 1 ピクセルのまま)。
    グラフの軸は上端からの位置と高さ(ピクセル)を保つ(fig_paddy と同じ)。"""
    h0 = fig.get_size_inches()[1] * fig.dpi
    boxes = [(a, a.get_position()) for a in fig.axes if a is not ax]
    fig.set_size_inches(fig.get_size_inches()[0], h / fig.dpi)
    ax.set_ylim(h, 0)
    for a, bx in boxes:
        top = (1 - bx.y1) * h0; hp = bx.height * h0
        a.set_position([bx.x0, 1 - (top + hp) / h, bx.width, hp / h])


def swatch(ax, x, y, fill, label, edge='none', size=9.4, w=26, h=16, lw=.9):
    rect(ax, x, y + 2, w, h, fill, edge, lw, zorder=5)
    text(ax, x + w + 10, y, label, size)


def style_axes(a, xl, yl):
    a.set_xlabel(xl, fontsize=10); a.set_ylabel(yl, fontsize=10)
    a.grid(color=RULE, lw=.6)
    a.set_axisbelow(True)


def footer(ax, y, s):
    line(ax, [(48, y), (1752, y)], RULE, .9)
    text(ax, 48, y + 12, s, 9.0, MUTED)
    return y + 48


# ---------------------------------------------------------------- 図 2 折れ線ルールの読み方
T2 = {'ja': {
 'a': '(a) pump_rule の例(基準 = 取水代表セルの水深 h)',
 'b': '(b) 閾値の運転と多段の運転',
 'c': '(c) culv_gate_rule の例(基準 = 河川側の水位 η)',
 'xa': '基準値: 水深 h (m)', 'ya': '流量 Q (m³/s)',
 'xc': '基準値: 河川側の水位 η (m)', 'yc': '開度(流量に掛ける乗率)',
 'p1': '第 1 点\n(0.5, 0.0)', 'p2': '第 2 点\n(1.0, 5.0)', 'hold': '端の値のまま', 'lin': '線形補間',
 'bad': '第 1 点が (0.5, 2.0) なら\n0.5 m より下でも\n2.0 m³/s を汲む',
 'on': '閾値の運転(0.60 → 0.62 m で 0 → 5)', 'two': '2 段の運転(0.40・0.90 m で 1 台ずつ)',
 'g1': '(8.0, 1.0)', 'g2': '(8.5, 0.0)', 'open': '全開', 'close': '閉鎖',
 'notes': ['pump_rule・div_rule・culv_gate_rule・dam_hq_rule はどれも同じ読み方です。点の間は線形補間で、最初の点より'
           '下と最後の点より上は端の値のままです。(a) の第 1 点の流量を 0 にしないと、低い水位でも汲み続けます。',
           '1 列目の基準値は単調増加で書きます(同じ値の 2 点は起動時にエラーで止まります)。段の変化は (b) のように近い '
           '2 点の急なランプで書きます。',
           'ルールの値は目標です。実際に汲む量・送る量は、毎ステップ取水側にある水までです。',
           'ルールは今の基準値だけで決まり、前の状態を覚えません。起動の水位と停止の水位を分ける運転(ヒステリシス)は'
           '表せません。',
           '(c) の開度は、3 レジームの流量則で求めた流量に掛けます(0 = 閉鎖)。基準のセルは culv_gate_ref で選びます'
           '(既定 1 = 河川側 = out 側の代表セル)。'],
 'foot': '模式図(値は本文の例と説明のための例)。'},
 'en': {
 'a': '(a) pump_rule (reference: depth h)',
 'b': '(b) Threshold and staged operation',
 'c': '(c) culv_gate_rule (reference: river-side level η)',
 'xa': 'reference: depth h of the first intake cell (m)', 'ya': 'discharge Q (m³/s)',
 'xc': 'reference: river-side level η (m)', 'yc': 'opening (multiplies the flow)',
 'p1': '1st point\n(0.5, 0.0)', 'p2': '2nd point\n(1.0, 5.0)', 'hold': 'end value\nkept', 'lin': 'linear',
 'bad': 'with a 1st point\n(0.5, 2.0), 2.0 m³/s\neven below 0.5 m',
 'on': 'threshold (0 → 5 between 0.60 and 0.62 m)', 'two': 'two stages (one pump each at 0.40 and 0.90 m)',
 'g1': '(8.0, 1.0)', 'g2': '(8.5, 0.0)', 'open': 'fully open', 'close': 'closed',
 'notes': ['pump_rule, div_rule, culv_gate_rule and dam_hq_rule are all read the same way: linear between the points, '
           'and the end value is kept below the first point and above the last one. Unless the first point of (a) '
           'has zero discharge, the pump keeps pumping at low water levels.',
           'The references in the first column must increase (two points with the same value stop the run at start-'
           'up). Write a step as a steep ramp between two close points, as in (b).',
           'The rule gives a target. What is actually pumped or sent is limited every step to the water on the '
           'intake side.',
           'A rule depends only on the current reference and keeps no memory. Operation with different start and '
           'stop levels (hysteresis) cannot be represented.',
           'The opening in (c) multiplies the discharge of the three-regime law (0 = closed). culv_gate_ref selects '
           'the reference cell (default 1 = the first cell on the river side, the out side).'],
 'foot': 'Schematic (values from the examples in the text and for illustration).'}}


def ramp_line(pts, xlo, xhi):
    """折れ線を範囲外の端値保持つきで描く点列(interp_series と同じ)。"""
    xs = [xlo] + [p[0] for p in pts] + [xhi]
    ys = [pts[0][1]] + [p[1] for p in pts] + [pts[-1][1]]
    return xs, ys


def build_rules(lang):
    t = T2[lang]
    fig, ax = canvas(980)
    W, H, Y = 450, 300, 92
    X = [120, 710, 1300]
    for k, key in enumerate('abc'):
        text(ax, X[k] - 72, 30, t[key], 11.6, weight='bold')
    # (a)
    a = plot_axes(fig, X[0], Y, W, H)
    pts = [(0.5, 0.0), (1.0, 5.0)]
    a.axvspan(0, 0.5, color=RULE, alpha=.45, lw=0)
    a.axvspan(1.0, 1.4, color=RULE, alpha=.45, lw=0)
    bx, by = ramp_line([(0.5, 2.0), (1.0, 5.0)], 0, 1.4)
    a.plot(bx[:3], by[:3], color=MUTED, lw=1.4, ls=(0, (4, 3)))
    xs, ys = ramp_line(pts, 0, 1.4)
    a.plot(xs, ys, color=BLUE, lw=2.2)
    a.plot([p[0] for p in pts], [p[1] for p in pts], 'o', ms=7, mfc='white', mec=BLUE, mew=1.8, zorder=5)
    a.text(0.63, 0.1, t['p1'], fontsize=9.0, color=BLUE, va='bottom')
    a.text(1.04, 4.72, t['p2'], fontsize=9.0, color=BLUE, va='top')
    a.text(0.25, 6.1, t['hold'], fontsize=9.0, color=MUTED, ha='center', va='top')
    a.text(1.2, 6.1, t['hold'], fontsize=9.0, color=MUTED, ha='center', va='top')
    a.text(0.83, 1.9, t['lin'], fontsize=9.0, color=BLUE, ha='left')
    a.text(0.03, 1.8, t['bad'], fontsize=8.6, color=MUTED, va='top')
    a.set(xlim=(0, 1.4), ylim=(0, 6.3))
    style_axes(a, t['xa'], t['ya'])
    # (b)
    b = plot_axes(fig, X[1], Y, W, H)
    on = [(0.60, 0.0), (0.62, 5.0)]
    two = [(0.40, 0.0), (0.42, 2.5), (0.90, 2.5), (0.92, 5.0)]
    xs, ys = ramp_line(on, 0, 1.2)
    b.plot(xs, ys, color=BLUE, lw=2.2, label=t['on'])
    xs, ys = ramp_line(two, 0, 1.2)
    b.plot(xs, ys, color=ORANGE, lw=2.2, ls=(0, (6, 2.5)), label=t['two'])
    b.plot([p[0] for p in on], [p[1] for p in on], 'o', ms=5.5, mfc='white', mec=BLUE, mew=1.5, zorder=5)
    b.plot([p[0] for p in two], [p[1] for p in two], 'o', ms=5.5, mfc='white', mec=ORANGE, mew=1.5, zorder=5)
    b.set(xlim=(0, 1.2), ylim=(0, 8.4))
    style_axes(b, t['xa'], t['ya'])
    b.legend(loc='upper left', fontsize=8.8, frameon=True, framealpha=.92, edgecolor='none', handlelength=2.6)
    # (c)
    c = plot_axes(fig, X[2], Y, W, H)
    g = [(8.0, 1.0), (8.5, 0.0)]
    xs, ys = ramp_line(g, 7.5, 9.0)
    c.plot(xs, ys, color=GREEN, lw=2.2)
    c.plot([p[0] for p in g], [p[1] for p in g], 'o', ms=7, mfc='white', mec=GREEN, mew=1.8, zorder=5)
    c.text(7.98, 1.04, t['g1'], fontsize=9.0, color=GREEN, ha='right', va='bottom')
    c.text(8.52, 0.04, t['g2'], fontsize=9.0, color=GREEN, va='bottom')
    c.text(7.6, 0.9, t['open'], fontsize=9.0, color=MUTED, va='top')
    c.text(8.95, 0.2, t['close'], fontsize=9.0, color=MUTED, va='bottom', ha='right')
    c.set(xlim=(7.5, 9.0), ylim=(0, 1.2))
    style_axes(c, t['xc'], t['yc'])
    y = bullets(ax, 48, Y + H + 76, t['notes'], 1704)
    fit_height(fig, ax, footer(ax, y + 4, t['foot']))
    return fig



# ---------------------------------------------------------------- 図 3 湖面(捕捉集合)の指定
T3 = {'ja': {
 'a': '(a) 4 近傍でつながる捕捉ライン', 'b': '(b) 斜めにしかつながらないライン', 'c': '(c) fn_dam_map の湖沼番号',
 'sa': 'dam_in_cell / fn_dam_in_cell', 'sc': '全湖沼に共通の 1 枚のラスタ',
 'up': '上流(湖)', 'down': '下流', 'catch': '捕捉される', 'leak': 'すり抜ける', 'rel': '放流',
 'out': 'dam_out_cell',
 'l2': '湖沼 2', 'l3': '湖沼 3(2 つの水面が水位を共有)', 'l0': '0 以下 = 湖沼なし(−9999 などの nodata を含む)',
 'k_w': '川・湖の水', 'k_l': '陸', 'k_c': '捕捉集合(湖面)', 'k_o': '放流セル',
 'k_ok': '対角リンク(捕捉セルに行き当たる)', 'k_ng': '対角リンク(捕捉されずに通り抜ける)', 'k_r': '放流(運転則)',
 'notes': ['捕捉集合のセルに届いた水は、毎ステップ全量が湖の貯留に入り、運転則で放流セルへ出ます(湖面の流れは'
           '解きません)。',
           'ENC 格子は、角で接する斜めの隣とも水をやり取りします。(b) のように斜めにしかつながらないラインでは、ライン'
           'の両側のセルを結ぶ対角リンクを、水が捕捉されずに通り抜けます。(a) のように 4 近傍でつながる階段にすると、'
           'どの対角リンクも捕捉セルに行き当たります。プログラムはこれを検査しません(「8 近傍と 4 近傍」の章の、'
           '1 セル厚の斜めの壁と同じ理由です)。',
           'fn_dam_map では、値 n のセルが構造物 n の湖面です。離れた水面に同じ番号を塗ると、1 つの湖沼として水位を'
           '共有します。湛水の面積は塗ったセルの数 × セルの面積で、自動の線形 HV(dam_hmin)と蒸発に使います。'],
 'foot': '模式図(セルの数・形は例)。'},
 'en': {
 'a': '(a) Capture line joined through edges', 'b': '(b) Line joined only at corners', 'c': '(c) Lake numbers of fn_dam_map',
 'sa': 'dam_in_cell / fn_dam_in_cell', 'sc': 'one raster shared by all lakes',
 'up': 'upstream (lake)', 'down': 'downstream', 'catch': 'captured', 'leak': 'passes through', 'rel': 'release',
 'out': 'dam_out_cell',
 'l2': 'lake 2', 'l3': 'lake 3 (two water bodies share one level)',
 'l0': '0 or below = no lake (nodata such as −9999 included)',
 'k_w': 'river and lake water', 'k_l': 'land', 'k_c': 'capture set (lake surface)', 'k_o': 'outlet cell',
 'k_ok': 'diagonal link (ends in a capture cell)', 'k_ng': 'diagonal link (passes without capture)',
 'k_r': 'release (operating rule)',
 'notes': ['Water arriving in a cell of the capture set goes entirely into the lake storage every step and leaves '
           'through the outlet cells by the operating rule (the flow on the lake surface is not solved).',
           'The ENC grid also exchanges water with the diagonal neighbours that touch at a corner. Across a line joined '
           'only at corners, as in (b), water passes through the diagonal links between the cells on both sides without '
           'being captured. With a staircase joined through edges (4-neighbour connected), as in (a), every diagonal '
           'link ends in a capture cell. The program does not check this (the same reason as the one-cell-thick '
           'diagonal wall in the chapter on 8 and 4 neighbours).',
           'In fn_dam_map, the cells with value n are the lake surface of structure n. Painting the same number on '
           'separate water bodies makes one lake that shares one level. The lake area is the number of painted cells '
           'times the cell area; the automatic linear HV (dam_hmin) and evaporation use it.'],
 'foot': 'Schematic (numbers and shapes of the cells are examples).'}}

N3, D3 = 9, 46


def cell_xy(x0, y0, r, c, d=D3):
    return x0 + (c + .5) * d, y0 + (r + .5) * d


def capture_grid(ax, x0, y0, capt, out=(6, 6)):
    for r in range(N3):
        for c in range(N3):
            wet = abs(c - r) <= 1 or (r + c <= 7 and abs(c - r) <= 2)     # 上流は湖で少し広い
            f = WATER if wet else LAND
            if (r, c) in capt:
                f = CAPT
            elif (r, c) == out:
                f = OUTC
            rect(ax, x0 + c * D3, y0 + r * D3, D3, D3, f, 'white', 1.0, zorder=1)
    for (r, c) in capt:
        rect(ax, x0 + c * D3 + 1.5, y0 + r * D3 + 1.5, D3 - 3, D3 - 3, 'none', ORANGE, 1.6, zorder=3)
    rect(ax, x0, y0, N3 * D3, N3 * D3, 'none', MUTED, 1.0, zorder=4)


def link(ax, x0, y0, a, b, color, lw=2.0, ls='-'):
    p, q = cell_xy(x0, y0, *a), cell_xy(x0, y0, *b)
    arrow(ax, [p, q], color, lw, ls=ls, size=11, z=12)
    ax.plot(*p, 'o', ms=4.5, color=color, zorder=13)


def build_capture(lang):
    t = T3[lang]
    fig, ax = canvas(1000)
    X = [72, 648, 1224]
    Y0 = 116
    for k, key in enumerate('abc'):
        text(ax, X[k] - 24, 30, t[key], 11.6, weight='bold')
    text(ax, X[0] - 24, 62, t['sa'], 9.4, MUTED)
    text(ax, X[1] - 24, 62, t['sa'], 9.4, MUTED)
    text(ax, X[2] - 24, 62, t['sc'], 9.4, MUTED)
    capt_a = {(r, c) for r in range(N3) for c in range(N3)
              if (r + c == 8 and abs(c - r) <= 4) or (r + c == 9 and abs(c - r) <= 3)}
    capt_b = {(r, c) for r in range(N3) for c in range(N3) if r + c == 8 and abs(c - r) <= 4}
    for k, capt in enumerate([capt_a, capt_b]):
        x0 = X[k]
        capture_grid(ax, x0, Y0, capt)
        text(ax, x0 + 6, Y0 + 6, t['up'], 9.2, BLUE)
        text(ax, x0 + N3 * D3 - 6, Y0 + N3 * D3 - 6, t['down'], 9.2, BLUE, ha='right', va='bottom')
        # 放流(捕捉集合 → 放流セル。空間の流れでなく転送)
        p, q = cell_xy(x0, Y0, 5, 4), cell_xy(x0, Y0, 6, 6)
        arrow(ax, [(p[0] + 8, p[1] + 10), (q[0] - 30, q[1] + 22), (q[0] - 8, q[1] + 8)], ORANGE, 1.4,
              ls=(0, (4, 3)), size=9, z=12)
        text(ax, q[0] + 2, q[1] + 26, t['out'], 8.6, GREEN, ha='center', va='top')
    # (a): どの対角リンクも捕捉セルに行き当たる
    link(ax, X[0], Y0, (3, 4), (4, 5), BLUE)
    link(ax, X[0], Y0, (4, 3), (5, 4), BLUE)
    pa = cell_xy(X[0], Y0, 4, 5)
    text(ax, pa[0] + 26, pa[1] - 6, t['catch'], 9.4, BLUE, va='center')
    # (b): 両側の捕捉セルの角を対角リンクが通り抜ける
    link(ax, X[1], Y0, (3, 4), (4, 5), BAD, 2.2)
    link(ax, X[1], Y0, (4, 3), (5, 4), BAD, 2.2)
    pb = cell_xy(X[1], Y0, 4, 5)
    text(ax, pb[0] + 26, pb[1] - 6, t['leak'], 9.4, BAD, va='center', weight='bold')
    # (c) 湖沼番号ラスタ
    M = ['N N 0 0 0 0 0 0 0', 'N 0 0 2 2 0 0 0 0', '0 0 2 2 2 2 0 0 0', '0 2 2 2 2 2 2 0 0',
         '0 2 2 2 2 2 0 0 0', '0 0 2 2 2 0 0 3 3', '0 0 0 0 0 0 0 3 3', '0 3 3 0 0 0 0 0 0',
         '0 3 3 0 0 0 0 0 0']
    x0 = X[2]
    for r, row in enumerate(M):
        for c, v in enumerate(row.split()):
            f = {'2': LAKE2, '3': LAKE3}.get(v, LAND)
            rect(ax, x0 + c * D3, Y0 + r * D3, D3, D3, f, 'white', 1.0, zorder=1)
            cx, cy = cell_xy(x0, Y0, r, c)
            s = '−9999' if v == 'N' else v
            text(ax, cx, cy, s, 6.6 if v == 'N' else 9.0, MUTED if v in 'N0' else INK, ha='center', va='center')
    rect(ax, x0, Y0, N3 * D3, N3 * D3, 'none', MUTED, 1.0, zorder=4)
    yk = Y0 + N3 * D3 + 16
    swatch(ax, x0, yk, LAKE2, t['l2'])
    swatch(ax, x0, yk + 28, LAKE3, t['l3'])
    swatch(ax, x0, yk + 56, LAND, t['l0'], MUTED, lw=.6)
    # 凡例((a)(b) の下)
    yl = Y0 + N3 * D3 + 16
    swatch(ax, X[0], yl, WATER, t['k_w'])
    swatch(ax, X[0], yl + 28, LAND, t['k_l'], MUTED, lw=.6)
    swatch(ax, X[0], yl + 56, CAPT, t['k_c'], ORANGE, lw=1.4)
    swatch(ax, X[0], yl + 84, OUTC, t['k_o'])
    for k, (col, ls, key) in enumerate([(BLUE, '-', 'k_ok'), (BAD, '-', 'k_ng'), (ORANGE, (0, (4, 3)), 'k_r')]):
        yy = yl + 28 * k
        arrow(ax, [(X[1], yy + 11), (X[1] + 34, yy + 11)], col, 1.8, ls=ls, size=9, z=12)
        text(ax, X[1] + 46, yy, t[key], 9.4)
    y = bullets(ax, 48, yl + 124, t['notes'], 1704)
    fit_height(fig, ax, footer(ax, y + 4, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 4 ダム・湖沼の水位の区分と但し書き
T4 = {'ja': {
 'a': '(a) 水位の区分(湖沼の縦断の模式)', 'b': '(b) 但し書きの漸増(モード 1・2)',
 'sur': 'サーチャージ水位 $H_{sur}$\n(dam_hsur / HV の最後の点)',
 'tad': '但し書きの開始 $H_{tad}$\n(dam_tadashigaki。省略時は\n$H_{min}$ + 0.9 ($H_{sur} - H_{min}$))',
 'lim': '制限水位 $H_{lim}$ = 床\n(dam_hlim。モード 1・2。省略時は $H_{min}$)',
 'min': '最低水位 $H_{min}$\n(dam_hmin / HV の第 1 点)',
 'H': '今の水位 $H$', 'dead': '死水', 'rel': '放流 → dam_out_cell', 'spill': 'スピル', 'dam': '堤体',
 'bands': ['超えた分を強制スピル(CSV の Qspill)。サーチャージのある湖沼は、どのモードでも',
           'モード 1・2 は放流を運転則の値から流入へ漸増し、サーチャージで流入と同じにする((b))',
           '運転則のとおりに放流する(モード 1: Q0、2: 率・開始流量・上限、3: 水位と放流の関係、4〜6: 時系列・外からの目標)',
           'モード 1・2 は、ここまで下げない(床にいる間は、流入と運転則の値の小さい方を放流)。ほかのモードは $H_{min}$ まで放流する',
           'どのモードも引き落とせない'],
 'xl': '貯水量 $V$', 'yl': '放流 $Q$ (m³/s)', 'qin': '流入 $Q_{in}$ = 1000',
 'm1': 'モード 1(Q0 = 300)', 'm2': 'モード 2(r = 0.4、Qon = 300、Qmax = 600 → 580)',
 'sp': 'スピル', 'vt': '$V(H_{tad})$', 'vs': '$V(H_{sur})$',
 'notes': ['モード 1・2 の放流は、貯水量が但し書きの開始からサーチャージまでの間で、運転則の値から流入へ直線的に近づき、'
           'サーチャージで流入と同じになります。比例するのは貯水量で、水位ではありません(HV 曲線が曲がっていれば、'
           '水位に対しては直線になりません)。',
           '流入が運転則の値より小さいときは漸増しません(運転則の値のまま)。',
           'サーチャージを超える分は、運転則によらず強制スピルになります。モード 3〜6 には但し書きを掛けません。',
           'グラフは流入 1000 m³/s のときの値です。モード 2 は本文の例の設定で、この流入での運転則の値は '
           'min(300 + 0.4 × (1000 − 300), 600) = 580 m³/s です。'],
 'foot': '(a) は模式図(水位の間隔は例)。(b) は式の値。'},
 'en': {
 'a': '(a) Level bands (schematic long section of a lake)', 'b': '(b) Emergency ramp (modes 1 and 2)',
 'sur': 'surcharge level $H_{sur}$\n(dam_hsur / last HV point)',
 'tad': 'emergency-release start $H_{tad}$\n(dam_tadashigaki; default\n$H_{min}$ + 0.9 ($H_{sur} - H_{min}$))',
 'lim': 'restricted level $H_{lim}$ = floor\n(dam_hlim; modes 1, 2; default $H_{min}$)',
 'min': 'minimum level $H_{min}$\n(dam_hmin / first HV point)',
 'H': 'current level $H$', 'dead': 'dead storage', 'rel': 'release → dam_out_cell', 'spill': 'spill',
 'dam': 'dam',
 'bands': ['the excess is spilled (Qspill in the CSV), in every mode of a lake with a surcharge level',
           'modes 1 and 2 raise the release from the rule value towards the inflow, reaching the inflow at the '
           'surcharge level ((b))',
           'release by the operating rule (mode 1: Q0; 2: ratio, start discharge, cap; 3: level–release relation; '
           '4–6: time series, external target)',
           'modes 1 and 2 stop at the floor (on it they release the smaller of the inflow and the rule value); '
           'the other modes go down to $H_{min}$',
           'no mode can draw this'],
 'xl': 'storage $V$', 'yl': 'release $Q$ (m³/s)', 'qin': 'inflow $Q_{in}$ = 1000',
 'm1': 'mode 1 (Q0 = 300)', 'm2': 'mode 2 (r = 0.4, Qon = 300, Qmax = 600 → 580)',
 'sp': 'spill', 'vt': '$V(H_{tad})$', 'vs': '$V(H_{sur})$',
 'notes': ['In modes 1 and 2, the release moves linearly from the rule value towards the inflow while the storage '
           'goes from the emergency-release start to the surcharge level, and equals the inflow at the surcharge level. It is '
           'linear in the storage, not in the level (with a curved HV relation it is not linear in the level).',
           'When the inflow is below the rule value, nothing is added (the rule value stays).',
           'Above the surcharge level the excess is spilled regardless of the rule. Modes 3–6 have no emergency ramp.',
           'The graph is for an inflow of 1000 m³/s. Mode 2 uses the example in the text; its rule value at this '
           'inflow is min(300 + 0.4 × (1000 − 300), 600) = 580 m³/s.'],
 'foot': '(a) is schematic (the spacing of the levels is an example). (b) shows formula values.'}}


def build_levels(lang):
    t = T4[lang]
    fig, ax = canvas(1300)
    text(ax, 48, 30, t['a'], 12, weight='bold')
    ysur, ytad, ylim, ymin, ybot = 150, 250, 410, 505, 555
    yw = 330
    xL0, yL0 = 400, 80                    # 左岸の上端
    xL1 = 640                             # 谷底の左端
    xd0, xd1, xd2, xd3 = 800, 846, 878, 950   # 堤体: 上流の足、天端の左右、下流の足
    bank = lambda y: xL0 + (y - yL0) * (xL1 - xL0) / (ybot - yL0)
    face = lambda y: xd0 + (ybot - y) * (xd1 - xd0) / (ybot - 110)
    # 地盤と水
    ax.add_patch(Polygon([(372, yL0), (xL0, yL0), (xL1, ybot), (xd0, ybot), (xd3, ybot), (1000, ybot),
                          (1000, ybot + 40), (372, ybot + 40)], closed=True, fc=SOIL, ec='none', zorder=1))
    line(ax, [(xL0, yL0), (xL1, ybot), (xd0, ybot)], BED, 1.3, z=5)
    line(ax, [(xd3, ybot), (1000, ybot)], BED, 1.3, z=5)
    ax.add_patch(Polygon([(bank(yw), yw), (face(yw), yw), (xd0, ybot), (xL1, ybot)], closed=True, fc=WATER,
                         ec='none', zorder=2))
    ax.add_patch(Polygon([(bank(ymin), ymin), (face(ymin), ymin), (xd0, ybot), (xL1, ybot)], closed=True,
                         fc='#b5cbe6', ec='none', hatch='////', zorder=2))
    line(ax, [(bank(yw), yw), (face(yw), yw)], BLUE, 1.6, z=6)
    text(ax, bank(yw) + 40, yw - 6, t['H'], 9.6, BLUE, va='bottom')
    text(ax, (xL1 + xd0) / 2, (ymin + ybot) / 2, t['dead'], 9.4, INK, ha='center', va='center',
         bbox=dict(fc='white', ec='none', pad=1.5, alpha=.9))
    ax.add_patch(Polygon([(xd0, ybot), (xd1, 110), (xd2, 110), (xd3, ybot)], closed=True, fc='#bdb6aa',
                         ec=MUTED, lw=1.0, zorder=7))
    text(ax, (xd1 + xd2) / 2 + 8, 300, t['dam'], 9.4, INK, ha='center', va='center', rotation=90)
    # 放流(運転則。堤体を通して下流へ)とスピル(天端を越える)
    yr = (yw + ylim) / 2
    arrow(ax, [(face(yr) - 40, yr), (xd3 + 34, yr)], ORANGE, 2.0, size=10, z=12)
    text(ax, xd3 + 8, yr + 8, t['rel'], 9.0, ORANGE, va='top')
    arrow(ax, [(face(ysur) - 50, ysur - 16), ((xd1 + xd2) / 2, 96), (xd3 + 20, 140)], ORANGE, 1.4,
          ls=(0, (4, 3)), size=9, z=12)
    text(ax, xd3 + 24, 132, t['spill'], 9.0, ORANGE, va='center')
    # 水位の線と名前(左)、区分の説明(右)
    levels = [(ysur, 'sur'), (ytad, 'tad'), (ylim, 'lim'), (ymin, 'min')]
    for y, key in levels:
        line(ax, [(260, y), (face(y), y)], INK, .9, ls=(0, (5, 3)), z=8)
        line(ax, [(xd3 + 4, y), (1040, y)], RULE, .9, ls=(0, (2, 3)), z=3)
        text(ax, 362, y - 4, t[key], 9.0, INK, ha='right', va='bottom')
    bands = [(yL0, ysur), (ysur, ytad), (ytad, ylim), (ylim, ymin), (ymin, ybot)]
    fills = ['#fbe3d6', '#fdf0cf', '#e7f0fb', '#eef3e6', '#e6e3de']
    for (ya, yb), f, s in zip(bands, fills, t['bands']):
        rect(ax, 1044, ya + 2, 708, yb - ya - 4, f, zorder=1)
        mparagraph(ax, 1056, ya + 8, s, 684, 9.2, INK)
    # (b)
    yb0 = 655
    text(ax, 48, yb0, t['b'], 12, weight='bold')
    a = plot_axes(fig, 130, yb0 + 56, 760, 330)
    x = np.linspace(-0.4, 1.35, 400)
    ramp = np.clip(x, 0, 1)
    qin = 1000.0
    q1 = 300 + ramp * (qin - 300)
    q2 = 580 + ramp * (qin - 580)
    a.axvspan(1.0, 1.35, color='#fbe3d6', lw=0)
    a.axhline(qin, color=MUTED, lw=1.2, ls=(0, (5, 3)))
    a.plot(x, q1, color=BLUE, lw=2.2, label=t['m1'])
    a.plot(x, q2, color=ORANGE, lw=2.2, label=t['m2'])
    a.text(-0.38, qin + 15, t['qin'], fontsize=9.2, color=MUTED, va='bottom')
    a.text(1.175, 520, t['sp'], fontsize=9.4, color=ORANGE, ha='center')
    a.set_xticks([0, 1]); a.set_xticklabels([t['vt'], t['vs']], fontsize=10)
    a.set(xlim=(-0.4, 1.35), ylim=(0, 1150))
    style_axes(a, t['xl'], t['yl'])
    a.legend(loc='lower right', bbox_to_anchor=(0.8, 0.02), fontsize=9.0, frameon=True, framealpha=.95,
             edgecolor='none')
    y = bullets(ax, 960, yb0 + 56, t['notes'], 792)
    fit_height(fig, ax, footer(ax, max(y, yb0 + 460) + 4, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 5 一定量放流方式・一定率一定量放流方式
T5 = {'ja': {
 'a': '(a) モード 1 + dam_hlim(一定量放流方式)', 'b': '(b) モード 2 + dam_qon・dam_qmax(一定率一定量放流方式のピークまで)',
 'c': '(c) 三角形の流入に (b) の式を当てはめた例(モード 2。計算結果ではない)',
 'xq': '流入 $Q_{in}$ (m³/s)', 'yq': '放流 $Q$ (m³/s)',
 'above': '床より上', 'floor': '床にいるとき', 'diag': '放流 = 流入',
 'store': '貯める', 'back': '床まで戻す',
 'q0': 'Q0 = 300', 'qon': 'Qon = 300', 'qmax': 'Qmax = 600', 'slope': '傾き r = 0.4',
 'xt': '時刻 (h)', 'yv': '床より上の貯水量\n(10⁶ m³)',
 'in': '流入', 'enc': '放流(ENCflow の式)', 'act': 'ピーク後は一定量(実際の規則)',
 'extra': 'ENCflow が多く貯める分', 'peak': 'ピーク', 'ret': 'Qon で床まで戻す',
 'venc': 'ENCflow の式', 'vact': '実際の規則(流入が一定量を下回るまで)',
 'notes': ['(a)(b) の実線は床(制限水位)より上の放流、破線は床にいる間の放流です(流入と運転則の値の小さい方で、'
           '水位を保ちます)。点線は 放流 = 流入。',
           '流入が運転則の値を超える間は差を貯め、流入が運転則の値を下回ると、床より上ではその値で床まで戻します'
           '(モード 1 は Q0、モード 2 は Qon)。',
           '(c) は三角形の流入(ピーク 900 m³/s)に式を当てはめた例です。ENCflow はピーク後も式のまま放流を下げるので、'
           'ピーク後に一定量(ここでは 540 m³/s)を放流する実際の規則より、塗った分だけ多く貯めます(貯水位が高めに'
           '出ます)。流入がその一定量を下回った後の実際の操作は、ダムごとの規則によります。',
           'モード 2 の値は本文の例(r = 0.4、Qon = 300 m³/s、Qmax = 600 m³/s)、モード 1 の Q0 = 300 m³/s は説明の'
           'ための例です。(c) は、貯水位が但し書きの開始水位に届かない範囲とします。'],
 'foot': '(a)(b) は式の値、(c) は式を当てはめた例(ENCflow の出力ではない)。'},
 'en': {
 'a': '(a) Mode 1 + dam_hlim (constant-release method)',
 'b': '(b) Mode 2 + dam_qon, dam_qmax (constant-ratio method up to the peak)',
 'c': '(c) The formula of (b) applied to a triangular inflow (mode 2; not a model result)',
 'xq': 'inflow $Q_{in}$ (m³/s)', 'yq': 'release $Q$ (m³/s)',
 'above': 'above the floor', 'floor': 'on the floor', 'diag': 'release = inflow',
 'store': 'stored', 'back': 'back to\nthe floor',
 'q0': 'Q0 = 300', 'qon': 'Qon = 300', 'qmax': 'Qmax = 600', 'slope': 'slope r = 0.4',
 'xt': 'time (h)', 'yv': 'storage above\nthe floor (10⁶ m³)',
 'in': 'inflow', 'enc': 'release (ENCflow formula)', 'act': 'constant after the peak (actual rule)',
 'extra': 'extra storage in ENCflow', 'peak': 'peak', 'ret': 'back to the floor with Qon',
 'venc': 'ENCflow formula', 'vact': 'actual rule (until the inflow falls below the constant)',
 'notes': ['In (a) and (b), the solid line is the release above the floor (restricted level) and the dashed line the '
           'release on the floor (the smaller of the inflow and the rule value, which keeps the level). The dotted '
           'line is release = inflow.',
           'While the inflow exceeds the rule value, the difference is stored. When the inflow falls below it, the '
           'release above the floor stays at that value and lowers the lake to the floor (Q0 in mode 1, Qon in '
           'mode 2).',
           '(c) applies the formula to a triangular inflow (peak 900 m³/s). ENCflow keeps lowering the release by the '
           'formula after the peak, so it stores the shaded volume more than the actual rule, which releases a '
           'constant (540 m³/s here) after the peak (the lake level comes out higher). What the actual rule does '
           'after the inflow falls below that constant depends on the dam.',
           'The mode 2 values are those of the example in the text (r = 0.4, Qon = 300 m³/s, Qmax = 600 m³/s); '
           'Q0 = 300 m³/s of mode 1 is an illustrative value. (c) assumes that the level stays below the '
           'emergency-release start level.'],
 'foot': '(a) and (b) show formula values; (c) applies the formula (not an ENCflow output).'}}

R2, QON, QMX, Q0 = 0.4, 300.0, 600.0, 300.0


def rule2(qin):
    """モード 2 + dam_qon・dam_qmax の運転則の値(dam_rate_target)。"""
    return np.where(qin <= QON, QON, np.minimum(QON + R2 * (qin - QON), QMX))


def release_series():
    """三角形の流入に、dam_operate と同じ手順(吸収 → 運転則 → 床で頭打ち)を当てはめる。"""
    dt = 60.0
    t = np.arange(0, 40 * 3600 + dt, dt)
    th = t / 3600
    qin = np.interp(th, [0, 8, 24, 40], [100, 900, 100, 100])
    v, qo, vv = 0.0, np.zeros_like(t), np.zeros_like(t)
    for k in range(len(t)):
        v += qin[k] * dt
        vrel = min(float(rule2(qin[k])) * dt, max(v, 0.0))
        v -= vrel
        qo[k], vv[k] = vrel / dt, v
    return th, qin, qo, vv


def qplot(a, t, x, above, floor):
    a.plot(x, x, color=MUTED, lw=1.0, ls=(0, (1.5, 2.5)))
    a.plot(x, above, color=BLUE, lw=2.4)
    a.plot(x, floor, color=ORANGE, lw=2.0, ls=(0, (5, 3)))
    a.fill_between(x, above, x, where=x >= above, color=BLUE, alpha=.10, lw=0)
    a.fill_between(x, x, above, where=(x < above), color=ORANGE, alpha=.12, lw=0)
    style_axes(a, t['xq'], t['yq'])


def build_release(lang):
    t = T5[lang]
    fig, ax = canvas(1400)
    W, H, Y = 700, 300, 96
    xa, xb = 120, 1000
    text(ax, 48, 30, t['a'], 11.6, weight='bold')
    text(ax, 928, 30, t['b'], 11.6, weight='bold')
    x = np.linspace(0, 1400, 701)
    # (a)
    a = plot_axes(fig, xa, Y, W, H)
    qplot(a, t, x, np.full_like(x, Q0), np.minimum(x, Q0))
    a.text(1380, Q0 + 14, t['q0'], fontsize=9.2, color=BLUE, ha='right', va='bottom')
    a.text(820, 560, t['store'], fontsize=9.4, color=BLUE, ha='center')
    a.text(12, 288, t['back'], fontsize=9.0, color=ORANGE, va='top')
    a.text(730, 700, t['diag'], fontsize=9.0, color=MUTED, rotation=0, ha='right')
    a.set(xlim=(0, 1400), ylim=(0, 800))
    # (b)
    b = plot_axes(fig, xb, Y, W, H)
    ab = rule2(x)
    qplot(b, t, x, ab, np.minimum(x, ab))
    b.axhline(QMX, color=MUTED, lw=.8, ls=(0, (4, 3)))
    b.axvline(QON, color=MUTED, lw=.8, ls=(0, (4, 3)))
    b.text(1380, QMX + 14, t['qmax'], fontsize=9.2, color=BLUE, ha='right', va='bottom')
    b.text(QON + 14, 40, t['qon'], fontsize=9.2, color=MUTED)
    b.text(700, 412, t['slope'], fontsize=9.2, color=BLUE, ha='left', va='top')
    b.text(1000, 700, t['store'], fontsize=9.4, color=BLUE, ha='center')
    b.text(12, 288, t['back'], fontsize=9.0, color=ORANGE, va='top')
    b.text(730, 700, t['diag'], fontsize=9.0, color=MUTED, ha='right')
    b.set(xlim=(0, 1400), ylim=(0, 800))
    # 凡例((a)(b) 共通)
    yl = Y + H + 80
    line(ax, [(xa, yl + 11), (xa + 40, yl + 11)], BLUE, 2.4)
    text(ax, xa + 50, yl, t['above'], 9.4)
    line(ax, [(xa + 260, yl + 11), (xa + 300, yl + 11)], ORANGE, 2.0, ls=(0, (5, 3)))
    text(ax, xa + 310, yl, t['floor'], 9.4)
    line(ax, [(xa + 520, yl + 11), (xa + 560, yl + 11)], MUTED, 1.0, ls=(0, (1.5, 2.5)))
    text(ax, xa + 570, yl, t['diag'], 9.4)
    # (c)
    yc = yl + 56
    text(ax, 48, yc, t['c'], 11.6, weight='bold')
    th, qin, qo, vv = release_series()
    tp, qc = 8.0, float(rule2(np.array(900.0)))           # ピークの時刻と、そのときの放流(540)
    tx = tp + (900 - qc) / 50.0                            # 流入が一定量まで下がる時刻
    c1 = plot_axes(fig, xa, yc + 50, 1100, 300)
    c1.plot(th, qin, color=MUTED, lw=1.6, label=t['in'])
    c1.plot(th, qo, color=BLUE, lw=2.4, label=t['enc'])
    m = (th >= tp) & (th <= tx)
    c1.plot([tp, tx], [qc, qc], color=ORANGE, lw=2.0, ls=(0, (5, 3)), label=t['act'])
    c1.fill_between(th[m], qo[m], qc, color=ORANGE, alpha=.22, lw=0, label=t['extra'])
    c1.annotate(t['ret'], xy=(22, 300), xytext=(25.5, 470), fontsize=9.0, color=BLUE,
                arrowprops=dict(arrowstyle='-', color=MUTED, lw=.7))
    c1.set(xlim=(0, 40), ylim=(0, 1000))
    style_axes(c1, '', t['yq'])
    c1.legend(loc='upper right', fontsize=9.0, frameon=True, framealpha=.95, edgecolor='none')
    c2 = plot_axes(fig, xa, yc + 380, 1100, 170)
    v_act = np.interp(tp, th, vv) + np.cumsum(np.where(m, (qin - qc) * 60.0, 0.0))
    c2.plot(th, vv / 1e6, color=BLUE, lw=2.2, label=t['venc'])
    c2.plot(th[m], v_act[m] / 1e6, color=ORANGE, lw=2.0, ls=(0, (5, 3)), label=t['vact'])
    c2.set(xlim=(0, 40), ylim=(0, 1.5 * vv.max() / 1e6))
    style_axes(c2, t['xt'], t['yv'])
    c2.legend(loc='upper right', ncol=2, fontsize=9.0, frameon=True, framealpha=.95, edgecolor='none')
    y = bullets(ax, 1290, yc + 50, t['notes'], 462, size=9.2)
    fit_height(fig, ax, footer(ax, max(y, yc + 620) + 4, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 7 川の立体交差の配置
T7 = {'ja': {
 'a': '(a) 正しい配置', 'b': '(b) 悪い例: 直に接する', 'c': '(c) 悪い例: 斜めに接する',
 'X': '川 X', 'Y': '川 Y', 'A': 'A', 'B': 'B', 'sep': '仕切り', 'culv': 'カルバート',
 'mix': '混ざる', 'corner': '角で接する',
 'k_x': '川 X(交差点を占める。格子で流れを解く)', 'k_y': '川 Y(カルバートでくぐる)',
 'k_ab': 'A・B(culv_in_cell・culv_out_cell のセル群)', 'k_rep': '代表セル(セル群の先頭。この水位で流量を決める)',
 'k_sep': '仕切り(河道でないセル。地盤か堤防を想定の水位より高く)', 'k_l': '陸(河道でないセル)',
 'k_c': 'カルバート(途中のセルを通らずに A から B へ移す)', 'k_m': '2 本の川の水が混ざるつながり',
 'notes': ['カルバートは A のセル群から Q·Δt を等分して抜き(各セルにある水まで)、実際に抜けた体積を B のセル群に'
           '等分して足します。途中のセルには水が入らず、運動量は運びません。1 ステップに運ぶ量は、A と B の代表セルの'
           '水位差の半分を埋める量までです(B のほうが高ければ逆向きに流れます)。',
           '河道の堤防の仮想壁面は、河道のセルと河道でないセルの間(斜めを含む)にしか立たず、河道のセル同士の辺には'
           '立ちません。(b) のように直に接すると、2 本の川がつながります(検定 test/crossing の悪い例 touch)。',
           '(c) 斜めに交わる川では、列ごとに 1 セルずつ仕切っても、A・B のセルが X のセルと角で接し、対角リンクで水が'
           '混ざります。A・B のどのセルの 8 近傍にも X のセルが入らないように、仕切りを厚くします。斜めだけで接する'
           '配置は、検定では確かめていません。',
           'B のセル群は川の幅いっぱいにとり、計画流量級の流量を 1 セルに入れないようにします(受け側の点源が大きすぎると'
           '計算が発散することがあります)。'],
 'foot': '模式図(セルの数・川の幅は例)。'},
 'en': {
 'a': '(a) Correct layout', 'b': '(b) Wrong: direct contact', 'c': '(c) Wrong: corner contact',
 'X': 'river X', 'Y': 'river Y', 'A': 'A', 'B': 'B', 'sep': 'separator', 'culv': 'culvert',
 'mix': 'mixing', 'corner': 'corner contact',
 'k_x': 'river X (holds the crossing; its flow is solved on the grid)', 'k_y': 'river Y (passes under by the culvert)',
 'k_ab': 'A and B (cells of culv_in_cell and culv_out_cell)',
 'k_rep': 'representative cell (first of the set; its level sets the discharge)',
 'k_sep': 'separator (non-channel cells; ground or levee above the expected levels)',
 'k_l': 'land (non-channel cells)', 'k_c': 'culvert (moves water from A to B without the cells between)',
 'k_m': 'connection that mixes the two rivers',
 'notes': ['The culvert takes Q·Δt from the cells of A in equal shares (at most the water in each cell) and adds the '
           'volume actually taken to the cells of B in equal shares. The cells between receive no water, and no '
           'momentum is carried. The volume per step is limited to what fills half of the level difference between '
           'the representative cells of A and B (the flow reverses when B is higher).',
           'The virtual levee walls of the channel model stand only between channel and non-channel cells (diagonals '
           'included), never on edges between two channel cells. With direct contact, as in (b), the two rivers are '
           'connected (the wrong layout touch of test/crossing).',
           '(c) Where the rivers cross obliquely, a separator of one cell per column still lets the cells of A and B '
           'touch cells of X at a corner, and the diagonal links mix the water. Thicken the separator so that no cell '
           'of X is among the 8 neighbours of any cell of A or B. Layouts that touch only at corners are not '
           'covered by the test.',
           'Spread B across the full width of the river so that a design-scale discharge does not enter a single cell '
           '(too strong a point source on the receiving side can make the run diverge).'],
 'foot': 'Schematic (numbers of cells and river widths are examples).'}}

NR7, NC7, D7 = 12, 11, 42


def cross_grid(ax, x0, y0, kind):
    """(r, c) → 種別 'X','Y','A','B','S','L' の辞書と、A・B の代表セルを返して描く。"""
    k = {}
    for r in range(NR7):
        for c in range(NC7):
            k[(r, c)] = 'L'
    if kind in ('a', 'b'):
        xr = (5, 6)
        for c in range(NC7):
            for r in xr:
                k[(r, c)] = 'X'
        ya = 3 if kind == 'a' else 4
        yb = 8 if kind == 'a' else 7
        for c in (4, 5, 6):
            for r in range(0, ya + 1):
                k[(r, c)] = 'Y'
            for r in range(yb, NR7):
                k[(r, c)] = 'Y'
            k[(ya, c)] = 'A'; k[(yb, c)] = 'B'
        if kind == 'a':
            for c in range(3, 8):
                k[(4, c)] = 'S'; k[(7, c)] = 'S'
        ra, rb = (ya, 5), (yb, 5)
    else:
        for r in range(NR7):
            for c in range(NC7):
                if r + c in (11, 12):
                    k[(r, c)] = 'X'
        for c, top, bot in ((4, 5, 10), (5, 4, 9), (6, 3, 8)):
            for r in range(0, top + 1):
                k[(r, c)] = 'Y'
            for r in range(bot, NR7):
                k[(r, c)] = 'Y'
            k[(top, c)] = 'A'; k[(bot, c)] = 'B'
            k[(top + 1, c)] = 'S'; k[(bot - 1, c)] = 'S'
        ra, rb = (4, 5), (9, 5)
    fill = {'X': RIVX, 'Y': WATER, 'A': WATER, 'B': WATER, 'S': SEP, 'L': LAND}
    for (r, c), v in k.items():
        rect(ax, x0 + c * D7, y0 + r * D7, D7, D7, fill[v], 'white', 1.0, zorder=1)
    for (r, c), v in k.items():
        if v in 'AB':
            rect(ax, x0 + c * D7 + 1.5, y0 + r * D7 + 1.5, D7 - 3, D7 - 3, 'none', INK, 1.8, zorder=3)
    rect(ax, x0, y0, NC7 * D7, NR7 * D7, 'none', MUTED, 1.0, zorder=4)
    return k, ra, rb


def cxy(x0, y0, r, c):
    return x0 + (c + .5) * D7, y0 + (r + .5) * D7


def culvert_arc(ax, x0, y0, ra, rb):
    p, q = cxy(x0, y0, *ra), cxy(x0, y0, *rb)
    bulge = 3.4 * D7
    path = MPath([p, (p[0] + bulge, p[1] + D7), (q[0] + bulge, q[1] - D7), q],
                [MPath.MOVETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4])
    arrow(ax, path, BLUE, 1.8, ls=(0, (5, 3)), size=11, z=12)
    for pt in (p, q):
        ax.plot(*pt, 'o', ms=6.5, color=INK, zorder=14)


def mix_link(ax, x0, y0, a, b):
    p, q = cxy(x0, y0, *a), cxy(x0, y0, *b)
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle='<->', mutation_scale=10, color=BAD, lw=2.0,
                                 shrinkA=4, shrinkB=4, zorder=13))


def build_crossing(lang):
    t = T7[lang]
    fig, ax = canvas(1100)
    X = [70, 650, 1230]
    Y0 = 84
    for k, key in enumerate('abc'):
        text(ax, X[k] - 22, 30, t[key], 11.6, weight='bold')
    halo = dict(fc='white', ec='none', pad=1.2, alpha=.85)
    for k, kind in enumerate('abc'):
        x0 = X[k]
        cells, ra, rb = cross_grid(ax, x0, Y0, kind)
        culvert_arc(ax, x0, Y0, ra, rb)
        text(ax, x0 + 6, Y0 + 6, t['Y'], 9.2, BLUE, bbox=halo)
        xx, yx = (x0 + 6, Y0 + 5 * D7 + 6) if kind != 'c' else (x0 + 7 * D7 + 4, Y0 + 1 * D7 + 6)
        text(ax, xx, yx, t['X'], 9.2, INK, bbox=halo)
        la = [rc for rc, v in cells.items() if v == 'A']; lb = [rc for rc, v in cells.items() if v == 'B']
        for lab, grp in ((t['A'], la), (t['B'], lb)):
            r0, c0 = min(grp, key=lambda rc: (rc[1], rc[0]))
            text(ax, x0 + c0 * D7 - 7, Y0 + (r0 + .5) * D7, lab, 10.6, INK, ha='right', va='center',
                 weight='bold', bbox=halo)
        pc = cxy(x0, Y0, (ra[0] + rb[0]) / 2, ra[1])
        text(ax, pc[0] + 3.0 * D7, pc[1], t['culv'], 9.0, BLUE, va='center', bbox=halo)
        if kind == 'a':
            for rs in (4, 7):
                text(ax, x0 + 3 * D7 - 7, Y0 + (rs + .5) * D7, t['sep'], 8.8, INK, ha='right', va='center',
                     bbox=halo)
        if kind == 'b':
            for a_, b_ in (((4, 4), (5, 4)), ((7, 6), (6, 6))):
                mix_link(ax, x0, Y0, a_, b_)
            pm = cxy(x0, Y0, 4, 2)
            text(ax, pm[0], pm[1] - 4, t['mix'], 9.4, BAD, ha='center', va='center', weight='bold', bbox=halo)
        if kind == 'c':
            for a_, b_ in (((5, 4), (6, 5)), ((4, 5), (5, 6)), ((3, 6), (4, 7)),
                           ((10, 4), (9, 3)), ((9, 5), (8, 4)), ((8, 6), (7, 5))):
                mix_link(ax, x0, Y0, a_, b_)
            pm = cxy(x0, Y0, 6, 1.5)
            text(ax, pm[0], pm[1], t['corner'], 9.4, BAD, ha='center', va='center', weight='bold', bbox=halo)
    # 凡例
    yl = Y0 + NR7 * D7 + 24
    xl2 = 860
    swatch(ax, 48, yl, RIVX, t['k_x'])
    swatch(ax, 48, yl + 28, WATER, t['k_y'])
    rect(ax, 48, yl + 58, 26, 16, WATER, INK, 1.8, zorder=5)
    text(ax, 84, yl + 56, t['k_ab'], 9.4)
    ax.plot(61, yl + 95, 'o', ms=6.5, color=INK, zorder=6)
    text(ax, 84, yl + 84, t['k_rep'], 9.4)
    swatch(ax, xl2, yl, SEP, t['k_sep'])
    swatch(ax, xl2, yl + 28, LAND, t['k_l'], MUTED, lw=.6)
    arrow(ax, [(xl2, yl + 67), (xl2 + 30, yl + 67)], BLUE, 1.8, ls=(0, (5, 3)), size=10, z=12)
    text(ax, xl2 + 40, yl + 56, t['k_c'], 9.4)
    ax.add_patch(FancyArrowPatch((xl2, yl + 95), (xl2 + 30, yl + 95), arrowstyle='<->', mutation_scale=10,
                                 color=BAD, lw=2.0, shrinkA=0, shrinkB=0, zorder=12))
    text(ax, xl2 + 40, yl + 84, t['k_m'], 9.4)
    y = bullets(ax, 48, yl + 126, t['notes'], 1704)
    fit_height(fig, ax, footer(ax, y + 4, t['foot']))
    return fig

def draw(lang):
    out = []
    with drawing_style():
        out.append(export(build_rules(lang), 'structure_rules', lang))
        out.append(export(build_capture(lang), 'structure_capture', lang))
        out.append(export(build_levels(lang), 'structure_levels', lang))
        out.append(export(build_release(lang), 'structure_release', lang))
        out.append(export(build_crossing(lang), 'structure_crossing', lang))
    return out[-1]
