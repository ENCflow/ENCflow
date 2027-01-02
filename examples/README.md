# examples/ — 設定ファイルのサンプルと例題

[English](README.en.md)

ENCflow の使い方を学ぶための例題集です。各ディレクトリに README と
パラメータファイル、入力を作るスクリプト、図化スクリプトが入って
います。

**計算したい現象や使いたい機能から例題を探すときは、
[用途集](../docs/users_guide/usecases.md) が便利です。**
現象ごとに、使う章(機能)と、その現象を含む例題・検証ケースを
挙げています。下の表は例題ごとの短い紹介で、1 つの例題が含む現象の
すべては書いていません。設定の名前(`fn_paddy` など)で探すときは、
下の表の「主な機能」をページ内で検索してください。

回帰テストの基準を持つ検証ケースは [test/](../test/README.md)、
手順を追って学ぶ教材は [tutorials/](../tutorials/) にあります。
例題の結果が理論・実験・現地の観測とどこまで合うか(合わない所と、
比べる相手のまだない例題も)は、[検証の一覧](../docs/validation.md) に
分野ごとにまとめてあります。

実行の型はどの例題も同じです。

```bash
cd examples/<name>
make            # bin/ の実行ファイルへのリンクと入力の生成
./encflow param.txt
python3 plot_results.py   # 図化(用意されている例題のみ)
```

例題のディレクトリが手元に無いときは、リポジトリの一部だけを取り出した状態です。リポジトリの直下で
`./get.sh add examples/<name>` を実行すると取り出せます
([部分取得(get.sh)](../docs/partial_checkout.md))。

「内容」は例題で見ることの要約です。構成・結果・限界は各例題の README にあります。

| ディレクトリ | 内容 | 主な機能 |
|---|---|---|
| [List_samples/](List_samples/) | 全 namelist の注釈付き見本(1 ファイル 1 グループ)。設定項目と既定値を引く辞書(en/ に英語版) | 全機能 |
| [benchmark/](benchmark/) | 降雨流出の基準問題 2 題。V 字流域の出口の流量を運動学的波の理論解と比べ、格子に斜めの谷底にできる疑似窪地を見る | 浅水流・降雨(既定の設定)、斜めの配分比 p_diagratio、サブグリッド河道幅(追補) |
| [ea_2d_benchmark/](ea_2d_benchmark/) | 英国環境庁の 2 次元洪水モデルのベンチマーク 10 題を計算し、参加した 6〜13 のモデルの結果の幅と比べる | 浅水流(既定の設定)、区間流入・水位規定セル・内部ソース、河道幅 fn_width・岸の天端 fn_bank、カルバート、分水の水位流量曲線 div_rule、降雨 |
| [chichibu_flood/](chichibu_flood/) | 秩父の山地流域の豪雨の洪水を地表の流れだけで表すモデルで、地形の前処理・格子の解像度・移流項の扱いなどを変えて比べる | 浅水流・降雨、遮断と浸透 fn_intercept・fn_gwflow、サブグリッド河道幅 fn_width、4 近傍の対照 p_diagratio、拡散波 f_govequation |
| [source_area/](source_area/) | 源流域で、土層を通った雨が谷の飽和域から川に出る過程と流出寄与域の発達・縮小を見る。等価粗度・VZ・貯留関数法とも比べる | Green-Ampt、土層の側方流 f_gwlateral、第 2 層 f_gwlayer2、拡散波 f_govequation、VZ 流出 fn_vz、貯留関数法 fn_sfm |
| [runoff_contrast/](runoff_contrast/) | 同じ流域・同じ雨で、土と土地利用だけを 5 通りに変え、川の増え方の違いを見る | Green-Ampt の浸透能 gw_ksv_mmh・fn_gw_ksv、粗度のマップ fn_rn、土層の側方流 f_gwlateral、第 2 層 f_gwlayer2 |
| [vz_tani2023/](vz_tani2023/) | 谷(2023)の VZ 流出モデルの再現。斜面・ゼロ次谷・流域の全 7 事例の流出強度と圧力水頭を論文と比べる | 鉛直不飽和浸透(VZ)流出 fn_vz(柱の共有・土層厚の線形分布) |
| [river_bank_storage/](river_bank_storage/) | 洪水で河岸にたまる水の量と戻りの遅さを、洪水の長さ・地盤・目詰まり・谷の幅で比べる | 河床交換能の漏水係数形 f_gwbed = 2、水位規定セル &list_bound_stage、地下水の側方流 f_gwlateral、井戸揚水 f_gwpump、水質 fn_wq(川の水の標識 wq_stage_conc)、保存状態を初めの状態に f_state_restore |
| [pumping_test/](pumping_test/) | 井戸の揚水による地下水位の低下と回復を、米国の 3 つの揚水試験と比べ、透水係数と有効間隙率の選び方を示す | 地下水の側方流 f_gwlateral、井戸揚水 f_gwpump(揚水量の時系列 gwp_val)、有効間隙率 sy0・土層厚 sd0・初期の飽和度 gw_sat0、プローブ |
| [snowmelt_frost/](snowmelt_frost/) | 同じ雪の量でも、地面の凍り方と雪の降る時期で、春の出水と地下へのしみ込みがどう変わるかを比べる | 積雪・融雪 fn_snow(度日法)、凍土による浸透抑制 f_gwfrost(凍結指数・積雪の断熱 fro_swe0)、気温の標高補正 fn_meteo、Green-Ampt、土層の側方流 f_gwlateral |
| [snowpack_snotel/](snowpack_snotel/) | 米国の観測網 SNOTEL の 33 の観測所で 10 年分の積雪水量を計算し、日ごとの観測と比べる | 積雪・融雪 fn_snow(度日係数 snow_ddf・融雪の閾値 snow_t_melt・雨と雪の境)、降水と気温の分布ファイルの列(prtype = 3・fn_tempmap)、初期の積雪水量 fn_snow_swe0、完全排水口 stage_eta |
| [coarse_channel/](coarse_channel/) | 粗い格子(Δx = 100 m)で川を表す河道マスクと河道幅の作り方を、川幅・向き・屈曲の通水で比べ、選び方をまとめる | 河道マスク fn_rw、サブグリッド河道幅 fn_width、堤防の仮想壁面 fn_bank、降雨 |
| [confluence_backwater/](confluence_backwater/) | 本川の背水で支川の低い堤防を越えて堤内地が浸水する過程を、出水の組み合わせと対策(かさ上げ・水門とポンプ)で比べる | 浅水流(解像した河道と堤防)、水門(カルバート)とポンプ、粗い格子の河道マスクの作り方 3 通り(河道マスク fn_rw・サブグリッド河道幅 fn_width・堤防の仮想壁面 fn_bank。補足) |
| [delaware_tide/](delaware_tide/) | デラウェア川をさかのぼる潮汐を、粗度を合わせずに計算し、分潮の振幅と遅れを NOAA の観測所と比べる | 潮位 fn_tide(一様な時系列)、海域マスク fn_sw、内部ソース(川の流量)、エッジ水深 f_hcap_upwind・f_dry_head_cap、粗度の分布 fn_rn、プローブ |
| [retention_basin/](retention_basin/) | 同じ遊水域に自然の遊水・霞堤・越流堤で川の水を入れ、効く洪水と効かない洪水を比べる | 堤防の仮想壁面 fn_bank(越流堤・霞堤の開口)、越流の係数 bank_cw、排水門(カルバートのフラップ culv_flap)、区間流入・水位規定 |
| [floodplain_forest/](floodplain_forest/) | 高水敷に円柱の樹林を置いた野外規模の水路実験(Ji ら 2026)で、水位と流速の横断分布を計測と比べる | 樹木・樹林の抵抗 fn_vegdrag1・fn_vegtop1(1 層)、粗度のマップ fn_rn(主流路と高水敷)、区間流入 &list_bound_inflow、水位規定セル &list_bound_stage、拡散項 f_diffusion_term、プローブ・測線 |
| [breach_forest/](breach_forest/) | 破堤の氾濫流を水害防備林で抑える水槽実験(重枝ら 2002)で、氾濫域の広がりと水深・流速を計測と比べる | 樹木・樹林の抵抗 fn_vegdrag1・fn_vegtop1(1 層)、領域マスク(家屋の模型)、建物空隙率 fn_gv・fn_bb(粗い格子)、初期水深 fn_hinit(貯水槽)、辺境界の自由流出 f_bc_n・f_bc_s・f_bc_e、前縁の流速 f_front_velocity(感度)、プローブ |
| [paddy_dam/](paddy_dam/) | 低平地の排水区(内水)で、田んぼダムが集落の浸水と田面水の物質の行方をどう変えるかを、細かい格子と粗い格子で比べる | 水田貯留 fn_paddy(区画の解像 fn_pd_plot・双方向 f_pd_exchange・集水面積率 fn_pd_catch)、ポンプ、水質 fn_wq |
| [paddy_basin/](paddy_basin/) | 傾斜地の流域で、田んぼダムによる出口のピークカット率を水田面積率と雨を変えて計算し、田んぼダムの手引きの概算式と比べる | 水田貯留 fn_paddy(表現 A の片方向・取組率 pd_adopt)、河道マスク fn_rw、サブグリッド河道幅 fn_width、水位規定、測線 |
| [detention_infiltration/](detention_infiltration/) | 開発地ごとの調整池・同じ量の浸透施設・出口の調節池で、流域の出口の流量と地下水位による違いを比べる | ダム・湖沼のオリフィス(モード 3。調整池)、浸透能のマップ fn_gw_ksv、Green-Ampt、土層の側方流 f_gwlateral、降雨 |
| [levee_breach/](levee_breach/) | 洪水が堤防の低い所を越水して破堤し、堤内地の氾濫で家屋が押し流される過程と、二線堤の効果を見る | 規定底面運動 fn_bedmotion(破堤)、家屋破壊 fn_bldgdebris(流体力判定)、建物空隙率 fn_gv、河道の破堤(補足) |
| [breach_flume/](breach_flume/) | 川沿いの砂の堤防が越水で壊れる水路実験(Rifai ら 2019)で、2 通りに表した堤防の破堤口の流量を計測と比べる | 河道の破堤 &list_channel_breach(仮想壁面。全壊した辺の扱い f_br_flow)、規定底面運動 fn_bedmotion(解像堤防)、掃流砂 fn_geomorph(崩落 f_repose)、水位で決まる取水(ポンプ pump_rule)、測線・プローブ |
| [breach_mississippi/](breach_mississippi/) | 川底が堤内地より低い大河川の破堤(ミシシッピ川、1993 年)で、破堤口の流量を USGS の計測と比べる | 河道の破堤 &list_channel_breach(仮想壁面。全壊した辺の扱い f_br_flow)、規定底面運動 fn_bedmotion(解像堤防)、掃流砂と浮遊砂 fn_geomorph、区間流入、水位規定、測線・プローブ |
| [teton_dam/](teton_dam/) | 1976 年の米国のティートンダムの決壊の洪水を計算し、到達時刻・水位・浸水の範囲を現地の記録と比べる | 浅水流、内部ソース &list_bound_source(ダムから出る流量)、河道マスク fn_rw・河道幅 fn_width(川と峡谷の谷底)、1 セルの盛土を越える流れ f_overfall(&list_enc)、粗度のマップ fn_rn、土へのしみ込み fn_gwflow(Green-Ampt。2 ケースだけ)、状態の保存と復元 f_state_save・f_state_restore(助走と段つなぎ)、プローブ・測線 |
| [dambreak_bend/](dambreak_bend/) | 直角に曲がる水路のダム破壊流の実験(Soares Frazão ら 2002)で、前縁・水面・遡る段波を計測と比べる | 段を越える流れ f_overfall・前縁の流速 f_front_velocity(&list_enc)、領域マスク(水路と貯水槽)、初期水深 fn_hinit(貯水槽)、水路の終わりの段落ちと自由流出 f_bc_n、プローブ |
| [toce_urban/](toce_urban/) | 建物群を洪水が流れる水理実験(Testa ら 2007)の 12 実験を水深計と比べ、格子幅と向きの影響を見る | 浅水流(建物と側壁は領域マスクの穴)、内部ソース(流入部の帯)、水位規定の完全排水口、プローブ |
| [embankment_flume/](embankment_flume/) | 道路の盛土を越える流量と上流の水位を、縮尺 1/9 の水路実験(Kindsvater 1964)と比べる | 段を越える流れ f_overfall・急斜面の重力の補正 f_gravity_correction(&list_enc)、仮想壁面 fn_rw と越流の係数 bank_cw(&list_channel)、区間流入、水位規定、プローブ |
| [culvert_flume/](culvert_flume/) | 箱形カルバートの流量と上流の水位を、縮尺 1/6 の水路実験(Charbeneau ら 2004)と比べる | 内部水理構造物(カルバートの流入損失係数 culv_ce・堰の係数・流量の台帳)、区間流入の階段状の流量、水位規定の完全排水口、プローブ |
| [qanat/](qanat/) | 山麓の扇状地の地下水を集めるカナート(横坑)の湧出と、近くの揚水井でそれが細り枯れる過程を見る | 管路連続体層 f_gwconduit(交換能のマップ fn_gwc_leak・開放の吐口 fn_gwc_outfall)、層2 f_gwlayer2、井戸揚水 f_gwpump |
| [sewer_hybrid/](sewer_hybrid/) | 幹線 1 本と枝管網を同じ管路連続体層で表し、都市の雨水が下水道を流れて噴出・排水される様子を見る模式実験 | 管路連続体層 f_gwconduit |
| [underground_mall/](underground_mall/) | 地上の氾濫が階段と斜路から地下街・駅・駐車場の各階へ広がる順序と、止水板の効果を見る | 内部水理構造物(カルバート・堰の係数 culv_cw・開度ルール culv_gate_rule・流量の台帳)、展開配置の領域マスク、区間流入 |
| [coastal_compound_flood/](coastal_compound_flood/) | 高潮で吐口が閉じ、下水道を通った雨水が低地の枡から噴き出す町の浸水を、豪雨・高潮・高い地下水位を重ねて見る | 管路連続体層 f_gwconduit(海域吐口 fn_gwc_outfall)、管路から汲むポンプ f_pump_src、潮位 fn_tide と防潮堤、Green-Ampt |
| [street_washoff/](street_washoff/) | 実物大の街路の実験(Naves ら 2020)で、路面の土砂の洗い出しと桝へ入る水の濁りを計測と比べる | 水質 fn_wq(初期プール fn_wq_bd0・雨滴型 wq_wash_kr・せん断型 wq_wash_kf の洗い出し・プールの成分 wq_pool_frac・雨の標識 wq_rain_conc)、降雨の分布 fn_prmap、初期損失 f_icmodel = 2、水位規定セル(雨水桝) |
| [canal_tracer/](canal_tracer/) | 運河のトレーサ実験(1960 年)で、流した物質の到達時刻・ピークの濃度・通過時間を計測と比べる | 水質 fn_wq(点源の時系列 wq_pt_series・川の分散 wq_disp_l・wq_disp_t)、輸送のスキーム f_scalar_scheme、運ぶ流量の組み替え f_scalar_flux、水位規定セル &list_bound_stage、岸の斜面のエッジ水深 f_hcap_upwind = 3、プローブと測線 |
| [missouri_dye/](missouri_dye/) | 緩く曲がる川の染料の試験(ミズーリ川、1967 年)で、川幅の方向への広がりを 10 km 先まで計測と比べる | 水質 fn_wq(点源 wq_pt_cell・川の分散 wq_disp_t)、運ぶ流量の組み替え f_scalar_flux、区間流入 &list_bound_inflow、水位規定セル &list_bound_stage、岸の斜面のエッジ水深 f_hcap_upwind = 3、川に沿ってまっすぐに伸ばした長方形の格子 |
| [spill_intake/](spill_intake/) | 川の水質事故で、汚染が取水口に届く時刻・濃さと取水を止める時間を、岸・流量・ダムの放流を変えて比べる | 水質 fn_wq(点源の時系列 wq_pt_series・川の分散 wq_disp_t)、区間流入 &list_bound_inflow(流量とダムの放流)、水位規定セル &list_bound_stage(取水堰)、岸の斜面のエッジ水深 f_hcap_upwind = 3、プローブと測線 |
| [first_flush/](first_flush/) | 市街地の初期雨水をためる量と、貯留槽の置き場所で、川へ出る汚れがどれだけ減るかを比べる | 水質 fn_wq(初期プール fn_wq_bd0・雨滴型 wq_wash_kr の洗い出し・プールの成分 wq_pool_frac)、ため池 fn_rscap(貯留槽)、サブグリッド河道幅 fn_width(側溝と水路)、初期損失 f_icmodel = 2、測線 |
| [catchment_metal/](catchment_metal/) | 流域の重金属(鉱山の排水・農地の負荷)の行き先と川の濃度を、機構を一つずつ加えて比べ、ため池と蒸発散の効果を見る | 水質 fn_wq(点源・面源・浸透同伴・遅延化 wq_rg・沈降 wq_vs・再懸濁 wq_wash_kf)、Green-Ampt、地下水の側方流、蒸発散 fn_evap |
| [irrigation_salt/](irrigation_salt/) | 灌漑水の塩が 30 年かけて農地の土にたまる過程と、排水路・多めの灌漑の効果を、時間の圧縮で見る | 水質 fn_wq(降雨中濃度 wq_rain_conc・浸透同伴)、蒸発散 fn_evap(evap_hglim)、Green-Ampt、地下水の側方流、水位規定セル、時間の圧縮 |
| [terminal_lake/](terminal_lake/) | 流入が減った出口のない湖が縮んで濃くなり、陸地に残った塩が、水位が戻ると溶ける過程を見る | 水質 fn_wq(水平の混合 wq_diff・溶解度 wq_csat・溶解の速さ wq_kdis)、蒸発散 fn_evap、内部ソース、時間の圧縮 |
| [estuary_barrage/](estuary_barrage/) | 感潮河川を遡上する塩水くさびと、河床から周辺の帯水層への塩水侵入に、河口堰の有無が与える影響を見る | 淡塩2層 fn_salt(地表の塩水層・地下の塩水 zone・交換の淡塩配分 f_salt_exch)、潮位、Green-Ampt、地下水の側方流、河床交換能 f_gwbed |
| [coastal_salinity_recovery/](coastal_salinity_recovery/) | 津波で浸水した低地の地表の浸水は数日で消えても、しみ込んだ海水は帯水層に何年も残ることを見る | 淡塩2層 fn_salt(地表の塩水層・地下の塩水 zone・構造物による塩水層の転送 f_salt_struct・塩水の台帳 salt.csv)、潮位、構造物のポンプ、Green-Ampt、地下水の側方流、井戸揚水、再開による段の連結、時間の圧縮 |
| [freshlens_lab/](freshlens_lab/) | 淡水レンズを作る室内実験(石田ら 2016)の界面の降下を計算と比べ、仮定した値の影響を見る | 淡塩2層 fn_salt(地下の塩水 zone・海側境界)、地下水の側方流、Green-Ampt |
| [freshlens_island/](freshlens_island/) | 多良間島に似せた島の淡水レンズを観測の塩淡境界と比べ、海面上昇の影響を 3 通りの島で試す | 淡塩2層 fn_salt(地下の塩水 zone・海側境界・塩水の台帳 salt.csv)、潮位 fn_tide、地下水の側方流、Green-Ampt、再開による分岐 f_state_restore |
| [tidal_aquifer/](tidal_aquifer/) | 沿岸帯水層に潮汐が伝わる様子と潮汐法、地下ダムの止水壁を挟む潮汐応答と内陸側に残る塩水を見る | 淡塩2層 fn_salt(地下の塩水 zone・海側境界・止水壁の敷居 f_salt_sill)、潮位 fn_tide、地下水の側方流、止水壁(土層厚 fn_sd)、井戸揚水 f_gwpump、再開による分岐 f_state_restore |
| [subsurface_dam/](subsurface_dam/) | 沖縄の地下ダムで、海から止水壁の内陸側へ伝わる潮汐を観測と比べ、壁の漏れをどこまで読めるかを調べる | 地下水の薄い止水壁 f_gwwall(漏水係数・天端)、地下水の側方流 f_gwlateral、水位規定セル &list_bound_stage(海の潮位・観測の水位)、初期の飽和度 gw_sat0 |
| [ashfall_lahar/](ashfall_lahar/) | 降灰で浸透能が下がった斜面の雨が灰を削って泥流になり、扇状地に堆積する過程と、砂防堰堤の効果を見る | 土石流 f_debris(地下水計算と併用する間隙水 f_dbwet=2)、Green-Ampt の浸透能、降雨、砂防堰堤(地形)、4 近傍化 p_diagratio |
| [debris_fan/](debris_fan/) | 斜面崩壊から始まる土石流が扇状地の住宅地に堆積する過程を、格子幅・谷の向き・8 近傍と 4 近傍を変えて比べる | 土石流 f_debris(高橋・中川)、瞬時流動化 fn_dbinit、最大流動深・流体力の出力、4 近傍の対照 p_diagratio |
| [debris_dam/](debris_dam/) | 豪雨の斜面崩壊から天然ダムの形成と湛水(前半)、越流・決壊・下流の洪水(後半)を、保存と再開で続けてつなぐ | 斜面安定判定 f_slide、土石流 f_debris(高橋・中川)+ 掃流砂 f_fluvial、混合粒径 f_bedmix と侵食の選択子 f_dbsel、Green-Ampt、家屋破壊 fn_bldgdebris、カルバート、保存と再開 f_state_restore = 2 |
| [debris_fan_flume/](debris_fan_flume/) | 混合粒径の土石流が扇状地をつくり、清水が侵食する水路実験(高橋・中川・山敷 1991)を計算して、図の読み取りと比べる | 土石流 f_debris(高橋・中川)と混合粒径 f_bedmix の併用、侵食を動ける粒径階に限る選択子 f_dbsel、土石流のない構成への復元(交互計算)、区間流入、領域マスク |
| [joganji_flume/](joganji_flume/) | 国総研の常願寺川 1/100 移動床模型を混合粒径で計算し、水位・河床の変化・表層の粒度を計測と比べ、単一粒径とも並べる | 混合粒径 f_bedmix(粒径階ごとの給砂 fn_inflow_qbmix)、掃流砂 f_fluvial、安息角崩落 f_repose、区間流入の流量の時系列 |
| [bridge_wood_jam/](bridge_wood_jam/) | 出水の流木が橋に詰まって上流が堰き上がり、あふれた水が橋を迂回して氾濫原を流れる過程と、捕捉の仮定による結果の幅を見る | 流木 fn_driftwood(構造物での捕捉と集積 fn_dwtrap・dw_jamgrow、集積の抵抗 f_dwjam・dw_jamphi)、区間流入の時系列、プローブと測線 |
| [woodjam_flume/](woodjam_flume/) | 流木の集積による堰上げを、水路実験(Schalko 2018)と比べ、集積のでき方ごとの抵抗の係数の目安を出す | 流木 fn_driftwood(集積の抵抗 f_dwjam・dw_jamcd・dw_jamphi、捕捉 fn_dwtrap)、区間流入 &list_bound_inflow・水位規定セル &list_bound_stage、領域マスク |
| [timberyard/](timberyard/) | 高潮で貯木場の材木が流れ出し、防潮壁を越えて市街地へ入る過程(伊勢湾台風型)と、流出対策の効果を見る | 流木 fn_driftwood(水理的流失・堆積・再流動)、建物空隙率 fn_gv、潮位 fn_tide |
| [tsunami_town/](tsunami_town/) | 津波で木造家屋が壊れ、瓦礫が内陸へ運ばれて積もり、引き波で海へ出る過程と、防潮堤かさ上げの効果を見る | 家屋破壊・瓦礫 fn_bldgdebris(浸水深判定・空隙率への帰還)、建物空隙率 fn_gv、潮位 fn_tide、流木 fn_driftwood(補足) |
| [tsunami_debris/](tsunami_debris/) | 津波に流される箱の群れの水槽実験(Rueben ら 2014)を計算し、瓦礫と、1 個ずつ動かした箱の位置を計測と比べる | 家屋破壊・瓦礫 fn_bldgdebris(水深の判定 f_bdcrit = 1、停止 bd_wstop と再流動 bd_wfloat)、水位規定セル &list_bound_stage、砕石の空隙率 fn_gv と抵抗 fn_vegdrag1、領域マスク(固定の箱)、段波の先端 f_front_velocity の感度、プローブ、BMI で箱を 1 個ずつ動かす見本 drift_bodies.py |
| [moored_ship/](moored_ship/) | 桟橋に係留した船の模型に津波の往復流を当てる実験(米山ら 2010)で、船の動きと綱の張力を計測と比べる | BMI で船を 1 隻ずつ動かす見本 drift_ships.py(向きと水深で変わる力・係留索・杭の桟橋・綱の切断)、両端の列の湧き出し・吸い込み &list_bound_source で作る往復流、傾けた初期水位 fn_hinit |
| [drifting_ships/](drifting_ships/) | 湾に浮かべた船の模型の群れに津波を当てる実験(許ら 2015)で、船の行き先の割合を実験と比べる | BMI で船を 1 隻ずつ動かす見本 drift_ships.py(1 回の流れに多数の船を載せる group、多数回の計算 --trials、割合の地図 --map)、漂流物の行き先の確率 fn_drifters、瓦礫 fn_bldgdebris、造波板の流量 &list_bound_source、側壁のマスク |
| [tsunami_fault/](tsunami_fault/) | 断層パラメータから海底変位を作って津波を起こし、静水圧・瞬時変位・非静水圧の違いと座標指定を比べる | 規定底面運動 fn_bedmotion、utils/fault2disp |
| [tsunami_coast/](tsunami_coast/) | 断層運動による沿岸の沈降・隆起と沖からの津波の到達の時間差が、沈降した湾奥平野の浸水をどう変えるかを見る | 規定底面運動 fn_bedmotion |
| [landslide_tsunami/](landslide_tsunami/) | 陸上崩壊・海底地滑り・土石流が水域に突入して起こす津波の発生と伝播を、4 パターンと非静水圧版で比べる | 動く底層 f_bedslide、非静水圧補正 |
| [tsunami_meander/](tsunami_meander/) | 蛇行水路を遡る段波の水理実験(小林ら 2019・2021)を静水圧と非静水圧で計算し、岸沿いの波高を計測と比べる | 領域マスク(格子の階段の側壁)、初期水位の分布 fn_hinit、非静水圧補正 f_nonhydrostatic・鉛直加速度の移流項 f_nh_advection、プローブ |
| [monai_valley/](monai_valley/) | 奥尻島モナイの谷を駆け上がった津波の模型実験(Matsuyama・Tanaka 2001)で、水位と遡上高を計測と比べる | 水位規定セル &list_bound_stage(沖の波)、ネスティング fn_nest(谷のまわり)、非静水圧補正 f_nonhydrostatic と砕波の扱い f_nh_breaking、粗度・格子・沖の境界の感度、プローブ |
| [okushiri_tsunami/](okushiri_tsunami/) | 1993 年の奥尻島の津波を波源から海岸まで入れ子の格子で計算し、現地の遡上高・検潮記録と比べる | ネスティング fn_nest(450 → 150 → 50 m。モナイの谷は 5.6 m まで)、初期水位の分布 fn_hinit(地盤の変位)、長波放射の境界 f_bc_* = 2、格子・粗度・地盤の動かし方の感度、プローブ |
| [tsunami_harbor/](tsunami_harbor/) | 港に入る津波の水理実験(藤井ら 2009)を計算し、港の水位・流速と防波堤のまわりの地形変化を計測と比べる | 掃流砂 f_fluvial(芦田・道上の式)+ 浮遊砂 f_suspend(板倉・岸の式と、係数を校正する線形の式 f_esform)、移動床の範囲の土層厚 fn_sd、水位規定セル &list_bound_stage、領域マスク(防波堤)、プローブ、二次流の項(f_secflow・susp_secflow・sec_sat)と沈降の係数(f_suspbeta)の感度 |
| [tsunami_dune/](tsunami_dune/) | 津波が砂の海底と砂丘を削って陸に積もらせる大型水路の実験(Yoshii ら 2017・2018)を計算し、計測と比べる | 掃流砂 f_fluvial(芦田・道上の式)+ 浮遊砂 f_suspend(板倉・岸の式と van Rijn の巻き上げ関数。f_esform)、濃度の鉛直分布から求める沈降の係数 f_suspbeta、固定床の範囲の土層厚 fn_sd、水位規定セル &list_bound_stage、プローブ、砂粒の粗度の感度(sed_rn) |
| [tsunami_deposit/](tsunami_deposit/) | 津波が砂浜と海底の砂・泥を低地に積もらせる断面で、海岸堤防と海岸林が堆積の量と範囲をどう減らすかを見る | 掃流砂 f_fluvial + 浮遊砂 f_suspend、砂粒の粗度 sed_rn、沈降の係数 f_suspbeta、海岸堤防 fn_seaside・fn_seawall、樹木・樹林の抵抗 fn_vegdrag1、水質の物質で表す泥(沈降 wq_vs・洗い出し wq_wash_kf)、初期水位の分布 fn_hinit、長波放射 f_bc_w |
| [tsunami_treeloss/](tsunami_treeloss/) | 津波で海岸林の林床が掘れて木が倒れ、流される過程を計算し、波の高さと林床の状態で残る木がどう変わるかを見る | 木の流出と倒伏 fn_vegloss(根の強さ vl_mcrit・根の深さ fn_vl_droot)、幹の後流の乱れ fn_vegturb、樹木・樹林の抵抗 fn_vegdrag1、掃流砂 f_fluvial + 浮遊砂 f_suspend、流木 fn_driftwood、長波の放射条件と基準水位 f_bc_w = 2・bc_eta_w |
| [tsunami_mangrove/](tsunami_mangrove/) | マングローブの模型林が津波を弱める水理実験(Tomiczek ら 2020)で、林の背後の水深と建物の力を計測と比べる | 樹木・樹林の抵抗 fn_vegdrag1〜3・fn_vegtop1〜3(根と幹の 3 層)、領域マスク(建物の模型)、水位規定セル &list_bound_stage、自由流出 f_bc_e、プローブ |
| [estuary_compound/](estuary_compound/) | 1 つの河口で洪水・高潮・高波・津波を重ね、水位と波が、1 つずつの足し算とどう違うかを見る | 浅水流(解く海 f_htype、水位規定セル &list_bound_stage、区間流入 &list_bound_inflow、段波の先頭の粘性 f_bore_visc)、沿岸の波浪場 fn_wavefield(波の外力 wf_flow、流れによる波の変化 f_wf_current、砕波による水平混合 wf_break_visc)、初期水位の分布 fn_hinit |
| [rip_current/](rip_current/) | 沿岸砂州の溝と波状の汀線の湾入部に立つ離岸流を、波と流れの片方向・双方向の結合で比べる | 沿岸の波浪場 fn_wavefield(波の外力 wf_flow、流れによる波の変化 f_wf_current、砕波による水平混合 wf_break_visc、反射の辺 wf_bc_side)、背景粘性 f_diffusion_term |
| [rip_current_lab/](rip_current_lab/) | 溝のある沿岸砂州の水槽実験(Haller ら 2002)を計算し、離岸流の速さと波高・平均水位を計測と比べる | 沿岸の波浪場 fn_wavefield(規則波 wf_wavetype、波の外力 wf_flow、流れによる波の変化 f_wf_current、反射の辺 wf_bc_side)、背景粘性 f_diffusion_term |
| [longshore_lab/](longshore_lab/) | 斜めの波が起こす沿岸流の水槽実験(Hamilton・Ebersole 2001)を計算し、流速・波高・水位を計測と比べる | 沿岸の波浪場 fn_wavefield(波の外力 wf_flow、砕波による水平混合 wf_break_visc、方向ビン wf_ntheta、側方 Neumann の辺 wf_bc_side)、水槽のポンプの循環(区間流入 &list_bound_inflow と負の内部ソース &list_bound_source) |
| [meander/](meander/) | 氾濫原の正弦波状の河道が蛇行を発達させる過程。外岸の後退、内岸砂州の成長・定着と氾濫原化を見る | 掃流砂の方向補正 fluv_slope・f_secflow、側岸侵食 f_berode、安息角崩落 f_repose、定着 f_fixation、給砂 |
| [meander_cutoff/](meander_cutoff/) | 蛇行ループが出水で陸を越える流れや河岸の後退だけで短絡し、旧河道が滞水域になって埋まり始める過程を見る | 同上 + 崩落土塊 f_rockfall、区間流入の時系列 |
| [delta/](delta/) | 給砂河川が海盆に作る河口デルタ。砂泥比・出水と植生・波・潮汐を一つずつ加え、型ごとに要る機構と形の違いを見る | 容量給砂 fluv_bcfeed、浮遊泥 f_bedfines、定着 f_fixation、沿岸漂砂 fn_wave、波浪場 fn_wavefield、潮位 fn_tide |
| [reservoir_sediment/](reservoir_sediment/) | ダム貯水池の 20 年の堆砂(デルタの前進・容量の減り方)と、ゲートを開けた排砂・毎年の排砂で保てる容量を見る | 掃流砂 f_fluvial(fluv_slope・fluv_stepcap)+ 浮遊土砂 f_suspend・f_bedfines、安息角崩落 f_repose、地形の時間の倍率 morfac、規定底面運動のゲート fn_bedmotion、保存と再開 f_state_restore = 2 |
| [sediment_bypass/](sediment_bypass/) | 土砂バイパストンネルで池の堆砂がどれだけ減るかを、トンネルの容量を超える大出水の有無で比べる | 掃流砂 f_fluvial + 浮遊土砂 f_suspend・f_bedfines、分派堰とトンネル(地形の溝)、地形の時間の倍率 morfac、流量と給砂の時系列 fn_inflow_val・fn_inflow_qb |
| [badland/](badland/) | 台地と急崖への降雨で谷が刻まれるバッドランドの形成。谷の自己形成と谷間隔の選択則、鋭い稜線の発達を見る | 乾式斜面侵食 f_splash(spl_lc・spl_zbase) |
| [badland_storm/](badland_storm/) | 浸透能が低く豪雨時だけ表面流が現れる崖で、乾式侵食が止まるか、ガリー網に変わるかを見る(badland の対照) | f_splash + f_wash・f_suspend、Green-Ampt、降雨時系列 |
| [badland_round/](badland_round/) | 稜線が丸い膨潤粘土型のバッドランド。下刻とクリープの比が決める長さ尺度より低い丘からドーム状になることを見る | f_splash + f_creep(+ spl_strata)、Green-Ampt |
| [mesa/](mesa/) | キャップロックが平らな頂と垂直な崖を保ち、崖の平行後退で台地がメサ → ビュート → 尖塔へ縮む過程を見る | f_splash(spl_strata・spl_ksat)+ f_creep + f_rockfall(rf_rc・rf_fface)、Green-Ampt |
| [karst/](karst/) | 石灰岩台地のドリーネ群の形成。窪みに集まり吸込穴から地下へ消える水が、その場所を選択的に深める過程を見る | 石灰岩の溶食 f_dissol、管路連続体層(吸込穴)、Green-Ampt、周期強制 t_cycle_c |
| [tower_karst/](tower_karst/) | 平野に残る裸岩の塔(タワーカルスト)。平野と裾だけが溶けて塔の比高が増し、裾に堀と穴ができる過程を見る | 石灰岩の溶食 f_dissol(dissol_lat)、岩盤の崩落 f_rockfall、Green-Ampt の浸透能マップ、周期強制 |
| [stone_forest/](stone_forest/) | 節理に沿って溶けた石灰岩台地が柱と溝に分かれる石林。溝が深まり、壁の崩落で柱の高さが頭打ちになる過程を見る | 石灰岩の溶食 f_dissol(fn_dissol の倍率)、基岩の崩落 f_rockfall(rf_bedrock)、崖錐の溶食、準定常強制 |
| [bedrock_cover/](bedrock_cover/) | 山地渓流の岩盤河道で、給砂の量・時期・初期の被覆が下刻を促すか妨げるか(道具と被覆の効果)を見る | 流水による岩盤下刻 f_rockinc(剥離・被覆・研磨)、掃流砂 f_fluvial、区間流入の給砂 inflow_qb |
| [mountain_valley/](mountain_valley/) | 隆起する山地の V 字谷で、風化・クリープの斜面と岩盤下刻の渓流を同時に動かし、定常の谷の形を見る | 風化 f_wthr(fn_wthr)、深さ依存クリープ creep_hstar、流水による岩盤下刻 f_rockinc、掃流砂 f_fluvial、分布隆起 fn_uplift |
| [debris_bedrock/](debris_bedrock/) | 渓流に流した土石流が岩盤をどこでどれだけ削るか、土石流の頻度が渓流の定常勾配をどう変えるかを見る | 土石流 f_debris(高橋・中川、クーロン + Manning)、土石流による岩盤侵食 f_rockinc の rock_kdb |
| [shield_volcano/](shield_volcano/) | 断続的な噴火の溶岩流が重なって楯状火山が育つ過程と、形を決めるのが降伏応力であることを見る(補足に溶岩ドーム) | 溶岩流 fn_lavaflow(複数噴火口 lv_cell・lv_val、Bingham 降伏応力 lv_tauy、固化 lv_wsol・lv_vsol) |
| [stratovolcano/](stratovolcano/) | 溶岩流・降灰・豪雨の侵食を 10 回繰り返して成層火山を作り、噴火の仕方と侵食で形と内部の層がどう変わるかを見る | 溶岩流 fn_lavaflow(温度モード f_lvtemp)、降灰は前処理、Green-Ampt、掃流砂 f_fluvial + morfac、段をつなぐドライバ |
| [lava_lab/](lava_lab/) | 斜面を下る粘い流れが障害物に当たる室内実験(Dietterich ら 2015)で、前縁と手前の厚さを計測と比べる | 溶岩流 fn_lavaflow(等温の Newton 流体、障害物の段、8 近傍と 4 近傍 lv_diagratio)、斜面に沿った座標の入力 |
| [snow_avalanche/](snow_avalanche/) | 沢を下る流れ型雪崩が走路の雪を取り込んで大きくなり扇状地に堆積する過程と、誘導堤の効果・連行の与え方の限界を見る | 土石流 f_debris の雪への援用(Voellmy 則 f_dbres=4、連行 f_dbed=4・5、運動量 f_dbmom=1、瞬時流動化 fn_dbinit)、誘導堤(地形) |
| [glacier_valley/](glacier_valley/) | 川の V 字谷に氷河を育て、6000 年の侵食が集まる場所と速さを見る。補足に侵食 10 倍の計算で凹地・湖・懸谷を見る | 氷河 fn_glacier(質量収支・雪崩 f_glava・SIA 流動 f_glflow・滑動 f_glslide・侵食 f_glero)、積雪、時間加速 gl_morfac |
| [nest_reflect/](nest_reflect/) | 比 3・5 の双方向ネスト格子の界面をガウス波が横切るときの誤差と反射率を、一様細格子と比べて確かめる | ネスティング fn_nest(docs/users_guide/nest.md) |

## 複数プロセスの連鎖の例

ENCflow の特徴である「複数プロセスを 1 つの計算で連鎖させる」設定の
見本です(章を読んだ後の参考に)。

- 津波 → 家屋破壊 → 瓦礫の運搬・堆積 → 引き波で海へ(防潮堤・開口部の閉鎖で変わる): [tsunami_town/](tsunami_town/)。
- 高潮 → 貯木場の材木の流出 → 市街地への流入・堆積(対策で変わる): [timberyard/](timberyard/)。
- 出水 → 流木の発生 → 橋での集積 → 堰上げ → 氾濫原への氾濫・橋の迂回(捕捉の仮定で変わる): [bridge_wood_jam/](bridge_wood_jam/)。
- 流木の集積(でき方・枝葉の割合・詰まり方)→ 流れの抵抗 → 上流の水位の上昇(水路実験の計測との比較。既定の係数は、枝葉と一緒に流れてきて溜まった集積に合い、箱形に詰めた集積では低く出る): [woodjam_flume/](woodjam_flume/)。
- 降灰 → 浸透能の低下 → 降雨 → 泥流 → 扇状地の堆積(砂防堰堤で捕捉): [ashfall_lahar/](ashfall_lahar/)。
- 降雨 → 乾式侵食 → 地形発達: [badland/](badland/)。
- 豪雨 → 浸透能を超えた表面流 → 崖の乾式侵食とガリー侵食の競合: [badland_storm/](badland_storm/)。
- 降雨 → 下刻とクリープの競合 → 丸い稜線・ドーム状の丘: [badland_round/](badland_round/)。
- 降雨 → 軟層の侵食 → キャップロックの崖の後退 → メサ → ビュート: [mesa/](mesa/)。
- 豪雨 → 湛水 → 吸込穴 → 溶食 → ドリーネ: [karst/](karst/)。
- 裸岩の塔 → 裾の溶食 → 崩落 → 塔の後退: [tower_karst/](tower_karst/)。節理に沿った溶解 → 溝 → 柱 → 壁の崩落: [stone_forest/](stone_forest/)。
- 給砂 → 被覆と道具 → 岩盤の下刻: [bedrock_cover/](bedrock_cover/)。
- 隆起 → 風化 → クリープ → 渓流の被覆と下刻 → 定常の谷: [mountain_valley/](mountain_valley/)。
- 土石流 → 堆積層の剥離 → 岩盤の侵食 → 頻度ごとの定常勾配: [debris_bedrock/](debris_bedrock/)。
- 断続的な噴火 → 溶岩流 → 停止・固化 → 地形の積み重ね → 楯状火山: [shield_volcano/](shield_volcano/)。
- 溶岩流 → 灰の埋没 → 降灰 → 豪雨の侵食 → 麓への再堆積 の繰り返し → 成層火山: [stratovolcano/](stratovolcano/)。
- 斜面の穴から出続ける粘い流れ → 斜面を下る広がり → 障害物の手前の盛り上がり → 左右へ分かれる流れ(室内実験の計測との比較。障害物のない斜面の厚さは合い、障害物の手前の厚さは小さく、前縁は遅く出る): [lava_lab/](lava_lab/)。
- 降雪 → 氷化 → 氷河の流動・滑動 → 氷河侵食 → (長い時間では)閉じた凹地と湖・懸谷の段、侵食による氷河の短縮: [glacier_valley/](glacier_valley/)。
- 断層 → 津波 → 浸水: [tsunami_fault/](tsunami_fault/)、[tsunami_coast/](tsunami_coast/)。
- ゲート急開の段波 → 蛇行水路の伝播 → 外岸の波高(水理実験の計測との比較。静水圧と非静水圧の使い分け): [tsunami_meander/](tsunami_meander/)。
- 引き波で始まる津波 → 島のまわりの屈折と回り込み → 狭い谷への集中と遡上(模型実験の計測との比較。谷の奥の遡上高は、谷を細かい格子にするほど高くなる): [monai_valley/](monai_valley/)。
- 断層による海底の隆起と島の沈下 → 津波 → 島への到達と回り込み → 海岸ごとの遡上(現地の計測との比較。島の全体の平均は合い、東の海岸で高く、北の海岸と狭い谷の奥で低い): [okushiri_tsunami/](okushiri_tsunami/)。
- 津波の段波 → 防波堤の堤頭の渦 → 港の中の循環流 → 港口の侵食・港の中の堆積・沖への持ち出し(水理実験の計測との比較。巻き上げの式と係数の校正。渦の中心の堆積は表せず、浮遊砂の二次流の輸送を足すと集まりすぎる): [tsunami_harbor/](tsunami_harbor/)。
- 津波 → 海底と砂丘の砂の巻き上げ → 遡上の先端とともに陸の奥へ → 流れが弱まって沈む → 津波堆積物(水理実験の計測との比較。巻き上げの式と沈降の係数の選び方で、濃度・砂丘の背後の洗掘と、奥へ運ばれる量のどちらが合うかが入れ替わる): [tsunami_dune/](tsunami_dune/)。
- 津波 → 砂浜・浜堤の侵食と沖の泥の巻き上げ → 海岸堤防の越流・海岸林の抵抗 → 低地の堆積(堤防と海岸林で減る割合と、砂の計算の設定による量の幅): [tsunami_deposit/](tsunami_deposit/)。
- 津波 → 幹のまわりの乱れによる林床の侵食 → 根の支えの減少 → 倒木 → 抵抗の減った所への流れの集中 → 倒木の広がりと流木(波の高さと、林床が掘れるかどうかで変わる): [tsunami_treeloss/](tsunami_treeloss/)。
- 津波の段波 → 斜面の上端の樹林(根と幹の抗力)→ 林の中で遅くなる流れと林の前への反射 → 林の背後の建物に届く水深と力(水理実験の計測との比較。樹林なしでは建物の前面の噴き上がりを表せず、林の背後の水深を 2 倍以上に見積もる): [tsunami_mangrove/](tsunami_mangrove/)。
- 津波の段波 → 平らな面に並んだ箱が浮いて流される → 奥の砕石の手前で止まる → 引き波で沖へ戻る(水槽実験の計測との比較。計算の瓦礫は水と同じ速さで動くので、岸へ向かう間は箱より早く着き、戻る間の速さは合う。BMI で箱を 1 個ずつ動かすと、岸へ向かう動きが合う): [tsunami_debris/](tsunami_debris/)。
- 津波の引き波 → 係留された船が桟橋から離れ、綱が張る → 押し波で桟橋へ戻る(模型実験の計測との比較。綱が破断荷重を超えるかどうかはほぼ合い、張力は小さく出る。弱い綱なら切れて流される): [moored_ship/](moored_ship/)。
- 津波 → 湾を出入りする流れ → 係留されていない船の漂流 → 沖への流出・浅い所への座礁(模型実験の計測との比較。船が座礁する浅い条件では行き先の傾向が合い、座礁しない深い条件では沖へ出る船が大きく不足する): [drifting_ships/](drifting_ships/)。
- 洪水と高潮 → 川の水面の傾きが緩み、水位は足し算より低くなる → 高潮で深くなった浜と河口へ高い波が入る → 砕波が河口の水位を上げる(洪水と満潮で深くなった川では、津波が弱まらずに奥まで上り、こちらは足し算より高くなる): [estuary_compound/](estuary_compound/)。
- 波の砕波 → 岸沿いの平均水位の上がり方の違い → 溝・湾入部へ集まる沿岸方向の流れ → 離岸流 → 流れに逆らう波の高まりと砕波が離岸流を押し戻す(波と流れの結合の選び方で離岸流の速さが大きく違う。水槽実験の計測との比較): [rip_current/](rip_current/)、[rip_current_lab/](rip_current_lab/)。
- 斜めに寄せる波の砕波 → 岸に沿う力 → 沿岸流 → 底面の摩擦との釣り合い(大型水槽の実験の計測との比較。どこまでも続く海浜として計算すると沖へ広がりすぎ、水槽の両端とポンプごと計算すると計測に近づく): [longshore_lab/](longshore_lab/)。
- ダムの決壊 → 峡谷を抜ける急な出水 → 平野への広がり → 川に沿って下るうちに小さくなる洪水(現地の到達時刻・水位・浸水範囲の記録との比較): [teton_dam/](teton_dam/)。
- ダム破壊 → 乾いた水路を進む前縁 → 直角の曲がりの外側の壁で止まって盛り上がる → 下流へ押し出される流れと、上流へ遡る段波(水路実験の計測との比較。前縁の到達は合い、段波は遅れる): [dambreak_bend/](dambreak_bend/)。
- 給水槽からの急な出水 → 谷を下る洪水 → 建物群の前の跳水 → 道の斜めの波と反射(水理実験の計測との比較。格子幅と向きへの依存): [toce_urban/](toce_urban/)。
- 川の水位の上昇 → 道路の盛土の越流 → 下流の水位の上昇 → 潜り越流と上流の水位の上昇(水路実験の計測との比較。自由越流は合い、潜り越流は流量が多めに出る): [embankment_flume/](embankment_flume/)。
- 川の流量の増加 → 道路の盛土のカルバートの流入口の水没 → 上流の水位の上昇(水路実験の計測との比較。水没しないうちは流量が少なめ、深く水没すると多めに出る): [culvert_flume/](culvert_flume/)。
- 斜面崩壊 → 水域突入 → 津波: [landslide_tsunami/](landslide_tsunami/)。
- 洪水 → 越水 → 破堤 → 氾濫 → 家屋の流失(二線堤で止める): [levee_breach/](levee_breach/)。
- 越水 → 砂の堤防の決壊(幅は計測の値)→ 破堤口の流れと底の洗掘 → 水路の水位の低下(水路実験の計測との比較。破堤口が広がった後の流量は計測より 0〜15 % 多く、直後の流量は大きく出すぎる): [breach_flume/](breach_flume/)。
- 大河川の破堤(幅は計測の値)→ 堤内地の洗掘 → 破堤口の流量の増加 → 川の水位の低下(現地の計測との比較。掘れない地盤では流量が計測の半分、測量した洗掘を与えると 1.07 倍): [breach_mississippi/](breach_mississippi/)。
- 本川の洪水 → 狭窄部で合流点の水位が上がる → 支川の背水・逆流 → 支川の低い堤防の越水 → 堤内地の浸水(ピークが重なると増える。背水区間の堤防のかさ上げ・水門と排水ポンプで変わる): [confluence_backwater/](confluence_backwater/)。
- 川の洪水 → 自然堤防・霞堤の開口・越流堤から遊水域へ → 下流の危険箇所のピークの低減と遅れ(天端の高さの良し悪しは洪水の形で入れ替わり、二山・計画超過では遊水域が先に満杯になる。越流で川の水位が下がるので、遊水地なしの水位を使う簡便な貯留計算とは越流量が大きく違う): [retention_basin/](retention_basin/)。
- 川の洪水 → 高水敷の樹林(円柱の抗力)→ 林の中で遅くなった流れが主流路へ移る → 主流路の流速の増加・林の上流のせき上げ・林の後ろの遅い流れ(野外規模の水路の計測との比較。円柱の諸元から決めた抗力では、林の中の流速を計測の 3 倍に計算する): [floodplain_forest/](floodplain_forest/)。
- 破堤口からの氾濫流 → 破堤口の前の水害防備林(円柱の抗力)→ 林の前のせき上げ・林の脇へ広がる流れ → 家屋の列の手前の流れと氾濫域の広がり(水理実験の計測との比較。乾いた床へ進む前縁が計測より遅れ、林の脇へ広がる流れを表せない): [breach_forest/](breach_forest/)。
- 湾の潮 → 狭まる川をさかのぼりながらの増幅と、底の摩擦による減衰・遅れ → 浅い所で育つ短い周期の成分 → 干潟と湿地への水の出入りで変わる潮位の形(米国の観測所の調和定数との比較。既定の設定では上流の潮が小さく、エッジ水深をそろえると近づく。4 時間周期の成分は大きく出る): [delaware_tide/](delaware_tide/)。
- 潮汐 → 塩水くさびの遡上 → 河床からの浸透 → 岸の地盤の塩水化(河口堰で遮断): [estuary_barrage/](estuary_barrage/)。
- 給砂 → 河口砂州 → 分岐 → ローブ → 植生の定着・波の沿岸漂砂・潮汐でデルタの形が変わる: [delta/](delta/)。
- 出水の土砂 → 貯水池のデルタの前進と容量の減少 → ゲートで水位を下げた排砂 → 下流への土砂(水位の下げ方・出水の大きさ・池の幅、毎年の排砂で保てる容量): [reservoir_sediment/](reservoir_sediment/)。
- 出水 → 分派堰で取り込み → 土砂バイパストンネル → ダムの下流へ(池の堆砂が減る。トンネルの容量を超える大出水では堰を越えた水が池にデルタを作る。堰より上流の河床の上昇は減らない): [sediment_bypass/](sediment_bypass/)。
- 降雨 → 下水道(管路)→ 噴出・排水: [sewer_hybrid/](sewer_hybrid/)。
- 川の氾濫 → 街路の浸水 → 地下街の出入口の階段から流入 → 駅の階段を流れ落ちて最も低いホームにたまる・斜路から地下駐車場へ(止水板で止まり、1 か所の欠けで入る): [underground_mall/](underground_mall/)。
- 豪雨 + 高潮 → 吐口の閉鎖 → 下水道を通った水の噴出 → 低地の浸水(地下水位が高いと増え、雨が先だと長引く。機場で減る): [coastal_compound_flood/](coastal_compound_flood/)。
- 豪雨 → 水田の貯留(田んぼダムの落水口で絞る)→ 排水路 → 排水機場 → 集落の内水氾濫(排水路から水田への逆流、取組の位置、格子幅と表し方で変わる): [paddy_dam/](paddy_dam/)。
- 豪雨 → 水田の貯留(田んぼダム)→ 山地と水田の流出 → 河道 → 流域の出口のピーク(水田面積率・雨・取組率で変わる。手引きの概算式との比べ): [paddy_basin/](paddy_basin/)。
- 豪雨 → 開発地の速い流出 → 開発地ごとの調整池で絞った放流・浸透施設で減る流出・出口の調節池 → 流域の出口の流量(調整池は寸法を決めた雨では効くが、小さい雨では絞れず、大きい雨では満水になる。開発前が畑だと、遅れた放流が上流の流れと重なる。浸透施設は量を減らすが、地下水位が浅いと土層が満ちて、後から来る強い雨には効かない): [detention_infiltration/](detention_infiltration/)。
- 山からの涵養 → 扇状地の地下水 → カナートの集水・湧出(揚水井で細る): [qanat/](qanat/)。
- 井戸の揚水 → 井戸のまわりの地下水位の低下が時間とともに外へ広がる → 揚水を止めると戻る(現地の揚水試験の計測との比較。試験から求めた透水係数なら、揚水の終わり(2〜18 日後)の低下は合い、汲み始めの 1〜数日は小さく、戻りは遅く出る): [pumping_test/](pumping_test/)。
- 雨 → 浸透 → 土層の側方流 → 谷の飽和域の発達・縮小 → 湧出 → 河道 → 出口の流量(等価粗度の地表流と比べる): [source_area/](source_area/)。
- 同じ雨 → 地表を流れるか、土の中か、岩の中か → 川の増え方(土と土地利用だけが違う 5 つの山。短く強い雨ではピークの高さが、長く弱い雨では増える時刻が違う): [runoff_contrast/](runoff_contrast/)。
- 雨 → 路面の土砂の洗い出し → 縁石沿いの流れ → 雨水桝へ入る初めの濃い濁り(実物大の街路の実験の計測との比較。係数 1 つでは総量は合うが初めの濃さが足りず、プールを 2 成分に分けると近づく。弱い雨で細砂が動きにくいことは表せない): [street_washoff/](street_washoff/)。
- 川への物質の流入(事故・投入)→ 流れに運ばれながら広がる → 下流の到達時刻・ピークの濃度・通過時間(運河の実験の計測との比較。短い時間の流入では、川の分散を入れないとピークが高く出すぎる。岸から入ると同じ岸の下流で濃い): [canal_tracer/](canal_tracer/)。
- 川の 1 点に入れ続けた染料 → 流れに運ばれながら川幅の方向へ広がる → 10 km 先でも、両岸の濃度は 5 倍違う: [missouri_dye/](missouri_dye/)。
- 工場から川への有害な物質の流れ込み → 岸に沿って流れ下る → 下流の取水口に届く(届く時刻は区間の水の量 ÷ 流量で決まり、濃さは同じ岸と対岸で 4 倍違う)→ 取水の停止と再開(止める時間は、流れ込みの長さと川岸のよどみで決まる。ダムの放流は、流れ込んでいる間は薄め、終わった後は速く流し去って、止める時間を縮める): [spill_intake/](spill_intake/)。
- 夕立 → 屋根・舗装・道路の汚れの洗い出し → 側溝 → 幹線の水路 → 川へ出る初めの濃い流出 → 貯留槽(汚れの多い街区から出口までの遠さと、貯留槽の置き場所で、止まる割合が 2 倍変わる): [first_flush/](first_flush/)。
- 雨 → 地表流と浸透 → 地下水の流れ → 湧出(基底流)→ 川の重金属の濃度(吸着の遅れ・ため池・粒子態の沈降・蒸発散で変わる): [catchment_metal/](catchment_metal/)。
- 洪水の水位 → 川の水が河岸の帯水層へ入る → 地下水位の上昇が谷へ広がる(川の水そのものは河岸の近くだけ)→ 水位が下がると川へゆっくり戻る → 河岸の井戸が戻る水と川から引き込む水を汲む(洪水の長さ・地盤・目詰まり・谷の幅で変わる): [river_bank_storage/](river_bank_storage/)。
- 冬の寒さと雪の降る時期 → 地面の凍り方(雪の断熱)→ 春の融雪 → 凍った地面の上をすぐ流れる水と、しみ込んで土層を通る水 → 出口の流量と地下へのしみ込み(同じ雪の量でも冬の過ごし方で変わる): [snowmelt_frost/](snowmelt_frost/)。
- 降水と気温 → 雨と雪に分かれる → 積雪が増える → 気温に応じて融ける → 雪が消える(山地の観測所の日ごとの積雪水量との比較。既定の係数では冬に融かしすぎて積雪が少なく、融雪の閾値を上げると多くの観測所で合うが、1 組の係数ではすべてに合わない): [snowpack_snotel/](snowpack_snotel/)。
- 灌漑(塩を含む水)→ 浸透 → 蒸発散(水だけが抜ける)→ 土の塩の集積 → 地下水の流れ → 排水路(届く範囲だけ塩が出る): [irrigation_salt/](irrigation_salt/)。
- 流入の減少 → 湖の縮小 → 蒸発による濃縮 → 析出 → 陸地化した湖底に残る塩 → 水位の回復 → 溶解(物質の溶解度と析出物の溶けやすさで変わる): [terminal_lake/](terminal_lake/)。
- 津波の越流 → 低地の浸水 → 排水機場による排水と、地下への浸透 → 帯水層の底にたまる塩水 → 雨の涵養と海への流出による回復(排水が遅いほど多くしみ込み、井戸の揚水は塩水を井戸へ引き寄せる): [coastal_salinity_recovery/](coastal_salinity_recovery/)。
- 雨の涵養 → 海水の上に浮かぶ淡水レンズ → 海への流出と釣り合う定常 → 海面の上昇でレンズが変わる(海岸線の後退と帯水層の底の深さで違う): [freshlens_island/](freshlens_island/)。
- 潮汐 → 帯水層の地下水位の振動(内陸ほど振幅が減り位相が遅れる)→ 潮汐法 → 地下ダムの止水壁での反射と遮断 → 乾季の揚水で越流が止まると内陸の応答が消える(壁の欠けた所の近くでは残る)→ 塩水化した帯水層に壁を造ると天端より下の塩水が残る: [tidal_aquifer/](tidal_aquifer/)。
- 海の潮位 → 帯水層を伝わる潮汐(進むほど小さく、遅くなる)→ 止水壁の漏れ(全体に一様・1 か所だけ)→ 内陸側の小さな振動(沖縄の地下ダムの観測との比較。壁までの振幅は合い、遅れは合わない。通常の壁は設計の値で観測と食い違わず、穴あき管の貫く壁は、潮汐だけでは漏れの量が分からない): [subsurface_dam/](subsurface_dam/)。
- 理論解のある降雨流出の基準問題と、格子に対する谷の向き・近傍の数の確認: [benchmark/](benchmark/)。
- 2 次元の洪水モデルの標準のベンチマーク(窪地・障害・平らな氾濫原・谷・ダム破壊・川と氾濫原・市街地の雨と下水の溢水)を、参加モデルの結果の幅・独立に解いた解・模型実験の計測と比べる: [ea_2d_benchmark/](ea_2d_benchmark/)。
- 斜面崩壊 → 土石流 → 扇状地の住宅地(格子幅・谷の向きへの依存、粗い格子での 8 近傍と 4 近傍): [debris_fan/](debris_fan/)。
- 豪雨 → 斜面崩壊 → 土石流 → 天然ダム → 湛水 → 越流 → 決壊 → 洪水 → 家屋の流失(前半の保存から決壊を続ける。仮排水路で防ぐ。決壊が急になる条件の比較): [debris_dam/](debris_dam/)。
- 給水 → 混合粒径の材料の侵食 → 土石流 → 扇状地 → 清水による侵食と表層の粗粒化(水路実験の図の読み取りとの比較。土石流の式と掃流砂の式の受け持ち): [debris_fan_flume/](debris_fan_flume/)。
- 雪崩の発生 → 沢を流下 → 走路の雪の連行 → 扇状地の堆積(誘導堤でそらす。大きい雪崩は堤を越える): [snow_avalanche/](snow_avalanche/)。
- 格子の精緻化(ネスティング): [nest_reflect/](nest_reflect/)。

計算したい現象から機能の組み合わせを引くには
[用途集](../docs/users_guide/usecases.md)、各機能の設定は
[ユーザーガイド](../docs/users_guide.md) を参照してください。
