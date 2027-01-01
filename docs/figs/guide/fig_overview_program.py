"""overview_program: layers of the Fortran program.  Module names from src/Makefile; order numbers = rows of overview_step."""
from _overview import *

T = {'ja': {
    'title': 'プログラムの構造: 過程のモジュールは、共有する状態を通してつながる',
    'sub': '箱の中の名前は Fortran のモジュール(頭の m_ を省略)。右上の番号は、1 つの時間刻みの中で計算する順。',
    'l': ['動かす', '過程', '状態', '土台'],
    'drv': [('コマンド', 'encflow param.txt'), ('Python・ほかのモデル', 'BMI で 1 刻みずつ')],
    'main': '進行役  main', 'life': ['準備', '1 刻み進める', '後始末'], 'loop': '決まった順に 1 つずつ呼ぶ', 'nest': 'ネスティングでは、この一式を格子の数だけ持つ',
    'groups': [('水', BLUE, [('precip', '降雨', 2), ('intercept', '遮断', 2), ('snow', '積雪・融雪', 3), ('glacier', '氷河', 4), ('boundary', '境界・構造物', 5),
                            ('tide', '潮位', 5), ('wavefield', '波浪', 6), ('swflow', '地表の流れ', 7), ('vzflow', '斜面の区画', 8), ('sfm', '貯留関数法', 8),
                            ('paddy', '水田', 8), ('gwflow', '地下水', 9), ('evap', '蒸発散', 12), ('meteo', '気温など', '')]),
               ('地面', ORANGE, [('bedmotion', '地盤の変位', 1), ('geomorph', '土砂・地形', 13), ('lavaflow', '溶岩流', 15)]),
               ('物質', TEAL, [('saltwater', '塩水', 10), ('wq', '水質', 11)]),
               ('流れる物', MAGENTA, [('vegloss', '植生の流出', 14), ('driftwood', '流木', 14), ('bldgdebris', '家屋・瓦礫', 14), ('drifters', '漂流物', 14)])],
    'state': ('変わる量  t_state', '地盤高 z   水深 h   流速 u, v   地中の水 hg   土砂 hs   物質 cq   塩分 hss   積雪 swe   氷 hi …',
              'セルとエッジの配列。1 つの量は 1 か所だけに置く'),
    'static': ('変わらない情報', '設定  t_sysparam', 'はじめの地形・粗さ  t_geoinfo'),
    'rw': '読む・書く',
    'base': [('設定を読む', 'list_*, nmlfile', '書き間違いを見つけて止める'), ('並列化', 'parallel', '逐次版と MPI 版は同じ窓口'),
             ('入力と出力', 'fileio, geotiff, output, record', '地図・時系列・台帳'), ('保存と再開', 'restart', '途中から同じ結果で続ける')]},
  'en': {
    'title': 'Program structure: the process modules are coupled through the shared state',
    'sub': 'Names in the boxes are Fortran modules (prefix m_ omitted). The number is the position in the order of one time step.',
    'l': ['drive', 'process', 'state', 'base'],
    'drv': [('command line', 'encflow param.txt'), ('Python, other models', 'step by step via BMI')],
    'main': 'driver  main', 'life': ['initialize', 'update (one step)', 'finalize'], 'loop': 'calls one after another in a fixed order', 'nest': 'nested grids: one full set of these per grid',
    'groups': [('water', BLUE, [('precip', 'rainfall', 2), ('intercept', 'interception', 2), ('snow', 'snow', 3), ('glacier', 'glaciers', 4), ('boundary', 'structures', 5),
                            ('tide', 'tide', 5), ('wavefield', 'wind waves', 6), ('swflow', 'surface flow', 7), ('vzflow', 'hillslope units', 8), ('sfm', 'storage function', 8),
                            ('paddy', 'rice paddies', 8), ('gwflow', 'groundwater', 9), ('evap', 'evaporation', 12), ('meteo', 'air temperature', '')]),
               ('ground', ORANGE, [('bedmotion', 'displacement', 1), ('geomorph', 'sediment', 13), ('lavaflow', 'lava', 15)]),
               ('solutes', TEAL, [('saltwater', 'salt water', 10), ('wq', 'water quality', 11)]),
               ('floating', MAGENTA, [('vegloss', 'plant loss', 14), ('driftwood', 'driftwood', 14), ('bldgdebris', 'houses, debris', 14), ('drifters', 'drifting objects', 14)])],
    'state': ('what changes  t_state', 'ground z   depth h   velocity u, v   soil water hg   sediment hs   solutes cq   salt hss   snow swe   ice hi …',
              'arrays on cells and edges; each quantity is stored in one place only'),
    'static': ('what does not change', 'settings  t_sysparam', 'initial terrain, roughness  t_geoinfo'),
    'rw': 'read and write',
    'base': [('settings', 'list_*, nmlfile', 'typing errors stop the run'), ('parallelism', 'parallel', 'serial and MPI: one interface'),
             ('input, output', 'fileio, geotiff, output, record', 'maps, time series, ledgers'), ('save, restart', 'restart', 'continues with the same result')]}}


def build(lang):
    t = T[lang]
    dy = -96 if PAPER else 0
    fig, ax = canvas(1150 + dy, W)
    title(ax, t['title'], t['sub'])
    X0, X1 = 150, 1440
    ya, yb, yc, yd = 136 + dy, 352 + dy, 764 + dy, 980 + dy
    hp, hs = 350, 142
    for y, h, s in ((ya, 142, t['l'][0]), (yb, hp, t['l'][1]), (yc, hs, t['l'][2]), (yd, 130, t['l'][3])):
        text(ax, 36, y + h / 2, s, 11, va="center", weight="bold")
        line(ax, [(136, y + 4), (136, y + h - 4)], GRID, 2.0)
    # drivers
    for k, (a, b) in enumerate(t['drv']):
        y = ya + 76 * k
        box(ax, X0, y, 430, 66, WHITE, GRID)
        text(ax, X0 + 18, y + 33, a, 9.8, va='center')
        text(ax, X0 + 412, y + 33, b, 8.6, color=MUTED, ha='right', va='center')
        arrow(ax, [(X0 + 434, y + 33), (X0 + 484, ya + (52 if k == 0 else 92))], MUTED, 1.4, size=10)
    xm = X0 + 490
    box(ax, xm, ya, X1 - xm, 142, PANEL, INK, lw=1.3)
    text(ax, xm + 24, ya + 28, t['main'], 11.5, va='center', weight='bold')
    xs, cw = xm + 24, [180, 260, 180]
    for k, s in enumerate(t['life']):
        box(ax, xs, ya + 70, cw[k], 52, TINT[BLUE] if k == 1 else WHITE, BLUE if k == 1 else GRID, r=8, z=4)
        text(ax, xs + cw[k] / 2, ya + 96, s, 10, ha='center', va='center', weight='bold' if k == 1 else 'normal')
        if k < 2:
            arrow(ax, [(xs + cw[k] + 5, ya + 96), (xs + cw[k] + 55, ya + 96)], INK, 1.5, size=11)
        if k == 1:
            xmid = xs + cw[k] / 2
            arrow(ax, curve((xs + cw[k] - 60, ya + 68), [('C', (xs + cw[k] - 54, ya + 30), (xs + 54, ya + 30), (xs + 60, ya + 66))]), BLUE, 1.5, size=10)
        xs += cw[k] + 60
    # one full set per grid: shadows behind processes and state
    for d in (20, 10):
        box(ax, X0 + d, yb - d, X1 - X0, yc + hs - yb + 14, WHITE, GRID, lw=1.0, z=1)
    box(ax, X0, yb, X1 - X0, yc + hs - yb + 14, WHITE, GRID, z=2)
    arrow(ax, [(xmid, ya + 124), (xmid, yb - 24)], BLUE, 2.0, size=13)
    text(ax, xmid + 20, ya + 166, t['loop'], 9, color=MUTED, va='center')
    text(ax, X0 + 4, ya + 166 + 6, t['nest'], 8.8, color=MUTED, va='center')
    lab, gx, gy, n = 104, 10, 12, 7
    bw = (X1 - X0 - lab - 22 - (n - 1) * gx) / n
    bh = 66
    def cell(r, c):
        return X0 + lab + c * (bw + gx), yb + 22 + r * (bh + gy)
    def group(gi, r, c0):
        name, col, mods = t['groups'][gi]
        x, y = cell(r, c0)
        text(ax, x - 12, y + bh / 2, name, 9.8, color=col, weight='bold', ha='right', va='center')
        for i, (m, s, no) in enumerate(mods):
            rr, cc = divmod(c0 + i, n)
            xx, yy = cell(r + rr, cc)
            big = m == 'swflow'
            box(ax, xx, yy, bw, bh, TINT[col], col if big else 'none', lw=1.8, r=7, z=4)
            text(ax, xx + 12, yy + 10, m, 9, weight='bold')
            text(ax, xx + 12, yy + 36, s, 8.2, color=MUTED)
            text(ax, xx + bw - 9, yy + 8, str(no), 7.6, color=col, ha='right', weight='bold')
    group(0, 0, 0)
    group(1, 2, 0)
    group(2, 2, 4)
    group(3, 3, 0)
    # state
    for k in range(4):
        x = X0 + 150 + 220 * k
        ax.add_patch(FancyArrowPatch((x, yb + 22 + 4 * (bh + gy) - gy + 8), (x, yc - 3), arrowstyle='<|-|>', mutation_scale=11, color=BLUE, lw=1.7,
                                     shrinkA=0, shrinkB=0, zorder=10))
    text(ax, X0 + 150 + 660 + 22, (yb + 22 + 4 * (bh + gy) + yc) / 2 - 2, t['rw'], 9, color=MUTED, va='center')
    ws = 900
    box(ax, X0 + 14, yc, ws - 14, hs, TINT[BLUE], BLUE, lw=1.4, z=4)
    text(ax, X0 + 34, yc + 16, t['state'][0], 11.5, weight='bold')
    text(ax, X0 + 34, yc + 60, t['state'][1], 8.9 if lang == 'ja' else 8.2)
    text(ax, X0 + 34, yc + 100, t['state'][2], 8.6, color=MUTED)
    box(ax, X0 + ws + 14, yc, X1 - X0 - ws - 28, hs, PANEL, GRID, z=4)
    xs = X0 + ws + 34
    text(ax, xs, yc + 16, t['static'][0], 11.5, weight='bold')
    text(ax, xs, yc + 60, t['static'][1], 9)
    text(ax, xs, yc + 96, t['static'][2], 9)
    # base
    wb = (X1 - X0 - 3 * 14) / 4
    for k, (a, b, c) in enumerate(t['base']):
        x = X0 + k * (wb + 14)
        box(ax, x, yd, wb, 130, WHITE, GRID)
        text(ax, x + 18, yd + 18, a, 10.5, weight='bold')
        text(ax, x + 18, yd + 54, b, 8.6, color=BLUE)
        text(ax, x + 18, yd + 86, c, 8.8, color=MUTED)
    return fig


def draw(lang):
    return render(build, 'overview_program', lang)
