"""Effective shear of Ashida and Michiue (f_taupart = 2) read as a Manning n (sediment.md §3).

The factor on the bed-load rate is (u*e/u*)^3 with (u*e/u*)^2 = h^(1/3) / (g n^2 D^2) and
D = 6.0 + 5.75 log10{h / (d (1 + 2 tau*))} (equation (11) of Ashida and Michiue 1972; taueff_fac of
src/m_geomorph.f90). Writing n_e = h^(1/6) / (sqrt(g) D) turns it into min(1, (n_e/n)^3): n_e is the
resistance of equation (11) read as a Manning n. This reading is ENCflow's rewriting for explanation,
not a symbol of the original paper.
(a) n_e against the depth h for four grain sizes at tau* = 0.1, with n = 0.025 and 0.035, and the
    worked point of examples/joganji_flume (h = 3 cm, d = 2 mm: n_e = 0.0145, n / n_e = 2.4).
(b) The factor against n / n_e: 1 up to n = n_e (the cap: flat bed, Upper Regime), then (n_e/n)^3;
    1/8 at n = 2 n_e, 0.07 at the worked point. D <= 0 also gives 1.
Closed-form curves for illustrative values; not solver output.

Generate: python docs/figs/make_guide_figs.py sediment_taupart
"""
import numpy as np
from _geomorph import (canvas, header, panel, rule, chart, run, text, block, line,
                       INK, MUTED, RULE, SED, GREEN, BLUE, ORANGE, PANEL)

H = {'ja': 700, 'en': 730}
G = 9.8
TAU = 0.1
SIZES = [(5e-4, '#d9a066'), (2e-3, '#bb7a40'), (1e-2, '#94501f'), (5e-2, '#5e2f10')]
NLINES = [0.025, 0.035]
HW, DW = 0.03, 2e-3                                # worked point (examples/joganji_flume)
NW = 0.035

T = {
 'ja': {
    'title': '有効掃流力(f_taupart = 2)の比  |  式 (11) の抵抗を Manning の n に読み替える',
    'sub': 'ENCflow による式 (11) の書き換え(Manning の n として読む)。taueff_fac と同じ式を説明用の値で評価した'
           '曲線で、計算結果ではない。',
    'a': '(a) 式 (11) の抵抗を Manning の n にした値 n_e(τ* = 0.1)',
    'ax': '水深 h (m)', 'ay': r'$n_e$ (s m$^{-1/3}$)',
    'lab': 'd = {}',
    'n': 'n = {}',
    'pt': 'h = 3 cm、d = 2 mm: n_e ≈ 0.0145\n(n = 0.035 なら n / n_e ≈ 2.4)',
    'a_note': 'u* をマニングの閉じ(u*² = g n² U² / h^(1/3))で求めるので (u*e/u*)² = (n_e/n)² となり、比は与えた n と '
              'n_e の比だけで決まる。n_e は粒径と水深で決まり、粗い粒径・浅い水深ほど大きい。τ* が大きいほど相当粗度 '
              'd(1 + 2τ*) が増えて n_e はわずかに大きい(例の点で τ* = 0.2 なら 0.0149)。',
    'b': '(b) 流砂量に掛ける比 (u*e/u*)³',
    'bx': '与えた n と n_e の比 n / n_e', 'by': '流砂量に掛ける比',
    'cap': '頭打ち\n比 = 1\n\nn ≤ n_e:\n形状抵抗の\nない平坦な床\n(Upper Regime。\n式 (38) の\nu*e = u*)',
    'half': 'n = 2 n_e で 1/8',
    'jog': 'joganji_flume の例の点: 0.07\n(本文の試算は 0.05〜0.15 倍)',
    'grav': '礫床の試算: 0.4〜0.65 倍',
    'sand': '砂床の試算(例題 meander・delta):\n0.1〜0.25 倍',
    'b_note': '比は n/n_e の 3 乗で減る。閾値の 2 つの因子(τ*c/τ*、u*c/u*)は全掃流力のままで、この比とは別に掛かる。'
              '水深が相当粗度の約 0.09 倍より浅く D ≤ 0 になる所も比 1。',
    'foot': 'n_e は説明のための読み替えで、原典の記号ではない。混合粒径では d に交換層の平均粒径 d_m を使う。河床波の形態と'
            '抵抗そのものは予測しない(n は与件で、n と n_e の差を形状抵抗とみなす)。',
 },
 'en': {
    'title': 'Factor of the effective shear (f_taupart = 2)  |  The resistance of equation (11) read as a Manning n',
    'sub': 'ENCflow\'s rewriting of equation (11) (read as a Manning n). Curves of the same formula as taueff_fac for '
           'illustrative values; not computed results.',
    'a': '(a) The resistance of equation (11) as a Manning n: n_e (τ* = 0.1)',
    'ax': 'depth h (m)', 'ay': r'$n_e$ (s m$^{-1/3}$)',
    'lab': 'd = {}',
    'n': 'n = {}',
    'pt': 'h = 3 cm, d = 2 mm: n_e ≈ 0.0145\n(with n = 0.035, n / n_e ≈ 2.4)',
    'a_note': 'u* comes from the Manning closure (u*² = g n² U² / h^(1/3)), so (u*e/u*)² = (n_e/n)²: the factor depends '
              'only on the ratio of the given n to n_e. n_e is set by the grain size and the depth, and is larger for '
              'coarser grains and shallower flow. A larger τ* raises the equivalent roughness d(1 + 2τ*) and n_e '
              'slightly (0.0149 at the worked point with τ* = 0.2).',
    'b': '(b) Factor on the bed-load rate (u*e/u*)³',
    'bx': 'ratio of the given n to n_e: n / n_e', 'by': 'factor on the bed-load rate',
    'cap': 'cap\nfactor = 1\n\nn ≤ n_e:\nflat bed\nwithout form\nresistance\n(Upper Regime,\nu*e = u* of\nequation (38))',
    'half': '1/8 at n = 2 n_e',
    'jog': 'worked point of joganji_flume: 0.07\n(estimate in the text: 0.05–0.15)',
    'grav': 'estimate for gravel beds: 0.4–0.65',
    'sand': 'estimate for sand beds\n(examples meander, delta): 0.1–0.25',
    'b_note': 'The factor falls with the cube of n/n_e. The two threshold factors (τ*c/τ*, u*c/u*) keep the total '
              'shear and multiply separately. Where the depth is below about 0.09 times the equivalent roughness, '
              'D ≤ 0 and the factor is also 1.',
    'foot': 'n_e is a reading for explanation, not a symbol of the original paper. Mixed grain sizes use the mean '
            'size d_m of the exchange layer for d. Bed forms and their resistance are not predicted (n is given; '
            'the difference between n and n_e is taken as form resistance).',
 },
}


def ne(h, d, tau=TAU):
    """Equation (11) read as a Manning n; NaN where D <= 0."""
    D = 6.0 + 5.75 * np.log10(h / (d * (1.0 + 2.0 * tau)))
    return np.where(D > 0, h ** (1.0 / 6.0) / (np.sqrt(G) * np.where(D > 0, D, 1.0)), np.nan)


def fmt_d(d):
    return '%g mm' % (d * 1e3) if d < 1e-2 else '%g cm' % (d * 1e2)


def panel_a(fig, ax, t):
    panel(ax, 35, 108, t['a'])
    text(ax, 40, 142, r'$n_e = \frac{h^{1/6}}{\sqrt{g}\,D},\qquad '
                      r'D = 6.0 + 5.75\,\log_{10}\frac{h}{d\,(1+2\tau_*)}$', size=10.5)
    c = chart(fig, 110, 206, 590, 290, (0.01, 10), (0.0, 0.06), xlabel=t['ax'], ylabel=t['ay'])
    c.set_xscale('log')
    h = np.logspace(-2, 1, 400)
    for d, col in SIZES:
        c.plot(h, ne(h, d), color=col, lw=1.9, label=t['lab'].format(fmt_d(d)))
    for n in NLINES:
        c.axhline(n, color=MUTED, lw=.9, ls='--', zorder=1)
        c.text(10 ** 1.03, n, t['n'].format(n), fontsize=7.4, color=MUTED, va='center', ha='left', clip_on=False)
    nw = float(ne(np.array([HW]), DW)[0])
    c.plot([HW], [nw], 'o', color=ORANGE, ms=5.5, zorder=6)
    c.annotate(t['pt'], xy=(HW, nw), xytext=(0.075, 0.0055), fontsize=7.4, color=ORANGE, va='center',
               arrowprops=dict(arrowstyle='-|>', color=ORANGE, lw=.8))
    c.legend(loc='upper right', fontsize=7.4, frameon=False, labelspacing=0.3, handlelength=1.8)
    block(ax, 35, 562, t['a_note'], 735, size=7.8)
    return nw


def panel_b(fig, ax, t, nw):
    x0 = 805
    panel(ax, x0, 108, t['b'])
    text(ax, x0 + 5, 142, r'$\left(\frac{u_{*e}}{u_*}\right)^{3} = \min\left(1,\ \left(\frac{n_e}{n}\right)^{3}\right)$',
         size=10.5)
    c = chart(fig, 880, 206, 600, 290, (0.0, 4.0), (0.0, 1.08), xlabel=t['bx'], ylabel=t['by'])
    c.axvspan(0.0, 1.0, color=PANEL, lw=0, zorder=0)
    c.text(0.5, 0.52, t['cap'], fontsize=7.2, color=MUTED, ha='center', va='center', linespacing=1.3)
    x = np.linspace(0.0, 4.0, 801)
    f = np.where(x <= 1.0, 1.0, np.maximum(x, 1.0) ** -3.0)
    # ranges quoted in the text (equal-flow estimates), as thick segments under the curve
    for lo, hi, col in [(0.4, 0.65, GREEN), (0.10, 0.25, BLUE)]:
        xs = np.linspace(hi ** (-1 / 3), lo ** (-1 / 3), 60)
        c.plot(xs, xs ** -3.0, color=col, lw=7, alpha=.35, solid_capstyle='butt', zorder=2)
    c.plot(x, f, color=SED, lw=2.0, zorder=4)
    c.annotate(t['grav'], xy=(1.25, 1.25 ** -3), xytext=(1.55, 0.74), fontsize=7.4, color=GREEN, va='center',
               arrowprops=dict(arrowstyle='-', color=GREEN, lw=.8))
    c.annotate(t['sand'], xy=(1.85, 1.85 ** -3), xytext=(1.95, 0.45), fontsize=7.4, color=BLUE, va='center',
               arrowprops=dict(arrowstyle='-', color=BLUE, lw=.8))
    c.plot([1.0, 2.0], [1.0, 0.125], 'o', color=SED, ms=4.5, zorder=6)
    c.annotate(t['half'], xy=(2.0, 0.125), xytext=(1.12, 0.07), fontsize=7.4, color=INK, va='center',
               arrowprops=dict(arrowstyle='-|>', color=MUTED, lw=.8))
    rw = NW / nw
    c.plot([rw], [rw ** -3], 'o', color=ORANGE, ms=5.5, zorder=6)
    c.annotate(t['jog'], xy=(rw, rw ** -3), xytext=(2.65, 0.22), fontsize=7.4, color=ORANGE, va='center',
               arrowprops=dict(arrowstyle='-|>', color=ORANGE, lw=.8))
    block(ax, x0, 562, t['b_note'], 735, size=7.8)


def build(lang):
    t = T[lang]
    h = H[lang]
    fig, ax = canvas(h)
    header(ax, t['title'], t['sub'])
    nw = panel_a(fig, ax, t)
    panel_b(fig, ax, t, nw)
    line(ax, [(787, 105), (787, h - 70)], RULE, .8)
    rule(ax, 35, 1540, h - 58)
    block(ax, 35, h - 48, t['foot'], 1505, size=7.8, color=MUTED)
    return fig


def draw(lang):
    return run(build, 'sediment_taupart', lang,
               'Resistance of equation (11) of Ashida and Michiue read as a Manning n (n_e) against depth for four '
               'grain sizes, and the factor min(1, (n_e/n)^3) on the bed-load rate against n / n_e, with the worked '
               'point of examples/joganji_flume. Closed-form curves for illustrative values; not solver output.')
