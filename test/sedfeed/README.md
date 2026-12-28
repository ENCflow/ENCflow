# test/sedfeed — 区間流入への給砂: 容量給砂が入口の河床を固定し、給砂と開境界の土砂の台帳が閉じること

[English](en/README.md)

直線水路の西端の区間流入に、掃流砂・浮遊砂の給砂の 3 方式(容量給砂 `fluv_bcfeed`、掃流砂の流砂量の源泉
`inflow_qb`、浮遊砂の平衡濃度給砂 `inflow_cs_eq`)を与え、入口の河床の変化を無給砂と比べ、河床の変化と給砂・
開境界の流出の台帳が機械精度で閉じることを確かめる検定です。区間流入の面から掃流砂が出ていかないこと、
斜面クリープとの併用で開境界の流出を数え直さないこと、幅 1 セルの格子の側方 Neumann の辺と掃流砂の併用が開始時に
止まることも確かめます。規則は[土砂輸送の解説](../../docs/users_guide/sediment.md)
§3・§4 と[境界条件](../../docs/users_guide/boundary.md)の区間流入にあります。

30 分(morfac = 10)で、無給砂の入口セルは 0.443 m 下がり、容量給砂(倍率 1)では 0 のまま、倍率 0.5 では
0.392 m 下がります。給砂の台帳は相対 1.1e-12 以内、開境界の台帳は相対 4.0e-11 以内で閉じます。流入列の浮遊砂の
濃度は、5 行の平均で平衡濃度の 1.0010 倍です(行ごとには 1.0009〜1.0012 倍)。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 平面・入口の拡大・縦断・横断](figs/setup.webp)

**図 1** 配置。(a) 平面。両岸を乾いた高い地盤に挟まれた幅 5 m の水路に、西端の 5 セルから流量を入れます。
黒い列は判定 1〜3・5 が見る入口セル(流入セル)、破線の枠は判定 2 が平均する区間です。東の 4 列は侵食しない床です
(東辺が自由流出の構成)。(b) 入口の拡大。qbturn だけ、流入セルの東隣の 3 セル(列 2、行 8〜10)を +2 m の乾いた
地盤にして、流入した水を北の 2 行へ曲げます。(c) 縦断。土層の底より下は侵食しません。(d) 横断。

| 項目 | 値 |
|---|---|
| 領域 | 300 m × 16 m(300 × 16 セル、Δx = Δy = 1 m) |
| 水路 | 幅 5 m(行 6〜10)、勾配 0.002(西が高い)、n = 0.03 |
| 河岸 | 水路の両側は河床 + 2 m の乾いた地盤(北 5 行・南 6 行) |
| 河床 | 土層厚 2 m の可動床。東辺が自由流出の構成は、東の 4 列(x = 296〜300 m)を土層厚 0(侵食しない床。`sdinit.txt`) |
| 流入 | 西端の区間流入(列 1、行 6〜10)Q = 2.347724 m³/s(等流水深 0.5 m の Manning の単位幅流量 × 5 m)。5 セルに等分(`inflow_dist = 0`) |
| 下流端 | 東辺の自由流出(`f_bc_e = 1`)。qb・qbturn は壁(`f_bc_e = 0`) |
| 初期 | 水路に水深 0.5 m、流速 0 |
| 掃流砂 | 芦田・道上式(`f_qbform = 1`)、d50 = 3 mm、τ*c = 0.05、λ = 0.4、s = 1.65、`fluv_dzmax = 0.005` m、毎ステップ更新 |
| 浮遊砂(cseq) | `f_suspend = 1`、平衡濃度は簡易式(`f_esform = 1`、esa = 1e-4 の既定)、d = 0.2 mm、τ*c = 0.05、沈降速度は Rubey 式 |
| 浅水流 | `f_opening_dynamic = 2`(この水路の等流が Manning の式に一致する設定) |
| 時間 | Δt = 0.1 s。morfac = 10 で 30 分(qb・qbturn は 20 分)。cseq は morfac = 1 で 15 分 |
| 出力 | 水深・流速・河床・土層厚の分布を 10 分ごと(cseq は浮遊砂の柱状量 Hs も)と、終了時の save |

構成は 7 つです。`feed1` は `param_feed1.txt`・`result_feed1/`・`save_feed1/`・`Screen_feed1.log` を指します。

| 構成 | 設定 | 判定 |
|---|---|---|
| nofeed | 無給砂(`fluv_bcfeed = 0`)。上流端から河床低下波が進む | 1・3・7 |
| feed1 | 容量給砂(`fluv_bcfeed = 1`、`fluv_bcfeed_fac = 1`) | 2・7 |
| feed05 | 容量給砂の倍率 0.5 | 3・7 |
| qb | 掃流砂の流砂量の源泉 `inflow_qb` = 0.0005 m³/s(東辺は壁、全域が土層厚 2 m) | 4 |
| qbturn | qb の流入セルの東隣(列 2、行 8〜10)を +2 m の乾いた地盤にする(`zturn.txt`・`hturn.txt`) | 8 |
| cseq | 浮遊砂の平衡濃度給砂(`inflow_cs_eq = 1`、`inflow_cs_fac = 1`)。容量給砂なし | 5 |
| nofeed_creep | nofeed に斜面クリープ(`f_creep = 1`、`creep_d` = 1e-30 m²/s)を重ねた対照 | 6 |

止まるべき設定が 2 つあります(判定 9)。どちらも平らな床の小さな格子で、`f_fluvial = 1` です。

| 構成 | 設定 |
|---|---|
| bad1 | 30 × 1 セルの格子で、北・南の辺が側方 Neumann(`f_bc_n = f_bc_s = 3`) |
| bad2 | 1 × 30 セルの格子で、西・東の辺が側方 Neumann(`f_bc_w = f_bc_e = 3`) |

## 理論

**等流。** 流入の流量は、水深 $`h_n`$ = 0.5 m の Manning の等流[^chow59]の単位幅流量に水路幅を掛けた値です。

```math
Q = B\,\frac{h_n^{5/3} S^{1/2}}{n} = 5 \times \frac{0.5^{5/3} \times 0.002^{1/2}}{0.03} = 2.3477\ \mathrm{m^3/s}
```

**掃流砂と Exner 式。** 辺ごとの掃流砂の流砂量は芦田・道上式[^ashida72]で、河床は流砂の収支(Exner 式[^exner25])で
動きます。$`\tau_*`$ は Manning の摩擦則で評価した無次元掃流力です。

```math
q_{b*} = 17\,\tau_*^{3/2}\left(1 - \frac{\tau_{*c}}{\tau_*}\right)\left(1 - \sqrt{\frac{\tau_{*c}}{\tau_*}}\right),
\qquad
\tau_* = \frac{n^2 V^2}{s\,d\,h^{1/3}},
\qquad
(1 - \lambda)\frac{\partial z}{\partial t} = -\nabla\cdot\mathbf{q}_b
```

**容量給砂。** 流入面の供給 $`Q_f`$ を、流入セルの正味流出 $`Q_o`$(流入セルから出ていく流砂量 − 入ってくる流砂量)の
$`f`$ 倍にします($`f`$ = `fluv_bcfeed_fac`。ENCflow 独自の定義)。流入セルの Exner 式は次の形になります。

```math
(1 - \lambda)\,A_{\mathrm{in}}\,\frac{d z_{\mathrm{in}}}{dt} = Q_f - Q_o = -(1 - f)\,Q_o
```

$`f = 1`$ なら入口の河床は厳密に動きません(判定 2)。$`0 < f < 1`$ では、入口が下がって勾配が緩むと $`Q_o`$ も
$`Q_f`$ も減るので、低下は $`f`$ に比例しては減りません(判定 3)。時間で積分すると、供給の総量は入口自身の侵食量
$`V_{\mathrm{in}} = -(1 - \lambda) A_{\mathrm{in}} \Delta z_{\mathrm{in}}`$ で決まります。

```math
\int Q_f\,dt = f \int Q_o\,dt = f\left(\int Q_f\,dt + V_{\mathrm{in}}\right)
\quad\Longrightarrow\quad
\int Q_f\,dt = \frac{f}{1 - f}\,V_{\mathrm{in}}
```

**掃流砂の流砂量の源泉と台帳。** `inflow_qb` は流砂量 $`Q_b`$ をセル数で等分して流入セルの河床に加え、流入セルの
掃流砂がそれを内側へ運びます(容量を超えれば盛り上がります)。区間流入の面(流入セルの法線面と、壁の辺で流入区間の
ために開いた斜めの面)は水が出ていかない面なので、掃流砂もそこからは出しません(developer.md §19.12)。東辺が壁なら
開いた面はほかにないので、河床に残る固体の体積は与えた量に等しくなります。地形の時間は morfac 倍に進むので、
給砂も morfac 倍です。

```math
V_b \equiv (1 - \lambda)\sum_{\mathrm{cells}} (z - z_0)\,A = \mathrm{morfac}\int_0^{T} Q_b\,dt
= 10 \times 0.0005 \times 1200 = 6\ \mathrm{m^3}
```

**開境界の台帳。** 開境界がある構成では、開境界を通った正味の固体体積 $`V_{\mathrm{net}}`$(流出 − 流入。容量給砂の
流入を差し引く。終了時の画面出力「net bed load out through open boundaries (out - in)」)が河床の減少に等しくなります
(developer.md §89.12)。

```math
V_b + V_{\mathrm{net}} = 0
```

**平衡濃度給砂。** 流入の浮遊砂の濃度を、流入セルの掃流力から評価した平衡濃度にします(`inflow_cs_fac` = 1)。
`f_esform` = 1 の平衡濃度は校正用の簡易式で、係数 esa = 1e-4 は文献値のない経験値です
([土砂輸送の解説](../../docs/users_guide/sediment.md) §4)。巻き上げ $`w_f C_{eq}`$ と沈降 $`w_f \beta C`$($`\beta`$ = 1)が
釣り合うので、平衡濃度で入った水は流入列でその濃度を保つはずです。沈降速度 $`w_f`$ は Rubey 式[^rubey33]で
2.528e-2 m/s です。

```math
C_{\mathrm{in}} = C_{eq} = \mathrm{esa}\left(\frac{\tau_*}{\tau_{*c}} - 1\right)\quad(\tau_* > \tau_{*c}),
\qquad
\Delta h_s = w_f\,(C_{eq} - \beta\,C)\,\Delta t
```

**幅 1 セルの格子の側方 Neumann の辺。** 側方 Neumann の辺の掃流砂は、辺の法線方向に 1 つ内側へ平行移動した内部のエッジの
流砂量を境界面に写します。法線方向に 1 セルしかない格子には写す元のエッジがなく、斜めの境界面が開境界の扱い(流出は
容量、流入は 0)のまま残って、一様な流れでも河床が全域で下がり続けます。そのため開始時に止めます(developer.md §210)。

**クリープとの併用。** `creep_d` = 1e-30 m²/s のクリープが 1 回の更新で動かす高さは、河床の高さ(約 10 m)の ULP
(約 2e-15 m)より何桁も小さいので、河床は nofeed とビット単位で同じになるはずです。クリープの更新が、エッジの
流量の作業配列に残った掃流砂の開境界の流出をもう一度集計すると、東端のセルが掘れて一致しなくなります
(developer.md §19.10)。判定 6 はこれを検出します。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`Q`$, $`B`$ | 区間流入の流量(2.3477)と水路幅(5) | m³/s, m |
| $`h_n`$, $`S`$, $`n`$ | 等流水深(0.5)、河床勾配(0.002)、Manning の粗度係数(0.03) | m, —, s/m^(1/3) |
| $`q_{b*}`$, $`\mathbf{q}_b`$ | 無次元流砂量、単位幅の掃流砂の流砂量(固体体積) | —, m²/s |
| $`\tau_*`$, $`\tau_{*c}`$ | 無次元掃流力、限界値(掃流砂・浮遊砂とも 0.05) | — |
| $`s`$, $`d`$ | 土粒子の水中比重(1.65)、粒径(掃流砂 3 mm、浮遊砂 0.2 mm) | —, m |
| $`h`$, $`V`$ | 水深、流速の大きさ | m, m/s |
| $`\lambda`$ | 河床の空隙率(0.4) | — |
| $`z`$, $`z_0`$, $`A`$ | 河床の高さ、初期の高さ、セルの面積(1) | m, m, m² |
| $`Q_f`$, $`Q_o`$, $`f`$ | 容量給砂の供給、流入セルの正味流出、倍率 | m³/s, m³/s, — |
| $`A_{\mathrm{in}}`$, $`z_{\mathrm{in}}`$, $`V_{\mathrm{in}}`$ | 流入セルの面積(5)、河床の高さ、侵食した固体の体積 | m², m, m³ |
| $`Q_b`$, $`T`$ | `inflow_qb` の流砂量(0.0005)、計算時間(1200) | m³/s, s |
| $`V_b`$, $`V_{\mathrm{net}}`$ | 河床の固体の体積の変化、開境界の正味の流出 | m³ |
| $`C`$, $`C_{eq}`$, $`C_{\mathrm{in}}`$ | 浮遊砂の濃度 $`h_s/h`$、平衡濃度、流入の濃度 | — |
| $`h_s`$, $`w_f`$, $`\beta`$ | 浮遊砂の柱状量、沈降速度、底面濃度係数(1) | m, m/s, — |

## 判定

$`\overline{\Delta z}_i`$ は、30 分の河床の出力(`Z0003.txt`。小数 4 桁)の列 $`i`$ の水路の 5 行(行 6〜10)の平均の
$`z - z_0`$ です。$`V_b`$ と最大の差は終了時の save(`save_<構成>/state.dat`)の $`z`$ から求めます。

**1. 無給砂で入口が下がる**(nofeed)。

```math
\overline{\Delta z}_1 < -0.2\ \mathrm{m}
```

**2. 容量給砂(倍率 1)で入口が固定され、上流区間が安定する**(feed1)。区間は列 21〜120(x = 20〜120 m)です。

```math
\max_{6 \le j \le 10} \left|z_{1,j} - z_{0,1,j}\right| < 10^{-9}\ \mathrm{m},
\qquad
\frac{1}{100}\sum_{i=21}^{120} \left|\overline{\Delta z}_i\right| < 0.03\ \mathrm{m}
```

**3. 倍率 0.5 の入口の低下は、無給砂より小さく、0 より大きい**(feed05)。

```math
\overline{\Delta z}_1^{\,\mathrm{nofeed}} < \overline{\Delta z}_1^{\,\mathrm{feed05}} < 0
```

**4・8. 掃流砂の源泉の台帳**(qb・qbturn)。$`V_b`$ は全セルの和で、qbturn の $`z_0`$ は `zturn.txt` です。判定 8 は
さらに、`Screen_qbturn.log` に開境界の正味の流出の行(net bed load out through open boundaries)が出ないことを求めます。

```math
\left|\frac{V_b}{6\ \mathrm{m^3}} - 1\right| < 10^{-9}
```

**5. 平衡濃度給砂**(cseq)。終了時(15 分)の流入列(列 1)の行 6〜10 で、`save_cseq/state.dat` の水深 $`h`$ と出力の
流速 $`V`$ から $`C_{eq}`$ を求めます($`h`$ は 1e-3 m を下限にします)。$`h_s`$ も `state.dat` の値を使います(出力の Hs は
小数 4 桁で、0.002 m の値では丸めだけで 2.5 % 変わるためです)。$`\langle\cdot\rangle`$ は 5 行の平均です。

```math
\left|\frac{\langle h_s/h \rangle}{\langle C_{eq} \rangle} - 1\right| < 0.01
```

**6. クリープとの併用で河床が変わらない**(nofeed_creep)。

```math
\max_{\mathrm{cells}} \left|z^{\mathrm{nofeed\_creep}} - z^{\mathrm{nofeed}}\right| = 0
```

**7. 開境界の台帳**(nofeed・feed1・feed05)。$`V_{\mathrm{net}}`$ は `Screen_<構成>.log` の終了時の値です。

```math
\max_{\mathrm{3\ configs}} \frac{\left|V_b + V_{\mathrm{net}}\right|}{\left|V_{\mathrm{net}}\right|} < 10^{-8},
\qquad
\min_{\mathrm{3\ configs}} V_{\mathrm{net}} > 0
```

**9. 止まるべき設定が開始時に止まる**(bad1・bad2)。`Run.sh` が、終了コードが 0 でないことと、画面出力に理由の文
(requires at least 2 cells in the direction normal to a side)があることを確かめます。

## 結果

![結果: 河床の変化の縦断・入口セルの変化・開境界の台帳](figs/result_bed.webp)

**図 2** 開境界のある構成。(a) 終了時の河床の変化の縦断(水路の 5 行の平均)。黄色の帯は判定 2 の区間、灰色の帯は
その許容です。(b) 入口セルの河床の変化。× は nofeed_creep で、nofeed と重なります。(c) 開境界の台帳。河床から
減った固体と開境界の正味の流出が一致します。緑は容量給砂の供給の総量です。

![結果: 掃流砂の源泉の河床の変化と、流入列の浮遊砂の濃度](figs/result_ledger.webp)

**図 3** (a)(b) qb・qbturn の終了時の河床の変化(入口から 40 m)。(c) cseq の流入列の濃度。灰色の帯は、平衡濃度の
5 行の平均の ±1 % です。

| 判定 | 構成 | 値 | 結果 |
|---|---|---|---|
| 1 | nofeed | 入口セルの $`\overline{\Delta z}_1`$ = −0.443 m | 合格 |
| 2 | feed1 | 入口セルの $`\max\lvert z - z_0\rvert`$ = 0、区間平均 0.0067 m(nofeed 0.0678 m、feed05 0.0665 m) | 合格 |
| 3 | feed05 | 入口セルの $`\overline{\Delta z}_1`$ = −0.392 m(nofeed −0.443 m) | 合格 |
| 4 | qb | $`V_b`$ = 6.000000000 m³、相対差 1.0e-12 | 合格 |
| 5 | cseq | 5 行の平均 hs/h = 0.00282、$`C_{eq}`$ = 0.00281、比 1.0010 | 合格 |
| 6 | nofeed_creep | 最大の差 0 | 合格 |
| 7 | nofeed・feed1・feed05 | $`V_{\mathrm{net}}`$ = 51.0149・16.4191・49.8647 m³、相対差 4.0e-11・2.2e-11・2.1e-11 | 合格 |
| 8 | qbturn | $`V_b`$ = 6.000000000 m³、相対差 1.1e-12、開境界の正味の流出の行なし | 合格 |
| 9 | bad1・bad2 | 開始時に停止(理由の文が一致) | 合格 |

- 容量給砂(倍率 1)の供給は 30 分で 35.27 m³ です(画面出力)。東辺から出ていく量は 35.27 + 16.42 = 51.69 m³ で、
  無給砂の 51.01 m³ とほぼ同じです。
- 倍率 0.5 の供給は 1.18 m³ にとどまり、倍率 1 の 3 % です。これは入口セル自身の侵食量
  (1 − λ) × 5 m² × 0.3925 m = 1.18 m³ に一致し、理論の節の式($`f/(1 - f) = 1`$)のとおりです。入口の低下の大半は
  初めの 10 分に起きます(nofeed −0.363 m、feed05 −0.293 m)。
- 判定 2 の区間より下流は、3 構成とも同じように、x = 150〜250 m で 0.015〜0.031 m 下がります。
  下流端の自由流出へ向かう低下で、判定の対象外です。
- x ≈ 255 m から侵食しない床の手前(x = 296 m)までには、2 セル周期の河床のでこぼこが残ります。振幅は下流へ増え、
  下がる列は最大 0.150 m 下がり(列 294)、隣の列は 0.011 m まで上がります(図 2 (a)。3 構成とも同じ)。
- 画面の供給量制限の警告(nofeed で 359,241 回など)は、侵食しない床の 20 セル(東の 4 列 × 水路の 5 行)から毎ステップ
  出そうとする掃流砂を止める回数(18,000 ステップ × 20 = 360,000)に近い値です。
- qb・qbturn は東辺が壁なので、水が溜まります。20 分で東端の水深は 2.40 m になり、x ≈ 107 m より下流では河岸の上まで
  水が載ります。給砂は流入セルとその東隣に積もります(最大 +1.15 m)。
- qbturn では、曲がる流れで流入セルの中央の行が 1.02 m 掘れ、南の端の行に 1.23 m 積もります。河床変動の上限
  (`fluv_dzmax`)が 663 の辺で働きます(画面の警告)。それでも台帳は 1.1e-12 で閉じ、開境界の正味の流出は出ません。
- cseq の流入列の濃度は、行ごとに見ても平衡濃度の 1.0009〜1.0012 倍です。判定 5 は 5 行の平均の比だけを見ます。

## 限界

- 給砂の 3 方式を、1 つの格子・流量・粒径で確かめるだけです。入口の河床の形と給砂の台帳を見るもので、河床変動の
  時間発展の精度は判定しません(掃流砂の保存と疎通は [test/fluvial](../fluvial/README.md))。
- 下流端の 2 セル周期のでこぼこの原因は調べていません(developer.md §110.23)。動く床のまま自由流出させると、この形が
  上流の河床まで決めてしまいます。Run.sh に入れていない計算(developer.md §110.32・§152.10): 東の 4 列を侵食しない床にせず、
  `f_dry_head_cap = 3` で回すと、下流端から侵食が進んで、判定 2 の区間平均が 0.17 m になります(許容 0.03 m)。移動床が
  自由流出の境界に達する計算では、下流端の数列を侵食しない床にしてください
  ([高い地盤へ登るエッジ水深の頭打ち](../../docs/users_guide/dry_head_cap.md) §4)。
- 容量給砂の倍率の中間値は、入口の低下を減らしますが比例しません(部分的な給砂は `inflow_qb` で与えます)。
- 判定 6 は、クリープの寄与が ULP 未満の対照です。Run.sh に入れていない計算(developer.md §19.10): `creep_d` = 1e-12 m²/s
  程度にすると、クリープ自身の寄与(1e-7 m 程度)が河床低下の非線形な発達で 0.16 m まで広がるので、対照には使えません。
  クリープの物理は [test/creep](../creep/README.md) が見ます。
- 判定 5 は、流入列の終了時(15 分)の 1 時刻だけを見ます。下流での濃度の発達と、平衡濃度の式そのものの妥当性は見ません
  (浮遊砂の釣り合いは [test/suspend](../suspend/README.md))。esa は経験値です。
- 判定 7 は掃流砂だけの台帳です。cseq の開境界の掃流砂の正味の流出(2.44 m³。画面出力)と、浮遊砂の台帳は判定しません
  (濃度・流砂量の境界の台帳は [test/sedinflow](../sedinflow/README.md))。
- qb・qbturn は水が溜まっていく閉じた水路で、給砂の台帳だけを見ます。地形の形と流れの水理は判定しません。
- 判定 9 は止まることだけを見ます。2 セル以上の格子の側方 Neumann の辺を通る掃流砂は、[test/wfsed](../wfsed/README.md)・
  [test/wfswash](../wfswash/README.md) が岸沿いに一様な海浜で確かめます。

## 実行

```
make
./Run.sh            # 逐次(7 本。1 スレッドで約 8 分以下)
./Run_MPI.sh 2      # MPI(同じ判定と、逐次の save とのビット一致)
python3 Fig.py      # 図 1〜3 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

reference との比較はしません。合否は `Check_sedfeed.py` が判定します。`Run.sh` は save を `save_<構成>_serial/` に写し、
`Run_MPI.sh` は MPI の `save_<構成>/state.dat` がそれとビット単位で一致することを確かめます(比較は厳密な浮動小数の
フラグで作った逐次と MPI の実行形式で行います。developer.md §28.3)。

| ファイル | 内容 |
|---|---|
| `make_init.py` | 地盤・初期水深・土層厚の生成(`zinit.txt`・`hinit.txt`・`sdinit.txt`・`zturn.txt`・`hturn.txt`)。定数を `Check_sedfeed.py`・`Fig.py` と共有する |
| `param_<構成>.txt` | 構成ごとのパラメータ(7 つと、止まるべき設定の bad1・bad2) |
| `Run.sh`・`Run_MPI.sh` | 入力の生成、7 本の実行、判定(判定 9 は `Run.sh` だけ) |
| `Check_sedfeed.py` | 判定 1〜8 |
| `Fig.py` | 図 1〜3 |
| `Screen_<構成>.log` | 構成ごとの画面出力(判定 7・8 が台帳の行を読む) |
| `result_<構成>/`・`save_<構成>/` | 計算結果と終了時の save |

## 関連文書

- [土砂輸送の解説](../../docs/users_guide/sediment.md) §3・§4 — 掃流砂の流砂量式、Exner 式、開境界と区間流入の給砂、浮遊砂の平衡濃度
- [境界条件](../../docs/users_guide/boundary.md) — 区間流入の `inflow_qb`・`inflow_cs_eq`
- [土砂・地形変化](../../docs/users_guide/geomorph.md) — `fluv_bcfeed`・`fluv_bcfeed_fac` と、画面出力の台帳の行
- [高い地盤へ登るエッジ水深の頭打ち](../../docs/users_guide/dry_head_cap.md) §4 — 移動床が自由流出の境界に達する計算
- developer.md §84.9(給砂の 3 方式)・§89.12(開境界の台帳)・§19.12(区間流入の面)・§19.10(クリープとの併用)・
  §110.23・§110.32・§152.10(下流端の侵食しない床)・§210(幅 1 セルの格子の側方 Neumann の辺)。給砂の設計は docs/meander_plan.md §3.6a
- [test/fluvial](../fluvial/README.md)・[test/suspend](../suspend/README.md)・[test/sedinflow](../sedinflow/README.md)・
  [test/creep](../creep/README.md)

## 参考文献

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York.(Manning 則の等流と、フルード数による常流・射流の区別)
[^ashida72]: 芦田和男・道上正規 (1972): 移動床流れの抵抗と掃流砂量に関する基礎的研究. 土木学会論文報告集, 206, 59–69. doi:10.2208/jscej1969.1972.206_59
[^exner25]: Exner, F. M. (1925): Über die Wechselwirkung zwischen Wasser und Geschiebe in Flüssen. *Sitzungsber. Akad. Wiss. Wien, Math.-Naturwiss. Kl.*, 134, 165–204.
[^rubey33]: Rubey, W. W. (1933): Settling velocities of gravel, sand, and silt particles. *Am. J. Sci.*, 25, 325–338.
