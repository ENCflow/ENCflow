# test/petmelt — 可能蒸発散の気温の式・月別の値と度日法の融雪

[English](en/README.md)

[蒸発散](../../docs/users_guide/forcing.md#蒸発散list_evap)の可能蒸発散(PET)を気温から求める Hamon 式(`f_evmodel = 3`)・
Thornthwaite 式(`f_evmodel = 4`)と月別の値(`f_evmodel = 2`)、[積雪・融雪](../../docs/users_guide/forcing.md#積雪融雪list_snow)の
度日法を、式と比べる検定です。平らな閉領域の水を蒸発させる 4 構成(Thornthwaite 式は 3 月と 7 月の 2 構成)と、積雪に雨を
降らせてとかす 1 構成で、Log.txt の水深・積雪水量と evap.csv の PET を、同じ規則で Python が積算した値と、PET が暦日の替わり
ちょうどで替わり、気温が時間とともに連続に変わるとした解(連続の解)と比べます。式は
[降雨・気象のモデルの解説](../../docs/users_guide/forcing_models.md) §3・§4 にあります。

5 構成とも、規則どおりの積算とは Log の印字の最終桁(最大 1.0e−14 m)で一致し、evap.csv の PET は式の値と表示の桁
(5e−5 mm/day)の内で一致します。式の境目(Hamon 式の 0 ℃、Thornthwaite 式の 26.5 ℃)ちょうどの暦日で、境目のどちら側の
式を使うかも確かめます。連続の解とのずれは、暦日の替わりと気温をステップの終わりの時刻で評価するぶんで、蒸発散では上限
$`\Delta t\sum k_c\lvert\Delta PET\rvert`$ の内(PET が暦日ごとに増える 3 構成ではちょうど等しく最大 2.39 µm、最後の暦日に PET が
下がる thorn_hot では上限 5.17 µm に対して 5.06 µm)、融雪では上限 0.035 mm の半分(0.017 mm)です。都合の悪い点として、
Hamon 式は 0 ℃ で PET が 0 から式の値へ不連続に跳び(この検定の $`k_c`$ = 1.2 で 0.95 mm/day)、Thornthwaite 式は 26.5 ℃ で
高温の式に替わるところで月の値が 1.9 mm/month(1.4 %)跳び、37.5 ℃ を超えると気温が上がっても PET が下がります
(40.5 ℃ の日は 37.0 ℃ の日より 2.2 % 小さい)。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 平面・hamon と thorn の気温と暦日・monthly の暦・melt の気温と閾値・thorn_hot の気温と暦日・Thornthwaite 式の月の値](figs/setup.svg)

**図 1** 配置。(a) 平面。5 構成で共通の平らな閉領域で、全セルが同じ状態のまま流れは起きません(Log.txt の領域平均は
各セルの値そのもの)。(b) hamon・thorn の気温と暦日。実線が与える気温の系列、破線がその暦日の PET に使う気温(暦日の
先頭の時刻の値)、縦線が暦日の境目(12 時)です。(c) monthly の暦日と、$`k_c`$ を掛けた月の値。2 月 29 日をはさみ、3 月 1 日の
0 時(t = 42 時間)から 3 月の値になります。(d) melt の気温と閾値。黄色と白の帯は、降水の分け方と融雪の有無で分けた区間です。
(e) thorn_hot の気温と暦日((b) と同じ描き方)。点線は、高温の式に替わる 26.5 ℃、高温の式が最大になる 37.5 ℃、負になる
58.4 ℃ です。(f) Thornthwaite 式の月の値 $`E(T)`$(thorn・thorn_hot の平年値で $`I`$ = 74.63)。実線が 26.5 ℃ 未満の式、破線が
26.5 ℃ 以上の高温の式で、四角と三角は thorn と thorn_hot の暦日の先頭の気温での値です。

| 項目 | 値 |
|---|---|
| 領域 | 1200 m × 1200 m(12 × 12 セル、Δx = Δy = 100 m) |
| 地形 | 平ら(地盤高 0 m)。4 辺とも閉じた壁。粗度 n = 0.03 |
| 気温 | 一様な時系列(`&list_meteo` の `tempval`。経過日と ℃ の組を線形補間し、範囲の外は端の値) |
| 時間刻み | Δt = 60 s |
| 出力 | Log.txt(1 時間ごと。`f_disp_debug = 1` で水深の列を 14 桁)、evap.csv(1 時間ごと) |

| 構成 | 入力 | 与えるもの | 暦の原点 `date0_c` | 計算時間 | 気温 | 判定の項目 |
|---|---|---|---|---|---|---|
| hamon | `param_hamon.txt` | 水深 0.1 m。Hamon 式、北緯 35°、`evap_kc` = 1.2 | 2026-03-18 12:00 | 6 日 | −7.5 ℃ から 6 日で 22.5 ℃ へ一定の速さ(1 日に 5 ℃)で上がる | 蒸発散 1〜5 |
| thorn | `param_thorn.txt` | 水深 0.1 m。Thornthwaite 式、北緯 35°、`evap_kc` = 1、平年の月平均気温 `temp_normal` 12 個 | 2026-03-18 12:00 | 6 日 | hamon と同じ | 蒸発散 1〜5 |
| thorn_hot | `param_thorn_hot.txt` | thorn と同じ式・緯度・`evap_kc`・`temp_normal` | 2026-07-20 12:00 | 6 日 | 最初の暦日は系列の最初の値 60 ℃。t = 12 時間の 23 ℃ から 1 日に 3.5 ℃ ずつ上がり、6 日で 42.25 ℃ | 蒸発散 1〜6 |
| monthly | `param_monthly.txt` | 水深 0.1 m。月別の値 `evap_monthly`(2 月 0.9・3 月 1.5 mm/day)、`evap_kc` = 0.8 | 2028-02-28 06:00(閏年) | 4 日 | なし | 蒸発散 1〜5 |
| melt | `param_melt.txt` | 水深 0、積雪水量 20 mm、一様な雨 1 mm/h。度日係数 4 mm/℃/day、閾値 `snow_t_snow` = −1 ℃・`snow_t_rain` = 3 ℃・`snow_t_melt` = 0.5 ℃ | なし | 3 日 | −3 ℃ から 2 日で 7 ℃ へ上がり、その後 7 ℃ | 融雪 1〜4 |

## 理論

**暦日と評価の時刻。** t = 0 を含む暦日を 0 として、時刻 $`t`$ の暦日を次の $`d(t)`$ とします($`s_0`$ は `date0_c` の時刻の
0 時からの秒で、hamon・thorn・thorn_hot は 43 200 s、monthly は 21 600 s)。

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
PET_{\text{Hamon}} =
\begin{cases}
0 & (T < 0)\\
0.1651\,\dfrac{N}{12}\,\dfrac{216.7\,e_s}{T + 273.3} & (T \ge 0)
\end{cases},
\qquad
e_s = 6.108\,\exp\left(\frac{17.27\,T}{T + 237.3}\right)
```

```math
PET_{\text{Thornthwaite}} = \frac{E(T)}{30}\,\frac{N}{12},
\qquad
E(T) =
\begin{cases}
0 & (T \le 0)\\
16\left(\dfrac{10\,T}{I}\right)^{a} & (0 < T < 26.5)\\
\max\left(-415.85 + 32.24\,T - 0.43\,T^2,\ 0\right) & (T \ge 26.5)
\end{cases}
```

```math
I = \sum_{m=1}^{12}\left(\frac{\max(T_m, 0)}{5}\right)^{1.514},
\qquad
a = 6.75\times10^{-7}I^3 - 7.71\times10^{-5}I^2 + 1.792\times10^{-2}I + 0.49239
```

```math
N = \frac{24}{\pi}\arccos\left(-\tan\varphi\,\tan\delta\right),
\qquad
\delta = 23.45^{\circ}\,\sin\left(\frac{2\pi\,(284 + J)}{365}\right)
```

Hamon 式の形と係数 0.1651、0 ℃ 未満で 0 にする扱いは Lu ら[^lu05]の付録 A の Hamon 式(彼らが Hamon[^hamon63] の方法として
挙げる形)で、$`216.7\,e_s/(T + 273.3)`$ は飽和水蒸気密度(g/m³)です。Lu らは係数 KPEC = 1.2 を掛けるので、hamon の構成は
`evap_kc` = 1.2 で同じ値にします。Thornthwaite 式[^thornthwaite48]は、30 日の月・12 時間の日に対する月の値 $`E`$(mm/month)を
30 で割った日割りで、26.5 ℃ 以上は Willmott ら[^willmott85]の高温の式です。高温の式は $`I`$ によらず、37.5 ℃ で最大
188.5 mm/month になり、58.4 ℃ を超えると負になるので 0 で止めます(ENCflow 独自の安全策)。thorn・thorn_hot の構成の平年値では
$`I`$ = 74.63、$`a`$ = 1.681 で、26.5 ℃ の月の値は 26.5 ℃ 未満の式で 134.64、高温の式で 136.54 mm/month です。可照時間の赤緯は
Cooper の近似[^cooper69]で、$`\arccos`$ の引数は ±1 に収めます。

**この構成の値。** hamon・thorn の気温は 1 日に 5 ℃ ずつ上がり、暦日の先頭の気温は、3 月 18 日から順に −7.5(t = 0 より前に
始まる 3 月 18 日は系列の最初の値)・−5.0・0.0・5.0・10.0・15.0・20.0 ℃ です。3 月 22 日(通日 81)は赤緯が 0 で、$`N`$ = 12 時間に
なります。hamon の構成は 0 ℃ 未満の 3 月 18・19 日に蒸発せず、0 ℃ ちょうどの 3 月 20 日は式の値を使います。Thornthwaite 式は
0 ℃ 以下で 0 なので、thorn の構成は 3 月 18〜20 日に蒸発しません。thorn_hot の暦日の先頭の気温は、7 月 20 日から順に 60.0
(系列の最初の値)・23.0・26.5・30.0・33.5・37.0・40.5 ℃ で、高温の式が負になる 7 月 20 日は 0、7 月 22 日から高温の式を
使います。60 ℃ は現実の気温ではなく、0 で止める安全策を通すためだけの値です。7 月 25 日(37.0 ℃)と 26 日(40.5 ℃)は高温の式の
最大をはさみ、26 日の方が月の値が小さくなります。

**連続の解。** 暦日 $`d`$ の間ずっと $`k_c\,PET_d`$ で減るとした水深を、連続の解 $`S_c`$ とします。

```math
S_c(t) = h_0 - \int_0^t k_c\,PET_{d(\tau)}\,d\tau
```

暦日の替わりはステップの終わりの時刻で判定するので、替わり目 $`b`$ の直前のステップ $`(b - \Delta t,\ b]`$ はもう新しい
暦日の値で引きます。替わり目ごとに $`k_c\,(PET_{d+1} - PET_d)\,\Delta t`$ だけ連続の解からずれるので、ずれは次の上限を
超えません。PET が暦日ごとに増える hamon・thorn・monthly では、最後の替わり目の後は上限にちょうど等しくなります。最後の暦日に
PET が下がる thorn_hot では、ずれは最後の替わり目の前に最大になり、上限よりその下がり分だけ小さくなります。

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
| $`E`$, $`I`$, $`a`$ | Thornthwaite 式の月の値(30 日の月・12 時間の日に対する値)・熱指数・指数 | mm/month, —, — |
| $`PET^{\mathrm{hi}}_d`$, $`PET^{\mathrm{lo}}_d`$ | 暦日 $`d`$ の PET を高温の式・26.5 ℃ 未満の式で求めた値 | mm/day |
| $`Z`$, $`t_1`$ | 式の値が 0 になる暦日の集まり・PET が正になる最初の暦日の先頭の時刻 | —, s |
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

`Run.sh` は 5 構成を回して `Check_petmelt.py` で判定し、どれかが外れると止まります(終了コード 1)。許容の $`2\times10^{-14}`$ m は
Log の 14 桁の印字の丸め(2 つの値の差)で、積雪水量は 2 列の差なのでその 2 倍を使います。

**蒸発散(hamon・thorn・thorn_hot・monthly)**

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

**5. 構成ごとの節目。** hamon・thorn・thorn_hot は、式の値が 0 になる暦日の集まり $`Z`$(hamon は 0 ℃ 未満の 3 月 18・19 日、
thorn は 0 ℃ 以下の 3 月 18〜20 日、thorn_hot は高温の式が負になる 58.4 ℃ 超の 7 月 20 日)が計算の最初から続き、その PET が 0、
ほかの暦日の PET が正で、PET が正になる最初の暦日の先頭 $`t_1`$(hamon 36 時間、thorn 60 時間、thorn_hot 12 時間)の 1 ステップ前
までの全行で、水深が初期値のままであること(許容なし)。hamon は、0 ℃ ちょうどの 3 月 20 日の全行で pet_ref_mmday が式の値
(許容の 10 倍より大きい正の値)に $`5\times10^{-5}`$ mm/day の内で等しいことも見ます(0 にするのは 0 ℃ 未満だけ)。

```math
PET_d = 0\quad(d \in Z),
\qquad
PET_d > 0\quad(d \notin Z),
\qquad
S(t) = h_0\quad(t \le t_1 - \Delta t)
```

monthly は、暦日 1 が 2028-02-29(閏日)であること(Python の暦で)と、evap.csv の pet_ref_mmday が 41 時間の行で 2 月の値
0.9 × 0.8 = 0.72、42 時間の行(3 月 1 日の 0 時に終わるステップ)で 3 月の値 1.5 × 0.8 = 1.20 に、どちらも
$`5\times10^{-5}`$ mm/day の内で等しいこと。

**6. 高温の式に替わる気温(thorn_hot)。** 先頭の気温がちょうど 26.5 ℃ の暦日(7 月 22 日)が 1 つあり、その全行で evap.csv の
pet_ref_mmday が高温の式の値 $`PET^{\mathrm{hi}}_d`$ に等しく、26.5 ℃ 未満の式の値 $`PET^{\mathrm{lo}}_d`$ とは許容の 10 倍より
離れていること。26.5 ℃ ちょうどで高温の式に替わる(≥)か、超えてから替わる(>)かの取り違えを見分けます。

```math
\left\lvert PET_{\mathrm{ref}}(t) - k_c\,PET^{\mathrm{hi}}_d\right\rvert \le 5\times10^{-5}\ \mathrm{mm/day},
\qquad
k_c\left\lvert PET^{\mathrm{hi}}_d - PET^{\mathrm{lo}}_d\right\rvert > 10\times5\times10^{-5}\ \mathrm{mm/day}
```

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

**図 2** (a) 暦日ごとの可能蒸発散(hamon・thorn・thorn_hot)。破線は式の値 $`k_c\,PET_d`$、点は evap.csv の pet_ref_mmday
(1 時間ごと)、黄色の範囲は hamon・thorn の暦日の気温が 0 ℃ 未満の 2 日です。monthly の値は図 1 (c) にあります。(b) 水深の減り(積算の蒸発量
$`h_0 - S`$)。点は Log.txt、破線は連続の解です。(c) melt の積雪水量 $`W`$ と地表の水 $`S_{\mathrm{surf}}`$。点は Log.txt、線は連続の解、
黄色と白の帯は図 1 (d) の区間、縦の点線は連続の解で積雪がなくなる時刻です。(d) 蒸発散の、計算 − 連続の解(µm)。破線は
構成ごとの上限 $`-\Delta t\sum k_c\lvert\Delta PET_d\rvert`$(項目 4)です。(e) 融雪の、計算 − 連続の解(µm)。破線は上限
$`-\Delta t\,\mathrm{TV}(r)`$(項目 4)です。

| 構成 | 総蒸発量 (mm) | 最後の水深 (m) | 項目 1(許容) | 項目 2 (mm/day) | 項目 3 | 項目 4(上限) |
|---|---|---|---|---|---|---|
| hamon | 8.4279 | 0.09157212759 | 5.0e−15 m(8.4e−12 m) | 3.5e−5 | 4.2e−8 | 2.39 µm(2.39 µm) |
| thorn | 4.2822 | 0.09571779902 | 5.0e−15 m(4.3e−12 m) | 4.9e−5 | 4.4e−8 | 1.95 µm(1.95 µm) |
| thorn_hot | 33.7104 | 0.06628962708 | 5.0e−15 m(3.4e−11 m) | 4.6e−5 | 4.6e−8 | 5.06 µm(5.17 µm) |
| monthly | 3.9603 | 0.09603966667 | 4.9e−15 m(4.0e−12 m) | 2.2e−16 | 4.8e−12 | 0.333 µm(0.333 µm) |

| 暦日 | 日付 | 通日 | 先頭の時刻 | 気温 (℃) | 可照時間 (h) | hamon の $`k_c PET`$ (mm/day) | thorn の PET (mm/day) |
|---|---|---|---|---|---|---|---|
| 0 | 3 月 18 日 | 77 | −12 h | −7.5 | 11.8493 | 0 | 0 |
| 1 | 3 月 19 日 | 78 | 12 h | −5.0 | 11.8870 | 0 | 0 |
| 2 | 3 月 20 日 | 79 | 36 h | 0.0 | 11.9246 | 0.9535 | 0 |
| 3 | 3 月 21 日 | 80 | 60 h | 5.0 | 11.9623 | 1.3415 | 0.2712 |
| 4 | 3 月 22 日 | 81 | 84 h | 10.0 | 12.0000 | 1.8609 | 0.8722 |
| 5 | 3 月 23 日 | 82 | 108 h | 15.0 | 12.0377 | 2.5475 | 1.7297 |
| 6 | 3 月 24 日 | 83 | 132 h | 20.0 | 12.0754 | 3.4442 | 2.8142 |

| 暦日 | 日付 | 通日 | 先頭の時刻 | 気温 (℃) | 可照時間 (h) | 月の値 $`E`$ (mm/month) | thorn_hot の PET (mm/day) |
|---|---|---|---|---|---|---|---|
| 0 | 7 月 20 日 | 201 | −12 h | 60.0 | 14.0386 | 0(高温の式は −29.45) | 0 |
| 1 | 7 月 21 日 | 202 | 12 h | 23.0 | 14.0171 | 106.11(26.5 ℃ 未満の式) | 4.1317 |
| 2 | 7 月 22 日 | 203 | 36 h | 26.5 | 13.9950 | 136.54 | 5.3081 |
| 3 | 7 月 23 日 | 204 | 60 h | 30.0 | 13.9724 | 164.35 | 6.3788 |
| 4 | 7 月 24 日 | 205 | 84 h | 33.5 | 13.9491 | 181.62 | 7.0374 |
| 5 | 7 月 25 日 | 206 | 108 h | 37.0 | 13.9253 | 188.36 | 7.2860 |
| 6 | 7 月 26 日 | 207 | 132 h | 40.5 | 13.9010 | 184.56 | 7.1267 |

| 融雪(melt) | 値 |
|---|---|
| 項目 1: 水の総量の差 | 最大 1.0e−14 m(73 行。最後の総量 92.00 mm) |
| 項目 2: 規則どおりの積算との差 | 積雪水量 9.5e−15 m、地表の水 4.8e−15 m |
| 項目 3: 48 時間からの 1 時間ごとの減り | 1.083333 mm(= 26 mm/day ÷ 24。20 組の差は最大 1.7e−14 m)。68.5833 時間に終わるステップで 0 になり、その後の 4 行も 0 |
| 項目 4: 連続の解との差 | 最大 0.0174 mm(上限 0.0347 mm) |
| 積雪水量(連続の解 / 計算) | 9.6 時間 29.6000 / 29.6000 mm、24 時間 37.7000 / 37.6917 mm、28.8 時間 36.7000 / 36.6882 mm、48 時間 22.3000 / 22.2826 mm |
| 積雪がなくなる時刻 | 連続の解 68.5846 時間、計算 68.5833 時間に終わるステップ |

- 5 構成とも、規則どおりの積算とのずれは Log の印字の最終桁の水準です。暦日の判定や気温を取る時刻が 1 ステップずれると、
  蒸発散では値の替わる替わり目ごとに $`k_c\,\Delta PET\,\Delta t`$(この検定で 0.1〜2.9 µm)、融雪では雪の割合か融雪の
  速さが気温で変わる間の 1 ステップごとに 1e−8〜2.4e−8 m ずれ、許容(4e−12〜9e−11 m)を大きく超えます。
- 連続の解とのずれは、hamon・thorn・monthly では上限にちょうど等しくなります(図 2 (d) の階段)。PET が暦日ごとに増えるので、
  替わり目ごとに 1 ステップ早く新しい値で引くぶんが同じ向きに積み重なります。thorn_hot は最後の暦日に PET が下がるので、
  ずれは 7 月 26 日の替わり目の前の 5.06 µm が最大で、上限 5.17 µm より下がり分(0.11 µm)だけ小さくなります。1 回の替わり目の
  ずれは、その替わり目での 1 日の蒸発量の変化の $`\Delta t/86400`$ = 0.07 % 分です。
- Hamon 式は 0 ℃ 未満の 2 日(−7.5・−5.0 ℃)で 0 になり(Lu ら[^lu05]の付録 A の形。図 2 (a) の黄色の範囲)、0 ℃ ちょうどの
  3 月 20 日は式の値 0.9535 mm/day($`k_c`$ を掛けた値)です。都合の悪い点: 0 ℃ をまたぐと PET は 0 から式の値へ不連続に
  変わります。この 2 日に式の値(0.55・0.67 mm/day)を使えば、6 日間の総量 8.428 mm に 0.945 mm(11.2 %)が加わります。
  気温が 0 ℃ の前後を行き来する時期は、0 で切るかどうかで総量がこの程度変わりえます。
- Thornthwaite 式は 0 ℃ 以下の 3 日(3 月 18〜20 日)で 0 で、0 ℃ の近くでは式の値も 0 に近づくので、0 ℃ で跳びません
  (3 月 21 日の 5.0 ℃ で 0.2712 mm/day)。
- thorn_hot は、7 月 22 日(26.5 ℃)から高温の式で 5.3081 mm/day になり、26.5 ℃ 未満の式の 5.2342 より 0.0739 mm/day(1.4 %)
  大きくなります(項目 6)。都合の悪い点: 2 つの式は 26.5 ℃ でつながらず、月の値が 1.9 mm/month 跳びます。跳びの大きさは平年値の
  熱指数で変わり、$`I`$ = 25〜150 で +0.7〜+3.4 mm/month です(報告のみ)。高温の式は 37.5 ℃ で最大になり、それより暑いと気温が
  上がっても PET が下がります。40.5 ℃ の 7 月 26 日は 37.0 ℃ の 7 月 25 日より 2.2 % 小さく、月の値の減り(188.36 → 184.56)と、
  可照時間が 1.5 分短くなるぶんです。7 月 20 日(60 ℃)は高温の式が負になるので 0 です。
- monthly は、閏日 2 月 29 日をはさんで、3 月 1 日の 0 時に終わるステップから 3 月の値になります(41 時間の行 0.72、42 時間の行
  1.20 mm/day)。0 時ちょうどに終わるステップは、暦日の替わりをステップの終わりの時刻で判定するので、もう 3 月の値で引きます。
- 融雪の計算の積雪水量は、連続の解よりいつも少なく、差は最大 0.0174 mm で上限の半分です。気温が上がっていく間は、ステップの
  終わりの気温が連続の値より高いので、雪の割合が小さく、融雪が多めになるためです。積雪は連続の解より 1 ステップ早く、
  68.5833 時間に終わるステップでなくなります。
- 48 時間からは気温 7 ℃ で、積雪は 1 時間ごとにちょうど $`D\,(7 - 0.5)/24`$ = 1.083333 mm ずつ減ります。降った雨と雪は
  すべて残り、最後には 92 mm(初期の積雪 20 mm と雨 72 mm)がすべて地表の水になります。
- evap.csv の t = 0 の行の pet_ref_mmday は、最初のステップの前に書くので 0 です(PET はまだ評価されていない。判定では
  除きます)。
- 報告のみ: 可照時間は、FAO-56[^allen98]の赤緯の式で求めた値と、3 月の 7 日で最大 0.58 分(0.08 %)、7 月の 7 日で最大
  0.46 分(0.06 %)違います。

## 限界

- **式どうしの比較**: 判定は、ENCflow がユーザーガイドの式のとおりに PET を計算し、書いた規則どおりに積算していることを確かめます。
  Hamon・Thornthwaite の推算が実際の蒸発散に合うか(蒸発計・Penman-Monteith の値・流域の水収支との比較)は確かめません。
- **式の境目**: Hamon 式の 0 ℃ と Thornthwaite 式の 26.5 ℃ で PET は不連続です(結果の箇条)。境目は出典の形のままで、
  なめらかにつなぐ修正はしません。気温が境目の前後を行き来すると、暦日ごとの PET がその幅で跳びます。
- **Thornthwaite 式の高温域**: Willmott ら[^willmott85]の高温の式は月平均気温に対する式で、ENCflow は暦日の先頭の気温に
  そのまま使います。日の気温は月平均より振れが大きいので、37.5 ℃ を超えて PET が下がる側や、58.4 ℃ を超えて 0 で止める側に
  入りやすくなります(58.4 ℃ の止めは ENCflow 独自)。この検定の平年値は $`I`$ = 74.63 の 1 組だけで、ほかの $`I`$ での跳びは
  式の値を報告するだけです。
- **暦と可照時間**: 北緯 35° の 3 月(春分の近く)と 7 月だけで、白夜・極夜のクランプ、南半球、ほかの季節は確かめません。Cooper の式も
  FAO-56 の式も 1 年を 365 日とする近似で、赤緯が 0 になる日は実際の春分(2026 年は 3 月 20 日)から 1〜2 日ずれます。この近似の
  誤差は両方に共通に残り、判定しません。
- **気温**: 一様な気温の系列(構成ごとに折れ線 1 本)だけで、標高による補正(`temp_lapse`)と気温の分布は使いません
  (標高補正・気温の地図・オフセットと、1 年を通す暦は [test/meteo](../meteo/README.md) が見ます)。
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
./Run.sh            # 逐次(5 本で約 5 秒)
./Run_MPI.sh 2      # MPI(5 本。N ランク、既定 2。12 行なので N ≤ 6)
python3 Fig.py      # 図 1・図 2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference は持たず、合否は `Check_petmelt.py` の検定で決まります(Run.sh・Run_MPI.sh の終了コード)。`Run_MPI.sh` は、
N が 1 でなければ全部の構成を同じ実行ファイルの 1 ランクでも回して Log.txt・evap.csv をバイト比較し、`Run.sh` が
`result_serial/` に残した逐次の結果ともバイト比較します。全セルが同じ状態で流れがないので、結果はランク数によりません。
毎 push の CI で逐次と MPI(np = 2)を回します。`Check_petmelt.py` は CI のランナーで回すので、標準ライブラリだけで書いて
います。

| ファイル | 内容 |
|---|---|
| `param_hamon.txt`・`param_thorn.txt`・`param_thorn_hot.txt`・`param_monthly.txt`・`param_melt.txt` | 5 つの構成 |
| `Run.sh`・`Run_MPI.sh` | 実行と判定。MPI では 1 ランク・逐次の結果とのバイト比較 |
| `Check_petmelt.py` | 判定(蒸発散 1〜6、融雪 1〜4)。規則どおりの積算と連続の解を計算する |
| `Fig.py` | 図 1・図 2(式の値・積算・連続の解は `Check_petmelt.py` の関数で計算する) |
| `result_hamon/` など | Log.txt・evap.csv と分布(bil) |
| `result_serial/` | Run.sh が残す逐次の Log.txt・evap.csv の複製(Run_MPI.sh の比較用) |
| `Screen_hamon.log` など | 画面の記録 |

## 関連文書

- [降雨・気象](../../docs/users_guide/forcing.md#蒸発散list_evap) — 蒸発散(`f_evmodel`・`evap_kc`・`lat`・`temp_normal`・
  `evap_monthly`)、[積雪・融雪](../../docs/users_guide/forcing.md#積雪融雪list_snow)、[気象強制場](../../docs/users_guide/forcing.md#気象強制場list_meteo)の
  気温の系列と、[できること・できないこと](../../docs/users_guide/forcing.md#できることできないこと)
- [降雨・気象のモデルの解説](../../docs/users_guide/forcing_models.md) — 可能蒸発散の式(§3)と度日法(§4)、[精度と限界](../../docs/users_guide/forcing_models.md#6-精度と限界)(§6)
- developer.md §27(蒸発散)・§27.4(この検定と Hamon 式の出典)・§27.5(Hamon 式の 0 ℃ 未満と Thornthwaite 式の高温の式)・
  §29(気象強制場と暦)・§31(積雪・融雪)

## 参考文献

[^lu05]: Lu, J., Sun, G., McNulty, S. G. and Amatya, D. M. (2005): A comparison of six potential evapotranspiration methods for regional use in the southeastern United States. *J. Am. Water Resour. Assoc.*, 41(3), 621–633.(付録 A の Hamon 式と、0 ℃ 未満で 0 とする扱いで確認)
[^hamon63]: Hamon, W. R. (1963): Computation of direct runoff amounts from storm rainfall. *Int. Assoc. Sci. Hydrol. Publ.*, 63, 52–62.(書誌は Lu ら 2005 の文献表による。本文は未照合)
[^thornthwaite48]: Thornthwaite, C. W. (1948): An approach toward a rational classification of climate. *Geogr. Rev.*, 38, 55–94.
[^willmott85]: Willmott, C. J., Rowe, C. M. and Mintz, Y. (1985): Climatology of the terrestrial seasonal water cycle. *J. Climatol.*, 5, 589–606.(NASA の報告書 N84-17729 に収められた原稿で、高温の式と 26.5 ℃・0 ℃ の境目を確認。刊行版は未照合)
[^cooper69]: Cooper, P. I. (1969): The absorption of radiation in solar stills. *Solar Energy*, 12(3), 333–346.(本文は未照合)
[^allen98]: Allen, R. G., Pereira, L. S., Raes, D. and Smith, M. (1998): Crop Evapotranspiration: Guidelines for Computing Crop Water Requirements. *FAO Irrigation and Drainage Paper*, 56.
