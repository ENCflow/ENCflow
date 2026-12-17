# test/gwlateral — 地下水の側方流を線形化した Boussinesq 方程式の解と比べる

[English](en/README.md)

地下水の側方流(`&list_gwflow` の `f_gwlateral = 1`。非線形 Boussinesq 方程式)が、平坦な基盤の上の小さな起伏に
対して、線形化した拡散の式の解に従うことを確かめる検定です。中央の小山の広がり(2 次モーメントが $`4D`$ で伸びる)と、
細長い帯のコサイン形の起伏の減衰率を比べ、4 構成とも理論との差は 0.05 % 以内です。式は
[地下水モデルの解説 §4](../../docs/users_guide/gwflow_models.md#4-側方流動f_gwlateral--1)、パラメータは
[地下水の章](../../docs/users_guide/gwflow.md#側方流動f_gwlateral1list_gwflow_lateral)にあります。

構成 2 は塞がれた斜めの配分の振り替えを切り(`f_gw_opening = 0`)、壁際の列の通水能の欠けで減衰が内部の理論の
0.888 倍に遅れることを、欠けを含む離散の予測と比べます。構成 3・4 は既定の振り替え(`f_gw_opening = 1`)で、3 列と
1 列の帯の減衰率が内部の理論に戻ることを確かめます。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 構成 1 の平面と断面、帯の平面と初期の起伏、8 方向のエッジ](figs/setup.webp)

**図 1** 配置。(a) 構成 1 の平面。121 m 四方の中央に地下貯留の小山(σ = 4 m)を置き、四周は無流束の壁です。
破線の円は 1800 s の小山の広がり(σ = 14 m)です。(b) 構成 1 の中央の断面。平坦な不透水の基盤の上に飽和帯厚 1 m の
地下水があり、小山は地下水面の 2 cm の盛り上がりです(25 倍に誇張)。(c) 構成 2〜4 の帯の平面(3 × 40 と 1 × 40)。
(d) 帯の初期の起伏(北端 +4 mm、南端 −4 mm のコサイン形)。(e) 8 方向のエッジ。壁際の列では外へ向かう斜めが、
1 列の帯では斜めがすべて塞がれます。

| 項目 | 値 |
|---|---|
| 領域・格子 | 構成 1: 121 × 121 セル。構成 2・3: 3 × 40 セル。構成 4: 1 × 40 セル。Δx = Δy = 1 m |
| 地形 | 平坦(z = 0)。土層厚 sd0 = 2 m の底が平坦な不透水の基盤 |
| 境界 | 四周が無流束の壁(領域の縁) |
| 地下水 | 比湧水量 sy0 = 0.2、側方の透水係数 `gw_ksh_mmh = 36000`(K_sh = 0.01 m/s) |
| 初期の地下貯留 | 構成 1: hg = H0 + A exp(−r²/(2σ²))。構成 2〜4: hg = H0 + A cos(π s/L)。H0 = 0.2 m(飽和帯厚 1 m)、A = 4 mm、σ = 4 m、L = 40 m、s は北端からの距離 |
| 初期値の作り方 | 同じ形の初期水深を、浸透能の非常に大きい Green-Ampt(`gw_ksv_mmh = 3.6e6`、`gw_psif = 0`)で最初のステップに全量浸透させる |
| 時間刻み | 構成 1: dt = 0.5 s。構成 2〜4: 0.25 s。地下水も毎ステップ(`dt_gwflow = 0`) |
| 計算時間・出力 | 構成 1: 1800 s、地下貯留の分布(bil。float32)を 300 s ごと。構成 2〜4: 3600 s、600 s ごと |

| 構成 | パラメータ → 結果 | 領域 | `f_gw_opening` | 比べる量 | 判定の項目 |
|---|---|---|---|---|---|
| 1 | `param.txt` → result | 121 × 121 | 1(既定) | 小山の 2 次モーメントの伸び | 1・2 |
| 2 | `param_strip.txt` → result_strip | 3 × 40 | 0(振り替えなし) | 減衰率と、壁際の欠けを含む予測 | 1・3 |
| 3 | `param_strip_open.txt` → result_strip_open | 3 × 40 | 1 | 減衰率と内部の理論 | 1・3 |
| 4 | `param_line_open.txt` → result_line_open | 1 × 40 | 1 | 減衰率と内部の理論 | 1・3 |

帯を南北(j 方向)に置くのは、MPI の帯分割を起伏の方向に入れるためです。

## 理論

**非線形 Boussinesq 方程式。** 側方流は、飽和帯の Darcy 流を全水頭 $`H`$ の 8 近傍差分で解きます[^boussinesq04]。

```math
h_{gw} = \frac{h_g}{s_y},
\qquad
H = (z - s_d) + h_{gw},
\qquad
q_k = K_{sh}\,h_e\,\frac{H_c - H_n}{\Delta s_k}\,L_k
```

$`h_e`$ は界面の飽和帯厚で、両セルの平均を上流側(水頭の高い側)の厚さで頭打ちにします。平坦な基盤で起伏
$`\eta = h_g - H_0`$ が小さいとき、$`h_e`$ を飽和帯厚 $`\bar h = H_0/s_y`$ で置き換えると拡散の式になります。

```math
\frac{\partial \eta}{\partial t} = D\,\nabla^2 \eta,
\qquad
D = \frac{K_{sh}\,\bar h}{s_y} = \frac{0.01 \times 1}{0.2} = 0.05\ \mathrm{m^2/s}
```

**小山の広がり(構成 1)。** 無流束の領域では、拡散の式の 2 次モーメントは初期の形によらず一定の速さで伸びます。
2 回の部分積分で $`\int r^2 \nabla^2\eta\,dA = 4 \int \eta\,dA`$(2 次元)となるからです。ガウス形の小山は形を保って広がります。

```math
\langle r^2 \rangle = \frac{\int r^2\,\eta\,dA}{\int \eta\,dA},
\qquad
\frac{d\langle r^2 \rangle}{dt} = 4D,
\qquad
\eta(r, t) = A\,\frac{\sigma_0^2}{\sigma^2}\exp\left(-\frac{r^2}{2\sigma^2}\right),
\quad
\sigma^2 = \sigma_0^2 + 2Dt
```

入力では $`\langle r^2\rangle = 2\sigma_0^2 = 32`$ m² です。1800 s で σ = 14 m になり、中心から 60 m の縁にはほとんど届きません。

**8 方向の離散演算子。** 通過幅 $`L_k`$ と距離 $`\Delta s_k`$ は ENC 本体と同じ 8 方向の配分です[^tada26]。
$`d`$ は `gw_diagratio`(既定 1/3)です。

```math
L_{\mathrm{axis}} = (1 - d)\,\Delta,\ \ \Delta s_{\mathrm{axis}} = \Delta,
\qquad
L_{\mathrm{diag}} = \frac{d}{2}\sqrt2\,\Delta,\ \ \Delta s_{\mathrm{diag}} = \sqrt2\,\Delta
```

内部では $`\sum_k (L_k/\Delta s_k)\,\lvert\boldsymbol\delta_k\rvert^2/\Delta^2 = 4(1-d) + 4 \cdot (d/2) \cdot 2 = 4`$
($`\boldsymbol\delta_k`$ は隣のセルへの変位)が $`d`$ によらず成り立ちます。離散の演算子でも、縁に届くまでは
$`d\langle r^2\rangle/dt = 4D`$ が厳密に成り立ちます。

**帯の起伏の減衰(構成 2〜4)。** 四周が無流束の帯では、南北方向の $`\cos(ks)`$ が固有関数で、振幅が指数で減衰します。

```math
\eta = A\,e^{-\lambda t}\cos(k s),
\qquad
k = \frac{\pi}{L},
\qquad
\lambda = D\,k^2 = 3.084 \times 10^{-4}\ \mathrm{s^{-1}}
```

**壁際の通水能の欠け(構成 2)。** 南北方向の係数は、内部のセルでは軸 2 本と斜め 4 本の和
$`2(1-d) + 4 \cdot d/2 = 2`$ です。壁際の列では外へ向かう斜め 2 本がないので $`2 - d`$(内部の $`1 - d/2 = 0.833`$ 倍)、
両側が壁の 1 列の帯では $`2(1-d)`$($`1 - d = 0.667`$ 倍)になります。帯の減衰率は列の平均で予測します。

```math
\lambda_{\mathrm{pred}} = D\,k^2\,f_{\mathrm{wall}},
\qquad
f_{\mathrm{wall}} = \frac{2\,(1 - d/2) + (n_x - 2)}{n_x} = \frac{3 - d}{3} = 0.8889
\quad (n_x = 3)
```

**振り替え(構成 3・4)。** `f_gw_opening = 1` は、塞がれた斜めの通過幅を、同じ界面を横切る軸のエッジに足します。
$`n_b`$ はエッジ両端のセルで塞がれた斜めの本数の平均(0〜2)です。

```math
L_{\mathrm{axis}}' = \left(1 - d + n_b\,\frac{d}{2}\right)\Delta
```

壁際の列では $`n_b = 1`$ で係数が $`2(1 - d + d/2) + d = 2`$ に、1 列の帯では $`n_b = 2`$ で軸のエッジの通過幅が
セル幅いっぱい($`\Delta`$)になり、どちらも $`f_{\mathrm{wall}} = 1`$ に戻ります。この振り替えの規則は ENCflow 独自のものです
([地下水モデルの解説 §4](../../docs/users_guide/gwflow_models.md#4-側方流動f_gwlateral--1))。

**格子上の固有値。** 離散の帯では $`\cos(ks)`$ が厳密な固有ベクトルで、減衰率は $`D k^2`$ より相対 $`k^2\Delta^2/12`$ = 0.051 % 小さくなります。
判定はこの差を含めずに $`D k^2`$ と比べます。

```math
\lambda_{\mathrm{grid}} = D\,\frac{2\,(1 - \cos k\Delta)}{\Delta^2} = D\,k^2 \times 0.99949
```

| 記号 | 意味 | 単位 |
|---|---|---|
| $`h_g`$ | 地下貯留(水の高さに換算した量) | m |
| $`h_{gw}`$, $`\bar h`$ | 飽和帯厚と、その背景の値(1) | m |
| $`H_0`$, $`A`$ | 地下貯留の背景(0.2)と起伏の振幅(0.004) | m |
| $`\eta`$ | 地下貯留の起伏 $`h_g - H_0`$ | m |
| $`H`$ | 全水頭 | m |
| $`z`$, $`s_d`$ | 地表の標高(0)と土層厚(2) | m |
| $`s_y`$ | 比湧水量(0.2) | — |
| $`K_{sh}`$ | 側方の飽和透水係数(0.01) | m/s |
| $`D`$ | 線形化した拡散係数(0.05) | m²/s |
| $`q_k`$, $`L_k`$, $`\Delta s_k`$ | エッジ $`k`$ の流量・通過幅・距離 | m³/s, m, m |
| $`d`$ | 斜めのエッジへ配る割合(`gw_diagratio` = 1/3) | — |
| $`\sigma_0`$, $`\sigma`$ | 小山の初期の幅(4)と時刻 $`t`$ の幅 | m |
| $`k`$, $`L`$ | 起伏の波数 $`\pi/L`$ と帯の長さ(40) | 1/m, m |
| $`\lambda`$ | 起伏の減衰率 | 1/s |
| $`f_{\mathrm{wall}}`$ | 帯の南北方向の通水能の、内部に対する比 | — |
| $`n_x`$, $`n_b`$ | 帯の列数と、塞がれた斜めの本数の平均 | — |
| $`\Delta`$ | セルの辺の長さ(1) | m |

## 判定

`Check_gwlateral.py` は、各構成の Log.txt と分布出力 Hg*.bil(float32)を読みます。起伏は
$`\eta_{ij} = h_{g,ij} - \tilde H_0`$ で、$`\tilde H_0`$ は 0.2 の float32 の表現です。

**1. 初期の水が最初のステップで全量浸透し、地下貯留が保存される**(全構成)。$`S_{\mathrm{surf}}`$・
$`S_{\mathrm{grnd}}`$ は Log.txt の地表水と地下貯留の領域平均、$`t_n`$ は 2 行目以降の記録の時刻です。

```math
\max_{n \ge 1} \left\lvert S_{\mathrm{grnd}}(t_n) - S_0 \right\rvert < 10^{-13}\ \mathrm{m},
\qquad
\max_{n \ge 1} S_{\mathrm{surf}}(t_n) = 0,
\qquad
S_0 = S_{\mathrm{surf}}(0) + S_{\mathrm{grnd}}(0)
```

**2. 小山の 2 次モーメントが 4D で伸びる**(構成 1)。300〜1800 s の 6 フレームの $`\langle r^2\rangle`$ を最小二乗の
直線 $`\hat r^2(t)`$ で当て、傾き $`s`$ と直線からのずれを見ます。$`r`$ はセル中心と領域の中央の距離です。

```math
\left\lvert\frac{s}{4D} - 1\right\rvert \le 0.005,
\qquad
\max_n \left\lvert\langle r^2\rangle_n - \hat r^2(t_n)\right\rvert \le 10^{-3}\left(\langle r^2\rangle_{1800} - \langle r^2\rangle_{300}\right)
```

**3. 帯の起伏が予測の率で指数減衰する**(構成 2〜4)。振幅 $`a(t)`$ は起伏を $`\cos(\pi(j - 1/2)/n_y)`$ に射影した値です。
減衰率 $`\lambda`$ は最初(600 s)と最後(3600 s)のフレームから求め、$`f_{\mathrm{wall}}`$ は構成 2 で 0.8889、構成 3・4 で 1 です。
$`\lambda_n`$ は隣り合うフレームの間の減衰率です。

```math
a(t) = \frac{2}{n_x n_y}\sum_{i,j}\eta_{ij}\cos\frac{\pi (j - 1/2)}{n_y},
\qquad
\lambda = \frac{\ln\left(a_{600}/a_{3600}\right)}{3000\ \mathrm{s}},
\qquad
\left\lvert\frac{\lambda}{D\,k^2 f_{\mathrm{wall}}} - 1\right\rvert \le 0.005,
\qquad
\frac{\max_n \lambda_n - \min_n \lambda_n}{\lambda} \le 0.005
```

reference との比較(回帰)はしません。

## 結果

![結果: 2 次モーメントの伸び、起伏の分布、帯の減衰、判定の比](figs/result.webp)

**図 2** (a) 構成 1 の 2 次モーメント。破線は入力の $`\langle r^2\rangle`$ = 32 m² から $`4D`$ で伸びる理論、灰色の楔は
傾きの許容 ±0.5 % です。(b) 構成 1 の全セルの起伏を中心からの距離で並べたものと、連続の解。(c) 構成 2〜4 の振幅の
減衰(対数)。実線は内部の理論 $`D k^2`$、破線は壁際の欠けを含む予測です。(d) 判定の比と許容(灰色の帯)。白抜きの
丸は格子上の固有値との比(参考)です。

| 構成 | 判定の量 | 計算 | 理論・予測 | 比 | 判定 |
|---|---|---:|---:|---:|---|
| 1 | 2 次モーメントの傾き(300〜1800 s) | 0.200007 m²/s | 4D = 0.2 m²/s | 1.00004 | 合格 |
| 1 | 直線からのずれ | 0.0327 m² | 許容 0.300 m² | — | 合格 |
| 2 | 減衰率 λ | 2.74015e-4 1/s | D k² × 0.8889 = 2.74156e-4 | 0.99949 | 合格 |
| 3 | 減衰率 λ | 3.08273e-4 1/s | D k² = 3.08425e-4 | 0.99951 | 合格 |
| 4 | 減衰率 λ | 3.08272e-4 1/s | D k² = 3.08425e-4 | 0.99950 | 合格 |

- どの構成も、地表水は最初のステップで消え、地下貯留 $`S_{\mathrm{grnd}}`$ は全時刻で Log の全桁が初期値のまま
  (構成 1 は 0.20002746560068 m、構成 2〜4 は 0.2 m)です。帯の区間ごとの減衰率の幅は 1.1e-5〜1.8e-5 で、指数減衰です。
- 構成 2 の減衰率は内部の理論の 0.888 倍で、壁際の欠けを含む予測に 0.05 % で合います。振り替えなしの欠けは
  帯の幅で変わり、予測は 1 列の帯で 0.667 倍、40 列の帯で 0.992 倍です。
- 構成 3・4 では振り替えで減衰率が $`D k^2`$ に戻ります。振り替えなしなら 0.667 倍になる 1 列の帯でも同じです。
- 構成 2〜4 に残る 0.05 % の差は格子上の固有値(0.99949 倍)で説明でき、固有値との比は 1.000001〜1.000021 です(図 2 (d))。
- 構成 1 の傾きが 4D に 4e-5 で合うのは、2 つの効果の打ち消し合いです。同じ流束の式を倍精度で解いた独立の離散モデル
  (Run.sh に入れていない見積もり。中心の起伏が計算と 5 桁で一致する)の傾きは 4D × 1.0007 です。
  - 非線形(界面の飽和帯厚が起伏とともに変わる)の効果が +0.07 % あります。
  - 判定の読み方(float32 の出力から $`\tilde H_0`$ を引く)は、起伏が丸めの刻みより大きいセルで約 −3e-9 m の偏りを作り、
    $`r^2`$ の重みで傾きを −0.06 % 下げます。どちらも許容 0.5 % の 7 分の 1 以下です。
- 都合の悪い点: 時刻 0 より後の $`\langle r^2\rangle`$ は、理論の直線より 1.95〜2.01 m² 大きくなります(図 2 (a) の注)。
  - 最初のステップでは地表流の計算が地下水より先に動くので、浸透する前の初期水深(0.2 m)が 1 回だけ浅水流で広がります。
    静止から 1 ステップの広がりの見積もりは $`4 g h \Delta t^2`$ = 1.96 m² です。
  - 中心の起伏は、300 s で連続の解の 0.980 倍、1800 s で 0.995 倍です(図 2 (b))。判定は傾きだけを見るので、このずれは
    判定に入りません。

## 限界

- 平坦な基盤の上の小さな起伏(振幅は背景の 2 %)の線形の範囲だけを確かめます。起伏が大きく非線形が効く流れ、勾配の
  ある基盤、飽和して湧き出す流れは対象外です(斜面の飽和と定常の地下水位は [test/gwtani](../gwtani/README.md)、
  涵養による盛り上がりは [test/gwmound](../gwmound/README.md))。
- 初期の地下貯留は地表の水を浸透させて作るので、最初のステップの地表流の広がりが入ります(結果の最後の項目)。
  2 次モーメントの傾きはこれに鈍く、起伏の分布の形(図 2 (b))は判定しません。
- 帯は格子の軸の向きだけです。斜め向きの帯と、領域外のマスク・海セルによる塞がりは、この検定では通りません
  (同じ規則で塞がりを数えます)。
- 層 2 の側方流と淡塩 2 層の地下の塩水 zone は同じ通過幅を使いますが、ここでは回しません(層 2 だけの側方流は
  test/gwtani の構成 5)。
- 鉛直の浸透(Green-Ampt)は初期値を作るためだけに使い、雨や涵養は与えません。

## 実行

```
make
./Run.sh            # 逐次(4 本で約 1 分以下)
./Run_MPI.sh 2      # MPI(N ランク。既定 2。構成 2〜4 は 40 行なので N ≤ 20)
python3 Fig.py      # 図 1・図 2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference は持たず、合否は `Check_gwlateral.py` の検定で決まります(Run.sh の終了コード)。`Run_MPI.sh` は同じ検定に
加え、同じバイナリの np = 1 と分布出力(Hg*.bil)・Log.txt(Runge 列を除く)をバイト比較します。毎 push の CI で
逐次と MPI(np = 2)を回します。

| ファイル | 内容 |
|---|---|
| `make_init.py` | 初期水深の分布(data_gwlateral/h_gauss.txt・h_strip.txt・h_line.txt)を書く。Run.sh・Run_MPI.sh が頭で呼ぶ |
| `param.txt`・`param_strip.txt`・`param_strip_open.txt`・`param_line_open.txt` | 構成 1〜4 のパラメータ |
| `Run.sh`・`Run_MPI.sh` | 入力の生成、4 本の実行、検定 |
| `Check_gwlateral.py` | 判定(項目 1〜3) |
| `Fig.py` | 図 1・図 2(判定と同じ関数で 2 次モーメントと振幅を計算する) |
| `result/`・`result_strip/`・`result_strip_open/`・`result_line_open/` | 計算結果(Log.txt、Hg*.bil、FILENUMBER.csv) |

## 関連文書

- [地下水モデルの解説 §4](../../docs/users_guide/gwflow_models.md#4-側方流動f_gwlateral--1) — 側方流の式、安定条件、
  壁沿いの通水能と振り替え
- [地下水の章](../../docs/users_guide/gwflow.md#側方流動f_gwlateral1list_gwflow_lateral) — `f_gwlateral`、`gw_ksh_mmh`、
  `gw_diagratio`、`f_gw_opening`
- [斜めの配分比 d の決め方](../../docs/users_guide/diagratio.md) — 側方流の d = 1/3 の理由
- developer.md §16.1(側方流動の設計)・§16.6(この検定、壁沿いの通水能の欠け、振り替えの実装)・§98(地下水の層が
  共有する通過幅)
- [test/gwtani](../gwtani/README.md)・[test/gwmound](../gwmound/README.md)・[test/uniflow](../uniflow/README.md)(浅水流の振り替え)

## 参考文献

[^boussinesq04]: Boussinesq, J. (1904): Recherches théoriques sur l'écoulement des nappes d'eau infiltrées dans le sol et sur le débit des sources. *J. Math. Pures Appl.*, 10, 5–78.
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052.(ENC 格子の原論文: 八近傍連結コロケート格子と通過幅の配分)
