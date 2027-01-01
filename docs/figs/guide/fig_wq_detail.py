"""水質の章(docs/users_guide/wq.md)の説明の図。物質収支の全体像(wq_budget)は fig_wq.py、解説の図(wq_models)は
fig_wq_models.py。

Regenerate only these figures with make_guide_figs.py wq_detail.

wq_mixing: 水平の混合係数の目安と数値拡散の大きさ(章の「水平の混合」)。横軸は流速 × 格子幅 uΔx。1 次風上の縦断
  uΔx(1 − Cr)/2(Cr = 0.1)は test/tracer の理論値。1 次風上の横断と MUSCL の帯・線は、標準偏差 2 セルの雲を一様な
  流れに乗せて測った値(test/scalarflux。diagonal_diffusion.md §3.5 の表の、運ぶ流量を組み替えたもの)で、横断は向きに
  よる最大(22.5°)。点は test/tracer の README の縦断の計測値(f_scalar_flux = 0)。物理の目安は、川の横断方向の混合 0.15〜0.6 h u*(Fischer ら 1979。水深 1 m・摩擦速度 0.094 m/s =
  test/tracer の水路の例)と、湖・海の水平の混合 K = 0.0103 ℓ^1.15(cm²/s、ℓ は cm。Okubo 1971)の ℓ = 1・10・100 km。
wq_dispersion: 川の分散(章の「川の分散」)。(a) 対数則の流速の分布が物質の雲を引き伸ばすしくみ(u = U[1 + (1 + ln z/h) u*/κU]、
  u*/U = 0.07)と、流れの向きに合わせた 2 つの値の働く方向の模式図。(b) test/wqdisp の構成 long・longoff の、まっすぐな
  1 セル幅の川の 10 km 先の濃度(計算結果を間引いて埋め込む)と、1 次元の移流分散の解析解。
wq_evap: 蒸発による濃縮・析出・干上がり・溶解の時間変化(章の「蒸発による濃縮と、析出・溶解」)。解説 §8 の式
  (濃縮 C = c_q/h、溶解度 C_s を超えた分を表面蓄積プール B へ、水深が移動限界水深以下で全量を B へ、
  溶解 dC/dt = (k/h)(C_s − C))を、水深 1 m・初期濃度 C_s/2 の水が蒸発 10 mm/day で干上がり、120 日目に 0.3 m の
  水が戻る例で解析的に描く(計算結果ではない)。
wq_gwpaths: 地下水で物質を運ぶ経路と水だけが動く経路(章の「地下水経由の輸送」の箇条。m_wq の浸透同伴、
  m_gwflow_lateral の同伴輸送と湧出、m_gwflow_pump の層 1 の揚水)。模式図。
wq_sewer: 下水噴出の供給側固定濃度近似(m_wq の管路連携: 噴出・陸側吐口・管路から汲むポンプの水 × wq_gwc_conc を
  地表へ入れて in_gwc_g、枡流入は f_wq_gwc_in = 1 で浸透と同じ同率移動の to_gwc_g、海側の吐口は数えない)と、
  一次減衰だけで大腸菌数が下がる速さ C(t) = C_0 10^(−t/T90)(希釈を含めない)と環境省の水浴場水質判定基準の値。
"""
from _terms import *
from matplotlib.patches import FancyBboxPatch

SAT = '#c9dcf2'      # 飽和した土(地下水)
L2 = '#ddd5c7'       # 層 2(風化基岩層)
BASE = '#bdb6aa'     # 層 2 の下の岩
SALTZ = '#a8cec7'    # 地下の塩水 zone
DEPOSIT = '#aa8123'  # 析出物(表面蓄積プール。fig_wq の B と同じ色)
GREY = '#8a8780'     # 水だけの経路
CARRY = ORANGE       # 物質も運ぶ経路


def poly(ax, pts, fill, z=2, edge='none', lw=1.0):
    ax.add_patch(Polygon(pts, closed=True, fc=fill, ec=edge, lw=lw, zorder=z))


def notes(ax, x, y, items, width, size=9.4, color=INK, gap=8, bullet='•'):
    """箇条を順に置き、最後の下端の y を返す。bullet が None なら記号なし(項目の頭に番号があるとき)。"""
    for s in items:
        if bullet:
            text(ax, x, y, bullet, size, MUTED)
            y = mparagraph(ax, x + 16, y, s, width - 16, size, color) + gap
        else:
            y = mparagraph(ax, x, y, s, width, size, color) + gap
    return y


def fit_height(fig, ax, h):
    """説明用キャンバスの高さを h ピクセルに詰める(1 データ単位 = 1 ピクセルのまま。グラフの軸は上端からの
    位置と高さを保つ。fig_nonhydro_detail と同じ)。"""
    h0 = fig.get_size_inches()[1] * fig.dpi
    boxes = [(a, a.get_position()) for a in fig.axes if a is not ax]
    fig.set_size_inches(fig.get_size_inches()[0], h / fig.dpi)
    ax.set_ylim(h, 0)
    for a, bx in boxes:
        top = (1 - bx.y1) * h0; hp = bx.height * h0
        a.set_position([bx.x0, 1 - (top + hp) / h, bx.width, hp / h])


def footer(ax, y, s, x0=48, x1=1752):
    line(ax, [(x0, y), (x1, y)], RULE, .9)
    return mparagraph(ax, x0, y + 12, s, x1 - x0, 9.0, MUTED) + 18


def style_axes(g):
    g.grid(True, color=RULE, lw=.6, which='major')
    g.set_axisbelow(True)


def key(ax, x, y, items, size=9.3, step=34, width=520, gap=8):
    """凡例: (色, 線種, 文, 種類) を縦に並べ、最後の下端の y を返す。種類 'band' は帯、'dot' は点、それ以外は線。
    文が折り返して 2 行以上になると、次の行をその下へずらす。"""
    yy = y
    for color, style, label, kind in items:
        if kind == 'band':
            rect(ax, x, yy + 4, 42, 16, fill=color, alpha=.28)
        elif kind == 'dot':
            ax.plot([x + 21], [yy + 12], 'o', ms=5.5, color=color, zorder=8)
        else:
            line(ax, [(x, yy + 12), (x + 42, yy + 12)], color, 1.9, ls=style)
        bottom = mparagraph(ax, x + 58, yy, label, width - 58, size, INK)
        yy = max(yy + step, bottom + gap)
    return yy


# ---------------------------------------------------------------- wq_mixing
TM = {'ja': {
    'title': '水平の混合係数 D(wq_diff)の目安と、輸送の数値拡散の大きさ',
    'x': '流速 × 格子幅  uΔx (m²/s)', 'y': '拡散係数 (m²/s)',
    'up_l': '1 次風上・縦断  uΔx(1 − Cr)/2(Cr = 0.1)',
    'up_t': '1 次風上・横断: 斜めの流れで最大 0.096 uΔx',
    'mu_l': 'MUSCL(既定)・縦断: 0.02〜0.10 uΔx',
    'mu_t': 'MUSCL(既定)・横断: 斜めの流れで最大 0.016 uΔx',
    'meas': 'test/tracer の縦断の計測値(u = 1 m/s、Δx = 10・20 m。f_scalar_flux = 0)',
    'river': '川の横断方向の混合 0.15〜0.6 h u*(水深 1 m・摩擦速度 0.094 m/s の例)',
    'lake': '湖・海の水平の混合(Okubo 1971。広がり ℓ = 1・10・100 km)',
    'km': ['1 km', '10 km', '100 km'],
    'notes': [
        '数値拡散より小さい D は、与えても濃度の分布をほとんど変えない(数値拡散に埋もれる)。数値拡散は流れのある'
        '所にだけ生じ、流れに比例する。横断の分は、流れが格子の軸か 45° に沿えばほぼ 0。',
        '川: u = 1 m/s を Δx = 10 m で解くと uΔx = 10 m²/s。斜めに流れる所では、MUSCL の横断の数値拡散(最大 0.16 m²/s)が'
        '川の横断方向の混合(0.014〜0.056 m²/s)の 3〜11 倍あり、混合を与えても横断の広がりはあまり変わらない。',
        '湖: 流れ 0.05 m/s を Δx = 100 m で解くと uΔx = 5 m²/s。MUSCL の数値拡散(0.1〜0.5 m²/s)より広がり 1〜10 km の'
        '混合(0.6〜8 m²/s)が大きく、wq_diff が効く。止まった水では数値拡散は 0。',
        'MUSCL の値は、標準偏差 2 セルの雲を一様な流れに乗せて測った目安(test/scalarflux)で、雲の大きさで変わる。物質を水の'
        '流量のまま運ぶと(f_scalar_flux = 0)、横断は 0.016〜0.059 uΔx(1 次風上で 0.15〜0.31 uΔx)になる。',
    ],
    'footer': '1 次風上の縦断の線は修正方程式の理論値(test/tracer の README)。物理の目安は解説 §7 の出典の式。'
              '陽解法の上限 D ≤ 約 0.35 Δx²/Δt(正方形の格子)はこの図にない。',
}, 'en': {
    'title': 'Horizontal mixing coefficient D (wq_diff): guide values and the numerical diffusion of the transport',
    'x': 'velocity × grid spacing  uΔx (m²/s)', 'y': 'diffusion coefficient (m²/s)',
    'up_l': 'first-order upwind, along the flow  uΔx(1 − Cr)/2 (Cr = 0.1)',
    'up_t': 'first-order upwind, across: up to 0.096 uΔx (oblique flow)',
    'mu_l': 'MUSCL (default), along: 0.02–0.10 uΔx',
    'mu_t': 'MUSCL (default), across: up to 0.016 uΔx (oblique flow)',
    'meas': 'measured along the flow in test/tracer (u = 1 m/s, Δx = 10 and 20 m; f_scalar_flux = 0)',
    'river': 'transverse mixing in rivers 0.15–0.6 h u* (example: depth 1 m, friction velocity 0.094 m/s)',
    'lake': 'horizontal mixing in lakes and seas (Okubo 1971; scale ℓ = 1, 10, 100 km)',
    'km': ['1 km', '10 km', '100 km'],
    'notes': [
        'A D smaller than the numerical diffusion barely changes the concentration field (it is buried). Numerical '
        'diffusion arises only where water flows, in proportion to the velocity. The part across the flow is almost 0 '
        'where the flow follows an axis of the grid or 45°.',
        'River: u = 1 m/s on Δx = 10 m gives uΔx = 10 m²/s. Where the flow is oblique to the grid, the transverse '
        'numerical diffusion of MUSCL (up to 0.16 m²/s) is 3–11 times the transverse mixing of the river '
        '(0.014–0.056 m²/s), so a given mixing changes the transverse spread little.',
        'Lake: a current of 0.05 m/s on Δx = 100 m gives uΔx = 5 m²/s. Mixing at 1–10 km scales (0.6–8 m²/s) exceeds '
        'the MUSCL numerical diffusion (0.1–0.5 m²/s), so wq_diff works. In still water the numerical diffusion is 0.',
        'The MUSCL values were measured with a cloud of 2 cells (standard deviation) in uniform flow (test/scalarflux) and '
        'depend on the size of the cloud. With f_scalar_flux = 0 the values across the flow are 0.016–0.059 uΔx '
        '(0.15–0.31 uΔx for first-order upwind).',
    ],
    'footer': 'The upwind line along the flow is the modified-equation value (test/tracer README). The physical guides are the '
              'formulas cited in §7 of the supplement. The explicit limit D ≤ about 0.35 Δx²/Δt (square grid) is not '
              'shown.',
}}

# test/tracer README の結果の表(uΔx, D)。1 次風上の縦断は Cr = 0.1・0.2 の 2 つの時間刻みを含む
TRACER_UP_L = [(10, 4.77), (10, 4.68), (10, 4.65), (10, 4.26), (10, 4.18), (10, 4.21),
               (20, 9.57), (20, 9.39), (20, 8.01)]
TRACER_MU_L = [(10, .85), (10, .76), (10, .76), (10, .40), (10, .31), (10, .28),
               (20, 1.91), (20, 1.66), (20, 1.63)]


def okubo(l_m):
    """Okubo (1971) の見かけの拡散係数 K = 0.0103 ℓ^1.15(cm²/s、ℓ は cm)を m²/s で返す(ℓ は m)。"""
    return 0.0103 * (100.0 * l_m) ** 1.15 * 1e-4


def build_mixing(lang):
    t = TM[lang]
    fig, ax = canvas(980)
    text(ax, 48, 24, t['title'], 12.5, weight='bold')
    g = plot_axes(fig, 130, 84, 960, 520)
    ud = np.logspace(-1, 3, 200)
    g.plot(ud, 0.45 * ud, color=BLUE, lw=2.0, gid='upwind-along')
    g.plot(ud, 0.096 * ud, color=BLUE, lw=1.8, ls='--', gid='upwind-across')
    g.fill_between(ud, 0.021 * ud, 0.097 * ud, color=ORANGE, alpha=.28, lw=0, gid='muscl-along')
    g.plot(ud, 0.016 * ud, color=ORANGE, lw=1.8, ls='--', gid='muscl-across')
    g.axhspan(0.15 * 0.094, 0.6 * 0.094, color=GREEN, alpha=.22, lw=0, gid='river-transverse')
    for (l, lab) in zip((1e3, 1e4, 1e5), t['km']):
        k = okubo(l)
        g.axhline(k, color=GREEN, lw=1.4, ls=':', gid=f'okubo-{lab}')
        g.text(.12, k * 1.12, lab, color=GREEN, fontsize=9, va='bottom', ha='left')
    for pts, col in [(TRACER_UP_L, BLUE), (TRACER_MU_L, ORANGE)]:
        xs, ys = zip(*pts)
        g.plot(xs, ys, 'o', ms=5, color=col, mec='white', mew=.8, zorder=6)
    g.set(xscale='log', yscale='log', xlim=(.1, 1e3), ylim=(1e-3, 1e3), xlabel=t['x'], ylabel=t['y'])
    style_axes(g)
    yk = key(ax, 130, 676, [(BLUE, '-', t['up_l'], 'line'), (BLUE, '--', t['up_t'], 'line'),
                            (ORANGE, '-', t['mu_l'], 'band'), (ORANGE, '--', t['mu_t'], 'line'),
                            (MUTED, '-', t['meas'], 'dot')], width=610)
    key(ax, 760, 676, [(GREEN, '-', t['river'], 'band'), (GREEN, ':', t['lake'], 'line')], width=520)
    y = notes(ax, 1150, 92, t['notes'], 602, size=9.4, gap=12)
    yf = footer(ax, max(y, yk) + 6, t['footer'])
    fit_height(fig, ax, yf)
    return fig


# ---------------------------------------------------------------- wq_dispersion
# test/wqdisp の構成 long(分散あり)と longoff(なし)の、まっすぐな 1 セル幅の川の 10 km 先の濃度: (時刻 分, mg/L)
DISP_ON = [
    (100, 0.00), (102, 0.00), (104, 0.00), (106, 0.00), (108, 0.00), (110, 0.00), (112, 0.00), (114, 0.00),
    (116, 0.00), (118, 0.01), (120, 0.01), (122, 0.03), (124, 0.06), (126, 0.12), (128, 0.23), (130, 0.39),
    (132, 0.64), (134, 1.00), (136, 1.48), (138, 2.08), (140, 2.79), (142, 3.60), (144, 4.44), (146, 5.27),
    (148, 6.03), (150, 6.65), (152, 7.09), (154, 7.31), (156, 7.32), (158, 7.11), (160, 6.71), (162, 6.16),
    (164, 5.50), (166, 4.80), (168, 4.08), (170, 3.39), (172, 2.76), (174, 2.19), (176, 1.71), (178, 1.30),
    (180, 0.98), (182, 0.72), (184, 0.52), (186, 0.37), (188, 0.26), (190, 0.18), (192, 0.12), (194, 0.08),
    (196, 0.05), (198, 0.03), (200, 0.02)]
DISP_OFF = [
    (144, 0.00), (145, 0.00), (146, 0.00), (147, 0.00), (148, 0.00), (149, 0.79), (150, 6.63), (151, 13.93),
    (152, 18.02), (153, 19.85), (154, 20.59), (155, 20.87), (156, 20.96), (157, 20.97), (158, 20.97),
    (159, 20.28), (160, 14.65), (161, 7.35), (162, 3.20), (163, 1.33), (164, 0.54), (165, 0.21), (166, 0.08),
    (167, 0.03), (168, 0.01), (169, 0.00), (170, 0.00), (171, 0.00), (172, 0.00), (173, 0.00), (174, 0.00),
    (175, 0.00), (176, 0.00)]
# 同じ構成の流速 (m/s)・分散係数 (m²/s)・流れ込んだ間の濃度 (mg/L)・始まりと長さ (分)(test/wqdisp/Check_wqdisp.py の long_theory)
DISP_THEORY = dict(u=1.1832, d=39.60, c0=21.13, t0=10.0, dur=10.0)

TD = {'ja': {
    'title': '川の分散(wq_disp_l・wq_disp_t)のしくみと働き',
    'a': '(a) 広がるしくみと、2 つの値の向き', 'b': '(b) 1 セル幅の川の 10 km 先の濃度',
    'side': '横から見た川', 'fast': '水面の近くは速い', 'slow': '川底の近くは遅い',
    'c1': '初めの雲', 'c2': '流速差で伸びる', 'c3': '水深方向に混ざり、長い雲になる',
    'plan': '上から見た川(格子に斜めの流れ)', 'flow': '流れ',
    'l': '流れの方向 wq_disp_l × h u*', 't': '横断の方向 wq_disp_t × h u*',
    'x': '流れ込みの始まりからの時間 (分)', 'y': '濃度 (mg/L)',
    'on': '分散あり(wq_disp_l = 200)', 'off': '分散なし', 'ex': '1 次元の移流分散の解析解',
    'notes_a': ['水深平均の計算は、上の図の流速差を失う。分散は、その広がりを、流れの方向の強い混合として足す。',
                'h u* は水深 × 摩擦速度。計算中の水深・流速・粗度からセルごとに求めるので、向きも強さも流れについて変わる。'],
    'notes_b': ['深さ 2 m・流速 1.2 m/s の川(幅 50 m、50 m のセル)に、10 分間流れ込んだ物質。'],
    'footer': '(a) は模式図。(b) は test/wqdisp の構成 long・longoff の計算結果と、同じ条件の解析解。',
}, 'en': {
    'title': 'River dispersion (wq_disp_l, wq_disp_t): how it arises and what it does',
    'a': '(a) Why the substance spreads, and the directions of the two values', 'b': '(b) Concentration 10 km downstream in a river one cell wide',
    'side': 'River seen from the side', 'fast': 'fast near the surface', 'slow': 'slow near the bed',
    'c1': 'initial cloud', 'c2': 'stretched by the shear', 'c3': 'mixed over the depth: a long cloud',
    'plan': 'River seen from above (flow oblique to the grid)', 'flow': 'flow',
    'l': 'along: wq_disp_l × h u*', 't': 'across: wq_disp_t × h u*',
    'x': 'time from the start of the release (min)', 'y': 'concentration (mg/L)',
    'on': 'with the dispersion (wq_disp_l = 200)', 'off': 'without', 'ex': 'analytical solution, 1-D advection and dispersion',
    'notes_a': ['A depth-averaged computation loses the velocity differences of the upper drawing. The dispersion puts '
                'their spreading back as a strong mixing along the flow.',
                'h u* is the depth × the shear velocity, computed in every cell from the depth, velocity and roughness of the '
                'moment, so the direction and the strength follow the flow.'],
    'notes_b': ['A substance released for 10 minutes in a river 2 m deep at 1.2 m/s (50 m wide, cells of 50 m).'],
    'footer': '(a) is schematic. (b) shows the results of the configurations long and longoff of test/wqdisp and the '
              'analytical solution for the same conditions.',
}}


def dispersion_exact(x, t):
    """1 次元の移流分散の解析解: 流れ込んだ間の濃度 c0 の流入が dur 分続いたときの、距離 x (m)・時刻 t (分) の濃度(数値積分)。"""
    q = DISP_THEORY
    tau = np.linspace(0, 1, 401)[1:] - .5 / 400
    out = np.zeros_like(t)
    for f in tau:
        s = 60.0 * (t - q['t0'] - f * q['dur'])
        ok = s > 0
        out[ok] += np.exp(-(x - q['u'] * s[ok]) ** 2 / (4 * q['d'] * s[ok])) / np.sqrt(4 * np.pi * q['d'] * s[ok])
    return q['c0'] * q['u'] * 60 * q['dur'] * out / len(tau)


def build_dispersion(lang):
    t = TD[lang]
    fig, ax = canvas(980)
    text(ax, 48, 24, t['title'], 12.5, weight='bold')
    text(ax, 48, 74, t['a'], 11, weight='bold')
    text(ax, 1010, 74, t['b'], 11, weight='bold')

    # (a) 上: 縦断面。対数則の流速の分布(深さ方向 0.02h〜h)で、雲の前後の縁がずれる
    X0, X1, ZS, ZB = 60, 900, 170, 350
    text(ax, X0, 118, t['side'], 9.6, MUTED)
    rect(ax, X0, ZS, X1 - X0, ZB - ZS, fill=WATER, zorder=1)
    rect(ax, X0, ZB, X1 - X0, 16, fill=BED, zorder=1)
    line(ax, [(X0, ZS), (X1, ZS)], BLUE, 1.2)
    zeta = np.linspace(.02, 1, 60)
    prof = 1 + .07 / .4 * (1 + np.log(zeta))
    z = ZB - zeta * (ZB - ZS)
    for q in (.06, .2, .4, .6, .8, .97):
        v = 1 + .07 / .4 * (1 + np.log(q))
        yy = ZB - q * (ZB - ZS)
        arrow(ax, [(X0 + 14, yy), (X0 + 14 + 92 * v, yy)], BLUE, lw=1.3, size=8)
    line(ax, list(zip(X0 + 14 + 92 * prof, z)), BLUE, 1.2, ls='--')

    def cloud(x0, half, shift, alpha):
        left = x0 - half + shift * (prof - 1)
        right = x0 + half + shift * (prof - 1)
        ax.add_patch(Polygon(list(zip(left, z)) + list(zip(right[::-1], z[::-1])), closed=True, fc=ORANGE, ec='none',
                             alpha=alpha, zorder=3))
    cloud(262, 16, 0, .85)
    cloud(430, 16, 210, .75)
    for k in range(9):                                   # 混ざって長くなった雲(重ねて、中央ほど濃く)
        cloud(740, 24 + 14 * k, 40, .13)
    for x, lab in ((262, t['c1']), (430, t['c2']), (740, t['c3'])):
        text(ax, x, ZB + 26, lab, 9.2, ha='center')
    text(ax, 466, ZS - 24, t['fast'], 8.8, BLUE, ha='center')
    text(ax, 512, ZB - 26, t['slow'], 8.8, BLUE, ha='center')

    # (a) 下: 平面図。格子に斜めの流れの中の雲と、2 つの値の向き
    GX, GY, D, NX, NY = 60, 470, 60, 14, 5
    text(ax, X0, 430, t['plan'], 9.6, MUTED)
    rect(ax, GX, GY, NX * D, NY * D, fill=WATER, alpha=.55, zorder=1)
    grid(ax, GX, GY, NX, NY, D)
    a = np.radians(-14)                                  # 図の y は下向きなので、右上がりは負
    e, n = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    q = np.linspace(0, 2 * np.pi, 121)
    P = np.array([GX + 128, GY + 214]); Q = P + 440 * e
    ax.add_patch(Polygon([P + 22 * (np.cos(v) * e + np.sin(v) * n) for v in q], closed=True, fc=ORANGE, ec='none', alpha=.85, zorder=4))
    for r, al in ((1.0, .28), (.66, .32), (.33, .4)):
        ax.add_patch(Polygon([Q + r * (176 * np.cos(v) * e + 46 * np.sin(v) * n) for v in q], closed=True, fc=ORANGE, ec='none',
                             alpha=al, zorder=4))
    arrow(ax, [tuple(P + 40 * e), tuple(Q - 196 * e)], BLUE, lw=1.8)
    m = P + 118 * e
    text(ax, m[0], m[1] + 14, t['flow'], 9.4, BLUE, ha='center')
    for v, L in ((e, 176), (-e, 176), (n, 46), (-n, 46)):
        arrow(ax, [tuple(Q), tuple(Q + L * v)], INK, lw=1.2, size=9)
    text(ax, *(Q + 100 * e - 40 * n + np.array([0, -28])), t['l'], 9.8, ha='center')
    text(ax, *(Q + 62 * n + np.array([60, 4])), t['t'], 9.8, ha='center')
    y1 = notes(ax, 60, GY + NY * D + 24, t['notes_a'], 840, size=9.4, gap=8)

    # (b) 10 km 先の濃度
    g = plot_axes(fig, 1090, 130, 650, 480)
    tm = np.linspace(100, 200, 401)
    t0 = DISP_THEORY['t0']
    for rows, col, lw, gid in ((DISP_OFF, MUTED, 1.4, 'without'), (DISP_ON, BLUE, 2.4, 'with')):
        xs, ys = zip(*rows)
        g.plot(np.array(xs) - t0, ys, color=col, lw=lw, gid=gid)
    g.plot(tm - t0, dispersion_exact(10000.0, tm), color=ORANGE, lw=1.4, ls='--', gid='analytical')
    g.set(xlim=(90, 190), ylim=(0, 24), xlabel=t['x'], ylabel=t['y'])
    style_axes(g)
    yk = key(ax, 1090, 690, [(BLUE, '-', t['on'], 'line'), (MUTED, '-', t['off'], 'line'), (ORANGE, '--', t['ex'], 'line')], width=640)
    y2 = notes(ax, 1090, yk + 8, t['notes_b'], 650, size=9.4, gap=8)
    yf = footer(ax, max(y1, y2) + 10, t['footer'])
    fit_height(fig, ax, yf)
    return fig


# ---------------------------------------------------------------- wq_evap
TE = {'ja': {
    'title': '蒸発による濃縮・析出・干上がりと、水が戻ったときの溶解(溶解度 wq_csat を与えた場合)',
    'h': '水深 $h$ (m)', 'c': '濃度 $C/C_s$', 'm': '物質の量(初めの量 = 1)', 't': '時間 (day)',
    'phase': ['① 濃縮', '② 析出', '③ 干上がり', '④ 水が戻る'],
    'dry': '水なし',
    'water': '水の中の物質(柱状量 $c_q$)', 'dep': '析出物(表面蓄積プール $B$)',
    'inst': '実線: wq_kdis を省略(飽和まで瞬時に溶ける)',
    'slow': '破線: wq_kdis = 0.01 m/day(時定数 $h/k$ = 30 日)',
    'notes': [
        '① 濃縮: 蒸発は水だけを抜く。物質は残り、濃度 $C = c_q/h$ が上がる(wq_csat がなくても同じ)。',
        '② 析出: $C$ が溶解度 $C_s$ に達すると、超えた分を表面蓄積プール $B$(分布 B0001…)へ移す。$C$ は $C_s$ のまま。',
        '③ 干上がり: 水深が移動限界水深 dd 以下になると、水の中の物質をすべて $B$ へ移す。',
        '④ 水が戻る: 未飽和の水が $B$ を溶かす。wq_kdis を省略すると飽和まで瞬時に、与えると '
        '$dC/dt = (k/h)(C_s - C)$ の速さで溶ける。戻った水が少ないと、溶けきれない $B$ が残る(この例では 4 割)。',
    ],
    'footer': '例: 水深 1 m・初期濃度 $C_s/2$ の水が蒸発 10 mm/day で干上がり、120 日目に水深 0.3 m の水が戻る'
              '(その後は蒸発なし)。解説 §8 の式をそのまま解いた曲線で、計算結果ではない。',
}, 'en': {
    'title': 'Concentration by evaporation, precipitation, drying out and dissolution when water returns (with a solubility wq_csat)',
    'h': 'depth $h$ (m)', 'c': 'concentration $C/C_s$', 'm': 'mass (initial = 1)', 't': 'time (day)',
    'phase': ['① concentrate', '② precipitate', '③ dry', '④ water returns'],
    'dry': 'no water',
    'water': 'mass in the water (column mass $c_q$)', 'dep': 'deposit (surface buildup pool $B$)',
    'inst': 'solid: wq_kdis omitted (dissolves to saturation at once)',
    'slow': 'dashed: wq_kdis = 0.01 m/day (time constant $h/k$ = 30 days)',
    'notes': [
        '① Concentrate: evaporation removes only water. The mass stays, so $C = c_q/h$ rises (with or without wq_csat).',
        '② Precipitate: once $C$ reaches the solubility $C_s$, the excess moves to the surface buildup pool $B$ (map '
        'B0001…). $C$ stays at $C_s$.',
        '③ Dry out: when the depth falls to the threshold depth dd, all the mass in the water moves to $B$.',
        '④ Water returns: unsaturated water dissolves $B$, at once up to saturation if wq_kdis is omitted, or at the rate '
        '$dC/dt = (k/h)(C_s - C)$ if it is given. With little water, part of $B$ stays undissolved (40 % in this example).',
    ],
    'footer': 'Example: water 1 m deep at $C_s/2$ dries out at an evaporation of 10 mm/day, and 0.3 m of water returns on '
              'day 120 (no evaporation afterwards). The curves solve the equations of §8 of the supplement directly; '
              'they are not model output.',
}}


def evap_series():
    """解説 §8 の式の解析解。返す値: 時刻と、水深・C/C_s・水の中の質量・析出物(初めの質量 M0 を 1)。"""
    E, h0, c0, h1, k, tr = 0.01, 1.0, 0.5, 0.3, 0.01, 120.0   # m/day, m, C0/C_s, m, m/day, day
    t1 = np.linspace(0, 100, 801)
    h = h0 - E * t1
    c = np.minimum(c0 * h0 / np.maximum(h, 1e-12), 1.0)
    m = np.minimum(1.0, h / (c0 * h0))
    c[-1] = np.nan                                           # 干上がり(水なし)
    t2 = np.linspace(tr, 200, 401)
    cap = h1 / (c0 * h0)                                     # 戻った水が溶かせる量 C_s h1 / M0 = 0.6
    c_slow = 1 - np.exp(-k * (t2 - tr) / h1)
    return dict(t1=t1, h=h, c=c, m=m, t2=t2, h1=h1, cap=cap, c_slow=c_slow, tr=tr)


def build_evap(lang):
    t = TE[lang]; s = evap_series()
    fig, ax = canvas(1000)
    text(ax, 48, 24, t['title'], 12.5, weight='bold')
    X, W = 120, 980
    gs = [plot_axes(fig, X, 110, W, 150), plot_axes(fig, X, 300, W, 150), plot_axes(fig, X, 490, W, 190)]
    ga, gb, gc = gs
    # (a) 水深
    ga.plot(np.r_[s['t1'], 100, 120, 120, 200], np.r_[s['h'], 0, 0, s['h1'], s['h1']], color=BLUE, lw=2, gid='depth')
    ga.set(ylim=(0, 1.08), ylabel=t['h'])
    # (b) 濃度
    gb.plot(s['t1'], s['c'], color=BLUE, lw=2, gid='conc')
    gb.plot([120, 200], [1, 1], color=BLUE, lw=2, gid='conc-instant')
    gb.plot(s['t2'], s['c_slow'], color=BLUE, lw=2, ls='--', gid='conc-kdis')
    gb.text(110, .5, t['dry'], ha='center', va='center', fontsize=9, color=MUTED)
    gb.set(ylim=(0, 1.12), ylabel=t['c'])
    # (c) 質量の内訳
    m_dep = 1 - s['m']
    gc.plot(np.r_[s['t1'], 120], np.r_[s['m'], 0], color=BLUE, lw=2, gid='mass-water')
    gc.plot(np.r_[s['t1'], 120], np.r_[m_dep, 1], color=DEPOSIT, lw=2, gid='mass-deposit')
    gc.plot([120, 120, 200], [0, s['cap'], s['cap']], color=BLUE, lw=2, gid='mass-water-instant')
    gc.plot([120, 120, 200], [1, 1 - s['cap'], 1 - s['cap']], color=DEPOSIT, lw=2, gid='mass-deposit-instant')
    gc.plot(s['t2'], s['cap'] * s['c_slow'], color=BLUE, lw=2, ls='--', gid='mass-water-kdis')
    gc.plot(s['t2'], 1 - s['cap'] * s['c_slow'], color=DEPOSIT, lw=2, ls='--', gid='mass-deposit-kdis')
    gc.set(ylim=(0, 1.08), ylabel=t['m'], xlabel=t['t'])
    for g in gs:
        g.set_xlim(0, 200)
        style_axes(g)
        for xv in (50, 100, 120):
            g.axvline(xv, color=MUTED, lw=.8, ls=':', zorder=1)
    for g in (ga, gb):
        g.tick_params(labelbottom=False)
    for xc, lab in zip((25, 75, 110, 160), t['phase']):
        ga.text(xc, 1.06, lab, transform=ga.get_xaxis_transform(), ha='center', va='bottom', fontsize=9.2,
                color=INK)
    k1 = key(ax, X, 760, [(BLUE, '-', t['water'], 'line'), (DEPOSIT, '-', t['dep'], 'line')], width=470)
    k2 = key(ax, X + 500, 760, [(MUTED, '-', t['inst'], 'line'), (MUTED, '--', t['slow'], 'line')], width=480)
    y = notes(ax, 1160, 110, t['notes'], 592, size=9.4, gap=12, bullet=None)
    yf = footer(ax, max(y, k1, k2) + 6, t['footer'])
    fit_height(fig, ax, yf)
    return fig


# ---------------------------------------------------------------- wq_gwpaths
TG = {'ja': {
    'title': '地下水で物質を運ぶ経路と、水だけが動く経路',
    'carry': '物質も運ぶ(汲んだ水と同じ割合。地下で水と一緒に動く濃度は Cg/(R·Hg))',
    'water': '水だけが動く(物質は動かない)',
    'lake': 'ダム・湖沼', 'river': '川', 'sea': '海', 'l1': '層 1(土層)', 'l2': '層 2(風化基岩層。f_gwlayer2)',
    'pipe': '管路層', 'salt': '地下の塩水 zone', 'out': '系外へ(out_intake_g)', 'out2': '系外へ',
    'well1': '井戸(層 1)', 'well2': '井戸(層 2)',
    'list_c': [
        '① 浸透(f_wq_infil = 1。二相分配では溶存分 f_d)。台帳 to_gw_g',
        '② 層 1 の側方流(f_gwlateral = 1)。遅延化係数 R で濃度の 1/R',
        '③ 飽和湧出で地表へ(1/R)。台帳 seep_g',
        '④ 層 1 から汲む井戸(f_gwpump、gwp_layer = 1)。系外へ(1/R)。台帳 out_intake_g',
    ],
    'list_w': [
        '⑤ 層 1 から層 2 への浸透、層 2 の側方流、層 2 から層 1 へ戻る水(清水)',
        '⑥ 層 2 から汲む井戸(gwp_layer = 2。out_intake_g に乗らない)',
        '⑦ 管路層への浸入(gwc_leak_layer = 1)と、管路から層 1 への漏水(清水)',
        '⑧ ダム・湖沼と地下水の交換',
        '⑨ 淡塩2層の地下の塩水 zone と海の出入り(f_salt_gw = 1)',
        '⑩ 蒸発散(純水だけを抜く。土の水が濃くなるのは物理的にも正しい)',
        'ほかに、地形変化で地下の容量が減った分の湧出と、堆積が取り込む保持水',
    ],
    'effect': '水だけの経路があると、層 1 の濃度 Cg/Hg は、水だけが抜ける所(⑤ の下向き・⑦ の浸入・⑩ など)で見かけ上'
              '高く、清水が入る所(⑤ の戻り・⑦ の漏水など)で低くなります。層 2・管路を通って地表へ戻る水は清水なので、'
              'f_gwlayer2 で基底流を再現する構成では、地下水経由の負荷を少なく見積もりえます。台帳はどの経路でも閉じます。',
    'footer': '模式図。地形・層の厚さ・水位は説明のための形。浸透で入った物質は、同じステップの側方流・揚水の後に'
              '地下プールへ加わる(1 ステップの遅れ)。',
}, 'en': {
    'title': 'Groundwater paths that carry matter and paths that move only water',
    'carry': 'carries matter (the same fraction as the water; underground the mobile concentration is Cg/(R·Hg))',
    'water': 'moves only water (the matter stays)',
    'lake': 'dam / lake', 'river': 'river', 'sea': 'sea', 'l1': 'layer 1 (soil)', 'l2': 'layer 2 (weathered bedrock; f_gwlayer2)',
    'pipe': 'conduit layer', 'salt': 'saltwater zone', 'out': 'out (out_intake_g)', 'out2': 'out',
    'well1': 'well (layer 1)', 'well2': 'well (layer 2)',
    'list_c': [
        '① infiltration (f_wq_infil = 1; with the two-phase partition, the dissolved fraction f_d); ledger to_gw_g',
        '② lateral flow in layer 1 (f_gwlateral = 1); with a retardation factor R, 1/R of the concentration',
        '③ saturation-excess seepage to the surface (1/R); ledger seep_g',
        '④ well pumping from layer 1 (f_gwpump, gwp_layer = 1), out of the domain (1/R); ledger out_intake_g',
    ],
    'list_w': [
        '⑤ percolation from layer 1 to layer 2, lateral flow in layer 2, and water returning from layer 2 to layer 1 (clean)',
        '⑥ well pumping from layer 2 (gwp_layer = 2; not in out_intake_g)',
        '⑦ inflow into the conduit layer (gwc_leak_layer = 1) and leakage from the conduit to layer 1 (clean)',
        '⑧ exchange between dams/lakes and groundwater',
        '⑨ exchange between the subsurface saltwater zone of the fresh-salt two-layer model and the sea (f_salt_gw = 1)',
        '⑩ evapotranspiration (removes pure water; the soil water getting saltier is physically right)',
        'also the seepage when landscape change shrinks the subsurface capacity, and the water a deposit takes in',
    ],
    'effect': 'Where water moves alone, the layer-1 concentration Cg/Hg looks higher where only water leaves (⑤ downward, '
              '⑦ inflow, ⑩ and others) and lower where clean water enters (⑤ return, ⑦ leakage and others). Water that '
              'returns to the surface through layer 2 or the conduits is clean, so a setup that reproduces baseflow with '
              'f_gwlayer2 can underestimate the load via groundwater. The ledger closes on every path.',
    'footer': 'Schematic; the terrain, layer thicknesses and water levels are drawn for illustration. Matter that '
              'infiltrates joins the subsurface pool after the lateral flow and pumping of the same step (one-step lag).',
}}


def num(ax, x, y, s, color, size=11.5):
    text(ax, x, y, s, size, color, ha='center', va='center', weight='bold')


def build_gwpaths(lang):
    t = TG[lang]
    fig, ax = canvas(1300)
    text(ax, 48, 24, t['title'], 12.5, weight='bold')
    # 断面: 地表(y は下向き)
    ground = [(48, 220), (110, 220), (140, 290), (300, 290), (330, 228), (1150, 300), (1172, 338), (1262, 338),
              (1284, 306), (1390, 310), (1520, 380), (1752, 430)]
    l1_bot = [(1752, 560), (1520, 520), (1390, 482), (48, 430)]
    l2_bot = [(1752, 690), (1390, 640), (48, 600)]
    base_bot = [(1752, 720), (48, 720)]
    poly(ax, ground + l1_bot, SOIL, z=1)
    # 地下水面(層 1 の中)
    wt = [(48, 262), (140, 275), (330, 268), (700, 290), (1000, 310), (1172, 324), (1284, 324), (1390, 336),
          (1462, 350)]
    sat_top = wt + [(1520, 380), (1752, 430)]
    poly(ax, sat_top + l1_bot, SAT, z=2)
    line(ax, wt, BLUE, 1.0, z=3)
    poly(ax, l1_bot[::-1] + l2_bot, L2, z=1)
    poly(ax, l2_bot[::-1] + base_bot, BASE, z=1)
    # 塩水 zone(層 1 の海側の下)
    poly(ax, [(1462, 352), (1520, 382), (1752, 432), (1752, 558), (1520, 518), (1330, 470)], SALTZ, z=3)
    # 表面の水: 湖・川・海
    poly(ax, [(128, 262), (316, 258), (300, 290), (140, 290)], WATER, z=4)
    line(ax, [(128, 262), (316, 258)], BLUE, 1.2, z=5)
    poly(ax, [(1166, 324), (1268, 324), (1262, 338), (1172, 338)], WATER, z=4)
    line(ax, [(1166, 324), (1268, 324)], BLUE, 1.2, z=5)
    poly(ax, [(1462, 350), (1752, 350), (1752, 430), (1520, 380)], WATER, z=4)
    line(ax, [(1462, 350), (1752, 350)], BLUE, 1.2, z=5)
    line(ax, ground, INK, 1.2, z=6)
    # 名前
    text(ax, 150, 200, t['lake'], 9.6, BLUE, weight='bold')
    text(ax, 1180, 280, t['river'], 9.6, BLUE, weight='bold')
    text(ax, 1650, 318, t['sea'], 9.6, BLUE, weight='bold')
    text(ax, 60, 380, t['l1'], 9.6, INK, weight='bold')
    text(ax, 60, 520, t['l2'], 9.6, INK, weight='bold')
    text(ax, 1555, 470, t['salt'], 9.2, '#2f6b63')
    # 管路(層 1 の中)
    ax.add_patch(FancyBboxPatch((880, 322), 200, 40, boxstyle='round,pad=0,rounding_size=20', fc='white',
                                ec=MUTED, lw=1.4, zorder=6))
    text(ax, 980, 342, t['pipe'], 9.0, MUTED, ha='center', va='center')
    # 井戸(層 1・層 2)
    for xw, ybot in ((700, 400), (790, 580)):
        line(ax, [(xw - 9, 168), (xw - 9, ybot)], INK, 1.0, z=7)
        line(ax, [(xw + 9, 168), (xw + 9, ybot)], INK, 1.0, z=7)
        rect(ax, xw - 9, ybot - 40, 18, 40, fill='white', edge=INK, lw=1.0, hatch='////', zorder=6)
        rect(ax, xw - 9, 168, 18, ybot - 208, fill='white', edge='none', zorder=6)
        rect(ax, xw - 20, 150, 40, 20, fill='#f4f3f0', edge=INK, lw=1.0, zorder=8)
    text(ax, 676, 150, t['well1'], 8.8, INK, ha='right')
    text(ax, 814, 150, t['well2'], 8.8, INK)
    # 物質も運ぶ経路
    arrow(ax, [(480, 150), (480, 290)], CARRY, lw=2.4, z=9); num(ax, 456, 214, '①', CARRY)
    for x in (440, 520):
        line(ax, [(x, 150), (x - 8, 172)], BLUE, 1.0, z=8); line(ax, [(x + 20, 158), (x + 12, 180)], BLUE, 1.0, z=8)
    arrow(ax, [(360, 360), (1150, 400)], CARRY, lw=2.4, z=9); num(ax, 600, 352, '②', CARRY)
    arrow(ax, [(1217, 410), (1217, 334)], CARRY, lw=2.4, z=9); num(ax, 1240, 380, '③', CARRY)
    arrow(ax, [(700, 380), (700, 160), (700, 104)], CARRY, lw=2.4, z=9); num(ax, 676, 300, '④', CARRY)
    text(ax, 688, 92, t['out'], 8.6, CARRY, ha='right')
    # 水だけの経路
    arrow(ax, [(560, 440), (560, 520)], GREY, lw=2.0, ls='--', z=9)
    arrow(ax, [(600, 560), (1100, 590)], GREY, lw=2.0, ls='--', z=9)
    arrow(ax, [(1130, 590), (1130, 470)], GREY, lw=2.0, ls='--', z=9)
    num(ax, 534, 480, '⑤', GREY); num(ax, 900, 600, '⑤', GREY); num(ax, 1154, 525, '⑤', GREY)
    arrow(ax, [(790, 560), (790, 104)], GREY, lw=2.0, ls='--', z=9); num(ax, 815, 520, '⑥', GREY)
    text(ax, 802, 92, t['out2'], 8.6, GREY)
    arrow(ax, [(846, 342), (878, 342)], GREY, lw=1.8, ls='--', size=9, z=9)
    arrow(ax, [(1082, 342), (1114, 342)], GREY, lw=1.8, ls='--', size=9, z=9)
    num(ax, 862, 312, '⑦', GREY); num(ax, 1098, 312, '⑦', GREY)
    biarrow = dict(arrowstyle='<|-|>', mutation_scale=10, color=GREY, lw=1.8, ls='--', shrinkA=0, shrinkB=0, zorder=9)
    ax.add_patch(FancyArrowPatch((220, 292), (220, 345), **biarrow)); num(ax, 248, 318, '⑧', GREY)
    ax.add_patch(FancyArrowPatch((1640, 400), (1640, 470), **biarrow)); num(ax, 1666, 436, '⑨', GREY)
    arrow(ax, [(600, 280), (600, 168)], GREY, lw=2.0, ls='--', z=9); num(ax, 624, 200, '⑩', GREY)
    # 箇条
    y0 = 756
    line(ax, [(48, y0 + 12), (96, y0 + 12)], CARRY, 2.4)
    yc = mparagraph(ax, 108, y0, t['carry'], 740, 9.6, CARRY)
    line(ax, [(900, y0 + 12), (948, y0 + 12)], GREY, 2.0, ls='--')
    yw = mparagraph(ax, 960, y0, t['water'], 792, 9.6, GREY)
    y1 = notes(ax, 48, yc + 14, t['list_c'], 800, size=9.4, gap=8, bullet=None)
    y2 = notes(ax, 900, yw + 14, t['list_w'], 852, size=9.4, gap=8, bullet=None)
    y = max(y1, y2) + 10
    y = mparagraph(ax, 48, y, t['effect'], 1704, 9.6, INK) + 14
    yf = footer(ax, y, t['footer'])
    fit_height(fig, ax, yf)
    return fig


# ---------------------------------------------------------------- wq_sewer
TS = {'ja': {
    'title': '下水噴出の供給側固定濃度近似と、減衰だけで大腸菌数が下がる速さ',
    'a': '(a) 管路の水は一定の濃度 $C_{sew}$(wq_gwc_conc)とみなす', 'b': '(b) 一次減衰だけの大腸菌数(希釈なし)',
    'pipe': '管路(管路連続体層)の水 = 濃度 $C_{sew}$',
    'labels': ['① 枡', '② 噴出', '③ ポンプ', '④ 陸側吐口', '⑤ 海側の吐口'],
    'canal': '水路', 'sea': '海', 'flood': '氾濫水',
    'list': [
        '① 枡への流入: 水は管路へ入る。f_wq_gwc_in = 1(既定)では、同じ割合の物質を地表から除く(台帳 to_gwc_g)。'
        '0 では物質が地表に残り、残った水が濃くなる。',
        '②〜④ 人孔からの噴出・陸側吐口の放流・管路から汲むポンプ(f_pump_src = 1)の吐出: 出る水量 × $C_{sew}$ を地表へ'
        '入れる(台帳 in_gwc_g)。',
        '⑤ 海側の吐口(海域マスクの海セルに接する吐口): 下水は地表を通らずに海へ出るので、数えない。',
        '管の中の濃度・混合・到達時間は解かない(上流の枡に入った物質が下流の吐口から出ることは表さない)。'
        '地表へ出た物質は、氾濫水と一緒に移流し、一次減衰(k = ln 10 / T90)で減る。f_wq_infil = 0 で地表に残す。'
        'f_gwconduit = 1 の管路連続体層が要る。',
    ],
    'x': '噴出からの時間 (day)', 'y': '大腸菌数 (CFU/100 mL)',
    't90': ['T90 = 0.5 日', 'T90 = 1 日', 'T90 = 2 日'],
    'crit': ['B 300', 'A 100', 'AA 20'],
    'critnote': '環境省の水浴場水質判定基準: 大腸菌数の最大値が AA ≤ 20、A ≤ 100、B ≤ 300(いずれも「適」)',
    'notes_b': [
        '大腸菌で g = 10⁶ CFU と読むと、モデルの濃度 C = CFU/100 mL ÷ 100(下水 10⁶ CFU/100 mL は wq_gwc_conc = 1e4)。',
        '減衰だけで基準の 300 まで下がるのに T90 の約 3.5 倍かかる(●)。実際の濃度は、雨水・氾濫水による希釈で'
        'これより速く下がる。',
    ],
    'footer': '(a) は模式図。(b) は $C(t) = C_0\\,10^{-t/T_{90}}$($C_0$ = 10$^6$ CFU/100 mL)の曲線で、計算結果ではない。',
}, 'en': {
    'title': 'Fixed-concentration approximation of sewer surcharge, and how fast E. coli falls by decay alone',
    'a': '(a) Conduit water is taken to have a constant concentration $C_{sew}$ (wq_gwc_conc)',
    'b': '(b) E. coli under first-order decay alone (no dilution)',
    'pipe': 'water in the conduits (conduit continuum layer) = concentration $C_{sew}$',
    'labels': ['① inlet', '② surcharge', '③ pump', '④ land outfall', '⑤ sea outfall'],
    'canal': 'canal', 'sea': 'sea', 'flood': 'flood water',
    'list': [
        '① Inlet capture: the water enters the conduits. With f_wq_gwc_in = 1 (default) the same fraction of matter '
        'is removed from the surface (ledger to_gwc_g). With 0 the matter stays on the surface and the remaining '
        'water becomes more concentrated.',
        '②–④ Surcharge from manholes, discharge from land outfalls and pumps drawing from the conduits '
        '(f_pump_src = 1): the water volume × $C_{sew}$ goes onto the surface (ledger in_gwc_g).',
        '⑤ Sea outfalls (outfalls next to sea cells of the sea mask): sewage goes to the sea without passing the '
        'surface and is not counted.',
        'Concentration, mixing and travel time in the pipes are not solved (matter entering an upstream inlet does '
        'not come out at a downstream outfall). On the surface the matter is advected with the flood water and decays '
        'at first order (k = ln 10 / T90); f_wq_infil = 0 keeps it on the surface. Needs the conduit continuum layer '
        '(f_gwconduit = 1).',
    ],
    'x': 'time after surcharge (day)', 'y': 'E. coli (CFU/100 mL)',
    't90': ['T90 = 0.5 day', 'T90 = 1 day', 'T90 = 2 days'],
    'crit': ['B 300', 'A 100', 'AA 20'],
    'critnote': 'Bathing water criteria of the Ministry of the Environment, Japan: maximum E. coli count AA ≤ 20, '
                'A ≤ 100, B ≤ 300 (all "suitable")',
    'notes_b': [
        'Reading g as 10⁶ CFU for E. coli, the model concentration C = CFU/100 mL ÷ 100 (sewage at 10⁶ CFU/100 mL is '
        'wq_gwc_conc = 1e4).',
        'Decay alone takes about 3.5 T90 to reach 300 (●). Real concentrations fall faster through dilution by rain '
        'and flood water.',
    ],
    'footer': '(a) is a schematic. (b) shows the curves $C(t) = C_0\\,10^{-t/T_{90}}$ ($C_0$ = 10$^6$ CFU/100 mL); '
              'they are not model output.',
}}

PIPE = '#e3eefa'


def build_sewer(lang):
    t = TS[lang]
    fig, ax = canvas(1200)
    text(ax, 48, 24, t['title'], 12.5, weight='bold')
    text(ax, 48, 70, t['a'], 10.4, weight='bold')
    text(ax, 1250, 70, t['b'], 10.4, weight='bold')
    G, PT, PB, BOT = 330, 440, 500, 560      # 地表、管の上端・下端、断面の下端
    # 地盤・水路・護岸・海
    poly(ax, [(48, G), (770, G), (782, 382), (858, 382), (870, G), (1000, G), (1000, BOT), (48, BOT)], SOIL, z=1)
    poly(ax, [(1000, 262), (1020, 262), (1020, BOT), (1000, BOT)], '#8c7b63', z=3)
    poly(ax, [(1020, 290), (1180, 290), (1180, BOT), (1020, BOT)], WATER, z=1)
    line(ax, [(1020, 290), (1180, 290)], BLUE, 1.2, z=4)
    text(ax, 1100, 520, t['sea'], 9.6, BLUE, ha='center', weight='bold')
    poly(ax, [(775, 360), (865, 360), (858, 382), (782, 382)], WATER, z=2)
    text(ax, 820, 392, t['canal'], 9.0, BLUE, ha='center')
    poly(ax, [(48, 306), (770, 306), (770, G), (48, G)], WATER, z=2)
    line(ax, [(48, 306), (770, 306)], BLUE, 1.0, z=3)
    text(ax, 286, 318, t['flood'], 8.2, BLUE, ha='center', va='center')
    line(ax, [(48, G), (770, G), (782, 382), (858, 382), (870, G), (1000, G)], INK, 1.2, z=5)
    # 管路と縦の管
    rect(ax, 60, PT, 960, PB - PT, fill=PIPE, edge=MUTED, lw=1.4, zorder=4)
    text(ax, 540, PT + 30, t['pipe'], 9.2, MUTED, ha='center', va='center')
    for xs in (170, 400, 610):
        rect(ax, xs - 14, G, 28, PT - G, fill=PIPE, edge=MUTED, lw=1.2, zorder=4)
    rect(ax, 730, 362, 46, 18, fill=PIPE, edge=MUTED, lw=1.2, zorder=4)       # 陸側吐口へ上がる管
    rect(ax, 730, 362, 20, PT - 362, fill=PIPE, edge=MUTED, lw=1.2, zorder=4)
    # ① 枡: 水が管路へ(青)
    arrow(ax, [(170, 250), (170, PT - 4)], BLUE, lw=2.2, z=9)
    # ② 噴出・③ ポンプ・④ 陸側吐口: C_sew の水が地表へ(橙)
    arrow(ax, [(400, PT - 4), (400, 230)], ORANGE, lw=2.6, z=9)
    for dx in (-34, 34):
        arrow(ax, [(400, 240), (400 + dx * .6, 228), (400 + dx, 282)], ORANGE, lw=1.6, size=9, z=9)
    rect(ax, 590, 262, 40, 28, fill='#f4f3f0', edge=INK, lw=1.0, zorder=8)
    line(ax, [(610, 290), (610, G)], INK, 1.0, z=8)
    arrow(ax, [(610, PT - 4), (610, 276), (676, 276), (676, 300)], ORANGE, lw=2.2, z=9)
    arrow(ax, [(740, PT - 4), (740, 371), (800, 371)], ORANGE, lw=2.2, z=9)
    # ⑤ 海側の吐口(数えない)
    arrow(ax, [(980, 470), (1080, 470)], GREY, lw=2.0, ls='--', z=9)
    # 名前
    for x, lab in zip((170, 400, 610, 820, 1100), t['labels']):
        text(ax, x, 190, lab, 9.8, INK, ha='center', weight='bold')
    y = notes(ax, 48, 596, t['list'], 1132, size=9.3, gap=8, bullet=None)
    # (b) 減衰だけの曲線
    g = plot_axes(fig, 1330, 120, 400, 400)
    td = np.linspace(0, 8, 400)
    cols = ['#8fb8ea', BLUE, '#1c4f8a']
    for T90, col in zip((0.5, 1.0, 2.0), cols):
        g.plot(td, 1e6 * 10 ** (-td / T90), color=col, lw=2.0, gid=f't90-{T90}')
        tx = T90 * np.log10(1e6 / 300)
        if tx < 8:
            g.plot([tx], [300], 'o', ms=5.5, color=col, zorder=6)
    for v, lab in zip((300, 100, 20), t['crit']):
        g.axhline(v, color=GREEN, lw=1.2, ls='--')
        g.text(5.0, v * 1.12, lab, color=GREEN, fontsize=8.8, ha='left', va='bottom')
    g.set(yscale='log', xlim=(0, 8), ylim=(1, 2e6), xlabel=t['x'], ylabel=t['y'])
    style_axes(g)
    yk = key(ax, 1250, 596, [(c, '-', lab, 'line') for c, lab in zip(cols, t['t90'])] +
             [(GREEN, '--', t['critnote'], 'line')], width=502, step=30)
    y2 = notes(ax, 1250, yk + 8, t['notes_b'], 502, size=9.3, gap=8)
    yf = footer(ax, max(y, y2) + 6, t['footer'])
    fit_height(fig, ax, yf)
    return fig


def draw(lang):
    with drawing_style():
        out = export(build_mixing(lang), 'wq_mixing', lang)
        export(build_dispersion(lang), 'wq_dispersion', lang)
        export(build_evap(lang), 'wq_evap', lang)
        export(build_gwpaths(lang), 'wq_gwpaths', lang)
        export(build_sewer(lang), 'wq_sewer', lang)
    return out
