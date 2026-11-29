# 用途集(現象から引く)

[ユーザーガイド目次へ](../users_guide.md)

「計算したい現象」から、使う章の組み合わせと、出発点になる例題を引くための一覧です。

- 分野ごとの表で現象を探し、「使う章」と「例題・検証」から読み始めてください。
- 現象名のリンクの先に、その用途の設定の要点と注意を数行でまとめています。設定の詳しい手順は各章に、
  パラメータの正確な意味は[全パラメータ索引](params_index.md)にあります。
- 末尾に<strong>現時点では未対応(計画中)</strong>の現象も挙げています。

よく使う組み合わせだけを短くまとめた表は、ユーザーガイド第I部の[やりたいことから引く](../users_guide.md#やりたいことから引く)にあります。

[流出・地下水](#流出地下水) · [洪水・氾濫](#洪水氾濫) · [都市](#都市) · [水質](#水質) · [塩水](#塩水淡塩2層) ·
[土砂・斜面](#土砂斜面) · [流木・瓦礫](#流木瓦礫) · [津波・高潮・波](#津波高潮波) · [地形変化](#地形変化) ·
[火山](#火山) · [雪氷](#雪氷) · [計画中](#現時点では未対応計画中)

## 流出・地下水

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [降雨流出(洪水流出解析)](#uc-runoff) | [降雨・気象](forcing.md)+[地下水](gwflow.md) | [chichibu_flood](../../examples/chichibu_flood/README.md) |
| [流出寄与域(谷の飽和域)の発達と縮小](#uc-source-area) | [降雨・気象](forcing.md)+[地下水](gwflow.md)+[境界条件](boundary.md) | [source_area](../../examples/source_area/README.md) |
| [山地斜面の降雨流出(鉛直不飽和浸透)](#uc-vz) | [鉛直不飽和浸透(VZ)流出](vz.md)+[降雨・気象](forcing.md) | [source_area](../../examples/source_area/README.md) |
| [小流域の降雨流出(貯留関数法)](#uc-sfm) | [貯留関数法の区画流出](sfm.md)+[降雨・気象](forcing.md) | — |
| [田んぼダムの効果](#uc-paddy) | [田んぼダム](paddy.md)+[降雨・気象](forcing.md)(+[水質](wq.md)・[土砂・地形変化](geomorph.md)) | [paddy_dam](../../examples/paddy_dam/README.md)・[paddy_basin](../../examples/paddy_basin/README.md) |
| [基底流・低水の逓減](#uc-baseflow) | [地下水](gwflow.md)+[中断と再開](restart.md) | — |
| [流域水収支・地下水涵養量](#uc-water-balance) | [降雨・気象](forcing.md)+[地下水](gwflow.md) | — |
| [農地の暗渠排水](#uc-tile-drain) | [地下水](gwflow.md) | — |
| [井戸揚水・地下水位の低下](#uc-well) | [地下水](gwflow.md) | [qanat](../../examples/qanat/README.md) |

**要点**

<a id="uc-runoff"></a>**降雨流出(洪水流出解析)**
- 浸透は Green-Ampt、地下の側方流は f_gwlateral = 1。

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
- 格子の大きさで表し方を選ぶ。表現 A(20〜200 m)はセルの水田をサブグリッドのタンクにする(fn_pd_frac・pd_adopt・
  pd_dev_type。浸水や排水路の水も入れるなら f_pd_exchange = 1)。表現 B(5〜10 m)は区画を解像する(fn_pd_plot・
  fn_pd_outlet・fn_pd_class)。
- 取組率と装置だけを変えた計算を比べる。流域の出口のピーク、浸水が水田に入る流れ、湛水に溶けた物質や土砂の行き先も追える。
- A は区画の並びと格子より細い排水路を表さず、タンクの中は完全混合。B は畦畔高が全区画で同じで、蒸発散・地下水と併用
  できない。畦畔の決壊と調整板の詰まりは対象外([田んぼダム](paddy.md)の「精度の限界」)。

<a id="uc-baseflow"></a>**基底流・低水の逓減**
- 地下水の風化基岩層(f_gwlayer2 = 1)をスピンアップしてから、再開でつなぐ。
- イベントの計算では、初期飽和度 gw2_sat0 が実質的な校正点になる。

<a id="uc-water-balance"></a>**流域水収支・地下水涵養量**
- 蒸発散を含む長期の計算で、S_surf・S_grnd・S_total の列を追う。S の列は領域平均の貯留高(m)で、差分が正味の収支。

<a id="uc-tile-drain"></a>**農地の暗渠排水**
- 管路連続体層の暗渠のプリセット(gwc_leak_layer = 1。土層と水を交換する)。

<a id="uc-well"></a>**井戸揚水・地下水位の低下**
- 揚水シンク f_gwpump = 1 に、井戸のセルと流量(gwp_cell・gwp_q0・gwp_val)を与える。
- 取水はセルの貯留で頭打ちになる(涸れは、終了時に表示される需要と実取水の総括で確かめる)。井戸孔の水理(井戸径・
  スキン)は表さない。

## 洪水・氾濫

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [河川洪水の氾濫(外水)](#uc-river-flood) | [地理情報](geoinfo.md)+[境界条件](boundary.md)(+[河道](channel.md)・[構造物](structure.md)) | [chichibu_flood](../../examples/chichibu_flood/README.md) |
| [降雨をそのまま載せる氾濫(rain-on-grid)](#uc-rain-on-grid) | [降雨・気象](forcing.md)(+[地下水](gwflow.md)) | — |
| [合流点の背水による支川の氾濫](#uc-confluence) | [地理情報](geoinfo.md)+[境界条件](boundary.md)(+[河道](channel.md)・[構造物](structure.md)) | [confluence_backwater](../../examples/confluence_backwater/README.md) |
| [霞堤・越流堤・二線堤・輪中の治水効果](#uc-levee-system) | [河道](channel.md) | [levee_breach](../../examples/levee_breach/README.md) |
| [遊水地・調節池の効果](#uc-retention) | [地理情報](geoinfo.md)+[河道](channel.md)+[構造物](structure.md) | — |
| [ダムの洪水調節・過去の出水の再現](#uc-dam-control) | [構造物](structure.md) | — |
| [ダム・ため池の決壊氾濫](#uc-dam-break) | [河道](channel.md)(+[初期条件](initial.md)) | — |
| [河川堤防の破堤氾濫](#uc-levee-breach) | [河道](channel.md)、または[規定底面運動](bedmotion.md) | [levee_breach](../../examples/levee_breach/README.md) |
| [越波・越流による市街地の浸水](#uc-overtopping) | [境界条件](boundary.md) | — |
| [干拓地・低平地の機場排水](#uc-polder) | [河道](channel.md)+[構造物](structure.md)+[潮位・海面](tide.md) | [test/coastal_drain](../../test/coastal_drain/README.md) |
| [複合氾濫(高潮×河川洪水×豪雨)](#uc-compound) | [潮位・海面](tide.md)+[境界条件](boundary.md)+[降雨・気象](forcing.md) | [coastal_compound_flood](../../examples/coastal_compound_flood/README.md) |
| [堤防を越えない沿岸の内水氾濫](#uc-coastal-pluvial) | [潮位・海面](tide.md)+[地理情報](geoinfo.md)+[地下水](gwflow.md)+[構造物](structure.md) | [coastal_compound_flood](../../examples/coastal_compound_flood/README.md) |

**要点**

<a id="uc-river-flood"></a>**河川洪水の氾濫(外水)**
- 地形と、上流端の流入の時系列(bc_qin・inflow)を与える。
- 実地形は前処理で窪地を除く(utils/rmdepress_river)。平坦な河道区間の流量の振動の対策は
  [秩父のチュートリアル](../../tutorials/chichibu/README.md)にある。

<a id="uc-rain-on-grid"></a>**降雨をそのまま載せる氾濫(rain-on-grid)**
- fn_precip(一様・分布)を地形に直接載せる。
- 損失は流出係数でなく、浸透([地下水](gwflow.md)の Green-Ampt)で表すのが流儀。

<a id="uc-confluence"></a>**合流点の背水による支川の氾濫**
- 本川・支川の流入の時系列と、本川の下流端の水位を与える。支川の堤防は地盤高(解像)か、粗い格子ではサブグリッド河道
  fn_width と仮想壁面 fn_bank。合流点の水門はフラップゲートのカルバート(culv_flap)、排水機場はポンプ。
- 背水の水面形は 1 次元の漸変流の式と合う。合流の損失は 1 次元の運動量の理論より小さく出て、格子で変わる。
- 粗い格子では、河道マスクの作り方で合流点の水位と越水量が大きく変わる
  ([河道](channel.md#河道マスクと河道幅の作り方粗い格子))。

<a id="uc-levee-system"></a>**霞堤・越流堤・二線堤・輪中の治水効果**
- 堤防の仮想壁面(fn_bank・bank0)と開口(f_bank_opening)。越流幅・天端高・開口の位置はデータで与える。

<a id="uc-retention"></a>**遊水地・調節池の効果**
- 越流堤は堤防(bank)で、流入・排水のゲートはカルバート・ゲートで表す。

<a id="uc-dam-control"></a>**ダムの洪水調節・過去の出水の再現**
- 操作規則は f_dam_mode で選ぶ。1: 一定量放流(+制限水位 dam_hlim)、2: 一定率一定量放流のピークまで(+dam_qon・
  dam_qmax・dam_hlim)、3: 自然調節。記録の再生は、放流量(4)か貯水位(5)の時系列。
- 貯水池はバケツ(湛水面の流れは解かない)。ピーク後の一定量・放流の増加の制限・事前放流は表さない。記録の再生では、
  流入量と記録のずれが、モード 4 は貯水位に、モード 5 は放流量に出る。

<a id="uc-dam-break"></a>**ダム・ため池の決壊氾濫**
- 貯水域を河道セル(rw)、堤体を堤防(bank)で表し、決壊は破堤(&list_channel_breach)の天端の時系列で与える。
- 決壊口の拡大は入力で与える(侵食による拡大は予測しない)。

<a id="uc-levee-breach"></a>**河川堤防の破堤氾濫**
- 堤防が仮想壁面なら、&list_channel_breach の天端の時系列。DEM に堤防が標高として入っている(解像堤防)なら、破堤口の
  セルの地盤高を時刻歴で下げる(make_breach.py が表と窓付き変位ファイルを作る)。家屋の流失は家屋破壊 fn_bldgdebris を重ねる。
- 決壊口の幅・深さの進行は入力で与える。解像堤防の破堤は規定の形状変化で、土層厚は変えない。

<a id="uc-overtopping"></a>**越波・越流による市街地の浸水**
- 越波流量の時系列を、&list_bound_source で護岸の背後のセルに入れる。波浪と越波流量そのものは計算しない(外部の推算値)。

<a id="uc-polder"></a>**干拓地・低平地の機場排水**
- 堤防で囲み、ポンプで外水へ排水する。吐口は河道セルに置き、海へ出すときは吐口を省いた域外排水にする(海域マスクの
  セルには構造物を置けない)。

<a id="uc-compound"></a>**複合氾濫(高潮×河川洪水×豪雨)**
- 各機能を同時に有効にするだけ。プロセスの間の順序と結合は自動(1 つの時間発展)。

<a id="uc-coastal-pluvial"></a>**堤防を越えない沿岸の内水氾濫**
- 海岸堤防は seawall0、雨水の幹線は管路連続体層(海域吐口)。吐口は海に隣り合うセルに置き(フラップつき)、自由水面を
  もつ室(ポンプ井)にする。機場は f_pump_src = 1 で域外へ排水する。地下水位は初期の飽和度 gw_sat0 で与える。
- 吐口からの海水の逆流、地下水位が上がる過程、機場の停止・復旧の履歴は表せない。1 セル幅の線として置く幹線の通水能密度は
  C ÷ (0.414 Δx)([地下水モデルの解説](gwflow_models.md) §6)。

## 都市

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [建物を解像した市街地の洪水](#uc-urban) | [地理情報](geoinfo.md)+[境界条件](boundary.md) | [toce_urban](../../examples/toce_urban/README.md) |
| [下水道の排水・噴出を含む内水氾濫](#uc-sewer) | [地下水](gwflow.md) | [sewer_hybrid](../../examples/sewer_hybrid/README.md) |
| [地下調節池・雨水幹線の貯留効果](#uc-storage-tunnel) | [地下水](gwflow.md) | [sewer_hybrid](../../examples/sewer_hybrid/README.md) |
| [雨水貯留浸透施設・グリーンインフラ](#uc-green-infra) | [構造物](structure.md)+[地下水](gwflow.md) | — |
| [下水の噴出による氾濫水の衛生リスク](#uc-sewer-hygiene) | [地下水](gwflow.md)+[水質](wq.md) | — |

**要点**

<a id="uc-urban"></a>**建物を解像した市街地の洪水**
- 建物のセル(セル中心が建物の中のセル)を領域マスクの外にする。建物の壁は格子の階段になる。建物の 1 辺に 3 セル以上が目安。
- 市街地の水深は水理実験と RMSE 1 cm 前後(水深の 2 割)で合う。交差点や建物のすぐ脇の局所の水深は 1〜8 割ずれる(3 次元の流れ)。
- 建物を解像できない粗い格子では、家屋の空隙率と寸法(fn_gv・fn_bb)で表す。既定の抗力では市街地の水深が 3〜4 割低く
  出るので、抗力の係数の校正が要る。

<a id="uc-sewer"></a>**下水道の排水・噴出を含む内水氾濫(二重排水)**
- 管路連続体層 f_gwconduit = 1 に、容量・通水能・枡密度を与える。
- 面的な排水能力と噴出の分布を表す(どのマンホールが噴くかは特定しない)。ポンプ・CSO の運転が支配する管網と、幹線 1 本が
  支配する系は対象外。

<a id="uc-storage-tunnel"></a>**地下調節池・雨水幹線の貯留効果**
- 該当するセルの列に、大きな容量(cap)と通水能を与える(幹線は 1 セル幅の線として置ける)。セル寸法より大口径の管 1 本が
  支配する系は対象外(連続体近似の前提が崩れる。[地下水](gwflow.md)の「できること・できないこと」)。

<a id="uc-green-infra"></a>**雨水貯留浸透施設・グリーンインフラ・透水性舗装**
- 貯留は構造物・ため池(rscap)で、浸透は Green-Ampt のパラメータのマップ(fn_gw_ksv・fn_gw_psif)で表す。K_sv は
  0(完全舗装 = 不浸透)から大きい値(浸透施設)まで、土地利用ごとに与える。
- 施設の内部の構造は表さない(セル単位の浸透能と貯留)。

<a id="uc-sewer-hygiene"></a>**下水の噴出による氾濫水の衛生リスク(大腸菌など)**
- 管路連続体層と水質の連携。wq_gwc_conc(噴出・吐口の水の固定濃度)と一次減衰(T90 → wq_k20)。
- 管の中の菌の収支は解かない(供給側の固定濃度の近似)。単位の読み替え・代表値・出力の読み方は[水質](wq.md)の章の
  「下水噴出の衛生リスク評価」にある。

## 水質

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [汚濁負荷の流出・ファーストフラッシュ](#uc-first-flush) | [水質](wq.md) | — |
| [大腸菌・栄養塩・農薬などの流出](#uc-decay) | [水質](wq.md) | — |
| [重金属など吸着性物質の流域輸送](#uc-metals) | [水質](wq.md)+[土砂・地形変化](geomorph.md) | [catchment_metal](../../examples/catchment_metal/README.md) |
| [平常時(基底流出期)の河川水質](#uc-baseflow-quality) | [水質](wq.md)+[地下水](gwflow.md) | — |
| [貯水池・ため池群を経由する負荷](#uc-reservoir-quality) | [水質](wq.md)+[構造物](structure.md) | — |
| [出口のない湖の縮小と塩分の上昇](#uc-terminal-lake) | [水質](wq.md)+[降雨・気象](forcing.md) | [terminal_lake](../../examples/terminal_lake/README.md) |
| [灌漑農地の塩類集積と洗脱](#uc-irrigation-salt) | [水質](wq.md)+[降雨・気象](forcing.md)+[地下水](gwflow.md) | [irrigation_salt](../../examples/irrigation_salt/README.md) |
| [高潮・津波で浸かった土地の塩分](#uc-flood-salinity) | [水質](wq.md)+[潮位・海面](tide.md)(+[地下水](gwflow.md)) | — |

**要点**

<a id="uc-first-flush"></a>**汚濁負荷の流出・ファーストフラッシュ**
- 堆積・洗い流し(buildup-washoff)と移流。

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

## 塩水(淡塩2層)

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [帯水層への海水浸入・後退](#uc-intrusion) | [淡塩2層](salt.md)+[地下水](gwflow.md) | — |
| [揚水による海水浸入・井戸の塩水化](#uc-upconing) | [淡塩2層](salt.md)+[地下水](gwflow.md) | — |
| [淡水レンズ(島嶼・砂州)](#uc-freshwater-lens) | [淡塩2層](salt.md)+[降雨・気象](forcing.md)+[地下水](gwflow.md) | — |
| [河口の塩水くさび](#uc-salt-wedge) | [淡塩2層](salt.md)+[潮位・海面](tide.md) | — |
| [河口堰と周辺地盤の塩水化](#uc-barrage) | [淡塩2層](salt.md)+[地下水](gwflow.md)+[潮位・海面](tide.md) | [estuary_barrage](../../examples/estuary_barrage/README.md) |
| [沿岸帯水層の潮汐応答](#uc-tidal-aquifer) | [淡塩2層](salt.md)+[潮位・海面](tide.md) | — |
| [遡上した海水の行き先](#uc-saltwater-fate) | [淡塩2層](salt.md)+[潮位・海面](tide.md) | — |
| [浸水した低地の排水と帯水層の回復](#uc-salinity-recovery) | [淡塩2層](salt.md)+[地下水](gwflow.md)+[構造物](structure.md)+[潮位・海面](tide.md) | [coastal_salinity_recovery](../../examples/coastal_salinity_recovery/README.md) |

**要点**

<a id="uc-intrusion"></a>**帯水層への海水浸入・後退**
- fn_salt(f_salt_gw = 1)と f_gwlateral = 1、海域マスク。
- 鋭利界面近似で、汽水(混合)は作られない。平衡は Ghyben-Herzberg。

<a id="uc-upconing"></a>**揚水による海水浸入・井戸の塩水化**
- 上の行に揚水 f_gwpump = 1(沿岸の井戸)を加える。
- 揚水は淡水を先に汲む(浅井戸のスクリーンの近似)。淡水で足りない分が塩水の混入として現れ、くさびの誘引とアップ
  コーニングは側方流動と塩水層の力学が表す。

<a id="uc-freshwater-lens"></a>**淡水レンズ(島嶼・砂州)**
- 涵養(降雨と Green-Ampt)と海域マスク。レンズの厚さは涵養と K_sh の比で決まる(スピンアップを勧める)。

<a id="uc-salt-wedge"></a>**河口の塩水くさび**
- f_salt_surf = 1 に、河川の流入(淡水)と潮位(塩水)を与える。
- くさびの準定常の位置と応答が対象(内部波の慣性はない)。移流の分担率 salt_alpha が実質的な校正点。

<a id="uc-barrage"></a>**河口堰による塩水くさびの遡上の阻止と、周辺地盤の塩水化**
- f_salt_surf = 1・f_salt_gw = 1。堰は地形の段(天端を満潮位より高く = ゲートを閉じた平常時)。海は計算する海と沖の
  海域マスク、海底の下の帯水層は fn_salt_hgs0 で全層を塩水にし、陸の帯水層は前段の出水と降雨で淡水を満たす。
- 平面 2 次元(鉛直の流速分布・混合は解かない)。河床の直下の塩水化は即時入替で上限側、f_salt_exch = 2 が下限側の感度の
  ケース([淡塩2層](salt.md))。ゲート操作(出水時の開放)は未対応。

<a id="uc-tidal-aquifer"></a>**沿岸帯水層の潮汐応答**
- 潮位の時系列が、そのまま地下の海側の境界水頭になる。海と地下は、淡塩2層を経由してだけつながる。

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

## 土砂・斜面

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [降雨による斜面崩壊 → 土石流 → 氾濫](#uc-landslide-debris) | [土砂・地形変化](geomorph.md)+[地下水](gwflow.md) | — |
| [土石流の到達範囲・堆積(扇状地)](#uc-debris-fan) | [土砂・地形変化](geomorph.md) | [debris_fan](../../examples/debris_fan/README.md)・[debris_fan_flume](../../examples/debris_fan_flume/README.md) |
| [天然ダムの形成・越流・決壊洪水](#uc-landslide-dam) | [土砂・地形変化](geomorph_applications.md#7-天然ダムの形成と決壊) | [debris_dam](../../examples/debris_dam/README.md) |
| [砂防施設(遊砂地・砂防堰堤)の効果](#uc-sabo) | [土砂・地形変化](geomorph_applications.md#6-砂防施設遊砂地砂防堰堤)(+[構造物](structure.md)・[河道](channel.md)) | [ashfall_lahar](../../examples/ashfall_lahar/README.md) |
| [貯水池の堆砂・排砂](#uc-reservoir-sediment) | [土砂・地形変化](geomorph.md)+[構造物](structure.md) | — |
| [火山泥流(ラハール)・降灰後の泥流](#uc-lahar) | [土砂・地形変化](geomorph_applications.md#4-ラハール火山泥流)+[降雨・気象](forcing.md) | [ashfall_lahar](../../examples/ashfall_lahar/README.md) |

**要点**

<a id="uc-landslide-debris"></a>**降雨で誘発される斜面崩壊 → 土石流 → 氾濫**
- f_slide に、浸透(Green-Ampt)と側方流を組み合わせる。
- 崩壊の安定判定は地下水位(間隙水圧)に連動する。浸透を有効にしてこそ「降雨誘発」になる。

<a id="uc-debris-fan"></a>**斜面崩壊から谷を下る土石流の到達範囲・堆積(扇状地の住宅地)**
- 崩壊深の分布 fn_dbinit(土塊の含水は崩壊域の初期水深)と f_debris(石礫型は高橋・中川 f_dbed = 3・f_dbres = 3)、
  f_dbstop = 1。危険度は最大流動深 D9999・最大流体力 F9999(f_out_dmax・f_out_fmax)。
- 崩壊の位置・量・含水量は与える(崩壊を予測するなら上の行の f_slide)。流動深・流体力は、谷底を 3 セル以上で解像する
  格子で読む。4 近傍(p_diagratio = 0)は、粗い格子では斜めの谷を流れ下れない([8 近傍と 4 近傍](connectivity.md))。

<a id="uc-landslide-dam"></a>**山体崩壊・土石流 → 河道閉塞(天然ダム)→ 越流 → 決壊洪水**
- f_release・f_slide と土石流・堆積(走路の連行は f_dbed = 4)。越流による堤体の侵食は高橋・中川(f_dbed = 3・
  f_dbimm = 1)と掃流砂 f_fluvial。湛水域を含むので、安定判定は f_slide_seep = 1。
- 堆積した地形が流れを自動的に堰き止める。決壊の速さは、湛水量・堤体の法面の勾配・緩い区間の土砂を運ぶ式に敏感。

<a id="uc-sabo"></a>**砂防施設(遊砂地・砂防堰堤)の効果検討**
- 施設あり・なしの 2 ケースを比べる。遊砂地は地形の掘り込み、不透過の堰堤は不侵食の地形(z に足して sd = 0)、透過型は
  堤体とカルバート(水だけ通す = 捕捉の上限側の評価)。
- 単一粒径なので、粒径による捕捉の選択は表せない(流木の捕捉は[流木](driftwood.md)を併用)。結果はランク数によらずビット
  再現するので、2 ケースの差を施設の効果として数値誤差と切り分けられる。

<a id="uc-reservoir-sediment"></a>**貯水池の堆砂・排砂**
- 浮遊砂(f_suspend)とダムの操作。排砂ゲートの操作は時系列で与える。

<a id="uc-lahar"></a>**火山泥流(ラハール)・降灰後の降雨泥流・融雪型泥流**
- 濃度が変わる混合体(f_dbed = 1・2 と f_dbres = 4 か 1、f_dbwet = 1。浸透を計算するなら f_dbwet = 2)。発生は降灰層
  (sd)の侵食・濃度付きの区間流入・決壊の連鎖。降灰による浸透能の低下は Green-Ampt で直接与え、融雪水は流入で与える。
- 希薄な流れ(火砕サージ・降灰の輸送)と熱的な相互作用は対象外。

## 流木・瓦礫

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [流木を伴う洪水・土石流](#uc-driftwood) | [流木](driftwood.md)(+[土砂・地形変化](geomorph.md)) | — |
| [橋・堰堤の流木の詰まりと迂回氾濫](#uc-bridge-jam) | [流木](driftwood.md) | [bridge_wood_jam](../../examples/bridge_wood_jam/README.md) |
| [スリット堰堤・暗渠の流木による閉塞](#uc-culvert-jam) | [流木](driftwood.md)+[構造物](structure.md) | — |
| [高潮による貯木場からの材木の流入](#uc-timberyard) | [流木](driftwood.md)+[潮位・海面](tide.md) | [timberyard](../../examples/timberyard/README.md) |
| [津波・高潮による家屋の破壊と瓦礫](#uc-building-debris) | [家屋破壊・瓦礫](bldgdebris.md)(+[流木](driftwood.md)・[潮位・海面](tide.md)) | [tsunami_town](../../examples/tsunami_town/README.md) |

**要点**

<a id="uc-driftwood"></a>**流木を伴う洪水・氾濫、土石流と流木の混合流れ**
- 立木ストック(dw_stock0・fn_dwstock)、発生(水理的流失 dw_wrec・侵食連行 dw_droot)、停止(dw_wstop)。土石流との
  混合は、f_debris と同時に有効にするだけ。
- 流木量のラスタ場としての概算(Wd9999 = 期間最大の到達量が流木のハザードマップ)。個別の流木の追跡、丸太が掛かるかの
  幾何的な判定、衝突力は対象外。

<a id="uc-bridge-jam"></a>**橋・透過型堰堤に流木が詰まって起きる堰上げと迂回氾濫**
- 橋・堰堤の透過部のセルに捕捉率 fn_dwtrap(与件)。集積の抵抗 f_dwjam = 1(係数 dw_jamcd・dw_jamphi は校正値)。
  流木なし・f_dwjam = 0・1 の 3 ケースを比べる。
- 掛かるかどうかは判定しない。集積の形・崩壊と、桁による圧力流れは対象外。実測の堰上げとの照合はまだない。

<a id="uc-culvert-jam"></a>**スリット堰堤の抜き口・暗渠の呑口が流木で塞がって起きる通水量の低下**
- 開口をカルバートで表し、culv_jam = 1(流入口のセルの流木のうち、カルバートが引いた水の割合が集積し、その実材積から
  流量則に損失を足す)。f_dwjam = 0 と 1 を比べる。
- 損失は集積の実材積と開口の断面積だけの関数(独自の定式)。完全な閉塞にはならない。流木は水と同じ割合で流入口へ向かう
  とみなす。

<a id="uc-timberyard"></a>**高潮による貯木場からの材木の流入(伊勢湾台風型)**
- 貯木場・市街地は通常セルと初期水位(海域マスクは沖側だけ)。材木のストックを貯木場のセルに与え、水理的流失を「高潮に
  よる係留切れ」として使う(dw_hrec を平常の水深より高く)。
- 材木の到達・堆積のマップ(Wd9999)まで。個別の材木の衝突力は対象外(指針の衝撃力式への入力は出力から得られる)。

<a id="uc-building-debris"></a>**津波・高潮による木造家屋の破壊と瓦礫の流動・堆積**
- 家屋のストック fn_bdstock(木造率込み)と破壊可能な割合 fn_bdfrac。浸水深(被害関数)か荷重(流木・瓦礫込み)で破壊を
  判定し、空隙率への帰還 f_bdgv で破壊が流れへ返る。
- 破壊率(Bs)・瓦礫の到達と堆積(Bd9999)・荷重込みの流体力(Fd9999)まで。個別の家屋・瓦礫と衝突力は対象外(衝撃荷重は
  後処理)。

## 津波・高潮・波

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [高潮・津波の遡上](#uc-surge-runup) | [潮位・海面](tide.md) | — |
| [断層による津波と沿岸の隆起・沈降](#uc-fault-tsunami) | [規定底面運動](bedmotion.md)+[境界条件](boundary.md) | [tsunami_fault](../../examples/tsunami_fault/README.md)・[tsunami_coast](../../examples/tsunami_coast/README.md) |
| [河川津波(津波の河川遡上)](#uc-river-tsunami) | [潮位・海面](tide.md)+[河道](channel.md) | [tsunami_meander](../../examples/tsunami_meander/README.md) |
| [分散性のある津波・波(ソリトン分裂など)](#uc-dispersive) | [浅水流計算](swflow.md) | [tsunami_meander](../../examples/tsunami_meander/README.md)・[test/nhbore](../../test/nhbore/README.md) |
| [地すべり・海底地すべりによる津波](#uc-landslide-tsunami) | [土砂・地形変化](geomorph.md)+[境界条件](boundary.md) | [landslide_tsunami](../../examples/landslide_tsunami/README.md) |
| [津波堆積物(巻き上げと遡上域への堆積)](#uc-tsunami-deposit) | [土砂・地形変化](geomorph_applications.md#1-津波堆積物津波高潮による巻き上げと遡上域への堆積) | — |
| [海岸の波高・波向の分布](#uc-waves) | [沿岸の波浪場](wavefield.md) | [test/wfshoal](../../test/wfshoal/README.md)・[test/wfshadow](../../test/wfshadow/README.md) |
| [波によるセットアップ・沿岸流](#uc-setup) | [沿岸の波浪場](wavefield.md#流れへの作用wf_flow)+[境界条件](boundary.md) | [test/wfcurrent](../../test/wfcurrent/README.md) |
| [河口・潮流・離岸流の上の波](#uc-wave-current) | [沿岸の波浪場](wavefield.md#流れによる波の変化f_wf_current) | [test/wfdoppler](../../test/wfdoppler/README.md) |
| [沿岸漂砂・浜の侵食と回復](#uc-coastal-sediment) | [沿岸の波浪場](wavefield.md#土砂への作用f_wfsed)+[土砂・地形変化](geomorph.md) | [test/wfsed](../../test/wfsed/README.md)・[test/wfswash](../../test/wfswash/README.md) |
| [弧状デルタ・汀線の均し・砂嘴](#uc-arcuate-delta) | [土砂・地形変化](geomorph.md) | [delta](../../examples/delta/README.md) |

**要点**

<a id="uc-surge-runup"></a>**高潮・津波の遡上**
- 海域マスクと、潮位・水位の時系列。沖の発生と伝播は外部から水位で受ける(発生から計算するなら次の行)。

<a id="uc-fault-tsunami"></a>**地震(断層)による津波の発生〜伝播〜遡上と、沿岸の隆起・沈降**
- 断層のパラメータを utils/fault2disp で地盤変位の表に変換し、fn_bedmotion に与える。水域は初期水位 f_htype = 2 の
  「解く海」(海域マスクを使わない)で、辺は長波放射。経緯度・投影座標・地理参照つきの格子のどれでもよい。
- 陸と海が同じ変位で動くので、沈降した低地の浸水、隆起域から広がる波、湾の中の重なりまで同じ計算に入る。長波近似で
  十分なのは震源の幅 ≫ 水深のとき。狭い変位の近地は非静水圧の f_nh_bottom。

<a id="uc-river-tsunami"></a>**河川津波(津波の河川遡上)**
- 河口の海域セルに津波の波形を与える。
- 河道の中は 1 セル 1 水位(断面の中の水位差は表さない)。遡上中のソリトン分裂・波状段波を見るなら次の行。

<a id="uc-dispersive"></a>**分散性のある津波・波(河川遡上津波のソリトン分裂、波状段波、孤立波、短い震源・地すべりの近地)**
- 非静水圧補正 f_nonhydrostatic(研究オプション。既定は静水圧)に、底面勾配項 f_nh_slope・動く底面の加速度項 f_nh_bottom・
  砕波スイッチ f_nh_breaking を必要に応じて。格子は水深の 1/4〜1/8、クーラン数 ≲ 0.1 が目安。f_nh_adaptive = 1 で必要な所
  だけ解く。
- 分散関係は 1 層の理論(kH ≲ 2 で有効)。砕波する遡上は、砕波スイッチと渦粘性 nh_break_visc・摩擦で実験則の +8 %。段波の
  第 1 波の扱いには限界がある([tsunami_meander](../../examples/tsunami_meander/README.md))。計算時間は静水圧の 2〜10 倍。

<a id="uc-landslide-tsunami"></a>**地すべり・山体崩壊による津波(貯水池・天然ダム湖・湾の段波)、海底地すべり津波**
- 動く底層 f_bedslide。fn_bsinit で崩壊土塊(平面すべり面)を与え、陸上・水中の流下・造波・伝播・遡上は自動。水を多く
  含む土石流は fn_dbinit で流下させ、bs_hplunge で底層へ引き渡す。水域は「解く海」と辺の長波放射。
- 慣性がない(発火の直後から終端速度)ので、近地の波形・最大波高は概算(貯水池・狭い湾・浅い沿岸が適所)。分散性が要る
  規模は非静水圧補正で(例題の限界の節)。

<a id="uc-tsunami-deposit"></a>**津波による湾内の泥・砂の巻き上げと遡上域への堆積(津波堆積物)**
- 浮遊砂 f_suspend(砂は掃流砂 f_fluvial も)。湾は海域マスクでなく、通常セルと初期水位 f_htype = 2 で表し、津波は辺の
  長波放射で入れる。巻き上げられる層は土層厚 sd。
- 海域マスクのセルには地形変化が働かないので、水域の表し方が要点。砂は板倉・岸式(f_esform = 2)で校正が要らず、泥は
  susp_wf・susp_esa・susp_tausc を校正する。単一粒径なので、堆積の厚さと範囲まで(内陸への細粒化は表さない)。

<a id="uc-waves"></a>**海岸の波高・波向の分布(浅水変形・屈折・砕波・防波堤や島の陰)**
- 沖は「解く海」(通常セルと初期水位 f_htype = 2)。沖の辺を入射(wf_bc_side = 1)、海岸に交わる左右の辺を側方 Neumann
  (2)にする。沖の波は wf_hm0・wf_trep・wf_dir(・wf_spread)か時系列 wf_val。
- 位相平均・代表周期 1 個・方向ビン(XBeach の定常モード・SnapWave と同じ階層)。回折・反射・風による発達はない。

<a id="uc-setup"></a>**波によるセットアップ・沿岸流・戻り流れ**
- 上の行の構成に wf_flow = 2(外力、GLM の Stokes 輸送、波・流れの摩擦)。左右の辺は波・流れとも側方 Neumann(流れは
  f_bc_* = 3)。出力の流速は Lagrangian 平均(底面の流れは u − Wsx)。
- 波による水平の混合は既定でなし(wf_break_visc で加えられる)。方向分散 0 の波は砕波帯より沖に偽の外力が出る(方向分散を
  与える)。

<a id="uc-wave-current"></a>**河口・潮流・離岸流の上の波(遡上の阻止・急峻化・流れによる屈折)**
- f_wf_current = 1(流れと双方向にするなら wf_flow = 2 も)。阻止された作用量は台帳 wavefield.csv の blocked。
- 代表周期 1 個なので、阻止はすべてのエネルギーに同時に起こり、阻止の点での反射はない。波浪場のメモリは約 3.6 倍で、
  阻止の近くは準定常の反復の収束が遅い(wf_itmax を上げる)。

<a id="uc-coastal-sediment"></a>**沿岸漂砂・浜の侵食と回復(波浪場による漂砂)**
- wf_flow = 2 の構成に、掃流砂・浮遊砂と f_wfsed = 1。左右の辺は側方 Neumann(土砂も勾配 0)。沿岸漂砂量は Qby・Qsy の
  岸沖方向の積分(f_wf_outdiag = 1)。汀線より上への積み上げは遡上域の輸送 f_wfswash = 1(平衡勾配 wfswash_tanbe)。
- 攪拌は既定で軌道流速だけ(砕波の乱れは f_wfsed_turb)。侵食と回復の釣り合いは wfsed_facsk・wfsed_facas に敏感(校正の
  量)。fn_wave の沿岸漂砂とは排他。

<a id="uc-arcuate-delta"></a>**弧状・カスプ状デルタ、汀線の均し、砂嘴(波を解かない沿岸漂砂)**
- 沖波の有義波高・周期・向き(固定値か時系列)を fn_wave で与える。掃流砂 f_fluvial = 1 が必須。海は通常セルと初期水位。
- 沖波の CERC 式の沿岸漂砂を、砕波帯の掃流砂として適用する。回折はなく、岸沖の輸送・セットアップ・離岸流は対象外。
  砕波帯より深い水域はどこでも波の源になるので、対象外の水域は海域マスクにするか、波の向きで陰にする。

## 地形変化

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [河床変動・河口砂州のフラッシュ](#uc-river-bed) | [土砂・地形変化](geomorph.md)(+[潮位・海面](tide.md)) | [joganji_flume](../../examples/joganji_flume/README.md) |
| [河口デルタの形成](#uc-delta) | [土砂・地形変化](geomorph.md)+[境界条件](boundary.md) | [delta](../../examples/delta/README.md) |
| [蛇行河道の発達・頸部短絡](#uc-meander) | [土砂・地形変化](geomorph.md) | [meander](../../examples/meander/README.md)・[meander_cutoff](../../examples/meander_cutoff/README.md) |
| [バッドランド・火砕丘の谷形成](#uc-badland) | [土砂・地形変化](geomorph.md) | [badland](../../examples/badland/README.md)・[badland_round](../../examples/badland_round/README.md)・[badland_storm](../../examples/badland_storm/README.md) |
| [地形発達・侵食速度(実水理駆動 LEM)](#uc-lem) | [土砂・地形変化](geomorph.md) | [mountain_valley](../../examples/mountain_valley/README.md)・[bedrock_cover](../../examples/bedrock_cover/README.md)・[mesa](../../examples/mesa/README.md) |
| [カルスト地形(ドリーネ群・内陸排水)](#uc-karst) | [土砂・地形変化](geomorph.md)+[地下水](gwflow.md) | [karst](../../examples/karst/README.md) |
| [タワーカルスト](#uc-tower-karst) | [土砂・地形変化](geomorph.md)+[地下水](gwflow.md) | [tower_karst](../../examples/tower_karst/README.md)・[stone_forest](../../examples/stone_forest/README.md) |

**要点**

<a id="uc-river-bed"></a>**河床変動・河口砂州のフラッシュ**
- 掃流砂(f_fluvial)と浮遊砂(f_suspend)に出水のハイドログラフ。汀線の近くは通常セルと初期水位 f_htype = 2 で表し、
  砂州の量は土層厚 sd で与える([海域マスクと土砂の行き先](geomorph.md#浮遊砂f_suspend))。
- 越流 → 切り下げ → 流量集中の正のフィードバックは自動。天端が一様なら、切れ込む位置に低所を与える。側岸の崩落は
  f_repose・f_berode。急速なフラッシュでは fluv_dzmax がレートの制限になりうる。

<a id="uc-delta"></a>**河口デルタの形成(河口砂州 → 分岐 → ローブの成長 → 流路の乗り換え)**
- 組み方と手順は[適用例の河口デルタ](geomorph_applications.md#2-河口デルタ)。
  海は通常セルと初期水位 f_htype = 2、遠端は長波放射。砂は f_fluvial と容量給砂 fluv_bcfeed = 1、泥は f_suspend の流入
  濃度と f_bedfines。fluv_slope = 1 と f_repose = 1 は必須、morfac は 100〜200。
- 分流路の安定化は、出水・低水の繰り返しと定着 f_fixation = 1 で。形は分岐の不安定性で実現ごとに変わるので、複数の実現の
  統計で論じる。分流路を幅の 1/5 以下の格子で解像する。プルームの浮力・圧密は対象外。波浪・潮汐の加え方と、デルタの型ごとの
  選び方は例題 delta。

<a id="uc-meander"></a>**蛇行河道の発達(外岸の後退と内岸砂州の成長・陸地化・頸部短絡・氾濫原化)**
- f_fluvial = 1、fluv_slope = 1、f_secflow = 1(平衡二次流)、f_repose = 1(安息角崩落)、f_berode = 1(粘着性河岸)。
  出水・低水の繰り返しと f_fixation = 1 で内岸砂州が陸地化し、fluv_bcfeed = 1 で給砂のない河床低下を消す。
- 砂州を氾濫原の高さまで育てるには、浮遊砂 f_suspend = 1 と平衡濃度の給砂(inflow_cs_eq)、f_bedfines = 1。
- 河岸はベクトル線でなく、隣り合うセルの段差。定着時間と c_τ は文献に標準値がないので必ず与える。河道マスクのない掘り込み
  河道では、塞がれた開口の動的振り替え(f_opening_dynamic ≥ 2。既定 3)が河岸脚部の流れを担う。非平衡二次流と流路の
  避難(アバルジョン)の評価は計画中。

<a id="uc-badland"></a>**バッドランド・火砕丘の谷形成(表面流のない高透水斜面)**
- f_splash(乾式の斜面侵食)と浸透(Green-Ampt)。谷の間隔は spl_lc で選ぶ。丸い稜線は f_creep を重ねる。
- 雨がすべて浸透して地表流が生じない斜面でも、崖縁から谷が成長する。固結度(f_slide の併用)が谷ができるかを分ける。丸い
  稜線は、長さの尺度 L = D/(P kt S^(h−1)) より小さい丘から現れる。

<a id="uc-lem"></a>**地形発達・侵食速度(実水理駆動 LEM)**
- 風化・隆起と、周期的な強制(雨)、morfac による加速。

<a id="uc-karst"></a>**カルスト地形(ドリーネ群・内陸排水)**
- 溶食 f_dissol(浸透量に比例)と、管路連続体層の吸込穴の流入項 dissol_sink・枡密度、周期的な強制と morfac。側方溶食
  dissol_lat = −1 と岩盤の崩落 f_rockfall を加えると、穴は浅く広くなる(Δx = 10 m では漏斗形までは届かない)。
- 洞窟の幾何は対象外。morfac の上限は、豪雨の中の正帰還で決まる(例題の注意)。

<a id="uc-tower-karst"></a>**タワーカルスト(平野に残る塔)**
- 溶食 f_dissol(dissol_lat)と岩盤の崩落 f_rockfall、浸透能のマップ。裸岩の塔(浸透能が小さい)と土層のある平野(大きい)。
  吸込穴がないと取水が浸透能で頭打ちになり、morfac は 5e3(1e4 では裾の穴で流れが破綻する)。
- 裾のノッチは側方溶食で、壁の崩落は限界高さ rf_hc で決まる。壁の後退には数万年の地形時間が要る。

## 火山

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [溶岩流の到達範囲・溶岩原](#uc-lava) | [溶岩流](lavaflow.md) | — |
| [楯状火山の成長・溶岩ドーム](#uc-shield) | [溶岩流](lavaflow.md) | [shield_volcano](../../examples/shield_volcano/README.md) |
| [成層火山の成長](#uc-strato) | [溶岩流](lavaflow.md)+[地下水](gwflow.md)+[土砂・地形変化](geomorph.md) | [stratovolcano](../../examples/stratovolcano/README.md) |

**要点**

<a id="uc-lava"></a>**溶岩流の到達範囲・溶岩原の形成 → その後の降雨流出**
- 噴火口のセル群、噴出率の時系列、η・τ_y(固化は lv_wsol・lv_vsol)。
- 固化した溶岩は地盤になり、同じ計算で降雨・洪水・土砂が新しい地形の上を流れる。等温(冷却・温度に依存する粘度は将来の
  拡張)。溶岩と水の熱的な相互作用は対象外。

<a id="uc-shield"></a>**楯状火山の成長・溶岩ドームの静止形**
- 噴火口を、時刻をずらして 1 回ずつ使う(lv_cell・lv_val。1 回の計算で 20 個まで、それ以上は再開でつなぐ)。τ_y・η と固化。
- 形を決めるのは降伏応力で、粘度は時間の尺度だけを決める。冷却を計算しないので、実在の勾配に合わせるには τ_y を冷えて
  止まる効果を含めた実効値として校正する。溶岩ドームは静止形の概算まで。

<a id="uc-strato"></a>**成層火山の成長(溶岩流・降灰・侵食の繰り返し)**
- 段ごとに別の計算を回して、地盤高 Z と土層厚 Sd を次の段に渡す(溶岩流 → 降灰 → 豪雨の侵食)。降灰は前処理で z と sd に
  足す。溶岩の段でも fn_gwflow を有効にして、固化した溶岩の下の灰を埋める(sd = 0)。侵食は浸透と掃流砂を morfac で加速。
- 凹形は主に降灰の分布から来る。泥流 f_debris は morfac = 1 が必須なので、休止期の豪雨は掃流砂で代える。噴煙柱・火砕流・
  山体崩壊は対象外。

## 雪氷

| 現象 | 使う章 | 例題・検証 |
|---|---|---|
| [融雪出水・融雪と降雨](#uc-snowmelt) | [降雨・気象](forcing.md) | — |
| [凍土による浸透の抑制](#uc-frozen-soil) | [地下水](gwflow.md)+[降雨・気象](forcing.md) | — |
| [氷河湖決壊洪水(GLOF)](#uc-glof) | [氷河](glacier.md)+[河道](channel.md) | — |
| [氷河の成長・後退と谷の侵食](#uc-glacier) | [氷河](glacier.md) | [glacier_valley](../../examples/glacier_valley/README.md) |
| [雪崩(流れ型)の到達範囲・堆積](#uc-avalanche) | [土砂・地形変化](geomorph_applications.md#5-雪崩流れ型) | [snow_avalanche](../../examples/snow_avalanche/README.md)・[test/avalanche](../../test/avalanche/README.md) |

**要点**

<a id="uc-snowmelt"></a>**融雪出水・融雪と降雨**
- 積雪・融雪 fn_snow と気温(減率)。度日法(エネルギー収支法は未実装)。

<a id="uc-frozen-soil"></a>**凍土による浸透の抑制(凍った地面の上を流れる融雪水)**
- f_gwfrost = 1(fro_fifull は既定 20 °C·day。fro_swe0 で積雪の断熱、fro_fi0 で凍った状態から始める)と気温(と積雪)。
- 度日ベースの凍結指数で浸透能を下げる最簡のモデル(地温・凍結深は解かない)。fro_fifull が実質の校正点。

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
  V 字の沢なら f_opening_dynamic = 0。
- 発生はシナリオとして与える。煙型(粉雪)は対象外。設定の型と限界は[適用例の雪崩(流れ型)](geomorph_applications.md#5-雪崩流れ型)。

## 現時点では未対応(計画中)

利用者からの需要を認識していて、既存の枠組みに乗る拡張として計画しているものです(順序・時期は未定)。

| 現象 | 今できること | 予定 |
|---|---|---|
| 吹送流・風による水位のセットアップ | 風応力項はない | 運動方程式への風応力項と風速の入力 |
| 塩水の体積(淡塩2層)と塩分の濃度(水質)の連動 | 別々には表せる([塩水の行き先](#uc-saltwater-fate)・[浸かった土地の塩分](#uc-flood-salinity)) | 交換・揚水と濃度の整合(汽水の濃度を持つ帯水層) |
| 煙型(粉雪)雪崩、積雪計算からの雪崩の自動連成 | 流れ型の到達範囲と走路の連行([雪崩](#uc-avalanche)) | 煙型は対象外のまま。積雪から連行できる層への変換は検討中(今は前処理) |
