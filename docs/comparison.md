# 他シミュレーションソフトウェアとの比較 (comparison.md)

2026-08-10 時点の調査に、その後の追加と更新を重ねている(出典と確認日は §4)。ENCflow 側の機能は
現況による(機能の一覧は [README](../README.ja.md) と[ユーザーガイド](users_guide.md))。
ライセンス・配布形態は変わりうるので、引用時は各公式サイトで再確認すること。

**目次**

1. [提供形態の比較](#1-提供形態の比較)
2. [プロセスカバレッジの比較(ENCflow 現況との対比)](#2-プロセスカバレッジの比較encflow-現況との対比)
3. [ポジショニング所見](#3-ポジショニング所見)
4. [出典と補足](#4-出典と補足)

## 1. 提供形態の比較

| モデル | 開発元 | 費用 | コード | 備考 |
|---|---|---|---|---|
| **ENCflow** | (本プロジェクト) | 無償 | 全公開 | 基本方針は policy.md。AI エージェント向け整備を同梱(§3)。CSDMS BMI 2.0 対応 |
| RRI | ICHARM/土研 | 無償 | 公開(独自条件) | 著作権表示義務・商用は許可制。iRIC 版ソルバも公開 |
| RSR(RRI on iRIC のオプション) | ICHARM/土研 | 無償 | 公開(RRI と同じ独自条件) | 流域の土砂流出モデル。RRI の水理量で、崩壊・土石流・斜面侵食による土砂・流木の供給と河道の輸送を解く |
| iRIC (Nays2DFlood・Nays2DH 等) | iRIC 団体 | 無償 | 主要ソルバ公開 | GUI+ソルバ群の基盤 |
| Morpho2DH | 竹林(京大防災研)/iRIC | 無償 | 非公開(iRIC 経由配布) | Morpho2D(平面2次元河床変動)+土石流・泥流。砂防堰堤等の構造物考慮 |
| HEC-RAS 2D | 米陸軍 USACE | 無償 | 非公開 | 実務標準の一つ。流域水文は HEC-HMS が分担 |
| LISFLOOD-FP 8 | Bristol 大 | 無償 | 公開(GPL) | サブグリッド河道・GPU |
| CAESAR-Lisflood | 英大学系 | 無償 | 公開(GPL) | LISFLOOD-FP 水理+地形進化(時間〜千年) |
| SFINCS | Deltares | 無償 | 公開(GPLv3。Fortran) | 複合洪水(高潮・波・降雨・河川)向けの簡約浅水モデル。局所慣性方程式+サブグリッド地形+四分木格子、GPU |
| TELEMAC-2D (+GAIA) | EDF 主導 | 無償 | 公開(GPLv3) | 非構造 FE/FV。土砂は GAIA。流域水文なし |
| Delft3D FM | Deltares | カーネル無償 | カーネル公開(GPLv3) | GUI は無償配布だがライセンス管理あり。土砂 MOR・水質 WAQ を含む |
| Delft3D 4(FLOW・WAVE ほか) | Deltares | カーネル無償 | カーネル公開(2011 年から。GPLv3) | 曲線直交の構造格子の系統で、後継が Delft3D FM。WAVE の計算部は SWAN。GUI は別途入手 |
| MIKE 21 / MIKE SHE | DHI | 有償 | 非公開 | 統合水文(SHE)は積雪含め最も網羅的。水質は ECO Lab |
| TUFLOW | BMT | 有償 | 非公開 | 無償デモは 10 万セル・10 分制限 |
| Iber | UPC/GEAMA 等 | 無償 | 非公開(EULA・再配布禁止) | 水質・生息場・流木(IberWood)・GPU 版 |
| BASEMENT | ETH Zürich | 無償(商用可) | 非公開(バイナリ配布) | 河床変動に強い |
| GSSHA | USACE ERDC | 無償 | 公開 | 分布型水文+2D 地表流+地下水+積雪 |
| SHETRAN | Newcastle 大 | 無償 | 公開(GitHub) | 物理ベース 3D 地下水+積雪 |
| ParFlow | CSM・LLNL・Bonn 大等 | 無償 | 公開(LGPL) | 3D 変飽和地下水(Richards)+地表流+陸面過程(CLM)の統合水文。MPI・GPU。依存多数 |
| r.avaflow | Mergili & Pudasaini | 無償 | 公開(GRASS GIS モジュール) | 多相質量流(土石流・雪崩・ラハール・GLOF)。質量流どうしの連鎖に対応(v4, 2025) |
| OpenLISEM(Hazard 版) | Jetten・Bout 等(トゥエンテ大 ITC) | 無償 | 公開(GitHub) | 分布型の降雨流出・土壌侵食に、二相流の土石流と斜面崩壊・連行を統合。降雨から堆積まで一続きに解く数少ない例 |
| FLO-2D | FLO-2D Software | 有償 | 非公開 | rain-on-grid の流出+泥流(O'Brien の二次式)の実務標準。泥流の濃度は入力で与え、侵食では増えない |
| LaharFlow | Woodhouse 等(Bristol 大) | 無償(Web 版) | 非公開 | ラハール専用の浅水層モデル。侵食・堆積による bulking/dilution を解く。源流束を与える |
| Kanako-2D / Kanako-LS | 中谷・里深・水山(砂防) | 無償 | 非公開 | 高橋系の侵食・堆積付き土石流(1D-2D)。砂防実務。上流端の土石流ハイドログラフが入力 |
| RAMMS(AVALANCHE / DEBRISFLOW) | WSL/SLF → RAMMS AG | 有償 | 非公開 | Voellmy 等価流体+曲率項+せん断応力型連行。雪崩・土石流の実務標準。ブロック放出かハイドログラフで発生 |
| Titan2D | バッファロー大 | 無償 | 公開 | Savage–Hutter 型粒状流(AMR)と Pitman–Le 二相。不確実性評価に実績。発生はパイル・流量源 |
| CSDMS(Landlab・pymt) | 米 NSF/コロラド大 | 無償 | 公開 | 単一モデルではなくコミュニティ基盤: 200+ モデルの登録庫と BMI 結合枠組み(§3 参照) |
| ANUGA | ANU/GA | 無償 | 公開 | Python の SWE。氾濫・津波 |
| GeoClaw | Clawpack 団体 | 無償 | 公開(BSD) | 津波の発生〜伝播〜遡上(AMR)。時間依存の海底変形 dtopo、Boussinesq 版あり |
| COMCOT | Cornell 大(Liu)ほか | 無償 | 開発者経由配布 | 津波の発生〜遡上(ネスト格子)。Okada 変形・時間依存変形 |
| JAGURS | JAMSTEC・馬場ほか | 無償 | 公開(GitHub) | 津波(分散・地球の弾性応答)。並列。時間依存の海底変形 |
| TUNAMI | 東北大 | 無償 | 開発者経由配布 | 津波の伝播・遡上の標準コードの一つ。初期水位方式 |
| MOST(ComMIT) | NOAA PMEL(NCTR) | 無償 | 条件付き配布(ComMIT 経由。無許可の再配布は不可) | 米国の津波予報の現業モデル。A/B/C の 3 段の入れ子格子(一方向) |
| SWASH | TU Delft | 無償 | 公開(GPL) | 多層非静水圧の波浪・津波・沿岸 |
| FUNWAVE-TVD | Delaware 大 | 無償 | 公開(GitHub) | Boussinesq 型波浪(ソリトン分裂・砕波) |
| NHWAVE | Delaware 大 | 無償 | 公開(GitHub) | σ座標の 3D 非静水圧。地滑り津波の発生に実績 |
| NEOWAVE | Hawaii 大 | — | 非公開 | 1 層非静水圧の津波モデル(ENCflow と同じ 1 層近似) |
| XBeach | Deltares・IHE Delft・TU Delft ほか | 無償 | 公開(CSDMS の登録では LGPL) | 嵐による砂浜・砂丘・砂州島の変形。定常・サーフビート・非静水圧の 3 モードで波・流れ・漂砂・地形を解く |
| SWAN | TU Delft | 無償 | 公開(GPL) | 第 3 世代のスペクトル波浪モデル。Delft3D-WAVE の計算部で、ADCIRC とも密結合する |
| HISWA | TU Delft | — | 未確認 | 定常・浅海の短峰波の波浪推算モデル(流れのある場を含む)。現在の配布は確認できず |
| SnapWave | Roelvink ら(IHE Delft・Deltares) | 無償 | 公開(GitHub。ライセンス未確認) | 定常・陰解法の高速な波浪変形(屈折・浅水変形・砕波)。SFINCS と結合し、XBeach の定常解法でも使われる |
| CMS(CMS-Flow・CMS-Wave) | USACE ERDC(CHL) | 無償 | 公開(ERDC 独自の許諾) | 入り江・航路向けの沿岸モデル。CMS-Flow(流れ・土砂・地形変化)と CMS-Wave(スペクトル波浪変形) |
| ADCIRC | UNC・Notre Dame 大ほか | 無償 | 公開(LGPLv3。GitHub) | 非構造三角格子・有限要素法の 2D/3D 循環モデル。米国の高潮評価で広く使われ、SWAN と密結合 |
| VolcFlow | Clermont-Ferrand 大(Kelfoun) | 無償 | 開発者経由配布 | 火山質量流(岩屑なだれ・火砕流・溶岩)。二層版で地滑り津波 |
| SOBEK | Deltares | 有償 | 非公開 | 1D-2D 水理+構造物(Delft3D FM Suite へ統合) |
| SWMM | 米 EPA | 無償 | 公開(パブリックドメイン) | 都市排水の管路網(1D)。2D 地表との結合は各社製品が担う |
| InfoWorks ICM / xpswmm | Autodesk(旧 Innovyze) | 有償 | 非公開 | 管路網+2D 地表の dual drainage の実務標準 |
| MODFLOW(+SWI2 / SEAWAT) | USGS | 無償 | 公開 | 3D 地下水の標準。SWI2 で鋭利界面、SEAWAT で変密度 |
| SUTRA | USGS | 無償 | 公開 | 変密度・変飽和の地下水流動・輸送 |
| FEFLOW | DHI | 有償 | 非公開 | 3D 地下水・熱・物質輸送(変密度) |
| HYDRUS-1D | Šimůnek ら・PC-Progress | 無償 | 一部公開(2009 年版の計算部のみ) | 鉛直 1 次元の変飽和の水分(Richards)・溶質・熱の輸送。パブリックドメイン。2D/3D 版は有償 |
| SaltMod / SahysMod | ILRI(Oosterbaan ほか) | 無償 | 非公開(フリーウェア。配布は waterlog.info) | 灌漑農地の水・塩収支を季節単位で数十年追う(地表の流れは解かない)。SahysMod は空間版 |
| MOLASSES / Q-LavHA | USF / VUB | 無償 | 公開 | 溶岩流のセルオートマトン・確率論系 |
| MAGFLOW / LavaSIM | INGV / 日本(日高ほか) | — | 非公開(要確認) | 温度結合の溶岩流モデル |
| LAHARZ | USGS | 無償 | 公開 | ラハールの到達範囲の経験則(GIS) |
| Badlands / FastScape | Sydney 大 / GFZ | 無償 | 公開 | プロセス則の景観発達モデル(Landlab は CSDMS の行) |
| DeltaRCM(pyDeltaRCM) | Liang ら / Moodie ら(Python 版) | 無償 | 公開(pyDeltaRCM は MIT) | 簡約の河口デルタモデル。水と土砂の小包を重み付きのランダムウォークで運ぶ |
| CEM | Ashton(WHOI)・Murray(Duke 大) | 無償 | 公開(CSDMS。MIT) | 一線汀線モデル。高角度の波による汀線の不安定(砂嘴・カスプ・岬)を解く |
| PISM / Elmer/Ice / OGGM | UAF・PIK / CSC / Innsbruck 大ほか | 無償 | 公開 | 氷床・氷河力学の専用モデル |
| ROMS(ROMS-AGRIF → CROCO) | Rutgers 大・UCLA / IRD ほか(CROCO) | 無償 | 公開(MIT/X 型。入れ子部は CeCILL-C) | 地形に沿う座標の 3 次元海洋循環モデル。AGRIF の二方向の入れ子を CROCO が継承 |
| WRF | NCAR・NOAA ほか | 無償 | 公開(パブリックドメイン。GitHub) | 研究・現業予報のメソ気象モデル。一方向・二方向の入れ子 |

表の出典と確認日、代表的な文献、表から外した補足は[末尾の §4](#4-出典と補足)にまとめた。配布形態の一部は
一般的な知識や二次情報によるので、引用する前に各公式サイトで確かめること。

## 2. プロセスカバレッジの比較(ENCflow 現況との対比)

| プロセス | ENCflow | 同等以上を持つ代表 | 備考 |
|---|---|---|---|
| [2D 浅水(力学波)](users_guide/swflow.md) | ○ 八近傍連結コロケート格子(ENC 格子)・適応 RK・運動量保存形の移流 | TELEMAC, Delft3D, HEC-RAS, TUFLOW, Iber, BASEMENT | ENC 格子は独自(Tada, 2026, doi:10.3178/hrl.25-00052)。移流の[設計・検証](advection_design.md)は未公表 |
| [高潮・津波の遡上(沿岸氾濫)](users_guide/tide.md) | ○ 海域セル(水位を強制)+潮位・水位の時系列+乾湿処理。沖側は f_htype=2 の「解く海」で解ける | TELEMAC, Delft3D, ANUGA, GeoClaw, SFINCS(複合洪水に特化) | 沖側の発生・伝播は外部から水位で受ける(発生から解くなら断層津波の行)。高潮・河川・豪雨の複合災害を単一モデルで扱える |
| [地滑り津波(陸上崩壊の水域突入・海底地滑り)](users_guide/geomorph.md#動く底層地滑り津波f_bedslide) | △ 動く底層(慣性なし Voellmy・移動海底方式) | GeoClaw+地滑り源, VolcFlow, NHWAVE, r.avaflow | 発生→流下→造波→伝播→遡上を 1 方程式の底層で単一時間発展に収める。慣性は対象外の概算。近地の分散性は非静水圧補正で |
| [断層津波の発生(海底変位の時刻歴)](users_guide/bedmotion.md) | ○ 規定底面運動(変位の時刻歴を増分で z へ。前処理 utils/fault2disp) | GeoClaw, COMCOT, JAGURS, TUNAMI | 時間依存の変形を増分で与えるため、地震誘発の海底地滑りと同一ランに置ける。短い変位の Kajiura 効果は非静水圧補正で |
| [非静水圧・分散波(ソリトン分裂・波状段波・孤立波)](users_guide/nonhydrostatic.md) | △ 1 層非静水圧補正(射影法。活性集合・砕波スイッチ) | SWASH, NEOWAVE, FUNWAVE, GeoClaw-Bouss | 専用モデルの精度は競わず、分散性が本質の区間だけ補正する(無効時はゼロ追加)。線形波・孤立波は 1 層理論に 1% 以内 |
| [サブグリッド河道(σ断面・幅)](users_guide/channel.md) | ○ | LISFLOOD-FP, HEC-RAS(1D-2D), SFINCS(サブグリッド地形。河道に限らない) | 1 セル 1 水位+σ(h) は独自色 |
| [構造物(破堤・ポンプ・カルバート・樋門・分水・ダム操作)](users_guide/structure.md) | ○ | HEC-RAS, TUFLOW, MIKE, SOBEK(SFINCS は薄い壁・堰・排水ポンプ・カルバートまで) | 無償・公開勢では手薄な領域 |
| [樹木・樹林の抵抗(水害防備林・河道内樹林・海岸林)](users_guide/geoinfo.md#樹木樹林の抵抗) | ○ 層ごとの C_D·a(3 層まで)。水没時は Baptist の式か樹高までの抗力 | Delft3D(trachytope), Nays2DH(樹木の抗力) | Delft3D と同じ水没の式を、家屋群と独立の層で与える。林分の諸元から値を作る手引き付き。倒伏・折損・流木化はない |
| [降雨流出・遮断・蒸発散](users_guide/forcing.md) | ○ 樹冠・Hamon/Thornthwaite・減率 | RRI, GSSHA, MIKE SHE, SHETRAN | 水理特化勢は持たない(SFINCS は rain-on-grid+浸透(定数・CN・Green-Ampt・Horton)まで。遮断・蒸発散・地下水はない) |
| [地下水](users_guide/gwflow.md) | ○ 2 層(土層+風化基岩層)+井戸揚水+河床交換能(MODFLOW RIV 相当の上限形・半透水性の河岸の漏水係数形) | MIKE SHE, SHETRAN, GSSHA, ParFlow | 平面 2 次元で 2 層は少数派。河川との交換は河道マスクのセルで表す。河岸貯留を Cooper & Rorabaugh・Hall & Moench の解で検定 |
| [鉛直不飽和浸透(Richards)](users_guide/vz.md) | △ 少数の共有参照柱で 1 次元 Richards(小杉式)を解き、区画の土層厚で読み出す(谷 2023) | HYDRUS-1D(鉛直 1 次元の専用), MIKE SHE, SHETRAN, ParFlow | セルごとの鉛直格子は持たない(状態は柱数×層数)。出口へ直接排水し、側方の遅れは解かない。地下水(2 層)と同じ場所では併用不可 |
| [集中型の降雨流出(貯留関数法)](users_guide/sfm.md) | △ 区画ごとのタンク S = K·q^P(木村 1961 の基本形)の流出を出口へ直接移す | 貯留関数法の実務の流出計算(河川計画の洪水流出), HEC-HMS(集中型の各種流出モデル) | 2 価の貯留関数は未実装。K・P は流域ごとの校正量。山地を集中型で、河道と氾濫原を 2D 浅水流で、同じ時間発展で解ける |
| [海水浸入・淡塩2層](users_guide/salt.md) | △ 鋭利界面(SWI2 同型)+地表塩水層+構造物による塩水の転送+塩水の体積の台帳 | MODFLOW+SWI2/SEAWAT, SUTRA, FEFLOW | 変密度輸送は専用領域で、塩水は体積だけを追う。遡上した塩水くさびの帯水層への浸入や津波浸水後の海水の行方を、地表と同じ計算で追う |
| [都市排水・管路網](users_guide/gwflow.md#管路連続体層f_gwconduit1list_gwflow_conduit) | △ 管路連続体層(等価被圧連続体・8 方向通水・サーチャージ) | SWMM+2D 結合(TUFLOW, InfoWorks ICM, xpswmm) | 世界標準は地表 2D と管路 1D 網の結合。網を連続体化する独自路線で、制御構造物・幹線支配系は網モデルに譲る |
| [地下空間の浸水(地下街・地下鉄駅・地下駐車場)](users_guide/structure.md#複数の階をつなぐ地下街地下駐車場) | △ 各階を 1 枚の格子に並べ、階段・斜路の入口を堰でつなぐ。満ちた階への流入は開度ルールで止める | 研究の解析(各階を段落ち式でつなぐ高橋ら 1990・戸田ら 2004、ポンドモデルの井上ら 2002) | 川・下水道・構造物の氾濫と同じ計算の中で地下の各階を解き、階段ごとの流量を台帳に出す。満ちた階の中の圧力流は表さない |
| [土砂・地形変化(掃流・浮遊・崩壊・土石流)](users_guide/geomorph.md) | ○ MORFAC 付き。崖の崩落と崖錐(f_rockfall)も | GAIA, Delft3D-MOR, BASEMENT, CAESAR-Lisflood, Morpho2DH, RSR | 土石流を流域水文・洪水と同居させる点が異なる(RSR も流域水文と同居させるが、河道は合流点間の区間平均で扱う) |
| [河口デルタの形成(砂州の分岐・流路の乗り換え)](users_guide/geomorph_applications.md#2-河口デルタ) | ○ 設定の組み合わせのみ(容量給砂+浮遊泥+細粒分の帳簿+勾配補正+安息角+定着) | DeltaRCM(簡約), Delft3D(物理ベース 2D/3D), CAESAR-Lisflood | 砂泥比による扇状と鳥趾状は三者と同じ向き。背水と噴流を解き、潮位・波浪・流域水文と同じ格子で結合できる。浮力プルームは未実装 |
| [蛇行河道の発達(側岸侵食・植生定着・頸部短絡)](users_guide/geomorph.md#掃流砂f_fluvial) | ○ ラスタ上の地形変化の帰結として(河岸線を持たない。平衡二次流) | Nays2DH, Delft3D-MOR, CAESAR-Lisflood, 研究モデル(Asahi ら 2013) | 専用勢は河岸線を追跡するか曲線座標で解く。ENCflow は河岸をセル間の段差として扱い、短絡も地形変化の帰結として現れる |
| [混合粒径の掃流砂(分級・アーマー化)](users_guide/geomorph.md#混合粒径f_bedmix) | △ 粒径階 2〜8、交換層 1 枚の Hirano 型。修正 Egiazaroff と粒径階ごとの芦田・道上式 | Delft3D-MOR, GAIA, BASEMENT, Nays2DH, CAESAR-Lisflood | 専用勢の多くは多層の層序を持つ。模型実験(examples/joganji_flume)とは変化の大きさが合い、場所と表層の粒度は合わない |
| [火山流動・雪崩(岩屑なだれ・火砕流・ラハール・流れ型雪崩)](users_guide/geomorph_applications.md#3-火山流動岩屑なだれ火砕流火山泥流) | ○ 等価流体(Voellmy・一定停止応力・曲率項)と走路の連行(速度比例・Hungr の則) | Titan2D, VolcFlow, RAMMS, r.avaflow, LAHARZ | 抵抗則は専用勢と同水準。噴火→流下→堆積→天然ダム→決壊洪水→二次泥流の連鎖を単一計算で追える点が独自。希薄系(サージ・噴煙)は対象外 |
| [降灰後の降雨泥流(灰層の侵食・泥流化・堆積)](users_guide/geomorph_applications.md#4-ラハール火山泥流) | ○ 降灰厚を土層厚として与えるだけで発生源の指定なし | OpenLISEM(Hazard 版)。FLO-2D・Kanako-2D・LaharFlow・RAMMS は連鎖の一部 | 専用勢は降雨流出か土砂流の流下のどちらかで、他方は入力。同じ格子・時間ループに同居するので泥流が自然に立ち上がる。比較研究の相手は OpenLISEM |
| [溶岩流(湧き出し・停止・固化)](users_guide/lavaflow.md) | ○ 深さ平均 Bingham(等温、または温度 1 変数で冷えて止まる)+固化→地形化 | MOLASSES, Q-LavHA(CA・確率論), MAGFLOW, LavaSIM(温度結合), VolcFlow | 温度モードは温度結合系の簡素な型(殻と内部を分けない)。固化溶岩が地盤になり、同じ計算で降雨・洪水・土砂が新地形を流れる点が独自 |
| [流木(発生・輸送・堆積)](users_guide/driftwood.md) | △ ラスタ場の概算(材積のオイラー輸送) | iRIC 系の流木モジュール, IberWood(個別剛体追跡), RSR(河道網のオイラー型) | 主流は個別流木追跡で閉塞の幾何まで解く。ENCflow は到達・堆積ポテンシャルの面的評価を洪水・土石流と単一時間発展で扱う |
| [流木の閉塞(橋・堰堤・カルバートでの集積と堰上げ)](users_guide/driftwood.md#構造物での捕捉と集積fn_dwtrap) | △ 捕捉率を与件とするセルの台帳と多孔質の抵抗。狭い開口はカルバートの流入口の損失 | IberWood(個別剛体追跡) | 掛かるかどうかは解かない。集積が流木の輸送と連成し、堰上げと迂回氾濫を同じ計算で出す。係数は校正値で、実測との照合はまだない |
| [家屋破壊・瓦礫(木造家屋の破壊、瓦礫の輸送・堆積)](users_guide/bldgdebris.md) | △ ラスタ場の概算(被害関数型の破壊判定+瓦礫のオイラー輸送+空隙率の帰還) | 被害関数の後処理, DEM・粒子法の瓦礫個別追跡 | 実務標準は浸水深ベース被害関数の後処理。瓦礫の行方と流木・瓦礫による破壊力の増加を同じ時間発展で扱う点が独自 |
| [水質(負荷流出・減衰・沈降・Kd 分配・地下水輸送)](users_guide/wq.md) | ○ buildup-washoff・貯水池の完全混合を含む | MIKE ECO Lab, Delft3D-WAQ, Iber-WQ, GSSHA | 無償・公開で水文+水質+水理の同居は稀。地表・地下・貯水池を跨ぐ物質収支を単一コードで閉じる |
| [蒸発による濃縮と塩類集積(灌漑農地・出口のない湖)](users_guide/wq.md#蒸発による濃縮と析出溶解wq_csatwq_kdis) | △ 塩分を水質の物質として追い、溶解度で析出・溶解する。数十年は時間の圧縮で計算 | SaltMod / SahysMod, HYDRUS-1D, MODFLOW+SEAWAT, SUTRA, FEFLOW | 土は 1 枚の完全混合の層で、濃度は流れに作用させない。塩の行き先を閉じた台帳で追う。根群域の構造と農家の対応は持たない(§3) |
| [積雪・融雪](users_guide/forcing.md#積雪融雪list_snow) | ○ 度日法+凍土の浸透抑制 | MIKE SHE, GSSHA, SHETRAN | HEC-RAS は HMS 側 |
| [氷河](users_guide/glacier.md) | ○ 度日質量収支+SIA 流動+滑動+氷河侵食+雪崩再配分 | 汎用洪水モデルには皆無。精緻な氷力学は PISM, Elmer/Ice, OGGM | 洪水水理・流域水文・地形変動と氷河を併走させる構成は他に例がない |
| [沿岸の波浪場(浅水変形・屈折・砕波・防波堤の陰)](users_guide/wavefield.md) | △ 位相平均・代表周期 1 個・方向ビンのエネルギー平衡(非定常・準定常) | XBeach 定常モード, SnapWave(SFINCS と結合), HISWA, SWAN, CMS-Wave | 精度は専用勢と競わず、流域・河川・洪水・津波・土砂と同じ格子・同じ時間発展で動かす。回折と風による発達は持たない |
| [波による流れ(セットアップ・沿岸流・戻り流れ)](users_guide/wavefield.md#流れへの作用wf_flow) | △ 放射応力(波+ローラー)、GLM の Stokes 輸送、波・流れの底面摩擦、砕波による混合 | XBeach, Delft3D-FLOW+WAVE, SFINCS+SnapWave, ADCIRC+SWAN | XBeach の定常モードと同じ式の系統を浅水流の運動方程式に足す。Bowen のセットアップと沿岸方向の運動量の釣り合いで検定(test/wfcurrent) |
| [流れによる波の変化(ドップラー効果・流れによる屈折・阻止)](users_guide/wavefield.md#流れによる波の変化f_wf_current) | △ 方向ビンごとのドップラーの分散関係と作用量の平衡、阻止(阻止点の反射はない) | XBeach(wci), SWAN, HISWA, Delft3D-WAVE | 河川・潮流・津波・沿岸流の流れをそのまま波に効かせ、波と流れを双方向に連成する。河口の噴流による波の阻止を表す(test/wfdoppler) |
| [波による漂砂(攪拌・沿岸漂砂・浜の侵食と回復)](users_guide/wavefield.md#土砂への作用f_wfsed) | △ 波・流れのせん断による攪拌と、平均流と波の非対称による輸送。遡上は解かない | XBeach, Delft3D(FLOW+WAVE+MOR), MIKE 21 ST, CMS | 流域・河川の土砂供給と同じ計算に、波による沿岸と岸沖の輸送を加える。直線海岸の沿岸漂砂は CERC と同じ桁(test/wfsed) |
| [波浪による沿岸漂砂(汀線の平滑化・砂嘴・弧状デルタ)](users_guide/geomorph.md#波浪による沿岸漂砂fn_wave) | △ 波を解かず汀線帯の CERC 型概算(f_wave_longshore。沖波の H₀・T・方向が与件) | Delft3D-MOR+WAVE(SWAN), XBeach, CEM(一線汀線モデル) | 一線汀線モデルと同じ CERC 則を 2 次元の地形変化の上で動かす点が独自(examples/delta の波浪ケース)。波の伝播は上の行の波浪場で扱う |
| [長期地形変動](users_guide/geomorph.md#長期地形発達f_wthr--f_uplift) | ○ 風化・隆起・周期強制・石灰岩の溶食(化学的削剥+吸込穴の集中項 = ドリーネ) | CAESAR-Lisflood, Landlab, Badlands, FastScape | 実水理駆動では CAESAR-Lisflood と並び、他はプロセス則の LEM。溶食はカルスト水文と同じ計算の概算で、洞窟網の幾何は対象外 |
| [山地渓流の岩盤下刻と斜面の土層供給](users_guide/geomorph.md#流水による岩盤下刻f_rockinc) | ○ 剥離(超過せん断応力)と礫の研磨、可動層の被覆、深さ依存クリープ、土石流の岩盤侵食。礫は 1 粒径 | Landlab(SPACE ほか), 研究モデル(Sklar & Dietrich 2004 ほか) | LEM の多くは stream power で流れを解かない。底面せん断と掃流砂の容量で道具と被覆を結ぶ。数セル幅の水路で流れが格子幅に集まる点は課題 |
| [ネスティング(多段格子)](users_guide/nest.md) | ○ 静的ネスト(任意の深さ・任意の整数比)。非静水圧の φ と追加の場(土砂・水質・地下貯留等)も交換 | 津波の多く(COMCOT・JAGURS・GeoClaw ほか), MIKE 21 Classic, ROMS, WRF | 洪水の公開勢は非構造・四分木で細密化しネストを持たない。分散波まで接続するのは JAGURS・NEOWAVE・GeoClaw-Bouss・FUNWAVE(§3) |
| [並列化](users_guide/parallel.md) | ○ OpenMP+MPI。ランク数によらずビット再現 | TELEMAC, Delft3D(MPI。ビット再現は保証せず), SFINCS(OpenMP+GPU/OpenACC) | 決定的リダクションが差別化点 |
| [リスタート厳密性](users_guide/restart.md) | ○ モジュール私有 save 契約 | 商用勢は概ね対応 | 公開勢で徹底例は少ない |

プロセス名は users_guide の該当章へのリンク。各行の定式・検証値・実装時期の詳細は各章と developer.md の該当 §
にある(本表には書かない)。

## 3. ポジショニング所見

- 無償・コード公開のクラスで「力学波 2D 水理+流域水文+構造物+土砂+
  水質+多層地下水」を単一コードで持つのは実質 GSSHA と SHETRAN のみで、
  そこに流木と家屋破壊・瓦礫(被害関数型の破壊判定+瓦礫のラスタ輸送+
  空隙率の帰還。§2)を同じ時間発展で載せる例は公開・商用を通じて
  見当たらない(被害想定は浸水深→被害率の後処理が実務標準)。
  両者は水文寄り(水理は拡散波・簡略河道)。逆に水理が強い公開勢
  (TELEMAC・Delft3D FM・LISFLOOD-FP)は流域水文・構造物運用が薄い。
  ENCflow は「洪水水理の精度で流域全プロセスを積む」中間帯 = 従来は
  商用の MIKE/TUFLOW が占めてきた領域に、無償・公開で入る位置。
- **SFINCS との対比(最も近い公開勢)**: Deltares の SFINCS は、無償・コード公開・
  Fortran・ラスタ格子・入出力が単純、という提供形態が ENCflow に最も近く、
  同じ時間発展の中で高潮・波・降雨・河川流入・構造物を扱う「複合洪水」志向も
  共通する。違いは方程式と守備範囲にある(力学波・局所慣性・拡散波・運動波の
  違いの初歩は users_guide の入門ページ
  [浅水方程式と力学波・拡散波・運動波](users_guide/shallow_water.md))。SFINCS は既定で局所慣性方程式
  (移流項なし)+サブグリッド地形+四分木で**沿岸低平地の高速計算**に特化し
  (GPU 対応、全球規模の複合洪水評価に実績)、流域水文は rain-on-grid と浸透
  までで、地下水・土砂・水質・火山系は持たない。ENCflow は力学波(運動量保存形の
  移流)を既定にして山地流域の急勾配河道まで扱い、流域水文から土砂・地形変動
  までを同居させる。移流項を省いた局所慣性方程式の結果が、急な実地形では河道の粗度と
  解像度に強く左右されること(河道の粗度によっては、洪水波が段波になる)は
  例題 examples/chichibu_flood(移流項の扱い)に示したとおりで、両者の
  棲み分けは「沿岸低平地の広域・高速(SFINCS)」と「山地〜沿岸の多プロセス
  (ENCflow)」になる。SFINCS の四分木・サブグリッド地形・GPU は ENCflow が
  持たない要素で、ラスタ純化の方針(policy.md の方針 2)の下でどこまで取り込むかは
  中期の検討対象(ネストは §2 のとおり静的ネストで代替)。
- **河口デルタ(DeltaRCM との対比)**: DeltaRCM は水の経路をランダムウォーク、
  砂・泥を粒子の規則で置く簡約モデルで、様式の探索と長期統計に向く。ENCflow は
  同じ様式(砂州の分岐、砂泥比による扇状と鳥趾状、流路の乗り換え)を浅水方程式と
  輸送式から出し(docs/delta_plan.md)、対称性の破れを乱数でなく分岐の不安定性が
  担う。力学的な部分の割合は流れで明確に大きく、土砂は他の物理ベース 2 次元モデル
  (Delft3D・CAESAR-Lisflood)と同階層の経験式、定着は現象論的、という三層。利点に
  なるのは流れの力学が効く問題(背水・噴流・流量変動との結合・他過程との同居)と
  係数の移転性で、様式の探索や多数実現の統計では簡約モデルが適する。計算コストは
  桁で重い(dx 2.5 m・4000 h の地形時間で 4 スレッド 7 時間)。
- **降雨流出と土砂流の同居**: 降灰後の降雨泥流(examples/ashfall_lahar)の
  ように「流出の計算が侵食の駆動になり、侵食が流れの性質(濃度・抵抗)を
  変える」連鎖は、流出モデルと質量流モデルが同じ格子・同じ時間ループに
  いて初めて発生源なしに立ち上がる。公開・商用を通じて一続きに解けるのは
  OpenLISEM(Hazard 版)がほぼ唯一で、他は片方を入力として受け取る
  (§2 のラハールの行)。流域スケールの RSR(§1)も降雨流出から崩壊・土石流、
  河道の土砂・流木の輸送までを一つの計算で扱うが、土砂は RRI で求めた水理量で
  運ぶ構成である。
- **塩類集積(SaltMod・SahysMod との対比)**: SaltMod は、灌漑農地の水収支と塩収支を、
  季節単位の貯留(地表・根群域・遷移帯・帯水層)の出入りで数十年追うモデルで、流れの
  方程式を解かない(§4)。入力を収支の項に絞り、排水・井戸と農家の対応を含めた長期の傾向を
  出すことが狙いである。ENCflow は同じ収支(灌漑水が塩を持ち込み、蒸発散が水だけを抜き、
  排水が塩を運び出す)を、地下水の側方流と地表の流れを解く格子の上で、時間の圧縮
  (users_guide の[時間軸](users_guide/time.md))によって数十年分計算する
  (examples/irrigation_salt)。排水路からの距離による土の塩の違いのような面的な分布と、
  出口のない湖の縮小・塩の析出・水位が戻るときの溶解(examples/terminal_lake)まで同じ仕組みで
  扱える。一方、根のある浅い所と深い地下水を分けないので地表近くへの塩の集まりは表せず、
  作物・農家の応答も持たない。長期の傾向を少ない入力で見るなら SaltMod、地形・排水路の配置や、
  氾濫・高潮との関係を見るなら ENCflow、という棲み分けになる。
- **ネスティング(多段格子)の位置づけ**: 津波モデルでは入れ子格子が標準装備
  (COMCOT・TUNAMI・MOST・JAGURS・NEOWAVE・GeoClaw の AMR)だが、分散波
  (非静水圧・Boussinesq)まで界面で接続するのは JAGURS(Baba ら 2015)・
  NEOWAVE(Yamazaki ら 2011。非静水圧圧力の Dirichlet)・GeoClaw-Bouss
  (Berger & LeVeque 2024。SGN を AMR で、楕円型方程式を段ごとに陰解)・
  FUNWAVE-TVD(Choi ら 2022。二方向)に限られる。ENCflow の帯の φ(NEOWAVE
  型)はこの少数派に入り、比 1:1 の自己ネストで子の内部が親と 2e-13 m で一致する
  検証(test/nest_identity)を持つ。津波以外では、洪水・河川の公開勢は非構造格子・
  四分木・非一様格子(TELEMAC・Delft3D FM・HEC-RAS・TUFLOW HPC Quadtree・
  LISFLOOD-FP 8.1)で局所細密化するためネストを持たず、構造格子時代の
  MIKE 21 Classic(Multiple Grids)・TUFLOW Classic(M2D)・Delft3D 4(domain
  decomposition)が入れ子・多領域に対応していた(いずれも後継は非構造へ)。
  海洋・気象(ROMS-AGRIF/CROCO・WRF)ではネストが標準で、ENCflow の Flather
  放射・reflux はその系譜。ENCflow が独自なのは、**ラスタ純化を保ったまま
  静的ネストで局所細密化し、浅水の h・u だけでなく浮遊砂・水質・流木・瓦礫・
  塩水・地下貯留まで同じ帯と置換で交換する**点で、流域水文・地下水まで入れ子に
  する例は公開・商用を通じて見当たらない(統合水文の MIKE SHE・GSSHA・ParFlow は
  単一格子)。
- **ランク数任意のビット再現・リスタート厳密性・ULP=0 の検証規律**は
  商用含めて明示保証する製品がほぼなく、研究再現性の主張として強い。
- **外部ライブラリゼロ(標準規格 MPI/OpenMP のみ)・Fortran 単一・
  自前 GeoTIFF/inflate** の絶対的ポータビリティは他に例がない
  (TELEMAC は METIS 等、Delft3D は多数の依存、ANUGA は Python
  スタック前提)。教育利用(ノート PC)からベクトル機・スパコンまで
  同一ソースという間口は、TUFLOW デモ制限や商用 GUI 前提と対照的。
- **導入のしやすさ(独習可能性)**: 利用者向けの整備として、
  全機能を章ごとに説明するユーザーガイド+全パラメータ索引、
  全機能の注釈付き namelist 見本(examples/List_samples)、実行して
  学ぶチュートリアル(最小例 wave・実地形 chichibu。実データの
  落とし穴 = 窪地除去・平坦区間由来の流量振動から、ParaView での
  3D 可視化までを教材化。外部連携向けに Python から BMI で操る bmi も)、
  前後処理ユーティリティ群(utils/: 窪地除去 rmdepress_river・集水域
  calc_catchmentarea・土地利用→マスク lu2mask・VTK 変換 out2vtk 等)を
  同梱する。導入コストの比較でも公開勢の上位に入る。利用者向け文書は
  日英ミラー(docs/en/、tutorials・test・examples の en/ ほか)を整備済みで、
  英語弱点は開発者文書(developer.md 等は日本語のみ。基本方針 policy.md
  は英訳がある)に残るのみ。
- **AI エージェント指向**: 入出力が完全テキスト
  (GUI 非依存)であることに加え、「現象 → 機能 → パラメータ」を
  機械的に引ける文書体系(用途集・全パラメータ索引・注釈付き見本)と、
  リポジトリ同梱のエージェント向け整備(開発規約 CLAUDE.md、ケース
  作成の定型手順 /make-case、利用者向け docs/ai_guide.md 日英)を持つ。
  ビット再現と回帰基準は、エージェントが自分の作業を検証するループを
  成立させる基盤でもある。ENCflow 自体の開発・検証の多くが AI
  エージェントとの協働で行われており、実証を伴う。GUI 前提・
  コード非公開の各勢はエージェントが構造的に操作しにくく、公開勢でも
  リポジトリ水準のエージェント整備を持つ例は現時点で見当たらない
  (この差は各モデルの対応が進めば縮まりうる)。
- **ポジショニングの第三軸 — 分野横断の入口
  (gateway / screening)**: ENCflow の価値は「各分野の専用モデルより
  精密か」という軸だけでは測れない。同じ格子・同じ入力体系・同じ
  実行方法のまま隣接分野のプロセスを1つずつ足せるため、専門外の現象を
  「まず一度計算してみる」導入障壁が、別ソフト体系の習得を要する従来の
  組み合わせ運用より一段低い(例: 河川の研究者が地下水を、洪水の
  研究者が土砂・融雪・水質を、津波の研究者が流木や家屋破壊・瓦礫を、
  設定ファイル1枚の追加から試せる)。
  簡潔なモデルで感度(このプロセスは効くか)を見積もり、効くと
  分かってから専門モデルへ進むスクリーニング用途としての価値であり、
  専用モデルの**代替ではなく入口**という位置づけ。機能表(§2)とは
  別軸の優位で、教育(同じ状態の上にプロセスが積み上がる構造として
  学べる)および AI エージェント運用(構造が統一されているため、
  専門外プロセスへの入口を機械が案内できる)とも整合する。開発目的と
  しての明文化は policy.md の冒頭。なお「専門知識なしで正しい
  結果が得られる」の意ではない — 下げるのは試す障壁であって専門知識の
  障壁ではなく、利用者向け文書の表現もこの線を守る。
- **統合の2つの別路線との対比**:
  (a) **物理精緻の統合水文(ParFlow)** — 3D 変飽和 Richards+陸面
  過程(CLM)を密結合で解く公開勢の代表。物理の忠実さでは上位に
  あるが、HPC・依存スタック(Hypre・HDF5 等)前提で、構造物・土砂・
  水質・火山系は持たない。ENCflow は鉛直を抽象化した概算路線
  (policy.md の方針 5)により、ノート PC からの間口とプロセスの
  幅で棲み分ける(例外として、鉛直不飽和浸透の応答そのものを扱う
  谷の VZ 流出モデルに限り、少数の共有参照柱で Richards 式を解く。
  セルごとの鉛直格子は持たない。developer.md §87)。
  (b) **結合枠組み(CSDMS: BMI・pymt・Landlab)** — 既存の専用
  モデル群を標準インターフェースで繋ぐコミュニティ路線。各分野の
  専用モデルをそのまま使える強みの一方、格子・時間刻み・I/O の整合と
  モデル間の結び付けは利用者側の作業になる。ENCflow は単一コード・
  単一時間発展の内製統合で、結合作業なしにプロセスを足せる代わりに、
  各プロセスは概算水準にとどめる — 相補的な関係にある。
  (2026-08-29 追記)この相補は実際に接続可能になった: ENCflow 自身が
  BMI 2.0 component として振る舞える(bmi-tester 合格。bmi/)ため、
  内製統合のプロセス連鎖を一括で持つ component として CSDMS 側の
  結合(Landlab・pymt・GLOFRIM 型チェーン)へそのまま差し出せる。
  「内製統合 vs 結合枠組み」は二者択一ではなく、前者を後者の部品に
  できる関係になっている(経緯は docs/bmi_plan.md)。

## 4. 出典と補足

§1〜§3 の出典(確認日つき)と代表的な文献、表から外した補足をまとめる。

代表的な文献(一部のモデル): SFINCS は Leijnse ら(2021)、Delft3D 4 は Lesser ら(2004)、OpenLISEM(Hazard 版)は
Bout ら(2018)、MOST は Titov & Synolakis(1998)、XBeach は Roelvink ら(2009)、SWAN は Booij ら(1999)、
HISWA は Holthuijsen ら(1989)、SnapWave は Roelvink ら(2025)、HYDRUS-1D は Šimůnek ら(2013)、DeltaRCM は
Liang ら(2015)、CEM は Ashton ら(2001)と Ashton & Murray(2006)、ROMS は Shchepetkin & McWilliams(2005)。

出典(2026-08-10 確認):
[RRI](https://www.pwri.go.jp/icharm/research/rri/index.html) /
[RRI 利用条件](http://www.icharm.pwri.go.jp/research/rri/rri_contract_e.html) /
[BASEMENT](https://basement.ethz.ch/about.html)
([v3 論文](https://arxiv.org/pdf/2102.12862)) /
[Iber](https://iberaula.es/space/54/downloads) /
[GSSHA](https://en.wikipedia.org/wiki/GSSHA) /
[Delft3D FM](https://oss.deltares.nl/web/delft3dfm) /
[TUFLOW Licensing](https://wiki.tuflow.com/index.php?title=TUFLOW_Licensing) /
[CAESAR-Lisflood](https://sourceforge.net/projects/caesar-lisflood/) /
[Morpho2DH](https://i-ric.org/en/solvers/morpho2dh/)(2026-08-16 確認。
ソルバ本体のソース公開は確認できず = iRIC 経由のバイナリ配布) /
[ParFlow](https://github.com/parflow/parflow)(2026-08-26 確認) /
[r.avaflow v1 論文](https://gmd.copernicus.org/articles/10/553/2017/)・
[v4 論文](https://gmd.copernicus.org/articles/18/9879/2025/)
(2026-08-26 確認) /
[CSDMS 論文](https://gmd.copernicus.org/articles/15/1413/2022/)
(2026-08-26 確認)。
§1 の表の GeoClaw 以降の行(COMCOT〜PISM。下記の 2026-10-29 の追加分を除く)は §2 で言及する
モデルを網羅する目的で 2026-10-06 に追加したもので、配布形態は一般的な知識によるもの。
引用前に各公式サイトで要確認。

ネスティングの出典(2026-10-10 確認):
[JAGURS の分散・ネスト並列化(PAGEOPH 2015)](https://link.springer.com/doi/10.1007/s00024-015-1049-2) /
[NEOWAVE の非静水圧ネスト(Yamazaki ら、IJNMF 2011。ファイル名は 2010)](https://uaf.edu/cfos/files/publications/kowalik/Yamazaki_et_al_2010-IJNMF-1.pdf) /
[GeoClaw-Bouss の陰的 AMR(Berger & LeVeque, SISC 2024)](https://faculty.washington.edu/rjl/pubs/mjb-rjl-implicit-2023/index.html) /
[FUNWAVE-TVD の多格子ネスト(GMD 2022)](https://gmd.copernicus.org/articles/15/5441/2022/) /
[ネスト Boussinesq(Zhou ら, NHESS 2011)](https://nhess.copernicus.org/articles/11/2677/2011/) /
[TUFLOW Multiple 2D Domains(Classic M2D と HPC Quadtree)](https://docs.tuflow.com/classic-hpc/manual/2026.0/TwoD2DLinking-2.html) /
[HEC-RAS 2D(ネスト不可・細密化領域)](https://therassolution.kleinschmidtgroup.com/the-ras-solution-forum/topic/reduce-grid-size-at-area-of-interest) /
[Delft3D 4 の domain decomposition による細密化(DDM29)](https://www.ddm.org/DD29/proceedings/ID104_pages.pdf) /
[MIKE 21 Classic の Multiple Grids](https://en.wikipedia.org/wiki/MIKE_21) /
[ROMS-AGRIF の二方向ネスト(Debreu ら, Ocean Modelling 2012)](https://memsic.ccsd.cnrs.fr/UNIV-GRENOBLE1/hal-00690731)。
COMCOT・TUNAMI-N2・MOST の接続法は docs/nesting_plan.md §2.1(ソース確認を含む)。

SFINCS の出典: [SFINCS documentation](https://sfincs.readthedocs.io/en/latest/)・
[GitHub Deltares/SFINCS](https://github.com/Deltares/SFINCS)(2026-10-20 追加。
作業環境から両サイトに到達できなかったため、内容は Leijnse ら 2021(Coastal
Engineering)・van Ormondt ら 2025(GMD)の知識によるもの。引用前に要確認)。

2026-10-29 の追加(§2 で言及するモデルを網羅するため): Delft3D 4・MOST・XBeach・SWAN・
HISWA・SnapWave・CMS・ADCIRC・HYDRUS-1D・DeltaRCM・CEM・ROMS・WRF の行と、iRIC の行の
Nays2DH。配布形態は同日の Web 検索の結果による(作業環境のネットワークの方針で各サイトの
本文は読めず、検索結果の要約で確認した。引用前に要確認):
[SWAN のライセンス](https://swanmodel.sourceforge.io/support/license.htm) /
[XBeach(CSDMS)](https://csdms.colorado.edu/wiki/Model:XBeach) /
[HYDRUS(Wikipedia)](https://en.wikipedia.org/wiki/Hydrus_%28software%29)・
[2009 年版ソース(HydroShare)](https://www.hydroshare.org/resource/d24921ba081d431e80685bf177a0840f/) /
[pyDeltaRCM(JOSS 2021)](https://doi.org/10.21105/joss.03398) /
[CEM(CSDMS)](https://csdms.colorado.edu/wiki/Model:CEM)・
[conda-forge の登録](https://github.com/conda-forge/cem-feedstock) /
[CMS の許諾](https://cirpwiki.info/wiki/CMS_License) /
[ADCIRC のソース](https://wiki.adcirc.org/Source_code) /
[SnapWave(GMD 2025)](https://gmd.copernicus.org/articles/18/9469/2025/) /
[ComMIT・MOST の免責と再配布の条件](https://nctr.pmel.noaa.gov/license-disclaimer.html) /
[ROMS のライセンス](https://www.myroms.org/projects/src/wiki/License_ROMS) /
[WRF(GitHub)](https://github.com/wrf-model/WRF)。
ライセンスのうち Delft3D 4 の GPLv3・XBeach の LGPL・CEM と pyDeltaRCM の MIT・HYDRUS-1D の
パブリックドメイン・CROCO の CeCILL-C は二次情報(HPC 施設の案内、CSDMS・conda・PyPI の
登録、Wikipedia、ソースの冒頭の記述)により、SnapWave のライセンスと HISWA の現在の配布は
確認できなかった。§2 の研究モデル(Asahi ら 2013、Sklar & Dietrich 2004 など論文で示された
手法)と一般的な手法(被害関数の後処理、DEM・粒子法の瓦礫追跡)は配布ソフトではないので、
§1 の表に載せない。

RSR の出典(2026-11-21 確認):
[iRIC のソルバ紹介](https://i-ric.org/ja/solvers/rri-on-iric/) /
[解説の RSR の章](https://v4-rri-doc.readthedocs.io/ja/jp/02/06_rsr.html) /
[ソースと利用条件(GitHub iRICsolvers/v4_RRI)](https://github.com/iRICsolvers/v4_RRI)。

SaltMod・SahysMod の構成: SaltMod は 1 地点の 4 つの貯留(地表・根群域・遷移帯・帯水層)の水と塩の出入りを
季節単位(1 年を 1〜4 季)で数十年追い、土壌塩分・地下水位・排水量の長期の傾向を予測する。SahysMod はそれを
多角形の網の地下水モデル(SGMP)と結合した空間版で、多角形どうしの地下水の出入りを解く。どちらも排水・井戸と、
湛水や塩害に対する農家の対応を扱い、地表の流れは解かない。

SaltMod・SahysMod の出典(2026-11-28 確認。作業環境から各サイトの本文は読めず、Web 検索の結果の
要約で確認した。引用前に要確認):
[SaltMod(waterlog.info)](https://www.waterlog.info/saltmod.htm) /
[SahysMod(waterlog.info)](https://www.waterlog.info/sahysmod.htm) /
[SaltMod(Wikipedia)](https://en.wikipedia.org/wiki/SaltMod)・
[SahysMod(Wikipedia)](https://en.wikipedia.org/wiki/SahysMod) /
[SALTMOD(ILRI の文書。Wageningen 大の文献庫)](https://edepot.wur.nl/81683)。
無償の配布は配布元の記述、ライセンスの区分(プロプライエタリのフリーウェア)と 4 つの貯留の
構成は Wikipedia の記述による。当初は Fortran で書かれ(Oosterbaan と de Lima、ILRI、1990 年)、
のちに Windows 版になった。ソースの公開は確認できなかった。
