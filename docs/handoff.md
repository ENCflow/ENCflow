# ENCflow 作業引き継ぎメモ(チャット移行用)

設計・規約・実バグの記録の正本は開発記録(目次 developer.md、本文は docs/developer/NNN.md)。
基本方針は policy.md、全体の案内図は architecture.md。このメモは「現在進行中・未完了の項目」だけを書く。
完了したら消してよい(他の文書から参照されている完了済みの調査記録だけは
末尾の節に残す)。2026-10-30 に全体を整理し、完了した経過は developer.md の
各 § に任せて、残りの項目だけにした。

本書は目次で、項目の本文は 1 項目 1 ファイルで docs/handoff/<番号>.md に置く(00y なら
[handoff/00y.md](handoff/00y.md))。公開準備と中期の道標も docs/handoff/ の別のファイルにある。
全体を通して読まず、下の一覧から、いまの作業に関わる項目だけを開く。

## 書き方

- **項目番号は識別子**。ほかの文書から「handoff 00y」の形で引用される。番号は付け直さず、使い終わった番号を
  別の項目に使わない(過去の記録の「handoff 00y」の指す先が変わるため)。
- **新しい項目**: 使っていない番号で docs/handoff/<番号>.md を起こす。1 行目は「<番号>. **題名** — 本文」の形。
  下の一覧の該当する節に同じ題名で 1 行足す(150 字を超える題名は、先頭を残して「…」で縮めてよい)。本書に
  項目の本文を書かない。
- **完了したら**: その項目のファイルと一覧の行を消し、経過は開発記録の該当する節に書く。他の文書から参照されて
  いる調査の記録だけは残し、一覧の行を「完了した調査の記録」へ移す。
- **大きさ**: 1 つのファイルが 200 KB を超えそうなら項目を分ける(Markdown は 400 KB まで。CI)。
- **検査**: tools/devdocs/check.py の handoff が、一覧とファイル・1 行目の番号・題名の一致を照合する。
- **分割前の履歴**: 本書は 2026-11-22 まで 1 ファイル(約 340 KB)だった。分割前の最後の版はコミット 0bad327 の
  docs/handoff.md で、`git log 0bad327 -- docs/handoff.md` でたどる(分割の記録は developer.md §116.7)。

## 現在の到達点(要約。2026-12-17)

- MPI 化は完了・検証済み: 帯分割+ハロ交換(案A)、確保縮小(第二段)、
  静的データの帯化(方式a・2点縮小)、m_record の点集約、決定的リダクション、
  領域マスクの窓への確保の縮小(§79〜§83)。
  検証の柱 =「np=1,2,4 が逐次 reference に ULP=0」+「-fcheck np>=2 を先に回す」
  (2026-12-14 から、既定のビルドは浮動小数点の値を変える最適化を使わない OPT = strict で、
  逐次↔MPI のビルド間も一致するので、どちらも reference と完全一致で照合する。§9・§169。
  それまでは -Ofast が既定で、厳密なビット検証は -O2 厳密数学で行っていた。§28.3・§63.6)。
  毎 push の CI(ci.yml)と夜間の Nightly(nightly.yml。逐次・np=1,2,4・-Og -fcheck=all の
  逐次と np=2・BMI・gfortran 14・OPT = fast・ほかのジョブが回さない残りの検証ケース)が回り、
  `Run.sh` を持つ検証ケースはどれもいずれかのジョブで回る(§10)。
- 動的状態化: s%z(計算標高。g%z = 入力地形。帯で持つ §81)に加え、
  空隙率 s%gv / 有効慣性係数 s%lm(§63.1。変更は m_state_set_gv 経由で
  体積保存)。
- 物理プロセスモジュール: 浅水流(ENC/STG。1 層非静水圧 §69)、河道・堤防・
  構造物族(ポンプ・カルバート・分水・ダム/湖沼)、降雨・遮断・蒸発散・気象、
  2 層地下水+管路連続体+井戸+凍土+鉛直不飽和浸透 VZ(§87)+貯留関数法の区画流出(§106)、
  淡塩 2 層(構造物による塩水層の転送 §146)、水質(塩分を物質として追う §145)、
  積雪・融雪、氷河、土砂・地形変化(creep/fluvial/suspend/wash/splash/debris/
  bedslide/rockfall、蛇行・河岸侵食・定着 §84、溶食 §86、岩盤下刻 §89、混合粒径 f_bedmix §119)、波浪
  (沿岸漂砂 fn_wave §84.15、沿岸の波浪場 §90)、規定底面運動(断層津波 §70)、
  溶岩流、流木、家屋破壊・瓦礫、土壌雨量指数、田んぼダム fn_paddy(§127)、多段ネスティング(§71〜§75)と
  BMI(§73・§76・§77)。時間中心のフラグ f_time_center(§166。既定 0)。有効化は fn_* の有無、無効時はメモリ・CPU ゼロ追加。
- 「まず動かしてみる」既定値方針: geomorph(§62)・流木(§50.6)・家屋破壊・
  瓦礫(§63.9)・地下水(§64。sd0 の既定 1 m を含む)・積雪と氷河(§65)・
  遮断・蒸発散・溶岩流(§66)は物性・校正値に既定を持ち、採用値を
  "(default)" 付きで表示。型別の推奨値は各ガイド章の「パターン別の推奨値」。
  wq は物質依存のため既定を置かず「物質別の代表値」表(§66)。与件
  (強制場・境界・構造物諸元・分布ファイル・噴火口・井戸)には既定を置かず、
  それらの章(浅水流・河道・境界・潮位・初期条件・地理情報の粗度・淡塩・
  SWI・構造物・計測・降雨)には「とりあえず動かしてみる」最小入力と
  型別の目安表を置いた(2026-10-01。日英)。潮位は titype 未指定 = 固定
  潮位 0 m の既定(§67)で空の &list_tide が最小入力。
- 河道水理(fn_channel。§17・§18・§26・§68.9〜§68.33): 堤防(壁は天端が
  両側地盤より高いエッジだけ、堰越流に追い越し禁止上限)、開口補正、
  サブグリッド幅(壁なし=自然河岸は動的開口+動的通水率 cwxd)、σ 断面
  (天端固定 D(t)、濃度 hs/vh)、幅河道終端の出口規則。等流ベンチマーク
  test/bendloss(軸・対角・折れ線 × W × 矩形・σ)が Manning 解析値に一致、
  リスタート往復ビット一致、np=1,2,4 ULP=0。測線計測は ENC でエッジ流量
  方式(§24.2。観測者規律 §24.1 の最初の適用)。
- 利用者向け文書: ユーザーガイド(章と解説ページ。日英ミラー)+全パラメータ索引+
  注釈付き namelist 見本(List_samples 日英)+チュートリアル(wave・chichibu・bmi)+
  例題。日英の更新漏れ・索引と namelist の突合・設定例と宣言の一致は CI(i18n.yml)が
  検査する(§34.2・§35.1)。理論解のある挙動は test/<case>/Check_*.py で検定する
  (方針 13)。
- 移流項(developer.md §68・docs/advection_design.md): 既定は運動量保存形+
  MUSCL(f_advection_scheme = 3。2026-10-03 昇格)。斜め副格子モードは側方面の
  反対偶奇リンク結合で減衰(§68.36)、片側しか無い面はその 1 本が面と同程度の
  深さ(1/2〜2 倍)のときだけ使う(§68.37 の壁面扱いは壁沿いの行で発散 →
  §68.39 で水深の切り分けに改定、2026-10-18)。スカラー輸送もリンクごとの MUSCL が既定
  (§78)。設計の解説と論文化メモは advection_design.md(図は docs/figs/guide)。
  2026-11-21 に深くて遅い隣のセルの扱いの 4 つの値を既定にした(`f_advection_donor` = 4・`f_advection_bend` = 2・
  `f_advection_lateral` = 2・`f_dry_head_cap` = 4。§114。設計は §102・§110・§112・§113)。
  チュートリアルの README の数値は既定のビルド(strict)の結果に直してある。図は描き直していない(00bn。chichibu の
  Step 6 の 3D 図は 00z)。例題の回し直しは 00bn。
- 公開: v3.0.0(2026-10-25。Zenodo の版 DOI)。CSDMS モデルリポジトリへ提出済み
  (2026-10-29)。

## 未完了・検証待ち

- [00x](handoff/00x.md) 河道の平坦区間(窪地処理の跡)の解消: 新しい utils・新しい例題(2026-11-17。利用者の提案。developer.md §111)
- [00z](handoff/00z.md) 既定の切り替え: `f_advection_donor` 3 → 4・`f_advection_bend` 1 → 2・`f_advection_lateral` 1 → 2・`f_dry_head_cap` 3 → 4(2026-11-21 に切り替えた。developer.md §114)の残り
- [00y](handoff/00y.md) 移流項の設計のやり直し: 深くて遅い隣のセルの扱い(2026-11-18〜19。developer.md §111.14・§111.15・§112・§113。4 つの値は 2026-11-21 に既定になった = §114)の残り
- [00aa](handoff/00aa.md) 非静水圧 + MUSCL(`f_nonhydrostatic = 1`・`f_advection_scheme = 3`)で、壁ぎわの行に短い波が育つ(2026-11-20 発見。developer.md §113.9 (6)。未調査。4 つの値・既定の切り替えとは別の件 = 利用者の決定)
- [00ab](handoff/00ab.md) 波浪場(`f_wf_current = 1`)の準定常の反復が、逆流の上で発散する(2026-11-20 発見。developer.md §113.9 (8)。未調査。今の既定でも起きる)
- [00bs](handoff/00bs.md) 流れの壁が鏡映の線にならず、対称性で半分にした領域で流れと連成すると全体と一致しない(2026-12-19。test/wfreflect で発見。developer.md §90.27。保留: 流れの鏡映の境界は費用に見合わないので今は足さない = 利用者の決定。§90.28)
- [00ae](handoff/00ae.md) 混合粒径(粒径階 × 交換層。方針 6 の例外。2026-11-22 合意)の段階実装。段 1(掃流砂 f_bedmix)は 2026-11-23、段 2a(浮遊砂の結合・プローブの Dm・組成からの D84)と段 2b(崩落・クリープ・沿岸漂砂の組成)は 2026-11-24、段 2c-1(土石流との併用)は 2026-11-27、段 2c-4(土石流の式の侵食を動ける粒径階に限る選択子)は 2026-11-28 に済み、段 2c の残りと段 3 が残り
- [00af](handoff/00af.md) 1 層非静水圧の段波で分かった 2 つの挙動: 壁ぎわの 2 行で波の山が低い・砕波スイッチは一度掛かると静水圧の段波になって外れない(2026-11-25 発見。developer.md §124。(1) は未調査)
- [00ag](handoff/00ag.md) 管路連続体層: 1 セル幅の幹線の通水能・1 セルに流量を集める吐口の頭打ち・機場の時刻の履歴(2026-11-25。例題 coastal_compound_flood の作成で見つかった。developer.md §125)
- [00ah](handoff/00ah.md) 例題 examples/snow_avalanche(2026-11-25 作成。沢を下る流れ型雪崩の走路の雪の連行と誘導堤)の残り
- [00ai](handoff/00ai.md) 田んぼダムの評価機能 fn_paddy(2026-11-24 合意。docs/paddy_plan.md、developer.md §127)の残り
- [00ak](handoff/00ak.md) 例題 examples/confluence_backwater(2026-11-26 作成。合流点の背水による支川の氾濫と、粗い格子・合流の形の確かめ)の残り
- [00an](handoff/00an.md) 例題 examples/coarse_channel(2026-11-26 作成。粗い格子で川を表す表し方と通水の精度の系統的な確かめ)の残り
- [00ap](handoff/00ap.md) 塩分を水質の物質として追う追加(水平の混合・析出と溶解・海から入る水の濃度・蒸発散の時系列入力)と、時間の圧縮(2026-11-28。developer.md §145)の残り
- [00aq](handoff/00aq.md) 淡塩2層の塩水の台帳 salt.csv・構造物による塩水層の転送 f_salt_struct・底層重力流の受け側の上限(2026-11-28。developer.md §146)の残り
- [00as](handoff/00as.md) 例題 examples/toce_urban(2026-11-28 作成。Toce 川模型の市街地の洪水実験と格子の大きさ・向きへの依存)の残り
- [00at](handoff/00at.md) 家屋の空隙率の連続式(2026-11-28 に辺の流量へ辺の通過率を掛ける修正をした。developer.md §148)の残り
- [00au](handoff/00au.md) 淡水レンズの検定・例題(2026-11-30 作成。developer.md §149)の残り
- [00av](handoff/00av.md) 掃流砂の 3 件の修正(2026-12-01。developer.md §152)の残り
- [00ay](handoff/00ay.md) 沿岸帯水層の潮汐応答と地下ダム(2026-12-01。developer.md §154・§155)の残り
- [00dk](handoff/00dk.md) 薄い止水壁 f_gwwall の残り: 壁を通った水の量の出力、格子によらない越流の抵抗、土層より下の壁(2026-12-25。developer.md §235)
- [00az](handoff/00az.md) 地下空間の浸水(階を並べた格子と階段の堰・構造物の流量の台帳・カルバートの堰の係数。2026-12-01。developer.md §156)の残り
- [00ba](handoff/00ba.md) 河床交換能の漏水係数形 f_gwbed = 2 と洪水による河岸貯留の検定 test/gwbank(2026-12-02。developer.md §157)の残り
- [00bb](handoff/00bb.md) 例題 snowmelt_frost(融雪・凍土と春の出水。2026-12-02。developer.md §159)で見えた凍土・積雪のモデルの限界
- [00bc](handoff/00bc.md) 川の立体交差(底樋・水路橋)のガイド(2026-12-02。developer.md §161)の残り
- [00bd](handoff/00bd.md) 例題 retention_basin・detention_infiltration と検定 test/gwmound(遊水地・雨水貯留浸透。2026-12-02。developer.md §162)の残り
- [00bf](handoff/00bf.md) 検証ケースの README を図と数式で書き直す作業(2026-12-04。developer.md §35.19)で見つかったこと
- [00bj](handoff/00bj.md) 時間中心のフラグ `f_time_center`(2026-12-05。developer.md §166)の残り: 既定を見直すときの材料、警告と回帰ケースの残り、段波、確かめていない組み合わせ
- [00bk](handoff/00bk.md) 非静水圧の鉛直加速度の移流項 `f_nh_advection`(2026-12-04。developer.md §165.7〜165.9)の残り
- [00bm](handoff/00bm.md) 弱く砕ける波状段波: 非静水圧のまま波の山の砕波を渦粘性で減衰させる案(砕波スイッチの置き換え。developer.md §165 の案 C)
- [00bn](handoff/00bn.md) リファクタリングの残り(developer.md §167〜§172): 段 1 基準ビルドの移行(手順 (4) とチュートリアルまで済み。残りは例題の回し直し)・段 3 写しの統合(済み。残りは速さと、ほかの写し)・段 4 m_swflow_enc.f90 の整理(済み。残りは写しのまとめ直し)
- [00bt](handoff/00bt.md) 例題 examples/tsunami_harbor(2026-12-18 作成。港に入る津波の水理実験の流れと地形変化。developer.md §181)の残り
- [00db](handoff/00db.md) 放射の辺が幅の狭い水路で波を反射する(2026-12-22。developer.md §213.5)
- [00cw](handoff/00cw.md) 放射条件の辺から、時間変化する入射波を入れる(2026-12-23 提案)
- [00cx](handoff/00cx.md) 津波による土砂の巻き上げと堆積の残り(奥へ運ばれる砂の量・濃度分布の遅れ・粒径階ごとの浮遊砂。2026-12-22。2026-12-23 に §214 を反映。developer.md §214・§212・§213)
- [00bu](handoff/00bu.md) 浮遊砂の二次流の輸送 susp_secflow と、急な湾曲での飽和 sec_sat・濃い浮遊砂の上限 susp_cmax(2026-12-19。developer.md §182・§183)の残り
- [00bw](handoff/00bw.md) Kd 二相分配で、浸透で干上がるセルの粒子態が地下へ入る(2026-12-20。水質の章の点検で発見。developer.md §187.4)
- [00bv](handoff/00bv.md) 樹木・樹林の抵抗(水害防備林・河道内樹林・海岸林と津波。2026-12-19 合意。docs/vegetation_plan.md)の残り
- [00by](handoff/00by.md) 乾いた床へ進む前縁が理論解より遅い(8 近傍の ENC。2026-12-20 に例題 breach_forest で見つけた。developer.md §191.5・§194)
- [00bx](handoff/00bx.md) 段を落ちた先が空のセルへの流量が限界流の 4 割に絞られる(常に空の水位規定セル η = −999 の段落ち。2026-12-20 に例題…
- [00cb](handoff/00cb.md) 地下水の側方流の過大流出の抑制がエッジごとで、セルの流出の合計を抑えない(2026-12-20。地下水の章の点検で発見。developer.md §192.5)
- [00cc](handoff/00cc.md) 管路連続体層の層間交換(gwc_leak_layer)に水頭の等化の上限がない(2026-12-20。地下水の章の点検で発見。developer.md §192)
- [00bz](handoff/00bz.md) 井戸揚水の終了時の総括(demand・pumped)の全ランクの集約が決定的な総和の規律に合っていない(2026-12-20。地下水の章の点検で発見。developer.md §192)
- [00ca](handoff/00ca.md) セル一覧と時系列のファイルの汎用の読み込み(read_cell_file2・read_val_file2)が、末尾の空行で読み込みの誤りになり、時刻の昇順を確かめない(2026-12-20。地下水の章の点検で発見。developer.md §192)
- [00di](handoff/00di.md) 帯水層の揚水: 遅れて抜ける水と、実際の井戸の水位の出力(2026-12-24。例題 examples/pumping_test で見えた限界。developer.md §228)
- [00cd](handoff/00cd.md) 方針 14(文書を ENCflow の外でも通用する解説として書く。policy.md。2026-12-20 制定)の既存の解説ページへの遡及
- [00cl](handoff/00cl.md) 案 A' と修正 X(湛水の下の満ちたセルの補充と浸透の残容量の単位。2026-12-21。developer.md §198.7)で変わった例題の README の数の書き換え
- [00cn](handoff/00cn.md) examples/tower_karst の基準面の 2 構成の回し直し(崩落の測り方 rf_iso = 2 と dissol_src = 5 の修正を合わせた実行ファイル。2026-12-22。main の取り込み)
- [00co](handoff/00co.md) 段を越える・落ちる流れの f_overfall を既定にするか(2026-12-22。developer.md §201)
- [00cq](handoff/00cq.md) 通過幅の動的な振り替えの塞がり率が、乾いたセルでは地盤の差の符号だけで 0 か 1 に跳ぶ(2026-12-22。developer.md §201.11)
- [00cr](handoff/00cr.md) 水質の例題 examples/street_washoff・examples/canal_tracer・examples/first_flush・examples/spill_intake・examples/missouri_dye(developer.md §202・§204・§216・§236・§245)の残りと、次の候補
- [00da](handoff/00da.md) 仮想壁面の全壊した破堤口に残っていること(2026-12-25。流れと土砂の扱いは実装済み。developer.md §226・§242・§254・§255)
- [00de](handoff/00de.md) 壁の角の規則(`f_opening_dynamic = 4`)を既定にするかどうかと、規則で直らない口(2026-12-24。規則は実装済み。developer.md §231・§232)
- [00dl](handoff/00dl.md) 区間流入の水深に応じた配分(inflow_dist = 1・2)が、速い川で均等な配分に戻る(2027-01-02。検証ケース test/inflowdist で発見。利用者の判断待ち。developer.md §283.29)
- [00dm](handoff/00dm.md) 水質の輸送の数値拡散を減らすか、川の分散の残り(2026-12-25。developer.md §237.6・§243.7)
- [00do](handoff/00do.md) 例題 delaware_tide の計算の範囲から、潮の入らない低地を外す(2026-12-25。developer.md §249.5)
- [00dr](handoff/00dr.md) 横に並んだ河道のセルが、川の水面の面積(貯留)を実際より広く数え、洪水の先端が遅れる(2026-12-25。利用者の判断待ち。developer.md §248.6)
- [00ds](handoff/00ds.md) 陸の小さいくぼみや土手の内側にたまって動かない水を、セルごとの深さで与える設定(2026-12-25。例題 examples/teton_dam で見えた限界。developer.md §248.7)
- [00du](handoff/00du.md) 移流項: 斜めのエッジの側方面の新しい数え方(f_advection_diagonal = 1)に残っている弱点と、既定にするときに要る作業(2026-12-26。選択肢としては実装済み。既定は 0 のままと決めた = §259.11。developer.md §251・§252・§259)
- [00dt](handoff/00dt.md) 移流分散方程式の入門ページの参考文献のうち、原典を見ていないもの(2026-12-25。developer.md §250.4)
- [00ec](handoff/00ec.md) セルより狭い川(`fn_width`)の、開いた辺での掃流砂の量(2026-12-27。利用者の判断待ち。developer.md §152.14)
- [00dz](handoff/00dz.md) 漂流の見本 bmi/python/drift_bodies.py・drift_ships.py の残り: 車両への拡張、実験と合わない所(2026-12-27。developer.md §258・§261)
- [00ee](handoff/00ee.md) 波浪場の土砂(`f_wfsed = 1`)の残り: 行の間の差が育つと、側方 Neumann の辺から水が入り続けて止まる件と、既定の係数では浜が戻らない件(2026-12-27。developer.md §263.5・§265.6)
- [00eg](handoff/00eg.md) 土砂・地形変化の入門ページ群の参考文献のうち、原典を見ていないもの(2026-12-27。developer.md §263.6)
- [00ep](handoff/00ep.md) ENCflow の全体像とプログラムの構造のページの残り: 論文(GMD)に使う図、要旨だけで確かめた文献(2027-01-01。developer.md §282)
- [00eo](handoff/00eo.md) 用語集の言葉に、まだ合わせていない所(2027-01-01。developer.md §280.6)
- [00em](handoff/00em.md) 降雨流出の入門ページの参考文献のうち、本文を読んでいないもの(2026-12-31。developer.md §278.9)
- [00el](handoff/00el.md) 適応的ルンゲクッタの途中の段が、海のセルと水位規定セルの水位を動かす(不具合。2026-12-31。例題 delta で発見。利用者の判断待ち)
- [00ek](handoff/00ek.md) 沿岸の波と流れの入門ページの参考文献のうち、要旨だけを読んだもの(2026-12-31。developer.md §275.8)
- [00eq](handoff/00eq.md) 4 段の再計算 `f_adaptive_runge` の既定を 0 に変えた後に残る、計算し直し(reference 18 ケース・検証ケースと教材の値・例題)。利用者の指示で、`f_opening_dynamic = 4` を既定にするかどうかの決定を待って、1 回で行う。先頭の粘性 `f_bore_visc` の既定を見直すときの材料も置く(2027-01-02。developer.md §283)
- [00eh](handoff/00eh.md) 漂流物の行き先の確率(fn_drifters)の残り: 第 2 段・第 3 段、別の実験での確かめ(2026-12-30。developer.md §267、docs/drifters_plan.md)
- [00er](handoff/00er.md) 非静水圧の補正の残り: 開いた辺の近くの短い波、割合の知らせの限界、以前の解きかたのままの例題(2027-01-02。developer.md §69.15・§69.16)
- [00en](handoff/00en.md) 再開が通しの計算と一致しない場合(双方向のネスティング)と、波の露出度の伝わる遅れ(2027-01-01。developer.md §69.14・§84.27)
- [00w](handoff/00w.md) 移流項: 屈曲直後の辺の風上値(f_advection_bend)、濡れた谷壁の辺による側方面の減速と合流の損失(f_advection_lateral)、…
- [00v](handoff/00v.md) 秩父の河道マスクを標高の落水線に載せ直した(2026-11-13。利用者の指摘と決定「河道マスクは、全ての解像度で 落水線ベースで。ただし、元のファイルは保存しておく」。developer.md §109)の残り
- [00s](handoff/00s.md) 流木の集積(構造物での捕捉・集積と流れへの作用。2026-11-12 合意・第 1 段と第 2 段を実装。 developer.md §50.7・§50.8、docs/woodjam_plan.md)の残り
- [00u](handoff/00u.md) 濡れた河岸に接する河道の 2 つの性質(2026-11-12 に例題 bridge_wood_jam の準備で切り分けた。developer.md §50.9。…
- [00t](handoff/00t.md) ENC の家屋の抗力項の次元の誤り(2026-11-12 調査・修正。developer.md §107)の残り
- [00q](handoff/00q.md) examples/source_area(2026-11-10 作成。2026-11-11 に出口を移し、同日に基本の側方の透水係数を 36000 mm/h に変えた。山地流域の流出寄与域の発達と縮小)の残り
- [00p](handoff/00p.md) 浅水方程式の入門ページと `f_govequation = 1` の呼称(2026-11-11。developer.md §105)の残り
- [00o](handoff/00o.md) examples の監査(2026-11-08。chichibu を除く README のある 31 例題)の残り
- [00m](handoff/00m.md) 拡散型プロセスの 4 近傍の異方性(developer.md §96、landslide_tsunami_plan.md §11.1。2026-11-05 合意)の残り
- [00l](handoff/00l.md) 急勾配の摩擦と水平流速・斜面方向の流速の扱い(2026-11-04 に解説 docs/steep_slope_design.md を作成し、2026-11-05 にユーザーガイド users_guide/steep_slope.md へ移した。…
- [00f](handoff/00f.md) BMI チュートリアル tutorials/bmi(2026-10-24 新設)の残り
- [00r](handoff/00r.md) 貯留関数法の区画流出 fn_sfm(2026-11-11。developer.md §106)の残り
- [00h](handoff/00h.md) 鉛直不飽和浸透(VZ)流出モデル fn_vz(2026-10-26。docs/vz_plan.md、§87)の残り
- [00c](handoff/00c.md) 方針 13(説明責任。policy.md。2026-10-24 制定)の既存部分への遡及
- [00d](handoff/00d.md) 河口デルタ形成の試行(2026-10-20〜21。docs/delta_plan.md)の残り
- [00e](handoff/00e.md) 波浪による沿岸漂砂 fn_wave(2026-10-22。docs/wave_plan.md、§84.15)の残り
- [00](handoff/00.md) 移流項の改良(developer.md §68。設計の正本 docs/advection_design.md)の未追跡事項
- [0c](handoff/0c.md) コンパイラ・精度の確認(2026-10-30 に各項目から集約)
- [1d](handoff/1d.md) 河道関係の残課題(整理 2026-10-04)
- [1e](handoff/1e.md) 構造物族(&list_struct_*。§15・§22)の残検証
- [1g](handoff/1g.md) 潮位境界 m_tide(2026-08-08 実装。仕様は developer.md §23)の残検証
- [1h](handoff/1h.md) 計測(実座標指定 §36・フラックス測線 §24)の残項目
- [1j](handoff/1j.md) 土石流・地滑りモデル(f_debris/f_release/f_slide。2026-08-09 実装。 developer.md §28、docs/debris_plan.md)の残作業
- [1k](handoff/1k.md) 流木モジュール(fn_driftwood。2026-08-21 実装。developer.md §50、 docs/driftwood_plan.md)の残作業
- [1i](handoff/1i.md) ダム・湖沼(&list_struct_dam。族の第四号。§22「ダム・湖沼への一般化」、 lake_plan.md)の残検証・第2弾
- [1r](handoff/1r.md) 土壌雨量指数 m_swi(fn_swi。2026-08-20 実装済み。developer.md §49。旧番号 1k)の残項目
- [1s](handoff/1s.md) 蒸発散(§27。2026-08-09 実装。旧番号 1k)の残項目
- [1l](handoff/1l.md) 水質(負荷流出)m_wq(§30。2026-08-09 実装)の残項目
- [1n2](handoff/1n2.md) 石灰岩の溶食 f_dissol(§86。2026-10-21 実装。docs/karst_plan.md)の残項目
- [1n](handoff/1n.md) 長期地形変動(§32。2026-08-10 実装)の残項目
- [1o](handoff/1o.md) 海岸堤防(仮想壁面の海岸応用。§17.1。2026-08-10 実装)
- [1p](handoff/1p.md) ParaView 可視化 utils/out2vtk(§43。2026-08-16 実装)の残項目
- [1q](handoff/1q.md) 氷河 m_glacier(§45。2026-08-16 実装)の残項目

## 公開準備(方針の正本は developer.md §34)

- [公開準備](handoff/publication.md)
- [00bo](handoff/00bo.md) リポジトリの取り方の残り(部分取得 get.sh。2026-12-14。developer.md §34.6・§34.7・§34.13・§34.14): 図の縮小・文書の大きさの数字・CI の取得・リリースの zip

## 中期の道標(着手順は実測次第)

- [中期の道標](handoff/roadmap.md)

## 完了した調査の記録(他の文書から参照されるため残す)

test/tracer の README(日英)と設定ファイル(param*.txt・reference/param.txt)のコメント、docs/advection_design.md §7、
developer.md §68.36・§68.40 が下の 00a を、developer.md §78 が 00b を参照している。どちらも作業は完了済み。

- [00a](handoff/00a.md) examples/levee_breach(解像堤防の破堤。2026-10-13 新設)で見つかった要確認事項
- [00b](handoff/00b.md) スカラー輸送(advect_scalar)の数値拡散の計測と MUSCL 化(2026-10-13 完了。 developer.md §78、test/tracer)
