"""Trees washed out and overturned: the moment on one tree, and the criterion in the
plane of scour and moment. Regenerate only this page with make_guide_figs.py vegloss.
"""
from _terms import *
from _schematic import curve

T = {'ja': {'a': '(a) 木 1 本に働く力と、地盤の低下', 'b': '(b) 失われる条件',
            'surf': '水面', 'u': '木に当たる流速 $U_v$', 'force': '層ごとの抗力', 'arm': '腕の長さ(根元からの高さ)',
            'mom': '根元のモーメント $M$', 'crown': '樹冠の層 $(C_D a)_2$', 'trunk': '幹の層 $(C_D a)_1$',
            'zref': '計算の始めの地盤 $z_{ref}$', 'znow': 'いまの地盤 $z$', 'dz': r'$\Delta z$', 'droot': r'根の深さ $D_{root}$',
            'xb': r'掘れた深さ $\Delta z / D_{root}$', 'yb': r'モーメント $M / M_c$',
            'stand': '木は立っている', 'over': '倒伏', 'wash': '侵食による流出',
            'lim': '残っている根の強さ\n' + r'$1 - \Delta z / D_{root}$',
            'p1': '流れの力だけで倒れる', 'p2': '掘れて弱った後に\n倒れる',
            'note': '(a) 抗力は層ごとの $C_D a$ と、木に当たる流速から求め、根元からの高さを腕にして足す。水面より上の部分には'
                    '働かない。(b) 掘れた深さとモーメントの組が、線の上か右に出たセルの木は、すべて失われる。掘れるほど、小さい'
                    'モーメントで倒れる。線が直線であることは ENCflow の仮定。'},
     'en': {'a': '(a) Force on one tree and the lowering of the ground', 'b': '(b) When the trees are lost',
            'surf': 'water surface', 'u': 'speed that meets the tree $U_v$', 'force': 'drag of each layer',
            'arm': 'arm (height above the foot)', 'mom': 'moment at the foot $M$', 'crown': 'crown layer $(C_D a)_2$',
            'trunk': 'trunk layer $(C_D a)_1$', 'zref': 'ground at the start $z_{ref}$', 'znow': 'ground now $z$',
            'dz': r'$\Delta z$', 'droot': r'root depth $D_{root}$',
            'xb': r'scour $\Delta z / D_{root}$', 'yb': r'moment $M / M_c$',
            'stand': 'trees stand', 'over': 'overturned', 'wash': 'washed out by scour',
            'lim': 'remaining root strength\n' + r'$1 - \Delta z / D_{root}$',
            'p1': 'overturned by the flow alone', 'p2': 'overturned after the\nscour weakened it',
            'note': '(a) The drag follows from $C_D a$ of each layer and the speed that meets the tree, and is summed with the '
                    'height above the foot as the arm. It does not act above the water surface. (b) All the trees of a cell '
                    'are lost when the pair of scour and moment leaves the area to the lower left of the line. The deeper '
                    'the scour, the smaller the moment that overturns the trees. The straight line is an assumption of '
                    'ENCflow.'}}


def span(ax, a, b):
    """両端の矢印の寸法線(地盤・水の塗りより手前に置く)"""
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle='<->', mutation_scale=9, color=ORANGE, lw=1.1, shrinkA=0, shrinkB=0,
                                 zorder=9))


def tree(ax, t):
    """(a) 左の図。1 データ単位 = 1 ピクセル、y は下向き"""
    x0, xt, zref, znow, root = 60, 430, 640, 690, 800     # 地盤の左端、木の中心、始めの地盤、いまの地盤、根の下端
    zs, zb = 250, 330                                     # 水面、枝下(層の境)
    rect(ax, x0, zs, 760, znow - zs, WATER, gid='water', zorder=1)
    rect(ax, x0, znow, 760, 170, SOIL, gid='ground', zorder=2)
    line(ax, [(x0, zs), (x0 + 760, zs)], BLUE, 1.6)
    line(ax, [(x0, zref), (x0 + 760, zref)], MUTED, 1.2, ls='--')
    line(ax, [(x0, znow), (x0 + 760, znow)], BED, 1.8)
    # 木: 根鉢・幹・樹冠
    ax.add_patch(Polygon([(xt - 95, zref), (xt + 95, zref), (xt + 70, root), (xt - 70, root)], closed=True, fc='#b89a6a',
                         ec=BED, lw=1.0, zorder=3, gid='roots', alpha=0.85))
    rect(ax, xt - 9, zb, 18, zref - zb, '#8c6d46', zorder=5, gid='trunk')
    ax.add_patch(Polygon([(xt - 95, zb), (xt + 95, zb), (xt + 60, 130), (xt, 80), (xt - 60, 130)], closed=True, fc='#a9c98f',
                         ec=GREEN, lw=1.0, zorder=4, gid='crown'))
    # 流速(深さ方向に一様)
    for y in (290, 420, 510, 600):
        arrow(ax, [(x0 + 20, y), (x0 + 130, y)], BLUE, 1.6)
    text(ax, x0 + 14, 455, t['u'], 9.6, BLUE, va='center')
    # 層ごとの抗力と腕
    arrow(ax, [(xt + 100, 290), (xt + 190, 290)], ORANGE, 2.4)
    arrow(ax, [(xt + 14, 485), (xt + 72, 485)], ORANGE, 2.0)
    text(ax, xt + 340, 312, t['force'], 9.6, ORANGE, ha='right', va='center')
    text(ax, xt + 100, 196, t['crown'], 9.6, GREEN, va='center')
    text(ax, xt + 84, 430, t['trunk'], 9.6, '#6d5433', va='center')
    span(ax, (xt + 352, 292), (xt + 352, zref))
    line(ax, [(xt + 200, 290), (xt + 362, 290)], ORANGE, 0.8, ls=':')
    text(ax, xt + 340, 560, t['arm'], 9.6, ORANGE, ha='right', va='center')
    arrow(ax, curve((xt - 70, zref - 62), [('Q', (xt - 8, zref - 120), (xt + 62, zref - 58))]), INK, 2.0)
    text(ax, xt - 24, zref - 118, t['mom'], 9.6, INK, ha='right', va='center')
    text(ax, x0 + 756, zs - 16, t['surf'], 9.6, BLUE, ha='right', va='center')
    text(ax, x0 + 6, zref - 14, t['zref'], 9.6, MUTED, va='center')
    text(ax, x0 + 6, znow + 20, t['znow'], 9.6, BED, va='center')
    span(ax, (xt - 130, zref), (xt - 130, znow))
    text(ax, xt - 142, (zref + znow) / 2, t['dz'], 10.5, ORANGE, ha='right', va='center')
    span(ax, (xt + 112, zref), (xt + 112, root))
    line(ax, [(xt + 72, root), (xt + 122, root)], ORANGE, 0.8, ls=':')
    text(ax, xt + 124, (znow + root) / 2, t['droot'], 9.6, ORANGE, va='center')


def build(lang):
    t = T[lang]; fig, base = canvas(1080)
    text(base, 48, 32, t['a'], 13, weight='bold'); text(base, 980, 32, t['b'], 13, weight='bold')
    tree(base, t)
    ax = plot_axes(fig, 1060, 100, 660, 700)
    ax.fill([0, 1, 1, 1.3, 1.3, 0], [1, 0, 0, 0, 1.5, 1.5], color='#fbe3da', zorder=0, gid='lost')
    ax.fill([0, 1, 0], [0, 0, 1], color='#e6efdc', zorder=0, gid='stands')
    ax.plot([0, 1], [1, 0], color=INK, lw=2.0, gid='limit')
    ax.plot([1, 1], [0, 1.5], color=MUTED, lw=1.2, ls='--', gid='root-depth')
    ax.annotate('', xy=(0.03, 1.17), xytext=(0.03, 0.05), arrowprops=dict(arrowstyle='-|>', color=BLUE, lw=1.8))
    x = np.linspace(0.05, 0.655, 60)
    y = 0.10 + 0.62 * (x / 0.655) ** 0.55 - 0.32 * (x / 0.655) ** 3
    ax.plot(x, y, color=ORANGE, lw=1.8, gid='scour-first')
    ax.annotate('', xy=(x[-1], y[-1]), xytext=(x[-4], y[-4]), arrowprops=dict(arrowstyle='-|>', color=ORANGE, lw=1.8))
    ax.text(0.07, 1.10, t['p1'], color=BLUE, fontsize=9.6, va='center')
    ax.text(0.20, 0.30, t['p2'], color=ORANGE, fontsize=9.6, va='center', linespacing=1.4)
    ax.text(0.10, 0.08, t['stand'], color=GREEN, fontsize=11, va='center')
    ax.text(0.52, 1.30, t['over'], color='#a5391a', fontsize=11, va='center')
    ax.text(1.15, 0.75, t['wash'], color='#a5391a', fontsize=11, ha='center', va='center', rotation=90)
    ax.text(0.40, 0.80, t['lim'], color=INK, fontsize=9.6, va='center', linespacing=1.5)
    ax.set(xlim=(0, 1.3), ylim=(0, 1.5), xlabel=t['xb'], ylabel=t['yb'])
    ax.xaxis.label.set_size(10.5); ax.yaxis.label.set_size(10.5)
    y = mparagraph(base, 48, 912, t['note'], 1704, 9.6, MUTED) + 24
    fig.set_size_inches(fig.get_size_inches()[0], y / fig.dpi)    # 1 データ単位 = 1 ピクセルのまま詰める
    base.set_ylim(y, 0)
    for a in fig.axes:
        if a is not base:
            bx = a.get_position(); top = (1 - bx.y1) * 1080; hp = bx.height * 1080
            a.set_position([bx.x0, 1 - (top + hp) / y, bx.width, hp / y])
    return fig


def draw(lang):
    with drawing_style(): return export(build(lang), 'vegloss_criteria', lang)
