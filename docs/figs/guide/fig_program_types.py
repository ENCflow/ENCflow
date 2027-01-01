"""program_types: what one computation holds (t_encflow) and how nested grids repeat it.  Names from src/m_main.f90."""
from _overview import *

T = {'ja': {
    'title': 'データの入れ物: 計算 1 つ分を 1 つの型にまとめ、格子の数だけ並べる',
    'sub': '左の文字は、ソースの中での変数の名前。白抜きの点線は、使わないときには取らない配列。',
    'a': '(a) 格子 1 つ分の計算  t_encflow', 'b': '(b) ネスティング: 格子の数だけ並べる',
    'top': [('p', 't_sysparam', '設定', '時間刻み、選んだ方法、ファイルの名前'), ('g', 't_geoinfo', 'はじめに読んだ情報', '計算する範囲のマスク、粗さ、はじめの地盤高')],
    's': ('s', 't_state', '共有する状態', '過程の間で受け渡す量は、全部ここに置く'),
    'on': ['h  水深', 'u, v  流速', 'e  水位', 'z  地盤高', 'hg  地下の貯留', '最大値と総量'],
    'off': ['swe  積雪', 'hi  氷', 'cq  物質', 'hss  塩水', 'hd  流木', 'hbd  瓦礫'],
    'own': '過程ごとの型: その過程だけが使う量',
    'rows': [('b', 't_boundary', '流入の地点、構造物、ダムの水位'), ('sw', 't_swflow', '呼ぶ手続き(ENC か STG か)'), ('gw', 't_gwflow', '側方流、岩の層、下水道、揚水の型'),
             ('sn', 't_snow', '雪になる気温、融ける速さ'), ('si', 't_swi', '3 つのタンクの水量'), ('wq', 't_wq', '発生源、減る速さ、台帳')],
    'more': '… ほかの過程も同じ形。使わない過程の型は「有効でない」の印だけ',
    'grids': ['親の格子', '子の格子', '孫の格子'], 'enc': '今、進めている格子', 'sel': '進行役が切り替える', 'nest': 'm_nest が、境目の値を渡す',
    'note': '過程のモジュールは、受け取った型だけを見て\n計算する。どの格子の計算かは知らない。'},
  'en': {
    'title': 'Data containers: one type holds one computation, and is repeated for every grid',
    'sub': 'Left: the name of the variable in the source. Dotted outlines: arrays that are not allocated unless they are used.',
    'a': '(a) One grid  t_encflow', 'b': '(b) Nesting: one set for every grid',
    'top': [('p', 't_sysparam', 'settings', 'time step, chosen methods, file names'), ('g', 't_geoinfo', 'what was read at the start', 'masks, roughness, initial ground elevation')],
    's': ('s', 't_state', 'shared state', 'every quantity that processes pass to each other'),
    'on': ['h  depth', 'u, v  velocity', 'e  level', 'z  ground', 'hg  ground store', 'maxima, totals'],
    'off': ['swe  snow', 'hi  ice', 'cq  solute', 'hss  salt water', 'hd  driftwood', 'hbd  debris'],
    'own': 'one type for each process: what only that process needs',
    'rows': [('b', 't_boundary', 'inflows, structures, dam levels'), ('sw', 't_swflow', 'procedures to call (ENC or STG)'), ('gw', 't_gwflow', 'lateral flow, rock layer, sewers, wells'),
             ('sn', 't_snow', 'snow temperature, melt rate'), ('si', 't_swi', 'water in the three tanks'), ('wq', 't_wq', 'sources, decay, ledger')],
    'more': '… the other processes look the same; an unused one only holds the flag "off"',
    'grids': ['parent grid', 'child grid', 'grandchild grid'], 'enc': 'the current grid', 'sel': 'switched by the driver', 'nest': 'm_nest passes values\nacross the borders',
    'note': 'A process module only sees the types it is given.\nIt does not know which grid it is computing.'}}


def build(lang):
    t = T[lang]
    dy = -96 if PAPER else 0
    fig, ax = canvas(878 + dy, W)
    title(ax, t['title'], t['sub'])
    y0 = 132 + dy
    text(ax, 48, y0, t['a'], 11, weight='bold')
    XA, WA = 48, 910
    ya = y0 + 40
    box(ax, XA, ya, WA, 668, WHITE, INK, lw=1.4, r=10)
    # settings and static information
    w2 = (WA - 60) / 2
    for k, (v, ty, a, b) in enumerate(t['top']):
        x = XA + 20 + k * (w2 + 20)
        box(ax, x, ya + 20, w2, 92, PANEL, GRID, z=4)
        text(ax, x + 16, ya + 30, v, 11, color=BLUE, weight='bold')
        text(ax, x + 46, ya + 32, a, 10, weight='bold')
        text(ax, x + w2 - 14, ya + 34, ty, 8.6, color=MUTED, ha='right')
        text(ax, x + 16, ya + 72, b, 8.6, color=MUTED)
    # shared state
    ys, hs = ya + 130, 214
    box(ax, XA + 20, ys, WA - 40, hs, TINT[BLUE], BLUE, lw=1.5, z=4)
    v, ty, a, b = t['s']
    text(ax, XA + 36, ys + 10, v, 11, color=BLUE, weight='bold')
    text(ax, XA + 66, ys + 12, a, 10.5, weight='bold')
    text(ax, XA + 66 + width(ax, a, 10.5, 'bold') + 18, ys + 16, b, 8.8, color=MUTED)
    text(ax, XA + WA - 34, ys + 14, ty, 8.6, color=MUTED, ha='right')
    cw = (WA - 72 - 5 * 10) / 6
    for r, (names, on) in enumerate(((t['on'], True), (t['off'], False))):
        for k, s in enumerate(names):
            x, y = XA + 36 + k * (cw + 10), ys + 58 + r * 74
            p = box(ax, x, y, cw, 58, WHITE, BLUE if on else MUTED, lw=1.1, r=6, z=6)
            if not on:
                p.set_linestyle((0, (2, 2)))
                p.set_facecolor('none')
            m, lab = s.split('  ') if '  ' in s else ('', s)
            if m:
                text(ax, x + cw / 2, y + 7, m, 9.6, ha='center', weight='bold')
                text(ax, x + cw / 2, y + 32, lab, 8.4, color=MUTED, ha='center')
            else:
                text(ax, x + cw / 2, y + 29, lab, 8.4, color=MUTED, ha='center', va='center')
    # one type per process
    yp = ys + hs + 18
    text(ax, XA + 24, yp, t['own'], 10, weight='bold')
    for k, (v, ty, a) in enumerate(t['rows']):
        c, r = divmod(k, 3)
        x, y = XA + 20 + c * (w2 + 20), yp + 34 + r * 76
        col = {'wq': TEAL}.get(v, BLUE)
        box(ax, x, y, w2, 64, TINT[col], 'none', z=4)
        text(ax, x + 14, y + 8, v, 10.5, color=col, weight='bold')
        text(ax, x + 54, y + 10, ty, 9.2, weight='bold')
        text(ax, x + 54, y + 36, a, 8.6, color=MUTED)
    text(ax, XA + 24, yp + 34 + 3 * 76 + 2, t['more'], 8.8, color=MUTED)
    # (b) nested grids
    XB = 1010
    text(ax, XB, y0, t['b'], 11, weight='bold')
    wb, hb = 276, 128
    for k, s in enumerate(t['grids']):
        y = ya + 8 + k * (hb + 56)
        cur = k == 1
        box(ax, XB, y, wb, hb, WHITE, BLUE if cur else GRID, lw=2.2 if cur else 1.3, z=4)
        text(ax, XB + 16, y + 12, s, 10, weight='bold')
        text(ax, XB + wb - 14, y + 14, 't_encflow', 8.4, color=MUTED, ha='right')
        x = XB + 16
        for j, (v, c) in enumerate((('p', PANEL), ('g', PANEL), ('s', TINT[BLUE]), ('b', TINT[BLUE]), ('sw', TINT[BLUE]), ('gw', TINT[BLUE]), ('…', WHITE))):
            box(ax, x, y + 62, 32, 44, c, GRID if c != WHITE else 'none', lw=1.0, r=5, z=6)
            text(ax, x + 16, y + 84, v, 8.8, ha='center', va='center')
            x += 35.5
        if k < 2:
            for dx, d in ((96, 1), (128, -1)):
                ya0, yb0 = (y + hb + 5, y + hb + 51) if d > 0 else (y + hb + 51, y + hb + 5)
                arrow(ax, [(XB + dx, ya0), (XB + dx, yb0)], MUTED, 1.6, size=11)
            if k == 0:
                text(ax, XB + 150, y + hb + 28, t['nest'], 8.8, color=MUTED, va='center')
    y = ya + 8 + hb + 56 + hb / 2
    arrow(ax, [(XB + wb + 84, y), (XB + wb + 6, y)], BLUE, 2.2, size=14)
    text(ax, XB + wb + 92, y - 26, 'enc', 11, color=BLUE, va='center', weight='bold')
    text(ax, XB + wb + 24, y + 26, t['enc'], 8.8, va='center')
    text(ax, XB + wb + 24, y + 52, t['sel'], 8.4, color=MUTED, va='center')
    text(ax, XB, ya + 8 + 3 * hb + 2 * 56 + 34, t['note'], 9.2)
    return fig


def draw(lang):
    return render(build, 'program_types', lang)
