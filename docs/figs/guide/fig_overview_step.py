"""overview_step: order of the processes in one time step x shared fields (read / write).  Entries checked against src/ (rw.py)."""
from _overview import *

# columns: ground, rain, cover, waves, depth, velocity, subsurface, sediment, solutes+salt, floating
ROWS = [('bed', 'W...R.....'), ('rain', 'RWR.......'), ('snow', 'RWW.W.....'), ('glac', 'W.W.W.....'), ('bound', 'W...W.....'),
        ('wave', '...WRR....'), ('flow', 'RR.RWWWWWW'), ('zone', 'RR..W.WWW.'), ('gw', 'R.R.W.W.W.'), ('salt', 'R...WRW.W.'),
        ('wq', '.R..RRRRW.'), ('evap', 'R...W.W...'), ('geo', 'WR.RWRWW..'), ('float', 'R...RR.R.W'), ('lava', 'W.W.W.W...'),
        ('out', 'RRRRRRRRRR')]
T = {'ja': {
    'title': '1 つの時間刻みの中で、過程を決まった順に計算する',
    'sub': '上の過程が書いた値を、下の過程が読む。土砂を動かした結果の新しい地盤高は、次の時間刻みの流れが読む。使わない過程は飛ばす。',
    'cols': ['地盤高\n土の厚さ', '雨', '雪・氷\n溶岩', '波', '水深', '流速\n流量', '地中の\n水', '土砂', '物質\n塩分', '流木\n瓦礫など'],
    'groups': [(0, 0, '地面'), (1, 3, '雨・雪・波'), (4, 6, '水'), (7, 9, '水が運ぶもの')],
    'rows': {
        'bed': ('地盤の変位', '地震などによる地面の上下'), 'rain': ('降雨・遮断', '葉や枝にたまる分を引く'),
        'snow': ('積雪・融雪', '雨と雪に分け、とけた水を足す'), 'glac': ('氷河', '氷の流れ、融解、氷による侵食'),
        'bound': ('境界条件・潮位', '海の水位、流入、ダムの準備'), 'wave': ('波浪', '波の高さと、波が流れを押す力'),
        'flow': ('地表の流れ', '浅水方程式。土砂なども運ぶ'), 'zone': ('斜面の区画・水田', '流域の一部を貯留モデルに'),
        'gw': ('地下水', 'しみ込み、地中の流れ、湧出'), 'salt': ('塩水', '淡水の下に入り込む塩水の層'),
        'wq': ('水質', '発生、沈降、地中との出入り'), 'evap': ('蒸発散', '地表と地中の水を減らす'),
        'geo': ('土砂・地形の変化', '侵食、堆積、斜面の崩壊、土石流'), 'float': ('流木・瓦礫・漂流物', '流れ出し、止まり、壊れる'),
        'lava': ('溶岩流', '流れて冷え、固まって地面になる'), 'out': ('統計・台帳・出力', '収支の記録、分布図、時系列')},
    'write': '書きかえる', 'read': '読むだけ', 'loop': '次の時間刻みへ', 'core': '必ず計算する(ほかは設定したときだけ)',
    'colh': '共有する量', 'rowh': '計算する順'},
  'en': {
    'title': 'Within one time step, the processes are computed in a fixed order',
    'sub': 'A process reads what the processes above it wrote. The ground changed by sediment is read by the flow of the next step. Unused processes are skipped.',
    'cols': ['ground,\nsoil', 'rain', 'snow,\nice, lava', 'waves', 'water\ndepth', 'velocity', 'soil\nwater', 'sedi-\nment',
             'solutes,\nsalt', 'wood,\ndebris'],
    'groups': [(0, 0, 'ground'), (1, 3, 'rain, snow, waves'), (4, 6, 'water'), (7, 9, 'carried by water')],
    'rows': {
        'bed': ('Ground displacement', 'uplift, subsidence'), 'rain': ('Rainfall, interception', 'minus water held by leaves'),
        'snow': ('Snow', 'rain or snow; melt runs off'), 'glac': ('Glaciers', 'ice flow, melt, erosion'),
        'bound': ('Boundaries, tide', 'sea level, inflow, dams'), 'wave': ('Wind waves', 'height, force on the flow'),
        'flow': ('Surface flow', 'shallow water + transport'), 'zone': ('Hillslope units, paddies', 'storage models for parts'),
        'gw': ('Groundwater', 'infiltration, seepage'), 'salt': ('Salt water', 'layer below fresh water'),
        'wq': ('Water quality', 'sources, settling'), 'evap': ('Evapotranspiration', 'surface and soil water'),
        'geo': ('Sediment, landform', 'erosion, slides, debris flow'), 'float': ('Driftwood, debris', 'afloat, caught, destroyed'),
        'lava': ('Lava', 'flows, cools, solidifies'), 'out': ('Statistics, ledgers, output', 'budgets, maps, series')},
    'write': 'updates', 'read': 'reads only', 'loop': 'next time step', 'core': 'always computed (the others only when switched on)',
    'colh': 'shared fields', 'rowh': 'order'}}


def build(lang):
    t = T[lang]
    top = 0 if PAPER else 112
    h0, rh = 250 - (112 - top), 52
    H = h0 + rh * len(ROWS) + 88
    fig, ax = canvas(H, W)
    title(ax, t['title'], t['sub'])
    xn, xname, xc0, dc, xd = 104, 132, 446, 73, 1152
    yb = h0 + rh * len(ROWS)
    # column groups and headers
    for a, b, s in t['groups']:
        xa, xb = xc0 + a * dc - 30, xc0 + b * dc + 30
        line(ax, [(xa, h0 - 84), (xb, h0 - 84)], MUTED, 1.2, z=4)
        text(ax, (xa + xb) / 2, h0 - 92, s, 8.6, color=MUTED, ha='center', va='bottom')
    for k, s in enumerate(t['cols']):
        x = xc0 + k * dc
        text(ax, x, h0 - 44, s, 7.6 if lang == 'en' else 8.6, ha='center', va='center')
        line(ax, [(x, h0 - 2), (x, yb - 8)], GRID, 1.0, z=3)
    # rows
    for i, (key_, marks) in enumerate(ROWS):
        y = h0 + rh * (i + 0.5)
        name, what = t['rows'][key_]
        core = key_ == 'flow'
        if core:
            box(ax, 72, y - rh / 2 + 3, 1392, rh - 6, TINT[BLUE], 'none', r=8, z=1)
        elif i % 2 == 0:
            box(ax, 72, y - rh / 2 + 3, 1392, rh - 6, PANEL, 'none', r=8, z=1)
        text(ax, xn, y, str(i + 1), 9, color=BLUE if core else MUTED, ha='center', va='center', weight='bold')
        text(ax, xname, y, name, 10, va='center', weight='bold' if core else 'normal')
        text(ax, xd, y, what, 8.6, color=MUTED, va='center')
        for k, m in enumerate(marks):
            x = xc0 + k * dc
            if m == 'W':
                ax.add_patch(Circle((x, y), 11.5, facecolor=BLUE, edgecolor=WHITE, linewidth=1.5, zorder=8))
            elif m == 'R':
                ax.add_patch(Circle((x, y), 8, facecolor=WHITE, edgecolor=MUTED, linewidth=1.5, zorder=8))
    # loop
    y1, y2 = h0 + rh * 0.5, yb - rh * 0.5
    arrow(ax, [(68, y2), (40, y2), (40, y1), (68, y1)], MUTED, 1.5, size=11)
    ax.text(28, (y1 + y2) / 2, t['loop'], fontsize=9, color=MUTED, rotation=90, ha='center', va='center', zorder=20)
    # legend
    yl = yb + 40
    ax.add_patch(Circle((xc0 - 320 + 11, yl), 11.5, facecolor=BLUE, edgecolor=WHITE, linewidth=1.5, zorder=8))
    text(ax, xc0 - 320 + 32, yl, t['write'], 9.5, va='center')
    ax.add_patch(Circle((xc0 - 140 + 8, yl), 8, facecolor=WHITE, edgecolor=MUTED, linewidth=1.5, zorder=8))
    text(ax, xc0 - 140 + 28, yl, t['read'], 9.5, va='center')
    box(ax, xc0 + 30, yl - 14, 44, 28, TINT[BLUE], 'none', r=6, z=1)
    text(ax, xc0 + 88, yl, t['core'], 9.5, va='center')
    return fig


def draw(lang):
    return render(build, 'overview_step', lang)
