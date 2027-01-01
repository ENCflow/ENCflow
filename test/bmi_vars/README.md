# test/bmi_vars — 機能に応じて変わる BMI の変数表と、地下貯留・積雪水量の get と set

[English](en/README.md)

BMI の変数表には、その量を生産する機能が有効な格子の変数だけが載ります([bmi/README.md「機能依存の変数」](../../bmi/README.md#機能依存の変数有効なケースにだけ存在する))。
このケースは、機能なし(none)、バケツの地下水と積雪(full)、Green-Ampt の地下水と積雪(ga)の 3 つの構成を Python から
開き、変数表の中身と、地下貯留 $`h_g`$・積雪水量 swe の get の値、set の受理と拒否、違う値の set が効くことを調べます。
全セルが同じ値なので、30 s の get の値を、full は毎ステップ一定量ずつ増える解析値と、ga は Green-Ampt の浸透の離散式を
回した値と、相対 1e-9 で比べられます。

今回のランでは検査 A〜F と静的ドライバがすべて通ります。Log.txt から見た $`h_g`$ と swe の解析値・離散式からのずれは
4.4e-15 m 以下で、Log の小数 14 桁の丸めの幅に収まります。同じ値を set したランの Log.txt は、full と ga のどちらも set しない
ランと 8 行すべて一致します。30 s で $`h_g`$ と swe に 0.01 m を足して set した full のランは、60 s の両者が set しないランの値
+ 0.01 m と 2.4e-17 m 以内で合い、$`h`$ は set しないランと同じです。ga で $`h_g`$ に 0.01 m を足して set すると、次のステップの
浸透量は置き換えた $`h_g`$ を累積浸透深とした Green-Ampt の式の値 1.3916e-6 m と 2.4e-18 m 以内で合います(置き換える前の
$`h_g`$ なら 1.6036e-6 m)。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 3 つの構成の貯留と流れ、構成ごとの BMI の変数表](figs/setup.webp)

**図 1** (a) 1 つのセルの柱で見た、構成ごとの貯留と流れ。平坦で 4 辺とも壁、降水と初期水深が一様なので、どのセルも
同じ値になり、水平の流れは起きません。none では降水が雨のまま地表の水 $`h`$ に入ります。full と ga では気温が −5 ℃ なので
降水はすべて積雪 swe になり、地表の水は浸透で地下貯留 $`h_g`$ へ移ります(full はバケツ、ga は Green-Ampt)。
(b) 構成ごとの BMI の変数表と set の受理(test_vars.py が調べる規則)。色つきのセルが表に載る変数です。$`h_g`$ の set は、
ga(Green-Ampt)でも full(バケツ)と同じく受理します。

| 項目 | 値 |
|---|---|
| 領域・格子 | 21 × 21 セル、Δx = Δy = 5 m(105 m 四方)、ENC 格子 |
| 地形・粗度 | 平坦(z = 0)、粗度係数 rn0 = 0.03 |
| 境界 | 4 辺とも壁(閉じた領域) |
| 初期 | 水深 $`h_0`$ = 0.05 m(一様)、静止 |
| 降水 | 36 mm/h で一定(prtype = 1。0 s と 100 s の値がともに 36 mm/h) |
| 計算時間 | Δt = 0.5 s、60 s まで(120 ステップ) |
| 出力 | Log.txt は 10 s ごと(f_disp_debug = 1 で貯留の列を全桁)、分布出力 H・Hg・Sw(ga は Sd も)は 30 s ごと、期間最大 H9999 |

| 構成 | 有効な機能 | パラメータ | 出力・入力の数 | 判定 |
|---|---|---|---|---|
| `param_none.txt` | なし | — | 12・4 | A、D |
| `param_full.txt` | バケツの地下水(f_gwvertical = 1)、気温、積雪 | gw_infil_mmh = 10 mm/h、gw_capacity = 0.2 m、temp0 = −5 ℃、snow_swe0 = 100 mm | 14・6 | B、D、E |
| `param_ga.txt` | Green-Ampt の地下水(f_gwvertical = 2)、気温、積雪 | gw_ksv_mmh = 10 mm/h(既定)、gw_psif = 1e-4 m、sd0 = 1 m、sy0 = 0.2、temp0・snow_swe0 は full と同じ | 15・6 | C、F |

## 理論

**解析値。** どのセルも同じで流れがないので、各セルで毎ステップ同じ量が動きます。full では浸透が $`K\Delta t`$、積雪の
増分が $`P\Delta t`$ で、$`n`$ ステップ後の値は

```math
h_g^{\,n} = nK\Delta t,\qquad
\mathrm{swe}^{\,n} = \mathrm{swe}_0 + nP\Delta t,\qquad
h^{\,n} = h_0 - nK\Delta t
```

です。30 s($`n`$ = 60)で $`h_g`$ = 8.333e-5 m、swe = 0.1003 m、$`h`$ = 0.049917 m、60 s で $`h_g`$ = 1.667e-4 m、
swe = 0.1006 m、$`h`$ = 0.049833 m です。none では雨がそのまま地表の水に入り、$`h = h_0 + Pt`$(60 s で 0.0506 m)です。

**バケツの浸透。** 浸透能 $`K`$ で地表の水を容量 $`c`$ の貯留へ移します([地下水モデルの解説](../../docs/users_guide/gwflow_models.md) §2)。

```math
\Delta h_g = \min\left(K\,\Delta t,\ h,\ c - h_g\right) = K\,\Delta t
```

$`K\Delta t`$ = 1.39e-6 m は $`h`$(約 0.05 m)と $`c - h_g`$(約 0.2 m)よりずっと小さいので、毎ステップ $`K\Delta t`$ です。

**Green-Ampt の浸透。** 湿潤前線の毛管吸引が浸透能を上げるピストン浸透の式[^green11]を使います(同 §3)。

```math
f_v = K_{sv}\left(1 + \frac{\psi_f\,\Delta\theta}{F_{\mathrm{eff}}}\right),\qquad
\Delta h_g = \min\left(f_v\,\Delta t,\ h,\ s_d\,\Delta\theta - h_g\right)
```

$`\Delta\theta`$ は有効間隙率 sy0、$`F_{\mathrm{eff}} = \max(F, K_{sv}\Delta t)`$ で、累積浸透深 $`F`$ は貯留 $`h_g`$ そのものです
(モデルは $`h_g`$ のほかに状態を持ちません)。地下水の更新間隔 dt_gwflow を与えないので、式の時間刻みは Δt です。ga は
$`\psi_f`$ = 1e-4 m で、最初のステップは $`F_{\mathrm{eff}} = K_{sv}\Delta t`$ なので $`\psi_f\Delta\theta + K_{sv}\Delta t`$ = 2.14e-5 m が
浸透し、その後は $`h_g`$ が増えるにつれて $`f_v`$ が $`K_{sv}`$ に近づきます。この式を $`h_g = 0`$、$`h = h_0`$ から $`n`$ ステップ
回した値が ga の解析値で(test_vars.py の ga_step。以下「離散式」)、30 s で $`h_g`$ = 1.2937e-4 m(このときの $`f_v`$ は
$`K_{sv}`$ の 1.15 倍)、60 s で 2.2243e-4 m です。1 ステップの浸透量は $`h`$ と $`s_d\Delta\theta - h_g`$(約 0.2 m)よりずっと
小さいので、$`\min`$ は毎ステップ $`f_v\Delta t`$ を選びます。

**積雪。** 気温 $`T`$ が雪の閾値 snow_t_snow(既定 0 ℃)以下なので降水はすべて雪になり、swe に $`P\Delta t`$ ずつ加わります。
度日法[^hock03]の融雪量([降雨・気象モデルの解説](../../docs/users_guide/forcing_models.md) §4)は

```math
\Delta W_{\mathrm{melt}} = \min\left(\mathrm{SWE},\ D\,\max(T - T_{\mathrm{melt}},\,0)\,\frac{\Delta t}{86400}\right) = 0
```

で、$`T`$ = −5 ℃ が融雪の閾値 $`T_{\mathrm{melt}}`$(既定 0 ℃)より低いので 0 です。

**Log.txt の貯留の列。** 地下水か積雪が有効なケースの Log.txt は、セル平均の $`h`$(S_surf)、$`h_g`$(S_grnd)、
$`h + h_g + \mathrm{swe}`$(S_total)を書きます。閉じた領域で降水がすべて雪になるので

```math
S_{\mathrm{total}}(t) = S_{\mathrm{total}}(0) + P\,t,\qquad S_{\mathrm{total}}(0) = h_0 + \mathrm{swe}_0 = 0.15\ \mathrm{m}
```

です。$`h_g`$ と swe がこの列に入るので、判定 E・F の Log.txt の全行の比較は、$`h_g`$ と swe のセル平均の変化を 14 桁の範囲で捉えます。

**違う値の set。** full では、30 s で $`h_g`$ と swe を $`\delta`$ = 0.01 m 上げても、$`c - h_g`$ は約 0.19 m で $`K\Delta t`$ よりずっと大きく、
浸透は $`K\Delta t`$ のままです。融雪も 0 のままなので、その後の増分は set しないラン(ref)と同じで、60 s では

```math
h_g = h_g^{\mathrm{ref}} + \delta,\qquad
\mathrm{swe} = \mathrm{swe}^{\mathrm{ref}} + \delta,\qquad
h = h^{\mathrm{ref}}
```

です。$`h`$ の更新に入るのは $`\min`$ が選ぶ $`K\Delta t`$ だけなので、$`h`$ は丸めまで同じになります。$`h_g`$ と swe は足し算の
順序が違うので、丸めの分(1e-16 m 程度)だけ違ってよいとします。

ga では $`h_g`$ だけを $`\delta`$ 上げます。累積浸透深 $`F`$ は $`h_g`$ そのものなので、次のステップの浸透量は置き換えた値で決まり、
30 s の $`h_g`$ を使って

```math
\Delta h_g = K_{sv}\left(1 + \frac{\psi_f\,\Delta\theta}{h_g + \delta}\right)\Delta t = 1.3916\times10^{-6}\ \mathrm{m}
```

です。置き換える前の $`h_g`$ で計算すると 1.6036e-6 m で、15 % 大きくなります。閉じた領域で降水はすべて雪なので、各セルの
$`h + h_g`$ は一定で、60 s の $`h + h_g`$ は set しないランより $`\delta`$ だけ多くなります。

**変数表の規則。** 基本の出力 12 個(h、z、pre、e、vv、qq、ux、uy、hmax、vvmax、qqmax、rn)と入力 4 個(h、z、pre、rn)は
どのケースにもあります。地下水が有効なら地下貯留 $`h_g`$(`soil_water__leq-depth`)、積雪が有効なら積雪水量 swe
(`snowpack__liquid-equivalent_depth`)が出力と入力の両方に加わり、土層厚を使う機能(ここでは Green-Ampt)があれば土層厚 sd
(`soil__thickness`)が出力だけに加わります。無効な機能の変数は表になく、get と set は知らない名前と同じエラーになります
(0 の場は返しません)。入力の表に載ること(存在)と set を受理すること(受理)は別ですが、$`h_g`$ の set は地下水が有効なら
どの鉛直のモデルでも受理します(バケツ・Green-Ampt・鉛直のモデルなしは、どれも $`h_g`$ のほかに地下の状態を持たないので、
置き換えても食い違いが残りません)。負の値の set はどちらの変数でも拒否します。
受理した set は、次のステップの冒頭で陸のセルに一度だけ適用する置換です([外部入力が反映される時点](../../bmi/README.md#外部入力が反映される時点))。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`h`$ | 地表の水深 | m |
| $`h_g`$ | 地下貯留(層 1、柱状換算) | m |
| swe | 積雪水量(分布出力 Sw は mm) | m |
| $`K`$ | バケツの浸透能 gw_infil_mmh = 10 mm/h | m/s |
| $`K_{sv}`$ | Green-Ampt の鉛直飽和透水係数 gw_ksv_mmh(既定 10 mm/h) | m/s |
| $`\psi_f`$ | 湿潤前線の毛管圧力水頭 gw_psif(既定 0。ga は 1e-4 m) | m |
| $`\Delta\theta`$ | 水分不足量(= 有効間隙率 sy0 = 0.2) | — |
| $`F`$、$`F_{\mathrm{eff}}`$ | 累積浸透深(= $`h_g`$)と、その正則化 | m |
| $`s_d`$ | 土層厚 sd0 = 1 m | m |
| $`c`$ | バケツの容量 gw_capacity = 0.2 m | m |
| $`P`$ | 降水強度 36 mm/h | m/s |
| $`D`$ | 度日係数 snow_ddf(既定 4 mm/℃/day) | mm/℃/day |
| $`T`$、$`T_{\mathrm{melt}}`$ | 気温 temp0 = −5 ℃、融雪の閾値 snow_t_melt(既定 0 ℃) | ℃ |
| $`\Delta t`$、$`n`$ | 時間刻み 0.5 s、ステップ数 | s、— |
| $`\delta`$ | 違う値の set で足す量 0.01 m | m |
| S_surf、S_grnd、S_total | Log.txt の貯留の列 | m |

## 判定

Run.sh は次の順に回し、どれかが外れると FAIL で止まります。reference との比較(Compare_ref.sh)はありません。

1. `../Scripts/Check_mode.sh serial`(逐次のビルドであること)と `make -s -C ../../bmi`。
2. `python3 ../../bmi/python/test_vars.py --set` が、下の A〜F をすべて満たす。
3. 静的ドライバ `../../bmi/test_encflow_bmi param_full.txt` が終了コード 0 で終わる(下の「静的ドライバ」)。
4. `cmp -s Log_full_noset.txt result_full/Log.txt`: 静的ドライバのランの Log.txt が、Python の set しないラン(E の 1 本目)と
   バイト単位で同じ。
5. bmi-tester が入っていれば `../../bmi/python/check_bmi.sh param_full.txt` が通る。入っていなければ飛ばし、合否に入れない。

**A(none)。** 出力 12・入力 4。$`h_g`$ と swe は出力と入力の表になく、`has` も偽で、get と、0 の配列の set が BmiError に
なる。粗度 rn は入力の表にあり、get が全セルで rn0 = 0.03 と厳密に等しい。rn − 1(負)の set は BmiError、同じ値の set は
受理され、60 s まで進めた後も全セルで rn = 0.03(厳密)。

**B(full。`--set` なので入力に $`h_g`$・swe を数える)。** 出力 14(基本 + $`h_g`$・swe)・入力 6(基本 + $`h_g`$・swe)。
t = 0 で $`\max\lvert \mathrm{swe} - \mathrm{swe}_0\rvert \le 10^{-15}`$ m、全セル $`h_g = 0`$(厳密)。30 s($`n`$ = 60)で

```math
\max\lvert h_g - nK\Delta t\rvert \le 10^{-9}\,nK\Delta t,\qquad
\max\lvert \mathrm{swe} - (\mathrm{swe}_0 + nP\Delta t)\rvert \le 10^{-9}\,\mathrm{swe}_0
```

(右辺は 8.3e-14 m と 1e-10 m)。同じ 30 s の get の場と、番号 0001 の分布出力(1 行目が北なので上下を返し、行 0 が南の BMI の
並びにそろえる。配列の形も一致すること)が

```math
\max\lvert \mathrm{Hg0001} - h_g\rvert \le 6\times10^{-5},\qquad
\max\lvert \mathrm{Sw0001} - 1000\,\mathrm{swe}\rvert \le 6\times10^{-5},\qquad
\max\lvert \mathrm{H0001} - h\rvert \le 6\times10^{-5}
```

(Sw は mm、ほかは m)。60 s で全セル $`h_{\max} \ge h`$、期間最大の要約出力について $`\max\lvert \mathrm{H9999} - h_{\max}\rvert \le 6\times10^{-5}`$ m。

**C(ga)。** 出力 15(基本 + $`h_g`$・swe・sd)・入力 6。sd が全セルで 1.0 と厳密に等しい。t = 0 の検査、30 s の swe の
不等式、分布出力との照合、60 s の $`h_{\max}`$ と H9999 は B と同じ。30 s の $`h_g`$ は、離散式を 60 ステップ回した値
$`h_g^{\mathrm{GA}}`$ と

```math
\max\lvert h_g - h_g^{\mathrm{GA}}\rvert \le 10^{-9}\,h_g^{\mathrm{GA}}
```

(右辺は 1.3e-13 m)。

**D(再 initialize)。** 同じプロセスで none → full → none の順に開いたときの出力の数が [12, 14, 12]。

**E(full、同じ値の set と違う値の set)。** 1 本目は set せずに 60 s まで回し、60 s の $`h_g`$・swe・$`h`$ を控え、Log.txt を
Log_full_noset.txt に写す。2 本目は 30 s で $`h_g`$ と swe を get し、全セル −1 の set がどちらも BmiError、get した値そのものの
set は受理される。60 s で全セル $`h_g \ge h_g(30\ \mathrm{s})`$ と $`\mathrm{swe} \ge \mathrm{swe}(30\ \mathrm{s})`$、Log.txt が 1 本目と
全行一致。3 本目は 30 s で get した $`h_g`$ と swe に全セル $`\delta`$ = 0.01 m を足して set し、60 s で(ref は 1 本目の 60 s の値)

```math
\max\left\lvert h_g - (h_g^{\mathrm{ref}} + \delta)\right\rvert \le 10^{-9}\,\delta,\qquad
\max\left\lvert \mathrm{swe} - (\mathrm{swe}^{\mathrm{ref}} + \delta)\right\rvert \le 10^{-9}\,\delta
```

かつ $`h`$ が全セルで $`h^{\mathrm{ref}}`$ と厳密に等しい。許容 1e-11 m は、足し算の順序による丸めより十分大きく、1 ステップの
増分($`h_g`$ は $`K\Delta t`$ = 1.39e-6 m、swe は $`P\Delta t`$ = 5e-6 m)より十分小さい。

**F(ga、違う値の set と同じ値の set)。** 1 本目は set せずに 60 s まで回し、60 s の $`h_g`$・$`h`$ を控え、Log.txt を
Log_ga_noset.txt に写す。2 本目は 30 s で $`h_g`$・$`h`$ を get し、$`h_g`$ に全セル $`\delta`$ = 0.01 m を足して set して(受理される)、
1 ステップ(Δt)だけ進めて $`h_g'`$・$`h'`$ を get する。離散式の 1 ステップの浸透量を $`\Delta^{\mathrm{GA}}`$($`h_g + \delta`$ と $`h`$ から
求める)として

```math
\max\left\lvert h_g' - (h_g + \delta) - \Delta^{\mathrm{GA}}\right\rvert \le 10^{-9}\,\Delta^{\mathrm{GA}},\qquad
\max\left\lvert (h - h') - \Delta^{\mathrm{GA}}\right\rvert \le 10^{-9}\,\Delta^{\mathrm{GA}}
```

(右辺は 1.4e-15 m)。許容は、足し算の丸め(1e-18 m 程度)より十分大きく、置き換える前の $`h_g`$ で計算した浸透量との差
2.1e-7 m より十分小さい。そのまま 60 s まで進め(ref は 1 本目の 60 s の値)

```math
\max\left\lvert (h + h_g) - (h^{\mathrm{ref}} + h_g^{\mathrm{ref}} + \delta)\right\rvert \le 10^{-9}\,\delta
```

3 本目は 30 s で $`h_g`$ が入力の表にあり、全セル −1 の $`h_g`$ の set が BmiError、get した $`h_g`$ と swe そのものの set は受理され、
Log.txt が 1 本目と全行一致。

**静的ドライバ(Fortran の test_bmi.f90)。** initialize、出力の各変数の単位と格子の問い合わせ、時間の情報が成功し、
格子 0 の大きさが形の積、h の nbytes が 8 × 大きさ。誤用 8 件(ない格子の問い合わせ 2 件、ない名前の get と set、大きさ
違いの get と h・pre の set、過去への update_until)と終了後の update が BMI_FAILURE を返す。最後に
$`\max\lvert u_x\rvert \le (1 + 10^{-12})\max V`$($`V`$ は流速の大きさ)。Run.sh は第 2 引数 `set` を渡さないので、このラン
では set をしない。

## 結果

![結果: Log.txt の貯留と解析値、解析値からの相対のずれ、分布出力と解析値の差](figs/result.webp)

**図 2** (a) full(○)と ga(×)の Log.txt の貯留の t = 0 からの変化と、full の解析値(破線)・ga の離散式(点線)。積雪は
S_total − S_surf − S_grnd から求め、解析値は full と ga で同じです。(b) Log.txt の行の、解析値(ga の $`h_g`$ は離散式)からの
相対のずれ。$`h_g`$ は解析値そのもの、swe は $`\mathrm{swe}_0`$ で割り、判定と同じ正規化です(灰色は許容 1e-9。判定は 30 s の
get の値で行い、Log.txt は使いません)。0 のずれは下端に描きます。(c) 30 s の分布出力と期間最大 H9999(小数 4 桁)の、解析値
(ga の $`h_g`$・$`h`$ は離散式)との差の最大。判定は get の値との差で行います。get の値はファイルに残らないので、30 s の get が
解析値・離散式に相対 1e-9 で合うこと(判定 B・C)を使い、それらで代えて描きます。

| 項目 | 今回の値 | 判定 |
|---|---|---|
| A(none)の出力・入力の数 | 12・4 | 12・4 |
| B(full)の出力・入力の数 | 14・6 | 14・6 |
| C(ga)の出力・入力の数、sd | 15・6、sd = 1.0 | 15・6、sd = 1.0 |
| D(再 initialize)の出力の数 | 12 → 14 → 12 | [12, 14, 12] |
| 30 s の $`h_g`$(full。Log の S_grnd − 解析値) | −3.3e-15 m(相対 4.0e-11) | get で相対 1e-9 |
| 30 s の $`h_g`$(ga。Log の S_grnd − 離散式) | −1.5e-15 m(相対 1.2e-11) | get で相対 1e-9 |
| 30 s の swe(Log から求めた値 − 解析値) | 0(full と ga) | get で 1e-10 m |
| Hg0001 − 解析値 | full 1.7e-5 m(0.0001 と 8.33e-5)、ga 2.9e-5 m(0.0001 と 1.294e-4) | get と 6e-5 |
| Sw0001 − 解析値 | 0(100.3000 mm) | get と 6e-5 |
| H0001 − 解析値 | full 1.7e-5 m(0.0499 と 0.049917)、ga 2.9e-5 m(0.0499 と 0.049871) | get と 6e-5 |
| H9999 − 期間最大 $`h_0`$ | 0(0.0500 m) | $`h_{\max}`$ と 6e-5 |
| E(同じ値の set の前後の Log.txt) | 8 行すべて一致 | 全行一致 |
| E(違う値の set。60 s の $`h_g`$・swe − (ref + 0.01 m)、$`h`$ − ref) | 最大 2.4e-17 m、$`h`$ は 0 | 1e-11 m 以下、$`h`$ は 0 |
| F(違う値の set の次のステップの浸透量 − 離散式) | 最大 2.4e-18 m(浸透量 1.3916e-6 m。置き換える前の $`h_g`$ なら 1.6036e-6 m) | 1.4e-15 m 以下 |
| F(60 s の $`h + h_g`$ − (ref + 0.01 m)) | 最大 6.9e-18 m | 1e-11 m 以下 |
| F(同じ値の set の前後の Log.txt) | 8 行すべて一致 | 全行一致 |
| 静的ドライバ | 出力 14・入力 6、21 × 21、all checks passed | 終了コード 0 |
| 静的ドライバの Log.txt と Python のラン | 同じ(cmp) | バイト単位で同じ |
| bmi-tester | 入っていないので飛ばした | 入っていれば合格 |

- ga の 60 s の $`h_g`$ は 2.2243e-4 m で、full の 1.6667e-4 m より 33 % 多く、差は毛管吸引の項の分です(最初のステップの
  2.14e-5 m を含む)。ga の画面表示は gw_ksv_mmh = 10 mm/h(既定)と gw_psif = 1e-4 m を示します。
- Log.txt の $`h_g`$ のずれは、full の解析値から最大 4.4e-15 m(20 s。相対 8.0e-11)、ga の離散式から最大 3.7e-15 m(40 s。
  相対 2.3e-11)、swe は両方で 1.4e-17 m 以下です。Log の小数 14 桁の丸めの幅 5e-15 m より小さいので、Log からはそれ以上の
  ことは言えません。判定に使う get の値のずれは test_vars.py が表示しません(判定の 1e-9 を満たします)。
- S_total は full と ga のどちらも 0.15 → 0.1506 m で、増分 0.6 mm は 60 s の降水量 36 mm/h × 60 s と Log の 14 桁で一致します。
  S_surf の減少と S_grnd の増加は、full がともに 0.1667 mm、ga がともに 0.2224 mm です。
- none のランの画面表示では S が 0.05 → 0.0506 m で、雨がそのまま地表の水に入ります。result_none/Log.txt は、D の最後の
  initialize が上書きするので t = 0 の行しかありません。
- 全セルが同じ値なので、分布出力との照合はファイルの行の向き(1 行目 = 北)を取り違えても通ります。照合が確かめるのは
  ファイルの値と形です。
- 分布出力は小数 4 桁なので、Hg0001 の 0.0001 は 30 s の $`h_g`$(full 8.33e-5 m、ga 1.29e-4 m)を丸めた値です。ファイルとの
  照合は 5e-5 m(この時刻の $`h_g`$ の 4〜6 割)より細かいずれを見分けません。$`h_g`$ の値そのものは解析値・離散式との不等式が
  見ます。
- $`h`$ は減り続けるので期間最大は初期の 0.05 m のままで、$`h_{\max} \ge h`$ は自明に満たされます。H9999 の照合は、期間
  最大の要約出力が書かれることを確かめます。
- E の同じ値の set は、set が加算になる・単位を取り違えるといった誤りは見つけますが、set が無視されても通ります。違う値の
  set は、set が無視される・加算になる・1 ステップ遅れて効く・毎ステップかけ直されるといった誤りを見つけます(どれも 60 s の
  差が 1 ステップの増分 $`K\Delta t`$ = 1.39e-6 m 以上になります)。
- F の違う値の set は、set を受理しない・置き換えた $`h_g`$ を浸透能に使わない(置き換える前の $`F`$ を持ち続ける)・1 ステップ
  遅れて効く・毎ステップかけ直されるといった誤りを見つけます。置き換える前の $`F`$ を使うと次のステップの浸透量が 2.1e-7 m
  ずれ、遅れて効くと浸透量が 0 に見え、毎ステップかけ直されると 60 s の $`h + h_g`$ が $`\delta`$ からずれます。
- 今回の環境には bmi-tester が入っておらず、適合性の試験は飛ばしました。

## 限界

- 確かめる機能依存の変数は $`h_g`$・swe・sd だけです。浮遊砂・物質濃度・氷厚・溶岩厚(bmi/README.md の表)は確かめません。
- $`h_g`$ の set を受理する構成のうち、確かめるのはバケツと Green-Ampt です。鉛直のモデルなし(側方だけ)の構成と、側方流と
  組んだときの set の後のハロ交換は確かめません。違う値の set は全セルに同じ量を足すので、set の行の向き(南北)の取り違えも
  見つけません。
- ga の $`\psi_f`$ = 1e-4 m は、60 s で吸引の項を $`K_{sv}`$ と同じ桁にするための値で、土性の値(0.05〜0.32 m。
  [地下水の章の推奨値](../../docs/users_guide/gwflow.md#パターン別の推奨値))よりずっと小さくしています。離散式との比較は、
  実装が式のとおりに $`F = h_g`$ で計算することを確かめるもので、連続の Green-Ampt の解(浸透量の時間変化)とは比べません。
  最初のステップの浸透量 $`\psi_f\Delta\theta + K_{sv}\Delta t`$ は正則化 $`F_{\mathrm{eff}}`$ で決まり、時間刻みによります。
- 融雪と雨雪の混合は通りません(−5 ℃ で全量が雪、融雪 0)。モデルそのものの検定は、[検証ケースの一覧](../README.md)の
  地下水・積雪の行のケースが受け持ちます。
- 逐次だけです(Python が読む共有ライブラリは逐次のビルド)。MPI は下の「実行」の手順で手で確かめます。
- ネスト系の格子の変数は [test/bmi_nest](../bmi_nest/)、ダムの量は [test/bmi_dam](../bmi_dam/) が確かめます。

## 実行

```
./Run.sh            # 逐次のみ。bmi/ のビルド、test_vars.py、静的ドライバ、(入っていれば)bmi-tester。約 1 分以下
python3 Fig.py      # 図 1・2 を figs/ に描く(英語は python3 Fig.py en で en/figs/ に)
```

ケースのディレクトリに Makefile はありません(Run.sh が `make -s -C ../../bmi` を呼びます)。bmi-tester を回すには
`pip install bmi-tester bmipy 'pytest<8' 'gimli.units==0.3.*'` で入れます。reference との比較はなく、合否は test_vars.py の
判定、静的ドライバの終了コード、Run.sh の `cmp` が決めます。毎 push の CI(ci.yml)では回さず、夜間の CI(nightly.yml の
bmi ジョブ)が bmi-tester を入れてから `./Run.sh` を回します。

Run_MPI.sh はありません。MPI は手で確かめます: `cd bmi && make clean && make MODE=mpi` の後、このディレクトリで
`mpirun -np N ../../bmi/test_encflow_bmi_mpi param_full.txt` を回し、result_full/Log.txt が逐次の Log と一致することを見ます。
Green-Ampt の $`h_g`$ の set は `mpirun -np N ../../bmi/test_encflow_bmi_mpi param_ga.txt set`(30 s で $`h_g`$・swe などを
同じ値で set する)で、result_ga/Log.txt が逐次の set しないランの Log(Log_ga_noset.txt)と一致することを見ます。

| ファイル | 内容 |
|---|---|
| `Run.sh` | ビルド・試験・比較の一括実行 |
| `param_none.txt`、`param_full.txt`、`param_ga.txt` | 3 つの構成 |
| `Fig.py` | 図 1・2 |
| `Log_full_noset.txt` | E の 1 本目(set しない full)の Log.txt。Run.sh の `cmp` が使う |
| `Log_ga_noset.txt` | F の 1 本目(set しない ga)の Log.txt。F の 3 本目の Log.txt と比べる |
| `result_none/` | none の結果。Log.txt、t = 0 の出力、要約出力(9998・9999)は D の最後のラン(進めずに閉じる)が上書きする |
| `result_full/` | 静的ドライバのランの結果(Python のランの結果を上書きする) |
| `result_ga/` | F の 3 本目(同じ値の set。Log.txt は set しないランと同じ)の結果(土層厚 Sd も出る) |
| `Screen_driver.log` | 静的ドライバの画面出力(変数表・格子情報・判定) |
| `../../bmi/python/test_vars.py` | 判定の本体(A〜F) |
| `../../bmi/test_bmi.f90` | 静的ドライバ `test_encflow_bmi` |
| `../../bmi/python/check_bmi.sh` | bmi-tester の実行 |

## 関連文書

- [bmi/README.md](../../bmi/README.md) の「公開変数」「外部入力が反映される時点」「機能依存の変数」
- [地下水](../../docs/users_guide/gwflow.md)と[地下水モデルの解説](../../docs/users_guide/gwflow_models.md)(§2 バケツ、§3 Green-Ampt)
- [降雨・気象](../../docs/users_guide/forcing.md)の「積雪・融雪」と[降雨・気象モデルの解説](../../docs/users_guide/forcing_models.md)(§4 度日法)
- developer.md §76(動的な変数表と機能依存の状態量の get・set)、§77(粗度係数の set)
- [test/bmi_nest](../bmi_nest/)(ネスト系の変数と格子)、[test/bmi_dam](../bmi_dam/)(ダムの量と外部運転)

## 参考文献

[^green11]: Green, W. H. and Ampt, G. A. (1911): Studies on soil physics, 1. The flow of air and water through soils. *J. Agric. Sci.*, 4, 1–24.
[^hock03]: Hock, R. (2003): Temperature index melt modelling in mountain areas. *J. Hydrol.*, 282, 104–115.
