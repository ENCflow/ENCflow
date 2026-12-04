# test/nest_twin — 2 つのケースの交互実行が単独実行とバイト一致すること

[English](en/README.md)

1 つのプロセスに ENCflow の計算(インスタンス)を 2 つ載せ、1 ステップずつ交互に進めた結果が、製品の実行形式
`encflow` で 1 つずつ回した結果とバイト一致することを確かめる検定です。物理の解析解とは比べません。
[ネスティング](../../docs/users_guide/nest.md)と [BMI](../../bmi/README.md) の多格子は、1 つのプロセスの中で格子を
切り替えながら進めます。そのとき、ある格子の計算が別の格子の状態を読んだり書いたりしないことが前提で、この検定は
その前提を、ネストのない 2 つのケースで直接確かめます。

湿った水域の波(wave、8 s・160 ステップ)と、乾いた流域に雨が降る流出(chichibu 500 m、1 時間・288 ステップ)を
交互に進め、wave の 26 ファイル(40,331,791 バイト)と chichibu の 21 ファイル(907,549 バイト)が、Log.txt を含めて
全部バイト一致します。

## 構成

![配置図: 2 つのケースの領域と、回す順序と比べ方](figs/setup.png)

**図 1** 配置と比べ方。(a) wave: 100 m 四方の閉じた水槽(4 辺とも壁)の静水深 1 m の中央に、半径 15 m・高さ 1 m の
円形コサインの水の山を置きます。(b) chichibu: 秩父の流域の 500 m 格子で、流域マスクの内側の 2,870 セルだけを計算
します。初期は乾いた地表で、流域一様の雨を与えます。青は河道のセル(123 セル)、P はプローブ、F は流量の測線です。
(c) 回す順序。上の 2 本は `encflow` の単独実行で、下の 2 本は 1 つのプロセス(ドライバ `twin`)の中の 2 つの
インスタンスです。`twin` は 1 周で「インスタンス 1 を選ぶ → 1 ステップ → インスタンス 2 を選ぶ → 1 ステップ」と
進め、終わったインスタンス(wave は 160 周)を飛ばします。最後に、同じケースの結果ディレクトリどうしを比べます。

| 項目 | wave(`param_wave.txt`) | chichibu(`param_chichibu.txt`) |
|---|---|---|
| 元の設定 | test/wave の `param.txt` と同じ(出力先だけ違う) | test/chichibu の 500 m の設定を 1 時間にしたもの |
| 領域・格子 | 100 m × 100 m、385 × 385 セル(Δx = 0.260 m) | 112 × 60 セル(Δx = 500 m)。流域の 2,870 セル |
| 地形・粗度 | 平ら(z = 0)、n = 0 | 実地形(`../chichibu/data_chichibu_500m`)、n = 0.15、河道のセル n = 0.02 |
| 境界 | 4 辺とも壁 | 流域の外縁は壁 |
| 初期 | 静水深 1 m + 水の山(`f_user_routine = "wave_hump"`) | 乾いた地表(h = 0) |
| 外力 | なし | 流域一様の雨 0 → 200 → 0 mm/h(0・30・60 分の折れ線。総雨量 100 mm) |
| Δt・計算時間 | 0.05 s × 160 ステップ = 8 s | 12.5 s × 288 ステップ = 1 時間 |
| 出力 | H・E は 1 s ごと、Log.txt は 0.5 s ごと | H・Log.txt は 10 分ごと、プローブ 2 点・測線 4 本は 1 分ごと |

どちらも ENC 格子の動的波で、移流は既定の `f_advection_scheme = 3` です。スレッド数は既定で 1 です(Run.sh が
`OMP_NUM_THREADS=1` にする)。

## 理論

**比べるもの。** インスタンス k の状態を $`S_k`$、1 ステップの更新を $`\Phi_k`$ と書くと、単独実行も交互実行も
次の同じ列を計算します。

```math
S_k^{\,n+1} = \Phi_k\left(S_k^{\,n}\right), \qquad n = 0, 1, \dots, N_k - 1, \qquad N_1 = 160, \quad N_2 = 288
```

交互実行では $`\Phi_1`$ と $`\Phi_2`$ の呼び出しが入り混じるだけで、それぞれの列の演算は同じ順に同じ値で行われます。
したがって、次の 3 つが成り立てば、交互実行の $`S_k^{\,N_k}`$ と出力のすべてが単独実行とバイト一致します。

1. インスタンスを選ぶ操作(`m_main_select(k)`)は、インスタンス k の状態を値を変えずに戻す(代入と付け替えだけで、
   演算をしない)。
2. 1 ステップの計算 $`\Phi_k`$ は、インスタンス k の状態だけを読み書きする(ほかのインスタンスが残した値を読まない)。
3. 両方の実行が、同じ浮動小数点の環境で組まれた同じコード(`libencflow.a`)を使う。

**状態の持ち方。** ENCflow の 1 つのインスタンスの状態は、型の成分として持つもの(A 群。`t_encflow` とその成分の型)
と、モジュール変数のまま持つもの(B 群。m_swflow_enc とその submodule、m_ffactor、m_parallel の領域分割 `dcp`)に
分かれます。`m_main_select(k)` は、A 群ではポインタを k 番目の `t_encflow` に付け替え、B 群ではモジュール変数を
インスタンスごとの枠(ctx)へ退避し、k 番目の枠から戻します(developer.md §71)。B 群の変数を枠に入れ忘れると、
wave のステップが chichibu の値を読み、条件 2 が破れて結果が変わります。

**2 つのケースを選んだ理由。** wave は全域が湿った水域で、chichibu は乾いた地表が雨で濡れていく流域です。格子の
大きさ(385 × 385 と 112 × 60)、Δt(0.05 s と 12.5 s)、流域マスクと河道のセル、降雨・プローブ・測線の有無が
違うので、片方の値がもう片方に漏れれば、配列の大きさ・時刻・乾湿のどこかで結果が変わります。2 つのケースは
ステップ数も違い、wave が終わった後の 128 周は chichibu だけが進みます。

解析解とは比べません。基準は同じビルドの `encflow` の単独実行で、reference は持ちません。

## 判定

Run.sh(`Run_twin.sh serial`)が、次の 3 つをすべて満たすときに合格とします。

1. `encflow param_wave.txt`・`encflow param_chichibu.txt`・`twin param_wave.txt param_chichibu.txt` が、どれも
   終了コード 0 で終わる(0 でなければ `ERROR` を出して止まる)。
2. 各ケース c(wave と chichibu)で、`diff -rq single_c result_c` が何も報告しない。`diff -rq` はディレクトリを
   下までたどり、片方にしかないファイルと、内容が 1 バイトでも違うファイルを報告します。ファイル f のバイト列を
   $`B(f)`$ と書くと、判定は次のとおりです。

**一致の定義。** 単独実行の結果の集合を $`\mathcal{F}_c^{\mathrm{single}}`$、交互実行の結果の集合を
$`\mathcal{F}_c^{\mathrm{twin}}`$ として、

```math
\mathcal{F}_c^{\mathrm{single}} = \mathcal{F}_c^{\mathrm{twin}}, \qquad
B\left(\mathrm{single}_c / f\right) = B\left(\mathrm{result}_c / f\right) \quad \text{for every } f \in \mathcal{F}_c^{\mathrm{single}}
```

許容の幅はありません(ULP = 0)。比べるファイルは、Log.txt・H・E・X0000・Z0000・FILENUMBER.csv・写したパラメータ、
chichibu では summary.csv・`fluxes/`・`probes/` も含みます。合格すると `nest_twin (serial): verification PASS` を
出します。

## 結果

![結果: Log.txt の時系列の重ね合わせと、ファイルの組ごとのバイト比較](figs/result.png)

**図 2** 比べた量。(a) wave の最大水深 h_max(Log.txt の 0.5 s ごとの行)。線が単独実行、白抜きの丸が交互実行です。
(b) chichibu の領域平均の貯留高 S(10 分ごと)。(c) 結果ディレクトリのファイルを組(E と H は時刻の違う場の
まとまり)に分け、比べたバイト数を棒で、違ったバイト数を右の文字で示します。Log.txt の 8 列(progress・S・Runge・
ex_flux・Cn_max・h_max・V_max・Q_max)の差も、全部のファイルのバイトの差も 0 です。

| ケース | 比べたファイル | 比べたバイト数 | 違うバイト | Run.sh の出力 |
|---|---|---|---|---|
| wave | 26 | 40,331,791 | 0 | `nest_twin wave: IDENTICAL (26 files)` |
| chichibu | 21(直下 15 + `fluxes/` 4 + `probes/` 2) | 907,549 | 0 | `nest_twin chichibu: IDENTICAL (17 files)` |

- 判定はどちらのケースも合格で、`nest_twin (serial): verification PASS` です。
- Run.sh の出力の「17 files」は `ls result_chichibu | wc -l` で数えた直下の項目数で、`fluxes/` と `probes/` の
  ディレクトリを 1 つずつ数えます。`diff -rq` が比べるのは、その中の 6 ファイルを含む 21 ファイルです。
- wave の S は 1.02101897412350 m のまま変わりません(閉じた水槽。表示した全桁で体積が保たれます)。h_max は
  2.0000 m から 8 s で 1.2094 m に下がります。chichibu の S は 60 分で 0.09998070987654 m(雨の 100 mm のうち
  99.98 mm)です。
- 画面出力 `Screen_twin.log` には、wave の 0.5 s ごとの行と chichibu の 10 分ごとの行が交互に並び、8 s(160 周)で
  wave が終わった後は chichibu の 40・50・60 分の行だけが続きます。

## 限界

- 確かめるのは、同じビルドの 2 つの実行の仕方が同じ結果になることだけです。計算の精度(理論との一致)は確かめ
  ません(wave と chichibu の精度は [test/wave](../wave/README.md)・[test/chichibu](../chichibu/README.md) で見ます)。
- 2 つのケースが通るのは、地表流・降雨・記録の経路です。地下水・地形変化・非静水圧・構造物などのモジュールの
  状態が枠から漏れても、この検定では見つかりません。B 群の変数が枠の付け替えに入っているかは
  `test/Scripts/Check_modstate.py --check` が静的に調べます(developer.md §71。CI では回しません)。
- 複数インスタンスは ENC 格子だけです(STG では初期化で止まります)。インスタンスは 2 つで、OpenMP のスレッドは 1 です。
- `twin` は `libencflow.a` を test 側の Makefile で、`make.inc` の FFLAGS のままリンクします。src だけを別のフラグ
  (たとえば -O0)で組み直すと、`twin` と `encflow` の浮動小数点の環境(-ffast-math の FTZ/DAZ)が食い違い、
  ULP の差で不一致になります。そのときは `make.inc` の FFLAGS を変えて両方を組み直します(developer.md §72 の
  落とし穴)。
- ネストの親子の整合(帯・置換)は [test/nest_identity](../nest_identity/README.md)、BMI から複数の格子を扱う
  経路は [test/bmi_nest](../bmi_nest/README.md) で確かめます。

## 実行

```
make                # twin を作り、encflow へのリンクを張る(Run.sh も make を呼ぶ)
./Run.sh            # 逐次(単独 2 本と交互 1 本。約 2 分以下)
./Run_MPI.sh 2      # MPI(N ランク。既定 2)
python3 Fig.py      # 図 1・図 2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference とは比べません。基準は同じビルドの `encflow` の単独実行で、合否は Run.sh の `diff -rq` が判定します。
`./Run_MPI.sh N` は、単独 2 本と `twin` をどれも同じ N ランクで回し、同じ比較をします(逐次の結果とは比べません)。
毎 push の CI(ci.yml)と夜間の CI(nightly.yml)では回しません。

| ファイル | 内容 |
|---|---|
| `twin.f90` | 交互実行のドライバ。`m_main_instances_alloc`・`m_main_select`・`m_main_update` を呼ぶ |
| `Makefile` | `twin`(MPI では `twin_mpi`)を `libencflow.a` から作り、`../../bin/encflow` へのリンクを張る |
| `param_wave.txt`・`param_chichibu.txt` | 2 つのケースのパラメータ(chichibu は `../chichibu/data_chichibu_500m` を読む) |
| `Run.sh`・`Run_MPI.sh`・`Run_twin.sh` | 実行と比較(本体は `Run_twin.sh`) |
| `Fig.py` | 図 1・図 2 |
| `single_wave/`・`single_chichibu/` | `encflow` の単独実行の結果 |
| `result_wave/`・`result_chichibu/` | `twin` の交互実行の結果 |
| `Screen_single_*.log`・`Screen_twin.log` | 画面出力 |

## 関連文書

- [ネスティング](../../docs/users_guide/nest.md) — 1 つのプロセスに親子の格子を持つ仕組み
- [BMI](../../bmi/README.md) — 多格子の公開(ネスト系の変数と格子)
- developer.md §71(複数インスタンス化。A 群・B 群・枠の付け替えと、この受入試験)・§72(駆動プログラムと本体を
  同じフラグで組む落とし穴)
- [test/nest_identity](../nest_identity/README.md)・[test/bmi_nest](../bmi_nest/README.md)・[test/wave](../wave/README.md)・
  [test/chichibu](../chichibu/README.md)
