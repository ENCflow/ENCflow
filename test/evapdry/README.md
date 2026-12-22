# test/evapdry — 土の乾き具合による蒸発散の抑制(evap_hglim)

[English](en/README.md)

[蒸発散](../../docs/users_guide/forcing.md#蒸発散list_evap)の `evap_hglim`($`h_{lim}`$)を与えると、地下水から引く蒸発散を、
地下の貯留 $`h_g`$ が $`h_{lim}`$ より少ないときに $`h_g/h_{lim}`$ の割合に減らします。平らな閉領域に 1 時間の雨をしみ込ませ、
雨の後の地下の貯留の減り方を解析解と比べ、水の収支と水質の台帳が閉じること、雨の物質が水のない地表に残らないことを
確かめる検定です。あわせて、地下水の計算(`fn_gwflow`)を外して保存の状態から再開したとき、蒸発散が復元した地下の
貯留から引かないことを確かめます。式は
[降雨・気象のモデルの解説](../../docs/users_guide/forcing_models.md) §3 にあります。

3 構成とも、雨の後(1.5 時間以降)の地下の貯留は解析解に、1.5 時間の値に対して最大 2.6e−13(Log の印字の最終桁)で合い、
許容 1e−9 の内です。水の収支の相対残差は最大 1.6e−8、水質の台帳は 0 で、許容 1e−6 の内です。雨の物質は水とともにすべて
地下へ入り、水のない地表には残りません。地下水の計算を外した再開では、開始時に警告が出て、地下の貯留は再開の時刻の
値のまま変わらず、蒸発散は 0 です。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 平面・1 セルの水の行き先・水分ストレス係数](figs/setup.webp)

**図 1** 配置。(a) 平面。平らな閉領域で、全セルが同じ状態になります(地表の流れも地下の流れもない)。(b) 1 セルの水の
行き先。雨はバケツ型の浸透ですべて地下の貯留 $`h_g`$ にしみ込み、蒸発散は $`h_g`$ から速さ $`E K_s(h_g)`$ で引かれます。
破線は構成 a・b の $`h_{lim}`$ です。(c) 水分ストレス係数 $`K_s`$。点は判定の起点(1.5 時間)の貯留 $`H_1`$ で、構成 a・c は
$`K_s = 1`$、構成 b は 0.50 から始まります。

| 項目 | 値 |
|---|---|
| 領域 | 100 m × 100 m(10 × 10 セル、Δx = Δy = 10 m) |
| 地形 | 平ら(地盤高 1 m)。4 辺とも閉じた壁 |
| 雨 | 一様。50 mm/h を 0〜60 分、61 分で 0 へ線形に下げる(`prtype = 1`、`dt_prupdate` = 1 分)。濃度 1 mg/L のトレーサを持つ(`wq_rain_conc`) |
| 地下 | バケツ型(`f_gwvertical = 1`)。浸透能 200 mm/h、容量 0.1 m。側方流なし |
| 蒸発散 | 一定の可能蒸発散 $`E`$ = 48 mm/day(2 mm/h。`f_evmodel = 1`)。`evap_hglim` は構成ごと |
| 粗度 | n = 0.05 |
| 時間刻み | Δt = 10 s |
| 計算時間 | 30 時間。Log.txt・evap.csv・wq.csv は 30 分ごと、分布(H・C)は 6 時間ごと |
| 出力 | Log.txt(`f_disp_debug = 1` で S_surf・S_grnd・S_total を全桁)、evap.csv、wq.csv |

| 構成 | 入力 | evap_hglim | 雨の後の減り方 | 判定の項目 |
|---|---|---|---|---|
| a | `param.txt` | 0.02 m | $`h_g > h_{lim}`$ の間は線形、下回ると時定数 10 時間の指数減衰 | 1〜5 |
| b | `param_b.txt` | 0.1 m | はじめから時定数 50 時間の指数減衰 | 2・3 |
| c | `param_c.txt` | なし | 速さ $`E`$ で線形に減り、尽きて 0 | 2・3 |
| N1 → N2 | `param_nogw1.txt` → `param_nogw2.txt` | 0.02 m | N1 は構成 a から水質を外して 1.5 時間まで回し、状態を保存する。N2 はその保存から `fn_gwflow` を与えずに 3 時間まで回す | 6 |

## 理論

**土の乾き具合による抑制。** 蒸発散は、樹冠保水 → 地表水 → ため池などの貯留 → 地下水の順に、ある水量を上限に引きます
(developer.md §27)。`evap_hglim` を与えると、地下水の段の要求に水分ストレス係数 $`K_s`$ を掛けます。FAO-56 の水分
ストレス係数[^allen98]で、残りの有効水分を $`h_g`$、$`(1-p)\,TAW`$ を $`h_{lim}`$ と読んだもので、HBV の土壌水分による
低減[^bergstrom95]と同じ線形の形です(developer.md §27.2)。

```math
E_g = K_s\,E,
\qquad
K_s = \min\left(1,\ \frac{h_g}{h_{lim}}\right)
```

**ステップの中の厳密解。** 雨の後は地表の水がなく(浸透能 200 mm/h が雨 50 mm/h より大きい)、流れもないので、各セルの
$`h_g`$ は次の常微分方程式に従います。ENCflow はこれを、ステップの中で要求の速さ $`E`$ を一定として厳密に解きます
(`m_evap` の `hg_draw`)。厳密な解の写像を重ねても厳密なので、数値解は時間刻みによらず解析解に丸めの範囲で一致します。

```math
\frac{dh_g}{dt} = -E\,\min\left(1,\ \frac{h_g}{h_{lim}}\right)
```

時刻 $`T_1`$ = 1.5 時間の貯留 $`H_1`$ から経過時間 $`\tau`$ の解は次のとおりです(`Check_evapdry.py` の `expected`)。

```math
h_g(\tau) =
\begin{cases}
\max\left(H_1 - E\tau,\ 0\right) & (h_{lim}\ \text{なし})\\
H_1 - E\tau & (H_1 > h_{lim},\ \tau \le t_{lin})\\
h_{lim}\exp\left(-E\,(\tau - t_{lin})/h_{lim}\right) & (H_1 > h_{lim},\ \tau > t_{lin})\\
H_1\exp\left(-E\tau/h_{lim}\right) & (H_1 \le h_{lim})
\end{cases}
\qquad
t_{lin} = \frac{H_1 - h_{lim}}{E}
```

時定数 $`h_{lim}/E`$ は構成 a が 10 時間、構成 b が 50 時間です。構成 a は $`t_{lin}`$ = 14.05 時間後(15.55 時)に $`h_{lim}`$ に
達し、構成 c は 23.85 時間後(25.35 時)に 0 になります。

**雨の間。** 雨の間も蒸発散は働き、$`h_g < h_{lim}`$ の間は抑えられるので、$`H_1`$ は構成ごとに違います(抑制の強い構成
ほど多く残る)。判定は雨の後の $`H_1`$ から解析解を始めます。抑制のない構成 c では、地下の貯留は降った雨 $`P_{held}(t)`$ から
$`Et`$ を引いた値です。

**水の収支と台帳。** 領域は閉じているので、最後の総水量(S_total)と蒸発散の総量の和は、雨の総量に等しくなります。雨の
濃度が 1 mg/L(= 1 g/m³)なので、水質の台帳の雨の質量 in_rain_g [g] は雨の体積 [m³] に等しく、雨の総量はそれを面積で
割って得ます。蒸発では物質が残るので、台帳では入れた質量が、地表・地下などに今ある質量の和に等しくなります。雨の物質は
雨水と同じく浸透より前に地表へ入り、同じステップの浸透が地表の水と同じ割合で運びます
([水質のモデルの解説 §4](../../docs/users_guide/wq_models.md#4-浸透同伴と地下水経由の輸送))。この構成では地表の水が雨の間も
すべてしみ込んで 0 なので(浸透能 200 mm/h が雨 50 mm/h より大きい)、地表の質量 $`M_s`$ も 0 です。

```math
S_{\mathrm{total}}(T) + \frac{V_{\mathrm{ev}}(T)}{A} = \frac{M_{\mathrm{rain}}(T)}{c_{\mathrm{rain}}\,A},
\qquad
M_{\mathrm{rain}}(t) = \sum M(t),
\qquad
M_s(t) = 0
```

**地下水の計算を外した再開。** 地下の貯留 $`h_g`$ は保存の状態に入っているので、`fn_gwflow` を与えずに再開しても復元
されます。地下水を計算しないときの $`h_g`$ は更新されず、水の台帳(Log.txt の S_grnd)にも数えないので、蒸発散は地下水の
段を飛ばします(developer.md §192)。地表が乾いていれば、蒸発散はどこからも引きません。

雨の総量は 50.694 mm です。50 mm/h を 60 分降らせた 50 mm より 0.694 mm 多いのは、強度を `dt_prupdate`(1 分)ごとに更新
ステップの終わりの時刻で評価して保つためです(developer.md §82.2)。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`h_g`$ | 地下の貯留(柱状換算水深。Log.txt の S_grnd はその領域平均) | m |
| $`h_{lim}`$ | 抑制を始める地下の貯留量(evap_hglim) | m |
| $`E`$ | 可能蒸発散(evap0 = 48 mm/day) | m/s |
| $`E_g`$, $`K_s`$ | 地下水から引く蒸発散・水分ストレス係数 | m/s, — |
| $`T_1`$, $`H_1`$ | 判定の起点(1.5 時間)・その時刻の S_grnd | h, m |
| $`\tau`$, $`t_{lin}`$ | $`T_1`$ からの経過時間・$`h_{lim}`$ に達するまでの時間 | s |
| $`P_{held}`$ | 保った強度で降った累積雨量 | m |
| $`S_{\mathrm{total}}`$, $`S_{\mathrm{surf}}`$ | 地表と地下の貯留の和・地表の貯留(領域平均。Log.txt) | m |
| $`V_{\mathrm{ev}}`$ | 累積蒸発散量(evap.csv の ev_total_m3) | m³ |
| $`V_{\mathrm{ev,gw}}`$ | 地下水から引いた累積蒸発散量(evap.csv の ev_gw_m3) | m³ |
| $`M_{\mathrm{rain}}`$, $`c_{\mathrm{rain}}`$ | 雨で入れた物質の質量(wq.csv の in_rain_g)・雨の濃度(1 g/m³) | g, g/m³ |
| $`\sum M`$ | 地表・地下・表面プール・ダム／湖沼・ため池の現在質量の和(wq.csv の mass_surface_g・mass_gw_g・mass_pool_g・mass_dam_g・mass_rs_g) | g |
| $`M_s`$ | 地表の質量(wq.csv の mass_surface_g) | g |
| $`A`$ | 有効セルの総面積(10 000 m²) | m² |
| $`T`$ | 計算時間(30 時間) | h |

## 判定

`Run.sh` は構成 a で項目 1〜5 を、構成 b・c で項目 2・3 を、構成 N1 → N2 で項目 6 を判定し、どれかが外れると止まります
(終了コード 1)。

**1. reference と一致する**(構成 a。`../Scripts/Run_case.sh`・`Compare_ref.sh`)。`result/Log.txt` と `result/evap.csv` の
数値を、`reference/` の同じ位置の数値と比べます。$`a`$ は計算、$`b`$ は reference の値、$`q`$ はその数値の印字の最終桁です。
数値のトークン(末尾の % と CSV の区切りのカンマは除く)がどれも次のどちらかを満たすことを見ます。

```math
\lvert a - b\rvert \le \mathrm{RTOL}\cdot\max(\lvert a\rvert, \lvert b\rvert)
\quad\text{または}\quad
\mathrm{round}\!\left(\frac{\lvert a - b\rvert}{q}\right) \le \mathrm{ULP},
\qquad
\mathrm{RTOL} = 0,\quad \mathrm{ULP} = 0
```

数値でないトークンは文字列として一致を求め、行数とトークン数も一致を要します。`param.txt` が `reference/param.txt` と
違うときは、比較できないとして止めます。

**2. 解析解に一致する**(構成 a・b・c。`Check_evapdry.py decay`)。Log.txt の 1.5 時間の行を起点に、2〜30 時間の 57 行で
比べます。起点の地表の貯留は 0 でなければなりません。

```math
\max_{t > T_1}\frac{\lvert S_{\mathrm{grnd}}(t) - h_g(t - T_1)\rvert}{H_1} \le 10^{-9},
\qquad
S_{\mathrm{surf}}(T_1) = 0
```

**3. 水の収支が閉じる**(構成 a・b・c。`Check_evapdry.py evbal`)。30 時間の値で比べます。許容は CSV の印字(有効 8 桁)の
精度です。

```math
\frac{\left\lvert S_{\mathrm{total}}(T) + V_{\mathrm{ev}}(T)/A - M_{\mathrm{rain}}(T)/(c_{\mathrm{rain}}A)\right\rvert}{M_{\mathrm{rain}}(T)/(c_{\mathrm{rain}}A)} \le 10^{-6}
```

**4. 水質の台帳が閉じる**(構成 a。`Check_evapdry.py ledger`)。wq.csv の、$`M_{\mathrm{rain}} > 0`$ の全行の最大で比べます。

```math
\max_{t}\frac{\left\lvert M_{\mathrm{rain}}(t) - \sum M(t)\right\rvert}{M_{\mathrm{rain}}(t)} \le 10^{-6}
```

**5. 雨の物質が地表に残らない**(構成 a。`Check_evapdry.py surface`)。wq.csv の、$`M_{\mathrm{rain}} > 0`$ の全行の最大で
比べます。前提として、Log.txt の $`S_{\mathrm{surf}}`$ が全行で 0 であることも確かめます。

```math
\max_{t}\frac{M_s(t)}{M_{\mathrm{rain}}(t)} \le 10^{-6}
```

**6. 地下水の計算を外した再開で地下の貯留を引かない**(構成 N2。`Run.sh` と `Check_evapdry.py nogw`。developer.md §192)。
画面に `WARNING: gwflow: the restored state holds groundwater storage (max hg = … m) but fn_gwflow is not given; it stays
unchanged and is left out of the water balance` の行が出ることを `Run.sh` が確かめます。`Check_evapdry.py nogw` は、
evap.csv の全ての行で蒸発散が 0 であること、地下の貯留の分布(`Hg*.bil`)が再開の時刻 $`T_1`$ の `Hg0000.bil` と全て
バイト一致し、正の値を持つことを確かめます。

```math
\max_{t}\,\max\bigl(\lvert V_{\mathrm{ev,gw}}(t)\rvert,\ \lvert V_{\mathrm{ev}}(t)\rvert\bigr) = 0,
\qquad
h_g(t) = h_g(T_1)\ \ (\text{全てのセル・全ての出力時刻}),
\qquad
\max_{\mathrm{cells}} h_g(T_1) > 0
```

## 結果

![結果: 地下の貯留と解析解、解析解とのずれ、水の収支と台帳の相対残差、地表に残る雨の物質](figs/result.webp)

**図 2** (a) 地下の貯留 S_grnd(Log.txt、30 分ごと)。点は計算、破線は 1.5 時間の値 $`H_1`$ から始めた解析解、青の点線は
構成 a の $`h_{lim}`$(構成 b の 100 mm は図の外)、黄色の範囲は雨です。(b) 項目 2 の量。解析解とのずれを $`H_1`$ で割った値で、
灰色の帯が許容(1e−9 以下)、点線は Log の印字の最終桁(1e−14 m)を $`H_1`$ で割った値、▼はずれが 0 の行です。(c) 項目 3〜5 の
量。水の収支(30 時間)と水質の台帳(全行の最大)の相対残差と、地表に残る雨の物質(全行の最大)で、灰色の帯が許容(1e−6 以下)
です。

| 構成 | $`h_{lim}`$ | $`H_1`$ (m) | 30 時間の S_grnd (m) | 解析解 (m) | 項目 2 | 蒸発散の総量 (mm) | 項目 3 | 項目 4 | 項目 5 |
|---|---|---|---|---|---|---|---|---|---|
| a | 0.02 m | 0.048097110151 | 0.004714240310 | 0.004714240310 | 2.57e−13 | 45.980 | 6.11e−9 | 0 | 0 |
| b | 0.1 m | 0.049697000110 | 0.028104917789 | 0.028104917789 | 1.00e−13 | 22.590 | 1.56e−8 | — | — |
| c | なし | 0.047694444444 | 0 | 0 | 2.10e−13 | 50.694 | 0 | — | — |

項目 1: 構成 a の Log.txt と evap.csv は reference とバイト一致します。

項目 6: 構成 N2 は開始時に警告を出し(復元した地下の貯留の最大 0.048097 m)、evap.csv の蒸発散は全ての行で 0、Hg の分布は
1.5 時間・3 時間・終了の 3 枚がバイト一致します。蒸発散を地下の貯留から引くと、1.5 時間で 30 m³(3 mm)が台帳の外で消え、
Hg は全てのセルで 0.048097 m から 0.045097 m に下がります。項目 6 はこの誤りを見つけます。

- 3 構成とも、57 行のずれは最大 2.6e−13 で、絶対値では 1.2e−14 m 以下(Log の印字の最終桁)です。許容 1e−9 まで 3 桁以上の
  余裕があります。
- 構成 a は 15.55 時に $`h_{lim}`$ を下回り、そこから指数減衰に変わります。構成 c は 25.35 時に 0 になり、以後 0 のままです
  (負にならない)。
- 30 時間の蒸発散の総量は a 45.980 mm・b 22.590 mm・c 50.694 mm(雨の総量のすべて)で、抑制が強いほど地下に水が残ります。
- 雨の終わり(1 時間)の貯留は a 48.403 mm・b 49.502 mm・c 48.000 mm です。構成 c は $`P_{held} - Et`$ のとおり 50 − 2 = 48 mm、
  1.5 時間で 50.694 − 3 = 47.694 mm です。構成 b は 1〜1.5 時間に 0.195 mm 増えます。この 0.5 時間の雨は 61 分までの
  0.694 mm で、差し引きの蒸発散 0.694 − 0.195 = 0.499 mm は、$`K_s`$ ≈ 0.5 で抑えた $`E K_s \times 0.5`$ h ≈ 0.50 mm に合います。
- 地表の物質 mass_surface_g は全行で 0 で、雨の物質 506.94444 g はすべて地下にあります(to_gw_g = mass_gw_g = in_rain_g)。
  雨の物質を浸透の後に入れる順序では、各ステップの雨の物質が次のステップの浸透まで地表に残るので、雨の間は 1 ステップ分
  (50 mm/h の雨で 1.3888889 g。雨の物質の総量の 0.27 %)が地表にあり、雨の最後のステップの分は水のない地表に最後まで
  残ります。台帳は和で閉じるので項目 4 は通り、項目 5 が捉えます(developer.md §30.13)。
- 項目 3 は 30 時間の 1 時点の釣り合いで、雨の総量を水質の台帳から得ます。

## 限界

- 抑制は地下水の段だけに掛かります。樹冠・地表水・ため池の水面からの蒸発は抑えません(この検定では地表の水がない)。
- $`h_g`$ は層 1 全体の貯留で、鉛直の分布を持ちません。根の深さ・土の保水性・表層だけ湿った状態・裸地の蒸発と蒸散の違いは
  表せないので、$`h_{lim}`$ は乾季の流量の観測などで校正する値です([降雨・気象のモデルの解説](../../docs/users_guide/forcing_models.md) §3)。
- 一定の可能蒸発散(`f_evmodel = 1`)とバケツ型の地下だけを使います。ほかの可能蒸発散のモード、`evap_kc`、Green-Ampt・側方流の
  ある地下水、家屋の空隙率のセルは含みません。
- 時間刻みは 10 s だけです。時間刻みによらないことは式の上の性質で、別の刻みでは回していません。
- 雨の間の貯留は判定しません(構成 c の $`P_{held} - Et`$ との一致も判定に入らない)。
- 構成 b・c は reference と比べません。`Run_MPI.sh` は構成 a だけを回します。
- 項目 6 は地表が乾いた状態の層 1 の貯留だけを見ます。地下水のモデルの保存ファイル(層 2・管路・凍土)が残っている再開で
  止まることは、[test/frost](../frost/README.md) の判定 6 が凍土のファイルで確かめます。

## 実行

```
make
./Run.sh            # 逐次(5 本。経過時間で約 2 秒)
./Run_MPI.sh 2      # MPI(構成 a だけ。N ランク、既定 2)
python3 Fig.py      # 図 1・図 2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference と比べるのは構成 a の Log.txt・evap.csv です。合否は `Run.sh` が項目 1〜6 で判定します。`Run_MPI.sh N` は
構成 a だけを N ランク(既定 2)で回し、Log.txt・evap.csv を逐次の reference と同じ条件(ULP = 0)で比べて、項目 2〜5 を
判定します。Fig.py は `Run.sh` の結果を読み、解析解とずれは `Check_evapdry.py` の関数で計算します。
夜間の CI(`nightly.yml` の rest-ref)が、`Run.sh` と `Run_MPI.sh 2` を回します。

| ファイル | 内容 |
|---|---|
| `param.txt`・`param_b.txt`・`param_c.txt` | 構成 a・b・c(evap_hglim = 0.02 m・0.1 m・なし) |
| `param_nogw1.txt`・`param_nogw2.txt` | 構成 N1・N2(項目 6。N1 が 1.5 時間で `save_nogw/` に保存し、N2 が `fn_gwflow` なしで再開する) |
| `Run.sh`・`Run_MPI.sh` | 実行と判定(`Run.sh` は項目 1〜6、`Run_MPI.sh` は構成 a の項目 1〜5) |
| `Check_evapdry.py` | 項目 2〜6(`decay`・`evbal`・`ledger`・`surface`・`nogw`) |
| `Fig.py` | 図 1・図 2 |
| `reference/` | 構成 a の Log.txt・evap.csv の基準 |
| `result/`・`result_b/`・`result_c/` | Log.txt・evap.csv・wq.csv と H・C の分布(bil) |
| `result_nogw1/`・`result_nogw2/`・`save_nogw/` | 構成 N1・N2 の結果(N2 は Hg の分布を含む)と保存の状態 |
| `Screen.log`・`Screen_b.log`・`Screen_c.log`・`Screen_nogw1.log`・`Screen_nogw2.log` | 画面の記録 |

## 関連文書

- [降雨・気象](../../docs/users_guide/forcing.md#蒸発散list_evap) — 蒸発散の設定と `evap_hglim`
- [降雨・気象のモデルの解説](../../docs/users_guide/forcing_models.md) — 可能蒸発散と土の乾き具合による抑制の式(§3)
- developer.md §27(蒸発散)・§27.2(抑制の設計とこの検定)・§30.13(雨の物質を浸透より前に入れる順序)・§82.2(降雨の強度の保ち方)
- 関連する検定: [test/icevap](../icevap/README.md)(一定蒸発散の既定値)、[test/gwdefault](../gwdefault/README.md)(バケツ型の既定値)

## 参考文献

[^allen98]: Allen, R. G., Pereira, L. S., Raes, D. and Smith, M. (1998): Crop Evapotranspiration: Guidelines for Computing Crop Water Requirements. *FAO Irrigation and Drainage Paper*, 56.
[^bergstrom95]: Bergström, S. (1995): The HBV model. In: Singh, V. P. (ed.), *Computer Models of Watershed Hydrology*, Water Resources Publications, 443–476.
