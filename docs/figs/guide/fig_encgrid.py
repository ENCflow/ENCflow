"""ENC 格子と時間積分の解説(docs/users_guide/encgrid.md)の図。

Regenerate only this page with make_guide_figs.py encgrid. 図の番号は encgrid.md の順。

encgrid_step(図 1): 1 ステップの計算の順と、本書の節。m_swflow_enc_calc の呼び出しの順(adv_prepare・time_center・
diff_prepare → momentum(calc_kth_momentum がエッジごとに calc_kth_flux・適応的ルンゲクッタ・bank_wall など・
エッジごとの過大流出の抑制)→ boundary_uvmn → nh_project → continuous と scale_cell_outflow → complete)に合わせる。
土砂・水質の移流など、ほかの章の処理は省く。
encgrid_geometry(図 2): 8 本のエッジの通過幅と、セル流速の再構成の重み(init_weights)。
encgrid_porosity(図 3): 家屋の空隙率 g_v の貯留と、辺の通過率 φ(両側の空隙率の調和平均。gv_edge)。(a) の家屋の
配置は模式(面積の割合 1 − g_v だけを合わせた 4 棟)。(b) は式の曲線。
encgrid_front(図 4): 乾いた床へ進む前縁と、段を落ちた先が空のセル(encgrid.md §5.3)。(a) は test/dryfront の axis の
t = 1 s の水深(FRONT_H。値の出どころはその注釈)と Ritter の解、(b) は既定の計算で前縁の斜めのエッジの側方面の流量が
届かない仕組み(developer.md §194.1。検査体積の形は移流項の解説 §4.2)、(c) は f_front_velocity = 1 の置き換えの条件
(calc_kth_momentum・flow_target_dry)、(d) はエッジ水深の平均と頭打ち(cap_he_upwind)と、developer.md §191.6 の比。
encgrid_time(図 5): 時間の段。(a) 既定(陽的オイラー。圧力項・摩擦項は時刻 n の水深、連続式は新しい流速の流量 =
前進・後退。r は friction_step の係数)、(b) f_adaptive_runge = 1 の 4 段の再計算(calc_kth_flux の a = (4, 3, 2, 1)。段 l は時刻 n の流速から Δt/a_l 進め、圧力項・
摩擦項に 1 つ前の段の仮の水深を使う)、(c) 時間中心(time_center の外挿)。値の位置は模式。
encgrid_dtwave(図 6): 時間刻みと波の高さ。developer.md §166.6 の表の値(test/nhcurrent の非静水圧の 2 構成、
test/nhsolitary の a/H = 0.28、test/nhbore の 90 s)。時間刻み 0 への外挿は、nhcurrent が 2 つの時間刻みの比から
A(0) = A(Δt/2)²/A(Δt)、ほかは細かい 2 つの時間刻みからの直線(§166.6 の「直線の外挿」)。
encgrid_tcstab(図 7): 時間中心が安定なクーラン数の上限とフルード数。developer.md §166.3 の線形解析の表(移流は
MUSCL。1 ステップの増幅率が 1 + 10⁻⁶ 以下に収まる上限)の値。
encgrid_bore(図 8): 段波の先頭の尖りと、先頭だけに働く粘性。test/borefront の構成 line(Δx = 10 m、u0 = −1.6 m/s)の
160 s 後の値(BH_*・BNU・BU。値の出どころはその注釈)。(b) の移流項の数値粘性は、1 次風上の上限 |u|Δx/2。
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
                r'圧力項 G(水位の差)と、摩擦・家屋の抗力 F(分母に置く)で '
                r'$u_n^{n+1} = (r\,u_n^n + (A + D + G)\,\Delta t)\,/\,(r - F\,\Delta t)$。'
                r'r は、1 ステップの中で流速が変わる分の摩擦を数える係数', '§5.1・§5.2・§6.1'),
               ('edge', r'流量 $q = u_n h_e \phi$',
                r'エッジ水深 $h_e$ は、両側の平均を上流側の水深と高い地盤への頭打ちで抑えた値。通過率 $\phi$ は家屋に'
                r'塞がれていない割合。送り手が乾いていれば $q = 0$', '§3・§5.3'),
               ('edge', '適応的ルンゲクッタ(f_adaptive_runge = 1 のときだけ)',
                r'$q$ が前のステップから急に変わったエッジの 2・3 を、4 段で解き直す', '§6.1(画面の Runge 列)'),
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
                r'(in the denominator): '
                r'$u_n^{n+1} = (r\,u_n^n + (A + D + G)\,\Delta t)\,/\,(r - F\,\Delta t)$, where r counts the friction '
                r'of the part by which the velocity changes within the step', '§5.1, §5.2, §6.1'),
               ('edge', r'Discharge $q = u_n h_e \phi$',
                r'the edge depth $h_e$ is the mean of the two cells, capped by the upstream depth and on climbs '
                r'to higher ground; the passage ratio $\phi$ is the share not blocked by buildings. A dry sender '
                r'gives $q = 0$', '§3, §5.3'),
               ('edge', 'Adaptive Runge–Kutta (only with f_adaptive_runge = 1)',
                r'edges whose $q$ changed abruptly from the previous step redo 2 and 3 in four stages',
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


# ---------------------------------------------------------------- 図 4: 乾いた床へ進む前縁と、段を落ちた先が空のセル

FRONT = {
    'ja': {'a': '(a) 前縁付近の水深(乾いた床のダム崩壊の 1 s 後。計算の値)',
           'b': '(b) 前縁へ張り出す斜めのエッジ(既定。模式図)',
           'c': '(c) f_front_velocity = 1 が流速を置き換える前縁のエッジ(模式図)',
           'd': '(d) 段を落ちた先のセルとエッジ水深(側面図。模式図)',
           'x': 'ダムからの距離 (m)', 'y': '水深 (cm)',
           'theory': '理論(Ritter の解。▼ %.2f m)', 'fv0': 'f_front_velocity = 0(既定。▼ %.2f m)',
           'fv1': 'f_front_velocity = 1(▼ %.2f m)',
           'tip': '理論の先端\n(水深 0)', 'pile': '前縁へ届かない水がたまる',
           'step': '先端の段', 'front': '▼: 前縁(水深 1 mm 以上の先端)',
           'notes_a': [r'水平で摩擦のない乾いた床。貯水の水深 0.2 m、格子 1 cm、時間刻み 0.002 s'
                       r'(test/dryfront の格子の軸の向きの水路。20 行の平均)',
                       '先端の段は、新しく濡れたセルの流速が、下流側のエッジがまだ乾いているために、流れ込むエッジの'
                       '半分ほどになり、次の前縁のエッジがその値から始まるためにできる'],
           'flow': '流れ →', 'wet': '濡れたセル', 'dry': '乾いたセル',
           'diag': '斜めのエッジ', 'axis': '軸のエッジ', 'reach': '届く', 'noreach': '届かない', 'flink': '前縁の連結',
           'notes_b': [r'エッジの流速は、検査体積(橙)へ移流で入る運動量で加速する。軸のエッジは、それを流向面'
                       r'(エッジに垂直な面)から受け取り、前縁でも届く',
                       r'斜めのエッジは、その半分ほどを側方面(エッジに平行な面)から受け取る。側方面の流量は面を横切る'
                       r' 2 本の連結(点線)から取り、前縁ではその片方が前縁の連結なので、この分がほとんど届かない',
                       r'前縁の斜めのエッジは軸のエッジの半分ほどしか加速しない。斜めのエッジは通過幅の 6 割ほどを'
                       r'受け持つので、前縁へ届く水が足りなくなる'],
           'bank': '乾いた岸', 'floor': '乾いた床',
           'tgt_w': r'$\mathbf{V}$ が向かう隣(乾いている)', 'tgt_b': r'$\mathbf{V}$ が向かう隣(濡れている)',
           'vel': r'セルの流速 $\mathbf{V}$',
           'rep': '置き換える(条件 1〜3)', 'keep': '置き換えない(= 0 と同じ)',
           'proj': '射影', 'ndir': r'辺の向き $\mathbf{n}$',
           'notes_c': ['前縁のエッジは、片側のセルだけが水深 dd 未満のエッジ。流速を置き換えるのは、濡れた側の'
                       'セルの水が乾いた側へ進んでいるとき(次の 3 つがそろうとき)',
                       None,
                       r'置き換えたエッジは、流速を $w$ から始め、移流項を 0 にして、圧力項・摩擦項などで進める'
                       r'(ENCflow 独自の簡略化)',
                       r'岸へのエッジ(セル B)は、斜めのエッジの射影が乾いた側を向いても条件 3 を満たさないので、'
                       r'= 0 と同じく決まる。流れに対して横へ広がる前縁の遅れは残る'],
           'conds': [r'条件 1: 濡れた側のセルの流速 $\mathbf{V}$ を辺の向きへ射影した $w$ が、乾いた側を向く',
                     r'条件 2: 前のステップのエッジの流速 $u_e$ が $w$ より遅い',
                     r'条件 3: $\mathbf{V}$ が向かう隣(8 方向のうち $\mathbf{V}$ との内積が最大の向き)が乾いている'],
           'd1': '段の先が空(既定)', 'd2': '段の先に水がたまる(既定)', 'd3': 'f_hcap_upwind = 2',
           'f1': r'$h_e = (h + 0)/2 = h/2$', 'f2': r'$h_e = (h + h_n)/2$', 'f3': r'$h_e = h$',
           'r1': '流量は限界流の 0.42 倍', 'r2': '水面が段の上の地盤より低くても $h_n$ が平均に入り、限界流に戻る(1.0 倍ほど)',
           'r3': '限界流を通す(1.02 倍)。洪水波を速く鋭くする向きにも効く', 'empty': '空',
           'note_d': '既定のエッジ水深は、両側のセルの水深(それぞれの地盤から測る)の平均を、上流側の水深 $h$ で頭打ち'
                     'したもの。倍率は、池(水深 5 cm)の端の先に高さ 10 cm の段を置いた試算の流量と、Ritter の解の'
                     'ダムの位置の流量(限界流)の比(developer.md §191.6)'},
    'en': {'a': '(a) Depth near the front (dry-bed dam break, 1 s; computed values)',
           'b': '(b) Diagonal edge reaching out to the front (default; schematic)',
           'c': '(c) Front edges whose velocity f_front_velocity = 1 replaces (schematic)',
           'd': '(d) Cell below a drop and the edge depth (side view; schematic)',
           'x': 'distance from the dam (m)', 'y': 'depth (cm)',
           'theory': 'theory (Ritter’s solution; ▼ %.2f m)', 'fv0': 'f_front_velocity = 0 (default; ▼ %.2f m)',
           'fv1': 'f_front_velocity = 1 (▼ %.2f m)',
           'tip': 'theoretical tip\n(depth 0)', 'pile': 'water held back\nfrom the front',
           'step': 'step at the tip', 'front': '▼: front (tip with a depth of 1 mm or more)',
           'notes_a': [r'horizontal, frictionless dry bed; reservoir 0.2 m deep, 1 cm grid, time step 0.002 s '
                       r'(the channel along the grid axis of test/dryfront; mean of 20 rows)',
                       'the step at the tip forms because the velocity of a newly wetted cell is about half that of '
                       'the edge flowing into it, its downstream edge being still dry, and the next front edge '
                       'starts from that value'],
           'flow': 'flow →', 'wet': 'wet cells', 'dry': 'dry cells',
           'diag': 'diagonal edge', 'axis': 'axis edge', 'reach': 'arrives', 'noreach': 'hardly arrives',
           'flink': 'front link',
           'notes_b': [r'an edge velocity is accelerated by the momentum that advection carries into its control '
                       r'volume (orange). An axis edge receives it through a flow-direction face (normal to the '
                       r'edge), which still works at the front',
                       r'a diagonal edge receives about half of it through a lateral face (parallel to the edge). '
                       r'The flux of a lateral face is taken from the two links crossing it (dotted); at the front '
                       r'one of them is a front link, so this part hardly arrives',
                       r'a diagonal edge at the front accelerates only about half as much as an axis edge. The '
                       r'diagonal edges carry about 60 % of the passage width, so too little water reaches the '
                       r'front'],
           'bank': 'dry bank', 'floor': 'dry bed',
           'tgt_w': r'target of $\mathbf{V}$ (dry)', 'tgt_b': r'target of $\mathbf{V}$ (wet)',
           'vel': r'cell velocity $\mathbf{V}$',
           'rep': 'replaced (conditions 1–3)', 'keep': 'not replaced (as with = 0)',
           'proj': 'projection', 'ndir': r'edge direction $\mathbf{n}$',
           'notes_c': ['a front edge is an edge with only one of its two cells below the depth dd. Its velocity is '
                       'replaced while the water of the wet cell is heading to the dry side, that is, when all '
                       'three of the following hold:',
                       None,
                       r'a replaced edge starts its velocity from $w$, sets the advection term to 0, and is '
                       r'advanced by the pressure term, the friction term and the others (a simplification of '
                       r'ENCflow’s own)',
                       r'the edges to the bank (cell B) fail condition 3 even where the projection onto a diagonal '
                       r'edge points to the dry side, so they are determined as with = 0. The lag of a front '
                       r'spreading sideways to the flow remains'],
           'conds': [r'condition 1: the projection $w$ of the velocity $\mathbf{V}$ of the wet cell onto the edge '
                     r'direction points to the dry side',
                     r'condition 2: the edge velocity of the previous step $u_e$ is slower than $w$',
                     r'condition 3: the neighbour that $\mathbf{V}$ points to (of the 8 directions, the one with '
                     r'the largest inner product with $\mathbf{V}$) is dry'],
           'd1': 'empty cell below the drop (default)', 'd2': 'water collected below the drop (default)',
           'd3': 'f_hcap_upwind = 2',
           'f1': r'$h_e = (h + 0)/2 = h/2$', 'f2': r'$h_e = (h + h_n)/2$', 'f3': r'$h_e = h$',
           'r1': 'discharge 0.42 times the critical flow',
           'r2': '$h_n$ enters the mean even though its surface is lower than the ground above the drop, and the '
                 'discharge returns to the critical flow (about 1.0 times)',
           'r3': 'passes the critical flow (1.02 times); also makes flood waves faster and sharper',
           'empty': 'empty',
           'note_d': 'The default edge depth is the mean of the depths of the two cells (each measured from its own '
                     'ground), capped by the upstream depth $h$. The ratios are the discharge of a test with a '
                     '10 cm drop beyond the end of a pond 5 cm deep, divided by the discharge of Ritter’s solution at '
                     'the dam (the critical flow; developer.md §191.6)'}}

# test/dryfront の格子の軸の向きの水路(axis。20 行の平均)の t = 1 s の水深。./Run.sh の result_axis_fv0・fv1 の
# H0004 から、ダムからの距離 0.905 m から 1 cm ごと(セルの中心)、単位 0.1 mm。最後の値より先は 0
FRONT_S0 = 0.905
FRONT_H = {0: ('410 406 403 399 393 386 383 383 385 388 392 399 408 420 433 446 457 466 472 477 480 482 482 483 482 '
               '482 482 482 482 481 479 478 477 476 475 475 475 476 477 478 478 476 475 474 471 464 455 433 354 244 '
               '198 193 194 193 192 191 190 186 177 169 164 161 162 170 176 160 137 120 114 109 104 103 105 115 86 '
               '36 5'),
           1: ('409 404 399 396 394 389 383 379 378 377 372 365 360 358 359 355 348 340 337 337 338 332 324 317 314 '
               '315 316 310 302 294 291 293 295 290 281 273 269 269 273 271 263 254 248 246 248 252 247 237 229 224 '
               '223 227 231 225 215 206 201 200 204 210 206 195 185 178 176 178 185 188 179 168 160 157 157 161 169 '
               '172 165 157 152 150 151 155 160 164 163 160 158 157 158 160 162 165 168 167 165 164 163 162 164 167 '
               '170 170 167 164 163 176 199 165 79 16')}
FRONT_G, FRONT_H0 = 9.8, 0.2           # test/dryfront の gg と貯水の水深
CVF = '#fdeee6'                        # 検査体積の塗り
BANKF = '#efe8dc'                      # 岸(乾いた高い地盤)


def front_profile(fv, s_end=2.95):
    v = [int(x) for x in FRONT_H[fv].split()]
    s = FRONT_S0 + 0.01 * np.arange(int(round((s_end - FRONT_S0) / 0.01)) + 1)
    h = np.zeros(len(s))
    h[:len(v)] = np.array(v) * 1e-4
    return s, h


def build_front(lang):
    t = FRONT[lang]
    fig, ax = canvas(1700)
    # ================= (a) 前縁付近の水深(計算の値)
    text(ax, 48, 24, t['a'], 11, weight='bold')
    pa = plot_axes(fig, 128, 84, 700, 340)
    c0 = (FRONT_G * FRONT_H0) ** .5
    st = np.linspace(0.9, 2 * c0, 400)
    pa.plot(st, 100 * (2 * c0 - st) ** 2 / (9 * FRONT_G), '-', color=INK, lw=1.5,
            label=t['theory'] % (2 * c0 - 3 * (FRONT_G * 1e-3) ** .5), zorder=3)
    fronts = {'th': 2 * c0 - 3 * (FRONT_G * 1e-3) ** .5}          # 理論の水深 1 mm の位置
    for fv, col in ((0, ORANGE), (1, BLUE)):
        s, h = front_profile(fv)
        fronts[fv] = s[np.nonzero(h >= 1e-3)[0].max()]
        pa.plot(s, 100 * h, '-', color=col, lw=1.6, label=t['fv%d' % fv] % fronts[fv], zorder=4)
    for key, col in ((0, ORANGE), (1, BLUE), ('th', INK)):
        pa.plot([fronts[key]], [0.22], 'v', color=col, ms=7, zorder=6, clip_on=False)
    pa.annotate(t['tip'], (2 * c0, 0), (2.8, 1.25), fontsize=9, color=INK, ha='center', va='bottom',
                arrowprops=dict(arrowstyle='-', color=MUTED, lw=.8))
    pa.annotate(t['pile'], (1.2, 4.85), (0.95, 5.6), fontsize=9, color=INK, va='center',
                arrowprops=dict(arrowstyle='-', color=MUTED, lw=.8))
    pa.annotate(t['step'], (2.0, 1.8), (2.13, 2.6), fontsize=9, color=INK, va='bottom',
                arrowprops=dict(arrowstyle='-', color=MUTED, lw=.8))
    pa.set(xlabel=t['x'], ylabel=t['y'], xlim=(0.9, 2.95), ylim=(0, 6.0))
    pa.grid(color=RULE, lw=.5)
    pa.legend(fontsize=9, frameon=False, loc='upper right', bbox_to_anchor=(1.0, 1.0))
    pa.text(2.93, 3.9, t['front'], fontsize=9, color=MUTED, ha='right', va='top')
    ya = bullets(ax, 48, 500, t['notes_a'], 800, 9.4)

    # ================= (b) 前縁へ張り出す斜めのエッジ(既定)
    xb0, yb0, d, ncol, nrow = 950, 112, 88, 6, 4
    text(ax, 930, 24, t['b'], 11, weight='bold')

    def cb(i, j):                       # 列 i、行 j(下から)のセルの中心
        return np.array([xb0 + (i + .5) * d, yb0 + (nrow - j - .5) * d])
    rect(ax, xb0, yb0, 3 * d, nrow * d, WATER, zorder=1)
    grid(ax, xb0, yb0, ncol, nrow, d)
    text(ax, xb0 + 1.5 * d, yb0 - 8, t['wet'] + '   ' + t['flow'], 9.2, BLUE, ha='center', va='bottom')
    text(ax, xb0 + 4.5 * d, yb0 - 8, t['dry'], 9.2, MUTED, ha='center', va='bottom')
    # 斜めのエッジ c(2, 1) → n(3, 2) の検査体積と、側方面(北西)を横切る 2 本の連結
    c, n = cb(2, 1), cb(3, 2)
    m = (c + n) / 2
    tv = (n - c) / np.hypot(*(n - c))                 # エッジの向き(北東)
    lv = np.array([-1.0, -1.0]) / 2 ** .5             # 北西(画面の左上)
    hl, hw = np.hypot(*(n - c)) / 2, d / 2 ** .5 / 2
    cv = [m + sx * hl * tv + sy * hw * lv for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    ax.add_patch(Polygon(cv, closed=True, fc=CVF, ec=ORANGE, lw=1.4, zorder=3))
    line(ax, [c, n], INK, 1.0, z=4)
    edge(ax, m, ORANGE, diag=True)
    text(ax, m[0] + 52, m[1] + 18, t['diag'], 9.2, ORANGE, va='center')
    line(ax, [c, cb(1, 2)], GREEN, 1.5, ls=':', z=5)
    line(ax, [n, cb(2, 3)], MUTED, 1.5, ls=':', z=5)
    pl = (n + cb(2, 3)) / 2
    text(ax, pl[0] + 14, pl[1], t['flink'], 9.2, MUTED, va='center')
    # 流向面 c から入る(届く)・側方面から入る(ほとんど届かない)
    p0 = c - 46 * tv
    arrow(ax, [p0, c + 6 * tv], ORANGE, 2.0, size=11, z=9)
    text(ax, p0[0] - 6, p0[1] + 4, t['reach'], 9.2, ORANGE, ha='right', va='center')
    pf = m + hw * lv
    p1 = pf + 44 * lv
    arrow(ax, [p1, pf - 4 * lv], MUTED, 1.6, ls='--', size=11, z=9)
    text(ax, p1[0] - 4, p1[1] - 4, t['noreach'], 9.2, MUTED, ha='right', va='bottom')
    # 軸のエッジ (2, 0) → (3, 0) の検査体積
    ca, na = cb(2, 0), cb(3, 0)
    ma = (ca + na) / 2
    rect(ax, ca[0], ma[1] - d / 2, d, d, CVF, ORANGE, lw=1.4, zorder=3)
    line(ax, [ca, na], INK, 1.0, z=4)
    edge(ax, ma, ORANGE)
    text(ax, ma[0] + 54, ma[1] - 28, t['axis'], 9.2, ORANGE, va='center')
    p2 = ca - (46, 0)
    arrow(ax, [p2, ca + (6, 0)], ORANGE, 2.0, size=11, z=9)
    text(ax, p2[0] - 4, p2[1] + 10, t['reach'], 9.2, ORANGE, ha='right', va='top')
    for i in range(ncol):
        for j in range(nrow):
            dot(ax, cb(i, j))
    yb = bullets(ax, 930, yb0 + nrow * d + 24, t['notes_b'], 830, 9.4)

    # ================= (c) f_front_velocity = 1 が置き換えるエッジ
    y1 = max(ya, yb) + 22
    line(ax, [(48, y1), (1752, y1)], RULE, .9)
    text(ax, 48, y1 + 22, t['c'], 11, weight='bold')
    xc0, yc0, d, ncol, nrow = 120, y1 + 100, 80, 6, 5

    def cc(i, j):
        return np.array([xc0 + (i + .5) * d, yc0 + (nrow - j - .5) * d])
    for j in (0, nrow - 1):
        rect(ax, xc0, yc0 + (nrow - 1 - j) * d, ncol * d, d, BANKF, zorder=1)
    rect(ax, xc0, yc0 + d, 4 * d, 3 * d, WATER, zorder=1)
    grid(ax, xc0, yc0, ncol, nrow, d)
    text(ax, xc0 + 3 * d, yc0 - 8, t['bank'], 9.2, MUTED, ha='center', va='bottom')
    text(ax, xc0 + 3 * d, yc0 + nrow * d + 8, t['bank'], 9.2, MUTED, ha='center')
    text(ax, cc(5, 2)[0], cc(5, 2)[1] + 12, t['floor'], 9.2, MUTED, ha='center')
    text(ax, xc0 - 10, yc0 + 2.5 * d, t['flow'], 9.2, MUTED, ha='right', va='center')
    W, B = (3, 2), (1, 3)
    for (i, j), lab in ((W, 'W'), (B, 'B')):
        p = cc(i, j)
        text(ax, p[0] - d / 2 + 6, p[1] + d / 2 - 4, lab, 10, INK, weight='bold', va='bottom')
        arrow(ax, [p, p + (0.38 * d, 0)], INK, 1.8, size=10, z=12)
    # W の前縁のエッジ(置き換える)と、V が向かう隣
    for di, dj in ((1, 1), (1, 0), (1, -1)):
        a, b = cc(*W), cc(W[0] + di, W[1] + dj)
        line(ax, [a, b], BLUE, 2.4, z=8)
        edge(ax, (a + b) / 2, BLUE, diag=(dj != 0))
    q = cc(W[0] + 1, W[1])
    rect(ax, q[0] - d / 2 + 4, q[1] - d / 2 + 4, d - 8, d - 8, 'none', BLUE, lw=1.3, ls='--', zorder=9)
    # B の岸へのエッジ(置き換えない)と、V が向かう隣
    for di, dj in ((-1, 1), (0, 1), (1, 1)):
        a, b = cc(*B), cc(B[0] + di, B[1] + dj)
        line(ax, [a, b], MUTED, 1.5, ls='--', z=8)
        edge(ax, (a + b) / 2, MUTED, diag=(di != 0))
    q = cc(B[0] + 1, B[1])
    rect(ax, q[0] - d / 2 + 4, q[1] - d / 2 + 4, d - 8, d - 8, 'none', MUTED, lw=1.3, ls='--', zorder=9)
    for i in range(ncol):
        for j in range(nrow):
            dot(ax, cc(i, j))
    # 凡例(線・枠・矢印)
    yl = yc0 + 250
    xl = 680
    for k, (kind, col, lab) in enumerate((('line', BLUE, t['rep']), ('dash', MUTED, t['keep']),
                                           ('box', BLUE, t['tgt_w']), ('box', MUTED, t['tgt_b']),
                                           ('arrow', INK, t['vel']))):
        yy = yl + 30 * k
        if kind == 'line':
            line(ax, [(xl, yy), (xl + 44, yy)], col, 2.4)
        elif kind == 'dash':
            line(ax, [(xl, yy), (xl + 44, yy)], col, 1.5, ls='--')
        elif kind == 'box':
            rect(ax, xl + 8, yy - 10, 28, 20, 'none', col, lw=1.3, ls='--', zorder=9)
        else:
            arrow(ax, [(xl + 4, yy), (xl + 42, yy)], col, 1.8, size=10)
        text(ax, xl + 60, yy, lab, 9.2, INK, va='center')
    ylb = yc0 + nrow * d + 40
    # 射影の作り方(挿図)
    xi0, yi0 = 690, yc0 + 6
    o = np.array([xi0 + 20, yi0 + 160])
    vv = np.array([150, 0])
    nv = np.array([1, -1]) / 2 ** .5
    foot = (vv @ nv) * nv
    line(ax, [o - 10 * nv, o + 190 * nv], MUTED, 1.0, ls='--', z=4)
    text(ax, (o + 190 * nv)[0] + 6, (o + 190 * nv)[1], t['ndir'], 9.2, MUTED, va='center')
    arrow(ax, [o, o + vv], INK, 1.8, size=11, z=10)
    text(ax, (o + vv)[0] + 6, (o + vv)[1], r'$\mathbf{V}$', 10, INK, va='center')
    line(ax, [o + vv, o + foot], MUTED, 1.0, ls=':', z=5)
    arrow(ax, [o, o + foot], BLUE, 2.4, size=11, z=11)
    text(ax, (o + foot)[0] - 8, (o + foot)[1] - 6, r'$w = \mathbf{V}\cdot\mathbf{n}$', 10, BLUE, ha='right',
         va='bottom')
    text(ax, o[0] - 20, o[1] + 16, t['proj'], 9.2, MUTED)
    # 説明(条件は字下げ)
    xn, wn = 1000, 1760 - 1000
    y = yc0 - 6
    for s_ in t['notes_c']:
        if s_ is None:
            for cond in t['conds']:
                y = mparagraph(ax, xn + 24, y, cond, wn - 24, 9.4) + 6
            continue
        text(ax, xn, y, '•', 9.4, MUTED)
        y = mparagraph(ax, xn + 16, y, s_, wn - 16, 9.4) + 6
    yc = max(y, ylb)

    # ================= (d) 段を落ちた先のセル(側面図)
    y2 = yc + 18
    line(ax, [(48, y2), (1752, y2)], RULE, .9)
    text(ax, 48, y2 + 22, t['d'], 11, weight='bold')
    yt = y2 + 70
    hw_, hd = 54, 104                                  # 上の水深 h、段の高さ(ピクセル)
    bot = yt
    for k, (key, hn, he) in enumerate((('1', 0, hw_ / 2), ('2', 0.9 * hw_, 0.95 * hw_), ('3', 0, hw_))):
        x0 = 60 + 580 * k
        text(ax, x0, yt, t['d' + key], 9.8, weight='bold')
        xm, yu, yg = x0 + 230, yt + 116, yt + 116 + hd       # 段の位置、上の地盤、下の地盤
        rect(ax, x0 + 30, yu, 200, yg + 34 - yu, SOIL, BED, lw=1.0, zorder=2)
        rect(ax, xm, yg, 200, 34, SOIL, BED, lw=1.0, zorder=2)
        rect(ax, x0 + 30, yu - hw_, 200, hw_, WATER, zorder=1)
        line(ax, [(x0 + 30, yu - hw_), (xm, yu - hw_)], BLUE, 1.2, z=4)
        if hn > 0:
            rect(ax, xm, yg - hn, 200, hn, WATER, zorder=1)
            line(ax, [(xm, yg - hn), (xm + 200, yg - hn)], BLUE, 1.2, z=4)
            vdim(ax, xm + 150, yg - hn, yg, r'$h_n$')
        else:
            text(ax, xm + 100, yg - 30, t['empty'], 9.4, MUTED, ha='center', va='center')
        vdim(ax, x0 + 80, yu - hw_, yu, r'$h$')
        dot(ax, (x0 + 130, yu - 8))
        dot(ax, (xm + 100, yg - 8))
        line(ax, [(xm, yt + 40), (xm, yg + 34)], RULE, .9, ls='--', z=3)
        line(ax, [(xm, yu), (xm, yu - he)], ORANGE, 5.0, z=8)
        text(ax, xm + 10, yu - he / 2, r'$h_e$', 10.5, ORANGE, va='center')
        arrow(ax, [(xm - 70, yu - hw_ - 18), (xm + 40, yu - hw_ - 18)], INK, 1.4, size=10, z=9)
        text(ax, xm - 76, yu - hw_ - 18, r'$q$', 10, INK, ha='right', va='center')
        yy = yg + 52
        text(ax, x0, yy, t['f' + key], 10.5, ORANGE)
        bot = max(bot, mparagraph(ax, x0, yy + 32, t['r' + key], 556, 9.4))
    yd = mparagraph(ax, 48, bot + 20, t['note_d'], 1700, 9.0, MUTED)
    fit_height(fig, ax, yd + 24)
    pa.set_position([128 / 1800, 1 - (84 + 340) / (yd + 24), 700 / 1800, 340 / (yd + 24)])   # 高さを詰めた後の位置
    return fig


def vdim(ax, x, y1, y2, label):
    """縦の寸法線(両矢印)とラベル(右)。"""
    ax.add_patch(FancyArrowPatch((x, y1), (x, y2), arrowstyle='<->', mutation_scale=9, color=ORANGE, lw=1,
                                 shrinkA=0, shrinkB=0, zorder=9))
    text(ax, x + 8, (y1 + y2) / 2, label, 10, ORANGE, va='center')


# ---------------------------------------------------------------- 図 5: 時間の段

TIME = {
    'ja': {'a': '(a) 既定: 陽的オイラーと、新しい流速で作る流量(前進・後退)',
           'b': '(b) 適応的ルンゲクッタ(f_adaptive_runge = 1): 流量が急変したエッジだけ、4 段で解き直す',
           'c': '(c) 時間中心(f_time_center = 1): 移流項と水深を、半ステップ先へ外挿する',
           'lu': r'エッジの流速 $u_n$', 'lh': r'セルの水深 $h$', 'lA': '移流項 A\n(エッジ)', 'time': '時刻',
           'cont': '連続式', 'useh': r'$h^n$ で G・F', 'useq': r'$q = u^{n+1} h_e \phi$',
           'hcol': 'G・F の水深', 'stage': '段', 'floor': r'下限 $h^n/2$',
           'ta': r'圧力項 G と摩擦項 F は時刻 n の水深と流速で求める。1 ステップの中で流速が変わる分の摩擦は、'
                 r'係数 r で数える(§6.1)。連続式の流量は新しい流速 $u^{n+1}$ で作る(前進・後退)。この組は波の振幅を保つ。移流項 A は時刻 n の値なので、A と波の項の組は時間 1 次精度'
                 r'になる(§6.2)。',
           'tb': r'段 $l$ は時刻 n の流速から $\Delta t/a_l$($a$ = 4, 3, 2, 1)だけ進め、圧力項と摩擦項に 1 つ前の段の'
                 r'仮の水深を使う。仮の水深 $h^{(l)}$ は、両側のセルを、このエッジの段 $l$ の流量とほかのエッジの前の'
                 r'ステップの流量で $\Delta t/a_l$ だけ進めた値。A と D は時刻 n のまま。',
           'tc': r'移流項 A と、流量・摩擦項のエッジ水深 $h_e$ を作るセルの水深を、今と 1 つ前のステップの値から外挿した'
                 r'半ステップ先の値にする。A の式は 2 次のアダムス・バッシュフォース法で、水深の外挿と下限は独自。'
                 r'圧力項・拡散項と、4 段の再計算の仮の水深は変えない。'},
    'en': {'a': '(a) Default: explicit Euler, discharge from the new velocity (forward–backward)',
           'b': '(b) Adaptive Runge–Kutta (f_adaptive_runge = 1): only edges whose discharge changed abruptly are redone in four stages',
           'c': '(c) Time centering (f_time_center = 1): advection and depth extrapolated half a step ahead',
           'lu': r'edge velocity $u_n$', 'lh': r'cell depth $h$', 'lA': 'advection A\n(edge)', 'time': 'time',
           'cont': 'continuity', 'useh': r'G, F with $h^n$', 'useq': r'$q = u^{n+1} h_e \phi$',
           'hcol': 'depth in G, F', 'stage': 'stage', 'floor': r'floor $h^n/2$',
           'ta': r'The pressure term G and the friction F use the depth and velocity at time n; the coefficient r '
                 r'counts the friction of the part by which the velocity changes within the step (§6.1). The continuity '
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
    text(ax, TX(.5), yu - 38, r'$(r\,u^n + (A^n + D^n + G^n)\,\Delta t)\,/\,(r - F^n\,\Delta t)$', 10, BLUE, ha='center')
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


# ---------------------------------------------------------------- 図 6: 時間刻みと波の高さ(developer.md §166.6)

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


# ---------------------------------------------------------------- 図 7: 時間中心の安定なクーラン数(developer.md §166.3)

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


# ---------------------------------------------------------------- 図 8: 段波の先頭の尖りと、先頭だけに働く粘性

VIOLET = '#4a3aa7'
BOR = {
    'ja': {'a': '(a) 段波の先頭の水深', 'b': '(b) 流れを押さえる粘性の大きさ',
           'x': '解の段波の位置からの距離 (m)', 'ya': '水深 (m)', 'yb': '粘性係数 (m²/s)', 'sol': '理論の解',
           'on': '先頭だけに働く粘性(f_bore_visc = 1)', 'no': '既定(粘性なし)', 'df': '4 段の再計算(f_adaptive_runge = 1)',
           'num': '移流項の数値粘性(最大で |u|Δx/2)', 'nu': 'f_bore_visc = 1 の粘性', 'zero': '流速が 0 になる所',
           'back': 'うしろの流れ\n0.6 m/s →', 'front': '← 川の流れ\n1.6 m/s', 'dir': '段波の進む向き'},
    'en': {'a': '(a) Depth at the front of a bore', 'b': '(b) Viscosity that holds the flow',
           'x': 'distance from the bore of the solution (m)', 'ya': 'depth (m)', 'yb': 'viscosity (m²/s)',
           'sol': 'theoretical solution', 'on': 'viscosity only at the front (f_bore_visc = 1)',
           'no': 'default (no viscosity)', 'df': 'f_adaptive_runge = 1 (no viscosity)',
           'num': 'numerical viscosity of the advection term (at most |u|Δx/2)', 'nu': 'viscosity of f_bore_visc = 1',
           'zero': 'the velocity is zero here', 'back': 'flow behind\n0.6 m/s →', 'front': '← river flow\n1.6 m/s',
           'dir': 'the bore travels this way'}}

# test/borefront の Run.sh の結果(on_m16・no_m16・rk_m16 の H0032。行 5)。BNU は、on_m16 を 0.5 s ごとに書き出した計算の、
# 160 s の 1 つ前のステップとの水深の差と、セルの流速の差分から求めた ν(m_swflow_enc_diff.f90 の bore_visc の式)
BX = [-138.2 + 10.0 * i for i in range(22)]
BH_ON = [4.146, 4.153, 4.144, 4.148, 4.156, 4.137, 4.157, 4.153, 4.129, 4.175, 4.135, 4.126, 4.207, 3.953, 3.435, 3.056, 2.901,
         2.866, 2.861, 2.860, 2.860, 2.860]
BH_NO = [4.103, 4.174, 4.172, 4.070, 4.235, 4.126, 4.053, 4.331, 4.005, 4.088, 4.427, 3.781, 4.211, 4.476, 3.308, 2.929, 2.870,
         2.861, 2.860, 2.860, 2.860, 2.860]
BH_DF = [4.133, 4.120, 4.101, 4.147, 4.115, 4.084, 4.172, 4.114, 4.061, 4.213, 4.096, 4.019, 4.289, 4.044, 3.996, 4.693, 3.821,
         3.007, 2.878, 2.862, 2.860, 2.860]
BU = [0.592, 0.595, 0.588, 0.595, 0.595, 0.585, 0.602, 0.590, 0.585, 0.613, 0.573, 0.596, 0.617, 0.219, -0.560, -1.221, -1.515,
      -1.586, -1.598, -1.600, -1.600, -1.600]
BNU = [0.0, 0.108, 0.184, 0.0, 0.472, 0.0, 0.0, 1.101, 0.0, 0.0, 1.928, 0.0, 2.318, 13.718, 14.702, 8.073, 2.207, 0.370, 0.053,
       0.007, 0.001, 0.0]
BHM, BHR = 4.148, 2.860                    # 解の、段波の前後の水深 (m)


def build_bore(lang):
    t = BOR[lang]
    fig, ax = canvas(700)
    xs = (118, 1000)
    for x, key in zip(xs, 'ab'):
        text(ax, x - 70, 26, t[key], 11, weight='bold')
    pa, pb = (plot_axes(fig, x, 96, 700, 410) for x in xs)
    pa.plot([BX[0], 0, 0, BX[-1]], [BHM, BHM, BHR, BHR], '--', color=INK, lw=1.3, label=t['sol'], zorder=3)
    for h, c, m, lab, z in ((BH_ON, BLUE, 'o', 'on', 6), (BH_NO, ORANGE, 's', 'no', 5), (BH_DF, VIOLET, '^', 'df', 4)):
        pa.plot(BX, h, '-' + m, color=c, lw=1.7, ms=5.5, label=t[lab], zorder=z)
    pa.annotate('', xy=(-62, 3.35), xytext=(-98, 3.35), arrowprops=dict(arrowstyle='-|>', color=MUTED, lw=1.4))
    pa.text(-80, 3.41, t['dir'], fontsize=9, color=MUTED, ha='center', va='bottom')
    pa.set(xlabel=t['x'], ylabel=t['ya'], xlim=(-142, 76), ylim=(2.7, 4.9))
    i = next(k for k in range(len(BU)) if BU[k] > 0 >= BU[k + 1])
    x0 = BX[i] + 10.0 * BU[i] / (BU[i] - BU[i + 1])        # 流速が 0 になる所(線形)
    xu, yu = BX[:i + 1] + [x0] + BX[i + 1:], [abs(u) * 5.0 for u in BU]
    pb.plot(xu, yu[:i + 1] + [0.0] + yu[i + 1:], '-', color=ORANGE, lw=1.7, zorder=4)
    pb.plot(BX, yu, 's', color=ORANGE, ms=5.5, zorder=5)
    pb.plot(BX, BNU, '-o', color=BLUE, lw=1.7, ms=5.5, zorder=6)
    pb.axvline(x0, color=MUTED, lw=1.0, ls=':', zorder=2)
    pb.text(x0 - 3, 16.6, t['zero'], fontsize=9, color=MUTED, ha='right', va='center')
    pb.text(-100, 5.3, t['back'], fontsize=9, color=MUTED, ha='center', va='center')
    pb.text(50, 10.4, t['front'], fontsize=9, color=MUTED, ha='center', va='center')
    pb.set(xlabel=t['x'], ylabel=t['yb'], xlim=(-142, 76), ylim=(-0.4, 17.6))
    for a in (pa, pb):
        a.grid(color=RULE, lw=.5)
    ha = [Line2D([], [], color=INK, lw=1.3, ls='--')] + [
        Line2D([], [], color=c, lw=1.7, marker=m, ms=5.5) for c, m in ((BLUE, 'o'), (ORANGE, 's'), (VIOLET, '^'))]
    k = dict(loc='upper left', frameon=False, fontsize=9.2, borderaxespad=0.0)
    fig.legend(ha, [t['sol'], t['on'], t['no'], t['df']], bbox_to_anchor=(0.064, 0.155), ncol=2, **k)
    fig.legend([ha[2], ha[1]], [t['num'], t['nu']], bbox_to_anchor=(0.554, 0.155), ncol=1, **k)
    return fig


def draw(lang):
    out = []
    with drawing_style():
        out.append(export(build_step(lang), 'encgrid_step', lang))
        out.append(export(build(lang), 'encgrid_geometry', lang))
        out.append(export(build_porosity(lang), 'encgrid_porosity', lang))
        out.append(export(build_front(lang), 'encgrid_front', lang))
        out.append(export(build_time(lang), 'encgrid_time', lang))
        out.append(export(build_dtwave(lang), 'encgrid_dtwave', lang))
        out.append(export(build_tcstab(lang), 'encgrid_tcstab', lang))
        out.append(export(build_bore(lang), 'encgrid_bore', lang))
    return out[-1]
