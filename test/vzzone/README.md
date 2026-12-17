# test/vzzone — VZ の区画・共有柱・出口・雨の扱い・再開・基底流

[English](en/README.md)

鉛直不飽和浸透(VZ)流出の区画(同じ柱を読むセルの集まり)・柱の共有・出口(受水セルへの配分と系外流出)を、
7 × 8 セルの小さな領域で確かめる検定です。受水セルの水深・地表水の総量・Log の S_total を、区画の移送量と雨から
組み立てた値に比べ、柱を共有した計算と複製した計算、雨の分布の面積平均、保存 → 再開、区画の基底流を、それぞれの
解析的な値や対照の計算に比べます。仕組みは[鉛直不飽和浸透(VZ)流出](../../docs/users_guide/vz.md)の章にあります。

受水セルの水深は、プローブの表示桁(1e-5 m)の丸めの内で配分どおりで、地表水の総量は相対 3.8e-14、S_total の台帳は
2.2e-11 m で合います。柱の共有と複製、保存 → 再開と連続計算は全桁で一致し、累積の基底流は区分線形の厳密な積分に
相対 2.0e-14 で合います。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 区画・受水セル・出口、2 本の柱の小杉式、降雨、雨の分布、基底流](figs/setup.webp)

**図 1** 配置。(a) 平面。列 1〜5 の VZ セルが 3 つの区画(色)に分かれ、列 7 の行 1・3・5 が受水セル O_a・O_b・O_c
です。受水セルは周りを領域外(灰色)に囲まれているので、地表水は動きません。矢印は区画の排水の行き先と配分率で、
区画 1 は O_a へ 0.6・O_b へ 0.4、区画 2 は O_a へ 1.0(区画 1 と同じ受水セル)、区画 3 は系外へ出します。O_c は雨だけを
受ける対照です。(b) 2 本の柱の小杉式の透水係数。点は初期条件の一様な $`\psi_0`$($`K(\psi_0) = q_0`$)です。
(c) 降雨。全セルに一様に与えます。(d) 構成 avg の雨の分布(`prmap.txt`。mm/day で、24 mm/day が時系列の倍率 1 に
あたる)。区画の中でも行ごとに違いますが、区画ごと・柱ごとの平均はどれも 24 mm/day です。(e) 構成 bflow の区画の
基底流。点は与えた時系列の点で、範囲の外は端の値を保持します。

| 項目 | 値 |
|---|---|
| 領域 | 70 m × 80 m(7 × 8 セル、Δx = Δy = 10 m)。領域内は 43 セル(VZ 40 + 受水 3)。地盤高 0、粗度 0.05 |
| 区画 | 列 1〜5 の行 1〜3 が区画 1、行 4〜5 が区画 2、行 6〜8 が区画 3(1500・1000・1500 m²) |
| 土層厚 | 区画 1 は 0.3〜2.0 m(平均 1.007 m)、区画 2 は 1.0 m、区画 3 は 0.4〜2.2 m(平均 1.300 m)(`data_vzzone/sd.txt`) |
| 柱 1 | 区画 1 と 3 が共有。$`K_s`$ = 100 mm/h、θs = 0.5、θr = 0.1、ψm = −0.5 m、σ = 1.5、$`q_0`$ = 1 mm/h($`\psi_0`$ = −0.324 m) |
| 柱 2 | 区画 2 が参照。$`K_s`$ = 50 mm/h、θs = 0.45、θr = 0.05、ψm = −0.3 m、σ = 1.0、$`q_0`$ = 0.5 mm/h($`\psi_0`$ = −0.352 m) |
| 柱の深さ | どちらも 3 m、層厚 2.5 cm(120 層)、下端は自由排水。小杉パラメータは検定用の例示値 |
| 出口 | 区画 1: O_a 0.6・O_b 0.4、区画 2: O_a 1.0(`vz_out_kind = 1`)。区画 3: 系外流出(`vz_out_kind = 2`) |
| 初期 | 地表水なし |
| 降雨 | test/vzcol と同じ。0〜60 分 1 mm/h、61〜180 分 50 mm/h、181 分以降 0 を全セル一様に。合計 101.0 mm |
| 時間 | dt = 5 s、柱の同期 dt_vz = 60 s、12 h |
| 出力 | 区画の CSV(`vz_zone.csv`)・柱の CSV(`vz_column.csv`。深さ 0.5・1.0 m)・受水セルのプローブを 10 分ごと、Log を 30 分ごと |

構成は 8 つです。基本のほかは、基本からの違いだけを書きます。

| 構成 | 基本からの違い | 判定の項目 |
|---|---|---|
| 基本(`param.txt`) | — | 1・2 |
| dup(`param_dup.txt`) | 区画 3 が柱 1 の複製(柱 3。値は柱 1 と同じ)を参照する | 3 |
| avg(`param_avg.txt`) | 雨を分布で与え(`prtype = 2`。`prmap.txt` × 時系列の倍率)、`f_vz_rain = 1`(柱を参照するセルの面積平均) | 4 |
| strictfail(`param_strictfail.txt`) | avg と同じ雨で `f_vz_rain = 0`(厳密モード) | 5(停止すること) |
| save・restart(`param_save.txt`・`param_restart.txt`) | 6 h(同期時刻)で状態を保存し、再開して 12 h まで | 6 |
| bflow(`param_bflow.txt`) | 区画 1 に namelist の基底流(30.5 分まで 0、90 分で 2 → 4 mm/h の段差、300.25 分に 1 mm/h、以後保持)、区画 3 に `data_vzzone/base3.txt` の基底流(10 分まで 0.5 mm/h、360 分に 1.5 mm/h、以後保持)。区画 2 はなし | 7・2 |
| bflow の保存・再開 | `Run.sh` が `param_bflow.txt` の tt・dir_result・f_state_save・f_state_restore を sed で書き換える | 6 |
| bflow の逆行 | 区画 1 の 4 点目の時刻を 20 分にする(時刻が減る系列) | 8(停止すること) |

## 理論

**受水セルへの移送。** 区画 z の排水 $`V_{D,z}`$ は、各セルの土層厚の深さで柱の累積流束を読み、セルの面積で重み付けて
足した量です(読み出しの式は [test/vzcol](../vzcol/README.md) の理論にあります)。区画の排水は同期区間(dt_vz)ごとに
出口へ渡ります。`vz_out_kind = 1` の区画は配分率 $`w_{z,c}`$(和は 1)で受水セル c の水深に加え、`vz_out_kind = 2` の
区画は系外へ出します。出口までの移動の遅れは解きません(瞬間的な直接排水)。この検定の受水セルは周りが領域外で
地表水が動かないので、水深は雨と移送の和そのものです。$`V_{\mathrm{sf},z}`$ は区画 z から地表セルへ渡した累積の量です。

```math
h_c(t) = R(t) + \frac{1}{A}\sum_{z} w_{z,c}\,V_{\mathrm{sf},z}(t)
\quad\Longrightarrow\quad
h_{O_a} = R + \frac{0.6\,V_{\mathrm{sf},1} + V_{\mathrm{sf},2}}{A}, \qquad h_{O_b} = R + \frac{0.4\,V_{\mathrm{sf},1}}{A}, \qquad h_{O_c} = R
```

**地表水の総量。** VZ セルに降った雨は、同じステップのうちに柱が回収するので、地表に残るのは受水セルの水だけです。
2 つの区画が同じ O_a へ渡しても、加算は一度だけです。Log の $`S_{\mathrm{surf}}`$ は領域内 N = 43 セルの平均水深なので、
次が成り立ちます。

```math
S_{\mathrm{surf}}\,N A = 3\,R A + V_{\mathrm{sf},1} + V_{\mathrm{sf},2}
```

**台帳。** Log の S_total は、地表水と VZ 貯留(区画の $`\sum_i A_i S_i`$ を全セル数で割った柱状換算)を含みます。雨は
全セルに入り、系外へ出るのは区画 3 の量だけです。基底流は外から与える量で、地表セルへ渡る区画の分
$`V_{b,\mathrm{in}}`$ は系への入力、系外流出の区画の分 $`V_{b,\mathrm{ext}}`$ は系外から系外へ出るので S_total に
現れません(基底流のない構成では 0)。

```math
S_{\mathrm{total}}(t) = S_{\mathrm{total}}(0) + R(t) + \frac{V_{b,\mathrm{in}}(t) - \left[V_{\mathrm{ext}}(t) - V_{b,\mathrm{ext}}(t)\right]}{N A}
```

**柱の共有。** 参照柱は「その区画を代表する単位面積当たりの解」で、土層厚の違いは、同じ解をどの深さで読むかで表します。
区画 1 と 3 の柱 1 は同じ雨で駆動されるので、柱 1 の複製(柱 3)を別に解いても同じ解になるはずです。共有は計算量を
減らすだけで、結果を変えません。

**雨の扱い。** 柱の上端流束は、柱を参照するセルの地上雨量です。厳密モード(`f_vz_rain = 0`。既定)は、それらのセルの
雨が一致することを毎回検査して使い、違えば停止します。面積平均モード(`f_vz_rain = 1`)は全セルの面積平均を使います。
雨の総量は柱全体で保存されますが、平均雨量に対する応答は各セルの応答の平均と一般に一致しない、という近似です。
avg の雨はセル i の倍率 $`m_i`$(`prmap.txt` の値 / 24)× 時系列で、時系列の積算を R とすると、区画の入力と台帳は
次のとおりです。$`\bar m_c`$ は柱 c を参照する $`n_c`$ セルの平均(柱 1 は区画 1 と 3 の 30 セル、柱 2 は区画 2 の
10 セル)で、受水セルの倍率は 1 です。

```math
V_{\mathrm{in},z} = A_z\,\bar m_{c(z)}\,R, \qquad \bar m_c = \frac{1}{n_c}\sum_{i \in c} m_i, \qquad
S_{\mathrm{total}}(t) = S_{\mathrm{total}}(0) + \frac{R}{N}\Bigl(\sum_{i \in \mathrm{VZ}} m_i + 3\Bigr) - \frac{V_{\mathrm{ext}}}{N A}
```

**保存 → 再開。** 同期時刻(6 h)に柱の状態・区画の累積量(基底流を含む)・地表水を保存し、再開した計算は連続計算と
同じ演算を同じ順に行うので、再開後の出力は連続計算と全桁で一致するはずです。

**基底流。** 区画 z の基底流 $`b_z(t)`$(区画面積あたりの mm/h)は、与えた点の区分線形で、範囲の外は端の値を保持し、
同じ時刻の 2 点は段差です。同期区間ごとに、区間の厳密な積分 × 区画面積を排水に加えて出口へ渡します。谷[^tani2023] が
観測から分離した基底流を計算の流出強度に加えて比べた扱いを、区画ごとの外部供給として入れたものです。柱と区画の
VZ の貯留・排水・収支残差は変わりません。

```math
V_{b,z}(t) = \frac{A_z}{3.6\times10^{6}}\int_0^{t} b_z(s)\,ds, \qquad
V_{\mathrm{sf},z} = V_{D,z} + V_{b,z}\ \ (z = 1, 2), \qquad V_{\mathrm{ext},3} = V_{D,3} + V_{b,3}
```

小杉式(図 1 (b))は Kosugi[^kosugi1996] の式で、柱の解き方とあわせて [test/vzcol](../vzcol/README.md) で確かめます。

| 記号 | 意味 | 単位 |
|---|---|---|
| R | 地上雨量の積算(雨の表を 60 s ごとに更新する規則で積算。12 h で 0.1010 m) | m |
| A, N | セルの面積(100)と領域内のセル数(43) | m², — |
| $`A_z`$ | 区画 z の面積 | m² |
| $`h_c`$ | 受水セル c の水深 | m |
| $`w_{z,c}`$ | 区画 z から受水セル c への配分率 | — |
| $`V_{D,z}`$, $`V_{\mathrm{in},z}`$ | 区画の累積の排水と上端入力(`vz_zone.csv` の vdrain・vin) | m³ |
| $`V_{\mathrm{sf},z}`$, $`V_{\mathrm{ext},z}`$ | 地表セルへの移送と系外流出の累積(vsurface・vexternal) | m³ |
| $`V_{b,z}`$ | 累積の基底流(vbase) | m³ |
| $`b_z`$ | 区画の基底流 | mm/h |
| $`S_{\mathrm{surf}}`$, $`S_{\mathrm{total}}`$ | Log の地表水と全貯留(全セルの平均水深) | m |
| $`m_i`$, $`\bar m_c`$ | avg のセルの雨の倍率と柱の平均 | — |
| $`r_{\mathrm{mb}}`$ | 非線形残差の予算 vz_mb_rate(1e-11) | m/s |

## 判定

`Run.sh` が次の 8 項目を順に行い、すべてを満たせば合格です。$`t_k`$ は CSV の記録の時刻(600 s ごと)、
$`t_{\mathrm{end}}`$ = 43200 s は最後の記録です。

**1. reference と一致する**(`../Scripts/Run_case.sh`・`Compare_ref.sh`)。`result/` の `Log.txt`・`vz_zone.csv`・
`vz_column.csv` の数値を `reference/` の同じファイルの同じ位置の数値と比べます(`Log.txt` の 6 列目の Runge と、`vz_zone.csv` の
収支の残差 residual を含む全列)。$`a`$ は計算、$`b`$ は reference の値、$`\delta`$ は
その数値の印字の最終桁で、`ULP=0`・`RTOL=0` なので、全数値が全桁で一致することを見ます。`param.txt` が
`reference/param.txt` と違うときは、比較できないとして止めます。

```math
\mathrm{round}\!\left(\frac{|a - b|}{\delta}\right) \le 0
```

`vz_zone.csv`・`vz_column.csv` の内容は、項目 2〜7 でも確かめます。

**2. 基本の解析的な性質**(`Check_vzzone.py base`。bflow の結果にも同じ判定を行う)。(a) 最後の記録で、区画 1・2 の
系外流出と区画 3 の地表への移送がちょうど 0、区画 3 の系外流出が正です。受水セルの水深(プローブ。5 桁の表示)は、
理論の式に最後の記録の $`V_{\mathrm{sf},z}`$ と $`R(t_{\mathrm{end}})`$ を入れた値 $`h_c^{\mathrm{exp}}`$ に合います。

```math
\left| h_c(t_{\mathrm{end}}) - h_c^{\mathrm{exp}} \right| < 1.5\times10^{-5}\ \mathrm{m} \qquad (c = O_a,\ O_b,\ O_c)
```

(b) 最後の記録の Log の地表水の総量が、受水セルへの雨と移送の和に合います。

```math
\frac{\left| S_{\mathrm{surf}}\,N A - \left(3 R A + V_{\mathrm{sf},1} + V_{\mathrm{sf},2}\right) \right|}{3 R A + V_{\mathrm{sf},1} + V_{\mathrm{sf},2}} < 10^{-12}
```

(c) Log の行(30 分ごと。t = 0 を除く)で、S_total が台帳の式の値 $`S_{\mathrm{total}}^{\mathrm{exp}}`$ に合います。

```math
\max_k \left| S_{\mathrm{total}}(t_k) - S_{\mathrm{total}}^{\mathrm{exp}}(t_k) \right| < 10^{-12} + r_{\mathrm{mb}} \times 43200\ \mathrm{s}
```

(d) 全記録・全区画で、収支残差(`vz_zone.csv` の residual)が予算に収まります。

```math
\max_{k,\,z} \frac{\left| \mathrm{res}_z(t_k) \right|}{r_{\mathrm{mb}}\,t_k\,A_z + 10^{-9}\,V_{\mathrm{in},z}(t_k)} \le 1
```

**3. 柱の共有と複製**(dup。`Check_vzzone.py dup`)。`vz_zone.csv` の行数が同じで、全記録の柱の番号(3 列目)を除く
全欄が文字列で一致し、`Log.txt` がバイト一致します。

**4. 面積平均モード**(avg。`Check_vzzone.py avg`)。最後の記録で、各区画の入力と S_total が理論の式に合います。

```math
\frac{\left| V_{\mathrm{in},z} - A_z\,\bar m_{c(z)}\,R \right|}{A_z\,\bar m_{c(z)}\,R} < 10^{-12}, \qquad
\left| S_{\mathrm{total}}(t_{\mathrm{end}}) - S_{\mathrm{total}}(0) - \frac{R}{N}\Bigl(\sum_{i \in \mathrm{VZ}} m_i + 3\Bigr) + \frac{V_{\mathrm{ext},3}}{N A} \right| < 10^{-12} + r_{\mathrm{mb}} \times 43200\ \mathrm{s}
```

**5. 厳密モードは止まる**(strictfail)。`encflow` が 0 でない終了コードで止まり、画面に `rainfall differs within column` が
出ます。

**6. 保存 → 再開**(`Check_vzzone.py restart`。基本と bflow)。再開した計算の `vz_zone.csv`・`vz_column.csv` の全行が、
連続計算の最後の同じ行数と文字列で一致し、`Log.txt` の再開時刻より後の行の S_surf・S_grnd・S_total が一致します。

**7. 基底流**(`Check_vzzone.py bflow`。基本の結果と比べる)。(e) vbase の列は bflow の `vz_zone.csv` にだけあり、最後の
列に加わります。全記録・全区画で、累積の基底流が、Python の分数で計算した区分線形の厳密な積分
$`V_{b,z}^{\mathrm{exact}}`$ に合います(期待値が 0 の行は、$`\lvert V_{b,z} \rvert`$ を同じしきい値と比べる)。

```math
\max_{k,\,z} \frac{\left| V_{b,z}(t_k) - V_{b,z}^{\mathrm{exact}}(t_k) \right|}{V_{b,z}^{\mathrm{exact}}(t_k)} < 10^{-12}
```

(f) `vz_zone.csv` の 9 列(time・zone・column・area・vin・vstore・vdrain・vcorr・residual)が基本と文字列で一致し、
`vz_column.csv` がバイト一致します。(g) 全記録・全区画で、出口の量 $`V_{\mathrm{out},z}`$(区画 1・2 は vsurface、
区画 3 は vexternal)が排水 + 基底流に合い、もう一方の列 $`V_{\mathrm{other},z}`$ が 0 です。

```math
\max_{k,\,z} \max\!\left( \frac{\left| V_{\mathrm{out},z} - \left(V_{D,z} + V_{b,z}\right) \right|}{V_{D,z} + V_{b,z}},\ \left| V_{\mathrm{other},z} \right| \right) < 10^{-13}
```

**8. 時刻が減る基底流は止まる**(bflow の逆行)。`encflow` が 0 でない終了コードで止まり、画面に
`baseflow times of zone 1 must not decrease` が出ます。

`Run_MPI.sh N` は、N ランク(既定 2。行が 8 なので N ≤ 4)の基本の計算の `Log.txt`・2 つの CSV を逐次の reference と
同じ条件(ULP = 0)で比べ、項目 2 を判定し、2 つの CSV を同じバイナリの 1 ランクの計算ともバイト比較し、
avg・strictfail(全ランクが同時に止まること)・保存 → 再開・bflow を MPI で回して項目 2・4〜8 を判定します(dup は MPI で
回しません)。

## 結果

![結果: 受水セルの水深、区画の排水、累積の基底流、受水セルの水深と期待値の差](figs/result.webp)

**図 2** (a) 受水セルの水深(基本)。白い点は、雨 + 配分どおりの移送量です(30 分ごと)。(b) 区画の排水の速さ
(累積排水の 10 分ごとの差分)。雨は 50 mm/h で軸の外にあります。(c) bflow の累積の基底流を区画の面積で割った値と、
厳密な積分。(d) 受水セルの水深 − 期待値(10 分ごとの全記録。基本と bflow)。灰色の帯は項目 2(a) の許容で、判定は
最後の記録だけを見ます。

![判定の値: 値を許容で割った比](figs/result_checks.webp)

**図 3** `Check_vzzone.py` が判定する値を許容で割った比(対数)。灰色の帯が合格の範囲です。予算比の項目(2(d))は値
そのものが比です。受水セルの水深の差(2(a))は、検定の画面が 5 桁の値だけを表示するので、同じ式で結果のファイルから
計算した値です。一致を見る項目(1・3・6・7(f))と停止を見る項目(5・8)は図にありません。

| 項目 | 判定の値 | 許容 |
|---|---|---|
| 1. reference(Log.txt・2 つの CSV) | 全数値が一致(identical) | ULP = 0 |
| 2(a) 受水セルの水深 O_a・O_b・O_c | 差 1.9e-6・3.2e-6・4.7e-6 m(0.88957・0.49113・0.10102 m) | 1.5e-5 m |
| 2(b) 地表水の総量 | 相対 3.8e-14(148.171 m³) | 1e-12 |
| 2(c) S_total の台帳 | 2.19e-11 m | 4.3e-7 m |
| 2(d) 区画の収支残差 | 予算比 3.12e-4 | 1 |
| 3. dup | 区画の応答と `Log.txt` が一致 | 一致 |
| 4. avg の入力(区画 1・2・3)・S_total | 相対 2.9e-14・2.7e-14・2.9e-14・1.24e-11 m | 1e-12・4.3e-7 m |
| 5. strictfail | 理由を示して停止 | 停止 |
| 6. 保存 → 再開(基本・bflow) | `vz_zone.csv` 108 行・`vz_column.csv` 72 行・`Log.txt` 12 行が一致 | 一致 |
| 7(e) 累積の基底流 | 相対 2.0e-14(216 行) | 1e-12 |
| 7(f) VZ 側の 9 列・`vz_column.csv` | 一致 | 一致 |
| 7(g) 出口 = 排水 + 基底流 | 相対 4.1e-15 | 1e-13 |
| 2(a)〜(d) bflow | 差 6.6e-7・4.3e-6・4.7e-6 m(1.04030・0.59161・0.10102 m)・相対 8.5e-14(173.293 m³)・2.19e-11 m・予算比 3.12e-4 | 2 と同じ |
| 8. 時刻が減る基底流 | 理由を示して停止 | 停止 |

- 12 h までの排水は、区画 1 が 65.0 mm、区画 3 が 49.2 mm です(雨は 101.0 mm)。同じ柱 1 を読むのに区画 3 が少ないのは、
  土層厚が深い(平均 1.30 m と 1.01 m)ためです。最大は、どちらも雨が止む直後の 3.0〜3.17 h の 10 分間で、13.8 mm/h と
  10.4 mm/h です(図 2 (b))。
- 柱 2 を読む区画 2(土層厚 1.0 m、$`K_s`$ = 50 mm/h)の排水は 7 h すぎから上がり、11.3 h ごろの 4.97 mm/h が最大で、
  12 h でも 4.91 mm/h です。12 h までの排水は 20.3 mm で、雨の多くはまだ柱に残っています。
- 受水セルの水深は、12 h に O_a 0.890 m、O_b 0.491 m、O_c 0.101 m(雨だけ)です。期待値との差は 10 分ごとの全 72 記録で
  最大 4.9e-6 m で、プローブの表示の丸め(5e-6 m)の内です(図 2 (d))。判定するのは最後の記録だけです。O_a と O_b の
  配分率(0.6 と 0.4)は、この 1e-5 m の分解能で確かめています(水深に対して相対 1e-5)。
- S_total の台帳のずれ 2.2e-11 m は、区画の収支残差の大きさです(12 h の残差の合計 −5.4e-8 m³ を全面積で割ると
  −1.2e-11 m)。
- bflow の累積の基底流は、12 h に区画 1 で 16.75 mm、区画 3 で 14.92 mm です(厳密な積分は 1004.875 と 895 mm/h·分)。
  区画 1 の基底流は O_a・O_b の水深を 0.151 m・0.100 m 押し上げ、区画 3 の分は系外流出だけを増やします(図 2 (c))。
- 項目 4 の雨の分布は、区画ごと・柱ごとの平均がどれも 24 mm/day(倍率 1)なので、区画の入力は一様な雨のときと同じ
  値になります。面積平均の代わりに区画ごとの平均や 1 セルの値を使っても、この判定では区別できません。厳密モードの停止
  (項目 5)が確かめるのは、柱の中で雨が違うことの検出だけです。

## 限界

- 柱の計算核(Richards 式・小杉式・定常解・時間収束)は [test/vzcol](../vzcol/README.md) で確かめます。ここでは区画・
  出口・台帳・構成の切り替えだけを見ます。
- 受水セルは周りが領域外なので、出口から先の地表流(河道への伝播)はこの検定に含まれません。区画から出口までの移動の
  遅れは、モデルが解きません(瞬間的な直接排水)。
- 受水セルの水深は、プローブの表示桁のため 1.5e-5 m の許容でしか比べません。地表水の総量(項目 2(b))は相対 1e-12 で
  比べますが、O_a と O_b の分け方は見ません。
- 面積平均モードの判定は、上の結果の最後の項目のとおり、柱の平均と区画の平均・一様な雨を区別しません。各セルの応答の
  平均と平均雨量に対する応答の違い(面積平均の近似の大きさ)も比べません。
- 保存 → 再開は、同期時刻(6 h)の 1 回だけです。
- 回帰は `Log.txt`・`vz_zone.csv`・`vz_column.csv` です。CSV の内容は解析的な判定(項目 2〜7)と、`Run_MPI.sh` の 1 ランクとの
  バイト比較でも確かめます。reference は glibc 2.39(Ubuntu 24.04)で動かした値です。柱の `erfc` の最終ビットが違う
  glibc 2.43(Ubuntu 26.04)では、`Log.txt` の 4 つの値が 1 量子(相対 3.6e-13 以下)、CSV の値が相対 7.5e-14 以下(0 に近い
  収支の残差 residual は絶対 2.1e-12 m³ 以下で、4 か所で符号が変わる)違い、`Run.sh` の照合は FAIL になります。
  `FILES=Log.txt ULP=1 ./Run.sh` で照合を `Log.txt` に絞って 1 量子を許すと、照合と判定はすべて合格します(CSV は許容を
  付けても合格しません。[test/vzcol](../vzcol/README.md) の限界)。
- 判定の許容は倍精度を前提にしています。単精度のビルドでは、入力値の丸めと Log の表示桁の差で判定に落ちます
  (モデルの不具合ではありません。developer.md §87.3)。

## 実行

```
make
./Run.sh            # 逐次(10 本の計算と判定で 10 秒以下)。Log.txt と 2 つの CSV を reference と比べ(ULP = 0)、項目 2〜8 を判定する
./Run_MPI.sh 2      # MPI(N ランク。行が 8 なので N ≤ 4)
python3 Fig.py      # 図 1〜3 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference は、人間が結果を確かめてから `./Run.sh -u` で作り直します(CLAUDE.md の絶対規律 1)。毎 push の CI(`ci.yml`)が
逐次と MPI 2 ランクで、夜間の CI(`nightly.yml`)が逐次・MPI 1・2・4 ランク・`-fcheck=all` のビルドで回します。

| ファイル | 内容 |
|---|---|
| `param.txt` | 基本のパラメータ(判定 1・2) |
| `param_dup.txt`・`param_avg.txt`・`param_strictfail.txt`・`param_save.txt`・`param_restart.txt`・`param_bflow.txt` | 構成ごとのパラメータ |
| `data_vzzone/` | 領域(`mask.txt`)・区画番号(`zone.txt`)・土層厚(`sd.txt`)・雨の分布(`prmap.txt`)・区画 3 の基底流(`base3.txt`) |
| `Run.sh`・`Run_MPI.sh` | 実行と、reference との比較(判定 1)・判定 2〜8 |
| `Check_vzzone.py` | 判定 2・3・4・6・7(標準ライブラリだけ) |
| `reference/` | 比べる相手の `Log.txt`・`vz_zone.csv`・`vz_column.csv`・`param.txt` と、ビルドの記録(`env/`) |
| `Fig.py` | 図 1〜3(図 3 は `Check_vzzone.py` の関数を回して値を集める) |
| `result/`・`result_<構成>/` | 計算結果(`Log.txt`、`vz_zone.csv`・`vz_column.csv`、受水セルのプローブ `probes/`) |
| `Screen_<構成>.log` | 構成ごとの画面出力(判定 5・8 が読む) |

## 関連文書

- [鉛直不飽和浸透(VZ)流出](../../docs/users_guide/vz.md) — 区画・出口・雨の扱い・基底流・台帳・出力
- developer.md §87.2(実装)・§87.3(検証)・§87.9(区画の基底流)・§172.8(reference の比較範囲)
- [test/vzcol](../vzcol/README.md) — 柱 1 本の重力排水・保存則・小杉式・定常解
- [examples/vz_tani2023](../../examples/vz_tani2023/README.md) — 谷(2023)の事例の再現(柱の共有・基底流を使う)

## 参考文献

[^tani2023]: 谷 誠 (2023): 鉛直不飽和浸透に基づく新しい洪水流出モデルの適用による山地小流域の流出機構の再検討. 水文・水資源学会誌, 36(1), 20–51. doi:10.3178/jjshwr.36.1741(VZ 流出モデル。観測から分離した基底流を計算の流出強度に加えて比べる)
[^kosugi1996]: Kosugi, K. (1996): Lognormal distribution model for unsaturated soil hydraulic properties. *Water Resources Research*, 32(9), 2697–2703. doi:10.1029/96WR01776(式 (7)・(14)・(20))
