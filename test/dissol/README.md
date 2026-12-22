# test/dissol — 石灰岩の溶食(f_dissol)の解析解との比較とリスタート往復

[English](en/README.md)

地形変化モジュールの石灰岩の溶食(`&list_geomorph` の `f_dissol = 1`)で、岩に入る水の量に比例して地盤高が下がることを、
水の量が解析的に決まる 10 構成(A〜J)の終了時の地盤高で確かめる検定です。溶食はセルごとの線形の更新なので、構成 E を除いて
単精度の出力の丸めの水準で解析値に一致します(相対誤差 5.5e-8 以下。許容 1e-6、構成 I・J は 1e-3)。E は計算中に湛水の深さが
変わる分だけ岩壁への配分がずれ、相対誤差 1.2e-6 です(許容 1e-4)。モデルは
[土砂・地形変化](../../docs/users_guide/geomorph.md#石灰岩の溶食f_dissol)の章と
[土砂輸送の解説](../../docs/users_guide/sediment.md#石灰岩の溶食f_dissol)にあります。

あわせて、地形更新の間隔の途中で保存したリスタートの継続が通し計算とバイト一致すること(A・F)、構成 A の画面の記録
`Log.txt` が reference と一致すること、水量を書くものがない設定が開始時に止まることを確かめます。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: B の可溶率と吸込穴、D・E の窪みと岩壁、構成の一覧](figs/setup.webp)

**図 1** 配置。(a) 構成 B の平面。全セルに管路連続体層の吸込穴(点)があり、中央の 5 × 5 セルだけが可溶です(`sol.txt`)。
(b) 構成 D・E の窪みの周り。中央の 3 × 3 セルが深さ 1 m の窪み(`zpit.txt`)で、囲む 16 セル(濃い色)が岩壁です。数字は角の
窪みセルから見た壁の接触幅 $`L_k/\Delta x`$ です。(c) 中央の行の断面。窪みのセルの溶かす量 W のうち p を岩壁へ、1 − p を床へ
配ります。(d) 構成の一覧。水量の括弧の数字は `dissol_src` です。

| 項目 | 値 |
|---|---|
| 領域・格子 | 21 × 21 セル(Δx = 2 m、42 m 四方)。四周は不透過の壁(既定) |
| 地形 | 平坦な z = 0 m。D・E だけ中央の 3 × 3 セルが z = −1 m の窪み(`zpit.txt`) |
| 水 | A・B・G・H: 一様な湛水 0.1 m。C・F・I・J: 乾いた地表に一様な雨 30 mm/h。D: 窪みだけに水位 −0.5 m の湛水(深さ 0.5 m、`f_htype = 2`)。E: D の湛水に一様な雨 0.36 mm/h |
| 地下水 | A・D・G・H: バケツ浸透 36 mm/h(容量 0.05 m。D は 10 m)。F: バケツ浸透 10 mm/h(容量 10 m)。B: 管路連続体層(全セルに枡の密度 0.01 の吸込穴。[test/conduit](../conduit/README.md) の構成 A と同じ)。I: Green-Ampt 浸透 36 mm/h と管路連続体層(土層 → 管路の交換 20 mm/h)。J: Green-Ampt 浸透 20 mm/h(雨の残りの 10 mm/h は湛水)と管路連続体層(交換 10 mm/h)。C・E: なし |
| 溶食 | $`c_{\rm eq}`$ = 100 mg/L、$`\rho_{\rm r}`$ = 2500 kg/m³ で $`k_d`$ = 4e-5。可溶率は 1(B は `sol.txt` の 0 と 1、H は `sol2.txt` の 2)。残渣率は A が 0.25(土層厚 1 m に積もる)、ほかは 0。F は土層厚 1e-3 m の裸岩、J は土層厚 0.5 m と `dissol_sdsurf` = 1 m で裸岩の割合 0.5 |
| 時間 | A・B・D・E・G・H: Δt = 0.05 s で 100 s(B は 150 s)。C・F・I・J: Δt = 1 s で 3600 s。地形の更新の間隔と morfac は下の表 |
| 出力 | 終了時の地盤高 `Z9998.bil`(単精度。A は土層厚 `Sd9998.bil`、B は管路の貯留 `Hgc0003.bil` も)。A は 10 s ごとの `Log.txt` |

| 構成 | ファイル | 水量の源(`dissol_src`) | morfac | 更新の間隔 | 解析値 | 判定の項目 |
|---|---|---|---|---|---|---|
| A | `param.txt` | 浸透(1)。I = 36 mm/h × 100 s = 1e-3 m | 1e4 | 5 s | Δz = −3e-4 m、$`\Delta s_d`$ = +1e-4 m | 1・3 |
| B | `param_sink.txt` | 吸込穴への流入 × `dissol_fsink` 0.5(`dissol_sink = 1`)。浸透はない | 1e4 | 150 s(終了時に 1 回) | 中央 5 × 5 は Δz = −0.2 hgc、外側は 0 | 1 |
| C | `param_rain.txt` | 地上降雨(2)。P = 30 mm/h × 1 h = 0.03 m | 1e3 | 60 s | Δz = −1.2e-3 m | 1 |
| D | `param_lat.txt` | 浸透(1)。窪みの 9 セルだけ I = 1e-3 m。岩壁へ p = 0.4 | 1e4 | 5 s | W = 4e-4 m を床と岩壁に配分 | 1 |
| E | `param_lata.txt` | 地上降雨(2)。全セル P = 1e-5 m。岩壁へ p = $`p_w`$(`dissol_lat = −1`) | 1e6 | 5 s | 全セル W = 4e-4 m、窪みは床と岩壁に配分 | 1 |
| F | `param_surf.txt` | 浸透 + 裸岩の流出(3)。I = 0.01 m、P = 0.03 m | 1e3 | 60 s | Δz = −6.376e-4 m | 1 |
| G | `param_clip.txt` | A と同じ浸透(残渣なし)に `dissol_dzmax` = 1e-5 m | 1e4 | 5 s | Δz = −20 × 1e-5 = −2e-4 m | 1 |
| H | `param_map2.txt` | A と同じ浸透(残渣なし)に可溶率 2(`sol2.txt`) | 1e4 | 5 s | Δz = −8e-4 m | 1 |
| I | `param_rech.txt` | 岩への涵養(4)。R = 20 mm/h × 1 h = 0.02 m | 1e3 | 60 s | Δz = −8e-4 m | 1 |
| J | `param_rechsurf.txt` | 岩への涵養 + 裸岩の流出(5)。R = 0.01 m、I = 0.02 m、P = 0.03 m | 1e3 | 60 s | Δz = −4.6e-4 m | 1 |
| A の往復 | `param_rt1.txt` → `param_rt2.txt` | A を 52 s(更新の間隔の途中)で保存し、復元して 100 s まで継続 | 1e4 | 5 s | 通し計算とバイト一致 | 2 |
| F の往復 | `param_surf_rt1.txt` → `param_surf_rt2.txt` | F を 1830 s(更新の間隔の途中)で保存し、復元して 3600 s まで継続 | 1e3 | 60 s | 通し計算とバイト一致 | 2 |

$`k_d`$ = 4e-5 は `param*.txt`(`dissol_ceq`・`dissol_rho`)と `Check_analytic.py`(`KD`)の両方に書いてあり、ほかの値(水量・morfac・
窪みの形)も対になっています。変えるときは同時に変えてください。判定は bil を読むので `f_output_mode = 3` が要ります。

## 理論

**溶ける厚さ。** 石灰岩は岩に入る水の量に比例して溶け、地盤高 z が下がります。土砂は出しません[^white84][^gabrovsek09]。

```math
\frac{dz}{dt} = -\,k_d\, f_{\rm sol}\,(q_{\rm r} + f_{\rm sink}\, q_{\rm sink}),
\qquad k_d = \frac{c_{\rm eq}}{\rho_{\rm r}}
```

1 回の地形更新は、更新の間隔に積算した水量 F に morfac を掛けた厚さ w を溶かし、そのうち残渣率 $`f_{\rm res}`$ の分を土層に残します。

```math
w = k_d\, f_{\rm sol}\, F\,\mathrm{morfac},
\qquad
z \leftarrow z - (1 - f_{\rm res})\,w,
\qquad
s_d \leftarrow s_d + f_{\rm res}\,w
```

w は F に比例するので、更新を何回に分けても、終了時の変化は計算全体の水量 $`F_{\rm tot}`$ だけで決まります。これが判定の解析値です。

```math
\Delta z = -(1 - f_{\rm res})\,k_d\, f_{\rm sol}\, F_{\rm tot}\,\mathrm{morfac},
\qquad
\Delta s_d = f_{\rm res}\,k_d\, f_{\rm sol}\, F_{\rm tot}\,\mathrm{morfac}
```

A は $`F_{\rm tot}`$ = 1e-3 m から w = 4e-5 × 1e-3 × 1e4 = 4e-4 m で、Δz = −0.75 w = −3e-4 m、$`\Delta s_d`$ = 0.25 w = +1e-4 m です。

**水量の源。** $`F_{\rm tot}`$ は `dissol_src` で選んだ水量で、どの構成でも入力から決まります。浸透(1)はバケツの浸透能 × 時間
(湛水は尽きません)、地上降雨(2)は雨量、岩への涵養(4)は土層から管路層への交換量(I は 20 mm/h × 1 h = 0.02 m で、
浸透した雨 0.03 m ではありません)です。表面流源(3)は、浸透量 I に、裸岩で発生する流出水を足します。

```math
F = I + f_{\rm surf}\, f_b\,(P - I),
\qquad
f_b = \max\left(0,\ 1 - \frac{s_d}{s_{\rm surf}}\right)
```

F は I = 0.01 m、P = 0.03 m、$`f_{\rm surf}`$ = 0.3、$`f_b`$ = 1 − 0.001/0.1 = 0.99 で $`F_{\rm tot}`$ = 0.01594 m、
Δz = −4e-5 × 0.01594 × 1000 = −6.376e-4 m です。岩への涵養と流出の組(5)は、岩への涵養 R に同じ流出水を足します。
流出水は雨から浸透 I を引いた量で、R を引いた量ではありません。

```math
F = R + f_{\rm surf}\, f_b\,(P - I)
```

J は R = 0.01 m、I = 0.02 m、P = 0.03 m、$`f_{\rm surf}`$ = 0.3、$`f_b`$ = 1 − 0.5/1 = 0.5 で $`F_{\rm tot}`$ = 0.0115 m、
Δz = −4e-5 × 0.0115 × 1000 = −4.6e-4 m です。流出水を P − R とした値 −5.2e-4 m とは 13 % 違うので、判定で区別できます。
吸込穴の項(B)の水量は管路連続体層の枡へ流れ込んだ水の総量で、閉じた
管路層では終了時の貯留 hgc に等しくなります。安全弁(G)は 1 セル・1 更新の溶食量を `dissol_dzmax` で頭打ちにして超過分を
捨てるので、1 更新の w = 2e-5 m が 1e-5 m に切られ、20 回の更新で Δz = −2e-4 m です。可溶率(H)は w に掛かる倍率です。

**側方溶食(D・E)。** 湛水のセル w の溶かす量 $`W_w`$ のうち割合 p を、w の水面より床が高い 8 近傍のセル(岩壁)n へ
接触幅 $`L_k`$ に比例して配り、残り 1 − p を床に当てます。壁のない湛水セルと乾いたセルは床に全量を当てます。

```math
\Delta z_n = -\,f_{{\rm sol},n}\, p\, W_w \frac{L_k}{\sum_{m\in{\rm walls}(w)} L_m},
\qquad \Delta z_w = -\,f_{{\rm sol},w}(1-p)\,W_w
```

接触幅は軸方向が Δx、斜めが $`2\Delta x/(2+\sqrt{2})`$ ≈ 0.586Δx です。p は固定値(D は 0.4)か、`dissol_lat = −1` なら
濡れ面の面積比です(E)。

```math
p_w = \frac{h_w \sum L}{h_w \sum L + \Delta x^2}
```

角の窪みセルは軸 2・斜め 3 の壁を持ち $`\sum L/\Delta x`$ = 3.757、辺の窪みセルは軸 1・斜め 2 で 2.172、中央のセルは壁を
持ちません。$`h_w`$ = 0.5 m・Δx = 2 m の自動の値は角 0.4844、辺 0.3519 です。D は窪みの 9 セルだけ、E は全セルに W = 4e-4 m の
溶かす量があり、配分なので溶けた厚さの総和は 9W(D)・441W(E)のままです。配分の比と接触幅の決め方は ENCflow 独自です
(docs/karst_plan.md §2.5)。

**リスタート往復。** 溶食の水量は更新の間隔の途中まで積算されているので、途中で保存するときは積算中の水量を私有のファイル
`geomorph_dissol.dat` に書きます。A を 52 s(50 s の更新の 2 s 後)で保存するとき、これがなければ 2 s ぶんの浸透 2e-5 m が
失われ、z が 0.75 × 4e-5 × 2e-5 × 1e4 = 6e-6 m ずれます(developer.md §86.2)。F の往復は、表面流源の降雨の積算の保存を確かめます。

| 記号 | 意味 | 単位 |
|---|---|---|
| z, $`s_d`$ | 地盤高、土層厚 | m |
| $`k_d`$ | 水 1 m が溶かす岩の厚さ $`c_{\rm eq}/\rho_{\rm r}`$(`dissol_ceq`・`dissol_rho`。既定 100 mg/L ÷ 2500 kg/m³) | m/m |
| $`f_{\rm sol}`$ | 可溶率(`fn_dissol`。未指定は 1) | − |
| $`q_{\rm r}`$, $`q_{\rm sink}`$ | 面的な涵養と、吸込穴への流入のフラックス | m/s |
| $`f_{\rm sink}`$ | 吸込穴の流入水の溶解能の比(`dissol_fsink`) | − |
| F, $`F_{\rm tot}`$ | 1 回の更新と、計算全体に積算した水量 | m |
| morfac | 地形の時間の加速係数 | − |
| w | 1 回の更新で溶かす厚さ | m |
| $`f_{\rm res}`$ | 不溶性残渣の体積率(`dissol_fres`) | − |
| I, P, R | 浸透量、地上降雨量、岩への涵養 | m |
| $`f_{\rm surf}`$ | 裸岩の流出水の溶解能を使う割合(`dissol_fsurf`) | − |
| $`s_{\rm surf}`$, $`f_b`$ | 裸岩とみなす土層厚の上限(`dissol_sdsurf`)と、裸岩の割合 | m, − |
| $`W_w`$, W | 湛水セル w の溶かす量(D・E は全部 W) | m |
| p, $`p_w`$ | 岩壁へ配る割合と、その自動の値(`dissol_lat`) | − |
| $`L_k`$, $`h_w`$ | 壁との接触幅、湛水の深さ | m |
| hgc | 管路連続体層の貯留水量(`Hgc`) | m |

## 判定

`Run.sh` は 14 の計算(10 構成と 2 組の往復)と止まるはずの 3 つの設定を回し、`Check_analytic.py`(項目 1)、`cmp`(項目 2)、
`Compare_ref.sh`(項目 3)、終了コードと画面の文言(項目 4)で判定し、全部が合格なら `=== dissol verification PASS ===` を出します。

**1. 解析値に一致する**(A〜J)。`Check_analytic.py <構成> <結果のディレクトリ>` は終了時の `Z9998.bil`(単精度)を倍精度にして、
全セルで次の不等式を確かめます。

```math
\left| z - z^{\mathrm{ana}} \right| \le a_{\mathrm{tol}} + r_{\mathrm{tol}} \left| z^{\mathrm{ana}} \right|
```

$`r_{\mathrm{tol}}`$ は 1e-6(E は 1e-4、I・J は 1e-3)、$`a_{\mathrm{tol}}`$ は 0 です。$`z^{\mathrm{ana}}`$ は理論の Δz(初期の z は 0、
D・E は `zpit.txt`)です。A は土層厚 `Sd9998.bil` も同じ不等式で $`s_d^{\mathrm{ana}}`$ = 1.0001 m と比べます。B は中央の 5 × 5 セルで
$`z^{\mathrm{ana}}`$ = −0.2 hgc(hgc は同じ計算の `Hgc0003.bil`)、外側で $`z^{\mathrm{ana}}`$ = 0・$`a_{\mathrm{tol}}`$ = 1e-12 m です。D・E は
配分の式を独立に実装した値と溶けるセルで比べ、D の溶けないセルは $`z^{\mathrm{ana}}`$ = 0・$`a_{\mathrm{tol}}`$ = 1e-12 m です。
D・E はさらに溶けた厚さの総和を見ます(N は D が 9、E が 441)。

```math
\left| \sum_{i,j} (z_0 - z) - N W \right| \le 10^{-3}\, N W
```

**2. リスタートの往復が通し計算に一致する**(A・F)。A の継続の `save_rt/state.dat`・`save_rt/geomorph_dissol.dat` が通し計算の
`save_all/` の同じファイルと、`result_rt2/Z9998.bil` が `result/Z9998.bil` と、F の継続の `result_surf_rt2/Z9998.bil` が
`result_surf/Z9998.bil` と、`cmp` でバイト一致することです。

**3. 回帰(A の Log.txt)。** `Compare_ref.sh` が `result/Log.txt` を `reference/Log.txt` と比べます。`param.txt` が reference の
`param.txt` と(注釈と空白を除いて)同じことを確かめてから、ファイルが同一なら合格、違えば数値の語ごとに、印字のすべての桁が
同じなら一致とします(ULP = 0、RTOL = ATOL = 0)。`Log.txt` は水の貯留(地表 S_surf・地下 S_grnd)の 10 s ごとの記録で、
地盤高を含みません。

**4. 水量を書くものがない設定は開始時に止まる。** 次の 3 つの設定が 0 でない終了コードで終わり、画面の記録
(`Screen_stop_*.log`)に `ERROR:` に続けて表の文言を出すことです。止めるのは、溶食の初期化(`param_stop_src5.txt`)と、
地下水の初期化の後の検査(ほかの 2 つ)です。あわせて、同じ地下水で吸込穴の項を使う B が止まらずに、浸透の項が 0 のままに
なることの警告(`WARNING: geomorph: dissol_src=1 reads the infiltration`)を出すことを `Screen.log` で確かめます。

| 設定 | 内容 | 止める文言(頭の部分) |
|---|---|---|
| `param_stop_vert.txt` | B の地下水(鉛直浸透なし)で浸透量(`dissol_src = 1`)、吸込穴の項なし | `list_geomorph: the dissolution water stays 0: dissol_src=1 reads the infiltration` |
| `param_stop_leak.txt` | B の地下水(層間交換なし)で岩への涵養(`dissol_src = 4`)、吸込穴の項なし | `list_geomorph: the dissolution water stays 0: dissol_src=4 reads the recharge` |
| `param_stop_src5.txt` | 地下水なし(`fn_gwflow` 未指定)で岩への涵養 + 裸岩の流出水(`dissol_src = 5`) | `list_geomorph: dissol_src=4/5 requires fn_gwflow` |

## 結果

![結果: 判定の値と許容、D・E の溶けた厚さ、B の中央の行](figs/result.webp)

**図 2** 結果。(a) 判定の値。点は解析値との最大相対誤差 $`\max \lvert z - z^{\rm ana}\rvert / \lvert z^{\rm ana}\rvert`$(D・E の総和は
総和の相対誤差)、灰色の範囲が許容、破線がその上限です。(b) D と (c) E の、窪みを通る 2 行(中央の行 11 と北端の行 10)の
溶けた厚さ $`z_0 - z`$ と配分の式の解析値(破線)。色の帯が窪みです。(d) B の中央の行の Δz。色の帯が可溶の 5 セルです。

| 構成 | 比べる量 | 解析値 | 最大誤差 (m) | 最大相対誤差 | 許容(相対) |
|---|---|---|---|---|---|
| A | z | −3e-4 m | 1.425e-11 | 4.75e-8 | 1e-6 |
| A | $`s_d`$ | 1.0001 m | 1.659e-8 | 1.66e-8 | 1e-6 |
| B | z(中央 5 × 5) | −0.2 hgc = −1.020979e-2 m | 5.588e-10 | 5.47e-8 | 1e-6 |
| B | z(外側) | 0 | 0 | − | 1e-12 m(絶対) |
| C | z | −1.2e-3 m | 5.700e-11 | 4.75e-8 | 1e-6 |
| D | z(床と岩壁の 25 セル) | 配分の式 | 5.283e-8 | 5.28e-8 | 1e-6 |
| D | z(溶けないセル) | 0 | 0 | − | 1e-12 m(絶対) |
| D | 溶けた厚さの総和 | 9W = 3.6e-3 m | 3.06e-7 | 8.51e-5 | 1e-3 |
| E | z(全セル) | 配分の式 | 5.283e-8 | 1.19e-6 | 1e-4 |
| E | 溶けた厚さの総和 | 441W = 0.1764 m | 4.1e-8 | 2.34e-7 | 1e-3 |
| F | z | −6.376e-4 m | 2.377e-11 | 3.73e-8 | 1e-6 |
| G | z | −2e-4 m | 5.052e-12 | 2.53e-8 | 1e-6 |
| H | z | −8e-4 m | 2.021e-11 | 2.53e-8 | 1e-6 |
| I | z | −8e-4 m | 2.021e-11 | 2.53e-8 | 1e-3 |
| J | z | −4.6e-4 m | 1.021e-11 | 2.22e-8 | 1e-3 |

最大誤差は `Check_analytic.py` の表示(総和は表示の総和 3.599694e-3 m・0.1764000 m と NW の差)、最大相対誤差はセルごとの誤差を
同じセルの $`\lvert z^{\rm ana}\rvert`$ で割った値の最大で、図 2 (a) と同じです。

- E を除く誤差は、bil に書くときの単精度の丸め(相対 6e-8 以下)です。A・C・D・F・G・H・I・J は全セルで、bil の値が解析値を
  単精度に丸めた値と同じです。B は解析値に使う hgc も単精度の出力なので、丸めが 2 回入り、最大で単精度の刻みの 0.6 個分です。
  計算は倍精度で進みます。
- D・E の窪みの床は z ≈ −1 m なので、丸め(最大 5.3e-8 m)が床の溶けた厚さ(2.1e-4〜4e-4 m)の 1.0e-4〜1.3e-4 に当たります。
  D の総和の相対誤差 8.51e-5 も、この丸めが床のセルに乗ったものです。
- E の最大相対誤差 1.19e-6 は、窪みの外の岩壁(行 9・列 11 など)で出ます。解析値は湛水の深さを $`h_w`$ = 0.5 m のまま計算しますが、
  計算の窪みの水深は終了時に 0.49998〜0.50017 m(`H9998.bil`)です。深さが 5e-6 m 違うと岩壁の解析値が相対 1e-6 ほど変わり、
  誤差は自動の p のずれと同じ程度の大きさですが、原因は切り分けていません。既定の 1e-6 を超えるので、Check は E の許容を
  1e-4 にしています。
- B の外側(可溶率 0)と D の溶けないセルは z = 0 のままです。B の hgc は全セルで 0.0510489 m で、地表の水深 0.1 − hgc は
  test/conduit の構成 A の解析平衡 49/1001 = 0.0489510 m と単精度の桁で一致します。
- G は全セル・全更新(441 × 20 = 8820 回)で安全弁が働き、終了時に標準エラーへ「dissolution dzmax clip fired in 8820 cell-updates」が
  出ます。
- リスタートの往復は 4 つのファイルとも通し計算とバイト一致し、A の `Log.txt` は reference と同一です。
- 止まるはずの 3 つの設定は、どれも初期化で止まり(終了コード 1)、表の文言を出します。B は開始時に
  「WARNING: geomorph: dissol_src=1 reads the infiltration, which only a vertical groundwater model writes (…); that part of the
  dissolution water stays 0」を出して最後まで進みます。B は面的項を 0 にして吸込穴の項だけを確かめる構成なので、警告のとおりです。
- 終了時に表示される溶けた岩の体積「dissolution removed … m3 of rock」は、どの構成も溶けた厚さ w × セル面積 4 m² の和に表示の
  桁で一致します(A 0.70560・B 1.02098・C 2.11680・D 0.01440・E 0.70560・F 1.12473・G 0.35280・H 1.41120・I 1.41120・J 0.81144 m³。
  A は残渣になる分を含む)。判定には使っていません。
- Run.sh に入れていない計算(developer.md §86.2〜§86.6 の記録): `f_dissol` なしで wave・conduit・chichibu・creep・splash が
  既存の reference とビット一致します。

## 限界

- 溶食の化学(炭酸平衡・CO₂ 分圧・温度)は解かず、$`c_{\rm eq}`$ に畳みます。水は常に $`c_{\rm eq}`$ ぶん溶かし、流下に伴う飽和の
  減衰は表しません。このケースは更新の式と水量の受け渡しを確かめ、$`c_{\rm eq}`$ と削剥速度の値の妥当性(文献域 20〜100 mm/kyr)は
  確かめません。
- どの構成も平坦な面か 1 つの窪みで、水量が一様か解析的に決まる場合だけです。溶食で地形が変わり、湛水と吸込穴への流入が増えて
  さらに溶ける正帰還(ドリーネの成長)は [examples/karst](../../examples/karst/README.md) で見ます。
- 判定は単精度の出力を読むので、z ≈ −1 m の窪みの床では 6e-8 m より細かい誤差は見えません。許容は
  $`r_{\mathrm{tol}} \lvert z^{\mathrm{ana}}\rvert`$ なので、床では z ≈ −1 m に対する比になり、床の溶けた厚さに対しては D で 0.25〜0.42 %、
  E で 25〜49 % の幅です(E の総和の判定も、全体で 1.8e-4 m までのずれを許します)。
- 岩壁の後退は壁のセルの地盤高の低下で表し、壁の崩落は表しません(崩落は `f_rockfall`)。崖錐の溶食は
  [test/rockfall](../rockfall/README.md) で確かめます。
- 地下水面より下で溶食を止める機構はありません。I・J の岩への涵養も、管路の水頭が土層の水頭より高い所で 0 になるだけです。
- 表面流源(F・J)は、平坦な面に湛水する流出水で裸岩の割合 $`f_b`$ を 1 つの値(F 0.99、J 0.5)ずつ確かめるだけです。斜面を
  流れ下る流出水(通過してきた水を数えないこと)は確かめません。
- 安全弁(G)は超過分の溶解能を捨てるので、溶かす量は保存しません。発動の回数は終了時の表示で分かりますが、どのセルかは分かりません。
- 開始時に止めるかどうかは、水量を書くもの(鉛直浸透・層間交換・枡)が設定にあるかだけで決めます。雨や湛水がないために
  水量が 0 のままになる計算は止めません。
- `Log.txt` の reference との比較は水の貯留だけを見て、地盤高は見ません。

## 実行

```
make
./Run.sh            # 逐次(14 の計算と止まる 3 つの設定で約 1 分以下)
./Run_MPI.sh 2      # MPI(N ランク。既定 2)
python3 Fig.py      # 図 1・2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference と比べるのは A の `Log.txt` だけで(項目 3)、ほかの合否は `Check_analytic.py`(項目 1)、`cmp`(項目 2)、終了コードと
画面の文言(項目 4)が判定します。
`Run_MPI.sh` は往復を除く 10 構成を N ランクで回し、同じ解析値の判定と、A の `Log.txt` の逐次の reference との比較(ULP = 0)を
行います。`Run.sh` は 10 構成の `result*` を `result*_serial` にも複製し、`Run_MPI.sh` はそれと bil をバイト比較します
(`Run.sh` を先に回していなければ WARNING を出して比べません)。窪み(行 10〜12)は 2 ランク・4 ランクのどちらでも帯の境を
またぐので、側方溶食のハロの受け渡しも試されます。

| ファイル | 内容 |
|---|---|
| `param.txt`・`param_sink.txt`・`param_rain.txt`・`param_lat.txt`・`param_lata.txt`・`param_surf.txt`・`param_clip.txt`・`param_map2.txt`・`param_rech.txt`・`param_rechsurf.txt` | 構成 A〜J |
| `param_rt1.txt`・`param_rt2.txt` | A の往復(0 → 52 s を保存、52 → 100 s を継続) |
| `param_surf_rt1.txt`・`param_surf_rt2.txt` | F の往復(0 → 1830 s を保存、1830 → 3600 s を継続) |
| `param_stop_vert.txt`・`param_stop_leak.txt`・`param_stop_src5.txt` | 開始時に止まるはずの 3 つの設定(項目 4) |
| `data_dissol/sol.txt`・`data_dissol/sol2.txt` | B の可溶率(中央 5 × 5 が 1、ほかは 0)と H の可溶率(全セル 2) |
| `data_dissol/zpit.txt` | D・E の地形(中央 3 × 3 が −1 m、ほかは 0) |
| `Check_analytic.py` | 項目 1(`a`〜`j` で構成を選ぶ) |
| `Run.sh`・`Run_MPI.sh` | 実行と判定 |
| `Fig.py` | 図 1・2 |
| `result*/Z9998.bil` | 終了時の地盤高(単精度。判定と図が読む)。`result/Sd9998.bil` は A の土層厚、`result_sink/Hgc0003.bil` は B の管路の貯留 |
| `save_all/`・`save_rt/`・`save_surf_rt/` | A の通し計算と往復、F の往復の保存(`state.dat`・`geomorph_dissol.dat`) |
| `result*_serial/` | `Run.sh` が残す 10 構成の逐次の結果の写し(`Run_MPI.sh` が bil を比べる) |
| `result/Log.txt`・`reference/Log.txt` | A の画面の記録と、その reference |
| `Screen.log`・`Screen_stop_*.log` | 計算と止まる設定の画面の記録(項目 4 が文言を探す) |

## 関連文書

- [土砂・地形変化](../../docs/users_guide/geomorph.md#石灰岩の溶食f_dissol)の「石灰岩の溶食(f_dissol)」 — パラメータの表、
  水量の選び方、側方溶食、出力
- [土砂輸送の解説](../../docs/users_guide/sediment.md#石灰岩の溶食f_dissol)の「石灰岩の溶食(f_dissol)」 — 式と速度の目安
- [地下水](../../docs/users_guide/gwflow.md#管路連続体層f_gwconduit1list_gwflow_conduit)の管路連続体層 — B の吸込穴と I・J の層間交換
- developer.md §86(石灰岩の溶食)。§86.3 側方溶食、§86.4 表面流源、§86.5 安全弁、§86.6 可溶率の倍率、§86.8 岩への涵養、§86.9 岩への涵養と流出の組の流出水。§177.5 水量を書くものがない設定の停止と警告
- [docs/karst_plan.md](../../docs/karst_plan.md) §2.5(側方溶食)・§2.7(表面流源)・§3(検証)
- [test/conduit](../conduit/README.md)(B の土台の管路連続体層)・[test/rockfall](../rockfall/README.md)(崖錐の溶食)・
  [examples/karst](../../examples/karst/README.md)・[examples/tower_karst](../../examples/tower_karst/README.md)・
  [examples/stone_forest](../../examples/stone_forest/README.md)(可溶率の倍率)

## 参考文献

[^white84]: White, W. B. (1984): Rate processes: chemical kinetics and karst landform development. In: La Fleur, R. G. (ed.) *Groundwater as a Geomorphic Agent*, Allen & Unwin, 227–248.(最大削剥速度 D = (P − E) c_eq/ρ)
[^gabrovsek09]: Gabrovšek, F. (2009): On concepts and methods for the estimation of dissolutional denudation rates in karst areas. *Geomorphology*, 106, 9–14.
