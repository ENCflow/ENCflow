# test/stencil9 — 9 点のクリープ・乾式斜面侵食の曲率の等方性と壁際の振り替え

[English](en/README.md)

斜面クリープ(`f_creep`)と乾式斜面侵食の曲率 κ(`f_splash`)は、斜め配分 d(`creep_diagratio`・`spl_diagratio`。
既定 1/3)の 8 近傍の 9 点のラプラシアンで解きます。このケースは、格子で解像しきれない丘(σ = 2Δ)の中心から
同じ距離の格子軸寄りと斜めのセルの差が、9 点では 0.3 %(クリープ)・0.5 %(曲率)未満に収まり、5 点(d = 0)の
対照では大きく出ること、幅 1・3 セルの帯の減衰が壁際の振り替えを含めた厳密な離散解に一致すること、よく解像した
丘が解析解に近いことを確かめます。式と使い方はユーザーガイドの
[斜面クリープ](../../docs/users_guide/geomorph.md#斜面クリープf_creep)と
[斜めの配分比 d の決め方](../../docs/users_guide/diagratio.md)にあります。

## 構成

![配置: σ = 2Δ の丘と比べるセル、9 点の重み、帯の壁際の振り替え](figs/setup.webp)

**図 1** 配置。(a) 解像しきれない丘(σ = 2Δ)の中央部。r² = 25 では (5, 0) と (4, 3)、r² = 50 では (7, 1) と
(5, 5) を比べます(中心 (41, 41) からのセル数)。緑の点線は、格子軸寄りのセルを 90° 回したセル(対称の確認)。
(b) 9 点のラプラシアンの重み(d = 1/3)。(c) 幅 1 セルの帯。壁で塞がれた斜めの配分を軸エッジへ振り替えます。

| 構成 | ファイル | 地形・格子 | 過程 | 時間 |
|---|---|---|---|---|
| gauss | `param_gauss_c9.txt` | よく解像したガウス丘(A = 1 m、σ = 10 m = 10Δ、101 × 101 セル、中心 (51, 51)。`f_user_routine = "gaussian_hill"`。test/creep と同じ) | クリープ `creep_d = 1` m²/s、d = 1/3 | dt = 0.1 s、50 s |
| hill | `param_hill_c5.txt`・`param_hill_c9.txt` | 解像しきれない丘 z = 10 + exp(−r²/2σ²)(σ = 2 m = 2Δ、81 × 81 セル、中心 (41, 41)。`z_hill2.txt`) | クリープ `creep_d = 1` m²/s、d = 0(対照)・1/3 | dt = 0.1 s、4 s |
| strip | `param_strip1_c9.txt`・`param_strip3_c9.txt` | 幅 1・3 セル、長さ 40 m の帯(四周は壁)、z = cos(π(j − 0.5)/40)(`z_strip1.txt`・`z_strip3.txt`) | クリープ `creep_d = 1` m²/s、d = 1/3 | dt = 0.1 s、100 s |
| splash | `param_hill_s5.txt`・`param_hill_s9.txt`・`param_hill_lc_s5.txt`・`param_hill_lc_s9.txt` | hill と同じ丘 | 乾式斜面侵食の雨滴項だけ(`spl_kr = 0.003`、`spl_kt = 0`、`spl_ca = 100` m、空隙率 0)。ℓ = 0・2 m(`spl_lc`)、d = 0(対照)・1/3。降雨 30 mm/h は Green-Ampt 72 mm/h ですべて浸透 | dt = 1 s、1 回の更新(`morfac = 1000`) |

地形の更新は毎ステップです(`dt_geomorph = 0`)。丘・帯・係数は `make_terrain.py`・`param_*.txt`・
`Check_stencil9.py` で対になっていて、`make` が `make_terrain.py` で `z_*.txt` を作ります。z は終了時の保存
(`save_<構成>/state.dat`、倍精度)から読みます。

## 理論

**9 点のラプラシアン。** 軸の 4 近傍に重み $`(1-d)/\Delta^2`$、斜めの 4 近傍に $`d/(2\Delta^2)`$ を配ると、任意の
$`d`$ で $`\nabla^2`$ の係数は 1 で、誤差の主要項は

```math
\nabla_9^2 f = \nabla^2 f + \frac{\Delta^2}{12}\left(f_{xxxx} + 6d\,f_{xxyy} + f_{yyyy}\right) + O(\Delta^4)
```

です。$`d = 1/3`$ でかっこの中が $`\nabla^4 f`$ になり、誤差の主要項が格子の向きによらなくなります(等方な
9 点[^patra06])。d = 0 は 5 点です。壁(領域外・海セル)に接するクリープのセルでは、塞がれた斜めの配分を同じ
界面を横切る軸エッジへ振り替えます。振り替えないと、1 セル幅の帯で帯に沿う拡散係数が $`1-d`$ 倍、3 セル幅の帯で
平均 $`(2(1-d/2)+1)/3`$ 倍になります(d = 1/3 で 0.667 倍・0.889 倍)。

**丘の解析解。** クリープ $`\partial z/\partial t = D\nabla^2 z`$ のガウス丘は

```math
z - z_b = A\,\frac{\sigma^2}{s^2}\exp\left(-\frac{r^2}{2s^2}\right),
\qquad
s^2 = \sigma^2 + 2Dt
```

です(無限の領域。gauss は $`z_b = 0`$、$`s^2`$ = 200 m²、hill は $`z_b`$ = 10 m、$`s^2`$ = 12 m²)。

**曲率の読み取り。** リル項を切った雨滴項 $`E = P\,k_r(1 + c_a\kappa)`$ で 1 回だけ更新すると、侵食深は
$`\Delta z = P\,k_r\,\Delta t_{geo}(1 + c_a\kappa)`$ です。丘から遠い平坦なセル (11, 11)($`\kappa = 0`$)の侵食深
$`\Delta z_f`$ との比から $`\kappa = (\Delta z/\Delta z_f - 1)/c_a`$ を読み、平滑化した丘のラプラシアンと比べます。

```math
\kappa_{ref}(r) = A\,\frac{\sigma^2}{s_e^2}\exp\left(-\frac{r^2}{2s_e^2}\right)\left(\frac{r^2}{s_e^4} - \frac{2}{s_e^2}\right),
\qquad
s_e^2 = \sigma^2 + \ell^2
```

比べる r² = 25・50 はどちらも凹の側($`r^2 > 2s_e^2`$)で、$`\kappa = \max(\nabla^2 z, 0)`$ の切り捨ては効きません。

**格子の向きの差。** 中心から同じ距離 r の格子軸寄りのセル a と斜めのセル b の値 v($`z - z_b`$ または
$`\kappa`$)から $`\delta = (v_b - v_a)/v_{ref}(r^2)`$ を求めます。等方なら 0 です。

**帯の厳密な離散解。** 壁で閉じた帯の $`z_0 = \cos(\pi(j-0.5)/40)`$ は、両端が無流束の 3 点の 1 次元ラプラシアンの
固有ベクトルで、固有値は $`\lambda = 2D(1-\cos(\pi/40))/\Delta^2`$ です。前進 Euler の 1 ステップは振幅を
$`1 - \lambda\Delta t`$ 倍にするので、N = 1000 ステップ(100 s)後の振幅比は全セルで
$`(1-\lambda\Delta t)^{N}`$ = 0.539709964 です。これは帯に沿う拡散係数がちょうど D のときに限ります。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`d`$ | 斜め配分(`creep_diagratio`・`spl_diagratio`) | − |
| $`\Delta`$ | 格子幅(1 m) | m |
| $`D`$ | クリープ拡散係数(`creep_d`) | m²/s |
| $`A,\ \sigma,\ z_b`$ | 丘の高さ・幅・基準の高さ | m |
| $`r`$ | 丘の中心からの距離 | m |
| $`P,\ k_r,\ c_a`$ | 降雨強度、雨滴項の係数(`spl_kr`)、凹地形増幅長(`spl_ca`) | m/s、−、m |
| $`\kappa,\ \ell`$ | 曲率、相関長(`spl_lc`) | 1/m、m |
| $`\Delta t,\ \Delta t_{geo}`$ | 時間刻み、地形の 1 回の更新の時間(dt × morfac) | s |
| $`\lambda`$ | 帯の cos モードの離散の固有値 | 1/s |

## 判定

./Run.sh は 9 構成を回した後に `Check_stencil9.py` を呼び、すべて PASS なら 0 で終わります。

1. **gauss**: 全セルで $`\lvert z - z_{ana} \rvert < 5\times10^{-3}`$ m(test/creep と同じ許容)
2. **hill(クリープ)**: 9 点は r² = 25・50 の両方で $`\lvert\delta\rvert < 0.3`$ %、かつ格子軸寄りのセルと
   90° 回したセルの差 / $`\lvert v_{ref} \rvert < 10^{-9}`$(対称)。5 点の対照は r² = 50 で $`\lvert\delta\rvert > 1`$ %
   (検出器として働く。r² = 25 は表示だけ)
3. **strip**: $`\lvert z_0 \rvert > 10^{-3}`$ の全セルで $`\lvert z/z_0 - (1-\lambda\Delta t)^N \rvert / (1-\lambda\Delta t)^N < 10^{-9}`$
   (幅 1・3 の両方)
4. **splash(曲率)**: 9 点は ℓ = 0・2 m のそれぞれで r² = 25・50 の両方が $`\lvert\delta\rvert < 0.5`$ %、かつ対称の差
   $`< 10^{-9}`$。5 点の対照は r² = 25 で $`\lvert\delta\rvert > 2`$ %(r² = 50 は表示だけ)

reference との比較(Compare_ref.sh)はありません。

## 結果

![結果: 格子の向きの差(5 点・9 点)、帯の減衰、よく解像した丘の誤差](figs/stencil9.webp)

**図 2** (a) 5 点(対照)の格子の向きの差 δ。破線は検出器の下限、斜線は判定しない値。(b) 9 点の δ と許容(灰)。
(c) 帯の cos モードの 100 s 後(白丸が計算、黒線が厳密な離散解、破線と点線が振り替えなしの場合)。(d) よく
解像した丘の解析解との差を全セルについて中心からの距離で描いたもの(灰は許容 < 5e-3 m)。

| 量 | 5 点(d = 0) | 9 点(d = 1/3) | 判定 |
|---|---:|---:|---|
| クリープ δ(r² = 25) | −0.492 %(表示だけ) | −0.012 % | 9 点 PASS |
| クリープ δ(r² = 50) | −1.921 % | −0.032 % | 5 点・9 点 PASS |
| 曲率 ℓ = 0 の δ(r² = 25) | −8.415 % | −0.266 % | 5 点・9 点 PASS |
| 曲率 ℓ = 0 の δ(r² = 50) | −14.709 %(表示だけ) | +0.259 % | 9 点 PASS |
| 曲率 ℓ = 2 m の δ(r² = 25) | +3.269 % | +0.128 % | 5 点・9 点 PASS |
| 曲率 ℓ = 2 m の δ(r² = 50) | −0.173 %(表示だけ) | −0.031 % | 9 点 PASS |
| 9 点の対称の差 | − | 0.0(全 6 件) | PASS |
| 帯の振幅比と厳密な離散解の相対差(幅 1 / 幅 3) | − | 6.2e-15 / 2.5e-14 | PASS |
| よく解像した丘の解析解との最大差 | − | 7.544e-4 m | PASS |

- 9 点は格子の向きの偏りをほぼ消します。曲率(ℓ = 0、r² = 25)では −8.42 % が −0.27 % に、クリープ(r² = 50)では
  −1.92 % が −0.03 % になります。
- 等方になるのは誤差の向きで、大きさではありません。hill の 9 点では、格子軸寄りと斜めのセルがそろって解析値より
  0.42〜0.43 %(r² = 25)、0.72〜0.75 %(r² = 50)低くなります(5 点では r² = 25 で軸寄り +0.10 %、斜め −0.39 %。
  派生量)。
- よく解像した丘の最大差 7.544e-4 m は壁に接するセル (1, 51)(r = 50 m)に出ます。解析解は無限の領域の解で、壁は
  体積を保つためです(領域の体積は初期と同じ 628.318 m³、解析解の領域内の和は 627.873 m³)。r ≤ 30 m の内部の最大は
  中心の +1.671e-4 m です(派生量)。developer.md §96 には、5 点の中心の誤差 +6.3e-5 m と全セルの最大差 7.6e-4 m の
  記録があり(Run.sh は 5 点の gauss を回さない)、中心では 9 点の方が誤差が大きくなります。
- 帯の振幅比は全セルで 0.539709963603 で、厳密な離散解と丸めの桁で一致します。振り替えがなければ 0.663(幅 1)・
  0.578(幅 3)になるはずで(派生量)、壁際でも拡散係数が内部と同じになっていることを示します。
- 5 点の対照の差は場所によって大きさも符号も変わります。クリープの r² = 25 は −0.49 % で検出器の下限 1 % に
  届かず、曲率 ℓ = 2 m の r² = 50 は −0.17 % です。そのため対照の判定は、差が大きく出る半径だけで行います。
- developer.md §96 には、`-Og -fcheck=all` の MPI np = 2 で 9 構成が実行時エラーなく完走して検定に合格し、release の
  MPI np = 1・2・4 の state.dat が 9 構成とも逐次とバイト一致した記録があります(Run.sh の外の記録)。

## 限界

- 格子の向きの差は 1 つの丘(σ = 2Δ)の 2 つの半径で見ているだけです。ほかの波長の等方性はユーザーガイドの
  [斜めの配分比 d の決め方](../../docs/users_guide/diagratio.md)にある解析の値(d = 1/3 で波長 8Δ の 45° と 0° の
  減衰率の違い +0.05 %、4Δ で +0.89 %)によります。
- d = 0 と 1/3 以外(例えば 0.586)は回しません。
- 曲率の検定は雨滴項だけの 1 回の更新で、リル項の勾配 S(8 近傍の最急降下)の格子の向きは調べていません。
- 曲率のラプラシアンは壁で塞がれた近傍を振り替えず、寄与を 0 にします。帯の振り替えの検定はクリープだけで、
  壁際の曲率は [test/splashsat](../splashsat/README.md) の端の列(解析値より 3.0 % 小さい)に現れます。
- よく解像した丘の許容 5e-3 m は、実際の最大差 7.544e-4 m の約 7 倍のゆとりがあります。
- MPI(./Run_MPI.sh)は Run.sh の後に 9 構成を N ランクで回し、同じ検定と、逐次の `save_*_serial/state.dat` との
  バイト比較をします。逐次の保存がない構成は比較せず、WARNING を出します。

## 実行

```bash
make              # 実行ファイルへのリンクと z_*.txt(make_terrain.py)
./Run.sh          # 9 構成 → Check_stencil9.py(経過時間 約 2 秒)
./Run_MPI.sh 2    # Run.sh の後に。MPI の検定と、逐次の state.dat とのバイト比較
python3 Fig.py    # figs/setup.webp・stencil9.webp(引数 en で英語版を en/figs/ に)
```

`Check_stencil9.py` が合否を決め、./Run.sh はすべて PASS なら 0 で終わります。引数 `gauss`・`hill`・`strip`・`splash`
で一部だけを検定できます。Run.sh は最後に `save_<構成>/` を `save_<構成>_serial/` に複製します(Run_MPI.sh の
比較用)。Fig.py は `z_*.txt` と `save_<構成>/state.dat` を読むので、./Run.sh の後に実行します。

| ファイル | 内容 |
|---|---|
| `make_terrain.py` | `z_hill2.txt`・`z_strip1.txt`・`z_strip3.txt` を作る(`make` が実行) |
| `param_*.txt` | 9 構成(`_c5`・`_s5`・`_lc_s5` が 5 点の対照) |
| `Run.sh` / `Run_MPI.sh` | 実行と検定 |
| `Check_stencil9.py` | 判定 1〜4 |
| `Fig.py` | 図 1・図 2 を描く |
| `save_<構成>/` | 終了時の状態 `state.dat`(`_serial` は Run.sh の複製) |
| `result_<構成>/` | 地形などの出力と `Log.txt` |
| `Screen.log` | 9 構成の画面出力 |

## 関連文書

- [土砂・地形変化: 斜面クリープ](../../docs/users_guide/geomorph.md#斜面クリープf_creep)(`creep_diagratio`)、
  [乾式斜面侵食](../../docs/users_guide/geomorph.md#乾式斜面侵食f_splash)(`spl_diagratio`)、
  [解説 §2](../../docs/users_guide/sediment.md#2-斜面クリープf_creep)、
  [斜めの配分比 d の決め方](../../docs/users_guide/diagratio.md)
- developer.md §96(9 点化の設計・実装・検証の記録)、§16.6(壁際の振り替えの規則)
- [test/creep](../creep/README.md)(クリープの解析解)、[test/splashsat](../splashsat/README.md)(壁際の曲率)、
  [test/splashlc](../splashlc/README.md)(曲率の相関長)

## 参考文献

[^patra06]: Patra, M. and Karttunen, M. (2006): Stencils with isotropic discretization error for differential operators. *Numer. Methods Partial Differ. Equ.*, 22(4), 936–953. doi:10.1002/num.20129(離散化誤差の最低次が等方なステンシル。書誌と要旨で確認。ENC の配分則で d = 1/3 になることは developer.md §96 の修正方程式による)
