"""Pore water exchanged with the bed by the debris-flow model (f_dbwet = 1, 2, 3; massflow.md §3).

For each option, the composition of a unit volume of the bed (solids C*, pore water, air or retained water) and a
cell column (surface water h, the layer |dz| that is eroded or deposited, the soil s_d and, with gwflow, the
groundwater storage h_g) with the water moved at erosion (dz < 0, upward arrows) and deposition (dz > 0, downward
arrows), following the rules of src/m_geomorph_debris.f90 (f_dbwet = 1, 2) and retain_exchange of
src/m_geomorph.f90 (f_dbwet = 3):
  1: erosion releases lambda s_b |dz| to h; deposition takes lambda s_b dz from h (up to h).
  2: erosion moves min(s_y |dz|, h_g) from h_g to h; deposition moves min(s_y dz, s_d s_y - h_g, h) from h to h_g.
  3: before 2, erosion returns w_r |dz| to h; deposition takes w_r dz from h, then from h_g, and counts the rest as a
     shortfall (w_r = lambda - s_y).
Schematic with illustrative fractions (lambda = 0.4, s_y = 0.2, s_b = 0.75); not solver output.

Generate: python docs/figs/make_guide_figs.py massflow_porewater
"""
from _geomorph import (canvas, header, panel, rule, box, run, text, kblock as block, line, arrow, badge,
                       INK, MUTED, RULE, SOIL, WATER, BLUE, ORANGE, SED)

H = {'ja': 820, 'en': 900}
LAM, SY, SB = 0.4, 0.2, 0.75                    # porosity, specific yield, saturation of the bed (illustrative)
X0 = (35, 545, 1065)                            # column origins
W = 470                                         # column width
GW = '#9cc8e0'                                  # groundwater storage (h_g)
RET = '#7fb8b0'                                 # retained pore water (w_r = lambda - s_y)
AIR = '#ffffff'
LOWER = '#efe2c2'                               # soil below the layer
NOX = '#eeeeea'                                 # pores that exchange no water (f_dbwet = 2)

T = {
 'ja': {
    'title': '間隙水の授受(f_dbwet)  |  侵食・堆積で、河床の間隙の水をどこと授受するか',
    'sub': '河床の変化 Δz に伴う水の出入りを、src/m_geomorph_debris.f90 の規則どおりに描いた説明図。割合は説明用'
           '(λ = 0.4、s_y = 0.2、s_b = 0.75)で、計算結果ではない。',
    'bar': '河床の 1 単位体積の内訳',
    'solid': '固体 C* = 1 − λ', 'water1': '水 λ s_b', 'air': '空気 λ(1 − s_b)',
    'drain': '排水できる間隙 s_y', 'ret': '保持水 w_r = λ − s_y', 'nox': '授受しない λ − s_y',
    'ero': '侵食(Δz < 0)', 'dep': '堆積(Δz > 0)',
    'h': '地表水 h', 'layer': '変化する層 |Δz|', 'soil': '土層 s_d', 'hg': '地下貯留 h_g', 'cap': '容量 s_d s_y',
    'nogw': '(地下貯留は持たない)',
    'cols': [
        {'t': '(a) f_dbwet = 1  間隙水の連行', 's': '地下水計算なし。河床の飽和度はいつも s_b(db_satbed)',
         'items': [('1', ORANGE, '侵食: λ s_b|Δz| の水を地表水へ出す(増水。bulking)'),
                   ('2', BLUE, '堆積: 同じ λ s_b Δz を地表水から取る(地表水の範囲まで。足りない分は不飽和のまま積もる)')],
         'note': '高橋・中川・山敷の全容積の連続式の源泉 i{C* + (1 − C*)s_b}(式(5))の水の側。原式は s_b を侵食だけに'
                 '使い、堆積した層を飽和とみなす。堆積にも s_b を掛けて、堆積と侵食を繰り返しても水が増減しないように'
                 'したのは独自の簡略化。地下水計算とは併用できない(間隙水を二重に数えるため)。'},
        {'t': '(b) f_dbwet = 2  地下水計算と併用', 's': '河床の間隙水は地下貯留 h_g として持つ(fn_gwflow が要る)',
         'items': [('1', ORANGE, '侵食: 削られた層の間隙水 min(s_y|Δz|,\u00a0h_g) を h_g から地表水へ'),
                   ('2', BLUE, '堆積: 増えた容量 min(s_y\u00a0Δz,\u00a0s_d\u00a0s_y\u00a0−\u00a0h_g,\u00a0h) を地表水から h_g へ'
                               '(流れの下に積もった土砂は飽和する)')],
         'note': 'どちらも独自の簡略化で、水の総量は保存され、往復で水が偏らない。保持水の間隙 λ − s_y は水を取らない'
                 'ので、s_y < λ なら堆積で (λ − s_y)Δz の水が地表に余る。'},
        {'t': '(c) f_dbwet = 3  2 + 保持水', 's': '土と一緒に動く保持水 w_r = λ − s_y も授受する',
         'items': [('3', ORANGE, '侵食・斜面崩壊・瞬時流動化: w_r|Δz| を地表水へ戻す'),
                   ('4', BLUE, '堆積: w_r Δz を地表水から取り、足りなければ h_g から取る。なお足りない分は不足として'
                               '数え、終了時に retained pore water shortfall と表示する'),
                   ('', MUTED, '①② は 2 と同じ(③④ の後に行う)')],
         'note': '飽和した土層が崩れると、h_g から出る s_y D と合わせて λD の水が出て、濃度 C* の混合体になる(2 では '
                 's_y D だけで、C* より濃い)。水の総量は Σh + Σh_g + w_r Σ(z − z0) の形で保存される。s_y ≤ λ が要り、'
                 's_y = λ なら 2 と同じ。独自の簡略化。'},
    ],
    'foot': 'f_dbwet = 0 のまま地下水計算と併用すると、堆積物の間隙は空のまま地形が上がるので、水たまりの中の堆積は'
            'その間隙の分だけ水を押し出す(侵食では、減った容量 s_d\u00a0s_y を超える h_g だけが地表水へ出る)。固体 C*|Δz| は、侵食で流れの土砂 h_s に加わり、堆積で h_s から出る'
            '(どのモードでも同じ)。',
 },
 'en': {
    'title': 'Pore water exchanged with the bed (f_dbwet)  |  Where the water in the pores of the bed goes at erosion and '
             'deposition',
    'sub': 'Water moved with the bed change Δz, drawn after the rules of src/m_geomorph_debris.f90. Illustrative fractions '
           '(λ = 0.4, s_y = 0.2, s_b = 0.75); not computed results.',
    'bar': 'Composition of a unit volume of the bed',
    'solid': 'solids C* = 1 − λ', 'water1': 'water λ s_b', 'air': 'air λ(1 − s_b)',
    'drain': 'drainable s_y', 'ret': 'retained w_r = λ − s_y', 'nox': 'not exchanged λ − s_y',
    'ero': 'erosion (Δz < 0)', 'dep': 'deposition (Δz > 0)',
    'h': 'surface water h', 'layer': 'changing layer |Δz|', 'soil': 'soil s_d', 'hg': 'storage h_g', 'cap': 'capacity s_d s_y',
    'nogw': '(no groundwater storage)',
    'cols': [
        {'t': '(a) f_dbwet = 1  Pore water entrainment', 's': 'No groundwater model; bed saturation s_b (db_satbed)',
         'items': [('1', ORANGE, 'Erosion: λ s_b|Δz| of water goes to the surface water (bulking)'),
                   ('2', BLUE, 'Deposition: the same λ s_b Δz is taken from the surface water (up to h; the rest '
                               'deposits unsaturated)')],
         'note': 'The water side of the source term i{C* + (1 − C*)s_b} of the total-volume continuity equation of '
                 'Takahashi, Nakagawa and Yamashiki (eq. (5)). The original uses s_b for erosion only and takes a '
                 'deposited layer as saturated; applying s_b to deposition too, so that repeated deposition and erosion '
                 'neither add nor remove water, is ENCflow\'s simplification. Not combinable with the groundwater model '
                 '(the pore water would be counted twice).'},
        {'t': '(b) f_dbwet = 2  With the groundwater model', 's': 'The bed pore water is the storage h_g (needs fn_gwflow)',
         'items': [('1', ORANGE, 'Erosion: the pore water of the eroded layer, min(s_y|Δz|,\u00a0h_g), goes from h_g to the '
                                 'surface water'),
                   ('2', BLUE, 'Deposition: the added capacity, min(s_y\u00a0Δz,\u00a0s_d\u00a0s_y\u00a0−\u00a0h_g,\u00a0h), goes '
                               'from the surface water to h_g (sediment deposited under the flow is saturated)')],
         'note': 'Both are ENCflow\'s simplifications: the total water is conserved and round trips do not shift water. '
                 'The retained pores λ − s_y take no water, so with s_y < λ deposition leaves (λ − s_y)Δz of water on '
                 'the surface.'},
        {'t': '(c) f_dbwet = 3  2 + retained water', 's': 'Plus the retained water w_r = λ − s_y that moves with the soil',
         'items': [('3', ORANGE, 'Erosion, slope failure, instantaneous fluidisation: w_r|Δz| returns to the surface '
                                 'water'),
                   ('4', BLUE, 'Deposition: w_r Δz is taken from the surface water, then from h_g; what is still '
                               'missing is counted as a shortfall, reported at the end as retained pore water shortfall'),
                   ('', MUTED, '① and ② are as in 2 (after ③ and ④)')],
         'note': 'When a saturated soil layer fails, λD of water comes out with the s_y D from h_g, giving a mixture at '
                 'C* (with 2 only s_y D, denser than C*). The total water is conserved as Σh + Σh_g + w_r Σ(z − z0). '
                 'Needs s_y ≤ λ; with s_y = λ it equals 2. ENCflow\'s simplification.'},
    ],
    'foot': 'With f_dbwet = 0 and the groundwater model, the pores of a deposit stay empty while the ground rises, so a '
            'deposit in a pond pushes out water by its pore volume (at erosion, only the h_g above the reduced capacity '
            's_d\u00a0s_y goes to the surface water). The solids C*|Δz| join the flowing sediment h_s at '
            'erosion and leave it at deposition (the same with every option).',
 },
}


def comp_bar(ax, x0, y, t, mode):
    """Composition of a unit volume of the bed: solids, then the pore space split by option; swatch legend below."""
    w = W - 20
    text(ax, x0 + 10, y - 20, t['bar'], size=7.6, color=MUTED)
    cstar = 1.0 - LAM
    if mode == 1:
        parts = [(cstar, SOIL, t['solid']), (LAM * SB, WATER, t['water1']), (LAM * (1 - SB), AIR, t['air'])]
    else:
        parts = [(cstar, SOIL, t['solid']), (LAM - SY, RET if mode == 3 else NOX, t['ret'] if mode == 3 else t['nox']),
                 (SY, GW, t['drain'])]
    x = x0 + 10
    for f, col, lab in parts:
        box(ax, x, y, w * f, 18, face=col, edge=INK, lw=.7, z=3)
        x += w * f
    # swatch legend in one row under the bar
    x = x0 + 10
    renderer = ax.figure.canvas.get_renderer()
    for f, col, lab in parts:
        box(ax, x, y + 26, 11, 11, face=col, edge=INK, lw=.6, z=3)
        a = text(ax, x + 16, y + 24, lab, size=7.4)
        ax.figure.canvas.draw()
        bb = a.get_window_extent(renderer)
        x1 = ax.transData.inverted().transform((bb.x1, bb.y0))[0]
        x = x1 + 13


def column(ax, x0, t, mode):
    """Cell column (surface water, the changing layer, the soil) and, with gwflow, the storage h_g as a tank."""
    xl, xr = x0 + 40, x0 + 290
    yw0, yw1, yl1, ys1 = 292, 330, 358, 452
    # legend of the arrow colours
    arrow(ax, [(x0 + 10, yw0 - 22), (x0 + 36, yw0 - 22)], ORANGE, lw=1.6, size=9, z=10)
    a = text(ax, x0 + 42, yw0 - 30, t['ero'], size=7.8, color=INK)
    ax.figure.canvas.draw()
    bb = a.get_window_extent(ax.figure.canvas.get_renderer())
    xe = ax.transData.inverted().transform((bb.x1, bb.y0))[0] + 22
    arrow(ax, [(xe, yw0 - 22), (xe + 26, yw0 - 22)], BLUE, lw=1.6, size=9, z=10)
    text(ax, xe + 32, yw0 - 30, t['dep'], size=7.8, color=INK)
    # the cell
    box(ax, xl, yw0, xr - xl, yw1 - yw0, face=WATER, edge=BLUE, lw=.8, z=2)
    text(ax, (xl + xr) / 2, (yw0 + yw1) / 2, t['h'], size=8, ha='center', va='center')
    box(ax, xl, yw1, xr - xl, yl1 - yw1, face=SOIL, edge=SED, lw=1.0, z=3, ls='--')
    text(ax, (xl + xr) / 2, (yw1 + yl1) / 2, t['layer'], size=7.8, ha='center', va='center')
    box(ax, xl, yl1, xr - xl, ys1 - yl1, face=LOWER, edge='none', z=1)
    line(ax, [(xl, ys1), (xr, ys1)], INK, 1.0)
    text(ax, (xl + xr) / 2, (yl1 + ys1) / 2, t['soil'], size=7.6, color=MUTED, ha='center', va='center')
    if mode in (1, 3):
        # water between the surface and the layer itself (1: lambda s_b; 3: retained w_r)
        xa, xb = xl + 26, xr - 26
        y0, y1 = (yw1 + yl1) / 2 + 2, yw0 + 8
        arrow(ax, [(xa, y0), (xa, y1)], ORANGE, lw=1.7, size=10, z=10)
        arrow(ax, [(xb, y1), (xb, y0)], BLUE, lw=1.7, size=10, z=10)
        n1, n2 = ('1', '2') if mode == 1 else ('3', '4')
        badge(ax, xa + 20, (yw0 + yw1) / 2, n1, r=10, size=7.6, color=ORANGE)
        badge(ax, xb - 20, (yw0 + yw1) / 2, n2, r=10, size=7.6, color=BLUE)
    if mode == 1:
        text(ax, (xl + xr) / 2, ys1 + 8, t['nogw'], size=7.4, color=MUTED, ha='center')
        return
    # the storage h_g as a tank beside the cell (the bucket of the groundwater model)
    tl, tr, tt = x0 + 330, x0 + 420, yl1
    box(ax, tl, tt, tr - tl, ys1 - tt, face='white', edge=INK, lw=.9, z=2)
    box(ax, tl, tt + 0.45 * (ys1 - tt), tr - tl, 0.55 * (ys1 - tt), face=GW, edge='none', z=3)
    text(ax, (tl + tr) / 2, ys1 + 8, t['hg'], size=7.4, color=INK, ha='center')
    text(ax, (tl + tr) / 2, ys1 + 26, t['cap'], size=7.2, color=MUTED, ha='center')
    # 1: erosion, h_g -> h ; 2: deposition, h -> h_g (no crossing: deposition above)
    xe1, xd1 = tl + 22, tr - 20
    arrow(ax, [(xe1, tt + 4), (xe1, (yw0 + yw1) / 2 + 9), (xr + 2, (yw0 + yw1) / 2 + 9)], ORANGE, lw=1.7, size=10, z=10)
    arrow(ax, [(xr + 2, yw0 + 8), (xd1, yw0 + 8), (xd1, tt - 2)], BLUE, lw=1.7, size=10, z=10)
    badge(ax, xe1 - 18, tt - 14, '1', r=10, size=7.6, color=ORANGE)
    badge(ax, xd1 + 20, tt - 14, '2', r=10, size=7.6, color=BLUE)


def bottom(ax, a):
    """Data y of the lower edge of a drawn text block."""
    ax.figure.canvas.draw()
    bb = a.get_window_extent(ax.figure.canvas.get_renderer())
    return ax.transData.inverted().transform((bb.x0, bb.y0))[1]


def items(ax, x0, y, col_t):
    for num, color, s in col_t['items']:
        if num:
            badge(ax, x0 + 12, y + 9, num, r=10, size=7.6, color=color)
            a = block(ax, x0 + 30, y, s, W - 30, size=7.9)
        else:
            a = block(ax, x0 + 30, y, s, W - 30, size=7.9, color=MUTED)
        y = bottom(ax, a) + 7
    return y


def build(lang):
    t = T[lang]
    h = H[lang]
    fig, ax = canvas(h)
    header(ax, t['title'], t['sub'])
    for k, (x0, col_t) in enumerate(zip(X0, t['cols'])):
        mode = k + 1
        panel(ax, x0, 108, col_t['t'])
        block(ax, x0, 134, col_t['s'], W, size=8, color=MUTED)
        comp_bar(ax, x0, 204, t, mode)
        column(ax, x0, t, mode)
        y = items(ax, x0, 500, col_t)
        block(ax, x0, y + 6, col_t['note'], W, size=7.9, color=INK)
        if k < 2:
            line(ax, [(x0 + W + 17, 105), (x0 + W + 17, h - 70)], RULE, .8)
    rule(ax, 35, 1540, h - 62)
    block(ax, 35, h - 52, t['foot'], 1505, size=7.9, color=MUTED)
    return fig


def draw(lang):
    return run(build, 'massflow_porewater', lang,
               'Schematic of the water exchanged with the bed at erosion and deposition for f_dbwet = 1 (pore water '
               'entrainment), 2 (with the groundwater storage) and 3 (plus the retained water), with the composition '
               'of a unit volume of the bed. Illustrative fractions; not solver output.')
