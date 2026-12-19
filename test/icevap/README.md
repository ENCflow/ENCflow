# test/icevap — 降雨遮断・蒸発散の既定値の同値検定

[English](en/README.md)

降雨遮断(`fn_intercept`)の固定遮断率・初期損失と、蒸発散(`fn_evap`)の一定蒸発散について、物性値を省いた最小入力と、
同じ値を書いた入力を回し、保存状態(save)と出力(result)の全ファイルがバイト一致すること、既定値を採用した印 "(default)" の
表示が期待どおり 3 行出ること、閉じた領域の貯留が既定値から計算した理論に合うことを確かめる検定です。設定と最小入力は[降雨・気象](../../docs/users_guide/forcing.md#降雨遮断list_intercept)の章、
式と既定値の根拠は[降雨・気象のモデルの解説](../../docs/users_guide/forcing_models.md#5-パラメータと既定値の根拠) §1・§5 にあります。

`Run.sh` が判定するのはこの一致と表示の行数、理論との比較(`Check_icevap.py`)の 4 項目で、どれも合格です。3 構成とも
一致し、表示は 3 行です。閉じた領域の貯留 S は、遮断の 2 構成で既定値から計算した $`(1-\alpha)Rt`$・$`Rt - S_{\max}`$ に
Log の 14 桁で合い、蒸発散の構成では evap.csv の累積蒸発量と釣り合います。ただし蒸発散の構成では、水が抜けて乾いたセル
(20 セル分)が 300〜360 s から蒸発しなくなるので、900 s の累積蒸発量は全セルが濡れているときの値の 98.4 % です。蒸発の
速さの等号はセルが乾き始める前の 240 s までで確かめ、以後は上限の不等号だけを判定します。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 平面・縦断・3 つの構成の仕組みと値](figs/setup.webp)

**図 1** 配置。(a) 平面。閉じた一様斜面で、構成 e・f は全セルに一様な雨を降らせ、構成 g は全セルに初期水深 5 cm の
水を置きます。(b) 縦断。どの行も同じで、水は斜面を下って東の壁際にたまります。(c) 構成ごとの仕組みと値。黄色の地は
最小入力で省く既定値、地なしは両方の入力に書く値です。

| 項目 | 値 |
|---|---|
| 領域 | 40 m × 20 m(40 × 20 セル、Δx = Δy = 1 m) |
| 地形 | 一様斜面。標高 3.9 m(西)→ 0 m(東)、勾配 0.1(`data_icevap/z.txt`。どの行も同じ。test/gwdefault と同じ地形) |
| 境界 | 4 辺とも閉じた壁。地下水と流出口はない |
| 初期 | 構成 e・f は乾いた地表、構成 g は全セルに水深 0.05 m |
| 外力 | 構成 e・f: 一様な雨 36 mm/h(`prtype = 1`。0〜1440 分で一定、`dt_prupdate` = 60 s)。構成 g: 雨なし |
| 粗度 | n = 0.03 |
| 時間刻み | Δt = 0.2 s |
| 計算時間 | 900 s。Log.txt は 300 s ごと、分布と save は 900 s、構成 g の evap.csv は 60 s ごと(`dt_recrd` の既定) |
| 出力 | Log.txt(`f_disp_debug = 1` で貯留 S を全桁)、H(水深)、evap.csv(構成 g)、save/ |

構成は 3 つで、それぞれ最小入力 `param_<構成>.txt` と既定値を明示した `param_<構成>x.txt` の 2 本を回します。

| 構成 | 有効にするモデル | 最小入力で省く既定値("(default)" の行) | 外力・初期 |
|---|---|---|---|
| e | 固定遮断率(`f_icmodel = 1`、空の `&list_intercept_fixed`) | ic_alpha = 0.15(1 行) | 雨 36 mm/h |
| f | 初期損失(`f_icmodel = 2`、空の `&list_intercept_initloss`) | ic_smax_mm = 1.5 mm(1 行) | 雨 36 mm/h |
| g | 一定蒸発散(`f_evmodel = 1` だけ) | evap0 = 3 mm/day(1 行) | 初期水深 0.05 m |

## 理論

**既定値の採用。** 降雨遮断と蒸発散の初期化は、物性値を `param_default`(`src/m_util.f90`)に通します。namelist の値
$`x`$ が未指定の番兵 $`x_{\mathrm{u}}`$ のままなら既定値 $`x_{\mathrm{def}}`$ を採用し、採用した値を "(default)" 付きで
1 行表示します(developer.md §64.1・§66)。番兵は `ic_alpha`・`ic_smax_mm` が −1、`evap0` が −9999(−9998 以下を
未指定とみなす)です。

```math
x_{\mathrm{eff}} =
\begin{cases}
x_{\mathrm{def}} & (x = x_{\mathrm{u}}:\ \text{未指定。"(default)" を付けて表示})\\
x & (\text{それ以外}:\ \text{明示。値だけを表示})
\end{cases}
```

採用の後に値域を確かめ($`0 < \alpha < 1`$、$`S_{\max} > 0`$、$`E \ge 0`$)、明示された不正な値は停止します。分布の指定
(`fn_icalpha`・`fn_icsmax`)には既定を置きません。既定値は、$`\alpha`$ = 0.15・$`S_{\max}`$ = 1.5 mm が広葉樹・混交林の
代表値[^crockford00]($`S_{\max}`$ は市街地の窪地貯留の慣用値[^rossman15]とも同程度)、$`E`$ = 3 mm/day が温帯湿潤の
暖候期の基準蒸発散の下寄り[^allen98]です。

**同値の筋道。** 既定値が `param_<構成>x.txt` に書いた値と同じ 2 進の値なら、2 本の run は同じ浮動小数点の演算を同じ順に
行うので、save と result の全ファイルがバイト一致します。下の式のとおり、3 つの既定値はどれも地表の水深と貯留 S に
直接効くので、既定値がずれれば Log.txt の S と save の水深が違います。表示の行数は、既定値を採用した値の数(3 構成で 3)を
確かめます。

**既定値が効く式。** 固定遮断率は雨の一定割合 $`\alpha`$ を損失として取り除き、初期損失は降り始めの雨を樹冠の保水
$`S_c`$ に最大貯留量 $`S_{\max}`$ まで蓄えてから素通しにします(Rutter・Gash 系の貯留型モデル[^crockford00]の最簡形)。
蒸発散は可能蒸発散 $`E`$ の分を、各セルの地表水 $`h`$ から、ある水量を上限に引きます(この検定では樹冠保水・ため池・
地下水の段は空)。式は[降雨・気象のモデルの解説](../../docs/users_guide/forcing_models.md) §1 と developer.md §27 にあります。

```math
\begin{aligned}
&\text{固定遮断率:} && P_{\mathrm{out}} = (1 - \alpha)\,P\\
&\text{初期損失:} && \Delta S_c = \min\left(P\,\Delta t,\ S_{\max} - S_c\right),
\quad P_{\mathrm{out}} = P - \frac{\Delta S_c}{\Delta t}\\
&\text{一定蒸発散:} && \Delta h = -\min\left(h,\ E\,\Delta t\right)\quad (h > 0\ \text{のセルだけ})
\end{aligned}
```

**閉じた領域の貯留。** 領域は閉じていて地下水もないので、地表の水の領域平均 $`S`$(Log.txt の S)は、地表に届いた雨と
蒸発の分だけ変わります。雨の強さ $`R`$ が一定なら、構成 e・f の $`S`$ は次の式になります。構成 f は
$`t_f = S_{\max}/R`$ = 150 s で樹冠が満杯になり、以後は雨を素通しにします。

```math
S_e(t) = (1 - \alpha)\,R\,t,
\qquad
S_f(t) = \max\left(R\,t - S_{\max},\ 0\right)
```

$`T`$ = 900 s では $`S_e`$ = 0.85 × 9 mm = 7.65 mm、$`S_f`$ = 9 − 1.5 = 7.50 mm です。構成 g の $`S`$ は、蒸発した体積
$`V_{\mathrm{ev}}`$(evap.csv の `ev_total_m3`)の分だけ減ります。全セルが濡れている間は $`V_{\mathrm{ev}} = E A t`$ で、
$`T`$ = 900 s の $`ET`$ は 0.03125 mm です。水が抜けて $`h = 0`$ になったセルは蒸発しないので、それ以後は等号が成り立ちません。

```math
S_g(t) = h_0 - \frac{V_{\mathrm{ev}}(t)}{A},
\qquad
V_{\mathrm{ev}}(t) \le E\,A\,t \quad (\text{等号は全セルが}\ h > 0\ \text{の間})
```

| 記号 | 意味 | 単位 |
|---|---|---|
| $`x`$, $`x_{\mathrm{u}}`$, $`x_{\mathrm{def}}`$, $`x_{\mathrm{eff}}`$ | namelist の値・未指定の番兵・既定値・採用した値 | — |
| $`P`$, $`P_{\mathrm{out}}`$ | 遮断の前の降水強度・遮断の後に地表へ届く強度 | m/s |
| $`R`$ | 一様な雨の強さ(36 mm/h) | m/s |
| $`\alpha`$ | 固定遮断率(ic_alpha。既定 0.15) | — |
| $`S_c`$, $`S_{\max}`$ | 樹冠の保水・その最大貯留量(ic_smax_mm。既定 1.5 mm) | m |
| $`E`$ | 可能蒸発散(evap0。既定 3 mm/day) | m/s |
| $`h`$, $`h_0`$ | 地表の水深・構成 g の初期水深(0.05 m) | m |
| $`S`$ | 地表の水の領域平均(Log.txt の S) | m |
| $`V_{\mathrm{ev}}`$ | 累積蒸発量(evap.csv の ev_total_m3) | m³ |
| $`A`$ | 領域の面積(800 m²) | m² |
| $`\Delta t`$, $`t`$, $`t_f`$, $`T`$ | 時間刻み(0.2 s)・時刻・樹冠が満杯になる時刻・計算時間(900 s) | s |

## 判定

**Run.sh が判定するもの。** `Run.sh` は reference を使いません(既定値を明示した run が対照)。構成 X = e, f, g ごとに
項目 1 を、全体で項目 2 を、構成 e・f で項目 3 を、構成 g で項目 4 を判定し、どれかが外れると FAIL です。項目 3・4 は
`Check_icevap.py` が最小入力の結果(`result_e`・`result_f`・`result_g`。明示の run の結果とは項目 1 で同じ)を読み、既定値と
param の値(雨 36 mm/h・初期水深 0.05 m・面積 800 m²)から理論の値を計算します。

**1. save と result のバイト一致**(構成ごと)。$`N_{\mathrm{diff}}`$ は違うバイトの数です。save/ は `diff -r` で全ファイル
(ファイルの組も)を比べ、`save_info.txt` の 1 行目(`! ENCflow restart save` で始まる保存の日時)だけを除きます。
result/ も `diff -r` で全ファイル(Log.txt・H・X・Z・FILENUMBER.csv、構成 g の evap.csv)を比べ、run が写した入力の
`param_*.txt`(名前が違う)だけを除きます。

```math
N_{\mathrm{diff}}\left(\texttt{save\_X},\ \texttt{save\_Xx}\right) = 0,
\qquad
N_{\mathrm{diff}}\left(\texttt{result\_X},\ \texttt{result\_Xx}\right) = 0
```

**2. 既定値の表示の行数**(全体)。6 本の run の画面の記録 `Screen.log` で "(default)" を含む行を数えます。期待の 3 は
最小入力の run の 1 + 1 + 1 で、明示の run は 0 行です。構成ごとの内訳と表示の値は判定しません。

```math
N_{\texttt{(default)}} = 3
```

**3. 遮断の構成の貯留が理論に合う**(構成 e・f)。Log.txt の S の全行(0・300・600・900 s)を、理論の $`S_e`$・$`S_f`$ と
比べます。許容は、Log.txt の S の印字の桁(10⁻¹⁴ m)の 100 倍です。

```math
\max_{t} \left\lvert S(t) - S_e(t) \right\rvert \le 10^{-12}\ \mathrm{m},
\qquad
\max_{t} \left\lvert S(t) - S_f(t) \right\rvert \le 10^{-12}\ \mathrm{m}
```

**4. 蒸発散の構成の収支と蒸発の速さ**(構成 g)。(a) Log.txt の S の各行(300・600・900 s)と同じ時刻の evap.csv の
$`V_{\mathrm{ev}}`$ で、蒸発した分だけ S が減っていること、(b) セルが乾き始める前の記録(60〜240 s)で、全セルから $`E`$ の
速さで蒸発していること、(c) evap.csv の全行(60〜900 s)で、累積蒸発量が全セルから蒸発するときの値を超えないことを
確かめます。許容は相対で 10⁻⁶ で、evap.csv の印字(有効 8 桁)の丸めより緩くとります。

```math
\text{(a)}\ \frac{\left\lvert \left(h_0 - S\right) - V_{\mathrm{ev}}/A \right\rvert}{V_{\mathrm{ev}}/A} \le 10^{-6},
\qquad
\text{(b)}\ \frac{\left\lvert V_{\mathrm{ev}} - E\,A\,t \right\rvert}{E\,A\,t} \le 10^{-6}\ \ (t \le 240\ \mathrm{s}),
\qquad
\text{(c)}\ V_{\mathrm{ev}} \le \left(1 + 10^{-6}\right) E\,A\,t
```

**手で回す確認(Run.sh に入れていない計算)。** "(default)" の行の構成ごとの内訳と、表示の値と明示値の照合は、`Fig.py` が
図 2 (d) に描くだけで、合否には入れません。図 2 (a)・(b) は項目 3・4 と同じ量を描きます。

## 結果

![結果: 遮断の構成の貯留と理論、蒸発散の構成の累積蒸発量、900 s の水深、既定値の表示の行数](figs/result.webp)

**図 2** (a) 構成 e・f の領域平均の貯留 S(Log.txt、300 s ごと)。塗りの印は最小入力、白抜きの印は明示の run で、
重なります。破線と一点鎖線は既定値から計算した理論、点線は遮断のないときの $`Rt`$ です。(b) 構成 g の累積蒸発量
(evap.csv の ev_total_m3 を面積で割った水深)、Log.txt の収支 $`h_0 - S`$(ひし形)、全セルが濡れているときの理論
$`Et`$(破線)。差し込みは、1 分ごとの蒸発の速さを、蒸発しているセルの数に換算した値です。(c) 900 s の水深(H0001.txt の
行の平均。対数軸)。線は最小入力、白抜きの印は明示の run で、▼は出力の桁(4 桁)で 0 のセルの列です。(d) `Screen.log` の
"(default)" の行数。青は最小入力の run、橙は既定値を明示した run(0 行)、黒の縦線は `param_<構成>x.txt` に書いた
既定値の数(期待)です。表示された値と明示値の照合は Fig.py が行い、合否には入りません。

| 構成 | "(default)" の行 | 比べたファイル | 一致 | 900 s の S (m) | 理論 (m) |
|---|---|---|---|---|---|
| e | `intercept: ic_alpha = 0.1500 (default)` | save の state.dat・swflow_enc.dat・save_info.txt と result の全ファイル | 一致 | 0.00765000000000 | 0.00765 |
| f | `intercept: ic_smax_mm = 1.5000 mm (default)` | e と同じ + save の intercept_initloss.dat | 一致 | 0.00750000000000 | 0.00750 |
| g | `evap: evap0 = 3.0000 mm/day (default)` | e と同じ(result に evap.csv も) | 一致 | 0.04996925012793 | 0.04996875(全セルが濡れているとき) |
| 計 | 3 行(期待 3) | | 合格 | | |

- 3 構成とも save の全ファイル(3〜4 個)と result の全ファイルがバイト一致し、"(default)" の行は最小入力の run で 1 行ずつ、明示の
  run で 0 行、合計 3 行です。明示の run も同じ値を "(default)" なしで表示します(図 2 (d))。
- 項目 3: 構成 e・f の S は、0・300・600・900 s のすべてで理論と Log の 14 桁まで一致します(差は最大 1.7e−18 m。許容
  1e−12 m)。構成 f は 150 s で樹冠が満杯になり、以後の S の増え方は雨の強さ $`R`$ そのものです(図 2 (a))。
- 項目 4: 構成 g の S は、evap.csv の累積蒸発量と $`h_0 - S = V_{\mathrm{ev}}/A`$ で釣り合います(相対の差は最大 2.1e−8、
  水深で 4.3e−13 m で、evap.csv の 8 桁の丸めの範囲)。60〜240 s の累積蒸発量は $`EAt`$ に相対 2.0e−8 まで合い、全行で
  $`EAt`$ を上回りません(比の最大は 60 s の 1.00000002 で、丸めの範囲。図 2 (b))。2 本の evap.csv は同じです(項目 1)。
- 都合の悪い点: 構成 g の蒸発の速さは、300〜360 s のあいだに 800 セル分から 780 セル分に落ち、以後そのままです
  (図 2 (b) の差し込み)。地表水の蒸発は $`h > 0`$ のセルからだけ引くので、水が抜けて $`h = 0`$ になったセル(20 セル分)は
  蒸発しません。900 s には、池(列 35〜40。水面の標高 0.5805 m)のすぐ上の列 33〜34 の 40 セルが出力の桁で 0 です
  (図 2 (c))。このため 900 s の累積蒸発量は 0.03075 mm で、全セルが濡れているときの $`ET`$ = 0.03125 mm の 98.4 % に
  なり、S は理論より 5.0e−7 m 多くなります。斜面のほかの列には 0.3〜0.6 mm の薄い膜が残り、蒸発し続けます。
- 遮断の 2 構成では、雨は斜面を流れ下って東の壁際の 2 列にたまり(900 s の水面の標高 e 0.1775 m・f 0.1724 m)、斜面には
  0.7〜2.9 mm の膜が残ります。

## 限界

- 項目 2 は行数だけを数えます。構成ごとの内訳と表示の値の照合は図 2 (d) にあるだけで、合否には入りません。
- 項目 4 の等号 (b) は、セルが乾き始める前の 240 s までの記録だけで確かめ、以後は上限の不等号 (c) だけを見ます。乾く時刻と
  乾くセルの数は判定しません(結果の節の都合の悪い点)。理論の値は既定値と param の値を `Check_icevap.py` に書いて計算する
  ので、param の値を変えたら `Check_icevap.py` も直します。
- 既定値の物理的な妥当性(林相・気候との比較)は、この検定の範囲の外です。根拠は[降雨・気象のモデルの解説](../../docs/users_guide/forcing_models.md#5-パラメータと既定値の根拠) §5 と
  developer.md §66 にあります。
- 遮断の分布の指定(`fn_icalpha`・`fn_icsmax`)、2 段の遮断率(`ic_alpha_fill`・`ic_alpha_full`。与えないときは使わず、
  表示もしない)、蒸発散のモード 2〜5(月別値・緯度・平年気温・時系列は与件で既定なし)と `evap_kc`・`evap_hglim` は
  含みません。分布の指定は [test/chichibu_icmap](../chichibu_icmap/README.md)、2 段の遮断率は [test/sfzone](../sfzone/README.md)、
  `evap_hglim` は [test/evapdry](../evapdry/README.md) で確かめます。
- 遮断と蒸発散の併用(樹冠保水の蒸発で空き容量が回復する経路)と積雪との併用は含みません。構成 f は蒸発散がないので、
  樹冠の空き容量は回復しません。
- 初期損失の保存と再開の往復(`intercept_initloss.dat`)は、この検定では確かめていません。

## 実行

```
make
./Run.sh            # 逐次(6 本で約 1 分以下)
./Run_MPI.sh 2      # MPI(N ランク。既定 2)
python3 Fig.py      # 図 1・図 2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference との比較はしません。合否は `Run.sh` が項目 1〜4 で判定します。`Run_MPI.sh` は同じ 3 対を N ランクで回して
同じ判定をし、`Run.sh` が残した逐次の save(`save_<構成>_serial/`)とも比べます(既定のビルドでは違えば不合
格。`make OPT=fast` のビルドでは、最適化の差で起こり得るので警告だけ。developer.md §172.2)。`Run_MPI.sh` は
`save_<構成>/`・`result_<構成>/` を上書きします。Fig.py は `Run.sh` の `Screen.log` と結果を読みます。
夜間の CI(`nightly.yml` の rest-serial)が `Run.sh` を回します(`Run_MPI.sh` は回しません)。

| ファイル | 内容 |
|---|---|
| `param_e.txt`・`param_f.txt`・`param_g.txt` | 最小入力(既定値を省く) |
| `param_ex.txt`・`param_fx.txt`・`param_gx.txt` | 既定値を明示した対照 |
| `data_icevap/z.txt` | 地形(勾配 0.1 の一様斜面) |
| `Run.sh`・`Run_MPI.sh` | 6 本の実行と判定(項目 1〜4) |
| `Check_icevap.py` | 理論との比較(項目 3・4) |
| `Fig.py` | 図 1・図 2 |
| `Screen.log` | 6 本の画面の記録(項目 2 で "(default)" を数える) |
| `result_<構成>/`・`result_<構成>x/` | Log.txt と H などの分布(0 s・900 s)。構成 g は evap.csv も |
| `save_<構成>/`・`save_<構成>x/` | 900 s の保存状態(項目 1 で比べる)。`save_<構成>_serial/` は `Run_MPI.sh` と比べるための写し |

## 関連文書

- [降雨・気象](../../docs/users_guide/forcing.md#降雨遮断list_intercept) — 降雨遮断・蒸発散の設定と最小入力
- [降雨・気象のモデルの解説](../../docs/users_guide/forcing_models.md#5-パラメータと既定値の根拠) — 遮断の式(§1)と既定値の根拠(§5)
- developer.md §27(蒸発散)・§62(既定値の方針)・§64.1(仕組み)・§66(既定値の根拠とこの検定)
- 同じ型の検定: [test/gwdefault](../gwdefault/README.md)、[test/lava](../lava/README.md) 構成 3
- 遮断の使い方の教材: [tutorials/chichibu](../../tutorials/chichibu/README.md#step-4-降雨遮断と地下浸透) の Step 4(降雨遮断と地下浸透)

## 参考文献

[^crockford00]: Crockford, R. H. and Richardson, D. P. (2000): Partitioning of rainfall into throughfall, stemflow and interception: effect of forest type, ground cover and climate. *Hydrol. Process.*, 14, 2903–2920.
[^rossman15]: Rossman, L. A. (2015): Storm Water Management Model User's Manual Version 5.1. US EPA, EPA/600/R-14/413b.(窪地貯留の慣用値)
[^allen98]: Allen, R. G., Pereira, L. S., Raes, D. and Smith, M. (1998): Crop Evapotranspiration: Guidelines for Computing Crop Water Requirements. *FAO Irrigation and Drainage Paper*, 56.
