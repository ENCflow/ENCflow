# ENCflow アーキテクチャの地図 (architecture.md)

初めてこのコードベースに触れる開発者(人間・AI とも)が、最初の
1 時間で全体像をつかむための案内図です。**基本方針は policy.md**、
**設計判断の理由と経緯の正本は開発記録**(目次 developer.md、本文は
docs/developer/NNN.md)、**変更時の検証規律は CLAUDE.md** にあり、
この文書は「何がどこにあり、どの順で動くか」だけを一枚にまとめます。
記述が食い違う場合はコードと開発記録が正です。

この地図は、名前と番号を引くためのものです。文章と図で順に読みたいときは、ユーザーガイドの
[ENCflow の全体像](users_guide/overview.md)(何を、どう解くか)と
[プログラムの構造](users_guide/program_structure.md)(ソースコードの読み方と、過程を 1 つ足す手順を例で)を先に
読んでください。プロセスを足した・実行の順を変えた・ファイルの役割を変えたときは、この地図と一緒に、その 2 ページと
図も直します(直す所は developer.md §282)。

**目次**

1. [レイヤ構造(どのモジュールがどの層か)](#1-レイヤ構造どのモジュールがどの層か)
2. [実行の流れ](#2-実行の流れ)
3. [状態の所有(誰が何を書いてよいか)](#3-状態の所有誰が何を書いてよいか)
4. [並列化の型(なぜランク数でビット一致するか)](#4-並列化の型なぜランク数でビット一致するか)
5. [機能追加の型(新しいモジュールを書く人へ)](#5-機能追加の型新しいモジュールを書く人へ)
6. [データの流れ(単位・形式の約束)](#6-データの流れ単位形式の約束)
7. [迷子になったときの早見表](#7-迷子になったときの早見表)

## 1. レイヤ構造(どのモジュールがどの層か)

```
main.f90 ─ m_main.f90(組み立て・時間ループ・終了処理。複数インスタンス encs(:) と
  │          ネスト系の時間進行 nest_advance。§71・§72)
  ├─ m_nest(多段ネスティング: 格子木・幾何・親の窓の写し・子の帯の Dirichlet。
  │          状態は持たず各格子の t_encflow を参照して交換する。fn_nest で有効化。§72。
  │          BMI では格子 = grid id、変数名の object 部に ~grid<id>。§73)
  ├─ 物理プロセス層(fn_* で個別に有効化。無効ならコスト・メモリゼロ)
  │    m_swflow      浅水流の切替器(排他: m_swflow_enc / m_swflow_stg)
  │      m_swflow_enc + submodule: _adv(移流) _bc(境界) _channel(河道・堤防) _diff(拡散)
  │                     _scalar(柱状量の保存輸送 advect_scalar、運ぶ流量の組み替え(§255)と、粒径階の土砂柱。§171。
  │                         漂流物の移流と広がり drift_advect。§267)
  │                     _restart(流れの状態の保存と復元。§171)
  │                     _nh(1 層非静水圧補正。f_nonhydrostatic。静水圧ステップを predictor に
  │                         した射影。活性集合・砕波スイッチ・底面勾配項・動く底面の加速度項
  │                         f_nh_bottom・鉛直加速度の移流項 f_nh_advection を含む。状態・ソルバ・
  │                         診断は submodule 私有。§69・§165)
  │      m_vegdrag(樹木・樹林の抵抗の係数 R(h)。g%veg の層から求める純関数で、m_swflow_enc の
  │                  エッジの式が使う。§188。木の根元のモーメントは m_vegloss が使う。§208)
  │    m_gwflow      地下水の切替器(鉛直は排他: bucket / greenampt。
  │                  加算: lateral / layer2 / conduit(管路連続体層)/
  │                  pump(井戸揚水シンク)/ frost(凍土の浸透抑制)/
  │                  bed(河床交換能 = 河道セルと地下水の交換の上限形 §16.5 と、
  │                      直列の抵抗の漏水係数形 §157)/
  │                  wall(薄い止水壁 = セルの境に立てる壁の抵抗と天端。係数を初期化で作るだけで、
  │                       側方流と淡塩2層の塩水 zone が掛ける。§235))
  │    m_vzflow      鉛直不飽和浸透(VZ)流出(谷 2023。少数の共有参照柱の 1 次元
  │                  Richards = m_vzflow_column を全ランク冗長に解き、区画番号ラスタの
  │                  各セルの土層厚の深さで流束を読み出して区画で集約、出口セルか系外へ
  │                  直接排水。VZ 貯留は hg と別物。fn_vz。§87)
  │    m_sfm         貯留関数法の区画流出(木村 1961 の S = K·q^P。区画ごとに 1 つのタンクを
  │                  全ランク冗長に解き、流出を出口セルか系外へ直接移す。遅れ時間 T_L は雨の
  │                  遅れ列 = 区分一定の区間の並び。fn_sfm。§106)
  │    m_zonerunoff  区画流出の共通基盤(VZ と貯留関数が共有: 区画番号ラスタ・雨の回収と
  │                  入力群ごとの集約・出口・基底流。モデルの容器の成分 zr。§106.2)
  │    m_paddy       水田貯留(水田のサブグリッドのタンク。セルの水田面積率の上の雨を取組率で
  │                  分けた 2 種類(通常の落水口・田んぼダム)のタンクに貯め、落水口の装置則
  │                  (堰・穴・三角の切欠き。機能分離型・一体型)と畦畔の越流で s%h へ戻す。
  │                  双方向(f_pd_exchange = 1)は水田のセルを σ の階段形の断面として m_swflow_enc に
  │                  登録し、落水口の逆流と畦畔を越える流入も扱う(§26.3・§127.6)。
  │                  区画の解像(表現 B。fn_pd_plot)は、区画の畦畔の仮想壁面と落水口の装置則を
  │                  m_swflow_enc に登録し(上書きは m_swflow_enc_channel の pwall_apply)、
  │                  本モジュールは減水深と台帳だけを受け持つ(§127.8)。
  │                  セル単位で帯の中だけ。fn_paddy。§127、docs/paddy_plan.md)
  │    m_geomorph    土砂・地形変化(加算: creep / fluvial / suspend / wash / splash / debris /
  │                  bedslide / bank(側岸侵食) / fines(河床細粒分の帳簿) / fixation(植生定着)/
  │                  rockfall(崩落と崖錐)/ wave(波浪による沿岸漂砂。fn_wave)/ wthr・uplift /
  │                  dissol / rockinc(流水による岩盤下刻)/ wfsed(沿岸の波浪場による掃流砂・
  │                  浮遊砂の攪拌と、Euler 平均流速・岸向きの速度での輸送。f_wfsed。§90)/
  │                  wfswash(遡上域の輸送 = 汀線の面の経験式。f_wfswash。§90.21)/
  │                  bedmix(混合粒径 = 掃流砂の粒径階 × 交換層・下層。f_bedmix。§119。fluvial の
  │                  写しの経路で、無効時は呼ばれない。f_debris との併用では、流れの土砂を粒径階
  │                  ごとの柱 s%hsk で持ち、debris の交換量を別のパスで粒径階に分ける。§139。
  │                  土石流の式の侵食を動ける粒径階に限る選択子 f_dbsel は、そのパスの写し。§143)。
  │                  debris は土石流・地滑り・火山流動の抵抗則/E-D 切替を含む。
  │                  bedslide は z・sd の内数として動く底層 hb = 地滑り津波の移動海底源。
  │                  dissol は石灰岩の溶食 = 土砂を出さない z 低下。rockinc は岩盤面 z − sd を
  │                  下げ剥離物を sd へ(§89)。creep は既定で z の線形拡散、creep_hstar > 0 で
  │                  土層だけが動く深さ依存クリープ(§89.8))
  │    m_vegloss     木の流出と倒伏(林床の侵食と流れのモーメントで、セルの立っている木の割合 s%vgs を
  │                  減らす。抵抗に掛ける割合 s%vgf を浅水流と幹の後流の乱れ(m_geomorph)が読み、
  │                  流れ出す割合 s%vgl を m_driftwood が直後に読む。fn_vegloss。§208)
  │    m_driftwood   流木(材積のラスタ場3台帳: 立木 wst → 流動 s%hd → 堆積 s%wd。
  │                  発生・停止・再流動を担う。移流は swflow_enc の advect_scalar。
  │                  fn_dwtrap 指定時は 4 つ目の台帳 = 構造物での集積 s%wj を持ち、
  │                  集積の抵抗の係数を t_state に書く(抗力の項は swflow_enc。§50.7)。
  │                  culv_jam = 1 のカルバートの流入口でも s%wj へ捕捉し(引いた水の割合。
  │                  §50.11)、損失は structure_makebdc が s%wj を読んで流量則に入れる(§50.8))
  │    m_bldgdebris  家屋破壊・瓦礫(家屋ストック wbs → 流動 s%hbd → 堆積 s%wbd。
  │                  破壊判定(浸水深/荷重に流木・瓦礫を算入)・停止・再流動と
  │                  空隙率 s%gv への帰還。移流は advect_scalar。§63)
  │    m_drifters    漂流物の行き先の確率(出発点と喫水の同じ群ごとに、見込みの数を 流れている s%dfn・
  │                  座礁 s%dfs・出発前 s%dfw に分けて持つ。動き出し・座礁・着いたら終わりの判定と、区域の
  │                  集計 drifters.csv。移流と広がりは swflow_enc の drift_advect が、越える水深が喫水より
  │                  浅い辺を閉じ、0 でない範囲 s%df_box だけで解く。流れへは何も返さない。fn_drifters。§267)
  │    m_glacier     氷河(加算: 質量収支(常時)/ flow / slide / ero / ava)
  │    m_lavaflow    溶岩流(噴火口ソース+Bingham 粘性重力流+固化→z。等温、または
  │                  f_lvtemp=1 で深さ平均温度 s%tl(冷却・η(T)・τ_y(T)・温度による固化。§51.7))
  │    m_flow8       m_glacier・m_lavaflow の流動の 8 近傍の 9 点の共通部品(通過幅・塞がれた
  │                  斜めの配分の動的な振り替え・斜めのエッジの勾配。gl_diagratio・lv_diagratio > 0。§99)
  │    m_bedmotion   規定底面運動(地盤変位の時刻歴 → z の増分。断層津波の発生。入力は
  │                  スナップショット表+累積変位ラスタ〔窓付き可〕、私有は前後 2 枚と
  │                  適用済み変位のみ。断層パラメータ→変位は前処理 utils/fault2disp。§70)
  │    m_intercept   降雨遮断(排他: fixed / initloss)
  │    m_precip      降水    m_evap  蒸発散    m_snow  積雪・融雪
  │    m_tide        潮位(海域マスクの海セルに z = η − hsea0・h = hsea0 を強制。§47)
  │    m_wavefield   沿岸の波浪場(代表周波数・方向ビンの位相平均エネルギー平衡。空間は 2 リンク
  │                  分解の風上法、方向空間は陰的な屈折。非定常/準定常の 2 モードを 1 つの Jacobi
  │                  型の核で。状態 E_m(f_wf_current = 1 では作用量 N_m)は私有、共有状態へは
  │                  診断量と、wf_flow >= 1 なら流れへの作用(外力・Stokes 輸送・波・流れの
  │                  摩擦の速さ。ローラーのエネルギー平衡を含む)を書く。浅水流は calc_kth_flux
  │                  でそれを読む(段 W2)。f_wf_current = 1 なら浅水流の流速を読んでドップラー・
  │                  流れによる屈折・阻止を入れる(段 W3)。geomorph の f_wfsed = 1(要求 s%wv_sed)
  │                  なら土砂への書き出し(平均波向・軌道の振幅・岸向きの速度 u_a)も書き、
  │                  掃流砂・浮遊砂がそれを読む(段 W4・W5)。swflow の wf_break_visc > 0
  │                  (要求 s%wv_visc)なら砕波による渦動粘性 ν_w を書き拡散項が足す、geomorph の
  │                  f_wfsed_turb = 1(要求 s%wv_turb)なら攪拌の速さに砕波の乱れを含める。
  │                  geomorph の f_wfswash = 1(要求 s%wv_swash)なら入射波の波高・周期を毎ステップ
  │                  その時刻の与件から渡し(時刻の関数 = 保存なし)、波高 wvh のハロも埋める。
  │                  fn_wavefield。§90)
  │    m_wq          水質    m_meteo 気象強制場・暦
  │    m_saltwater   淡塩2層(鋭利界面。地表塩水層+地下塩水 zone+海側境界)
  │    m_swi         土壌雨量指数(地上雨量を読むだけの純診断。物理場に書かない)
  │    m_boundary    境界条件族(辺・流入・水位・ソース)+ m_boundary_structure(ポンプ・カルバート・分水・ダム)
  │
  ├─ 共有状態・入出力層
  │    m_sysparam (p)  実行制御パラメータ      m_geoinfo (g)  地形・物性・マスク
  │    m_state (s)     時間発展する場の正本、save/restore、統計・画面表示
  │    m_record (r)    プローブ・フラックス測線  m_output      分布ファイル出力
  │
  ├─ namelist 読み込み層: list_*(ファイルを「読むだけ」。解釈・検証・
  │    導出は各 m_*_init が行う。developer.md §12 の層契約)
  │
  ├─ 並列層: m_parallel_serial / m_parallel_mpi
  │    (公開インターフェースは完全同一。#ifdef なし、Makefile が択一
  │     リンク。逐次版は同名手続きの no-op/直結実装。§2)
  │
  └─ 基盤層(どこからでも使う道具)
       m_fileio(text/bil 行列 I/O・RLE) m_restart(save/restore の集約+RLE。§83)
       m_nmlfile(設定ファイルを開く入口。読む前に書き間違いを調べる。§4.8)
       m_geotiff + _codec + _inflate(自前 GeoTIFF)
       m_georef(座標参照)  m_ffactor(摩擦テーブル)  m_util / m_sysdep_util
       user_geoinfo / user_initial(理想化実験用フック)
```

依存の向きは「上から下」です(上へ向く例外は 2 つ。m_output と m_record が、河道の面積率とエッジの流量を
m_swflow_enc から読みます)。物理プロセス層どうしは、互いの 1 ステップの計算を呼ばず、共有状態 s・g・p を介して
結合します(結合点は §3)。ほかのプロセスのモジュールを use するのは、次のものを使うときだけです。

- 読むだけの情報: 気温・暦(m_meteo。気温は、使う側が meteo_temp_set を呼んで、その時刻の値に更新させてから読む)、
  境界の一覧と時系列・位置のファイルの読み方(m_boundary)、河道の幾何・辺の流量と通過率・壁の位置・破堤口の割合・
  斜面の補正(m_swflow_enc)、管路連続体層の水頭(m_gwflow_conduit)、側方流の幾何と透水係数(m_gwflow_lateral)
- 共通の部品(葉のモジュールと純関数): m_flow8・m_secflow・m_sedform・m_vegdrag・m_paddy_law・m_zonerunoff、
  m_driftwood の喫水の式
- 初期化での登録: 土石流の抵抗と浮遊砂の二次流の係数、水田の断面と畦畔の壁を m_swflow_enc に、浮遊砂の平衡濃度の
  式を m_boundary に渡す(m_swflow_enc_set_*・m_boundary_set_ceq)
- 毎ステップ、相手の持つ値を変えるもの(気温の更新のほかは、3 つだけ): 蒸発散が呼ぶ、遮断の樹冠の貯留を引く ic%draw(§27)。浅水流の
  ダムの節が呼ぶ、m_boundary の運転則 dam_operate・dam_sink・dam_draw(§132)と、構造物の通過量の積算
  b%struct%vsum。水質が書く、境界から入る水の濃度 b%cqin・b%stage%cq(§30)

## 2. 実行の流れ

### 2.1 初期化(m_main_all。順序に依存があるものは矢印で明記)

```
par_init → sysparam → geoinfo(マスク全域読込 → 窓確定 → 実数ラスタの窓読み・前処理)
  → par_decomp_init(セル数重み付き帯分割)
  → geoinfo_scatter_coeffs(物性係数を rank0 から帯+ハロへ配布)
  → boundary → state(← geoinfo, boundary より後)
  → wq → record → precip → intercept → geomorph
  → vegloss(← geomorph より後: 侵食を測る基準に地盤高を写す。← driftwood より前: 流木へ渡す割合 s%vgl を確保)
  → driftwood(← geomorph より後: morfac 検査に s%geo_morfac を参照)
  → bldgdebris(← driftwood より後: s%dw_active・s%dw_sg を荷重の評価に参照)
  → drifters(← geomorph より後: morfac 検査。← swflow より前: s%df_active で輸送の配列を確保。
             出発点と円の重なりの計算にゾーン2の全域マスクを使う。§267)
  → gwflow
  → tide(← state より後・swflow より前)
  → saltwater(← gwflow より後: 層1側方の係数を参照。← tide より後: 海セルの
               初期塩水層を潮位適用後の h に揃える。§47.4)
  → swflow → meteo → evap(← meteo より後) → snow
  → glacier(← meteo・snow より後: 気温と涵養源が必須)
  → lavaflow(← geomorph より後: morfac=1 検査)
  → bedmotion(← state より後: restore 時刻の変位を適用済みとする)
  → swi(← 最後: 排他検査に他モジュールの fn_* を参照)
  → vzflow(← swi の後: 併用検査に他モジュールの fn_*、VZ セル・出口の検査に
            ゾーン2の全域マスクと境界の一覧を使う。土層厚は require_sd。§87)
  → sfm(← vzflow の後: VZ の区画番号 zr を受け取り、区画の重なりと出口を検査する。§106)
  → paddy(← sfm の後: VZ・貯留関数の区画と水田のセルの重なりを検査する。水田のセルの検査に
            ゾーン2の全域マスク・境界の一覧・空隙率 s%gv を使う。§127)
  → wavefield(← swflow より後: 河道の幅・断面形の有無が確定。静的な波浪セルの判定に
               ゾーン2の全域マスク、地形時計に s%geo_morfac。STG・ネストは停止。
               wf_break_visc の要求 s%wv_visc と係数を読み ν_w の配列を確保する。
               ← geomorph より後: f_wfsed の要求 s%wv_sed と u_a の係数、f_wfsed_turb の
               要求 s%wv_turb、f_wfswash の要求 s%wv_swash を読み、土砂への書き出しの配列を
               確保する。§90)
  (ネスト時は子格子ごとに同じ列を繰り返し、nest_setup_child が親子の幾何・時間軸・
   再開の整合を検査する。§72)
  → output_init → geoinfo_band_shrink(マスク類・z を帯に縮小。g%gv/g%lm の帯は
                     state_init が s%gv/s%lm へ写した後なのでここで解放。§63.1)
  → run_main(時間ループ)
```

静的データは 3 ゾーンのライフサイクルを持ちます(§11):
初期化中はマスク類が全域配列・実数ラスタが窓形(領域マスクの窓±ハロ。
全域添字。§82)→ scatter/band_shrink を経て → 時間ループ中は帯配列。
「どの配列がどのゾーンで全域か」の正確な契約は §11 を参照。
時間変化しうる物性は「入力は g、時間ループの正本は s」の型で扱います
(標高 z と空隙率 gv・有効慣性係数 lm がその実例。gv を変えるのは
m_state_set_gv だけで、空隙面積基底の柱状量を再スケールして体積を
保存する。§63.1)。

### 2.2 1 タイムステップ(run_main。この順序が結合の正本)

```
updatetime                    時刻更新
BMI 外部状態の適用            set_value された z / h の一回適用(§57。陸セルのみ・e 回復・
                                z ハロ交換。運動量は触らない)、続いて hg / swe の一回適用
                                (§76。陸セルのみ。hg はハロ交換まで。所有モジュールの calc の前)、
                                続いて粗度 rn の一回適用(§77。P 区分 = 物性係数の外部上書き。
                                有効セル全体・g%rn のハロ交換まで。時間ループで g を書く唯一の箇所)
bedmotion_calc                規定底面運動(ステップ末尾時刻の変位を補間し増分を s%z へ。
                                h 不変・e 回復・z ハロ交換。上と同じ契約・同じ位置 = swflow
                                の前。無効なら no-op。§70)
precip_makepre                降水分布の更新(更新時のみ)
  └ intercept_calc            遮断による有効雨量化(降水更新時のみ)
intercept_step                貯留型遮断の毎ステップ処理
snow_calc                     降雪/融雪(swe ⇄ h)
swi_calc                      土壌雨量指数(遮断後の地上雨量 s%pre を読む純診断)
glacier_calc                  氷河(毎ステップ: 氷面融解 hi → h。dt_glacier 間隔:
                                雪崩→氷化→SIA 流動→氷河侵食。侵食時は s%z / s%sd の
                                更新と e 回復・z のハロ交換まで済ませる)
boundary_makebdc              境界条件値の準備
tide_calc                     潮位(海域セルの水位強制)
wavefield_calc                沿岸の波浪場(非定常は毎ステップ、準定常は dt_wave ごと。前ステップ
                                確定の s%h をハロ交換して読み、共有状態へ診断量 s%wvh・wvdir・
                                wvub・wvdw を書く。wf_flow >= 1 なら外力 s%wvfx・wvfy、Stokes 輸送
                                wvus・wvvs、ローラー wver と、毎ステップ摩擦の速さ wvsp(前ステップ
                                確定の u・v から)・立ち上げの係数 wv_ramp も。f_wf_current = 1 なら
                                更新ごとに前ステップ確定の u・v(ハロ交換)でビンごとの分散関係・
                                輸送の分解・屈折速度を求め直す。wf_break_visc > 0 なら更新ごとに
                                砕波による渦動粘性 s%wvnub(帯±ハロ)、f_wfsed_turb = 1 なら攪拌の
                                速さ s%wvub と u_rms・k_b(wvub0・wvkb)も。f_wfswash = 1 なら毎ステップ
                                入射波の s%wv_hinc・wv_tinc。swflow_calc より前。
                                無効なら no-op。§90)
swflow_calc                   ★浅水流本体(移流 → [bore_visc: f_bore_visc = 1 なら、水深が増えていて
                                流れが集まるセルに、人工粘性の圧力を置く(エッジへの力は運動方程式で
                                足す)。§283] → [time_center: f_time_center = 1 なら、移流項と
                                連続式のエッジ水深に使うセルの水深を、1 つ前のステップの値との外挿で
                                半ステップ先の値にする。§166] → 拡散 → 運動方程式 → 境界強制 →
                                [nh_project: 1 層 NH 射影で全加速度を補正。NH ON のみ] →
                                連続式(f_exflux_reduction > 0 ならセルの流出の合計も数える)→
                                [scale_cell_outflow: 合計が水量以上のセルが自帯かハロ行に
                                あれば、流出の辺を縮めて連続式を解き直す。率をハロ交換。§94] →
                                h,e,u,v,m,n 確定。§69)
  └ par_allreduce_maxi(ierror) 発散検出の全ランク集約
vzflow_calc                   VZ セルに入った雨(pre·dt/gv)を s%h から回収し、dt_vz ごとに
                                共有参照柱を進めて区画の排水を出口セルの s%h へ(e 回復まで)。
                                地下水と同じ「swflow の後に s%h から取る」結合。無効なら no-op。§87
sfm_calc                      貯留関数の区画セルの雨を同じ方式で回収し、dt_sfm(既定は毎ステップ)ごとに
                                区画のタンクを進めて流出を出口セルの s%h へ。VZ と区画が重ならないので
                                順序は結果に影響しない。無効なら no-op。§106
paddy_calc                    水田貯留: 水田のセルの雨(水田面積率 × pre·dt/gv。集水面積率 fn_pd_catch があれば
                                (水田面積率 + 集水面積率) × pre·dt/gv。§127.13)を同じ方式で s%h から回収し、
                                種類ごとのタンクの落水(装置則。下流 = セルの地表水深)・越流・減水深を進めて
                                s%h へ戻す(e 回復まで)。双方向では地表の水を矩形換算水深で足し引きし、落水口は
                                両向き、地表の水位が畦畔を越えたら水田を瞬時に満たす(§127.6)。セル単位で帯の
                                中だけ(ハロ交換なし。集水面積の雨を 3 × 3 の近傍の水田へ配るときだけ、配る水深の
                                ハロを 1 回交換して受けた水深を s%pdcr に置く。§127.15)。VZ・貯留関数の区画と
                                重ならないので順序は結果に影響しない。
                                水質と併用するときは水と同じ割合でタンクのプール s%cpn・s%cpd と地表の cq の間で物質を
                                動かし、減水深で出た物質を s%fmpd に記録する(水田の上の雨の物質は後の wq_infil が
                                プールへ入れる。§127.10)。双方向と浮遊砂の併用では、タンクへ入る水の浮遊砂を hs から
                                引いて s%pdsd に記録する(後の geomorph_calc の浮遊砂が田面に積む。§127.11)。
                                無効なら no-op。§127
gwflow_calc_vert              地下浸透(鉛直の段。s%h から s%hg へ。冒頭で凍土係数の更新。浸透量を s%fxg に記録)
wq_infil                      水質の雨の物質の投入(地表に届いた雨 × 濃度。水田の上の分はタンクのプールへ)と
                                浸透の同伴(鉛直の段が記録した s%fxg を読んでゼロに戻し、しみ込んだ水の物質を
                                s%cq から s%cg へ)。次の側方の段が、このステップにしみ込んだ物質も運ぶ。§30.13
gwflow_calc_lat               地下水の側方の段(層1の側方流と湧出・風化基岩層・管路連続体層 s%hgc、末尾で井戸揚水シンク)
saltwater_calc                淡塩2層(地表—地下の交換の淡塩配分・地表重力流・地下塩水 zone・海側境界。
                              塩水の体積の出入りを台帳 salt.csv へ累積する。§146)
wq_calc                       水質(発生源・湧出/ため池の同伴・側方の段の補充の浸透の同伴・Kd 分配・沈降・
                              ダム完全混合プール・水田貯留のタンクのプール・溶解度による
                              析出と析出物の溶解。移流・水平の混合(wq_diff)・川の分散(wq_disp_l、wq_disp_t)の
                              本体は swflow_calc・地下横輸送は gwflow_calc_lat 内。§145・§243)
evap_calc                     蒸発散(h・遮断貯留・hg からの蒸発)
sfm_evap                      貯留関数法の区画セルに残った蒸発散の要求(s%sfe)を区画ごとにタンクから引く
                                (fn_sfm と fn_evap の両方が有効なときのみ。§106.7)
swflow_post                   ステップ確定処理(σ・河道幅有効時の u,v 正規化)
wq_derive                     導出濃度場の更新(確定 h に対して)
geomorph_calc                 地形変化(s%z, s%e 更新+z のハロ交換)
vegloss_calc                  木の流出と倒伏(侵食と倒伏の判定、立っている割合と抵抗に掛ける割合 s%vgf の更新+ハロ交換。
                                ← geomorph の後 = 同一ステップの z を見る。driftwood の前 = 失われた木を同じステップで渡す)
driftwood_calc                流木(発生・構造物での捕捉・停止・再流動・ダム捕捉。← geomorph の後 =
                                同一ステップの z 更新を見た侵食連行。移流自体は
                                swflow_calc 内の advect_scalar が hs/cq と同様に実行。culv_jam = 1 の
                                カルバートの流入口の捕捉は、このステップの目標流量 b%struct%q の符号で
                                取水している側を、大きさで引いた水の割合を決める。§50.8・§50.11)
bldgdebris_calc               家屋破壊・瓦礫(破壊・停止・再流動・ダム捕捉・空隙率の
                                帰還+gv/lm のハロ交換。← driftwood の後 = 同一ステップの
                                hd を荷重に見る。移流は swflow_calc 内)
drifters_calc                 漂流物(着いたら終わり・座礁・動き出し・セルにいた時間の積算。セル局所。
                                ← geomorph の後 = このステップの水深と地盤で判定。移流と広がりは
                                swflow_calc 内の drift_advect。§267)
lavaflow_calc                 溶岩流(噴火口ソース→Bingham 拡散流動→〔温度モードは冷却〕→
                                固化。固化時は s%z 更新と e 回復・ハロ交換まで。z 更新
                                プロセスの末尾。温度モードは気温を meteo から読む)
calcstat                      統計(S 台帳・max 類。決定的総和)
表示・ファイル出力・計測      (collective 判定は全ランク同一に)
エラー判定                    CFL 超過等。全ランクで同一判定・同時 exit
切り上げの合図                dir_result の stop.txt を rank 0 が 1 秒に 1 回探し、答えを毎ステップ全ランクへ配る。
                                見つけたら時間ループを抜けて、下の終了処理へ進む。m_main_all が回す計算だけ(BMI では
                                呼ぶ側が終わりを決めるので見ない)。§279
```

終了処理は各モジュールの dispose を初期化の逆順で呼びます。
**モジュール私有状態の save は dispose 内**で行うのが契約です
(m_state の save より先に走る。§7・契約5)。

## 3. 状態の所有(誰が何を書いてよいか)

| 記号 | 型 | 所有者 | 内容と規約 |
|---|---|---|---|
| p | t_sysparam | m_sysparam | 実行制御。init 後は全モジュール読み取り専用 |
| g | t_geoinfo | m_geoinfo | 地形 z(入力)・粗度 rn・家屋 gv/bb/lm(入力)・樹木・樹林の抵抗の層 veg(:)(C_D·a と上端。入力。§188)・マスク x/sw/rw・格子。原則不変(動的な標高は s%z、動的な空隙率は s%gv/s%lm。g%gv/g%lm の帯は band_shrink で解放)。例外は BMI の P 区分: set_value('rn') が g%rn の帯を上書きする(§77) |
| s | t_state | m_state | **時間発展する場の正本**: h, e(=z+h), u, v, m, n, vv, s%z(計算標高), sd(土層厚), hg(地下貯留), hg2(風化基岩層), hgc(管路連続体層), hss/hgs(塩水層厚), salt_q/salt_cx/salt_cy(地表の底を這う塩水の流れが覚えている辺の流量とセルのベクトル。f_salt_current = 1 のとき m_saltwater が確保し、入れ子は親から子の帯へ渡す。私有 save は saltwater.dat の末尾。§266), hs(土砂), hb(動く底層。z・sd の内数), sf(河床の細粒分の厚さ), bmf/bmdm(混合粒径の交換層の組成と平均粒径。§119), hsk(土石流と混合粒径の併用の、流れの土砂の粒径階ごとの柱。和が hs。m_geomorph_bedmix が確保し、ENC の浅水流が hs と同じ輸送の核で 1 本ずつ運ぶ。私有 save は geomorph_bedmix.dat の末尾。§139), fx/fxz(植生定着度・定着面の基準の高さ), ht(崖錐の厚さ), cq/cg/crs(輸送物質の地表・地下・ため池プール), bp/bpx(輸送物質の表面の蓄積プール。bpx は成分に分けたときの成分 2 以降。§206), hd/wd(流動・堆積流木), wj(構造物に集積した流木。§50.7), dwz(立木の侵食連行の基準の高さ。m_driftwood が確保。fxz と同じく、規定底面運動の変位を m_bedmotion も加える。§219), vgs/vgf/vgz/vgl/vgm(立っている木の割合・抵抗に掛ける割合・侵食を測る基準の高さ・流木へ渡す割合・モーメントの比の期間最大。fn_vegloss のとき m_vegloss が確保して書き、vgz は規定底面運動の変位を m_bedmotion も加える。私有 save は vegloss.dat。§208), hbd/wbd(流動・堆積瓦礫), dfn/dfs/dfw/dft(漂流物の流れている分(柱状量)・座礁と出発前(1 セルあたりの数)・いた時間。fn_drifters のとき m_drifters が確保して書き、dfn と計算の範囲 df_box は m_swflow_enc が進める。私有 save は drifters.dat。§267), gv/lm(空隙率と有効慣性係数。§63), swe(積雪), hi(氷河の氷厚), hl(溶岩厚), hrs(ため池), vzp/vzstore(VZ の台帳 = 回収済み未同期の雨と区画の VZ 貯留の総和。柱の状態 ψ は t_vzflow 私有。§87)、sfp/sfstore(貯留関数法の台帳 = 回収済み未同期の雨とタンクの貯留・遅れ時間の間の移動中の水の総和。タンクの状態と遅れ列は t_sfm 私有。§106)、hpn/hpd/pdv(水田貯留のタンクの種類ごとの湛水深とセル面積基底の貯留。fn_paddy のとき m_paddy が確保。私有 save は paddy.dat。§127)、cpn/cpd/pdfa/pdfc/fmpd(水質と併用するときのタンクの物質のプール・種類ごとの面積率・集水面積率・減水深で出た物質の記録。m_paddy が確保。§127.10・§127.15)、pdcr(集水面積から近傍の水田へ配られた雨の水深。fn_pd_catch のとき m_paddy が確保して毎ステップ書き、水質の m_wq も読む。§127.15)、pdsd(双方向のタンクへ入った浮遊砂の記録。m_paddy が確保・記録し m_geomorph が田面に積む。§127.11)、wvh/wvdir/wvub/wvdw(沿岸の波浪場の診断量 = 波高・平均波向・軌道流速・砕波散逸。方向ビンの状態 E_m(流れの作用ありは作用量 N_m)は t_wavefield 私有。§90)、wvfx/wvfy・wvus/wvvs・wvsp・wver(波→流れ = 外力・Stokes 輸送・波・流れの摩擦の速さ・ローラーのエネルギー。y 成分は流れと同じく南が正。wf_flow >= 1 のときだけ確保。§90)、wvex/wvey・wvae・wvua(波→土砂 = 平均波向の単位ベクトル・軌道の振幅・岸向きの速度。geomorph の f_wfsed = 1 の要求 wv_sed のときだけ m_wavefield が確保して帯±ハロを書く)・wvnub(砕波による渦動粘性 ν_w。swflow の wf_break_visc > 0 の要求 wv_visc のときだけ)・wvub0/wvkb(乱れを含まない u_rms と底面の乱れ k_b。geomorph の f_wfsed_turb = 1 の要求 wv_turb のときだけ。このとき wvub は攪拌の速さ)・sqbx/sqby・sqsx/sqsy(漂砂の推定。m_geomorph が帯に書く。§90)、最大値統計。save/restore は m_state が束ねる(hg2・swe・hi・hb・VZ の柱・貯留関数のタンク等のモジュール私有 save は各 dispose。契約5) |
| sx | t_enc_status | m_swflow_enc 私有 | エッジ流速 uv・流量 mn(前ステップ確定)・mn1(更新中)。他モジュールから不可視。NH の状態(圧力 φ・活性集合・砕波状態・zprev 等)も submodule 私有で、次のステップへ持ち越す値(強制境界の縁の幅・zprev・砕波セルなど)だけをリスタートで保存する(§69.14) |
| r, b, … | 各 t_* | 各モジュール | モジュール私有。各過程の作業台帳・サブモデルの状態も `t_*` の成分として持つ(モジュール変数に状態を置くのは m_swflow_enc 系(7 つの変数群 opt/nhp/bcs/dbr/chn/sct/geo と submodule の私有状態。摩擦の係数の表 m_ffactor の状態も opt の成分 opt%ff。§171.3)・dcp だけで、これらは複数インスタンス時に `*_ctx_swap` で枠へ退避・復帰する。§71)。リスタートは各自の save ファイル(契約5)。例外: m_bedmotion は私有 save を持たず、再開時刻の変位を表から求めて「適用済み」とする(§70) |

プロセス間の結合は「s のフィールドを決まった順序で読み書きする」
ことだけで成立しています。たとえば地下水と浅水流は互いを知らず、
gwflow_calc_vert が swflow_calc の後に s%h を減らし s%hg を増やす、という
**実行順序が結合仕様**です(§2.2 の順序を変えることは物理の変更)。
s%h を変更するモジュールは同じループで s%e = s%z + s%h を回復する
こと(反対称適用・柱状換算などの契約 5 箇条は m_gwflow_bucket の
ヘッダが正本の見本)。s%z を書くのは geomorph・glacier・lavaflow・
bedmotion と BMI の set_value('z') だけで、いずれも「h 不変で e を回復し
z のハロ交換まで済ませる」同じ契約に従います。増分で与える bedmotion は
他の z 更新と同じランで衝突しませんが、set_value('z') は bedmotion 有効時に
拒否します(z の外部生産者は一人。§70)。BMI の変数表は動的で、機能に依存する
状態量(hg・swe・sd・hs・cqc・hi・hl)は「その量を生産するプロセスが有効な
格子」にだけ載ります(m_main の var_state が正本。§76)。

**海域マスクの海セル(g%sw > 0)は「解かない・水位を強制する」セル**です(§23.1):
z は読み込みで 0 に強制され、fn_tide があれば m_tide が毎更新で z・h を書き、
なければ初期条件の h のまま動かない。浅水流・地下水・地形変化・各輸送は海セルを
計算対象から除き、海セルへ出た量(水・土砂・流木・瓦礫・水質)は系外へ消える
(台帳に列があるのは水質 = wq.csv の out_sea_g と、淡塩2層の塩水 = salt.csv。開いた辺の出入りも
out_edge_g・in_edge_g。輸送カーネル advect_scalar が記録場 s%cqx・s%hssx へ積む。§30.9・§146)。
海から陸へ入る水は清水で、水質だけは wq_sea_conc で濃度を持たせられる(海セルを供給元と
する面の濃度。入った量は記録場の列 7 = wq.csv の in_sea_g。§145)。
構造物・取水(ポンプ・カルバート・分水・内部ソースの吸い込み・井戸揚水)は水質だけを
水と一緒に運び(土砂・流木・瓦礫は取水側に残る)、系外へ持ち出した分は
boundary_h と m_gwflow_pump が同じ記録場の列 6 へ積む(wq.csv の out_intake_g。§30.10)。
淡塩2層の地表の塩水層は、既定では取水側に残り、f_salt_struct >= 1 のとき boundary_h が
水と一緒に運ぶ(底層から先に、または混合比で。系外へ出た分は salt.csv の out_struct_m3。§146)。
水位規定セル(&list_bound_stage)も輸送物質(水質・浮遊砂・塩水層・流木・瓦礫)に
とっては系外の水で、swflow_enc がステップ頭と boundary_h の後に柱状量を境界濃度 ×
水深(水質は群ごとの wq_stage_conc、ほかは 0)へ戻す(§30.9)。
統計 S・最大値も海セルを除く。境界セル・構造物セル・ネストの
帯と置換対象には海セルを置けず、初期化で停止する。「解く海」は海域マスクを
使わず、海底地形と f_htype = 2 の通常セルで表す。河口・海岸堤防・機場の吐口の
海側の表し方は users_guide/tide.md と usecases.md。

## 4. 並列化の型(なぜランク数でビット一致するか)

- **j 方向の帯分割**。dcp%js/je = 担当帯、jsh/jeh = 確保範囲(帯±ハロ2。
  逐次版も同じ規則で、帯 = 全域窓)。列は ish/ieh(§80)。
  計算は js..je、全域窓端の縮小は `max(js, jw1+1)..min(je, jw2-1)` 定型(§11)。
  全域窓 jw1/jw2(= g%wy)は領域マスクから求めた行範囲(有効セルの行±1)、
  行ごとの列範囲は g%wx。時間ループの走査・帯分割・総和はこの窓の中だけで、
  全域格子に小さなマスクを置いても毎ステップの負荷は窓の面積に比例する
  (§79。エッジ配列の行コピーや動的開口表の構築も窓に限る)。
- ハロ交換は par_halo_cell(セル場)等。エッジ場はステップ頭に交換済みの
  前ステップ確定値(無印)だけを読む(§7・§8 のバッファ規約)。
- **周期境界(f_bc_n = f_bc_s = 4)はハロ交換の中だけにある**: 格子の両端の 3 行は反対側の
  行の写しで、担当帯は写しを除いた行(`jw1 + dcp%nwrap .. jw2 − dcp%nwrap`)。ハロ交換が、
  両端のランクの間でも(1 ランクなら自分の中で)行を受け渡して写しを埋め直すので、
  計算の側は継ぎ目を知らなくてよい。行を遠くと受け渡す機能と、確かめていない機能は
  初期化で止める(m_boundary_periodic。§272)。
- **総和は par_sum_rows**: 全域窓の行部分和を j 昇順に並べて一括総和する
  ため、ランク数・スレッド数によらず結果がビット一致します。max・整数和は
  順序不変なので allreduce 可(§11)。
- collective(gather/reduce/halo)の実行判定は必ず全ランクで同一に。
  is_root ガードの内側に collective を置かない(§5)。
- 帯確保の配列を渡すダミー引数は assumed-shape+下限指定
  (`a(dcp%ish:, dcp%jsh:)`)。明示形状は行ずれ実バグの元(§12)。
- 列の確保範囲 `dcp%ish/ieh` = マスクの列窓±ハロ(x は分割しないので全ランク
  同一。番兵つき配列は ish−1..ieh+1、エッジ配列は ish−1..ieh)。全域バッファ
  (出力・save)との受け渡しは gather/scatter が窓形の一時で橋渡しする(§80)。

## 5. 機能追加の型(新しいモジュールを書く人へ)

1. **有効化は fn_\* の有無**。"" = 無効(メモリ・CPU 追加ゼロ)、
   "-" = 同じパラメータファイルから読む、ファイル名 = 別ファイル。
2. 排他切替のモデル群(浅水流・地下水鉛直・遮断)は**切替器モジュール+
   手続きポインタ成分**(t_swflow の init/calc/post/dispose が見本)。
   加算的なプロセス群(geomorph の各過程)は**独立フラグの重ね合わせ**。
3. list_* には namelist を読むコードだけを書く。範囲検査・単位換算・
   導出は m_*_init で(§12)。グループの名前は、m_nmlfile の表に 1 行足す
   (§4.8)。
4. 実装契約(反対称フラックス・e の回復・owner-compute・柱状換算・
   私有 save)は m_gwflow_bucket のヘッダ 5 箇条に従う。
5. 検証は CLAUDE.md の規律で: 等価変換 = ULP=0、機能追加 = 無効時に
   既存 reference とビット一致、MPI に触れたら np=1,2,4 一致、確保に
   触れたら -fcheck=all np≥2 を先に。reference の更新は人間の目視後のみ。
6. **物性・校正値には「とりあえず動かす」既定値を置き、採用した既定は
   実行開始時に "(default)" 付きで必ず表示する**(gm_param / dw_param /
   bd_param の型。§62・§50.6・§63.9)。与件そのもの(地形・崩壊深分布・
   建物の場所)は既定にしない。対になる閾値は「両方未指定で両方に既定、
   片方だけなら他方は無効」で明示を尊重する。

## 6. データの流れ(単位・形式の約束)

- 入力: namelist パラメータファイル+ dir_data 下のラスタ
  (text / bil+hdr / GeoTIFF。読み書きとも自前実装で外部ライブラリなし)。
  時刻歴ラスタ(規定底面運動)は「時刻 ファイル名 [窓]」の表で与える。
- 前処理ユーティリティ utils/ は本体の層ではなく libencflow.a をリンクする
  独立プログラム(fault2disp: 断層パラメータ→地盤変位の時刻歴〔Okada、
  経緯度・地理参照〕、river_flowline: 河道マスクを標高の落水線に載せ直す〔§109〕、
  rmdepress_river・calc_catchmentarea・lu2mask など)。
  公開インターフェースを変えたらトップレベル make で追随漏れを検出(§10)。
- 出力: result/ に分布(H0001 等+FILENUMBER.csv。領域マスク X0000 は
  常時出力 §44)、fluxes/・probes/ の CSV、構造物の台帳 dams/・structures/
  (ポンプ・カルバート・分水の流量。§156)、Log.txt、パラメータ控え、
  save/(リスタート)。ParaView 可視化は後処理 utils/out2vtk(§43)。
- 座標・単位: 投影座標系のメートル、行順は北→南、セル番号は 1 スタート。
  計測の実座標指定は x 東向き・y 北向き(§36)。
- 物理量は SI(水深 m、流量 m³/s、降雨のみ慣用で mm/h)。

## 7. 迷子になったときの早見表

| 知りたいこと | 見る場所 |
|---|---|
| 基本方針(開発目的と 14 箇条) | docs/policy.md |
| 設計判断の理由・経緯・実バグ | docs/developer.md(目次)→ docs/developer/NNN.md(§N の本文) |
| 変更時の検証手順・禁止事項 | CLAUDE.md |
| 何と比べて確かめたか(理論・実験・現地の観測。合わない所も) | docs/validation.md |
| 未完了の作業・中期の道標 | docs/handoff.md(目次)→ docs/handoff/<番号>.md |
| パラメータの意味(全項目の索引) | docs/users_guide/params_index.md と各章 |
| namelist の書き方の見本 | examples/List_samples/ |
| 使い方(利用者視点) | docs/users_guide.md・tutorials/・users_guide/usecases.md(現象→機能) |
| 前処理・後処理の道具 | utils/*/README.md(fault2disp・out2vtk 等) |
| 他モデルとの立ち位置 | docs/comparison.md |
| 個別機能の設計文書 | docs/*_plan.md(geomorph・debris・splash・glacier・boundary・geotiff・gwconduit・swi・driftwood・drifters・lava・landslide_tsunami・nonhydrostatic・bedmotion・bmi〔実装済み。設計解説と実績の記録として保持〕、delta〔河口デルタ形成の試行の記録。構成法・結果・機構の議論・他モデルとの対応〕、lake・wq_metal・xwindow・meander・wave・vz・mountain_stream・wavefield・landslide_dam・woodjam・mixed_sediment・paddy・drifters〔検討メモ。meander = 蛇行発達・側岸侵食・流砂方向補正の段階計画、wave = 波浪による沿岸漂砂と攪拌(弧状・カスプ状デルタ)、vz = 谷(2023)の鉛直不飽和浸透(VZ)流出モデル = 共有参照柱の 1 次元 Richards。2026-10-26 合意・段階実装中、mountain_stream = 山地渓流の地形発達(流水による岩盤下刻・被覆・研磨と深さ依存クリープの段階計画。2026-10-27 合意・段階実装中)、wavefield = 沿岸の波浪場(代表周波数・方向分割の位相平均の作用量平衡)と波・流れ・土砂の連成。2026-10-27 合意・段階実装中、landslide_dam = 天然ダム例題(豪雨→斜面崩壊→土石流→天然ダム→決壊洪水)に要る連成の点検と追加機構の設計。2026-10-29 起案、2026-11-22 再開・合意・段階実装中、woodjam = 流木の集積(橋・透過型堰堤・カルバートでの捕捉)と流れへの作用の実装方法の比較と試作。2026-11-12 起案・同日合意、第 1 段は実装済み(developer.md §50.7)、mixed_sediment = 混合粒径(粒径階 × 交換層 1 枚・下層 1 枚。方針 6 の例外。2026-11-22 合意、段 1 の掃流砂は 2026-11-23 に実装 = developer.md §119)、paddy = 水田貯留と田んぼダム(水田の貯留と落水口の流出抑制)のサブグリッドのタンク(段 1)・その双方向化(二室化)と区画の解像の設計・文献。2026-11-24 起案・同日合意、段 1〜段 4(表現 A・B、例題、水質・土砂・集水面積率)は実装済み(developer.md §127)、drifters = 漂流物(船・車・コンテナ)の行き先を確率の分布で出すモデル(水と同じ速さの密度 + 広がり + 座礁)の設計、止まった船の抵抗、船の速度を別に解く形と方針 5 の例外の文案。2026-12-30 起案・合意待ち〕)・channel_model.md。家屋破壊・瓦礫は plan を消し込み済みで developer.md §63 が正本。非静水圧は developer.md §69、規定底面運動は §70 が規約の正本 |
| 「まず動かしてみる」最小入力と型別の推奨値 | users_guide/geomorph.md・driftwood.md・bldgdebris.md・gwflow.md・forcing.md(遮断・蒸発散・積雪)・glacier.md・lavaflow.md の各「パターン別の推奨値」、wq.md「物質別の代表値」(根拠は developer.md §62・§50.6・§63.9・§64〜§67。共通ヘルパは m_util の param_default)。既定値を置かない章(浅水流・河道・境界・潮位・初期条件・地理情報の粗度・淡塩・SWI・構造物・計測・降雨)と、降雨流出の組み方を選ぶ章(runoff.md)にも「とりあえず動かしてみる」最小入力と型別の目安表がある |
| モジュール実装の作法 | src/m_gwflow_bucket.f90 のヘッダ |
| ビルドの仕組み | make.inc・docs/install.md・§1/§3 |
