# test/prmap — 降雨分布の時間の単位・流出率・時刻の欄の検定

[English](en/README.md)

4 × 8 セルの平坦な閉領域に一様な雨を降らせ、Log.txt の領域平均の水深 S が各ステップの降水強度の積算に相対 1e−9 未満で
合うことで、降雨分布の値の積算時間 `dt_mapunit(_c)`・分布ファイルの間隔 `dt_maplist(_c)` の解釈と、流出率 `runoff_rate` の
掛かり方と、時間で増える雨(prtype = 1・2)を `dt_prupdate` ごとに作り直して次の更新まで持ち、系列の最後の時刻からは最後の
値を続けることを確かめる検定です。あわせて、同じ指定の別表現・`dt_prupdate`・フレームの途中と降水の更新の間の保存 → 再開で
Log.txt がビット一致すること、出力 Pr が流出率を含む mm/h であること、降雨遮断の固定遮断率を併用しても遮断が分布を作り直した
ときに 1 回だけ掛かること(保存 → 再開の後も)、分布ファイルの雨は領域内の陸のセルだけに置き、海と領域外のセルは 0 にすること、
分布ファイルの陸のセルの NaN を 0 にして数を表示し、陸のセルの負の値・リストにないファイル・リストの途中の空行では止まること、
雨と一緒に読む固定遮断率・初期損失の最大貯留量・気温の分布の陸のセルの NaN でも止まること、
フレームを bil・GeoTIFF でも同じに読み、開けるファイルの数より多い枚数のリストも読めること、採用値の表示、長い計算の
Log.txt・FILENUMBER.csv の時刻の欄が幅 12 文字のまま桁あふれしないこと、FILENUMBER.csv・プローブ・測線・ダム・カルバート・
summary.csv の数値の時刻の列が幅に収まらない時刻でも小数の桁を保って書かれること、`tt / dt` が既定の整数の上限を超えても
定時の出力と記録が計算の終わりまで出て、総ステップ数が上限を超える設定は開始時に止まること、計算を途中で強制終了しても
FILENUMBER.csv と記録の CSV が止める直前の行まで残ることを確かめます(reference は使いません)。
設定は[降雨・気象](../../docs/users_guide/forcing.md#降水list_precip)
(遮断は[同じ章の降雨遮断](../../docs/users_guide/forcing.md#降雨遮断list_intercept))、
時刻の欄と[計算を途中で止めたとき](../../docs/users_guide/io.md#計算を途中で止めたとき)に残るものは[入出力の形式](../../docs/users_guide/io.md#出力ファイルの体系)、
出力の窓は[時刻の管理](../../docs/users_guide/time.md#表示と出力の間隔)の章にあります。

21 構成の S の最大の相対差は 4.0e−10 以下で、どれも Log.txt の 14 桁の表示の丸めの範囲です。単位を取り違えたときの差(24 倍・
60 倍とその逆。相対差 0.96 以上)とは 9 桁離れています。判定の 121 項目はすべて合格します。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 構成ごとの降水強度、平面、時間軸、フレームの境のステップ](figs/setup.webp)

**図 1** 配置。(a) 構成ごとの、地表に届く降水強度(流出率・遮断を掛けた後。mm/h)。帯の高さは強度に比例し、数字は強度、右は
1.5 h の雨(理論。p3_mask は陸のセルの雨)と、Log.txt がビット一致するはずの構成です。入力の検査の 12 構成(下の 2 つ目の表)は
描いていません。(b) 平面。左は p3_mask 以外の構成で、破線は np = 4 のときの帯の境です(どの帯も 2 行)。右は p3_mask で、
1 列目が海、北から 3・4 行目の 4 列目が領域外です。(c) 時間軸。prtype = 3 のフレーム、Log.txt の行(600 s ごと)、流出率の
構成と p3_ic・p3_mask の出力 Pr(900 s ごと)、保存と再開(◆ は比べる行)。(d) フレームの境のステップ。ステップ $`i`$(時刻 $`(i-1)\Delta t \to i\Delta t`$)は終わりの時刻 $`i\Delta t`$ を含む
フレームを使うので、ステップ 180 から f2.txt になり、最初のフレームだけ 179 ステップ(1790 s)です。

| 項目 | 値 |
|---|---|
| 領域 | 40 m × 80 m(4 × 8 セル、Δx = Δy = 10 m。np = 4 でもランクあたり 2 行) |
| 地形 | 平坦(z = 0)。粗度 n = 0.03 |
| 境界 | 4 辺とも閉じた壁。p3_mask は 1 列目が海(海域マスク `sw.txt`。水位 0 の固定の海面)、北から 3・4 行目の 4 列目が領域外(領域マスク `mask.txt`。縁は壁)で、陸は 22 セル |
| 初期 | 乾いた地表(h = 0) |
| 外力 | 一様な雨。prtype = 1: 4 mm/h で一定(`prval`)。prtype = 2: 分布 `prmap.txt`(全セル 24 mm)× 倍率 1(`prval`)。prtype = 3: リスト `maplist.txt` の `f1.txt`〜`f3.txt`(全セル 6・12・0 mm)。`p3_ic*` は降雨遮断の固定遮断率 0.25(`f_icmodel = 1`、`ic_alpha = 0.25`)。`*_hold*` は時間で増える雨(prtype = 1: 系列 0 分の 0 → 180 分の 18 mm/h の直線。prtype = 2: `prmap.txt` × 倍率 0 → 18 の同じ直線)を `dt_prupdate = 30` 分ごとに作り直す。p3_mask はリスト `maplist_mask.txt` の `m1.txt`〜`m3.txt`(陸 6・12・3 mm、海と領域外は −9999・NaN・−9999)。入力の検査の構成は下の 2 つ目の表 |
| 時間刻み | Δt = 10 s |
| 計算時間 | 5400 s(1.5 h)。Log.txt は 600 s ごと(`f_disp_debug = 1` で S を 14 桁) |
| 出力 | Log.txt。流出率の構成(`*_rr`)と p3_ic・p3_mask は降水強度の分布 Pr を 900 s ごと(`f_out_pre = 1`、`dt_file = 900`) |

| 構成 | 指定(`&list_precip`) | 解釈 | 1.5 h の雨 | Log.txt の一致 |
|---|---|---|---|---|
| `p2_def` | prtype = 2、指定なし | 24 時間の積算(mm/day)= 1 mm/h | 1.500 mm | — |
| `p2_min` | `dt_mapunit = 60` | 60 分の積算 = 24 mm/h | 36.000 mm | — |
| `p2_c1h` | `dt_mapunit_c = "1h"` | 単位付きの文字列 | 36.000 mm | p2_min |
| `p2_c60` | `dt_mapunit_c = "60"` | 単位を省いた数値は分 | 36.000 mm | p2_min |
| `p2_prio` | `dt_mapunit = 60` と `dt_mapunit_c = "1d"` | `_c` が優先して 1 日 | 1.500 mm | p2_def |
| `p3_def` | prtype = 3、`dt_maplist = 30` | 30 分ごとに切替、値はファイルの間隔(30 分)の積算 | 17.967 mm | — |
| `p3_c30` | `dt_maplist_c = "30"` | 単位を省いた数値は分 | 17.967 mm | p3_def |
| `p3_unit` | `dt_maplist_c = "0.5h"`、`dt_mapunit = 60` | 30 分ごとに切替、値は 60 分の積算(mm/h) | 8.983 mm | — |
| `p3_prupdate` | p3_def に `dt_prupdate = 7` | prtype = 3 では使わない | 17.967 mm | p3_def |
| `p3_save` → `p3_restart` | p3_prupdate を 2700 s(45 分。2 枚目のフレームの途中)で保存し、再開 | 再開の直後に今のフレームを読み直す | 17.967 mm | 再開後の行が p3_prupdate |
| `p1_rr` | prtype = 1(4 mm/h)、`runoff_rate = 0.75` | 水収支も Pr も 0.75 倍(3 mm/h) | 4.500 mm | — |
| `p2_rr` | p2_def に `runoff_rate = 0.75` | 同上(0.75 mm/h) | 1.125 mm | — |
| `p3_rr` | p3_def に `runoff_rate = 0.75` | 同上(9・18・0 mm/h) | 13.475 mm | — |
| `p3_ic` | p3_def に降雨遮断の固定遮断率 `ic_alpha = 0.25`(`&list_intercept_fixed`) | 地表に届く雨は 0.75 倍(9・18・0 mm/h)。遮断は分布を作り直したステップだけに掛かる | 13.475 mm | p3_rr |
| `p3_ic_save` → `p3_ic_restart` | p3_ic を 2700 s で保存し、再開 | 再開の直後に読み直したフレームにも遮断を 1 回だけ掛ける | 13.475 mm | 再開後の行が p3_ic |
| `p3_mask` | p3_def の時間の単位で、海と領域外を含む平面(図 1 (b))とリスト `maplist_mask.txt` | 雨は陸のセルだけ(12・24・6 mm/h、リストの後は 0)。海と領域外は 0 | 陸 20.967 mm(S は比べない) | — |
| `p1_hold` | prtype = 1、`prval` が 0 分の 0 → 180 分の 18 mm/h、`dt_prupdate = 30` | 30 分ごとに作り直し、次の更新まで同じ値(0・3・6 mm/h。90 分の最後のステップは 9 mm/h) | 4.525 mm | — |
| `p2_hold` | prtype = 2(`prmap.txt`、`dt_mapunit` の既定 1 日)、倍率の `prval` が 0 分の 0 → 180 分の 18、`dt_prupdate = 30` | 24 mm/日 × 倍率で p1_hold と同じ雨 | 4.525 mm | — |
| `p1_hold_save` → `p1_hold_restart` | p1_hold を 2700 s(45 分。更新の間)で保存し、再開 | 再開の初めの雨を最後の更新(30 分)の時刻で作る | 4.525 mm | 再開後の行が p1_hold |
| `p2_hold_save` → `p2_hold_restart` | p2_hold を同じく保存し、再開 | 同上 | 4.525 mm | 再開後の行が p2_hold |
| `p1_end` | prtype = 1、`prval` が 0 分の 0 → 60 分の 6 mm/h(系列は 60 分で終わる)、`dt_prupdate = 30` | 0・3 mm/h のあと、系列の最後の時刻ちょうどの 60 分の更新で最後の値 6 mm/h を作り、その後も 6 mm/h | 4.517 mm | — |

入力の検査の 12 構成のうち、降雨の分布の 9 構成は、p2_def・p3_def と同じ平面と時間の単位で、分布ファイル・リスト・形式だけを
替えます。残りの 3 構成(ica_nan・ics_nan・temp_nan)は、4 mm/h の一様な雨(prtype = 1)に、NaN を 1 つ含む固定遮断率・初期
損失の最大貯留量・気温の分布を併用します(temp_nan は気温を使う積雪も)。データは `make_frames.py` が作ります。降雨の NaN は
北から 2 行目の 2・3 列目と 6 行目の 1・4 列目、負の値と、残りの 3 構成の NaN は 4 行目の 3 列目です。止まる 7 構成は計算が
最後まで回らないことを確かめます。

| 構成 | 分布ファイル・リスト | 期待 | 1.5 h の雨 | Log.txt の一致 |
|---|---|---|---|---|
| `p2_nan` | `prmap_nan.txt`(24 mm、陸の 4 セルが NaN) | NaN のセルの雨は 0。画面に数 4 | 領域平均 1.3125 mm | — |
| `p3_nan` | `maplist_nan.txt`: `n1.txt`(6 mm、陸の 4 セルが NaN)・`f2.txt`・`f3.txt` | 同上(1 枚目を読むとき) | 領域平均 17.221 mm | — |
| `p3_bil` | `maplist_bil.txt`: `b1`〜`b3.bil`(f1〜f3.txt と同じ値。32 ビット浮動小数点、ヘッダ `.hdr` 付き)。`f_input_mode = 2` | text と同じ雨 | 17.967 mm | p3_def |
| `p3_gtif` | `maplist_gtif.txt`: `g1`〜`g3.tif`(同じ値の GeoTIFF。32 ビット浮動小数点、圧縮なし、位置情報なし)。`f_input_mode = 4` | 同上 | 17.967 mm | p3_def |
| `p3_many` | `maplist_many.txt`: `f1.txt`(6 mm)を 1100 行、末尾に空行 2 行。`Run.sh` は開けるファイルの数を 64 に絞って回す | 1100 枚と表示(末尾の空行は数えない)。フレームは読むときだけ開く | 18.000 mm | — |
| `p2_neg` | `prmap_neg.txt`(24 mm、陸の 1 セルが −1) | 開始時に止まる | — | — |
| `p3_neg` | `maplist_neg.txt`: `f1.txt`・`neg2.txt`(12 mm、陸の 1 セルが −9999)・`f3.txt` | 2 枚目を読む 30 分(ステップ 180)で止まる | — | — |
| `p3_nofile` | `maplist_nofile.txt`: 2 行目の `f2_missing.txt` がない | 開始時に止まる | — | — |
| `p3_blank` | `maplist_blank.txt`: 2 行目が空行 | 開始時に止まる | — | — |
| `ica_nan` | 固定遮断率の分布 `icalpha_nan.txt`(0.3、陸の 1 セルが NaN) | 開始時に止まる | — | — |
| `ics_nan` | 初期損失の最大貯留量の分布 `icsmax_nan.txt`(1 mm、陸の 1 セルが NaN) | 開始時に止まる | — | — |
| `temp_nan` | `tempmap_nan.txt`: 気温の地図 `temp_nan.txt`(5 ℃、陸の 1 セルが NaN)の 1 枚。気温を使う積雪も併用 | 地図を読む最初のステップで止まる | — | — |

時刻の欄の 3 構成は、同じ 4 × 8 セルの閉領域に雨を与えず、Log.txt の各行の先頭と FILENUMBER.csv の 2 列目の時刻の文字列と、
FILENUMBER.csv の `t(s)` の列を確かめます。long_rec は開始時刻 `t0` を 200 万時間にし、水深 0.1 m と東向き 0.05 m/s の初めの
流れを置いて、プローブ 1 点・測線 1 本・ダム 1 基・カルバート 1 基の CSV と summary.csv の時刻の数値の列も確かめます(流れは
閉じた壁で返り、測線の流量は正負に振れます。ダムとカルバートは CSV を書かせるために置くもので、その流量や水収支は確かめません)。
long_rec は `dt` = 1 s で、`tt / dt` = 7.2×10⁹ が既定の整数の上限 $`2^{31} - 1`$(約 21.5 億)を超えるので、出力の窓のステップ数への
換算(§160.6)も確かめます。long_steps は総ステップ数 `(tt − t0) / dt` = 2.2×10⁹ が上限を超える設定で、開始時に止まることを確かめ
ます(計算は回りません)。stop_rec は long_rec の終わりの時刻 `tt` だけを 1 億 s 後に延ばした設定です。`run_stop.sh` が、Log.txt の行が
11 分まで進んだところで計算を止め(逐次は強制終了(SIGKILL)、MPI は mpirun への終了の合図(SIGTERM))、残った
FILENUMBER.csv と記録を、最後まで回した long_rec のものと比べます。

| 構成 | 時間刻み・期間 | 出力 | 現れる書式 |
|---|---|---|---|
| `long_h` | 1 時間刻みで 1100 時間 | Log.txt は 50 時間ごと、分布は 500 時間ごと | `hhh:mm:ss.ss`(1000 時間未満)、`hhhhhh:mm:ss`(1000 時間から) |
| `long_y` | 100 万時間刻みで 12 億時間 | Log.txt は 100 万時間ごと、分布は 1 億時間ごと | `hhh:mm:ss.ss`(0 時間)、`hhhhhhhhh:mm`(100 万時間から)、`hhhhhhhhhhhh`(10 億時間から。時だけ)。`t(s)` は 1×10¹¹ s から最小幅 |
| `long_rec` | 200 万時間(`t0` = 7.2e9 s)から 1 s 刻みで 10 分(`tt / dt` = 7.2e9) | Log.txt は 1 分ごと、分布は 10 分ごと、プローブ(セル (2, 4))・測線(列 2 の南北の 8 セル。西向きが正)・ダム(湖面 (1, 8)、放流 (4, 1))・カルバート((1, 1) → (4, 8))の記録は 10 s ごと | `hhhhhhhhh:mm`。記録の `t(min)` と summary.csv の `t(hour)`・`t(min)` は最小幅 |
| `long_steps` | 0 から 1 s 刻みで 22 億 s(総ステップ数 2.2e9。上限を超える) | なし(開始時に止まる) | — |
| `stop_rec` | long_rec と同じ。`tt` は 1 億 s 後で、Log.txt の 11 分の行の後に途中で止める | long_rec と同じ | (書式は比べない) |

## 理論

比べる式は ENCflow の入力の仕様そのもので(developer.md §88・§160)、文献の式ではありません。

**降水強度。** ステップ $`i`$(コードの it。時刻 $`(i-1)\Delta t \to t_i = i\Delta t`$)の降水強度 $`r_i`$ は、終わりの時刻
$`t_i`$ で決めます(developer.md §88.1)。prtype = 1・2 は `dt_prupdate` ごとの更新のステップで作り、次の更新まで同じ値を
持つので、系列の値は最後の更新のステップ $`m_i`$ の時刻 $`t_{m_i}`$ のものです。分布の値 $`M`$ は積算時間 $`T_u`$ の雨量 (mm) なので強度は $`M/T_u`$ で、流出率
$`\rho`$ はどの prtype でも水収支へ渡す降水と出力 Pr の両方に掛かります(§88.5)。降雨遮断の固定遮断率 $`\alpha`$ も、作った
降水の両方に $`1 - \alpha`$ を掛けます(下の「遮断の回数」)。prtype = 3 のフレームの番号 $`k`$ がリストの枚数を超えると
$`M_k = 0`$ です。

```math
r_i = \frac{\rho\,(1 - \alpha)}{1000}\times
\begin{cases}
P_1(t_{m_i})/3600 & (\text{prtype} = 1)\\
M\,a(t_{m_i})/T_u & (\text{prtype} = 2)\\
M_k/T_u,\quad k = \lfloor i/n \rfloor + 1 & (\text{prtype} = 3)
\end{cases}
\qquad
m_i = n_u \left\lfloor i/n_u \right\rfloor,
\quad
n_u = \max\left(\mathrm{nint}(60\,\texttt{dt\_prupdate}/\Delta t),\ 1\right)
```

**積算時間と間隔。** 数値の `dt_mapunit`・`dt_maplist` は分、文字列の `_c` は単位付き(単位を省いた数値は分)で、両方あれば
`_c` が優先します。どちらもなければ、prtype = 2 は 1 日、prtype = 3 はファイルの間隔 $`T_l`$ です。$`T_l`$ も同じ規則で
`dt_maplist(_c)` から決め、フレームの切替は $`n`$ ステップごとです(この検定では $`n`$ = 180)。

```math
T_u =
\begin{cases}
\mathrm{str2sec}(\texttt{dt\_mapunit\_c}) & (\texttt{\_c}\ \text{があるとき})\\
60\,\texttt{dt\_mapunit} & (\texttt{dt\_mapunit} \ne 0)\\
86400\ \mathrm{s} & (\text{指定なし。prtype} = 2)\\
T_l & (\text{指定なし。prtype} = 3)
\end{cases}
\qquad
n = \max\left(\mathrm{nint}(T_l/\Delta t),\ 1\right)
```

**閉じた平坦な領域の水深。** 地形が平坦で雨が一様なので、水面は平らなまま流れが起きず、領域平均の水深 $`S`$ は降った雨の
積算に等しくなります。prtype = 3 は最初のフレームだけ $`n - 1`$ ステップなので、1.5 h の雨は $`6 + 12`$ = 18 mm にわずかに
届きません。

```math
S(t_N) = \sum_{i=1}^{N} r_i\,\Delta t,
\qquad
S_{\mathrm{p3}}(T) = \frac{\rho\,\Delta t\left[(n-1)M_1 + n M_2 + n M_3\right]}{1000\,T_u}
```

p3_def は $`(179 \times 6 + 180 \times 12) \times 10 / 1800`$ = 17.967 mm、p3_unit は $`T_u`$ = 3600 s で 8.983 mm、
p3_rr は $`\rho`$ = 0.75 で、p3_ic は $`1 - \alpha`$ = 0.75 で、どちらも 13.475 mm です。p2_def は 24 mm を 1 日の積算と
みなして 1 mm/h(1.5 mm)、p2_min は 60 分の積算で 24 mm/h(36 mm)です。

**単位の取り違え。** 分を秒と読むと 60 倍、1 日と 1 時間を取り違えると 24 倍、逆なら 60 分の 1・24 分の 1 になるので、相対差は
少なくとも $`1 - 1/24`$ = 0.96 です。判定の許容 1e−9 は、これと Log.txt の表示の丸め(下)の間にあります。

**更新の間の保持と再開。** p1_hold・p2_hold の系列は 1 分あたり 0.1 mm/h(prtype = 2 は 24 mm/日 × 0.1 = 0.1 mm/h)ずつ
増え、$`n_u`$ = 180 なので、雨はステップ 180・360・540 で 3・6・9 mm/h になります(最初の更新の前は 0)。1.5 h の雨は
$`10 \times (180 \times 3 + 180 \times 6 + 1 \times 9)/3600`$ = 4.525 mm です。再開はステップ $`i_0`$ = 270(2700 s)の保存から
続け、再開の初めの雨を最後の更新のステップ $`m_{i_0}`$ = 180(30 分)の時刻で作るので(developer.md §7.8)、再開後の行は連続計算と
同じになります。再開の時刻 $`t_{i_0}`$ で作ると、次の更新(ステップ 360)の前の 89 ステップが 3 mm/h でなく 4.5 mm/h になり、
5400 s の S は 4.896 mm(相対差 8.2 %)です。

**系列の終わり。** p1_end の系列は p1_hold と同じ直線で、60 分の 6 mm/h で終わります。系列の最後の時刻からは最後の値を
続けるので([降雨・気象](../../docs/users_guide/forcing.md#降水list_precip)の `prval`)、最後の時刻ちょうどのステップ 360 の更新も、
その後のステップ 540 の更新も 6 mm/h を作ります。1.5 h の雨は $`10 \times (180 \times 3 + 180 \times 6 + 1 \times 6)/3600`$ = 4.517 mm
です。最後の時刻ちょうどの更新で 0 を作ると、次の更新までの 180 ステップの雨がなくなり、5400 s の S は 1.517 mm(相対差 0.66)です。

**出力 Pr。** 出力 Pr は降水強度を mm/h で表した値です。番号 $`k`$ の出力は時刻 $`k\Delta t_{\mathrm{file}}`$ で、そのステップの
強度を書きます($`k = 0`$ は開始時の計算 = ステップ 0 の規則。prtype = 3 では 1 枚目のフレーム)。p3_rr は
6・12 mm/30 分 → 12・24 mm/h に流出率を掛けて 9・18 mm/h で、ファイルの値そのもの(6・12)ではありません。p3_ic も
遮断の 0.75 倍で同じ 9・18 mm/h です。

```math
\mathrm{Pr}_k = 3.6 \times 10^{6}\, r_{i_k}\ \ (\mathrm{mm/h}),
\qquad
i_k = k\,\frac{\Delta t_{\mathrm{file}}}{\Delta t}\quad (k = 0, 1, \dots, 6)
```

**雨を置くセル。** 雨は prtype によらず領域内の陸のセル($`x > 0`$ かつ $`sw \le 0`$)だけに置き、海と領域外のセルの
降水強度は 0 です(developer.md §200.2)。分布ファイルの海と領域外の値は読みますが使わないので、−9999 や NaN でかまいません。
出力 Pr は海と領域外で 0 になります($`C_{\mathrm{land}}`$ は X0000 = 1 のセルの集まり)。

```math
r_{i,c} =
\begin{cases}
r_i & (c \in C_{\mathrm{land}})\\
0 & (\text{海・領域外})
\end{cases}
```

p3_mask の 3 枚目のフレームは 0 でない(陸 3 mm)ので、リストの後(ステップ 540 = 5400 s)の 0 は 3 枚目と区別できます。陸の
雨は水位 0 の海へ流れ出るので、p3_mask では S を雨の積算と比べません。

**分布ファイルの値とリストの検査。** 陸のセルの NaN は雨 0 とし、その数を画面に出します。陸のセルの負の値では止めます
(欠損値の −9999 などを陸のセルに取り込んだまま計算しないため)。海と領域外のセルの値は見ないので、欠損値はそこにだけ置けます。
prtype = 2 の分布は開始時に、prtype = 3 のフレームはそれを読む時刻に確かめるので、負の値のあるフレームではその時刻に止まり
ます。リストは 1 行に 1 ファイルで、末尾の空行は数えず、途中の空行は止めます(後のフレームの順がずれるため)。開始時にリストの
全部のファイルがあるかを確かめ、フレームはそれを読むときに開いて閉じるので、枚数に上限はありません。形式は `f_input_mode` で
選び(text・bil・GeoTIFF)、同じ値なら形式によらず同じ雨です(developer.md §200.2)。NaN の $`N_{\mathrm{nan}}`$ セルの雨が 0 に
なるので、そのフレームの間の S の増え方は $`(N_c - N_{\mathrm{nan}})/N_c`$ 倍です。

```math
S_{\mathrm{nan}}(T) = \frac{\rho\,\Delta t\left[(n-1)\,M_1\,\dfrac{N_c - N_{\mathrm{nan}}}{N_c} + n M_2 + n M_3\right]}{1000\,T_u}
```

p3_nan は $`(179 \times 6 \times 28/32 + 180 \times 12) \times 10 / 1800`$ = 17.221 mm、p2_nan は 1.5 mm の 28/32 倍で 1.3125 mm、
p3_many は全フレームが 6 mm なので $`540 \times 6 \times 10 / 1800`$ = 18.000 mm です。

**ビット一致の筋道。** 同じ時間を別の表現で与えた構成は、解決した $`T_u`$・$`T_l`$ が同じ 2 進の値になり、同じ演算を同じ順に
行うので Log.txt がバイト一致します。prtype = 3 では降水の計算を毎ステップ呼び、切替は $`n`$ ステップの境だけで判定するので、
`dt_prupdate` は効きません(§88.4)。再開は保存したステップ番号から同じ時間軸 $`t = t_0 + i\Delta t`$ を続け、再開の直後に
今の時刻を含むフレームを読み直し(§7)、prtype = 1・2 では最後の更新の時刻で雨を作るので(§7.8)、再開後の行は連続計算と
同じになります。p3_bil・p3_gtif は、f1〜f3.txt と同じ値(6・12・0 mm はどれも 32 ビット浮動小数点で誤差なく
書ける)を読むので、p3_def と同じ雨になります。

**遮断の回数。** prtype = 3 の降水の計算は毎ステップ呼ばれますが、分布を作り直すのはフレームの切替のステップと、再開の直後に
今のフレームを読み直すステップだけで、遮断はその作り直したステップだけに掛けます(§88.4)。固定遮断率のモデルは作った降水を
$`1 - \alpha`$ 倍に書き換えるので、作り直していないステップにも掛かると、同じ雨に掛け算が重なり、掛かるたびに $`1 - \alpha`$
倍に減っていきます。再開の直後に読み直したフレームにも、連続計算でそのフレームを読んだときと同じく 1 回だけ掛かれば、
再開後の行は連続計算と同じになります。p3_ic は 1 倍で作った降水に 0.75 を掛け、p3_rr は作るときに 0.75 を掛けるので、
水収支へ渡す降水は同じ倍精度の積になり、Log.txt はバイト一致します。出力 Pr は mm/h への換算と 0.75 の積の順が違うので
末尾の桁で違いうるものの、分布ファイルの書式(f12.4)では同じです。

**時刻の欄。** Log.txt と画面の各行の先頭、FILENUMBER.csv の 2 列目の時刻は、どれも幅 12 文字の文字列で、時刻の大きさで
書式が変わります(§160。Check_prmap.py の `ctime` が同じ規則で期待の文字列を作ります。␣ は空白)。

| 時刻 | 書式(幅 12 文字) | 例(この検定の Log.txt) |
|---|---|---|
| 1000 時間未満 | `hhh:mm:ss.ss` | `950:00:00.00` |
| 1000 時間〜100 万時間未満 | `hhhhhh:mm:ss`(秒の小数を落とす) | `␣␣1000:00:00` |
| 100 万時間〜10 億時間未満 | `hhhhhhhhh:mm`(秒を落とす) | `␣␣1000000:00` |
| 10 億時間以上 | `hhhhhhhhhhhh`(時だけ) | `␣␣1000000000` |

数値の時刻の列は、F 編集の決まった幅で書き、その幅に収まらない時刻は、同じ小数の桁数の最小の幅(Fortran の `f0.d`)で書きます
(§160.5)。幅に収まる時刻は決まった幅のまま(右寄せ)なので、列の幅が変わるのは収まらない行だけです。下の $`F_{w.d}`$ はこの
規則で書いた文字列で、Check_prmap.py は Python の `f"{x:15.3f}"` などで作ります(Python の書式の幅は最小の幅なので、収まらない
値はそのまま広がり、同じ規則になります)。

| 列 | 書式 | 幅を超える時刻 | 最小幅を確かめる構成 |
|---|---|---|---|
| FILENUMBER.csv の `t(s)` | `f15.3` | 1×10¹¹ s(約 3170 年)から | long_y(3.6e11 s から) |
| プローブの CSV の `t(hour)`・`t(min)` | `f14.5` | 1×10⁸ 時間・1×10⁸ 分(約 190 年)から | long_rec の `t(min)` |
| 測線の CSV の `t(hour)`・`t(min)` | `f13.4` | 同上 | long_rec の `t(min)` |
| ダムの CSV・構造物の流量の台帳の `t(hour)`・`t(min)` | `f13.4` | 同上 | long_rec の `t(min)` |
| summary.csv の `t(hour)` | `f11.5` | 1×10⁵ 時間(約 11.4 年)から | long_rec |
| summary.csv の `t(min)` | `f14.5` | 1×10⁸ 分から | long_rec |

出力の間隔と窓は、秒数を $`\Delta t`$ で割った最近接の整数のステップ数で判定します([時刻の管理](../../docs/users_guide/time.md#表示と出力の間隔))。
ステップの番号は既定の整数(上限 $`2^{31} - 1`$)なので、換算した値が上限以上なら上限にし(総ステップ数は上限を超えないので、
窓の終わりは計算の終わりと同じかより後になる)、総ステップ数が上限以上になる設定は開始時に止めます(§160.6)。窓の終わりの既定は `tt` で、long_rec では
$`t_{\mathrm{end}}/\Delta t = 7.2 \times 10^9`$ が上限を超えます。

計算は 1 つのステップの中で、Log.txt の行、分布のファイル、FILENUMBER.csv の行、記録の CSV の行の順に書き、行は書くたびに
ディスクへ出します(§277)。このため、どの瞬間に止めても、Log.txt の最後の行の時刻 $`t_L`$ より前の分布と記録は全部残ります。
行をその場で出さず、実行時ライブラリがまとめて(gfortran では 8 KB ずつ)書くのに任せると、止めたときに、まだ出していない分が
消えます(プローブの CSV で最大 49 行、FILENUMBER.csv で最大 178 行ほど)。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`i`$, $`N`$ | ステップの番号・時刻 $`t_N`$ までのステップの数 | — |
| $`\Delta t`$, $`t_i`$, $`T`$ | 時間刻み(10 s。long_* は上の表)・ステップ $`i`$ の終わりの時刻・計算時間(5400 s) | s |
| $`r_i`$ | ステップ $`i`$ の降水強度(地表に届く値) | m/s |
| $`\rho`$ | 流出率(`runoff_rate`。既定 1、`*_rr` は 0.75) | — |
| $`\alpha`$ | 降雨遮断の固定遮断率(`ic_alpha`。`p3_ic*` は 0.25、ほかは遮断なしで 0) | — |
| $`P_1(t)`$ | prtype = 1 の強度の系列(`prval`。p1_rr は 4 mm/h で一定、p1_hold は 0 分の 0 から 1 分あたり 0.1 mm/h の直線、p1_end は同じ直線を 60 分で終えて後は 6 mm/h) | mm/h |
| $`M`$, $`a(t)`$ | prtype = 2 の分布の値(24 mm)・倍率の系列(1 で一定。p2_hold は 0 分の 0 から 1 分あたり 0.1 の直線) | mm, — |
| $`n_u`$, $`m_i`$ | `dt_prupdate` に当たるステップの数(既定の 1 分で 6、*_hold は 180)・ステップ $`i`$ の雨を作った最後の更新のステップ | — |
| $`i_0`$ | 保存のステップ(再開はその次のステップから。*_save は 270) | — |
| $`M_k`$, $`k`$ | prtype = 3 の $`k`$ 枚目のフレームの値(6・12・0 mm)・フレームの番号 | mm, — |
| $`T_u`$ | 分布の値の積算時間(`dt_mapunit(_c)`) | s |
| $`T_l`$, $`n`$ | 分布ファイルの間隔(`dt_maplist(_c)`)・それに当たるステップの数(180) | s, — |
| $`S`$ | 領域平均の水深(Log.txt の S) | m |
| $`N_c`$, $`N_{\mathrm{nan}}`$ | 領域のセルの数(32)・分布の陸のセルのうち NaN のセルの数(4) | — |
| $`r_{i,c}`$, $`C_{\mathrm{land}}`$ | セル $`c`$ のステップ $`i`$ の降水強度・領域内の陸のセルの集まり(X0000 = 1) | m/s, — |
| $`\mathrm{Pr}_k`$, $`i_k`$ | 番号 $`k`$ の出力 Pr の値・そのステップ | mm/h, — |
| $`\Delta t_{\mathrm{file}}`$, $`\Delta t_{\mathrm{disp}}`$ | 分布出力の間隔(900 s。long_rec は 600 s)・Log.txt の行の間隔 | s |
| $`t_0`$, $`t_{\mathrm{end}}`$ | 開始時刻(`t0`。long_rec は 7.2e9 s、ほかは 0)・計算の終わりの時刻(`tt`) | s |
| $`\Delta t_{\mathrm{rec}}`$, $`t_k`$ | 記録の間隔(`dt_recrd`。long_rec は 10 s)・記録の $`k`$ 番目の行の時刻 $`t_0 + k\,\Delta t_{\mathrm{rec}}`$ | s |
| $`F_{w.d}(x)`$ | $`x`$ を幅 $`w`$・小数 $`d`$ 桁で書いた文字列(幅に収まらなければ小数 $`d`$ 桁の最小幅) | — |
| $`t_L`$ | 途中で止めた計算(stop_rec)の、Log.txt の最後の行の時刻 | s |
| $`N_{\mathrm{file}}`$, $`N_{\mathrm{rec}}`$ | stop_rec に残った FILENUMBER.csv の行の数・記録の CSV のデータの行の数 | — |

## 判定

`Run.sh` は 42 本を回した後(long_steps と入力の検査の 7 構成は止まることを終了コードで確かめ、stop_rec は途中で止める)、
`Check_prmap.py` に 34 構成と `restart`・`restart_ic`・`restart_p1`・`restart_p2` を渡し、次の 121 項目をすべて満たせば合格です
(1 つでも外れると終了コード 1)。reference は使いません。

**1. 終了時刻**(22 構成。p3_mask を含む)。Log.txt の最後の行の時刻 $`t_{\mathrm{last}}`$ が計算の終わりです。

```math
\lvert t_{\mathrm{last}} - 5400\ \mathrm{s} \rvert < 10^{-6}\ \mathrm{s}
```

**2. S の積算**(21 構成。p3_mask を除く)。Log.txt の $`t > 0`$ の全行(600 s ごとの 9 行)で、理論の S(Check_prmap.py の `expected`。上の
$`r_i`$ の積算)との相対差の最大です。理論が 0 の行(*_hold・p1_end の最初の更新の前の 600・1200 s)は、Log.txt の S も 0 であることを
求めます(分母を $`10^{-30}`$ m にするので、0 でなければ外れる)。Log.txt の 14 桁の表示の丸めによる相対差は、最小の正の S
(*_hold・p1_end の 1800 s。1 ステップ分の 8.33e−6 m)でも $`0.5 \times 10^{-14}\ \mathrm{m} / S_{\min}`$ = 6.0e−10 以下です。

```math
\max_{t_j > 0}\ \frac{\lvert S_{\mathrm{Log}}(t_j) - S(t_j) \rvert}{S(t_j)} < 10^{-9}
```

**3. 出力 Pr**(p1_rr・p2_rr・p3_rr・p3_ic)。番号 $`k`$ = 0〜6 の `Pr000k.txt` がそれぞれ 32 個の値を持ち、どの値も期待との差が
表示(f12.4)の丸めの範囲です。

```math
\lvert \mathrm{Pr}_k - 3.6 \times 10^{6}\, r_{i_k} \rvert \le 10^{-4}\ \mathrm{mm/h}
\qquad (k = 0, \dots, 6、32\ \text{セルすべて})
```

**4. 採用値と入力の検査の表示**(22 構成。26 項目)。`Screen_<構成>.log` の採用値の行(`precip: dt_maplist`・
`precip: dt_mapunit`・`precip: runoff_rate`・`intercept: ic_alpha` で始まる行)が、種類ごとに次の表の行と行全体(前後の空白を
除く)で一致し、表にない行は出ないこと(22 項目)。p2_prio の行に "(default)" が付かないことと、流出率・遮断を与えない構成に
流出率・遮断の行が出ないことも、これで確かめます。この種類に入らない表の行(リストの終わり・NaN の数・リストの枚数。表の
後ろの 4 行)は、その文が画面の記録のどれかの行に含まれること(4 項目)。

| 構成 | 画面に出るはずの行 |
|---|---|
| p2_def・p2_rr・p2_hold・p2_nan | `precip: dt_mapunit = 1440.00000 min (default)` |
| p2_min・p2_c1h・p2_c60 | `precip: dt_mapunit = 60.00000 min` |
| p2_prio | `precip: dt_mapunit = 1440.00000 min` |
| p3_def・p3_c30・p3_prupdate・p3_rr・p3_ic・p3_mask・p3_nan・p3_bil・p3_gtif・p3_many | `precip: dt_maplist = 30.00000 min (180 steps)` と `precip: dt_mapunit = 30.00000 min (default)` |
| p3_unit | `precip: dt_maplist = 30.00000 min (180 steps)` と `precip: dt_mapunit = 60.00000 min` |
| p1_rr・p2_rr・p3_rr | `precip: runoff_rate = .75000 (applied to the rainfall and Pr)` |
| p3_ic | `intercept: ic_alpha = 0.2500` |
| p1_hold・p1_end | (どの種類の行も出ない) |
| p3_mask | `precip: the precipitation map list (3 frames) has ended; rainfall is 0 from here` |
| p2_nan | `precip: data_prmap/prmap_nan.txt: NaN on 4 land cell(s), treated as 0` |
| p3_nan | `precip: data_prmap/n1.txt: NaN on 4 land cell(s), treated as 0` |
| p3_many | `precip: 1100 precipitation map files listed, all found` |

**5. Log.txt のビット一致**(8 構成)。p2_c1h・p2_c60 は p2_min と、p2_prio は p2_def と、p3_c30・p3_prupdate・p3_bil・p3_gtif は
p3_def と、p3_ic は p3_rr と Log.txt がバイト一致します($`N_{\mathrm{diff}}`$ は違うバイトの数)。

```math
N_{\mathrm{diff}}\left(\texttt{result\_X/Log.txt},\ \texttt{result\_Y/Log.txt}\right) = 0
```

**6. 再開**(4 項目)。p3_restart・p3_ic_restart・p1_hold_restart・p2_hold_restart のそれぞれで、`Log.txt` の $`t > 2700`$ s の
行が 5 行以上あり、どの行も同じ時刻の連続計算(cont。p3_prupdate・p3_ic・p1_hold・p2_hold)の `Log.txt` の行と行ごと(進捗の
列を含む文字列全体)一致します。

```math
N_{\mathrm{row}}(t > 2700\ \mathrm{s}) \ge 5,
\qquad
\mathrm{Log}_{\mathrm{restart}}(t) = \mathrm{Log}_{\mathrm{cont}}(t)
```

**7. 時刻の欄**(long_h・long_y・long_rec。各 4 項目)。(a) Log.txt のデータの行(2 列目が % で終わる行。繰り返し出る見出しの
行は除く)の $`j`$ 番目($`j = 0, 1, \dots`$)の先頭 12 文字が $`\mathrm{ctime}(t_0 + j\,\Delta t_{\mathrm{disp}})`$ に一致し、
13 文字目が空白で、行の数 $`N_{\mathrm{row}}`$ が計算の終わり $`t_{\mathrm{end}}`$ に合うこと。(b) 先頭 12 文字に `*`(桁あふれ)が
なく、現れる書式の組がちょうど long_h は `h:mm:ss` と `h:mm:ss.ss`、long_y は時だけ・`h:mm`・`h:mm:ss.ss`、long_rec は `h:mm` で
あること。(c) FILENUMBER.csv が 3 行以上あり、全行の 2 列目が $`\mathrm{ctime}(t_0 + i\,\Delta t)`$($`i`$ は 4 列目のステップ)に
一致すること。(d) 全行の 3 列目 `t(s)` が $`F_{15.3}(t_0 + i\,\Delta t)`$ に一致すること(文字列の一致)。

```math
\mathrm{Log}_j[1..12] = \mathrm{ctime}(t_0 + j\,\Delta t_{\mathrm{disp}}),
\qquad
\lvert (N_{\mathrm{row}} - 1)\,\Delta t_{\mathrm{disp}} - (t_{\mathrm{end}} - t_0) \rvert < 10^{-6}\, (t_{\mathrm{end}} - t_0)
```

**8. 記録の時刻の列**(long_rec。7 項目)。(a)〜(d) プローブ・測線・ダム・カルバートの CSV のデータの行が 61 行($`t_0`$ から
600 s 後まで 10 s ごと)あり、$`k`$ 番目($`k = 0, 1, \dots`$)の `t(hour)`・`t(min)` が下の文字列に一致し($`(w, d)`$ は
プローブが (14, 5)、ほかが (13, 4))、ファイルに `*` がないこと。(e) summary.csv にプローブと測線の行が 1 行ずつあること。
(f)(g) その行の `t(hour)`・`t(min)` が、流量(プローブは q、測線は Q)が最大の記録の行の時刻 $`t_{\max}`$ を書いた
文字列に一致し(表示の桁で同じ最大の行が複数あれば、そのどれか)、`Qmax` がその最大 $`Q_{\max}`$ と表示の丸めの範囲で合い、
ファイルに `*` がないこと。

```math
\mathrm{CSV}_k = \left(F_{w.d}(t_k/3600),\ F_{w.d}(t_k/60)\right),
\qquad
\mathrm{summary} = \left(F_{11.5}(t_{\max}/3600),\ F_{14.5}(t_{\max}/60)\right),
\qquad
\lvert Q_{\mathrm{summary}} - Q_{\max} \rvert \le 0.5 \times 10^{-d} + 0.5 \times 10^{-5}
```

**9. 出力の窓と総ステップ数**(long_rec・long_steps。2 項目)。(a) long_rec で $`t_{\mathrm{end}}/\Delta t > 2^{31} - 1`$ であり、
FILENUMBER.csv の集計(9998・9999)より前の番号がちょうど 0 と 1(600 s 後の定時の出力)であること(記録の 61 行は項目 8 が
確かめる)。(b) long_steps が開始時に止まり(終了コードが 0 でないことを Run.sh・Run_MPI.sh が確かめる)、画面の記録に
`ERROR: list_sysparam: the number of steps (tt - t0) / dt exceeds the largest step number` が出ること。

```math
\frac{t_{\mathrm{end}}}{\Delta t} > 2^{31} - 1,
\qquad
\{k\} = \left\{0, 1, \dots, \frac{t_{\mathrm{end}} - t_0}{\Delta t_{\mathrm{file}}}\right\}
```

**10. 雨を置くセル**(p3_mask。2 項目)。(a) `result_p3_mask/X0000.txt` の陸(1)・海(2)・領域外(0)のセルの数が 22・8・2 である
こと(平面が意図どおりであること)。(b) 番号 $`k`$ = 0〜6 の `Pr000k.txt` で、陸のセルの値がどれも期待との差が表示の丸めの範囲で、
海と領域外のセルの値がどれも 0 であること(NaN は外れ)。

```math
\lvert \mathrm{Pr}_{k,c} - 3.6 \times 10^{6}\, r_{i_k} \rvert \le 10^{-4}\ (c \in C_{\mathrm{land}}),
\qquad
\lvert \mathrm{Pr}_{k,c} \rvert \le 10^{-4}\ (c \notin C_{\mathrm{land}}),
\qquad (k = 0, \dots, 6)
```

**11. 分布ファイルの検査で止まる構成**(p2_neg・p3_neg・p3_nofile・p3_blank・ica_nan・ics_nan・temp_nan。7 項目)。終了コードが
0 でなく(`Run.sh`・`Run_MPI.sh` が確かめる)、画面の記録に次の停止のメッセージがあること(文字列の一致。表の … の後の文は
比べない)。p3_neg は 2 枚目のフレームを読むとき、temp_nan は気温の地図を読む最初のステップ、ほかは開始時に止まります。

| 構成 | 画面に出るはずの停止のメッセージ |
|---|---|
| p2_neg | `ERROR: precip: data_prmap/prmap_neg.txt has negative values on 1 land cell(s)` |
| p3_neg | `ERROR: precip: data_prmap/neg2.txt has negative values on 1 land cell(s)` |
| p3_nofile | `ERROR: list_precip: precipitation map not found: data_prmap/f2_missing.txt (line 2 of fn_maplist)` |
| p3_blank | `ERROR: list_precip: line 2 of fn_maplist (data_prmap/maplist_blank.txt) is empty` |
| ica_nan | `list_intercept_fixed: fn_icalpha has a value outside [0,1) or NaN at cell      3      4         NaN` |
| ics_nan | `list_intercept_initloss: fn_icsmax has a negative or NaN value at cell      3      4         NaN` |
| temp_nan | `ERROR: list_meteo: data_prmap/temp_nan.txt has 1 land cells with NaN or values below absolute zero` … |

**12. 途中で止めた計算**(stop_rec。6 項目)。(a) 計算が途中で止まっていること(Log.txt のデータの行が 12 行以上あり、画面の記録に
正常終了の文がなく、計算の終わりに書く summary.csv がない)。(b) FILENUMBER.csv の番号が 0 からの連番で、行の数
$`N_{\mathrm{file}}`$ が $`t_L`$ より前の分布の数以上あり、番号 0・1 の行が long_rec とバイト一致し、載っている番号の `H` のファイルが
どれも最後まで書かれていること(8 行 × 4 個)。(c)〜(f) プローブ・測線・ダム・カルバートの CSV のデータの行の数
$`N_{\mathrm{rec}}`$ が $`t_L`$ より前の記録の数以上あり、見出しと始めの 61 行が long_rec のファイルの全体とバイト一致すること。
止めた瞬間に書きかけだった行(改行のない最後の行)は数えません。

```math
N_{\mathrm{file}} \ge \left\lceil \frac{t_L - t_0}{\Delta t_{\mathrm{file}}} \right\rceil,
\qquad
N_{\mathrm{rec}} \ge \frac{t_L - t_0}{\Delta t_{\mathrm{rec}}}
```

## 結果

![結果: 水深と理論、相対差と許容、出力 Pr、保存と再開](figs/result.webp)

**図 2** (a) 領域平均の水深 S(Log.txt、600 s ごと。対数軸)と理論(各ステップの強度の積算)。解釈の違う 7 構成を描き、
別表現の構成は対応する構成と同じ値です(項目 5)。右端の数字は 5400 s の S (mm)、矢印は p2_def と p2_min の比(24 倍)です。
(b) S の最大の相対差(項目 2。S を比べない p3_mask は除く)。灰色の帯は許容(相対 1e−9 未満)、縦の棒は Log.txt の 14 桁の
表示の丸めの上限、破線は単位を取り違えたときの相対差の下限 0.96 です。(c) 流出率 0.75 の構成と p3_ic(×。p3_rr と重なる)の
出力 Pr(印。32 セルとも同じ値)と、各ステップの強度 × 3.6e6(線。項目 3)。p3_mask は陸の 22 セルの値(●)と、海・領域外の
10 セルの値の絶対値の最大(×)です(項目 10)。(d) 保存と再開の 2 組の S と理論(項目 6)。上の組は p3_prupdate
(連続)・p3_save・p3_restart(◇)、下の組は遮断を併用した p3_ic(連続)・p3_ic_save・p3_ic_restart(◆)です。右の一覧は
項目 5 の組です。(e) p1_hold・p2_hold の雨(同じ値)。細線は系列の値、太線は使う値(最後の更新の値。● は更新)、破線は
45 分の再開の初めに雨を再開の時刻で作り直したとき(理論)です。■ は p1_end の系列の最後の点(60 分・6 mm/h)で、p1_end の
使う値は 90 分の最後のステップ(6 mm/h)を除いて p1_hold と同じです。灰色の破線は、p1_end の最後の時刻ちょうどの更新で 0 を
作るとき(理論)です。(f) 更新の間の保存と再開の S と理論(項目 6)。破線は再開の
時刻で作り直したときの理論で、5400 s の S は 4.896 mm(連続計算は 4.525 mm)です。

![結果: 時刻の欄の書式、書式が変わる前後の行、数値の時刻の列の文字列](figs/result_time.webp)

**図 3** 時刻の欄(項目 7・8)。(a) long_h・long_y・long_rec の Log.txt と FILENUMBER.csv の行の時刻(対数軸。左端は t = 0)と
書式の範囲。破線の枠は long_y の FILENUMBER.csv の `t(s)` の列を最小幅で書く行(1×10¹¹ s から)です。(b) 書式が変わる前後の
Log.txt の行の先頭 12 文字(結果のファイルから。␣ は空白)。(c) 数値の時刻の列の文字列(結果のファイルから)。枠は書式の幅で、
色の文字は幅に収まらずに広げた分です。

| 構成 | 5400 s の S(Log.txt) | 理論 | 最大の相対差 | 項目 3〜5 |
|---|---|---|---|---|
| `p2_def` | 0.00150000000000 m | 1.500 mm | 2.0e−11 | 表示 |
| `p2_min` | 0.03600000000000 m | 36.000 mm | 1.9e−16 | 表示 |
| `p2_c1h` | 0.03600000000000 m | 36.000 mm | 1.9e−16 | 表示、p2_min とバイト一致 |
| `p2_c60` | 0.03600000000000 m | 36.000 mm | 1.9e−16 | 表示、p2_min とバイト一致 |
| `p2_prio` | 0.00150000000000 m | 1.500 mm | 2.0e−11 | 表示、p2_def とバイト一致 |
| `p3_def` | 0.01796666666667 m | 17.967 mm | 5.5e−13 | 表示 2 行 |
| `p3_c30` | 0.01796666666667 m | 17.967 mm | 5.5e−13 | 表示 2 行、p3_def とバイト一致 |
| `p3_unit` | 0.00898333333333 m | 8.983 mm | 1.1e−12 | 表示 2 行 |
| `p3_prupdate` | 0.01796666666667 m | 17.967 mm | 5.5e−13 | 表示 2 行、p3_def とバイト一致 |
| `p1_rr` | 0.00450000000000 m | 4.500 mm | 1.9e−16 | Pr = 3 mm/h(7 枚)、表示 |
| `p2_rr` | 0.00112500000000 m | 1.125 mm | 1.9e−16 | Pr = 0.75 mm/h(7 枚)、表示 2 行 |
| `p3_rr` | 0.01347500000000 m | 13.475 mm | 1.9e−16 | Pr = 9・9・18・18・0・0・0 mm/h、表示 3 行 |
| `p3_ic` | 0.01347500000000 m | 13.475 mm | 1.9e−16 | Pr = 9・9・18・18・0・0・0 mm/h、表示 3 行、p3_rr とバイト一致 |
| `p3_mask` | (比べない) | 陸 20.967 mm | — | 陸 22 セルの Pr = 12・12・24・24・6・6・0 mm/h、海と領域外 10 セルは 0、表示 3 行 |
| `p1_hold` | 0.00452500000000 m | 4.525 mm | 4.0e−10 | 表示なし |
| `p2_hold` | 0.00452500000000 m | 4.525 mm | 4.0e−10 | 表示 |
| `p1_end` | 0.00451666666667 m | 4.517 mm | 4.0e−10 | 表示なし |
| `p2_nan` | 0.00131250000000 m | 1.3125 mm | 2.3e−11 | 表示 2 行 |
| `p3_nan` | 0.01722083333333 m | 17.221 mm | 1.9e−13 | 表示 3 行 |
| `p3_bil` | 0.01796666666667 m | 17.967 mm | 5.5e−13 | 表示 2 行、p3_def とバイト一致 |
| `p3_gtif` | 0.01796666666667 m | 17.967 mm | 5.5e−13 | 表示 2 行、p3_def とバイト一致 |
| `p3_many` | 0.01800000000000 m | 18.000 mm | 1.9e−16 | 表示 3 行 |

- 21 構成とも S は理論と Log.txt の 14 桁で合います。最大の相対差は p1_hold・p2_hold・p1_end の 1800 s の 4.0e−10 で、表示の丸めの
  上限(この S で 6.0e−10)の内側です(許容 1e−9 との余裕は 2.5 倍)。*_hold・p1_end を除くと最大は p2_nan の 600 s の
  2.3e−11(上限 3.4e−11)で、余裕は 40 倍余りです。S が 14 桁でちょうど書ける構成の 1.9e−16 は、倍精度の丸め(1 ulp 程度)です
  (図 2 (b))。項目 1 は 22 構成とも合格です(Log.txt は 0〜5400 s の 10 行)。
- prtype = 3 の構成のうち、p3_nan・p3_many を除く 8 構成の最大の相対差は、どれもフレームの境の 1800 s の行です。p3_def のこの行の S は 6.0333 mm
  (1 枚目の 179 ステップの 5.9667 mm と、2 枚目の 1 ステップの 0.0667 mm)です。フレームの切替をステップの始まりの時刻で
  判定したとすると 6.0000 mm で、相対差 5.5e−3 なので、項目 2 はこの違いも捉えます。
- 出力 Pr は 4 構成の 7 枚とも、32 セルすべてが期待の値に表示の 4 桁で一致します(差 0)。p3_rr と p3_ic の Pr0002(1800 s)
  は、そのステップが 2 枚目のフレームを使うので 18 mm/h です(図 2 (c))。
- p3_mask の X0000 は陸 22・海 8・領域外 2 セルで、出力 Pr は 7 枚とも、陸のセルが期待の値(差 0)、海と領域外のセルが 0 です。
  フレームの海と領域外の値(−9999 と NaN)はどの出力にも出ません。Pr0006(5400 s = ステップ 540)は、3 枚目のフレームの
  陸の値(3 mm/30 分 = 6 mm/h)ではなく 0 で、リストの後を 0 にする規則どおりです(図 2 (c))。雨を海と領域外のセルにも置くと、
  海と領域外の Pr が −19998 mm/h(−9999 mm/30 分)と NaN になり、項目 10 (b) が外れます。陸の水深は変わりません(流れの計算は
  海と領域外のセルの雨を使わないため。どちらもそう置くコードで回した値。developer.md §200.2)。
- 入力の検査: p2_nan・p3_nan は NaN の 4 セルの雨が 0 になり、S が理論の 1.3125 mm・17.221 mm に合い、画面に NaN の数 4 が
  出ます。p3_bil・p3_gtif の Log.txt は p3_def とバイト一致します。p3_many は開けるファイルの数を 64 に絞っても最後まで回り、
  1100 枚と表示します。止まる 7 構成は、どれも表のメッセージで止まり(終了コード 1)、p3_neg は 2 枚目のフレームを読む 30 分
  (ステップ 180)で止まるので、Log.txt は 20 分の行までです。分布ファイルを開始時に全部開いておき、陸のセルの値を確かめずに
  使うと、p3_many は開けるファイルの数(64)に当たって止まり(絞らなくても末尾の空行をファイルとして開こうとして止まる)、
  p3_nan の S が NaN になり、p2_neg・p3_neg は負の雨のまま最後まで回り(S は 1.4512 mm・17.405 mm)、p3_gtif は GeoTIFF の
  リストを受け付けずに止まります(そう作るコードで回した値。developer.md §200.2)。
- prtype = 3 の再開の 2 構成では、どちらも `Log.txt` の $`t > 2700`$ s の 5 行(50〜90 分)が連続計算と行ごと一致します。再開の行
  (2700 s。S は p3_restart が 12.0333 mm、p3_ic_restart が 9.0250 mm)は連続計算に同じ時刻の行がないので比べません
  (図 2 (d))。p3_save・p3_ic_save の Log.txt は 2400 s の行で終わります(2700 s は 600 s の倍数ではない)。
- 遮断の回数の判定の効き方: 作り直していないステップにも遮断を掛けたとすると、p3_ic の雨はフレームの中で毎ステップ
  0.75 倍に減り、5400 s の S は 0.275 mm(正しくは 13.475 mm)で、項目 2 と項目 5 が外れます。再開の直後に読み直した
  フレームに遮断を掛けないとすると、p3_ic は p3_rr と一致したままで、p3_ic_restart の再開後の 5 行がすべて違い(5400 s の
  S は 14.958 mm)、項目 6 だけがこれを捉えます(どちらもコードを変えて回した値。developer.md §7.7)。
- 降水の保持: p1_hold・p2_hold の Log.txt は、600・1200 s の行が 0(最初の更新の前)、1800 s の行が 1 ステップ分の
  0.0083 mm で、5400 s の S は 4.525 mm です。p1_hold_restart・p2_hold_restart は、`Log.txt` の $`t > 2700`$ s の 5 行が
  連続計算と行ごと一致します(図 2 (e)(f))。再開の初めの雨を再開の時刻で作ると、3000 s から後の 5 行がすべて違い
  (5400 s の S は 4.896 mm。相対差 8.2 %)、項目 6 が外れます(そう作るコードで回した値も同じ。developer.md §7.8)。
- 系列の終わり: p1_end の Log.txt は 60 分の行まで p1_hold と同じで、60 分の更新から雨は 6 mm/h のまま続き(600 s ごとの
  行の増分は 1.0 mm)、5400 s の S は 4.517 mm です(図 2 (e))。最後の時刻ちょうどの更新で 0 を作ると、S は 60〜80 分の行で
  1.500 mm に止まり、5400 s で 1.517 mm(相対差 0.66)になって、項目 2 が外れます(そう作るコードで回した値も同じ。
  developer.md §88.6)。
- 時刻の欄: long_h の Log.txt は 23 行(950 時間までの 20 行が `hhh:mm:ss.ss`、1000 時間からの 3 行が `hhhhhh:mm:ss`)、
  FILENUMBER.csv は 5 行です。long_y の Log.txt は 1201 行(0 時間の 1 行、100 万〜9 億 9900 万時間の 999 行、10 億時間からの
  201 行)で、36 行ごとに繰り返す見出しの行(34 行)は数えません。FILENUMBER.csv は 15 行です。long_rec の Log.txt は 11 行
  (`␣␣2000000:00` から `␣␣2000000:10`)、FILENUMBER.csv は 4 行です(図 3 (a)(b))。
- 数値の時刻の列: long_y の FILENUMBER.csv の `t(s)` は、番号 0 の行が幅 15 の `0.000`、番号 1(1 億時間 = 3.6e11 s)からの
  14 行が最小幅(`360000000000.000` などの 16〜17 文字)です。long_rec のプローブ・測線・ダム・カルバートの CSV は 61 行とも、
  `t(hour)` が決まった幅(プローブは `␣2000000.00000`、ほかは `␣2000000.0000`)、`t(min)` が最小幅(プローブは
  `120000000.00000`〜`120000010.00000` の 15 文字、ほかは 14 文字)で、10 s ごとの時刻の差(0.16667 分)が全行に残ります。
  summary.csv の最大の時刻は、プローブが 90 s 後(`2000000.02500`・`120000001.50000`。q の最大 0.00623 m²/s)、測線が 40 s 後
  (`2000000.01111`・`120000000.66667`。Q の最大 0.61169 m³/s。初めの東向きの流れの −0.37 m³/s から、壁で返った西向きの流れ)で、
  どちらも最大の記録の行の時刻です(図 3 (c))。
- 出力の窓と総ステップ数: long_rec は `tt / dt` = 7.2×10⁹ でも、FILENUMBER.csv に番号 1(ステップ 600)の定時の出力があり、
  記録は 61 行とも出ます。long_steps は開始時に `ERROR: list_sysparam: the number of steps (tt - t0) / dt exceeds the largest step
  number 2147483647; …` を出して止まります(終了コード 1)。
- 途中で止めた計算: 止まる時刻は、回すたびに違います。逐次の 1 回の例では、Log.txt が 20 行(19 分)で止まり、FILENUMBER.csv は 2 行、
  記録は 119 行ずつ残りました(下限は 2 行と 114 行)。行をその場で出さないコードでは、FILENUMBER.csv が空(0 バイト)で、記録の終わりの
  部分も欠け、逐次で 287 回止めて 287 回とも項目 12 が外れます。その場で出すコードは、288 回とも合格です(developer.md §277.4)。
- 都合の悪い点: 幅に収まらない行は列の幅が広がるので、long_y の FILENUMBER.csv の `t(s)` の列は、番号 0 の行と番号 1 からの
  行で幅が違います。カンマで区切って読めば値はそろいますが、文字の位置で列を切り出す読み方では読めません。

## 限界

- 陸のセルの値はどの構成も一様なので、セルごとに違う値は確かめていません。分布の空間の並び(行・列の向き)は p3_mask だけで
  確かめます(フレームの海と領域外の値 −9999・NaN が陸のセルへ移れば項目 10 (b) が外れる)。系列の補間と `dt_prupdate` による
  更新の間の保持は 2 点の直線の系列(*_hold)で、系列の最後の時刻とその後の値(最後の値で続ける規則)は p1_end(prtype = 1)で
  確かめます。prtype = 2 の系列の最後の時刻は確かめていません(評価は prtype = 1 と同じコード)。
- f3.txt が全セル 0 なので、リストの枚数を超えたフレーム(ステップ 540)を 0 にする規則は、p3_mask の出力 Pr の最後の 1 枚
  (5400 s)だけで確かめます。S の積算では区別できません。
- 海と領域外のセルの扱いは prtype = 3 だけで確かめます(prtype = 1・2 は同じ規則のコードですが、この検定の構成は全セルが陸
  です)。陸のセルの NaN は数と S だけを比べ、どのセルが 0 になったかは確かめていません。GeoTIFF の欠損値(nodata)・圧縮
  した GeoTIFF・ヘッダのない bil は含みません(読み方そのものは [test/gtif](../gtif/README.md) が確かめます)。
- p3_many の 1100 行は同じ `f1.txt` なので、ファイルごとに値の違う長いリストは含みません。開けるファイルの数を絞るのは逐次の
  `Run.sh` だけで、`Run_MPI.sh` は絞らずに回します(mpirun 自身が多くのファイルを開くため)。陸のセルの負の値は、そのフレームを
  読む時刻に見つかるので、長い計算では途中で止まります(開始時に全部のフレームは読みません)。
- `dt_maplist` が Δt で割り切れないときの丸め(nint)、`dt_mapunit`・`dt_maplist` が 0 以下のときの停止、負の流出率での
  停止、周期強制(`t_cycle`)との併用は含みません。
- 遮断は、固定遮断率の一様な値と prtype = 3 の組み合わせだけを確かめます。遮断率の分布ファイルと初期損失のモデル(途中の
  状態の保存 → 再開を含む)は [test/sfzone](../sfzone/README.md) が prtype = 1 で確かめ、初期損失と prtype = 3 の組み合わせ
  (フレームの境の直前・直後の再開を含む)は、手で回して連続計算と一致した記録(developer.md §7.7)があるだけで、ここの
  判定には含みません。積雪・降水の標高補正(`f_prec_lapse`)と併用したときの Pr と、標高補正を掛けた雨の再開(標高が変わる
  計算では中断なしの計算と一致しない。[中断と再開](../../docs/users_guide/restart.md#中断なしランとの一致))も含みません。BMI で外から与える降水は
  流出率を通らない契約で(§88.5)、ここでは確かめていません。
- 時刻の欄は、負の時刻と 1 兆時間以上(`*`)を含みません。数値の時刻の列は、long_rec の短い計算(開始時刻が大きく、ステップの
  数は 600)で書き方を確かめるだけで、ステップの数の多いとても長い計算そのものは含みません。分水・ポンプの台帳(カルバートと
  同じ書き方)と、水質・蒸発散などのほかの CSV の時刻の列(秒を最小幅の `f0.2` で書く)は確かめていません。
- 出力の窓は、窓の終わりの既定 `tt` の換算が上限を超える場合だけを確かめます。明示した大きな `st_*`・`et_*` や出力の間隔が
  上限を超える場合(同じ換算で上限にする)と、上限のすぐ下の総ステップ数で計算が回ることは含みません。
- 途中で止める検定は、計算のプログラムだけを止めます。電源が切れたとき・計算機が落ちたとき(OS がディスクに書き終えていない分)は
  確かめていません。水質・蒸発散・流木などのほかの記録(同じように 1 行ごとに出す)も、この構成には含みません。記録の 1 種類だけが
  その場で出なくなった場合は、止まった時刻によって、1 回の実行では見のがすことがあります(その場で出さないコードで止めた 287 回の
  うち、外れた回の割合は、プローブ 84 %・カルバート 88 %・ダム 93 %・測線 95 %・FILENUMBER.csv 100 %)。
- CI の MPI のジョブでは逐次との Log.txt の比較が行われません(実行の節)。手元で `Run.sh` の後に `Run_MPI.sh` を回すと
  比べます。

## 実行

```
make
./Run.sh            # 逐次(42 本 + 判定。経過時間で数秒)
./Run_MPI.sh 2      # MPI(N ランク。既定 2。行が 8 なので N ≤ 4)
python3 Fig.py      # 図 1〜3 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference との比較はしません。合否は `Run.sh` が `Check_prmap.py` の項目 1〜12 で判定し、逐次の Log.txt を `result_serial/` に
写します。`Run_MPI.sh N` は同じ 42 本を N ランクで回して同じ判定をし、`result_serial/` があれば、29 本(25 構成と
p3_restart・p3_ic_restart・p1_hold_restart・p2_hold_restart)の Log.txt を逐次の写しとバイトで比べます(違えば失敗)。毎 push の CI(ci.yml)は逐次の `Run.sh` と MPI の
`./Run_MPI.sh 2` を回します。MPI のジョブは逐次を回さないので、そこでは逐次との比較はなく、`Check_prmap.py` の判定だけです。
`Run_MPI.sh` は `result_<構成>/`・`save/`・`save_ic/`・`save_hold1/`・`save_hold2/`・`Screen_<構成>.log` を上書きします。Fig.py は `Run.sh` の結果を読みます。

| ファイル | 内容 |
|---|---|
| `param_p1_*.txt`・`param_p2_*.txt`・`param_p3_*.txt` | 降水の 26 構成(うち入力の検査が 9)と保存・再開の 4 組(p3_save・p3_restart、p3_ic_save・p3_ic_restart、p1_hold_save・p1_hold_restart、p2_hold_save・p2_hold_restart)。`param_p3_ic*.txt` は遮断の設定(`&list_intercept`・`&list_intercept_fixed`)も同じファイルに持つ(`fn_intercept = '-'`) |
| `param_ica_nan.txt`・`param_ics_nan.txt`・`param_temp_nan.txt` | 雨と一緒に読む分布(固定遮断率・初期損失の最大貯留量・気温)の NaN で止まる 3 構成 |
| `param_long_h.txt`・`param_long_y.txt`・`param_long_rec.txt` | 時刻の欄の 3 構成(雨なし) |
| `param_long_steps.txt` | 総ステップ数が上限を超え、開始時に止まる構成(項目 9) |
| `param_stop_rec.txt` | 途中で止める構成(項目 12。long_rec と `tt`・`dir_result` だけが違う) |
| `data_prmap/` | `prmap.txt`(全セル 24 mm)、`maplist.txt` と `f1.txt`〜`f3.txt`(全セル 6・12・0 mm)。p3_mask の `mask.txt`・`sw.txt`(領域マスク・海域マスク)、`maplist_mask.txt` と `m1.txt`〜`m3.txt`(陸 6・12・3 mm)。入力の検査の `prmap_nan.txt`・`prmap_neg.txt`・`n1.txt`・`neg2.txt`・`b1`〜`b3.bil`(と `.hdr`)・`g1`〜`g3.tif`・`maplist_{nan,neg,nofile,blank,bil,gtif,many}.txt`・`icalpha_nan.txt`・`icsmax_nan.txt`・`temp_nan.txt`・`tempmap_nan.txt` |
| `make_frames.py` | 入力の検査の分布ファイルとリストを作る(コミット済みなので、通常は回さなくてよい) |
| `Run.sh`・`Run_MPI.sh` | 42 本の実行と判定、逐次の Log.txt の写しと MPI との比較 |
| `run_stop.sh` | stop_rec を始めて途中で止める(`Run.sh`・`Run_MPI.sh` が呼ぶ) |
| `Check_prmap.py` | 判定(項目 1〜12) |
| `Fig.py` | 図 1〜3 |
| `result_<構成>/` | Log.txt と H などの分布。`*_rr` と p3_ic は Pr0000〜Pr0006、p3_mask は Pr0000〜Pr0006 と X0000、long_h・long_y・long_rec・stop_rec は FILENUMBER.csv、long_rec・stop_rec は `probes/`・`fluxes/`・`dams/`・`structures/`、long_rec は summary.csv も判定に使う |
| `Screen_<構成>.log` | 画面の記録(項目 4 で採用値と入力の検査の行を、項目 9・11 で停止のメッセージを探し、項目 12 で正常終了の文がないことを見る) |
| `save/` | p3_save が 2700 s に保存した状態(p3_restart が読む) |
| `save_ic/` | p3_ic_save が 2700 s に保存した状態(p3_ic_restart が読む) |
| `save_hold1/`・`save_hold2/` | p1_hold_save・p2_hold_save が 2700 s に保存した状態(p1_hold_restart・p2_hold_restart が読む) |
| `result_serial/` | `Run.sh` が残す 29 本の Log.txt の写し(`Log_<構成>.txt`。`Run_MPI.sh` が比べる) |

## 関連文書

- [降雨・気象](../../docs/users_guide/forcing.md#降水list_precip) — prtype・`dt_mapunit`・`dt_maplist`・`runoff_rate` の設定
- [降雨遮断](../../docs/users_guide/forcing.md#降雨遮断list_intercept) — 遮断のモデルの選び方と `&list_intercept_fixed` の設定。
  式は[降雨・気象のモデルの解説](../../docs/users_guide/forcing_models.md#1-降雨遮断)
- [地理情報](../../docs/users_guide/geoinfo.md#領域マスク計算対象の限定) — 領域マスク・海域マスクと出力 X0000 の値
- [時刻の管理](../../docs/users_guide/time.md#文字列での時間指定_c) — 単位付きの文字列(`_c`)の書式。出力の間隔と窓のステップ数への
  換算は[表示と出力の間隔](../../docs/users_guide/time.md#表示と出力の間隔)
- [入出力の形式](../../docs/users_guide/io.md#出力ファイルの体系) — 出力 Pr、FILENUMBER.csv と Log.txt の時刻の欄、数値の時刻の列。
  分布ファイルの形式(text・bil・GeoTIFF)は[入力形式](../../docs/users_guide/io.md#入力形式f_input_mode)
- [計算を途中で止めたとき](../../docs/users_guide/io.md#計算を途中で止めたとき) — 残るもの・残らないもの
- [計測](../../docs/users_guide/record.md) — プローブ・測線の CSV と summary.csv の列
- [内部水理構造物](../../docs/users_guide/structure.md#出力確認) — ダムの CSV と構造物の流量の台帳の列
- [中断と再開](../../docs/users_guide/restart.md#中断なしランとの一致) — 再開の時間軸と中断なしの計算との一致
- developer.md §88(仕様 §88.1、`dt_prupdate` との関係 §88.4、流出率と出力 Pr §88.5、系列の最後の時刻 §88.6)・§7(再開で
  今のフレームを読み直す。遮断を併用した再開と遮断の回数の検定は §7.7、再開の初めの雨を最後の更新の時刻で作るのは §7.8)・
  §160(時刻の欄。数値の時刻の列は §160.5、出力の窓のステップ数への換算は §160.6)・§200.2(雨を置くセル、分布ファイルの
  検査と読み方)・§277(行を書くたびにディスクへ出す)
- 同じ単位の規約の検定: [test/tide](../tide/README.md) の構成 3・3'・3''(潮位の分布のリストの間隔 `dt_timaplist_c`)
