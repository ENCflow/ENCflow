# test/gwdefault — 地下水モジュールの既定値の同値検定

[English](en/README.md)

地下水モジュール(`&list_gwflow` 系)の物性・校正値を省いた最小入力と、同じ値をすべて書いた入力を 4 つの構成で
回し、保存状態(save)の全ファイルと Log.txt がバイト一致すること、既定値を採用した印 "(default)" の表示が期待どおり
18 行出ることを確かめる検定です。最小入力の書き方は[地下水](../../docs/users_guide/gwflow.md#とりあえず動かしてみる最小入力)の章、
既定値の根拠は[地下水モデルの解説](../../docs/users_guide/gwflow_models.md#10-パラメータと既定値の根拠) §10 にあります。

4 構成とも一致し、表示は 18 行です。湛水し続けたセルの地下の貯留は、既定値から計算した値に出力の桁で合います
(管路層の構成は理論の上限より最大 0.1 mm 少ない)。ただし、容量の頭打ちにしか使われない 3 つの値
(`gw_capacity`・`gw2_depth`・`gw2_sy`)は 900 s の計算では容量に届かず、その既定値が変わってもこの検定は通ります。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 平面・縦断・4 つの構成の層と値](figs/setup.webp)

**図 1** 配置。(a) 平面。閉じた一様斜面の全セルに 5 cm の水を置きます。(b) 縦断。どの行も同じで、構成 b・c・d は
地表の下に厚さ sd0 の土層を持ちます。(c) 構成ごとの層と値。黄色の地は最小入力で省く既定値、斜体は 0 に意味があって
既定を置かない値の明示、地なしは両方の入力に書く与件です。

| 項目 | 値 |
|---|---|
| 領域 | 40 m × 20 m(40 × 20 セル、Δx = Δy = 1 m) |
| 地形 | 一様斜面。標高 3.9 m(西)→ 0 m(東)、勾配 0.1(`data_gwdefault/z.txt`。どの行も同じ) |
| 境界 | 4 辺とも閉じた壁 |
| 初期 | 全セルに水深 0.05 m。地下は空 |
| 粗度 | n = 0.03 |
| 比湧水量 | sy0 = 0.2(構成 b・c・d。両方の入力に書く) |
| 時間刻み | Δt = 0.2 s(地下水の各モデルも同じ刻み。管路の側方流は 1 ステップを 25 回に分ける) |
| 計算時間 | 900 s。Log.txt は 300 s ごと、分布と save は 900 s |
| 出力 | Log.txt(`f_disp_debug = 1` で貯留の列を全桁)、H・Hg(構成により Hg2・Ff・Hgc)、save/ |

構成は 4 つで、それぞれ最小入力 `param_<構成>.txt` と既定値を明示した `param_<構成>x.txt` の 2 本を回します。

| 構成 | 有効にするモデル | 最小入力で省く既定値("(default)" の行) | 0 の明示 | 与件 |
|---|---|---|---|---|
| a | バケツ(`f_gwvertical = 1`) | gw_infil_mmh = 10 mm/h、gw_capacity = 0.2 m(2 行) | — | — |
| b | Green-Ampt + 側方流動 + 風化基岩層(`f_gwvertical = 2`・`f_gwlateral = 1`・`f_gwlayer2 = 1`) | sd0 = 1 m、gw_ksv_mmh = 10 mm/h、gw_ksh_mmh = 360 mm/h、gw2_depth = 3 m、gw2_sy = 0.05、gw2_infil_mmh = 1 mm/h(6 行) | gw_psif、gw2_ksh_mmh、gw2_sat0 | sy0 |
| c | Green-Ampt + 凍土(`f_gwfrost = 1`、`fn_meteo`) | sd0、gw_ksv_mmh、fro_fifull = 20 ℃·day(3 行) | gw_psif、fro_fmin | sy0、temp0 = −8.64 ℃ |
| d | Green-Ampt + 管路連続体層(`f_gwconduit = 1`) | sd0、gw_ksv_mmh、gwc_cap = 0.01 m、gwc_depth = 3 m、gwc_sy = 0.05、gwc_slot_sy = 0.001、gwc_leak_mmh = 10 mm/h(7 行) | gw_psif | sy0、gwc_inlet = 0.01 個/m²、gwc_cnd_m2s = 0.002 m²/s、gwc_leak_layer = 1 |

構成 d の `gwc_inlet`(枡の密度)・`gwc_cnd_m2s`(通水能の密度)・`gwc_leak_layer`(交換の相手)には既定値がありません。
0 が「地表交換なし・側方流なし・交換なし」の明示になるためです。

## 理論

**既定値の採用。** 地下水の各モデルの初期化は、物性・校正値を `param_default`(`src/m_util.f90`)に通します。
namelist の値 $`x`$ が初期値の 0 のまま(未指定)なら既定値 $`x_{\mathrm{def}}`$ を採用し、採用した値を "(default)" 付きで
1 行表示します(developer.md §64.1)。

```math
x_{\mathrm{eff}} =
\begin{cases}
x_{\mathrm{def}} & (x = 0:\ \text{未指定。"(default)" を付けて表示})\\
x & (x \ne 0:\ \text{明示。値だけを表示})
\end{cases}
```

0 に明示の意味がある値(`gw_psif` = 0 の一定浸透能、`gw2_ksh_mmh` = 0 の層 2 の側方流なし、`gw2_sat0` = 0 の空の層 2、
`fro_fmin` = 0 など)には既定を置きません。`gwc_slot_sy` の既定は `gwc_sy` の 1/50、土層厚 sd0 の既定 1 m は地下水が
土層厚を要るときだけです。

**同値の筋道。** 既定値が `param_<構成>x.txt` に書いた値と同じ 2 進の値なら、2 本の run は同じ浮動小数点の演算を同じ順に
行うので、save の全ファイルと Log.txt がバイト一致します。既定値がずれていれば、その値が 900 s の計算に効く限り、
どこかのバイトが違います。表示の行数は、既定値を採用した値の数(4 構成で 18)を確かめます。

**既定値が効く式。** 各モデルの式は[地下水モデルの解説](../../docs/users_guide/gwflow_models.md) §2〜§8 にあります。
バケツ、Green-Ampt[^green11]、層 2、側方流動[^boussinesq04]の式は次のとおりです($`\Delta\theta = s_y`$)。

```math
\begin{aligned}
&\text{バケツ:} && \Delta h_g = \min\left(K\,\Delta t_s,\ h,\ c - h_g\right)\\
&\text{Green-Ampt:} && \Delta h_g = \min\left(f_{ac}\,f_v\,\Delta t_s,\ h,\ s_d\,s_y - h_g\right),
\quad f_v = K_{sv}\left(1 + \frac{\psi_f\,s_y}{F_{\mathrm{eff}}}\right)\\
&\text{層 2:} && \Delta h_{g2} = \min\left(K_{v2}\,\Delta t_s,\ h_g,\ d_2\,s_{y2} - h_{g2}\right)\\
&\text{側方流動:} && q_k = K_{sh}\,h_e\,\frac{H_c - H_n}{\Delta s_k}\,L_k,
\quad H = (z - s_d) + \frac{h_g}{s_y}
\end{aligned}
```

$`\psi_f = 0`$ では $`f_v = K_{sv}`$ の一定浸透能です。凍土の低減係数 $`f_{ac}`$ は、気温 $`T_a`$ が凍結温度 $`T_f`$ より低い間
凍結指数 $`FI`$ を積み、浸透能に掛けます(積雪なし。$`f_{ac} = 1`$ は凍土なしの構成)。

```math
FI(t) = \int_0^t \left(T_f - T_a\right) dt',
\qquad
f_{ac} = \max\left(f_{\min},\ 1 - \frac{FI}{FI_{\mathrm{full}}}\right)
```

管路層の水頭は、満管までは貯留係数 $`s_{yc}`$、満管の後は疑似スロットの貯留係数 $`s_{\mathrm{slot}}`$[^cunge64]で上がります。
土層との交換は、水頭の高い側から低い側へ、交換能 $`k_{\mathrm{leak}}`$ を上限に行います。

```math
H_c =
\begin{cases}
z - d_c + h_{gc}/s_{yc} & (h_{gc} \le c_c)\\
z - d_c + c_c/s_{yc} + (h_{gc} - c_c)/s_{\mathrm{slot}} & (h_{gc} > c_c)
\end{cases}
\qquad
\Delta h_g =
\begin{cases}
-\min\left(k_{\mathrm{leak}}\Delta t_s,\ h_g\right) & (H_s > H_c)\\
+\min\left(k_{\mathrm{leak}}\Delta t_s,\ h_{gc},\ s_d s_y - h_g\right) & (H_c > H_s)
\end{cases}
```

$`H_s = (z - s_d) + h_g/s_y`$ は土層の水頭です。

**湛水し続けたセルの値。** 下流の壁際のセルは 900 s のあいだ湛水し続け、貯留は容量より十分小さいので、上の
$`\min`$ は毎ステップ速さの項を選びます。計算時間 $`T`$ = 900 s の貯留は次の値になります(構成 b は側方流動による
出入りを除く)。

```math
h_g^{(a)} = K\,T = 2.50\ \mathrm{mm},
\qquad
h_g^{(b)} = \left(K_{sv} - K_{v2}\right) T = 2.25\ \mathrm{mm},
\qquad
h_{g2}^{(b)} = K_{v2}\,T = 0.25\ \mathrm{mm}
```

```math
FI(T) = (T_f - T_a)\,T = 0.09\ \mathrm{{}^\circ C\cdot day},
\qquad
f_{ac}(T) = 1 - \frac{0.09}{20} = 0.9955,
\qquad
h_g^{(c)} = K_{sv}\,T \left(1 - \frac{FI(T)}{2\,FI_{\mathrm{full}}}\right) = 2.49\ \mathrm{mm}
```

```math
h_g^{(d)} \le \left(K_{sv} + k_{\mathrm{leak}}\right) T = 5.0\ \mathrm{mm}
```

構成 d の等号は、管路の水頭が 900 s のあいだ土層の水頭より高いときです。既定値が違えば、これらの値も変わります。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`x`$, $`x_{\mathrm{def}}`$, $`x_{\mathrm{eff}}`$ | namelist の値・既定値・採用した値 | — |
| $`h`$ | 地表の水深 | m |
| $`h_g`$, $`h_{g2}`$, $`h_{gc}`$ | 土層(バケツ)・層 2・管路層の貯留(柱状換算水深) | m |
| $`K`$, $`c`$ | バケツの浸透能(gw_infil_mmh)・容量(gw_capacity) | mm/h, m |
| $`K_{sv}`$, $`\psi_f`$, $`F_{\mathrm{eff}}`$ | 鉛直飽和透水係数(gw_ksv_mmh)・湿潤前線の毛管圧力水頭(gw_psif = 0)・正則化した累積浸透深 | mm/h, m, m |
| $`s_d`$, $`s_y`$ | 土層厚(sd0)・比湧水量(sy0 = 0.2) | m, — |
| $`K_{v2}`$, $`d_2`$, $`s_{y2}`$ | 層 2 の浸透能(gw2_infil_mmh)・厚さ(gw2_depth)・比湧水量(gw2_sy) | mm/h, m, — |
| $`K_{sh}`$ | 側方飽和透水係数(gw_ksh_mmh) | mm/h |
| $`q_k`$, $`h_e`$, $`L_k`$, $`\Delta s_k`$ | エッジの流量・界面の飽和帯厚・通過幅・中心間の距離 | m³/s, m, m, m |
| $`H`$, $`H_s`$, $`H_c`$ | 側方流の全水頭・土層の水頭・管路層の水頭 | m |
| $`FI`$, $`FI_{\mathrm{full}}`$ | 凍結指数・低減係数が 0 になる凍結指数(fro_fifull) | ℃·day |
| $`f_{ac}`$, $`f_{\min}`$ | 凍土の低減係数・その下限(fro_fmin = 0) | — |
| $`T_a`$, $`T_f`$ | 気温(−8.64)・凍結温度(fro_tf = 0) | ℃ |
| $`c_c`$, $`d_c`$ | 管路層の容量(gwc_cap)・管底の深さ(gwc_depth) | m |
| $`s_{yc}`$, $`s_{\mathrm{slot}}`$ | 管路層の貯留係数(gwc_sy)・疑似スロットの貯留係数(gwc_slot_sy) | — |
| $`k_{\mathrm{leak}}`$ | 管路層と土層の交換能(gwc_leak_mmh) | mm/h |
| $`\Delta t_s`$, $`T`$ | 地下水の時間刻み(= Δt = 0.2 s)・計算時間(900 s) | s |

## 判定

`Run.sh` は reference を使いません(既定値を明示した run が対照)。構成 X = a, b, c, d ごとに項目 1 を、全体で項目 2 を
判定し、どちらかが外れると FAIL です。

**1. save と Log.txt のバイト一致**(構成ごと)。$`N_{\mathrm{diff}}`$ は違うバイトの数です。save/ は `diff -r` で全ファイル
(ファイルの組も)を比べ、`save_info.txt` の 1 行目(`! ENCflow restart save` で始まる保存の日時)だけを除きます。
Log.txt は `cmp` で比べます。

```math
N_{\mathrm{diff}}\left(\texttt{save\_X},\ \texttt{save\_Xx}\right) = 0,
\qquad
N_{\mathrm{diff}}\left(\texttt{result\_X/Log.txt},\ \texttt{result\_Xx/Log.txt}\right) = 0
```

**2. 既定値の表示の行数**(全体)。8 本の run の画面の記録 `Screen.log` で "(default)" を含む行を数えます。期待の
18 は最小入力の run の 2 + 6 + 3 + 7 で、明示の run は 0 行です。構成ごとの内訳と表示の値は判定しません。

```math
N_{\texttt{(default)}} = 18
```

## 結果

![結果: 既定値の表示の行数と、900 s の地下の貯留の縦断](figs/result.webp)

**図 2** (a) `Screen.log` の "(default)" の行数。青は最小入力の run、橙は既定値を明示した run(0 行)、黒の縦線は
`param_<構成>x.txt` に書いた 0 でない値の数(期待)です。表示された値と明示値の照合は Fig.py が行い、合否には入りません。
(b) 900 s の地下の貯留 Hg(層 1)の縦断(行の平均。どの行も同じ)。線は最小入力、白抜きの印は明示の run で、すべて
重なります。黄色の範囲は 900 s に湛水している列、破線は湛水し続けたセルの理論値、灰色の帯は出力の丸め(4 桁)です。

| 構成 | "(default)" の行 | 比べたファイル | 一致 | 900 s の S_grnd (m) | 湛水した列の Hg (m) |
|---|---:|---|---|---|---|
| a | 2 | state.dat・swflow_enc.dat・save_info.txt・Log.txt | 一致 | 0.00105991465427 | 0.0025 |
| b | 6 | a と同じ + gwflow_layer2.dat | 一致 | 0.00105991465427 | 0.0022〜0.0023(Hg2 は全セル 0.0002) |
| c | 3 | a と同じ + gwflow_frost.dat | 一致 | 0.00105896800104 | 0.0025(Ff は全セル 0.9955) |
| d | 7 | a と同じ + gwflow_conduit.dat | 一致 | 0.01144978207337 | 0.0049〜0.0050 |
| 計 | 18(期待 18) | | 合格 | | |

S_grnd は Log.txt の地下の貯留の領域平均で、構成 b は層 2、構成 d は管路層を含みます。

- 4 構成とも save の全ファイル(4〜5 個)と Log.txt がバイト一致し、"(default)" の行は最小入力の run で 2・6・3・7 行、
  明示の run で 0 行、合計 18 行です。表示された 18 個の値は `param_<構成>x.txt` の明示値と同じです(図 2 (a))。
- 湛水し続けた下流の 6 列(x = 34〜40 m)では、Hg が理論値に出力の桁で合います。a・c は 0.0025 m(理論 2.50 mm・
  2.49 mm)、b は 0.0022〜0.0023 m(理論 2.25 mm)です。層 2 の Hg2 は全セル 0.0002 m(理論 0.25 mm)、凍土の低減係数
  Ff は全セル 0.9955(理論 1 − 0.09/20)です。
- 構成 d の湛水した列は 0.0049〜0.0050 m で、理論の上限 5.0 mm より最大 0.1 mm 少なくなります。管路は空から始まるので、
  管路の水頭が土層の水頭を超えるまでは、管路から土層への漏水が起きません。
- 上流の列は、水が流れ去ると浸透が止まるので、Hg が理論値より小さくなります。構成 d では x < 25 m の列で土層の水が
  すべて管路へ移ります(Hg = 0)。交換の向きは管路の水頭と土層の水頭 $`H_s = (z - s_d) + h_g/s_y`$ の比較で決まるので、
  この境の位置には sd0 の既定値が効きます。
- a と b の S_grnd と地表の貯留 S_surf は 14 桁まで一致します。$`\psi_f = 0`$ の Green-Ampt はバケツと同じ一定の浸透能
  (10 mm/h)になり、層 2 への浸透と側方流動は地下の総量を変えないためです。
- 都合の悪い点: 容量にしか使われない `gw_capacity`(a)と `gw2_depth`・`gw2_sy`(b)は、900 s の貯留(最大 2.5 mm・
  0.25 mm)が容量(0.2 m・0.15 m)に遠く届かないので、結果に効きません。この 3 つの既定値が変わっても 2 本の run は
  一致し、行数も 18 のままで、この検定は通ります。
- 全構成で、地表と地下の貯留の和 S_total が初期の水の 0.05 m のまま保たれます(Log.txt の 300 s ごと)。

## 限界

- 容量にしか使われない値(上の 3 つ)の既定値は確かめていません。確かめるには、容量に届くまで回す構成が要ります。
- 項目 2 は行数だけを数えます。構成ごとの内訳と表示の値の照合は図 2 (a) にあるだけで、合否には入りません。
- 既定値の物理的な妥当性(土性・観測との比較)は、この検定の範囲の外です。根拠は
  [地下水モデルの解説](../../docs/users_guide/gwflow_models.md#10-パラメータと既定値の根拠) §10 と developer.md §64.2 にあります。
  モデルの式は [test/frost](../frost/README.md)(凍土)、[test/conduit](../conduit/README.md)(管路層)、
  [test/gwlateral](../gwlateral/README.md)(側方流動)、[test/gwseep](../gwseep/README.md)(浸透から湧出までの台帳)などで
  確かめます。
- namelist の初期値として持つ数値設定・方式の既定(`gw_eps`・`gw_diagratio`・`f_gw_opening`・`gwc_cw`・`gwc_co`・
  `gwc_eps_h`・`gwc_nsubmax`・`fro_tf`・`fro_ct`)は、どちらの入力にも書かないので比べません。
- 井戸揚水、層 2 の側方流動、管路層と層 2 の交換(`gwc_leak_layer = 2`)、マップでの指定(`fn_gw_ksv` など。マップを
  指定したスカラーには既定を置かない)の構成は含みません。

## 実行

```
make
./Run.sh            # 逐次(8 本で約 1 分以下)
./Run_MPI.sh 2      # MPI(N ランク。既定 2)
python3 Fig.py      # 図 1・図 2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference との比較はしません。合否は `Run.sh` が項目 1・2 で判定します。`Run_MPI.sh` は同じ 4 対を N ランクで回して
同じ判定をし、`Run.sh` が残した逐次の save(`save_<構成>_serial/`)とも比べます(既定のビルドでは違えば不合
格。`make OPT=fast` のビルドでは、最適化の差で起こり得るので警告だけ。developer.md §172.2)。`Run_MPI.sh` は
`save_<構成>/`・`result_<構成>/` を上書きします。Fig.py は `Run.sh` の `Screen.log` と結果を読みます。
夜間の CI(`nightly.yml` の rest-serial)が `Run.sh` を回します(`Run_MPI.sh` は回しません)。

| ファイル | 内容 |
|---|---|
| `param_a.txt`〜`param_d.txt` | 最小入力(既定値を省く) |
| `param_ax.txt`〜`param_dx.txt` | 既定値をすべて明示した対照 |
| `data_gwdefault/z.txt` | 地形(勾配 0.1 の一様斜面) |
| `Run.sh`・`Run_MPI.sh` | 8 本の実行と判定(項目 1・2) |
| `Fig.py` | 図 1・図 2 |
| `Screen.log` | 8 本の画面の記録(項目 2 で "(default)" を数える) |
| `result_<構成>/`・`result_<構成>x/` | Log.txt と H・Hg などの分布(0 s・900 s) |
| `save_<構成>/`・`save_<構成>x/` | 900 s の保存状態(項目 1 で比べる)。`save_<構成>_serial/` は `Run_MPI.sh` と比べるための写し |

## 関連文書

- [地下水](../../docs/users_guide/gwflow.md#とりあえず動かしてみる最小入力) — 最小入力と各パラメータの既定値
- [地下水モデルの解説](../../docs/users_guide/gwflow_models.md#10-パラメータと既定値の根拠) — 各モデルの式(§2〜§8)と既定値の根拠(§10)
- developer.md §62(既定値の方針)・§64.1(仕組み)・§64.2(値と根拠)・§64.3(この検定)
- 同じ型の検定: [test/icevap](../icevap/README.md)、[test/lava](../lava/README.md) 構成 3、[test/glacier](../glacier/README.md) 構成 3、
  [test/tide](../tide/README.md) 構成 2、[test/driftwood](../driftwood/README.md)・[test/bldgdebris](../bldgdebris/README.md) の構成 4・5

## 参考文献

[^green11]: Green, W. H. and Ampt, G. A. (1911): Studies on soil physics, 1. The flow of air and water through soils. *J. Agric. Sci.*, 4, 1–24.
[^boussinesq04]: Boussinesq, J. (1904): Recherches théoriques sur l'écoulement des nappes d'eau infiltrées dans le sol et sur le débit des sources. *J. Math. Pures Appl.*, 10, 5–78.
[^cunge64]: Cunge, J. A. and Wegner, M. (1964): Intégration numérique des équations d'écoulement de Barré de Saint-Venant par un schéma implicite de différences finies. *La Houille Blanche*, 1, 33–39.(Preissmann スロット)
