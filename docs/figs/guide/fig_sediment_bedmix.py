"""Mixed grain sizes (f_bedmix): exchange layer and substrate, and the hiding factor (sediment.md §3).

(a) The bed holds one exchange layer of thickness L_e = min(L_a, s_d) with composition F_k on one
    substrate of thickness s_d - L_e with composition f_k (Hirano type; src/m_geomorph_bedmix.f90).
    The interface rule of bmix_update: when the interface z - L_e falls (erosion) the exchange layer is
    refilled from the substrate with the substrate composition; when it rises (deposition) the excess
    goes down into the substrate with the exchange-layer composition (the substrate stays one uniform
    mix). Composition is drawn as the share of the width taken by each class.
(b) The hiding factor xi_k = tau*c,k / tau*cm against d_k / d_m (modified Egiazaroff, equation (31) of
    Ashida and Michiue 1972 in dimensionless form; bmix_xi): 0.85 / r below r = 0.4, otherwise
    {log10 19 / log10(19 r)}^2. Compared with xi = 1 (bmix_hiding = 0) and xi = d_m / d_k, on which the
    critical shear stress tau_c,k is the same for every size.
Schematic and closed-form curves for illustrative values; not solver output.

Generate: python docs/figs/make_guide_figs.py sediment_bedmix
"""
import numpy as np
from _geomorph import (canvas, header, panel, rule, chart, run, text, block, line, box, dim,
                       INK, MUTED, RULE, SOIL, ROCK, WATER, BLUE, SED, GREEN, ORANGE, PANEL)
from _schematic import arrow

H = {'ja': 720, 'en': 780}
NOTE_Y = {'ja': 592, 'en': 622}
CLS = ['#efdcae', '#c9a062', '#866240']           # fine, medium, coarse
FEX = (0.15, 0.30, 0.55)                          # exchange layer (coarser surface)
FSUB = (0.40, 0.35, 0.25)                         # substrate

T = {
 'ja': {
    'title': '混合粒径(f_bedmix)  |  交換層と下層(Hirano 型)・遮蔽係数',
    'sub': '模式図と、bmix_xi と同じ式の曲線。層の厚さと組成は説明用の値で、計算結果ではない。',
    'a': '(a) 交換層 1 枚と下層 1 枚',
    'a2': '帯の中の幅の割合が粒径階の組成(左から細・中・粗)',
    'water': '水',
    'ex': '交換層(厚さ L_e = min(L_a, s_d)): 組成 F_k',
    'subl': '下層(厚さ s_d − L_e): 組成 f_k、一様な混合 1 枚',
    'rock': '基岩',
    'z': 'z(河床面)', 'zi': 'z − L_e(界面)', 'zr': 'z − s_d(岩盤面)',
    'Le': 'L_e', 'sd': 's_d',
    'ero': '侵食: 界面が下がる', 'ero_n': '交換層の底に、下層の組成 f_k で土砂が入る',
    'dep': '堆積: 界面が上がる', 'dep_n': '交換層の底の分が、交換層の組成 F_k で下層へ移る',
    'old': '前の面', 'cls': ['細', '中', '粗'],
    'a_note': 'L_a は bmix_la(既定は初期の組成の D90 の 2 倍)。土層が L_a より薄いと交換層が土層全体になり(下層なし)、'
              '土層厚 0 のセルに積もるときは入ってくる土砂の組成で交換層を作る。1 回の更新で粒径階 k が流出できるのは'
              '交換層にある量 L_e F_k まで(下層から入る分は次の更新から数える)。',
    'b': '(b) 遮蔽係数 ξ_k(限界 τ*c,k = τ*cm ξ_k)',
    'bx': '粒径の比 d_k / d_m', 'by': '遮蔽係数 ξ_k',
    'egz': '修正 Egiazaroff(bmix_hiding = 1。既定)',
    'none': 'ξ = 1(遮蔽なし。bmix_hiding = 0)',
    'eq': 'ξ = d_m / d_k(限界掃流力 τ_c,k が粒径によらない線)',
    'fine': '細粒: 粗い粒の陰で\n動きにくい(ξ > 1)',
    'coarse': '粗粒: 突き出て\n動きやすい(ξ < 1)',
    'sw': 'd_k/d_m = 0.4 で\n式が切り替わる',
    'b_note': 'd_k/d_m < 0.4 で ξ_k = 0.85 d_m/d_k、0.4 以上で {log10 19 / log10(19 d_k/d_m)}²(芦田・道上の式 (31) の'
              '無次元形)。d_m は交換層の平均粒径 Σ F_k d_k で、エッジでは両セルの平均。τ*cm は fluv_tausc(既定 0.05)。',
    'foot': '層序(何枚もの層)は持たない。浮遊砂と結ぶのは最も細かい粒径階 1 つだけ。単一粒径の 4 つの段(供給量制限など)は'
            '粒径階ごとに当て、変動上限 fluv_dzmax は全粒径階の和に掛ける。',
 },
 'en': {
    'title': 'Mixed grain sizes (f_bedmix)  |  Exchange layer and substrate (Hirano type), hiding factor',
    'sub': 'Schematic and curves of the same formula as bmix_xi. Layer thicknesses and compositions are '
           'illustrative; not computed results.',
    'a': '(a) One exchange layer on one substrate',
    'a2': 'the share of the width in each band is the composition by class (fine, medium, coarse from the left)',
    'water': 'water',
    'ex': 'exchange layer (L_e = min(L_a, s_d)): composition F_k',
    'subl': 'substrate (s_d − L_e): composition f_k, one uniform mix',
    'rock': 'bedrock',
    'z': 'z (bed surface)', 'zi': 'z − L_e (interface)', 'zr': 'z − s_d (bedrock surface)',
    'Le': 'L_e', 'sd': 's_d',
    'ero': 'Erosion: interface falls', 'ero_n': 'the substrate fills the bottom of the exchange layer with its '
                                                    'composition f_k',
    'dep': 'Deposition: interface rises', 'dep_n': 'the bottom of the exchange layer joins the substrate with '
                                                       'its composition F_k',
    'old': 'before', 'cls': ['fine', 'medium', 'coarse'],
    'a_note': 'L_a is bmix_la (default: twice the D90 of the initial composition). When the soil is thinner than L_a '
              'the exchange layer is the whole soil (no substrate); deposition on a cell with no soil builds the '
              'exchange layer from the incoming composition. In one update class k can leave only what the exchange '
              'layer holds, L_e F_k (what enters from the substrate counts from the next update).',
    'b': '(b) Hiding factor ξ_k (threshold τ*c,k = τ*cm ξ_k)',
    'bx': 'size ratio d_k / d_m', 'by': 'hiding factor ξ_k',
    'egz': 'modified Egiazaroff (bmix_hiding = 1, default)',
    'none': 'ξ = 1 (no hiding, bmix_hiding = 0)',
    'eq': 'ξ = d_m / d_k (critical shear stress τ_c,k the same for every size)',
    'fine': 'fine grains: sheltered by\ncoarse ones, harder to move (ξ > 1)',
    'coarse': 'coarse grains: exposed,\neasier to move (ξ < 1)',
    'sw': 'the formula switches\nat d_k/d_m = 0.4',
    'b_note': 'ξ_k = 0.85 d_m/d_k for d_k/d_m < 0.4 and {log10 19 / log10(19 d_k/d_m)}² above (equation (31) of Ashida '
              'and Michiue in dimensionless form). d_m is the mean size of the exchange layer Σ F_k d_k, averaged over '
              'the two cells of an edge. τ*cm is fluv_tausc (default 0.05).',
    'foot': 'No stratigraphy (no stack of layers). Only the finest class is coupled with suspended load. The four guards '
            'of single-size transport (supply limit and so on) apply per class, and fluv_dzmax applies to the sum '
            'over classes.',
 },
}


def xi_egz(r):
    r = np.asarray(r, float)
    return np.where(r < 0.4, 0.85 / r, (np.log10(19.0) / np.log10(19.0 * np.maximum(r, 0.4))) ** 2)


def layer(ax, x, y, w, h, comp, z=2, edge='#8f7b58', lw=.7, ls='-'):
    """A band of thickness h split across its width by composition comp."""
    xx = x
    for f, c in zip(comp, CLS):
        box(ax, xx, y, w * f, h, face=c, edge='none', z=z)
        xx += w * f
    box(ax, x, y, w, h, face='none', edge=edge, lw=lw, z=z + 1, ls=ls)


def bottom(ax, artist):
    """Lower edge (pixel y, downward) of a drawn text artist."""
    bb = artist.get_window_extent(ax.figure.canvas.get_renderer())
    (_, y0), (_, y1) = ax.transData.inverted().transform([(bb.x0, bb.y0), (bb.x1, bb.y1)])
    return max(y0, y1)


def panel_a(ax, t):
    panel(ax, 35, 108, t['a'])
    block(ax, 35, 134, t['a2'], 720, size=8.0, color=MUTED)
    # main column
    x, w = 92, 132
    yw, ys, yi, yr, yb = 196, 236, 296, 410, 444
    box(ax, x, yw, w, ys - yw, face=WATER, edge='none', z=1)
    layer(ax, x, ys, w, yi - ys, FEX)
    layer(ax, x, yi, w, yr - yi, FSUB)
    box(ax, x, yr, w, yb - yr, face=ROCK, edge='#9c9a94', lw=.7, z=1)
    text(ax, x + 6, yw + 6, t['water'], size=7.6, color=BLUE)
    dim(ax, (x - 14, ys), (x - 14, yi), t['Le'], offset=(-14, 0), size=7.8)
    dim(ax, (x - 44, ys), (x - 44, yr), t['sd'], offset=(-14, 0), size=7.8)
    for yy, key in ((ys, 'z'), (yi, 'zi'), (yr, 'zr')):
        line(ax, [(x + w, yy), (x + w + 12, yy)], INK, .9)
        text(ax, x + w + 16, yy, t[key], size=7.6, va='center')
    a = block(ax, x - 50, yb + 12, t['ex'], 380, size=7.6)
    b = block(ax, x - 50, bottom(ax, a) + 4, t['subl'], 380, size=7.6)
    # class legend
    lx, ly = x - 50, bottom(ax, b) + 10
    for c, name in zip(CLS, t['cls']):
        box(ax, lx, ly, 14, 12, face=c, edge='#8f7b58', lw=.6, z=2)
        lab = text(ax, lx + 19, ly + 6, name, size=7.4, va='center')
        bb = lab.get_window_extent(ax.figure.canvas.get_renderer())
        lx = ax.transData.inverted().transform([(bb.x1, bb.y0)])[0][0] + 14
    # two small diagrams: erosion and deposition
    for k, (key, note, sign) in enumerate((('ero', 'ero_n', +1), ('dep', 'dep_n', -1))):
        cx = 452 + k * 165
        cw = 100
        ttl = block(ax, cx - 12, 176, t[key], 150, size=8.2, weight='bold')
        top = bottom(ax, ttl) + 10                 # top of the water
        y_old = top + 32
        dzp = 22
        y_new = y_old + sign * dzp                 # erosion lowers the surface (y grows downward)
        la = 60
        yi_new = y_new + la
        yi_old = y_old + la
        ybot = top + 192
        box(ax, cx, top, cw, y_new - top, face=WATER, edge='none', z=1)
        if sign > 0:   # erosion: slice between old and new interface came from the substrate (composition f)
            layer(ax, cx, y_new, cw, yi_old - y_new, FEX)
            layer(ax, cx, yi_old, cw, yi_new - yi_old, FSUB, z=4, edge=ORANGE, lw=1.5)
            layer(ax, cx, yi_new, cw, ybot - yi_new, FSUB)
            arrow(ax, [(cx + cw + 14, yi_new + 26), (cx + cw + 14, yi_old + 2)], ORANGE, lw=1.5, size=9)
            text(ax, cx + cw + 20, yi_new + 14, 'f_k', size=8, color=ORANGE, va='center')
        else:          # deposition: slice between old and new interface goes down with composition F
            layer(ax, cx, y_new, cw, yi_new - y_new, FEX)
            layer(ax, cx, yi_new, cw, yi_old - yi_new, FEX, z=4, edge=ORANGE, lw=1.5)
            layer(ax, cx, yi_old, cw, ybot - yi_old, FSUB)
            arrow(ax, [(cx + cw + 14, yi_new - 2), (cx + cw + 14, yi_old + 24)], ORANGE, lw=1.5, size=9)
            text(ax, cx + cw + 20, yi_new + 6, 'F_k', size=8, color=ORANGE, va='center')
        for yy in (y_old, yi_old):
            line(ax, [(cx - 6, yy), (cx + cw + 6, yy)], INK, 1.0, ls='--', z=7)
        text(ax, cx - 8, y_old, t['old'], size=7.0, color=MUTED, ha='right', va='center')
        box(ax, cx, ybot, cw, 20, face=ROCK, edge='none', z=1)
        block(ax, cx - 12, ybot + 30, t[note], 150, size=7.6, color=INK)
    block(ax, 35, NOTE_Y[t['lang']], t['a_note'], 735, size=7.8)


def panel_b(fig, ax, t):
    x0 = 805
    panel(ax, x0, 108, t['b'])
    c = chart(fig, 880, 222, 600, 300, (0.1, 10.0), (0.08, 12.0), xlabel=t['bx'], ylabel=t['by'])
    c.set_xscale('log'); c.set_yscale('log')
    c.axvspan(0.1, 1.0, color='#f6efe0', lw=0, zorder=0)
    r = np.logspace(-1, 1, 400)
    c.plot(r, 1.0 / r, color=MUTED, lw=1.2, ls='--', label=t['eq'], zorder=3)
    c.plot(r, np.ones_like(r), color=GREEN, lw=1.4, ls='-.', label=t['none'], zorder=3)
    c.plot(r, xi_egz(r), color=SED, lw=2.2, label=t['egz'], zorder=4)
    c.plot([0.4], [float(xi_egz(0.4))], 'o', color=SED, ms=4.5, zorder=5)
    c.annotate(t['sw'], xy=(0.4, float(xi_egz(0.4))), xytext=(0.48, 4.6), fontsize=7.2, color=INK, va='center',
               arrowprops=dict(arrowstyle='-|>', color=MUTED, lw=.8))
    c.text(0.115, 0.22, t['fine'], fontsize=7.4, color=INK, va='center')
    c.text(1.3, 3.2, t['coarse'], fontsize=7.4, color=INK, va='center')
    c.legend(loc='lower left', fontsize=7.2, frameon=False, labelspacing=0.3, handlelength=2.4,
             bbox_to_anchor=(0.0, 1.0))
    block(ax, x0, NOTE_Y[t['lang']], t['b_note'], 735, size=7.8)


def build(lang):
    t = dict(T[lang], lang=lang)
    h = H[lang]
    fig, ax = canvas(h)
    header(ax, t['title'], t['sub'])
    panel_a(ax, t)
    panel_b(fig, ax, t)
    line(ax, [(787, 105), (787, h - 70)], RULE, .8)
    rule(ax, 35, 1540, h - 58)
    block(ax, 35, h - 48, t['foot'], 1505, size=7.8, color=MUTED)
    return fig


def draw(lang):
    return run(build, 'sediment_bedmix', lang,
               'Exchange layer and substrate of the mixed-grain bed with the Hirano interface rule for erosion and '
               'deposition, and the modified Egiazaroff hiding factor against d_k/d_m compared with no hiding and '
               'with a size-independent critical shear stress. Schematic; not solver output.')
