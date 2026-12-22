# test/sfzone — 貯留関数法の区画のタンク・出口・雨の扱い・遅れ時間・蒸発散・有効雨量・再開

[English](en/README.md)

貯留関数法の区画流出(区画ごとに 1 つのタンク S = K q^P)を、[test/vzzone](../vzzone/README.md) と同じ 7 × 8 セルの
小さな領域で確かめる検定です。タンクの貯留を、線形貯留(P = 1)の厳密解・非線形タンク(P = 0.6・0.4)の細かい刻みの
RK4 の参照解・雨の後の逓減の解析解・一定の雨の定常解に比べ、受水セルの水深・地表水の総量・Log の S_total を、区画の
移送量と雨から組み立てた値に比べます。雨の分布の面積平均・基底流・既定値・同期間隔・遅れ時間・蒸発散・降雨遮断による
有効雨量の分離(初期損失と固定遮断率)・保存 → 再開・VZ との併用も、それぞれの解析的な値や対照の計算に比べます。仕組みは
[貯留関数法の区画流出](../../docs/users_guide/sfm.md)の章にあります。

タンクの貯留は、線形貯留の厳密解と相対 3.2e-7、非線形タンクの参照解と 4.4e-8(流出強度は 1.1e-7)、逓減の解析解と
3.6e-7 以内で合います。区画の収支残差は入力の 4.4e-14、S_total の台帳のずれは 6.8e-15 m で、同期時刻の保存 → 再開と、
遮断の貯留が満ちる途中の保存 → 再開は、連続計算と全桁で一致します。累積の基底流と有効雨量は、厳密な積分・閉じた形と
相対 2.9e-13・1.8e-14 で合います。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 区画・受水セル・出口、3 つのタンクの貯留関数、降雨、雨の分布、基底流](figs/setup.webp)

**図 1** 配置。(a) 平面。列 1〜5 の区画セルが 3 つの区画(色)に分かれ、列 7 の行 1・3・5 が受水セル O_a・O_b・O_c
です。受水セルは周りを領域外(灰色)に囲まれているので、地表水は動きません。矢印は区画の流出の行き先と配分率で、
区画 1 は O_a へ 0.6・O_b へ 0.4、区画 2 は O_a へ 1.0(区画 1 と同じ受水セル)、区画 3 は系外へ出します。O_c は雨だけを
受ける対照です。破線の範囲は、構成 mosaic で VZ の区画にする行 6〜8 です。(b) 3 つのタンクの貯留関数。丸は初期の
流出強度 $`q_0`$(区画 3 は 0 で図の外)、四角は一定の雨 10 mm/h の定常の $`S = K r^P`$ です。(c) 降雨。全セルに一様に
与えます。(d) 構成 avg の雨の分布(`prmap.txt`。mm/day で、24 mm/day が時系列の倍率 1 にあたる)。区画の中でも行ごとに
違いますが、区画ごとの平均はどれも 24 mm/day です。(e) 構成 bflow の区画の基底流。点は与えた時系列の点で、範囲の外は
端の値を保持します。

| 項目 | 値 |
|---|---|
| 領域 | 70 m × 80 m(7 × 8 セル、Δx = Δy = 10 m)。領域内は 43 セル(区画 40 + 受水 3)。地盤高 0、粗度 0.05 |
| 区画 | 列 1〜5 の行 1〜3 が区画 1、行 4〜5 が区画 2、行 6〜8 が区画 3(1500・1000・1500 m²。`data_sfzone/zone.txt`) |
| タンク | 区画 1: K = 10、P = 0.6、$`q_0`$ = 0.1 mm/h($`S_0`$ = 2.512 mm)。区画 2: K = 2 h、P = 1(線形貯留)、$`q_0`$ = 1 mm/h($`S_0`$ = 2 mm)。区画 3: K = 20、P = 0.4、$`q_0`$ = 0(乾いた状態)。値は検定用の例示値 |
| 出口 | 区画 1: O_a 0.6・O_b 0.4、区画 2: O_a 1.0(`sfm_out_kind = 1`)。区画 3: 系外流出(`sfm_out_kind = 2`) |
| 初期 | 地表水なし |
| 降雨 | test/vzzone と同じ。0〜60 分 1 mm/h、61〜180 分 50 mm/h、181 分以降 0 を全セル一様に。合計 101.0 mm |
| 時間 | dt = 5 s、同期 `dt_sfm` = 0(毎ステップ)、12 h。内部刻みの許容 `sfm_tol` = 1e-4(既定) |
| 出力 | 区画の CSV(`sfm_zone.csv`)と受水セルのプローブを 10 分ごと、Log を 30 分ごと |

構成は、停止を確かめる 7 本を含めて 37 本の計算です。基本のほかは、基本からの違いだけを書きます。

| 構成 | 基本からの違い | 判定の項目 |
|---|---|---|
| 基本(`param.txt`) | — | 1・2 |
| avg(`param_avg.txt`) | 雨を分布で与え(`prtype = 2`。`prmap.txt` × 時系列の倍率)、`f_sfm_rain = 1`(区画内の面積平均) | 3 |
| strictfail(`param_strictfail.txt`) | avg と同じ雨で `f_sfm_rain = 0`(厳密モード) | 3(停止すること) |
| save・restart(`param_save.txt`・`param_restart.txt`) | 6 h(同期時刻)で状態を保存し、再開して 12 h まで | 4 |
| bflow(`param_bflow.txt`) | 区画 1 に namelist の基底流(30.5 分まで 0、90 分で 2 → 4 mm/h の段差、300.25 分に 1 mm/h、以後保持)、区画 3 に `data_sfzone/base3.txt` の基底流(10 分まで 0.5 mm/h、360 分に 1.5 mm/h、以後保持)。区画 2 はなし。`Run.sh` が sed で 6 h の保存 → 再開も回す | 5・4 |
| dflt(`param_dflt.txt`) | 区画 1 の `sfm_p`・`sfm_q0_mmh` を書かない(既定は 0.6・0.1 mm/h)。数値制御の `dt_sfm`・`sfm_tol`・`sfm_dt_min` は基本でも書かず、既定値を使う | 6 |
| nok・pbig | 区画 2 の `sfm_k` を消す・区画 3 の P を 1.5 にする(`Run.sh` が基本を sed で書き換える) | 6(停止すること) |
| sync(`param_sync.txt`) | `dt_sfm = 60` s | 7 |
| psync | sync を同期区間の途中の 21625 s(区間の 5 ステップ目)で保存し、再開して 12 h まで | 7 |
| lag(`param_lag.txt`) | 遅れ時間 `sfm_tl_h` = 0.5・1・0.2501 h(dt の倍数に丸めて 360・720・180 ステップ。区画 3 は 0.25 h)。6 h の保存 → 再開も回す | 8・4 |
| lag_sync・lag_psave・lag_prestart | lag に `dt_sfm = 60` s を加えた計算と、その同期区間の途中(21625 s)の保存 → 再開 | 8 |
| et(`param_et.txt`) | 蒸発散(`fn_evap`。可能蒸発散 48 mm/day = 2 mm/h の一定値)を加え、残った要求をタンクから引く。区画 2 は `sfm_elim_mm = 5`、区画 3 は 20 mm と遅れ時間 0.25 h。6 h の保存 → 再開も回す | 9・4 |
| et_steady(`param_et_steady.txt`) | 一定の雨 10 mm/h を 48 h、et と同じ蒸発散(区画 2 は `sfm_elim_mm = 5`、区画 3 は 100 mm、遅れ時間なし)。記録は 1 時間ごと | 9 |
| ic(`param_ic.txt`) | 降雨遮断(`fn_intercept`)の初期損失(`f_icmodel = 2`)の 2 段の遮断率 `ic_alpha_fill = 0.5`・`ic_smax_mm = 20`・`ic_alpha_full = 0`(木村の f1 = 0.5・R_sa = 40 mm。全セル一様)。遮断の貯留が満ちる途中の 1.5 h(雨 25.3 mm、貯留 12.6 mm。満ちるのは 107.75 分)の保存 → 再開も回す | 10・4 |
| ic2・icmap・icbad | ic の 3 つの値を 1・10 mm・0.3 にする(初期損失 10 mm の後に遮断率 0.3)・遮断率 2 つと最大貯留を同じ値の分布ファイル(`icfill.txt`・`icfull.txt`・`icsmax.txt`)で与える・`ic_alpha_fill = 0` にする | 10(icbad は停止すること) |
| icfix・icfixmap | 遮断を固定遮断率(`f_icmodel = 1`)の `ic_alpha = 0.3` にする・同じ値の分布ファイル `icfix.txt`(`fn_icalpha`)で与える | 10 |
| icnf | ic の保存から遮断の貯留のファイル `intercept_initloss.dat` を除いて再開する | 4(停止すること) |
| steady(`param_steady.txt`) | 一定の雨 10 mm/h を 48 h。記録は 1 時間ごと | 11 |
| mosaic(`param_mosaic.txt`) | 行 6〜8 を VZ の区画にし(`fn_vz`。試算用の既定の柱、柱の深さ 3 m、土層厚 1 m、系外流出)、貯留関数は区画 1・2(`zone_mosaic.txt`・`vzzone_mosaic.txt`) | 12 |
| overlap・outvz | mosaic で VZ と貯留関数の区画を重ねる(`vzzone_overlap.txt`)・区画 2 の出口を VZ のセル (3, 7) に置く | 12(停止すること) |

## 理論

**タンク。** 区画のタンクは、単位面積あたりの貯留 S と流出強度 q について次を解きます(r は区画に降った地上雨量)。
P = 1 は時定数 K [h] の線形貯留です。検定は SI(S [m]、q [m/s])の形で比べます。

```math
\frac{dS}{dt} = r(t) - q, \qquad S\,[\mathrm{mm}] = K\,q\,[\mathrm{mm/h}]^{P}
\quad\Longleftrightarrow\quad
q = c\,S^{m}, \qquad m = \frac{1}{P}, \qquad c = \frac{(1000/K)^{m}}{3.6\times10^{6}}
```

数値解法は後退 Euler(スカラーの Newton 法を区間の二分法で保護)で、内部の時間刻みは「刻み h で 1 歩」と「h/2 で
2 歩」の貯留の差で自動調整し、受理した歩は局所外挿を採ります(この組み合わせは ENCflow 独自)。流出量を「前の貯留 +
雨 − 新しい貯留」で定義するので、区画の収支は丸めを除いて閉じます。P = 0.6 は貯留関数法で標準的に使われてきた値
です[^kimura1961]。一様な斜面の定常な面状流を Manning 則の運動波で表したときの S ∝ q^0.6 にあたります(この導出は
ユーザーガイドの説明)。

**線形貯留の厳密解。** 雨はステップの中で一定(地上雨量の更新は 60 s ごと)なので、P = 1 の区画 2 はステップごとに
厳密に解けます。

```math
S_{n+1} = S_{\mathrm{eq}} + \left(S_n - S_{\mathrm{eq}}\right) e^{-\Delta t/\tau}, \qquad \tau = 3600\,K\ \mathrm{s}, \qquad S_{\mathrm{eq}} = \tau\,r_n
```

**非線形タンクの参照解。** P = 0.6・0.4 の区画 1・3 は厳密解がないので、同じ区分一定の雨で $`dS/dt = r_n - c\,S^m`$ を、
1 ステップを 10 分割した古典的な 4 次の Runge–Kutta 法(刻み 0.5 s)で解いた値を参照解とします。

**逓減の解析解。** 雨が止んだ後(r = 0)は $`dS/dt = -c\,S^m`$ を積分できます。雨が止んだ後の最初の記録時刻
$`t_1`$ = 11400 s の貯留 $`S_1`$ から次のとおりです(P = 1 では $`c = 1/\tau`$)。

```math
S(t)^{1-m} = S_1^{1-m} + (m - 1)\,c\,(t - t_1) \quad (P < 1), \qquad S(t) = S_1\,e^{-c\,(t - t_1)} \quad (P = 1)
```

**定常。** 一定の雨 r が続くと、どのタンクも $`q \to r`$、$`S \to K r^P`$ に近づきます(r = 10 mm/h で区画 1・2・3 の
S は 39.81・20.00・50.24 mm)。応答の時間の目安は $`dS/dq = K P q^{P-1}`$ です。

**受水セルと台帳。** 区画の流出は同期区間ごとに出口へ渡り、`sfm_out_kind = 1` の区画は配分率で受水セルの水深に加え、
`sfm_out_kind = 2` の区画は系外へ出します。出口までの移動の遅れはありません。区画セルに降った雨は、同じステップの
うちにタンクの入力として回収されるので、地表に残るのは受水セルの水だけです。受水セルの周りは領域外なので、水深は雨と
移送の和そのものです。Log の $`S_{\mathrm{surf}}`$ は領域内 N = 43 セルの平均水深です。

```math
h_{O_a} = R + \frac{0.6\,V_{\mathrm{sf},1} + V_{\mathrm{sf},2}}{A}, \qquad h_{O_b} = R + \frac{0.4\,V_{\mathrm{sf},1}}{A}, \qquad h_{O_c} = R, \qquad
S_{\mathrm{surf}}\,N A = 3\,R A + V_{\mathrm{sf},1} + V_{\mathrm{sf},2}
```

Log の S_total は、地表水と S_grnd(タンクの貯留と移動中の水の $`\sum_z A_z S_z`$ を全セル数で割った柱状換算)の和です。
雨は全セルに入り、系外へ出るのは区画 3 の量だけです。基底流は外から与える量で、地表セルへ渡る区画の分
$`V_{b,\mathrm{in}}`$ は系への入力、系外流出の区画の分 $`V_{b,\mathrm{ext}}`$ は S_total に現れません(基底流のない構成
では 0)。区画の収支残差 res は、`sfm_zone.csv` の累積量から次で作ります(添字 0 は初期値)。

```math
S_{\mathrm{total}}(t) = S_{\mathrm{total}}(0) + R(t) + \frac{V_{b,\mathrm{in}}(t) - \left[V_{\mathrm{ext}}(t) - V_{b,\mathrm{ext}}(t)\right]}{N A},
\qquad
\mathrm{res} = V_{\mathrm{store}} + V_{\mathrm{lag}} - \left(V_{\mathrm{store},0} + V_{\mathrm{lag},0}\right) - V_{\mathrm{in}} + V_D + V_{\mathrm{ev}}
```

**雨の扱い。** 厳密モード(`f_sfm_rain = 0`。既定)は、区画のセルの雨が一致することを毎回検査して使い、違えば停止
します。面積平均モード(`f_sfm_rain = 1`)は区画の全セルの面積平均を使います(雨の総量は保存されますが、平均入力への
置換という近似です)。avg の雨はセル i の倍率 $`m_i`$(`prmap.txt` の値 / 24)× 時系列なので、区画 z の $`n_z`$ セルの
平均 $`\bar m_z`$ と時系列の積算 R から、区画の入力と台帳は次のとおりです(受水セルの倍率は 1)。

```math
V_{\mathrm{in},z} = A_z\,\bar m_z\,R, \qquad \bar m_z = \frac{1}{n_z}\sum_{i \in z} m_i, \qquad
S_{\mathrm{total}}(t) = S_{\mathrm{total}}(0) + \frac{R}{N}\Bigl(\sum_{i} m_i + 3\Bigr) - \frac{V_{\mathrm{ext},3}}{N A}
```

**基底流。** 区画の基底流 $`b_z(t)`$(区画面積あたりの mm/h)は与えた点の区分線形で、範囲の外は端の値を保持し、同じ
時刻の 2 点は段差です。同期区間ごとに区間の積分 × 区画面積を流出に加えて出口へ渡します。タンクの貯留と収支残差は
変わりません。

```math
V_{b,z}(t) = \frac{A_z}{3.6\times10^{6}}\int_0^{t} b_z(s)\,ds, \qquad V_{\mathrm{out},z} = V_{D,z} + V_{b,z}
```

**同期と途中の保存。** タンクは `dt_sfm` ごとに、その区間の各ステップの雨を区分一定の入力として進め、区間の流出を
区間末にまとめて出口へ渡します。`dt_sfm = 60` s でも入力は毎ステップ同期と同じで、貯留は内部刻みの許容 `sfm_tol` の
規模で参照解に合うはずです。区間の途中で終わる計算を保存するときは、残りのステップを同期してから保存します。再開した
計算は区間の切れ目が 1 か所変わるだけなので、貯留の差は時間誤差の許容の規模に収まり、入力と収支は引き継がれます。
同期時刻で保存した計算は、連続計算と同じ演算を同じ順に行うので、全桁で一致するはずです。

**遅れ時間。** 遅れ時間 $`T_L`$ は、雨を $`T_L`$ 遅らせてタンクに入れる形で表します。$`T_L`$ は dt の整数倍
$`n_L \Delta t`$ に丸め、計算開始の前も初期の流出強度 $`q_0`$ で定常だったとみなします。遅れの間の雨は移動中の水
$`V_{\mathrm{lag}}`$ として数えます。

```math
\frac{dS}{dt} = r(t - T_L) - q, \qquad
V_{\mathrm{lag}}(t_n) = A_z\Bigl[\sum_{k = n - n_L + 1}^{n} r_k\,\Delta t + \max(0,\ n_L - n)\,\Delta t\,q_0\Bigr]
```

参照解は、遅らせた雨(最初の $`n_L`$ ステップは $`q_0`$)に対する厳密解・RK4 です。初期が定常なので、遅れのある
計算は遅れのない計算を $`T_L`$ だけずらしたものになります。

**蒸発散。** 蒸発散の要求のうち樹冠と地表水で引いて残った分を、区画ごとに面積平均して、毎ステップ、タンクを
進めた後に貯留から引きます。`sfm_elim_mm`($`S_{\mathrm{lim}}`$)を与えない区画は $`w = \min(S,\ E\Delta t)`$ で、
与えた区画は、ステップの中で $`dS/dt = -E\min(1,\ S/S_{\mathrm{lim}})`$ を厳密に解いた量です。遅れの間の雨からは
引きません。

```math
w = \begin{cases} E\,\Delta t & (S - E\,\Delta t \ge S_{\mathrm{lim}}) \\ \ell + (S - \ell)\left[1 - e^{-(E\,\Delta t - \ell)/S_{\mathrm{lim}}}\right], \quad \ell = \max(S - S_{\mathrm{lim}},\ 0) & (S - E\,\Delta t < S_{\mathrm{lim}}) \end{cases}
```

一定の雨 r と可能蒸発散 E の定常では、貯留が $`S_{\mathrm{lim}}`$ より多い区画は $`q \to r - E`$、少ない区画は
$`r = q + E\,K q^P / S_{\mathrm{lim}}`$ の解に近づきます(et_steady の区画 1・2 は 8 mm/h、区画 3 は 9.035205 mm/h)。
ただし、出力の q は引いた直後の貯留から求めるので、区間の平均より $`(dq/dS)\,w/2`$ だけ低くなります。相対の差は次の
見積もりで、区画 1・2・3 で 6.7e-5・8.7e-5・3.5e-5 です(この見積もりは本 README の説明)。

```math
\frac{\Delta q}{q} \approx \frac{1}{q}\frac{dq}{dS}\,\frac{w}{2} = \frac{w}{2 P S}
```

**有効雨量の分離。** 木村の方法[^kimura1961]の一次流出率 f1・飽和雨量 R_sa(累積雨量が R_sa に達するまでは雨の
f1 だけが流出に寄与し、以後は全量)は、タンクの前の降雨遮断で与えます。初期損失の 2 段の遮断率は、貯留が最大貯留
$`s_{\max}`$ に満ちるまで雨の $`a_1`$ を、満ちた後は $`a_2`$ を遮断するので、累積の有効雨量は閉じた形になります。
木村の形は $`a_1 = 1 - f_1`$、$`s_{\max} = (1 - f_1) R_{sa}`$、$`a_2 = 0`$ にあたります。遮断した水は系外への損失で、
S_total の式の R は $`P_e`$ に置き換わります。固定遮断率 $`\alpha`$ は貯留を持たず、いつも雨の $`\alpha`$ を遮断するので、
有効雨量は $`a_1 = a_2 = \alpha`$ の式と同じ $`(1 - \alpha) R`$ です($`s_{\max}`$ によりません)。

```math
P_e(R) = (1 - a_1)\min(R,\ R_f) + (1 - a_2)\max(R - R_f,\ 0), \qquad R_f = \frac{s_{\max}}{a_1}
\quad\Longrightarrow\quad
P_e = f_1\min(R,\ R_{sa}) + \max(R - R_{sa},\ 0)\ \ (\text{Kimura})
```

**遮断の貯留の保存 → 再開。** 初期損失の貯留 $`s`$ は保存ファイル `intercept_initloss.dat` に書かれ、再開の初めに読み
戻されます。満ちるまでは雨の $`a_1`$ を蓄え、満ちる時刻は $`s`$ で決まるので、満ちる前に保存すると、再開後の有効雨量は
復元した $`s`$ で決まります。ic の雨は 181 分で止み、蒸発散も使わないので、雨が止んだ後(6 h など)の保存では $`s`$ が
再開後の計算に効かず、往復を確かめられません。そこで ic は、雨の途中で貯留が満ちる前の 1.5 h に保存します。

**VZ との併用。** mosaic の VZ の区画は系外へ出すので、貯留関数の区画 1・2 と受水セルは、併用しない計算と同じ
はずです。全体の台帳には VZ の系外流出 $`V_{\mathrm{ext,VZ}}`$ が入り、柱の非線形残差の予算(1e-11 m/s)の分だけ
ずれを許します。

| 記号 | 意味 | 単位 |
|---|---|---|
| S, q | タンクの貯留(単位面積)と流出強度(`sfm_zone.csv` の S・q) | mm, mm/h(式は m, m/s) |
| K, P | 貯留係数と貯留指数 | $`\mathrm{mm}^{1-P}\,\mathrm{h}^{P}`$, — |
| m, c | SI の $`q = c S^m`$ の指数(1/P)と係数 | —, — |
| $`r_n`$, Δt | ステップ n の地上雨量と時間刻み(5 s) | m/s, s |
| R | 地上雨量の積算(雨の表を 60 s ごとに更新する規則で積算。12 h で 101.015 mm) | m |
| A, N | セルの面積(100)と領域内のセル数(43) | m², — |
| $`A_z`$ | 区画 z の面積 | m² |
| $`h_c`$ | 受水セル c の水深 | m |
| $`V_{\mathrm{in}}`$, $`V_D`$ | 区画の累積の入力と流出(vin・vdrain) | m³ |
| $`V_{\mathrm{sf}}`$, $`V_{\mathrm{ext}}`$ | 地表セルへの移送と系外流出の累積(vsurface・vexternal) | m³ |
| $`V_{\mathrm{store}}`$, $`V_{\mathrm{lag}}`$, $`V_{\mathrm{ev}}`$, $`V_b`$ | 貯留、移動中の水、タンクから引いた蒸発散と基底流の累積(vstore・vlag・vevap・vbase) | m³ |
| res | 区画の収支残差(residual) | m³ |
| $`S_{\mathrm{surf}}`$, $`S_{\mathrm{total}}`$ | Log の地表水と全貯留(全セルの平均水深) | m |
| $`T_L`$, $`n_L`$ | 遅れ時間とそのステップ数 | h, — |
| E, $`S_{\mathrm{lim}}`$, w | 可能蒸発散(2 mm/h)、蒸発散を減らし始める貯留、1 ステップに引く量 | mm/h, mm, mm |
| $`a_1`$, $`s_{\max}`$, $`a_2`$ | 満ちるまでの遮断率、最大貯留、満ちた後の遮断率 | —, mm, — |
| $`s`$, $`\alpha`$ | 初期損失の遮断の貯留、固定遮断率 | mm, — |
| $`P_e`$ | 累積の有効雨量(遮断の後の地上雨量の積算) | m |
| $`m_i`$, $`\bar m_z`$ | avg のセルの雨の倍率と区画の平均 | — |

## 判定

`Run.sh` が次の 12 項目を順に行い、すべてを満たせば合格です。$`t_k`$ は `sfm_zone.csv` の記録の時刻(600 s ごと。
steady と et_steady は 3600 s ごと)、$`t_{\mathrm{end}}`$ は最後の記録です。相対の差は、特に書かないかぎり全記録・全区画の
最大です。

**1. reference と一致する**(`../Scripts/Run_case.sh`・`Compare_ref.sh`)。`result/` の `Log.txt`・`sfm_zone.csv` の数値を
`reference/` の同じファイルの同じ位置の数値と比べます(`Log.txt` の 6 列目の Runge と、`sfm_zone.csv` の収支の残差 residual を
含む全列)。$`a`$ は計算、$`b`$ は reference の値、$`\delta`$ は
その数値の印字の最終桁で、`ULP=0`・`RTOL=0` なので、全数値が全桁で一致することを見ます。`param.txt` が
`reference/param.txt` と違うときは、比較できないとして止めます。

```math
\mathrm{round}\!\left(\frac{|a - b|}{\delta}\right) \le 0
```

`sfm_zone.csv` の内容は、項目 2〜12 でも確かめます。

**2. 基本の解析的な性質**(`Check_sfzone.py base`)。(0) 区画の入力が、面積 × 地上雨量の積算(雨の表を 60 s ごとに
更新する規則で Python が作る)に合います。(1) 区画 2 の貯留が線形貯留の厳密解 $`S^{\mathrm{ex}}`$ に、(2) 区画 1・3 の
貯留と流出強度が RK4 の参照解 $`S^{\mathrm{rk}}`$、$`q^{\mathrm{rk}} = c\,(S^{\mathrm{rk}})^m`$ に合います。(3) $`t_k > t_1`$ =
11400 s の 53 記録で、3 区画の貯留が逓減の解析解 $`S^{\mathrm{rec}}`$ に合います。

```math
\max_{k,\,z} \frac{\left| V_{\mathrm{in},z} - A_z\sum_{n \le n_k} r_n \Delta t \right|}{A_z\sum_{n \le n_k} r_n \Delta t} < 10^{-12}, \qquad
\max_k \frac{\left| S_2 - S_2^{\mathrm{ex}} \right|}{S_2^{\mathrm{ex}}} < 10^{-6}, \qquad
\max_k \frac{\left| S - S^{\mathrm{rk}} \right|}{S^{\mathrm{rk}}} < 10^{-5}, \quad
\max_k \frac{\left| q - q^{\mathrm{rk}} \right|}{q^{\mathrm{rk}}} < 2\times10^{-5}, \qquad
\max_{k,\,z} \frac{\left| S - S^{\mathrm{rec}} \right|}{S^{\mathrm{rec}}} < 10^{-5}
```

(4) 出力の q 列が $`(S/K)^{1/P}`$ に、(5) 収支残差が丸めの規模に収まります。(a) 最後の記録で、区画 1・2 の系外流出と
区画 3 の地表への移送がちょうど 0、区画 3 の系外流出が正で、受水セルの水深(プローブ。5 桁の表示)が理論の式の値
$`h_c^{\mathrm{exp}}`$ に合います。(b) Log の地表水の総量が受水セルへの雨と移送の和に、(c) Log の行(30 分ごと。t = 0 を
除く)の S_total が台帳の式の値に合います。

```math
\max \frac{\left| q - (S/K)^{1/P} \right|}{(S/K)^{1/P}} < 10^{-12}, \qquad
\max_{k,\,z} \frac{\left| \mathrm{res} \right|}{\max\left(V_{\mathrm{in}},\ V_{\mathrm{store}}\right)} < 10^{-12}, \qquad
\left| h_c(t_{\mathrm{end}}) - h_c^{\mathrm{exp}} \right| < 1.5\times10^{-5}\ \mathrm{m}
```

```math
\frac{\left| S_{\mathrm{surf}}\,N A - \left(3 R A + V_{\mathrm{sf},1} + V_{\mathrm{sf},2}\right) \right|}{3 R A + V_{\mathrm{sf},1} + V_{\mathrm{sf},2}} < 10^{-12}, \qquad
\max_k \left| S_{\mathrm{total}}(t_k) - S_{\mathrm{total}}^{\mathrm{exp}}(t_k) \right| < 2\times10^{-12}\ \mathrm{m}
```

**3. 雨の扱い**(avg は `Check_sfzone.py avg`)。最後の記録で、各区画の入力が $`A_z \bar m_z R`$ と相対 1e-12 未満で、
S_total が理論の式と 2e-12 m 未満で合います。strictfail は、`encflow` が 0 でない終了コードで止まり、画面に
`rainfall differs within zone` が出ることを見ます。

**4. 保存 → 再開**(`Check_sfzone.py restart`。基本・bflow・lag・et・ic)。再開した計算の `sfm_zone.csv` の全行が、
連続計算の最後の同じ行数と文字列で一致し、`Log.txt` の再開時刻より後の行の S_surf・S_grnd・S_total が一致します。
保存は ic が 1.5 h、ほかが 6 h です。icnf は `intercept: state file not found` を示して止まります。

**5. 基底流**(`Check_sfzone.py bflow`。基本の結果と比べる)。(e) vbase の列は bflow の `sfm_zone.csv` にだけあり、最後の
列に加わります。全記録・全区画で、累積の基底流が Python の分数で計算した区分線形の厳密な積分 $`V_b^{\mathrm{exact}}`$ に
合います(期待値が 0 の区画 2 は、$`\lvert V_b \rvert`$ を同じしきい値と比べる)。(f) タンク側の 10 列(time・zone・area・
rain・q・S・vin・vstore・vdrain・residual)が基本と文字列で一致します。(g) 出口の量 $`V_{\mathrm{out}}`$(区画 1・2 は
vsurface、区画 3 は vexternal)が流出 + 基底流に合い、もう一方の列 $`V_{\mathrm{other}}`$ が 0 です。(h) S_total が台帳の式
(基底流を含む)と 2e-12 m 未満で合います。

```math
\max_{k,\,z} \frac{\left| V_b - V_b^{\mathrm{exact}} \right|}{V_b^{\mathrm{exact}}} < 10^{-12}, \qquad
\max_{k,\,z} \max\!\left( \frac{\left| V_{\mathrm{out}} - \left(V_D + V_b\right) \right|}{V_D + V_b},\ \left| V_{\mathrm{other}} \right| \right) < 10^{-13}
```

**6. 既定値と入力の検査**(dflt は `Check_sfzone.py dflt`)。dflt の画面に `dt_sfm`・`sfm_tol`・`sfm_dt_min`・`sfm_p(1)`・
`sfm_q0_mmh(1)` の採用値が `(default)` 付きで出て、`sfm_zone.csv`・`Log.txt`・受水セル O_a・O_b のプローブの 4 ファイルが
基本とバイト一致します。nok は `sfm_k(2) must be given`、pbig は `sfm_p(3) must satisfy 0 < P <= 1` を示して止まります。

**7. 同期間隔と途中の保存**(`Check_sfzone.py sync`・`partial`)。sync の記録の数が基本と同じ(216)で、同期時刻の貯留が
参照解(区画 2 は厳密解、区画 1・3 は RK4。毎ステップの雨)と相対 1e-4 未満、入力が基本と相対 1e-12 未満、収支残差が
項目 2(5) と同じ式で 1e-12 未満、S_total が 2e-12 m 未満で合います。psync は、保存の前に画面に
`sfm: syncing the partial interval of 5 steps before saving` が出て(`Run.sh` が確かめる)、再開後の記録の貯留が連続計算
(sync)と相対 1e-4 未満、入力が相対 1e-12 未満、収支残差が 1e-12 未満です。

**8. 遅れ時間**(`Check_sfzone.py lag` と `partial`)。vlag の列は lag の `sfm_zone.csv` にだけあり、residual の後に
加わります。入力 vin が遅れのない基本と相対 1e-12 未満で合い(遅れは雨の回収の後に効く)、遅らせた雨に対する参照解
(区画 2 は厳密解、区画 1・3 は RK4)と貯留が相対 tol 未満・流出強度が 2 tol 未満、vlag が理論の式と相対 1e-12 未満、
収支残差 $`\lvert \mathrm{res} \rvert / \max(V_{\mathrm{in}},\ V_{\mathrm{store}} + V_{\mathrm{lag}})`$ が 1e-12 未満、S_total が
2e-12 m 未満で合います。tol は lag で 1e-6、lag_sync(`dt_sfm = 60` s)で 1e-4 です。lag_prestart には、項目 7 の psync と
同じ `Check_sfzone.py partial` の判定を、lag_sync を連続計算として行います。

**9. 蒸発散**(`Check_sfzone.py et`・`et_steady`)。vevap の列は vlag の後に加わります。ステップごとに「タンクを進める
(RK4、P = 1 は厳密解)→ 蒸発散を引く(上の w)」をなぞった参照解 $`S^{\mathrm{rep}}`$・累積 $`W^{\mathrm{rep}}`$ と、
貯留・累積の蒸発散を比べます。収支残差は $`\lvert \mathrm{res} \rvert / \max(V_{\mathrm{in}},\ V_{\mathrm{store}} + V_{\mathrm{lag}} + V_{\mathrm{ev}})`$
が 1e-12 未満、S_total は `evap.csv` の ev_total_m3(EV)を含む台帳と 1e-10 m 未満で合います。et_steady は 48 h の q を
定常の値に比べます($`q^{*}`$ は区画 3 の $`r = q + E\,K q^P / S_{\mathrm{lim}}`$ の解)。

```math
\max_k \frac{\left| S - S^{\mathrm{rep}} \right|}{\max\left(S^{\mathrm{rep}},\ 10^{-6}\ \mathrm{m}\right)} < 2\times10^{-6}, \qquad
\max_k \frac{\left| V_{\mathrm{ev}} - A_z W^{\mathrm{rep}} \right|}{A_z W^{\mathrm{rep}}} < 2\times10^{-6}, \qquad
\max_k \left| S_{\mathrm{total}} - S_{\mathrm{total}}(0) - R + \frac{V_{\mathrm{ext}} + \mathrm{EV} + \sum_z V_{\mathrm{ev},z}}{N A} \right| < 10^{-10}\ \mathrm{m}
```

```math
\frac{\left| q_{1,2} - (r - E) \right|}{r - E} < 2\times10^{-4}, \qquad \frac{\left| q_3 - q^{*} \right|}{q^{*}} < 2\times10^{-4}
```

**10. 有効雨量の分離**(`Check_sfzone.py ic`。ic・ic2・icfix)。2 段の遮断率の手順をステップごとに Python でなぞった有効雨量
$`r_e`$ について、入力 $`A_z \sum r_e \Delta t`$ と相対 1e-12 未満、区画 1 の最後の記録の累積の有効雨量が閉じた形
$`P_e(R)`$ と相対 1e-12 未満、貯留が有効雨量に対する参照解と相対 1e-6 未満、S_total が R を $`P_e`$ に置き換えた台帳と
2e-12 m 未満で合います。icfix は $`a_1 = a_2 = 0.3`$ の式で判定します。`sfm_zone.csv`・`Log.txt` は icmap が ic と、
icfixmap が icfix とバイト一致し、icbad は `ic_alpha_fill must satisfy 0 < a <= 1` を示して止まります。

**11. 定常**(`Check_sfzone.py steady`)。48 h の記録で、3 区画とも次を満たします。

```math
\frac{\left| q - 10 \right|}{10} < 10^{-6}, \qquad \frac{\left| S - K\,10^{P} \right|}{K\,10^{P}} < 10^{-6}
```

**12. VZ との併用**(`Check_sfzone.py mosaic`)。mosaic の `sfm_zone.csv` の全行(区画 1・2)が基本の区画 1・2 の行と文字列で
一致し、受水セル 3 つのプローブがバイト一致し、S_total が VZ の系外流出を含む台帳と合います。overlap は
`a cell belongs to both a VZ zone and a SFM zone`、outvz は `list_sfm_zone: an outlet cell is a VZ cell` を示して止まります。

```math
\max_k \left| S_{\mathrm{total}} - S_{\mathrm{total}}(0) - R + \frac{V_{\mathrm{ext,VZ}}}{N A} \right| < 2\times10^{-12} + 10^{-11} \times 43200\ \mathrm{s}
```

`Run_MPI.sh N` は、N ランク(既定 2。行が 8 なので N ≤ 4)の基本の計算の `Log.txt`・`sfm_zone.csv` を逐次の reference と
同じ条件(ULP = 0)で比べて項目 2 を判定し、`sfm_zone.csv` を同じバイナリの 1 ランクの計算ともバイト比較します。
avg・strictfail(全ランクが同時に止まること)・保存 → 再開・bflow・bflow の保存 → 再開・dflt・lag・et・et_steady・ic・
icmap・icfix・icfixmap・ic の保存 → 再開・icnf(全ランクが同時に止まること)・steady・mosaic・overlap・outvz を MPI で回して、
それぞれの判定を行い、lag・et・ic の出力と、同期区間の途中で保存した `sfm.dat`(psync と lag の 60 s)と、ic が 1.5 h で
保存した `intercept_initloss.dat` も 1 ランクの計算とバイト比較します。icmap・icfixmap は同じランク数の一様な値の計算と
バイト比較します。nok・sync の判定・ic2・icbad・pbig は MPI で回しません。

## 結果

![結果: 区画の貯留、流出強度、貯留の相対誤差、一定の雨の定常、有効雨量、タンクから引いた蒸発散](figs/result.webp)

**図 2** (a) 区画の貯留(基本)。白い点は参照解(区画 2 は線形貯留の厳密解、区画 1・3 は RK4)で、30 分ごとに描きます。
点線の $`t_1`$ = 11400 s(3.17 h)から後は、逓減の解析解とも比べます(項目 2(3))。(b) 流出強度。実線は基本、破線は lag
(遅れ時間 0.5・1・0.25 h)で、青い帯は雨です。(c) 貯留の参照解との相対誤差。実線は基本(毎ステップ同期)、破線は
sync(`dt_sfm = 60` s)で、横の破線は判定の許容です。(d) 一定の雨 10 mm/h を 48 h(実線 steady、破線 et_steady)。横線は
定常の値です。(e) 区画 1 の累積の有効雨量(入力 / 面積。30 分ごと)と閉じた形。点線は雨の積算です。(f) et のタンクから
引いた累積の蒸発散(点。30 分ごと)と、ステップごとのなぞり(黒い線)。

![判定の値: 値を許容で割った比](figs/result_checks.webp)

**図 3** `Check_sfzone.py` が判定する値を許容で割った比(対数)。灰色の帯が合格の範囲で、複数の区画・構成にわたる項目は
最大を示します。受水セルの水深の差(2(a))と有効雨量の閉じた形との差(10)は、検定の画面が値だけを表示するので、
同じ式で結果のファイルから計算した値です。一致を見る項目(1・4・5(f)・6 の dflt・10 の icmap と icfixmap・12 の行と
プローブ)と停止を見る項目は図にありません。

| 項目 | 判定の値 | 許容 |
|---|---|---|
| 1. reference(Log.txt・sfm_zone.csv) | 全数値が一致(identical) | ULP = 0 |
| 2(0) 区画の入力 | 相対 1.9e-14 | 1e-12 |
| 2(1) 区画 2 − 線形貯留の厳密解 | 相対 3.15e-7 | 1e-6 |
| 2(2) 区画 1・3 − RK4(貯留・流出強度) | 4.28e-8・7.13e-8、4.35e-8・1.09e-7 | 1e-5・2e-5 |
| 2(3) 逓減 − 解析解(区画 1・2・3。53 記録) | 5.08e-8・3.55e-7・4.89e-8 | 1e-5 |
| 2(4) q 列・2(5) 収支残差 | 相対 8.8e-16・4.4e-14 | 1e-12 |
| 2(a) 受水セルの水深 O_a・O_b・O_c | 差 4.3e-6・6.6e-7・4.7e-6 m(1.94251・0.64668・0.10102 m) | 1.5e-5 m |
| 2(b) 地表水の総量・2(c) S_total の台帳 | 相対 5.7e-14(269.020 m³)・6.75e-15 m | 1e-12・2e-12 m |
| 3. avg の入力(区画 1・2・3)・S_total | 相対 1.5e-15・1.8e-14・1.7e-15・3.05e-15 m | 1e-12・2e-12 m |
| 3. strictfail | 理由を示して停止 | 停止 |
| 4. 保存 → 再開(基本・bflow・lag・et・ic)・icnf | `sfm_zone.csv` 108 行(ic は 189 行)・`Log.txt` 12 行(ic は 21 行)が一致・理由を示して停止 | 一致・停止 |
| 5(e) 累積の基底流・5(f) タンク側の 10 列 | 相対 2.9e-13(216 行)・一致 | 1e-12・一致 |
| 5(g) 出口 = 流出 + 基底流・5(h) S_total | 相対 4.5e-14・7.37e-15 m | 1e-13・2e-12 m |
| 6. dflt・nok・pbig | 既定値の 8 行を表示し 4 ファイルが一致・2 つとも理由を示して停止 | 一致・停止 |
| 7. sync の貯留・入力・残差・S_total | 1.48e-5・1.8e-14・3.1e-15・6.34e-15 m(216 記録) | 1e-4・1e-12・1e-12・2e-12 m |
| 7. psync の貯留・入力・残差 | 5.95e-9・0・2.5e-15(108 行) | 1e-4・1e-12・1e-12 |
| 8. lag の貯留(区画 1・2・3)・流出強度 | 4.28e-8・2.75e-7・4.35e-8、7.13e-8・2.75e-7・1.09e-7 | 1e-6・2e-6 |
| 8. lag の入力・vlag・残差・S_total | 0・4.4e-16・3.7e-14・5.40e-15 m | 1e-12・1e-12・1e-12・2e-12 m |
| 8. lag_sync の貯留・流出強度 | 2.02e-6・1.29e-5・2.04e-6、3.37e-6・1.29e-5・5.10e-6 | 1e-4・2e-4 |
| 8. lag_sync の入力・vlag・残差・S_total | 1.8e-14・4.4e-16・3.0e-15・6.77e-15 m | 1e-12・1e-12・1e-12・2e-12 m |
| 8. lag_prestart の貯留・入力・残差 | 5.95e-9・0・2.7e-15 | 1e-4・1e-12・1e-12 |
| 9. et の貯留・累積の蒸発散(区画 1・2・3) | 9.37e-8・3.50e-7・3.76e-8、2.4e-13・2.80e-8・1.63e-8 | 2e-6 |
| 9. et の残差・S_total | 5.0e-14・9.11e-12 m | 1e-12・1e-10 m |
| 9. et_steady の q(区画 1・2・3) | 7.999468・7.999305・9.034891 mm/h(相対 6.7e-5・8.7e-5・3.5e-5) | 2e-4 |
| 10. ic・ic2・icfix の入力・閉じた形との差 | 2.0e-14・2.9e-14・3.2e-14、1.3e-14・1.3e-14・1.8e-14(81.015278・63.710694・70.710694 mm) | 1e-12 |
| 10. ic・ic2・icfix の貯留(区画 1・2・3) | 3.51e-8・3.11e-7・3.16e-8、2.73e-8・3.13e-7・1.90e-8、2.92e-8・3.16e-7・2.14e-8 | 1e-6 |
| 10. ic・ic2・icfix の S_total・icmap・icfixmap・icbad | 5.10e-15・5.25e-15・5.88e-15 m・ic・icfix とバイト一致・理由を示して停止 | 2e-12 m・一致・停止 |
| 11. steady の q・S(区画 1・2・3) | 4.4e-9・3.4e-11・3.1e-10、2.7e-9・3.4e-11・1.2e-10 | 1e-6 |
| 12. mosaic・overlap・outvz | 区画 1・2 の 144 行と受水セル 3 つが一致、S_total 1.50e-13 m・2 つとも理由を示して停止 | 一致・4.3e-7 m・停止 |

- 12 h までの流出は、区画 1 が 90.9 mm、区画 2 が 102.3 mm、区画 3 が 77.9 mm です(雨は 101.0 mm)。区画 2 が雨より多い
  のは、初期の貯留 2 mm も出るためです。貯留と流出強度の山は、どれも雨が止む 3.0 h の記録にあり、区画 1・2・3 で
  75.6・63.7・78.1 mm、29.1・31.8・30.2 mm/h です(図 2 (a)(b))。
- 毎ステップ同期の貯留の相対誤差は、区画 1・3 で 4.4e-8 以下です(図 2 (c))。区画 2 の線形貯留は、逓減で貯留が
  小さくなるにつれて相対誤差が増え、12 h の 3.15e-7 が最大です(許容 1e-6 の 31 %)。`dt_sfm = 60` s では、区画 1・3 が
  2.0e-6、区画 2 が 12 h に 1.48e-5 まで増えますが、許容 1e-4 の 15 % です。
- lag の計算は、初期が定常なので、基本の計算を遅れ時間だけずらしたものになります。区画 1・2 の貯留は、記録 3 つ・6 つ
  ずらした基本の値と相対 0・1.6e-13 で一致します。区画 3 の 0.2501 h は 0.25 h(180 ステップ)に丸められ、判定は
  その 180 ステップで合っています。
- 蒸発散の 12 h の累積は、供給制限だけの区画 1 が 24.0 mm(可能蒸発散 2 mm/h × 12 h のとおり)、$`S_{\mathrm{lim}}`$ = 5 mm の
  区画 2 が 14.8 mm、20 mm の区画 3 が 20.7 mm です(図 2 (f))。区画 2 は 7 h ごろに貯留が 5 mm を下回り、引く量が減ります。
- et_steady の q の r − E・定常解との差(相対 6.7e-5・8.7e-5・3.5e-5)は、理論の節の見積もり $`w/(2PS)`$ と 2 桁以上で
  合います。引く順序による差で、ステップごとのなぞり(項目 9 の et)は同じ順序をなぞるので、この差を含みません。許容
  2e-4 に対する余裕は 2.3 倍です。
- 遮断の量は、ic が 20.0 mm(最大貯留まで)、ic2 が 37.3 mm(初期損失 10 mm + 残りの雨の 0.3)、icfix が 30.3 mm(雨の
  0.3)です。
- ic の 1.5 h の保存 → 再開は、再開後の `sfm_zone.csv` 189 行・`Log.txt` 21 行が連続計算と一致します。保存した遮断の
  貯留(12.6 mm)を満杯の 20 mm に差し替えて再開すると一致しないので、この判定は貯留の往復を捉えます。6 h(雨が止んだ後)
  の保存では、満杯の貯留を 12.6 mm に差し替えても一致します(developer.md §7.7)。
- 余裕の小さい判定: 5(g) の出口の量は 4.5e-14 で、許容 1e-13 の 45 % です。
- 項目 3 の雨の分布は、区画ごとの平均がどれも 24 mm/day(倍率 1)なので、区画の入力は一様な雨のときと同じ値になります。
  面積平均の代わりに 1 セルの値などを使っても、この判定では区別できない場合があります。厳密モードの停止が確かめるのは、
  区画の中で雨が違うことの検出だけです。

## 限界

- タンクの K・P・遅れ時間は検定用の例示値で、現実の流域の流出を表すものではありません。貯留関数法の K・P は流域ごとの
  校正量で、観測との比較なしに予測には使えません。2 価の貯留関数(ヒステリシス)・深部浸透による損失・区画の中の寄与域は
  モデルにありません([ユーザーガイドの章](../../docs/users_guide/sfm.md)の「適用範囲と併用の制限」)。
- 受水セルは周りが領域外なので、出口から先の地表流と出口の背水は、この検定に含まれません。区画から出口までの移動の
  遅れは、モデルが解きません(遅れ時間は雨をずらすだけで、波形は変えません)。
- 受水セルの水深は、プローブの表示桁のため 1.5e-5 m の許容で、最後の記録だけを比べます。地表水の総量(項目 2(b))は
  相対 1e-12 で比べますが、O_a と O_b の分け方は見ません。
- RK4 の参照解と蒸発散のなぞりは、ENCflow と同じ区分一定の雨とステップの分け方を使うので、雨の更新規則や「進めてから
  引く」順序そのものの妥当性は確かめません(順序の影響は et_steady で見ます)。
- 面積平均モードの判定は、上の結果の最後の項目のとおり、平均の取り方を区別しません。平均雨量に対する応答と各セルの
  応答の平均の違い(面積平均の近似の大きさ)も比べません。
- 保存 → 再開は、同期時刻の 6 h と同期区間の途中の 21625 s の 2 通りと、ic の 1.5 h(遮断の貯留が満ちる途中)です。
  降雨遮断の貯留の回復(蒸発散による)は、ここでは確かめません(ic は蒸発散を使いません)。
- 遮断の分布ファイルはどれも全セル同じ値なので、一様な値と同じ結果になることだけを確かめ、分布の並び(行・列の向き)は
  確かめません。場所で変わる遮断率の分布は [test/chichibu_icmap](../chichibu_icmap/README.md) で確かめます。遮断は
  prtype = 1 の雨とだけ併せます(prtype = 3 の降雨分布との併用と再開は [test/prmap](../prmap/README.md))。
- VZ との併用は、貯留関数の側が変わらないことと全体の台帳だけを見ます。VZ の柱そのものは [test/vzcol](../vzcol/README.md)・
  [test/vzzone](../vzzone/README.md) で確かめます。
- 回帰は `Log.txt`・`sfm_zone.csv` です。CSV の内容は解析的な判定(項目 2〜12)と、`Run_MPI.sh` の 1 ランクとのバイト比較でも
  確かめます。

## 実行

```
make
./Run.sh            # 逐次(37 本の計算と判定で 20 秒以下)。Log.txt・sfm_zone.csv を reference と比べ(ULP = 0)、項目 2〜12 を判定する
./Run_MPI.sh 2      # MPI(N ランク。行が 8 なので N ≤ 4)
python3 Fig.py      # 図 1〜3 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference は、人間が結果を確かめてから `./Run.sh -u` で作り直します(CLAUDE.md の絶対規律 1)。今の reference は、
項目 2〜12 の解析的な判定に合格した計算の出力です(developer.md §106.4)。毎 push の CI(`ci.yml`)が逐次と MPI 2 ランクで、
夜間の CI(`nightly.yml`)が逐次・MPI 1・2・4 ランク・`-fcheck=all` のビルドで回します。基本・avg・bflow・mosaic・sync を
`-Og -fcheck=all` のビルドの逐次・2 ランク・4 ランクで回し、実行時検査に掛からず全出力が一致することも確かめてあります
(`Run.sh` に入れていない確認。developer.md §106.4)。

| ファイル | 内容 |
|---|---|
| `param.txt` | 基本のパラメータ(判定 1・2) |
| `param_<構成>.txt` | 構成ごとのパラメータ(avg・strictfail・save・restart・bflow・dflt・sync・lag・et・et_steady・ic・steady・mosaic)。ほかの構成は `Run.sh` が sed で作る |
| `data_sfzone/` | 領域(`mask.txt`)・区画番号(`zone.txt`・`zone_mosaic.txt`)・雨の分布(`prmap.txt`)・区画 3 の基底流(`base3.txt`)・遮断の分布(遮断率 `icfill.txt`・`icfull.txt`・`icfix.txt`、最大貯留 `icsmax.txt`)・VZ の区画(`vzzone_mosaic.txt`・`vzzone_overlap.txt`) |
| `Run.sh`・`Run_MPI.sh` | 実行と、reference との比較(判定 1)・判定 2〜12 |
| `Check_sfzone.py` | 判定 2〜5・6 の dflt・7〜12(標準ライブラリだけ) |
| `reference/` | 比べる相手の `Log.txt`・`sfm_zone.csv`・`param.txt` と、ビルドの記録(`env/`) |
| `Fig.py` | 図 1〜3(参照解は `Check_sfzone.py` の関数で計算し、図 3 は検定の関数を回して値を集める) |
| `result/`・`result_<構成>/` | 計算結果(`Log.txt`、`sfm_zone.csv`、受水セルのプローブ `probes/`。et は `evap.csv`、mosaic は `vz_zone.csv` も) |
| `Screen_<構成>.log` | 構成ごとの画面出力(判定 3・4・6・7・10・12 の停止と表示の確認が読む) |

## 関連文書

- [貯留関数法の区画流出](../../docs/users_guide/sfm.md) — タンク・遅れ時間・蒸発散・有効雨量の分離・雨の扱い・出口・基底流・同期・出力
- developer.md §106.3(実装)・§106.4(検証)・§106.6(遅れ時間)・§106.7(蒸発散)・§106.8(有効雨量の分離)・§172.8(reference の比較範囲)
- [test/vzzone](../vzzone/README.md) — 同じ格子と雨で、VZ 流出の区画・出口・雨の扱い・基底流を確かめる
- [examples/source_area](../../examples/source_area/README.md) — 実地形の山地流域で、タンクを側方流の計算・VZ 流出と比べる例題

## 参考文献

[^kimura1961]: 木村俊晃 (1961): 貯留関数法による洪水流出追跡法. 建設省土木研究所.(貯留関数法の原典。書誌はウェブ検索の結果による。本文は未照合。P = 0.6 が標準的に使われてきたことも二次文献による)
