"""非静水圧補正の章(docs/users_guide/nonhydrostatic.md)の説明の図。章の全体像の図(nonhydro_scheme・
nonhydro_dispersion)は fig_nonhydro.py。

Regenerate only these figures with make_guide_figs.py nonhydro_detail.

nonhydro_solitary: 本文 §2 の式(独自の導出。developer.md §165.4)による孤立波の速さ F = c/√(g h0)(a)と、
  波状段波の先頭の波の下限(b)。(b) は、跳水の式 Fr² = r(r + 1)/2(r = h2/h1)の速さで進む孤立波の高さを
  二分法で求め、段差 h2 − h1 を単位にする(本文 §2 の表と同じ値)。Serre の式の波状段波の理論(El ら 2006)は、
  本文の範囲 h2/h1 = 1.05〜1.43 で 1.99〜2.01。曲線は式そのもの。
nonhydro_timestep: 時間刻みと振幅の大きい波。値は test/nhbore(a/H = 0.2 の 90 s の先頭の波)と
  test/nhsolitary(a/H = 0.28 の 60 s の波頂)の README の結果の表。外挿は 3 つの時間刻みを通る 2 次式の
  Δt = 0 の値(README と同じ派生量)。
nonhydro_zones: 岸に向かう断面の模式図。非静水圧で解く所と静水圧に落とす所(m_swflow_enc_nh の nh_init の
  強制境界 fmask、nh_project の候補 cmask、breaking_switch の砕波と縁、active_set の種と縁。縁の幅の自動設定は
  max(2, ⌈2H/min(Δx, Δy)⌉))。地形と波形は説明のための形。
nonhydro_wall: 側壁のそばの行。(a) 壁の行のセルで射影の作用素が使うエッジ(nh_init の emask と重み wd・wl。
  壁を越えるエッジを除き、通過幅は方向ごとの l8 のまま振り替えない)。(b) 第 1 波の山の高さ ÷ 中央の行。
  例題 tsunami_meander の直線水路(handoff 00af。例題の plot_results.py の表)と test/nhsolitary の README の結果。
"""
from _terms import *
from matplotlib.patches import Circle

LEFT, RIGHT = 48, 1752
AMBER = '#f2b84b'     # 砕波(fig_nonhydro の図 (c) と同じ)
AMBER_L = '#f9dca4'   # 砕波の縁
SHAL = '#e6e4df'      # 静水圧に落とす浅い所(同上)
LAND = '#efebe4'
HATCH_E = '#b9b4aa'


def fit_height(fig, ax, h):
    """説明用キャンバスの高さを h ピクセルに詰める(1 データ単位 = 1 ピクセルのまま)。
    グラフの軸は上端からの位置と高さ(ピクセル)を保つ(fig_channel_models と同じ)。"""
    h0 = fig.get_size_inches()[1] * fig.dpi
    boxes = [(a, a.get_position()) for a in fig.axes if a is not ax]
    fig.set_size_inches(fig.get_size_inches()[0], h / fig.dpi)
    ax.set_ylim(h, 0)
    for a, bx in boxes:
        top = (1 - bx.y1) * h0; hp = bx.height * h0
        a.set_position([bx.x0, 1 - (top + hp) / h, bx.width, hp / h])


def bullets(ax, x, y, items, width, size=9.4, gap=6):
    """「・」付きの段落を順に置き、最後の下端の y を返す。"""
    for s in items:
        text(ax, x, y, '•', size, MUTED)
        y = mparagraph(ax, x + 16, y, s, width - 16, size, INK) + gap
    return y


def footer(ax, y, s):
    line(ax, [(LEFT, y), (RIGHT, y)], RULE, .9)
    y2 = mparagraph(ax, LEFT, y + 12, s, RIGHT - LEFT, 9.0, MUTED)
    return y2 + 18


def style_axes(g):
    g.grid(True, color=RULE, lw=.6)
    g.set_axisbelow(True)


def sample(ax, x, y, color, ls='-', marker=None, mfc=None, lw=1.8):
    """凡例の見本(線と記号)。y は行の中央。"""
    if ls:
        line(ax, [(x, y), (x + 44, y)], color, lw, ls=ls, z=21)
    if marker:
        ax.plot([x + 22], [y], marker, ms=7, mfc=mfc or color, mec=color, mew=1.4, zorder=22)


def legend_items(ax, x, y, items, width, size=9.3, step=36):
    """items: (color, ls, marker, mfc, label)。グラフの外に 1 行ずつ置き、次の行の y を返す。"""
    for color, ls, marker, mfc, label in items:
        sample(ax, x, y + 12, color, ls, marker, mfc)
        y = max(y + step, mparagraph(ax, x + 58, y, label, width - 58, size, INK) + 8)
    return y


# ---------------------------------------------------------------- 図 1 孤立波の速さと波状段波の先頭の波
def F2(e, kind):
    """本文 §2 の F² = c²/(g h0)(e = a/h0)。"""
    s = 1.0 / (1.0 + e)
    if kind == 'def':
        return 5 * (1 + 2 * s) / (3 * s**3 + 6 * s**2 + 4 * s + 2)
    if kind == 'slp':
        return 5 * (1 + s)**2 / (2 * (1 + 2 * s + 3 * s**2 + 4 * s**3))
    if kind == 'adv':
        return 2 * (e - np.log1p(e)) / (np.log1p(e) - (1 - s**2) / 2)
    return 1 + e


def lead_bound(r, kind):
    """段波(h2/h1 = r)に付いていける孤立波の高さ ÷ 段差。付いていける孤立波がなければ nan。"""
    fr2 = r * (r + 1) / 2
    lo, hi = 1e-9, 1e4
    if (F2(lo, kind) - fr2) * (F2(hi, kind) - fr2) > 0:
        return np.nan
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if (F2(lo, kind) - fr2) * (F2(mid, kind) - fr2) <= 0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi) / (r - 1)


T1 = {'ja': {
    'title': '振幅の大きい波の速さ(本文 §2 の式)',
    'pa': '(a) 孤立波の速さ',
    'pb': '(b) 波状段波の先頭の波の高さの下限',
    'xa': '波高 / 静水深  $a/h_0$',
    'ya': '$F = c\\,/\\sqrt{g h_0}$',
    'xb': '背後の水深 / 前の水深  $h_2/h_1$',
    'yb': '下限 / 段差 $(h_2 - h_1)$',
    'def': '既定',
    'slp': '底面勾配項つき(f_nh_slope = 1)',
    'adv': '鉛直加速度の移流項つき(f_nh_advection = 1)',
    'ser': '移流項と底面勾配項つき = Serre・Green–Naghdi の式  $F^2 = 1 + a/h_0$',
    'cap': '(a) の横の点線: 既定と底面勾配項つきの上限  $\\sqrt{2.5} \\approx 1.58$',
    'el': 'Serre の式の波状段波の理論の先頭の波(1.99〜2.01。El ら 2006)',
    'none': '(b) の縦の点線: 段波のフルード数 1.58($h_2/h_1$ = 1.79)。既定と底面勾配項つきは、これより右で付いていける'
            '孤立波がない',
    'notes': ['(a) 既定の式は、波高が大きいほど Serre・Green–Naghdi の式より遅く($a/h_0$ = 0.3 で −1.2 %、1 で −7.7 %)、'
              '波高をいくら大きくしても $\\sqrt{2.5}$ を越えない。移流項つきの式に上限はない。',
              '(b) 先頭の波は段波より遅く進めないので、段波の速さ(跳水の式 $\\mathrm{Fr}^2 = (h_2/h_1)(h_2/h_1 + 1)/2$)で進む'
              '孤立波より高い(ENCflow 独自の見積もり)。既定では段差が大きいほど先頭の波が高くならなければ付いていけず、'
              '移流項つきでは段差の 1.6〜2.1 倍に下がる。'],
    'foot': '曲線は本文 §2 の式(ENCflow 独自の導出。developer.md §165.4)。Serre・Green–Naghdi の孤立波は Serre 1953・El ら 2006。',
}, 'en': {
    'title': 'Speed of large-amplitude waves (the formulas of §2)',
    'pa': '(a) Solitary-wave speed',
    'pb': '(b) Lower bound on the lead wave of an undular bore',
    'xa': 'wave height / still-water depth  $a/h_0$',
    'ya': '$F = c\\,/\\sqrt{g h_0}$',
    'xb': 'depth behind / depth ahead  $h_2/h_1$',
    'yb': 'lower bound / step $(h_2 - h_1)$',
    'def': 'default',
    'slp': 'with the bottom-slope term (f_nh_slope = 1)',
    'adv': 'with the advective vertical acceleration (f_nh_advection = 1)',
    'ser': 'advective and bottom-slope terms = Serre / Green–Naghdi  $F^2 = 1 + a/h_0$',
    'cap': 'horizontal dotted line in (a): upper limit of the default and bottom-slope forms  $\\sqrt{2.5} \\approx 1.58$',
    'el': 'lead wave in the Serre undular-bore theory (1.99–2.01; El et al. 2006)',
    'none': 'vertical dotted line in (b): bore Froude number 1.58 ($h_2/h_1$ = 1.79). Beyond it, no default or bottom-slope '
            'solitary wave can keep up',
    'notes': ['(a) The default form is slower than Serre / Green–Naghdi the higher the wave (−1.2 % at $a/h_0$ = 0.3, −7.7 % at 1) '
              'and never exceeds $\\sqrt{2.5}$, however high the wave. The advective form has no such limit.',
              '(b) The lead wave cannot travel slower than the bore, so it must be higher than the solitary wave that moves at the '
              'bore speed (hydraulic-jump relation $\\mathrm{Fr}^2 = (h_2/h_1)(h_2/h_1 + 1)/2$; ENCflow\'s own estimate). '
              'By default the lead wave must grow higher as the step grows; with the advective term the bound drops to '
              '1.6–2.1 times the step.'],
    'foot': 'Curves are the formulas of §2 (ENCflow\'s own derivation; developer.md §165.4). Serre / Green–Naghdi solitary wave: '
            'Serre 1953, El et al. 2006.',
}}

KINDS = (('def', ORANGE, '-'), ('slp', ORANGE, (0, (5, 3))), ('adv', BLUE, '-'), ('ser', INK, '-'))


def build_solitary(lang):
    t = T1[lang]
    fig, ax = canvas(1300)
    text(ax, LEFT, 26, t['title'], 12.5, weight='bold')
    text(ax, LEFT, 80, t['pa'], 10.6, weight='bold')
    text(ax, 930, 80, t['pb'], 10.6, weight='bold')
    # (a)
    ga = plot_axes(fig, 150, 130, 680, 400)
    e = np.linspace(0.002, 2.0, 600)
    for k, col, ls in KINDS:
        ga.plot(e, np.sqrt(F2(e, k)), color=col, ls=ls, lw=2.0 if k != 'ser' else 1.6, zorder=3)
    ga.axhline(np.sqrt(2.5), color=MUTED, lw=1.1, ls=':', zorder=2)
    ga.set(xlim=(0, 2.0), ylim=(1.0, 1.8))
    ga.set_xlabel(t['xa'], fontsize=9.6)
    ga.set_ylabel(t['ya'], fontsize=9.6)
    style_axes(ga)
    # (b)
    gb = plot_axes(fig, 1030, 130, 680, 400)
    r = np.linspace(1.002, 1.9, 900)
    for k, col, ls in KINDS:
        gb.plot(r, [lead_bound(v, k) for v in r], color=col, ls=ls, lw=2.0 if k != 'ser' else 1.6, zorder=3)
    rc = (-1 + np.sqrt(21)) / 2          # Fr² = 2.5 の h2/h1
    gb.axvline(rc, color=MUTED, lw=1.1, ls=':', zorder=2)
    gb.plot([1.05, 1.43], [2.0, 2.0], color=GREEN, lw=5.0, solid_capstyle='butt', alpha=.85, zorder=4)
    gb.set(xlim=(1.0, 1.9), ylim=(1.4, 4.0))
    gb.set_xlabel(t['xb'], fontsize=9.6)
    gb.set_ylabel(t['yb'], fontsize=9.6)
    style_axes(gb)
    # 凡例(2 つのグラフに共通)
    y0 = 640
    items = [(col, ls, None, None, t[k]) for k, col, ls in KINDS]
    ya = legend_items(ax, LEFT + 20, y0, items, 860)
    yb = legend_items(ax, 930, y0, [(MUTED, ':', None, None, t['cap']), (GREEN, '-', None, None, t['el']),
                                    (MUTED, ':', None, None, t['none'])], 822)
    y = max(ya, yb) + 14
    y = bullets(ax, LEFT, y, t['notes'], RIGHT - LEFT, 9.4)
    fit_height(fig, ax, footer(ax, y + 10, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 2 時間刻みと振幅の大きい波
# test/nhbore の README の結果の表(a/H = 0.2、90 s の先頭の波の高さ η1/a)
BORE = {'def': ([0.005, 0.01, 0.02], [2.174, 2.283, 2.573]),
        'adv': ([0.005, 0.01, 0.02], [1.996, 2.151, 2.683]),
        'tc': ([0.01, 0.02], [2.056, 2.030]),
        'tca': ([0.01, 0.02], [1.859, 1.839])}
# test/nhsolitary の README の結果の表(a/H = 0.28、60 s の波頂 a/a0)
SOL = {'def': ([0.005, 0.01, 0.02], [0.984, 1.020, 1.101]),
       'adv': ([0.005, 0.01, 0.02], [1.004, 1.053, 1.182]),
       'tc': ([0.01, 0.02], [0.947, 0.944]),
       'tca': ([0.01, 0.02], [0.954, 0.950])}
SERIES = (('def', ORANGE, '-', 'o', None), ('adv', BLUE, '-', 'o', None),
          ('tc', ORANGE, (0, (5, 3)), 's', 'white'), ('tca', BLUE, (0, (5, 3)), 's', 'white'))

T2 = {'ja': {
    'title': '時間刻みと振幅の大きい波(既定の時間積分と時間中心 f_time_center = 1)',
    'pa': '(a) 波状段波の 90 s の先頭の波(test/nhbore、$a/H$ = 0.2)',
    'pb': '(b) 孤立波の 60 s の波頂(test/nhsolitary、$a/H$ = 0.28)',
    'x': '時間刻み Δt (s)',
    'ya': '先頭の波の高さ / 段差  $\\eta_1/a$',
    'yb': '波頂の高さ / 初期の波頂  $a/a_0$',
    'def': '既定の時間積分',
    'adv': '既定の時間積分・鉛直加速度の移流項つき(f_nh_advection = 1)',
    'tc': '時間中心(f_time_center = 1)',
    'tca': '時間中心・移流項つき',
    'ext': '3 つの時間刻みを通る 2 次式で Δt → 0 へ外挿した値(派生量)',
    'theory': 'Serre の式の波状段波の理論の先頭の波 2.01(El ら 2006。(a) だけ)',
    'init': '初期の波頂',
    'notes': ['既定の時間積分(1 次精度)では、振幅の大きい波が時間刻みに応じて育つ。移流項つきでは育ち方が大きい'
              '(理由は分かっていない)。時間中心では、時間刻みによらない。',
              '波高を読む計算では、時間刻みを半分にした計算と比べるか、時間中心を使う(時間中心ではクーラン数を 0.5 以下に保つ)。'],
    'foot': '値は test/nhbore と test/nhsolitary の README の結果の表。外挿は README と同じ派生量。',
}, 'en': {
    'title': 'Time step and large-amplitude waves (default time integration and f_time_center = 1)',
    'pa': '(a) Lead wave of the undular bore at 90 s (test/nhbore, $a/H$ = 0.2)',
    'pb': '(b) Solitary-wave crest at 60 s (test/nhsolitary, $a/H$ = 0.28)',
    'x': 'time step Δt (s)',
    'ya': 'lead-wave height / step  $\\eta_1/a$',
    'yb': 'crest height / initial crest  $a/a_0$',
    'def': 'default time integration',
    'adv': 'default time integration with the advective vertical acceleration (f_nh_advection = 1)',
    'tc': 'time centering (f_time_center = 1)',
    'tca': 'time centering with the advective term',
    'ext': 'extrapolated to Δt → 0 by the quadratic through the three time steps (derived)',
    'theory': 'lead wave in the Serre undular-bore theory, 2.01 (El et al. 2006; (a) only)',
    'init': 'initial crest',
    'notes': ['With the default (first-order) time integration, large-amplitude waves grow with the time step. They grow more '
              'with the advective term (the reason is not known). With time centering the result does not depend on the time step.',
              'When reading wave heights, compare with a run at half the time step, or use time centering (keep the Courant number '
              'at 0.5 or below with time centering).'],
    'foot': 'Values are from the result tables of the test/nhbore and test/nhsolitary READMEs; the extrapolation is the same '
            'derived value as in those READMEs.',
}}


def timestep_panel(g, data, ylim, ext):
    """ext: README に書いた外挿の値(ラベル)。記号は 3 点を通る 2 次式の Δt = 0 の値に置く。"""
    for k, col, ls, mk, mfc in SERIES:
        xs, ys = data[k]
        if k in ('def', 'adv'):
            c = np.polyfit(xs, ys, 2)           # 3 点を通る 2 次式
            xx = np.linspace(0.005, 0.02, 60)
            g.plot(xx, np.polyval(c, xx), color=col, ls='-', lw=1.6, zorder=3)
            x0 = np.linspace(0.0, 0.005, 20)
            g.plot(x0, np.polyval(c, x0), color=col, ls=':', lw=1.6, zorder=3)
            v0 = np.polyval(c, 0.0)
            g.plot([0.0], [v0], 'o', ms=7.5, mfc='white', mec=col, mew=1.6, zorder=5)
            g.annotate(ext[k], (0.0, v0), xytext=(-10, 0), textcoords='offset points', fontsize=8.8,
                       color=INK, ha='right', va='center')
            g.plot(xs, ys, mk, ms=7, mfc=mfc or col, mec=col, mew=1.4, zorder=5)
        else:
            # 時間中心の 2 つの系列は値が近いので、横に少しずらす(Δt は 0.01・0.02 s のまま)
            dx = -0.00025 if k == 'tc' else 0.00025
            xd = [v + dx for v in xs]
            g.plot(xd, ys, color=col, ls=ls, lw=1.6, zorder=3)
            g.plot(xd, ys, mk, ms=7, mfc=mfc or col, mec=col, mew=1.4, zorder=5)
    g.set(xlim=(-0.0036, 0.0212), ylim=ylim, xticks=[0, 0.005, 0.01, 0.02])
    g.set_xticklabels(['0', '0.005', '0.01', '0.02'])
    style_axes(g)


def build_timestep(lang):
    t = T2[lang]
    fig, ax = canvas(1300)
    text(ax, LEFT, 26, t['title'], 12.5, weight='bold')
    text(ax, LEFT, 80, t['pa'], 10.6, weight='bold')
    text(ax, 930, 80, t['pb'], 10.6, weight='bold')
    ga = plot_axes(fig, 150, 130, 680, 400)
    ga.axhline(2.011, color=INK, lw=1.1, ls=(0, (6, 3)), zorder=2)
    timestep_panel(ga, BORE, (1.75, 2.75), {'def': '2.09', 'adv': '1.91'})
    ga.set_xlabel(t['x'], fontsize=9.6)
    ga.set_ylabel(t['ya'], fontsize=9.6)
    gb = plot_axes(fig, 1030, 130, 680, 400)
    gb.axhline(1.0, color=MUTED, lw=1.1, ls=':', zorder=2)
    gb.text(0.0205, 1.0 + 0.003, t['init'], fontsize=8.8, color=MUTED, ha='right', va='bottom')
    timestep_panel(gb, SOL, (0.92, 1.20), {'def': '0.951', 'adv': '0.965'})
    gb.set_xlabel(t['x'], fontsize=9.6)
    gb.set_ylabel(t['yb'], fontsize=9.6)
    y0 = 640
    items = [(col, ls if k in ('tc', 'tca') else '-', mk, mfc, t[k]) for k, col, ls, mk, mfc in SERIES]
    ya = legend_items(ax, LEFT + 20, y0, items, 860)
    yb = legend_items(ax, 930, y0, [(INK, ':', 'o', 'white', t['ext']),
                                    (INK, (0, (6, 3)), None, None, t['theory'])], 822)
    y = max(ya, yb) + 14
    y = bullets(ax, LEFT, y, t['notes'], RIGHT - LEFT, 9.4)
    fit_height(fig, ax, footer(ax, y + 10, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 3 岸に向かう断面で解く所
T3 = {'ja': {
    'title': '岸に向かう断面で、非静水圧で解く所と静水圧に落とす所',
    'zone': ['強制境界\nと縁', '非静水圧で解く(候補セル)', '砕波セルとその縁', '$h$ < nh_hmin', '乾いたセル'],
    'kind': ['静水圧', '$\\phi$ を解く', '静水圧 + 渦粘性 $\\nu_b$', '静水圧', '静水圧'],
    'act': 'f_nh_adaptive = 1 のとき: 種(χ > nh_chi_on)と縁 nh_margin だけで解く',
    'inact': '不活性',
    'core': '砕波セル',
    'swl': '静水面', 'bed': '地盤', 'open': '開いた境界',
    'b_open': '水位規定・放射など',
    'wave': '分散する波(波列)', 'break': '砕ける波・段波', 'runup': '遡上',
    'notes': ['強制境界: 水位規定のセルと、領域の枠の外へ開いた面(区間流入・自由流出・放射・側方 Neumann)を持つセルから '
              'nh_bc_margin セル以内。海域マスク(sw)のセルも静水圧のまま。',
              '縁の幅を 0(既定)にすると $\\max(2, \\lceil 2H/\\min(\\Delta x, \\Delta y) \\rceil)$ セル。$H$ は、nh_bc_margin が'
              '初期の最大水深、nh_margin と nh_break_margin が候補セルの最大水深(毎ステップ)。',
              '砕波の判定は毎ステップで、砕波の場所は波とともに動く(既定 nh_break_type = 3: 水面勾配 > nh_break_slope)。'
              '砕波スイッチは f_hcap_upwind = 2 と一緒に使う。渦粘性 $\\nu_b$ は nh_break_visc > 0 のときだけ。',
              'ほかに、家屋占有(gv < 1)・サブグリッド河道幅・断面形 σ のセルと、ネスト子格子の帯は候補に入らない(本文 §4)。'
              '静水圧に落とした所は $\\phi = 0$ で、浅水流の式のまま計算する。'],
    'foot': '地形と波形は説明のための形。',
}, 'en': {
    'title': 'Where the non-hydrostatic correction is solved along a shore-normal section, and where it falls back to hydrostatic',
    'zone': ['boundary\n+ margin', 'non-hydrostatic (candidate cells)', 'breaking + margin', '$h$ < nh_hmin', 'dry cells'],
    'kind': ['hydrostatic', 'solve $\\phi$', 'hydrostatic + eddy viscosity $\\nu_b$', 'hydrostatic', 'hydrostatic'],
    'act': 'f_nh_adaptive = 1: solve only on seeds (χ > nh_chi_on) and the nh_margin margin',
    'inact': 'inactive',
    'core': 'breaking',
    'swl': 'still water', 'bed': 'ground', 'open': 'open boundary',
    'b_open': 'stage, radiation, ...',
    'wave': 'dispersive waves', 'break': 'breaking waves, bore', 'runup': 'run-up',
    'notes': ['Forced boundary: stage cells and cells with a face open beyond the domain frame (reach inflow, free outflow, '
              'radiation, lateral Neumann), plus nh_bc_margin cells. Sea-mask (sw) cells also stay hydrostatic.',
              'A margin width of 0 (the default) gives $\\max(2, \\lceil 2H/\\min(\\Delta x, \\Delta y) \\rceil)$ cells, where $H$ is '
              'the maximum initial depth for nh_bc_margin and the maximum depth over candidate cells (every step) for nh_margin '
              'and nh_break_margin.',
              'Breaking is detected every step and moves with the waves (default nh_break_type = 3: surface slope > '
              'nh_break_slope). Use the breaking switch together with f_hcap_upwind = 2. The eddy viscosity $\\nu_b$ is added '
              'only when nh_break_visc > 0.',
              'Cells with building occupancy (gv < 1), a subgrid channel width or a cross-section shape σ, and the strip of a nested '
              'child grid are not candidates either (§4). Where the correction falls back, $\\phi = 0$ and the shallow-water '
              'equations are solved as they are.'],
    'foot': 'Bed and wave shapes are for illustration.',
}}


def wave_surface(x, swl):
    """説明用の水面(ピクセル。y は下向きなので、水面の高さは swl − η)。沖の静かな水面 → 波列(浅くなると
    波長が縮み、波高が増す)→ 砕けた波(のこぎり形の段波。前面が x = 1250)→ 汀線 → 遡上の舌。"""
    eta = np.zeros_like(x)
    # 波列(x = 300〜1150)。山が尖り谷が平たい形
    L = np.interp(x, [300, 640, 1150], [150, 150, 104])
    ph = np.cumsum(2 * np.pi / L * np.gradient(x))
    ph -= ph[np.searchsorted(x, 1105)]          # 最後の山を x = 1105 に置く
    amp = np.interp(x, [300, 420, 640, 1000, 1110, 1150], [0, 10, 11, 18, 24, 0])
    crest = (np.exp(1.6 * np.cos(ph)) - 1.0) / (np.exp(1.6) - 1.0)
    w = (x >= 300) & (x <= 1150)
    eta[w] = amp[w] * (crest[w] * 1.25 - 0.25)
    # 砕けた波: 谷(x = 1150)から前面の山(x = 1240)まで上がり、前面で落ちる
    bore = (x > 1150) & (x <= 1240)
    eta[bore] = np.interp(x[bore], [1150, 1240], [-5, 17])
    front = (x > 1240) & (x <= 1256)
    eta[front] = np.interp(x[front], [1240, 1256], [17, 0])
    return swl - eta


def build_zones(lang):
    t = T3[lang]
    fig, ax = canvas(1400)
    text(ax, LEFT, 26, t['title'], 12.5, weight='bold')
    # 区分(x の範囲)。砕波セル(判定に掛かる前面)は 1226〜1262、その両側が縁
    xb = [80, 200, 1135, 1345, 1470, 1720]
    zone_fill = ['#f1f0ec', WATER, AMBER_L, SHAL, LAND]
    ytop, ybar = 84, 150
    swl, ybed0, slope = 400, 570, 250 / 1080

    def bed_at(xx):
        return np.where(xx <= 640, ybed0, ybed0 - (xx - 640) * slope)

    for k in range(5):
        x0, x1 = xb[k], xb[k + 1]
        rect(ax, x0, ybar, x1 - x0, 34, zone_fill[k], INK if k == 1 else MUTED, .9, zorder=4,
             hatch='///' if k in (0, 3) else None)
        if k == 4:
            text(ax, x1 - 6, ytop, t['zone'][k], 9.4, INK, ha='right', weight='bold')
            text(ax, x1 - 6, ybar + 42, t['kind'][k], 8.8, MUTED, ha='right')
            continue
        if k == 3:
            text(ax, x0 + 6, ytop, t['zone'][k], 9.4, INK, weight='bold')
        else:
            block(ax, x0 + 6, ytop, t['zone'][k], x1 - x0 - 10, 9.4, INK, weight='bold')
        mparagraph(ax, x0 + 6, ybar + 42, t['kind'][k], x1 - x0 - 10, 8.8, BLUE if k == 1 else MUTED)
    rect(ax, 1226, ybar, 36, 34, AMBER, 'none', zorder=5)
    rect(ax, 1135, ybar, 210, 34, 'none', MUTED, .9, zorder=6)
    text(ax, 1244, ybar - 6, t['core'], 8.4, '#9a6a12', ha='center', va='bottom')
    # 活性集合(f_nh_adaptive = 1)
    ya = ybar + 84
    rect(ax, 200, ya, 935, 22, 'white', MUTED, .8, zorder=4)
    rect(ax, 287, ya, 848, 22, BLUE, 'none', zorder=5, alpha=.85)
    text(ax, 243, ya + 11, t['inact'], 8.4, MUTED, ha='center', va='center')
    text(ax, 305, ya + 11, t['act'], 8.6, 'white', va='center')
    # 断面
    x = np.linspace(80, 1720, 1641)
    bedy = bed_at(x)
    eta = wave_surface(x, swl)
    xs_shore = 640 + (ybed0 - swl) / slope       # 静水面と地盤の交点
    tongue = (x >= xs_shore) & (x <= 1460)        # 遡上の舌(汀線から 1460 まで薄く)
    eta = np.where(tongue, bedy - np.interp(x, [xs_shore, 1460], [8, 0]), eta)
    eta = np.where(x > 1460, bedy, eta)
    eta = np.minimum(eta, bedy)
    ax.add_patch(Polygon(np.c_[np.r_[x, x[::-1]], np.r_[eta, bedy[::-1]]], fc=WATER, ec='none', zorder=1))
    ax.add_patch(Polygon(np.c_[np.r_[x, x[-1], x[0]], np.r_[bedy, 650, 650]], fc=SOIL, ec='none', zorder=1))
    line(ax, np.c_[x, bedy], BED, 1.5, z=3)
    ye = eta.copy(); ye[eta >= bedy - 0.01] = np.nan
    ax.plot(x, ye, color=BLUE, lw=1.6, zorder=3)
    line(ax, [(80, swl), (xs_shore, swl)], MUTED, .8, ls=(0, (4, 3)), z=2)
    text(ax, 92, swl + 8, t['swl'], 8.8, MUTED)
    text(ax, 1610, float(bed_at(1610)) + 14, t['bed'], 8.8, BED)
    # 開いた境界(左端)
    line(ax, [(80, 330), (80, 650)], INK, 1.2, ls=(0, (3, 3)), z=4)
    text(ax, 92, 588, t['open'], 8.8, INK)
    text(ax, 92, 614, t['b_open'], 8.4, MUTED)
    # 波の説明
    text(ax, 700, swl - 40, t['wave'], 9.0, BLUE, ha='center', va='bottom')
    text(ax, 1240, swl - 34, t['break'], 9.0, '#9a6a12', ha='center', va='bottom')
    text(ax, 1430, float(bed_at(1430)) - 30, t['runup'], 9.0, BLUE, ha='center', va='bottom')
    # 泡(砕けた波の前面と背)
    for xx, dy in [(1188, 4), (1205, -2), (1220, 3), (1234, -3), (1246, 2)]:
        yy = float(np.interp(xx, x, eta)) - 7 + dy
        ax.add_patch(Circle((xx, yy), 3.6, fc='white', ec=BLUE, lw=.9, zorder=4))
    # 区分の境の縦線(帯の下端から地盤まで)
    for xx in xb[1:-1]:
        line(ax, [(xx, ybar + 34), (xx, float(bed_at(xx)))], MUTED, .7, ls=(0, (2, 3)), z=2)
    y = bullets(ax, LEFT, 690, t['notes'], RIGHT - LEFT, 9.4)
    fit_height(fig, ax, footer(ax, y + 10, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 4 側壁のそばの行
T4 = {'ja': {
    'title': '側壁のそばの行で、非静水圧の計算の波の山が低く出る',
    'pa': '(a) 射影の作用素が使うエッジ(平面図)',
    'pb': '(b) 第 1 波の山の高さ ÷ 中央の行',
    'wall': '領域マスクの壁',
    'row': '壁からの行',
    'wcell': '壁に接する行のセル:壁を越える 3 本(軸 1・斜め 2)を除く。残るエッジの通過幅は方向ごとの値のまま',
    'icell': '内部のセル:8 本',
    'axisw': '壁に沿う軸のエッジ 0.414Δ\n(予測子は 0.707Δ)',
    'pred': '静水圧の予測子は、壁で塞がれた斜めの通過幅を、壁に沿う軸のエッジへ振り替える(通過幅の解説 §4)。'
            '射影の作用素は振り替えない。壁の行では作用素の形が内部と違う。',
    'x': '壁からの行',
    'xt': ['1\n(壁に接する)', '2', '3', '4 より内側'],
    'y': '山の高さ / 中央の行',
    'tm': '例題 tsunami_meander の直線水路(波状段波、Fr = 1.32)',
    'ns': 'test/nhsolitary($a/H$ = 0.1 の孤立波。5〜60 s の範囲)',
    'hy': '静水圧の計算(1.00〜1.01)',
    'notes': ['tsunami_meander: 幅 20 セル、両側が領域マスクの壁。t = 2・4・6 s の比で、時間でほとんど変わらない。'
              '1 次風上の移流でも同じ比。',
              'test/nhwave_nh の定在波では、40 s の壁の行の水位が中央の 0.85 倍。',
              '原因は切り分けていない(未了の作業 00af)。岸沿いの波高を読むときは、この分を見込む。'],
    'foot': '値は例題 tsunami_meander の結果の表(壁からの行ごとの第 1 波)と test/nhsolitary の README の結果。',
}, 'en': {
    'title': 'Next to a side wall, non-hydrostatic wave crests come out lower',
    'pa': '(a) Edges used by the projection operator (plan view)',
    'pb': '(b) Lead-wave crest ÷ the centre row',
    'wall': 'domain-mask wall',
    'row': 'row from\nthe wall',
    'wcell': 'Cell in the wall row: the three edges across the wall (one axis, two diagonal) are dropped; the remaining edges '
             'keep the per-direction passage widths',
    'icell': 'Interior cell: eight edges',
    'axisw': 'axis edge along the wall: 0.414Δ\n(predictor: 0.707Δ)',
    'pred': 'The hydrostatic predictor reassigns the diagonal passage width blocked by the wall to the axis edges along the wall '
            '(Passage width §4). The projection operator does not, so in the wall row it differs from the interior.',
    'x': 'row from the wall',
    'xt': ['1\n(at the wall)', '2', '3', '≥ 4'],
    'y': 'crest / centre row',
    'tm': 'straight channel of the tsunami_meander example (undular bore, Fr = 1.32)',
    'ns': 'test/nhsolitary (solitary wave, $a/H$ = 0.1; range over 5–60 s)',
    'hy': 'hydrostatic runs (1.00–1.01)',
    'notes': ['tsunami_meander: 20 cells wide, domain-mask walls on both sides. Ratios at t = 2, 4 and 6 s, which hardly change '
              'with time; first-order upwind advection gives the same ratios.',
              'In the standing wave of test/nhwave_nh, the wall-row level at 40 s is 0.85 times the centre.',
              'The cause has not been isolated (open item 00af). Allow for this when reading wave heights along a shore.'],
    'foot': 'Values: the result table of the tsunami_meander example (lead wave by row from the wall) and the results of the '
            'test/nhsolitary README.',
}}


def cell_edges(ax, c, cs, dropped, color=BLUE):
    """セル中心 c から 8 近傍へのエッジ。dropped の向き (di, dj) は灰色の破線と ×。"""
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            if di == 0 and dj == 0:
                continue
            q = (c[0] + di * cs, c[1] - dj * cs)
            a = (c[0] + 0.16 * di * cs, c[1] - 0.16 * dj * cs)
            b = (c[0] + 0.84 * di * cs, c[1] - 0.84 * dj * cs)
            if (di, dj) in dropped:
                line(ax, [a, b], MUTED, 1.2, ls=(0, (3, 3)), z=8)
                m = (c[0] + 0.55 * di * cs, c[1] - 0.55 * dj * cs)
                text(ax, m[0], m[1], '×', 11, ORANGE, ha='center', va='center', weight='bold')
            else:
                line(ax, [a, b], color, 1.8, z=8)
    ax.plot(*c, 'o', ms=6, color=INK, zorder=9)


def build_wall(lang):
    t = T4[lang]
    fig, ax = canvas(1300)
    text(ax, LEFT, 26, t['title'], 12.5, weight='bold')
    text(ax, LEFT, 80, t['pa'], 10.6, weight='bold')
    text(ax, 930, 80, t['pb'], 10.6, weight='bold')
    # (a) 平面図: 上が壁、7 列 × 4 行
    cs, nx, ny = 92, 7, 4
    x0, y0 = 150, 200
    rect(ax, x0, y0 - 44, nx * cs, 44, '#f1f0ec', 'none', hatch='///', zorder=1)
    line(ax, [(x0, y0), (x0 + nx * cs, y0)], INK, 2.2, z=7)
    text(ax, x0 + nx * cs - 12, y0 - 22, t['wall'], 9.2, INK, ha='right', va='center', weight='bold',
         bbox=dict(fc='white', ec='none', pad=2))
    grid(ax, x0, y0, nx, ny, cs)
    rect(ax, x0 + 2 * cs, y0, cs, cs, '#fdf1dc', 'none', zorder=1)
    rect(ax, x0 + 4 * cs, y0 + 2 * cs, cs, cs, '#edf3fb', 'none', zorder=1)
    for j in range(ny):
        text(ax, x0 - 18, y0 + (j + .5) * cs, str(j + 1) if j < 3 else '4…', 10, MUTED, ha='right', va='center')
    text(ax, x0 - 18, y0 - 22, t['row'], 8.8, MUTED, ha='right', va='center')
    cell_edges(ax, (x0 + 2.5 * cs, y0 + .5 * cs), cs, {(-1, 1), (0, 1), (1, 1)})
    cell_edges(ax, (x0 + 4.5 * cs, y0 + 2.5 * cs), cs, set())
    text(ax, x0 + 2.5 * cs + 0.84 * cs + 10, y0 + .5 * cs, t['axisw'], 8.6, BLUE, va='center',
         bbox=dict(fc='white', ec='none', pad=1.5))
    yy = y0 + ny * cs + 44
    yy = bullets(ax, LEFT, yy, [t['wcell'], t['icell'], t['pred']], 860, 9.2)
    # (b)
    g = plot_axes(fig, 1030, 130, 680, 400)
    g.axhspan(1.00, 1.01, color='#e9e7e2', zorder=1)
    g.axhline(1.0, color=INK, lw=.9, zorder=2)
    rows = [1, 2, 3, 4]
    g.plot(rows, [0.92, 0.97, 0.995, 1.002], '-o', color=ORANGE, lw=2.0, ms=7, zorder=4)
    for rr, lo, hi in [(1, 0.976, 0.980), (2, 0.996, 0.998)]:
        g.errorbar([rr + .1], [(lo + hi) / 2], yerr=[[(hi - lo) / 2], [(hi - lo) / 2]], fmt='none', ecolor=BLUE,
                   elinewidth=2.4, capsize=6, capthick=2.0, zorder=6)
    g.set(xlim=(.6, 4.4), ylim=(0.90, 1.03), xticks=rows)
    g.set_xticklabels(t['xt'], fontsize=9)
    g.set_xlabel(t['x'], fontsize=9.6)
    g.set_ylabel(t['y'], fontsize=9.6)
    style_axes(g)
    yb = legend_items(ax, 930, 640, [(ORANGE, '-', 'o', None, t['tm'])], 822)
    xm = 930 + 22
    line(ax, [(xm, yb + 4), (xm, yb + 20)], BLUE, 2.4, z=21)
    for yy in (yb + 4, yb + 20):
        line(ax, [(xm - 6, yy), (xm + 6, yy)], BLUE, 2.0, z=21)
    yb = max(yb + 36, mparagraph(ax, 988, yb, t['ns'], 822 - 58, 9.3, INK) + 8)
    rect(ax, 930, yb + 4, 44, 16, '#e9e7e2', 'none', zorder=20)
    yb = mparagraph(ax, 988, yb, t['hy'], 822 - 58, 9.3, INK) + 12
    yb = bullets(ax, 930, yb, t['notes'], 822, 9.2)
    y = max(yy, yb) + 6
    fit_height(fig, ax, footer(ax, y + 10, t['foot']))
    return fig


def draw(lang):
    if lang not in T1:
        raise ValueError('lang must be ja or en')
    with drawing_style():
        out = export(build_solitary(lang), 'nonhydro_solitary', lang)
        export(build_timestep(lang), 'nonhydro_timestep', lang)
        export(build_zones(lang), 'nonhydro_zones', lang)
        export(build_wall(lang), 'nonhydro_wall', lang)
    return out
