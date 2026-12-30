# test/wfcurrent — 波浪場の流れへの作用: セットアップ・沿岸流・ローラーの釣り合い

[English](en/README.md)

勾配 1/80 の海浜に波を入れ、波浪場の放射応力がつくる平均水位(set-down・set-up)と沿岸流を、理論の式と
セルごとの運動量の釣り合いと比べる検定です。ローラー、GLM の Stokes 輸送、波と流れの底面摩擦、側方 Neumann の
境界、その境界に計算しないセルが接する岸、流れの波への作用(双方向の連成)、拡散項と砕波による水平混合、格子の向き、
再開も確かめます。仕組みは
[沿岸の波浪場](../../docs/users_guide/wavefield.md)の章の「流れへの作用」と、[解説](../../docs/users_guide/wavefield_models.md) §6 にあります。

set-down は Longuet-Higgins & Stewart の式に 0.081 mm(砕波点の set-down 48.6 mm の 0.17 %)で一致し、
砕波帯の set-up の勾配は Bowen らの値の 0.95〜0.99 倍です。沿岸流は、セルごとの閉じた形に一様水深で流速の最大の
0.87 %、海浜で 2.8〜2.9 % まで一致し、運動量の積分の比は 0.9863〜1.0055 です。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 平面・岸沖の断面・90° 回した格子](figs/setup.webp)

**図 1** 配置。(a) 基本の平面(縦を 3 倍に誇張)。西から不規則波が東から北へ 20° の向きに入り、北向きの沿岸流を
起こします。南北の辺は波・流れとも側方 Neumann で、岸沿いに無限に続く海岸を表します。判定は中央の行 j = 4 で
行います。(b) 岸沖の断面。一様勾配 1/80 の海浜で、x = 1100 m が汀線です。破線は flat の構成の平坦な海底(水深 5 m)。
(c) 90° 回した格子の構成(北が沖、東西が側方 Neumann)。

| 項目 | 値 |
|---|---|
| 領域 | 1200 m × 80 m(120 × 8 セル、Δx = Δy = 10 m)。行 j は北から数える |
| 地形 | 一様勾配 1/80 の海浜 $`z = (x - 1100)/80`$(`z.txt`)。沖の端のセルの水深 13.6875 m |
| 流れの境界 | 西: 長波放射(基準水位 0)。南北: 側方 Neumann(`f_bc_n = f_bc_s = 3`)。東: 陸(乾き) |
| 波の境界 | `wf_bc_side = 1, 0, 2, 2`(西が入射、東は吸収、南北は側方 Neumann) |
| 沖の波 | 不規則波 $`H_{m0}`$ = 1 m、T = 8 s、進行方向 20°、方向分散 20°、方向ビン 40 |
| 波浪場 | 準定常(既定)。`dt_wave` = 60 s ごとに解き直す。`wf_tol` = 1e-7、外力の立ち上げ `wf_tramp` = 100 s |
| 流れ | dt = 0.5 s、粗度 n = 0.025、`f_opening_dynamic = 2`(理由は限界の節) |
| 波の作用 | `wf_flow = 2`(外力・GLM・波と流れの摩擦)、ローラーあり(β = 0.1) |
| 計算時間 | 3600 s。判定は最終出力(`*9998.bil`)の中央の行を使う |

構成(パラメータのファイル)は 13 本です(判定の項目の番号は判定の節のもの)。

| 構成 | 基本との違い | 判定の項目 |
|---|---|---|
| 基本 `param.txt` | — | 1・4・5・9・10 |
| setup | 規則波 H = 1 m を直角に入れる。`wf_flow = 1`(外力だけ)、ローラーなし、摩擦の流速の下限 vv = 0.2 m/s | 2 |
| flat | 水深 5 m の平坦な海底、東は壁。$`H_{m0}`$ = 1.5 m・30°、底面摩擦 $`f_w`$ = 0.05、ローラーなし、n = 0.05、`f_opening_dynamic` は既定(3) | 3 |
| mask | flat の東に、計算しないセル(領域マスクの外)を 3 列足した格子(123 × 8)。岸が、格子の端の壁ではなく、計算しないセルでできている | 12 |
| long | ローラーなし | 4・5 |
| cur | 流れの波への作用 `f_wf_current = 1` | 4・6 |
| diff | 定数の渦動粘性 ν = 0.5 m²/s の拡散項 | 7・9 |
| mix | 砕波による水平混合 `wf_break_visc = 1`(`&list_enc`) | 8 |
| rot・rotdiff | 基本・diff を時計回りに 90° 回した格子(8 × 120、`z_rot.txt`) | 9 |
| rt1 → rt2 | 基本を 90 s で保存し、復元して 3600 s まで | 10 |
| bad | `wf_flow = 3` | 11 |

setup の vv は始動の副振動を 1 時間で減らすためです(定常の釣り合いは摩擦によらない)。flat は砕波がほぼなく、底面摩擦の
散逸だけが沿岸方向の外力をつくり、粗度で立ち上がりの時定数を約 10 分にしています。

## 理論

**放射応力と外力。** 方向ビンのエネルギー $`E_m`$ とローラーのエネルギー $`E_r`$ から放射応力 $`S_{ij}`$ を求め、
波の外力をその発散とします[^lhs64]。浅水流の各面には、両セルの外力の平均を面の向きへ射影し、両セルの平均水深 $`h_f`$ で
割った加速度を足します(この射影は ENCflow 独自)。

```math
F_i = -\frac{\partial S_{ij}}{\partial x_j},
\qquad S_{xy} = n\sum_m E_m\cos\theta_m\sin\theta_m\,\Delta\theta + E_r\cos\bar\theta\sin\bar\theta
```

**セットアップ。** 直角に入る波で流れが静止した定常では、面ごとに水位の勾配が外力と釣り合います。$`g_e`$ は浅水流の
既定の急勾配の重力補正です。砕波帯より沖では平均水位が下がり(set-down)[^lhs64]、波高が水深に比例する飽和砕波の
砕波帯では、浅水の極限で水位の勾配が静水深の勾配に比例します[^bowen68]。

```math
g_e\,\frac{\eta_{i+1} - \eta_i}{\Delta x} = \frac{F_i + F_{i+1}}{2\rho h_f},
\qquad \eta = -\frac{H^2 k}{8\sinh 2kh},
\qquad \frac{d\eta}{dx} = K\,\frac{dz}{dx},\quad K = \frac{1}{1 + 8/(3\gamma^2)} = 0.1858
```

$`K`$ は $`H = \gamma h`$ と浅水の $`S_{xx} = 3E/2`$ から出ます。有限の水深では $`S_{xx}`$ が浅水の極限より小さいので、
モデルの $`K`$ は Bowen らの値よりわずかに小さくなります(判定の許容を −8 %〜+4 % と非対称にしてある理由)。

**GLM と波・流れの摩擦。** 流れの流速を Lagrangian 平均 $`\mathbf u^L`$ と読み、底面摩擦はオイラー流速
$`\mathbf u^E = \mathbf u^L - \mathbf u^S`$ に作用させます[^am78][^walstra00]。摩擦の速さは軌道流速を含めます[^ruessink01]。
岸沖に閉じた海浜では $`u^L \approx 0`$ で、$`u^E = -u^S`$ が戻り流れになります。

```math
\mathbf u^S = \frac{\sum_m E_m\hat{\mathbf e}_m\,\Delta\theta + 2E_r\,\hat{\mathbf e}_{\bar\theta}}{\rho h c},
\qquad \frac{\boldsymbol\tau_b}{\rho} = \frac{g n^2}{h^{1/3}}\sqrt{\lvert\mathbf u^E\rvert^2 + (1.16\,u_{rms})^2}\;\mathbf u^E
```

**沿岸流の閉じた形。** 岸沿いに一様な定常では、沿岸方向の運動量は外力と摩擦だけで釣り合います。
$`v_E = v - v_S`$ について解くと、セルごとの閉じた形 $`\hat v`$ が出ます。拡散項を使うと運動量が岸沖へ配り直されるので、
セルごとの式は成り立たず、行の積分 $`\sum F_y = \sum \tau_y`$ だけが残ります。

```math
\hat v = v_S + \mathrm{sign}(R)\sqrt{a^2},
\qquad a^2 = \frac{-A + \sqrt{A^2 + 4R^2}}{2},
\qquad A = u_E^2 + (1.16\,u_{rms})^2,\quad R = \frac{F_y\,h^{1/3}}{\rho g n^2}
```

**岸沖の釣り合い(flat)。** 面ごとに、水位の勾配が外力と戻り流れの摩擦の和に釣り合います。$`\bar V_E`$ は両セルの
摩擦の速さの平均です。

```math
g\,\frac{\Delta\eta}{\Delta x} = \frac{\bar F_x}{\rho h_f} - \frac{g n^2\,\bar V_E\,(\bar u - \bar u_S)}{h_f^{4/3}}
```

**ローラー。** 砕けた波のエネルギーはローラーに移ってから散逸します[^svendsen84][^rb97]。ローラーは平均波向へ
位相速度 $`c`$ で運ばれ、定常では、波の台帳の砕波と上限の除去の和が、ローラーの散逸と汀線への流出の和に等しくなります。

```math
\nabla\cdot(c\,\hat{\mathbf e}_{\bar\theta}E_r) = D_b - D_r,
\qquad D_r = \frac{2\beta g E_r}{c},
\qquad \sum (D_b + D_{lim})\,\Delta x = \sum D_r\,\Delta x + c\,E_r\cos\bar\theta\,\Big|_{\mathrm{shore}}
```

cur の $`c`$ はドップラーの分散関係 $`(\omega - kU_\theta)^2 = gk\tanh kh`$ の固有の位相速度で、作用量 × ω で数える台帳の砕波には、
砕波の分布で重みを付けた $`\sigma/\omega`$ を掛けてエネルギーにします([test/wfdoppler](../wfdoppler/README.md))。

**砕波による水平混合。** `wf_break_visc` = M のとき、拡散項の ν に砕波の渦動粘性を足します[^battjes75]。式の形は XBeach の
nuhfac と同じで[^xbeach]、背景の粘性との和にするのは ENCflow 独自の組み合わせです。

```math
\nu_w = M\,h\left(\frac{D_r}{\rho}\right)^{1/3}
```

**計算しないセルでできた岸(mask)。** 側方 Neumann の辺の外は、辺に接するセルの鏡像です。計算しないセルが辺に接していれば、
その外も計算しない所の続きになり、岸線は辺を越えてまっすぐ続きます。岸のすぐ隣のセルから、その外へ向かう斜めの面は、
内部の、計算しないセルへ向かう面と同じく閉じます(図 4 (a))。岸を作るのが、格子の端の壁か、計算しないセルかだけが違う
flat と mask は、同じ解になるはずです。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`\eta`$, $`h`$, $`z`$ | 平均水位、水深、地盤の標高 | m |
| $`H`$, $`H_{m0}`$, $`u_{rms}`$ | 波高(規則波)、有義波高(出力 Wh)、軌道流速の rms(Wu) | m, m, m/s |
| $`k`$, $`c`$, $`n`$ | 波数、位相速度、群速度と位相速度の比 | 1/m, m/s, — |
| $`F_x`$, $`F_y`$ | 波の外力(Wfx・Wfy。y は南が正) | N/m² |
| $`u`$, $`v`$ | 流れの流速(Lagrangian 平均。v は南が正) | m/s |
| $`u_S`$, $`v_S`$ | Stokes 輸送の速さ(Wsx・Wsy) | m/s |
| $`E_r`$, $`D_b`$, $`D_{lim}`$, $`D_r`$ | ローラーのエネルギー(Wr)、砕波の散逸(Wb)、上限で除いた分、ローラーの散逸 | J/m², W/m² |
| $`\omega`$, $`\sigma`$, $`U_\theta`$ | 角周波数 2π/T、固有角周波数、平均波向の向きの流速成分 | 1/s, 1/s, m/s |
| $`\gamma`$, $`\beta`$ | 砕波指標(0.78)、ローラーの散逸係数(0.1) | — |
| $`\rho`$, $`g`$ | 海水の密度(1025)、重力加速度(9.8) | kg/m³, m/s² |
| $`n`$(摩擦の式) | Manning の粗度 | s/m^(1/3) |
| $`\nu_w`$, M | 砕波の渦動粘性(Wnu)、その係数 | m²/s, — |

## 判定

`Run.sh` が次の 12 項目を判定し、すべて満たせば合格です。2〜9 は `Check_wfcurrent.py` が、最終出力の中央の行(j = 4)の
水深 0.1 m 以上の波浪セルで判定します(一様性は全行)。12 も `Check_wfcurrent.py` が、全行で判定します。

**1. reference と一致する**(基本。`../Scripts/Run_case.sh`・`Compare_ref.sh`)。`result/` の `Log.txt`・`E9998.txt`・`v9998.txt`・
`wavefield.csv` の数値を `reference/` の同じ位置の数値と比べます(`Log.txt` の 4 列目の Runge と、`wavefield.csv` の反復の回数 iter・
収支の残差 imbalance_W を含む全列)。$`a`$ は計算、$`b`$ は reference、
$`q`$ は印字の最終桁です。`param.txt` が `reference/param.txt` と違うときは、比較できないとして止めます。

```math
\mathrm{round}\!\left(\frac{\lvert a - b\rvert}{q}\right) = 0
```

**2. セットアップ**(setup)。全行の水位の差が 1e-4 m 以下。水深 0.1 m 以上の両セルの面(111 面)で、面の釣り合いの
残差が許容 $`0.02\,\lvert\mathrm{rhs}\rvert + 5\times10^{-6}`$ m/s² 以下。砕波の始まり $`i_b`$($`H \ge 0.98\,H_b`$、
$`H_b = (0.88/k)\tanh(\gamma kh/0.88)`$ の最初のセル)が $`i_b > 11`$。$`s_i = -H_i^2 k_i/(8\sinh 2k_ih_i)`$ として

```math
\max_{1 \le i \le i_b - 2}\left\lvert(\eta_i - \eta_1) - (s_i - s_1)\right\rvert \le 0.02\,\lvert s_{i_b-2} - s_1\rvert,
\qquad 0.92\,K \le \frac{\eta_{i+1} - \eta_{i-1}}{z_{i+1} - z_{i-1}} \le 1.04\,K
```

右の式は $`i > i_b`$ で水深 0.3〜1.5 m のセル(5 セル以上)。

**3. 一様水深の沿岸流**(flat)。全行の差が水位 1e-5 m・v 1e-4 m/s 以下、セルごとの閉じた形との差
$`\max\lvert v - \hat v\rvert \le 0.02\max\lvert v\rvert`$、積分の比 $`\lvert\sum\tau_y/\sum F_y - 1\rvert \le 0.02`$、全セルで $`v < 0`$
(北向き)、岸沖の面の釣り合いの相対残差(理論の式の左辺と右辺の差 ÷ 右辺)が 0.01 以下、$`\max\lvert u\rvert \le 0.01\max\lvert u_S\rvert`$。

**4. 海浜の沿岸流**(long・基本・cur)。閉じた形との差が $`0.05\max\lvert v\rvert`$ 以下、積分の比が ±2 % 以内、全行の v の差が
$`0.01\max\lvert v\rvert`$ 以下、v の最大(北向き)のセルの $`D_b`$ が $`D_b`$ の最大の 50 % 以上、$`D_b > 10^{-3}\max D_b`$ に
なる最初のセルより沖で $`\lvert v\rvert \le 0.01\max\lvert v\rvert`$、$`\max\lvert u\rvert \le 0.05\max\lvert u_S\rvert`$。

**5. ローラー**(基本と long)。外力 $`F_y`$ の最大のセルが long より岸側で、沿岸流の重心 $`\sum x\lvert v\rvert/\sum\lvert v\rvert`$ が
3 m 以上岸側。理論の節のローラーの収支の残差が、台帳(`wavefield.csv` の最後の行の breaking_W + limit_W を幅 80 m で割る)の
1 % 以下。ローラーのエネルギーが、項目 4 の沖のセルで最大の 1 % 以下。

**6. 双方向の連成**(cur)。項目 4 と 5 の収支(ドップラーの位相速度と $`\sigma/\omega`$ の重み)に加えて、基本との波高の
相対変化の最大が $`10^{-4}`$〜0.05、波の台帳(作用量 × ω)の残差が流入の $`10^{-6}`$ 以下。

**7. 拡散項**(diff)。全行の差が水位 1e-4 m・v $`0.01\max\lvert v\rvert`$ 以下、積分の比が ±2 % 以内、沿岸流の最大の低下
$`1 - \max\lvert v\rvert/\max\lvert v_{\mathrm{base}}\rvert`$ が 0.01〜0.2、分布の広がり($`\lvert v\rvert`$ を重みとする位置の標準偏差)が
基本の 1.02 倍以上。

**8. 砕波による水平混合**(mix)。出力の Wnu と、出力の $`E_r`$・水深から組み立てた $`\nu_w`$ の差が $`\nu_w`$ の最大の $`10^{-4}`$
以下、$`\nu_w`$ の最大のセルの $`D_b`$ が最大の 50 % 以上。全行の差が水位 1e-4 m・v $`0.01\max\lvert v\rvert`$・Wnu
$`10^{-3}\max\nu_w`$ 以下、積分の比が ±2 % 以内、最大の低下が 0.01〜0.3、広がりが 1.02 倍以上。

**9. 90° 回した格子**(rot と基本、rotdiff と diff)。セル $`(i, j)`$ を $`(9 - j, i)`$ へ写し、東向きの成分を南向きへ、南向きの
成分を符号を変えて東向きへ写した場の差の最大が、水位 1e-4 m 以下、u・v は元の格子の $`\max\lvert v\rvert`$ の $`10^{-3}`$ 以下、
Wh・Wr・Wfx・Wfy・Wsx・Wsy はそれぞれの場の最大の $`10^{-3}`$ 以下。側方 Neumann の辺の扱い(鏡像セル。ENCflow 独自)が
東西の辺でも同じ解を出すことを見ます。

**10. 再開**(`Run.sh`)。rt1 → rt2 の `save_rt/` の `state.dat`・`swflow_enc.dat`・`wavefield.dat` と、`result_rt2/` の `E9998.bil`・
`v9998.bil`・`Wr9998.bil` が、通し計算(`save_all/`・`result/`)とバイト単位で一致する。加えて、再開した時刻(90 s。次の波の更新は 120 s)に
書く分布(`result_rt2/` の番号 0000)が、前半の終わりに書いた分布(`result_rt1/` の番号 9998)と、水位・流速と波の出力の 12 の量
(E・u・v・Wh・Wa・Wu・Wb・Wfx・Wfy・Wsx・Wsy・Wr)のすべてで、バイト単位で一致する。

**11. 不正な設定**(`Run.sh`)。`wf_flow = 3` が「wf_flow must be 0」の表示で止まる。

**12. 計算しないセルでできた岸**(mask と flat)。最終出力の列 1〜120 の全行で、水位・波高の差(m)と流速の差(m/s)が
$`10^{-6}`$ 以下。

```math
\max_{i \le 120,\,j}\left|\phi^{\mathrm{mask}}_{i,j} - \phi^{\mathrm{flat}}_{i,j}\right| \le 10^{-6},
\qquad \phi = \eta,\ u,\ v,\ H_{m0}
```

## 結果

![結果: 波高、set-up、set-down、砕波帯の勾配](figs/result_setup.webp)

**図 2** setup の中央の行。(a) 規則波の波高と飽和砕波 γh。(b) 砕波帯の set-up と Bowen らの勾配(破線)。(c) 砕波帯より沖の
set-down と Longuet-Higgins & Stewart の式。(d) 砕波帯の勾配の比 K。灰色の帯は判定の許容(±0.97 mm、−8 %〜+4 %)です。

![結果: 沿岸流と閉じた形、セルごとの差、水平混合](figs/result_current.webp)

**図 3** 北向きの沿岸流 −v(中央の行)。(a) flat と閉じた形。(b) 海浜の基本(ローラーあり)と long(ローラーなし)と、それぞれの
閉じた形。(c) 閉じた形との差 ÷ 流速の最大(帯は海浜の許容 ±5 %、破線は flat の ±2 %)。(d) 基本・diff・mix の沿岸流。

| 構成 | 量 | 値 | 許容 |
|---|---|---|---|
| setup | 面の釣り合いの残差(111 面)/ 許容 | 0.00 | 1 |
| setup | set-down の差の最大(i ≤ 94。砕波の始まり i = 96) | 0.081 mm | 0.97 mm |
| setup | 砕波帯の K(12 セル。Bowen 0.1858) | 0.1766〜0.1834 | 0.1709〜0.1932 |
| flat | 閉じた形との差 / 積分の比 | 0.87 %(i = 117)/ 0.9863 | 2 % / ±2 % |
| flat | 岸沖の面の相対残差 / max u ÷ max u_S | 2.77e-4 / 4.0e-7 ÷ 0.0336 | 1e-2 / 1 % |
| mask | flat との差の最大: 水位 / u / v / 波高 | 3.7e-9 m / 2.3e-10 / 3.0e-8 m/s / 1.2e-7 m | 1e-6 |
| long | v の最大 / 閉じた形との差 / 積分の比 | 0.2241 m/s / 2.89 %(i = 89)/ 1.0020 | — / 5 % / ±2 % |
| 基本 | v の最大 / 閉じた形との差 / 積分の比 | 0.2289 m/s / 2.78 %(i = 90)/ 1.0003 | — / 5 % / ±2 % |
| 基本 | 外力の最大・重心のずれ / ローラーの収支の残差 | +1 セル・+7.0 m / 0.00 % | > 0・3 m / 1 % |
| cur | 閉じた形との差 / 積分の比 / ローラーの収支 | 2.76 % / 1.0003 / 0.01 % | 5 % / ±2 % / 1 % |
| cur | 波高の相対変化の最大 / 台帳の残差 ÷ 流入 | 1.72e-3 / 1.8e-7 | 1e-4〜0.05 / 1e-6 |
| diff | 積分の比 / 最大の低下 / 広がり | 0.9986 / 3.6 % / +5.5 % | ±2 % / 1〜20 % / 2 % |
| mix | Wnu の差 ÷ ν_w の最大 / 積分の比 / 最大の低下 / 広がり | 3.3e-7 / 1.0055 / 3.2 % / +3.7 % | 1e-4 / ±2 % / 1〜30 % / 2 % |
| rot・rotdiff | 水位の差 / v の差 | 2.07e-6・1.1e-13 m / 4.66e-5・4.6e-13 m/s | 1e-4 m / 2.29e-4・2.21e-4 m/s |

- 回帰の 4 ファイルは reference と全桁が一致し、再開の 6 ファイルと、再開した時刻の 12 の分布はバイト単位で一致し、
  `wf_flow = 3` は止まります。
- set-up の勾配の比 K は、沖側の端(x = 985 m、h = 1.44 m)で 0.1766、汀線側の端(x = 1095 m、h = 0.32 m)で 0.1834 と、
  浅いほど Bowen らの浅水の極限 0.1858 に近づきます(図 2 (d))。
- flat の戻り流れの摩擦は、セットアップの勾配の 23〜24 % を担います。GLM の流速 $`u^L`$ は 4e-7 m/s で、閉じた海盆の岸沖の
  正味の流量 0 を表します。
- 海浜の閉じた形との差は、砕波の始まりの外縁(i = 89〜90、x ≈ 890 m)で最大になり、計算の方が強く流れます(図 3 (c))。
  外力が急に立ち上がる所を ENC の斜めの面の移流が沿岸流を横へならすため(数値的な横混合。developer.md §90.5)とされる差で、
  この検定の結果では切り分けていません。沿岸流の最大は閉じた形の最大より約 2 % 低くなります(比 0.979)。
- ローラーは外力の最大を 1 セル、沿岸流の重心を 7.0 m 岸側へずらします。ローラーのエネルギーの収支は
  4104.5 W/m = 散逸 4099.5 + 汀線への流出 5.1 W/m で閉じます。
- cur では、流れの作用で波高が最大 0.17 % 変わり、沿岸流の最大は 0.08 % 下がります。沿岸流は波の進む向きにほぼ直交し、
  群速度より十分遅いので、作用は弱い構成です。
- 拡散項(diff)と砕波の混合(mix)は、沿岸流の最大を 3.6 %・3.2 % 下げ、分布を 5.5 %・3.7 % 広げます。mix の ν_w の最大は
  砕波帯の中の 0.54 m²/s(i = 94、$`D_b`$ が最大の 75 %)です。
- 海浜の構成の行の差は、v の最大に対して long 0.06 %・基本 0.10 %・cur 0.09 % です(許容 1 %)。行の差と回した格子の差のうち、
  余裕が最も小さいのは diff の水位の行の差で、許容の 0.23 倍です。

![結果: 計算しないセルでできた岸の、辺の角と、岸の列の沿岸流](figs/result_mask.svg)

**図 4** mask と flat。(a) mask の北東の角。岸のすぐ隣の列 120 の、開いた面(矢印)と、計算しないセルの側へ向かう閉じた
斜めの面(×)。辺の外(行 0)でも同じ形が続きます。(b) 列 120 の北向きの沿岸流。

- 岸を計算しないセルで作っても、沿岸流は全行で 0.0265 m/s で、格子の端の壁で作った flat と単精度の出力の桁まで一致します
  (図 4 (b))。辺の外へ向かうこの斜めの面を閉じずに解くと、岸の列の流れは行ごとに 0.017〜0.059 m/s とばらつき、平均も
  変わります(試算。developer.md §230)。

## 限界

- 理論の比較は、岸沿いに一様な海浜と平坦な海底だけです。沿岸方向に変わる地形(突堤・離岸流の循環)、岸沖に閉じない
  流れ、浅い砂州は確かめません。
- 一様勾配の海浜に沿う沿岸流は、開口の振り替えの既定 `f_opening_dynamic = 3` では判定を通りません(developer.md §68.41 の
  比較で、閉じた形との差 6.3〜7.7 %、積分の比 0.947〜0.953)。3 は一様な斜面の斜めの開口を全部開き、その摩擦が $`\Delta z/h`$ に
  一次の偏りを持つためで、積分の比は Δx = 20・10・5 m で 0.899・0.953・0.976 と Δx に一次で 1 に近づきます(2 では 0.993・
  1.000・0.999)。このため flat 以外の構成は 2 を明示します。偏りの原因と対策は未解決です。
- 側方 Neumann の境界面では、移流項の既定の値の組み合わせ(`f_advection_donor = 4`・`f_advection_lateral = 2`)が効かないので、
  汀線のように流れが急に変わる所から、ごく小さな岸沿いの差が広がります(行の差は v の最大の約 0.1 %。
  [移流項のスキーム](../../docs/users_guide/advection.md) §4.4)。
- 閉じた形との差の 3 % は ENC の斜めの面の移流による横の混合とされ(developer.md §90.5)、格子に依るはずですが、この検定は
  Δx = 10 m だけで、格子を変えた切り分けはしていません。
- 砕波の渦動粘性の式の形は XBeach の実装により、Battjes (1975) の原論文とは照合していません。係数 M は 1 だけです。
- 流れの波への作用は弱い構成だけです。逆流・順流・阻止は [test/wfdoppler](../wfdoppler/README.md) で確かめます。
- 側方 Neumann の辺に接する計算しないセルは、岸沿いにまっすぐな岸(mask)だけで確かめます。海セル(`fn_sw`)が辺に接する所は
  確かめません(その境目の扱いは[境界条件](../../docs/users_guide/boundary.md)の限界)。

## 実行

```
make
./Run.sh            # 逐次 + reference との比較 + 12 項目の判定(1 スレッドで約 3 分)
./Run_MPI.sh 2      # MPI(2 ランク。行が 8 なので np ≤ 4)
python3 Fig.py      # 図 1〜4 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

合否は、reference との比較(項目 1)と `Check_wfcurrent.py`(項目 2〜9・12)、`Run.sh` の中の比較(項目 10・11)で決めます。
`Run_MPI.sh` は、long・rot・cur・diff・rotdiff・mix と再開を N ランクで回して同じ判定を行い、rot・cur・diff・rotdiff・mix・mask の
分布と `wavefield.csv` を同じバイナリの 1 ランクの計算とバイト単位で比べます。reference は、人間が結果を確かめてから `./Run.sh -u` で
作り直します(CLAUDE.md の絶対規律 1)。CI は、夜間に逐次・MPI(np = 1・2・4)・`-fcheck=all` のビルドで回します
(時間が長いので、毎 push の CI には入っていません)。

| ファイル | 内容 |
|---|---|
| `make_z.py` | 地形 `z.txt`・`z_rot.txt` と領域マスク `mask.txt` の生成(入力はコミット済み) |
| `param.txt` ほか `param_*.txt` | 構成ごとのパラメータ(13 本) |
| `Run.sh`・`Run_MPI.sh` | 実行と判定(項目 1〜12) |
| `Check_wfcurrent.py` | 判定(項目 2〜9・12。標準ライブラリだけ) |
| `reference/` | 比べる相手の `Log.txt`・`E9998.txt`・`v9998.txt`・`wavefield.csv`・`param.txt` と、ビルドの記録(`env/`) |
| `Fig.py` | 図 1〜4(`Check_wfcurrent.py` の読み込みと分散関係の関数を使う) |
| `result*/` | 計算結果。判定は最終出力(`*9998.bil`)を使う |

## 関連文書

- [沿岸の波浪場](../../docs/users_guide/wavefield.md) — 流れへの作用(`wf_flow`)・ローラー・外力の立ち上げ・砕波による水平混合・側方の境界
- [沿岸の波浪場の解説](../../docs/users_guide/wavefield_models.md) §6 — 放射応力・ローラー・GLM・水平混合・側方 Neumann の式
- [移流項のスキーム](../../docs/users_guide/advection.md) §4.4 — 側方 Neumann の境界面と移流項の既定
- developer.md §90.4・§90.5(段 W2 の実装と検証)・§90.12(側方 Neumann の辺の拡散項)・§90.13(砕波による水平混合)・
  §90.19(側方 Neumann の境界面の移流項)・§230(側方 Neumann の辺に接する計算しないセル)・§68.41(`f_opening_dynamic = 3` と
  海浜の沿岸流)
- 例題 [longshore_lab](../../examples/longshore_lab/README.md) — 斜めに寄せる波が起こす沿岸流を、大型水槽の実験と比べる
- [test/wfshoal](../wfshoal/README.md)(波の変形)・[test/wfdoppler](../wfdoppler/README.md)(流れの波への作用)・[test/wfsed](../wfsed/README.md)(沿岸漂砂)

## 参考文献

[^lhs64]: Longuet-Higgins, M. S. & Stewart, R. W. (1964) Radiation stresses in water waves; a physical discussion, with applications. Deep-Sea Research 11, 529–562. 沖の set-down は Longuet-Higgins, M. S. & Stewart, R. W. (1962) Radiation stress and mass transport in gravity waves, with application to 'surf beats'. J. Fluid Mech. 13, 481–504。
[^bowen68]: Bowen, A. J., Inman, D. L. & Simmons, V. P. (1968) Wave 'set-down' and set-up. J. Geophys. Res. 73(8), 2569–2577.
[^am78]: Andrews, D. G. & McIntyre, M. E. (1978) An exact theory of nonlinear waves on a Lagrangian-mean flow. J. Fluid Mech. 89, 609–646.
[^walstra00]: Walstra, D. J. R., Roelvink, J. A. & Groeneweg, J. (2000) Calculation of wave-driven currents in a 3D mean flow model. Proc. 27th ICCE, 1050–1063.
[^ruessink01]: Ruessink, B. G., Miles, J. R., Feddersen, F., Guza, R. T. & Elgar, S. (2001) Modeling the alongshore current on barred beaches. J. Geophys. Res. 106(C10), 22451–22463.
[^svendsen84]: Svendsen, I. A. (1984) Wave heights and set-up in a surf zone. Coastal Engineering 8, 303–329.
[^rb97]: Reniers, A. J. H. M. & Battjes, J. A. (1997) A laboratory study of longshore currents over barred and non-barred beaches. Coastal Engineering 30, 1–22.
[^battjes75]: Battjes, J. A. (1975) Modeling of turbulence in the surf zone. Proc. Symposium on Modeling Techniques, ASCE, San Francisco, 1050–1061.(砕波の渦動粘性 ν = M h (D/ρ)^{1/3}。式の形は XBeach の nuhfac の実装による。原論文は未照合)
[^xbeach]: Roelvink, D., Reniers, A., van Dongeren, A., van Thiel de Vries, J., McCall, R. & Lescinski, J. (2009) Modelling storm impacts on beaches, dunes and barrier islands. Coastal Engineering 56, 1133–1152. 定式と既定値は XBeach マニュアル(xbeach.readthedocs.io)と公開ソース(params.F90)による。
