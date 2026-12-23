"""水質の物質収支(入力・貯留・移動・除去)、沈降の二つの方式、台帳の読み方。

模式図で、入力のパラメータや計算結果は使わない。経路と台帳の列は src/m_wq.f90(calc・record と
wq.csv の見出し)、m_gwflow_lateral・m_gwflow_pump、m_paddy、swflow_enc のスカラー輸送に合わせる。
条件付きの列(水田 mass_paddy_g・out_paddy_perc_g、析出と溶解 precip_g・dissol_g、海から入る水 in_sea_g)は
指定した計算だけに出る(m_wq の見出しの組み立て)。表面プールを成分に分けた計算(wq_pool_frac)の mass_pool1_g などは
mass_pool_g の内訳なので、図には載せない。
"""
from _terms import *

INPUT, FLOW, RETURN, LOSS = '#c45a26', BLUE, '#4d812f', '#6b6a66'
POOL_E, GW_E, PD_E = '#aa8123', '#8c7b63', '#3f8f7a'
X0, X1 = 48, 1752
YI, HI = 140, 206           # 入力の箱
YS0, YS1 = 400, 560         # 地表水の箱
YT, HT = 800, 236           # 貯留の箱
YB, HB = 1088, 170          # 蓄積入力・系外の箱
STORES = ['pool', 'gw', 'dam', 'rs', 'pd']
SX = {k: X0 + i * 346 for i, k in enumerate(STORES)}   # 幅 320、間 26
SW = 320
STYLE = {'pool': ('#fbf2da', POOL_E), 'gw': ('#f2eee7', GW_E), 'dam': ('#edf4fc', BLUE),
         'rs': ('#edf4fc', BLUE), 'pd': ('#e7f3ef', PD_E)}
LEDGER_IN = ['in_point_g', 'in_area_g', 'in_map_g', 'in_rain_g', 'in_edge_g / in_stage_g', 'in_sea_g', 'in_gwc_g']
LEDGER_ST = {'pool': 'mass_pool_g', 'gw': 'mass_gw_g', 'dam': 'mass_dam_g', 'rs': 'mass_rs_g',
             'pd': 'mass_paddy_g'}

T = {'ja': {
    'title': '水質の物質収支  |  入力・貯留・移動・除去',
    'sub': '単一物質の主な経路(fn_wq)。矢印は物質の移る向き、_g は result/wq.csv の質量列 [g]。'
           '「列なし」は台帳の列のない移動。',
    'a': '(a) 物質が入る場所と移る先',
    'inputs': ['点源', '面源', '分布面源', '降雨', '境界から入る水', '海から入る水', '管路の水'],
    'input_body': ['wq_pt_cell\nwq_pt_load [g/s]\n/ wq_pt_series',
                   'wq_ar_cell\nwq_ar_load [kg/ha/day]\n/ wq_ar_series',
                   'fn_wq_map\n× wq_map_factor\n(f_wq_map = 0)',
                   'wq_rain_conc [mg/L]\n/ wq_rain_series\n× 地表に届く液体の雨',
                   'wq_in_conc / _series\n(区間流入)\nwq_stage_conc / _series\n(水位規定セル)',
                   'wq_sea_conc [mg/L]\n× 海セルから陸へ入る水',
                   'wq_gwc_conc [mg/L]\n× 噴出・陸側吐口・\n管路から汲むポンプの水量\n(要 f_gwconduit = 1)'],
    'surface': '地表水',
    'concentration': '濃度 C [mg/L] = cq / v_h(湿潤セル)',
    'mass': 'mass_surface_g は地表全体の現在質量 [g]。C とは別の量。',
    'transport': '溶存態と粒子態の全量が水と一緒に移流する(wq_diff で水平の混合も)。蒸発では物質が残って濃くなり、'
                 '溶解度 wq_csat を超えた分は析出する。',
    'pool': '表面蓄積プール B', 'pool_body': '初期: wq_bd0 / fn_wq_bd0\n上限: wq_bd_max\n析出物も同じプール(分布 B)',
    'gw': '地下プール(層 1)',
    'gw_body': '側方流(f_gwlateral = 1)・湧出・井戸揚水が地下の濃度の 1/R を運ぶ(R = wq_rg)。'
               '層 2・管路などとの交換は水だけ',
    'dam': '貯留型ダム・湖沼', 'dam_body': '完全混合: 放流・スピルは濃度 M/V\n池内の沈降は未実装',
    'rs': 'ため池 rscap', 'rs_body': 'あふれ・湧出では戻らない。出るのは減衰とポンプの分。蒸発では質量が残り濃くなる',
    'pd': '水田貯留のタンク', 'pd_body': 'fn_paddy の表現 A。完全混合。水田の上の雨の物質は直接入る(in_rain_g)',
    'down': {'pool': '沈降 / settle_g\n(f_wq_settle = 1)\n析出 / precip_g\n(wq_csat)',
             'gw': '浸透 / to_gw_g\n(f_wq_infil = 1。\nKd では溶存分 f_d)',
             'dam': '捕捉 / to_dam_g', 'rs': '吸収 / to_rs_g',
             'pd': '逆流・畦畔越え\n(双方向。列なし)'},
    'up': {'pool': '洗い出し / wash_g\n溶解 / dissol_g', 'gw': '飽和湧出 / seep_g\n(濃度の 1/R)',
           'dam': '放流・スピル /\nrel_dam_g', 'rs': 'ため池から汲む\nポンプ(列なし)',
           'pd': '落水・越流\n(列なし)'},
    'pool_gw': '→ 浸透する水が溶かして地下へ(dissol_g・to_gw_g)',
    'buildup': '蓄積入力  |  in_bldup_g',
    'buildup_body': 'wq_bd_rate または fn_wq_map(f_wq_map = 1)× wq_map_factor。初期量は累積入力に含まない',
    'loss': '系外へ(破線)',
    'loss_body': ['地表から: 海セルへ out_sea_g、開いた辺から out_edge_g、水位規定セルへ out_stage_g、取水 out_intake_g、',
                  '枡流入 to_gwc_g(f_wq_gwc_in = 1)、水位固定湖沼 to_dam_g、沈降 settle_g(f_wq_settle = 0)',
                  '地下から: 層 1 の井戸揚水 out_intake_g      水田のタンクから: 減水深 out_paddy_perc_g、沈降 settle_g'],
    'decay': '6 つの貯留すべてで一次減衰  |  decay_g',
    'decay_body': '地表・地下・表面蓄積プール・ダム/湖沼・ため池・水田のタンク。wq_thalf か wq_k20 を指定(排他)。',
    'b': '(b) 沈降の二つの方式(同時に指定できない)',
    'single': 'wq_vs: 全量を対象とする単相の沈降',
    'single_body': '入力は [m/day]。速度 v_s = wq_vs / 86400 [m/s]。',
    'kd': 'wq_kd: 溶存態・粒子態の平衡分配(要 f_suspend)',
    'kd_units': 'Kd_SI [m³/kg] = 10⁻³ × wq_kd [L/kg]\nCss [kg/m³]: 浮遊砂の質量濃度',
    'fractions': '浸透は溶存分 f_d、沈降は粒子態 (1 − f_d) を運ぶ。\n粒子態は浮遊砂の沈降速度で沈む。',
    'dest': '両方式の沈降先は f_wq_settle で選ぶ(1: プール / 0: 消失)。',
    'c': '(c) 台帳の読み方',
    'ledger': ['mass_*_g は現在の貯留、それ以外は累積量。内部の移動を系外への損失として二重に数えない。',
               'settle_g は沈降の累積。f_wq_settle = 1 の地表の沈降はプールへの移動、0 の沈降と水田のタンクの沈降は'
               '系外への除去。',
               'to_dam_g は貯留型(移動)と水位固定型(除去)の捕捉の合計。浸透する水が溶かして地下へ運んだ分は dissol_g と '
               'to_gw_g の両方に入る。',
               '系外との出入り: out_sea_g・out_edge_g・out_stage_g・out_intake_g・out_paddy_perc_g(流出)、'
               'in_edge_g・in_stage_g・in_sea_g(流入)。収支残差の列はなく、各列を足し引きして閉合を検算する。'],
    'footer': '模式図。水田・析出と溶解・海から入る水の列は、指定した計算だけに出る。初期量・入力条件・有効な経路を'
              'そろえて収支を検算する。v_h は断面形状を考慮した矩形換算水深。',
}, 'en': {
    'title': 'Water-quality mass budget  |  inputs, storage, transfers and removal',
    'sub': 'Main pathways of one substance (fn_wq). Arrows show where mass moves; _g are mass columns [g] in '
           'result/wq.csv; "no column" marks a transfer without one.',
    'a': '(a) Where mass enters and where it moves',
    'inputs': ['Point source', 'Areal source', 'Distributed source', 'Rain', 'Boundary inflow', 'Inflow from the sea',
               'Conduit water'],
    'input_body': ['wq_pt_cell\nwq_pt_load [g/s]\n/ wq_pt_series',
                   'wq_ar_cell\nwq_ar_load [kg/ha/day]\n/ wq_ar_series',
                   'fn_wq_map\n× wq_map_factor\n(f_wq_map = 0)',
                   'wq_rain_conc [mg/L]\n/ wq_rain_series\n× liquid rain reaching the ground',
                   'wq_in_conc / _series\n(inflow segments)\nwq_stage_conc / _series\n(water-level cells)',
                   'wq_sea_conc [mg/L]\n× water entering land from sea cells',
                   'wq_gwc_conc [mg/L]\n× water from surcharge, land outfalls and conduit pumps '
                   '(needs f_gwconduit = 1)'],
    'surface': 'Surface water',
    'concentration': 'Concentration C [mg/L] = cq / v_h (wet cells)',
    'mass': 'mass_surface_g is the current surface total [g], a different quantity from C.',
    'transport': 'Dissolved and particulate mass advect with the water (wq_diff adds horizontal mixing). Evaporation '
                 'leaves the mass behind and concentrates it; above the solubility wq_csat the excess precipitates.',
    'pool': 'Surface buildup pool B',
    'pool_body': 'Initial: wq_bd0 / fn_wq_bd0\nCap: wq_bd_max\nPrecipitate shares this pool (map B)',
    'gw': 'Subsurface pool (layer 1)',
    'gw_body': 'Lateral flow (f_gwlateral = 1), seepage and wells carry 1/R of the subsurface concentration '
               '(R = wq_rg). Exchange with layer 2, conduits and others moves water only',
    'dam': 'Storage-type dam / lake', 'dam_body': 'Fully mixed: release and spill at M/V\nNo settling in the reservoir',
    'rs': 'Retention pond rscap',
    'rs_body': 'No return by overflow or seepage. Only decay and pumps take mass out. Evaporation concentrates it',
    'pd': 'Paddy storage tank',
    'pd_body': 'Representation A of fn_paddy, fully mixed. Matter in rain on the paddy enters directly (in_rain_g)',
    'down': {'pool': 'Settle / settle_g\n(f_wq_settle = 1)\nPrecipitate / precip_g\n(wq_csat)',
             'gw': 'Infiltrate / to_gw_g\n(f_wq_infil = 1;\nKd: dissolved f_d)',
             'dam': 'Capture / to_dam_g', 'rs': 'Absorb / to_rs_g',
             'pd': 'Backflow, levee\ncrossing (two-way;\nno column)'},
    'up': {'pool': 'Washoff / wash_g\nDissolve / dissol_g', 'gw': 'Seep / seep_g\n(1/R of the conc.)',
           'dam': 'Release, spill /\nrel_dam_g', 'rs': 'Pumps from the\npond (no column)',
           'pd': 'Drain, overflow\n(no column)'},
    'pool_gw': '→ infiltrating water dissolves it into the subsurface (dissol_g, to_gw_g)',
    'buildup': 'Buildup input  |  in_bldup_g',
    'buildup_body': 'wq_bd_rate or fn_wq_map (f_wq_map = 1) × wq_map_factor. The initial mass is not included',
    'loss': 'Out of the system (dashed)',
    'loss_body': ['From the surface: to sea cells out_sea_g, through open edges out_edge_g, to water-level cells '
                  'out_stage_g, intakes out_intake_g,',
                  'inlets to_gwc_g (f_wq_gwc_in = 1), fixed-level lakes to_dam_g, settling settle_g (f_wq_settle = 0)',
                  'From the subsurface: layer-1 wells out_intake_g      From the paddy tank: percolation '
                  'out_paddy_perc_g, settling settle_g'],
    'decay': 'First-order decay in all six stores  |  decay_g',
    'decay_body': 'Surface, subsurface, buildup pool, dams/lakes, ponds and paddy tanks. Give either wq_thalf or wq_k20.',
    'b': '(b) Two settling treatments (not both at once)',
    'single': 'wq_vs: single-phase settling of the total mass',
    'single_body': 'Input in [m/day]; velocity v_s = wq_vs / 86400 [m/s].',
    'kd': 'wq_kd: dissolved/particulate equilibrium (needs f_suspend)',
    'kd_units': 'Kd_SI [m³/kg] = 10⁻³ × wq_kd [L/kg]\nCss [kg/m³]: mass concentration of suspended sediment',
    'fractions': 'Infiltration carries the dissolved f_d; settling removes the particulate (1 − f_d).\n'
                 'Particles settle at the settling velocity of the suspended sediment.',
    'dest': 'Both use f_wq_settle for the destination (1: pool / 0: loss).',
    'c': '(c) Reading the ledger',
    'ledger': ['mass_*_g columns are current stores; the others are cumulative. Do not count internal transfers again '
               'as losses.',
               'settle_g is cumulative settling. Surface settling with f_wq_settle = 1 moves to the pool; settling with 0 '
               'and settling in paddy tanks leave the system.',
               'to_dam_g sums captures by storage-type lakes (transfer) and fixed-level lakes (removal). What infiltrating '
               'water dissolves into the subsurface counts in both dissol_g and to_gw_g.',
               'Exchange with the outside: out_sea_g, out_edge_g, out_stage_g, out_intake_g, out_paddy_perc_g (out); '
               'in_edge_g, in_stage_g, in_sea_g (in). There is no residual column; add up the columns to check closure.'],
    'footer': 'Schematic. The paddy, precipitation/dissolution and sea-inflow columns appear only in runs that set them. '
              'Check budgets with consistent initial mass, inputs and active pathways. v_h is the section-equivalent '
              'rectangular depth.',
}}


def box(ax, x, y, w, h, face, edge, ls='-'):
    rect(ax, x, y, w, h, fill=face, edge=edge, lw=1.2, zorder=2, linestyle=ls)


def build(lang):
    t = T[lang]
    fig, ax = canvas(1960)
    text(ax, X0, 24, t['title'], 12.5, weight='bold')
    text(ax, X0, 64, t['sub'], 8.8, MUTED)
    text(ax, X0, 104, t['a'], 10.4, weight='bold')
    # 入力(7)
    for i in range(7):
        x = X0 + i * 246
        box(ax, x, YI, 228, HI, '#fdf0e8', INPUT)
        text(ax, x + 12, YI + 12, t['inputs'][i], 9.0, INPUT, weight='bold')
        mparagraph(ax, x + 12, YI + 48, t['input_body'][i], 204, 7.8)
        text(ax, x + 12, YI + HI - 30, LEDGER_IN[i], 7.8, INPUT)
        arrow(ax, [(x + 114, YI + HI), (x + 114, YS0)], INPUT, size=10)
    # 地表水
    box(ax, X0, YS0, X1 - X0, YS1 - YS0, '#edf4fc', BLUE)
    text(ax, 72, YS0 + 18, t['surface'], 11, BLUE, weight='bold')
    text(ax, 72, YS0 + 66, t['concentration'], 9.4)
    text(ax, 72, YS0 + 112, t['mass'], 8.1, MUTED)
    mparagraph(ax, 800, YS0 + 20, 'mass_surface_g [g]', 400, 9.0, BLUE)
    mparagraph(ax, 800, YS0 + 62, t['transport'], 930, 8.6, BLUE)
    # 貯留(5)と地表との行き来
    for k in STORES:
        x = SX[k]
        face, edge = STYLE[k]
        box(ax, x, YT, SW, HT, face, edge)
        text(ax, x + 14, YT + 14, t[k], 9.5, edge, weight='bold')
        text(ax, x + 14, YT + 50, LEDGER_ST[k], 8.7, edge)
        y = mparagraph(ax, x + 14, YT + 88, t[k + '_body'], SW - 28, 8.1)
        if k == 'pool':
            ypg = y + 4
            mparagraph(ax, x + 14, ypg, t['pool_gw'], SW - 28, 8.1, FLOW)
        arrow(ax, [(x + 24, YS1), (x + 24, YT)], FLOW, size=10)
        arrow(ax, [(x + SW - 24, YT), (x + SW - 24, YS1)], RETURN, size=10)
        mparagraph(ax, x + 38, YS1 + 18, t['down'][k], 240, 8.0, FLOW)
        mparagraph(ax, x + 38, YS1 + 134, t['up'][k], 240, 8.0, RETURN)
    arrow(ax, [(SX['pool'] + SW, ypg + 12), (SX['gw'], ypg + 12)], FLOW, size=9)   # 浸透する水が溶かす
    # 蓄積入力と系外
    box(ax, X0, YB, SW, HB, '#fdf0e8', INPUT)
    arrow(ax, [(X0 + 160, YB), (X0 + 160, YT + HT)], INPUT, size=10)
    text(ax, X0 + 14, YB + 14, t['buildup'], 9.2, INPUT, weight='bold')
    mparagraph(ax, X0 + 14, YB + 54, t['buildup_body'], SW - 28, 8.0)
    lx = SX['gw']
    box(ax, lx, YB, X1 - lx, HB, '#f4f3f0', LOSS, ls='--')
    text(ax, lx + 18, YB + 14, t['loss'], 9.4, LOSS, weight='bold')
    y = YB + 54
    for s in t['loss_body']:
        y = mparagraph(ax, lx + 18, y, s, X1 - lx - 36, 8.1) + 4
    arrow(ax, [(X1, (YS0 + YS1) / 2), (X1 + 24, (YS0 + YS1) / 2), (X1 + 24, YB + 80), (X1, YB + 80)], LOSS,
          ls='--', size=10)
    for k in ('gw', 'pd'):
        arrow(ax, [(SX[k] + SW / 2, YT + HT), (SX[k] + SW / 2, YB)], LOSS, ls='--', size=10)
    # 減衰
    y = YB + HB + 30
    line(ax, [(X0, y), (X1, y)], RULE, .8)
    text(ax, X0, y + 20, t['decay'], 9.7, weight='bold')
    text(ax, X0, y + 58, t['decay_body'], 8.6, MUTED)
    y += 100
    line(ax, [(X0, y), (X1, y)], RULE, .8)
    # (b) 沈降の二つの方式
    yb = y + 24
    text(ax, X0, yb, t['b'], 10.0, weight='bold')
    yy = mparagraph(ax, X0, yb + 48, t['single'], 820, 8.9, FLOW)
    yy = mparagraph(ax, X0, yy + 8, t['single_body'], 820, 8.3)
    yy = mparagraph(ax, X0, yy + 26, t['kd'], 820, 8.9, FLOW)
    yy = mparagraph(ax, X0, yy + 8, t['kd_units'], 820, 8.3)
    yy = mparagraph(ax, X0, yy + 16, r'$f_d = 1/(1 + K_{d,\mathrm{SI}}\,C_{ss})$', 820, 11, FLOW)
    yy = mparagraph(ax, X0, yy + 16, t['fractions'], 820, 8.4)
    yy = mparagraph(ax, X0, yy + 22, t['dest'], 820, 8.0, MUTED)
    # (c) 台帳の読み方
    xc = 940
    text(ax, xc, yb, t['c'], 10.0, weight='bold')
    yc = yb + 48
    for s in t['ledger']:
        yc = mparagraph(ax, xc, yc, s, X1 - xc, 8.3) + 22
    y = max(yy, yc) + 24
    line(ax, [(X0, y), (X1, y)], RULE, .8)
    y = mparagraph(ax, X0, y + 18, t['footer'], X1 - X0, 8.0, MUTED)
    h = y + 24
    fw = fig.get_size_inches()[0] * fig.dpi
    fig.set_size_inches(fw / fig.dpi, h / fig.dpi)
    ax.set_ylim(h, 0)
    return fig


def draw(lang):
    if lang not in T:
        raise ValueError('lang must be ja or en')
    with drawing_style():
        return export(build(lang), 'wq_budget', lang)
