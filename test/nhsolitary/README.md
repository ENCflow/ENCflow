# test/nhsolitary — 平坦な水路を進む孤立波(1 層非静水圧補正の非線形の検証)

[English](en/README.md)

平坦な床・無摩擦・四方が壁の長い水路(300 m × 8 m)に、水深 H = 1 m・振幅 a/H = 0.1 の孤立波を置き、1 層の非静水圧補正
(`f_nonhydrostatic = 1`)で 60 s 進ませて、`Log.txt` を reference と比べる回帰の検定です。あわせて波頂の速さを孤立波の
理論の速さ $`c = \sqrt{g(H+a)}`$ と、60 s 後の波形を初期の波形と比べます。モデルの式は
[非静水圧補正の解説](../../docs/users_guide/nonhydrostatic.md)にあります。

逐次の計算は、比べない Runge の列を除いて、reference と 61 行が全桁で一致します。波頂の速さは 3.2878 m/s で理論の
3.2831 m/s に +0.14 %、60 s 後の波形と初期の波形の差は RMS で振幅の 3.3 % です。波頂は 1.076 倍に高くなり、後ろに
振幅の 3.6 % の波を残します。初期の KdV 型の波形が、1 層モデルの孤立波より幅が広いためです(理論の節)。静水圧の
構成(`param_h.txt`。判定しない)では前面が切り立って段波になり、60 s で 0.86 倍に下がります。

## 構成

![配置図: 平面の初期水位・縦断・初期の波の拡大・横断](figs/setup.png)

**図 1** 配置。(a) 平面(幅の方向を拡大して描く)。初期の水位 $`\eta/a`$ は y に一様で、破線は理論の速さで進んだ波頂の
20・40・60 s の位置です。P1〜P3 はプローブです。(b) 縦断(水面は実寸)。(c) 初期の波の拡大。セルの値(階段)と式が
重なり、波の幅 $`2/k`$ = 7.3 m に 29 セルが入ります。(d) 横断。32 行のうち、壁に接する 2 行(橙)は斜めのエッジが
欠けます。プローブは北から 16 行目、`Solitary.py` は 17 行目を読みます(どちらも中央の行)。

| 項目 | 値 |
|---|---|
| 領域 | 300 m × 8 m、Δx = Δy = 0.25 m = H/4(1200 × 32 セル) |
| 地形・粗度 | 平坦な床 z = 0、無摩擦 |
| 境界 | 4 辺とも壁(境界条件の指定なし) |
| 初期 | 水深 H = 1 m に、x₀ = 50 m の孤立波 $`\eta = a\,\mathrm{sech}^2 k(x - x_0)`$(a = 0.1 m、$`k = \sqrt{3a/(4H^3)}`$ = 0.274 /m)と流速 $`u = c\eta/(H + \eta)`$(c = 3.283 m/s)、v = 0。user routine `wave_solitary`(`src/user_initial.f90` の `solitary_profile`) |
| 計算 | Δt = 0.02 s(クーラン数の最大 0.29)、60 s。適応的ルンゲクッタ、`f_hcap_upwind = 0` |
| 非静水圧補正 | 1 層(`f_nonhydrostatic = 1`、$`\beta = h^2/4`$)、CG(`nh_solver = 2`)、`nh_tol = 1e-6`。活性集合は使わず、全セルで解く |
| 出力 | `Log.txt` 1 s ごと、水深の分布 `H00NN.txt` 5 s ごと、プローブ P1〜P3(x = 99.875・199.875・249.875 m)0.02 s ごと |

| 構成 | 違い | 回し方 | 判定 |
|---|---|---|---|
| `param.txt` | 上の表 | `./Run.sh` | `Log.txt` を reference と比べる |
| `param_h.txt` | 静水圧(`f_nonhydrostatic = 0`)、`f_hcap_upwind = 2`、出力 `result_h/` | `./encflow param_h.txt` | しない(対照) |
| `param_a.txt` | 活性集合(`f_nh_adaptive = 1`、`nh_margin = 8`)、出力 `result_a/` | `./encflow param_a.txt` | しない |

`param_h.txt` の `f_hcap_upwind = 2`(エッジの水深に上流側の水深を使う)は、静水圧の段波の先端に立つ 1 セル幅の
スパイクを避けるためで、[test/nhbreak](../nhbreak/README.md) と同じです(developer.md §68.7)。非静水圧の `param.txt` は
分散が前面を立てないので、既定の 0 のままです。

## 理論

**孤立波。** 弱い非線形と弱い分散の釣り合いを表す KdV 方程式[^kdv95]は、平坦な床の上を x の正の向きに進む波について
次のとおりで、$`\gamma = 1/6`$ が水面波の分散の係数です。その孤立波の解は形を変えずに一定の速さで進みます。

```math
\eta_t + c_0\,\eta_x + \frac{3c_0}{2H}\,\eta\,\eta_x + \gamma\,c_0 H^2\,\eta_{xxx} = 0,
\qquad
\eta = a\,\mathrm{sech}^2 k(x - ct),
\quad
k^2 = \frac{a}{8\gamma H^3},
\quad
c = c_0\Bigl(1 + \frac{a}{2H}\Bigr)
```

ここで $`c_0 = \sqrt{gH}`$ です。$`\gamma = 1/6`$ では $`k^2 = 3a/(4H^3)`$ で、初期の波形はこの幅を使います。速さは
$`c = \sqrt{g(H+a)}`$ と比べます($`c_0(1 + a/(2H))`$ と $`a/H`$ の 1 次まで同じ。a/H = 0.1 で 0.11 % 違う)。流速
$`u = c\eta/(H+\eta)`$ は、形を変えずに進む波の連続式 $`hu = c\eta`$ から決まります。

**1 層モデルの孤立波。** 1 層の非静水圧補正の線形の分散関係 $`\omega^2 = gHk^2/(1 + (kH)^2/4)`$[^sz03] を展開すると
$`\omega \approx c_0 k\,(1 - (kH)^2/8)`$ で、分散の係数は $`\gamma = 1/8`$ です(厳密な $`\omega^2 = gk\tanh kH`$[^dd91] は
$`1 - (kH)^2/6`$)。KdV の近似では、同じ高さの 1 層モデルの孤立波は $`k^2 = a/H^3`$ で、幅が $`\sqrt{4/3}`$ 分の 1 に狭く
なります。そのため初期の波形は 1 層モデルの孤立波ではなく、形を変えながら進みます。KdV の初期値問題は逆散乱法で
解けて、初期の $`a\,\mathrm{sech}^2 kx`$ が最後に残す孤立波の高さは、次の $`s`$ から決まります[^dj89]。

```math
s(s+1) = \frac{1}{3\gamma} = \frac{8}{3},
\quad
s = 1.208,
\qquad
\frac{a_1}{a} = 6\gamma s^2 = 1.094,
\qquad
\frac{a_2}{a} = 6\gamma (s - 1)^2 = 0.032
```

先頭の孤立波は高さ 1.094 a へ高く・狭くなり、高さ 0.032 a の第 2 の孤立波と分散する波が後ろに残ります。この見積もりは
KdV の古典的な結果を 1 層モデルの分散の係数に当てはめた ENCflow 独自のもので、モデルの式そのものを解いたものでは
ありません。

**静水圧では。** 分散がないので、水深の大きい波頂ほど速く進み($`\sqrt{gh} + u`$)、前面が切り立って段波になります。
段波の先端で数値的にエネルギーを失い、波頂は下がります。

**比べる量。** `Solitary.py` は 5 s ごとの水深の分布 `H00NN.txt` の 17 行目から、波頂の位置 $`x_c`$(最大のセル $`i`$ と
両隣の 3 点の放物線で補間)と高さ $`a(t)`$ を求め、5〜60 s の $`x_c`$ の最小二乗の傾きを速さ $`c_{\rm fit}`$ とします。
60 s の波形は、初期の波形を波頂の移動量 $`s_x`$ だけずらしたものと、波頂の前後 15 m で比べます。

```math
x_c = x_i + \frac{\eta_{i-1} - \eta_{i+1}}{2(\eta_{i-1} - 2\eta_i + \eta_{i+1})}\,\Delta x,
\qquad
\frac{\mathrm{RMS}}{a_0} = \frac{1}{a_0}\sqrt{\frac{1}{N}\sum_{\lvert x_j - x_c\rvert < 15\,\mathrm{m}}\bigl(\eta(x_j, 60) - \eta(x_j - s_x, 0)\bigr)^2}
```

後続波は、60 s の波頂の後ろ 15〜60 m の $`\lvert\eta\rvert`$ の最大を $`a_0`$ で割った値です。$`a_0`$ は初期の 17 行目の
最大(0.0999 m。波頂 x₀ = 50 m がセルの境にあるので a より 0.1 % 低い)です。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`\eta`$, $`h`$, $`u`$ | 水位の上昇($`h - H`$)、水深、x 方向の流速 | m, m, m/s |
| $`H`$, $`g`$ | 静水の水深(1)、重力加速度(9.8) | m, m/s² |
| $`a`$, $`a_0`$, $`a(t)`$ | 孤立波の振幅(0.1)、初期の 17 行目の波頂の高さ、時刻 t の波頂の高さ | m |
| $`k`$ | 孤立波の幅の係数 | 1/m |
| $`c`$, $`c_0`$, $`c_{\rm fit}`$ | 孤立波の速さ、$`\sqrt{gH}`$、計算の波頂の速さ | m/s |
| $`\gamma`$ | 分散の係数(水面波 1/6、1 層モデル 1/8) | — |
| $`s`$, $`a_1`$, $`a_2`$ | 逆散乱の固有値の量、先頭と第 2 の孤立波の高さ | —, m, m |
| $`\beta`$ | $`h^2/4`$(1 層モデルの係数) | m² |
| $`x_c`$, $`s_x`$ | 波頂の位置、0〜60 s の波頂の移動量 | m |

## 判定

`Run.sh` が、`result/Log.txt` の数値を `reference/Log.txt` の同じ位置の数値と比べます。$`a`$ は計算、$`b`$ は reference の
値、$`q`$ はその数値の印字の最終桁です。比べる数値のすべてが次を満たし、時刻などの数値でない項目と行・列の数が
一致すれば合格です。

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) \le 1
```

許容の 1 桁(`ULP=1`)は `Run.sh` が逐次でも指定します。4 列目の Runge は比べません(`SKIPCOLS=4`)。`param.txt` が
`reference/param.txt` と(コメントと空白を除いて)違うときは、比較できないとして止めます。`Run_MPI.sh N` は、N ランク
(既定 2)の計算を同じ逐次の reference と同じ条件で比べます。速さ・高さ・波形と理論の比較は判定に含みません
(`Solitary.py` と `Fig.py` で見る)。

## 結果

![結果: 水面の推移・60 s の波形・波頂の高さ・波頂の位置・reference との差](figs/profiles.png)

**図 2** (a) 17 行目の水面を初期の高さで割ったもの(0・20・40・60 s)と、初期の波形を理論の速さで動かしたもの(破線)。
(b) 60 s の波形の拡大。破線は初期の波形を波頂の移動量だけずらしたもの、点線は同じ高さの 1 層モデルの孤立波
($`k^2 = a/H^3`$)。黄色の帯が波形の RMS 差を求める区間、灰色の帯が後続波の区間です。(c) 波頂の高さ。線は `Log.txt` の
`h_max`(1 s ごと)、丸は 17 行目、四角は壁に接する行(5 s ごと)。(d) 波頂の位置の、理論の速さで進む位置からの
ずれ。(e) 判定の値: `Log.txt` の列ごとの、reference との差の最大(印字の最終桁の数)。灰色の帯が許容、白抜きは
比べない列です。

| 量 | この計算 | 比べる値 | 差 |
|---|---:|---:|---:|
| `Log.txt` の reference との差 | 0 桁(61 行。比べない Runge の列は 7 行が 1 桁) | 許容 1 桁 | 合格(`PASS: result/Log.txt (within tolerance)`) |
| 波頂の速さ $`c_{\rm fit}`$ | 3.2878 m/s | $`\sqrt{g(H + a_0)}`$ = 3.2831 m/s | +0.14 % |
| 60 s の波頂の高さ $`a/a_0`$ | 1.076 | 1 層の KdV の先頭の孤立波 1.094 | −1.6 % |
| 60 s の波形の RMS 差 ÷ $`a_0`$ | 0.033 | 0(形を保つ) | |
| 後続波 ÷ $`a_0`$ | 0.036 | 1 層の KdV の第 2 の孤立波 0.032 | |
| 壁に接する行の波頂 ÷ 17 行目 | 0.976(60 s) | 1(y に一様) | −2.4 % |
| 領域の平均水深 S | 61 行とも 1.00243432247780 m | 一定 | 0 |
| CG の反復 | 平均 29・最大 30 回/ステップ | 上限 500 | 収束しないステップ 0 |

`Run.sh` の外の構成は、`./encflow param_h.txt` などで回して `python3 Solitary.py` で同じ量を出します(判定しない)。
`param_a.txt`・`param_h.txt` のほかは、`param.txt` に下の行を足すか書き替えた構成です。

| 構成 | ファイル・変えた行 | $`c_{\rm fit}/c_{\rm th}`$ | 60 s の $`a/a_0`$ | RMS 差 ÷ $`a_0`$ | 後続波 ÷ $`a_0`$ | CG の反復(平均・最大) | CPU |
|---|---|---:|---:|---:|---:|---:|---:|
| 非静水圧(`Run.sh`) | `param.txt` | 1.0014 | 1.076 | 0.033 | 0.036 | 29・30 回 | 4 分 11 秒 |
| 活性集合 | `param_a.txt`(`f_nh_adaptive = 1`) | 1.0014 | 1.076 | 0.034 | 0.036 | 29・30 回 | 4 分 10 秒 |
| 底面勾配項(Version 2) | `f_nh_slope = 1` | 1.0017 | 1.070 | 0.032 | 0.034 | 54・55 回 | 5 分 1 秒 |
| 幅 2 m(8 行) | `ly = 2.0`・`ny = 8`・プローブの行 4 | 1.0029 | 1.118 | 0.047 | 0.054 | 26・27 回 | 52 秒 |
| 静水圧 | `param_h.txt`(`f_nonhydrostatic = 0`) | 1.0281 | 0.864 | 0.324 | 0.225 | — | 3 分 17 秒 |

- **速さ。** 波頂は 60 s で 197.4 m 進み、理論の速さより 0.40 m(1.6 セル)先にあります(図 2 (d))。速さは高さとともに
  増えるので、60 s の高さ 1.076 $`a_0`$ の $`\sqrt{g(H+a)}`$ は +0.35 % で、計算の +0.14 % は初期の高さと 60 s の高さの
  理論の間にあります。
- **形。** 波頂は高くなり続け(60 s で 1.076 倍。`Log.txt` の `h_max` は 60 s でも 1 s に 0.0001 m ずつ上がる)、1 層の KdV の
  見積もり 1.094 倍に近づく途中です。60 s の波形に sech² を当てはめた幅の係数は 0.305 /m で、同じ高さの KdV の孤立波
  (0.284 /m)と 1 層モデルの孤立波(0.328 /m)の間にあり、狭くなる途中です(派生量)。後ろに残る波(0.036 $`a_0`$)は、
  見積もりの第 2 の孤立波(0.032 a)と同じ程度です。
- **壁に接する行。** 壁に接する行の波頂は、17 行目より 2.4 % 低く(5〜60 s で 0.976〜0.980 倍)、2 行目は 0.996〜0.998 倍
  です(図 2 (c))。静水圧の構成では 1.000〜1.004 倍なので、非静水圧の補正が壁の行で波を低くしています。
  `Solitary.py` とプローブは中央の行を読むので、表の速さ・高さ・波形には入りません。壁ぎわの行で非静水圧の波が低く
  なることは、[未了の作業 00af](../../docs/handoff/00af.md) で調べています。
- **静水圧。** 前面の水面勾配が 20 s で初期の 7 倍(0.14)になり、波頂は 18 s ごろに一度 1.16 $`a_0`$ まで上がってから
  (`Log.txt` の `h_max`)、60 s で 0.86 $`a_0`$ に下がります。速さは +2.8 %、波形の RMS 差は 32 % です。
- **活性集合。** 非静水圧を解くセルは平均 53 % で、全域で解く計算との差は、`Log.txt` で印字の最終桁 1 つ(0.0001)、
  プローブの水位で 5×10⁻⁵ m 以内です。この大きさの領域では反復の節約が判定の手間と相殺し、CPU 時間は同じです。
- **底面勾配項(Version 2)。** 平坦な床でも、圧力の項 $`(\phi/h)\nabla(h + 2z_b)`$ のうち水面の傾きの分が残るので、
  結果は Version 1 と少し違います(60 s の波頂 1.070 $`a_0`$、RMS 差 0.032。式は[解説](../../docs/users_guide/nonhydrostatic.md) §7)。
  CG は勾配の項を Picard 反復で右辺に回すので、反復が約 2 倍になります。Jacobi(`nh_solver = 1`)と組み合わせると、
  最初のステップで浮動小数点の例外(ゼロ除算か桁あふれ)で止まります(`src/m_swflow_enc_nh.f90` の、右辺と対角を
  組み立てる所。[test/nhwave_nh](../nhwave_nh/README.md) の水槽でも同じ)。原因は調べていません。

## 限界

- 確かめるのは a/H = 0.1・平坦な床・Δx = H/4 の 1 つの孤立波です。浅くなる床の上の分裂は
  [test/nhshelf](../nhshelf/README.md)、砕ける波の遡上は [test/nhbreak](../nhbreak/README.md)、段差から分かれる波の列は
  [test/nhbore](../nhbore/README.md) で確かめます。時間刻みと格子の幅を変えた収束は、この検定では確かめていません。
- 1 層モデルの分散の係数は 1/8 で、水面波の 1/6 より小さいので、同じ高さの孤立波は KdV の近似で $`\sqrt{4/3}`$ 分の 1 に
  狭くなります。実験の孤立波(KdV 型の波形)を与えると、計算の中で高さが数 % 変わり、小さな波を後ろに残します。
- 壁に接する行の波は、中央の行より低くなります(結果の節)。壁の行の割合が大きい狭い水路では、中央の行の波にも
  効きます。幅 2 m(8 行)の水路では、60 s の中央の行の波頂が 1.118 $`a_0`$、速さが +0.29 %、波形の RMS 差が 0.047 で、
  幅 8 m(1.076・+0.14 %・0.033)より 1 層の孤立波からのずれが大きくなります(壁の行は中央の行の 0.977〜0.982 倍。
  結果の節の表)。
- 判定は `Log.txt` の 1 秒ごとの領域の値(平均水深と、水深・流速の最大)だけで、速さ・形は判定しません。

## 実行

```
make
./Run.sh            # 逐次(1 スレッドで CPU 約 4 分)。Log.txt を reference と比べる(ULP = 1、Runge 列を除く)
./Run_MPI.sh 2      # MPI(2 ランク)
python3 Fig.py      # 図 1・図 2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
./encflow param_h.txt && ./encflow param_a.txt   # Run.sh の外の構成(判定しない。それぞれ CPU 約 3・4 分)
python3 Solitary.py # result・result_h・result_a の速さ・高さ・波形の表
```

reference は、人間が結果を確かめてから `./Run.sh -u` で作り直します(CLAUDE.md の絶対規律 1)。CI では回しません。
`Fig.py` は `Run.sh` の結果だけを読み、`Solitary.py` の `load`・`analyze` を使います。

| ファイル | 内容 |
|---|---|
| `param.txt` | 回帰の構成(非静水圧、60 s) |
| `param_h.txt`・`param_a.txt` | 静水圧・活性集合の構成(判定しない) |
| `Run.sh`・`Run_MPI.sh` | 実行と、reference との比較 |
| `reference/` | 比べる相手の `Log.txt`・`param.txt` と、ビルドの記録(`env/`) |
| `Solitary.py` | 波頂の位置・高さ、速さ、波形の RMS 差、後続波の表 |
| `Fig.py` | 図 1・図 2 |
| `result/` | 計算結果(`Log.txt`、水深の分布 `H00NN.txt` と時刻 `FILENUMBER.csv`、プローブ `probes/`)。CG の反復の数は `Screen.log` の末尾 |

## 関連文書

- [非静水圧補正の解説](../../docs/users_guide/nonhydrostatic.md) §1(周波数分散)・§2(1 層モデルの式と分散関係)・§5(活性集合)・§7(底面勾配項)
- [浅水方程式の入門](../../docs/users_guide/shallow_water.md) §10(静水圧近似の限界)
- developer.md §69.3(この検定の記録)・§69.2(活性集合)・§69.5(底面勾配項)・§68.7(`f_hcap_upwind = 2`)
- [test/nhwave_nh](../nhwave_nh/README.md)(線形の定在波)・[test/nhbore](../nhbore/README.md)・[test/nhshelf](../nhshelf/README.md)・
  [test/nhbreak](../nhbreak/README.md)・[test/nhcurrent](../nhcurrent/README.md)
- [未了の作業 00af](../../docs/handoff/00af.md)(壁ぎわの行で非静水圧の波が低い)

## 参考文献

[^kdv95]: Korteweg, D. J. and de Vries, G. (1895): On the change of form of long waves advancing in a rectangular canal, and on a new type of long stationary waves. *Philosophical Magazine*, Series 5, 39, 422–443.
[^sz03]: Stelling, G. S. and Zijlema, M. (2003): An accurate and efficient finite-difference algorithm for non-hydrostatic free-surface flow with application to wave propagation. *Int. J. Numer. Meth. Fluids*, 43, 1–23.
[^dd91]: Dean, R. G. and Dalrymple, R. A. (1991): *Water Wave Mechanics for Engineers and Scientists*. World Scientific, Singapore.(水面の波の分散関係と、浅水・深水の区分)
[^dj89]: Drazin, P. G. and Johnson, R. S. (1989): *Solitons: An Introduction*. Cambridge University Press, Cambridge.(KdV 方程式の逆散乱法と、sech² の初期値が残す孤立波)
