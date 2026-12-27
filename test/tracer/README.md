# test/tracer — スカラー輸送の数値拡散(1 次風上と MUSCL)

[English](en/README.md)

一様流の直線水路で、地表のスカラー(ここでは水質の物質)を運ぶ計算の数値拡散を測り、1 次風上の修正方程式の理論値
(縦断 $`D = u\Delta x(1 - Cr)/2`$、横断 $`D_y = 0.293\,u\Delta y`$)と比べる検定です。既定のリンクごとの MUSCL
(`f_scalar_scheme = 3`)がそれをどこまで減らすかと、既定の、運ぶ流量の組み替え(`f_scalar_flux = 1`)で横断の拡散がなくなることも
確かめます。組み替えは、測りたい横断の拡散を消すので、それを確かめる 1 構成のほかは、組み替えずに計算します(`f_scalar_flux = 0`)。しくみは[移流項のスキーム](../../docs/users_guide/advection.md#7-スカラー輸送の移流スキームf_scalar_scheme)
§7 と[斜めのエッジによる数値拡散](../../docs/users_guide/diagonal_diffusion.md#scalar-mechanism) §2.2 にあります。

1 次風上の縦断の拡散係数は理論値の 1.03〜1.07 倍、横断は 0.93 倍です(格子幅 20 m の 90 分だけは、前線の一部が出口から
出て 0.89 倍)。MUSCL は縦断を 1 次風上の 0.07〜0.20 倍、横断を 0.07 倍に減らし、濃度は 0〜100 mg/L の外に出ません。流量の
組み替えを足すと、横断は 0 になり、点源のプルームは源の行から出ません。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 構成 A・B の水路、前線の広がりの測り方、受け手へ入る割合](figs/setup.webp)

**図 1** 配置。(a) 構成 A。濃度 100 mg/L の水で満たした南北の水路に、北の端から清水を流し、清水の前線が流れ下りながら
なまる幅を測ります。(b) 構成 B。清水の流れる幅 610 m の水路の点源から、定常のプルームが横へ広がる速さを測ります
(破線の枠が測る列)。(c) 前線の広がりの測り方。横断平均の濃度の増分 $`w`$ の分散が $`\sigma^2`$ です。(d) 1 次風上で、
受け手のセルが上流の 3 つのセルから受け取る流量の割合。

| 項目 | 値 |
|---|---|
| 水路 | 勾配 9e-4、粗度 n = 0.03 の直線水路(`make_init.py`)。単位幅流量 1 m²/s で、等流の水深 1 m・流速 1 m/s |
| 構成 A | 南北の水路 3 列 × 600 行(Δx = Δy = 10 m)と 3 列 × 300 行(20 m)。長さ 6000 m |
| 構成 A の境界・初期 | 北の辺の 3 セルから清水の区間流入 30 m³/s(20 m は 60 m³/s)。南の辺は自由流出、東西は壁。初期は水深 1 m、濃度 100 mg/L |
| 構成 B | 東西の水路 600 列 × 61 行(Δx = Δy = 10 m)。長さ 6000 m、幅 610 m |
| 構成 B の境界・初期 | 西の辺の 61 セルから清水 610 m³/s。東の辺は自由流出、南北は壁。初期は水深 1 m、濃度 0。点源はセル (50, 31) に 10 g/s |
| 流れの移流項 | スキーム 1(`f_advection_scheme = 1`。下の注) |
| 物理の混合・減衰 | なし(水質の既定) |
| 計算時間・出力 | 構成 A は 90 分、濃度の分布を 10 分ごと。構成 B は 120 分、最後に 1 回 |

構成は 9 つです。`f_scalar_scheme` はスカラーの面の値の取り方です(1: 1 次風上、3: リンクごとの MUSCL)。最後の構成だけ、運ぶ流量を
隣の列と混ざらないように組み替えます(`f_scalar_flux = 1`。既定の計算)。ほかの 8 構成は、斜めのエッジの配分による横断の拡散を測るために、
組み替えません(`f_scalar_flux = 0`)。

| 構成 | param | Δx = Δy | dt | `f_scalar_scheme` | 判定の項目 |
|---|---|---|---|---|---|
| A・Δ 10 m・dt 1 s | `param.txt`(回帰) | 10 m | 1 s | 1 | 1・2 |
| A・Δ 10 m・dt 2 s | `param_a10dt2.txt` | 10 m | 2 s | 1 | 2 |
| A・Δ 20 m・dt 2 s | `param_a20.txt` | 20 m | 2 s | 1 | 2 |
| B | `param_b.txt` | 10 m | 1 s | 1 | 3 |
| 上の 4 つの MUSCL | `param_m.txt`・`param_a10dt2_m.txt`・`param_a20_m.txt`・`param_b_m.txt` | 同じ | 同じ | 3 | 4・5・6 |
| B の MUSCL + 流量の組み替え | `param_b_mf.txt` | 10 m | 1 s | 3 | 7 |

流れの移流項をスキーム 1(セル中心の勾配)にしているのは、区間流入と運動量保存形の移流(スキーム 2・3)の組み合わせで
直線の水路に起きる流量の振動([handoff 00a](../../docs/handoff/00a.md))を避けて、流れを一様に保つためです。スカラーの
スキームとは独立です。

## 理論

**縦断: 1 次風上の修正方程式。** 濃度 $`C`$ を流速 $`u`$ で運ぶ移流の式を、1 次風上・前進オイラーで解くと、
テイラー展開で残る主要な誤差は拡散の項になります(修正方程式[^warming74])。

```math
\frac{\partial C}{\partial t} + u\,\frac{\partial C}{\partial x} = D\,\frac{\partial^2 C}{\partial x^2} + \cdots,
\qquad
D = \frac{u\,\Delta x}{2}\,(1 - Cr),
\qquad
Cr = \frac{u\,\Delta t}{\Delta x}
```

浅水流の時間刻みは重力波のクーラン条件で決まるので、スカラーの $`Cr`$ は 0.1〜0.2 程度で、$`D`$ は実質的に格子幅に比例します。
清水の前線(階段)は拡散の式の解の形でなまり、横断平均の濃度の増分 $`w = \partial f/\partial x`$ は分散 $`2Dt`$ の
正規分布になります。

```math
f = \frac{C}{C_0} = \frac{1}{2}\,\mathrm{erfc}\!\left(-\frac{x - ut}{\sqrt{4Dt}}\right),
\qquad
\sigma^2 = 2Dt
\quad\Longrightarrow\quad
D = \frac{\sigma^2}{2t}
```

**横断: 斜めのエッジの配分。** ENC 格子はセルの各辺を 3 つに分け、中央の $`1 - p_d`$ を軸のエッジに、両端の $`p_d/2`$ ずつを
斜めのエッジに配ります[^tada26]。$`x`$ 方向の一様流でも、受け手のセル $`j`$ は真上流から 0.414、斜め上流の 2 セルから
0.293 ずつの流量を受け取るので(図 1 (d))、横断方向の 3 点の平均になります
([斜めのエッジによる数値拡散](../../docs/users_guide/diagonal_diffusion.md#scalar-mechanism) §2.2)。

```math
\frac{\partial C_j}{\partial t} = \frac{u}{\Delta y}\,\frac{p_d}{2}\,(C_{j+1} - 2C_j + C_{j-1})
\approx D_y\,\frac{\partial^2 C}{\partial y^2},
\qquad
D_y = \frac{p_d}{2}\,u\,\Delta y \approx 0.293\,u\,\Delta y
```

既定の $`p_d = 2/(2 + \sqrt2)`$ では、$`D_y`$ は縦断の $`D`$ の 0.65 倍です($`Cr`$ = 0.1)。点源の定常プルームでは、横断分散が
流下距離 $`x`$ に比例して増えます。

```math
\sigma_y^2(x) = \sigma_{y0}^2 + \frac{2D_y}{u}\,x
\quad\Longrightarrow\quad
D_y = \frac{u}{2}\,\frac{d\sigma_y^2}{dx}
```

**リンクごとの MUSCL。** 各リンクの向きに沿って、風上 $`c_{up}`$・風下 $`c_{dn}`$・さらに風上 $`c_{uu}`$ の 3 点から、van Leer の
限定器[^vanleer79]で面の値を作ります。斜めのリンクでも斜めの向きに沿って作るので、横断に線形な濃度では受け手が受け取る値の
重み付き和が中央の値に一致し、横断の拡散の主要項が消えます。極値(前線の両端、プルームの中心)では限定器が 1 次風上に
戻るので、そこに拡散が残ります。この配置は ENCflow 独自のものです(developer.md §78)。

```math
c_{face} = c_{up} + \tfrac12\,\psi(r)\,(c_{dn} - c_{up}),
\qquad
r = \frac{c_{up} - c_{uu}}{c_{dn} - c_{up}},
\qquad
\psi(r) = \frac{r + |r|}{1 + |r|}
```

**運ぶ流量の組み替え。** 上の横断の拡散は、面の値の取り方ではなく、流量の一部を斜めのエッジに配ることから出ます。`f_scalar_flux = 1`(既定)は、
どのセルの水の収支も変えずに、スカラーを運ぶ流量だけを配り直します。格子に沿う一様流では、すべてが軸のエッジに移るので、
$`D_y`$ = 0 です。斜めの流れでの理論値と検定は [test/scalarflux](../scalarflux/README.md) にあります。

**物理の分散との比較。** この水路の摩擦速度は $`u_* = \sqrt{ghS}`$ = 0.094 m/s です。開水路の縦断分散係数
$`5.93\,h u_*`$[^elder59] は 0.56 m²/s、横断の混合係数 $`0.15\,h u_*`$[^fischer79] は 0.014 m²/s で、1 次風上の数値拡散
(4.5 m²/s・2.9 m²/s)はこれらの 8 倍・200 倍です。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`C`$, $`C_0`$ | 濃度と、構成 A の初期濃度(100) | mg/L |
| $`f`$, $`w`$ | 横断平均の $`C/C_0`$ と、その流下方向の増分 | — |
| $`u`$, $`h`$ | 流速と水深(1 と 1) | m/s, m |
| $`\Delta x`$, $`\Delta y`$, $`\Delta t`$ | 格子幅と時間刻み | m, s |
| $`Cr`$ | クーラン数 | — |
| $`D`$, $`D_y`$ | 縦断・横断の拡散係数 | m²/s |
| $`\sigma^2`$, $`\sigma_y^2`$ | 前線の広がりと、プルームの横断分散 | m² |
| $`p_d`$ | 辺のうち斜めのエッジへ配る割合(`p_diagratio`。既定 0.586) | — |
| $`c_{up}`$, $`c_{dn}`$, $`c_{uu}`$, $`c_{face}`$ | リンクの風上・風下・さらに風上の濃度と、面の値 | mg/L |
| $`\psi`$, $`r`$ | van Leer の限定器と、勾配の比 | — |
| $`u_*`$, $`S`$, $`g`$ | 摩擦速度、勾配(9e-4)、重力加速度(9.8) | m/s, —, m/s² |

## 判定

`Run.sh` が 7 つの判定を行い、すべてを満たせば合格です。判定 2〜7 は `Check_tracer.py` です。

**1. reference と一致する**(`param.txt` だけ。`../Scripts/Run_case.sh`・`Compare_ref.sh`)。`result/Log.txt` と `result/wq.csv` の
数値を `reference/` の同じ位置の数値と比べ、印字の全桁で一致することを見ます(ULP = 0)。$`a`$ は計算、$`b`$ は reference の値、
$`q`$ はその数値の印字の最終桁です。Log.txt の Runge の列を含む全列を比べます。

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

**2. 縦断の拡散が理論値に合う**(構成 A の 1 次風上 3 つ)。30 分以降の 10 分ごとの出力($`t \ge`$ 1790 s)で、前線の全体が
水路の中にある($`\sum w \ge 0.9`$)ものすべてについて見ます。$`f_k`$ は行 $`k`$ の濃度の横断平均を 100 で割った値、
$`x_k = k\,\Delta x`$ は行の境の位置です。

```math
w_k = \max(f_{k+1} - f_k,\ 0),
\qquad
x_f = \frac{\sum w_k x_k}{\sum w_k},
\qquad
\sigma^2 = \frac{\sum w_k (x_k - x_f)^2}{\sum w_k}
```

```math
u = \frac{x_f}{t},
\qquad
D = \frac{\sigma^2}{2t},
\qquad
\left| \frac{D}{u\,\Delta x\,(1 - Cr)/2} - 1 \right| \le 0.20
```

**3. 横断の拡散が理論値に合う**(構成 B の 1 次風上)。最後の出力(120 分)の、点源の 200〜3190 m 下流の 300 列
(i = 70〜369)で、列ごとの濃度の横断分散 $`\sigma_y^2`$ を求め、流下距離への 1 次式の勾配を取ります。流速 $`u`$ は流量 610 m³/s を
幅 610 m と、点源の約 1 km 下流の列の平均水深で割った値です。

```math
D_y = \frac{u}{2}\,\frac{d\sigma_y^2}{dx},
\qquad
\left| \frac{D_y}{0.293\,u\,\Delta y} - 1 \right| \le 0.20
```

**4. MUSCL が縦断の拡散を減らす**(構成 A の MUSCL 3 つ)。30・60・90 分の出力で、判定 2 と同じ $`\sigma^2`$ を求めます。

```math
\frac{\sigma^2_{\mathrm{MUSCL}}}{\sigma^2_{\mathrm{1st}}} \le 0.5
```

**5. MUSCL が横断の拡散を減らす**(構成 B の MUSCL)。判定 3 と同じ $`D_y`$ を求め、濃度に負の値がないことも見ます。

```math
\frac{D_{y,\mathrm{MUSCL}}}{D_{y,\mathrm{1st}}} \le 0.2,
\qquad
\min C \ge 0
```

**6. MUSCL の濃度が初めの範囲に収まる**(構成 A の MUSCL 3 つ)。10〜90 分のすべての出力のすべてのセルで次を見ます。

```math
0 \le C \le 100\,(1 + 10^{-9})
```

**7. 流量の組み替えで横断の拡散がなくなる**(構成 B の MUSCL + 流量の組み替え)。判定 3 と同じ $`D_y`$ を求め、濃度に負の値がない
ことも見ます。

```math
\frac{\left| D_y \right|}{0.293\,u\,\Delta y} \le 10^{-3},
\qquad
\min C \ge 0
```

## 結果

![結果: 前線、理論値との比、横断分散、MUSCL の比](figs/tracer.webp)

**図 2** (a) 構成 A(Δ 10 m、dt 1 s)の 30・60・90 分の前線。破線は、測った流速と理論の $`D`$ で描いた erfc の形です。
(b) 1 次風上の拡散係数と理論値の比。灰色の帯は判定 2・3 の許容です。(c) 構成 B の横断分散の増え方。灰色は理論の勾配の
±20 % の幅(区間の中央で、あてはめた直線に合わせて描く)です。流量を組み替えると分散は増えません(緑の線が横軸に重なる)。(d) MUSCL の拡散係数と 1 次風上の比。灰色が判定 4・5 の
許容です。

| 構成(1 次風上) | Cr | D(30・60・90 分) | 理論値 | D / 理論値 | 判定 |
|---|---:|---|---|---|---|
| A・Δ 10 m・dt 1 s | 0.10 | 4.77・4.68・4.65 m²/s | 4.48〜4.50 m²/s | 1.03〜1.06 | 合格(判定 2) |
| A・Δ 10 m・dt 2 s | 0.20 | 4.26・4.18・4.21 m²/s | 3.98〜4.00 m²/s | 1.04〜1.07 | 合格(判定 2) |
| A・Δ 20 m・dt 2 s | 0.10 | 9.57・9.39・8.01 m²/s | 8.96〜9.00 m²/s | 0.89〜1.07 | 合格(判定 2) |
| B(横断、120 分) | — | Dy 2.72 m²/s | 2.93 m²/s | 0.93 | 合格(判定 3) |

| 構成(MUSCL) | D(30・60・90 分) | 1 次風上との比 | 濃度の範囲 | 判定 |
|---|---|---|---|---|
| A・Δ 10 m・dt 1 s | 0.85・0.76・0.76 m²/s | 0.18・0.16・0.16 | 0〜100.0000 mg/L | 合格(判定 4・6) |
| A・Δ 10 m・dt 2 s | 0.40・0.31・0.28 m²/s | 0.09・0.07・0.07 | 0〜100.0000 mg/L | 合格(判定 4・6) |
| A・Δ 20 m・dt 2 s | 1.91・1.66・1.63 m²/s | 0.20・0.18・0.20 | 0〜100.0000 mg/L | 合格(判定 4・6) |
| B(横断、120 分) | Dy 0.19 m²/s | 0.07 | 最小 0 | 合格(判定 5) |
| B(横断、120 分)、流量の組み替え | Dy 0 | 0 | 最小 0 | 合格(判定 7) |

`param.txt` の `Log.txt`・`wq.csv` は reference と identical です(判定 1)。

- 縦断の拡散は格子幅に比例します(Δ 10 m で約 4.7 m²/s、20 m で約 9.4 m²/s)。dt を 2 倍にすると $`1 - Cr`$ の分だけ小さく
  なります。1 時間で前線の幅 $`2\sigma`$ は 370 m(37 セル)になります。
- 測った $`D`$ は理論値より 3〜7 % 大きく、比は時間とともに 1 に近づきます(Δ 10 m・dt 1 s で 30 分の 1.06 から 90 分の
  1.03)。原因は切り分けていません。
- Δ 20 m の 90 分の比 0.89 は、前線の一部が出口から出ているためです。出口の行の $`f`$ は 0.955 で、前線の 4.5 % が水路の外に
  出て、測る分散が小さくなります。判定 2 の条件 $`\sum w \ge 0.9`$ は満たすので、判定に入っています。
- 横断には流れがなくても 0.93 倍の拡散があり、プルームは点源の 3 km 下流で $`\sigma_y`$ = 128 m(13 セル)に広がります
  (理論の $`D_y`$ だけで見積もると 133 m)。
- MUSCL では、横断のプルームが 3 km 下流で $`\sigma_y`$ = 38 m に収まります。濃度は 0 を下回らず、100 mg/L を超えません。
  縦断の比は Δ 10 m・dt 2 s で最も小さく(0.07)、Δ 20 m で最も大きい(0.20)値です。
- 流量を組み替えると、点源の物質は源の行(31 行目)だけを流れ、ほかの行の濃度は 0 のままです。実際の川のプルームは乱れで広がるので、
  既定の計算では、横の混合を `wq_disp_t` で与えます。
- 判定の許容(±20 %、MUSCL の 0.5・0.2)は、測った値のずれ(1 次風上で最大 11 %、MUSCL で 0.20)より広くとっています。
  数 % の変化は、この判定では見つかりません。

## 限界

- 流れは格子の軸に沿う向きだけです。斜めの流れでは横断の数値拡散が変わります
  ([斜めのエッジによる数値拡散](../../docs/users_guide/diagonal_diffusion.md#orientation) §2.3)。
- 流れは一様で、物理の混合(`wq_diff`)を使いません。水平の混合の検定は [test/wqsalt](../wqsalt/README.md) にあります。
- MUSCL でも数値拡散は残ります(縦断 0.3〜1.9 m²/s、組み替えないときの横断 0.19 m²/s)。この横断の値は、物理の値(0.014 m²/s)の
  14 倍です。流量の組み替えは横断だけをなくし、縦断は減らしません(格子に沿う流れでは変えない)。
  ピーク濃度や前線の到達時刻を細かく見るときは格子幅を細かくします。総量などの積分量は、どちらのスキームでも保存則で
  決まります。
- 地下水の同伴輸送は 1 次風上のままで、この検定の対象外です。
- reference と比べるのは `param.txt`(構成 A・Δ 10 m・dt 1 s の 1 次風上)だけです。ほかの 8 構成は判定 2〜7 だけが見ます。

## 実行

```
make                # 実行ファイルへのリンクと、入力 z_*.txt・inflow_b.txt(make_init.py)を作る
./Run.sh            # 逐次(9 構成で約 10 分以下)。param.txt を reference と比べ、9 構成を回して判定 2〜7 を行う
./Run_MPI.sh 2      # MPI(2 ランク。4 ランクは ./Run_MPI.sh 4)
python3 Fig.py      # 図 1・2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

`Run_MPI.sh N` は、`param.txt` だけを N ランクで回し、`Log.txt`・`wq.csv` を同じ逐次の reference と同じ条件(ULP = 0、
全列)で比べます。`Check_tracer.py` は呼びません。
夜間の CI(`nightly.yml` の rest-ref)が、`Run.sh` と `Run_MPI.sh 2` を回します。
reference は、人間が結果を確かめてから `./Run.sh -u` で作り直します(CLAUDE.md の絶対規律 1)。

| ファイル | 内容 |
|---|---|
| `make_init.py` | 地盤高 `z_a10.txt`・`z_a20.txt`・`z_b.txt` と、構成 B の流入セル `inflow_b.txt` を作る(勾配 9e-4) |
| `param*.txt` | 9 構成のパラメータ(上の表) |
| `Run.sh`・`Run_MPI.sh` | 実行と判定(逐次は 1〜7、MPI は 1) |
| `Check_tracer.py` | 判定 2〜7(結果の表を標準出力に書く) |
| `reference/` | 比べる相手の `Log.txt`・`wq.csv`・`param.txt` と、ビルドの記録(`env/`) |
| `Fig.py` | 図 1・2 |
| `result*/` | 計算結果(`result` が `param.txt`。濃度 C と水深 H の分布) |

## 関連文書

- [移流項のスキーム](../../docs/users_guide/advection.md) §7 — `f_scalar_scheme` と MUSCL の面の値
- [斜めのエッジによる数値拡散](../../docs/users_guide/diagonal_diffusion.md) §2・§3 — 斜めの配分による横断の拡散と、その影響・対策
- [水質のモデルの解説](../../docs/users_guide/wq_models.md) §1 — 状態量と輸送(数値拡散の目安)
- developer.md §78(リンクごとの MUSCL の設計と、既定を MUSCL にした判断)・§255(運ぶ流量の組み替え)・§261(組み替えを既定にした判断)
- [test/scalarflux](../scalarflux/README.md)(流量の組み替えと、斜めの流れの数値拡散)
- [test/wqsalt](../wqsalt/README.md)(水平の混合)

## 参考文献

[^warming74]: Warming, R. F. and Hyett, B. J. (1974): The modified equation approach to the stability and accuracy analysis of finite-difference methods. *J. Comput. Phys.*, 14(2), 159–179. doi:10.1016/0021-9991(74)90011-4.(修正方程式。1 次風上の数値拡散 $`u\Delta x(1 - Cr)/2`$)
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052.(ENC 格子の原論文: 八近傍連結コロケート格子と通過幅の配分)
[^vanleer79]: van Leer, B. (1979): Towards the ultimate conservative difference scheme V. A second-order sequel to Godunov's method. *J. Comput. Phys.*, 32, 101–136.(MUSCL と限定器)
[^elder59]: Elder, J. W. (1959): The dispersion of marked fluid in turbulent shear flow. *J. Fluid Mech.*, 5, 544–560.(開水路の縦断分散係数 $`5.93\,h u_*`$)
[^fischer79]: Fischer, H. B., List, E. J., Koh, R. C. Y., Imberger, J. and Brooks, N. H. (1979): *Mixing in Inland and Coastal Waters*. Academic Press.(直線水路の横断混合係数の目安 $`0.15\,h u_*`$)
