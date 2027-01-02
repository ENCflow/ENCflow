# 用途集(現象から引く)

[ユーザーガイド目次へ](../users_guide.md)

「計算したい現象」から、使う章の組み合わせと、出発点になる例題を引くための一覧です。

- 分野ごとの表で現象を探し、「使う章」と「例題・検証」から読み始めてください。
- 「例題・検証」には、その現象を含む例題を、ほかの現象が主題の例題も含めて 1 行に 1 つ挙げ、続けてその現象を確かめる
  検証ケース(test/)を挙げています。「—」の行には、まだどちらもありません。
- 分野の分け方は目安で、同じ現象を複数の節に挙げることがあります。そうした行は、同じ要点にリンクしています。
- その現象の計算が、理論・実験・現地の観測とどこまで合い、どこが合わないかは、[検証の一覧](../validation.md)に
  分野ごとにまとめています。
- 現象名のリンクの先に、その用途の設定の要点と注意を数行でまとめています。設定の詳しい手順は各章に、
  パラメータの正確な意味は[全パラメータ索引](params_index.md)にあります。
- 土砂と地形変化は現象の種類が多いので、しくみと機能の選び方を初めから説明したページがあります
  ([見取り図](geomorph_guide.md)と、現象ごとの 5 つの入門)。土砂の要点にある「入門」のリンクは、そのページへ進みます。
- 「使う章」が「未対応」の行は、ENCflow でまだ計算できない現象です(各表の末尾)。要点に、今できる近い表し方と、
  計画中・予定なし・方針の外([基本方針](../policy.md)の範囲を超える)のどれかを書いています。

よく使う組み合わせだけを短くまとめた表は、ユーザーガイド第I部の[やりたいことから引く](../users_guide.md#やりたいことから引く)にあります。

**目次**

- [流出・地下水](#流出地下水)
- [洪水・氾濫](#洪水氾濫)
- [都市](#都市)
- [水質](#水質)
- [塩水(淡塩2層)](#塩水淡塩2層)
- [土砂・斜面](#土砂斜面)
- [流木・瓦礫](#流木瓦礫)
- [津波・高潮・波](#津波高潮波)
- [地形変化](#地形変化)
- [火山](#火山)
- [雪氷](#雪氷)

## 流出・地下水

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [降雨流出(洪水流出解析)](#uc-runoff) | [降雨流出](runoff.md)+[降雨・気象](forcing.md)+[地下水](gwflow.md) | [chichibu_flood](../../examples/chichibu_flood/README.md)<br>[benchmark](../../examples/benchmark/README.md)<br>[source_area](../../examples/source_area/README.md)<br>[runoff_contrast](../../examples/runoff_contrast/README.md)<br>[vz_tani2023](../../examples/vz_tani2023/README.md)<br>[paddy_basin](../../examples/paddy_basin/README.md)<br>[catchment_metal](../../examples/catchment_metal/README.md)<br>[detention_infiltration](../../examples/detention_infiltration/README.md)<br>[test/vshaped](../../test/vshaped/README.md)<br>[test/hillslope](../../test/hillslope/README.md)<br>[test/fricstep](../../test/fricstep/README.md) |
| [流出寄与域(谷の飽和域)の発達と縮小](#uc-source-area) | [降雨・気象](forcing.md)+[地下水](gwflow.md)+[境界条件](boundary.md) | [source_area](../../examples/source_area/README.md)<br>[test/gwtani](../../test/gwtani/README.md)<br>[test/gwlateral](../../test/gwlateral/README.md) |
| [山地斜面の降雨流出(鉛直不飽和浸透)](#uc-vz) | [鉛直不飽和浸透(VZ)流出](vz.md)+[降雨・気象](forcing.md) | [source_area](../../examples/source_area/README.md)<br>[vz_tani2023](../../examples/vz_tani2023/README.md)<br>[test/vzcol](../../test/vzcol/README.md)<br>[test/vzzone](../../test/vzzone/README.md) |
| [小流域の降雨流出(貯留関数法)](#uc-sfm) | [貯留関数法の区画流出](sfm.md)+[降雨・気象](forcing.md) | [source_area](../../examples/source_area/README.md)<br>[test/sfzone](../../test/sfzone/README.md) |
| [田んぼダムの効果](#uc-paddy) | [水田貯留](paddy.md)+[降雨・気象](forcing.md)(+[水質](wq.md)・[土砂・地形変化](geomorph.md)) | [paddy_dam](../../examples/paddy_dam/README.md)<br>[paddy_basin](../../examples/paddy_basin/README.md)<br>[test/paddy](../../test/paddy/README.md) |
| [基底流・低水の逓減](#uc-baseflow) | [地下水](gwflow.md)+[中断と再開](restart.md) | [source_area](../../examples/source_area/README.md)<br>[runoff_contrast](../../examples/runoff_contrast/README.md)<br>[catchment_metal](../../examples/catchment_metal/README.md) |
| [河川と帯水層の交換・洪水による河岸貯留](#uc-bank-storage) | [地下水](gwflow.md)+[境界条件](boundary.md)(+[水質](wq.md)) | [river_bank_storage](../../examples/river_bank_storage/README.md)<br>[estuary_barrage](../../examples/estuary_barrage/README.md)<br>[test/gwbank](../../test/gwbank/README.md)<br>[test/gwbed](../../test/gwbed/README.md) |
| [湖と帯水層の交換・湖岸の地下水位](#uc-lake-aquifer) | [構造物](structure.md#湖水位の地下水頭強制dam_gw)+[地下水](gwflow.md) | [test/lake](../../test/lake/README.md) |
| [流域水収支・地下水涵養量](#uc-water-balance) | [降雨・気象](forcing.md)+[地下水](gwflow.md) | [source_area](../../examples/source_area/README.md)<br>[catchment_metal](../../examples/catchment_metal/README.md)<br>[qanat](../../examples/qanat/README.md)<br>[test/evapdry](../../test/evapdry/README.md)<br>[test/meteo](../../test/meteo/README.md)<br>[test/petmelt](../../test/petmelt/README.md) |
| [農地の暗渠排水](#uc-tile-drain) | [地下水](gwflow.md) | — |
| [井戸揚水・地下水位の低下](#uc-well) | [地下水](gwflow.md) | [pumping_test](../../examples/pumping_test/README.md)<br>[river_bank_storage](../../examples/river_bank_storage/README.md)<br>[qanat](../../examples/qanat/README.md)<br>[coastal_salinity_recovery](../../examples/coastal_salinity_recovery/README.md)<br>[tidal_aquifer](../../examples/tidal_aquifer/README.md)<br>[test/pump](../../test/pump/README.md) |
| [カナート(横井戸)の集水と湧出](#uc-qanat) | [地下水](gwflow.md) | [qanat](../../examples/qanat/README.md) |
| [揚水による地盤沈下](#uc-subsidence) | 未対応 | — |

**要点**

<a id="uc-runoff"></a>**降雨流出(洪水流出解析)**
- 地表だけ、浸透を引く、側方流(f_gwlateral = 1)、風化基岩層(f_gwlayer2 = 1)、VZ(fn_vz)、貯留関数法(fn_sfm)のどれで表すかを、
  [降雨流出の章](runoff.md#組み方を選ぶ)の表で選ぶ。しくみは[入門](runoff_guide.md)。
- 流量が合うだけでは、どの組み方が正しいかは決まらない。土砂や水質へつなぐときは、水の道も確かめる([入門の 7 節](runoff_guide.md#physical))。

<a id="uc-source-area"></a>**流出寄与域(谷の飽和域)の発達と縮小**
- Green-Ampt と側方流(f_gwlateral = 1)。流域の出口は水位規定セル。飽和域は、地下貯留 Hg が土層の容量 sd × sy0 に
  達したセル(f_out_hg = 1 で出力)。
- 不飽和帯は解かない(浸透した水はその時刻に飽和帯へ入る)。結果は土層厚と側方の透水係数に強く依存する。

<a id="uc-vz"></a>**山地斜面の降雨流出(鉛直不飽和浸透)**
- 谷 (2023) の VZ モデル。区画番号のラスタ、土層厚、共有参照柱の小杉パラメータ、出口を与える(fn_vz)。
- 側方の遅れは解かない直接排水。地下水(fn_gwflow)とは併用できない。

<a id="uc-sfm"></a>**小流域の降雨流出(貯留関数法)**
- 流域を 1 つのタンク S = K·q^P とみなす概念モデル。区画番号のラスタ、区画ごとの K(と P)、出口を与える(fn_sfm)。
  K・P・遅れ時間は観測で校正する。
- 有効雨量の分離は降雨遮断で、蒸発散は fn_evap でタンクから引く。地下水とは併用できず、VZ とは区画を分けて併用できる。

<a id="uc-paddy"></a>**田んぼダムの効果**
- 格子幅で表し方を選ぶ。表現 A(20〜200 m)はセルの水田をサブグリッドのタンクにする(fn_pd_frac・pd_adopt・
  pd_dev_type。浸水や排水路の水も入れるなら f_pd_exchange = 1)。表現 B(5〜10 m)は区画を解像する(fn_pd_plot・
  fn_pd_outlet・fn_pd_class)。
- 取組率と装置だけを変えた計算を比べる。流域の出口のピーク、浸水が水田に入る流れ、湛水に溶けた物質や土砂の行き先も追える。
- A は区画の並びと格子より細い排水路を表さず、タンクの中は完全混合。B は畦畔高が全区画で同じで、蒸発散・地下水と併用
  できない。畦畔の決壊と調整板の詰まりは対象外([水田貯留](paddy.md)の「精度の限界」)。

<a id="uc-baseflow"></a>**基底流・低水の逓減**
- 地下水の風化基岩層(f_gwlayer2 = 1)をスピンアップしてから、再開でつなぐ。
- イベントの計算では、初期飽和度 gw2_sat0 が実質的な校正点になる。

<a id="uc-bank-storage"></a>**河川と帯水層の交換・洪水による河岸貯留**
- 河道マスクに河床交換能(漏水係数形 f_gwbed = 2)を重ね、河川の水位は区間流入か水位規定セルで与える。上限形(1)は失水側で河岸へ
  入る量が格子に依存し、入りと戻りが非対称になる([地下水](gwflow.md#河床交換能f_gwbed12list_gwflow_bed))。
- 河道は帯水層を貫く鉛直の壁で、河岸の勾配・不飽和帯・部分貫入は表さない。地下水位の距離は河道のセルの中心から測る
  ([test/gwbank](../../test/gwbank/README.md))。目詰まりした河床では、gw_sat0 から始めると河道のセルの地下が満ちるまでに
  河岸の水が抜けるので、平衡の状態を保存して初めの状態にする([中断と再開](restart.md)の f_state_restore = 2)。
- 川の水そのものの行き先は水質の物質で追える(層 1 のみ)。地下水位の変化は遠くまで伝わるが、川の水が入るのは河岸の近くだけ。
  川の水の届く範囲と戻る水の組成は格子に依存する([river_bank_storage](../../examples/river_bank_storage/README.md))。

<a id="uc-lake-aquifer"></a>**湖と帯水層の交換・湖岸の地下水位**
- 湖沼の湖面(fn_dam_map で塗る)に dam_gw = 1 を付け、地下水の側方流(f_gwlateral = 1)とつなぐ。湖面のセルの地下水頭を湖の
  水位にそろえ、交換量は湖の記録の Qgw に出る。貯留の湖ではその水が湖の貯水量から出入りし、水位固定の湖では記録だけをする。
- 地下水頭は地表で頭打ちになり、湖の水深の分の圧力は表さない(水面より低い湖底の下の地下水頭は湖底の高さ)。湖の中の流れは
  なく、水位は湖ごとに 1 つ。計算の初めに、湖の下の地下水頭を湖の水位にそろえる水が一度に動く([test/lake](../../test/lake/README.md))。

<a id="uc-water-balance"></a>**流域水収支・地下水涵養量**
- 蒸発散を含む長期の計算で、S_surf・S_grnd・S_total の列を追う。S の列は領域平均の貯留高(m)で、差分が正味の収支。

<a id="uc-tile-drain"></a>**農地の暗渠排水**
- 管路連続体層の暗渠のプリセット(gwc_leak_layer = 1。土層と水を交換する)。

<a id="uc-well"></a>**井戸揚水・地下水位の低下**
- 揚水シンク f_gwpump = 1 に、井戸のセルと流量(gwp_cell・gwp_q0・gwp_val)を与える。
- 取水はセルの貯留で頭打ちになる(涸れは、終了時に表示される需要と実取水の総括で確かめる)。井戸孔の水理(井戸径・
  スキン)は表さない。井戸のセルの水位は実際の井戸の水位より高く出るので、汲めるかどうかは直した水位で確かめる
  ([解説](gwflow_models.md#7-井戸揚水f_gwpump--1))。
- 透水係数・有効間隙率・土層厚は帯水層の値にする(既定は斜面の土層の目安)。汲み始めの 1〜数日は、低下が小さく出る
  ([pumping_test](../../examples/pumping_test/README.md))。

<a id="uc-qanat"></a>**カナート(横井戸)の集水と湧出、揚水による枯渇**
- 坑道を管路連続体層のセル列で表す(f_gwconduit = 1。断面積 fn_gwc_cap・床の標高 fn_gwc_bot・通水能 fn_gwc_cnd)。
  帯水層との交換は gwc_leak_layer = 2 と交換能のマップ fn_gwc_leak(導水区間は 0)、出口は開放の吐口 fn_gwc_outfall、帯水層は層
  2(f_gwlayer2)。
- 集水と漏水の交換は水位差によらない一定の交換能で、湧出量はおもに集水区間の長さで決まる。坑道のまわりの急な水位の落ち込み、
  井戸の深さ、坑道の崩落と堆積は表さない。

<a id="uc-subsidence"></a>**揚水による地盤沈下**
- 予定なし。帯水層の圧密(粘土層の間隙水圧の低下と沈下)は解かない。
- 今できること: 沈下量の時系列が分かっていれば、[規定底面運動](bedmotion.md)で地盤高に与えて、浸水への影響を見る
  (ゆっくりした変位は静水圧で十分)。

## 洪水・氾濫

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [河川洪水の氾濫(外水)](#uc-river-flood) | [地理情報](geoinfo.md)+[境界条件](boundary.md)(+[河道](channel.md)・[構造物](structure.md)) | [chichibu_flood](../../examples/chichibu_flood/README.md)<br>[coarse_channel](../../examples/coarse_channel/README.md)<br>[confluence_backwater](../../examples/confluence_backwater/README.md)<br>[levee_breach](../../examples/levee_breach/README.md)<br>[bridge_wood_jam](../../examples/bridge_wood_jam/README.md)<br>[retention_basin](../../examples/retention_basin/README.md)<br>[teton_dam](../../examples/teton_dam/README.md)<br>[ea_2d_benchmark/test7](../../examples/ea_2d_benchmark/test7/README.md)<br>[test/inflowdist](../../test/inflowdist/README.md) |
| [降雨をそのまま載せる氾濫(rain-on-grid)](#uc-rain-on-grid) | [降雨・気象](forcing.md)(+[地下水](gwflow.md)) | [chichibu_flood](../../examples/chichibu_flood/README.md)<br>[paddy_dam](../../examples/paddy_dam/README.md)<br>[sewer_hybrid](../../examples/sewer_hybrid/README.md)<br>[coastal_compound_flood](../../examples/coastal_compound_flood/README.md)<br>[street_washoff](../../examples/street_washoff/README.md)<br>[first_flush](../../examples/first_flush/README.md)<br>[ea_2d_benchmark/test8a](../../examples/ea_2d_benchmark/test8a/README.md) |
| [合流点の背水による支川の氾濫](#uc-confluence) | [地理情報](geoinfo.md)+[境界条件](boundary.md)(+[河道](channel.md)・[構造物](structure.md)) | [confluence_backwater](../../examples/confluence_backwater/README.md)<br>[test/tjunction](../../test/tjunction/README.md) |
| [川の立体交差(底樋・水路橋)](#uc-river-crossing) | [河道](channel.md)+[構造物](structure.md#川の立体交差底樋水路橋) | [test/crossing](../../test/crossing/README.md) |
| [道路の盛土とカルバートによる堰上げ](#uc-culvert) | [構造物](structure.md#カルバートlist_struct_culvert)+[地理情報](geoinfo.md) | [culvert_flume](../../examples/culvert_flume/README.md)<br>[embankment_flume](../../examples/embankment_flume/README.md)<br>[ea_2d_benchmark/test7](../../examples/ea_2d_benchmark/test7/README.md)<br>[test/culvert](../../test/culvert/README.md) |
| [霞堤・越流堤・二線堤・輪中の治水効果](#uc-levee-system) | [河道](channel.md) | [levee_breach](../../examples/levee_breach/README.md)<br>[retention_basin](../../examples/retention_basin/README.md)<br>[embankment_flume](../../examples/embankment_flume/README.md)<br>[test/overfall](../../test/overfall/README.md)<br>[test/wallflow](../../test/wallflow/README.md) |
| [水害防備林・河道内樹林の抵抗](#uc-vegetation) | [地理情報](geoinfo.md#樹木樹林の抵抗) | [floodplain_forest](../../examples/floodplain_forest/README.md)<br>[breach_forest](../../examples/breach_forest/README.md)<br>[test/vegdrag](../../test/vegdrag/README.md) |
| [遊水地・調節池の効果](#uc-retention) | [地理情報](geoinfo.md)+[河道](channel.md)+[構造物](structure.md) | [retention_basin](../../examples/retention_basin/README.md)<br>[detention_infiltration](../../examples/detention_infiltration/README.md) |
| [ダムの洪水調節・過去の出水の再現](#uc-dam-control) | [構造物](structure.md) | [test/damops](../../test/damops/README.md) |
| [ダム・ため池の決壊氾濫](#uc-dam-break) | [河道](channel.md)(+[初期条件](initial.md)・[境界条件](boundary.md)) | [teton_dam](../../examples/teton_dam/README.md)<br>[debris_dam](../../examples/debris_dam/README.md)<br>[breach_forest](../../examples/breach_forest/README.md)<br>[dambreak_bend](../../examples/dambreak_bend/README.md)<br>[ea_2d_benchmark/test5](../../examples/ea_2d_benchmark/test5/README.md)<br>[ea_2d_benchmark/test6](../../examples/ea_2d_benchmark/test6/README.md)<br>[test/dambreak](../../test/dambreak/README.md)<br>[test/obliquebore](../../test/obliquebore/README.md)<br>[test/dryfront](../../test/dryfront/README.md) |
| [天然ダムの決壊洪水](#uc-landslide-dam) | [土砂・地形変化](geomorph_applications.md#7-天然ダムの形成と決壊) | [debris_dam](../../examples/debris_dam/README.md) |
| [河川堤防の破堤氾濫](#uc-levee-breach) | [河道](channel.md)、または[規定底面運動](bedmotion.md) | [levee_breach](../../examples/levee_breach/README.md)<br>[breach_flume](../../examples/breach_flume/README.md)<br>[breach_mississippi](../../examples/breach_mississippi/README.md)<br>[breach_forest](../../examples/breach_forest/README.md)<br>[ea_2d_benchmark/test4](../../examples/ea_2d_benchmark/test4/README.md)<br>[test/breachflow](../../test/breachflow/README.md)<br>[test/overfall](../../test/overfall/README.md)<br>[test/wallflow](../../test/wallflow/README.md)<br>[test/gateflow](../../test/gateflow/README.md) |
| [市街地を襲う氾濫](#uc-urban) | [地理情報](geoinfo.md)+[境界条件](boundary.md) | [toce_urban](../../examples/toce_urban/README.md)<br>[levee_breach](../../examples/levee_breach/README.md)<br>[underground_mall](../../examples/underground_mall/README.md)<br>[breach_forest](../../examples/breach_forest/README.md)<br>[ea_2d_benchmark/test8b](../../examples/ea_2d_benchmark/test8b/README.md) |
| [洪水・土石流による家屋の流失](#uc-building-debris) | [家屋破壊・瓦礫](bldgdebris.md) | [levee_breach](../../examples/levee_breach/README.md)<br>[debris_dam](../../examples/debris_dam/README.md)<br>[test/bldgdebris](../../test/bldgdebris/README.md) |
| [流木を伴う洪水](#uc-driftwood) | [流木](driftwood.md) | [bridge_wood_jam](../../examples/bridge_wood_jam/README.md)<br>[test/driftwood](../../test/driftwood/README.md) |
| [越波・越流による市街地の浸水](#uc-overtopping) | [境界条件](boundary.md) | — |
| [干拓地・低平地の機場排水](#uc-polder) | [河道](channel.md)+[構造物](structure.md)+[潮位・海面](tide.md) | [paddy_dam](../../examples/paddy_dam/README.md)<br>[confluence_backwater](../../examples/confluence_backwater/README.md)<br>[coastal_compound_flood](../../examples/coastal_compound_flood/README.md)<br>[coastal_salinity_recovery](../../examples/coastal_salinity_recovery/README.md)<br>[test/coastal_drain](../../test/coastal_drain/README.md) |
| [複合氾濫(高潮×河川洪水×豪雨)](#uc-compound) | [潮位・海面](tide.md)+[境界条件](boundary.md)+[降雨・気象](forcing.md) | [coastal_compound_flood](../../examples/coastal_compound_flood/README.md)<br>[estuary_compound](../../examples/estuary_compound/README.md) |
| [洪水・高潮・高波が重なる河口](#uc-estuary-compound) | [境界条件](boundary.md)+[沿岸の波浪場](wavefield.md) | [estuary_compound](../../examples/estuary_compound/README.md) |
| [堤防を越えない沿岸の内水氾濫](#uc-coastal-pluvial) | [潮位・海面](tide.md)+[地理情報](geoinfo.md)+[地下水](gwflow.md)+[構造物](structure.md) | [coastal_compound_flood](../../examples/coastal_compound_flood/README.md)<br>[test/coastal_drain](../../test/coastal_drain/README.md) |
| [橋脚・構造物まわりの局所洗掘](#uc-local-scour) | 未対応 | — |
| [堤防の浸透による破壊(パイピング・すべり)](#uc-piping) | 未対応 | — |
| [河氷・アイスジャムによる堰上げ](#uc-ice-jam) | 未対応 | — |

**要点**

<a id="uc-river-flood"></a>**河川洪水の氾濫(外水)**
- 地形と、上流端の流入の時系列(bc_qin・inflow)を与える。
- 実地形は前処理で窪地を除く(utils/rmdepress_river)。窪地を埋めた跡の平坦な河道区間は洪水の波を遅らせ、流量に
  不自然な揺れを出すので、河床の高さを整える(整え方と効果は
  [秩父のチュートリアル](../../tutorials/chichibu/README.md#河床の高さを整える))。
- 岸が斜めの川を横断数セルで表すと、水位が高めに出る。小さくする設定は
  [河道](channel.md#粗い格子の限界)にある。

<a id="uc-rain-on-grid"></a>**降雨をそのまま載せる氾濫(rain-on-grid)**
- fn_precip(一様・分布)を地形に直接載せる。
- 損失は流出係数でなく、浸透([地下水](gwflow.md)の Green-Ampt)で表すのが流儀。
- 路面の薄い流れ(深さ 1 mm 前後)まで計算するときは、移動限界水深 dd を 1e-4 m に下げる。実物大の街路の実験では、桝への
  流量が粗度を合わせなくても合う(例題 street_washoff)。

<a id="uc-confluence"></a>**合流点の背水による支川の氾濫**
- 本川・支川の流入の時系列と、本川の下流端の水位を与える。支川の堤防は地盤高(解像)か、粗い格子ではサブグリッド河道
  fn_width と仮想壁面 fn_bank。合流点の水門はフラップゲートのカルバート(culv_flap)、排水機場はポンプ。
- 背水の水面形は 1 次元の漸変流の式と合う。合流の損失は、既定では小さく出て、格子で変わる。
  直角に近い合流の堰上げが目的なら、f_opening_dynamic = 4 を足す([通過幅の調整](passage_width.md#corner-rule) §5.4)。
- 粗い格子では、河道マスクの作り方で合流点の水位と越水量が大きく変わる
  ([河道](channel.md#河道マスクと河道幅の作り方粗い格子))。

<a id="uc-river-crossing"></a>**川の立体交差(底樋・水路橋)**
- 交差点のセルは片方の川に渡し、もう片方は交差点の手前と先のセルをカルバート 1 基でつなぐ(途中のセルを通らずに水が移る)。
  2 本の川の間には、斜めにも接しないように河道でないセルを挟み、堤防か地盤高で仕切る。
- 管の中の遅れと貯留、吐口の運動量は表さない(数十 m の交差では効かない。長いトンネル・地下河川は対象外)。水路橋は堰の式で
  近似し、樋の摩擦を見ない。

<a id="uc-culvert"></a>**道路の盛土とカルバートによる堰上げ**
- 盛土は地形の高いセルで表し、盛土の両側のセルをカルバートで結ぶ。盛土を越える流れは、天端が 1 セルなら f_overfall = 1
  ([越流と段落ち](overflow.md#4-使い方))。下流の水位が高いと、越える流量が多めに出る([実験との比較](overflow.md#54-実験との比較-道路の盛土))。
  流木による流入口の詰まりは[暗渠の流木による閉塞](#uc-culvert-jam)。土砂は通らない。
- 流量は、流入口が水没しないうちは少なめ、短いカルバートが深く水没すると多めに出る(水路の実験で −14〜+20 %)。流入口の形に
  合う流入損失係数を選ぶ([解説](hydraulics.md#2-カルバート樋管樋門))。
- 時間刻みが大きいと、警告なしに流量が減る。上限が効かない時間刻みの目安は[構造物の章](structure.md#カルバートlist_struct_culvert)。

<a id="uc-levee-system"></a>**霞堤・越流堤・二線堤・輪中の治水効果**
- 堤防の仮想壁面(fn_bank・bank0)と開口(f_bank_opening)。越流幅・天端高・開口の位置はデータで与える。霞堤の開口は
  壁を立てない区間(fn_bank の −999)、越流堤は天端の低い区間。
- 越流は正面越流の本間公式で、横越流と天端の形の違いは係数 bank_cw で一様に変えるだけ。遊水への効き方は
  [遊水地・調節池の効果](#uc-retention)。
- 河道の仮想壁面は川沿いにしか置けないので、川から離れた二線堤・道路の盛土は地形のセルで表す。天端が 1 セルなら
  f_overfall = 1([越流と段落ち](overflow.md#4-使い方))。

<a id="uc-vegetation"></a>**水害防備林・河道内樹林・海岸林の抵抗(樹林による洪水・津波の減勢)**
- 樹木群は地理情報の層ごとの抵抗の密度(fn_vegdrag1〜3・fn_vegtop1〜3)で与え、そのセルの粗度は林床の値にする
  (諸元からの値の決め方は[樹木・樹林の抵抗の決め方](vegetation.md))。霞堤と組む水害防備林は、堤防の開口
  ([霞堤・越流堤](#uc-levee-system))と樹林の抵抗を両方与える。
- 津波・高潮は[潮位・海面](tide.md)と組む。大きな流れでは、抵抗が続く計算と、木が失われる[木の流出と倒伏](vegloss.md) fn_vegloss を
  並べる。林床の砂が動くなら抗力と組で[幹の後流の乱れ](sediment.md#幹の後流の乱れfn_vegturb) fn_vegturb を与える(抗力だけでは
  砂を守りすぎる)。樹林による流木の捕捉は[流木](driftwood.md)の fn_dwtrap。
- 樹林の縁のせん断層の混合は拡散項では弱く、主流路の流速を大きく、樹林の中の流速を小さく見積もる向き。破堤口の前の
  樹林で流れが横へ広がる働きも出ない([限界](vegetation.md#11-できないことと精度の限界))。

<a id="uc-retention"></a>**遊水地・調節池の効果**
- 越流堤は堤防(bank)の天端の低い区間、排水門はフラップ付きのカルバート(culv_flap)、流入のゲートはカルバートの開度
  ルール(culv_gate_rule。基準のセルの水位の折れ線)。開発地の調整池のような小さな池は、地形で解かずにダム・湖沼の
  バケツ(モード 3 のオリフィス)で表せる([雨水貯留浸透施設](#uc-green-infra))。
- 遊水域を地形で解くと、越流で川の水位が下がる効果と遊水域の中の水の広がりが入り、遊水地なしの計算の水位を使う簡便な
  貯留計算とは越流量の見積もりが大きく違いうる。越流堤の天端の良し悪しは洪水の形で入れ替わる(計画規模で効く天端が、
  計画超過ではピークの前に満杯になる)ので、複数の洪水で確かめる([retention_basin](../../examples/retention_basin/README.md))。
- 予測に基づくゲートの操作、遊水域の中の農地の被害、土砂の堆積は表さない。

<a id="uc-dam-control"></a>**ダムの洪水調節・過去の出水の再現**
- 操作規則は f_dam_mode で選ぶ。1: 一定量放流(+制限水位 dam_hlim)、2: 一定率一定量放流のピークまで(+dam_qon・
  dam_qmax・dam_hlim)、3: 自然調節。記録の再生は、放流量(4)か貯水位(5)の時系列。
- 貯水池はバケツ(湛水面の流れは解かない)。ピーク後の一定量・放流の増加の制限・事前放流は表さない。記録の再生では、
  流入量と記録のずれが、モード 4 は貯水位に、モード 5 は放流量に出る。

<a id="uc-dam-break"></a>**ダム・ため池の決壊氾濫**
- 貯水域を河道セル(rw)、堤体を堤防(bank)で表し、決壊は破堤(&list_channel_breach)の天端の時系列で与える。決壊口の
  拡大も入力で与える(侵食による拡大は予測しない)。貯水池を解かずに、ダムから出る流量の時系列を内部ソース
  (&list_bound_source)で与えてもよい。
- 貯水域を地形のセルで解き、水が格子幅より高い段を上がって出るなら、`&list_enc` の f_overfall = 1 にする。既定では
  出る流量が小さすぎる(床が水路より低い貯水槽の実験の例題 dambreak_bend で、限界流の 15 %。
  [越流と段落ち](overflow.md#53-実験との比較-貯水槽から水路へ上がる段))。
- 広い平野を越えて下る洪水では、下流の流量が大きく、早く出やすい。畑の小さい土手などにたまって動かない水を、格子では
  表せないため(例題 teton_dam の最大流量は記録の 2.0 倍。陸に 0.3 m の水が残ると仮定すると 1.2 倍)。乾いた土地へ広がる
  先端が遅れる限界は[河川堤防の破堤氾濫](#uc-levee-breach)に、川の水の上を段波になって下る先端の水深の読みかたは
  [河川津波](#uc-river-tsunami)の要点にある。

<a id="uc-levee-breach"></a>**河川堤防の破堤氾濫**
- 堤防が仮想壁面なら、&list_channel_breach の天端の時系列。DEM に堤防が標高として入っている(解像堤防)なら、破堤口の
  セルの地盤高を時刻歴で下げる(make_breach.py が表と窓付き変位ファイルを作る)。家屋の流失は家屋破壊 fn_bldgdebris を重ねる。
  口のまわりの洗掘と砂の堆積は、f_fluvial と f_suspend を足す(しくみは[入門](river_banks.md#breach))。
- 決壊口の幅・深さの進行は入力で与える。破堤口の底の洗掘は流量に効き、川底が堤内地より低い川では約 2 倍にしうる
  ([破堤の限界](channel.md#破堤の限界))。解像堤防の越水量は、天端が流れの向きに 2 セル以上あれば限界流とほぼ合い、1 セルなら
  f_overfall = 1 にする([越流と段落ち](overflow.md#42-地形で表した堤防で越流が起きたら))。数セルの破堤口で流量が
  多めに出るのは、f_opening_dynamic = 4 で減らせる([通過幅の調整](passage_width.md#corner-rule) §5.4)。
- 実験室の規模では、乾いた堤内地へ広がる氾濫の先端は遅く、広がりは狭く出る(水槽実験の例題 breach_forest で、1.25 s の
  先端が計測より 0.7 m 後ろ。&list_enc の f_front_velocity = 1 で 0.4 m 後ろ)。現地の規模の破堤の氾濫では、先端の遅れは
  結果にほとんど表れない([前縁の遅れ](front_lag.md#5-encflow-での使い方) §5)。

<a id="uc-overtopping"></a>**越波・越流による市街地の浸水**
- 越波流量の時系列を、&list_bound_source で護岸の背後のセルに入れる。波浪と越波流量そのものは計算しない(外部の推算値)。

<a id="uc-polder"></a>**干拓地・低平地の機場排水**
- 堤防で囲み、ポンプで外水へ排水する。吐口は河道セルに置き、海へ出すときは吐口を省いた域外排水にする(海域マスクの
  セルには構造物を置けない)。

<a id="uc-compound"></a>**複合氾濫(高潮×河川洪水×豪雨)**
- 各機能を同時に有効にするだけ。プロセスの間の順序と結合は自動(1 つの時間発展)。

<a id="uc-estuary-compound"></a>**洪水・高潮・高波が重なる河口**
- 海は通常セル(解く海)にし、高潮は沖の端の水位規定セル群、洪水は上流の端の区間流入、高波は fn_wavefield で与える。波と流れを
  双方向に結ぶなら、dt_wave を 60 s ほどに短くし、小さな背景粘性を足す([波を解き直す間隔](wavefield.md#波を解き直す間隔と数値の揺れwf_flow-と組むとき))。
- 川の水位の上がりは、外力ごとの上がりの足し算より小さい。外力を 1 つずつ外した計算と並べて読む([入門](coastal_waves.md#mouth))。
- 1 波ごとの打ち上げと越波は出ない。現地の記録とは比べていない。

<a id="uc-coastal-pluvial"></a>**堤防を越えない沿岸の内水氾濫**
- 海岸堤防は seawall0、雨水の幹線は管路連続体層(海域吐口)。吐口は海に隣り合うセルに置き(フラップつき)、自由水面を
  もつ室(ポンプ井)にする。機場は f_pump_src = 1 で域外へ排水する。地下水位は初期の飽和度 gw_sat0 で与える。
- 吐口からの海水の逆流、地下水位が上がる過程、機場の停止・復旧の履歴は表せない。1 セル幅の線として置く幹線の通水能密度は
  C ÷ (0.414 Δx)([地下水モデルの解説](gwflow_models.md) §6)。

<a id="uc-local-scour"></a>**橋脚・構造物まわりの局所洗掘**
- 方針の外(平面 2 次元): 橋脚の前の下降流と馬蹄形の渦が支配する 3 次元の流れで、水深平均の式では表せない
  ([基本方針](../policy.md))。
- 今できること: 掃流砂・浮遊砂による平面的な洗掘と堆積まで。局所洗掘の深さは別の方法(経験式など)で見積もる。

<a id="uc-piping"></a>**堤防の浸透による破壊(パイピング・すべり)**
- 予定なし。堤体の中の浸透(浸潤線)と、それによるパイピング・すべり崩壊は解かない(地下水は平面 2 次元で、
  堤体の断面を表さない)。
- 今できること: 破堤の時刻と形を与えれば、破堤後の氾濫は計算できる([河川堤防の破堤氾濫](#uc-levee-breach))。

<a id="uc-ice-jam"></a>**河氷・アイスジャムによる堰上げと氾濫**
- 予定なし。河川の結氷と、流氷の集積による堰上げは表さない。

## 都市

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [建物を解像した市街地の洪水](#uc-urban) | [地理情報](geoinfo.md)+[境界条件](boundary.md) | [toce_urban](../../examples/toce_urban/README.md)<br>[underground_mall](../../examples/underground_mall/README.md)<br>[tsunami_mangrove](../../examples/tsunami_mangrove/README.md)<br>[breach_forest](../../examples/breach_forest/README.md)<br>[ea_2d_benchmark/test8b](../../examples/ea_2d_benchmark/test8b/README.md)<br>[test/gateflow](../../test/gateflow/README.md) |
| [建物を解像しない粗い格子の市街地の氾濫](#uc-urban-porosity) | [地理情報](geoinfo.md#家屋群の抵抗市街地の氾濫) | [levee_breach](../../examples/levee_breach/README.md)<br>[paddy_dam](../../examples/paddy_dam/README.md)<br>[tsunami_town](../../examples/tsunami_town/README.md)<br>[timberyard](../../examples/timberyard/README.md)<br>[breach_forest](../../examples/breach_forest/README.md)<br>[test/bldgdrag](../../test/bldgdrag/README.md) |
| [下水道の排水・噴出を含む内水氾濫](#uc-sewer) | [地下水](gwflow.md) | [sewer_hybrid](../../examples/sewer_hybrid/README.md)<br>[coastal_compound_flood](../../examples/coastal_compound_flood/README.md)<br>[ea_2d_benchmark/test8b](../../examples/ea_2d_benchmark/test8b/README.md)<br>[test/conduit](../../test/conduit/README.md) |
| [高潮で吐口が閉じる沿岸の町の内水氾濫](#uc-coastal-pluvial) | [潮位・海面](tide.md)+[地下水](gwflow.md)+[構造物](structure.md) | [coastal_compound_flood](../../examples/coastal_compound_flood/README.md)<br>[test/coastal_drain](../../test/coastal_drain/README.md) |
| [地下調節池・雨水幹線の貯留効果](#uc-storage-tunnel) | [地下水](gwflow.md) | [sewer_hybrid](../../examples/sewer_hybrid/README.md) |
| [雨水貯留浸透施設・グリーンインフラ](#uc-green-infra) | [構造物](structure.md)+[地下水](gwflow.md) | [detention_infiltration](../../examples/detention_infiltration/README.md)<br>[first_flush](../../examples/first_flush/README.md)<br>[test/gwmound](../../test/gwmound/README.md) |
| [下水の噴出による氾濫水の衛生リスク](#uc-sewer-hygiene) | [地下水](gwflow.md)+[水質](wq.md) | [test/sewer_wq](../../test/sewer_wq/README.md) |
| [市街地の家屋の破壊と瓦礫](#uc-building-debris) | [家屋破壊・瓦礫](bldgdebris.md) | [levee_breach](../../examples/levee_breach/README.md)<br>[tsunami_town](../../examples/tsunami_town/README.md)<br>[tsunami_debris](../../examples/tsunami_debris/README.md)<br>[test/bldgdebris](../../test/bldgdebris/README.md) |
| [地下街・地下鉄駅・地下駐車場への浸水](#uc-underground) | [構造物](structure.md#複数の階をつなぐ地下街地下駐車場) | [underground_mall](../../examples/underground_mall/README.md)<br>[test/floors](../../test/floors/README.md) |
| [個々の管路・マンホールの水理(1 次元の管網)](#uc-pipe-network) | 未対応 | — |

**要点**

<a id="uc-urban"></a>**建物を解像した市街地の洪水**
- 建物のセル(セル中心が建物の中のセル)を領域マスクの外にする。建物の壁は格子の階段になる。建物の 1 辺に 3 セル以上が目安。
  建物の間が数セルだと、通る流量が多めに出る(f_opening_dynamic = 4 で減らせる。[通過幅の調整](passage_width.md#limits) §7)。
- 市街地の水深は水理実験と RMSE 1 cm 前後(水深の 2 割)で合う。交差点や建物のすぐ脇の局所の水深は 1〜8 割ずれる(3 次元の流れ)。
  射流が建物の列に正面から当たる所では、建物の前面の噴き上がりを表せず、建物の前の水深と力を大きく出す(例題 tsunami_mangrove の
  樹林なしで、林の背後の水深が水理実験の 2 倍以上)。
- 建物を解像できない粗い格子では、家屋群の空隙率と抗力で表す([建物を解像しない粗い格子の市街地の氾濫](#uc-urban-porosity))。

<a id="uc-urban-porosity"></a>**建物を解像しない粗い格子の市街地の氾濫(家屋群の空隙率と抗力)**
- 家屋の空隙率と平均寸法の分布(fn_gv・fn_bb)で、建物を格子より細かい抵抗として表す。家屋破壊 fn_bldgdebris を重ねると、
  壊れた分が空隙率に返る(f_bdgv)。
- 水理実験(例題 toce_urban)では、既定の抗力の係数で市街地の最大水深が 16〜30 % 低く出て、抗力を既定の 4
  倍にすると建物を解像した計算と同じくらいに合う。先頭の建物の前の跳水と、建物の並び方(整列・千鳥)の違いは表せない。
- 樹林の抵抗(fn_vegdrag1)と重ねた水理実験(例題 breach_forest の 10・25 cm の格子)では、樹林による氾濫の先端の遅れと
  林の下流の流速の減りは出て、家屋の群れの下流の水深は既定の抗力の係数で 5〜9 mm(水深の 2 割前後)低く出る。抗力を
  2 倍にすると半分ほどになる。

<a id="uc-sewer"></a>**下水道の排水・噴出を含む内水氾濫(二重排水)**
- 管路連続体層 f_gwconduit = 1 に、容量・通水能・枡密度を与える。
- 面的な排水能力と噴出の分布を表す(どのマンホールが噴くかは特定しない)。ポンプ・CSO の運転が支配する管網と、幹線 1 本が
  支配する系は対象外。

<a id="uc-storage-tunnel"></a>**地下調節池・雨水幹線の貯留効果**
- 該当するセルの列に、大きな容量(cap)と通水能を与える(幹線は 1 セル幅の線として置ける)。セル寸法より大口径の管 1 本が
  支配する系は対象外(連続体近似の前提が崩れる。[地下水](gwflow.md)の「できること・できないこと」)。

<a id="uc-green-infra"></a>**雨水貯留浸透施設・グリーンインフラ・透水性舗装**
- 貯留は構造物(ダム・湖沼のモード 3 のオリフィスで調整池)・ため池(rscap)で、浸透は Green-Ampt のパラメータのマップ
  (fn_gw_ksv・fn_gw_psif)で表す。K_sv は 0(完全舗装 = 不浸透)から大きい値(浸透施設)まで、土地利用ごとに与える。
  調整池の放流先と捕捉の列は、河道幅を持つセルに置けない。
- 施設の内部の構造は表さない(セル単位の浸透能と貯留)。ため池は浸透しないので、「ためて浸透させる」施設の空隙の
  貯留は表さない。
- 調整池は流出の量を減らさず放流を長引かせるので、開発地ごとに基準を満たしても流域の出口で放流が重なりうる。1 つの雨で
  寸法を決めた調整池は、小さい雨では絞れず、大きい雨では満水になるので、複数の雨で確かめる。浸透は量を減らすが、地下水位が
  浅いと土層が満ちて、その後の強い雨には効かない(側方流 f_gwlateral。地下水の盛り上がりの検定は
  [test/gwmound](../../test/gwmound/README.md))。

<a id="uc-sewer-hygiene"></a>**下水の噴出による氾濫水の衛生リスク(大腸菌など)**
- 管路連続体層と水質の連携。wq_gwc_conc(噴出・吐口の水の固定濃度)と一次減衰(T90 → wq_k20)。
- 管の中の菌の収支は解かない(供給側の固定濃度の近似)。単位の読み替え・代表値・出力の読み方は[水質](wq.md)の章の
  「下水噴出の衛生リスク評価」にある。

<a id="uc-underground"></a>**地下街・地下鉄駅・地下駐車場への浸水**
- 地上と地下の各階を 1 枚の格子の別々の場所に並べ(間は領域マスクの外)、階段・出入口をカルバート(入口の天端 = 地盤 +
  段差・止水板、下流側 = 下の階の床)でつなぐ。駐車場の斜路はセルで解き、入口のハンプだけをつなぐ。入口ごとの流入量は
  構造物の流量の台帳で読む。
- 天井は、階段・斜路のカルバートを下の階の天井で閉じる開度ルールで表す(満ちた階への流入を止めるだけ。満ちた階の中の
  圧力のかかった流れは表さない)。階段の上と下の流れ(運動量)、扉・シャッター・空気・人の避難は表さない。階段の流入式は文献で −27〜+18 % ばらつく(堰の係数 culv_cw で確かめる)。

<a id="uc-pipe-network"></a>**個々の管路・マンホールの水理(1 次元の管網)**
- 方針の外(ラスタ): 下水道は連続体の層として面的に表し、管を 1 本ずつは追わない。
  外部の管網モデルとのオンライン結合も計画から外した。
- 今できること: 面的な排水能力と噴出の分布([下水道の排水・噴出を含む内水氾濫](#uc-sewer))。
- 1 本の幹線のマンホールからあふれる量だけなら、マンホールを 1 セルの穴にし、下流の管へ流れる量を水位流量曲線で抜いて概算できる(例題 [ea_2d_benchmark/test8b](../../examples/ea_2d_benchmark/test8b/README.md)。管の中の貯留と波は入らない)。

## 水質

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [汚濁負荷の流出・ファーストフラッシュ](#uc-first-flush) | [水質](wq.md) | [street_washoff](../../examples/street_washoff/README.md)<br>[first_flush](../../examples/first_flush/README.md)<br>[paddy_dam](../../examples/paddy_dam/README.md)<br>[test/wqwash](../../test/wqwash/README.md) |
| [水質事故などで川に入った物質の到達時刻と濃度](#uc-spill) | [水質](wq.md)+[境界条件](boundary.md) | [canal_tracer](../../examples/canal_tracer/README.md)<br>[missouri_dye](../../examples/missouri_dye/README.md)<br>[spill_intake](../../examples/spill_intake/README.md)<br>[test/wqdisp](../../test/wqdisp/README.md)<br>[test/tracer](../../test/tracer/README.md) |
| [水田からの物質の流出](#uc-paddy) | [水田貯留](paddy.md)+[水質](wq.md) | [paddy_dam](../../examples/paddy_dam/README.md) |
| [大腸菌・栄養塩・農薬などの流出](#uc-decay) | [水質](wq.md) | [test/sewer_wq](../../test/sewer_wq/README.md) |
| [重金属など吸着性物質の流域輸送](#uc-metals) | [水質](wq.md)+[土砂・地形変化](geomorph.md) | [catchment_metal](../../examples/catchment_metal/README.md)<br>[test/kdpart](../../test/kdpart/README.md) |
| [平常時(基底流出期)の河川水質](#uc-baseflow-quality) | [水質](wq.md)+[地下水](gwflow.md) | [catchment_metal](../../examples/catchment_metal/README.md)<br>[test/gwseep](../../test/gwseep/README.md) |
| [貯水池・ため池群を経由する負荷](#uc-reservoir-quality) | [水質](wq.md)+[構造物](structure.md) | [catchment_metal](../../examples/catchment_metal/README.md)<br>[test/damwq](../../test/damwq/README.md) |
| [出口のない湖の縮小と塩分の上昇](#uc-terminal-lake) | [水質](wq.md)+[降雨・気象](forcing.md) | [terminal_lake](../../examples/terminal_lake/README.md)<br>[test/wqsalt](../../test/wqsalt/README.md) |
| [灌漑農地の塩類集積と洗脱](#uc-irrigation-salt) | [水質](wq.md)+[降雨・気象](forcing.md)+[地下水](gwflow.md) | [irrigation_salt](../../examples/irrigation_salt/README.md)<br>[test/wqsalt](../../test/wqsalt/README.md) |
| [高潮・津波で浸かった土地の塩分](#uc-flood-salinity) | [水質](wq.md)+[潮位・海面](tide.md)(+[地下水](gwflow.md)) | [test/wqsalt](../../test/wqsalt/README.md) |
| [水温と熱の輸送](#uc-water-temp) | 未対応 | — |
| [富栄養化・藻類の増殖(生態系)](#uc-eutrophication) | 未対応 | — |
| [濁り・水温による密度流と成層](#uc-density-current) | 未対応 | — |

**要点**

<a id="uc-first-flush"></a>**汚濁負荷の流出・ファーストフラッシュ**
- 堆積・洗い流し(buildup-washoff)と移流。洗い出しの係数は、路面の土砂の粒径で 3 倍以上変わる。初めの濃い流出まで見る
  ときは、`wq_pool_frac` で負荷を速く洗われる成分と遅く洗われる成分に分ける(例題 street_washoff)。
- 初期雨水の貯留槽は、水路のセルのため池(fn_rscap)で表す。止まる汚れの割合は、同じ容量でも、汚れの多い街区の場所と
  貯留槽の置き場所で 2 倍変わる(例題 first_flush)。
- 弱い雨で細砂が動きにくいことと、雨がやんだ後の濁りの急な低下は、洗い出しの式では表せない。管路の層は物質を運ばないので、
  下水道の中の汚れの動きは、開いた水路で代える。

<a id="uc-spill"></a>**水質事故などで川に入った物質の到達時刻と濃度(取水口への影響)**
- 点源の時系列 wq_pt_series で量と時間を与え、取水口のプローブで読む。到達時刻は「区間の水の量 ÷ 流量」で決まるので、先に
  粗度 n を流量と水深に合わせる。物質は入った岸の側で濃い。川幅の方向の混合は wq_disp_t で与え、格子幅は水深の 100 n 倍
  まで(例題 spill_intake)。緩く曲がる川は、まっすぐに伸ばせばセルが減る(例題 missouri_dye)。
- 濃度は流した量に比例する。量が分からないうちは 1 kg で計算しておき、後で掛ければよい(溶解度 wq_csat を使う計算を除く)。
  流れが変わらない間は、1 時間の流入の結果を 1 時間ずつずらして足すと、長い流入の濃度も求まる。
- 短い時間に入った物質のピークと通過時間を見るときは、[川の分散](wq.md#川の分散wq_disp_lwq_disp_t)(wq_disp_l・wq_disp_t)を
  入れる。入れないと、ピークを高く、通過時間を短く見積もる(例題 canal_tracer)。川を 1 セル幅で表す流域の計算では、
  自然の川の値(40〜800)を入れる。届く時刻・混ざる距離・ピークの下がり方は、手でも見積もれる
  ([移流分散方程式の入門](advection_dispersion.md#peak) 7 節)。

<a id="uc-decay"></a>**大腸菌・栄養塩・農薬などの流出(一次近似)**
- 減衰係数と沈降速度を、対象の物質に合わせる。
- 反応は一次減衰・沈降・Kd の平衡分配だけ(生態系・化学反応網は対象外)。濃度は完全混合(鉛直分布なし)。

<a id="uc-metals"></a>**重金属など吸着性物質の流域輸送**
- wq_kd(平衡二相分配)と浮遊砂 f_suspend、f_wq_settle = 1。溶存態と粒子態を Kd で連続に配分する。
- 金属ごとに別の計算にする。Kd は文献値か、実測の懸濁態・溶存態の比から。

<a id="uc-baseflow-quality"></a>**平常時(基底流出期)の河川水質**
- f_gwlateral = 1 と f_wq_infil = 1(吸着による遅れは wq_rg)。浸透 → 地下水流動 → 湧出の質量の経路が閉じる。

<a id="uc-reservoir-quality"></a>**貯水池・ため池群を経由する負荷**
- ダム・湖沼とため池(rscap)があれば自動(完全混合 M/V)。タンクの連なりによる減衰と遅れ。
- 池の中の沈降は未実装(放流の濃度は安全側)。

<a id="uc-terminal-lake"></a>**出口のない湖・内湾・ため池の縮小と塩分の上昇(アラル海型)**
- 塩分を水質の物質として与える(初期濃度 wq_c0・fn_wq_c0、流入の濃度)。湖の中の混合は wq_diff、析出は溶解度 wq_csat、
  析出物の溶けにくさは wq_kdis。数十年の変化は[時間の圧縮](time.md#時間の圧縮長期の水塩収支の計算)で計算する。
- 濃度は流れに作用しない(密度による成層、塩分による蒸発の低下は表さない)。物質は 1 つずつ(析出の順序は表さない)。
  吹送流は解かず、混合係数で代える。塩の砂塵は表さない。

<a id="uc-irrigation-salt"></a>**灌漑農地の土の塩類集積と、排水路・洗脱の効果**
- 灌漑水を濃度つきの雨(wq_rain_conc)で与え、排水路は水位規定セルにする。蒸発散(evap_hglim)が水だけを抜き、土の塩が
  増える。数十年の変化は時間の圧縮で計算する。
- 土は 1 枚の完全混合の層(地表近くへの塩の集まりは表さない)。作物の吸水の低下は表さない。季節単位の水・塩収支モデル
  (SaltMod など)との違いは[他モデルとの比較](../comparison.md)にある。

<a id="uc-flood-salinity"></a>**高潮・津波で浸かった土地の塩分(濃度)と、土に入る塩**
- 海域マスクの海から陸へ入る水に濃度を持たせる(wq_sea_conc = 35000 mg/L)。浸透した塩は地下の質量プールへ入り、雨で
  薄まり、蒸発散で濃くなる。干上がった所の塩を析出物として残すには wq_csat。
- 濃度は流れに作用しない。密度による海水の潜り込みと帯水層の塩水くさびは[淡塩2層](salt.md)の対象で、併用はできるが連動
  しない。地下水は海のセルと物質をやりとりしない。

<a id="uc-water-temp"></a>**水温と熱の輸送**
- 予定なし。水の熱収支(日射・大気との交換)と水温の輸送は解かない。
- 今できること: 水温で変わる減衰の速さは、一定の係数として与える([水質](wq.md)の減衰係数)。

<a id="uc-eutrophication"></a>**富栄養化・藻類の増殖(生態系)**
- 予定なし。水質の反応は一次減衰・沈降・Kd の平衡分配までで、栄養塩と藻類の反応網(生態系)は対象外。
- 今できること: 栄養塩の負荷の流出と輸送(一次近似。[大腸菌・栄養塩・農薬などの流出](#uc-decay))。

<a id="uc-density-current"></a>**濁り・水温による密度流と成層(貯水池の濁水の潜り込みなど)**
- 予定なし。濃度は流れに作用せず(水深平均の 1 層)、濁りや水温による密度流・成層は表さない。
- 今できること: 塩水と淡水の 2 層は[淡塩2層](salt.md)で表せる(鋭い界面の近似)。濁水の濃度は水深平均で運ぶ(浮遊砂・水質)。

## 塩水(淡塩2層)

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [帯水層への海水浸入・後退](#uc-intrusion) | [淡塩2層](salt.md)+[地下水](gwflow.md) | [estuary_barrage](../../examples/estuary_barrage/README.md)<br>[coastal_salinity_recovery](../../examples/coastal_salinity_recovery/README.md)<br>[freshlens_island](../../examples/freshlens_island/README.md)<br>[tidal_aquifer](../../examples/tidal_aquifer/README.md)<br>[test/freshlens](../../test/freshlens/README.md) |
| [揚水による海水浸入・井戸の塩水化](#uc-upconing) | [淡塩2層](salt.md)+[地下水](gwflow.md) | [coastal_salinity_recovery](../../examples/coastal_salinity_recovery/README.md)<br>[test/saltledger](../../test/saltledger/README.md) |
| [淡水レンズ(島嶼・砂州)](#uc-freshwater-lens) | [淡塩2層](salt.md)+[降雨・気象](forcing.md)+[地下水](gwflow.md) | [freshlens_island](../../examples/freshlens_island/README.md)<br>[freshlens_lab](../../examples/freshlens_lab/README.md)<br>[test/freshlens](../../test/freshlens/README.md) |
| [海面上昇による淡水レンズ・沿岸帯水層の変化](#uc-sea-level-rise) | [淡塩2層](salt.md)+[潮位・海面](tide.md)+[地下水](gwflow.md)+[中断と再開](restart.md) | [freshlens_island](../../examples/freshlens_island/README.md) |
| [河口の塩水くさび](#uc-salt-wedge) | [淡塩2層](salt.md)+[潮位・海面](tide.md) | [estuary_barrage](../../examples/estuary_barrage/README.md)<br>[test/saltwedge](../../test/saltwedge/README.md)<br>[test/salt](../../test/salt/README.md) |
| [河口堰と周辺地盤の塩水化](#uc-barrage) | [淡塩2層](salt.md)+[地下水](gwflow.md)+[潮位・海面](tide.md) | [estuary_barrage](../../examples/estuary_barrage/README.md) |
| [地下ダム(止水壁)による塩水浸入の阻止と貯留](#uc-subsurface-dam) | [淡塩2層](salt.md)+[地下水](gwflow.md)+[地理情報](geoinfo.md) | [tidal_aquifer](../../examples/tidal_aquifer/README.md)<br>[subsurface_dam](../../examples/subsurface_dam/README.md)<br>[test/gwsill](../../test/gwsill/README.md)<br>[test/gwtide](../../test/gwtide/README.md)<br>[test/gwwall](../../test/gwwall/README.md) |
| [沿岸帯水層の潮汐応答](#uc-tidal-aquifer) | [淡塩2層](salt.md)+[潮位・海面](tide.md)+[地下水](gwflow.md) | [tidal_aquifer](../../examples/tidal_aquifer/README.md)<br>[subsurface_dam](../../examples/subsurface_dam/README.md)<br>[test/gwtide](../../test/gwtide/README.md)<br>[test/gwwall](../../test/gwwall/README.md) |
| [遡上した海水の行き先](#uc-saltwater-fate) | [淡塩2層](salt.md)+[潮位・海面](tide.md) | [coastal_salinity_recovery](../../examples/coastal_salinity_recovery/README.md)<br>[test/saltledger](../../test/saltledger/README.md) |
| [浸水した低地の排水と帯水層の回復](#uc-salinity-recovery) | [淡塩2層](salt.md)+[地下水](gwflow.md)+[構造物](structure.md)+[潮位・海面](tide.md) | [coastal_salinity_recovery](../../examples/coastal_salinity_recovery/README.md)<br>[test/saltledger](../../test/saltledger/README.md) |
| [汽水域の塩分濃度の分布](#uc-brackish) | 未対応 | — |

**要点**

<a id="uc-intrusion"></a>**帯水層への海水浸入・後退**
- fn_salt(f_salt_gw = 1)と f_gwlateral = 1、海域マスク。
- 鋭利界面近似で、汽水(混合)は作られない。平衡は Ghyben-Herzberg。

<a id="uc-upconing"></a>**揚水による海水浸入・井戸の塩水化**
- [帯水層への海水浸入](#uc-intrusion)の構成に、揚水 f_gwpump = 1(沿岸の井戸)を加える。
- 揚水は淡水を先に汲む(浅井戸のスクリーンの近似)。淡水で足りない分が塩水の混入として現れる。
  くさびの引き寄せと井戸の周りの界面の上昇は側方流と塩水層の力学が表すが、井戸の直下に立つ
  塩水の円錐(アップコーニング)の形と、井戸水に塩水が混ざり始める時期は表れない
  ([淡塩2層の注意](salt.md#結果の偏りと校正))。

<a id="uc-freshwater-lens"></a>**淡水レンズ(島嶼・砂州)**
- 涵養を雨で与え(浸透能の大きい Green-Ampt で地下へ)、f_salt_gw = 1・f_gwlateral = 1 と海域マスク・潮位。初期を海面まで
  全層塩水(fn_salt_hgs0)にして定常まで回す(有効間隙率 × レンズの厚さ / 涵養 の 10 倍ほどの時間)。
- 島の幅 / Δx が 20 程度で、レンズの厚さに数 % の誤差がある(一次の精度。[test/freshlens](../../test/freshlens/README.md))。
  界面は鋭利で(海水 50 % 程度の等濃度面に当たる)、混合の遷移帯は表さない。幅と深さが同じ程度の水槽の鉛直の流れは
  表せない([freshlens_lab](../../examples/freshlens_lab/README.md))。

<a id="uc-sea-level-rise"></a>**海面上昇による淡水レンズ・沿岸帯水層の変化**
- 定常のレンズの保存状態から潮位を上げて再開する(f_state_restore = 2)。海岸線が動くときは、海面ごとに海域マスクを
  作って全層塩水から計算する(保存状態から海域マスクを変えると、新しく海にしたセルに海の水柱が入らない。handoff 00au)。
- レンズの持ち上がり(海岸線が動かなければ体積はほぼ変わらない)・浅い基盤の上でのわずかな増加・海岸線の後退による縮小が
  表せる。遷移帯の広がり・越波・蒸発散の変化は扱っていない。
- 地下水面が地表に出た海岸の湧水は浅水流で海へ流れる(時間刻みを浅水流のクーラン数で決める)。海岸線が低い島では、地下水位が
  地形で頭打ちになり、海岸線の後退より大きくレンズが縮む([freshlens_island](../../examples/freshlens_island/README.md))。

<a id="uc-salt-wedge"></a>**河口の塩水くさび**
- f_salt_surf = 1 に、河川の流入(淡水)と潮位(塩水)を与える。
- 河口に残る淡水の厚さは川の流量から決まる。くさびの長さは界面の粗度 salt_ni で変わるので、観測した先端の位置で校正する。
- 潮汐が強く、層が混ざる河口(部分混合・強混合)には当てはまらない。

<a id="uc-barrage"></a>**河口堰による塩水くさびの遡上の阻止と、周辺地盤の塩水化**
- f_salt_surf = 1・f_salt_gw = 1。堰は地形の段(天端を満潮位より高く = ゲートを閉じた平常時)。海は計算する海と沖の
  海域マスク、海底の下の帯水層は fn_salt_hgs0 で全層を塩水にし、陸の帯水層は前段の出水と降雨で淡水を満たす。
- 平面 2 次元(鉛直の流速分布・混合は解かない)。河床の直下の塩水化は即時入替で上限側、f_salt_exch = 2 が下限側の感度の
  ケース([淡塩2層](salt.md))。ゲート操作(出水時の開放)は未対応。

<a id="uc-tidal-aquifer"></a>**沿岸帯水層の潮汐応答**
- 潮位の時系列が、そのまま地下の海側の境界水頭になる。海と地下は、淡塩2層を経由してだけつながる(f_salt_gw = 1 と
  f_gwlateral = 1)。振幅の減衰と位相の遅れは Jacob・Ferris の解に合い、実効の海岸は海のセルの中心にある。
- 地下水は不圧の 1 層なので、被圧帯水層の弾性貯留による遠くまでの応答と、砂浜の勾配による平均水位の上昇は表さない。
- 塩水を分けないなら、海の潮位か、井戸で観測した水位を、水位規定セルに与えて計算してもよい(淡塩2層は要らない。例題
  subsurface_dam)。厚い帯水層では、遅れが長めに出ることがある。

<a id="uc-subsurface-dam"></a>**地下ダム(止水壁)による塩水浸入の阻止と貯留**
- 水を通さない壁は、壁の列の土層厚 fn_sd を「地表 − 天端」にして表せる。f_salt_sill = 1 で、天端より下の塩水を壁に
  通さない。壁の厚さは格子幅になり、計算の途中で壁を造れない。
- 漏れのある壁と、セルよりずっと薄い壁は、薄い止水壁(f_gwwall = 1)でセルの境に置く。壁のない計算の保存状態から、壁を
  立てて再開できる。止水壁を挟む潮汐応答は[沿岸帯水層の潮汐応答](#uc-tidal-aquifer)の構成で見る。
- どちらも、残った塩水は混ざって薄まらず、天端を越える流れの抵抗は格子幅で変わる。

<a id="uc-saltwater-fate"></a>**高潮・津波の遡上した海水の行き先(塩水の面的分布)**
- 遡上した海水は、自動的に塩水として追跡される(Hss 出力)。地下の塩水(f_salt_gw = 1)も有効にすると、浸透した海水が
  帯水層へ入る(f_salt_exch)。塩水の出入りは台帳 salt.csv で追う。
- 塩水の体積を追う(濃度は持たない)ので、蒸発による濃縮・塩類集積は表さない。それには水質の
  [高潮・津波で浸かった土地の塩分](#uc-flood-salinity)を使う。

<a id="uc-salinity-recovery"></a>**津波・高潮で浸水した低地の排水と、帯水層へ浸透した海水の回復**
- 排水機場が地表の塩水層を運ぶように f_salt_struct = 1。3 段を再開(f_state_restore = 2)でつなぐ: 浸水の前の地下水の
  スピンアップ → 浸水と排水(実時間)→ その後の数年(時間の圧縮)。排水量・浸透量・帯水層の塩水の体積は salt.csv で比べる。
- 濃度を持たないので、井戸水が飲用の基準に戻る日数は出ない(塩水の体積と界面の高さで回復の度合いを比べる)。井戸は上部の
  淡水から先に汲む。

<a id="uc-brackish"></a>**汽水域の塩分濃度の分布(塩水の体積と濃度の連動)**
- 計画中: 淡塩 2 層の交換・揚水と、水質の濃度の整合(汽水の濃度を持つ帯水層)。淡塩 2 層は鋭い界面の近似で、汽水(混合)
  は作られない。
- 今できること: 別々には表せる。塩水の体積は[遡上した海水の行き先](#uc-saltwater-fate)、濃度は
  [高潮・津波で浸かった土地の塩分](#uc-flood-salinity)。

## 土砂・斜面

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [降雨による斜面崩壊 → 土石流 → 氾濫](#uc-landslide-debris) | [土砂・地形変化](geomorph.md)+[地下水](gwflow.md) | [debris_dam](../../examples/debris_dam/README.md)<br>[test/slide](../../test/slide/README.md)<br>[test/debris](../../test/debris/README.md) |
| [土石流の到達範囲・堆積(扇状地)](#uc-debris-fan) | [土砂・地形変化](geomorph.md) | [debris_fan](../../examples/debris_fan/README.md)<br>[debris_fan_flume](../../examples/debris_fan_flume/README.md)<br>[ashfall_lahar](../../examples/ashfall_lahar/README.md)<br>[debris_dam](../../examples/debris_dam/README.md)<br>[test/debris](../../test/debris/README.md) |
| [天然ダムの形成・越流・決壊洪水](#uc-landslide-dam) | [土砂・地形変化](geomorph_applications.md#7-天然ダムの形成と決壊) | [debris_dam](../../examples/debris_dam/README.md) |
| [砂防施設(遊砂地・砂防堰堤)の効果](#uc-sabo) | [土砂・地形変化](geomorph_applications.md#6-砂防施設遊砂地砂防堰堤)(+[構造物](structure.md)・[河道](channel.md)) | [ashfall_lahar](../../examples/ashfall_lahar/README.md) |
| [貯水池の堆砂・排砂](#uc-reservoir-sediment) | [土砂・地形変化](geomorph.md)+[規定底面運動](bedmotion.md) | [reservoir_sediment](../../examples/reservoir_sediment/README.md)<br>[test/suspend](../../test/suspend/README.md)<br>[test/fluvroute](../../test/fluvroute/README.md) |
| [土砂バイパストンネルによる堆砂の軽減](#uc-sediment-bypass) | [土砂・地形変化](geomorph.md) | [sediment_bypass](../../examples/sediment_bypass/README.md) |
| [火山泥流(ラハール)・降灰後の泥流](#uc-lahar) | [土砂・地形変化](geomorph_applications.md#4-ラハール火山泥流)+[降雨・気象](forcing.md) | [ashfall_lahar](../../examples/ashfall_lahar/README.md) |
| [土石流による岩盤の侵食](#uc-bedrock) | [土砂・地形変化](geomorph.md) | [debris_bedrock](../../examples/debris_bedrock/README.md)<br>[test/dbrock](../../test/dbrock/README.md) |
| [貯水池の濁水の潜り込みと長期化](#uc-density-current) | 未対応 | — |
| [落石の軌跡と到達(個々の石)](#uc-rockfall-trajectory) | 未対応 | — |

**要点**

<a id="uc-landslide-debris"></a>**降雨で誘発される斜面崩壊 → 土石流 → 氾濫**
- f_slide に、浸透(Green-Ampt)と側方流を組み合わせる。しくみは[入門](debris_flow.md)。
- 崩壊の安定判定は地下水位(間隙水圧)に連動する。浸透を有効にしてこそ「降雨誘発」になる。

<a id="uc-debris-fan"></a>**斜面崩壊から谷を下る土石流の到達範囲・堆積(扇状地の住宅地)**
- 崩壊深の分布 fn_dbinit(土塊の含水は崩壊域の初期水深)と f_debris(石礫型は高橋・中川 f_dbed = 3・f_dbres = 3)、f_dbstop = 1。
  危険度は最大流動深 D9999・最大流体力 F9999(f_out_dmax・f_out_fmax)。しくみは[入門](debris_flow.md)。
- 崩壊の位置・量・含水量は与える(崩壊を予測するなら[降雨による斜面崩壊](#uc-landslide-debris)の f_slide)。流動深・流体力は、
  谷底を 3 セル以上で解像する格子で読む。4 近傍(p_diagratio = 0)は、粗い格子では斜めの谷を流れ下れない([8 近傍と 4
  近傍](connectivity.md))。

<a id="uc-landslide-dam"></a>**山体崩壊・土石流 → 河道閉塞(天然ダム)→ 越流 → 決壊洪水**
- f_release・f_slide と土石流・堆積(走路の連行は f_dbed = 4)。越流による堤体の侵食は高橋・中川(f_dbed = 3・
  f_dbimm = 1)と掃流砂 f_fluvial。湛水域を含むので、安定判定は f_slide_seep = 1。しくみは[入門](debris_flow.md#kin)。
- 堆積した地形が流れを自動的に堰き止める。決壊の速さは、湛水量・堤体の法面の勾配・緩い区間の土砂を運ぶ式に敏感。

<a id="uc-sabo"></a>**砂防施設(遊砂地・砂防堰堤)の効果検討**
- 施設あり・なしの 2 ケースを比べる。遊砂地は地形の掘り込み、不透過の堰堤は不侵食の地形(z に足して sd = 0)、透過型は
  堤体とカルバート(水だけ通す = 捕捉の上限側の評価)。しくみは[入門](debris_flow.md#stop)。
- 単一粒径なので、粒径による捕捉の選択は表せない(流木の捕捉は[流木](driftwood.md)を併用)。結果はランク数によらずビット
  再現するので、2 ケースの差を施設の効果として数値誤差と切り分けられる。

<a id="uc-reservoir-sediment"></a>**貯水池の堆砂・排砂**
- ダムと排砂ゲートは地形で表す(構造物は土砂を運ばない)。ゲートは規定底面運動(fn_bedmotion)でセルの地盤を下げて開け、
  堆砂の保存から f_state_restore = 2 で続ける。越流部の天端は 2 セル以上にする(1 セルでは越流量が過大。
  2 セルにできなければ f_overfall = 1。[越流と段落ち](overflow.md#41-堤防堰の表し方を選ぶ))。しくみは[入門](river_sediment.md)。
- 砂礫は掃流砂 f_fluvial(fluv_slope = 1・fluv_stepcap = 1)、シルトは浮遊土砂 f_suspend と f_bedfines、何十年分は morfac。
- デルタの前面は安息角で決まり観測より急。濁水の潜り込み(密度流)・成層は表さない
  ([貯水池の濁水の潜り込み](#uc-density-current))。粒径による分級は混合粒径 f_bedmix。

<a id="uc-sediment-bypass"></a>**土砂バイパストンネルによる堆砂の軽減**
- 分派堰とダムは地形、トンネルは谷の外に刻んだ幅 1 セルの溝(底は土層厚 0)で表し、水も土砂も同じ式で流す。カルバートは
  水しか運ばない。幅 1 セルの呑口に土砂が集まるので、fluv_dzmax の上限で呑口が埋まらないか確かめる。
- 天井がないので満管・圧力流れ、側壁の摩擦、トンネルの底の摩耗は表さない。効果は出水の大きさの分布で大きく変わるので、
  トンネルの容量を超える出水を含めて比べる。堆砂の進み方そのものは[貯水池の堆砂・排砂](#uc-reservoir-sediment)。

<a id="uc-lahar"></a>**火山泥流(ラハール)・降灰後の降雨泥流・融雪型泥流**
- 濃度が変わる混合体(f_dbed = 1・2 と f_dbres = 4 か 1、f_dbwet = 1。浸透を計算するなら f_dbwet = 2)。発生は降灰層
  (sd)の侵食・濃度付きの区間流入・決壊の連鎖。降灰による浸透能の低下は Green-Ampt で直接与え、融雪水は流入で与える。
  しくみは[入門](debris_flow.md#kin)。
- 希薄な流れ(火砕サージ・降灰の輸送)と熱的な相互作用は対象外。

<a id="uc-rockfall-trajectory"></a>**落石の軌跡と到達(個々の石)**
- 方針の外(ラスタ): 個々の石の運動(跳ね・転がり)は追わない。
- 今できること: 崖の崩落と崖錐(f_rockfall)は、崩れた体積を脚部へ移す規則まで([崖の後退](#uc-mesa))。

## 流木・瓦礫

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [流木を伴う洪水・土石流](#uc-driftwood) | [流木](driftwood.md)(+[土砂・地形変化](geomorph.md)) | [bridge_wood_jam](../../examples/bridge_wood_jam/README.md)<br>[timberyard](../../examples/timberyard/README.md)<br>[tsunami_town](../../examples/tsunami_town/README.md)<br>[test/driftwood](../../test/driftwood/README.md) |
| [橋・堰堤の流木の詰まりと迂回氾濫](#uc-bridge-jam) | [流木](driftwood.md) | [bridge_wood_jam](../../examples/bridge_wood_jam/README.md)<br>[woodjam_flume](../../examples/woodjam_flume/README.md) |
| [スリット堰堤・暗渠の流木による閉塞](#uc-culvert-jam) | [流木](driftwood.md)+[構造物](structure.md) | [test/driftwood](../../test/driftwood/README.md) |
| [海岸林・河畔林の木の流出](#uc-tree-loss) | [木の流出と倒伏](vegloss.md)+[土砂・地形変化](geomorph.md)(+[流木](driftwood.md)) | [tsunami_treeloss](../../examples/tsunami_treeloss/README.md)<br>[test/vegloss](../../test/vegloss/README.md) |
| [高潮による貯木場からの材木の流入](#uc-timberyard) | [流木](driftwood.md)+[潮位・海面](tide.md) | [timberyard](../../examples/timberyard/README.md) |
| [津波・高潮・洪水による家屋の破壊と瓦礫](#uc-building-debris) | [家屋破壊・瓦礫](bldgdebris.md)(+[流木](driftwood.md)・[潮位・海面](tide.md)) | [tsunami_town](../../examples/tsunami_town/README.md)<br>[tsunami_debris](../../examples/tsunami_debris/README.md)<br>[drifting_ships](../../examples/drifting_ships/README.md)<br>[levee_breach](../../examples/levee_breach/README.md)<br>[debris_dam](../../examples/debris_dam/README.md)<br>[test/bldgdebris](../../test/bldgdebris/README.md) |
| [船・車・コンテナの行き先の確率(津波・高潮・洪水)](#uc-drift-map) | [漂流物の行き先の確率](drifters.md)(+[潮位・海面](tide.md)) | [drifting_ships](../../examples/drifting_ships/README.md)<br>[test/drifters](../../test/drifters/README.md) |
| [箱・コンテナなどの漂流(1 個ずつ追う)](#uc-drifting-boxes) | [外部連携(BMI)](../../bmi/README.md#漂流する物体の見本) | [tsunami_debris](../../examples/tsunami_debris/README.md)<br>[test/bmi_drift](../../test/bmi_drift/README.md) |
| [船の漂流と係留(1 隻ずつ追う)](#uc-ships) | [外部連携(BMI)](../../bmi/README.md#船の漂流と係留の見本) | [moored_ship](../../examples/moored_ship/README.md)<br>[drifting_ships](../../examples/drifting_ships/README.md)<br>[test/bmi_drift](../../test/bmi_drift/README.md) |
| [車両の漂流(1 台ずつ追う)、漂流物の衝突の力](#uc-floating-objects) | 未対応 | — |

**要点**

<a id="uc-driftwood"></a>**流木を伴う洪水・氾濫、土石流と流木の混合流れ**
- 立木ストック(dw_stock0・fn_dwstock)、発生(水理的流失 dw_wrec・侵食連行 dw_droot)、停止(dw_wstop)。土石流との
  混合は、f_debris と同時に有効にするだけ。土石流で生じた流木の運搬は検定していない(test/driftwood の構成 1 では、
  流れが喫水より浅く、流木は近くで止まる)。
- 流木量のラスタ場としての概算(Wd9999 = 期間最大の到達量が流木のハザードマップ)。個別の流木の追跡、丸太が掛かるかの
  幾何的な判定、衝突力は対象外。

<a id="uc-bridge-jam"></a>**橋・透過型堰堤に流木が詰まって起きる堰上げと迂回氾濫**
- 橋・堰堤の透過部のセルに捕捉率 fn_dwtrap(与件)。集積の抵抗 f_dwjam = 1。流木なし・f_dwjam = 0・1 の 3 ケースを比べる。
- 抵抗の係数 dw_jamcd・dw_jamphi は校正値。既定は、枝葉と一緒に流れてきて溜まった集積の水路の実験に合う。箱形に隙間なく
  詰まる最大の場合は、もっと大きい値を使う([係数の選び方](driftwood.md#構造物での捕捉と集積fn_dwtrap))。
- 掛かるかどうかは判定しない。集積の形・崩壊と、桁による圧力流れは対象外。橋での堰上げは、実測と比べていない。

<a id="uc-culvert-jam"></a>**スリット堰堤の抜き口・暗渠の呑口が流木で塞がって起きる通水量の低下**
- 開口をカルバートで表し、culv_jam = 1(流入口のセルの流木のうち、カルバートが引いた水の割合が集積し、その実材積から
  流量則に損失を足す)。f_dwjam = 0 と 1 を比べる。
- 損失は集積の実材積と開口の断面積だけの関数(独自の定式)。完全な閉塞にはならない。流木は水と同じ割合で流入口へ向かう
  とみなす。

<a id="uc-tree-loss"></a>**海岸林・河畔林の木の流出(林床の侵食と倒伏)**
- 樹木の抵抗 fn_vegdrag1 に、根の強さと深さ fn_vegloss・幹の後流の乱れ fn_vegturb・砂の計算を組む。林床が掘れて根の支えが
  減り、流れの力で倒れ、抵抗が減って流れが集まる。立木の材積 fn_dwstock を与えると流木になる。
- 残るか全部失われるかの境目が鋭いので、波の高さと長さ・根の強さ・林床が掘れるかどうかを変えた幅で読む。どこの木が残るかは
  当てられない([tsunami_treeloss](../../examples/tsunami_treeloss/README.md))。
- 木 1 本ごとの違い、漂流物や波の先端の衝撃、浮力は入らない([限界](vegloss.md#できないことと精度の限界))。

<a id="uc-timberyard"></a>**高潮による貯木場からの材木の流入(伊勢湾台風型)**
- 貯木場・市街地は通常セルと初期水位(海域マスクは沖側だけ)。材木のストックを貯木場のセルに与え、水理的流失を「高潮に
  よる係留切れ」として使う(dw_hrec を平常の水深より高く)。
- 材木の到達・堆積のマップ(Wd9999)まで。個別の材木の衝突力は対象外(指針の衝撃力式への入力は出力から得られる)。

<a id="uc-building-debris"></a>**津波・高潮・洪水による木造家屋の破壊と瓦礫の流動・堆積**
- 家屋のストック fn_bdstock(木造率込み)と破壊可能な割合 fn_bdfrac。浸水深(被害関数)か荷重(流木・瓦礫込み)で破壊を判定し、
  空隙率への帰還 f_bdgv で破壊が流れへ返る。
- 破壊率(Bs)・瓦礫の到達と堆積(Bd9999)・荷重込みの流体力(Fd9999)まで。個別の家屋・瓦礫と衝突力は対象外(衝撃荷重は後処理)。
- 瓦礫は水と同じ速さで動くので、押し波の間の到達の時刻は早い側、到達の範囲は遠い側の見積もりになる(例題 tsunami_debris。実際の遅れの
  目安は[瓦礫モデルの解説](bldgdebris_models.md#6-瓦礫が運ばれる速さと水からの遅れ) §6)。

<a id="uc-drift-map"></a>**船・車・コンテナの行き先の確率(津波・高潮・洪水)**
- 1 隻でも 1 台でも、行き先を確率の地図で出す。出発点の円と喫水だけで始められ、岸壁・橋・避難路などに着く確率も出る。広がりの係数の根拠は
  少ないので、3 通りの係数を並べて幅を見る([設定の選び方](drifters.md#設定の選び方))。
- 波源・潮位・建物の有無で変わる分は、1 枚の地図に入らない。流れの計算を分けて、地図を並べる。流れの計算が外れると、実際には多くの船が
  行く所が 0 になる([例題](../../examples/drifting_ships/README.md))。
- 車は、浮き始める水深を喫水として与える概算。水が車の中に入って沈む変化は入らない。向き・係留索・接触が要るなら、1 隻ずつ追う
  ([船の漂流と係留](#uc-ships))。

<a id="uc-drifting-boxes"></a>**箱・コンテナなどの漂流(1 個ずつ追う)**
- 計算本体は個々の物体を追わない(ラスタの方針)。四角い物体を 1 個ずつ動かす Python の見本 `drift_bodies.py` を、BMI で流れの計算と
  つなぐ。物体の一覧と、物体を止める壁・建物を CSV で与える。
- 抗力・付加質量・床の摩擦・物体どうしの接触までを解く。物体が流れを押し返す力は `--reaction` で入れる(横への広がりに効く)。
  衝撃力は出ない。係数の既定は津波の漂流物の文献の値。
- 箱の水槽実験との比べでは、岸へ向かう動きは合い、引き波で戻る動きと横への広がりの幅は合わない
  ([例題](../../examples/tsunami_debris/README.md#箱を-1-個ずつ動かすbmi))。

<a id="uc-ships"></a>**船の漂流と係留(1 隻ずつ追う)**
- 箱の見本を船に広げた `drift_ships.py` を、BMI で流れの計算とつなぐ。向きと水深で変わる抗力と付加質量、係留索の張力と切断、風の力、
  座礁までを解く。横倒しと浸水、防舷材の反力は入らない。行き先の地図だけなら、Python の要らない[行き先の確率](#uc-drift-map)で足りる。
- 係留中の船は `--reaction` を付けずに計算する(付けると、力の一部を二重に数える)。綱の張力は安全側の見積もりにならない
  (模型の実験で計測の 0.5〜0.9 倍。[例題](../../examples/moored_ship/README.md#張力が小さく出る理由))。
- 流された船の行き先は、初めの位置と向きのわずかな違いで変わる。出発点や係数を変えた多数回を計算し(`--trials`。値の幅と回数の目安は
  [漂流物の行き先の解説](drift_prediction.md#6-使い方))、船が通る割合・座礁する割合の地図を見る(`--map`)。格子が粗いと、船を運ぶ渦と
  岸沿いの流れが弱く出て、行き先がずれる(水位を比べても気づけない)。格子を半分にしても行き先が変わらないことを確かめる
  ([例題](../../examples/drifting_ships/README.md#case-1-で沖へ出る船が足りない理由))。

<a id="uc-floating-objects"></a>**車両の漂流(1 台ずつ追う)、漂流物の衝突の力**
- 計画中(外部連携): 車両では、浮き始めと、水が車の中に入るまでの浮力を、四角い物体の見本([箱・コンテナなどの漂流](#uc-drifting-boxes))に
  足す必要がある。
- 今できること: 車の行き先の確率の地図([船・車・コンテナの行き先の確率](#uc-drift-map))、流木と瓦礫の到達・堆積のマップと流体力
  ([流木を伴う洪水・土石流](#uc-driftwood)、[家屋の破壊と瓦礫](#uc-building-debris))。衝撃力は後処理。

## 津波・高潮・波

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [高潮・津波の遡上](#uc-surge-runup) | [潮位・海面](tide.md) | [estuary_compound](../../examples/estuary_compound/README.md)<br>[tsunami_town](../../examples/tsunami_town/README.md)<br>[monai_valley](../../examples/monai_valley/README.md)<br>[okushiri_tsunami](../../examples/okushiri_tsunami/README.md)<br>[tsunami_mangrove](../../examples/tsunami_mangrove/README.md)<br>[tsunami_debris](../../examples/tsunami_debris/README.md)<br>[tsunami_dune](../../examples/tsunami_dune/README.md)<br>[tsunami_deposit](../../examples/tsunami_deposit/README.md)<br>[tsunami_treeloss](../../examples/tsunami_treeloss/README.md)<br>[timberyard](../../examples/timberyard/README.md)<br>[coastal_salinity_recovery](../../examples/coastal_salinity_recovery/README.md)<br>[test/tide](../../test/tide/README.md) |
| [津波による家屋の破壊と瓦礫](#uc-building-debris) | [家屋破壊・瓦礫](bldgdebris.md)+[潮位・海面](tide.md) | [tsunami_town](../../examples/tsunami_town/README.md)<br>[tsunami_debris](../../examples/tsunami_debris/README.md)<br>[drifting_ships](../../examples/drifting_ships/README.md) |
| [津波に流された船・車・コンテナの行き先の確率](#uc-drift-map) | [漂流物の行き先の確率](drifters.md)+[潮位・海面](tide.md) | [drifting_ships](../../examples/drifting_ships/README.md)<br>[test/drifters](../../test/drifters/README.md) |
| [津波に流される箱・コンテナ(1 個ずつ追う)](#uc-drifting-boxes) | [外部連携(BMI)](../../bmi/README.md#漂流する物体の見本) | [tsunami_debris](../../examples/tsunami_debris/README.md)<br>[test/bmi_drift](../../test/bmi_drift/README.md) |
| [津波で動く船と係留索の張力(1 隻ずつ追う)](#uc-ships) | [外部連携(BMI)](../../bmi/README.md#船の漂流と係留の見本) | [moored_ship](../../examples/moored_ship/README.md)<br>[drifting_ships](../../examples/drifting_ships/README.md)<br>[test/bmi_drift](../../test/bmi_drift/README.md) |
| [海岸林による津波の減勢](#uc-vegetation) | [地理情報](geoinfo.md#樹木樹林の抵抗)+[潮位・海面](tide.md) | [tsunami_mangrove](../../examples/tsunami_mangrove/README.md)<br>[tsunami_deposit](../../examples/tsunami_deposit/README.md)<br>[tsunami_treeloss](../../examples/tsunami_treeloss/README.md)<br>[test/vegdrag](../../test/vegdrag/README.md) |
| [津波による海岸林の木の流出](#uc-tree-loss) | [木の流出と倒伏](vegloss.md)+[土砂・地形変化](geomorph.md)+[境界条件](boundary.md) | [tsunami_treeloss](../../examples/tsunami_treeloss/README.md) |
| [高潮による貯木場の材木の流入](#uc-timberyard) | [流木](driftwood.md)+[潮位・海面](tide.md) | [timberyard](../../examples/timberyard/README.md) |
| [高潮と豪雨が重なる沿岸の浸水](#uc-compound) | [潮位・海面](tide.md)+[境界条件](boundary.md)+[降雨・気象](forcing.md) | [coastal_compound_flood](../../examples/coastal_compound_flood/README.md) |
| [洪水・高潮・高波が重なる河口](#uc-estuary-compound) | [境界条件](boundary.md)+[沿岸の波浪場](wavefield.md) | [estuary_compound](../../examples/estuary_compound/README.md) |
| [津波・高潮で浸水した低地の排水と塩水](#uc-salinity-recovery) | [淡塩2層](salt.md)+[構造物](structure.md)+[潮位・海面](tide.md) | [coastal_salinity_recovery](../../examples/coastal_salinity_recovery/README.md) |
| [断層による津波と沿岸の隆起・沈降](#uc-fault-tsunami) | [規定底面運動](bedmotion.md)+[境界条件](boundary.md) | [tsunami_fault](../../examples/tsunami_fault/README.md)<br>[tsunami_coast](../../examples/tsunami_coast/README.md)<br>[okushiri_tsunami](../../examples/okushiri_tsunami/README.md)<br>[test/nhbottom](../../test/nhbottom/README.md) |
| [河川津波(津波の河川遡上)](#uc-river-tsunami) | [潮位・海面](tide.md)+[河道](channel.md) | [tsunami_meander](../../examples/tsunami_meander/README.md)<br>[estuary_compound](../../examples/estuary_compound/README.md)<br>[test/borefront](../../test/borefront/README.md) |
| [川をさかのぼる潮汐(増幅・遅れ・短い周期の成分)](#uc-tidal-river) | [潮位・海面](tide.md)+[境界条件](boundary.md) | [delaware_tide](../../examples/delaware_tide/README.md) |
| [分散性のある津波・波(ソリトン分裂など)](#uc-dispersive) | [浅水流計算](swflow.md) | [tsunami_meander](../../examples/tsunami_meander/README.md)<br>[monai_valley](../../examples/monai_valley/README.md)<br>[landslide_tsunami](../../examples/landslide_tsunami/README.md)<br>[tsunami_fault](../../examples/tsunami_fault/README.md)<br>[test/nhbore](../../test/nhbore/README.md)<br>[test/nhsolitary](../../test/nhsolitary/README.md)<br>[test/nhshelf](../../test/nhshelf/README.md)<br>[test/nhbreak](../../test/nhbreak/README.md) |
| [地すべり・海底地すべりによる津波](#uc-landslide-tsunami) | [土砂・地形変化](geomorph.md)+[境界条件](boundary.md) | [landslide_tsunami](../../examples/landslide_tsunami/README.md)<br>[test/bedslide](../../test/bedslide/README.md) |
| [津波堆積物(巻き上げと遡上域への堆積)](#uc-tsunami-deposit) | [土砂・地形変化](geomorph_applications.md#1-津波堆積物津波高潮による巻き上げと遡上域への堆積)(+[水質](wq.md)) | [tsunami_dune](../../examples/tsunami_dune/README.md)<br>[tsunami_deposit](../../examples/tsunami_deposit/README.md)<br>[tsunami_harbor](../../examples/tsunami_harbor/README.md)<br>[test/suspbeta](../../test/suspbeta/README.md) |
| [海岸の波高・波向の分布](#uc-waves) | [沿岸の波浪場](wavefield.md) | [test/wfshoal](../../test/wfshoal/README.md)<br>[test/wfshadow](../../test/wfshadow/README.md)<br>[test/wfreflect](../../test/wfreflect/README.md)<br>[rip_current](../../examples/rip_current/README.md)<br>[rip_current_lab](../../examples/rip_current_lab/README.md)<br>[longshore_lab](../../examples/longshore_lab/README.md)<br>[estuary_compound](../../examples/estuary_compound/README.md) |
| [波によるセットアップ・沿岸流](#uc-setup) | [沿岸の波浪場](wavefield.md#流れへの作用wf_flow)+[境界条件](boundary.md) | [test/wfcurrent](../../test/wfcurrent/README.md)<br>[test/periodic](../../test/periodic/README.md)<br>[rip_current](../../examples/rip_current/README.md)<br>[rip_current_lab](../../examples/rip_current_lab/README.md)<br>[longshore_lab](../../examples/longshore_lab/README.md)<br>[estuary_compound](../../examples/estuary_compound/README.md) |
| [河口・潮流・離岸流の上の波](#uc-wave-current) | [沿岸の波浪場](wavefield.md#流れによる波の変化f_wf_current) | [test/wfdoppler](../../test/wfdoppler/README.md)<br>[estuary_compound](../../examples/estuary_compound/README.md)<br>[rip_current](../../examples/rip_current/README.md)<br>[rip_current_lab](../../examples/rip_current_lab/README.md) |
| [離岸流(沿岸砂州の溝・波状の汀線)](#uc-rip) | [沿岸の波浪場](wavefield.md#流れへの作用wf_flow)+[拡散項](diffusion.md) | [rip_current](../../examples/rip_current/README.md)<br>[rip_current_lab](../../examples/rip_current_lab/README.md) |
| [沿岸漂砂・浜の侵食と回復](#uc-coastal-sediment) | [沿岸の波浪場](wavefield.md#土砂への作用f_wfsed)+[土砂・地形変化](geomorph.md) | [delta](../../examples/delta/README.md)<br>[test/wfsed](../../test/wfsed/README.md)<br>[test/wfswash](../../test/wfswash/README.md) |
| [弧状デルタ・汀線の均し・砂嘴](#uc-arcuate-delta) | [土砂・地形変化](geomorph.md) | [delta](../../examples/delta/README.md)<br>[test/wave_shore](../../test/wave_shore/README.md) |
| [台風による高潮の発生(気圧低下と風)](#uc-typhoon-surge) | 未対応 | — |
| [吹送流・風による水位のセットアップ](#uc-wind-setup) | 未対応 | — |
| [越波量の計算(波の打ち上げ)](#uc-overtopping-calc) | 未対応 | — |
| [港内の波の回折・反射](#uc-diffraction) | 未対応 | — |
| [風による波の発達(風波)](#uc-wind-waves) | 未対応 | — |

**要点**

<a id="uc-surge-runup"></a>**高潮・津波の遡上**
- 海域マスクと、潮位・水位の時系列。沖の発生と伝播は外部から水位で受ける(発生から計算するなら
  [断層による津波](#uc-fault-tsunami))。
- 狭い谷の奥の遡上高は、谷の幅が 1〜2 セルだと低く出る。谷のまわりを[ネスティング](nest.md)で細かくして、格子への依存を
  確かめる([monai_valley](../../examples/monai_valley/README.md))。

<a id="uc-fault-tsunami"></a>**地震(断層)による津波の発生〜伝播〜遡上と、沿岸の隆起・沈降**
- 断層のパラメータを utils/fault2disp で地盤変位の表に変換し、fn_bedmotion に与える。水域は初期水位 f_htype = 2 の
  「解く海」(海域マスクを使わない)で、辺は長波放射。経緯度・投影座標・地理参照つきの格子のどれでもよい。
- 陸と海が同じ変位で動くので、沈降した低地の浸水、隆起域から広がる波、湾の中の重なりまで同じ計算に入る。長波近似で
  十分なのは震源の幅 ≫ 水深のとき。狭い変位の近地は非静水圧の f_nh_bottom。
- 地盤の動きに時間をかけないなら、変位の後の地形と、変位と同じ形の初期水位(f_htype = 3)から始めてもよい。遡上高は、
  島の全体の平均が計測と合っても、海岸によっては 1〜2 割外れる([okushiri_tsunami](../../examples/okushiri_tsunami/README.md))。

<a id="uc-river-tsunami"></a>**河川津波(津波の河川遡上)**
- 河口の海域セルに津波の波形を与える。
  川を上る津波の先頭は段波になり、既定では、先頭の 1〜3 セルに、段差の 4 割前後の計算上の尖りが立つ。最大の水深・水位や到達を
  読むなら、`&list_enc` の f_bore_visc = 1 を使う([ENC 格子](encgrid.md#65-段波の先頭の尖りと先頭だけに働く粘性) §6.5)。
- 川が深いほど(洪水・満潮)、津波は弱まらずに奥まで上る。川の流量と潮位を変えて比べる([estuary_compound](../../examples/estuary_compound/README.md))。
- 河道の中は 1 セル 1 水位(断面の中の水位差は表さない)。遡上中のソリトン分裂・波状段波は
  [分散性のある津波・波](#uc-dispersive)。

<a id="uc-tidal-river"></a>**川をさかのぼる潮汐(増幅・遅れ・短い周期の成分)**
- 下流の端の海域セルに、観測所の潮位を与える(分潮の和の作り方は例題の make_init.py)。川の流量は内部ソースで入れ、潮の届く
  上流端まで、干潟と湿地を含めて計算する(堤防の内側の低地は、湿地や堤防の地図で確かめて外す)。
- 岸が斜めの川では、既定の設定だと余分な抵抗が付き、上流の潮が小さく出る。`f_hcap_upwind = 3`・`f_dry_head_cap = 5` で小さくする。
- 浅い所で育つ 6 時間・4 時間周期の成分は、湿地・干潟の広さと粗度で大きく変わる。4 時間周期の成分は大きめに出やすい
  (水深平均の摩擦のためとみられる)。地球の自転・風・気圧・塩水の重さは入らない。

<a id="uc-dispersive"></a>**分散性のある津波・波(河川遡上津波のソリトン分裂、波状段波、孤立波、短い震源・地すべりの近地)**
- 非静水圧補正 f_nonhydrostatic(研究オプション。既定は静水圧)に、底面勾配項 f_nh_slope・動く底面の加速度項 f_nh_bottom・
  鉛直加速度の移流項 f_nh_advection・砕波スイッチ f_nh_breaking を必要に応じて。格子は水深の 1/4〜1/8、クーラン数 ≲ 0.1 が目安。f_nh_adaptive = 1 で必要な所
  だけ解く。
- 分散関係は 1 層の理論(kH ≲ 2 で有効)。砕波する遡上は、砕波スイッチと渦粘性 nh_break_visc・摩擦で実験則の +8 %。段波の
  第 1 波の扱いには限界がある([tsunami_meander](../../examples/tsunami_meander/README.md))。計算時間は静水圧の 1.1〜2.5 倍。
- エッジ水深は、砕波・段波のない波では両側平均 f_hcap_upwind = 0(既定の 1 と 2 は幅の狭い波を数値拡散で削り、ソリトン分裂の
  先頭の波が育たない。[test/nhshelf](../../test/nhshelf/README.md))、砕波・段波を含むなら 2。

<a id="uc-landslide-tsunami"></a>**地すべり・山体崩壊による津波(貯水池・天然ダム湖・湾の段波)、海底地すべり津波**
- 動く底層 f_bedslide。fn_bsinit で崩壊土塊(平面すべり面)を与え、陸上・水中の流下・造波・伝播・遡上は自動。水を多く
  含む土石流は fn_dbinit で流下させ、bs_hplunge で底層へ引き渡す。水域は「解く海」と辺の長波放射。
- 慣性がない(発火の直後から終端速度)ので、近地の波形・最大波高は概算(貯水池・狭い湾・浅い沿岸が適所)。分散性が要る
  規模は非静水圧補正で(例題の限界の節)。開いた辺のそばは静水圧のまま残るので、水域は広めに取る
  ([水域の広さの決めかた](nonhydrostatic.md#水域の広さの決めかた))。

<a id="uc-tsunami-deposit"></a>**津波による海底の泥・砂の巻き上げと遡上域への堆積(津波堆積物)**
- 浮遊砂 f_suspend と掃流砂 f_fluvial。海は海域マスクでなく(地形変化が働かない)、通常セルと初期水位 f_htype で表す。
  津波は水位規定セルか、沖に置いた水の山で入れ、沖の辺は長波放射(幅 1 行の断面では波の 4 割が反射する)。巻き上げられる
  層は土層厚 sd。しくみは[入門](coastal_sediment.md#tsunami)。
- 砂の巻き上げの式は、f_esform = 2〜4 なら校正が要らない。積もる量は、式と、砂粒の粗度 sed_rn・沈降の係数 f_suspbeta で
  数倍変わるので、設定による幅で読む(tsunami_dune・tsunami_deposit)。単一粒径なので
  厚さと範囲まで(内陸への細粒化は表さない)。泥は浮遊砂の読み替えか、砂と同時なら水質の物質 1 つ。
- 水理実験との比べでは、板倉・岸式は強い流れの巻き上げが足りず、f_esform = 3 は濃度と洗掘が合うが陸へ運ぶ砂が
  多すぎる(tsunami_dune)。港の中の堆積は計測の 6 割ほど(f_esform = 3 と f_suspbeta = 1 で同じくらい)で、渦の中心に
  積もる砂は既定では表さない(tsunami_harbor。二次流の設定で計測に近づくが、確かめたのは 1 例)。

<a id="uc-waves"></a>**海岸の波高・波向の分布(浅水変形・屈折・砕波・防波堤や島の陰)**
- 沖は「解く海」(通常セルと初期水位 f_htype = 2)。沖の辺を入射(wf_bc_side = 1)、海岸に交わる左右の辺を側方 Neumann
  (2)か、北と南の組なら周期(4)にする。沖の波は wf_hm0・wf_trep・wf_dir(・wf_spread)か時系列 wf_val。
- 位相平均・代表周期 1 個・方向ビン(XBeach の定常モード・SnapWave と同じ階層)。回折・風による発達はなく、反射は
  外縁の辺の全反射(wf_bc_side = 3。水槽の側壁・対称の線)だけ。

<a id="uc-setup"></a>**波によるセットアップ・沿岸流・戻り流れ**
- [海岸の波高・波向](#uc-waves)の構成に wf_flow = 2(外力、GLM の Stokes 輸送、波・流れの摩擦)。左右の辺は波・流れとも側方
  Neumann(流れは f_bc_* = 3)か、北と南を周期(どちらも 4)。出力の流速は Lagrangian 平均(底面の流れは u − Wsx)。
- 波による水平の混合は既定でなし(wf_break_visc で加えられる)。方向分散 0 の波は砕波帯より沖に偽の外力が出る
  (方向分散を与える。向きのそろった波の水槽の実験と比べるなら、ビン wf_ntheta を増やす)。
- 沿岸流が波の力と釣り合うまでに、水深 1〜4 m で数分〜20 分、数百 m〜1 km かかる([解説](wavefield_models.md#67-沿岸流が波の力と釣り合うまでの時間と距離))。
  両端が壁の短い浜や、突堤・流入の端の近くの流速は、端の条件で決まる。

<a id="uc-wave-current"></a>**河口・潮流・離岸流の上の波(遡上の阻止・急峻化・流れによる屈折)**
- f_wf_current = 1(流れと双方向にするなら wf_flow = 2 も。dt_wave は 60 s ほどに短くする)。阻止された作用量は台帳 wavefield.csv の blocked。
- 代表周期 1 個なので、阻止はすべてのエネルギーに同時に起こり、阻止の点での反射はない。波浪場のメモリは約 3.6 倍で、
  阻止の近くは準定常の反復の収束が遅い(wf_itmax を上げる)。

<a id="uc-rip"></a>**離岸流(沿岸砂州の溝・波状の汀線の湾入部)**
- [波によるセットアップ・沿岸流](#uc-setup)の構成に、溝で切った砂州か波状の汀線の地形を与える。岸沿いの辺を流れの壁と波浪場の反射の辺(wf_bc_side = 3)にすると、離岸流と離岸流の間の対称の線になる。流れが波を変える双方向の結合は f_wf_current = 1 と、沖の縞を止める背景粘性(f_diffusion_term = 2・p_diffusion_nu)。
- 結合の仕方で離岸流の速さが変わる(野外の規模の例題は片方向の結合が双方向の 2 倍近く、水槽の実験は双方向が 6〜19 % 速い)。水槽の実験と比べると、離岸流の速さは双方向の結合で計測の 6〜9 割、片方向で 6〜8 割。規則波の飽和の砕波は谷と溝の波高を高く見積もる。波群による脈動は出ない。
- 流れの壁は鏡映の線にならない([test/wfreflect](../../test/wfreflect/README.md))。対称の線で切った半分の領域は、広い領域との差を確かめてから使う(例題の片方向の結合では流速の差が rms で 1 % ほど)。溝が等間隔に並ぶ海岸なら、間隔の整数倍の長さを切り取り、北と南を[周期の辺](boundary.md#周期境界f_bc_n--f_bc_s--4)にしてもよい。

<a id="uc-coastal-sediment"></a>**沿岸漂砂・浜の侵食と回復(波浪場による漂砂)**
- wf_flow = 2 の構成に、掃流砂・浮遊砂と f_wfsed = 1。左右の辺は側方 Neumann(土砂も勾配 0)か、北と南を周期。沿岸漂砂量は Qby・Qsy の
  岸沖方向の積分(f_wf_outdiag = 1)。汀線より上への積み上げは遡上域の輸送 f_wfswash = 1(平衡勾配 wfswash_tanbe)。しくみは[入門](coastal_sediment.md)。
- 岸沖の断面だけなら幅 1 セルにする。幅を持たせるなら、北と南の辺を流れも波も周期にする。壁では、強い嵐で砂が余計に減り、側方
  Neumann では、岸に沿う違いが育つと水が入り続けることがある([側方を周期にする](wavefield.md#側方を周期にするf_bc--4))。
- 攪拌は既定で軌道流速だけ(砕波の乱れは f_wfsed_turb)。侵食と回復の釣り合いは wfsed_facsk・wfsed_facas に敏感(校正の
  量)。fn_wave の沿岸漂砂とは排他。

<a id="uc-arcuate-delta"></a>**弧状・カスプ状デルタ、汀線の均し、砂嘴(波を解かない沿岸漂砂)**
- 沖波の有義波高・周期・向き(固定値か時系列)を fn_wave で与える。掃流砂 f_fluvial = 1 が必須。海は通常セルと初期水位。
  しくみは[入門](coastal_sediment.md#longshore)。
- 沖波の CERC 式の沿岸漂砂を、砕波帯の掃流砂として適用する。回折はなく、岸沖の輸送・セットアップ・離岸流は対象外。
  砕波帯より深い水域はどこでも波の源になるので、対象外の水域は海域マスクにするか、波の向きで陰にする。

<a id="uc-typhoon-surge"></a>**台風による高潮の発生(気圧低下と風)**
- 予定なし(気圧の項)。風応力の項は計画中([吹送流・風による水位のセットアップ](#uc-wind-setup))。
- 今できること: 外部の高潮モデルの水位を潮位の時系列として与え、遡上と浸水を計算する([高潮・津波の遡上](#uc-surge-runup))。

<a id="uc-wind-setup"></a>**吹送流・風による水位のセットアップ**
- 計画中: 運動方程式への風応力の項と風速の入力。今は風応力の項がない。

<a id="uc-overtopping-calc"></a>**越波量の計算(波の打ち上げ)**
- 予定なし。沿岸の波浪場は位相平均で、個々の波の打ち上げと越波は解かない。
- 今できること: 外部で推算した越波流量を、護岸の背後のセルに入れる([越波・越流による市街地の浸水](#uc-overtopping))。

<a id="uc-diffraction"></a>**港内の波の回折・反射(港内の静穏度)**
- 予定なし。沿岸の波浪場は回折と、構造物・岸壁での反射を表さない(防波堤の陰は鋭い。反射は外縁の辺の全反射だけ)。
- 今できること: 浅水変形・屈折・砕波と、防波堤や島の陰の波高([海岸の波高・波向の分布](#uc-waves))。

<a id="uc-wind-waves"></a>**風による波の発達(風波)**
- 予定なし。沿岸の波浪場は沖の波を与件とし、風による発達はない。

## 地形変化

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [河床変動・河口砂州のフラッシュ](#uc-river-bed) | [土砂・地形変化](geomorph.md)(+[潮位・海面](tide.md)) | [joganji_flume](../../examples/joganji_flume/README.md)<br>[breach_flume](../../examples/breach_flume/README.md)<br>[breach_mississippi](../../examples/breach_mississippi/README.md)<br>[meander](../../examples/meander/README.md)<br>[meander_cutoff](../../examples/meander_cutoff/README.md)<br>[reservoir_sediment](../../examples/reservoir_sediment/README.md)<br>[test/fluvial](../../test/fluvial/README.md)<br>[test/suspend](../../test/suspend/README.md) |
| [混合粒径の河床変動・表層の粗粒化](#uc-bedmix) | [土砂・地形変化](geomorph.md)+[境界条件](boundary.md) | [joganji_flume](../../examples/joganji_flume/README.md)<br>[debris_fan_flume](../../examples/debris_fan_flume/README.md)<br>[debris_dam](../../examples/debris_dam/README.md)<br>[test/bedmix](../../test/bedmix/README.md)<br>[test/dbmix](../../test/dbmix/README.md) |
| [河口デルタの形成](#uc-delta) | [土砂・地形変化](geomorph.md)+[境界条件](boundary.md) | [delta](../../examples/delta/README.md) |
| [蛇行河道の発達・頸部短絡](#uc-meander) | [土砂・地形変化](geomorph.md) | [meander](../../examples/meander/README.md)<br>[meander_cutoff](../../examples/meander_cutoff/README.md)<br>[test/bendsed](../../test/bendsed/README.md)<br>[test/secsusp](../../test/secsusp/README.md)<br>[test/berode](../../test/berode/README.md)<br>[test/fixation](../../test/fixation/README.md) |
| [バッドランド・火砕丘の谷形成](#uc-badland) | [土砂・地形変化](geomorph.md) | [badland](../../examples/badland/README.md)<br>[badland_round](../../examples/badland_round/README.md)<br>[badland_storm](../../examples/badland_storm/README.md)<br>[test/splash](../../test/splash/README.md)<br>[test/splashlc](../../test/splashlc/README.md) |
| [崖の後退(メサ・ビュート)](#uc-mesa) | [土砂・地形変化](geomorph.md)+[地下水](gwflow.md) | [mesa](../../examples/mesa/README.md)<br>[test/splashstrata](../../test/splashstrata/README.md)<br>[test/rockfall](../../test/rockfall/README.md) |
| [地形発達・侵食速度(実水理駆動 LEM)](#uc-lem) | [土砂・地形変化](geomorph.md) | [mountain_valley](../../examples/mountain_valley/README.md)<br>[bedrock_cover](../../examples/bedrock_cover/README.md)<br>[debris_bedrock](../../examples/debris_bedrock/README.md)<br>[badland](../../examples/badland/README.md)<br>[badland_round](../../examples/badland_round/README.md)<br>[badland_storm](../../examples/badland_storm/README.md)<br>[mesa](../../examples/mesa/README.md)<br>[karst](../../examples/karst/README.md)<br>[tower_karst](../../examples/tower_karst/README.md)<br>[stone_forest](../../examples/stone_forest/README.md)<br>[stratovolcano](../../examples/stratovolcano/README.md)<br>[test/hillsoil](../../test/hillsoil/README.md) |
| [岩盤河道の下刻(道具と被覆)](#uc-bedrock) | [土砂・地形変化](geomorph.md) | [bedrock_cover](../../examples/bedrock_cover/README.md)<br>[mountain_valley](../../examples/mountain_valley/README.md)<br>[debris_bedrock](../../examples/debris_bedrock/README.md)<br>[test/rockinc](../../test/rockinc/README.md)<br>[test/dbrock](../../test/dbrock/README.md) |
| [カルスト地形(ドリーネ群・内陸排水)](#uc-karst) | [土砂・地形変化](geomorph.md)+[地下水](gwflow.md) | [karst](../../examples/karst/README.md)<br>[test/dissol](../../test/dissol/README.md) |
| [タワーカルスト](#uc-tower-karst) | [土砂・地形変化](geomorph.md)+[地下水](gwflow.md) | [tower_karst](../../examples/tower_karst/README.md)<br>[stone_forest](../../examples/stone_forest/README.md) |
| [風による地形(砂丘・飛砂・風食)](#uc-aeolian) | 未対応 | — |
| [波による海食崖の後退・海岸段丘](#uc-sea-cliff) | 未対応 | — |
| [周氷河地形(凍結融解・ソリフラクション)](#uc-periglacial) | 未対応 | — |

**要点**

<a id="uc-river-bed"></a>**河床変動・河口砂州のフラッシュ**
- 掃流砂(f_fluvial)と浮遊砂(f_suspend)に出水のハイドログラフ。汀線の近くは通常セルと初期水位 f_htype = 2 で表し、
  砂州の量は土層厚 sd で与える([海の表し方と土砂の行き先](geomorph.md#海の表し方と土砂の行き先全プロセス共通))。しくみは[入門](river_sediment.md)。
- 越流 → 切り下げ → 流量集中の正のフィードバックは自動。天端が一様なら、切れ込む位置に低所を与える。側岸の崩落は
  f_repose・f_berode。急速なフラッシュでは fluv_dzmax がレートの制限になりうる。

<a id="uc-bedmix"></a>**混合粒径の河床変動(表層の粗粒化・砂礫の河床・分級)**
- 掃流砂 f_fluvial に混合粒径 f_bedmix = 1(粒径階 bmix_d、交換層の初期の割合 bmix_frac0 か fn_bmix)。
  区間流入の給砂には粒径階の組成が要る(inflow_qbfrac か fn_inflow_qbmix)。土石流と組むなら、侵食を動ける粒径階に限る
  f_dbsel = 2。しくみは[入門](river_sediment.md#mixture)。
- 粒度は交換層と下層の 2 枚(鉛直の層序はない)。浮遊するのは粒径階 1 だけで、摩耗による細粒化は表さない。
  土石流の流れ方は代表粒径 db_d50 で決まる。
- 常願寺川の模型(例題 joganji_flume)では、変化の大きさは計測に近いが、変化の場所と表層の粒度の分布は合わない。

<a id="uc-delta"></a>**河口デルタの形成(河口砂州 → 分岐 → ローブの成長 → 流路の乗り換え)**
- 組み方と手順は[適用例の河口デルタ](geomorph_applications.md#2-河口デルタ)。
  海は通常セルと初期水位 f_htype = 2、遠端は長波放射。砂は f_fluvial と容量給砂 fluv_bcfeed = 1、泥は f_suspend の流入
  濃度と f_bedfines。fluv_slope = 1 と f_repose = 1 は必須、morfac は 100〜200。しくみは[入門](coastal_sediment.md#delta)。
- 植生で固まる岸の影響は、出水・低水の繰り返しと定着 f_fixation = 1 で見る(例題では、分流路が細く深くなり、流れの
  乗り換えが遅くなる)。形は分岐の不安定性で実現ごとに変わるので、複数の実現の統計で論じる。分流路を幅の 1/5 以下の格子で解像する。
  プルームの浮力・圧密は対象外。波浪・潮汐の加え方と、デルタの型ごとの選び方は例題 delta。

<a id="uc-meander"></a>**蛇行河道の発達(外岸の後退と内岸砂州の成長・陸地化・頸部短絡・氾濫原化)**
- f_fluvial = 1、fluv_slope = 1、f_secflow = 1(平衡二次流。急な湾曲では sec_sat = 1 で飽和を補正)、f_repose = 1
  (安息角崩落)、f_berode = 1(粘着性河岸)。出水・低水の繰り返しと f_fixation = 1 で内岸砂州が陸地化し、fluv_bcfeed = 1
  で給砂のない河床低下を消す。しくみは[入門](river_banks.md#meander)。
- 定着に容量給砂を重ねると、砂州が氾濫原の高さを超え、出水が氾濫原へあふれる。浮遊砂 f_suspend = 1 と平衡濃度の
  給砂(inflow_cs_eq。量は inflow_cs_fac)、f_bedfines = 1 も足すと、河道がさらに埋まる(浮遊砂も内側へ寄せるなら
  susp_secflow = 1)。給砂なしに浮遊砂だけを足すと、細粒分が岸に積もって河道が狭まる(計算の細部に敏感)。
- 河岸はベクトル線でなく、隣り合うセルの段差。定着時間と c_τ は文献に標準値がないので必ず与える。河道マスクのない掘り込み
  河道では、塞がれた開口の動的振り替え(f_opening_dynamic ≥ 2。既定 3)が河岸脚部の流れを担う。非平衡二次流と流路の
  避難(アバルジョン)の評価は計画中。

<a id="uc-badland"></a>**バッドランド・火砕丘の谷形成(表面流のない高透水斜面)**
- f_splash(乾式の斜面侵食)と浸透(Green-Ampt)。谷の間隔は spl_lc で選ぶ。丸い稜線は f_creep を重ねる。しくみは[入門](landscape.md#valley)。
- 雨がすべて浸透して地表流が生じない斜面でも、崖縁から谷が成長する。固結度(f_slide の併用)が谷ができるかを分ける。丸い
  稜線は、長さの尺度 L = D/(P kt S^(h−1)) より小さい丘から現れる。

<a id="uc-mesa"></a>**硬い帽岩の崖の平行後退(メサ → ビュート → 尖塔)**
- 乾式斜面侵食 f_splash に水平層理の侵食性の倍率 spl_strata(帽岩を小さく)、弱いクリープ f_creep、全量浸透(Green-Ampt)。
  崩落と崖錐は f_rockfall(限界高さ rf_hc・窓 rf_rc・崖錐の保護 rf_ftalus・支え方式 rf_fface・張り出し rf_uc)。しくみは[入門](landscape.md#cliff)。
- ラスタは張り出しを持てないので、崖の後退は縁のセルの急な勾配による侵食で表し、崩落は柱の高さの規則で近似する(「垂直な崖」
  と「崖錐律速の後退」を同時には満たさない)。層理は水平だけ。係数は校正値でなく、時間は相対比較に使う。

<a id="uc-lem"></a>**地形発達・侵食速度(実水理駆動 LEM)**
- 風化・隆起と、周期的な強制(雨)、morfac による加速。しくみは[入門](landscape.md)。

<a id="uc-bedrock"></a>**山地渓流の岩盤河道の下刻(道具と被覆、土石流による侵食)**
- 流水による岩盤下刻 f_rockinc = 1 と掃流砂 f_fluvial(剥離 rock_kp・rock_tauc、研磨 rock_beta、被覆の長さ rock_hstar。岩盤面は
  z − sd)。下刻の実験は隆起 f_uplift と、出口を削れなくする fn_rock を組み合わせる。土石流による侵食は f_debris の構成で
  rock_kdb。しくみは[入門](landscape.md#bedrock)。
- 剥離と研磨の係数は文献に標準値のない校正値。被覆(厚い可動層が岩盤を守る)と道具(運ばれる礫が削る)で、
  下刻の速さは流砂量に対して山形になる。サブグリッド河道幅・混合粒径・ネストとは併用できない。

<a id="uc-karst"></a>**カルスト地形(ドリーネ群・内陸排水)**
- 溶食 f_dissol(浸透量に比例)と、管路連続体層の吸込穴の流入項 dissol_sink・枡密度、周期的な強制と morfac。側方溶食
  dissol_lat = −1 と岩盤の崩落 f_rockfall を加えると、穴は浅く広くなる(Δx = 10 m では漏斗形までは届かない)。しくみは[入門](landscape.md#cliff)。
- 洞窟の幾何は対象外。morfac の上限は、豪雨の中の正帰還で決まる(例題の注意)。

<a id="uc-tower-karst"></a>**タワーカルスト(平野に残る塔)**
- 溶食 f_dissol(dissol_lat)と岩盤の崩落 f_rockfall、浸透能のマップ。裸岩の塔(浸透能が小さい)と土層のある平野(大きい)。
  吸込穴がないと取水が浸透能で頭打ちになり、morfac は 5e3(1e4 では裾の穴で流れが破綻する)。しくみは[入門](landscape.md#cliff)。
- 裾のノッチは側方溶食で、壁の崩落は限界高さ rf_hc で決まる。壁の後退には数万年の地形時間が要る。

<a id="uc-aeolian"></a>**風による地形(砂丘・飛砂・風食)**
- 予定なし。風による砂と土の輸送はない。
- 今できること: 砂丘の斜面の崩れ(安息角崩落 f_repose)と、波による浜の侵食・回復
  ([沿岸漂砂・浜の侵食と回復](#uc-coastal-sediment))。

<a id="uc-sea-cliff"></a>**波による海食崖の後退・海岸段丘**
- 予定なし。波が岩を削る作用はない。
- 今できること: 崖の崩落(f_rockfall)は、海のセルへ落ちた岩屑を系外へ出す(脚部を削る波の作用は表さない)。

<a id="uc-periglacial"></a>**周氷河地形(凍結融解による土の移動・ソリフラクション)**
- 予定なし。土の凍結と融解による移動は表さない(斜面の物質移動はクリープ f_creep と崩落・安息角崩落だけ)。

## 火山

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [溶岩流の到達範囲・溶岩原](#uc-lava) | [溶岩流](lavaflow.md) | [shield_volcano](../../examples/shield_volcano/README.md)<br>[stratovolcano](../../examples/stratovolcano/README.md)<br>[lava_lab](../../examples/lava_lab/README.md)<br>[test/lava](../../test/lava/README.md) |
| [楯状火山の成長・溶岩ドーム](#uc-shield) | [溶岩流](lavaflow.md) | [shield_volcano](../../examples/shield_volcano/README.md) |
| [成層火山の成長](#uc-strato) | [溶岩流](lavaflow.md)+[地下水](gwflow.md)+[土砂・地形変化](geomorph.md) | [stratovolcano](../../examples/stratovolcano/README.md) |
| [岩屑なだれ・火砕流の到達範囲](#uc-volcanic-flow) | [土砂・地形変化](geomorph_applications.md#3-火山流動岩屑なだれ火砕流火山泥流) | [test/volcano](../../test/volcano/README.md) |
| [火山泥流(ラハール)・降灰後の泥流](#uc-lahar) | [土砂・地形変化](geomorph_applications.md#4-ラハール火山泥流)+[降雨・気象](forcing.md) | [ashfall_lahar](../../examples/ashfall_lahar/README.md) |
| [噴煙柱と降灰の拡散](#uc-tephra) | 未対応 | — |
| [火砕サージ(希薄な流れ)](#uc-pyroclastic-surge) | 未対応 | — |
| [溶岩と水の相互作用(水蒸気爆発など)](#uc-lava-water) | 未対応 | — |
| [海底火山の新島の形成と波による海没](#uc-volcanic-island) | 未対応 | — |

**要点**

<a id="uc-lava"></a>**溶岩流の到達範囲・溶岩原の形成 → その後の降雨流出**
- 噴火口のセル群、噴出率の時系列、η・τ_y(固化は lv_wsol・lv_vsol)。既定は等温で、温度モード f_lvtemp = 1
  では深さ平均の温度を計算し、冷えて粘度と降伏応力が上がって止まり、固化温度で固まる。
- 固化した溶岩は地盤になり、同じ計算で降雨・洪水・土砂が新しい地形の上を流れる。溶岩と水の熱的な相互作用は対象外。
- 堤や壁の手前の盛り上がりは小さく、前縁の到達は遅く出る(室内実験の例題 lava_lab で、流れに直交する壁の手前の厚さが −22 %、
  前縁の速さが −9〜−16 %)。溶岩流をそらす堤の高さには余裕を足し、到達は計算より早いことがあると見込む。

<a id="uc-shield"></a>**楯状火山の成長・溶岩ドームの静止形**
- 噴火口を、時刻をずらして 1 回ずつ使う(lv_cell・lv_val。1 回の計算で 20 個まで、それ以上は再開でつなぐ)。τ_y・η と固化。
- 形を決めるのは降伏応力で、粘度は時間の尺度だけを決める。等温(既定)では冷えて止まる効果がないので、実在の勾配に合わせるには
  τ_y をその効果を含めた実効値として校正する(温度モード f_lvtemp = 1 は冷却を計算する)。溶岩ドームは静止形の概算まで。

<a id="uc-strato"></a>**成層火山の成長(溶岩流・降灰・侵食の繰り返し)**
- 段ごとに別の計算を回して、地盤高 Z と土層厚 Sd を次の段に渡す(溶岩流 → 降灰 → 豪雨の侵食)。降灰は前処理で z と sd に足す。
  溶岩の段でも fn_gwflow を有効にして、固化した溶岩の下の灰を埋める(sd = 0)。侵食は浸透と掃流砂を morfac で加速。
- 凹形は主に降灰の分布から来る。泥流 f_debris は morfac = 1 が必須なので、休止期の豪雨は掃流砂で代える。
  この例題は噴煙柱・火砕流・山体崩壊を計算しない(火砕流の到達範囲は[岩屑なだれ・火砕流](#uc-volcanic-flow))。

<a id="uc-volcanic-flow"></a>**岩屑なだれ・火砕流(高密度の部分)の到達範囲と堆積**
- 等価流体: f_dbed = 0(河床との交換なし)と f_dbres = 4(Voellmy)か 5(一定停止応力)。発生は瞬時流動化 fn_dbinit
  か濃度付きの区間流入(噴火の供給率)で与え、止まった分は f_dbstop = 1 で地形にする。走路の堆積物を取り込むなら f_dbed = 4
  と土層厚 sd。しくみは[入門](debris_flow.md#kin)。
- 堆積 → 天然ダム → 決壊洪水 → 降雨による二次泥流までを 1 つの計算でつなげる。希薄な流れ(火砕サージ・噴煙・降灰の大気輸送)
  は対象外で、温度は扱わない。

<a id="uc-tephra"></a>**噴煙柱と降灰の拡散**
- 方針の外(大気の中の輸送は計算しない)。
- 今できること: 降灰の厚さを前処理で地盤高と土層厚に足し、その後の雨と泥流を計算する([成層火山の成長](#uc-strato)、
  [火山泥流](#uc-lahar))。

<a id="uc-pyroclastic-surge"></a>**火砕サージ(希薄な流れ)**
- 方針の外: 希薄な乱流の重力流は、水深平均の等価流体の外(設計文書 debris_plan.md §5)。
- 今できること: 高密度の部分の到達範囲([岩屑なだれ・火砕流](#uc-volcanic-flow))。

<a id="uc-lava-water"></a>**溶岩と水の相互作用(水蒸気爆発など)**
- 予定なし。溶岩と水の熱のやりとりは解かない。
- 今できること: 固化した溶岩の上の雨・洪水は同じ計算で扱える([溶岩流](#uc-lava))。

<a id="uc-volcanic-island"></a>**海底火山の新島の形成と波による海没(軽石などの砕屑物の島)**
- 予定なし。噴火で砕屑物を積もらせる供給(海底噴火・降下・火砕流の海への流入)と、波が急な斜面や崖を削る作用がない
  (規定底面運動は z を動かすが、削れる土層厚 sd は変えない)。
- 今できること: 島の堆積を前処理で z と sd に足し(隆起は規定底面運動)、波浪場の漂砂 f_wfsed・遡上域の輸送 f_wfswash・
  崩落 f_rockfall・安息角崩落 f_repose で、浜として削られる過程を概算する([沿岸漂砂・浜の侵食と回復](#uc-coastal-sediment))。
- 限界: 波による輸送の式は勾配 1/30 より緩い砂浜の観測に基づき、急な火山島の斜面はその外。波と組める代表粒径は 1 つで、
  軽石の摩耗による細粒化・浮く軽石(軽石筏)・堆積物の固結は表さない。

## 雪氷

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [融雪出水・融雪と降雨](#uc-snowmelt) | [降雨・気象](forcing.md) | [snowmelt_frost](../../examples/snowmelt_frost/README.md)<br>[snowpack_snotel](../../examples/snowpack_snotel/README.md)<br>[test/meteo](../../test/meteo/README.md)<br>[test/petmelt](../../test/petmelt/README.md) |
| [凍土による浸透の抑制](#uc-frozen-soil) | [地下水](gwflow.md)+[降雨・気象](forcing.md) | [snowmelt_frost](../../examples/snowmelt_frost/README.md)<br>[test/frost](../../test/frost/README.md) |
| [氷河湖決壊洪水(GLOF)](#uc-glof) | [氷河](glacier.md)+[河道](channel.md) | — |
| [氷河の成長・後退と谷の侵食](#uc-glacier) | [氷河](glacier.md) | [glacier_valley](../../examples/glacier_valley/README.md)<br>[test/glacier](../../test/glacier/README.md) |
| [雪崩(流れ型)の到達範囲・堆積](#uc-avalanche) | [土砂・地形変化](geomorph_applications.md#5-雪崩流れ型) | [snow_avalanche](../../examples/snow_avalanche/README.md)<br>[test/avalanche](../../test/avalanche/README.md) |
| [煙型(粉雪)雪崩、積雪計算からの雪崩の自動連成](#uc-powder) | 未対応 | — |
| [吹雪・吹きだまり](#uc-blowing-snow) | 未対応 | — |
| [永久凍土の融解(サーモカルスト)](#uc-permafrost) | 未対応 | — |

**要点**

<a id="uc-snowmelt"></a>**融雪出水・融雪と降雨**
- 積雪・融雪 fn_snow と気温(減率)。度日法(エネルギー収支法は未実装)。
- 融雪水は地表の水に加わり、浸透と凍土([地下水](gwflow.md))で、すぐ出る分と土層を通って遅れて出る分に分かれる。積雪の中の
  水の保持・再凍結と、雨の熱による融雪は扱わない([snowmelt_frost](../../examples/snowmelt_frost/README.md))。
- 既定の係数では、冬に融かしすぎて積雪が少なく、早く消えることがある。近くの積雪の観測で、度日係数 snow_ddf・融雪の閾値
  snow_t_melt・雨と雪の境を確かめる([snowpack_snotel](../../examples/snowpack_snotel/README.md))。

<a id="uc-frozen-soil"></a>**凍土による浸透の抑制(凍った地面の上を流れる融雪水)**
- f_gwfrost = 1(fro_fifull は既定 20 °C·day。fro_swe0 で積雪の断熱、fro_fi0 で凍った状態から始める)と気温(と積雪)。
- 度日ベースの凍結指数で浸透能を下げる最簡のモデル(地温・凍結深は解かない)。fro_fifull が実質の校正点。
- 積雪の断熱 fro_swe0 は凍結も解凍も遅くする: 雪の前に凍った地面は春まで残り、寒くなる前に雪が積もれば凍りにくい。結果は
  fro_swe0・fro_fmin に強く依存し、凍る前の土の水分による違いは計算しない([snowmelt_frost](../../examples/snowmelt_frost/README.md))。

<a id="uc-glof"></a>**氷河湖決壊洪水(GLOF)**
- 氷河湖を湛水した地形で表し、決壊を破堤の時系列で与える。決壊のきっかけと拡大は入力で与える。

<a id="uc-glacier"></a>**氷河の成長・後退と谷の侵食(カール・トラフ谷の形成の初期)**
- 気温の減率・降水・積雪と氷河(f_glflow・f_glslide・f_glero)。gl_morfac で加速し、1 回の更新を地形時間 1 年以下にする。
  季節を入れて千年を超える実験は、代表年の反復 × morfac × 再開の連鎖。
- 既定の侵食係数では、6000 年の変化は数十 m(閉じた凹地・懸谷の段には数万年分の侵食が要る)。U 字の横断形(SIA の限界)・
  モレーン・カールの壁の後退は表せない。

<a id="uc-avalanche"></a>**雪崩(流れ型)のランアウト・堆積(走路の雪の連行込み)**
- 等価流体。f_dbed = 4(速度比例の連行)、f_dbres = 4(Voellmy)、fn_dbinit(発生区と破断深)、sd(走路の雪厚)、
  f_dbmom = 1(取り込んだ雪の運動量)。雪を広く置くなら db_hent か f_dbed = 5(Hungr の則)。流れの幅 8 セル以上で解像した
  V 字の沢なら f_opening_dynamic = 0。しくみは[入門](debris_flow.md#kin)。
- 発生はシナリオとして与える。煙型(粉雪)は対象外。設定の型と限界は[適用例の雪崩(流れ型)](geomorph_applications.md#5-雪崩流れ型)。

<a id="uc-powder"></a>**煙型(粉雪)雪崩、積雪計算からの雪崩の自動連成**
- 方針の外(煙型は希薄な流れ)。積雪から連行できる層への変換は検討中(今は前処理で与える)。
- 今できること: 流れ型の到達範囲と走路の連行([雪崩(流れ型)](#uc-avalanche))。

<a id="uc-blowing-snow"></a>**吹雪・吹きだまり**
- 予定なし。風による雪の輸送はない。

<a id="uc-permafrost"></a>**永久凍土の融解(サーモカルスト)**
- 予定なし。凍土は浸透能を下げるモデルだけで、地温・凍結深と、融解による沈下は解かない。
- 今できること: 季節の凍土による浸透の抑制([凍土による浸透の抑制](#uc-frozen-soil))。
