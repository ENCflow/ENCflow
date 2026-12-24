# 検証の一覧(ベリフィケーションとバリデーション)

[ユーザーガイドの目次へ](users_guide.md) | [検証ケースの一覧](../test/README.md) | [例題の一覧](../examples/README.md)

計算の結果を、何と比べて、どこまで合い、どこが合わないかを、分野ごとにまとめた一覧です。分野ごとに表が 2 つあります。

- **解析解・理論と比べる**(ベリフィケーション): 基礎式を正しく解いているかを見ます。
- **実験・現地観測と比べる**(バリデーション、妥当性確認): その基礎式で、現実の現象をどこまで表せるかを見ます。

表の後に、保存則や性質だけを確かめるケースと、比べる相手のまだない例題を挙げます。計算したい現象がどちらの表にもなければ、
その計算はまだ確かめられていません。

**目次**

- [表の読み方](#表の読み方)
- [分野ごとのまとめ](#分野ごとのまとめ)
1. [浅水流・河道・氾濫](#1-浅水流河道氾濫)
2. [降雨流出・蒸発散・積雪](#2-降雨流出蒸発散積雪)
3. [地下水・淡塩2層](#3-地下水淡塩2層)
4. [構造物・都市排水](#4-構造物都市排水)
5. [津波・段波・非静水圧の波](#5-津波段波非静水圧の波)
6. [沿岸の波・流れ・漂砂](#6-沿岸の波流れ漂砂)
7. [土砂・地形変化](#7-土砂地形変化)
8. [土石流・崩壊・雪崩](#8-土石流崩壊雪崩)
9. [流木・瓦礫](#9-流木瓦礫)
10. [水質](#10-水質)
11. [氷河・溶岩・火山](#11-氷河溶岩火山)
12. [格子の連結・外部連携・入出力](#12-格子の連結外部連携入出力)

## 表の読み方

数値計算の検証には、問いの違う 2 つがあります[^ver][^val]。

| | ベリフィケーション | バリデーション(妥当性確認) |
|---|---|---|
| 問い | 基礎式を正しく解いているか | その基礎式で、現実の現象をどこまで表せるか |
| 比べる相手 | 解析解、理論の値、独立に作った計算 | 実験、現地の観測 |
| 分かること | プログラムの誤り、離散化の誤差の大きさ | 式の簡略化・係数・入力の誤差まで含めた、実際のずれ |
| 分からないこと | 式が現象に合うか | ずれの原因がどれか。比べた条件の外でも合うか |

どちらか一方では足りません。基礎式を正しく解いていても、式が現象に合わなければ、現実とは合いません。実験と合っていても、2 つの
誤差が打ち消し合っただけのことがあります。たとえば運河のトレーサの計算([canal_tracer](../examples/canal_tracer/README.md))で
ピークの濃度が計測に近いのは、式に入っていない広がり(水深方向の流速の差による)の不足を、格子の数値拡散と横断方向の混ざりすぎが
隠したためでもありました。実験との比較は、格子や設定を変えても合うかまで見て読みます。

表の数値と言葉は、次の決まりで書きます。

- **数値**: 各ケースの README の要約です。「0.98 倍」は計算 ÷ 比べた相手、「+3 %」「−2 %」は相手からのずれ、「1e-6 以内」は
  相対の差です。条件・格子・図と、比べた相手の文献は、「ケース」の列のリンク先にあります。食い違うときは、リンク先の値が正しい値です。
- **独立な計算**: 解析解のない問題で、別のプログラム・別の解き方・細かい格子の計算と比べた行です。同じ式を解いているので、式が現象に
  合うかは分かりません。
- **経験則**: 多くの実験や観測をまとめた式や範囲と比べた行です。もとのデータのばらつきが大きいので、1 つの実験を再現するより弱い
  確かめです。
- **判定しない**: 値を示すだけで、自動の合否に入らない比較です。検証ケース(`test/`)のほかの行は、許容を決めて自動で合否を
  出します。例題(`examples/`)の値は計算したときの記録で、自動では確かめ直しません。
- **設定の名前**: `f_overfall = 1` のように書いた値は、その設定で計算した値です。既定のままの値も並べます。
- **合う範囲**: 合うと言えるのは、比べた条件・格子・設定の近くだけです。自分の計算に近い行を探し、地形・水深・流速・格子幅が違う分は、
  合うとは限らないものとして扱ってください。

## 分野ごとのまとめ

何と比べたかの見取り図です。

| 分野 | 解析解・理論 | 実験・現地観測 |
|---|---|---|
| [1. 浅水流・河道・氾濫](#1-浅水流河道氾濫) | ダム破壊、等流、段落ち・越流、合流、抗力のある流れ | 曲がる水路のダム破壊、市街地と破堤の模型、高水敷の樹林 |
| [2. 降雨流出・蒸発散・積雪](#2-降雨流出蒸発散積雪) | V 字流域・斜面の流出、不飽和浸透、貯留関数法、水田、蒸発散と融雪の式 | 森林の斜面・小流域の浸透と流出 |
| [3. 地下水・淡塩2層](#3-地下水淡塩2層) | 河岸の貯留、地下水の盛り上がり、潮汐の応答、淡水レンズ、塩水の受け渡し | 淡水レンズの水槽、島の塩淡境界の観測 |
| [4. 構造物・都市排水](#4-構造物都市排水) | カルバート、階段からの浸水、立体交差、ダムの運転、管路の平衡 | まだない |
| [5. 津波・段波・非静水圧の波](#5-津波段波非静水圧の波) | 定在波、孤立波、波の分裂、動く海底がつくる波 | 砕ける波の遡上、蛇行水路の段波、港と樹林の模型の津波、砂丘を削る津波の大型水路 |
| [6. 沿岸の波・流れ・漂砂](#6-沿岸の波流れ漂砂) | 浅水変形・屈折・砕波、反射、波による水位の変化と沿岸流、漂砂の式 | 離岸流の水槽、沿岸漂砂の経験則 |
| [7. 土砂・地形変化](#7-土砂地形変化) | 斜面クリープ、風化、溶食、掃流砂・浮遊砂、岩盤の下刻、谷の間隔 | 移動床の河川模型、堆砂デルタの形(観測の範囲) |
| [8. 土石流・崩壊・雪崩](#8-土石流崩壊雪崩) | 平衡濃度、等流、斜面の安全率、動き出し、雪崩、岩盤の侵食 | 扇状地の水路実験、決壊のピーク流量と雪崩の到達距離の経験則 |
| [9. 流木・瓦礫](#9-流木瓦礫) | 流木の堰上げと捕捉、カルバートの詰まり、木の流出と倒伏 | まだない |
| [10. 水質](#10-水質) | 数値拡散、完全混合、塩の析出と溶解、洗い出し | 街路の土砂の洗い出し、運河のトレーサ(現地) |
| [11. 氷河・溶岩・火山](#11-氷河溶岩火山) | 氷のドームの広がり、溶岩の広がりと停止 | 氷河の侵食の速さ(実測の範囲) |
| [12. 格子の連結・外部連携・入出力](#12-格子の連結外部連携入出力) | 流量の測線、入れ子の格子を渡る波、BMI、GeoTIFF | 対象外 |

実験・現地観測の多くは、室内の実験と模型です。現地の観測と直接比べたのは、次の 3 つだけです。

- 運河に流したトレーサ([canal_tracer](../examples/canal_tracer/README.md))
- 島の淡水レンズ([freshlens_island](../examples/freshlens_island/README.md))
- 森林の斜面と小流域の浸透と流出([vz_tani2023](../examples/vz_tani2023/README.md))

流域の洪水、都市の浸水、津波の浸水、土石流、火山、氷河、積雪の計算は、現地の記録とまだ比べていません。これらの例題の多くは、
仕組みを見るために地形と外力を簡略化したもので、実際の災害をどこまで再現できるかは分かっていません。実務に使うときは、対象の場所の
記録と比べて確かめてください。

## 1. 浅水流・河道・氾濫

等流や緩やかに変わる流れの水深・流速は、理論と 1 % ほどの差で合います。系統的にずれるのは、乾いた床へ進む前縁(遅れる)、
格子幅より高い段を越える流量(既定の設定では絞りすぎる)、狭い V 字の谷の流量(少なめ)、合流の損失(小さめ)です。
実験と比べると、水深の多くは 2 割ほどまでの差で合います。合わないのは、曲がりの内側や樹林の中の遅い流れと、
破堤の氾濫が広がる速さです。

### 解析解・理論と比べる

| 対象 | 比べる相手 | 合い方 | ケース |
|---|---|---|---|
| 濡れた床のダム破壊(段波) | Stoker の解析解 | 段波の進んだ距離 +1.2 %(時間刻みで −0.3〜+3.4 %)、後ろの水深 −1.5 %・流速 +1.2 %。判定しない | [test/dambreak](../test/dambreak/README.md) |
| 乾いた床へ広がるダム破壊 | Ritter の解析解 | 水の重心 1.7 % 以内、水深の分布の差 1.3〜2.0 %。前縁は 12〜18 % 遅れる(既定の `f_front_velocity = 0` は 16〜30 %) | [test/dryfront](../test/dryfront/README.md) |
| 一様流の上を進む小さな山 | 線形の長波の理論 | `f_time_center = 1` で山の高さが 1.6〜2.2 % 低い。既定は下流へ進む山が 12 % 高く、上流へ進む山が 5 % 低い | [test/timecenter](../test/timecenter/README.md) |
| 直線水路の等流 | Manning の式 | 水深・流速とも 0.1 % 以内(1 セル幅と 5 セル幅) | [test/uniflow](../test/uniflow/README.md) |
| 1 セル幅の河道へ横から入る流れ | 空間変化流の常微分方程式 | 水深 0.998〜1.000 倍。90° の屈曲による余分な損失は 0.000 m | [test/bendloss](../test/bendloss/README.md) |
| 段落ちの水面形と跳水の位置 | 限界流・不等流・跳水の 1 次元の理論 | 池の水深 ±1.2 %。落ちる手前の棚の上は 4〜10 % 深く、跳水は 50〜112 m(1〜2 セル)上流に立つ | [test/brink](../test/brink/README.md) |
| 地形で表した堰・崖を越える流量 | 限界流の理論 | `f_overfall = 1` で 0.83〜1.02 倍(低い段の 1 本は 1.35 倍)。既定の 0 は 0.10〜8.55 倍で、段が高いほど小さい | [test/overfall](../test/overfall/README.md) |
| 堤防・海岸堤防・畦畔の壁の越流 | 壁の長さあたりの越流の式 | 向きだけで決まる理論値に 0.5 % 以内。その値は、格子に斜めの壁で式より最大 8 % 大きい。壁ぎわの陸の流速は 0.6 % 以内 | [test/wallflow](../test/wallflow/README.md) |
| 合流の損失による堰上げ | 1 次元の運動量の理論 | 小さく出る。損失なしを 0、理論を 1 とした位置で 0.33〜0.88。格子を細かくすると理論に近づく | [test/tjunction](../test/tjunction/README.md)<br>[confluence_backwater](../examples/confluence_backwater/README.md) |
| 本川の水位が支川に及ぶ範囲(背水) | 1 次元の漸変流の式 | 水深の差 2 cm 以内。及ぶ範囲の差は格子 1 つ分(100 m)以内 | [confluence_backwater](../examples/confluence_backwater/README.md) |
| V 字の谷を下る流れの横断分布と流量 | 列ごとの流速が流動深だけで決まる厳密解 | 流量は 4 近傍で 1 % 以内、既定の 8 近傍で 0.84〜0.97 倍 | [test/vchannel](../test/vchannel/README.md) |
| 急斜面の薄い流れと、掃流による侵食の始まり | 斜面に沿う式・水平投影の式の解析解 | 水深 1.002〜1.004 倍。侵食の始まる位置は +0.5〜+5 % | [test/slopefric](../test/slopefric/README.md) |
| 急な湖底を渡る長波と、斜面の薄い層の波 | 線形の長波の走時・薄い層の式の波速 | `f_gravity_correction = 3` で走時 0.2〜1.0 %、波速 1.007 倍。既定の 2 は走時が最大 1.10 倍、波速 +16 % | [test/steepwave](../test/steepwave/README.md) |
| 渦動粘性による噴流の広がり | 拡散方程式の解析解 | 差は最大で初めの流速の 0.14 %(格子幅を半分にすると 0.05 %) | [test/diffusion](../test/diffusion/README.md) |
| 前処理の窪地充填の水位 | 独立な計算(同じ水位を別の方法で求める) | 差 0 | [test/filldep](../test/filldep/README.md) |
| 樹林・家屋の抗力のある等流と、樹林帯の堰上げ | 抗力の釣り合い・1 次元の漸変流の式 | 等流の水深・流速 1e-4 以内。堰上げの高さ 0.4 % 以内 | [test/vegdrag](../test/vegdrag/README.md)<br>[test/bldgdrag](../test/bldgdrag/README.md) |
| 占有率から作った粗い格子の河道の通水 | Manning の等流・独立な計算(細かい格子) | 格子に斜めの川(幅 1.6〜3 セル)の流量が 0.90〜1.03 倍。占有率 50 % で河道を決めると 0.40〜1.03 倍 | [coarse_channel](../examples/coarse_channel/README.md) |

### 実験・現地観測と比べる

| 対象 | 比べる相手 | 合う所 | 合わない所 | ケース |
|---|---|---|---|---|
| 直角に曲がる水路のダム破壊流 | 室内の実験(Soares Frazão・Zech 2002) | 前縁の到達が 7 点とも 0.11 s 以内。外側の壁の水位の差は平均 12 mm(水位の平均 120 mm) | 遡る段波が 0.3 m ほど遅れ、曲がりの先の外側の壁の水位が 16〜30 mm 低く、内側の遅い流れの幅が半分。既定の `f_overfall = 0` では、前縁の到達が 2.2〜2.7 倍の時刻に遅れる | [dambreak_bend](../examples/dambreak_bend/README.md) |
| 市街地の建物の間を流れる洪水 | 縮尺 1/100 の模型実験 12 本(Testa ら 2007) | 街区の 8 点の水深の RMSE が平均 0.74〜1.32 cm(水深の 2 割前後。文献の浅水流の計算と同程度) | 流入口のすぐ下流が 1.2〜1.8 倍深い。先端が 0.2〜1.1 s 早い。建物を空隙率で表す粗い格子は、既定の抗力で最大水深が 16〜30 % 低い | [toce_urban](../examples/toce_urban/README.md) |
| 高水敷に円柱の樹林がある複断面の水路 | 野外規模の水路の実験(Ji ら 2026) | 水位 3 mm 以内(粗度 2 つを、水位の落差と流量の割合に合わせた) | 樹林の中の流速が 0.14 m/s で、計測 0.04 m/s の 3 倍。主流路の流速の横断分布の形も違う | [floodplain_forest](../examples/floodplain_forest/README.md) |
| 破堤の氾濫流と水害防備林 | 水槽の実験(重枝ら 2002) | 樹林による先端の遅れ(ともに 0.13 m)。2 s より後の水深の RMSE 4〜6 mm | 前縁が 0.6〜0.8 m 後ろにあり、氾濫の面積が計測の 73〜76 %。樹林で流れが横へ広がる働きが出ない | [breach_forest](../examples/breach_forest/README.md) |

### 理論とも計測とも比べていないもの

保存則や性質だけを確かめるケースです。

- [test/wave](../test/wave/README.md) — 静水の上を広がる水の山で、水量が保たれる
- [test/chichibu](../test/chichibu/README.md) — 実流域の降雨流出の回帰と、水収支(観測とは比べない)
- [test/chichibu_cond](../test/chichibu_cond/README.md) — 同じ流域を、整えた河床と河道の粗度で計算する回帰
- [test/chichibu_icmap](../test/chichibu_icmap/README.md) — 遮断率の分布図を使っても、有効雨量の水収支が合う
- [test/bankcap](../test/bankcap/README.md) — 河道の水が、濡れただけの高い岸へ登らない
- [test/bankhalo](../test/bankhalo/README.md) — 深く水没した堤防の両岸の水位がそろう
- [test/bankspill](../test/bankspill/README.md) — あふれ始める水位が時間刻みによらない
- [test/chutepool](../test/chutepool/README.md) — 急な河道から深い池へ落ちる流れの流量が、与えた値に合い、揺れない
- [test/cascade](../test/cascade/README.md) — 段の続く急な河道で流量が与えた値になる。水頭は 4.4〜4.9 m 余分に出る(許容 10 m)
- [test/wetbank](../test/wetbank/README.md) — 雨で濡れた岸が、河道の水深をほとんど変えない(0.2〜2.0 %)
- [test/sliver](../test/sliver/README.md) — 幅がほぼ 0 の河道セルを足しても、河道の水位がほとんど変わらない
- [test/wallpond](../test/wallpond/README.md) — 壁の裏にたまった水が、壁の前の水位を変えない
- [test/stairbank](../test/stairbank/README.md) — 上げ下げで、同じ流量の水深がそろう(差は最大 0.30 m)。角のセルのせき上げ 1.9〜4.9 m は残る
- [test/stageside](../test/stageside/README.md) — 水位を与えた列から流れ出す水が、定常で岸沿いに一様になる。水頭は与えた水位より 0.021 m 高い
- [test/sublattice](../test/sublattice/README.md) — 格子幅の逆回りの渦が減り、滑らかな渦は残る
- [test/inflowadv](../test/inflowadv/README.md) — 流入の列の流れが揺れず、流入口で水頭がほとんど増えない(最大 0.032 m)
- [test/stg](../test/stg/README.md) — 旧互換の STG 格子で、雨の水量が保たれる

比べる相手のまだない例題です。

- [retention_basin](../examples/retention_basin/README.md) — 遊水地への水の入れ方 3 通りと、効く洪水・効かない洪水
- [levee_breach](../examples/levee_breach/README.md) — 越水による破堤と、破堤点の近くの家屋の流失

## 2. 降雨流出・蒸発散・積雪

斜面と水路の流出は運動学的波の理論と合い、鉛直の不飽和浸透は別のプログラムの計算と合います。森林の斜面の観測とは、
浅い所の水の届く時刻は合い、深い所は計算より早く湿る地点があります。
蒸発散と融雪は式どおりに計算することだけを確かめていて、実流域の洪水は観測と照合していません。

### 解析解・理論と比べる

| 対象 | 比べる相手 | 合い方 | ケース |
|---|---|---|---|
| V 字流域の降雨流出 | 運動学的波の理論解 | 流量の NRMSE 0.015〜0.020、ピーク 0.1 % 以内。4 近傍では、1 セル幅の水路が格子に 45° のとき流出が 0 のまま | [test/vshaped](../test/vshaped/README.md)<br>[benchmark/v-shaped](../examples/benchmark/v-shaped/README.md) |
| 平らな斜面の降雨流出 | 運動学的波の解析解 | 平衡の流量は一致。平衡の 90 % に達する時刻が 5〜6 分遅い。判定しない | [test/hillslope](../test/hillslope/README.md) |
| 森林の斜面・小流域の鉛直の不飽和浸透と流出(7 事例) | 独立な計算(谷 2023 の HYDRUS-1D) | ピーク流量 −7.2〜+4.0 %。基底流を加えない 1 事例は、流量が 3 割低い(中央値) | [vz_tani2023](../examples/vz_tani2023/README.md) |
| 1 次元の不飽和土壌の柱(Richards の式) | 重力排水・固定圧の定常解 | 相対 2e-15 以内。固定圧の定常解は数値積分と最大 0.11 mm の差 | [test/vzcol](../test/vzcol/README.md) |
| 貯留関数法のタンク | 線形貯留の厳密解・逓減の解析解・独立な計算 | 3.6e-7 以内 | [test/sfzone](../test/sfzone/README.md) |
| 水田の落水口から出る流量 | 落水口の式の厳密解・独立な計算 | 1.3e-4 以内。水田の区画を格子で表すと 8.7e-4 | [test/paddy](../test/paddy/README.md) |
| 土壌雨量指数 | 独立な計算(同じタンクを細かい時間刻みで解く) | 最終値 −0.33 %、期間の最大 −0.28 %、最大の時刻の差 0.8 分 | [test/swi](../test/swi/README.md) |
| 土の乾きによる蒸発散の抑制 | 解析解 | 相対 2.6e-13 | [test/evapdry](../test/evapdry/README.md) |
| 可能蒸発散・雨雪の分離・融雪の式 | 独立な計算(同じ式を Python で解く) | 印字の桁まで一致。式が観測に合うかは確かめていない | [test/meteo](../test/meteo/README.md)<br>[test/petmelt](../test/petmelt/README.md) |
| 雨の分布・遮断・一定の蒸発散 | 雨の積算・有効雨量の式 | 平均水深 4.0e-10 以内。貯留は印字の 14 桁まで一致 | [test/prmap](../test/prmap/README.md)<br>[test/icevap](../test/icevap/README.md) |

### 実験・現地観測と比べる

| 対象 | 比べる相手 | 合う所 | 合わない所 | ケース |
|---|---|---|---|---|
| 森林の斜面・小流域の浸透と流出 | 人工降雨の実験と自然降雨の観測(桐生・Mettman Ridge・竜ノ口山) | 係数を合わせずに、Mettman Ridge の水頭の立ち上がりが ±4 h 以内。竜ノ口山の深さ 10 cm に水が届く時刻が 8.1 h(観測 6.9〜9.3 h) | 竜ノ口山の深さ 30〜50 cm は、3 地点で観測が計算より 12〜58 h 早く、1 地点で遅い。流出の強さは図に並べるだけ | [vz_tani2023](../examples/vz_tani2023/README.md) |

### 理論とも計測とも比べていないもの

保存則や性質だけを確かめるケースです。

- [benchmark/v-valley](../examples/benchmark/v-valley/README.md) — 谷の向きを格子に 45° 傾けても、流出のハイドログラフが変わらない
- [test/vzzone](../test/vzzone/README.md) — 区画・共有する土の柱・出口・再開で、水が保たれる

比べる相手のまだない例題です。

- [chichibu_flood](../examples/chichibu_flood/README.md) — 実流域の洪水が、入力と設定でどう変わるか(観測と照合していない)
- [source_area](../examples/source_area/README.md) — 山地の流域で、流出を生む範囲の広がりと縮み
- [snowmelt_frost](../examples/snowmelt_frost/README.md) — 融雪と凍土による春の洪水の違い
- [paddy_dam](../examples/paddy_dam/README.md) — 田んぼダムと低平地の内水氾濫
- [paddy_basin](../examples/paddy_basin/README.md) — 傾いた流域の田んぼダムの効果(手引きの概算式とも並べる)
- [detention_infiltration](../examples/detention_infiltration/README.md) — 開発地の調整池と浸透施設の働き

## 3. 地下水・淡塩2層

地下水の横の流れ、河岸の貯留、潮汐の応答は、解析解と 1 % 以内(例題の条件では 2〜4 %)で合います。淡水レンズの深さは、
島の大きさでは観測と平均で合い、水槽のように鉛直の流れが効く大きさでは形が合いません。

### 解析解・理論と比べる

| 対象 | 比べる相手 | 合い方 | ケース |
|---|---|---|---|
| 洪水のときの河岸の貯留 | Cooper・Rorabaugh の解、Hall・Moench の解 | 解の最大値の 0.19 %・0.60 % 以内。例題は、飽和した層が厚くなる分 2〜4 % 大きい | [test/gwbank](../test/gwbank/README.md)<br>[river_bank_storage](../examples/river_bank_storage/README.md) |
| 水のしみ込む区域の下の、地下水の盛り上がり | Hantush の解 | 最大値の 0.15 % 以内 | [test/gwmound](../test/gwmound/README.md) |
| 地下水面の起伏の減衰と広がり | 線形化した Boussinesq の式の解 | 0.05 % 以内 | [test/gwlateral](../test/gwlateral/README.md) |
| 急斜面の薄い土層の飽和 | 鉛直の到達時間・運動学的な定常解 | 飽和する時刻 2.3 %、定常の水位 0.1 % 以内(もとの論文の観測値とは比べていない) | [test/gwtani](../test/gwtani/README.md) |
| 湖から帯水層への浸出 | Dupuit の定常解 | 浸出量は 4 桁まで一致(0.9450 m³/s)。水頭 6.6e-7 m 以内 | [test/lake](../test/lake/README.md) |
| 海岸の帯水層の潮汐の応答 | Jacob・Ferris の解、Philip の平均水位 | 振幅 −0.25〜−0.58 %、平均水位の上がり +0.87 %。例題は海岸の近くで振幅が 3 % 小さい | [test/gwtide](../test/gwtide/README.md)<br>[tidal_aquifer](../examples/tidal_aquifer/README.md) |
| 島の淡水レンズ(定常) | Dupuit–Ghyben–Herzberg の厳密解 | 放流ポテンシャルの傾き −2.8 %(円の島)・+0.4 %(楕円の島)。中央の水位は 1.1〜2.6 % 高い | [test/freshlens](../test/freshlens/README.md) |
| 河床を通る水の交換 | 離散の式の解析値 | 貯留は印字の 14 桁まで一致 | [test/gwbed](../test/gwbed/README.md) |
| 井戸の揚水と、凍土による浸透の低下 | 解析値 | 印字の桁まで一致 | [test/pump](../test/pump/README.md)<br>[test/frost](../test/frost/README.md) |
| 淡水と塩水の受け渡しと、壁で止まる塩水の流れ | 終わりの状態と経路ごとの解析値 | 終わりの状態 8.3e-16 以下、塩の量の収支 5.2e-8 | [test/salt](../test/salt/README.md)<br>[test/saltledger](../test/saltledger/README.md) |
| 地下の止水壁の裏に残る塩水 | 静止した塩水の条件 | `f_salt_sill = 1` で壁の天端 +0.001 m に止まる。既定の 0 は天端より 0.93 m 下まで下がる | [test/gwsill](../test/gwsill/README.md) |

### 実験・現地観測と比べる

| 対象 | 比べる相手 | 合う所 | 合わない所 | ケース |
|---|---|---|---|---|
| 水槽の砂の中にできる淡水レンズ | 室内の実験(石田ら 2016) | 中心で界面の下がる速さ 0.113 m/h(計測 0.112 m/h) | 界面が平らに下がり、計測のレンズの形にならない(淡水の届く時刻が、中心で平均 0.7 h、縁で 1.9 h 早い)。鉛直の流れと毛管水帯を表さないので、水槽の再現には使えない | [freshlens_lab](../examples/freshlens_lab/README.md) |
| 多良間島の淡水レンズ | 現地の観測(塩水と淡水の境。石田ら 2010) | 文献の中ほどの値で、19 点の深さの差が平均 +0.02 m、RMS 1.5 m | 島の中央が 1.4〜2.9 m 浅く、縁が 1.2〜2.8 m 深い。文献の値の幅で、平均は 6.1 m 深い所から 2.1 m 浅い所まで動く | [freshlens_island](../examples/freshlens_island/README.md) |

### 理論とも計測とも比べていないもの

保存則や性質だけを確かめるケースです。

- [test/gwwidth](../test/gwwidth/README.md) — 細い河道のあるセルで、地下と地表の水の受け渡しと、ため池の貯留・蒸発の収支が合う
- [test/gwsect](../test/gwsect/README.md) — 断面の形を与えたセルで、同じ収支が合う
- [test/gwdefault](../test/gwdefault/README.md) — 既定値を書いても省いても、結果が同じになる

比べる相手のまだない例題です。

- [qanat](../examples/qanat/README.md) — カナート(地下水路)と揚水井
- [estuary_barrage](../examples/estuary_barrage/README.md) — 河口堰と塩水くさび、まわりの地下の塩水化
- [coastal_salinity_recovery](../examples/coastal_salinity_recovery/README.md) — 津波をかぶった低地の排水と、地下の塩水の回復

## 4. 構造物・都市排水

カルバート・堰・ダム・管路が、与えた流量の式や運転の規則のとおりに働くことを確かめています。
その式が実物の構造物や下水道にどれだけ合うかは、実験とも観測とも比べていません。

### 解析解・理論と比べる

| 対象 | 比べる相手 | 合い方 | ケース |
|---|---|---|---|
| カルバートの排水 | 流量の式の 3 つの区間 | −0.10〜+0.06 % | [test/culvert](../test/culvert/README.md) |
| 階段から地下へ入る水 | 堰の排水の解析解・独立な計算(常微分方程式) | 水の量 0.40 %・0.55 % 以内 | [test/floors](../test/floors/README.md) |
| 川の立体交差 | 越流の公式(本間)と、水位のそろう釣り合い | 流量は印字の桁まで一致。移った水の量 6749.97 m³(釣り合い 6750 m³) | [test/crossing](../test/crossing/README.md) |
| ダムの運転の規則による放流 | 規則の式・与えた時系列 | 相対 6.0e-5 以内(4 桁の印字の丸め) | [test/damops](../test/damops/README.md) |
| 管路網をまとめた層(管路連続体層)の平衡 | 堰の式の解析解・平衡の水頭 | 満管になるまで 1.5e-4 以内。平衡は印字の 14 桁まで一致 | [test/conduit](../test/conduit/README.md) |
| 海面より低い土地の管路 | 潮位にそろう平衡 | たまる水の深さ 0.126 m に印字の 4 桁で一致 | [test/coastal_drain](../test/coastal_drain/README.md) |

### 実験・現地観測と比べる

まだありません。近い確かめは、実物大の街路の実験で、
桝へ入る流量が計測の 1.04〜1.11 倍になることです([10. 水質](#10-水質)の [street_washoff](../examples/street_washoff/README.md))。

### 理論とも計測とも比べていないもの

比べる相手のまだない例題です。

- [sewer_hybrid](../examples/sewer_hybrid/README.md) — 幹線を線、枝管の網を面で表した雨水の排水
- [underground_mall](../examples/underground_mall/README.md) — 街路の氾濫が、階段や斜路から地下街・地下鉄へ入る浸水
- [coastal_compound_flood](../examples/coastal_compound_flood/README.md) — 豪雨・高潮・高い地下水位が重なる沿岸の町の浸水

## 5. 津波・段波・非静水圧の波

1 層の非静水圧補正は、解いている式の波の速さと分散に合います。砕けかけた波を減らす仕組みが足りないので、
波状の段波と砕ける波の遡上は大きめに出ます。模型の津波は、浅水流の計算で水位と侵食量の大きさがおおむね合い、
構造物の先の局所的な洗掘と、建物にぶつかって噴き上がる流れは合いません。陸へ運ばれる砂の総量は、
既定の設定で計測の 0.6〜1.1 倍ですが、積もる場所が奥に寄り、巻き上げの式と沈降の係数の選び方で量が 4〜5 倍変わります。
現地の津波の記録とは、堆積の厚さの桁を見たほかは、比べていません。

### 解析解・理論と比べる

| 対象 | 比べる相手 | 合い方 | ケース |
|---|---|---|---|
| 閉じた水槽の定在波(静水圧) | 浅水方程式の周期(離散化した式・もとの式) | +0.05 %・+0.11 %。分散まで含む厳密な周期より 12.7 % 短い。判定しない | [test/nhwave](../test/nhwave/README.md) |
| 閉じた水槽の定在波(1 層の非静水圧) | 離散化した 1 層の式の周期・厳密な分散関係 | −0.01 %・−2.4 %。壁に接する行の水位は最大 14 % ずれる。判定しない | [test/nhwave_nh](../test/nhwave_nh/README.md) |
| 孤立波の進む速さ | 1 層の式の孤立波の速さ | +0.08 %。波の山は 60 s の間に 1.076 倍に高くなる。判定しない | [test/nhsolitary](../test/nhsolitary/README.md) |
| 流れの上の短い波 | 離散化した 1 層の式の分散関係・厳密な分散関係 | 離散の式に −0.71〜+0.02 %。厳密な式とは順流 −0.7 %、静水 −2.9 %、逆流 −10.9 %。判定しない | [test/nhcurrent](../test/nhcurrent/README.md) |
| 棚の上で分かれる孤立波 | KdV の式のソリトン分裂の理論 | 先頭の山が 18 % 高く、まだ育つ。エッジ水深を既定の頭打ちにすると 0.117 m にとどまる(理論 0.172 m)。判定しない | [test/nhshelf](../test/nhshelf/README.md) |
| 水位の段差から分かれる波の列 | KdV の式の漸近の値 | 速さ −1.2 %。先頭の波の高さは段差の 1.78〜2.03 倍(漸近の値 2 倍)で、時間刻みの分だけ育つ。判定しない | [test/nhbore](../test/nhbore/README.md) |
| 動く海底がつくる先頭の波 | モデルごとの線形理論・水面波の厳密な線形解 | 線形理論の 1.01〜1.04 倍。厳密解からは、底面の加速度の項ありで +4.8 %、静水圧で +45.6 %。判定しない | [test/nhbottom](../test/nhbottom/README.md) |

### 実験・現地観測と比べる

| 対象 | 比べる相手 | 合う所 | 合わない所 | ケース |
|---|---|---|---|---|
| 砕ける孤立波の砂浜への遡上 | 経験則(Synolakis 1987 の実験による砕波の遡上則) | 砕波スイッチで、大きすぎる遡上が 0.707H から 0.555H に下がる | 遡上則 0.424H より 31 % 高い(格子と時間刻みを細かくし、摩擦と渦粘性を足すと +9 %)。判定しない | [test/nhbreak](../test/nhbreak/README.md) |
| 蛇行した水路を遡る段波 | 水路の実験(小林ら 2019・2021) | 砕けた段波は、静水圧の計算で波高 4 % 以内・到達 0.03 s 以内 | 波状の段波の第 1 波の高さ(理論の段波の波高との比)が、静水圧で平均 0.4 小さく、非静水圧で 0.4 大きい。計測のように進むにつれて下がらず、育つ | [tsunami_meander](../examples/tsunami_meander/README.md) |
| 港に入る津波と、防波堤のまわりの地形変化 | 平面水槽の実験(藤井ら 2009) | 侵食量 68.8 L(計測 66.5 L。係数は合わせていない)。主防波堤の内側と港口の沖の、削れる位置と深さ | 最大の水位が平均 7.9 cm で計測 9.0 cm より低い。主防波堤の先端の洗掘が 1.4 cm(計測 4.9〜5.4 cm)。堆積量が計測の半分(巻き上げと沈降の式を替えると 8 割) | [tsunami_harbor](../examples/tsunami_harbor/README.md) |
| 津波が削る砂丘と、陸に積もる砂 | 長さ 205 m の造波水路の実験 9 本(Yoshii ら 2017・2018) | 水位の差 0.3〜5.0 cm、流速の差 0.12〜0.80 m/s(RMS)。奥へ運ばれた砂の総量は計測の 0.6〜1.1 倍(既定の設定) | 堆積の重心が平均 5.5 m 奥に寄り、水路の端からあふれる砂が 2〜9 倍。浮遊砂の濃度が 0.6〜0.7 %(計測 1.8〜2.9 %)で、砂丘の背後の洗掘は 2 割以下 | [tsunami_dune](../examples/tsunami_dune/README.md) |
| マングローブの模型の林を通る津波 | 縮尺 1/16 の平面水槽の実験(Tomiczek ら 2020) | 林のある 6 試行で、林の背後の水深 −6〜−17 %、建物が受ける力 +3〜+36 %(抗力は模型の寸法から決めた) | 林のない 3 試行は、水深が計測の 2.1〜2.6 倍、力が 1.1〜1.8 倍。そのため、林で減る割合が合わない | [tsunami_mangrove](../examples/tsunami_mangrove/README.md) |

### 理論とも計測とも比べていないもの

保存則や性質だけを確かめるケースです。

- [test/tide](../test/tide/README.md) — 潮位が上がって排水が浸水に変わる計算で、既定値や分布の与え方を変えても結果が同じ

比べる相手のまだない例題です。

- [tsunami_fault](../examples/tsunami_fault/README.md) — 断層から作る津波(海底の変位を求める補助プログラムは、Okada 1985 の表の値と比べる)
- [tsunami_coast](../examples/tsunami_coast/README.md) — 海岸の沈降・隆起と、沖から来る津波の時間差
- [tsunami_deposit](../examples/tsunami_deposit/README.md) — 津波が低地に積もらせる砂と泥、海岸堤防と海岸林の効果(現地の堆積物は、桁を見るために重ねるだけ)
- [tsunami_treeloss](../examples/tsunami_treeloss/README.md) — 津波で海岸林の林床が掘れ、木が倒れて流される過程
- [landslide_tsunami](../examples/landslide_tsunami/README.md) — 崩壊や土石流が水に入って起こす津波

## 6. 沿岸の波・流れ・漂砂

波の変形、波が起こす水位の変化と沿岸流は、理論や独立な計算と数 % 以内で合います。実験の離岸流は、
試験どうしの強さの順が合い、速さは計測の 6〜9 割です。漂砂量は、経験則と桁が合うところまでです。

### 解析解・理論と比べる

| 対象 | 比べる相手 | 合い方 | ケース |
|---|---|---|---|
| 浅水変形・屈折・砕波 | 線形理論・Snell の法則・独立な計算 | 浅水変形 5.7e-8。屈折の向きの差は最大 1.5°(方向の分割を細かくすると 0.6°)。砕波は沖の波高の 0.9〜1.0 % 以内 | [test/wfshoal](../test/wfshoal/README.md) |
| 防波堤の陰に回り込む波 | 独立な計算(同じ離散の式を別の解き方で解く) | 最大 2.8e-5 m(沖の波高 1 m)。幾何光学の解とは、陰の縁で最大 0.074 m 違う | [test/wfshadow](../test/wfshadow/README.md) |
| 波の反射 | 直立壁の解析解・独立な計算(別の解き方) | 2.4e-8 m・6.3e-8 m 以内。流れと組み合わせると、領域を半分にした計算の流速が、全体の計算と 11〜19 % 違う | [test/wfreflect](../test/wfreflect/README.md) |
| 波による水位の低下・上昇と沿岸流 | Longuet-Higgins・Stewart の式、Bowen らの式、運動量の釣り合い | 低下 0.17 %、上昇の勾配 0.95〜0.99 倍、沿岸流は最大の流速の 0.9〜2.9 % 以内 | [test/wfcurrent](../test/wfcurrent/README.md) |
| 流れの上の波の変化 | 波の作用量の保存・波が進めなくなる流速 | 逆流 1.9e-6、順流 1.05e-4 | [test/wfdoppler](../test/wfdoppler/README.md) |
| 波による砂の巻き上げと輸送 | 独立な計算(Soulsby 1997・Ruessink ら 2012 の式) | 5e-7 以内(底面の乱れは 1.1e-5) | [test/wfsed](../test/wfsed/README.md) |
| 波が打ち上がる範囲の砂の輸送 | Larson ら (2004) などの式 | 4.9e-15(格子に 45° の汀線は 2.6e-7 以内) | [test/wfswash](../test/wfswash/README.md) |
| 汀線の凹凸の減衰と成長 | Ashton・Murray (2006) の線形理論 | 減衰の速さ 1.03 倍、成長の速さ 0.77 倍 | [test/wave_shore](../test/wave_shore/README.md) |

### 実験・現地観測と比べる

| 対象 | 比べる相手 | 合う所 | 合わない所 | ケース |
|---|---|---|---|---|
| 砂州の切れ目から沖へ出る離岸流 | 水槽の実験(Haller ら 2002、5 試験) | 5 つの試験の、離岸流の強さの順。砂州より沖の波高 0.8〜1.2 倍 | 離岸流の速さが計測の 60〜89 %。岸側の谷の波高が 1.0〜1.8 倍、切れ目の波高が 0.9〜2.2 倍。砂州を越える岸向きの流量が計測の 34 % 以下か、向きが逆 | [rip_current_lab](../examples/rip_current_lab/README.md) |
| 沿岸漂砂の総量 | 経験則(CERC の式。Komar・Inman 1970) | 運ばれる向きと量の桁 | 総量は 1.56 倍。経験則のばらつきが大きいので、0.2〜5 倍を合格とする弱い確かめ | [test/wfsed](../test/wfsed/README.md) |

### 理論とも計測とも比べていないもの

保存則や性質だけを確かめるケースです。

- [test/wave_river](../test/wave_river/README.md) — 河口の規則 `wave_vmax` で、波の沿岸漂砂が河道の中をほとんど動かさない

比べる相手のまだない例題です。

- [rip_current](../examples/rip_current/README.md) — 沿岸の砂州の切れ目と、入り込んだ汀線にできる離岸流

## 7. 土砂・地形変化

掃流砂・浮遊砂・岩盤の下刻・斜面クリープ・風化の 1 つ 1 つの式は、理論のとおりに動きます。移動床の模型と比べると、水位と、
混合粒径で計算した変化の大きさは合いますが、変化の起きる場所は合いません。長い時間の地形の例題は、
形ができる仕組みを見るもので、実際の地形の寸法や年代とは比べていません。

### 解析解・理論と比べる

| 対象 | 比べる相手 | 合い方 | ケース |
|---|---|---|---|
| 斜面クリープ | 線形の拡散の解析解(ガウス形の丘) | 丘の高さの 0.02 %。斜面の向きによる差は 0.3 % 未満 | [test/creep](../test/creep/README.md)<br>[test/stencil9](../test/stencil9/README.md) |
| 風化がつくる土層と、定常の斜面 | 解析解 | 土層の厚さ 1.6e-15。定常の斜面で土層の厚さ 0.12 %、曲率 1.1 % | [test/hillsoil](../test/hillsoil/README.md) |
| 石灰岩の溶食 | 水の量から決まる解析値 | 5.5e-8 以内(たまった水の量が変わる構成は 1.2e-6) | [test/dissol](../test/dissol/README.md) |
| 急勾配の礫床の掃流砂量(抵抗の分割) | 芦田・道上の式 | 0.9993〜1.0004 倍 | [test/taupart](../test/taupart/README.md) |
| 粒径の混ざった河床の粗粒化(アーマー化) | 静的アーマーの理論、芦田・道上の粒径階ごとの式 | 河床の低下量は一致。流れ出る土砂の量 1.0007〜1.0008 倍 | [test/bedmix](../test/bedmix/README.md) |
| 等流の水路の浮遊砂 | 平衡濃度の式・濃度が平衡に近づく速さ | 平衡濃度 1.5e-6 以内。近づく速さは離散の式と一致し、連続の解より 1.0〜1.2 % 速い | [test/suspend](../test/suspend/README.md) |
| 速い流れの浮遊砂(濃度の鉛直分布・巻き上げ関数) | 平衡濃度の式・濃度が平衡に近づく速さの離散の予測 | 平衡濃度 4.5e-6 以内、近づく速さ 3.7e-4 以内。式そのものは実験と比べていない | [test/suspbeta](../test/suspbeta/README.md) |
| 幹の後流の乱れが、樹林の砂を動かす分 | 平衡濃度の式・掃流砂の式 | 平衡濃度 2.4e-7 以内、掃流砂による河床の変化 5.4e-7 以内。係数の式そのものは実験と比べていない | [test/vegturb](../test/vegturb/README.md) |
| 曲がった流れの二次流が運ぶ浮遊砂 | 理論の流束(計算の流れに式を当てる) | 0.993〜1.039 倍。壁の近くは理論より小さい | [test/secsusp](../test/secsusp/README.md) |
| 流水による岩盤の下刻 | 自己被覆の解析解・定常の縦断形 | 自己被覆 4.1e-8。定常の勾配は 0.5〜2.2 % 緩い。例題の下刻の速さは 2.2 % 以内 | [test/rockinc](../test/rockinc/README.md)<br>[bedrock_cover](../examples/bedrock_cover/README.md) |
| 表面の流れがない崖・斜面の、雨による侵食(独自の式) | 独立な計算(1 次元の再計算)・列ごとの解析解 | 印字の桁(0.1 mm)まで一致 | [test/splash](../test/splash/README.md)<br>[test/splashstrata](../test/splashstrata/README.md)<br>[test/splashsat](../test/splashsat/README.md) |
| 崖に刻まれる谷の間隔 | 線形理論(独自の侵食の式の線形化。最も育つ波長は相関長の 4.4 倍) | 波長 4 m の凹凸は 0.67 倍に減り、20 m は 2.59 倍に育つ。例題の育った谷の間隔は相関長の 5〜6 倍 | [test/splashlc](../test/splashlc/README.md)<br>[badland](../examples/badland/README.md) |
| 隆起する山の、V 字谷の斜面と渓流 | 斜面と渓流の定常の式 | 斜面の高さ 0.15 % 以内、渓流の勾配 0.4 % 以内 | [mountain_valley](../examples/mountain_valley/README.md) |
| 水の上に出た砂州の定着の進み方 | 成長の式の解析解 | 4.0e-14・6.4e-13 | [test/fixation](../test/fixation/README.md) |
| 貯水池が濁りを捕まえる割合 | 沈降の理論(流れの中を沈む粒子) | 0.76〜0.85 倍(巻き上げを止めると 0.94〜0.96 倍) | [reservoir_sediment](../examples/reservoir_sediment/README.md) |

### 実験・現地観測と比べる

| 対象 | 比べる相手 | 合う所 | 合わない所 | ケース |
|---|---|---|---|---|
| 常願寺川の河床の変化 | 縮尺 1/100 の移動床の模型(国総研) | 水位の RMSE の中央値 12 mm(水深 2〜5 cm)。混合粒径で計算した変化の大きさ | 変化の起きる場所(点ごとの相関 0.1〜0.25)。計測のように 1 本の澪筋に流れが集まらず、表層の砂礫が粗くなりすぎる | [joganji_flume](../examples/joganji_flume/README.md) |
| 貯水池にたまる土砂のデルタの形 | 経験則(日本のダムの観測の範囲。末次 2022) | 上面の勾配が、元の河床の 0.30 倍(観測 1/4〜2/3) | 前面の勾配が 1/3 で、観測の 1/10〜1/40 より数倍急 | [reservoir_sediment](../examples/reservoir_sediment/README.md) |

### 理論とも計測とも比べていないもの

保存則や性質だけを確かめるケースです。

- [test/fluvial](../test/fluvial/README.md) — 崩れる水の山で河床が動き、土砂の量が保たれる
- [test/bankface](../test/bankface/README.md) — 乾いた岸の面を掃流砂が通らず、土砂の量が保たれる
- [test/wallsed](../test/wallsed/README.md) — 堤防・海岸堤防の壁を掃流砂と漂砂が通らず、壁の両側それぞれで土砂の量が保たれる
- [test/bendsed](../test/bendsed/README.md) — 曲がりで外岸が内岸より深くなる
- [test/berode](../test/berode/README.md) — 側岸の侵食の量が、侵食係数に比例する
- [test/repose](../test/repose/README.md) — 砂山が崩れて止まる勾配が、安息角を超えない
- [test/bedfines](../test/bedfines/README.md) — 河床の細粒分の収支が合う
- [test/sedfeed](../test/sedfeed/README.md) — 流入口から足す土砂の収支が合う
- [test/fluvroute](../test/fluvroute/README.md) — 水の流れに沿わせた掃流砂が、市松模様の振動を育てない
- [test/dbmix](../test/dbmix/README.md) — 土石流と混合粒径を組み合わせ、粒径階ごとの収支が合う
- [test/gvsed](../test/gvsed/README.md) — 家屋の空隙率のあるセルで、土砂と水の収支が合う
- [test/wash](../test/wash/README.md) — 雨滴と表面の流れによる侵食で、土砂の量が保たれる
- [test/wetlw](../test/wetlw/README.md) — 横への広がりの規則が、格子幅の凹凸を抑える
- [test/splashslide](../test/splashslide/README.md) — 固まった崖には谷が刻まれ、固まっていない崖は崩れて谷が育たない(定性的)
- [test/rockfall](../test/rockfall/README.md) — 崖の崩落で、岩と崖錐の量が保たれる
- [test/sedinflow](../test/sedinflow/README.md) — 流入させた土砂の量が、水の量 × 濃度になる

比べる相手のまだない例題です。

- [meander](../examples/meander/README.md) — 蛇行した川の変形(外岸の後退、内岸の砂州と定着)
- [meander_cutoff](../examples/meander_cutoff/README.md) — 蛇行の輪が切れ、元の川に水がたまったまま残る
- [delta](../examples/delta/README.md) — 河口のデルタの形(砂と泥の割合、植生、波)
- [sediment_bypass](../examples/sediment_bypass/README.md) — 土砂バイパストンネルによる堆砂の軽減
- [badland_round](../examples/badland_round/README.md) — 稜線の丸いバッドランド
- [badland_storm](../examples/badland_storm/README.md) — 豪雨のときだけ表面の流れが出る崖の侵食
- [mesa](../examples/mesa/README.md) — 硬い岩の層がつくるメサとビュート
- [karst](../examples/karst/README.md) — 石灰岩の台地のドリーネ
- [tower_karst](../examples/tower_karst/README.md) — 平野に残る岩の塔(タワーカルスト)
- [stone_forest](../examples/stone_forest/README.md) — 割れ目に沿う溶食がつくる石林

## 8. 土石流・崩壊・雪崩

平衡濃度・等流・斜面の安全率・動き出しは、式のとおりに合います。水路の実験の扇状地とは長さと濃度が合い、粒径の偏りと、
清水で削れる量は合いません。決壊のピーク流量と雪崩の到達距離は、経験則の幅に入るところまでの確かめです。
実際の土石流や雪崩の記録とは比べていません。

### 解析解・理論と比べる

| 対象 | 比べる相手 | 合い方 | ケース |
|---|---|---|---|
| 土石流の平衡濃度と河床の侵食 | 平衡濃度の式・侵食の速さの式 | 3.7e-10 以内・1.2e-8 以内 | [test/debris](../test/debris/README.md) |
| 斜面の安全率 | 無限長の斜面の式 | 5.7e-8 以内 | [test/slide](../test/slide/README.md) |
| 水と土砂の混合体の等流の深さ | 5 つの抵抗則の解析解 | 0.04 % 以内 | [test/dbslope](../test/dbslope/README.md)<br>[test/volcano](../test/volcano/README.md) |
| 凹んだ斜面を下る混合体 | 定常の 1 次元の常微分方程式 | 区間の平均で 0.6 % 以内。流入の近くは行ごとに最大 69 % 違う | [test/curvature](../test/curvature/README.md) |
| 止まっていた混合体の動き出し | 剛体の滑りの解析解 | 0.9965〜1.0017 倍。斜面の向きによらない | [test/dbonset](../test/dbonset/README.md) |
| 通り道の雪を取り込む雪崩 | 時間の常微分方程式 | 0.42 % 以内 | [test/avalanche](../test/avalanche/README.md) |
| 水の底を動く土砂の層(動く底層)の速さ | Voellmy の式の解析値 | 0.14 % 以内(断面を通る量から求めると −2.9 %・−7.4 %) | [test/bedslide](../test/bedslide/README.md) |
| 土石流による岩盤の侵食 | 自己被覆の解析解・1 次元の定常の予測 | 1.7e-15。長い時間の勾配 0.261・0.237(予測 0.263・0.236) | [test/dbrock](../test/dbrock/README.md)<br>[debris_bedrock](../examples/debris_bedrock/README.md) |

### 実験・現地観測と比べる

| 対象 | 比べる相手 | 合う所 | 合わない所 | ケース |
|---|---|---|---|---|
| 粒径の混ざった土石流がつくる扇状地 | 水路の実験(高橋・中川・山敷 1991。図の読み取り) | 扇状地ができる段の流量(給水の 3.5〜4.6 倍)と土砂濃度 0.46 が実験の範囲。扇状地の長さ 85 cm も近い | 半幅が 50 cm(実験 38 cm)、扇頂の厚さが 8 cm(5〜6 cm)。粒径の偏りが出ない。清水で削れる量が、実験の 1.9 L に対し式の選び方で 0.1〜2.3 L に分かれる | [debris_fan_flume](../examples/debris_fan_flume/README.md) |
| 天然ダムの決壊のピーク流量 | 経験則(Costa 1988 ほか) | Costa の式の 0.7〜1.5 倍 | たまった水の量への依存が強い(0.6 乗。経験則は 0.43 乗)。経験則どうしが 4〜8 倍違うので、弱い確かめ | [debris_dam](../examples/debris_dam/breach.md) |
| 雪崩の到達距離 | 経験則(ノルウェーの 206 の雪崩の走路) | 堆積の先端の見通し角 23.1〜24.5°(経験則 22.2° ± 2.3°) | 摩擦係数の選び方だけで 20.6〜25.6° と、経験則の幅の外まで動く | [snow_avalanche](../examples/snow_avalanche/README.md) |

### 理論とも計測とも比べていないもの

比べる相手のまだない例題です。

- [debris_fan](../examples/debris_fan/README.md) — 斜面の崩壊から谷を下り、扇状地の住宅地へ届く土石流
- [ashfall_lahar](../examples/ashfall_lahar/README.md) — 降灰の後の雨で起きる泥流と砂防ダム

## 9. 流木・瓦礫

集まった流木がせき上げる水位、カルバートの詰まり、木が流れで失われる場所と時刻は、仮定した式のとおりに合います。
その式の係数や、木の倒れ方、流木と瓦礫の動きそのものは、実験とも現地とも比べていません。

### 解析解・理論と比べる

| 対象 | 比べる相手 | 合い方 | ケース |
|---|---|---|---|
| 集まった流木による堰上げと捕捉 | 抵抗のある漸変流の式・捕まえる規則の解 | 水位の上がり 0.986〜1.005 倍。捕まる割合 1.005〜1.013 倍 | [test/driftwood](../test/driftwood/README.md) |
| 流木の詰まったカルバートの流量 | 損失を入れた流量の式 | 0.04〜0.11 % 以内 | [test/driftwood](../test/driftwood/README.md) |
| 林床が掘れて、または流れの力で、木が失われる場所と時刻 | 根の深さ・根の強さ・流れのモーメントの式 | 場所は一致、時刻は 1 ステップ(5 s)以内、流木へ渡す材積も一致。式そのものは実験と比べていない | [test/vegloss](../test/vegloss/README.md) |

### 実験・現地観測と比べる

まだありません。流木が橋に詰まる水理実験、洪水・津波の瓦礫の調査、海岸林の倒木の調査との比較が要ります。

### 理論とも計測とも比べていないもの

保存則や性質だけを確かめるケースです。

- [test/bldgdebris](../test/bldgdebris/README.md) — 流れと瓦礫で家屋が壊れる計算で、瓦礫の量が保たれる
- [test/gvchange](../test/gvchange/README.md) — 家屋がなくなって空隙率が変わるときに、水量が保たれる

比べる相手のまだない例題です。

- [bridge_wood_jam](../examples/bridge_wood_jam/README.md) — 橋に詰まった流木による堰上げと、迂回する氾濫
- [timberyard](../examples/timberyard/README.md) — 高潮で貯木場から町へ流れ出る木材
- [tsunami_town](../examples/tsunami_town/README.md) — 津波で壊れる木造の家屋と、瓦礫の行き先

## 10. 水質

運ばれる物質の量は、丸めの範囲で保たれます。街路の洗い出しの総量と、運河のトレーサの到達の時刻は実験と合います。
雨の初めの濃い濁りと、長い距離を流れた後の広がりは、成分の分け方や格子の大きさで変わります。

### 解析解・理論と比べる

| 対象 | 比べる相手 | 合い方 | ケース |
|---|---|---|---|
| 溶けた物質の余分な広がり(数値拡散) | 1 次風上の式の誤差の理論(修正方程式) | 流れの向きに 1.03〜1.07 倍、横に 0.93 倍。既定の MUSCL の広がりは 1 次風上の 0.07〜0.20 倍 | [test/tracer](../test/tracer/README.md) |
| ダム・ため池の中の濃度(完全混合) | 解析値 | 印字の全桁で一致 | [test/damwq](../test/damwq/README.md) |
| 塩分などの横の混合・析出・溶解 | 拡散・溶解の解析解 | 2.6e-9・1.6e-11。出力の濃度は溶解度を最大 1.7 % 超える | [test/wqsalt](../test/wqsalt/README.md) |
| 地表にたまった物質の洗い出し | 厳密解 | 1e-7 以内。水深 1 mm 以下の所は洗われず、上流の端の行に 8 % 多く残る | [test/wqwash](../test/wqwash/README.md) |

### 実験・現地観測と比べる

| 対象 | 比べる相手 | 合う所 | 合わない所 | ケース |
|---|---|---|---|---|
| 雨による街路の土砂の洗い出し | 実物大の街路の実験(Naves ら 2020) | 桝へ入る流量 1.04〜1.11 倍(粗度は既定)。残る土砂の量が、10 条件のうち 7 条件で 6 % 以内(係数は 50 mm/h の雨で決めた) | 弱い雨での細砂の量。雨の初めの濃い濁り(1 成分では計測の半分以下。2 成分に分けると 0.90〜1.04 倍)。雨がやんだ後の濁りの急な下がり | [street_washoff](../examples/street_washoff/README.md) |
| 運河に流したトレーサ | 現地の実験(Coachella 運河 1960 年。Godfrey・Frederick 1970) | 到達とピークの時刻が 2〜11 % 遅い(1 か所だけ約 20 %)。ピークの濃度が 2.7 km 先まで 0.84〜1.27 倍(合わせたのは粗度だけ) | 5.5 km 先でピークが 1.5〜1.7 倍、通過時間が約半分。近い値にも、数値拡散が、式にない広がりの代わりをした分が入っている | [canal_tracer](../examples/canal_tracer/README.md) |

### 理論とも計測とも比べていないもの

保存則や性質だけを確かめるケースです。

- [test/gwseep](../test/gwseep/README.md) — 水と一緒に地下へしみ込み、湧き出す物質の量が保たれる
- [test/kdpart](../test/kdpart/README.md) — 水に溶けた分と粒子に付いた分の分け方で、量が保たれる
- [test/wqbound](../test/wqbound/README.md) — 海・開いた境界・水位を与えたセルとの出入りの収支が合う
- [test/wqstruct](../test/wqstruct/README.md) — ポンプ・カルバート・分水・取水で運ばれても、濃度が変わらない
- [test/sewer_wq](../test/sewer_wq/README.md) — 下水からあふれた大腸菌が広がって減る計算で、収支が合う

比べる相手のまだない例題です。

- [catchment_metal](../examples/catchment_metal/README.md) — 流域の重金属(地表・地下水・貯留タンクを 1 つずつ足す)
- [first_flush](../examples/first_flush/README.md) — 市街地の初期雨水をためる量と、貯留槽の置き場所(汚れの量は、濃度が実測の範囲に入るように決めた)
- [irrigation_salt](../examples/irrigation_salt/README.md) — 灌漑した畑の土にたまる塩と、排水路の効果
- [terminal_lake](../examples/terminal_lake/README.md) — 流入が減って縮み、塩の濃くなる湖

## 11. 氷河・溶岩・火山

氷と溶岩の広がりは、相似解と数 % 以内で合います(氷の縁を除く)。氷河の侵食の速さは、比べる実測の範囲が桁で広く、
確かめたと言えるほどの比較ではありません。実際の溶岩流や氷河の変化とは比べていません。

### 解析解・理論と比べる

| 対象 | 比べる相手 | 合い方 | ケース |
|---|---|---|---|
| 氷のドームの広がり | Halfar の相似解 | 厚さの差は平均 0.17 %、氷の縁で最大 12.2 m(初めの厚さ 200 m) | [test/glacier](../test/glacier/README.md) |
| 溶岩の広がりと停止 | Huppert の相似解、Bingham 流体の止まる厚さ、塑性体のドーム | 半径 +3.7 %、止まる厚さ +7.1 %、ドーム ±1.3 %。例題は高さ +1.4 %・半径 −0.6 %(固化を入れると中央が 10 % 高い) | [test/lava](../test/lava/README.md)<br>[shield_volcano](../examples/shield_volcano/README.md) |

### 実験・現地観測と比べる

| 対象 | 比べる相手 | 合う所 | 合わない所 | ケース |
|---|---|---|---|---|
| 氷河の侵食の速さ | 経験則(実測の範囲。Hallet ら 1996) | 谷底の平均 4.8 mm/年が、小さな温暖氷河(1 mm/年)と大きく速い氷河(10〜100 mm/年)の間 | 実測の範囲が桁で広く、合うとも合わないとも言い切れない | [glacier_valley](../examples/glacier_valley/README.md) |

### 理論とも計測とも比べていないもの

比べる相手のまだない例題です。

- [stratovolcano](../examples/stratovolcano/README.md) — 溶岩・降灰・侵食を繰り返して育つ成層火山

## 12. 格子の連結・外部連携・入出力

入れ子の格子・外部のプログラムとの連携(BMI)・ファイルの読み書きは、同じ計算が同じ結果になること、
値が変わらずに受け渡されることを確かめます。

### 解析解・理論と比べる

| 対象 | 比べる相手 | 合い方 | ケース |
|---|---|---|---|
| 流れを斜めに横切る測線の流量 | 一様な流れの流量 | 1 ± 1.1e-4 倍。セル番号で指定した 45° 以上の測線は、壁ぎわの 1 行分(4.8 %)少ない | [test/fluxline](../test/fluxline/README.md) |
| 粗い格子と細かい格子(比 3・5)の境を渡る波 | 独立な計算(一様に細かい格子) | 境での反射 0.6 % 未満。比 3 の子格子の中の誤差は、粗い格子だけの計算の 1/6 | [nest_reflect](../examples/nest_reflect/README.md) |
| 外部から読む地下の貯留・積雪の量(BMI) | 一定の浸透・Green–Ampt の離散の式 | 4.4e-15 m 以内 | [test/bmi_vars](../test/bmi_vars/README.md) |
| GeoTIFF の読み書き | 独立な実装(Python の tifffile)で読んだ値 | すべての画素で一致 | [test/gtif](../test/gtif/README.md) |

### 実験・現地観測と比べる

対象外です。物理の計算ではないので、実験や観測と比べる相手がありません。

### 理論とも計測とも比べていないもの

保存則や性質だけを確かめるケースです。

- [test/nest_twin](../test/nest_twin/README.md) — 1 つのプログラムで 2 つのケースを交互に進めても、別々の計算と同じ結果になる
- [test/nest_identity](../test/nest_identity/README.md) — 同じ大きさの格子を入れ子にしても、入れ子のない計算と同じ結果になる
- [test/bmi_nest](../test/bmi_nest/README.md) — 入れ子の格子を外部から読み書きしても、同じ結果になる
- [test/bmi_dam](../test/bmi_dam/README.md) — 外部から与えた放流が、時系列で与えたダムと同じ結果になる
- [test/river_flowline](../test/river_flowline/README.md) — 河道のマスクを標高の流れの線に移す前処理が、同じマスクを作り直す
- [test/recordxy](../test/recordxy/README.md) — 記録の見出しの座標が、セルの中心の座標と一致する

## 参考文献

[^ver]: NASA Glenn / NPARC Alliance, [Verification Assessment](https://www.grc.nasa.gov/www/wind/valid/tutorial/verassess.html)。
    ベリフィケーションの定義(AIAA の指針 G-077-1998 による)と、解析解・数値解との比べ方。
[^val]: NASA Glenn / NPARC Alliance, [Validation Assessment](https://www.grc.nasa.gov/www/wind/valid/tutorial/valassess.html)。
    バリデーションの定義(同)と、実験のデータがある範囲でだけ確かめられること。
