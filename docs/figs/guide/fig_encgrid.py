"""ENC 格子と時間積分の解説(docs/users_guide/encgrid.md)の図。

Regenerate only this page with make_guide_figs.py encgrid. 図の番号は encgrid.md の順。

encgrid_step(図 1): 1 ステップの計算の順と、本書の節。m_swflow_enc_calc の呼び出しの順(adv_prepare・time_center・
diff_prepare → momentum(calc_kth_momentum がエッジごとに calc_kth_flux・適応的ルンゲクッタ・bank_wall など・
エッジごとの過大流出の抑制)→ boundary_uvmn → nh_project → continuous と scale_cell_outflow → complete)に合わせる。
土砂・水質の移流など、ほかの章の処理は省く。
encgrid_geometry(図 2): 8 本のエッジの通過幅と、セル流速の再構成の重み(init_weights)。
encgrid_porosity(図 3): 家屋の空隙率 g_v の貯留と、辺の通過率 φ(両側の空隙率の調和平均。gv_edge)。(a) の家屋の
配置は模式(面積の割合 1 − g_v だけを合わせた 4 棟)。(b) は式の曲線。
encgrid_time(図 4): 時間の段。(a) 既定(陽的オイラー。圧力項・摩擦項は時刻 n の水深、連続式は新しい流速の流量 =
前進・後退)、(b) 4 段の再計算(calc_kth_flux の a = (4, 3, 2, 1)。段 l は時刻 n の流速から Δt/a_l 進め、圧力項・
摩擦項に 1 つ前の段の仮の水深を使う)、(c) 時間中心(time_center の外挿)。値の位置は模式。
encgrid_dtwave(図 5): 時間刻みと波の高さ。developer.md §166.6 の表の値(test/nhcurrent の非静水圧の 2 構成、
test/nhsolitary の a/H = 0.28、test/nhbore の 90 s)。時間刻み 0 への外挿は、nhcurrent が 2 つの時間刻みの比から
A(0) = A(Δt/2)²/A(Δt)、ほかは細かい 2 つの時間刻みからの直線(§166.6 の「直線の外挿」)。
encgrid_tcstab(図 6): 時間中心が安定なクーラン数の上限とフルード数。developer.md §166.3 の線形解析の表(移流は
MUSCL。1 ステップの増幅率が 1 + 10⁻⁶ 以下に収まる上限)の値。
"""
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyBboxPatch
from _terms import *

G = {'ja': {'a': '(a) 8 本のエッジの通過幅(正方セル)',
            'b': '(b) セル流速 $u$ の再構成の重み',
            'axis': r'法線エッジ: $L = (1 - p_d)\,\Delta$',
            'diag': r'斜めエッジ: $L = (p_d/2)\sqrt{2}\,\Delta$',
            'notes': [r'一辺の分け方: $(1 - p_d) + 2\cdot(p_d/2) = 1$',
                      r'既定 $p_d = 2/(2+\sqrt{2}) = 0.586$ → 8 本とも $L = 0.414\,\Delta$',
                      r'$p_d = 0$: 4 近傍格子(斜めは通過幅ゼロ)'],
            'u_formula': r'$u = \frac{1}{2}\sum_k\,(\ell^{\,y}_k / n_{k,x})\,u_{n,k}$',
            'w_axis': r'東西: $\pm(1 - p_d)/2$',
            'w_diag': r'斜め: $\pm p_d/(2\sqrt{2})$',
            'notes_b': [r'一様流 $(u, 0)$ では法線成分が $\pm u$、$\pm u/\sqrt{2}$ で',
                        r'重みの和 $(1 - p_d) + p_d = 1$ → $u$ が返る',
                        r'横断方向に変わる流れでは隣の行を拾い',
                        r'$u_c = u + (p_d/4)\,\Delta^2\,\partial^2 u/\partial y^2$ の平滑化を含む']},
     'en': {'a': '(a) Passage widths of the eight edges (square cell)',
            'b': '(b) Weights of the cell-velocity reconstruction ($u$)',
            'axis': r'axis edge: $L = (1 - p_d)\,\Delta$',
            'diag': r'diagonal edge: $L = (p_d/2)\sqrt{2}\,\Delta$',
            'notes': [r'one side is shared as $(1 - p_d) + 2\cdot(p_d/2) = 1$',
                      r'default $p_d = 2/(2+\sqrt{2}) = 0.586$ → all eight $L = 0.414\,\Delta$',
                      r'$p_d = 0$: 4-neighbour grid (diagonals carry no width)'],
            'u_formula': r'$u = \frac{1}{2}\sum_k\,(\ell^{\,y}_k / n_{k,x})\,u_{n,k}$',
            'w_axis': r'east/west: $\pm(1 - p_d)/2$',
            'w_diag': r'diagonal: $\pm p_d/(2\sqrt{2})$',
            'notes_b': [r'uniform flow $(u, 0)$: normal components $\pm u$, $\pm u/\sqrt{2}$;',
                        r'the weights sum to $(1 - p_d) + p_d = 1$ → returns $u$',
                        r'a flow varying across rows samples the neighbouring rows:',
                        r'$u_c = u + (p_d/4)\,\Delta^2\,\partial^2 u/\partial y^2$ (second-order smoothing)']}}

PD = 2 / (2 + 2 ** .5)


def cell_grid(base, x0, y0, d):
    # 3x3 cells, centre cell shaded; returns centre of the central cell
    rect(base, x0 + d, y0 + d, d, d, '#eaf2fc')
    grid(base, x0, y0, 3, 3, d)
    return np.array([x0 + 1.5 * d, y0 + 1.5 * d])


def build(lang):
    t = G[lang]; fig, base = canvas(900)
    text(base, 48, 32, t['a'], 13, weight='bold'); text(base, 940, 32, t['b'], 13, weight='bold')
    # ---- (a) passage widths
    d = 170; c = cell_grid(base, 110, 95, d)
    lp, ld = (1 - PD), PD / 2
    # eight edges from the centre
    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        line(base, [c, c + d * np.array([dx, dy])], BLUE, 1.4)
    for dx, dy in [(1, 1), (-1, 1), (1, -1), (-1, -1)]:
        line(base, [c, c + d * np.array([dx, dy])], ORANGE, 1.2, ls='--')
    # passage width segments on the east side of the centre cell (x = c.x + d/2)
    xe = c[0] + d / 2
    ya, yb = c[1] - d / 2, c[1] + d / 2
    # normal (axis) share in the middle, diagonal shares at the ends
    segs = [(ya, ya + ld * d, ORANGE), (ya + ld * d, yb - ld * d, BLUE), (yb - ld * d, yb, ORANGE)]
    for y1, y2, col in segs:
        line(base, [(xe + 14, y1), (xe + 14, y2)], col, 5.0)
    text(base, xe + 26, ya + 2, r'$(p_d/2)\,\Delta$', 9, color=ORANGE)
    text(base, xe + 30, c[1] + 8, r'$(1 - p_d)\,\Delta$', 9, color=BLUE)
    text(base, xe + 26, yb - 18, r'$(p_d/2)\,\Delta$', 9, color=ORANGE)
    dot(base, c, INK)
    for i in range(3):
        for j in range(3):
            if (i, j) != (1, 1): dot(base, (110 + (i + .5) * d, 95 + (j + .5) * d))
    legend_rows(base, 48, 640, [(BLUE, '-', t['axis']), (ORANGE, '--', t['diag'])], 760, 44, 9.5)
    for i, s_ in enumerate(t['notes']):
        text(base, 48, 745 + 30 * i, s_, 9.5, color=MUTED)
    # ---- (b) reconstruction weights
    c2 = cell_grid(base, 1000, 95, d)
    text(base, 940, 628, t['u_formula'], 11)
    wa, wd = lp / 2, PD / (2 * 2 ** .5)
    labels = {(1, 0): f'+{wa:.3f}', (-1, 0): f'−{wa:.3f}', (1, 1): f'+{wd:.3f}', (1, -1): f'+{wd:.3f}',
              (-1, 1): f'−{wd:.3f}', (-1, -1): f'−{wd:.3f}', (0, 1): '0', (0, -1): '0'}
    for (dx, dy), lab in labels.items():
        p = c2 + d * np.array([dx, dy]) * .5
        col = BLUE if dy == 0 and dx != 0 else (ORANGE if dx != 0 else MUTED)
        line(base, [c2, c2 + d * np.array([dx, dy])], col, 1.2, ls='-' if dy == 0 else '--')
        # 線にかからない側へ: 軸と下の斜めは線の上、上の斜めは線の下
        above = dy >= 0
        text(base, p[0] + (8 if dx >= 0 else -8), p[1] + (-4 if above else 4), lab, 8.5, color=col,
             ha='left' if dx >= 0 else 'right', va='bottom' if above else 'top')
    dot(base, c2, INK)
    legend_rows(base, 940, 680, [(BLUE, '-', t['w_axis']), (ORANGE, '--', t['w_diag'])], 760, 44, 9.5)
    for i, s_ in enumerate(t['notes_b']):
        text(base, 940, 775 + 30 * i, s_, 9.5, color=MUTED)
    return fig


# ---------------------------------------------------------------- 共通の小物

BAND = '#eef4fc'     # エッジごとの処理の帯
BOX = '#fafaf7'      # 処理の箱
BLDG = '#b9b2a6'     # 家屋


def fit_height(fig, ax, h):
    """説明用キャンバスの高さを h ピクセルに詰める(1 データ単位 = 1 ピクセルのまま。fig_boundary と同じ)。"""
    fig.set_size_inches(fig.get_size_inches()[0], h / fig.dpi)
    ax.set_ylim(h, 0)


def rbox(ax, x, y, w, h, fill=BOX, edge=RULE, lw=1.0, z=1):
    p = FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=8', fc=fill, ec=edge, lw=lw, zorder=z)
    ax.add_patch(p)
    return p


def bullets(ax, x, y, items, width, size=9.6, gap=6, color=INK):
    """「・」付きの段落を順に置き、最後の下端の y を返す(fig_boundary と同じ)。"""
    for s in items:
        text(ax, x, y, '•', size, MUTED)
        y = mparagraph(ax, x + 16, y, s, width - 16, size, color) + gap
    return y


# ---------------------------------------------------------------- 図 1: 1 ステップの計算の順

STEP = {
    'ja': {'title': '1 ステップの計算の順(浅水流の部分)',
           'sec': '本書の節・関連ページ',
           'edge': 'エッジごと(8 方向のエッジを、セルの対ごとに 1 回)',
           'rows': [
               ('pre', '移流項 A・拡散項 D',
                'ステップの頭の流れから、エッジごとに求める。時間中心では A と、エッジ水深を作るセルの水深を'
                '半ステップ先へ外挿する', '移流項・拡散項のページ、§6.3'),
               ('edge', r'運動方程式で流速 $u_n$ を進める',
                r'圧力項 G(水位の差)と、摩擦・家屋の抗力 F(半陰。分母に置く)で '
                r'$u_n^{n+1} = (u_n^n + (A + D + G)\,\Delta t)\,/\,(1 - F\,\Delta t)$', '§5.1・§5.2'),
               ('edge', r'流量 $q = u_n h_e \phi$',
                r'エッジ水深 $h_e$ は、両側の平均を上流側の水深と高い地盤への頭打ちで抑えた値。通過率 $\phi$ は家屋に'
                r'塞がれていない割合。送り手が乾いていれば $q = 0$', '§3・§5.3'),
               ('edge', '適応的ルンゲクッタ',
                r'$q$ が前のステップから急に変わったエッジだけ、2・3 を 4 段で解き直す', '§6.1(画面の Runge 列)'),
               ('edge', '構造物・過大流出',
                '堤防・海岸堤防・畦畔のエッジは、越流の式の流量に置き換える。このエッジだけでセルの水を使い切る'
                '流量は縮める', '河道・構造物のページ、§5.3'),
               ('post', '境界の辺・非静水圧補正',
                '格子の枠の辺の流量(境界条件)と、非静水圧の圧力による流速の補正', '境界条件・非静水圧補正のページ'),
               ('post', '連続式',
                '8 本のエッジの流量で水深を進める。流出の合計が水量を超えるセルがあれば、その流出を縮めて解き直す',
                '§3・§5.3(画面の ex_flux 列)'),
               ('post', 'セル流速の再構成',
                r'エッジの流速から、セルの $(u, v)$ と $|\mathbf{V}|$ を作る。次のステップの移流・摩擦と、出力に使う',
                '§4'),
           ],
           'foot': '画面の Cn 列(§7)は、各ステップの終わりの流速と水深から求める。土砂・水質の移流など、ほかの章の処理は'
                   '省いた。'},
    'en': {'title': 'Order of one time step (shallow-water part)',
           'sec': 'Section or related page',
           'edge': 'per edge (the eight directions, once per pair of cells)',
           'rows': [
               ('pre', 'Advection A and diffusion D',
                'computed per edge from the flow at the start of the step. With time centering, A and the cell '
                'depths that form the edge depth are extrapolated half a step ahead',
                'advection and diffusion pages, §6.3'),
               ('edge', r'Advance the velocity $u_n$ by the momentum equation',
                r'with the pressure term G (water-level difference) and the friction and building drag F '
                r'(semi-implicit, in the denominator): '
                r'$u_n^{n+1} = (u_n^n + (A + D + G)\,\Delta t)\,/\,(1 - F\,\Delta t)$', '§5.1, §5.2'),
               ('edge', r'Discharge $q = u_n h_e \phi$',
                r'the edge depth $h_e$ is the mean of the two cells, capped by the upstream depth and on climbs '
                r'to higher ground; the passage ratio $\phi$ is the share not blocked by buildings. A dry sender '
                r'gives $q = 0$', '§3, §5.3'),
               ('edge', 'Adaptive Runge–Kutta',
                r'only edges whose $q$ changed abruptly from the previous step redo 2 and 3 in four stages',
                '§6.1 (Runge column)'),
               ('edge', 'Structures and excess outflow',
                'levee, seawall and paddy-bund edges take the discharge of the overflow formula. A discharge that '
                'alone would empty the cell is reduced', 'channel and structure pages, §5.3'),
               ('post', 'Boundary faces and non-hydrostatic correction',
                'discharges on the faces at the grid frame (boundary conditions) and the velocity correction by '
                'the non-hydrostatic pressure', 'boundary and non-hydrostatic pages'),
               ('post', 'Continuity equation',
                'advance the depth with the discharges of the eight edges. If a cell’s total outflow exceeds its '
                'water, its outflows are reduced and the equation is solved again', '§3, §5.3 (ex_flux column)'),
               ('post', 'Cell-velocity reconstruction',
                r'build the cell $(u, v)$ and $|\mathbf{V}|$ from the edge velocities, for the next step’s '
                r'advection and friction and for the output', '§4'),
           ],
           'foot': 'The Cn column on screen (§7) is computed from the velocity and depth at the end of each step. '
                   'Processes of other chapters, such as sediment and water-quality advection, are omitted.'}}


def build_step(lang):
    t = STEP[lang]
    fig, ax = canvas(1400)
    xn, xb, wb, xs, ws = 76, 112, 1186, 1372, 380      # 番号の中心、箱の左端と幅、節の列の左端と幅
    text(ax, 48, 26, t['title'], 12, weight='bold')
    text(ax, xs, 32, t['sec'], 9.6, MUTED)
    y = 76
    mids, band = [], None
    for i, (kind, head, desc, sec) in enumerate(t['rows']):
        if kind == 'edge' and band is None:
            band = y
            text(ax, xb, y + 10, t['edge'], 9.6, BLUE, weight='bold')
            y += 42
        top = y
        text(ax, xb + 18, top + 12, head, 10.5, weight='bold')
        bot = mparagraph(ax, xb + 18, top + 42, desc, wb - 36, 9.6)
        sb = mparagraph(ax, xs, top + 14, sec, ws, 9.6, BLUE)
        h = max(bot, sb) - top + 14
        rbox(ax, xb, top, wb, h, z=2)
        ax.add_patch(Circle((xn, top + h / 2), 17, fc=INK, ec='none', zorder=5))
        text(ax, xn, top + h / 2, str(i + 1), 10, 'white', ha='center', va='center', weight='bold')
        mids.append(top + h / 2)
        y = top + h + 12
        nxt = t['rows'][i + 1][0] if i + 1 < len(t['rows']) else None
        if kind == 'edge' and nxt != 'edge':
            rbox(ax, xb - 14, band, wb + 28 + 46, y - band + 2, BAND, 'none', z=0)
            y += 16
    # 適応的ルンゲクッタ(4)が 2・3 を解き直す
    xr = xb + wb + 22
    arrow(ax, [(xb + wb + 2, mids[3]), (xr, mids[3]), (xr, mids[1]), (xb + wb + 4, mids[1])], BLUE, 1.4, size=10)
    y += 4
    line(ax, [(48, y), (1752, y)], RULE, .9)
    y = mparagraph(ax, 48, y + 12, t['foot'], 1700, 9.0, MUTED) + 18
    fit_height(fig, ax, y)
    return fig


# ---------------------------------------------------------------- 図 3: 空隙率と通過率

PORO = {
    'ja': {'a': '(a) 空隙の中の流速と、辺の通過率', 'b': '(b) 通過率と、隣のセルの空隙率',
           'gc': r'セル $c$: $g_v = 1$(家屋なし)', 'gn': r'セル $n$: $g_v = 0.3$',
           'L': r'通過幅 $L_k$', 'u': r'$u_n$',
           'notes': [r'辺の流量 $q_k = u_n\, h_e\, \phi_k$。$u_n$ は家屋のあいだの空隙の中の流速',
                     r'通過率 $\phi_k = 2\,g_c\,g_n/(g_c + g_n)$ = 0.46(算術平均なら 0.65)',
                     r'貯留は $g_v\,\Delta x\,\Delta y\,h$。同じ量の出入りで、セル $n$ の水深は $c$ の 1/0.3 倍変わる',
                     r'一様な $g_v$ の等流では、流量は家屋のない地面の $g_v$ 倍'],
           'x': r'隣のセルの空隙率 $g_n$', 'y': r'辺の通過率 $\phi$',
           'harm': r'調和平均(本書の $\phi$)', 'arith': '算術平均(比べるため)',
           'c1': r'$g_c = 1$', 'c05': r'$g_c = 0.5$', 'ex': '(a) の例',
           'min': '$g_n$ = min_gv(0.001)で $\\phi$ = 0.002\n(算術平均は 0.50)'},
    'en': {'a': '(a) Velocity in the voids and the passage ratio of the edge',
           'b': '(b) Passage ratio versus the neighbour’s porosity',
           'gc': r'cell $c$: $g_v = 1$ (no buildings)', 'gn': r'cell $n$: $g_v = 0.3$',
           'L': r'passage width $L_k$', 'u': r'$u_n$',
           'notes': [r'edge discharge $q_k = u_n\, h_e\, \phi_k$, where $u_n$ is the velocity in the voids between buildings',
                     r'passage ratio $\phi_k = 2\,g_c\,g_n/(g_c + g_n)$ = 0.46 (0.65 with the arithmetic mean)',
                     r'storage is $g_v\,\Delta x\,\Delta y\,h$: the same exchange changes the depth of cell $n$ by '
                     r'1/0.3 times that of $c$',
                     r'in uniform flow with a uniform $g_v$, the discharge is $g_v$ times that of open ground'],
           'x': r'porosity of the neighbouring cell $g_n$', 'y': r'passage ratio of the edge $\phi$',
           'harm': r'harmonic mean (the $\phi$ of this page)', 'arith': 'arithmetic mean (for comparison)',
           'c1': r'$g_c = 1$', 'c05': r'$g_c = 0.5$', 'ex': 'example of (a)',
           'min': '$g_n$ = min_gv (0.001): $\\phi$ = 0.002\n(arithmetic mean 0.50)'}}


def build_porosity(lang):
    t = PORO[lang]
    fig, ax = canvas(690)
    text(ax, 48, 26, t['a'], 12, weight='bold')
    text(ax, 940, 26, t['b'], 12, weight='bold')
    # ---- (a) 2 つのセル(左は家屋なし、右は g_v = 0.3 の 4 棟)
    d, x0, y0, gn = 290, 110, 92, 0.3
    rect(ax, x0, y0, 2 * d, d, WATER, 'none', zorder=1)
    b = (1 - gn) ** .5 * d / 2                     # 4 棟の一辺: 4b² = (1 − g_n) d²
    for cx in (x0 + d + d / 4, x0 + d + 3 * d / 4):
        for cy in (y0 + d / 4, y0 + 3 * d / 4):
            rect(ax, cx - b / 2, cy - b / 2, b, b, BLDG, 'none', zorder=3)
    for k in range(3):
        line(ax, [(x0 + k * d, y0), (x0 + k * d, y0 + d)], RULE if k != 1 else INK, 1.0 if k != 1 else 1.2, z=4)
    line(ax, [(x0, y0), (x0 + 2 * d, y0)], RULE, 1.0, z=4)
    line(ax, [(x0, y0 + d), (x0 + 2 * d, y0 + d)], RULE, 1.0, z=4)
    lk = (1 - PD) * d                              # 法線エッジの通過幅(既定の p_d)
    xf, ym = x0 + d, y0 + d / 2
    line(ax, [(xf, ym - lk / 2), (xf, ym + lk / 2)], BLUE, 5.0, z=5)
    text(ax, xf - 12, ym - lk / 2 - 4, t['L'], 9.6, BLUE, ha='right')
    arrow(ax, [(xf - 70, ym), (xf + 70, ym)], ORANGE, 2.0, size=12, z=8)
    text(ax, xf - 70, ym - 26, t['u'], 10.5, ORANGE)
    text(ax, x0 + d / 2, y0 + d + 12, t['gc'], 9.6, ha='center')
    text(ax, x0 + 3 * d / 2, y0 + d + 12, t['gn'], 9.6, ha='center')
    bullets(ax, 48, y0 + d + 58, t['notes'], 840, 9.6)
    # ---- (b) φ と g_n
    pa = plot_axes(fig, 1030, 92, 690, 500)
    gx = np.linspace(0.001, 1, 400)
    for gc, col in ((1.0, BLUE), (0.5, ORANGE)):
        pa.plot(gx, 2 * gc * gx / (gc + gx), '-', color=col, lw=1.8)
        pa.plot(gx, (gc + gx) / 2, '--', color=col, lw=1.3)
    phi = 2 * gn / (1 + gn)
    pa.plot([gn], [phi], 'o', color=INK, ms=6, zorder=5)
    pa.plot([gn], [(1 + gn) / 2], 'o', mfc='white', mec=INK, ms=6, zorder=5)
    pa.annotate(f"{t['ex']}: {phi:.2f}", (gn, phi), (gn + .07, phi - .09), fontsize=9, color=INK,
                arrowprops=dict(arrowstyle='-', color=MUTED, lw=.8))
    pa.annotate(f'{(1 + gn) / 2:.2f}', (gn, (1 + gn) / 2), (gn - .1, (1 + gn) / 2 + .07), fontsize=9, color=INK,
                arrowprops=dict(arrowstyle='-', color=MUTED, lw=.8))
    pa.annotate(t['min'], (0.001, 0.002), (0.13, 0.06), fontsize=9, color=INK,
                arrowprops=dict(arrowstyle='-', color=MUTED, lw=.8))
    pa.set(xlabel=t['x'], ylabel=t['y'], xlim=(0, 1), ylim=(0, 1.02))
    pa.grid(color=RULE, lw=.5)
    pa.text(0.5, 0.88, t['c1'], fontsize=9.5, color=BLUE)
    pa.text(0.75, 0.56, t['c05'], fontsize=9.5, color=ORANGE, va='top')
    hs = [Line2D([], [], color=INK, lw=1.8, ls='-'), Line2D([], [], color=INK, lw=1.3, ls='--')]
    pa.legend(hs, [t['harm'], t['arith']], fontsize=9, frameon=False, loc='lower right', bbox_to_anchor=(1.0, 0.16))
    return fig


# ---------------------------------------------------------------- 図 4: 時間の段

TIME = {
    'ja': {'a': '(a) 既定: 陽的オイラー(摩擦は半陰)と、新しい流速で作る流量(前進・後退)',
           'b': '(b) 適応的ルンゲクッタ: 流量が急変したエッジだけ、4 段で解き直す',
           'c': '(c) 時間中心(f_time_center = 1): 移流項と水深を、半ステップ先へ外挿する',
           'lu': r'エッジの流速 $u_n$', 'lh': r'セルの水深 $h$', 'lA': '移流項 A\n(エッジ)', 'time': '時刻',
           'cont': '連続式', 'useh': r'$h^n$ で G・F', 'useq': r'$q = u^{n+1} h_e \phi$',
           'hcol': 'G・F の水深', 'stage': '段', 'floor': r'下限 $h^n/2$',
           'ta': r'圧力項 G と摩擦項 F は時刻 n の水深と流速で求め、連続式の流量は新しい流速 $u^{n+1}$ で作る'
                 r'(前進・後退)。この組は波の振幅を保つ。移流項 A は時刻 n の値なので、A と波の項の組は時間 1 次精度'
                 r'になる(§6.2)。',
           'tb': r'段 $l$ は時刻 n の流速から $\Delta t/a_l$($a$ = 4, 3, 2, 1)だけ進め、圧力項と摩擦項に 1 つ前の段の'
                 r'仮の水深を使う。仮の水深 $h^{(l)}$ は、両側のセルを、このエッジの段 $l$ の流量とほかのエッジの前の'
                 r'ステップの流量で $\Delta t/a_l$ だけ進めた値。A と D は時刻 n のまま。',
           'tc': r'移流項 A と、流量・摩擦項のエッジ水深 $h_e$ を作るセルの水深を、今と 1 つ前のステップの値から外挿した'
                 r'半ステップ先の値にする。A の式は 2 次のアダムス・バッシュフォース法で、水深の外挿と下限は独自。'
                 r'圧力項・拡散項と、4 段の再計算の仮の水深は変えない。'},
    'en': {'a': '(a) Default: explicit Euler (semi-implicit friction), discharge from the new velocity (forward–backward)',
           'b': '(b) Adaptive Runge–Kutta: only edges whose discharge changed abruptly are redone in four stages',
           'c': '(c) Time centering (f_time_center = 1): advection and depth extrapolated half a step ahead',
           'lu': r'edge velocity $u_n$', 'lh': r'cell depth $h$', 'lA': 'advection A\n(edge)', 'time': 'time',
           'cont': 'continuity', 'useh': r'G, F with $h^n$', 'useq': r'$q = u^{n+1} h_e \phi$',
           'hcol': 'depth in G, F', 'stage': 'stage', 'floor': r'floor $h^n/2$',
           'ta': r'The pressure term G and the friction F use the depth and velocity at time n; the continuity '
                 r'equation takes its discharge from the new velocity $u^{n+1}$ (forward–backward), a pairing that '
                 r'keeps the wave amplitude. The advection A enters at time n, so A combined with the wave terms is '
                 r'first-order in time (§6.2).',
           'tb': r'Stage $l$ advances the velocity at time n by $\Delta t/a_l$ ($a$ = 4, 3, 2, 1) with the pressure '
                 r'and friction terms on the provisional depths of the previous stage. The provisional depth '
                 r'$h^{(l)}$ advances both cells by $\Delta t/a_l$ with this edge’s stage-$l$ discharge and the other '
                 r'edges’ discharges of the previous step. A and D stay at time n.',
           'tc': r'The advection A and the cell depths that form the edge depth $h_e$ of the discharge and the '
                 r'friction take values half a step ahead, extrapolated from the current and the previous step '
                 r'(A by the second-order Adams–Bashforth method; the depth extrapolation and its floor are this '
                 r'model’s own). The pressure and diffusion terms and the provisional depths of the four stages '
                 r'are unchanged.'}}

TX = lambda s: 640 + 360 * s        # 時刻 n + s(ステップ単位)の x
XR, WR = 1150, 602                   # 右の説明の列


def time_axis(ax, y, ticks, lab):
    line(ax, [(TX(-1) - 40 if min(s for s, _ in ticks) < 0 else 330, y), (1020, y)], INK, 1.0)
    for s, name in ticks:
        line(ax, [(TX(s), y - 5), (TX(s), y + 5)], INK, 1.0)
        if name:
            text(ax, TX(s), y + 10, name, 9.6, ha='center')
    text(ax, 1030, y - 9, lab, 9.0, MUTED)


def pt(ax, x, y, filled=True, color=INK):
    ax.plot([x], [y], 'o', ms=6.5, mfc=color if filled else 'white', mec=color, mew=1.3, zorder=9)


def build_time(lang):
    t = TIME[lang]
    fig, ax = canvas(1300)
    # ---- (a) 既定
    y0 = 24
    text(ax, 48, y0, t['a'], 11, weight='bold')
    yd = y0 + 48
    yu, yh, ya = yd + 30, yd + 132, yd + 182
    text(ax, 48, yu - 10, t['lu'], 9.6, MUTED)
    text(ax, 48, yh - 10, t['lh'], 9.6, MUTED)
    for yy in (yu, yh):
        line(ax, [(330, yy), (1020, yy)], RULE, .9, z=2)
    for x, yy, lab, side in ((TX(0), yu, r'$u^n$', -1), (TX(1), yu, r'$u^{n+1}$', 1),
                             (TX(0), yh, r'$h^n$', -1), (TX(1), yh, r'$h^{n+1}$', 1)):
        pt(ax, x, yy)
        text(ax, x + 14 * side, yy, lab, 10.5, ha='left' if side > 0 else 'right', va='center')
    arrow(ax, [(TX(0) + 12, yu), (TX(1) - 12, yu)], BLUE, 1.8, size=11)
    text(ax, TX(.5), yu - 38, r'$(u^n + (A^n + D^n + G^n)\,\Delta t)\,/\,(1 - F^n\,\Delta t)$', 10, BLUE, ha='center')
    arrow(ax, [(TX(0) + 12, yh), (TX(1) - 12, yh)], ORANGE, 1.8, size=11)
    text(ax, TX(.5), yh + 12, t['cont'], 9.6, ORANGE, ha='center')
    arrow(ax, [(TX(0) + 44, yh - 10), (TX(0) + 44, yu + 10)], MUTED, 1.2, ls='--', size=9)
    text(ax, TX(0) + 54, (yu + yh) / 2 - 10, t['useh'], 9.6, MUTED)
    arrow(ax, [(TX(1) - 44, yu + 10), (TX(1) - 44, yh - 10)], ORANGE, 1.4, size=9)
    text(ax, TX(1) - 54, (yu + yh) / 2 - 10, t['useq'], 9.6, ORANGE, ha='right')
    time_axis(ax, ya, [(0, r'$n$'), (1, r'$n+1$')], t['time'])
    bot = mparagraph(ax, XR, yd, t['ta'], WR, 9.6)
    y0 = max(ya + 44, bot + 24)
    line(ax, [(48, y0), (1752, y0)], RULE, .9)
    # ---- (b) 4 段
    y0 += 22
    text(ax, 48, y0, t['b'], 11, weight='bold')
    yd = y0 + 82
    text(ax, 330, yd - 46, t['hcol'], 9.0, MUTED)
    hs = [r'$h^n$', r'$h^{(1)}$', r'$h^{(2)}$', r'$h^{(3)}$']
    for l, a in enumerate((4, 3, 2, 1), start=1):
        yl = yd + 32 * (l - 1)
        text(ax, 330, yl, hs[l - 1], 10, va='center')
        dt = r'$\Delta t$' if a == 1 else rf'$\Delta t/{a}$'
        text(ax, TX(0) - 16, yl, f"{t['stage']} {l}  {dt}", 9.6, ha='right', va='center')
        arrow(ax, [(TX(0), yl), (TX(1 / a), yl)], BLUE, 2.0 if a == 1 else 1.5, size=10)
        end = r'$u^{(4)} = u^{n+1}$' if a == 1 else rf'$u^{{({l})}}$'
        text(ax, TX(1 / a) + 10, yl, end, 10, va='center')
    ya = yd + 32 * 3 + 42
    time_axis(ax, ya, [(0, r'$n$'), (.25, ''), (1 / 3, ''), (.5, ''), (1, r'$n+1$')], t['time'])
    bot = mparagraph(ax, XR, y0 + 52, t['tb'], WR, 9.6)
    y0 = max(ya + 44, bot + 24)
    line(ax, [(48, y0), (1752, y0)], RULE, .9)
    # ---- (c) 時間中心
    y0 += 22
    text(ax, 48, y0, t['c'], 11, weight='bold')
    yd = y0 + 48
    text(ax, 48, yd + 26, t['lA'], 9.6, MUTED)
    text(ax, 48, yd + 112, t['lh'], 9.6, MUTED)
    for (v0, v1), lab, yb in (((22, 52), 'A', yd + 74), ((60, 38), 'h', yd + 166)):
        # 値を下端 yb から上へ測る。n − 1、n の 2 点を結ぶ直線を n + 1/2 へ延ばす
        ys = [yb - v0, yb - v1, yb - (v1 + (v1 - v0) / 2)]
        line(ax, [(TX(-1), ys[0]), (TX(.5), ys[2])], BLUE, 1.2, ls='--', z=5)
        pt(ax, TX(-1), ys[0]); pt(ax, TX(0), ys[1]); pt(ax, TX(.5), ys[2], False, BLUE)
        sup = ['n-1', 'n', 'n+1/2']
        for k, (s, yy) in enumerate(zip((-1, 0, .5), ys)):
            col = BLUE if k == 2 else INK
            if s < 0:
                text(ax, TX(s) - 12, yy, rf'${lab}^{{{sup[k]}}}$', 10.5, col, ha='right', va='center')
            else:
                text(ax, TX(s) + 12, yy + 6 if lab == 'A' else yy - 30, rf'${lab}^{{{sup[k]}}}$', 10.5, col)
        if lab == 'h':
            yf = yb - v1 / 2
            line(ax, [(TX(0) - 30, yf), (TX(.5) + 60, yf)], MUTED, 1.0, ls=':', z=4)
            text(ax, TX(.5) + 70, yf - 10, t['floor'], 9.0, MUTED)
    ya = yd + 196
    time_axis(ax, ya, [(-1, r'$n-1$'), (0, r'$n$'), (.5, r'$n+\frac{1}{2}$'), (1, r'$n+1$')], t['time'])
    yy = yd
    for f in (r'$A^{n+1/2} = A^n + \frac{1}{2}(A^n - A^{n-1})$',
              r'$h^{n+1/2} = \max(h^n + \frac{1}{2}(h^n - h^{n-1}),\ h^n/2)$'):
        text(ax, XR, yy, f, 10.5, BLUE)
        yy += 40
    bot = mparagraph(ax, XR, yy + 6, t['tc'], WR, 9.6)
    fit_height(fig, ax, max(ya + 48, bot + 24))
    return fig


# ---------------------------------------------------------------- 図 5: 時間刻みと波の高さ(developer.md §166.6)

DTW = {
    'ja': {'a': '(a) 流れの上の波(test/nhcurrent)', 'b': '(b) 孤立波(test/nhsolitary、a/H = 0.28)',
           'c': '(c) 波状段波(test/nhbore、a/H = 0.2)',
           'ya': '40 m 進む間の振幅の倍率', 'yb': '60 s の波頂の高さ / 初期の高さ', 'yc': '90 s の先頭の波の高さ / 段差',
           'x': r'時間刻み $\Delta t$ (s)', 'fol': '流れと同じ向きに進む波', 'opp': '流れに逆らう波',
           'def': '既定の形', 'ext': r'既定の形を $\Delta t$ = 0 へ外挿', 'tc': '時間中心(f_time_center = 1)'},
    'en': {'a': '(a) Waves on a current (test/nhcurrent)', 'b': '(b) Solitary wave (test/nhsolitary, a/H = 0.28)',
           'c': '(c) Undular bore (test/nhbore, a/H = 0.2)',
           'ya': 'amplitude ratio over 40 m', 'yb': 'crest height at 60 s / initial height',
           'yc': 'leading wave height at 90 s / step',
           'x': r'time step $\Delta t$ (s)', 'fol': 'wave travelling with the current',
           'opp': 'wave against the current',
           'def': 'default form', 'ext': r'default form extrapolated to $\Delta t$ = 0',
           'tc': 'time centering (f_time_center = 1)'}}

# (既定の形の Δt, 値, Δt = 0 への外挿, 時間中心の Δt, 値)
NHC = {'fol': ([0.02, 0.01], [1.0249, 0.9497], 0.8801, [0.02, 0.01], [0.8802, 0.8801]),
       'opp': ([0.02, 0.01], [0.4591, 0.5551], 0.6712, [0.02, 0.01], [0.6711, 0.6717])}
SOL = ([0.02, 0.01, 0.005], [1.101, 1.020, 0.984], 0.948, [0.02, 0.01], [0.944, 0.947])
BORE = ([0.02, 0.01, 0.005], [2.573, 2.283, 2.174], 2.065, [0.02, 0.01], [2.030, 2.056])


def dt_series(ax, data):
    xd, yd, ext, xt, yt = data
    ax.plot(xd, yd, '-o', color=BLUE, lw=1.6, ms=6, zorder=4)
    ax.plot([xd[-1], 0], [yd[-1], ext], '--', color=BLUE, lw=1.2, zorder=3)
    ax.plot([0], [ext], 'o', mfc='white', mec=BLUE, mew=1.3, ms=6.5, zorder=5, clip_on=False)
    ax.plot(xt, yt, '-s', color=ORANGE, lw=1.6, ms=6, zorder=6)


def build_dtwave(lang):
    t = DTW[lang]
    fig, ax = canvas(640)
    xs = (118, 708, 1298)
    for x, key in zip(xs, 'abc'):
        text(ax, x - 70, 26, t[key], 11, weight='bold')
    axs = [plot_axes(fig, x, 96, 430, 370) for x in xs]
    for name, data in NHC.items():
        dt_series(axs[0], data)
    axs[0].text(0.0005, 1.05, t['fol'], fontsize=9, color=INK, va='bottom')
    axs[0].text(0.0005, 0.405, t['opp'], fontsize=9, color=INK, va='bottom')
    dt_series(axs[1], SOL)
    dt_series(axs[2], BORE)
    for a, yl, lim in zip(axs, ('ya', 'yb', 'yc'), ((0.38, 1.1), (0.92, 1.12), (2.0, 2.62))):
        a.set(xlabel=t['x'], ylabel=t[yl], xlim=(-0.0006, 0.0215), ylim=lim)
        a.set_xticks([0, 0.005, 0.01, 0.015, 0.02])
        a.grid(color=RULE, lw=.5)
    hs = [Line2D([], [], color=BLUE, lw=1.6, marker='o', ms=6),
          Line2D([], [], color=BLUE, lw=1.2, ls='--', marker='o', mfc='white', mec=BLUE, ms=6.5),
          Line2D([], [], color=ORANGE, lw=1.6, marker='s', ms=6)]
    fig.legend(hs, [t['def'], t['ext'], t['tc']], loc='lower center', bbox_to_anchor=(0.5, 0.0), ncol=3,
               frameon=False, fontsize=9.5)
    return fig


# ---------------------------------------------------------------- 図 6: 時間中心の安定なクーラン数(developer.md §166.3)

TCS = {
    'ja': {'x': r'フルード数 $Fr = U/\sqrt{gh}$', 'y': '安定なクーラン数の上限',
           'up': 'エッジ水深 = 上流側の水深(f_hcap_upwind = 2)', 'mean': 'エッジ水深 = 両側の平均(f_hcap_upwind = 0)',
           'w5': '0.5: 警告の閾値(§7)', 'w4': '0.4: 摩擦の弱い射流の目安', 'sub': '常流', 'sup': '射流',
           'above': '線より上のクーラン数では不安定',
           'notes': ['1 次元・一様流・摩擦なしの線形解析(独自)。移流は MUSCL。1 ステップの増幅率が 1 + 10⁻⁶ 以下に'
                     '収まるクーラン数の上限',
                     '既定の f_hcap_upwind = 1 は、辺ごとに 2 つを切り替える(流れの向きに水深が増える辺で上流側、減る辺で'
                     '両側の平均)ので、この解析には入らない',
                     '上限を超えると、既定の形よりずっと速く不安定になる(f_hcap_upwind = 2・Fr = 1・クーラン数 0.8 で、'
                     '1 ステップに 1.44 倍。既定の形は 1.05 倍)',
                     '摩擦が強い所では、上限を超えても乱れが出ないことがあるが、当てにしない(§6.4)']},
    'en': {'x': r'Froude number $Fr = U/\sqrt{gh}$', 'y': 'stable upper limit of the Courant number',
           'up': 'edge depth = upstream depth (f_hcap_upwind = 2)', 'mean': 'edge depth = two-sided mean (f_hcap_upwind = 0)',
           'w5': '0.5: warning threshold (§7)', 'w4': '0.4: guide for weak-friction supercritical flow',
           'sub': 'subcritical', 'sup': 'supercritical', 'above': 'unstable above the lines',
           'notes': ['one-dimensional, uniform flow, no friction: a linear analysis of this model’s own, with MUSCL '
                     'advection. The limit keeps the growth of one step at 1 + 10⁻⁶ or less',
                     'the default f_hcap_upwind = 1 switches between the two edge by edge (upstream where the depth '
                     'grows along the flow, the mean where it falls), so it is outside this analysis',
                     'beyond the limit, the scheme becomes unstable much faster than the default form '
                     '(f_hcap_upwind = 2, Fr = 1, Courant number 0.8: 1.44 per step; the default form 1.05)',
                     'where friction is strong, a run may stay smooth above the limit; do not rely on it (§6.4)']}}

FR = [0.1, 0.5, 1, 2, 3, 5, 8, 12, 20, 50]
C_UP = [0.91, 0.75, 0.66, 0.60, 0.57, 0.54, 0.52, 0.52, 0.51, 0.50]
C_MEAN = [0.63, 0.63, 0.63, 0.63, 0.63, 0.58, 0.50, 0.38, 0.27, 0.14]


def build_tcstab(lang):
    t = TCS[lang]
    fig, ax = canvas(640)
    pa = plot_axes(fig, 120, 40, 900, 500)
    pa.semilogx(FR, C_UP, '-o', color=BLUE, lw=1.8, ms=6, label=t['up'], zorder=4)
    pa.semilogx(FR, C_MEAN, '--s', color=ORANGE, lw=1.6, ms=6, label=t['mean'], zorder=4)
    pa.axhline(0.5, color=INK, lw=1.0, ls=':')
    pa.axhline(0.4, color=MUTED, lw=1.0, ls=':')
    pa.axvline(1.0, color=RULE, lw=1.0)
    pa.text(0.105, 0.505, t['w5'], fontsize=9, color=INK, va='bottom')
    pa.text(0.105, 0.405, t['w4'], fontsize=9, color=MUTED, va='bottom')
    pa.text(0.9, 0.97, t['sub'], fontsize=9, color=MUTED, ha='right', va='top')
    pa.text(1.1, 0.97, t['sup'], fontsize=9, color=MUTED, ha='left', va='top')
    pa.text(3.2, 0.82, t['above'], fontsize=9, color=MUTED)
    pa.set(xlabel=t['x'], ylabel=t['y'], xlim=(0.08, 65), ylim=(0, 1.0))
    pa.set_xticks(FR)
    pa.set_xticklabels([f'{v:g}' for v in FR])
    pa.minorticks_off()
    pa.grid(color=RULE, lw=.5)
    pa.legend(fontsize=9, frameon=False, loc='lower left')
    bullets(ax, 1110, 52, t['notes'], 642, 9.6)
    return fig


def draw(lang):
    out = []
    with drawing_style():
        out.append(export(build_step(lang), 'encgrid_step', lang))
        out.append(export(build(lang), 'encgrid_geometry', lang))
        out.append(export(build_porosity(lang), 'encgrid_porosity', lang))
        out.append(export(build_time(lang), 'encgrid_time', lang))
        out.append(export(build_dtwave(lang), 'encgrid_dtwave', lang))
        out.append(export(build_tcstab(lang), 'encgrid_tcstab', lang))
    return out[-1]
