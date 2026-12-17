# test/bmi_dam — ダムの量の BMI での公開と、外部運転(f_dam_mode = 6)の目標放流量の set

[English](en/README.md)

BMI では、ダム(`&list_struct_dam`)の貯水位・貯水量・流入・放流・スピルを get でき、外部運転(`f_dam_mode = 6`)と宣言した
ダムには目標放流量を set できます([bmi/README.md「ダム(貯水池)の量と外部運転」](../../bmi/README.md#ダム貯水池の量と外部運転)、
[構造物の章の「外部運転(モード 6)」](../../docs/users_guide/structure.md#外部運転モード-6))。このケースは 4 基のダムで次のことを
確かめます。変数表とダムの点の格子。外から同じ放流量を与えたダムの CSV が、運転則で放流するダムと全行一致すること。見本の
制御器で運転できること。外部運転でないダムへの set が無視されること。閉じた系で水の量が保存されること。

今回のランでは Run.sh の工程がすべて通ります(bmi-tester は入っていないので飛ばしました)。BMI で段状の放流量を与えた
ダム 2 の CSV はダム 1 と 121 行すべて一致します。見本の制御器(目標の変化の上限 4e-4 m³/s/s)で運転したダム 3 の水位は、
104 m から最大 0.0508 m 離れます(許容 0.10 m)。閉じた系の水量のずれは 1.6e-13 m です。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 4 つの捕捉セルと池、共通の HV、Run.sh の順、流入と運転則の放流](figs/setup.webp)

**図 1** (a) 平面。i = 2 の列に孤立した捕捉セル(ダムの貯水池)が 4 つあり、内部ソースで同じ流入を受けます。放流は破線の
矢印のとおり、池の中の放流セルへ出ます。池は四周が壁の閉じた領域です。(b) 4 基に共通の HV(水位と貯水量の折れ線)と初期の
貯水位。(c) Run.sh の工程の順と、ランごとにダムへ set するもの、結果の置き場所。(d) 流入(4 基とも同じ)と、運転則の放流
(ダム 1 の放流量の時系列、ダム 4 の一定量)。

| 項目 | 値 |
|---|---|
| 領域・格子 | 24 × 10 セル、Δx = Δy = 10 m、ENC 格子。平坦(z = 0)、粗度係数 0.03 |
| 捕捉セル | i = 2 の列の j = 2、4、6、8(j は北から数える)の 1 セルずつ。周りの 8 近傍は領域外(マスク 0)で、流れのやり取りをしない |
| 池 | i = 5〜24 の 20 × 10 セル、四周は壁。放流セルは i = 10 の、各ダムと同じ行 |
| 流入 | 4 つの捕捉セルに同じ内部ソース: 0.2 m³/s から 60 分に 1.7 m³/s、120 分に 0.2 m³/s へ戻る三角形 |
| HV | 4 基とも (100 m, 0)、(105 m, 2.0e4 m³)、(112 m, 6.0e4 m³) の折れ線。最低水位 100 m、サーチャージ 112 m |
| 初期 | 池は水なし。貯水位はダム 1〜3 が 104 m(V = 16000 m³)、ダム 4 が 103 m(V = 12000 m³) |
| 計算時間 | Δt = 1 s、7200 s(2 時間) |
| 出力 | ダムの CSV(結果のフォルダの dams/dam000k.csv)は 60 s ごと、Log.txt は 600 s ごと(f_disp_debug = 1 で S を全桁)。結果のフォルダは工程ごとに分ける(下の表) |

| ダム | 運転 | 判定 |
|---|---|---|
| 1 | 放流量の時系列(`f_dam_mode = 4`。0.3 m³/s、20 分から 0.6 m³/s、60 分から 0.4 m³/s の段) | ダム 2 の比べる相手。set した 999 は無視される(D) |
| 2 | 外部運転(`f_dam_mode = 6`、`dam_q0 = 0.3`) | test_dam.py が毎歩ダム 1 と同じ放流量を set し、CSV がダム 1 と全行一致(B) |
| 3 | 外部運転(`f_dam_mode = 6`、`dam_q0 = 0.2`) | 見本の制御器で運転し、目標の変化・上限・水位・放流 = 目標(C) |
| 4 | 一定量放流方式(`f_dam_mode = 1`、`dam_q0 = 0.5`、制限水位 `dam_hlim = 103`) | set した 999 は無視される(D) |

| 工程 | ダムへの set | 残るもの |
|---|---|---|
| 1. `test_dam.py` | ダム 2 にダム 1 と同じ段状の放流量、ダム 3 に見本の制御器の目標(τ = 1800 s、上限 2 m³/s、変化の上限 4e-4 m³/s/s)、ダム 1・4 に 999 | `result/`(判定 A〜E のラン)、`Screen_test.log`(画面の判定)。F の `wrk_param_rule.txt` と `result_rule/` |
| 2. `dam_control.py wrk_param_control.txt --csv wrk_dam_control.csv` | 全ダムに見本の制御器の目標(τ = 1800 s、上限 2 m³/s、変化の上限 1e-3 m³/s/s。効くのはダム 2・3) | `result_control/`、`wrk_dam_control.csv`(1 s ごと)、`Screen_control.log` |
| 3. 静的ドライバ `test_encflow_bmi wrk_param_driver.txt` | 毎歩、全ダムに max(0, Qin + (V − V0)/1800 s)(効くのはダム 2・3) | `result_driver/`、`Screen_driver.log` |
| 4. `encflow`(BMI なし) | — | `Screen_bad.log`、`wrk_param_bad.txt`(2 通り目の設定) |
| 5. bmi-tester(入っていれば) | — | — |

工程 2・3 の `wrk_param_control.txt`・`wrk_param_driver.txt` は、param.txt の `dir_result` だけを `result_control`・
`result_driver` に変えた設定で、Run.sh が作ります。どの工程も test_dam.py の `result/` を上書きしません。

## 理論

**目標放流量の扱い。** 目標放流量は外部運転のダムにだけ効き、次の set まで続きます。set した値は次の update のステップから
放流に効き、最初の set までは `dam_q0` を放流します。set する配列はダム全部の長さで、外部運転でないダムの要素は無視されます
(そのダムは自分の運転則で放流します)。get は、外部運転のダムでは今の目標を、ほかのダムでは直前のステップの運転則の放流を
返します。実際の放流は、そのステップの貯水量のうち死水(最低水位より下)より上の分までで、サーチャージを超える分は強制
スピルになります。負の目標はエラーで、目標は変わりません([bmi/README.md](../../bmi/README.md#ダム貯水池の量と外部運転))。

**外部運転の等価性。** ダム 1 は放流量の時系列を自分で放流し、ダム 2 には test_dam.py が各 update の前に同じ時系列の値を
set します(そのステップの終わりの時刻の値。段の時刻ちょうどは後の値で、モデルの時系列の読み方に合わせてあります)。
2 つの貯水池は同じ流入と同じ HV を持ち、捕捉セルは孤立していて池の水が戻らないので、放流が同じなら CSV の全行が一致する
はずです。

**見本の制御器。** bmi/python/dam_control.py の `LevelController` は、貯水量を目標 $`V_0`$(初期の貯水量)へ戻す放流を求め、
上限と、前の歩の目標からの変化の上限(履歴)を掛けます。

```math
q^{*} = Q_{\mathrm{in}} + \frac{V - V_0}{\tau},\qquad
\tilde q = \min\left(\max(q^{*},\ 0),\ q_{\max}\right),\qquad
q^{n} = \max\left(0,\ \min\left(\max(\tilde q,\ q^{n-1} - r\,\Delta t),\ q^{n-1} + r\,\Delta t\right)\right)
```

$`Q_{\mathrm{in}}`$ と $`V`$ は get した値(最後に終わったステップの量)です。この式は見本として置いたもので、文献の操作規則では
ありません(ENCflow 独自。developer.md §133.3)。流入は 60 分で 1.5 m³/s 増えるので、増え方は 1.5/3600 = 4.17e-4 m³/s/s です。
貯水量を保つには目標がこの速さで流入に追いつく必要があり、判定 C の上限 $`r`$ = 4e-4 m³/s/s はこれより小さいので、洪水の
間は上限が効き続けます(履歴を使う規則が働く)。dam_control.py のコマンドの既定 $`r`$ = 1e-3 m³/s/s では目標が流入に
追いつき、上限が効くのは初めの数十歩だけです。静的ドライバは上限なしの $`\max(0, q^{*})`$ を毎歩 set します。

**閉じた系の水量。** Log.txt の S は有効な 204 セルの平均水深で、貯水池の貯水量(捕捉セルの貯留)も h とは別に足されます。
池は閉じていて、水は内部ソースからだけ入るので

```math
S(t)\,A = V_{\mathrm{tot}}(0) + \sum_{k=1}^{t/\Delta t} 4\,Q_{\mathrm{src}}(k\,\Delta t)\,\Delta t,\qquad
A = 204 \times 100\ \mathrm{m^2},\qquad V_{\mathrm{tot}}(0) = 3 \times 16000 + 12000 = 60000\ \mathrm{m^3}
```

です($`Q_{\mathrm{src}}`$ は内部ソースの折れ線で、各ステップの終わりの時刻 $`k\,\Delta t`$ の値を足します)。外から与えた
放流で水が増えたり減ったりしないことを、この式で確かめます。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`V`$、$`V_0`$ | 貯水量、初期の貯水量(制御の目標) | m³ |
| $`H`$ | 貯水位(HV の折れ線で $`V`$ から) | m |
| $`Q_{\mathrm{in}}`$ | 流入(捕捉セルが吸収した量。最後に終わったステップの平均) | m³/s |
| $`Q_{\mathrm{src}}`$ | 内部ソースの流量 | m³/s |
| $`q^{n}`$、$`q^{*}`$ | 目標放流量、上限を掛ける前の目標 | m³/s |
| $`\tau`$ | 制御の時定数 1800 s | s |
| $`q_{\max}`$ | 目標の上限 2 m³/s | m³/s |
| $`r`$ | 目標の変化の上限(判定 C で 4e-4、コマンドで 1e-3) | m³/s/s |
| $`\Delta t`$ | 時間刻み 1 s | s |
| $`S`$、$`A`$ | Log.txt の保存量の列(平均水深)、有効セルの面積の和 | m、m² |

## 判定

Run.sh は、逐次のビルドであることを `../Scripts/Check_mode.sh serial` で確かめ(`encflow` へのリンクも作る)、
`make -s -C ../../bmi` で共有ライブラリと静的ドライバを作ってから、次の順に回します。どれかが外れると FAIL で止まります。
reference との比較(Compare_ref.sh)はありません。

1. `python3 ../../bmi/python/test_dam.py` が下の A〜F をすべて満たす(画面は Screen_test.log に残す)。
2. `dam_control.py wrk_param_control.txt --csv wrk_dam_control.csv` が終わり、画面の「dam 2: final level」「dam 3: final
   level」の 2 行の水位(小数 4 桁)が $`\lvert H - 104\rvert \le 0.10`$ m。
3. 静的ドライバ `../../bmi/test_encflow_bmi wrk_param_driver.txt` が終了コード 0 で終わる(下の「静的ドライバ」)。
4. `encflow` が、ダム 2 に `dam_tadashigaki(2) = 110.0` を足した設定と、`dam_q0(3) = -0.1` にした設定で、どちらも起動時に
   0 でない終了コードで止まり、画面にそれぞれ「dam_tadashigaki of dam 2 does not apply to f_dam_mode=6」と「dam_q0 of dam 3
   (mode 6: the release until a target is set from outside) must be >= 0」が出る。
5. bmi-tester が入っていれば `../../bmi/python/check_bmi.sh param.txt data_bmi_dam/mask.txt data_bmi_dam/z.txt` が通る。
   入っていなければ飛ばし、合否に入れない。

**A(initialize の直後)。** 出力の表にダムの量 5 つ(水位・貯水量・流入・放流・スピル)と目標放流量があり、入力の表には
目標放流量だけがある(5 つの量はない)。ダムの点の格子は "unstructured" で、ダムの数 = 4、5 つの量がこの格子に載る。節点の
座標が捕捉セルの中心 (15, 85)、(15, 65)、(15, 45)、(15, 25) m に、初期の水位が [104, 104, 104, 103] m に、目標が
[0, 0.3, 0.2, 0] m³/s(外部運転でないダムは運転則の放流 0)に合い、流入がすべて 0 ちょうど。合うかどうかは numpy の allclose
(rtol = 0)で $`\lvert a - b\rvert \le a_{\mathrm{tol}}`$ を見ます(座標は $`a_{\mathrm{tol}}`$ = 1e-9、水位と目標は 1e-12)。
負の目標 [0, −0.1, 0.2, 0] の set は BmiError、長さ 2 の配列の set は BmiError か ValueError で、拒否の後も目標は変わらない
(同じ allclose)。

**B(外部運転の等価性)。** 各 update の前に [999, $`Q_1(t + \Delta t)`$, $`q_3`$, 999] を set して 2 時間回し($`Q_1`$ は
ダム 1 の段状の放流量、$`q_3`$ は C の制御器の目標)、dam0001.csv と dam0002.csv の形とすべての値が等しい。

**C(見本の制御器。ダム 3)。** $`\tau`$ = 1800 s、$`q_{\max}`$ = 2 m³/s、$`r`$ = 4e-4 m³/s/s、$`q^{0}`$ = 0.2 m³/s で、
7200 歩の目標 $`q^{n}`$($`n`$ = 1〜7200)について

```math
\Delta q^{n} = \lvert q^{n} - q^{n-1}\rvert,\qquad
\max_n \Delta q^{n} \le r\,\Delta t + 10^{-12},\qquad
\max_n q^{n} \le q_{\max} + 10^{-12},\qquad
\#\left\{ n : \lvert \Delta q^{n} - r\,\Delta t\rvert \le 10^{-8} + 10^{-5}\,r\,\Delta t \right\} \ge 3600
```

(最後の条件は numpy の isclose の既定の許容で、3600 は歩数の半分)。dam0003.csv の t > 0 の行(60 s ごと)で
$`\max\lvert H_3 - 104\rvert \le 0.10`$ m、同じ 120 の時刻で、get した放流と目標の差が
$`\lvert Q_{\mathrm{out},3} - q\rvert \le 10^{-9}`$ m³/s。

**D(外部運転でないダム)。** CSV の t > 0 の行で、ダム 1 の放流の最大が 0.6 + 1.5e-4 m³/s 以下、ダム 4 の放流の最大が
0.5 + 1.5e-4 m³/s 以下(set した 999 が効いていない)。

**E(get と CSV、水量の保存)。** 60 s ごとの 120 の時刻で、4 基の水位・流入・放流・スピルの get と CSV の差の最大が
1.5e-4 以下、貯水量は $`\lvert V_{\mathrm{get}} - V_{\mathrm{CSV}}\rvert \le 10^{-6}\max(1, \lvert V_{\mathrm{CSV}}\rvert)`$。
Log.txt の行(600 s ごと。t = 0 を含む)で

```math
\max_t \left\lvert S(t) - \frac{V_{\mathrm{tot}}(0) + \sum_{k=1}^{t/\Delta t} 4\,Q_{\mathrm{src}}(k\,\Delta t)\,\Delta t}{A}\right\rvert \le 10^{-9}\ \mathrm{m}
```

**F(再 initialize)。** ダム 2・3 をモード 1 にした設定(wrk_param_rule.txt)を同じプロセスで開くと、目標放流量は `has` が偽で
入力の表になく、5 つの量は残ってダムの数は 4、目標の set は BmiError。

**静的ドライバ(Fortran の test_bmi.f90)。** 出力の各変数の単位と格子の問い合わせ、格子 0 の大きさ = 形の積、h の
nbytes = 8 × 大きさ、時間の情報の問い合わせが成功する。ダムの点の格子(格子 1)では、節点の数 = 大きさ、辺と面が 0、節点の
座標の get が成功し、5 つの量の nbytes = 8 × 4 で get が成功する。誤用 11 件(ダムの格子の形の問い合わせ、ない格子の問い合わせ
2 件、負の目標の set、ない名前の get と set、大きさ違いの get と h・pre の set、過去への update_until、終了後の update)が
BMI_FAILURE を返す。毎歩の前に、目標の配列(全ダム。外部運転でないダムの要素は無視される)に
$`\max(0, Q_{\mathrm{in}} + (V - V_0)/1800)`$ を set して最後まで進み、最後に
$`\max\lvert u_x\rvert \le (1 + 10^{-12})\max V_{\mathrm{flow}}`$($`V_{\mathrm{flow}}`$ は流速の大きさ)。

## 結果

![結果: test_dam.py のランの流入・放流・貯水位、コマンドのランの流入と放流、ダム 2・3 の水位の 104 m からのずれ](figs/result.webp)

**図 2** (a) test_dam.py のラン(工程 1。result/dams/ の 60 s ごとの CSV)の流入と放流。ダム 2(破線)はダム 1 と同じ値で
(判定 B)、ダム 3 は見本の制御器の目標どおりに放流し、変化の上限のために流入に遅れます(判定 C)。999 を set したダム 1・4 は
運転則のまま放流します(判定 D)。(b) 同じランの貯水位。灰色の帯は判定 C の許容 104 m ± 0.10 m(ダム 3)で、点がダム 3 の
最大のずれです。(c) dam_control.py のコマンドのラン(工程 2。1 s ごと)の流入と放流。点線はダム 1・4 へ送った目標で、無視
されます。ダム 2・3 の放流は目標どおりで、流入にほぼ重なります。(d) ダム 2・3 の水位の 104 m からのずれ (mm)。線はコマンドの
ラン、× は静的ドライバのラン(工程 3。result_driver/dams/。ダム 2 と 3 は同じ値。CSV の貯水量から HV の 100〜105 m の区間で
換算)です。下の表の工程 1 の値は Screen_test.log から写します。

| 判定 | 量 | 今回の値 | 許容 |
|---|---|---|---|
| A | 変数表・ダムの点の格子・初期値・拒否 | 通過(格子は unstructured で節点 4。座標・初期値の差は 0) | 座標 1e-9、水位・目標 1e-12 |
| B | dam0001.csv と dam0002.csv | 121 行すべて一致 | 全行一致 |
| C | 目標の変化が上限に当たった歩 | 7199 / 7200 | 3600 以上 |
| C | ダム 3 の水位の 104 m からのずれの最大 | 0.0508 m | 0.10 m |
| C | 目標の変化・目標の最大・放流 − 目標 | 通過 | 4e-4 m³/s + 1e-12、2 m³/s + 1e-12、1e-9 m³/s |
| D | ダム 1・4 の放流の最大 | 通過(ダム 1 は 0.6 以下、ダム 4 は 0.5 以下) | 0.6 + 1.5e-4、0.5 + 1.5e-4 m³/s |
| E | get と CSV の差の最大(水位・流量) | 5.0e-5 | 1.5e-4 |
| E | 閉じた系の水量のずれ(Log の S) | 1.6e-13 m | 1e-9 m |
| F | 外部運転のダムのない設定での再 initialize | 通過 | — |
| 工程 2 | ダム 2・3 の最終水位(コマンドのラン) | 103.9998 m、103.9999 m | 104 ± 0.10 m |
| 工程 3 | 静的ドライバ | 入力 5・出力 18、格子 2(ダムの格子は節点 4)、all checks passed | 終了コード 0 |
| 工程 4 | 合わない設定 2 通り | どちらも決まった文言で停止 | 停止と文言 |
| 工程 5 | bmi-tester | 入っていないので飛ばした | 入っていれば合格 |

- 判定 C の上限 4e-4 m³/s/s は流入の増え方 4.17e-4 m³/s/s より小さく、目標は流入に追いつけません。上限に当たった歩は
  7200 歩のうち 7199 歩で、水位のずれの最大 0.0508 m は許容 0.10 m のほぼ半分です。
- コマンドのラン(上限 1e-3 m³/s/s)では、上限に当たるのはダム 2 が初めの 72 歩、ダム 3 が初めの 5 歩だけで、その後の目標の
  変化は 1 歩に 4.16e-4〜5.6e-4 m³/s(中央値 4.17e-4)と流入の増え方にそろいます。ダム 2 は初めの目標 0.3 m³/s が流入
  (初めの歩は 0、次から約 0.2 m³/s)より大きいので、水位が 69 s までに 0.93 mm 下がり、時定数 1800 s でゆっくり戻ります
  (600 s より後は −0.64〜+0.03 mm)。ダム 3 は −0.14〜+0.16 mm です。最終は −0.16 mm と −0.14 mm で、許容 ±100 mm に対して
  余裕が大きく、この工程の判定は制御器の誤りを細かくは見分けません(値は wrk_dam_control.csv から数えたもの。Run.sh に入れて
  いない計算)。
- 静的ドライバのランでは、ダム 2 と 3 の CSV が全行同じです(初めの歩から同じ目標を set するので `dam_q0` が効かない)。水位の
  ずれは貯水量からの換算で −0.14〜+0.17 mm です(result_driver/dams/ の CSV から。Run.sh に入れていない計算)。
- ダム 1・4 は送った目標を無視します。コマンドのランでは、ダム 1・4 への目標が上限の 2 m³/s まで上がりますが、放流はダム 1 が
  0.3〜0.6 m³/s、ダム 4 が 0〜0.5 m³/s のままです。ダム 1 の水位は初めに 103.9969 m まで下がった後、最大 104.9119 m
  (最終 104.8999 m)まで、ダム 4 は 103 m から最大 103.864 m(最終 103.837 m)まで上がります。ダム 1・4 の CSV は 3 つの
  ランで全行同じで、コマンドのランの 1 s ごとの水位とも 5e-5 m(CSV の小数 4 桁の丸め)以内で同じです(result*/dams/ と
  wrk_dam_control.csv から読んだ値。Run.sh に入れていない計算)。
- 静的ドライバのランの Log.txt(result_driver/)でも、閉じた系の水量のずれは 1.3e-13 m です(E と同じ式で計算した値。
  Run.sh に入れていない計算)。S は 2.94117647058824 m から 4.28235294117660 m に増えます。
- A の座標・初期の水位・目標は、期待値と差 0 で一致します(Screen_test.log の max |d|)。B は CSV の印字の桁(水位・流量は
  小数 4 桁、貯水量は有効 8 桁)で比べます。C の水位と「放流 = 目標」は 60 s ごとの 120 の時刻でだけ調べます。E の get と CSV
  の差 5.0e-5 は CSV の小数 4 桁の丸めの幅です。
- 3 つのランの貯水位は 103〜104.92 m で、サーチャージ(112 m)にも死水(100 m 以下)にも届きません。目標より少ない放流や
  強制スピルになる場合は通りません(3 つのランの CSV のスピルはすべて 0。ファイルから読んだ値で、Run.sh に入れていない
  計算)。
- 今回の環境には bmi-tester が入っておらず、適合性の試験は飛ばしました。

## 限界

- 外部運転のダムが死水やサーチャージに当たる場合(実際の放流が目標より小さい・強制スピル)は確かめません。
- 外から運転できるのはルート格子のダムだけで、ネストの子格子のダムは公開しません。追加の放流工(`dam_lake`)のモード 6 も
  このケースでは確かめません。
- 目標放流量は保存されないので、再開をまたぐ運転は呼び出し側が目標と制御器の状態を保存して set し直します。このケースは
  再開を確かめません。
- 呼び出し側が判断に使えるのは、最後に終わったステップのダムの量だけです。内部ソースで捕捉セルに入れた水が流入に入るのは
  1 歩遅れです(コマンドのランでは初めの歩の流入が 0。捕捉帯への直接降雨も同じ。developer.md §133.5)。
- 見本の制御器は実際のダムの操作規則ではありません。外から与えた放流の決め方は ENCflow の出力に残らないので、規則の
  プログラムは結果と一緒に保存してください。
- 逐次だけです(Python が読む共有ライブラリは逐次版だけ)。MPI は下の「実行」の手順で手で確かめます。
- 運転則(モード 1〜5)そのものの検定は [test/damops](../damops/README.md) が受け持ちます。

## 実行

```
make                # encflow へのリンクを作る(Run.sh の Check_mode.sh も作る)
./Run.sh            # 逐次のみ。bmi/ のビルド、test_dam.py、dam_control.py、静的ドライバ、停止の検査、(入っていれば)bmi-tester。約 1 分以下
python3 Fig.py      # 図 1・2 を figs/ に描く(英語は python3 Fig.py en で en/figs/ に)
```

bmi-tester を回すには `pip install bmi-tester bmipy 'pytest<8' 'gimli.units==0.3.*'` で入れます。reference との比較はなく、
合否は test_dam.py の判定、Run.sh の水位の検査、静的ドライバと停止の検査の終了コードが決めます。毎 push の CI(ci.yml)では
回さず、夜間の CI(nightly.yml の bmi ジョブ)が bmi-tester を入れてから `./Run.sh` を回します。入力データ data_bmi_dam/ は
`python3 make_data.py` で作り直せます。

Run_MPI.sh はありません。MPI は手で確かめます: `./Run.sh` の後、`cd bmi && make clean && make MODE=mpi` でビルドし、この
ディレクトリで結果のフォルダだけを変えた設定で回して、result_mpi/dams/*.csv と result_mpi/Log.txt が、Run.sh の逐次の静的
ドライバの結果(result_driver/)と一致することを見ます。

```
sed "s/dir_result = 'result'/dir_result = 'result_mpi'/" param.txt > wrk_param_mpi.txt
mpirun -np N ../../bmi/test_encflow_bmi_mpi wrk_param_mpi.txt
```

| ファイル | 内容 |
|---|---|
| `Run.sh` | ビルド・試験・停止の検査の一括実行 |
| `param.txt` | 4 基のダムの設定 |
| `make_data.py`、`data_bmi_dam/` | マスクと地形を作るスクリプトとその出力 |
| `Fig.py` | 図 1・2 |
| `result/`、`Screen_test.log` | test_dam.py のラン(判定 A〜E)の結果と画面出力(判定の行)。ダムの CSV は `result/dams/` |
| `wrk_param_control.txt`、`result_control/` | コマンドのランの設定(param.txt の `dir_result` だけを変えたもの)と結果 |
| `wrk_dam_control.csv`、`Screen_control.log` | コマンドのランの 1 s ごとの水位・流入・放流・目標と、最終水位の表示 |
| `wrk_param_driver.txt`、`result_driver/`、`Screen_driver.log` | 静的ドライバのランの設定と結果、画面出力(変数表・格子情報・判定) |
| `wrk_param_rule.txt`、`result_rule/` | F の設定(ダム 2・3 をモード 1)と、その initialize の出力 |
| `wrk_param_bad.txt`、`Screen_bad.log` | 停止の検査の設定(2 通り目)と画面出力 |
| `../../bmi/python/test_dam.py` | 判定の本体(A〜F) |
| `../../bmi/python/dam_control.py` | 見本の制御器(コマンドとしても使う) |
| `../../bmi/test_bmi.f90` | 静的ドライバ `test_encflow_bmi` |
| `../../bmi/python/check_bmi.sh` | bmi-tester の実行 |

## 関連文書

- [bmi/README.md](../../bmi/README.md#ダム貯水池の量と外部運転) の「ダム(貯水池)の量と外部運転」
- [構造物](../../docs/users_guide/structure.md#ダム湖沼list_struct_dam)の「ダム・湖沼」(運転モード、[外部運転(モード 6)](../../docs/users_guide/structure.md#外部運転モード-6))
- developer.md §133(ダムの量の BMI 公開と外部運転)、§132(ダムの運転則の拡張)
- [test/damops](../damops/README.md)(運転則)、[test/bmi_vars](../bmi_vars/README.md)(機能依存の変数)、[test/bmi_nest](../bmi_nest/README.md)(ネスト系の格子)
