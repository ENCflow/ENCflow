# test/petmelt — 可能蒸発散の気温の式・月別の値と度日法の融雪

[English](en/README.md)

[蒸発散](../../docs/users_guide/forcing.md#蒸発散list_evap)の可能蒸発散(PET)を気温から求める Hamon 式(`f_evmodel = 3`)・
Thornthwaite 式(`f_evmodel = 4`)と月別の値(`f_evmodel = 2`)、[積雪・融雪](../../docs/users_guide/forcing.md#積雪融雪list_snow)の
度日法を、式と比べる検定です。平らな閉領域の水を蒸発させる 3 構成と、積雪に雨を降らせてとかす 1 構成で、Log.txt の水深・
積雪水量と evap.csv の PET を、同じ規則で Python が積算した値と、PET が暦日の替わりちょうどで替わり、気温が時間とともに連続に変わるとした解
(連続の解)と比べます。式は[降雨・気象のモデルの解説](../../docs/users_guide/forcing_models.md) §3・§4 にあります。

4 構成とも、規則どおりの積算とは Log の印字の最終桁(最大 1.0e−14 m)で一致し、evap.csv の PET は式の値と表示の桁
(5e−5 mm/day)の内で一致します。連続の解とのずれは、暦日の替わりと気温をステップの終わりの時刻で評価するぶんで、
蒸発散では上限 $`\Delta t\sum k_c\lvert\Delta PET\rvert`$ にちょうど等しく(最大 2.2 µm)、融雪では上限 0.035 mm の半分
(0.017 mm)です。都合の悪い点として、Hamon 式は気温が 0 ℃ 未満でも正の PET を返し(この検定では総量の 10 %)、
Lu ら[^lu05]の形(0 ℃ 未満で 0)と違います。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 平面・hamon と thorn の気温と暦日・monthly の暦・melt の気温と閾値](figs/setup.svg)

**図 1** 配置。(a) 平面。4 構成で共通の平らな閉領域で、全セルが同じ状態のまま流れは起きません(Log.txt の領域平均は
各セルの値そのもの)。(b) hamon・thorn の気温と暦日。実線が与える気温の系列、破線がその暦日の PET に使う気温(暦日の
先頭の時刻の値)、縦線が暦日の境目(12 時)です。(c) monthly の暦日と、$`k_c`$ を掛けた月の値。2 月 29 日をはさみ、3 月 1 日の
0 時(t = 42 時間)から 3 月の値になります。(d) melt の気温と閾値。黄色と白の帯は、降水の分け方と融雪の有無で分けた区間です。

| 項目 | 値 |
|---|---|
| 領域 | 1200 m × 1200 m(12 × 12 セル、Δx = Δy = 100 m) |
| 地形 | 平ら(地盤高 0 m)。4 辺とも閉じた壁。粗度 n = 0.03 |
| 気温 | 一様な時系列(`&list_meteo` の `tempval`。経過日と ℃ の組を線形補間し、範囲の外は端の値) |
| 時間刻み | Δt = 60 s |
| 出力 | Log.txt(1 時間ごと。`f_disp_debug = 1` で水深の列を 14 桁)、evap.csv(1 時間ごと) |

| 構成 | 入力 | 与えるもの | 暦の原点 `date0_c` | 計算時間 | 気温 | 判定の項目 |
|---|---|---|---|---|---|---|
| hamon | `param_hamon.txt` | 水深 0.1 m。Hamon 式、北緯 35°、`evap_kc` = 1.2 | 2026-03-18 12:00 | 6 日 | −6 ℃ から 6 日で 24 ℃ へ一定の速さで上がる | 蒸発散 1〜4 |
| thorn | `param_thorn.txt` | 水深 0.1 m。Thornthwaite 式、北緯 35°、`evap_kc` = 1、平年の月平均気温 `temp_normal` 12 個 | 2026-03-18 12:00 | 6 日 | hamon と同じ | 蒸発散 1〜5 |
| monthly | `param_monthly.txt` | 水深 0.1 m。月別の値 `evap_monthly`(2 月 0.9・3 月 1.5 mm/day)、`evap_kc` = 0.8 | 2028-02-28 06:00(閏年) | 4 日 | なし | 蒸発散 1〜5 |
| melt | `param_melt.txt` | 水深 0、積雪水量 20 mm、一様な雨 1 mm/h。度日係数 4 mm/℃/day、閾値 `snow_t_snow` = −1 ℃・`snow_t_rain` = 3 ℃・`snow_t_melt` = 0.5 ℃ | なし | 3 日 | −3 ℃ から 2 日で 7 ℃ へ上がり、その後 7 ℃ | 融雪 1〜4 |

## 理論

**暦日と評価の時刻。** t = 0 を含む暦日を 0 として、時刻 $`t`$ の暦日を次の $`d(t)`$ とします($`s_0`$ は `date0_c` の時刻の
0 時からの秒で、hamon・thorn は 43 200 s、monthly は 21 600 s)。

```math
d(t) = \left\lfloor\frac{t + s_0}{86400}\right\rfloor
```

ENCflow は、ステップの終わりの時刻 $`t_k = k\Delta t`$ の暦日が替わったときに、その暦日の PET を求め直し、次に替わるまで
使います(developer.md §27)。気温の式では、暦日の先頭の時刻 $`d\cdot 86400 - s_0`$ の気温 $`T_d`$ と通日 $`J`$ を使い、月別の
値ではその暦日の月の値を使います。ステップ $`k`$ で水面から引く水深は $`k_c\,PET_{d(t_k)}\,\Delta t`$ で、ある水深を上限に
引くので、水深は次のように減ります。

```math
h(t_k) = h(t_{k-1}) - \min\left(h(t_{k-1}),\ k_c\,PET_{d(t_k)}\,\Delta t\right),
\qquad
h(0) = h_0
```

`Check_petmelt.py` は暦(日付・通日・月)を Python の datetime で求め、ENCflow の暦の計算(ユリウス通日)とは別に、
同じ順でこの積算をします。

**式。** PET は mm/day、$`T`$ は ℃、可照時間 $`N`$ は時間です。$`T_m`$ は平年の月平均気温、$`\varphi`$ は緯度です。

```math
PET_{\text{Hamon}} = 0.1651\,\frac{N}{12}\,\frac{216.7\,e_s}{T + 273.3},
\qquad
e_s = 6.108\,\exp\left(\frac{17.27\,T}{T + 237.3}\right)
```

```math
PET_{\text{Thornthwaite}} = \frac{16}{30}\left(\frac{10\,\max(T, 0)}{I}\right)^{a}\frac{N}{12},
\qquad
I = \sum_{m=1}^{12}\left(\frac{\max(T_m, 0)}{5}\right)^{1.514},
\qquad
a = 6.75\times10^{-7}I^3 - 7.71\times10^{-5}I^2 + 1.792\times10^{-2}I + 0.49239
```

```math
N = \frac{24}{\pi}\arccos\left(-\tan\varphi\,\tan\delta\right),
\qquad
\delta = 23.45^{\circ}\,\sin\left(\frac{2\pi\,(284 + J)}{365}\right)
```

Hamon 式の形と係数 0.1651 は Lu ら[^lu05]の付録 A の Hamon 式(彼らが Hamon[^hamon63] の方法として挙げる形)で、
$`216.7\,e_s/(T + 273.3)`$ は飽和水蒸気密度(g/m³)です。Lu らは係数 KPEC = 1.2 を掛けるので、hamon の構成は
`evap_kc` = 1.2 で同じ値にします。Thornthwaite 式[^thornthwaite48]は月の値を 30 で割った日割りで、thorn の構成の平年値では
$`I`$ = 74.63、$`a`$ = 1.681 です。可照時間の赤緯は Cooper の近似[^cooper69]で、$`\arccos`$ の引数は ±1 に収めます。

**この構成の値。** 気温は 1 日に 5 ℃ ずつ上がり、暦日の先頭の気温は、3 月 18 日から順に −6.0(t = 0 より前に始まる
3 月 18 日は系列の最初の値)・−3.5・1.5・6.5・11.5・16.5・21.5 ℃ です。3 月 22 日(通日 81)は赤緯が 0 で、$`N`$ = 12 時間に
なります。Thornthwaite 式は 0 ℃ 以下で 0 なので、thorn の構成は 3 月 18・19 日に蒸発しません。

**連続の解。** 暦日 $`d`$ の間ずっと $`k_c\,PET_d`$ で減るとした水深を、連続の解 $`S_c`$ とします。

```math
S_c(t) = h_0 - \int_0^t k_c\,PET_{d(\tau)}\,d\tau
```

暦日の替わりはステップの終わりの時刻で判定するので、替わり目 $`b`$ の直前のステップ $`(b - \Delta t,\ b]`$ はもう新しい
暦日の値で引きます。替わり目ごとに $`k_c\,(PET_{d+1} - PET_d)\,\Delta t`$ だけ連続の解からずれるので、ずれは次の上限を
超えません。PET が暦日ごとに増えるこの検定では、最後の替わり目の後は上限にちょうど等しくなります。

```math
\left\lvert h(t) - S_c(t)\right\rvert \le \Delta t\sum_d k_c\left\lvert PET_{d+1} - PET_d\right\rvert
```

**度日法の融雪。** 降水のうち雪の割合 $`f_s`$ は気温で決めます。

```math
f_s(T) =
\begin{cases}
1 & (T \le T_{\mathrm{snow}})\\
\dfrac{T_{\mathrm{rain}} - T}{T_{\mathrm{rain}} - T_{\mathrm{snow}}} & (T_{\mathrm{snow}} < T < T_{\mathrm{rain}})\\
0 & (T \ge T_{\mathrm{rain}})
\end{cases}
```

ENCflow はステップ $`k`$ で、終わりの時刻の気温 $`T_k = T(t_k)`$ を使い、雪 $`P f_s(T_k)\,\Delta t`$ を積雪水量 $`W`$ に加え、
積雪があって $`T_k > T_{\mathrm{melt}}`$ なら融雪 $`M_k`$ を積雪から地表の水 $`h`$ へ移し(そうでなければ $`M_k = 0`$)、
雨 $`P\,(1 - f_s(T_k))\,\Delta t`$ を地表の水に加えます(developer.md §31)。

```math
W_k = W_{k-1} + P f_s(T_k)\,\Delta t - M_k,
\qquad
M_k = \min\left(W_{k-1} + P f_s(T_k)\,\Delta t,\ D\,(T_k - T_{\mathrm{melt}})\,\Delta t\right),
\qquad
h_k = h_{k-1} + M_k + P\,(1 - f_s(T_k))\,\Delta t
```

連続の解 $`W_c`$ は、速さ $`r`$ を気温の系列で連続に評価した次の解です(積雪がなくなった後、$`r \le 0`$ の間は 0 のまま)。
気温は時刻の折れ線なので、$`r`$ も区間ごとに時刻の 1 次式で、`Check_petmelt.py` は気温が閾値を横切る時刻と $`r`$ が 0 に
なる時刻で区間を分けて厳密に積分します。

```math
\frac{dW_c}{dt} = r(t) = P f_s\left(T(t)\right) - D\,\max\left(T(t) - T_{\mathrm{melt}},\ 0\right),
\qquad
W_c(0) = W_0
```

ステップの終わりの気温を使うぶんのずれは、ステップごとにそのステップの中の $`r`$ の変動 × $`\Delta t`$ を超えないので、
全体では次の上限の内に収まります($`\mathrm{TV}(r)`$ は計算時間の全体での $`r`$ の全変動)。

```math
\left\lvert W_k - W_c(t_k)\right\rvert \le \Delta t\,\mathrm{TV}(r)
```

| 区間 (時間) | 気温 (℃) | 降水 | 融雪 | 連続の解の積雪水量 |
|---|---|---|---|---|
| 0〜9.6 | −3 → −1 | すべて雪 | なし | 20 → 29.60 mm(1 mm/h で増える) |
| 9.6〜16.8 | −1 → 0.5 | 雪と雨(雪の割合 1 → 0.625) | なし | → 35.45 mm |
| 16.8〜28.8 | 0.5 → 3 | 雪と雨(0.625 → 0) | あり | 24 時間に最大 37.70 mm、28.8 時間に 36.70 mm |
| 28.8〜48 | 3 → 7 | すべて雨 | あり | → 22.30 mm |
| 48〜72 | 7 | すべて雨 | 26 mm/day | 68.58 時間に 0 |

| 記号 | 意味 | 単位 |
|---|---|---|
| $`S`$, $`h_0`$ | Log.txt の水深の列(S。領域平均 = 各セルの水深)・初期水深 0.1 m | m |
| $`h(t)`$, $`S_c(t)`$ | 規則どおりの積算・蒸発散の連続の解 | m |
| $`PET_d`$, $`k_c`$ | 暦日 $`d`$ の PET(式の値か月の値)・`evap_kc` | mm/day, — |
| $`PET_{\mathrm{ref}}`$ | evap.csv の pet_ref_mmday($`k_c`$ を掛けた値) | mm/day |
| $`d(t)`$, $`s_0`$, $`J`$ | 時刻 $`t`$ の暦日・`date0_c` の時刻の秒・通日 | —, s, — |
| $`T`$, $`T_d`$, $`T_m`$ | 気温・暦日の先頭の気温・平年の月平均気温 | ℃ |
| $`N`$, $`\delta`$, $`\varphi`$ | 可照時間・太陽赤緯・緯度(35°) | h, °, ° |
| $`V_{\mathrm{surf}}`$, $`V_{\mathrm{total}}`$, $`V_{\mathrm{canopy}}`$, $`V_{\mathrm{pond}}`$, $`V_{\mathrm{gw}}`$ | evap.csv の累積蒸発量 ev_surface_m3・ev_total_m3・ev_canopy_m3・ev_pond_m3・ev_gw_m3 | m³ |
| $`A`$ | 有効セルの総面積(1 440 000 m²) | m² |
| $`W`$ | 積雪水量(Log.txt の S_total − S_surf − S_grnd) | m |
| $`W_k`$, $`h_k`$ | 規則どおりの積算の積雪水量・地表の水 | m |
| $`W_0`$, $`P`$ | 初期積雪水量 20 mm・雨 1 mm/h | m, m/s |
| $`f_s`$ | 降水のうち雪の割合 | — |
| $`T_{\mathrm{snow}}`$, $`T_{\mathrm{rain}}`$, $`T_{\mathrm{melt}}`$ | `snow_t_snow`・`snow_t_rain`・`snow_t_melt` | ℃ |
| $`D`$ | 度日係数 `snow_ddf`(4 mm/℃/day) | m/(℃·s) |
| $`W_c`$, $`r`$ | 融雪の連続の解とその速さ | m, m/s |
| $`S_{\mathrm{total}}`$, $`S_{\mathrm{surf}}`$ | Log.txt の総水量・地表の水(領域平均) | m |
| $`\Delta t`$, $`t_{\mathrm{end}}`$ | 時間刻み 60 s・計算時間 | s |

## 判定

`Run.sh` は 4 構成を回して `Check_petmelt.py` で判定し、どれかが外れると止まります(終了コード 1)。許容の $`2\times10^{-14}`$ m は
Log の 14 桁の印字の丸め(2 つの値の差)で、積雪水量は 2 列の差なのでその 2 倍を使います。

**蒸発散(hamon・thorn・monthly)**

**1. 規則どおりの積算と一致する。** Log.txt の全行で比べます。

```math
\max_t\left\lvert S(t) - h(t)\right\rvert \le 10^{-9}\left(h_0 - h(t_{\mathrm{end}})\right) + 2\times10^{-14}\ \mathrm{m}
```

**2. evap.csv の PET が式の値と一致する。** $`t > 0`$ の全行で比べます(t = 0 の行は最初のステップの前に書くので除きます)。
許容は pet_ref_mmday の表示(小数 4 桁)の丸めです。

```math
\left\lvert PET_{\mathrm{ref}}(t) - k_c\,PET_{d(t)}\right\rvert \le 5\times10^{-5} + 10^{-9}\,k_c\,PET_{d(t)}\quad(\mathrm{mm/day})
```

**3. evap.csv の体積が水深の減りと一致する。** $`t > 0`$ の全行で、地表水の段の体積が減った水深 × 面積に一致し、ほかの段が 0
であることを見ます。許容は CSV の印字(有効 8 桁)の精度で、減りが 0 の行は $`\lvert V_{\mathrm{surf}}\rvert \le 10^{-6}`$ m³ とします。

```math
\frac{\left\lvert V_{\mathrm{surf}}(t) - \left(h_0 - h(t)\right)A\right\rvert}{\left(h_0 - h(t)\right)A} \le 10^{-6},
\qquad
V_{\mathrm{total}} = V_{\mathrm{surf}},
\qquad
V_{\mathrm{canopy}} = V_{\mathrm{pond}} = V_{\mathrm{gw}} = 0
```

**4. 連続の解とのずれが上限の内にある。** Log.txt の全行で比べます。

```math
\max_t\left\lvert S(t) - S_c(t)\right\rvert \le \Delta t\sum_d k_c\left\lvert PET_{d+1} - PET_d\right\rvert + 10^{-9}\left(h_0 - h(t_{\mathrm{end}})\right) + 2\times10^{-14}\ \mathrm{m}
```

**5. 構成ごとの節目。** thorn は、気温が 0 ℃ 以下の暦日(3 月 18・19 日)の PET が 0 で、気温が正になる最初の暦日の先頭
$`t_1`$ = 36 時間の 1 ステップ前までの全行で、水深が初期値のままであること(許容なし)。

```math
PET_d = 0\quad(T_d \le 0),
\qquad
S(t) = h_0\quad(t \le t_1 - \Delta t)
```

monthly は、暦日 1 が 2028-02-29(閏日)であること(Python の暦で)と、evap.csv の pet_ref_mmday が 41 時間の行で 2 月の値
0.9 × 0.8 = 0.72、42 時間の行(3 月 1 日の 0 時に終わるステップ)で 3 月の値 1.5 × 0.8 = 1.20 に、どちらも
$`5\times10^{-5}`$ mm/day の内で等しいこと。

**融雪(melt)**

**1. 水の総量が保たれる。** 降った雨はすべて領域に残ります。

```math
\max_t\left\lvert S_{\mathrm{total}}(t) - (W_0 + P\,t)\right\rvert \le 10^{-9}\,(W_0 + P\,t_{\mathrm{end}}) + 2\times10^{-14}\ \mathrm{m}
```

**2. 規則どおりの積算と一致する。** 積雪水量と地表の水を Log.txt の全行で比べます。

```math
\max_t\left\lvert W(t) - W_{k}\right\rvert \le 10^{-9}\max_k W_k + 4\times10^{-14}\ \mathrm{m},
\qquad
\max_t\left\lvert S_{\mathrm{surf}}(t) - h_{k}\right\rvert \le 10^{-9}\max_k h_k + 2\times10^{-14}\ \mathrm{m}
```

**3. 気温が一定の間は一定の速さでとける。** 気温が 7 ℃ で一定になる 48 時間から、積雪がなくなるステップ(終わりの時刻
$`t_{\mathrm{out}}`$)より前の 1 時間ごとの組で減りを比べ、$`t_{\mathrm{out}}`$ 以後の行では積雪水量が 0 であること(1 行以上)を見ます。

```math
\left\lvert W(t) - W(t + 1\,\mathrm{h}) - D\,(7 - T_{\mathrm{melt}})\times 1\,\mathrm{h}\right\rvert \le 10^{-9}\max_k W_k + 4\times10^{-14}\ \mathrm{m}
\quad(48\,\mathrm{h} \le t,\ t + 1\,\mathrm{h} < t_{\mathrm{out}}),
\qquad
\left\lvert W(t)\right\rvert \le 4\times10^{-14}\ \mathrm{m}\quad(t \ge t_{\mathrm{out}})
```

**4. 連続の解とのずれが上限の内にある。** Log.txt の全行で比べます。

```math
\max_t\left\lvert W(t) - W_c(t)\right\rvert \le \Delta t\,\mathrm{TV}(r) + 4\times10^{-14}\ \mathrm{m}
```

## 結果

![結果: 暦日ごとの可能蒸発散、水深の減り、積雪水量と地表の水、連続の解とのずれ](figs/result.svg)

**図 2** (a) 暦日ごとの可能蒸発散(hamon・thorn)。破線は式の値 $`k_c\,PET_d`$、点は evap.csv の pet_ref_mmday(1 時間ごと)、
黄色の範囲は暦日の気温が 0 ℃ 未満の 2 日です。monthly の値は図 1 (c) にあります。(b) 水深の減り(積算の蒸発量
$`h_0 - S`$)。点は Log.txt、破線は連続の解です。(c) melt の積雪水量 $`W`$ と地表の水 $`S_{\mathrm{surf}}`$。点は Log.txt、線は連続の解、
黄色と白の帯は図 1 (d) の区間、縦の点線は連続の解で積雪がなくなる時刻です。(d) 蒸発散の、計算 − 連続の解(µm)。破線は
構成ごとの上限 $`-\Delta t\sum k_c\lvert\Delta PET_d\rvert`$(項目 4)です。(e) 融雪の、計算 − 連続の解(µm)。破線は上限
$`-\Delta t\,\mathrm{TV}(r)`$(項目 4)です。

| 構成 | 総蒸発量 (mm) | 最後の水深 (m) | 項目 1(許容) | 項目 2 (mm/day) | 項目 3 | 項目 4(上限) |
|---|---|---|---|---|---|---|
| hamon | 10.3070 | 0.08969302542 | 5.0e−15 m(1.0e−11 m) | 4.5e−5 | 4.8e−8 | 2.18 µm(2.18 µm) |
| thorn | 5.1819 | 0.09481810501 | 4.9e−15 m(5.2e−12 m) | 2.7e−5 | 4.8e−8 | 2.21 µm(2.21 µm) |
| monthly | 3.9603 | 0.09603966667 | 4.9e−15 m(4.0e−12 m) | 2.2e−16 | 4.8e−12 | 0.333 µm(0.333 µm) |

| 暦日 | 日付 | 通日 | 先頭の時刻 | 気温 (℃) | 可照時間 (h) | hamon の $`k_c PET`$ (mm/day) | thorn の PET (mm/day) |
|---|---|---|---|---|---|---|---|
| 0 | 3 月 18 日 | 77 | −12 h | −6.0 | 11.8493 | 0.6189 | 0 |
| 1 | 3 月 19 日 | 78 | 12 h | −3.5 | 11.8870 | 0.7435 | 0 |
| 2 | 3 月 20 日 | 79 | 36 h | 1.5 | 11.9246 | 1.0569 | 0.0357 |
| 3 | 3 月 21 日 | 80 | 60 h | 6.5 | 11.9623 | 1.4806 | 0.4215 |
| 4 | 3 月 22 日 | 81 | 84 h | 11.5 | 12.0000 | 2.0456 | 1.1032 |
| 5 | 3 月 23 日 | 82 | 108 h | 16.5 | 12.0377 | 2.7897 | 2.0303 |
| 6 | 3 月 24 日 | 83 | 132 h | 21.5 | 12.0754 | 3.7581 | 3.1779 |

| 融雪(melt) | 値 |
|---|---|
| 項目 1: 水の総量の差 | 最大 1.0e−14 m(73 行。最後の総量 92.00 mm) |
| 項目 2: 規則どおりの積算との差 | 積雪水量 9.5e−15 m、地表の水 4.8e−15 m |
| 項目 3: 48 時間からの 1 時間ごとの減り | 1.083333 mm(= 26 mm/day ÷ 24。20 組の差は最大 1.7e−14 m)。68.5833 時間に終わるステップで 0 になり、その後の 4 行も 0 |
| 項目 4: 連続の解との差 | 最大 0.0174 mm(上限 0.0347 mm) |
| 積雪水量(連続の解 / 計算) | 9.6 時間 29.6000 / 29.6000 mm、24 時間 37.7000 / 37.6917 mm、28.8 時間 36.7000 / 36.6882 mm、48 時間 22.3000 / 22.2826 mm |
| 積雪がなくなる時刻 | 連続の解 68.5846 時間、計算 68.5833 時間に終わるステップ |

- 4 構成とも、規則どおりの積算とのずれは Log の印字の最終桁の水準です。暦日の判定や気温を取る時刻が 1 ステップずれると、
  蒸発散では値の替わる替わり目ごとに $`k_c\,\Delta PET\,\Delta t`$(この検定で 0.02〜0.8 µm)、融雪では雪の割合か融雪の
  速さが気温で変わる間の 1 ステップごとに 1e−8〜2.4e−8 m ずれ、許容(4e−12〜9e−11 m)を大きく超えます。
- 連続の解とのずれは、蒸発散の 3 構成とも上限にちょうど等しくなります(図 2 (d) の階段)。PET が暦日ごとに増えるので、
  替わり目ごとに 1 ステップ早く新しい値で引くぶんが同じ向きに積み重なります。1 回の替わり目のずれは 1 日の蒸発量の
  $`\Delta t/86400`$ = 0.07 % 分です。
- 都合の悪い点: Hamon 式は 0 ℃ 未満の 2 日(−6.0・−3.5 ℃)にも正の PET(0.62・0.74 mm/day)を返し、6 日間の総量 10.307 mm の
  うち 1.053 mm(10.2 %)がこの 2 日の蒸発です。Lu ら[^lu05]の付録 A の Hamon 式は 0 ℃ 未満で PET = 0 で、その形ならこの 2 日は
  0 です(図 2 (a) の黄色の範囲)。Thornthwaite 式はこの 2 日で 0 で、3 月 20 日(1.5 ℃)は 0.036 mm/day です。
- monthly は、閏日 2 月 29 日をはさんで、3 月 1 日の 0 時に終わるステップから 3 月の値になります(41 時間の行 0.72、42 時間の行
  1.20 mm/day)。0 時ちょうどに終わるステップは、暦日の替わりをステップの終わりの時刻で判定するので、もう 3 月の値で引きます。
- 融雪の計算の積雪水量は、連続の解よりいつも少なく、差は最大 0.0174 mm で上限の半分です。気温が上がっていく間は、ステップの
  終わりの気温が連続の値より高いので、雪の割合が小さく、融雪が多めになるためです。積雪は連続の解より 1 ステップ早く、
  68.5833 時間に終わるステップでなくなります。
- 48 時間からは気温 7 ℃ で、積雪は 1 時間ごとにちょうど $`D\,(7 - 0.5)/24`$ = 1.083333 mm ずつ減ります。降った雨と雪は
  すべて残り、最後には 92 mm(初期の積雪 20 mm と雨 72 mm)がすべて地表の水になります。
- evap.csv の t = 0 の行の pet_ref_mmday は、最初のステップの前に書くので 0 です(PET はまだ評価されていない。判定では
  除きます)。
- 報告のみ: この 7 日の可照時間は、FAO-56[^allen98]の赤緯の式で求めた値と最大 0.58 分(0.08 %)違います。

## 限界

- **式どうしの比較**: 判定は、ENCflow がユーザーガイドの式のとおりに PET を計算し、書いた規則どおりに積算していることを確かめます。
  Hamon・Thornthwaite の推算が実際の蒸発散に合うか(蒸発計・Penman-Monteith の値・流域の水収支との比較)は確かめません。
- **Hamon 式の 0 ℃ 未満**: ENCflow は 0 ℃ 未満でも式の値を使い、Lu ら[^lu05]の形のように 0 にはしません(結果の箇条)。
- **Thornthwaite 式の高温域**: 月平均気温 26.5 ℃ を超える高温域の修正は ENCflow に入っておらず、この検定の気温(最高 21.5 ℃)は
  そこに届きません。
- **暦と可照時間**: 北緯 35° の 3 月(春分の近く)だけで、白夜・極夜のクランプ、南半球、ほかの季節は確かめません。Cooper の式も
  FAO-56 の式も 1 年を 365 日とする近似で、赤緯が 0 になる日は実際の春分(2026 年は 3 月 20 日)から 1〜2 日ずれます。この近似の
  誤差は両方に共通に残り、判定しません。
- **気温**: 一様な気温の系列(線形に上がる 1 本)だけで、標高による補正(`temp_lapse`)と気温の分布は使いません。
- **蒸発散の段**: 水は地表水だけで、樹冠保水・ため池やダム・地下水の段への配分はこの検定に入りません(地下水の段と抑制は
  [test/evapdry](../evapdry/README.md)、河道幅・断面形のセルは [test/gwwidth](../gwwidth/README.md)・[test/gwsect](../gwsect/README.md))。
  一定の PET(`f_evmodel = 1`)と時系列(`f_evmodel = 5`)は [test/icevap](../icevap/README.md)・[test/wqsalt](../wqsalt/README.md) にあります。
- **融雪**: 1 組の度日係数・閾値の度日法と雨雪の分け方だけです。雪からの蒸発・昇華、雪の中の水の保持・再凍結は ENCflow が
  扱わず、凍土・氷河との組み合わせはこの検定に入りません([test/frost](../frost/README.md)・[test/glacier](../glacier/README.md))。
- **時間刻み**: Δt = 60 s だけです。連続の解とのずれが Δt に比例することは上限の式の上の性質で、別の刻みでは回していません。
- **再開**: 途中の保存 → 再開は確かめません(PET は時刻の関数で、再開の後は暦日を評価し直します。developer.md §27)。

## 実行

```
make
./Run.sh            # 逐次(4 本で約 4 秒)
./Run_MPI.sh 2      # MPI(4 本。N ランク、既定 2。12 行なので N ≤ 6)
python3 Fig.py      # 図 1・図 2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference は持たず、合否は `Check_petmelt.py` の検定で決まります(Run.sh・Run_MPI.sh の終了コード)。`Run_MPI.sh` は、
N が 1 でなければ全部の構成を同じ実行ファイルの 1 ランクでも回して Log.txt・evap.csv をバイト比較し、`Run.sh` が
`result_serial/` に残した逐次の結果ともバイト比較します。全セルが同じ状態で流れがないので、結果はランク数によりません。
毎 push の CI で逐次と MPI(np = 2)を回します。`Check_petmelt.py` は CI のランナーで回すので、標準ライブラリだけで書いて
います。

| ファイル | 内容 |
|---|---|
| `param_hamon.txt`・`param_thorn.txt`・`param_monthly.txt`・`param_melt.txt` | 4 つの構成 |
| `Run.sh`・`Run_MPI.sh` | 実行と判定。MPI では 1 ランク・逐次の結果とのバイト比較 |
| `Check_petmelt.py` | 判定(蒸発散 1〜5、融雪 1〜4)。規則どおりの積算と連続の解を計算する |
| `Fig.py` | 図 1・図 2(式の値・積算・連続の解は `Check_petmelt.py` の関数で計算する) |
| `result_hamon/` など | Log.txt・evap.csv と分布(bil) |
| `result_serial/` | Run.sh が残す逐次の Log.txt・evap.csv の複製(Run_MPI.sh の比較用) |
| `Screen_hamon.log` など | 画面の記録 |

## 関連文書

- [降雨・気象](../../docs/users_guide/forcing.md#蒸発散list_evap) — 蒸発散(`f_evmodel`・`evap_kc`・`lat`・`temp_normal`・
  `evap_monthly`)、[積雪・融雪](../../docs/users_guide/forcing.md#積雪融雪list_snow)、[気象強制場](../../docs/users_guide/forcing.md#気象強制場list_meteo)の
  気温の系列と、[できないことと精度の限界](../../docs/users_guide/forcing.md#できないことと精度の限界)
- [降雨・気象のモデルの解説](../../docs/users_guide/forcing_models.md) — 可能蒸発散の式(§3)と度日法(§4)
- developer.md §27(蒸発散)・§27.4(この検定と Hamon 式の出典)・§29(気象強制場と暦)・§31(積雪・融雪)

## 参考文献

[^lu05]: Lu, J., Sun, G., McNulty, S. G. and Amatya, D. M. (2005): A comparison of six potential evapotranspiration methods for regional use in the southeastern United States. *J. Am. Water Resour. Assoc.*, 41(3), 621–633.(付録 A の Hamon 式で確認)
[^hamon63]: Hamon, W. R. (1963): Computation of direct runoff amounts from storm rainfall. *Int. Assoc. Sci. Hydrol. Publ.*, 63, 52–62.(書誌は Lu ら 2005 の文献表による。本文は未照合)
[^thornthwaite48]: Thornthwaite, C. W. (1948): An approach toward a rational classification of climate. *Geogr. Rev.*, 38, 55–94.
[^cooper69]: Cooper, P. I. (1969): The absorption of radiation in solar stills. *Solar Energy*, 12(3), 333–346.(本文は未照合)
[^allen98]: Allen, R. G., Pereira, L. S., Raes, D. and Smith, M. (1998): Crop Evapotranspiration: Guidelines for Computing Crop Water Requirements. *FAO Irrigation and Drainage Paper*, 56.
