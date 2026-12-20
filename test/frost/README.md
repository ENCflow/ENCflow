# test/frost — 凍土による浸透抑制(f_gwfrost)の線形低減と解析解

[English](en/README.md)

[凍土による浸透抑制](../../docs/users_guide/gwflow.md#凍土による浸透抑制f_gwfrost1list_gwflow_frost)(`f_gwfrost = 1`、
`&list_gwflow_frost`)で、一定の気温のもとで凍結指数 FI が直線的に増え、浸透能に掛ける低減係数
$`F_f = 1 - FI/FI_{\mathrm{full}}`$ が 1 から 0 へ下がるとき、地下へ入った水の量が離散の解析解に一致することを確かめる
解析検定です。式は[地下水のモデルの解説](../../docs/users_guide/gwflow_models.md#8-凍土による浸透抑制f_gwfrost--1) §8 に
あります。

地下の貯留は Log.txt の全ての行で離散の解析解に表示の 14 桁で一致し(3600 s で 0.0179975 m)、地表の水量はその分だけ
減って総水量は 0.05 m のまま変わりません。低減係数の分布は 0・1800・3600 s で全てのセルが 1・0.5・0 です。
Log.txt は reference とのビット一致を求め、解析解との比較は `Check_frost.py` が判定します。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 平坦な閉じた領域の平面・横断と計算の鎖](figs/setup.webp)

**図 1** 配置。(a) 平面。21 × 21 セルの平坦な閉じた領域で、全てのセルが同じ条件です。(b) 横断。初めは地表に 0.05 m の
水があり、地下は空です。水は一定の浸透能 $`K_s`$ に低減係数 $`F_f`$ を掛けた速さで土層へ入ります(地表の水の厚さは誇張
して描く)。(c) 計算の鎖。ステップごとに気温から凍結指数を積み、低減係数を求め、浸透能に掛けます。

| 項目 | 値 |
|---|---|
| 領域 | 42 m × 42 m、21 × 21 セル(Δx = Δy = 2 m)。地盤は平坦、四周は壁 |
| 土層 | 厚さ 1 m、比湧水量 0.2(容量 0.2 m) |
| 浸透 | Green-Ampt、`gw_ksv_mmh = 36`($`K_s`$ = 1e-5 m/s)、`gw_psif = 0`(一定の浸透能に退化)。側方流なし |
| 初期 | 地表の水 $`h_0`$ = 0.05 m(一様)、地下の貯留 0、凍結指数 0 |
| 気温 | −8.64 ℃(`&list_meteo` の `temp0`。一定・一様) |
| 凍土 | `fro_fifull = 0.36` ℃·day(t = 3600 s で完全に凍る)、`fro_fmin = 0`(完全に凍ると不浸透)。ほかは既定(しきい気温 0 ℃、積雪の断熱なし) |
| 時間 | dt = 0.5 s、3600 s |
| 出力 | Log.txt を 300 s ごと(S 列は全有効桁。`f_disp_debug = 1`)、低減係数 Ff と地下の貯留 Hg(テキスト、小数 4 桁)を 1800 s ごと |

`fro_fifull` の既定は 20 ℃·day(根拠は[解説](../../docs/users_guide/gwflow_models.md#8-凍土による浸透抑制f_gwfrost--1) §8)
で、このケースの 0.36 は 1 時間で完全に凍るように選んだ解析の検定のための値です。

## 理論

**凍結指数と低減係数。** 気温 $`T_a`$ がしきい $`T_f`$ を下回る間、凍結指数は $`T_f - T_a`$ の速さで積まれます(単位は
℃·day。積雪がなければ断熱の因子は 1)。1 ステップの増分は一定で、ステップ $`k`$ の低減係数は直線的に下がり、
$`N`$ = 7200 ステップ(3600 s)でちょうど 0 になります。凍土の計算は浸透の前に行うので、ステップ $`k`$ の浸透には
$`F_{f,k}`$ が掛かります。

```math
\Delta FI = \frac{(T_f - T_a)\,\Delta t}{86400} = 5 \times 10^{-5}\ {}^\circ\mathrm{C\,day},
\qquad
F_{f,k} = \max\!\left( f_{\min},\ 1 - \frac{k\,\Delta FI}{FI_{\mathrm{full}}} \right) = 1 - \frac{k}{N},
\qquad
N = \frac{FI_{\mathrm{full}}}{\Delta FI} = 7200
```

**浸透の離散和。** `gw_psif = 0` の Green-Ampt の浸透能は一定の $`K_s`$ で、低減係数を掛けた $`K_s F_{f,k}`$ が各ステップの
浸透の速さです。浸透できる量の合計(0.0179975 m)は初期の水(0.05 m)より少なく、土層の容量(0.2 m)にも届かないので、
地表の水も土層も頭打ちになりません。時刻 $`t_n = n\,\Delta t`$ の地下の貯留はステップの和で厳密に決まり、閉じた領域なので
総水量は変わりません。

```math
S_{\mathrm{grnd}}(t_n) = K_s\,\Delta t \sum_{k=1}^{n} \left( 1 - \frac{k}{N} \right)
= K_s\,\Delta t \left( n - \frac{n(n+1)}{2N} \right),
\qquad
S_{\mathrm{surf}} = h_0 - S_{\mathrm{grnd}},
\qquad
S_{\mathrm{total}} = h_0
```

3600 s($`n = N`$)では $`S_{\mathrm{grnd}} = K_s\,\Delta t\,(N - 1)/2`$ = 0.0179975 m です。連続の形
$`K_s\,t\,(1 - t/2T)`$($`T`$ = 3600 s)の 0.018 m より $`K_s\,\Delta t/2`$ = 2.5e-6 m 少なく、判定には離散の和を使います。
側方流がないので、地下の貯留の分布は全てのセルで $`S_{\mathrm{grnd}}`$ に等しく、低減係数の分布は 0・1800・3600 s で
1・0.5・0 です。

モデルは地温・凍結深・不凍水を解かない度日法の最簡モデルです([地下水の章](../../docs/users_guide/gwflow.md#凍土による浸透抑制f_gwfrost1list_gwflow_frost))。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`T_a`$, $`T_f`$ | 気温(−8.64 ℃)、凍結・融解のしきい気温(`fro_tf`、0 ℃) | ℃ |
| $`FI`$, $`FI_{\mathrm{full}}`$ | 凍結指数、低減係数が最小になる凍結指数(`fro_fifull`、0.36 ℃·day) | ℃·day |
| $`F_f`$, $`f_{\min}`$ | 低減係数(分布出力の Ff)、その下限(`fro_fmin`、0) | — |
| $`K_s`$ | 浸透能(1e-5 m/s) | m/s |
| $`\Delta t`$, $`N`$ | 時間刻み(0.5 s)、完全に凍るまでのステップ数(7200) | s, — |
| $`h_0`$ | 初期の地表の水深(0.05 m) | m |
| $`S_{\mathrm{surf}}`$, $`S_{\mathrm{grnd}}`$, $`S_{\mathrm{total}}`$ | 地表の水量・地下の貯留・総水量の領域平均(Log.txt の 3〜5 列目) | m |

## 判定

**回帰。** `result/Log.txt` を `reference/` と Compare_ref.sh で比べ、全ての数値が ULP = 0(表示の最終桁まで同じ)で
一致すること。

`Check_frost.py` の判定は次のとおりです。Log.txt が 3600 s まで出ていることも確かめます。$`S^{\mathrm{ex}}_{\mathrm{grnd}}`$ は
上の離散の和です。

**1. 地下の貯留**(Log.txt の全ての行)。0 s の行は厳密に 0 で、ほかの行では次を満たすこと。

```math
\max_{t > 0} \frac{\bigl| S_{\mathrm{grnd}}(t) - S^{\mathrm{ex}}_{\mathrm{grnd}}(t) \bigr|}{S^{\mathrm{ex}}_{\mathrm{grnd}}(t)} < 10^{-9}
```

**2. 地表の水量と総水量**(Log.txt の全ての行)。

```math
\max_{t} \bigl| S_{\mathrm{surf}}(t) - (h_0 - S^{\mathrm{ex}}_{\mathrm{grnd}}(t)) \bigr| < 10^{-13}\ \mathrm{m},
\qquad
\max_{t} \bigl| S_{\mathrm{total}}(t) - h_0 \bigr| < 10^{-13}\ \mathrm{m}
```

**3. 低減係数の分布**(0・1800・3600 s の `Ff0000〜0002.txt`、各 441 セル)。許容は小数 4 桁の表示の丸め(半量子
5e-5)に余裕 1e-9 を足した幅です。

```math
\max_{\mathrm{cells}} \Bigl| F_f - \Bigl( 1 - \frac{t/\Delta t}{N} \Bigr) \Bigr| \le 5 \times 10^{-5} + 10^{-9}
```

**4. 地下の貯留の分布**(3600 s の `Hg0002.txt`、441 セル)。

```math
\max_{\mathrm{cells}} \bigl| h_g - S^{\mathrm{ex}}_{\mathrm{grnd}}(3600\ \mathrm{s}) \bigr| \le 5 \times 10^{-5} + 10^{-9}\ \mathrm{m}
```

**5. 積雪モジュールなしの積雪断熱で開始時に止まる**(developer.md §188。`Run.sh` が判定)。`param_stop_swe.txt` は
上の設定に積雪断熱の水当量 `fro_swe0 = 0.05` m を足し、積雪モジュール(`fn_snow`)を与えません。断熱は積雪水量を
読むので、積雪がなければ黙って断熱なしになります。終了コードが 0 でなく、画面に
`ERROR: list_gwflow_frost: fro_swe0 > 0 requires the snow model` の行が出ることを確かめます(`Run_MPI.sh` は回しません)。

**6. 地下水の計算を外した再開で開始時に止まる**(developer.md §188。`Run.sh` が判定)。`param_rt1.txt` は上の設定を
1800 s まで回し、状態を `save_rt/` に保存します。保存には凍結指数のファイル gwflow_frost.dat が入ります。
`param_stop_nogw.txt` はこの保存から `fn_gwflow` を与えずに再開します。地下水を計算しなければ凍結指数は読まれずに
捨てられ、地下の貯留も更新されなくなるので、開始時に止めます。終了コードが 0 でなく、画面に
`ERROR: gwflow: gwflow_frost.dat exists in save_rt but fn_gwflow is not given at restart` で始まる行が出ることを
確かめます(`Run_MPI.sh` は回しません)。

## 結果

![結果: 貯留の時系列と解析解、低減係数、判定の値](figs/frost.webp)

**図 2** 結果。(a) Log.txt の地表の水量・地下の貯留・総水量(点)と離散の解析解(線)。(b) 低減係数。線が
$`1 - FI/FI_{\mathrm{full}}`$、点が分布出力の Ff(全 441 セルの最小と最大が重なる)。(c) 判定の値と許容(対数の軸。値が 0 の
項目は左端に置く)。

| 項目 | 計算 | 解析解 | 判定の値 | 許容 |
|---|---|---|---|---|
| 回帰(Log.txt) | 一致 | — | — | ULP = 0 |
| 1 地下の貯留(3600 s) | 0.01799750000000 m | 0.0179975 m | 1.2e-12(全行の最大。300 s) | < 1e-9 |
| 2 地表の水量(3600 s) | 0.03200250000000 m | 0.0320025 m | 3.3e-15 m(全行の最大) | < 1e-13 m |
| 2 総水量 | 全ての行で 0.05000000000000 m | 0.05 m | 0 | < 1e-13 m |
| 3 低減係数(0・1800・3600 s) | 1.0000・0.5000・0.0000(全てのセル) | 1・0.5・0 | 0 | 5e-5 |
| 4 地下の貯留の分布(3600 s) | 0.0180 m(全てのセル) | 0.0179975 m | 2.5e-6 m | 5e-5 m |
| 5 積雪モジュールなしの積雪断熱 | 終了コード 1、期待の文言 | — | 止まる | — |
| 6 地下水の計算を外した再開 | 終了コード 1、期待の文言 | — | 止まる | — |

- 全ての項目が合格します。Log.txt の地下の貯留は 13 行の全てで、離散の解析解を小数 14 桁に丸めた値と同じです。判定の値
  1.2e-12 は、この丸めを相対で見たもの(300 s の行)です。
- 連続の形 $`K_s t (1 - t/2T)`$ とは最大 2.5e-6 m(3600 s で相対 1.4e-4)違うので、判定は離散の和で行います。時間刻みへの
  依存は解析解そのものに入っています。
- 地下の貯留の分布は小数 4 桁の出力(0.0180 m)なので、項目 4 は離散と連続の違い(2.5e-6 m)を見分けられません。この
  違いは項目 1 が Log.txt の全桁で確かめます。

## 限界

- 確かめるのは、凍結指数 0 から一定の気温で凍る過程と、下限 0 の低減係数だけです。融解(`fro_ct`)、下限 `fro_fmin` > 0、
  上限 `fro_fimax`、積雪の断熱(`fro_swe0`)、初期の凍結指数(`fro_fi0`)、気温の減率、凍結指数の再開(判定 6 は
  gwflow_frost.dat を書くだけで、読む往復はしない)は通りません。developer.md §16.4 に、融解(初期 0.36 ℃·day、
  +8.64 ℃、`fro_ct` = 0.5)で Ff が 1800 s に 0.25・3600 s に 0.5、積雪の断熱(積雪水量 0.1 m、`fro_swe0` = 0.1 m)で
  3600 s に $`1 - e^{-1}`$ = 0.6321 になる例と、再開の往復が直行の計算と Log.txt でビット一致する例があります(Run.sh
  では回さない)。
- 鉛直のモデルは Green-Ampt(一定の浸透能)だけで、バケツモデルの浸透への掛け方は通りません。
- モデルは度日法の最簡モデルで、地温・凍結深・不凍水を解きません。実際の流域では `fro_fifull` を流出の観測から合わせます
  ([地下水の章](../../docs/users_guide/gwflow.md#凍土による浸透抑制f_gwfrost1list_gwflow_frost))。

## 実行

```bash
make
./Run.sh          # 1 スレッドで約 5 秒
./Run_MPI.sh 2    # 2 ランク(逐次の reference と ULP = 0)。続けて Check_frost.py
python3 Fig.py    # 図(figs/)。python3 Fig.py en で英語の図(en/figs/)
```

`Run.sh` は Log.txt を reference と比べ(回帰)、続けて `Check_frost.py` で解析解と比べ、最後に判定 5・6 の停止を
確かめます。どれかが不合格なら止まります。毎 push の CI で逐次(`Run.sh`)と np = 2(`Run_MPI.sh 2`)を、夜間の CI で np = 1・2・4 と `-fcheck=all` の
ビルド(逐次と np = 2 のビット一致)を回します。

| ファイル | 内容 |
|---|---|
| `Run.sh` | 回帰(Log.txt、ULP = 0)と `Check_frost.py`、判定 5・6 の停止 |
| `Run_MPI.sh` | MPI で回し、逐次の reference と比べる(ULP = 0)。続けて `Check_frost.py` |
| `Check_frost.py` | 判定 1〜4(Log.txt・`Ff0000〜0002.txt`・`Hg0002.txt` を読む) |
| `Fig.py` | 図 1・図 2(結果のファイルを読み、解析解と判定の値を `Check_frost.py` と同じ式で計算する) |
| `param.txt` | 計算の設定 |
| `param_stop_swe.txt` | 開始時に止まる設定(判定 5) |
| `param_rt1.txt` | 判定 6 のための保存(1800 s まで回して `save_rt/` に書く) |
| `param_stop_nogw.txt` | 開始時に止まる設定(判定 6。`save_rt/` から `fn_gwflow` なしで再開する) |
| `reference/` | Log.txt(回帰の基準) |

## 関連文書

- [地下水の章: 凍土による浸透抑制](../../docs/users_guide/gwflow.md#凍土による浸透抑制f_gwfrost1list_gwflow_frost)、
  [Green-Ampt](../../docs/users_guide/gwflow.md#green-amptf_gwvertical2list_gwflow_greenampt)
- [地下水のモデルの解説](../../docs/users_guide/gwflow_models.md#8-凍土による浸透抑制f_gwfrost--1) §8(凍結指数・低減係数の式と
  既定値の根拠)
- developer.md §16.4(凍土のモデル・状態・検証)、developer.md §64.2(`fro_fifull` の既定値)
