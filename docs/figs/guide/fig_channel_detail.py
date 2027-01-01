"""河道の章(docs/users_guide/channel.md)の説明の図(図 1 の channel_subgrid は fig_channel.py)。

Regenerate only these figures with make_guide_figs.py channel_detail.

channel_nolandside(図 2): 河道のセルは堤内地を持たない。幅 W のセル(m_swflow_enc_channel の build_wfrac:
  セルの水量 = f_w Δ² h)では、セルの中の河道でない部分(Δ − W)は計算にない。堤防の壁はセルの辺(河道—堤内地の
  エッジ)に立ち、あふれた水は隣の堤内地のセルへ直接入る。河道のセルの地盤は河床。雨はセル全面の量が河道に入る
  (boundary_h の pre·dt/gv/wfrac。§138)。
channel_coarse_mask(図 3): 粗い格子での河道マスクと河道幅の作り方(章の「河道マスクと河道幅の作り方」の手順 1〜4)。
  (a) の占有率は図の中の川の帯をセルごとに細かく標本化して数えたもの。(b) は中心線を 1 列に 1 セル(8 連結)に置く
  作り方。(c) は章の例(幅 120 m の川が Δ = 100 m のセルの境目を中心に流れる)。
データ不要。
"""
import numpy as np
from _terms import *

LEFT, RIGHT = 48, 1752
WALL = ORANGE
CHAN_F = '#cfe0f6'
RES_F = '#8db7ea'
LAND_F = '#efebe4'
GONE_F = '#e9e9e9'


def bullets(ax, x, y, items, width, size=9.4, gap=6):
    """「・」付きの段落を順に置き、最後の下端の y を返す。"""
    for s in items:
        text(ax, x, y, '•', size, MUTED)
        y = mparagraph(ax, x + 16, y, s, width - 16, size, INK) + gap
    return y


def fit_height(fig, ax, h):
    """説明用キャンバスの高さを h ピクセルに詰める(1 データ単位 = 1 ピクセルのまま)。"""
    fig.set_size_inches(fig.get_size_inches()[0], h / fig.dpi)
    ax.set_ylim(h, 0)


def footer(ax, y, s):
    line(ax, [(LEFT, y), (RIGHT, y)], RULE, .9)
    text(ax, LEFT, y + 12, s, 9.0, MUTED)
    return y + 48


# ---------------------------------------------------------------- 図 2 河道のセルは堤内地を持たない
T2 = {'ja': {
    'title': '河道のセルは堤内地を持たない(幅 W が格子幅 Δ より狭いとき)',
    'pa': '(a) 実際の横断面',
    'pb': '(b) 計算での横断面(河道のセルは幅 W の河道だけ)',
    'cells': ['堤内地のセル', '河道のセル', '堤内地のセル'],
    'strip': 'セルの中の堤内地・高水敷', 'river': '川幅 W', 'rain': '雨',
    'over_a': 'あふれた水はまず川沿いの帯へ',
    'gone': '計算に\nない',
    'over_b': 'あふれた水は帯を飛ばして\n隣のセルへ直接入る',
    'wall': '堤防を指定すると、\n壁はセルの辺に立つ',
    'rain_b': 'セル全面の雨が\n河道へ直接入る',
    'notes': ['幅 W が格子幅 Δ より狭いセルでは、セルの面積のうち河道でない部分(1 − W/Δ)が計算にありません。'
              'Δ = 250 m・W = 8 m ならセルの 97 % です。',
              '川沿いの氾濫原は川 1 本あたりおよそ Δ − W 狭くなり、浸水面積と、同じ水量での浸水深が変わります。',
              'あふれた水は川沿いの帯を飛ばして隣の堤内地のセルへ直接入り、堤内地から戻る水も同じです。堤防の壁も'
              'セルの辺に立ちます。',
              '河道のセルの地盤は河床で、自然堤防や後背地の高さは隣のセルの地盤でしか表せません。',
              'セル全面に降った雨は河道へ直接入ります(体積は保たれます)。川沿いの帯を流れる時間と湛水はありません。',
              '川沿いの浸水そのものを見たい区間は、セルを川幅程度まで細かくして解像した河道にします。'],
    'foot': '模式図。W/Δ は見やすい大きさにしています。'},
 'en': {
    'title': 'A channel cell has no landside part (when the width W is smaller than the grid spacing Δ)',
    'pa': '(a) Real cross-section',
    'pb': '(b) Cross-section in the computation (a channel cell is only the channel of width W)',
    'cells': ['landside cell', 'channel cell', 'landside cell'],
    'strip': 'landside part inside the cell', 'river': 'width W', 'rain': 'rain',
    'over_a': 'overflow first reaches the strip along the river',
    'gone': 'not\ncomputed',
    'over_b': 'overflow skips the strip and enters\nthe neighbouring cell directly',
    'wall': 'with a levee, the wall\nstands on the cell side',
    'rain_b': 'rain on the whole cell\ngoes into the channel',
    'notes': ['In a cell whose width W is smaller than the grid spacing Δ, the part of the cell that is not channel '
              '(1 − W/Δ) is not in the computation: 97 % of the cell for Δ = 250 m and W = 8 m.',
              'The floodplain along the river becomes narrower by about Δ − W per river, which changes the flooded '
              'area and the flood depth for the same water volume.',
              'Overflow skips the strip along the river and enters the neighbouring landside cell directly, and water '
              'returning from the landside does the same. The levee wall also stands on the cell side.',
              'The ground of a channel cell is the bed; natural levees and backswamps can be represented only by the '
              'ground of the neighbouring cells.',
              'Rain on the whole cell goes directly into the channel (the volume is kept). The travel time across the '
              'strip along the river and ponding there are missing.',
              'Where the flooding along the river itself matters, refine the cells to about the river width and '
              'resolve the channel.'],
    'foot': 'Schematic. W/Δ is enlarged for visibility.'}}

D2, W2 = 260, 70          # 格子幅 Δ と川幅 W(px)
ZS = 40                   # 1 m の px
ZG, ZN, ZW = 3.0, 3.4, 3.5   # 堤内地の地盤・自然堤防・あふれ始めの水位(河床 0)


def rain(ax, xa, xb, y, step=26):
    for xx in np.arange(xa + step / 2, xb, step):
        line(ax, [(xx + 4, y), (xx, y + 14)], BLUE, 1.0, z=5)


def section_real(ax, x0, yg, t):
    """(a) 実際。x0: 左端、yg: 堤内地の地盤の y。"""
    X = lambda u: x0 + u
    Y = lambda z: yg - (z - ZG) * ZS
    xl, xr = X(1.5 * D2 - W2 / 2), X(1.5 * D2 + W2 / 2)
    prof = [(X(0), Y(ZG)), (X(D2), Y(ZG)), (xl - 34, Y(ZG + .1)), (xl - 10, Y(ZN)), (xl, Y(ZN - .3)),
            (xl + 8, Y(0)), (xr - 8, Y(0)), (xr, Y(ZN - .3)), (xr + 10, Y(ZN)), (xr + 34, Y(ZG + .1)),
            (X(2 * D2), Y(ZG)), (X(3 * D2), Y(ZG))]
    base = Y(0) + 30
    ax.add_patch(Polygon(prof + [(X(3 * D2), base), (X(0), base)], closed=True, fc=SOIL, ec='none', zorder=1))
    line(ax, prof, BED, 1.3, z=3)
    ax.add_patch(Polygon([(xl + .5, Y(ZN - .3)), (xl + 8, Y(0)), (xr - 8, Y(0)), (xr - .5, Y(ZN - .3)),
                          (xr + 10, Y(ZW)), (xl - 10, Y(ZW))], closed=True, fc=WATER, ec='none', zorder=2))
    line(ax, [(xl - 10, Y(ZW)), (xr + 10, Y(ZW))], BLUE, 1.0, z=4)
    for sgn, xs in ((-1, xl - 12), (1, xr + 12)):
        arrow(ax, [(xs, Y(ZW) - 1), (xs + sgn * 22, Y(ZW) - 6), (xs + sgn * 44, Y(ZG + .1) - 3)], BLUE, 1.4, size=8)
    for u in (D2, 2 * D2):
        line(ax, [(X(u), Y(ZG) - 18), (X(u), base)], MUTED, .9, ls=(0, (3, 3)), z=5)
    for k in range(3):
        text(ax, X((k + .5) * D2), base + 8, t['cells'][k], 8.8, MUTED, ha='center')
    yd = Y(ZW) - 22
    ax.add_patch(FancyArrowPatch((xl, yd), (xr, yd), arrowstyle='<->', mutation_scale=8, color=BLUE, lw=1,
                                 shrinkA=0, shrinkB=0, zorder=6))
    text(ax, (xl + xr) / 2, yd - 4, t['river'], 9.0, BLUE, ha='center', va='bottom')
    text(ax, xl - 64, Y(ZW) - 14, t['over_a'], 8.6, BLUE, ha='right', va='bottom')
    xs = xr + 70
    line(ax, [(xs, Y(ZG + .1) - 2), (xs + 22, Y(ZW) - 30)], MUTED, .8, z=5)
    text(ax, xs + 26, Y(ZW) - 30, t['strip'], 8.6, BED, va='center')
    rain(ax, X(0), X(3 * D2), Y(ZW) - 92)
    text(ax, X(3 * D2) + 10, Y(ZW) - 92, t['rain'], 8.6, BLUE)
    return base


def section_model(ax, x0, yg, t):
    """(b) 計算。セルの位置は (a) と同じにして、河道のセルの中の堤内地の帯を「計算にない」として示す。"""
    X = lambda u: x0 + u
    Y = lambda z: yg - (z - ZG) * ZS
    xl, xr = X(1.5 * D2 - W2 / 2), X(1.5 * D2 + W2 / 2)
    base = Y(0) + 30
    for xa, xb in ((X(0), X(D2)), (X(2 * D2), X(3 * D2))):
        rect(ax, xa, Y(ZG), xb - xa, base - Y(ZG), SOIL, 'none', zorder=1)
        line(ax, [(xa, Y(ZG)), (xb, Y(ZG))], BED, 1.3, z=3)
    rect(ax, xl, Y(0), W2, base - Y(0), SOIL, 'none', zorder=1)
    line(ax, [(xl, Y(0)), (xr, Y(0))], BED, 1.3, z=3)
    for xa, xb in ((X(D2), xl), (xr, X(2 * D2))):
        ax.add_patch(Rectangle((xa, Y(ZG)), xb - xa, base - Y(ZG), fc=GONE_F, ec=MUTED, lw=.8, ls=(0, (3, 2)),
                               hatch='///', zorder=1))
        text(ax, (xa + xb) / 2, (Y(ZG) + base) / 2, t['gone'], 8.6, MUTED, ha='center', va='center',
             bbox=dict(fc=GONE_F, ec='none', pad=1.5))
    ax.add_patch(Rectangle((xl, Y(3.2)), W2, Y(0) - Y(3.2), fc=WATER, ec='none', zorder=2))
    line(ax, [(xl, Y(3.2)), (xr, Y(3.2))], BLUE, 1.0, z=4)
    for xx in (xl, xr):
        line(ax, [(xx, Y(3.2)), (xx, Y(0))], BED, 1.3, z=3)
    # 堤防(指定したとき)の壁: セルの辺
    for xx in (X(D2), X(2 * D2)):
        line(ax, [(xx, Y(ZG)), (xx, Y(ZG + 1.1))], WALL, 2.6, ls=(0, (3, 2)), z=6)
    text(ax, X(2 * D2) + 12, Y(ZG + 1.1), t['wall'], 8.6, WALL, va='center')
    for sgn, xs, xe in ((-1, xl + 4, X(D2) - 34), (1, xr - 4, X(2 * D2) + 34)):
        arrow(ax, [(xs, Y(3.2) - 2), ((xs + xe) / 2 - sgn * 10, Y(ZG + 1.45)), (xe, Y(ZG) - 4)], BLUE, 1.4, size=8)
    text(ax, X(D2) - 44, Y(ZG + .7), t['over_b'], 8.6, BLUE, ha='right', va='bottom')
    # 雨: セル全面(Δ)の量が幅 W の河道へ
    top = Y(ZG + 1.45) - 30
    ax.add_patch(Polygon([(X(D2), top), (X(2 * D2), top), (xr, Y(3.2) - 4), (xl, Y(3.2) - 4)], closed=True,
                         fc='none', ec=BLUE, lw=.9, ls=(0, (3, 2)), zorder=5))
    rain(ax, X(D2), X(2 * D2), top - 22)
    text(ax, X(2 * D2) + 12, top - 16, t['rain_b'], 8.6, BLUE, va='center')
    for u in (D2, 2 * D2):
        line(ax, [(X(u), Y(ZG) - 4), (X(u), base)], MUTED, .9, ls=(0, (3, 3)), z=5)
    for k in range(3):
        text(ax, X((k + .5) * D2), base + 8, t['cells'][k], 8.8, MUTED, ha='center')
    return base


def build_nolandside(lang):
    t = T2[lang]
    fig, ax = canvas(1200)
    text(ax, LEFT, 30, t['title'], 12.5, weight='bold')
    x0 = LEFT + 150
    text(ax, LEFT, 84, t['pa'], 10.6, weight='bold')
    ba = section_real(ax, x0, 260, t)
    yb = ba + 56
    text(ax, LEFT, yb, t['pb'], 10.6, weight='bold')
    bb = section_model(ax, x0, yb + 168, t)
    xn = x0 + 3 * D2 + 70
    y = bullets(ax, xn, 140, t['notes'], RIGHT - xn, 9.2)
    fit_height(fig, ax, footer(ax, max(y, bb + 40) + 10, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 3 粗い格子での河道マスクと幅
T3 = {'ja': {
    'title': '粗い格子での河道マスクと河道幅の作り方(推奨)',
    'pa': '(a) 手順 1・2: 占有率 f で河道マスクと幅を作る',
    'pb': '(c) 手順 4: 格子に沿う川を詰め直す',
    'pc': '(b) 手順 3: 川幅 1 セル未満の川',
    'k': [('res', 'f ≈ 1: 解像した河道(幅 9999 など)'), ('wid', '5 % ≤ f < 1: 河道マスク、幅 f·Δ'),
          ('land', 'f < 5 %: 堤内地')],
    'fnote': 'セルの数字は占有率 f(%)',
    'b0': '占有率のまま\n60 m + 60 m', 'b1': '詰め直す\n100 m + 20 m',
    'res': '解像', 'blab': '幅 120 m の川(Δ = 100 m)',
    'bnote': '横に並んだ半端なセルは、斜めの辺でもつながって多めに流れる',
    'cline': '中心線', 'cnote': '中心線を 1 列に 1 セル(8 連結)に置き、川幅をそのまま与える',
    'foot': '模式図。(a) の占有率は図の中の川の帯から数えた値。誤差の目安は章の表。'},
 'en': {
    'title': 'Making the channel mask and channel width on a coarse grid (recommended)',
    'pa': '(a) Steps 1–2: mask and width from f',
    'pb': '(c) Step 4: repack a river along the grid',
    'pc': '(b) Step 3: a river narrower than one cell',
    'k': [('res', 'f ≈ 1: resolved channel (width 9999 or so)'), ('wid', '5 % ≤ f < 1: channel mask, width f·Δ'),
          ('land', 'f < 5 %: landside')],
    'fnote': 'numbers in the cells are the covered fraction f (%)',
    'b0': 'covered fraction as is\n60 m + 60 m', 'b1': 'repacked\n100 m + 20 m',
    'res': 'resolved', 'blab': 'river 120 m wide (Δ = 100 m)',
    'bnote': 'partial cells side by side also connect through diagonal edges and carry too much flow',
    'cline': 'centreline', 'cnote': 'put the centreline on one cell per column\n(8-connected) and give the river width as it is',
    'foot': 'Schematic. The covered fraction in (a) is counted from the river band in the figure. See the chapter tables '
            'for the error ranges.'}}

NXA, NYA, CSA = 7, 5, 64


def river_center(x):
    """(a) の川の中心線(セル単位。y は下向き)。"""
    return 2.5 + .9 * np.sin(2 * np.pi * (x - .3) / 7.0)


def occupancy(width):
    """セルごとの占有率(各セルを 24 × 24 点で標本化)。"""
    n = 24
    xs = np.linspace(0, NXA, 1401)
    cl = np.stack([xs, river_center(xs)], 1)
    f = np.zeros((NYA, NXA))
    off = (np.arange(n) + .5) / n
    for j in range(NYA):
        for i in range(NXA):
            px, py = np.meshgrid(i + off, j + off)
            pts = np.stack([px.ravel(), py.ravel()], 1)
            d = np.min(np.hypot(pts[:, None, 0] - cl[None, :, 0], pts[:, None, 1] - cl[None, :, 1]), axis=1)
            f[j, i] = np.mean(d <= width / 2)
    return f


def build_coarse(lang):
    t = T3[lang]
    fig, ax = canvas(1000)
    text(ax, LEFT, 30, t['title'], 12.5, weight='bold')
    ya = 160
    # (a) 占有率
    xa = LEFT + 20
    text(ax, LEFT, 84, t['pa'], 10.6, weight='bold')
    wr = 1.5
    f = occupancy(wr)
    for j in range(NYA):
        for i in range(NXA):
            v = f[j, i]
            fc = RES_F if v >= .95 else (CHAN_F if v >= .05 else LAND_F)
            rect(ax, xa + i * CSA, ya + j * CSA, CSA, CSA, fc, 'none', zorder=1)
            if v > 0:
                text(ax, xa + (i + .5) * CSA, ya + (j + .5) * CSA, f'{100 * v:.0f}', 8.4, INK, ha='center',
                     va='center')
    grid(ax, xa, ya, NXA, NYA, CSA)
    xs = np.linspace(-.5, NXA + .5, 500)
    yc = river_center(xs)
    dy = np.gradient(yc, xs)
    nx_, ny_ = -dy / np.hypot(1, dy), 1 / np.hypot(1, dy)
    up = np.stack([xs + nx_ * wr / 2, yc + ny_ * wr / 2], 1)
    dn = np.stack([xs - nx_ * wr / 2, yc - ny_ * wr / 2], 1)
    poly = np.concatenate([up, dn[::-1]])
    band = Polygon(np.stack([xa + poly[:, 0] * CSA, ya + poly[:, 1] * CSA], 1), closed=True,
                   fc=(42 / 255, 120 / 255, 214 / 255, .10), ec=BLUE, lw=1.6, zorder=6)
    ax.add_patch(band)
    band.set_clip_path(Rectangle((xa, ya), NXA * CSA, NYA * CSA, transform=ax.transData))
    ky = ya + NYA * CSA + 18
    for key, lab in t['k']:
        rect(ax, xa, ky + 2, 28, 18, {'res': RES_F, 'wid': CHAN_F, 'land': LAND_F}[key], RULE, .8)
        text(ax, xa + 40, ky, lab, 9.0)
        ky += 28
    text(ax, xa, ky + 4, t['fnote'], 8.6, MUTED)
    ybot = ky + 30
    # (b) 川幅 1 セル未満: 中心線を 1 列に 1 セル
    xc = xa + NXA * CSA + 80
    text(ax, xc - 20, 84, t['pc'], 10.6, weight='bold')
    nxc, nyc, csc = 6, 5, 60
    xs = np.linspace(0, nxc, 300)
    ycl = 3.9 - .55 * xs + .25 * np.sin(xs * 1.3)
    cells = set()
    for i in range(nxc):
        cells.add((i, int(np.floor(np.interp(i + .5, xs, ycl)))))
    for j in range(nyc):
        for i in range(nxc):
            rect(ax, xc + i * csc, ya + j * csc, csc, csc, CHAN_F if (i, j) in cells else LAND_F, 'none', zorder=1)
    grid(ax, xc, ya, nxc, nyc, csc)
    pts = np.stack([xc + xs * csc, ya + ycl * csc], 1)
    line(ax, pts, (42 / 255, 120 / 255, 214 / 255, .30), 7.0, z=5)
    line(ax, pts, BLUE, 1.6, z=6)
    for (i, j) in cells:
        ax.plot(xc + (i + .5) * csc, ya + (j + .5) * csc, 'o', ms=4, color=INK, zorder=7)
    text(ax, xc + nxc * csc + 8, ya + ycl[-1] * csc, t['cline'], 9.0, BLUE, va='center')
    mparagraph(ax, xc, ya + nyc * csc + 16, t['cnote'], nxc * csc + 60, 9.0, MUTED)
    # (c) 格子に沿う川の詰め直し
    xb = xc + nxc * csc + 110
    text(ax, xb - 20, 84, t['pb'], 10.6, weight='bold')
    cs = 60
    for k, (lab, vals) in enumerate(((t['b0'], (60, 60)), (t['b1'], (100, 20)))):
        x0 = xb + k * (4 * cs + 70)
        y0 = ya + 40
        for j in range(4):
            for i in range(4):
                fc = LAND_F
                if j in (1, 2):
                    v = vals[0] if j == 1 else vals[1]
                    fc = RES_F if v >= 100 else CHAN_F
                rect(ax, x0 + i * cs, y0 + j * cs, cs, cs, fc, 'none', zorder=1)
        grid(ax, x0, y0, 4, 4, cs)
        ax.add_patch(Rectangle((x0, y0 + 1.4 * cs), 4 * cs, 1.2 * cs, fc=(42 / 255, 120 / 255, 214 / 255, .10), ec=BLUE,
                               lw=1.6, zorder=6))
        for j, v in ((1, vals[0]), (2, vals[1])):
            text(ax, x0 + 4 * cs + 8, y0 + (j + .5) * cs, t['res'] if v >= 100 else f'{v} m', 9.0, INK, va='center')
        text(ax, x0, y0 - 64, lab, 9.2, INK, weight='bold')
    text(ax, xb, ya + 40 + 4 * cs + 14, t['blab'], 9.0, MUTED)
    mparagraph(ax, xb, ya + 40 + 4 * cs + 40, t['bnote'], RIGHT - xb, 9.0, MUTED)
    fit_height(fig, ax, footer(ax, max(ybot, ya + nyc * csc + 90) + 10, t['foot']))
    return fig


def draw(lang):
    if lang not in T2:
        raise ValueError('lang must be ja or en')
    with drawing_style():
        out = export(build_nolandside(lang), 'channel_nolandside', lang)
        export(build_coarse(lang), 'channel_coarse_mask', lang)
    return out
