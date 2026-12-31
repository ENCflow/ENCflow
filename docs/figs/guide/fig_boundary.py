"""境界条件の章(docs/users_guide/boundary.md)の説明の図。

Regenerate only these figures with make_guide_figs.py boundary.

boundary_families(図 1): 配置の例(16 列 × 11 行。添字は 1 から)。外縁の 4 辺に型 3・2・1・0(北・東・南・西)を置き、
西辺の 3 つのセルの外側の面だけを区間流入(D)で上書きして、内部ソース(B)と水位規定(C)のセル集合を置く。
boundary_where(図 2): 辺境界が働く所。有効で海でないセルが格子の枠に接する面だけ(m_swflow_enc_bc の put_bc_faces が
x ≤ 0・sw > 0 のセルを飛ばし、bc_open_face が枠内の x = 0 への面を閉じる)。(a) 有効なセルが枠に接する、(b) 周りが
nodata の流域(出口は水位規定 η = −999)、(c) 海域マスクが枠に接する(海の水位は潮位)。
boundary_types(図 3): 型 0〜3 の振る舞いの縦断の模式図。put_bc_faces(型 1 の段落ちと流出だけの max、型 2 の偏差に
比例する透過、乾いた境界セルの流束 0)と put_neumann_face(型 3 の鏡像)に合わせる。
boundary_periodic(図 4): 型 4(周期)。(a) 両端に付ける 3 行の写し(m_parallel の dcp%nwrap)、(b) 南の辺から出た
流れが北の辺から入ること、(c) 計算が表す、同じ地形が続く海岸。
boundary_cells(図 5): セルに与える 3 つの条件の違い(boundary_h の湧き出し・吸い込みと水位規定、init_inflow・bc_init の
区間流入、m_swflow_enc_scalar の境界から入る水の濃度)。
色はセルに与える条件(B・C・D)だけに使い、辺の型は線の形と文字で区別する。図の番号は boundary.md の順。データ不要。
"""
from _terms import *

C_SRC, F_SRC = '#a2408c', '#f4dfee'   # B 内部ソース
C_STG, F_STG = BLUE, '#d8e7f8'        # C 水位規定
C_INF, F_INF = ORANGE, '#fbe3d8'      # D 区間流入
OUTSIDE = '#ebe9e4'                    # 枠の外
GHOST = '#f3f1ec'                      # 型 3 の鏡像(枠の外)
NODATA = '#e2ded6'                     # 無効なセル
SEA = '#bcd6f1'                        # 海域マスクの海セル
DOMAIN = '#fafaf7'
DASH = (0, (3.5, 2.5))


def bullets(ax, x, y, items, width, size=9.6, gap=6):
    """「・」付きの段落を順に置き、最後の下端の y を返す。"""
    for s in items:
        text(ax, x, y, '•', size, MUTED)
        y = mparagraph(ax, x + 16, y, s, width - 16, size, INK) + gap
    return y


def fit_height(fig, ax, h):
    """説明用キャンバスの高さを h ピクセルに詰める(1 データ単位 = 1 ピクセルのまま。fig_paddy と同じ)。"""
    fig.set_size_inches(fig.get_size_inches()[0], h / fig.dpi)
    ax.set_ylim(h, 0)


def footer(ax, y, s):
    line(ax, [(48, y), (1752, y)], RULE, .9)
    text(ax, 48, y + 12, s, 9.0, MUTED)
    return y + 48


def poly(ax, pts, fill, edge='none', lw=1.0, z=2, **kw):
    p = Polygon(pts, closed=True, fc=fill, ec=edge, lw=lw, zorder=z, joinstyle='round', **kw)
    ax.add_patch(p)
    return p


def cell_set(ax, x, y, cs, letter, color, fill, size=10):
    rect(ax, x, y, cs, cs, fill, color, 1.3, zorder=4)
    text(ax, x + cs / 2, y + cs / 2, letter, size, color, ha='center', va='center', weight='bold')


def arrows_key(ax, x, y, t, size=9.6):
    """矢印の凡例(実線 = 外へ出る向き、破線 = 内へ入る向き)。最後の行の下の y を返す。"""
    arrow(ax, [(x, y + 11), (x + 44, y + 11)], INK, 1.5, size=10)
    text(ax, x + 56, y, t['out'], size)
    arrow(ax, [(x, y + 41), (x + 44, y + 41)], INK, 1.5, ls=DASH, size=10)
    text(ax, x + 56, y + 30, t['in'], size)
    return y + 62


# ---------------------------------------------------------------- 図 1 配置の例
NX1, NY1, CS1 = 16, 11, 44
SOURCE = [(5, 4), (5, 5)]
STAGE = [(12, 9), (13, 9), (13, 10)]
INFLOW = [(1, 6), (1, 7), (1, 8)]

T1 = {'ja': {
 'title': '配置の例(16 列 × 11 行)',
 'idx': '添字 (i, j) は 1 から数えます。i は西 → 東、j は北 → 南です。',
 'north': '北辺 j = 1: 型 3 側方 Neumann',
 'ghost': '枠の外は鏡像(同じ地形・同じ流れが続く)',
 'east': '東辺 i = nx:\n型 2 長波放射\n(水位の偏差に応じて\n出入りする)',
 'south': '南辺 j = ny: 型 1 自由流出(出るだけ)',
 'west': '西辺 i = 1:\n型 0 壁',
 'key': 'セルに与える条件',
 'B': '内部ソース  (5, 4)・(5, 5)',
 'C': '水位規定  (12, 9)・(13, 9)・(13, 10)',
 'D': '区間流入  (1, 6)〜(1, 8)',
 'Dn': '西辺の壁を、この 3 つのセルの外側の面だけ上書きします。',
 'arr': '矢印', 'out': '外へ出る向き', 'in': '内へ入る向き',
 'notes': ['矢印は流れが許される向きを示し、流量の大きさや計算結果ではありません。',
           '辺の型が働くのは、格子の枠に接する有効で海でないセルの外側の面だけです(図 2)。型ごとの振る舞いは図 3、'
           'B・C・D の違いは図 5 にあります。',
           '4 つの型と 3 つのセル条件を 1 枚に描くための配置で、本文の入力例とは別です。'],
 'foot': '模式図。ENC の 8 方向の面は描いていません。'},
 'en': {
 'title': 'Example layout (16 columns × 11 rows)',
 'idx': 'The indices (i, j) start at 1. i runs west → east and j runs north → south.',
 'north': 'North edge j = 1: type 3 lateral Neumann',
 'ghost': 'Outside the frame: mirror (the same terrain and flow continue)',
 'east': 'East edge i = nx:\ntype 2 long-wave\nradiation (in and out\nwith the level deviation)',
 'south': 'South edge j = ny: type 1 free outflow (out only)',
 'west': 'West edge i = 1:\ntype 0 wall',
 'key': 'Conditions on cells',
 'B': 'internal source  (5, 4), (5, 5)',
 'C': 'prescribed water level  (12, 9), (13, 9), (13, 10)',
 'D': 'segment inflow  (1, 6) to (1, 8)',
 'Dn': 'Replaces the west wall on the outer faces of these three cells only.',
 'arr': 'Arrows', 'out': 'out of the domain', 'in': 'into the domain',
 'notes': ['The arrows show the directions in which flow is allowed, not discharges or computed results.',
           'An edge type acts only on the outer faces of valid non-sea cells that touch the grid frame (Figure 2). '
           'Figure 3 shows how each type behaves, and Figure 5 the differences between B, C and D.',
           'The layout puts the four types and the three cell conditions in one picture. It is not the input '
           'example of the text.'],
 'foot': 'Schematic. The eight face directions of ENC are not drawn.'}}


def build_families(lang):
    t = T1[lang]
    fig, ax = canvas(1100)
    X0, Y0, cs = 300, 250, CS1
    W, H = NX1 * cs, NY1 * cs
    E, S = X0 + W, Y0 + H
    text(ax, 48, 30, t['title'], 12.5, weight='bold')
    text(ax, 48, 66, t['idx'], 9.4, MUTED)
    rect(ax, X0, Y0, W, H, DOMAIN, zorder=0)
    for i in range(1, NX1):
        line(ax, [(X0 + i * cs, Y0), (X0 + i * cs, S)], RULE, .7, z=1)
    for j in range(1, NY1):
        line(ax, [(X0, Y0 + j * cs), (E, Y0 + j * cs)], RULE, .7, z=1)
    # 型 3 の鏡像の行(枠の外)
    for i in range(NX1):
        rect(ax, X0 + i * cs, Y0 - cs, cs, cs, GHOST, MUTED, .8, zorder=1, ls=DASH)
    text(ax, E + 16, Y0 - cs / 2, t['ghost'], 9.2, MUTED, va='center')
    for i in range(1, NX1 + 1):
        text(ax, X0 + (i - .5) * cs, Y0 - cs - 16, str(i), 8.6, MUTED, ha='center', va='center')
    for j in range(1, NY1 + 1):
        text(ax, X0 - 66, Y0 + (j - .5) * cs, str(j), 8.6, MUTED, ha='right', va='center')
    text(ax, X0 + W / 2, Y0 - cs - 52, t['north'], 10.4, ha='center', va='center')
    # セル集合
    for cells, letter, c, f in ((SOURCE, 'B', C_SRC, F_SRC), (STAGE, 'C', C_STG, F_STG), (INFLOW, 'D', C_INF, F_INF)):
        for i, j in cells:
            cell_set(ax, X0 + (i - 1) * cs, Y0 + (j - 1) * cs, cs, letter, c, f)
    # 北辺(型 3): 破線の枠と、鏡像の行へ続く出入り
    line(ax, [(X0, Y0), (E, Y0)], INK, 2.0, ls=(0, (6, 4)), z=8)
    for i in (10, 13):
        x = X0 + (i - .5) * cs
        arrow(ax, [(x - 7, Y0 + 18), (x - 7, Y0 - 34)], INK, 1.5, size=10, z=11)
        arrow(ax, [(x + 7, Y0 - 34), (x + 7, Y0 + 18)], INK, 1.5, ls=DASH, size=10, z=11)
    # 東辺(型 2): 出入りとも
    line(ax, [(E, Y0), (E, S)], INK, 2.0, z=8)
    for j in (2, 4, 6, 8, 10):
        y = Y0 + (j - .5) * cs
        arrow(ax, [(E - 16, y - 7), (E + 40, y - 7)], INK, 1.5, size=10, z=11)
        arrow(ax, [(E + 40, y + 7), (E - 16, y + 7)], INK, 1.5, ls=DASH, size=10, z=11)
    text(ax, E + 56, Y0 + 40, t['east'], 9.6)
    # 南辺(型 1): 出るだけ
    line(ax, [(X0, S), (E, S)], INK, 2.0, z=8)
    for i in (2, 5, 8, 11, 14):
        x = X0 + (i - .5) * cs
        arrow(ax, [(x, S - 14), (x, S + 36)], INK, 1.5, size=10, z=11)
    text(ax, X0 + W / 2, S + 58, t['south'], 10.4, ha='center', va='center')
    # 西辺(型 0)と、面を上書きする区間流入 D
    yd0, yd1 = Y0 + (INFLOW[0][1] - 1) * cs, Y0 + INFLOW[-1][1] * cs
    line(ax, [(X0, Y0), (X0, yd0)], INK, 3.4, z=8)
    line(ax, [(X0, yd1), (X0, S)], INK, 3.4, z=8)
    line(ax, [(X0, yd0), (X0, yd1)], C_INF, 3.4, z=8)
    for _, j in INFLOW:
        y = Y0 + (j - .5) * cs
        arrow(ax, [(X0 - 50, y), (X0 + 10, y)], C_INF, 1.7, size=10, z=11)
    text(ax, 48, Y0 + 6, t['west'], 9.6)
    # 凡例: セルに与える条件と矢印
    kx, ky = 1270, 400
    text(ax, kx, ky, t['key'], 10.6, weight='bold')
    y = ky + 40
    for letter, c, f, key in (('B', C_SRC, F_SRC, 'B'), ('C', C_STG, F_STG, 'C'), ('D', C_INF, F_INF, 'D')):
        cell_set(ax, kx, y, 28, letter, c, f, size=9.4)
        text(ax, kx + 42, y + 3, t[key], 9.6)
        y += 44
    y = mparagraph(ax, kx + 42, y - 14, t['Dn'], 440, 9.2, MUTED) + 30
    text(ax, kx, y, t['arr'], 10.6, weight='bold')
    arrows_key(ax, kx, y + 38, t)
    y = bullets(ax, 48, S + 104, t['notes'], 1704)
    fit_height(fig, ax, footer(ax, y + 6, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 2 辺境界が働く所
NX2, NY2, CS2 = 10, 8, 38
BASIN = ['..........',
         '..###.....',
         '.######...',
         '.#######..',
         '..######..',
         '...#####..',
         '......#...',
         '..........']
OUTLET = (7, 7)

T2 = {'ja': {
 'a': '(a) 有効なセルが枠に接する', 'b': '(b) 周りが nodata の流域', 'c': '(c) 海域マスクが枠に接する',
 'la': '南辺 = 型 1: 枠に接するセルから外へ出る',
 'lb': '南辺 = 型 1 でも働かない(枠に接するのは nodata)',
 'lc1': '西辺 = 型 1: 陸のセルから外へ出る',
 'lc2': '東辺 = 型 2 でも海セルには働かない',
 'sea': '海\n(fn_sw)', 'tide': '水位は潮位', 'cn': 'η = −999',
 'na': '辺の型は、格子の枠に接する有効なセルの外側の面に働きます。',
 'nb': '有効なセルと nodata の間の面は壁です。流域の出口から水を出すには、出口のセルを水位規定にして '
       'η = −999(河床より低い)にします(常に空の排水口)。',
 'nc': '海域マスク(fn_sw)の海セルには、辺の型も内部ソース・水位規定・区間流入も働きません(置くと起動時に'
       '止まります)。海の水位は潮位(fn_tide)が与えます。',
 'k': [('valid', '有効なセル'), ('nodata', 'nodata(無効なセル)'), ('sea', '海セル(fn_sw)'),
       ('wall', '閉じた面(壁)'), ('none', '辺の型が働かない枠'), ('flow', '辺の型による流れ')],
 'foot': '模式図。セルの数と流域の形は例です。'},
 'en': {
 'a': '(a) Valid cells touch the frame', 'b': '(b) A basin surrounded by nodata', 'c': '(c) The sea mask touches the frame',
 'la': 'South edge = type 1: water leaves from the cells that touch the frame',
 'lb': 'South edge = type 1 has no effect (only nodata touches the frame)',
 'lc1': 'West edge = type 1: water leaves from the land cells',
 'lc2': 'East edge = type 2 has no effect on sea cells',
 'sea': 'sea\n(fn_sw)', 'tide': 'level from\nthe tide', 'cn': 'η = −999',
 'na': 'An edge type acts on the outer faces of valid cells that touch the grid frame.',
 'nb': 'Faces between valid cells and nodata are walls. To let water out at the outlet of the basin, make the '
       'outlet cell a prescribed level with η = −999 (below the bed): an outlet that is always empty.',
 'nc': 'Neither the edge types nor sources, prescribed levels or segment inflows act on the sea cells of the sea '
       'mask (fn_sw); placing one there stops at start-up. The tide (fn_tide) gives the sea level.',
 'k': [('valid', 'valid cell'), ('nodata', 'nodata (invalid cell)'), ('sea', 'sea cell (fn_sw)'),
       ('wall', 'closed face (wall)'), ('none', 'frame where the edge type has no effect'),
       ('flow', 'flow by the edge type')],
 'foot': 'Schematic. The number of cells and the shape of the basin are examples.'}}


def face_lines(ax, x0, y0, cs, valid):
    """有効なセルと無効なセル・枠の外の間の面を閉じた面(壁)として描く。valid(i, j) は 1 始まり。"""
    for j in range(1, NY2 + 1):
        for i in range(1, NX2 + 1):
            if not valid(i, j):
                continue
            x, y = x0 + (i - 1) * cs, y0 + (j - 1) * cs
            for di, dj, a, b in ((-1, 0, (x, y), (x, y + cs)), (1, 0, (x + cs, y), (x + cs, y + cs)),
                                 (0, -1, (x, y), (x + cs, y)), (0, 1, (x, y + cs), (x + cs, y + cs))):
                ii, jj = i + di, j + dj
                inside = 1 <= ii <= NX2 and 1 <= jj <= NY2
                if inside and not valid(ii, jj):
                    line(ax, [a, b], INK, 2.8, z=8)


def base_grid(ax, x0, y0, cs, fill):
    """セルを塗る。fill(i, j) は 'valid'・'nodata'・'sea'。"""
    for j in range(1, NY2 + 1):
        for i in range(1, NX2 + 1):
            x, y = x0 + (i - 1) * cs, y0 + (j - 1) * cs
            k = fill(i, j)
            if k == 'nodata':
                rect(ax, x, y, cs, cs, NODATA, '#b9b3a8', 0, zorder=1, hatch='///')
            elif k == 'sea':
                rect(ax, x, y, cs, cs, SEA, 'none', 0, zorder=1)
            else:
                rect(ax, x, y, cs, cs, 'white', 'none', 0, zorder=1)
    for i in range(NX2 + 1):
        line(ax, [(x0 + i * cs, y0), (x0 + i * cs, y0 + NY2 * cs)], RULE, .7, z=2)
    for j in range(NY2 + 1):
        line(ax, [(x0, y0 + j * cs), (x0 + NX2 * cs, y0 + j * cs)], RULE, .7, z=2)


def frame(ax, x0, y0, cs, side, kind, cols=None):
    """枠の一辺。kind は 'wall'(閉じた面)・'none'(働かない)。cols は辺に沿う範囲(1 始まり)。"""
    n = NX2 if side in 'ns' else NY2
    a, b = cols or (1, n)
    if side == 'n':
        p = [(x0 + (a - 1) * cs, y0), (x0 + b * cs, y0)]
    elif side == 's':
        p = [(x0 + (a - 1) * cs, y0 + NY2 * cs), (x0 + b * cs, y0 + NY2 * cs)]
    elif side == 'w':
        p = [(x0, y0 + (a - 1) * cs), (x0, y0 + b * cs)]
    else:
        p = [(x0 + NX2 * cs, y0 + (a - 1) * cs), (x0 + NX2 * cs, y0 + b * cs)]
    if kind == 'wall':
        line(ax, p, INK, 2.8, z=8)
    else:
        line(ax, p, MUTED, 1.2, ls=DASH, z=8)


def legend_where(ax, x, y, t):
    xx = x
    for key, label in t['k']:
        if key in ('valid', 'nodata', 'sea'):
            fill = {'valid': 'white', 'nodata': NODATA, 'sea': SEA}[key]
            rect(ax, xx, y + 1, 26, 20, fill, '#b9b3a8' if key != 'sea' else 'none', .8 if key == 'valid' else 0,
                 zorder=3, hatch='///' if key == 'nodata' else None)
            if key == 'valid':
                rect(ax, xx, y + 1, 26, 20, 'none', RULE, .9, zorder=4)
        elif key == 'wall':
            line(ax, [(xx, y + 11), (xx + 26, y + 11)], INK, 2.8)
        elif key == 'none':
            line(ax, [(xx, y + 11), (xx + 26, y + 11)], MUTED, 1.2, ls=DASH)
        else:
            arrow(ax, [(xx, y + 11), (xx + 30, y + 11)], INK, 1.5, size=10)
        w = text(ax, xx + 38, y + 1, label, 9.4)
        ax.figure.canvas.draw()
        bb = w.get_window_extent(ax.figure.canvas.get_renderer())
        x1 = ax.transData.inverted().transform((bb.x1, bb.y1))[0]
        xx = x1 + 34


def build_where(lang):
    t = T2[lang]
    fig, ax = canvas(900)
    cs = CS2
    W, H = NX2 * cs, NY2 * cs
    px = [110, 690, 1270]
    gy = 112
    for k, x in zip('abc', px):
        text(ax, x - 40, 30, t[k], 11.6, weight='bold')
    # (a) 全面が有効
    x0 = px[0]
    base_grid(ax, x0, gy, cs, lambda i, j: 'valid')
    for side in 'nwe':
        frame(ax, x0, gy, cs, side, 'wall')
    line(ax, [(x0, gy + H), (x0 + W, gy + H)], INK, 1.6, z=8)
    for i in range(1, NX2 + 1, 2):
        x = x0 + (i - .5) * cs
        arrow(ax, [(x, gy + H - 12), (x, gy + H + 30)], INK, 1.5, size=10, z=11)
    ya = mparagraph(ax, x0 - 40, gy + H + 46, t['la'], 470, 9.6)
    ya = mparagraph(ax, x0 - 40, ya + 10, t['na'], 470, 9.6, MUTED)
    # (b) 周りが nodata の流域
    x0 = px[1]
    valid = lambda i, j: BASIN[j - 1][i - 1] == '#'
    base_grid(ax, x0, gy, cs, lambda i, j: 'valid' if valid(i, j) else 'nodata')
    face_lines(ax, x0, gy, cs, valid)
    for side in 'nswe':
        frame(ax, x0, gy, cs, side, 'none')
    i, j = OUTLET
    cx, cy = x0 + (i - 1) * cs, gy + (j - 1) * cs
    cell_set(ax, cx, cy, cs, 'C', C_STG, F_STG, size=9.6)
    arrow(ax, [(cx + cs / 2, cy - 30), (cx + cs / 2, cy + 4)], BLUE, 1.6, size=10, z=11)
    text(ax, cx + cs + 10, cy + cs / 2, t['cn'], 9.4, C_STG, va='center')
    yb = mparagraph(ax, x0 - 40, gy + H + 46, t['lb'], 470, 9.6)
    yb = mparagraph(ax, x0 - 40, yb + 10, t['nb'], 470, 9.6, MUTED)
    # (c) 海域マスクが枠に接する(東の 3 列が海)
    x0 = px[2]
    sea = lambda i, j: i >= 8
    base_grid(ax, x0, gy, cs, lambda i, j: 'sea' if sea(i, j) else 'valid')
    frame(ax, x0, gy, cs, 'n', 'wall', (1, 7))
    frame(ax, x0, gy, cs, 's', 'wall', (1, 7))
    frame(ax, x0, gy, cs, 'n', 'none', (8, 10))
    frame(ax, x0, gy, cs, 's', 'none', (8, 10))
    frame(ax, x0, gy, cs, 'e', 'none')
    line(ax, [(x0, gy), (x0, gy + H)], INK, 1.6, z=8)
    for j in range(1, NY2 + 1, 2):
        y = gy + (j - .5) * cs
        arrow(ax, [(x0 + 12, y), (x0 - 30, y)], INK, 1.5, size=10, z=11)
    line(ax, [(x0 + 7 * cs, gy), (x0 + 7 * cs, gy + H)], BLUE, 1.2, z=7)
    text(ax, x0 + 8.5 * cs, gy + H / 2 - 26, t['sea'], 9.6, INK, ha='center', va='center')
    text(ax, x0 + 8.5 * cs, gy + H / 2 + 34, t['tide'], 8.8, INK, ha='center', va='center')
    yc = mparagraph(ax, x0 - 40, gy + H + 46, t['lc1'], 470, 9.6)
    yc = mparagraph(ax, x0 - 40, yc + 4, t['lc2'], 470, 9.6)
    yc = mparagraph(ax, x0 - 40, yc + 10, t['nc'], 470, 9.6, MUTED)
    y = max(ya, yb, yc) + 26
    legend_where(ax, 70, y, t)
    fit_height(fig, ax, footer(ax, y + 46, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 3 型ごとの振る舞い
PW, PH, XF = 440, 112, 352     # 縦断の箱の幅・高さ、箱の左端から枠までの距離

T3 = {'ja': {
 'cols': ['静水', '外へ向かう流れ・波', '枠の外から内への流れ'],
 'rows': [('型 0 壁(既定)', '水を通しません。'),
          ('型 1 自由流出', '流れと段落ちで出るだけで、入りません。'),
          ('型 2 長波放射', '基準水位からの偏差に応じて出入りします。'),
          ('型 3 側方 Neumann', '枠の外にも同じ地形・同じ流れが続く扱いです。')],
 'res': [['流束 0', '反射する', '入らない'],
         ['段落ちで抜ける(静水でも)', '自分の流速のまま出る', '入らない'],
         ['基準水位の静水は流束 0', '基準からの偏差に比例して出る', '基準より低いと入る(引き波)'],
         ['外も同じ水面で流束 0', '外へ続く流れとして出る', '内向きの流れとして入る']],
 'out': '枠外', 'mirror': '鏡像', 'ref': '$\\eta_{ref}$', 'refl': '反射', 'drop': '段落ち',
 'notes': ['型 1・2 は、境界セルが乾いていれば($h$ < dd)流束 0 で、境界から乾いたセルを濡らしません。型 3 は自セルと'
           '鏡像の両方が乾いたときだけ閉じます。',
           '辺へ向かう波(津波・高潮など)を外へ逃がすのは型 2 の役目です。型 3 は岸沿いに一様な流れ(沿岸流など)を通す'
           'ための型で、波の透過と反射の大きさは確かめていません。',
           '型 2 の基準水位 $\\eta_{ref}$ は bc_eta_*、なければ初期条件の e0(f_htype = 2)、なければ境界セルの初期水位です。'],
 'foot': '模式図。水面の形と矢印の長さは説明用で、計算結果ではありません。'},
 'en': {
 'cols': ['still water', 'flow or wave going out', 'flow from outside into the domain'],
 'rows': [('Type 0 wall (default)', 'No water passes.'),
          ('Type 1 free outflow', 'Water leaves with the flow and by the critical drop; none enters.'),
          ('Type 2 long-wave\nradiation', 'Water leaves and enters with the deviation from the reference level.'),
          ('Type 3 lateral Neumann', 'The same terrain and flow are treated as continuing outside the frame.')],
 'res': [['zero flux', 'reflects', 'does not enter'],
         ['drains by the critical drop (even still water)', 'leaves at its own velocity', 'does not enter'],
         ['zero flux for still water at the reference level', 'leaves in proportion to the deviation',
          'enters below the reference level (drawdown)'],
         ['the same level outside: zero flux', 'leaves as a flow that continues outside', 'enters as an inward flow']],
 'out': 'outside', 'mirror': 'mirror', 'ref': '$\\eta_{ref}$', 'refl': 'reflected', 'drop': 'drop',
 'notes': ['Types 1 and 2 give zero flux when the boundary cell is dry ($h$ < dd), so they do not wet dry cells from '
           'the boundary. Type 3 closes only when both the cell and its mirror are dry.',
           'Letting waves that head for an edge (tsunami, storm surge) leave is the job of type 2. Type 3 is for passing '
           'flows that are uniform along the coast (such as longshore currents); how much of a wave it transmits or '
           'reflects has not been checked.',
           'The reference level $\\eta_{ref}$ of type 2 is bc_eta_*, else e0 of the initial condition (f_htype = 2), '
           'else the initial level of each boundary cell.'],
 'foot': 'Schematic. The shapes of the water surfaces and the lengths of the arrows are for explanation, not '
         'computed results.'}}


def section(ax, px, py, surf, t, mirror=False):
    """縦断の模式図の箱。surf(x) は水面の y(画面の座標)。枠の位置 xf と水面の基準 yw、底 yb を返す。"""
    xf, yw, yb = px + XF, py + 46, py + PH - 18
    rect(ax, xf, py, PW - XF, PH, GHOST if mirror else OUTSIDE, zorder=0)
    text(ax, xf + (PW - XF) / 2, py + 6, t['mirror'] if mirror else t['out'], 8.8, MUTED, ha='center')
    xx = np.linspace(px + 6, xf, 120)
    ys = surf(xx)
    poly(ax, list(zip(xx, ys)) + [(xf, yb), (px + 6, yb)], WATER, z=2)
    line(ax, list(zip(xx, ys)), BLUE, 1.5, z=5)
    rect(ax, px + 6, yb, xf - px - 6, 9, SOIL, zorder=2)
    line(ax, [(px + 6, yb), (xf, yb)], BED, 1.3, z=5)
    if mirror:
        xo = np.linspace(xf, px + PW - 4, 40)
        yo = surf(2 * xf - xo)
        poly(ax, list(zip(xo, yo)) + [(px + PW - 4, yb), (xf, yb)], WATER, z=1, alpha=.5)
        line(ax, list(zip(xo, yo)), BLUE, 1.2, ls=DASH, z=5)
        line(ax, [(xf, yb), (px + PW - 4, yb)], BED, 1.1, ls=DASH, z=5)
    line(ax, [(xf, py - 4), (xf, py + PH + 4)], INK, 2.4, z=9)
    return xf, yw, yb


def out_arrow(ax, xf, y, inward=False):
    a, b = (xf - 36, y), (xf + 46, y)
    arrow(ax, [b, a] if inward else [a, b], INK, 1.9, size=12, z=12)


def blocked(ax, xf, y):
    arrow(ax, [(xf + 74, y), (xf + 12, y)], MUTED, 1.4, ls=DASH, size=10, z=11)
    text(ax, xf, y, '×', 15, INK, ha='center', va='center', weight='bold')


def build_types(lang):
    t = T3[lang]
    fig, ax = canvas(1200)
    cx = [340, 830, 1320]
    for c, x in enumerate(cx):
        text(ax, x + PW / 2, 34, t['cols'][c], 10.8, ha='center', weight='bold')
    flat = lambda yw: (lambda x: np.full_like(x, yw))
    ybot = 0
    for r in range(4):
        py = 84 + r * 200
        title = t['rows'][r][0]
        text(ax, 48, py + 10, title, 11.0, weight='bold')
        mparagraph(ax, 48, py + 44 + 33 * title.count('\n'), t['rows'][r][1], 250, 9.4, MUTED)
        for c in range(3):
            px = cx[c]
            yw = py + 46
            xf = px + XF
            mirror = r == 3
            if r == 0 and c == 1:
                surf = lambda x, yw=yw, xf=xf: yw - 20 * np.exp(-((x - (xf - 40)) / 42) ** 2)
            elif r == 1 and c == 0:
                surf = lambda x, yw=yw, xf=xf: yw + 30 * np.clip((x - (xf - 130)) / 130, 0, 1) ** 2
            elif r == 2 and c == 1:
                surf = lambda x, yw=yw, xf=xf: yw - 18 * np.exp(-((x - xf) / 80) ** 2)
            elif r == 2 and c == 2:
                surf = lambda x, yw=yw, xf=xf: yw + 16 * np.exp(-((x - xf) / 90) ** 2)
            else:
                surf = flat(yw)
            xf, yw, yb = section(ax, px, py, surf, t, mirror)
            ya = yb - 14
            if r == 2:
                line(ax, [(px + 6, yw), (px + PW - 4, yw)], MUTED, 1.0, ls=(0, (5, 3)), z=6)
                text(ax, px + 12, yw - 4, t['ref'], 10, MUTED, va='bottom')
            if r == 0 and c == 1:
                arrow(ax, [(px + 60, yw - 14), (px + 170, yw - 14)], BLUE, 1.6, size=11, z=11)
                arrow(ax, [(xf - 26, py + 10), (xf - 140, py + 10)], INK, 1.6, size=11, z=11)
                text(ax, xf - 150, py + 10, t['refl'], 9.0, INK, ha='right', va='center')
            if c == 2 and r in (0, 1):
                blocked(ax, xf, ya)
            if r == 1 and c == 0:
                out_arrow(ax, xf, yb - 8)
                text(ax, xf + (PW - XF) / 2, yb - 26, t['drop'], 8.8, INK, ha='center', va='bottom')
            if r == 1 and c == 1:
                arrow(ax, [(px + 70, ya), (px + 220, ya)], BLUE, 1.6, size=11, z=11)
                out_arrow(ax, xf, ya)
            if r == 2 and c == 1:
                out_arrow(ax, xf, ya)
            if r == 2 and c == 2:
                out_arrow(ax, xf, ya, inward=True)
            if r == 3 and c == 1:
                arrow(ax, [(px + 70, ya), (px + 220, ya)], BLUE, 1.6, size=11, z=11)
                out_arrow(ax, xf, ya)
                arrow(ax, [(xf + 52, ya), (px + PW - 8, ya)], BLUE, 1.3, ls=DASH, size=10, z=11)
            if r == 3 and c == 2:
                arrow(ax, [(px + PW - 8, ya), (xf + 52, ya)], BLUE, 1.3, ls=DASH, size=10, z=11)
                out_arrow(ax, xf, ya, inward=True)
                arrow(ax, [(px + 220, ya), (px + 70, ya)], BLUE, 1.6, size=11, z=11)
            yr = mparagraph(ax, px, py + PH + 12, t['res'][r][c], PW, 9.6)
            ybot = max(ybot, yr)
    y = bullets(ax, 48, ybot + 26, t['notes'], 1704)
    fit_height(fig, ax, footer(ax, y + 6, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 4 周期境界
F_N, F_S = '#bfe3d6', '#f3dfae'        # 北の端の 3 行・南の端の 3 行(とその写し)
LAND, LAND2 = '#e6dcc4', '#f3eee1'     # 陸(計算する帯・繰り返しの帯)
SEA2 = '#e3eefa'

TP = {'ja': {
 'a': '(a) 格子の行', 'b': '(b) 南の辺から出て、北の辺から入る', 'c': '(c) 計算が表すもの',
 'copy_n': '南の 3 行の写し', 'copy_s': '北の 3 行の写し', 'comp': '計算する行\n(N 行)', 'ny': 'ny = N + 6 行',
 'out': '南へ出ると…', 'in': '…同じ所で北から入る', 'seam': '北の辺と南の辺は、同じ 1 本の線(継ぎ目)です。',
 'band': '計算する帯', 'rep': '同じ帯の\n繰り返し', 'sea': '海', 'land': '陸', 'groyne': '突堤',
 'la': '計算するのは、写しを除いた N 行だけです。', 'na': '写しは、計算の始まりに反対側の行と照合します。計算の間は、プログラムが写し直します。',
 'lb': '水だけでなく、土砂・波・浮遊砂の濃度も、同じように続きます。',
 'nb': '継ぎ目の所の計算は、ほかの行とまったく同じです。',
 'lc': '同じ地形が、岸に沿って限りなく続きます。', 'nc': '突堤が 1 本の地形は、等間隔に並ぶ突堤の列になります。',
 'foot': '模式図。斜線は写しの行です。'},
 'en': {
 'a': '(a) Grid rows', 'b': '(b) Out in the south, in from the north', 'c': '(c) What the run represents',
 'copy_n': 'copies of the\n3 southern rows', 'copy_s': 'copies of the\n3 northern rows', 'comp': 'computed rows\n(N rows)', 'ny': 'ny = N + 6 rows',
 'out': 'out in the south ...', 'in': '... in from the north,\nat the same place', 'seam': 'The north side and the south side are one and the same line (the seam).',
 'band': 'computed strip', 'rep': 'the same strip\nrepeated', 'sea': 'sea', 'land': 'land', 'groyne': 'groyne',
 'la': 'Only the N rows without the copies are computed.',
 'na': 'The copies are checked against the opposite rows at the start. During the run the program renews them.',
 'lb': 'Not only water but also sediment, waves and the concentration of suspended sediment carry on in the same way.',
 'nb': 'The computation at the seam is exactly the same as in any other row.',
 'lc': 'The same terrain continues along the shore without end.',
 'nc': 'Terrain with one groyne becomes a row of groynes at equal spacing.',
 'foot': 'Schematic. Hatching marks the copied rows.'}}


def build_periodic(lang):
    t = TP[lang]
    fig, ax = canvas(900)
    px = [48, 636, 1224]
    for k, x in zip('abc', px):
        text(ax, x, 30, t[k], 11.6, weight='bold')
    y0, H = 84, 384
    # (a) 格子の行: 写し 3 + 計算 10 + 写し 3
    cs, nx, nu, nw = 24, 9, 10, 3
    x0, W = px[0] + 20, 9 * 24
    fill = lambda k: F_N if k < nw else F_S if k >= nu - nw else 'white'
    for j in range(nu + 2 * nw):
        k = (j - nw) % nu
        copied = j < nw or j >= nu + nw
        for i in range(nx):
            rect(ax, x0 + i * cs, y0 + j * cs, cs, cs, fill(k), RULE, .8, zorder=1)
        if copied:
            rect(ax, x0, y0 + j * cs, W, cs, 'none', '#8d8a80', 0, zorder=2, hatch='///')
    for j in (nw, nu + nw):
        line(ax, [(x0 - 10, y0 + j * cs), (x0 + W + 10, y0 + j * cs)], INK, 2.2, z=8)
    xa = x0 + W
    mid = lambda j: y0 + (j + .5) * cs
    # 南の 3 行 → 北の写し(近い線)、北の 3 行 → 南の写し(遠い線)
    for dx, js, jd in ((26, nu + nw - 2, 1), (52, nw + 1, nu + nw + 1)):
        line(ax, [(xa + 4, mid(js)), (xa + dx, mid(js)), (xa + dx, mid(jd))], MUTED, 1.2, z=9)
        arrow(ax, [(xa + dx, mid(jd)), (xa + 3, mid(jd))], MUTED, 1.2, size=10, z=9)
    text(ax, xa + 66, mid(1), t['copy_n'], 9.4, va='center')
    text(ax, xa + 66, mid(nu + nw + 1), t['copy_s'], 9.4, va='center')
    text(ax, xa + 66, mid(nw + nu / 2 - .5), t['comp'], 9.4, va='center')
    text(ax, x0 + W / 2, y0 + H + 10, t['ny'], 9.2, MUTED, ha='center', va='top')
    # (b) 南の辺を横切る流れ。計算する行だけを描く
    x0, W = px[1] + 30, 280
    rect(ax, x0, y0 + 40, W, H - 80, 'white', 'none', 0, zorder=1)
    yt, yb = y0 + 40, y0 + H - 40
    for i in range(1, 7):
        line(ax, [(x0 + i * 40, yt), (x0 + i * 40, yb)], RULE, .7, z=2)
    for j in range(1, 8):
        line(ax, [(x0, yt + j * 38), (x0 + W, yt + j * 38)], RULE, .7, z=2)
    xm = x0 + 130
    a = np.linspace(0, np.pi, 60)
    poly(ax, [(xm - 74 * np.cos(v), yb - 78 * np.sin(v)) for v in a], WATER, z=3)      # 南の辺に接する半分
    poly(ax, [(xm - 74 * np.cos(v), yt + 78 * np.sin(v)) for v in a], WATER, z=3)      # 続き(北の辺)
    line(ax, [(xm - 74 * np.cos(v), yb - 78 * np.sin(v)) for v in a], BLUE, 1.3, z=4)
    line(ax, [(xm - 74 * np.cos(v), yt + 78 * np.sin(v)) for v in a], BLUE, 1.3, z=4)
    arrow(ax, [(xm, yb - 46), (xm, yb + 34)], BLUE, 2.2, size=13, z=11)
    arrow(ax, [(xm, yt - 34), (xm, yt + 46)], BLUE, 2.2, size=13, z=11)
    for y in (yt, yb):
        line(ax, [(x0 - 10, y), (x0 + W + 10, y)], INK, 2.2, z=8)
    for x in (x0, x0 + W):
        line(ax, [(x, yt), (x, yb)], MUTED, 1.2, z=7)
    text(ax, x0 + W + 22, yb + 8, t['out'], 9.4, va='center')
    text(ax, x0 + W + 22, yt - 8, t['in'], 9.4, va='center')
    # (c) 同じ帯が続く海岸
    x0, W, hb = px[2] + 30, 300, 112
    ys = y0 + 24
    shore = lambda y: x0 + 170 + 16 * np.sin(2 * np.pi * (y - ys) / hb) + 7 * np.sin(4 * np.pi * (y - ys) / hb + .8)
    for b in range(3):
        ya, yz = ys + b * hb, ys + (b + 1) * hb
        yy = np.linspace(ya, yz, 60)
        on = b == 1
        poly(ax, [(x0, ya)] + [(shore(y), y) for y in yy] + [(x0, yz)], SEA if on else SEA2, z=1)
        poly(ax, [(x0 + W, ya)] + [(shore(y), y) for y in yy] + [(x0 + W, yz)], LAND if on else LAND2, z=1)
        line(ax, [(shore(y), y) for y in yy], BED if on else '#cdbf9f', 1.4 if on else 1.0, z=4)
        rect(ax, x0 + 92, ya + hb * .62, 106, 8, INK if on else '#b9b3a8', 'none', 0, zorder=5)
    for b in (1, 2):
        line(ax, [(x0 - 10, ys + b * hb), (x0 + W + 10, ys + b * hb)], INK, 2.2, z=8)
    for y in (ys - 14, ys + 3 * hb + 14):
        text(ax, x0 + W / 2, y, '⋮', 12, MUTED, ha='center', va='center')
    text(ax, x0 + 14, ys + hb + 10, t['sea'], 9.4, va='top')
    text(ax, x0 + W - 14, ys + hb + 10, t['land'], 9.4, ha='right', va='top')
    text(ax, x0 + 86, ys + hb * 1.62 + 4, t['groyne'], 9.2, ha='right', va='center')
    text(ax, x0 + W + 22, ys + 1.5 * hb, t['band'], 9.4, va='center', weight='bold')
    text(ax, x0 + W + 22, ys + .5 * hb, t['rep'], 9.4, MUTED, va='center')
    text(ax, x0 + W + 22, ys + 2.5 * hb, t['rep'], 9.4, MUTED, va='center')
    y = y0 + H + 46
    ye = []
    for c, x in zip('abc', px):
        v = mparagraph(ax, x, y, t['l' + c], 500, 9.6)
        ye.append(mparagraph(ax, x, v + 8, t['n' + c], 500, 9.6, MUTED))
    fit_height(fig, ax, footer(ax, max(ye) + 18, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 5 セルに与える 3 つの条件
T4 = {'ja': {
 'a': '(a) B 内部ソース', 'b': '(b) C 水位規定', 'c': '(c) D 区間流入',
 'q2': '$Q/2$', 'eta': '$\\eta$', 'grad': '水位差から計算', 'empty': 'η = −999: 常に空(排水口)',
 'Q': '$Q(t)$', 'frame': '格子の枠', 'wt': '配分は inflow_dist(均等・水深・通水能)',
 'keys': ['置ける所', '与える量', '流れの向き', '運ぶ物質'],
 'rows': [['有効で海でないセル(どこでも)', '有効で海でないセル(どこでも)', '格子の枠のセル(i が 1 か nx、または j が 1 か ny)だけ'],
          ['総流量 $Q(t)$ をセル数で等分。正は湧き出し、負は吸い込み(水深 0 で打ち止め)',
           '水位 $\\eta(t)$。水深を毎ステップ $\\max(\\eta - z, 0)$ にする',
           '総流量 $Q(t)$ ≥ 0 を、枠の外側の面に配分する'],
          ['持たない(運動量なし)。流れは周りとの水位差から生じる',
           '周りとの水位差から運動方程式で決まる(出入りとも)',
           '枠の外側の面から内向き(運動量を持つ)'],
          ['湧き出しは清水。吸い込みは物質も汲み出す',
           '系外の水。入る水は境界の濃度(既定は清水)',
           '与えた濃度・流砂量(既定は清水)']],
 'foot': '模式図。(a)(b) は縦断、(c) は平面です。セルの数・水面の形・矢印の長さは説明用です。'},
 'en': {
 'a': '(a) B internal source', 'b': '(b) C prescribed water level', 'c': '(c) D segment inflow',
 'q2': '$Q/2$', 'eta': '$\\eta$', 'grad': 'computed from the level difference',
 'empty': 'η = −999: always empty (outlet)',
 'Q': '$Q(t)$', 'frame': 'grid frame', 'wt': 'split by inflow_dist (uniform, depth, conveyance)',
 'keys': ['where', 'prescribes', 'direction', 'materials'],
 'rows': [['any valid non-sea cell', 'any valid non-sea cell', 'cells on the grid frame only (i = 1 or nx, or j = 1 or ny)'],
          ['total discharge $Q(t)$ split equally among the cells; positive injects, negative extracts (stops at zero '
           'depth)',
           'water level $\\eta(t)$; the depth is set to $\\max(\\eta - z, 0)$ every step',
           'total discharge $Q(t)$ ≥ 0 split over the outer faces of the frame'],
          ['none (no momentum); the flow arises from the level difference with the neighbours',
           'from the level difference by the momentum equation (in and out)',
           'inward through the outer faces of the frame (with momentum)'],
          ['injection is clean water; extraction removes materials too',
           'water outside the system; entering water has the boundary concentration (clean by default)',
           'the given concentration or sediment discharge (clean water by default)']],
 'foot': 'Schematic. (a) and (b) are longitudinal sections and (c) is a plan view. The number of cells, the water '
         'surfaces and the arrow lengths are for explanation.'}}


def build_cells(lang):
    t = T4[lang]
    fig, ax = canvas(900)
    px = [48, 636, 1224]
    for k, x, c in zip('abc', px, (C_SRC, C_STG, C_INF)):
        text(ax, x, 30, t[k], 11.6, c, weight='bold')
    # (a) 内部ソース: 6 セルの縦断、2 つのセルに Q/2 ずつ
    x0, cw, yb, yw = px[0] + 20, 80, 300, 232
    xc = x0 + 2.5 * cw
    for k in (2, 3):
        rect(ax, x0 + k * cw, 92, cw, yb - 92, F_SRC, 'none', 0, zorder=0)
    surf = lambda x: yw - 12 * np.exp(-((x - (xc + cw / 2)) / 75) ** 2)
    xx = np.linspace(x0, x0 + 6 * cw, 160)
    poly(ax, list(zip(xx, surf(xx))) + [(x0 + 6 * cw, yb), (x0, yb)], WATER, z=2)
    line(ax, list(zip(xx, surf(xx))), BLUE, 1.5, z=5)
    rect(ax, x0, yb, 6 * cw, 10, SOIL, zorder=2)
    line(ax, [(x0, yb), (x0 + 6 * cw, yb)], BED, 1.3, z=5)
    for k in range(7):
        line(ax, [(x0 + k * cw, 92), (x0 + k * cw, yb)], RULE, .8, z=3)
    for k in (2, 3):
        x = x0 + (k + .5) * cw
        arrow(ax, [(x, 112), (x, yw - 22)], C_SRC, 1.9, size=12, z=11)
        text(ax, x + 8, 104, t['q2'], 10, C_SRC, va='top')
    for s in (-1, 1):
        xm = xc + cw / 2 + s * 110
        arrow(ax, [(xm, yw + 10), (xm + s * 70, yw + 10)], BLUE, 1.3, size=10, z=11)
    # (b) 水位規定: 上は水位を保つセル、下は η = −999 の排水口
    x0, cw = px[1] + 20, 96
    for row, (ytop, ybb) in enumerate(((84, 184), (222, 322))):
        rect(ax, x0 + 4 * cw, ytop, cw, ybb - ytop, F_STG, 'none', 0, zorder=0)
        text(ax, x0 + 4.5 * cw, ytop + 4, 'C', 9.6, C_STG, ha='center', va='top', weight='bold')
        rect(ax, x0, ybb, 5 * cw, 9, SOIL, zorder=2)
        line(ax, [(x0, ybb), (x0 + 5 * cw, ybb)], BED, 1.3, z=5)
        for k in range(1, 5):
            line(ax, [(x0 + k * cw, ytop + 18), (x0 + k * cw, ybb)], RULE, .8, z=3)
        if row == 0:
            ye = ytop + 52
            xx = np.linspace(x0, x0 + 4 * cw, 80)
            ys = ye - 10 + 10 * (xx - x0) / (4 * cw)
            pts = list(zip(xx, ys)) + [(x0 + 5 * cw, ye), (x0 + 5 * cw, ybb), (x0, ybb)]
            poly(ax, pts, WATER, z=2)
            line(ax, list(zip(xx, ys)) + [(x0 + 5 * cw, ye)], BLUE, 1.5, z=5)
            line(ax, [(x0 + 3.6 * cw, ye), (x0 + 5 * cw + 30, ye)], C_STG, 1.4, ls=(0, (5, 3)), z=6)
            text(ax, x0 + 5 * cw + 36, ye, t['eta'], 11, C_STG, va='center')
            xm = x0 + 4 * cw
            arrow(ax, [(xm - 40, ybb - 22), (xm + 40, ybb - 22)], INK, 1.6, size=11, z=11)
            arrow(ax, [(xm + 40, ybb - 22), (xm - 40, ybb - 22)], INK, 1.6, size=11, z=11)
            text(ax, xm - 50, ybb - 22, t['grad'], 9.2, INK, ha='right', va='center')
        else:
            xx = np.linspace(x0, x0 + 4 * cw, 80)
            ys = ytop + 40 + 34 * ((xx - x0) / (4 * cw)) ** 2
            poly(ax, list(zip(xx, ys)) + [(x0 + 4 * cw, ybb), (x0, ybb)], WATER, z=2)
            line(ax, list(zip(xx, ys)), BLUE, 1.5, z=5)
            xm = x0 + 4 * cw
            arrow(ax, [(xm - 40, ybb - 12), (xm + 36, ybb - 12)], INK, 1.6, size=11, z=11)
            arrow(ax, [(xm + cw / 2, ybb - 40), (xm + cw / 2, ybb + 26)], C_STG, 1.8, size=12, z=11)
            text(ax, x0 + 6, ytop + 2, t['empty'], 9.4, C_STG)
    # (c) 区間流入: 平面。枠(西辺)の 3 セルへ外側の面から流入
    fx, gy, cw = px[2] + 150, 106, 44
    rect(ax, px[2] + 20, gy - 10, fx - px[2] - 20, 5 * cw + 20, OUTSIDE, zorder=0)
    for j in range(5):
        for i in range(6):
            fill, edge = ('white', RULE)
            rect(ax, fx + i * cw, gy + j * cw, cw, cw, fill, edge, .8, zorder=1)
    weights = (0.55, 1.0, 0.75)
    for k, w in enumerate(weights):
        j = k + 1
        cell_set(ax, fx, gy + j * cw, cw, 'D', C_INF, F_INF, size=9.4)
        y = gy + (j + .5) * cw
        arrow(ax, [(fx - 12 - 100 * w, y), (fx + 8, y)], C_INF, 1.4 + 1.6 * w, size=11, z=11)
    line(ax, [(fx, gy), (fx, gy + cw)], INK, 3.0, z=8)
    line(ax, [(fx, gy + 4 * cw), (fx, gy + 5 * cw)], INK, 3.0, z=8)
    line(ax, [(fx, gy + cw), (fx, gy + 4 * cw)], C_INF, 3.0, z=8)
    text(ax, fx, gy - 14, t['frame'], 9.0, MUTED, ha='center', va='bottom')
    text(ax, px[2] + 28, gy + 4, t['Q'], 11, C_INF, va='top')
    text(ax, px[2] + 20, gy + 5 * cw + 18, t['wt'], 9.2, INK, va='top')
    # 4 つの項目を 3 列にそろえて置く
    y = 392
    line(ax, [(48, y - 14), (1752, y - 14)], RULE, .9)
    for k, key in enumerate(t['keys']):
        yb_ = y
        for c, x in enumerate(px):
            text(ax, x, y, key, 9.2, MUTED, weight='bold')
            yb_ = max(yb_, mparagraph(ax, x + 116, y, t['rows'][k][c], 440, 9.4))
        y = yb_ + 12
    fit_height(fig, ax, footer(ax, y + 6, t['foot']))
    return fig


def draw(lang):
    out = []
    with drawing_style():
        out.append(export(build_families(lang), 'boundary_families', lang))
        out.append(export(build_where(lang), 'boundary_where', lang))
        out.append(export(build_types(lang), 'boundary_types', lang))
        out.append(export(build_periodic(lang), 'boundary_periodic', lang))
        out.append(export(build_cells(lang), 'boundary_cells', lang))
    return out[-1]
