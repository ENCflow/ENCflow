# test/conduit — 管路連続体層(f_gwconduit)の解析平衡と全結合の保存・対称性

[English](en/README.md)

下水道網などのサブグリッドの管路網を等価な連続体として表す管路連続体層
([地下水の章](../../docs/users_guide/gwflow.md#管路連続体層f_gwconduit1list_gwflow_conduit))の検定です。
`Run.sh` が判定するのは模式実験 A です。平坦な閉領域の一様な湛水が枡から管路層へ落ち、満管の後の被圧の水頭が
地表の水位と釣り合う平衡を解析値と比べ(Log の表示の全桁、14 桁で一致)、Log を reference と比べます。模式実験 B・C は
手で回す確認です(`./Run_lat.sh`。`Run.sh` も CI も回しません)。枡を中心の 3 × 3 セルに限り、管路層の側方の流れ・
浸透・漏水をすべて働かせて、質量の保存と分布の対称性を確かめます(解析解のない自己検定)。

A の地表の水深は不圧の間は堰の式の解析解に沿って下がり(差は相対 1.5×10⁻⁴ 以下)、98.5 s で満管になって、
100 s の行で平衡値 0.04895104895105 m に一致し、以後動きません。B・C は `./Run_lat.sh` を手で回した値(Run.sh に
入れていない計算)で、120 s の分布は点対称・転置対称で差 0、中心の管路層は容量 0.05 m を超えて 0.0610 m まで被圧します。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: A と B・C の平面、鉛直の模式断面、水頭の折れ線](figs/setup.webp)

**図 1** 配置。(a) 模式実験 A の平面。42 m 四方の閉領域の全セルに枡が一様にあります(黒い点)。(b) 模式実験 B・C の
平面。枡は中心の 3 × 3 セルだけです。中心のセルで被圧を判定します。(c) 鉛直の模式断面。管路層は管底
$`z_b = -2`$ m から管頂 $`-1`$ m までの連続体で、満管の後は疑似スロットで被圧の水頭を表します。土層と漏水・
浸入水、管路層の側方の流れは B・C だけです。(d) 水頭の折れ線。A の平衡は、管路の水頭と地表の水位の線の交点です。

| 項目 | 模式実験 A(`param.txt`) | 模式実験 B(`param_lat.txt`)・C(`param_latgw.txt`) |
|---|---|---|
| 領域・格子 | 42 m × 42 m、21 × 21 セル(Δx = Δy = 2 m)、平坦(z = 0)、粗度 0.05、四周は壁 | 同左 |
| 初期 | 一様な湛水 h₀ = 0.1 m、管路層は空 | 同左 |
| 枡 | 全セルに一様 N = 0.01 個/m²(100 m² に 1 個) | 中心の 3 × 3 セルだけ N = 0.05 個/m²(`data_conduit/inlet.txt`) |
| 管路層 | 容量 c = 0.05 m、埋設深 2 m、不圧の貯留係数 s_y = 0.05、疑似スロット s_slot = 0.001、側方の通水なし | 同左、ただし s_slot = 0.01。側方は √ 則(通水能密度 2×10⁻³ m²/s、線形化幅 ε_h = 0.05 m) |
| 枡の係数 | 堰 c_w = 2.66 m^(3/2)/s、オリフィス c_o = 0.15 m² | 同左 |
| 土層 | なし(不浸透の地表) | 厚さ 0.5 m、Green-Ampt の浸透 10 mm/h(吸引圧 0 で一定)、管路 ⇔ 土層の交換 20 mm/h。C は土層の側方流(360 mm/h、斜めの配分 1/3)も |
| 時間 | dt = 0.05 s、150 s。管路層は毎ステップ更新 | dt = 0.05 s、120 s。地下水系は 0.25 s ごと |
| 出力 | Log は 10 s ごと(全有効桁)、分布 H・Hgc は 50 s ごと | Log は 10 s ごと、分布は 60 s ごと |

| 構成 | 違い | 判定の項目 |
|---|---|---|
| A | 一様な枡、側方の流れなし。解析平衡がある | 回帰(Log.txt)、A1〜A5 |
| B | 中心の枡、管路層の側方の流れ・浸透・漏水 | B1〜B4 |
| C | B に土層の側方流を足す(`gw_diagratio = 1/3`) | B1〜B4、C1 |

## 理論

**水頭の折れ線。** 管路層の貯留 $`h_{gc}`$(セルの面積あたりの水深)から、管路の水頭 $`H`$ を折れ線で決めます。
満管の後の圧力流は Preissmann スロット[^cunge64]の連続体版です。

```math
H = z_b + \frac{h_{gc}}{s_y}\quad(h_{gc} \le c),
\qquad
H = z_b + \frac{c}{s_y} + \frac{h_{gc} - c}{s_{slot}}\quad(h_{gc} > c)
```

この検定では管頂の水頭が $`z_b + c/s_y = -2 + 1 = -1`$ m です。

**枡の流入。** 地表の水位 $`z + h`$ が管路の水頭より高いと、枡の密度 $`N`$ に単孔の式を掛けた量が流れ込みます。
不圧の間は堰の式、満管ではオリフィスの式です。

```math
q_{in} = N\,c_w\,h^{3/2}\quad(h_{gc} < c),
\qquad
q_{in} = N\,c_o\sqrt{2g\,(z + h - H)}\quad(h_{gc} \ge c)
```

1 ステップの流入量は、地表の水位と管路の水頭が等しくなる量を上限にします(行き過ぎによる振動の防止。
developer.md §46.4)。係数 $`c_w`$・$`c_o`$ は経験値です([地下水のモデルの解説](../../docs/users_guide/gwflow_models.md) §6)。

**模式実験 A の解析解。** 閉領域で全セルが同じなので、側方の流れはなく、各セルが同じ常微分方程式に従い、
$`h + h_{gc} = h_0`$ が保たれます。不圧の間は堰の式だけが働くので、地表の水深は閉じた形で解けます。

```math
\frac{dh}{dt} = -N c_w h^{3/2}
\quad\Longrightarrow\quad
h(t) = \left(h_0^{-1/2} + \frac{N c_w t}{2}\right)^{-2},
\qquad
t_{full} = \frac{2}{N c_w}\left[(h_0 - c)^{-1/2} - h_0^{-1/2}\right] = 98.5\ \mathrm{s}
```

満管($`h_{gc} = c`$)の時点で地表の水位と管頂の水頭の差は 1.05 m あり、オリフィスの式でさらに流れ込みます。
被圧の水頭は $`1/s_{slot} = 1000`$ 倍で上がるので、数ステップで地表の水位に追いつき、等化の上限で止まります。
平衡は、水位が水頭に等しいことと質量の保存から決まります(図 1 (d) の交点)。

```math
z + h = z_b + \frac{c}{s_y} + \frac{h_{gc} - c}{s_{slot}},
\quad
h + h_{gc} = h_0
\quad\Longrightarrow\quad
h_{gc,eq} = \frac{h_0 - z_b - c/s_y + c/s_{slot}}{1 + 1/s_{slot}} = \frac{51.1}{1001}\ \mathrm{m},
\quad
h_{eq} = \frac{49}{1001}\ \mathrm{m}
```

**模式実験 B・C の自己検定。** 解析解はありません。管路層の側方の流束は、乱流の管路流の形の √ 則です
(MODFLOW-CFP の Mode 2[^shoemaker08] の連続体化)。

```math
q_k = C_k\,f_e\,\sqrt{\frac{\lvert H_c - H_n\rvert}{\Delta s_k}}\ \mathrm{sign}(H_c - H_n),
\qquad
C_k = \min(c_{nd,c},\,c_{nd,n})\,L_k
```

水頭差が $`\varepsilon_h`$ より小さい所は線形化します。枡・側方・浸透・漏水のどの経路も閉領域の中で水を
移すだけなので、総量 $`S_{total}`$ は $`h_0`$ のまま保たれるはずです。領域・枡・初期の水深は点対称で、x と y を
入れ替えても同じなので、離散化に向きの偏りがなければ、分布もこの 2 つの対称性を保ちます。

**管路層の安定条件(C)。** 側方の流れの陽解法の上限は、エッジの通水係数の和で決まり、初期化のときに画面に
表示されます([地下水のモデルの解説](../../docs/users_guide/gwflow_models.md) §6)。

```math
\Delta t_{\lim} = \frac{\Delta x\,\Delta y}{2\,\max(1/s_y,\ 1/s_{slot})\,\sum_k C_k\sqrt{1/(\Delta s_k\,\varepsilon_h)}} = 0.518\ \mathrm{s}
```

管路層の通過幅 $`L_k`$ は管路層自身の斜めの配分 `gwc_diagratio`(既定 $`2/(2+\sqrt2)`$。8 本が等しい)で作ります。
土層の側方流の配分 1/3 で作ると $`\Delta t_{\lim}`$ は 0.457 s になるので、C の表示が B と同じことで、管路層の
通過幅が土層の配分に引きずられないことを確かめられます(developer.md §98)。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`h`$, $`h_0`$ | 地表の水深と、その初期値(0.1) | m |
| $`h_{gc}`$ | 管路層の貯留(セルの面積あたり。出力の Hgc、Log の S_grnd) | m |
| $`H`$ | 管路の水頭 | m |
| $`z`$, $`z_b`$ | 地盤高(0)と管底(z − 2) | m |
| $`c`$ | 管路層の容量(0.05) | m |
| $`s_y`$, $`s_{slot}`$ | 不圧の貯留係数(0.05)と疑似スロットの貯留係数(A 0.001、B・C 0.01) | — |
| $`N`$ | 枡の密度 | 個/m² |
| $`c_w`$, $`c_o`$ | 枡 1 個あたりの堰の係数(2.66。越流の係数 1.77 m^(1/2)/s × 枡の周長 1.5 m)とオリフィスの係数(0.15) | m^(3/2)/s, m² |
| $`t_{full}`$ | 堰の式で満管になる時刻 | s |
| $`q_k`$, $`C_k`$ | エッジ $`k`$ の側方の流束と通水係数 | m³/s, m²/s |
| $`c_{nd}`$ | 通水能密度(2×10⁻³) | m²/s |
| $`L_k`$, $`\Delta s_k`$ | エッジの通過幅と、セルの中心の間の距離 | m |
| $`f_e`$ | 充満率 $`\min(h_{gc}/c, 1)`$ の平均を上流側で頭打ちにした値 | — |
| $`\varepsilon_h`$ | √ 則の線形化幅(0.05) | m |

## 判定

**Run.sh が判定するもの(A と S)。** `Run.sh` は A を回し、`Compare_ref.sh` で `result/Log.txt` を `reference/Log.txt` と
比べます(ULP = 0、RTOL = 0、ATOL = 0)。数値のトークンごとに、差 $`d`$ が
$`d \le \mathrm{ATOL} + \mathrm{RTOL}\cdot\max(\lvert a\rvert, \lvert b\rvert)`$ か、印字の最終桁を単位とした量子の数が ULP 以下なら
一致で、ここでは全トークンが印字のとおり一致することを求めます。行数・列数も一致を要し、`param.txt` が reference と
違えば比較不能として止まります。続いて `Check_conduit.py A result` が次の項目を判定します。$`S_{surf}`$・$`S_{grnd}`$・
$`S_{total}`$ は Log の各行の値、許容 $`10^{-13}`$ は Log の表示 14 桁の丸め(半量子 $`5\times10^{-15}`$)に余裕を足した値です。

**A1. 150 s に届く。** 最後の行の時刻が $`\lvert t - 150\rvert < 10^{-6}`$ s。

**A2. 総量が保たれる**(全 16 行)。

```math
\max_{\mathrm{rows}} \left|S_{total} - h_0\right| < 10^{-13}
```

**A3. 平衡へ単調に近づき、行き過ぎない。** 隣り合う行 $`k`$ と $`k+1`$ について

```math
S_{surf}^{k+1} \le S_{surf}^{k} + 10^{-13},
\quad
S_{grnd}^{k+1} \ge S_{grnd}^{k} - 10^{-13},
\quad
\min_k S_{surf}^{k} \ge h_{eq} - 10^{-13},
\quad
\max_k S_{grnd}^{k} \le h_{gc,eq} + 10^{-13}
```

**A4. 最後の行(150 s)が平衡値に一致する。**

```math
\left|S_{surf} - h_{eq}\right| < 10^{-13},
\qquad
\left|S_{grnd} - h_{gc,eq}\right| < 10^{-13}
```

**A5. 150 s の分布が一様に平衡値。** 3 番目の出力(`H0003.txt`・`Hgc0003.txt`。21 × 21)の全セルで
$`\lvert H - h_{eq}\rvert \le 5\times10^{-5} + 10^{-9}`$、$`\lvert Hgc - h_{gc,eq}\rvert \le 5\times10^{-5} + 10^{-9}`$
(分布の表示は小数 4 桁なので、半量子に余裕を足した許容)。

**S1・S2. 入力の誤りで開始時に止まる**(developer.md §192)。`Run.sh` は止まるはずの 2 つの設定を回し、どちらも
終了コードが 0 でなく、画面に次の `ERROR:` の行が出ることを確かめます。

- S1(`param_stop_inlet.txt`): 枡密度の地図がなく、一様の枡密度が負(`gwc_inlet = -0.01`)。
  `list_gwflow_conduit: gwc_inlet must be >= 0` で止まる。
- S2(`param_stop_leak1.txt`): 層1を土層系として動かすモデル(`f_gwvertical = 2`・`f_gwlateral = 1`・`f_gwlayer2 = 1`)が
  ないのに、土層との交換(`gwc_leak_layer = 1`)を求める。土層厚の配列は分布の指定(`f_sdtype = 1`)で確保させる。
  `gwflow_conduit: gwc_leak_layer=1 requires a soil model for layer 1` で止まる。

**手で回す確認(B・C。Run.sh に入れていない計算)。** `Run_lat.sh` は B と C を回し、それぞれ `Check_conduit.py B` で
次を判定します(reference との比較はしません)。`Run.sh` と CI はこれを回しません。

**B1. 120 s に届く。** 最後の行の時刻が $`\lvert t - 120\rvert < 10^{-6}`$ s。

**B2. 総量が保たれる**(全 13 行)。不等式は A2 と同じです。

**B3. 分布が点対称・転置対称。** 2 番目の出力(120 s の `Hgc0002.txt`・`H0002.txt`)の全セルで、表示の値が
厳密に等しいこと($`a_{j,i}`$ は行 $`j`$・列 $`i`$ の値。$`j, i = 0, \dots, 20`$)。

```math
\max_{j,i}\left|a_{j,i} - a_{20-j,\,20-i}\right| = 0,
\qquad
\max_{j,i}\left|a_{j,i} - a_{i,j}\right| = 0
```

**B4. 中心が被圧する。** 中心のセルの $`Hgc_{10,10} > c = 0.05`$ m(被圧の枝を通ったこと)。

**C1. 管路層の安定条件の表示が B と同じ。** 画面の `gwflow_conduit: dt limit` の行が、B(`Screen_lat.log`)と
C(`Screen_latgw.log`)で文字列として一致する(`Run_lat.sh` が判定)。

## 結果

![結果: 模式実験 A の貯留の時系列、平衡値からの差、堰の式の解析解との差](figs/equilibrium.webp)

**図 2** 模式実験 A。(a) Log の貯留。地表は堰の式の解析解(黒の実線)に沿って下がり、満管の後の数ステップで
解析平衡(破線)に着きます。(b) 平衡値・初期値からの差(対数)。灰色の帯は項目 A2〜A4 の許容です。100 s 以降の
差 1×10⁻¹⁵ は Log の表示の丸めで、総量の差は全行で 0 です。(c) 不圧の間の地表の水深の、堰の式の解析解との相対差
(判定しない)。

![結果: 模式実験 B・C の 120 s の分布と、中心からの断面](figs/lateral.webp)

**図 3** 模式実験 B・C の 120 s(`./Run_lat.sh` を手で回した結果。Run.sh に入れていない計算)。(a) B の管路層の貯留。黒の線は容量 0.05 m の等値線で、その内側が被圧しています。
(b) B の地表の水深。(c) 中心のセルからの貯留の断面。軸の向き(行 10)と斜めの向き(対角線)、塗りの印が B、白抜きの
印が C です。

| 項目 | 計算 | 理論・基準 | 判定 |
|---|---|---|---|
| A: 150 s の S_surf | 0.04895104895105 m | h_eq = 49/1001 = 0.04895104895105 m | 合格(A4) |
| A: 150 s の S_grnd | 0.05104895104895 m | h_gc,eq = 51.1/1001 = 0.05104895104895 m | 合格(A4) |
| A: S_total と h₀ の差の最大(16 行) | 0 | 1e-13 未満 | 合格(A2) |
| A: 単調性 | 行き過ぎなし。初めて平衡に一致した行は 100 s | 満管は 98.5 s(堰の式) | 合格(A3) |
| A: 150 s の分布 | H 0.0490、Hgc 0.0510(全セル) | h_eq・h_gc,eq の小数 4 桁 | 合格(A5) |
| A: 回帰 | `result/Log.txt` は reference とバイト一致 | ULP = 0 | 合格 |
| S: 開始時の停止 | 2 設定とも終了コード 1、期待の文言 | 止まる | 合格(S1・S2) |
| B: S_total と h₀ の差の最大(13 行) | 0 | 1e-13 未満 | 合格(B2。手で回す確認) |
| B: 対称性の差(Hgc・H) | 0・0 | 0 | 合格(B3。手で回す確認) |
| B: 中心の Hgc | 0.0610 m | 0.05 m を超える | 合格(B4。手で回す確認) |
| C: 保存・対称性・中心 | 0・0・0・0.0610 m | B と同じ | 合格(B2〜B4。手で回す確認) |
| C: 安定条件の表示 | 0.5184 s(B と同じ行) | B の行と一致 | 合格(C1。手で回す確認) |

- A の地表の水深は、不圧の間、堰の式の解析解よりわずかに低く、相対差は時間とともに広がって 90 s で −1.5×10⁻⁴ です
  (図 2 (c))。陽解法の時間の 1 次の誤差(dt = 0.05 s)です。同じ式を前進 Euler(dt = 0.05 s)で解くと 10〜90 s の
  相対差を有効 5 桁で再現し、dt を半分にすると差も半分になります(Run.sh に入れていない計算)。判定の対象ではありません。
- A の平衡の到達後に振動はなく、S_surf・S_grnd は表示の 14 桁で一定です。流入を等化の量で止める上限の働きです
  (developer.md §46.4)。
- B と C(違いは土層の側方流だけ)の分布は表示の 4 桁で同じで、S_surf の差も 120 s で 1.2×10⁻¹¹ m です。120 s では
  土層の側方流の効きはこの程度なので、C の意味は項目 C1(管路層の通過幅が土層の配分に引きずられないこと)にあります。
- B の中心の水頭は $`-1 + (0.0610 - 0.05)/0.01 \approx 0.10`$ m で、地表の水位 0.1005 m とほぼ釣り合っています
  (Hgc の表示 4 桁では水頭に ±0.005 m の幅があります)。
- 地表の水深は 120 s で 0.0934〜0.1005 m の起伏を持ちます(図 3 (b))。この起伏の原因は切り分けていません(判定は
  しません)。
- 中心からの広がりは、同じ距離で比べると斜めの向きがやや大きくなります(5.66 m で 0.0241 m。軸の向きの 4 m・6 m の値の
  直線補間では 0.021 m)。原因は切り分けていません。項目 B3 は向きの偏りがないことを確かめるだけで、広がりが
  円形になること(等方性)は判定しません。

## 限界

- A は側方の流れを持たないので、枡の流入則・疑似スロット・等化の上限と平衡を確かめるだけです。管路層の側方の流れの
  大きさ(√ 則・通水能密度)は、B・C でも理論と比べていません。
- B3 の対称性は、分布ファイルの表示(小数 4 桁)で比べます。それより細かい桁の対称性は判定しません。
- 堰・オリフィスの係数は経験値で、この検定は実際の枡の能力を確かめるものではありません。
- 保存 → 再開の一致は自動では判定しません(developer.md §46.4 に記録があります。Run.sh に入れていない計算)。B・C の
  MPI と逐次の比較も自動ではなく、`Run_lat_MPI.sh` の注釈の手順で Log を比べます。
- 管路層を使う他の検定: 下水の噴出と水質は [test/sewer_wq](../sewer_wq/README.md)、負の管底・海域の吐口は
  [test/coastal_drain](../coastal_drain/README.md)、溶食の吸込穴は [test/dissol](../dissol/README.md) です。実地への展開の例は
  [examples/qanat](../../examples/qanat/README.md)(横坑の集水)と [examples/sewer_hybrid](../../examples/sewer_hybrid/README.md)(都市の下水道)です。

## 実行

```
make
./Run.sh            # A(1 スレッドで CPU 約 1 秒)。reference と比較 → Check_conduit.py A → 停止 S1・S2
./Run_MPI.sh 2      # A の MPI(N ランク。既定 2)。逐次の reference と ULP = 0 で比較
./Run_lat.sh        # B・C(CPU 約 5 秒)→ Check_conduit.py B と、安定条件の表示の一致
./Run_lat_MPI.sh 2  # B・C の MPI(N ランク。既定 2)
python3 Fig.py      # 図 1〜3 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

A は reference と比べ(回帰)、合否は `Compare_ref.sh` と `Check_conduit.py A` が判定します。S1・S2 は `Run.sh` が終了コードと画面の文言で判定します(`Run_MPI.sh` は回しません)。`Run_MPI.sh N` は A を
N ランク(既定 2)で回し、`result/Log.txt` を逐次の reference と同じ条件(ULP = 0)で比べてから
`Check_conduit.py A` を判定します。B・C は reference を持たず、`Check_conduit.py B` と `Run_lat.sh` の安定条件の行の比較が
判定します。`Run_lat_MPI.sh N` は B・C を N ランクで回して同じ判定をします。逐次との比較は自動ではなく、スクリプトの
注釈の手順(逐次の `result_lat/Log.txt` を写しておき、MPI の後に diff で比べる)で行います。`Run.sh` は B・C を回さないので、
図 3(`lateral.webp`)は `./Run_lat.sh` の後に描けます(結果がなければ `Fig.py` は知らせて飛ばします)。
毎 push の CI は A の逐次と MPI np = 2 を、夜間の CI は A の逐次と MPI np = 1・2・4 を回します。B・C は CI で回しません。

| ファイル | 内容 |
|---|---|
| `param.txt` | 模式実験 A |
| `param_lat.txt`・`param_latgw.txt` | 模式実験 B・C |
| `param_stop_inlet.txt`・`param_stop_leak1.txt` | 開始時に止まる設定(S1・S2) |
| `data_conduit/inlet.txt` | B・C の枡の密度(中心の 3 × 3 だけ 0.05 個/m²) |
| `Run.sh` | A の回帰と `Check_conduit.py A`、S1・S2 の停止 |
| `Run_MPI.sh` | A の MPI の回帰と `Check_conduit.py A` |
| `Run_lat.sh`・`Run_lat_MPI.sh` | B・C の実行と `Check_conduit.py B`、安定条件の表示の比較 |
| `Check_conduit.py` | 判定(A1〜A5、B1〜B4) |
| `Fig.py` | 図 1〜3 |
| `reference/` | A の `Log.txt` の基準 |
| `result/`・`result_lat/`・`result_latgw/` | A・B・C の結果(Log.txt、H・Hgc ほかの分布) |

## 関連文書

- [地下水の章](../../docs/users_guide/gwflow.md#管路連続体層f_gwconduit1list_gwflow_conduit) — 管路連続体層のパラメータ(容量・埋設深・貯留係数・枡・流束則・吐口)
- [地下水のモデルの解説](../../docs/users_guide/gwflow_models.md) §6 — 水頭の折れ線、√ 則、枡の式、安定条件
- developer.md §46(設計・定式化・検証)・§98(地下水の層の通過幅と、管路層の斜めの配分)
- [test/sewer_wq](../sewer_wq/README.md)・[test/coastal_drain](../coastal_drain/README.md)・[test/dissol](../dissol/README.md)

## 参考文献

[^cunge64]: Cunge, J. A. and Wegner, M. (1964): Intégration numérique des équations d'écoulement de Barré de Saint-Venant par un schéma implicite de différences finies. *La Houille Blanche*, 1, 33–39.(Preissmann スロット)
[^shoemaker08]: Shoemaker, W. B., Kuniansky, E. L., Birk, S., Bauer, S. and Swain, E. D. (2008): Documentation of a Conduit Flow Process (CFP) for MODFLOW-2005. *USGS Techniques and Methods*, 6-A24.
