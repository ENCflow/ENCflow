# test/ — 検証ケースと回帰テスト

[English](README.en.md)

機能ごとの検証ケースです。回帰テストを兼ねていて、基準(reference)
との自動比較か、解析解・保存則の検定スクリプト(Check_*.py)のどちらか、
または両方を持ちます。使い方の教材は [tutorials/](../tutorials/)、
現象別の例題は [examples/](../examples/README.md) にあります。
何と比べて、どこまで合い、どこが合わないかを、例題も含めて分野ごとにまとめた表は
[検証の一覧](../docs/validation.md) にあります。

## 実行の型

```bash
cd test/<name>
make              # bin/ の実行ファイルへのリンク(必要なら入力の生成)
./Run.sh          # 逐次(OpenMP)。reference があれば自動で比較
./Run_MPI.sh 4    # MPI 4 ランク。結果は逐次と一致するのが規律
python3 Check_*.py   # 解析解・保存則の検定(用意されているケース)
```

`Run_MPI.sh` は、`OMP_NUM_THREADS` が設定されていなければ、コア数 ÷ ランク数(1 以上)にして回します。設定して
あればその値を使うので、ランク数 × `OMP_NUM_THREADS` を計算機のコア数以下にします(超えると計算が大きく遅れます)。
mpirun に渡すオプションは `MPIRUN_OPTS` に書きます。コアへの固定の指定がなければ `--bind-to none` が足されます
([テストの Run_MPI.sh](../docs/users_guide/parallel_run.md#テストの-run_mpish))。

ケースのディレクトリが手元に無いときは、リポジトリの一部だけを取り出した状態です。リポジトリの直下で
`./get.sh add test/<name>` を実行すると取り出せます
([部分取得(get.sh)](../docs/partial_checkout.md))。

Run.sh と Run_MPI.sh は共通エンジン [Scripts/Run_case.sh](Scripts/Run_case.sh)
を呼び、Log.txt と記録 CSV を reference と比較します(Compare_ref.sh)。
reference は既定のビルド(make.inc の `OPT = strict`)の逐次の結果で、比較は逐次も MPI も
完全一致です(印字の全桁・全列)。`OPT = fast`(-Ofast)でビルドしたときは、結果の最終桁が
ビルドごとに変わるので reference とは比較せず(SKIP と表示)、Check_*.py の検定だけが回ります。
各ケースの README が Run.sh の計算から引く数値は、既定のビルドの値です。`OPT = fast` では、
最終桁のほかに、しきい値をまたぐ量(供給量制限などの発動回数、反復の回数、Log.txt の Runge 列)、
0 に近い残差や 2 つの計算の差の大きさ、丸めに敏感な計算の結果(該当するケースの README の
「限界」)が変わります。
reference を持たない検定型のケースの多くは、`Run_MPI.sh` が、先に回した `Run.sh` の残す逐次の結果
(`*_serial/`)ともバイトで比べ、既定のビルドでは違えば不合格にします(逐次と MPI は同じ OPT で
ビルドします。developer.md §172.2)。
reference の更新(`-u`)は結果の妥当性を人間が確認してから行い、
不一致は原因を特定して報告します(CLAUDE.md の絶対規律)。

## ケース一覧

表の「検証」は、ref = reference との自動比較、解析 = Check_*.py に
よる解析解・保存則の検定。「内容」は何を確かめるかの要約です。構成・数値・判定の細部は
各ケースの README にあります。

| ディレクトリ | 内容 | 主な機能 | 検証 |
|---|---|---|---|
| **浅水流・河道** | | | |
| [wave/](wave/) | 静水に立てた水の山が広がる最小例。チュートリアル 1 の題材 | 浅水流 | ref |
| [chichibu/](chichibu/) | 秩父の実地形流域に降る雨。チュートリアル 2 の題材。解像度・スキーム・堤防の多数の派生ケース | 浅水流・河道・降雨・計測 | ref |
| [chichibu_cond/](chichibu_cond/) | 秩父の回帰ケースの、標準の入力版(河床を整えた標高・河道の粗度 0.04)。chichibu の回帰ケースと、入力のこの 2 点だけが違う | 浅水流・河道・降雨・計測 | ref |
| [chichibu_icmap/](chichibu_icmap/) | 秩父に固定遮断率の勾配マップ。領域マスクの窓が原点から始まらないケースで分布ファイルの帯配布がずれないことを、reference と水収支で確かめる(§82) | 浅水流・降雨・遮断 | ref・解析 |
| [dambreak/](dambreak/) | 湿潤床のダム破壊。Stoker 解析解による移流スキームの検証 | 浅水流 | ref・解析 |
| [rectcell/](rectcell/) | 正方形でないセルの、ダム破壊・川底が傾く川・斜めの一様な流れ・1 セル幅の曲がった水路の誤差が、正方形のセルと同じ程度に収まること(§246・§257) | 移流項 f_advection_scheme・f_advection_donor・f_advection_bend、側方 Neumann | 解析 |
| [obliquebore/](obliquebore/) | 格子の軸に 0〜45° の向きで進む段波と、斜めに横切る跳水の速さ・水深・流速が、どの向きでも解に合うこと(§252) | 移流項 f_advection_diagonal | 解析 |
| [dryfront/](dryfront/) | 乾いた水平な床のダム崩壊の前縁と水深が、格子の軸・45° の水路で Ritter の解に合い、円形の広がりで前縁が向きによらないこと(§194) | 浅水流・前縁の流速 f_front_velocity | 解析 |
| [timecenter/](timecenter/) | 時間中心を有効にした乾湿のあるダム破壊を reference と比べ、一様流の上の山の高さが時間刻みによらず、クーラン数 0.5 超で警告が出ること(§166) | 浅水流・時間中心 f_time_center・再開・計測 | ref・解析 |
| [borefront/](borefront/) | 段波の先頭だけに働く粘性で、流れに乗った段波の尖りが段差の 1〜2 割以下に下がって速さが解に合い、定常の流れを変えず、再開・並列が一致すること(§283) | 浅水流・段波の先頭の粘性 f_bore_visc・再開・計測 | ref・解析 |
| [fricstep/](fricstep/) | 斜面の一様な流れが、静止・上り・速すぎる流れのどこから始めても厳密解に沿い、長い時間刻みでも行き過ぎたり止まったりせず、急な斜面の雨の流出が合うこと(§283) | 浅水流・摩擦の式 f_adaptive_runge・時間刻み | 解析 |
| [hillslope/](hillslope/) | 滑らかな斜面・階段斜面・V 字集水域で、移流スキームの違いによる斜面流の差を、運動学的波の解析解と格子収束で切り分けること | 浅水流 f_advection_scheme・f_govequation・降雨 | 解析(スクリプト) |
| [vshaped/](vshaped/) | V 字流域の降雨流出を、格子に対して 0° と 45° に置いた 20 m 格子で、運動学的波の理論解と比べること | 浅水流・降雨・計測、8 近傍の向きの非依存 | 解析 |
| [vchannel/](vchannel/) | 一様な勾配の V 字水路の流れの横断分布と流量を、流れの向き 0°・22.5°・45° で厳密解と比べること | 浅水流・土砂流動、8 近傍の向きの非依存、塞がれた開口の動的振り替え | 解析 |
| [bendloss/](bendloss/) | 1 セル幅の水路で、横流入を受ける水深を空間変化流の理論と比べ、90° 屈曲の人工的な損失を直線の水路と比べて切り分けること | 河道・移流スキーム | 解析 |
| [bankcap/](bankcap/) | 薄く濡れた河岸より水位の低い河道の水が、エッジ水深の頭打ちで河岸へ登らないことと、水位が河岸の高さを横切るときに流量が行き来しないこと(§108・§110.24・§113・§114) | 浅水流 f_dry_head_cap | 解析 |
| [bankhalo/](bankhalo/) | 堤防付きの河道の閉じた箱で、深く潜った堤防を越えて両岸の水位がそろい、帯の境が河道を横切っても N ランクと 1 ランクの結果がバイト一致すること(§128) | 河道・堤防・並列 | 解析 |
| [bankspill/](bankspill/) | 河道の水位がゆっくり上がって河岸のくぼみへあふれ始める水位が、時間刻みによらず、上流のエネルギー水頭を超えないこと(§110.22〜§110.24・§114) | 浅水流 f_dry_head_cap | 解析 |
| [chutepool/](chutepool/) | 急な河道の落差を落ちた射流が深い池へ落ち込む所で、池の中の流量が与えた流量に合い、揺れないこと(§110.26・§110.30・§114) | 浅水流 f_dry_head_cap | 解析 |
| [cascade/](cascade/) | 落差の続く急な河道に流量をゆっくり与え、終わりの流量が与えた流量に合い、流れの水頭が流量を与えるセルの水位を超える量が 10 m 未満に収まること(§110.29・§110.30) | 浅水流 f_dry_head_cap・移流スキーム f_advection_lateral | 解析 |
| [brink/](brink/) | 池の出口の段落ちで、水面形と跳水の位置が 1 次元の理論から許容の幅に収まり、屈曲直後の棚の水頭が池を 0.2 m より上回らず、合流部の池が定常になること(§110・§113・§114) | 浅水流 f_advection_bend | 解析 |
| [overfall/](overfall/) | 地形で表した堰・崖の越流量が、1 セルと 3 セルの天端、段の高さ、潜り、斜めの堰で限界流の理論に合い、急斜面・急な谷の流れを変えないこと(§201) | 浅水流 f_overfall・f_gravity_correction | 解析 |
| [wetbank/](wetbank/) | 雨で濡れた河岸が、格子に斜めの 1 セル幅のラスタ河道の水深を、雨の流入の分を超えて 5 % 以上変えないこと | 河道・移流スキーム f_advection_donor・f_advection_lateral | 解析 |
| [wallpond/](wallpond/) | 河道の堤防・海岸堤防の仮想壁面の向こうに静かな池があっても、壁の手前の水位が、壁の向こうが乾いた計算や解像した堤防の計算と 1 mm 以内で一致すること(§134・§134.9・§134.10・§186.1) | 河道・堤防 fn_bank・海岸堤防 seawall0・移流スキーム・非静水圧 f_nonhydrostatic | 解析 |
| [wallflow/](wallflow/) | 仮想壁面(堤防・海岸堤防・畦畔)の越流量・壁際の流速・破堤口の流量が、壁の長さあたりの越流の式に合い、川の角や側方境界の辺で水が漏れず、破堤の再開が一致すること(§203) | 河道・堤防 bank0・破堤・海岸堤防 seawall0・水田 fn_pd_plot・浅水流 f_wall_length・側方境界 f_bc_* = 3・再開 | 解析 |
| [gateflow/](gateflow/) | 壁の口(門・破堤口・建物の間)を通る定常流の流量係数が、口の幅・壁の厚さ・流れの向きを変えても細かい格子の解に合うこと(§232) | 浅水流 f_opening_dynamic | 解析 |
| [breachflow/](breachflow/) | 全壊した破堤口の流れが自由越流の式と段のエネルギーの式に合い、土砂が堤防のない水路と同じに通り、川沿いの破堤が地形の堤防の計算に近いこと(§226) | 河道・破堤 f_br_flow・掃流砂・規定底面運動 | 解析・自己検証 |
| [sliver/](sliver/) | 幅が 0 に近いサブグリッド河道のセル(占有率の細片)を添えても、河道の水位の変化が許容(2 mm・等流水深の 1 %)に収まること(§137) | 河道(サブグリッド河道幅)・塞がれた開口の動的振り替え | 解析 |
| [tjunction/](tjunction/) | 1 セル幅の T 字の合流の直上流の本川の水深を 1 次元の運動量の理論と比べ、堰上げが岸の濡れによらず、格子を反転しても同じになること(§110.19・§110.22・§110.25・§113) | 河道・移流スキーム f_advection_lateral・f_advection_donor・f_advection_bend | 解析 |
| [stairbank/](stairbank/) | 格子に斜めの 1 セル幅の河道と脇の高いセルで、流量を上げ下げしても同じ水深になり、最大流速が壁だけの河道を超えず、壁のセルに水が登らないこと(§112・§113) | 河道・移流スキーム f_advection_donor・f_advection_bend・f_advection_lateral・f_dry_head_cap | 解析 |
| [stageside/](stageside/) | 側方 Neumann の辺に接する水位規定セル・湧き出し・海のセルの水と潮の浜が岸沿いに一様で、辺を横切る流れが解析解に合い、水の山の崩れが向きによらないこと(§113.9・§238〜§240) | 浅水流・水位規定セル・湧き出し・海のセル・側方 Neumann・移流スキーム f_advection_bend・f_advection_lateral | 自己検証 |
| [openside/](openside/) | 有効なセルが届いていない辺を開いても水が動かず、池の口から出る量が口の向きによらず、海のある岸と 1 行だけの格子への流入が答えに合うこと(§257) | 辺境界 f_bc_w ほか・区間流入・海のセル fn_sw・初めの流速 u0 | 解析 |
| [periodic/](periodic/) | 北と南の辺をつなぐ周期境界で、流れと長波が理論に合い、格子の行を回しても結果がビット単位で変わらず、水と土砂の量が保たれること(§272) | 辺境界 f_bc_n = f_bc_s = 4・波の辺 wf_bc_side = 4・非静水圧・土砂・再開 | 解析・自己検証 |
| [slopefric/](slopefric/) | 急斜面の薄層流の等流と流砂のせん断を、斜面に沿う式・水平投影の式と、斜面の向きや近傍の数を変えて比べること(§91・§93) | 浅水流 f_gravity_correction・掃流砂 f_fluvial | 解析 |
| [steepwave/](steepwave/) | 水面の勾配の項の可変の重力 g′ で、急な湖岸の湖が静止を保ち、長波の到達時刻と斜面の上の波の速さが理論に合うこと(§100) | 浅水流 f_gravity_correction | 解析 |
| [dbslope/](dbslope/) | 30° の斜面の混合体流動の等流の深さが、5 つの抵抗則のどれでも、斜面に沿う評価と水平の評価の式に合うこと(§28.18・§101) | 土石流 f_debris・浅水流 f_gravity_correction | 解析 |
| [diffusion/](diffusion/) | 運動方程式の拡散項によるガウス形ジェットの広がりが解析解に合い、仮想壁面の向こうへは拡散が伝わらないこと(§20・§224) | 浅水流 f_diffusion_term・仮想壁面 | 解析 |
| [sublattice/](sublattice/) | 無摩擦の閉じた水槽に逆回転する斜め循環を置き、運動量保存形移流の斜め副格子(市松)モードの減衰を各スキームで測ること(§68.36) | 浅水流・移流スキーム | 自己検証 |
| [stg/](stg/) | 旧互換の STG 格子で、閉じた斜面の雨の水量が保存され、ENC 格子だけの機能(領域マスク・河道・淡塩2層など)や 2 ランク以上の MPI で止まること | 浅水流(STG) f_gridsystem | 解析 |
| [inflowadv/](inflowadv/) | 区間流入の外縁セルに接するエッジの規則で、流入行の振動、流入区間の端と直下のエネルギーの増加、射流の流入の絞り込みが許容内に収まること | 浅水流・区間流入 f_inflow_edge・移流スキーム | 解析 |
| [inflowdist/](inflowdist/) | 深い所ほど多く配る区間流入が、流入口の水面の横揺れを育てず、高い水たまりや低い土地に入りすぎず、割合が重みの式に合うこと(§283) | 浅水流・区間流入 inflow_dist | 解析 |
| [filldep/](filldep/) | 窪地充填の水深を越流点の水位を別の方法で解いた値と比べ、格子の端・計算の外・海が排水口になり、排水口に届かない河道で止まること(§199) | 初期条件 f_fill_depres・領域マスク・河道マスク | 解析 |
| **非静水圧補正** | | | |
| [nhwave/](nhwave/) | 閉じた正方水槽の定在波で、静水圧の ENC 格子の数値分散を計測すること | 浅水流 | ref |
| [nhwave_nh/](nhwave_nh/) | nhwave と同じ水槽に 1 層の非静水圧補正を掛け、定在波の周期が補正の分散関係の理論値に合うこと | 非静水圧 f_nonhydrostatic | ref |
| [nhsolitary/](nhsolitary/) | 平坦な水路で孤立波を伝播させ、1 層の非静水圧補正で速さが理論に合い、波形の変化が小さいこと | 非静水圧 f_nonhydrostatic | ref |
| [nhcurrent/](nhcurrent/) | 一様流の上を進む微小振幅の波の波数が、1 層の非静水圧補正のスキームの分散関係に合うこと | 非静水圧 f_nonhydrostatic・f_nh_advection・時間中心 f_time_center・水位規定セル | ref |
| [nhshelf/](nhshelf/) | 斜面から浅い棚へ乗り上げる孤立波のソリトン分裂の計算(底面勾配項あり)を reference と比べること | 非静水圧 f_nh_slope | ref |
| [nhbore/](nhbore/) | 長波の段差の前面が波列に分裂する undular bore の計算を reference と比べること | 非静水圧 f_nonhydrostatic | ref |
| [nhbreak/](nhbreak/) | Synolakis (1987) の構成で砕波性の孤立波が浜へ遡上する計算(砕波スイッチあり)を reference と比べること | 非静水圧 f_nh_breaking | ref |
| [nhbottom/](nhbottom/) | 規定隆起の先頭波を reference と(手で回す確認では線形理論とも)比べ、再開の一致と、2 つの解きかたの一致も見る(動く底面の加速度項) | 非静水圧 f_nh_bottom、fn_bedmotion、再開 | ref・解析 |
| **沿岸・潮位** | | | |
| [tide/](tide/) | 潮位を上げて陸の排水から浸水へ移る計算が reference と一致し、既定値・時間間隔・分布の与え方で結果が変わらないこと | 潮位 fn_tide、分布 1 枚 × 倍率 titype = 3・分布のリスト titype = 4 | ref |
| [coastal_drain/](coastal_drain/) | 潮位より低いポルダーに海が満ちる間の負の管底の管路・吐口・機場の計算が reference に一致し、管路が解析の平衡にそろうこと | 管路連続体層 f_gwconduit・潮位 | ref・解析 |
| [culvert/](culvert/) | 槽の排水でカルバートの流量則の 3 つの領域を通る計算が reference と一致し、流量が流量則に合って単調に減ること | 構造物 | ref・解析 |
| [floors/](floors/) | 地上と地下の階を 1 枚の格子に並べて階段の堰でつなぎ、階ごとの水量を堰の排水の解析解・常微分方程式と比べること | 構造物(カルバート culv_cw・開度ルールの基準セル culv_gate_cell・流量の台帳)、領域マスク | ref・解析 |
| [crossing/](crossing/) | 川の立体交差をカルバートでつなぎ、交差点を占める川の水深が変わらず、流量が流量則に合い、水量が保存されること | 構造物(カルバート)、河道の堤防 bank0・fn_rw | 解析 |
| [damops/](damops/) | ダムの運転則の各方式と追加の放流工の放流が、記録の行ごとに式・時系列と一致し、体積の保存とリスタートの継続が成り立つこと | 構造物(ダム) f_dam_mode dam_gw | ref・解析 |
| [lake/](lake/) | 地下水でつないだ湖の浸出量と水位を Dupuit の定常解と、閉じた系の水量とそろう水位を保存則と比べ、湖面の与え方と再開で結果が変わらないこと(§22.1) | 構造物(ダム・湖沼) fn_dam_map・dam_hmin・dam_gw、地下水 f_gwlateral、再開 | 解析 |
| [salt/](salt/) | 淡塩 2 層の模式実験で、地表と地下の塩水の受け渡しの淡塩配分と、壁で止まる重力流の終状態を解析値と比べること | 淡塩 2 層 fn_salt・f_salt_surf・f_salt_exch | ref・解析 |
| [saltledger/](saltledger/) | 淡塩 2 層の塩水の台帳が 13 の構成で閉じ、蒸発・ポンプ・域内の転送・浸透の配分の値が解析値に合うこと(§146) | 淡塩 2 層 fn_salt の salt.csv・f_salt_struct、構造物、井戸揚水、fn_gv(浸透の配分・重力流)、fn_width(重力流) | 解析 |
| [saltwedge/](saltwedge/) | 川の流れと釣り合って止まる塩水くさびの厚さ・長さ・形と、止水中を進む塩水の速さを、2 層の流れの理論と比べること(§266) | 淡塩 2 層 fn_salt の地表の底層重力流 f_salt_current・salt_ni、潮位 fn_tide・hsea0、再開 | 解析 |
| [freshlens/](freshlens/) | 円・楕円の島の定常の淡水レンズを Dupuit–Ghyben–Herzberg の厳密解と比べ、Strack のポテンシャルの傾きと一次の収束を確かめること(§149) | 淡塩 2 層 fn_salt・f_salt_gw(海側境界)、地下水 f_gwlateral、再開(salt_hgs0) | 解析 |
| [gwtide/](gwtide/) | 沿岸帯水層の潮汐応答の振幅の減衰と位相の遅れ・端と止水壁での反射・平均水位の上昇が解析解に合うこと(§155) | 淡塩 2 層 fn_salt・f_salt_gw(海側境界)、潮位 fn_tide、地下水 f_gwlateral、止水壁(土層厚 fn_sd) | 解析 |
| [gwsill/](gwsill/) | 止水壁の天端より下の塩水が壁を越えず、残った塩水が静止すること(既定の 0 との違いも。§154) | 淡塩 2 層 f_salt_sill、止水壁(土層厚 fn_sd)、地下水 f_gwlateral | 解析・自己検証 |
| [gwwall/](gwwall/) | 漏れのある薄い止水壁を挟む潮汐応答・定常の流れ・越流・塩水くさびの抑止を、周期解と厳密解・水の収支と比べること(§235) | 薄い止水壁 f_gwwall、地下水 f_gwlateral、淡塩 2 層 f_salt_gw、河床交換能 f_gwbed、再開 | 解析 |
| [wfshoal/](wfshoal/) | 沿岸の波浪場の海浜断面で、浅水変形・砕波・屈折・不規則波の砕波が理論や独立の離散解に合い、台帳が閉じること | 沿岸の波浪場 fn_wavefield | ref・解析 |
| [wfshadow/](wfshadow/) | 沿岸の波浪場の 2 次元。防波堤の陰と斜めの壁の囲い。独立に実装した掃引解との一致、斜めの壁の遮断、格子方向に揃った波の陰が厳密に鋭い | 沿岸の波浪場 fn_wavefield | ref・解析 |
| [wfreflect/](wfreflect/) | 沿岸の波浪場の反射の辺で、掃引解・直立壁の解析解と一致して反射でエネルギーが失われず、対称な地形の半分の領域が全体の北半分と一致すること | 沿岸の波浪場 fn_wavefield の wf_bc_side = 3(反射の辺) | ref・解析 |
| [wfcurrent/](wfcurrent/) | 波浪場の流れへの作用で、セットアップ・沿岸流・ローラーが理論の釣り合いに合い、境界・岸の表し方・格子の向き・再開で結果が変わらないこと | 沿岸の波浪場 fn_wavefield の wf_flow・境界 f_bc = 3・f_opening_dynamic | ref・解析 |
| [wfdoppler/](wfdoppler/) | 流れによる波浪場の変化で、逆流・順流の上の作用量の流束がドップラーの分散関係に合い、逆流による阻止の位置と台帳が正しいこと | 沿岸の波浪場 fn_wavefield の f_wf_current | ref・解析 |
| [wfsed/](wfsed/) | 波浪場による土砂の攪拌と輸送で、平衡濃度と流砂量が独立の式に合い、漂砂の向きと分布、侵食・回復の向き、土砂の保存、出る砂の上限が成り立つこと | fn_geomorph の f_wfsed・wfsed_facsk・wfsed_facas、側方 Neumann の辺の土砂 | ref・解析 |
| [wfswash/](wfswash/) | 遡上域の輸送で、1 回の更新の量が Larson ら (2004) の式と一致し、前浜が平衡勾配へ向かって越えず、閉じた海盆で土砂が保存されること | fn_geomorph の f_wfswash・wfswash_tanbe | 解析・自己検証 |
| **地下水・都市排水** | | | |
| [gwdefault/](gwdefault/) | 地下水の 4 つの構成で、既定値を省いた最小入力と既定値をすべて書いた入力の結果がバイト一致し、既定値の表示が期待どおりであること | 地下水 &list_gwflow の既定値 | 一致・画面出力 |
| [pump/](pump/) | 井戸揚水で、需要と実取水が一致し、地下の貯留が解析値どおり直線的に減ること | 地下水 f_gwpump | ref・解析 |
| [frost/](frost/) | 凍結指数で浸透能を下げる凍土のモデルで、一定の気温のときの地下貯留の変化が解析解と全桁で一致すること | 地下水 f_gwfrost・Green-Ampt f_gwvertical = 2 | ref・解析 |
| [conduit/](conduit/) | 管路連続体層の 3 つの模式実験で、一様な場が解析平衡に表示の全桁で一致し、局所流入の分布が点対称・転置対称になること(後者は手で回す) | 管路連続体層 f_gwconduit | ref・解析 |
| [sewer_wq/](sewer_wq/) | 豪雨で下水道からあふれた下水の大腸菌が地表で広がって死滅する過程を水質と管路層の結合で追い、水と台帳の保存を見る回帰 | 管路連続体層 f_gwconduit・水質 fn_wq | ref・解析 |
| [gwbed/](gwbed/) | 河床交換能の上限形と漏水係数形で、河道セルの鉛直の浸透と、河道・非河道間の側方の流量が解析値に一致すること(5 構成。§16.5・§157) | 地下水 f_gwbed(上限形・漏水係数形) | ref・解析 |
| [gwbank/](gwbank/) | 洪水で河道の水位を上げ下げしたときの河岸貯留と地下水位を、Cooper & Rorabaugh と Hall & Moench の解と比べること(§157) | 地下水 f_gwlateral・河床交換能の漏水係数形 f_gwbed = 2、水位規定セル | 解析 |
| [gwmound/](gwmound/) | 長方形の浸透域の下の地下水の盛り上がりの成長と減衰を、Hantush の解と比べること(§162) | 地下水 f_gwlateral・Green-Ampt、降雨の分布 prtype = 2 | 解析 |
| [gwlateral/](gwlateral/) | 地下水の側方流の非線形 Boussinesq と線形化した解を比べ、小山の広がりと帯の起伏の減衰率が離散の予測に合うこと(§16.6) | 地下水 f_gwlateral・f_gw_opening | 解析 |
| [gwtani/](gwtani/) | 急勾配・薄い土層の斜面に一定の雨を降らせ、飽和の時刻が鉛直到達時間に、定常の地下水位が運動学的な離散解に合うこと(§16.7) | 地下水 f_gwlateral・f_gwlayer2・f_gw_opening | 解析 |
| [gwwidth/](gwwidth/) | サブグリッド河道幅のセルで、地下と地表の受け渡しとため池の水の体積が保存され、雨の総量と対照に一致し、蒸発散が PET × 面積 × 時間 に等しいこと(§26.1・§27.1・§218) | 地下水 f_gwlateral・f_gwconduit、河道幅 fn_width、ため池 fn_rscap、蒸発散 fn_evap、水質 | ref・解析 |
| [gwsect/](gwsect/) | 断面形 σ のセルで、地表と地下・水源の水の受け渡しの体積が保存されて雨の総量と一致し、蒸発散が PET × 面積 × 時間 に等しいこと(§26.2・§27.1) | 河道の断面形 p_sect_m、地下水 f_gwlateral・f_gwconduit、融雪、蒸発散 fn_evap、水質 | ref・解析 |
| **降雨・遮断・土壌雨量指数** | | | |
| [icevap/](icevap/) | 降雨遮断と蒸発散の 3 つの構成で、最小入力と既定値を明示した入力の結果がバイト一致し、貯留が既定値の理論に合い、表示が期待どおりであること | 遮断 fn_intercept・蒸発散 fn_evap の既定値 | 一致・画面出力・解析 |
| [evapdry/](evapdry/) | 土の乾き具合による蒸発散の抑制で、雨の後の地下の貯留の減り方が解析解に丸めの範囲で一致し、水の収支が閉じること(§27.2) | 蒸発散 fn_evap の evap_hglim、地下水(バケツ)、水質 | ref・解析 |
| [meteo/](meteo/) | 気温の標高補正と地図、可能蒸発散のモード 2〜4、雨と雪の分離と融雪を、同じ式を Python で解いた値と比べること | 気象強制場 fn_meteo、蒸発散 fn_evap、積雪 fn_snow | 解析 |
| [petmelt/](petmelt/) | 可能蒸発散の Hamon・Thornthwaite 式と月別の値、度日法の融雪で、水深と積雪水量が規則どおりの積算と連続の解に合うこと(§27.4) | 蒸発散 fn_evap の f_evmodel = 2・3・4 と evap_kc、積雪・融雪 fn_snow、気象強制場 fn_meteo の気温、暦 date0_c | 解析 |
| [prmap/](prmap/) | 降雨分布の時間の単位・流出率・遮断・途中の保存 → 再開を、平坦な閉領域の水深が雨の積算に等しいことで確かめ、長い計算の時刻の欄と、途中で止めた計算の記録も見る | 降雨 prtype・dt_mapunit・dt_maplist・runoff_rate、降雨遮断 fn_intercept の併用、分布の形式 f_input_mode、Log.txt の時刻の欄、CSV の時刻の列、出力の窓のステップ換算、FILENUMBER.csv・記録を 1 行ごとに出すこと | 解析 |
| [swi/](swi/) | 土壌雨量指数の気象庁 3 段タンクを、高分解能に積分した参照解と比べ、最終値・期間最大・発生時刻・空間一様性が合うこと | 土壌雨量指数 fn_swi | 解析 |
| [vzcol/](vzcol/) | VZ の共有参照柱 1 本で、重力排水・深さ別の保存則・小杉式・固定圧の下端の定常解が解析解や求積に合い、時間誤差の許容を 1/4 にした再計算と一致すること | VZ 流出 fn_vz | ref・解析 |
| [vzzone/](vzzone/) | VZ の区画・共有柱・出口で、配分率どおりに受水し、収支が閉じ、柱の共有と複製がビット一致し、保存 → 再開が一致すること | VZ 流出 fn_vz | ref・解析 |
| [sfzone/](sfzone/) | 貯留関数法の区画のタンクで、線形貯留の厳密解・非線形タンクの参照解・逓減の解析解に合い、収支・保存 → 再開・遅れ時間・蒸発散・遮断の扱いが正しいこと | 貯留関数法 fn_sfm、降雨遮断 fn_intercept(初期損失・固定遮断率) | ref・解析 |
| [paddy/](paddy/) | 水田貯留の落水口の装置則が厳密解・参照解に合い、水田のタンクと区画の解像で水が保存され、保存 → 再開が一致すること | 水田貯留 fn_paddy | ref・解析 |
| **土砂・地形変化** | | | |
| [creep/](creep/) | 斜面クリープ(線形拡散)のガウス丘ベンチマーク。深さ依存クリープ(creep_hstar)の厚い土層の極限・薄い土層の供給制限・裸岩の不変と保存 | 土砂 f_creep、creep_hstar | 解析 |
| [hillsoil/](hillsoil/) | 風化による土層生成が解析解に丸めの水準で一致し、隆起・風化・深さ依存クリープで定常の斜面になり、リスタート往復が一致すること | 地形 f_wthr、fn_wthr、creep_hstar、f_uplift | 解析・自己検証 |
| [dissol/](dissol/) | 石灰岩の溶食で、浸透・吸込穴・降雨・表面流・岩への涵養の各源と側方溶食について、終了時の地盤高が解析値に一致すること | 地形 f_dissol、管路連続体層 | ref・解析 |
| [fluvial/](fluvial/) | 閉領域で水の山を崩し、掃流砂と Exner 方程式で河床が動くことと、土砂の体積が保存されること | 土砂 f_fluvial | 解析 |
| [bankface/](bankface/) | 乾いた河岸をもつ水路のダム破壊流。河岸面の掃流遮断(乾いた河岸は不変)と薄い土層での供給量制限(体積保存) | 掃流砂 | 解析 |
| [wallsed/](wallsed/) | 河道の堤防と海岸堤防の仮想壁面を、掃流砂・側岸侵食・沿岸漂砂・遡上域の漂砂が通らず、壁の両側それぞれで土砂の体積が保たれること | 海岸堤防 fn_seawall、河道の堤防 fn_bank、土砂 f_fluvial・fluv_route・f_bedmix・f_berode・fn_wave・f_wfswash | 解析・自己検証 |
| [bendsed/](bendsed/) | 90° 湾曲水路の流砂方向補正で外岸が内岸より深くなり、補正なしでは逆になり、left と right が鏡像になること | 掃流砂 fluv_slope・f_secflow | 自己検証 |
| [berode/](berode/) | 乾いた河岸の側岸侵食で、接する河岸だけが後退し損失体積が K_b に比例し体積が保存され、崩落土塊の崖錐が侵食を遮り、安息角崩落が段差を保つと崩落が止まること | 掃流砂 f_berode、崩落 f_rockfall(rf_bank)、f_repose | 解析・自己検証 |
| [repose/](repose/) | 乾いた 45° の砂山が崩れ、終わりの勾配が安息角 30° に届いて超えず、体積が保存されること | f_repose | 解析 |
| [fixation/](fixation/) | 低水で露出した砂州の定着で、成長則の解析解に合い、定着した砂州が出水で削られず、累積の侵食でリセットされること | 掃流砂・浮遊砂 f_fixation、fix_cn、規定底面運動 fn_bedmotion | 解析・自己検証 |
| [bedfines/](bedfines/) | 河床の細粒分の帳簿で、細粒 100 % が無効時とビット一致し、固体総量と細粒分が機械精度で保存され、給砂の細粒分の在庫が堆積に等しいこと | 掃流砂・浮遊砂 f_bedfines、fines_la、fines_frac0 | 解析・自己検証 |
| [sedfeed/](sedfeed/) | 直線水路の区間流入への給砂で、容量給砂が入口の河床を固定し、給砂の台帳が機械精度で閉じ、開境界の流出を二重に数えないこと | 掃流砂 fluv_bcfeed・fluv_bcfeed_fac、inflow_qb、inflow_cs_eq | 解析・自己検証 |
| [fluvroute/](fluvroute/) | 掃流砂を水の流量に沿って配ると、段のある水路で運ぶ量が合い、まっすぐな水路の断面が保たれ、急な谷で市松状の振動が育たず、出口に砂がたまらないこと | 掃流砂 fluv_route | 解析・自己検証 |
| [bedmix/](bedmix/) | 混合粒径の河床で、全粒径階が同じ粒径なら単一粒径に一致し、アーマー化と粒径階ごとの流出・給砂・崩落の収支が閉じること | 掃流砂 f_bedmix、bmix_*、inflow_qbfrac、fn_inflow_qbmix、f_out_bmix、f_suspend(混合粒径)、f_taupart、f_rockfall・rf_frac・creep_hstar・f_wave_longshore(混合粒径) | 解析・自己検証 |
| [dbmix/](dbmix/) | 土石流と混合粒径の併用で、全粒径階が同じ粒径なら単一粒径の結果に一致し、粒径階ごとの収支が閉じ、動ける粒径階だけを侵食する選択子が働くこと | 地形 f_debris + f_bedmix、inflow_csfrac、fn_inflow_csfrac、f_slide、fn_dbinit、f_dbsel、db_seltan | 解析・自己検証 |
| [gvsed/](gvsed/) | 家屋の空隙率のセルで、土砂の交換と地表と地下の水の受け渡しが固体と水の総量を保ち、混合粒径の台帳が河床と流れで一致すること | 地形 fn_gv と f_suspend・f_wash・f_debris・f_fluvial・f_bedmix・fn_gwflow・fn_evap の併用 | 解析・自己検証 |
| [taupart/](taupart/) | 急勾配礫床の抵抗分割で、等流の水路の掃流砂の台帳が、相対水深の係数を通した流砂量式と有効掃流力の式に ±0.5 % で一致すること(§89.30・§121) | 掃流砂 f_taupart(τ* の分離・有効掃流力) | ref・解析 |
| [rockinc/](rockinc/) | 流水による岩盤下刻で、自己被覆の解析解と被覆の準定常に合い、閉じた箱で保存され、隆起の下で定常の縦断形になること | 地形 f_rockinc、fn_rock、fn_uplift | 解析・自己検証 |
| [dbrock/](dbrock/) | 土石流による岩盤侵食で、自己被覆の解析解に合い、閉じた箱で保存され、出水と土石流の交互計算が続けられること | 地形 f_rockinc の rock_kdb、f_debris | 解析・自己検証 |
| [wave_shore/](wave_shore/) | 汀線の正弦波状の擾乱が、低角の波では Ashton & Murray (2006) の理論の率で消え、高角の波では育つこと、砂の向きの左右の対称、再開の一致 | 掃流砂 fn_wave f_wave_longshore wave_lsm | 解析・自己検証 |
| [wave_river/](wave_river/) | 河口の規則 wave_vmax。河道の淵が波の源になって早瀬に沿岸漂砂が働く問題の再現と、規則で河道がほぼ変わらないこと(海側では波が働く) | 掃流砂 fn_wave wave_vmax | 自己検証 |
| [uniflow/](uniflow/) | 直線水路の等流と、壁(堤防・畦畔・海岸堤防)に沿う一様な流れが、開口の動的振り替えで Manning に一致すること | ENC の通水能、f_opening_dynamic・f_wall_length | 解析 |
| [rivsect/](rivsect/) | 横断 4〜5 セルの川の等流の流量を、断面の形と向きを変えてマニングの式と比べ、岸が斜めの川の流量の不足が大きくならないこと | 移流項、エッジ水深 f_hcap_upwind・f_dry_head_cap | 解析 |
| [suspend/](suspend/) | 浮遊砂の疎通と保存則と、等流の水路の巻き上げと沈降の釣り合いで、平衡濃度が式の値に、適応の減衰率が離散の予測に合うこと | 土砂 f_suspend | 解析 |
| [suspbeta/](suspbeta/) | van Rijn の巻き上げ関数・川の流砂量の式・濃度分布から求める沈降の係数・砂粒の粗度で、等流の水路の平衡濃度と適応の率が式に合うこと | 土砂 f_esform・f_suspbeta・susp_ck・sed_rn・inflow_cs_eq・f_suspend・f_bedmix・f_berode・f_rockinc | 解析・自己検証 |
| [vegturb/](vegturb/) | 幹の後流の乱れを足したせん断で、樹林のある等流の水路の浮遊砂の平衡濃度と、辺の掃流砂の収支が式の値に合うこと | 土砂 fn_vegturb・f_suspend・f_fluvial・f_bedmix・fluv_stepcap・sed_rn、樹木の抵抗 fn_vegdrag1 | 解析・自己検証 |
| [secsusp/](secsusp/) | 円環の水路を回る流れで、浮遊砂が二次流の輸送で内側へ運ばれる量が、計算の流れで評価した理論の流束に合うこと | 土砂 susp_secflow・susp_ck・sec_sat・susp_cmax・f_suspend | 解析 |
| [wash/](wash/) | 一様な雨と閉領域のダム破壊を重ね、雨滴侵食と面状侵食が働くことと、固体の総量が保存されること | 土砂 f_wash・f_suspend | 解析 |
| [wetlw/](wetlw/) | 湿潤侵食の剥離深の横方向拡散 wet_lw で、固体の総量が保存され、格子規模の凹凸が拡散なしの半分未満になること | 土砂 wet_lw | 解析・自己検証 |
| [splash/](splash/) | 地表流の出ない斜面の乾式斜面侵食で、全セルの侵食深が印字の桁で 1 次元の再計算に、水の台帳が reference に一致すること | 土砂 f_splash | ref・解析 |
| [splashslide/](splashslide/) | 同じ崖と雨で、固結した崖には谷が刻まれ、未固結の崖は土層が崩れて谷が育たないこと(起伏の指標の比で見る) | f_splash・f_slide | 自己検証 |
| [splashlc/](splashlc/) | 曲率の相関長 spl_lc による谷の波長選択(2 波長擾乱の成長比の対照) | f_splash(spl_lc・spl_zbase) | 解析 |
| [splashstrata/](splashstrata/) | 水平層理の侵食性倍率 spl_strata の 3 層で、列ごとの侵食深が印字の桁で解析解に、水の台帳が reference に一致すること | f_splash(spl_strata) | ref・解析 |
| [stencil9/](stencil9/) | 8 近傍の 9 点のクリープと乾式斜面侵食の曲率が等方的で、壁で塞がれた斜めの配分の振り替えが厳密な離散解に合うこと(§96) | f_creep(creep_diagratio)、f_splash(spl_diagratio) | 解析・自己検証 |
| [splashsat/](splashsat/) | 凹地形増幅の飽和 spl_ksat の放物線の谷で、侵食深が印字の桁で解析解に、水の台帳が reference に一致すること | f_splash(spl_ksat) | ref・解析 |
| [rockfall/](rockfall/) | 垂直な台地の崩落で体積が保存され、終端の高さの差が H_c(許容つき)以下で崖錐の収支が閉じ、円錐と凸の肩の台地(円板の測り方)が向きによらず崩れること | f_rockfall、rf_iso | 解析 |
| [sedinflow/](sedinflow/) | 区間流入に土砂濃度か流砂量の時系列を付け、入った土砂の総量が水量 × 濃度に機械精度で一致すること | 境界・土砂 inflow_cs・inflow_qs | 解析 |
| **土石流・崩壊・火山流動・雪崩** | | | |
| [debris/](debris/) | 侵食で起動する土石流の疎通と保存則、斜面等流の平衡濃度が理論に合うこと、地下水と併用する水台帳が閉じること(§28.15・§28.17・§28.18) | 土石流 f_debris | 解析 |
| [slide/](slide/) | 地滑り型の瞬時流動化の疎通と保存則、保持水の水台帳、斜面安定判定の安全率が式の値に合うこと(§28.17・§28.19) | 斜面崩壊 f_release・f_slide | 解析 |
| [volcano/](volcano/) | 火山流動の Voellmy 定常等流ベンチマーク(岩屑なだれ・火砕流) | 等価流体 | 解析 |
| [curvature/](curvature/) | 斜面の凹んだ円弧で、曲率項の有無による混合体の定常流の違いが、1 次元の常微分方程式の数値解に合うこと | 等価流体 f_dbcurv | 解析 |
| [dbonset/](dbonset/) | 降伏による静止と動き出し、急勾配の有効重力、斜面安定判定の最急勾配が、斜面の向きと 8・4 近傍によらないこと(§28.16・§91・§92) | 混合体流動 f_dbres・f_gravity_correction・f_slide | 解析 |
| [avalanche/](avalanche/) | 流れ型の雪崩が走路の雪を取り込んで成長し、止まって堆積するまでの過程で、雪の量が保存されること | 等価流体 f_dbres・f_dbed・積雪 | 解析 |
| [bedslide/](bedslide/) | 動く底層の速さが Voellmy 則の解析値に合い、湖への突入と土石流からの引き渡しで湖底に届き(突入は波も立てる)、保存則が成り立つこと | 動く底層 f_bedslide | 解析 |
| **流木・家屋破壊** | | | |
| [driftwood/](driftwood/) | 土石流と流木の混合流れ・洪水による流失と、構造物やカルバートの流入口での捕捉と集積で、材積の保存と堰上げの解析解が成り立つこと | 流木 fn_driftwood、fn_dwtrap、culv_jam、規定底面運動 fn_bedmotion | 解析・自己検証 |
| [bldgdebris/](bldgdebris/) | 氾濫流による家屋破壊と瓦礫の疎通・保存則。流木との併用、空隙率の帰還 | 家屋破壊 fn_bldgdebris | 解析 |
| [drifters/](drifters/) | 流された船の確率の分布が、理論どおりに水と動いて広がり、浅い所で止まり、区域に着く確率が解析解と流量の比に合うこと(§267) | 漂流物の行き先の確率 fn_drifters、再開 | 解析 |
| [gvchange/](gvchange/) | 空隙率変更手続きの単体検定(体積保存。時間ループは回さない) | m_state_set_gv | 単体テスト |
| [bldgdrag/](bldgdrag/) | 家屋のある水路の等流の水深と流速が、家屋の抗力を含む運動方程式の釣り合いの理論値に一致すること(§107) | 家屋群の抗力 fn_gv・fn_bb、cd・kk | 解析 |
| [vegdrag/](vegdrag/) | 樹林のある水路の等流が抗力の釣り合いの理論値に、樹林帯のせき上げが 1 次元の漸変流の解に一致すること(§188) | 樹木・樹林の抵抗 fn_vegdrag1〜3・fn_vegtop1〜3・f_vegsub | 解析 |
| [vegloss/](vegloss/) | 林床の侵食と流れのモーメントで木が失われる場所と時刻が式と合い、減った抵抗・幹の乱れ・流木の材積が正しく伝わること | 木の流出と倒伏 fn_vegloss、樹木の抵抗 fn_vegdrag1、土砂 fn_vegturb、流木 fn_driftwood | 解析・自己検証 |
| **水質** | | | |
| [damwq/](damwq/) | ダムの完全混合の放流と、ため池への同伴で運ばれる水質の物質の台帳が閉じて完全混合の解析値に合い、一様な濃度が保たれること | 水質 fn_wq・ダム・ため池 | ref・解析 |
| [tracer/](tracer/) | スカラー輸送(1 次風上)の数値拡散の計測。清水前線の広がり(縦断)と定常プルームの横断分散を修正方程式の理論値と比較 | 水質(スカラー移流) | ref・解析 |
| [scalarflux/](scalarflux/) | 物質を運ぶ流量の組み替えで、流れを横切る余分な広がりが理論どおりに減り、流れに沿う溝の河床が変わらず、与えた横の混合だけが残ること(§255) | スカラー輸送 f_scalar_flux・f_scalar_scheme、水質 fn_wq_c0、浮遊砂 susp_disp_t、堤防・破堤・家屋の空隙率、川幅、入れ子、再開 | 解析 |
| [gwseep/](gwseep/) | 水質の物質が浸透・地下の側方流・湧出で地表へ戻る経路で、質量が保存されて台帳が閉じること | 水質 fn_wq・地下水 | ref・解析 |
| [kdpart/](kdpart/) | 溶存態と粒子態の平衡分配で、投入した物質が地表・地下・沈降に過不足なく分かれ、Kd を上げると沈降が増えること | 水質 wq_kd・f_wq_settle・浮遊砂 | ref・解析 |
| [wqbound/](wqbound/) | 海セル・開いた辺・水位規定セルとの出入りで水質の台帳が閉じ、規定セルの水を系外の水として扱い、保存 → 再開が一致すること | 水質・境界条件・再開 | ref・解析 |
| [wqstruct/](wqstruct/) | ポンプ・カルバート・分水・取水で結んだ閉じた区画で、水と一緒に運ばれる水質の物質の濃度が変わらず、台帳が閉じること(§30.10) | 水質・構造物・内部ソース・井戸揚水 | ref・解析 |
| [wqsalt/](wqsalt/) | 蒸発で濃くなる物質(塩分など)の水平の混合・析出と溶解・海から入る水の濃度と、蒸発散の時系列入力が、解析解と台帳の閉合に一致すること(§145) | 水質 wq_diff・wq_csat・wq_kdis・wq_sea_conc・fn_wq_c0、蒸発散 f_evmodel = 5 | 解析 |
| [wqwash/](wqwash/) | 表面の蓄積プールの蓄積と、雨・流れによる洗い出しが厳密解に合い、プールを成分に分けた 1 回の計算が、成分ごとの計算の和になること(§206) | 水質 wq_bd_rate・wq_bd_max・wq_wash_kr・wq_wash_kf・wq_pool_frac・f_wq_settle、再開 | 解析 |
| [wqdisp/](wqdisp/) | 川に入った物質の、流れの方向と横断の方向の広がり(分散)が、格子に斜めの流れと 1 セル幅の川で、理論と 1 次元の解析解に合うこと(§243) | 水質 wq_disp_l・wq_disp_t・wq_diff、サブグリッド河道幅 fn_width・堤防 fn_bank・家屋の空隙率 fn_gv、再開 | 解析 |
| **氷河・溶岩** | | | |
| [glacier/](glacier/) | SIA 氷体流動の Halfar ドーム、カール形成、雪崩再配分の等方性、侵食の結合長、保存 → 再開の一致 | 氷河・再開 | 解析 |
| [lava/](lava/) | 溶岩流の Huppert の相似解・Bingham の停止厚・塑性ドーム・固化・温度などを解析解と比べること | 溶岩流 fn_lavaflow | 解析 |
| **ネスティング・BMI** | | | |
| [nest_twin/](nest_twin/) | 2 ケースの交互実行が単独実行と一致(複数インスタンス化の基盤) | m_main の複数インスタンス | 一致(スクリプト) |
| [nest_identity/](nest_identity/) | 比 1:1 自己ネストの恒等(子の内部 == 親、双方向はルート == 単独)。restart・保存修正・地下水・塩水・時間中心 | ネスティング fn_nest | 一致(ドライバ) |
| [bmi_nest/](bmi_nest/) | BMI の多格子公開(grid id・修飾名)。Python からの恒等・再 initialize・同値 set、bmi-tester | BMI・ネスティング | 一致(Python)・bmi-tester |
| [bmi_vars/](bmi_vars/) | 機能依存の BMI 変数表と、hg・swe の set の受け入れ試験で、変数の有無・解析値・同値と違う値の set・不正な set の拒否を確かめること(§76) | BMI・地下水・積雪 | 一致(Python)・bmi-tester |
| [bmi_dam/](bmi_dam/) | ダムの量の BMI 公開と外部運転で、外から与えた放流量が時系列のダムと全行一致し、見本の制御器と体積保存が成り立つこと(§133) | BMI・構造物(ダム) f_dam_mode = 6 | 一致(Python)・解析・bmi-tester |
| [bmi_drift/](bmi_drift/) | BMI の見本で 1 個ずつ動かす箱と船の、水からの遅れ・摩擦・衝突・船が流れから受ける力・係留索の張力が、理論値と設計基準の計算例に合うこと(§258・§261) | BMI・漂流の見本 bmi/python/drift_bodies.py・drift_ships.py | 解析 |
| **入出力** | | | |
| [gtif/](gtif/) | GeoTIFF の読み書きで、型・圧縮・配置・座標系の異なる 33 ファイルの値とメタ情報、書き出したファイルの読み直しが期待値と一致すること | GeoTIFF | 単体テスト |
| [river_flowline/](river_flowline/) | 河道マスクを標高の落水線に載せ直す前処理で、秩父の 4 つの格子の載せ直し済みのマスクをバイト一致で作り直せること | 前処理 utils/river_flowline | 単体テスト |
| [fluxline/](fluxline/) | 流量測線の角度掃引で、壁から壁の測線と内部の線分・平行な測線が、セル番号指定の端の規約(壁沿いの行・端の不足)を含めた理論値に合うこと(§24.3) | 計測 fn_record の測線 | 解析 |
| [recordxy/](recordxy/) | プローブと測線の CSV の見出しの座標が、セル番号指定でも実座標指定でも同じセルの中心の実座標になること(§163) | 計測 fn_record のプローブと測線、地理参照(bil + hdr。投影座標と経緯度) | 解析 |
| [inputcheck/](inputcheck/) | 設定ファイルと表の書き間違いを、間違えた所を示して止めること、正しい書きかたはどれも同じ結果になること、いまいる場所の表示を確かめる(§274・§276) | 設定ファイルとテキストの表の読み込み | 解析 |
| [stopfile/](stopfile/) | 結果のディレクトリに置く合図のファイル `stop.txt` で切り上げた計算が、`tt` をそこにした計算と一致し、続きも計算できることを確かめる(§279) | 計算の切り上げ、状態の保存と再開、ネスト | 解析 |
| Scripts/ | 共通の実行エンジンと比較スクリプト | — | — |

MPI の規律(np=1, 2, 4 が逐次と一致)や確保範囲の検査(gfortran
-fcheck=all)の手順は [CLAUDE.md](../CLAUDE.md) と
[docs/developer.md](../docs/developer.md) §3・§11 を参照してください。
