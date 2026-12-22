# test/creep — 斜面クリープ(線形拡散)のガウス丘ベンチマーク

[English](en/README.md)

地形変化モジュールの斜面クリープ(`&list_geomorph` の `f_creep = 1`)を、ガウス丘の等方線形拡散の解析解と比べる検定です。
水は置かず(初期水深 0、降雨なし)、地形だけが動きます。4 つのプローブの最大絶対誤差は 2.0e-4 m(丘の高さ 1 m の 0.02 %。
許容 5e-3 m)で、誤差の大きさと符号は修正方程式の主要項から見積もった値に合います。モデルは
[土砂・地形変化](../../docs/users_guide/geomorph.md)の章と[土砂輸送の解説](../../docs/users_guide/sediment.md) §2 にあります。

あわせて、地形の更新だけを加速する係数 morfac について、morfac = 2 × 25 s が morfac = 1 × 50 s と同じ地形を与えること
(MORFAC 方式[^roelvink06]の等価性)と、土層だけが動く深さ依存クリープ(`creep_hstar`)の 4 構成で、岩盤面が動かないこと・
土層の総量が保存されること・土層厚が負にならないことを確かめます。reference とは比べず、解析解と保存則で判定します。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 平面・中央の行の断面・深さ依存クリープの模式・構成の表](figs/setup.webp)

**図 1** 配置。(a) 平面。101 m 四方の領域の中央にガウス丘を置き、四周は壁(流束 0)です。P1〜P4 はプローブで、破線の円は
σ = 10 m です。(b) 中央の行の断面。灰色が初期の地盤、破線と点線が τ = 25・50 s の解析解です。(c) 深さ依存クリープの模式。
土層 $`s_d`$ だけが動き、岩盤面 $`z - s_d`$ は動きません。(d) 6 つの構成。

| 項目 | 値 |
|---|---|
| 領域・格子 | 101 m × 101 m、101 × 101 セル(Δx = Δy = 1 m)、四周は壁 |
| 初期地形 | ガウス丘 $`z_0 = A\exp(-r^2/2\sigma^2)`$、A = 1 m、σ = 10 m。中心はセル (51, 51)(x = y = 50.5 m)。`f_user_routine = "gaussian_hill"`(src/user_geoinfo.f90) |
| 水 | なし(`h0 = 0`、降雨なし) |
| クリープ | 拡散係数 D = `creep_d` = 1 m²/s。曲率は既定の 9 点(`creep_diagratio = 1/3`) |
| 更新 | 毎ステップ(`dt_geomorph = 0`)。Δt = 0.1 s、地形の時間刻み $`\Delta t_s`$ = morfac × Δt = 0.1 s・0.2 s |
| 安定条件 | $`\Delta t_s \le 0.3\,\Delta x^2/D`$ = 0.3 s(初期化時に検査。ログの `creep stability dt limit = 3.000E-01 s`) |
| 計算時間 | 地形時間 τ = morfac × t = 50 s(morfac = 1 で 50 s、morfac = 2 で 25 s) |
| 計測 | プローブ 4 点(P1 中心、P2・P3 x 方向 r = 10・20 m、P4 y 方向 r = 20 m)。1 s ごとに z を CSV に書く(1e-5 m 刻み) |
| 状態の保存 | param.txt と param_hstar_*.txt は終了時の z・$`s_d`$ を save*/state.dat(倍精度)に書く |

| 構成 | 内容 | 判定の項目 |
|---|---|---|
| `param.txt` | 線形クリープ、morfac = 1、50 s。終了時の状態を save/ に保存 | 1 |
| `param_morfac2.txt` | 線形クリープ、morfac = 2、25 s | 1 |
| `param_hstar_thick.txt` | 深さ依存・厚い土層: $`s_{d0}`$ = 10 m、$`H_c`$ = 0.05 m(初期の利用可能率 1) | 1・2・3 |
| `param_hstar_thin.txt` | 深さ依存・薄い土層: $`s_{d0}`$ = 0.02 m、$`H_c`$ = 0.1 m(0.18) | 2・4 |
| `param_hstar_lim.txt` | 深さ依存・供給量制限: $`s_{d0}`$ = $`H_c`$ = 0.002 m(0.63)。中腹で 1 回の更新の流出要求が土層厚を超える | 2・4 |
| `param_hstar_bare.txt` | 深さ依存・裸岩: 土層厚 0 の分布 `sdzero.txt`、$`H_c`$ = 0.1 m(0) | 2・5 |

A・σ・D・中心のセルは、`param*.txt`、`src/user_geoinfo.f90` の `gaussian_hill`、`Check_analytic.py`・`Check_hstar.py` で
対になっています。変えるときは同時に変えてください。

## 理論

**線形拡散と解析解。** 斜面の土壌匍行を、勾配に比例する流量の線形拡散で表します[^culling60]。地形時間 τ(水理時刻 t の
morfac 倍)で書くと、無限平面のガウス丘は分散が 2Dτ ずつ増すガウス形のまま広がります[^carslaw59]。

```math
\frac{\partial z}{\partial \tau} = D\,\nabla^2 z,
\qquad
z_a(r,\tau) = \frac{A\,\sigma^2}{s^2}\exp\!\left(-\frac{r^2}{2 s^2}\right),
\qquad
s^2 = \sigma^2 + 2D\tau
```

τ = 50 s で $`s^2`$ = 200 m² になり、丘の高さは 1 m から 0.5 m に下がり、幅は $`\sqrt 2`$ 倍に広がります。
morfac は地形の更新の時間刻みを $`\Delta t_s = M\,\Delta t`$ にするだけなので、線形拡散では morfac = 2 × 25 s と
morfac = 1 × 50 s は同じ τ の同じ方程式を解き、違いは時間の離散化の誤差だけです。

**修正方程式による誤差の見積もり。** 9 点のラプラシアンは $`d = 1/3`$ で離散化誤差の主要項が等方な
$`(\Delta x^2/12)\nabla^4 z`$ になります[^patra06]。陽解法(前進オイラー)の時間の誤差は $`-(\Delta t_s/2)\,D^2\nabla^4 z`$
です(修正方程式の方法[^warming74]。打ち切り誤差の $`(\Delta t_s/2)\,\partial^2 z/\partial\tau^2`$ を、式そのものを使って
$`D^2\nabla^4 z`$ に置き換える)。両方を足すと、計算が実際に解く式は 4 階の項を持ちます。

```math
\frac{\partial z}{\partial \tau} = D\,\nabla^2 z + C\,\nabla^4 z,
\qquad
C = D\left(\frac{\Delta x^2}{12} - \frac{D\,\Delta t_s}{2}\right)
```

$`\nabla^4 z_a`$ も拡散方程式を満たすので、誤差 $`\delta = z - z_a`$ の主要部は $`C\tau\nabla^4 z_a`$ です。2 次元のガウス形では
次の形になり、丘の中心では τ = σ²/4D = 25 s で最大の $`(16/27)\,C A/(D\sigma^2)`$ をとります。

```math
\delta(r,\tau) \simeq C\,\tau\,\nabla^4 z_a
= \frac{C\,\tau\,z_a}{s^4}\left(\frac{r^4}{s^4} - \frac{8 r^2}{s^2} + 8\right),
\qquad
\delta(0,\tau) \simeq \frac{8\,C A\,\sigma^2\,\tau}{s^6}
```

morfac = 1(Δt_s = 0.1 s)では C = +0.0333 m⁴/s(拡散が弱く、丘の中心が高く残る)で、中心の誤差の最大の見積もりは
+1.975e-4 m です。morfac = 2(0.2 s)では C = −0.0167 m⁴/s(拡散が強い)で −0.988e-4 m です。morfac = 2 の誤差が小さいのは、
空間と時間の誤差が打ち消し合う割合が大きいからで、morfac を大きくするほど精度が上がるわけではありません。
この見積もりは ENCflow 独自の整理です(上の 2 つの主要項から導く)。

**壁の鏡像。** 四周の壁は流束 0 なので、計算は壁で鏡に映した丘を足した解に近づきます。中央の行では x = 0 と
x = 101 m の外に中心を映した丘 2 つが効き、壁際のセル(x = 0.5 m、r = 50 m)で τ = 50 s に 7.50e-4 m です。
プローブ(r ≤ 20 m)では 1e-7 m より小さく、判定には効きません。

**深さ依存クリープ。** `creep_hstar` = $`H_c`$ > 0 では、土層厚と勾配の両方に比例する輸送[^johnstone15]を、Landlab の
DepthDependentDiffuser と同じ形で表します。

```math
\mathbf{q} = -D\left(1 - e^{-H/H_c}\right)\nabla z,
\qquad
\frac{\partial z}{\partial \tau} = \frac{\partial s_d}{\partial \tau} = -\nabla\cdot\mathbf{q}
```

$`H`$ はエッジの供給側(高い側)のセルの土層厚 $`s_d`$ です。$`H`$ を供給側で評価することと、流量を固体体積に換算して
掃流砂と共有の供給量制限(1 回の更新でセルの土層厚を超えて出さない)に通すことは、ENCflow の離散化の選択です。
ここから次の性質が出ます。z と $`s_d`$ を同じ量だけ動かすので岩盤面 $`z - s_d`$ は変わりません。流量は反対称で四周は壁
なので、土層の総量は保存されます。供給量制限があるので $`s_d \ge 0`$ です。厚い土層($`s_{d0}/H_c`$ = 200)では
$`e^{-200}`$ が倍精度で 0 なので、線形拡散と同じ式になります。裸岩($`s_d = 0`$)からは何も運びません。
薄い土層には解析解がないので、頂部の土層が剥がれ、脚部に溜まり、頂部の低下が初期の土層厚で止まることを確かめます。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`z`$・$`z_0`$ | 地盤高・初期の地盤高 | m |
| $`z_a`$ | 解析解 | m |
| $`\tau`$・$`t`$ | 地形時間(= M t)・水理時刻 | s |
| $`M`$ | 加速係数 morfac | — |
| $`D`$ | 拡散係数 `creep_d`(1) | m²/s |
| $`A`$・$`\sigma`$ | 丘の高さ(1)・幅(10) | m |
| $`r`$ | 丘の中心(セル (51, 51) の中心)からの距離 | m |
| $`\Delta x`$・$`\Delta t_s`$ | 格子幅(1)・地形の更新の時間刻み(0.1・0.2) | m・s |
| $`C`$ | 修正方程式の 4 階の項の係数 | m⁴/s |
| $`\delta`$ | 誤差 $`z - z_a`$ | m |
| $`s_d`$・$`s_{d0}`$ | 土層厚・初期の土層厚 | m |
| $`H`$・$`H_c`$ | エッジの供給側のセルの $`s_d`$・減衰厚 `creep_hstar` | m |

## 判定

`Run.sh` は 6 構成を回し、`Check_analytic.py`(項目 1)と `Check_hstar.py`(項目 2〜5)の全部が合格なら
`=== creep verification PASS ===` を出します。$`z_0`$ は検定のスクリプトが $`z_a(r, 0)`$ で作り直します。

**1. プローブの地盤高が解析解に合う**(param.txt・param_morfac2.txt・param_hstar_thick.txt)。プローブ p の CSV の
全時刻 $`t_k`$(0〜tt の 1 s ごと。CSV の t(min) × 60)で次を満たします。許容は丘の高さの 0.5 % です。

```math
\max_k \left| z_p(t_k) - z_a(r_p,\ M t_k) \right| < 5\times10^{-3}\ \mathrm{m}
```

$`M`$ は構成の morfac(1・2・1)、$`r_p`$ はプローブのセルの中心とセル (51, 51) の中心の距離です。この項目は斜めの配分の
検出器でもあります。9 点の重みの正規化を誤ると実効の拡散係数が D からずれ、誤差がすぐに大きくなります(developer.md §19・§96)。

**2. 土層だけが動く**(深さ依存の 4 構成)。save_hstar_<構成>/state.dat の z・$`s_d`$ の全セルで、岩盤面の不変、
土層の総量の相対変化、土層厚の非負を見ます。裸岩($`s_{d0}`$ = 0)の 2 つ目は $`\lvert\sum s_d\,\Delta x^2\rvert < 10^{-12}`$ です。

```math
\max_{i,j}\left|(z - s_d) - (z_0 - s_{d0})\right| < 10^{-12}\ \mathrm{m},
\qquad
\frac{\left|\sum s_d - s_{d0} N_x N_y\right|}{s_{d0} N_x N_y} < 10^{-12},
\qquad
\min_{i,j} s_d \ge 0
```

**3. 厚い土層は線形拡散に一致する**(thick)。$`z_{\mathrm{lin}}`$ は param.txt の save/state.dat の z です。

```math
\max_{i,j}\left|z - z_{\mathrm{lin}}\right| < 10^{-12}\ \mathrm{m}
```

**4. 薄い土層は頂部が剥がれ、脚部に溜まる**(thin・lim)。(51, 51) は丘の頂部のセルです。

```math
s_d(51,51) < 0.1\,s_{d0},
\qquad
\max_{i,j} s_d > s_{d0},
\qquad
z(51,51) \ge z_0(51,51) - s_{d0}
```

**5. 裸岩は動かない**(bare)。

```math
\max_{i,j}\left|z - z_0\right| < 10^{-12}\ \mathrm{m},
\qquad
\max_{i,j}\left|s_d\right| = 0
```

## 結果

![結果: プローブの地盤高・中心の誤差・終了時の誤差の分布・判定の値](figs/profile.webp)

**図 2** 線形拡散の結果。(a) プローブの地盤高と解析解(線)。○ は morfac = 1(奇数秒だけ表示)、× は morfac = 2
(水理時刻を 2 倍した地形時間で描く)。(b) 丘の中心(P1)の誤差と、修正方程式による見積もり(破線)。プローブの z は
1e-5 m 刻みで書かれるので、計算の線はその刻みでぎざつきます。(c) τ = 50 s の中央の行の誤差(save/state.dat。判定しない)。
(d) 判定の値(プローブごとの最大絶対誤差。対数)。灰色の範囲が許容で、白抜きの丸は全セルの最大(判定しない)です。

![結果: 深さ依存クリープの土層厚と判定の値](figs/result_hstar.webp)

**図 3** 深さ依存クリープの結果(τ = 50 s)。(a) 中央の行の土層厚を初期の土層厚で割ったもの。灰色の帯は項目 4 の
頂部の判定です。(b) 判定の値(対数)。値が 0 のものは下の線に置きます。

| 構成 | P1 r = 0 | P2 r = 10 m | P3 r = 20 m | P4 r = 20 m(y) | 判定 |
|---|---:|---:|---:|---:|---|
| morfac = 1(param.txt) | 2.000e-4 m | 7.288e-5 m | 4.394e-5 m | 4.394e-5 m | 合格 |
| morfac = 2 | 1.009e-4 m | 3.646e-5 m | 2.450e-5 m | 2.450e-5 m | 合格 |
| 深さ依存・厚い土層 | 2.000e-4 m | 7.288e-5 m | 4.394e-5 m | 4.394e-5 m | 合格 |

| 構成 | 項目 2 の岩盤面・総量・最小 | 構成ごとの値 | 判定 |
|---|---|---|---|
| 厚い土層 | 4.09e-14 m・0・9.500 m | 線形拡散との差の最大 5.55e-17 m | 合格 |
| 薄い土層 | 2.11e-15 m・0・9.743e-7 m | 頂部の $`s_d`$ = 9.743e-7 m、最大 0.0361 m、頂部の低下 0.0200 m | 合格 |
| 供給量制限 | 3.33e-16 m・0・0 | 頂部の $`s_d`$ = 0、最大 0.0043 m、頂部の低下 0.0020 m | 合格 |
| 裸岩 | 0・0・0 | $`z - z_0`$ の最大 0、$`s_d`$ の最大 0 | 合格 |

- 誤差は修正方程式の見積もりに合います。丘の中心の誤差の最大は、morfac = 1 で +2.000e-4 m(τ = 30 s。見積もりは
  τ = 25 s に +1.975e-4 m)、morfac = 2 で −1.009e-4 m(見積もり −0.988e-4 m)です。終了時の中央の行の誤差は、
  見積もり(修正方程式と壁の鏡像)と行の全セルで 2.0e-6 m 以内で一致します(図 2 (c))。
- x 方向と y 方向の r = 20 m のプローブ(P3・P4)は、書かれた桁まで同じ値です(等方)。
- 全セルの誤差の最大は、プローブではなく壁際のセル(中心を通る行と列の両端、r = 50 m)の 7.54e-4 m です。ほとんどが
  壁の鏡像の丘の寄与(7.50e-4 m)で、そこでの修正方程式による離散化の誤差の見積もりは 2.6e-6 m です。
  判定はプローブだけを見ます。
- 土砂の体積は反対称のフラックスの集計で丸め誤差の水準で保存されます(終了時の $`\sum (z - z_0)\,\Delta x^2`$ =
  −6.0e-14 m³。初期地形を Python で作り直した丸めを含む。判定しない)。
- 深さ依存の厚い土層では、z が線形拡散と 5.55e-17 m で一致し、頂部の土層は 10 m から 9.500 m になります(線形拡散と
  同じ 0.50 m の低下)。
- 薄い土層では、頂部の土層が 9.743e-7 m まで剥がれ(r ≈ 19 m まで $`s_d < 0.1\,s_{d0}`$)、r ≈ 26 m で 0.0361 m
  ($`1.8\,s_{d0}`$)まで溜まります。頂部の低下は 0.0200 m で、岩盤が出たところで止まります。
- 供給量制限の構成では、終了時に警告 `fluvial supply limiter (soil depth) fired in 236043 cell-updates` が出ます。
  r ≈ 24 m までは土層がすべて運ばれ(r ≈ 32 m まで $`s_d < 0.1\,s_{d0}`$)、r ≈ 38 m で最大 0.0043 m($`2.1\,s_{d0}`$)まで
  溜まり、中央の行の壁際でも $`1.4\,s_{d0}`$ です。制限が働く下でも項目 2 が成り立ちます。
- 余裕の小さい判定: 供給量制限の構成では頂部の土層がちょうど 0 になるので、頂部の低下は $`s_{d0}`$ に丸め誤差の差で
  等しくなります($`z - (z_0 - s_{d0})`$ = 1.1e-16 m)。項目 4 の 3 つ目は許容 0 の不等式なので、余裕は丸め誤差の大きさしか
  ありません。
- 4 近傍の 5 点の曲率(`creep_diagratio = 0`。Run.sh に入れていない計算)では、主要項が丘の中心で $`\nabla^4`$ の 6/8 に
  なり、同じ見積もりで中心の誤差は +7.4e-5 m(morfac = 1)・−2.2e-4 m(morfac = 2)です。developer.md §19 に記録された
  5 点の値(7.8e-5 m・2.3e-4 m)と合い、5 点では morfac = 2 の方が誤差が大きくなります。
- Run.sh に入れていない計算(developer.md §19・§89.8 の記録。5 点の曲率のもの): 深さ依存クリープでは、厚い土層のプローブの
  誤差 7.76e-5 m、薄い土層の頂部の $`s_d`$ = 9.6e-7 m・最大 3.66 cm、供給量制限の発動 226300 セル更新です。

## 限界

- 確かめるのは、勾配に比例する一定の D の線形拡散と、その深さ依存の形だけです。D は空間に一様で、水の下のクリープや
  流れとの連成はこのケースにありません(掃流砂との併用は [test/fluvial](../fluvial/README.md))。
- 判定は 4 つのプローブだけを見ます。全セルの誤差(壁際の 7.54e-4 m など)は判定しません。プローブの z は 1e-5 m 刻みで
  書かれるので、5e-6 m より小さい差はプローブでは見分けられません。
- 解析解は無限平面の解です。壁は丘の中心から 5σ 離れていて、プローブへの影響は無視できますが、壁際では τ = 50 s で
  7.5e-4 m の差になります。
- 丘はよく解像されています(σ = 10Δx)。格子幅に近い短い波長の向きの偏り(5 点と 9 点の差)は
  [test/stencil9](../stencil9/README.md) で確かめます。
- morfac の等価性は線形拡散でだけ確かめます。流れと連成する過程では、morfac は地形の速さだけを変えるので、
  この等価性は成り立ちません(1 回の計算 = morfac 回の同じイベントという解釈の前提)。
- 安定条件(0.3 s)は初期化時の検査で、不安定になる時間刻みでは回しません。
- 深さ依存クリープの薄い土層には解析解がなく、剥がれと溜まりは定性的な判定です。土層の生成(風化)と組んだ定常の斜面は
  [test/hillsoil](../hillsoil/README.md) で確かめます。

## 実行

```
make
./Run.sh            # 逐次(6 構成で約 1 分以下)
./Run_MPI.sh 2      # MPI(N ランク。既定 2。Run.sh の後に)
python3 Fig.py      # 図 1〜3 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference との比較はしません。合否は `Check_analytic.py` と `Check_hstar.py` が解析解と保存則で判定します。
`Run_MPI.sh` は param.txt と深さ依存の 4 構成を N ランクで回し、同じ検定に加えて、`Run.sh` が残した逐次の複製と
バイト比較します(プローブの CSV は result_serial/ と、state.dat は save_hstar_*_serial と)。
深さ依存の薄い土層と供給量制限のバイト比較は、帯の界面の $`s_d`$ のハロ交換を見張ります(developer.md §89.8)。

| ファイル | 内容 |
|---|---|
| `param.txt`・`param_morfac2.txt` | 線形クリープ(morfac = 1・2) |
| `param_hstar_*.txt`・`sdzero.txt` | 深さ依存クリープの 4 構成と、裸岩の土層厚 0 の分布 |
| `Run.sh`・`Run_MPI.sh` | 実行と判定。`Run.sh` は result を result_serial に、save_hstar_* を save_hstar_*_serial に複製する |
| `Check_analytic.py` | 項目 1(プローブの CSV と解析解) |
| `Check_hstar.py` | 項目 2〜5(save*/state.dat の z・$`s_d`$) |
| `Fig.py` | 図 1〜3 |
| `result*/probes/probe000N.csv` | プローブの時系列(1 s ごと) |
| `save/`・`save_hstar_*/` | 終了時の状態 state.dat(検定と図が読む) |

## 関連文書

- [土砂・地形変化](../../docs/users_guide/geomorph.md)の「斜面クリープ(f_creep)」 — `f_creep`・`creep_d`・`creep_hstar`・
  `creep_diagratio`・`morfac`・`dt_geomorph`
- [土砂輸送の解説](../../docs/users_guide/sediment.md) §2 — クリープの式・9 点の曲率・深さ依存クリープ
- [斜めの配分比 d の決め方](../../docs/users_guide/diagratio.md) — 9 点のラプラシアンの修正方程式
- developer.md §19(地形変化モジュールの実装: morfac とクリープ)・§89.8(深さ依存クリープ)・§96(クリープの曲率の 9 点化)
- [test/stencil9](../stencil9/README.md)・[test/hillsoil](../hillsoil/README.md)・[test/fluvial](../fluvial/README.md)

## 参考文献

[^roelvink06]: Roelvink, J. A. (2006): Coastal morphodynamic evolution techniques. *Coastal Eng.*, 53, 277–287.(MORFAC 法)
[^culling60]: Culling, W. E. H. (1960): Analytical theory of erosion. *J. Geol.*, 68, 336–344.(斜面の線形拡散モデル)
[^carslaw59]: Carslaw, H. S. and Jaeger, J. C. (1959): *Conduction of Heat in Solids*, 2nd ed. Oxford University Press.(1 次元の拡散方程式の基本解。ガウス形の初期分布は分散が 2νt ずつ増すガウス形のまま広がる)
[^patra06]: Patra, M. and Karttunen, M. (2006): Stencils with isotropic discretization error for differential operators. *Numer. Methods Partial Differ. Equ.*, 22(4), 936–953. doi:10.1002/num.20129(離散化誤差の最低次が等方なステンシル。書誌と要旨で確認。ENC の配分則で d = 1/3 になることは developer.md §96 の修正方程式による)
[^warming74]: Warming, R. F. and Hyett, B. J. (1974): The modified equation approach to the stability and accuracy analysis of finite-difference methods. *J. Comput. Phys.*, 14(2), 159–179. doi:10.1016/0021-9991(74)90011-4(修正方程式の方法)
[^johnstone15]: Johnstone, S. A. and Hilley, G. E. (2015): Lithologic control on the form of soil-mantled hillslopes. *Geology*, 43(1), 83–86. doi:10.1130/G36052.1(要旨で確認: 輸送が勾配と土層厚の両方に比例すると、岩質が土層に覆われた斜面の形に現れる。式の形と doi は Landlab の DepthDependentDiffuser の説明による)
