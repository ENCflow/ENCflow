"""高い地盤へ登るエッジ水深の頭打ち(docs/users_guide/dry_head_cap.md)の図。

Regenerate only this page with make_guide_figs.py dry_head_cap.

図 1(dry_head_cap_rule): 3・4 の規則の 4 枚組。(a) 登る辺の縦断と、式の量(σ・v_h・上限)、(b) 送り手へ同じ線に
沿って入ってくる流れの速さ u_a、(c) 受け手が乾いているときの上限と送り手の水位の関係(3・4 と、1・2 の閉じた辺)、
(d) 射流の v_a(同じ流量の比エネルギー)。(a)(c)(d) の数値は形を見せるための例で、軸に目盛りの数字を置かない。
(c) の 1・2 が開く所と跳ね上がりは模式(時間刻みに依る。test/bankspill の結果の図が実測)。

図 2(dry_head_cap_stair): 4 が u_a を止める仕組み。格子に斜めの 1 セル幅の階段状の河道(test/stairbank の構成 zs。
東と北東の連結が交互に並ぶ)で、(a) 平面、(b) 送り手 s での速さ、(c) 線に沿った縦断。数値は本文 §4.1 と
developer.md §112.11 のもの(2,000 m³/s・Δx 50 m・水深 6.6 m: 河道の流速 U = 6.1 m/s、速度水頭 1.9 m。3 の u_a =
1.41U は射流の側で v_a = 3/2 h_c − h_s = 3.7 m、4 の u_a = 1.06U は常流で 2.1 m)。セルの平均流量 (M, N) は、
入る対角の連結と出る軸の連結が同じ流量 Q を運ぶとき (Q/Δ, Q/2Δ)(m_swflow_enc の w8mx・w8my の合成。
振り替えの係数は打ち消し合う)なので、平均流速は (U, U/2)。データ不要。
"""
import re
import matplotlib as mpl
from matplotlib.font_manager import FontProperties
from _terms import *

LAND, CHAN, WALL = '#e4d9c8', '#b7d1f1', '#c9bfae'
BAND = '#efede8'


def rows(ax, x, y, items, size=9.6, step=29):
    """(文字列, 色) を 1 行ずつ置く(数式を含むので折り返さない)。次の行の y を返す。"""
    for s, col in items:
        text(ax, x, y, s, size, color=col)
        y += step
    return y


OPEN, CLOSE = '(「『[“', '。、,.)」』]):;”'


def mwrap(ax, s, width, size=9.6):
    """折り返し(_schematic.wrap と同じ考え方)。$…$ の数式は切らず、閉じ括弧・句読点で行を始めず、開き括弧で行を
    終えない。明示した改行は保つ。"""
    renderer = ax.figure.canvas.get_renderer()
    px = abs(ax.transData.transform((width, 0))[0] - ax.transData.transform((0, 0))[0])
    fp = FontProperties(family=mpl.rcParams['font.family'], size=size)

    def wide(t):
        n = t.count('$')
        return renderer.get_text_width_height_descent(t, fp, n >= 2 and n % 2 == 0)[0] > px
    out = []
    for para in s.split('\n'):
        tokens = re.findall(r"\$[^$]*\$|[0-9]+(?:[.,][0-9]+)*(?:\u00a0[A-Za-z³²/]+)?|[A-Za-z_][A-Za-z0-9_']*|[ \t]+|.",
                            para)
        line = ''
        for tok in tokens:
            if line.strip() and tok not in CLOSE and wide(line + tok):
                carry = ''
                if line[-1] in OPEN:
                    carry, line = line[-1], line[:-1]
                out.append(line.rstrip())
                line = carry + tok.lstrip()
            else:
                line += tok
        out.append(line.rstrip())
    return '\n'.join(out)


def mparagraph(ax, x, y, s, width, size=9.6, color=INK, gap=0.12):
    """mwrap で折り返した段落を置き、その下端の y を返す(_schematic.paragraph と同じ返り値)。"""
    a = text(ax, x, y, mwrap(ax, s, width, size), size, color=color)
    ax.figure.canvas.draw()
    bb = a.get_window_extent(ax.figure.canvas.get_renderer())
    return ax.transData.inverted().transform((bb.x0, bb.y0))[1] - gap


def legend_lines(ax, x, y, items, size=9.4, step=30):
    """(色, 線種, 太さ, 名前) の凡例を 1 行ずつ置く(グラフの外。キャンバスの座標)。次の行の y を返す。"""
    for color, ls, lw, label in items:
        line(ax, [(x, y + 11), (x + 44, y + 11)], color, lw, ls=ls)
        text(ax, x + 56, y, label, size, color=INK)
        y += step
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


T = {'ja': {
 'a': '(a) 登る辺のエッジ水深の上限(縦断)',
 'b': '(b) 送り手へ同じ線に沿って入ってくる流れ(平面)',
 'c': '(c) 上限と送り手の水位(受け手が乾いているとき)',
 'd': '(d) 射流の $v_a$(同じ流量の比エネルギー)',
 # (a)
 'sender': '送り手 s', 'receiver': '受け手 r(乾いている)',
 'eta': r'水位 $\eta_s$', 'energy': r'エネルギー水頭 $\eta_s + v_h$',
 'zr': r'地盤 $z_r$', 'zs': r'地盤 $z_s$', 'flow': '流れ',
 'sigma': r'$\sigma = \eta_s - z_r$' + '\n(負: 水位は地盤に\n届いていない)',
 'cap': r'上限 $\sigma + v_h$', 'nocap': '頭打ちなしの\nエッジ水深\n' + r'$(h_s + h_r)/2$',
 'notes_a': ['圧力項は、水面より高い地盤へ登る流れを止める向きに働くが、移流項(入ってくる流れの運動量)が勝つと、'
             '水位が地盤に届いていなくても水が登る(灰の厚さで運ぶ)。',
             '頭打ちは、エッジ水深を、送り手のエネルギー水頭が受け手の地盤を越える分(橙)までにする。'],
 # (b)
 'cell_a': 'a(上流)', 'cell_s': 's(送り手)', 'cell_r': 'r(受け手)', 'line_k': '線 k',
 'higher': '高い地盤', 'qa': r'$q_a$', 'un': r'$u_n$',
 'rows_b': [(r'$q_a$: 1 つ上流の辺(a → s)の単位幅流量', BLUE),
            (r'$u_a = q_a / h_s$: 送り手へ入ってくる流れの速さ', BLUE),
            (r'$v_a = u_a^2/2g$(常流 $u_a^2 \leq g\,h_s$)', BLUE),
            (r'$v_a = \frac{3}{2}h_c - h_s$(射流。$h_c$ は同じ流量の限界水深。(d))', BLUE),
            (r'$u_n$: この辺(s → r)の流速', ORANGE),
            (r'$v_h = \max(u_n^2/2g,\ v_a)$', INK)],
 'notes_b': ['1・2 は $u_n$ だけを使う。頭打ちで閉じた辺の $u_n$ は、毎ステップ 0 に戻る。',
             '3・4 の $v_a$ は、辺が閉じていても値を持つ。4 は $u_a$ を、送り手のセルの平均流速の辺の向きの成分で'
             '上から止める(図 2)。線 k は軸でも対角でもよい。'],
 # (c)
 'cx': r'送り手の水位 − 受け手の地盤  $\sigma = \eta_s - z_r$', 'cy': 'エッジ水深の上限',
 'l34': r'3・4: $\max(\sigma + v_a,\ 0)$', 'l12': r'1・2 の閉じた辺($u_n = 0$): $\max(\sigma,\ 0)$',
 'e_reach': 'エネルギー水頭が\n地盤に届く', 'w_reach': '水位が地盤に\n届く',
 'band': '1・2 が\n開く所\n(時間刻み\nに依る)', 'jump': '開くと $u_n$ が増え、\n水が一度に入る',
 # (d)
 'dx': r'比エネルギー  $h + q^2/2gh^2$', 'dy': r'水深 $h$',
 'curve': '同じ流量 q', 'eh': '速度水頭 0 の線',
 'ec': r'$\frac{3}{2}h_c$(限界流)',
 'sub': '常流の送り手', 'sup': '射流の送り手',
 'va_sub': r'$v_a = u_a^2/2g$', 'va_sup': r'$v_a = \frac{3}{2}h_c - h_s$', 'not': '数えない',
 'note_d': '射流では、水深が少し減ると速度水頭が大きく増える(勾配 $1 - Fr^2 < 0$)。'
           '$\\frac{3}{2}h_c$ は流量だけで決まり、送り手の水深に依らない。',
}, 'en': {
 'a': '(a) Upper limit of the edge depth on a climbing edge (section)',
 'b': '(b) Flow entering the sender along the same line (plan)',
 'c': '(c) Upper limit and the sender\'s water level (dry receiver)',
 'd': '(d) $v_a$ of a supercritical flow (specific energy)',
 'sender': 'sender s', 'receiver': 'receiver r (dry)',
 'eta': r'water level $\eta_s$', 'energy': r'energy head $\eta_s + v_h$',
 'zr': r'ground $z_r$', 'zs': r'ground $z_s$', 'flow': 'flow',
 'sigma': r'$\sigma = \eta_s - z_r$' + '\n(negative: the water\nlevel is below\nthe ground)',
 'cap': r'limit $\sigma + v_h$', 'nocap': 'edge depth\nwithout the cap\n' + r'$(h_s + h_r)/2$',
 'notes_a': ['The pressure term acts against flow climbing onto ground above the water surface, but when the advection '
             'term (the momentum of the incoming flow) wins, water climbs even with the water level below the ground '
             '(carried with the grey thickness).',
             'The cap limits the edge depth to the part of the sender\'s energy head above the receiver\'s ground (orange).'],
 'cell_a': 'a (upstream)', 'cell_s': 's (sender)', 'cell_r': 'r (receiver)', 'line_k': 'line k',
 'higher': 'higher ground', 'qa': r'$q_a$', 'un': r'$u_n$',
 'rows_b': [(r'$q_a$: unit-width discharge of the edge one step upstream (a → s)', BLUE),
            (r'$u_a = q_a / h_s$: speed of the flow entering the sender', BLUE),
            (r'$v_a = u_a^2/2g$ (subcritical, $u_a^2 \leq g\,h_s$)', BLUE),
            (r'$v_a = \frac{3}{2}h_c - h_s$ (supercritical; $h_c$: critical depth of the same discharge; (d))', BLUE),
            (r'$u_n$: velocity of this edge (s → r)', ORANGE),
            (r'$v_h = \max(u_n^2/2g,\ v_a)$', INK)],
 'notes_b': ['Values 1 and 2 use only $u_n$. On an edge closed by the cap, $u_n$ returns to 0 every step.',
             'The $v_a$ of 3 and 4 has a value even while the edge is closed. Value 4 caps $u_a$ by the component of '
             'the sender cell\'s mean velocity in the edge direction (Figure 2). Line k may be an axis or a diagonal.'],
 'cx': r'sender water level − receiver ground,  $\sigma = \eta_s - z_r$', 'cy': 'upper limit of the edge depth',
 'l34': r'3, 4: $\max(\sigma + v_a,\ 0)$', 'l12': r'1, 2 on a closed edge ($u_n = 0$): $\max(\sigma,\ 0)$',
 'e_reach': 'energy head\nreaches the ground', 'w_reach': 'water level\nreaches\nthe ground',
 'band': 'where\n1 and 2\nopen\n(depends\non Δt)', 'jump': 'once open, $u_n$ grows\nand water enters at once',
 'dx': r'specific energy,  $h + q^2/2gh^2$', 'dy': r'depth $h$',
 'curve': 'same discharge q', 'eh': 'zero velocity head',
 'ec': r'$\frac{3}{2}h_c$ (critical flow)',
 'sub': 'subcritical sender', 'sup': 'supercritical sender',
 'va_sub': r'$v_a = u_a^2/2g$', 'va_sup': r'$v_a = \frac{3}{2}h_c - h_s$', 'not': 'not counted',
 'note_d': 'In a supercritical flow, a small drop in depth raises the velocity head a lot (slope $1 - Fr^2 < 0$). '
           '$\\frac{3}{2}h_c$ depends only on the discharge, not on the sender\'s depth.',
}}


def vdim(ax, x, y0, y1, color, lw=1.4):
    """縦の寸法線(両矢印)。"""
    ax.add_patch(FancyArrowPatch((x, y0), (x, y1), arrowstyle='<->', mutation_scale=10, color=color, lw=lw,
                                 shrinkA=0, shrinkB=0, zorder=12))


def section(ax, t, x0):
    """(a) 登る辺の縦断。1 m = 100 px。送り手の水深 3.0 m、受け手の地盤 3.6 m、v_h = 1.0 m(上限 0.4 m)。"""
    Y = lambda z: 660 - 100 * z
    xs0, xe, xr1 = x0 + 70, x0 + 420, x0 + 770        # s の左端、辺(段)、r の右端
    hs, zr, vh = 3.0, 3.6, 1.0
    E = hs + vh
    # 地盤と水
    ax.add_patch(Polygon([(x0 + 20, Y(0)), (xe, Y(0)), (xe, Y(zr)), (xr1 + 30, Y(zr)), (xr1 + 30, 710),
                          (x0 + 20, 710)], closed=True, fc=SOIL, ec='none', zorder=1))
    line(ax, [(x0 + 20, Y(0)), (xe, Y(0)), (xe, Y(zr)), (xr1 + 30, Y(zr))], BED, 1.6, z=5)
    rect(ax, x0 + 20, Y(hs), xe - x0 - 20, Y(0) - Y(hs), WATER, zorder=2)
    line(ax, [(x0 + 20, Y(hs)), (xe, Y(hs))], BLUE, 1.6, z=6)
    line(ax, [(xe, Y(hs)), (xr1 - 40, Y(hs))], BLUE, 1.0, ls=(0, (2, 3)), z=6)   # 水位を r へ延ばす(比べるため)
    # セルの境と名前
    for x in (xs0, xe, xr1):
        line(ax, [(x, 132), (x, 710)], MUTED, .8, ls=(0, (4, 4)), z=3)
    text(ax, (xs0 + xe) / 2, 116, t['sender'], 11.5, ha='center', va='bottom', weight='bold')
    text(ax, (xe + xr1) / 2, 116, t['receiver'], 11.5, ha='center', va='bottom', weight='bold')
    # エネルギー水頭
    line(ax, [(x0 + 20, Y(E)), (xr1 - 40, Y(E))], INK, 1.3, ls=(0, (6, 4)), z=7)
    text(ax, xs0 + 10, Y(E) - 6, t['energy'], 10.5, va='bottom')
    text(ax, xs0 + 10, Y(hs) + 8, t['eta'], 10.5, color=BLUE)
    text(ax, xr1 - 8, Y(zr) + 8, t['zr'], 10.5, color=BED, ha='right', va='top')
    text(ax, xs0 + 10, Y(0) + 8, t['zs'], 10.5, color=BED)
    arrow(ax, [(x0 + 110, Y(1.3)), (xe - 90, Y(1.3))], BLUE, 2.2, size=13)
    text(ax, x0 + 180, Y(1.3) - 10, t['flow'], 10.5, color=BLUE, va='bottom')
    vdim(ax, xe - 30, Y(0), Y(hs), BLUE)
    text(ax, xe - 40, Y(hs / 2), '$h_s$', 11, color=BLUE, ha='right', va='center')
    vdim(ax, xe - 30, Y(hs), Y(E), BLUE)
    text(ax, xe - 40, Y(hs + vh / 2), '$v_h$', 11, color=BLUE, ha='right', va='center')
    # 頭打ちなし(灰の破線)と上限(橙)のエッジ水深。受け手の地盤の上に、辺から r へ向かって描く
    rect(ax, xe, Y(zr + 1.5), 120, 150, 'none', MUTED, 1.2, ls=(0, (3, 3)), zorder=8, hatch='///')
    rect(ax, xe, Y(E), 120, Y(zr) - Y(E), '#fbe3d6', ORANGE, 1.8, zorder=9)
    text(ax, xe + 130, Y(zr + 1.5) + 2, t['nocap'], 10, color=MUTED)
    vdim(ax, xe + 136 + 4, Y(zr), Y(E), ORANGE, 1.8)
    text(ax, xe + 152, Y(E) + 6, t['cap'], 11, color=ORANGE, va='top')
    # σ(負)。r の地盤の中に、水位の延長から地盤までを描く
    vdim(ax, xr1 - 110, Y(hs), Y(zr), INK, 1.2)
    text(ax, xr1 - 122, Y(hs) + 10, t['sigma'], 10, ha='right')


def plan_line(ax, t, x0, y0, d):
    """(b) 線 k に沿う 3 つのセル a → s → r(平面)。"""
    for i, fill in enumerate([CHAN, CHAN, LAND]):
        rect(ax, x0 + i * d, y0, d, d, fill)
    grid(ax, x0, y0, 3, 1, d)
    cy = y0 + d / 2
    line(ax, [(x0 - 20, cy), (x0 + 3 * d + 30, cy)], MUTED, .9, ls=':', z=4)
    text(ax, x0 + 3 * d + 36, cy, t['line_k'], 10, color=MUTED, va='center')
    for i, key in enumerate(['cell_a', 'cell_s', 'cell_r']):
        text(ax, x0 + i * d + 10, y0 + 10, t[key], 11, weight='bold')
        dot(ax, (x0 + (i + .5) * d, cy))
    text(ax, x0 + 2.5 * d, y0 + d - 12, t['higher'], 9.5, color=BED, ha='center', va='bottom')
    arrow(ax, [(x0 + .5 * d + 14, cy + 34), (x0 + 1.5 * d - 18, cy + 34)], BLUE, 3.0, size=15)
    edge(ax, (x0 + d, cy), BLUE)
    text(ax, x0 + d, cy + 44, t['qa'], 12, color=BLUE, ha='center')
    arrow(ax, [(x0 + 1.5 * d + 14, cy - 30), (x0 + 2.5 * d - 18, cy - 30)], ORANGE, 1.8, ls=(0, (4, 3)), size=12)
    edge(ax, (x0 + 2 * d, cy), ORANGE)
    text(ax, x0 + 2 * d, cy - 62, t['un'], 12, color=ORANGE, ha='center')


def rule_graph(ax, t):
    """(c) 上限と σ(v_a = 1 の例。目盛りは記号だけ)。"""
    s = np.linspace(-2.3, 1.6, 400)
    ax.axvspan(-0.5, 0.0, color=BAND, zorder=0)
    ax.plot(s, np.maximum(s, 0.0), '--', color=MUTED, lw=1.8, zorder=3)
    ax.plot(s, np.maximum(s + 1.0, 0.0), '-', color=ORANGE, lw=2.4, zorder=4)
    for x in (-1.0, 0.0):
        ax.axvline(x, color=RULE, lw=1.0, ls=':', zorder=1)
    ax.annotate('', xy=(-0.18, 0.80), xytext=(-0.18, 0.03),
                arrowprops=dict(arrowstyle='-|>', color=MUTED, lw=1.2, ls=(0, (2, 2)), mutation_scale=11), zorder=5)
    ax.text(-0.25, 0.86, t['jump'], fontsize=9.2, color=MUTED, va='bottom', ha='right')
    ax.text(-0.25, 2.62, t['band'], fontsize=8.8, color=MUTED, ha='center', va='top')
    ax.text(-1.05, 2.62, t['e_reach'], fontsize=9.2, color=INK, ha='right', va='top')
    ax.text(0.05, 2.62, t['w_reach'], fontsize=9.2, color=INK, ha='left', va='top')
    ax.set(xlim=(-2.3, 1.6), ylim=(0, 2.7))
    ax.set_xticks([-1.0, 0.0], [r'$-v_a$', '0'])
    ax.set_yticks([0.0, 1.0], ['0', r'$v_a$'])
    ax.set_xlabel(t['cx'], fontsize=10)
    ax.set_ylabel(t['cy'], fontsize=10)


def energy_graph(ax, t):
    """(d) 比エネルギー図(q = 10 m²/s の例。目盛りは記号だけ)。"""
    g, q = 9.81, 10.0
    hc = (q * q / g) ** (1.0 / 3.0)
    ec = 1.5 * hc
    sp = lambda h: h + q * q / (2 * g * h * h)
    h = np.linspace(0.95, 6.0, 400)
    ax.plot(sp(h), h, '-', color=INK, lw=1.8, zorder=3)
    ax.plot([0, 6.0], [0, 6.0], ':', color=MUTED, lw=1.0, zorder=2)
    ax.axvline(ec, color=MUTED, lw=1.0, ls=(0, (5, 4)), zorder=1)
    ax.axhline(hc, color=RULE, lw=1.0, ls=':', zorder=1)
    ax.text(sp(4.8) + 0.15, 4.8, t['curve'], fontsize=9.2, color=INK, va='center')
    ax.text(1.8, 1.92, t['eh'], fontsize=9, color=MUTED, rotation=35, rotation_mode='anchor', ha='left', va='bottom')
    ax.text(ec + 0.06, 5.9, t['ec'], fontsize=9.2, color=MUTED, va='top')
    # 常流の送り手 A
    ha_ = 4.0
    ax.annotate('', xy=(sp(ha_), ha_), xytext=(ha_, ha_),
                arrowprops=dict(arrowstyle='<->', color=BLUE, lw=1.6, mutation_scale=10, shrinkA=0, shrinkB=0))
    ax.plot([sp(ha_)], [ha_], 'o', color=INK, ms=5, zorder=5)
    ax.text(sp(ha_) + 0.12, ha_, t['sub'] + '  ' + t['va_sub'], fontsize=9.2, color=BLUE, va='center')
    # 射流の送り手 B: 限界流の比エネルギーまでを数え(青)、その先は数えない(灰)
    hb = 1.2
    ax.annotate('', xy=(ec, hb), xytext=(hb, hb),
                arrowprops=dict(arrowstyle='<->', color=BLUE, lw=1.8, mutation_scale=10, shrinkA=0, shrinkB=0))
    ax.plot([ec, sp(hb)], [hb, hb], '--', color=MUTED, lw=1.4, zorder=4)
    ax.plot([sp(hb)], [hb], 'o', color=INK, ms=5, zorder=5)
    ax.text((hb + ec) / 2, hb + 0.14, t['va_sup'], fontsize=9.2, color=BLUE, ha='center', va='bottom')
    ax.text((ec + sp(hb)) / 2, hb - 0.14, t['not'], fontsize=9.2, color=MUTED, ha='center', va='top')
    ax.text(sp(hb) + 0.1, hb - 0.5, t['sup'], fontsize=9.2, color=INK, ha='left', va='top')
    ax.set(xlim=(0, 7.0), ylim=(0, 6.2))
    ax.set_xticks([ec], [r'$\frac{3}{2}h_c$'])
    ax.set_yticks([hc], [r'$h_c$'])
    ax.set_xlabel(t['dx'], fontsize=10)
    ax.set_ylabel(t['dy'], fontsize=10)


def build_rule(lang):
    t = T[lang]
    fig, ax = canvas(1520)
    text(ax, 48, 30, t['a'], 12.5, weight='bold')
    text(ax, 960, 30, t['b'], 12.5, weight='bold')
    section(ax, t, 48)
    y = 732
    for s in t['notes_a']:
        y = mparagraph(ax, 48, y, s, 840, 9.6, MUTED) + 10
    plan_line(ax, t, 990, 120, 200)
    yb = rows(ax, 976, 360, t['rows_b'], 10, 34) + 10
    for s in t['notes_b']:
        yb = mparagraph(ax, 976, yb, s, 776, 9.6, MUTED) + 10
    top = max(y, yb) + 40
    line(ax, [(48, top - 20), (1752, top - 20)], RULE, .9)
    text(ax, 48, top, t['c'], 12.5, weight='bold')
    text(ax, 960, top, t['d'], 12.5, weight='bold')
    rule_graph(plot_axes(fig, 130, top + 70, 720, 440), t)
    legend_lines(ax, 130, top + 584, [(ORANGE, '-', 2.4, t['l34']), (MUTED, '--', 1.8, t['l12'])])
    energy_graph(plot_axes(fig, 1040, top + 70, 700, 440), t)
    yd = mparagraph(ax, 960, top + 590, t['note_d'], 792, 9.6, MUTED)
    fit_height(fig, ax, yd + 30)
    return fig


# ------------------------------------------------------------------ 図 2: 階段状の河道
S = {'ja': {
 'a': '(a) 格子に斜めの 1 セル幅の階段状の河道(平面)',
 'b': '(b) 送り手 s での速さ',
 'c': '(c) 線に沿った縦断(u → s → r)',
 'diag': '対角の連結\n通過幅 0.707Δ\n' + r'$1.41\,U$', 'axis': '軸の連結\n' + r'$U$',
 'climb': '登る辺 s → r',
 'legend': ['河道のセル', '岸のセル(河床 + 10 m)', '壁(水は届かない)'],
 'vU': r'$U$: 河道の流速(軸の連結)', 'v3': r'$1.41\,U$: 3 の $u_a$',
 'vm': 'セルの平均流速\n' + r'$(M, N)/h_s = (U,\ U/2)$' + '\n26.6°', 'v4': r'$1.06\,U$: 4 の $u_a$ の上限',
 'ne': '対角の向き',
 'notes_b': ['3: $u_a$ = 対角の連結の単位幅流量 ÷ $h_s$ = 1.41U。速度水頭を 2 倍に数える。',
             '4: $u_a$ を、平均流速の対角の向きの成分 1.06U で上から止める(速度水頭は 1.125 倍)。'],
 'ylab': '河床からの高さ (m)',
 'bank': '岸\n(河床 + 10 m)', 'wl': '水位(水深 6.6 m)',
 'e_real': '流れの速度水頭 1.9 m', 'e3': '3 が数える 3.7 m: 岸を越える', 'e4': '4 が数える 2.1 m: 閉じたまま',
 'res': '河道の水深(2,000\u00a0m³/s): 3 は 8.05\u00a0m、4 は 6.60\u00a0m(壁だけの河道と同じ)',
}, 'en': {
 'a': '(a) One-cell-wide staircase channel (plan)',
 'b': '(b) Speeds at the sender s',
 'c': '(c) Section along the line (u → s → r)',
 'diag': 'diagonal link\nwidth 0.707Δ\n' + r'$1.41\,U$', 'axis': 'axis link\n' + r'$U$',
 'climb': 'climbing edge s → r',
 'legend': ['channel cell', 'bank cell (bed + 10 m)', 'wall (never wet)'],
 'vU': r'$U$: channel velocity (axis link)', 'v3': r'$1.41\,U$: $u_a$ of 3',
 'vm': 'mean velocity of the cell\n' + r'$(M, N)/h_s = (U,\ U/2)$' + '\n26.6°', 'v4': r'$1.06\,U$: cap on $u_a$ by 4',
 'ne': 'diagonal direction',
 'notes_b': ['3: $u_a$ = unit-width discharge of the diagonal link ÷ $h_s$ = 1.41U, which doubles the velocity head.',
             '4: $u_a$ is capped by the diagonal component of the mean velocity, 1.06U (velocity head × 1.125).'],
 'ylab': 'height above the bed (m)',
 'bank': 'bank\n(bed + 10 m)', 'wl': 'water level (depth 6.6 m)',
 'e_real': 'velocity head of the flow, 1.9 m', 'e3': '3 counts 3.7 m: above the bank', 'e4': '4 counts 2.1 m: stays closed',
 'res': 'Channel depth at 2,000\u00a0m³/s: 8.05\u00a0m with 3, 6.60\u00a0m with 4 (same as the walled channel)',
}}

CH = [(0, 0), (1, 0), (2, 1), (3, 1), (4, 2), (5, 2)]   # 河道のセル(列 i、行 j。北が上)


def plan_stair(ax, t, x0, y0, d, nc=6, nr=4):
    C = lambda i, j: np.array([x0 + (i + .5) * d, y0 + (nr - 1 - j + .5) * d])
    chan = set(CH)
    for i in range(nc):
        for j in range(nr):
            near = any(abs(i - a) <= 1 and abs(j - b) <= 1 for a, b in chan)
            fill = CHAN if (i, j) in chan else (LAND if near else WALL)
            rect(ax, x0 + i * d, y0 + (nr - 1 - j) * d, d, d, fill)
    grid(ax, x0, y0, nc, nr, d)
    for (i, j) in CH:
        dot(ax, C(i, j))
    for a, b in zip(CH[:-1], CH[1:]):
        p, q = C(*a), C(*b)
        v = (q - p) / np.linalg.norm(q - p)
        main = a == (1, 0) or a == (2, 1)
        arrow(ax, [p + v * 14, q - v * 18], BLUE, 2.8 if main else 1.4, size=14 if main else 10)
    # 登る辺 s → r(対角)。辺の位置は 2 つのセルの共有の角
    s_, r_ = C(2, 1), C(3, 2)
    v = (r_ - s_) / np.linalg.norm(r_ - s_)
    arrow(ax, [s_ + v * 14, r_ - v * 18], ORANGE, 1.8, ls=(0, (4, 3)), size=12)
    edge(ax, tuple((s_ + r_) / 2), ORANGE, diag=True)
    for (i, j), name in [((1, 0), 'u'), ((2, 1), 's'), ((3, 2), 'r')]:
        p = C(i, j)
        text(ax, p[0] - 10, p[1] - 12, name, 13, weight='bold', ha='right', va='bottom')
    m = (C(1, 0) + C(2, 1)) / 2
    text(ax, m[0] - 16, m[1] - 8, t['diag'], 9.6, color=BLUE, ha='right', va='bottom',
         bbox=dict(fc='white', ec='none', pad=1.0, alpha=.85))
    m = (C(2, 1) + C(3, 1)) / 2
    text(ax, m[0], m[1] + 16, t['axis'], 9.6, color=BLUE, ha='center', va='top',
         bbox=dict(fc='white', ec='none', pad=1.0, alpha=.85))
    p = (s_ + r_) / 2
    text(ax, p[0] - 16, p[1] - 10, t['climb'], 9.6, color=ORANGE, ha='right', va='bottom',
         bbox=dict(fc='white', ec='none', pad=1.0, alpha=.85))


def speeds(ax, t, ox, oy, U):
    """(b) s での速さ。原点 (ox, oy)、U = U ピクセル。"""
    ne = np.array([1.0, -1.0]) / np.sqrt(2.0)      # キャンバスは y が下向き
    o = np.array([ox, oy])
    line(ax, [o - ne * 30, o + ne * 1.62 * U], RULE, 1.0, ls=(0, (2, 3)), z=2)
    text(ax, *(o + ne * 1.62 * U + [6, -4]), t['ne'], 9.2, color=MUTED, va='bottom')
    arrow(ax, [o, o + np.array([U, 0.0])], BLUE, 1.8, size=12)
    text(ax, ox + U + 8, oy + 4, t['vU'], 9.6, color=BLUE, va='center')
    arrow(ax, [o, o + ne * 1.414 * U], MUTED, 2.0, size=13)
    p = o + ne * 1.414 * U
    text(ax, p[0] - 8, p[1] - 6, t['v3'], 9.6, color=MUTED, ha='right', va='bottom')
    mv = np.array([U, -U / 2])
    arrow(ax, [o, o + mv], GREEN, 2.2, size=13)
    text(ax, ox + U + 8, oy - U / 2 - 4, t['vm'], 9.6, color=GREEN, va='center')
    proj = ne * (mv @ ne)
    line(ax, [o + mv, o + proj], GREEN, 1.0, ls=(0, (2, 2)), z=7)
    arrow(ax, [o + np.array([0.0, 0.0]), o + proj], BLUE, 3.2, size=14, z=11)
    p = o + proj
    text(ax, p[0] - 16, p[1] - 2, t['v4'], 9.6, color=BLUE, ha='right', va='center',
         bbox=dict(fc='white', ec='none', pad=1.0, alpha=.9))
    dot(ax, o, INK)


def stair_section(ax, t):
    """(c) 線に沿った縦断。u・s は河床 0、r は河床 + 10 m。"""
    ax.add_patch(Polygon([(0, 0), (2, 0), (2, 10), (3, 10), (3, -1.2), (0, -1.2)], closed=True, fc=SOIL, ec='none',
                         zorder=1))
    ax.plot([0, 2, 2, 3], [0, 0, 10, 10], '-', color=BED, lw=1.6, zorder=3)
    ax.add_patch(Rectangle((0, 0), 2, 6.6, fc=WATER, ec='none', zorder=1))
    ax.plot([0, 2], [6.6, 6.6], '-', color=BLUE, lw=1.6, zorder=3)
    for x in (1, 2):
        ax.axvline(x, color=MUTED, lw=.7, ls=(0, (4, 4)), zorder=2)
    ax.plot([0, 2.3], [8.47, 8.47], '--', color=MUTED, lw=1.2, zorder=4)
    ax.plot([0, 2.3], [8.71, 8.71], '-', color=BLUE, lw=2.0, zorder=5)
    ax.plot([0, 2.6], [10.33, 10.33], '-', color=ORANGE, lw=2.0, zorder=5)
    ax.add_patch(Rectangle((2, 10), 0.45, 0.33, fc=WATER, ec=ORANGE, lw=1.2, zorder=4))
    ax.text(0.05, 6.45, t['wl'], fontsize=9.2, color=BLUE, va='top')
    box = dict(fc='white', ec='none', pad=1.0, alpha=.85)
    ax.text(0.05, 8.33, t['e_real'], fontsize=9.2, color=MUTED, va='top', bbox=box)
    ax.text(0.05, 8.86, t['e4'], fontsize=9.2, color=BLUE, va='bottom', bbox=box)
    ax.text(0.05, 10.48, t['e3'], fontsize=9.2, color=ORANGE, va='bottom', bbox=box)
    ax.text(2.5, 5.0, t['bank'], fontsize=9.2, color=BED, va='center', ha='center')
    ax.set(xlim=(0, 3), ylim=(-1.2, 12.2))
    ax.set_xticks([0.5, 1.5, 2.5], ['u', 's', 'r'])
    ax.set_yticks([0, 2, 4, 6, 8, 10, 12])
    ax.set_ylabel(t['ylab'], fontsize=10)


def build_stair(lang):
    t = S[lang]
    fig, ax = canvas(840)
    text(ax, 48, 30, t['a'], 12.5, weight='bold')
    text(ax, 760, 30, t['b'], 12.5, weight='bold')
    text(ax, 1290, 30, t['c'], 12.5, weight='bold')
    d = 108
    plan_stair(ax, t, 60, 96, d)
    renderer = fig.canvas.get_renderer()
    x, y = 60, 96 + 4 * d + 22
    for fill, lab in zip([CHAN, LAND, WALL], t['legend']):
        rect(ax, x, y + 3, 20, 15, fill, RULE, 1.0, zorder=21)
        tt = text(ax, x + 28, y, lab, 9.4, color=MUTED)
        x += 28 + tt.get_window_extent(renderer).width + 30
    speeds(ax, t, 790, 420, 200)
    yb = 560
    for s in t['notes_b']:
        yb = mparagraph(ax, 760, yb, s, 490, 9.6, MUTED) + 10
    stair_section(plot_axes(fig, 1360, 96, 390, 560), t)
    yc = mparagraph(ax, 1290, 716, t['res'], 462, 9.6, INK)
    fit_height(fig, ax, max(yb, yc, 96 + 4 * d + 50) + 30)
    return fig


def draw(lang):
    out = []
    with drawing_style():
        out.append(export(build_rule(lang), 'dry_head_cap_rule', lang))
        out.append(export(build_stair(lang), 'dry_head_cap_stair', lang))
    return out[-1]
