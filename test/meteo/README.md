# test/meteo — 気温の入力と補正・可能蒸発散・雨と雪の分離・融雪

[English](en/README.md)

[気象強制場](../../docs/users_guide/forcing.md#気象強制場list_meteo)の気温(一様な時系列・気温の地図・標高補正・
オフセット)、[蒸発散](../../docs/users_guide/forcing.md#蒸発散list_evap)の可能蒸発散のモード 2〜4(月別・Hamon・
Thornthwaite)、[積雪・融雪](../../docs/users_guide/forcing.md#積雪融雪list_snow)の雨と雪の分離と度日法の融雪を、
ENCflow と同じ式と同じ手順を Python で解いた値と比べる検定です。式は
[降雨・気象のモデルの解説](../../docs/users_guide/forcing_models.md) §2〜§4 にあります。比べるのは式を正しく実装したか
で、式が観測にどれだけ合うかは確かめません。

5 構成とも合います。可能蒸発散の 1 年の積算は相対 4.6e−8(印字の 8 桁)まで、平均水深は 4.9e−15 m まで、積雪水量の
分布は 3.7e−6 mm(単精度の出力)まで一致し、MPI の 1・2・4 ランクの出力は逐次とバイト一致します。都合の悪い点として、
evap.csv の基準値 pet_ref はセルの値ではありません。気温を標高で補正すると基準標高の気温の値になり、この構成では
セルの実際の蒸発より 23.2 % 大きく出ます(セルは気温が 0 ℃ 未満の 35 日に蒸発しない)。気温の地図のときは地図の平均
気温の値で、0 ℃ 未満の帯を含むこの構成ではセルの値の平均より 22〜32 % 大きく出ます。式の境目(Hamon 式の 0 ℃、
Thornthwaite 式の 26.5 ℃)ちょうどの扱いと Thornthwaite 式の高温の式は [test/petmelt](../petmelt/README.md) が確かめます。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 構成 e3・e4 の気温と、構成 e2 の月別の可能蒸発散](figs/setup_pet.svg)

**図 1** 可能蒸発散の構成。(a) 構成 e3・e4 の気温。e3 の実線は基準標高 400 m の気温(時系列にオフセットを足した値)、
破線はセルの気温(標高 900 m で 3.0 ℃ 低い)です。e4 の点は与えた時系列の点、□は熱指数 $`I`$ に使う平年の月平均気温
(各月の 15 日に置く)です。(b) 構成 e2 の月別の値。暦の月ごとに一定で、暦日の先頭(12 時)で切り替わります。

![配置図: 構成 sm の気温の地図、構成 sl の断面と段ごとの気温](figs/setup_snow.svg)

**図 2** 積雪の構成。(a) 構成 sm のセルの気温。気温の地図(12 時間ごとに 4 枚。最後の地図を保つ)に、4 日で 1 ℃ 上がる
オフセットを足した値で、東西 2 列ずつの 3 つの帯が違う気温を持ちます。(b) 構成 sl の断面。標高 200・600・1000・1400 m の
4 段で、文字は段の気温の補正(減率 0.6 ℃/100 m、基準 600 m)と降水の倍率(100 m あたり 15 %、基準 200 m)です。
(c) 構成 sl の段ごとの気温(時系列 + オフセット − 減率 × 標高差)。黄色の範囲は雨、点線は雪と雨の境(0・2 ℃)です。

| 構成 | 入力 | 確かめるもの | 格子・地形 | 時間 |
|---|---|---|---|---|
| e2 | `param_e2.txt` | 月別の可能蒸発散(`f_evmodel = 2`)と暦。原点 2024-02-27 12:00 で、閏日と月の境を通る | 4 × 8 セル(Δx = 20 km)、平ら | 366 日、Δt = 1 時間 |
| e3 | `param_e3.txt` | Hamon(`f_evmodel = 3`、緯度 36°)、気温の時系列、標高補正(基準 400 m、セル 900 m)、オフセット(1 年で +1.5 ℃)、`evap_kc = 0.9`。原点 2024-01-01 06:00(閏年) | 同上(地盤高 900 m) | 366 日、Δt = 1 時間 |
| e4 | `param_e4.txt` | Thornthwaite(`f_evmodel = 4`、緯度 43°)、気温の時系列、平年の月平均。原点 2025-07-01 で、年の境と 0 ℃ 以下の冬を通る | 同上(地盤高 50 m) | 365 日、Δt = 1 時間 |
| sm | `param_sm.txt` | 気温の地図 4 枚(`fn_tempmap`、12 時間ごと)とオフセット、雨と雪の分離、融雪(`snow_ddf = 5`)、地図の平均気温による pet_ref(Hamon、緯度 43°) | 6 × 8 セル(Δx = 100 m)、平ら | 4 日、Δt = 60 s |
| sl | `param_sl.txt` | 気温の標高補正(4 段)とオフセット、降水の標高倍率(`f_prec_lapse`)、雨と雪の分離、融雪(`snow_ddf` の既定 4) | 8 × 8 セル(Δx = 100 m)、4 段 | 4 日、Δt = 60 s |

- 領域はどれも 4 辺が閉じた壁で、帯・段の中のセルは同じ状態になります(地表の流れは判定に関わらない)。
- e2・e3・e4 は深さ 2 m の水を張り、1 年の蒸発で水が尽きないようにします。開いた水面から可能蒸発散のとおりに蒸発します。
  セルを 20 km と大きくしたのは、1 時間の刻みでも水深 2 m の波のクーラン数を 1 未満にするためです。
- sm・sl は乾いた地面に初期の積雪(sm 10 mm、sl 30 mm)を置き、雨を 12 時間降らせます(sm 3 mm/h、sl 2 mm/h を基準標高で)。
  雨の強度は 1 分ごとに更新し、1 分の刻みのどのステップも、ステップの終わりの時刻の強度を使います。
- 雪と雨の境は既定(`snow_t_snow = 0`、`snow_t_rain = 2`)、融雪の閾値も既定(`snow_t_melt = 0`)です。
- 出力: Log.txt(`f_disp_debug = 1` で平均水深を全桁)、evap.csv(e2・e3・e4 は 12 時間ごと、sm は 6 時間ごと)、
  sm・sl の積雪水量の分布 Sw(6 時間ごと。bil)。

## 理論

**暦日と気温の評価時刻。** 暦の原点の時刻(0 時からの秒)を $`s_0`$ とすると、時刻 $`t`$ の暦日は
$`d = \lfloor (t + s_0)/86400 \rfloor`$ です。モード 2〜4 の可能蒸発散は暦日が替わったときに 1 回だけ、その暦日の先頭の
時刻 $`t_d = 86400\,d - s_0`$ の気温と、暦日の月・通日 $`J`$ で評価し、日の中は一定です。ステップの時刻はステップの
終わりで、終わりが 0 時ちょうどのステップは次の日の値を使います。

**気温。** 一様な時系列 $`T_{\mathrm{ser}}`$(線形補間・両端は端の値を保つ)にオフセット $`T_{\mathrm{ofs}}`$ を足したものが
基準標高 $`z_{\mathrm{ref}}`$ の気温 $`T_b`$ で、標高補正のセルの気温は減率 $`\gamma`$ で下げます。気温の地図は、
時刻 $`t`$ に $`n = \min(\lfloor t/\Delta t_{\mathrm{map}}\rfloor + 1,\ N_{\mathrm{map}})`$ 枚目を使います。

```math
T_b(t) = T_{\mathrm{ser}}(t) + T_{\mathrm{ofs}}(t),
\qquad
T(z, t) = T_b(t) - \gamma\,(z - z_{\mathrm{ref}}),
\qquad
T_{ij}(t) = T^{(n)}_{ij} + T_{\mathrm{ofs}}(t)
```

**可能蒸発散。** 可照時間 $`N`$ は Cooper の赤緯の近似から求め、Hamon(Lu ら[^lu05]の付録 A の形)と Thornthwaite[^thornthwaite48] の
式で日の値(mm/day)を出します。$`I`$・$`a`$ は平年の月平均気温(`temp_normal`)から作る熱指数とその指数です。

```math
N = \frac{24}{\pi}\arccos\bigl(-\tan\phi\,\tan\delta\bigr),
\qquad
\delta = 23.45^\circ\,\sin\!\left(\frac{2\pi\,(284 + J)}{365}\right)
```

```math
E_{\mathrm{H}} =
\begin{cases}
0 & (T < 0)\\
0.1651\,\dfrac{N}{12}\,\dfrac{216.7\,e_s}{T + 273.3} & (T \ge 0)
\end{cases},
\qquad
e_s = 6.108\exp\!\left(\frac{17.27\,T}{T + 237.3}\right)
```

```math
E_{\mathrm{T}} = \frac{E(T)}{30}\,\frac{N}{12},
\qquad
E(T) =
\begin{cases}
0 & (T \le 0)\\
16\left(\dfrac{10\,T}{I}\right)^{a} & (0 < T < 26.5)\\
\max\left(-415.85 + 32.24\,T - 0.43\,T^2,\ 0\right) & (T \ge 26.5)
\end{cases}
```

26.5 ℃ 以上の $`E`$ は Willmott ら[^willmott85]の高温の式です。この検定の気温は e4 で 21.9 ℃ までなので、高温の式は
通りません。

セルの可能蒸発散は $`k_c E(T_{ij})`$、月別のモードは $`k_c E_m`$ で、$`k_c`$ は `evap_kc` です。evap.csv の基準値は
$`P_{\mathrm{ref}} = k_c E(T_{\mathrm{ref}})`$ で、$`T_{\mathrm{ref}}`$ は一様な入力なら $`T_b`$(標高補正をしない)、気温の
地図なら領域のセル(海を含む)の地図の平均に $`T_{\mathrm{ofs}}`$ を足した値です。

**開いた水面からの蒸発。** e2・e3・e4 の水は尽きないので、どのセルもステップごとに $`k_c E\,\Delta t`$ だけ下がります。
平均水深 $`S`$ と蒸発の積算体積 $`V`$ は次のとおりです($`A`$ は領域の面積)。

```math
S(t_k) = h_0 - \sum_{j \le k} k_c E_j\,\Delta t,
\qquad
V(t_k) = A\,\bigl(h_0 - S(t_k)\bigr)
```

**雨と雪の分離・融雪。** 標高補正のある降水は $`f_z = \max\bigl(0,\ 1 + \beta(z - z_p)\bigr)`$ 倍になります($`\beta`$ は
`prec_lapse`/100/100、$`z_p`$ は `prec_zref`)。降水 $`P`$ のうち雪の割合 $`f_s`$ を積雪水量 $`s`$ に加え、その後で気温が
$`T_m`$ を超えると度日法[^hock03]で融かします。融けた水と雨の分は地表の水に入ります。

```math
f_s =
\begin{cases}
1 & (T \le T_s)\\
(T_r - T)/(T_r - T_s) & (T_s < T < T_r)\\
0 & (T \ge T_r)
\end{cases}
\qquad
s \leftarrow s + f_s P\,\Delta t,
\qquad
s \leftarrow s - \min\bigl(s,\ D\,(T - T_m)\,\Delta t\bigr)\ \ (T > T_m)
```

**水の総量。** 雪を使うときの Log.txt の S_total は、地表の水・地下の貯留・積雪水量の領域平均の和です。領域は閉じて
いるので、S_total は初期の積雪に降水の積算を足し、蒸発散の総量を引いた値になります。

```math
S_{\mathrm{total}}(t) = s_0 + \bar P(t) - \frac{V_{\mathrm{ev}}(t)}{A},
\qquad
\bar s(t) = S_{\mathrm{total}} - S_{\mathrm{surf}} - S_{\mathrm{grnd}}
```

| 記号 | 意味 | 単位 |
|---|---|---|
| $`s_0`$(時刻) | 暦の原点の、0 時からの時刻(e2 12 時、e3 6 時、e4・sm 0 時) | s |
| $`d`$, $`t_d`$, $`J`$ | 暦日の番号・暦日の先頭の時刻・通日(1〜366) | —, s, — |
| $`T_b`$, $`T_{\mathrm{ser}}`$, $`T_{\mathrm{ofs}}`$ | 基準標高の気温・与えた時系列・オフセット(`tempval`・`tempofs`) | ℃ |
| $`\gamma`$, $`z_{\mathrm{ref}}`$ | 気温の減率(`temp_lapse`/100)・基準標高(`temp_zref`) | ℃/m, m |
| $`T^{(n)}_{ij}`$, $`\Delta t_{\mathrm{map}}`$ | $`n`$ 枚目の気温の地図・地図の時間間隔(`dt_tempmap_c`) | ℃, s |
| $`\phi`$, $`\delta`$, $`N`$ | 緯度・太陽の赤緯・可照時間 | rad, rad, h |
| $`E_{\mathrm{H}}`$, $`E_{\mathrm{T}}`$, $`E_m`$ | Hamon・Thornthwaite・月別の可能蒸発散 | mm/day |
| $`k_c`$ | 換算係数(`evap_kc`) | — |
| $`P_{\mathrm{ref}}`$, $`T_{\mathrm{ref}}`$ | evap.csv の pet_ref・その気温 | mm/day, ℃ |
| $`h_0`$, $`S`$ | 初期水深・平均水深(Log.txt の S) | m |
| $`V`$, $`V_{\mathrm{ev}}`$ | 地表の水からの蒸発の積算(evap.csv の ev_surface_m3)・蒸発散の総量(ev_total_m3) | m³ |
| $`P`$, $`\bar P`$ | 降水の強度(標高の倍率を掛けた後)・降水の積算の領域平均 | m/s, m |
| $`f_z`$, $`\beta`$, $`z_p`$ | 降水の倍率・増率・基準標高 | —, 1/m, m |
| $`T_s`$, $`T_r`$, $`T_m`$ | 全て雪・全て雨・融雪の閾値(`snow_t_snow` 0・`snow_t_rain` 2・`snow_t_melt` 0) | ℃ |
| $`f_s`$ | 降水のうち雪の割合 | — |
| $`s`$, $`\bar s`$, $`s_0`$(積雪) | セルの積雪水量・その領域平均・初期の積雪水量(`snow_swe0`) | m |
| $`D`$ | 度日係数(`snow_ddf` mm/℃/day を m/s/℃ に) | m/(s·℃) |
| $`S_{\mathrm{total}}`$, $`S_{\mathrm{surf}}`$, $`S_{\mathrm{grnd}}`$ | Log.txt の水の総量・地表の水・地下の貯留(領域平均) | m |
| $`A`$ | 領域の面積 | m² |

## 判定

`Run.sh` は 5 構成を回して `Check_meteo.py` で判定し、どれかが外れると止まります(終了コード 1)。`Check_meteo.py` は
各構成の param と data_meteo/ を読み、[理論](#理論)の式を ENCflow と同じ順で毎ステップ解いて、期待値 $`\hat{\ }`$ を作ります。
$`k`$ は出力の行、$`t_k`$ はその時刻です。

**1. pet_ref が式の値に合う**(e2・e3・e4・sm。evap.csv の全行)。許容は印字(小数 4 桁)の最終桁の半分に、計算の丸め
1e−9 を足した幅です。$`t = 0`$ の行は評価の前で、期待値も 0 です。

```math
\max_k \bigl\lvert P_{\mathrm{ref},k} - \hat P_{\mathrm{ref},k}\bigr\rvert \le 5\times10^{-5} + 10^{-9}\ \ \mathrm{mm/day}
```

**2. 蒸発の積算が式の積算に合う**(e2・e3・e4。evap.csv の ev_surface_m3 の全行)。許容は印字(有効 8 桁)の精度です。
$`t = 0`$ の行は $`V = 0`$ を求めます。

```math
\max_k \frac{\bigl\lvert V_k - \hat V_k\bigr\rvert}{\hat V_k} \le 10^{-7}
```

**3. 平均水深が式の値に合う**(e2・e3・e4。Log.txt の S の全行)。

```math
\max_k \bigl\lvert S_k - \hat S_k\bigr\rvert \le 10^{-11}\ \ \mathrm{m}
```

**4. 積雪水量の分布が式の値に合う**(sm・sl。分布 Sw の全てのセルと全ての出力時刻)。Sw は単精度の mm です。

```math
\bigl\lvert \mathrm{Sw}_{ij,k} - 1000\,\hat s_{ij,k}\bigr\rvert \le 2\times10^{-7}\cdot 1000\,\hat s_{ij,k} + 10^{-6}\ \ \mathrm{mm}
```

**5. 平均の積雪水量が式の値に合う**(sm・sl。Log.txt の全行)。

```math
\max_k \bigl\lvert (S_{\mathrm{total}} - S_{\mathrm{surf}} - S_{\mathrm{grnd}})_k - \hat{\bar s}_k\bigr\rvert \le 10^{-12}\ \ \mathrm{m}
```

**6. 水の総量が収支に合う**(sm・sl。Log.txt の全行。$`V_{\mathrm{ev}}`$ は evap.csv の同じ時刻の値で、sl は蒸発散なしの 0)。

```math
\Bigl\lvert S_{\mathrm{total},k} - \Bigl(s_0 + \hat{\bar P}_k - \frac{V_{\mathrm{ev},k}}{A}\Bigr)\Bigr\rvert \le 10^{-12} + 10^{-7}\,\frac{V_{\mathrm{ev},k}}{A}\ \ \mathrm{m}
```

行の数(evap.csv・Log.txt・Sw の枚数)が出力の間隔から決まる数と違うときも止まります。`Run_MPI.sh N` は同じ判定に
加えて、全構成の出力のファイル(Log.txt・evap.csv・分布)が同じ実行ファイルの 1 ランクの計算とバイト一致し、逐次の結果
(`result_serial/`)があればそれともバイト一致することを求めます。

## 結果

![結果: 構成 e2・e3・e4 の pet_ref と蒸発の速さ、判定 1〜3 の量](figs/result_pet.svg)

**図 3** 可能蒸発散。(a) 構成 e2 の pet_ref(点。4 日ごとに表示)と月別の値(線)。(b) 構成 e3・e4 の pet_ref(点)と
式の値(黒い線)、e3 のセルから引いた蒸発の速さ(破線。ev_surface_m3 の 12 時間ごとの増分から)。e3 の pet_ref は基準標高
400 m の気温の値で、セルの速さより大きく出ます。セルの速さは、セルの気温が 0 ℃ 未満の 1 月 1 日〜2 月 4 日に 0 です。
(c) 判定 1〜3(と構成 sm の判定 1)の最大のずれを許容で割った値。
灰色の範囲(1 以下)が合格で、数字は最大のずれ(1 は mm/day、2 は相対、3 は m)です。

![結果: 構成 sm・sl の積雪水量の時間変化、判定 4〜6 の量](figs/result_snow.svg)

**図 4** 積雪水量。(a) 構成 sm の帯ごと、(b) 構成 sl の段ごとの積雪水量。点は ENCflow の分布 Sw(6 時間ごと)、線は
`Check_meteo.py` の計算(10 分ごと)、黄色の範囲は雨です。(c) 判定 4〜6 の最大のずれを許容で割った値。判定 4 の許容は
最大の積雪水量で計算した値、判定 6 の棒は行ごとの許容(蒸発散の総量とともに増える)に対する比の最大で、数字は最大の
ずれ(4 は mm、5・6 は m)です。

| 構成 | 判定 1 (mm/day) | 判定 2(相対) | 判定 3 (m) | 1 年の蒸発 (mm) | pet_ref の範囲 (mm/day) |
|---|---|---|---|---|---|
| e2 | 0 | 3.3e−8 | 4.9e−15 | 861.80 | 0.8〜4.2 |
| e3 | 5.0e−5 | 4.6e−8 | 4.9e−15 | 656.90 | 0.679〜4.402 |
| e4 | 5.0e−5 | 4.4e−8 | 4.9e−15 | 580.88 | 0〜4.318 |
| sm | 2.4e−5 | — | — | — | 0.639〜0.747 |

| 構成 | 判定 4 (mm) | 判定 5 (m) | 判定 6 (m) | 降水の積算 (mm) | 蒸発散 (mm) | 終わりの積雪水量 (mm) |
|---|---|---|---|---|---|---|
| sm | 9.3e−7 | 8.1e−15 | 1.0e−10(行ごとの許容に対する比は最大 0.46) | 36.0 | 2.241 | 西 46.0・中 0・東 0 |
| sl | 3.7e−6 | 4.5e−15 | 3.3e−16 | 45.6 | 0 | 200 m 0・600 m 0・1000 m 41.03・1400 m 97.06 |

`Run_MPI.sh` の 1・2・4 ランクは、全構成の全ての出力のファイルが逐次とバイト一致します。

- 判定 1 の e3・e4 の最大のずれは、印字の丸めの幅(5e−5)とほぼ同じです(e3 は 0.79684997 を 0.7968 と印字)。判定 1 の
  分解能は印字の桁で決まり、同じ値を判定 2・3 が 1 年の積算と平均水深で細かく見ます。
- e2 の pet_ref は月別の値そのもので、全ての行で印字が一致します(ずれ 0)。閏日の 2 月 29 日と、暦日の先頭が 12 時の
  月の境も含みます。
- e4 は、気温が 0 ℃ 以下の 111 日(730 行のうち 222 行)で pet_ref が 0 です。e3 のセル(標高 900 m)は、気温が 0 ℃ 未満の
  35 日(1 月 1 日〜2 月 4 日)で可能蒸発散が 0 になり、蒸発しません。e3 の基準標高の気温は 2.4 ℃ 以上なので、pet_ref は
  0 になりません。どちらも式の 0 ℃ 以下(Hamon は 0 ℃ 未満)の扱いです。
- sm の雨と雪: 西の帯は常に 0 ℃ 未満(−3.6〜−0.6 ℃)で全て雪になり、積雪は 10 + 36 = 46 mm から減りません。中の帯は 1 ℃ 前後で、
  雪の割合は 1 時間の時点で 0.495(気温 1.01 ℃)です。積雪は 12 時に 24.2 mm になり、54.9 時に融け切ります。
  東の帯は 4 ℃ 以上で全て雨になり、初期の 10 mm は 11.8 時に融け切ります。
- sl の雨と雪: 標高 1000 m の段は雨の間 0.10〜1.35 ℃ で雨と雪が混じり(雪の割合 0.949〜0.325)、1400 m の段は全て雪です。
  降水の倍率で 1400 m の段には基準の 2.8 倍の 67.2 mm が降り、積雪は 97.2 mm になります。200 m・600 m の段は全て雨で、
  初期の 30 mm は 28.5 時・48.0 時に融け切ります。
- 都合の悪い点 1: 気温を標高で補正すると、pet_ref は基準標高の気温の値で、セルの値ではありません。e3 では pet_ref の
  1 年の和が 809.23 mm で、セルが実際に蒸発させた 656.90 mm より 23.2 % 大きくなります(セルの気温が 3.0 ℃ 低いぶんと、
  セルが 0 ℃ 未満の日に蒸発しないぶん)。セルの可能蒸発散を見るときは evap.csv の体積の増分を使ってください。
- 都合の悪い点 2: 気温の地図のときの pet_ref は、地図の平均気温の値です。Hamon の式は 0 ℃ 未満で 0 になり、0 ℃ 以上では
  気温について下に凸なので、セルごとの値の平均とは 2 つの向きにずれます。sm では、常に 0 ℃ 未満の西の帯のセルの
  可能蒸発散が 0 になるぶんが勝ち、pet_ref はセルの値の平均より 22〜32 % 大きくなります(平均気温 0.7〜2.9 ℃、帯の
  気温の差 7〜11 ℃)。
- 都合の悪い点 3: 暦日をステップの終わりの時刻で決めるので、0 時に終わるステップは次の日の値で蒸発します。各ステップを
  中点の暦日の値にした場合と比べた 1 年の積算の差は、e3 で +3.9e−5、e4 で −3.4e−6(相対)です。0 時に終わるステップの
  差は暦日の境ごとに打ち消し合い、1 年では最後の境の次の暦日と最初の暦日の値の差だけが残ります(e3 は最初の暦日の
  セルが 0 ℃ 未満で 0 なので、最後の値がそのまま残る)。e2 は最初と最後が同じ月の値で、差は丸めの範囲です。
- 都合の悪い点 4: evap.csv の最初の行($`t = 0`$)の pet_ref は 0 で、初日の値ではありません。可能蒸発散は最初の
  ステップで評価されます。

## 限界

- 判定は ENCflow と同じ式を Python で解いた値との比較です。式の書き写しの誤り(係数・単位・暦・評価の時刻)は見つけますが、
  Hamon・Thornthwaite・度日法が実際の蒸発散や融雪にどれだけ合うかは確かめません(精度の目安は
  [降雨・気象のモデルの解説](../../docs/users_guide/forcing_models.md))。
- 水は尽きず(e2・e3・e4)、セルは帯・段の中で同じ状態です。蒸発散の引き方(樹冠 → 地表水 → 貯留 → 地下水)と
  `evap_hglim` は [test/evapdry](../evapdry/README.md)、一定の可能蒸発散(モード 1)は [test/icevap](../icevap/README.md)、
  時系列(モード 5)は [test/wqsalt](../wqsalt/README.md) が使います。
- 含まないもの: 降水の分布(`prtype = 2`。[test/prmap](../prmap/README.md))と降雨遮断、氷河の氷面の標高($`z + h_i`$)、
  凍土、海のセル、気温の地図の欠測の停止、保存からの再開、`snow_t_melt` を 0 以外にした融雪、`t_cycle` の折り返し、
  Thornthwaite 式の高温の式(26.5 ℃ 以上)と、式の境目ちょうどの気温の暦日(どちらも [test/petmelt](../petmelt/README.md))。
- 雨の強度は 1 分ごとに更新し、系列の最後の時刻を計算の終わりより後に置きます。更新の間隔を時間刻みより長くした
  場合の保ち方は [test/evapdry](../evapdry/README.md) の雨(developer.md §82.2)が見ます。
- 判定 1 は印字の 4 桁までしか見ません(上の結果を参照)。
- e2・e3・e4 は時間刻み 1 時間・セル 20 km の 1 通りだけで回しています。

## 実行

```
make
./Run.sh            # 逐次(5 構成。経過時間で数秒)
./Run_MPI.sh 2      # MPI(N ランク、既定 2。行は 8 なので N ≤ 4)
python3 Fig.py      # 図 1〜4 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference とは比べません(合否は `Check_meteo.py`)。`Run.sh` は各構成の結果を `result_serial/` に写し、`Run_MPI.sh` は
1 ランクの計算と、`result_serial/` があればそれとのバイト一致を確かめます。`Fig.py` は `Run.sh` の結果を読み、期待値は
`Check_meteo.py` の関数で計算します。

| ファイル | 内容 |
|---|---|
| `param_e2.txt`・`param_e3.txt`・`param_e4.txt` | 可能蒸発散の構成(月別・Hamon・Thornthwaite) |
| `param_sm.txt`・`param_sl.txt` | 積雪の構成(気温の地図・標高補正) |
| `data_meteo/tmap_1.txt`〜`tmap_4.txt`・`tmap_list.txt` | 構成 sm の気温の地図(6 × 8 のテキスト)とそのリスト |
| `data_meteo/z_sl.txt` | 構成 sl の地盤高(8 × 8) |
| `Run.sh`・`Run_MPI.sh` | 実行と判定 |
| `Check_meteo.py` | 判定 1〜6(期待値の計算を含む) |
| `Fig.py` | 図 1〜4 |
| `result_e2/` など・`result_serial/` | 結果(Log.txt・evap.csv・分布 Sw など)と、その逐次の写し |
| `Screen_e2.log` など | 画面の記録 |

## 関連文書

- [降雨・気象](../../docs/users_guide/forcing.md) — 気象強制場・蒸発散・積雪の設定
- [降雨・気象のモデルの解説](../../docs/users_guide/forcing_models.md) — 標高補正(§2)・可能蒸発散(§3)・度日法(§4)の式
- developer.md §29(気象強制場と暦)・§27(蒸発散)・§31(積雪・融雪)・§200(降雨・気象の章の点検と、この検定)
- 関連する検定: [test/petmelt](../petmelt/README.md)(可能蒸発散の式の境目と高温の式、暦日の替わりと連続の解)、
  [test/evapdry](../evapdry/README.md)(蒸発散の引き方と抑制)、[test/icevap](../icevap/README.md)(一定の可能蒸発散)、
  [test/glacier](../glacier/README.md)(氷河の上の積雪と融雪)

## 参考文献

[^lu05]: Lu, J., Sun, G., McNulty, S. G. and Amatya, D. M. (2005): A comparison of six potential evapotranspiration methods for regional use in the southeastern United States. *J. Am. Water Resour. Assoc.*, 41(3), 621–633.
[^thornthwaite48]: Thornthwaite, C. W. (1948): An approach toward a rational classification of climate. *Geogr. Rev.*, 38, 55–94.
[^willmott85]: Willmott, C. J., Rowe, C. M. and Mintz, Y. (1985): Climatology of the terrestrial seasonal water cycle. *J. Climatol.*, 5, 589–606.(NASA の報告書 N84-17729 に収められた原稿で、高温の式と 26.5 ℃・0 ℃ の境目を確認。刊行版は未照合)
[^hock03]: Hock, R. (2003): Temperature index melt modelling in mountain areas. *J. Hydrol.*, 282, 104–115.
