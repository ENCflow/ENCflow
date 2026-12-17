# test/wqbound — 水質の台帳の系外との出入りと、水位規定セル

[English](en/README.md)

水質(`fn_wq`)の物質が系外とやり取りする 3 つの経路 — 海域マスクの海セル・開いた辺・水位規定セル — を、
台帳 `wq.csv` が数え切るか(閉合)を確かめる検定です。あわせて、水位規定セルが輸送物質にとって「系外の水」として働き、
流れ込んだ物質を溜めずに系外へ出し、逆流のときは境界濃度の水を入れることを確かめます。台帳の列と閉合の式は
[水質](../../docs/users_guide/wq.md#出力確認)の章に、水位規定セルの扱いは[境界条件](../../docs/users_guide/boundary.md)の章の
「水位規定セル群」にあります。

2 つの構成とも、台帳は全行で入力の 3e-8 以内で閉じます(台帳の印字の有効 8 桁の丸めの大きさ)。逆流の構成では、濃度が
初期の 1 mg/L を超えず、規定セルの隣の濃度が逆流の後に境界濃度 0.5 mg/L になります。

**目次**

- [構成](#構成)
- [理論](#理論)
- [判定](#判定)
- [結果](#結果)
- [限界](#限界)
- [実行](#実行)
- [関連文書](#関連文書)

## 構成

![配置図: param.txt の平面と縦断、param_rev.txt の縦断と外力](figs/setup.webp)

**図 1** 配置。(a) param.txt の平面(色と等高線は地盤高)。西の辺の 2 セル(行 4・5)から区間流入を入れ、(10, 5) に
点源を置きます。物質は 3 つの経路から系外へ出ます。東端の列 38 の海セル、北の辺の自由流出、南の行の (30, 8) の
水位規定セル(排水口)です。西と南の辺は壁です。海域マスクは列 38〜40 ですが、`f_masktype = 2` は陸に接する 1 列だけを
領域に残すので、列 39・40 は領域外です。(b) param.txt の北と南の端の行の縦断。(c) param_rev.txt の縦断。水深 1 m・
濃度 1 mg/L の水を満たし、東端のセルが水位規定セルです。(d) param_rev.txt の外力。0〜60 分に西端から清水を湧き出させ、
60〜90 分に規定水位を 0 m から 0.5 m へ上げます。

| 項目 | param.txt | param_rev.txt |
|---|---|---|
| 領域 | 40 × 8 セル(Δx = Δy = 10 m)。陸 37 列と海セル 1 列 | 30 × 1 セル(Δx = Δy = 10 m) |
| 地盤 | 西端で 0.60 m(南の行)〜0.67 m(北の行)。東へ 1/667 で下る(`data_wqbound/z.txt`) | 一様に −1 m |
| 粗度 n | 0.03 | 0.03 |
| 初期 | 乾いている(物質 0) | 水位 0 m(水深 1 m)、濃度 1 mg/L(`wq_c0`。3000 g) |
| 入力 | 区間流入 0.5 m³/s(行 4・5)、境界流入濃度 2 mg/L(`wq_in_conc`)。点源 0.1 g/s(`wq_pt_load`) | 西端のセルの湧き出し(内部ソース)0.5 m³/s の清水。0〜60 分 |
| 出口 | 海セル(列 38。潮位なし)、北の辺の自由流出(`f_bc_n = 1`)、水位規定セル (30, 8)(`stage_eta = −999` の排水口) | 東端の水位規定セル (30, 1)。規定水位 0 m、60〜90 分に 0.5 m へ上げる。境界濃度 0.5 mg/L(`wq_stage_conc`) |
| 計算時間 | 3600 s(Δt = 0.5 s) | 7200 s(Δt = 0.1 s) |
| 出力 | 台帳 5 分ごと(`dt_recrd`)、濃度 C 30 分ごと | 台帳 5 分ごと、濃度 C 10 分ごと(小数 4 桁) |

| 構成 | 確かめること | 判定の項目 |
|---|---|---|
| param.txt | 3 つの経路から出る物質を台帳が数え切る。各経路が働く | 回帰・1・2 |
| param_rev.txt | 規定セルへ出た物質が戻らない。逆流で境界濃度の水が入る | 1・3・4・5 |

## 理論

**台帳の閉合。** 地表の質量は、柱状物質量 $`c_q`$(水柱の単位面積あたりの質量)のセルの和です。輸送のカーネルは、
連続式と同じエッジの流量 $`m_e`$ に面の濃度 $`C_e`$ を掛けた流束で $`c_q`$ を更新します。台帳は、面を通る同じ質量を
行き先ごとに積みます(海セルへ、開いた辺から外へ、開いた辺から内へ)。

```math
c_{q,i}^{n+1} = c_{q,i}^{n} - \frac{\Delta t}{A_i} \sum_{e} m_e\,C_e,
\qquad
\Delta O_{\mathrm{sea}} = \Delta t \sum_{e\,:\,i \to \mathrm{sea}} m_e\,C_e
```

同じ値を足し引きするので、全体系の質量は次の式で閉じます。閉合は輸送の離散化の精度によらず成り立ち、残るのは丸めと
台帳の印字(es15.7。有効 8 桁)の桁だけです。

```math
M(t) = M(0) + \sum_k I_k(t) - \sum_k O_k(t),
\qquad
M = \sum_i c_{q,i}\,A_i
```

$`I_k`$ は入力の累積(`in_point_g`・`in_edge_g`・`in_stage_g` など)、$`O_k`$ は流出と除去の累積(`out_sea_g`・`out_edge_g`・
`out_stage_g`・`decay_g` など)です。建物の有効面積率や河道幅の係数がある計算では $`M`$ の和にそれも掛けます
(この検定では 1)。台帳の数え方は ENCflow 独自です(developer.md §30.9)。

**海セルと開いた辺。** 海セルは輸送の受け手から外されています。陸から海セルへの面を通る質量は陸のセルから減り、
どこにも足されないので、系外へ出ます($`O_{\mathrm{sea}}`$)。潮位を与えないこの構成では海セルの水深は 0 で、
海から陸への流れはありません。開いた辺から外へ出る分は $`O_{\mathrm{edge}}`$、区間流入の面から入る分は $`I_{\mathrm{edge}}`$ で、
区間流入の面の濃度は境界流入濃度です。区間流入の濃度の表は m_wq がステップの最後に埋めるので、最初の 1 ステップは
清水で入ります(handoff 1l)。入力の累積の期待値は次のとおりです。

```math
I_{\mathrm{edge}} = Q\,C_{\mathrm{in}}\,(T - \Delta t) = 0.5 \times 2 \times (3600 - 0.5) = 3599.5\ \mathrm{g},
\qquad
I_{\mathrm{point}} = L\,T = 0.1 \times 3600 = 360\ \mathrm{g}
```

**水位規定セルは系外の水。** 水位規定セルは水深を規定水位で上書きするセルです。輸送物質にとっても系外の水にするため、
毎ステップ、規定セル $`s`$ の柱状量を境界濃度 × 水深に置き直し、その差を台帳に積みます。この扱いは ENCflow 独自です
(developer.md §30.9)。

```math
\delta = \left(c_{q,s} - C_b\,h_s\right) A_s,
\qquad
c_{q,s} \leftarrow C_b\,h_s,
\qquad
O_{\mathrm{stage}} \leftarrow O_{\mathrm{stage}} + \max(\delta, 0),
\quad
I_{\mathrm{stage}} \leftarrow I_{\mathrm{stage}} + \max(-\delta, 0)
```

param.txt の排水口($`\eta = -999`$ m)では $`h_s = 0`$ なので、流れ込んだ物質はすべて $`O_{\mathrm{stage}}`$ として出て、
何も戻りません。param_rev.txt で規定水位を上げると、規定セルから入る水は境界濃度 $`C_b`$ を持ちます。規定セルの現在量
$`C_b h_s A_s`$ は地表の質量に含みます。

**濃度の上限と境界濃度。** param_rev.txt で混ざるのは、初期の水(1 mg/L)、湧き出しの清水(0)、規定セルから入る水
(0.5 mg/L)だけです。既定の面の濃度(リンクごとの MUSCL)は、van Leer の限定器[^vanleer79]で面の濃度を風上と風下の
セルの濃度の間に限ります。

```math
C_e = C_{\mathrm{up}} + \tfrac{1}{2}\,\psi(r)\,\left(C_{\mathrm{dn}} - C_{\mathrm{up}}\right),
\qquad
\psi(r) = \frac{r + \left| r \right|}{1 + \left| r \right|},
\qquad
r = \frac{C_{\mathrm{up}} - C_{\mathrm{uu}}}{C_{\mathrm{dn}} - C_{\mathrm{up}}}
```

$`0 \le \psi < 2`$ なので、濃度は 0〜1 mg/L に収まるはずです。規定セルが流れ込んだ物質を溜めて逆流で返すと、上限の
1 mg/L を超える濃度が現れます(判定 3 はこの誤りを捉えます。その場合の値は developer.md §30.9)。逆流で入る水は
$`C_b`$ を持つので、規定セルの隣のセルは、入った水で満たされると $`C_b`$ = 0.5 mg/L になります。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`c_q`$ | 柱状物質量(水柱の単位面積あたりの質量) | g/m² |
| $`C`$ | 濃度 $`c_q/h`$ | mg/L = g/m³ |
| $`h`$ | 水深(矩形換算) | m |
| $`A`$ | セルの面積(100) | m² |
| $`M`$ | 全体系の質量(`mass_*_g` の和) | g |
| $`I_k`$, $`O_k`$ | 台帳の入力の累積と、流出・除去の累積 | g |
| $`m_e`$ | エッジの流量(セルから外向きを正) | m³/s |
| $`C_e`$ | エッジの面の濃度 | g/m³ |
| $`C_{\mathrm{up}}`$, $`C_{\mathrm{dn}}`$, $`C_{\mathrm{uu}}`$ | リンクの風上・風下・さらに風上のセルの濃度 | g/m³ |
| $`\psi`$, $`r`$ | van Leer の限定関数と、濃度の勾配の比 | — |
| $`C_b`$ | 水位規定セルの境界濃度(`wq_stage_conc`) | mg/L |
| $`Q`$, $`C_{\mathrm{in}}`$ | 区間流入の流量と境界流入濃度 | m³/s, mg/L |
| $`L`$ | 点源の負荷 | g/s |
| $`T`$, $`\Delta t`$ | 計算時間と時間刻み | s |

## 判定

判定 1〜5 は `Check_wqbound.py` が行います。台帳の各列は `wq.csv` の値です。

**回帰**(param.txt)。`result/Log.txt` と `result/wq.csv` を reference と比べます(`Compare_ref.sh`、ULP = 0)。
ファイルがバイト一致なら合格です。違えば数値を 1 つずつ比べ、印字の最終桁で 1 つの差も許しません。Log.txt の 4 列目
(Runge の割合)を含む全列を比べます。param.txt が reference/param.txt と違うときは、比較できないと報告します。

**1. 台帳が閉じる**(両構成、wq.csv の全行)。和は入力の 8 列(`in_point_g`・`in_area_g`・`in_map_g`・`in_rain_g`・
`in_gwc_g`・`in_bldup_g`・`in_edge_g`・`in_stage_g`)、流出・除去の 5 列(`decay_g`・`to_gwc_g`・`out_sea_g`・
`out_edge_g`・`out_stage_g`)、質量の 5 列(`mass_surface_g`・`mass_gw_g`・`mass_pool_g`・`mass_dam_g`・`mass_rs_g`)です。

```math
\frac{\left| M(0) + \sum_k I_k(t) - \sum_k O_k(t) - M(t) \right|}{\max\left(M(0) + \sum_k I_k(t),\ 1\ \mathrm{g}\right)} \le 10^{-6}
```

**2. 2 つの入力と 3 つの経路が働く**(param.txt、最後の行)。

```math
I_{\mathrm{point}} > 0,\quad I_{\mathrm{edge}} > 0,\quad O_{\mathrm{sea}} > 0,\quad O_{\mathrm{edge}} > 0,\quad O_{\mathrm{stage}} > 0
```

**3. 濃度が初期の 1 mg/L を超えない**(param_rev.txt)。10 分ごとの濃度の出力 13 枚(C0000〜C0012)の全セルで判定します。

```math
\max_{n,\,i} C_i^{(n)} \le 1 \times \left(1 + 10^{-6}\right)\ \mathrm{mg/L}
```

**4. 規定セルの西隣が境界濃度になる**(param_rev.txt、最後の出力 C0012 の i = 29)。

```math
\left| C_{29} - 0.5 \right| \le 10^{-3}\ \mathrm{mg/L}
```

**5. 規定セルとの出入りがある**(param_rev.txt、最後の行)。

```math
I_{\mathrm{stage}} > 0,\quad O_{\mathrm{stage}} > 0
```

## 結果

![結果: 台帳の時系列と閉合残差、逆流の濃度](figs/wqbound.webp)

**図 2** (a) param.txt の台帳。入力の累積、3 つの経路への流出の累積、地表の質量です。破線は「初期の質量 + 入力 − 流出」で、
地表の質量に重なります。(b) 閉合の相対残差(判定 1)。灰色の帯は許容(1e-6 以下)です。残差 0 の行は 3e-12 に描いています。
(c) param_rev.txt の濃度の縦断(規定セルを除く)。60 分は押し出した後、80 分は逆流の途中、120 分は終わりです。
(d) 判定 3・4 の値。全セルの最大濃度と、規定セルの西隣(i = 29)の濃度です。終わりの灰色の幅は判定 4 の許容
(0.5 ± 0.001)です。(e) param_rev.txt の台帳。

| 項目 | 構成 | 計算値 | 期待・許容 | 判定 |
|---|---|---|---|---|
| 回帰(Log.txt・wq.csv) | param.txt | identical | ULP = 0 | 合格 |
| 1. 閉合の相対残差(13 行の最大) | param.txt | 2.0e-8 | ≤ 1e-6 | 合格 |
| 2. 入力 in_point_g・in_edge_g | param.txt | 360.0・3599.5 g | > 0(期待 360・3599.5 g) | 合格 |
| 2. 流出 out_sea_g・out_edge_g・out_stage_g | param.txt | 764.9・364.8・621.6 g | > 0 | 合格 |
| 1. 閉合の相対残差(25 行の最大) | param_rev.txt | 2.5e-8 | ≤ 1e-6 | 合格 |
| 3. 最大濃度(13 枚) | param_rev.txt | 1.0000 mg/L | ≤ 1 × (1 + 1e-6) | 合格 |
| 4. 規定セルの西隣の最終濃度 | param_rev.txt | 0.5000 mg/L | 0.5 ± 0.001 | 合格 |
| 5. in_stage_g・out_stage_g | param_rev.txt | 1263.6・2404.0 g | > 0 | 合格 |

- param.txt の終わりの内訳は、入力 3959.5 g = 流出 1751.4 g(海 764.9・北の辺 364.8・水位規定セル 621.6)+ 地表 2208.1 g です。
  北の辺からは最初の 5 分で流出が始まり(1.2 g)、水位規定セルへは 20〜25 分、海セルへは 30〜35 分に始まります。
  地表の質量は 45 分以降 2208〜2222 g でほぼ一定です。
- param.txt の排水口は常に乾いているので、規定セルから戻る量 `in_stage_g` は 0 です。
- param_rev.txt の 60 分の `out_stage_g` 1850.1 g は、最初のステップで規定セルの柱状量を初期の 1 mg/L から境界濃度の
  0.5 mg/L に置き直した 50 g(1 m × 100 m² × 0.5 g/m³)と、湧き出した清水 1800 m³ が押し出した元の水の 1800 g です。
  - 最初のステップの 50 g は、param_rev.txt の写しで台帳を 10 秒ごとに書いて確かめました(Run.sh に入れていない計算)。
  - 60 分の縦断(図 2 (c))では東端の近くがまだ 1 mg/L で、押し出された水は初期の濃度のままです。
- 60〜90 分に規定水位を上げると、規定セルから 0.5 mg/L の水が入ります(`in_stage_g` が 804.6 g 増える)。最大濃度は
  1.0000 mg/L のままで、元の水は清水と境界濃度の水に混ざり、120 分には 0.958 mg/L に下がります。
- 90 分以降は規定水位が一定でも、水路の水が規定セルとの間で揺れ続けます(周期約 5 分の静振)。
  - この 30 分に `out_stage_g` と `in_stage_g` はどちらも 459 g 増えますが、出入りする水はどちらも 0.5 mg/L 前後なので、
    地表の質量は 1853〜1860 g でほぼ一定です。
  - 周期 308 s は、param_rev.txt の写しで規定セルの西隣の流速を 10 秒ごとに書いて測った値です(Run.sh に入れていない計算)。
    一端が閉じ、他端の水位が決まった水路の固有周期 4L/√(gH) = 313 s(L = 300 m、H = 1.5 m)に近い値です。
- 閉合残差 2e-8 は台帳の印字(有効 8 桁)の丸めの大きさで、判定 1 の許容(1e-6)まで 40 倍の余裕があります。

## 限界

- 閉合は、台帳と濃度の更新が同じ流束を使うことの確認です。輸送の精度(数値拡散など)は確かめません。輸送の精度は
  [test/tracer](../tracer/README.md) で確かめます。
- 判定 3 は 10 分ごとの濃度の出力(小数 4 桁)を見ます。出力の間の一時的な超過や、5e-5 mg/L より小さい超過は捉えません
  (許容の 1e-6 は出力の桁より細かい)。
- 潮位を与えないので、海セルの水深は 0 で、海から陸へ入る水はありません。海から入る水の濃度(`wq_sea_conc`)は
  [test/wqsalt](../wqsalt/README.md) で確かめます。
- 境界濃度を持つのは水質だけです。浮遊砂・塩水層・流木・瓦礫にとっても規定セルは系外の水(境界濃度は清水)ですが、
  この検定では確かめません。
- 再開(save/restore)は確かめません。区間流入の濃度を使う param.txt は、再開直後の 1 ステップが清水で入るため、再開すると
  連続ランと一致しません(handoff 1l)。
- 地下水・取水などのほかの経路は使いません。構造物・取水が運ぶ質量は [test/wqstruct](../wqstruct/README.md) で確かめます。

## 実行

```
make
./Run.sh            # 逐次(2 構成で約 4 秒以下)
./Run_MPI.sh 2      # MPI(param.txt だけ。N ランク。既定 2)
python3 Fig.py      # 図 1・図 2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

Run.sh は、param.txt の Log.txt・wq.csv を reference と比べ(回帰)、`Check_wqbound.py` で判定 1・2 を行います。続けて
param_rev.txt を回し、判定 1・3・4・5 を行います。Run_MPI.sh は param.txt を N ランクで回し、Log.txt・wq.csv を
逐次の reference と ULP = 0 で比べてから、判定 1・2 を行います(param_rev.txt は回しません)。

| ファイル | 内容 |
|---|---|
| `param.txt` | 3 つの経路の構成(回帰の reference と比べる) |
| `param_rev.txt` | 逆流の構成 |
| `data_wqbound/z.txt`・`sw.txt` | 地盤高と海域マスク(列 38〜40) |
| `Run.sh`・`Run_MPI.sh` | 実行・回帰・判定 |
| `Check_wqbound.py` | 判定(`closure` が 1、`paths` が 2、`reverse` が 3〜5) |
| `Fig.py` | 図 1・図 2 |
| `reference/` | 回帰の基準(param.txt・Log.txt・wq.csv) |
| `result/`・`result_rev/` | 計算結果(台帳 wq.csv、濃度 C と水深 H の分布) |

## 関連文書

- [水質](../../docs/users_guide/wq.md) — 台帳の列と閉合の式(「出力・確認」)
- [境界条件](../../docs/users_guide/boundary.md) — 水位規定セル群と、輸送物質にとっての系外の水
- [移流項のスキーム](../../docs/users_guide/advection.md) §7 — スカラー輸送の面の濃度
- developer.md §30.8(海セルの扱い)・§30.9(系外との出入りの台帳と水位規定セル)
- [test/wqstruct](../wqstruct/README.md)・[test/wqsalt](../wqsalt/README.md)・[test/tracer](../tracer/README.md)

## 参考文献

[^vanleer79]: van Leer, B. (1979): Towards the ultimate conservative difference scheme V. A second-order sequel to Godunov's method. *J. Comput. Phys.*, 32, 101–136.(MUSCL と限定器)
