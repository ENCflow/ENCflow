# test/chichibu — 実地形の流域の洪水(秩父、100 m 格子)の回帰と、派生実験の設定

[English](en/README.md)

荒川上流の秩父流域(714.9 km²。100 m 格子 560 × 300)に総雨量 100 mm の一様な雨を降らせて 6 時間の洪水を計算し、
`Log.txt` を reference と比べる回帰の検定です。実地形の洪水には比べる解析解がないので、確かめるのは、結果が reference
から変わらないこと(印字の全桁)と、出口を閉じた流域の水収支です。斜面から河道への集水、河道の洪水波、
閉じた出口にできる池まで、ENC 格子の実地形での挙動をまとめて固定します。入力の作り方は[地理情報](../../docs/users_guide/geoinfo.md)、
計算の設定は[浅水流計算](../../docs/users_guide/swflow.md)にあります。

逐次の計算は、reference と 37 行・全列が全桁で一致します。測線 4(本流に沿って出口の上流 10.8 km)の流量のピークは
5,826 m³/s(183 分)です。ほかの `param_*.txt`(44 個)は developer.md §68 の派生実験の設定で、reference を持たず、判定しません。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 流域の平面・本流の縦断・縦断の拡大・降雨](figs/setup.webp)

**図 1** 配置。(a) 窪地処理済みの標高(陰影)、河道のセル(`fn_rw`)、本流(落水線)、測線 1〜4(色の線)とプローブ
P1・P2(点)。流域の外は壁で、出口の河道セルも閉じています。(b) 本流の縦断。測線 1 の河道のセルから出口まで、
窪地処理済みの標高の落水線(8 近傍の最急勾配。平坦な所は Priority-Flood)をたどった 57.2 km です。点線は
[test/chichibu_cond](../chichibu_cond/README.md) の河床を整えた標高です。(c) 縦断の拡大。窪地処理は谷底の窪みを
平らに埋めるので、河道に平坦な区間と段差ができます(本流の 480 本のつながりのうち 304 本が平坦)。(d) 降雨。
三角形の強度を、計算は 1 分ごとに保ちます。

| 項目 | 値 |
|---|---|
| 地形 | 秩父流域、100 m 格子 560 × 300(56 km × 30 km)、流域 71,486 セル。標高 `Chichibu_100m_filled2.txt`(窪地処理済み)、流域マスク `Chichibu_100m_basin.txt`、河道マスク `Chichibu_100m_river_flowline.txt`(標高の落水線に載せ直したもの。6,515 セル)。由来は [data_chichibu の README](data_chichibu/README.md) |
| 粗度 | 斜面 n = 0.15(`rn0`)、河道のセル n = 0.02(`rn0_rw`) |
| 境界 | 流域の外は壁(流域マスク)。出口も閉じていて、水は流域から出ない |
| 初期 | 水なし |
| 降雨 | 流域一様。0 分に 0、30 分に 200 mm/h、60 分に 0 の三角形(総雨量 100 mm)。強度は 1 分ごとに更新(`dt_prupdate` の既定)。浸透・遮断・蒸発なし |
| 計算 | 力学波(`f_govequation = 0`)、Δt = 2.5 s、6 時間。ENC の設定は既定(`f_advection_scheme = 3`・`f_opening_dynamic = 3`・`f_advection_donor = 4`・`f_dry_head_cap = 4`・`f_advection_bend = 2`・`f_advection_lateral = 2` など)で、`p_adv_upwind_index = 0.1`(既定 0.5)と、移動限界水深・仮想水深 `dd = dv = 0.1 mm`(既定 1 mm)だけを変える |
| 出力 | `Log.txt` を 10 分ごと(S は全有効桁、最大単位幅流量 Q_max の列も)。測線 1〜4 の流量とプローブ 2 点の水深を 1 分ごと、水深の分布を 10 分ごと(どれも判定には使わない) |

**派生実験の設定。** `param_*.txt` は、developer.md §68 などの実験の設定です。どれも reference を持たず、
`./encflow param_xxx.txt` で回すと `result_xxx/` に出力します(`dir_result` が書いてある)。`param.txt` との違いは表の
とおりで、どれも元の河道マスク(100 m は `Chichibu_100m_river.txt` の 9,582 セル、ほかの格子は各格子の
`*_river.txt`、`param500r_*` だけは `Chichibu_500m_river_from100m.txt`)と `f_gravity_correction = 1` を使います。
書いていない設定には今の既定値が入るので、名前に `base` を含むファイルも、100・200・500 m では塞がれた開口の
動的振り替えの既定(`f_opening_dynamic = 3`。developer.md §68.41)で回ります(開口補正なしは 50 m の
`param50_base_*` だけ)。名前の `_s1`・`_s3` は `f_advection_scheme` の 1・3、`_noadv` は移流項なし
(`f_govequation = 1`)です。

| 群 | ファイル | `param.txt` との違い | 記録 |
|---|---|---|---|
| 移流項(100 m) | `param_base_{noadv,s1,s3}.txt` | 移流項なし・スキーム 1・3 | §68.12・§68.13 |
| 開口の振り替えの範囲 | `param_dyn_{noadv,s1,s3}.txt`・`param_dyn2_{s1,s3}.txt` | `f_opening_dynamic` = 1(河道のセルどうしのエッジ)・2(全エッジ) | §68.14・§68.38 |
| 移流項の供給元 | `param_dyn_s3_donor3.txt` | `f_opening_dynamic = 1`・`f_advection_donor = 3`(既定 4 の前の供給元の規則) | §102 |
| エッジ水深の頭打ち | `param_cap.txt` | `f_dry_head_cap = 1` | §68.16・§108 |
| 50 m 格子 | `param50_{base,dyn}_{s1,s3}.txt`・`param50_dyn_noadv.txt` | `data_chichibu_50m`(1120 × 600)、Δt = 1.25 s。base は `f_opening_dynamic = 0`、dyn は 1 | §68.18 |
| 200 m 格子 | `param200_{base,dyn}_{s1,s3}.txt`・`param200_dyn_noadv.txt` | tutorials/chichibu のデータ(280 × 150)、Δt = 5 s。dyn は `f_opening_dynamic = 1` | §68.18 |
| 500 m 格子 | `param500_{base,dyn}_{s1,s3}.txt`・`param500r_{base,dyn}_{s1,s3}.txt` | `data_chichibu_500m`(112 × 60)、Δt = 12.5 s。dyn は `f_opening_dynamic = 1`。r は 100 m の河道網から集めた河道マスク | §68.18 |
| 河道幅(壁なし) | `param_w{50,100}_{s1,s3}.txt`・`param200_w{50,100}_s3.txt` | `&list_channel` の `fn_width`(一様 50・100 m)。200 m は `data_chichibu_200m` と `f_opening_dynamic = 1` | §68.12・§68.24・§68.38 |
| 高さ 0 の堤防 | `param_lev0_{s1,s3}.txt`・`param_lev0{a0,a2,d0}_s1.txt`・`param_lev1_{s1,s3}.txt`・`param_lev5_s3.txt` | `bank0 = 0`(lev5 は 5 m)、`f_bank_datum = 1`(d0 は 0)、`f_bank_aggr = 1`(a0 は 0、a2 は 2)、`f_bank_opening = 0`(lev1・lev5 は 1)。lev5 は出口の近くの 2 セル (479, 36)・(480, 36) にもプローブを置き、2.5 s ごとに記録 | §68.12・§68.25・§68.29 |
| 本流に沿う測線 | `param_reach_{s1,s3}.txt`(`record_reach.txt`・`path_mainstem.csv`) | 本流に沿う 11 本の測線と、測線 4 と同じ位置の 1 本(計 12 本。プローブなし)、`f_opening_dynamic = 1` | §68.17 |

## 理論

**比べる相手。** 主な相手は reference の `Log.txt` です(人間が結果を確かめてから作ったもの)。実地形の洪水には
解析解がありません。それとは別に、領域平均の貯留高 S は、次の水収支で確かめられます。

**水収支。** 流域の外は壁で、出口も閉じていて、浸透も蒸発もないので、流域に降った雨は全部が流域に貯まります。

```math
S(t) = \frac{1}{N}\sum_{c=1}^{N} h_c(t) = P(t) = \int_0^t I(t')\,dt',
\qquad
P(T) = \frac{1}{2} I_{max} T = 100\ \mathrm{mm}
```

**1 分ごとに保つ強度。** 計算は、降雨強度 $`I(t)`$ を 1 分($`\Delta t_p`$)ごとに、更新するステップの終わりの時刻
$`t_n + \Delta t`$ で評価して、次の更新まで一定に保ちます。三角形の降雨の上がる側では、この値が区間の平均より小さいので、
累積雨量が折れ線の積分より少し遅れます。下がる側では逆に少し進み、1 時間でちょうど打ち消します。分の区切りの時刻
$`t_k`$ での差は次のとおりです([test/chichibu_icmap](../chichibu_icmap/README.md) と同じ式)。

```math
S(t_k) - P(t_k) = -\left(\frac{\Delta t_p}{2} - \Delta t\right)\left|\frac{dI}{dt}\right|\min(t_k,\ T - t_k)
```

30 分で −1.53 mm、10 分と 50 分で −0.51 mm、1 時間から後は 0 です。

**洪水の伝わり(比べる解はない)。** 斜面に降った雨は、斜面の流れで河道へ集まり、河道を洪水波として下ります。
測線の流量の形は、斜面と河道の粗度、河道の縦断(段差と平坦な区間)、河道の表し方(1 セル幅のラスタ)で決まり、
解析解も観測もこのケースにはありません。出口を閉じているので、出口に着いた水は池になって貯まり、池の水位が
本流を遡ります。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`S`$ | 領域平均の貯留高(有効セルの水深の平均。`Log.txt` の S) | m |
| $`N`$, $`h_c`$ | 有効セルの数(71,486)と、セル $`c`$ の水深 | —, m |
| $`P`$, $`I`$ | 累積雨量と降雨強度($`I_{max}`$ = 200 mm/h) | mm, mm/h |
| $`\Delta t_p`$, $`\Delta t`$ | 降雨の更新間隔(60 s)と時間刻み(2.5 s) | s |
| $`T`$ | 降雨の継続時間(60 分) | s |

## 判定

`Run.sh` が、`result/Log.txt` の数値を `reference/Log.txt` の同じ位置の数値と比べます。$`a`$ は計算、$`b`$ は reference の
値、$`q`$ はその数値の印字の最終桁(S は $`10^{-14}`$ m、h_max は $`10^{-4}`$ m、Runge は 0.1 % など)です。すべての数値が
次を満たし(ULP = 0・RTOL = 0。印字のすべての桁が一致する)、時刻などの数値でない項目と行・列の数が一致すれば合格です。

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

`param.txt` が `reference/param.txt` と違うときは、比較できないとして止めます。`Run_MPI.sh N` は、N ランク(既定 2)の
計算を、同じ逐次の reference と同じ条件で比べます。水収支(理論の節)と、測線・プローブの記録は、`Run.sh` の判定には
含みません。派生実験の設定は判定しません。

## 結果

![結果: 判定する Log.txt の値と reference、水収支の残り、reference との差](figs/result_log.webp)

**図 2** 判定する `Log.txt` の値。白抜きは reference、点と線は計算です。(a) 領域平均の貯留高 S と降った雨 P。
(b) S と P の差。線は、1 分ごとに保つ強度からの予測です。(c)〜(g) 各行の直前の 10 分の中の最大(水深・流速・
単位幅流量・クーラン数と、適応的ルンゲクッタで再計算したエッジの割合)。(h) 列ごとの、reference との差の最大(印字の最終桁の数)。
灰色の帯が許容(差 0 だけ)です。

![結果: 6 時間の最大水深の分布、測線の流量、プローブの水深、本流の水面の縦断](figs/chichibu.webp)

**図 3** 洪水の広がりと流量(判定には使わない記録)。(a) 6 時間の最大水深(H9999)。(b) 測線 1〜4 の流量。
(c) プローブの水深。(d) 本流の下流 30 km から出口までの水面。点線は最大の水位、色の線は 2・4・6 時間の水位です。

**判定。** `Run.sh` は `PASS: result/Log.txt (identical)` を出して合格です。37 行の 7 列(S・Runge・ex_flux・Cn_max・
h_max・V_max・Q_max)の数値が、reference と全桁で一致します(図 2 (h)。差は 0 桁)。

| 項目 | 値 |
|---|---|
| reference との差 | 37 行・7 列のすべてで 0 桁(許容は 0 桁) |
| S(1 時間から後) | 0.10000000000000 m(100 mm)で一定 |
| S − P と、1 分ごとに保つ強度からの予測の差 | 最大 4.8 × 10⁻¹² mm(S の印字の最終桁は 10⁻¹¹ mm) |
| Cn_max の最大 | 0.764(1 時間 40 分) |
| V_max・Q_max の最大 | 25.4 m/s・68.9 m²/s(どちらも 1 時間 40 分) |
| Runge | 10 分に 98.6 %、20 分に 2.0 %、1 時間から後は 0.1 % 以下、2 時間 10 分から後は 0.0 % |
| ex_flux | すべての行で 0 |

**水収支。** S と降った雨 P の差は、1 時間までは 1 分ごとに保つ強度の分(30 分で −1.53 mm)だけで、その後 S は 100 mm で
一定です(図 2 (a)・(b))。閉じた流域から水が出入りせず、雨の与え方の差まで説明がつきます。Runge は最初の 10 分に
98.6 % になりますが、20 分には 2.0 %、1 時間から後は 0.1 % 以下で、高い値に張り付きません(時間刻みの目安は
[浅水流計算](../../docs/users_guide/swflow.md)の「読み方と検算のコツ」)。

**洪水の伝わり。** 流量のピークは、上流から下流へ大きく、遅くなります(図 3 (b))。プローブの水深の最大は、P1 が 1.05 m
(50 分)、P2 が 1.78 m(57 分)で、降雨のピーク(30 分)から 20〜27 分遅れます。

| 測線 | 本流の位置 s | ピーク流量 | ピークの時刻 |
|---|---|---|---|
| 1 | 0.00 km | 1,182 m³/s | 50 分 |
| 2 | 6.07 km | 2,962 m³/s | 57 分 |
| 3 | 17.44 km | 4,827 m³/s | 92 分 |
| 4 | 46.46 km(出口の上流 10.8 km) | 5,826 m³/s | 183 分 |

**閉じた出口の池。** 出口の河道のセル (479, 35)〜(479, 37)(同じ高さ 107.40 m の 3 セル)に池ができ、水深は 6 時間まで
上がり続けて 34.18 m(水位 141.58 m)になります。3 時間から後の h_max は、この池の水深です。池の水位は 2・4・6 時間に
119.3・138.0・141.6 m で、本流を s = 52.0・44.3・44.1 km まで遡ります(図 3 (d))。池の水位が測線 4 の河床(136.71 m)を
超えるのは 230 分で、測線 4 のピーク(183 分)より後です。測線 4 の逓減の後半は、池の背水の中の流量です。

**窪地処理の平坦な区間。** h_max は 1 時間半に 15.7 m の山を持ちます。測線 3 の上流の、窪地処理で平らになった区間
(s = 14.3〜16.9 km、標高 394.64 m の 22 セル)に洪水が溜まった水深です。窪地処理済みの標高の平坦な区間は、洪水波を
せき止めて深い水を溜めます。河床を整えた標高([test/chichibu_cond](../chichibu_cond/README.md))では、この区間は下流へ
下がる河床です。

## 限界

- 洪水の流量・水深は、観測と照合していません。reference との比較は、結果が変わったことを見つける判定で、結果の
  正しさの根拠ではありません。
- 判定するのは `Log.txt` の 10 分ごとの行(領域の平均と最大)だけです。測線とプローブの記録、水深の分布は比べないので、
  最大値に表れない局所の変化は見逃します。
- 出口を閉じているので、池の背水が測線 4 を含む下流の区間の流れを変えます(結果の節)。実務の計算では、出口に
  自由流出か水位規定の境界を置きます([境界条件](../../docs/users_guide/boundary.md))。
- 窪地処理済みの標高は、河道に平坦な区間と段差を残します。この河床は流れが急に変わる所が多く、計算の退行を見つける
  力は強い一方、洪水波を遅らせ、下流のピークを格子に強く依存させます。例題
  [examples/chichibu_flood](../../examples/chichibu_flood/README.md) の条件では、測線 4 のピークの 200 m 格子と 100 m 格子の
  差が、窪地処理済みの標高で約 3 割、河床を整えた標高で約 1 割です(「河床を整えた効果」)。河床を整えた標高の回帰は
  [test/chichibu_cond](../chichibu_cond/README.md) です。
- 派生実験の設定は判定しません。developer.md の記録の値は、その時点のコードと既定値で回したもので、今のコードで
  回すと同じ値にはなりません(書いていない設定には今の既定値が入る)。記録の結論(スキーム 1 は 50 m で流速が
  発散し、スキーム 3 は 100 → 50 m で収束する、§68.18。壁付きの自然河岸は荒れるので、自然河岸には壁なしの幅を使う、
  §68.24・§68.29)は、記録の時点の計算によるものです。

## 実行

```
make
./Run.sh                      # 逐次(1 スレッドで CPU 約 25 分)。Log.txt を reference と比べる(ULP = 0)
./Run_MPI.sh 2                # MPI(2 ランク。4 ランクは ./Run_MPI.sh 4)
python3 Fig.py                # 図 1〜3 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
./encflow param_dyn_s3.txt    # 派生実験の例(result_dyn_s3/ に書く。判定なし)
```

reference は、人間が結果を確かめてから `./Run.sh -u` で作り直します(CLAUDE.md の絶対規律 1)。毎 push の CI では
実行時間のため回さず、夜間の CI が逐次・MPI(np = 1・2・4)・`-fcheck=all` のビルドで回します。

| ファイル | 内容 |
|---|---|
| `param.txt` | 回帰のケースのパラメータ |
| `param_*.txt`・`param50_*.txt`・`param200_*.txt`・`param500*.txt` | 派生実験の設定(44 個。構成の節の表) |
| `Run.sh`・`Run_MPI.sh` | 実行と、reference との比較 |
| `reference/` | 比べる相手の `Log.txt`・`param.txt` と、ビルドの記録(`env/`) |
| `Fig.py` | 図 1〜3(配置図は入力から、結果図は `result/` と `reference/Log.txt` から描く) |
| `data_chichibu/`・`data_chichibu_50m/`・`data_chichibu_200m/`・`data_chichibu_500m/` | 100・50・200・500 m 格子の標高・流域マスク・河道マスク・河道幅 |
| `record_reach.txt`・`path_mainstem.csv` | 本流に沿う 11 本の測線の `&list_record`(`param_reach_*` の測線 1〜11 と同じ)と、元の河道マスクの本流のセルの列(364 セル、42.5 km) |
| `Plot_chichibu_flux.plt`・`Plot_chichibu_map.plt`・`Plot_flux.plt` | gnuplot で結果を見る(測線の流量、水深・流速の分布) |
| `result/` | 計算結果(`Log.txt`、10 分ごとの水深、`probes/`・`fluxes/`) |

## 関連文書

- [地理情報](../../docs/users_guide/geoinfo.md) — 標高・流域マスク・河道マスクの入力
- [河道](../../docs/users_guide/channel.md) — 河道マスクと河道の粗度、サブグリッド河道幅と堤防(派生実験)
- [浅水流計算](../../docs/users_guide/swflow.md) — `Log.txt` の列(S の定義)と、ENC の設定
- [移流項のスキーム](../../docs/users_guide/advection.md)・[通過幅の調整](../../docs/users_guide/passage_width.md)・[高い地盤へ登るエッジ水深の頭打ち](../../docs/users_guide/dry_head_cap.md) — 既定の ENC の設定
- [tutorials/chichibu](../../tutorials/chichibu/README.md) — 同じ流域の 200 m 格子の教材
- [examples/chichibu_flood](../../examples/chichibu_flood/README.md) — 同じ流域で、地形の与え方・格子・移流項の扱いを変えて比べる例題
- [test/chichibu_cond](../chichibu_cond/README.md)(河床を整えた標高と河道の粗度 0.04 の回帰)・[test/chichibu_icmap](../chichibu_icmap/README.md)(同じ流域で遮断率の分布の配布を確かめる回帰)
- developer.md §68(ラスタ河道の移流と開口補正の記録: §68.12〜§68.18・§68.24・§68.25・§68.29)、§109(河道マスクを落水線に載せ直した記録)、§111(河床を整えた標高)
