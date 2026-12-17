# test/splashsat — 凹地形増幅の飽和(spl_ksat)の解析検証

[English](en/README.md)

乾式斜面侵食 `f_splash` の凹地形増幅 $`1 + c_a\kappa`$ の曲率 $`\kappa`$ を有効曲率
$`\tilde\kappa = \kappa/(1 + \kappa/\kappa_s)`$ に置き換える**飽和形** `spl_ksat` を、曲率が全セルで一定の放物線の谷で
解析解と比べます。内部行の侵食深の印字値は全セルで解析解 0.9 mm と一致し、飽和がなければなる 1.2 mm と区別できます。
式と使い方はユーザーガイドの[乾式斜面侵食](../../docs/users_guide/geomorph.md#乾式斜面侵食f_splash)と
[その解説](../../docs/users_guide/sediment.md#6-乾式斜面侵食f_splash)にあります。

判定は侵食深の出力(印字の桁 1e-4 m)で行うので、確かめられるのは ±0.05 mm までです。領域の端の 2 列は 9 点の
曲率が 5/6 になって侵食深が 0.873 mm(−3.0 %)ですが、印字では 0.9 mm になり、判定はこれを捉えません(結果の節)。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 放物線の谷の横断と平面、端の列のセルの 9 点の近傍](figs/setup.webp)

**図 1** 配置。(a) 横断(x 方向に一様)。地形はユーザールーチン `parabolic_trough` の $`z = a\,y'^2`$ で、一様降雨は
Green-Ampt の浸透能(72 mm/h)より弱いので全量が浸透し、地表は常に乾いています(h = 0)。橙の 2 行は境界行です。
(b) 平面。判定は内部行(j = 2〜39)の全セルで、端の列(緑)も含みます。(c) 端の列のセルの 9 点の近傍。領域外の
近傍(×)は寄与が 0 なので、x に一様な谷でも曲率が内部より小さくなります。

| 項目 | 値 |
|---|---|
| 領域・格子 | 20 m × 40 m、20 × 40 セル(Δx = Δy = 1 m) |
| 地形 | `parabolic_trough`: $`z = a\,y'^2`$、a = 0.05 1/m、$`y' = y - 20`$ m(x 方向に一様)。曲率 $`\kappa = 2a`$ = 0.1 1/m |
| 降雨・浸透 | 30 mm/h 一様、Green-Ampt `gw_ksv_mmh = 72`(2e-5 m/s)。地表流なし(h = 0) |
| 侵食 | `f_splash = 1`、`spl_kr = 0.004`、`spl_kt = 0`(リル項なし)、`spl_ca = 10` m、`spl_ksat = 0.1` 1/m、`spl_diagratio` は既定の 1/3(9 点) |
| 土層 | `sd0 = 5` m(侵食深より十分厚い)、`fluv_porosity = 0`(空隙率 0) |
| 時間 | dt = 1 s、1 時間。地形更新は 10 s ごと × `morfac = 5` → $`T_{geo}`$ = 18,000 s(50 s の更新 360 回) |
| 出力 | `result/Sd0000.txt`・`Sd9998.txt`(土層厚。小数 4 桁)、`Z*.txt`、`Log.txt`(水の台帳) |

## 理論

**侵食速度。** 乾式斜面侵食の侵食速度(固体体積、m/s)は ENCflow 独自の定式化で、

```math
E = P\left[k_r\,(1 + c_a\,\tilde\kappa) + k_t\,(1 + c_b\,\tilde\kappa)\,S^{h}\right],
\qquad
\tilde\kappa = \frac{\kappa}{1 + \kappa/\kappa_s},
\qquad
\kappa = \max\!\left(\nabla^2 z,\ 0\right)
```

です。$`\tilde\kappa`$ は $`\kappa \ll \kappa_s`$ で $`\kappa`$、$`\kappa \gg \kappa_s`$ で $`\kappa_s`$ に近づくので、増幅は
$`1 + c_a\kappa_s`$ を超えません。剥離した土砂は運ばずに系外へ出します。

**放物線の谷の曲率。** 曲率は 9 点のラプラシアンで評価します。

```math
\kappa_c = \sum_{k=1}^{8} w_k\,(z_k - z_c),
\qquad
w_a = \frac{1-d}{\Delta^2} = \frac{2}{3}\ \mathrm{m^{-2}},
\qquad
w_d = \frac{d}{2\Delta^2} = \frac{1}{6}\ \mathrm{m^{-2}}
```

$`z = a\,y'^2`$ では、南北の近傍との差の和が $`2a\Delta^2`$、斜めの 4 つとの差の和が $`4a\Delta^2`$ で、東西との差は 0 です。
2 次式に対して 9 点は厳密で、

```math
\kappa = w_a\,(2a) + w_d\,(4a) = 2a = 0.1\ \mathrm{m^{-1}}
```

が全セルで成り立ちます。侵食は内部で一様なので、地形の曲率は時間で変わりません。

**侵食深の解析解。** リル項を切る($`k_t = 0`$)と侵食速度は一定で、空隙率 $`\lambda = 0`$ の侵食深は

```math
\Delta z = P\,k_r\,\Phi_A\,T_{geo},
\qquad
\Phi_A = 1 + c_a\,\frac{\kappa}{1 + \kappa/\kappa_s} = 1 + 10 \times \frac{0.1}{1 + 0.1/0.1} = 1.5
```

です。$`P k_r T_{geo}`$ = 8.333e-6 × 0.004 × 18,000 = 0.6 mm なので $`\Delta z`$ = 0.9 mm、飽和がなければ
$`\Phi_A = 1 + c_a\kappa = 2.0`$ で 1.2 mm です。どちらも出力の印字の桁(1e-4 m)の整数倍になるよう係数を選んであります。

**境界行と端の列。** 領域外の近傍は自セルの値とみなし、寄与を 0 にします(コードの注釈では鏡像と呼ぶ)。境界行
(j = 1、40)は内側の 3 つの近傍だけが残り、その差は $`a(2y'+1)`$ = −1.9 m(j = 1、$`y'`$ = −19.5 m。j = 40 も同じ)なので

```math
\kappa_{row} = \max\!\left[(w_a + 2w_d)\,a\,(2y'+1),\ 0\right] = 0,
\qquad
\Delta z_{row} = P\,k_r\,T_{geo} = 0.6\ \mathrm{mm}
```

です。内部行の端の列(i = 1、20)は領域外の斜めの 2 つが抜けて

```math
\kappa_{edge} = w_a\,(2a) + w_d\,(2a) = \frac{5a}{3} = 0.0833\ \mathrm{m^{-1}},
\qquad
\Phi_A = 1.4545,
\qquad
\Delta z_{edge} = 0.873\ \mathrm{mm}
```

になります。クリープの 9 点は壁で塞がれた斜めの配分を軸のエッジへ振り替えますが(developer.md §96)、曲率の 9 点は
振り替えません。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`P`$ | 地表に届く降雨強度(30 mm/h = 8.333e-6) | m/s |
| $`k_r,\ k_t`$ | 雨滴侵食係数(`spl_kr`)、リル侵食係数(`spl_kt`) | − |
| $`c_a,\ c_b`$ | 雨滴項・リル項の凹地形増幅長(`spl_ca`・`spl_cb`) | m |
| $`\kappa,\ \tilde\kappa`$ | 曲率(凹で正)、有効曲率 | 1/m |
| $`\kappa_s`$ | 飽和曲率(`spl_ksat`) | 1/m |
| $`\Phi_A`$ | 雨滴項の増幅 $`1 + c_a\tilde\kappa`$ | − |
| $`a,\ y'`$ | 放物線の係数、谷の中心線からの距離 | 1/m、m |
| $`w_a,\ w_d,\ d`$ | 9 点の軸・斜めの重み、斜めの配分(`spl_diagratio`) | 1/m²、1/m²、− |
| $`T_{geo}`$ | 地形の時間(計算時間 × `morfac`) | s |
| $`\lambda`$ | 空隙率(`fluv_porosity`) | − |

## 判定

1. **解析解**(`Check_analytic.py`。./Run.sh・./Run_MPI.sh が回帰の後に回す): 内部行(j = 2〜39、
   i = 1〜20)の全セルで

   $`\max \lvert (s_d^{0} - s_d^{end}) - \Delta z_{th} \rvert \le 10^{-6}`$ m、$`\Delta z_{th} = P k_r \Phi_A T_{geo}`$ = 0.9e-3 m

   を満たせば PASS です。$`s_d^{0}`$、$`s_d^{end}`$ は `result/Sd0000.txt`・`Sd9998.txt` の土層厚で、侵食は $`z`$ と
   $`s_d`$ を同じだけ減らします。土層厚は小数 4 桁で印字され、解析解はその桁の整数倍なので、この判定は「印字値が
   0.9 mm に等しい」ことを確かめ、±0.05 mm より小さいずれは区別しません。
2. **回帰**(./Run.sh): `result/Log.txt`(水の台帳: 地表・地下の貯留など)を `reference/Log.txt` と
   `Compare_ref.sh` で比べ、6 列目(Runge)を含むすべての印字の値が一致すれば PASS です(ULP = 0)。`result/param.txt`
   が reference と(コメントと空白を除いて)違えば比べずに SKIP します。Log.txt は侵食を含まないので、侵食はこの比較の
   対象外です。./Run_MPI.sh も同じ逐次の reference と ULP = 0 で比べます。

## 結果

![結果: 侵食深の横断、増幅と曲率、縦断の拡大](figs/result.webp)

**図 2** (a) 中央の列(i = 10)の侵食深の横断。内部行は解析解 0.9 mm、境界行は増幅のない 0.6 mm で、飽和がなければ
1.2 mm(破線)です。(b) 増幅 $`\Phi_A`$ と曲率。計算の点は侵食深を $`P k_r T_{geo}`$ で割った値で、飽和の曲線に
乗ります。白抜きの菱形は端の列の理論値です。(c) 中央の行(j = 20)の縦断の拡大。灰色は印字の丸めの幅(±0.05 mm)、
濃い灰色の細い帯は判定の許容(±1e-6 m)です。端の列の理論値 0.873 mm は丸めの幅の中にあり、印字では 0.9 mm です。

| 量 | 計算 | 理論 |
|---|---:|---:|
| 内部行の侵食深(760 セルの印字値) | 全セル 0.9000 mm | 0.9 mm |
| `Check_analytic.py` の最大差 | 3.211e-16 m(PASS) | ≤ 1e-6 m |
| 境界行の侵食深(40 セルの印字値) | 0.6000 mm | 0.6 mm(κ = 0) |
| 飽和がない場合の侵食深 | − | 1.2 mm |
| 流出土砂量(終了時の画面の `splash exported sediment volume`) | 0.70594 m³ | 0.705936 m³(下の再現) |
| 回帰(Log.txt) | identical(PASS) | − |

- 内部行の印字値は全セルで 0.9 mm に等しく、飽和なしの 1.2 mm とは 0.3 mm 違うので、飽和形が効いていることは
  はっきり区別できます。最大差 3.211e-16 m は印字値と 0.9e-3 の浮動小数の表現の差で、計算の精度を表す値ではありません。
- 端の列の侵食深は丸めなしで 0.873 mm です(図 2 (b)・(c))。流出土砂量 0.70594 m³ は、内部行の全セルが 0.9 mm なら
  なる 0.708 m³(760 × 0.9 mm + 40 × 0.6 mm、1 m² のセル)より 0.29 % 少なく、その差がこの端の列の分です。
  Run.sh に入れていない確認として、同じ式を numpy で再現すると流出土砂量は 0.705936 m³ で画面の値と合い、
  5 点(`spl_diagratio = 0`)で再現すると 0.708009 m³ で developer.md §96 に記録された 5 点の値 0.70801 m³ と合います。
- 同じ再現では、2 行目と 39 行目の侵食深が 0.90022 mm(解析解より +0.22 μm)です。境界行が遅く削れて 2 行目の
  曲率がわずかに増えるためで、印字の桁よりずっと小さい量です。
- 回帰の Log.txt は貯留の台帳で、降雨 30 mm/h が全量浸透して地下の貯留が 10 分に 5 mm ずつ増え、地表の貯留は
  0 のままです(地表流なしの前提の確認)。

## 限界

- 判定は印字の桁で行うので、±0.05 mm(解析解の 5.6 %)より小さいずれは捉えません。端の列の −3.0 % もこの幅の中です。
- 回帰は水の台帳だけを比べ、侵食は判定 1 の `Check_analytic.py` だけが確かめます。
- 確かめるのは雨滴項の増幅の、曲率が一定で $`\kappa = \kappa_s`$ の 1 点だけです。リル項の増幅 $`c_b`$ の飽和、
  $`\kappa \gg \kappa_s`$ で上限 $`1 + c_a\kappa_s`$ に近づくこと、地形とともに曲率が変わる場合、飽和が谷の間隔の
  選択(線形段階)を変えないことは、このケースでは確かめません。
- 曲率の 9 点は、領域の端や無効セルの隣で斜めの近傍の寄与を 0 にするので、端に沿って一様な凹地形でも曲率が
  5/6 になります(5 点では端に沿って一様な地形の曲率は変わらない)。
- 剥離した土砂は系外へ出すだけで、堆積は表しません。飽和を使う例題は [examples/mesa](../../examples/mesa/README.md)
  (崖の基部の段を残す)です。

## 実行

```bash
make
./Run.sh                   # 1 スレッドで CPU 約 1 秒。Log.txt を reference と比較し、解析解と照合
./Run_MPI.sh 2             # MPI。逐次の reference と ULP = 0 で比較し、解析解と照合
python3 Check_analytic.py  # 解析解との照合だけを回し直す
python3 Fig.py             # figs/setup.webp・result.webp(引数 en で en/figs/ に英語版)
```

./Run.sh・./Run_MPI.sh は、Log.txt の回帰が PASS したあとに `Check_analytic.py` を回し、PASS/FAIL を表示します。
どちらかが FAIL なら終了コードが 0 以外になります(回帰が FAIL のときと、param.txt が reference と違って比べられない
ときは、解析解との照合は回しません)。

| ファイル | 内容 |
|---|---|
| `param.txt` | 計算条件(地形はユーザールーチン `parabolic_trough`) |
| `Run.sh` / `Run_MPI.sh` | 実行、回帰(ULP = 0、全列)、解析解との照合 |
| `Check_analytic.py` | 内部行の侵食深を解析解と照合 |
| `Fig.py` | 図 1・図 2 を描く |
| `result/Sd0000.txt`・`Sd9998.txt` | 初期と終了時の土層厚(差が侵食深) |
| `result/Z0000.txt`・`Z9998.txt` | 初期と終了時の地盤高 |
| `result/Log.txt` | 水の台帳(回帰の対象) |
| `reference/Log.txt` | 回帰の基準 |

## 関連文書

- [土砂・地形変化: 乾式斜面侵食](../../docs/users_guide/geomorph.md#乾式斜面侵食f_splash)(`spl_ksat` などの表)、
  [解説 §6](../../docs/users_guide/sediment.md#6-乾式斜面侵食f_splash)
- developer.md §48.6(増幅の飽和)、§96(曲率の 9 点)
- [test/splash](../splash/README.md)(増幅なしの解析検証)、[test/splashstrata](../splashstrata/README.md)(水平層理)、
  [test/splashlc](../splashlc/README.md)(谷の波長選択)、[test/stencil9](../stencil9/README.md)(9 点の等方性)
- 例題: [examples/mesa](../../examples/mesa/README.md)

## 参考文献

この検定の侵食則は ENCflow 独自の定式化で、文献の式ではありません。曲率の 9 点の配分 $`d = 1/3`$ は離散化誤差の
主要項が等方になる値です[^patra06]。

[^patra06]: Patra, M. and Karttunen, M. (2006): Stencils with isotropic discretization error for differential operators. *Numer. Methods Partial Differ. Equ.*, 22(4), 936–953. doi:10.1002/num.20129
