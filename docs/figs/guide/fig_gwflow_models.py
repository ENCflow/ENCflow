"""地下水モデルの解説(docs/users_guide/gwflow_models.md)の図。章の図は fig_gwflow.py・fig_gwflow_detail.py。

Regenerate only these figures with make_guide_figs.py gwflow_models.

図 1(gwflow_models_order): 実行の順序と水のやりとり。(a) 1 ステップの中の地下水の前後(m_main の時間ループ)、
(b) 地下水の 1 回の更新の段(m_gwflow_calc の順。管路層の中は m_gwflow_conduit の (1)〜(4))と、段ごとに
動く水の向き(貯留の行 × 段の列)。
図 2(gwflow_models): Green-Ampt の浸透能 f_v(F) と管路層の水頭 H(h_gc)(折れ線)。
図 3(gwflow_models_dtlimit): 側方流の 2 つの安定条件。(a) エッジ流量の水頭差を底の勾配の項と厚さの差の
項に分けた縦断の模式、(b) 上限の時間刻みと勾配(既定の値・正方格子・格子軸の向きの一様な勾配。
m_gwflow_lateral の初期化の検査と同じ式)。
図 4(gwflow_models_conduit_law): 管路層の流束則。(a) エッジ流量 q/(C f) と水頭差(√ 則と線形化、線形則。
Δs = 10 m・gwc_eps_h = 0.01 m)、(b) 枡 1 個あたりの地表交換(既定の gwc_cw・gwc_co の堰式とオリフィス式)。
図 5(gwflow_models_linepipe): 1 セル幅の線として置く管。(a) 軸の向き、(b) 斜めの向き(既定の gwc_diagratio
で 8 本の通過幅はどれも 0.414Δ)、(c) 線に沿って運べる流量(developer.md §125 の値)。
図 6(gwflow_models_wall): 薄い止水壁。(a) 壁を挟む潮汐の振幅の比と遅れ(壁の内側の帯水層が無限に続くときの
解析解)、(b) 壁の天端を越える流れの余分の長さ(2 次元の理論)とセルごとの扱いの比較、(c) 格子に対して斜めの
壁の漏れの割り増し(壁を横切るリンクの数え上げ)。
図の番号は gwflow_models.md の節の順(§1、§3、§4、§6、§6、§10)。データ不要。
"""
from _terms import *
from fig_gwflow_detail import fit_height, notes, wt_mark, biarrow, vdim, poly, SAT, ROCK

T = {'ja': {'a': '(a) Green-Ampt の浸透能 f_v(F)(Δθ = 0.2)',
            'b': '(b) 管路層の水頭 H(h_gc)(折れ線。被圧で疑似スロット)',
            'xa': '累積浸透深 F = h_g (m)', 'ya': 'f_v (mm/h)',
            'sand': '砂: K_s 118 mm/h、ψ_f 0.05 m', 'sl': '砂壌土(既定の K_s): 11 mm/h、ψ_f 0.11 m',
            'cl': '粘土質壌土: 1.0 mm/h、ψ_f 0.21 m', 'flat': 'ψ_f = 0: 一定浸透能(既定)',
            'xb': '貯留 h_gc (m 柱状)', 'yb': 'H − z_b (m)',
            'free': '不圧: H = z_b + h_gc/s_y(s_y = 0.05)', 'surch': '被圧: 勾配 1/s_slot(s_slot = s_y/50)',
            'cap': '容量 c = 0.01 m(満管)',
            'note': '(a) F_eff = max(F, K_sv dt) の正則化で F → 0 の発散を抑える。(b) 満管を超えると水頭が 50 倍の勾配で立ち上がり、圧力流(サーチャージ)と噴出を表す。'},
     'en': {'a': '(a) Green-Ampt infiltration capacity f_v(F) (Δθ = 0.2)',
            'b': '(b) Head of the conduit layer H(h_gc) (piecewise; pseudo-slot when surcharged)',
            'xa': 'cumulative infiltration F = h_g (m)', 'ya': 'f_v (mm/h)',
            'sand': 'sand: K_s 118 mm/h, ψ_f 0.05 m', 'sl': 'sandy loam (default K_s): 11 mm/h, ψ_f 0.11 m',
            'cl': 'clay loam: 1.0 mm/h, ψ_f 0.21 m', 'flat': 'ψ_f = 0: constant capacity (default)',
            'xb': 'storage h_gc (m, column)', 'yb': 'H − z_b (m)',
            'free': 'free: H = z_b + h_gc/s_y (s_y = 0.05)', 'surch': 'surcharged: slope 1/s_slot (s_slot = s_y/50)',
            'cap': 'capacity c = 0.01 m (full pipe)',
            'note': '(a) The regularisation F_eff = max(F, K_sv dt) bounds the divergence at F → 0. (b) Above the capacity the head rises 50 times faster, which represents pressurised flow (surcharge) and surcharge outflow.'}}


def build(lang):
    t = T[lang]; fig, base = canvas(860)
    text(base, 48, 32, t['a'], 13, weight='bold'); text(base, 940, 32, t['b'], 13, weight='bold')
    ax = plot_axes(fig, 110, 90, 700, 480)
    F = np.linspace(0.0005, 0.2, 400); dth = 0.2
    items = []
    for K, psi, col, ls, key in [(118, 0.05, BLUE, '-', 'sand'), (11, 0.11, ORANGE, '-', 'sl'), (1.0, 0.21, '#8fbf6a', '-', 'cl')]:
        ax.plot(F, K * (1 + psi * dth / F), color=col, lw=1.8, ls=ls, gid=key); items.append((col, ls, t[key]))
    ax.axhline(11, color=ORANGE, lw=1, ls=':', gid='flat'); items.append((ORANGE, ':', t['flat']))
    ax.set(xlim=(0, 0.2), ylim=(0, 150), xlabel=t['xa'], ylabel=t['ya'])
    legend_rows(base, 48, 640, items, 760, 36, 9.3)
    ax = plot_axes(fig, 1000, 90, 700, 480)
    cap, sy = 0.01, 0.05; slot = sy / 50
    h1 = np.linspace(0, cap, 50); h2 = np.linspace(cap, 0.0105, 50)
    ax.plot(h1, h1 / sy, color=BLUE, lw=2, gid='free')
    ax.plot(h2, cap / sy + (h2 - cap) / slot, color=ORANGE, lw=2, gid='surcharged')
    ax.axvline(cap, color=MUTED, lw=1, ls=':', gid='cap')
    ax.set(xlim=(0, 0.0105), ylim=(0, 0.7), xlabel=t['xb'], ylabel=t['yb'])
    legend_rows(base, 940, 640, [(BLUE, '-', t['free']), (ORANGE, '-', t['surch']), (MUTED, ':', t['cap'])], 760, 36, 9.3)
    block(base, 48, 800, t['note'], 1650, 9.3, color=MUTED)
    return fig


def hbiarrow(ax, x0, x1, y, color=BLUE, lw=1.6):
    biarrow(ax, (x0, y), (x1, y), color, lw)


def key_items(ax, x, y, items, gap=34, size=9.2):
    """横に並べる凡例。items: (種類, 色, 名前)。種類は 'down' 'up' 'both' 'h' 'out'。次の行の y を返す。"""
    for kind, color, label in items:
        if kind == 'h':
            hbiarrow(ax, x, x + 40, y + 10, color)
        elif kind == 'both':
            biarrow(ax, (x + 20, y + 26), (x + 20, y - 6), color, 1.4)
        elif kind == 'up':
            arrow(ax, [(x + 20, y + 22), (x + 20, y - 2)], color, 1.6, size=10)
        else:
            arrow(ax, [(x + 20, y - 2), (x + 20, y + 22)], color, 1.6, size=10)
        a = text(ax, x + 50, y + 1, label, size)
        ax.figure.canvas.draw()
        bb = a.get_window_extent(ax.figure.canvas.get_renderer())
        x = ax.transData.inverted().transform((bb.x1, bb.y1))[0] + gap
    return y + 34


# ---------------------------------------------------------------- 図 1 実行の順序と水のやりとり
TO = {'ja': {
 'a': '(a) 1 ステップ($\\Delta t$)の中の順序(地下水の前後)',
 'boxes': [('地表の流れ', '浅水流・構造物・機場'), ('dam_gw', '湖水位の地下水頭強制'), ('地下水', '(b) の ①〜⑥'),
           ('淡塩 2 層・水質', ''), ('蒸発散', '樹冠 → $h$ → hrs → $h_g$')],
 'bnotes': ['f_pump_src = 1 の機場は管路層 $h_{gc}$ から汲む', '側方流が有効で、地下水を更新するステップだけ',
            '$n$ = NINT(dt_gwflow/$\\Delta t$) ステップごと($\\Delta t_s = n\\,\\Delta t$)', '',
            '$h_g$ からは地下水を計算するときだけ'],
 'b': '(b) 地下水の 1 回の更新($\\Delta t_s$ ごと)の段と、段ごとに動く水',
 'rows': [('地表の水', '$h$'), ('土層', '$h_g$'), ('風化基岩層', '$h_{g2}$'), ('管路層', '$h_{gc}$'), ('系外', '')],
 'cols': [('① 凍土', 'f_gwfrost'), ('② 鉛直', 'f_gwvertical'), ('③ 層 1 の側方', 'f_gwlateral'),
          ('④ 層 2', 'f_gwlayer2'), ('⑤ 管路層', 'f_gwconduit'), ('⑥ 揚水', 'f_gwpump')],
 'sub5': ['(i) 地表交換', '(ii) 側方', '(iii) 層間', '(iv) 吐口'],
 'frost': '低減係数 $r_f$\nを更新\n(水は動かさない)', 'rf': '× $r_f$',
 'infil': '浸透', 'seep': '湧出', 'nb': '近傍', 'perc': '浸透', 'over': '超過\n(層 1 → 地表)',
 'inex': '流入\n噴出', 'nbN': '近傍\n× $N$ 回', 'l2': '2', 'l1': '1', 'land': '陸側', 'sea': '海側',
 'p1': '1', 'p2': '2',
 'keys': [('down', ORANGE, '下へ(浸透)'), ('up', GREEN, '上へ(湧出・超過・陸側の吐口)'), ('h', BLUE, '近傍のセルと(側方)'),
          ('both', INK, '水頭の高い側から低い側へ'), ('down', MUTED, '系外へ')],
 'notes': ['段はこの順に実行し、順序が結合の仕様になる。① の係数は同じ更新の ② が使い、⑥ の揚水で下がった水位は次の更新の'
           ' ③〜⑤ が見る。使わないモデルの段は飛ばす。',
           '② と ⑤(i) はどちらも地表の水 $h$ から取る(② が先)。⑤ は (i)〜(iv) の順で、(ii) の側方通水だけを安定条件に'
           '合わせて $N$ 回に分ける(サブサイクル)。ほかの段は $\\Delta t_s$ に 1 回。',
           '⑤(iii) の相手の層は gwc_leak_layer(1 = 土層、2 = 風化基岩層)、⑥ の取水層は井戸ごとの gwp_layer で選ぶ。'
           '⑤(iv) は 8 近傍に海があれば海側(系外)、なければ陸側(自セルの地表)。'],
 'foot': '模式図。行は貯留(柱状換算水深)、列は段。矢印は向きだけを表し、量は表さない。'},
 'en': {
 'a': '(a) Order within one step ($\\Delta t$) around groundwater',
 'boxes': [('surface flow', 'shallow water, structures, pumps'), ('dam_gw', 'lake-level head forcing'),
           ('groundwater', 'stages ①–⑥ in (b)'), ('salt, water quality', ''),
           ('evapotranspiration', 'canopy → $h$ → hrs → $h_g$')],
 'bnotes': ['pumps with f_pump_src = 1 draw from the conduit layer $h_{gc}$',
            'only with lateral flow, in steps that update groundwater',
            'every $n$ = NINT(dt_gwflow/$\\Delta t$) steps ($\\Delta t_s = n\\,\\Delta t$)', '',
            'draws from $h_g$ only when groundwater is computed'],
 'b': '(b) Stages of one groundwater update (every $\\Delta t_s$) and the water each stage moves',
 'rows': [('surface water', '$h$'), ('soil layer', '$h_g$'), ('weathered\nbedrock', '$h_{g2}$'),
          ('conduit layer', '$h_{gc}$'), ('out of domain', '')],
 'cols': [('① frost', 'f_gwfrost'), ('② vertical', 'f_gwvertical'), ('③ layer 1 lateral', 'f_gwlateral'),
          ('④ layer 2', 'f_gwlayer2'), ('⑤ conduit layer', 'f_gwconduit'), ('⑥ pumping', 'f_gwpump')],
 'sub5': ['(i) surface', '(ii) lateral', '(iii) layers', '(iv) outfall'],
 'frost': 'updates the\nfactor $r_f$\n(moves no\nwater)', 'rf': '× $r_f$',
 'infil': 'infil-\ntration', 'seep': 'exfil-\ntration', 'nb': 'neighbours', 'perc': 'perco-\nlation',
 'over': 'excess\n(layer 1 →\nsurface)',
 'inex': 'inflow,\neruption', 'nbN': 'neigh-\nbours\n× $N$', 'l2': '2', 'l1': '1', 'land': 'land', 'sea': 'sea',
 'p1': '1', 'p2': '2',
 'keys': [('down', ORANGE, 'downward (infiltration)'), ('up', GREEN, 'upward (exfiltration, excess, land outfall)'),
          ('h', BLUE, 'with neighbour cells (lateral)'), ('both', INK, 'from the higher head to the lower'),
          ('down', MUTED, 'out of the domain')],
 'notes': ['The stages run in this order, and the order is part of the coupling. Stage ② of the same update uses the '
           'factor from ①, and the water level lowered by pumping in ⑥ is seen by ③–⑤ in the next update. Stages of '
           'models not in use are skipped.',
           'Both ② and ⑤(i) take surface water $h$ (② first). Stage ⑤ runs (i)–(iv) in order, and only the lateral '
           'flow (ii) is split into $N$ substeps to meet its stability limit. The other stages run once per '
           '$\\Delta t_s$.',
           'The partner layer of ⑤(iii) is chosen by gwc_leak_layer (1 = soil, 2 = weathered bedrock), and the layer '
           'of ⑥ by gwp_layer for each well. ⑤(iv) discharges to the sea (out of the domain) when a sea cell is among '
           'the 8 neighbours, and otherwise to the own cell\'s surface.'],
 'foot': 'Schematic. Rows are storages (column-equivalent depths) and columns are stages. Arrows show direction only, '
         'not amounts.'}}

ROWFILL = [WATER, SOIL, '#d8c9ae', '#e2e0da', 'white']


def order_boxes(ax, t, y0):
    w, gap, h = 300, 46, 62
    for k, (title, sub) in enumerate(t['boxes']):
        x = 48 + k * (w + gap)
        hi = (k == 2)
        rect(ax, x, y0, w, h, '#eaf2fc' if hi else 'white', BLUE if hi else INK, 1.6 if hi else 1.0, zorder=3)
        if sub:
            text(ax, x + w / 2, y0 + 9, title, 10.5, ha='center', weight='bold')
            text(ax, x + w / 2, y0 + 35, sub, 9.0, MUTED, ha='center')
        else:
            text(ax, x + w / 2, y0 + h / 2, title, 10.5, ha='center', va='center', weight='bold')
        if k < 4:
            arrow(ax, [(x + w + 4, y0 + h / 2), (x + w + gap - 4, y0 + h / 2)], INK, 1.4, size=10)
        if t['bnotes'][k]:
            mparagraph(ax, x, y0 + h + 8, t['bnotes'][k], w, 8.8, MUTED)


def order_grid(ax, t, y0):
    """貯留の行 × 段の列。返り値は表の下端の y。"""
    xl, x0 = 48, 236
    widths = [176, 176, 236, 236, 504, 176]
    xs = np.cumsum([x0] + widths)                 # 列の境界
    hh, rh = 80, [80, 80, 80, 80, 56]
    ys = np.cumsum([y0 + hh] + rh)                # 行の境界(ys[0] = 表頭の下)
    yc = [(ys[k] + ys[k + 1]) / 2 for k in range(5)]
    for k in range(5):
        rect(ax, xl, ys[k], xs[-1] - xl, rh[k], ROWFILL[k], zorder=1, alpha=.75 if k < 4 else 1)
        name, sym = t['rows'][k]
        text(ax, xl + 10, yc[k], name + ('\n' + sym if sym else ''), 9.6, va='center')
    line(ax, [(xl, ys[-1]), (xs[-1], ys[-1])], MUTED, .9, ls=(0, (3, 3)), z=2)
    for x in xs:
        line(ax, [(x, y0), (x, ys[-1])], RULE, 1.0, z=2)
    line(ax, [(xl, y0), (xs[-1], y0)], RULE, 1.0, z=2)
    for y in ys[:-1]:
        line(ax, [(xl, y), (xs[-1], y)], RULE, 1.0, z=2)
    for k, (name, flag) in enumerate(t['cols']):
        cx = (xs[k] + xs[k + 1]) / 2
        text(ax, cx, y0 + 8, name, 10.2, ha='center', weight='bold')
        text(ax, cx, y0 + 30, flag, 8.8, MUTED, ha='center')
    # ⑤ の中の (i)〜(iv)
    sw = widths[4] / 4
    sc = [xs[4] + sw * (k + 0.5) for k in range(4)]
    for k in range(4):
        text(ax, sc[k], y0 + 54, t['sub5'][k], 8.8, INK, ha='center')
        if k:
            line(ax, [(xs[4] + sw * k, y0 + 50), (xs[4] + sw * k, ys[-1])], RULE, .8, ls=(0, (2, 3)), z=2)
    top = lambda r: ys[r] + 14
    bot = lambda r: ys[r + 1] - 14
    # ① 凍土
    c = (xs[0] + xs[1]) / 2
    text(ax, c, ys[1], t['frost'], 9.0, MUTED, ha='center', va='center')
    # ② 鉛直
    c = (xs[1] + xs[2]) / 2
    arrow(ax, [(c, yc[0] - 8), (c, yc[1] + 10)], ORANGE, 1.9, size=12)
    text(ax, c + 10, yc[0] - 6, t['infil'], 9.0, ORANGE, va='top')
    text(ax, c + 10, yc[0] + 44, t['rf'], 9.0, MUTED, va='top')
    # ③ 層 1 の側方
    c = (xs[2] + xs[3]) / 2
    hbiarrow(ax, c - 86, c + 10, yc[1] + 8)
    text(ax, c - 38, yc[1] + 2, t['nb'], 9.0, BLUE, ha='center', va='bottom')
    arrow(ax, [(c + 56, yc[1] + 8), (c + 56, yc[0] - 8)], GREEN, 1.9, size=12)
    text(ax, c + 64, yc[0] + 4, t['seep'], 9.0, GREEN, va='top')
    # ④ 層 2
    c = (xs[3] + xs[4]) / 2
    arrow(ax, [(c - 72, yc[1] - 6), (c - 72, yc[2] + 10)], ORANGE, 1.9, size=12)
    text(ax, c - 64, yc[1] + 4, t['perc'], 9.0, ORANGE, va='top')
    hbiarrow(ax, c - 40, c + 40, yc[2] + 16)
    text(ax, c, yc[2] + 10, t['nb'], 9.0, BLUE, ha='center', va='bottom')
    arrow(ax, [(c + 66, yc[2] + 4), (c + 66, yc[0] - 8)], GREEN, 1.9, size=12)
    text(ax, c + 58, yc[0] + 4, t['over'], 9.0, GREEN, ha='right', va='top')
    # ⑤ 管路層
    biarrow(ax, (sc[0] - 14, yc[0] - 8), (sc[0] - 14, yc[3] + 8), INK, 1.5)
    text(ax, sc[0] - 4, yc[1] + 6, t['inex'], 9.0, INK, va='top')
    hbiarrow(ax, sc[1] - 44, sc[1] + 44, yc[3] + 14)
    text(ax, sc[1], yc[3] + 8, t['nbN'], 9.0, BLUE, ha='center', va='bottom')
    biarrow(ax, (sc[2] - 22, yc[3] - 6), (sc[2] - 22, yc[2] + 4), INK, 1.5)
    biarrow(ax, (sc[2] + 22, yc[3] - 6), (sc[2] + 22, yc[1] + 4), INK, 1.5)
    text(ax, sc[2] - 30, yc[2] + 2, t['l2'], 9.0, MUTED, ha='right', va='center')
    text(ax, sc[2] + 30, yc[1] + 2, t['l1'], 9.0, MUTED, va='center')
    arrow(ax, [(sc[3] - 22, yc[3] - 6), (sc[3] - 22, yc[0] - 8)], GREEN, 1.9, size=12)
    text(ax, sc[3] - 14, yc[0] + 4, t['land'], 9.0, GREEN, va='top')
    arrow(ax, [(sc[3] + 22, yc[3] + 4), (sc[3] + 22, yc[4] + 8)], MUTED, 1.9, size=12)
    text(ax, sc[3] + 30, yc[3] + 10, t['sea'], 9.0, MUTED, va='top')
    # ⑥ 揚水
    c = (xs[5] + xs[6]) / 2
    arrow(ax, [(c - 26, yc[1] - 4), (c - 26, yc[4] + 8)], MUTED, 1.9, size=12)
    arrow(ax, [(c + 26, yc[2] - 4), (c + 26, yc[4] + 8)], MUTED, 1.9, size=12)
    text(ax, c - 34, yc[1] - 4, t['p1'], 9.0, MUTED, ha='right', va='center')
    text(ax, c + 34, yc[2] - 4, t['p2'], 9.0, MUTED, va='center')
    return ys[-1]


def build_order(lang):
    t = TO[lang]
    fig, ax = canvas(1200)
    text(ax, 48, 24, t['a'], 12, weight='bold')
    order_boxes(ax, t, 60)
    text(ax, 48, 212, t['b'], 12, weight='bold')
    yb = order_grid(ax, t, 250)
    y = key_items(ax, 48, yb + 18, t['keys'])
    y = notes(ax, 48, y + 4, t['notes'], 1700)
    line(ax, [(48, y + 4), (1752, y + 4)], RULE, .9)
    text(ax, 48, y + 16, t['foot'], 9.0, MUTED)
    fit_height(fig, ax, y + 52)
    return fig


# ---------------------------------------------------------------- 図 3 側方流の安定条件
KSH, SY, SD, D13 = 1.0e-4, 0.2, 1.0, 1.0 / 3.0
SUM_L_DS = 4 - 2 * D13                           # Σ L_k/Δs_k(正方格子、gw_diagratio = d)


def dt_diff(dx):
    return SY * dx * dx / (2 * KSH * SD * SUM_L_DS)


def dt_slope(dx, s):
    return SY * dx / (KSH * s)                    # 格子軸の向きの一様な勾配: Σ L_k S_k = Δx S


TD = {'ja': {
 'a': '(a) エッジ流量の水頭差の 2 つの項(縦断)',
 'b': '(b) 時間刻みの上限と勾配(既定の値)',
 'ground': '地盤 $z$', 'bottom': '土層の底 $z_b = z - s_d$', 'cell_c': 'セル $c$', 'cell_n': 'セル $n$',
 'hgw': '$h_{gw}$', 'dzb': '$z_{b,c} - z_{b,n}$', 'ds': '$\\Delta s_k$',
 'q': '$q$: 厚さが同じでも下へ流れる',
 'terms': [('底の勾配の項(移流)', '$K_{sh}\\,h_e\\,S_k\\,L_k$、$S_k = (z_{b,c} - z_{b,n})/\\Delta s_k$',
            '$\\Delta t_s \\leq s_y\\,\\Delta x\\,\\Delta y\\,/\\,(K_{sh}\\,\\max\\sum_k L_k \\max(0,\\,S_k))$', '超えると警告'),
           ('厚さの差の項(拡散)', '$K_{sh}\\,h_e\\,(h_{gw,c} - h_{gw,n})\\,L_k/\\Delta s_k$',
            '$\\Delta t_s \\leq s_y\\,\\Delta x\\,\\Delta y\\,/\\,(2\\,K_{sh}\\,\\max(s_d)\\sum_k L_k/\\Delta s_k)$',
            '超えると停止')],
 'xb': '勾配 $S$(水頭の底の勾配。tan)', 'yb': '$\\Delta t_s$ の上限 (s)',
 'slope': '移流(勾配): 超えると警告', 'diff': '拡散: 超えると停止', 'dx': '$\\Delta x$ = {:g} m',
 'cross': '交わる勾配', 'hour': '1 時間', 'day': '1 日',
 'notes': ['既定の値: $K_{sh}$ = 1e-4 m/s(360 mm/h)、$s_y$ = 0.2、$s_d$ = 1 m、gw_diagratio = 1/3、正方格子。'
           'どちらの上限も $1/K_{sh}$ と $s_y$ に比例し、拡散の上限はさらに $1/s_d$ に比例する。',
           '勾配の上限 $s_y\\,\\Delta x/(K_{sh}S)$ は格子軸の向きの一様な勾配の値で、斜めの向きでは 0.85 倍になる。2 つが交わる勾配は'
           ' $S = 2\\,s_d(4 - 2d)/\\Delta x$($d$ = gw_diagratio)で、これより急な斜面では移流の上限のほうが小さい(格子が粗いほど緩い勾配から)。',
           '検査は初期の地形で 1 回だけ。$\\Delta t_s$ = dt_gwflow を長くとるほど上限を超えやすい。'],
 'foot': '模式図と式から描いたグラフ(計算結果ではない)。'},
 'en': {
 'a': '(a) The two parts of the head difference of an edge flux (long section)',
 'b': '(b) Upper limit of the time step against slope (defaults)',
 'ground': 'ground $z$', 'bottom': 'soil bottom $z_b = z - s_d$', 'cell_c': 'cell $c$', 'cell_n': 'cell $n$',
 'hgw': '$h_{gw}$', 'dzb': '$z_{b,c} - z_{b,n}$', 'ds': '$\\Delta s_k$',
 'q': '$q$: flows downhill even at equal thickness',
 'terms': [('bottom slope part (advective)', '$K_{sh}\\,h_e\\,S_k\\,L_k$, $S_k = (z_{b,c} - z_{b,n})/\\Delta s_k$',
            '$\\Delta t_s \\leq s_y\\,\\Delta x\\,\\Delta y\\,/\\,(K_{sh}\\,\\max\\sum_k L_k \\max(0,\\,S_k))$',
            'warns when exceeded'),
           ('thickness difference part (diffusive)', '$K_{sh}\\,h_e\\,(h_{gw,c} - h_{gw,n})\\,L_k/\\Delta s_k$',
            '$\\Delta t_s \\leq s_y\\,\\Delta x\\,\\Delta y\\,/\\,(2\\,K_{sh}\\,\\max(s_d)\\sum_k L_k/\\Delta s_k)$',
            'stops when exceeded')],
 'xb': 'slope $S$ (of the head bottom; tan)', 'yb': 'upper limit of $\\Delta t_s$ (s)',
 'slope': 'advective (slope): warns', 'diff': 'diffusive: stops', 'dx': '$\\Delta x$ = {:g} m',
 'cross': 'crossing slope', 'hour': '1 hour', 'day': '1 day',
 'notes': ['Defaults: $K_{sh}$ = 1e-4 m/s (360 mm/h), $s_y$ = 0.2, $s_d$ = 1 m, gw_diagratio = 1/3, square cells. '
           'Both limits scale with $1/K_{sh}$ and with $s_y$; the diffusive limit also scales with $1/s_d$.',
           'The slope limit $s_y\\,\\Delta x/(K_{sh}S)$ is for a uniform slope along a grid axis; along a diagonal it is 0.85 '
           'times that. The two limits cross at $S = 2\\,s_d(4 - 2d)/\\Delta x$ ($d$ = gw_diagratio); on steeper '
           'slopes the advective limit is the smaller one (from gentler slopes on coarser grids).',
           'Both are checked once, on the initial topography. A longer $\\Delta t_s$ = dt_gwflow exceeds them '
           'more easily.'],
 'foot': 'A schematic and a graph drawn from the formulas (not computed results).'}}


def dt_section(ax, t):
    """斜面の縦断: 地盤・土層の底・飽和帯(厚さ同じ)と、セル c・n の水頭。底の勾配は土層の底の下の三角で示す。"""
    x0, x1 = 70, 860
    zg = lambda x: 120 + (x - x0) * 0.18       # 地盤
    zb = lambda x: zg(x) + 124                  # 土層の底
    zw = lambda x: zb(x) - 54                   # 地下水面(厚さ一定)
    xx = np.array([x0, x1])
    poly(ax, [(x0, zg(x0)), (x1, zg(x1)), (x1, zb(x1)), (x0, zb(x0))], SOIL, 1)
    poly(ax, [(x0, zw(x0)), (x1, zw(x1)), (x1, zb(x1)), (x0, zb(x0))], SAT, 2)
    poly(ax, [(x0, zb(x0)), (x1, zb(x1)), (x1, zb(x1) + 70), (x0, zb(x0) + 70)], ROCK, 1)
    line(ax, list(zip(xx, zg(xx))), INK, 1.4, z=8)
    line(ax, list(zip(xx, zw(xx))), BLUE, 1.2, z=8)
    line(ax, list(zip(xx, zb(xx))), BED, 1.4, z=8)
    xb = [80, 340, 600, 860]                    # セルの境界(c = 中央、n = 右)
    xc, xn = (xb[1] + xb[2]) / 2, (xb[2] + xb[3]) / 2
    for x in xb[:3]:
        line(ax, [(x, zg(x) - 8), (x, zb(x) + 70)], MUTED, .8, ls=(0, (2, 3)), z=6)
    for x, key, hk, dl in ((xc, 'cell_c', '$H_c$', 0), (xn, 'cell_n', '$H_n$', 45)):   # dl: q の引き出し線を避ける
        ax.plot([x], [zw(x)], 'o', ms=4.5, color=BLUE, zorder=12)
        wt_mark(ax, x, zw(x) - 1)
        text(ax, x, zw(x) - 16, hk, 9.6, BLUE, ha='center', va='bottom')
        text(ax, x + dl, zg(x + dl) - 10, t[key], 9.6, ha='center', va='bottom')
    text(ax, x0 + 4, zg(x0) - 10, t['ground'], 9.4, va='bottom')
    # 飽和帯の厚さ(両セルで同じ)
    for x, sgn in ((xc - 40, -1), (xn + 40, 1)):
        vdim(ax, x, zw(x), zb(x), BLUE, 1.0)
        text(ax, x + 6 * sgn, (zw(x) + zb(x)) / 2 + 2, t['hgw'], 9.4, BLUE, ha='right' if sgn < 0 else 'left',
             va='center')
    # 底の勾配の三角(土層の底の下)
    line(ax, [(xc, zb(xc)), (xc, zb(xn)), (xn, zb(xn))], INK, 1.0, ls=(0, (3, 2)), z=9)
    text(ax, xc - 8, (zb(xc) + zb(xn)) / 2, t['dzb'], 9.4, ha='right', va='center')
    text(ax, (xc + xn) / 2, zb(xn) + 6, t['ds'], 9.4, ha='center', va='top')
    text(ax, x1, zb(x1) + 76, t['bottom'], 9.4, BED, ha='right', va='top')
    # 斜面に沿う流れ
    xa0, xa1 = xb[2] - 70, xb[2] + 70
    arrow(ax, [(xa0, (zw(xa0) + zb(xa0)) / 2), (xa1, (zw(xa1) + zb(xa1)) / 2)], GREEN, 2.2, size=12)
    line(ax, [(xb[2] + 40, (zw(xb[2] + 40) + zb(xb[2] + 40)) / 2 - 6), (760, 140)], MUTED, .8, z=14)
    text(ax, 880, 136, t['q'], 9.4, GREEN, ha='right', va='bottom')
    return zb(x1) + 100


def build_dtlimit(lang):
    t = TD[lang]
    fig, ax = canvas(900)
    text(ax, 48, 24, t['a'], 12, weight='bold')
    text(ax, 960, 24, t['b'], 12, weight='bold')
    ys = dt_section(ax, t)
    y = ys + 6
    for k, (name, flux, cond, act) in enumerate(t['terms']):
        col = GREEN if k == 0 else BLUE
        text(ax, 48, y, name, 10.4, col, weight='bold')
        text(ax, 48, y + 28, flux, 10)
        text(ax, 48, y + 62, cond, 10)
        text(ax, 48, y + 104, act, 9.4, MUTED)
        y += 140
    a = plot_axes(fig, 1040, 70, 680, 430)
    S = np.logspace(-3, 0, 200)
    keys = []
    for dx, col in ((10.0, BLUE), (30.0, ORANGE), (100.0, GREEN)):
        a.plot(S, dt_slope(dx, S), color=col, lw=2.0)
        a.plot(S, np.full_like(S, dt_diff(dx)), color=col, lw=1.6, ls=(0, (5, 3)))
        sx = 2 * SD * SUM_L_DS / dx
        if sx <= 1.0:
            a.plot([sx], [dt_diff(dx)], 'o', ms=6, color=col, mec='white', mew=1.2, zorder=6)
        keys.append((col, '-', 2.0, t['dx'].format(dx)))
    for v, key in ((3600.0, 'hour'), (86400.0, 'day')):
        a.axhline(v, color=MUTED, lw=1.0, ls=':')
        a.text(1.0e-3 * 1.15, v * 1.12, t[key], fontsize=9, color=MUTED, va='bottom')
    a.set_xscale('log'); a.set_yscale('log')
    a.set(xlim=(1e-3, 1.0), ylim=(1e3, 1e8))
    a.set_xlabel(t['xb'], fontsize=10); a.set_ylabel(t['yb'], fontsize=10)
    a.grid(True, which='major', color=RULE, lw=.6)
    yl = 560
    for col, ls, lw, label in keys:
        line(ax, [(1040, yl + 11), (1084, yl + 11)], col, lw, ls=ls)
        text(ax, 1096, yl, label, 9.4)
        yl += 28
    yl2 = 560
    for ls, lw, label in (('-', 2.0, t['slope']), ((0, (5, 3)), 1.6, t['diff'])):
        line(ax, [(1300, yl2 + 11), (1344, yl2 + 11)], INK, lw, ls=ls)
        text(ax, 1356, yl2, label, 9.4)
        yl2 += 28
    ax.plot([1322], [yl2 + 11], 'o', ms=6, color=INK, mec='white', mew=1.2, zorder=20)
    text(ax, 1356, yl2, t['cross'], 9.4)
    yn = notes(ax, 960, max(yl, yl2 + 28) + 14, t['notes'], 790)
    yy = max(y, yn) + 6
    line(ax, [(48, yy), (1752, yy)], RULE, .9)
    text(ax, 48, yy + 12, t['foot'], 9.0, MUTED)
    fit_height(fig, ax, yy + 48)
    return fig


# ---------------------------------------------------------------- 図 4 管路層の流束則
DS, EPS = 10.0, 0.01
CW, CO, G = 2.66, 0.15, 9.81

TL = {'ja': {
 'a': '(a) エッジ流量と水頭差($\\Delta s_k$ = 10 m、gwc_eps_h = 0.01 m)',
 'b': '(b) 地表交換(枡 1 個あたり、既定の係数)',
 'xa': '水頭差 $|H_c - H_n|$ (m)', 'ya': '$q_k/(C_k f_e)$',
 'sq': '√ 則(f_gwc_fluxlaw = 2、既定)', 'sqtrue': '√ の式のまま(線形化しない場合)',
 'lin': '線形則(f_gwc_fluxlaw = 1)', 'eps': '$\\varepsilon_h$', 'unit': '単位の勾配\n($\\Delta H = \\Delta s$)',
 'linz': '線形化(傾き $\\sqrt{1/(\\Delta s\\,\\varepsilon_h)}$)',
 'xb': '地表の水深 $h$(堰)または水頭差 $\\Delta H$(オリフィス) (m)', 'yb': '1 個あたりの流量 (m³/s)',
 'weir': '堰: $c_w\\,h^{3/2}$($c_w$ = 2.66)— 満管でない流入',
 'orif': 'オリフィス: $c_o\\sqrt{2g\\,\\Delta H}$($c_o$ = 0.15)— 満管の流入・噴出',
 'cross': '約 0.25 m で等しい',
 'notes': ['$C_k$ は満管・単位の動水勾配の通水能なので、2 つの則は勾配 1 で一致する。勾配 $S$ が緩いほど √ 則が多く運び、'
           '線形則の $1/\\sqrt{S}$ 倍になる($S$ = 1e-2 で 10 倍)。水頭差が $\\varepsilon_h$ 未満の線形化の範囲では'
           ' $\\sqrt{\\Delta s_k/\\varepsilon_h}$ 倍(この図で約 32 倍)のまま。',
           '√ 則は水頭差 0 で感度が無限になるので、$\\varepsilon_h$ 未満を線形化する。安定条件はその傾き'
           ' $\\sqrt{1/(\\Delta s\\,\\varepsilon_h)}$ を使い、$\\varepsilon_h$ を小さくするとサブサイクルが増える。',
           'セルの地表交換は 1 個あたりの流量 × 密度 $N$ × セルの面積で、水頭が等しくなる量で頭打ちにする。'
           '堰とオリフィスは管の状態で使い分ける(地下水の章の図 3)。'],
 'foot': '式から描いたグラフ(計算結果ではない)。'},
 'en': {
 'a': '(a) Edge flux against head difference ($\\Delta s_k$ = 10 m, gwc_eps_h = 0.01 m)',
 'b': '(b) Surface exchange (per inlet, default coefficients)',
 'xa': 'head difference $|H_c - H_n|$ (m)', 'ya': '$q_k/(C_k f_e)$',
 'sq': '√ law (f_gwc_fluxlaw = 2, default)', 'sqtrue': '√ formula as is (without linearisation)',
 'lin': 'linear law (f_gwc_fluxlaw = 1)', 'eps': '$\\varepsilon_h$', 'unit': 'unit gradient\n($\\Delta H = \\Delta s$)',
 'linz': 'linearised (slope $\\sqrt{1/(\\Delta s\\,\\varepsilon_h)}$)',
 'xb': 'surface depth $h$ (weir) or head difference $\\Delta H$ (orifice) (m)', 'yb': 'flow per inlet (m³/s)',
 'weir': 'weir: $c_w\\,h^{3/2}$ ($c_w$ = 2.66) — inflow, not full',
 'orif': 'orifice: $c_o\\sqrt{2g\\,\\Delta H}$ ($c_o$ = 0.15) — inflow when full, eruption',
 'cross': 'equal at about 0.25 m',
 'notes': ['$C_k$ is the conductance of a full conduit at unit hydraulic gradient, so the two laws agree at gradient 1. '
           'On a gentler gradient $S$ the √ law carries $1/\\sqrt{S}$ times the linear law (10 times at $S$ = 1e-2); in '
           'the linearised range (head difference below $\\varepsilon_h$) the factor stays at '
           '$\\sqrt{\\Delta s_k/\\varepsilon_h}$ (about 32 here).',
           'The √ law has infinite sensitivity at zero head difference, so it is linearised below '
           '$\\varepsilon_h$. The stability limit uses that slope $\\sqrt{1/(\\Delta s\\,\\varepsilon_h)}$; a smaller '
           '$\\varepsilon_h$ means more substeps.',
           'The surface exchange of a cell is the flow per inlet × density $N$ × cell area, capped at the amount that '
           'equalises the heads. Weir and orifice apply in different conduit states (figure 3 of the groundwater chapter).'],
 'foot': 'Graphs drawn from the formulas (not computed results).'}}


def build_conduit_law(lang):
    t = TL[lang]
    fig, ax = canvas(900)
    text(ax, 48, 24, t['a'], 12, weight='bold')
    text(ax, 960, 24, t['b'], 12, weight='bold')
    a = plot_axes(fig, 130, 70, 680, 430)
    dh = np.logspace(-4, 1, 400)
    sq = np.where(dh >= EPS, np.sqrt(dh / DS), dh * np.sqrt(1.0 / (DS * EPS)))
    a.plot(dh, sq, color=BLUE, lw=2.2)
    lo = dh < EPS
    a.plot(dh[lo], np.sqrt(dh[lo] / DS), color=BLUE, lw=1.2, ls=':')
    a.plot(dh, dh / DS, color=ORANGE, lw=1.8, ls=(0, (5, 3)))
    a.axvline(EPS, color=MUTED, lw=1.0, ls=':')
    a.text(EPS * 1.12, 2e-5, t['eps'], fontsize=10, color=MUTED, va='bottom')
    a.plot([DS], [1.0], 'o', ms=6, color=INK, mec='white', mew=1.2, zorder=6)
    a.annotate(t['unit'], xy=(DS, 1.0), xytext=(0.9, 0.012), fontsize=9, color=INK, ha='left', va='top',
               arrowprops=dict(arrowstyle='-', color=INK, lw=.8))
    a.annotate(t['linz'], xy=(1.6e-3, 1.6e-3 * np.sqrt(1 / (DS * EPS))), xytext=(1.2e-4, 3e-2), fontsize=9,
               color=BLUE, arrowprops=dict(arrowstyle='-', color=BLUE, lw=.8))
    a.set_xscale('log'); a.set_yscale('log')
    a.set(xlim=(1e-4, 10.0), ylim=(1e-5, 1.5))
    a.set_xlabel(t['xa'], fontsize=10); a.set_ylabel(t['ya'], fontsize=10)
    a.grid(True, which='major', color=RULE, lw=.6)
    y = 560
    for col, ls, lw, label in ((BLUE, '-', 2.2, t['sq']), (BLUE, ':', 1.2, t['sqtrue']),
                               (ORANGE, (0, (5, 3)), 1.8, t['lin'])):
        line(ax, [(130, y + 11), (174, y + 11)], col, lw, ls=ls)
        text(ax, 186, y, label, 9.4)
        y += 28
    b = plot_axes(fig, 1040, 70, 680, 430)
    hv = np.linspace(0, 0.5, 300)
    b.plot(hv, CW * hv ** 1.5, color=ORANGE, lw=2.0)
    b.plot(hv, CO * np.sqrt(2 * G * hv), color=GREEN, lw=2.0)
    hx = (CO * np.sqrt(2 * G) / CW)
    b.plot([hx], [CW * hx ** 1.5], 'o', ms=6, color=INK, mec='white', mew=1.2, zorder=6)
    b.annotate(t['cross'], xy=(hx, CW * hx ** 1.5), xytext=(0.30, 0.16), fontsize=9, color=INK,
               arrowprops=dict(arrowstyle='-', color=INK, lw=.8))
    b.set(xlim=(0, 0.5), ylim=(0, 1.0))
    b.set_xlabel(t['xb'], fontsize=10); b.set_ylabel(t['yb'], fontsize=10)
    b.grid(True, which='major', color=RULE, lw=.6)
    yb = 560
    for col, label in ((ORANGE, t['weir']), (GREEN, t['orif'])):
        line(ax, [(1040, yb + 11), (1084, yb + 11)], col, 2.0)
        text(ax, 1096, yb, label, 9.4)
        yb += 28
    yn = notes(ax, 48, max(y, yb) + 16, t['notes'], 1700)
    line(ax, [(48, yn + 2), (1752, yn + 2)], RULE, .9)
    text(ax, 48, yn + 14, t['foot'], 9.0, MUTED)
    fit_height(fig, ax, yn + 50)
    return fig


# ---------------------------------------------------------------- 図 5 1 セル幅の線として置く管
TP = {'ja': {
 'a': '(a) 軸の向きの線', 'b': '(b) 斜めの向きの線', 'c': '(c) 線に沿って運べる流量(満管・定常)',
 'trunk': '線のセル($c_{nd}$ が大きい)', 'branch': '面のセル(支線)',
 'wa': '軸のエッジ\n$(1-d)\\Delta$ = 0.414$\\Delta$', 'wd': '斜めのエッジ\n$d\\Delta/\\sqrt{2}$ = 0.414$\\Delta$',
 'mn': '線の外へのエッジ:\n小さい方の $c_{nd}$\n(min 規約)',
 'bars': [('$c_{nd} = C/(0.414\\Delta)$', 1.0, '$C$ を運ぶ'),
          ('$c_{nd} = C/\\Delta$(examples/sewer_hybrid の幹線)', 0.414, '0.414 $C$')],
 'xc': '線に沿う流量 ÷ 満管の通水能 $C$',
 'notes': ['既定の gwc_diagratio = 2/(2 + √2) では 8 本の通過幅がどれも 0.414$\\Delta$ なので、軸の向きでも斜めの向きでも、'
           '線のセルに $c_{nd} = C/(0.414\\Delta)$ を与えれば線は $C$ を運ぶ。',
           '線から外へ出るエッジは、隣のセルとの小さい方の通水能密度になる。管路層には塞がれた斜めの振り替えはなく、'
           '線に沿う流れは線のエッジだけを通る。',
           '(c) は満管・定常の流れで測った値(developer.md §125)。面に広がる管網では $c_{nd} = C$ × 本数/格子幅 のままでよい。'],
 'foot': '模式図。エッジの線の太さは通水能の大小だけを表す。'},
 'en': {
 'a': '(a) A line along a grid axis', 'b': '(b) A diagonal line', 'c': '(c) Flow the line carries (full, steady)',
 'trunk': 'line cells (large $c_{nd}$)', 'branch': 'area cells (branches)',
 'wa': 'axis edge\n$(1-d)\\Delta$ = 0.414$\\Delta$', 'wd': 'diagonal edge\n$d\\Delta/\\sqrt{2}$ = 0.414$\\Delta$',
 'mn': 'edges leaving the line:\nthe smaller $c_{nd}$\n(min rule)',
 'bars': [('$c_{nd} = C/(0.414\\Delta)$', 1.0, 'carries $C$'),
          ('$c_{nd} = C/\\Delta$ (trunk of examples/sewer_hybrid)', 0.414, '0.414 $C$')],
 'xc': 'flow along the line ÷ full-pipe conductance $C$',
 'notes': ['With the default gwc_diagratio = 2/(2 + √2) all 8 passage widths are 0.414$\\Delta$, so a line along an '
           'axis or a diagonal carries $C$ when its cells are given $c_{nd} = C/(0.414\\Delta)$.',
           'An edge leaving the line takes the smaller conductance density of the two cells. The conduit layer has no '
           'transfer of blocked diagonal shares, so flow along the line passes only through the line\'s own edges.',
           'The values in (c) were measured with full, steady flow (developer.md §125). For a conduit network spread '
           'over an area, $c_{nd} = C$ × number of pipes / grid spacing still applies.'],
 'foot': 'Schematic. The thickness of an edge line shows only whether its conductance is large or small.'}}

PIPE = '#9ec3ea'


def pipe_grid(ax, x0, y0, nx, ny, d, trunk, diag):
    """セルの格子と、線のセル(trunk の (i, j))・エッジ。diag: 線が斜めの向き。"""
    tr = set(trunk)
    for j in range(ny):
        for i in range(nx):
            rect(ax, x0 + i * d, y0 + j * d, d, d, PIPE if (i, j) in tr else '#f3f1ec', 'white', 2.0, zorder=1)
    cen = lambda i, j: (x0 + (i + 0.5) * d, y0 + (j + 0.5) * d)
    for j in range(ny):
        for i in range(nx):
            for di, dj in ((1, 0), (0, 1), (1, 1), (1, -1)):
                i2, j2 = i + di, j + dj
                if not (0 <= i2 < nx and 0 <= j2 < ny):
                    continue
                both = (i, j) in tr and (i2, j2) in tr
                touch = (i, j) in tr or (i2, j2) in tr
                if both:
                    line(ax, [cen(i, j), cen(i2, j2)], BLUE, 6.0, z=6)
                elif touch:
                    line(ax, [cen(i, j), cen(i2, j2)], MUTED, 1.0, z=5)
                else:
                    line(ax, [cen(i, j), cen(i2, j2)], RULE, .8, z=4)
    for (i, j) in trunk:
        ax.plot(*cen(i, j), 'o', ms=5, color=INK, zorder=8)
    return cen


def build_linepipe(lang):
    t = TP[lang]
    fig, ax = canvas(900)
    d = 96
    text(ax, 48, 24, t['a'], 12, weight='bold')
    ca = pipe_grid(ax, 60, 70, 5, 3, d, [(i, 1) for i in range(5)], False)
    text(ax, 610, 24, t['b'], 12, weight='bold')
    cb = pipe_grid(ax, 620, 70, 4, 4, d, [(k, 3 - k) for k in range(4)], True)
    # (a) の注記
    p0, p1 = ca(1, 1), ca(2, 1)
    line(ax, [((p0[0] + p1[0]) / 2, p0[1] - 6), (250, 410 - 6)], MUTED, .8, z=14)
    text(ax, 60, 410, t['wa'], 9.4, BLUE, va='top')
    q0, q1 = ca(3, 1), ca(4, 0)
    line(ax, [((q0[0] + q1[0]) / 2 + 4, (q0[1] + q1[1]) / 2), (430, 410 - 6)], MUTED, .8, z=14)
    text(ax, 330, 410, t['mn'], 9.4, MUTED, va='top')
    # (b) の注記
    r0, r1 = cb(1, 2), cb(2, 1)
    line(ax, [((r0[0] + r1[0]) / 2 + 4, (r0[1] + r1[1]) / 2 + 4), (760, 504)], MUTED, .8, z=14)
    text(ax, 620, 508, t['wd'], 9.4, BLUE, va='top')
    # 凡例
    y = 600
    rect(ax, 60, y, 26, 18, PIPE, zorder=3); text(ax, 96, y, t['trunk'], 9.4)
    rect(ax, 330, y, 26, 18, '#f3f1ec', RULE, 1.0, zorder=3); text(ax, 366, y, t['branch'], 9.4)
    # (c)
    text(ax, 1080, 24, t['c'], 12, weight='bold')
    a = plot_axes(fig, 1100, 80, 600, 240)
    vals = [bb[1] for bb in t['bars']]
    yy = np.arange(len(vals))[::-1] * 1.4
    a.barh(yy, vals, height=0.5, color=[BLUE, ORANGE])
    for k, (nm, v, lab) in enumerate(t['bars']):
        a.text(v + 0.02, yy[k], lab, va='center', fontsize=10, color=INK)
        a.text(0.0, yy[k] + 0.34, nm, va='bottom', fontsize=9.6, color=INK)
    a.set_yticks([])
    a.set(xlim=(0, 1.25), ylim=(-0.5, yy[0] + 0.9))
    a.set_xlabel(t['xc'], fontsize=10)
    a.spines['left'].set_visible(False)
    yn = notes(ax, 1080, 400, t['notes'], 670)
    yy0 = max(yn, 640) + 6
    line(ax, [(48, yy0), (1752, yy0)], RULE, .9)
    text(ax, 48, yy0 + 12, t['foot'], 9.0, MUTED)
    fit_height(fig, ax, yy0 + 48)
    return fig


# ---------------------------------------------------------------- 図 6 薄い止水壁
TIDE = 2 * np.pi / (12.4206 * 3600)                    # M2 の角振動数 (1/s)
WALL_K, WALL_SY, WALL_B, WALL_T = 1.0e-3, 0.09, 40.0, 0.55     # (a) の例の帯水層と壁の厚さ
DIAG = 1.0 / 3.0                                       # 斜めの配分(gw_diagratio の既定)


def tide_wall(x):
    """壁を挟む振幅の比と、周期に対する遅れ。x = λ/√(ω s_y K/(2b))。"""
    ratio = 1 / (1 + (1 + 1j) / x)
    return np.abs(ratio), -np.angle(ratio) / (2 * np.pi)


def over_loss(s):
    """上の割合 s だけが開いた薄い壁の余分の長さ ℓ/T(平行な底と水面の間の 2 次元の流れ)。"""
    return 4 / np.pi * np.log(1 / np.sin(np.pi * s / 2))


def stair(theta, d):
    """格子に対して θ(0〜45°)傾いた壁の漏れの、実際の長さの壁に対する倍率。"""
    return np.cos(theta) + (1 - d) * np.sin(theta)


TW = {'ja': {
 'a': '(a) 壁を挟む潮汐の比と遅れ', 'b': '(b) 天端を越える流れの余分の長さ', 'c': '(c) 斜めの壁の漏れの割り増し',
 'ya1': '振幅の比', 'ya2': '遅れ / 周期', 'xa': '$\\lambda\\,/\\sqrt{\\omega s_y K/(2b)}$',
 'eighth': '上限 1/8', 'kw': '$K_w$ = {} m/s',
 'xb': '天端より上の割合 $s$', 'yb': '余分の長さ / 厚さ $\\ell/T$', 'theory': '2 次元の理論',
 'cell': '$\\Delta(1/s - 1)$、$\\Delta/T$ = {}',
 'xc': '格子の軸と壁の角度 $\\theta$ (°)', 'yc': '漏れの倍率 $c$', 'eight': '8 方向のリンク($d$ = 1/3)',
 'four': '4 方向のリンクだけ(階段の長さ)',
 'na': '点は、帯水層 $K$ = 1e-3 m/s・$s_y$ = 0.09・$b$ = 40 m、壁の厚さ 0.55 m、M2 分潮の例。どこも同じように漏れる壁では、'
       '遅れは周期の 1/8(M2 で 1.55 時間)を超えない。',
 'nb': 'セルごとに天端の上と下を分ける扱い(色の線)の損失は格子幅に比例するので、理論と等しくなるのは'
       ' $\\Delta/T$ が 0.15〜0.45 のとき。',
 'nc': '壁を横切るリンクを数えた倍率。漏れを壁の実際の長さに合わせるには、漏水係数を $c$ で割る。',
 'foot': '式から描いたグラフ(計算結果ではない)。'},
 'en': {
 'a': '(a) Tidal ratio and lag across the wall', 'b': '(b) Extra length of the flow over the crest',
 'c': '(c) Extra leakage of an oblique wall',
 'ya1': 'amplitude ratio', 'ya2': 'lag / period', 'xa': '$\\lambda\\,/\\sqrt{\\omega s_y K/(2b)}$',
 'eighth': 'limit 1/8', 'kw': '$K_w$ = {} m/s',
 'xb': 'share above the crest $s$', 'yb': 'extra length / thickness $\\ell/T$', 'theory': '2-D theory',
 'cell': '$\\Delta(1/s - 1)$, $\\Delta/T$ = {}',
 'xc': 'angle between wall and grid axis $\\theta$ (°)', 'yc': 'leakage factor $c$', 'eight': 'links in 8 directions ($d$ = 1/3)',
 'four': 'links in 4 directions only (staircase length)',
 'na': 'Dots: aquifer with $K$ = 1e-3 m/s, $s_y$ = 0.09 and $b$ = 40 m, wall 0.55 m thick, M2 constituent. For a wall that leaks '
       'uniformly the lag never exceeds 1/8 of the period (1.55 hours for M2).',
 'nb': 'Splitting the flow above and below the crest cell by cell (coloured lines) gives a loss proportional to the '
       'grid spacing; it equals the theory for $\\Delta/T$ of 0.15 to 0.45.',
 'nc': 'Factor obtained by counting the links that cross the wall. Divide the leakance by $c$ to match the leakage of '
       'the real wall length.',
 'foot': 'Graphs drawn from the formulas (not computed results).'}}


def build_wall(lang):
    t = TW[lang]
    fig, ax = canvas(900)
    for x, key in ((48, 'a'), (648, 'b'), (1248, 'c')):
        text(ax, x, 24, t[key], 12, weight='bold')
    X = np.logspace(-3, 2, 300); ratio, lag = tide_wall(X)
    a1 = plot_axes(fig, 140, 74, 410, 250); a2 = plot_axes(fig, 140, 350, 410, 120)
    a1.plot(X, ratio, color=BLUE, lw=2.0); a2.plot(X, lag, color=BLUE, lw=2.0)
    a2.axhline(1 / 8, color=MUTED, lw=1.0, ls=':')
    a2.text(80, 1 / 8 + .004, t['eighth'], fontsize=8.8, color=MUTED, ha='right', va='bottom')
    for kw, label in ((1e-8, '1e-8'), (1e-7, '1e-7'), (1e-6, '1e-6')):
        xw = kw / WALL_T / np.sqrt(TIDE * WALL_SY * WALL_K / (2 * WALL_B)); rw, lw_ = tide_wall(xw)
        for a, v in ((a1, rw), (a2, lw_)):
            a.plot([xw], [v], 'o', ms=6.5, color=BLUE, mec='white', mew=1.2, zorder=6)
        a1.annotate(t['kw'].format(label), (xw, rw), textcoords='offset points', xytext=(9, -4), fontsize=9, color=INK,
                    va='top')
    a1.set_xscale('log'); a1.set_yscale('log'); a2.set_xscale('log')
    a1.set(xlim=(1e-3, 1e2), ylim=(1.5e-4, 1.5)); a2.set(xlim=(1e-3, 1e2), ylim=(0, .15))
    a1.set_xticklabels([]); a1.set_ylabel(t['ya1'], fontsize=10); a2.set_ylabel(t['ya2'], fontsize=10)
    a2.set_xlabel(t['xa'], fontsize=10.5)
    s = np.linspace(.03, 1, 300)
    b = plot_axes(fig, 730, 74, 420, 396)
    cells = ((.1, BLUE), (.4, GREEN), (2.0, ORANGE))
    for dt, col in cells:
        b.plot(s, dt * (1 / s - 1), color=col, lw=1.8)
    b.plot(s, over_loss(s), color=INK, lw=2.6)
    b.set(xlim=(0, 1), ylim=(0, 4)); b.set_xlabel(t['xb'], fontsize=10); b.set_ylabel(t['yb'], fontsize=10)
    c = plot_axes(fig, 1330, 74, 420, 396)
    th = np.linspace(0, 45, 200)
    c.plot(th, stair(np.radians(th), 0.0), color=MUTED, lw=1.6, ls=(0, (5, 3)))
    c.plot(th, stair(np.radians(th), DIAG), color=BLUE, lw=2.0)
    c.set(xlim=(0, 45), ylim=(1, 1.45), xticks=(0, 10, 20, 30, 40)); c.set_xlabel(t['xc'], fontsize=10)
    c.set_ylabel(t['yc'], fontsize=10)
    for q in (a1, a2, b, c):
        q.grid(True, which='major', color=RULE, lw=.6); q.set_axisbelow(True)
    y0 = 560
    ya = y0
    yb = y0
    for col, lw_, label in [(INK, 2.6, t['theory'])] + [(q[1], 1.8, t['cell'].format(q[0])) for q in cells]:
        line(ax, [(648, yb + 11), (692, yb + 11)], col, lw_); text(ax, 704, yb, label, 9.6); yb += 30
    yc = y0
    for col, lw_, ls, label in ((BLUE, 2.0, '-', t['eight']), (MUTED, 1.6, (0, (5, 3)), t['four'])):
        line(ax, [(1248, yc + 11), (1292, yc + 11)], col, lw_, ls=ls); text(ax, 1304, yc, label, 9.6); yc += 30
    y = max(notes(ax, x, v + 8, [t[k]], 510, 9.4, MUTED) for x, v, k in ((48, ya - 8, 'na'), (648, yb, 'nb'), (1248, yc, 'nc')))
    y += 8
    line(ax, [(48, y), (1752, y)], RULE, .9)
    text(ax, 48, y + 12, t['foot'], 9.0, MUTED)
    fit_height(fig, ax, y + 48)
    return fig


def draw(lang):
    out = []
    with drawing_style():
        out.append(export(build_order(lang), 'gwflow_models_order', lang))
        out.append(export(build(lang), 'gwflow_models', lang))
        out.append(export(build_dtlimit(lang), 'gwflow_models_dtlimit', lang))
        out.append(export(build_conduit_law(lang), 'gwflow_models_conduit_law', lang))
        out.append(export(build_linepipe(lang), 'gwflow_models_linepipe', lang))
        out.append(export(build_wall(lang), 'gwflow_models_wall', lang))
    return out[-1]
