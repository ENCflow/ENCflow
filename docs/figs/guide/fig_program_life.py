"""program_life: start, time loop and end of one process module, the arrays it lives with, and the files.  From src/m_main.f90."""
from _overview import *

T = {'ja': {
    'title': '過程の一生: 準備し、くり返し計算し、片づける',
    'sub': '例は積雪の過程 m_snow。使わない計算では、準備で何もせずに戻り、その後は呼ばれてもすぐ戻る。',
    'phase': ['準備', 'くり返し(時間刻みの数だけ)', '片づけ'],
    'lane': ['呼ばれる\n手続き', 'メモリに\n置く範囲', '読み書きする\nファイル'],
    'init': [('設定と地形を読む', 'm_sysparam_init\nm_geoinfo_init'), ('帯の分け方を決める', 'par_decomp_init'), ('過程を準備する', 'm_state_init\nm_snow_init …'), ('帯に縮める', 'm_geoinfo_\nband_shrink')],
    'loop': [('過程を順に計算', 'run_step が呼ぶ\nm_snow_calc …'), ('最大値と総量', 'm_state_\ncalcstat'), ('書き出す', '決めた間隔ごと')],
    'end': ('過程を片づける', 'm_snow_\ndispose …'),
    'bars': ['マスク', '粗さなどの係数', '共有する状態', '過程の配列'],
    'b': {'all': '全部のランクが、全体を持つ', 'root': 'ランク 0 だけ', 'band': '自分の帯とハロだけ', 'opt': '使うときだけ取る'},
    'key': ['全体', '帯とハロ'],
    'rd': ['設定ファイルと\n地形、粗さ', '保存した状態\n(再開するとき)'], 'wr': ['地図、時系列、台帳', '状態の保存\n(設定したとき)'],
    'io': ['読む', '書く']},
  'en': {
    'title': 'The life of a process: start, repeated calculation, end',
    'sub': 'Example: the snow process m_snow. When it is not used, the start returns at once, and so does every later call.',
    'phase': ['start', 'time loop (once per time step)', 'end'],
    'lane': ['procedures\ncalled', 'extent held\nin memory', 'files read\nand written'],
    'init': [('read the input', 'm_sysparam_init\nm_geoinfo_init'), ('choose the bands', 'par_decomp_init'), ('start the processes', 'm_state_init\nm_snow_init …'), ('shrink to bands', 'm_geoinfo_\nband_shrink')],
    'loop': [('processes in order', 'by run_step:\nm_snow_calc …'), ('maxima, totals', 'm_state_\ncalcstat'), ('output', 'at chosen\nintervals')],
    'end': ('end the processes', 'm_snow_\ndispose …'),
    'bars': ['masks', 'roughness etc.', 'shared state', 'process arrays'],
    'b': {'all': 'whole domain on every rank', 'root': 'rank 0 only', 'band': 'own band and halo only', 'opt': 'allocated only if used'},
    'key': ['whole domain', 'band and halo'],
    'rd': ['settings,\nterrain, roughness', 'saved state\n(when restarting)'], 'wr': ['maps, time series, ledgers', 'saved state\n(if requested)'],
    'io': ['read', 'write']}}


def build(lang):
    t = T[lang]
    dy = -96 if PAPER else 0
    fig, ax = canvas(892 + dy, W)
    title(ax, t['title'], t['sub'])
    y0 = 136 + dy
    xs = [176, 798, 1290, 1458]                                   # borders of the three phases
    for k, s in enumerate(t['phase']):
        c = BLUE if k == 1 else MUTED
        box(ax, xs[k] + 4, y0, xs[k + 1] - xs[k] - 8, 40, TINT[BLUE] if k == 1 else PANEL, c if k == 1 else GRID, r=7, z=4)
        text(ax, (xs[k] + xs[k + 1]) / 2, y0 + 20, s, 10.2, ha='center', va='center', weight='bold')
    yl = [y0 + 62, y0 + 262, y0 + 560, y0 + 716]                  # borders of the three lanes
    for k, s in enumerate(t['lane']):
        text(ax, 36, (yl[k] + yl[k + 1]) / 2 - 6, s, 10.2, va='center', weight='bold')
        if k:
            line(ax, [(36, yl[k] - 10), (xs[3], yl[k] - 10)], RULE, 1.2)
    for x in xs[1:3]:
        line(ax, [(x, y0 + 46), (x, yl[3] - 4)], GRID, 1.2, ls=(0, (3, 3)))

    # procedures
    y, h = yl[0] + 30, 116
    w = 140
    gx = (xs[1] - xs[0] - 8 - 4 * w) / 3
    px = []
    for k, (a, b) in enumerate(t['init']):
        x = xs[0] + 4 + k * (w + gx)
        px.append(x)
        hot = k == 2
        box(ax, x, y, w, h, TINT[BLUE] if hot else WHITE, BLUE if hot else GRID, lw=1.3, z=4)
        fit(ax, x + w / 2, y + 26, a, w - 12, 9.4, weight='bold')
        text(ax, x + w / 2, y + 50, b, 8.0, color=MUTED, ha='center')
        if k:
            arrow(ax, [(x - gx + 1, y + h / 2), (x - 1, y + h / 2)], INK, 1.5, size=9)
    wl = 134
    gl = (xs[2] - xs[1] - 40 - 3 * wl) / 2
    for k, (a, b) in enumerate(t['loop']):
        x = xs[1] + 20 + k * (wl + gl)
        hot = k == 0
        box(ax, x, y, wl, h, TINT[BLUE] if hot else WHITE, BLUE if hot else GRID, lw=1.3, z=4)
        fit(ax, x + wl / 2, y + 26, a, wl - 10, 9.4, weight='bold')
        text(ax, x + wl / 2, y + 50, b, 8.0, color=MUTED, ha='center')
        if k:
            arrow(ax, [(x - gl + 1, y + h / 2), (x - 1, y + h / 2)], INK, 1.5, size=9)
    xa, xb = xs[1] + 20 + wl / 2, xs[2] - 20 - wl / 2
    arrow(ax, [(xb, y + h + 3), (xb, y + h + 26), (xa, y + h + 26), (xa, y + h + 4)], BLUE, 2.0, size=13)
    xe = xs[2] + 14
    we = xs[3] - xe - 4
    box(ax, xe, y, we, h, TINT[BLUE], BLUE, lw=1.3, z=4)
    fit(ax, xe + we / 2, y + 26, t['end'][0], we - 12, 9.4, weight='bold')
    text(ax, xe + we / 2, y + 50, t['end'][1], 8.0, color=MUTED, ha='center')
    arrow(ax, [(px[3] + w + 3, y + h / 2), (xs[1] + 18, y + h / 2)], INK, 1.5, size=10)
    arrow(ax, [(xs[2] - 18, y + h / 2), (xe - 2, y + h / 2)], INK, 1.5, size=10)

    # life of the arrays: tall bar = whole domain, low bar = own band and halo
    yb = yl[1] + 8
    row, tall, low = 68, 40, 16
    xl = 350
    dec, beg, shr = px[1] + w / 2, px[2] + w / 2, px[3] + w / 2
    endx = xe + we / 2

    def bar(r, x0, x1, kind, s, color=BLUE, off=44):
        yc = yb + r * row + 26
        hh = tall if kind == 'all' else low
        rect(ax, x0, yc - hh / 2, x1 - x0, hh, TINT[color] if kind == 'all' else color, color, lw=1.2, z=5)
        if s:
            if kind == 'all' and width(ax, s, 8.4) < x1 - x0 - 16:
                text(ax, x0 + 10, yc, s, 8.4, va='center')
            else:
                text(ax, x0 + (4 if kind == 'all' else off), yc + hh / 2 + 14, s, 8.4, color=MUTED, va='center')
    for k, (hh, s) in enumerate(((tall, t['key'][0]), (low, t['key'][1]))):
        yc = (yl[1] + yl[2]) / 2 + 56 + k * 44
        rect(ax, 38, yc - hh * 0.4, 24, hh * 0.8, TINT[BLUE] if k == 0 else BLUE, BLUE, lw=1.1, z=5)
        text(ax, 72, yc, s, 8.0, color=MUTED, va='center')
    for r, s in enumerate(t['bars']):
        text(ax, xs[0] + 24, yb + r * row + 26, s, 9.4, va='center')
    bar(0, xl, shr, 'all', t['b']['all'])
    bar(0, shr, endx, 'band', t['b']['band'])
    bar(1, xl, dec, 'all', t['b']['root'])
    bar(1, dec, endx, 'band', t['b']['band'], off=72)
    bar(2, beg, endx, 'band', t['b']['band'])
    bar(3, beg, endx, 'band', t['b']['opt'], color=VIOLET)
    # files
    yf = yl[2] + 8
    def file(x, s, up, lab):
        text(ax, x, yf + 62, s, 9.0, ha='center')
        if up:
            arrow(ax, [(x, yf + 52), (x, yf + 8)], ORANGE, 1.9, size=12)
        else:
            arrow(ax, [(x, yf + 8), (x, yf + 52)], ORANGE, 1.9, size=12)
        text(ax, x + 14, yf + 30, lab, 8.6, color=MUTED, va='center')
    file(px[0] + w / 2, t['rd'][0], True, t['io'][0])
    file(px[2] + w / 2, t['rd'][1], True, t['io'][0])
    file((xs[1] + xs[2]) / 2, t['wr'][0], False, t['io'][1])
    file(endx, t['wr'][1], False, t['io'][1])
    return fig


def draw(lang):
    return render(build, 'program_life', lang)
