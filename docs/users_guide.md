# ENCflow ユーザーガイド

ENCflow の設定と実行のしかたを調べるためのリファレンスです。

**はじめての方は、まず[チュートリアル](tutorial.md)で一度動かしてから、ここに戻ってきてください。**
何をどの順に読めばよいかは、チュートリアルの「学習の道筋」に書いてあります。
動かす前に、何を計算でき、どう解いているかを知りたい方は、[ENCflow の全体像](users_guide/overview.md)(入門)をどうぞ。

全部を読む必要はありません。興味のある分野の章だけを読めば十分です。ダウンロードしたこのガイドを、表・図・数式の
付いた形で手元で読む方法は、[文書を手元で読む](reading.md)にあります。

このガイドには、3 種類のページがあります。

- **このページ**(第I部): ENCflow の骨格と、入力の書き方の決まりを説明します。
  **すべての方に必ず読んでいただきたいページです。**
- **章ページ**: テーマごとのページです。気軽に動かせることを優先して書いてあります。
  「概要」→「とりあえず動かしてみる」→「パターン別の推奨値」→ 必要な節、の順に読めば動かせます。
  「とりあえず動かしてみる」には最小限の入力があります。
- **詳説ページ**: 理論や式、既定値の根拠、細かい設定を説明します。
  目次で各章の「▸解説」を開くと、「…の解説」などのページが並んでいます。
  初めての人向けの入門のページには「(入門)」を、中級〜上級の利用者向けのページには「(中級〜上級)」を添えています。

計算の結果が理論・実験・現地の観測とどこまで合うか(合わない所も)は、分野ごとに[検証の一覧](validation.md)に
まとめてあります。検証ケースの内容と実行の手順は [test の一覧](../test/README.md) に、現象ごとの設定例は
[examples の一覧](../examples/README.md) にあります。各章からも、関係する検証ケースや例題へリンクしています。

分からない言葉は、[用語集](glossary.md)で引けます。分野ごとに、短い説明・英語・くわしいページを並べてあります。

## 目次

**第I部 全体像**(このページ)
- [ENCflow の骨格](#encflow-の骨格)
  - [ENCflow の全体像](users_guide/overview.md) — 計算できる現象・流れの計算のしくみ・過程のつなぎ方・確かめ方・プログラムの構造・限界(入門)
  - [プログラムの構造](users_guide/program_structure.md) — モジュールの分け方・状態の持ち主・解法の切り替え・並列化・過程の足し方・検証・限界(中級〜上級)
- [セルのつながり — 8 近傍と 4 近傍](#セルのつながり--8-近傍と-4-近傍)
- [機能の有効化 — fn_\* の原則](#機能の有効化--fn_-の原則)
- [パラメータファイルの読み方](#パラメータファイルの読み方)
- [実行の流れ](#実行の流れ)
- [ユーザールーチン](#ユーザールーチン)
- [やりたいことから引く](#やりたいことから引く)

**第II部 横断機能**
- [時刻の管理](users_guide/time.md) — 時間軸・時間刻み・出力間隔・暦・周期強制・時間の圧縮 <details><summary>解説(2 件)</summary>
  - [クーラン数と時間刻みの決め方](users_guide/courant.md) — 格子と刻み・クーラン数・流速と波速・陽解法と陰解法・Cn_max の読み方・dt を決める手順(入門)
  - [時間刻みの設計方針](users_guide/timestep_policy.md) — 陽解法主体と固定刻みの理由・可変刻みとサブサイクルとの関係・方程式の精度と現象の再現の区別(中級〜上級)
  </details>
- [座標系の管理](users_guide/coordinates.md) — 絶対座標とローカル座標・EPSG・経緯度格子
- [入出力の形式](users_guide/io.md) — 出力先とファイル名・テキスト/bil/GeoTIFF・出力ファイル体系・途中での切り上げ・画面の列
- [ユーザールーチンの作り方](users_guide/user_routines.md) — 地形・初期条件をコードで与える(手順・添字の契約・落とし穴)
- [中断と再開](users_guide/restart.md) — 状態保存・時刻継続・初期条件としての利用
- [ネスティング(多段格子)](users_guide/nest.md)(fn_nest、&list_nest)— 親格子の中の子格子を同時に解く(多段・双方向・Flather 放射・非静水圧の帯) <details><summary>解説(1 件)</summary>
  - [ネスティングの解説](users_guide/nest_models.md) — 時間補間・境界帯の方式・非静水圧の子格子・Flather 放射・スポンジ・子→親の置換と保存修正
  </details>
- [並列実行](users_guide/parallel.md) — OpenMP・MPI・結果の再現性・実数精度 <details><summary>解説(1 件)</summary>
  - [ランク数・スレッド数とコアの割り当て](users_guide/parallel_run.md) — ランク数 × スレッド数とコア数の規則・既定のスレッド数とコアへの固定・多すぎるときの遅れ・症状からの見分け方・設定の例
  </details>
- [外部連携(BMI)](../bmi/README.md) — Python や他のモデルから計算を進め、状態と入力をやり取りする(BMI 2.0。別ビルド)

**第III部 機能別リファレンス**
- [浅水流計算](users_guide/swflow.md)(&list_enc、数値パラメータ)— 格子と基礎式の選択・数値定数・適応的ルンゲクッタ・フラックスと安定化・移流項と拡散項・非静水圧補正 <details><summary>解説(14 件)</summary>
  - [浅水方程式と力学波・拡散波・運動波](users_guide/shallow_water.md) — 浅水方程式の各項・常流と射流・力学波/拡散波/運動波の使い分け・力学波を既定にする理由・静水圧近似の限界(入門)
  - [8 近傍と 4 近傍](users_guide/connectivity.md) — 4 近傍と 8 近傍・4 近傍の計算が斜めの谷に作る疑似窪地とその原因・角で接するセルとのやり取りと限界(入門)
  - [ENC 格子と時間積分の解説](users_guide/encgrid.md) — 8 方向格子の通過幅・連続式・セル流速の再構成・圧力/摩擦/抗力項・適応的ルンゲクッタ・時間中心・段波の先頭の粘性
  - [斜めの配分比 d の決め方](users_guide/diagratio.md) — d が変える通水能・誤差の向き・時間刻みの上限・横断の数値拡散・基準ごとの最適値・過程ごとの推奨値(中級〜上級)
  - [通過幅の調整](users_guide/passage_width.md) — 塞がれた方向の通過幅の振り替え・塞がりの測り方・狭い口の壁の角の規則・実質的な解像度という見方・既知の偏り(中級〜上級)
  - [急勾配の重力補正の解説](users_guide/steep_slope.md) — 有効重力 g cos²θ・斜面に沿う摩擦と流砂のせん断・辺ごとの勾配の使い方・既往研究との比較(中級〜上級)
  - [越流と段落ちの解説](users_guide/overflow.md) — 公式を使う所と浅水流で解く所・潜り越流・斜めの越流・解像した堤防・急斜面と段の見分け方
  - [移流項のスキーム](users_guide/advection.md) — 既定の計算の要点・運動量保存形の検査体積・ステンシルと限定器・スキームの使い分け・スカラー輸送
  - [1 セル幅の河道と移流項の風上供給元](users_guide/advection_donor.md) — 現実の減速と人工的な減速・乾湿の切り替わりの跳ね・薄い供給元を中立に扱う規則・秩父の流域での違い
  - [高い地盤へ登るエッジ水深の頭打ち](users_guide/dry_head_cap.md) — 高い地盤へ向かうエッジ水深をエネルギー頭で抑える理由・選択肢の違い・入ってくる流れの速度水頭・岸が斜めの川・限界
  - [乾いた地面へ進む浸水の前縁の遅れ](users_guide/front_lag.md) — 前縁の理論・計算の前縁のずれ方・ずれが表れる流れと摩擦の長さ・拡散波との関係・ENCflow での遅れ・使い方と例題
  - [斜めエッジの流束による数値拡散](users_guide/diagonal_diffusion.md) — 斜めのリンクによる横断方向の数値拡散の大きさ・スカラー輸送と運動量での影響と対策・場合別の使い分け(中級〜上級)
  - [非静水圧補正の解説](users_guide/nonhydrostatic.md) — 周波数分散・1 層モデルの方程式・射影アルゴリズム・活性集合・砕波・動く底面・参考にした他モデル
  - [拡散項の解説](users_guide/diffusion.md) — 渦動粘性モデル(定数・ゼロ方程式)・9 点ラプラシアン・壁の扱い・安定条件・砕波域の渦粘性との共用
  </details>
- [地理情報](users_guide/geoinfo.md)(&list_geoinfo)— 格子・地形・粗度・マスク・家屋群と樹林の抵抗・ため池・土層・海岸堤防 <details><summary>解説(1 件)</summary>
  - [樹木・樹林の抵抗の決め方](users_guide/vegetation.md) — 諸元からの C_D·a・層の高さ・C_D の選び方・透過係数 K との換算・水没・空隙率・林床の粗度・典型値
  </details>
- [初期条件](users_guide/initial.md)(&list_initial)— 水深・水位・窪地充填・ウォームアップした場の利用
- [境界条件](users_guide/boundary.md)(&list_bound_edge/source/stage/inflow)— 辺境界(自由流出・放射・側方 Neumann・周期)・ソース・水位規定・区間流入
- [潮位・海面](users_guide/tide.md)(&list_tide)— 潮位の与え方・高潮と上げ潮の浸水・干潮への排水
- [沿岸の波浪場](users_guide/wavefield.md)(&list_wavefield)— 沖の波の浅水変形・屈折・砕波・遮蔽(位相平均)・波による流れと漂砂・遡上域の輸送・流れによる波の変化 <details><summary>解説(2 件)</summary>
  - [沿岸の波と流れ](users_guide/coastal_waves.md) — 深海波・浅海波・長波の違い・砕けた波が作る流れ・潮と高潮と津波・河口・重なりが足し算と違う理由(入門)
  - [沿岸の波浪場の解説](users_guide/wavefield_models.md) — 作用量平衡と 2 リンク分解の風上法・屈折・砕波と摩擦・放射応力とローラー・流れによる波の変化・漂砂と遡上域・独自の部分
  </details>
- [内部水理構造物](users_guide/structure.md)(&list_struct_pump/culvert/diversion/dam)— ポンプ・カルバート・分水・ダム・湖沼・地下街などの複数の階・川の立体交差 <details><summary>解説(1 件)</summary>
  - [構造物と境界の水理則の解説](users_guide/hydraulics.md) — 本間の堰公式・カルバートの 3 レジーム・ポンプと分水・ダムの運転則・辺境界(自由流出・放射・区間流入)
  </details>
- [河道](users_guide/channel.md)(&list_channel)— 堤防・河道幅・河道マスクの作り方・断面形・破堤 <details><summary>解説(1 件)</summary>
  - [河道の解説](users_guide/channel_models.md) — 仮想壁面の天端と開口補正・サブグリッド幅の平面積率・断面形 σ の矩形換算水深・破堤の天端
  </details>
- [降雨流出](users_guide/runoff.md) — 雨の損失・土の中の流れ・地表流の組み方の選び方・最小入力・合わせる順番・一緒に使えない機能 <details><summary>解説(1 件)</summary>
  - [降雨流出のしくみとモデル](users_guide/runoff_guide.md) — 雨が川に出る道・気候と地質と土地利用による違い・集中型と分布型・「物理的」の意味・モデルの選び方(入門)
  </details>
- [降雨・気象](users_guide/forcing.md)(&list_precip / intercept / meteo / evap / snow)— 降水・遮断・気温と標高補正・蒸発散・積雪融雪 <details><summary>解説(1 件)</summary>
  - [降雨・気象のモデルの解説](users_guide/forcing_models.md) — 遮断モデル・気温と降水の標高補正・Hamon と Thornthwaite の可能蒸発散・雨雪の分離と度日法の融雪
  </details>
- [地下水](users_guide/gwflow.md)(&list_gwflow とモデル固有設定)— 浸透・側方流・風化基岩層・管路連続体層(下水道網・岩盤亀裂網)・揚水・凍土・河床交換・止水壁 <details><summary>解説(1 件)</summary>
  - [地下水モデルの解説](users_guide/gwflow_models.md) — バケツ・Green-Ampt・Boussinesq 側方流・風化基岩層・管路連続体層・揚水・凍土・河床交換能・薄い止水壁
  </details>
- [鉛直不飽和浸透(VZ)流出](users_guide/vz.md)(&list_vz / &list_vz_column / &list_vz_zone)— 山地斜面の降雨流出を共有参照柱の 1 次元 Richards 式で求める(谷 2023)
- [貯留関数法の区画流出](users_guide/sfm.md)(&list_sfm / &list_sfm_zone)— 区画ごとのタンク S = K·q^P で降雨流出を求める(木村 1961。VZ と併用可)
- [水田貯留と田んぼダム](users_guide/paddy.md)(&list_paddy)— 水田の貯留と落水口の装置則・面積率のタンクと区画の解像・取組率による流出の違い
- [土壌雨量指数](users_guide/swi.md)(&list_swi)— 土砂災害警戒の実務指標(気象庁3段タンク。専用ラン)
- [淡塩2層](users_guide/salt.md)(&list_salt)— 鋭利界面で表す塩水くさび・海水浸入・淡水レンズ・潮汐の伝わり方・止水壁 <details><summary>解説(1 件)</summary>
  - [淡塩2層モデルの解説](users_guide/salt_models.md) — 鋭利界面(Ghyben–Herzberg)・潮汐応答・河口の塩水くさび・地下の塩水と浮力・海側境界・地表と地下の交換
  </details>
- [土砂・地形変化](users_guide/geomorph.md)(&list_geomorph)— クリープ・掃流砂と蛇行・浮遊砂・斜面浸食・土石流・崩落・動く底層・沿岸漂砂・風化隆起・岩盤下刻・溶食 <details><summary>解説(9 件)</summary>
  - [土砂と地形変化の見取り図](users_guide/geomorph_guide.md) — 山から海までの現象・共通の 4 つの問い・現象から機能を選ぶ表・組み合わせ・信頼の限り・最初に動かす例(入門)
  - [川が運ぶ土砂と河床の変化](users_guide/river_sediment.md) — 掃流砂と浮遊砂とウォッシュロード・動き出す境目・運べる量・川底の上がり下がり・アーマー化(入門)
  - [砂州・蛇行と、河岸・堤防の崩れ](users_guide/river_banks.md) — 砂州のでき方・曲がりの流れ・河岸の崩れ・蛇行と網状・破堤と落堀(入門)
  - [斜面の崩壊と土石流](users_guide/debris_flow.md) — 雨で崩れるしくみ・土石流になる条件・濃さと速さ・止まる場所・ラハールや雪崩などの仲間(入門)
  - [海岸と河口の土砂](users_guide/coastal_sediment.md) — 波と流れの役割・沿岸漂砂・汀線の動き・浜の侵食と回復・デルタ・津波の砂(入門)
  - [斜面の侵食と長い時間の地形](users_guide/landscape.md) — 雨の侵食・クリープ・土の厚さ・谷の育ち方・川が岩を削るしくみ・崖と石灰岩(入門)
  - [土砂輸送と斜面・長期地形過程の解説](users_guide/sediment.md) — クリープ・掃流砂と混合粒径・沿岸漂砂・浮遊砂・斜面浸食・乾式侵食・崩落と崖錐・風化と隆起・溶食・岩盤下刻・MORFAC
  - [土石流・斜面崩壊・動く底層の解説](users_guide/massflow.md) — 単層混合体・抵抗則・侵食堆積則・発生条件と安全率・動く底層・曲率項・参考にした他モデル
  - [土砂・地形変化の適用例](users_guide/geomorph_applications.md) — 津波堆積物・河口デルタ・火山流動・ラハール・雪崩・砂防施設・天然ダムの組み方
  </details>
- [木の流出と倒伏](users_guide/vegloss.md)(&list_vegloss)— 林床の侵食・流れの力による樹木の流出と倒伏、抵抗の減り、流木への受け渡し
- [流木](users_guide/driftwood.md)(&list_driftwood)— 流木化(水理的流失・侵食連行)・輸送・堆積、構造物での捕捉と集積による堰上げ(ラスタ場の概算) <details><summary>解説(1 件)</summary>
  - [流木モデルの解説](users_guide/driftwood_models.md) — 3 台帳の移送則・喫水・面積基準と材積収支・実務値の出典・構造物での捕捉と集積の抵抗
  </details>
- [家屋破壊・瓦礫](users_guide/bldgdebris.md)(&list_bldgdebris)— 氾濫流・流木による木造家屋の破壊・瓦礫の輸送・堆積・空隙率への帰還(ラスタ場の概算) <details><summary>解説(1 件)</summary>
  - [家屋破壊・瓦礫モデルの解説](users_guide/bldgdebris_models.md) — 破壊の判定とレート・空隙率への帰還・材積収支・閾値の文献対応・水からの遅れ
  </details>
- [漂流物の行き先の確率](users_guide/drifters.md)(&list_drifters)— 流された船・車・コンテナの行き先の確率の地図・座礁・区域に着く確率 <details><summary>解説(1 件)</summary>
  - [漂流物の行き先の解説](users_guide/drift_prediction.md) — 行き先を確率で出す方法・広がりの目安・結果を左右する条件・多数回の計算の使い方
  </details>
- [氷河](users_guide/glacier.md)(&list_glacier)— 涵養・融解・氷体流動・底面滑動と氷河侵食・雪崩再配分
- [溶岩流](users_guide/lavaflow.md)(&list_lavaflow)— 噴火口からの湧き出し・Bingham 粘性流動・停止と固化(地形化)・冷えて止まる流れ(温度)
- [規定底面運動](users_guide/bedmotion.md)(&list_bedmotion)— 地盤変位の時刻歴で z を強制(断層津波の発生・沿岸の隆起沈降・解像堤防の破堤) <details><summary>解説(1 件)</summary>
  - [規定底面運動の解説](users_guide/bedmotion_models.md) — 変位の時間補間・断層変位場と初期水面・非静水圧との関係・再開と MPI の契約
  </details>
- [水質](users_guide/wq.md)(&list_wq)— 負荷投入・減衰・沈降・混合と分散・蒸発濃縮・Kd 二相分配・地下水経由・貯水池・洗い出し・下水噴出 <details><summary>解説(2 件)</summary>
  - [移流分散方程式と移流・拡散・分散](users_guide/advection_dispersion.md) — 移流・拡散・分散の違い・川に入った物質の混ざり方・係数の選び方・ピーク濃度の見積もり・数値拡散(入門)
  - [水質モデルの解説](users_guide/wq_models.md) — 一次減衰・沈降と Kd 二相分配・浸透同伴と地下輸送・蓄積と洗い出し・貯水池と下水噴出・混合と分散・蒸発濃縮と析出溶解
  </details>
- [計測](users_guide/record.md)(&list_record)— プローブ・フラックス測線・集計サマリ・分布データからの事後計測
- [用途集](users_guide/usecases.md) — 現象から使う章・例題と、用途ごとの設定の要点を引く(未対応の現象も明示)

**付録**
- [用語集](glossary.md) — 文書の言葉の短い説明・英語との対応・くわしいページ
- [全パラメータ索引](users_guide/params_index.md) — 全 953 パラメータの名前から章を引く
- [検証の一覧](validation.md) — 解析解・実験・現地の観測との比較(合う所・合わない所・比べていないもの)

---

## ENCflow の骨格

ENCflow は地表の水の流れを計算するモデルです。必要に応じて、降雨・
地下水・土砂などの計算を同じ格子上に追加できます。

いくつもの現象をどうつないで計算するか、結果をどう確かめているか、何ができないかは、
[ENCflow の全体像](users_guide/overview.md)(入門)が 1 つのページで説明します。ソースコードを読む人・過程を足す人には、
[プログラムの構造](users_guide/program_structure.md)(中級〜上級)があります。

## セルのつながり — 8 近傍と 4 近傍

ENCflow の格子では、1 つのセルが、辺で接する上下左右の 4 セルに加えて、
**角(頂点)だけで接する斜めの 4 セルとも、水をやり取りします**。辺で接する
4 セルを 4 近傍、斜めを加えた 8 セルを 8 近傍と呼びます。

多くの 2 次元モデルは、辺で接する 4 セルとしか水をやり取りしません。
そのため、格子に斜めの谷では、谷底のセルが角でしかつながらず、本当の地形には
ない窪地(疑似窪地)に水がたまって、流れが止まったり遅れたりします。非構造格子
でも、三角形のセルでは同じことが起きます。ENCflow の格子では、これが起きません。

文書に出てくる「8 近傍」「4 近傍」「8 連結」「4 連結」の意味と、このしくみ・
限界は、[8 近傍と 4 近傍](users_guide/connectivity.md)にまとめています。

## 機能の有効化 — fn_\* の原則

**必要な設定だけ書けば始められます。** 機能の設定で必須なのは
[地理情報](users_guide/geoinfo.md)（`fn_geoinfo`）だけです。それ以外は
書かなければ既定の動作になるか、その機能を使わない状態になります。
**`fn_XXX=""` を書き並べる必要はありません。**

初期条件や計算法を変えたいとき、降雨などの機能を追加したいときに、
その `fn_XXX` を `&list_sysparam` に書き足します。

- 設定を **同じファイル**に書くなら `fn_XXX="-"`
- **別ファイル**に書くなら `fn_XXX="ファイル名"`

`&list_XXX` に設定を書いても、対応する `fn_XXX` がなければ読まれません（`&list_geoinfo` を除く）。
`fn_XXX` の行がないときは、起動時に `WARNING: … &list_XXX … is not read, because fn_XXX is not written …` の
1 行で知らせて、その設定を使わずに計算を続けます。設定を残したまま機能を切るときは、`fn_XXX=""` と書いておけば、
この行は出ません。

![最小限の設定で始め、必要な機能を追加する](figs/config_structure.svg)

*左は平坦な地形で始める最小例。右は降雨を追加する例。使わない機能の設定は書かなくてよい。*

**指定しないときの動作**

| 設定 | 書かなかった場合 |
|---|---|
| [地理情報](users_guide/geoinfo.md) `fn_geoinfo` | 同じファイルの `&list_geoinfo` を読む（地理情報の準備は必須） |
| [初期条件](users_guide/initial.md) `fn_initial` | 乾いた状態から開始 |
| [浅水流計算](users_guide/swflow.md) `fn_enc` | 既定の計算法で水の流れを計算 |
| [境界条件](users_guide/boundary.md) `fn_boundary` | 計算領域の4辺は不透過（水を通さない壁） |

これ以外の下表の追加機能は、`fn_XXX` を書かなければ有効になりません。

**追加できる機能の一覧**

| 機能 | 設定ファイルの指定 | namelist グループ |
|---|---|---|
| [ネスティング](users_guide/nest.md) | `fn_nest` | &list_nest |
| [潮位・海面](users_guide/tide.md) | `fn_tide` | &list_tide |
| [沿岸の波浪場](users_guide/wavefield.md) | `fn_wavefield` | &list_wavefield |
| [波浪による沿岸漂砂](users_guide/geomorph.md#波浪による沿岸漂砂fn_wave) | `fn_wave` | &list_wave(fn_geomorph の f_fluvial=1 が必須) |
| [内部水理構造物](users_guide/structure.md) | `fn_structure` | &list_struct_pump / culvert / diversion / dam |
| [ため池](users_guide/geoinfo.md#ため池) | 地理情報の `fn_rscap` | &list_geoinfo |
| [樹木・樹林の抵抗](users_guide/geoinfo.md#樹木樹林の抵抗) | 地理情報の `fn_vegdrag1` | &list_geoinfo |
| [河道](users_guide/channel.md) | `fn_channel` | &list_channel(+ breach) |
| [降水](users_guide/forcing.md#降水list_precip) | `fn_precip` | &list_precip |
| [降雨遮断](users_guide/forcing.md#降雨遮断list_intercept) | `fn_intercept` | &list_intercept(+ モデル固有) |
| [気象強制場](users_guide/forcing.md#気象強制場list_meteo) | `fn_meteo` | &list_meteo |
| [蒸発散](users_guide/forcing.md#蒸発散list_evap) | `fn_evap` | &list_evap |
| [積雪・融雪](users_guide/forcing.md#積雪融雪list_snow) | `fn_snow` | &list_snow |
| [氷河](users_guide/glacier.md) | `fn_glacier` | &list_glacier |
| [溶岩流](users_guide/lavaflow.md) | `fn_lavaflow` | &list_lavaflow |
| [規定底面運動](users_guide/bedmotion.md) | `fn_bedmotion` | &list_bedmotion |
| [地下水](users_guide/gwflow.md) | `fn_gwflow` | &list_gwflow(+ モデル固有) |
| [淡塩2層](users_guide/salt.md) | `fn_salt` | &list_salt |
| [土砂・地形変化](users_guide/geomorph.md) | `fn_geomorph` | &list_geomorph |
| [木の流出と倒伏](users_guide/vegloss.md) | `fn_vegloss` | &list_vegloss(地理情報の `fn_vegdrag1` が必須) |
| [流木](users_guide/driftwood.md) | `fn_driftwood` | &list_driftwood |
| [家屋破壊・瓦礫](users_guide/bldgdebris.md) | `fn_bldgdebris` | &list_bldgdebris |
| [漂流物の行き先の確率](users_guide/drifters.md) | `fn_drifters` | &list_drifters |
| [水質](users_guide/wq.md) | `fn_wq` | &list_wq |
| [土壌雨量指数](users_guide/swi.md) | `fn_swi` | &list_swi |
| [鉛直不飽和浸透流出](users_guide/vz.md) | `fn_vz` | &list_vz(+ &list_vz_column / &list_vz_zone) |
| [貯留関数法の区画流出](users_guide/sfm.md) | `fn_sfm` | &list_sfm(+ &list_sfm_zone) |
| [水田貯留と田んぼダム](users_guide/paddy.md) | `fn_paddy` | &list_paddy |
| [計測](users_guide/record.md) | `fn_record` | &list_record |

書き方に迷ったら、[動く設定例（test/wave）](../test/wave/) や
[全設定の記述例](../examples/List_samples/list_sysparam.txt) を参考にしてください。

## パラメータファイルの読み方

パラメータファイルは Fortran の **namelist 形式**のテキストです。

```
&list_sysparam            ! グループの開始
  dt = 0.01               ! 「名前 = 値」を並べる。! 以降はコメント
  tt = 8.0
  fn_geoinfo = "-"        ! 文字列は引用符で囲む
/                         ! グループの終了
```

- 書く順序は自由で、書かなかったパラメータは既定値になります。
- 配列は `prval(:,1) = 0, 15` のように添字を付けて行ごとに書けます。
- **存在しない(綴りを間違えた)パラメータ名はエラーで停止します**。
  バージョン更新でパラメータが改名された場合も同じ仕組みで検出され、
  エラーメッセージが移行先を案内します。
- **グループの書き間違いも、計算を始める前に、間違えた行を示して停止
  します**。名前の綴り違い、終わりの `/` の書き忘れ、グループの外に書いた
  設定などです([書き間違いを知らせる表示](#書き間違いを知らせる表示))。
- 説明やメモは、`!` の後ろに書きます。グループの外の文は読まれないので、
  `!` がなくても構いませんが、`名前 = 値` の形の文は、書く場所を間違えた
  設定とみなして停止します。
- 文字列の引用符は、同じ行の中で閉じます。
- ファイルの最後に改行がなくても、最後のグループまで読みます。
- エラーメッセージ・実行時表示は英語です(世界中の利用者が検索・質問
  できることを優先しています。日本語の解説はドキュメントが担います)。

### 書き間違いを知らせる表示

設定ファイルに次の書き間違いがあると、計算を始める前に
`ERROR: list_sysparam: line 12 of param.txt: …` のような 1 行を表示して
停止します。`line 12` が行の番号、`param.txt` がファイルの名前です。

| 表示の一部 | 間違いと直しかた |
|---|---|
| `there is no group named &list_…` | グループの名前の綴り違い。近い名前があれば、`did you mean` の後ろに出る |
| `… has no / at its end` | 終わりの `/` がない。`full-width character` と続けば、`/` が全角になっている |
| `the quotation mark is not closed` | 引用符が、同じ行の中で閉じていない |
| `a / outside quotation marks ends the group …` | 引用符の外の `/` は、グループを終わらせる。`1/10` は `0.1` と書き、ファイル名と日付は引用符で囲み、単位(`m3/s`)は `!` の後ろに書く |
| `… is outside the groups and is not read` | 設定が、グループの終わりの `/` より後ろにある。または、グループの始まりの `&` がないか、全角の `＆` になっている。メモなら `!` を付ける |
| `put only one & …`<br>`put a half-width space or a line break …` | `&` を 2 つ書いた。または、グループの名前の直後に、全角の空白などの余分な文字がある |
| `… is written twice …` | 同じ名前のグループが 2 つある。読まれるのは 1 つ目だけなので、1 つにまとめる |
| `Cannot match namelist object name …`<br>`Equal sign must follow …`<br>`Bad …` | グループの中の書き間違い。後ろに出る語の近くに、変数の名前の綴り違い、`=` や引用符の抜け、`!` のないメモ、全角の文字、多すぎる値がないかを見る(この 3 つは gfortran の文で、コンパイラによって違う) |
| `End of file` | `ERROR:` の後ろに出る名前のグループが、ファイルにない |

見つけられるのは、書きかたの間違いだけです。**次のものは知らせません**。

- 値の間違い(単位・桁・場所)。計算してから、
  [出力の Z0000 や水量](users_guide/io.md)を見て確かめます。
- `fn_XXX` が別のファイルを指しているときに、もとのファイルに残した
  `&list_XXX`。選んだモデルが使わないグループ。
- `&list_precip_1` のように、名前の後ろに `_` と番号を付けたグループ。
  使わない設定の控えとして残しておけます。

### 既定値の根拠の読み方

各章の解説ページ(解説ページがない章は章ページ)に
「**パラメータと既定値の根拠**」の節があり、表の「根拠」欄は次の分類語で
始まります。既定値をそのまま使ってよいか、校正すべきかの判断に使って
ください。文献値には脚注で出典を添え、各ページ末尾の「参考文献」に
書誌を置いています。

| 分類 | 意味 | 扱い |
|---|---|---|
| **文献値** | 文献・他モデルの値(脚注で出典) | そのまま使える。対象が文献の条件と違えば出典の表で置き換える |
| **慣用値** | 実務・教科書で広く使われる標準値(特定の出典に依らない) | そのまま使える。実測があれば置き換える |
| **検証ケース** | 本モデルの test / examples で選んだ値(リンク) | 数値的な性質の選択。通常は変えない |
| **導出** | 他のパラメータや理論から導かれる値(式を示す) | 元の量を変えれば追随する |
| **方式** | モデルの選択肢(フラグ)。推奨の方式を既定にしたもの | 章の「パターン別の推奨値」で用途に合う方式を選ぶ |
| **経験値** | 根拠が弱い、開発時の置き値 | 校正前提。感度を確認する |
| **校正量** | 普遍値がなく対象ごとに校正する量 | 既定は出発点にすぎない |
| **数値設定** | 安定化・正則化・反復上限など数値計算上の設定 | 物理的意味はない。通常変更不要 |
| **与件** | 利用者が対象に合わせて与える量(既定は 0 や「なし」) | 必ず与える |
| **互換** | 従来の挙動を保つための既定 | 新規の計算では推奨値を見る |

既定値を見直すときの調べ方(土性から透水係数を引く表、土地利用から
粗度を引く表、など)は、各節の表の直後に「既定値を見直すときの手がかり」
として置いています。

以前の版で回した結果と比べるときは、各章の解説ページ(解説ページがない章は
章ページ)の終わり(参考文献の前)の「**結果が変わった変更(以前の版と比べるとき)**」
の表を見てください。結果を変えた不具合の修正・既定の変更・式の変更を、日付・
結果への影響・開発記録の節とともに新しい順に挙げ、既定の変更には以前の結果を
再現する設定を添えています(結果が変わった変更のない章には、この表はありません)。
本文は今の版の挙動だけを現在形で書いています。

## 実行の流れ

```bash
./encflow param.txt
```

パラメータファイルを1つ与えて実行します。実行ファイルは計算したい
ディレクトリに `bin/encflow` へのリンクを張る(またはコピーする)
だけで、どこでも動きます
([インストールガイド 3.4 節](install.md#34-自分の計算はどこで実行してもよい))。

画面の最初の行は、**いまいる場所**(プログラムを起動したディレクトリ)です。

```text
main: working directory: /home/taro/ENCflow/work/valley
reading list_sysparam in param.txt
```

パラメータファイルの名前と、その中に書いた入力データ・結果の置き場所
(`dir_data`・`dir_result` など)は、`/` で始まらないかぎり、この場所から
たどります。`cannot open …` で止まったら、まずこの行を見て、思った場所に
いるかを確かめてください。場所にはユーザー名が入ることがあるので、画面を
人に見せるときは気を付けてください(ログ `Log.txt` には書きません)。

続いて、設定の読み込み状況と、時刻・保存量 S・ルンゲクッタ適用率・
クーラン数などの監視列が表示されます(列の読み方は
[チュートリアル Step 1](../tutorials/wave/README.md#実行)、
列の選択は f_disp_\* — [入出力の章](users_guide/io.md) 参照)。

結果は出力ディレクトリ(既定 `result/`)に、分布ファイル
(`H0001.txt` など)・計算ログ `Log.txt`・使用パラメータの控えとして
書き出されます。ファイル名の体系と形式は
[入出力の章](users_guide/io.md) にまとめてあります。

計算を途中で終わらせて、そこまでの結果を使いたいときは、別の端末で
`touch result/stop.txt` と打ちます。計算は約 1 秒で切り上がり、最大値の分布
(`H9999.txt` など)まで書いて終わります。打つ文は、計算の始めの画面にも出ます
([計算を途中で切り上げる](users_guide/io.md#計算を途中で切り上げる))。
`Ctrl+C`(`Ctrl` キーを押しながら `C`)でも止まりますが、そのときに残るのは、
止める直前までの分布と記録だけです。最大値の分布は残りません
([計算を途中で止めたとき](users_guide/io.md#計算を途中で止めたとき))。

計算が途中で止まるときは、原因を特定したうえで**明示的にエラー停止**
します(黙って不正な値のまま進めることはしません)。メッセージには
原因のパラメータ名・ファイル名が含まれるので、まずそれを確認して
ください。

## ユーザールーチン

地形や初期条件を数式・コードで与えたいとき(理想化実験・ベンチマーク)
のために、名前で呼び出すユーザールーチンの仕組みがあります。

```
&list_initial
  f_user_routine = "wave_hump"   ! 登録済みルーチンの識別名
/
```

登録済みの識別名は `src/user_geoinfo.f90`(地形)・
`src/user_initial.f90`(初期条件)の冒頭に一覧があります。自作する
ときは各ファイル末尾の `template` を複製し、識別名を登録して
リビルドします。手順・使える変数・**添字の契約**(配列は領域マスクの
窓の範囲だけ確保されるので、ループは `lbound`/`ubound` で回す)は
[ユーザールーチンの作り方](users_guide/user_routines.md) に丁寧に
まとめています。実データを使う通常の計算では使いません。

## やりたいことから引く

よく使う組み合わせだけの短い表です。現象名のリンクの先は[用途集](users_guide/usecases.md)の設定の要点と注意で、
用途集には分野ごとの全一覧(例題と、未対応の現象を含む)があります。土砂・地形変化は現象の種類が多いので、
[見取り図](users_guide/geomorph_guide.md)で、しくみの説明と一緒に機能を選べます。

| やりたいこと | 使う章 |
|---|---|
| [降雨流出(洪水流出解析)](users_guide/usecases.md#uc-runoff) | [降雨流出](users_guide/runoff.md)+[降雨・気象](users_guide/forcing.md)+[地下水](users_guide/gwflow.md) |
| [河川洪水の氾濫(外水)](users_guide/usecases.md#uc-river-flood) | [地理情報](users_guide/geoinfo.md)+[境界条件](users_guide/boundary.md)(+[河道](users_guide/channel.md)・[構造物](users_guide/structure.md)) |
| [河川堤防の破堤氾濫](users_guide/usecases.md#uc-levee-breach) | [河道](users_guide/channel.md)、または[規定底面運動](users_guide/bedmotion.md) |
| [下水道の排水・噴出を含む内水氾濫](users_guide/usecases.md#uc-sewer) | [地下水](users_guide/gwflow.md) |
| [高潮・津波の遡上](users_guide/usecases.md#uc-surge-runup) | [潮位・海面](users_guide/tide.md) |
| [断層による津波と沿岸の隆起・沈降](users_guide/usecases.md#uc-fault-tsunami) | [規定底面運動](users_guide/bedmotion.md)+[境界条件](users_guide/boundary.md) |
| [海岸の波高・波向の分布](users_guide/usecases.md#uc-waves) | [沿岸の波浪場](users_guide/wavefield.md) |
| [洪水・高潮・高波が重なる河口](users_guide/usecases.md#uc-estuary-compound) | [境界条件](users_guide/boundary.md)+[沿岸の波浪場](users_guide/wavefield.md) |
| [帯水層への海水浸入・後退](users_guide/usecases.md#uc-intrusion) | [淡塩2層](users_guide/salt.md)+[地下水](users_guide/gwflow.md) |
| [汚濁負荷の流出・ファーストフラッシュ](users_guide/usecases.md#uc-first-flush) | [水質](users_guide/wq.md) |
| [降雨による斜面崩壊 → 土石流 → 氾濫](users_guide/usecases.md#uc-landslide-debris) | [土砂・地形変化](users_guide/geomorph.md)+[地下水](users_guide/gwflow.md) |
| [流木を伴う洪水・土石流](users_guide/usecases.md#uc-driftwood) | [流木](users_guide/driftwood.md)(+[土砂・地形変化](users_guide/geomorph.md)) |
| [河床変動・河口砂州のフラッシュ](users_guide/usecases.md#uc-river-bed) | [土砂・地形変化](users_guide/geomorph.md)(+[潮位・海面](users_guide/tide.md)) |
| [溶岩流の到達範囲・溶岩原](users_guide/usecases.md#uc-lava) | [溶岩流](users_guide/lavaflow.md) |
| [融雪出水・融雪と降雨](users_guide/usecases.md#uc-snowmelt) | [降雨・気象](users_guide/forcing.md) |
| 観測点との比較・流量測線 | [計測](users_guide/record.md) |
| 長時間計算の分割・シナリオ分岐 | [中断と再開](users_guide/restart.md) |
| GIS データ(GeoTIFF 等)の入出力 | [座標系](users_guide/coordinates.md)+[入出力](users_guide/io.md) |
| 大規模計算・クラスタ実行 | [並列実行](users_guide/parallel.md) |
| Python から計算を操作する・他のモデルと結合する | [外部連携(BMI)](../bmi/README.md) |
