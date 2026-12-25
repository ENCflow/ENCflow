"""地下水の章(docs/users_guide/gwflow.md)の説明の図。全体像の図(gwflow_layers)は fig_gwflow.py。

Regenerate only these figures with make_guide_figs.py gwflow_detail.

図 2(gwflow_lateral): 側方流動の水頭と Hg の読み方。(a) 1 セルの柱で、柱状換算水深 h_g(出力 Hg)・飽和帯厚
h_g/s_y・地下水位 z − s_d + h_g/s_y・容量 s_d s_y の関係(s_d = 1 m・s_y = 0.2 の例)。(b) 斜面の縦断で、セルの
水頭 H = (z − s_d) + h_g/s_y と側方流、飽和したセルの H = z + h と湧出(m_gwflow_lateral のヘッダ)。
図 3(gwflow_conduit): 管路連続体層の地表交換(流入の堰式・オリフィス式と噴出)と吐口(海側・陸側)
(m_gwflow_conduit のヘッダ)。
図 4(gwflow_frost): 凍結指数と低減係数。説明のために合成した日平均気温(年周期の余弦と 3 つの正弦の揺らぎ。
観測でも計算結果でもない)で、m_gwflow_frost と同じ式(凍結は T_f − T_a、融解は c_t 倍、0 と fro_fimax で
クリップ)を日ごとに積算する。(d) は積雪断熱の倍率 exp(−w/w_0)。データ不要。
図 5(gwflow_bed): 河床交換能の 2 つの形を、3 セル幅の河道の横断で比べる。(a) 上限形、(b) 漏水係数形の
つながった河川、(c) 同じく切り離された河川(m_gwflow_bed・m_gwflow_lateral・m_gwflow_greenampt)。
図 6(gwflow_wall): 薄い止水壁。(a) 番号の地図と壁の立つ面(番号の大きい側のセルの値を使う。天端が帯水層の底より
低い面には壁がない)、(b) 天端より上と下の流れの縦断(m_gwflow_wall・m_gwflow_lateral の gw_wall_factor)。
図の番号は gwflow.md の節の順(側方流動・管路連続体層・凍土・河床交換能・薄い止水壁)。
"""
from _terms import *

SAT = '#bcd3ee'     # 飽和した土(地下水)
ROCK = '#c9c3b7'    # 土層の下


def vdim(ax, x, y0, y1, color, lw=1.1):
    """縦の寸法線(両端に矢じり)。"""
    ax.add_patch(FancyArrowPatch((x, y0), (x, y1), arrowstyle='<->', mutation_scale=9, color=color,
                                 lw=lw, shrinkA=0, shrinkB=0, zorder=12))


def biarrow(ax, a, b, color, lw=1.6, size=10, z=11):
    """両向きの矢印。"""
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle='<|-|>', mutation_scale=size, color=color, lw=lw,
                                 shrinkA=0, shrinkB=0, zorder=z))


def wt_mark(ax, x, y, color=BLUE, s=6.5):
    """地下水面・水位の記号 ▽(下の頂点が水面に接する)。"""
    ax.add_patch(Polygon([(x - s, y - 1.7 * s), (x + s, y - 1.7 * s), (x, y)], closed=True, fc='white',
                         ec=color, lw=1.2, zorder=15))


def poly(ax, pts, fill, z=2, edge='none', lw=1.0):
    ax.add_patch(Polygon(pts, closed=True, fc=fill, ec=edge, lw=lw, zorder=z))


def legend_lines(ax, x, y, items, size=9.4, step=30):
    """(色, 線種, 太さ, 名前) の凡例を 1 行ずつ置く(グラフの外)。次の行の y を返す。"""
    for color, ls, lw, label in items:
        line(ax, [(x, y + 11), (x + 44, y + 11)], color, lw, ls=ls)
        text(ax, x + 56, y, label, size, color=INK)
        y += step
    return y


def notes(ax, x, y, items, width, size=9.6, color=INK, gap=8):
    """段落を順に置き、最後の下端の y を返す。"""
    for s in items:
        y = mparagraph(ax, x, y, s, width, size, color) + gap
    return y


def fit_height(fig, ax, h):
    """説明用キャンバスの高さを h ピクセルに詰める(1 データ単位 = 1 ピクセルのまま)。
    グラフの軸は上端からの位置と高さ(ピクセル)を保つ(fig_dry_head_cap と同じ)。"""
    h0 = fig.get_size_inches()[1] * fig.dpi
    boxes = [(a, a.get_position()) for a in fig.axes if a is not ax]
    fig.set_size_inches(fig.get_size_inches()[0], h / fig.dpi)
    ax.set_ylim(h, 0)
    for a, bx in boxes:
        top = (1 - bx.y1) * h0; hp = bx.height * h0
        a.set_position([bx.x0, 1 - (top + hp) / h, bx.width, hp / h])


# ---------------------------------------------------------------- 図 2 側方流動
TL = {'ja': {
 'a': '(a) Hg と地下水位(1 セルの柱)',
 'b': '(b) 斜面の水頭 H と側方流(縦断)',
 'sd': '土層厚\n$s_d$ = 1 m', 'ground': '地盤 $z$', 'unsat': '不飽和',
 'wt': '地下水位\n$z - s_d + h_g/s_y$', 'sat': '飽和帯厚\n$h_g/s_y$ = 0.5 m',
 'eq': '同じセルの水だけを\n底に集めた深さ',
 'hg': '$h_g$ = 0.1 m\n(出力 Hg)', 'cap': '容量\n$s_d\\,s_y$ = 0.2 m',
 'bottom': '土層の底 $z - s_d$',
 'H': '水頭 $H = (z - s_d) + h_g/s_y$\n(▽。セルの値)',
 'Hsat': '$H = z + h$\n(飽和したセル)',
 'seep': '湧出', 'soil': '土層', 'gw': '地下水(飽和帯)', 'q': '側方流(8 方向の辺ごと)\n'
 '$q = K_{sh}\\,h_e\\,\\frac{H_c - H_n}{\\Delta s}\\,L$',
 'cell': '1 セル',
 'na': ['Hg(出力 Hg0001…)は水量をセル面積で割った柱状換算水深で、地下水位でも飽和帯厚でもない。'
        '飽和帯厚 = $h_g/s_y$、地下水位 = $z - s_d + h_g/s_y$、容量 = $s_d\\,s_y$($s_y$ は sy0。'
        '例は既定の 0.2 と、地下水が要るときの既定の $s_d$ = 1 m)。'],
 'nb': ['水頭 $H$ の差で流れる。$H$ には土層の底の高さが入るので、斜面では $h_g$ が同じでも下流へ流れる。',
        '界面の厚さ $h_e$ は両セルの飽和帯厚の平均を上流側の厚さで頭打ちにした値で、上流が乾いていれば流れない'
        '($L$: 通過幅、$\\Delta s$: 中心間の距離)。',
        '飽和したセルだけ地表の水深 $h$ を $H$ に足す(不飽和のセルの湛水は足さない)。容量 $s_d\\,s_y$ を'
        '超えた分は地表へ湧出する(再帰流)。',
        '鉛直方向の水頭の分布は解かない(Boussinesq 方程式の前提)。'],
 'foot': '模式図。寸法と値は例で、計算結果ではない。'},
 'en': {
 'a': '(a) Hg and the water table (one cell column)',
 'b': '(b) Head H and lateral flow on a slope (long section)',
 'sd': 'soil depth\n$s_d$ = 1 m', 'ground': 'ground $z$', 'unsat': 'unsaturated',
 'wt': 'water table\n$z - s_d + h_g/s_y$', 'sat': 'saturated\nthickness\n$h_g/s_y$ = 0.5 m',
 'eq': 'depth of the same cell\'s\nwater gathered at the bottom',
 'hg': '$h_g$ = 0.1 m\n(output Hg)', 'cap': 'capacity\n$s_d\\,s_y$ = 0.2 m',
 'bottom': 'soil bottom $z - s_d$',
 'H': 'head $H = (z - s_d) + h_g/s_y$\n(▽; cell value)',
 'Hsat': '$H = z + h$\n(saturated cell)',
 'seep': 'exfiltration', 'soil': 'soil', 'gw': 'groundwater (saturated zone)',
 'q': 'lateral flow (per edge, 8 directions)\n$q = K_{sh}\\,h_e\\,\\frac{H_c - H_n}{\\Delta s}\\,L$',
 'cell': '1 cell',
 'na': ['Hg (output Hg0001...) is a column-equivalent depth, the water volume divided by the cell area. It is '
        'neither the water table nor the saturated thickness. Saturated thickness = $h_g/s_y$, water table = '
        '$z - s_d + h_g/s_y$, capacity = $s_d\\,s_y$ ($s_y$ is sy0; the example uses the default 0.2 and the '
        'default $s_d$ = 1 m used when groundwater needs a soil depth).'],
 'nb': ['Water flows down the difference in head $H$. $H$ includes the elevation of the soil bottom, so on a '
        'slope water flows downhill even where $h_g$ is the same.',
        'The interface thickness $h_e$ is the mean saturated thickness of the two cells, capped by the upstream '
        'one; a dry upstream cell sends nothing ($L$: passage width, $\\Delta s$: distance between centres).',
        'Only a saturated cell adds its surface water depth $h$ to $H$ (ponding on an unsaturated cell is not '
        'added). Water above the capacity $s_d\\,s_y$ exfiltrates to the surface (return flow).',
        'The vertical distribution of head is not solved (the assumption of the Boussinesq equation).'],
 'foot': 'Schematic. Dimensions and values are examples, not computed results.'}}


def lateral_column(ax, t):
    x0, w, yg, yb, ywt = 165, 130, 150, 450, 300        # 1 m = 300 px。s_d = 1 m、飽和 0.5 m
    rect(ax, x0 - 12, yb, w + 24, 18, ROCK, zorder=1)
    rect(ax, x0, yg, w, yb - yg, SOIL, zorder=2)
    rect(ax, x0, ywt, w, yb - ywt, SAT, zorder=3)
    line(ax, [(x0 - 12, yg), (x0 + w + 12, yg)], INK, 1.3, z=6)
    line(ax, [(x0, yg), (x0, yb)], RULE, .9, z=5); line(ax, [(x0 + w, yg), (x0 + w, yb)], RULE, .9, z=5)
    line(ax, [(x0, ywt), (x0 + w, ywt)], BLUE, 1.4, z=7)
    line(ax, [(x0 - 12, yb), (x0 + w + 12, yb)], BED, 1.1, z=6)
    wt_mark(ax, x0 + w / 2, ywt)
    text(ax, x0 + w / 2, (yg + ywt) / 2, t['unsat'], 9.4, MUTED, ha='center', va='center')
    vdim(ax, x0 - 22, yg, yb, MUTED)
    text(ax, x0 - 32, (yg + yb) / 2, t['sd'], 9.6, ha='right', va='center')
    xr = x0 + w + 20
    text(ax, xr + 10, yg, t['ground'], 9.6, va='center')
    line(ax, [(x0 + w, ywt), (xr + 4, ywt)], BLUE, 1.0, ls=(0, (3, 2)), z=7)
    text(ax, xr + 10, ywt - 4, t['wt'], 9.6, BLUE, va='bottom')
    vdim(ax, xr, ywt, yb, BLUE)
    text(ax, xr + 10, (ywt + yb) / 2, t['sat'], 9.6, BLUE, va='center')
    # 同じセルの水だけを集めた柱
    x1 = 560
    rect(ax, x1, yg, w, yb - yg, 'white', MUTED, .9, ls=(0, (4, 3)), zorder=2)
    rect(ax, x1, yb - 30, w, 30, WATER, zorder=3)
    line(ax, [(x1, yb - 30), (x1 + w, yb - 30)], BLUE, 1.4, z=7)
    line(ax, [(x1, yb - 60), (x1 + w, yb - 60)], ORANGE, 1.2, ls=(0, (4, 3)), z=7)
    rect(ax, x1 - 12, yb, w + 24, 18, ROCK, zorder=1)
    line(ax, [(x1 - 12, yb), (x1 + w + 12, yb)], BED, 1.1, z=6)
    text(ax, x1 + w / 2, yg - 8, t['eq'], 9.6, ha='center', va='bottom')
    text(ax, x1 + w + 10, yb - 15, t['hg'], 9.6, BLUE, va='center')
    text(ax, x1 + w + 10, yb - 75, t['cap'], 9.6, ORANGE, va='center')
    text(ax, x0 - 12, yb + 24, t['bottom'], 9.4, MUTED)


def lateral_slope(ax, t):
    X0, CW, N = 880, 120, 6
    xc = [X0 + CW / 2 + CW * i for i in range(N)]
    zc = [10.0, 9.4, 8.8, 8.2, 7.6, 7.2]
    hgw = [0.2, 0.3, 0.42, 0.58, 0.8, 1.0]
    Y = lambda z: 150 + (10.3 - z) * 80                  # 1 m = 80 px
    xe = X0 + N * CW
    xs = [X0] + xc + [xe]
    zg = [10.3] + zc + [7.2]
    zb = [z - 1.0 for z in zg]
    zw = [zb[0] + 0.15] + [zb[i + 1] + hgw[i] for i in range(N)] + [7.2]
    g = [(x, Y(z)) for x, z in zip(xs, zg)]
    b = [(x, Y(z)) for x, z in zip(xs, zb)]
    w = [(x, Y(z)) for x, z in zip(xs, zw)]
    poly(ax, g + b[::-1], SOIL, 1)
    poly(ax, w + b[::-1], SAT, 2)
    poly(ax, b + [(x, y + 18) for x, y in b[::-1]], ROCK, 1)
    line(ax, g, INK, 1.3, z=6); line(ax, b, BED, 1.1, z=6); line(ax, w, BLUE, 1.4, z=7)
    # 谷の地表水(水位 7.3 m。地盤 7.6 → 7.2 の間で 7.3 になる点から右)
    xa = xc[4] + 0.75 * CW
    poly(ax, [(xa, Y(7.3)), (xe, Y(7.3)), (xe, Y(7.2)), (xc[5], Y(7.2))], WATER, 4)
    line(ax, [(xa, Y(7.3)), (xe, Y(7.3))], BLUE, 1.3, z=7)
    # セルの境界と 1 セルの幅
    for k in range(N + 1):
        x = X0 + k * CW
        yg = np.interp(x, xs, [Y(z) for z in zg]); yb = np.interp(x, xs, [Y(z) for z in zb])
        line(ax, [(x, yg), (x, yb + 18)], MUTED, .8, ls=(0, (2, 3)), z=5)
    ax.add_patch(FancyArrowPatch((X0, 132), (X0 + CW, 132), arrowstyle='|-|', mutation_scale=4, color=MUTED,
                                 lw=.9, shrinkA=0, shrinkB=0, zorder=12))
    text(ax, X0 + CW / 2, 126, t['cell'], 9.2, MUTED, ha='center', va='bottom')
    # 水頭 ▽
    for i in range(N - 1):
        wt_mark(ax, xc[i], Y(zw[i + 1]))
    wt_mark(ax, xc[5], Y(7.3))
    # 側方流
    mids = [(Y(zb[i + 1]) + Y(zw[i + 1])) / 2 for i in range(N)]
    for i in range(N - 1):
        arrow(ax, [(xc[i] + 18, mids[i]), (xc[i + 1] - 18, mids[i + 1])], BLUE, 1.7, size=11)
    # 湧出
    for dx in (-36, 34):
        arrow(ax, [(xc[5] + dx, Y(6.55)), (xc[5] + dx, Y(7.62))], GREEN, 1.7, size=11, z=16)
    text(ax, xc[5] + 48, Y(7.62) - 4, t['seep'], 9.8, GREEN, va='center', weight='bold')
    text(ax, xe, Y(7.3) - 60, t['Hsat'], 9.4, BLUE, ha='right', va='bottom')
    line(ax, [(xc[5] + 14, Y(7.3) - 56), (xc[5] + 3, Y(7.3) - 13)], MUTED, .8, z=14)
    # ラベル
    text(ax, X0 + 18, Y(10.05), t['soil'], 9.6, MUTED, va='top')
    text(ax, 1112, 474, t['gw'], 9.6, BLUE, va='top')
    line(ax, [(1200, 470), (xc[3] - 6, (Y(zb[4]) + Y(zw[4])) / 2 + 6)], MUTED, .8, z=14)
    hx, hy = xc[3], Y(zw[4])
    line(ax, [(hx + 4, hy - 12), (hx + 44, Y(9.25))], MUTED, .8, z=14)
    text(ax, hx + 48, Y(9.25), t['H'], 9.6, INK, va='bottom')
    text(ax, X0, Y(7.0), t['q'], 9.6, BLUE, va='top')
    text(ax, 1110, np.interp(1110, xs, [Y(z) for z in zg]) - 10, t['ground'], 9.4, MUTED, va='bottom')
    text(ax, xe, Y(6.2) + 26, t['bottom'], 9.4, MUTED, ha='right', va='top')


def build_lateral(lang):
    t = TL[lang]
    fig, ax = canvas(1000)
    text(ax, 48, 30, t['a'], 12.5, weight='bold')
    text(ax, 840, 30, t['b'], 12.5, weight='bold')
    lateral_column(ax, t)
    lateral_slope(ax, t)
    ya = notes(ax, 48, 560, t['na'], 730)
    yb = notes(ax, 840, 560, t['nb'], 912)
    y = max(ya, yb) + 16
    line(ax, [(48, y), (1752, y)], RULE, .9)
    text(ax, 48, y + 12, t['foot'], 9.0, MUTED)
    fit_height(fig, ax, y + 48)
    return fig


# ---------------------------------------------------------------- 図 5 河床交換能
TB = {'ja': {
 'a': '(a) 上限形(f_gwbed = 1)', 'b': '(b) 漏水係数形(f_gwbed = 2)・つながった河川',
 'c': '(c) 漏水係数形・切り離された河川',
 'bank': '河岸', 'chan': '河道',
 'va': '鉛直: 浸透能の $K$ を $k_{bed}$ に(片向き)', 'vb': '鉛直: 制限なし(満たす)', 'vc': '鉛直: $K_b + \\lambda h$',
 'M': '$M$', 'd': '$d$', 'inner': '内側の\nセル',
 'ka': [('down', ORANGE, '鉛直: 河道のすべてのセルで浸透能の $K$ を $k_{bed}$ に置き換える(Green-Ampt では吸引の項が'
               '残る)'),
        ('bi', BLUE, '河岸の辺: $|q| \\leq k_{bed}\\,L\\,h_e$(両向き)'),
        ('bi', MUTED, '河道同士の辺: 制限なし')],
 'kb': [('down', ORANGE, '鉛直: 浸透能で制限せず、地表の水で満たす'),
        ('band', BLUE, '河岸の辺: 帯水層と河岸の層 $1/\\lambda$ の直列'),
        ('bi', MUTED, '河道同士の辺: 制限なし'),
        ('dot', MUTED, '河床から $M = K_b/\\lambda$ の深さ(地下水面がこれより浅い)')],
 'kc': [('down', ORANGE, '鉛直: $K_b + \\lambda h$ で浸透($h$: 河道の水深)'),
        ('band', BLUE, '河岸の辺: (b) と同じ'),
        ('bi', MUTED, '河道同士の辺: 制限なし'),
        ('dot', MUTED, '河床から $M$ の深さ(地下水面 $d$ がこれより深い)')],
 'na': ['$k_{bed}$ = 0 で不浸透。河岸へ出る水は河道セルの地下から引かれ、補給は次の刻みの鉛直'
        '(浸透能 × セルの面積)までなので、入りと戻りが非対称になる。層 2・管路層の側方流は制限しない。'],
 'nb': ['河岸の辺の Darcy 流量に $\\lambda d_\\perp/(\\lambda d_\\perp + K_{sh})$ を掛ける。正方格子で通水能 '
        '$K_{sh}\\,b/(\\Delta + a)$、$a = K_{sh}/\\lambda$(Hall & Moench の streambank leakance)。'
        'つながりの判定と満たす扱いは独自の簡略化。',
        '3 セル幅以上の河道の内側のセルは河岸の辺を持たず、その下では河床の抵抗が効かない。'],
 'nc': ['$K_b + \\lambda h$ は MODFLOW RIV の頭打ち $\\lambda(h + M)$ の柱状量版。$d$ が $M$ をまたぐと扱いが'
        '不連続に変わり、つながった瞬間に最大 $M\\,s_y$ の水が 1 刻みで移る。漏水係数形の鉛直は Green-Ampt '
        'だけで使える。'],
 'foot': '模式図(3 セル幅の河道の横断。セルの数・水位・寸法は例)。'},
 'en': {
 'a': '(a) Limit form (f_gwbed = 1)', 'b': '(b) Leakance form (f_gwbed = 2): connected',
 'c': '(c) Leakance form: disconnected',
 'bank': 'bank', 'chan': 'channel',
 'va': 'vertical: $K$ of the capacity → $k_{bed}$ (one way)', 'vb': 'vertical: no limit (fills)',
 'vc': 'vertical: $K_b + \\lambda h$',
 'M': '$M$', 'd': '$d$', 'inner': 'inner\ncell',
 'ka': [('down', ORANGE, 'vertical: $K$ of the infiltration capacity replaced by $k_{bed}$ in all channel '
                                'cells (Green-Ampt keeps its suction term)'),
        ('bi', BLUE, 'bank edges: $|q| \\leq k_{bed}\\,L\\,h_e$ (both ways)'),
        ('bi', MUTED, 'channel-channel edges: no limit')],
 'kb': [('down', ORANGE, 'vertical: no capacity limit; surface water fills the column'),
        ('band', BLUE, 'bank edges: aquifer and bank layer $1/\\lambda$ in series'),
        ('bi', MUTED, 'channel-channel edges: no limit'),
        ('dot', MUTED, 'depth $M = K_b/\\lambda$ below the bed (water table above it)')],
 'kc': [('down', ORANGE, 'vertical: infiltration at $K_b + \\lambda h$ ($h$: channel depth)'),
        ('band', BLUE, 'bank edges: as in (b)'),
        ('bi', MUTED, 'channel-channel edges: no limit'),
        ('dot', MUTED, 'depth $M$ below the bed (water table depth $d$ below it)')],
 'na': ['$k_{bed}$ = 0 makes the bed impervious. Water leaving through a bank is drawn from the channel cell\'s '
        'groundwater, and its refill is the next step\'s vertical inflow (up to the infiltration capacity × cell '
        'area), so '
        'inflow and return are asymmetric. Lateral flow in layer 2 and the conduit layer is not limited.'],
 'nb': ['The Darcy flux on a bank edge is multiplied by $\\lambda d_\\perp/(\\lambda d_\\perp + K_{sh})$. On a '
        'square grid the conductance is $K_{sh}\\,b/(\\Delta + a)$ with $a = K_{sh}/\\lambda$ (the streambank '
        'leakance of Hall & Moench). The connection test and the filling are ENCflow\'s own simplification.',
        'In a channel 3 or more cells wide, the inner cells have no bank edge, so no bed resistance acts '
        'below them.'],
 'nc': ['$K_b + \\lambda h$ is the column form of the MODFLOW RIV cap $\\lambda(h + M)$. When $d$ crosses $M$ '
        'the treatment switches abruptly: at the moment of connection up to $M\\,s_y$ of water moves in one '
        'step. The vertical part of the leakance form works only with Green-Ampt.'],
 'foot': 'Schematic (cross-section of a channel 3 cells wide; number of cells, water levels and sizes are '
         'examples).'}}


def bed_key(ax, x, y, items, width, size=9.4, step=8):
    """凡例: 記号(下向き矢印・両向き矢印・帯つき両向き矢印・点線)と説明。次の行の y を返す。"""
    for kind, col, label in items:
        yc = y + 11
        if kind == 'down':
            arrow(ax, [(x + 22, yc - 10), (x + 22, yc + 10)], col, 1.6, size=9)
        elif kind == 'dot':
            line(ax, [(x, yc), (x + 44, yc)], col, 1.2, ls=(0, (2, 2.5)))
        else:
            biarrow(ax, (x, yc), (x + 44, yc), col, 1.5, 9)
            if kind == 'band':
                rect(ax, x + 19, yc - 10, 6, 20, BED, zorder=12)
        y = mparagraph(ax, x + 56, y, label, width - 56, size, INK) + step
    return y


def bed_section(ax, X, t, mode):
    """3 セル幅の河道の横断。mode: 'a' 上限形 / 'b' つながった / 'c' 切り離された。"""
    CW, x0 = 104, X + 14
    yg, yb, yw, ybot = 128, 172, 145, 390
    xe = [x0 + CW * k for k in range(6)]
    wt_ch = {'a': 262, 'b': yb, 'c': 300}[mode]
    wt_bk = {'a': 300, 'b': 300, 'c': 322}[mode]
    yM = yb + 52
    for i in range(5):
        top = yb if 1 <= i <= 3 else yg
        wt = wt_ch if 1 <= i <= 3 else wt_bk
        rect(ax, xe[i], top, CW, ybot - top, SOIL, zorder=1)
        rect(ax, xe[i], wt, CW, ybot - wt, SAT, zorder=2)
        line(ax, [(xe[i], wt), (xe[i + 1], wt)], BLUE, 1.3, z=7)
    rect(ax, xe[1], yw, 3 * CW, yb - yw, WATER, zorder=3)
    line(ax, [(xe[1], yw), (xe[4], yw)], BLUE, 1.3, z=7)
    rect(ax, xe[0] - 6, ybot, 5 * CW + 12, 16, ROCK, zorder=1)
    line(ax, [(xe[0] - 6, yg), (xe[1], yg), (xe[1], yb), (xe[4], yb), (xe[4], yg), (xe[5] + 6, yg)], INK, 1.3, z=8)
    line(ax, [(xe[0] - 6, ybot), (xe[5] + 6, ybot)], BED, 1.1, z=6)
    for k in (2, 3):
        line(ax, [(xe[k], yb), (xe[k], ybot)], MUTED, .8, ls=(0, (2, 3)), z=5)
    for k in (0, 5):
        line(ax, [(xe[k], yg), (xe[k], ybot)], MUTED, .8, ls=(0, (2, 3)), z=5)
    for i, key in enumerate(['bank', 'chan', 'chan', 'chan', 'bank']):
        text(ax, xe[i] + CW / 2, ybot + 22, t[key], 9.2, MUTED, ha='center')
    # 河岸の層(漏水係数形)
    if mode in 'bc':
        for k in (1, 4):
            rect(ax, xe[k] - 3.5, yb, 7, ybot - yb, BED, zorder=9)
    # 側方の矢印
    yl = 352
    for k in (1, 4):
        biarrow(ax, (xe[k] - 32, yl), (xe[k] + 32, yl), BLUE, 1.6, 10, z=11)
    for k in (2, 3):
        biarrow(ax, (xe[k] - 26, yl), (xe[k] + 26, yl), MUTED, 1.4, 9, z=11)
    # 鉛直の矢印
    yto = {'a': wt_ch - 8, 'b': yb + 40, 'c': wt_ch - 8}[mode]
    for i in (1, 2, 3):
        arrow(ax, [(xe[i] + CW / 2, yw + 4), (xe[i] + CW / 2, yto)], ORANGE, 1.7, size=11, z=13)
    text(ax, (xe[1] + xe[4]) / 2, yg - 14, t['v' + mode], 9.8, ORANGE, ha='center', va='bottom', weight='bold')
    # M と d
    if mode in 'bc':
        line(ax, [(xe[1] + 4, yM), (xe[4] - 4, yM)], MUTED, 1.2, ls=(0, (2, 2.5)), z=12)
        vdim(ax, xe[1] + 20, yb, yM, MUTED, 1.0)
        text(ax, xe[1] + 26, (yb + yM) / 2, t['M'], 9.6, MUTED, va='center')
    if mode == 'b':
        text(ax, xe[2] + CW / 2, 296, t['inner'], 9.0, MUTED, ha='center', va='center')
    if mode == 'c':
        vdim(ax, xe[4] - 20, yb, wt_ch, MUTED, 1.0)
        text(ax, xe[4] - 26, (yb + wt_ch) / 2 + 18, t['d'], 9.6, MUTED, ha='right', va='center')


def build_bed(lang):
    t = TB[lang]
    fig, ax = canvas(1100)
    W, gap = 548, 30
    ys = []
    for k, mode in enumerate('abc'):
        X = 48 + k * (W + gap)
        text(ax, X, 30, t[mode], 12, weight='bold')
        bed_section(ax, X, t, mode)
        y = bed_key(ax, X, 448, t['k' + mode], W)
        y = notes(ax, X, y + 8, t['n' + mode], W, 9.4, MUTED)
        ys.append(y)
    y = max(ys) + 10
    line(ax, [(48, y), (1752, y)], RULE, .9)
    text(ax, 48, y + 12, t['foot'], 9.0, MUTED)
    fit_height(fig, ax, y + 48)
    return fig


# ---------------------------------------------------------------- 図 3 管路連続体層
TC = {'ja': {
 'a': '(a) 地表交換(枡・人孔・吸込穴の密度 $N$ > 0 のセル)', 'b': '(b) 吐口(fn_gwc_outfall のセル)',
 's1': '① 流入(満管でない)', 's2': '② 流入(満管)', 's3': '③ 噴出(被圧で $H_c > H_s$)',
 'f1': '堰: $q = N\\,c_w\\,h^{3/2}$', 'f2': 'オリフィス: $q = N\\,c_o\\sqrt{2g\\,\\Delta H}$',
 'f3': 'オリフィス: $q = N\\,c_o\\sqrt{2g\\,\\Delta H}$',
 'Hs': '$H_s = z + h$', 'Hc': '$H_c$', 'dH': '$\\Delta H$', 'pipe': '管路', 'inlet': '枡・人孔',
 'o1': '① 海に隣接する吐口', 'o2': '② 陸側の吐口(坑口・暗渠の出口)',
 'tide': '潮位\n(隣の海域\nセルの最低水位)', 'out1': '系外へ',
 'out2': '地表の流れへ', 'flap': 'フラップ',
 'ocell_sea': '吐口のセル(陸)', 'ocell': '吐口のセル', 'zinv': '管底 = 地表 $z$',
 'recv': '受け水頭 $z + h$',
 'fo': 'オリフィス: $q = c_a\\sqrt{2g\\,\\Delta H}$($H_c$ > 受け水頭のときだけ)',
 'na': ['流入は地表の水位 $H_s$ が管路の水頭 $H_c$ より高いとき。量は両者が等しくなる量までで止める'
        '(振動を防ぐ)。',
        '$H_c$ は満管まで $z_b + h_{gc}/s_y$、満管を超えると疑似スロット $s_{slot}$ で急に上がる(図の'
        '縦穴の水位)。噴出は被圧($h_{gc} > c$)のときだけで、量は被圧の分 $h_{gc} - c$ と等化の量まで。',
        '縦穴と管は 1 セルの管網を代表させた模式で、個々の枡や管は追跡しない(連続体)。'],
 'nb': ['フラップ付きで逆流しない。$c_a$ は fn_gwc_outfall の Cd·A。吐口は管路のある陸のセルに置く'
        '(海のセルに置くと止まる)。',
        '① 8 近傍に海があれば、受け水頭は隣の海の最も低い水位(潮位)で、放流は系外へ出て S_total が減る。'
        '潮位より低い水頭の水は吐けない(排水ポンプと組み合わせる)。',
        '② 海がなければ、受け水頭は自セルの地表水位 $z + h$ で、$H_c$ がそれを超えたときだけ開き、放流は'
        '地表の流れになる。図のように吐口のセルの管底を地表に合わせれば(fn_gwc_bot)満管を待たずに流れ出るが、'
        '地表より深い管(既定は管底 = $z$ − 3 m)は、被圧で $H_c$ が $z + h$ を超えるまで開かない。',
        '吐口は $\\Delta t_s$ に 1 回で、1 回に抜けるのは $H_c$ を受け水頭まで下げる量まで。受け水頭が管頂より'
        '高いときは疑似スロットの水だけなので、流量はそれ ÷ $\\Delta t_s$ で頭打ちになる。'],
 'foot': '模式図。寸法・水位は例で、管路層の貯留 $h_{gc}$ の容量 $c$ を管の断面に見立てて描いた。'},
 'en': {
 'a': '(a) Surface exchange (cells with inlet density $N$ > 0)', 'b': '(b) Outfall (cells of fn_gwc_outfall)',
 's1': '① inflow (not full)', 's2': '② inflow (pipe-full)', 's3': '③ eruption ($H_c > H_s$)',
 'f1': 'weir: $q = N\\,c_w\\,h^{3/2}$', 'f2': 'orifice: $q = N\\,c_o\\sqrt{2g\\,\\Delta H}$',
 'f3': 'orifice: $q = N\\,c_o\\sqrt{2g\\,\\Delta H}$',
 'Hs': '$H_s = z + h$', 'Hc': '$H_c$', 'dH': '$\\Delta H$', 'pipe': 'conduit', 'inlet': 'inlet',
 'o1': '① outfall next to the sea', 'o2': '② land outfall (adit, culvert)',
 'tide': 'tide (lowest\nlevel of the\nadjacent sea\ncells)', 'out1': 'out of domain',
 'out2': 'to surface flow', 'flap': 'flap',
 'ocell_sea': 'outfall cell (land)', 'ocell': 'outfall cell', 'zinv': 'invert = ground $z$',
 'recv': 'receiving head $z + h$',
 'fo': 'orifice: $q = c_a\\sqrt{2g\\,\\Delta H}$ (only when $H_c$ > receiving head)',
 'na': ['Inflow occurs when the surface level $H_s$ is above the conduit head $H_c$, and stops once the two '
        'are equal (which prevents oscillation).',
        '$H_c$ is $z_b + h_{gc}/s_y$ up to a full conduit and rises steeply above it through the pseudo-slot '
        '$s_{slot}$ (the level in the shaft). Eruption occurs only when pressurized ($h_{gc} > c$), up to the '
        'excess $h_{gc} - c$ and the equalising amount.',
        'The shaft and pipe stand for the conduit network of one cell; individual inlets and pipes are not '
        'tracked (continuum).'],
 'nb': ['A flap prevents backflow. $c_a$ is the Cd·A of fn_gwc_outfall. An outfall goes on a land cell with '
        'a conduit (on a sea cell the run stops).',
        '① With a sea cell among the 8 neighbours, the receiving head is the lowest adjacent sea level (the '
        'tide); the discharge leaves the domain and S_total falls. Water whose head is below the tide cannot '
        'drain by gravity (combine with a pump).',
        '② Otherwise the receiving head is the own cell\'s surface level $z + h$: the outfall opens only when '
        '$H_c$ exceeds it, and the discharge becomes surface flow. With the invert of the outfall cell set at the '
        'ground (fn_gwc_bot), as drawn, water flows out before the conduit is full; a conduit below the ground '
        '(default invert $z$ − 3 m) opens only when pressurized above $z + h$.',
        'The outfall runs once per $\\Delta t_s$ and releases at most the amount that lowers $H_c$ to the '
        'receiving head. When the receiving head is above the crown, that is only pseudo-slot water, so the '
        'discharge is capped at that water ÷ $\\Delta t_s$.'],
 'foot': 'Schematic. Sizes and levels are examples; the capacity $c$ of the conduit storage $h_{gc}$ is drawn '
         'as a pipe section.'}}


def exchange_section(ax, X, t, state):
    """枡・人孔の断面。state 1: 満管でない流入、2: 満管の流入、3: 噴出。"""
    yg, ybot = 200, 370
    xs0, xs1 = X + 140, X + 170          # 縦穴
    yp0, yp1 = 278, 332                  # 管(満管で水頭 = 管頂)
    ys = 172 if state < 3 else 188       # 地表の水位
    rect(ax, X, yg, 310, ybot - yg, SOIL, zorder=1)
    rect(ax, X, ys, 310, yg - ys, WATER, zorder=3)
    line(ax, [(X, ys), (X + 310, ys)], BLUE, 1.3, z=7)
    rect(ax, X + 20, yp0, 270, yp1 - yp0, 'white', zorder=4)
    rect(ax, xs0, yg - 1, xs1 - xs0, yp0 - yg + 2, 'white', zorder=4)
    hc = {1: 304, 2: 244, 3: 132}[state]
    if state == 1:
        rect(ax, X + 20, hc, 270, yp1 - hc, WATER, zorder=5)
        line(ax, [(X + 20, hc), (X + 290, hc)], BLUE, 1.2, z=7)
    else:
        rect(ax, X + 20, yp0, 270, yp1 - yp0, WATER, zorder=5)
        rect(ax, xs0, max(hc, yg - 1), xs1 - xs0, yp0 - max(hc, yg - 1) + 1, WATER, zorder=5)
    line(ax, [(X + 20, yp0), (xs0, yp0), (xs0, yg)], INK, 1.2, z=8)
    line(ax, [(xs1, yg), (xs1, yp0), (X + 290, yp0), (X + 290, yp1), (X + 20, yp1), (X + 20, yp0)], INK, 1.2, z=8)
    line(ax, [(X, yg), (xs0, yg)], INK, 1.3, z=8); line(ax, [(xs1, yg), (X + 310, yg)], INK, 1.3, z=8)
    xm = (xs0 + xs1) / 2
    wt_mark(ax, X + 24, ys)
    text(ax, X + 36, ys - 12, t['Hs'], 9.4, BLUE, va='bottom')
    if state == 1:
        arrow(ax, [(xm, ys - 4), (xm, hc - 6)], ORANGE, 1.8, size=11, z=13)
        wt_mark(ax, X + 240, hc)
        text(ax, X + 252, hc + 3, t['Hc'], 9.4, BLUE, va='top')
        text(ax, X + 36, yp0 + 3, t['pipe'], 9.2, MUTED)
        line(ax, [(xs1 + 2, yg + 18), (X + 222, yg + 34)], MUTED, .8, z=14)
        text(ax, X + 226, yg + 26, t['inlet'], 9.2, MUTED)
    else:
        line(ax, [(xs1, hc), (X + 232, hc)], BLUE, 1.0, ls=(0, (3, 2)), z=7)
        wt_mark(ax, X + 220, hc)
        text(ax, X + 236, hc + 3, t['Hc'], 9.4, BLUE, va='top')
        top, bot = (ys, hc) if state == 2 else (hc, ys)
        vdim(ax, X + 272, top, bot, MUTED, 1.0)
        ylab = (yg + hc) / 2 if state == 2 else (top + bot) / 2
        text(ax, X + 280, ylab, t['dH'], 9.4, MUTED, va='center')
        if state == 2:
            arrow(ax, [(xm, ys - 4), (xm, hc - 6)], ORANGE, 1.8, size=11, z=13)
        else:
            line(ax, [(xs0, hc), (xs0, yg)], BLUE, .9, ls=(0, (2, 2)), z=6)
            line(ax, [(xs1, hc), (xs1, yg)], BLUE, .9, ls=(0, (2, 2)), z=6)
            arrow(ax, [(xm, yp0 - 10), (xm, hc - 14)], GREEN, 1.9, size=12, z=13)


def outfall_sea(ax, X, t):
    yg, ybot = 200, 370
    yp0, yp1 = 278, 332
    ytide, hc = 312, 294
    xw = X + 140
    rect(ax, X, yg, xw - X, ybot - yg, SOIL, zorder=1)
    rect(ax, xw, 164, 12, ybot - 164, BED, zorder=6)
    rect(ax, xw + 12, ytide, X + 310 - xw - 12, ybot - ytide, WATER, zorder=2)
    line(ax, [(xw + 12, ytide), (X + 310, ytide)], BLUE, 1.3, z=7)
    rect(ax, xw + 12, ybot, X + 310 - xw - 12, 14, ROCK, zorder=1)
    line(ax, [(X, yg), (xw, yg)], INK, 1.3, z=8)
    rect(ax, X + 10, yp0, xw - X - 10, yp1 - yp0, 'white', zorder=4)
    rect(ax, X + 10, hc, xw + 12 - X - 10, yp1 - hc, WATER, zorder=5)
    line(ax, [(X + 10, hc), (xw + 12, hc)], BLUE, 1.2, z=7)
    line(ax, [(xw + 12, yp0), (X + 10, yp0), (X + 10, yp1), (xw + 12, yp1)], INK, 1.2, z=8)
    rect(ax, xw, yp0, 12, yp1 - yp0, WATER, zorder=7)
    line(ax, [(xw + 12, yp0), (xw + 26, yp1 - 8)], INK, 2.2, z=9)          # 開いたフラップ
    wt_mark(ax, X + 50, hc)
    text(ax, X + 62, hc + 3, t['Hc'], 9.4, BLUE, va='top')
    wt_mark(ax, X + 290, ytide)
    text(ax, X + 310, 234, t['tide'], 9.0, BLUE, ha='right', va='bottom')
    line(ax, [(X + 296, 238), (X + 291, ytide - 14)], MUTED, .8, z=14)
    text(ax, xw + 18, yp0 - 6, t['flap'], 9.0, MUTED, va='bottom')
    arrow(ax, [(xw + 32, 322), (X + 282, 322)], GREEN, 1.9, size=12, z=13)
    text(ax, X + 300, 332, t['out1'], 9.2, GREEN, ha='right', va='top', weight='bold')
    line(ax, [(X + 40, yg), (X + 40, ybot)], MUTED, .8, ls=(0, (2, 3)), z=5)
    bracket(ax, X + 42, xw - 2, 150, t['ocell_sea'])


def bracket(ax, x0, x1, y, label, color=MUTED, size=9.0):
    """水平の括弧(両端に短い縦線)と、その上の中央のラベル。"""
    line(ax, [(x0, y + 6), (x0, y), (x1, y), (x1, y + 6)], color, .9, z=14)
    text(ax, (x0 + x1) / 2, y - 4, label, size, color, ha='center', va='bottom')


def outfall_land(ax, X, t):
    """陸側の吐口。3 つのセル(地盤は平ら)の縦断で、右の吐口のセルの管底を地表に合わせた形(坑口・暗渠の
    出口。fn_gwc_bot)。管路の水頭 H_c が自セルの z + h より高いので開いている。"""
    ybot = 370
    xb = [X, X + 70, X + 140, X + 310]          # セルの境界
    ztop = [200, 236, 306]                       # セルの地盤(右が吐口のセル)
    yp0, yp1 = 256, 306                          # 管頂・管底(管底 = 吐口のセルの地盤)
    hc, yw = 270, 296                            # 管路の水頭 H_c、吐口のセルの地表水位 z + h
    xe = X + 186                                 # 管の出口(フラップ)
    gnd = [(xb[0], ztop[0]), (xb[1], ztop[0]), (xb[1], ztop[1]), (xb[2], ztop[1]), (xb[2], ztop[2]),
           (xb[3], ztop[2])]
    poly(ax, gnd + [(xb[3], ybot), (xb[0], ybot)], SOIL, 1)
    line(ax, gnd[:4] + [(xb[2], yp0)], INK, 1.3, z=8)       # 段差の線は管頂まで(管は段差を抜けて出る)
    line(ax, gnd[4:], INK, 1.3, z=8)
    rect(ax, xb[0] - 6, ybot, xb[3] - xb[0] + 12, 14, ROCK, zorder=1)
    line(ax, [(xb[0] - 6, ybot), (xb[3] + 6, ybot)], BED, 1.1, z=6)
    line(ax, [(xb[1], ztop[1]), (xb[1], ybot)], MUTED, .8, ls=(0, (2, 3)), z=5)
    line(ax, [(xb[2], yp1), (xb[2], ybot)], MUTED, .8, ls=(0, (2, 3)), z=5)
    # 吐口のセルの地表の水(水深 h)
    rect(ax, xe, yw, xb[3] - xe, yp1 - yw, WATER, zorder=3)
    line(ax, [(xe, yw), (xb[3], yw)], BLUE, 1.3, z=7)
    # 管(左のセルでは地表より深く、吐口のセルでは管底が地表に出る)
    rect(ax, X + 8, yp0, xe - X - 8, yp1 - yp0, 'white', zorder=4)
    rect(ax, X + 8, hc, xe - X - 8, yp1 - hc, WATER, zorder=5)
    line(ax, [(X + 8, hc), (xe, hc)], BLUE, 1.2, z=7)
    line(ax, [(xe, yp0), (X + 8, yp0), (X + 8, yp1), (xe, yp1)], INK, 1.2, z=8)
    line(ax, [(xe, yp0), (xe + 14, yp1 - 10)], INK, 2.2, z=9)                # 開いたフラップ
    wt_mark(ax, X + 30, hc)
    text(ax, X + 42, hc + 3, t['Hc'], 9.4, BLUE, va='top')
    wt_mark(ax, X + 298, yw)
    text(ax, xb[3], 226, t['recv'], 9.0, BLUE, ha='right', va='bottom')
    line(ax, [(X + 300, 230), (X + 298, yw - 14)], MUTED, .8, z=14)
    text(ax, xb[2] + 4, yp0 - 4, t['flap'], 9.0, MUTED, va='bottom')
    arrow(ax, [(xe + 18, 301), (X + 286, 301)], GREEN, 1.9, size=11, z=13)
    text(ax, xb[2] + 6, yp1 + 6, t['zinv'], 9.0, MUTED, va='top')
    text(ax, xb[3], yp1 + 30, t['out2'], 9.2, GREEN, ha='right', va='top', weight='bold')
    bracket(ax, xb[2] + 2, xb[3] - 2, 150, t['ocell'])


def build_conduit(lang):
    t = TC[lang]
    fig, ax = canvas(1000)
    text(ax, 48, 30, t['a'], 12, weight='bold')
    text(ax, 1110, 30, t['b'], 12, weight='bold')
    for k in range(3):
        X = 48 + k * 345
        text(ax, X, 74, t['s%d' % (k + 1)], 10.5, weight='bold')
        exchange_section(ax, X, t, k + 1)
        text(ax, X, 388, t['f%d' % (k + 1)], 9.6, ORANGE if k < 2 else GREEN)
    text(ax, 1110, 74, t['o1'], 10.5, weight='bold')
    outfall_sea(ax, 1110, t)
    text(ax, 1440, 74, t['o2'], 10.5, weight='bold')
    outfall_land(ax, 1440, t)
    text(ax, 1110, 388, t['fo'], 9.6, GREEN)
    ya = notes(ax, 48, 436, t['na'], 1000)
    yb = notes(ax, 1110, 436, t['nb'], 642)
    y = max(ya, yb) + 10
    line(ax, [(48, y), (1752, y)], RULE, .9)
    text(ax, 48, y + 12, t['foot'], 9.0, MUTED)
    fit_height(fig, ax, y + 48)
    return fig


# ---------------------------------------------------------------- 図 4 凍土
def synthetic_temperature():
    """説明用の合成した日平均気温(°C)。11/1 を 0 日目とする 200 日。観測ではない。"""
    t = np.arange(200)
    T = (6 - 9 * np.cos(2 * np.pi * (t - 75) / 365) + 2.2 * np.sin(2 * np.pi * t / 9.0 + 0.4)
         + 1.3 * np.sin(2 * np.pi * t / 23 + 1.7) + 0.8 * np.sin(2 * np.pi * t / 4.3 + 2.9))
    return t, T


def frost_index(T, tf=0.0, ct=1.0, fimax=0.0, swe=None, swe0=0.0):
    """m_gwflow_frost と同じ更新を日ごとに(dts = 86400 s)。"""
    fi, out = 0.0, []
    for k, ta in enumerate(T):
        df = tf - ta
        if df < 0.0:
            df *= ct
        if swe0 > 0.0 and swe is not None:
            df *= np.exp(-swe[k] / swe0)
        fi = max(fi + df, 0.0)
        if fimax > 0.0:
            fi = min(fi, fimax)
        out.append(fi)
    return np.array(out)


TF = {'ja': {
 'a': '(a) 日平均気温 $T_a$(説明のために合成した例。観測ではない)',
 'b': '(b) 凍結指数 FI(°C·day)',
 'c': '(c) 低減係数 fac(出力 Ff0001。鉛直浸透能に掛ける)',
 'd': '(d) 積雪断熱の倍率 $e^{-w/w_0}$',
 'ya': '°C', 'yb': 'FI', 'yc': 'fac', 'xd': '積雪水当量 $w$ (m)', 'yd': '倍率',
 'months': ['11月', '12月', '1月', '2月', '3月', '4月', '5月'],
 'tf': '$T_f$ = 0 °C(fro_tf)', 'full': 'fro_fifull = 20', 'cap': 'fro_fimax = 40',
 'nocap': '上限なし(fro_fimax = 0。既定)', 'withcap': '上限 fro_fimax = 40(fro_fifull の 2 倍)',
 'w0': '$w_0$ = fro_swe0 = {} m',
 'notes': ['凍結指数は $T_a < T_f$ の日に $T_f - T_a$ を足し、$T_a \\geq T_f$ の日に $c_t\\,(T_a - T_f)$ を引く'
           '($c_t$ = fro_ct = 1。FI ≥ 0)。実際は gwflow の刻みごとに積算する。',
           '低減係数 fac = max(fro_fmin, 1 − FI/fro_fifull)(ここでは fro_fmin = 0)。FI は出力しない'
           '(gwflow_frost.dat に保存)。',
           '上限を置かないと、長い厳冬で積もった FI を解かすのに春の暖かい日が長く要る。この例では'
           ' fro_fimax = 40 で浸透の戻りが約 1 か月早い。',
           '積雪断熱は凍結と融解の両方を $e^{-w/w_0}$ 倍に遅らせる(fro_swe0 > 0 かつ積雪が有効なとき)。',
           '地温・凍結深・不凍水は解かない度日法。fro_fifull を流出の観測から当てるのが実用的。']},
 'en': {
 'a': '(a) Daily mean air temperature $T_a$ (synthetic example for illustration, not observed)',
 'b': '(b) Freezing index FI (°C·day)',
 'c': '(c) Reduction factor fac (output Ff0001; multiplies the vertical infiltration capacity)',
 'd': '(d) Snow insulation factor $e^{-w/w_0}$',
 'ya': '°C', 'yb': 'FI', 'yc': 'fac', 'xd': 'snow water equivalent $w$ (m)', 'yd': 'factor',
 'months': ['Nov', 'Dec', 'Jan', 'Feb', 'Mar', 'Apr', 'May'],
 'tf': '$T_f$ = 0 °C (fro_tf)', 'full': 'fro_fifull = 20', 'cap': 'fro_fimax = 40',
 'nocap': 'no cap (fro_fimax = 0; default)', 'withcap': 'cap fro_fimax = 40 (2 × fro_fifull)',
 'w0': '$w_0$ = fro_swe0 = {} m',
 'notes': ['The freezing index adds $T_f - T_a$ on days with $T_a < T_f$ and subtracts $c_t\\,(T_a - T_f)$ on days '
           'with $T_a \\geq T_f$ ($c_t$ = fro_ct = 1; FI ≥ 0). The model accumulates it every gwflow step.',
           'Reduction factor fac = max(fro_fmin, 1 − FI/fro_fifull) (here fro_fmin = 0). FI itself is not '
           'output (it is saved in gwflow_frost.dat).',
           'Without a cap, the FI built up in a long, hard winter needs many warm spring days to melt. In this '
           'example fro_fimax = 40 brings infiltration back about a month earlier.',
           'Snow insulation slows both freezing and thawing by the factor $e^{-w/w_0}$ (when fro_swe0 > 0 and '
           'snow is enabled).',
           'A degree-day model: soil temperature, frost depth and unfrozen water are not solved. Fitting '
           'fro_fifull to observed runoff is the practical route.']}}

MONTH_DAYS = [0, 30, 61, 92, 120, 151, 181]


def time_axis(ax, t, last):
    ax.set_xlim(0, 199)
    ax.set_xticks(MONTH_DAYS)
    ax.set_xticklabels(t['months'] if last else [])
    ax.grid(axis='x', color=RULE, lw=.6)


def build_frost(lang):
    t = TF[lang]
    fig, ax = canvas(1000)
    days, T = synthetic_temperature()
    fa = frost_index(T); fb = frost_index(T, fimax=40.0)
    ca = np.maximum(0.0, 1 - fa / 20); cb = np.maximum(0.0, 1 - fb / 20)
    x0, w = 110, 1010
    text(ax, 48, 26, t['a'], 12, weight='bold')
    a1 = plot_axes(fig, x0, 62, w, 170)
    a1.plot(days, T, color=INK, lw=1.3)
    a1.axhline(0, color=MUTED, lw=1.0, ls=(0, (4, 3)))
    a1.text(196, 0.6, t['tf'], fontsize=9.2, color=MUTED, ha='right', va='bottom')
    a1.set_ylim(-9, 13); a1.set_ylabel(t['ya'], fontsize=10)
    time_axis(a1, t, False)
    text(ax, 48, 262, t['b'], 12, weight='bold')
    a2 = plot_axes(fig, x0, 298, w, 200)
    a2.plot(days, fa, color=BLUE, lw=2.0)
    a2.plot(days, fb, color=ORANGE, lw=2.0, ls=(0, (5, 3)))
    a2.axhline(20, color=MUTED, lw=1.0, ls=(0, (2, 2)))
    a2.text(3, 22, t['full'], fontsize=9.0, color=MUTED, va='bottom')
    a2.set_ylim(0, 220); a2.set_ylabel(t['yb'], fontsize=10)
    time_axis(a2, t, False)
    text(ax, 48, 528, t['c'], 12, weight='bold')
    a3 = plot_axes(fig, x0, 564, w, 170)
    a3.plot(days, ca, color=BLUE, lw=2.0)
    a3.plot(days, cb, color=ORANGE, lw=2.0, ls=(0, (5, 3)))
    a3.set_ylim(-0.05, 1.08); a3.set_yticks([0, 0.5, 1]); a3.set_ylabel(t['yc'], fontsize=10)
    time_axis(a3, t, True)
    y = legend_lines(ax, x0, 776, [(BLUE, '-', 2.0, t['nocap']), (ORANGE, (0, (5, 3)), 2.0, t['withcap'])])
    # (d)
    text(ax, 1210, 26, t['d'], 12, weight='bold')
    a4 = plot_axes(fig, 1290, 62, 440, 300)
    wv = np.linspace(0, 0.5, 200)
    items = []
    for w0, col in [(0.05, BLUE), (0.1, ORANGE), (0.2, GREEN)]:
        a4.plot(wv, np.exp(-wv / w0), color=col, lw=2.0)
        items.append((col, '-', 2.0, t['w0'].format(w0)))
    a4.set(xlim=(0, 0.5), ylim=(0, 1.04)); a4.set_xlabel(t['xd'], fontsize=10)
    a4.set_ylabel(t['yd'], fontsize=10)
    yd = legend_lines(ax, 1290, 446, items)
    yn = notes(ax, 1210, yd + 18, t['notes'], 540)
    yy = max(y, yn) + 14
    fit_height(fig, ax, yy)
    return fig


# ---------------------------------------------------------------- 図 6 薄い止水壁
TW = {'ja': {
 'a': '(a) 番号の地図と、壁の立つ面(平面)', 'b': '(b) 天端より上と下の流れ(縦断)',
 'ka': [('wall', '壁の立つ面(番号の違うセルの間のすべて)'),
        ('gap', '天端を帯水層の底より低くした面(壁がない = 切れ目)'),
        ('cell', '漏水係数と天端の値を使うセル(番号の大きい側)'),
        ('diag', '斜めのリンクも壁を横切る')],
 'na': ['番号は、計算するセルのすべて(海のセルも)に 0 以上の整数で与える。地下ダムなら、貯留域を 1、海側を 0 にする。'
        '海のセルどうしの間には壁を立てない。'],
 'ground': '地盤', 'crest': '天端 $z_c$', 'base': '底 $z_b$(高い方)', 'hu': '$H_u$', 'hd': '$H_d$',
 'z0': '番号 0(海側)', 'z1': '番号 1(貯留域)', 'wall': '壁 $\\lambda = K_w/t_w$', 'r': '$r$', 'r1': '$1 - r$',
 'kb': [('over', '天端より上の割合 $r$: 壁がないときと同じに流れる'),
        ('through', '天端より下の割合 $1 - r$: 帯水層と壁の抵抗を直列にして流れる')],
 'nb': ['割合 $r$ は、水頭の高い側の飽和帯の厚さで決まる。天端を与えなければ $r$ = 0 で、地下水は壁を越えない。'
        '漏水係数が 0 なら、壁は水を通さない。',
        '壁は水をためず、厚さはセルの幅に数えない。土層の側方流と、淡塩 2 層の塩水・海との出入りに掛かる'
        '(風化基岩層・管路連続体層には掛からない)。'],
 'foot': '模式図(セルの数・水位・寸法は例)。'},
 'en': {
 'a': '(a) Number map and the faces with a wall (plan)', 'b': '(b) Flow above and below the crest (section)',
 'ka': [('wall', 'faces with a wall (everywhere between different numbers)'),
        ('gap', 'faces whose crest is below the aquifer base (no wall: a gap)'),
        ('cell', 'cells whose leakance and crest are used (the larger number)'),
        ('diag', 'diagonal links cross the wall too')],
 'na': ['The numbers are integers from 0 and must be given in every active cell (sea cells included). For a '
        'subsurface dam, give 1 to the reservoir and 0 to the seaward side. No wall stands between two sea cells.'],
 'ground': 'ground', 'crest': 'crest $z_c$', 'base': 'base $z_b$ (the higher)', 'hu': '$H_u$', 'hd': '$H_d$',
 'z0': 'number 0 (seaward)', 'z1': 'number 1 (reservoir)', 'wall': 'wall $\\lambda = K_w/t_w$', 'r': '$r$',
 'r1': '$1 - r$',
 'kb': [('over', 'share $r$ above the crest: flows as without a wall'),
        ('through', 'share $1 - r$ below the crest: aquifer and wall in series')],
 'nb': ['The share $r$ is taken from the saturated thickness on the side with the higher head. Without a crest $r$ = 0 '
        'and the groundwater never passes over the wall. With a leakance of 0 the wall lets no water through.',
        'The wall stores no water, and its thickness is not counted in the cell size. It acts on the lateral flow of '
        'the soil layer and on the salt water and the exchange with the sea of the two-layer salt model (not on the '
        'weathered-bedrock and conduit layers).'],
 'foot': 'Schematic (number of cells, water levels and sizes are examples).'}}

WALL_ZONE = [[1, 1, 1, 1, 1, 1, 1, 1, 1],
             [1, 1, 1, 1, 1, 1, 1, 1, 1],
             [0, 0, 0, 1, 1, 1, 1, 1, 1],
             [0, 0, 0, 0, 0, 0, 1, 1, 1],
             [0, 0, 0, 0, 0, 0, 0, 0, 0]]
WALL_GAP = {(4, 2)}            # 天端を底より低くするセル(番号 1 の側。列・行)


def wall_plan(ax, X, Y, d):
    """番号の地図(WALL_ZONE)と、番号の境の面。"""
    z = np.array(WALL_ZONE); ny, nx = z.shape
    for j in range(ny):
        for i in range(nx):
            near = z[max(j - 1, 0):j + 2, max(i - 1, 0):i + 2]
            gives = z[j, i] == 1 and near.min() == 0
            rect(ax, X + i * d, Y + j * d, d, d, SAT if gives else ('#e6eef8' if z[j, i] else 'white'), zorder=1)
            text(ax, X + (i + .2) * d, Y + (j + .24) * d, str(z[j, i]), 10.5, MUTED, ha='center', va='center')
    grid(ax, X, Y, nx, ny, d)
    for j in range(ny):
        for i in range(nx):
            for di, dj, seg in ((0, 1, ((0, 1), (1, 1))), (-1, 0, ((0, 0), (0, 1))), (1, 0, ((1, 0), (1, 1)))):
                a, b = i + di, j + dj
                if not (0 <= a < nx and 0 <= b < ny) or not z[j, i] > z[b, a]:
                    continue
                pts = [(X + (i + s[0]) * d, Y + (j + s[1]) * d) for s in seg]
                gap = (i, j) in WALL_GAP
                line(ax, pts, ORANGE, 1.8 if gap else 4.2, ls=(0, (1.2, 2.2)) if gap else '-', z=9)
    line(ax, [(X + 3.5 * d, Y + 1.5 * d), (X + 2.5 * d, Y + 2.5 * d)], BLUE, 1.4, ls=(0, (4, 2)), z=12)
    for p in ((3.5, 1.5), (2.5, 2.5)):
        dot(ax, (X + p[0] * d, Y + p[1] * d), BLUE)


def wall_section(ax, X, t):
    """壁を挟む 2 つの側の縦断。左が海側(番号 0)、右が貯留域(番号 1)。"""
    x0, xw, x1 = X, X + 330, X + 660
    yg, yu, yc, yd, zb1, zb0, yr = 96, 160, 214, 268, 398, 424, 452
    rect(ax, x0, yg, xw - x0, zb0 - yg, SOIL, zorder=1); rect(ax, xw, yg, x1 - xw, zb1 - yg, SOIL, zorder=1)
    rect(ax, x0, yd, xw - x0, zb0 - yd, SAT, zorder=2); rect(ax, xw, yu, x1 - xw, zb1 - yu, SAT, zorder=2)
    poly(ax, [(x0, zb0), (xw, zb0), (xw, zb1), (x1, zb1), (x1, yr), (x0, yr)], ROCK, 1)
    line(ax, [(x0, yg), (x1, yg)], INK, 1.3, z=8)
    line(ax, [(x0, zb0), (xw, zb0), (xw, zb1), (x1, zb1)], BED, 1.4, z=8)
    line(ax, [(x0, yd), (xw, yd)], BLUE, 1.4, z=8); line(ax, [(xw, yu), (x1, yu)], BLUE, 1.4, z=8)
    wt_mark(ax, x0 + 40, yd); text(ax, x0 + 54, yd - 6, t['hd'], 9.8, BLUE, va='bottom')
    wt_mark(ax, xw + 70, yu); text(ax, xw + 84, yu - 6, t['hu'], 9.8, BLUE, va='bottom')
    rect(ax, xw - 5, yc, 10, zb1 - yc, ORANGE, zorder=12)
    line(ax, [(xw - 5, yc), (xw + 190, yc)], ORANGE, 1.0, ls=(0, (3, 2)), z=9)
    text(ax, xw + 14, yc + 6, t['crest'], 9.8, ORANGE)
    text(ax, xw - 14, zb1 - 8, t['wall'], 9.8, ORANGE, ha='right', va='bottom')
    text(ax, x1 - 6, zb1 + 8, t['base'], 9.2, INK, ha='right')
    text(ax, x0 + 6, yg - 6, t['ground'], 9.2, INK, va='bottom')
    text(ax, (x0 + xw) / 2, yr + 10, t['z0'], 9.6, MUTED, ha='center'); text(ax, (xw + x1) / 2, yr + 10, t['z1'], 9.6, MUTED, ha='center')
    arrow(ax, [(xw + 60, (yu + yc) / 2 + 2), (xw - 70, (yu + yc) / 2 + 2)], GREEN, 2.4, size=13, z=14)
    arrow(ax, [(xw + 60, 330), (xw - 70, 330)], BLUE, 1.6, size=11, z=14)
    for a, b, k in ((yu, yc, 'r'), (yc, zb1, 'r1')):
        vdim(ax, xw + 176, a, b, MUTED, 1.0); text(ax, xw + 186, (a + b) / 2, t[k], 9.8, MUTED, va='center')
    return yr + 40


def wall_key(ax, x, y, items, width):
    """凡例: 壁・切れ目・値を使うセル・斜めのリンク・越える流れ・通り抜ける流れ。次の行の y を返す。"""
    for kind, label in items:
        yc = y + 11
        if kind == 'wall':
            line(ax, [(x, yc), (x + 44, yc)], ORANGE, 4.2, z=9)
        elif kind == 'gap':
            line(ax, [(x, yc), (x + 44, yc)], ORANGE, 1.8, ls=(0, (1.2, 2.2)), z=9)
        elif kind == 'cell':
            rect(ax, x + 10, yc - 11, 24, 22, SAT, edge=RULE)
        elif kind == 'diag':
            line(ax, [(x, yc), (x + 44, yc)], BLUE, 1.4, ls=(0, (4, 2)), z=9)
        else:
            arrow(ax, [(x + 44, yc), (x, yc)], GREEN if kind == 'over' else BLUE, 2.2 if kind == 'over' else 1.6, size=11)
        y = mparagraph(ax, x + 56, y, label, width - 56, 9.6, INK) + 8
    return y


def build_wall(lang):
    t = TW[lang]
    fig, ax = canvas(900)
    text(ax, 48, 24, t['a'], 12, weight='bold'); text(ax, 960, 24, t['b'], 12, weight='bold')
    d = 78
    wall_plan(ax, 48, 76, d)
    ya = wall_key(ax, 48, 76 + 5 * d + 20, t['ka'], 790)
    ya = notes(ax, 48, ya + 6, t['na'], 790, 9.4, MUTED)
    yb = wall_section(ax, 1000, t)
    yb = wall_key(ax, 960, yb + 8, t['kb'], 790)
    yb = notes(ax, 960, yb + 6, t['nb'], 790, 9.4, MUTED)
    y = max(ya, yb) + 10
    line(ax, [(48, y), (1752, y)], RULE, .9)
    text(ax, 48, y + 12, t['foot'], 9.0, MUTED)
    fit_height(fig, ax, y + 48)
    return fig


def draw(lang):
    out = []
    with drawing_style():
        out.append(export(build_lateral(lang), 'gwflow_lateral', lang))
        out.append(export(build_conduit(lang), 'gwflow_conduit', lang))
        out.append(export(build_frost(lang), 'gwflow_frost', lang))
        out.append(export(build_bed(lang), 'gwflow_bed', lang))
        out.append(export(build_wall(lang), 'gwflow_wall', lang))
    return out[-1]
