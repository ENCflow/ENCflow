"""Depth limit of the slope-stability check (slide_dmax): the saturated thickness judged and the chain of failures
(massflow.md §4).

(a) A soil layer s_d = 3 m saturated from the bottom to h_w = 2.64 m (saturation 0.88), judged over the whole layer
    and over the top d_max = 1.5 m: the saturated thickness that enters the check is max(0, h_w - (s_d - d)) with
    d = min(s_d, d_max), as in the slope-stability routine of src/m_geomorph_debris.f90.
(b) Safety factor against the saturation h_w/s_d for d = 3 m and d = 1.5 m:
    F_s = (1 - gamma_w h_w' / (gamma_t d)) tan(phi_s) / tan(theta) (c' = 0; the seepage form with J = tan(theta)
    reduces to it), with the values of the failing slope of examples/debris_dam (tan(theta) = 0.4, phi_s = 35 deg,
    gamma_t = 19,500 N/m3). Closed-form curves; it crosses 1 at 0.853 and 0.927.
(c) Schematic: fluidising one cell by d_max leaves its upslope neighbour facing the gradient tan(theta) + d_max/dx.
(d) Ratio d_max/dx above which a saturated neighbour fails, against tan(theta):
    gamma' (d_max/dx + tan(theta)) + gamma_w J > gamma' tan(phi_s), gamma' = gamma_t - gamma_w, for J = 0 (still water)
    and J = tan(theta) (uniform seepage). Points: computed cases of examples/debris_dam (the dam faces have gradients
    0.09 to 0.13; the base case at 0.3 does not chain, the 5 m grid case g5 at 0.6 does; its
    formation.md).

Generate: python docs/figs/make_guide_figs.py massflow_slidedmax
"""
import numpy as np
from _geomorph import (canvas, header, panel, rule, box, poly, dim, chart, run, text, kblock as block, line, arrow,
                       INK, MUTED, RULE, SOIL, SED, BLUE, ORANGE, PANEL)

H = {'ja': 1000, 'en': 1110}
TANT, PHI, GT, GW_ = 0.4, 35.0, 19500.0, 9800.0      # examples/debris_dam (failing slope)
SD, DMAX, HW = 3.0, 1.5, 2.64                        # soil depth, judged depth, saturated thickness of panel (a)
TANP = np.tan(np.radians(PHI))
GP = GT - GW_                                        # submerged unit weight gamma'
FACE = (0.085, 0.13)                                 # dam faces of examples/debris_dam (base 0.13/0.12, g5 0.085/0.11)
AQUA = '#00a888'                                     # with SED and BLUE, passes the CVD checks (dataviz validator)
SAT = '#9cc8e0'                                      # saturated soil
OUT = '#ecebe6'                                      # not judged
ROWS = {'ja': (510, 530), 'en': (548, 568)}         # row separator and row 2 top
PM = 66.0                                            # px per metre in panel (a)

T = {
 'ja': {
    'title': '判定・流動化する深さの上限(slide_dmax)  |  判定に入る飽和厚と、格子間隔に対する段の大きさ',
    'sub': '曲線は安全率の式を例題 debris_dam の崩壊斜面の値(tanθ = 0.4、φ_s = 35°、γ_t = 19.5 kN/m³、c\' = 0)で'
           '評価したもの。点は同じ例題の計算結果。',
    'a': '(a) 判定する層と、その中の飽和厚', 'a2': '厚さ s_d = 3 m の土層、飽和度 0.88(h_w = 2.64 m)の例',
    'ci': 'd_max なし(d = s_d = 3 m)', 'cii': 'd_max = 1.5 m(d = 1.5 m)',
    'd': 'd', 'hw': 'h_w', 'hwj': '判定する\n飽和厚', 'slip': 'すべり面', 'nj': '判定しない',
    'fi': 'F_s = {:.2f} < 1 → 崩れる', 'fii': 'F_s = {:.2f} → 崩れない',
    'a_note': '判定する深さは d = min(s_d,\u00a0d_max)、その中の飽和厚は max(0,\u00a0h_w\u00a0−\u00a0(s_d\u00a0−\u00a0d)) '
              '(飽和帯は土層の底から積もると読む)。d_max が土層より浅いと、判定に入る飽和厚が減って崩れにくくなる。',
    'b': '(b) 安全率と飽和度(厚さ 3 m の土層)', 'b2': 'F_s = (1 − γ_w h_w\'/(γ_t d)) tanφ_s/tanθ(h_w\' は判定する飽和厚)',
    'bx': '飽和度 h_w/s_d', 'by': '安全率 F_s',
    'full': 'd_max なし(d = 3 m)', 'half': 'd_max = 1.5 m', 'ex': '(a) の例',
    'cross': '{:.2f} で崩れる',
    'b_note': 'd_max = 1.5 m では、飽和帯が判定する層に届く飽和度 0.5 まで F_s は変わらず、崩れる飽和度は 0.85 から '
              '0.93 に上がる。崩す土層のすべり面より浅くしない(崩壊が遅れ、上の層が流れ去ってから下の層が崩れる 2 段に'
              'なる)。',
    'c': '(c) 1 セルの流動化でできる段', 'c2': '流動化したセルの上流の隣は、勾配 tanθ + d_max/Δx の段に面する',
    'dx': 'Δx', 'dm': 'd_max', 'gone': '流動化した層', 'steep': 'tanθ + d_max/Δx', 'base': '元の斜面 tanθ',
    'nb': '飽和した隣のセル',
    'c_note': '飽和した隣のセル(h_w = d)は γ\'(d_max/Δx\u00a0+\u00a0tanθ)\u00a0+\u00a0γ_w\u00a0J\u00a0>\u00a0γ\'\u00a0tanφ_s で'
              '崩れ(γ\' = γ_t − γ_w、J は全水頭の勾配)、流動化が隣へ連鎖する。段の勾配 d_max/Δx は格子間隔に反比例する'
              'ので、同じ d_max でも格子を細かくすると連鎖しやすい。',
    'dd': '(d) 連鎖する d_max/Δx の境界', 'd2': '線より上で、飽和した隣のセルが崩れる(φ_s = 35°、γ_t = 19.5 kN/m³)',
    'tx': '斜面の勾配 tanθ', 'ty': 'd_max/Δx',
    'j0': 'J = 0(静水の下)', 'j1': 'J = tanθ(一様な浸透)', 'face': '例題の堤体の法面', 'guide': '目安の上限 0.3',
    'no': 'base(10 m 格子): 連鎖しない', 'yes': 'g5(5 m 格子): 連鎖する',
    'd_note': '境界は d_max/Δx = tanφ_s − tanθ − (γ_w/γ\')J。法面 0.13 では 0.57(J = 0)と 0.44(J = tanθ)で、'
              '計算で見た 0.3(連鎖しない)と 0.6(連鎖する)の間にある。格子を細かくするときは d_max も小さくし、'
              'Δx の 0.3 倍程度までにする。',
    'foot': 'd = min(s_d,\u00a0d_max) は判定する深さと流動化する深さの両方で、既定(0)は全層。残った層は、流動化した土砂が'
            '流れ去ってから(f_slide_noflow = 1 で、載っている土砂が d の半分を切ってから)また判定される。曲線は式の値、'
            '点は例題 debris_dam の計算(前半のページの表)。',
 },
 'en': {
    'title': 'Depth limit of the stability check (slide_dmax)  |  Saturated thickness judged, and the step against the '
             'grid spacing',
    'sub': 'Curves: the safety factor for the failing slope of examples/debris_dam (tanθ = 0.4, φ_s = 35°, '
           'γ_t = 19.5 kN/m³, c\' = 0). Points: computed results of that example.',
    'a': '(a) The judged layer and its saturated thickness', 'a2': 'Soil s_d = 3 m at saturation 0.88 (h_w = 2.64 m)',
    'ci': 'no d_max (d = s_d = 3 m)', 'cii': 'd_max = 1.5 m (d = 1.5 m)',
    'd': 'd', 'hw': 'h_w', 'hwj': 'saturated\nthickness\njudged', 'slip': 'slip surface', 'nj': 'not judged',
    'fi': 'F_s = {:.2f} < 1 → fails', 'fii': 'F_s = {:.2f} → stands',
    'a_note': 'The judged depth is d = min(s_d,\u00a0d_max), and the saturated thickness in it is '
              'max(0,\u00a0h_w\u00a0−\u00a0(s_d\u00a0−\u00a0d)) (the saturated zone is read as building up from the bottom '
              'of the soil). With d_max shallower than the soil, less saturated thickness enters the check and the slope '
              'fails later.',
    'b': '(b) Safety factor and saturation (3 m of soil)', 'b2': 'F_s = (1 − γ_w h_w\'/(γ_t d)) tanφ_s/tanθ (h_w\': '
                                                                 'saturated thickness judged)',
    'bx': 'saturation h_w/s_d', 'by': 'safety factor F_s',
    'full': 'no d_max (d = 3 m)', 'half': 'd_max = 1.5 m', 'ex': 'example of (a)',
    'cross': 'fails at {:.2f}',
    'b_note': 'With d_max = 1.5 m, F_s stays the same up to saturation 0.5, where the saturated zone reaches the judged '
              'layer, and the saturation of failure rises from 0.85 to 0.93. Do not set it shallower than the slip '
              'surface of the soil to be failed (the failure comes later and in two stages, the lower layer after the '
              'upper one has flowed away).',
    'c': '(c) The step left by fluidising one cell', 'c2': 'The upslope neighbour faces a gradient tanθ + d_max/Δx',
    'dx': 'Δx', 'dm': 'd_max', 'gone': 'fluidised layer', 'steep': 'tanθ + d_max/Δx', 'base': 'original slope tanθ',
    'nb': 'saturated neighbour',
    'c_note': 'A saturated neighbour (h_w = d) fails where γ\'(d_max/Δx\u00a0+\u00a0tanθ)\u00a0+\u00a0γ_w\u00a0J\u00a0>\u00a0'
              'γ\'\u00a0tanφ_s (γ\' = γ_t − γ_w; J is the gradient of the total head), and the fluidisation chains to the '
              'next cell. The step d_max/Δx grows as the grid is refined, so the same d_max chains more easily on a finer '
              'grid.',
    'dd': '(d) Boundary of d_max/Δx for a chain', 'd2': 'Above the line a saturated neighbour fails (φ_s = 35°, '
                                                        'γ_t = 19.5 kN/m³)',
    'tx': 'slope gradient tanθ', 'ty': 'd_max/Δx',
    'j0': 'J = 0 (still water)', 'j1': 'J = tanθ (uniform seepage)', 'face': 'dam faces\nof the example',
    'guide': 'guideline 0.3',
    'no': 'base (10 m grid): no chain', 'yes': 'g5 (5 m grid): chains',
    'd_note': 'The boundary is d_max/Δx = tanφ_s − tanθ − (γ_w/γ\')J. At the face gradient 0.13 it is 0.57 (J = 0) and '
              '0.44 (J = tanθ), between the 0.3 (no chain) and 0.6 (chains) seen in the computations. When refining the '
              'grid, reduce d_max too and keep it to about 0.3 Δx.',
    'foot': 'd = min(s_d,\u00a0d_max) is both the judged depth and the fluidised depth; the default (0) is the whole layer. '
            'The rest of the layer is judged again after the fluidised sediment has flowed away (with f_slide_noflow = 1, '
            'once the sediment on it is below half of d). Curves: the formula; points: computations of examples/debris_dam '
            '(the table on its first-half page).',
 },
}


def fs(sat, d):
    """Safety factor of a layer s_d = SD saturated from the bottom to sat*SD, judged over the top d (c' = 0)."""
    hwj = np.maximum(0.0, sat * SD - (SD - d))
    return (1.0 - GW_ * hwj / (GT * d)) * TANP / TANT


def fs_cross(d):
    """Saturation at which F_s = 1."""
    hwj = (1.0 - TANT / TANP) * GT * d / GW_
    return (hwj + SD - d) / SD


def soil_column(ax, xc, top, t, d, label, verdict, col):
    """One soil column (3 m = 240 px) saturated from the bottom, judged over the top d."""
    pm = PM
    w = 120
    xl, xr = xc - w / 2, xc + w / 2
    bot = top + SD * pm
    text(ax, xc, top - 26, label, size=8, ha='center', weight='bold')
    box(ax, xl, top, w, SD * pm, face=SOIL, edge='none', z=2)
    box(ax, xl, bot - HW * pm, w, HW * pm, face=SAT, edge='none', z=3)
    if d < SD:
        box(ax, xl, top + d * pm, w, (SD - d) * pm, face=OUT, edge='none', z=4, alpha=.78)
        text(ax, xc, top + (d + (SD - d) / 2) * pm, t['nj'], size=7.6, color=MUTED, ha='center', va='center')
        line(ax, [(xl - 6, top + d * pm), (xr + 6, top + d * pm)], SED, 1.4, ls=(0, (5, 3)), z=8)
        text(ax, xl + 5, top + d * pm + 4, t['slip'], size=7.4, color=SED, va='top')
        hwj = max(0.0, HW - (SD - d))
        dim(ax, (xr + 14, top + d * pm - hwj * pm), (xr + 14, top + d * pm), None, color=BLUE)
        text(ax, xr + 22, top + d * pm - hwj * pm / 2 - 4, t['hwj'], size=7.4, color=BLUE, va='center')
    else:
        text(ax, xl + 5, bot - 4, t['slip'], size=7.4, color=SED, va='bottom')
        line(ax, [(xl - 6, bot), (xr + 6, bot)], SED, 1.4, ls=(0, (5, 3)), z=8)
        dim(ax, (xr + 14, bot - HW * pm), (xr + 14, bot), None, color=BLUE)
        text(ax, xr + 22, bot - HW * pm / 2, t['hw'] + ' = %.2f m' % HW, size=7.6, color=BLUE, va='center')
    box(ax, xl, top, w, SD * pm, face='none', edge=INK, lw=.9, z=6)
    dim(ax, (xl - 16, top), (xl - 16, top + d * pm), None, color=INK)
    text(ax, xl - 24, top + d * pm / 2, t['d'] + ' = %g m' % d, size=7.6, ha='right', va='center')
    text(ax, xc, bot + 8, verdict.format(float(fs(HW / SD, d))), size=8, ha='center', color=col, weight='bold')


def legend(c, handles, x=0.0, y=-0.2):
    c.legend(handles=handles, loc='upper left', bbox_to_anchor=(x, y), ncol=2, fontsize=7.6, frameon=False,
             handlelength=2.4, columnspacing=1.6)


def panel_a(ax, t):
    panel(ax, 35, 108, t['a'])
    text(ax, 35, 134, t['a2'], size=8, color=MUTED)
    soil_column(ax, 190, 196, t, SD, t['ci'], t['fi'], SED)
    soil_column(ax, 520, 196, t, DMAX, t['cii'], t['fii'], INK)
    block(ax, 35, 436, t['a_note'], 720, size=7.9)


def panel_b(fig, ax, t):
    x0 = 805
    panel(ax, x0, 108, t['b'])
    text(ax, x0, 134, t['b2'], size=8, color=MUTED)
    c = chart(fig, x0 + 62, 166, 420, 196, (0.0, 1.0), (0.6, 1.9), xlabel=t['bx'], ylabel=t['by'])
    s = np.linspace(0.0, 1.0, 401)
    hf, = c.plot(s, fs(s, SD), color=SED, lw=2.0, label=t['full'], zorder=4)
    hh, = c.plot(s, fs(s, DMAX), color=BLUE, lw=2.0, label=t['half'], zorder=5)
    c.axhline(1.0, color=MUTED, lw=.9, ls=(0, (4, 3)), zorder=2)
    c.axvline(HW / SD, color=RULE, lw=1.2, zorder=1)
    c.text(HW / SD - 0.01, 1.84, t['ex'], fontsize=7.4, color=MUTED, ha='right', va='top')
    for d, col, ty in ((SD, SED, 0.82), (DMAX, BLUE, 0.68)):
        sc = fs_cross(d)
        c.plot([sc], [1.0], 'o', ms=6, mfc='white', mec=col, mew=1.5, zorder=6)
        c.annotate(t['cross'].format(sc), xy=(sc, 1.0), xytext=(0.56, ty), fontsize=7.4, color=col, va='center',
                   arrowprops=dict(arrowstyle='-', color=col, lw=.7))
    c.legend(handles=[hf, hh], loc='lower left', bbox_to_anchor=(0.0, 0.0), ncol=1, fontsize=7.6, frameon=False,
             handlelength=2.4, labelspacing=0.35)
    block(ax, x0, 436, t['b_note'], 735, size=7.9)


def panel_c(ax, t, y0):
    panel(ax, 35, y0, t['c'])
    text(ax, 35, y0 + 26, t['c2'], size=8, color=MUTED)
    n, w, x1, top0, sd, slope = 5, 122, 70, y0 + 112, 96, 0.16
    dpx = 64                                          # d_max in px (illustrative)
    tops = [top0 + k * w * slope for k in range(n)]
    for k in range(n):
        xl = x1 + k * w
        tp = tops[k] + (dpx if k == 2 else 0)
        box(ax, xl, tp, w, tops[k] + sd - tp, face=SAT, edge='#7f9fb3', lw=.7, z=3)
    xb = x1 + 2 * w
    box(ax, xb, tops[2], w, dpx, face='none', edge=SED, lw=1.2, z=5, ls=(0, (4, 3)))
    # bedrock under the soil
    pts = [(x1, tops[0] + sd)] + [(x1 + (k + 1) * w, tops[k] + sd) for k in range(n)] + \
          [(x1 + n * w, tops[-1] + sd + 22), (x1, tops[0] + sd + 22)]
    poly(ax, pts, '#d4d1c9', z=2)
    cx = [x1 + (k + 0.5) * w for k in range(n)]
    # the steepened gradient from the upslope neighbour to the fluidised cell
    arrow(ax, [(cx[1], tops[1]), (cx[2], tops[2] + dpx)], ORANGE, lw=1.9, size=10, z=11)
    text(ax, cx[1] + 2, tops[1] - 10, t['steep'], size=8, color=ORANGE, va='bottom', weight='bold')
    # labels: the fluidised layer, d_max, dx, the undisturbed gradient and the neighbour
    text(ax, xb + w + 40, tops[2] - 58, t['gone'], size=7.6, color=SED, va='center')
    line(ax, [(xb + w + 36, tops[2] - 58), (xb + w - 6, tops[2] + 4)], SED, .7, z=11)
    dim(ax, (xb + w - 9, tops[2]), (xb + w - 9, tops[2] + dpx), None)
    text(ax, xb + w - 15, tops[2] + dpx / 2, t['dm'], size=7.6, color=MUTED, ha='right', va='center')
    dim(ax, (cx[3], tops[3] - 22), (cx[4], tops[3] - 22), t['dx'], offset=(0, -11))
    text(ax, cx[0], tops[0] - 8, t['base'], size=7.6, color=MUTED, ha='center', va='bottom')
    text(ax, cx[1], tops[1] + sd + 30, t['nb'], size=7.6, color=INK, ha='center')
    block(ax, 35, y0 + 330, t['c_note'], 720, size=7.9)


def panel_d(fig, ax, t, y0):
    x0 = 805
    panel(ax, x0, y0, t['dd'])
    text(ax, x0, y0 + 26, t['d2'], size=8, color=MUTED)
    c = chart(fig, x0 + 62, y0 + 62, 420, 196, (0.0, 0.45), (0.0, 0.8), xlabel=t['tx'], ylabel=t['ty'])
    tt = np.linspace(0.0, 0.45, 200)
    r0 = TANP - tt
    r1 = TANP - (1.0 + GW_ / GP) * tt
    c.axvspan(FACE[0], FACE[1], color=PANEL, lw=0, zorder=0)
    c.text(FACE[1] + 0.006, 0.02, t['face'], fontsize=7.2, color=MUTED, ha='left', va='bottom', linespacing=1.2)
    h0, = c.plot(tt, r0, color=AQUA, lw=2.0, label=t['j0'], zorder=4)
    h1, = c.plot(tt, r1, color=INK, lw=2.0, label=t['j1'], zorder=4)
    c.axhline(0.3, color=MUTED, lw=.9, ls=(0, (4, 3)), zorder=2)
    c.text(0.235, 0.31, t['guide'], fontsize=7.4, color=MUTED, ha='left', va='bottom')
    tf, tg = 0.13, 0.11                              # steeper dam face of base and of g5
    c.plot([tf], [0.3], 'o', ms=7, mfc='white', mec=INK, mew=1.5, zorder=6)
    c.plot([tg], [0.6], 'o', ms=7, mfc=ORANGE, mec=ORANGE, mew=1.5, zorder=6)
    c.annotate(t['no'], xy=(tf, 0.3), xytext=(0.005, 0.2), fontsize=7.4, color=INK, va='center',
               arrowprops=dict(arrowstyle='-', color=INK, lw=.7))
    c.annotate(t['yes'], xy=(tg, 0.6), xytext=(0.005, 0.765), fontsize=7.4, color=INK, va='center',
               arrowprops=dict(arrowstyle='-', color=ORANGE, lw=.7))
    c.legend(handles=[h0, h1], loc='upper right', bbox_to_anchor=(1.0, 1.0), ncol=1, fontsize=7.6, frameon=False,
             handlelength=2.4, labelspacing=0.35)
    block(ax, x0, y0 + 330, t['d_note'], 735, size=7.9)


def build(lang):
    t = T[lang]
    h = H[lang]
    fig, ax = canvas(h)
    header(ax, t['title'], t['sub'])
    panel_a(ax, t)
    r1, r2 = ROWS[lang]
    line(ax, [(780, 105), (780, r1 - 10)], RULE, .8)
    panel_b(fig, ax, t)
    rule(ax, 35, 1540, r1)
    panel_c(ax, t, r2)
    line(ax, [(780, r2 - 4), (780, h - 70)], RULE, .8)
    panel_d(fig, ax, t, r2)
    rule(ax, 35, 1540, h - 62)
    block(ax, 35, h - 52, t['foot'], 1505, size=7.9, color=MUTED)
    return fig


def draw(lang):
    return run(build, 'massflow_slidedmax', lang,
               'The saturated thickness that enters the slope-stability check when it is limited to the top d_max of the '
               'soil, the safety factor against the saturation for the whole layer and for d_max = 1.5 m, the step left '
               'by fluidising one cell, and the ratio d_max/dx above which a saturated neighbour fails, with computed '
               'cases of examples/debris_dam.')
