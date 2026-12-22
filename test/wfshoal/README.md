# test/wfshoal — 沿岸の波浪場の海浜断面: 浅水変形・屈折・砕波・非定常の伝播

[English](en/README.md)

勾配 1/80 の海浜断面に沖から波を入れ、波浪場(`fn_wavefield`)の波高・波向を、線形理論(浅水変形・Snell の法則)と、
`Check_wfshoal.py` が独立に組み立てる離散の定常解・細かい刻みで積分したエネルギー式と比べる検定です。非定常の前線の
伝播、台帳(エネルギーの収支)、再開、沖の波の時系列の補間、波浪場が流れに作用しないことも確かめます。仕組みは
[沿岸の波浪場](../../docs/users_guide/wavefield.md)の章と[解説](../../docs/users_guide/wavefield_models.md) §2〜§5 にあります。

規則波の浅水変形と飽和は、離散解・線形理論と相対 5.72e-8(出力の単精度の丸めの大きさ)で一致します。屈折は水深 1 m 以深で
Snell の法則から最大 1.52°(方向ビン 40)・0.63°(80)、波高は 0.50 %・0.29 % ずれます。不規則波の砕波(Baldock ら、
Janssen & Battjes と底面摩擦)は離散解と 5e-8 で一致し、細かい刻みのエネルギー式との差は沖の波高の 0.93 %・0.97 % です。
非定常の前線は、群速度で進んだ距離 435.0 m に対して 434.2 m です。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 平面・岸沖の断面・汀線の近くのセル・構成ごとの進行方向](figs/setup.webp)

**図 1** 配置。(a) 平面(縦を 3 倍に誇張)。西の辺から波が入り、南北の辺は側方 Neumann なので、解は岸に沿って一様でなければ
なりません(8 行がビット一致)。判定は北の行 j = 1 で行います。(b) 岸沖の断面。一様勾配 1/80 で x = 1100 m が汀線です。上の
寸法線は、波を解くセル(水深 0.1 m を超える i ≤ 109)と、屈折を理論と比べる範囲(水深 1 m 以上の i ≤ 102)です。(c) 汀線の
近くの拡大。地形はセルごとに一定(ラスタ)です。(d) 構成ごとの沖の波の進行方向(東から反時計回り)。基本の構成では 0〜20 分に
340° から 20° へ、0° をまたぐ短い向きに変わります。

| 項目 | 値 |
|---|---|
| 領域 | 1200 m × 80 m(120 × 8 セル、Δx = Δy = 10 m)。行 j は北から、セル i は西から数える($`x_i = (i - 0.5)\Delta x`$) |
| 地形 | 一様勾配 1/80 の海浜 $`z = (x - 1100)/80`$(`make_z.py` が `z.txt` を書く)。セル 1 の水深 13.6875 m、セル 110 の水深 0.0625 m、セル 111 から東は陸 |
| 水と流れ | 水位 0 で静止(`f_htype = 2`)。波浪場は流れに作用しない(`wf_flow` は既定の 0) |
| 波の境界 | `wf_bc_side = 1, 0, 2, 2`(西が入射、東は吸収、南北は側方 Neumann) |
| 波浪セル | 水深が `wf_hmin` = 0.1 m(既定)を超えるセル i = 1〜109 |
| 波浪場の係数 | 方向ビン $`N_\theta`$ = 40(既定。幅 9°)、γ = 0.78、α = 1、$`\gamma_{max}`$ = 0.6、ρ = 1025 kg/m³(いずれも既定)、g = 9.8 m/s² |
| 時間 | dt = 0.5 s。準定常の構成は 1 s(基本は 1800 s)、非定常は 900 s |
| 出力 | テキストと bil(単精度)。判定は bil の Wh(波高)・Wa(平均波向)・Wb(砕波散逸)・Wu(底面軌道流速)と台帳 `wavefield.csv` |

構成(パラメータのファイル)は 11 本です(判定の項目の番号は判定の節のもの)。

| 構成 | 内容 | 判定の項目 |
|---|---|---|
| 基本 `param.txt` | 不規則波の時系列(0 分: $`H_{m0}`$ 1.0 m・T 8 s・340°・方向分散 20°、20 分と 40 分: 1.5 m・9 s・20°・15°)。準定常を 600 s ごとに解き直す(1800 s まで)。Baldock の砕波、底面摩擦 $`f_w`$ = 0.02、Wu・Wb も出力 | 1・2 |
| shoal | 規則波 H = 1 m、T = 8 s、直角入射(0°)。`wf_tol` = 1e-8 | 3 |
| refr・refr80 | 規則波 H = 0.2 m、T = 8 s、30°、`wf_tol` = 1e-8。方向ビン 40・80 | 4 |
| brk | 不規則波 $`H_{m0}`$ = 1.5 m、T = 8 s、直角入射の単一方向(`wf_spread = 0`)。Baldock ら(1998)、`wf_tol` = 1e-8 | 5・6 |
| brkjb | brk を Janssen & Battjes(2007)と $`f_w`$ = 0.02 で | 5 |
| unst | brk を非定常(`wf_mode = 1`)で静穏(`f_wf_init = 0`)から 900 s。`save_all/` に保存 | 6・7 |
| rt1 → rt2 | unst を 100 s で `save_rt/` に保存し(前線は領域の途中)、復元して 900 s まで | 7 |
| nowf | 基本から `fn_wavefield` を外す(波浪場を有効化しない) | 8 |
| bad | 基本に `wf_ntheta = 30`(8 の倍数でない) | 9 |

## 理論

**エネルギーの平衡。** 方向ビン m(中心の向き $`\theta_m`$)のエネルギー密度 $`E_m`$ について、代表周期 1 個・位相平均の平衡を
解きます。群速度は線形理論の分散関係から求めます[^dd91]。

```math
\frac{\partial E_m}{\partial t} + \nabla\cdot\left(c_g\,\hat{\mathbf e}_m E_m\right)
+ \frac{\partial (c_\theta E_m)}{\partial \theta}
= -\left(D_w + D_f\right)\frac{E_m}{E},\qquad
\sigma^2 = g\,k\tanh(kh),\qquad
c_g = \frac{\sigma}{2k}\left(1 + \frac{2kh}{\sinh 2kh}\right)
```

波高は不規則波で $`H_{rms} = (8E/\rho g)^{1/2}`$、出力は $`H_{m0} = \sqrt2\,H_{rms}`$、規則波で $`H = (8E/\rho g)^{1/2}`$ です。
底面軌道流速は $`u_{rms} = H_{rms}\sigma/(2\sqrt2\sinh kh)`$(XBeach の定義[^xbeach])、沖の波のエネルギーは不規則波で
$`\rho gH_{m0}^2/16`$、規則波で $`\rho gH^2/8`$ です。

**離散の定常解。** 空間の輸送は、伝播速度をその向きを挟む軸と対角の 2 本のリンクへ非負に分けて風上へ運ぶ 2 リンク分解
(ENCflow 独自)です。直角入射(θ = 0)で岸に沿って一様なら、x 軸のリンクだけで運ぶので、定常の離散式はセルごとの釣り合いに
なります。境界の上流は、沖の波 $`E_0`$ をセル 1 の群速度で運ぶ仮想の送り手です。

```math
c_{g,i}E_i + \Delta x\,D(E_i) = c_{g,i-1}E_{i-1},\qquad E_i \le E_{max}(h_i),\qquad c_{g,0}E_0 \equiv c_{g,1}E_0
```

`Check_wfshoal.py` は、文献の形から独立に書いた散逸 D でこれを $`E_i`$ について二分法で解き、計算と比べます。

**浅水変形と飽和(shoal)。** 規則波は D = 0 で、上限は飽和 $`E_{max} = \rho g(\gamma h)^2/8`$ です。漸化式は $`c_gE`$ を保存するので、
飽和帯より沖では線形理論の浅水変形そのものになり、飽和帯では γh に切られます($`c_{g,1}`$ はセル 1 の群速度)。

```math
H_i = \min\!\left(H_0\sqrt{\frac{c_{g,1}}{c_{g,i}}},\ \gamma h_i\right)
```

**屈折(refr)。** 方向空間の移流の速さ $`c_\theta`$ でエネルギーを隣のビンへ移します。平行等深線では、波向は Snell の法則、
波高は浅水係数 $`K_s`$ と屈折係数 $`K_r`$ に従います[^dd91]。式の $`\theta_0`$ は 30°、$`c_1`$・$`c_{g,1}`$ はセル 1 の値です。

```math
c_\theta = \frac{\sigma}{\sinh 2kh}\left(\sin\theta\,\frac{\partial h}{\partial x} - \cos\theta\,\frac{\partial h}{\partial y}\right),\qquad
\frac{\sin\theta}{c} = \frac{\sin\theta_0}{c_1},\qquad
H = H_0K_sK_r,\quad K_s = \sqrt{\frac{c_{g,1}}{c_g}},\quad K_r = \sqrt{\frac{\cos\theta_0}{\cos\theta}}
```

方向空間は陰的な 1 次風上に van Leer の制限関数[^vanleer74]による 2 次の遅延補正を足して解きます(ENCflow 独自の組み合わせ)。
誤差はビン幅に比例して小さくなる(1 次収束)ので、ビンを 2 倍にすると誤差はおよそ半分になります。

**砕波と底面摩擦(brk・brkjb)。** 不規則波の砕波は Baldock ら(1998)[^baldock98]または Janssen & Battjes(2007)[^jb07]、
底面摩擦は Guza & Thornton(1985)[^gt85]の係数の形で、上限は $`H_{rms} \le \gamma_{max}h`$($`E_{max} = \rho g(\gamma_{max}h)^2/8`$)です。
式の形は XBeach のマニュアルに従います。

```math
D_w^{\mathrm{B}} = \frac{\alpha}{4}\rho g f\,Q_b\left(H_b^2 + H_{rms}^2\right),\quad Q_b = e^{-R^2};\qquad
D_w^{\mathrm{JB}} = \frac{3\sqrt\pi}{16}\alpha\rho g f\,\frac{H_{rms}^3}{h}\,Q_b,\quad
Q_b = 1 + \frac{4}{3\sqrt\pi}\left(R^3 + \frac{3}{2}R\right)e^{-R^2} - \mathrm{erf}(R)
```

```math
R = \frac{H_b}{H_{rms}},\qquad H_b = \frac{0.88}{k}\tanh\frac{\gamma kh}{0.88},\qquad f = \frac{1}{T},\qquad
D_f = 0.28\,\rho f_w u_{orb}^3,\qquad u_{orb} = \frac{\pi H_{rms}}{T\sinh kh}
```

**細かい刻みのエネルギー式。** 1 次風上の離散化の誤差の大きさを見るため、連続のエネルギー式を Δx/100 の 4 次の Runge–Kutta 法で
積分した解とも比べます(セル中心ごとに上限 $`E \le E_{max}`$ を当てる)。差は Δx の 1 次で、許容は粗くとります。

```math
\frac{d(Ec_g)}{dx} = -D(E),\qquad h(x) = \frac{1100 - x}{80}
```

**非定常の前線(unst)。** 静穏から入る波のエネルギーの前線は群速度で進みます。計算の前線 $`x_f`$ は $`E/E_{steady} = (H/H^{\mathrm{brk}})^2`$ が
0.5 を下回る位置(直前のセルとの線形補間)、比べる相手は沖の端 x = 0 から群速度で進んだ距離 $`x_{cg}`$ です(Check は Δt = 0.01 s で積分)。
十分な時間の後は、準定常の構成 brk と同じ離散の定常解に達します。

```math
\int_0^{x_{cg}(t)}\frac{dx}{c_g\bigl(h(x)\bigr)} = t
```

**台帳。** `wavefield.csv` は、準定常では更新ごとに収束時の率(W)を、非定常では累積量(J)を書きます。残差 I は、準定常では
最後の反復での貯留の変化率(`wf_tol` を小さくすると 0 に近づく)、非定常では貯留の変化と正味の入力の差(丸め誤差の規模)です。
S は貯留 $`\sum EA`$、$`S_0`$ はその起点の値です。

```math
\begin{aligned}
I_{\mathrm{qs}} &= \mathrm{in} - \mathrm{out} - \mathrm{absorbed} - \mathrm{breaking} - \mathrm{friction} - \mathrm{limit} + \mathrm{trunc}\\
I_{\mathrm{un}} &= (S - S_0) - (\mathrm{in} - \mathrm{out} - \mathrm{absorbed} - \mathrm{breaking} - \mathrm{friction} - \mathrm{limit} - \mathrm{dry} + \mathrm{trunc})
\end{aligned}
```

**沖の波の時系列(基本)。** 時系列の行 k と k + 1 の間は線形補間で、方向は短い向きの差で補間し [0°, 360°) に折り返します
(340° → 20° は +40°)。w は行の間の時刻の割合です。

```math
H(t) = H_k + w\,(H_{k+1} - H_k),\qquad \theta(t) = \theta_k + w\,\Delta\theta_k,\qquad
\Delta\theta_k = \mathrm{mod}(\theta_{k+1} - \theta_k + 540^\circ,\ 360^\circ) - 180^\circ
```

| 記号 | 意味 | 単位 |
|---|---|---|
| $`E_m`$、E | 方向ビン m のエネルギー密度、全エネルギー密度 $`\sum_m E_m\Delta\theta`$ | J/m²/rad、J/m² |
| θ、$`\theta_m`$、$`\theta_0`$ | 進行方向(東から反時計回り)、ビン m の中心、沖の波の向き | rad(図と表は °) |
| σ、T、f | 角周波数 2π/T、代表周期、代表周波数 1/T | rad/s、s、1/s |
| k、h | 波数、静水深 | 1/m、m |
| c、$`c_g`$、$`c_\theta`$ | 位相速度 σ/k、群速度、方向空間の屈折の速さ | m/s、m/s、rad/s |
| $`c_1`$、$`c_{g,1}`$ | セル 1(h = 13.6875 m)の c と $`c_g`$ | m/s |
| H、$`H_{rms}`$、$`H_{m0}`$ | 規則波の波高、不規則波の二乗平均平方根波高、有義波高 | m |
| $`H_0`$ | 沖の波の波高(規則波は H、不規則波は $`H_{m0}`$。$`H_{m0,0}`$ = 1.5 m) | m |
| $`H_b`$、R、$`Q_b`$ | 砕波波高、$`H_b/H_{rms}`$、砕波の割合 | m、—、— |
| γ、$`\gamma_{max}`$、α | 砕波の係数(規則波の飽和にも使う)、上限の係数、散逸の係数 | — |
| $`D_w`$、$`D_f`$、D | 砕波・底面摩擦の散逸と、その和 | W/m² |
| $`f_w`$、$`u_{orb}`$、$`u_{rms}`$ | 底面摩擦係数、摩擦の軌道流速、底面軌道流速 | —、m/s、m/s |
| $`E_{max}`$ | エネルギーの上限 | J/m² |
| $`x_f`$、$`x_{cg}`$ | 計算の前線、群速度で進んだ距離 | m |
| ρ、g、Δx | 海水の密度、重力加速度、格子間隔 | kg/m³、m/s²、m |

## 判定

`Run.sh` が次の 9 項目を判定し、すべて満たせば合格です。2〜7 は `Check_wfshoal.py` が、bil の北の行 j = 1 の波浪セル
i = 1〜109 と台帳 `wavefield.csv` で判定します(岸沿いの一様さは全 8 行のビット一致)。上付きの d は離散の定常解、th は理論です。

**1. reference と一致する**(基本。`../Scripts/Run_case.sh`・`Compare_ref.sh`)。`result/` の `Log.txt`・`wavefield.csv`・`Wh0001.txt` の
数値を `reference/` の同じ位置の数値と比べます(`Log.txt` の 4 列目の Runge を含む全列)。$`a`$ は計算、$`b`$ は reference、$`q`$ は
印字の最終桁で、印字のすべての桁の一致を求めます(ULP = 0)。`param.txt` が `reference/param.txt` と違うときは、比較できないとして
止めます。

```math
\mathrm{round}\!\left(\frac{\lvert a - b\rvert}{q}\right) = 0
```

**2. 基本**(`Check_wfshoal.py base`)。台帳の時刻がちょうど 0・600・1200・1800 s で、各行の沖の波が時系列の補間に一致し、各行が
反復 1 回以上・最後の残差 < 1e-4(方向の差は −180°〜180° に折り返して測る)。1800 s の出力の Wh・Wu の 8 行がビット一致で、Wu が
式に一致する($`H_{rms}`$ = Wh/√2、T = 9 s)。

```math
\max_t\left(\lvert H_{bc} - H(t)\rvert,\ \lvert T_{bc} - T(t)\rvert,\ \lvert\theta_{bc} - \theta(t)\rvert\right) < 10^{-4},\qquad
\max_i\frac{\lvert \mathrm{Wu}_i - u_{rms,i}\rvert}{u_{rms,i}} < 10^{-5}
```

**3. 浅水変形と飽和**(shoal)。Wh の 8 行がビット一致。離散解と、飽和を入れた線形理論(理論の節の $`H_i`$。γh で切られたセルの数を
$`n_{sat}`$ とする)の両方に一致し、i ≥ 110(水深 0.1 m 以下と陸)の波高が 0、台帳の残差がどの行も流入の 1e-9 未満。

```math
\max_i\frac{\lvert H_i - H_i^{\mathrm d}\rvert}{H_i^{\mathrm d}} < 2\times10^{-6},\qquad
\max_i\frac{\lvert H_i - H_i^{\mathrm{th}}\rvert}{H_i^{\mathrm{th}}} < 2\times10^{-6},\qquad
n_{sat} \ge 10,\qquad \max\frac{\lvert I_{\mathrm{qs}}\rvert}{\mathrm{in}} < 10^{-9}
```

**4. 屈折**(refr・refr80)。両方で Wh・Wa の 8 行がビット一致。水深 1 m 以上のセル(i ≤ 102)で、平均波向 Wa と Snell の法則の差の
最大 $`\Delta_\theta`$、波高と $`H_0K_sK_r`$ の相対差の最大 $`\Delta_H`$ について、方向ビン 40 で次の左 2 つ、80 との比で右 2 つ。台帳の残差
(ビン 40)は流入の 1e-6 未満。

```math
\Delta_\theta^{(40)} < 2^\circ,\qquad \Delta_H^{(40)} < 0.01,\qquad
\frac{\Delta_\theta^{(80)}}{\Delta_\theta^{(40)}} < 0.65,\qquad \frac{\Delta_H^{(80)}}{\Delta_H^{(40)}} < 0.65
```

**5. 砕波**(brk・brkjb)。Wh の 8 行がビット一致。離散解 $`E_i^{\mathrm d}`$(D は brk で $`D_w^{\mathrm B}`$、brkjb で $`D_w^{\mathrm{JB}} + D_f`$)の
$`H_{m0}`$ と、それから求めた砕波散逸 $`D_w`$($`D_w`$ > 1 W/m² のセル)・底面軌道流速に一致し、細かい刻みのエネルギー式の解
$`H_{m0}^{\mathrm{ode}}`$ との差が沖の波高の 2 % 未満。台帳の残差が流入の 1e-8 未満で、最後の行が out = 0・limit > 0(側方の辺から
エネルギーが出ず、上限が効いている)。

```math
\max_i\frac{\lvert H_{m0,i} - H_{m0,i}^{\mathrm d}\rvert}{H_{m0,i}^{\mathrm d}} < 10^{-5},\qquad
\max_{D_w > 1}\frac{\lvert \mathrm{Wb}_i - D_w(E_i^{\mathrm d})\rvert}{D_w(E_i^{\mathrm d})} < 10^{-5},\qquad
\max_i\frac{\lvert \mathrm{Wu}_i - u_{rms}(E_i^{\mathrm d})\rvert}{u_{rms}(E_i^{\mathrm d})} < 10^{-5}
```

```math
\max_i\frac{\lvert H_{m0,i} - H_{m0,i}^{\mathrm{ode}}\rvert}{H_{m0,0}} < 0.02
```

**6. 非定常**(unst と brk)。t = 60 s(出力 0001)の前線、最終出力(900 s)と brk の準定常の解の差、累積の台帳:

```math
\lvert x_f - x_{cg}(60\,\mathrm s)\rvert < 2\Delta x = 20\ \mathrm m,\qquad
\max_i\frac{\lvert H_i(900\,\mathrm s) - H_i^{\mathrm{brk}}\rvert}{H_i^{\mathrm{brk}}} < 10^{-5},\qquad
\max_t\frac{\lvert I_{\mathrm{un}}\rvert}{\mathrm{in}} < 10^{-9}
```

**7. 再開**(`Check_wfshoal.py rt` と `Run.sh`)。rt2 の台帳に行が 1 つ以上あり、各行の時刻が通し計算 unst にあり、累積の台帳の全列
(in・out・absorbed・breaking・friction・limit・dry・trunc)と storage・storage0 の相対差の最大(通し計算の値が 0 でない所)が 1e-12 未満で、
通し計算の値が 0 の所は rt2 も 0。`save_rt/` の `wavefield.dat`・`state.dat` と `result_rt2/Wh9998.bil` が、通し計算の `save_all/`・
`result_unst/` とバイト単位で一致する。

**8. 流れへの不作用**(`Run.sh`)。nowf の `Log.txt` が基本の `Log.txt` とバイト単位で一致する。

**9. 不正な設定**(`Run.sh`)。bad が 0 でない終了コードで止まり、`Screen_bad.log` に「wf_ntheta must be a multiple of 8」が出る。

## 結果

![結果: 規則波の浅水変形と飽和、屈折の波向と波高](figs/result_shoal.webp)

**図 2** 浅水変形と屈折。(a) shoal の波高。線形理論の浅水変形(破線)に沿い、x = 960 m から岸側の 13 セル(黄色の範囲)で飽和 γh
(点線)に切られます。(d) その相対差(対数。差 0 は下端に描く)。(b)(c) refr の波向と波高。灰色の範囲(水深 1 m 未満)は比べません。
(e)(f) 理論との差。灰色の帯は方向ビン 40 の許容です。

![結果: 砕波の波高、砕波散逸、離散解・エネルギー式との差](figs/result_brk.webp)

**図 3** 不規則波の砕波。(a)(b) 有義波高と、細かい刻みのエネルギー式(破線)・上限 $`\sqrt2\,\gamma_{max}h`$(点線)。白抜きの丸は上限に
掛かるセルです。(c) 砕波散逸(点は離散解の E から式で求めた値)。(d)(e) 離散解・式との相対差(許容 1e-5)。(f) エネルギー式との差
(沖の波高に対する %。許容 ±2 %)。

![結果: 非定常の前線、準定常の解への到達、累積の台帳、沖の波の時系列](figs/result_time.webp)

**図 4** 時間の扱い。(a) unst の t = 60 s・120 s の $`E/E_{steady}`$ と、群速度で進んだ距離(破線)。灰色の帯は 60 s の判定の許容、黒丸は
計算の前線です。(b) brk の準定常の解との差の最大(破線は群速度で最後の波浪セルに届く 199 s)。(c) 累積の台帳の残差(rt2 は再開の
継続)。(d) 基本の沖の波の進行方向と、更新時刻の値(数字は波高と周期)。

| 項目 | 構成 | 判定の量 | 計算 | 許容 |
|---|---|---|---|---|
| 1 | 基本 | reference との比較(3 ファイル) | 一致 | 全桁 |
| 2 | 基本 | 沖の H・T・方向と補間の差 | 0 | < 1e-4 |
| 2 | 基本 | 更新ごとの反復回数(0・600・1200・1800 s)と最後の残差 | 151・141・127・1 回、最大 9.99e-5 | < 1e-4 |
| 2 | 基本 | Wu と式の相対差 | 8.0e-8 | < 1e-5 |
| 3 | shoal | 離散解との差、線形理論・γh との差 | 5.72e-8、5.72e-8 | < 2e-6 |
| 3 | shoal | 飽和のセル数 / 台帳の残差 | 13(i = 97〜109)/ 4.67e-16 | ≥ 10 / < 1e-9 |
| 4 | refr | 波向の差の最大(ビン 40・80) | 1.520°・0.630°(i = 100、h = 1.31 m) | < 2°(40) |
| 4 | refr | 波高の相対差の最大(ビン 40・80) | 0.0050・0.0029 | < 0.01(40) |
| 4 | refr | 80 と 40 の比(波向・波高)/ 台帳の残差 | 0.415・0.574 / 2.35e-9 | < 0.65 / < 1e-6 |
| 5 | brk | $`H_{m0}`$・Wb・Wu の相対差 | 5.06e-8・4.54e-8・5.72e-8 | < 1e-5 |
| 5 | brk | エネルギー式との差 / 台帳の残差 | 0.0093(i = 106、h = 0.56 m)/ 1.63e-9 | < 0.02 / < 1e-8 |
| 5 | brkjb | $`H_{m0}`$・Wb・Wu の相対差 | 4.52e-8・7.48e-8・5.78e-8 | < 1e-5 |
| 5 | brkjb | エネルギー式との差 / 台帳の残差 | 0.0097(i = 107、h = 0.44 m)/ 7.05e-10 | < 0.02 / < 1e-8 |
| 5 | brk・brkjb | 上限に掛かるセル | 3(i = 107〜109)・2(i = 108・109) | 判定しない |
| 6 | unst | 60 s の前線と群速度の到達距離 | 434.2 m と 435.0 m(差 0.8 m) | < 20 m |
| 6 | unst | 900 s の準定常の解との差 / 累積の台帳の残差 | 0 / 3.95e-14 | < 1e-5 / < 1e-9 |
| 7 | rt2 | 台帳の 14 行(120〜900 s)の差 / 全行 0 の列 / 3 ファイル | 0 / out・friction・dry・trunc・storage0 が 0 のまま / バイト一致 | < 1e-12 / 0 / 一致 |
| 8 | nowf | `Log.txt` | バイト一致 | 一致 |
| 9 | bad | 停止と理由の表示 | 停止 | — |

- **浅水変形は線形理論そのものです。** 直角入射では 2 リンク分解が x 軸のリンクだけを使うので、離散の定常解は $`c_gE`$ を厳密に保存し、
  線形理論との差は出力の単精度の丸め(相対 6e-8 程度)だけです。波高は i = 96(水深 1.81 m)で最大 1.368 m になり、岸側の 13 セル
  (水深 1.69〜0.19 m)で γh に切られます。
- **屈折は Snell の法則より遅れます。** 計算の波向は理論より大きく、差は水深 1.3 m 付近(i = 100、x = 995 m)で最大です。比べない浅い所でも
  遅れは残り、最後の波浪セル(水深 0.19 m)の波向はビン 40 で 5.55°、80 で 4.65°、Snell の法則は 3.91° です(判定しない)。方向分散 0 の
  単一方向の波の性質です(限界の節)。波高の差の最大は、ビン 40 で i = 74(水深 4.56 m)の +0.50 %、80 で i = 57(6.69 m)の +0.29 % です。
- **砕波の位置と散逸の内訳。** brk の砕波散逸は i = 71(水深 4.94 m)から最大の 1 % を超え、i = 92(2.31 m)で最大 51.7 W/m² です。
  波高の最大はどちらも i = 79 で、brk 1.716 m・brkjb 1.668 m です。最後の行の台帳で、流入 8.42e5 W(幅 80 m)のうち、brk は砕波
  99.3 %・上限 0.52 %・吸収 0.20 %、brkjb は砕波 82.0 %・摩擦 17.5 %・上限 0.29 %・吸収 0.20 % を除きます。
- **エネルギー式との差は汀線の近くで最大です。** 差は砕波帯の中ほど(brk は i = 86、水深 3.06 m)で −0.72 %、汀線の近く(水深
  0.4〜0.6 m)で +0.93〜0.97 % と、1 次風上の誤差が勾配の大きい所に出ます。許容 2 % に対する余裕は約 2 倍です。
- **非定常。** t = 120 s の前線は 813.0 m で、群速度で進んだ距離 808.1 m と 4.9 m 違います(判定しない)。準定常の解との差は 180 s で
  8.1e-4、240 s からは単精度の出力でビット一致し、240 s 以降の貯留は 1.2109e8 J で一定です。
- **台帳の残差の大きさ。** `wf_tol` = 1e-8 の構成では流入の 1e-16〜1e-9 です。基本(既定の `wf_tol` = 1e-4)の残差は流入の
  4.4e-4〜9.6e-4 で、判定していません。

## 限界

- 岸に沿って一様な 1 次元の海浜だけです。構造物の陰・斜めの壁など平面の効果は [test/wfshadow](../wfshadow/README.md) で確かめます。
- 屈折は規則波の単一方向の波で、水深 1 m 以上だけを理論と比べます。方向空間の流束の $`c_\theta`$ を隣り合うビンの中心の平均で取るため、
  方向分散 0 の波は Snell の法則より遅れ、既定のビン 40 で 1.5° 程度の差が汀線の近くまで残ります(developer.md §90.5。沿岸方向の
  外力を見るときは、方向分散を与えるかビンを増やす。[沿岸の波浪場](../../docs/users_guide/wavefield.md)の「適用範囲と併用の制限」)。
- 砕波は、モデル自身の離散解と、`Check_wfshoal.py` が文献の形から独立に書いた散逸式と比べるだけです。実験・観測との比較はなく、
  砕波のモデル(Baldock と Janssen & Battjes の違い、γ・α の値)の精度はこの検定では評価しません。
- 格子は Δx = 10 m の 1 通りです。細かい刻みのエネルギー式との差(1 次風上の誤差、約 1 %)の格子による収束は確かめていません。
- 前線の到達は t = 60 s の 1 時刻だけを判定します。沖の波の方向分布(方向分散 20°・15° の cos^s 分布)は、理論との比較をしていません。
- 再開の構成(unst)には流出・底面摩擦・乾燥・切り捨てがなく、台帳の out・friction・dry・trunc の列は再開の後も 0 のままであることだけを
  確かめます。これらの列が値を持つときの保存 → 再開は確かめていません。
- 位相平均・代表周期 1 個のモデルなので、回折・反射・周波数の広がり・風による発達は表しません。
- この検定では波浪場は流れに作用しません。流れへの作用は [test/wfcurrent](../wfcurrent/README.md)、流れによる波の変化は
  [test/wfdoppler](../wfdoppler/README.md)、土砂への作用は [test/wfsed](../wfsed/README.md)、遡上域は [test/wfswash](../wfswash/README.md) で確かめます。

## 実行

```
make
./Run.sh            # 逐次 + reference との比較 + 9 項目の判定(1 スレッドで約 20 秒以下)
./Run_MPI.sh 2      # MPI(2 ランク。行が 8 なので np ≤ 4)
python3 Fig.py      # 図 1〜4 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

合否は、reference との比較(項目 1)と `Check_wfshoal.py`(項目 2〜7)、`Run.sh` の中の比較(項目 7〜9)で決めます。`Run_MPI.sh` は、
N ランクで基本(項目 1・2。逐次の reference と ULP = 0)・brk(項目 5)・unst(項目 6)・再開のバイト比較(項目 7)・nowf(項目 8)を
判定し、N ≠ 1 なら brk・unst の `Wh0001.bil`・`Wh9998.bil`・`wavefield.csv` を同じバイナリの 1 ランクの計算とバイト単位で比べます
(shoal・refr・brkjb・bad と `Check_wfshoal.py rt` は回さない)。reference は、人間が結果を確かめてから `./Run.sh -u` で作り直します(CLAUDE.md の絶対規律 1)。
CI は、毎 push で逐次と MPI(np = 2)、夜間に逐次・MPI(np = 1・2・4)・`-fcheck=all` のビルドで回します。

| ファイル | 内容 |
|---|---|
| `make_z.py` | 地形 `z.txt` の生成(入力はコミット済み) |
| `param.txt` ほか `param_*.txt` | 構成ごとのパラメータ(11 本) |
| `Run.sh`・`Run_MPI.sh` | 実行と判定(項目 1〜9) |
| `Check_wfshoal.py` | 判定(項目 2〜7。標準ライブラリだけ) |
| `reference/` | 比べる相手の `Log.txt`・`wavefield.csv`・`Wh0001.txt`・`param.txt` と、ビルドの記録(`env/`) |
| `Fig.py` | 図 1〜4(`Check_wfshoal.py` の分散関係・散逸の式・漸化式を使う) |
| `result*/`・`save_all/`・`save_rt/` | 計算結果と保存状態 |

## 関連文書

- [沿岸の波浪場](../../docs/users_guide/wavefield.md) — 準定常と非定常・方向ビンの数と精度・砕波と底面摩擦の選び方・台帳・適用範囲
- [沿岸の波浪場の解説](../../docs/users_guide/wavefield_models.md) §2〜§5 — 基礎式・2 リンク分解・方向空間の屈折・境界・砕波と摩擦の式
- developer.md §90.2・§90.3(段 W1 の実装と検証)・§90.5(方向幅の狭い波の屈折の遅れ)
- [test/wfshadow](../wfshadow/README.md)(陰)・[test/wfcurrent](../wfcurrent/README.md)(流れへの作用)・[test/wfdoppler](../wfdoppler/README.md)(流れによる波の変化)

## 参考文献

[^dd91]: Dean, R. G. and Dalrymple, R. A. (1991): *Water Wave Mechanics for Engineers and Scientists*. World Scientific, Singapore.
[^vanleer74]: van Leer, B. (1974) Towards the ultimate conservative difference scheme. II. Monotonicity and conservation combined in a second-order scheme. J. Comput. Phys. 14, 361–370.
[^baldock98]: Baldock, T. E., Holmes, P., Bunker, S. & Van Weert, P. (1998) Cross-shore hydrodynamics within an unsaturated surf zone. Coastal Engineering 34, 173–196.
[^jb07]: Janssen, T. T. & Battjes, J. A. (2007) A note on wave energy dissipation over steep beaches. Coastal Engineering 54, 711–716. 砕波波高 H_b の形は Battjes, J. A. & Janssen, J. P. F. M. (1978) Energy loss and set-up due to breaking of random waves. Proc. 16th ICCE, 569–587 の Miche 型(XBeach の定式と同じ)。
[^gt85]: Guza, R. T. & Thornton, E. B. (1985) Velocity moments in nearshore. J. Waterway, Port, Coastal, Ocean Eng. 111(2), 235–256.
[^xbeach]: Roelvink, D., Reniers, A., van Dongeren, A., van Thiel de Vries, J., McCall, R. & Lescinski, J. (2009) Modelling storm impacts on beaches, dunes and barrier islands. Coastal Engineering 56, 1133–1152. 定式と既定値は XBeach マニュアル(xbeach.readthedocs.io)と公開ソース(params.F90)による。
