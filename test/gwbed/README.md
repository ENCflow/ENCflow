# test/gwbed — 河床交換能(f_gwbed)の上限形と漏水係数形を、離散の式の解析値と比べる

[English](en/README.md)

河道マスクのセルで地表の水と地下水の交換を絞る河床交換能(`&list_gwflow` の `f_gwbed`)の検定です。上限形
(`f_gwbed = 1`)の側方の流量の上限・遮断・鉛直の浸透能の置き換えと、漏水係数形(`f_gwbed = 2`)の側方の直列抵抗・
鉛直の浸透とつながりを、解析的に答えの決まる 5 つの配置で離散の式の解析値と比べ、全項目が許容の 0.41 倍以内に
収まります(構成 1 の地下貯留の領域平均は Log の全 14 桁が解析値)。式は
[地下水モデルの解説 §9](../../docs/users_guide/gwflow_models.md#9-河床交換能f_gwbed--12)、パラメータは
[地下水の章](../../docs/users_guide/gwflow.md#河床交換能f_gwbed12list_gwflow_bed)にあります。

構成 1 は reference との回帰(Log.txt のビット一致)も兼ねます。洪水による河岸貯留を解析解と比べる検定は
[test/gwbank](../gwbank/README.md) です。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 平面、構成 1・2・4 の断面、構成 3・5 の柱、P2 のセルのエッジ](figs/setup.webp)

**図 1** 配置。(a) 平面。[堤内地・河道・堤内地] の 3 行を領域外の行(4・8)で区切って 3 組並べます。太線は堤防
(河道と堤内地の境)、P1・P2 はプローブです。(b) 構成 1・2・4 の 1 組の断面。河道は堤内地より 3 m 低く、天端 +2 m の
堤防が地表の水を隔てるので、水は地下を通ってだけ河道と堤内地の間を移ります。矢印は鉛直の浸透(堤内地は K_sv、
河道は河床)と側方の流れです。(c) 構成 3・5 の柱。平坦で堤防も側方の流れもなく、浸透の速さだけを比べます。破線は
構成 5 のつながりの深さ M です。(d) P2 のセルの 8 方向のエッジ。河道との間は軸 1 本と斜め 1 本(太線)で、領域外へ
向かう斜めの通過幅は軸のエッジに振り替えられます。

| 項目 | 値 |
|---|---|
| 領域・格子 | 2 × 11 セル、Δx = Δy = 2 m。行 4・8 は領域外。有効なセルは 18(堤内地 12、河道 6) |
| 地形 | 構成 1・2・4: 堤内地 z = 0 m、河道(行 2・6・10。`rw = 1`)z = −3 m、堤防 `bank0 = 2`(堤内地基準。`f_bank_datum = 1`)。構成 3・5: 平坦(z = 0)、堤防なし |
| 土層 | 土層厚 `sd0 = 1` m、比湧水量 `sy0 = 0.2`(地下貯留の容量 0.2 m)、底は不透水 |
| 境界 | 領域の縁と領域外の行は無流束 |
| 初期 | 一様な水深 h0(構成 1・2・4: 1.2 m、構成 3: 0.1 m、構成 5: 0.5 m)、地下貯留 0 |
| 鉛直の浸透 | Green-Ampt(`gw_psif = 0` で浸透能が一定)。構成 1・2・4: `gw_ksv_mmh = 36000`(1e-2 m/s)、構成 3: 36(1e-5 m/s) |
| 側方の流れ | 構成 1・2・4: `f_gwlateral = 1`、`gw_ksh_mmh = 360000`(0.1 m/s。Darcy の流量が上限を大きく超えるように大きくする)。構成 3・5: なし |
| 斜めの配分 | `gw_diagratio` = 1/3、`f_gw_opening` = 1(どちらも既定) |
| 時間刻み・計算時間 | 構成 1・2・4: dt = 0.25 s、1800 s。構成 3: 0.5 s、3600 s。構成 5: 0.5 s、7200 s。地下水も毎ステップ |
| 出力 | Log.txt(地表水・地下貯留・合計の領域平均。`f_disp_debug = 1` で全桁)とプローブ(5 桁)を、構成 1・2・4 は 100 s、構成 3・5 は 300 s ごと |

| 構成 | パラメータ → 結果 | `f_gwbed` | 河床の値 | 確かめること | 判定の項目 |
|---|---|---|---|---|---|
| 1 得水 | `param.txt` → result | 1(上限形) | k_bed = 3600 mm/h(1e-3 m/s) | 堤内地から河道への側方の流量が上限に律速される | 1〜4、回帰 |
| 2 遮断 | `param_lined.txt` → result_lined | 1 | k_bed = 0 | 河道のセルが地下と切り離される | 1〜4 |
| 3 鉛直 | `param_vert.txt` → result_vert | 1 | k_bed = 3.6 mm/h | 河道のセルの浸透能が k_bed に置き換わる | 1・5 |
| 4 漏水・側方 | `param_leak.txt` → result_leak | 2(漏水係数形) | K_b = 7200 mm/h、λ = 86.4 1/日(M = 2 m) | 側方の Darcy 流量に直列抵抗の係数が掛かる | 1・6・7 |
| 5 漏水・鉛直 | `param_leakvert.txt` → result_leakvert | 2 | K_b = 36 mm/h、λ = 1.728 1/日(M = 0.5 m) | 切り離された河川の浸透と、つながった後の補給(全セルが河道。`rw_all.txt`) | 1・8 |

3 組の縦列を同じにするのは、MPI の帯の境が河道と堤内地の間のエッジを横切るようにするためです(np = 4 など)。

## 理論

**上限形(構成 1〜3)。** 河川と帯水層の交換は、MODFLOW の RIV パッケージ[^harbaugh05]のように河床のコンダクタンスを
通る Darcy 流として表すのが標準です。上限形はその代わりに、河道のセルに単位面積あたりの交換能 $`k_{bed}`$ を与え、
鉛直の浸透能を置き換え、河道と非河道のセルの間のエッジの側方の流量を両向きに頭打ちにします(ENCflow 独自の簡略化)。

```math
f_v = \min\left(k_{bed}\,\Delta t,\ h,\ \mathrm{cap} - h_g\right),
\qquad
\lvert q_k \rvert \le k_{bed}\,L_k\,h_e,
\qquad
\mathrm{cap} = s_d\,s_y
```

**構成 1 の得水。** 堤内地は約 20 s で飽和し(浸透能 1e-2 m/s で容量 0.2 m)、以後は毎ステップ、側方に失った分を
次のステップの浸透で地表の水から補うので、側方の計算の時点では常に飽和しています(界面の飽和帯厚 $`h_e = s_d`$)。
河道のセルも 100〜200 s の間に飽和し、以後の流入はそのまま地表へ湧き出します。$`K_{sh}`$ を大きくして Darcy の流量が
上限を大きく超えるようにしてあるので(1800 s でも 6 倍以上。結果の節)、エッジの流量は上限 $`k_{bed} L_k s_d`$ に等しく
なります。各堤内地のセルは軸 1 本と斜め 1 本で河道に接し、各河道のセルは両側から 4 本で受けます。

```math
\lambda' = \frac{k_{bed}\,s_d\,(L_{\mathrm{ax}} + L_{\mathrm{diag}})}{A} = 5.345 \times 10^{-4}\ \mathrm{m/s},
\qquad
\frac{dh_{\mathrm{bank}}}{dt} = -\lambda',
\qquad
\frac{dh_{\mathrm{chan}}}{dt} = +2\lambda'
```

通過幅は ENC 本体と同じ 8 方向の配分で[^tada26]、斜めの通過幅は $`L_{\mathrm{diag}} = (d/2)\sqrt{\Delta x^2 + \Delta y^2}`$ =
0.4714 m($`d`$ = `gw_diagratio`)です。軸のエッジには、両端のセルで領域外へ向かう斜め 1 本ずつの通過幅が振り替えられ
(`f_gw_opening = 1`。振り替えの規則は ENCflow 独自)、$`L_{\mathrm{ax}} = (1 - d + d/2)\Delta y`$ = 1.6667 m です。
$`A = \Delta x \Delta y`$ = 4 m² はセルの面積です。

出力の時点では、堤内地の地下貯留にはそのステップの側方の損失 $`\lambda' \Delta t`$ がまだ補われずに欠けています。
地下貯留の領域平均は一定で、合計の水は保存されます。

```math
h_{g,\mathrm{bank}} = \mathrm{cap} - \lambda'\,\Delta t = 0.2 - 1.33629 \times 10^{-4},
\qquad
h_{g,\mathrm{chan}} = \mathrm{cap},
\qquad
S_{\mathrm{grnd}} = \frac{12\,h_{g,\mathrm{bank}} + 6\,h_{g,\mathrm{chan}}}{18} = 0.19991091370052
```

**構成 2(遮断)。** $`k_{bed} = 0`$ では河道のセルの鉛直の浸透も側方の交換もなく、河道の $`h_g = 0`$・$`h = 1.2`$ m が
全時間変わらず、飽和後の $`S_{\mathrm{grnd}} = 12 \times 0.2/18`$ です。`f_gwbed = 0` なら堤内地の地下水が河道へ流れて
湧き出すので、この不変が遮断の検定になります。

**構成 3(鉛直の置き換え)。** 3600 s の間、地表の水と容量の残りはどのセルでも $`K \Delta t`$ より大きいので、浸透は
$`K \Delta t`$ のままで、堤内地 12 セルの $`K_{sv}`$ と河道 6 セルの $`k_{bed}`$ の平均で地下貯留が増えます。

```math
S_{\mathrm{grnd}}(t) = \frac{12\,K_{sv} + 6\,k_{bed}}{18}\,t = \frac{12 \times 10^{-5} + 6 \times 10^{-6}}{18}\,t = 7 \times 10^{-6}\,t\ \mathrm{m}
```

**漏水係数形の側方(構成 4)。** 河道と非河道のセルの間のエッジの Darcy 流量に、帯水層 $`\Delta s_k/K_{sh}`$ と河岸の層
$`1/\lambda`$ の直列抵抗の係数 $`f`$ を掛けます。$`d_\perp`$ は界面の法線方向の格子間隔で、正方格子では軸と斜めの
リンクがどちらも $`\Delta y`$ = 2 m です(この割り付けは ENCflow 独自。$`a = K_{sh}/\lambda`$ は Hall & Moench[^hall72] の
streambank leakance と同じ意味)。

```math
q_k = f\,K_{sh}\,h_e\,\frac{H_c - H_n}{\Delta s_k}\,L_k,
\qquad
f = \frac{\lambda\,d_\perp}{\lambda\,d_\perp + K_{sh}} = \frac{10^{-3} \times 2}{10^{-3} \times 2 + 0.1} = \frac{1}{51}
```

河道のセルの地下水面は初め河床から 1 m(< M = 2 m)で、つながった河川として最初のステップで地表の水から満たされます。
堤内地が飽和した後は、飽和したセルの全水頭が地表の水位 $`z + h`$ になり、堤内地と河道の全水頭の差 $`\Delta`$ に
比例して各堤内地のセルが $`c\,\Delta\,\Delta t`$ を失い、河道は 2 セル分を受けて湧き出します。$`\Delta`$ は毎ステップ
等比で減ります。

```math
c = \frac{f\,K_{sh}\,s_d}{A}\left(\frac{L_{\mathrm{ax}}}{\Delta y} + \frac{L_{\mathrm{diag}}}{\Delta s_{\mathrm{diag}}}\right) = 4.902 \times 10^{-4}\ \mathrm{s^{-1}},
\qquad
\Delta_{n+1} = \Delta_n\,(1 - 3c\,\Delta t)
```

Log の $`\mathrm{cap} - S_{\mathrm{grnd}}`$ は、そのステップの堤内地の損失の平均 $`(2/3)\,c\,\Delta t\,\Delta_n`$ で、同じ比で
減ります。プローブの水深から作る $`3 + h_{\mathrm{bank}} - h_{\mathrm{chan}}`$ は、河道にそのステップの湧出 $`2c\,\Delta t\,\Delta_n`$ が
入った後の値なので $`\Delta_n (1 - 2c\,\Delta t)`$ です。

**漏水係数形の鉛直(構成 5)。** 河道のセルの地下水面の河床からの深さ $`d_w`$ が $`M = K_b/\lambda`$ より深い間は切り離された
河川で、RIV の頭打ちの柱状量版 $`\lambda(h + M) = K_b + \lambda h`$ で浸透します。$`M`$ 以内(つながった河川)では、浸透能に
よらず地表の水で満たします(ENCflow 独自の簡略化)。

```math
f_v =
\begin{cases}
\min\left(h,\ \mathrm{cap} - h_g\right) & (d_w \le M)\\
\min\left((K_b + \lambda h)\,\Delta t,\ h,\ \mathrm{cap} - h_g\right) & (d_w > M)
\end{cases}
\qquad
d_w = \frac{\mathrm{cap} - h_g}{s_y}
```

切り離された間は $`h_{n+1} + M = (h_n + M)(1 - \lambda \Delta t)`$ なので、陽解法の厳密解が漸化式から閉じた形で書けます。
全セルが同じ柱なので、地下貯留の領域平均は 1 本の柱の $`h_g`$ です。

```math
h_n = (h_0 + M)\,(1 - \lambda\,\Delta t)^n - M,
\qquad
h_{g,n} = h_0 - h_n,
\qquad
\text{つながる条件}\ \ h_g \ge \mathrm{cap} - M\,s_y = 0.1\ \mathrm{m}
```

| 記号 | 意味 | 単位 |
|---|---|---|
| $`h`$, $`h_g`$ | 地表の水深と、地下貯留(水の高さに換算した量) | m |
| $`s_d`$, $`s_y`$, $`\mathrm{cap}`$ | 土層厚(1)、比湧水量(0.2)、地下貯留の容量(0.2) | m, —, m |
| $`k_{bed}`$ | 上限形の河床交換能 | m/s |
| $`K_{sv}`$, $`K_{sh}`$ | 鉛直の浸透能と側方の飽和透水係数(0.1) | m/s |
| $`K_b`$, $`\lambda`$, $`M`$ | 漏水係数形の河床層の透水係数、漏水係数、つながりの深さ $`K_b/\lambda`$ | m/s, 1/s, m |
| $`f_v`$, $`h_e`$ | 1 ステップの鉛直の浸透量と、界面の飽和帯厚 | m |
| $`q_k`$, $`L_k`$, $`\Delta s_k`$ | エッジ $`k`$ の流量・通過幅・中心間距離 | m³/s, m, m |
| $`d`$ | 斜めのエッジへ配る割合(`gw_diagratio` = 1/3) | — |
| $`\lambda'`$ | 構成 1 の堤内地 1 セルの地表の水の減る速さ | m/s |
| $`f`$, $`c`$, $`d_\perp`$ | 構成 4 の直列抵抗の係数、水頭差の減る率の係数、界面の法線方向の格子間隔(2) | —, 1/s, m |
| $`H`$, $`\Delta`$ | 全水頭と、堤内地と河道の全水頭の差 | m |
| $`d_w`$ | 河道のセルの地下水面の河床からの深さ | m |
| $`S_{\mathrm{grnd}}`$, $`S_{\mathrm{total}}`$ | 地下貯留と、地表水と合わせた水の領域平均 | m |
| $`\Delta t`$, $`A`$ | 時間刻みとセルの面積(4) | s, m² |

## 判定

`Check_gwbed.py` は各構成の Log.txt(全桁)とプローブ(5 桁)を読みます。$`t_n`$ は Log の記録の時刻、$`S_0`$ は初期の
水深(1.2・0.1・0.5 m)、$`\lambda'`$・$`c`$ などは理論の節の値を同じ式で計算したものです。

**1. 水の保存**(全構成)。Log の全行で $`\lvert S_{\mathrm{total}}(t_n) - S_0 \rvert \le 10^{-12} S_0`$ です。

**2. 飽和後の地下貯留**(構成 1・2)。$`t_n \ge 300`$ s の行で、理論の値 $`S_{\mathrm{grnd}}^{\mathrm{an}}`$(構成 2 は
$`\lambda' = 0`$、$`h_{g,\mathrm{chan}} = 0`$)と比べ、$`\lvert S_{\mathrm{grnd}}(t_n) - S_{\mathrm{grnd}}^{\mathrm{an}} \rvert \le 10^{-12} S_{\mathrm{grnd}}^{\mathrm{an}}`$ です。

**3. プローブの水深の増分**(構成 1・2)。300 s 以降の隣り合う出力(間隔 $`\delta t`$ = 100 s)の水深の差を、P1(河道)は
$`+2\lambda'`$、P2(堤内地)は $`-\lambda'`$ の勾配と比べます。

```math
\left\lvert \delta h_{\mathrm{P1}} - 2\lambda'\,\delta t \right\rvert \le 2 \times 10^{-5}\ \mathrm{m},
\qquad
\left\lvert \delta h_{\mathrm{P2}} + \lambda'\,\delta t \right\rvert \le 2 \times 10^{-5}\ \mathrm{m}
```

**4. プローブの地下貯留**(構成 1・2)。300 s 以降の各出力で、P1 の $`h_g`$ を $`h_{g,\mathrm{chan}}`$ と、P2 の $`h_g`$ を
$`h_{g,\mathrm{bank}}`$ と比べ、構成 2 では P1 の水深も初期の 1.2 m と比べます。

```math
\left\lvert h_{g,\mathrm{P1}} - h_{g,\mathrm{chan}} \right\rvert \le 10^{-5}\ \mathrm{m},
\qquad
\left\lvert h_{g,\mathrm{P2}} - h_{g,\mathrm{bank}} \right\rvert \le 10^{-5}\ \mathrm{m},
\qquad
\left\lvert h_{\mathrm{P1}} - 1.2 \right\rvert \le 10^{-5}\ \mathrm{m}\ \ (\text{構成 2})
```

**5. 鉛直の置き換え**(構成 3)。Log の全行で $`\lvert S_{\mathrm{grnd}}(t_n) - 7 \times 10^{-6} t_n \rvert \le 10^{-10} \times (7 \times 10^{-6} \times 3600)`$
(3600 s の値に対する相対 1e-10)です。

**6. 水頭差の等比の減衰**(構成 4)。300 s 以降の隣り合う Log の行で、$`\mathrm{cap} - S_{\mathrm{grnd}}`$ の比を、その間の
ステップ数 $`N_n = (t_{n+1} - t_n)/\Delta t`$(= 400)の等比と比べます。

```math
\left\lvert \frac{\mathrm{cap} - S_{\mathrm{grnd}}(t_{n+1})}{\mathrm{cap} - S_{\mathrm{grnd}}(t_n)} - q^{N_n} \right\rvert \le 10^{-8}\,q^{N_n},
\qquad
q = 1 - 3c\,\Delta t
```

**7. プローブの水頭差**(構成 4)。300 s 以降の Log の行(プローブの出力と同じ時刻)で、Log から求めた $`\Delta_n`$ と
比べます。

```math
\left\lvert \left(3 + h_{\mathrm{P2}} - h_{\mathrm{P1}}\right) - \Delta_n\,(1 - 2c\,\Delta t) \right\rvert \le 10^{-4}\ \mathrm{m},
\qquad
\Delta_n = \frac{\mathrm{cap} - S_{\mathrm{grnd}}(t_n)}{(2/3)\,c\,\Delta t}
```

**8. 漏水係数形の鉛直**(構成 5)。$`h_g^{\mathrm{rec}}`$ は理論の節の $`f_v`$ の場合分けを Python で 0.5 s ごとに回した値です。

```math
\left\lvert S_{\mathrm{grnd}}(t_n) - h_g^{\mathrm{rec}}(t_n) \right\rvert \le 10^{-10}\,\max\left(h_g^{\mathrm{rec}}(t_n),\ 10^{-3}\right)
```

**回帰**(構成 1)。`Compare_ref.sh` が result/Log.txt を reference/Log.txt と比べ、空白区切りの全トークンが一致することを
求めます(ULP = 0、RTOL = ATOL = 0)。

## 結果

![結果: プローブの水深、地下貯留、水頭差の減衰、構成 5 のつながり、判定の余裕](figs/gwbed.webp)

**図 2** (a) 構成 1・2 のプローブの水深。実線は 300 s からの解析の勾配 $`+2\lambda'`$・$`-\lambda'`$ です。$`k_{bed} = 0`$ の
構成 2 では河道の水深が 1.2 m のまま動きません。(b) 構成 1・2 の地下貯留の領域平均と解析値(横線)。(c) 構成 3 の
地下貯留と $`7 \times 10^{-6} t`$。(d) 構成 4 の水頭差 $`\Delta`$(対数)。Log の $`\mathrm{cap} - S_{\mathrm{grnd}}`$ から求めた値(●)と
プローブの水深から求めた値(×)が等比の減衰(実線)に乗ります。(e) 構成 5 の地下貯留と漸化式。破線はつながる地下貯留
0.1 m、点線は地表の水で満たす時刻です。(f) Check_gwbed.py の全項目の、判定の値を許容で割った値(灰色の帯が合格の
範囲)。白抜きの三角は 0(全桁一致)です。

| 構成 | 判定の量 | 計算 | 解析値 | 判定の値 / 許容 | 判定 |
|---|---|---:|---:|---:|---|
| 1 | $`S_{\mathrm{grnd}}`$(300 s 以降) | 0.19991091370052 | 0.199910913700523 | 0.013 | 合格 |
| 1 | P1 の 100 s の増分 | 0.10690〜0.10691 m | 0.1069036 m | 0.34 | 合格 |
| 1 | P2 の 100 s の増分 | −0.05346〜−0.05345 m | −0.0534518 m | 0.41 | 合格 |
| 1 | P1・P2 の $`h_g`$ | 0.20000・0.19987 m | 0.2・0.1998664 m | 0・0.36 | 合格 |
| 1〜5 | $`S_{\mathrm{total}}`$ の最大の相対のずれ | 1.9e-13(構成 1)・2.0e-13(構成 3)、ほかは 1e-14 未満 | 0 | 0.20 以下 | 合格 |
| 2 | P1 の $`h`$・$`h_g`$ と $`S_{\mathrm{grnd}}`$ | 1.2・0 m、0.13333333333333 | 1.2・0、12 × 0.2/18 | 0・0.025 | 合格 |
| 3 | $`S_{\mathrm{grnd}}`$(3600 s) | 0.02520000000000 m | 0.0252 m | 0 | 合格 |
| 4 | $`\mathrm{cap} - S_{\mathrm{grnd}}`$ の比 | 最大の相対のずれ 2.1e-10 | $`q^{400}`$ | 0.021 | 合格 |
| 4 | プローブの水頭差 | 最大のずれ 8.3e-6 m | $`\Delta_n (1 - 2c\Delta t)`$ | 0.083 | 合格 |
| 5 | $`S_{\mathrm{grnd}}`$ | 最大の相対のずれ 3.6e-13 | 漸化式 | 0.0036 | 合格 |
| 1 | 回帰(Log.txt) | 全桁一致 | reference | — | 合格 |

- 構成 1 の地下貯留の領域平均は 200 s 以降、Log の全 14 桁が解析値です。堤内地の 12 セルがそれぞれ 1 ステップの損失
  $`\lambda' \Delta t`$ = 1.33629e-4 m だけ欠けた値で、側方の流量がちょうど上限に等しいことを示します。プローブの増分の
  差は 5 桁の出力の丸めの範囲です。
- 構成 1 の水頭差は 1800 s に 0.171 m まで縮みますが、Darcy の流量はまだ上限の 8.6 倍(軸)・6.1 倍(斜め)で、上限が
  効き続けます。
- 構成 2 は、河道の $`h`$・$`h_g`$ と地下貯留の領域平均が全時刻で変わらず、遮断が効いています(残りの項目は 0)。
- 構成 3 は Log の全桁が $`7 \times 10^{-6} t`$ です。平坦な地表では河道の浸透が少ないぶん地表の水が堤内地へ流れ、3600 s の
  水深はどのプローブも 0.0748 m にそろいますが、浸透の量は変わりません。
- 構成 4 の $`\Delta`$ は 300 s の 1.97 m から 1800 s の 0.217 m まで等比で減ります。$`d_\perp`$ の代わりにリンクの中心間距離
  $`\Delta s_k`$ で割り付けると、斜めのリンクの係数が 0.0275 になって $`c`$ が 5.23e-4 1/s に変わり、100 s の比が 0.863 から
  0.855 にずれるので、この判定で割り付けを区別できます。
- 構成 5 は 5100 s の 0.09697 m の後、5268 s に地下貯留が 0.1 m(地下水面が河床から M = 0.5 m)に達し、次のステップ
  (5268.5 s)で地表の水から一度に満たされて 0.2 m になります。つながった瞬間に約 0.1 m(最大 $`M s_y`$)の水が 1 ステップで
  移る不連続は、つながりの扱いの仕様です。
- 都合の悪い点:
  - 水の保存のずれは丸めの積み重ねで時間とともに増えます。構成 1 は 900 s まで 1e-14 m、1800 s で 2.3e-13 m(許容の
    0.19)で、計算を長くすると許容に近づきます。
  - プローブは 5 桁の出力なので、増分と $`h_g`$ の判定(許容 2e-5・1e-5 m)は余裕が 0.34〜0.41 と小さめです。
  - 構成 1・2 の判定は飽和した後(300 s 以降)だけで、飽和までの過程は判定しません。

## 限界

- 上限形は ENCflow 独自の簡略化で、河床の抵抗を水頭差に比例する Darcy 流としては表しません。この検定は離散の式が
  設計どおりに動くこと(上限に律速されること)を確かめるもので、実河川の交換量の妥当性は確かめません。値の目安は
  [地下水モデルの解説 §9](../../docs/users_guide/gwflow_models.md#9-河床交換能f_gwbed--12)にあります。
- 上限形の失水側(河道から河岸へ出る水)では、補給の $`k_{bed}`$ × 平面積と側方の上限が直列に効き、入りと戻りが非対称に
  なります(解説 §9)。この配置は得水だけで、その挙動は通りません。洪水で河岸へ入って戻る水は
  [test/gwbank](../gwbank/README.md)(抵抗なしと漏水係数形)で確かめます。
- 河道は 1 セル幅です。漏水係数形の抵抗は河道の縁のエッジだけに掛かり、広い河道の内側のセルの下の河床全面の交換は
  表しません。長方形のセル($`\Delta x \ne \Delta y`$)の斜めのリンクの $`d_\perp`$ は近似で、検定していません。
- 構成 1 の解析値は、堤内地が毎ステップ地表の水で補われ、Darcy の流量が上限を超える間だけ成り立ちます。1800 s の堤内地の
  水深は 0.057 m で、そのまま回すと約 90 s 後に斜めのエッジの Darcy の流量が上限を下回り、約 110 s 後に堤内地の地表の水が
  尽きます(Run.sh に入れていない見積もり)。
- 層 2・管路層・淡塩 2 層の塩水 zone(同じ上限と係数を掛ける)、凍土の低減係数、セルごとの値の入力(`fn_gwbed_k`・
  `fn_gwbed_leak`)、上限形とバケツの鉛直モデルの組み合わせ(漏水係数形はバケツでは停止する)は、ここでは通りません。

## 実行

```
make
./Run.sh            # 逐次(5 本で約 1 分以下。構成 1 は CPU 0.13 s)
./Run_MPI.sh 2      # MPI(N ランク。既定 2。11 行なので N ≤ 5)
python3 Fig.py      # 図 1・図 2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

合否は、構成 1 の Log.txt と reference の比較(回帰)と `Check_gwbed.py` の 5 つの検定で決まります(Run.sh の終了コード)。
`Run_MPI.sh` は構成 1 を MPI で回して同じ逐次の reference と比べ(ULP = 0)、構成 4・5 を同じランク数で回して検定し、
同じバイナリの np = 1 と Log.txt(Runge 列を除く)をバイト比較します(構成 2・3 は回しません)。毎 push の CI で逐次と
MPI(np = 2)を回します。

| ファイル | 内容 |
|---|---|
| `param.txt`・`param_lined.txt`・`param_vert.txt`・`param_leak.txt`・`param_leakvert.txt` | 構成 1〜5 のパラメータ |
| `data_gwbed/` | 地形 z.txt、マスク mask.txt、河道 rw.txt(行 2・6・10)と rw_all.txt(全セル。構成 5) |
| `Run.sh`・`Run_MPI.sh` | 5 本の実行、回帰の比較、検定 |
| `Check_gwbed.py` | 判定(項目 1〜8) |
| `reference/` | 構成 1 の Log.txt の基準 |
| `Fig.py` | 図 1・図 2(判定と同じ式で解析値と判定の値を計算する) |
| `result/`・`result_lined/`・`result_vert/`・`result_leak/`・`result_leakvert/` | 計算結果(Log.txt、プローブ、分布) |

## 関連文書

- [地下水モデルの解説 §9](../../docs/users_guide/gwflow_models.md#9-河床交換能f_gwbed--12) — 上限形と漏水係数形の式、
  独自の簡略化、値の目安
- [地下水の章](../../docs/users_guide/gwflow.md#河床交換能f_gwbed12list_gwflow_bed) — `f_gwbed`、`gwbed_k_mmh`、
  `gwbed_leak_1d`、河道の幅による使い分け
- developer.md §16.5(河床交換能の設計と構成 1〜3)・§157(漏水係数形と構成 4・5)・§16.6(振り替え `f_gw_opening`)
- [test/gwbank](../gwbank/README.md)(洪水による河岸貯留)・[test/gwlateral](../gwlateral/README.md)(側方流)

## 参考文献

[^harbaugh05]: Harbaugh, A. W. (2005): MODFLOW-2005, the U.S. Geological Survey modular ground-water model — the Ground-Water Flow Process. *USGS Techniques and Methods*, 6-A16.(RIV パッケージ)
[^hall72]: Hall, F. R. and Moench, A. F. (1972): Application of the convolution equation to stream-aquifer relationships. *Water Resour. Res.*, 8, 487–493.(書誌と要旨のみ確認)
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052.(ENC 格子の原論文: 八近傍連結コロケート格子と通過幅の配分)
