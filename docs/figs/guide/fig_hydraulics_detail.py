"""構造物と境界の水理則の解説(docs/users_guide/hydraulics.md)の説明の図(堰の式とカルバートの 3 レジームの曲線
hydraulics_laws は fig_hydraulics.py)。

Regenerate only these figures with make_guide_figs.py hydraulics_detail.

hydraulics_culvert(図 2): カルバートの記号の縦断、3 つの状態(m_boundary_structure の culv_q1)、評価の順
(law_culvert: 3 レジーム → 開度 → フラップ。structure_makebdc: 基準セルの開度 → 1 ステップの上限)と、2 つのセル群の
水位差の半分を埋める上限(geom(7) = A1 A2/(A1 + A2))。
hydraulics_coef(図 3): 既定の係数 0.35 とほかの式。(a) 横越流の De Marchi の係数(Subramanya & Awasthy 1972)を本間の形に
直した値とフルード数、(b) 階段の流入式 4 つの本間公式に対する比(本文 §2 の表と同じ式)。
hydraulics_rating(図 4): モード 3 の水位—放流の 3 つの与え方(dam_operate の case default と init_dam)と、三角形の
流入に式を当てはめた貯留減衰(dam_operate と同じ順の陽解法)。
hydraulics_edge(図 5): ENC の境界セル。(a) 自由流出の 3 つの開口面への段落ち速度の射影(m_swflow_enc_bc の
put_bc_faces)、(b) 長波放射、(c) 側方 Neumann の鏡像セル(bc_neumann_cell)。
hydraulics_inflow(図 6): 区間流入の配分(重み w = 1・h・h^{5/3} とブレンド係数 α)と、流入面のエッジ水深の床
(h_c と inflow_hn の等流水深)。
図の番号は hydraulics.md の順(図 1 = hydraulics_laws)。データ不要。
"""
import re
from _terms import *

BAD = '#c8372d'
PURPLE = '#7a5fb0'
GRAY = '#8a8a8a'
OUTSIDE = '#ebe9e4'   # 枠の外
BNDC = '#f7d5c2'      # 境界セル
FACE = ORANGE         # 開いた面


def unit_nbsp(s):
    """数値と単位の間を NBSP にする(mwrap が行末で分けない)。"""
    return re.sub(r'(\d) (m³/s|m²/s|m³|km²|mm|m|h|s)(?![A-Za-z0-9])', '\\1\u00a0\\2', s)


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


def style_axes(a, xl, yl):
    a.set_xlabel(xl, fontsize=10); a.set_ylabel(yl, fontsize=10)
    a.grid(color=RULE, lw=.6)
    a.set_axisbelow(True)


def footer(ax, y, s):
    line(ax, [(48, y), (1752, y)], RULE, .9)
    text(ax, 48, y + 12, s, 9.0, MUTED)
    return y + 48


def legend_row(ax, x, y, items, size=9.2, gap=26):
    """凡例を横に並べる。items: (color, linestyle, label, lw)。次の行の y を返す。"""
    xx = x
    for color, ls, label, lw in items:
        line(ax, [(xx, y + 9), (xx + 34, y + 9)], color, lw, ls=ls)
        w = text(ax, xx + 42, y, label, size)
        xx = xx + 42 + len(label) * size * 0.62 + gap
    return y + 28


def legend_col(ax, x, y, items, size=9.2, step=26):
    """凡例を縦に並べる。items: (color, linestyle, label, lw)。最後の行の下の y を返す。"""
    for color, ls, label, lw in items:
        line(ax, [(x, y + 9), (x + 34, y + 9)], color, lw, ls=ls)
        text(ax, x + 44, y, label, size)
        y += step
    return y



def dim(ax, a, b, color=INK, lw=1.0):
    """寸法線(両矢印)。"""
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle='<->', mutation_scale=9, color=color, lw=lw,
                                 shrinkA=0, shrinkB=0, zorder=12))


def poly(ax, pts, fill, edge='none', lw=1.0, z=2, **kw):
    p = Polygon(pts, closed=True, fc=fill, ec=edge, lw=lw, zorder=z, joinstyle='round', **kw)
    ax.add_patch(p)
    return p


# ---------------------------------------------------------------- 図 2 カルバート
T2 = {'ja': {
 'a': '(a) 縦断と記号(流入口が水没した満管の例)', 'b': '(b) 3 つの状態', 'c': '(c) 流量を決める順',
 'd': '(d) 1 ステップの転送量の上限',
 'up': '水位の高い側(上流)', 'dn': '低い側(下流)', 'zinl': '$z_{in}$ の高さ',
 'sec': '断面', 'L': '管路長 $L$',
 'head': '出口が水没しないときの下流側の水頭 $z_{out} + (d_c + D)/2$(この例は出口が水没しているので $\\eta_d$)',
 'rep': '$\\eta_u$・$\\eta_d$ は両側のセル群の代表セル(最初のセル)の水位',
 'st': [('無流', '$Q = 0$', '$h_1 \\leq 0$ または $\\eta_u \\leq z_{out}$'),
        ('堰支配', '$Q = Q_w = B\\,q(h_1, h_2)$', '$0 < h_1 < D$。$h_2 < 2h_1/3$ で自由越流、それ以上で潜り越流(§1 の堰)'),
        ('満管が上限', '$Q = \\min(Q_w,\\ Q_p)$', '$h_1 \\geq D$。$Q_p$ は流入損失と管路摩擦のエネルギー式')],
 'steps': ['3 つの状態\n(流木の損失 culv_jam を含む)', '× 開度\n(culv_gate_rule)', 'フラップ(culv_flap)\n逆向きの流量を 0 にする',
           '1 ステップの上限\n$|Q| \\leq 0.5\\,A_h\\,|\\eta_u - \\eta_d|\\,/\\,\\Delta t$',
           '転送(体積だけ)\n上流側のセルから等分に取り、\n下流側のセルへ等分に配る'],
 'ain': '$A_{in}$', 'aout': '$A_{out}$', 'eq': 'そろった水位', 'half': '上限(半分)',
 'dtext': ['両側の水位をそろえる体積は $A_h\\,|\\eta_u - \\eta_d|$、$A_h = A_{in}A_{out}/(A_{in} + A_{out})$ です'
           '(両側の面積の調和平均の半分)。1 ステップに動かす体積はその半分までで、粗い $\\Delta t$ で水位が往復するのを防ぎます。',
           '$A_{in}$・$A_{out}$ は両側のセル群の有効平面積 Σgv·Δx·Δy で、河道幅 fn_width は含みません。'
           '水位は代表セルの値なので、セル群の中で水位がそろっていないときは近似です。'],
 'notes': ['水位の高い側を上流として評価するので、流れは両方向です(逆向きのときは両側のセル群と敷高 $z_{in}$・$z_{out}$ の'
           '役割が入れ替わります)。$h_2$ は流入口の敷高から測ります。',
           '満管の式の下流側の水頭は、出口が水没していれば $\\eta_d$、していなければ $z_{out} + (d_c + D)/2$ です(FHWA の'
           '出口制御と同じ。$d_c$ は $Q_w$ に対する矩形断面の限界水深で、上限 $D$)。流入口が水没した直後も $Q_p \\approx Q_w$'
           ' なので、3 つの状態は min で滑らかにつながります(図 1 の (b))。',
           '転送では、上流側のセルの水が目標に足りないときは、ある分だけを送ります。運動量は運びません。'],
 'foot': '模式図(寸法は誇張)。'},
 'en': {
 'a': '(a) Long section and symbols (full pipe with the inlet submerged)', 'b': '(b) Three states',
 'c': '(c) Order of the discharge evaluation', 'd': '(d) Cap on the volume moved in one step',
 'up': 'higher side (upstream)', 'dn': 'lower side (downstream)', 'zinl': 'level of $z_{in}$',
 'sec': 'section', 'L': 'length $L$',
 'head': 'downstream head when the outlet is not submerged, $z_{out} + (d_c + D)/2$ (here the outlet is submerged, so $\\eta_d$)',
 'rep': '$\\eta_u$ and $\\eta_d$ are the levels of the representative (first) cell of each cell group',
 'st': [('no flow', '$Q = 0$', '$h_1 \\leq 0$ or $\\eta_u \\leq z_{out}$'),
        ('weir control', '$Q = Q_w = B\\,q(h_1, h_2)$', '$0 < h_1 < D$; free overflow for $h_2 < 2h_1/3$, submerged above (weir of §1)'),
        ('full pipe as the cap', '$Q = \\min(Q_w,\\ Q_p)$', '$h_1 \\geq D$; $Q_p$ from the energy equation with entrance and friction losses')],
 'steps': ['three states\n(with the jam loss, culv_jam)', '× opening\n(culv_gate_rule)',
           'flap (culv_flap)\nsets a reverse discharge to 0',
           'cap per step\n$|Q| \\leq 0.5\\,A_h\\,|\\eta_u - \\eta_d|\\,/\\,\\Delta t$',
           'transfer (volume only)\nequal shares from the upstream\ncells to the downstream cells'],
 'ain': '$A_{in}$', 'aout': '$A_{out}$', 'eq': 'equal level', 'half': 'cap (half)',
 'dtext': ['The volume that brings both sides to the same level is $A_h\\,|\\eta_u - \\eta_d|$ with '
           '$A_h = A_{in}A_{out}/(A_{in} + A_{out})$ (half the harmonic mean of the two areas). One step moves at most half '
           'of it, which keeps the levels from oscillating with a coarse $\\Delta t$.',
           '$A_{in}$ and $A_{out}$ are the effective plan areas Σgv·Δx·Δy of the two cell groups, without the channel width '
           'fn_width. The levels are those of the representative cells, so the cap is approximate when the levels within a '
           'group differ.'],
 'notes': ['The higher side is evaluated as upstream, so the flow goes both ways (for the reverse direction the two cell '
           'groups and the inverts $z_{in}$ and $z_{out}$ swap roles). $h_2$ is measured from the inlet invert.',
           'The downstream head of the full-pipe formula is $\\eta_d$ when the outlet is submerged and '
           '$z_{out} + (d_c + D)/2$ otherwise (as in FHWA outlet control; $d_c$ is the critical depth of the rectangular '
           'section for $Q_w$, at most $D$). Right after the inlet is submerged $Q_p \\approx Q_w$, so the three states join '
           'smoothly through the min (Figure 1 (b)).',
           'When an upstream cell holds less water than its share, the transfer moves only what is there. No momentum is '
           'carried.'],
 'foot': 'Schematic (dimensions exaggerated).'}}


def build_culvert(lang):
    t = T2[lang]
    fig, ax = canvas(1300)
    text(ax, 48, 30, t['a'], 11.6, weight='bold')
    text(ax, 1100, 30, t['b'], 11.6, weight='bold')
    # ---- (a) 縦断
    xs = lambda y: 450 + (390 - y) / 220 * 130          # 上流側の法面
    xd = lambda y: 680 + (y - 170) / 240 * 130          # 下流側の法面
    eu, ed = 230, 300                                   # 水位(px)
    poly(ax, [(60, eu), (xs(eu), eu), (450, 390), (60, 390)], WATER, z=1)
    poly(ax, [(xd(ed), ed), (1060, ed), (1060, 410), (810, 410)], WATER, z=1)
    poly(ax, [(60, 390), (450, 390), (580, 170), (680, 170), (810, 410), (1060, 410), (1060, 480), (60, 480)], SOIL, z=2)
    line(ax, [(60, 390), (450, 390), (580, 170), (680, 170), (810, 410), (1060, 410)], BED, 1.3, z=5)
    line(ax, [(60, eu), (xs(eu), eu)], BLUE, 1.6, z=6)
    line(ax, [(xd(ed), ed), (1060, ed)], BLUE, 1.6, z=6)
    poly(ax, [(430, 390), (830, 410), (830, 330), (430, 310)], WATER, INK, 1.6, z=7)
    # 記号
    text(ax, 70, 92, t['up'], 9.6, MUTED)
    text(ax, 1052, 92, t['dn'], 9.6, MUTED, ha='right')
    text(ax, 80, eu - 6, '$\\eta_u$', 11, BLUE, va='bottom')
    text(ax, 762, ed - 6, '$\\eta_d$', 11, BLUE, va='bottom')
    dim(ax, (250, eu), (250, 390)); text(ax, 240, 312, '$h_1 = \\eta_u - z_{in}$', 10.4, ha='right', va='center')
    dim(ax, (412, 310), (412, 390)); text(ax, 404, 350, '$D$', 10.4, ha='right', va='center')
    text(ax, 424, 396, '$z_{in}$', 10.4, ha='right')
    text(ax, 838, 414, '$z_{out}$', 10.4)
    line(ax, [(430, 390), (1060, 390)], MUTED, 1.0, ls=(0, (4, 3)), z=8)
    text(ax, 1052, 394, t['zinl'], 9.0, MUTED, ha='right')
    dim(ax, (1010, ed), (1010, 390))
    text(ax, 1056, ed - 8, '$h_2 = \\max(\\eta_d - z_{in},\\ 0)$', 10.4, ha='right', va='bottom')
    hd = 410 - (0.6 * 80 + 80) / 2
    line(ax, [(830, hd), (905, hd)], ORANGE, 1.8, ls=(0, (5, 3)), z=9)
    dim(ax, (430, 440), (830, 460)); text(ax, 630, 454, t['L'], 10.4, ha='center')
    # 断面の差し込み
    rect(ax, 884, 124, 136, 98, fill='white', edge=RULE, lw=1, zorder=9)
    text(ax, 952, 130, t['sec'], 9.0, MUTED, ha='center')
    rect(ax, 912, 160, 80, 44, fill=WATER, edge=INK, lw=1.4, zorder=10)
    text(ax, 952, 206, '$B$', 9.6, ha='center')
    text(ax, 906, 182, '$D$', 9.6, ha='right', va='center')
    y = legend_col(ax, 60, 500, [(ORANGE, (0, (5, 3)), t['head'], 1.8)])
    text(ax, 60, y + 2, t['rep'], 9.2, MUTED)
    # ---- (b) 3 つの状態
    for r, (name, eq, cond) in enumerate(t['st']):
        y0 = 80 + r * 140
        bed = y0 + 96; inv = y0 + 80; top = y0 + 40
        lev = [y0 + 88, y0 + 62, y0 + 20][r]
        poly(ax, [(1110, lev), (1196, lev), (1196, bed), (1110, bed)], WATER, z=1)
        line(ax, [(1110, lev), (1196, lev)], BLUE, 1.4, z=6)
        poly(ax, [(1110, bed), (1196, bed), (1196, inv), (1200, inv), (1212, y0 + 8), (1290, y0 + 8),
                  (1290, bed + 14), (1110, bed + 14)], SOIL, z=2)
        line(ax, [(1110, bed), (1196, bed), (1196, inv), (1200, inv), (1212, y0 + 8), (1290, y0 + 8)], BED, 1.1, z=5)
        fill = ['white', None, WATER][r]
        rect(ax, 1200, top, 90, inv - top, fill='white', edge='none', zorder=6)
        if r == 1:
            rect(ax, 1200, lev + 8, 90, inv - lev - 8, fill=WATER, edge='none', zorder=7)
        elif r == 2:
            rect(ax, 1200, top, 90, inv - top, fill=WATER, edge='none', zorder=7)
        line(ax, [(1200, top), (1290, top)], INK, 1.4, z=8); line(ax, [(1200, inv), (1290, inv)], INK, 1.4, z=8)
        tn = text(ax, 1316, y0 + 10, name, 10.4, weight='bold')
        fig.canvas.draw()
        bb = tn.get_window_extent(fig.canvas.get_renderer())
        xe = ax.transData.inverted().transform((bb.x1, bb.y0))[0]
        text(ax, xe + 16, y0 + 8, eq, 10.6)
        mparagraph(ax, 1316, y0 + 42, unit_nbsp(cond), 436, 9.4, INK)
    # ---- (c) 順
    text(ax, 48, 580, t['c'], 11.6, weight='bold')
    bw, gap, y0 = (1704 - 4 * 40) / 5, 40, 624
    for k, st in enumerate(t['steps']):
        x0 = 48 + k * (bw + gap)
        rect(ax, x0, y0, bw, 104, fill='#f6f5f2', edge=RULE, lw=1.2, zorder=3)
        text(ax, x0 + bw / 2, y0 + 52, st, 9.6, ha='center', va='center')
        if k < 4:
            arrow(ax, [(x0 + bw + 6, y0 + 52), (x0 + bw + gap - 6, y0 + 52)], MUTED, 1.6, size=12)
    # ---- (d) 上限
    text(ax, 48, 770, t['d'], 11.6, weight='bold')
    tb, tt = 950, 820                                    # 槽の底・上端
    ain, aout = 240, 120
    lx, rx = 70, 70 + ain + 80
    hu, hdn = 850, 930
    heq = (ain * hu + aout * hdn) / (ain + aout)
    for x0, w, lev in ((lx, ain, hu), (rx, aout, hdn)):
        rect(ax, x0, lev, w, tb - lev, fill=WATER, edge='none', zorder=2)
        line(ax, [(x0, tt), (x0, tb), (x0 + w, tb), (x0 + w, tt)], INK, 1.5, z=6)
        line(ax, [(x0, lev), (x0 + w, lev)], BLUE, 1.6, z=6)
    rect(ax, lx + ain, tb - 16, 80, 12, fill=WATER, edge='none', zorder=2)
    line(ax, [(lx + ain, tb - 16), (rx, tb - 16)], INK, 1.2, z=6); line(ax, [(lx + ain, tb - 4), (rx, tb - 4)], INK, 1.2, z=6)
    line(ax, [(lx - 10, heq), (rx + aout + 10, heq)], ORANGE, 1.6, ls=(0, (5, 3)), z=8)
    for x0, w, lev in ((lx, ain, hu), (rx, aout, hdn)):
        hh = lev + 0.5 * (heq - lev)
        line(ax, [(x0, hh), (x0 + w, hh)], INK, 1.3, ls=(0, (1.5, 2.5)), z=8)
    text(ax, lx + ain / 2, tb + 8, t['ain'], 10.4, ha='center')
    text(ax, rx + aout / 2, tb + 8, t['aout'], 10.4, ha='center')
    text(ax, lx + 6, hu - 4, '$\\eta_u$', 10.4, BLUE, va='bottom')
    text(ax, rx + 6, hdn - 4, '$\\eta_d$', 10.4, BLUE, va='bottom')
    text(ax, rx + aout + 16, heq, t['eq'], 9.2, ORANGE, va='center')
    hh = hdn + 0.5 * (heq - hdn)
    text(ax, rx + aout + 16, hh + 4, t['half'], 9.2, INK, va='center')
    yy = 820
    for para in t['dtext']:
        yy = mparagraph(ax, 690, yy, unit_nbsp(para), 1062, 9.6, INK) + 10
    y = bullets(ax, 48, max(yy, tb + 44) + 14, t['notes'], 1704)
    fit_height(fig, ax, footer(ax, y + 4, t['foot']))
    return fig

# ---------------------------------------------------------------- 図 3 既定の係数 0.35 とほかの式
T3 = {'ja': {
 'a': '(a) 横越流の係数(De Marchi)とフルード数', 'b': '(b) 階段の流入式と本間公式の比',
 'xa': '川の流れのフルード数 $F$', 'ya': '本間の形の係数 $C = (2/3)\\,C_d$',
 'dm': 'De Marchi の係数を本間の形にした値(Subramanya & Awasthy 1972)', 'hon': '本間の 0.35(既定)',
 'xb': '水深 $h$ (m)', 'yb': '本間公式に対する流量の比',
 'l0': '本間公式 $q = 0.35\\sqrt{2g}\\,h^{1.5}$', 'l1': '段落ち式 $q = \\mu h\\sqrt{gh}$、$\\mu = 0.544$(戸田ら 2004)',
 'l2': '実物大の階段の実験式 $q = 1.980\\,h^{1.621}$(石垣ら 2005)', 'l2o': '同(測った水深の範囲の外)',
 'l3': '国総研の実験式 $Q = 1.59\\,B\\,H^{1.65}$(地下空間の浸水対策ガイドライン 2002)',
 'rng': '実験の水深の範囲 0.04〜0.51 m',
 'notes': ['(a) は鋭縁の横越流堰の De Marchi の係数 $C_d = 0.864\\sqrt{(1 - F^2)/(2 + F^2)}$ を、本間の形の係数 $C = (2/3)\\,C_d$ に'
           '直した値です。F = 0.3・0.4・0.5 で 0.38・0.36・0.33 になり、洪水の常流の範囲では本間の 0.35 に近い値です。'
           'ENCflow はこの式を使いません。bank_cw を選ぶときの目安です。',
           '(b) 式の中の h の定義は文献ごとに少し違います(実物大の実験は速度水頭を含めた上流の水深、国総研の式は入口の'
           '敷居からの水深)。指数が 1.5 と違う式は 1 つの係数では再現できないので、比べたい水深の範囲で合う culv_cw を'
           '選びます(同じ流量になる係数は 0.35 × 比)。',
           '実物大の階段の実験式は、幅 1 m・20 段の階段で測った水深の範囲の外を点線にしました。国総研の式は原典'
           '(土木技術資料 43 巻 2 号)を確認していないので、適用の範囲を示していません。'],
 'foot': '式の値(ENCflow の出力ではない)。'},
 'en': {
 'a': '(a) Side-weir coefficient (De Marchi) and the Froude number', 'b': '(b) Stair inflow formulas relative to Honma\'s formula',
 'xa': 'Froude number $F$ of the river flow', 'ya': 'coefficient in Honma\'s form $C = (2/3)\\,C_d$',
 'dm': 'De Marchi coefficient in Honma\'s form (Subramanya & Awasthy 1972)', 'hon': 'Honma\'s 0.35 (default)',
 'xb': 'depth $h$ (m)', 'yb': 'discharge ratio to Honma\'s formula',
 'l0': 'Honma\'s formula $q = 0.35\\sqrt{2g}\\,h^{1.5}$', 'l1': 'free-overfall formula $q = \\mu h\\sqrt{gh}$, $\\mu = 0.544$ (Toda et al. 2004)',
 'l2': 'full-scale stair experiment $q = 1.980\\,h^{1.621}$ (Ishigaki et al. 2005)', 'l2o': 'same, outside the measured depths',
 'l3': 'NILIM experiment $Q = 1.59\\,B\\,H^{1.65}$ (guideline for underground spaces 2002)',
 'rng': 'measured depths 0.04–0.51 m',
 'notes': ['(a) converts the De Marchi coefficient of sharp-crested side weirs, $C_d = 0.864\\sqrt{(1 - F^2)/(2 + F^2)}$, into '
           'the coefficient in Honma\'s form, $C = (2/3)\\,C_d$. It is 0.38, 0.36 and 0.33 at F = 0.3, 0.4 and 0.5, close '
           'to Honma\'s 0.35 in the subcritical range of floods. ENCflow does not use this formula; it is a guide for '
           'choosing bank_cw.',
           '(b) The definition of h differs slightly between the sources (the full-scale experiment uses the upstream '
           'depth including the velocity head, the NILIM formula the depth above the entrance sill). A formula whose '
           'exponent differs from 1.5 cannot be reproduced by one coefficient, so choose the culv_cw that fits over the '
           'depths you want to compare (the coefficient giving the same discharge is 0.35 × the ratio).',
           'The full-scale stair formula is dotted outside the depths measured on a 1 m wide, 20-step stair. The '
           'original source of the NILIM formula (Doboku Gijutsu Shiryo 43(2)) has not been checked, so no range '
           'is shown for it.'],
 'foot': 'Formula values (not ENCflow output).'}}


def build_coef(lang):
    t = T3[lang]
    fig, ax = canvas(980)
    g = 9.8
    text(ax, 48, 30, t['a'], 11.6, weight='bold')
    text(ax, 940, 30, t['b'], 11.6, weight='bold')
    # (a) De Marchi
    a = plot_axes(fig, 120, 92, 700, 340)
    F = np.linspace(0, 0.95, 300)
    C = (2 / 3) * 0.864 * np.sqrt((1 - F**2) / (2 + F**2))
    a.plot(F, C, color=BLUE, lw=2)
    a.axhline(0.35, color=INK, lw=1.3, ls='--')
    for f in (0.3, 0.4, 0.5):
        c = (2 / 3) * 0.864 * np.sqrt((1 - f**2) / (2 + f**2))
        a.plot(f, c, 'o', ms=6, color=BLUE, mec='white', mew=1.2, zorder=5)
        a.annotate(f'{c:.2f}', (f, c), xytext=(4, 7), textcoords='offset points', fontsize=9.2, color=BLUE)
    a.set_xlim(0, 1.0); a.set_ylim(0, 0.45)
    style_axes(a, t['xa'], t['ya'])
    y = legend_col(ax, 120, 92 + 340 + 80, [(BLUE, '-', t['dm'], 2), (INK, '--', t['hon'], 1.3)])
    # (b) 階段の流入式
    b = plot_axes(fig, 1010, 92, 700, 340)
    h = np.linspace(0.02, 0.6, 300)
    hon = 0.35 * np.sqrt(2 * g) * h**1.5
    r1 = 0.544 * np.sqrt(g) * h**1.5 / hon
    r2 = 1.980 * h**1.621 / hon
    r3 = 1.59 * h**1.65 / hon
    b.axvspan(0.04, 0.51, color='#eef3e6', lw=0, zorder=0)
    b.text(0.05, 1.285, t['rng'], fontsize=8.8, color=GREEN, va='top')
    b.plot(h, np.ones_like(h), color=INK, lw=1.6, ls='--')
    b.plot(h, r1, color=BLUE, lw=2)
    ins = (h >= 0.04) & (h <= 0.51)
    b.plot(h[ins], r2[ins], color=GREEN, lw=2)
    b.plot(h[h <= 0.04], r2[h <= 0.04], color=GREEN, lw=1.4, ls=':')
    b.plot(h[h >= 0.51], r2[h >= 0.51], color=GREEN, lw=1.4, ls=':')
    b.plot(h, r3, color=ORANGE, lw=2)
    for hh in (0.1, 0.2, 0.3, 0.5):
        b.axvline(hh, color=RULE, lw=.8, zorder=0)
    b.set_xlim(0, 0.6); b.set_ylim(0.6, 1.3)
    style_axes(b, t['xb'], t['yb'])
    legend_col(ax, 1010, 92 + 340 + 80, [(INK, '--', t['l0'], 1.6), (BLUE, '-', t['l1'], 2), (GREEN, '-', t['l2'], 2),
                                         (GREEN, ':', t['l2o'], 1.4), (ORANGE, '-', t['l3'], 2)])
    y = bullets(ax, 48, 92 + 340 + 80 + 5 * 26 + 24, t['notes'], 1704)
    fit_height(fig, ax, footer(ax, y + 4, t['foot']))
    return fig



# ---------------------------------------------------------------- 図 4 自然調節(モード 3)
T4 = {'ja': {
 'a': '(a) モード 3 の水位と放流(3 つの与え方の例)', 'b': '(b) 湖の面積と貯留減衰(三角形の流入の例)',
 'xa': '貯水位 $H$ (m)', 'ya': '放流 $Q$ (m³/s)', 'xb': '時刻 (h)', 'yb': '流量 (m³/s)',
 'poly': '折れ線 dam_hq_rule(構造物の章の例: (84.0, 0)・(86.0, 400))',
 'ori': 'オリフィス dam_ori_*($B$ = 8 m、$D$ = 4 m、$c_e$ = 0.5、$z_b$ = 84 m)',
 'sq': '√則 dam_qmax($Q_{max}$ = 1200 m³/s、$H_{sur}$ = 89 m、$z_b$ = 84 m)',
 'hold': '最後の点より上は端の値のまま\n(400 m³/s で頭打ち)', 'sur': '$H_{sur}$',
 'spill': 'サーチャージ超過分は\n強制スピル(どの与え方でも)',
 'qin': '流入(素通し r = 1 の放流も同じ)', 'area': '放流: 湖の面積 {} km²', 'pk': '放流のピーク = その時刻の流入',
 'notes': ['(a) モード 3 の放流は、その時の貯水位だけで決まります(流入や前の状態によらない)。折れ線は最後の点より上では'
           '端の値のままなので、想定する最高水位までの点を与えます。√則は $H_{sur}$ で $Q_{max}$ を通り、$z_b$'
           '(dam_zbase。省略時は最低水位)で 0 になります。複数を与えたときは折れ線、オリフィス、√則の順に 1 つを使います。',
           '(b) は湖面を水平とし(バケツ。湖の中の流れと背水は解かない)、$A\\,dH/dt = Q_{in} - Q(H)$ を dam_operate と'
           '同じ順に 60 秒刻みで解いた値です。湖が広いほど放流のピークは小さく遅くなり、ピークは流入の減水部の上に'
           'あります(貯水量が最大の時刻に $Q = Q_{in}$)。素通し(モード 2 の r = 1)では流入がそのまま出て、湖の貯留の'
           '効果は消えます。',
           '(b) の放流則は (a) の√則、HV は線形(最低水位 80 m)。値は説明のための例です。'],
 'foot': '(a) は式の値、(b) は式を当てはめた例(ENCflow の出力ではない)。'},
 'en': {
 'a': '(a) Level and release in mode 3 (examples of the three ways)',
 'b': '(b) Lake area and storage attenuation (triangular inflow)',
 'xa': 'storage level $H$ (m)', 'ya': 'release $Q$ (m³/s)', 'xb': 'time (h)', 'yb': 'discharge (m³/s)',
 'poly': 'polyline dam_hq_rule (example in the structures chapter: (84.0, 0), (86.0, 400))',
 'ori': 'orifice dam_ori_* ($B$ = 8 m, $D$ = 4 m, $c_e$ = 0.5, $z_b$ = 84 m)',
 'sq': 'square-root law dam_qmax ($Q_{max}$ = 1200 m³/s, $H_{sur}$ = 89 m, $z_b$ = 84 m)',
 'hold': 'above the last point the end value\nis kept (capped at 400 m³/s)', 'sur': '$H_{sur}$',
 'spill': 'storage above the surcharge\nlevel always spills',
 'qin': 'inflow (also the release of pass-through r = 1)', 'area': 'release: lake area {} km²', 'pk': 'release peak = inflow at that time',
 'notes': ['(a) In mode 3 the release depends only on the current storage level (not on the inflow or earlier states). '
           'A polyline keeps its end value above the last point, so give points up to the highest level you expect. '
           'The square-root law passes $Q_{max}$ at $H_{sur}$ and is 0 at $z_b$ (dam_zbase; default the minimum level). '
           'When more than one is given, the first of polyline, orifice and square-root law is used.',
           '(b) assumes a level lake surface (a bucket; flow in the lake and backwater are not solved) and solves '
           '$A\\,dH/dt = Q_{in} - Q(H)$ in the order of dam_operate with 60 s steps. The larger the lake, the lower and '
           'later the release peak, and the peak lies on the falling limb of the inflow ($Q = Q_{in}$ when the storage '
           'is largest). With pass-through (mode 2, r = 1) the inflow leaves unchanged and the storage effect of the '
           'lake disappears.',
           'The release law in (b) is the square-root law of (a) with a linear HV relation (minimum level 80 m). The '
           'values are illustrative.'],
 'foot': '(a) shows formula values; (b) applies the formulas (not ENCflow output).'}}

QMX4, HSUR4, ZB4, HMIN4 = 1200.0, 89.0, 84.0, 80.0


def sqrt_law(h):
    return QMX4 * np.sqrt(np.maximum(h - ZB4, 0.0) / (HSUR4 - ZB4))


def inflow4(t):
    return np.interp(t, [0, 12, 36, 60], [50, 1000, 50, 50])


def route4(area_km2, dt=60.0, tend=60.0):
    """dam_operate と同じ順: 到達水を足した貯水量の水位で放流を決め、床(最低水位)までに抑える。"""
    a = area_km2 * 1e6
    n = int(tend * 3600 / dt)
    t = np.arange(1, n + 1) * dt / 3600
    h0 = ZB4 + (HSUR4 - ZB4) * (50.0 / QMX4)**2
    v = a * (h0 - HMIN4)
    q = np.empty(n)
    for k in range(n):
        v += inflow4(t[k]) * dt
        rel = min(sqrt_law(HMIN4 + v / a) * dt, max(v, 0.0))
        v -= rel
        q[k] = rel / dt
    return t, q


def build_rating(lang):
    t = T4[lang]
    fig, ax = canvas(1000)
    text(ax, 48, 30, t['a'], 11.6, weight='bold')
    text(ax, 940, 30, t['b'], 11.6, weight='bold')
    # (a)
    a = plot_axes(fig, 120, 92, 700, 360)
    H = np.linspace(83, HSUR4, 400)
    poly = np.interp(H, [84.0, 86.0], [0.0, 400.0])
    a.plot(H[H <= 86], poly[H <= 86], color=GREEN, lw=2.2)
    a.plot(H[H >= 86], poly[H >= 86], color=GREEN, lw=2.2, ls=(0, (5, 3)))
    a.plot([84.0, 86.0], [0.0, 400.0], 'o', ms=6.5, color=GREEN, mec='white', mew=1.2, zorder=5)
    cori = 8.0 * 4.0 * np.sqrt(2 * 9.8 / 1.5)
    a.plot(H, cori * np.sqrt(np.maximum(H - 84.0, 0)), color=ORANGE, lw=2.2)
    a.plot(H, sqrt_law(H), color=BLUE, lw=2.2)
    a.plot(HSUR4, QMX4, 'o', ms=6.5, color=BLUE, mec='white', mew=1.2, zorder=5)
    a.axvspan(HSUR4, 90, color=OUTSIDE, lw=0)
    a.axvline(HSUR4, color=MUTED, lw=1, ls=':')
    a.text(HSUR4 - 0.06, 60, t['sur'], fontsize=10, color=MUTED, ha='right')
    a.text(HSUR4 + 0.5, 650, t['spill'], fontsize=9.2, color=INK, ha='center', va='center', rotation=90,
           linespacing=1.3)
    a.annotate(t['hold'], (87.9, 400), xytext=(86.15, 470), fontsize=9, color=GREEN, va='bottom', ha='left',
               arrowprops=dict(arrowstyle='-', color=GREEN, lw=.9))
    a.set_xlim(83, 90); a.set_ylim(0, 1300)
    style_axes(a, t['xa'], t['ya'])
    legend_col(ax, 120, 92 + 360 + 80, [(GREEN, '-', t['poly'], 2.2), (ORANGE, '-', t['ori'], 2.2),
                                        (BLUE, '-', t['sq'], 2.2)])
    # (b)
    b = plot_axes(fig, 1010, 92, 700, 360)
    tt = np.linspace(0, 60, 601)
    b.plot(tt, inflow4(tt), color=GRAY, lw=2.6)
    cols = ['#9cc3ec', '#2a78d6', '#173f7a']
    items = [(GRAY, '-', t['qin'], 2.6)]
    for area, c in zip((1, 10, 50), cols):
        tq, q = route4(area)
        b.plot(tq[4::5], q[4::5], color=c, lw=2)   # 5 分ごとに間引いて描く(ピークは全点から)
        k = int(np.argmax(q))
        b.plot(tq[k], q[k], 'o', ms=6.5, color=c, mec='white', mew=1.2, zorder=5)
        items.append((c, '-', t['area'].format(area), 2))
        if area == 10:
            b.annotate(t['pk'], (tq[k], q[k]), xytext=(tq[k] + 7, q[k] + 140), fontsize=9.2, color=INK,
                       va='bottom', arrowprops=dict(arrowstyle='-', color=MUTED, lw=.9))
    b.set_xlim(0, 60); b.set_ylim(0, 1100)
    b.set_xticks(range(0, 61, 12))
    style_axes(b, t['xb'], t['yb'])
    legend_col(ax, 1010, 92 + 360 + 80, items)
    y = bullets(ax, 48, 92 + 360 + 80 + 4 * 26 + 24, t['notes'], 1704)
    fit_height(fig, ax, footer(ax, y + 4, t['foot']))
    return fig



# ---------------------------------------------------------------- 図 5 辺境界
T5 = {'ja': {
 'a': '(a) 自由流出: 段落ち速度を 3 つの開口面へ射影', 'b': '(b) 長波放射', 'c': '(c) 側方 Neumann の鏡像セル',
 'out': '枠外', 'frame': '格子の枠',
 'still': '静水: $\\hat{\\mathbf{d}}$ = 辺の外向き法線', 'flow': '流れがある: $\\hat{\\mathbf{d}}$ = セル流速の向き(図は 50°)',
 'sum': '合計 $\\Sigma L_k \\max(\\hat{\\mathbf{d}}\\cdot\\mathbf{n}_k, 0) = \\Delta$',
 'face': '開いた面(E・NE・SE)', 'arr': '矢印の長さ ∝ $\\max(\\hat{\\mathbf{d}}\\cdot\\mathbf{n}_k, 0)$',
 'rad': '$u_n = \\sqrt{g/h}\\,(\\eta - \\eta_{ref})$', 'ref': '$\\eta_{ref}$',
 'crest': '$\\eta > \\eta_{ref}$: 流出', 'trough': '$\\eta < \\eta_{ref}$: 流入',
 'bnd': '境界セル(東の辺に接するセル)', 'self': '自セル', 'N': '北', 'S': '南', 'mir': '枠外の相手 → 鏡像セル(法線方向に寄せる)',
 'notes': ['(a) の自由流出は、静水では辺の外向き法線、流れがあればセル流速の向きを $\\hat{\\mathbf{d}}$ として、段落ち速度 '
           '$u_c = (2/3)^{3/2}\\sqrt{gh}$ を 3 つの開口面に射影します。静水の合計は自然幅あたりの限界流になります。前進してきた流れ '
           '$\\mathbf{u}\\cdot\\mathbf{n}$ がそれより速ければそのまま通し、max があるので流入は起きません。河道幅を与えたセルでは '
           '$\\hat{\\mathbf{d}}$ は河道の向きです。',
           '(b) の長波放射は、基準水位からの偏差に比例する流速で通します(静水では流束 0、引き波では流入)。3 つの面への配分は '
           '(a) の静水と同じ外向き法線への射影です。ネストの子格子(nest_bc = 3)は外の流速を足した Flather 条件です。',
           '(c) の側方 Neumann は、枠外の相手のセルを辺の法線方向に枠内へ寄せた鏡像とみなし、境界面の運動方程式を内部の面と同じ式'
           'で解きます。法線方向の水位・地盤の勾配は 0 になり、境界に沿う勾配は残ります。'],
 'foot': '模式図(正方セル、対角比の既定 d = 0.586 の正八角形。行は北から南へ数える)。'},
 'en': {
 'a': '(a) Free outflow: critical velocity on the three open faces', 'b': '(b) Radiation',
 'c': '(c) Side Neumann: mirror cells',
 'out': 'outside', 'frame': 'grid frame',
 'still': 'still water: $\\hat{\\mathbf{d}}$ = outward normal of the edge',
 'flow': 'flowing: $\\hat{\\mathbf{d}}$ = direction of the cell velocity (50° here)',
 'sum': 'total $\\Sigma L_k \\max(\\hat{\\mathbf{d}}\\cdot\\mathbf{n}_k, 0) = \\Delta$',
 'face': 'open faces (E, NE, SE)', 'arr': 'arrow length ∝ $\\max(\\hat{\\mathbf{d}}\\cdot\\mathbf{n}_k, 0)$',
 'rad': '$u_n = \\sqrt{g/h}\\,(\\eta - \\eta_{ref})$', 'ref': '$\\eta_{ref}$',
 'crest': '$\\eta > \\eta_{ref}$: outflow', 'trough': '$\\eta < \\eta_{ref}$: inflow',
 'bnd': 'boundary cell (touching the east edge)', 'self': 'itself', 'N': 'N', 'S': 'S', 'mir': 'partner outside → mirror cell',
 'notes': ['In (a), free outflow projects the critical velocity $u_c = (2/3)^{3/2}\\sqrt{gh}$ onto the three open faces, with '
           '$\\hat{\\mathbf{d}}$ the outward normal of the edge for still water and the direction of the cell velocity for '
           'flowing water. For still water the total is the critical flow per natural width. An approaching flow '
           '$\\mathbf{u}\\cdot\\mathbf{n}$ faster than that passes as it is, and the max prevents inflow. In cells with a channel '
           'width, $\\hat{\\mathbf{d}}$ is the channel direction.',
           'In (b), radiation passes a velocity proportional to the deviation from the reference level (zero flux at rest, '
           'inflow under a trough). The split over the three faces is the projection onto the outward normal, as for still '
           'water in (a). The nested child grid (nest_bc = 3) uses the Flather condition, which adds the outer velocity.',
           'In (c), the side Neumann condition treats the outside partner cell as its mirror moved inward along the normal of '
           'the edge, and solves the momentum equation on the boundary face with the same formula as an interior face. The '
           'normal gradients of level and ground vanish; gradients along the boundary remain.'],
 'foot': 'Schematic (square cells; regular octagon of the default diagonal ratio d = 0.586; rows are counted from north '
         'to south).'}}


def octagon(x0, y0, d):
    """正方セル (x0, y0)–(x0+d, y0+d) に内接する正八角形(角を 0.293 d 切る)。"""
    c = d / (2 + np.sqrt(2))
    return [(x0 + c, y0), (x0 + d - c, y0), (x0 + d, y0 + c), (x0 + d, y0 + d - c),
            (x0 + d - c, y0 + d), (x0 + c, y0 + d), (x0, y0 + d - c), (x0, y0 + c)], c


def build_edge(lang):
    t = T5[lang]
    fig, ax = canvas(1000)
    text(ax, 48, 30, t['a'], 11.6, weight='bold')
    text(ax, 900, 30, t['b'], 11.6, weight='bold')
    text(ax, 1330, 30, t['c'], 11.6, weight='bold')
    # ---- (a)
    dd, L0 = 200, 84
    yl = 0
    cases = [(80, (1.0, 0.0), t['still']), (500, (np.cos(np.radians(50)), -np.sin(np.radians(50))), t['flow'])]
    for x0, dh, lab in cases:
        y0 = 130
        rect(ax, x0 + dd, y0 - 30, 110, dd + 60, fill=OUTSIDE, edge='none', zorder=1)
        text(ax, x0 + dd + 100, y0 - 26, t['out'], 9.0, MUTED, ha='right')
        rect(ax, x0, y0, dd, dd, fill='white', edge=RULE, lw=1, zorder=2)
        pts, c = octagon(x0, y0, dd)
        poly(ax, pts, WATER, BLUE, 1.0, z=3)
        line(ax, [(x0 + dd, y0 - 30), (x0 + dd, y0 + dd + 30)], INK, 2.2, z=9)
        faces = [((x0 + dd, y0 + c), (x0 + dd, y0 + dd - c), (1.0, 0.0)),
                 ((x0 + dd - c, y0), (x0 + dd, y0 + c), (np.sqrt(.5), -np.sqrt(.5))),
                 ((x0 + dd, y0 + dd - c), (x0 + dd - c, y0 + dd), (np.sqrt(.5), np.sqrt(.5)))]
        for a, b, nrm in faces:
            line(ax, [a, b], FACE, 4.0, z=10)
            w = max(dh[0] * nrm[0] + dh[1] * nrm[1], 0.0)
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if w > 0.02:
                arrow(ax, [m, (m[0] + L0 * w * nrm[0], m[1] + L0 * w * nrm[1])], INK, 1.8, size=11, z=11)
            tx, ty = m[0] + (L0 * w + 22) * nrm[0], m[1] + (L0 * w + 22) * nrm[1]
            text(ax, tx, ty, f'{w:.2f}' if w > 0 else '0', 9.2, INK, ha='center', va='center')
        cx, cy = x0 + dd / 2, y0 + dd / 2
        arrow(ax, [(cx - 34 * dh[0], cy - 34 * dh[1]), (cx + 40 * dh[0], cy + 40 * dh[1])], BLUE, 2.0, size=12, z=11)
        text(ax, cx - 40 * dh[0] - 8, cy - 40 * dh[1] + 6, '$\\hat{\\mathbf{d}}$', 11, BLUE, ha='right', va='top')
        ye = mparagraph(ax, x0 - 20, y0 + dd + 46, lab, 330, 9.6, INK)
        if x0 == 80:
            ye = mparagraph(ax, x0 - 20, ye + 6, t['sum'], 330, 9.4, MUTED)
        yl = max(yl, ye) if x0 != 80 else ye
    legend_col(ax, 60, yl + 18, [(FACE, '-', t['face'], 4.0), (INK, '-', t['arr'], 1.8)])
    # ---- (b)
    text(ax, 920, 72, t['rad'], 10.6)
    for r, (sgn, lab) in enumerate(((1, t['crest']), (-1, t['trough']))):
        y0 = 120 + r * 170
        xb, xe = 920, 1230
        xx = np.linspace(xb, xe, 120)
        eta = y0 + 60 - sgn * 22 * np.cos(2 * np.pi * (xx - xe) / 260)
        bed = y0 + 130
        poly(ax, list(zip(xx, eta)) + [(xe, bed), (xb, bed)], WATER, z=1)
        line(ax, list(zip(xx, eta)), BLUE, 1.6, z=5)
        line(ax, [(xb, y0 + 60), (xe, y0 + 60)], MUTED, 1.0, ls=(0, (4, 3)), z=6)
        text(ax, xb + 4, y0 + 64, t['ref'], 9.6, MUTED)
        line(ax, [(xb, bed), (xe, bed)], BED, 1.3, z=5)
        rect(ax, xe, y0 + 10, 50, 132, fill=OUTSIDE, edge='none', zorder=0)
        line(ax, [(xe, y0 + 10), (xe, bed + 12)], INK, 2.2, z=9)
        ym = y0 + 96
        if sgn > 0:
            arrow(ax, [(xe - 34, ym), (xe + 40, ym)], INK, 2.0, size=12, z=11)
        else:
            arrow(ax, [(xe + 40, ym), (xe - 34, ym)], INK, 2.0, size=12, z=11)
        text(ax, xe + 46, y0 - 14, lab, 9.6, ha='right')
    # ---- (c)
    cs, gx, gy = 92, 1350, 120
    for j in range(3):
        for i in range(4):
            x0, y0 = gx + i * cs, gy + j * cs
            if i == 3:
                rect(ax, x0, y0, cs, cs, fill=OUTSIDE, edge=MUTED, lw=1, zorder=1, ls=(0, (3, 3)))
            else:
                rect(ax, x0, y0, cs, cs, fill=BNDC if (i == 2 and j == 1) else 'white', edge=RULE, lw=1, zorder=1)
    line(ax, [(gx + 3 * cs, gy - 16), (gx + 3 * cs, gy + 3 * cs + 16)], INK, 2.2, z=9)
    for j, (lab_g, lab_m) in enumerate((('NE', t['N']), ('E', t['self']), ('SE', t['S']))):
        yc = gy + j * cs + cs / 2
        text(ax, gx + 3.5 * cs, yc - 24, lab_g, 9.6, MUTED, ha='center')
        arrow(ax, [(gx + 3.5 * cs, yc + 6), (gx + 2.5 * cs + 8, yc + 6)], ORANGE, 1.8, size=11, z=11)
        text(ax, gx + 2.5 * cs, yc - 24, lab_m, 9.4, INK, ha='center')
    text(ax, gx + 3 * cs, gy - 22, t['frame'], 9.0, MUTED, ha='center', va='bottom')
    legend_col(ax, gx, gy + 3 * cs + 40, [(BNDC, '-', t['bnd'], 8.0), (ORANGE, '-', t['mir'], 1.8)])
    y = bullets(ax, 48, max(yl + 18 + 2 * 26 + 24, 560), t['notes'], 1704)
    fit_height(fig, ax, footer(ax, y + 4, t['foot']))
    return fig

# ---------------------------------------------------------------- 図 6 区間流入の配分とエッジ水深の床
T6 = {'ja': {
 'a': '(a) 断面への配分(α = 1)', 'b': '(b) ブレンド係数 α', 'c': '(c) 流入面のエッジ水深の床',
 'ya1': '標高 (m)', 'xa': 'セル(区間に沿った順)', 'ya': '$Q$ に対する割合 (%)',
 'eta': '水面 η = 1.6 m', 'dry': '乾いたセル\n($h < d_d$)',
 'd0': 'inflow_dist = 0: 均等($w$ = 1。乾いたセルにも配る)', 'd1': 'inflow_dist = 1: 水深に比例($w = h$)',
 'd2': 'inflow_dist = 2: 通水能に比例($w = h^{5/3}$)',
 'xb': '最深セルのフルード数 $Fr_{max}$', 'yb': '$\\alpha$、$\\alpha\\,Fr_{max}$', 'al': '$\\alpha = \\mathrm{clamp}(2(1 - Fr_{max}), 0, 1)$',
 'af': '$\\alpha\\,Fr_{max}$(1/2 を超えない)', 'rw': '重み配分', 'ru': '均等配分',
 'xc': '流入セルから内側への河床勾配 $S$', 'yc': '水深 (m)',
 'hc': '限界水深 $h_c = (q_m^2/g)^{1/3}$', 'hn': '等流水深 $h_n = (q_c\\,n/\\sqrt{S})^{3/5}$',
 'fl': '床 $\\min(h_c, h_n)$', 'ex': '$h_c$ だけの床が流れの水深を超える分',
 'notes': ['(a) は 11 セルの区間(各セルの通過幅は同じ、受け口係数 1)で、総流量を各面に配る割合です。inflow_dist = 0 は'
           '乾いたセルにも均等に配り、1・2 は水のあるセル($h \\geq d_d$)だけに重みで配ります。$h^{5/3}$ は Manning 則の'
           '通水能に比例する配分で、深いセルに集まります(中央のセルで 9.1・16.2・19.0 %、水深 0.4 m のセルで 9.1・3.8・1.7 %)。',
           '(b) の $Fr_{max}$ は重み配分を最深セルに当てたときのフルード数です。$Fr_{max} \\leq 0.5$ で重み配分、'
           '$Fr_{max} \\geq 1$ で均等配分になり、その間は 2 つを $\\alpha$ で混ぜます。$\\alpha\\,Fr_{max}$ は 1/2 を'
           '超えないので、最深セルの重み側の流量は限界流量の半分以下です。乾いたセルには $(1 - \\alpha)$ の均等分だけが入ります。',
           '(c) は面の通過幅あたりの流量 $q_m$ = 2 m²/s、$n$ = 0.035 の例です。$h_n$ はセル幅あたりの流量 $q_c$ = 0.41 $q_m$'
           '(正方セルの法線面)で求め、床は $h_c$ と $h_n$ の小さい方なので、$S^* \\approx 0.0023$ より急な勾配では等流水深に'
           'なります。$S \\leq 0$ なら $h_c$ です。この床の形は独自の簡略化です。'],
 'foot': '式の値(ENCflow の出力ではない)。正方セル、対角比の既定 d = 0.586(各面の通過幅 0.41Δ)。'},
 'en': {
 'a': '(a) Distribution across a section (α = 1)', 'b': '(b) Blending factor α', 'c': '(c) Floor of the inflow edge depth',
 'ya1': 'elevation (m)', 'xa': 'cell (along the section)', 'ya': 'share of $Q$ (%)',
 'eta': 'water surface η = 1.6 m', 'dry': 'dry cell\n($h < d_d$)',
 'd0': 'inflow_dist = 0: uniform ($w$ = 1; dry cells included)', 'd1': 'inflow_dist = 1: proportional to depth ($w = h$)',
 'd2': 'inflow_dist = 2: proportional to conveyance ($w = h^{5/3}$)',
 'xb': 'Froude number of the deepest cell $Fr_{max}$', 'yb': '$\\alpha$, $\\alpha\\,Fr_{max}$', 'al': '$\\alpha = \\mathrm{clamp}(2(1 - Fr_{max}), 0, 1)$',
 'af': '$\\alpha\\,Fr_{max}$ (never above 1/2)', 'rw': 'weighted', 'ru': 'uniform',
 'xc': 'bed slope $S$ from the inflow cell inward', 'yc': 'depth (m)',
 'hc': 'critical depth $h_c = (q_m^2/g)^{1/3}$', 'hn': 'normal depth $h_n = (q_c\\,n/\\sqrt{S})^{3/5}$',
 'fl': 'floor $\\min(h_c, h_n)$', 'ex': 'an $h_c$-only floor exceeds $h_n$',
 'notes': ['(a) shows the share of the total discharge given to each face over a section of 11 cells (equal passing '
           'widths, entrance factor 1). inflow_dist = 0 gives dry cells an equal share as well; 1 and 2 distribute by '
           'weight over the wet cells ($h \\geq d_d$) only. $h^{5/3}$ is proportional to the Manning conveyance and '
           'concentrates the flow in the deep cells (9.1, 16.2 and 19.0 % in the centre cell; 9.1, 3.8 and 1.7 % in the '
           'cell 0.4 m deep).',
           'In (b), $Fr_{max}$ is the Froude number when the weighted distribution is applied to the deepest cell. The '
           'distribution is weighted for $Fr_{max} \\leq 0.5$ and uniform for $Fr_{max} \\geq 1$; in between the two are '
           'mixed by $\\alpha$. As $\\alpha\\,Fr_{max}$ never exceeds 1/2, the weighted discharge of the deepest cell is '
           'at most half the critical discharge. Dry cells receive only the uniform part $(1 - \\alpha)$.',
           '(c) is an example with $q_m$ = 2 m²/s per passing width of the face and $n$ = 0.035. $h_n$ uses the '
           'discharge per cell width $q_c$ = 0.41 $q_m$ (axis face of a square cell). The floor is the smaller of $h_c$ '
           'and $h_n$, so it is the normal depth on slopes steeper than $S^* \\approx 0.0023$. For $S \\leq 0$ it is $h_c$. '
           'This shape of the floor is our own simplification.'],
 'foot': 'Formula values (not ENCflow output). Square cells with the default diagonal ratio d = 0.586 (passing width '
         '0.41Δ for every face).'}}


def build_inflow(lang):
    t = T6[lang]
    fig, ax = canvas(1000)
    text(ax, 48, 30, t['a'], 11.6, weight='bold')
    text(ax, 838, 30, t['b'], 11.6, weight='bold')
    text(ax, 1308, 30, t['c'], 11.6, weight='bold')
    z = np.array([2.0, 1.2, 0.6, 0.2, 0.0, -0.1, 0.0, 0.2, 0.6, 1.2, 2.0])
    eta = 1.6
    h = np.maximum(eta - z, 0.0)
    wet = h >= 0.001
    n = len(z); xc = np.arange(1, n + 1)
    # (a) 上: 断面
    s1 = plot_axes(fig, 120, 92, 650, 120)
    for k in range(n):
        s1.add_patch(Rectangle((xc[k] - .5, -0.6), 1, z[k] + 0.6, fc=SOIL, ec=BED, lw=.8, zorder=2))
        if wet[k]:
            s1.add_patch(Rectangle((xc[k] - .5, z[k]), 1, h[k], fc=WATER, ec='none', zorder=1))
    s1.plot([xc[1] - .5, xc[-2] + .5], [eta, eta], color=BLUE, lw=1.4, zorder=3)
    s1.text(6, eta + 0.12, t['eta'], fontsize=9, color=BLUE, ha='center', va='bottom')
    s1.text(n, 2.12, t['dry'], fontsize=8.6, color=MUTED, ha='center', va='bottom', linespacing=1.2)
    s1.set_xlim(0.4, n + .6); s1.set_ylim(-0.6, 2.9)
    s1.set_xticks(xc); s1.set_xticklabels([])
    s1.set_yticks([0, 1, 2])
    s1.set_ylabel(t['ya1'], fontsize=10)
    s1.spines[['top', 'right']].set_visible(False)
    # (a) 下: 配分の割合
    s2 = plot_axes(fig, 120, 232, 650, 220)
    cols = ['#b9b6ae', BLUE, '#173f7a']
    shares = [np.full(n, 100.0 / n)]
    for w in (h, h**(5.0 / 3.0)):
        ww = np.where(wet, w, 0.0)
        shares.append(100.0 * ww / ww.sum())
    for i, (sh, c) in enumerate(zip(shares, cols)):
        s2.bar(xc + (i - 1) * 0.27, sh, width=0.25, color=c, zorder=3)
    s2.set_xlim(0.4, n + .6); s2.set_ylim(0, 21)
    s2.set_xticks(xc)
    style_axes(s2, t['xa'], t['ya'])
    s2.grid(axis='x', visible=False)
    legend_col(ax, 120, 92 + 360 + 70, [(cols[0], '-', t['d0'], 7), (cols[1], '-', t['d1'], 7),
                                        (cols[2], '-', t['d2'], 7)], step=28)
    # (b) α と α Fr
    b = plot_axes(fig, 900, 92, 340, 360)
    fr = np.linspace(0, 1.4, 600)
    al = np.clip(2 * (1 - fr), 0, 1)
    b.axvspan(0, 0.5, color='#eef3e6', lw=0); b.axvspan(1.0, 1.4, color=OUTSIDE, lw=0)
    b.plot(fr, al, color=INK, lw=2.2)
    b.plot(fr, al * fr, color=ORANGE, lw=2.2, ls=(0, (5, 3)))
    b.axhline(0.5, color=MUTED, lw=.9, ls=':')
    b.text(0.25, 1.06, t['rw'], fontsize=9.2, ha='center', va='bottom', color=GREEN)
    b.text(1.2, 1.06, t['ru'], fontsize=9.2, ha='center', va='bottom', color=MUTED)
    b.set_xlim(0, 1.4); b.set_ylim(0, 1.18)
    b.set_xticks([0, 0.5, 1.0])
    style_axes(b, t['xb'], t['yb'])
    legend_col(ax, 900, 92 + 360 + 70, [(INK, '-', t['al'], 2.2), (ORANGE, (0, (5, 3)), t['af'], 2.2)], step=28)
    # (c) エッジ水深の床
    c = plot_axes(fig, 1390, 92, 340, 360)
    S = np.logspace(-4, -1, 400)
    qm = 2.0; qc = 0.41421356 * qm; nm = 0.035
    hc = (qm**2 / 9.8)**(1 / 3)
    hn = (qc * nm / np.sqrt(S))**0.6
    sst = (qc * nm / hc**(5 / 3))**2
    c.fill_between(S, hn, hc, where=S >= sst, color=BAD, alpha=.13, lw=0)
    c.plot(S, np.full_like(S, hc), color=ORANGE, lw=1.6, ls=(0, (5, 3)))
    c.plot(S, hn, color=BLUE, lw=1.6, ls=(0, (5, 3)))
    c.plot(S, np.minimum(hc, hn), color=INK, lw=2.6)
    c.axvline(sst, color=MUTED, lw=.9, ls=':')
    c.text(sst * 1.12, 1.9, '$S^*$', fontsize=10, color=MUTED, va='top')
    c.set_xscale('log'); c.set_xlim(1e-4, 1e-1); c.set_ylim(0, 2.0)
    style_axes(c, t['xc'], t['yc'])
    legend_col(ax, 1390, 92 + 360 + 70, [(ORANGE, (0, (5, 3)), t['hc'], 1.6), (BLUE, (0, (5, 3)), t['hn'], 1.6),
                                         (INK, '-', t['fl'], 2.6), ('#f2c9c5', '-', t['ex'], 7)], step=28)
    y = bullets(ax, 48, 92 + 360 + 70 + 4 * 28 + 22, t['notes'], 1704)
    fit_height(fig, ax, footer(ax, y + 4, t['foot']))
    return fig

def draw(lang):
    out = []
    with drawing_style():
        out.append(export(build_culvert(lang), 'hydraulics_culvert', lang))
        out.append(export(build_coef(lang), 'hydraulics_coef', lang))
        out.append(export(build_rating(lang), 'hydraulics_rating', lang))
        out.append(export(build_edge(lang), 'hydraulics_edge', lang))
        out.append(export(build_inflow(lang), 'hydraulics_inflow', lang))
    return out[-1]
