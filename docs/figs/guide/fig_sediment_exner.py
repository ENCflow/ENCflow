"""Bed-load balance of one cell, the four guards and the boundary faces (sediment.md §3).

(a) One cell exchanges bed load with its 8 neighbours through 4 axis edges and 4 diagonal
    edges of the virtual octagon (encgrid.md §2); the Exner update is
    dz = -dt_s / ((1 - lambda) dx dy) * sum_k Q_k with Q_k positive outward, and z and s_d move
    together (calc_fluvial and apply_edge_flux of src/m_geomorph_fluvial.f90).
(b) The guards in the order of the code: (1) per edge, the erosion of the upwind cell is
    clamped to its soil s_d; (2) per edge, the change of the upwind cell is clamped to
    fluv_dzmax (counted per edge); (3) per cell, when the outflows together exceed s_d all
    edges whose upwind cell it is are scaled by the same ratio (fdon; exact conservation);
    (4) the round-off left below the bedrock surface is cut and reported (vleak).
(c) Boundary faces: free-outflow / radiation open faces (capacity transport out, feed
    fluv_bcfeed in: feed_pass), faces made by a segment inflow (no bed load out;
    inflow_qb goes to the bed of the inflow cell: apply_bedfeed), side-Neumann edges (the
    flux of the edge one cell inward is copied: neumann_bed_pass) and walls, levees and
    sea cells (no bed load).
Schematic; bar heights are illustrative, not solver output.

Generate: python docs/figs/make_guide_figs.py sediment_exner
"""
import numpy as np
from _geomorph import (canvas, header, panel, rule, run, text, kblock as block, line, box, poly, badge, cross,
                       INK, MUTED, RULE, SOIL, ROCK, WATER, BLUE, SED, GREEN, ORANGE, PANEL)
from _schematic import arrow
from matplotlib.patches import Circle

H = {'ja': 820, 'en': 880}

T = {
 'ja': {
    'title': '掃流砂の河床の更新  |  1 セルの収支・行き過ぎを防ぐ 4 つの段・境界の面',
    'sub': '模式図(棒の高さは説明用)。計算結果ではない。',
    'a': '(a) 1 セルの収支(Exner 式)',
    'a2': '8 本のエッジ(軸 4・斜め 4)の流量 Q_k の和で河床が動く',
    'out': '流出(Q_k > 0)', 'in': '流入(Q_k < 0)',
    'col_w': '水', 'col_s': '土層 s_d', 'col_r': '基岩', 'col_dz': 'Δz',
    'col_note': 'z と s_d を同じ Δz で動かす(岩盤面 z − s_d は不変)',
    'a_note': 'Q_k はエッジ k を通る固体体積の流量(外向きが正)で、q_b × 流向のエッジ法線への射影 × 通過幅 L_k。'
              '1 − λ は河床の固体の割合(λ = fluv_porosity)。z と s_d を同じ Δz で動かすので、岩盤面 z − s_d は'
              '変わらない。乾いたセルは供給せず、供給セルの水面より高い地盤(河岸面)へは運ばない。',
    'b': '(b) 行き過ぎを防ぐ 4 つの段(この順)',
    'b2': '棒は 1 回の更新で風上セルを削る厚さに換算した流出',
    's1': 'エッジごと: 風上セルの土層 s_d を超えて削らない',
    's1n': 'このエッジ単独の上限。超えた分を切る',
    's2': 'エッジごと: 風上セルを動かす量を fluv_dzmax まで',
    's2n': 'セルの変動は複数のエッジの和なので超えることがある。発動したエッジの数を終了時に表示',
    's3': 'セルごと: 流出の合計が s_d を超えたら、流出するエッジをすべて同じ比で縮める',
    's3n': '供給量制限。土砂の体積は厳密に保存。発動したセルの数を表示',
    's4': '最後: 丸め誤差で岩盤面を割った分を切り捨てる',
    's4n': '失った体積を表示(通常は 0)',
    'sd': 's_d', 'dzmax': 'fluv_dzmax', 'rock': '岩盤面', 'req': '要求', 'ok': '後',
    'b_note': '(1)(2) は流量の段階で縮めるので、エッジの両側の出入りは等しく保たれる。',
    'c': '(c) 境界の面の掃流砂',
    'c2': '面の種類ごとの扱い(内側のセルの側から見る)',
    'r1': '自由流出・放射の開境界',
    'r1n': '流出: 内側セルの水理量の容量輸送。流入: 0(fluv_bcfeed = 1 なら流入セルの正味流出 × fluv_bcfeed_fac。'
           '倍率 1 で入口の河床が固定)',
    'r2': '区間流入の面',
    'r2n': '水が出ていかない面なので掃流砂も出さない。流砂量の時系列 inflow_qb は流入セルの河床に加える',
    'r3': '側方 Neumann の辺',
    'r3n': '法線方向に 1 つ内側のエッジの流砂量を写す(勾配 0。給砂しない)',
    'r4': '壁・堤防(仮想壁面)・海セル',
    'r4n': '掃流砂は通らない(越流で運ばれるのは浮遊砂)',
    'feed': '給砂', 'cap': '容量', 'copy': '同じ値', 'qb': 'inflow_qb',
    'foot': '(b) の段はコードの順(calc_fluvial のエッジの流量 → 供給量制限 → 発散と共動更新)。土砂を運ぶほかの過程'
            '(側岸侵食・安息角崩落)も同じエッジの流量の経路で河床に当てる。',
 },
 'en': {
    'title': 'Bed update by bed load  |  Balance of one cell, the four guards and the boundary faces',
    'sub': 'Schematic (bar heights are illustrative). Not computed results.',
    'a': '(a) Balance of one cell (Exner equation)',
    'a2': 'sum of the flows Q_k through 8 edges (4 axis, 4 diagonal)',
    'out': 'outflow (Q_k > 0)', 'in': 'inflow (Q_k < 0)',
    'col_w': 'water', 'col_s': 'soil s_d', 'col_r': 'bedrock', 'col_dz': 'Δz',
    'col_note': 'z and s_d move by the same Δz (the bedrock surface z − s_d is unchanged)',
    'a_note': 'Q_k is the solid-volume flow through edge k (positive outward): q_b × the projection of the flow '
              'direction on the edge normal × the passage width L_k. 1 − λ is the solid fraction of the bed '
              '(λ = fluv_porosity). z and s_d move by the same Δz, so the bedrock surface z − s_d does not change. '
              'A dry cell does not supply, and nothing is carried onto ground higher than the water surface of the '
              'supplying cell (a bank face).',
    'b': '(b) Four guards against overshoot (in this order)',
    'b2': 'bars: outflow as the thickness taken from the upwind cell',
    's1': 'Per edge: do not erode the upwind cell beyond its soil s_d',
    's1n': 'a limit for this edge alone; the excess is cut',
    's2': 'Per edge: limit the change of the upwind cell to fluv_dzmax',
    's2n': 'the change of a cell sums several edges and can exceed it; the number of limited edges is reported at the end',
    's3': 'Per cell: if the outflows together exceed s_d, scale all its outgoing edges by one ratio',
    's3n': 'supply limit; sediment volume is conserved exactly; the number of limited cells is reported',
    's4': 'Last: cut what round-off leaves below the bedrock surface',
    's4n': 'the lost volume is reported (normally 0)',
    'sd': 's_d', 'dzmax': 'fluv_dzmax', 'rock': 'bedrock', 'req': 'asked', 'ok': 'after',
    'b_note': '(1) and (2) scale the flow itself, so what leaves one side of an edge enters the other.',
    'c': '(c) Bed load on boundary faces',
    'c2': 'treatment by kind of face (seen from the inner cell)',
    'r1': 'Free-outflow and radiation open faces',
    'r1n': 'outflow: capacity transport with the hydraulics of the inner cell. Inflow: 0 (with fluv_bcfeed = 1, '
           'the net outflow of the inflow cell × fluv_bcfeed_fac; factor 1 fixes the bed of the inlet)',
    'r2': 'Faces of a segment inflow',
    'r2n': 'water does not leave through them, so bed load does not either. The bed load of the series inflow_qb '
           'is added to the bed of the inflow cell',
    'r3': 'Side-Neumann edges',
    'r3n': 'the flux of the edge one cell inward along the normal is copied (zero gradient; no feed)',
    'r4': 'Walls, levees (virtual walls) and sea cells',
    'r4n': 'no bed load passes (what overflow carries is suspended load)',
    'feed': 'feed', 'cap': 'capacity', 'copy': 'same value', 'qb': 'inflow_qb',
    'foot': 'The guards of (b) follow the code (edge flows of calc_fluvial → supply limit → divergence and co-moving '
            'update). The other processes that carry sediment (bank erosion, avalanching) reach the bed through '
            'the same path of edge flows.',
 },
}


def bottom(ax, artist):
    """Lower edge (pixel y, downward) of a drawn text artist."""
    r = ax.figure.canvas.get_renderer()
    bb = artist.get_window_extent(r)
    inv = ax.transData.inverted()
    (_, y0), (_, y1) = inv.transform([(bb.x0, bb.y0), (bb.x1, bb.y1)])
    return max(y0, y1)


def octagon(cx, cy, half, cut):
    """Virtual octagon of a cell: axis faces of length 2(half - cut), diagonal faces at the corners."""
    h, c = half, cut
    return [(cx - h + c, cy - h), (cx + h - c, cy - h), (cx + h, cy - h + c), (cx + h, cy + h - c),
            (cx + h - c, cy + h), (cx - h + c, cy + h), (cx - h, cy + h - c), (cx - h, cy - h + c)]


def panel_a(ax, t):
    panel(ax, 35, 108, t['a'])
    block(ax, 35, 134, t['a2'], 440, size=8.0, color=MUTED)
    d, x0, y0 = 92, 48, 182                      # 3 x 3 cells
    for i in range(3):
        for j in range(3):
            face = '#efe4cc' if (i, j) == (1, 1) else '#f7f1e4'
            box(ax, x0 + i * d, y0 + j * d, d, d, face=face, edge='#c9bfa9', lw=.8, z=1)
    cx, cy = x0 + 1.5 * d, y0 + 1.5 * d
    poly(ax, octagon(cx, cy, d / 2, d * 0.17), '#e2cfa6', edge=SED, lw=1.2, z=3)
    # 8 edge flows: outward unit vectors (x right, y down)
    dirs = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
    outward = {(1, 0), (1, 1), (0, 1), (1, -1)}
    for (ux, uy) in dirs:
        n = np.hypot(ux, uy)
        ex, ey = ux / n, uy / n
        rin = d * 0.5 * (1 if (ux == 0 or uy == 0) else 0.83)    # distance to the face
        p_in = (cx + ex * (rin - 20), cy + ey * (rin - 20))
        p_out = (cx + ex * (rin + 26), cy + ey * (rin + 26))
        if (ux, uy) in outward:
            arrow(ax, [p_in, p_out], ORANGE, lw=1.7, size=10, z=8)
        else:
            arrow(ax, [p_out, p_in], GREEN, lw=1.7, size=10, z=8)
    text(ax, cx, cy, 'Δz', size=10, weight='bold', ha='center', va='center')
    # column inset: water / soil / bedrock, co-moving update
    bx, bw = 362, 44
    ztop, zs, zr, zb = 200, 240, 318, 418
    box(ax, bx, ztop, bw, zs - ztop, face=WATER, edge='none', z=1)
    box(ax, bx, zs, bw, zr - zs, face=SOIL, edge='#9d8a63', lw=.7, z=2)
    box(ax, bx, zr, bw, zb - zr, face=ROCK, edge='#9c9a94', lw=.7, z=2)
    line(ax, [(bx - 6, zs + 20), (bx + bw + 6, zs + 20)], SED, 1.1, ls='--', z=4)
    arrow(ax, [(bx - 14, zs), (bx - 14, zs + 20)], SED, lw=1.4, size=8)
    text(ax, bx - 18, zs + 1, t['col_dz'], size=8, color=SED, ha='right')
    text(ax, bx + bw + 6, ztop + 12, t['col_w'], size=7.6, color=BLUE)
    text(ax, bx + bw + 6, zs + 34, t['col_s'], size=7.6)
    text(ax, bx + bw + 6, zr + 40, t['col_r'], size=7.6)
    # legend
    ly = y0 + 3 * d + 14
    arrow(ax, [(40, ly + 7), (72, ly + 7)], ORANGE, lw=1.7, size=10)
    text(ax, 78, ly, t['out'], size=8)
    arrow(ax, [(230, ly + 7), (262, ly + 7)], GREEN, lw=1.7, size=10)
    text(ax, 268, ly, t['in'], size=8)
    # equation
    text(ax, 40, ly + 50,
         r'$\Delta z = -\,\frac{\Delta t_s}{(1-\lambda)\,\Delta x\,\Delta y}\,\sum_{k=1}^{8}\, Q_k$', size=12.5)
    block(ax, 35, ly + 128, t['a_note'], 445, size=7.8)


def bars(ax, x, base, top, w=22, face=SED, z=4, hatch=None, alpha=1.0, edge=None):
    if top < base:
        box(ax, x, top, w, base - top, face=face, edge=edge or 'none', lw=.8, z=z, hatch=hatch, alpha=alpha)


def panel_b(ax, t):
    x0 = 520
    panel(ax, x0, 108, t['b'])
    sub = block(ax, x0, 134, t['b2'], 520, size=8.0, color=MUTED)
    tw = 300                                       # width of the text column
    ex = x0 + 36 + tw + 22                         # left edge of the mini diagrams
    rows, y = [], max(172, bottom(ax, sub) + 16)
    for k in range(4):
        rows.append(y)
        badge(ax, x0 + 14, y + 10, str(k + 1), r=12, size=8.4)
        a = block(ax, x0 + 36, y, t['s%d' % (k + 1)], tw, size=8.4, weight='bold')
        b = block(ax, x0 + 36, bottom(ax, a) + 3, t['s%dn' % (k + 1)], tw, size=7.6, color=MUTED)
        y = max(y + 130, bottom(ax, b) + 18)
    b2 = ex + 66                                   # second bar (after)
    lab = ex + 97                                  # label of the dashed line
    def step_arrow(y):
        arrow(ax, [(ex + 30, y), (ex + 58, y)], MUTED, lw=1.1, size=8)
    # (1) one edge asks more than s_d: cut at s_d
    y = rows[0]
    top, sd = y + 18, 64
    text(ax, ex + 12, top - 3, t['req'], size=7.2, color=MUTED, ha='center', va='bottom')
    text(ax, b2 + 12, top - 3, t['ok'], size=7.2, color=MUTED, ha='center', va='bottom')
    line(ax, [(ex - 8, top + sd), (lab - 4, top + sd)], INK, 1.0, ls='--')
    text(ax, lab, top + sd, t['sd'], size=7.6, va='center')
    box(ax, ex, top, 24, 90, face='none', edge=SED, lw=1.0, z=4, ls=':')
    bars(ax, ex, top + sd, top, w=24)
    cross(ax, ex + 12, top + sd + 13, r=6)
    step_arrow(top + 40)
    bars(ax, b2, top + sd, top, w=24)
    # (2) the same with fluv_dzmax
    y = rows[1]
    top, dz = y + 18, 40
    line(ax, [(ex - 8, top + dz), (lab - 4, top + dz)], ORANGE, 1.0, ls='--')
    text(ax, lab, top + dz, t['dzmax'], size=7.6, color=ORANGE, va='center')
    box(ax, ex, top, 24, 72, face='none', edge=SED, lw=1.0, z=4, ls=':')
    bars(ax, ex, top + dz, top, w=24)
    cross(ax, ex + 12, top + dz + 13, r=6)
    step_arrow(top + 28)
    bars(ax, b2, top + dz, top, w=24)
    # (3) three edges together exceed s_d: all scaled by s_d / sum
    y = rows[2]
    top, sd = y + 18, 64
    reqs = [32, 28, 24]                            # sum 84 > 64
    line(ax, [(ex - 8, top + sd), (lab - 4, top + sd)], INK, 1.0, ls='--')
    text(ax, lab, top + sd, t['sd'], size=7.6, va='center')
    shades = [SED, '#c98a5c', '#e2b48a']
    yy = top
    for r, c in zip(reqs, shades):
        bars(ax, ex, yy + r, yy, w=24, face=c)
        yy += r
    step_arrow(top + 40)
    f = sd / sum(reqs)
    yy = top
    for r, c in zip(reqs, shades):
        bars(ax, b2, yy + r * f, yy, w=24, face=c)
        yy += r * f
    text(ax, b2 + 30, top + 8, '× %.2f' % f, size=7.6, color=MUTED)
    # (4) round-off below the bedrock surface
    y = rows[3]
    top, sd = y + 18, 56
    box(ax, ex - 8, top + sd, lab - ex + 4, 24, face=ROCK, edge='none', z=1)
    line(ax, [(ex - 8, top + sd), (lab - 4, top + sd)], INK, 1.0)
    text(ax, lab, top + sd, t['rock'], size=7.6, va='center')
    bars(ax, ex, top + sd, top, w=24)
    bars(ax, ex, top + sd + 7, top + sd, w=24, face=ORANGE, z=5)
    step_arrow(top + 36)
    bars(ax, b2, top + sd, top, w=24)
    block(ax, x0, rows[3] + 128, t['b_note'], 520, size=7.8)


def face_icon(ax, x, y, kind):
    """A boundary cell (left) and its face (right edge); outside is grey."""
    s, g = 54, 62
    box(ax, x, y, s, s, face='#f7f1e4', edge='#c9bfa9', lw=.8, z=1)
    box(ax, x + s, y, g, s, face=PANEL, edge='none', z=1)
    if kind == 'open':
        line(ax, [(x + s, y), (x + s, y + s)], MUTED, 1.4, ls='--', z=5)
        arrow(ax, [(x + s - 22, y + 16), (x + s + 22, y + 16)], ORANGE, lw=1.6, size=9)
        arrow(ax, [(x + s + 22, y + 39), (x + s - 22, y + 39)], GREEN, lw=1.6, size=9)
    elif kind == 'inflow':
        line(ax, [(x + s, y), (x + s, y + s)], BLUE, 2.0, z=5)
        arrow(ax, [(x + s + 28, y + 15), (x + s - 18, y + 15)], BLUE, lw=1.6, size=9)
        arrow(ax, [(x + s - 24, y + 39), (x + s + 18, y + 39)], ORANGE, lw=1.4, size=9, ls=':')
        cross(ax, x + s + 4, y + 39, r=6)
        ax.add_patch(Circle((x + 22, y + 41), 5, facecolor=SED, edgecolor='none', zorder=6))
    elif kind == 'neumann':
        box(ax, x - s, y, s, s, face='#fbf7ee', edge='#c9bfa9', lw=.8, z=1)
        line(ax, [(x + s, y), (x + s, y + s)], MUTED, 1.4, ls=':', z=5)
        arrow(ax, [(x - 20, y + 27), (x + 20, y + 27)], SED, lw=1.6, size=9)
        arrow(ax, [(x + s - 20, y + 27), (x + s + 20, y + 27)], SED, lw=1.6, size=9, ls='--')
    else:
        line(ax, [(x + s, y - 2), (x + s, y + s + 2)], INK, 3.0, z=5)
        arrow(ax, [(x + s - 30, y + 27), (x + s - 3, y + 27)], ORANGE, lw=1.4, size=9, ls=':')
        cross(ax, x + s + 13, y + 27, r=6)
    return x + s, y, g, s


def panel_c(ax, t):
    x0 = 1090
    panel(ax, x0, 108, t['c'])
    block(ax, x0, 134, t['c2'], 450, size=8.0, color=MUTED)
    tx = x0 + 180
    y = 176
    for kind, key in (('open', 'r1'), ('inflow', 'r2'), ('neumann', 'r3'), ('wall', 'r4')):
        ix = x0 + 58 if kind == 'neumann' else x0 + 4
        fx, fy, g, s = face_icon(ax, ix, y + 4, kind)
        if kind == 'open':
            text(ax, fx + 26, fy + 16, t['cap'], size=7.0, color=ORANGE, va='center')
            text(ax, fx + 26, fy + 39, t['feed'], size=7.0, color=GREEN, va='center')
        elif kind == 'inflow':
            text(ax, ix + 27, fy + s + 4, t['qb'], size=7.0, color=SED, ha='center')
        elif kind == 'neumann':
            text(ax, fx, fy + s + 4, t['copy'], size=7.0, color=SED, ha='center')
        a = block(ax, tx, y, t[key], 270, size=8.4, weight='bold')
        b = block(ax, tx, bottom(ax, a) + 3, t[key + 'n'], 270, size=7.6, color=MUTED)
        y = max(y + 118, bottom(ax, b) + 26)


def build(lang):
    t = T[lang]
    h = H[lang]
    fig, ax = canvas(h)
    header(ax, t['title'], t['sub'])
    panel_a(ax, t)
    line(ax, [(500, 105), (500, h - 70)], RULE, .8)
    panel_b(ax, t)
    line(ax, [(1072, 105), (1072, h - 70)], RULE, .8)
    panel_c(ax, t)
    rule(ax, 35, 1540, h - 58)
    block(ax, 35, h - 48, t['foot'], 1505, size=7.8, color=MUTED)
    return fig


def draw(lang):
    return run(build, 'sediment_exner', lang,
               'Bed-load balance of one cell over its 8 edges with the Exner update, the four guards against '
               'overshoot in the order of the code, and the treatment of bed load on boundary faces. Schematic.')
