"""runoff_*: figures for docs/users_guide/runoff_guide.md (ja/en), the primer on rainfall and runoff.

Eleven figures: (1) the paths of rain water to the river and the time each one takes over 100 m, (2) how to read a hydrograph,
(3) why old water comes out first, (4) two views of where the delay on a hillside comes from, (5) which path dominates where,
(6) eight kinds of land, (7) the rational method, (8) the kinds of runoff models, (9) three models with different insides and
nearly the same outflow, (10) a fit that got worse with another storm, (11) the parts of ENCflow and the paths they stand for.
Colours stand for where the water is, in every figure of the page: BLUE = on the ground and in rivers, ORANGE = in the soil
and in the fast paths at its base, VIOLET = deep in the rock.  LAG and SAME hold results of examples/source_area.

Regenerate only this page with make_guide_figs.py runoff_guide.
`python3 fig_runoff_guide.py` prints the estimates quoted in the page.
"""
import math
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse
from _primer import (W, GRID, WHITE, PANEL, SOIL, SOIL_EDGE, ROCK, BLUE, ORANGE, VIOLET, INK, MUTED, RULE, canvas, plot_axes, text,
                     line, arrow, kblock, title, quiet, key, poly, rect, badge, draw_all)
from fig_river_banks import Clipped
from fig_debris_flow import house
from fig_landscape import falling, tree, shade, SKY, GRASS

SOILWET, ROCKWET, RIVER, PAVE = '#f3cdb8', '#c9c3e6', '#8fb8ea', '#6f7680'
# runoff coefficients of examples/runoff_contrast (forest): peak / mean rain during the time of concentration (5.3 h at 10 mm/h, 3.3 h at 30 mm/h).
# 30 mm/h for 2 h: 16.4 / (60 / 3.3); 10 mm/h for 12 h: 9.99 / 10
COEF = (0.90, 1.00)
# lag (h) of the hillside behind the rain in the second storm of examples/source_area: [lateral model, soil column of 0.5 m][10, 30 mm/h]
LAG = ((3.3, 2.0), (4.4, 1.8))
# NSE over 96 h of storage-function tanks S = K q^P fitted to the outflow of the process run of examples/source_area at 10 mm/h, and the
# same values at 30 mm/h: fitted K; K and a delay; K and P; K, P and a delay (developer/278.md, 278.8)
TANKS = ((0.9404, 0.9690), (0.9657, 0.9635), (0.9544, 0.9676), (0.9848, 0.9861))
# outflow (mm/h) after the start of the first storm in examples/source_area: rain (mm/h) -> [A lateral flow, B overland flow, C soil column]
#SAME-BEGIN
SAME_T = (0, 1, 1.33, 1.67, 2, 2.33, 2.67, 3, 3.33, 3.67, 4, 4.33, 4.67, 5, 5.5, 6, 7, 8, 10, 12, 12.33, 12.67, 13, 13.33, 13.67, 14, 14.5, 15, 16, 17, 18, 20, 22, 24)
SAME = {
    10: ((0, 0, 0, 0, 0, 0.01, 0.03, 0.04, 0.39, 0.83, 1.9, 4.28, 7.3, 8.4, 9.2, 9.56, 9.84, 9.94, 9.99,
          9.99, 9.82, 9.27, 8.42, 7.44, 6.5, 5.68, 4.67, 3.89, 2.8, 2.11, 1.65, 1.09, 0.77, 0.57),
         (0, 0, 0.01, 0.02, 0.06, 0.17, 0.33, 0.6, 1.11, 2.16, 3.71, 4.87, 5.88, 6.8, 8.03, 8.95, 9.77, 9.95, 10,
          10, 9.85, 9.46, 8.88, 8.21, 7.53, 6.85, 5.9, 5.03, 3.65, 2.68, 2.01, 1.21, 0.78, 0.54),
         (0, 0, 0, 0.01, 0.01, 0.02, 0.05, 0.12, 0.22, 1.38, 2.4, 6.63, 9.62, 9.9, 9.94, 9.94, 9.95, 9.95, 9.95,
          9.95, 9.83, 9.57, 8.84, 7.73, 6.5, 5.38, 4.14, 3.33, 2.35, 1.79, 1.44, 1.02, 0.78, 0.63),
    ),
    30: ((0, 0, 0.03, 0.12, 1.82, 6.49, 19.61, 25.38, 27.61, 28.63, 29.18, 29.5, 29.7, 29.81, 29.9, 29.95, 29.98, 29.99, 29.99,
          29.99, 28.67, 24.62, 20.01, 16.13, 13.18, 10.93, 8.39, 6.59, 4.3, 3.02, 2.23, 1.37, 0.93, 0.67),
         (0, 0.07, 0.34, 1.05, 2.87, 8, 13.35, 17.99, 22.25, 25.66, 27.89, 29.03, 29.56, 29.8, 29.94, 29.98, 30, 30, 30,
          30, 29.02, 26.42, 23.2, 20.02, 17.05, 14.44, 11.24, 8.79, 5.6, 3.75, 2.64, 1.47, 0.91, 0.61),
         (0, 0.02, 0.22, 5.05, 14.12, 29.57, 29.78, 29.79, 29.8, 29.8, 29.81, 29.81, 29.81, 29.81, 29.81, 29.81, 29.81, 29.81, 29.81,
          29.81, 28.49, 21.78, 14.58, 10.01, 7.4, 5.81, 4.33, 3.43, 2.4, 1.82, 1.46, 1.03, 0.78, 0.63),
    ),
}
#SAME-END

T = {
    'ja': {
        # 1 paths
        'p_title': '雨は、いくつもの道を通って、川に出る', 'p_sub': '(a) は模式図(縦は誇張)。(b) は、本文の試算と計測の幅。',
        'p_a': '(a) 山と町の断面', 'p_b': '(b) 100 m 進むのにかかる時間',
        'p_l': ['川に直接降る', 'しみ込みきれない雨が、\n地表を流れる', '飽和した土の上を流れる', '土の中を真下へ下り、\n水みちを通る', '基岩の中を流れる'],
        'p_et': '葉や地面から\n蒸発する', 'p_rock': '基岩', 'p_wet': '飽和した土',
        'p_rows': ['谷川の水', '地表の薄い流れ', '土と基岩の、水みち', '土の粒のすき間'],
        'p_vals': ['30 秒〜2 分', '15〜45 分', '3 時間〜1 日', '3 週間〜7 か月'], 'p_x': ['1 分', '10 分', '1 時間', '1 日', '1 週間', '1 か月', '1 年'],
        # 2 hydrograph
        'h_title': '川の水の増え方の、読み方', 'h_sub': '(a) は模式図。上の棒が雨、下の線が川の流量。',
        'h_a': '(a) ハイドログラフ', 'h_b': '(b) 雨の量と、川の流量の換算', 'h_x': '時間', 'h_rain': '雨', 'h_peak': 'ピーク流量', 'h_lag': '遅れ時間',
        'h_rise': '立ち上がり', 'h_fall': '逓減', 'h_base': '基底流', 'h_quick': '直接流出', 'h_q': '川の流量',
        'h_rows': [('1 km² に 1 mm/h', '0.28 m³/s'), ('例の流域(35 km²)に 10 mm/h', '97 m³/s'), ('例の流域に 30 mm/h', '290 m³/s')],
        'h_note': '降った雨が、残らずすぐに出たときの流量。\n実際のピークは、これより小さい。',
        # 3 old water
        'o_title': '先に出てくるのは、前からあった水', 'o_sub': '(a)・(b) は模式図。(c) は、間隙率 0.5 の土で、水の割合を 3 割とした試算。',
        'o_a': '(a) 水の詰まったホース', 'o_b': '(b) 湿った土の斜面', 'o_c': '(c) 雨の前からあった水と、雨の水',
        'o_h': ['蛇口を開ける前', '開けた直後'], 'o_old': '前からあった水', 'o_new': '新しい水', 'o_out': '出てくるのは、\n前からあった水', 'o_push': '押す力は、すぐ伝わる',
        'o_rain': '雨', 'o_path': '水みち', 'o_c1': '厚さ 1 m の土に\n前からあった水', 'o_c2': '強い雨\n(30 mm/h を 2 時間)', 'o_mm': '水の量 (mm)',
        # 4 two views
        't_title': '遅れを決めるのは、側方流か、鉛直浸透か', 't_sub': '(a)・(b) は模式図(縦は誇張)。(c) は、例の流域の計算と、土壌柱の計算(試算)。',
        't_a': '(a) 側方流が決める', 't_b': '(b) 鉛直浸透が決める(VZ モデル)', 't_here': '遅れは、ここで生まれる',
        't_aw': '土の層の中を、斜面に沿って下る', 't_bw': '土の層の中を、真下へ下る', 't_fast': '水みち。すぐに抜ける', 't_sat': 'たまった水',
        't_c': '(c) 雨を 3 倍に強くしたときの、斜面の遅れ', 't_rows': ['側方流が決める計算', '鉛直浸透が決める計算'], 't_rain': ['雨 10 mm/h', '雨 30 mm/h'],
        't_x': '遅れ(時間)', 't_times': '%.1f 倍', 't_note': '鉛直浸透の遅れは、\n強い雨ほど、大きく縮む。\nいろいろな強さの雨の記録が、\n見分ける手がかり。',
        # 5 where
        'w_title': '気候と土地の使い方、地形と土が、主な道を決める', 'w_sub': 'Dunne と Leopold(1978)の整理をもとに、このページの 8 つの土地を置いた(置き場所は目安)。',
        'w_x': ('乾いた所、人が使う所', '湿った所、森林'), 'w_y': ('緩い裾、薄い土、広い谷底', '急な斜面、深く通しやすい土、狭い谷底'),
        'w_r': ['しみ込みきれない雨が、\n地表を流れる', '土の中を通る', '飽和した土の上を流れる'],
        'w_n': ['大きな雨で、いちばん多く\n出てくるのは、この流れ', '出る水の量は、土の中が多い。\nピークは、谷底の飽和域が作る', '飽和域に降る雨と、\n土から戻る水。飽和域は広がる'],
        'w_p': {'arid': '乾燥地', 'city': '都市', 'forest': '日本の森林の山地', 'volcano': '新しい火山', 'tropic': '湿った熱帯', 'cold': '雪と凍った地面', 'paddy': '水田', 'karst': '石灰岩'},
        'w_rock': '基岩が主になる土地', 'w_other': '雪解けが主になる土地',
        # 5 eight lands
        'l_title': '土地が変わると、雨の道が変わる', 'l_sub': '断面は模式図。右下の小さな線は、川の水の増え方(形だけ。縦横の長さは、土地どうしで比べられない)。',
        'l_n': ['日本の森林の山地', '新しい火山', '湿った熱帯', '乾燥地', '雪と凍った地面', '石灰岩の台地', '都市', '水田'],
        'l_t': ['雨は全部しみ込み、土の中を真下へ下りる。土の底の水みちが、川へ運ぶ', '厚い基岩が、水をためる。出水は小さく、日照りでも水が出る',
                '土の種類で分かれる。浅い所に通しにくい層があると、地表の近くを流れる', '短く強い雨が、しみ込めずに流れる。涸れた川を下る間に、しみ込んで減る',
                '冬の雪が、春に、何週間もかけて出る。地面が凍っていると、しみ込めない', '割れ目と穴から、地下の川へ落ちる。地表に川がなく、離れた泉から出る',
                '屋根と道路はしみ込まない。下水道が、すぐに川へ運ぶ', '畦の中にためてから、少しずつ出す。大雨で満ちると、あふれる'],
        'l_days': ['半日〜2 日', '何日も', '数時間', '数時間', '何週間も', '岩の穴しだい', '数十分〜数時間', '1〜2 日'],
        # 6 rational method
        'r_title': '合理式が見ている、流域の姿', 'r_sub': '(a)・(b) は模式図。(c) の上の 5 つは実務の値、下の 2 つは例の流域の計算(ピーク ÷ 到達時間の間の平均の雨)。',
        'r_a': '(a) 出口に着くまでの時間', 'r_b': '(b) 雨の続く時間と、出口の流量', 'r_c': '(c) 「山地」の流出係数',
        'r_z': ['1 時間以内', '1〜2 時間', '2〜3 時間'], 'r_out': '出口', 'r_x': '時間 (h)', 'r_y': '出口の流量',
        'r_long': '雨が 6 時間続く', 'r_short': '雨が 1 時間で止む', 'r_all': 'いちばん遠くの水が、着いた', 'r_max': '流出係数 × 雨の強さ × 面積',
        'r_rows': ['開発の規制: 山地', '下水道: 緩い山地', '下水道: 急な山地', '河川: 起伏のある土地と樹林地', '河川: 急な山地', '例の流域: 30 mm/h を 2 時間', '例の流域: 10 mm/h を 12 時間'],
        # 7 models
        'm_title': '流出モデルの地図', 'm_sub': '横は、式の決め方。縦は、流域の分け方。名前は、代表の例。',
        'm_c': ['記録の関係で決める', 'タンクに見立てる', '流れの法則の形で解く'], 'm_cs': ['応答モデル、経験的なモデル', '概念モデル', '物理モデル'],
        'm_r': ['流域を 1 つに\nまとめる', '似た所を\nまとめる', '格子のセルに\n分ける'], 'm_rs': ['集中型', '半分布型', '分布型'],
        'm_e': {(0, 0): '合理式、単位図、\n機械学習', (1, 0): '貯留関数法、\nタンクモデル', (1, 1): 'TOPMODEL', (2, 0): '1 本の斜面で、\n流域を代表させる', (2, 1): 'VZ モデル\n(土層厚ごとにまとめる)', (1, 2): '土研分布モデル', (2, 2): 'RRI、GSSHA、MIKE SHE、\nSHETRAN、ParFlow、ENCflow'},
        'm_few': '例が少ない',
        # 8 three models
        's_title': '中身の違う 3 つのモデルが、ほとんど同じ流量を出す', 's_sub': '断面は模式図(縦は誇張)。下は、例の流域に、雨を 12 時間降らせた計算(試算)。',
        's_n': ['A 側方流の見方', 'B 地表だけ', 'C 鉛直浸透の見方(VZ モデル)'],
        's_w': ['遅れは、土の中の側方流で生まれる', '遅れは、地表を流れる間に生まれる', '遅れは、土の中の鉛直浸透で生まれる'],
        's_v': ['合わせた値: 側方の透水係数 36,000 mm/h\n(森の土の浸透能の、100 倍前後)', '合わせた値: 斜面の粗度 2\n(モデル A の斜面の、約 7 倍)', '合わせた値: なし\n(土の値は、岡山の森の土の試験の値)'],
        's_r': ['(a) 雨 10 mm/h を 12 時間', '(b) 雨 30 mm/h を 12 時間(C だけが離れる)'], 's_x': '雨の始まりからの時間 (h)', 's_y': '川の流出 (mm/h)', 's_rain': '雨',
        # 9 fitting and checking
        'c_title': '合わせた雨と、別の雨で、確かめる', 'c_sub': '(a) は、貯留関数法のタンク S = K q^P を、例の流域の計算の流量に合わせた結果。NSE は、流量の合い方を表す値(1 が、完全な一致)。',
        'c_a': '(a) 値を増やしても、別の雨で良くなるとは限らない', 'c_b': '(b) 記録を、2 つに分ける',
        'c_p': ['K だけ', 'K と、遅れの時間', 'K と P', '3 つとも'], 'c_x': ['合わせた雨\n10 mm/h', '別の雨\n30 mm/h'], 'c_y': 'NSE', 'c_n': '合わせた値',
        'c_fit': '合わせるための出水', 'c_chk': '確かめるための出水', 'c_big': 'もっと大きな雨', 'c_sea': '別の季節',
        # 10 ENCflow
        'e_title': 'ENCflow は、道ごとの部品を、組み合わせる', 'e_sub': '地表と川は、いつも解く。ほかの部品は、設定に書いたときだけ加わる。',
        'e_in': '外から与えるもの', 'e_alt': '流域の一部を、別のモデルに置き換える', 'e_core': '同じ格子の上で解くもの',
        'e_i': [('雨', 'fn_precip'), ('雪が積もり、解ける', 'fn_snow'), ('葉や枝にたまる', 'fn_intercept'), ('蒸発散', 'fn_evap')],
        'e_b': [('地表と川', '浅水方程式', '地表の薄い流れも、川も、浸水も、同じ式で解く'), ('土の中', 'fn_gwflow', 'しみ込む(f_gwvertical)、斜面の下へ流れる(f_gwlateral)'), ('基岩の中', 'f_gwlayer2 = 1', '土から水を受けて、ゆっくり流れる')],
        'e_s': ('下水道', 'f_gwconduit'), 'e_d': ['しみ込む', 'あふれる、湧き出す'],
        'e_a': [('似た所をまとめ、土壌柱で解く', 'fn_vz', '急な森林の斜面'), ('1 つのタンクにする', 'fn_sfm', '貯留関数法'), ('区画にためて、少しずつ出す', 'fn_paddy', '水田、田んぼダム')], 'e_r': '河道セルへ', 'e_w': ['遅れは、斜面を下る間に生まれる', '遅れは、真下へ下る間に生まれる'],
    },
    'en': {
        'p_title': 'Rain reaches the river by several paths', 'p_sub': '(a) is a sketch (heights exaggerated). (b) shows the estimates and the measured range quoted in the text.',
        'p_a': '(a) Section through a hillside and a town', 'p_b': '(b) Time needed to travel 100 m',
        'p_l': ['falls straight\ninto the river', 'rain that cannot soak in\nflows over the ground', 'flows over\nsaturated soil', 'sinks through the soil,\nthen preferential pathways', 'moves through the bedrock'],
        'p_et': 'evaporates from\nleaves and ground', 'p_rock': 'bedrock', 'p_wet': 'saturated soil',
        'p_rows': ['stream water', 'thin flow over the ground', 'preferential pathways', 'gaps between soil grains'],
        'p_vals': ['30 s – 2 min', '15–45 min', '3 hours – 1 day', '3 weeks – 7 months'], 'p_x': ['1 min', '10 min', '1 h', '1 day', '1 week', '1 month', '1 year'],
        'h_title': 'How to read the rise and fall of a river', 'h_sub': '(a) is a sketch: bars at the top are rain, the curve below is river flow.',
        'h_a': '(a) Hydrograph', 'h_b': '(b) From rain to river flow', 'h_x': 'time', 'h_rain': 'rain', 'h_peak': 'peak flow', 'h_lag': 'lag',
        'h_rise': 'rise', 'h_fall': 'recession', 'h_base': 'baseflow', 'h_quick': 'direct runoff', 'h_q': 'river flow',
        'h_rows': [('1 mm/h on 1 km²', '0.28 m³/s'), ('10 mm/h on the example catchment (35 km²)', '97 m³/s'), ('30 mm/h on the example catchment', '290 m³/s')],
        'h_note': 'Flow if all the rain ran off at once.\nReal peaks are smaller.',
        'o_title': 'Old water comes out first', 'o_sub': '(a) and (b) are sketches. (c) is an estimate for soil whose volume is 30 % water.',
        'o_a': '(a) A hose full of water', 'o_b': '(b) A hillside of moist soil', 'o_c': '(c) Water already there, and rain',
        'o_h': ['Before the tap is opened', 'Just after'], 'o_old': 'old water', 'o_new': 'new water', 'o_out': 'What comes out\nis old water', 'o_push': 'the push travels at once',
        'o_rain': 'rain', 'o_path': 'preferential\npathway', 'o_c1': 'water already in\n1 m of soil', 'o_c2': 'a heavy storm\n(30 mm/h for 2 h)', 'o_mm': 'water (mm)',
        't_title': 'What sets the delay: lateral flow or vertical infiltration?', 't_sub': '(a) and (b) are sketches (heights exaggerated). (c) is computed for the example catchment and for a soil column.',
        't_a': '(a) Lateral flow decides', 't_b': '(b) Vertical infiltration decides (VZ model)', 't_here': 'the delay arises here',
        't_aw': 'water moves down the slope inside the soil', 't_bw': 'water sinks straight down', 't_fast': 'preferential pathways: no delay', 't_sat': 'ponded water',
        't_c': '(c) Delay on the hillside when the rain is three times heavier', 't_rows': ['lateral flow decides', 'vertical infiltration decides'], 't_rain': ['rain 10 mm/h', 'rain 30 mm/h'],
        't_x': 'delay (hours)', 't_times': '%.1f times', 't_note': 'With vertical infiltration, the\ndelay shortens more in heavier\nrain. Records of storms of many\nsizes help to tell which.',
        'w_title': 'Climate, land use, terrain and soil decide the main path', 'w_sub': 'After the scheme of Dunne and Leopold (1978), with the eight lands of this page added (positions are only a guide).',
        'w_x': ('dry land, land used by people', 'wet land, forest'), 'w_y': ('gentle foot slopes, thin soil,\nwide valley floor', 'steep slopes, deep open soil,\nnarrow valley floor'),
        'w_r': ['Rain that cannot soak in\nflows over the ground', 'Water moves through the soil', 'Flow over saturated soil'],
        'w_n': ['In a big storm, most of\nthe water comes this way', 'Most of the volume moves through the soil;\nthe peak comes from the saturated valley floor', 'Rain on saturated soil and water returning\nfrom the soil. The saturated area spreads'],
        'w_p': {'arid': 'dry land', 'city': 'city', 'forest': 'forested mountains\nof Japan', 'volcano': 'young volcano', 'tropic': 'wet tropics', 'cold': 'snow and frozen ground', 'paddy': 'rice paddies', 'karst': 'limestone'},
        'w_rock': 'mainly through the bedrock', 'w_other': 'mainly snowmelt',
        'l_title': 'Different land, different paths', 'l_sub': 'Sections are sketches. The small curve shows how the river rises (shape only; sizes cannot be compared between panels).',
        'l_n': ['Forested mountains, Japan', 'Young volcano', 'Wet tropics', 'Dry land', 'Snow and frozen ground', 'Limestone plateau', 'City', 'Rice paddies'],
        'l_t': ['All rain soaks in and sinks straight down. Preferential pathways at the base of the soil carry it to the river', 'Thick bedrock stores the water. Floods are small, and the river runs through droughts',
                'Depends on the soil. A tight layer near the surface keeps the flow shallow', 'Short, heavy rain cannot soak in. The flow shrinks as it sinks into the dry river bed',
                'Winter snow leaves over many weeks in spring. Frozen ground keeps it from soaking in', 'Water drops through cracks and holes to rivers underground and returns at distant springs',
                'Roofs and roads let nothing in. Sewers carry the water straight to the river', 'Water is held behind the bunds and let out slowly. Heavy rain fills them and spills over'],
        'l_days': ['half a day – 2 days', 'many days', 'hours', 'hours', 'many weeks', 'depends on the caves', 'minutes – hours', '1–2 days'],
        'r_title': 'The catchment as the rational method sees it', 'r_sub': '(a) and (b) are sketches. In (c), the top five are design values; the last two are computed for the example catchment (peak ÷ mean rain).',
        'r_a': '(a) Time to reach the outlet', 'r_b': '(b) Rain duration and flow at the outlet', 'r_c': '(c) Runoff coefficients for “mountains”',
        'r_z': ['within 1 hour', '1–2 hours', '2–3 hours'], 'r_out': 'outlet', 'r_x': 'time (h)', 'r_y': 'flow at the outlet',
        'r_long': '6 hours of rain', 'r_short': '1 hour of rain', 'r_all': 'the farthest water has arrived', 'r_max': 'coefficient × rain × area',
        'r_rows': ['development rules: mountains', 'sewers: gentle mountains', 'sewers: steep mountains', 'rivers: hilly land and forest', 'rivers: steep mountains', 'example: 30 mm/h for 2 h', 'example: 10 mm/h for 12 h'],
        'm_title': 'A map of runoff models', 'm_sub': 'Across: how the equations are chosen. Down: how the catchment is divided. Names are examples.',
        'm_c': ['fitted to records', 'pictured as tanks', 'solved with laws of flow'], 'm_cs': ['response, empirical', 'conceptual', 'physically based'],
        'm_r': ['one unit', 'similar places\ngrouped', 'grid cells'], 'm_rs': ['lumped', 'semi-distributed', 'distributed'],
        'm_e': {(0, 0): 'rational method, unit\nhydrograph, machine learning', (1, 0): 'storage function,\ntank model', (1, 1): 'TOPMODEL', (2, 0): 'one slope stands\nfor the catchment', (2, 1): 'VZ model\n(grouped by soil depth)', (1, 2): 'PWRI distributed model', (2, 2): 'RRI, GSSHA, MIKE SHE,\nSHETRAN, ParFlow, ENCflow'},
        'm_few': 'few examples',
        # 8 three models
        's_title': 'Three models with different insides give nearly the same flow', 's_sub': 'The sections are schematic (heights exaggerated). Below: the example catchment under 12 hours of rain (estimates).',
        's_n': ['A  Lateral-flow view', 'B  Overland flow only', 'C  Vertical-infiltration view'],
        's_w': ['Delay: lateral flow in the soil', 'Delay: flow over the ground', 'Delay: vertical infiltration (VZ model)'],
        's_v': ['Fitted: lateral conductivity 36,000 mm/h\n(around 100 times what forest soil can take in)', 'Fitted: hillside roughness of 2\n(about 7 times that of model A)', 'Fitted: nothing\n(soil values from tests of a forest soil in Okayama)'],
        's_r': ['(a) Rain of 10 mm/h for 12 hours', '(b) Rain of 30 mm/h for 12 hours (only C departs)'], 's_x': 'hours since the rain began', 's_y': 'outflow to the river (mm/h)', 's_rain': 'rain',
        'c_title': 'Fit with one storm, check with another', 'c_sub': '(a) Tanks of the storage function method, S = K q^P, fitted to the computed outflow of the example catchment. NSE: 1 is a perfect match.',
        'c_a': '(a) More fitted values need not help in another storm', 'c_b': '(b) Split the record in two',
        'c_p': ['K only', 'K and a delay', 'K and P', 'all three'], 'c_x': ['fitted\n10 mm/h', 'other\n30 mm/h'], 'c_y': 'NSE', 'c_n': 'fitted values',
        'c_fit': 'storms used to fit', 'c_chk': 'storms used to check', 'c_big': 'a bigger storm', 'c_sea': 'another season',
        'e_title': 'ENCflow combines a part for each path', 'e_sub': 'The ground and the rivers are always solved. Other parts are added only when they appear in the settings.',
        'e_in': 'Given from outside', 'e_alt': 'Replace part of the catchment', 'e_core': 'Solved on the same grid',
        'e_i': [('rain', 'fn_precip'), ('snow falls and melts', 'fn_snow'), ('held on leaves', 'fn_intercept'), ('evapotranspiration', 'fn_evap')],
        'e_b': [('Ground and rivers', 'shallow water equations', 'thin flow, rivers and floods with the same equations'), ('Soil', 'fn_gwflow', 'soaks in (f_gwvertical), flows downslope (f_gwlateral)'), ('Bedrock', 'f_gwlayer2 = 1', 'takes water from the soil and moves it slowly')],
        'e_s': ('sewers', 'f_gwconduit'), 'e_d': ['soaks in', 'spills, seeps out'],
        'e_a': [('similar places share one soil column, solved in depth', 'fn_vz', 'steep forested slopes'), ('one tank', 'fn_sfm', 'storage function method'), ('plots that hold water', 'fn_paddy', 'rice paddies, paddy dams')], 'e_r': 'to channels', 'e_w': ['the delay arises on the way along the slope', 'the delay arises on the way down'],
    },
}


# ---------------------------------------------------------------- estimates
def sheet_time(length, rain, n, slope):
    """Time (s) for thin flow over a plane to reach equilibrium: kinematic wave with Manning's formula. rain in mm/h."""
    i = rain / 3.6e6
    return (n * length / math.sqrt(slope)) ** 0.6 / i ** 0.4


def sheet_water_time(length, rain, n, slope):
    """Time (s) for the water itself to travel the plane from its top edge at equilibrium: 5/3 of the time above."""
    return sheet_time(length, rain, n, slope) * 5.0 / 3.0


def sheet_depth(length, rain, n, slope):
    """Depth (m) and speed (m/s) at the foot of the plane at equilibrium."""
    q = rain / 3.6e6 * length
    h = (n * q / math.sqrt(slope)) ** 0.6
    return h, q / h


def fastpath(ax, pts, thick, cracks=(), z=4.6):
    """Fast path along the base of the soil: a thin channel, with cracks that reach into the rock at the points `cracks`."""
    shade(ax, pts, [(a, b + thick) for a, b in pts], '#e9a184', z=z)
    for a, b, size in cracks:
        line(ax, [(a, b), (a + 0.20 * size, b + 0.45 * size), (a + 0.08 * size, b + size)], '#8d8876', 1.3, z=z - 0.2)
        line(ax, [(a + 0.20 * size, b + 0.45 * size), (a + 0.52 * size, b + 0.72 * size)], '#8d8876', 1.0, z=z - 0.2)


# ---------------------------------------------------------------- 1. paths
def build_paths(lang):
    t = T[lang]
    fig, ax = canvas(1080, W)
    title(ax, t['p_title'], t['p_sub'])
    text(ax, 48, 124, t['p_a'], 10.5, weight='bold')
    x0, y0, w, h = 48, 158, 1404, 500
    knots = np.array([(0, 92), (240, 178), (480, 276), (640, 330), (740, 350), (806, 354), (812, 392), (888, 392), (894, 352), (1010, 338), (1190, 300), (1404, 226)], float)
    g = lambda a: float(np.interp(a, knots[:, 0], knots[:, 1]))
    deep = lambda a: 62 if a < 760 else 62 - 34 * min(1.0, max(0.0, (a - 890) / 120.0))
    P = lambda a, b: (x0 + a, y0 + b)
    top = [P(a, g(a)) for a in range(0, 1405, 2)]
    base = [P(a, max(g(a), g(a) + deep(a)) if not 806 < a < 894 else 414) for a in range(0, 1405, 2)]
    table = lambda a: float(np.interp(a, [0, 420, 700, 850, 1100, 1404], [330, 372, 392, 392, 398, 384]))
    with Clipped(ax, x0, y0, w, h):
        rect(ax, x0, y0, w, h, SKY, z=0)
        falling(ax, x0, x0 + w, y0 + 6, y0 + 86, n=46, seed=4)
        shade(ax, top, y0 + h, SOIL, SOIL_EDGE, 1.8, z=2)
        shade(ax, base, y0 + h, ROCK, SOIL_EDGE, 1.0, z=3)
        shade(ax, [P(a, max(table(a), g(a) + deep(a) if not 806 < a < 894 else 414)) for a in range(0, 1405, 2)], y0 + h, ROCKWET, z=3.6)
        wet = np.arange(420, 807, 2)                      # soil that is full: a wedge that reaches the ground near the river
        shade(ax, [P(a, g(a) + deep(a) * max(0.0, 1 - (a - 420) / 210.0)) for a in wet], [P(a, g(a) + deep(a)) for a in wet], SOILWET, z=3.8)
        rect(ax, x0 + 811, y0 + 368, 78, 26, RIVER, z=5)
        line(ax, [P(811, 368), P(889, 368)], BLUE, 2.0, z=6)
        shade(ax, [P(a, g(a) - 7) for a in range(640, 809, 2)], [P(a, g(a)) for a in range(640, 809, 2)], BLUE, z=6)      # over full soil
        shade(ax, [P(a, g(a) - 7) for a in range(960, 1405, 2)], [P(a, g(a)) for a in range(960, 1405, 2)], BLUE, z=6)     # over paved and bare ground
        shade(ax, [P(a, g(a)) for a in range(960, 1275, 2)], [P(a, g(a) + 8) for a in range(960, 1275, 2)], PAVE, z=6)
        for a in (34, 104, 176, 252, 330, 404, 486, 566):
            tree(ax, *P(a, g(a) + 2), s=1.75)
        for a in (1096, 1166, 1236):
            house(ax, *P(a, g(a) - 5), s=1.15, z=9)
        # arrows
        arrow(ax, [P(850, 262), P(850, 360)], BLUE, 3.0, size=17, z=12)
        for a, b in ((1390, 1296), (1064, 962)):
            arrow(ax, [P(a, g(a) - 18), P(b, g(b) - 18)], BLUE, 2.6, size=15, z=12)
        arrow(ax, [P(676, g(676) - 18), P(796, g(796) - 18)], BLUE, 2.6, size=15, z=12)
        for a in (70, 142, 216, 292, 368, 446, 526):
            arrow(ax, [P(a, g(a) + 8), P(a, g(a) + 55)], ORANGE, 2.2, size=13, z=12)
        fastpath(ax, [P(a, g(a) + deep(a)) for a in range(0, 645, 2)], 8, [P(a, g(a) + deep(a) + 8) + (34,) for a in (30, 110, 186, 262, 338, 414, 486)])
        for a, b in ((80, 250), (300, 470), (500, 636)):
            arrow(ax, [P(q, g(q) + deep(q) + 4) for q in np.linspace(a, b, 12)], ORANGE, 3.0, size=17, z=12)
        arrow(ax, [P(655, g(655) + 34), P(684, g(684) + 3)], ORANGE, 2.4, size=14, z=12)
        for q in ([(150, 392), (420, 432), (640, 436), (770, 424), (820, 404)], [(1370, 420), (1120, 442), (980, 438), (884, 404)]):
            c = np.array(q, float)
            s = np.linspace(0, 1, 40)
            u = np.linspace(0, 1, len(c))
            xs, ys = np.interp(s, u, c[:, 0]), np.interp(s, u, c[:, 1])
            arrow(ax, [P(a, b) for a, b in zip(xs, ys)], VIOLET, 2.4, size=14, z=12)
        for a in (104, 252):
            arrow(ax, [P(a, g(a) - 62), P(a - 2, g(a) - 108)], MUTED, 1.6, size=11, z=12)
    rect(ax, x0, y0, w, h, 'none', GRID, 1.2, z=14)
    marks = [((850, 240), 0, BLUE), ((1300, 176), 1, BLUE), ((712, 292), 2, BLUE), ((34, 134), 3, ORANGE), ((330, 468), 4, VIOLET)]
    for (a, b), k, col in marks:
        badge(ax, *P(a, b), str(k + 1), col, r=16, size=10)
    text(ax, *P(872, 240), t['p_l'][0], 9.8, va='center')
    text(ax, *P(1278, 176), t['p_l'][1], 9.8, va='center', ha='right')
    text(ax, *P(706 if lang == 'ja' else 712, 270), t['p_l'][2], 9.8, va='bottom', ha='center')
    text(ax, *P(352, 468), t['p_l'][4], 9.8, va='center')
    text(ax, *P(38, 302), t['p_l'][3], 9.8, va='center')
    line(ax, [P(46, 148), P(46, 270)], ORANGE, 1.0, z=13)
    text(ax, *P(286, 66), t['p_et'], 9.0, color=MUTED, va='center', bbox=dict(fc=SKY, ec='none', pad=1.5))
    text(ax, *P(330, 338), t['p_rock'], 9.0, color=MUTED, va='center')
    text(ax, *P(724, 387), t['p_wet'], 9.0, color=MUTED, va='center', ha='center')
    # (b) time over 100 m
    y1 = 706
    text(ax, 48, y1, t['p_b'], 10.5, weight='bold')
    pa = plot_axes(fig, 330, y1 + 44, 1080, 262)
    minute, hour, day = 1.0, 60.0, 1440.0
    rows = [(100 / 3.0 / 60, 100 / 1.0 / 60, BLUE), (sheet_water_time(100, 30, 0.02, 0.02) / 60, sheet_water_time(100, 10, 0.3, 0.5) / 60, BLUE),
            (100 / 36.0 * hour, 100 / 3.6 * hour, ORANGE), (100 / 0.2 * hour, 100 / 0.02 * hour, ORANGE)]
    for k, (a, b, col) in enumerate(rows):
        pa.barh(k, b - a, left=a, height=0.52, color=col, lw=0, zorder=4)
        pa.text(b * 1.25, k, t['p_vals'][k], fontsize=9.6, va='center', color=INK)
        text(ax, 312, y1 + 44 + 262 * (k + 0.5) / 4, t['p_rows'][k], 9.8, ha='right', va='center')
    pa.set_xscale('log')
    pa.set(xlim=(0.4, 3.0e6), ylim=(3.5, -0.5), yticks=[])
    pa.set_xticks([minute, 10 * minute, hour, day, 7 * day, 30 * day, 365 * day])
    pa.set_xticklabels(t['p_x'])
    pa.minorticks_off()
    quiet(pa, 'x')
    pa.spines['left'].set_visible(False)
    return fig


# ---------------------------------------------------------------- 2. reading a hydrograph
def build_hydrograph(lang):
    t = T[lang]
    fig, ax = canvas(700, W)
    title(ax, t['h_title'], t['h_sub'])
    text(ax, 48, 124, t['h_a'], 10.5, weight='bold')
    text(ax, 930, 124, t['h_b'], 10.5, weight='bold')
    pa = plot_axes(fig, 84, 170, 760, 440)
    x = np.linspace(0, 24, 600)
    base = 6 + 5 * np.clip((x - 4) / 14, 0, 1) ** 1.5 - 1.5 * np.clip((x - 18) / 6, 0, 1)
    u = np.clip((x - 3.2) / 4.8, 0, None)
    quick = 62 * u ** 2.2 * np.exp(2.2 * (1 - u))
    q = base + quick
    pa.fill_between(x, 0, base, color='#e3e0f2', lw=0, zorder=2)
    pa.fill_between(x, base, q, color='#d5e5f6', lw=0, zorder=2)
    pa.plot(x, q, color=BLUE, lw=2.8, zorder=5)
    pa.plot(x, base, color=VIOLET, lw=1.4, ls=(0, (5, 4)), zorder=5)
    for a, r in ((2, 9), (3, 20), (4, 24), (5, 12)):
        pa.bar(a + 0.5, -r, bottom=118, width=0.86, color='#8fb4e3', lw=0, zorder=4)
    pa.set(xlim=(0, 24), ylim=(0, 118), xticks=[], yticks=[])
    pa.set_xlabel(t['h_x'], fontsize=9.8)
    pa.set_ylabel(t['h_q'], fontsize=9.8)
    quiet(pa)
    ip = int(q.argmax())
    xp, yp, xc = x[ip], q[ip], 4.05
    pa.plot([xp, xp], [0, 88], color=MUTED, lw=1.0, ls=(0, (3, 3)), zorder=3)
    pa.plot([xc, xc], [82, 94], color=MUTED, lw=1.0, ls=(0, (3, 3)), zorder=6)
    pa.annotate('', xy=(xp, 85), xytext=(xc, 85), arrowprops=dict(arrowstyle='<->', color=MUTED, lw=1.1, shrinkA=0, shrinkB=0), zorder=6)
    pa.text(xp + 0.35, 85, t['h_lag'], fontsize=9.8, va='center', color=INK)
    pa.text(6.5, 108, t['h_rain'], fontsize=9.8, va='center', color=INK)
    pa.plot([xp], [yp], 'o', ms=7, color=BLUE, zorder=8)
    pa.text(xp + 0.5, yp + 2, t['h_peak'], fontsize=9.8, va='center', color=INK, weight='bold')
    pa.text(4.6, 38, t['h_rise'], fontsize=9.8, ha='right', va='center', color=INK)
    pa.text(13.6, 40, t['h_fall'], fontsize=9.8, va='center', color=INK)
    pa.text(11.0, 26, t['h_quick'], fontsize=9.8, ha='center', va='center', color=INK)
    pa.text(18.5, 4.6, t['h_base'], fontsize=9.8, ha='center', va='center', color=INK)
    # (b)
    for k, (a, b) in enumerate(t['h_rows']):
        yy = 176 + 106 * k
        rect(ax, 930, yy, 522, 88, PANEL if k else '#eaf1fa', GRID, 1.2)
        kblock(ax, 952, yy + 14, a, 480, 9.4, color=MUTED)
        text(ax, 1430, yy + 60, b, 12.5, ha='right', va='center', weight='bold')
        arrow(ax, [(952, yy + 60), (1210 if lang == 'ja' else 1200, yy + 60)], BLUE, 2.2, size=13)
    text(ax, 930, 512, t['h_note'], 9.4, color=MUTED)
    return fig


# ---------------------------------------------------------------- 3. old water
def tube(ax, x, y, w, h, fill, share, new='#8fb4e3'):
    rect(ax, x, y, w, h, fill, z=3)
    if share:
        rect(ax, x, y, w * share, h, new, z=4)
    for yy in (y, y + h):
        line(ax, [(x, yy), (x + w, yy)], INK, 2.0, z=6)


def build_oldwater(lang):
    t = T[lang]
    fig, ax = canvas(980, W)
    title(ax, t['o_title'], t['o_sub'])
    text(ax, 48, 124, t['o_a'], 10.5, weight='bold')
    for k in range(2):
        yy = 200 + 110 * k
        text(ax, 48, yy + 20, t['o_h'][k], 9.6, va='center', color=MUTED)
        tube(ax, 380, yy, 760, 40, SOILWET, 0.0 if k == 0 else 0.12)
        rect(ax, 352, yy - 4, 28, 48, MUTED, z=7)
        line(ax, [(366, yy - 4), (366, yy - 22)], MUTED, 4, z=7)
        line(ax, [(350, yy - 22), (382, yy - 22)] if k else [(366, yy - 34), (366, yy - 22)], MUTED, 5, z=7)
        if k:
            arrow(ax, [(1146, yy + 20), (1210, yy + 20)], ORANGE, 3.2, size=18)
            text(ax, 1224, yy + 20, t['o_out'], 9.8, va='center')
            text(ax, 392, yy + 62, t['o_new'], 9.4, va='center')
            text(ax, 780, yy + 20, t['o_old'], 9.4, va='center', ha='center')
            arrow(ax, [(560, yy + 62), (1080, yy + 62)], MUTED, 1.4, size=11)
            text(ax, 820, yy + 82, t['o_push'], 9.4, va='center', ha='center', color=MUTED)
        else:
            text(ax, 780, yy + 20, t['o_old'], 9.4, va='center', ha='center')
    # (b) hillside
    y1 = 452
    text(ax, 48, y1, t['o_b'], 10.5, weight='bold')
    bx, by, bw, bh = 48, y1 + 34, 800, 420
    g = lambda a: 120 + 0.27 * a + 16 * math.sin(math.pi * a / 740)
    with Clipped(ax, bx, by, bw, bh):
        rect(ax, bx, by, bw, bh, SKY, z=0)
        falling(ax, bx, bx + bw, by + 6, by + 100, n=30, seed=9)
        xs = list(range(0, 741, 4))
        top = [(bx + a, by + g(a)) for a in xs]
        bot = [(bx + a, by + g(a) + 74) for a in xs]
        shade(ax, [(bx + a, by + g(min(a, 740)) + 74) for a in range(0, 801, 4)], by + bh, ROCK, SOIL_EDGE, 1.0, z=2)
        shade(ax, top, bot, SOILWET, z=3)
        shade(ax, top, [(px, py + 15) for px, py in top], '#8fb4e3', z=4)
        line(ax, top, SOIL_EDGE, 1.8, z=5)
        rect(ax, bx + 740, by + g(740) + 40, 60, 40, RIVER, z=5)
        line(ax, [(bx + 740, by + g(740) + 40), (bx + 800, by + g(740) + 40)], BLUE, 2.0, z=6)
        for a in (96, 176, 256, 336, 416, 496, 576, 656):
            arrow(ax, [(bx + a, by + g(a) + 20), (bx + a, by + g(a) + 68)], ORANGE, 2.2, size=13, z=8)
        fastpath(ax, [(bx + a, by + g(a) + 74) for a in xs], 9, [(bx + a, by + g(a) + 83, 36) for a in (40, 136, 226, 316, 406, 500, 590)])
        for a, b in ((120, 330), (400, 600)):
            arrow(ax, [(bx + q, by + g(q) + 78) for q in np.linspace(a, b, 12)], ORANGE, 2.8, size=16, z=9)
        arrow(ax, [(bx + 668, by + g(668) + 78), (bx + 772, by + g(740) + 70)], ORANGE, 3.4, size=18, z=9)
        for a in (60, 200, 340):
            tree(ax, bx + a, by + g(a) + 2, s=1.5)
    rect(ax, bx, by, bw, bh, 'none', GRID, 1.2, z=14)
    text(ax, bx + 330, by + 30, t['o_rain'], 9.6, bbox=dict(fc=SKY, ec='none', pad=1.5))
    text(ax, bx + 470, by + 196, t['o_new'], 9.6, va='center')
    line(ax, [(bx + 466, by + 200), (bx + 424, by + g(424) + 8)], MUTED, 0.9, z=13)
    text(ax, bx + 30, by + 316, t['o_old'], 9.6, va='center')
    line(ax, [(bx + 70, by + 302), (bx + 136, by + g(136) + 46)], MUTED, 0.9, z=13)
    text(ax, bx + 262, by + (348 if lang == 'ja' else 366), t['o_path'], 9.6, va='center')
    line(ax, [(bx + 300, by + 334), (bx + 356, by + g(356) + 84)], MUTED, 0.9, z=13)
    text(ax, bx + 790, by + 238, t['o_out'], 9.6, va='center', ha='right')
    line(ax, [(bx + 768, by + 268), (bx + 768, by + g(740) + 58)], MUTED, 0.9, z=13)
    # (c) amounts
    text(ax, 900, y1, t['o_c'], 10.5, weight='bold')
    pa = plot_axes(fig, 970, y1 + 56, 470, 330)
    pa.bar([0, 1], [300, 60], width=0.52, color=['#e9a184', '#8fb4e3'], lw=0, zorder=4)
    for k, v in enumerate((300, 60)):
        pa.text(k, v + 8, '%d mm' % v, fontsize=10.5, ha='center', va='bottom', color=INK, weight='bold')
    pa.set(xlim=(-0.6, 1.6), ylim=(0, 350), xticks=[0, 1])
    pa.set_xticklabels([t['o_c1'], t['o_c2']], fontsize=9.4)
    pa.set_ylabel(t['o_mm'], fontsize=9.6)
    quiet(pa, 'y')
    pa.tick_params(axis='x', labelcolor=INK, length=0)
    return fig


# ---------------------------------------------------------------- 4. two views of the delay
def build_twoviews(lang):
    t = T[lang]
    fig, ax = canvas(860, W)
    title(ax, t['t_title'], t['t_sub'])
    w, h, depth = 690, 380, 84
    g = lambda a: 96 + 0.245 * a + 14 * math.sin(math.pi * a / 620)
    for k, x0 in enumerate((48, 762)):
        y0 = 158
        P = lambda a, b, x0=x0: (x0 + a, y0 + b)
        text(ax, x0, 124, t['t_a' if k == 0 else 't_b'], 10.5, weight='bold')
        with Clipped(ax, x0, y0, w, h):
            rect(ax, x0, y0, w, h, SKY, z=0)
            falling(ax, x0, x0 + w, y0 + 6, y0 + 84, n=26, seed=31 + k)
            shade(ax, [P(a, g(min(a, 622)) + depth) for a in range(0, w + 1, 2)], y0 + h, ROCK, SOIL_EDGE, 1.0, z=2)
            shade(ax, [P(a, g(a)) for a in range(0, 623, 2)], [P(a, g(a) + depth) for a in range(0, 623, 2)], SOIL, z=3)
            line(ax, [P(a, g(a)) for a in range(0, 623, 2)], SOIL_EDGE, 1.8, z=5)
            rect(ax, *P(622, g(622) + 44), w - 622, 46, RIVER, z=5)
            line(ax, [P(622, g(622) + 44), P(w, g(622) + 44)], BLUE, 2.0, z=6)
            for a in (40, 160, 290, 420, 540):
                tree(ax, *P(a, g(a) + 2), s=1.4)
            if k == 0:                                    # water collects above the rock and flows inside the soil
                full = lambda a: depth * min(1.0, 0.16 + 0.62 * a / 622.0)
                shade(ax, [P(a, g(a) + depth - full(a)) for a in range(0, 623, 2)], [P(a, g(a) + depth) for a in range(0, 623, 2)], SOILWET, z=3.5)
                for a, b in ((60, 210), (250, 400), (440, 590)):
                    arrow(ax, [P(q, g(q) + depth - 0.45 * full(q)) for q in np.linspace(a, b, 10)], ORANGE, 2.8, size=16, z=12)
                for a in (110, 230, 356, 480):
                    arrow(ax, [P(a, g(a) + 5), P(a, g(a) + 5 + 0.45 * (depth - full(a)))], ORANGE, 1.2, size=8, z=11)
            else:                                         # water sinks; fast paths at the base drain it at once
                for a in (70, 128, 186, 244, 302, 360, 418, 476, 534, 588):
                    arrow(ax, [P(a, g(a) + 8), P(a, g(a) + depth - 4)], ORANGE, 2.8, size=15, z=12)
                fastpath(ax, [P(a, g(a) + depth) for a in range(0, 623, 2)], 9, [P(a, g(a) + depth + 9) + (34,) for a in (34, 214, 276, 338, 400)])
                for a, b in ((60, 300), (380, 560)):
                    arrow(ax, [P(q, g(q) + depth + 4) for q in np.linspace(a, b, 12)], ORANGE, 2.0, size=13, z=9)
                arrow(ax, [P(590, g(590) + depth + 4), P(652, g(622) + 72)], ORANGE, 2.6, size=15, z=9)
        rect(ax, x0, y0, w, h, 'none', GRID, 1.2, z=14)
        # labels: where the delay arises
        text(ax, x0 + 24, y0 + h - 78, t['t_here'], 10.6, weight='bold', va='center', color='#b5400f')
        text(ax, x0 + 24, y0 + h - 44, t['t_aw' if k == 0 else 't_bw'], 9.6, va='center')
        a0 = 132 if k == 0 else 99
        line(ax, [P(100, h - 96), P(a0, g(a0) + depth - (6 if k == 0 else 34))], '#b5400f', 1.1, z=15)
        if k:
            text(ax, *P(440 if lang == 'ja' else 384, 352), t['t_fast'], 9.6, va='center')
            line(ax, [P(470, 338), P(486, g(486) + depth + 12)], MUTED, 0.9, z=15)
        else:
            text(ax, *P(466, 352), t['t_sat'], 9.6, va='center')
            line(ax, [P(496, 338), P(520, g(520) + depth - 14)], MUTED, 0.9, z=15)
    # (c) delay on the hillside for two intensities
    y1 = 580
    text(ax, 48, y1, t['t_c'], 10.5, weight='bold')
    pa = plot_axes(fig, 420, y1 + 36, 600, 176)
    for k in range(2):
        for j, v in enumerate(LAG[k]):
            yy = 1.25 * k + 0.44 * j
            pa.barh(yy, v, height=0.36, color=('#f3b697', ORANGE)[j], lw=0, zorder=4)
            pa.text(v + 0.06, yy, '%.1f' % v, fontsize=9.6, va='center', color=INK)
            pa.text(0.08, yy, t['t_rain'][j], fontsize=8.8, va='center', color=INK, zorder=6)
        text(ax, 404, y1 + 36 + 176 * (1.25 * k + 0.22 + 0.4) / 2.5, t['t_rows'][k], 9.8, ha='right', va='center')
        pa.text(4.95, 1.25 * k + 0.22, t['t_times'] % (LAG[k][1] / LAG[k][0]), fontsize=11, va='center', color=INK, weight='bold')
    pa.set(xlim=(0, 6.0), ylim=(2.1, -0.4), yticks=[], xticks=range(0, 5))
    pa.set_xlabel(t['t_x'], fontsize=9.4)
    quiet(pa, 'x')
    pa.spines['left'].set_visible(False)
    text(ax, 1076, y1 + 50, t['t_note'], 9.8)
    return fig


# ---------------------------------------------------------------- 5. which path dominates where
def build_where(lang):
    t = T[lang]
    fig, ax = canvas(960, W)
    title(ax, t['w_title'], t['w_sub'])
    x0, y0, w, h = 130, 140, 1090, 680
    xm = 440
    poly(ax, [(x0, y0), (x0 + xm - 60, y0), (x0 + xm + 60, y0 + h), (x0, y0 + h)], '#dbe8f7', z=1)
    poly(ax, [(x0 + xm - 60, y0), (x0 + w, y0), (x0 + w, y0 + 330), (x0 + xm - 2, y0 + 330)], '#fae3d8', z=1)
    poly(ax, [(x0 + xm - 2, y0 + 330), (x0 + w, y0 + 330), (x0 + w, y0 + h), (x0 + xm + 60, y0 + h)], '#e6eef2', z=1)
    rect(ax, x0, y0, w, h, 'none', GRID, 1.2, z=3)
    for k, (a, b) in enumerate(((26, 26), (xm - 20, 26), (xm + 34, 356))):
        text(ax, x0 + a, y0 + b, t['w_r'][k], 11.2, weight='bold')
        dy = 74 if '\n' in t['w_r'][k] else 40
        text(ax, x0 + a, y0 + b + dy, t['w_n'][k], 9.2, color=MUTED)
    arrow(ax, [(x0, y0 + h + 34), (x0 + w, y0 + h + 34)], MUTED, 1.6, size=13)
    text(ax, x0, y0 + h + 52, t['w_x'][0], 9.8)
    text(ax, x0 + w, y0 + h + 52, t['w_x'][1], 9.8, ha='right')
    arrow(ax, [(x0 - 34, y0 + h), (x0 - 34, y0)], MUTED, 1.6, size=13)
    text(ax, x0 - 46, y0 + h, t['w_y'][0], 9.6, rotation=90, va='bottom', ha='right')
    text(ax, x0 - 46, y0, t['w_y'][1], 9.6, rotation=90, va='top', ha='right')
    dots = [('arid', 96, 330, BLUE), ('city', 210, 500, BLUE), ('forest', 860, 190, ORANGE), ('tropic', 560, 250, ORANGE), ('paddy', 690, 560, BLUE)]
    for name, a, b, col in dots:
        ax.add_patch(Ellipse((x0 + a, y0 + b), 20, 20, facecolor=col, edgecolor=WHITE, lw=1.4, zorder=9))
        text(ax, x0 + a + 18, y0 + b, t['w_p'][name], 10.2, va='center')
    # outside the scheme
    bx = x0 + w + 24
    for k, (head, names, col) in enumerate(((t['w_rock'], ('volcano', 'karst'), VIOLET), (t['w_other'], ('cold',), MUTED))):
        yy = y0 + 330 * k
        rect(ax, bx, yy, W - 30 - bx, 250 if k == 0 else 200, PANEL, GRID, 1.2)
        kblock(ax, bx + 14, yy + 14, head, W - 30 - bx - 26, 9.6, weight='bold')
        for j, nme in enumerate(names):
            ax.add_patch(Ellipse((bx + 26, yy + 124 + 62 * j), 20, 20, facecolor=col, edgecolor=WHITE, lw=1.4, zorder=9))
            kblock(ax, bx + 44, yy + 110 + 62 * j, t['w_p'][nme], W - 30 - bx - 56, 10.0)
    return fig


# ---------------------------------------------------------------- 6. eight kinds of land
def curve_of(k, u):
    """Shape of the rise and fall of the river for land k (u = 0..1 along the time axis)."""
    g = lambda c, r, d: np.where(u < c, np.exp(-((u - c) / r) ** 2), np.exp(-np.clip(u - c, 0, None) / d))
    return [0.06 + 0.86 * g(0.30, 0.09, 0.16), 0.22 + 0.14 * g(0.34, 0.12, 0.5), 0.10 + 0.84 * g(0.22, 0.06, 0.10), 0.92 * g(0.17, 0.025, 0.045),
            0.08 + (0.42 + 0.14 * np.sin(2 * np.pi * u * 11)) * np.exp(-((u - 0.52) / 0.24) ** 4), 0.14 + 0.5 * g(0.26, 0.05, 0.18), 0.05 + 0.92 * g(0.13, 0.03, 0.05), 0.08 + 0.40 * g(0.42, 0.16, 0.24)][k]


def land(ax, k, P, bw, bh):
    """Cross-section of land k in a box of bw x bh; P maps box coordinates to the canvas."""
    dome = lambda a, hi, lo, p=1.3: lo - (lo - hi) * max(0.0, 1 - a / (bw - 62.0)) ** p
    full = lambda f: [P(a, f(a)) for a in range(0, int(bw) + 1, 2)]
    low = P(0, bh)[1]
    river = lambda f, a0: (rect(ax, *P(a0, f(a0) + 5), bw - a0, 24, RIVER, z=8), line(ax, [P(a0, f(a0) + 5), P(bw, f(a0) + 5)], BLUE, 2.0, z=9))
    if k in (0, 1, 2, 4):
        f = {0: lambda a: dome(a, 62, 176), 1: lambda a: dome(a, 52, 178, 1.9), 2: lambda a: dome(a, 116, 180, 1.1), 4: lambda a: dome(a, 84, 178)}[k]
        deep = {0: 30, 1: 12, 2: 34, 4: 30}[k]
        shade(ax, full(f), low, SOIL, SOIL_EDGE, 1.6, z=2)
        shade(ax, full(lambda a: f(a) + deep), low, ROCKWET if k == 1 else ROCK, z=3)
        river(f, bw - 44)
    if k == 0:
        shade(ax, [P(a, f(a) + deep * max(0.0, 1 - (a - 150) / 90.0)) for a in range(150, int(bw) - 43, 2)], [P(a, f(a) + deep) for a in range(150, int(bw) - 43, 2)], SOILWET, z=3.5)
        for a in (20, 62, 106, 150, 196, 238):
            tree(ax, *P(a, f(a) + 2), s=1.0)
        for a in (34, 74, 114, 154, 194):
            arrow(ax, [P(a, f(a) + 4), P(a, f(a) + deep)], ORANGE, 1.7, size=10, z=12)
        fastpath(ax, [P(a, f(a) + deep) for a in range(0, 236, 2)], 5, [P(a, f(a) + deep + 5) + (18,) for a in (16, 58, 100, 142, 184)])
        for a, b in ((50, 134), (156, 262)):
            arrow(ax, [P(q, f(q) + deep + (2 if q < 236 else 2 - 0.4 * (q - 236))) for q in np.linspace(a, b, 10)], ORANGE, 2.4, size=13, z=12)
    elif k == 1:
        for a in (40, 96, 152):
            arrow(ax, [P(a, f(a) + 6), P(a, f(a) + 52)], VIOLET, 1.8, size=11, z=12)
        for y0, y1 in ((168, 186), (196, 200)):
            arrow(ax, [P(34, y0), P(150, y1 - 2), P(bw - 52, y1 - (4 if y0 < 190 else 10))], VIOLET, 2.2, size=13, z=12)
    elif k == 2:
        shade(ax, full(lambda a: f(a) + 13), full(lambda a: f(a) + 19), '#a08a6c', z=3.6)
        for a in (24, 74, 122, 176, 226):
            tree(ax, *P(a, f(a) + 2), s=1.75, face='#4f7f47')
        for a, b in ((36, 104), (134, 206)):
            arrow(ax, [P(a, f(a) - 6), P(b, f(b) - 6)], BLUE, 2.2, size=12, z=12)
        arrow(ax, [P(60, f(60) + 8), P(118, f(118) + 8)], ORANGE, 1.8, size=11, z=12)
        arrow(ax, [P(160, f(160) + 8), P(222, f(222) + 8)], ORANGE, 1.8, size=11, z=12)
    elif k == 3:
        f = lambda a: 96 + 0.20 * a + 5 * math.sin(a / 13.0) if a < 210 else 96 + 42 + 5 * math.sin(210 / 13.0) + min(26, (a - 210) * 1.4)
        shade(ax, full(f), low, '#e2cba6', SOIL_EDGE, 1.6, z=2)
        for a in (30, 92, 150):
            for dx in (-5, 0, 5):
                line(ax, [P(a, f(a)), P(a + dx, f(a) - 11)], '#8a8f56', 1.6, z=8)
        for a, b in ((20, 88), (112, 188)):
            arrow(ax, [P(a, f(a) - 9), P(b, f(b) - 9)], BLUE, 2.6, size=14, z=12)
        shade(ax, [P(a, f(230) - 6) for a in range(228, int(bw) + 1, 2)], [P(a, f(a)) for a in range(228, int(bw) + 1, 2)], '#c9a97c', z=5)
        line(ax, [P(228, f(230) - 6), P(bw, f(230) - 6)], BLUE, 2.4, z=9)
        for a in (246, 278, 310):
            arrow(ax, [P(a, f(230)), P(a, f(230) + 34)], BLUE, 1.8, size=11, z=12)
    elif k == 4:
        shade(ax, full(lambda a: f(a) + 3), full(lambda a: f(a) + 15), '#9fb7cf', z=3.6)          # frozen ground
        shade(ax, [P(a, f(a) - 17 + 13 * max(0.0, (a - 150) / 120.0)) for a in range(0, 272, 2)], [P(a, f(a)) for a in range(0, 272, 2)], WHITE, '#9fb7cf', 1.6, z=5)
        for a, b in ((40, 112), (136, 206), (214, 278)):
            arrow(ax, [P(a, f(a) - 3), P(b, f(b) - 3)], BLUE, 2.2, size=12, z=12)
    elif k == 5:
        def f(a):
            return 82 + (26 * math.cos((a - 70) / 30.0 * math.pi / 2) ** 2 if abs(a - 70) < 30 else 0) + (22 * math.cos((a - 168) / 26.0 * math.pi / 2) ** 2 if abs(a - 168) < 26 else 0) + (0 if a < 262 else min(98, (a - 262) * 2.6))
        shade(ax, full(f), low, '#dcdad2', SOIL_EDGE, 1.6, z=2)
        cave = [(70, 108), (74, 140), (96, 172), (170, 178), (240, 180), (290, 183)]
        line(ax, [P(a, b) for a, b in cave], '#7d86a8', 13, z=4)
        line(ax, [P(a, b) for a, b in ((168, 104), (166, 140), (176, 176))], '#7d86a8', 9, z=4)
        for q in range(5):
            line(ax, [P(30 + 56 * q, 92 if q not in (1, 2) else 110), P(26 + 56 * q, 160)], '#b3b0a4', 1.2, z=3)
        arrow(ax, [P(a, b) for a, b in ((70, 104), (74, 140), (96, 171), (170, 178), (286, 183))], VIOLET, 2.2, size=13, z=12)
        rect(ax, *P(294, 180), bw - 294, 22, RIVER, z=8)
        line(ax, [P(294, 180), P(bw, 180)], BLUE, 2.0, z=9)
        for a in (118, 214):
            tree(ax, *P(a, f(a) + 2), s=0.9)
    elif k == 6:
        f = lambda a: 128 + 0.05 * a if a < 282 else 142 + min(34, (a - 282) * 3.0)
        shade(ax, full(f), low, SOIL, SOIL_EDGE, 1.2, z=2)
        shade(ax, [P(a, f(a)) for a in range(0, 283, 2)], [P(a, f(a) + 7) for a in range(0, 283, 2)], PAVE, z=6)
        for a, s in ((36, 1.25), (92, 1.6), (156, 1.25), (222, 1.5)):
            house(ax, *P(a, f(a) + 1), s=s, z=9)
        line(ax, [P(14, 166), P(300, 178)], '#8e99a5', 13, z=4)
        arrow(ax, [P(20, 166), P(296, 178)], BLUE, 2.4, size=13, z=12)
        for a in (64, 124, 190, 254):
            arrow(ax, [P(a, f(a) + 2), P(a, 164 + 0.04 * a)], BLUE, 1.8, size=11, z=12)
        rect(ax, *P(294, 172), bw - 294, 26, RIVER, z=8)
        line(ax, [P(294, 172), P(bw, 172)], BLUE, 2.0, z=9)
    else:
        step = lambda a: 100 + 21 * min(3, int(a // 74)) if a < 296 else 180
        shade(ax, full(step), low, SOIL, SOIL_EDGE, 1.6, z=2)
        for q in range(4):
            yy = 100 + 21 * q
            rect(ax, *P(74 * q, yy - 10), 67, 10, RIVER, z=5)
            line(ax, [P(74 * q, yy - 10), P(74 * q + 67, yy - 10)], BLUE, 1.6, z=6)
            rect(ax, *P(74 * q + 66, yy - 15), 8, 15 + 21, SOIL_EDGE, z=7)
            for d in range(8, 64, 11):
                line(ax, [P(74 * q + d, yy - 4), P(74 * q + d, yy - 19)], '#6d8f4a', 1.6, z=8)
            arrow(ax, [P(74 * q + 56, yy - 15), P(74 * q + 78, yy - 15), P(74 * q + 86, yy + 6)], BLUE, 1.8, size=10, z=12)
        rect(ax, *P(302, 186), bw - 302, 20, RIVER, z=8)
        line(ax, [P(302, 186), P(bw, 186)], BLUE, 2.0, z=9)


def build_lands(lang):
    t = T[lang]
    fig, ax = canvas(1010, W)
    title(ax, t['l_title'], t['l_sub'])
    bw, bh, gap = 336, 214, 20
    for k in range(8):
        bx, by = 48 + (bw + gap) * (k % 4), 134 + 434 * (k // 4)
        P = lambda a, b, bx=bx, by=by: (bx + a, by + b)
        with Clipped(ax, bx, by, bw, bh):
            rect(ax, bx, by, bw, bh, SKY, z=0)
            if k == 4:
                pass
            else:
                falling(ax, bx + 4, bx + bw, by + 4, by + 58, n=(15, 15, 22, 24, 0, 15, 15, 15)[k], length=22, lw=(1.5, 1.5, 1.8, 2.2, 0, 1.5, 1.5, 1.5)[k], seed=20 + k)
            land(ax, k, P, bw, bh)
        rect(ax, bx, by, bw, bh, 'none', GRID, 1.2, z=14)
        text(ax, bx + 2, by + bh + 26, '%d  %s' % (k + 1, t['l_n'][k]), 10.6, weight='bold', va='center')
        kblock(ax, bx + 2, by + bh + 46, t['l_t'][k], 336, 8.9)
        hx, hy, hw, hh = bx + 204, by + bh + 128, 128, 44
        u = np.linspace(0, 1, 240)
        v = curve_of(k, u)
        pts = [(hx + hw * a, hy + hh * (1 - b)) for a, b in zip(u, v)]
        shade(ax, pts, hy + hh, '#d5e5f6', z=3)
        line(ax, pts, BLUE, 1.9, z=6)
        line(ax, [(hx, hy + hh), (hx + hw, hy + hh)], MUTED, 1.0, z=6)
        text(ax, hx - 10, hy + hh, t['l_days'][k], 8.6, color=MUTED, ha='right', va='bottom')
    return fig


# ---------------------------------------------------------------- 7. rational method
def build_rational(lang):
    t = T[lang]
    fig, ax = canvas(800, W)
    title(ax, t['r_title'], t['r_sub'])
    for x, s in ((48, t['r_a']), (500, t['r_b']), (1010, t['r_c'])):
        text(ax, x, 124, s, 10.5, weight='bold')
    cx, cy = 232, 690                                     # outlet
    ang = np.linspace(-math.pi / 2 - 0.40, -math.pi / 2 + 0.44, 80)
    lobe = lambda r: [(cx + r * math.cos(a) * (0.92 + 0.10 * math.sin(5 * a)), cy + r * math.sin(a) * (0.96 + 0.05 * math.cos(7 * a))) for a in ang]
    tones = ('#5f93d6', '#9fc0ea', '#d5e5f6')
    for r, col in ((470, tones[2]), (322, tones[1]), (170, tones[0])):
        poly(ax, [(cx, cy)] + lobe(r), col, WHITE, 1.6, z=2)
    for c in ([(0, 0), (-8, -90), (10, -190), (-6, -300), (-30, -420)], [(10, -190), (58, -262), (84, -350)], [(-8, -90), (-44, -190), (-86, -290)], [(-6, -300), (40, -390)]):
        line(ax, [(cx + a, cy + b) for a, b in c], '#1757ac', 2.4, z=5)
    text(ax, cx + 20, cy - 2, t['r_out'], 9.6, va='center')
    ax.plot([cx], [cy], 'v', ms=9, color=INK, zorder=9)
    for k, yy in enumerate((566, 418, 268)):
        text(ax, cx + (14, 6, 0)[k], yy, t['r_z'][k], 9.4, ha='center', va='center', bbox=dict(fc=WHITE, ec='none', pad=1.6, alpha=0.86))
    pa = plot_axes(fig, 540, 196, 410, 460)
    x = np.linspace(0, 10, 800)
    share = lambda q: np.interp(q, [0, 1, 2, 3], [0, 0.13, 0.47, 1.0])      # part of the area whose water has arrived
    long, short = share(x) - share(x - 6), share(x) - share(x - 1)
    pa.axhline(1, color=MUTED, lw=1.1, ls=(0, (5, 4)), zorder=3)
    pa.plot(x, long, color=BLUE, lw=2.8, zorder=5)
    pa.plot(x, short, color=ORANGE, lw=2.4, zorder=5)
    pa.set(xlim=(0, 10), ylim=(0, 1.24), xticks=range(0, 11, 2), yticks=[])
    pa.set_xlabel(t['r_x'], fontsize=9.6)
    pa.set_ylabel(t['r_y'], fontsize=9.6)
    quiet(pa)
    pa.text(9.95, 1.025, t['r_max'], fontsize=9.2, va='bottom', ha='right', color=INK)
    pa.text(3.2, 0.90, t['r_long'], fontsize=9.4, va='center', color=INK)
    pa.text(4.1, 0.30, t['r_short'], fontsize=9.4, va='center', color=INK)
    pa.plot([3], [1], 'o', ms=7, color=BLUE, zorder=8)
    pa.plot([3, 3], [1.02, 1.12], color=MUTED, lw=0.9, zorder=4)
    pa.text(0.35, 1.13, t['r_all'], fontsize=9.2, ha='left', va='bottom', color=INK)
    pb = plot_axes(fig, 1120 if lang == 'ja' else 1130, 196, 330 if lang == 'ja' else 320, 460)
    rows = [(0.30, 0.30), (0.20, 0.40), (0.40, 0.60), (0.50, 0.75), (0.75, 0.90), (COEF[0], COEF[0]), (COEF[1], COEF[1])]
    for k, (a, b) in enumerate(rows):
        yy = k if k < 5 else k + 0.35
        col = MUTED if k < 5 else BLUE
        if b > a:
            pb.barh(yy + 0.20, b - a, left=a, height=0.34, color=col, lw=0, zorder=4)
        else:
            pb.plot([a], [yy + 0.20], 'o', ms=10, color=col, zorder=5)
        lab = '%.2f–%.2f' % (a, b) if b > a else '%.2f' % a
        pb.text((b + 0.03 if b > a else b + 0.045) if b < 0.84 else (a - 0.03 if b > a else a - 0.045), yy + 0.20, lab, fontsize=9.0, va='center', ha='left' if b < 0.84 else 'right', color=INK, zorder=6, bbox=dict(fc=WHITE, ec='none', pad=1.0))
        pb.text(0.0, yy - 0.22, t['r_rows'][k], fontsize=9.0, va='center', ha='left', color=INK, zorder=6, bbox=dict(fc=WHITE, ec='none', pad=1.2))
    pb.set(xlim=(0, 1.04), ylim=(7.0, -0.5), yticks=[], xticks=[0, 0.25, 0.5, 0.75, 1.0])
    quiet(pb, 'x')
    pb.spines['left'].set_visible(False)
    return fig


# ---------------------------------------------------------------- 8. kinds of models
def tanks(ax, x, y, s, n=2):
    for k in range(n):
        a, b = x + 26 * s * k, y + 52 * s * k
        line(ax, [(a, b), (a, b + 40 * s), (a + 54 * s, b + 40 * s), (a + 54 * s, b)], INK, 1.8, z=6)
        rect(ax, a, b + 18 * s, 54 * s, 22 * s, RIVER, z=4)
        arrow(ax, [(a + 54 * s, b + 32 * s), (a + 84 * s, b + 32 * s)], BLUE, 1.8, size=11)
        if k < n - 1:
            arrow(ax, [(a + 40 * s, b + 41 * s), (a + 40 * s, b + 58 * s)], BLUE, 1.6, size=9)


def build_models(lang):
    t = T[lang]
    fig, ax = canvas(1040, W)
    title(ax, t['m_title'], t['m_sub'])
    x0, y0, cw, ch = 230, 218, 400, 252
    for c in range(3):
        x = x0 + (cw + 10) * c
        rect(ax, x, 134, cw, 74, ('#f3f1ec', '#fbe3d6', '#d5e5f6')[c], z=1)
        text(ax, x + cw / 2, 156, t['m_c'][c], 11, weight='bold', ha='center', va='center')
        text(ax, x + cw / 2, 187, t['m_cs'][c], 9.2, ha='center', va='center', color=MUTED)
    for r in range(3):
        y = y0 + (ch + 10) * r
        rect(ax, 48, y, x0 - 58, ch, '#f3f1ec', z=1)
        text(ax, 48 + (x0 - 58) / 2, y + ch / 2 - 20, t['m_r'][r], 10.4, weight='bold', ha='center', va='center')
        text(ax, 48 + (x0 - 58) / 2, y + ch / 2 + 42, t['m_rs'][r], 9.2, ha='center', va='center', color=MUTED)
        for c in range(3):
            x = x0 + (cw + 10) * c
            name = t['m_e'].get((c, r))
            rect(ax, x, y, cw, ch, WHITE if name else PANEL, GRID, 1.1, z=1)
            if not name:
                text(ax, x + cw / 2, y + ch / 2, t['m_few'], 9.2, ha='center', va='center', color=MUTED)
                continue
            text(ax, x + cw / 2, y + ch - 44, name, 9.8, ha='center', va='center')
            ix, iy = x + cw / 2, y + 92
            if (c, r) == (0, 0):                          # rain in, flow out
                for k, v in enumerate((14, 34, 46, 24)):
                    rect(ax, ix - 150 + 17 * k, iy - 46, 13, v, '#8fb4e3', z=4)
                rect(ax, ix - 48, iy - 30, 96, 60, '#e9ebee', MUTED, 1.4, z=4)
                text(ax, ix, iy, '?', 17, ha='center', va='center', weight='bold', color=MUTED)
                arrow(ax, [(ix - 78, iy), (ix - 52, iy)], MUTED, 1.6, size=11)
                arrow(ax, [(ix + 50, iy), (ix + 76, iy)], MUTED, 1.6, size=11)
                u = np.linspace(0, 1, 60)
                line(ax, [(ix + 84 + 76 * a, iy + 34 - 70 * b) for a, b in zip(u, curve_of(0, u))], BLUE, 2.0)
            elif (c, r) == (1, 0):
                tanks(ax, ix - 62, iy - 66, 1.18)
            elif (c, r) == (1, 1):                        # zones of equal wetness
                for k, col in enumerate(('#eef4fb', '#c3d8ef', '#8fb8ea')):
                    ax.add_patch(Ellipse((ix, iy), 250 - 84 * k, 124 - 42 * k, facecolor=col, edgecolor=WHITE, lw=1.6, zorder=3 + k))
                line(ax, [(ix - 4, iy), (ix + 60, iy + 8), (ix + 140, iy + 4)], '#1757ac', 2.4, z=7)
            elif (c, r) == (2, 0):                        # one slope stands for the catchment
                pts = [(ix - 120, iy - 56), (ix + 96, iy + 34)]
                poly(ax, [pts[0], pts[1], (ix + 96, iy + 60), (ix - 120, iy - 26)], SOILWET, SOIL_EDGE, 1.2, z=3)
                poly(ax, [(ix - 120, iy - 26), (ix + 96, iy + 60), (ix - 120, iy + 60)], ROCK, z=2)
                arrow(ax, [(ix - 90, iy - 28), (ix + 70, iy + 38)], ORANGE, 2.2, size=13)
                arrow(ax, [(ix + 100, iy + 47), (ix + 138, iy + 47)], BLUE, 2.2, size=13)
            elif (c, r) == (2, 1):                        # columns of soil, one for each depth of soil
                for k, d in enumerate((34, 58, 82, 106)):
                    rect(ax, ix - 118 + 52 * k, iy - 58, 40, d, SOILWET, SOIL_EDGE, 1.2, z=3)
                    arrow(ax, [(ix - 98 + 52 * k, iy - 52), (ix - 98 + 52 * k, iy - 58 + d - 3)], ORANGE, 2.0, size=11)
                line(ax, [(ix - 124, iy + 60), (ix + 90, iy + 60)], '#e9a184', 4.0, z=3)
                arrow(ax, [(ix + 60, iy + 60), (ix + 138, iy + 60)], BLUE, 2.2, size=13)
            else:                                         # a grid, of tanks or of flow equations
                d, nx, ny = 34, 7, 4
                gx, gy = ix - d * nx / 2, iy - d * ny / 2 - 4
                for j in range(ny):
                    for i in range(nx):
                        rect(ax, gx + d * i, gy + d * j, d, d, '#f7f3ec', GRID, 1.1, z=3)
                        if c == 1:
                            a, b = gx + d * i + 8, gy + d * j + 9
                            line(ax, [(a, b), (a, b + 16), (a + 18, b + 16), (a + 18, b)], INK, 1.2, z=6)
                            rect(ax, a, b + 8, 18, 8, RIVER, z=5)
                        elif i < nx - 1:
                            arrow(ax, [(gx + d * i + 20, gy + d * j + 17), (gx + d * i + 46, gy + d * j + 17 + 8 * np.sign(1.5 - j))], BLUE if j in (1, 2) else ORANGE, 1.6, size=9)
    return fig


# ---------------------------------------------------------------- 9. three models with nearly the same outflow
def build_samefit(lang):
    t = T[lang]
    fig, ax = canvas(960, W)
    title(ax, t['s_title'], t['s_sub'])
    w, h, depth, low = 452, 232, 46, 392
    g = lambda a: 62 + 0.27 * a + 7 * math.sin(math.pi * a / low)
    cols = (('#f0a888', 7.5, '-'), (BLUE, 2.4, (0, (5, 2.2))), ('#6d2408', 2.2, '-'))
    for k in range(3):
        x0, y0 = 48 + 476 * k, 166
        P = lambda a, b, x0=x0: (x0 + a, y0 + b)
        text(ax, x0, 124, t['s_n'][k], 11, weight='bold')
        line(ax, [(x0 + w - 74, 138), (x0 + w, 138)], cols[k][0], cols[k][1], ls=cols[k][2])
        with Clipped(ax, x0, y0, w, h):
            rect(ax, x0, y0, w, h, SKY, z=0)
            falling(ax, x0, x0 + w, y0 + 4, y0 + 58, n=17, seed=51 + k)
            shade(ax, [P(a, g(min(a, low)) + depth) for a in range(0, w + 1, 2)], y0 + h, ROCK, SOIL_EDGE, 1.0, z=2)
            shade(ax, [P(a, g(a)) for a in range(0, low + 1, 2)], [P(a, g(a) + depth) for a in range(0, low + 1, 2)], SOIL, z=3)
            line(ax, [P(a, g(a)) for a in range(0, low + 1, 2)], SOIL_EDGE, 1.6, z=5)
            rect(ax, *P(low, g(low) + 22), w - low, 26, RIVER, z=5)
            line(ax, [P(low, g(low) + 22), P(w, g(low) + 22)], BLUE, 1.8, z=6)
            for a in (36, 126, 226, 322):
                tree(ax, *P(a, g(a) + 2), s=1.05)
            if k == 0:
                full = lambda a: depth * min(1.0, 0.18 + 0.62 * a / low)
                shade(ax, [P(a, g(a) + depth - full(a)) for a in range(0, low + 1, 2)], [P(a, g(a) + depth) for a in range(0, low + 1, 2)], SOILWET, z=3.5)
                for a, b in ((40, 170), (200, 330)):
                    arrow(ax, [P(q, g(q) + depth - 0.42 * full(q)) for q in np.linspace(a, b, 10)], ORANGE, 2.8, size=15, z=12)
            elif k == 1:
                shade(ax, [P(a, g(a) - 7) for a in range(0, low + 1, 2)], [P(a, g(a)) for a in range(0, low + 1, 2)], BLUE, z=6)
                for a, b in ((60, 190), (236, 366)):
                    arrow(ax, [P(a, g(a) - 18), P(b, g(b) - 18)], BLUE, 2.8, size=15, z=12)
            else:
                for a in (30, 74, 118, 162, 206, 250, 294, 338, 376):
                    arrow(ax, [P(a, g(a) + 5), P(a, g(a) + depth - 2)], ORANGE, 2.4, size=12, z=12)
                fastpath(ax, [P(a, g(a) + depth) for a in range(0, low + 1, 2)], 6, [P(a, g(a) + depth + 6) + (24,) for a in (30, 118, 206, 294)])
                arrow(ax, [P(330, g(330) + depth + 3), P(low + 24, g(low) + 40)], ORANGE, 2.0, size=12, z=9)
        rect(ax, x0, y0, w, h, 'none', GRID, 1.2, z=14)
        text(ax, x0, y0 + h + 16, t['s_w'][k], 9.8, weight='bold')
        text(ax, x0, y0 + h + 46, t['s_v'][k], 9.4, color=MUTED)
    for n, r in enumerate((10, 30)):
        x0, y0 = 112 + 730 * n, 560
        text(ax, x0 - 64, y0 - 34, t['s_r'][n], 10.5, weight='bold')
        pa = plot_axes(fig, x0, y0, 600, 290)
        pa.axvspan(0, 12, color='#eceff2', lw=0, zorder=0)
        pa.plot([0, 12], [r, r], color=MUTED, lw=1.0, ls=':', zorder=2)
        pa.text(0.2, r * 1.03, '%s %d mm/h' % (t['s_rain'], r), fontsize=9, color=MUTED, va='bottom')
        for q, (c, lw, ls) in zip(SAME[r], cols):
            pa.plot(SAME_T, q, color=c, lw=lw, ls=ls, zorder=4 + (lw < 4), solid_capstyle='round')
        pa.set(xlim=(0, 24), ylim=(0, 1.16 * r), xticks=range(0, 25, 4))
        pa.set_xlabel(t['s_x'], fontsize=9.4)
        if n == 0:
            text(ax, x0 - 52, y0 + 145, t['s_y'], 9.4, rotation=90, ha='center', va='center', color=MUTED)
        quiet(pa, 'y')
        pa.legend([Line2D([], [], color=c, lw=lw, ls=ls) for c, lw, ls in cols], 'ABC', loc='upper right', bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=10,
                  handlelength=3.0, labelspacing=0.55)
    return fig


# ---------------------------------------------------------------- 10. fitting and checking
def build_check(lang):
    t = T[lang]
    fig, ax = canvas(640, W)
    title(ax, t['c_title'], t['c_sub'])
    text(ax, 48, 130, t['c_a'], 10.5, weight='bold')
    text(ax, 900 if lang == 'ja' else 930, 130, t['c_b'], 10.5, weight='bold')
    for k, (a, b) in enumerate(TANKS):
        x = 136 + 184 * k
        text(ax, x + 82, 190, t['c_p'][k], 9.6, ha='center', va='center')
        pa = plot_axes(fig, x, 222, 164, 330)
        pa.plot([0, 1], [a, b], color=MUTED, lw=1.8, zorder=4)
        for u, v, col in ((0, a, BLUE), (1, b, ORANGE)):
            pa.plot([u], [v], 'o', ms=10, color=col, zorder=6)
            left = u == 0 and b > a + 0.01                # keep the label clear of a rising line
            pa.text(u + 0.10 if left else u, v + 0.0045, '%.2f' % v, fontsize=9.4, ha='right' if left else 'center', va='bottom', color=INK, zorder=7)
        pa.set(xlim=(-0.42, 1.42), ylim=(0.925, 1.0), xticks=[0, 1], yticks=[])
        pa.set_xticklabels(t['c_x'], fontsize=8.8)
        quiet(pa)
        pa.tick_params(axis='x', labelcolor=INK)
        pa.spines['left'].set_visible(False)
    text(ax, 64, 387, t['c_y'], 9.4, rotation=90, ha='center', va='center', color=MUTED)
    text(ax, 48, 190, t['c_n'], 8.8, va='center', color=MUTED)
    # (b)
    x0 = 900 if lang == 'ja' else 930
    w = 1452 - x0
    u = np.linspace(0, 1, 160)
    for r, (name, col, face, amps) in enumerate(((t['c_fit'], BLUE, '#eaf1fa', (0.55, 0.42, 0.66)), (t['c_chk'], ORANGE, '#fdf0ea', (0.50, 1.0, 0.58)))):
        y = 186 + 206 * r
        rect(ax, x0, y, w, 180, face, GRID, 1.1)
        text(ax, x0 + 16, y + 24, name, 10, weight='bold', va='center')
        for q, amp in enumerate(amps):
            bx, bw = x0 + 18 + (w - 36) / 3 * q, (w - 36) / 3 - 16
            v = curve_of(0, u) * amp
            pts = [(bx + bw * a, y + 148 - 92 * b) for a, b in zip(u, v)]
            shade(ax, pts, y + 148, WHITE, z=3)
            line(ax, pts, col, 2.0, z=6)
            line(ax, [(bx, y + 148), (bx + bw, y + 148)], MUTED, 1.0, z=6)
            if r and q:
                text(ax, bx + bw / 2, y + 164, t['c_big'] if q == 1 else t['c_sea'], 8.8, ha='center', va='center', color=MUTED)
    return fig


# ---------------------------------------------------------------- 11. the parts of ENCflow
def build_encflow(lang):
    t = T[lang]
    fig, ax = canvas(900, W)
    title(ax, t['e_title'], t['e_sub'])
    text(ax, 48, 134, t['e_in'], 9.6, color=MUTED)
    text(ax, 400, 134, t['e_core'], 9.6, color=MUTED)
    text(ax, 1090, 134, t['e_alt'], 9.6, color=MUTED)
    for k, (a, b) in enumerate(t['e_i']):
        y = 176 + 92 * k
        rect(ax, 48, y, 262, 74, WHITE, GRID, 1.2)
        text(ax, 64, y + 25, a, 9.8, va='center')
        text(ax, 64, y + 53, b, 8.8, va='center', color=MUTED)
        arrow(ax, [(314, y + 37), (392, y + 37)], INK, 1.8, size=12) if k < 3 else arrow(ax, [(392, y + 37), (314, y + 37)], INK, 1.8, size=12)
    # stacked layers
    bx, bw = 400, 580
    for k, ((a, b, c), face, y, h) in enumerate(zip(t['e_b'], ('#d5e5f6', '#fbe3d6', '#e3e0f2'), (176, 440, 690), (178, 164, 150))):
        rect(ax, bx, y, bw, h, face, GRID, 1.2)
        text(ax, bx + 26, y + 34, a, 12, weight='bold', va='center')
        text(ax, bx + bw - 26, y + 34, b, 9.4, va='center', ha='right', color=MUTED)
        kblock(ax, bx + 26, y + 58, c, bw - 52, 9.8)
    text(ax, bx + 26, 440 + 118, t['e_w'][0], 9.4, va='center', color='#b5400f')
    x = np.linspace(bx + 26, bx + 300, 300)
    line(ax, np.column_stack([x, 312 + 7 * np.sin((x - bx) / 34.0)]), BLUE, 2.4)
    for a, b in (((bx + 120, bx + 120), (358, 434)), ((bx + 120, bx + 120), (608, 684))):
        arrow(ax, [(a[0], b[0]), (a[1], b[1])], BLUE if b[0] < 500 else ORANGE, 3.0, size=17)
    for a, b in (((bx + 330, bx + 330), (434, 358)), ((bx + 330, bx + 330), (684, 608))):
        arrow(ax, [(a[0], b[0]), (a[1], b[1])], ORANGE if b[0] < 500 else VIOLET, 3.0, size=17)
    for y in (396, 646):
        text(ax, bx + 138, y, t['e_d'][0], 9.4, va='center')
        text(ax, bx + 348, y, t['e_d'][1], 9.4, va='center')
    rect(ax, bx + 330, 268, 224, 68, WHITE, GRID, 1.2)
    text(ax, bx + 346, 290, t['e_s'][0], 9.8, va='center')
    text(ax, bx + 346, 317, t['e_s'][1], 8.8, va='center', color=MUTED)
    # replacements
    for k, (a, b, c) in enumerate(t['e_a']):
        y = 176 + 196 * k
        rect(ax, 1090, y, 362, 168, PANEL, GRID, 1.2)
        text(ax, 1108, y + 30, c, 10.2, weight='bold', va='center')
        kblock(ax, 1108, y + 50, a, 326, 9.4)
        text(ax, 1434, y + 146, b, 9.0, va='center', ha='right', color=MUTED)
        if k == 0:
            text(ax, 1108, y + 120, t['e_w'][1], 9.4, va='center', color='#b5400f')
        line(ax, [(1086, y + 84), (1034, y + 84)], BLUE, 2.4)
    line(ax, [(1034, 176 + 84 + 392), (1034, 260)], BLUE, 2.4)
    arrow(ax, [(1034, 260), (986, 260)], BLUE, 2.8, size=16)
    text(ax, 1032, 226, t['e_r'], 9.2, ha='center', va='center', bbox=dict(fc=WHITE, ec='none', pad=1.0))
    return fig


FIGS = [('runoff_paths', build_paths), ('runoff_hydrograph', build_hydrograph), ('runoff_oldwater', build_oldwater), ('runoff_twoviews', build_twoviews), ('runoff_where', build_where),
        ('runoff_lands', build_lands), ('runoff_rational', build_rational), ('runoff_models', build_models), ('runoff_samefit', build_samefit), ('runoff_check', build_check), ('runoff_encflow', build_encflow)]


def draw(lang):
    return draw_all(FIGS, lang)


if __name__ == '__main__':
    for n, s, r in ((0.3, 0.5, 10), (0.3, 0.5, 30), (0.02, 0.02, 30), (0.02, 0.02, 10)):
        h, v = sheet_depth(100, r, n, s)
        print('thin flow over 100 m, n %.2f, slope %.2f, rain %d mm/h: %.1f min, depth %.1f mm, speed %.3f m/s = %.0f m/h' % (n, s, r, sheet_time(100, r, n, s) / 60, 1000 * h, v, 3600 * v))
