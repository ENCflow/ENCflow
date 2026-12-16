"""水田貯留の章(docs/users_guide/paddy.md)の説明の図。

Regenerate only these figures with make_guide_figs.py paddy.

図 1(paddy_repr): 2 つの表し方。(a) A: 粗い格子の 1 セルの水田を種類ごとのタンクにまとめ、雨・落水・越流・減水深の
行き先を示す(m_paddy のヘッダの 1 ステップ (1)〜(5))。(b) B: 細かい格子で区画をセルの集まりとして解き、区画番号が
変わるエッジに畦畔の仮想壁面、落水口のエッジに装置則を置く(m_swflow_enc_channel の pwall_kind・pwall_apply)。
図 2(paddy_device): 落水口の装置の型(m_paddy_law の dev_q)。(a) 型 0・1・2 の縦断の模式図、(b) 既定の寸法(型 0 =
水位調整板 0.03 m × 0.30 m、型 1 = φ50 の円の穴を田面の高さに、C = 0.6、A_plot = 3000 m²)の、水田面積あたりの
流出強度 Q/A_plot と湛水深 H の関係。下流の水深 0(自由流出)で、m_paddy_law と同じ式(堰・円の穴の弦の幅の
積分 G(η))をここで計算する。モデルの計算結果ではない。
図 3(paddy_exchange): 地表の水との関係。(a) 片方向、(b)(c) 双方向の階段形の断面(m_paddy の calc_twoway・
setup_twoway)。
図 4(paddy_plots): 区画の解像(B)の畦畔と落水口。(a) 平面のエッジ、(b) 落水口の向きの番号、(c) 市松の角、
(d) 天端の決め方の縦断(pwall_kind)。
図の番号は paddy.md の節の順。データ不要。
"""
from _terms import *

PAD1 = '#dcebc9'     # 通常の落水口の水田(種類 1)
PAD2 = '#b5d58f'     # 田んぼダムの水田(種類 2)
ROAD = '#ebe7df'     # 農道・道路
HOUSE = '#cdc7bc'    # 集落
LEVEE = '#8c6f4e'    # 畦畔
DGREEN = '#3f6a2a'   # 水田の文字


def poly(ax, pts, fill, z=2, edge='none', lw=1.0):
    ax.add_patch(Polygon(pts, closed=True, fc=fill, ec=edge, lw=lw, zorder=z))


def notes(ax, x, y, items, width, size=9.6, color=INK, gap=8):
    """段落を順に置き、最後の下端の y を返す。"""
    for s in items:
        y = mparagraph(ax, x, y, s, width, size, color) + gap
    return y


def bullets(ax, x, y, items, width, size=9.6, gap=6):
    """「・」付きの段落を順に置き、最後の下端の y を返す。"""
    for s in items:
        text(ax, x, y, '•', size, MUTED)
        y = mparagraph(ax, x + 16, y, s, width - 16, size, INK) + gap
    return y


def fit_height(fig, ax, h):
    """説明用キャンバスの高さを h ピクセルに詰める(1 データ単位 = 1 ピクセルのまま)。
    グラフの軸は上端からの位置と高さ(ピクセル)を保つ(fig_gwflow_detail と同じ)。"""
    h0 = fig.get_size_inches()[1] * fig.dpi
    boxes = [(a, a.get_position()) for a in fig.axes if a is not ax]
    fig.set_size_inches(fig.get_size_inches()[0], h / fig.dpi)
    ax.set_ylim(h, 0)
    for a, bx in boxes:
        top = (1 - bx.y1) * h0; hp = bx.height * h0
        a.set_position([bx.x0, 1 - (top + hp) / h, bx.width, hp / h])


def swatch(ax, x, y, fill, label, edge='none', size=9.4, w=26, h=16):
    rect(ax, x, y + 2, w, h, fill, edge, .9, zorder=5)
    text(ax, x + w + 10, y, label, size)


def bucket(ax, x, y_top, w, y_bot, y_w, lw=2.0):
    """水田のタンク(上が開いた箱)。y_w は水面。"""
    rect(ax, x, y_w, w, y_bot - y_w, WATER, zorder=2)
    line(ax, [(x, y_w), (x + w, y_w)], BLUE, 1.3, z=4)
    line(ax, [(x, y_top), (x, y_bot), (x + w, y_bot), (x + w, y_top)], LEVEE, lw, z=6)


# ---------------------------------------------------------------- 図 1 2 つの表し方
T1 = {'ja': {
 'a': '(a) A: サブグリッドのタンク(粗い格子の 1 セル)',
 'b': '(b) B: 区画の解像(細かい格子。$\\Delta x$ = 10 m の例)',
 'cell': '1 つのセル(例: 100 m)',
 'k1': '通常の落水口の水田(種類 1)', 'k2': '田んぼダムの水田(種類 2)',
 'k3': '水田でない部分(道路・排水路・集落)',
 'frac': '水田面積率 $a$ = 水田の面積 / セルの面積\n取組率 $r$ = 田んぼダムの水田の割合',
 'rain': '雨 $R$',
 't1': '種類 1\n$a_1 = a\\,(1 - r)$', 't2': '種類 2\n$a_2 = a\\,r$', 't3': '水田でない部分\n$1 - a$',
 'H1': '$H_1$', 'H2': '$H_2$', 'lev': '畦畔高',
 'out': '落水口(セルに $N_c$ か所)', 'spill': '越流(畦畔高を超えた分)', 'perc': '減水深(系外へ)',
 'rain2': '水田でない部分の雨(地表へ)',
 'surf': 'セルの地表の水 $h$(浅水流)', 'next': '隣のセル・河道へ',
 'na': ['セルの水田を種類ごとに 1 つのタンクにまとめる。同じ種類の水田は同じ湛水深 $H_c$ を持つ。',
        '落水口は代表区画面積 $A_{\\mathrm{plot}}$ ごとに 1 か所($N_c = a_c\\,\\Delta x\\,\\Delta y/A_{\\mathrm{plot}}$)。'
        '水田面積あたりの流出強度 $Q_c/A_{\\mathrm{plot}}$ は格子の大きさによらない。',
        '落水口から出た水と畦畔を越えた水は、セルの地表の水として浅水流で流れる。'],
 'plotn': '区画', 'drain': '排水路', 'road': '農道',
 'kw': '畦畔(仮想壁面)', 'ko': '落水口(装置則)', 'kc1': '種類 1 の区画', 'kc2': '種類 2 の区画',
 'kd': '排水路', 'kr': '農道',
 'nb': ['区画の湛水は浅水流の水深 $h$ そのもの。区画番号が変わるエッジに畦畔の仮想壁面を立てる'
        '(天端より下は水を通さず、越えると両向きに越流する)。',
        '落水口のエッジだけ、壁の代わりに装置則で流す(水位の高い側から両向き)。区画の外の排水路・農道は通常の'
        '浅水流。'],
 'foot': '模式図。区画の数・大きさ・湛水深は例。'},
 'en': {
 'a': '(a) A: subgrid tanks (one cell of a coarse grid)',
 'b': '(b) B: resolved plots (fine grid; $\\Delta x$ = 10 m in this example)',
 'cell': 'one cell (e.g. 100 m)',
 'k1': 'paddies with normal outlets (class 1)', 'k2': 'paddy-field dams (class 2)',
 'k3': 'non-paddy part (roads, drains, houses)',
 'frac': 'paddy area fraction $a$ = paddy area / cell area\nadoption ratio $r$ = share of paddy-field dams',
 'rain': 'rain $R$',
 't1': 'class 1\n$a_1 = a\\,(1 - r)$', 't2': 'class 2\n$a_2 = a\\,r$', 't3': 'non-paddy part\n$1 - a$',
 'H1': '$H_1$', 'H2': '$H_2$', 'lev': 'levee\nheight',
 'out': 'outlets ($N_c$ per cell)', 'spill': 'overflow above the levee height',
 'perc': 'percolation (leaves the system)', 'rain2': 'rain on the non-paddy part',
 'surf': 'surface water $h$ of the cell (shallow water)', 'next': 'to neighbours, channel',
 'na': ['The paddies of a cell are lumped into one tank per class. All paddies of a class share one ponding '
        'depth $H_c$.',
        'There is one outlet per representative plot area $A_{\\mathrm{plot}}$ '
        '($N_c = a_c\\,\\Delta x\\,\\Delta y/A_{\\mathrm{plot}}$). The outflow per paddy area '
        '$Q_c/A_{\\mathrm{plot}}$ does not depend on the grid size.',
        'Water from the outlets and over the levees becomes surface water of the cell and flows as shallow water.'],
 'plotn': 'plot', 'drain': 'drain', 'road': 'farm road',
 'kw': 'levee (virtual wall)', 'ko': 'outlet (device law)', 'kc1': 'class 1 plots',
 'kc2': 'class 2 plots', 'kd': 'drain', 'kr': 'farm road',
 'nb': ['The ponding of a plot is the shallow-water depth $h$ itself. A virtual levee wall stands on every edge '
        'where the plot number changes (no flow below the crest; overflow in both directions above it).',
        'Only on the outlet edge the device law replaces the wall (both directions, from the higher water '
        'level). Drains and farm roads outside the plots are ordinary shallow water.'],
 'foot': 'Schematic. The number and size of the plots and the ponding depths are examples.'}}


def repr_cell(ax, t):
    """(a) 左: 1 セルの平面(水田・道路・排水路・集落)。"""
    x0, y0, s = 64, 118, 280
    rect(ax, x0, y0, s, s, ROAD, zorder=1)
    rect(ax, x0 + 133, y0 + 18, 14, s - 18, WATER, zorder=2)                 # 排水路
    line(ax, [(x0 + 133, y0 + 18), (x0 + 133, y0 + s)], BLUE, .8, z=3)
    line(ax, [(x0 + 147, y0 + 18), (x0 + 147, y0 + s)], BLUE, .8, z=3)
    kinds = [[PAD2, PAD1], [PAD1, PAD2], [PAD2, PAD1]]
    for r in range(3):
        for c in range(2):
            xa = x0 + 6 if c == 0 else x0 + 153
            rect(ax, xa, y0 + 24 + 70 * r, 121, 62, kinds[r][c], LEVEE, 1.2, zorder=3)
    for k, (dx, dy) in enumerate([(10, 238), (34, 244), (58, 236), (12, 260), (40, 262)]):
        rect(ax, x0 + dx, y0 + dy, 18, 14, HOUSE, MUTED, .6, zorder=3)
    rect(ax, x0 + 153, y0 + 234, 121, 40, '#efe6d2', zorder=3)                # 台地・畑
    rect(ax, x0, y0, s, s, 'none', INK, 1.4, zorder=8)
    text(ax, x0 + s / 2, y0 + s + 10, t['cell'], 9.4, MUTED, ha='center')
    y = y0 + s + 44
    swatch(ax, x0 - 4, y, PAD1, t['k1'], LEVEE)
    swatch(ax, x0 - 4, y + 28, PAD2, t['k2'], LEVEE)
    swatch(ax, x0 - 4, y + 56, ROAD, t['k3'], MUTED)
    text(ax, x0 - 4, y + 92, t['frac'], 9.4)


def repr_tanks(ax, t):
    """(a) 右: タンクと行き先(矢印の意味は下の凡例)。"""
    xs = [424, 574, 724]
    w, ytop, ybot = 110, 222, 310
    ys = 398                          # 地表の水の箱の上端
    text(ax, 614, 90, t['rain'], 10, BLUE, ha='center')
    for x in [436, 476, 516, 586, 626, 666, 736, 776, 816]:
        arrow(ax, [(x, 116), (x, 144)], BLUE, 1.3, size=8)
    bucket(ax, xs[0], ytop, w, ybot, 288)
    bucket(ax, xs[1], ytop, w, ybot, 252)
    rect(ax, xs[2], ytop, w, ybot - ytop, ROAD, MUTED, .9, zorder=2)
    for x, key in zip(xs, ['t1', 't2', 't3']):
        text(ax, x + w / 2, 152, t[key], 9.6, DGREEN if key != 't3' else MUTED, ha='center')
    ax.add_patch(FancyArrowPatch((xs[0] - 12, ybot), (xs[0] - 12, ytop), arrowstyle='<->', mutation_scale=8,
                                 color=LEVEE, lw=.9, shrinkA=0, shrinkB=0, zorder=7))
    text(ax, xs[0] - 18, (ytop + ybot) / 2, t['lev'], 9.0, LEVEE, ha='right', va='center')
    text(ax, xs[0] + 40, 298, t['H1'], 9.6, BLUE, ha='center', va='center')
    text(ax, xs[1] + 40, 280, t['H2'], 9.6, BLUE, ha='center', va='center')
    rect(ax, 414, ys, 430, 44, WATER, BLUE, 1.2, zorder=2)
    text(ax, 629, ys + 22, t['surf'], 9.8, BLUE, ha='center', va='center')
    arrow(ax, [(844, ys + 22), (884, ys + 22)], BLUE, 1.6, size=10)
    text(ax, 884, ys + 50, t['next'], 8.8, BLUE, ha='right')
    for x in xs[:2]:
        arrow(ax, [(x + w - 18, ybot), (x + w - 18, ys)], ORANGE, 1.8, size=10)
        arrow(ax, [(x + w - 4, ytop - 4), (x + w + 18, ytop - 4), (x + w + 18, ys)], ORANGE, 1.2,
              ls=(0, (4, 3)), size=9)
        arrow(ax, [(x + 22, ybot), (x + 22, ybot + 40)], MUTED, 1.2, ls=(0, (2, 2)), size=8)
    arrow(ax, [(xs[2] + w / 2, ybot), (xs[2] + w / 2, ys)], BLUE, 1.6, size=10)
    # 矢印の凡例
    xl, yl = 500, 476
    for k, (col, ls, key) in enumerate([(ORANGE, '-', 'out'), (ORANGE, (0, (4, 3)), 'spill'),
                                        (MUTED, (0, (2, 2)), 'perc'), (BLUE, '-', 'rain2')]):
        yy = yl + 28 * k
        arrow(ax, [(xl, yy + 10), (xl + 40, yy + 10)], col, 1.6, ls=ls, size=9)
        text(ax, xl + 52, yy, t[key], 9.4)


def plots_grid(ax, x0, y0, d, ids, cls, outlets, fill_other):
    """区画番号の格子(ids[r][c]、0 = 区画でない)。cls: 区画番号 → 種類。outlets: (r, c, 向き 1〜8)。
    fill_other: (r, c) → 色(区画でないセル)。畦畔は区画番号が変わるセルの境界に引く(落水口の辺は除く)。"""
    ny, nx = len(ids), len(ids[0])
    for r in range(ny):
        for c in range(nx):
            p = ids[r][c]
            col = (PAD1 if cls[p] == 1 else PAD2) if p > 0 else fill_other(r, c)
            rect(ax, x0 + c * d, y0 + r * d, d, d, col, zorder=1)
    for i in range(nx + 1):
        line(ax, [(x0 + i * d, y0), (x0 + i * d, y0 + ny * d)], 'white', .8, z=2)
    for j in range(ny + 1):
        line(ax, [(x0, y0 + j * d), (x0 + nx * d, y0 + j * d)], 'white', .8, z=2)
    notch = set()
    din = {1: (-1, -1), 2: (0, -1), 3: (1, -1), 4: (-1, 0), 5: (1, 0), 6: (-1, 1), 7: (0, 1), 8: (1, 1)}
    for r, c, k in outlets:
        di, dj = din[k]
        notch.add(frozenset([(r, c), (r + dj, c + di)]))
    for r in range(ny):
        for c in range(nx):
            for dr, dc in [(0, 1), (1, 0)]:
                rr, cc = r + dr, c + dc
                if rr >= ny or cc >= nx:
                    continue
                if ids[r][c] == ids[rr][cc] or (ids[r][c] == 0 and ids[rr][cc] == 0):
                    continue
                if frozenset([(r, c), (rr, cc)]) in notch:
                    continue
                if dc == 1:
                    xb = x0 + cc * d
                    line(ax, [(xb, y0 + r * d), (xb, y0 + (r + 1) * d)], LEVEE, 3.0, z=6)
                else:
                    yb = y0 + rr * d
                    line(ax, [(x0 + c * d, yb), (x0 + (c + 1) * d, yb)], LEVEE, 3.0, z=6)
    for r, c, k in outlets:
        di, dj = din[k]
        xc, yc = x0 + (c + .5) * d, y0 + (r + .5) * d
        arrow(ax, [(xc + di * d * .05, yc + dj * d * .05), (xc + di * d * .95, yc + dj * d * .95)], ORANGE, 2.0,
              size=10, z=12)
    return notch


def repr_plots(ax, t):
    """(b) B の平面: 排水路の両側に区画、上下に農道。"""
    x0, y0, d = 968, 112, 30
    nx, ny = 16, 11
    ids = [[0] * nx for _ in range(ny)]
    for r in range(1, 10):
        for c in range(1, 7):
            ids[r][c] = 1 + (r - 1) // 3
        for c in range(8, 15):
            ids[r][c] = 4 + (r - 1) // 3
    cls = {0: 0, 1: 1, 2: 2, 3: 1, 4: 2, 5: 1, 6: 2}
    outlets = [(2, 6, 5), (5, 6, 5), (8, 6, 5), (2, 8, 4), (5, 8, 4), (8, 8, 4)]
    fill = lambda r, c: WATER if c == 7 and 1 <= r <= 9 else ROAD
    plots_grid(ax, x0, y0, d, ids, cls, outlets, fill)
    line(ax, [(x0 + 7 * d, y0 + d), (x0 + 7 * d, y0 + 10 * d)], BLUE, .9, z=3)
    line(ax, [(x0 + 8 * d, y0 + d), (x0 + 8 * d, y0 + 10 * d)], BLUE, .9, z=3)
    rect(ax, x0, y0, nx * d, ny * d, 'none', INK, 1.2, zorder=8)
    for p, (r, c) in {1: (2, 3.5), 2: (5, 3.5), 3: (8, 3.5), 4: (2, 11), 5: (5, 11), 6: (8, 11)}.items():
        text(ax, x0 + (c + .5) * d, y0 + (r + .5) * d, f"{t['plotn']} {p}", 9.4, DGREEN, ha='center', va='center')
    text(ax, x0 + 7.5 * d, y0 + 10.5 * d, t['drain'], 8.6, BLUE, ha='center', va='center')
    text(ax, x0 + 3.5 * d, y0 + .5 * d, t['road'], 8.6, MUTED, ha='center', va='center')
    # 凡例
    xl, yl = x0 + nx * d + 26, y0 + 6
    line(ax, [(xl, yl + 10), (xl + 30, yl + 10)], LEVEE, 3.0)
    text(ax, xl + 40, yl, t['kw'], 9.4)
    arrow(ax, [(xl, yl + 44), (xl + 30, yl + 44)], ORANGE, 2.0, size=10)
    text(ax, xl + 40, yl + 34, t['ko'], 9.4)
    swatch(ax, xl + 2, yl + 66, PAD1, t['kc1'])
    swatch(ax, xl + 2, yl + 94, PAD2, t['kc2'])
    swatch(ax, xl + 2, yl + 122, WATER, t['kd'], BLUE)
    swatch(ax, xl + 2, yl + 150, ROAD, t['kr'])


def build_repr(lang):
    t = T1[lang]
    fig, ax = canvas(900)
    text(ax, 48, 30, t['a'], 12.5, weight='bold')
    text(ax, 948, 30, t['b'], 12.5, weight='bold')
    repr_cell(ax, t)
    repr_tanks(ax, t)
    repr_plots(ax, t)
    ya = bullets(ax, 48, 600, t['na'], 830)
    yb = bullets(ax, 948, 470, t['nb'], 804)
    y = max(ya, yb) + 14
    line(ax, [(48, y), (1752, y)], RULE, .9)
    text(ax, 48, y + 12, t['foot'], 9.0, MUTED)
    fit_height(fig, ax, y + 48)
    return fig


# ---------------------------------------------------------------- 図 2 落水口の装置
G = 9.8          # 重力加速度(list_sysparam の gg の既定)
APLOT = 3000.0   # 代表区画面積 pd_aplot の既定 (m2)


def weir_q(k, z, h):
    """自由越流(下流の水深 0)。m_paddy_law の weir_q。"""
    h1 = h - z
    return k * h1 ** 1.5 if h1 > 0 else 0.0


def gfun(eta):
    """円の穴の正規化した積分 G(η)(m_paddy_law の gquad と η > 4 の展開と同じ式)。"""
    if eta <= 0:
        return 0.0
    if eta >= 4.0:
        sv = eta - 0.5
        is2 = 1.0 / (sv * sv)
        return 0.25 * np.pi * np.sqrt(sv) * (1 - is2 * (1 / 128 + is2 * (20 / 65536 + is2 * (140 / 4194304))))
    m = 256
    um = min(eta, 1.0)
    tm = np.arccos(1 - 2 * um)
    v = np.arange(m + 1) / m
    th = tm * (1 - v * v)
    u = 0.5 * (1 - np.cos(th))
    f = 0.5 * np.sin(th) ** 2 * np.sqrt(np.maximum(eta - u, 0)) * 2 * tm * v
    w = np.where(np.arange(m + 1) % 2 == 1, 4.0, 2.0)
    w[0] = w[-1] = 1.0
    return float(np.sum(w * f) / (3 * m))


def device_curves():
    """既定の寸法の水田面積あたりの流出強度 (mm/h) と H (m)。型 0 = 水位調整板(天端 0.03 m、幅 0.30 m)の堰、
    型 1 = min(同じ堰, φ50 の円の穴(下端 0))。C = 0.6、下流の水深 0(自由流出)。"""
    kw = 2 / 3 * 0.6 * np.sqrt(2 * G) * 0.30
    ko = 0.6 * np.sqrt(2 * G) * 0.05 ** 2.5
    H = np.linspace(0.0, 0.32, 1601)
    q0 = np.array([weir_q(kw, 0.03, h) if h > 0.03 else 0.0 for h in H])
    q1 = np.array([min(weir_q(kw, 0.03, h), ko * gfun(h / 0.05)) if h > 0.03 else 0.0 for h in H])
    to_mmh = 1000 * 3600 / APLOT
    return H, q0 * to_mmh, q1 * to_mmh


T2 = {'ja': {
 'a': '(a) 落水口の装置の型(排水枡の縦断の模式。高さは田面から)',
 'b': '(b) 既定の寸法の流出強度(水田面積あたり。装置則の式から計算。下流の水深 0)',
 'z': '拡大(流れ始めの近く)',
 'ty': ['型 0: 水位調整板だけ(通常の落水口)', '型 1: 機能分離型', '型 2: 機能一体型'],
 'eq': ['$Q$ = 堰(水位調整板の天端)', '$Q$ = min(堰, 穴 + 流出量調整板の越流)', '$Q$ = 穴 + 堰(水位調整板の天端)'],
 'sub': ['', '雨が小さいうちは堰、流量が穴の流せる量を超えると穴が絞る', '降り始めから穴が絞る。天端は穴より上に与える'],
 'paddy': '田面', 'water': '湛水', 'drain': '排水路', 'box': '排水枡',
 'board': '水位調整板', 'plate': '流出量調整板', 'hole': '穴(径 $d$)',
 'zb': '$z_b$', 'H': '$H$', 'zt': '天端 $z_t$ を与えると\n越流も足す', 'over': '$H > z_b$ で越流',
 'xl': '湛水深 $H$ (m)', 'yl': '流出強度 $Q/A_{\\mathrm{plot}}$ (mm/h)',
 'c0': '型 0(水位調整板 0.03 m × 0.30 m)', 'c1': '型 1(同じ板 + φ50 の穴)',
 'v1': '水位調整板の天端 0.03 m\n(流れ始める高さ)', 'v2': '畦畔高 0.30 m\n(超えた分は越流)',
 'cross': '$H$ ≈ 0.041 m で穴が\n堰より小さくなる',
 'notes': ['$C$ = 0.6、区画 3000 m²、$g$ = 9.8 m/s² で、m_paddy_law と同じ式(堰、円の穴の弦の幅の積分)から'
           '計算した値。モデルの計算結果ではない。',
           '湛水深 0.30 m で型 0 は 89 mm/h、型 1 は 3.3 mm/h。これより強い雨の分が、その種類の水田に貯まる'
           '(減水深 5 mm/d ≈ 0.2 mm/h も出る)。',
           '下流の水深が上がると潜りで流量が減り、水位が湛水に届くと止まる(図は自由流出)。'],
 'foot': '(a) は模式図(寸法は誇張)。(b) は式の値。'},
 'en': {
 'a': '(a) Device types of the outlets (schematic section of a drainage box; heights above the field surface)',
 'b': '(b) Outflow for the default dimensions (per paddy area; from the device-law formulas; downstream depth 0)',
 'z': 'Zoom (near the start of the flow)',
 'ty': ['type 0: water-level board only (normal outlet)', 'type 1: separated type', 'type 2: integrated type'],
 'eq': ['$Q$ = weir (crest of the water-level board)', '$Q$ = min(weir, hole + overflow of the control plate)',
        '$Q$ = hole + weir (crest of the water-level board)'],
 'sub': ['', 'the weir while the rain is small; the hole throttles once the flow exceeds what it passes',
         'the hole throttles from the start; give a crest above the hole'],
 'paddy': 'field surface', 'water': 'ponding', 'drain': 'drain', 'box': 'drainage box',
 'board': 'water-level board', 'plate': 'outflow control plate', 'hole': 'hole ($d$)',
 'zb': '$z_b$', 'H': '$H$', 'zt': 'with a crest $z_t$, its\noverflow is added', 'over': 'overflow if $H > z_b$',
 'xl': 'ponding depth $H$ (m)', 'yl': 'outflow $Q/A_{\\mathrm{plot}}$ (mm/h)',
 'c0': 'type 0 (water-level board 0.03 m × 0.30 m)', 'c1': 'type 1 (same board + φ50 hole)',
 'v1': 'crest of the water-level\nboard 0.03 m (flow starts)', 'v2': 'levee height 0.30 m\n(overflow above it)',
 'cross': 'at $H$ ≈ 0.041 m the hole\nbecomes smaller than the weir',
 'notes': ['Values from the same formulas as m_paddy_law (weir; integral of the chord width of a circular hole) '
           'with $C$ = 0.6, a plot of 3000 m² and $g$ = 9.8 m/s². Not a result of a model run.',
           'At a ponding depth of 0.30 m, type 0 passes 89 mm/h and type 1 passes 3.3 mm/h. Rain stronger than '
           'that is stored in the paddies of that class (percolation of 5 mm/d ≈ 0.2 mm/h also leaves).',
           'A rising downstream depth submerges the outlet and reduces the flow; the flow stops when that level '
           'reaches the ponding (the graph is free outflow).'],
 'foot': '(a) is schematic (sizes exaggerated). (b) shows formula values.'}}


def dev_section(ax, X, t, kind):
    """(a) の 1 つの型の縦断。X は左端。寸法は誇張(既定の z_b = 0.03 m、d = 0.05 m)。"""
    yg, yfl, ytop = 330, 362, 168           # 田面、排水枡の床、排水枡の上端
    xb, xr = X + 230, X + 370               # 水位調整板、排水枡の右の壁
    yh = 272                                # 湛水の水面
    # 田面と湛水
    rect(ax, X + 16, yg, xb - X - 16, 24, SOIL, zorder=1)
    line(ax, [(X + 16, yg), (xb, yg)], BED, 1.2, z=5)
    rect(ax, X + 16, yh, xb - X - 16, yg - yh, WATER, zorder=2)
    line(ax, [(X + 16, yh), (xb, yh)], BLUE, 1.3, z=5)
    ax.add_patch(FancyArrowPatch((X + 44, yg), (X + 44, yh), arrowstyle='<->', mutation_scale=8, color=BLUE,
                                 lw=.9, shrinkA=0, shrinkB=0, zorder=7))
    text(ax, X + 52, (yg + yh) / 2, t['H'], 9.8, BLUE, va='center')
    text(ax, X + 120, yg + 4, t['paddy'], 9.0, BED, ha='center')
    # 排水枡: 田面より下の左の壁・床・右の壁、管、排水路
    line(ax, [(xb, yg), (xb, yfl), (xr, yfl), (xr, ytop)], MUTED, 2.6, z=6)
    line(ax, [(xr, yfl - 24), (X + 470, yfl - 24)], MUTED, 1.0, z=5)
    line(ax, [(xr, yfl), (X + 470, yfl)], MUTED, 1.0, z=5)
    rect(ax, X + 470, yfl - 30, 66, 52, WATER, zorder=1)
    line(ax, [(X + 470, yfl - 30), (X + 536, yfl - 30)], BLUE, 1.0, z=5)
    line(ax, [(X + 470, yfl - 34), (X + 470, yfl + 22), (X + 536, yfl + 22)], MUTED, 1.0, z=5)
    text(ax, X + 503, yfl + 28, t['drain'], 9.0, BLUE, ha='center')
    text(ax, (xb + xr) / 2, ytop - 6, t['box'], 9.0, MUTED, ha='center', va='bottom')
    arrow(ax, [(xr - 28, yfl - 12), (X + 486, yfl - 12)], ORANGE, 1.4, size=9, z=12)
    # 水位調整板
    zc = {0: 306, 1: 306, 2: 196}[kind]     # 天端
    rect(ax, xb - 4, zc, 8, yg - zc, LEVEE, zorder=6)
    if kind != 2:
        line(ax, [(xb - 2, zc - 2), (xb - 36, zc - 46)], MUTED, .7, z=12)
        text(ax, xb - 38, zc - 50, t['board'], 9.0, LEVEE, ha='right', va='bottom')
        ax.add_patch(FancyArrowPatch((xb - 14, yg), (xb - 14, zc), arrowstyle='<->', mutation_scale=7,
                                     color=LEVEE, lw=.8, shrinkA=0, shrinkB=0, zorder=9))
        text(ax, xb - 20, (yg + zc) / 2, t['zb'], 9.6, LEVEE, ha='right', va='center')
        arrow(ax, [(xb - 34, yh + 8), (xb + 2, zc - 14), (xb + 44, zc + 8)], ORANGE, 1.8, size=10, z=12)
    else:
        line(ax, [(xb - 4, 236), (xb - 14, 236)], MUTED, .7, z=12)
        text(ax, xb - 18, 236, t['board'], 9.0, LEVEE, ha='right', va='center')
        xd = xb + 58
        line(ax, [(xb + 4, zc), (xd + 6, zc)], MUTED, .7, ls=(0, (2, 2)), z=8)
        line(ax, [(xb + 4, yg), (xd + 6, yg)], MUTED, .7, ls=(0, (2, 2)), z=8)
        ax.add_patch(FancyArrowPatch((xd, yg), (xd, zc), arrowstyle='<->', mutation_scale=7,
                                     color=LEVEE, lw=.8, shrinkA=0, shrinkB=0, zorder=9))
        text(ax, xd + 6, 236, t['zb'], 9.6, LEVEE, va='center')
        rect(ax, xb - 5, yg - 26, 10, 26, 'white', zorder=7)                # 穴(下端 z_o = 0)
        arrow(ax, [(xb - 34, yg - 13), (xb + 44, yg - 13)], ORANGE, 1.8, size=10, z=12)
        line(ax, [(xb + 30, yg - 15), (xd + 12, yg - 30)], MUTED, .7, z=12)
        text(ax, xd + 14, yg - 30, t['hole'], 9.0, MUTED, va='center')
        arrow(ax, [(xb - 30, zc + 10), (xb, zc - 14), (xb + 30, zc + 10)], ORANGE, 1.1, ls=(0, (4, 3)), size=9,
              z=12)
        text(ax, xb - 36, zc + 2, t['over'], 8.8, ORANGE, ha='right', va='center')
    if kind == 1:
        xp = X + 312
        rect(ax, xb + 4, yh + 6, xp - xb - 8, yfl - yh - 6, WATER, zorder=2)   # 調整板の前の水
        line(ax, [(xb + 4, yh + 6), (xp - 4, yh + 6)], BLUE, 1.0, z=5)
        rect(ax, xp - 4, 214, 8, yfl - 214, MUTED, zorder=6)
        line(ax, [(xp - 4, 214), (xp + 4, 214)], INK, 1.0, z=7)
        rect(ax, xp - 5, yg - 26, 10, 26, 'white', zorder=7)                   # 穴(下端 z_o = 0)
        arrow(ax, [(xp - 22, yg - 13), (xp + 40, yg - 13)], ORANGE, 1.8, size=10, z=12)
        line(ax, [(xp + 4, 212), (xr + 14, 196)], MUTED, .7, z=12)
        text(ax, xr + 16, 196, t['plate'], 9.0, MUTED, va='center')
        text(ax, xr + 16, 212, t['zt'], 8.4, MUTED, va='top')
        line(ax, [(xp + 6, yg - 20), (xr + 14, yg - 44)], MUTED, .7, z=12)
        text(ax, xr + 16, yg - 44, t['hole'], 9.0, MUTED, va='center')
    else:
        rect(ax, xb + 4, yfl - 18, xr - xb - 4, 18, WATER, zorder=2)


def build_device(lang):
    t = T2[lang]
    fig, ax = canvas(1300)
    text(ax, 48, 30, t['a'], 12.5, weight='bold')
    for k, X in enumerate([48, 628, 1208]):
        text(ax, X + 10, 84, t['ty'][k], 10.4, weight='bold')
        dev_section(ax, X, t, k)
        y = mparagraph(ax, X + 10, 420, t['eq'][k], 520, 9.8, INK)
        if t['sub'][k]:
            mparagraph(ax, X + 10, y + 4, t['sub'][k], 520, 9.2, MUTED)
    yb = 530
    text(ax, 48, yb, t['b'], 12.5, weight='bold')
    H, q0, q1 = device_curves()
    a1 = plot_axes(fig, 120, yb + 50, 880, 380)
    a1.plot(H, q0, color=BLUE, lw=2.0)
    a1.plot(H, q1, color=ORANGE, lw=2.0)
    a1.axvline(0.03, color=MUTED, lw=.9, ls=(0, (3, 2)))
    a1.axvline(0.30, color=LEVEE, lw=.9, ls=(0, (3, 2)))
    a1.text(0.034, 70, t['v1'], fontsize=9.0, color=MUTED, va='top')
    a1.text(0.296, 30, t['v2'], fontsize=9.0, color=LEVEE, va='top', ha='right')
    a1.text(0.302, q0[np.searchsorted(H, 0.30)], '89 mm/h', fontsize=9.4, color=BLUE, va='center')
    a1.text(0.302, q1[np.searchsorted(H, 0.30)] + 3, '3.3 mm/h', fontsize=9.4, color=ORANGE, va='center')
    a1.set(xlim=(0, 0.32), ylim=(0, 100))
    a1.set_xlabel(t['xl'], fontsize=10); a1.set_ylabel(t['yl'], fontsize=10)
    a1.grid(color=RULE, lw=.6)
    # 拡大
    text(ax, 1130, yb + 44, t['z'], 10.4, weight='bold')
    a2 = plot_axes(fig, 1170, yb + 86, 560, 250)
    m = (H >= 0.025) & (H <= 0.06)
    a2.plot(H[m], q0[m], color=BLUE, lw=2.0)
    a2.plot(H[m], q1[m], color=ORANGE, lw=2.0)
    i = int(np.argmax((q1 < q0 - 1e-9) & (H > 0.031)))
    a2.plot([H[i]], [q1[i]], 'o', ms=6, mfc='white', mec=INK, mew=1.2, zorder=5)
    a2.annotate(t['cross'], xy=(H[i], q1[i]), xytext=(0.0445, 0.52), fontsize=9.0, color=INK, va='top',
                arrowprops=dict(arrowstyle='-', color=MUTED, lw=.7))
    a2.axvline(0.03, color=MUTED, lw=.9, ls=(0, (3, 2)))
    a2.set(xlim=(0.025, 0.06), ylim=(0, 2.0))
    a2.set_xlabel(t['xl'], fontsize=10); a2.set_ylabel('mm/h', fontsize=10)
    a2.grid(color=RULE, lw=.6)
    yl = yb + 450
    for k, (col, key) in enumerate([(BLUE, 'c0'), (ORANGE, 'c1')]):
        line(ax, [(1130, yl + 28 * k + 11), (1174, yl + 28 * k + 11)], col, 2.0)
        text(ax, 1186, yl + 28 * k, t[key], 9.4)
    y = bullets(ax, 48, yb + 520, t['notes'], 1704)
    line(ax, [(48, y + 6), (1752, y + 6)], RULE, .9)
    text(ax, 48, y + 18, t['foot'], 9.0, MUTED)
    fit_height(fig, ax, y + 54)
    return fig


# ---------------------------------------------------------------- 図 3 地表の水との関係
WATER2 = '#a9c8ee'   # タンクの水(双方向の図で地表の水と分ける)

T3 = {'ja': {
 't': ['(a) 片方向(既定。f_pd_exchange = 0)', '(b) 双方向: 地表の水位が畦畔より下',
       '(c) 双方向: 地表の水位が畦畔より上'],
 'paddy': '水田(タンク $H$)', 'non': '水田でない部分\n(道路・排水路・畦畔)', 'tank': '水田のタンク\n(地表とは別に持つ)',
 'surf': '地表の水 $h$(セル全面に広げる)', 'no': '浸水は\n入らない', 'cell': '1 つのセル',
 'out': '落水口', 'back': '逆流', 'fill': '畦畔を越えた水で\nすぐに満たす', 'crest': '畦畔高',
 'w1': '$1 - a/g_v$', 'w2': 'セル全面', 'sh': '地表の水', 'tk': 'タンク(畦畔高まで)',
 'n': [['地表の水はセル全面に広げ、タンクは別に持つ。落水口の下流の水深 $h_D$ はセルの地表水深。',
        '浸水は落水口からも畦畔からも水田に入らない($h_D \\geq H$ なら流出 0)。'],
       ['階段形の断面: 畦畔高より下は、水田でない部分(セルの空隙の $1 - a/g_v$)だけが水を貯めて流す。',
        '落水口は両向き。水位の高い側を上流として装置則を使い、排水路の水位が湛水より高ければ水田へ逆流する。'],
       ['地表の水位が畦畔を越えると、畦畔より上の地表の水で、満ちていない水田をすぐに満たす(足りなければ空きの'
        '比で分ける)。このとき落水口のやり取りはしない。',
        '畦畔より上はセル全面が水を貯めて流す。セルの水 = $g_v A\\,(\\eta - z)$ で、二重に数えない。']],
 'foot': '模式図(1 つのセルの断面。空隙率 $g_v$ = 1 の例。水田の部分と水田でない部分の並びは表さない)。'},
 'en': {
 't': ['(a) One way (default; f_pd_exchange = 0)', '(b) Two way: surface below the levee crest',
       '(c) Two way: surface above the levee crest'],
 'paddy': 'paddy (tank $H$)', 'non': 'non-paddy part\n(roads, drains, levees)',
 'tank': 'paddy tank\n(kept apart from the surface)',
 'surf': 'surface water $h$ (spread over the whole cell)', 'no': 'flood water\ndoes not enter', 'cell': 'one cell',
 'out': 'outlet', 'back': 'backflow', 'fill': 'water over the levee\nfills it at once', 'crest': 'levee\nheight',
 'w1': '$1 - a/g_v$', 'w2': 'whole cell', 'sh': 'surface water', 'tk': 'tank (up to the crest)',
 'n': [['The surface water is spread over the whole cell and the tank is kept apart. The downstream depth $h_D$ '
        'of the outlet is the surface water depth of the cell.',
        'Flood water enters the paddies neither through the outlets nor over the levees (no outflow when '
        '$h_D \\geq H$).'],
       ['Stepped section: below the levee height only the non-paddy part (share $1 - a/g_v$ of the open area) '
        'stores and conveys water.',
        'The outlets work both ways: the device law is used with the higher side upstream, so water flows back '
        'into the paddies when the drain level is above the ponding.'],
       ['When the surface level rises above the levees, the surface water above the crest fills the paddies '
        'that are not full at once (shared in proportion to the free space if short). The outlets exchange '
        'nothing then.',
        'Above the crest the whole cell stores and conveys water. The water of the cell is $g_v A\\,(\\eta - z)$, '
        'with no double counting.']],
 'foot': 'Schematic (section of one cell; void ratio $g_v$ = 1 in this example; the arrangement of the paddy and '
         'non-paddy parts is not represented).'}}


def levee(ax, xc, yz, yc, hw=11, tw=5):
    poly(ax, [(xc - hw, yz), (xc - tw, yc), (xc + tw, yc), (xc + hw, yz)], SOIL, 6, LEVEE, 1.2)


def ex_ground(ax, X):
    rect(ax, X + 20, 380, 480, 22, SOIL, zorder=1)
    line(ax, [(X + 20, 380), (X + 500, 380)], BED, 1.2, z=5)
    for x in (X + 20, X + 500):
        line(ax, [(x, 150), (x, 402)], MUTED, .8, ls=(0, (2, 3)), z=4)


def ex_oneway(ax, X, t):
    ex_ground(ax, X)
    rect(ax, X + 20, 350, 480, 30, WATER, zorder=2)
    line(ax, [(X + 20, 350), (X + 500, 350)], BLUE, 1.3, z=5)
    text(ax, X + 260, 365, t['surf'], 9.2, BLUE, ha='center', va='center')
    # タンク(別の貯留)
    bx, bw, bt, bb = X + 70, 200, 196, 290
    bucket(ax, bx, bt, bw, bb, 252)
    text(ax, bx + bw + 14, 210, t['tank'], 9.2, DGREEN, va='center')
    text(ax, bx + 12, 270, '$H$', 9.8, BLUE, va='center')
    for x in [bx + 40, bx + 100, bx + 160]:
        arrow(ax, [(x, 150), (x, 182)], BLUE, 1.3, size=8)
    arrow(ax, [(bx + bw - 18, bb), (bx + bw - 18, 348)], ORANGE, 1.8, size=10)
    text(ax, bx + bw - 10, 320, t['out'], 9.2, ORANGE, va='center')
    arrow(ax, [(X + 370, 348), (X + 370, 262)], MUTED, 1.4, size=10)
    line(ax, [(X + 358, 300), (X + 382, 324)], ORANGE, 2.0, z=12)
    line(ax, [(X + 358, 324), (X + 382, 300)], ORANGE, 2.0, z=12)
    text(ax, X + 392, 294, t['no'], 9.2, INK, va='center')


def ex_twoway(ax, X, t, high):
    ex_ground(ax, X)
    yc = 262                                   # 畦畔の天端
    xl, xr = X + 30, X + 318                    # 左右の畦畔の中心
    ys = 218 if high else 300                   # 地表の水位
    yh = yc if high else 340                    # 湛水の水面
    # 水田の水(タンク)
    rect(ax, xl, yh, xr - xl, 380 - yh, WATER2 if high else WATER, zorder=2)
    if not high:
        line(ax, [(xl, yh), (xr, yh)], BLUE, 1.3, z=5)
    # 地表の水
    if high:
        rect(ax, X + 20, ys, 480, yc - ys, WATER, zorder=2)
        rect(ax, xr, yc, X + 500 - xr, 380 - yc, WATER, zorder=2)
        line(ax, [(X + 20, ys), (X + 500, ys)], BLUE, 1.3, z=5)
        line(ax, [(xl, yc), (xr, yc)], BLUE, .8, ls=(0, (3, 2)), z=5)
    else:
        rect(ax, xr, ys, X + 500 - xr, 380 - ys, WATER, zorder=2)
        line(ax, [(xr, ys), (X + 500, ys)], BLUE, 1.3, z=5)
    levee(ax, xl, 380, yc)
    levee(ax, xr, 380, yc)
    rect(ax, xr - 12, 356, 24, 24, WATER if not high else WATER, zorder=7)     # 落水口の切欠き
    # 幅
    yd = 160
    if high:
        ax.add_patch(FancyArrowPatch((X + 20, yd), (X + 500, yd), arrowstyle='<->', mutation_scale=8, color=MUTED,
                                     lw=.9, shrinkA=0, shrinkB=0, zorder=7))
        text(ax, X + 260, yd - 4, t['w2'], 9.2, MUTED, ha='center', va='bottom')
    else:
        ax.add_patch(FancyArrowPatch((xr, yd), (X + 500, yd), arrowstyle='<->', mutation_scale=8, color=MUTED,
                                     lw=.9, shrinkA=0, shrinkB=0, zorder=7))
        text(ax, (xr + X + 500) / 2, yd - 4, t['w1'], 9.4, MUTED, ha='center', va='bottom')
        line(ax, [(xr, yd), (xr, yc)], MUTED, .7, ls=(0, (2, 2)), z=4)
    # 畦畔高
    ax.add_patch(FancyArrowPatch((X + 8, 380), (X + 8, yc), arrowstyle='<->', mutation_scale=7, color=LEVEE,
                                 lw=.8, shrinkA=0, shrinkB=0, zorder=7))
    text(ax, X + 4, (380 + yc) / 2, t['crest'], 8.8, LEVEE, ha='right', va='center')
    text(ax, (xl + xr) / 2, 392, t['paddy'], 9.0, DGREEN, ha='center', va='center')
    text(ax, (xr + X + 500) / 2 + 6, 392, t['non'].split('\n')[0], 9.0, MUTED, ha='center', va='center')
    if high:
        for x in [X + 90, X + 150]:
            arrow(ax, [(x, ys + 8), (x, yc + 30)], BLUE, 1.6, size=10, z=12)
        text(ax, X + 166, 280, t['fill'], 9.2, INK, va='center')
        text(ax, X + 420, 240, t['sh'], 9.0, BLUE, ha='center', va='center')
        text(ax, (xl + xr) / 2, 352, t['tk'], 9.0, DGREEN, ha='center', va='center')
    else:
        arrow(ax, [(xr + 40, 368), (xr - 44, 368)], ORANGE, 1.8, size=10, z=12)
        text(ax, xr - 50, 352, t['back'], 9.2, ORANGE, ha='right', va='center')
        text(ax, xr + 30, 330, t['out'], 9.0, ORANGE, va='center')


def build_exchange(lang):
    t = T3[lang]
    fig, ax = canvas(900)
    ys = []
    for k, X in enumerate([48, 628, 1208]):
        text(ax, X, 30, t['t'][k], 12, weight='bold')
        if k == 0:
            ex_oneway(ax, X, t)
        else:
            ex_twoway(ax, X, t, k == 2)
        ys.append(bullets(ax, X, 420, t['n'][k], 530))
    y = max(ys) + 10
    line(ax, [(48, y), (1752, y)], RULE, .9)
    text(ax, 48, y + 12, t['foot'], 9.0, MUTED)
    fit_height(fig, ax, y + 48)
    return fig


# ---------------------------------------------------------------- 図 4 区画の解像(B)
PLOT1, PLOT2 = '#dcebc9', '#c3dfa4'

T4 = {'ja': {
 'a': '(a) 区画の境のエッジ(平面)', 'b': '(b) 落水口の向きの番号', 'c': '(c) 市松の角',
 'd': '(d) 天端の決め方(縦断)',
 'kb': '区画の境(畦畔)', 'kw': '壁のエッジ', 'ko': '落水口のエッジ(装置則)', 'ke': '流れるエッジ',
 'drain': '排水路', 'road': '農道', 'ta': '田越し',
 'na': ['セルの数字は区画番号(0 = 区画でない)。区画番号が違う 2 つのセルの間のエッジは、斜めも含めてすべて畦畔の壁。天端より下は水を通さず、越えると'
        '本間公式で両向きに越流する。',
        '落水口のエッジだけ、壁の代わりに装置則で流す。先は排水路でも別の区画でもよい(田越し)。'],
 'nb': ['* = 出口セル。fn_pd_outlet に出口セルから見た向きを入れる(ラスタの並び。ファイルの 1 行目が上)。'],
 'nc': ['区画番号が同じ斜めのエッジでも、両脇の 2 セルが同じ別の区画なら壁にする(区画のくびれを横切らせない)。'],
 'cells': ['排水路', '区画 1', '区画 1', '区画 2', '区画 2', '道路'],
 'e1': '天端 = 田面 + 畦畔高', 'e3': '天端 = 高い方の田面\n+ 畦畔高', 'e5': '壁にしない\n(道路が天端より高い)',
 'lev': '畦畔高', 'nd': ['天端はエッジの両端のセルの「田面 + 畦畔高(区画のセル)」「地盤(区画でないセル)」の大きい方。',
        '天端が両側の地盤以下のエッジは壁にしない(地盤の段差のまま流れる)。天端は初期の地形から決め、計算の'
        '途中で変わらない。'],
 'foot': '模式図(セルの数・地盤の高さは例)。'},
 'en': {
 'a': '(a) Edges on the plot borders (plan)', 'b': '(b) Outlet directions',
 'c': '(c) Checkerboard corner', 'd': '(d) How the crest is set (section)',
 'kb': 'plot border (levee)', 'kw': 'wall edge', 'ko': 'outlet edge (device law)', 'ke': 'open edge',
 'drain': 'drain', 'road': 'farm road', 'ta': 'plot to plot',
 'na': ['The numbers are plot numbers (0 = not a plot). Every edge between two cells with different plot numbers, '
        'diagonals included, is a levee wall. No water '
        'passes below the crest; above it the levee overflows both ways by the Honma formula.',
        'Only the outlet edge uses the device law instead of the wall. It may lead to a drain or to another plot.'],
 'nb': ['* = outlet cell. fn_pd_outlet holds the direction seen from the outlet cell (raster order; the first '
        'line of the file is the top).'],
 'nc': ['A diagonal edge between cells of the same plot is also a wall when the two cells beside it belong to the '
        'same other plot (no flow across the pinch of a plot).'],
 'cells': ['drain', 'plot 1', 'plot 1', 'plot 2', 'plot 2', 'road'],
 'e1': 'crest = field surface\n+ levee height', 'e3': 'crest = higher field\nsurface + levee height',
 'e5': 'no wall (the road is\nabove the crest)', 'lev': 'levee\nheight',
 'nd': ['The crest is the larger of "field surface + levee height" (plot cells) or "ground" (other cells) of the '
        'two cells of the edge.',
        'An edge whose crest is not above both grounds is not a wall (water flows over the ground step). The crests '
        'come from the initial terrain and do not change during the run.'],
 'foot': 'Schematic (numbers of cells and ground heights are examples).'}}

DIN = {1: (-1, -1), 2: (0, -1), 3: (1, -1), 4: (-1, 0), 5: (1, 0), 6: (-1, 1), 7: (0, 1), 8: (1, 1)}


def wall_bar(ax, p, q, half=11, lw=3.2):
    """エッジ p → q の境の点に、エッジに直交する畦畔の棒。"""
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = np.hypot(dx, dy)
    ux, uy = -dy / n * half, dx / n * half
    line(ax, [(mx - ux, my - uy), (mx + ux, my + uy)], LEVEE, lw, z=14)


def build_plots(lang):
    t = T4[lang]
    fig, ax = canvas(900)
    # (a) 平面
    text(ax, 48, 30, t['a'], 12, weight='bold')
    x0, y0, d = 56, 86, 56
    ids = [[0] * 9] + [[0, 1, 1, 1, 2, 2, 2, 0, 0] for _ in range(4)] + [[0] * 9]
    cls = {0: 0, 1: 1, 2: 2}
    outlets = [(4, 3, 5), (2, 6, 5)]
    fill = lambda r, c: WATER if c == 7 and 1 <= r <= 4 else ROAD
    plots_grid(ax, x0, y0, d, ids, cls, outlets, fill)
    for r in range(6):
        for c in range(9):
            text(ax, x0 + (c + .84) * d, y0 + (r + .18) * d, str(ids[r][c]), 8.2, MUTED, ha='center', va='center')
    line(ax, [(x0 + 7 * d, y0 + d), (x0 + 7 * d, y0 + 5 * d)], BLUE, .9, z=3)
    line(ax, [(x0 + 8 * d, y0 + d), (x0 + 8 * d, y0 + 5 * d)], BLUE, .9, z=3)
    rect(ax, x0, y0, 9 * d, 6 * d, 'none', INK, 1.2, zorder=8)
    text(ax, x0 + 7.5 * d, y0 + 5.5 * d, t['drain'], 8.8, BLUE, ha='center', va='center')
    text(ax, x0 + 2 * d, y0 + .5 * d, t['road'], 8.8, MUTED, ha='center', va='center')
    text(ax, x0 + 4.0 * d, y0 + 5.45 * d, t['ta'], 8.6, ORANGE, ha='center', va='center')
    # 1 つのセルの 8 方向のエッジ
    cc = (x0 + 3.5 * d, y0 + 2.5 * d)
    for k, (di, dj) in DIN.items():
        q = (cc[0] + di * d, cc[1] + dj * d)
        wall = ids[2 + dj][3 + di] != ids[2][3]
        if wall:
            line(ax, [cc, q], LEVEE, 1.8, ls=(0, (3, 2)), z=13)
        else:
            line(ax, [cc, q], INK, 1.1, z=13)
        ax.plot(*q, 'o', ms=3.5, color=LEVEE if wall else INK, zorder=15)
    ax.plot(*cc, 'o', ms=5.5, color=INK, zorder=15)
    # 凡例
    xl, yl = x0, y0 + 6 * d + 16
    line(ax, [(xl, yl + 11), (xl + 30, yl + 11)], LEVEE, 3.0)
    text(ax, xl + 40, yl, t['kb'], 9.2)
    arrow(ax, [(xl + 262, yl + 11), (xl + 292, yl + 11)], ORANGE, 2.0, size=10)
    text(ax, xl + 302, yl, t['ko'], 9.2)
    line(ax, [(xl, yl + 39), (xl + 30, yl + 39)], LEVEE, 1.8, ls=(0, (3, 2)))
    text(ax, xl + 40, yl + 28, t['kw'], 9.2)
    line(ax, [(xl + 262, yl + 39), (xl + 292, yl + 39)], INK, 1.1)
    text(ax, xl + 302, yl + 28, t['ke'], 9.2)
    ya = bullets(ax, 48, yl + 64, t['na'], 540)
    # (b) 向きの番号
    xb, yb, db = 680, 96, 58
    text(ax, 660, 30, t['b'], 12, weight='bold')
    for r in range(3):
        for c in range(3):
            rect(ax, xb + c * db, yb + r * db, db, db, PLOT1 if (r, c) == (1, 1) else 'white', RULE, 1.0, zorder=1)
    k = 0
    for r in range(3):
        for c in range(3):
            if (r, c) == (1, 1):
                continue
            k += 1
            cx, cy = xb + (c + .5) * db, yb + (r + .5) * db
            arrow(ax, [(xb + 1.5 * db + (c - 1) * 12, yb + 1.5 * db + (r - 1) * 12),
                       (cx - (c - 1) * 12, cy - (r - 1) * 12)], ORANGE, 1.1, size=7, z=10)
            text(ax, cx + (c - 1) * 8, cy + (r - 1) * 8, str(k), 10.4, INK, ha='center', va='center', weight='bold')
    text(ax, xb + 1.5 * db, yb + 1.5 * db, '*', 13, DGREEN, ha='center', va='center', weight='bold')
    yb2 = bullets(ax, 660, yb + 3 * db + 14, t['nb'], 300)
    # (c) 市松の角
    xc, yc, dc = 690, yb2 + 52, 66
    text(ax, 660, yb2 + 10, t['c'], 12, weight='bold')
    pat = [[1, 2], [2, 1]]
    for r in range(2):
        for c in range(2):
            rect(ax, xc + c * dc, yc + r * dc, dc, dc, PLOT1 if pat[r][c] == 1 else PLOT2, 'white', .8, zorder=1)
            text(ax, xc + (.2 if c == 0 else 1.8) * dc, yc + (.22 if r == 0 else 1.78) * dc, str(pat[r][c]), 9.4,
                 MUTED, ha='center', va='center')
    line(ax, [(xc + dc, yc), (xc + dc, yc + 2 * dc)], LEVEE, 3.0, z=6)
    line(ax, [(xc, yc + dc), (xc + 2 * dc, yc + dc)], LEVEE, 3.0, z=6)
    for p, q in [((.5, .5), (1.5, 1.5)), ((1.5, .5), (.5, 1.5))]:
        P = (xc + p[0] * dc, yc + p[1] * dc); Q = (xc + q[0] * dc, yc + q[1] * dc)
        line(ax, [P, Q], LEVEE, 1.8, ls=(0, (3, 2)), z=13)
        ax.plot(*P, 'o', ms=3.5, color=LEVEE, zorder=15); ax.plot(*Q, 'o', ms=3.5, color=LEVEE, zorder=15)
    yc2 = bullets(ax, 660, yc + 2 * dc + 14, t['nc'], 300)
    # (d) 天端の決め方
    text(ax, 1010, 30, t['d'], 12, weight='bold')
    X0, CW = 1050, 112
    zg = [9.6, 10.0, 10.0, 10.4, 10.4, 10.8]
    Y = lambda z: 430 - (z - 9.5) * 230
    hl = 0.3
    for i, z in enumerate(zg):
        col = WATER if i == 0 else (PLOT1 if i in (1, 2) else (PLOT2 if i in (3, 4) else ROAD))
        rect(ax, X0 + i * CW, Y(z), CW, 470 - Y(z), SOIL, zorder=1)
        rect(ax, X0 + i * CW, Y(z) - 6, CW, 6, col, zorder=2)
        line(ax, [(X0 + i * CW, Y(z)), (X0 + (i + 1) * CW, Y(z))], BED, 1.2, z=5)
        text(ax, X0 + (i + .5) * CW, 478, t['cells'][i], 9.0, BLUE if i == 0 else (MUTED if i == 5 else DGREEN),
             ha='center')
    for i in range(1, 6):
        line(ax, [(X0 + i * CW, Y(max(zg[i - 1], zg[i]))), (X0 + i * CW, 470)], MUTED, .7, ls=(0, (2, 3)), z=4)
    # 壁(エッジ 0|1 と 2|3)と、壁にしないエッジ 4|5
    for i, zc in [(1, zg[1] + hl), (3, zg[3] + hl)]:
        xw = X0 + i * CW
        rect(ax, xw - 4, Y(zc), 8, Y(max(zg[i - 1], zg[i])) - Y(zc), LEVEE, zorder=7)
    xw = X0 + 5 * CW
    line(ax, [(xw - 30, Y(zg[4] + hl)), (xw - 2, Y(zg[4] + hl))], LEVEE, 1.0, ls=(0, (3, 2)), z=7)
    ax.add_patch(FancyArrowPatch((X0 + 3 * CW + 12, Y(zg[3])), (X0 + 3 * CW + 12, Y(zg[3] + hl)), arrowstyle='<->',
                                 mutation_scale=7, color=LEVEE, lw=.8, shrinkA=0, shrinkB=0, zorder=9))
    text(ax, X0 + 3 * CW + 18, Y(zg[3] + hl / 2), t['lev'], 8.6, LEVEE, va='center')
    text(ax, X0 + CW + 10, Y(zg[1] + hl) - 4, t['e1'], 9.0, INK, va='bottom')
    text(ax, X0 + 3 * CW - 10, Y(zg[3] + hl) - 4, t['e3'], 9.0, INK, ha='right', va='bottom')
    text(ax, X0 + 5 * CW + 6, Y(zg[5]) - 6, t['e5'], 9.0, INK, va='bottom')
    yd = bullets(ax, 1010, 512, t['nd'], 742)
    y = max(ya, yc2, yd) + 10
    line(ax, [(48, y), (1752, y)], RULE, .9)
    text(ax, 48, y + 12, t['foot'], 9.0, MUTED)
    fit_height(fig, ax, y + 48)
    return fig


def draw(lang):
    out = []
    with drawing_style():
        out.append(export(build_repr(lang), 'paddy_repr', lang))
        out.append(export(build_device(lang), 'paddy_device', lang))
        out.append(export(build_exchange(lang), 'paddy_exchange', lang))
        out.append(export(build_plots(lang), 'paddy_plots', lang))
    return out[-1]
