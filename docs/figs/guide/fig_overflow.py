"""越流と段落ち(docs/users_guide/overflow.md)の図。

Regenerate only this page with make_guide_figs.py overflow.

図 1(overflow_hydraulics): 一般論の水理。(a) 自由越流、(b) 縁から落ちる流れ、(c) 潜り越流(縦断)、(d) 斜めに越える流れ
(平面)。水面の形は模式で、軸に目盛りの数字を置かない。
図 2(overflow_step): 格子の段。(a) 同じ落差の斜面の途中と段の縁、(b) 段の辺の駆動力と落差 ÷ 格子幅(式から描いた
グラフ)、(c) 落差のしきい値で限界流の式に切り替えたときの、一様な斜面の水深(式から描いたグラフ)。
図 3(overflow_where): ENCflow が公式を使う所と、浅水流で解く所(縦断の模式図)。
図 4(overflow_overfall): f_overfall = 1 の 3 つの部品(段の縁の割合 r_s・駆動力の下限・1 セルの天端の頭打ち)。r_s の値は
式どおり。データ不要。
"""
from _terms import *

LAND, LAND_L = '#e4d9c8', '#8c7b63'
G = 9.8
QC = (8.0 / 27.0 * G) ** 0.5          # 限界流 q = QC E^1.5


def stair(ax, x0, w, zs, base, fill=LAND, water=None, z=2, seams=True):
    """セルごとに平らな地盤(zs は画面の y。下向きが正)と、水面 water(同じ長さ。None は水なし)。"""
    for i, y in enumerate(zs):
        x = x0 + i * w
        if water is not None and water[i] is not None and water[i] < y:
            rect(ax, x, water[i], w, y - water[i], WATER, zorder=z)
        rect(ax, x, y, w, base - y, fill, zorder=z)
    pts = []
    for i, y in enumerate(zs):
        pts += [(x0 + i * w, y), (x0 + (i + 1) * w, y)]
    line(ax, pts, LAND_L, 1.4, z=5)
    if seams:
        for i in range(1, len(zs)):
            line(ax, [(x0 + i * w, max(zs[i - 1], zs[i])), (x0 + i * w, base)], 'white', .8, z=4)
    if water is not None:
        for i, y in enumerate(water):
            if y is not None and y < zs[i]:
                line(ax, [(x0 + i * w, y), (x0 + (i + 1) * w, y)], BLUE, 1.8, z=6)


def vdim(ax, x, y0, y1, label, dx=10, color=ORANGE, size=10.5, ha='left'):
    """縦の寸法線(両矢印)と名前。"""
    ax.add_patch(FancyArrowPatch((x, y0), (x, y1), arrowstyle='<->', mutation_scale=9, color=color, lw=1.2,
                                 shrinkA=0, shrinkB=0, zorder=12))
    text(ax, x + dx, (y0 + y1) / 2, label, size, color=color, ha=ha, va='center')


def arr(ax, p, q, color, lw=1.8):
    """p から q への矢印。"""
    ax.add_patch(FancyArrowPatch(tuple(p), tuple(q), arrowstyle='-|>', mutation_scale=13, color=color, lw=lw,
                                 shrinkA=0, shrinkB=0, zorder=13))


def tag(ax, x, y, s, color, size=10, **kw):
    """塗りの札。"""
    return ax.text(x, y, s, fontsize=size, color='white', ha='center', va='center', zorder=25,
                   bbox=dict(boxstyle='round,pad=0.32', fc=color, ec='none'), **kw)


T = {'ja': {
 # 図 1
 'h_a': '(a) 天端を越える流れ(自由越流)', 'h_b': '(b) 縁から落ちる流れ(段落ち)',
 'h_c': '(c) 潜り越流', 'h_d': '(d) 斜めに越える流れ(平面)',
 'head': '全水頭の線', 'crit': '限界流', 'subc': '常流', 'supc': '射流', 'crest': '天端', 'nappe': '水脈',
 'free': '下流の水面は\n上流へ伝わらない', 'brink': '縁の水深\n' + r'$\approx 0.7\,h_c$',
 'd_line': '天端の線', 'd_up': '上流側', 'd_dn': '下流側', 'd_v': r'流速 $V$',
 'd_n': r'越える向き $V_n$', 'd_t': r'沿う向き $V_t$(越えても変わらない)',
 'd_e': r'越える流量を決める水頭:  $E_n = E - V_t^2/2g$',
 # 図 2
 's_a': '(a) 同じ落差の「斜面の途中」と「段の縁」', 's_b': '(b) 段の辺の駆動力', 's_c': '(c) 急斜面を公式に替えたとき',
 's_slope': '斜面の途中', 's_edge': '段の縁', 's_same': '落差 D', 's_beyond': '高い側の地盤の先:\n上り続ける',
 's_beyond2': '高い側の地盤の先:\n平ら(か下り)',
 's_note': '隣り合う 2 つのセルの落差は同じ。違うのは、高い側の地盤が\nその先へどう続くかだけ。',
 'b_x': r'落差 ÷ 格子幅  $D/\Delta x$', 'b_y': r'水平の駆動力 ÷ 重力加速度',
 'b_0': '補正なし  ' + r'$D/\Delta x$', 'b_1': '急斜面の補正  ' + r'$(D/\Delta x)/(1 + (D/\Delta x)^2)$',
 'b_2': '段の上の水の静水圧  ' + r'$h/\Delta x$', 'b_g': '重力加速度',
 'c_x': '斜面の勾配 S', 'c_y': '公式の水深 ÷ 等流水深', 'c_l': 'n = %g',
 'c_note': r'$q$ = 0.05 m²/s。公式には勾配も粗度も入らない',
 # 図 3
 'w_t': '公式を使う所(橙)と、浅水流で解く所(青)', 'w_sw': '浅水流', 'w_f': '公式',
 'w_1': '急斜面', 'w_2': '崖・段の縁', 'w_3': '河道の堤防\n(仮想壁面)', 'w_4': '地形で表した\n堤防・堰',
 'w_5': '格子の端の\n自由流出', 'w_river': '河道', 'w_wall': 'fn_bank',
 'w_n1': '斜面に沿う重力の補正', 'w_n2': 'f_overfall = 1 で\n縁の駆動力を直す', 'w_n3': '本間の式\n(自由・潜り)',
 'w_n4': '天端は 2 セル以上\n(1 セルなら f_overfall = 1)', 'w_n5': '限界流を\n下回らない',
 # 図 4
 'o_a': '(a) 段の縁の割合 ' + r'$r_s$' + '(各辺の値。地盤だけで決まる)', 'o_b': '(b) 段の縁の駆動力の下限', 'o_c': '(c) 1 セルの天端の流量の頭打ち',
 'o_1': '一様な斜面', 'o_2': '凸の肩', 'o_3': '崖の縁', 'o_4': '1 セルの天端',
 'o_dh': r'$d_H$', 'o_dl': r'$d_L$', 'o_H': '高い側 H', 'o_L': '低い側 L', 'o_F': '駆動力の下限',
 'o_b2': r'$|F| \geq r_s\, g\, |d_H - d_L|/\Delta s$', 'o_b3': r'$d_L$ は、高い側の地盤より' + '\n上にある分だけ(ここでは 0)',
 'o_c1': r'$q \leq \sqrt{8/27}\,\sqrt{g}\,E^{3/2}$', 'o_c2': '登る辺だけ。天端の先が落ちている\nときだけ(D > 0)',
 'o_up': '登る辺', 'o_E': r'$E$', 'o_D': r'$D$',
}, 'en': {
 'h_a': '(a) Flow over a crest (free overflow)', 'h_b': '(b) Flow falling from an edge (free overfall)',
 'h_c': '(c) Submerged overflow', 'h_d': '(d) Oblique overflow (plan)',
 'head': 'total head line', 'crit': 'critical flow', 'subc': 'subcritical', 'supc': 'supercritical', 'crest': 'crest',
 'nappe': 'nappe', 'free': 'the downstream level\nis not felt upstream', 'brink': 'depth at the edge\n' + r'$\approx 0.7\,h_c$',
 'd_line': 'crest line', 'd_up': 'upstream', 'd_dn': 'downstream', 'd_v': r'velocity $V$',
 'd_n': r'across the crest $V_n$', 'd_t': r'along the crest $V_t$ (unchanged)',
 'd_e': r'head that sets the overflow:  $E_n = E - V_t^2/2g$',
 's_a': '(a) The same drop on a slope and at a step edge', 's_b': '(b) Driving force on the edge of a step',
 's_c': '(c) Formula applied to a slope',
 's_slope': 'on a slope', 's_edge': 'step edge', 's_same': 'drop D', 's_beyond': 'beyond the higher cell:\nkeeps rising',
 's_beyond2': 'beyond the higher cell:\nflat (or falling)',
 's_note': 'The drop between the two cells is the same. Only the way the\nground continues beyond the higher cell differs.',
 'b_x': r'drop / grid spacing  $D/\Delta x$', 'b_y': 'horizontal driving force / gravity',
 'b_0': 'no correction  ' + r'$D/\Delta x$', 'b_1': 'slope correction  ' + r'$(D/\Delta x)/(1 + (D/\Delta x)^2)$',
 'b_2': 'water above the step  ' + r'$h/\Delta x$', 'b_g': 'gravity',
 'c_x': 'slope S', 'c_y': 'depth by the formula / normal depth', 'c_l': 'n = %g',
 'c_note': r'$q$ = 0.05 m²/s; the formula has neither slope' + '\nnor roughness in it',
 'w_t': 'Where formulas are used (orange) and where the shallow water equations are solved (blue)',
 'w_sw': 'shallow water', 'w_f': 'formula',
 'w_1': 'steep slope', 'w_2': 'cliff, step edge', 'w_3': 'channel levee\n(virtual wall)', 'w_4': 'levee or weir\nin the terrain',
 'w_5': 'free outflow at\nthe grid edge', 'w_river': 'channel', 'w_wall': 'fn_bank',
 'w_n1': 'gravity correction\nalong the slope', 'w_n2': 'f_overfall = 1 corrects\nthe force at the edge', 'w_n3': 'Honma formula\n(free, submerged)',
 'w_n4': 'crest of 2 cells or more\n(1 cell: f_overfall = 1)', 'w_n5': 'at least\ncritical flow',
 'o_a': '(a) Step-edge ratio ' + r'$r_s$' + ' (value of each edge, set by the ground only)', 'o_b': '(b) Lower limit of the driving force at a step edge',
 'o_c': '(c) Cap of the discharge onto a one-cell crest',
 'o_1': 'uniform slope', 'o_2': 'convex shoulder', 'o_3': 'cliff edge', 'o_4': 'one-cell crest',
 'o_dh': r'$d_H$', 'o_dl': r'$d_L$', 'o_H': 'higher cell H', 'o_L': 'lower cell L', 'o_F': 'lower limit of the force',
 'o_b2': r'$|F| \geq r_s\, g\, |d_H - d_L|/\Delta s$', 'o_b3': r'$d_L$: only the part above' + '\nthe higher bed (0 here)',
 'o_c1': r'$q \leq \sqrt{8/27}\,\sqrt{g}\,E^{3/2}$', 'o_c2': 'climbing edge only, and only if\nthe ground falls beyond it (D > 0)',
 'o_up': 'climbing edge', 'o_E': r'$E$', 'o_D': r'$D$',
}}


def smooth(xs, ys, n=160):
    """折れ点を滑らかにつないだ線(単調な 3 次。模式図の水面)。"""
    x = np.asarray(xs, float); y = np.asarray(ys, float)
    d = np.diff(y) / np.diff(x); m = np.zeros_like(y)
    for i in range(1, len(y) - 1):
        m[i] = 0.0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])
    m[0], m[-1] = d[0], d[-1]
    X = np.linspace(x[0], x[-1], n); k = np.clip(np.searchsorted(x, X, 'right') - 1, 0, len(x) - 2)
    h = x[k + 1] - x[k]; t = (X - x[k]) / h
    Y = ((1 + 2 * t) * (1 - t) ** 2 * y[k] + t * (1 - t) ** 2 * h * m[k] + t * t * (3 - 2 * t) * y[k + 1]
         + t * t * (t - 1) * h * m[k + 1])
    return X, Y


def water_body(ax, X, Y, xb, yb, z=2):
    """水面 (X, Y) と地盤の折れ線 (xb, yb) の間を塗る。"""
    B = np.interp(X, xb, yb)
    ax.fill_between(X, Y, B, color=WATER, lw=0, zorder=z)
    line(ax, list(zip(X, Y)), BLUE, 1.9, z=7)


def ground(ax, xb, yb, base, z=3):
    ax.add_patch(Polygon([(xb[0], base)] + list(zip(xb, yb)) + [(xb[-1], base)], closed=True, fc=LAND, ec='none', zorder=z))
    line(ax, list(zip(xb, yb)), LAND_L, 1.4, z=5)


def hydraulics(lang):
    t = T[lang]
    fig, ax = canvas(980)
    W = 860
    # (a) 自由越流
    x0, y0 = 30, 30
    text(ax, x0, y0, t['h_a'], 12, weight='bold')
    base = y0 + 420
    xb = [x0, x0 + 230, x0 + 380, x0 + 560, x0 + 760, x0 + W - 20]
    yb = [base - 50, base - 50, base - 220, base - 220, base - 50, base - 50]
    ground(ax, xb, yb, base)
    E = 135.0; yc = base - 220
    X, Y = smooth([x0, x0 + 230, x0 + 360, x0 + 470, x0 + 560, x0 + 650, x0 + 760, x0 + W - 20],
                  [yc - 0.985 * E, yc - 0.98 * E, yc - 0.9 * E, yc - 0.667 * E, yc - 0.45 * E, base - 160, base - 72, base - 74])
    water_body(ax, X, Y, xb, yb)
    line(ax, [(x0, yc - E), (x0 + 520, yc - E)], MUTED, 1.0, ls=(0, (5, 3)))
    text(ax, x0 + 528, yc - E - 14, t['head'], 9.5, color=MUTED)
    vdim(ax, x0 + 300, yc - E, yc, r'$E$', dx=-10, ha='right')
    line(ax, [(x0 + 285, yc), (x0 + 380, yc)], ORANGE, .8, ls=(0, (2, 2)), z=9)
    vdim(ax, x0 + 470, yc - 0.667 * E, yc, r'$h_c = \frac{2}{3}E$', dx=-10, ha='right')
    tag(ax, x0 + 470, yc + 34, t['crit'], ORANGE)
    text(ax, x0 + 90, base - 150, t['subc'], 10.5, color=BLUE, ha='center')
    text(ax, x0 + 735, base - 190, t['supc'], 10.5, color=BLUE, ha='center')
    text(ax, x0 + W - 14, base - 330, t['free'], 9.5, color=MUTED, ha='right')
    # (b) 段落ち
    x0 = 930
    text(ax, x0, y0, t['h_b'], 12, weight='bold')
    xb = [x0, x0 + 520, x0 + 521, x0 + W - 20]; yb = [base - 220, base - 220, base - 40, base - 40]
    ground(ax, xb, yb, base)
    hc = 100.0
    X, Y = smooth([x0, x0 + 170, x0 + 330, x0 + 430, x0 + 520], [yc - 1.32 * hc, yc - 1.27 * hc, yc - 1.12 * hc, yc - hc, yc - 0.715 * hc])
    ax.fill_between(X, Y, yc, color=WATER, lw=0, zorder=2)
    line(ax, list(zip(X, Y)), BLUE, 1.9, z=7)
    sx = np.linspace(0, 1, 60)
    up = np.c_[x0 + 520 + 215 * sx, yc - 0.715 * hc + (base - 58 - yc + 0.715 * hc) * (0.25 * sx + 0.75 * sx ** 2)]
    lo = np.c_[x0 + 520 + 150 * sx, yc + (base - 40 - yc) * sx ** 1.8]
    ax.add_patch(Polygon(np.r_[up, lo[::-1]], closed=True, fc=WATER, ec='none', zorder=2))
    line(ax, up, BLUE, 1.9, z=7); line(ax, lo, BLUE, 1.2, z=7)
    X2, Y2 = smooth([x0 + 735, x0 + 780, x0 + W - 20], [base - 58, base - 76, base - 80])
    ax.add_patch(Polygon([up[-1], lo[-1], (x0 + 735, base - 40)], closed=True, fc=WATER, ec=WATER, lw=1, zorder=2))
    ax.fill_between(X2, Y2, base - 40, color=WATER, lw=0, zorder=2); line(ax, list(zip(X2, Y2)), BLUE, 1.9, z=7)
    vdim(ax, x0 + 420, yc - hc, yc, r'$h_c$', dx=-10, ha='right')
    tag(ax, x0 + 420, yc + 34, t['crit'], ORANGE)
    text(ax, x0 + 90, yc - 66, t['subc'], 10.5, color=BLUE, ha='center')
    text(ax, x0 + 600, yc - 130, t['brink'], 9.5, color=ORANGE)
    line(ax, [(x0 + 594, yc - 96), (x0 + 524, yc - 50)], ORANGE, .9, z=12)
    text(ax, x0 + 700, yc + 30, t['nappe'], 10, color=BLUE)
    # (c) 潜り越流
    x0, y0 = 30, 510
    base = y0 + 420; yc = base - 220
    text(ax, x0, y0, t['h_c'], 12, weight='bold')
    xb = [x0, x0 + 230, x0 + 380, x0 + 560, x0 + 760, x0 + W - 20]
    yb = [base - 50, base - 50, yc, yc, base - 50, base - 50]
    ground(ax, xb, yb, base)
    X, Y = smooth([x0, x0 + 250, x0 + 380, x0 + 500, x0 + 600, x0 + 700, x0 + W - 20],
                  [yc - 0.985 * E, yc - 0.98 * E, yc - 0.93 * E, yc - 0.80 * E, yc - 0.81 * E, yc - 0.88 * E, yc - 0.89 * E])
    water_body(ax, X, Y, xb, yb)
    line(ax, [(x0, yc - E), (x0 + 520, yc - E)], MUTED, 1.0, ls=(0, (5, 3)))
    vdim(ax, x0 + 300, yc - E, yc, r'$E$', dx=-10, ha='right')
    line(ax, [(x0 + 285, yc), (x0 + 380, yc)], ORANGE, .8, ls=(0, (2, 2)), z=9)
    line(ax, [(x0 + 560, yc), (x0 + 760, yc)], ORANGE, .8, ls=(0, (2, 2)), z=9)
    vdim(ax, x0 + 735, yc - 0.885 * E, yc, r'$t$', dx=12)
    text(ax, x0 + 470, yc + 22, t['crest'], 10, color=LAND_L, ha='center')
    # (d) 斜めの越流(平面)
    x0 = 930
    text(ax, x0, y0, t['h_d'], 12, weight='bold')
    rect(ax, x0, y0 + 50, W - 20, 300, WATER)
    th = np.radians(62)
    c = np.array([x0 + 430.0, y0 + 200.0]); d = np.array([np.cos(th), -np.sin(th)]); n = np.array([np.sin(th), np.cos(th)])
    a, b = c - 168 * d, c + 168 * d
    w = 13
    ax.add_patch(Polygon([a - w * n, b - w * n, b + w * n, a + w * n], closed=True, fc=LAND_L, ec='none', zorder=4))
    p = c - 200 * n - 62 * d                      # 流速の起点
    vn, vt = 150.0, 112.0
    arr(ax, p, p + vn * n + vt * d, BLUE, 2.2)
    arr(ax, p, p + vn * n, ORANGE, 1.6)
    arr(ax, p + vn * n, p + vn * n + vt * d, GREEN, 1.6)
    text(ax, *(p + 0.55 * (vn * n + vt * d) + np.array([-14, -40])), t['d_v'], 10.5, color=BLUE, ha='right')
    text(ax, *(p + 0.55 * vn * n + np.array([-60, 20])), t['d_n'], 10, color=ORANGE, ha='center')
    text(ax, x0 + 470, y0 + 236, t['d_t'], 10, color=GREEN)
    line(ax, [(x0 + 466, y0 + 246), tuple(p + vn * n + 0.45 * vt * d + 4 * n)], GREEN, .8, z=12)
    text(ax, x0 + 560, y0 + 66, t['d_line'], 10, color=INK)
    line(ax, [(x0 + 554, y0 + 78), tuple(b + np.array([10, 6]))], MUTED, .9, z=12)
    text(ax, x0 + 16, y0 + 64, t['d_up'], 10, color=MUTED); text(ax, x0 + W - 36, y0 + 318, t['d_dn'], 10, color=MUTED, ha='right')
    text(ax, x0, y0 + 372, t['d_e'], 11)
    return export(fig, 'overflow_hydraulics', lang)


def step(lang):
    t = T[lang]
    fig, ax = canvas(640)
    # (a) 同じ落差の斜面と段
    text(ax, 30, 24, t['s_a'], 12, weight='bold')
    w = 52; D = 52
    for x0, kind in ((40, 'slope'), (322, 'edge')):
        top = 150
        zs = [top + D * i for i in range(5)] if kind == 'slope' else [top + 2 * D - 0.0, top + 2 * D, top + 2 * D, top + 3 * D, top + 3 * D]
        if kind == 'slope':
            zs = [top + D * i for i in range(5)]
        base = 470
        stair(ax, x0, w, zs, base, water=[y - 12 for y in zs])
        i = 2
        rect(ax, x0 + (i - 1) * w, zs[i - 1], w, 9, GREEN, zorder=8)
        line(ax, [(x0 + (i + 1) * w, zs[i]), (x0 + (i + 1) * w, zs[i + 1])], ORANGE, 4.0, z=9)
        text(ax, x0 + (i + 1) * w + 12, (zs[i] + zs[i + 1]) / 2 - 34, t['s_same'], 10, color=ORANGE, va='center')
        text(ax, x0 + 2.5 * w, 482, t['s_slope' if kind == 'slope' else 's_edge'], 11, ha='center', weight='bold')
        yy = zs[i - 1]
        text(ax, x0 + (30 if kind == 'slope' else 0), 76 if kind == 'slope' else 172, t['s_beyond' if kind == 'slope' else 's_beyond2'], 9.5, color=GREEN)
        line(ax, [(x0 + (i - 0.5) * w, yy - 14), (x0 + (i - 0.5) * w, (76 if kind == 'slope' else 172) + 66)], GREEN, .9, z=12)
    text(ax, 30, 530, t['s_note'], 9.5)
    # (b) 駆動力
    p = plot_axes(fig, 720, 90, 370, 380)
    text(ax, 640, 24, t['s_b'], 12, weight='bold')
    S = np.logspace(-1.3, 2, 300)
    p.axhline(1.0, color=RULE, lw=1.0, zorder=1); p.text(0.055, 1.12, t['b_g'], fontsize=9, color=MUTED)
    l0, = p.plot(S, S, color=MUTED, lw=1.8, ls=(0, (5, 3)))
    l1, = p.plot(S, S / (1 + S ** 2), color=ORANGE, lw=2.0)
    for r in (0.02, 0.1, 0.4):
        l2, = p.plot([max(r, 0.05), 100], [r, r], color=BLUE, lw=1.6)
        p.text(105, r, r'$h/\Delta x$ = %g' % r, fontsize=9, color=INK, va='center')
    p.set_xscale('log'); p.set_yscale('log'); p.set_xlim(0.05, 100); p.set_ylim(0.008, 20)
    p.set_xticks([0.1, 1, 10, 100]); p.set_xticklabels(['0.1', '1', '10', '100'])
    p.set_yticks([0.01, 0.1, 1, 10]); p.set_yticklabels(['0.01', '0.1', '1', '10']); p.minorticks_off()
    p.set_xlabel(t['b_x'], fontsize=10); p.set_ylabel(t['b_y'], fontsize=10)
    legend_rows(ax, 660, 540, [(MUTED, (0, (5, 3)), t['b_0']), (ORANGE, '-', t['b_1']), (BLUE, '-', t['b_2'])], width=2000, step=30, size=9.5)
    # (c) しきい値
    p = plot_axes(fig, 1330, 90, 350, 380)
    text(ax, 1262, 24, t['s_c'], 12, weight='bold')
    S = np.linspace(0.2, 4, 200); c = 1 / np.sqrt(1 + S ** 2); q = 0.05
    hf = (q / QC) ** (2 / 3.)
    for n, col, ls in ((0.03, BLUE, '-'), (0.1, ORANGE, '-'), (0.3, GREEN, '-')):
        hn = (q * n / np.sqrt(S * c)) ** 0.6 / c
        p.plot(S, hf / hn, color=col, lw=2.0, ls=ls)
        p.text(4.08, (hf / hn)[-1], t['c_l'] % n, fontsize=9, color=INK, va='center')
    p.axhline(1.0, color=RULE, lw=1.0, zorder=1)
    p.set_xlim(0, 4); p.set_ylim(0, 4); p.set_xlabel(t['c_x'], fontsize=10); p.set_ylabel(t['c_y'], fontsize=10)
    block(ax, 1270, 540, t['c_note'], 500, 9.5)
    return export(fig, 'overflow_step', lang)


def where(lang):
    t = T[lang]
    fig, ax = canvas(700)
    text(ax, 30, 24, t['w_t'], 12, weight='bold')
    base = 600; w = 30
    # セルごとの地盤(左から: 急斜面・台地・崖・氾濫原・河道・氾濫原・解像した堤防・氾濫原 → 格子の端)
    zs = [150, 172, 194, 216, 238, 260, 262, 263, 264, 264, 392, 394, 395, 396, 397, 398]
    nr0 = len(zs)
    zs += [470, 470, 470, 470]
    nr1 = len(zs)
    zs += [402, 403, 404, 405, 406, 407, 408, 376, 340, 340, 340, 376, 412, 414, 416, 418, 420, 422]
    zs += [424 + 2 * i for i in range(57 - len(zs))]
    wt = [y - 7 for y in zs]
    for i in range(nr0, nr1): wt[i] = 312
    for i in range(nr1, nr1 + 7): wt[i] = 366 if i >= nr1 + 2 else zs[i] - 9
    lv = 328
    k = nr1 + 7
    for i in range(nr1, k + 1): wt[i] = lv
    wt[k + 1], wt[k + 2], wt[k + 3], wt[k + 4] = lv + 1, lv + 4, 333, 369
    for i in range(k + 5, len(zs)): wt[i] = zs[i] - 14
    x0 = 45
    stair(ax, x0, w, zs, base, water=wt, seams=False)
    xe = x0 + w * len(zs)
    # 堤防の仮想壁面(天端 312)
    for xw in (x0 + nr0 * w, x0 + nr1 * w):
        line(ax, [(xw, 292), (xw, 470)], INK, 4.2, z=9)
    text(ax, x0 + (nr0 + 2) * w, 420, t['w_river'], 10, color=BLUE, ha='center')
    line(ax, [(xe, 330), (xe, base)], INK, 1.6, ls=(0, (4, 3)), z=9)
    arr(ax, (xe - 6, wt[-1] + 6), (xe + 44, wt[-1] + 6), ORANGE, 2.0)
    items = [(x0 + 3 * w, 86, t['w_1'], t['w_n1'], BLUE, (x0 + 3.0 * w, 190)),
             (x0 + 10 * w, 180, t['w_2'], t['w_n2'], BLUE, (x0 + 10 * w, 262)),
             (x0 + (nr0 + 2) * w, 180, t['w_3'], t['w_n3'], ORANGE, (x0 + nr1 * w, 306)),
             (x0 + (k + 2.5) * w, 180, t['w_4'], t['w_n4'], BLUE, (x0 + (k + 2.5) * w, 322)),
             (x0 + (len(zs) - 2.4) * w, 250, t['w_5'], t['w_n5'], ORANGE, (xe, 470))]
    for x, y, name, note, col, to in items:
        if col is ORANGE and name == t['w_3']:
            for xw in (x0 + nr0 * w, x0 + nr1 * w):
                line(ax, [(x, y + 34), (xw, 292)], ORANGE, 1.0, z=12)
        else:
            line(ax, [(x, y + 34), to], col, 1.0, z=12)
        tag(ax, x, y, name, col, 10.5)
    y = 622
    for (x, _, name, note, col, _), xx in zip(items, (45, 385, 745, 1085, 1500)):
        text(ax, xx, y, note, 9.5, color=col if col is ORANGE else BLUE)
    return export(fig, 'overflow_where', lang)


def overfall(lang):
    t = T[lang]
    fig, ax = canvas(900)
    # (a) r_s: 地盤の 4 つの形
    text(ax, 30, 24, t['o_a'], 12, weight='bold')
    w = 62; base = 400
    prof = [('o_1', [110, 160, 210, 260, 310]), ('o_2', [170, 195, 220, 270, 320]),
            ('o_3', [220, 220, 220, 340, 340]), ('o_4', [320, 320, 220, 340, 340])]
    x0 = 50
    for key, zs in prof:
        stair(ax, x0, w, zs, base)
        for i in range(len(zs) - 1):
            if zs[i] == zs[i + 1]: continue
            hi, lo = (i, i + 1) if zs[i] < zs[i + 1] else (i + 1, i)
            b = hi - 1 if hi < lo else hi + 1
            if b < 0 or b >= len(zs): continue
            rise = zs[hi] - zs[b]; drop = zs[lo] - zs[hi]
            r = 1.0 - min(max(rise / drop, 0.0), 1.0)
            x = x0 + (i + 1) * w
            line(ax, [(x, zs[i]), (x, zs[i + 1])], ORANGE if r > 0 else BLUE, 3.6, z=9)
            tag(ax, x + (0 if hi < lo else 0), min(zs[i], zs[i + 1]) - 24, '%g' % round(r, 2), ORANGE if r > 0 else BLUE, 9.5)
        text(ax, x0 + 2.5 * w, base + 12, t[key], 11, ha='center')
        x0 += 5 * w + 125
    # (b) 駆動力の下限
    y0 = 480
    text(ax, 30, y0, t['o_b'], 12, weight='bold')
    x0, w = 60, 190; base = y0 + 380
    zs = [y0 + 150, y0 + 150, y0 + 300, y0 + 300]
    wt = [y0 + 78, y0 + 84, y0 + 262, y0 + 262]
    stair(ax, x0, w, zs, base, water=wt)
    vdim(ax, x0 + 1.72 * w, wt[1], zs[1], t['o_dh'], dx=-10, ha='right')
    line(ax, [(x0 + 2 * w, zs[1]), (x0 + 3 * w, zs[1])], ORANGE, .9, ls=(0, (3, 3)), z=9)
    arr(ax, (x0 + 1.86 * w, zs[1] - 34), (x0 + 2.42 * w, zs[1] - 34), ORANGE, 2.4)
    text(ax, x0 + 2.48 * w, zs[1] - 48, t['o_F'], 10, color=ORANGE)
    text(ax, x0 + 1.5 * w, zs[1] + 24, t['o_H'], 10, ha='center'); text(ax, x0 + 2.5 * w, zs[2] + 18, t['o_L'], 10, ha='center')
    text(ax, x0 + 2.2 * w, zs[1] + 12, t['o_b2'], 11.5)
    text(ax, x0 + 2.2 * w, zs[1] + 52, t['o_b3'], 9.5)
    # (c) 頭打ち
    x0 = 960; w = 130
    text(ax, 930, y0, t['o_c'], 12, weight='bold')
    zs = [y0 + 260, y0 + 260, y0 + 260, y0 + 200, y0 + 345, y0 + 345]
    wt = [y0 + 88, y0 + 88, y0 + 90, y0 + 168, y0 + 322, y0 + 322]
    stair(ax, x0, w, zs, base, water=wt)
    line(ax, [(x0, y0 + 82), (x0 + 3.2 * w, y0 + 82)], MUTED, 1.0, ls=(0, (5, 3)), z=8)
    line(ax, [(x0 + 1.9 * w, zs[3]), (x0 + 3 * w, zs[3])], ORANGE, .9, ls=(0, (3, 3)), z=9)
    vdim(ax, x0 + 2.3 * w, y0 + 82, zs[3], t['o_E'], dx=-10, ha='right')
    vdim(ax, x0 + 4.25 * w, zs[3], zs[4], t['o_D'], dx=10)
    line(ax, [(x0 + 4 * w, zs[3]), (x0 + 4.4 * w, zs[3])], ORANGE, .9, ls=(0, (3, 3)), z=9)
    line(ax, [(x0 + 3 * w, zs[3]), (x0 + 3 * w, zs[2])], ORANGE, 3.6, z=9)
    arr(ax, (x0 + 2.72 * w, y0 + 150), (x0 + 3.34 * w, y0 + 150), ORANGE, 2.4)
    text(ax, x0 + 3.45 * w, y0 + 62, t['o_c1'], 11.5)
    text(ax, x0 + 3.45 * w, y0 + 104, t['o_c2'], 9.5)
    return export(fig, 'overflow_overfall', lang)


def draw(lang):
    with drawing_style():
        hydraulics(lang); step(lang); where(lang)
        return overfall(lang)
