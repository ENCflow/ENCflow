# 用語集

[ユーザーガイドの目次へ](users_guide.md) | [全パラメータ索引](users_guide/params_index.md) | [検証の一覧](validation.md)

ENCflow の文書で使う言葉を、分野ごとに並べて短く説明します。英語の欄は英語版の文書で使う言葉なので、日英の対訳表としても使えます。

- **意味**の欄は、初めて読む人のための短い言いかえです。正確な定義・式・出典は、**くわしいページ**の欄のリンク先にあります。
- **ほかの言い方**の欄の「同じ意味:」は、文献やほかの文書で見かける、同じものを指す言葉です。「使わない:」は、ENCflow の文書では使わない
  言葉です。
- 設定の名前(`f_*`・`fn_*` など)は、[全パラメータ索引](users_guide/params_index.md)で引きます。ターミナルやディレクトリなどのパソコンの
  言葉は、[Windows での使い方の用語ミニ辞典](windows.md#付録-用語ミニ辞典)にあります。

言葉を探すときは、ブラウザやエディタの検索(Ctrl + F)を使うのが早道です。

**目次**

1. [格子と計算の進め方](#1-格子と計算の進め方)
2. [川と氾濫の流れ](#2-川と氾濫の流れ)
3. [降雨流出と地下水](#3-降雨流出と地下水)
4. [川の形・堤防・施設・市街地](#4-川の形堤防施設市街地)
5. [土砂と地形の変化](#5-土砂と地形の変化)
6. [海岸と波](#6-海岸と波)
7. [水質と塩水](#7-水質と塩水)
8. [雪氷・火山・植生・漂流物](#8-雪氷火山植生漂流物)
9. [モデルの確かめ方](#9-モデルの確かめ方)
10. [入力・出力と並列計算](#10-入力出力と並列計算)
11. [文書を書く人へ](#11-文書を書く人へ)

<a id="grid"></a>

## 1. 格子と計算の進め方

| 用語 | 英語 | 意味 | くわしいページ | ほかの言い方 |
|---|---|---|---|---|
| セル | cell | 計算のために土地や水面を分けた小さな区画の 1 つ。水深や地盤高の値を、1 つのセルに 1 つずつ持つ | [クーラン数](users_guide/courant.md#grid-and-time) | 同じ意味: メッシュ、グリッド(1 つを指すとき)。使わない: マス目 |
| 格子 | grid | セルを縦と横にすき間なく並べた全体 | [クーラン数](users_guide/courant.md#grid-and-time) | 同じ意味: メッシュ、グリッド(全体を指すとき) |
| 格子幅 | grid spacing | セルの一辺の長さ(m)。`dx`・`dy`。小さいほど細かい地形や流れを表せるが、計算の手間が増える | [クーラン数](users_guide/courant.md#accuracy) | 同じ意味: セル幅(「1 セル幅の河道」のように、幅を数えるとき)。使わない: 格子間隔、格子の幅 |
| 解像する | resolve | ある形や流れをいくつものセルで表すこと。「解像した堤防」は、何セルもの幅で盛り上げた堤防を指す | [砂州・河岸・堤防](users_guide/river_banks.md#encflow) | |
| サブグリッド | sub-grid | セルより細かい形を、セルに持たせた値(河道幅や断面の係数など)で表すこと | [河道](users_guide/channel.md#サブグリッド河道幅) | |
| エッジ | edge | 隣り合う 2 つのセルの中心を結ぶ線。流速と流量はエッジごとに求める | [ENC 格子](users_guide/encgrid.md#2-enc-格子の幾何) | 同じ意味: 辺、リンク |
| 通過幅 | passage width | 1 本のエッジを通る流れの幅。ENC 格子では、セルの一辺を 3 本のエッジで分け合う | [通過幅](users_guide/passage_width.md#summary) | |
| 4 近傍、8 近傍 | 4-neighbourhood, 8-neighbourhood | 1 つのセルの隣を、辺で接する 4 つとみるか、角で接する 4 つも入れて 8 つとみるか | [8 近傍と 4 近傍](users_guide/connectivity.md#terms) | |
| ENC 格子 | ENC grid | ENCflow の独自の格子(Eight-Neighbour Connected)。角で接するセルとも水をやり取りする | [8 近傍と 4 近傍](users_guide/connectivity.md#enc) | |
| STG 格子 | STG grid | 辺で接するセルとだけ水をやり取りする、広く使われている格子。比較のために残してある | [ENC 格子](users_guide/encgrid.md#9-stg-格子旧互換) | 同じ意味: スタガード格子 |
| 疑似窪地 | spurious depression | 4 近傍の計算が斜めの谷に作る、実際にはないくぼ地 | [8 近傍と 4 近傍](users_guide/connectivity.md#pits) | |
| 窪地、窪地充填 | depression, depression filling | まわりより低く水が流れ出られない所と、そこを始めから水で満たしておくこと | [初期条件](users_guide/initial.md#窪地充填と河道の初期水深) | |
| 地盤高 | ground elevation | 地面や川底の高さ(m)。`z` | [地理情報](users_guide/geoinfo.md#地形地盤高) | 同じ意味: 標高。川底では河床高 |
| DEM | DEM | 地面の高さを格子の上の数値で表したデータ(数値標高モデル) | [地理情報](users_guide/geoinfo.md#地形地盤高) | 同じ意味: 標高データ |
| マスク | mask | 計算する範囲・海・川などを、セルごとの 0 と 1 で示した地図 | [地理情報](users_guide/geoinfo.md#領域マスク計算対象の限定) | |
| 河道マスク、海域マスク | channel mask, sea mask | 河道セルの場所を示すマスクと、海のセルの場所を示すマスク | [地理情報](users_guide/geoinfo.md#海域マスク河道マスク) | |
| 初期条件 | initial condition | 計算を始めるときの、水深や水位、土の湿り具合などの値 | [初期条件](users_guide/initial.md#水深水位の与え方f_htype) | |
| 境界条件 | boundary condition | 計算する範囲の端や、範囲の中の決めた場所で、水の出入りや水位を与える約束 | [境界条件](users_guide/boundary.md#セルに与える-3-つの条件の違い) | |
| 自由流出 | free outflow | 計算する範囲の端から、水をそのまま外へ流し出す境界条件 | [境界条件](users_guide/boundary.md#辺境界list_bound_edge) | |
| 放射境界 | radiation boundary | 波をはね返さずに外へ通す境界条件 | [境界条件](users_guide/boundary.md#辺境界list_bound_edge) | 同じ意味: 長波放射の辺 |
| 周期境界 | periodic boundary | 向かい合う 2 つの端をつないで、片方から出たものをもう片方から入れる境界条件 | [境界条件](users_guide/boundary.md#周期境界f_bc_n--f_bc_s--4) | |
| 系外 | out of the system | 計算の対象の外。系外へ出た水はもう戻らない | [境界条件](users_guide/boundary.md#出力確認) | |
| 外力 | forcing | 計算の外から与える、雨・気温・潮位など | [降雨・気象](users_guide/forcing.md#できることできないこと) | |
| 時間刻み | time step | 計算で 1 回に進める時間(s)。`dt` | [クーラン数](users_guide/courant.md#grid-and-time) | 同じ意味: タイムステップ |
| クーラン数 | Courant number | 1 回の時間刻みの間に、水の流れや波がセル何個分進むかを表す数 | [クーラン数](users_guide/courant.md#courant-number) | 同じ意味: CFL 数 |
| 陽解法、陰解法 | explicit method, implicit method | 次の時刻の値を、いまの値だけから求める方法と、次の時刻の値どうしの連立方程式を解いて求める方法 | [クーラン数](users_guide/courant.md#explicit-implicit) | |
| 反復法 | iterative method | 連立方程式を、仮の答えを少しずつ直して解く方法。食い違い(残差)が決めた大きさより小さくなったら、直すのをやめる | [非静水圧補正](users_guide/nonhydrostatic.md#ソルバと反復の回数) | |
| 共役勾配法、BiCGStab 法 | conjugate gradient method, BiCGStab method | 大きな連立方程式によく使う反復法。共役勾配法は行列が対称のとき、BiCGStab 法は対称でないときに使う | [非静水圧補正](users_guide/nonhydrostatic.md#ソルバと反復の回数) | 同じ意味: CG、CG 法(共役勾配法) |
| 条件数 | condition number | 連立方程式の解きにくさを表す数。対称な行列では、最大の固有値と最小の固有値の比。大きいほど、反復が多く要る | [非静水圧補正](users_guide/nonhydrostatic.md#ソルバと反復の回数) | |
| 対角の前処理 | diagonal preconditioning | 連立方程式の行ごとに、対角の係数で割って、反復が早く終わる形に直すこと | [非静水圧補正](users_guide/nonhydrostatic.md#ソルバと反復の回数) | 同じ意味: Jacobi 前処理 |
| サブサイクル | sub-cycling | 細かい時間刻みが要る処理だけを、1 回の時間刻みの中で何回にも分けて進めること | [クーラン数](users_guide/courant.md#other-limits) | |
| 適応的ルンゲクッタ | adaptive Runge-Kutta | 流量が急に変わった所だけを、同じ時間刻みの中で多段で計算し直す方法。既定では使わない | [ENC 格子](users_guide/encgrid.md#6-時間積分と適応的ルンゲクッタ) | |
| 過程 | process | 雨・地下水・地表の流れのように、現象を作る 1 つ 1 つの部分。ENCflow では、使う過程だけを選ぶ | [全体像](users_guide/overview.md#coupling) | 同じ意味: プロセス |
| 複合現象 | compound phenomenon | いくつもの過程が影響し合って起こること。大雨で山が崩れ、その土が川をせき止め、やがて切れて洪水になるなど | [全体像](users_guide/overview.md#coupling) | |
| 状態 | state | 計算とともに変わる量の組。水深・流速・地盤高・地中の水など | [全体像](users_guide/overview.md#encflow) | |
| 結合 | coupling | 過程の計算どうしをつなぎ、互いの結果を使うこと | [全体像](users_guide/overview.md#coupling) | 同じ意味: 連成 |
| 演算子分割 | operator splitting | 同時に起こる過程を、1 回の時間刻みの中で、決まった順に 1 つずつ計算する方法 | [全体像](users_guide/overview.md#step) | |
| 分割誤差 | splitting error | 同時に起こることを順番に計算するために生じるずれ。時間刻みを短くすると小さくなる | [全体像](users_guide/overview.md#coupling) | |
| 移動限界水深 | threshold depth | 水がこれより浅いと動かないとみなす水深。`dd`、既定は 1 mm。海岸の文献の「移動限界水深」(波で砂が動き出す水深)とは別のもの | [ENC 格子](users_guide/encgrid.md#53-流量と乾湿の規則) | 使わない: 限界水深(`dd`) |
| 乾湿 | wetting and drying | セルに水がある状態とない状態の切り替わり | [ENC 格子](users_guide/encgrid.md#53-流量と乾湿の規則) | |
| 風上 | upwind | 流れが来る側。運ぶ量を風上のセルの値から求める計算法を、風上法と呼ぶ | [移流項のスキーム](users_guide/advection.md#43-面の流速--1-次風上スキーム-2と-musclスキーム-3) | |
| 1 次風上、限定器 | first-order upwind, limiter | 風上のセルの値をそのまま使ういちばん簡単な風上法と、精度の高い計算法が実際にない波打ちを作らないように抑えるしくみ | [移流・拡散・分散](users_guide/advection_dispersion.md#numerics) | |
| 数値拡散 | numerical diffusion | 計算法の誤差で、濃度や流速の山が実際より早くなまること | [移流・拡散・分散](users_guide/advection_dispersion.md#numerics) | |
| 数値粘性、人工粘性 | numerical viscosity, artificial viscosity | 計算法の誤差が流れの勢いをならし、粘りのように働くものと、段波や衝撃波の先頭の波打ちを抑えるために、計算にわざと入れる粘り | [ENC 格子](users_guide/encgrid.md#65-段波の先頭の尖りと先頭だけに働く粘性) | 同じ意味: 擬似粘性(人工粘性) |
| 水収支 | water balance | 入った水・出た水・たまった水の量のつり合い。計算が水を増やしたりなくしたりしていないかを確かめるのにも使う | [計測](users_guide/record.md#集計サマリ) | |
| ネスティング | nesting | 粗い格子(親格子)の中に細かい格子(子格子)を入れ子にして、同時に解くこと | [ネスティング](users_guide/nest.md#使い方) | 同じ意味: 多段格子、入れ子の格子 |
| ウォームアップ | warm-up | 本番の計算の前に、流れや土の湿り具合を落ち着かせるための計算 | [初期条件](users_guide/initial.md#ウォームアップした場を初期条件にする) | 同じ意味: 助走 |

<a id="flow"></a>

## 2. 川と氾濫の流れ

| 用語 | 英語 | 意味 | くわしいページ | ほかの言い方 |
|---|---|---|---|---|
| 浅水流 | shallow water flow | 広がりに比べて水深が浅い流れ。川、氾濫、津波、潮汐など | [浅水方程式](users_guide/shallow_water.md#shallow) | |
| 浅水方程式 | shallow water equations | 水深の方向に平均した、水の量の式と動きの式の組 | [浅水方程式](users_guide/shallow_water.md#equations) | 同じ意味: サンブナン式(1 次元の川の形) |
| 水深、水位 | water depth, water level | 水深は地面から水面まで。水位は標高の基準から水面まで(水位 = 地盤高 + 水深) | [浅水方程式](users_guide/shallow_water.md#equations) | |
| 浸水深 | inundation depth | 氾濫した所の、地面から水面までの高さ | [沿岸の波と流れ](users_guide/coastal_waves.md#a3-水位の積み重ね) | |
| 氾濫、湛水 | flooding, ponding | 水が川や海からあふれて陸に広がることと、地面にたまること。たまった水も湛水と呼ぶ | [沿岸の波と流れ](users_guide/coastal_waves.md#interaction) | |
| 出水 | flood | 雨などで川の水が増えること。1 回分の増水も出水と呼ぶ | [降雨流出の入門](users_guide/runoff_guide.md#川の水の増え方を読む) | 同じ意味: 洪水 |
| 流量、単位幅流量 | discharge, discharge per unit width | 1 秒間に流れる水の体積(m³/s)と、それを流れの幅 1 m あたりで表したもの(m²/s) | [浅水方程式](users_guide/shallow_water.md#equations) | |
| 連続式 | continuity equation | 水の量の増減が、流れ込む量と流れ出る量の差に等しいことを表す式 | [浅水方程式](users_guide/shallow_water.md#equations) | |
| 局所項 | local term | その場の流速が時間とともに変わることを表す項 | [浅水方程式](users_guide/shallow_water.md#terms) | |
| 移流項 | advection term | 流れが自分の勢いを下流へ運ぶことを表す項 | [浅水方程式](users_guide/shallow_water.md#terms) | |
| 圧力項、重力項 | pressure term, gravity term | 水深の差が水を押す力を表す項と、底の傾きに沿って重力が引く力を表す項 | [浅水方程式](users_guide/shallow_water.md#terms) | |
| 摩擦項 | friction term | 底のざらつきが流れを遅くする力を表す項 | [浅水方程式](users_guide/shallow_water.md#terms) | |
| 拡散項、渦粘性 | diffusion term, eddy viscosity | 速い所と遅い所の勢いの差を渦がならす働きを表す項と、その強さを表す係数(m²/s) | [拡散項](users_guide/diffusion.md#1-方程式と拡散項の位置づけ) | 同じ意味: 渦動粘性係数 |
| 力学波、拡散波、運動波 | dynamic wave, diffusion wave, kinematic wave | 浅水方程式の、全部の項を残す式、加速の項を省いた式、重力と摩擦だけが釣り合う式 | [浅水方程式](users_guide/shallow_water.md#wave-models) | |
| 局所慣性 | local inertia | 浅水方程式から移流項だけを省いた式 | [浅水方程式](users_guide/shallow_water.md#wave-models) | |
| フルード数 | Froude number | 流速を、浅い水の波の速さ(波速)で割った値 | [浅水方程式](users_guide/shallow_water.md#froude) | |
| 常流、射流 | subcritical flow, supercritical flow | フルード数が 1 より小さく波が上流へさかのぼれる流れと、1 より大きくさかのぼれない流れ | [浅水方程式](users_guide/shallow_water.md#froude) | |
| 限界流、限界水深 | critical flow, critical depth | フルード数が 1 になる流れと、そのときの水深。堰や段落ちの頂部で流量を決める | [越流と段落ち](users_guide/overflow.md#11-限界流が流量を決める) | |
| 波速 | wave speed | 水面の変化が伝わる速さ。浅い水では $`\sqrt{gh}`$($`h`$ は水深) | [クーラン数](users_guide/courant.md#wave-speed) | |
| 等流、不等流、不定流 | uniform flow, gradually varied flow, unsteady flow | 時間でも場所でも変わらない流れ、場所だけで変わる流れ、時間で変わる流れ | [浅水方程式](users_guide/shallow_water.md#a2-等流不等流不定流) | |
| 粗度係数 | roughness coefficient | 地面や川底のざらつきを表す係数。ここではマニングの式の $`n`$。大きいほど流れが遅い | [地理情報](users_guide/geoinfo.md#粗度manning-係数) | 同じ意味: 粗度、マニングの n |
| 等価粗度 | equivalent roughness | 流量が合うように決めた斜面の粗度係数。細い筋に集まる流れや草の抵抗もまとめて含む | [降雨流出の入門](users_guide/runoff_guide.md#physical) | |
| 径深 | hydraulic radius | 流れの断面積を、水が底と岸に触れている長さで割った値。広い川では水深とほぼ同じ | [浅水方程式](users_guide/shallow_water.md#a1-サンブナン式) | |
| 背水 | backwater | 下流の水位が高いために、上流の水位まで上がること | [浅水方程式](users_guide/shallow_water.md#phenomena) | 同じ意味: せき上げ背水 |
| 段波 | bore | 水位が段のように急に上がり、その先頭が進んでいくもの | [沿岸の波と流れ](users_guide/coastal_waves.md#a4-段波と波の列) | |
| 段波の先頭の尖り | spike at the front of a bore | 計算法の誤差で、段波の先頭の 1〜3 セルの水深が、うしろの水深より高くなったもの。実際の波ではない | [ENC 格子](users_guide/encgrid.md#65-段波の先頭の尖りと先頭だけに働く粘性) | 同じ意味: スパイク、行き過ぎ |
| ダム破壊の流れ | dam-break flow | せき止めた水を急に放したときの流れ。計算を確かめる問題としてよく使う | [浅水方程式](users_guide/shallow_water.md#which-terms) | |
| 跳水 | hydraulic jump | 射流が常流に変わる所で、水面が急に高くなって強く乱れること | [浅水方程式](users_guide/shallow_water.md#froude) | |
| 越流、潜り越流 | overflow, submerged overflow | 堤防や堰の上を水が越える流れと、下流の水位が高くて押し返されるときの越流 | [越流と段落ち](users_guide/overflow.md#13-潜り越流) | |
| 静水圧近似 | hydrostatic approximation | 水の圧力が、その上にある水の重さだけで決まるとみなすこと | [浅水方程式](users_guide/shallow_water.md#hydrostatic) | |
| 非静水圧補正 | non-hydrostatic correction | 水が上下に動くために生じる圧力のずれを補って、短い波も扱えるようにする計算 | [非静水圧補正](users_guide/nonhydrostatic.md#1-なぜ非静水圧か--周波数分散) | |
| 縁(強制境界の縁) | margin (of a forced boundary) | 水位や流量を決めた境界や、開いた辺のそばで、非静水圧補正をかけずに静水圧のまま計算する帯 | [非静水圧補正](users_guide/nonhydrostatic.md#水域の広さの決めかた) | |
| 波の分散 | wave dispersion | 波長によって波の進む速さが違い、波の形が崩れていくこと。物質の分散とは別のもの | [浅水方程式](users_guide/shallow_water.md#hydrostatic) | 同じ意味: 周波数分散 |
| ハイドログラフ | hydrograph | 流量や水位の、時間による変化を描いた線 | [降雨流出の入門](users_guide/runoff_guide.md#川の水の増え方を読む) | 同じ意味: 流量の時間変化 |
| 浸水の前縁 | flood front | 乾いた地面へ広がっていく水の先頭 | [浸水の前縁の遅れ](users_guide/front_lag.md#1-乾いた床へ広がる流れの前縁--理論) | |
| 二次流 | secondary flow | 川の曲がりで、水面では外へ、底では内へ回る流れ | [砂州・河岸・堤防](users_guide/river_banks.md#bend) | |

<a id="runoff"></a>

## 3. 降雨流出と地下水

| 用語 | 英語 | 意味 | くわしいページ | ほかの言い方 |
|---|---|---|---|---|
| 降雨流出 | rainfall-runoff | 降った雨が、地面の上や土の中を通って川へ出るまでの働き | [降雨流出の入門](users_guide/runoff_guide.md#fate) | |
| 流域 | catchment | 降った雨が、ある地点に集まってくる範囲 | [降雨流出の入門](users_guide/runoff_guide.md#models) | 同じ意味: 集水域 |
| 集水面積 | upslope area | ある地点に上から水が集まってくる範囲の面積 | [斜面の侵食と長い時間の地形](users_guide/landscape.md#掘る力と埋める力) | |
| 降雨遮断 | interception | 雨が木の葉や枝にとどまり、地面に届く前に蒸発すること | [降雨・気象のモデル](users_guide/forcing_models.md#1-降雨遮断) | 同じ意味: 遮断損失 |
| 蒸発散 | evapotranspiration | 地面や水面からの蒸発と、植物が土から吸い上げて葉から出す分の合計 | [降雨・気象のモデル](users_guide/forcing_models.md#3-可能蒸発散hamonthornthwaite) | |
| 可能蒸発散 | potential evapotranspiration | 水が十分にあるときの蒸発散の量。実際の蒸発散はこれより小さいことが多い | [降雨・気象のモデル](users_guide/forcing_models.md#3-可能蒸発散hamonthornthwaite) | |
| 浸透能 | infiltration capacity | 地面が水をしみ込ませられる強さの上限(mm/h) | [降雨流出の入門](users_guide/runoff_guide.md#a2-土の性質と水の動き) | |
| 地表流 | overland flow | 川に入る前に、地面の上を薄く流れる水 | [降雨流出の入門](users_guide/runoff_guide.md#paths) | 同じ意味: 表面流 |
| 飽和地表流 | saturation overland flow | 土が水で満ちて、雨がしみ込めなくなった所に生じる地表流 | [降雨流出の入門](users_guide/runoff_guide.md#paths) | |
| 側方流 | lateral flow | 土や基岩の中の水が斜面に沿って下る動き | [地下水モデル](users_guide/gwflow_models.md#4-側方流f_gwlateral--1) | 使わない: 側方流動 |
| 鉛直浸透 | vertical infiltration | しみ込んだ水が土の中を真下へ下る動き | [降雨流出の入門](users_guide/runoff_guide.md#twoviews) | |
| 鉛直不飽和浸透(VZ) | vertical unsaturated flow (VZ) | すき間に空気の残った土の中を、水が真下へしみ込んでいく動き。流出の遅れを、この動きから求める機能の名前にも使う | [VZ 流出](users_guide/vz.md#計算のしくみ) | |
| 復帰流 | return flow | 土の中を下ってきた水が、飽和した所で地表へ湧き出す流れ | [降雨流出の入門](users_guide/runoff_guide.md#paths) | 使わない: 再帰流 |
| 水みち | preferential pathway | 根の穴や基岩の割れ目など、水が先に速く通る道。扇状地や河床では、流れが掘った筋を指すこともある | [降雨流出の入門](users_guide/runoff_guide.md#twoviews) | 使わない: 選択的な経路 |
| 基底流 | baseflow | 雨のない日にも川に出ている水 | [降雨流出の入門](users_guide/runoff_guide.md#川の水の増え方を読む) | |
| 直接流出 | direct runoff | 雨で増えた分の水。土の中を通った水も含む | [降雨流出の入門](users_guide/runoff_guide.md#a1-流出の呼び名) | 同じ意味: 洪水流出 |
| 中間流 | interflow | 土の浅い所を通って川に出る水 | [降雨流出の入門](users_guide/runoff_guide.md#a1-流出の呼び名) | |
| 遅れ時間 | lag time | 雨の中心や始まりから、流量のピークなどまでの時間 | [降雨流出の入門](users_guide/runoff_guide.md#a3-時間の呼び名) | |
| 洪水到達時間 | time of concentration | 流域のいちばん遠い所の雨が、出口の流量に届くまでの時間 | [降雨流出の入門](users_guide/runoff_guide.md#到達時間も式で-2-倍違う) | |
| 滞留時間 | residence time | 水が流域や湖に入ってから出るまでの時間 | [降雨流出の入門](users_guide/runoff_guide.md#oldwater) | |
| 逓減 | recession | 雨がやんだ後などに、流量がだんだん減っていくこと | [降雨流出の入門](users_guide/runoff_guide.md#川の水の増え方を読む) | |
| 流出率 | runoff ratio | 出た水の量 ÷ 降った雨の量。設定の `runoff_rate` は、計算の始めから雨に掛ける率 | [降雨流出の入門](users_guide/runoff_guide.md#a4-流出率と流出係数) | |
| 流出係数 | runoff coefficient | 合理式の係数。ピークの流量 ÷(到達時間の間の平均の雨の強さ × 面積) | [降雨流出の入門](users_guide/runoff_guide.md#a4-流出率と流出係数) | |
| 合理式 | rational formula | 雨の強さ・面積・流出係数を掛けて、ピークの流量を求める式 | [降雨流出の入門](users_guide/runoff_guide.md#byhand) | |
| 集中型、半分布型、分布型 | lumped, semi-distributed, distributed | 流域を 1 つにまとめて扱うモデル、似た所どうしや支流ごとにまとめて扱うモデル、格子のセルに分けて扱うモデル | [降雨流出の入門](users_guide/runoff_guide.md#流域の分け方) | |
| 応答モデル、概念モデル、物理モデル | response model, conceptual model, physically based model | 記録の関係で決めるモデル、タンクなどに見立てるモデル、流れの法則の形で解くモデル。「物理」は式の形のことで、現実のとおりという意味ではない | [降雨流出の入門](users_guide/runoff_guide.md#式の決め方) | 同じ意味: 経験モデル、統計モデル(応答モデル) |
| 貯留関数法 | storage function method | たまった水の量と流出量の関係を 1 つの式で決めて、流出を求める方法 | [貯留関数法](users_guide/sfm.md#計算のしくみ) | |
| タンクモデル | tank model | 流域を、横と底に穴の開いたタンクに見立てるモデル | [降雨流出の入門](users_guide/runoff_guide.md#式の決め方) | |
| 土壌雨量指数 | soil water index | 土にたまった雨の量を 3 段のタンクで表す指数。土砂災害の警戒に使われる | [土壌雨量指数](users_guide/swi.md#流出式と単位) | |
| 土層厚 | soil depth | 地面から、土の下の岩(基岩)までの土の厚さ(m)。`sd` | [地理情報](users_guide/geoinfo.md#土層) | 同じ意味: 可動層厚(地形変化の計算) |
| 基岩、風化基岩層 | bedrock, weathered bedrock layer | 土の下の岩と、その上の部分が風化して割れ目の多くなった層 | [地下水モデル](users_guide/gwflow_models.md#5-風化基岩層f_gwlayer2--1) | |
| 土壌柱 | soil column | 土を、上から下まで 1 本の柱の形に切り出したもの | [VZ 流出](users_guide/vz.md#計算のしくみ) | |
| 飽和、不飽和 | saturated, unsaturated | 土のすき間がすべて水で満ちた状態と、空気も残っている状態 | [降雨流出の入門](users_guide/runoff_guide.md#a2-土の性質と水の動き) | |
| 地下水位、帯水層 | water table, aquifer | 飽和した所のいちばん上の面の高さと、水を多く含んで通す地層 | [地下水モデル](users_guide/gwflow_models.md#4-側方流f_gwlateral--1) | |
| 湧出 | seepage | 地下の水が地表へ出ること | [地下水モデル](users_guide/gwflow_models.md#4-側方流f_gwlateral--1) | |
| 間隙率 | porosity | 土の体積のうち、すき間の割合。積もった土砂では「空隙率」と書く | [降雨流出の入門](users_guide/runoff_guide.md#a2-土の性質と水の動き) | |
| 有効間隙率 | effective porosity | 土の体積のうち、重力で水が抜けるすき間の割合。`sy0` | [地下水モデル](users_guide/gwflow_models.md#1-共通の枠組み) | 同じ意味: 比湧水量、比産出率 |
| 初期飽和度 | initial saturation | 計算を始めるときに、水の抜けるすき間のうち水で満ちている割合 | [降雨流出](users_guide/runoff.md#雨と始めの湿り具合を与える) | |
| 透水係数 | hydraulic conductivity | 土や岩の、水の通しやすさ(mm/h)。水の進む速さではない | [降雨流出の入門](users_guide/runoff_guide.md#a2-土の性質と水の動き) | |
| 保水・透水特性 | water retention and conductivity | 土が、湿り具合によって水をどれだけ抱え、どれだけ通すか | [降雨流出の入門](users_guide/runoff_guide.md#a2-土の性質と水の動き) | |
| 水頭 | hydraulic head | 水の位置の高さと圧力を、水面の高さで表した値。地下の水は、水頭の高い方から低い方へ流れる | [地下水モデル](users_guide/gwflow_models.md#4-側方流f_gwlateral--1) | |
| ダルシーの法則 | Darcy's law | 土の中の流れの強さが、水頭の勾配と透水係数に比例するという法則 | [地下水モデル](users_guide/gwflow_models.md#4-側方流f_gwlateral--1) | 同じ意味: Darcy の法則、Darcy 則 |
| 管路連続体層 | conduit continuum layer | 下水道や鍾乳洞を、管 1 本ずつではなく、セルごとにならした 1 つの層として扱うもの | [地下水モデル](users_guide/gwflow_models.md#6-管路連続体層f_gwconduit--1) | 同じ意味: 管路層 |
| 河道セル | channel cell | 川として扱うセル。河道マスクで場所を示す | [地理情報](users_guide/geoinfo.md#海域マスク河道マスク) | 同じ意味: 河道のセル。使わない: 川のセル |

<a id="river"></a>

## 4. 川の形・堤防・施設・市街地

| 用語 | 英語 | 意味 | くわしいページ | ほかの言い方 |
|---|---|---|---|---|
| 河道幅 | channel width | 川の水がふだん流れる所の幅。格子幅より狭い川の幅も、セルに持たせられる | [河道](users_guide/channel.md#サブグリッド河道幅) | |
| 河床、河岸 | river bed, bank | 川の底と岸 | [川の土砂](users_guide/river_sediment.md#bed) | 同じ意味: 川底(河床) |
| 氾濫原 | floodplain | 洪水のときに水があふれて広がる、川のまわりの低く平らな土地 | [河道](users_guide/channel.md#氾濫原の面積を残したいとき) | |
| 固定床、移動床 | fixed bed, movable bed | 動かない底と、削れたりたまったりして高さの変わる底 | [川の土砂](users_guide/river_sediment.md#bed) | |
| 堤防 | levee | 川や海の水を防ぐために、土などを盛り上げたもの | [河道](users_guide/channel.md#堤防仮想壁面) | |
| 仮想壁面の堤防 | virtual-wall levee | 地形を盛り上げず、河道セルの縁に置いた高さだけの壁で表した堤防 | [河道](users_guide/channel.md#堤防仮想壁面) | |
| 解像堤防 | resolved levee | 何セルもの幅で地形を盛り上げて表した堤防 | [河道](users_guide/channel.md#解像堤防の破堤) | |
| 天端 | crest | 堤防のいちばん上の平らな面 | [河道](users_guide/channel.md#天端の与え方) | |
| 表法、裏法、法尻 | front slope, back slope, toe | 堤防の川の側の斜面、守られている側の斜面、斜面のいちばん下 | [砂州・河岸・堤防](users_guide/river_banks.md#a2-岸と堤防の言葉) | |
| 堤内地、堤外地 | land side, river side | 堤防で守られている側と、川の側 | [砂州・河岸・堤防](users_guide/river_banks.md#a2-岸と堤防の言葉) | |
| 越水 | overtopping | 水が堤防の天端を越えること | [河道](users_guide/channel.md#越流の係数bank_cw) | |
| 破堤、破堤口 | levee breach, breach | 堤防が切れることと、切れた所 | [河道](users_guide/channel.md#破堤list_channel_breach) | |
| 落堀 | scour hole | 破堤した所のすぐ内側に掘れた深い穴 | [砂州・河岸・堤防](users_guide/river_banks.md#a2-岸と堤防の言葉) | |
| 霞堤 | open levee | わざと切れ目を残し、洪水の水を一時ためて後で川へ戻す堤防 | [用途集](users_guide/usecases.md#洪水氾濫) | |
| 堰 | weir | 川を横切って水をせき上げる低い構造物。水はその上を越えて流れる | [構造物の水理則](users_guide/hydraulics.md#1-堰の式本間公式) | |
| カルバート | culvert | 道路や堤防の下を通る、管や箱形の水路。樋管・樋門もこの形で計算する | [構造物の水理則](users_guide/hydraulics.md#2-カルバート樋管樋門) | |
| 分水 | diversion | 川の水の一部を、別の川や水路へ分けること | [内部水理構造物](users_guide/structure.md#分水list_struct_diversion) | |
| 堰上げ | backwater rise | 橋や流木などの邪魔な物が、上流の水位を上げること | [流木](users_guide/driftwood.md#例題-橋に詰まった流木による堰上げと迂回氾濫) | |
| 内水氾濫 | pluvial flooding | 川からあふれた水ではなく、その場に降った雨がはけずにたまる氾濫 | [用途集](users_guide/usecases.md#都市) | |
| 田んぼダム | paddy-field dam | 水田の落水口をしぼって、雨水を一時ためる取り組み | [水田貯留](users_guide/paddy.md#落水口の装置則) | |
| 家屋の空隙率 | building porosity | セルの面積のうち、建物の建っていない割合。`gv` | [地理情報](users_guide/geoinfo.md#家屋群の抵抗市街地の氾濫) | |
| 水位規定セル | prescribed water level cell | 水位を、与えた値に保つセル | [境界条件](users_guide/boundary.md#水位規定セル群list_bound_stage) | |

<a id="sediment"></a>

## 5. 土砂と地形の変化

| 用語 | 英語 | 意味 | くわしいページ | ほかの言い方 |
|---|---|---|---|---|
| 掃流砂 | bed load | 川底の近くを、転がり、滑り、ときどき跳ねて動く土砂 | [川の土砂](users_guide/river_sediment.md#modes) | |
| 浮遊砂 | suspended load | 水の渦に支えられ、浮いたまま運ばれる土砂 | [川の土砂](users_guide/river_sediment.md#float) | |
| ウォッシュロード | wash load | 川底の粒より細かく、川底とほとんどやり取りせずに流れていく土砂 | [川の土砂](users_guide/river_sediment.md#modes) | |
| 掃流力 | bed shear stress | 流れが川底の 1 m² をこする力(N/m²) | [川の土砂](users_guide/river_sediment.md#threshold) | 同じ意味: 底面せん断応力 |
| 無次元掃流力 | Shields number | 掃流力を粒の重さで割った値。粒の動きやすさを表す | [川の土砂](users_guide/river_sediment.md#threshold) | 同じ意味: シールズ数 |
| 限界掃流力 | critical shear stress | 粒が動き出すときの掃流力 | [川の土砂](users_guide/river_sediment.md#threshold) | |
| 有効掃流力 | effective shear stress | 掃流力のうち、粒の表面に働く分。砂の波や植生の抵抗を除いたもの | [川の土砂](users_guide/river_sediment.md#a2-掃流力の言葉) | |
| 摩擦速度 | friction velocity | 掃流力を速度の形で表したもの(m/s) | [川の土砂](users_guide/river_sediment.md#a2-掃流力の言葉) | |
| 流砂量式 | transport formula | 流れの強さと粒の大きさから、運ばれる土砂の量を求める式 | [土砂輸送の解説](users_guide/sediment.md#流砂量式) | |
| 流砂量 | transport rate | 1 秒間に運ばれる土砂の量。ふつうは流れの幅 1 m あたり(m²/s)で表す | [川の土砂](users_guide/river_sediment.md#量の表し方) | |
| 沈降速度 | settling velocity | 粒が、止まった水の中を沈む速さ(m/s) | [川の土砂](users_guide/river_sediment.md#float) | 同じ意味: 沈む速さ |
| 粒径、中央粒径 | grain size, median grain size | 土砂の粒の大きさと、重さで半分の粒がこれより細かい大きさ。$`d_{50}`$ | [川の土砂](users_guide/river_sediment.md#a3-粒径の言葉) | |
| 混合粒径 | mixed grain sizes | 大きさの違う粒が混ざっていること | [川の土砂](users_guide/river_sediment.md#mixture) | |
| アーマー化 | armouring | 細かい粒が先に流され、川底の表面に粗い粒が残ること | [川の土砂](users_guide/river_sediment.md#mixture) | |
| 交換層 | exchange layer | 混ざった粒の計算で流れとやり取りする、川底の表面の薄い層 | [土砂輸送の解説](users_guide/sediment.md#混合粒径f_bedmix) | |
| 平衡濃度 | equilibrium concentration | 流れが、それ以上削りもためもしないときの土砂の濃さ | [川の土砂](users_guide/river_sediment.md#amount) | |
| 河床変動 | bed change | 土砂の出入りで、川底の高さが変わること | [川の土砂](users_guide/river_sediment.md#bed) | |
| Exner 式 | Exner equation | 入る土砂と出る土砂の差から、川底の高さの変化を求める式 | [川の土砂](users_guide/river_sediment.md#bed) | 同じ意味: エクスナーの式 |
| 洗掘 | scour | 流れが、橋脚や破堤口などのまわりを掘ること | [用途集](users_guide/usecases.md#土砂斜面) | |
| 空隙率(堆積物) | porosity (of deposits) | 積もった土砂の体積のうち、すき間の割合。土の「間隙率」と同じ考え方 | [土砂輸送の解説](users_guide/sediment.md#1-共通の枠組み) | |
| 地形加速係数 | morphological acceleration factor | 地形の変化だけを何倍かに速めて進める倍率。`morfac` | [土砂・地形変化](users_guide/geomorph.md#実行制御全プロセス共通) | |
| 砂州 | bar | 川や海岸にできる、砂や礫の大きな高まり | [砂州・河岸・堤防](users_guide/river_banks.md#bars) | |
| 蛇行、網状 | meandering, braided | 川が曲がりくねることと、いくつもの流れに分かれては合わさること | [砂州・河岸・堤防](users_guide/river_banks.md#meander) | |
| 側岸侵食 | bank erosion | 岸が削られ、崩れて後退すること | [砂州・河岸・堤防](users_guide/river_banks.md#banks) | 同じ意味: 河岸侵食 |
| 安息角 | angle of repose | 積もった粒が崩れずにいられる、いちばん急な角度 | [土砂と地形の見取り図](users_guide/geomorph_guide.md#scales) | |
| 表層崩壊 | shallow slope failure | 斜面の表面の薄い土の層が、急に崩れること | [斜面の崩壊と土石流](users_guide/debris_flow.md#fail) | |
| 地すべり | landslide (slow) | 広い範囲が、滑る面に沿ってゆっくり動くこと | [斜面の崩壊と土石流](users_guide/debris_flow.md#a1-崩れ方の言葉) | |
| 安全率 | safety factor | 斜面の土を支える力を、滑らせる力で割った値。1 を下回ると崩れる | [斜面の崩壊と土石流](users_guide/debris_flow.md#fail) | |
| 間隙水圧 | pore pressure | 土のすき間の水の圧力。上がると、土の粒どうしの摩擦が減って斜面が崩れやすくなる | [斜面の崩壊と土石流](users_guide/debris_flow.md#fail) | |
| 内部摩擦角、粘着力 | friction angle, cohesion | 土の強さを表す 2 つの値。粒どうしの摩擦の分と、粒がくっつき合う分 | [斜面の崩壊と土石流](users_guide/debris_flow.md#fail) | 同じ意味: せん断抵抗角(内部摩擦角) |
| 土石流 | debris flow | 土と水が一体になって谷を流れ下る、濃い流れ | [斜面の崩壊と土石流](users_guide/debris_flow.md#flow) | |
| 体積濃度 | volume concentration | 粒の体積 ÷ 粒と水を合わせた体積。土石流の濃さを表す | [斜面の崩壊と土石流](users_guide/debris_flow.md#a3-濃度の表し方) | |
| 降伏応力 | yield stress | 泥や溶岩が、それより弱い力では流れ出さない境目の力(N/m²) | [溶岩流](users_guide/lavaflow.md#何を計算するか) | |
| 連行 | entrainment | 流れが、谷底の土砂を取り込んで増えること | [斜面の崩壊と土石流](users_guide/debris_flow.md#流れる間に増える) | |
| 流動化 | fluidisation | 崩れた土が流れに変わること | [斜面の崩壊と土石流](users_guide/debris_flow.md#mobilise) | |
| 天然ダム | landslide dam | 崩れた土砂が川をせき止めたもの | [地形変化の適用例](users_guide/geomorph_applications.md#7-天然ダムの形成と決壊) | |
| 決壊 | dam breach | ダムや天然ダムが切れて、たまった水が一気に流れ出ること。堤防では、破堤と同じ | [地形変化の適用例](users_guide/geomorph_applications.md#7-天然ダムの形成と決壊) | |
| 斜面クリープ | hillslope creep | 斜面の土が、流れる水がなくてもゆっくり下ること | [斜面の侵食と長い時間の地形](users_guide/landscape.md#creep) | 同じ意味: クリープ |
| 斜面浸食 | hillslope erosion | 雨粒と地面を流れる水が、斜面の土を削ること | [斜面の侵食と長い時間の地形](users_guide/landscape.md#rain) | |
| リル、ガリー | rill, gully | 流れが掘った溝のうち、耕せば消えるものと、消えないもの | [斜面の侵食と長い時間の地形](users_guide/landscape.md#a2-雨の侵食の名前) | |
| 風化 | weathering | 岩がその場で崩れて土になること | [斜面の侵食と長い時間の地形](users_guide/landscape.md#soil) | |
| 下刻 | incision | 川が底を掘り下げること | [斜面の侵食と長い時間の地形](users_guide/landscape.md#bedrock) | |
| 隆起 | uplift | 地面の下の岩が持ち上がること | [斜面の侵食と長い時間の地形](users_guide/landscape.md#balance) | |
| 溶食 | dissolution | 岩が水に溶けてなくなること | [斜面の侵食と長い時間の地形](users_guide/landscape.md#石灰岩はしみ込む水の量だけ溶ける) | |
| 崖錐 | talus | 崖から落ちた岩が、崖の下に積もった斜面 | [斜面の侵食と長い時間の地形](users_guide/landscape.md#cliff) | |
| 岩盤面 | bedrock surface | 土の層の底。土の下の岩の、上の面 | [斜面の侵食と長い時間の地形](users_guide/landscape.md#encflow) | 同じ意味: 土層底 |

<a id="coast"></a>

## 6. 海岸と波

| 用語 | 英語 | 意味 | くわしいページ | ほかの言い方 |
|---|---|---|---|---|
| 有義波高 | significant wave height | 高いほうから 3 分の 1 の波を選び、その高さを平均した値 | [沿岸の波と流れ](users_guide/coastal_waves.md#波を表す言葉) | |
| 風波、うねり | wind waves, swell | その場の風が育てた波と、遠くの風で育って伝わってきた波 | [沿岸の波と流れ](users_guide/coastal_waves.md#scales) | |
| ピーク周期 | peak period | 波の強さが最も集まっている周期 | [海岸と河口の土砂](users_guide/coastal_sediment.md#a1-波の高さと周期の代表のしかた) | |
| 波向 | wave direction | 波の向き。観測や予報では波が来る向き、ENCflow の設定では進む向き | [海岸と河口の土砂](users_guide/coastal_sediment.md#a2-波の向き) | |
| 深海波、浅海波 | deep-water wave, intermediate wave | 水深が波長の半分より深い所の波と、波長の 1/2〜1/20 の所の波 | [沿岸の波と流れ](users_guide/coastal_waves.md#deep-shallow) | |
| 長波 | long wave | 水深が波長の 1/20 より小さい波。津波、高潮、潮汐、洪水の波など | [沿岸の波と流れ](users_guide/coastal_waves.md#deep-shallow) | |
| 群速度 | group velocity | 波の強さ(エネルギー)が進む速さ。深い海では、山の進む速さの半分 | [沿岸の波と流れ](users_guide/coastal_waves.md#長い波ほど速い--うねりが嵐より先に着く) | |
| 浅水変形 | shoaling | 水深が変わって、波の高さと波長が変わること | [沿岸の波と流れ](users_guide/coastal_waves.md#nearshore) | |
| 屈折、回折、反射 | refraction, diffraction, reflection | 波が浅い側へ曲がること、物の陰へ回り込むこと、はね返ること | [沿岸の波と流れ](users_guide/coastal_waves.md#nearshore) | |
| 砕波 | wave breaking | 波が高くなりすぎて砕けること | [沿岸の波と流れ](users_guide/coastal_waves.md#nearshore) | |
| 砕波帯 | surf zone | 波が砕け始める所から、波打ち際まで | [海岸と河口の土砂](users_guide/coastal_sediment.md#a6-浜の場所の名前) | |
| 遡上域 | swash zone | 波が打ち上がって下る範囲 | [海岸と河口の土砂](users_guide/coastal_sediment.md#a6-浜の場所の名前) | |
| 放射応力 | radiation stress | 波が運ぶ運動量の流れ。場所による違いが、水を押す力になる | [沿岸の波と流れ](users_guide/coastal_waves.md#surf) | |
| セットアップ | wave setup | 砕けた波が、岸の近くの平均の水位を上げること | [沿岸の波と流れ](users_guide/coastal_waves.md#平均の水位が上がるセットアップ) | |
| 沿岸流 | longshore current | 斜めに来る波が作る、岸に沿う流れ | [海岸と河口の土砂](users_guide/coastal_sediment.md#a3-岸の近くの4-つの流れ) | |
| 戻り流れ | undertow | 波が岸へ押した水が、底の近くを沖へ戻る流れ | [海岸と河口の土砂](users_guide/coastal_sediment.md#a3-岸の近くの4-つの流れ) | |
| 離岸流 | rip current | 沖へ向かう、幅の狭い速い流れ | [海岸と河口の土砂](users_guide/coastal_sediment.md#a3-岸の近くの4-つの流れ) | |
| 遡上、遡上高 | run-up, run-up height | 津波や波が陸を駆け上がることと、最も高く届いた所の高さ | [沿岸の波と流れ](users_guide/coastal_waves.md#a3-水位の積み重ね) | |
| 天文潮位、潮位偏差 | astronomical tide, surge residual | 月と太陽の引力から計算した潮位と、観測された潮位からそれを引いた値 | [沿岸の波と流れ](users_guide/coastal_waves.md#a3-水位の積み重ね) | 同じ意味: 偏差 |
| 高潮 | storm surge | 低い気圧と強い風で、海面が上がること | [沿岸の波と流れ](users_guide/coastal_waves.md#高潮) | |
| 津波 | tsunami | 海底の変動や崩れた土砂で、海の水全体が動いて伝わる波 | [沿岸の波と流れ](users_guide/coastal_waves.md#津波) | |
| 副振動 | secondary undulation | 湾や港の水の、数分〜数十分の周期の揺れ | [沿岸の波と流れ](users_guide/coastal_waves.md#湾や港の揺れ副振動) | |
| 感潮域 | tidal reach | 潮の満ち引きの影響が届く、川の区間 | [沿岸の波と流れ](users_guide/coastal_waves.md#潮は川を上る) | |
| 汀線 | shoreline | 陸と海の境の線 | [海岸と河口の土砂](users_guide/coastal_sediment.md#shoreline) | |
| 沿岸漂砂、岸沖漂砂 | longshore transport, cross-shore transport | 岸に沿って動く砂と、沖と岸の間を動く砂 | [海岸と河口の土砂](users_guide/coastal_sediment.md#a4-沿岸漂砂と岸沖漂砂) | |
| 地形変化の限界水深 | closure depth | 海底の高さが目に見えて変わる、いちばん深い所の水深。限界水深(フルード数 1)とも、計算の移動限界水深とも別のもの | [海岸と河口の土砂](users_guide/coastal_sediment.md#profile) | |
| 河口砂州 | river-mouth bar | 河口の前にたまった砂の高まり | [海岸と河口の土砂](users_guide/coastal_sediment.md#delta) | |
| デルタ | delta | 川の砂が河口の前にたまって、海や湖へ張り出した土地 | [海岸と河口の土砂](users_guide/coastal_sediment.md#delta) | 同じ意味: 三角州 |
| 突堤、離岸堤 | groyne, detached breakwater | 岸から沖へ突き出した堤と、岸から離して岸に平行に置いた堤。砂の動きや波を変える | [海岸と河口の土砂](users_guide/coastal_sediment.md#shoreline) | |
| 位相平均 | phase-averaged | 波の山と谷を追わずに、波の強さの平均を解くこと | [沿岸の波と流れ](users_guide/coastal_waves.md#methods) | |

<a id="quality"></a>

## 7. 水質と塩水

| 用語 | 英語 | 意味 | くわしいページ | ほかの言い方 |
|---|---|---|---|---|
| 濃度、負荷 | concentration, load | 水 1 m³ に含まれる物質の量と、1 秒や 1 日に運ばれる物質の量 | [移流・拡散・分散](users_guide/advection_dispersion.md#濃度と量と負荷) | |
| 移流 | advection | 流れが物質や熱などを運ぶこと | [移流・拡散・分散](users_guide/advection_dispersion.md#concept) | |
| 拡散 | diffusion | でたらめな動きが、濃い所をならすこと | [移流・拡散・分散](users_guide/advection_dispersion.md#diffusion) | |
| 分散 | dispersion | 場所による流速の差と混合が、物質を引き伸ばすこと | [移流・拡散・分散](users_guide/advection_dispersion.md#dispersion) | |
| ペクレ数 | Péclet number | 流れが運ぶ強さを、広げる強さで割った値 | [移流・拡散・分散](users_guide/advection_dispersion.md#運ぶ強さと広げる強さの比--ペクレ数) | |
| 一次減衰 | first-order decay | 残っている量に比例して減っていくこと | [水質モデル](users_guide/wq_models.md#2-一次減衰) | |
| 分配係数 | partition coefficient | 物質が、土の粒に付く分と水に溶ける分の割合を決める係数。$`K_d`$ | [水質モデル](users_guide/wq_models.md#32-kd-二相分配wq_kd) | |
| 洗い出し | washoff | 雨の流れが、地面にたまった物質を流し出すこと | [水質モデル](users_guide/wq_models.md#5-表面蓄積と洗い出しbuildupwashoff) | |
| 点源、面源 | point source, area source | 処理場などの 1 か所から出る負荷と、農地や市街地などの広い範囲から出る負荷 | [水質](users_guide/wq.md#点源面源) | |
| 塩水くさび | salt wedge | 重い海水が、川の水の下へくさびの形にもぐり込むこと | [沿岸の波と流れ](users_guide/coastal_waves.md#重い海水が川の水の下へもぐる塩水くさび) | |
| 鋭利界面 | sharp interface | 淡水と塩水が混ざらず、1 枚の面で分かれているとみなすこと | [淡塩2層モデル](users_guide/salt_models.md#1-基礎式-鋭利界面と-ghybenherzberg-の関係) | |
| 淡水レンズ | freshwater lens | 島などの地下で、塩水の上にレンズの形にたまった淡水 | [淡塩2層モデル](users_guide/salt_models.md#1-基礎式-鋭利界面と-ghybenherzberg-の関係) | |
| 塩水化 | salinization | 地下水や川の水に海水が入り込むこと | [用途集](users_guide/usecases.md#塩水淡塩2層) | 同じ意味: 塩水侵入、海水浸入 |

<a id="others"></a>

## 8. 雪氷・火山・植生・漂流物

| 用語 | 英語 | 意味 | くわしいページ | ほかの言い方 |
|---|---|---|---|---|
| 度日法 | degree-day method | 気温が基準より高い分に比例して、雪や氷が解けるとみなす方法 | [降雨・気象のモデル](users_guide/forcing_models.md#4-度日法の積雪融雪) | |
| 積雪水量 | snow water equivalent | 積もった雪を全部解かしたときの水の深さ | [降雨・気象](users_guide/forcing.md#積雪融雪list_snow) | |
| 涵養、消耗(氷河) | accumulation, ablation (glaciers) | 氷河に雪が加わることと、解けるなどして減ること。地下水の涵養は、水が地下へ加わること | [氷河](users_guide/glacier.md#質量収支涵養と消耗) | |
| 底面滑動 | basal sliding | 氷河が底の面を滑ること | [氷河](users_guide/glacier.md#底面滑動と氷河侵食f_glslide--f_glero) | |
| 浅氷近似 | shallow-ice approximation | 氷の厚さが広がりよりずっと小さいとみなし、氷の流れを、その場所の厚さと表面の傾きだけから求める方法 | [氷河](users_guide/glacier.md#氷体流動f_glflow) | 同じ意味: SIA |
| 雪崩 | snow avalanche | 斜面の雪が急に崩れて流れ下ること | [地形変化の適用例](users_guide/geomorph_applications.md#5-雪崩流れ型) | |
| 溶岩流 | lava flow | 溶けた岩が流れ下り、冷えて止まるもの | [溶岩流](users_guide/lavaflow.md#何を計算するか) | |
| ラハール | lahar | 火山灰などと水が混ざって、谷を流れ下るもの | [地形変化の適用例](users_guide/geomorph_applications.md#4-ラハール火山泥流) | 同じ意味: 火山泥流 |
| 火砕流 | pyroclastic flow | 高温の火山灰・岩・ガスが、一体になって流れ下るもの | [地形変化の適用例](users_guide/geomorph_applications.md#3-火山流動岩屑なだれ火砕流火山泥流) | |
| 抗力 | drag | 流れの中の幹や建物などが、流れを押し返す力 | [樹木・樹林の抵抗](users_guide/vegetation.md#2-諸元から-c_da-を作る) | |
| 流木 | driftwood | 流れに運ばれる木 | [流木モデル](users_guide/driftwood_models.md#1-台帳と移送則) | |
| 瓦礫 | debris | 壊れた家屋などから出て、流れに運ばれるもの。土石流の debris とは別のもの | [家屋破壊・瓦礫モデル](users_guide/bldgdebris_models.md#3-面積基準と材積収支) | |
| 漂流物 | drifting object | 船やコンテナなど、水に浮いて流れや風で動くもの | [漂流物の行き先](users_guide/drifters.md#何を計算するか) | |
| 喫水 | draft | 浮いている物の、水面から下の深さ | [漂流物の行き先](users_guide/drifters.md#喫水) | |

<a id="check"></a>

## 9. モデルの確かめ方

| 用語 | 英語 | 意味 | くわしいページ | ほかの言い方 |
|---|---|---|---|---|
| ベリフィケーション | verification | 計算が式を正しく解いていることを、理論の答えと比べて確かめること | [降雨流出の入門](users_guide/runoff_guide.md#a5-モデルと計算の言葉) | |
| 検証、バリデーション | validation | 計算の結果を、実験や現地の記録と比べること。校正の後なら、合わせるのに使わなかった記録と比べる | [降雨流出の入門](users_guide/runoff_guide.md#a5-モデルと計算の言葉) | |
| 校正 | calibration | 計算が記録に合うように値を決めること | [降雨流出の入門](users_guide/runoff_guide.md#a5-モデルと計算の言葉) | 同じ意味: キャリブレーション |
| 解析解 | analytical solution | 式の形で書ける、方程式の答え | [検証の一覧](validation.md) | 同じ意味: 理論解 |
| NSE | NSE | 計算と観測の流量の合い方を表す値(Nash–Sutcliffe efficiency)。1 が完全な一致で、0 は観測の平均をずっと使うのと同じ | [降雨流出](users_guide/runoff.md#結果を確かめる) | 同じ意味: ナッシュ・サトクリフ係数。使わない: 適合度 |
| RMSE | RMSE | 計算と観測の差を 2 乗して平均し、平方根をとった値(root mean square error) | [検証の一覧](validation.md) | 同じ意味: 二乗平均平方根誤差 |
| 等結果性 | equifinality | 違う値や違う式でも、同じくらい合うこと | [降雨流出の入門](users_guide/runoff_guide.md#a5-モデルと計算の言葉) | |
| 感度 | sensitivity | 入力や設定を変えたときに、結果がどれだけ変わるか | [降雨流出](users_guide/runoff.md#観測に合わせる順番) | |
| 例題、検証ケース | example, verification case | 現象を計算して見せる `examples/` のケースと、計算の正しさを理論などと比べて確かめる `test/` のケース | [検証の一覧](validation.md) | |

<a id="data"></a>

## 10. 入力・出力と並列計算

| 用語 | 英語 | 意味 | くわしいページ | ほかの言い方 |
|---|---|---|---|---|
| ラスタ | raster | 値を格子の並びのまま書いたデータ | [入出力の形式](users_guide/io.md#ラスタの共通規約) | |
| namelist | namelist | 設定を書く、Fortran の形式。`&名前` で始まり、`/` で終わる | [チュートリアル](tutorial.md) | |
| 分布出力 | distribution output | 全部のセルの値を、決めた間隔で書き出したもの | [入出力の形式](users_guide/io.md#状態量の分布出力の考え方) | |
| プローブ | probe | 決めた地点の値を時間ごとに記録するもの | [計測](users_guide/record.md#プローブ点の時系列) | |
| 測線 | transect | 決めた線を横切る流量を時間ごとに記録するもの | [計測](users_guide/record.md#フラックス測線通過流量の時系列) | 同じ意味: フラックス測線 |
| 台帳 | ledger | 水や土砂などの、入った量・出た量・たまった量を時間ごとに書いた記録 | [入出力の形式](users_guide/io.md#出力ファイルの体系) | |
| 再開 | restart | 保存した状態から計算の続きを行うこと | [中断と再開](users_guide/restart.md#再開するf_state_restore--1) | 同じ意味: リスタート |
| 投影座標系 | projected coordinate system | 地球の丸い面を平面に写し、位置を m で表す座標 | [座標系の管理](users_guide/coordinates.md#座標系の全体像) | |
| スレッド、ランク | thread, rank | 1 台の中で計算を分担する単位(OpenMP)と、格子を分けて受け持つ単位(MPI) | [ランクとスレッド](users_guide/parallel_run.md#1-ランクスレッドコア) | |
| 並列化 | parallelization | 計算をいくつものコアや計算機で分担し、同時に進めること | [並列実行](users_guide/parallel.md) | |
| 帯、ハロ | band, halo | 格子を行の向きに切った 1 切れで、1 つのランクが受け持つ範囲と、帯のすぐ外に置く、隣の帯の値の写し | [並列実行](users_guide/parallel.md#mpi複数ノード大規模計算) | |
| ビット一致 | bit-identical | 2 つの計算の結果が最後の桁まで同じこと | [並列実行](users_guide/parallel.md#結果の再現性とビルド条件) | |
| 倍精度、単精度 | double precision, single precision | 数をおよそ 16 桁で表す計算と、およそ 7 桁で表す計算 | [並列実行](users_guide/parallel.md#実数精度) | |
| reference | reference | 検証ケースの、正しいと確かめた結果。変更のたびに計算し直して比べる | [検証ケースの一覧](../test/README.md) | |
| 手続き | procedure | 名前を付けてまとめ、ほかの所から呼び出す計算。Fortran ではサブルーチンと関数 | [プログラムの構造](users_guide/program_structure.md#problems) | |
| モジュール、サブモジュール | module, submodule | Fortran で、手続き・型・変数を 1 つにまとめる単位と、モジュールの中身を別のファイルに分けて書く単位 | [プログラムの構造](users_guide/program_structure.md#problems) | |
| 派生型 | derived type | いくつもの値や配列を 1 つにまとめ、名前を付けた Fortran の型 | [プログラムの構造](users_guide/program_structure.md#state) | 同じ意味: 構造体 |
| 手続きポインタ | procedure pointer | どの手続きを呼ぶかを入れておく変数。解法を設定で切り替えるのに使う | [プログラムの構造](users_guide/program_structure.md#choice) | |
| BMI | BMI | 外のプログラムからモデルを進め、値を読み書きするための、共通の呼び出し方(Basic Model Interface) | [外部連携](../bmi/README.md) | |

<a id="writers"></a>

## 11. 文書を書く人へ

- ENCflow の文書・例題・設定例のコメント・図の文字と、Fortran のソースのコメントでは、この表の言葉を使います。
- 入門のページでは、初めて出る所で短く説明して太字で示し、その後はこの表の言葉だけを使います。
- 新しい言葉を使い始めるときは、同じ作業で日本語版と英語版に 1 行ずつ足します。行の並びは、2 つの版で同じにします。
- 設定の名前は足しません(全パラメータ索引に載ります)。
- 2 つの版の行が対応しているかと、「使わない:」の言葉が文書とソースに残っていないかは、`tools/consistency/check.py` の glossary が調べます。
  この表の言葉のすぐ隣に、言いかえとして書いた所は数えません。
