# test/avalanche — 流れ型雪崩(等価流体 Voellmy + 速度比例連行)の連行・停止の保存則と、一様な斜面の連行と運動量

[English](en/README.md)

土砂流動モデルを援用した流れ型雪崩の構成(Voellmy の等価流体 `f_dbres = 4`、走路の雪を削り込む速度比例連行
`f_dbed = 4`、停止 `f_dbstop = 1`)で、発生区の雪が走路の雪を取り込んで成長し、遷緩点の下で止まって堆積する過程を、
固体の台帳と共動更新の保存則で確かめます(構成 1。成長と停止の量は解析解と比べず、働いたことを判定します)。
一様な斜面の一斉発生(構成 2〜5)では、連行の選択子(取り込んだ雪の運動量 `f_dbmom`、Hungr の則 `f_dbed = 5`、
連行する流動深の下限 `db_hent`)の流速と流動深を、時間だけの常微分方程式の解と比べます。雪への読み替えと設定の型は
ユーザーガイドの[適用例の雪崩(流れ型)](../../docs/users_guide/geomorph_applications.md#5-雪崩流れ型)、連行則は
[混合体流動](../../docs/users_guide/massflow.md) §3 にあります。

構成 1 では、連行した雪の固体が放出した固体の 1.99 倍になり(雪崩は放出量の 2.99 倍)、60 s までに全量が止まって
遷緩点の前後に堆積し、固体の台帳は 1.6 × 10⁻¹⁴ m³ で閉じます。構成 2〜5 では、8 秒後の流速と流動深が解に 0.42 % 以内で
一致します。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 構成 1 の平面と縦断(発生区・走路の雪・遷緩点)、構成 2〜5 の平面と断面(動き出す雪と連行できる雪)](figs/setup.webp)

**図 1** (a)・(b) 構成 1。勾配 0.4 の斜面が x = 30 m の遷緩点で平坦につながり、全域に厚さ 0.5 m の走路の雪があります。
発生区(濃い青)の雪は t = 1 s に流動化します。(c)・(d) 構成 2〜5。勾配 0.5 の一様な斜面の全面で厚さ 0.5 m の雪が
t = 0 に一斉に動き出し、下の厚さ 3 m の雪を取り込みます。点は解と比べる中央のセル、破線の枠は構成 5 の連行なしを
判定する範囲です。

雪崩は土砂流動モデルの援用なので、モデルの量を雪に読み替えます: 土層厚 sd = 走路の連行できる雪の厚さ、
土砂の柱状量 hs = 流動中の雪の実質の体積、標高 z = 雪面込みの標高(z − sd が地山)、`fluv_porosity` λ = 雪の空隙率
(0.1 で C* = 0.9、hs ≈ 雪の厚さ)、崩壊深 D = 発生区の破断深。

| 項目 | 構成 1(`param.txt`) |
|---|---|
| 領域・格子 | 60 m × 20 m、60 × 20 セル(Δx = 1 m)。四辺は壁 |
| 地形 | `slope_break`(tanθ = 0.4 の斜面 → x = 30 m から平坦。`f_gravity_correction = 2`) |
| 雪 | 走路の雪 sd₀ = 0.5 m(全域。z は雪面込み)、空隙率 λ = 0.1 |
| 発生区 | 破断深 D = 0.5 m を i = 3〜10、j = 8〜13 の 48 セルに与え(`make_init.py` → `dbinit.txt`)、t = 1 s に一斉に流動化。キャリアの水 `db_relsat = 0.15` |
| 抵抗則 | Voellmy(`f_dbres = 4`)μ = 0.2、ξ = 1500 m/s² |
| 連行 | 速度比例(`f_dbed = 4`)δe = 0.05(V = 5 m/s で雪面が 0.25 m/s 下がる)。濃度 C ≥ `db_cmin` = 0.02 の密な流動体のセルだけ |
| 停止 | 低速の凝集 `f_dbstop = 1`(`db_vstop = 0.05` m/s、`db_wstop = 0.1`。止まった雪は雪面 z に固定) |
| 時間・出力 | dt = 0.02 s、60 s。判定は終了時の `save/state.dat` |

| 構成 | 設定ファイル | 連行 | 取り込んだ雪の運動量 | 判定 |
|---|---|---|---|---|
| 1 | `param.txt` | 速度比例 δe = 0.05 | 数えない(既定) | (1)〜(5) |
| 2 | `param_sh0.txt` | 速度比例 δe = 0.02 | 数えない(`f_dbmom = 0`) | (a)(b) |
| 3 | `param_shm.txt` | 同上 | 数える(`f_dbmom = 1`) | (a)(b)、リスタート |
| 4 | `param_shh.txt` | Hungr の則(`f_dbed = 5`、`db_er` = 0.02 /m) | 数える | (a)(b)(c) |
| 5 | `param_sht.txt` | 速度比例 + 連行する流動深の下限 `db_hent` = 0.6 m(流動深 0.5 m なので連行しない) | 数える | (a)(b)(d) |

構成 2〜5 は、600 m × 40 m(300 × 20 セル、Δx = 2 m。四辺は壁)の勾配 S = 0.5 の一様な斜面です(入力は
`make_init.py sheet` が作る)。キャリアは雪と一緒に授受し(`f_dbwet = 1`、`db_satbed = db_relsat = 1`)、流動深を
解と比べるので停止・堆積は切ってあります(`f_dbstop = 0`)。μ = 0.2、ξ = 1500 m/s²、`f_gravity_correction = 2`、
dt = 0.005 s、8 秒で、8 秒の流速 u と流動深 h_t = h + hs を出力します。`param_shm1.txt`・`param_shm2.txt` は、
構成 3 を 4 秒で保存して復元する組です。

## 理論

**等価流体と連行。** 流れの抵抗は Voellmy の則[^voellmy55]の減速度で、連行は雪面の低下速度 $`E`$ として与えます。

```math
a = g_e\,\mu + \frac{g_e\,\lvert\mathbf{V}\rvert^2}{\xi\,h_t},
\qquad
E_4 = \delta_e\,\lvert\mathbf{V}\rvert,
\qquad
E_5 = E_r\,h_t\,\lvert\mathbf{V}\rvert
```

$`E`$ の添字は `f_dbed` の値です。速度比例連行は雪崩の実務のモデル RAMMS の連行則と同じ形で[^christen08]、Hungr の則[^hungr95][^qiao23]では
流動深が進んだ距離に対して指数的に増えます。流動深が `db_hent` 未満のセルは連行しません。`f_dbmom = 1` は、
取り込んだ雪を静止から流速まで加速する分を、減速 $`-\mathbf{V}E/h_t`$ として数えます[^sailer08][^fischer15][^avaframe]。

**構成 1 の保存則。** 連行した雪は sd と z を同じだけ下げ(地山 z − sd は動かない)、流動中の雪 hs に加わります。
止まった雪は hs から z と sd へ戻ります。どちらも固体の体積を保つので、初期の雪面 $`z_0`$ と雪の厚さ $`s_{d0}`$ に対して

```math
\sum h_s + (1-\lambda)\sum (z - z_0) = 0,
\qquad
s_d - s_{d0} = z - z_0
```

が成り立ちます(和は全セル)。成長の大きさと止まる位置には解析解がないので、連行が働いたこと・成長したこと・
止まったことを、緩いしきい値で判定します。

**構成 2〜5 の常微分方程式。** 一様な斜面の全面が一斉に動くと、流れに沿う変化がないので、中央の流速 $`u`$(水平)と
流動深 $`h_t`$(鉛直)は時間だけの式に従います(`f_gravity_correction = 2` の斜面に沿う抵抗の形。ENCflow 独自の整理)。

```math
\frac{du}{dt} = g\cos^2\theta\,(S-\mu) - \frac{g\,u^2}{\xi\,h_t\cos^2\theta} - m\,\frac{u\,E}{h_t},
\qquad
\frac{dh_t}{dt} = E,
\qquad
\cos^2\theta = \frac{1}{1+S^2}
```

$`m`$ は `f_dbmom`(0・1)、$`E`$ は $`\delta_e u`$(構成 2・3)、$`E_r h_t u`$(構成 4)、0(構成 5)です。最後の項が、
取り込んだ雪を加速する分です。取り込む雪は間隙水ごと(かさの体積で)加わるので、$`h_t`$ は雪面の低下と同じ速さで
増えます。Hungr の則では $`dh_t/dx = E_r h_t`$ なので

```math
h_t = D\,e^{E_r x},\qquad x = \int_0^t u\,dt
```

です。`Check_sheet.py` はこの式を陽的 Euler 法(刻み 10⁻⁴ s)で 8 秒まで解きます。8 秒で取り込む雪は最大 1.3 m で、
連行できる雪(3 m)は尽きません。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`\mu`$, $`\xi`$ | Voellmy の摩擦係数、乱流係数 | —, m/s² |
| $`g`$, $`g_e`$ | 重力加速度(9.8)、有効重力 | m/s² |
| $`\mathbf{V}`$, $`u`$ | 流速、構成 2〜5 の中央の流速(水平) | m/s |
| $`h_t`$ | 流動深 $`h + h_s`$(鉛直) | m |
| $`E`$ | 雪面の低下速度(連行) | m/s |
| $`\delta_e`$, $`E_r`$ | 速度比例連行の係数、Hungr の則の成長率 | —, 1/m |
| $`S`$, $`\theta`$ | 斜面の勾配(0.5)、傾斜角 | —, rad |
| $`D`$ | 動き出す雪の厚さ(0.5) | m |
| $`\lambda`$ | 雪の空隙率(0.1) | — |
| $`z`$, $`z_0`$, $`s_d`$, $`s_{d0}`$ | 雪面込みの標高、その初期値、連行できる雪の厚さ、その初期値 | m |
| $`m`$ | 取り込んだ雪の運動量を数えるか(`f_dbmom`) | — |

## 判定

**構成 1**(`Check_avalanche.py save`)。終了時の `save/state.dat` を読みます。放出した固体は
$`M_r = (1-\lambda)\,D \times 48`$ = 21.6 m³、連行した固体は発生区の外で雪が減ったセルの
$`M_e = (1-\lambda)\sum (s_{d0} - s_d)`$ です。

**1. 固体の台帳。** 全セルの和で

```math
\Bigl\lvert \sum h_s + (1-\lambda)\sum (z-z_0) \Bigr\rvert < 10^{-9}
```

**2. 共動更新。** 全セルで

```math
\max \bigl\lvert (s_d - s_{d0}) - (z - z_0) \bigr\rvert < 10^{-10}\ \mathrm{m}
```

**3. 連行の活性。** 発生区の外で x < 30 m の斜面のセルの $`\min (s_d - s_{d0}) < -0.05`$ m。

**4. 成長。** $`M_e > 0.2\,M_r`$。

**5. 停止。** 流れに残る雪の割合 $`\sum h_s/(M_r + M_e) < 0.3`$。

(1)〜(3) は台帳・共動更新・連行が働くこと、(4) は雪崩が育つこと、(5) は 60 s までにほぼ止まることを見ます。

**構成 2〜5**(`Check_sheet.py`)。中央のセル (150, 10) の 8 秒の u(`result_sh*/u0001.bil`)と
h_t = h + hs(`save_sh*/state.dat`)を、常微分方程式の解 $`u_{ode}`$・$`h_{ode}`$・$`x_{ode}`$ と比べます。
(a)(b) は 4 構成すべてで判定します。

**a. 流速と流動深。**

```math
\left\lvert \frac{u}{u_{ode}} - 1 \right\rvert < 0.01,
\qquad
\left\lvert \frac{h_t}{h_{ode}} - 1 \right\rvert < 0.01
```

**b. 固体の台帳。** 初期の雪の量に対して($`N`$ = 6000 は全セルの数)

```math
\Bigl\lvert \sum h_s + (1-\lambda)\sum (z-z_0) \Bigr\rvert < 10^{-9}\,(1-\lambda)(D+3)\,N
```

**c. 体積の成長**(構成 4)。

```math
\left\lvert \frac{\ln(h_t/D)/E_r}{x_{ode}} - 1 \right\rvert < 0.01
```

**d. 連行しない**(構成 5)。i = 100〜200 の全行で $`\max \lvert s_d - 3 \rvert < 10^{-12}`$ m(動き出した 0.5 m を除いた
残りの雪の厚さが、連行できる層の厚さのまま)。

**リスタート**(`Run.sh`)。構成 3 を 4 秒で保存して復元した組の最後の保存(`state.dat`・`swflow_enc.dat`・
`f_dbmom = 1` の私有ファイル `geomorph_debris.dat`)が、通しの計算の保存と `cmp` でビット一致すること。

すべて満たせば `=== avalanche check PASS ===` を出し、終了コード 0 で終わります。reference との比較はしません。

## 結果

![結果: 構成 1 の連行された雪の厚さ、雪面の変化、縦断、固体の台帳と判定](figs/avalanche.webp)

**図 2** 構成 1 の 60 s。(a) 連行された雪の厚さ(発生区の外。斜線が発生区)。(b) 雪面の変化(青: 削られた、
赤: 堆積)。(c) 全行平均の縦断。雪面の変化と連行できる層の変化の 2 本が重なるのは、共動更新(判定 (2))そのものです。
(d) 固体の台帳と、判定 (4)・(5) のしきい値(黒の縦線)。

| 判定 | 値 | しきい値 |
|---|---|---|
| (1) 固体の台帳 | 1.6 × 10⁻¹⁴ m³ | < 10⁻⁹ |
| (2) 共動更新 | 3.7 × 10⁻¹⁴ m | < 10⁻¹⁰ m |
| (3) 走路の min(sd − sd₀) | −0.446 m(層の厚さ 0.5 m の 89 %) | < −0.05 m |
| (4) 連行 / 放出 | 43.0 / 21.6 = 1.99 | > 0.2 |
| (5) 残っている hs の割合 | 0.000 | < 0.3 |

- **成長と停止。** 雪崩は放出量の 2.99 倍に育ち、60 s で流れている雪は残りません。全行平均の縦断で堆積が
  5 mm を超えるのは x = 26〜43 m で、最大の堆積は 0.586 m(x = 36.5 m)です。走路の脇にも薄い堆積が残ります
  (10 cm を超える堆積は x = 5 m から)。
- **削り込み。** 列ごとの削られた深さの最大は x = 14.5・19.5・24.5・28.5 m で 0.43・0.38・0.23・0.13 m と、斜面の
  下ほど浅くなります。1 cm を超えて削られた行は x = 14.5・19.5 m で 10 行で、発生区の幅(6 行)より広がります。
- **成長の量は数値の選択子で変わる。** 移流・開口・物質の運び方の選択子を 1 つずつ既定から変えて構成 1 を回すと(Run.sh に
  入れていない計算)、連行 / 放出は `f_dry_head_cap = 2` で 2.82、`f_advection_bend = 1` で 2.49、
  `f_opening_dynamic = 0`・1 で 2.29、`f_advection_lateral = 1` で 2.02、`f_advection_donor = 3`・`f_dry_head_cap = 3` で
  1.99、`f_scalar_flux = 0` で 1.96 です。判定 (4) のしきい値 0.2 はこの幅より十分小さく、成長の量そのものは確かめていません。

![結果: 構成 2〜5 の中央の流速と流動深の時間変化(常微分方程式の解と 8 秒の計算)、解からのずれと許容、中央の行の流速の縦断](figs/sheet.webp)

**図 3** 構成 2〜5。(a)・(b) 中央のセルの流速と流動深。線が常微分方程式の解(線の形が構成)、点が 8 秒の計算です。
(c) 8 秒の解からのずれ(判定 (a)・(c))と許容 ±1 %。(d) 中央の行の流速の縦断を解で割ったもの。

| 構成 | u (m/s) 計算 / 解 | 差 | h_t (m) 計算 / 解 | 差 | 固体の台帳 / 初期の雪 |
|---|---|---|---|---|---|
| 2 速度比例、運動量を数えない | 14.260 / 14.301 | −0.28 % | 1.752 / 1.759 | −0.38 % | 9.0 × 10⁻¹⁵ |
| 3 速度比例、運動量を数える | 9.309 / 9.328 | −0.21 % | 1.433 / 1.438 | −0.29 % | 1.4 × 10⁻¹⁶ |
| 4 Hungr の則、運動量を数える | 8.819 / 8.828 | −0.10 % | 1.293 / 1.299 | −0.42 % | 1.6 × 10⁻¹⁴ |
| 5 流動深の下限(連行しない) | 10.989 / 11.001 | −0.11 % | 0.500 / 0.500 | 0.00 % | 0 |

- **運動量。** 取り込んだ雪を加速する分を数えると(構成 3)、8 秒の流速は 14.26 m/s から 9.31 m/s に下がり、
  運動量を保存する解に合います。数えない既定(構成 2)は、その項のない解に合います。
- **Hungr の則。** 構成 4 の ln(h_t/D)/E_r は 47.52 m で、進んだ距離の解 47.73 m との差は −0.44 % です。
- **連行の下限。** 構成 5 は流動深が下限 0.6 m に届かないので、中央部の雪の厚さは 3 m のまま(変化 0)です。
- **ずれの向き。** 流速・流動深とも、計算は解より 0.10〜0.42 % 小さく出ます(構成 5 の流動深を除く)。
  原因は切り分けていません。中央の行の流速が解に 1 % 以内の範囲は、上流端の壁から x = 75〜95 m 以降、下流端の
  壁の手前 11〜13 m までで、中央のセル(x = 299 m)は両端の影響を受けません。
- **リスタート。** 構成 3 の組の 3 つの保存ファイルは、通しの計算とビット一致します。

## 限界

- 構成 1 の成長の量と止まる位置は解析解と比べず、数値の選択子で 1.96〜2.82 倍に変わります(結果の節)。雪崩の
  実事例の到達範囲との突き合わせはしていません。
- 構成 1 の成長と削り込みは、丸めの入り方に敏感です。`-Ofast` のビルド(`make.inc` の `OPT = fast`)では、連行 / 放出が
  2.01(既定のビルドは 1.99)、x = 19.5・24.5 m の削られた深さの最大が 0.39・0.26 m(同 0.38・0.23 m)になります。
  判定はどちらのビルドでも合格です。
- 煙型雪崩は扱いません。発生は破断深を与えるシナリオで、衝撃圧は雪の密度で換算します
  ([適用例の雪崩](../../docs/users_guide/geomorph_applications.md#5-雪崩流れ型))。積雪の計算(SWE)とは結合せず、
  SWE から sd への変換は前処理です。
- 構成 2〜5 は流れに沿う変化のない一様な斜面だけで、流れの縁の薄い流れが雪を取り込んで横へ広がる性質
  ([混合体流動](../../docs/users_guide/massflow.md) §3)は確かめていません。沢を下る雪崩の走路の雪の量・
  移動限界水深・格子への依存は [examples/snow_avalanche](../../examples/snow_avalanche/README.md) にあります。
- Voellmy の定常の等流の解析解は [test/volcano](../volcano/README.md) の構成 1、抵抗則を斜面に沿って評価した
  等流は [test/dbslope](../dbslope/README.md) で確かめます。

## 実行

```bash
make
./Run.sh          # 入力の生成 → 構成 1〜5 とリスタートの組を実行 → 判定。1 スレッドで約 3 分以下
./Run_MPI.sh 2    # MPI(N ランク、既定 2)で同じ計算と判定 → 保存を逐次と比べる
python3 Fig.py    # 図(figs/setup.webp・figs/avalanche.webp・figs/sheet.webp。英語版は python3 Fig.py en)
```

合否は `Check_avalanche.py`・`Check_sheet.py` とリスタートの `cmp` が決めます。`./Run.sh` は実行後の `save/` と
`save_sh0`・`save_shm`・`save_shh`・`save_sht` を `*_serial/` に複製し、`./Run_MPI.sh` は MPI の保存をそれとバイト
比較します(不一致は、既定のビルドでは判定・リスタートの比較と同じく不合格に数え、`make OPT=fast` のビルドでは警告だけ。
developer.md §172.2)。

| ファイル | 内容 |
|---|---|
| `make_init.py` | 構成 1 の発生区の破断深(標準出力 → `dbinit.txt`)、引数 `sheet` で構成 2〜5 の入力(`sheet_z.txt`・`sheet_sd.txt`・`sheet_dbinit.txt`) |
| `Check_avalanche.py` | 構成 1 の判定 (1)〜(5)(引数は保存のディレクトリ) |
| `Check_sheet.py` | 構成 2〜5 の判定 (a)〜(d) と常微分方程式の解 |
| `Fig.py` | 配置図と結果の図 |
| `save/`・`save_sh*/` | 終了時の状態(判定が読む)。`save_shmr/` はリスタートの組の保存 |
| `result/`・`result_sh*/` | 出力(構成 2〜5 は `.bil`)と `Log.txt` |
| `Screen.log` | 画面出力 |

## 関連文書

- [適用例の雪崩(流れ型)](../../docs/users_guide/geomorph_applications.md#5-雪崩流れ型) — 雪への読み替え、設定の型、限界
- [混合体流動](../../docs/users_guide/massflow.md) — Voellmy の則(§2)、速度比例連行・Hungr の則・連行する流動深の下限・取り込んだ質量の運動量(§3)
- developer.md §28.8(等価流体の構成と、雪崩への援用の設計)、§129(Hungr の則・連行する流動深の下限・取り込んだ質量の運動量)
- [test/volcano](../volcano/README.md)(Voellmy の等流の解析解)、[test/slide](../slide/README.md)(瞬時の流動化)、例題 [examples/snow_avalanche](../../examples/snow_avalanche/README.md)

## 参考文献

[^voellmy55]: Voellmy, A. (1955): Über die Zerstörungskraft von Lawinen. *Schweizerische Bauzeitung*, 73, 159–165, 212–217, 246–249, 280–285.
[^christen08]: Christen, M., Bartelt, P., Kowalski, J. and Stoffel, L. (2008): Calculation of dense snow avalanches in three-dimensional terrain with the numerical simulation program RAMMS. *Proc. International Snow Science Workshop 2008, Whistler*, 709–716. <https://arc.lib.montana.edu/snow-science/objects/P__8140.pdf>
[^hungr95]: Hungr, O. (1995): A model for the runout analysis of rapid flow slides, debris flows, and avalanches. *Can. Geotech. J.*, 32, 610–623. doi:10.1139/t95-063(連行則の形は Qiao ら 2023 の式 (14)・(15) による。原論文は未読)
[^qiao23]: Qiao, Z., Li, T., Simoni, A., Gregoretti, C., Bernard, M., Wu, S., Shen, W. and Berti, M. (2023): Numerical modelling of an alpine debris flow by considering bed entrainment. *Front. Earth Sci.*, 10, 1059525. doi:10.3389/feart.2022.1059525
[^sailer08]: Sailer, R. et al. (2008): *Ann. Glaciol.*, 48, 183–192. doi:10.3189/172756408784700707(SamosAT の連行。式 (14) が取り込んだ質量を加速する項)
[^fischer15]: Fischer, J.-T. et al. (2015): *J. Glaciol.*, 61(229), 875–888. doi:10.3189/2015JoG14J168(式 (2) の −(u/h)q̇ の項)
[^avaframe]: AvaFrame com1DFA の理論の文書(Entrainment の節)とアルゴリズムの文書。<https://docs.avaframe.org/en/latest/theoryCom1DFA.html>・<https://docs.avaframe.org/en/latest/com1DFAAlgorithm.html>(2026-11-25 閲覧。版 2.2.1)
