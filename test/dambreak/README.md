# test/dambreak — 湿潤床のダム破壊の段波を Stoker の解析解と比べる

[English](en/README.md)

平らで摩擦のない長方形の水槽で、水深 10 m と 1 m の水を隔てるダムを t = 0 に取り去り、30 s 後の中央の行の
水深と流速を Stoker の解析解[^stoker57]と比べます。段波の速さと背後の水深には、移流項の離散化が運動量を
保存するかどうかがそのまま現れるので、移流項のスキーム(`f_advection_scheme`)の良し悪しを測る基準のケース
です。回帰テストとしては画面の出力(`Log.txt`)を reference と比べ、解析解との比較は表示するだけで合否に
入れません。

既定のスキーム 3 では、段波は解析解より 3.6 m(進んだ距離の +1.23 %)先にあり、中間の状態の水深は −1.45 %、
流速は +1.17 % です。非保存形のスキーム 1 では段波が 15 % 遅れ、背後に 3.2 m の振動が立ちます。同じ問題を
1 セル幅の水路に押し込めると、スキーム 3 でも、塞がれた斜めの通過幅を振り替えなければ段波は 36 % 遅れ、
振り替えると +1.09 % に戻ります。

## 構成

![配置図: 平面・中央の行の縦断・水路の横断](figs/setup.png)

**図 1** 配置。(a) 平面。1000 m × 400 m の水槽の 4 辺は不透過の壁で、x = 500 m のダムの左が水深 10 m、右が
1 m です。点線は t = 30 s の解析解の希薄波の先端(203 m)と段波(794.4 m)の位置、破線は図 2 の断面を取る
中央の行です。(b) 中央の行の縦断。青が初期の水面、黒の破線が t = 30 s の解析解です。(c) `Make_incised.py` が
作る 1 セル幅・2 セル幅の水路の横断。図は堤内地を水面より高い乾いたセルにした掘込の水路(z = 20 m。破線は
z = 12 m の組)で、マスク壁の組では堤内地が無効セルになります。

| 項目 | 値 |
|---|---|
| 領域 | 1000 m × 400 m(500 × 200 セル、Δx = Δy = 2 m) |
| 地形・粗度 | 平ら(z = 0)、Manning の粗度 n = 0(摩擦なし) |
| 境界 | 4 辺とも既定の不透過の壁(`&list_bound` は空) |
| 初期 | x < 500 m で水深 10 m、x ≥ 500 m で 1 m、流速 0(`f_user_routine = "dambreak_step"`) |
| 時間刻み | dt = 0.05 s(Cn_max は 0.25〜0.40) |
| 計算時間 | 30 s。段波も希薄波の先端も壁に届かない |
| 出力 | 画面(`Log.txt`)を 1 s ごと、水深 H と流速 u を 10 s ごと。S は全桁、Q_max の列も表示する |
| `&list_enc` | 重力の補正 2、過大な流出の抑制 1、`f_hcap_upwind = 1`、摩擦の高速計算 0、風上化の指数 0.5(スキーム 1 だけが使う)、適応的ルンゲ・クッタ 1(閾値 1.5) |

`&list_enc` に書いた値はどれも今の既定と同じです。書いていない項目は既定に従い、移流項のスキームは 3、
塞がれた開口の動的振り替え(`f_opening_dynamic`)は 3、エッジ水深の頭打ち(`f_dry_head_cap`)は 4 です。
幅 400 m は、側壁に沿って遅れる段波の影響が 30 s の間に中央の行へ届かない幅です(結果のとおり、中央の行と
1 cm 以上違うのは壁から 70 行以内)。

| 構成 | 違い | 回し方 |
|---|---|---|
| `param.txt` | 基準の構成(既定のスキーム 3) | `./Run.sh`。reference と比べる |
| `param_scheme1.txt` | `f_advection_scheme = 1`(セル中心の勾配による非保存形。結果は `result_scheme1/`) | 手で回す |
| `param_scheme3.txt` | `f_advection_scheme = 3` を明示したもの(`result_scheme3/`) | 手で回す |
| `param_dyn_s1.txt`・`param_dyn_s3.txt` | スキーム 1・3 で `f_opening_dynamic = 2`(全エッジで、塞がりを隣の地盤の高さで測る振り替え。`result_dyn_s1/`・`result_dyn_s3/`) | 手で回す |
| `Make_incised.py` が作る 48 個 | 1 セル幅(ny = 5 の第 3 行)・2 セル幅(ny = 6 の第 3・4 行)の水路。堤内地はマスク壁・掘込 z = 20 m・掘込 z = 12 m の 3 通りで、それぞれスキーム 1・3 と振り替え 0・2 の 4 通り。さらに全部を `f_dry_head_cap = 1` にした組(名前の末尾 `_c1`) | 手で回す |

## 理論

**解く式。** 平らで摩擦のない水路の 1 次元の浅水方程式を、保存形で書きます
([浅水方程式の入門](../../docs/users_guide/shallow_water.md))。

```math
\frac{\partial h}{\partial t} + \frac{\partial (h u)}{\partial x} = 0,
\qquad
\frac{\partial (h u)}{\partial t} + \frac{\partial}{\partial x}\left(h u^2 + \frac{g h^2}{2}\right) = 0
```

**Stoker の解。** ダムの位置 $`x_0`$ からの距離を時間で割った $`\xi = (x - x_0)/t`$ だけで決まる自己相似の解で、
左から、静止した深い水・中心のある希薄波・一様な中間の状態・段波の先の静止した浅い水の 4 つの区間に分かれます
[^stoker57]。

```math
(h, u) =
\begin{cases}
(h_l,\ 0) & \xi < -c_l \\[4pt]
\left(\dfrac{(2 c_l - \xi)^2}{9 g},\ \dfrac{2}{3}(\xi + c_l)\right) & -c_l \le \xi < u_m - c_m \\[4pt]
(h_m,\ u_m) & u_m - c_m \le \xi < s \\[4pt]
(h_r,\ 0) & \xi \ge s
\end{cases}
\qquad
c_l = \sqrt{g h_l},\ \ c_m = \sqrt{g h_m}
```

**中間の状態と段波の速さ。** 希薄波を横切って Riemann 不変量 $`u + 2c`$ が保たれ、段波では質量と運動量の
跳びの関係(Rankine–Hugoniot)が成り立ちます。

```math
u_m = 2\,(c_l - c_m),
\qquad
s = \frac{h_m u_m}{h_m - h_r} = \sqrt{\frac{g\,h_m (h_m + h_r)}{2\,h_r}}
```

`Check_stoker.py` は、右の 2 つの式が等しくなる $`h_m`$ を二分法で解き、$`h_m`$ = 3.9617 m、$`u_m`$ =
7.3370 m/s、$`s`$ = 9.8143 m/s を得ます。t = 30 s の段波は x = 500 + 30 $`s`$ = 794.43 m、希薄波の先端は
x = 500 − 30 $`c_l`$ = 203.0 m、希薄波の後端は 533.2 m にあります。

**移流項のスキーム。** スキーム 1 は、セルの中心で求めた流速の勾配から $`(\mathbf{u}\cdot\nabla)\,\mathbf{u}`$ を
作る非保存形で、不連続を横切ると運動量を失うので、段波の跳びの関係を満たしません。スキーム 2・3 は、各エッジの
まわりの検査体積で、連続式と同じ質量流束を使って運動量の流束を数える保存形で、Stelling と Duinmeijer の
スタガード格子のスキーム[^sd03]を ENC 格子の 8 方向[^tada26]に広げたものです。スキーム 3 は、面の流速を
MUSCL で再構成して van Leer の限定器[^vanleer79]をかけます。式と性質は
[移流項のスキーム](../../docs/users_guide/advection.md)にあります。

**1 セル幅の水路と振り替え。** ENC 格子では、セルの辺を軸のエッジ($`0.414\Delta`$)と両端の斜めのエッジが
分け合います。1 セル幅の水路では斜めの隣がすべて岸なので斜めのエッジは流れを運べず、同じ流量を辺の 0.414 倍の
幅で通すため、エッジの流速はセルの流速の 2.4 倍になります。保存形の移流はエッジの流速の差で運動量を運ぶので、
この過大な流速が加減速を強めます。動的振り替え(`f_opening_dynamic`)は、塞がれた斜めの分を毎ステップ開いた
軸のエッジへ返し、通過幅を辺の全体にします。この規則は ENCflow 独自のものです
([通過幅の調整](../../docs/users_guide/passage_width.md) §3〜4)。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`h`$, $`u`$ | 水深と x 方向の流速 | m, m/s |
| $`g`$ | 重力加速度(9.8) | m/s² |
| $`h_l`$, $`h_r`$ | ダムの左と右の初期の水深(10・1) | m |
| $`x_0`$ | ダムの位置(500) | m |
| $`\xi`$ | 自己相似の変数 $`(x - x_0)/t`$ | m/s |
| $`c_l`$, $`c_m`$ | 深い水と中間の状態の長波の速さ | m/s |
| $`h_m`$, $`u_m`$ | 中間の状態の水深と流速 | m, m/s |
| $`s`$ | 段波の速さ | m/s |
| $`\Delta`$ | セルの辺の長さ(2) | m |

## 判定

`./Run.sh` は共通の [Run_case.sh](../Scripts/Run_case.sh) で `./encflow param.txt` を回し、
[Compare_ref.sh](../Scripts/Compare_ref.sh) で `result/Log.txt` を `reference/Log.txt` と比べます。

**1. 同じ設定であること。** `param.txt` が `reference/param.txt` と、コメント(`!` から行末)と空白の違いを
除いて一致すること。違えば、比べられないとして SKIP します(終了コード 2)。

**2. Log.txt が一致すること。** バイト一致なら合格(identical)です。そうでなければ、行の数と各行の語の数が
同じで、第 4 列(Runge。適応的ルンゲ・クッタの適用率)を除くすべての語が次を満たすこと。数値の語(末尾の %
を除く)は、印字の最終桁 1 つ分 $`q`$(2 つの値の細かい方)を単位にした差 $`n_q`$ が 0(逐次の既定 `ULP=0`)。
文字の語(時刻 `0:00:01.00` など)は同じ文字列。

```math
n_q = \left\lfloor \frac{\lvert a - b \rvert}{q} + 0.5 \right\rfloor \le 0
```

$`a`$, $`b`$ は reference と今回の値です。

**MPI。** `./Run_MPI.sh N` は N ランクで回し、同じ reference と、最終桁 1 つ分までの差を許す規則(`ULP=1`、
第 4 列を除く)で比べます。

**解析解との比較(表示だけ)。** 判定のあと、`Run.sh` は `Check_stoker.py` で t = 30 s の中央の行(北から 101 行目)を
解析解と比べて表示します。合否には入れません。段波の位置は、数値解の水深が $`(h_m + h_r)/2`$ を下流側から
初めて横切る位置で、誤差は進んだ距離 $`s t`$ に対する割合で示します。$`h_m`$・$`u_m`$ は解析解の一様な区間の
中央の 50 % の平均、越え高さは希薄波の後端 + 5 セルから解析解の段波までの水深の最大 − $`h_m`$、L1 誤差は
全域の $`\sum\lvert h - h_\mathrm{ana}\rvert / \sum h_\mathrm{ana}`$(流速も同じ)です。`param.txt` 以外の構成を
判定するスクリプトはありません。

## 結果

![結果: t = 30 s の中央の行の水深と流速](figs/profile.png)

**図 2** (a) t = 30 s の中央の行の水深。黒が Stoker の解析解です。(b) 流速。(c) 段波の付近の拡大。破線
(振り替え 2)は、同じスキームの実線と重なります。(d) 判定 2 の差(列ごとの最大)。灰色の帯が許容です。

| 構成 | 段波の位置 | $`h_m`$ | $`u_m`$ | 越え高さ | L1(h) | L1(u) |
|---|---:|---:|---:|---:|---:|---:|
| スキーム 3(`param.txt`。`param_scheme3.txt`・`param_dyn_s3.txt` も同じ結果) | +1.23 % | −1.45 % | +1.17 % | 0.003 m | 0.0062 | 0.0209 |
| スキーム 1(`param_scheme1.txt`。`param_dyn_s1.txt` も同じ結果) | −15.45 % | +13.77 % | −11.47 % | 3.207 m | 0.0499 | 0.1705 |

- 判定: `result/Log.txt` は reference とバイト一致(identical)で合格です。平均水深 S は全 31 行で
  5.50000000000000 m で、閉じた水槽の水量は印字の 15 桁まで変わりません。Cn_max は 0.2475(t = 0)から
  0.3982(t = 30 s)です。
- スキーム 3 は、希薄波・中間の状態・段波のどれでも解析解に重なります。段波は 798.06 m で、解析解より 3.64 m
  (1.8 セル)先です。段波の前後 20 セルずつを除いた L1(h) は 0.0034 です。
- スキーム 3 の段波の先端の 1 セル(x = 795 m)には、水深 4.77 m・流速 8.68 m/s の突起が立ち、背後は平らです。
  この突起は `Check_stoker.py` の越え高さ(解析解の段波の手前まで)には入りません。連続式のエッジ水深に両側の平均を使うことに
  よる空間の離散化の性質で、エッジ水深を風上の水深そのものにする `f_hcap_upwind = 2` では消えます
  (developer.md §68.6・§68.7)。
- スキーム 1 は段波が 15.45 % 遅れ、中間の状態が 14 % 深く 11 % 遅くなります。段波の背後には 2Δx の振動が
  立ち、水深は最大 7.17 m(x = 747 m)に達します。非保存形の移流が段波の跳びの関係を満たさないためです。
- `f_opening_dynamic = 2` の構成は、既定の 3 の結果と出力のファイルまでバイト一致します。広い水槽では、塞がる
  向きがあるのは壁際の行だけで、その扱いがこの地形では 2 と 3 で同じになるためです。
- 中央の行と水深が 1 cm 以上違うのは、壁から 70 行(140 m)以内の行です。壁際の行では段波が中央の行より
  1.5 m(0.7 セル)遅れ、段波の直後の流速の山が最大 3.6 % 低くなります。`Check_stoker.py` が表示する
  y-uniformity(全行のうち最大の差)の 1.924 m は、この遅れが段波のセルに出た値です。解は南北に厳密に
  鏡映対称です。

![結果: 1 セル幅・2 セル幅の水路での段波](figs/incised.png)

**図 3** 1 セル幅・2 セル幅の水路での t = 30 s の段波。(a) 段波の位置の誤差。(b) 段波の背後の越え高さ。
破線と点線は、広い水槽(図 2)のスキーム 3 とスキーム 1 の値です。

| 水路 | スキーム 1 | スキーム 1 + 振り替え 2 | スキーム 3 | スキーム 3 + 振り替え 2 |
|---|---|---|---|---|
| 1 セル幅 | −49.67 % / 4.123 m | −16.40 % / 3.164 m | −35.56 % / 0.810 m | +1.09 % / 0.048 m |
| 2 セル幅 | −30.92 % / 3.737 m | −15.02 % / 3.147 m | −18.85 % / 0.895 m | −4.28 % / 1.040 m |

表の値は段波の位置の誤差 / 越え高さです。堤内地の 3 通り(マスク壁・掘込 z = 20 m・掘込 z = 12 m)は、どの組でも
表の桁まで同じ値です。

- 振り替えなしでは、1 セル幅の水路の段波がスキーム 1 で 50 %、スキーム 3 で 36 % 遅れます。振り替えると
  スキーム 3 は +1.09 % で、広い水槽の +1.23 % とほぼ同じになります。スキーム 1 も −16.40 % で、広い水槽の
  −15.45 % に近づきます。
- 2 セル幅の水路では、スキーム 3 に振り替えても段波が 4.28 % 遅れ、越え高さが 1.04 m 残ります。2 つの行が
  どちらも片側だけ壁に接する形で、原因は調べていません。
- 掘込の乾いた堤内地は、マスク壁と同じに働きます。水深・流速の出力は、2 セル幅のスキーム 3 で最終桁
  (0.0001)に 1 の差があるほかはマスク壁と同じ値です。`_c1` の 24 個(`f_dry_head_cap = 1`)は、既定の 4 の
  組と出力のファイルまでバイト一致します。

## 限界

- 平らで摩擦のない湿潤床の 1 つの問題です。乾いた床へ進む前縁、地形・摩擦のある段波は扱いません。
- 静水圧の浅水方程式なので、段波は不連続のまま進みます。実際の段波の分裂(波状段波)は表しません。非静水圧の
  補正は [test/nhbore](../nhbore/README.md) で確かめます。
- 解析解との比較は表示だけで、合否は reference との一致で決まります。スキームを変えて段波が遅れても、
  `Run.sh` は reference の不一致としてしか知らせません。reference の更新(`./Run.sh -u`)は、図 2 と表示の値を
  人が確かめてから行います(CLAUDE.md の絶対規律)。
- スキーム 3 の段波の +1.23 % の進みと $`h_m`$ の −1.45 % は、この時間刻み(Cn 0.4 前後)の時間積分によるものです。
  Δx と dt を一緒に半分にしても(Cn が同じ)縮まず、dt だけを半分にすると段波の誤差は −0.1 % になります
  (developer.md §68.43)。
- 1 セル幅・2 セル幅の水路の組と、スキーム 1・振り替え 2 の構成は、判定するスクリプトがなく、手で回して図 3 と
  表示で確かめます。2 セル幅の水路の 4 % の遅れは未解決です。

## 実行

以下はすべて `test/dambreak` の直下で実行します。

```
make
./Run.sh                  # 逐次。Log.txt を reference と比べ、続けて Check_stoker.py を表示する(約 2 分)
./Run_MPI.sh 2            # MPI(N ランク。既定 2)。同じ reference と比べる

# スキームと振り替えの比べ(結果は result_scheme1/ などに。4 本で約 4 分)
for p in param_scheme1 param_scheme3 param_dyn_s1 param_dyn_s3; do
  ./encflow $p.txt
  RESDIR=result_${p#param_} PARAM=$p.txt python3 Check_stoker.py
done

# 1 セル幅・2 セル幅の水路(48 本で 1 分弱)
python3 Make_incised.py
for p in param_m[12]_s*.txt param_ch*_s*.txt; do
  r=${p%.txt}; ./encflow $p
  RESDIR=result_${r#param_} PARAM=$p python3 Check_stoker.py
done

python3 Fig.py            # 図 1〜3 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

`Fig.py` は、`result/` があれば図 2 を、`result_m1_s1_d0/` などがあれば図 3 を描きます。ほかの構成の結果が
なければ、その線を描かずに進みます。

| ファイル | 内容 |
|---|---|
| `param.txt` | 基準の構成(reference あり) |
| `param_scheme1.txt`・`param_scheme3.txt`・`param_dyn_s1.txt`・`param_dyn_s3.txt` | スキームと振り替えを変えた構成 |
| `Make_incised.py` | 1 セル幅・2 セル幅の水路の地形 `z_*.txt`・マスク `mask_*.txt`・パラメータ 48 個を作る |
| `Check_stoker.py` | 中央の行を解析解と比べて表示し、`result/stoker.csv`(x、数値解と解析解の h・u)を書く。`RESDIR`・`PARAM` で結果とパラメータを選ぶ |
| `Run.sh`・`Run_MPI.sh` | 実行と reference との比較(`SKIPCOLS=4`)、続けて `Check_stoker.py` |
| `reference/` | 比べる基準の `Log.txt` と `param.txt`(`env/` は作った環境の記録) |
| `Plot_dambreak.py`・`Plot_dambreak.plt` | `stoker.csv` から水深・流速を解析解と重ねる簡易の図(matplotlib・gnuplot) |
| `Fig.py` | 図 1〜3 |
| `result/` | 計算結果(水深 H・流速 u を 10 s ごと、`Log.txt`、`stoker.csv`) |

## 関連文書

- [移流項のスキーム](../../docs/users_guide/advection.md) — スキーム 1〜3 の式と性質、使い分け
- [通過幅の調整](../../docs/users_guide/passage_width.md) — 1 セル幅の水路と動的振り替え、壁際の行
- [浅水流計算](../../docs/users_guide/swflow.md) — `&list_enc` の各項目と既定
- developer.md §68.4(このケースの設計)、§68.6(運動量保存形の移流と段波の先端の突起)、§68.15(1 セル幅・
  2 セル幅の水路)、§68.16(`f_dry_head_cap`)、§68.43(時間積分による段波の進み)
- [test/wave](../wave/README.md)・[test/nhbore](../nhbore/README.md)・[test/uniflow](../uniflow/README.md)・
  [test/sublattice](../sublattice/README.md)

## 参考文献

[^stoker57]: Stoker, J. J. (1957): *Water Waves*. Interscience, New York.(湿潤床ダム破壊の解析解)
[^sd03]: Stelling, G. S. and Duinmeijer, S. P. A. (2003): A staggered conservative scheme for every Froude number in rapidly varied shallow water flows. *Int. J. Numer. Meth. Fluids*, 43, 1329–1354.(運動量保存形移流)
[^vanleer79]: van Leer, B. (1979): Towards the ultimate conservative difference scheme V. A second-order sequel to Godunov's method. *J. Comput. Phys.*, 32, 101–136.(MUSCL と限定器)
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052.(ENC 格子の原論文: 八近傍連結コロケート格子と通過幅の配分)
