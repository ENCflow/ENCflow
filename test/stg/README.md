# test/stg — STG 格子(旧互換)の閉じた斜面の雨の保存と、対応しない設定での停止

[English](en/README.md)

STG 格子(`f_gridsystem = 1`)は、ENC 格子と比べるために残している旧互換の実装で、新しい機能には原則として
対応しない方針です(凍結。developer.md §7)。このケースは、閉じた斜面に降った雨の水量を、計算するセルに降った雨の
量と比べ、STG の連続式が水を保存することを確かめます。あわせて、STG が対応しない設定(領域マスク、海岸堤防、
ため池、ENC の設定ファイル、河道の設定ファイル、淡塩2層、MPI の 2 ランク以上)では初期化で止まることを確かめます。格子の説明は
[浅水流計算](../../docs/users_guide/swflow.md)の章にあります。

終わりの水量は雨の量 2508 m³ に相対誤差 1.2 × 10⁻⁸ で一致します(許容 10⁻⁵。float32 の出力の丸めの大きさ)。
reference は持たず、`Check_stg.py` と `Run.sh`・`Run_MPI.sh` が判定します。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 平面・縦断・STG の変数の置き方](figs/setup.webp)

**図 1** 配置。(a) 平面。40 × 24 セルの斜面が東へ勾配 0.02 で下ります。外周の 1 列(黒)は標高 20 m の壁で、
STG はそこを計算しません。破線の内側の 38 × 22 セルが計算するセルです。斜線は `p_stgmask.txt` の領域マスクが
外すセル(南東の隅の 5 × 5)です。水色の縦の列は `p_stgwall.txt` が海側にする列(i = 39)で、隣の陸のセルに天端
1.0 m の海岸堤防が立ちます。西寄りの水色の四角は `p_stgpond.txt` のため池(3 × 3 セル)です。(b) 縦断。どの行も
同じで、初めは乾いています。雨は計算するセルに一様に入ります。
(c) STG の変数の置き方。水深はセル中心、単位幅流量 M・N はセルの辺に置き、連結は東西南北の 4 方向です。

| 項目 | 値 |
|---|---|
| 領域 | 400 m × 240 m(40 × 24 セル、Δx = Δy = 10 m)。行 j は北から南へ数える |
| 地形 | 東へ下る勾配 0.02 の斜面(標高 7.6 m〜0.2 m)。外周の 1 列は標高 20 m の壁 |
| 境界 | 全辺不透過(既定)。外周の壁で閉じた器になる |
| 初期 | 乾いている(h = 0) |
| 雨 | 60 mm/h を全期間一定、全セル一様 |
| 計算 | [力学波](../../docs/users_guide/shallow_water.md)(`f_govequation = 0`)、粗度 n = 0.03、dt = 0.5 s |
| 計算時間 | 1800 s(30 分)。最後の出力で判定する |
| 出力 | 水深 H をテキストと float32 の bil で(`f_output_mode = 3`)。t = 0 と 1800 s |

入力と設定ファイルは `make_init.py` が作ります。構成は次のとおりです。

| 構成 | 違い | 判定の項目 |
|---|---|---|
| `p_stg.txt`(`./Run.sh`) | 領域マスクなし | 1〜5 |
| `p_stgmask.txt`(`./Run.sh`) | 領域マスク(`f_masktype = 1`)。南東の隅の 5 × 5 セルを外す | 6 |
| `p_stgwall.txt`(`./Run.sh`) | 海岸堤防。東端の計算する列(i = 39)を海側(`fn_seaside`)にし、一律の天端 1.0 m(`seawall0`)を与える | 6 |
| `p_stgpond.txt`(`./Run.sh`) | ため池。西寄りの 3 × 3 セル(i = 4〜6、j = 17〜19)に限界貯留高 0.05 m(`fn_rscap`)を与える | 6 |
| `p_stgenc.txt`(`./Run.sh`) | ENC の設定。`fn_enc = '-'` と、`&list_enc` の非静水圧補正(`f_nonhydrostatic = 1`)を与える | 6 |
| `p_stgchan.txt`(`./Run.sh`) | 河道の設定。`fn_channel = '-'` と、`&list_channel` の断面形(`p_sect_m = 1.0`)を与える | 6 |
| `p_stgsalt.txt`(`./Run.sh`) | 淡塩2層。`fn_salt = '-'` と、`&list_salt` の地表の塩水層だけ(`f_salt_gw = 0`)を与える | 6 |
| `p_stg.txt`(`./Run_MPI.sh N`、N ≥ 2) | MPI の 2 ランク以上 | 7 |
| 7 つとも(`./Run_MPI.sh 1`) | MPI の 1 ランク | 1〜6・8 |

## 理論

**連続式は保存形。** STG の水深の更新は、セルの 4 つの辺の流量の出入りと雨だけで書かれています(家屋の占有の
係数は、このケースでは 1 なので省きます)。

```math
h_{i,j}^{n+1} = h_{i,j}^{n}
- \frac{\Delta t}{\Delta x}\left(M_{i,j} - M_{i-1,j}\right)
- \frac{\Delta t}{\Delta y}\left(N_{i,j} - N_{i,j-1}\right)
+ r\,\Delta t
```

$`M_{i,j}`$ はセル $`(i,j)`$ と東の隣の間の辺、$`N_{i,j}`$ は南の隣との間の辺の流量で、隣り合う 2 つのセルが
同じ値を使います。出ていく流量がセルの水を超えるときは、その辺の流量を縮めてから水深を更新します。縮めた値も
両側のセルが共有するので、次の和の打ち消し合いは崩れません。

**水量の和。** 計算するセルの集まり $`C`$(i = 2〜39、j = 2〜23)で和を取ると、内側の辺の流量は符号を変えて
2 回ずつ現れて消え、$`C`$ の外周の辺だけが残ります。そこは標高 20 m の乾いた壁との境で、流量は 0 です。
残るのは雨だけなので、水量は時間に比例して増えます。

```math
V(t) = \Delta x\,\Delta y \sum_{(i,j)\in C} h_{i,j}(t) = r\,t\,\Delta x\,\Delta y\,(n_x-2)(n_y-2)
```

この構成では、30 分の雨の深さが 0.03 m、計算するセルが 38 × 22 = 836 個(83600 m²)なので、
$`V_{\mathrm{rain}} = 2508`$ m³ です。STG は外周の 1 列を計算しないので、そこには雨も入りません
(全 960 セルに入れば 2880 m³ です)。

**保存の精度の目安。** 和の打ち消し合いは式の上では厳密で、残るのは浮動小数点の丸めだけです。判定は float32 の
bil から水深を読むので、出力の丸め(相対 $`2^{-24} \approx 6 \times 10^{-8}`$)が誤差の目安です。1 セル分の雨が
漏れると相対誤差は $`1/836 \approx 1.2 \times 10^{-3}`$ なので、許容の $`10^{-5}`$ はその 1/100 より小さい値です。

**止める設定。** STG は計算範囲を海域の判別(`fn_sw`)の陸のセルで決め、領域マスクを読みません。マスクの外まで
計算してしまうので、領域の外のセルが 1 つでもあれば初期化で止めます。海岸堤防とため池は ENC 格子の機能で、STG の
運動量の式は堤防の天端を見ず、ため池の貯留(限界貯留高まで地表の水を取り込む)も STG にはありません。止めずに回すと、
堤防やため池がないのと同じ結果になります(このケースでは、水深の出力が `p_stg.txt` と完全に一致します。developer.md
§7.2)。ENC の設定(`fn_enc` の `&list_enc`)は ENC 格子の初期化だけが読むので、STG では非静水圧補正などを書いても
効きません(同じく、出力が `p_stg.txt` と完全に一致します。developer.md §7.3)。河道の設定(`fn_channel`)も ENC 格子の
機能で、STG の計算は堤防・河道幅・断面形・破堤・河道の移流項のどれも読みません(断面形だけを与えると、出力が
`p_stg.txt` と完全に一致します。developer.md §7.5)。淡塩2層(`fn_salt`)の地表の塩水層を流れに乗せる処理は ENC 格子の
流れの計算にだけあり、STG にはありません(止めずに回すと、地表の塩水層の重力流の最初のステップで異常終了しました。
developer.md §7.6)。また STG は MPI の帯の境界でハロを交換しないので、2 ランク
以上では帯の境界で水が失われます(止めずに回すと、このケースの水量が np = 2・4 で 24 %・43 % 減ります。
developer.md §7)。凍結の方針により、どれも対応させずに初期化で止めて知らせます。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`h_{i,j}`$ | セル (i, j) の水深 | m |
| $`M_{i,j}`$, $`N_{i,j}`$ | 東の辺・南の辺の単位幅流量 | m²/s |
| $`r`$ | 雨の強さ(60 mm/h) | m/s |
| $`\Delta x`$, $`\Delta y`$ | セルの大きさ(10) | m |
| $`\Delta t`$ | 時間刻み(0.5) | s |
| $`n_x`$, $`n_y`$ | 格子の数(40, 24) | — |
| $`C`$ | 計算するセルの集まり(外周の 1 列を除く 836 個) | — |
| $`V`$ | 計算するセルの水量 | m³ |
| $`V_{\mathrm{rain}}`$ | 計算するセルに降った雨の量(2508) | m³ |

## 判定

`Check_stg.py` は、最後の通常の出力(番号が 9000 未満の最後の `H????.bil`)から水深 $`h_{i,j}`$ を float32 で
読み、項目 1〜5 を判定します。項目 6〜8 は `Run.sh`・`Run_MPI.sh` が判定します。reference との比較はしません。

**1. 最後の出力が終わりの時刻。** `FILENUMBER.csv` に書かれたその出力の時刻 $`t_{\mathrm{last}}`$ を見ます。

```math
\left| t_{\mathrm{last}} - 1800 \right| < 10^{-6}\ \mathrm{s}
```

**2. 計算するセルの水量が雨の量に一致する。** $`V`$ は bil の水深の和に $`\Delta x\,\Delta y`$ を掛けた値です。

```math
\frac{\left| V - V_{\mathrm{rain}} \right|}{V_{\mathrm{rain}}} \le 10^{-5},
\qquad
V_{\mathrm{rain}} = \frac{60}{1000 \times 3600} \times 1800 \times 10^2 \times 38 \times 22
```

**3・4. 外周が乾いていて、水深が有限で負でない。** 外周の 1 列の水深がすべてちょうど 0 で、全セルの水深が有限で
0 以上であることを見ます。

```math
h_{i,j} = 0 \quad ((i,j) \notin C),
\qquad
0 \le h_{i,j} < \infty
```

**5. 水が東の低い側に集まる。** 東端の列(i = 39)と西端の列(i = 2)の、計算する行の平均水深を比べます。
流れていることの粗い確認です。

```math
\frac{1}{22}\sum_{j=2}^{23} h_{39,j} > \frac{1}{22}\sum_{j=2}^{23} h_{2,j}
```

**6. 対応しない設定で止まる**(`Run.sh`、`p_stgmask.txt`・`p_stgwall.txt`・`p_stgpond.txt`・`p_stgenc.txt`・
`p_stgchan.txt`・`p_stgsalt.txt`)。6 つの構成のそれぞれで、`encflow` が 0 でない終了コードで終わり、画面の出力
(`Screen_stgmask.log` など、構成ごと)に、止めた理由(`list_geoinfo: a domain mask`・`list_geoinfo: seawalls`・
`list_geoinfo: ponds`・`list_sysparam: ENC settings`・`list_channel: the channel hydraulics model`・
`list_salt: the two-layer fresh/salt model`)に続いて
`not supported with STG` を含む行があること。最後まで走ったら不合格です。

**7. 2 ランク以上で止まる**(`./Run_MPI.sh N`、N ≥ 2、`p_stg.txt`)。0 でない終了コードで終わり、
`Screen_stg.log` に `runs with one MPI process only` があること。

**8. 1 ランクの MPI が逐次とバイト一致する**(`./Run_MPI.sh 1`)。項目 1〜6 に加えて、`result_stg/Log.txt` が
逐次の `result_serial/Log_stg.txt`(`Run.sh` が残す)と `cmp` で一致すること。逐次の結果がなければ、この項目は
飛ばします。

## 結果

![結果: 水深の縦断・東の壁の前の水・水量の相対誤差](figs/result.webp)

**図 2** 終わり(t = 1800 s)の結果。(a) 計算するセルの列ごとの平均水深(対数)。水は東へ流れ、東端の列に
たまります。(b) 東の壁の前の断面(中央の行)。(c) 判定 2 の相対誤差。破線が許容で、比べる目安として、1 セル分の
雨が漏れた場合と float32 の丸めの大きさを並べています。

表は `./Run.sh`(逐次)の値です。

| 項目 | 値 | 判定 |
|---|---|---|
| 1. 最後の出力 | `H0001.bil`、t = 1800 s | 合格 |
| 2. 水量 | 2508.000029 m³(雨 2508.000000 m³)、相対誤差 1.18 × 10⁻⁸ | 合格 |
| 3. 外周 | 最大の水深 0 m | 合格 |
| 4. 水深 | 最小 0 m、すべて有限 | 合格 |
| 5. 東と西 | 東端の列 0.4444 m > 西端の列 0.0021 m | 合格 |
| 6. 領域マスク・海岸堤防・ため池・ENC の設定・河道の設定・淡塩2層 | 6 つとも初期化で止まる | 合格 |

- 水量の相対誤差 1.18 × 10⁻⁸ は float32 の丸めの大きさ(6 × 10⁻⁸)以下で、許容より 3 桁小さい値です。
- `Log.txt` の S(全 960 セルの平均水深)は、600・1200・1800 s で 0.0087・0.0174・0.0261 m と時間に比例して
  増えます。全セルに雨が入った場合の 0.0100・0.0200・0.0300 m ではなく、その 836/960 です。外周に雨が入らない
  ことがここからも分かります。
- 西の高い側の水深は 0.0021 m まで薄くなり、東の壁の前に水位 0.644 m の池ができます(東端の列の水深 0.4444 m)。
- y 方向に一様な問題なので、どの行の水深も同じです(行の間の差は 0)。南北の壁に接する行も内部の行と同じ値です。
- 止める 6 つの構成は、初期化で次の文言を出して止まります。
  - 領域マスク: `list_geoinfo: a domain mask with cells outside the domain (f_masktype > 0) is not supported with
    STG (f_gridsystem=1)`
  - 海岸堤防: `list_geoinfo: seawalls (fn_seawall / seawall0) are not supported with STG (f_gridsystem=1)`
  - ため池: `list_geoinfo: ponds (fn_rscap) are not supported with STG (f_gridsystem=1)`
  - ENC の設定: `list_sysparam: ENC settings (fn_enc / &list_enc) are not supported with STG (f_gridsystem=1);
    remove fn_enc to run STG`
  - 河道の設定: `list_channel: the channel hydraulics model (fn_channel) is not supported with STG (f_gridsystem=1);
    remove fn_channel to run STG`
  - 淡塩2層: `list_salt: the two-layer fresh/salt model (fn_salt) is not supported with STG (f_gridsystem=1);
    remove fn_salt to run STG`

## 限界

- 確かめるのは連続式の保存と止め方だけです。STG の運動方程式の精度(移流項・摩擦・4 段のルンゲ・クッタ)は
  検定していません。STG を使う検定はこのケースだけで、ENC 格子と流れを比べる検定もありません。
- 水量の保存は、閉じた器と一様な雨の場合だけを見ています。流入・流出のある境界は、STG では使えません。
- ほかの非対応の設定(再開・辺の境界条件・水位規定のセル・区間流入・内部構造物)も初期化で止まりますが、
  このケースでは確かめていません。
- 河道の設定は、断面形だけを与えた構成で確かめます。止めるかどうかは `fn_channel` の指定だけで決まるので、堤防・
  河道幅・破堤・河道の移流項を与えても同じ文言で止まります(これらの構成は回していません。設定の誤り、たとえば
  `fn_rw` のない `fn_width` は、その前に地理情報の読み込みが別の文言で止めます)。
- 雨の流出の精度は ENC 格子の検定([test/vshaped](../vshaped/README.md))で確かめます。

## 実行

```
make
./Run.sh            # 逐次(合否つき。約 1 秒)
./Run_MPI.sh 2      # MPI(N ランク。既定 2)。2 以上は止まることを、1 は逐次との一致も確かめる
python3 Fig.py      # 図 1・図 2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference との比較はしません。合否は `Check_stg.py` と `Run.sh`・`Run_MPI.sh` が判定します。

| ファイル | 内容 |
|---|---|
| `make_init.py` | 地形・領域マスク・海側・ため池(`d_stg/`)と、7 つの設定ファイル(`p_stg*.txt`)の生成。定数は `Check_stg.py` と対 |
| `Run.sh`・`Run_MPI.sh` | 入力の生成、実行、判定(項目 6〜8) |
| `Check_stg.py` | 判定(項目 1〜5) |
| `Fig.py` | 図 1・図 2。定数は `make_init.py` から読む |
| `result_stg/` | 計算結果。判定は `H0001.bil` と `FILENUMBER.csv` を使う |
| `result_serial/Log_stg.txt` | 逐次の `Log.txt` の写し(項目 8 で比べる) |
| `Screen_stg*.log` | 構成ごとの画面の出力(項目 6・7 で文言を調べる) |

## 関連文書

- [浅水流計算](../../docs/users_guide/swflow.md) — ENC 格子と STG 格子、`f_gridsystem`、ENC の設定(`fn_enc`)
- [8 近傍と 4 近傍](../../docs/users_guide/connectivity.md) — 4 方向だけでつなぐ格子の性質
- [浅水方程式と力学波・拡散波・運動波](../../docs/users_guide/shallow_water.md) — 力学波(`f_govequation = 0`)
- [地理情報](../../docs/users_guide/geoinfo.md) — 領域マスク・ため池・海岸堤防の与え方
- [河道](../../docs/users_guide/channel.md) — 河道の設定(`fn_channel`)。ENC 格子だけの機能
- [淡塩2層](../../docs/users_guide/salt.md) — 淡塩2層(`fn_salt`)。ENC 格子だけの機能
- developer.md §7(STG の凍結の方針と、領域マスク・2 ランク以上で止める理由。§7.2 は海岸堤防・ため池、§7.3 は
  ENC の設定、§7.5 は河道の設定、§7.6 は淡塩2層)・§15(STG は辺の境界条件に対応しない)
- [test/vshaped](../vshaped/README.md)・[test/wave](../wave/README.md)
