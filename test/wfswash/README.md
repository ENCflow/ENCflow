# test/wfswash — 遡上域の輸送(f_wfswash): 汀線の面の岸沖・沿岸の経験式、平衡勾配、遡上の上限、保存

[English](en/README.md)

位相平均の波浪場(`fn_wavefield`)は汀線の手前で止まるので、`f_wfswash = 1` は汀線の面(湿ったセルと、地盤の高い乾いた
セルの間)に、遡上の 1 周期で積分した正味の輸送の経験式を与えます(岸沖は Larson ら 2004 の式 (8)、沿岸は Larson & Wamsley
2007 の式 (4)、遡上高は Stockdon ら 2006 の式 (19) の振れ幅の部分)。この検定は、南北の汀線と 45° の汀線で 1 回の地形更新の量を、
`Check_wfswash.py` が初期の地形と波高から同じ式で独立に組み立てた値と倍精度で比べ、平衡勾配へ向かう振る舞い、遡上の上限、
沿岸の総量、崖の前で動かないこと、閉じた海盆の土砂の保存、再開のバイト一致、不正な設定の停止を確かめます。reference は持ちません。
仕組みは[沿岸の波浪場](../../docs/users_guide/wavefield.md#遡上域の輸送f_wfswash)の章と[解説](../../docs/users_guide/wavefield_models.md#9-遡上域の輸送f_wfswash) §9 にあります。

1 回の更新の量は、南北の汀線で相対 4.9e-15、45° の汀線でセルごとに 2.6e-7 以内(角の近くの 6 セル以外は 7.3e-15 以下)で式と合い、45° の
汀線の単位長さあたりの量は軸に沿う汀線と同じ式の値と相対 5.57e-9 で合います。平衡より緩い前浜(面の勾配 0.025)は 0.0491 へ、
急な前浜(0.15)は 0.1240 へ、平衡勾配 0.1 を越えずに近づき、斜め入射の北への総量は式の $`Q_l T`$ と相対 1.6e-6 で合います。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 4 種類の前浜の断面と汀線の近くの拡大・obl と cliff の平面・diag の平面・flow の波高の時系列](figs/setup.webp)

**図 1** 配置。(a) 断面(行 0。南北に一様。陸側は切って表示)。4 種類の前浜で、西の辺から波が入り、汀線は列 44(湿ったセル)と
列 45(乾いたセル)の間の面です。行・列の番号は `Check_wfswash.py` と同じ 0 始まり(行 0 が北の端)です。(b) 汀線の近く。破線は
汀線のセルの水位(η = 0)から遡上高 R(露出度 E = 1)だけ上の遡上の上限です。mild は平衡より緩いので岸向き、eq は平衡で 0、
steep は急なので沖向き、cliff は崖の上端が遡上の上限より高いので流束がありません。(c) obl・cliff の平面(16 行)。20° の斜め入射で、
北半分(行 0〜7)に増えた体積と、中央の行 6〜9 の変化を判定します。(d) diag の平面。勾配 1/40 の海浜を 45° 回し、北西から
入射します。黄色が単位長さあたりの量を判定する窓(乾いたセル i + j = 65 の i = 10〜49)です。(e) flow の沖の波高の時系列と、
再開の往復(rt1 → rt2)の分割の時刻です。

| 項目 | 値 |
|---|---|
| 領域 | 60 列 × 8 行(rate・eq・mild・steep・flow)、60 列 × 16 行(obl・cliff)、60 × 60(diag)。Δx = Δy = 5 m。西が沖、東が陸(diag は北西が沖) |
| 地形 | `make_z.py` が書く `z_*.txt`。mild は一様勾配 1/40($`z_i = (i - 44.5)/8`$。汀線のセル −0.0625 m、乾いたセル +0.0625 m)。eq は前浜(i ≥ 41)を 0.1(1 セル 0.5 m)、沖を 1/40。steep は前浜を 0.15。cliff は eq の陸側(i ≥ 45)を崖(上端 2.0 m、その先 0.5 m/セル)。diag は 1/40 の海浜を 45° 回したもの |
| 水と流れ | 静水面 0 で静止(`f_htype = 2`)。流れの境界は西が長波放射、南北が側方 Neumann(diag は西・北が長波放射)、flow は四辺が壁 |
| 波 | 不規則波 $`H_{m0}`$ = 1 m、T = 8 s、単一方向(`wf_spread = 0`)。向きは 0°(直角入射)、obl・cliff は 20°、diag は 315°。`wf_bc_side` は西が入射、東が吸収、南北が側方 Neumann(diag は西・北が入射、東・南が吸収)。flow 以外は `wf_flow = 0`(波は流れに作用せず、静水面のまま) |
| flow の波 | 波高の時系列 0.8 → 1.2 m(30 分。図 1 (e))、向き 20°・方向分散 20°、波→流れ `wf_flow = 2`、ローラーあり |
| 遡上域の輸送 | `f_wfswash = 1`、`wfswash_tanbe = 0.1`。$`K_c`$ = 1.6e-3、$`K_l = K_c`$、$`\phi_m`$ = 30°(既定) |
| 掃流砂・浮遊砂 | `f_wfsed = 1`(前提)。掃流砂は `f_qbform = 2` の MPM[^mpm48]で、粒径 0.2 mm、空隙率 0.4。flow 以外は `fluv_tausc = 100` で掃流砂を止め、遡上域の輸送だけを見る。flow は `fluv_tausc = 0.05` と浮遊砂(`f_suspend = 1`、0.2 mm) |
| 地形の更新 | `dt_geomorph = 5` s。morfac は eq・mild・steep が 10、flow が 5、ほかは 1 |
| 時間 | dt = 0.25 s(沖が最も深い steep の 7.9 m で Courant 数 0.44。0.5 s = 0.88 では、地形の更新が汀線で作る小さな長波が沖の境界で育って計算が止まる。Run.sh に入れていない計算、developer.md §90.21)。rate・diag は 5 s(更新 1 回)、eq・obl・cliff は 600 s、mild・steep・flow は 1800 s |
| 出力 | `save_*/state.dat`(終了時の z・h・浮遊砂の体積 $`h_s`$。倍精度)、`result_*/` の初期の波高 Wh・水深 H・平均波向 Wa(単精度の bil) |

構成は 8 本と、再開の往復・不正な設定です(判定の項目の番号は判定の節のもの)。

| 構成 | 地形・波 | 時間 | 確かめること | 判定の項目 |
|---|---|---|---|---|
| rate | mild、0° | 5 s(更新 1 回) | 1 回の更新の量が式と合う | 1 |
| diag | 1/40 を 45° 回した 60 × 60、315° | 5 s(更新 1 回) | 汀線の向きによらない | 2 |
| eq | eq(前浜 0.1)、0° | 600 s × morfac 10 | 平衡勾配では変わらない | 3 |
| mild | mild、0° | 1800 s × morfac 10 | 岸向きの積み上げ(バーム)と遡上の上限 | 4 |
| steep | steep(前浜 0.15)、0° | 1800 s × morfac 10 | 沖向き(前浜が削れて緩む) | 5 |
| obl | eq、20°、16 行 | 600 s | 沿岸の総量が式と合う | 6 |
| cliff | cliff、20°、16 行 | 600 s | 遡上域のない汀線(崖の前)は動かない | 7 |
| flow | mild、閉じた海盆、波高の時系列、波→流れ・掃流砂・浮遊砂 | 1800 s × morfac 5 | 連成での土砂の保存と遡上の上限 | 8 |
| rt1 → rt2 | flow を 930 s で保存して再開 | 1800 s | 通し計算とバイト一致 | 9 |
| bad1〜bad4 | `f_wfsed` なし、`wfswash_tanbe` なし、`wfswash_tanbe = 0.6`(≥ tanφ_m)、`f_wfswash = 2` | — | 停止する | 10 |

## 理論

**遡上高(Stockdon ら 2006 の式 (19) の振れ幅)。** Stockdon ら[^stockdon06]の 2 % 超過の遡上 $`R_2 = 1.1(\langle\eta\rangle + S/2)`$ の
うち、setup $`\langle\eta\rangle`$ は流れが解いて汀線のセルの水位 $`\eta_w`$ に入るので、振れ幅の部分だけを $`\eta_w`$ から測ります。

```math
R = 1.1\,\frac{S}{2},\qquad S = \sqrt{H_0 L_0\left(0.563\,\beta^2 + 0.004\right)},\qquad H_0 = E\,H_{inc},\qquad L_0 = \frac{g T^2}{2\pi}
```

β は汀線のセルの中央差分の勾配の大きさ(0.9 tanφ_m で頭打ち)、$`H_{inc}`$ は沖の境界の入射波高(深海へ逆算しない)、T は代表
周期です。この検定では $`L_0`$ = 99.82 m で、mild の β = 0.025 なら R = 0.3625 m、eq の 0.1 なら 0.5392 m、steep の 0.15 なら
0.7094 m、cliff の 0.275 なら 1.186 m です。

**露出度(ENCflow 独自)。** 波が届きにくい汀線で遡上を小さくするため、汀線のセルの ±2 セルの波浪セルの波高と飽和した波高の比の
最大を $`H_0`$ に掛けます。

```math
E = \min\left[1,\ \max_{-2 \le a,\,b \le 2}\frac{H_{i+a,\,j+b}}{\min\left(H_{inc},\ \gamma_s\,h_{i+a,\,j+b}\right)}\right],\qquad \gamma_s = \sqrt{2}\,\gamma_{max}
```

開けた海浜では砕波帯の波高が $`\gamma_s h`$ で飽和するので E = 1 です(この検定のどの構成でも E = 1)。

**岸沖(Larson ら 2004 の式 (8))。** 摩擦のない弾道の遡上の上で、流速の 3 乗に比例する掃流の輸送を遡上の 1 周期で積分した正味の
輸送です(Larson ら[^larson04]。正 = 沖向き、かさ体積の単位幅)。

```math
q_c = K_c\, 2\sqrt{2g}\, R^{3/2}\left(1 - \frac{z}{R}\right)^2 \frac{\tan\phi_m}{\tan^2\phi_m - \tan^2\beta}\,(\tan\beta - \tan\beta_e)
```

z は乾いたセルの地盤の汀線のセルの水位からの高さ $`z = \max(z_d - \eta_w, 0)`$ で、z ≥ R なら流束はありません(堆積は
$`\eta_w + R`$ を越えない)。tanβ は面の両側のセルの中央差分の勾配の平均 G の大きさです。前浜が平衡より緩い(tanβ < tanβ_e)と
岸向き、急だと沖向き、平衡勾配で 0 です。mild の汀線(z = 0.0625 m、tanβ = 0.025)では $`q_c`$ = −2.756×10⁻⁴ m²/s です。
Larson らは R を Mayer & Kriebel(1994)[^mk94]・Hunt(1959)[^hunt59]の式(有義波高)で求めて $`K_c`$ を較正しており、Stockdon らの
振れ幅と組むのは ENCflow 独自の組み合わせです。

**格子への当てはめ(ENCflow 独自)。** 汀線のセル w は 4 近傍に地盤の高い乾いたセル d を持つ湿ったセルです。流束は 4 近傍の
面 k(w → d)だけに置き、$`\hat{n} = G/\lvert G\rvert`$(陸向き)の面の向き $`\hat{e}_k`$ への射影とセルの辺の長さ $`\ell_k`$ を
掛けます(x 法線の面は Δy、y 法線の面は Δx)。

```math
F_k = -q_c\,(\hat{n}\cdot\hat{e}_k)\,\ell_k\quad(\hat{n}\cdot\hat{e}_k > 0),\qquad \Delta z_d = \frac{F_k\,\Delta t}{\Delta x\,\Delta y},\qquad \Delta z_w = -\Delta z_d
```

南北の汀線では $`\hat{n}\cdot\hat{e}_k = 1`$ なので $`\Delta z_d = -q_c\,\Delta t/\Delta x`$ です(項目 1)。45° の汀線(Δx = Δy)では、乾いた
セルが西と北の 2 面で湿ったセルに接し、どちらも $`\hat{n}\cdot\hat{e}_k = 1/\sqrt{2}`$ です。乾いたセル 1 つが汀線の長さ
$`\sqrt{2}\,\Delta x`$ を受け持つので、単位長さあたりの量は軸に沿う汀線と同じになります(項目 2)。

```math
\Delta z_d = 2\,\frac{-q_c\,(1/\sqrt{2})\,\Delta y\,\Delta t}{\Delta x\,\Delta y} = -\sqrt{2}\,\frac{q_c\,\Delta t}{\Delta x},\qquad
\frac{\Delta z_d\,\Delta x\,\Delta y}{\sqrt{2}\,\Delta x} = -q_c\,\Delta t
```

斜めの面も使うと、45° の汀線では斜めの面の一部(先のセルが 2 段上で遡上の届かない高さ)が 0 になるので、粗い格子で軸に沿う
汀線の $`1/\sqrt{2}`$ になります(developer.md §90.21)。モデルは陽解法の行き過ぎを防ぐため、岸向きの 1 面の堆積を遡上の上限までの
余裕で、両向きとも `fluv_dzmax` で縮めます(流量の段階なので保存則は保ちます)。

**沿岸(Larson & Wamsley 2007 の式 (4))。** 斜めの遡上の沿岸方向の初速 $`v_s = u_s\tan\theta`$(θ は汀線の法線と波向のなす角)で、
沿岸方向には重力の減速がありません。Larson & Wamsley[^lw07]の局所の輸送は、$`u_o = u_s\sqrt{1 - z/R}`$、
$`t_o/T = \sqrt{1 - z/R}`$、$`v_o = v_s`$ で $`u_o^2 v_o\,t_o/T = u_s^2 v_s (1 - z/R)^{3/2}`$ に比例します。$`z = x\tan\beta`$ として
遡上域の幅で積分した総量を汀線に沿って運びます。

```math
Q_l = K_l\,\frac{\tan\phi_m}{\tan^2\phi_m - \tan^2\beta}\,\frac{u_s^2\,v_s}{g}\,\frac{2}{5}\,\frac{R}{\tan\beta}\left[1 - \left(1 - \frac{W_s\tan\beta}{R}\right)^{5/2}\right],\qquad
W_s = \min\left(\frac{R}{\tan\beta},\ \Delta\right),\qquad u_s = \sqrt{2gR}
```

Δ = min(Δx, Δy) です。θ は汀線のセルの ±2 セルの波浪セルの $`H^2`$ 重みの平均波向と汀線の法線のなす角で、80° 以上なら沿岸の輸送は
ありません。モデルは汀線のセルにベクトル $`(Q_l/W)\,\hat{t}`$ を置き(W は帯の幅、ENCflow 独自)、両側のセルの平均の射影で 8 方向の
面に流します。汀線がまっすぐで波が一様なら、帯の断面を通る量は $`Q_l`$ で、南北の端で止まるので、北半分に増える体積は
$`-Q_l T`$ です(項目 6。$`Q_l < 0`$ が北向き)。沿岸のベクトルは、4 近傍の地盤の高い乾いたセルのどれかが遡上の届く高さ
($`z_d - \eta_w < R`$)の汀線のセルにだけ置くので、崖の前の汀線では動きません(項目 7)。

**平衡と保存。** $`q_c`$ は tanβ − tanβ_e に比例するので、eq(tanβ = tanβ_e、直角入射で θ = 0)は動きません(項目 3)。mild・steep
は前浜が平衡勾配へ向かい、越えないことは判定で確かめます(項目 4・5)。面の流束は隣り合う 2 セルの増減が打ち消すので総量を
保存し、flow では浮遊砂の台帳(水柱は水理時間、河床は × morfac)と合わせて次が保存されます(項目 8)。

```math
\mathrm{morfac}\sum_{\mathrm{cells}} h_s + (1 - \lambda)\sum_{\mathrm{cells}}\Delta z = 0
```

| 記号 | 意味 | 単位 |
|---|---|---|
| R、S | 遡上高(振れ幅の部分、汀線のセルの水位から)、遡上の振れ幅 | m |
| $`H_0`$、$`H_{inc}`$ | 遡上高に使う波高、沖の境界の入射波高(`wf_hm0`) | m |
| $`L_0`$、T | 深海の波長 $`gT^2/2\pi`$、代表周期(`wf_trep`) | m、s |
| β、tanβ、tanβ_e | 汀線のセルの勾配、面の両側の勾配の平均の大きさ、前浜の平衡勾配(`wfswash_tanbe`) | — |
| E | 露出度(ENCflow 独自) | — |
| $`\gamma_s`$、$`\gamma_{max}`$ | 飽和の比($`\sqrt{2}\gamma_{max}`$)、砕波の上限の比(`wf_gammax` = 0.6) | — |
| H、h | 波浪セルの有義波高、水深 | m |
| $`q_c`$ | 岸沖の正味の輸送(かさ体積、単位幅。正 = 沖向き) | m²/s |
| $`K_c`$、$`K_l`$、$`\phi_m`$ | 岸沖・沿岸の輸送係数(`wfswash_kc`・`wfswash_kl`)、動く粒子の摩擦角(`wfswash_phim`) | —、—、° |
| z、$`\eta_w`$ | 乾いたセルの地盤の汀線のセルの水位からの高さ、汀線のセルの水位 | m |
| $`\hat{n}`$、$`\hat{e}_k`$、$`\ell_k`$ | 陸向きの単位法線、面 k の向き、面 k の辺の長さ | —、—、m |
| $`F_k`$ | 面 k の流束(かさ体積、陸向きが正) | m³/s |
| $`\Delta z_d`$、$`\Delta z_w`$ | 乾いたセル・湿ったセルの地盤の変化(かさ) | m |
| Δt | 地形の更新の時間(`dt_geomorph` × morfac) | s |
| $`Q_l`$ | 遡上域の沿岸の総量(かさ。南向きが正) | m³/s |
| $`u_s`$、$`v_s`$ | 遡上の岸沖・沿岸方向の初速 | m/s |
| θ | 汀線の法線と平均波向のなす角 | ° |
| $`W_s`$、Δ | 積分する遡上域の幅、セルの辺の短い方 | m |
| $`h_s`$ | 浮遊砂の体積(セルの面積あたり。固体) | m |
| λ、morfac | 空隙率(`fluv_porosity` = 0.4)、地形の加速係数 | — |

## 判定

項目 1〜8 は `Check_wfswash.py`、9・10 は `Run.sh` が判定し、どれか 1 つでも外れると `Run.sh` が止まります(終了コード 1)。Δz は
終了時の `save_*/state.dat` の z と初期の `z_*.txt` の差、$`\Delta z^p`$ は初期の地形と初期の出力(`result_*/` の Wh・H。単精度)から
上の面の規則で組み立てた 1 回の更新の変化(かさ)です。汀線の湿ったセルは列 44、乾いたセルは列 45 です。

**1. rate。** 予測が 1 次元の式と合い($`\lvert \Delta z^p_{3,45} + q_c\,\Delta t/\Delta x\rvert < 10^{-15}`$)、向きが岸向き
($`\Delta z^p_{3,45} > 0`$、$`\Delta z^p_{3,44} < 0`$)で、予測が 0 でないセルの相対誤差と、それ以外のセルの変化が次を満たすこと。
$`q_c`$ は行 3 の汀線で、E は出力の波高から求めます。

```math
\max_{\Delta z^p \ne 0}\frac{\lvert \Delta z - \Delta z^p\rvert}{\lvert \Delta z^p\rvert} < 10^{-6},\qquad \max_{\Delta z^p = 0}\lvert\Delta z\rvert = 0
```

**2. diag。** 同じ相対誤差が 1e-6 未満、それ以外のセルの $`\max\lvert\Delta z\rvert`$ が 1e-9 m 未満(角の吸収境界の近くで、平均
波向が 315° から丸めの規模でずれて出る沿岸の流束を許す)、窓(乾いたセル i + j = 65、i = 10〜49 の 40 セル)の単位長さあたりの量が
次を満たすこと。$`q_c`$ は E = 1、tanβ = 1/40、z = $`z_{35,30}`$ = 0.0442 m で求めます。

```math
\left\lvert \frac{\sum_{\mathrm{window}}\Delta z\,\Delta x\,\Delta y}{40\sqrt{2}\,\Delta x\,(-q_c\,\Delta t)} - 1\right\rvert < 10^{-6}
```

**3. eq。** $`\max\lvert\Delta z\rvert`$ < 1e-12 m。

**4・5. mild・steep(共通)。** 移動量 $`V = \tfrac{1}{2}\sum\lvert\Delta z\rvert\,\Delta x\,\Delta y`$ > 1 m³、保存
$`\lvert\sum\Delta z\,\Delta x\,\Delta y\rvert < 10^{-9}\max(V, 1)`$ m³、汀線の 2 列(44・45)以外の $`\max\lvert\Delta z\rvert`$ < 1e-8 m、
行の差 $`\max_{j}\lvert\Delta z_{j,i} - \Delta z_{3,i}\rvert`$ < 1e-8 m(i = 44・45)、向き(mild は $`\Delta z_{3,45} > 0`$・
$`\Delta z_{3,44} < 0`$、steep は逆)、汀線の面の勾配 s(行 3 の列 44・45 の中央差分の勾配の平均の大きさ。初期 $`s_0`$、終了時
$`s_1`$)が平衡勾配へ向かって越えないこと。上限 1e-8 m は今の値に余裕を見た回帰の上限で、理論から出した値ではありません
(側方 Neumann の境界面の限界。[移流項のスキーム](../../docs/users_guide/advection.md) §4.4、developer.md §113.9)。

```math
\mathrm{mild}:\ s_0 < s_1 \le \tan\beta_e + 10^{-9},\qquad \mathrm{steep}:\ \tan\beta_e - 10^{-9} \le s_1 < s_0
```

mild はさらに、堆積の上端が遡上の上限の下で、隣の乾いたセルより高い(バーム)こと。$`\eta_w`$ は終了時の (3, 44) の z + h、R は
E = 1 と終了時の (3, 44) の勾配で求めます。

```math
z_{3,45} \le \max(\eta_w,\ 0) + R,\qquad z_{3,45} > z^0_{3,46}
```

**6. obl。** $`Q_l`$ を汀線のセル (7, 44) の初期の Wh・H・Wa から求め(T = 600 s)、北半分(行 0〜7)・南半分(行 8〜15)の体積の
変化を $`V_N`$・$`V_S`$ として、

```math
Q_l < 0,\quad V_N > 0,\qquad \left\lvert\frac{V_N}{-Q_l\,T} - 1\right\rvert < 10^{-4},\qquad \lvert V_N + V_S\rvert < 10^{-9}\ \mathrm{m^3},\qquad \max_{6 \le j \le 9}\lvert\Delta z\rvert < 10^{-5}\ \mathrm{m}
```

**7. cliff。** 崖の上端の汀線のセルの水位からの高さ $`z_r = z^0_{7,45} - (z^0_{7,44} + H_{7,44})`$(H は出力の水深)が R より高く、
同じ式なら $`\lvert Q_l\rvert T`$ > 1 m³ が働く斜め入射で、$`\max\lvert\Delta z\rvert`$ < 1e-12 m であること。

**8. flow。** 値がすべて有限、$`\sum\lvert\Delta z\rvert`$ > 1e-2 m、保存が次を満たし、乾いたセル(h ≤ 0.001 m)で Δz > 1e-9 m の
セルが 1 つ以上あって、そのすべてで z が、4 近傍の地盤の低い湿ったセルの $`\eta + R`$(E = 1、$`H_{inc}`$ = 1.2 m = 時系列の最大)
の最大以下であること。

```math
\left\lvert \mathrm{morfac}\sum h_s + (1 - \lambda)\sum \Delta z\right\rvert < 10^{-10}\sum\lvert\Delta z\rvert
```

**9. 再開。** rt1 → rt2 の `save_rt/state.dat`・`swflow_enc.dat`・`wavefield.dat` と `result_rt2/Z9998.bil`・`Hs9998.bil` が、
通し計算(flow)のファイルとバイト一致すること(`cmp`)。入射波の波高は時刻の関数として毎ステップ受け渡すので保存しません。

**10. 不正な設定。** bad1〜bad4 が 0 でない終了コードで止まり、画面出力にそれぞれ「f_wfswash requires f_wfsed=1」
「f_wfswash requires wfswash_tanbe」「wfswash_tanbe must be in」「f_wfswash must be 0 or 1」が出ること。

`Run_MPI.sh` は、同じ並列数で項目 1〜8 と 9 を判定し、並列数が 1 でなければ、8 構成の `save_*/state.dat` と `result_*/Z9998.bil` が
同じバイナリの np = 1 とバイト一致することを確かめます(項目 10 は回しません)。

## 結果

![結果: rate の 1 回の更新・diag の 45° の汀線・セルごとの相対誤差](figs/result_rate.webp)

**図 2** 1 回の地形更新(項目 1・2)。(a) rate の行 3。乾いたセル(列 45)の増分と湿ったセル(列 44)の減分が式(丸)と重なり、
ほかのセルは 0 です。(b) diag の汀線に沿うセル。乾いたセルは 2 面で、湿ったセルも 2 面で受け、両端の湿ったセルは 1 面です。
(c) 計算と式のセルごとの相対誤差。灰色が許容(< 1e-6)で、角の近くの 6 セル以外は 1e-14 未満、最大は領域の角のセルです。

![結果: mild・steep・flow の断面と、汀線のセル以外の変化](figs/result_profile.webp)

**図 3** 前浜の断面(項目 4・5・8)。(a) mild。乾いたセル(列 45)に 1 セル幅のバームができ、上端は遡上の上限(破線)の下です。
(b) steep。乾いたセル(列 45)が削れて静水面の下になり、次の乾いたセル(列 46)は遡上の上限より高いので止まります。(c) flow。
setup で汀線の水位が上がり、列 45 が沈んで削れ、列 46 に積もります(破線は $`H_{inc}`$ = 1.2 m の上限)。(d) mild・steep の列ごとの
最大の |Δz|(丸)と行の差(三角)。汀線の 2 列以外と行の差は灰色の許容(< 1e-8 m)の中です。

![結果: obl の行ごとの増減と最大の変化・obl と cliff の沿岸の総量](figs/result_longshore.webp)

**図 4** 沿岸の輸送(項目 6・7)。(a) obl の行ごとの体積の変化。北の端の行に積もり、南の端の行が削れます。(b) 行ごとの
最大の |Δz|(対数)。端の変化が内側へ広がり、中央の行 6〜9 は許容(< 1e-5 m)の中です。(c) 北半分の増加と式の $`-Q_l T`$。obl は
合い、cliff は、遡上域の条件を外した式なら 7.23 m³ 動くところで 0 です。

| 項目 | 判定の量 | 今回の値 | 許容 |
|---|---|---|---|
| 1. rate | 汀線のセルの相対誤差(16 セル) | 4.9e-15 | < 1e-6 |
| 1. rate | ほかのセルの $`\max\lvert\Delta z\rvert`$ | 0 | = 0 |
| 2. diag | 汀線のセルの相対誤差(109 セル) | 2.6e-7 | < 1e-6 |
| 2. diag | ほかのセルの $`\max\lvert\Delta z\rvert`$ | 2.4e-11 m | < 1e-9 m |
| 2. diag | 窓の単位長さあたりの量の相対の差 | 5.57e-9 | < 1e-6 |
| 3. eq | $`\max\lvert\Delta z\rvert`$ | 0 | < 1e-12 m |
| 4. mild | 移動量、保存 | 48.2393 m³、1.6e-14 m³ | > 1 m³、< 4.8e-8 m³ |
| 4. mild | 汀線以外、行の差 | 4.4e-10 m、1.8e-9 m | < 1e-8 m |
| 4. mild | 面の勾配 $`s_0 \to s_1`$ | 0.0250 → 0.0491 | 0.1 以下 |
| 4. mild | 上端、遡上の上限、隣の乾いたセル | 0.3037 m、0.4022 m、0.1875 m | 上端が上限以下で隣より高い |
| 5. steep | 移動量、保存 | 51.9240 m³、6.8e-14 m³ | > 1 m³、< 5.2e-8 m³ |
| 5. steep | 汀線以外、行の差 | 1.4e-11 m、2.0e-10 m | < 1e-8 m |
| 5. steep | 面の勾配 $`s_0 \to s_1`$ | 0.1500 → 0.1240 | 0.1 以上 |
| 6. obl | 北半分、$`-Q_l T`$(相対の差) | 2.207459 m³、2.207462 m³(1.6e-6) | < 1e-4 |
| 6. obl | 北 + 南、中央の行 | 2.4e-14 m³、1.5e-6 m | < 1e-9 m³、< 1e-5 m |
| 7. cliff | 崖の上端の高さ、R | 2.0000 m、1.18594 m | 高さ > R |
| 7. cliff | $`\lvert Q_l\rvert T`$、$`\max\lvert\Delta z\rvert`$ | 7.23 m³、0 | > 1 m³、< 1e-12 m |
| 8. flow | 保存の残差($`\sum\lvert\Delta z\rvert`$ = 11.3045 m) | 6.6e-14 | < 1.1e-9 |
| 8. flow | 乾いたセルの堆積、上限との差の最大 | 8 セル、−0.1819 m | 1 つ以上、0 以下 |
| 9. 再開 | 5 ファイル | バイト一致 | 一致 |
| 10. 不正な設定 | 4 種類 | 4 種類とも停止 | 停止 |

- **1 回の更新(図 2)。** rate は乾いたセルが +2.756227e-4 m、湿ったセルが同じだけ減り($`q_c`$ = −2.756227e-4 m²/s、
  R = 0.362505 m、z = 0.0625 m、E = 1)、丸めの規模で式と合います。diag は z = 0.0442 m なので $`q_c`$ = −3.102850e-4 m²/s で、
  乾いたセルは 2 面から +4.388e-4 m、湿ったセルは −4.388e-4 m、両端の湿ったセルは −2.194e-4 m です。109 セルのうち 103 セルは
  7.3e-15 以下で、残りの 6 セル(角 (i, j) = (59, 5)・(5, 59) の近くに 3 セルずつ)が 5.4e-8〜2.6e-7 です。角では
  隣の汀線でないセルも 2.4e-11 m 動き、角の近くの差の和は 0(1e-17 の水準)なので、数セルの間のやり取りです。原因は切り分けて
  いません(`Check_wfswash.py` の注記は、角の吸収境界の近くで平均波向が 315° から丸めの規模でずれて出る沿岸の流束とします)。
- **前浜の断面(図 3 (a)(b))。** mild は汀線の 2 セルだけが ±0.2412 m 動き、上端 0.3037 m のバームが遡上の上限 0.4022 m の下に
  できます。上端が上限に近づくほど $`(1 - z/R)^2`$ が小さくなり(終了時 0.06)、輸送は遅くなります。steep は乾いたセルが −0.2596 m、
  湿ったセルが +0.2596 m 動き、乾いたセルが静水面の下(−0.0096 m)になって汀線が陸側へ移り、次の乾いたセル(1.0 m)は遡上の
  上限(0.62 m)より高いので止まります。この粗い格子では、どちらも平衡勾配 0.1 に届く前に止まります(面の勾配 0.0491・0.1240)。
- **岸沿いの一様さ(図 3 (d))。** mild の行の差 1.8e-9 m は許容 1e-8 m の 1/5.5 で、diag の相対誤差(2.6e-7。許容の 1/3.8)に次いで
  余裕の小さい判定です。行の差は行 j と 7 − j で 2e-12 m 以下まで同じ(岸沿いの中央について対称)で、developer.md §113.9 は、
  領域を岸沿いに広げても同じ形で出ることから、側方 Neumann の境界面が移流項の 4 つの値の規則を使わないことによる決定的な差で、
  丸めの成長ではないとしています。steep は 2.0e-10 m です。
- **沿岸(図 4)。** obl は汀線での波向が法線から 9.677°(北向き)、E = 1、R = 0.53925 m、$`Q_l`$ = −3.679104e-3 m³/s です。北の端の
  行は +1.736 m³(Δz は最大 0.047 m)、南の端の行は同じだけ減り、変化は端から内側へゆっくり広がります(中央の行 6〜9 は 1.5e-6 m)。
  北 + 南 = 2.4e-14 m³ で、南北の辺から土砂は出ません。
- **崖(図 4 (c))。** cliff の遡上高は 1.18594 m(汀線のセルの勾配 0.275)で、崖の上端 2.0 m に届かないので遡上域がなく、地形は厳密に
  変わりません。同じ波と式だけなら $`Q_l`$ = −1.206e-2 m³/s(600 s で 7.23 m³)が働きます。
- **連成(図 3 (c))。** flow では setup で汀線の水位が 0.13 m(行 3)まで上がり、初めの乾いたセル(列 45)が沈んで 0.15〜0.24 m
  削れ、列 46 の 8 セルが 0.18〜0.21 m 積み上がります(どれも上限より 0.18 m 以上低い)。沖(列 44 まで)は掃流砂・浮遊砂で
  −0.12〜+0.05 m 動き、終了時に $`\sum h_s`$ = 0.652 m(セルの和)が水柱にあります。保存の残差は 6.6e-14 です。上限は時系列の最大の
  $`H_{inc}`$ = 1.2 m と E = 1 で求めるので、各時刻の上限より緩い判定です。
- **再開・不正な設定。** 再開の往復の 5 ファイルはバイト一致し、不正な設定の 4 種類はそれぞれの理由で止まります。

## 限界

- `Check_wfswash.py` はモデルと同じ式を独立に書いたもので、項目 1・2・6 は式と格子への当てはめが正しくコードになっていることを
  確かめます。経験式の物理の精度(係数 $`K_c`$・$`K_l`$ は細砂の現地観測の較正値)は確かめず、実験・現地のデータとは比べません。
- 露出度 E はどの構成でも 1 で、波の届きにくい汀線(陰・河道の内部)で遡上を小さくする働きはこの検定では確かめていません。
  Stockdon らの振れ幅と Larson らの $`K_c`$ の組み合わせは独自で、R の定義の違いの分、$`K_c`$ の値の意味はずれ得ます。
- flow 以外は波が流れに作用しない(`wf_flow = 0`)ので、静水面が 0 のままで setup がありません(開始時に警告が出ます)。setup を含む
  遡上の上限は flow だけで確かめます。
- 岸沖の流束は汀線の面だけに置き、勾配は 2 セルにわたる中央差分なので、粗い格子では堆積・侵食が汀線の隣の 1 セルに集まり、前浜は
  平衡勾配に届く前に止まります(mild・steep)。格子幅への依存はこの検定では調べていません。
- 沿岸の判定はまっすぐな汀線と一様な波だけです。斜めの汀線の帯の幅 W、80° の打ち切り、曲がった汀線は確かめていません(diag は
  直角入射なので沿岸の輸送はありません)。
- 時間刻みへの依存(dt = 0.5 s で止まること)は Run.sh では確かめません。
- `Run_MPI.sh` は同じ MPI のバイナリの np = 1 と比べ、逐次のバイナリとは比べません。行が 8 の構成があるので np ≤ 4 です(1 ランク
  あたり 2 行以上)。

## 実行

```
make
./Run.sh            # 地形の生成 → 10 ラン → 判定 1〜10(1 スレッドで約 40 秒以下)
./Run_MPI.sh 2      # MPI(np ≤ 4。項目 1〜9 と np = 1 とのバイト比較)
python3 Fig.py      # 図 1〜4 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference は持たず、合否は `Run.sh` の終了コードで決めます(`Check_wfswash.py` の 8 項目、再開の 5 ファイルのバイト比較、不正な設定の
4 つの停止)。CI は毎 push で逐次と MPI(np = 2)を回します。`Fig.py` は `Run.sh` が残す `save_*/`・`result_*/` と `z_*.txt` を読みます。

| ファイル | 内容 |
|---|---|
| `make_z.py` | 地形 `z_*.txt` の生成(`Run.sh` が最初に回す) |
| `param_rate.txt`〜`param_flow.txt` | 8 構成のパラメータ(rate・diag・eq・mild・steep・obl・cliff・flow) |
| `param_rt1.txt`・`param_rt2.txt` | 再開の往復(flow を 930 s で分ける) |
| `param_bad1.txt`〜`param_bad4.txt` | 不正な設定(停止を確かめる) |
| `Run.sh`・`Run_MPI.sh` | 実行と判定(項目 1〜10。MPI は 1〜9 と np = 1 との比較) |
| `Check_wfswash.py` | 判定(項目 1〜8。標準ライブラリだけ) |
| `Fig.py` | 図 1〜4(`Check_wfswash.py` の遡上高・露出度・面の規則・沿岸の総量の関数を使う) |
| `result_*/`・`save_*/` | 計算結果と終了時の状態(`state.dat`) |
| `Screen_*.log` | 各ランの画面出力 |

## 関連文書

- [沿岸の波浪場](../../docs/users_guide/wavefield.md#遡上域の輸送f_wfswash)の「遡上域の輸送(f_wfswash)」(使い方と注意)
- [沿岸の波浪場の解説](../../docs/users_guide/wavefield_models.md#9-遡上域の輸送f_wfswash) §9(式・露出度・格子への当てはめ)と §10(パラメータの根拠)
- [移流項のスキーム](../../docs/users_guide/advection.md) §4.4(側方 Neumann の境界面の限界。項目 4 の行の差)
- developer.md §90.21(遡上域の輸送の設計と検証)、developer.md §113.9(mild の行の差の原因と扱い)
- [test/wfsed](../wfsed/README.md)(波浪場による攪拌と輸送 `f_wfsed`)、[test/wfshoal](../wfshoal/README.md)(波浪場の浅水変形)
- [examples/delta](../../examples/delta/README.md)(遡上域の輸送の使用例)

## 参考文献

[^larson04]: Larson, M., Kubota, S. & Erikson, L. (2004) Swash-zone sediment transport and foreshore evolution: field experiments and mathematical modeling. Marine Geology 212, 61–79. doi:10.1016/j.margeo.2004.08.004(式 (5)・(8)。K_c の較正は 6 章・8 章)
[^lw07]: Larson, M. & Wamsley, T. V. (2007) A formula for longshore sediment transport in the swash. Proc. Coastal Sediments '07, ASCE, 1924–1937. doi:10.1061/40926(239)151(式 (3)・(4)・(6)・(7))
[^stockdon06]: Stockdon, H. F., Holman, R. A., Howd, P. A. & Sallenger, A. H. Jr. (2006) Empirical parameterization of setup, swash, and runup. Coastal Engineering 53, 573–588. doi:10.1016/j.coastaleng.2005.12.005(式 (9)〜(12)・(19))
[^mk94]: Mayer, R. H. and Kriebel, D. L. (1994) Wave runup on composite-slope and concave beaches. Coastal Engineering 1994(Proc. 24th Int. Conf. Coastal Eng.), ASCE, 2325–2339. doi:10.1061/9780784400890.169。Larson ら (2004) の引用による。著者・頁・DOI は Crossref の書誌で確認(本文は未照合)
[^hunt59]: Hunt, I. A. (1959) Design of seawalls and breakwaters. J. Waterways and Harbors Div. ASCE 85(3), 123–152.(遡上高の Hunt の式。Larson ら (2004) の引用による。本文は未照合)
[^mpm48]: Meyer-Peter, E. and Müller, R. (1948): Formulas for bed-load transport. *Proc. 2nd Meeting IAHSR*, Stockholm, 39–64.
