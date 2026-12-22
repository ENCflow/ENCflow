# 降雨・気象のモデルの解説(降雨・気象の補足)

[降雨・気象の章へ](forcing.md) | [ユーザーガイド目次へ](../users_guide.md)

[降雨・気象の章](forcing.md)の各モデル — 降雨遮断(固定遮断率・初期損失)、
気温と降水の標高補正、可能蒸発散(Hamon・Thornthwaite)、度日法の
積雪・融雪 — の式と既定値の根拠をまとめます。実装は
`src/m_intercept*.f90`、`src/m_meteo.f90`、`src/m_evap.f90`、
`src/m_snow.f90` で、既定値の経緯は developer.md §65・§66 にあります。

**目次**

1. [降雨遮断](#1-降雨遮断)
2. [気温と降水の標高補正](#2-気温と降水の標高補正)
3. [可能蒸発散(Hamon・Thornthwaite)](#3-可能蒸発散hamonthornthwaite)
4. [度日法の積雪・融雪](#4-度日法の積雪融雪)
5. [パラメータと既定値の根拠](#5-パラメータと既定値の根拠)
6. [検証ケース](#6-検証ケース)
7. [結果が変わった変更(以前の版と比べるとき)](#7-結果が変わった変更以前の版と比べるとき)

## 1. 降雨遮断

**固定遮断率(f_icmodel = 1)。** 降水 $`P`$ の一定割合 $`\alpha`$ を損失として
取り除き、残りを後続の雨雪判定へ渡します。樹冠貯留は持ちません。

```math
P_{out} = (1 - \alpha)\,P
```

**初期損失(f_icmodel = 2)。** 降り始めの雨を最大貯留量 $`S_{\max}`$ まで
蓄え、満たされた後は素通しにします。毎ステップ、残容量まで保水して余りを
通します。

```math
\Delta S = \min\!\left(P\,\Delta t,\ S_{\max} - S\right),
\qquad
P_{out} = P - \frac{\Delta S}{\Delta t}
```

樹冠貯留 $`S_{\max}`$ で遮断を表す Rutter・Gash 系の貯留型モデル[^crockford00]の
最簡形で、排水と蒸発の時間発展は蒸発散モジュールに委ねます(`fn_evap` の
蒸発散で樹冠保水が減ると再び遮断できるようになり、蒸発散を使わなければ
空き容量は回復しません)。

**2 段の遮断率(任意)。** 満杯までの遮断率 $`a_1`$(`ic_alpha_fill`)と満杯後の遮断率
$`a_2`$(`ic_alpha_full`)を与えると、満杯まで雨の $`a_1`$ を蓄え、満杯の後は雨の
$`a_2`$ を損失として取り除きます(蓄えない)。1 ステップの雨 $`R = P\,\Delta t`$ と
残容量 $`C = S_{\max} - S`$ について、満杯に要る雨 $`R_f = C/a_1`$ を境に

```math
\Delta S = \begin{cases} a_1 R & (R \le R_f) \\ C & (R > R_f) \end{cases},
\qquad
L = a_2 \max(R - R_f,\ 0),
\qquad
P_{out} = \frac{R - \Delta S - L}{\Delta t}
```

です($`C = 0`$ なら $`R_f = 0`$)。既定の $`a_1 = 1`$・$`a_2 = 0`$ は上の初期損失そのものです。
初期損失と固定遮断率を順に当てる組み合わせ(初期損失の後に固定遮断率:
$`a_1 = 1`$、$`a_2 = \alpha`$)は本モデル独自の組み立てです。同じ式で、貯留関数法の有効雨量の
分離(木村の一次流出率 $`f_1`$・飽和雨量 $`R_{sa}`$[^kimura1961]。累積雨量が $`R_{sa}`$ に達する
までは雨の $`f_1`$ だけが流出に寄与し、以後は全量)も、$`a_1 = 1 - f_1`$、
$`S_{\max} = (1 - f_1) R_{sa}`$、$`a_2 = 0`$ で表せます(満杯に要る累積雨量が
$`S_{\max}/a_1 = R_{sa}`$)。容量は蒸発散でしか回復しないので、出水ごとに
$`R_{sa}`$ を数え直す木村の方法とは、出水の間の回復の仕方が違います。

**既定値の根拠。** $`\alpha`$ = 0.15、$`S_{\max}`$ = 1.5 mm は、Crockford &
Richardson のレビュー(遮断損失は針葉樹林 20〜40 %、広葉樹林 10〜25 %、
草地 5〜10 %。樹冠貯留 0.3〜3 mm)[^crockford00]の広葉樹・混交林の代表値で、
市街地の不透水面の窪地貯留(SWMM の慣用値 1.3〜2.5 mm[^rossman15])とも
同程度です。植生別の目安は章の表にあります。

## 2. 気温と降水の標高補正

一様な気温入力に `f_temp_lapse = 1` を指定すると、標高 $`z`$(m)に対して

```math
T = T_{\mathrm{input}} + \Delta T - \gamma\,(z - z_{T,\mathrm{ref}}),
\qquad
\gamma = \frac{\mathtt{temp\_lapse}}{100}
```

とします。$`z_{T,\mathrm{ref}}`$ は `temp_zref`、$`\Delta T`$ は `tempofs` の
値(省略時 0)です。減率 0.65 ℃/100 m、基準からの標高差 1000 m なら気温は
6.5 ℃ 下がります。分布気温 `fn_tempmap` に減率を重ねる設定は初期化時に
エラーになります(分布気温にも `tempofs` は加算します)。既定 0.65 ℃/100 m は
標準大気の値(経験値)です。

降水の標高補正(`f_prec_lapse = 1`)は、入力の `prec_lapse` を %/100 m から
1/m に換算し、降水の更新時(遮断より前)に次の倍率を掛けます。

```math
F_P = \max\!\left(0,\ 1 + \beta\,(z - z_{P,\mathrm{ref}})\right),
\qquad
\beta = \frac{\mathtt{prec\_lapse}}{10000}
```

$`z_{P,\mathrm{ref}}`$ は `prec_zref` です。10 %/100 m、標高差 500 m なら
倍率 1.5 で、負になる場合は 0 に制限されます。降水補正と積雪の気温評価は、
氷河が有効なら氷面 $`z + h_i`$ を標高に使い、蒸発散の気温評価は地盤高
$`z`$ を使います。

## 3. 可能蒸発散(Hamon・Thornthwaite)

モード 1(一定)・2(月別)・5(時系列)は、可能蒸発散(PET)を直接与えます。
モード 3・4 は、可照時間 $`N`$(時間。太陽赤緯は Cooper の近似[^cooper69])と日平均
気温 $`T`$(℃)から次の式で PET(mm/day)を推算します。

```math
PET_{\text{Hamon}} =
\begin{cases}
0 & (T < 0)\\
0.1651\,\dfrac{N}{12}\,\dfrac{216.7\,e_s}{T + 273.3} & (T \ge 0)
\end{cases},
\qquad
e_s = 6.108\,\exp\!\left(\frac{17.27\,T}{T + 237.3}\right)\ [\mathrm{hPa}]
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
\quad
a = 6.75\times10^{-7}I^3 - 7.71\times10^{-5}I^2 + 1.792\times10^{-2}I + 0.49239
```

Hamon 式は飽和水蒸気密度(Tetens 式)と可照時間だけで推算する気温法です。
式の形と係数 0.1651 は Lu ら[^lu05]の付録 A の Hamon 式(彼らが Hamon[^hamon63] の
方法として挙げる形。$`216.7\,e_s/(T + 273.3)`$ は飽和水蒸気密度 g/m³)に従い、
可照時間の比 $`N/12`$ の 1 乗です。Hamon の 1961 年の論文[^hamon61]は、可照時間の
2 乗に比例する別の形を示しています(要旨による)。気温 0 ℃ 未満で PET = 0 と
するのも Lu らの付録 A の形で、0 ℃ をまたぐと PET は 0 から式の値(可照時間
12 時間で 0.79 mm/day)へ跳びます。Lu らは係数 KPEC = 1.2 を掛けますが、ENCflow は
係数を `evap_kc`(既定 1)に任せます(Lu らと同じ値にするなら `evap_kc` = 1.2)。
Thornthwaite 式[^thornthwaite48]は月平均気温の平年値から熱指数
$`I`$ を作る気候学的な式で、30 日の月・12 時間の日に対する月の値 $`E`$(mm/month)を
30 で割って日割りにしています。26.5 ℃ 以上では Willmott ら[^willmott85]の高温の式を
使います($`I`$ によらない)。2 つの式は 26.5 ℃ でつながらず、月の値は
$`I`$ = 25〜150 で +0.7〜+3.4 mm/month 跳びます($`I`$ = 74.6 で +1.9 mm/month、+1.4 %)。
高温の式は 37.5 ℃ で最大(188.5 mm/month)になり、それより暑いと気温が上がっても
PET が下がります。58.4 ℃ を超えると負になるので、0 で止めます(独自の安全策。
developer.md §27.5)。
どちらも放射・風・湿度を使わない簡便法で、`evap_kc` で校正します。
モード 3・4 は暦日の先頭時刻の気温でその日の PET を評価し、日内は一定です
(日平均気温の系列を推奨)。モード 2〜4 は暦日の替わりをステップの終わりの時刻で
判定するので、替わり目の直前の 1 ステップは新しい日の値で引きます(替わり目ごとに
1 日の蒸発量の $`\Delta t/86400`$ 分の違い。developer.md §27.4)。

**適用順。** PET に `evap_kc` を掛け、mm/day を内部の m/s に換算して、各
ステップで $`PET\,\Delta t`$ に相当する水深を **樹冠保水(貯留型遮断のみ)→
地表水 $`h`$ → 貯留 $`h_{rs}`$(ため池・ダム／湖沼捕捉帯)→ 地下水 $`h_g`$** の
順に差し引きます。各段で存在する水量を上限とし、残った要求だけを次へ
渡します。供給制限以外の乾燥抑制や、SWE からの昇華は扱いません。地表流と
地下水計算の後の状態に作用します。

**地表水の段。** 地表水は水面の面積の分だけ蒸発します(水深から
$`w = \min(h,\ PET\,\Delta t)`$ を引く)。次の段へ渡す要求は、実際に減った体積
$`\Delta V_h`$ をセルの面積(空隙率を掛けた $`g_v A`$)で割った水深だけ減らします。

```math
E_{\mathrm{rest}} = PET\,\Delta t - \frac{\Delta V_h}{g_v A}
```

河道幅も断面形もないセルでは $`\Delta V_h/(g_v A) = w`$ です。河道幅のセルでは
$`w \times`$ wfrac(河道の水面だけが地表水から蒸発し、河道の外の陸の部分は
貯留・地下水から)、断面形 σ のセルでは矩形換算水深の差 × wfrac(今の水面幅の
外の河岸の分も次の段へ)になります。セルの中の陸の部分と河岸の蒸発散を、
セルで共有する貯留・地下水から引く独自の簡略化です(developer.md §27.1)。

**地下水の段。** 要求は空隙の面積あたりの水深なので、家屋の空隙率(fn_gv)のセルでは、家屋のあいだの地面から
蒸発するとして gv 倍のセルの水深に直し、地下の貯留(セルの面積あたり)から引きます(家屋の下の土は蒸発しません。
developer.md §148.7)。空隙率のないセルでは要求のまま引きます。

**土の乾き具合による抑制(evap_hglim)。** `evap_hglim`($`h_{lim}`$)を与えると、
地下水の段の要求に水分ストレス係数 $`K_s`$ を掛けます。

```math
E_g = K_s\,E_{\mathrm{rest}},\qquad K_s = \min\left(1,\ \frac{h_g}{h_{lim}}\right)
```

ステップの中では要求の速さ $`E`$ を一定として $`dh_g/dt = -E\,K_s(h_g)`$ を厳密に
解きます。$`h_g \ge h_{lim}`$ の間は速さ $`E`$ で線形に減り、下回ると、そこからの
時間を $`t`$ として $`h_g(t) = h_{lim}\exp(-E\,t/h_{lim})`$ の形で指数的に減ります
(時定数 $`h_{lim}/E`$)。この形は FAO-56[^allen98] の水分ストレス係数
$`K_s = (TAW - D_r)/((1-p)\,TAW)`$ で、残りの有効水分 $`TAW - D_r`$ を $`h_g`$、
$`(1-p)\,TAW`$ を $`h_{lim}`$ と読んだもので、HBV の土壌水分による蒸発散の低減
(LP)[^bergstrom95] と同じ線形の低減です。`evap_kc` を作物係数 $`K_c`$ と読めば、
FAO-56 の $`K_s K_c ET_0`$ と同じ組み立てになります。

$`h_{lim}`$ の目安は、根群域の有効水分量 $`TAW = 1000(\theta_{FC} - \theta_{WP})Z_r`$
(mm。$`\theta_{FC}`$・$`\theta_{WP}`$ は圃場容水量・しおれ点の体積含水率、
$`Z_r`$ は根の深さ m)と消耗率 $`p`$(多くの作物で 0.5 前後)から
$`(1-p)\,TAW`$ で作れます[^allen98]。ただし ENCflow の $`h_g`$ は層 1 全体の貯留で
鉛直の分布を持たないので、$`h_{lim}`$ は根の深さや土の保水性を直接表すものでは
ありません。雨の直後に表層だけが湿っている状態や、裸地の蒸発と植物の蒸散の違いも
表せません。乾季の流量の観測などで校正する値として扱ってください(既定値なし。
未指定なら抑制なし = 従来の供給制限のみ)。

対照として、MODFLOW の EVT パッケージ[^harbaugh05] は地下水面の深さで線形に
減らします(消散深さ)。ENCflow では Green-Ampt の浸透が $`h_g`$ を「上からしみ込んだ
水」、側方流が「底からの地下水面」として読むので、深さを使う形は採っていません
(developer.md §27.2)。

**既定値の根拠。** モード 1 の既定 3 mm/day は、温帯湿潤気候の暖候期の
基準蒸発散(FAO-56[^allen98] の $`ET_0`$ で 3〜5 mm/day)の下寄りで、日本の
年平均(2〜2.5 mm/day)より大きく夏季(4〜5)より小さい中庸です。季節を
通す計算ではモード 2〜4 を使ってください(月別値・緯度・平年気温は与件
なので既定はありません)。

## 4. 度日法の積雪・融雪

遮断後の降水を雨と雪へ分け、雪を積雪水量 SWE として蓄えます。
$`T \le`$ `snow_t_snow` は全雪、$`T \ge`$ `snow_t_rain` は全雨で、その間は
線形混合です(閾値は `snow_t_rain ≥ snow_t_snow`。同値ならその温度以下が
全雪、超えると全雨)。分離後の雨だけが降雨として地表へ入ります。

雪を加えた後の SWE を上限に、各ステップの融雪量(mm。$`\Delta t`$ は秒)は

```math
\Delta W_{\mathrm{melt}} = \min\left(\mathrm{SWE},\
\mathtt{snow\_ddf}\,\max(T - \mathtt{snow\_t\_melt},\,0)\,
\frac{\Delta t}{86400}\right)
```

です。度日法[^hock03]は気温だけで融雪を推算する簡便法で、放射・風・雨に
よる融解は度日係数に押し込みます。内部では m に換算し、空隙率と有効な
河道幅の面積換算を経て地表水 $`h`$ に直接加えます(融雪水は降雨強度
`pre` には含めません)。たとえば `snow_ddf` = 4、融雪閾値より 3 ℃ 高い
気温、$`\Delta t`$ = 3600 s なら融雪要求は 0.5 mm で、SWE が 0.2 mm しか
なければ融雪量は 0.2 mm です。再凍結、雪内の雨水保持、昇華は扱いません。

**既定値の根拠。** `snow_ddf` = 4 mm/℃/day は Hock の集計(雪 2.5〜6 が
多数。森林で小、開放地で大)[^hock03]の中央で、日本の山地流域の融雪出水の
慣用値 3〜5 の中庸です。雨雪の閾値 0〜2 ℃ は、湿球温度 1 ℃ 前後で雨雪が
切り替わる観測に基づく慣用値です。型別の目安は章の表にあります。

## 5. パラメータと既定値の根拠

根拠欄の分類語の意味は[既定値の根拠の読み方](../users_guide.md#既定値の根拠の読み方)を参照してください。

| パラメータ | 既定 | 意味 | 根拠 |
|---|---:|---|---|
| ic_alpha | 0.15 | 固定遮断率 $`\alpha`$ | **文献値** 広葉樹・混交林の遮断損失 10〜25 %[^crockford00] |
| ic_smax_mm | 1.5 mm | 初期損失の最大貯留 $`S_{\max}`$ | **文献値** 樹冠貯留 0.3〜3 mm[^crockford00]。市街地の窪地貯留 1.3〜2.5 mm[^rossman15]と同程度 |
| ic_alpha_fill | 1 | 満杯までの遮断率 $`a_1`$(0 < $`a_1`$ ≤ 1。与えたときだけ 2 段の遮断率) | **方式** 1 は従来の初期損失 |
| ic_alpha_full | 0 | 満杯後の遮断率 $`a_2`$(0 ≤ $`a_2`$ ≤ 1) | **方式** 0 は満杯後の素通し(従来の初期損失) |
| temp_lapse | 0.65 ℃/100 m | 気温減率 | **慣用値** 標準大気の気温減率 |
| prec_lapse | 0 | 降水の増率 | **与件** 既定は補正なし |
| evap0 | 3 mm/day | 一定 PET | **文献値** 温帯湿潤の暖候期 $`ET_0`$ 3〜5 の下寄り[^allen98] |
| evap_kc | 1 | PET の換算係数 | **校正量** パン係数・作物係数に相当 |
| evap_hglim | なし(未指定で抑制なし) | 土の乾き具合による抑制を始める地下の貯留量 $`h_{lim}`$ | **与件・校正量** $`(1-p)\,TAW`$[^allen98] を目安に、乾季の流量の観測で校正 |
| snow_t_snow / snow_t_rain | 0 / 2 ℃ | 雨雪判定の閾値 | **慣用値** 湿球温度 1 ℃ 前後で切り替わる観測に基づく慣用の範囲 |
| snow_t_melt | 0 ℃ | 融雪の閾値 | **慣用値** 度日法の標準 |
| snow_ddf | 4 mm/℃/day | 度日係数 | **文献値** 雪 2.5〜6 の中央[^hock03]。日本の山地流域の慣用値 3〜5 の中庸 |

**既定値を見直すときの手がかり**

- 遮断率・樹冠貯留は林相(針葉樹・広葉樹・落葉期)で変わります。
  Crockford & Richardson のレビュー[^crockford00]に林相別の範囲が
  あります。
- 気温減率は近傍の気象官署・アメダス 2 地点の標高差から直接求められ
  ます(季節で 0.5〜0.7 ℃/100 m)。
- 一定 PET は FAO-56[^allen98]の Penman–Monteith を月平均気象で評価した
  値に、Hamon・Thornthwaite(§3)を使うなら係数 evap_kc で水収支
  (年流出高)に合わせます。
- 度日係数は、積雪深計・衛星の積雪域の消長に合わせて校正するのが
  常道で、Hock のレビュー[^hock03]に地域別の値の集計があります。

## 6. 検証ケース

- [test/icevap](../../test/icevap/): 固定遮断率・初期損失・一定蒸発散について、最小入力と既定値を明示した入力の同値を検定。
- [test/sfzone](../../test/sfzone/): 初期損失の 2 段の遮断率(木村の f1・R_sa と、初期損失の後の固定遮断率)と固定遮断率を通した有効雨量が閉じた形 $`(1 - a_1)\min(R, R_f) + (1 - a_2)\max(R - R_f, 0)`$ に一致(固定遮断率は $`a_1 = a_2 = \alpha`$)、遮断率・最大貯留の分布ファイルと一様指定のビット一致、樹冠貯留が満ちる途中の保存 → 再開、保存に樹冠貯留のファイルがないときの停止。
- [test/prmap](../../test/prmap/): 降雨分布(prtype = 3)と固定遮断率の併用で、遮断が分布を作り直したときに 1 回だけ掛かること(流出率 0.75 の構成と Log.txt がビット一致)と、フレームの途中の保存 → 再開が中断なしの計算と一致すること。
- [test/evapdry](../../test/evapdry/): 土の乾き具合による抑制。平らな閉領域で、雨の後の地下の貯留が $`dh_g/dt = -E\min(1, h_g/h_{lim})`$ の解析解に丸めの範囲で一致。
- [test/petmelt](../../test/petmelt/README.md): Hamon・Thornthwaite の式と月別の値の可能蒸発散(§3)と度日法の融雪(§4)。平らな閉領域の水深と積雪水量が、暦日と気温をステップの終わりの時刻で評価する規則どおりの積算に丸めの範囲で一致し、連続に評価した解とのずれが $`\Delta t`$ に比例する上限の内にあること。式の境目(Hamon 式の 0 ℃、Thornthwaite 式の 26.5 ℃)ちょうどの日に使う側と、Thornthwaite 式の高温の式・58.4 ℃ を超えたときの 0 も確かめる。
- [test/frost](../../test/frost/): 一定気温による凍結指数の増加と浸透抑制を解析値と比較。
- [test/chichibu](../../test/chichibu/): 実地形流域への一様降雨の回帰ケース。

## 7. 結果が変わった変更(以前の版と比べるとき)

同じ入力でも、次の日付より前の版では結果が違います。以前に回した結果と比べるときの手がかりに、気象外力の章の
主な変更を挙げます(新しい順)。

| 日付 | 変わったこと | 結果への影響 | 開発記録 |
|---|---|---|---|
| 2026-12-22 | 可能蒸発散の Hamon 式(`f_evmodel = 3`)を気温 0 ℃ 未満で 0 にし、Thornthwaite 式(`f_evmodel = 4`)の 26.5 ℃ 以上に Willmott らの高温の式を使う([§3](#3-可能蒸発散hamonthornthwaite)) | Hamon 式で暦日の先頭の気温が 0 ℃ 未満の日がある計算(それまではその日も式の値で蒸発した)と、Thornthwaite 式で 26.5 ℃ 以上の日がある計算(それまでは 26.5 ℃ 未満の式をそのまま使い、熱指数 $`I`$ が大きいほど高温の値が大きかった。新しい値は $`I`$ = 74.6 の 35 ℃ で 13.5 %、$`I`$ = 125 の 30 ℃ で 15 % 小さい) | §27.5 |
| 2026-12-21 | 降水の時系列(`prval`。`prtype` = 1 の強度、`prtype` = 2 の倍率)の最後の時刻ちょうどの値を、最後の値にする([章の降水](forcing.md#降水list_precip)) | 系列の最後の時刻が降水の更新(`dt_prupdate` ごと)の時刻に重なり、最後の値が 0 でない計算。それまではその時刻の値が 0 になり、その更新から次の更新までの雨(`prtype` = 2 は倍率)が 0 だった | §88.6 |
| 2026-12-21 | 再開(`f_state_restore = 1`)の初めの降水(`prtype` = 1・2)を、最後の更新の時刻で作る([再開の章](restart.md#中断なしランとの一致)) | 保存の時刻が `dt_prupdate` の更新の境目でない計算の再開(降水が時間で変わる場合)。それまでは再開の時刻で作り直して次の更新までその値を持ったので、中断なしランと違った | §7.8 |
| 2026-10-29 | 流出率 `runoff_rate` を、どの `prtype` でも水収支へ渡す降水強度と出力 Pr の両方に掛け、出力 Pr を水収支に入る降水の mm/h にする([章の降水](forcing.md#降水list_precip)) | `runoff_rate` に 1 以外を与えた計算と、`prtype` = 3 で降水強度の分布(`f_out_pre = 1`)を出す計算。それまでは `prtype` = 1・2 では出力 Pr だけに掛かって水収支には効かず、`prtype` = 3 では水収支だけに掛かって出力 Pr はファイルの値のままだった(`dt_mapunit` が 60 分でなければ mm/h でもなかった) | §88.5 |
| 2026-10-27 | 分布ファイルの時間の指定を直す: `dt_mapunit` の数値を分として読み(それまでは秒)、`dt_mapunit_c` を効かせ、`dt_maplist_c` をフレームの間隔と積算の時間に効かせる。`prtype` = 3 のフレームを、`dt_maplist` の境界のステップで切り替える([章の降水](forcing.md#降水list_precip)) | `dt_mapunit`・`dt_mapunit_c`・`dt_maplist_c` を与えた計算(`prtype` = 2・3)と、`prtype` = 3 で `dt_maplist` のステップ数が `dt_prupdate`(既定 1 分)のステップ数で割り切れない計算。それまでは `dt_mapunit = 60` で雨が 60 倍、`dt_maplist_c` を与えると雨が 60 分の 1 になり、`dt_mapunit_c` は効かなかった。フレームは両者の公倍数のステップでしか切り替わらなかった(dt = 7 s・`dt_maplist` = 60 分で、毎時のはずの切替が約 9 時間ごと) | §88.2・§88.4 |

開発記録の § は docs/developer.md の節です。

## 参考文献

[^crockford00]: Crockford, R. H. and Richardson, D. P. (2000): Partitioning of rainfall into throughfall, stemflow and interception: effect of forest type, ground cover and climate. *Hydrol. Process.*, 14, 2903–2920.
[^rossman15]: Rossman, L. A. (2015): Storm Water Management Model User's Manual Version 5.1. US EPA, EPA/600/R-14/413b.(窪地貯留の慣用値)
[^hamon61]: Hamon, W. R. (1961): Estimating potential evapotranspiration. *J. Hydraul. Div. ASCE*, 87(HY3), 107–120.(式の形は要旨による。要旨は検索結果で確認し、本文と係数は未照合)
[^lu05]: Lu, J., Sun, G., McNulty, S. G. and Amatya, D. M. (2005): A comparison of six potential evapotranspiration methods for regional use in the southeastern United States. *J. Am. Water Resour. Assoc.*, 41(3), 621–633.(付録 A の Hamon 式と、0 ℃ 未満で 0 とする扱いで確認)
[^hamon63]: Hamon, W. R. (1963): Computation of direct runoff amounts from storm rainfall. *Int. Assoc. Sci. Hydrol. Publ.*, 63, 52–62.(書誌は Lu ら 2005 の文献表による。本文は未照合)
[^cooper69]: Cooper, P. I. (1969): The absorption of radiation in solar stills. *Solar Energy*, 12(3), 333–346.(本文は未照合)
[^thornthwaite48]: Thornthwaite, C. W. (1948): An approach toward a rational classification of climate. *Geogr. Rev.*, 38, 55–94.
[^willmott85]: Willmott, C. J., Rowe, C. M. and Mintz, Y. (1985): Climatology of the terrestrial seasonal water cycle. *J. Climatol.*, 5, 589–606.(NASA の報告書 N84-17729(NASA の研究費 NAG 5-107 の最終報告、1984)に収められた原稿で、高温の式と 26.5 ℃・0 ℃ の境目、「計算は日ごと」の記述を確認。刊行版は未照合)
[^allen98]: Allen, R. G., Pereira, L. S., Raes, D. and Smith, M. (1998): Crop Evapotranspiration: Guidelines for Computing Crop Water Requirements. *FAO Irrigation and Drainage Paper*, 56.
[^hock03]: Hock, R. (2003): Temperature index melt modelling in mountain areas. *J. Hydrol.*, 282, 104–115.
[^bergstrom95]: Bergström, S. (1995): The HBV model. In: Singh, V. P. (ed.), *Computer Models of Watershed Hydrology*, Water Resources Publications, 443–476.
[^kimura1961]: 木村俊晃 (1961): 貯留関数法による洪水流出追跡法. 建設省土木研究所.(一次流出率・飽和雨量による有効雨量の分離。書誌はウェブ検索の結果による。本文は未照合)
[^harbaugh05]: Harbaugh, A. W. (2005): MODFLOW-2005, the U.S. Geological Survey modular ground-water model — the Ground-Water Flow Process. *U.S. Geological Survey Techniques and Methods*, 6-A16.
