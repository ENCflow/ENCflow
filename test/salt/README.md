# test/salt — 淡塩2層の模式実験: ロック交換、地表と地下の塩水の受け渡し、壁で止まる塩水の流れ

[English](en/README.md)

淡水と塩水を密度の違う 2 つの層として扱う淡塩2層(`fn_salt`。[淡塩2層の章](../../docs/users_guide/salt.md)・
[解説](../../docs/users_guide/salt_models.md))の基本の規則を、解析的な終状態をもつ模式実験で確かめる検定です。
`Run.sh` は 8 つの実験を回します: 地表の塩水層のロック交換 A(reference との回帰)、地表と地下の受け渡しの淡塩配分
C1〜C4(`Check_exch.py`)、底の塩水の流れと仮想壁 D1・D2(`Check_wall.py`)。海水浸入の平衡 B は手で回す実験です
(`Run_sea.sh`)。

C1 と D1・D2 の終状態は解析値に倍精度の丸め(相対 8.3e-16 以下)で一致し、C2・C3 で窪地に湧いた水は 99.99 % 以上が
塩水です。閉じた領域の塩水体積は C4 で相対 3.3e-15 以内に保たれ、C2・C3 では 1.3e-5・2.4e-7 だけ減ります(地表の整合
クランプ)。A の塩水層は、600 s ではまだ、終状態の解析値 10/21 m のまわりを内部波として揺れています(0.20〜0.81 m)。
回帰が比べる Log.txt に塩水の列はなく、塩水層は自動では判定しません(塩水が進む速さと、川の流れと釣り合うくさびは
[test/saltwedge](../saltwedge/README.md) が判定します)。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: 9 つの構成の平面と断面](figs/setup.webp)

**図 1** 配置。(a)(b) A: 平らな閉じたプール(水深 1 m)の西の 10 列を全層塩水にして仕切りを外します。破線は終状態の
界面の解析値です。(c) C1: 一様な水たまり(底の 0.4 m が塩水)が空の土層へ浸透します。(d) C2・C3: 斜面の下の窪地へ、
全層が塩水の帯水層から地下水が湧きます。(e) C4a・C4b: 帯水層の下 4 割だけが塩水で、地表の淡水 0.3 m が上の空きへ
浸透します。(f) D1・D2: 西の陸の塩水と東の淡水を天端 +2 m の壁が隔て、水面は水平です。(g) B: 海に接する空の帯水層へ
海水が入ります(`Run.sh` では回しません)。

| 項目 | 値 |
|---|---|
| 格子 | ENC 格子。四周は閉じた壁(B は西の 1 列が海) |
| 密度 | $`\rho_f`$ = 1000 kg/m³、$`\rho_s`$ = 1025 kg/m³($`\varepsilon`$ = 0.025) |
| 地表の塩水層 | `f_salt_surf = 1`(A・C・D)。底の塩水の流れは慣性を持つ形(`f_salt_current = 1`。既定)。界面粗度 `salt_ni` は A が 0.025、ほかは既定の 0.01。サブサイクルの上限 `salt_nsubmax` は A が 500、ほかは既定の 200 |
| 地下の塩水 zone | `f_salt_gw = 1`(B・C)。土層の側方流 `f_gwlateral = 1`(非線形 Boussinesq)、有効間隙率 $`s_y`$ = 0.2 |
| 交換の配分 | `f_salt_exch = 1`(C1〜C4a)、`= 2`(C4b) |
| 出力 | A: result/ に H・Hss・E(0・300・600 s)、Log.txt、台帳 salt.csv。C・D: 終状態を倍精度で `save_exch_*/`・`save_wall_*/` に保存(`f_state_save = 1`) |

| 構成 | param(回すスクリプト) | 領域・格子 | 地形・帯水層 | 初期 | 時間 | 判定 |
|---|---|---|---|---|---|---|
| A | `param.txt`(`Run.sh`) | 42 × 42 m、21 × 21(Δx = 2 m) | 平坦 z = 0。地下なし | 水深 1 m、西の 10 列が全層塩水(`hss0.txt`) | dt 0.1 s、600 s | 1 |
| C1 | `param_exch_in.txt`(`Run_exch.sh`) | 80 × 80 m、8 × 8(Δx = 10 m) | 平坦 z = 0、土層厚 1.5 m(容量 0.3 m)、Green-Ampt $`K_{sv}`$ 3600 mm/h・$`\psi_f`$ = 0 | 水深 1 m のうち底の 0.4 m が塩水。帯水層は空 | dt 1 s、600 s | 2 |
| C2 | `param_exch_out.txt`(同) | 40 × 16 m、20 × 8(Δx = 2 m) | 斜面 z = 1 → 0 m(x = 0〜34 m)と窪地 z = −0.5 m(x = 34〜40 m)、帯水層の底 −1 m、$`K_{sv}`$ 360 mm/h、側方 $`K_{sh}`$ = 0.01 m/s | 地表は乾燥。帯水層は容量の 8 割まで全層塩水(`hgs0_slope.txt`) | dt 0.5 s、7200 s | 3・4 |
| C3 | `param_exch_dtg.txt`(同) | C2 と同じ | C2 と同じ | C2 と同じ | C2 と同じで地下水の更新間隔 `dt_gwflow` = 2 s | 3・4 |
| C4a | `param_exch_mix1.txt`(同) | C2 と同じ | C2 と同じ | 地表に一様な淡水 0.3 m。帯水層の下 4 割が塩水(`hgs0_slope_half.txt`) | C2 と同じ | 5 |
| C4b | `param_exch_mix2.txt`(同) | C2 と同じ | C2 と同じ | C4a と同じ(`f_salt_exch = 2`) | C2 と同じ | 5 |
| D1 | `param_wall_bank.txt`(`Run_wall.sh`) | 12 × 8 m、6 × 4(Δx = 2 m) | 西 3 列 z = 0、東 3 列 z = −3 m の河道(`rw_wall.txt`)、堤防 `bank0` = 2 m(堤内地の地盤から) | 水位 1.2 m、西の水は全層塩水 | dt 0.1 s、600 s | 6 |
| D2 | `param_wall_sea.txt`(同) | D1 と同じ | 東 3 列が海側(`seaside_wall.txt`)、海岸堤防 `seawall0` = 2 m(絶対標高) | D1 と同じ | D1 と同じ | 6 |
| B | `param_sea.txt`(`Run_sea.sh`。`Run.sh` では回さない) | 24 × 16 m、12 × 8(Δx = 2 m) | 陸 z = 1 m、土層厚 3 m(底 −2 m)、西の 1 列が海(`sw.txt`)、$`K_{sh}`$ = 0.01 m/s | 陸は乾燥、帯水層は空。潮位 0.5 m で固定(`hsea0` = 1 m) | dt 0.25 s、40,000 s | 7 |

## 理論

**ロック交換(A)。** 地表の塩水層は、浅水流が動かす合計の水深 $`h`$ を変えず、その内数の $`h_{ss}`$ だけを動かします
(解説 §3・§4)。底を這う塩水は、塩水の駆動水頭 $`\Phi_s`$ の差で加速し、界面の Manning 型の摩擦(粗度 `salt_ni`)で
減速します。塩水が入った分だけ淡水が上を逆向きに戻る交換流なので、$`h`$ は変わりません(基礎式と、入れ替わる流量の
上限は解説 §4)。

```math
\Phi_s = (z + h) + \varepsilon\,(z + h_{ss})
```

平らな閉じた領域で $`\Phi_s`$ が一様になる終状態は、塩水層が一様な状態で、その厚さは塩水体積を面積で割った値です。

```math
H_{ss}^{\infty} = \frac{1}{N}\sum_{i=1}^{N} h_{ss,i}^{0} = \frac{10 \times 21 \times 1\ \mathrm{m}}{21 \times 21} = \frac{10}{21}\ \mathrm{m} = 0.476190\ \mathrm{m},
\qquad H = 1\ \mathrm{m}
```

塩水の流れは慣性を持つので、塩水層はこの終状態を行き過ぎ、東西の壁の間を内部波として往復しながら止まっていきます。
波が小さくなった後の周期は、幅 $`L`$ のプールを速さ $`c`$ の長い内部波が往復する時間です($`h_1`$・$`h_2`$ は上の淡水と
下の塩水の厚さ)。

```math
c = \sqrt{\varepsilon g\,\frac{h_1 h_2}{h_1 + h_2}} = \sqrt{0.025 \times 9.8 \times \frac{0.524 \times 0.476}{1}} = 0.247\ \mathrm{m/s},
\qquad
T = \frac{2L}{c} = \frac{2 \times 42}{0.247} = 340\ \mathrm{s}
```

**地表と地下の受け渡し(C1〜C4)。** 浸透と湧出の水量は地下水の計算が決め、淡塩2層はその内訳を淡水と塩水に分けます
(ENCflow 独自の簡略化。解説 §7、developer.md §47.5・§47.9)。1 ステップの浸透量 $`q^{\mathrm{in}}`$ のうち塩水は、
河床に接する底の塩水から先に入ります(`f_salt_exch = 1`・`2`)。

```math
q_s^{\mathrm{in}} = \min\left(q^{\mathrm{in}},\ h_{ss}\right)
```

湧出量 $`q^{\mathrm{out}}`$ のうちの塩水は、`f_salt_exch = 1` では帯水層の上の淡水から先(淡水で足りない分だけ塩水)、
`= 2` では湧出前の塩水の割合です($`h_g`$・$`h_{gs}`$ は湧出前の値)。

```math
q_s^{\mathrm{out},1} = \max\left(0,\ q^{\mathrm{out}} - (h_g - h_{gs})\right),
\qquad
q_s^{\mathrm{out},2} = q^{\mathrm{out}}\,\frac{h_{gs}}{h_g}
```

2 つの差は $`(h_g - q^{\mathrm{out}})(h_g - h_{gs})/h_g \ge 0`$ なので、1 回の湧出で出る塩水は 2 のほうが多いか等しく、
帯水層に淡水がない($`h_{gs} = h_g`$)ときは同じです。

**C1 の終状態。** 一様で流れがないので、浸透は帯水層の容量 $`s_d s_y`$ = 1.5 × 0.2 = 0.3 m で止まり、それが底の塩水
0.4 m から先に入ります。

```math
H = h_0 - s_d s_y = 0.7\ \mathrm{m},
\quad
H_{ss} = h_{ss}^{0} - s_d s_y = 0.1\ \mathrm{m},
\quad
H_g = H_{gs} = s_d s_y = 0.3\ \mathrm{m}
```

**C2〜C4 で見ること。** C2・C3 の帯水層は全層が塩水なので、どちらの規則でも窪地へ湧く水は塩水です($`H_{ss}/H \to 1`$。
配分をしない `f_salt_exch = 0` なら 0)。C4 は上に淡水があり、窪地の水の塩水割合は混合比の C4b のほうが大きくなる
はずです。閉じた領域の塩水体積は保たれます。

```math
V_s = \sum_{i} \left(h_{ss,i} + h_{gs,i}\right) = \mathrm{const.}
```

塩水体積が保たれるのは、地下の塩水 zone の流れを合計の側方流の直前と同じ状態(写し)で評価し、出る水の組成を上流側の
セルの組成にそろえるからです(解説 §5、developer.md §47.7)。合計が塩水を下回ったセルでは塩水を削り(整合クランプ
$`h_{ss} \le h`$・$`h_{gs} \le h_g`$)、削った量を台帳 salt.csv の `lost_surf_m3`・`lost_gw_m3` に数えます(解説 §10)。
乾燥判定と行き過ぎの抑制は、側方流と同じ飽和帯厚 $`b = h_{gs}/s_y`$ の単位で行います(developer.md §47.2)。窪地に
溜まった塩水の重さ $`\varepsilon h_{ss}`$ は地下水の水頭に入ります(解説 §8、developer.md §151)。

**壁の敷居(D1・D2)。** 底の流れで辺を越えるのは、上流側の塩水のうち敷居 $`z_{\mathrm{sill}}`$(両側の高い方の地盤と、
堤防・海岸堤防の天端)より上の分だけです(ENCflow の規則。解説 §4、developer.md §47.8)。

```math
h_u' = \max\left(0,\ h_{ss,u} - \max(0,\ z_{\mathrm{sill}} - z_u)\right),
\qquad
z_{\mathrm{sill}} = \max\left(z_u,\ z_d,\ z_{\mathrm{crest}}\right)
```

D では $`h_{ss,u} - (z_{\mathrm{crest}} - z_u)`$ = 1.2 − 2 < 0 なので塩水は越えず、水面は水平なので浅水流も動きません。
終状態は初期のままで、陸の $`H_{ss}`$ = 1.2 m、反対側 0、$`H`$ は陸 1.2 m・反対側 4.2 m です。

**海水浸入の平衡(B)。** 地下の塩水 zone の駆動水頭は $`\Phi_s = \eta + \varepsilon\zeta`$ で、海のセルでは
$`(1+\varepsilon)\eta_{sea}`$ です(鋭利界面の 2 zone の Dupuit 近似[^bear79]。MODFLOW の SWI2 と同じ式[^bakker13]。
解説 §1・§6)。淡水がないと $`\zeta = \eta`$ なので、平衡は水位が潮位にそろった状態です。Ghyben–Herzberg の関係の
淡水がない場合(縮退形)にあたります。

```math
(1+\varepsilon)\,\eta = (1+\varepsilon)\,\eta_{sea}
\ \Rightarrow\
\eta = \zeta = \eta_{sea} = 0.5\ \mathrm{m},
\qquad
H_g = H_{gs} = s_y\,(\eta_{sea} - z_b) = 0.2 \times 2.5 = 0.5\ \mathrm{m}
```

| 記号 | 意味 | 単位 |
|---|---|---|
| $`h`$ / H | 地表の水深(淡塩の合計) | m |
| $`h_{ss}`$ / Hss | 地表の水の最下部の塩水層の厚さ | m |
| $`h_g`$ / Hg、$`h_{gs}`$ / Hgs | 土層の地下貯留(合計)と、その最下部の塩水(どちらも柱状換算の水深) | m |
| $`z`$、$`z_b = z - s_d`$ | 地盤高、帯水層の底 | m |
| $`s_d`$、$`s_y`$ | 土層厚、有効間隙率 | m、— |
| $`\eta`$、$`\zeta`$ | 地下水位、地下の界面の標高 | m |
| $`\varepsilon`$ | 密度差の比 $`(\rho_s - \rho_f)/\rho_f`$ | — |
| $`\Phi_s`$ | 塩水の駆動水頭 | m |
| $`L`$、$`c`$、$`T`$ | プールの東西の幅、長い内部波の速さ、往復の周期 | m、m/s、s |
| $`q^{\mathrm{in}}`$、$`q^{\mathrm{out}}`$ | 1 ステップの浸透量・湧出量(うち塩水は添字 s) | m |
| $`z_{\mathrm{sill}}`$、$`z_{\mathrm{crest}}`$ | 辺の敷居、壁の天端 | m |
| $`\eta_{sea}`$ | 潮位 | m |
| $`V_s`$ | 閉じた領域の塩水体積(柱状換算の和) | m |

## 判定

**1. A の回帰。** `Run.sh`・`Run_MPI.sh` の後段の `Compare_ref.sh` が、`result/Log.txt` を `reference/Log.txt` と
比べます。Runge の列(4 列目)を含むすべての数値が、印字の最終桁まで一致すること(`ULP = 0`・
`RTOL = 0`)。`param.txt` も reference と同じであること。Log.txt の列は平均水深 S(淡塩の合計)・Runge・ex_flux・Cn_max・
h_max・V_max で、塩水の列はありません。この項目が見るのは浅水流の合計が動かないことで、塩水層は判定しません。

**2. C1 の解析終状態**(`Check_exch.py`。全 64 セル)。

```math
\frac{\max_i \lvert a_i - a^{\mathrm{ex}} \rvert}{a^{\mathrm{ex}}} < 10^{-12},
\qquad
(a,\ a^{\mathrm{ex}}) = (h,\ 0.7),\ (h_{ss},\ 0.1),\ (h_g,\ 0.3),\ (h_{gs},\ 0.3),\ (h_{ss} + h_{gs},\ 0.4)
```

**3. C2・C3 の窪地の水が塩水であること。** 窪地 P は z < −0.25 m のセル(z = −0.5 m の 3 列 × 8 行 = 24 セル)です。

```math
\frac{\sum_{i \in P} h_{ss,i}}{\sum_{i \in P} h_i} \ge 0.99
```

**4. C2・C3 の塩水体積。** 初めの塩水 $`h_{gs}^{0}`$ は `data_salt/hgs0_slope.txt`(和 34.56 m)。

```math
\left\lvert \frac{\sum_i \left(h_{ss,i} + h_{gs,i}\right)}{\sum_i h_{gs,i}^{0}} - 1 \right\rvert < 10^{-3}
```

**5. C4a・C4b。** 初めの塩水を `data_salt/hgs0_slope_half.txt`(和 17.28 m)として、項目 4 の量が $`10^{-9}`$ 未満で
あること(両方)と、窪地の水の塩水割合の大小。

```math
\left(\frac{\sum_{P} h_{ss}}{\sum_{P} h}\right)_{\mathrm{C4b}} > \left(\frac{\sum_{P} h_{ss}}{\sum_{P} h}\right)_{\mathrm{C4a}}
```

**6. D1・D2 の解析終状態**(`Check_wall.py`)。陸 L は z > −1 m、反対側 R は z < −1 m のセルです。

```math
\frac{\max_{L} \lvert h_{ss} - 1.2 \rvert}{1.2} < 10^{-12},
\quad
\max_{R} \lvert h_{ss} \rvert < 10^{-12}\ \mathrm{m},
\quad
\frac{\max\left(\max_{L} \lvert h - 1.2 \rvert,\ \max_{R} \lvert h - 4.2 \rvert\right)}{1.2} < 10^{-12}
```

C・D の値は、倍精度の保存状態(`save_*/state.dat`・`saltwater.dat`)から読みます。

**7. B の斜めの配分の一致**(`Run_sea.sh`。`Run.sh` と CI では回さない)。B を回したあと、同じ入力に
`salt_diagratio = 0.0` を足した計算が止まり(終了コードが 0 でない)、画面の出力に `salt_diagratio` と
`differs from gw_diagratio` があること(塩水 zone は土層の側方流と通過幅を共有するので、`gw_diagratio` と違う値は
不一致として止める。developer.md §98)。B の平衡の値は判定しません。

## 結果

![結果: A の塩水層厚、C1 の柱、全判定の値](figs/salt.webp)

**図 2** (a) A の塩水層厚の東西分布(行の平均)。塩水層は終状態の解析値(破線)のまわりを内部波として往復していて、300 s は
傾きが入れ替わる途中、600 s は東側へ寄った時刻です。(b) C1 の全セルの平均。地表は上、地下は柱状換算で下に積みます。
浸透した 0.3 m はすべて塩水です。(c) C1〜C4・D1・D2 の判定の値(点)と許容(灰色の帯。縦の線が上限)。0 は白抜きの点で
示します。

![結果: C2〜C4 の 7200 s の縦断と窪地の塩水](figs/salt_exch.webp)

**図 3** (a) C2 の 7200 s の縦断。帯水層は全層が塩水のままで、窪地に溜まった水 0.2549 m もほぼ全部が塩水です。C3 は
0.1 mm 以内で同じです。(b) C4a・C4b の縦断。水面は 0.344 m まで上がり、斜面の下部も湛水します。窪地の塩水の上面
(破線)は、どちらも底から 1 mm 以内です。(c) 窪地の水の塩水割合。上が C2・C3 と許容、下が C4a・C4b。(d) 地表の塩水層の
体積(salt.csv)。桁の違う C4a・C4b は、中の小さい図に描きます。

| 構成 | 判定の量 | 計算 | 許容 | 判定 |
|---|---|---|---|---|
| A | Log.txt と reference | 全列が全時刻で一致(S = 1.00000000000000、h_max 1.0000、V_max 0.0000) | ULP = 0 | 合格 |
| A | 600 s の Hss(判定しない) | 西の端 0.202 m 〜 東の端 0.807 m、平均 0.476190 m(終状態の解析値 0.476190 m) | — | — |
| C1 | H・Hss・Hg・Hgs・Hss + Hgs の相対誤差 | 0・8.3e-16・1.9e-16・1.9e-16・1.4e-16 | < 1e-12 | 合格 |
| C2 | 窪地の Hss/H | 0.99993(H 0.2549 m) | ≥ 0.99 | 合格 |
| C2 | 塩水体積の比 − 1 | −1.3e-5(34.56 → 34.559555 m) | 絶対値 < 1e-3 | 合格 |
| C3 | 窪地の Hss/H | 1.00000(1 との差 1.4e-6。H 0.2550 m) | ≥ 0.99 | 合格 |
| C3 | 塩水体積の比 − 1 | −2.4e-7(34.56 → 34.559992 m) | 絶対値 < 1e-3 | 合格 |
| C4a | 塩水体積の比 − 1、窪地の Hss/H | 絶対値 4.4e-16、0 | < 1e-9 | 合格 |
| C4b | 同上 | 絶対値 3.3e-15、0.0010 | < 1e-9、C4b > C4a | 合格 |
| D1・D2 | 陸の Hss、反対側の Hss、H | 0・0・0 | < 1e-12 | 合格 |

- A: 塩水層は、終状態のまわりを大きく往復していて、600 s ではまだ止まりません。H は全セル・全出力で 1.0000 m のまま、
  台帳の地表の塩水の体積 `vol_surf_m3` は 11 回の記録のすべてで 840.00000 m³ です。塩水層は図と台帳で見るもので、自動の
  判定はありません(判定 1)。
- C1 は倍精度の丸めの範囲で解析終状態です。浸透した 0.3 m は底の塩水から先に入り、Hgs と Hg が一致します。
- C2・C3 は塩水体積がわずかに減ります。減った体積(C2 1.8e-3 m³、C3 3.3e-5 m³。初めは 138.24 m³)は台帳の
  `lost_surf_m3`(地表の整合クランプ)と同じです。C3 はその 83 % が、乾いた窪地に湧き始める最初の 300 s に起き、C2 は
  そこでは 16 % で、残りは湛水した後に少しずつ減ります。この構成に蒸発散・取水はなく、クランプを起こす過程は切り分けて
  いません。
- C4: 判定の窪地は z = −0.5 m の 3 列だけで、斜面の下部 6 列(x = 22〜34 m)も湛水しています。
  C4a では、湧き出す水は帯水層の上部の淡水だけで足り、塩水は地表へ出ません。C4b では、7200 s までに塩水が 0.39 m³ 湧き、
  0.31 m³ が底から浸透して戻ります(台帳の `seep_m3`・`infil_m3`)。窪地の Hss は 0.8 mm(水深は 0.844 m)、斜面の湛水の
  Hss は 1e-3 mm 未満です。地表の塩水の体積は 7200 s でも増えていて(図 3 (d))、定常ではありません。
- D1・D2 は全桁で初期のまま(陸 Hss 1.2 m、反対側 0、H 1.2・4.2 m)です。

**Run.sh に入れていない計算。**

- A を 4 時間まで回した計算: 西の端の Hss の揺れの幅の半分は、600 s ごろの 0.33 m から、1 時間後 0.09 m、2 時間後 0.04 m、
  4 時間後 0.01 m に減り、終状態の解析値に近づきます。小さくなった後の周期は 340 s で、理論の 340 s と同じです。揺れの
  減り方は、比べられる計測がありません。
- A を以前の形(`f_salt_current = 0`。慣性を持たない拡散型)で回した計算: 塩水は往復せずに広がり、600 s の Hss は全セルで
  0.4762 m です(終状態の解析値に出力の 0.1 mm の桁まで一致)。
- B(`Run_sea.sh`): 40,000 s で陸の全セルが Hg = Hgs = 0.5000 m(developer.md §47.7・§16.6)。
- 地下水の側方流の斜めの配分の振り替えなし(`f_gw_opening = 0`。既定は 1): 塩水体積の減りは、C2 で相対 2.6e-5、C3 で
  5.3e-7 に増えます。窪地の Hss/H は、C2 0.9998、C3 1.0000、C4a 0、C4b 0.0009 です。壁沿いの帯水層の通水能が変わるため、
  窪地の水深も 0.2549 m から 0.2495 m に変わります(C2)。
- 地表流の規則の値: C4a の窪地の Hss/H は、試したどの値でも 0 です。C4b(既定で 0.0010)は、`f_scalar_flux = 0` で 0.0003、
  `f_advection_donor = 3` で 0.0009、`f_advection_lateral = 1` で 0.0004、`f_advection_bend = 1` で 0.0009、
  `f_dry_head_cap = 3` で 0.0010、流れの規則の 4 つ(`f_advection_*` と `f_dry_head_cap`)を合わせると 0.0003、
  `f_dry_head_cap = 2`・`f_advection_lateral = 0` の組では 0.0003 です。規則で 4 倍ほど変わる量なので、判定が見るのは保存と
  大小だけです。
- MPI: A・C1〜C4 は 1・2・4 ランク、D1・D2(南北 4 セル)は 1・2 ランクで、出力(C・D は倍精度の保存状態も)が逐次と
  バイト一致します。A を 300 s で保存して再開した計算も、逐次と 1・2・4 ランクのどれでも、通しの計算と最後の状態が
  同じになります。

## 限界

- A の回帰は塩水を見ません。塩水層と塩水体積は図と台帳で確かめるだけです。
- 地表の塩水層は、内部波が砕けるときの散逸と、層の混合(汽水)を表しません。揺れの減り方は界面粗度 `salt_ni` と、格子の波を
  抑える数値の項で決まり、計測と比べていません(進む速さとくさびの長さは [test/saltwedge](../saltwedge/README.md) で理論と
  比べます。実際の河川では観測で校正します。[淡塩2層の章](../../docs/users_guide/salt.md)の「使うときの注意」)。
- 交換の配分は独自の簡略化で、`f_salt_exch = 1` は河床直下の塩水化の上限側、`2` は下限側です。C4 は大小だけを判定し、
  値そのものは地表流の規則と 2 時間の過渡の状態に依ります。
- 塩水体積は、整合クランプが働く所では保たれません(解説 §10)。C2・C3 の減少はその例です。
- D は界面が天端より低い静止の場合だけです。界面が天端を越える場合と、破堤による天端の低下(底の塩水の流れは追わない)は
  確かめていません。
- B と `salt_diagratio` の確認は `Run.sh`・CI で回りません。淡水のある Ghyben–Herzberg の関係は
  [test/freshlens](../freshlens/README.md)、潮汐の伝わり方は [test/gwtide](../gwtide/README.md)、帯水層の底の段は
  [test/gwsill](../gwsill/README.md)、台帳の閉合と経路ごとの値は [test/saltledger](../saltledger/README.md) で確かめます。

## 実行

```
make
./Run.sh          # A の回帰 → C1〜C4(Check_exch.py)→ D1・D2(Check_wall.py)。1 スレッドで CPU 約 11 秒
./Run_MPI.sh 2    # A の回帰を MPI(np = 2)で。逐次の reference と ULP = 0
./Run_sea.sh      # B と salt_diagratio の確認(Run.sh では回さない。result_sea/ に書く)
python3 Fig.py    # 図 1〜3 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

合否は、A を `Compare_ref.sh`(reference との比較)、C を `Check_exch.py`、D を `Check_wall.py` が判定し、`Run.sh` の
終了コードになります。毎 push の CI が `./Run.sh`(逐次)と `./Run_MPI.sh 2` を回し、夜間の CI が逐次の全回帰、MPI
np = 1, 2, 4(A の回帰)、`-fcheck=all` のデバッグビルド(逐次と np = 2 のビット一致)でも回します。`Fig.py` は
`Run.sh` の結果(`result/`・`save_exch_*/`・`save_wall_*/`・`result_exch_*/salt.csv`)を読みます。B の結果は描きません。

| ファイル | 内容 |
|---|---|
| `Run.sh`・`Run_MPI.sh` | A の計算と回帰(`ULP = 0`・全列)。`Run.sh` は続けて `Run_exch.sh`・`Run_wall.sh` を回す |
| `Run_exch.sh`・`Check_exch.py` | C1〜C4 の 5 本の計算と判定 2〜5 |
| `Run_wall.sh`・`Check_wall.py` | D1・D2 の計算と判定 6 |
| `Run_sea.sh` | B の計算と判定 7 |
| `param*.txt` | 9 つの構成 |
| `data_salt/` | 初期の塩水(`hss0.txt`・`hss0_wall.txt`・`hgs0_slope.txt`・`hgs0_slope_half.txt`)、地形と土層厚(`z_slope.txt`・`sd_slope.txt`・`z_wall.txt`)、マスク(`sw.txt`・`rw_wall.txt`・`seaside_wall.txt`) |
| `reference/` | A の Log.txt と param.txt |
| `Fig.py` | 図 1〜3 |

## 関連文書

- [淡塩2層](../../docs/users_guide/salt.md)(設定・台帳 salt.csv・使うときの注意)と
  [解説](../../docs/users_guide/salt_models.md)(§1 基礎式、§3 合計と内数、§4 地表の塩水層、§5 地下の塩水 zone、
  §6 海側境界、§7 地表と地下のやり取り、§8 湛水の塩水層の重さ、§10 塩水の体積)
- developer.md §47(§47.2 ガードの単位、§47.3 検証記録、§47.5 交換の配分、§47.7 塩水 zone の評価の状態と組成、
  §47.8 重力流の敷居、§47.9 混合比)、§16.3(井戸の揚水による海水の引き込みの派生実験)、§16.6、§98、§114.4、§151、
  §266(慣性を持つ底の流れの形)、[docs/swi_plan.md](../../docs/swi_plan.md)
- [test/saltwedge](../saltwedge/README.md)(塩水が進む速さと、くさびの長さ)・[test/saltledger](../saltledger/README.md)・[test/freshlens](../freshlens/README.md)・[test/gwtide](../gwtide/README.md)・
  [test/gwsill](../gwsill/README.md)、例題 [estuary_barrage](../../examples/estuary_barrage/README.md)(f_salt_exch = 1・2 の幅)

## 参考文献

[^bear79]: Bear, J. (1979): *Hydraulics of Groundwater*. McGraw-Hill, New York.(鋭利界面近似と Ghyben–Herzberg 関係)
[^bakker13]: Bakker, M., Schaars, F., Hughes, J. D., Langevin, C. D. and Dausman, A. M. (2013): Documentation of the Seawater Intrusion (SWI2) Package for MODFLOW. *U.S. Geological Survey Techniques and Methods*, 6-A46.(2 zone 鋭利界面法の実用実装)
