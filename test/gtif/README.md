# test/gtif — GeoTIFF の読み書き: 型・圧縮・配置・座標系の違うファイルを読み、書いて読み戻す

[English](en/README.md)

GeoTIFF の読み書きの手続き(src/m_geotiff。入力の `f_input_mode = 4`、出力の `f_output_mode` の 4)の単体テストです。
encflow の計算は回しません。画素型・圧縮・予測子・strip と tile・バイト順の違う GDAL の資産と、QGIS・ArcGIS Pro が
書いた実出力を読んで期待値とビット一致で比べ、読めない形式がエラーで返ること、位置・座標系・nodata のメタ情報、
書いて読み戻したときの値と位置情報の往復を確かめます。形式の選び方は[入出力の形式](../../docs/users_guide/io.md)、
位置情報の扱いは[座標系の管理](../../docs/users_guide/coordinates.md)の章にあります。

`Run.sh` の 49 項目(読み 35・エラー 2・メタ情報 6・書き込み 6)はすべて合格します。期待値は参照の実装(tifffile)が
読んだ値で、ENCflow の読み手が返す配列は全画素でそれとビット一致します。書いた 6 ファイルを
`Fig.py` の小さな読み手で読み直しても、画素と位置のタグは書いたとおりです(Run.sh に入れていない確認)。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 読みの資産の strip と tile の分け方、読むファイルの画素型と圧縮の組み合わせ、何を何と比べるか](figs/setup.webp)

**図 1** 配置。(a)(b) 読みの資産 data_gtif/ の画像(test/chichibu の 100 m の標高の 60 × 48 の切り出し)と、strip・tile の
分け方。strip は f32 で 34 行ごと(f64 は 17 行、i16・u8 は 48 行で 1 本)、tile は 32 × 32 で、端のタイルは画像の外まで
埋め草で埋めてあります。(c) 読む 33 ファイルの画素型と圧縮(予測子付きを分ける)の組み合わせ。数字は GDAL の資産と
data_user/ の実出力のファイル数です。(d) 何を何と比べるか(番号は判定の項目)。

| 項目 | 値 |
|---|---|
| 対象 | src/m_geotiff の `gtif_read`(実数・整数の配列へ全域を読む)・`gtif_inquire`(メタ情報だけ読む)・`gtif_write`(全域を書く)。`test_gtif_reader.f90` が呼び、`Run.sh` がビルドして実行する。encflow は使わない |
| 読みの資産(GDAL) | data_gtif/ の 17 ファイル(60 × 48)。値は test/chichibu の `Chichibu_100m_filled2.txt` の行 101〜148・列 241〜300 |
| 資産の位置 | テスト用の便宜値で、実在の場所とは対応しない。投影は EPSG:6677 の 100 m 格子で左下 (−20000, −80000) m、経緯度は EPSG:6668 の 4″ 格子で左下 (138.625°, 35.90°) |
| 読みの資産(実出力) | data_user/ の 17 ファイル。QGIS・ArcGIS Pro が書いた約 1000 m 格子の標高(EPSG:2451 の 56 × 37、EPSG:4326 の 56 × 30) |
| 期待値 | expected/ の型ごとの 7 ファイルと expected_user/ の 6 ファイル(1 行 = 格子の 1 行のテキスト) |
| 書き込み | 投影・経緯度・整数・位置なしの 4 通りと、data_user/ の 2 ファイルの書き戻し(`wrk_*.tif`) |

data_gtif/ のファイル名は `<型>_<圧縮>[_pred<N>]_<配置>[_be|_geo|_bigtiff].tif` で、次の軸の代表の組み合わせを持ちます。
同じ型の変種はどれも同じ画素値です(`make_testdata.sh` が作るときに確かめる)。

| 軸 | 値 |
|---|---|
| 画素型 | f32・f64・u8・i16・u16・i32・u32 |
| 圧縮 | 無圧縮・LZW・Deflate・PackBits |
| 予測子 | 1(なし)・2(水平差分)・3(浮動小数点) |
| 配置 | strip・tile(32 × 32。60 × 48 に端のタイルが出る) |
| バイト順 | II(リトル)・MM(ビッグ。`_be`) |
| 形式 | classic TIFF・BigTIFF(`_bigtiff`) |
| 座標系 | EPSG:6677(投影)・EPSG:6668(経緯度。`_geo`) |
| nodata | `f32_none_strip_geo.tif` だけが GDAL_NODATA = −9999 を持つ |

期待値の整数は、u8 が標高 / 8 を丸めた値(37〜138)、i16・i32・u32 が標高を丸めた値(299〜1103)、u16 がそれに 40000 を
足した値(40299〜41103。符号なし 16 ビットを符号付きと取り違えると負になる)です。

data_user/ は利用者から受け取った実出力で、名前を中身に合わせてあります。原本は `data_user/src/1000m.bil`(+ hdr。
経緯度)で、d4326_f32 の tif と全画素ビット一致します(`src/D4326.txt` は小数 3 桁に丸めた書き出しなので一致しない)。
d2451 はその JGD2000 平面直角座標系 IX 系(EPSG:2451)への投影で、利用者がよく使う座標系なので書き込みの往復でも主に使います。

| ファイル | 元の名前 | 中身 |
|---|---|---|
| d2451_f32_arc_none・arc_lzw | `D2451_f32_Arcなし`・`ArcLZW` | f32 の tile(128 × 128)、無圧縮・LZW。GeoKey に経緯度の 4612 と投影の 2451 を併記(ArcGIS 固有) |
| d2451_f32_qgis_std | `D2451_f32_QGIS標準` | f32 無圧縮の strip |
| d2451_f32_qgis_deflate | `D4326_f32_QGIS高圧縮` | 中身は 2451 の格子。Deflate + 予測子 2 |
| d2451_i16_qgis_std | `D2451_i16_QGIS標準` | i16。nodata が実数の文字列(−3.4e38) |
| d2451_i8_qgis_std・qgis_deflate | `D2451_i8_QGIS標準`・`高圧縮` | i8(高圧縮は Deflate + 予測子 2) |
| d4326_f32_arc_none・arc_lzw | `D4326_f32_Arcなし`・`ArcLZW` | f32 の tile(EPSG:4326) |
| d4326_f32_qgis_std | `D4326_f32_QGIS標準` | f32 無圧縮の strip |
| d4326_i16_arc_none・arc_lzw | `D4326_i16_Arcなし`・`ArcLZW` | i16 の tile |
| d4326_i16_qgis_std・qgis_deflate | `D4326_i16_QGIS標準`・`高圧縮` | i16 の strip(高圧縮は Deflate + 予測子 2) |
| d4326_i8_qgis_std・qgis_deflate・arc_lzw | `D4326_i8_QGIS標準`・`高圧縮`・`ArcLZW` | i8(高圧縮は Deflate + 予測子 2、ArcLZW は LZW の tile) |

## 理論

**画素の並び。** TIFF は画像を strip(何行かずつ)か tile(矩形)に分けて格納します[^tiff6]。strip は $`R`$ 行ごと、tile は
$`T_w \times T_h`$ で、端のタイルは画像の外まで埋めてあります。読み手は

```math
n_{\mathrm{strip}} = \left\lceil \frac{N_y}{R} \right\rceil, \qquad
n_{\mathrm{tile}} = \left\lceil \frac{N_x}{T_w} \right\rceil \left\lceil \frac{N_y}{T_h} \right\rceil
```

個のかたまりを復号して並べ、埋め草を捨てます。f32 の資産では $`R = 34`$ で 2 本、tile は 4 枚(埋め草 1,216 画素)です。

**圧縮と予測子。** かたまりは無圧縮・LZW・PackBits[^tiff6]・Deflate[^rfc1951] のどれかで圧縮されていて、復号のあとに
予測子を戻します。予測子 2(水平差分)は、行の中の左の画素との差 $`d`$ を $`b`$ ビットの整数で持つので

```math
v_i = \left(v_{i-1} + d_i\right) \bmod 2^{b}
```

で戻します。QGIS の高圧縮は f32 にも予測子 2 を使い、32 ビットの語を整数として差分します。予測子 3(浮動小数点)[^tiffnote3]は、
行の値をバイトの桁ごとに並べ替えてからバイトの差分をとったもので、差分を戻してから並べ替えを戻します。

**位置情報。** 位置は GeoTIFF のタグで持ちます[^geotiff11]。ModelTiepoint が左上の隅の座標 $`(X_0, Y_0)`$、ModelPixelScale が
格子幅 $`(s_x, s_y)`$、GeoKey が座標系(投影なら ProjectedCSType、経緯度なら GeographicType の EPSG コード)です。
画素が面を表す(PixelIsArea)とき、セル $`(i, j)`$ の中心は次の位置です($`i`$ は西から、$`j`$ は北から数える)。

```math
X_i = X_0 + \left(i - \tfrac{1}{2}\right) s_x, \qquad Y_j = Y_0 - \left(j - \tfrac{1}{2}\right) s_y
```

**期待値とビット一致。** 期待値は、参照の実装(tifffile)が読んだ値を、1 行 = 格子の 1 行のテキストに書いたものです
(data_gtif/ は `make_testdata.sh` が書く)。実数は `%.17g` で書いてあります。f32 から倍精度への拡張は正確で、
`%.17g` の 10 進数は元の倍精度の値に正確に戻るので、既定の倍精度のビルド(`PREC=double`)では、テキストを読んだ値と、
読み手が f32 を拡張した値がビットまで同じになります。整数は実数にしても正確です。比べるのは参照の実装と同じ解釈か
どうかで、許容の幅は置きません。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`N_x`$, $`N_y`$ | 画像の列数・行数 | 画素 |
| $`R`$ | strip の行数(RowsPerStrip) | 行 |
| $`T_w`$, $`T_h`$ | tile の幅・高さ | 画素 |
| $`v_i`$, $`d_i`$ | 行の $`i`$ 番目の値と、左の画素との差 | — |
| $`b`$ | 画素のビット数 | ビット |
| $`X_0`$, $`Y_0`$ | 左上の隅の座標(ModelTiepoint) | m か ° |
| $`s_x`$, $`s_y`$ | 格子幅(ModelPixelScale) | m か ° |

## 判定

`test_gtif_reader` が 49 項目を判定し、項目ごとに PASS の行を出して、最後に `---- 49 / 49 PASS` と
`=== GeoTIFF reader test PASS ===` を出します。1 つでも不合格なら `stop 1` で終わり、それが `Run.sh` の終了コードに
なります。reference との比較はしません。

**1. 読んだ値が期待値とビット一致する**(35 項目。data_gtif/ の 16 ファイルで 18 項目、data_user/ の 17 ファイルで 17 項目)。
`gtif_read` が stat = 0 で返り、読んだ配列 $`a`$ と期待値 $`e`$(テキストを既定の実数で読んだもの)が全画素で次を満たします。
整数の配列で読む項目は、整数を実数にして比べます。i32・u8 の 2 ファイルは、整数型のファイルを実数の配列へ読む経路でも
比べます。

```math
a_{i,j} = e_{i,j} \qquad \left(1 \le i \le N_x,\ 1 \le j \le N_y\right)
```

**2. 読めないファイルがエラーで返る**(2 項目)。BigTIFF(`f32_deflate_bigtiff.tif`)と、実数型のファイルを整数の配列へ
読むこと(`f32_none_strip.tif`)で、`gtif_read` の stat が 0 でありません。

**3. メタ情報が作ったときの値と一致する**(6 項目)。`gtif_inquire` が stat = 0 で返り、次の値が一致します。

| ファイル | 確かめる値 |
|---|---|
| `data_gtif/f32_none_strip_geo.tif` | 位置あり・経緯度・EPSG 6668・実数・nodata = −9999、東西の格子幅 1/900°、左上 (138.625°, 35.90° + 48/900°)(格子幅と左上は差 1e-9 未満) |
| `data_gtif/f32_none_strip.tif` | 位置あり・投影・EPSG 6677・nodata なし、格子幅 100 m、左上 (−20000, −75200) m |
| `data_gtif/f32_deflate_strip.tif` | 60 × 48、位置あり(画素を復号せずにメタ情報だけ読む) |
| `data_user/d2451_f32_arc_none.tif` | 位置あり・投影・EPSG 2451(併記された経緯度の 4612 でなく)、格子幅 1000 m |
| `data_user/d4326_f32_qgis_std.tif` | 位置あり・経緯度・EPSG 4326 |
| `data_user/d2451_i16_qgis_std.tif` | nodata あり(指数表記の実数で、−1e38 より小さい) |

**4. 書いて読み戻すと値と位置情報が往復する**(6 項目)。`gtif_write` で書き、`gtif_read` で読み戻して、値が全画素で
等しく、次の位置情報が書いたとおりです。

| 書くファイル | 書く値 | 書く位置情報 | 読み戻して比べる位置情報 |
|---|---|---|---|
| `wrk_f32_prj.tif` | expected/f32.txt | 投影 EPSG:2451、左上 (−12345, 67890) m、100 m | 位置あり・投影・EPSG・実数・左上・格子幅・nodata なし |
| `wrk_f32_geo.tif` | expected/f32.txt | 経緯度 EPSG:6668、左上 (138.625°, 36.1661°)、1/900° | 位置あり・経緯度・EPSG・左上・東西の格子幅 |
| `wrk_i32_prj.tif` | expected/i32.txt(整数) | 投影 EPSG:2451、左上 (0, 4800) m、100 m | 整数型・EPSG |
| `wrk_f32_nogeo.tif` | expected/f32.txt | なし | 位置なし・EPSG 0 |
| `wrk_d2451_real.tif` | `data_user/d2451_f32_arc_none.tif` を読んだ値 | 元のファイルの位置情報 | 位置あり・左上・格子幅・EPSG・経緯度か |
| `wrk_d4326_real.tif` | `data_user/d4326_f32_qgis_std.tif` を読んだ値 | 元のファイルの位置情報 | 同上 |

**Run.sh に入れていない確認(`Fig.py`)。** `Fig.py` は書いた 6 ファイルを Python の小さな読み手(無圧縮の classic TIFF
だけを読む)で読み直し、画素が書いた値(expected/ の値と、data_user/ の元のファイルを同じ読み手で読んだ画素)と同じか、
位置のタグ(ModelTiepoint・ModelPixelScale・GeoKey の EPSG)が元のファイルと同じかを表示します。項目の数も
`test_gtif_reader.f90` の呼び出しから数えます。どれも `Run.sh` の合否には入りません。

## 結果

![結果: 書いた 6 ファイルを Python で読み直し、それぞれの位置情報の座標で描いた図](figs/result.webp)

**図 2** 結果(Run.sh に入れていない確認)。書いた 6 ファイルを `Fig.py` の読み手で読み、そのタグの位置情報の座標で
描いたもの。(a)(b) data_user/ の 2 ファイルを読んで書き戻した `wrk_d2451_real.tif`(EPSG:2451。km)と
`wrk_d4326_real.tif`(EPSG:4326。経緯度)。(c)〜(f) expected/ の値を 4 通りの位置情報で書いたファイル。同じ画像が、
書いた位置情報の座標に置かれます(位置なしは画素の番号)。

| 項目 | 数 | 結果 |
|---|---:|---|
| 1. 読み(data_gtif/) | 18 | 全て合格(ビット一致) |
| 1. 読み(data_user/) | 17 | 全て合格(ビット一致) |
| 2. エラー | 2 | 全て合格(`BigTIFF is not supported: …`、`float GeoTIFF cannot be read as integer input: …`) |
| 3. メタ情報 | 6 | 全て合格 |
| 4. 書き込みの往復 | 6 | 全て合格 |
| 計 | 49 | `---- 49 / 49 PASS` |

| 書いたファイル(Fig.py で読む) | 型・画素 | 左上 $`(X_0, Y_0)`$ | 格子幅 | EPSG | 書いた値と違う画素 |
|---|---|---|---|---|---:|
| `wrk_f32_prj.tif` | f32・60 × 48 | (−12345, 67890) m | 100 m | 2451 | 0 / 2,880 |
| `wrk_f32_geo.tif` | f32・60 × 48 | (138.625°, 36.1661°) | 1/900° | 6668 | 0 / 2,880 |
| `wrk_i32_prj.tif` | i32・60 × 48 | (0, 4800) m | 100 m | 2451 | 0 / 2,880 |
| `wrk_f32_nogeo.tif` | f32・60 × 48 | なし | なし | なし | 0 / 2,880 |
| `wrk_d2451_real.tif` | f32・56 × 37 | (−109168.2199, 19168.1127) m(元と同じ) | 1000 m(元と同じ) | 2451(元と同じ) | 0 / 2,072 |
| `wrk_d4326_real.tif` | f32・56 × 30 | (138.625°, 36.166666667°)(元と同じ) | 0.0111111°(40″。元と同じ) | 4326(元と同じ) | 0 / 1,680 |

- 書いたファイルの GeoKey は、モデルの種類・ラスタの種類(PixelIsArea)と EPSG の 3 つだけです。ArcGIS の元のファイルが
  持つ測地系などのキーは書き戻しません(位置・格子幅・EPSG は同じ)。
- `wrk_f32_prj`・`wrk_f32_geo`・`wrk_i32_prj` の位置はテスト用の便宜値(左上 −12345 m など)なので、GIS では実在しない
  場所に出ます(`wrk_f32_nogeo` は画素の座標で出る)。GIS で目で確かめるときは、元の tif と同じ位置情報を持つ
  `wrk_d2451_real.tif`・`wrk_d4326_real.tif` を使います。この 2 つが gdalinfo で元の tif と位置・範囲・画素まで一致することは、
  開発のときに確かめてあります(Run.sh に入れていない確認)。

## 限界

- BigTIFF は読めません(エラーで返ることだけを確かめる)。対応は、必要になってから行う段階(Phase 4)として計画にあります
  (docs/geotiff_plan.md §8)。
- 書き込みは classic TIFF・リトルエンディアン・無圧縮・1 本の strip・Float32 と Int32 だけで、nodata のタグは書きません。
- 最初の画像(先頭の IFD)だけを読み、後に続く画像(概観図など)は読みません。
- 資産にないので確かめていない経路: 画素が点を表す(PixelIsPoint)ファイルの半セルの換算、スパースのタイル(タイルの
  位置が 0)、2^31 を超える UInt32 の値のエラー、JPEG などの対象外の圧縮で止まるときのメッセージ。
- 窓の読み書き(`gtif_read_window`・`gtif_write_window`。計算本体が m_fileio から使う)は、このテストでは呼びません。
  test/ の計算のケースに GeoTIFF を入出力に使うものはありません。計算の GeoTIFF の入力が bil + hdr の入力と全出力で
  ビット一致すること、出力の tif の画素が bil と一致することは、開発のときに秩父のデータで確かめてあります
  (docs/geotiff_plan.md §8。Run.sh に入れていない計算)。
- 期待値は参照の実装(tifffile)の読み方です。GDAL・tifffile と同じ解釈であることを確かめるもので、ほかのソフトや版が
  書くファイルは、data_user/ にある QGIS・ArcGIS Pro の実出力のほかは確かめていません。
- 結果は既定の倍精度のビルド(`PREC=double`)のものです。単精度のビルドでは、往復の 4 項目を含む 47 項目の時点で
  合格した記録があります(docs/geotiff_plan.md §8。Run.sh に入れていない計算)。

## 実行

```
./Run.sh            # make でビルドして test_gtif_reader を実行(ビルド済みなら約 1 秒)
python3 Fig.py      # 図 1・図 2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

合否は `test_gtif_reader` が判定し、`Run.sh` の終了コードになります(reference との比較はしません)。ビルドは
`../../make.inc` の設定(コンパイラ・`PREC`)に従い、src の `libencflow.a` をリンクします(なければ src を先にビルドする)。
夜間の CI(`nightly.yml` の rest-serial)が `Run.sh` を回します。
資産と期待値はリポジトリにあるので、`make_testdata.sh` は組み合わせを増やすときだけ使います(gdal_translate と
python3 + tifffile が要り、data_gtif/ と expected/ を作り直す)。

| ファイル | 内容 |
|---|---|
| `test_gtif_reader.f90` | テストの本体(49 項目) |
| `Makefile`・`Run.sh` | ビルドと実行 |
| `make_testdata.sh` | data_gtif/ と expected/ を作り直す |
| `data_gtif/`・`expected/` | GDAL の資産 17 ファイルと、型ごとの期待値 7 ファイル |
| `data_user/`・`expected_user/` | QGIS・ArcGIS Pro の実出力 17 ファイル(`src/` に原本)と、期待値 6 ファイル |
| `wrk_*.tif` | 書き込みの往復の出力(使い捨て。リポジトリには入れない) |
| `Fig.py` | 図 1・図 2 と、Run.sh に入れていない確認 |

## 関連文書

- [入出力の形式](../../docs/users_guide/io.md) — `f_input_mode`・`f_output_mode`、GeoTIFF の対応範囲と後処理の圧縮
- [座標系の管理](../../docs/users_guide/coordinates.md) — EPSG と位置情報
- [地理情報](../../docs/users_guide/geoinfo.md) — ラスタの読み込みと格子の諸元
- [docs/geotiff_plan.md](../../docs/geotiff_plan.md) — GeoTIFF の読み書きと座標の管理の設計・決定・検証の記録(§8〜§10)
- [test/river_flowline](../river_flowline/README.md) — GeoTIFF を読み書きする前処理の検定

## 参考文献

[^tiff6]: Adobe Developers Association (1992): TIFF Revision 6.0, Final — June 3, 1992. Adobe Systems Incorporated.(初版の発行は Aldus Corporation)
[^rfc1951]: Deutsch, L. P. (1996): DEFLATE Compressed Data Format Specification version 1.3. RFC 1951. doi:10.17487/RFC1951.
[^tiffnote3]: Adobe Systems Incorporated (2005): Adobe Photoshop TIFF Technical Note 3, April 8, 2005.(浮動小数点の画素と予測子 3)
[^geotiff11]: Devys, E., Habermann, T., Heazel, C., Lott, R. and Rouault, E. (eds.) (2019): OGC GeoTIFF Standard, version 1.1. OGC 19-008r4. Open Geospatial Consortium.(GeoTIFF のタグと GeoKey)
