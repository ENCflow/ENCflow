# test/vzcol — VZ の共有参照柱 1 本の重力排水・保存則・小杉式・定常解

[English](en/README.md)

鉛直不飽和浸透(VZ)流出の計算核(1 次元の Richards 式)と、区画の読み出し・台帳を、柱 1 本・区画 1 つで確かめる
検定です。定常の重力排水・深さ別の保存則・小杉式・下端が固定圧の柱の定常解と静止解を、解析解と数値求積に比べ、
時間誤差の許容を 1/4 にした再計算・面積平均モード・土層厚 0 のセル・試算用の既定を、対照の計算に比べます。
仕組みは[鉛直不飽和浸透(VZ)流出](../../docs/users_guide/vz.md)の章にあります。

定常期の累積流束は $`q_0 t`$ に相対 1e-15 で一致し、小杉式の θ・K は Python の erfc による値に相対 2e-15 以内で、
区画の量はセルごとの読み出しの和に相対 2e-15 以下で一致します。固定圧の下端の定常解は求積との差が最大 0.11 mm
(許容 0.5 mm)、時間誤差の許容を 1/4 にした再計算との累積流束の差は 0.026 %(許容 0.2 %)です。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 平面の土層厚・計算柱・小杉式・降雨](figs/setup.webp)

**図 1** 配置。(a) 平面。3 × 8 セルの全セルが区画 1 で、柱 1 本を参照し、排水を系外へ出します(`vz_out_kind = 2`。
地表流は生じません)。数字は土層厚で、界面の上の値(0.5 m、1.0 m など)と界面の途中の値(0.7375 m、1.234 m など)を
混ぜています。破線の 3 セルは構成 sd0 で 0 m にするセルです。(b) 計算柱。青い線は累積排水 D と貯留 S を出力する
6 つの深さ、右の短い線は 24 セルの土層厚(柱の解を読み出す深さ)です。fixed と hydro は下端の圧力水頭を 0 に固定した
柱です。(c) 小杉式の有効飽和度 $`S_e`$ と比透水係数 $`K/K_s`$。点線は K が 1・10・50 mm/h になる ψ で、初期の一様な
$`\psi_0 = -0.324`$ m は $`K(\psi_0) = q_0 = 1`$ mm/h から決まります。(d) 基本の降雨。最初の 1 時間は $`q_0`$ と同じ
1 mm/h です。

| 項目 | 値 |
|---|---|
| 領域 | 30 m × 80 m(3 × 8 セル、Δx = Δy = 10 m)。全 24 セルが VZ の区画 1(2400 m²) |
| 土層厚 | 0.3〜2.9 m(平均 1.2818 m。`data_vzcol/sd.txt`) |
| 計算柱 | 深さ L = 3 m、層厚 Δζ = 2.5 cm(120 層)。上端は雨の流束、下端は自由排水 |
| 小杉式 | $`K_s`$ = 100 mm/h、$`\theta_s`$ = 0.5、$`\theta_r`$ = 0.1、$`\psi_m`$ = −0.5 m、σ = 1.5(検定用の例示値で、特定の土壌の推奨値ではない) |
| 初期 | 定常の重力排水 $`q_0`$ = 1 mm/h(一様な $`\psi_0`$ = −0.32404 m) |
| 降雨 | 0〜60 分 1 mm/h、61〜180 分 50 mm/h、181 分以降 0。表を線形補間し、1 分ごとに更新する。合計 101.0 mm |
| 時間 | dt = 5 s、柱の同期 dt_vz = 60 s(12 ステップごと)、12 h |
| 時間誤差の許容 | vz_tol_theta = 1e-3、vz_tol_psi = 1e-3、vz_tol_q = 1e-2(既定) |
| 残差の予算 | vz_mb_rate = 1e-11 m/s(既定) |
| 出力 | 柱の CSV(深さ 0.5・0.7375・1.0・1.234・2.0・2.9 m の D と S)と区画の CSV を 10 分ごと、鉛直分布を 6 h・12 h |

構成は 9 つです。基本のほかは、基本からの違いだけを書きます。

| 構成 | 基本からの違い | 判定の項目 |
|---|---|---|
| 基本(`param.txt`) | — | 1・2 |
| fixed | 深さ 1 m・層厚 1 cm、下端 ψ = 0(`f_vz_bottom = 2`)、上端 10 mm/h を 10 日、初期は一様な ψ = −0.5 m。dt = 60 s、dt_vz = 3600 s、土層厚 0.5 m | 3 |
| tight | 時間誤差の許容を 1/4(2.5e-4・2.5e-4・2.5e-3) | 4 |
| avg | `f_vz_rain = 1`(柱を参照するセルの雨の面積平均)。雨は一様 | 5 |
| sd0 | 土層厚を `sd_zero.txt`(3 セルが 0 m)に替える | 6 |
| hydro | 深さ 0.5 m・層厚 2.5 cm、下端 ψ = 0、初期は下端を地下水面とする静水圧(`vz_wt0 = 0.5`)、雨なしで 1 日 | 7 |
| dflt・tyx | dflt は `&list_vz_column` を除く(試算用の既定)。tyx は同じ値を明示する | 8 |
| partial | 小杉パラメータのうち $`K_s`$ だけを与える | 9(停止すること) |

## 理論

**Richards 式。** 地表から下向きの深さ ζ、下向きを正とする流束 f について、柱は次の式を解きます。上端は地上雨量を
流束として与え、下端は自由排水(単位動水勾配 $`f = K(\psi)`$)です。

```math
\frac{\partial \theta(\psi)}{\partial t} = -\frac{\partial f}{\partial \zeta}, \qquad f = K(\psi)\left(1 - \frac{\partial \psi}{\partial \zeta}\right)
```

離散化は有限体積(層の平均含水率と界面の流束)と後退 Euler で、含水率の差で書いた保存形の残差を収束判定に使います
(Celia ら[^celia1990] の混合形。有限体積への展開は ENCflow 独自)。内部の時間刻みは、同じ状態から「刻み δt で 1 歩」と
「δt/2 で 2 歩」を解き、含水率・圧力水頭・全界面の積算流束の差が許容内なら細かい側を採用する方式で決めます。

**小杉式。** 保水・透水特性は Kosugi[^kosugi1996] の式 (7)・(14)・(20) です(ψ = 0 で飽和する 2 パラメータ形。
ψ ≥ 0 では θ = θs、K = Ks)。Q は標準正規分布の上側確率です。

```math
x = \frac{\ln|\psi| - \ln|\psi_m|}{\sigma},\quad
Q(x) = \tfrac12\mathrm{erfc}\!\left(\frac{x}{\sqrt2}\right),\quad
S_e = Q(x),\quad
\theta = \theta_r + (\theta_s - \theta_r)\,S_e,\quad
K = K_s\,S_e^{1/2}\,Q(x+\sigma)^2
```

同じ論文の式 (21) は、ψ を使わずに有効飽和度から比透水係数を与えます。出力の θ と K の組がこれを満たせば、θ と K が
同じ ψ から計算されたことを、ψ の経路と独立に確かめられます。

```math
\frac{K}{K_s} = S_e^{1/2}\left\{Q\!\left[Q^{-1}(S_e) + \sigma\right]\right\}^2
```

**定常の重力排水。** ψ が一様で $`K(\psi_0) = q_0`$ なら、$`\partial\psi/\partial\zeta = 0`$ で、どの深さでも流束は $`q_0`$、
含水率は変わりません。上端の雨が $`q_0`$ に等しい最初の 1 時間は、これが厳密な解です。

```math
f(\zeta, t) = K(\psi_0) = q_0, \qquad F(\zeta, t) = q_0\,t, \qquad \frac{\partial\theta}{\partial t} = 0
\qquad (t \le 3600\ \mathrm{s})
```

**区画の読み出しと深さ別の保存則。** セル i の土層厚 $`d_i`$ が界面 $`\zeta_j`$ と $`\zeta_{j+1}`$ の間にあるとき、排水と
貯留を同じ係数で読みます。土層厚 0 のセルは地表の界面で読むので、排水は上端の雨 $`F_0`$、貯留は 0 です。

```math
\alpha_i = \frac{d_i - \zeta_j}{\Delta\zeta}, \qquad D_i = (1-\alpha_i)\,F_j + \alpha_i\,F_{j+1}, \qquad S_i = (1-\alpha_i)\,B_j + \alpha_i\,B_{j+1}, \qquad B_j = \int_0^{\zeta_j} \theta\,d\zeta
```

層ごとの保存則が成り立てば、同じ係数で読んだ量も次を満たします。等号からのずれは非線形反復の残差で、予算は
$`r_{\mathrm{mb}}`$ × 経過時間です。区画の量はセルの面積で重み付けた和 $`V_D = \sum_i A_i D_i`$、$`V_S = \sum_i A_i S_i`$ で、
初期化時に作った深さの重みで集約します。

```math
S_i(t) - S_i(t_1) = \left[F_0(t) - F_0(t_1)\right] - \left[D_i(t) - D_i(t_1)\right]
```

**台帳。** Log の S_total は VZ の貯留を全セル数で割った柱状換算で含みます。系外流出の区画では、S_total は初期値に雨を
足し、系外へ出た量 $`V_{\mathrm{ext}}`$ を全面積で割って引いた値になります。

```math
S_{\mathrm{total}}(t) = S_{\mathrm{total}}(0) + F_0(t) - \frac{V_{\mathrm{ext}}(t)}{A_{\mathrm{tot}}}
```

**固定圧の下端の定常解。** 下端の圧力水頭を 0 に固定し、上端に一定の流束 q を与えると、定常ではどの深さでも f = q です。
流束の式から ψ の常微分方程式が出ます。閉じた形の解はないので、ζ = L から上向きに RK4 で数値求積し、計算と比べます。
上端付近は $`K(\psi) = q`$ の一様な状態(10 mm/h では ψ = −0.102 m)で、下端に近づくと ψ が 0 へ上がります。

```math
q = K(\psi)\left(1 - \frac{d\psi}{d\zeta}\right) \quad\Longrightarrow\quad \frac{d\psi}{d\zeta} = 1 - \frac{q}{K(\psi)}, \qquad \psi(L) = 0
```

**静水圧の静止解。** 下端 ψ = 0 の柱で地下水面を下端に置いた静水圧は、$`\partial\psi/\partial\zeta = 1`$ で流束が 0 です。
雨がなければ、そのまま変わりません。

```math
\psi(\zeta) = \zeta - d_{\mathrm{wt}} \quad\Longrightarrow\quad f = K(\psi)\,(1 - 1) = 0
```

**解析解のない構成。** 時間誤差(tight)は、許容を 1/4 にした再計算との差で見ます。面積平均モード(avg)は、雨が一様なら、
平均をとる和の丸めを除いて、厳密モード(全セルの雨が一致することを検査して使う)と同じ入力になるはずです。試算用の
既定(dflt)は、同じ値を明示した計算(tyx)とビット一致するはずです。既定の小杉パラメータは、谷[^tani2023] 表−2 の
竜ノ口山(TY)の組($`K_s`$ = 180 mm/h、θs = 0.370、θr = 0.230、ψm = −0.200 m、σ = 1.60)で、初期は $`q_0`$ = 0.1 mm/h、
柱は深さ 10 m・層厚 2.5 cm です。

| 記号 | 意味 | 単位 |
|---|---|---|
| ζ | 地表から下向きの深さ | m |
| ψ | 圧力水頭(不飽和で負) | m |
| θ | 体積含水率 | — |
| f | 下向きの流束 | m/s |
| $`K`$, $`K_s`$ | 透水係数と飽和透水係数(100 mm/h) | m/s |
| $`\theta_s`$, $`\theta_r`$ | 飽和含水率と残留含水率(0.5、0.1) | — |
| $`\psi_m`$ | $`S_e`$ = 0.5 となる圧力水頭(−0.5) | m |
| σ | ln(−ψ) の分布の標準偏差(1.5) | — |
| $`S_e`$ | 有効飽和度 $`(\theta-\theta_r)/(\theta_s-\theta_r)`$ | — |
| $`q_0`$, $`\psi_0`$ | 初期の定常排水の流束(1 mm/h)と、その圧力水頭 | m/s, m |
| $`F_0`$, $`F_j`$ | 上端と界面 j の累積流束 | m |
| $`D_i`$, $`S_i`$, $`d_i`$ | セル i の累積排水・貯留・土層厚 | m |
| $`B_j`$ | 深さ $`\zeta_j`$ までの θ の積分 | m |
| $`A_i`$, $`A_{\mathrm{tot}}`$ | セルの面積(100)と全面積(2400) | m² |
| $`V_D`$, $`V_S`$, $`V_{\mathrm{ext}}`$ | 区画の累積排水・貯留・系外流出 | m³ |
| q, L | fixed の上端流束(10 mm/h)と柱の深さ(1) | m/s, m |
| $`d_{\mathrm{wt}}`$ | hydro の地下水面の深さ(0.5) | m |
| $`r_{\mathrm{mb}}`$ | 非線形残差の予算 vz_mb_rate(1e-11) | m/s |

## 判定

`Run.sh` が次の 9 項目を順に行い、すべてを満たせば合格です。$`t_k`$ は CSV の記録の時刻(基本は 600 s ごと)、$`t_1`$ は
最初の記録(600 s)です。

**1. reference と一致する**(`../Scripts/Run_case.sh`・`Compare_ref.sh`)。`result/` の `Log.txt`・`vz_zone.csv`・
`vz_column.csv` の数値を `reference/` の同じファイルの同じ位置の数値と比べます(`Log.txt` の 6 列目の Runge と、`vz_zone.csv` の
収支の残差 residual を含む全列)。$`a`$ は計算、$`b`$ は reference の値、$`\delta`$ は
その数値の印字の最終桁で、`ULP=0`・`RTOL=0` なので、全数値が全桁で一致することを見ます。`param.txt` が
`reference/param.txt` と違うときは、比較できないとして止めます。

```math
\mathrm{round}\!\left(\frac{|a - b|}{\delta}\right) \le 0
```

`vz_zone.csv`・`vz_column.csv` の内容は、項目 2〜8 でも確かめます。

**2. 基本の解析的な性質**(`Check_vzcol.py base`)。(a) 定常期の記録($`t_k \le 3600`$ s)で、X は $`F_0`$・下端の累積流束・
6 つの深さの $`D_d`$、$`S_d`$ は 6 つの深さの貯留です。

```math
\max_{k,\,X} \frac{\left| X(t_k) - q_0 t_k \right|}{q_0 t_k} < 10^{-9}, \qquad \max_{k,\,d} \left| S_d(t_k) - S_d(t_1) \right| < 10^{-12}\ \mathrm{m}
```

(b) 2 回目以降の全記録と 6 つの深さで、深さ別の保存則のずれが残差の予算に収まります。

```math
\max_{k,\,d}
\frac{\left| \left[S_d(t_k) - S_d(t_1)\right] - \left[F_0(t_k) - F_0(t_1)\right] + \left[D_d(t_k) - D_d(t_1)\right] \right|}
{r_{\mathrm{mb}}\,(t_k - t_1) + 10^{-12}} \le 1
```

(c) 鉛直分布のファイルが 2 つ以上あり(6 h・12 h)、その全層で、θ・K が Python の `math.erfc` による小杉式の値
$`\theta_{\mathrm{K}}(\psi)`$・$`K_{\mathrm{K}}(\psi)`$ に一致します。式 (21) は、出力の θ から作った $`S_e`$ が
$`10^{-6} < S_e < 1 - 10^{-6}`$ の層で見ます($`Q^{-1}`$ は `statistics.NormalDist` の逆関数)。

```math
\max \frac{\left| \theta - \theta_{\mathrm{K}}(\psi) \right|}{\theta_{\mathrm{K}}(\psi)} < 10^{-12}, \qquad \max \frac{\left| K - K_{\mathrm{K}}(\psi) \right|}{K_{\mathrm{K}}(\psi)} < 10^{-10}, \qquad \max \frac{\left| K/K_s - S_e^{1/2}\{Q[Q^{-1}(S_e)+\sigma]\}^2 \right|}{K/K_s} < 10^{-8}
```

(d) 6 h と 12 h に、鉛直分布から各セルの土層厚で読んだ量の面積和が、区画の集約値に一致します。収支残差 R
(`vz_zone.csv` の residual。$`R = V_S - V_{S0} - V_{\mathrm{in}} + V_D - V_{\mathrm{corr}}`$)は、全記録で予算に収まります。

```math
\frac{\left| \sum_i A_i S_i - V_S \right|}{V_S} < 10^{-12}, \qquad \frac{\left| \sum_i A_i D_i - V_D \right|}{V_D} < 10^{-11}, \qquad \max_k \frac{\left| R(t_k) \right|}{r_{\mathrm{mb}}\,t_k\,A_{\mathrm{tot}} + 10^{-9}\,V_{\mathrm{in}}(t_k)} \le 1
```

(e) $`F_0`$ が、降雨表から独立に組み立てた雨量 $`P(t)`$(t = 0 と 60 s の倍数のステップで値を更新し、次の更新まで使う)に
一致し、Log の S_total(30 分ごとの行。t = 0 を除く)が台帳の式に一致します。

```math
\max_k \frac{\left| F_0(t_k) - P(t_k) \right|}{P(t_k)} < 10^{-12}, \qquad \max_k \left| S_{\mathrm{total}}(t_k) - S_{\mathrm{total}}(0) - F_0(t_k) + \frac{V_{\mathrm{ext}}(t_k)}{A_{\mathrm{tot}}} \right|
< 5\times10^{-14} + r_{\mathrm{mb}} \times 43200\ \mathrm{s}
```

**3. 固定圧の下端の定常解**(fixed)。10 日後の鉛直分布の全層(層の中心 $`\zeta_j`$)で、ψ が求積の値に一致し、最後の
2 回の記録(1 時間)の下端流束が上端流束に一致します。求積は、ζ = L から $`\zeta_j`$ まで RK4 の 400 歩です。

```math
\max_j \left| \psi_j - \psi_{\mathrm{RK4}}(\zeta_j) \right| < 5\times10^{-4}\ \mathrm{m}, \qquad \frac{\left| f_b - q \right|}{q} < 10^{-6}, \qquad f_b = \frac{F_{\mathrm{bottom}}(t_N) - F_{\mathrm{bottom}}(t_{N-1})}{t_N - t_{N-1}}
```

**4. 時間収束**(tight)。記録の数が同じで、6 つの深さの $`D_d`$・$`F_0`$・下端の累積流束のそれぞれについて、基本との
差の最大を、基本のその量の最大で割った値が許容に収まります。

```math
\max_{X,\,k} \frac{\left| X^{\mathrm{base}}(t_k) - X^{\mathrm{tight}}(t_k) \right|}{\max_k \left| X^{\mathrm{base}}(t_k) \right|}
\le 2\times10^{-3}
```

**5. 面積平均モード**(avg)。項目 4 と同じ式で、許容は $`10^{-12}`$ です。

**6. 土層厚 0 のセル**(sd0)。土層厚 0 のセルがあり(3 セル)、項目 2(d) の 3 つの不等式を `sd_zero.txt` の土層厚で満たします。

**7. 静水圧の静止解**(hydro)。1 日後の鉛直分布の全層で $`\left|\psi - (\zeta - d_{\mathrm{wt}})\right| < 10^{-12}`$ m、
全界面の累積流束の絶対値が $`10^{-12}`$ m 未満です。`vz_column.csv` の全記録で、$`F_0`$ がちょうど 0、下端の累積流束の
絶対値が $`10^{-12}`$ m 未満です。

**8. 試算用の既定**(dflt・tyx)。dflt の画面に、採用した 6 項目(`vz: vz_ks_mmh(1) = 180.0000 mm/h (default)` から
`vz: vz_q0_mmh(1) = 0.1000 mm/h (default)` まで)と、`uses the trial Kosugi set` の行が出ます。5 つのファイル
(`Log.txt`・`vz_zone.csv`・`vz_column.csv`・鉛直分布 2 つ)が tyx とバイト一致します。

**9. 一部だけの指定は止まる**(partial)。`encflow` が 0 でない終了コードで止まり、画面に
`give all five Kosugi parameters` が出ます。

`Run_MPI.sh N` は、N ランク(既定 2。行が 8 なので N ≤ 4)の基本の計算の `Log.txt`・2 つの CSV を逐次の reference と
同じ条件(ULP = 0)で比べ、項目 2 を判定し、2 つの CSV を同じバイナリの 1 ランクの計算ともバイト比較し、avg を MPI で回して
項目 5 を判定します。

## 結果

![結果: 出力深さの排水の速さ・鉛直分布・固定圧の柱の定常解と静止解](figs/result.webp)

**図 2** (a) 出力深さの排水の速さ(累積排水の 10 分ごとの差分)と雨。破線は定常期の理論値 $`q_0`$ です。(b) 基本の
圧力水頭の分布。破線は初期の一様な $`\psi_0`$ です。(c) 下端が固定圧の柱。fixed の計算(点)と求積(実線)、hydro の計算
(四角)と静止解 ψ = ζ − 0.5(破線)。(d) (c) の計算と解の差。灰色の帯は項目 3 の許容です。

![判定の値: 値を許容で割った比](figs/result_checks.webp)

**図 3** `Check_vzcol.py` が表示する判定の値を許容で割った比(対数)。灰色の帯が合格の範囲で、白抜きの点は値が 0 の
項目です。予算比の項目(2(b)・2(d) の残差・6 の残差)は値そのものが比です。

| 項目 | 判定の値 | 許容 |
|---|---|---|
| 1. reference(Log.txt・2 つの CSV) | 全数値が一致(identical) | ULP = 0 |
| 2(a) 定常期の累積流束・貯留の変化 | 相対 9.76e-16・0 m | 1e-9・1e-12 m |
| 2(b) 深さ別の保存則 | 予算比 2.38e-4 | 1 |
| 2(c) 小杉式の θ・K・式 (21) | 相対 4.44e-16・1.44e-15・3.15e-15 | 1e-12・1e-10・1e-8 |
| 2(d) 区画の貯留・排水(6 h / 12 h) | 相対 1.29e-15・1.89e-16 / 1.94e-16・4.30e-16 | 1e-12・1e-11 |
| 2(d) 区画の収支残差 | 予算比 2.31e-5 | 1 |
| 2(e) 上端の雨・S_total の台帳 | 相対 3.07e-14・9.10e-12 m | 1e-12・4.3e-7 m |
| 3. fixed の ψ・下端流束 | 1.13e-4 m・相対 2.30e-14 | 5e-4 m・1e-6 |
| 4. tight との差 | 相対 2.56e-4 | 2e-3 |
| 5. avg との差 | 相対 1.25e-14 | 1e-12 |
| 6. sd0 の貯留・排水(6 h / 12 h)・残差 | 6.41e-16・5.95e-16 / 1.12e-16・1.35e-15・予算比 4.27e-5 | 1e-12・1e-11・1 |
| 7. hydro の ψ・累積流束 | 5.55e-17 m・1.56e-17 m | 1e-12 m・1e-12 m |
| 8. 試算用の既定 | 6 行の表示と 5 ファイルのバイト一致 | 一致 |
| 9. 一部だけの指定 | 理由を示して停止 | 停止 |

- 雨 101.0 mm のうち、12 h までに区画から系外へ出たのは 55.1 mm で、残りの 45.9 mm は柱に貯まっています(S_total が
  0.4429 m から 0.4888 m へ)。12 h の収支残差は 2.1e-8 m³(柱状換算で 8.8e-12 m)で、台帳のずれ(項目 2(e) の 9.1e-12 m)は
  この残差の大きさです。
- 排水の速さは、深さ 0.5 m で 3.0 h に 49.4 mm/h、1.0 m で 4.8 h に 14.0 mm/h、1.234 m で 7.2 h に 8.9 mm/h が最大です
  (図 2 (a))。前線($`\psi_0`$ から 1 mm 以上離れた最も深い層)は 6 h に 1.41 m、12 h に 2.06 m にあります(図 2 (b))。
- 深さ 2.0 m の排水は 12 h の終わりに 1.13 mm/h へ上がり始めたところで、2.9 m と柱の下端(3 m)は 12 h のあいだ $`q_0`$ の
  ままです。この 2 つの深さの項目 2(b) と、土層厚が 2.2 m を超える 4 セルの読み出しは、前線の通過を含みません。
- 定常期の貯留の変化はちょうど 0 で、累積流束は $`q_0 t`$ に丸め誤差の大きさで一致します。
- fixed の求積との差は、下端に近い ζ = 0.905 m で最大 0.113 mm です(図 2 (d))。ψ が 0 へ急に上がる所で、層厚 1 cm と
  界面の透水係数の算術平均(既定の `f_vz_kface = 1`)による離散化の誤差です。許容の 23 % にあたり、項目の中で余裕が
  最も小さい判定です。調和平均(`f_vz_kface = 2`)では差が 1.7e-5 m に下がります(developer.md §87.3。この検定では回しません)。
- 時間誤差の許容を 1/4 にした再計算との差は 0.026 %(許容の 13 %)です。

## 限界

- 柱 1 本・区画 1 つです。区画の出口(受水セルへの配分)・複数の柱と区画・柱の共有・保存 → 再開は
  [test/vzzone](../vzzone/README.md) で確かめます。
- 小杉パラメータは検定用の例示値です。物性の妥当性と原論文の事例の再現は、
  [examples/vz_tani2023](../../examples/vz_tani2023/README.md) で見ます。
- 雨の変化に対する応答(排水のピークの時刻と大きさ、前線の伝播)には解析解がありません。保存則と、許容を 1/4 にした
  再計算との差でだけ確かめます。時間積分の誤差を厳密解と比べてはいません。
- 下端が自由排水の柱では、定常期(雨 = $`q_0`$)の厳密解だけを比べます。前線が下端に届いた後の自由排水の扱いは、
  12 h の計算に含まれません。
- 回帰は `Log.txt`・`vz_zone.csv`・`vz_column.csv` です。reference は既定のビルド(`make.inc` の `OPT = strict`)を
  gfortran 13.3・glibc 2.39(Ubuntu 24.04)で動かした値で、同じ環境の gfortran 14.2 の結果はこれと全桁で一致します。
  有効飽和度に使う `erfc` は数学ライブラリ(libm)の関数で、最終ビットの丸めが glibc の版で変わります(2.39 と 2.43 では、
  引数 −6〜6 の約 2 割で値が最終ビットの 1〜3 つ分違う)。glibc 2.43(Ubuntu 26.04。gfortran 15.2 でビルドしても、
  gfortran 13.3 の実行ファイルを動かしても同じ)では、`Log.txt` の 4 つの値が 1 量子(相対 2e-14)、CSV の値が相対 8.3e-14
  以下(0 に近い収支の残差 residual は絶対 3.0e-12 m³ 以下)違い、`Run.sh` の照合は FAIL になります。`ULP=1` で 1 量子を
  許しても、CSV は合格しません(16 桁で書くので差は最大で数百量子(0 に近い residual ではさらに桁違いに大きい)になり、
  `vz_column.csv` の行末は値と整数の列が空白なしで続くので許容が効きません)。`FILES=Log.txt ULP=1 ./Run.sh` で照合を
  `Log.txt` に絞ると、照合と `Check_vzcol.py` の判定はすべて合格します。`-Ofast` のビルド(`make OPT=fast`)は reference と
  照合しません(developer.md §169)。
- 判定の許容は倍精度を前提にしています。単精度のビルドでは、入力値の丸めと Log の表示桁の差で `Check_vzcol.py` の判定に
  落ちます(モデルの不具合ではありません。developer.md §87.3)。

## 実行

```
make
./Run.sh            # 逐次(9 本の計算と判定で 1 分以下)。Log.txt と 2 つの CSV を reference と比べ(ULP = 0)、項目 2〜9 を判定する
./Run_MPI.sh 2      # MPI(N ランク。行が 8 なので N ≤ 4)
python3 Fig.py      # 図 1〜3 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference は、人間が結果を確かめてから `./Run.sh -u` で作り直します(CLAUDE.md の絶対規律 1)。毎 push の CI(`ci.yml`)が
逐次と MPI 2 ランクで、夜間の CI(`nightly.yml`)が逐次・MPI 1・2・4 ランク・`-fcheck=all` のビルドで回します。

| ファイル | 内容 |
|---|---|
| `param.txt` | 基本のパラメータ(判定 1・2) |
| `param_fixed.txt` ほか 7 つ | 構成ごとのパラメータ(fixed・tight・avg・sd0・hydro・dflt・tyx・partial) |
| `data_vzcol/` | 土層厚(`sd.txt`・`sd_zero.txt`)と区画番号(`zone.txt`。全セル 1) |
| `Run.sh`・`Run_MPI.sh` | 実行と、reference との比較(判定 1)・判定 2〜9 |
| `Check_vzcol.py` | 判定 2〜8(標準ライブラリだけ) |
| `reference/` | 比べる相手の `Log.txt`・`vz_zone.csv`・`vz_column.csv`・`param.txt` と、ビルドの記録(`env/`) |
| `Fig.py` | 図 1〜3(図 3 は `Check_vzcol.py` の関数を回して値を集める) |
| `result/`・`result_<構成>/` | 計算結果(`Log.txt`、`vz_column.csv`・`vz_zone.csv`、鉛直分布 `vzprof_1_*.csv`) |
| `Screen_<構成>.log` | 構成ごとの画面出力(判定 8・9 が読む) |

## 関連文書

- [鉛直不飽和浸透(VZ)流出](../../docs/users_guide/vz.md) — 計算のしくみ、区画の読み出し、出力、パラメータと既定値の根拠
- developer.md §87.2(実装)・§87.3(検証)・§87.6(小杉式の原論文との照合)・§87.7(試算用の既定)・
  §10(`-Ofast` のビルドの最終桁とコンパイラの版)・§169(既定のビルドと reference)・§172.8(reference の比較範囲)
- [test/vzzone](../vzzone/README.md) — 区画・共有柱・出口・保存 → 再開
- [examples/vz_tani2023](../../examples/vz_tani2023/README.md) — 谷(2023)の事例の再現

## 参考文献

[^tani2023]: 谷 誠 (2023): 鉛直不飽和浸透に基づく新しい洪水流出モデルの適用による山地小流域の流出機構の再検討. 水文・水資源学会誌, 36(1), 20–51. doi:10.3178/jjshwr.36.1741(VZ 流出モデル。試算用の既定は表−2 の竜ノ口山の土壌)
[^kosugi1996]: Kosugi, K. (1996): Lognormal distribution model for unsaturated soil hydraulic properties. *Water Resources Research*, 32(9), 2697–2703. doi:10.1029/96WR01776(式 (7)・(8)・(14)・(20)・(21))
[^celia1990]: Celia, M. A., Bouloutas, E. T. and Zarba, R. L. (1990): A general mass-conservative numerical solution for the unsaturated flow equation. *Water Resources Research*, 26(7), 1483–1496. doi:10.1029/WR026i007p01483
