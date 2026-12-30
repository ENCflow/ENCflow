"""salt_*: 淡塩2層の解説(salt_models.md)と章(salt.md)の説明図(日英)。

データ不要の模式図。数値は本文の説明例(海水 1025・淡水 1000 kg/m³ = ε 0.025、塩水層 3 m など)。
  salt_gh       Ghyben–Herzberg の関係と島の淡水レンズ
  salt_column   セルの中の表し方(合計 h・hg と、その内数の塩水層 hss・hgs)
  salt_wedge    河口の塩水くさび: 止まったくさびの釣り合い、河口の淡水の厚さ、くさびの長さ(2 層の流れの理論)
  salt_surface  地表の塩水層: 流れに乗る分・底を這う分・敷居と受け側の上限
  salt_gwflow   地下の塩水 zone: 合計の流れ + 浮力の項
  salt_seabc    地下の海側境界
  salt_exch     地表と地下のやり取り(f_salt_exch = 1・2・0)
  salt_load     湛水の塩水層の重さを地下水の水頭に入れる
  salt_struct   構造物による転送(f_salt_struct = 0・1・2)
  salt_limits   実際の現象とモデルの違い
  salt_uses     用途と設定の組み合わせ(salt.md)
  salt_ledger   塩水の台帳 salt.csv(salt.md)
  salt_sill     止水壁の 2 つの型と、f_salt_sill = 1・0 の終わりの状態(salt.md。test/gwsill の値)
  salt_tide     沿岸帯水層の潮汐応答(振幅の減衰と位相の遅れ。Jacob・Ferris の解)
"""
from matplotlib.patches import Polygon, Rectangle, FancyBboxPatch
from _terms import canvas, export, text, line, arrow, plot_axes, INK, MUTED, RULE, BLUE, ORANGE, GREEN
from _schematic import block

W = 1500
FRESH, SALT, SALT_D = '#cfe0f6', '#5aa0d8', '#1c4f8a'
SOILC, SOIL_U, ROCK, GLINE = '#e0cba1', '#efe3c9', '#d9d8d3', '#8c7b63'
PURPLE, RED = '#7b5cb8', '#c0392b'

T = {
    'ja': {
        # 1. Ghyben–Herzberg
        'gh_title': 'Ghyben–Herzberg の関係: 界面は、海面上の淡水頭の約 40 倍の深さにある',
        'gh_sub': '島の淡水レンズの断面(縦を誇張)。淡水は塩水の上に浮き、両者は鋭い界面で接すると考える(鋭利界面近似)',
        'gh_sea': '海', 'gh_lens': '淡水レンズ', 'gh_salt': '塩水', 'gh_sl': '海面', 'gh_rain': '雨の涵養',
        'gh_hf': '海面上の淡水頭 hf(小さい)', 'gh_z': '海面下の界面の深さ\n≈ 40 hf',
        'gh_why': 'なぜ 40 倍か',
        'gh_why_t': '界面の深さ z では、淡水の柱(hf + z)と塩水の柱(z)の重さがつり合う:\n'
                    'ρf (hf + z) = ρs z  →  z = hf / ε\n'
                    'ε = (ρs − ρf) / ρf = 0.025(海水 1025、淡水 1000 kg/m³)なので z ≈ 40 hf',
        'gh_phi': 'モデルの駆動水頭',
        'gh_phi_t': '淡水 Φf = η(淡水の水頭)\n塩水 Φs = η + ε ζ(ζ: 界面の標高)\n'
                    '平衡なら Φs はどこでも海と同じ (1 + ε) η_sea で、塩水は動かない',
        'gh_dup': '平面 2 次元(Dupuit 近似)',
        'gh_dup_t': '鉛直の流れを無視し、各地点の淡水と塩水の厚さだけを持つ。帯水層の厚さより十分広い範囲の'
                    '流れを表す近似で、MODFLOW SWI2 と同じ考え方',
        'gh_foot': '模式図。界面の深さを淡水頭の 40 倍で描いたので、地下水位の高まりは目立たない。実際の界面には、分散による幅のある遷移帯がある。',
        # 2. column
        'co_title': 'セルの中の表し方: 合計 h・hg はそのまま、塩水はその内数(最下部の層)として追う',
        'co_sub': '左: 土層が満杯でないセル  右: 土層が満杯で湛水したセル(河道・浸水域など)',
        'co_a': '土層が満杯でない', 'co_b': '土層が満杯で湛水',
        'co_z': '地盤 z', 'co_base': '帯水層の底 z − sd', 'co_eta': '地下水位 η', 'co_zeta': '界面 ζ',
        'co_unsat': '不飽和', 'co_fresh': '淡水', 'co_saltz': '塩水 zone', 'co_level': '水位 z + h',
        'co_hss': '塩水層 hss', 'co_fw': '淡水',
        'co_hg': 'hg / sy', 'co_hgs': 'hgs / sy', 'co_h': 'h',
        'co_r1': '合計(そのまま)',
        'co_r1_t': '水深 h と地下の貯留 hg は、浅水流と地下水の計算が動かす。塩水を使わない計算と同じ式',
        'co_r2': '内数(このモジュールが追う)',
        'co_r2_t': '地表の塩水層 hss と地下の塩水 zone hgs。出力はそれぞれ Hss・Hgs。どちらも合計の最下部にあり、'
                   '合計を超えない',
        'co_r3': '標高と水頭',
        'co_r3_t': '界面 ζ = z − sd + hgs / sy\n地下水位 η = z − sd + hg / sy(土層が満杯なら + h)\n'
                   '淡水の水頭 Φf = η、塩水の水頭 Φs = η + ε ζ',
        'co_foot': 'hg・hgs は柱状換算の水深(飽和帯の厚さ × 比湧水量 sy)。sd は土層厚。',
        # 3. surface
        'sf_title': '地表の塩水層: 流れに乗って運ばれる分と、底を這う分',
        'sf_sub': '水深 h のうち最下部の塩水層 hss を追う。浅水流の運動方程式は変えない',
        'sf_a': '流れに乗る(移流)', 'sf_b': '底を這う(重力流)', 'sf_c': '敷居と受け側の上限',
        'sf_a_t': '辺を通る塩水 = 流量 × 上流側の hss/h × α\nα = salt_alpha(1 = 濃度に比例。底層は流れに乗りにくいので 0.5〜1 で校正)',
        'sf_b_t': '界面が傾いていれば塩水は低い方へ這い、同じ量の淡水が逆向きに戻る。Φs = (z + h) + ε (z + hss) の差で加速し、界面の粗度 salt_ni の摩擦と、2 層の流れの限界 G² = 1 で抑えられる',
        'sf_c_t': '敷居(両側の高い方の地盤、堤防・海岸堤防の天端)より上の塩水だけが越える。'
                  '受け側には空き容量(水深 − 塩水層)までしか入らない',
        'sf_q': '流量 q', 'sf_sill': '敷居', 'sf_free': '空き容量',
        'sf_foot': '内部の段波・砕波と、層の境界での混合(汽水)は表さない。くさびの長さは salt_ni・salt_alpha で動くので、観測で校正する。',
        # 4. gwflow
        'gw_title': '地下の塩水 zone: 合計の流れに、塩水の浮力の項を足す',
        'gw_sub': '海岸の帯水層の 3 セル(陸 → 海)。淡水は海へ流れ、塩水は界面の傾きで陸へ押される',
        'gw_land': '陸', 'gw_sea': '海',
        'gw_tot': '合計の流れ(地下水の章の側方流。淡水の水頭 η の差で動く)',
        'gw_qb': '浮力の項 qb(界面 ζ の傾きで塩水を押す。このモジュールが足す)',
        'gw_eq': '2 zone の式(SWI2 と同じ)',
        'gw_eq_t': '淡水 q_f = −K b_f ∇Φf、塩水 q_s = −K b_s ∇Φs\n'
                   '合計 q_f + q_s = −K b ∇η − K b_s ε ∇ζ\n'
                   '= 地下水の章の側方流 + 浮力の項 qb',
        'gw_n1': '同じ状態で評価',
        'gw_n1_t': '塩水 zone の水頭は、層 1 の側方流の直前の状態(写し)で評価する。合計と食い違うと、湧出面で塩水が消える',
        'gw_n2': '出る水の組成は上流側のセルの組成',
        'gw_n2_t': '合計と塩水が同じ向きなら、全層塩水のセルからは塩水だけが出る。淡水の通水厚をやや大きく見積もり、淡水レンズの放流ポテンシャルの勾配を緩やかに出す 1 次の誤差の元',
        'gw_foot': 'K: 側方の透水係数(gw_ksh_mmh)、b: 飽和帯の厚さ、b_f・b_s: 淡水・塩水の厚さ。河床交換能と斜めの通過幅も合計と同じに使う。',
        # 5. sea boundary
        'sb_title': '地下の海側境界: 塩水は双方向、淡水は海へ出るだけ',
        'sb_sub': '海域マスクのセル(全層塩水・水位 = 潮位)を、陸の帯水層の規定水頭にする',
        'sb_land': '陸のセル', 'sb_sea': '海のセル', 'sb_tide': '潮位 η_sea',
        'sb_phl': 'Φs = η + ε ζ', 'sb_phs': 'Φs = (1 + ε) η_sea',
        'sb_salt': '塩水: Φs の差で双方向', 'sb_fresh': '淡水: η > η_sea のとき海へ',
        'sb_n1': '通る厚さ', 'sb_n1_t': '両側の層の厚さの平均を、上流側で頭打ちにする。淡水は陸側の淡水厚と海側の 0 の平均(= 半分)で、Dupuit–Ghyben–Herzberg の解と合う',
        'sb_n2': '行き過ぎの防止', 'sb_n2_t': '1 ステップの交換を、水頭がそろう量・受け側の容量・送り側の在庫で頭打ちにする',
        'sb_n3': '湛水した海岸のセル', 'sb_n3_t': '湧水などで土層が満杯のセルは、塩水 zone の側方流と同じ写しの水頭に、湛水の塩水層の重さを足して評価する',
        'sb_foot': '海のセルは常に全層塩水で、河川水が沖へ広がる上層の淡水を持たない。河口では、この差で境界の下へ塩水が少し入り続ける。',
        # 6. exchange
        'ex_title': '地表と地下のやり取り(f_salt_exch): 浸透と湧出の水を淡塩に分ける',
        'ex_sub': '水の量は地下水の計算が決め、その内訳をこのモジュールが決める。浸透した塩水はすぐ帯水層の底へ移す(即時入替)',
        'ex_1': 'f_salt_exch = 1(既定)', 'ex_2': 'f_salt_exch = 2', 'ex_0': 'f_salt_exch = 0',
        'ex_in': '浸透', 'ex_out': '湧出',
        'ex_1_in': '底の塩水から先', 'ex_1_out': '上の淡水から先',
        'ex_2_in': '底の塩水から先', 'ex_2_out': '塩水の割合 hgs/hg で混ぜて',
        'ex_0_in': '淡水として数える', 'ex_0_out': '淡水として数える',
        'ex_1_tag': '河床直下の塩水化は上限側', 'ex_2_tag': '下限側の感度ケース', 'ex_0_tag': '川を経由する塩水化を切った比較',
        'ex_0_note': '合計を超えた塩水は消え、台帳の lost_surf_m3・lost_gw_m3 に数える',
        'ex_foot': '実際には、浸透した塩水の一部は沈む前に戻る。1 と 2 の両方を計算すると、川を経由する塩水化の大きさを幅で示せる。',
        # 7. load
        'ld_title': '湛水の塩水層の重さを、地下水の水頭に入れる',
        'ld_sub': '土層が満杯で湛水したセルでは、湛水の底の圧力が地下水を押す。塩水層の分だけ、淡水で数えるより重い',
        'ld_p': '湛水の底の圧力', 'ld_p_t': 'ρf g (h − hss) + ρs g hss = ρf g (h + ε hss)',
        'ld_head': '淡水の水頭に直すと  z + h + ε hss',
        'ld_ex': '例: 海水の塩水層 3 m → 水頭が 0.075 m 高い',
        'ld_fr': '淡水', 'ld_salt': '塩水層', 'ld_pres': '圧力', 'ld_depth': '深さ',
        'ld_cell1': '湛水と塩水層のあるセル', 'ld_cell2': '乾いた陸のセル',
        'ld_flow': '地下水の水頭の差に ε hss が入る',
        'ld_n1': '同じ値を、合計の側方流・地下の塩水 zone・海側境界で使う',
        'ld_n2': '鉛直の浸透には足さない(Green-Ampt は湛水深そのものを浸透能に入れない)',
        'ld_n3': '地下の塩水 zone を使わない計算(f_salt_gw = 0)では足さない',
        'ld_foot': '地下が全層塩水なら Φs = η + ε (z + hss) で、地表の重力流の駆動水頭と同じ形。海のセル (1 + ε) η_sea は hss = h の場合に当たる。',
        # 8. struct
        'st_title': '構造物による転送(f_salt_struct): ポンプ・カルバート・分水が運ぶ塩水',
        'st_sub': '取水するセルの水のうち、どれだけを塩水として運ぶか',
        'st_0': 'f_salt_struct = 0(既定)', 'st_1': 'f_salt_struct = 1', 'st_2': 'f_salt_struct = 2',
        'st_0_t': '運ばない。汲んだ水は淡水として扱い、塩水は取水側に残る。水深が塩水層を下回った分は消える(lost_surf_m3)',
        'st_1_t': '底から先に運ぶ。取水口は水路の底にあるとみなす(排水機場・樋門)。底層に塩水を置く鋭利界面と一貫する',
        'st_2_t': '混合比で運ぶ。汲んだ水のうち塩水層の割合 hss/h だけを塩水とする(混ぜて汲む場合の感度ケース)',
        'st_out': '吐口', 'st_pump': 'ポンプ',
        'st_foot': '吐口のない構造物と吸い込みで運んだ塩水は系外へ出る(out_struct_m3)。ため池・管路層から汲むポンプは塩水を運ばない。',
        # 9. limits
        'li_title': '実際の現象と、このモデルの違い',
        'li_sub': '左: 実際  右: モデル。どれも平面 2 次元・鋭い界面で表すための簡略化',
        'li_a': '遷移帯と指状の沈み込み', 'li_a_r': '分散で幅のある遷移帯。重い塩水は指状に沈む',
        'li_a_m': '界面は鋭く、浸透した塩水はすぐ帯水層の底へ',
        'li_b': '鉛直の流れ', 'li_b_r': '井戸の下で塩水面が持ち上がる。アップコーニングと呼ぶ',
        'li_b_m': '鉛直の流れはなく、各地点の厚さだけを持つ。Dupuit 近似',
        'li_c': '層の混合', 'li_c_r': '河口では層の境界で混ざって汽水ができる',
        'li_c_m': '淡水と塩水の 2 層は混ざらない',
        'li_d': '格子による誤差', 'li_d_r': '円の島の淡水レンズ(厳密解)',
        'li_d_m': '勾配は半径 11 セルで 2.75 %、5.5 セルで 5.76 % 緩やか。中央の水位は 1.1 % 高い(実効の海岸が沖に出る)',
        'li_real': '実際', 'li_model': 'モデル',
        'li_foot': 'ほかに: 海水の粘性(淡水の約 1.075 倍)と蒸発による塩の濃縮は表さない(濃度は水質の章で追う)。',
        # 10. uses
        'us_title': '用途と設定の組み合わせ',
        'us_sub': 'f_salt_surf(地表の塩水層)と f_salt_gw(地下の塩水 zone)の組み合わせで、表す現象を選ぶ',
        'us_a': '海水浸入・淡水レンズ', 'us_a_k': 'f_salt_surf = 0、f_salt_gw = 1\n+ 涵養(降雨と Green-Ampt)\n+ 側方流 f_gwlateral = 1',
        'us_b': '河口の塩水くさび', 'us_b_k': 'f_salt_surf = 1、f_salt_gw = 0\n+ 潮位 fn_tide、河川の流入。salt_ni・salt_alpha で校正',
        'us_c': '遡上・浸水した海水の行き先', 'us_c_k': 'f_salt_surf = 1\n地下へも入るなら f_salt_gw = 1\n排水機場で汲むなら\nf_salt_struct = 1',
        'us_d': '河床・地表からの地盤の塩水化', 'us_d_k': 'f_salt_surf = 1、f_salt_gw = 1\nf_salt_exch = 1(幅を見るなら 2 も)',
        'us_ex_a': '例題 freshlens_island・検定 freshlens', 'us_ex_b': '例題 estuary_barrage(位置の検定はない)',
        'us_ex_c': '例題 coastal_salinity_recovery', 'us_ex_d': '例題 estuary_barrage・検定 salt',
        'us_foot': '海域マスク fn_sw と潮位 fn_tide は、どの用途でも海を塩水の境界にするのに使う。',
        # 11. ledger
        'lg_title': '塩水の台帳 salt.csv: 地表と地下の塩水の体積と、出入りの累積',
        'lg_sub': '記録間隔 dt_recrd ごとに 1 行。単位 m³。海のセルは数えない',
        'lg_surf': '地表の塩水層\nvol_surf_m3', 'lg_gw': '地下の塩水\nvol_gw_m3',
        'lg_sea': '海', 'lg_edge': '開いた辺', 'lg_stage': '水位規定セル', 'lg_struct': '構造物・吸い込み(系外)',
        'lg_lost': '整合クランプで消えた分', 'lg_well': '井戸',
        'lg_eq1': '地表 = 初期 + in_sea − out_sea + in_edge − out_edge − out_stage − infil + seep − out_struct − lost_surf',
        'lg_eq2': '地下 = 初期 + infil − seep + gvadj + in_sea_gw − out_sea_gw − out_pump − lost_gw',
        'lg_foot': '累積は再開すると 0 から始まる。gvadj_m3 は地表と地下の受け渡しの換算の差(丸めの範囲で 0)。',
        # 12. sill (salt.md)
        'si_title': '止水壁と帯水層の底の段(f_salt_sill): 壁は、帯水層の底を天端まで上げたセルで表す',
        'si_sub': '壁のセルの土層厚 fn_sd を「地表 − 天端」にする。天端より下は水を通さず、天端より上の水は壁を越える',
        'si_a': '(a) 塩水浸入阻止型',
        'si_a_t': '天端を塩水くさびより上(海面の近く)に置き、帯水層の下部の塩水を止めて、上の淡水は越流させる。壁を造る前から天端より下にあった塩水は、内陸側に残る',
        'si_b': '(b) 貯留型',
        'si_b_t': '天端を地表の近くに置き、内陸側の地下水位を天端まで上げてためる',
        'si_sea': '海', 'si_wall': '止水壁', 'si_crest': '天端', 'si_fresh': '淡水', 'si_salt': '塩水',
        'si_left': '残った塩水', 'si_store': 'ためた淡水',
        'si_c': '(c) f_salt_sill = 1: 天端より下の塩水は壁を越えない',
        'si_d': '(d) f_salt_sill = 0(既定): 両側の Φs がそろうまで越える',
        'si_x': '海岸からの距離 (m)', 'si_y': '標高 (m)',
        'si_c_lab': '天端 +0.001 m で止まる', 'si_d_lab': '天端より 0.93 m 下',
        'si_c1': '壁の隣の塩水の上面は、天端 +0.001 m(乾燥判定の厚さ)で止まる',
        'si_c2': '内陸の塩水は Φs = η + εζ が一様で静止する。上面は壁に近いほど高い(淡水の水頭の差の 40 倍)',
        'si_c3': '壁の隣の地下水位は +0.119 m。内陸に残った塩水は初めの 88.3 %',
        'si_d1': '壁の隣の塩水の上面は、天端より 0.93 m 下まで下がる',
        'si_d2': '壁へ入る水は内陸のセルの組成のままなので天端より下の塩水も越え、両側の Φs がそろうと止まる',
        'si_d3': '壁の隣の地下水位は +0.140 m(浮力の項の違い)。内陸に残った塩水は初めの 85.3 %',
        'si_lg_fresh': '淡水', 'si_lg_salt': '塩水', 'si_lg_wall': '止水壁(底を上げたセル)',
        'si_lg_eta': '地下水位 η', 'si_lg_zeta': '塩水の上面 ζ', 'si_lg_init': '初めの塩水の上面(海面)',
        'si_foot': '(c)(d) は test/gwsill の 1.5 年後の真ん中の列(Δx = 20 m、帯水層の底 −20 m・天端 −1 m、K = 1×10⁻² m/s、涵養 2000 mm/年、潮位 0 m)。縦は誇張し、帯水層の底は図の外。(a)(b) は模式図。',
        # 13. tide (salt_models.md)
        'td_title': '沿岸帯水層の潮汐応答: 振幅は内陸へ指数で減り、位相は距離に比例して遅れる',
        'td_sub': '一様な半無限の帯水層、鉛直な海岸、潮位 A sin ωt。地下水位は η = A exp(−kx) sin(ωt − kx)、k = √(ω / 2D)、D = T / S(Jacob 1950・Ferris 1951)',
        'td_a': '(a) 1 周期の 8 つの時刻の地下水位', 'td_b': '(b) 振幅の比', 'td_c': '(c) 位相の遅れ',
        'td_x': 'kx(海岸からの距離 × k)', 'td_ya': '地下水位 / 潮位の振幅 A', 'td_yb': '振幅 / A', 'td_yc': '位相の遅れ (rad)',
        'td_env': '包絡線 ±A exp(−kx)', 'td_hl': 'ωt = π/2(海岸が満潮)',
        'td_half': 'kx = 0.69 で半分', 'td_rad': '1 rad = 周期 / 2π',
        'td_n1': '振幅の対数と位相の遅れは、どちらも距離に比例し、傾きはどちらも k。観測井の振幅の比と時間の遅れから D を逆算できる(潮汐法)',
        'td_n2': '試算: D = 1 m²/s、M2 分潮(周期 12.42 時間)では 1/k = 119 m。振幅は 83 m 進むごとに半分になり、119 m 進むごとに 1.98 時間遅れる',
        'td_foot': '前提: 帯水層は一様で底は水平、振幅は飽和厚に比べて小さい(線形化)、海は鉛直な海岸の規定水頭。振幅が大きいと内陸の平均水位が上がり、砂浜の勾配や引き潮の浸出面があると応答が変わる。',
        # 14. wedge
        'we_title': '河口の塩水くさび: 川の流れと釣り合って止まった塩水',
        'we_sub': '幅と水深が一様で底の平らな川、潮汐なし。淡水は塩水の上を海へ流れ、塩水は止まっている(縦を誇張)',
        'we_a': '(a) 止まったくさびの釣り合い', 'we_b': '(b) 河口に残る淡水の厚さ', 'we_c': '(c) くさびの長さ',
        'we_river': '川(幅あたりの流量 q)', 'we_sea': '海', 'we_fresh': '淡水', 'we_salt': '塩水(止まっている)', 'we_mouth': '河口',
        'we_h1c': 'h1c', 'we_H': 'H', 'we_L': 'くさびの長さ L',
        'we_f1': '界面の摩擦と水面の勾配(下流へ)', 'we_f2': '界面の傾き(上流へ)',
        'we_q': '幅あたりの流量 q (m²/s)', 'we_yb': '厚さ (m)', 'we_yc': 'くさびの長さ (km)',
        'we_depth': '水深 H = 4 m', 'we_out': '塩水は\n押し出される',
        'we_n1': '河口では、2 層の流れが限界(合成フルード数 G² = 1)を通る。塩水が止まっていれば、河口の淡水の厚さは h1c = (q²/g′)^(1/3) で、沖の淡水の厚さによらない。h1c が水深を超える流れでは、塩水は川へ入れない。',
        'we_n2': 'くさびの長さは、界面の摩擦と水面の勾配で決まる。流量が 2 倍になると 5 分の 1 から数十分の 1 に縮み、界面の粗度 n_i が小さいほど長い。',
        'we_foot': 'g′ = ε g = 0.245 m/s²(海水と淡水)。(b)(c) は水深 4 m・河床の粗度 n = 0.025。潮汐が強く層の境が砕けて混ざる河口と、川底が海面より高くなる所の手前で止まるくさびには、そのままでは当てはまらない。',
    },
    'en': {
        'gh_title': 'Ghyben–Herzberg relation: the interface lies about 40 times deeper than the fresh head is high',
        'gh_sub': 'Island freshwater lens in cross-section (vertical exaggeration). Fresh water floats on salt water at a sharp interface.',
        'gh_sea': 'sea', 'gh_lens': 'freshwater lens', 'gh_salt': 'salt water', 'gh_sl': 'sea level', 'gh_rain': 'recharge by rain',
        'gh_hf': 'fresh head above sea level hf (small)', 'gh_z': 'depth of the interface\nbelow sea level ≈ 40 hf',
        'gh_why': 'Why 40 times',
        'gh_why_t': 'At the depth z of the interface, a column of fresh water (hf + z) balances a column of salt water (z):\n'
                    'ρf (hf + z) = ρs z  →  z = hf / ε\n'
                    'ε = (ρs − ρf) / ρf = 0.025 (sea 1025, fresh 1000 kg/m³), so z ≈ 40 hf',
        'gh_phi': 'Driving heads in the model',
        'gh_phi_t': 'fresh Φf = η (fresh-water head)\nsalt Φs = η + ε ζ (ζ: elevation of the interface)\n'
                    'At equilibrium Φs equals the sea value (1 + ε) η_sea everywhere and salt water does not move.',
        'gh_dup': 'Plane 2D (Dupuit approximation)',
        'gh_dup_t': 'Vertical flow is ignored; each point carries only the thicknesses of fresh and salt water. '
                    'The approximation holds for flow over distances well beyond the aquifer thickness (same idea as MODFLOW SWI2).',
        'gh_foot': 'Schematic. The interface is drawn 40 times deeper than the fresh head, so the mound of the water table is barely visible. Real interfaces have a transition zone of finite width from dispersion.',
        'co_title': 'Inside a cell: the totals h and hg are kept, and salt water is tracked as their lowest part',
        'co_sub': 'Left: a cell whose soil is not full.  Right: a cell whose soil is full and ponded (river, flooded area).',
        'co_a': 'soil not full', 'co_b': 'soil full and ponded',
        'co_z': 'ground z', 'co_base': 'aquifer base z − sd', 'co_eta': 'water table η', 'co_zeta': 'interface ζ',
        'co_unsat': 'unsaturated', 'co_fresh': 'fresh', 'co_saltz': 'salt zone', 'co_level': 'level z + h',
        'co_hss': 'salt layer hss', 'co_fw': 'fresh',
        'co_hg': 'hg / sy', 'co_hgs': 'hgs / sy', 'co_h': 'h',
        'co_r1': 'Totals (unchanged)',
        'co_r1_t': 'The depth h and the subsurface storage hg are moved by the shallow-water and groundwater computations, with the same equations as runs without salt.',
        'co_r2': 'Parts tracked by this module',
        'co_r2_t': 'The surface salt layer hss (output Hss) and the subsurface salt zone hgs (output Hgs). Both lie at the bottom of the totals and never exceed them.',
        'co_r3': 'Elevations and heads',
        'co_r3_t': 'interface ζ = z − sd + hgs / sy\nwater table η = z − sd + hg / sy (+ h when the soil is full)\n'
                   'fresh head Φf = η, salt head Φs = η + ε ζ',
        'co_foot': 'hg and hgs are column-equivalent depths (saturated thickness × specific yield sy). sd is the soil thickness.',
        'sf_title': 'Surface salt layer: the part carried by the flow and the part creeping along the bottom',
        'sf_sub': 'The salt layer hss at the bottom of the depth h is tracked. The momentum equations of the shallow-water flow are unchanged.',
        'sf_a': 'Carried by the flow', 'sf_b': 'Creeping along the bottom', 'sf_c': 'Sill and room on the receiving side',
        'sf_a_t': 'salt through an edge = discharge × upwind hss/h × α\nα = salt_alpha (1 = in proportion to concentration; the bottom layer follows the flow less, calibrate in 0.5–1)',
        'sf_b_t': 'A tilted interface makes the salt creep downhill, and as much fresh water returns the other way (the depth does not change).\nDriven by the difference of Φs = (z + h) + ε (z + hss), slowed by the interface roughness salt_ni, capped at the two-layer limit (G² = 1)',
        'sf_c_t': 'Only salt above the sill (the higher ground of the two sides, or the crest of a levee or seawall) crosses. '
                  'The receiving cell takes no more than its room (depth − salt layer).',
        'sf_q': 'discharge q', 'sf_sill': 'sill', 'sf_free': 'room',
        'sf_foot': 'Internal bores, breaking and mixing at the interface (brackish water) are not represented. The length of a wedge depends on salt_ni and salt_alpha, so calibrate against observations.',
        'gw_title': 'Subsurface salt zone: a buoyancy term added to the total flow',
        'gw_sub': 'Three cells of a coastal aquifer (land → sea). Fresh water flows to the sea; salt water is pushed landward by the tilt of the interface.',
        'gw_land': 'land', 'gw_sea': 'sea',
        'gw_tot': 'total flow (the lateral flow of the groundwater chapter, driven by differences of the fresh head η)',
        'gw_qb': 'buoyancy term qb (pushes salt water by the tilt of the interface ζ; added by this module)',
        'gw_eq': 'Two-zone equations (as in SWI2)',
        'gw_eq_t': 'fresh q_f = −K b_f ∇Φf, salt q_s = −K b_s ∇Φs\n'
                   'total q_f + q_s = −K b ∇η − K b_s ε ∇ζ\n'
                   '= lateral flow of the groundwater chapter + buoyancy term qb',
        'gw_n1': 'Evaluated on the same state',
        'gw_n1_t': 'The heads of the salt zone use the state just before the lateral flow of layer 1 (a copy). If they disagreed with the total, salt water would vanish at seepage faces.',
        'gw_n2': 'Water leaving a cell has the composition of the upwind cell',
        'gw_n2_t': 'When the total and the salt flow the same way, a cell that is entirely salt releases only salt water. This is the source of a first-order error that slightly overestimates the passing thickness of fresh water and makes the gradient of the discharge potential of freshwater lenses gentler.',
        'gw_foot': 'K: lateral hydraulic conductivity (gw_ksh_mmh), b: saturated thickness, b_f and b_s: fresh and salt thicknesses. The river-bed exchange capacity and diagonal passage widths are the same as for the total.',
        'sb_title': 'Subsurface sea boundary: salt water both ways, fresh water only out to the sea',
        'sb_sub': 'Cells of the sea mask (entirely salt, level = tide) are the prescribed head for the landward aquifer.',
        'sb_land': 'land cell', 'sb_sea': 'sea cell', 'sb_tide': 'tide η_sea',
        'sb_phl': 'Φs = η + ε ζ', 'sb_phs': 'Φs = (1 + ε) η_sea',
        'sb_salt': 'salt: both ways by the Φs difference', 'sb_fresh': 'fresh: to the sea when η > η_sea',
        'sb_n1': 'Thickness passed', 'sb_n1_t': 'The mean of the layer thicknesses of the two sides, capped by the upwind side. For fresh water, the mean of the landward fresh thickness and 0 on the sea side (= half), which matches the Dupuit–Ghyben–Herzberg solution.',
        'sb_n2': 'No overshoot', 'sb_n2_t': 'The exchange in one step is capped by the amount that equalizes the heads, the room on the receiving side and the stock on the sending side.',
        'sb_n3': 'Ponded coastal cells', 'sb_n3_t': 'A cell whose soil is full (e.g. with seepage) uses the same copied head as the lateral flow of the salt zone, plus the weight of the salt layer of the ponded water.',
        'sb_foot': 'Sea cells are always entirely salt and carry no upper layer of river water spreading offshore. At an estuary this difference keeps a little salt water entering under the boundary.',
        'ex_title': 'Surface–subsurface exchange (f_salt_exch): splitting the water into fresh and salt',
        'ex_sub': 'The groundwater computation sets the amount of water and this module sets the split. Infiltrated salt moves to the aquifer bottom at once, called immediate replacement.',
        'ex_1': 'f_salt_exch = 1 (default)', 'ex_2': 'f_salt_exch = 2', 'ex_0': 'f_salt_exch = 0',
        'ex_in': 'infiltration', 'ex_out': 'seepage',
        'ex_1_in': 'salt at the bottom first', 'ex_1_out': 'fresh at the top first',
        'ex_2_in': 'salt at the bottom first', 'ex_2_out': 'mixed in the salt fraction hgs/hg',
        'ex_0_in': 'counted as fresh', 'ex_0_out': 'counted as fresh',
        'ex_1_tag': 'salinization below the bed: upper side', 'ex_2_tag': 'lower-side sensitivity case', 'ex_0_tag': 'comparison without salinization via the river',
        'ex_0_note': 'salt beyond the total is lost and counted in lost_surf_m3 and lost_gw_m3 of the ledger',
        'ex_foot': 'In reality part of the infiltrated salt returns before it sinks. Computing both 1 and 2 shows the size of salinization via the river as a range.',
        'ld_title': 'The weight of the salt layer of ponded water is added to the groundwater head',
        'ld_sub': 'Where the soil is full and ponded, the pressure at the bottom of the ponded water pushes on the groundwater; a salt layer makes it heavier than fresh water would.',
        'ld_p': 'Pressure at the bottom of the ponded water', 'ld_p_t': 'ρf g (h − hss) + ρs g hss = ρf g (h + ε hss)',
        'ld_head': 'as a fresh-water head:  z + h + ε hss',
        'ld_ex': 'Example: a 3 m salt layer of seawater → the head is 0.075 m higher',
        'ld_fr': 'fresh', 'ld_salt': 'salt layer', 'ld_pres': 'pressure', 'ld_depth': 'depth',
        'ld_cell1': 'ponded cell with a salt layer', 'ld_cell2': 'dry land cell',
        'ld_flow': 'ε hss enters the difference of the groundwater heads',
        'ld_n1': 'The same value is used by the total lateral flow, the subsurface salt zone and the sea boundary',
        'ld_n2': 'Not added to vertical infiltration (Green-Ampt does not include the ponded depth itself in the capacity)',
        'ld_n3': 'Not added in runs without the subsurface salt zone (f_salt_gw = 0)',
        'ld_foot': 'Where the aquifer is entirely salt, Φs = η + ε (z + hss), the same form as the driving head of the surface gravity current. The sea cell (1 + ε) η_sea is the case hss = h.',
        'st_title': 'Transfer by structures (f_salt_struct): salt water carried by pumps, culverts and diversions',
        'st_sub': 'How much of the water taken from the intake cell is carried as salt water',
        'st_0': 'f_salt_struct = 0 (default)', 'st_1': 'f_salt_struct = 1', 'st_2': 'f_salt_struct = 2',
        'st_0_t': 'Not carried. The water taken is treated as fresh and the salt stays at the intake; salt left above the water depth is lost and counted in lost_surf_m3.',
        'st_1_t': 'Bottom first. The intake is taken to be at the bottom of the channel (pumping stations, sluices). Consistent with the sharp interface that puts salt at the bottom.',
        'st_2_t': 'By mixing ratio. Only the fraction hss/h of the water taken is salt (sensitivity case for mixed intake).',
        'st_out': 'outlet', 'st_pump': 'pump',
        'st_foot': 'Salt carried by structures without an outlet and by sinks leaves the domain (out_struct_m3). Pumps drawing from storage ponds or the conduit layer carry no salt.',
        'li_title': 'Real phenomena and how this model differs',
        'li_sub': 'Left: reality.  Right: the model. Each is a simplification for representing salt in plane 2D with a sharp interface.',
        'li_a': 'Transition zone and fingering', 'li_a_r': 'a transition zone of finite width from dispersion; dense salt sinks in fingers',
        'li_a_m': 'a sharp interface; infiltrated salt goes to the aquifer bottom at once',
        'li_b': 'Vertical flow', 'li_b_r': 'the salt surface rises under a pumping well, called upconing',
        'li_b_m': 'no vertical flow; each point has only thicknesses, the Dupuit approximation',
        'li_c': 'Mixing of the layers', 'li_c_r': 'at an estuary the layers mix at the interface into brackish water',
        'li_c_m': 'the fresh and salt layers never mix',
        'li_d': 'Error from the grid', 'li_d_r': 'freshwater lens of a circular island (exact solution)',
        'li_d_m': 'gradient 2.75 % gentler at 11 cells per radius, 5.76 % at 5.5; centre 1.1 % higher (effective coast offshore)',
        'li_real': 'reality', 'li_model': 'model',
        'li_foot': 'Also not represented: the viscosity of seawater (about 1.075 times that of fresh water) and concentration of salt by evaporation (follow concentrations in the chapter on water quality).',
        'us_title': 'Uses and combinations of settings',
        'us_sub': 'Choose the phenomena with the combination of f_salt_surf (surface salt layer) and f_salt_gw (subsurface salt zone)',
        'us_a': 'Seawater intrusion, freshwater lenses', 'us_a_k': 'f_salt_surf = 0, f_salt_gw = 1\n+ recharge (rain and Green-Ampt)\n+ lateral flow f_gwlateral = 1',
        'us_b': 'Salt wedge in an estuary', 'us_b_k': 'f_salt_surf = 1, f_salt_gw = 0\n+ tide fn_tide, river inflow; calibrate salt_ni, salt_alpha',
        'us_c': 'Where run-up or flood seawater goes', 'us_c_k': 'f_salt_surf = 1\nf_salt_gw = 1 if it also\nenters the ground\nf_salt_struct = 1 if pumping\nstations drain it',
        'us_d': 'Ground salinized from beds and flooded land', 'us_d_k': 'f_salt_surf = 1, f_salt_gw = 1\nf_salt_exch = 1 (also 2 for the range)',
        'us_ex_a': 'example freshlens_island, test freshlens', 'us_ex_b': 'example estuary_barrage (no check of the position)',
        'us_ex_c': 'example coastal_salinity_recovery', 'us_ex_d': 'example estuary_barrage, test salt',
        'us_foot': 'The sea mask fn_sw and the tide fn_tide make the sea a salt-water boundary in every use.',
        'lg_title': 'Salt ledger salt.csv: volumes of surface and subsurface salt water and cumulative exchanges',
        'lg_sub': 'One row every dt_recrd, in m³. Sea cells are not counted.',
        'lg_surf': 'surface salt layer\nvol_surf_m3', 'lg_gw': 'subsurface salt\nvol_gw_m3',
        'lg_sea': 'sea', 'lg_edge': 'open edges', 'lg_stage': 'stage cells', 'lg_struct': 'structures, sinks (out of domain)',
        'lg_lost': 'lost by consistency clamps', 'lg_well': 'wells',
        'lg_eq1': 'surface = initial + in_sea − out_sea + in_edge − out_edge − out_stage − infil + seep − out_struct − lost_surf',
        'lg_eq2': 'subsurface = initial + infil − seep + gvadj + in_sea_gw − out_sea_gw − out_pump − lost_gw',
        'lg_foot': 'The cumulative columns restart from 0 on a restart. gvadj_m3 is the conversion difference of surface–subsurface transfers (0 within rounding).',
        # 12. sill (salt.md)
        'si_title': 'Cutoff walls (f_salt_sill): a wall is a cell whose aquifer base is raised to the crest',
        'si_sub': 'Set the soil depth fn_sd of the wall cells to "ground − crest". No water passes below the crest; water above the crest crosses the wall.',
        'si_a': '(a) Seawater-intrusion barrier',
        'si_a_t': 'The crest is above the salt wedge (near sea level): the wall stops salt water in the lower aquifer and lets the fresh water above overflow. Salt water already below the crest stays landward.',
        'si_b': '(b) Storage dam',
        'si_b_t': 'The crest is near the ground surface: the landward water table rises to the crest and the water is stored.',
        'si_sea': 'sea', 'si_wall': 'cutoff wall', 'si_crest': 'crest', 'si_fresh': 'fresh', 'si_salt': 'salt',
        'si_left': 'remaining salt water', 'si_store': 'stored fresh water',
        'si_c': '(c) f_salt_sill = 1: salt below the crest stays',
        'si_d': '(d) f_salt_sill = 0 (default): it crosses until Φs is equal',
        'si_x': 'distance from the coast (m)', 'si_y': 'elevation (m)',
        'si_c_lab': 'stops at crest +0.001 m', 'si_d_lab': '0.93 m below the crest',
        'si_c1': 'The salt top next to the wall stops at crest +0.001 m (the dry threshold).',
        'si_c2': 'Landward salt water rests with a uniform Φs = η + εζ; its top is higher nearer the wall (40 times the difference in fresh-water head).',
        'si_c3': 'Water table by the wall +0.119 m; 88.3 % of the initial landward salt remains.',
        'si_d1': 'The salt top next to the wall falls to 0.93 m below the crest.',
        'si_d2': 'Water entering the wall keeps the composition of the landward cell, so salt below the crest also crosses until Φs is equal on both sides.',
        'si_d3': 'Water table by the wall +0.140 m (the buoyancy term differs); 85.3 % of the initial landward salt remains.',
        'si_lg_fresh': 'fresh water', 'si_lg_salt': 'salt water', 'si_lg_wall': 'cutoff wall (raised base)',
        'si_lg_eta': 'water table η', 'si_lg_zeta': 'top of salt water ζ', 'si_lg_init': 'initial top of salt water (sea level)',
        'si_foot': '(c)(d): the middle column of test/gwsill after 1.5 years (Δx = 20 m, aquifer base −20 m, crest −1 m, K = 1×10⁻² m/s, recharge 2000 mm/yr, tide 0 m). Vertical scale exaggerated; the aquifer base is below the frame. (a)(b) are schematic.',
        # 13. tide (salt_models.md)
        'td_title': 'Tidal response of a coastal aquifer: the amplitude decays and the phase lags with distance',
        'td_sub': 'Uniform semi-infinite aquifer, vertical coast, tide A sin ωt: η = A exp(−kx) sin(ωt − kx), k = √(ω / 2D), D = T / S (Jacob 1950, Ferris 1951)',
        'td_a': '(a) Water table at 8 times in a cycle', 'td_b': '(b) Amplitude ratio', 'td_c': '(c) Phase lag',
        'td_x': 'kx (distance from the coast × k)', 'td_ya': 'water table / tidal amplitude A', 'td_yb': 'amplitude / A', 'td_yc': 'phase lag (rad)',
        'td_env': 'envelope ±A exp(−kx)', 'td_hl': 'ωt = π/2 (high tide at the coast)',
        'td_half': 'half at kx = 0.69', 'td_rad': '1 rad = period / 2π',
        'td_n1': 'The logarithm of the amplitude and the phase lag are both proportional to distance, with the same slope k. D can be back-calculated from the amplitude ratio and the time lag at an observation well (the tidal method).',
        'td_n2': 'Estimate: with D = 1 m²/s and the M2 tide (period 12.42 h), 1/k = 119 m. The amplitude halves every 83 m and the tide arrives 1.98 h later every 119 m.',
        'td_foot': 'Assumptions: a uniform aquifer with a horizontal base, an amplitude small against the saturated thickness (linearised), and the sea as a prescribed head at a vertical coast. A large amplitude raises the mean water table inland, and a sloping beach or a seepage face at low tide changes the response.',
        # 14. wedge
        'we_title': 'Salt wedge in a river mouth: salt water arrested by the river flow',
        'we_sub': 'Uniform width and depth, flat bed, no tide: fresh water flows to the sea over salt water at rest (vertical scale exaggerated).',
        'we_a': '(a) Balance of an arrested wedge', 'we_b': '(b) Fresh water left at the mouth', 'we_c': '(c) Length of the wedge',
        'we_river': 'river (discharge q per unit width)', 'we_sea': 'sea', 'we_fresh': 'fresh water', 'we_salt': 'salt water (at rest)', 'we_mouth': 'mouth',
        'we_h1c': 'h1c', 'we_H': 'H', 'we_L': 'wedge length L',
        'we_f1': 'interface friction and surface slope (seaward)', 'we_f2': 'slope of the interface (upstream)',
        'we_q': 'discharge per unit width q (m²/s)', 'we_yb': 'thickness (m)', 'we_yc': 'wedge length (km)',
        'we_depth': 'depth H = 4 m', 'we_out': 'salt water\npushed out',
        'we_n1': 'At the mouth the two-layer flow passes through its critical state (composite Froude number G² = 1). With the salt water at rest, the fresh water left there is h1c = (q²/g′)^(1/3) thick, whatever its thickness offshore. Where h1c would exceed the depth, the salt water cannot enter the river.',
        'we_n2': 'The length is set by the interface friction and the surface slope. Doubling the discharge shortens the wedge to between a fifth and a few hundredths of its length, and a smaller interface roughness n_i makes it longer.',
        'we_foot': 'g′ = ε g = 0.245 m/s² (seawater and fresh water). (b) and (c): depth 4 m, bed roughness n = 0.025. Not directly applicable to mouths where a strong tide breaks up the interface and mixes the layers, nor to wedges stopped where the bed rises towards sea level.',
    },
}


# ---------------------------------------------------------------- helpers
def title(ax, t, sub=None):
    text(ax, 48, 34, t, 14, weight='bold')
    if sub:
        block(ax, 48, 76, sub, W - 96, size=10, color=MUTED)


def foot(ax, y, s):
    block(ax, 48, y, s, W - 96, size=9, color=MUTED)


def poly(ax, pts, fc, ec='none', lw=1.0, z=2):
    ax.add_patch(Polygon(pts, closed=True, fc=fc, ec=ec, lw=lw, zorder=z))


def box(ax, x, y, w, h, fc, ec='none', lw=1.0, z=2):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw, zorder=z))


def rbox(ax, x, y, w, h, fc='#f7f6f3', ec=RULE, lw=1.0, z=1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=10', fc=fc, ec=ec, lw=lw, zorder=z))


def bottom(ax, artist):
    """Data y (pixels, growing downward) of the lower edge of a drawn text."""
    r = ax.figure.canvas.get_renderer()
    bb = artist.get_window_extent(r)
    inv = ax.transData.inverted()
    return max(inv.transform((bb.x0, bb.y0))[1], inv.transform((bb.x0, bb.y1))[1])


def note(ax, x, y, head, body, width, color=INK, size=9.2):
    """Bold head and wrapped body; returns the y just below the body."""
    text(ax, x, y, head, 10.5, weight='bold', color=color)
    return bottom(ax, block(ax, x, y + 26, body, width, size=size))


def notes(ax, x, y, items, width, gap=24, size=9.2):
    for head, body in items:
        y = note(ax, x, y, head, body, width, size=size) + gap
    return y


def lines(ax, x, y, items, width, gap=8, size=9.4, color=INK, bullet=False):
    """Stack wrapped paragraphs (optionally bulleted); returns the y below the last."""
    for s_ in items:
        if bullet:
            text(ax, x, y, '・', size)
            y = bottom(ax, block(ax, x + 18, y, s_, width - 18, size=size, color=color)) + gap
        else:
            y = bottom(ax, block(ax, x, y, s_, width, size=size, color=color)) + gap
    return y


def dim(ax, x, y0, y1, label, color=ORANGE, side='right', size=9.5):
    arrow(ax, [(x, (y0 + y1) / 2), (x, y0)], color, 1.2, size=8)
    arrow(ax, [(x, (y0 + y1) / 2), (x, y1)], color, 1.2, size=8)
    if side == 'right':
        text(ax, x + 8, (y0 + y1) / 2, label, size, color=color, va='center')
    else:
        text(ax, x - 8, (y0 + y1) / 2, label, size, color=color, va='center', ha='right')


# ---------------------------------------------------------------- 1. Ghyben–Herzberg
def build_gh(lang):
    t = T[lang]
    fig, ax = canvas(820, W)
    title(ax, t['gh_title'], t['gh_sub'])
    import numpy as np
    x0, x1, xc, R = 150, 790, 470, 320
    ys = 250                       # sea level (px)
    hmax = 9                       # fresh head at the centre (px), drawn 40x for the interface
    xs = np.linspace(x0, x1, 161)
    hf = hmax * np.clip(1 - ((xs - xc) / R) ** 2, 0, None)
    wt = ys - hf                   # water table
    zi = ys + 40 * hf              # interface
    gtop = ys - 52 * np.clip(1 - ((xs - xc) / R) ** 2, 0, None) ** 0.6
    # salt water (sea and saline aquifer) below sea level across the panel
    box(ax, 60, ys, 840, 700 - ys, SALT, z=1)
    # island ground above sea level
    poly(ax, list(zip(xs, gtop)) + list(zip(xs[::-1], np.full_like(xs, ys))), SOILC, z=3)
    line(ax, list(zip(xs, gtop)), GLINE, 1.3, z=5)
    # freshwater lens
    poly(ax, list(zip(xs, wt)) + list(zip(xs[::-1], zi[::-1])), FRESH, z=4)
    line(ax, list(zip(xs, zi)), SALT_D, 1.6, z=6)
    line(ax, list(zip(xs, wt)), BLUE, 1.3, z=6)
    line(ax, [(60, ys), (900, ys)], BLUE, 1.0, ls=(0, (6, 4)), z=5)
    text(ax, 66, ys - 8, t['gh_sl'], 9.5, color=BLUE, va='bottom')
    text(ax, 95, 330, t['gh_sea'], 12, color='white', weight='bold')
    text(ax, 820, 330, t['gh_sea'], 12, color='white', weight='bold')
    text(ax, xc + 120, 330, t['gh_lens'], 12, color=SALT_D, ha='center', weight='bold')
    text(ax, xc, 650, t['gh_salt'], 12, color='white', ha='center', weight='bold')
    for xr in (330, 420, 520, 610):
        arrow(ax, [(xr, 150), (xr, 190)], BLUE, 1.4, size=9)
    text(ax, xc, 140, t['gh_rain'], 10, color=BLUE, ha='center', va='bottom')
    # the small fresh head: a leader to a label above the island; the deep interface: a dimension in the lens
    xh = xc + 140
    line(ax, [(xh, ys - 4), (660, 130)], ORANGE, 0.9, z=8)
    text(ax, 664, 124, t['gh_hf'], 9.5, color=ORANGE, va='bottom')
    xd = xc - 70
    zd = ys + 40 * hmax * (1 - (70 / R) ** 2)
    arrow(ax, [(xd, (ys + zd) / 2), (xd, ys + 2)], ORANGE, 1.3, size=8)
    arrow(ax, [(xd, (ys + zd) / 2), (xd, zd - 2)], ORANGE, 1.3, size=8)
    block(ax, xd + 10, ys + 150, t['gh_z'], 230, size=9.5, color=ORANGE)
    # right column: explanation
    rx, rw = 940, 515
    notes(ax, rx, 150, [(t['gh_why'], t['gh_why_t']), (t['gh_phi'], t['gh_phi_t']),
                         (t['gh_dup'], t['gh_dup_t'])], rw, gap=34)
    foot(ax, 740, t['gh_foot'])
    return fig


# ---------------------------------------------------------------- 2. column
def column(ax, x, w, z, base, eta, zeta, t, ponded=False, level=None, ss=None):
    """One soil column. y grows downward (pixels)."""
    box(ax, x, z, w, base - z, SOIL_U, GLINE, 1.0, z=2)
    box(ax, x, eta, w, zeta - eta, FRESH, z=3)
    box(ax, x, zeta, w, base - zeta, SALT, z=3)
    line(ax, [(x, eta), (x + w, eta)], BLUE, 1.4, z=5)
    line(ax, [(x, zeta), (x + w, zeta)], SALT_D, 1.8, z=5)
    line(ax, [(x - 30, base), (x + w + 30, base)], MUTED, 1.2, z=5)
    line(ax, [(x - 30, z), (x + w + 30, z)], GLINE, 1.6, z=6)
    if ponded:
        box(ax, x, level, w, ss - level, FRESH, BLUE, 1.0, z=3)
        box(ax, x, ss, w, z - ss, SALT, z=3)
        line(ax, [(x, ss), (x + w, ss)], SALT_D, 1.6, z=5)
    text(ax, x + w / 2, (zeta + base) / 2, t['co_saltz'], 10, color='white', ha='center', va='center', weight='bold')
    text(ax, x + w / 2, (eta + zeta) / 2, t['co_fresh'], 10, color=SALT_D, ha='center', va='center')


def build_column(lang):
    t = T[lang]
    fig, ax = canvas(840, W)
    title(ax, t['co_title'], t['co_sub'])
    base = 700
    # A: soil not full
    xa, wa = 220, 180
    za, ea, qa = 250, 400, 560
    column(ax, xa, wa, za, base, ea, qa, t)
    text(ax, xa + wa / 2, (za + ea) / 2, t['co_unsat'], 10, color=MUTED, ha='center', va='center')
    text(ax, xa + wa / 2, 128, t['co_a'], 11.5, ha='center', weight='bold')
    for y, s, c in ((za, t['co_z'], GLINE), (ea, t['co_eta'], BLUE), (qa, t['co_zeta'], SALT_D), (base, t['co_base'], MUTED)):
        text(ax, xa - 40, y, s, 9.5, color=c, ha='right', va='center')
    dim(ax, xa + wa + 22, ea, base, t['co_hg'], ORANGE, 'right', 9.3)
    dim(ax, xa + wa + 90, qa, base, t['co_hgs'], ORANGE, 'right', 9.3)
    # B: full and ponded
    xb, wb = 700, 180
    zb, lvl, ssb, qb = 360, 200, 300, 540
    column(ax, xb, wb, zb, base, zb, qb, t, ponded=True, level=lvl, ss=ssb)
    text(ax, xb + wb / 2, 128, t['co_b'], 11.5, ha='center', weight='bold')
    text(ax, xb + wb / 2, (lvl + ssb) / 2, t['co_fw'], 10, color=SALT_D, ha='center', va='center')
    text(ax, xb + wb / 2, (ssb + zb) / 2, t['co_hss'], 10, color='white', ha='center', va='center', weight='bold')
    for y, s, c in ((lvl, t['co_level'], BLUE), (zb, t['co_z'], GLINE), (qb, t['co_zeta'], SALT_D)):
        text(ax, xb - 40, y, s, 9.5, color=c, ha='right', va='center')
    line(ax, [(xa - 30, base), (xb + wb + 30, base)], MUTED, 1.2, z=5)
    dim(ax, xb + wb + 22, lvl, zb, t['co_h'], ORANGE, 'right', 9.3)
    dim(ax, xb + wb + 22, qb, base, t['co_hgs'], ORANGE, 'right', 9.3)
    # right: explanation
    rx, rw = 1030, 425
    notes(ax, rx, 160, [(t['co_r1'], t['co_r1_t']), (t['co_r2'], t['co_r2_t']),
                         (t['co_r3'], t['co_r3_t'])], rw, gap=40)
    foot(ax, 770, t['co_foot'])
    return fig


# ---------------------------------------------------------------- 3. surface layer
def build_surface(lang):
    t = T[lang]
    pad = 80 if lang == 'en' else 28
    fig, ax = canvas(660 + pad + (30 if lang == 'en' else 0), W)
    title(ax, t['sf_title'], t['sf_sub'])
    pw = 440
    xs = [48, 48 + pw + 32, 48 + 2 * (pw + 32)]
    heads = [t['sf_a'], t['sf_b'], t['sf_c']]
    for x, h in zip(xs, heads):
        rbox(ax, x, 120, pw, 480 + pad)
        text(ax, x + 20, 138, h, 11.5, weight='bold')
    gy = 430                                   # bed
    # A: advection over two cells
    x = xs[0] + 40
    for i, (hs, hfrac) in enumerate(((95, 1), (55, 1))):
        cx = x + i * 180
        box(ax, cx, 250, 180, gy - 250, FRESH, z=2)
        box(ax, cx, gy - hs, 180, hs, SALT, z=3)
        line(ax, [(cx, gy - hs), (cx + 180, gy - hs)], SALT_D, 1.4, z=4)
    line(ax, [(x, 250), (x + 360, 250)], BLUE, 1.3, z=5)
    line(ax, [(x, gy), (x + 360, gy)], GLINE, 2.0, z=5)
    line(ax, [(x + 180, 240), (x + 180, gy)], RULE, 1.0, ls=(0, (4, 4)), z=4)
    arrow(ax, [(x + 120, 300), (x + 250, 300)], BLUE, 2.2, size=12)
    text(ax, x + 185, 290, t['sf_q'], 9.5, color=BLUE, ha='center', va='bottom')
    arrow(ax, [(x + 120, gy - 40), (x + 250, gy - 30)], ORANGE, 2.0, size=11)
    block(ax, xs[0] + 20, 470, t['sf_a_t'], pw - 40, size=9.2)
    # B: gravity current, flat surface, tilted interface
    x = xs[1] + 40
    box(ax, x, 250, 360, gy - 250, FRESH, z=2)
    poly(ax, [(x, gy - 120), (x + 360, gy - 40), (x + 360, gy), (x, gy)], SALT, z=3)
    line(ax, [(x, gy - 120), (x + 360, gy - 40)], SALT_D, 1.6, z=4)
    line(ax, [(x, 250), (x + 360, 250)], BLUE, 1.3, z=5)
    line(ax, [(x, gy), (x + 360, gy)], GLINE, 2.0, z=5)
    arrow(ax, [(x + 60, gy - 22), (x + 320, gy - 14)], ORANGE, 2.2, size=12)
    arrow(ax, [(x + 320, gy - 134), (x + 130, gy - 140)], BLUE, 2.2, size=12)
    block(ax, xs[1] + 20, 470, t['sf_b_t'], pw - 40, size=9.2)
    # C: sill
    x = xs[2] + 40
    sill = gy - 70
    box(ax, x, 250, 360, gy - 250, FRESH, z=2)
    poly(ax, [(x + 160, gy), (x + 175, sill), (x + 195, sill), (x + 210, gy)], SOILC, GLINE, 1.2, z=6)
    box(ax, x, gy - 130, 165, 130, SALT, z=3)
    box(ax, x + 205, gy - 30, 155, 30, SALT, z=3)
    line(ax, [(x, gy - 130), (x + 168, gy - 130)], SALT_D, 1.5, z=4)
    line(ax, [(x, 250), (x + 360, 250)], BLUE, 1.3, z=5)
    line(ax, [(x, gy), (x + 360, gy)], GLINE, 2.0, z=5)
    line(ax, [(x + 100, sill), (x + 260, sill)], MUTED, 1.0, ls=(0, (4, 3)), z=7)
    line(ax, [(x + 260, sill), (x + 300, sill)], MUTED, 1.0, ls=(0, (4, 3)), z=7)
    text(ax, x + 304, sill, t['sf_sill'], 9, color=MUTED, va='center')
    arrow(ax, [(x + 120, gy - 100), (x + 270, gy - 50)], ORANGE, 2.0, size=11)
    dim(ax, x + 345, 250, gy - 30, t['sf_free'], GREEN, 'left', 9)
    block(ax, xs[2] + 20, 470, t['sf_c_t'], pw - 40, size=9.2)
    foot(ax, 618 + pad, t['sf_foot'])
    return fig


# ---------------------------------------------------------------- 4. subsurface flow
def build_gwflow(lang):
    t = T[lang]
    fig, ax = canvas(860, W)
    title(ax, t['gw_title'], t['gw_sub'])
    base = 600
    xs = [90, 290, 490]
    w = 200
    etas = [250, 285, 320]
    zetas = [520, 430, 340]
    for i, x in enumerate(xs):
        box(ax, x, 200, w, base - 200, SOIL_U, GLINE, 1.0, z=1)
        box(ax, x, etas[i], w, zetas[i] - etas[i], FRESH, z=2)
        box(ax, x, zetas[i], w, base - zetas[i], SALT, z=2)
        line(ax, [(x, etas[i]), (x + w, etas[i])], BLUE, 1.4, z=4)
        line(ax, [(x, zetas[i]), (x + w, zetas[i])], SALT_D, 1.8, z=4)
    line(ax, [(xs[0], base), (xs[-1] + w, base)], MUTED, 1.2, z=4)
    text(ax, xs[0], 185, t['gw_land'], 10, color=MUTED, va='bottom')
    text(ax, xs[-1] + w, 185, t['gw_sea'] + ' →', 10, color=MUTED, ha='right', va='bottom')
    arrow(ax, [(150, 300), (610, 330)], BLUE, 2.6, size=13)
    arrow(ax, [(640, 560), (170, 575)], ORANGE, 2.6, size=13)
    y = lines(ax, 90, 630, [t['gw_tot']], 640, size=9.6, color=BLUE)
    lines(ax, 90, y + 4, [t['gw_qb']], 640, size=9.6, color=ORANGE)
    rx, rw = 780, 675
    rbox(ax, rx - 16, 150, rw + 26, 150)
    note(ax, rx, 165, t['gw_eq'], t['gw_eq_t'], rw)
    notes(ax, rx, 340, [(t['gw_n1'], t['gw_n1_t']), (t['gw_n2'], t['gw_n2_t'])], rw, gap=30)
    foot(ax, 780, t['gw_foot'])
    return fig


# ---------------------------------------------------------------- 5. sea boundary
def build_seabc(lang):
    t = T[lang]
    fig, ax = canvas(860, W)
    title(ax, t['sb_title'], t['sb_sub'])
    base, top = 640, 220
    xl, xm, xr = 90, 400, 700        # land cell [xl, xm], sea cell [xm, xr]
    eta, zeta, tide = 280, 470, 300
    # land cell
    box(ax, xl, top, xm - xl, base - top, SOIL_U, GLINE, 1.0, z=1)
    box(ax, xl, eta, xm - xl, zeta - eta, FRESH, z=2)
    box(ax, xl, zeta, xm - xl, base - zeta, SALT, z=2)
    line(ax, [(xl, eta), (xm, eta)], BLUE, 1.5, z=4)
    line(ax, [(xl, zeta), (xm, zeta)], SALT_D, 1.8, z=4)
    # sea cell: whole column salt up to the tide level
    box(ax, xm, tide, xr - xm, base - tide, SALT, z=2)
    line(ax, [(xm, tide), (xr, tide)], BLUE, 1.5, z=4)
    line(ax, [(xm, top), (xm, base)], INK, 1.2, z=5)
    line(ax, [(xl, base), (xr, base)], MUTED, 1.2, z=4)
    text(ax, (xl + xm) / 2, top - 10, t['sb_land'], 11, ha='center', va='bottom', weight='bold')
    text(ax, (xm + xr) / 2, top - 10, t['sb_sea'], 11, ha='center', va='bottom', weight='bold')
    text(ax, xr - 10, tide + 8, t['sb_tide'], 9.5, color='white', ha='right')
    text(ax, (xl + xm) / 2, base + 14, t['sb_phl'], 10, ha='center', color=SALT_D)
    text(ax, (xm + xr) / 2, base + 14, t['sb_phs'], 10, ha='center', color=SALT_D)
    # arrows: fresh out only, salt both ways
    arrow(ax, [(xm - 150, eta + 80), (xm + 120, eta + 80)], BLUE, 2.4, size=12)
    block(ax, xl + 14, eta + 14, t['sb_fresh'], xm - xl - 28, size=9.5, color=SALT_D)
    arrow(ax, [(xm - 150, 560), (xm + 120, 560)], ORANGE, 2.2, size=11)
    arrow(ax, [(xm + 120, 600), (xm - 150, 600)], ORANGE, 2.2, size=11)
    block(ax, xl + 14, zeta + 14, t['sb_salt'], xm - xl - 28, size=9.5, color='white')
    rx, rw = 800, 655
    notes(ax, rx, 170, [(t['sb_n1'], t['sb_n1_t']), (t['sb_n2'], t['sb_n2_t']),
                         (t['sb_n3'], t['sb_n3_t'])], rw, gap=34)
    foot(ax, 770, t['sb_foot'])
    return fig


# ---------------------------------------------------------------- 6. exchange
def exch_panel(ax, x, w, t, kind):
    top, gz, base = 220, 360, 640
    lvl, ss = 230, 310
    box(ax, x, lvl, w, ss - lvl, FRESH, z=2)
    box(ax, x, ss, w, gz - ss, SALT, z=2)
    box(ax, x, gz, w, 480 - gz, FRESH, z=2)
    box(ax, x, 480, w, base - 480, SALT, z=2)
    line(ax, [(x, gz), (x + w, gz)], GLINE, 2.0, z=5)
    line(ax, [(x, lvl), (x + w, lvl)], BLUE, 1.3, z=5)
    line(ax, [(x, ss), (x + w, ss)], SALT_D, 1.3, z=5)
    line(ax, [(x, 480), (x + w, 480)], SALT_D, 1.6, z=5)
    line(ax, [(x, base), (x + w, base)], MUTED, 1.2, z=5)
    xi, xo = x + w * 0.3, x + w * 0.72
    if kind == 0:
        ci, co = BLUE, BLUE
    else:
        ci, co = ORANGE, (BLUE if kind == 1 else PURPLE)
    if kind == 0:
        arrow(ax, [(xi, ss - 10), (xi, 420)], ci, 2.4, size=12)
    else:
        arrow(ax, [(xi, ss + 20), (xi, base - 30)], ci, 2.4, size=12)
    if kind == 2:
        arrow(ax, [(xo, base - 60), (xo, lvl + 25)], co, 2.4, size=12)
    else:
        arrow(ax, [(xo, 440), (xo, lvl + 25)], co, 2.4, size=12)


def build_exch(lang):
    t = T[lang]
    pad = 50 if lang == 'en' else 0
    fig, ax = canvas(860 + pad, W)
    title(ax, t['ex_title'], t['ex_sub'])
    pw = 440
    xs = [48, 48 + pw + 32, 48 + 2 * (pw + 32)]
    for x, kind, head in zip(xs, (1, 2, 0), (t['ex_1'], t['ex_2'], t['ex_0'])):
        rbox(ax, x, 140, pw, 640 + pad)
        text(ax, x + 20, 156, head, 11.5, weight='bold')
        exch_panel(ax, x + 40, 200, t, kind)
        tx = x + 260
        key = {1: '1', 2: '2', 0: '0'}[kind]
        text(ax, tx, 250, t['ex_in'], 10, weight='bold', color=(BLUE if kind == 0 else ORANGE))
        block(ax, tx, 276, t['ex_%s_in' % key], 165, size=9.2)
        text(ax, tx, 380, t['ex_out'], 10, weight='bold', color=(PURPLE if kind == 2 else BLUE))
        block(ax, tx, 406, t['ex_%s_out' % key], 165, size=9.2)
        y = 652
        if kind == 0:
            y = lines(ax, x + 20, 652, [t['ex_0_note']], pw - 40, size=9, color=RED) + 4
        lines(ax, x + 20, max(y, 712 if lang == 'ja' else 700), [t['ex_%s_tag' % key]], pw - 40, size=10, color=GREEN)
    foot(ax, 800 + pad, t['ex_foot'])
    return fig


# ---------------------------------------------------------------- 7. load
def build_load(lang):
    t = T[lang]
    fig, ax = canvas(860, W)
    title(ax, t['ld_title'], t['ld_sub'])
    # left: pressure in a ponded column
    x, w = 110, 150
    lvl, ss, bed = 200, 320, 460
    box(ax, x, lvl, w, ss - lvl, FRESH, z=2)
    box(ax, x, ss, w, bed - ss, SALT, z=2)
    line(ax, [(x, lvl), (x + w, lvl)], BLUE, 1.4, z=4)
    line(ax, [(x, ss), (x + w, ss)], SALT_D, 1.5, z=4)
    line(ax, [(x - 20, bed), (x + w + 20, bed)], GLINE, 2.2, z=5)
    text(ax, x + w / 2, (lvl + ss) / 2, t['ld_fr'], 10, color=SALT_D, ha='center', va='center')
    text(ax, x + w / 2, (ss + bed) / 2, t['ld_salt'], 10, color='white', ha='center', va='center', weight='bold')
    dim(ax, x - 28, ss, bed, 'hss', ORANGE, 'left', 9.5)
    dim(ax, x - 80, lvl, bed, 'h', ORANGE, 'left', 9.5)
    # pressure profile: two slopes
    px0 = x + w + 70
    line(ax, [(px0, lvl), (px0, bed + 10)], MUTED, 1.0, z=4)
    line(ax, [(px0, lvl), (px0 + 150, lvl)], MUTED, 0.8, z=4)
    pa = px0 + 120 * (ss - lvl) / (bed - lvl)
    pb = pa + 1.025 * 120 * (bed - ss) / (bed - lvl) + 18
    line(ax, [(px0, lvl), (pa, ss), (pb, bed)], RED, 2.2, z=6)
    line(ax, [(px0, lvl), (px0 + 120, bed)], RED, 1.0, ls=(0, (4, 3)), z=5)
    text(ax, px0 + 6, lvl - 8, t['ld_pres'] + ' →', 9.2, color=MUTED, va='bottom')
    text(ax, px0 - 6, bed + 14, t['ld_depth'] + ' ↓', 9.2, color=MUTED, ha='right')
    note(ax, 90, 500, t['ld_p'], t['ld_p_t'], 520, color=RED)
    text(ax, 90, 590, t['ld_head'], 10.5, color=INK, weight='bold')
    text(ax, 90, 625, t['ld_ex'], 10, color=ORANGE)
    # right: two cells and the lateral flow
    x2 = 760
    bed2, base2 = 330, 600
    box(ax, x2, 200, 300, bed2 - 200, FRESH, z=2)
    box(ax, x2, 260, 300, bed2 - 260, SALT, z=2)
    line(ax, [(x2, 200), (x2 + 300, 200)], BLUE, 1.3, z=4)
    box(ax, x2, bed2, 300, base2 - bed2, FRESH, z=2)
    box(ax, x2 + 300, 260, 340, base2 - 260, SOIL_U, z=2)
    box(ax, x2 + 300, 380, 340, base2 - 380, FRESH, z=2)
    line(ax, [(x2 + 300, 380), (x2 + 640, 380)], BLUE, 1.3, z=4)
    line(ax, [(x2, bed2), (x2 + 300, bed2)], GLINE, 2.0, z=5)
    line(ax, [(x2 + 300, 260), (x2 + 640, 260)], GLINE, 2.0, z=5)
    line(ax, [(x2 + 300, 260), (x2 + 300, bed2)], GLINE, 2.0, z=5)
    line(ax, [(x2, base2), (x2 + 640, base2)], MUTED, 1.2, z=5)
    block(ax, x2, 150, t['ld_cell1'], 300, size=9.4)
    block(ax, x2 + 320, 150, t['ld_cell2'], 320, size=9.4)
    arrow(ax, [(x2 + 200, 470), (x2 + 470, 470)], ORANGE, 2.6, size=13)
    block(ax, x2 + 120, 500, t['ld_flow'], 480, size=9.6, color=ORANGE)
    lines(ax, 760, 625, [t['ld_n1'], t['ld_n2'], t['ld_n3']], 700, gap=6, size=9.4, bullet=True)
    foot(ax, 790, t['ld_foot'])
    return fig


# ---------------------------------------------------------------- 8. structures
def struct_panel(ax, x, kind):
    gz = 420
    box(ax, x, 250, 180, gz - 250, FRESH, z=2)
    box(ax, x, gz - 70, 180, 70, SALT, z=3)
    line(ax, [(x, gz - 70), (x + 180, gz - 70)], SALT_D, 1.4, z=4)
    line(ax, [(x, 250), (x + 180, 250)], BLUE, 1.3, z=4)
    line(ax, [(x - 10, gz), (x + 190, gz)], GLINE, 2.0, z=5)
    yin = {0: 290, 1: gz - 30, 2: 330}[kind]
    col = {0: BLUE, 1: ORANGE, 2: PURPLE}[kind]
    line(ax, [(x + 150, yin), (x + 230, yin), (x + 230, 230), (x + 280, 230)], col, 4.0, z=6)
    arrow(ax, [(x + 280, 230), (x + 320, 230)], col, 2.4, size=12)
    ax.add_patch(Rectangle((x + 210, 215), 40, 30, fc='white', ec=col, lw=1.5, zorder=7))


def build_struct(lang):
    t = T[lang]
    pad = 40 if lang == 'en' else 0
    fig, ax = canvas(620 + pad, W)
    title(ax, t['st_title'], t['st_sub'])
    pw = 440
    xs = [48, 48 + pw + 32, 48 + 2 * (pw + 32)]
    for x, kind, head in zip(xs, (0, 1, 2), (t['st_0'], t['st_1'], t['st_2'])):
        rbox(ax, x, 130, pw, 430 + pad)
        text(ax, x + 20, 146, head, 11.5, weight='bold')
        struct_panel(ax, x + 40, kind)
        text(ax, x + 40 + 230, 212, t['st_pump'], 8.8, color=MUTED, ha='center', va='bottom')
        text(ax, x + 40 + 326, 230, t['st_out'], 9, color=MUTED, va='center')
        block(ax, x + 20, 450, t['st_%d_t' % kind], pw - 40, size=9.3)
    foot(ax, 580 + pad, t['st_foot'])
    return fig


# ---------------------------------------------------------------- 9. limits
def build_limits(lang):
    t = T[lang]
    fig, ax = canvas(1000 if lang == 'ja' else 1030, W)
    title(ax, t['li_title'], t['li_sub'])
    pw, ph = 690, 400
    pos = [(48, 120), (48 + pw + 24, 120), (48, 120 + ph + 24), (48 + pw + 24, 120 + ph + 24)]
    heads = [t['li_a'], t['li_b'], t['li_c'], t['li_d']]
    import numpy as np
    for (x, y), h in zip(pos, heads):
        rbox(ax, x, y, pw, ph)
        text(ax, x + 20, y + 14, h, 11.5, weight='bold')
        text(ax, x + 20 + 155, y + 44, t['li_real'], 9.5, color=MUTED, ha='center')
        text(ax, x + 20 + 480, y + 44, t['li_model'], 9.5, color=MUTED, ha='center')
        line(ax, [(x + pw / 2 - 10, y + 70), (x + pw / 2 - 10, y + ph - 90)], RULE, 1.0, z=3)

    def pane(x, y, w=300, h=200):
        return x, y, w, h

    # (a) transition zone vs sharp interface
    x, y = pos[0]
    bx, by, bw, bh = pane(x + 20, y + 75)
    box(ax, bx, by, bw, bh, FRESH, z=2)
    for k, a in enumerate(np.linspace(0, 1, 12)):
        col = tuple(np.array([0xcf, 0xe0, 0xf6]) / 255 * (1 - a) + np.array([0x5a, 0xa0, 0xd8]) / 255 * a)
        box(ax, bx, by + 90 + k * 6, bw, 7, col, z=3)
    box(ax, bx, by + 162, bw, bh - 162, SALT, z=3)
    for fx in (60, 140, 220):
        poly(ax, [(bx + fx - 8, by + 90), (bx + fx + 8, by + 90), (bx + fx + 4, by + 150), (bx + fx - 4, by + 150)], SALT, z=4)
    mx = x + 20 + 325
    box(ax, mx, by, bw, bh, FRESH, z=2)
    box(ax, mx, by + 120, bw, bh - 120, SALT, z=3)
    line(ax, [(mx, by + 120), (mx + bw, by + 120)], SALT_D, 2.0, z=4)
    block(ax, bx, by + bh + 14, t['li_a_r'], 300, size=9)
    block(ax, mx, by + bh + 14, t['li_a_m'], 300, size=9)
    # (b) upconing vs Dupuit
    x, y = pos[1]
    bx, by, bw, bh = pane(x + 20, y + 75)
    box(ax, bx, by, bw, bh, FRESH, z=2)
    xs = np.linspace(bx, bx + bw, 61)
    iz = by + 130 - 70 * np.exp(-((xs - (bx + bw / 2)) / 35) ** 2)
    poly(ax, list(zip(xs, iz)) + [(bx + bw, by + bh), (bx, by + bh)], SALT, z=3)
    line(ax, list(zip(xs, iz)), SALT_D, 1.8, z=4)
    line(ax, [(bx + bw / 2, by + 2), (bx + bw / 2, by + 45)], INK, 3.0, z=5)
    arrow(ax, [(bx + bw / 2, by + 110), (bx + bw / 2, by + 70)], ORANGE, 1.8, size=10)
    mx = x + 20 + 325
    box(ax, mx, by, bw, bh, FRESH, z=2)
    for k in range(6):
        cx = mx + k * 50
        hz = by + 130 - (40 if k in (2, 3) else 15 if k in (1, 4) else 0)
        box(ax, cx, hz, 50, by + bh - hz, SALT, z=3)
        line(ax, [(cx, hz), (cx + 50, hz)], SALT_D, 1.6, z=4)
        line(ax, [(cx, by), (cx, by + bh)], RULE, 0.8, z=4)
    line(ax, [(mx + bw / 2, by + 2), (mx + bw / 2, by + 45)], INK, 3.0, z=5)
    block(ax, bx, by + bh + 14, t['li_b_r'], 300, size=9)
    block(ax, mx, by + bh + 14, t['li_b_m'], 300, size=9)
    # (c) mixing vs two layers
    x, y = pos[2]
    bx, by, bw, bh = pane(x + 20, y + 75)
    box(ax, bx, by, bw, bh, FRESH, z=2)
    poly(ax, [(bx, by + 160), (bx + bw, by + 80), (bx + bw, by + bh), (bx, by + bh)], SALT, z=3)
    for k in range(5):
        xx = bx + 40 + k * 55
        yy = by + 160 - 80 * (xx - bx) / bw
        poly(ax, [(xx - 18, yy - 4), (xx + 18, yy - 10), (xx + 14, yy - 22), (xx - 14, yy - 18)], '#9cc4ea', z=4)
    mx = x + 20 + 325
    box(ax, mx, by, bw, bh, FRESH, z=2)
    poly(ax, [(mx, by + 160), (mx + bw, by + 80), (mx + bw, by + bh), (mx, by + bh)], SALT, z=3)
    line(ax, [(mx, by + 160), (mx + bw, by + 80)], SALT_D, 2.0, z=4)
    block(ax, bx, by + bh + 14, t['li_c_r'], 300, size=9)
    block(ax, mx, by + bh + 14, t['li_c_m'], 300, size=9)
    # (d) grid error: smooth vs staircase lens
    x, y = pos[3]
    bx, by, bw, bh = pane(x + 20, y + 75)
    xs = np.linspace(bx, bx + bw, 121)
    c, Rr = bx + bw / 2, bw / 2 - 10
    d = 110 * np.sqrt(np.clip(1 - ((xs - c) / Rr) ** 2, 0, None))
    box(ax, bx, by, bw, bh, SALT, z=2)
    box(ax, bx + 10, by, bw - 20, 20, SOILC, z=3)
    poly(ax, list(zip(xs, by + 20 + 0 * xs)) + list(zip(xs[::-1], (by + 20 + d)[::-1])), FRESH, z=3)
    line(ax, list(zip(xs, by + 20 + d)), SALT_D, 1.8, z=4)
    mx = x + 20 + 325
    box(ax, mx, by, bw, bh, SALT, z=2)
    box(ax, mx + 10, by, bw - 20, 20, SOILC, z=3)
    ncell = 11
    cw = bw / ncell
    for k in range(ncell):
        xc = mx + (k + 0.5) * cw
        dd = 110 * np.sqrt(max(0.0, 1 - ((xc - (mx + bw / 2)) / Rr) ** 2))
        box(ax, mx + k * cw, by + 20, cw, dd, FRESH, z=3)
        line(ax, [(mx + k * cw, by + 20 + dd), (mx + (k + 1) * cw, by + 20 + dd)], SALT_D, 1.6, z=4)
    xs2 = np.linspace(mx, mx + bw, 121)
    d2 = 110 * np.sqrt(np.clip(1 - ((xs2 - (mx + bw / 2)) / Rr) ** 2, 0, None))
    line(ax, list(zip(xs2, by + 20 + d2)), INK, 1.0, ls=(0, (4, 3)), z=5)
    block(ax, bx, by + bh + 14, t['li_d_r'], 300, size=9)
    block(ax, mx, by + bh + 14, t['li_d_m'], 300, size=9)
    foot(ax, 960, t['li_foot'])
    return fig


# ---------------------------------------------------------------- 10. uses (salt.md)
def build_uses(lang):
    t = T[lang]
    fig, ax = canvas(980, W)
    title(ax, t['us_title'], t['us_sub'])
    import numpy as np
    pw, ph = 690, 380
    pos = [(48, 120), (48 + pw + 24, 120), (48, 120 + ph + 24), (48 + pw + 24, 120 + ph + 24)]
    keys = ['a', 'b', 'c', 'd']
    for (x, y), k in zip(pos, keys):
        rbox(ax, x, y, pw, ph)
        text(ax, x + 20, y + 14, t['us_' + k], 11.5, weight='bold')
        block(ax, x + 360, y + 60, t['us_%s_k' % k], 310, size=9.3)
        block(ax, x + 360, y + ph - 70, t['us_ex_' + k], 315, size=9, color=GREEN)
    # (a) island lens
    x, y = pos[0]
    bx, by, bw, bh = x + 25, y + 70, 310, 240
    box(ax, bx, by + 60, bw, bh - 60, SALT, z=2)
    xs = np.linspace(bx + 40, bx + bw - 40, 81)
    s = np.clip(1 - ((xs - (bx + bw / 2)) / (bw / 2 - 40)) ** 2, 0, None)
    poly(ax, list(zip(xs, by + 60 - 30 * s ** .6)) + list(zip(xs[::-1], np.full(81, by + 60))), SOILC, z=3)
    poly(ax, list(zip(xs, by + 60 - 3 * s)) + list(zip(xs[::-1], (by + 60 + 120 * s)[::-1])), FRESH, z=4)
    line(ax, list(zip(xs, by + 60 + 120 * s)), SALT_D, 1.6, z=5)
    # (b) estuary salt wedge
    x, y = pos[1]
    bx, by, bw, bh = x + 25, y + 70, 310, 240
    box(ax, bx, by + 60, bw, 150, FRESH, z=2)
    poly(ax, [(bx + 60, by + 210), (bx + bw, by + 120), (bx + bw, by + 210)], SALT, z=3)
    line(ax, [(bx + 60, by + 210), (bx + bw, by + 120)], SALT_D, 1.6, z=4)
    line(ax, [(bx, by + 210), (bx + bw, by + 210)], GLINE, 2.0, z=5)
    line(ax, [(bx, by + 60), (bx + bw, by + 60)], BLUE, 1.3, z=5)
    arrow(ax, [(bx + 20, by + 90), (bx + 180, by + 90)], BLUE, 2.0, size=11)
    # (c) run-up and drainage
    x, y = pos[2]
    bx, by, bw, bh = x + 25, y + 70, 310, 240
    poly(ax, [(bx, by + 200), (bx + 180, by + 200), (bx + 200, by + 120), (bx + 230, by + 120), (bx + 250, by + 200), (bx + bw, by + 200), (bx + bw, by + 240), (bx, by + 240)], SOILC, GLINE, 1.2, z=2)
    box(ax, bx, by + 160, 180, 40, SALT, z=3)
    box(ax, bx + 250, by + 150, bw - 250, 50, SALT, z=3)
    arrow(ax, [(bx + bw - 15, by + 100), (bx + 60, by + 100)], ORANGE, 2.0, size=11)
    arrow(ax, [(bx + 90, by + 210), (bx + 90, by + 236)], ORANGE, 1.6, size=9)
    # (d) bed infiltration under a wedge
    x, y = pos[3]
    bx, by, bw, bh = x + 25, y + 70, 310, 240
    box(ax, bx, by + 30, bw, 240 - 30, SOIL_U, z=1)
    box(ax, bx + 110, by + 30, 90, 60, FRESH, z=2)
    box(ax, bx + 110, by + 70, 90, 20, SALT, z=3)
    poly(ax, [(bx + 60, by + 240), (bx + 120, by + 120), (bx + 190, by + 120), (bx + 250, by + 240)], SALT, z=2)
    arrow(ax, [(bx + 155, by + 92), (bx + 155, by + 150)], ORANGE, 2.0, size=10)
    line(ax, [(bx, by + 90), (bx + 110, by + 90)], GLINE, 2.0, z=5)
    line(ax, [(bx + 200, by + 90), (bx + bw, by + 90)], GLINE, 2.0, z=5)
    foot(ax, 935, t['us_foot'])
    return fig


# ---------------------------------------------------------------- 11. ledger (salt.md)
def build_ledger(lang):
    t = T[lang]
    fig, ax = canvas(860, W)
    title(ax, t['lg_title'], t['lg_sub'])
    sx, sy_, sw, sh = 560, 170, 380, 120
    gx, gy, gw, gh = 560, 470, 380, 120
    rbox(ax, sx, sy_, sw, sh, fc=FRESH, ec=BLUE, lw=1.5, z=3)
    rbox(ax, gx, gy, gw, gh, fc='#e3eef9', ec=SALT_D, lw=1.5, z=3)
    block(ax, sx + 20, sy_ + 30, t['lg_surf'], sw - 40, size=11.5)
    block(ax, gx + 20, gy + 30, t['lg_gw'], gw - 40, size=11.5)
    # sea on the left
    rbox(ax, 90, 170, 200, 420, fc=SALT, ec='none', z=2)
    text(ax, 190, 380, t['lg_sea'], 13, color='white', ha='center', va='center', weight='bold')
    arrow(ax, [(300, 200), (550, 200)], ORANGE, 2.0, size=11)
    text(ax, 425, 192, 'in_sea_m3', 9.5, color=ORANGE, ha='center', va='bottom')
    arrow(ax, [(550, 250), (300, 250)], BLUE, 2.0, size=11)
    text(ax, 425, 258, 'out_sea_m3', 9.5, color=BLUE, ha='center')
    arrow(ax, [(300, 500), (550, 500)], ORANGE, 2.0, size=11)
    text(ax, 425, 492, 'in_sea_gw_m3', 9.5, color=ORANGE, ha='center', va='bottom')
    arrow(ax, [(550, 550), (300, 550)], BLUE, 2.0, size=11)
    text(ax, 425, 558, 'out_sea_gw_m3', 9.5, color=BLUE, ha='center')
    # surface <-> subsurface
    arrow(ax, [(690, 300), (690, 460)], ORANGE, 2.0, size=11)
    text(ax, 680, 380, 'infil_m3', 9.5, color=ORANGE, ha='right', va='center')
    arrow(ax, [(810, 460), (810, 300)], BLUE, 2.0, size=11)
    text(ax, 820, 380, 'seep_m3', 9.5, color=BLUE, va='center')
    text(ax, 940, 440, 'gvadj_m3', 9.0, color=MUTED, ha='right', va='center')
    # right side outflows from the surface
    outs = [(t['lg_edge'], 'in_edge_m3 / out_edge_m3', 160), (t['lg_stage'], 'out_stage_m3', 222),
            (t['lg_struct'], 'out_struct_m3', 284)]
    for lab, col, yy in outs:
        arrow(ax, [(950, yy), (1110, yy)], MUTED, 1.6, size=10)
        text(ax, 1120, yy - 12, lab, 9.5, va='center')
        text(ax, 1120, yy + 12, col, 8.8, color=MUTED, va='center')
    arrow(ax, [(950, 520), (1110, 520)], MUTED, 1.6, size=10)
    text(ax, 1120, 508, t['lg_well'], 9.5, va='center')
    text(ax, 1120, 532, 'out_pump_m3', 8.8, color=MUTED, va='center')
    # lost
    arrow(ax, [(880, 300), (1000, 380)], RED, 1.4, size=9)
    arrow(ax, [(880, 600), (1000, 640)], RED, 1.4, size=9)
    text(ax, 1010, 380, t['lg_lost'] + '  lost_surf_m3', 9.0, color=RED, va='center')
    text(ax, 1010, 640, t['lg_lost'] + '  lost_gw_m3', 9.0, color=RED, va='center')
    block(ax, 60, 690, t['lg_eq1'], W - 120, size=9.5)
    block(ax, 60, 728, t['lg_eq2'], W - 120, size=9.5)
    foot(ax, 790, t['lg_foot'])
    return fig


# ---------------------------------------------------------------- 12. sill (salt.md)
# (c)(d) の値: test/gwsill の 1.5 年後(最後の出力)の真ん中の列の陸の 16 セル(海岸に近い順。test/gwsill/Fig.py の
# profile と同じ値)。検定の設定か結果が変わったら、test/gwsill で ./Run.sh の後に profile で読み直して書き換える。
SILL_XC = [10.0 + 20.0 * k for k in range(16)]      # 海岸(海と陸の境)からのセルの中心 (m)
SILL_WALL = 5                                        # 止水壁のセル(帯水層の底 = 天端)
SILL_CREST = -1.0
SILL = {   # (地下水位 η, 塩水の上面 ζ) (m)
    'sill': ([0.0465, 0.0619, 0.0738, 0.0834, 0.0915, 0.1165, 0.1189, 0.1325,
              0.1423, 0.1497, 0.1555, 0.1601, 0.1635, 0.1660, 0.1676, 0.1684],
             [-1.8654, -2.4835, -2.9556, -3.3415, -3.6660, -0.9990, -0.9990, -1.5439,
              -1.9348, -2.2330, -2.4653, -2.6460, -2.7837, -2.8835, -2.9486, -2.9808]),
    'nosill': ([0.0465, 0.0619, 0.0737, 0.0834, 0.0915, 0.1164, 0.1397, 0.1490,
                0.1564, 0.1623, 0.1671, 0.1709, 0.1738, 0.1759, 0.1773, 0.1780],
               [-1.8663, -2.4834, -2.9546, -3.3401, -3.6642, -0.9990, -1.9283, -2.3009,
                -2.5958, -2.8328, -3.0235, -3.1750, -3.2921, -3.3777, -3.4338, -3.4617]),
}


def sill_schematic(ax, x, y, t, kind):
    """(a)(b) の断面の模式(海が左)。kind: 'block'(塩水浸入阻止型)か 'store'(貯留型)。"""
    import numpy as np
    x0, x1 = x + 24, x + 666
    bot, ys = y + 236, y + 122            # 帯水層の底・海面
    xc = x0 + 140                         # 海岸
    xw0, xw1 = x0 + 300, x0 + 324         # 止水壁
    def ground(xx):
        return ys - 6 - (np.asarray(xx) - xc) / (x1 - xc) * 56
    xs = np.linspace(xc, x1, 241)
    sea_side = xs[xs <= xw0]
    land_side = xs[xs >= xw1]
    fs = (sea_side - xc) / (xw0 - xc)
    fl = (land_side - xw1) / (x1 - xw1)
    if kind == 'block':
        crest = ys + 34
        eta_s = ys - 2 - 6 * fs
        zeta_s = ys + 16 + (crest + 44 - ys - 16) * fs ** 0.8
        eta_l = ys - 10 - 12 * fl
        zeta_l = crest + 4 + (bot - 34 - crest - 4) * fl ** 0.55
    else:
        crest = float(ground(xw0)) + 8
        eta_s = ys - 2 - 4 * fs
        zeta_s = ys + 16 + (bot - 6 - ys - 16) * fs ** 0.9
        eta_l = crest - 4 - 4 * fl
        zeta_l = np.full_like(land_side, bot)
    # 地盤(不飽和の土層)・海
    poly(ax, [(xc, ys - 6)] + list(zip(xs, ground(xs))) + [(x1, bot), (xc, bot)], SOIL_U, z=1)
    box(ax, x0, ys, xc - x0, bot - ys, SALT, z=2)
    line(ax, [(x0, ys), (xc, ys)], BLUE, 1.4, z=5)
    # 帯水層の水: 淡水(η〜ζ)と塩水(ζ〜底)
    for xx, eta, zeta in ((sea_side, eta_s, zeta_s), (land_side, eta_l, zeta_l)):
        poly(ax, list(zip(xx, eta)) + list(zip(xx[::-1], zeta[::-1])), FRESH, z=2)
        poly(ax, list(zip(xx, zeta)) + [(xx[-1], bot), (xx[0], bot)], SALT, z=2)
        line(ax, list(zip(xx, eta)), BLUE, 1.3, z=5)
        if kind == 'block' or xx is sea_side:
            line(ax, list(zip(xx, zeta)), SALT_D, 1.6, z=5)
    # 天端の上を越える水(壁のセルの天端より上)
    left = eta_s[-1] if kind == 'block' else crest - 3
    poly(ax, [(xw0, left), (xw1, eta_l[0]), (xw1, crest), (xw0, crest)], FRESH, z=2)
    line(ax, [(xw0, left), (xw1, eta_l[0])], BLUE, 1.3, z=5)
    box(ax, xw0, crest, xw1 - xw0, bot - crest, ROCK, GLINE, 1.0, z=4)
    line(ax, list(zip(xs, ground(xs))), GLINE, 1.3, z=6)
    line(ax, [(x0, bot), (x1, bot)], MUTED, 1.0, z=6)
    # 天端を越える淡水
    if kind == 'block':
        arrow(ax, [(xw1 + 84, ys + 16), (xw0 - 84, ys + 16)], BLUE, 2.0, size=10)
    else:
        arrow(ax, [(xw1 + 70, crest - 2), (xw0 - 4, crest - 2), (xw0 - 64, ys + 10)], BLUE, 2.0, size=10)
    text(ax, (x0 + xc) / 2, ys + 40, t['si_sea'], 11, color='white', ha='center', weight='bold')
    if kind == 'block':
        text(ax, xw0 - 8, crest, t['si_crest'], 9.5, ha='right', va='center')
    else:
        text(ax, xw1 + 8, crest + 8, t['si_crest'], 9.5, va='top')
    text(ax, xw1 + 8, bot - 8, t['si_wall'], 9.5, va='bottom', color='white' if kind == 'block' else INK)
    text(ax, xc + 12, bot - 8, t['si_salt'], 9.5, va='bottom', color='white')
    if kind == 'block':
        text(ax, x1 - 10, bot - 8, t['si_left'], 9.5, ha='right', va='bottom', color='white')
        text(ax, x1 - 10, ys + 6, t['si_fresh'], 9.5, ha='right', va='top', color=SALT_D)
    else:
        text(ax, x1 - 10, bot - 40, t['si_store'], 9.5, ha='right', va='bottom', color=SALT_D)


def sill_plot(fig, x, y, t, case, w=580, h=250):
    """(c)(d): test/gwsill の 1.5 年後の縦断(セルごとの段。海が左)。"""
    eta, zeta = SILL[case]
    a = plot_axes(fig, x, y, w, h)
    ylo, yhi = -4.5, 0.6

    def steps(ks, vals):
        xs, ys_ = [], []
        for k in ks:
            xs += [SILL_XC[k] - 10.0, SILL_XC[k] + 10.0]
            ys_ += [vals[k], vals[k]]
        return xs, ys_

    a.fill_between([-40.0, 0.0], ylo, 0.0, color=SALT, lw=0, zorder=1)
    a.plot([-40.0, 0.0], [0.0, 0.0], color=BLUE, lw=1.4, zorder=4)
    for k, xc in enumerate(SILL_XC):
        xa, xb = xc - 10.0, xc + 10.0
        if k == SILL_WALL:
            a.fill_between([xa, xb], ylo, SILL_CREST, facecolor=ROCK, edgecolor=GLINE, lw=0.8, zorder=2)
            a.fill_between([xa, xb], SILL_CREST, eta[k], color=FRESH, lw=0, zorder=1)
            a.text(xc, (ylo + SILL_CREST) / 2, t['si_wall'], fontsize=9, rotation=90, ha='center',
                   va='center', color=INK, zorder=6)
        else:
            a.fill_between([xa, xb], ylo, zeta[k], color=SALT, lw=0, zorder=1)
            a.fill_between([xa, xb], zeta[k], eta[k], color=FRESH, lw=0, zorder=1)
    a.plot(*steps(range(16), eta), color=BLUE, lw=1.4, zorder=4)
    a.plot(*steps(range(SILL_WALL), zeta), color=SALT_D, lw=1.6, zorder=4)
    a.plot(*steps(range(SILL_WALL + 1, 16), zeta), color=SALT_D, lw=1.6, zorder=4)
    a.plot([0.0, 320.0], [0.0, 0.0], color=INK, lw=1.0, ls=(0, (1.5, 2.5)), zorder=5)
    xn = SILL_XC[SILL_WALL + 1]
    if case == 'sill':
        a.plot([xn], [zeta[SILL_WALL + 1]], 'o', ms=5, color=ORANGE, zorder=7)
        a.annotate(t['si_c_lab'], xy=(xn, zeta[SILL_WALL + 1]), xytext=(xn + 34, -0.55), fontsize=9.5,
                   color=ORANGE, va='center', arrowprops=dict(arrowstyle='-', color=ORANGE, lw=0.9), zorder=7)
    else:
        a.annotate('', xy=(xn + 6, zeta[SILL_WALL + 1]), xytext=(xn + 6, SILL_CREST),
                   arrowprops=dict(arrowstyle='<->', color=ORANGE, lw=1.1, shrinkA=0, shrinkB=0), zorder=7)
        a.plot([xn - 10, xn + 14], [SILL_CREST, SILL_CREST], color=ORANGE, lw=0.9, ls=(0, (3, 2)), zorder=7)
        a.text(xn + 14, (SILL_CREST + zeta[SILL_WALL + 1]) / 2, t['si_d_lab'], fontsize=9.5, color=ORANGE,
               va='center', zorder=7)
    a.set_xlim(-40.0, 320.0)
    a.set_ylim(ylo, yhi)
    a.set_xlabel(t['si_x'], fontsize=9.5)
    a.set_ylabel(t['si_y'], fontsize=9.5)
    return a


def build_sill(lang):
    t = T[lang]
    fig, ax = canvas(1160, W)
    title(ax, t['si_title'], t['si_sub'])
    pw, ph = 690, 340
    for (x, key, kind) in ((48, 'si_a', 'block'), (48 + pw + 24, 'si_b', 'store')):
        rbox(ax, x, 120, pw, ph)
        text(ax, x + 20, 134, t[key], 11.5, weight='bold')
        sill_schematic(ax, x, 120, t, kind)
        block(ax, x + 24, 120 + 252, t[key + '_t'], pw - 48, size=9.2)
    y2, ph2 = 120 + ph + 24, 540
    for (x, key, case, notes_) in ((48, 'si_c', 'sill', ('si_c1', 'si_c2', 'si_c3')),
                                   (48 + pw + 24, 'si_d', 'nosill', ('si_d1', 'si_d2', 'si_d3'))):
        rbox(ax, x, y2, pw, ph2)
        text(ax, x + 20, y2 + 14, t[key], 11.5, weight='bold')
        sill_plot(fig, x + 84, y2 + 56, t, case)
        lines(ax, x + 20, y2 + 382, [t[k] for k in notes_], pw - 40, gap=6, size=9.2, bullet=True)
    # 凡例
    ly = y2 + ph2 + 22
    lx = 60
    for fc, ec, key in ((FRESH, 'none', 'si_lg_fresh'), (SALT, 'none', 'si_lg_salt'), (ROCK, GLINE, 'si_lg_wall')):
        box(ax, lx, ly, 26, 16, fc, ec, 0.8, z=3)
        tt = text(ax, lx + 34, ly + 8, t[key], 9.5, va='center')
        lx = bottom_right(ax, tt) + 28
    for col, ls, lw, key in ((BLUE, '-', 1.4, 'si_lg_eta'), (SALT_D, '-', 1.6, 'si_lg_zeta'),
                             (INK, (0, (1.5, 2.5)), 1.0, 'si_lg_init')):
        line(ax, [(lx, ly + 8), (lx + 32, ly + 8)], col, lw, ls=ls, z=3)
        tt = text(ax, lx + 40, ly + 8, t[key], 9.5, va='center')
        lx = bottom_right(ax, tt) + 28
    foot(ax, ly + 36, t['si_foot'])
    return fig


def bottom_right(ax, artist):
    """Data x (pixels) of the right edge of a drawn text."""
    r = ax.figure.canvas.get_renderer()
    bb = artist.get_window_extent(r)
    inv = ax.transData.inverted()
    return max(inv.transform((bb.x0, bb.y0))[0], inv.transform((bb.x1, bb.y1))[0])


# ---------------------------------------------------------------- 13. tide (salt_models.md)
def build_tide(lang):
    import numpy as np
    t = T[lang]
    fig, ax = canvas(890, W)
    title(ax, t['td_title'], t['td_sub'])
    kx = np.linspace(0.0, 6.0, 601)
    env = np.exp(-kx)
    # (a) 1 周期の 8 つの時刻
    text(ax, 48, 150, t['td_a'], 11.5, weight='bold')
    a = plot_axes(fig, 130, 194, 740, 430)
    a.axhline(0.0, color=RULE, lw=0.8, zorder=1)
    for ph in np.arange(8) * np.pi / 4:
        a.plot(kx, env * np.sin(ph - kx), color='#b9c3cf', lw=1.0, zorder=2)
    a.plot(kx, env * np.sin(np.pi / 2 - kx), color=BLUE, lw=2.0, zorder=4)
    a.plot(kx, env, color=ORANGE, lw=1.5, ls=(0, (5, 3)), zorder=3)
    a.plot(kx, -env, color=ORANGE, lw=1.5, ls=(0, (5, 3)), zorder=3)
    a.text(0.12, 1.0, t['td_hl'], fontsize=9.5, color=BLUE, va='bottom')
    a.text(1.25, -np.exp(-1.25) - 0.06, t['td_env'], fontsize=9.5, color=ORANGE, va='top')
    a.set_xlim(0.0, 6.0)
    a.set_ylim(-1.1, 1.15)
    a.set_xlabel(t['td_x'], fontsize=9.5)
    a.set_ylabel(t['td_ya'], fontsize=9.5)
    # (b) 振幅の比(対数)
    text(ax, 980, 150, t['td_b'], 11.5, weight='bold')
    b = plot_axes(fig, 1060, 194, 400, 170)
    b.semilogy(kx, env, color=BLUE, lw=2.0)
    b.plot([np.log(2.0)], [0.5], 'o', ms=5, color=ORANGE, zorder=5)
    b.text(np.log(2.0) + 0.25, 0.5, t['td_half'], fontsize=9.5, color=ORANGE, va='center')
    b.set_xlim(0.0, 6.0)
    b.set_ylim(2e-3, 1.3)
    b.set_xlabel(t['td_x'], fontsize=9.5)
    b.set_ylabel(t['td_yb'], fontsize=9.5)
    # (c) 位相の遅れ
    text(ax, 980, 432, t['td_c'], 11.5, weight='bold')
    c = plot_axes(fig, 1060, 474, 400, 150)
    c.plot(kx, kx, color=BLUE, lw=2.0)
    c.text(0.25, 5.0, t['td_rad'], fontsize=9.5, color=MUTED, va='center')
    c.set_xlim(0.0, 6.0)
    c.set_ylim(0.0, 6.0)
    c.set_xlabel(t['td_x'], fontsize=9.5)
    c.set_ylabel(t['td_yc'], fontsize=9.5)
    y = lines(ax, 48, 712, [t['td_n1'], t['td_n2']], W - 96, gap=8, size=9.6, bullet=True)
    foot(ax, y + 12, t['td_foot'])
    return fig


# ---------------------------------------------------------------- 14. arrested salt wedge (salt_models.md)
def wedge_length(q, ni, H=4.0, n=0.025, gp=0.245, eps=0.025, m=4000):
    """2 層の流れの理論のくさびの長さ (m): ε dh2/dx = (q/H)² [ni² h2^(−4/3) + n² H^(−4/3)] を h2 = 0 から H − h1c まで積分"""
    import numpy as np
    top = H - (q * q / gp) ** (1.0 / 3.0)
    if top <= 0.0:
        return 0.0
    s_ = (np.arange(m) + 0.5) * top / m
    return float(np.sum(eps * top / m / ((q / H) ** 2 * (ni ** 2 * s_ ** (-4.0 / 3.0) + n ** 2 * H ** (-4.0 / 3.0)))))


def build_wedge(lang):
    import numpy as np
    t = T[lang]
    fig, ax = canvas(830 if lang == 'ja' else 850, W)
    title(ax, t['we_title'], t['we_sub'])
    # (a) 模式図
    text(ax, 48, 130, t['we_a'], 11.5, weight='bold')
    x0, xm, x1 = 48, 660, 860                 # 上流端、河口、海の端
    top, bed = 215, 470
    box(ax, x0, top, x1 - x0, bed - top, FRESH, z=2)
    tip, h1 = 236, 110
    xs = np.linspace(0.0, 1.0, 60)
    iface = [(tip + (xm - tip) * u, bed - (bed - top - h1) * u ** 0.45) for u in xs]
    sea = [(xm + (x1 - xm) * u, top + h1 - (h1 - 26) * (1.0 - (1.0 - u) ** 2.2)) for u in xs]
    poly(ax, iface + sea + [(x1, bed), (tip, bed)], SALT, z=3)
    line(ax, iface + sea, SALT_D, 1.8, z=4)
    line(ax, [(x0, top), (x1, top)], BLUE, 1.4, z=5)
    line(ax, [(x0, bed), (x1, bed)], GLINE, 2.2, z=5)
    line(ax, [(xm, top - 26), (xm, bed)], MUTED, 1.0, ls=(0, (4, 4)), z=6)
    text(ax, xm, top - 30, t['we_mouth'], 9.5, color=MUTED, ha='center', va='bottom')
    text(ax, x0, top - 14, t['we_river'], 9.5, color=BLUE, va='bottom')
    text(ax, x1, top - 14, t['we_sea'], 9.5, color=MUTED, ha='right', va='bottom')
    arrow(ax, [(x0 + 14, top + 60), (x0 + 104, top + 60)], BLUE, 2.4, size=13)
    arrow(ax, [(xm - 172, top + 60), (xm - 62, top + 60)], BLUE, 2.4, size=13)
    text(ax, x0 + 14, top + 32, t['we_fresh'], 9.5, color=BLUE, va='center')
    text(ax, 430, bed - 28, t['we_salt'], 9.8, color='white', va='center')
    dim(ax, xm - 14, top, top + h1, t['we_h1c'], ORANGE, 'left', 10.5)
    dim(ax, x0 + 140, top, bed, t['we_H'], MUTED, 'left', 10.5)
    arrow(ax, [(300, bed - 116), (400, bed - 150)], ORANGE, 1.8, size=10)
    text(ax, 214, top + 26, t['we_f1'], 9.2, color=ORANGE, va='center')
    line(ax, [(330, top + 40), (346, bed - 138)], ORANGE, 0.9)
    arrow(ax, [(470, bed - 62), (380, bed - 62)], 'white', 1.8, size=10)
    text(ax, 480, bed - 62, t['we_f2'], 8.8, color='white', va='center')
    arrow(ax, [((tip + xm) / 2, bed + 26), (tip, bed + 26)], INK, 1.2, size=8)
    arrow(ax, [((tip + xm) / 2, bed + 26), (xm, bed + 26)], INK, 1.2, size=8)
    text(ax, (tip + xm) / 2, bed + 48, t['we_L'], 10, ha='center', va='center')
    # (b) 河口の淡水の厚さ
    q = np.linspace(0.3, 4.4, 260)
    h1c = (q * q / 0.245) ** (1.0 / 3.0)
    qc = 4.0 * np.sqrt(0.245 * 4.0)
    text(ax, 930, 130, t['we_b'], 11.5, weight='bold')
    b = plot_axes(fig, 990, 166, 460, 170)
    b.axvspan(qc, 5.4, color='#efeeea', lw=0, zorder=0)
    b.axhline(4.0, color=MUTED, lw=1.0, ls=(0, (4, 3)), zorder=2)
    b.plot(q[q <= qc], h1c[q <= qc], color=BLUE, lw=2.0, zorder=4)
    b.text(0.35, 4.12, t['we_depth'], fontsize=9, color=MUTED, va='bottom')
    b.text(0.5 * (qc + 5.4), 2.0, t['we_out'], fontsize=8.6, color=MUTED, ha='center', va='center')
    b.set_xlim(0.0, 5.4)
    b.set_ylim(0.0, 5.0)
    b.set_ylabel(t['we_yb'], fontsize=9.5)
    # (c) くさびの長さ
    text(ax, 930, 384, t['we_c'], 11.5, weight='bold')
    c = plot_axes(fig, 990, 420, 460, 210)
    c.axvspan(qc, 5.4, color='#efeeea', lw=0, zorder=0)
    c.text(0.5 * (qc + 5.4), 1.0, t['we_out'], fontsize=8.6, color=MUTED, ha='center', va='center')
    for i, (ni, col) in enumerate(((0.005, ORANGE), (0.010, BLUE), (0.025, GREEN))):
        v = np.array([wedge_length(a, ni) / 1000.0 for a in q])
        c.semilogy(q[v > 0.01], v[v > 0.01], color=col, lw=2.0)
        yy = 0.16 * 0.42 ** i
        c.plot([0.25, 0.62], [yy, yy], color=col, lw=2.0)
        c.text(0.72, yy, '$n_i$ = %.3f' % ni, fontsize=9, color=INK, va='center')
    c.set_xlim(0.0, 5.4)
    c.set_ylim(0.01, 100.0)
    c.set_yticks([0.01, 0.1, 1.0, 10.0, 100.0], ['0.01', '0.1', '1', '10', '100'])
    c.set_xlabel(t['we_q'], fontsize=9.5)
    c.set_ylabel(t['we_yc'], fontsize=9.5)
    y = lines(ax, 48, 566, [t['we_n1'], t['we_n2']], 830, gap=8, size=9.4, bullet=True)
    foot(ax, max(y + 14, 712), t['we_foot'])
    return fig


FIGS = [('salt_gh', build_gh), ('salt_column', build_column), ('salt_surface', build_surface),
        ('salt_gwflow', build_gwflow), ('salt_seabc', build_seabc), ('salt_exch', build_exch),
        ('salt_load', build_load), ('salt_struct', build_struct), ('salt_limits', build_limits),
        ('salt_uses', build_uses), ('salt_ledger', build_ledger), ('salt_sill', build_sill),
        ('salt_tide', build_tide), ('salt_wedge', build_wedge)]


def draw(lang):
    from _schematic import drawing_style
    if lang not in T:
        raise ValueError('lang must be ja or en')
    with drawing_style():
        for stem, build in FIGS:
            last = export(build(lang), stem, lang)
    return last
