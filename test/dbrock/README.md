# test/dbrock — 土石流による岩盤侵食(rock_kdb)の自己被覆・保存・交互計算

[English](en/README.md)

土石流のイベント計算(`f_debris = 1`)で、流れる混合体が岩盤を削る過程(岩盤下刻 `f_rockinc` の土石流の項
`rock_kdb`)を確かめる検定です。定常の混合体が流れる急勾配の水路で各セルの被覆の厚さを自己被覆の解析解と比べ、
閉じた箱の土石流で固体の保存と台帳を、出水 → 土石流 → 出水の交互計算と途中の save からの再開で累積下刻の継続を
確かめます。reference は持たず、解析解・保存則・バイト一致・停止の表示で判定します。仕組みは
[土砂・地形変化の章](../../docs/users_guide/geomorph.md#土石流による岩盤侵食rock_kdb)、式と出典は
[土砂輸送と斜面・長期地形過程の解説](../../docs/users_guide/sediment.md#流水による岩盤下刻f_rockinc)にあります。

自己被覆の解析解との相対差は最大 1.7e-15(許容 1e-9。τ_d = 677.2 Pa)で、±5 mm の 2 セル周期の凹凸の上でも
8.9e-16 です。凸の行は凹の行より 8 % 多く削れ、岩盤面の凹凸は減ります。閉じた箱では全固体の残差が 6.4e-14 m³、
可動層の固体と台帳の相対差が 2.0e-9(台帳の表示の 9 桁の丸め)です。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 水路の平面、行ごとの初期の被覆と侵食性倍率、db8 の凹凸、db2 の箱、db5 の連鎖](figs/setup.webp)

**図 1** 配置。(a) 水路の平面(北が左)。河床より 2 m 高い乾いた地盤に挟まれた幅 1 セルの水路(列 2)に、北端の
セル (2, 1) から清水と土砂を入れ、南辺は自由流出です。黄色は解析解と比べる行 11〜50 です。(b) 行ごとの初期の
被覆と (c) 侵食性倍率。被覆は 4 行周期、倍率は 9 行周期なので、判定する 40 行で組み合わせが変わります。倍率 0 の
行は削れません。(d) db8 の凹凸(行 18〜27 の拡大)。偶数の行が凸で、下流側の勾配は凸で 0.21、凹で 0.19 です。
(e) db2 の閉じた箱の縦断。崩壊域の土層を t = 1 s に流動化して流下させます。(f) db5 の交互計算の連鎖(上)と、
db2 の途中の save からの再開(下)。

| 項目 | 値 |
|---|---|
| 水路(db1・db3・db5・db8) | 3 × 60 セル、Δx = 1 m。列 2 の幅 1 セルの水路で、両側は河床より 2 m 高い乾いた地盤 |
| 河床勾配・粗度 | 南へ 0.2、n = 0.05 |
| 流入・流出 | 北端のセル (2, 1) の区間流入で清水 0.5 m³/s と土砂 h_s/h = 0.5(C = 1/3)。南辺は自由流出(`f_bc_s = 1`) |
| 混合体 | 交換なし(`f_dbed = 0`)、Manning 抵抗(`f_dbres = 0`)。約 60 s で定常(h = 0.155 m、h_s = 0.077 m、流速 3.26 m/s) |
| 土石流の項 | k_d = 1 × 10⁻³ m/s、τ_cd = 300 Pa、m_d = 1.5、H* = 0.05 m。db_cmin・db_vstop は既定(0.02・0.05 m/s) |
| 初期の被覆・倍率 | 被覆 sd = 0.02 (j mod 4) m(0〜0.06 m。`sd_db1.txt`)、倍率 f_r = 0.25 ((i + 4j) mod 9)(0〜2。`fr_db1.txt`) |
| 地形の更新 | db1・db3・db8 は dt_geomorph = 100 s(最初の更新は流れが定常になった後の t = 100 s、600 s までに 6 回)。db1_dtg は 200 s(3 回)。db2・db5 は毎ステップ |
| 箱(db2・db5_rt) | 10 × 40 セル(Δx = 1 m)、四周は壁。y < 25 m が勾配 0.4、その先は平坦。n = 0.03。被覆 0.02 m、崩壊域(行 3〜8)は土層 0.6 m で、0.5 m を t = 1 s に流動化(飽和度 1)。E-D は高橋型(`f_dbed = 1`)、クーロン + Manning(φ = 30°)、低速凝集。m_d は既定の 1 |
| 計算時間 | db1・db3・db8 は 600 s(dt = 0.05 s)、db2 は 20 s(dt = 0.02 s)、db5 の連鎖は 100 + 100 + 50 s |
| 判定に使う出力 | save の state.dat(h・z・sd・h_s。倍精度)と geomorph_rockinc.dat(累積下刻 Ri)、画面出力の台帳 |

構成は 16 です。DB7 の 5 構成は db1 を基に入力を誤らせたものです。

| 構成 | ファイル | 内容 | 判定の項目 |
|---|---|---|---|
| db1 | `param_db1.txt` | 水路の定常の混合体で土石流の項だけを効かせる。交換がないので生成物はその場に溜まり、z も流れも変わらない | DB1-1・DB1-3・DB1-4 |
| db1_dtg | `param_db1_dtg.txt` | db1 の更新間隔を 2 倍(200 s) | DB1-2 |
| db3_cmin | `param_db3_cmin.txt` | db_cmin = 0.5(C = 1/3 より大きい) | DB3 |
| db3_vstop | `param_db3_vstop.txt` | db_vstop = 10 m/s(定常の流速 3.26 m/s より大きい) | DB3 |
| db8 | `param_db8.txt` | db1 の水路・流れで裸岩・倍率 1 とし、行 11〜50 に ±5 mm の 2 セル周期の凹凸 | DB8-1・DB8-2 |
| db2 | `param_db2.txt` | 四周壁の箱の土石流(E-D あり)。被覆の薄い所で岩盤が削れ、生成物が可動層に入る | DB2-1〜DB2-4 |
| db5_rt1 → db5_rt2 | `param_db5_rt1.txt`・`param_db5_rt2.txt` | db2 を t = 10 s で保存し、`f_state_restore = 1` で再開して 20 s まで | DB5-0 |
| db5_f1 → db5_d → db5_f2 | `param_db5_f1.txt`・`param_db5_d.txt`・`param_db5_f2.txt` | 水路で出水 100 s(`f_fluvial` と流水の剥離。k_p = 1 × 10⁻⁴ m/s、τ_c = 100 Pa)→ 土石流 100 s(db1 と同じ流れ)→ 出水 50 s を `f_state_restore = 2` でつなぐ | DB5-1〜DB5-4 |
| db7_kp ほか 4 つ | `param_db7_*.txt` | 入力の誤り(判定の節の表) | DB7 |

## 理論

**駆動応力と低下速度。** 流れる混合体の準静的な駆動応力 $`\tau_d`$ が閾値を超えると、裸岩は超過応力のべきの速さで
削れます。被覆(可動層の厚さ $`H`$ = sd)は露出率 $`e^{-H/H_*}`$ で岩盤を守り、削った岩は同じ厚さの可動層になります。

```math
\tau_d = \rho_w\,(1 + sC)\,g_e\,h_t \tan\theta_f,\qquad
E_{d0} = f_r\,k_d \max\!\left(\frac{\tau_d}{\tau_{cd}} - 1,\ 0\right)^{m_d},\qquad
\frac{dR}{dt} = -E_{d0}\,e^{-H/H_*},\qquad \frac{dH}{dt} = E_{d0}\,e^{-H/H_*}
```

$`\theta_f`$ は流向の河床勾配で、流向の下流側の近傍との片側差分で求めます(developer.md §89.24)。有効重力は運動
方程式と同じ $`g_e = g/(1 + \lvert\nabla z\rvert^2)`$ で、$`\lvert\nabla z\rvert`$ はセルの地盤の勾配(軸ごとに両隣との差の
minmod。developer.md §91)です。働くのは濃い混合体($`C \ge`$ `db_cmin`)が流れている(流速 ≥ `db_vstop`)セルだけです。
準静的な応力の超過形は流動深と勾配の関数の侵食則[^mcguire23]と同じ種類で、形と係数の組み合わせは ENCflow 独自です。
観測で侵食を担う巨礫の前縁の衝突[^stock06]は、単層混合体では分けて表さず、係数に含めます。被覆を層厚の指数関数で
表す形は SPACE[^shobe17] と同じで、厚さ約 5 cm の堆積物が衝突から床を守るという観測[^mccoy13]が $`H_*`$ の目安です。
削った岩を同じ厚さの可動層にする 1:1 の換算は独自の簡略化です。

一様な水路では $`\lvert\nabla z\rvert = \tan\theta_f`$ = 0.2 なので、定常の流れ($`h_t`$ = 0.232 m、$`C`$ = 1/3)で

```math
\tau_d = 1000 \times \Bigl(1 + \frac{1.65}{3}\Bigr) \times \frac{9.8}{1 + 0.2^2} \times 0.232 \times 0.2 = 677\ \mathrm{Pa},
\qquad
E_{d0} = f_r \times 10^{-3} \times \Bigl(\frac{677}{300} - 1\Bigr)^{1.5} = 1.41 \times 10^{-3}\,f_r\ \mathrm{m/s}
```

です。

**自己被覆の解析解。** 交換のない定常流では $`E_{d0}`$ が時間によらないので、$`H`$ の式は $`e^{H/H_*}`$ について
線形になり、厳密に積分できます。時間積分は水理を更新の頭で固定した厳密解の伝播子なので、更新間隔によりません。

```math
\frac{d}{dt}\,e^{H/H_*} = \frac{E_{d0}}{H_*}
\quad\Longrightarrow\quad
e^{H/H_*} - e^{H_0/H_*} = \frac{E_{d0}\,T}{H_*},
\qquad
H^{n+1} = H^n + H_*\ln\!\left(1 + \frac{E_{d0}\,\Delta t_s}{H_*}\,e^{-H^n/H_*}\right)
```

$`T`$ = 600 s は地形の経過時間(100 s の更新 6 回)です。生成物は可動層に入るので $`z = R + H`$ は変わらず、累積
下刻 $`R_i`$ は $`H - H_0`$ に等しくなります。倍率 0 の行は $`E_{d0}`$ = 0 で削れません。

**凹凸の上の勾配。** db8 の地盤は $`z_j = z^{(1)}_j + \varepsilon(-1)^j`$($`\varepsilon`$ = 5 mm)です。流向の勾配は下流側の
片側差分なので、凸の行(偶数の $`j`$)で $`0.2 + 2\varepsilon/\Delta x`$ = 0.21、凹の行で 0.19 になり、地盤の勾配の
minmod は緩い側の差をとって全行で 0.19 です。凸の行は流れが浅くても $`\tau_d`$ が大きく、凸ほど削れて岩盤面の凹凸は
減ります。勾配を中央差分で求めると全行が 0.2 になり、浅い凸の行が削れ残って凹凸が育ちます(developer.md §89.23)。
どの行でも $`E_{d0}`$ は時間によらないので、各行で $`H_0`$ = 0 の解析解が成り立ちます。

**閉じた箱の保存。** 四周壁の箱では固体は出入りしません。岩盤侵食は $`z`$ を変えず、侵食・堆積は流れと河床の間で
固体を移すだけなので、全固体は不変です。可動層と流れの固体は、削った岩盤のかさ体積 $`V_d`$(台帳)の固体分だけ
増えます。岩盤面 $`R = z - \mathrm{sd}`$ は岩盤侵食の分だけ下がります。

```math
\sum h_s A + (1-\lambda)\sum (z - z_0) A = 0,\qquad
\sum h_s A + (1-\lambda)\sum (\mathrm{sd} - \mathrm{sd}_0) A = (1-\lambda)\,V_d,\qquad
(\mathrm{sd} - \mathrm{sd}_0) - (z - z_0) = R_i
```

**交互計算の継続。** `f_state_restore = 2` で段をつなぐと、累積下刻 $`R_i`$ も復元されて続きます。段ごとの増分の
総和 $`\sum \Delta R_i A`$ は、その段の台帳(出水は剥離、土石流は土石流の項の、削った岩盤のかさ体積)に等しくなります。
流れの土砂 $`h_s`$ を運ぶ過程のない出水の段に、土石流の後の save($`h_s > 0`$)を復元すると、初期化で $`h_s`$ を
その場の河床に堆積させます($`z`$ と sd を $`h_s/(1-\lambda)`$ 上げ、$`h_s`$ = 0。developer.md §89.20)。交換・掃流砂・
この堆積は $`z`$ と sd を同じだけ動かすので、段ごとに $`\Delta R + \Delta R_i = 0`$ です。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`\tau_d`$, $`\tau_{cd}`$ | 準静的な駆動応力、閾値(`rock_taucdb`) | Pa |
| $`\rho_w`$, $`s`$ | 水の密度(1000)、土砂の水中比重(`fluv_sgrav` = 1.65) | kg/m³, — |
| $`h`$, $`h_s`$, $`h_t`$ | 水深、流れの土砂の柱状量、混合流動深 $`h + h_s`$ | m |
| $`C`$ | 混合体積濃度 $`h_s/h_t`$ | — |
| $`g`$, $`g_e`$ | 重力加速度(9.8)、有効重力 | m/s² |
| $`\theta_f`$ | 流向の河床勾配の角 | — |
| $`E_{d0}`$ | 裸岩の低下速度 | m/s |
| $`f_r`$, $`k_d`$, $`m_d`$ | 侵食性倍率(`fn_rock`)、速度係数(`rock_kdb`)、べき指数(`rock_mdb`) | —, m/s, — |
| $`H`$ = sd, $`H_0`$, $`H_*`$ | 可動層(被覆)の厚さ、その初期値、被覆の長さ(`rock_hstar`) | m |
| $`R`$, $`R_i`$ | 岩盤面 $`z`$ − sd、累積下刻(`Ri`) | m |
| $`T`$, $`\Delta t_s`$ | 地形の経過時間、更新間隔 | s |
| $`\lambda`$, $`A`$ | 空隙率(`fluv_porosity` = 0.4)、セルの面積 | —, m² |
| $`V_d`$ | 台帳: 削った岩盤のかさ体積(終了時の画面出力) | m³ |
| $`\varepsilon`$ | db8 の凹凸の振幅(0.005) | m |

## 判定

`Run.sh` は `Check_dbrock.py`(DB1・DB3・DB2・DB5・DB8)を回し、DB5-0 を cmp、DB7 を停止の表示で確かめます。
reference とは比べません。$`E_{d0}`$ は `Check_dbrock.py` が save の $`h`$・$`h_s`$・$`z`$ から上の式で求め直します。

**DB1(db1・db1_dtg)。** 水路の行 11〜50 のうち倍率が 0 でない 35 行で、$`H`$ = sd(save_db1)と $`T`$ = 600 s について

```math
\text{(DB1-1)}\ \max_j\left\lvert\frac{e^{H_j/H_*} - e^{H_{0,j}/H_*}}{E_{d0,j}\,T/H_*} - 1\right\rvert < 10^{-9},
\qquad
\text{(DB1-2)}\ \max_j\frac{\lvert \mathrm{sd}_j^{\,\mathrm{dtg}} - \mathrm{sd}_j\rvert}{\mathrm{sd}_j} < 10^{-12}
```

(DB1-3)行 11〜50 の倍率 0 の行(5 行。1 行以上あること)で $`\max(\lvert R_i\rvert, \lvert \mathrm{sd} - \mathrm{sd}_0\rvert)`$ = 0 ちょうど。
(DB1-4)水路の全 60 行で $`\max\lvert z - z_0\rvert < 10^{-12}`$ m。

**DB3(db3_cmin・db3_vstop)。** 全セルで $`\max\lvert R_i\rvert`$ = 0 かつ $`\max\lvert \mathrm{sd} - \mathrm{sd}_0\rvert`$ = 0 ちょうど。

**DB2(db2)。** 箱の全 400 セルの和($`A`$ = 1 m²)と、画面出力の台帳 $`V_d`$ について

```math
\text{(DB2-1)}\ \Bigl\lvert \sum h_s A + (1-\lambda)\sum (z - z_0)A \Bigr\rvert < 10^{-10}\max\Bigl(1,\ \sum h_s A\Bigr),
\qquad
\text{(DB2-2)}\ \left\lvert \frac{\sum h_s A + (1-\lambda)\sum (\mathrm{sd} - \mathrm{sd}_0)A}{(1-\lambda)\,V_d} - 1\right\rvert < 10^{-7}
```

DB2-1 の左辺と右辺の単位は m³ です(`Check_dbrock.py` の表示は「tol 1e-10」ですが、判定は $`\max(1, \sum h_s A)`$ を掛けた
値で行い、この構成では 9.1e-10 m³ です)。
(DB2-3)$`\max\lvert(\mathrm{sd} - \mathrm{sd}_0) - (z - z_0) - R_i\rvert < 10^{-12}`$ m かつ $`\lvert\sum R_i A / V_d - 1\rvert < 10^{-7}`$。
(DB2-4)$`V_d > 10^{-3}`$ m³ かつ $`\max\lvert z - z_0\rvert > 10^{-3}`$ m(岩盤侵食と E-D が働いたこと)。

**DB5(db5_rt・db5_f1 → db5_d → db5_f2)。** (DB5-0)save_db5_rt と save_db2 の state.dat・geomorph_rockinc.dat が
バイト一致(cmp)。連鎖の段 $`k`$ = 1・2・3 の台帳を $`V_k`$(出水は plucked、土石流は eroded の表示)、段の終わりの save の
差を $`\Delta`$ として

```math
\text{(DB5-1)}\ \max_k\left\lvert\frac{\sum \Delta R_i A}{V_k} - 1\right\rvert < 10^{-7},
\qquad
\text{(DB5-2)}\ \left\lvert\frac{V_{\mathrm{dep}}}{\sum h_s A} - 1\right\rvert < 10^{-7},
\qquad
\text{(DB5-4)}\ \max\,\lvert \Delta R + \Delta R_i\rvert < 10^{-12}\ \mathrm{m}
```

DB5-1 は、2・3 段目の $`\Delta R_i`$ の最小が 0 以上、$`\min_k V_k > 10^{-3}`$ m³ も求めます。DB5-2 の $`V_{\mathrm{dep}}`$ は
3 段目の初期化の表示(deposited … m3 (solid))、$`\sum h_s A`$ は土石流の段の save の値で、$`\sum h_s A > 10^{-3}`$ m³ も
求めます。(DB5-3)3 段目の終わりの $`\max\lvert h_s\rvert`$ = 0 ちょうど。DB5-4 は 2・3 段目の全セルの値です。

**DB7(入力の誤り)。** 各構成が 0 でない終了コードで止まり、画面出力に次の表示があること(`grep -F`)。

| 構成 | 誤り | 期待する表示 |
|---|---|---|
| db7_kp | 土石流の構成に流水の剥離(`rock_kp = 1e-5`) | `f_rockinc uses only the debris-flow term` |
| db7_tauc | `rock_taucdb` を与えない | `requires rock_taucdb > 0` |
| db7_cmin | `db_cmin = 0` | `requires db_cmin in (0, C*)` |
| db7_nodb | `f_debris` のない掃流砂の構成で `rock_kdb` | `rock_kdb > 0 requires f_debris=1` |
| db7_none | 岩盤を削る過程(`f_fluvial`・`f_debris`)がない | `requires f_fluvial=1 (bed load carries the plucked rock) or f_debris=1` |

**DB8(db8)。** 行 11〜50 の 40 行で

```math
\text{(DB8-1)}\ \max_j\left\lvert\frac{e^{H_j/H_*} - 1}{E_{d0,j}\,T/H_*} - 1\right\rvert < 10^{-9},
\qquad
\text{(DB8-2)}\ \frac{\sum_{j=11}^{50} (-1)^j R_{i,j}}{\sum_{j=11}^{50} R_{i,j}} > 0
```

## 結果

![結果: 自己被覆の解析解との比較、凹凸の上の累積下刻、交互計算の累積下刻、箱の累積下刻の分布、判定の値と許容](figs/result.webp)

**図 2** 結果。(a) db1 の 600 s 後の被覆。灰色の棒が初期の被覆、横棒が解析解、点が計算です。「0」は倍率 0 の行です。
(b) db8 の凹凸の上の累積下刻。凸の行(偶数)が凹の行より削れます。(c) db5 の段ごとの累積下刻の縦断。(d) db2 の箱の
20 s の累積下刻の分布(北が左。破線の枠が崩壊域)。(e) 判定の値と許容の比(対数。1 を超えると不合格。DB2-1 の許容は
9.1e-10 m³)。

| 判定 | 値 | 許容 |
|---|---|---|
| DB1-1 解析解 | 1.67e-15(τ_d = 677.2 Pa、C = 1/3) | 1e-9 |
| DB1-2 更新間隔 | 1.92e-16 | 1e-12 |
| DB1-3 倍率 0 | 5 行で 0 | 0 |
| DB1-4 z 不変 | 3.55e-15 m | 1e-12 m |
| DB3 濃度・速度の門 | 2 構成とも Ri・sd の変化 0 | 0 |
| DB2-1 全固体 | −6.39e-14 m³ | 9.1e-10 m³ |
| DB2-2 可動層の固体 | 0.7467921795 m³ と (1 − λ) × 台帳 0.7467921780 m³(相対 2.0e-9) | 1e-7 |
| DB2-3 累積下刻 | 3.07e-14 m、ΣRi A / 台帳 − 1 = 1.99e-9 | 1e-12 m、1e-7 |
| DB2-4 活性 | 台帳 1.245 m³、max(z − z0) の絶対値 0.475 m | 1e-3 m³、1e-3 m を超える |
| DB5-0 再開 | state.dat・geomorph_rockinc.dat ともバイト一致 | バイト一致 |
| DB5-1 累積下刻の継続 | 2.88e-9(台帳 1.2034・3.0457・0.38155 m³)、増分の最小 0 | 1e-7、0 以上 |
| DB5-2 残留土砂の堆積 | 表示 4.651320300 m³、Σh_s A 4.651320305 m³(相対 1.0e-9) | 1e-7 |
| DB5-3 h_s = 0 | 0 | 0 |
| DB5-4 岩盤面 | 8.22e-14 m | 1e-12 m |
| DB7 入力の誤り | 5 構成とも期待する表示で停止 | — |
| DB8-1 解析解 | 8.88e-16(τ_d = 648.3〜710.5 Pa) | 1e-9 |
| DB8-2 凸部ほど削れる | +0.0385 | 0 を超える |

- **自己被覆(DB1)。** 定常の混合体は h = 0.155 m、h_s = 0.077 m で、倍率 1 の裸岩の低下速度は 1.41 × 10⁻³ m/s です
  (派生量)。600 s で被覆は 0〜18.1 cm になります。1 回の更新の被覆の増分は最大で H* の 1.89 倍(画面出力の max increment
  per update / H*。倍率 2・裸岩の行 24 の 1 回目)ですが、伝播子が厳密なので、更新間隔を 2 倍にしても sd の相対差は
  1.9e-16 です。判定の外の行 2〜10・51〜59 でも解析解との相対差は 1.2e-15 です(派生量)。行 1(流入)と行 60(流出)は
  判定しません。
- **門(DB3)。** 濃度・速度の門の外では、Ri と sd の変化が厳密に 0 です。
- **閉じた箱(DB2)。** 20 s で崩壊土砂が斜面を下り、400 セルのうち 240 セルで岩盤が削れます(派生量)。台帳は 1.245 m³、
  最大 Ri は 14.5 mm で、崩壊域のすぐ下流の行 9(列 5・6)にあります(派生量)。E-D による河床の変化は最大 0.47 m です。
  全固体の残差は丸め誤差の水準で、可動層の固体と台帳の相対差 2.0e-9 は台帳の表示(9 桁)の丸めの水準です。
- **再開(DB5-0)。** 10 s の save から再開した計算は通し計算とバイト一致し、前半と後半の台帳の和
  (0.963604632 + 0.281049001 m³)は通し計算の台帳 1.24465363 m³ に表示の桁まで一致します。
- **交互計算(DB5)。** 段ごとの台帳は出水 1.203 m³・土石流 3.046 m³・出水 0.382 m³ で、段ごとの累積下刻の最大は
  5.07 cm(行 6)・9.38 cm(行 24)・2.27 cm(行 6)です(派生量)。土石流の後の save は流れに 4.651 m³ の固体を持ち、
  3 段目の初期化でその場に堆積して、終わりの h_s は 0 です。2 つの出水の段は、薄い層の排出率 × 更新間隔が 0.5 を
  超える(0.549・0.563)という注意を表示します。出水の段の被覆の動きが更新間隔によるという注意で、DB5 の判定
  (台帳との一致と岩盤面の関係)には効きません。
- **凹凸(DB8)。** τ_d は凸の行で 695〜711 Pa、凹の行で 648〜651 Pa で、凸の行の平均の Ri は 15.0 cm、凹の行は 13.9 cm
  です(8.0 % 多い。派生量)。凸で τ_d が 695 Pa の行は、下流の行 51 に凹凸がない行 50 です。
- **判定の感度(Run.sh に入れていない計算。developer.md §89.24・§91)。** 流向の河床勾配を中央差分で求める実行ファイル
  では DB8-1 が 0.14、DB8-2 が −0.0050(凹の行ほど削れ、凹凸が育つ)で、どちらも不合格です。有効重力を流向の勾配から
  g cos²θ_f と求める実行ファイル(凸の行で g_e が 0.8 % 小さい)は、DB8-1 が 2.0e-2 で不合格です。
- **余裕。** 判定の値は許容の 9 % 以下です(最大は DB5-4 の 8.22e-14 m)。DB2-2・DB5-1・DB5-2 は画面出力の台帳
  (9 桁)と比べるので、1e-9 程度になります。

## 限界

- 侵食則(準静的な駆動応力の超過形)と係数の組み合わせは ENCflow 独自で、`rock_kdb`・`rock_taucdb` に文献の標準値は
  ありません。この検定は、実装が式どおりであること(`Check_dbrock.py` が同じ式で $`E_{d0}`$ を求め直す)と、時間積分の
  厳密さ・保存・継続を確かめるもので、侵食の速さが現地に合うことは確かめません。
- 解析解は一様な水路の定常流(全更新で $`E_{d0}`$ が一定)の場合だけです。非定常の土石流(db2)は保存と台帳の一致だけを
  見ており、侵食の分布や量を独立の解と比べてはいません。$`\tau_d`$ は計算の水理から求め直すので、定常の流動深の
  正しさは土石流の検定([test/debris](../debris/README.md))に任せます。
- 水路は最急勾配の向きに流れます。斜面を斜めに流れるセル($`\theta_f < \theta`$)の $`g_e`$ と $`\tau_d`$ は、この検定では
  確かめません(developer.md §91)。db8 の凹凸は流れの向き(j 方向)だけです。
- 巨礫の前縁に集中する衝突の侵食は、単層混合体では分けて表さず、係数に含めて校正します。
- DB1 の最初の 100 s(流れの定常化)は地形を更新しません。MPI の帯分割でのバイト一致は `Run_MPI.sh` が確かめます。
- 流水による岩盤下刻は [test/rockinc](../rockinc/README.md)、谷の縦断での 1 回の土石流の侵食と清水の出水との比較は
  例題 [examples/debris_bedrock](../../examples/debris_bedrock/README.md) で扱います。

## 実行

```bash
make
python3 make_init.py   # 入力の再生成(同梱。変更したときだけ)
./Run.sh               # 逐次。1 スレッドで約 1 分以下
./Run_MPI.sh 2         # MPI(Run.sh の後に。save_*_serial とバイト比較)
python3 Fig.py         # 図(figs/。英語版は python3 Fig.py en → en/figs/)
```

合否は `Check_dbrock.py`(DB1・DB2・DB3・DB5・DB8)と、`Run.sh` の中の cmp(DB5-0)と停止の表示の確かめ(DB7)が
判定し、reference とは比べません。`Run_MPI.sh` は同じ検定を MPI で回し、save の state.dat・geomorph_rockinc.dat を逐次の
`save_*_serial/` とバイト比較します。

| ファイル | 内容 |
|---|---|
| `make_init.py` | 水路・db8 の凹凸・箱の地形、初期の被覆・侵食性倍率・崩壊深の入力(定数は `param*.txt`・`Check_dbrock.py` と対で保守) |
| `param_*.txt` | 16 の構成(構成の表) |
| `Check_dbrock.py db1 / db3 / db2 LOG / db5 / db8` | 判定の本体(state.dat・geomorph_rockinc.dat を倍精度で読む。台帳は画面出力) |
| `Run.sh` / `Run_MPI.sh N` | 全構成の実行と判定。交互計算の各段の後の save を `save_db5_<段>/` に写し、全 save を `save_*_serial/` に複製する |
| `Screen_*.log` | 各構成の画面出力(台帳・停止の表示) |
| `save_*/` | 判定に使う state.dat・geomorph_rockinc.dat |
| `Fig.py` | 図 1・図 2(save の倍精度の値から描く) |

## 関連文書

- [土砂・地形変化の章](../../docs/users_guide/geomorph.md#土石流による岩盤侵食rock_kdb) — 土石流による岩盤侵食の使い方と
  パラメータ、出水との交互計算
- [土砂輸送と斜面・長期地形過程の解説](../../docs/users_guide/sediment.md#流水による岩盤下刻f_rockinc) — 式と出典
- [土石流・斜面崩壊・動く底層の解説](../../docs/users_guide/massflow.md) — 単層混合体・抵抗則・侵食・堆積則
- [中断と再開](../../docs/users_guide/restart.md) — `f_state_restore` = 1・2
- developer.md §89.18(決定事項)・§89.19(実装)・§89.20(交互計算の残留土砂)・§89.23・§89.24(2 セル周期の凹凸と
  片側差分)・§91(有効重力)
- [test/rockinc](../rockinc/README.md)・[test/debris](../debris/README.md)・[examples/debris_bedrock](../../examples/debris_bedrock/README.md)

## 参考文献

[^stock06]: Stock, J. D. and Dietrich, W. E. (2006): Erosion of steepland valleys by debris flows. *Geol. Soc. Am. Bull.*, 118(9/10), 1125–1148. doi:10.1130/B25902.1(慣性垂直応力 式 (5)・(11)、侵食則 式 (14)・(15)・(18))
[^mcguire23]: McGuire, L. A., McCoy, S. W., Marc, O., Struble, W. and Barnhart, K. R. (2023): Steady-state forms of channel profiles shaped by debris flow and fluvial processes. *Earth Surf. Dynam.*, 11(6), 1117–1143. doi:10.5194/esurf-11-1117-2023(要旨で確認: 流動深と勾配の関数の侵食則の族)
[^shobe17]: Shobe, C. M., Tucker, G. E. and Barnhart, K. R. (2017): The SPACE 1.0 model. *Geosci. Model Dev.*, 10, 4577–4604. doi:10.5194/gmd-10-4577-2017(被覆の指数形は Landlab のソースで確認)
[^mccoy13]: McCoy, S. W., Tucker, G. E., Kean, J. W. and Coe, J. A. (2013): Field measurement of basal forces generated by erosive debris flows. *J. Geophys. Res. Earth Surf.*, 118, 589–602. doi:10.1002/jgrf.20041(要旨で確認: 岩盤の床が観測期間に 36〜64 mm 低下。厚さ約 5 cm の堆積物が衝突から床を守る)
