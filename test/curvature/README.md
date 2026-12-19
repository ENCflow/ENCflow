# test/curvature — 凹円弧を流れる混合体の曲率項と定常 1 次元解

[English](en/README.md)

斜面の凹んだ円弧を流れる混合体の定常流を、曲率項(`f_dbcurv`)なしとありで回し、全行平均の流動深を
定常 1 次元の常微分方程式(ODE)の数値解と比べる検定です。曲率項は、地形の曲率による遠心加速度を
地盤に直角な荷重に加え、降伏摩擦を増やします([混合体流動](../../docs/users_guide/massflow.md) §2)。

直線の斜面では、両構成とも全行平均の流動深が Voellmy の等流深に 0.5 % 以内で一致します。円弧の上では
区間の平均が ODE に 0.6 % 以内で一致し、曲率項による厚化(区間の平均 0.0103 m)は ODE の差(0.0101 m)の
1.02 倍です。判定は全行平均だけを見ます。流入に近い斜面 A では、行どうしの流動深が最大で 69 % 違います。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 縦断・円弧の形・平面・曲率項の倍率](figs/setup.webp)

**図 1** 配置。(a) 縦断。直線の斜面 A、半径 80 m の凹円弧、直線の斜面 B が続き、円弧は両方の斜面に接します。
区間 A・C・B は判定に使う計測区間です。(b) 円弧の形(縦横同じ縮尺)。円弧の上の流れには、地盤に直角な荷重を
増やす遠心加速度 $`a_c = u_s^2/R`$ が働きます。(c) 平面。幅 8 m の帯の西端の 8 セルから混合体を流し込み、
東端から自由に流し出します。(d) 曲率項の倍率 $`F`$。区間 A の始まり(x = 30 m)から積分した定常 ODE の
曲率項ありの解で評価したもので、円弧の始まりで 1.46、終わりで 1.08、直線の斜面では 1 です。

| 項目 | 値 |
|---|---|
| 領域 | 220 m × 8 m(220 × 8 セル、Δx = Δy = 1 m) |
| 地形 | 斜面 A(tanθ = 1.0、x ≤ 60 m)→ 凹円弧(R = 80 m、x = 60〜93.58 m)→ 斜面 B(tanθ = 0.3)。東端 x = 220 m で z = 0。`make_init.py` が `zinit.txt` を書く |
| 流入 | 西端の 8 セルの区間流入。水 Q = 16 m³/s と、水に対する土砂の体積比 `inflow_cs = 0.8`。混合体の単位幅流量 q_m = 16 × 1.8 / 8 = 3.6 m²/s、濃度 0.8/1.8 = 0.444 |
| 境界 | 東辺は自由流出(`f_bc_e = 1`)。北と南の辺は壁 |
| 流動則 | `f_debris = 1`、`f_dbed = 0`(河床との交換なし。等価流体)、`f_dbres = 4`(Voellmy、μ = 0.2、ξ = 500 m/s²)、`db_vstop = 0.05` m/s |
| 急勾配の補正 | `f_gravity_correction = 1`(有効重力 g cos²θ。抵抗は水平の式のまま。既定は 2) |
| 近傍 | `p_diagratio = 0`(4 近傍。4 近傍の経路を確かめるため) |
| 初期 | 乾いた斜面(流れなし) |
| 計算時間 | dt = 0.02 s、80 s。最終状態を `save_off/`・`save_on/` の `state.dat` に書く |
| 計測区間 | A: x = 30〜55 m、C: x = 65〜93.58 m(円弧の始まりの 5 m 下流から円弧の終わりまで)、B: x = 150〜210 m。セル中心が区間に入る列の、全 8 行の平均 |

構成は 2 つで、`f_dbcurv` と保存先のほかは同じです。

| 構成 | `f_dbcurv` | 最終状態 | 判定の項目 |
|---|---|---|---|
| off | 0(曲率項なし。対照) | `save_off/state.dat` | 1・2・3 |
| on | 1(曲率項あり) | `save_on/state.dat` | 1・2・3 |
| off と on の差 | — | — | 2′・4 |

## 理論

**等価流体の Voellmy 則。** `f_dbed = 0` では河床との交換がなく、水 $`h`$ と土砂の厚さ換算 $`h_s`$ が同じ速度で
動く混合体は、深さ $`h_t = h + h_s`$ の 1 つの流体として流れます。抵抗の減速度は、降伏項と速度の 2 乗の項の和です
[^voellmy55]。

```math
a_f = g_e\,\mu\,F + \frac{g_e\,u^2}{\xi\,h_t},
\qquad
g_e = \frac{g}{1 + z'^2} = g\cos^2\theta
```

$`g_e`$ は急勾配の有効重力[^ni19]で、$`F`$ は曲率項の倍率(曲率項なしでは 1)です。`f_gravity_correction = 1` では
この式を水平の流速 $`u`$ と鉛直の深さ $`h_t`$ のまま使います([急勾配の重力補正](../../docs/users_guide/steep_slope.md) §2.3)。

**直線の斜面の等流。** 勾配 $`\tan\theta = -z'`$ が一定で $`F = 1`$ なら、等流では重力の斜面方向の成分と抵抗が
釣り合います。単位幅流量 $`q_m = u\,h_t`$ を使うと、等流深が決まります。

```math
g_e\tan\theta = g_e\,\mu + \frac{g_e\,q_m^2}{\xi\,h_n^3}
\quad\Longrightarrow\quad
h_n = \left(\frac{q_m^2}{\xi\,(\tan\theta - \mu)}\right)^{1/3}
```

この検定の値では $`h_{nA} = 0.3188`$ m($`u = 11.29`$ m/s)、$`h_{nB} = 0.6376`$ m($`u = 5.65`$ m/s)です。
$`g_e`$ は両辺で消えるので、この等流深は $`\cos^2\theta`$ の補正によりません。既定の `f_gravity_correction = 2` では
抵抗を斜面に沿う量で評価し直すので、等流深が変わります([test/volcano](../volcano/README.md)・
[test/dbslope](../dbslope/README.md))。

**曲率項。** 地形の曲率による遠心加速度 $`a_c`$ を地盤に直角な荷重に足し、降伏項に倍率を掛けます。RAMMS に
Fischer らが入れた曲率項[^fischer12]と同じ扱いです。

```math
F = \max\!\left(0,\ 1 + \frac{a_c}{g_n}\right),
\qquad
a_c = \frac{u^2\,z''}{\sqrt{1 + z'^2}},
\qquad
g_n = \sqrt{g\,g_e} = g\cos\theta
```

円弧の上では $`z'' = 1/(R\cos^3\theta)`$ なので $`a_c = u_s^2/R`$($`u_s = u/\cos\theta`$ は斜面に沿う速さ)で、
図 1 (b) の遠心加速度そのものです。この検定の円弧の始まりでは $`a_c = 3.19`$ m/s²、$`F = 1.46`$ です。2 次元の
計算では $`u^2 z''`$ の代わりに $`\mathbf{u}^{\mathsf T}\mathbf{H}\mathbf{u}`$($`\mathbf{H}`$ は $`z`$ のヘッセ行列。
3×3 の中心差分)を使います。倍率は降伏項にだけ掛け、速度の 2 乗の項には掛けません(RAMMS[^christen10] と同じ扱い)。
円弧の始まりの抵抗は、降伏項 $`\mu = 0.2`$ に対して速度の 2 乗の項 $`u^2/(\xi h_t)`$ が 0.80 です。倍率 1.46 は
抵抗の 2 割を占める降伏項にだけ掛かるので、抵抗の全体は 9 % しか増えません。

**定常 1 次元の ODE。** 横断方向に一様な定常流では $`q_m = u\,h_t`$ が一定で、運動量の式(圧力・移流・重力・抵抗)は
次の常微分方程式になります。

```math
\left(g_e - \frac{u^2}{h_t}\right)\frac{dh_t}{dx}
= g_e\,(-z' - \mu F) - \frac{g_e\,u^2}{\xi\,h_t},
\qquad
u = \frac{q_m}{h_t}
```

流れはどこでも射流です(フルード数 $`u/\sqrt{g_e h_t}`$ は斜面 A の等流で 9.03、斜面 B の等流で 2.36)。下流の影響が
上流へ伝わらないので、区間 A の始まり x = 30 m で $`h_t = h_{nA}`$ とし、刻み 0.01 m の 4 次のルンゲ・クッタ法で
下流へ積分します(`Check_curvature.py` の `ode_profile`)。解析解はなく、ENCflow と独立に解いたこの 1 次元の解と
比べます。曲率項なしとありの 2 本を作り、それぞれ同じ構成の計算と比べます。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`h_t`$ | 混合流動深(水 $`h`$ と土砂の厚さ換算 $`h_s`$ の和) | m |
| $`u`$ | 水平の流速 | m/s |
| $`u_s`$ | 斜面に沿う速さ $`u/\cos\theta`$ | m/s |
| $`q_m`$ | 混合体の単位幅流量(3.6) | m²/s |
| $`z'`$, $`z''`$ | 地形の 1 階・2 階の微分 | —, 1/m |
| $`\theta`$ | 斜面の傾き | — |
| $`R`$ | 円弧の半径(80) | m |
| $`\mu`$ | Voellmy の摩擦係数(0.2) | — |
| $`\xi`$ | Voellmy の乱流係数(500) | m/s² |
| $`g`$ | 重力加速度(実行ファイルの既定 9.8) | m/s² |
| $`g_e`$, $`g_n`$ | 有効重力 $`g\cos^2\theta`$、地盤に直角な重力 $`g\cos\theta`$ | m/s² |
| $`a_c`$ | 遠心加速度 | m/s² |
| $`F`$ | 降伏項の倍率 | — |
| $`h_{nA}`$, $`h_{nB}`$ | 斜面 A・B の Voellmy の等流深 | m |
| $`a_f`$ | 抵抗の減速度 | m/s² |

## 判定

`Check_curvature.py` は、最終状態(80 s)の `state.dat` から $`h_t = h + h_s`$ を読み、全 8 行で平均した
$`\bar h_t(x)`$ を、セル中心が区間に入る列で平均します($`\langle h_t\rangle_A`$ など)。ODE の区間平均
$`\langle h_{\mathrm{ode}}\rangle_C`$ は、同じセル中心(区間 C の 29 列、x = 65.5〜93.5 m)で取った ODE の解の平均です。
全項目が通れば合格です。

**1. 斜面 A の等流**(off・on)。

```math
\frac{\lvert\langle h_t\rangle_A - h_{nA}\rvert}{h_{nA}} < 0.05
```

**2. 斜面 B の等流**(off・on)と、**2′. 直線の斜面で曲率項が消える**。

```math
\frac{\lvert\langle h_t\rangle_B - h_{nB}\rvert}{h_{nB}} < 0.05,
\qquad
\frac{\lvert\langle h_t\rangle_B^{\mathrm{on}} - \langle h_t\rangle_B^{\mathrm{off}}\rvert}{h_{nB}} < 0.01
```

**3. 円弧の上が ODE に合う**(off・on。それぞれ同じ構成の ODE と比べる)。

```math
\frac{\lvert\langle h_t\rangle_C - \langle h_{\mathrm{ode}}\rangle_C\rvert}{\langle h_{\mathrm{ode}}\rangle_C} < 0.10
```

**4. 曲率項の効果が ODE に合う**。

```math
0.7 \le r \le 1.4,
\qquad
r = \frac{\langle h_t\rangle_C^{\mathrm{on}} - \langle h_t\rangle_C^{\mathrm{off}}}
         {\langle h_{\mathrm{ode}}\rangle_C^{\mathrm{on}} - \langle h_{\mathrm{ode}}\rangle_C^{\mathrm{off}}}
```

区間 C を円弧の上に置くのは、曲率項が円弧の上で働くためです。円弧の下流では、行どうしの流量の再配分が進みます。

## 結果

![結果: 全長の縦断・円弧のまわり・厚化・判定の値](figs/profile.webp)

**図 2** 最終状態(80 s)。(a) 全長の混合流動深。色の線は全行平均、薄い青の帯は off の行の最小から最大、黒の線は
定常 ODE です。灰色の帯は項目 1・2 の許容(等流深 ±5 %)です。(b) 円弧のまわりの拡大(点は全行平均)。
(c) 曲率項による厚化(on − off)。太い線は区間 C の平均、灰色の帯は項目 4 の許容(ODE の区間平均の 0.7〜1.4 倍)
です。(d) 判定の値と許容(対数)。白抜きの点は判定しない参考の値(区間 A の行の幅)です。

| 項目 | 計算 | 基準 | ずれ | 許容 | 判定 |
|---|---|---|---|---|---|
| 1 区間 A(off・on) | 0.3172 m・0.3172 m | $`h_{nA}`$ = 0.3188 m | 0.50 %・0.50 % | 5 % | 合格 |
| 2 区間 B(off・on) | 0.6375 m・0.6375 m | $`h_{nB}`$ = 0.6376 m | 0.02 %・0.02 % | 5 % | 合格 |
| 2′ 区間 B の on − off | 1.7e-5 m | 0 | 0.0026 %(ログの表示は 0.00 %) | 1 % | 合格 |
| 3 区間 C(off) | 0.3878 m | ODE 0.3858 m | 0.51 % | 10 % | 合格 |
| 3 区間 C(on) | 0.3981 m | ODE 0.3960 m | 0.54 % | 10 % | 合格 |
| 4 区間 C の厚化 | 0.0103 m | ODE 0.0101 m | r = 1.02 | 0.7〜1.4 | 合格 |

- 直線の斜面: 区間 A の全行平均は、両構成とも等流深より 0.50 % 薄くなります(原因は切り分けていない)。区間 B では
  0.02 % 以内です。区間 B の on と off の差は 0.0026 % で、曲率項は直線の斜面で消えます。
- 円弧の上: ENCflow の遷移は ODE より約 0.4 m 上流で立ち上がります。等流深 A と B の中間(0.478 m)に達する位置は、
  ENCflow が x = 92.70 m(off)・91.31 m(on)、ODE が 93.11 m・91.70 m です。
  - 区間 C で ENCflow が ODE より 0.51 %・0.54 % 厚いのは、主にこの位置のずれのためです。ODE を 0.4 m 上流へずらして
    同じセル中心で取ると、ENCflow のほうが 0.08 %・0.07 % 薄くなります。
  - セル中心での ENCflow − ODE は −0.0013〜+0.0047 m です。正の最大(x = 93.5 m)は、位置のずれ 0.4 m と遷移の勾配
    0.011 m/m の積(0.0044 m)にほぼ当たります。
- 厚化: 区間 C の平均で ENCflow 0.0103 m、ODE 0.0101 m(比 1.02)、off の流動深に対して 2.7 %・2.6 % です。
  - 最大は、ENCflow が x = 92.5 m の 0.0152 m、ODE が円弧の終わり(x = 93.58 m)の 0.0154 m です。
  - 円弧の下流では厚化が減り、x = 120.5 m で両方とも 0.0019 m、x = 150.5 m で 1e-4 m です。ENCflow と ODE の
    減り方が重なります。
- 行の差(都合の悪い結果): 斜面 A では行どうしの流動深が揃いません。off の列ごとの行の最大と最小の差は、行の平均に対して
  x = 21.5 m で最大の 69 %、区間 A の行ごとの平均で 22 %(0.289〜0.360 m。南北に対称)です。
  - 差は下流へ減り、x = 65.5 m で 16 %、x = 85.5 m で 0.7 %、x = 135 m より下流で 0.02 % 以下です。区間 C の
    行ごとの平均の差は 5 %、区間 B は 0.002 % です。
  - 判定は全行平均だけを見るので、この差は判定に入りません(図 2 (d) の白抜きの点)。原因は切り分けていません。

## 限界

- 流れの向きの 1 次元の凹円弧だけです。横断方向の曲率(谷底・屈曲部)と凸の地形($`F < 1`$。$`F = 0`$ の浮き上がり)は
  確かめません。
- `f_gravity_correction = 1`・4 近傍・Voellmy 則(`f_dbres = 4`)の組だけです。既定の `f_gravity_correction = 2`
  (斜面に沿う抵抗)・ほかの抵抗則(1〜3)での曲率項は、この検定では確かめていません。既定の 8 方向は、Run.sh に
  入れていない計算で全項目が合格します(区間 A 0.26 %、区間 C 0.77 %・0.78 %、比 1.01)。`f_dbres = 5` は
  垂直応力によらないので、`f_dbcurv = 1` との組は初期化で止まります(developer.md §28.10)。
- 定常流だけです。土塊を放出する非定常の流れは比べません。変形する土塊は前縁の減速と積み上がりで散逸し、質点の解と
  比べられないためです(developer.md §28.10)。
- 曲率項の効果は流動深の 3 % ほどで、許容 0.7〜1.4 は効果の 3〜4 割より大きい誤り(符号・桁・掛ける項の取り違え)を
  捉えるものです。
- 判定は全行平均です。斜面 A の行の差は判定に入りません。流入から区間 A の始まりまでの発達も比べません。

## 実行

```
make
./Run.sh            # 逐次(2 本で約 1 分以下)
./Run_MPI.sh 2      # MPI(N ランク。既定 2)
python3 Fig.py      # 図 1・図 2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference との比較はしません。合否は `Check_curvature.py` が判定します。`Run.sh` は最終状態を `save_off_serial/`・
`save_on_serial/` に写し、`Run_MPI.sh` は MPI の `save_*/state.dat` をこの逐次の結果とバイトで比べます(既定のビルドでは
違えば不合格。`make OPT=fast` のビルドでは警告だけ。developer.md §172.2)。

| ファイル | 内容 |
|---|---|
| `make_init.py` | 地形 `zinit.txt` の生成。斜面と円弧の定数を `Check_curvature.py`・`Fig.py` と共有する |
| `param_off.txt`・`param_on.txt` | 曲率項なし・あり(`f_dbcurv` と保存先のほかは同じ) |
| `Run.sh`・`Run_MPI.sh` | 地形の生成、2 本の実行、判定 |
| `Check_curvature.py` | 判定(項目 1〜4)と定常 ODE の積分 |
| `Fig.py` | 図 1・図 2(`Check_curvature.py` の定数と関数を使う) |
| `save_off/`・`save_on/` | 最終状態の `state.dat`(判定と図に使う) |
| `result/` | 出力。2 本が同じディレクトリに書くので、後に回す on の出力が残る |

## 関連文書

- [混合体流動](../../docs/users_guide/massflow.md) §2 — Voellmy 則と曲率項の式
- [急勾配の重力補正](../../docs/users_guide/steep_slope.md) §2.3 — `f_gravity_correction` の 1 と 2 の等流
- developer.md §28.10(曲率項の定式化と、この検定の組み立て)・§28.11(降伏の停止判定と、斜面 B の行の差)
- [test/volcano](../volcano/README.md)(Voellmy 則の等流)・[test/dbslope](../dbslope/README.md)(急勾配の補正 1・2 の等流)・
  [test/dbonset](../dbonset/README.md)(降伏による静止と動き出し)

## 参考文献

[^voellmy55]: Voellmy, A. (1955): Über die Zerstörungskraft von Lawinen. *Schweizerische Bauzeitung*, 73, 159–165, 212–217, 246–249, 280–285.
[^ni19]: Ni, Y., Cao, Z. and Liu, Q. (2019): Mathematical modeling of shallow-water flows on steep slopes. *J. Hydrol. Hydromech.*, 67(3), 252–259. doi:10.2478/johh-2019-0012.(急斜面の有効重力 $`g\cos^2\theta`$)
[^fischer12]: Fischer, J.-T., Kowalski, J. and Pudasaini, S. P. (2012): Topographic curvature effects in applied avalanche modeling. *Cold Reg. Sci. Technol.*, 74–75, 21–30.
[^christen10]: Christen, M., Kowalski, J. and Bartelt, P. (2010): RAMMS: Numerical simulation of dense snow avalanches in three-dimensional terrain. *Cold Reg. Sci. Technol.*, 63, 1–14.
