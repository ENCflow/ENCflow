# ENCflow 開発者向けメモ (developer.md)

コードから読み取れない「なぜ」を記録する。形式は「決定事項+理由+落とし穴」。
設計判断をしたら、記憶が新しいうちに記録すること。

本書は開発記録の目次で、§1 以降の本文は節ごとに docs/developer/NNN.md に置く(NNN は節番号を
3 桁にしたもの。§68 なら [developer/068.md](developer/068.md))。プロジェクト基本方針(旧 §0)は
[policy.md](policy.md) に独立している。記録は全体を通して読むものではない。下の「テーマ別の索引」で
「現行」から読み、経緯は必要なときだけ読む。

---

## 0. プロジェクト基本方針(docs/policy.md へ移した)

基本方針(開発目的と 14 箇条)は [docs/policy.md](policy.md) にある(英訳は
[docs/en/policy.md](en/policy.md))。「developer.md §0」「§0 方針 N」という引用は、policy.md の
方針 N を指す。

## 引用と記録のしかた

- **節番号は恒久の識別子**。他の文書・ソースのコメントからは「developer.md §N」「developer.md §N.M」の形で
  引用する(§N の本文は docs/developer/NNN.md、§N.M はその中の見出し「### N.M」)。番号は付け直さない。
  節の中から他の節を指すときは「§N」だけでよい。
- **節の新設**: いまの最後の番号の次の番号で docs/developer/NNN.md を起こす。1 行目は「## N. 題名(日付 …)」。
  下の「全節の一覧」に同じ題名で 1 行足し、「テーマ別の索引」の該当するテーマの「記録」に番号を足す
  (既定や設計を変えたら「現行」も直す)。本書に節の本文を書かない。
- **既存の節への追記**: その節のファイルの末尾に小節(### N.M)を足す。ほかの節のファイルに書かない。
- **大きさの目安**: 1 つの節のファイルが 200 KB を超えたら、そこへは追記せず新しい節を起こし、元の節から
  参照する。GitHub が Markdown を表示できるのは約 500 KB までで、CI はリポジトリ内の 400 KB を超える
  Markdown を不合格にする。
- **検査**: tools/devdocs/check.py(CI の i18n.yml)が、目次とファイル名・見出しの一致、引用の解決、
  Markdown の大きさを照合する。
- **分割前の履歴**: 本書は 2026-11-22 まで 1 ファイル(約 2.8 MB)だった。分割前の最後の版はコミット
  619cb1f の docs/developer.md で、行ごとの履歴は `git blame 619cb1f -- docs/developer.md`、変更の履歴は
  `git log 619cb1f -- docs/developer.md` でたどる(分割の記録は [§116](developer/116.md))。

## テーマ別の索引

テーマごとに、まず読むところ(現行)と、設計と経緯の記録を並べる。「現行」は、いまの仕様を書いた
利用者ガイドの章と、現在の既定・設計を決めた節(小節)。経緯は必要なときだけ読めばよい。記録は
番号順で、1 つの節が複数のテーマに出ることがある。§N.M のリンク先は §N のファイル(小節は見出しで探す)。

### 規約・基盤(コードを変える前に読む)

- 現行: [§1](developer/001.md)〜[§14](developer/014.md)(実数精度・単一ソース MPI・ビルド・エラー処理・is_root・文字列・状態変数の時刻と save/restore・OpenMP の決定性・コンパイラ間の差・回帰テスト・MPI 化の原則・モジュール設計・Fortran の落とし穴・性能)。要点は CLAUDE.md の「頻出の規約」にある。既定のビルド(`OPT = strict`)は §3、reference と照合の規則(完全一致)・結果が何に依るかは §9、CI のジョブは §10 に書いてあり、決めた経緯と確かめた範囲は [§169](developer/169.md)
- 記録: [§4.4](developer/004.md)(全ランクで同じ内容の警告は rank 0 だけが出す。par_warn の 47 か所の点検)・[§4.5](developer/004.md)(ASCII 以外の文字を含む実行時メッセージ 34 か所を英文に)・[§4.6](developer/004.md)(Fortran のコメントの外の ASCII 以外の文字を CI で検査する。試験用プログラムの表示 19 か所を英文に)・[§4.7](developer/004.md)(シェル・Python のスクリプトが端末に出す文を英語に直し、CI で検査する。2,041 行)・[§1.1](developer/001.md)(単精度のビルドで検証ケース 28 を回して確かめたこと: 許容が倍精度前提で外れる判定の分類、地下水の貯留とダムの貯留の丸めが結果に出ること、保存を読む Python が実数を 8 バイトとして読むこと)・[§42](developer/042.md)(全域スケール自動配列のヒープ化)・[§71](developer/071.md)(私有状態の所有の明示)・[§83](developer/083.md)(save/restore のストリーミング)・[§164](developer/164.md)(並列ループの private 漏れ。手続きの出力引数が受ける作業変数)・[§167](developer/167.md)(リファクタリングの順序の決定と段 0: Makefile の依存行とモジュール変数の台帳の検査を CI へ、平衡濃度式の係数を t_boundary へ。段 1 の基準ビルドの移行は設計案)・[§168](developer/168.md)(段 2: parallel 構文の default(none) と shared の明示、検査 omp。規約は §8.2)・[§169](developer/169.md)(段 1: 最適化の切り替え `OPT = fast | strict` とスタンプ、厳密なビルドと reference の差の一覧、既定を strict にして reference を作り直し照合を完全一致にする、CI と規約の文書、チュートリアルの回し直し)・[§170](developer/170.md)(段 3: 掃流砂の calc_fluvial の写しを分岐に戻す。最内のループに手続きの呼び出しを含む分岐を入れるときの覚えは §170.3、同じ式を分岐の両方に書かない覚えは §170.1)・[§171](developer/171.md)(段 4: m_swflow_enc.f90 のスカラー輸送と保存・復元を submodule へ、m_ffactor の状態を型 t_ffactor へ移して B 群から外す、-Ofast を理由にした注 17 件の書き換え。写しのまとめ直しの候補は §171.4)・[§172](developer/172.md)(段 1〜4 の残りの判断: fast のビルドで判定しない項目、MPI と逐次の結果の不一致の扱い(§172.2)、CI の 2 つ目のコンパイラの構文検査(§172.4)、照合の外の 8 ファイルの差の一覧(§172.5)とそれらを照合に加えたこと(§172.8)、CI の MPI のジョブの打ち切りと、制限の 45 分への延長(§172.6。§169.4 の見込みの訂正)、既定を strict にした main の Nightly の結果(§172.7)、N ランクと 1 ランクの Log.txt の比較に Runge の列を含めたこと(§172.9)、make.inc の LLVM flang のブロックの R8(§172.10)、例題の回し直しの計画ほか)

### 並列化と配列の確保範囲(帯分割・窓)

- 現行: [§11](developer/011.md)(分割実装の基準)と [§79](developer/079.md)〜[§83](developer/083.md)(行窓・列の確保範囲・全域配列の窓化・入力の窓読み・save/restore)。MPI のテストのスクリプトのスレッド数とコアへの固定の既定は [§152.6](developer/152.md)(test/Scripts/mpi_env.sh)。利用者向けは [並列実行](users_guide/parallel.md)・[ランク数・スレッド数とコアの割り当て](users_guide/parallel_run.md)
- 記録: [§2](developer/002.md)・[§8](developer/008.md)・[§11](developer/011.md)・[§42](developer/042.md)・[§79](developer/079.md)・[§80](developer/080.md)・[§81](developer/081.md)・[§82](developer/082.md)・[§83](developer/083.md)・[§84.22](developer/084.md)(je + 1 の行まで回るループの台帳の数を自帯の行だけで数える)・[§128](developer/128.md)(実効平面積率 af のハロ)・[§152.5](developer/152.md)(MPI の 3 ランク以上で止まって見えたのは、ランク数 × スレッド数がコア数を超えた遅れ。handoff 00aw)・[§152.6](developer/152.md)(MPI のテストのスクリプトに、スレッド数とコアへの固定の既定を入れた。test/Scripts/mpi_env.sh)・[§152.7](developer/152.md)(ほかの計算と分け合う計算機で、MPI の通信の待ちが空回りして遅くなる。Open MPI の mpi_yield_when_idle で防ぐ)・[§164](developer/164.md)(非静水圧補正の並列ループの private 漏れ)・[§164.5](developer/164.md)(旧互換 STG の並列区間の共有変数の書き込みの競合)・[§164.6](developer/164.md)(test/nest_identity の非静水圧の判定のスレッド数の固定を外した。1・2・4 スレッドで出力がバイト一致。v3.0.0 のリリースノートは直さない)・[§168](developer/168.md)(parallel 構文の default(none)。gfortran と flang で要求する変数の違い、旧互換 STG の既知の漏れ)・[§168.7](developer/168.md)(検査 omp の 4: shared の組み込み型のスカラーを、構文の中で intent(in)・value でない仮引数に渡さない)・[§172.2](developer/172.md)(reference を持たない検定型の Run_MPI.sh で、逐次の結果との不一致を既定のビルドでは不合格に。test/Scripts/serial_cmp.sh)・[§172.9](developer/172.md)(N ランクと 1 ランクの Log.txt の比較に Runge の列を含める。test/gwtani の再開の往復の比較も)・[§172.4](developer/172.md)(CI に LLVM flang の構文と意味の検査 flang-syntax を足す。gfortran が通す shared の書き漏れを見つける)・[§35.36](developer/035.md)(並列実行の章の以前の版の注記を、非静水圧補正の解説の表へ移した)・[§35.37](developer/035.md)(並列実行の章の、以前の版でランク数によって結果が変わった計算の案内に、河道の解説 §7 と土砂輸送の解説 §10 の表を足した)・[§35.42](developer/035.md)(ランク数・スレッド数とコアの割り当ての解説 users_guide/parallel_run.md を起こした。mpirun の既定の固定、スレッドが多すぎるときの遅れの仕組み、症状から見分ける手順、図 4 枚)

### 浅水流の数値: ENC 格子・時間刻み・乾湿・エッジ水深

- 現行: [ENC 格子と時間積分の解説](users_guide/encgrid.md)・[クーラン数と時間刻みの決め方](users_guide/courant.md)・[時間刻みの設計方針](users_guide/timestep_policy.md)・[高い地盤へ登るエッジ水深の頭打ち](users_guide/dry_head_cap.md)。エッジ水深の頭打ちの既定 f_dry_head_cap = 4 は [§114](developer/114.md)(値の定義は [§113](developer/113.md))、上流側の決め方 f_hcap_upwind は [§95](developer/095.md)、CFL による停止 f_check_cfl = 1 は [§37](developer/037.md)、時間中心 f_time_center(既定は無効。クーラン数 0.5 超で警告。フラグ有効の回帰は test/timecenter)は [§166](developer/166.md)
- 記録: [§7](developer/007.md)・[§7.2](developer/007.md)(旧互換の STG は海岸堤防・ため池で起動時に止める)・[§7.3](developer/007.md)(同じく、ENC の設定ファイル fn_enc で止める)・[§7.4](developer/007.md)(再開の初めの規定水位を保存の時刻の値にする。init の時点の時刻は再開でも t0 のまま)・[§7.5](developer/007.md)(STG は河道の設定ファイル fn_channel で起動時に止める。断面形・破堤・移流項が黙って効かなかった)・[§7.6](developer/007.md)(STG は淡塩2層 fn_salt で起動時に止める。地表の塩水層は異常終了し、地下だけの使い方は確かめていなかった)・[§20](developer/020.md)(拡散項)・[§37](developer/037.md)・[§52](developer/052.md)(通過幅ゼロのエッジ)・[§68.7](developer/068.md)・[§68.16](developer/068.md)(頭打ちの導入)・[§68.31](developer/068.md)・[§94](developer/094.md)(負の水深を防ぐ流出の抑制)・[§95](developer/095.md)・[§108](developer/108.md)(f_dry_head_cap = 2)・[§110.24](developer/110.md)(= 3)・[§113](developer/113.md)・[§114](developer/114.md)・[§35.21](developer/035.md)(ENC 格子の解説の日付の付いた注記を外し、結果が変わった変更を表に)・[§35.27](developer/035.md)(エッジ水深の頭打ちの解説に説明の図)・[§35.31](developer/035.md)(浅水流計算の章の表の欄と長い段落を短くし、解説の節へリンクした。日付の付いた注記を外した)・[§165.5](developer/165.md)(時間 1 次精度: 流れの上の波の振幅が時間刻みに比例して変わる)・[§166](developer/166.md)(時間中心のフラグ f_time_center。候補の比較、線形の次数と安定の範囲、段波には効かないこと)・[§166.8](developer/166.md)(既定は 0 のままの決定、クーラン数 0.5 超の警告、フラグ有効の回帰 test/timecenter)・[§166.9](developer/166.md)(test/timecenter の reference を利用者が確認)・[§35.36](developer/035.md)(斜めエッジの数値拡散・エッジ水深の頭打ちの解説の日付の付いた注記を外し、結果が変わった変更を表に)・[§35.37](developer/035.md)(ENC 格子の解説 §12 の表に、家屋の抗力項の次元の修正 §107 の行)・[§35.41](developer/035.md)(時間刻みの設計方針に、既定の時間積分の時間 1 次精度と時間中心を足した)・[§173](developer/173.md)(ENC 格子の解説の点検: コードとの食い違い 6 点の修正(§173.1)、init_weights の注釈の軸と斜めの取り違え)・[§173.2](developer/173.md)(図 6 枚: 計算の順・通過率・時間積分の 3 つの形・時間刻みと波の高さ・時間中心の安定の上限)・[§173.3](developer/173.md)(§5・§6 に小見出し、エッジの係数の表、重複を要点とリンクに)・[§191.5](developer/191.md)(乾いた床へ進む前縁が Ritter の解より遅い。p_diagratio・dd に効く。handoff 00by)・[§191.6](developer/191.md)(段を落ちた先が空のセルへの流量がエッジ水深の平均で限界流の 4 割に。handoff 00bx)・[§191.10](developer/191.md)(例題 breach_forest の感度の 4 近傍を f_front_velocity = 1 に。前縁は早まり、2 s 以降の点の値は変わらない)・[§194](developer/194.md)(乾いた床へ進む前縁のエッジの流速 f_front_velocity。前縁で斜めのエッジの族が遅れる仕組み、直し方の案の比較、検定 test/dryfront。既定は 0 のまま。handoff 00by)・[§194.14](developer/194.md)(ENC 格子の解説 §5.3 に、前縁の遅れの仕組み・f_front_velocity = 1 の条件・段を落ちた先のエッジ水深の説明の図 4)・[§194.15](developer/194.md)(ENC 格子の解説 §5.3 の前縁の段落を図 4 に任せて短くし、4 近傍と dd の試算を前縁の遅れの解説 §5 へ移した)・[§194.16](developer/194.md)(浅水流計算の章の表の f_front_velocity の行を、1 にする場合を前に出して短くした)・[§194.17](developer/194.md)(浅水流計算の章の「パターン別の推奨値」に、乾いた床の水理実験の再現の行)

### 通過幅(開口補正)と斜めの配分

- 現行: [通過幅の調整](users_guide/passage_width.md)・[斜めの配分比 d の決め方](users_guide/diagratio.md)・[斜めエッジの流束による数値拡散](users_guide/diagonal_diffusion.md)。塞がれた開口の動的振り替えの既定 f_opening_dynamic = 3 は [§68.41](developer/068.md)。塞がり率の水柱は、土砂流動の計算では流動深 h + hs([§130](developer/130.md))。振り替えなし(0)を使うのは V 字の沢を進む流れに限り、平らな谷底の谷では既定のまま([§130.11](developer/130.md))。浅水流の `p_diagratio` の既定 2/(2+√2) を 0.5 に変えない判断(比較計算と費用の比較)は [§98.1](developer/098.md)
- 記録: [§18](developer/018.md)(開口補正の導入)・[§52](developer/052.md)・[§68.10](developer/068.md)・[§68.11](developer/068.md)・[§68.13](developer/068.md)〜[§68.15](developer/068.md)・[§68.38](developer/068.md)(既定 2)・[§68.41](developer/068.md)・[§68.43](developer/068.md)〜[§68.45](developer/068.md)・[§96](developer/096.md)(拡散型プロセスの 9 点化)・[§98](developer/098.md)(地下水の層の通過幅)・[§98.1](developer/098.md)(浅水流の既定 d を 0.5 にした場合の比較計算と、現状維持の判断)・[§99](developer/099.md)(氷河・溶岩流の 8 近傍化)・[§130](developer/130.md)(土砂流動の計算では塞がり率を流動深で測る。一様な V 字水路の厳密解との比較と検定 test/vchannel)・[§137](developer/137.md)(幅の極端に狭いサブグリッド河道のセルを、振り替えと通水率で計算の外と同じに数える。検定 test/sliver)・[§35.26](developer/035.md)(目次で斜めの配分比の解説を ENC 格子の解説と通過幅の調整の間に置き、配分比と振り替えの関係を ENC 格子の解説 §2 に書いた。斜めの配分比の解説の冒頭に、d による仮想の八角形の変化の図を足した)・[§35.28](developer/035.md)(通過幅の調整の解説に、振り替えの量と塞がり率・3 が使うセル・2 と 3 の比較の図を足した)・[§35.30](developer/035.md)(3 で κ が使えないときの説明を実装に合わせ、V 字流域の 3 の誤差の書き方を直した)・[§35.36](developer/035.md)(通過幅の調整の解説の変遷を §11 の表に、斜めの配分比の解説の日付を「以前の既定」に)

### 移流項

- 現行: [移流項のスキーム](users_guide/advection.md)・[1 セル幅の河道と移流項の風上供給元](users_guide/advection_donor.md)・[高い地盤へ登るエッジ水深の頭打ち](users_guide/dry_head_cap.md)。既定のスキーム f_advection_scheme = 3 は [§68.19](developer/068.md) の既定昇格、f_advection_donor = 4・f_advection_bend = 2・f_advection_lateral = 2・f_dry_head_cap = 4 は [§114](developer/114.md)、それぞれの値の定義は [§113](developer/113.md)
- 記録: [§21](developer/021.md)・[§68](developer/068.md)(2026-10-01〜11-03 の改良の全体)・[§78](developer/078.md)(スカラー輸送の MUSCL)・[§102](developer/102.md)(f_advection_donor = 2, 3)・[§110](developer/110.md)(屈曲直後の辺の慣性と側方面のブレーキ)・[§118](developer/118.md)(§110 の続き)・[§111](developer/111.md)(窪地処理の平坦区間の振動)・[§112](developer/112.md)(深くて遅い隣のセルの規則の試作)・[§113](developer/113.md)・[§114](developer/114.md)・[§114.11](developer/114.md)(既定の切り替えで変わった test/gwseep・test/inflowadv・教材 bmi の値の帰属。inflowadv は donor 4 と lateral 2 の組で流入行の中で横へ広がらない、bmi は 1 セル幅の屈曲の角の跳水の有無)・[§131](developer/131.md)(解像した合流の損失の格子依存、側方面の扱いが仮想壁面を見ず濡れた堤内地が河道を減速させる件 §131.12。例題 confluence_backwater)・[§134](developer/134.md)(近傍の判定で仮想壁面の向こうのセルを数えない。§131.12 の修正。側方面の合流の判定の漏れ = §134.10)・[§35.25](developer/035.md)(移流項の解説を既定の計算の説明を中心に書き直した。既定でない値を §8、結果が変わった変更を §9 の表に分け、説明の図を足した)・[§35.31](developer/035.md)(浅水流計算の章の移流項の表を短くし、以前の版の再現は §9 などの表へリンクした)・[§35.32](developer/035.md)(1 セル幅の河道の風上供給元の解説を、既定の 4 の土台の規則の説明として書き直した。日付の付いた注記を外し、数値の計算の組を明示した)・[§35.36](developer/035.md)(移流項の解説 §9 の表に、斜めエッジの数値拡散の解説の変遷の表から 2026-10-18 の行などを移した)・[§194](developer/194.md)(前縁のエッジは運動量保存形の移流の側方面の標本が乾いた側にあり、斜めのエッジが加速しない。f_front_velocity = 1 は前縁のエッジの移流項を濡れた側のセルの流速で置き換える)

### 急勾配の重力補正と斜面の勾配

- 現行: [急勾配の重力補正の解説](users_guide/steep_slope.md)。既定 f_gravity_correction = 2 は [§93](developer/093.md)、混合体流動の抵抗則は [§101](developer/101.md)
- 記録: [§91](developer/091.md)(cos²θ を勾配の大きさで)・[§92](developer/092.md)(slope8 の D∞)・[§93](developer/093.md)・[§100](developer/100.md)(= 3 の試作)・[§101](developer/101.md)・[§35.36](developer/035.md)(急勾配の重力補正の解説の日付の付いた注記を外し、結果が変わった変更を §8 の表に)・[§35.41](developer/035.md)(解説 §6 の非静水圧補正の名前を f_nonhydrostatic に直した)・[§173.1](developer/173.md)(解説の冒頭の表・浅水流計算の章の表・ENC 格子の解説 §10 に、値 3 の試作を足した)

### 境界条件・潮位・海域

- 現行: [境界条件](users_guide/boundary.md)・[潮位・海面](users_guide/tide.md)。[§15](developer/015.md)・[§23](developer/023.md)・[§67](developer/067.md)(潮位の最小入力)
- 記録: [§15](developer/015.md)・[§23](developer/023.md)・[§23.3](developer/023.md)(潮位の分布 1 枚 × 倍率 titype = 3 の検定。分布を使う構成を MPI でも回す)・[§67](developer/067.md)・[§68.30](developer/068.md)(自由流出面)・[§68.35](developer/068.md)(海セルに接するエッジ)・[§68.40](developer/068.md)(区間流入の外縁セル)・[§134.9](developer/134.md)(海岸堤防の仮想壁を移流項と開口の振り替えで見る)・[§155](developer/155.md)(潮位が地下水へ伝わる経路は淡塩2層の海側境界だけ。潮汐応答の解析解の検定 test/gwtide)・[§35.35](developer/035.md)(水理則の解説に、辺境界の 3 つの型と区間流入の配分・エッジ水深の床の図を足した)・[§35.36](developer/035.md)(境界条件・潮位の章の日付の付いた注記を外し、結果が変わった変更を水理則の解説 §8 と潮位の章の末尾の表に)・[§35.37](developer/035.md)(水理則の解説 §8 の表に、自由流出・長波放射の射影 §68.30 の行。§5 に長波放射の射影を書いた。潮位の章の表に、dt_timaplist_c の単位を省いた数値を分にした §88.5 の行)・[§35.39](developer/035.md)(境界条件の章に、辺境界が働く所・型ごとの振る舞い・セルに与える 3 つの条件の違いの図を足し、型の表を短くした。表から外した細部は水理則の解説 §5 へ)・[§7.4](developer/007.md)(再開で規定水位の時系列を保存の時刻の値から始める。test/wqbound の判定 6)・[§202](developer/202.md)(幅 1 セルの格子の側方 Neumann の辺と掃流砂を止める。幅の狭い格子の自由流出・側方 Neumann の限界)・[§204.5](developer/204.md)(放射の辺が幅の狭い水路で波を反射することと、海岸堤防の辺を掃流砂が通ること)

### 非静水圧

- 現行: [非静水圧補正の解説](users_guide/nonhydrostatic.md)。設計の正本は docs/nonhydrostatic_plan.md、決定の記録は [§69](developer/069.md)
- 記録: [§69](developer/069.md)・[§69.11](developer/069.md)(test/nhshelf の非静水圧の構成のエッジ水深を両側平均に)・[§69.13](developer/069.md)(Jacobi に底面勾配項を重ねると止まったのは、-Ofast のベクトル化が使わないレーンで 0 で割ったため。今のビルドでは回り、CG と同じ結果)・[§69.12](developer/069.md)(Jacobi に底面勾配項を重ねると止まった原因は -Ofast のベクトル化の除算。AVX2 向けのビルドで例外を捕まえるときだけ。CG との一致を回し直した)・[§75](developer/075.md)(ネスティングでの φ の帯)・[§124](developer/124.md)(段波の水理実験との比較。砕波スイッチと壁ぎわのセルの挙動)・[§164](developer/164.md)(補正段の並列ループの private 漏れ。底面勾配項の複数スレッドの計算)・[§165](developer/165.md)(省いている鉛直加速度の移流の分。流れの上の波の分散関係、孤立波の速さ、波状段波の先頭の波)・[§166.6](developer/166.md)(時間中心を入れた孤立波・波状段波・流れの上の波)・[§35.36](developer/035.md)(非静水圧補正の解説に結果が変わった変更の表 §9。文献の節を §10 に)・[§186](developer/186.md)(解説の点検。§186.1 で海岸堤防の壁の辺を NH エッジから外した。§186.3 で解説の食い違いを直し、条件数 κ ≈ 1 + (H/Δx)² を導いた。射影の作用素は壁の行で斜めの幅を振り替えない。§186.4 で構成を小節に分け、図 4 枚を足した)

### 河道

- 現行: [河道](users_guide/channel.md)・[河道の解説](users_guide/channel_models.md)。設計の文書は docs/channel_model.md
- 記録: [§18](developer/018.md)・[§26](developer/026.md)(断面形 σ)・[§38](developer/038.md)(rn0_rw)・[§68.8](developer/068.md)・[§68.9](developer/068.md)・[§68.12](developer/068.md)・[§68.24](developer/068.md)・[§68.26](developer/068.md)〜[§68.29](developer/068.md)・[§68.32](developer/068.md)・[§109](developer/109.md)(秩父の河道マスク)・[§111](developer/111.md)・[§128](developer/128.md)(堤防の越流の上限が読む af のハロ)・[§131](developer/131.md)(サブグリッド河道の支川の背水曲線、粗い格子の湾曲部の階段、セル幅の倍数でない川幅の表し方。§131.14 で粗い格子の河道マスクの作り方 3 通りと、利用者ガイドの作り方の節)・[§134](developer/134.md)(移流項が仮想壁面の向こうのセルを数えない)・[§135](developer/135.md)(粗い格子で川を表す表し方と通水の精度: 川幅・向き・屈曲・河道マスクの連結・占有率で作る河道マスクと下限。例題 coarse_channel)・[§137](developer/137.md)(占有率の細片を開口の振り替えと通水率で閉じた開口と数える)・[§138](developer/138.md)(河道のセルは堤内地を持たない: 氾濫原の水理への効き方と、占有率の下限と氾濫原の面積の兼ね合い)・[§7.5](developer/007.md)(STG は fn_channel で起動時に止める)・[§184](developer/184.md)(章と解説の点検。§184.1 で破堤の斜めエッジの連動 f_br_diag の既定を 1 に、§184.2 でコードとの食い違いを直す)・[§17.2](developer/017.md)(bank0 = 0 は堤防なしと同じではない)・[§148.9](developer/148.md)(淡塩2層の地表の重力流をサブグリッド河道幅に合わせる)・[§35.36](developer/035.md)(河道の章と解説の日付の付いた注記を外し、結果が変わった変更を解説 §7 の表に)・[§35.37](developer/035.md)(解説 §7 の表に、開発記録にあってガイドになかった 5 行。§17・§26・§68.25〜§68.30・§128)

### 内部水理構造物・堤防・家屋

- 現行: [内部水理構造物](users_guide/structure.md)・[構造物と境界の水理則の解説](users_guide/hydraulics.md)・[家屋破壊・瓦礫](users_guide/bldgdebris.md)・[家屋破壊・瓦礫モデルの解説](users_guide/bldgdebris_models.md)・[樹木・樹林の抵抗の決め方](users_guide/vegetation.md)
- 記録: [§17](developer/017.md)(堤防)・[§22](developer/022.md)(構造物族)・[§22.1](developer/022.md)(検定 test/lake: 湖面のラスタ・線形 HV・水位固定・dam_gw と保存・再開)・[§63](developer/063.md)(家屋破壊・瓦礫)・[§63.10](developer/063.md)(test/bldgdebris の判定 (3) を、列の境を越えた瓦礫の正味の運搬に)・[§63.11](developer/063.md)(同じく判定 (2) の堆積を体積 Σwbd·gv に)・[§63.12](developer/063.md)(同じく Run_MPI.sh を 1 ランクとのバイト比較で不合格にできる形にし、夜間の CI に足す)・[§63.13](developer/063.md)(m_state_set_gv の今の契約と test/gvchange)・[§68.25](developer/068.md)(堤防天端の下限)・[§103](developer/103.md)(fn_reservoir の廃止)・[§107](developer/107.md)(家屋の抗力項の次元の修正)・[§107.2](developer/107.md)(test/bldgdrag の判定 5 を、抗力を入れない等流水深との比較に)・[§148](developer/148.md)(家屋の空隙率の連続式の修正)・[§148.1](developer/148.md)(家屋の抗力の kk の既定を 1 に)・[§148.4](developer/148.md)(地形変化の土砂のやり取りを家屋の空隙率に合わせる。河床はセル平均)・[§148.5](developer/148.md)(付加質量の cm を C_a と定義し、既定 2.0 を残す)・[§148.6](developer/148.md)(辺ごとの空隙率は入れない)・[§148.7](developer/148.md)(地下の貯留の面積の基底をセルの面積にそろえる)・[§148.8](developer/148.md)(淡塩2層の地表の重力流を家屋の空隙率に合わせる)・[§148.9](developer/148.md)(同じく、サブグリッド河道幅に合わせる)・[§132](developer/132.md)(ダムの運転則の拡張: 実績の時系列・制限水位・洪水調節開始流量)・[§133](developer/133.md)(ダムの外部運転 = BMI の目標放流量)・[§134](developer/134.md)(堤防の仮想壁面の向こうのセルを移流項が数えない。海岸堤防も同じ = §134.9)・[§156](developer/156.md)(地下空間の浸水 = 階を並べた格子と階段の堰。ポンプ・カルバート・分水の流量の台帳。カルバートの堰の係数 culv_cw = §156.3。天井で閉じる開度ルールと、階段を斜面で表す試作 = §156.6。開度ルールの基準セル culv_gate_cell = §156.7)・[§161](developer/161.md)(川の立体交差 = 交差点の手前と先をカルバートでつなぐ。管の中の遅れと貯留は表さない。検定 test/crossing = §161.3)・[§162](developer/162.md)(堤防の越流の係数 bank_cw = §162.1。例題 retention_basin・detention_infiltration の越流堤・排水門・調整池のバケツ)・[§35.34](developer/035.md)(構造物の章に、運転ルールの折れ線・湖面の捕捉集合・水位の区分と但し書き・実務の操作規則の放流・川の立体交差の配置の図を足した)・[§35.35](developer/035.md)(構造物と境界の水理則の解説に、カルバートの記号と流量の決め方・係数の比較・モード 3 の自然調節・辺境界の 3 つの型・区間流入の図を足した)・[§35.36](developer/035.md)(構造物の章と水理則の解説の日付の付いた注記を外し、結果が変わった変更を水理則の解説 §8 の表に)・[§35.37](developer/035.md)(堤防の行を河道の解説 §7 の表に、家屋の抗力の行を ENC 格子の解説 §12 の表に)・[§153.7](developer/153.md)(地形で表した堰・ダムの天端は 2 セル以上に。1 セルで直下に大きな落差があると越流量が堰の式の約 5 倍)・[§188](developer/188.md)(樹木・樹林の抵抗 fn_vegdrag1〜3 と検定 test/vegdrag。樹冠が幹の 3 倍を超えると等流が複数ありうること)・[§189](developer/189.md)(例題 tsunami_mangrove。樹木の模型の諸元から C_D·a を作り、水理実験と比べる)・[§190](developer/190.md)(例題 floodplain_forest。円柱の樹林の諸元から作る C_D·a を野外規模の水路の実験と比べ、林の中の流速を計測の 3 倍に計算する)・[§191](developer/191.md)(例題 breach_forest。論文の C_D·a で水害防備林の模型を与え、破堤の氾濫流の水槽の実験と比べる)・[§191.8](developer/191.md)(同じ例題の家屋を解像しない 10・25 cm の格子。家屋の空隙率と樹林の C_D·a の組み合わせ、既定の家屋の抗力では家屋の下流の水深が低い)・[§192.3](developer/192.md)(湖水位の地下水頭強制 dam_gw のやり取りの体積から家屋の空隙率を外し、test/damops に湖面セルの gv < 1 の設定を足した)・[§204.6](developer/204.md)(海岸林の林床の侵食と木の流出: 試作で見た効き方と案)

### 降雨・気象・蒸発散・雪氷

- 現行: [降雨・気象](users_guide/forcing.md)・[降雨・気象のモデルの解説](users_guide/forcing_models.md)・[氷河](users_guide/glacier.md)。既定値は [§65](developer/065.md)・[§66](developer/066.md)
- 記録: [§27](developer/027.md)(蒸発散)・[§27.4](developer/027.md)(可能蒸発散の Hamon・Thornthwaite 式と月別の値、度日法の融雪の検定 test/petmelt。暦日の替わりはステップの終わりの時刻で判定し、新しい日の PET は 1 ステップ早く使われる。Hamon 式の出典を Lu ら 2005 の付録 A に訂正)・[§27.5](developer/027.md)(Hamon 式を 0 ℃ 未満で 0 に、Thornthwaite 式の 26.5 ℃ 以上に Willmott ら 1985 の高温の式。58.4 ℃ を超えると 0 で止める独自の安全策。test/petmelt に構成 thorn_hot と境目ちょうどの日の項目)・[§29](developer/029.md)(気象強制場と暦)・[§31](developer/031.md)(積雪・融雪)・[§45](developer/045.md)(氷河)・[§45.6](developer/045.md)(侵食の排出体積の終了時の表示を ES 書式に)・[§159](developer/159.md)(例題 snowmelt_frost。積雪の断熱と凍土で春の出水が変わる。凍土・積雪のモデルの限界)・[§65](developer/065.md)・[§66](developer/066.md)・[§88](developer/088.md)(降雨分布の時間の単位)・[§88.6](developer/088.md)(降水の系列の最後の時刻ちょうどの値。get_prval が 0 を返していたのを最後の値に直した。検定 test/prmap の p1_end。test/glacier のカールの結果が最後のステップの分だけ変わる)・[§7.7](developer/007.md)(降雨遮断の再開と prtype = 3 の併用の検定。読み直したフレームにも遮断は 1 回だけ掛かり、§7.1 の既知の制限は今のコードでは起きない)・[§7.8](developer/007.md)(再開の初めの降水(prtype = 1・2)を最後の更新の時刻で作る。標高勾配 f_prec_lapse と標高の変わる計算の再開は一致しない例外。get_prval の最後の時刻の誤り)・[§7.9](developer/007.md)(氷河の再開の往復を test/glacier の構成 8 で恒常に検定する。氷河・降水の更新の境目と途中の 2 つの時刻で保存し、`f_prec_lapse = 0` で通しの計算とバイト一致)・[§99](developer/099.md)(氷河の 8 近傍化)・[§145.5](developer/145.md)(可能蒸発散の時系列入力 f_evmodel = 5)・[§35.36](developer/035.md)(気象外力の章と氷河の章の日付の付いた注記を外し、結果が変わった変更を気象外力の解説 §7 と氷河の章の末尾の表に)・[§35.37](developer/035.md)(気象外力の解説 §7 の表に、分布ファイルの時間の単位と prtype = 3 のフレームの切替の修正 §88.2・§88.4 の行。10-29 の行に出力 Pr の単位を補った)

### 地下水・淡塩

- 現行: [地下水](users_guide/gwflow.md)・[地下水モデルの解説](users_guide/gwflow_models.md)・[淡塩2層](users_guide/salt.md)・[淡塩2層モデルの解説](users_guide/salt_models.md)。既定値は [§64](developer/064.md)
- 記録: [§16](developer/016.md)・[§22.1](developer/022.md)(湖水位の地下水頭強制 dam_gw の検定 test/lake。湖の間の定常の浸出を Dupuit の解と比べる)・[§30.12](developer/030.md)(地下水の段を鉛直 m_gwflow_calc_vert と側方 m_gwflow_calc_lat に分けた。等価)・[§30.13](developer/030.md)(水質の浸透の同伴を地下水の鉛直の段と側方の段の間へ移し、側方流が同じステップにしみ込んだ物質を運ぶ)・[§46](developer/046.md)(管路層)・[§47](developer/047.md)(淡塩 2 層)・[§64](developer/064.md)・[§98](developer/098.md)・[§117](developer/117.md)(1 層の側方飽和透水係数の等価な値。例題 source_area)・[§125](developer/125.md)(管路層の 1 セル幅の幹線の通水能と、吐口の時間刻みごとの頭打ち。例題 coastal_compound_flood)・[§145.1](developer/145.md)(塩分の質量と濃度は水質の物質として追い、淡塩 2 層に蒸発濃縮を持ち込まない決定)・[§146](developer/146.md)(塩水の台帳 salt.csv、構造物による塩水層の転送 f_salt_struct、底層重力流の受け側の上限)・[§148.7](developer/148.md)(地表と地下の受け渡しに家屋の空隙率を入れる。地下の貯留はセルの面積あたり)・[§148.8](developer/148.md)(地表の塩水層の重力流を家屋の空隙率に合わせる)・[§148.9](developer/148.md)(同じく、サブグリッド河道幅に合わせる)・[§149](developer/149.md)(淡水レンズの検定 test/freshlens と例題 freshlens_lab・freshlens_island。再開時の初期塩水の二重加算の修正、海側境界の淡水の通水厚、湛水した海岸のセルの海側境界の水頭)・[§151](developer/151.md)(湛水の底の塩水層の重さを地下水の水頭に入れる)・[§154](developer/154.md)(地下の塩水 zone の、帯水層の底の段の敷居 f_salt_sill。地下ダムの止水壁の内陸側に残る塩水)・[§155](developer/155.md)(潮汐応答の解析解の検定 test/gwtide。実効の海岸は海のセルの中心。例題 tidal_aquifer の潮汐法と止水壁)・[§157](developer/157.md)(河床交換能の漏水係数形 f_gwbed = 2。上限形の失水側の二重の制限、d⊥ の割り付け、洪水による河岸貯留の検定 test/gwbank)・[§158](developer/158.md)(例題 river_bank_storage。目詰まりした河床の初めの状態は保存状態から、川の水の標識の格子への依存)・[§162](developer/162.md)(地下水の盛り上がりの検定 test/gwmound = §162.2。浸透施設と地下水位の例題 detention_infiltration)・[§35.15](developer/035.md)(淡塩2層の章を使い方の章と解説に分け、説明図を足した)・[§35.29](developer/035.md)(地下水の章に、側方流動の水頭と Hg の読み方・管路層の地表交換と吐口・凍結指数と低減係数・河床交換能の 2 つの形の図を足した)・[§35.30](developer/035.md)(地下水位と Hg、test/gwbank の誤差の値の書き方を直した)・[§35.36](developer/035.md)(地下水の章と解説の日付の付いた注記を外し、結果が変わった変更を解説 §12 の表に)・[§35.37](developer/035.md)(淡塩 2 層の解説 §11 の表に、潮位と地表の塩水の初期化の順 §47.4 の行)・[§198](developer/198.md)(湛水の下の土層の振動。側方流の全水頭に湛水を満ちたセルでだけ加えるので、満ちたセルと満ちていないセルが毎ステップ入れ替わり、湛水と土層の間を同じ水が往復する。起きる目安・試作・例題への影響・二つ目の仕組み(河道幅と家屋の空隙率のセルの浸透の残容量の単位)・案 A' と修正 X の実装と、補わない不浸透のセルで往復が大きくなること・例題 catchment_metal の乾季の物質の行き先が川底の土との出入りで変わったこと)・[§192](developer/192.md)(章と解説の点検。§192.1 で黙って無視されていた入力 — 海域セルの吐口・負の枡密度・土層系でない層1との交換・積雪のない凍土の断熱 — を起動時に止めた。§192.2 で fn_gwflow を外した再開を、私有ファイルがあれば止め、層1の貯留だけなら警告し、更新されない貯留から蒸発散を引かないようにした。§192.3 で湖水位の地下水頭強制 dam_gw のやり取りの体積から家屋の空隙率を外した。§192.4 で再開の直後に凍土の低減係数を復元した凍結指数から計算し直すようにした。§192.5 で側方流の勾配(移流)の安定条件を起動時に表示し、超えたら警告するようにした。検定は test/gwlateral の構成 5。§192.6 で章と解説の食い違いを直した — dt_gwflow の丸め、0 を未指定とみなす既定、起動時に止まる組み合わせ、吐口の置き場所と頭打ちの条件、gwc_cw の単位、K_sh と凍結深の根拠、S_grnd の定義と経路、√ 則の面の通水能 1.08〜1.13 倍。§192.7 で解説に計算の順序・側方流の 2 つの安定条件・管路層の流束則と地表交換・1 セル幅の線の管の図を足し、章の陸側の吐口の図と記述を、管路水頭が z + h を超えたときだけ開く形に直した)・[§196](developer/196.md)(淡塩2層の章と解説の点検。§196.1 で計算しない層の初期値 — f_salt_surf = 0 の salt_hss0、f_salt_gw = 0 の salt_hgs0 — を起動時に止めた。STG の停止は §7.6。§196.3 で章を小節と注意の 4 群に分け、解説を方針 14 の型に直して潮汐応答の一般論と使い方の節、止水壁と潮汐応答の図を足した)

### 流出の指標と区画流出(土壌雨量指数・VZ・貯留関数法)

- 現行: [土壌雨量指数](users_guide/swi.md)・[鉛直不飽和浸透(VZ)流出](users_guide/vz.md)・[貯留関数法の区画流出](users_guide/sfm.md)。VZ の設計の正本は docs/vz_plan.md
- 記録: [§49](developer/049.md)・[§87](developer/087.md)・[§87.10](developer/087.md)(角屋 1979 の書誌と基底流の直線分離の記述)・[§87.11](developer/087.md)(例題 vz_tani2023 の表の照合: 降雨の割り当ての TY2 の p90 と KIEX のピーク時刻の差、PDF から基底流を書く経路)・[§106](developer/106.md)(m_sfm と共通基盤 m_zonerunoff)・[§106.9](developer/106.md)(test/sfzone の遮断の検定: 樹冠貯留が満ちる途中の再開、固定遮断率、保存ファイルがないときの停止)・[§117](developer/117.md)(例題 source_area での VZ・貯留関数法との比べ)

### 田んぼダム(水田の貯留と落水口)

- 現行: [田んぼダム](users_guide/paddy.md)。設計の正本は docs/paddy_plan.md
- 記録: [§127](developer/127.md)(§127.9 は例題 paddy_dam、§127.10・§127.11 は水質・土砂との併用、§127.12 は双方向の
  水田でない面積の割合の下限、§127.13 は A の集水面積率 fn_pd_catch、§127.14 は例題 D の表現 A と B の差の切り分け、
  §127.15 は集水面積の雨を 3 × 3 の近傍のタンクへ配る形と例題の前処理、§127.16 は test/paddy の reference の確定と
  夜間の回帰への登録、§127.17 は main の取り込みで生じた混合粒径・有効掃流力との併用の停止、§127.18 はタンクのプールの沈降の
  検定、§127.19 は双方向のタンクへ入る水の二相分配の粒子態を田面に落とす形、§127.20 は B の減水深が
  二相分配の溶存態だけを運ぶ形、§127.21 は例題 paddy_dam で雨の前の湛水に溶けた物質の行方を表現 A と B で比べた結果、§127.22 は test/paddy の夜間の
  回帰の初回の確認、§127.23 は小排水路を実際の幅の河道のセルにした表現 B の比べと、落水口が堤防のない幅の河道の
  セルを向く検定、§127.24 は例題 paddy_dam の結果の目視確認、§127.25 は傾斜地の流域で田んぼダムの効果を手引きの
  概算式と比べる例題 paddy_basin、§127.26 は paddy_basin の結果の目視確認)・[§170.5](developer/170.md)(区画の解像と、
  有効掃流力・混合粒径の掃流砂の併用の停止を外す)・[§35.33](developer/035.md)(水田貯留の章に表し方・装置則・地表の水との関係・
  区画の畦畔と落水口の図を足し、paddy.csv の列の表と限界の小見出しに整理した)

### 土砂・地形変化

- 現行: [土砂・地形変化](users_guide/geomorph.md)・[土砂輸送と斜面・長期地形過程の解説](users_guide/sediment.md)・[土石流・斜面崩壊・動く底層の解説](users_guide/massflow.md)・[土砂・地形変化の適用例](users_guide/geomorph_applications.md)。既定値は [§62](developer/062.md)。混合粒径(f_bedmix。2026-11-22 合意、段 1 の掃流砂は 2026-11-23、段 2a の浮遊砂の結合・プローブの Dm・組成からの D84 と段 2b の崩落・クリープ・沿岸漂砂の組成は 2026-11-24、段 2c-1 の土石流との併用は 2026-11-27、段 2c-4 の土石流の式の侵食を動ける粒径階に限る選択子は 2026-11-28 に実装)の設計の正本は [docs/mixed_sediment_plan.md](mixed_sediment_plan.md)、採る範囲は policy.md 方針 6 の例外と [§84.19](developer/084.md)、実装の記録は [§119](developer/119.md)・[§122](developer/122.md)・[§123](developer/123.md)・[§139](developer/139.md)・[§143](developer/143.md)
- 記録: [§19](developer/019.md)・[§19.14](developer/019.md)(test/suspend の平衡の判定の τ* に斜面に沿うせん断の倍率を入れる)・[§28](developer/028.md)(土石流・地滑り)・[§28.25](developer/028.md)(test/debris の判定 (3) の言い方を、勾配が緩む列 30 以降の堆積・到達に)・[§28.26](developer/028.md)(test/curvature の項目 3・4 で、ODE を計算と同じセル中心で取る)・[§28.27](developer/028.md)(test/volcano の構成 1 を既定の 8 方向で回す)・[§28.28](developer/028.md)(f_dbed = 2 の侵食・堆積速度の式の原形を江頭・芦田・佐々木 1988 で確かめた)・[§32](developer/032.md)(長期地形変動)・[§48](developer/048.md)(乾式斜面侵食)・[§48.9](developer/048.md)(同じ更新で斜面崩壊が流動化させたセルの岩盤を f_splash が削る不具合の修正)・[§48.10](developer/048.md)(test/splashslide の判定 (1)(2) を初めの崖面帯の列で取る)・[§48.11](developer/048.md)(test/splashsat・splashstrata の Run.sh で解析検証を回す)・[§48.12](developer/048.md)(test/splash の Run.sh で侵食深を判定する)・[§61](developer/061.md)(動く底層)・[§61.11](developer/061.md)(test/bedslide の判定 tsunami (4) を 5 s ごとの出力で見る)・[§62](developer/062.md)・[§84](developer/084.md)(蛇行・河岸侵食)・[§84.19](developer/084.md)(混合粒径を範囲を限って採る)・[§84.20](developer/084.md)(細粒分の帳簿の利用可能率を、薄い土層では組成 sf/sd に)・[§84.21](developer/084.md)(test/berode の台帳を同じ実行の行の合算で読む。np = 2 の判定 (8) の誤り)・[§84.22](developer/084.md)(崩落・河岸侵食・掃流砂・混合粒径・遡上帯の台帳の数を自帯の行だけで数える。MPI で帯の上の境の行を二重に数えていた)・[§84.23](developer/084.md)(流砂の向きの横断勾配の補正 γ を長谷川 1981 の原典の式 (19) で確かめた)・[§84.24](developer/084.md)(例題 reservoir_sediment を §84.20 の後に回し直し、§84.20 の寄与を分けた。捕捉率が理論より小さい理由は巻き上げ)・[§119](developer/119.md)(混合粒径の段 1 の実装)・[§120](developer/120.md)(例題 joganji_flume)・[§121](developer/121.md)(芦田・道上の有効掃流力 f_taupart = 2)・[§122](developer/122.md)(混合粒径の段 2a: 浮遊砂の結合・組成からの D84)・[§123](developer/123.md)(混合粒径の段 2b: 崩落・クリープ・沿岸漂砂)・[§126](developer/126.md)(雪崩の例題と設定の型の見直し: キャリアの授受・限界水深・連行の与え方)・[§129](developer/129.md)(Hungr の連行則 f_dbed = 5・連行する流動深の下限・取り込んだ質量の運動量 f_dbmom)・[§130](developer/130.md)(沢の向きへの依存の原因と修正、横断方向の応力の試作)・[§136](developer/136.md)(f_slide_noflow の既定を 1 に、1 の判定をそれまでの 2 に)・[§139](developer/139.md)(混合粒径の段 2c-1: 土石流との併用)・[§140](developer/140.md)(例題 debris_fan_flume。土石流扇状地の水路実験との比較・[§141](developer/141.md)(例題 debris_dam の粒度の幅を持つ堤体))・[§142](developer/142.md)(高橋・中川則の堆積の式が非正規化数の濃度でオーバーフローする不具合の修正)・[§172.1](developer/172.md)(test/dbmix の判定 5 の地形の差を fast のビルドでは判定しない)・[§142.6](developer/142.md)(板倉・岸の浮遊砂の式の同じ型の不具合の修正)・[§143](developer/143.md)(混合粒径の段 2c-4: 土石流の式の侵食を動ける粒径階に限る選択子 f_dbsel)・[§144](developer/144.md)(例題 debris_fan_flume・debris_dam の f_dbsel のケース)・[§148.4](developer/148.md)(家屋の空隙率のセルの掃流砂の通過率と交換の換算。検定 test/gvsed)・[§150](developer/150.md)(例題 debris_dam を形成と決壊の続けた計算に組み直す)・[§152](developer/152.md)(掃流砂の 3 件: 安息角崩落の台帳・上り段差の掃流力の上限・辺の水の流量に沿う配分 fluv_route)・[§153](developer/153.md)(例題 reservoir_sediment。貯水池の堆砂と排砂)・[§185](developer/185.md)(例題 sediment_bypass。土砂バイパストンネル。幅 1 セルの呑口が fluv_dzmax の上限で埋まる §185.2)・[§85](developer/085.md)(河口デルタ)・[§86](developer/086.md)(石灰岩の溶食)・[§86.9](developer/086.md)(dissol_src = 5 の裸岩の流出水を雨 − 岩への涵養で求めていた不具合の修正。検定 test/dissol の構成 J)・[§86.10](developer/086.md)(水量を書くものがない設定を開始時に止め、一部の項だけが 0 の設定は警告する。§177.5)・[§89](developer/089.md)(山地渓流)・[§89.32](developer/089.md)(給砂と岩盤床クリップの台帳の終了時の表示を ES 書式に。正味が負の容量給砂も出す)・[§92](developer/092.md)・[§96](developer/096.md)・[§101](developer/101.md)・[§167.3](developer/167.md)(平衡濃度給砂の係数をインスタンスごとの t_boundary へ)・[§170](developer/170.md)(掃流砂のループ 1 の写し 6 本を分岐に戻す。ループ 1 を持つ手続きは単一粒径の calc_fluvial と混合粒径の calc_fluvial_bmix の 2 本)・[§35.36](developer/035.md)(土砂・地形変化の解説と混合体流動の解説の日付の付いた注記を外し、結果が変わった変更を末尾の表に)・[§35.37](developer/035.md)(土砂輸送の解説 §10 に 7 行、土石流・斜面崩壊・動く底層の解説 §8 に 3 行。開発記録にあってガイドになかった変更。f_dbed = 3 の流動面の勾配の差分の向きを §3 に書いた。§8 の表の f_bedfines の参照先を章の節に直した)・[§175](developer/175.md)(土砂輸送と斜面・長期地形過程の解説の点検。コードとの食い違い 17 点と古い検証の数値を直した。175.3・175.4 で掃流砂の河床の更新・有効掃流力の比・混合粒径の層と遮蔽係数の図を足し、§3 に小見出しを付けた。175.5 で §6 の長い段落を分け、§9 の検証ケースの表を本文が挙げる 34 ケースにそろえた。175.6 で dissol_src = 5 の流出水の不具合を直した(§86.9))・[§197](developer/197.md)(崩落の自由面の高さを方向によらず測る rf_iso。正方形の窓・隣接セルの段差は対角方向の斜面で √2 倍に測り、塔が四角錐に崩れた。検定 test/rockfall の円錐。上り段差の掃流力の上限と側方溶食の壁の検出の同じ型)・[§197.5](developer/197.md)(rf_iso の既定を 1 にした。崩落を使う検定 3 ケースの判定と数値、海セル版の緩和の遅さ。例題の再計算は §197.7・§197.9)・[§197.7](developer/197.md)(例題 tower_karst の 4 構成の再計算。塔は崩落の限界勾配の丸い円錐・柱になり、steady には軸の 4 方向の溝が残る。§86.9 の流出水の修正も反映)・[§197.8](developer/197.md)(上り段差の掃流力の上限と側方溶食の向きの偏りを、直さずにユーザーガイドの精度の限界に書いた。側方溶食は斜めの壁が自動の配分で 5〜31 %、固定値で 13〜43 % 速く後退する)・[§197.9](developer/197.md)(崩落を使う例題の再計算。karst は形が変わらない。stone_forest は溝の交点の斜めの柱の角が崩れすぎて溝を埋めていたのが直り、badland は崩落が 17 % 減る。mesa は窓版で帽岩の縁が丸い肩になり、rc2 では曲がった断面に残る 1〜2 % の向きの違いが帽岩の星形に育ち、Δx = 4 m の窓版は初めの崖でしか崩れない。meander は安息角崩落が段差を tan 35°·Δx = 1.40 m に保つので H_c = 1.5 m では崩れず 1.2 m に下げ、浮遊砂の構成は河道が狭まる振る舞いに分かれた。数表の河床変化を河道だけの平均に。meander_cutoff は安息角 40° と組む崩落土塊がほとんど起きない(H_c = 1.8 m のまま README に書く)が、短絡と流れがループ 2 に戻る読み取りは変わらない)・[§197.10](developer/197.md)(安息角崩落と組むと崩落がほとんど起きない設定に起動時の注意を出す。限界の勾配 H_c/Δx・H_c/r_c が tan φ_r 以上、窓版は φ_r ≤ φ_t も。張り出しと基岩の崩落は調べない。検定 test/berode の rep35・rep60)・[§197.11](developer/197.md)(窓版の新しい測り方 rf_iso = 2(半径 r_c の円板の中のセルと、円の上の点を双一次補間で読む)。凸の肩で 1 が r_c より遠いセルの換算で対角方向を大きく測るのを除く。検定 test/rockfall の凸の肩の台地と円板の円錐。既定は 1 のまま)・[§197.12](developer/197.md)(rf_iso の既定を 2 にした。窓版の検定 rc・face の数値が変わり、張り出し版と berode・bedmix は 1 とビット一致。例題の再計算は handoff 00cg)・[§197.13](developer/197.md)(崩落を使う例題の既定の円板での再計算。badland は崩落で移す体積が 37 % 減り、1 が大きく測るのは窓の隅の換算による谷壁・谷頭の肩。谷頭の後退を抑える読み取りは変わらない。karst は崩落を安息角の超過が決めるので変わらない。mesa の rc2 は帽岩が多くの向きで円に近い形を保つが、対角で崩落が止まって切れ込む(崖の脚を双一次補間が高めに読み、対角の落差が約 1 % 小さい)。支え方式と Δx = 4 m の読み取りは変わらない。stone_forest は崩落が 2 % 減り、柱の縁の低下が 0.4〜0.7 m 小さい(窓は隅のセルで溝の交わる所を読んでいた)。tower_karst は主ケースが変わらず、steady の軸の 4 方向の溝は円板でも残り、base の円錐の格子の向きの間の急な斜面(最大 49°)が 47° までに収まった。handoff 00cg を閉じた)・[§176](developer/176.md)(混合体流動の解説の点検。f_dbed = 1 の石礫型と未成熟の境を、0.138 の固定から年報の規則 s tanφ/(6.7 + s) に直した。Takahashi ら(2001)の 0.138・0.03 との関係、影響を受ける検証ケース・例題。176.2 でコード・README と合わない解説の記述を直した。176.3・176.4 で連行則と間隙水の授受の図を足し、§3 に早見表と小見出しを置いて混合粒径との併用の箇条を縮めた。176.5 で §4 に小見出しと slide_dmax の図を置き、§7 の検証ケースの表に 6 ケースを足した)・[§177](developer/177.md)(土砂・地形変化の章の点検。コード・README と合わない記述 43 点を直した。177.4 で波浪の沿岸漂砂に dzmax の頭打ちを足さずに文書を実装に合わせ、基岩の崩落の岩屑を細粒分のない粗粒と書いた。177.5 で溶食の水量を書くものがない設定を開始時に止め、一部の項だけが 0 になる設定は警告にした)・[§182](developer/182.md)(浮遊砂の二次流の輸送 susp_secflow と検定 test/secsusp。段 A で r = N* h κ の計算を m_secflow へ移した)・[§183](developer/183.md)(急な湾曲での二次流の飽和 sec_sat と、濃い浮遊砂の警告・上限 susp_cmax。検定 test/secsusp の sat・cap と、例題 tsunami_harbor の mov_lin_ssec_sat)・[§202](developer/202.md)(幅 1 セルの格子の側方 Neumann の辺と掃流砂を止める)・[§203](developer/203.md)(濃度の鉛直分布から求める沈降の係数 f_suspbeta と、砂粒の粗度 sed_rn。検定 test/suspbeta)・[§204.5](developer/204.md)(海岸堤防の辺を掃流砂が通ること)

### 流木

- 現行: [流木](users_guide/driftwood.md)・[流木モデルの解説](users_guide/driftwood_models.md)
- 記録: [§50](developer/050.md)・[§50.12](developer/050.md)(test/driftwood の判定 (3) を遷緩点を越えた正味の運搬に。土石流で生じた流木の運搬は未検定)・[§204.6](developer/204.md)(海岸林の林床の侵食と木の流出: 試作で見た効き方と案)

### 溶岩流

- 現行: [溶岩流](users_guide/lavaflow.md)。既定値は [§66](developer/066.md)
- 記録: [§51](developer/051.md)・[§66](developer/066.md)・[§97](developer/097.md)(温度の移流の MUSCL)・[§99](developer/099.md)(流動の 8 近傍化)・[§35.36](developer/035.md)(溶岩流の章の日付の付いた注記を外し、結果が変わった変更を章の末尾の表に)・[§35.37](developer/035.md)(溶岩流の章の表に、固結した溶岩の下の土層の埋没 §51.6 の行)

### 沿岸の波浪場

- 現行: [沿岸の波浪場](users_guide/wavefield.md)・[沿岸の波浪場の解説](users_guide/wavefield_models.md)。設計の正本は docs/wavefield_plan.md
- 記録: [§84.15](developer/084.md)(波浪による沿岸漂砂)・[§90](developer/090.md)・[§90.29](developer/090.md)(遡上域の輸送の出典 Mayer & Kriebel 1994・Larson & Wamsley 2007 の書誌)・[§170.3](developer/170.md)(波浪場の掃流砂の写しを本体の分岐へ)・[§170.4](developer/170.md)(波浪場の掃流砂と岩盤下刻の併用を初期化で止める)・[§35.36](developer/035.md)(波浪場の解説の境界面の移流項の以前の形の説明を現在形にし、水理則の解説 §8 の表へリンクした)・[§179](developer/179.md)(章と解説をコードと検証ケースに照らして直し、handoff 00ab の発散と既知の問題を限界に載せ、構成と図を整理した)・[§179.3](developer/179.md)(家屋の空隙率 gv < 1 のセルの数と、ローラーを解かない規則波で効かない `wf_break_visc`・`f_wfsed_turb` の警告を開始時に表示)・[§180](developer/180.md)(離岸流の例題 rip_current と、溝のある沿岸砂州の水槽実験の再現 rip_current_lab。規則波の飽和の砕波がバーの谷の波高を高く見積もる)・[§90.27](developer/090.md)(反射の辺 wf_bc_side = 3 と検証ケース test/wfreflect。流れの壁は鏡映の線にならない)・[§90.28](developer/090.md)(流れの鏡映の境界は今は足さない。handoff 00bs を保留)・[§180.6](developer/180.md)(離岸流の例題を反射の辺で計算し直す。対称の線で切った領域と広い領域の差)

### 規定底面運動

- 現行: [規定底面運動](users_guide/bedmotion.md)・[規定底面運動の解説](users_guide/bedmotion_models.md)
- 記録: [§70](developer/070.md)

### 水質とスカラー輸送

- 現行: [水質](users_guide/wq.md)・[水質モデルの解説](users_guide/wq_models.md)。スカラー輸送の既定 f_scalar_scheme = 3 は [§78](developer/078.md)、代表値の表は [§66](developer/066.md)。蒸発で濃くなる物質(塩分)の扱い(水平の混合・析出と溶解・海から入る水の濃度)と、長期の計算の時間の圧縮([時間軸](users_guide/time.md))は [§145](developer/145.md)
- 記録: [§30](developer/030.md)・[§30.11](developer/030.md)(区間流入と水位規定セルの境界濃度を計算の初めにも埋め、再開を通しの計算と一致させる。handoff 1l)・[§30.12](developer/030.md)(地下水の段を鉛直と側方の 2 つの手続きに分け、水質の浸透の同伴・雨の物質の投入・Kd の検査を手続きに切り出す。等価)・[§30.13](developer/030.md)(雨の物質を浸透より前に入れ、浸透の同伴を地下水の側方の段より前に移す。雨の後に地表に物質が残らず、湧き出す水の濃度がしみ込んだ水の濃度に等しい)・[§66](developer/066.md)・[§78](developer/078.md)・[§145](developer/145.md)・[§35.36](developer/035.md)(水質の章の日付の付いた注記を外し、結果が変わった変更を解説 §11 の表に)・[§35.37](developer/035.md)(水質の解説 §11 の表に、初期濃度の物質を海セルに置かない修正 §30.8 の行)・[§187](developer/187.md)(章と解説の点検。§187.1 で水平の混合を仮想壁面 — 河道の堤防・海岸堤防・水田の畦畔と落水口 — の辺で止め、§187.2 で海セルに負荷を入れないようにし、§187.3 で発生源の群の番号の飛びと負の時系列を起動時に止め、§187.4 で章と解説のコードとの食い違いを直して書いていなかった挙動を足し、§187.5 で節を並べ替えて小節を立て、説明の図を 4 枚足した。Kd と浸透で干上がるセルの粒子態は handoff 00bw)

### 計測・出力・可視化

- 現行: [計測](users_guide/record.md)・[入出力の形式](users_guide/io.md)・[時刻の管理](users_guide/time.md)(表示と出力の間隔・窓)
- 記録: [§24](developer/024.md)(フラックス測線の DDA 階段面)・[§25](developer/025.md)・[§33](developer/033.md)(画面・Log の表示列)・[§160](developer/160.md)(時刻の欄を 1000 時間以上も幅 12 文字で。長い計算の桁あふれ)・[§160.5](developer/160.md)(数値の時刻の列が幅に収まらないとき、小数の桁数を保った最小の幅で書く。handoff 00bb)・[§160.6](developer/160.md)(間隔と窓の秒数をステップ数にした値のあふれを上限で止め、総ステップ数が上限以上の設定を開始時に止める。検定 test/prmap)・[§160.7](developer/160.md)(テキストのラスタの値の書式 f12.4 の限界を文書に書き、bil・GeoTIFF に誘導する。文書のみ)・[§36](developer/036.md)(実座標指定)・[§36.5](developer/036.md)(経緯度の GeoTIFF の実データ(教材 chichibu)で、度の実座標指定がセル番号指定と同じセルになることを確認し、教材の設定例と README の単位の誤記 (m) を直した。旧仕様の向きで書かれた実座標指定の設定が残っていないことも確認。handoff 1h)・[§36.6](developer/036.md)(単精度のビルドで実座標が有効数字 7 桁に丸まっていたのを、m_georef の約束どおり PREC によらず real64 で持つように直した。倍精度はビット一致。handoff 0c)・[§39](developer/039.md)(貯水量の台帳 S)・[§43](developer/043.md)・[§44](developer/044.md)(out2vtk と X0000)・[§43.3](developer/043.md)(out2vtk の txt の読み込みの速さ。大きな格子は bil・GeoTIFF を案内。handoff 1p)・[§68.33](developer/068.md)・[§122](developer/122.md)(プローブの Dm の列)・[§156.2](developer/156.md)(構造物の流量の台帳 result/structures/)・[§163](developer/163.md)(プローブ・測線の CSV の見出しの座標を、セル番号指定でも実座標にそろえる。検定 test/recordxy)・[§163.6](developer/163.md)(測線の見出しの長さを Δx ≠ Δy の格子でも定義どおりに)・[§163.8](developer/163.md)(経緯度格子の見出しの座標を度・小数 6 桁で書き、単位の表記を (deg) にする。検定 test/recordxy の経緯度の格子。handoff 00be)・[§35.37](developer/035.md)(計測の章の末尾に結果が変わった変更の表を作り、測線のエッジ流量方式 §24.2 の行を置いた。F9999 を説明するコメント 3 か所を今の定義に直した)

### 入力と前処理

- 現行: policy.md の方針 11・12。[地理情報](users_guide/geoinfo.md)・[入出力の形式](users_guide/io.md)・[座標系の管理](users_guide/coordinates.md)・[初期条件](users_guide/initial.md)(窪地充填の水位と排水口の規則は [§199](developer/199.md))。GeoTIFF の入出力と座標管理(m_geotiff・m_georef)の設計・決定・検証の記録は [docs/geotiff_plan.md](geotiff_plan.md) の §8〜§10 が正本(開発記録の節は持たない)
- 記録: [§40](developer/040.md)(土地利用からのマスク生成)・[§41](developer/041.md)(f_rntype = 2 の廃止と「物理量は直接与える」)・[§88](developer/088.md)・[§35.40](developer/035.md)(地理情報の章に、領域マスクの決まり方と窓・ため池の貯留の出入り・海岸堤防の置き方と水理モードの図を足し、土層の要否を表にした)・[§199](developer/199.md)(初期条件の窪地充填 f_fill_depres を優先度付きの充填にし、格子の端・計算の外・海を排水口にした。2・3 で排水口に届かない河道は止める。検定 test/filldep)

### ネスティング

- 現行: [ネスティング(多段格子)](users_guide/nest.md)・[ネスティングの解説](users_guide/nest_models.md)。設計の正本は docs/nesting_plan.md
- 記録: [§71](developer/071.md)・[§72](developer/072.md)・[§73](developer/073.md)・[§74](developer/074.md)・[§75](developer/075.md)・[§167.3](developer/167.md)(複数インスタンスで平衡濃度給砂の係数が最後に初期化した格子の値になる誤りの修正)・[§167.4](developer/167.md)(モジュール変数の台帳の検査を CI へ)・[§171.3](developer/171.md)(m_ffactor の状態を opt%ff へ移し、B 群から外す)

### BMI(外部連携)

- 現行: bmi/README.md。設計の文書は docs/bmi_plan.md
- 記録: [§53](developer/053.md)〜[§60](developer/060.md)・[§73](developer/073.md)・[§76](developer/076.md)・[§76.1](developer/076.md)(test/bmi_vars の判定 E に違う値の set を足す)・[§76.2](developer/076.md)(Green-Ampt の hg の set を受理する。累積浸透深は hg そのもので私有の状態がない。判定 C・F を毛管吸引の項つきの離散式で)・[§77](developer/077.md)・[§133](developer/133.md)(ダムの量の公開と外部運転)・[§133.8](developer/133.md)(test/bmi_dam の工程ごとに結果のフォルダを分け、判定 A を rtol = 0 に)

### 公開・文書・言語

- 現行: docs/multilingual.md(多言語化の規約)・[§34](developer/034.md)(公開体制と言語方針)・[§35](developer/035.md)(利用者向け文書の構成)・本書の「引用と記録のしかた」と [§116](developer/116.md)(開発記録と引き継ぎメモの分割と書き方)・[§34.10](developer/034.md)(図の形式。線の図は SVG、面を塗る図は可逆 WebP。test/Scripts/figsave.py で保存し、tools/figs/check.py が検査)・[§35.36](developer/035.md)(ユーザーガイドの日付は章ごとの「結果が変わった変更」の表に置き、本文には書かない。表の形と置き場所。本文の日付は tools/consistency/check.py の dates が検査)・[§35.38](developer/035.md)(ユーザーガイドの目次の各行の説明。章の行は機能・現象を、解説の行は主な話題を短く並べ、既定値・件数・経緯を書かない。印は末尾の「(入門)」「(中級〜上級)」だけ。tools/consistency/check.py の toc が検査)・[§174](developer/174.md)(ユーザーガイドの章・解説と、docs 直下の文書(目次のページと作業記録を除く)と、例題・検証ケース・チュートリアルの各ページの最初に、## の見出しへのリンクを並べた目次を置く。目次は tools/consistency/check.py の pagetoc、利用者向けの文書の見出しへのリンク #… は anchors が検査)・[§193.17](developer/193.md)(例題の図化スクリプトは README に載せる図だけを既定で書き出し、ほかの図は引数 all で書き出す。載せていない図はリポジトリに置かない)・[§178](developer/178.md)(表の行のセルの数を区切り行にそろえ、表の後に空行を置く。セルの中の `|` は `\|` と書く。tools/consistency/check.py の tables が検査)・[§195](developer/195.md)(方針 14 の文書の型。章のページは使い方を前面に出し、解説のページは一般論 → ENCflow の実装 → そこから導かれる使い方 → 限界の順に書く。既存の解説ページへの遡及は handoff 00cd)
- 記録: [§34](developer/034.md)・[§35](developer/035.md)・[§193](developer/193.md)(§35 の続き。193.1 で 8 近傍と 4 近傍の入門ページの文献の引用を減らした。193.2 で他モデルとの比較の出典を末尾に移し、ポジショニング所見を書き直した。193.3 で比較の ENCflow 側の記述を現状に合わせて直した。193.4 で 8 近傍と 4 近傍の 4 節の通過幅の参照先を、斜めの配分比の解説の冒頭の図にした)・[§105](developer/105.md)(浅水方程式の入門ページ)・[§105.1](developer/105.md)(Ponce ら 1978 の運動波・拡散波の判定値を原論文で確かめた)・[§116](developer/116.md)・[§116.9](developer/116.md)(handoff 00ac を閉じた。200 KB を超えた §68 の続きの節は足す内容ができたときに起こし、平文の §N の直リンク化はしない)・[§35.19](developer/035.md)(検証ケースの README の様式と、図・数式の検査 testfigs・math)・[§35.20](developer/035.md)(図の保留の一覧を外した。移行のための保留の一覧は空になったら外す)・[§35.22](developer/035.md)(検証ケースの注釈・docstring の誤りと古い記述を直した。値は README と記録からだけ取る)・[§35.23](developer/035.md)(検証ケースの表示と片付けを直した)・[§35.24](developer/035.md)(Run_MPI.sh が逐次の複製との比較を飛ばすときは WARNING を出す。creep の Run.sh が result_serial/ を作る)・[§34.6](developer/034.md)(リポジトリの取り方を使い方で分ける。部分取得 get.sh。開発は全部を取り出して行う)・[§34.7](developer/034.md)(トップレベルの Makefile が取り出していないディレクトリを飛ばす。SMPLDIRS に残っていた h-plane を外した)・[§34.8](developer/034.md)(最新版の確認と更新の説明を install.md 8 章に独立させた。更新後は make clean から作り直す)・[§34.9](developer/034.md)(get.sh update。make.inc の冒頭の注記を自動の全再ビルドに合わせた)・[§34.10](developer/034.md)(図の形式を拡張子で選ぶ保存の関数 figsave と、形式の検査 tools/figs/check.py)・[§34.11](developer/034.md)(ユーザーガイドの図を SVG に切り替えた。駆動の最後に guide/_publish.py が仕上げる)・[§34.13](developer/034.md)(取り方の既定を一括クローン git clone --filter=blob:none にした。部分取得は回線が遅いときなどの方法)・[§34.14](developer/034.md)(検証ケースの図を画素が同じ可逆 WebP に変換した。保存の名前と参照を .webp にし、翻訳の確認の記録を付け替えた)・[§34.15](developer/034.md)(部分取得と get.sh の説明を独立した文書 docs/partial_checkout.md にした。install.md 1.1 は案内だけ)・[§34.16](developer/034.md)(箇条の中の数式 8 か所を太字の見出しの段落に直し、検査 math の保留の一覧 MATH_LIST_PENDING を外した)・[§34.17](developer/034.md)(インストールガイド 1 章を手順ごとの小節に分け、Ubuntu の手順に apt update を足し、最初のビルドを make -j4 install にそろえた)・[§34.18](developer/034.md)(インストールガイドのアンインストールを 9 章にし、別に入れたツールはディレクトリを消しても残ることと外し方を書いた)・[§34.19](developer/034.md)(ダウンロードした文書を手元で読む案内 docs/reading.md を起こした。VS Code と脚注の拡張機能 Markdown Footnotes を勧め、Markdown で書く理由と欠点を書いた。.vscode/extensions.json は置かない)・[§34.20](developer/034.md)(見出しに数式を書かない。見出しの id を GitHub は数式の文字を残して、VS Code は落として作り、リンクが片方で切れる。8 つの見出しを直し、検査 math に規則を足した)・[§34.21](developer/034.md)(角括弧の直後に空白なしで括弧書きが続き、リンクになっていた 14 か所(計画書 10・開発記録 3・引き継ぎ 1)を直した。脚注でない角括弧も、括弧との間に空白を置く)・[§34.22](developer/034.md)(脚注の直後に括弧書きが続く 15 か所(ユーザーガイド 9・検証ケース 6)を直し、検査 footnotes を足した。括弧の中まで文献が裏付けるように読めるところは、括弧書きを文に分けた)・[§172.3](developer/172.md)(図 parallel_bands を SVG に描き直した。ガイドの模式図は字形を図形で書くので、描いた環境のフォントで字形が決まる)・[§35.36](developer/035.md)(ユーザーガイドの日付の付いた注記を章ごとの表にそろえる。調査・決定・浅水流の解説)・[§35.37](developer/035.md)(結果が変わった変更の表に、v0.9.0 より後の変更で表になかったものを足す。範囲・探し方・載せないもの。リリースノートの「数値結果に影響する変更」を表の行から作る手順を §34.4 に)・[§35.38](developer/035.md)(ユーザーガイドの目次の各行の説明を短くそろえ、検査 toc を足す。調査・規約・全パラメータ索引の件数は残す)・[§174](developer/174.md)(章・解説の 59 ページに目次を置き、「 · 」の飛び先の行を置き換え、検査 pagetoc・anchors を足す。例題 debris_dam の英語版の切れた見出しへのリンク 4 本を直した。174.4 で例題 58・検証ケース 135・チュートリアル 3 ページにも置き、pagetoc の範囲を広げた。174.5 で見出しの id がその他の数字(①・³)を残していた誤りを直し、GitHub の描いた id と 7,113 個を突き合わせた。174.6 で docs 直下の 10 文書にも置き、pagetoc の範囲を広げた。174.7 で例題 benchmark の下の 2 ケースの抜けを直し、pagetoc の範囲を深いフォルダーに広げた)・[§175.2](developer/175.md)(解説の検証の数値の書き方。丸めの水準の一致は数値でなく「丸めの範囲で一致」と書き、精度の数値は README に合わせる)・[§193.5](developer/193.md)(ユーザーガイドの箇条の中の数式 10 ページを太字見出しの段落に書き直し、保留の一覧 MATH_LIST_PENDING を外した)・[§193.6](developer/193.md)(検証ケースの README の書き直しで見つけた、記録・設計文書・検定の表示の食い違い 6 件を今の版で確かめて直した。記録の本文は残し参照を足す)・[§193.7](developer/193.md)(その続き: 地下水・水質・溶食・波・土砂・測線・急流・BMI の記録と設計文書の食い違いを今の版で確かめて直し、debris・gvsed の MPI np = 1・4 を確かめた)・[§193.8](developer/193.md)(その続き: 井戸揚水・凍土・管路の既定値・creep・wfdoppler・gtif の出典と「独自」の明記の抜けを直した)・[§193.9](developer/193.md)(その続き: 検定の解析・判定のスクリプト 7 本の重力加速度を実行ファイルの既定 9.8 にそろえ、nhbottom の線形理論を判定する記録点 P3 の位置で取り、nhbore の速さの当てはめから東の壁に達した出力を除いた。例題 2 つは次の再計算で直す)・[§193.10](developer/193.md)(その続き: 検定のスクリプトの見落としを塞いだ。prmap の画面の行を行全体で比べ、saltledger の台帳の時刻を dt_file から出し、wfswash の窓の添字を格子の内に限り、icevap は result の全ファイルを比べ、creep・stencil9・tracer の Makefile の clean と入力の作り直しを直した)・[§193.11](developer/193.md)(その続き: vzzone の dup と sfzone の bflow・dflt・et_steady・steady を MPI でも回し、wfshoal の再開は台帳の全列を比べ、dissol・glacier の Run.sh が逐次の結果を _serial に写し、avalanche の図は判定と同じ常微分方程式の解を使い、dbrock は掛けた後の許容を表示する。make clean の約束は未決)・[§193.12](developer/193.md)(その続き: damwq の放流とため池を完全混合の解析値と、slide の構成 3 の Fs9999 を式の値と比べ、icevap の貯留と蒸発の釣り合いを Check_icevap.py で判定し、utils/river_flowline の README に D8 の勾配を添字の距離で測る規約を書いた)・[§193.13](developer/193.md)(その続き: sewer_wq の水の総量・台帳の閉合・死滅の累積を Check_sewer_wq.py で、repose の最も急な勾配が安息角に届くこと(緩みすぎない)を判定に入れた)・[§193.14](developer/193.md)(その続き: coastal_drain の管路の 25 セルと機場の取水セルの hgc を解析の平衡と水頭の許容 1 cm で比べ、硬い変種も Run_stiff.sh で判定し、param の冒頭の注釈を今の構成に合わせた)・[§193.15](developer/193.md)(その続き: 岩盤の剥離の閾値つきの形の出典を Tucker & Slingerland (1997) の式 (15) で確かめ、sediment.md と rockinc の README の「照合中」を書き直した。m ≠ 1 の形の典拠は未確認)・[§193.16](developer/193.md)(その続き: test/culvert の台帳と流量則・体積の収支・単調性・流量則からの差を Check_culvert.py の判定 2〜5 にした)・[§193.17](developer/193.md)(例題の図化スクリプトは README に載せる図だけを既定で書き出し、ほかは引数 all で書き出す。載せていない図はリポジトリに置かない。mesa・badland_round・badland_storm の図 37 枚を消した)・[§193.18](developer/193.md)(例題 mesa の補足 3 を要点・比較の図・数表から先に書く形に組み直し、方式ごとの横断の図 8 組を比較の図 1 枚にした)・[§193.19](developer/193.md)(例題 mesa の補足 1 に終盤の台地の数表を足した。bench の大きい台地の「崩れ」は直線の後退で帽岩が尽きた後の低下。等価半径と頂の高さの数表を全時刻で出す)・[§193.20](developer/193.md)(例題 catchment_metal の結果をまとめから書く形に組み直し、ステップ 6・6b を 1 つの節にした)・[§178](developer/178.md)(表のセルを分けていた `|` と、表の直後に空行なしで続けた行を直し、検査 tables を足した)・[§4.7](developer/004.md)(シェル・Python のスクリプトの表示を英語に直し、§34.2 と実態をそろえた。検査 console)・[§195](developer/195.md)(文書群の 3 つの目的と方針 14 の決定、解説のページ 31 件の今の形の分類、最初の適用の front_lag.md)

### 例題・教材・データ

- 現行: examples/README.md・tutorials/
- 記録: [§84.24](developer/084.md)(例題 reservoir_sediment の再計算と §84.20 の寄与)・[§104](developer/104.md)(examples/benchmark の再構築)・[§109](developer/109.md)・[§111](developer/111.md)・[§115](developer/115.md)・[§117](developer/117.md)(例題 source_area の作成と検討)・[§120](developer/120.md)(例題 joganji_flume。公開の実験データとの比較)・[§124](developer/124.md)(例題 tsunami_meander。論文の図から読んだ計測値との比較)・[§125](developer/125.md)(例題 coastal_compound_flood。沿岸の町の複合浸水)・[§126](developer/126.md)(例題 snow_avalanche。雪崩の設定の型の見直し)・[§131](developer/131.md)(例題 confluence_backwater。合流点の背水による支川の氾濫)・[§135](developer/135.md)(例題 coarse_channel。粗い格子で川を表す表し方の系統的な確かめ。§135.6 で占有率で作る河道マスクを中心に組み替え)・[§138](developer/138.md)(例題 coarse_channel の系列 fmin と、幅を使う例題の注記)・[§140](developer/140.md)(例題 debris_fan_flume。論文の図から読んだ値との比較・[§141](developer/141.md)(例題 debris_dam の粒度の幅を持つ堤体))・[§144](developer/144.md)(例題 debris_fan_flume・debris_dam に、侵食を動ける粒径階に限る f_dbsel のケース)・[§147](developer/147.md)(例題 toce_urban。公開の実験データとの比較、格子の大きさと向きへの依存、拡散項、建物を空隙率で表す粗い格子)・[§150](developer/150.md)(例題 debris_dam のケースを組み直す: 形成と決壊を保存と再開で続け、文書を 2 つに)・[§153](developer/153.md)(例題 reservoir_sediment。観測の範囲・経験式・モデル自身の理論値との比べ)・[§155](developer/155.md)(例題 tidal_aquifer。潮汐法と地下ダムの止水壁を挟む潮汐応答、塩水化した帯水層に壁を造る)・[§156.5](developer/156.md)(例題 underground_mall。地上と地下の 6 つの階を 1 枚の格子に並べる。止水板・堰の係数・格子による違い)・[§158](developer/158.md)(例題 river_bank_storage。洪水による河岸貯留を線形の理論と比べ、効く条件と効かない条件を並べる)・[§159](developer/159.md)(例題 snowmelt_frost。同じ雪の量で、地面の凍り方と雪の降る時期を変える)・[§162](developer/162.md)(例題 retention_basin・detention_infiltration。遊水地の入れ方と洪水の形、開発地の調整池と浸透施設)・[§180](developer/180.md)(例題 rip_current・rip_current_lab。論文の図から読んだ計測値との比較。例題の図化スクリプトから figsave を使う形)・[§181](developer/181.md)(例題 tsunami_harbor。公開の実験データとの比較、巻き上げの式の置き換えと係数の校正、例題の図を figsave で描く形)・[§189](developer/189.md)(例題 tsunami_mangrove。公開の実験データとの比較、樹木の模型の諸元から作る C_D·a、樹林なしの建物の前のせき止め、計測の時刻の食い違い)・[§190](developer/190.md)(例題 floodplain_forest。公開の実験データとの比較、データにない河床の粗度を 2 つの計測に合わせる較正、林の中の流速の食い違いを運動量と流量の収支で調べる)・[§191](developer/191.md)(例題 breach_forest。論文の図の画像から読み取った計測値との比較、段落ちの境界の作り方、乾いた床の前縁の遅れの切り分け、家屋を解像しない粗い格子)・[§191.10](developer/191.md)(同じ例題の感度の 4 近傍を f_front_velocity = 1 に替え、前縁の遅れの仕組みは解説のページへ誘導した)・[§204](developer/204.md)(例題 tsunami_dune・tsunami_deposit。公開の水理実験との比較と、理想化した断面での海岸堤防・海岸林の効果。採取試料とレーザーの地形の食い違い、沖の端の反射)
## 全節の一覧

- [§1](developer/001.md) 実数精度の方針
- [§2](developer/002.md) 単一ソース MPI 方式
- [§3](developer/003.md) ビルドシステム
- [§4](developer/004.md) エラー処理・メッセージ出力
- [§5](developer/005.md) is_root ガードの規約
- [§6](developer/006.md) 文字列・メッセージの組み立て
- [§7](developer/007.md) 状態変数の時刻規約(m_swflow_enc)
- [§8](developer/008.md) OpenMP の決定性
- [§9](developer/009.md) コンパイラ間の既知の差(仕様であってバグではない)
- [§10](developer/010.md) 回帰テスト運用
- [§11](developer/011.md) MPI 化の設計原則(分割実装の基準)
- [§12](developer/012.md) モジュール設計の規約
- [§13](developer/013.md) Fortran の落とし穴(実際に踏んだもの)
- [§14](developer/014.md) 性能に関するメモ
- [§15](developer/015.md) 境界条件(外縁4辺・内部ソース)
- [§16](developer/016.md) 地下水モジュール(m_gwflow)の設計(2026-08-05 決定)
- [§17](developer/017.md) 堤防(仮想壁面)モデルの設計(2026-08-06 決定)
- [§18](developer/018.md) 河道水理モデル(fn_channel: 開口補正・サブグリッド河道幅)の設計(2026-08-06 決定)
- [§19](developer/019.md) 地形変化モジュール(m_geomorph)の実装(2026-08-07)
- [§20](developer/020.md) 運動方程式の拡散項(f_diffusion_term。2026-08-07 実装)
- [§21](developer/021.md) 移流項 taxy の乾湿遷移時の古い値の除去(2026-08-07 挙動変更)
- [§22](developer/022.md) 内部水理構造物族(fn_structure: ポンプ・カルバート等)の設計(2026-08-07 決定)
- [§23](developer/023.md) 海域マスクと潮位境界(m_tide)の設計(2026-08-08 決定)
- [§24](developer/024.md) フラックス測線の計測方式(DDA 階段面。2026-08-08 変更)
- [§25](developer/025.md) 貯水量統計 S(領域平均貯留高)の定義変更(2026-08-08)
- [§26](developer/026.md) 河道断面形の一般化 σ(h) = (h/D)^m(2026-08-08 実装)
- [§27](developer/027.md) 蒸発散(&list_evap。2026-08-09 実装)
- [§28](developer/028.md) 土石流・地滑りモデル(f_debris / f_release / f_slide。2026-08-09 実装)
- [§29](developer/029.md) 気象強制場 m_meteo と暦の正本化(2026-08-09 分離)
- [§30](developer/030.md) 水質(負荷流出)モジュール m_wq(&list_wq。2026-08-09 実装)
- [§31](developer/031.md) 積雪・融雪モジュール m_snow(&list_snow。2026-08-10 実装)
- [§32](developer/032.md) 長期地形変動(LEM 化。2026-08-10 実装)
- [§33](developer/033.md) 画面・Log 表示列(f_disp_*。2026-08-13 実装)
- [§34](developer/034.md) 公開体制と言語方針(2026-08-13 決定)
- [§35](developer/035.md) ユーザー向けドキュメントの構成方針(2026-08-14 決定)
- [§36](developer/036.md) 計測の実座標指定(2026-08-14 決定・実装)
- [§37](developer/037.md) f_check_cfl の既定を 1 に変更(2026-08-14)
- [§38](developer/038.md) rn0_rw の適用条件の独立化(2026-08-14 変更)
- [§39](developer/039.md) S 台帳の乾燥セル hg 漏れ修正と閉流域の診断記録(2026-08-14)
- [§40](developer/040.md) 土地利用からのマスク生成は前処理ユーティリティで行う(2026-08-15 決定・実装)
- [§41](developer/041.md) f_rntype=2(土地利用から粗度)の廃止と「物理量は直接与える」原則(2026-08-15 決定・実装)
- [§42](developer/042.md) 全域スケール自動配列のヒープ化(2026-08-16)
- [§43](developer/043.md) ParaView 可視化は後処理ユーティリティ out2vtk で行う(2026-08-16 決定・実装)
- [§44](developer/044.md) 領域マスクの常時出力 X0000 と out2vtk の非表示対応(2026-08-16 決定・実装)
- [§45](developer/045.md) 氷河モジュール m_glacier(fn_glacier。2026-08-16 実装)
- [§46](developer/046.md) 管路連続体層 m_gwflow_conduit(f_gwconduit。2026-08-18 実装)
- [§47](developer/047.md) 淡塩2層(鋭利界面)モジュール m_saltwater(fn_salt。2026-08-18 実装)
- [§48](developer/048.md) 乾式斜面侵食 m_geomorph_splash(f_splash。2026-08-20 実装)
- [§49](developer/049.md) 土壌雨量指数 m_swi(fn_swi。2026-08-20 実装)
- [§50](developer/050.md) 流木モジュール m_driftwood(fn_driftwood。2026-08-21 設計合意)
- [§51](developer/051.md) 溶岩流モジュール m_lavaflow(fn_lavaflow。2026-08-23 実装)
- [§52](developer/052.md) 通過幅ゼロのエッジを運動方程式の対象外に(2026-08-24)
- [§53](developer/053.md) m_main のライフサイクル API 化(BMI 対応 段1。2026-08-28 実装)
- [§54](developer/054.md) BMI アダプタ bmi/(BMI 対応 段2。2026-08-28 実装)
- [§55](developer/055.md) BMI の C 相互運用層と Python サンプル(BMI 対応 段2.5。2026-08-28 実装)
- [§56](developer/056.md) BMI set_value による外部降水供給(逐次。2026-08-28 実装)
- [§57](developer/057.md) BMI set_value による z・h の外部設定(逐次。2026-08-28 設計合意・実装)
- [§58](developer/058.md) BMI の MPI 対応(段3。2026-08-28 実装)
- [§59](developer/059.md) bmi-tester 適合性確認と再 initialize 対応(2026-08-28 実施)
- [§60](developer/060.md) BMI 公開変数の第2弾: 常時確保のセル量(2026-08-29 実装)
- [§61](developer/061.md) 動く底層 f_bedslide(地滑り津波の移動海底源。2026-09-30 実装)
- [§62](developer/062.md) geomorph パラメータの既定値方針(2026-09-30 実装)
- [§63](developer/063.md) 家屋破壊・瓦礫モジュール m_bldgdebris と空隙率の状態化(2026-10-01 設計合意)
- [§64](developer/064.md) gwflow パラメータの既定値方針(2026-10-01 実装。§62 の展開)
- [§65](developer/065.md) snow・glacier パラメータの既定値方針(2026-10-01 実装。§62・§64 の展開)
- [§66](developer/066.md) intercept・evap・lavaflow の既定値と wq の代表値表(2026-10-01 実装。§62・§64 の展開)
- [§67](developer/067.md) 潮位・海面(m_tide)の最小入力(2026-10-01 実装。§62 の展開)
- [§68](developer/068.md) 移流項の改良: 現行スキームの評価と段階的方針(2026-10-01 設計合意)
- [§69](developer/069.md) 非静水圧(1 層 NH)拡張の設計決定(2026-10-05 合意。実装は段階的)
- [§70](developer/070.md) 規定底面運動 fn_bedmotion(地盤変位の時刻歴で z を強制。2026-10-06 実装)
- [§71](developer/071.md) 複数インスタンス化 Phase 0: 私有状態の「所有の明示」と等価性検証のフラグ(2026-10-09 実装)
- [§72](developer/072.md) 多段ネスティング Phase 1: 一方向・同一 dt の帯 Dirichlet(2026-10-09 実装)
- [§73](developer/073.md) 多段ネスティング Phase 5: BMI の多格子公開(2026-10-10 実装)
- [§74](developer/074.md) 多段ネスティング: Flather 放射 nest_bc = 3(2026-10-10 実装)
- [§75](developer/075.md) 多段ネスティング: 非静水圧の φ の帯(2026-10-10 実装)
- [§76](developer/076.md) BMI 公開変数の第3弾: 動的変数表と機能依存の状態量の get / set(2026-10-11 実装)
- [§77](developer/077.md) BMI set_value による粗度係数 rn の外部上書き: P 区分(パラメータ)の新設(2026-10-11 設計合意・実装)
- [§78](developer/078.md) スカラー輸送のリンクごとの MUSCL(f_scalar_scheme。2026-10-13 設計合意・実装)
- [§79](developer/079.md) 領域マスク外の計算負荷の削減: 行窓 wy のマスク化とエッジ流量・動的開口表の窓限定(2026-10-15 実装)
- [§80](developer/080.md) x 方向の確保範囲 dcp%ish/ieh(第二段 C。2026-10-16 設計合意・実装)
- [§81](developer/081.md) 第二段 (D1): 常駐の全域配列の窓化(2026-10-16 設計合意・実装)
- [§82](developer/082.md) 第二段 (D2): 入力の窓読みと初期化一時の窓形化(2026-10-16 実装)
- [§83](developer/083.md) 第二段 (D3): save/restore のストリーミング(2026-10-16 実装)
- [§84](developer/084.md) 蛇行・河岸侵食・流砂方向補正(段階計画の記録。2026-10-17 合意)
- [§85](developer/085.md) 河口デルタ形成の試行(2026-10-20〜21。記録は docs/delta_plan.md)
- [§86](developer/086.md) 石灰岩の溶食 f_dissol(カルスト地形。2026-10-21 実装)
- [§87](developer/087.md) 鉛直不飽和浸透(VZ)流出モデル m_vzflow(fn_vz。2026-10-26 設計合意)
- [§88](developer/088.md) 降雨分布の時間の単位(dt_mapunit・dt_maplist)の仕様と修正(2026-10-27)
- [§89](developer/089.md) 山地渓流の地形発達: 流水による岩盤下刻 f_rockinc(第 1 段)と深さ依存クリープ(第 2 段)(2026-10-27 合意・実装)
- [§90](developer/090.md) 沿岸の波浪場モデル m_wavefield(fn_wavefield。2026-10-27 設計合意)
- [§91](developer/091.md) 急勾配の重力補正の cos²θ を地盤の勾配の大きさで求める(格子の向きによる有効重力の偏りの修正。2026-11-04 挙動変更)
- [§92](developer/092.md) 斜面の最急勾配 slope8 を D∞(Tarboton 1997)で求める(8 方向の勾配の最大による格子の向きの偏りの修正。2026-11-04 挙動変更)
- [§93](developer/093.md) 斜面に沿う摩擦と流砂のせん断(f_gravity_correction = 2。2026-11-05 機能追加、同日に既定へ)
- [§94](developer/094.md) セルの流出の合計による過大な流出の抑制(辺ごとの抑制の取りこぼしによる負の水深の修正。2026-11-05 不具合修正)
- [§95](developer/095.md) エッジ水深の上流側を新しい流速の向きで決める(f_hcap_upwind。静止から流れ出す辺の頭打ちの抜けの修正。2026-11-05 挙動変更)
- [§96](developer/096.md) 拡散型プロセスの 4 近傍の異方性: クリープと乾式斜面侵食の曲率の 9 点化(2026-11-05 合意・段 1 を実装)
- [§97](developer/097.md) 溶岩の温度の移流の MUSCL(f_lvtemp_scheme。2026-11-05。§96 の段 2)
- [§98](developer/098.md) 地下水の層が共有する通過幅: 管路層の分離と斜めの配分の不一致の検出(2026-11-05)
- [§99](developer/099.md) 氷河の SIA・溶岩流の流動の 8 近傍化(lv_diagratio・gl_diagratio。案 A の動的な振り替え。2026-11-05。§96 の段 3)
- [§100](developer/100.md) 水面の勾配の項の可変の重力 g′(f_gravity_correction = 3。案 D + E の試作。2026-11-06)
- [§101](developer/101.md) 混合体流動の抵抗則を斜面に沿って評価する(f_gravity_correction ≥ 2。2026-11-06 挙動変更。案 A)
- [§102](developer/102.md) 運動量保存形移流の流入面の風上値を、面のセルへ実際に水を運ぶ全リンクの流量で重み付けする f_advection_donor = 2(逓減期のハイドログラフの跳ねの原因と対策。2026-11-06 設計合意・実装。2026-11-07 に後継の 3 を追加して 2 は廃止。同日 3 に側方面の乾湿判定の連続化を追加。2026-11-08 に 3 の流向面の判定を薄い供給元に限定。2026-11-09 に 3 を既定に)
- [§103](developer/103.md) fn_reservoir の廃止(2026-11-10 挙動変更。利用者の提案と「全て推奨で」)
- [§104](developer/104.md) examples/benchmark の再構築(2026-11-10。利用者の指示「完全に再構築」「STG を使わず ENC の p_diagratio で 4 近傍に」)
- [§105](developer/105.md) 浅水方程式の入門ページと `f_govequation = 1` の呼称(2026-11-11。利用者の依頼)
- [§106](developer/106.md) 貯留関数法の区画流出 m_sfm(fn_sfm。2026-11-11 合意・実装)と区画流出の共通基盤 m_zonerunoff
- [§107](developer/107.md) ENC の家屋の抗力項の次元の修正(係数に水深を掛けていた誤り。2026-11-12 不具合修正)
- [§108](developer/108.md) エッジ水深のエネルギー頭の頭打ちを、地盤が送り手の水位より高い濡れた受け手にも(f_dry_head_cap = 2。2026-11-13 機能追加、同日に既定を 2 に = §108.8、境目のつなぎ = §108.9)
- [§109](developer/109.md) 秩父のデータの河道マスクを、標高の落水線に載せ直す(2026-11-13。利用者の指摘と決定)
- [§110](developer/110.md) 河道の向きが変わる場所の移流項: 屈曲直後の辺の慣性の欠落と、越流する谷壁の辺による本流のブレーキ(50 m 格子の流況の切り替わりの原因。2026-11-14 発見。屈曲直後の辺の慣性は f_advection_bend で実装し、2026-11-15 から既定 1 = §110.10・§110.18。側方面のブレーキと合流の損失は f_advection_lateral = 1、河岸へのあふれ始めは f_dry_head_cap = 3 で実装し、2026-11-16 から既定 = §110.22〜§110.32)
- [§111](developer/111.md) 窪地処理でできた河道の平坦区間: 池の頭の自励振動(秩父 100 m 格子の測線 3)と、平坦区間の解消の検討(2026-11-17。調査と検討。計算本体・データは変えていない)
- [§112](developer/112.md) 移流項の設計のやり直し(深くて遅い隣のセルの扱い。handoff 00y): 理想化した検定での再現と、規則の候補の試作(2026-11-18〜19。調査と試作の記録。採る形は §112.11、計算本体への実装は §113)
- [§113](developer/113.md) 深くて遅い隣のセルの扱い: `f_advection_donor = 4`・`f_advection_bend = 2`・`f_advection_lateral = 2`・`f_dry_head_cap = 4`(2026-11-19。選択式の値として実装。既定は変えていない)
- [§114](developer/114.md) 既定の切り替え: `f_advection_donor` 3 → 4・`f_advection_bend` 1 → 2・`f_advection_lateral` 1 → 2・`f_dry_head_cap` 3 → 4(2026-11-21。利用者の決定。挙動が変わる)
- [§115](developer/115.md) 教材 tutorials/chichibu の単純化と、例題 examples/chichibu_flood の新設(2026-11-21。利用者の指示。計算本体は変えていない)
- [§116](developer/116.md) developer.md の分割: 基本方針の独立(docs/policy.md)と節ごとのファイル化(2026-11-22。利用者の依頼と、推奨案での合意)
- [§117](developer/117.md) 例題 examples/source_area: 山地流域の流出寄与域の発達と縮小(2026-11-10〜16。作成と検討の経過。handoff 00q から移した)
- [§118](developer/118.md) 河道の向きが変わる場所の移流項(§110)の続き: 200 KB を超えた §110 に代わる追記先(2026-11-22 から)
- [§119](developer/119.md) 混合粒径の段 1(f_bedmix。掃流砂の粒径階 × 交換層 1 枚・下層 1 枚)の実装(2026-11-23。§84.19 の合意と docs/mixed_sediment_plan.md §10 の決めごとに沿う。無効時はビット一致)
- [§120](developer/120.md) 例題 examples/joganji_flume: 国総研の常願寺川 1/100 移動床模型のケース 2-1 を混合粒径で計算し、計測と比べる(2026-11-23。混合粒径の段 3 の例題の部分)
- [§121](developer/121.md) 芦田・道上の有効掃流力(式 (11))を f_taupart = 2 として実装する(2026-11-24。§19.8 の今後の課題。既存の手続きの写しで、無効時はビット一致)
- [§122](developer/122.md) 混合粒径の段 2a: 浮遊砂を粒径階 1 と結び、プローブに Dm の列を足し、抵抗分割の D84 を組成から求める(2026-11-24。docs/mixed_sediment_plan.md の段 2 の最初。既存の手続きの写しで、無効時はビット一致)
- [§123](developer/123.md) 混合粒径の段 2b: 崩落と崖錐・深さ依存クリープ・沿岸漂砂を粒径階の組成で運ぶ(2026-11-24。遡上帯は前提の f_wfsed がないので見送り。無効時はビット一致)
- [§124](developer/124.md) 例題 examples/tsunami_meander: 蛇行水路を進む段波の水理実験(小林ら 2019・2021)を静水圧・非静水圧で計算し、計測と比べる(2026-11-25。計算本体は変えていない)
- [§125](developer/125.md) 例題 examples/coastal_compound_flood: 堤防を越えない沿岸の町の複合浸水(2026-11-25。利用者の依頼。計算本体は変えていない)
- [§126](developer/126.md) 例題 examples/snow_avalanche: 沢を下る流れ型雪崩(走路の雪の連行と誘導堤)と、雪崩の設定の型の見直し(2026-11-25。利用者の依頼。計算本体は変えていない)
- [§127](developer/127.md) 田んぼダムの評価機能 m_paddy(fn_paddy): 落水口の装置則とサブグリッドの水田タンク・区画の解像(2026-11-24 設計合意・段 1 実装、2026-11-25 段 2 実装・段 3 例題・段 4 水質と土砂・集水面積率)
- [§128](developer/128.md) 実効平面積率 af のハロの行の更新漏れ: 堤防の越流の追い越し上限が帯の境で古い値を読む(MPI の実バグ。2026-11-24 発見・修正)
- [§129](developer/129.md) 連行則の改良: Hungr の則(f_dbed = 5)・連行する流動深の下限(db_hent)・取り込んだ質量の運動量(f_dbmom)(2026-11-25。利用者の決定。既定は変えず、無効時はビット一致)
- [§130](developer/130.md) 沢の向きへの依存の原因と修正: 塞がれた開口の動的振り替えの塞がり率を、土砂流動の計算では流動深で測る(横断方向の応力の試作、一様な V 字水路の厳密解との比較、検定 test/vchannel、例題 snow_avalanche の再計算、例題 debris_fan での振り替えの有無の比較、土砂流動を使う例題 5 つの回し直し(§130.12〜§130.16)。2026-11-25〜27)
- [§131](developer/131.md) 例題 examples/confluence_backwater: 合流点の背水による支川の氾濫と、粗い格子・合流の形の確かめ(2026-11-26。利用者の依頼。計算本体は変えていない)
- [§132](developer/132.md) ダムの運転則の拡張: 実績の再生(放流量・貯水位の時系列)と、履歴を持たない実務の操作規則(制限水位・洪水調節開始流量・放流量の上限)(2026-11-26 設計合意・実装。無効時はビット一致)
- [§133](developer/133.md) ダムの量の BMI 公開と外部運転(f_dam_mode = 6): ダムの点の格子と目標放流量の set(2026-11-26 設計合意・実装。無効時はビット一致)
- [§134](developer/134.md) 移流項の近傍の判定に河道の堤防の仮想壁面を見せる: 壁の向こうの湛水が河道を減速させない(handoff 00al。2026-11-26 設計合意・実装。仮想壁面を使わない計算と、壁の向こうが乾いている計算はビット一致)
- [§135](developer/135.md) 例題 examples/coarse_channel: 粗い格子で川を表す表し方(川幅・向き・屈曲・河道マスクの連結・河道の脇の水)と通水の精度の系統的な確かめ(2026-11-26。利用者の依頼。計算本体は §134.10 の修正だけ)
- [§136](developer/136.md) f_slide_noflow の既定を 1 にし、1 の判定をそれまでの 2 に置き換える(薄い膜は下の層の判定を止めない。2026-11-26。利用者の決定)
- [§137](developer/137.md) 幅の極端に狭いサブグリッド河道のセルを、開口の動的振り替えと通水率で計算の外と同じに数える(占有率の細片。2026-11-27。利用者の依頼。挙動の変更)
- [§138](developer/138.md) 河道のセルは堤内地を持たない: 利用者ガイドと例題の注記、河道にする占有率の下限と氾濫原の面積(例題 coarse_channel の系列 fmin。2026-11-27。利用者の依頼。計算本体は変えていない)
- [§139](developer/139.md) 混合粒径の段 2c-1: 土石流(f_debris)との併用。流れの土砂を粒径階ごとの柱で受動的に運ぶ(2026-11-27。利用者の依頼と決定。方針 6 の例外に追記。併用しなければビット一致)
- [§140](developer/140.md) 例題 examples/debris_fan_flume: 混合粒径の材料の土石流扇状地の形成と、清水による侵食(高橋・中川・山敷 1991 の水路実験。2026-11-27。利用者の決定。計算本体は変えていない)
- [§141](developer/141.md) 例題 debris_dam に粒度の幅を持つ堤体のケースを足す(混合粒径と土石流の併用。決壊の流量は変わらず、決壊のあとは最も粗い粒径階が動くかどうかで分かれる。2026-11-27。利用者の決定。計算本体は変えていない)
- [§142](developer/142.md) 高橋・中川則の堆積の式が、非正規化数の濃度でオーバーフローする不具合と修正(境界検査つきのビルドだけで起こる。release の結果はビット一致。2026-11-28)
- [§143](developer/143.md) 混合粒径の段 2c-4: 土石流の式の侵食を動ける粒径階に限る選択子 f_dbsel(流動深と、掃流の領域の限界掃流力による判定。2026-11-28。利用者の依頼と決定。方針 6 の例外に追記。既定は選ばず、無効時はビット一致)
- [§144](developer/144.md) 例題 debris_fan_flume・debris_dam に、土石流の式の侵食を動ける粒径階に限る選択子 f_dbsel のケースを足す(決壊のあとの決壊口の低下はほぼ止まり、巨礫を含む堤体の決壊は遅れて判定の形に敏感、水路実験の薄い流れでは侵食が弱すぎる。2026-11-28。利用者の決定。計算本体は §143)
- [§145](developer/145.md) 塩分を水質の物質として追う: 水平の混合・析出と溶解・海から入る水の濃度・蒸発散の時系列入力と、長期の計算の時間の圧縮(2026-11-28 設計合意・実装。無効時はビット一致)
- [§146](developer/146.md) 淡塩2層: 塩水の台帳 salt.csv・構造物による塩水層の転送 f_salt_struct・底層重力流の受け側の上限(2026-11-28。台帳と転送は無指定でビット一致、受け側の上限はバグ修正)
- [§147](developer/147.md) 例題 examples/toce_urban: Toce 川模型の市街地の洪水実験(Testa ら 2007)の 12 の実験と、格子の大きさ・向きへの依存、拡散項、建物を空隙率で表す粗い格子(公開の元のデータとの比較、流入部の表し方の試し。2026-11-28。利用者の依頼。計算本体は変えていない)
- [§148](developer/148.md) 家屋の空隙率の連続式の修正(辺の流量に辺の通過率 = 両側のセルの空隙率の調和平均を掛ける。2026-11-28 不具合修正。利用者の決定)
- [§149](developer/149.md) 淡水レンズの検定・例題と淡塩2層の修正 3 件(再開時の初期塩水の二重加算・海側境界の淡水の通水厚・湛水した海岸のセルの水頭。2026-11-30。利用者の依頼)
- [§150](developer/150.md) 例題 debris_dam のケースを組み直す(形成と決壊を、保存と再開で続けた前半と後半に分け、文書を 2 つにする。59 → 28 ケース。2026-11-30。利用者の依頼と決定。計算本体は変えていない)
- [§151](developer/151.md) 湛水の底の塩水層の重さを地下水の水頭に入れる(淡塩2層の土層の側方流・地下の塩水 zone・海側境界。2026-12-01。挙動の変更。利用者の指示と選択)
- [§152](developer/152.md) 掃流砂の 3 件: 安息角崩落の台帳を制限後の体積に・上り段差の掃流力を供給側で頭打ちに・辺の水の流量に沿って配る fluv_route(2026-12-01。例題 reservoir_sediment の試作で発見。利用者の決定)
- [§153](developer/153.md) 例題 reservoir_sediment(貯水池の堆砂と排砂。20 年の堆砂と、ゲートを開けた排砂・毎年の排砂。2026-12-01。利用者の依頼と決定)
- [§154](developer/154.md) 淡塩2層の地下の塩水 zone の、帯水層の底の段の敷居 f_salt_sill(2026-12-01。機能の追加。既定 0 でビット一致。利用者の依頼「沿岸帯水層の潮汐応答の例題を作りたい。地下ダムも絡めた例題が作れればなお良い」と選択「全て推奨で」)
- [§155](developer/155.md) 沿岸帯水層の潮汐応答の検定 test/gwtide と例題 tidal_aquifer(潮汐法と地下ダムの止水壁。2026-12-01。利用者の依頼「沿岸帯水層の潮汐応答の例題を作りたい。地下ダムも絡めた例題が作れればなお良い」と選択「全て推奨で」)
- [§156](developer/156.md) 地下空間の浸水: 階を並べた格子と階段の堰、構造物の流量の台帳、カルバートの堰の係数(2026-12-01。利用者の提案と選択)
- [§157](developer/157.md) 河床交換能の漏水係数形 f_gwbed = 2 と、洪水による河岸貯留の検定 test/gwbank(2026-12-02。機能の追加。f_gwbed = 0・1 はビット一致。利用者の相談「河岸貯留は世界的に重要なテーマか。例題化する価値はあるか」「k_bed の拡張は重たい？」と指示「推奨で進めてください」)
- [§158](developer/158.md) 例題 river_bank_storage: 洪水による河岸貯留の効く条件と効かない条件(2026-12-02。利用者の指示「例題に進めてください」。計算本体は変えていない)
- [§159](developer/159.md) 例題 snowmelt_frost: 融雪・凍土と春の出水(2026-12-02。利用者の依頼「同じ雪の量でも、地面の凍り方で出水はどう変わるか、に関する例題を作りたい」と選択「全て推奨で進めてください」。計算本体は変えていない)
- [§160](developer/160.md) Log.txt・画面・FILENUMBER.csv の時刻の欄を、1000 時間以上も幅 12 文字で書く(2026-12-02。利用者の提案「Log.txt の時刻の欄の幅を拡張するオプションを追加するのはどうか。既存の結果への影響は最小限で済まないか」と選択「B で進めてください」。挙動の変更。1000 時間未満の出力は変わらない)
- [§161](developer/161.md) 川の立体交差(底樋・水路橋)をカルバートの「ジャンプ」で表す(2026-12-02。利用者の質問と依頼。文書のみ)
- [§162](developer/162.md) 遊水地と雨水貯留浸透の例題 retention_basin・detention_infiltration、堤防の越流の係数 bank_cw、地下水の盛り上がりの検定 test/gwmound(2026-12-02。利用者の相談「用途集で、遊水池や、雨水浸透施設の効果に関する欄の実例が無い状態です。…どちらもそれだけでは面白味のない例題になってしまいそうで、躊躇してしまいます。興味深いシナリオや、実務で絶対に役立つパターンなどありますか」と指示「全て推奨で進めてください」。機能の追加。bank_cw を与えない計算はビット一致)
- [§163](developer/163.md) 計測のプローブ・測線の CSV の見出しの座標を、セル番号指定でも実座標にそろえる(2026-12-02。利用者の依頼「セル番号で指定したプローブの CSV の見出しの y が、北の縁から数えた値になっています(記録される値は正しい)、この内容を詳しく説明してください」と選択「推奨で」。挙動の変更。計算・記録の値・Log.txt は変わらない)
- [§164](developer/164.md) 非静水圧補正の補正段の並列ループの private 漏れ: 底面勾配項(f_nh_slope = 1)の複数スレッドの計算が実行ごとに変わっていた原因と、「ソルバの reduction の順序」としていた説明の訂正(2026-12-04。利用者の選択「全て推奨で進めてください」。バグ修正。1 スレッドの結果は変わらない)
- [§165](developer/165.md) 1 層非静水圧補正が省いている鉛直加速度の移流の分: 流れの上の波の分散関係・振幅の大きい波の速さ・波状段波の先頭の波への現れ方と、時間刻みに比例する振幅の変化、移流の分を入れるフラグ `f_nh_advection`(2026-12-04。利用者の質問「段波の問題と砕波スイッチの問題を解決できないか。1 層非静水圧補正では無理か」「位相が大きく遅れるのは何故でしょうね」と選択「全て推奨で進めてください」。§165.0〜165.6 は文書と検定の訂正で、計算は変わらない。§165.7〜165.9 は新しいフラグで、無効時はビット一致)
- [§166](developer/166.md) 時間中心のフラグ `f_time_center`: 移流項と連続式のエッジ水深を半ステップ先の値にして、時間刻みに比例する振幅の変化をなくす(2026-12-05。利用者の指示「時間 1 次精度を直す案を進めてください」「全て進めてください」。新しいフラグで、無効時はビット一致)
- [§167](developer/167.md) リファクタリングの進め方の調査と決定、段 0(検査の抜けの修理): Makefile の依存行とモジュール変数の台帳の検査を CI に入れ、浮遊砂の平衡濃度式の係数を t_boundary へ移す(2026-12-14。利用者の指示「推奨で進めてください」。単一格子の結果は変わらない)
- [§168](developer/168.md) リファクタリングの段 2: OpenMP の parallel 構文 297 か所に default(none) を書いて共有する変数を shared に明示し、検査 omp を CI に入れる(2026-12-14。利用者の指示「推奨で進めてください」。等価な変更で、計算結果は変わらない)
- [§169](developer/169.md) リファクタリングの段 1(案 A): 基準ビルドを厳密な浮動小数点のビルドへ移す。手順 (1) 最適化の切り替え OPT とスタンプ、手順 (2) reference の差の一覧、手順 (3) 既定の切り替え・reference の作り直し・照合の許容の削除、手順 (4) CI と規約の文書、手順 (5) チュートリアルの回し直し(例題は回し直していない)(2026-12-14。利用者の指示「段1を案Aで進めてください」「手順(3)に進めてください」。既定のビルドは strict、reference は strict の逐次の結果、照合は完全一致)
- [§170](developer/170.md) リファクタリングの段 3: 掃流砂の calc_fluvial の写し 6 本を分岐に戻し(等価変換 4 手)、波浪場の掃流砂と岩盤下刻の併用を初期化で止め、水田の区画と有効掃流力・混合粒径の掃流砂の併用の停止を外す(挙動変更 2 件)(2026-12-15。利用者の指示「段3を案Bで実装」)
- [§171](developer/171.md) リファクタリングの段 4: m_swflow_enc.f90 のスカラー輸送と保存・復元を submodule へ移し、m_ffactor の状態を型 t_ffactor にし(等価変換 2 手)、-Ofast を理由にした注 17 件の文を直す(2026-12-15。利用者の指示「段 4 を案 A で実装」)
- [§172](developer/172.md) リファクタリングの段 1〜4 の残りの判断と実施(2026-12-15。利用者の指示「その他は推奨を示して」「推奨で進めて」)
- [§173](developer/173.md) ENC 格子と時間積分の解説の点検とブラッシュアップ: コードとの食い違いの修正と、図・小見出し・重複の整理(2026-12-17。利用者の指示「docs/users_guide/encgrid.mdをブラッシュアップしたい」「推奨で進める」)
- [§174](developer/174.md) ユーザーガイド・docs 直下の文書・例題・検証ケース・チュートリアルの各ページの目次と、見出しへのリンクの検査(2026-12-17。利用者の指示「docs/users_guide/salt_models.mdの最初にある「目次」って、他のドキュメントには無いけれど、良くないですか？」「推奨で進める」)
- [§175](developer/175.md) 土砂輸送と斜面・長期地形過程の解説の点検とブラッシュアップ: コードとの食い違いと古い検証の数値の修正、図・小見出し・重複の整理(2026-12-17。利用者の指示「次にブラッシュアップするドキュメントを推奨して」「はい」「全て推奨で進めて」)
- [§176](developer/176.md) 混合体流動の解説の点検と、f_dbed = 1 の石礫型と未成熟の境を φ・s から決める修正(2026-12-17。利用者の指示「tower_karstの再計算とは無関係な、ドキュメントのブラッシュアップを同時並行で進めたい」「ドキュメントの修正だけですか？ドキュメント（出典）に合わせてコード側を修正した方が良いものはありませんか？」「推奨で進めて」「年報の規則に直す。Takahashiら2001との関係と年報側を選んでいる理由をドキュメントに書く」)
- [§177](developer/177.md) 土砂・地形変化の章の点検とブラッシュアップ: コードとの食い違いの修正と、構成・表の整理(2026-12-18。利用者の指示「次にブラッシュアップするドキュメントを推奨して」「推奨で進める」)
- [§178](developer/178.md) Markdown の表の行のセルの数を区切り行にそろえ、表の後に空行を置き、検査 tables を足す(2026-12-18。利用者の指示「直していないこと、を直してciに入れて」「空行の件も直してciに入れて、からマージ」)
- [§179](developer/179.md) 沿岸の波浪場の章と解説の点検とブラッシュアップ: コードとの食い違いの修正と、構成・図の整理(2026-12-18。利用者の指示「次にブラッシュアップするドキュメントを推奨して」「推奨で進める」)
- [§180](developer/180.md) 例題 examples/rip_current・examples/rip_current_lab: 沿岸砂州の溝と波状の汀線の湾入部の離岸流と、溝のある沿岸砂州の水槽実験(Haller ら 2002)との比較(2026-12-18。利用者の指示「リップカレント、離岸流の例題を作ることは可能？」「サンドバンクの間で発生するのパターンの他に、波状の海岸線の腹の部分で発生するパターンもシミュレーションできる？」「可能であればBで、無理ならAで」。計算本体は変えていない)
- [§181](developer/181.md) 例題 examples/tsunami_harbor: 港に入る津波の水理実験(藤井ら 2009)を計算し、港の水位・流速と防波堤のまわりの地形変化を計測と比べる(2026-12-18。利用者の依頼。計算本体は変えていない)
- [§182](developer/182.md) 浮遊砂の二次流の輸送 susp_secflow: 湾曲・渦の流れで浮遊砂を内側へ運ぶ平衡型の項と、検定 test/secsusp(2026-12-19。利用者の依頼「浮遊砂の項を入れたい」)
- [§183](developer/183.md) 急な湾曲での二次流の飽和 sec_sat と濃い浮遊砂の上限 susp_cmax(2026-12-19。利用者の依頼「濃い浮遊砂、浮遊砂の飽和の問題を改良したい」)
- [§184](developer/184.md) 河道の章と解説の点検とブラッシュアップ: コードとの食い違いの修正、破堤の斜めエッジの連動の既定、構成・図の整理(2026-12-19。利用者の指示「次の候補を提案して」「推奨で進める」「はい」「直していない別件を直したい」)
- [§185](developer/185.md) 例題 sediment_bypass(土砂バイパストンネルで貯水池の堆砂を減らす。2026-12-19。利用者の依頼。計算本体は変えていない)
- [§186](developer/186.md) 非静水圧補正の解説の点検とブラッシュアップ: コードとの食い違いの修正、海岸堤防の壁の辺の補正の不具合、入力の検査、構成・図の整理(2026-12-19。利用者の指示「次の候補を提案して」「推奨で進める」「推奨案で進める」)
- [§187](developer/187.md) 水質の章と解説の点検とブラッシュアップ: コードとの食い違いの修正、水平の混合が仮想壁面を越える不具合、海セルへの負荷、入力の検査、構成・図の整理(2026-12-20。利用者の指示「次の候補を提案して」「水質の章で進める」「推奨案で進める」)
- [§188](developer/188.md) 樹木・樹林の抵抗(植生の抗力)fn_vegdrag1〜3 と検定 test/vegdrag(2026-12-19。利用者の依頼「万力林の様な水害防備林、河道内樹林が流れに与える影響、海岸林による津波の減勢などの応用のために、樹木群による抵抗を評価したい」)
- [§189](developer/189.md) 例題 examples/tsunami_mangrove: マングローブの模型林が津波を弱める水理実験(Tomiczek ら 2020)を計算し、林の背後の水深と建物の力を計測と比べる(2026-12-19。§188 の利用者の依頼の「既存の実験や実測での検証の例題化」の 1 つ目。計算本体は変えていない)
- [§190](developer/190.md) 例題 examples/floodplain_forest: 野外規模の複断面水路の高水敷に円柱の樹林を置いた実験(Ji ら 2026)を計算し、水位と流速の横断分布を計測と比べる(2026-12-20。§188 の利用者の依頼の「既存の実験や実測での検証の例題化」の 2 つ目。計算本体は変えていない)
- [§191](developer/191.md) 例題 examples/breach_forest: 破堤の氾濫流を水害防備林で抑える水槽の実験(重枝ら 2002)を計算し、氾濫域の広がりと水深・流速を計測と比べる(2026-12-20。§188 の利用者の依頼の「既存の実験や実測での検証の例題化」の 3 つ目。計算本体は変えていない)
- [§192](developer/192.md) 地下水の章と解説の点検とブラッシュアップ: コードとの食い違いの修正、入力の検査、fn_gwflow を外した再開、ダムの地下水の補給と凍土の再開の不具合、側方流の勾配の安定条件、構成・図の整理(2026-12-20。利用者の指示「次の候補を提案して」「地下水の章で進める」「推奨案で進める」)
- [§193](developer/193.md) ユーザー向けドキュメントの構成方針(§35)の続き: 200 KB を超えた §35 に代わる追記先(2026-12-18 から)
- [§194](developer/194.md) 乾いた床へ進む前縁のエッジの流速 f_front_velocity と検定 test/dryfront(2026-12-20。handoff 00by。利用者の指示「前縁の遅れの設計の議論を始めてください」「推奨の案で進めてください」)
- [§195](developer/195.md) 文書群の 3 つの目的と、章と解説のページの型(方針 14)(2026-12-20。handoff 00cd。利用者の指示「このリポジトリ内のドキュメントは、ENCflowのユーザーだけでなく、他のモデルの利用者などにとっても有益な、一般的な数値解析の教科書としても成立する文書としたい」「全て推奨で」)
- [§196](developer/196.md) 淡塩2層の章と解説の点検とブラッシュアップ: コードとの食い違いの修正、STG と計算しない層の初期値の停止、構成・図の整理(2026-12-21。利用者の指示「次の候補を提案して」「淡塩2層で進める」「推奨案で進める」)
- [§197](developer/197.md) 崩落の自由面の高さを方向によらず測る rf_iso: 例題 tower_karst の 8 方位の偏りの原因(正方形の窓・隣接セルの段差)と、ほかの箇所の同じ型(2026-12-18。利用者の指示「tower_karstの結果を見ると、溶食量が8方位に偏りがあり綺麗な円錐になっていない原因を調べて、解決したい」、決定「既定を今すぐ等方に」「dd は変えない」)
- [§198](developer/198.md) 湛水の下の土層の振動: 側方流の全水頭に湛水を満ちたセルでだけ加えることによる、毎ステップの満ち欠けの入れ替わり(2026-12-20。handoff 00z の調査で見つけた。利用者の指示「次の handoff へ進む」。2026-12-21 に案 A'(満ちていたセルを同じステップで湛水から補う)と修正 X(浸透の残容量を地下の増分で比べる)を入れた。198.7)
- [§199](developer/199.md) 窪地充填の書き直し: 優先度付きの充填(Priority-Flood)と、格子の端・計算の外・海を排水口とする規則(2026-12-21。handoff 00ci。利用者の指示「承認します。全て推奨で進めて」)
- [§202](developer/202.md) 幅 1 セルの格子の側方 Neumann の辺(f_bc = 3)と掃流砂を開始時に止める。型 1・3 を幅の狭い格子で使うときの限界(2026-12-22。利用者の承認「推奨で進めて」)
- [§203](developer/203.md) 浮遊砂の沈降の係数を濃度の鉛直分布から求める f_suspbeta と、砂に働くせん断を砂粒の粗度で求める sed_rn(2026-12-22。利用者の承認「推奨で進めて」)
- [§204](developer/204.md) 例題 examples/tsunami_dune・examples/tsunami_deposit: 津波による海底の砂・泥の巻き上げと遡上域の堆積(2026-12-22。利用者の承認「推奨で進めて」)
