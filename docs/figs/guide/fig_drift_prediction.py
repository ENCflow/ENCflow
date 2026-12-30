"""漂流物の行き先の解説(docs/users_guide/drift_prediction.md)の図。

Regenerate only this page with make_guide_figs.py drift_prediction.
`python3 fig_drift_prediction.py` prints the estimates quoted in the page.

図 1(drift_spread): 横の広がりが何で決まるか。(a) 流れの乱れのように毎回変わる揺れでは、広がりは進んだ距離の平方根で
増える(乱数の模擬。12 個)。(b) 向き・大きさ・床の凹凸のように、物ごとの違いがずっと続くと、距離に比例して増える
(模擬。12 個)。(c) 大きさの比べ: 流速 2 m/s・水深 5 m・粗度係数 0.025 の流れで、拡散係数 K = c u* h の広がり
√(2 K X / U) と、扇形の半分の角度を標準偏差の 2 倍とみなした広がり X tan(角度) / 2。ENCflow の計算結果は使わない。
"""
import math
import numpy as np
from _schematic import drawing_style
from _terms import canvas, plot_axes, export, text, block, INK, MUTED, RULE, BLUE, ORANGE

U, DEPTH, ROUGH = 2.0, 5.0, 0.025                              # 例の流れ: 流速 m/s、水深 m、Manning の粗度係数
USTAR = ROUGH * math.sqrt(9.8) * U / DEPTH ** (1.0 / 6.0)      # 摩擦速度 m/s
COEFS = (0.03, 0.2, 2.0)                                       # K / (u* h)
ANGLES = (4.0, 22.5)                                           # 扇形の半分の角度(度)


def by_eddies(c, x):
    return np.sqrt(2.0 * c * USTAR * DEPTH * x / U)


def by_angle(a, x):
    return 0.5 * np.tan(np.radians(a)) * x


T = {'ja': {
 'title': '横の広がりを決めるもの: 毎回変わる揺れと、ずっと続く違い',
 'sub': '同じ所から流れ出した漂流物を、上から見た図(a・b。乱数の模擬)と、広がりの大きさの比べ(c。試算)。流れは左から右。',
 'a': '(a) 毎回変わる揺れ(流れの乱れ)', 'a2': '広がりは、距離の平方根で増える',
 'b': '(b) ずっと続く違い(向き・大きさ・床の凹凸)', 'b2': '広がりは、距離に比例して増える',
 'c': '(c) 流速 2 m/s・水深 5 m の流れでの大きさ',
 'x': '進んだ距離 (m)', 'y': '横の広がり(標準偏差。m)', 'start': '出発点',
 'k': '揺れ: K = {} u*h', 'g': '違い: ±{:g}° の扇形',
}, 'en': {
 'title': 'What sets the lateral spread: shaking that changes every moment, and differences that last',
 'sub': 'Drifting objects released from one point, seen from above (a, b: random simulation), and the size of the spread (c: estimate). Flow from left to right.',
 'a': '(a) Shaking that changes every moment (turbulence)', 'a2': 'The spread grows with the square root of the distance',
 'b': '(b) Differences that last (heading, size, uneven bed)', 'b2': 'The spread grows in proportion to the distance',
 'c': '(c) Size in a flow of 2 m/s and 5 m depth',
 'x': 'Distance travelled (m)', 'y': 'Lateral spread (standard deviation, m)', 'start': 'start',
 'k': 'shaking: K = {} u*h', 'g': 'lasting: ±{:g}° fan',
}}


def draw(lang):
    with drawing_style():
        return spread(lang)


def spread(lang):
    s = T[lang]
    fig, ax = canvas(690, 1500)
    text(ax, 30, 18, s['title'], 13, weight='bold')
    text(ax, 30, 52, s['sub'], 9, color=MUTED)
    rng = np.random.RandomState(3)
    x = np.linspace(0.0, 1.0, 61)
    walk = np.vstack([np.zeros(12), np.cumsum(rng.normal(size=(60, 12)), axis=0)]) * 0.16 / math.sqrt(60)
    fan = np.outer(x, np.linspace(-0.40, 0.40, 12) + rng.uniform(-0.03, 0.03, 12))
    for y0, key, tracks, color, edge in ((100, 'a', walk, BLUE, 0.32 * np.sqrt(x)), (385, 'b', fan, ORANGE, 0.43 * x)):
        text(ax, 30, y0, s[key], 10.5, weight='bold')
        text(ax, 30, y0 + 27, s[key + '2'], 9.5, color=MUTED)
        p = plot_axes(fig, 60, y0 + 58, 560, 190)
        p.fill_between(x, -edge, edge, color=color, alpha=0.13, lw=0)
        p.plot(x, tracks, color=color, lw=1.0)
        p.plot([0], [0], 'o', color=INK, ms=6, zorder=9)
        p.set(xlim=(-0.02, 1.02), ylim=(-0.5, 0.5)); p.axis('off')
        text(ax, 40, y0 + 172, s['start'], 9, color=INK)
    text(ax, 700, 100, s['c'], 10.5, weight='bold')
    p = plot_axes(fig, 790, 150, 430, 450)
    d = np.logspace(1, math.log10(3000), 60)
    names = []
    for c, w in zip(COEFS, (1.4, 2.0, 2.6)):
        p.plot(d, by_eddies(c, d), color=BLUE, lw=w); names.append((by_eddies(c, d[-1]), s['k'].format(c), BLUE))
    for a, w in zip(ANGLES, (2.0, 2.6)):
        p.plot(d, by_angle(a, d), color=ORANGE, lw=w, ls=(0, (6, 2))); names.append((by_angle(a, d[-1]), s['g'].format(a), ORANGE))
    p.set(xscale='log', yscale='log', xlim=(10, 3000), ylim=(0.3, 1000))
    p.set_xticks([10, 100, 1000]); p.set_xticklabels(['10', '100', '1,000'])
    p.set_yticks([1, 10, 100, 1000]); p.set_yticklabels(['1', '10', '100', '1,000'])
    p.minorticks_off(); p.grid(color=RULE, lw=0.6); p.set_axisbelow(True)
    p.set_xlabel(s['x'], fontsize=9.5); p.set_ylabel(s['y'], fontsize=9.5)
    for v, name, color in names:
        yy = 150 + 450 * (1.0 - math.log10(v / 0.3) / math.log10(1000 / 0.3))
        block(ax, 1238, yy - 10, name, 258, 9.2, color=INK)
        ax.plot([1222, 1229], [yy, yy], color=color, lw=2.4, zorder=8)
    return export(fig, 'drift_spread', lang)


if __name__ == '__main__':
    print('u* = %.3f m/s, u* h = %.3f m2/s' % (USTAR, USTAR * DEPTH))
    for q in (100.0, 500.0, 1000.0, 2000.0):
        print('X = %5.0f m' % q, '  '.join('K=%gu*h: %.1f m' % (c, by_eddies(c, q)) for c in COEFS), '  '.join('%g deg: %.0f m' % (a, by_angle(a, q)) for a in ANGLES))
    for c in COEFS:
        print('c = %g equals the 4-degree fan at X = %.0f m' % (c, 2 * c * USTAR * DEPTH / U / (0.5 * math.tan(math.radians(4.0))) ** 2))
