# test/bedfines — 河床の細粒分の帳簿(f_bedfines)

[English](en/README.md)

掃流砂と浮遊砂を重ねる計算で、河床のうち浮遊砂として動く細粒分の厚さ $`s_f`$ を帳簿づけし、巻き上げをその在庫に
限り、細粒分を掃流砂と一緒に動かす(等移動度)仕組みを確かめる検定です。閉じた箱のダムブレイクで、帳簿なしの計算
との一致、固体と細粒分の総量の保存、粗粒だけの河床で浮遊砂が出ないことを、直線水路で、給砂した細粒分の在庫と
容量給砂の入口の固定を判定します。モデルは[土砂・地形変化](../../docs/users_guide/geomorph.md)の「河床の細粒分の
帳簿(f_bedfines)」にあります。

細粒 100 % の構成は帳簿なしの計算と保存ファイルの全バイトが一致し、閉じた箱の固体総量の残差は 0、細粒分の残差は
2.2e-14 m³ です。粗粒の水路に給砂した細粒分の在庫は堆積の厚さと 2.9e-13 m まで等しく、容量給砂の入口の河床高と
在庫は厳密に動きません。

## 構成

![配置図: 閉じた箱の平面と断面、1 セルの帳簿の模式、直線水路の平面と土層厚の縦断](figs/setup.png)

**図 1** (a) 閉じた箱の平面。静水に円形コサインの水塊を置きます(等値線は初期の水深)。(b) 箱の中心を通る断面。
(c) 1 セルの帳簿の模式。土層厚 $`s_d`$ のうち $`s_f`$ が細粒分で、巻き上げ E と沈降 D は $`s_f`$ とだけ交換し、掃流砂は
供給側のセルの組成 $`ff`$ で細粒分を運びます。$`s_f`$ は柱の厚さの内訳で、層序は持ちません。(d) 直線水路の平面と境界。
(e) 水路の土層厚 $`s_{d0}`$ と初期の在庫 $`s_{f0}`$ の縦断。bfeed では下流端のランプ(列 51〜54)で $`s_{d0}`$ が交換層厚
$`L_a`$ = 10 m より薄くなります。

| 項目 | 箱(off・all・mix・coarse・rt1 → rt2) | 水路(feed・bfeed) |
|---|---|---|
| 領域・格子 | 101 m × 101 m、101 × 101 セル(Δx = 1 m)。四辺は壁 | 60 m × 20 m、60 × 20 セル(Δx = 1 m)。幅 10 セル(行 6〜15)の水路の両側は河床より 2 m 高い乾いた河岸 |
| 地形 | 平坦(z0 = 0) | 勾配 0.002(西が高い) |
| 初期 | 静水 h0 = 0.5 m に水塊(半径 15 m、中心で +1.0 m) | 水路に水深 0.3 m |
| 境界 | 閉じた系(流入・流出なし) | 西端の行 6〜15 から区間流入 Q = 1.7 m³/s、東辺は自由流出 |
| 土層 | $`s_{d0}`$ = 10 m 一様 | feed: 列 1〜5 と 55〜60 が 0(非侵食)、列 25〜50 が 10 m、間は線形。bfeed: 列 1〜50 が 10 m、51〜54 が 8・6・4・2 m、55〜60 が 0 |
| 浮遊砂 | 粒径 0.2 mm(沈降速度は Rubey 式[^rubey33]で 2.528 cm/s)、簡易式 esa = 1e-4、τ*c = 0.05、β = 1 | 同左(bfeed は τ*c = 100 で巻き上げなし) |
| 掃流砂 | mix・coarse・rt: 芦田・道上式[^ashida72]、粒径 2 mm、τ*c = 0.05、1 更新の河床変動の上限 0.01 m | bfeed: 同左、上限 0.005 m、容量給砂 |
| 空隙率・粗度 | λ = 0.4、Manning n = 0.03 | 同左 |
| 時間 | Δt = 0.1 s、8 s(rt1 は 0〜4 s、rt2 は 4〜8 s) | Δt = 0.05 s。feed 1,800 s(10 分ごとに出力)、bfeed 600 s |

| 構成 | 設定 | 判定 |
|---|---|---|
| off | 浮遊砂のみ、帳簿なし(f_bedfines = 0。[test/suspend](../suspend/README.md) と同じ箱) | all の比較の相手、Sf を出力しない (5) |
| all | 浮遊砂のみ、帳簿あり、細粒 100 %(fines_frac0 = 1、$`L_a`$ = 0.01 m) | state.dat が off とバイト一致、$`s_f = s_d`$ (1) |
| mix | 掃流砂+浮遊砂、細粒 50 %(fines_frac0 = 0.5、$`L_a`$ = 0.05 m) | 在庫の範囲、固体総量と細粒分の保存、細粒分が浮遊砂に出る、河床が動く (2a)〜(2e) |
| coarse | mix の河床を粗粒だけに(fines_frac0 = 0) | $`h_s`$・$`s_f`$ が厳密に 0 のまま河床が動く (3) |
| rt1 → rt2 | mix を 4 s で保存して再開 | 保存ファイルが mix とバイト一致 |
| feed | 水路、粗粒だけの河床(fines_frac0 = 0、$`L_a`$ = 0.01 m)、浮遊砂のみ、流入に細粒分の濃度 0.002 | 河床が初期より下がらない、在庫 = 堆積 (4a)〜(4c) |
| bfeed | 水路、細粒 50 %($`L_a`$ = 10 m)、掃流砂だけが動く、上流端まで可動、容量給砂(fluv_bcfeed = 1) | 入口の $`z`$ と $`s_f`$ が固定、在庫の範囲、河床と在庫が動く (6a)〜(6d) |

水路の入力(`zinit.txt`・`hinit.txt`・`sdinit.txt`・`sdfeed.txt`)は `Run.sh` が最初に `make_init.py` で作ります(追跡外)。

## 理論

**帳簿。** 各セルは土層厚 $`s_d`$ のうち細粒分の厚さ $`s_f`$ を持ち、$`0 \le s_f \le s_d`$ を保ちます。初期値は
$`s_{f0}`$ = fines_frac0 × $`s_{d0}`$ です。鉛直の層序は持たず、$`s_f`$ は柱の合計です。巻き上げに使える割合
(利用可能率)は、数値的な混合厚 $`L_a`$(fines_la)で決めます。2 成分の帳簿と利用可能率の形は ENCflow 独自の簡略化です。

```math
f = \min\left(1,\ \frac{s_f}{L_a}\right)
```

**浮遊砂との交換。** 浮遊砂の交換式([土砂輸送の解説](../../docs/users_guide/sediment.md) §4。この検定は簡易式
$`C_{eq} = \mathrm{esa}\,(\tau_*/\tau_{*c} - 1)`$)の巻き上げに $`f`$ を掛け、巻き上げは在庫を超えません(morfac = 1)。

```math
\Delta h_s = w_f\left(f\,C_{eq} - \beta\,C\right)\Delta t,
\qquad
\Delta h_s \le (1-\lambda)\,s_f,
\qquad
\Delta z = \Delta s_d = \Delta s_f = -\frac{\Delta h_s}{1-\lambda}
```

巻き上げも沈降も細粒分なので、粗粒分 $`s_d - s_f`$ は変わりません。

**掃流砂への同伴(等移動度)。** セル $`i`$ から出る掃流砂のうち細粒分の割合 $`ff_i`$ は、交換層の組成 $`f`$ から
始めて、細粒分の流出が $`s_f`$ を、粗粒分の流出が $`s_d - s_f`$ を超えない範囲に入れます($`t_{out}`$ はこの更新で
セルから出る掃流砂の厚さ。$`s_f = 0`$ なら $`ff_i = 0`$)。各エッジの掃流砂は供給側のセルの組成で細粒分を運びます。

```math
ff_i = \min\left[1,\ \max\left(1 - \frac{s_d - s_f}{t_{out}},\ \min\left(f,\ \frac{s_f}{t_{out}}\right)\right)\right],
\qquad
\Delta s_{f,i} = \frac{\Delta t}{(1-\lambda)A}\left(\sum_{n \to i} ff_n\,Q_{n\to i} - ff_i \sum_{i \to n} Q_{i\to n}\right)
```

河床高は従来どおり全量の流砂で $`\Delta z_i = \Delta t\,(\sum Q_{n\to i} - \sum Q_{i\to n})/((1-\lambda)A)`$ です。開境界からの
流入(容量給砂)は受け手のセル自身の $`ff_i`$ で入ります。容量給砂は入口のセルの正味の流出を補うので、入口では
$`z`$ も $`s_f`$ も変わりません。

**保存則。** 閉じた箱では浮遊砂の移流は総量を変えません。交換の式からセルごとに $`\Delta h_s + (1-\lambda)\Delta z = 0`$ と
$`\Delta h_s + (1-\lambda)\Delta s_f = 0`$ が成り立ち、掃流砂はエッジの両側に同じ量(細粒分も同じ $`ff`$)を足し引き
します。初期の浮遊砂は 0 なので、丸めを除いて次が成り立ちます。

```math
\sum h_s + (1-\lambda)\sum\left(z - z_0\right) = 0,
\qquad
\sum h_s + (1-\lambda)\sum\left(s_f - s_{f0}\right) = 0
```

**特別な場合。** 構成ごとに、次の性質が式から決まります。
- all($`s_f = s_d = 10`$ m ≥ $`L_a`$): $`f = 1`$ で、在庫による上限は土層厚による上限と同じ値になります。計算は帳簿
  なしと同じ演算になり、結果はバイト単位で一致します。
- mix($`s_f`$ = 5 m ≫ $`L_a`$ = 0.05 m): $`f = 1`$ なので掃流砂の $`ff`$ も 1 で、掃流砂も細粒分だけを運びます。
  粗粒分 $`s_d - s_f`$ = 5 m は動かず、$`\Delta s_f = \Delta z`$ です。
- coarse($`s_f = 0`$): $`f = 0`$ で巻き上げがなく $`h_s`$ は 0 のまま、$`ff = 0`$ で $`s_f`$ も 0 のままです。
- feed: 粗粒の河床から巻き上がるのは積もった細粒分だけなので、河床は初期より下がらず、$`s_f = z - z_0`$ です。
- bfeed: 巻き上げがなく($`\tau_{*c}`$ = 100)、$`s_{d0}`$ = 10 m の区間では $`ff \approx s_{f0}/L_a`$ = 0.5 なので
  $`\Delta s_f \approx 0.5\,\Delta z`$ が見込めます(判定はしない)。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`s_d`$ | 土層厚(可動層。出力 Sd) | m |
| $`s_f`$、$`s_{f0}`$ | 細粒分の厚さ(在庫。出力 Sf)、その初期値 | m |
| $`L_a`$ | 交換層厚(fines_la) | m |
| $`f`$ | 巻き上げの利用可能率 | − |
| $`ff_i`$ | セル $`i`$ の掃流砂の流出に占める細粒分の割合 | − |
| $`h_s`$、$`C = h_s/h`$ | 浮遊砂の厚さ(水柱の固体の体積 / 面積)、濃度 | m、− |
| $`C_{eq}`$、$`w_f`$、$`\beta`$ | 平衡濃度、沈降速度、底面濃度係数 | −、m/s、− |
| $`\lambda`$ | 空隙率 | − |
| $`z`$、$`z_0`$ | 河床高、その初期値 | m |
| $`Q_{n\to i}`$ | エッジの掃流砂の体積流量(固体) | m³/s |
| $`t_{out}`$ | 1 回の更新でセルから出る掃流砂の厚さ | m |
| $`A`$ | セルの面積(1 m²) | m² |

## 判定

`Check_bedfines.py` は `save_<構成>/state.dat`($`z`$・$`s_d`$・$`h_s`$)と `save_<構成>/geomorph_fines.dat`($`s_f`$)を
読みます。和は全セル(箱 10,201 セル、水路 1,200 セル)の Python の `sum` で、$`\lambda`$ = 0.4、箱の $`z_0`$ = 0、
mix の $`s_{f0}`$ = 5 m です。単位は m・セルで、セルは 1 m² なので m³ と同じです。

**(1) all: 細粒 100 % は帳簿なしと同じ。** $`\max\lvert s_f - s_d\rvert < 10^{-12}`$。さらに `Run.sh` が
`save_all/state.dat` と `save_off/state.dat` を `cmp` で比べ、バイト一致を求めます。

**(2) mix: 閉じた箱の保存。** (2a)〜(2c) は次の不等式です。

```math
\min_{\text{全セル}}\left(s_f,\ s_d - s_f\right) > -10^{-12},
\qquad
\left|\sum h_s + (1-\lambda)\sum z\right| < 10^{-9},
\qquad
\left|\sum h_s + (1-\lambda)\sum\left(s_f - s_{f0}\right)\right| < 10^{-9}
```

(2d) 細粒分が浮遊砂に出ている: $`\sum (s_f - s_{f0}) < -10^{-6}`$ かつ $`\max h_s > 10^{-6}`$。(2e) 河床が動いている:
$`\max\lvert z\rvert > 10^{-6}`$。

**(3) coarse: 粗粒だけなら浮遊砂は出ない。** $`\max\lvert h_s\rvert = 0`$ かつ $`\max\lvert s_f\rvert = 0`$(厳密に 0)、
かつ $`\max\lvert z\rvert > 10^{-6}`$。

**(4) feed: 在庫 = 堆積。** (4a) $`\min (z - z_0) > -10^{-12}`$、(4b) $`\max\lvert s_f - (z - z_0)\rvert < 10^{-9}`$、
(4c) $`\max s_f > 10^{-6}`$。$`z_0`$ は `make_init.py` の地形です。

**(5) 帳簿なしは痕跡を残さない。** `result_off/` に `Sf*.txt` がなく、`result_all/` にはあること。

**(6) bfeed: 入口の固定と同伴。** 入口は列 $`i`$ = 1 の水路の行 6〜15、$`s_{f0} = 0.5\,s_{d0}`$($`s_{d0}`$ は `sdfeed.txt`)です。

```math
\max_{\text{入口}}\left|z - z_0\right| < 10^{-9},
\qquad
\max_{\text{入口}}\left|s_f - s_{f0}\right| < 10^{-9},
\qquad
\min_{\text{全セル}}\left(s_f,\ s_d - s_f\right) > -10^{-12}
```

が (6a)〜(6c) で、(6d) は $`\max\lvert z - z_0\rvert > 10^{-6}`$ かつ $`\max\lvert s_f - s_{f0}\rvert > 10^{-6}`$ です。

**再開。** `Run.sh` が rt1 → rt2 で再開した `save_rt/` の `state.dat`・`geomorph_fines.dat` を、通しの mix の保存と `cmp` で
比べ、バイト一致を求めます。reference との比較はしません。

## 結果

![結果: 箱の中心の行の河床と在庫の変化、箱の固体と細粒分の収支、feed の在庫と堆積、bfeed の河床と在庫の変化](figs/result.png)

**図 2** (a) 箱の中心の行(j = 51)の 8 s の $`\Delta z`$ と mix の $`\Delta s_f`$。all の破線は off と重なり、mix の丸は
mix の線に乗ります。(b) 箱の総量。棒は構成ごとの $`\sum h_s`$・$`(1-\lambda)\sum(z - z_0)`$・$`(1-\lambda)\sum(s_f - s_{f0})`$
で、mix の残差が判定 (2b)・(2c) の値です。(c) feed の在庫 $`s_f`$(10・20・30 分)と 30 分の $`z - z_0`$。水路の 10 行の
平均で、10・20 分は出力の 0.1 mm の丸めを含みます。(d) bfeed の 10 分の $`\Delta z`$ と $`\Delta s_f`$(水路の 10 行の平均)。
破線は $`0.5\,\Delta z`$、黄色は下流端のランプ、斜線は土層厚 0 の列です。

| 項目 | 構成 | 値 | しきい値 |
|---|---|---|---|
| (1) | all | $`\max\lvert s_f - s_d\rvert`$ = 0.00e+00、state.dat が off とバイト一致 | < 1e-12 |
| (2a) | mix | $`\min(s_f, s_d - s_f)`$ = 5.00e+00 m($`s_f`$ の最小 4.9975 m) | > −1e-12 |
| (2b) | mix | 固体総量の残差 0.00e+00 | < 1e-9 |
| (2c) | mix | 細粒分の残差 2.15e-14 | < 1e-9 |
| (2d) | mix | $`\sum(s_f - s_{f0})`$ = −1.474 m・セル、$`\max h_s`$ = 4.908e-4 m | < −1e-6、> 1e-6 |
| (2e) | mix | $`\max\lvert z\rvert`$ = 2.483e-3 m | > 1e-6 |
| (3) | coarse | $`\max\lvert h_s\rvert`$ = 0、$`\max\lvert s_f\rvert`$ = 0、$`\max\lvert z\rvert`$ = 1.534e-3 m | = 0、= 0、> 1e-6 |
| (4a) | feed | $`\min(z - z_0)`$ = 0.00e+00 | > −1e-12 |
| (4b) | feed | $`\max\lvert s_f - (z - z_0)\rvert`$ = 2.88e-13 m | < 1e-9 |
| (4c) | feed | $`\max s_f`$ = 5.869e-3 m | > 1e-6 |
| (5) | off・all | `result_off/Sf*` 0 個、`result_all/Sf*` 3 個 | 0 個、1 個以上 |
| (6a)・(6b) | bfeed | 入口の $`\max\lvert z - z_0\rvert`$ = 0.00e+00、$`\max\lvert s_f - s_{f0}\rvert`$ = 0.00e+00 | < 1e-9 |
| (6c) | bfeed | $`\min(s_f, s_d - s_f)`$ = 0.00e+00(土層厚 0 のセル) | > −1e-12 |
| (6d) | bfeed | $`\max\lvert z - z_0\rvert`$ = 1.837e-2 m、$`\max\lvert s_f - s_{f0}\rvert`$ = 2.755e-2 m | > 1e-6 |
| 再開 | rt1 → rt2 | state.dat・geomorph_fines.dat が mix とバイト一致 | バイト一致 |

- **箱。** off と all は河床と浮遊砂が全セルで同じ値で、$`\sum h_s`$ = 0.8849 m³ が $`(1-\lambda)\sum z`$ = −0.8849 m³ と釣り合い
  ます。mix では侵食が −1.487 m・セル、堆積が +0.013 m・セルで、削られた分が $`\sum h_s`$ = 0.8844 m³ として水中にあります。
- **mix は組成の分配を試していない。** 理論の特別な場合のとおり $`f = 1`$ で、粗粒分 $`s_d - s_f`$ は全セルで 5 m から
  2.3e-14 m 以内、$`\lvert \Delta s_f - \Delta z\rvert`$ は 7.3e-15 m 以内です。細粒分の保存 (2c) は固体総量 (2b) と同じ
  収支になり、0 < $`ff`$ < 1 の分配は bfeed だけが通ります。
- **coarse。** 掃流砂は箱の中で土砂を動かすだけで、侵食 −0.320 m・セルと堆積 +0.320 m・セルが釣り合います(判定はしない)。
- **feed。** 細粒分は非侵食の列(土層厚 0)にも積もり、在庫は入口の 5.84 mm から出口の 3.58 mm へ下流ほど薄くなります
  (水路の 10 行の平均)。在庫の総量は 10・20・30 分で 2.487・3.052・3.082 m・セル(出力の Sf から)で、最後の 10 分の
  増加は 1 % です。在庫は $`L_a`$ = 10 mm より薄いので、再浮上の利用可能率は $`f \le`$ 0.59 です。
- **bfeed の一様区間。** 入口は厳密に動かず、列 4〜50 の $`\lvert\Delta z\rvert`$ > 0.1 mm のセルでは
  $`\Delta s_f/\Delta z`$ = 0.488〜0.500 で、見込みの 0.5 に近い値です。水路は下流ほど下がり(列 50 で −5.9 mm)、失った
  土砂 $`(1-\lambda)\sum(z - z_0)`$ = −1.014361519 m³ は、ログの台帳の開境界からの正味の流出 1.014361519 m³ と全桁一致します。
- **bfeed の下流端のランプ(判定していない)。** 列 51〜54 は $`s_{d0}`$ = 8〜2 m が $`L_a`$ = 10 m より薄く、
  $`ff = s_f/L_a`$ = 0.4〜0.1 が組成 $`s_f/s_d`$ = 0.5 より小さくなります。出る掃流砂は河床より細粒分が少なく、
  $`\Delta z`$ = −4.9〜−18.4 mm で削られながら $`\Delta s_f`$ = +24.0〜+27.5 mm と細粒分が増えます($`s_f/s_d`$ は最大
  0.518)。土層厚 0 の列 55〜60 には細粒分 10.3 % の土砂が 0.022〜0.024 mm 積もります。(6d) の最大値はこのランプの
  セルの値で、(6d) は動いたかだけを見るので、この偏りを捉えません。

## 限界

- 帳簿は層序を持たず、粗粒が厚く積もって埋没した細粒分も利用可能として扱います。掃流砂への同伴は等移動度の仮定で、
  粒径による選択はなく、粗粒側は 1 粒径です。
- $`f = \min(1, s_f/L_a)`$ は土層厚ではなく $`L_a`$ で割るので、$`s_d < L_a`$ のセル(岩盤の上の薄い土層など)では
  巻き上げも掃流砂の細粒分も組成 $`s_f/s_d`$ より少なく見積もられ、細粒分が残ります(bfeed のランプ)。結果は $`L_a`$ に
  依存します。一般の混合粒径との違いは developer.md §122.5 にあります。
- mix は $`f = 1`$ で、閉じた箱の判定は組成の分配(0 < $`ff`$ < 1)を確かめていません。bfeed も分配の値
  ($`\Delta s_f \approx ff\,\Delta z`$)は判定せず、動いたかだけを見ます。
- 輸送の解析解とは比べず、保存則・不変条件・特別な場合だけを判定します。浮遊砂の交換式の平衡と適応は
  [test/suspend](../suspend/README.md)、掃流砂と河床変動は [test/fluvial](../fluvial/README.md)、容量給砂の台帳は
  [test/sedfeed](../sedfeed/README.md)、粒径階を持つ混合粒径は [test/bedmix](../bedmix/README.md) で確かめます。
- 側岸侵食・崩落・斜面浸食(f_wash)の細粒分の扱いは、このケースでは通りません。
- 時間は短く(箱 8 s、水路 10〜30 分)、地形の倍率(morfac)は 1 です。帳簿を使う長い計算は
  [examples/meander](../../examples/meander/README.md)(param_fixsuspfines.txt)と [examples/delta](../../examples/delta/README.md)
  にあります。

## 実行

```
make
./Run.sh            # 逐次(8 回の計算。1 スレッドで約 2 分以下)
./Run_MPI.sh 2      # MPI(N ランク。既定 2)
python3 Fig.py      # 図 1・図 2 を figs/ に(英語版は python3 Fig.py en で en/figs/ に)
```

reference との比較はなく、`Check_bedfines.py` と `Run.sh` の 2 つの `cmp`(all と off、再開と通し)が合否を決めます。
`Run.sh` は終了時の保存を `save_<構成>_serial/` に写し、`Run_MPI.sh` は MPI の `state.dat`・`geomorph_fines.dat` が
それとバイト一致するかも見ます。ログの `WARNING: geomorph:` の行は台帳の報告で、エラーではありません(掃流砂に同伴した
細粒分の累計、bfeed の供給量制限の回数と容量給砂の量)。Run.sh に入れていない計算: 厳密フラグのビルドで逐次と MPI
(np = 2, 4)の 6 構成の保存がバイト一致し、-fcheck=all の np = 2 が完走し(feed は 300 s に縮めて。developer.md §84.10)、
既定のビルドでも np = 2, 4 の 8 構成の Log が逐次とバイト一致した記録があります(§68.39)。

| ファイル | 内容 |
|---|---|
| `make_init.py` | 水路の地形(`zinit.txt`)・初期水深(`hinit.txt`)・土層厚(`sdinit.txt`・`sdfeed.txt`)を作る。水路の行と土層厚の式を `Check_bedfines.py`・`Fig.py` と共有 |
| `param_off.txt` ほか 7 つ | 各構成のパラメータ |
| `Run.sh`・`Run_MPI.sh` | 入力を作り、8 回の計算・判定・`cmp` |
| `Check_bedfines.py` | 判定 (1)〜(6) |
| `Fig.py` | 図 1・図 2 |
| `result_<構成>/` | H・Z・Sd(帳簿ありは Sf も)の出力。箱は 0 s と 8 s、feed は 10 分ごと、bfeed は 0 分と 10 分 |
| `save_<構成>/` | 終了時の状態(`state.dat`、帳簿ありは `geomorph_fines.dat`)。`save_rt/` は rt1 → rt2 の保存 |

## 関連文書

- [土砂・地形変化](../../docs/users_guide/geomorph.md) — 「河床の細粒分の帳簿(f_bedfines)」の使い方とパラメータ
  `f_bedfines`・`fines_la`・`fines_frac0`
- [土砂輸送の解説](../../docs/users_guide/sediment.md) §4(浮遊砂の交換式)、§8(パラメータと既定値の根拠)
- developer.md §84.10(帳簿の設計と検証)、§122.5(混合粒径の利用可能率との違い)
- docs/meander_plan.md §3.6c(帳簿の設計の検討)
- [test/suspend](../suspend/README.md)・[test/fluvial](../fluvial/README.md)・[test/sedfeed](../sedfeed/README.md)・
  [test/bedmix](../bedmix/README.md)・[test/fixation](../fixation/README.md)

## 参考文献

[^ashida72]: 芦田和男・道上正規 (1972): 移動床流れの抵抗と掃流砂量に関する基礎的研究. 土木学会論文報告集, 206, 59–69. doi:10.2208/jscej1969.1972.206_59
[^rubey33]: Rubey, W. W. (1933): Settling velocities of gravel, sand, and silt particles. *Am. J. Sci.*, 25, 325–338.
