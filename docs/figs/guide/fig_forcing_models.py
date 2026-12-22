"""forcing_*: 降雨・気象の章(forcing.md)と解説(forcing_models.md)の説明図(日英)。

式は実装と同じ(src/m_precip.f90・m_intercept_initloss.f90・m_meteo.f90・m_snow.f90・m_evap.f90)。値は説明のための例と
仮の気象による試算で、観測ではない。
  forcing_prtime     降雨の時間の扱い: prval の系列の読み方と更新の階段(prtype = 1・2)、分布ファイルの列(prtype = 3)
  forcing_intercept  降雨遮断の 3 つのモデルの累積の曲線と、初期損失の貯留が蒸発で回復する様子
  forcing_elev       標高と気温・雪の割合・降水の倍率(f_temp_lapse・f_prec_lapse)
  forcing_snow       度日法による積雪水量の季節変化と度日係数(仮の気象の試算)
  forcing_pet        可能蒸発散の季節変化(Hamon・Thornthwaite・月別。仮の気温の試算)
系列の最後の時刻ちょうどの値は、文書の読み方のとおり最後の値とする(§200.2 の P5 で直した後の get_prval と同じ)。
"""
import math
import numpy as np
from matplotlib.patches import Rectangle, FancyBboxPatch
from _terms import canvas, export, text, line, arrow, plot_axes, INK, MUTED, RULE, BLUE, ORANGE, GREEN
from _schematic import block, mwrap

W = 1500
PURPLE, SNOWC, RAINC, LIGHT = '#7b5cb8', '#9cc9ec', '#2a78d6', '#e8eef5'
GREY = '#8d8b86'

T = {
    'ja': {
        # 1. 降雨の時間
        'pt_title': '降雨の時間の扱い: 系列は点の間を線形補間して更新の間隔で保ち、分布の列はフレームを順に使う',
        'pt_sub': 'prtype = 1・2 は prval の系列(時刻と値の組)、prtype = 3 は fn_maplist の分布ファイルの列。'
                  'どちらも時間刻み dt = 10 分の例',
        'pt_a': '(a) prtype = 1・2: 系列の読み方と、dt_prupdate = 30 分の更新の階段',
        'pt_b': '(b) 累積雨量の差(階段 − 補間の積分)',
        'pt_c': '(c) prtype = 3: 分布ファイルの列(dt_maplist = 60 分)',
        'pt_x': '時刻(分)', 'pt_y': '降水強度(mm/h)', 'pt_yb': '差(mm)', 'pt_yc': 'セルの降水強度(mm/h)',
        'pt_pts': 'prval の点(点の間は線形補間)', 'pt_ends': '範囲の外は端の値',
        'pt_given': '与える雨(dt_prupdate = 30 分)',
        'pt_first': '最初の時刻より前は\n最初の値',
        'pt_last': '最後の時刻より後も最後の値が続く\n(雨を止めるには値 0 の点を置く)',
        'pt_jump': '同じ時刻を 2 つ続けると段になる\n(150 分で 30 → 12 mm/h)',
        'pt_stair': '更新のステップの終わりの値を次の更新まで保つ\n(段は更新の時刻より 1 ステップ早い)',
        'pt_upd': '更新の時刻', 'pt_b1': '既定(1 分 → 毎ステップ)', 'pt_b2': 'dt_prupdate = 30 分',
        'pt_b3': 'dt_prupdate = 60 分',
        'pt_frame': 'フレーム {k}\n{v} mm', 'pt_after': 'リストの後は雨 0',
        'pt_nominal': 'フレームの時刻',
        'pt_shift': '最初のフレームは 1 ステップ短く、\n以後は 1 ステップ早く始まる',
        'pt_n1': 'フレームの値は dt_mapunit 分間の積算雨量(mm)。既定の 0 ではフレームの間隔(この例は 60 分間の mm = mm/h)',
        'pt_n2': 'リストが終わると雨は 0(prval と違い、最後の値を続けない)。周期強制でもフレームは繰り返さない',
        'pt_n3': 'dt が dt_maplist を割り切らないと、丸めたステップ数で切り替わってずれていく(dt = 7 秒・60 分なら '
                 '514 ステップ = 3598 秒)',
        'pt_n4': 'この例の雨の総量は 31.7 mm(フレームの値の和 33 mm より、最初のフレームの 1 ステップ分 1.3 mm 少ない)',
        'pt_foot': '値は説明のための例。どちらの型も、雨は陸のセル(領域内で海域マスクの外)にだけ置く。系列は時刻の小さい順に'
                   'prval(:,1) から番号を飛ばさずに並べる。',
        # 2. 遮断
        'ic_title': '降雨遮断の 3 つのモデル: 1 回の雨の累積と、初期損失の貯留が蒸発で回復する様子',
        'ic_sub': '固定遮断率は雨の一定の割合を、初期損失は降り始めの雨を最大貯留量まで、2 段の遮断率はその両方を差し引く'
                  '(貯留は蒸発でだけ減る)',
        'ic_a': '(a) 累積の雨と地表に届く雨(1 回の雨、蒸発なし)', 'ic_b': '(b) 初期損失の時間変化(蒸発散 3 mm/day)',
        'ic_xa': '累積の雨(mm)', 'ic_ya': '地表に届く雨の累積(mm)',
        'ic_none': '遮断なし',
        'ic_fixed': '固定遮断率(f_icmodel = 1): α = 0.2',
        'ic_init': '初期損失(f_icmodel = 2): S_max = 10 mm',
        'ic_two': '2 段の遮断率(a1 = 1、a2 = 0.2、S_max = 10 mm): 初期損失の後に固定遮断率',
        'ic_kimura': '2 段の遮断率(a1 = 0.5、S_max = 20 mm、a2 = 0): 木村の f1 = 0.5・R_sa = 40 mm',
        'ic_xb': '時間(h)', 'ic_yb1': '雨(mm/h)', 'ic_yb2': '樹冠の貯留(mm)',
        'ic_gross': '降った雨', 'ic_net': '地表に届く雨', 'ic_smax': 'S_max = 2 mm',
        'ic_fill': '降り始めの雨で満たす',
        'ic_dry': '雨の後は蒸発で空き容量が戻る',
        'ic_n1': 'この試算の遮断量は 1 回目 {a:.2f} mm、2 回目 {b:.2f} mm。どちらも S_max と雨の間の蒸発(その分をまた'
                 '蓄える)の和で、雨が長いほど多い',
        'ic_n2': '樹冠からの滴下は表さない(満杯を超えた雨はそのまま通す)。蒸発散を使わなければ空き容量は戻らない',
        'ic_n3': '蒸発散は日の値(ここでは 3 mm/day)を昼夜の区別なく引く。雨の間の濡れた樹冠の蒸発を別に扱わない',
        'ic_foot': '値は説明のための例(既定は α = 0.15、S_max = 1.5 mm)。2 段の遮断率の a1 は満杯までに蓄える雨の割合、'
                   'a2 は満杯の後に取り除く雨の割合。',
        # 3. 標高
        'el_title': '標高による補正: 気温の減率と降水の倍率が、雨と雪の分かれ方を決める',
        'el_sub': '一様な入力に f_temp_lapse = 1・f_prec_lapse = 1 を与えた例。基準標高 500 m の気温 4 ℃、減率 0.65 ℃/100 m'
                  '(既定)、降水の増率 5 %/100 m、雨雪の閾値 0・2 ℃(既定)',
        'el_a': '(a) 気温', 'el_b': '(b) 雪の割合', 'el_c': '(c) 降水の倍率と雨・雪への分け方',
        'el_y': '標高(m)', 'el_xa': '気温(℃)', 'el_xb': '雪の割合 f_snow', 'el_xc': '基準標高の降水に対する倍率',
        'el_ref': '基準標高 500 m', 'el_mix': '雨と雪が混じる帯',
        'el_rain': '雨', 'el_snow': '雪', 'el_fp': '倍率 F_P',
        'el_n1': '気温は基準標高から 100 m 上がるごとに 0.65 ℃ 下がる。雨と雪が混じる帯の幅は (snow_t_rain − snow_t_snow) ÷ '
                 '減率 = 2 ℃ ÷ 0.65 ℃/100 m ≈ 310 m(この例は 808〜1115 m)',
        'el_n2': '降水の倍率 F_P = max(0, 1 + β(z − prec_zref))は、遮断と雨雪判定より前に掛かる(雨にも雪にも効く)。'
                 '倍率が負になる標高では 0',
        'el_n3': '分布の気温(fn_tempmap)には減率を重ねない。氷河があれば、降水の倍率と積雪の気温は氷面の標高で決める'
                 '(蒸発散の気温は地盤の標高)',
        'el_foot': '値は説明のための例。降水の増率は地域・季節・風向で大きく違い、既定は補正なし(prec_lapse = 0)。'
                   '分布の降水を与えられるなら、そちらを使う。',
        # 4. 度日法
        'sn_title': '度日法による積雪水量: 度日係数を 3〜5 mm/℃/day で変えると、消雪の日が {n} 日ずれる',
        'sn_sub': '仮の日平均気温と日降水量(山地の多雪地を想定)による試算。雨雪の閾値 0・2 ℃、融雪の閾値 0 ℃(いずれも既定)',
        'sn_a': '(a) 日平均気温', 'sn_b': '(b) 日降水量と雨・雪への分け方', 'sn_c': '(c) 積雪水量 SWE',
        'sn_ya': '気温(℃)', 'sn_yb': '降水(mm/day)', 'sn_yc': 'SWE(mm)',
        'sn_band': '0〜2 ℃: 雨と雪が混じる(snow_t_snow〜snow_t_rain)',
        'sn_rain': '雨', 'sn_snow': '雪', 'sn_ddf': 'snow_ddf = {d:g} mm/℃/day', 'sn_def': '(既定)',
        'sn_out': ': 消雪 {m} 月 {d} 日', 'sn_mon': [''] * 12,
        'sn_months': ['11月', '12月', '1月', '2月', '3月', '4月', '5月', '6月'],
        'sn_n1': '各ステップで、雪を足した後の SWE を上限に、融雪 snow_ddf × (T − snow_t_melt) × Δt を引く(気温が融雪の閾値'
                 'を超えるときだけ)',
        'sn_n2': '雪の割合は、気温が 0 ℃ 以下で 1、2 ℃ 以上で 0、その間は線形。冬の雨(気温 0〜2 ℃ の日の一部)はすぐに'
                 '地表の水になる',
        'sn_n3': '雨の熱による融雪、積雪の中の水の保持と再凍結、昇華は扱わない。度日係数は季節で変えられない(期間の平均で'
                 '与える)',
        'sn_foot': '仮の気象による試算(観測ではない)。気温は季節の正弦波に日々の揺らぎを足し、降水は冬に多い乱数の列で、'
                   '同じ列を 3 つの度日係数に与えた。',
        # 5. PET
        'pe_title': '可能蒸発散の季節変化: Hamon と Thornthwaite は気温と日長だけで決まる',
        'pe_sub': '緯度 36°、仮の日平均気温(年平均 15 ℃・振幅 10.5 ℃ の正弦波。Thornthwaite の月平均気温の平年値も同じ'
                  '正弦波から)による試算',
        'pe_a': '(a) 1 年の可能蒸発散', 'pe_b': '(b) 気温と可能蒸発散(日長 12 時間)', 'pe_c': '(c) 日長',
        'pe_ya': 'PET(mm/day)', 'pe_xb': '気温(℃)', 'pe_yc': '日長(h)',
        'pe_ham': 'Hamon(モード 3): 年 {v:.0f} mm', 'pe_tho': 'Thornthwaite(モード 4): 年 {v:.0f} mm',
        'pe_mon': '月別(モード 2): Hamon の月平均を与えた例', 'pe_const': '一定(モード 1)の既定 3 mm/day',
        'pe_months': ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月'],
        'pe_zero': '0 ℃ 未満は\nどちらも 0', 'pe_hot': 'Thornthwaite は\n26.5 ℃ 以上で\n高温の式',
        'pe_lat': '緯度 {v:g}°',
        'pe_n1': 'Hamon は 0 ℃ 未満、Thornthwaite は 0 ℃ 以下で 0。Thornthwaite は熱指数 I と指数 a を月平均気温の平年値 '
                 'temp_normal から作り(この例は I = {i:.1f}、a = {a:.3f})、26.5 ℃ 以上は I によらない高温の式に替わる。'
                 'どちらも境目で値が跳ぶ',
        'pe_n2': 'モード 3・4 は暦日の先頭の気温でその日の値を決め、日の中は一定。月別の値(モード 2)は月の中で一定で、月の境で'
                 '段になる',
        'pe_n3': 'どちらも放射・風・湿度を使わない簡便法で、evap_kc で校正する。実際の蒸発散は土の水分と植生で決まり、可能蒸発散'
                 'より小さい',
        'pe_foot': '仮の気温による試算(観測ではない)。式は実装と同じ(Hamon は日長の 1 乗の形、Thornthwaite は月の値を 30 で'
                   '割った日の値)。',
    },
    'en': {
        'pt_title': 'Rainfall timing: a series is interpolated and held between updates; a map list steps through frames',
        'pt_sub': 'prtype = 1, 2 read the series prval (pairs of time and value); prtype = 3 reads the list of map files fn_maplist. '
                  'Both examples use a time step dt = 10 min',
        'pt_a': '(a) prtype = 1, 2: the series and the update steps (dt_prupdate = 30 min)',
        'pt_b': '(b) Accumulated rain: steps − integral',
        'pt_c': '(c) prtype = 3: a list of map files (dt_maplist = 60 min)',
        'pt_x': 'time (min)', 'pt_y': 'rain intensity (mm/h)', 'pt_yb': 'difference (mm)',
        'pt_yc': 'rain intensity at a cell (mm/h)',
        'pt_pts': 'points of prval (linear in between)', 'pt_ends': 'outside the range: the end value',
        'pt_given': 'rain given (dt_prupdate = 30 min)',
        'pt_first': 'before the first time:\nthe first value',
        'pt_last': 'after the last time: the last value\n(a point with value 0 stops the rain)',
        'pt_jump': 'two points at the same time make a step\n(30 → 12 mm/h at 150 min)',
        'pt_stair': 'the value at the end of the update step, held to the next update\n(steps start one step before the update times)',
        'pt_upd': 'update times', 'pt_b1': 'default (1 min → every step)', 'pt_b2': 'dt_prupdate = 30 min',
        'pt_b3': 'dt_prupdate = 60 min',
        'pt_frame': 'frame {k}\n{v} mm', 'pt_after': 'after the list: no rain',
        'pt_nominal': 'frame times',
        'pt_shift': 'the first frame is one step short,\nlater frames start one step early',
        'pt_n1': 'A frame value is the rain accumulated over dt_mapunit minutes (mm). The default 0 means the frame interval '
                 '(60 min here, so mm = mm/h)',
        'pt_n2': 'After the list ends the rain is 0 (unlike prval, the last value does not continue). The cyclic forcing does '
                 'not repeat the frames',
        'pt_n3': 'If dt does not divide dt_maplist, frames switch after the rounded number of steps and drift (dt = 7 s and '
                 '60 min give 514 steps = 3598 s)',
        'pt_n4': 'The total rain of this example is 31.7 mm: 1.3 mm (one step of the first frame) less than the 33 mm sum of '
                 'the frame values',
        'pt_foot': 'Values are examples. With either type, rain falls only on land cells (inside the domain and outside the '
                   'sea mask). Number the series from prval(:,1) in increasing time without gaps.',
        'ic_title': 'Three interception models: one storm, and the initial-loss storage recovering by evaporation',
        'ic_sub': 'The fixed ratio removes a constant fraction of the rain, the initial loss the first rain up to the maximum '
                  'storage, and the two-phase ratio both (the storage decreases only by evaporation)',
        'ic_a': '(a) One storm, no evaporation',
        'ic_b': '(b) Initial loss over time (evapotranspiration 3 mm/day)',
        'ic_xa': 'accumulated rain (mm)', 'ic_ya': 'accumulated rain reaching the ground (mm)',
        'ic_none': 'no interception',
        'ic_fixed': 'fixed ratio (f_icmodel = 1): α = 0.2',
        'ic_init': 'initial loss (f_icmodel = 2): S_max = 10 mm',
        'ic_two': 'two-phase ratio (a1 = 1, a2 = 0.2, S_max = 10 mm): fixed ratio after the initial loss',
        'ic_kimura': "two-phase ratio (a1 = 0.5, S_max = 20 mm, a2 = 0): Kimura's f1 = 0.5 and R_sa = 40 mm",
        'ic_xb': 'time (h)', 'ic_yb1': 'rain (mm/h)', 'ic_yb2': 'canopy storage (mm)',
        'ic_gross': 'rain fallen', 'ic_net': 'rain reaching the ground', 'ic_smax': 'S_max = 2 mm',
        'ic_fill': 'the first rain fills it',
        'ic_dry': 'after the rain, evaporation\nrestores the spare capacity',
        'ic_n1': 'In this estimate the interception is {a:.2f} mm in the first storm and {b:.2f} mm in the second: S_max plus '
                 'the evaporation during the rain (which is stored again), so a longer storm intercepts more',
        'ic_n2': 'Drip from the canopy is not represented (rain beyond a full storage passes through). Without '
                 'evapotranspiration the spare capacity does not recover',
        'ic_n3': 'Evapotranspiration takes the daily value (3 mm/day here) day and night alike; evaporation from the wet '
                 'canopy during rain is not treated separately',
        'ic_foot': 'Values are examples (the defaults are α = 0.15 and S_max = 1.5 mm). In the two-phase ratio, a1 is the '
                   'fraction of the rain stored until full and a2 the fraction removed after that.',
        'el_title': 'Elevation corrections: the lapse rate and the precipitation factor decide the rain/snow split',
        'el_sub': 'Example with f_temp_lapse = 1 and f_prec_lapse = 1 on a uniform input: 4 °C at the reference elevation '
                  '500 m, lapse rate 0.65 °C/100 m (default), precipitation gradient 5 %/100 m, rain/snow thresholds 0 and 2 °C (defaults)',
        'el_a': '(a) Air temperature', 'el_b': '(b) Snow fraction', 'el_c': '(c) Precipitation factor, rain and snow',
        'el_y': 'elevation (m)', 'el_xa': 'air temperature (°C)', 'el_xb': 'snow fraction f_snow',
        'el_xc': 'factor on the precipitation at the reference elevation',
        'el_ref': 'reference elevation\n500 m', 'el_mix': 'band of mixed\nrain and snow',
        'el_rain': 'rain', 'el_snow': 'snow', 'el_fp': 'factor F_P',
        'el_n1': 'The temperature drops by 0.65 °C per 100 m above the reference elevation. The band of mixed rain and snow '
                 'is (snow_t_rain − snow_t_snow) ÷ lapse rate = 2 °C ÷ 0.65 °C/100 m ≈ 310 m wide (808–1115 m here)',
        'el_n2': 'The precipitation factor F_P = max(0, 1 + β(z − prec_zref)) is applied before interception and the '
                 'rain/snow split (to rain and snow alike); it is 0 where it would be negative',
        'el_n3': 'The lapse rate is not applied to temperature maps (fn_tempmap). With a glacier, the precipitation factor '
                 'and the snow temperature use the ice-surface elevation (evapotranspiration uses the ground)',
        'el_foot': 'Values are examples. Precipitation gradients differ greatly by region, season and wind direction; the '
                   'default is no correction (prec_lapse = 0). Use distributed precipitation when you have it.',
        'sn_title': 'Degree-day snowmelt: factors of 3–5 mm/°C/day move the melt-out by {n} days',
        'sn_sub': 'Estimate with an assumed daily mean temperature and daily precipitation (a snowy mountain site). '
                  'Rain/snow thresholds 0 and 2 °C, melt threshold 0 °C (all defaults)',
        'sn_a': '(a) Daily mean temperature', 'sn_b': '(b) Daily precipitation split into rain and snow',
        'sn_c': '(c) Snow water equivalent SWE',
        'sn_ya': 'temperature (°C)', 'sn_yb': 'precip. (mm/day)', 'sn_yc': 'SWE (mm)',
        'sn_band': '0–2 °C: rain and snow mixed (snow_t_snow to snow_t_rain)',
        'sn_rain': 'rain', 'sn_snow': 'snow', 'sn_ddf': 'snow_ddf = {d:g} mm/°C/day', 'sn_def': ' (default)',
        'sn_out': ': melt-out on {d} {mon}',
        'sn_mon': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
        'sn_months': ['Nov', 'Dec', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
        'sn_n1': 'Each step subtracts the melt snow_ddf × (T − snow_t_melt) × Δt, at most the SWE after the snow is added '
                 '(only while the temperature is above the melt threshold)',
        'sn_n2': 'The snow fraction is 1 at or below 0 °C, 0 at or above 2 °C, and linear in between. Winter rain (part of '
                 'the precipitation on days at 0–2 °C) becomes surface water at once',
        'sn_n3': 'Melt by the heat of rain, retention and refreezing of water in the snowpack, and sublimation are not '
                 'treated. The degree-day factor cannot vary with the season (give a mean over the period)',
        'sn_foot': 'Estimate with assumed weather (not observations): a seasonal sine wave plus daily fluctuations for the '
                   'temperature, and a random series wetter in winter for the precipitation, the same for the three factors.',
        'pe_title': 'Seasonal PET: Hamon and Thornthwaite use only temperature and day length',
        'pe_sub': 'Estimate at latitude 36° with an assumed daily mean temperature (sine wave, mean 15 °C, amplitude 10.5 °C; '
                  'the monthly normals for Thornthwaite come from the same wave)',
        'pe_a': '(a) Potential evapotranspiration over a year', 'pe_b': '(b) PET and temperature (12 h day)',
        'pe_c': '(c) Day length',
        'pe_ya': 'PET (mm/day)', 'pe_xb': 'temperature (°C)', 'pe_yc': 'day length (h)',
        'pe_ham': 'Hamon (mode 3): {v:.0f} mm a year', 'pe_tho': 'Thornthwaite (mode 4): {v:.0f} mm a year',
        'pe_mon': 'monthly (mode 2): example given the monthly means of Hamon', 'pe_const': 'constant (mode 1), default 3 mm/day',
        'pe_months': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
        'pe_zero': 'both are 0\nbelow 0 °C', 'pe_hot': 'Thornthwaite:\nhigh-temperature\nform at 26.5 °C\nand above',
        'pe_lat': 'latitude {v:g}°',
        'pe_n1': 'Hamon is 0 below 0 °C, and Thornthwaite at or below 0 °C. The heat index I and exponent a of Thornthwaite '
                 'come from the monthly normals temp_normal (here I = {i:.1f}, a = {a:.3f}), and at 26.5 °C and above it switches '
                 'to a high-temperature form that does not depend on I. Both jump at their boundaries',
        'pe_n2': 'Modes 3 and 4 take the temperature at the start of the calendar day for the whole day. Monthly values '
                 '(mode 2) are constant within a month and step at month boundaries',
        'pe_n3': 'Both are simple methods without radiation, wind or humidity; calibrate them with evap_kc. Actual '
                 'evapotranspiration is limited by soil water and vegetation and is smaller than the potential',
        'pe_foot': 'Estimate with an assumed temperature (not observations). The equations are those of the implementation '
                   '(Hamon in the form with the first power of the day length; Thornthwaite as the monthly value divided by 30).',
    },
}


# ---------------------------------------------------------------- helpers
def mblock(ax, x, y, s_, width, size=9.2, color=INK, weight='normal'):
    """mwrap で折り返した文(閉じ括弧・句読点で行を始めない)。"""
    return text(ax, x, y, mwrap(ax, s_, width, size), size, color=color, weight=weight)


def title(ax, t, sub=None):
    text(ax, 48, 34, t, 14, weight='bold')
    if sub:
        return bottom(ax, mblock(ax, 48, 76, sub, W - 96, size=10, color=MUTED))
    return 60


def foot(ax, y, s_):
    return bottom(ax, mblock(ax, 48, y, s_, W - 96, size=9, color=MUTED))


def bottom(ax, artist):
    """描いた文字の下端の y(画素。下向きに増える)。"""
    r = ax.figure.canvas.get_renderer()
    bb = artist.get_window_extent(r)
    inv = ax.transData.inverted()
    return max(inv.transform((bb.x0, bb.y0))[1], inv.transform((bb.x0, bb.y1))[1])


def right(ax, artist):
    """描いた文字の右端の x(画素)。"""
    r = ax.figure.canvas.get_renderer()
    bb = artist.get_window_extent(r)
    inv = ax.transData.inverted()
    return max(inv.transform((bb.x0, bb.y0))[0], inv.transform((bb.x1, bb.y1))[0])


def bullets(ax, x, y, items, width, gap=8, size=9.2):
    for s_ in items:
        text(ax, x, y, '・', size)
        y = bottom(ax, mblock(ax, x + 18, y, s_, width - 18, size=size)) + gap
    return y


def sample(ax, x, y, kind, col, ls='-', lw=2.0):
    """凡例の見本(左上 x, 文字の上端 y)。kind: line / marker / patch / bar / tick。"""
    yc = y + 9
    if kind == 'patch':
        ax.add_patch(Rectangle((x, yc - 6), 34, 12, fc=col[0], ec=col[1], lw=1.0, zorder=6))
    elif kind == 'bar':
        ax.add_patch(Rectangle((x + 8, yc - 7), 18, 14, fc=col, ec='none', zorder=6))
    elif kind == 'tick':
        line(ax, [(x + 17, yc - 7), (x + 17, yc + 7)], col, 1.8, z=6)
    else:
        line(ax, [(x, yc), (x + 38, yc)], col, lw, ls=ls, z=6)
        if kind == 'marker':
            ax.plot([x + 19], [yc], 'o', ms=6, color=INK, mfc='white', mew=1.4, zorder=7)


def legend_rows(ax, x, y, items, width, gap=8, size=9.2):
    """items: (kind, color, linestyle, linewidth, label)。縦に並べ、行の高さは文の折り返しに合わせる。凡例は数値の軸の外に置く。"""
    for kind, col, ls, lw, lab in items:
        sample(ax, x, y, kind, col, ls, lw)
        y = bottom(ax, mblock(ax, x + 50, y, lab, width - 50, size=size)) + gap
    return y


def legend_line(ax, x, y, items, size=9.2, sep=28):
    """items を横 1 行に並べる。右端の x を返す。"""
    for kind, col, ls, lw, lab in items:
        sample(ax, x, y, kind, col, ls, lw)
        x = right(ax, text(ax, x + 48, y, lab, size)) + sep
    return x


def style(a, xlabel=None, ylabel=None, size=9.5):
    if xlabel:
        a.set_xlabel(xlabel, fontsize=size)
    if ylabel:
        a.set_ylabel(ylabel, fontsize=size)
    a.grid(True, color='#ecebe7', lw=0.7, zorder=0)
    a.set_axisbelow(True)


def note(a, s_, xy, xytext, color=MUTED, size=9.2, **kw):
    """軸の中の注記(線は文字から指す点へ)。"""
    return a.annotate(s_, xy=xy, xytext=xytext, fontsize=size, color=color, zorder=7,
                      arrowprops=dict(arrowstyle='-', color=color, lw=0.8, shrinkA=3, shrinkB=2), **kw)


def finish(fig, ax, y_end, pad=28):
    """図の高さを内容の下端 y_end + pad に合わせる(軸は上からの位置を保つ)。"""
    fw, fh = fig.get_size_inches() * fig.dpi
    hn = float(np.ceil(y_end + pad))
    boxes = []
    for a in fig.axes:
        if a is ax:
            continue
        pos = a.get_position()
        boxes.append((a, pos.x0 * fw, (1.0 - pos.y1) * fh, pos.width * fw, pos.height * fh))
    fig.set_size_inches(fw / fig.dpi, hn / fig.dpi)
    ax.set_ylim(hn, 0)
    for a, x, yt, w, h in boxes:
        a.set_position([x / fw, 1.0 - (yt + h) / hn, w / fw, h / hn])
    return fig


# ---------------------------------------------------------------- 1. 降雨の時間(prtype = 1・2・3)
PR = [(30.0, 6.0), (90.0, 30.0), (150.0, 30.0), (150.0, 12.0), (200.0, 12.0)]  # (分, mm/h)
DT = 10.0                 # 時間刻み(分)
TEND = 300.0
FRAMES = [8.0, 20.0, 5.0]  # 60 分間の積算(mm)
NMAP = 6                   # dt_maplist = 60 分 = 6 ステップ
FILL = '#d7e6f7'


def pr_value(t):
    """get_prval と同じ読み方(範囲の外は端の値。最後の時刻ちょうども最後の値)。"""
    if t <= PR[0][0]:
        return PR[0][1]
    if t >= PR[-1][0]:
        return PR[-1][1]
    for k in range(1, len(PR)):
        if t < PR[k][0]:
            (t0, p0), (t1, p1) = PR[k - 1], PR[k]
            return p0 + (t - t0) / (t1 - t0) * (p1 - p0)
    return PR[-1][1]


def pr_stairs(n):
    """ステップ it(時刻 (it−1)dt〜it dt)の雨: 最後の更新のステップ n⌊it/n⌋ の終わりの時刻の値(m_precip の teval)。"""
    nst = int(round(TEND / DT))
    return np.array([pr_value(DT * n * (it // n)) for it in range(1, nst + 1)])


def pr_exact_cum(tq):
    """補間した系列(範囲の外は端の値)の積分(mm)。細かい台形で足す。"""
    tt = np.linspace(0.0, TEND, 300001)
    pv = np.array([pr_value(t) for t in tt])
    cum = np.concatenate([[0.0], np.cumsum(0.5 * (pv[1:] + pv[:-1]) * np.diff(tt)) / 60.0])
    return np.interp(tq, tt, cum)


def map_stairs():
    nst = int(round(TEND / DT))
    out = []
    for it in range(1, nst + 1):
        k = it // NMAP + 1
        out.append(FRAMES[k - 1] if k <= len(FRAMES) else 0.0)
    return np.array(out)


def build_prtime(lang):
    t = T[lang]
    fig, ax = canvas(1400, W)
    Y = max(136, title(ax, t['pt_title'], t['pt_sub']) + 26)   # 最初の段の見出しの y
    edges = np.arange(0.0, TEND + DT / 2, DT)
    XL, XW, XR = 120, 800, 980          # 左の列の軸の位置と幅、右の列の左端
    # (a) 系列
    text(ax, 48, Y, t['pt_a'], 11.5, weight='bold')
    legend_line(ax, XL, Y + 30, [('marker', GREY, '-', 1.4, t['pt_pts']),
                              ('line', GREY, (0, (4, 3)), 1.4, t['pt_ends'])], size=9.0, sep=24)
    legend_line(ax, XL, Y + 56, [('patch', (FILL, BLUE), '-', 1.0, t['pt_given']),
                              ('tick', ORANGE, '-', 1.8, t['pt_upd'])], size=9.0, sep=24)
    a = plot_axes(fig, XL, Y + 92, XW, 300)
    ts = [p_[0] for p_ in PR]
    a.stairs(pr_stairs(3), edges, color=BLUE, lw=1.2, fill=True, fc=FILL, ec=BLUE, zorder=3)
    a.stairs(pr_stairs(3), edges, color=BLUE, lw=1.4, zorder=4)
    a.plot([0.0, ts[0]], [PR[0][1]] * 2, color=GREY, lw=1.4, ls=(0, (4, 3)), zorder=5)
    a.plot([ts[-1], TEND], [PR[-1][1]] * 2, color=GREY, lw=1.4, ls=(0, (4, 3)), zorder=5)
    a.plot(ts, [p_[1] for p_ in PR], color=GREY, lw=1.4, zorder=5)
    a.plot(ts, [p_[1] for p_ in PR], 'o', ms=6, color=INK, mfc='white', mew=1.4, zorder=6)
    for tu in np.arange(0.0, TEND + 1, 30.0):
        a.plot([tu, tu], [0.0, 1.3], color=ORANGE, lw=1.8, zorder=6, clip_on=False)
    note(a, t['pt_first'], (14, 6.5), (4, 21.0))
    note(a, t['pt_stair'], (80.6, 30.3), (97, 35.0), color=BLUE)
    note(a, t['pt_jump'], (150.6, 21.0), (158, 23.5), color=INK)
    note(a, t['pt_last'], (252, 12.4), (180, 14.6))
    a.set_xlim(0.0, TEND)
    a.set_ylim(0.0, 42.0)
    a.set_xticks(np.arange(0, TEND + 1, 30))
    style(a, t['pt_x'], t['pt_y'])
    # (b) 累積の差
    text(ax, XR, Y, t['pt_b'], 11.5, weight='bold')
    b = plot_axes(fig, 1070, Y + 92, 380, 240)
    ex = pr_exact_cum(edges)
    cols = [(1, INK, t['pt_b1']), (3, BLUE, t['pt_b2']), (6, ORANGE, t['pt_b3'])]
    for n, col, lab in cols:
        cum = np.concatenate([[0.0], np.cumsum(pr_stairs(n) * DT / 60.0)])
        b.plot(edges, cum - ex, color=col, lw=1.8, zorder=4)
    b.axhline(0.0, color=GREY, lw=0.9, zorder=2)
    b.set_xlim(0.0, TEND)
    b.set_xticks(np.arange(0, TEND + 1, 60))
    style(b, t['pt_x'], t['pt_yb'])
    y = legend_rows(ax, XR + 10, Y + 392, [('line', col, '-', 1.8, lab) for n, col, lab in cols], 1452 - XR - 10,
                    gap=6, size=9.0)
    # (c) 分布ファイルの列
    y0 = Y + 480
    text(ax, 48, y0, t['pt_c'], 11.5, weight='bold')
    cy, chh = y0 + 126, 200
    for k, v in enumerate(FRAMES):
        x0 = XL + XW * (60.0 * k / TEND)
        x1 = XL + XW * (60.0 * (k + 1) / TEND)
        ax.add_patch(FancyBboxPatch((x0 + 4, y0 + 40), x1 - x0 - 8, 58, boxstyle='round,pad=0,rounding_size=6',
                                    fc=LIGHT, ec=BLUE, lw=1.0, zorder=3))
        text(ax, (x0 + x1) / 2, y0 + 69, t['pt_frame'].format(k=k + 1, v='%g' % v), 9.3, ha='center', va='center')
    xa = XL + XW * (180.0 / TEND)
    ax.add_patch(FancyBboxPatch((xa + 4, y0 + 40), XL + XW - xa - 8, 58, boxstyle='round,pad=0,rounding_size=6',
                                fc='white', ec=GREY, lw=1.0, ls=(0, (4, 3)), zorder=3))
    text(ax, (xa + XL + XW) / 2, y0 + 69, t['pt_after'], 9.3, ha='center', va='center', color=MUTED)
    c = plot_axes(fig, XL, cy, XW, chh)
    c.stairs(map_stairs(), edges, color=BLUE, lw=1.4, fill=True, fc=FILL, ec=BLUE, zorder=3)
    c.stairs(map_stairs(), edges, color=BLUE, lw=1.4, zorder=4)
    for tn in (60.0, 120.0, 180.0):
        c.axvline(tn, color=MUTED, lw=0.9, ls=(0, (2, 2.5)), zorder=3)
    note(c, t['pt_shift'], (110.6, 12.0), (190, 15.0), color=INK)
    c.text(62, 22.6, t['pt_nominal'], fontsize=9.0, color=MUTED, va='bottom', zorder=7)
    c.set_xlim(0.0, TEND)
    c.set_ylim(0.0, 25.0)
    c.set_xticks(np.arange(0, TEND + 1, 30))
    style(c, t['pt_x'], t['pt_yc'])
    y = bullets(ax, XR, max(y + 14, y0 + 40), [t['pt_n1'], t['pt_n2'], t['pt_n3'], t['pt_n4']], 1452 - XR,
                gap=8, size=9.2)
    y = foot(ax, max(y, cy + chh + 66) + 12, t['pt_foot'])
    return finish(fig, ax, y)


# ---------------------------------------------------------------- 2. 遮断
def ic_curves(p):
    """累積の雨 p(mm)に対する地表に届く雨の累積(1 回の雨、蒸発なし)。"""
    fixed = 0.8 * p
    init = np.maximum(p - 10.0, 0.0)
    two = 0.8 * np.maximum(p - 10.0, 0.0)
    kim = 0.5 * np.minimum(p, 40.0) + np.maximum(p - 40.0, 0.0)
    return fixed, init, two, kim


IC_STORMS = [(2.0, 8.0, 4.0), (50.0, 53.0, 2.0)]   # (開始 h, 終了 h, mm/h)
IC_SMAX, IC_PET, IC_DT = 2.0, 3.0 / 24.0, 1.0 / 6.0


def ic_series():
    """初期損失(a1 = 1・a2 = 0)の毎ステップ: 遮断(intercept_initloss_step)→ 蒸発(m_evap の draw)。"""
    n = int(round(72.0 / IC_DT))
    s_ = 0.0
    tt, gross, net, st = [], [], [], []
    got = [0.0, 0.0]
    for k in range(n):
        t1 = (k + 1) * IC_DT
        r, which = 0.0, -1
        for q, (a, b, v) in enumerate(IC_STORMS):
            if a < t1 <= b + 1e-9:
                r, which = v, q
        d = min(r * IC_DT, IC_SMAX - s_) if r > 0 else 0.0
        s_ += d
        if which >= 0:
            got[which] += d
        s_ -= min(s_, IC_PET * IC_DT)
        tt.append(t1)
        gross.append(r)
        net.append(r - d / IC_DT)
        st.append(s_)
    return np.array(tt), np.array(gross), np.array(net), np.array(st), got


def build_intercept(lang):
    t = T[lang]
    fig, ax = canvas(1200, W)
    Y = max(136, title(ax, t['ic_title'], t['ic_sub']) + 26)
    # (a)
    text(ax, 48, Y, t['ic_a'], 11.5, weight='bold')
    a = plot_axes(fig, 120, Y + 50, 470, 400)
    p = np.linspace(0.0, 80.0, 801)
    fixed, init, two, kim = ic_curves(p)
    a.plot(p, p, color=GREY, lw=1.3, ls=(0, (4, 3)), zorder=3)
    a.plot(p, fixed, color=BLUE, lw=2.0, zorder=4)
    a.plot(p, init, color=ORANGE, lw=2.0, zorder=4)
    a.plot(p, two, color=GREEN, lw=2.0, zorder=4)
    a.plot(p, kim, color=PURPLE, lw=2.0, ls=(0, (6, 2)), zorder=4)
    a.plot([10.0], [0.0], 'o', ms=5, color=ORANGE, zorder=6, clip_on=False)
    a.plot([40.0], [20.0], 'o', ms=5, color=PURPLE, zorder=6)
    a.set_xlim(0.0, 80.0)
    a.set_ylim(0.0, 80.0)
    style(a, t['ic_xa'], t['ic_ya'])
    ya = legend_rows(ax, 120, Y + 516, [('line', GREY, (0, (4, 3)), 1.3, t['ic_none']),
                                        ('line', BLUE, '-', 2.0, t['ic_fixed']),
                                        ('line', ORANGE, '-', 2.0, t['ic_init']),
                                        ('line', GREEN, '-', 2.0, t['ic_two']),
                                        ('line', PURPLE, (0, (6, 2)), 2.0, t['ic_kimura'])], 520, gap=8, size=9.2)
    # (b)
    tt, gross, net, st, got = ic_series()
    edges = np.concatenate([[0.0], tt])
    text(ax, 700, Y, t['ic_b'], 11.5, weight='bold')
    legend_line(ax, 790, Y + 30, [('patch', ('#e4e3df', GREY), '-', 1.0, t['ic_gross']),
                                  ('line', BLUE, '-', 1.6, t['ic_net'])], size=9.2)
    b1 = plot_axes(fig, 790, Y + 66, 660, 136)
    b1.stairs(gross, edges, color=GREY, lw=1.0, fill=True, fc='#e4e3df', ec=GREY, zorder=3)
    b1.stairs(net, edges, color=BLUE, lw=1.6, zorder=4)
    b1.set_xlim(0.0, 72.0)
    b1.set_ylim(0.0, 5.0)
    b1.set_xticks(np.arange(0, 73, 12))
    b1.set_xticklabels([])
    style(b1, None, t['ic_yb1'])
    b2 = plot_axes(fig, 790, Y + 220, 660, 230)
    b2.plot(edges, np.concatenate([[0.0], st]), color=ORANGE, lw=2.0, zorder=4)
    b2.axhline(IC_SMAX, color=ORANGE, lw=1.0, ls=(0, (4, 3)), zorder=3)
    b2.text(71.0, IC_SMAX + 0.06, t['ic_smax'], fontsize=9.0, color=ORANGE, ha='right', va='bottom')
    note(b2, t['ic_fill'], (2.45, 1.2), (9.5, 2.25), color=INK)
    note(b2, t['ic_dry'], (16.0, 1.0), (20.0, 1.55), color=INK)
    b2.set_xlim(0.0, 72.0)
    b2.set_ylim(0.0, 2.7)
    b2.set_xticks(np.arange(0, 73, 12))
    style(b2, t['ic_xb'], t['ic_yb2'])
    y = bullets(ax, 700, Y + 516, [t['ic_n1'].format(a=got[0], b=got[1]), t['ic_n2'], t['ic_n3']], 752, gap=8,
                size=9.2)
    y = foot(ax, max(y, ya) + 12, t['ic_foot'])
    return finish(fig, ax, y)


# ---------------------------------------------------------------- 3. 標高
EL_ZREF, EL_TREF, EL_GAM, EL_BETA = 500.0, 4.0, 0.0065, 5.0 / 10000.0
EL_TS, EL_TR = 0.0, 2.0


def el_profiles(z):
    tc = EL_TREF - EL_GAM * (z - EL_ZREF)
    fs = np.where(tc <= EL_TS, 1.0, np.where(tc >= EL_TR, 0.0, (EL_TR - tc) / (EL_TR - EL_TS)))
    fp = np.maximum(0.0, 1.0 + EL_BETA * (z - EL_ZREF))
    return tc, fs, fp


def build_elev(lang):
    t = T[lang]
    fig, ax = canvas(1200, W)
    Y = max(136, title(ax, t['el_title'], t['el_sub']) + 26)
    z2 = EL_ZREF + (EL_TREF - EL_TR) / EL_GAM
    z0 = EL_ZREF + (EL_TREF - EL_TS) / EL_GAM
    z = np.unique(np.concatenate([np.linspace(0.0, 2500.0, 51), np.linspace(z2, z0, 41)]))   # 帯の端を含める
    tc, fs, fp = el_profiles(z)
    panels = [(120, 360, 'el_a', 48), (580, 300, 'el_b', 580), (980, 470, 'el_c', 980)]
    axs = []
    for x, w, key, xt in panels:
        text(ax, xt, Y, t[key], 11.5, weight='bold')
        a = plot_axes(fig, x, Y + 44, w, 470)
        a.axhspan(z2, z0, color='#f3ecdc', zorder=1)
        a.axhline(EL_ZREF, color=MUTED, lw=0.9, ls=(0, (2, 2.5)), zorder=2)
        a.set_ylim(0.0, 2500.0)
        axs.append(a)
    a, b, c = axs
    a.plot(tc, z, color=ORANGE, lw=2.0, zorder=4)
    for tv in (EL_TS, EL_TR):
        a.axvline(tv, color=GREY, lw=0.9, zorder=2)
    a.text(EL_TR + 0.3, 2380, 'snow_t_rain', fontsize=8.8, color=MUTED, va='top')
    a.text(EL_TS - 0.3, 2380, 'snow_t_snow', fontsize=8.8, color=MUTED, va='top', ha='right')
    a.text(-11.5, EL_ZREF + 25, t['el_ref'], fontsize=9.0, color=MUTED, va='bottom')
    a.text(-11.5, (z2 + z0) / 2, t['el_mix'], fontsize=9.0, color=INK, va='center')
    a.set_xlim(-12.0, 9.0)
    style(a, t['el_xa'], t['el_y'])
    b.plot(fs, z, color=BLUE, lw=2.0, zorder=4)
    b.set_xlim(-0.05, 1.05)
    b.set_yticklabels([])
    style(b, t['el_xb'], None)
    c.fill_betweenx(z, 0.0, fp * (1.0 - fs), color=RAINC, alpha=0.85, lw=0, zorder=3)
    c.fill_betweenx(z, fp * (1.0 - fs), fp, color=SNOWC, alpha=0.95, lw=0, zorder=3)
    c.plot(fp, z, color=INK, lw=1.8, zorder=4)
    c.text(0.30, 250, t['el_rain'], fontsize=10, color='white', weight='bold', zorder=6)
    c.text(0.45, 2000, t['el_snow'], fontsize=10, color=INK, weight='bold', zorder=6)
    zl = 1900.0
    c.text(1.0 + EL_BETA * (zl - EL_ZREF) + 0.06, zl, t['el_fp'], fontsize=9.2, color=INK, va='center', zorder=6)
    c.set_xlim(0.0, 2.2)
    c.set_yticklabels([])
    style(c, t['el_xc'], None)
    y = bullets(ax, 48, Y + 578, [t['el_n1'], t['el_n2'], t['el_n3']], W - 96, gap=8, size=9.4)
    y = foot(ax, y + 8, t['el_foot'])
    return finish(fig, ax, y)


# ---------------------------------------------------------------- 4. 度日法
SN_DAYS = 212      # 11 月 1 日〜5 月 31 日
SN_MDAYS = [30, 31, 31, 28, 31, 30, 31]   # 11 月〜5 月(平年)
SN_DDF = (3.0, 4.0, 5.0)


def sn_weather():
    rs = np.random.RandomState(11)
    d = np.arange(SN_DAYS)
    base = 6.0 - 9.0 * np.cos(2.0 * np.pi * (d - 90) / 365.0)
    e = np.zeros(SN_DAYS)
    for k in range(1, SN_DAYS):
        e[k] = 0.7 * e[k - 1] + rs.normal(0.0, 1.8)
    tc = base + e
    pwet = 0.45 + 0.25 * np.cos(2.0 * np.pi * (d - 75) / 365.0)
    wet = rs.rand(SN_DAYS) < pwet
    amt = rs.gamma(1.2, 7.0, SN_DAYS)
    return tc, np.where(wet, amt, 0.0)


def sn_fsnow(tc, ts=0.0, tr=2.0):
    return np.where(tc <= ts, 1.0, np.where(tc >= tr, 0.0, (tr - tc) / (tr - ts)))


def sn_swe(tc, pr, ddf, tm=0.0):
    """日ごとの度日法(m_snow と同じ順: 雪を足してから、SWE を上限に融雪を引く)。"""
    fs = sn_fsnow(tc)
    swe, out = 0.0, []
    for k in range(len(tc)):
        swe += pr[k] * fs[k]
        if swe > 0.0 and tc[k] > tm:
            swe -= min(swe, ddf * (tc[k] - tm))
        out.append(swe)
    return np.array(out)


def sn_meltout(swe):
    """最大の後に初めて 0 になる通し日(11 月 1 日 = 0)。"""
    km = int(np.argmax(swe))
    z = np.where((swe <= 0.0) & (np.arange(len(swe)) > km))[0]
    return int(z[0]) if len(z) else None


def sn_date(k):
    """通し日 k(11 月 1 日 = 0)の月と日。"""
    m = [11, 12, 1, 2, 3, 4, 5]
    for i, n in enumerate(SN_MDAYS):
        if k < n:
            return m[i], k + 1
        k -= n
    return 6, k + 1


def build_snow(lang):
    t = T[lang]
    tc, pr = sn_weather()
    fs = sn_fsnow(tc)
    swes = [sn_swe(tc, pr, ddf) for ddf in SN_DDF]
    outs = [sn_meltout(sw) for sw in swes]
    spread = max(outs) - min(outs)
    fig, ax = canvas(1300, W)
    Y = max(136, title(ax, t['sn_title'].format(n=spread), t['sn_sub']) + 26)
    d = np.arange(SN_DAYS) + 0.5
    edges = np.arange(SN_DAYS + 1, dtype=float)
    ticks = np.concatenate([[0.0], np.cumsum(SN_MDAYS)])
    # (a)
    xa = right(ax, text(ax, 48, Y, t['sn_a'], 11.5, weight='bold')) + 30
    legend_line(ax, xa, Y + 2, [('patch', ('#f3ecdc', '#f3ecdc'), '-', 1.0, t['sn_band'])], size=9.2)
    a = plot_axes(fig, 120, Y + 40, 1330, 170)
    a.axhspan(0.0, 2.0, color='#f3ecdc', zorder=1)
    a.plot(d, tc, color=ORANGE, lw=1.4, zorder=4)
    a.axhline(0.0, color=GREY, lw=0.9, zorder=2)
    a.set_xlim(0.0, SN_DAYS)
    a.set_ylim(-9.0, 16.0)
    a.set_xticks(ticks)
    a.set_xticklabels([])
    style(a, None, t['sn_ya'])
    # (b)
    yb = Y + 240
    xb = right(ax, text(ax, 48, yb, t['sn_b'], 11.5, weight='bold')) + 30
    legend_line(ax, xb, yb + 2, [('patch', (SNOWC, SNOWC), '-', 1.0, t['sn_snow']),
                                 ('patch', (RAINC, RAINC), '-', 1.0, t['sn_rain'])], size=9.2)
    b = plot_axes(fig, 120, yb + 40, 1330, 150)
    b.bar(d, pr * fs, width=0.9, color=SNOWC, zorder=3)
    b.bar(d, pr * (1.0 - fs), width=0.9, bottom=pr * fs, color=RAINC, zorder=3)
    b.set_xlim(0.0, SN_DAYS)
    b.set_xticks(ticks)
    b.set_xticklabels([])
    style(b, None, t['sn_yb'])
    # (c)
    yc = yb + 220
    text(ax, 48, yc, t['sn_c'], 11.5, weight='bold')
    styles = ((BLUE, (0, (6, 2))), (INK, '-'), (ORANGE, (0, (2, 1.5))))
    items = []
    for ddf, (col, ls), k in zip(SN_DDF, styles, outs):
        m_, d_ = sn_date(k)
        lab = t['sn_ddf'].format(d=ddf) + (t['sn_def'] if ddf == 4.0 else '') + t['sn_out'].format(
            m=m_, d=d_, mon=t['sn_mon'][m_ - 1])
        items.append(('line', col, ls, 1.9, lab))
    yl = legend_rows(ax, 120, yc + 32, items, 1330, gap=4, size=9.2)
    c = plot_axes(fig, 120, yl + 14, 1330, 260)
    for sw, (col, ls), k in zip(swes, styles, outs):
        c.plot(np.concatenate([[0.0], edges[1:]]), np.concatenate([[0.0], sw]), color=col, lw=1.9, ls=ls, zorder=4)
        c.plot([k + 1.0], [0.0], 'o', ms=5.5, color=col, zorder=6, clip_on=False)
    c.set_xlim(0.0, SN_DAYS)
    c.set_ylim(0.0, 450.0)
    c.set_xticks(ticks)
    c.set_xticklabels(t['sn_months'])
    for lab_ in c.get_xticklabels():
        lab_.set_horizontalalignment('left')
    style(c, None, t['sn_yc'])
    y = bullets(ax, 48, yl + 14 + 260 + 46, [t['sn_n1'], t['sn_n2'], t['sn_n3']], W - 96, gap=6, size=9.4)
    y = foot(ax, y + 8, t['sn_foot'])
    return finish(fig, ax, y)


# ---------------------------------------------------------------- 5. 可能蒸発散
PE_LAT = 36.0
PE_MDAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def pe_daylen(doy, lat_deg):
    """可照時間(m_evap の daylight_hours と同じ。太陽赤緯は Cooper の近似)。"""
    dec = (23.45 * math.pi / 180.0) * math.sin(2.0 * math.pi * (284 + doy) / 365.0)
    x = -math.tan(math.radians(lat_deg)) * math.tan(dec)
    x = min(max(x, -1.0), 1.0)
    return 24.0 * math.acos(x) / math.pi


def pe_temp(k):
    """仮の日平均気温(通日 k = 0..364)。"""
    return 15.0 - 10.5 * math.cos(2.0 * math.pi * (k - 15) / 365.0)


def pe_normals():
    starts = np.cumsum([0] + PE_MDAYS[:-1])
    return [float(np.mean([pe_temp(k) for k in range(s_, s_ + n)])) for s_, n in zip(starts, PE_MDAYS)]


def pe_ia(normals):
    i = sum((max(v, 0.0) / 5.0) ** 1.514 for v in normals)
    a = ((6.75e-7 * i - 7.71e-5) * i + 1.792e-2) * i + 0.49239
    return i, a


def pe_hamon(tc, dn):
    """Hamon(m_evap の pet_mmday と同じ。0 ℃ 未満は 0)"""
    if tc < 0.0:
        return 0.0
    es = 6.108 * math.exp(17.27 * tc / (tc + 237.3))
    return 0.1651 * (dn / 12.0) * 216.7 * es / (tc + 273.3)


def pe_thorn(tc, dn, i, a):
    """Thornthwaite の日割り(m_evap の pet_mmday と同じ。26.5 ℃ 以上は Willmott ら 1985 の高温の式)"""
    if tc >= 26.5:
        return max(-415.85 + 32.24 * tc - 0.43 * tc * tc, 0.0) * (dn / 12.0) / 30.0
    return 16.0 * (10.0 * max(tc, 0.0) / i) ** a * (dn / 12.0) / 30.0


def build_pet(lang):
    t = T[lang]
    fig, ax = canvas(1200, W)
    Y = max(136, title(ax, t['pe_title'], t['pe_sub']) + 26)
    i, a_ = pe_ia(pe_normals())
    days = np.arange(365)
    dn = np.array([pe_daylen(k + 1, PE_LAT) for k in days])
    tcs = np.array([pe_temp(k) for k in days])
    ham = np.array([pe_hamon(tc, n) for tc, n in zip(tcs, dn)])
    tho = np.array([pe_thorn(tc, n, i, a_) for tc, n in zip(tcs, dn)])
    starts = np.concatenate([[0], np.cumsum(PE_MDAYS)])
    mon = np.concatenate([np.full(n, ham[s_:s_ + n].mean()) for s_, n in zip(starts[:-1], PE_MDAYS)])
    # (a)
    text(ax, 48, Y, t['pe_a'], 11.5, weight='bold')
    a = plot_axes(fig, 120, Y + 44, 800, 400)
    edges = np.arange(366, dtype=float)
    a.stairs(mon, edges, color=GREEN, lw=1.6, zorder=3)
    a.plot(days + 0.5, ham, color=BLUE, lw=2.0, zorder=4)
    a.plot(days + 0.5, tho, color=ORANGE, lw=2.0, ls=(0, (6, 2)), zorder=4)
    a.axhline(3.0, color=GREY, lw=1.2, ls=(0, (2, 2)), zorder=2)
    a.set_xlim(0.0, 365.0)
    a.set_ylim(0.0, 6.0)
    a.set_xticks(starts[:-1])
    a.set_xticklabels(t['pe_months'])
    for lab_ in a.get_xticklabels():
        lab_.set_horizontalalignment('left')
    style(a, None, t['pe_ya'])
    ya = legend_rows(ax, 120, Y + 492, [('line', BLUE, '-', 2.0, t['pe_ham'].format(v=ham.sum())),
                                        ('line', ORANGE, (0, (6, 2)), 2.0, t['pe_tho'].format(v=tho.sum())),
                                        ('line', GREEN, '-', 1.6, t['pe_mon']),
                                        ('line', GREY, (0, (2, 2)), 1.2, t['pe_const'])], 800, gap=6, size=9.2)
    # (b)
    text(ax, 1000, Y, t['pe_b'], 11.5, weight='bold')
    b = plot_axes(fig, 1080, Y + 44, 370, 190)
    tt = np.linspace(-10.0, 35.0, 451)
    b.axvspan(-10.0, 0.0, color='#eef3f9', zorder=1)
    b.axvspan(26.5, 35.0, color='#f3ecdc', zorder=1)
    for lo, hi in ((-10.0, 0.0), (0.0, 35.0)):
        seg = tt[(tt >= lo) & (tt < hi)] if hi < 35.0 else tt[tt >= lo]
        b.plot(seg, [pe_hamon(v, 12.0) for v in seg], color=BLUE, lw=2.0, zorder=4)
    for lo, hi in ((-10.0, 26.5), (26.5, 35.0)):
        seg = tt[(tt >= lo) & (tt < hi)] if hi < 35.0 else tt[tt >= lo]
        b.plot(seg, [pe_thorn(v, 12.0, i, a_) for v in seg], color=ORANGE, lw=2.0, ls=(0, (6, 2)), zorder=4)
    b.text(-9.4, 6.6, t['pe_zero'], fontsize=8.6, color=MUTED, va='top')
    b.text(34.5, 0.3, t['pe_hot'], fontsize=8.6, color=MUTED, va='bottom', ha='right')
    b.set_xlim(-10.0, 35.0)
    b.set_ylim(0.0, 7.0)
    style(b, t['pe_xb'], t['pe_ya'])
    # (c)
    text(ax, 1000, Y + 296, t['pe_c'], 11.5, weight='bold')
    c = plot_axes(fig, 1080, Y + 336, 300, 150)
    for lat, col, ls in ((26.0, GREEN, '-'), (36.0, BLUE, '-'), (44.0, PURPLE, (0, (6, 2)))):
        c.plot(days + 0.5, [pe_daylen(k + 1, lat) for k in days], color=col, lw=1.8, ls=ls, zorder=4)
        c.text(372.0, pe_daylen(365, lat), t['pe_lat'].format(v=lat), fontsize=8.6, color=col, va='center',
               clip_on=False)
    c.set_xlim(0.0, 365.0)
    c.set_ylim(8.5, 15.5)
    c.set_xticks(starts[:-1:3])
    c.set_xticklabels(t['pe_months'][::3])
    for lab_ in c.get_xticklabels():
        lab_.set_horizontalalignment('left')
    style(c, None, t['pe_yc'])
    y = bullets(ax, 48, max(ya, Y + 540) + 12, [t['pe_n1'].format(i=i, a=a_), t['pe_n2'], t['pe_n3']], W - 96,
                gap=6, size=9.4)
    y = foot(ax, y + 8, t['pe_foot'])
    return finish(fig, ax, y)


FIGS = [('forcing_prtime', build_prtime), ('forcing_intercept', build_intercept), ('forcing_elev', build_elev),
        ('forcing_snow', build_snow), ('forcing_pet', build_pet)]


def draw(lang):
    from _schematic import drawing_style
    if lang not in T:
        raise ValueError('lang must be ja or en')
    with drawing_style():
        for stem, build in FIGS:
            last = export(build(lang), stem, lang)
    return last
