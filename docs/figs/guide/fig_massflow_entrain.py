"""Entrainment laws of the debris-flow model: depth dependence, the minimum depth and the momentum (massflow.md §3).

(a) Bed lowering per metre travelled, E/|V|, against the flow depth h_t for f_dbed = 4 (E = delta_e |V|),
    f_dbed = 4 with db_hent (no entrainment where h_t < db_hent) and f_dbed = 5 (E = E_r h_t |V|), the rates of
    src/m_geomorph_debris.f90 evaluated with the values of examples/snow_avalanche (delta_e = 0.05,
    E_r = 0.01 /m, db_hent = 0.3 m). Closed-form curves.
(b) Size of the avalanche over the released volume for snow laid on the whole slope, for three threshold depths
    dd: computed results of examples/snow_avalanche (the table of its README).
(c) Speed on a uniform slope (gradient 0.5) of a 0.5 m sheet that entrains the layer below with delta_e = 0.02
    (mu = 0.2, xi = 1500): the ordinary differential equation of test/avalanche/Check_sheet.py (lines) without
    entrainment, with f_dbmom = 0 and with f_dbmom = 1, and the computed speeds at 8 s of configurations 2 and 3
    (points, the README of test/avalanche).

Generate: python docs/figs/make_guide_figs.py massflow_entrain
"""
import numpy as np
from _geomorph import (canvas, header, panel, rule, chart, run, text, kblock as block, line,
                       INK, MUTED, SED, BLUE, ORANGE, PANEL, RULE)

H = {'ja': 800, 'en': 880}
YC, HC = 196, 262                                   # chart top and height (px)
YN = 588                                            # notes
DELTE, ER, HENT = 0.05, 0.01, 0.3                   # examples/snow_avalanche
AQUA = '#00a888'                                    # with SED and BLUE, passes the CVD checks (dataviz validator)
GROWTH = [(SED, (2.5, 2.9, 14.6)), (AQUA, (2.5, 2.5, 2.5)), (BLUE, (2.3, 2.4, 2.4))]    # its README table
# test/avalanche configurations 2 and 3 (Check_sheet.py): slope, release depth, layer, mu, xi, delta_e, end time
S, D0, LAYER, MU, XI, DE2, TEND, G = 0.5, 0.5, 3.0, 0.2, 1500.0, 0.02, 8.0, 9.8
U8 = {False: 14.260, True: 9.309}                   # computed speeds at 8 s (README of test/avalanche)

T = {
 'ja': {
    'title': '連行則(f_dbed = 4・5)  |  流動深による違い・連行する流動深の下限・取り込んだ質量の運動量',
    'sub': '(a) は src/m_geomorph_debris.f90 の連行の速さを例題 snow_avalanche の値で評価した曲線。(b) は同じ例題の'
           '計算結果。(c) は test/avalanche の常微分方程式の解(線)と計算結果(点)。',
    'a': '(a) 流動深と連行の速さ', 'a2': '1 m 進む間に削る深さ(連行できる層 s_d の範囲で)',
    'ax': '流動深 h_t (m)', 'ay': '1 m 進む間に削る深さ E/|V| (m)',
    'l4': 'f_dbed = 4: E = δe |V|(δe = 0.05)',
    'lt': 'f_dbed = 4 + db_hent = 0.3 m(h_t < 0.3 m で 0)',
    'l5': 'f_dbed = 5: E = E_r h_t |V|(E_r = 0.01 /m)',
    'thin': '流れの縁の\n薄い流れ',
    'p5': 'h_t = 5 m で\nδe = 0.05 と同じ',
    'p01': 'h_t = 0.1 m では\nその 1/50',
    'a_note': 'f_dbed = 4 は、流れが触れた層を流動深によらず同じ速さで削る(δe = 0.05 なら 20 m 進む間に 1 m)。'
              'f_dbed = 5 は流動深に比例し、薄い流れはほとんど削らない。db_hent は流動深だけで切る独自の簡略化で'
              '(雪の降伏応力 τc を流動深に直した τc/(ρgμ\u00a0cos\u00a0θ) が目安)、応力そのものは比べない。',
    'b': '(b) 全面に雪を置いた計算の雪崩の大きさ', 'b2': '(発生量 + 連行量)/ 発生量。例題 snow_avalanche',
    'bx': '移動限界水深 dd', 'by': '雪崩の大きさ(発生量の何倍か)',
    'dd': ['1 mm', '0.1 mm', '0.01 mm'],
    'g4': 'f_dbed = 4、下限なし(allsnow)', 'gt': 'f_dbed = 4、db_hent = 0.3 m(allsnow_t)',
    'g5': 'f_dbed = 5、E_r = 0.01 /m(allsnow_h)',
    'b_note': '下限なしでは、流れの縁から隣のセルへ出た薄い流れが雪を取り込んで厚い流れになり、取り込む範囲が横へ'
              '広がる。広がりを止めるのは数値の閾値 dd(地表水が dd を切ったセルの土砂はその場で固定される)なので、'
              '取り込む量が dd で決まる(0.01 mm では山の全幅へ広がる)。下限か Hungr の則なら dd によらない。',
    'c': '(c) 取り込んだ質量の運動量(f_dbmom)', 'c2': '勾配 0.5 の斜面で厚さ 0.5 m が動き出し、δe = 0.02 で取り込む',
    'cx': '時間 (s)', 'cy': '流速 u(水平。m/s)',
    'c3': 'f_dbmom = 1: 1 ステップで V ← V m/(m + Δm)(m = h + (1 + s) h_s)',
    'm0': 'f_dbmom = 0(既定。右の数字は 8 秒の解)', 'm1': 'f_dbmom = 1', 'none': '連行なし(参考)',
    'pt': '計算 {:.2f}',
    'c_note': '線は常微分方程式の解(μ = 0.2、ξ = 1500 m/s²)、点は計算(test/avalanche の構成 2・3)。0 では取り込んだ'
              '雪がその場の流れの速さで加わり、厚くなった流れは乱流項が減るので、取り込まない流れより速い。1 は静止して'
              'いた質量を流速まで加速する分を引く(−V E/h_t。速度比例連行では Voellmy の乱流項と同じ形)。',
    'foot': 'どの則も、連行するのは濃度 C ≥ c_min のセルだけで、連行できる層は土層厚 s_d まで、堆積は f_dbstop が担う。'
            'f_dbed = 4 で f_dbed = 5 に近い連行量を与えるなら、δe\u00a0≈\u00a0E_r\u00a0×(代表の流動深)が目安。',
 },
 'en': {
    'title': 'Entrainment laws (f_dbed = 4, 5)  |  Flow depth, the minimum depth db_hent, momentum of the entrained mass',
    'sub': '(a) rates of src/m_geomorph_debris.f90 with the values of examples/snow_avalanche; (b) results of that '
           'example; (c) ODE (lines) and results (points) of test/avalanche.',
    'a': '(a) Flow depth and the speed of entrainment', 'a2': 'Depth eroded per metre travelled (within the layer s_d)',
    'ax': 'flow depth h_t (m)', 'ay': 'eroded per metre travelled, E/|V| (m)',
    'l4': 'f_dbed = 4: E = δe |V| (δe = 0.05)',
    'lt': 'f_dbed = 4 + db_hent = 0.3 m (0 where h_t < 0.3 m)',
    'l5': 'f_dbed = 5: E = E_r h_t |V| (E_r = 0.01 /m)',
    'thin': 'thin flow\nat the margins',
    'p5': 'at h_t = 5 m, the same\nas δe = 0.05',
    'p01': 'at h_t = 0.1 m,\n1/50 of it',
    'a_note': 'f_dbed = 4 erodes the layer the flow touches at the same speed at any depth (δe = 0.05: 1 m per 20 m '
              'travelled). f_dbed = 5 is proportional to the depth, so thin flow erodes very little. db_hent is '
              'ENCflow\'s simplification that cuts by depth alone (guide: the yield stress of snow as a depth, '
              'τc/(ρgμ\u00a0cos\u00a0θ)); stresses are not compared.',
    'b': '(b) Avalanche size, snow on the whole slope', 'b2': '(release + entrained) / release. '
                                                             'examples/snow_avalanche',
    'bx': 'threshold depth dd', 'by': 'avalanche size (× release)',
    'dd': ['1 mm', '0.1 mm', '0.01 mm'],
    'g4': 'f_dbed = 4, no minimum (allsnow)', 'gt': 'f_dbed = 4, db_hent = 0.3 m (allsnow_t)',
    'g5': 'f_dbed = 5, E_r = 0.01 /m (allsnow_h)',
    'b_note': 'Without a minimum, thin flow leaving the margin entrains the snow of the next cell and thickens, so '
              'the entrained area widens sideways. Only the numerical threshold dd stops it (sediment of a cell whose '
              'surface water falls below dd is fixed there), so dd sets the volume (at 0.01 mm it spreads over the '
              'whole mountain). With the minimum or Hungr\'s law, dd does not matter.',
    'c': '(c) Momentum of the entrained mass (f_dbmom)', 'c2': '0.5 m sheet on a gradient of 0.5, entraining with '
                                                               'δe = 0.02',
    'cx': 'time (s)', 'cy': 'speed u (horizontal, m/s)',
    'c3': 'f_dbmom = 1: V ← V m/(m + Δm) in one step (m = h + (1 + s) h_s)',
    'm0': 'f_dbmom = 0 (default; right: ODE at 8 s)', 'm1': 'f_dbmom = 1',
    'none': 'no entrainment (for reference)',
    'pt': 'computed {:.2f}',
    'c_note': 'Lines: the ODE (μ = 0.2, ξ = 1500 m/s²); points: computed (configurations 2 and 3 of test/avalanche). '
              'With 0 the entrained snow joins at the speed of the flow, and the thicker flow has a smaller turbulent '
              'term, so it outruns flow that entrains nothing. 1 subtracts the momentum needed to accelerate the mass '
              'at rest (−V E/h_t; for velocity-proportional entrainment the form of the Voellmy turbulent term).',
    'foot': 'With every law, only cells with C ≥ c_min entrain, the entrainable layer is the soil depth s_d, and '
            'f_dbstop handles deposition. For f_dbed = 4 to entrain about as much as f_dbed = 5, take '
            'δe\u00a0≈\u00a0E_r\u00a0×\u00a0(a representative flow depth).',
 },
}


def sheet_ode(law, mom, dt=1.0e-3):
    """Speed u(t) of test/avalanche/Check_sheet.py: law 4 = velocity-proportional, 0 = no entrainment."""
    c2 = 1.0 / (1.0 + S * S)
    n = int(round(TEND / dt))
    u, h, ent = 0.0, D0, 0.0
    ts, us = [0.0], [0.0]
    for k in range(n):
        e = DE2 * u if (law == 4 and ent < LAYER) else 0.0
        a = G * c2 * (S - MU) - G * u * u / (XI * h * c2) - (u * e / h if mom else 0.0)
        u += a * dt
        h += e * dt
        ent += e * dt
        ts.append((k + 1) * dt)
        us.append(u)
    return np.array(ts), np.array(us)


def legend(c, handles, y=-0.2, x=-0.2):
    c.legend(handles=handles, loc='upper left', bbox_to_anchor=(x, y), ncol=1, fontsize=7.6, frameon=False,
             handlelength=2.4, labelspacing=0.35)


def panel_a(fig, ax, t):
    panel(ax, 35, 108, t['a'])
    text(ax, 35, 136, t['a2'], size=8, color=MUTED)
    c = chart(fig, 105, YC, 395, HC, (0.01, 10.0), (-0.002, 0.07), xlabel=t['ax'], ylabel=t['ay'])
    c.set_xscale('log')
    c.set_xticks([0.01, 0.1, 1, 10])
    c.set_xticklabels(['0.01', '0.1', '1', '10'])
    c.axvspan(0.01, HENT, color=PANEL, lw=0, zorder=0)
    c.text(0.013, 0.067, t['thin'], fontsize=7.4, color=MUTED, va='top', linespacing=1.3)
    h4, = c.plot([0.01, 10.0], [DELTE, DELTE], color=SED, lw=2.0, label=t['l4'], zorder=3)
    ht, = c.plot([0.01, HENT, HENT, 10.0], [0.0, 0.0, DELTE, DELTE], color=AQUA, lw=2.0, ls=(0, (4, 3)),
                 label=t['lt'], zorder=4)
    hh = np.logspace(-2, 1, 300)
    h5, = c.plot(hh, ER * hh, color=BLUE, lw=2.0, label=t['l5'], zorder=5)
    c.plot([5.0, 0.1], [ER * 5.0, ER * 0.1], 'o', color=BLUE, ms=4.5, zorder=6)
    c.annotate(t['p5'], xy=(5.0, ER * 5.0), xytext=(0.36, 0.062), fontsize=7.4, color=BLUE, va='center',
               arrowprops=dict(arrowstyle='-|>', color=BLUE, lw=.8))
    c.annotate(t['p01'], xy=(0.1, ER * 0.1), xytext=(0.013, 0.03), fontsize=7.4, color=BLUE, va='center',
               arrowprops=dict(arrowstyle='-|>', color=BLUE, lw=.8))
    legend(c, [h4, ht, h5])
    block(ax, 35, YN, t['a_note'], 470, size=7.9)


def panel_b(fig, ax, t):
    x0 = 545
    panel(ax, x0, 108, t['b'])
    text(ax, x0, 136, t['b2'], size=8, color=MUTED)
    c = chart(fig, x0 + 70, YC, 400, HC, (-0.5, 2.5), (0, 16.5), xlabel=t['bx'], ylabel=t['by'])
    c.set_xticks([0, 1, 2])
    c.set_xticklabels(t['dd'])
    hs = []
    for k, ((col, vals), lab) in enumerate(zip(GROWTH, (t['g4'], t['gt'], t['g5']))):
        xs = np.arange(3) + (k - 1) * 0.26
        bars = c.bar(xs, vals, width=0.22, color=col, edgecolor='white', linewidth=1.0, label=lab, zorder=3)
        hs.append(bars)
        for x, v in zip(xs, vals):
            c.text(x, v + 0.25, '%g' % v, fontsize=7.2, color=INK, ha='center', va='bottom', zorder=4)
    legend(c, hs, x=-0.17)
    block(ax, x0, YN, t['b_note'], 480, size=7.9)


def panel_c(fig, ax, t):
    x0 = 1065
    panel(ax, x0, 108, t['c'])
    text(ax, x0, 136, t['c2'], size=8, color=MUTED)
    text(ax, x0, 158, t['c3'], size=8, color=INK)
    c = chart(fig, x0 + 60, YC, 330, HC, (0, 8.0), (0, 16.5), xlabel=t['cx'], ylabel=t['cy'])
    tn, un = sheet_ode(0, False)
    t0, u0 = sheet_ode(4, False)
    t1, u1 = sheet_ode(4, True)
    k = slice(None, None, 10)                       # every 10th step (dt = 1 ms) is enough to draw
    h0, = c.plot(t0[k], u0[k], color=ORANGE, lw=2.0, zorder=4, label=t['m0'])
    hn, = c.plot(tn[k], un[k], color=MUTED, lw=1.5, ls='--', zorder=3, label=t['none'])
    h1, = c.plot(t1[k], u1[k], color=INK, lw=2.0, zorder=4, label=t['m1'])
    for uu, col in ((u0[-1], ORANGE), (un[-1], MUTED), (u1[-1], INK)):
        c.text(8.25, uu, '%.2f' % uu, fontsize=7.4, color=col, va='center', ha='left', clip_on=False)
    for mom, col, ty in ((False, ORANGE, 15.6), (True, INK, 5.6)):
        v = U8[mom]
        c.plot([8.0], [v], 'o', ms=6, mfc='white', mec=col, mew=1.4, zorder=6, clip_on=False)
        c.annotate(t['pt'].format(v), xy=(8.0, v), xytext=(5.0, ty), fontsize=7.2,
                   color=col, va='center', arrowprops=dict(arrowstyle='-', color=col, lw=.7))
    legend(c, [h0, hn, h1], x=-0.19)
    block(ax, x0, YN, t['c_note'], 475, size=7.9)


def build(lang):
    t = T[lang]
    h = H[lang]
    fig, ax = canvas(h)
    header(ax, t['title'], t['sub'])
    panel_a(fig, ax, t)
    line(ax, [(527, 105), (527, h - 70)], RULE, .8)
    panel_b(fig, ax, t)
    line(ax, [(1047, 105), (1047, h - 70)], RULE, .8)
    panel_c(fig, ax, t)
    rule(ax, 35, 1540, h - 62)
    block(ax, 35, h - 52, t['foot'], 1505, size=7.9, color=MUTED)
    return fig


def draw(lang):
    return run(build, 'massflow_entrain', lang,
               'Depth eroded per metre travelled against the flow depth for the entrainment laws f_dbed = 4 and 5 and '
               'the minimum depth db_hent; the size of the avalanche for three threshold depths in examples/snow_avalanche; '
               'the speed on a uniform slope with and without the momentum of the entrained mass (ordinary differential '
               'equation and computed points of test/avalanche).')
