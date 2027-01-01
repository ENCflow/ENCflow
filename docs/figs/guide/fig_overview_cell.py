"""overview_cell: what one cell holds, and the processes that add to it or take from it."""
from _overview import *
from matplotlib.patches import FancyArrowPatch, Ellipse

T = {'ja': {
    'title': '1 つのセルが持つ量と、それを増やす過程・減らす過程',
    'sub': 'どの過程も、この同じ量を読み書きする。1 つの過程が量を変えると、ほかの過程は、変わったあとの値で計算する。',
    'grid': '土地を、同じ大きさの\nセルに分ける', 'nb': '水は、まわりの 8 つの\nセルとやりとりする',
    'rain': '雨・雪', 'et': '蒸発散', 'melt': '融雪', 'inf': 'しみ込み', 'seep': '湧出', 'ero': '侵食', 'dep': '堆積', 'deep': '深い浸透',
    'side': 'となりの\nセルへ', 'gside': '地中の\n流れ', 'plus': '増やす', 'minus': '減らす', 'hold': 'セルの中の量',
    'rows': [('1', BLUE, '葉や枝の水', '', '雨', '蒸発'),
             ('2', BLUE, '積雪・氷', 'swe, hi', '雪', 'とける、\n流れ下る'),
             ('3', BLUE, '水の深さ・速さ', 'h, u, v', '雨、融雪、湧出、\n流入', 'しみ込み、蒸発、\n流出'),
             ('4', ORANGE, '流れが運ぶ土砂', 'hs', '侵食、斜面の崩壊', '堆積'),
             ('5', TEAL, '溶けた物質・塩分', 'cq, hss', '排水、肥料、海水', '沈降、分解'),
             ('6', MAGENTA, '流木・瓦礫・漂流物', 'hd, hbd, dfn', '倒れた木、\n壊れた家屋', '止まる、\n引っかかる'),
             ('7', ORANGE, '地盤高・土の厚さ', 'z, sd', '堆積、隆起、溶岩', '侵食、沈下'),
             ('8', BLUE, '土の中の水', 'hg', 'しみ込み', '湧出、蒸散、\n揚水'),
             ('9', BLUE, '基岩・下水道の水', 'hg2, hgc', '深い浸透、\n地表からの流入', '湧出、\nポンプ排水')]},
  'en': {
    'title': 'What one cell holds, and the processes that add to it or take from it',
    'sub': 'All processes read and write these same quantities: once one process changes a value, the others compute with the changed value.',
    'grid': 'The land is divided into\ncells of equal size', 'nb': 'Water is exchanged\nwith the 8 cells around',
    'rain': 'rain, snow', 'et': 'evaporation', 'melt': 'melt', 'inf': 'infiltration', 'seep': 'seepage', 'ero': 'erosion', 'dep': 'deposition', 'deep': 'deep percolation',
    'side': 'to the\nnext cells', 'gside': 'lateral\nflow', 'plus': 'added by', 'minus': 'taken by', 'hold': 'held in the cell',
    'rows': [('1', BLUE, 'water on leaves', '', 'rain', 'evaporation'),
             ('2', BLUE, 'snow and ice', 'swe, hi', 'snowfall', 'melt, ice flow'),
             ('3', BLUE, 'depth, velocity', 'h, u, v', 'rain, melt,\nseepage, inflow', 'infiltration,\nevap., outflow'),
             ('4', ORANGE, 'moving sediment', 'hs', 'erosion, landslides', 'deposition'),
             ('5', TEAL, 'solutes, salt', 'cq, hss', 'drainage,\nfertilizer, sea', 'settling, decay'),
             ('6', MAGENTA, 'wood, debris', 'hd, hbd, dfn', 'fallen trees, broken houses', 'stranding, trapping'),
             ('7', ORANGE, 'ground, soil depth', 'z, sd', 'deposition, uplift, lava', 'erosion, subsidence'),
             ('8', BLUE, 'soil water', 'hg', 'infiltration', 'seepage, plants, wells'),
             ('9', BLUE, 'rock, sewer water', 'hg2, hgc', 'percolation, inlets', 'seepage, pumping')]}}


def lab(ax, x, y, s, size=8.6, ha='center', color=INK):
    return text(ax, x, y, s, size, ha=ha, va='center', color=color,
                bbox=dict(boxstyle='round,pad=0.18', facecolor='white', edgecolor='none', alpha=0.86))


def build(lang):
    t = T[lang]
    dy = -96 if PAPER else 0
    fig, ax = canvas(846 + dy, W)
    title(ax, t['title'], t['sub'])
    # --- grid (oblique)
    gx, gy, dx, sx, hh, nx, ny = 168, 236 + dy, 41, 22, 30, 6, 6
    P = lambda i, j: (gx + i * dx - j * sx + 0.0, gy + j * hh)
    wet = {(0, 0), (1, 1), (1, 2), (2, 3), (3, 3), (4, 4), (5, 5), (2, 2), (4, 3)}
    for j in range(ny):
        for i in range(nx):
            poly(ax, [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)], WATER if (i, j) in wet else '#eef0ea', GRID, 0.9, z=2)
    ci, cj = 3, 3
    cell = [P(ci, cj), P(ci + 1, cj), P(ci + 1, cj + 1), P(ci, cj + 1)]
    c0 = np.mean(cell, axis=0)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            if a or b:
                c1 = np.array([gx + (ci + a + .5) * dx - (cj + b + .5) * sx, gy + (cj + b + .5) * hh])
                v = c1 - c0
                arrow(ax, [c0 + 0.34 * v, c0 + 0.98 * v], BLUE, 1.2, size=7, z=7)
    poly(ax, cell, BLUE, BLUE, 1.6, z=6)
    text(ax, 48, 158 + dy, t['grid'], 9.5)
    text(ax, 48, gy + ny * hh + 22, t['nb'], 9.5, color=MUTED)
    # --- column
    x0, x1, xs = 476, 884, 606
    yg, ysoil, yrock = 470 + dy, 648 + dy, 800 + dy
    ysurf, ysnow, ytab = 338 + dy, 412 + dy, 560 + dy
    for q, top in ((cell[0], (x0, 300 + dy)), (cell[3], (x0, yrock))):
        line(ax, [q, top], BLUE, 0.9, ls=(0, (4, 3)), z=5)
    rect(ax, x0, yg, x1 - x0, ysoil - yg, SOIL, z=2)
    rect(ax, x0, ytab, x1 - x0, ysoil - ytab, '#c6d6e2', z=3)
    line(ax, [(x0, ytab), (x1, ytab)], BLUE, 1.3, ls=(0, (5, 3)), z=5)
    rect(ax, x0, ysoil, x1 - x0, yrock - ysoil, ROCK, z=2)
    for a, b in (((x0 + 40, ysoil + 18), (x0 + 96, ysoil + 66)), ((x0 + 150, ysoil + 60), (x0 + 230, ysoil + 112)), ((x1 - 90, ysoil + 20), (x1 - 30, ysoil + 78))):
        line(ax, [a, b], '#a9a59c', 1.1, z=3)
    rect(ax, x0, ysnow, xs - x0, yg - ysnow, '#f4f9fd', '#a9c3d8', 1.0, z=3)
    for k in range(9):
        ax.add_patch(Circle((x0 + 14 + 13 * k, ysnow + 16 + 24 * (k % 2)), 2.2, facecolor='#a9c3d8', edgecolor='none', zorder=4))
    rect(ax, xs, ysurf, x1 - xs, yg - ysurf, WATER, z=3)
    ripple(ax, xs, x1, ysurf, amp=3, wave=44, lw=2.0)
    line(ax, [(x0, yg), (x1, yg)], SOIL_EDGE, 2.4, z=6)
    line(ax, [(x0, ysnow), (x0, yrock), (x1, yrock), (x1, ysurf)], MUTED, 1.2, z=6)
    # tree
    xt = x0 + 46
    rect(ax, xt - 4, 332 + dy, 8, ysnow - 332 - dy, '#8c7b63', z=4)
    poly(ax, [(xt - 36, 352 + dy), (xt + 36, 352 + dy), (xt, 262 + dy)], '#7fa58a', z=5)
    # floating log, grains, solutes
    ax.add_patch(FancyBboxPatch((x1 - 104, ysurf - 9), 62, 9, boxstyle='round,pad=4', facecolor='#9a7b55', edgecolor=SOIL_EDGE, lw=0.8, zorder=8))
    rng = np.random.default_rng(3)
    for k in range(16):
        grain(ax, xs + 18 + (x1 - xs - 36) * rng.random(), yg - 10 - 46 * rng.random() ** 1.5, 3.6, z=5)
    for k in range(15):
        ax.add_patch(Circle((xs + 14 + (x1 - xs - 28) * rng.random(), ysurf + 16 + 84 * rng.random()), 2.4, facecolor=TEAL, edgecolor='none', zorder=5))
    # exchange arrows
    for k in range(6):
        line(ax, [(x0 + 150 + 26 * k, 176 + dy), (x0 + 142 + 26 * k, 206 + dy)], BLUE, 1.5)
    arrow(ax, [(x0 + 206, 216 + dy), (x0 + 206, ysurf - 16)], BLUE, 2.2, size=13)
    lab(ax, x0 + 206, 262 + dy, t['rain'])
    arrow(ax, [(x1 - 30, ysurf - 20), (x1 - 30, 196 + dy)], BLUE, 1.6, ls=(0, (4, 2)), size=12)
    lab(ax, x1 - 36, 262 + dy, t['et'])
    arrow(ax, [(xs - 44, ysnow + 22), (xs + 22, ysnow + 22)], BLUE, 1.8, size=11)
    lab(ax, xs - 52, ysnow + 44, t['melt'])
    arrow(ax, [(xs + 34, yg - 26), (xs + 34, yg + 74)], BLUE, 2.0, size=12)
    lab(ax, xs + 34, yg + 30, t['inf'])
    arrow(ax, [(x1 - 38, yg + 76), (x1 - 38, yg - 30)], BLUE, 2.0, size=12)
    lab(ax, x1 - 40, yg + (46 if lang == 'ja' else 68), t['seep'])
    arrow(ax, [(xs + 132, yg + 20), (xs + 132, yg - 40)], ORANGE, 2.0, size=12)
    arrow(ax, [(xs + 166, yg - 40), (xs + 166, yg + 20)], ORANGE, 2.0, size=12)
    lab(ax, xs + 128, yg - 56, t['ero'])
    lab(ax, xs + 158, yg + 40, t['dep'])
    arrow(ax, [(x0 + 64, ysoil - 34), (x0 + 64, ysoil + 54)], BLUE, 1.8, size=12)
    lab(ax, x0 + 84, ysoil + 26, t['deep'], ha='left')
    for y, lw, s in ((ysurf + 62, 2.6, t['side']), (ytab + 44, 1.8, t['gside'])):
        ax.add_patch(FancyArrowPatch((x0 - 84 if y > yg else x0 - 84, y), (x0 - 6, y), arrowstyle='<|-|>', mutation_scale=12, color=BLUE, lw=lw,
                                     shrinkA=0, shrinkB=0, zorder=10))
        text(ax, x0 - 48, y - 12, s, 8.2, color=MUTED, ha='center', va='bottom')
    # badges on the column
    for (n, c, *_), (x, y) in zip(t['rows'], [(xt, 322 + dy), (x0 + 24, ysnow + 24), (xs + 28, ysurf + 30), (xs + 82, yg - 20), (x1 - 74, ysurf + 46), (x1 - 128, ysurf - 8),
                                              (x0 - 24, yg), (x0 + 210, ytab + 48), (x0 + 30, yrock - 32)]):
        badge(ax, x, y, n, c)
    # --- list
    xl, xa, xb, yt, rh = 926, 1158, 1322, 150 + dy, 70
    text(ax, xl + 38, yt, t['hold'], 8.8, color=MUTED, va='center')
    text(ax, xa, yt, t['plus'], 8.8, color=MUTED, va='center')
    text(ax, xb, yt, t['minus'], 8.8, color=MUTED, va='center')
    for k, (n, c, name, sym, a, b) in enumerate(t['rows']):
        y = yt + 24 + rh * k
        line(ax, [(xl, y), (1462, y)], RULE, 1.0)
        badge(ax, xl + 14, y + 27, n, c)
        text(ax, xl + 38, y + 27 - (11 if sym else 0), name, 9.5, va='center', weight='bold')
        if sym:
            text(ax, xl + 38, y + 48, sym, 8.4, color=MUTED, va='center')
        kblock(ax, xa, y + 12, a, xb - xa - 14, 8.6)
        kblock(ax, xb, y + 12, b, 1468 - xb, 8.6)
    return fig


def draw(lang):
    return render(build, 'overview_cell', lang)
