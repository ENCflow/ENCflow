# test/wfsed — 波浪場による土砂の攪拌と輸送: 平衡濃度・掃流砂・沿岸漂砂・岸向きの速度

[English](en/README.md)

沿岸の波浪場が土砂を動かす仕組み(`f_wfsed`。波と流れの底面せん断による攪拌と、Euler 平均流速と波の歪度・非対称による
岸向きの速度での輸送)を、モデルの出力から独立に組み立てた式(Soulsby 1997 の平衡濃度と掃流砂、Ruessink ら 2012 の
岸向きの速度、砕波の乱れ)、土砂の保存則、CERC の沿岸漂砂量と比べる検定です。砂の崖が波で崩れる小さな海で、ごく浅いセルから、
そこにある以上の浮遊砂が出ないことも確かめます。仕組みは
[沿岸の波浪場](../../docs/users_guide/wavefield.md#土砂への作用f_wfsed)の章の「土砂への作用」と
[解説](../../docs/users_guide/wavefield_models.md#8-土砂への作用f_wfsed) §8 にあります。

組み立てた式との相対差は、平衡濃度 4.9e-7、掃流砂 1.3e-7、岸向きの速度 5.7e-7、底面の乱れ 1.2e-5(最大との比)で、どれも
単精度の出力の丸めの規模です。勾配 1/80 の海浜の沿岸漂砂は 4.31e-2 m³/s(北向き。96 % が浮遊砂)で、CERC
(Komar & Inman 1970)の 1.56 倍です。高波浪では岸沖の輸送が沖向きに、低波浪では砕波帯より沖で岸向きになり、閉じた海盆の
土砂の総量は総量の 5.6e-13 まで保存されます。崩れる砂の崖の 2 つの構成では、浮遊砂の持ち出しの制限が延べ 459 回と 222 回働き、
浮遊砂の量は負になりません。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 海浜の平面と断面、攪拌と掃流砂の構成の平面](figs/setup.webp)

**図 1** 配置。(a) 海浜の平面(縦を 3 倍に誇張)。test/wfcurrent の基本と同じ海浜に、西から不規則波が東から北へ 20° の向きに
入り、北向きの沿岸流が砂を北へ運びます。南北の辺は側方 Neumann で、岸沿いに続く海岸を表します。判定の多くは中央の行 j = 4 で
行います。(b) 岸沖の断面。一様勾配 1/80 の海浜で、x = 1100 m が汀線です。破線は stir と bed の平坦な海底。(c) stir の平面:
水深 5 m の海底に波だけを直角に入れ、流れを起こさずに浮遊砂の攪拌だけを見ます。(d) bed の平面: 水深 2 m の水路の西端の列の
湧き出しから一様な流れを流し、30° の波を重ねて掃流砂を見ます。

| 項目 | 値 |
|---|---|
| 領域 | 1200 m × 80 m(120 × 8 セル、Δx = Δy = 10 m)。行 j は北から数え、セル i は西から数える($`x = (i - 0.5)\Delta x`$) |
| 地形 | 一様勾配 1/80 の海浜 $`z = (x - 1100)/80`$(`z.txt`)。沖の端のセルの水深 13.6875 m |
| 流れの境界 | 西: 長波放射(基準水位 0)。南北: 側方 Neumann(`f_bc_n = f_bc_s = 3`)。東: 陸 |
| 波の境界 | `wf_bc_side = 1, 0, 2, 2`(西が入射、東は吸収、南北は側方 Neumann) |
| 沖の波 | 不規則波 $`H_{m0}`$ = 1 m、T = 8 s、進行方向 20°、方向分散 20°(既定)、方向ビン 40 |
| 波浪場 | 準定常(既定)、`dt_wave` = 60 s、`wf_tol` = 1e-7、`wf_flow = 2`、ローラーあり、`f_wf_outdiag = 1` |
| 流れ | dt = 0.5 s、粗度 n = 0.025、開口の振り替えは既定(`f_opening_dynamic = 3`) |
| 土砂 | 掃流砂は MPM(`f_qbform = 2`)、浮遊砂は簡易式(`f_esform = 1`、esa = 1e-4、β = 1)。粒径 0.2 mm、限界無次元掃流力 0.05、空隙率 0.4。沈降速度は Rubey 式で 2.528e-2 m/s。南北の辺の掃流砂は容量給砂(`fluv_bcfeed = 1`)。地形の更新 `dt_geomorph` = 5 s |
| 波の作用 | `f_wfsed = 1`、岸向きの速度の係数 $`f_{Sk} = f_{As}`$ = 0.1(既定)、砕波の乱れなし |
| 初期 | 静水(水位 0)、浮遊砂 0 |
| 計算時間 | 3600 s。判定は最終出力(`*9998.bil`)と保存(`state.dat`)を使う |

構成(パラメータのファイル)は 18 本です(判定の項目の番号は判定の節のもの)。

| 構成 | 基本との違い | 判定の項目 |
|---|---|---|
| 基本 `param.txt` | — | 1・4・6・8・9 |
| stir | 水深 5 m の平坦な海底。$`H_{m0}`$ = 0.5 m・0°、`wf_flow = 0`(流れなし。流れの辺は既定の壁)、浮遊砂だけ、$`u_a`$ なし(`wfsed_facsk = wfsed_facas = 0`)。1800 s | 2 |
| bed | 600 m × 40 m(Δx = 5 m)の水深 2 m の平坦な水路。西の列 i = 1 の湧き出し 40 m³/s(10 分で立ち上げ)、西は壁、東は長波放射。n = 0.02。$`H_{m0}`$ = 0.5 m・T = 6 s・30°、`wf_flow = 0`、`wf_itmax = 2000`、掃流砂だけ、$`u_a`$ なし。1800 s | 3 |
| closed | 流れの四辺を壁にする(沿岸流は北の壁で折り返して循環する)。1800 s | 5 |
| storm | $`H_{m0}`$ = 2 m・0°(直角入射)。1800 s | 7 |
| calm | $`H_{m0}`$ = 0.6 m・T = 12 s・0°。1800 s | 7 |
| turb | 砕波の乱れによる攪拌 `f_wfsed_turb = 1` | 8 |
| bluff | 200 m × 40 m(Δx = 5 m)の閉じた海(流れの四辺は壁)。水深 4 m の平らな底の東(x > 150 m)に、砂の崖が立つ(`z_bluff.txt`。上面の高さは北の行の 0 m から南へ 0.2 m ずつ高くなり 1.4 m)。$`H_{m0}`$ = 3 m・T = 10 s・10°。安息角崩落 `f_repose = 1`、地形の変化の倍率 `morfac` = 10、`dt_geomorph` = 1 s、dt = 0.2 s、`wf_tol` は既定。300 s | 11 |
| bluffn | bluff と同じ波と設定で、崖が南北の辺の外まで続く。崖の高さはどの行も 0.8 m(`z_bluffn.txt`)。流れの境界は、西が長波放射、南北が側方 Neumann、東が壁。300 s | 11 |
| rt1 → rt2 | 基本を 1530 s(波浪場の 60 s ごとの更新の途中)で保存し、復元して 3600 s まで | 9 |
| bad1〜bad7 | 不正な設定(判定の節) | 10 |

## 理論

**攪拌: 波と流れの底面せん断。** 底面の軌道流速の振幅 $`u_w`$ と軌道の振幅 $`A`$ から波のせん断を求め、流れのせん断と
Soulsby(1997)の式で合成します[^soulsby97]。摩擦係数の上限 0.3 は小さな $`A`$ での Swart(1974)の値です[^swart74]。

```math
u_w = \sqrt{2}\,u_{rms},\quad A = \frac{u_w}{\sigma},\quad f_w = \min\left(1.39\,(A/z_0)^{-0.52},\ 0.3\right),\quad z_0 = \frac{d}{12},\quad
\tau_{*w} = \frac{f_w u_w^2}{2 s g d},\quad \tau_{*c} = \frac{n^2\lvert\boldsymbol{u}^E\rvert^2}{s\,d\,h^{1/3}}
```

```math
\tau_{*m} = \tau_{*c}\left[1 + 1.2\left(\frac{\tau_{*w}}{\tau_{*c} + \tau_{*w}}\right)^{3.2}\right],\qquad
\tau_{*max} = \sqrt{\left(\tau_{*m} + \tau_{*w}\lvert\cos\varphi\rvert\right)^2 + \left(\tau_{*w}\sin\varphi\right)^2}
```

掃流砂の流砂量式と浮遊砂の平衡濃度式の無次元掃流力(閾値の判定も)に $`\tau_{*max}`$ を使います。波がなければ
$`\tau_{*max} = \tau_{*c}`$ で、`f_wfsed = 0` と同じ式です。この検定は流れの波への作用がないので $`\sigma = \omega = 2\pi/T`$ です。

**浮遊砂の平衡濃度と緩和。** 河床との交換は地形の更新ごとに $`\Delta h_s = w_f(C_{eq} - \beta C)\Delta t`$、
$`\Delta z = -\Delta h_s/(1 - \lambda)`$ です(沈降速度 $`w_f`$ は Rubey 式[^rubey33])。流れのない stir では砂が運ばれないので、
各セルの濃度 $`C = h_s/h`$ は 0 から平衡へ等比で近づきます。

```math
C_{eq} = e_{sa}\left(\frac{\tau_{*max}}{\tau_{*cr}} - 1\right),\qquad
c_n = \frac{C_{eq}}{\beta}\left[1 - \left(1 - \frac{\beta w_f\Delta t}{h}\right)^n\right],\qquad n = \frac{1800\ \mathrm{s}}{5\ \mathrm{s}} = 360
```

**掃流砂。** $`\tau_{*max}`$ の流れが運ぶ掃流の量を、輸送の速度 $`\boldsymbol{u}_s`$ の速さで運びます(**ENCflow 独自の組み合わせ**。
波がなければ既存の式に一致)。$`q^*`$ は MPM の式です[^mpm48]。

```math
q_b = q^*(\tau_{*max})\sqrt{\frac{\tau_{*s}}{\tau_{*max}}}\sqrt{s g d^3},\qquad q^*(\tau_*) = 8\left(\tau_* - \tau_{*cr}\right)^{1.5},\qquad
\boldsymbol{u}_s = \boldsymbol{u}^E + u_a\hat{\boldsymbol{e}}_\theta
```

bed は $`u_a = 0`$ で波による流れもないので $`\boldsymbol{u}_s = \boldsymbol{u}`$、$`\tau_{*s} = \tau_{*c}`$ で、掃流砂は流れの向きに動き、流れだけの
流砂量 $`q_c = q^*(\tau_{*c})\sqrt{sgd^3}`$ より大きくなります。

**輸送の速度。** 浅水流の流速は Lagrange 平均 $`\boldsymbol{u}^L`$ で、Stokes 輸送 $`\boldsymbol{u}^S`$ は波の谷より上に集中します。底近くに多い
砂は Euler 平均流速 $`\boldsymbol{u}^E = \boldsymbol{u}^L - \boldsymbol{u}^S`$ で動きます(Reniers ら 2004[^reniers04]、XBeach[^xbeach])。浮遊砂は
浅水流の面流束から $`h(\boldsymbol{u}^S - u_a\hat{\boldsymbol{e}}_\theta)`$ を引いた流束で運び、水の流量が 0 の面(壁)では差し引きも
行いません。砕波帯では $`\boldsymbol{u}^E`$ が沖向きの戻り流れになります。

**浮遊砂の持ち出しの制限。** 上の差し引く流束 $`h(\boldsymbol{u}^S - u_a\hat{\boldsymbol{e}}_\theta)`$ は、面の両側のセルの平均です。ごく浅いセルが
深いセルに接すると、深いセルの値が半分入り、1 ステップに、浅いセルにあるより多くの砂を持ち出す流束になることがあります。
水そのものの流出には別の抑制がありますが、浮遊砂を運ぶ流束は水の流束と違うので、そこには入りません。そこで、セル $`i`$ から
1 ステップに出る砂の合計 $`O_i`$ が、そのセルにある砂 $`h_{s,i}`$ を超えるときは、そのセルから出る流束をすべて同じ率 $`r_i`$ で
縮めます(**ENCflow 独自**)。

```math
r_i = \min\left(1,\ \frac{h_{s,i}}{O_i}\right),\qquad O_i = \frac{\Delta t_f}{\Delta x\,\Delta y}\sum_{e:\,q_e > 0} q_e\,C_e\,b_e
```

$`O_i`$ は、1 ステップにセルから出る砂を、セルの面積で割って厚さに直した量です($`e`$ はセルの 8 つの面、$`C_e`$ は面の濃度)。
縮めたセルから出る砂は、そのセルにある量までになるので、持ち出しで $`h_s`$ が負になることはありません。率は送り手のセルの値で、
面の両側が同じ値を使うので、総量は変わりません。$`O_i`$ が 1e-15 m に満たないセル(ごくわずかな砂しかない)は、縮めません。
縮めるセルがなければ、結果は制限がないときと同じです。

側方 Neumann の辺の外のセルは、辺に沿ったセルの写しで、それ自身は計算しません。写しから入る砂は、もとのセルの率 $`r_i`$ を掛けたうえで、
面ごとに、もとのセルにある量までに抑えます。もとのセルが乾いている(水深が移動限界水深 `dd` 未満)ときは、格子の中の面と同じく、砂を出しません。

**岸向きの速度。** 浅い所の波は山が尖り(歪度 $`S_k`$)前傾する(非対称 $`A_s`$)ので、砂は正味で岸へ運ばれます。van Thiel de Vries
(2009)の形[^vtdv09]で、$`S_k`$・$`A_s`$ は Ruessink ら(2012)の Ursell 数によるパラメータ化です[^ruessink12]。

```math
u_a = \left(f_{Sk}S_k - f_{As}A_s\right)u_{rms},\quad S_k = B\cos\psi,\quad A_s = B\sin\psi,\quad
B = \frac{p_2}{1 + \exp\left[(p_3 - \log_{10}U_r)/p_4\right]},\quad \psi = -90^\circ + 90^\circ\tanh\left(\frac{p_5}{U_r^{p_6}}\right),\quad
U_r = \frac{3}{8}\,\frac{\sqrt{2}\,H_{rms}k}{(kh)^3}
```

係数は XBeach の公開ソースの値 $`p_2, \dots, p_6`$ = 0.7939、−0.6065、0.3539、0.6373、0.5995 で、論文の最適値とは違います
(解説 §8.3)。$`\psi < 0`$ なので $`-f_{As}A_s > 0`$ で、$`u_a`$ は波の進む向き(岸向き)です。

**砕波の乱れによる攪拌。** ローラーの散逸がつくる表面の乱れ(Battjes 1975[^battjes75])を、ローラーの厚さ(Svendsen 1984[^svendsen84])の
指数で底面へ減衰させ(Roelvink & Stive 1989[^rs89])、攪拌の軌道流速に足します(XBeach の `turb` = wave_averaged と同じ形)。

```math
k_s = \left(\frac{D_r}{\rho}\right)^{2/3},\quad D_r = \frac{2\beta_r g E_r}{c},\quad L_{mix} = \sqrt{\frac{2E_r T}{\rho c}},\quad
k_b = \frac{k_s}{\exp(h/L_{mix}) - 1},\quad u_{rms,2} = \sqrt{u_{rms}^2 + 1.45\,k_b}
```

$`u_w`$ だけを $`\sqrt{2}\,u_{rms,2}`$ にし(**独自の簡略化**。XBeach は平衡濃度式の速度に足す)、軌道の振幅・$`u_a`$・出力 Wu は乱れを
含まない $`u_{rms} = H_{rms}\sigma/(2\sqrt{2}\sinh kh)`$ のままです。

**CERC と土砂の保存。** 沿岸漂砂量の目安に、砕波点の波から CERC の式(Komar & Inman 1970[^ki70])を組み立てます。CERC の
係数も過程の漂砂の係数($`e_{sa}`$・$`f_{Sk}`$・$`f_{As}`$)も校正の量なので、比べるのは桁です。土砂は掃流砂・浮遊砂の移流と
河床との交換を通して保存され、閉じた領域では固体の総量が変わりません。地形の変化だけを $`M`$ 倍(`morfac`)に速める bluff では、
$`h_s`$ を $`M`$ 倍して足します。ほかの構成は $`M = 1`$ です。

```math
Q_{CERC} = \frac{K\,(E c_g)_b\sin\alpha_b\cos\alpha_b}{s\rho g},\quad E = \frac{\rho g H_{rms}^2}{8},\quad K = 0.77,\qquad
M\sum h_s + (1 - \lambda)\sum\left(z - z_{ini}\right) = 0
```

| 記号 | 意味 | 単位 |
|---|---|---|
| $`u_{rms}`$, $`u_w`$, $`A`$ | 底面の軌道流速の二乗平均平方根(出力 Wu)・振幅・軌道の振幅 | m/s, m/s, m |
| $`\sigma`$, $`\omega`$, $`T`$ | 固有角周波数・角周波数・代表周期 | 1/s, 1/s, s |
| $`f_w`$, $`z_0`$ | 波の摩擦係数・粒子の粗さ | —, m |
| $`\tau_{*w}`$, $`\tau_{*c}`$, $`\tau_{*m}`$, $`\tau_{*max}`$, $`\varphi`$ | 波・流れだけ・波の周期の平均・最大の無次元せん断、流れと平均波向のなす角 | —, ° |
| $`\tau_{*cr}`$, $`\tau_{*s}`$ | 限界無次元掃流力 0.05・輸送の速さ $`\lvert\boldsymbol{u}_s\rvert`$ の Manning のせん断 | — |
| $`s`$, $`d`$, $`g`$, $`\rho`$, $`n`$ | 水中比重 1.65・粒径 0.2 mm・重力加速度 9.8・海水の密度 1025・Manning の粗度 | —, m, m/s², kg/m³, $`\mathrm{s/m^{1/3}}`$ |
| $`h`$, $`h_s`$, $`C`$ | 水深・浮遊砂の量(出力 Hs。固体の体積 ÷ 面積)・濃度 $`h_s/h`$ | m, m, — |
| $`C_{eq}`$, $`c_n`$ | 平衡濃度・n 回の更新後の式の濃度 | — |
| $`e_{sa}`$, $`\beta`$, $`w_f`$, $`\Delta t`$ | 平衡濃度の係数 1e-4・底面濃度係数 1・沈降速度・地形の更新の間隔 5 s | —, —, m/s, s |
| $`\lambda`$, $`z_{ini}`$ | 空隙率 0.4・初期の地盤高 | —, m |
| $`r_i`$, $`O_i`$, $`h_{s,i}`$ | 持ち出しを縮める率・1 ステップにセルから出る砂(厚さに直した量)・セルにある浮遊砂の量 | —, m, m |
| $`q_e`$, $`C_e`$, $`b_e`$, $`\Delta t_f`$ | 面 $`e`$ から出る単位幅の流束(浮遊砂を運ぶ流束)・面の濃度・面の幅・流れの時間刻み dt | m²/s, —, m, s |
| $`M`$ | 地形の変化の倍率(`morfac`) | — |
| $`q_b`$, $`q_c`$, $`q^*`$ | 掃流砂の単位幅流砂量・流れだけの流砂量・MPM の無次元流砂量 | m²/s, m²/s, — |
| $`\boldsymbol{u}^L`$, $`\boldsymbol{u}^S`$, $`\boldsymbol{u}^E`$, $`\boldsymbol{u}_s`$ | Lagrange 平均(浅水流)・Stokes 輸送・Euler 平均・輸送の速度 | m/s |
| $`u_a`$, $`\hat{\boldsymbol{e}}_\theta`$ | 岸向きの速度(出力 Wua)・平均波向の単位ベクトル | m/s, — |
| $`f_{Sk}`$, $`f_{As}`$ | 歪度・非対称の係数(`wfsed_facsk`・`wfsed_facas`) | — |
| $`U_r`$, $`H_{rms}`$, $`k`$, $`c`$, $`c_g`$ | Ursell 数・波高の二乗平均平方根(出力 Wh ÷ √2)・波数・位相速度・群速度 | —, m, 1/m, m/s, m/s |
| $`E_r`$, $`D_r`$, $`\beta_r`$ | ローラーのエネルギー(出力 Wr)・散逸・係数 0.1(`wf_beta`) | J/m², W/m², — |
| $`k_s`$, $`k_b`$, $`L_{mix}`$ | 表面と底面の乱れ(出力 Wkb)・ローラーの厚さ | m²/s², m²/s², m |
| $`K`$, $`\alpha_b`$, $`Q_{CERC}`$, $`D_b`$ | CERC の係数・砕波点の波向(出力 Wa)・沿岸漂砂量(固体の体積)・砕波の散逸(出力 Wb) | —, °, m³/s, W/m² |

## 判定

`Run.sh` が次の 11 項目を判定し、すべて満たせば合格です。2〜8 と 11 は `Check_wfsed.py` が最終出力(単精度の bil)と保存
(倍精度の `state.dat`)で判定します。y の成分(v・Qby・Qsy)は南向きが正なので、北向きの輸送は負です。セルの番号 i は
1 始まりで書きます(`Check_wfsed.py` の表示の i は beach・asym・shore が 0 始まりで 1 小さく、turb は 1 始まり)。

**1. reference と一致する**(基本。`../Scripts/Run_case.sh`・`Compare_ref.sh`)。`result/` の `Log.txt`・`Z9998.txt`・`Hs9998.txt`・
`wavefield.csv` の数値を `reference/` の同じ位置の数値と比べます(`Log.txt` の 4 列目の Runge と、`wavefield.csv` の反復の回数 iter・
収支の残差 imbalance_W を含む全列)。$`a`$ は計算、$`b`$ は reference、
$`q`$ は印字の最終桁です。`param.txt` が `reference/param.txt` と違うときは、比較できないとして止めます。

```math
\mathrm{round}\!\left(\frac{\lvert a - b\rvert}{q}\right) = 0
```

**2. 攪拌**(stir)。全セル(960)で、モデルの Wu から組み立てた $`c_n`$(流れなしなので $`\tau_{*c} = 0`$、$`\tau_{*max} = \tau_{*w}`$、
$`w_f`$ は `Screen_stir.log` の表示を読む)とモデルの濃度の相対差と、`save_stir/state.dat` の固体の総量($`z_{ini} = -5`$ m)が

```math
\max\frac{\lvert h_s/h - c_n\rvert}{c_n} < 10^{-5},\qquad
\frac{\left\lvert\sum h_s + (1 - \lambda)\sum(z - z_{ini})\right\rvert}{\sum h_s} < 10^{-10}
```

**3. 掃流砂**(bed)。全行の i = 21〜110 で、モデルの $`q_m = \sqrt{Q_{bx}^2 + Q_{by}^2}`$ と、モデルの流速・水深・Wu・平均波向 Wa から
組み立てた $`q_b`$(n = 0.02、T = 6 s、$`\cos\varphi = \lvert\boldsymbol{u}\cdot\hat{\boldsymbol{e}}_\theta\rvert/\lvert\boldsymbol{u}\rvert`$)が

```math
\max\frac{\lvert q_m - q_b\rvert}{q_b} < 10^{-5},\qquad
\max\left\lvert\mathrm{atan2}(Q_{by}, Q_{bx}) - \mathrm{atan2}(v, u)\right\rvert < 10^{-5}\ \mathrm{rad},\qquad
\min_{q_c > 0}\frac{q_b}{q_c} > 1.5
```

**4. 海浜の沿岸漂砂**(基本)。中央の行の $`q_i = Q_{by,i} + Q_{sy,i}`$、行 j の総量 $`Q_j = \sum_i q_i\,\Delta x`$、砕波帯
$`S = \{i : D_{b,i} > 0.05\max D_b\}`$、ピーク $`i_{pk} = \arg\min q_i`$、$`i_0`$ = $`D_b > 10^{-3}\max D_b`$ の最初のセルとして、
(a) 全行で $`Q_j < 0`$(北向き)。(b) $`\min S \le i_{pk} \le \max S`$。(c) $`\max_{i < i_0}\lvert q_i\rvert \le 0.05\lvert q_{i_{pk}}\rvert`$。
(d)〜(h) は次のとおりです(Δz は初期からの地形の変化、$`Q_{CERC}`$ は Wh の最大のセルを砕波点として $`H_{rms}`$ = Wh/√2・水深・Wa を
とり、$`c_g`$ は線形理論)。最後の 2 つは、砕波帯の岸沖の輸送が沖向き(戻り流れ)で、最大の堆積が最大の侵食より沖にある
(砂州のでき方)ことです。

```math
\frac{\max_j Q_j - \min_j Q_j}{\lvert Q_4\rvert} < 10^{-4},\quad
\max_i\left(\max_j\Delta z - \min_j\Delta z\right) < 10^{-5}\ \mathrm{m},\quad
0.2 \le \frac{\lvert Q_4\rvert}{Q_{CERC}} \le 5,\quad
\sum_{i\in S}\left(Q_{bx} + Q_{sx}\right)_i < 0,\quad
\arg\max_i\Delta z < \arg\min_i\Delta z
```

**5. 閉じた海盆**(closed)。`save_closed/state.dat` で、地形が動き($`\max\lvert z - z_{ini}\rvert > 10^{-3}`$ m、$`z_{ini} = (x - 1100)/80`$)、
固体の総量が項目 2 の右の式と同じく $`10^{-10}`$ 未満の相対差で保存される。

**6. 岸向きの速度**(asym。基本)。全行の Wu > 1e-3 m/s かつ水深 0.2 m 以上のセルで、出力の Wua と、Wh・水深・Wu・T = 8 s から
組み立てた $`u_a`$ の相対差が $`2\times10^{-4}`$ 未満。Wu > 1e-3 m/s の全セルで Wua > 0(岸向き)。

**7. 高波浪の侵食と低波浪の回復**(storm・calm。中央の行の $`q_{x,i} = Q_{bx,i} + Q_{sx,i}`$)。storm は、波のあるセル(Wh > 0)の
i ≥ 21 のすべてで $`q_x < 0`$(沖向き)。calm は、$`i_0`$ = $`D_b > 0.05\max D_b`$ の最初のセル、区間 Z = 波のあるセルの $`i < i_0 - 4`$、
$`q_{ref} = \max_Z\lvert q_x\rvert`$ として、輸送のあるセル $`\{i \in Z : \lvert q_{x,i}\rvert > 0.01\,q_{ref}\}`$ が 10 個以上あり、そのすべてで
$`q_x > 0`$(岸向き)。定性の判定です(深い所は限界掃流力に届かず輸送がないので、輸送のあるセルに限る)。

**8. 砕波の乱れ**(turb と基本)。中央の行の Wh > 0 かつ水深 0.1 m 以上のセルで、出力の Wr・水深・T から組み立てた $`k_b`$
($`\beta_r`$ = 0.1)と、線形理論の $`u_{rms}`$ に対して

```math
\max\lvert W_{kb} - k_b\rvert \le 10^{-4}\max k_b,\quad
\max\lvert W_u - u_{rms}\rvert \le 10^{-4}\max u_{rms},\quad
i(\max k_b) > i(\max D_b),\quad
1 < \frac{Q_4^{turb}}{Q_4^{base}} \le 1.5,\quad
\frac{\max_j Q_j^{turb} - \min_j Q_j^{turb}}{\lvert Q_4^{turb}\rvert} < 10^{-4}
```

**9. 再開**(`Run.sh`)。rt1 → rt2 の `save_rt/` の `state.dat`・`swflow_enc.dat`・`wavefield.dat`(土砂への書き出しを含む)と、
`result_rt2/` の `Z9998.bil`・`Hs9998.bil`・`Qby9998.bil`・`Qsy9998.bil` が、通し計算(`save_all/`・`result/`)とバイト単位で一致する。

**10. 不正な設定**(`Run.sh`)。次の 7 本が、それぞれの表示で止まる: `fn_wavefield` なし(bad1)、fn_wave の沿岸漂砂と同時(bad2)、
`f_wfsed = 2`(bad3)、`f_wavefield = 0`(bad4)、`f_wfsed = 0` で `f_wfsed_turb = 1`(bad5)、`wf_flow = 2` と fn_wave の沿岸漂砂を
同時(bad6)、岩盤下刻 `f_rockinc = 1` と同時(bad7)。

**11. 崩れる砂の崖**(bluff・bluffn)。`save_bluff/`・`save_bluffn/` の `state.dat` で、浮遊砂の量が負にならず、地形の変化が初めの
土の厚さ 10 m を超えない。bluff では、固体の総量も保存される($`M`$ = 10)。bluffn は、砂が南北と西の辺から出入りするので、総量は
判定しません。制限が働いたことは、終了時の警告の行(`Screen_bluff.log`・`Screen_bluffn.log`)で確かめます(`Run.sh`)。

```math
\min h_s \ge -10^{-12}\ \mathrm{m},\qquad
\max\lvert z - z_{ini}\rvert < 10\ \mathrm{m},\qquad
\frac{\left\lvert M\sum h_s + (1 - \lambda)\sum(z - z_{ini})\right\rvert}{M\sum\lvert h_s\rvert} < 10^{-10}
```

## 結果

![結果: 攪拌の濃度、掃流砂、岸向きの速度、底面の乱れと、組み立てた式との差](figs/result_formula.webp)

**図 2** 組み立てた式との比較(上)と差(下。対数軸、灰色の帯は許容)。(a)(e) stir の濃度の時間変化と、最後の濃度の相対差。
(b)(f) bed の掃流砂(破線は流れだけの MPM)と相対差。(c)(g) 基本の岸向きの速度と相対差。(d)(h) turb の底面の乱れと、Wkb・Wu の
差(最大との比。0 は下端に描く)。

![結果: 沿岸漂砂の岸沖分布、総量と CERC、岸沖の輸送、地形の変化](figs/result_beach.webp)

**図 3** 海浜(基本)の中央の行。(a) 北向きの沿岸漂砂の岸沖分布(淡い黄は砕波帯、灰色の帯は沖の許容 ±5 %)。(b) 沿岸漂砂の総量と
CERC、乱れありとの比(灰色の帯は許容)。(c) 岸沖の輸送(岸向きが正)。(d) 1 時間の地形の変化。

![結果: 高波浪と低波浪の岸沖の輸送と地形の変化](figs/result_shore.webp)

**図 4** (a) storm と (b) calm の岸沖の輸送(淡い黄は判定の範囲。縦軸の単位が違う)。(c) 30 分の地形の変化(判定しない)。

![結果: 崩れる砂の崖の初期と 300 秒後の地盤高、行 5 の断面](figs/result_bluff.webp)

**図 5** 崩れる砂の崖(bluff)。(a) 初期の地盤高、(b) 300 秒後。破線は (c) の断面の位置です。(c) 行 j = 5 の断面。100 秒後には、崖から
崩れた砂が水面の近くまで底を上げ、水深 6 cm のセルが、水深 4.0 m のセルの隣にできています。こうしたセルで制限が働きます。

| 構成 | 量 | 値 | 許容 |
|---|---|---|---|
| 基本 | reference との比較(4 ファイル) | 全桁が一致 | 差 0(ULP = 0・RTOL = 0) |
| stir | $`u_{rms}`$ / $`\tau_{*w}`$ / $`C_{eq}`$ / 計算の C(中央のセル) | 0.1565 m/s / 0.0666 / 3.3241e-5 / 3.3238e-5 | — |
| stir | 濃度の相対差の最大 / 総量の保存 | 4.9e-7 / 3.2e-12 | 1e-5 / 1e-10 |
| bed | U / h / 平均波向 / $`q_b`$(中央のセル) | 0.4498 m/s / 2.223 m / 29.76° / 1.0505e-5 m²/s | — |
| bed | 流砂量の相対差 / 向きの差 / 波による増加 | 1.3e-7 / 0 rad / 2.24 倍以上 | 1e-5 / 1e-5 rad / > 1.5 倍 |
| 基本 | 沿岸漂砂の総量(掃流砂 + 浮遊砂) | −1.5563e-3 + −4.1559e-2 = −4.3115e-2 m³/s | 全行 < 0 |
| 基本 | 砕波帯 / $`D_b`$ の最大 / ピーク | i = 87〜110 / i = 98 / i = 96 | ピークが砕波帯 |
| 基本 | 沖(i < 82)の最大 ÷ ピーク | 2.66e-6 ÷ 3.75e-4 m²/s(0.71 %) | 5 % |
| 基本 | 行の総量の差 / 地形の変化の行の差 | 6.0e-6 / 3.7e-6 m | 1e-4 / 1e-5 m |
| 基本 | 砕波点 i = 90 の $`H_{rms}`$ / h / $`\alpha_b`$ → $`Q_{CERC}`$ / 比 | 0.835 m / 2.549 m / 8.56° → 2.7614e-2 m³/s / 1.56 | 0.2〜5 |
| 基本 | 砕波帯の岸沖の輸送の和 / 最大の堆積・侵食 | −1.26e-3 m²/s / +0.0015 m(i = 92)・−0.0058 m(i = 103) | < 0 / 堆積が沖 |
| closed | 地形の変化の最大 / 総量の保存 | 0.0060 m / 5.6e-13 | > 1e-3 m / 1e-10 |
| asym | 相対差の最大(872 セル)/ $`u_a`$ の最大 | 5.7e-7 / 0.0609 m/s(i = 97、h = 1.690 m) | 2e-4 / — |
| storm | i = 21〜111 の $`q_x`$ の最大 | −4.12e-6 m²/s | < 0 |
| calm | i = 47〜90(44 セル)の $`q_x`$ の最小(砕波帯は i ≥ 95) | 8.38e-8 m²/s | > 0 |
| turb | Wkb の差 / Wu の差(最大との比) | 1.2e-5 / 1.4e-6 | 1e-4 / 1e-4 |
| turb | $`k_b`$ の最大 / その位置 / $`D_b`$ の最大 | 1.9157e-2 m²/s² / i = 109(h = 0.30 m)/ i = 98 | 岸側 |
| turb | 沿岸漂砂 / 基本との比 / 行の差 | −4.3937e-2 m³/s / 1.019 / 6.7e-6 | 1〜1.5 / 1e-4 |
| bluff | $`h_s`$ の最小 / 地形の変化 / 総量の保存 | 0 m / −6.42〜+4.29 m / 2.2e-15 | −1e-12 m / 10 m / 1e-10 |
| bluff | 制限が働いた数(セルとステップの延べ数) | 459 | 1 以上 |
| bluffn | $`h_s`$ の最小 / 地形の変化 / 制限が働いた数 | 0 m / −4.77〜+5.24 m / 222 | −1e-12 m / 10 m / 1 以上 |

- 回帰の 4 ファイルは reference と全桁が一致し、再開の 7 ファイルはバイト単位で一致し、不正な設定 7 本は止まります。
- 組み立てた式との差は、単精度の出力の丸めの規模です(図 2 の下)。stir は流れがないので波のせん断だけを、bed は $`u_a = 0`$ なので
  波と流れの合成だけを確かめます。bed の無次元流砂量 $`q_b/\sqrt{sgd^3}`$ は 0.924 で、Soulsby(1997)の波・流れの掃流砂の式は 0.978、
  流れだけの MPM は 0.410 です(判定しない。解説 §8.4 の比較)。
- 沿岸漂砂の 96 % は浮遊砂で、岸沖分布のピーク(i = 96、x = 955 m)は $`D_b`$ の最大(i = 98)より 2 セル沖です。沿岸流の最大は
  0.222 m/s(x = 975 m)で、ピークのセルでは 0.208 m/s です。
- 基本では岸沖の輸送が全域で沖向きで、砕波帯より沖でも約 1e-5 m²/s あります(図 3 (c))。$`\boldsymbol{u}^E`$ の戻り流れが $`u_a`$ に
  勝つ波の条件で、calm は砕波帯より沖でこれが逆になります(図 4 (b))。
- 砕波帯より沖の 2〜3 mm の一様な低下(図 3 (d))は、運ばれた砂ではなく水中に浮いた浮遊砂の分です(x = 595 m で Δz = −2.20 mm、
  $`-h_s/(1 - \lambda)`$ = −2.30 mm)。砕波帯の中の堆積と侵食が岸沖の輸送の収束と発散です。
- storm は全域で 3〜8 mm 低くなりますが、その多くは水中に浮いた浮遊砂の分です(i = 86 で Δz = −8.4 mm、$`-h_s/(1 - \lambda)`$ =
  −6.4 mm)。calm は砕波帯の沖の端の近く(i = 98)に 0.8 mm 積もる一方で、汀線側(i = 106)を 3.8 mm 削ります。汀線の近くで砂を
  岸へ戻す遡上域の輸送はこの検定に含まれず、判定は砕波帯より沖の輸送の向きだけです(図 4 (c))。
- 砕波の乱れは、攪拌の速さを $`k_b`$ の最大のセル(i = 109)で 1.100 倍、最後の波浪セル(i = 110、h = 0.20 m)で 1.145 倍、$`D_b`$ の
  最大のセルで 1.008 倍にし、沿岸漂砂を 1.9 % 増やします。比の下限 1 に対する余裕は小さく、乱れの効果が小さいことを表します。
- bluff では、制限を入れないと、111 秒でクーラン数が 1 を超えて止まります。そのとき、$`h_s`$ の最小は −1.1e4 m、地形の変化の最大は
  3.5e5 m です。総量はそのときも 7.8e-15 まで保存しているので、保存の判定だけでは、この破綻を見つけられません。制限があっても、
  崩れた砂で水深が急に浅くなったセルでは体積濃度が 0.75 まで上がり、終了時に、体積濃度が 0.1 を超えた数(延べ 187)の警告が出ます。
- bluffn では、制限を入れないと、89 秒でクーラン数が 1 を超えて止まります。格子の中のセルだけに制限をあて、辺の外の写しにはあてない形では、
  120 秒に、崩れた砂でほぼ乾いた辺のセル(水深 2e-37 m、$`h_s`$ = 0.015 m)の写しから 2e16 m の砂が入り、地形の変化の最大が
  2.9e17 m になります。写しにも制限をあてると、$`h_s`$ は大きくても 0.013 m(300 秒後)です。
- 許容に対する余裕が最も小さいのは、地形の変化の行の差(許容の 0.37 倍)です。行の差は限界の節の側方 Neumann の境界面から出るものと
  されています(developer.md §90.9 は、土砂の境界を直したあとに残る行の差が、地形を固定した計算と同じ水準であることを記録して
  います。今回の結果では切り分けていません)。

## 限界

- 判定の多くは、モデルの出力(軌道流速・平均波向・流速・水深・ローラーのエネルギー)から組み立てた式との一致で、実装が式どおりで
  あることを確かめます。出力の波と流れの正しさは [test/wfshoal](../wfshoal/README.md) と [test/wfcurrent](../wfcurrent/README.md) で、
  式そのものの妥当性(現地の漂砂量)はここでは確かめません。
- CERC との比較は桁(0.2〜5 倍)だけです。平衡濃度の係数、$`f_{Sk}`$・$`f_{As}`$、CERC の K は校正の量で、浜の侵食と回復のどちらが
  勝つかは $`f_{Sk}`$・$`f_{As}`$ に敏感です。
- 岸向きの速度の係数 $`p_2, \dots, p_6`$ は XBeach の値で、Ruessink ら(2012)の最適値にすると $`u_a`$ は $`U_r`$ ≈ 0.1〜0.3 で 0.6〜0.8 倍、
  $`U_r`$ ≈ 2〜20 で約 1.1 倍になります(解説 §8.3)。この検定の $`U_r`$ は 0.023〜16.6 です。
- 砕波の乱れは、$`u_w`$ への上乗せ(独自の簡略化)の式どおりの実装と、沿岸漂砂が増える向きだけを確かめます。
- 海浜は岸沿いに一様な直線海岸だけです。突堤・離岸流・汀線の凹凸のある地形と、汀線の凹凸の減衰と成長は確かめません。
  storm・calm は 30 分で、地形は平衡に達していません。
- bluff と bluffn は、制限が働き、計算が壊れないことの確認です。崖の崩れかたと、できる地形は、観測とも理論とも比べていません。
- 遡上域の輸送はありません(位相平均の波は汀線の手前で止まる)。遡上域は `f_wfswash` で、[test/wfswash](../wfswash/README.md) が
  確かめます。浮遊砂の水平拡散はなく、代表粒径は掃流砂・浮遊砂それぞれ 1 つです。
- 開口の振り替えの既定 `f_opening_dynamic = 3` は、一様勾配の斜面に沿う流れに一次の摩擦の偏りを持ち、海浜の沿岸漂砂は 2 より約 3 %
  少なくなります(developer.md §68.41。偏りの原因と対策は未解決)。この検定は既定のまま回します。
- 側方 Neumann の境界面では移流項の既定の値の組み合わせが効かないので、岸沿いに一様なはずの量にごく小さな行の差が出ます
  (沿岸漂砂の行の総量で 6.0e-6、地形の変化で 3.7e-6 m。[移流項のスキーム](../../docs/users_guide/advection.md) §4.4)。
- この検定の判定は `wavefield.csv` を使わないので、その内容(波の台帳)の正しさは確かめません
  (reference との比較は、値が変わらないことだけを見ます)。

## 実行

```
make
./Run.sh            # 逐次 + reference との比較 + 11 項目の判定(1 スレッドで約 3 分以下)
./Run_MPI.sh 2      # MPI(2 ランク。行が 8 なので np ≤ 4)
python3 Fig.py      # 図 1〜5 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

合否は、reference との比較(項目 1)と `Check_wfsed.py`(項目 2〜8・11)、`Run.sh` の中の比較(項目 9・10)で決めます。`Run_MPI.sh` は、
基本を逐次の reference と同じ規則で比べ、stir・bed・closed・storm・calm・turb・bluff・bluffn と再開を N ランクで回して同じ判定を行い、
stir・bed・closed・turb・bluff・bluffn の分布(Z・H・u・Hs の `*9998.bil`)を同じバイナリの 1 ランクの計算とバイト単位で比べます。reference は、
人間が結果を確かめてから `./Run.sh -u` で作り直します(CLAUDE.md の絶対規律 1)。CI は、夜間に逐次・MPI(np = 1・2・4)・
`-fcheck=all` のビルドで回します(時間が長いので、毎 push の CI には入っていません)。

| ファイル | 内容 |
|---|---|
| `make_z.py` | 地形 `z.txt`・`z_bluff.txt`・`z_bluffn.txt` の生成(もとは test/wfcurrent の写しで、`z_rot.txt` も書くが、このケースは使わない。入力はコミット済み) |
| `param.txt` ほか `param_*.txt` | 構成ごとのパラメータ(18 本) |
| `Run.sh`・`Run_MPI.sh` | 実行と判定(項目 1〜11) |
| `Check_wfsed.py` | 判定(項目 2〜8・11。標準ライブラリだけ) |
| `reference/` | 比べる相手の `Log.txt`・`Z9998.txt`・`Hs9998.txt`・`wavefield.csv`・`param.txt` と、ビルドの記録(`env/`) |
| `Fig.py` | 図 1〜5(`Check_wfsed.py` の読み込みと式の関数を使う) |
| `result*/`・`save_*/` | 計算結果と保存。判定は最終出力(`*9998.bil`)と `state.dat` を使う |

## 関連文書

- [沿岸の波浪場](../../docs/users_guide/wavefield.md#土砂への作用f_wfsed) — 土砂への作用(`f_wfsed`)・浜の侵食と回復の校正・沿岸漂砂の出力と CERC との比較
- [沿岸の波浪場の解説](../../docs/users_guide/wavefield_models.md#8-土砂への作用f_wfsed) §8 — 攪拌・砕波の乱れ・輸送の速度・輸送の形・CERC との比較の式
- [土砂の解説](../../docs/users_guide/sediment.md#4-浮遊砂f_suspend) §4 — 浮遊砂の交換と平衡濃度・沈降速度
- [移流項のスキーム](../../docs/users_guide/advection.md) §4.4 — 側方 Neumann の境界面と移流項の既定
- developer.md §90.9(側方 Neumann の辺の土砂)・§90.10・§90.11(段 W4・W5 の実装と検証)・§90.14(砕波の乱れによる攪拌)・
  §90.23(Ruessink ら 2012 の照合)・§265(浮遊砂の持ち出しの制限)・§68.41(`f_opening_dynamic = 3` と海浜の沿岸流)
- [test/wfcurrent](../wfcurrent/README.md)(同じ海浜の沿岸流)・[test/wfswash](../wfswash/README.md)(遡上域の輸送)・
  [test/suspend](../suspend/README.md)(浮遊砂の平衡濃度と保存)

## 参考文献

[^soulsby97]: Soulsby, R. L. (1997) Dynamics of Marine Sands: A Manual for Practical Applications. Thomas Telford, London. 波の摩擦係数(式 62a)、波・流れのせん断の合成(式 69・70)。
[^swart74]: Swart, D. H. (1974) Offshore sediment transport and equilibrium beach profiles. Delft Hydraulics Laboratory, Publication No. 131.
[^rubey33]: Rubey, W. W. (1933): Settling velocities of gravel, sand, and silt particles. *Am. J. Sci.*, 25, 325–338.
[^mpm48]: Meyer-Peter, E. and Müller, R. (1948): Formulas for bed-load transport. *Proc. 2nd Meeting IAHSR*, Stockholm, 39–64.
[^reniers04]: Reniers, A. J. H. M., Roelvink, J. A. & Thornton, E. B. (2004) Morphodynamic modeling of an embayed beach under wave group forcing. J. Geophys. Res. 109, C01030.
[^vtdv09]: van Thiel de Vries, J. S. M. (2009) Dune erosion during storm surges. PhD thesis, Delft University of Technology.
[^ruessink12]: Ruessink, B. G., Ramaekers, G. & van Rijn, L. C. (2012) On the parameterization of the free-stream non-linear wave orbital motion in nearshore morphodynamic models. Coastal Engineering 65, 56–63.(式 (6)〜(10)。係数の最適値は p. 58)
[^battjes75]: Battjes, J. A. (1975) Modeling of turbulence in the surf zone. Proc. Symposium on Modeling Techniques, ASCE, San Francisco, 1050–1061.(原論文は未照合)
[^svendsen84]: Svendsen, I. A. (1984) Wave heights and set-up in a surf zone. Coastal Engineering 8, 303–329.
[^rs89]: Roelvink, J. A. & Stive, M. J. F. (1989) Bar-generating cross-shore flow mechanisms on a beach. J. Geophys. Res. 94(C4), 4785–4800.(砕波の乱れの底面への指数の減衰。式の形は XBeach の turb の実装による)
[^xbeach]: Roelvink, D., Reniers, A., van Dongeren, A., van Thiel de Vries, J., McCall, R. & Lescinski, J. (2009) Modelling storm impacts on beaches, dunes and barrier islands. Coastal Engineering 56, 1133–1152. 定式と既定値は XBeach マニュアル(xbeach.readthedocs.io)と公開ソース(params.F90)による。
[^ki70]: Komar, P. D. & Inman, D. L. (1970) Longshore sand transport on beaches. J. Geophys. Res. 75(30), 5914–5927.
