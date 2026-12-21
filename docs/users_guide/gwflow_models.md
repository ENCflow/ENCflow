# 地下水モデルの解説(地下水の補足)

[地下水の章へ](gwflow.md) | [ユーザーガイド目次へ](../users_guide.md)

[地下水の章](gwflow.md)の各モデル — バケツ、Green-Ampt、側方流動、
風化基岩層、管路連続体層、井戸揚水、凍土、河床交換能 — の式と既定値の根拠、
参考にした他モデルをまとめます。実装は `src/m_gwflow*.f90`
(モデルごとのモジュール)で、設計の経緯は docs/handoff_gwflow_tani.md、
docs/gwconduit_plan.md と developer.md §16・§46・§64・§192 にあります。

**目次**

1. [共通の枠組み](#1-共通の枠組み)
2. [バケツモデル(f_gwvertical = 1)](#2-バケツモデルf_gwvertical--1)
3. [Green-Ampt(f_gwvertical = 2)](#3-green-amptf_gwvertical--2)
4. [側方流動(f_gwlateral = 1)](#4-側方流動f_gwlateral--1)
5. [風化基岩層(f_gwlayer2 = 1)](#5-風化基岩層f_gwlayer2--1)
6. [管路連続体層(f_gwconduit = 1)](#6-管路連続体層f_gwconduit--1)
7. [井戸揚水(f_gwpump = 1)](#7-井戸揚水f_gwpump--1)
8. [凍土による浸透抑制(f_gwfrost = 1)](#8-凍土による浸透抑制f_gwfrost--1)
9. [河床交換能(f_gwbed = 1・2)](#9-河床交換能f_gwbed--12)
10. [パラメータと既定値の根拠](#10-パラメータと既定値の根拠)
11. [検証ケース](#11-検証ケース)
12. [結果が変わった変更(以前の版と比べるとき)](#12-結果が変わった変更以前の版と比べるとき)

## 1. 共通の枠組み

**状態量。** 貯留 $`h_g`$(土層)、$`h_{g2}`$(風化基岩層)、$`h_{gc}`$
(管路層)はいずれも水量をセル面積で割った**柱状換算水深**です。土層の
飽和帯厚は $`h_g/s_y`$、容量は $`s_d\,s_y`$($`s_d`$ = 土層厚 `sd`、
$`s_y`$ = 比湧水量 `sy0`。どちらも[地理情報](geoinfo.md)の所有)で、
容量を超えた分は地表水 $`h`$ へ湧出します。

**更新間隔。** `dt_gwflow` を指定すると $`n = \mathrm{NINT}(\texttt{dt\_gwflow}/\Delta t)`$
ステップごとに実効時間刻み $`\Delta t_s = n\Delta t`$ で各モデルを評価します
(レートは間引きに整合。$`n`$ が 0 になる $`\Delta t/2`$ 未満の指定は停止し、0 以下は毎ステップ)。
モデルの実行順は 凍土 → 鉛直 → 層 1 側方 → 層 2 → 管路層 → 揚水 で(図 1)、この順序が結合の仕様です。
陽解法の安定条件(§4・§6)は $`\Delta t_s`$ で決まるので、間引くほど上限を超えやすくなります。

![地下水の計算の順序と水の受け渡し](../figs/gwflow_models_order.svg)

**図 1:** 地下水の計算の順序と水の受け渡し(模式図)。(a) 1 ステップの中の位置: 地下水は、地表の流れ(構造物・機場を含む)と湖水位の地下水頭強制 dam_gw の後、淡塩 2 層・水質と蒸発散の前に計算します。(b) 地下水の 1 回の更新($`\Delta t_s`$ ごと)の段: ①〜⑥ の順に実行し、使わないモデルの段は飛ばします。行は貯留、矢印は段ごとに動く水の向きです(量は表さない)。

**位置づけ。** 流出解析のための浅層地下水モデルで、土層厚 $`s_d(x)`$ の
分布が鉛直到達時間 $`T_v = s_d\,n_e/K_s`$ を決め、薄い土層の場所が先に
飽和して流出応答のタイミングを支配する、という谷の機構仮説[^tani97]を
「汎用の鉛直モデル + 汎用の側方モデル」の組合せで創発させる設計です。
土層厚が一様なら側方流支配(TOPMODEL 的)、急に薄くなる分布なら
鉛直浸透支配(谷型)に自然に移ります([test/gwtani](../../test/gwtani/) が急勾配の
斜面のシナリオで確かめる)。

## 2. バケツモデル(f_gwvertical = 1)

```math
\Delta h_g = \min\!\left(K\,\Delta t_s,\ h,\ c - h_g\right)
```

一定浸透能 $`K`$(`gw_infil_mmh`)で表面水を容量 $`c`$(`gw_capacity`)の
貯留へ移す最簡モデルです。既定 $`K`$ = 10 mm/h は砂壌土の飽和透水係数
([章の推奨値表](gwflow.md#パターン別の推奨値))、$`c`$ = 0.2 m は土層 1 m × 比湧水量 0.2 で Green-Ampt の
既定容量と同じ値です(モデルを切り替えても貯留量が変わらない)。容量を
`gw_capacity` で直接与えるため土層厚を使う側方流動・第 2 層とは併用
できません。

## 3. Green-Ampt(f_gwvertical = 2)

Green & Ampt のピストン浸透[^green11]で、湿潤前線の毛管圧力水頭
$`\psi_f`$ と水分不足量 $`\Delta\theta`$ による吸引が浸透能を上げます。

```math
f_v = K_{sv}\left(1 + \frac{\psi_f\,\Delta\theta}{F_{\text{eff}}}\right),
\qquad
F_{\text{eff}} = \max(F,\ K_{sv}\Delta t_s),
\qquad
\Delta h_g = \min\!\left(f_v\Delta t_s,\ h,\ s_d\Delta\theta - h_g\right)
```

$`\Delta\theta = s_y`$ とし、累積浸透深 $`F`$ は**現在の貯留** $`h_g`$ と
同一視します(側方流動で排水されると浸透能が回復する Green-Ampt の
変種。私有状態を持たずリスタートが $`h_g`$ だけで閉じる、という設計上の
選択です)。$`F \to 0`$ での発散は $`F_{\text{eff}}`$ で正則化します。この正則化のため、
貯留が $`K_{sv}\Delta t_s`$ に満たない乾いたセルでは、1 回の更新で $`K_{sv}\Delta t_s`$ に加えて最大
$`\psi_f\Delta\theta`$ の水が入ります(湛水が十分あるとき。砂壌土の $`\psi_f`$ = 0.11 m・$`\Delta\theta`$ = 0.2 で
22 mm。$`\Delta t_s`$ によらない)。
`gw_psif` = 0(既定)は一定浸透能 $`K_{sv}`$ に退化します。
$`K_{sv}`$・$`\psi_f`$ は土地利用に応じたマップで与えられ、$`K_{sv} = 0`$ の
セルは不浸透(舗装)です。

![Green-Ampt の浸透能と管路層の水頭](../figs/gwflow_models.svg)

**図 2:** (a) Green-Ampt の浸透能 $`f_v`$ と累積浸透深 $`F`$(= 貯留 $`h_g`$)。土性別の $`K_s`$・$`\psi_f`$ で、$`\Delta\theta`$ = 0.2 です。$`F`$ が小さいうちは吸引で大きく、$`F`$ が増えると $`K_{sv}`$ に近づきます。(b) 管路層の水頭と貯留の折れ線(§6。既定の $`c`$・$`s_y`$・$`s_{slot}`$)。満管を超えると 50 倍の勾配で上がります。

**既定値の根拠。** $`K_{sv}`$ = 10 mm/h は Rawls らの土性別 Green-Ampt
パラメータ[^rawls83]の砂壌土(10.9 mm/h)を丸めた値で、日本の森林土壌の
浸透能(100 mm/h を超えることが多い。独自の目安)より小さく、洪水の浸透損失を過大評価しない
側です。土性別の $`K_s`$・$`\psi_f`$・有効間隙率は
[章の推奨値表](gwflow.md#パターン別の推奨値)にあります。土層厚の既定
1 m は森林斜面の薄い土層(0.5〜1 m)[^tani97]と分布型モデルの慣用値です。

## 4. 側方流動(f_gwlateral = 1)

飽和帯の Darcy 流を、全水頭 $`H`$ の 8 近傍差分で解きます
(非線形 Boussinesq 方程式[^boussinesq04]の保存形)。

```math
h_{gw} = \frac{h_g}{s_y},
\qquad
H = (z - s_d) + h_{gw}\ [+\,h\ \text{(飽和セルのみ)}],
\qquad
q_k = K_{sh}\,h_e\,\frac{H_c - H_n}{\Delta s_k}\,L_k
```

$`h_e`$ は界面の飽和帯厚で、両セル平均を上流側(水頭の高い側)の厚さで
頭打ちにします。拡散係数が $`K_{sh}h_{gw}`$ と状態に依存する形は RRI の
側方流[^sayama12]と同じ関数形で、飽和帯が土層厚 $`s_d`$ を超えられない
ことが分離型の構造で自動的に成り立ちます。不飽和セルの湛水 $`h`$ は
鉛直浸透の駆動力であって側方流の駆動力ではないので、全水頭には飽和した
セルでだけ加えます。通過幅 $`L_k`$ と距離 $`\Delta s_k`$ は ENC 本体と
同じ 8 方向配分([ENC 格子の解説](encgrid.md) §2。`gw_diagratio`)で、
斜めの谷筋の収束流を表せます。

**境界。** 領域外(マスクの外)と海域マスク(fn_sw)の海セルとは交換しません
(無流束境界。海セルの貯留は更新しない)。帯水層と海の水頭差による交換は
[淡塩 2 層](salt.md)の f_salt_gw=1 が担い、側方流単独では海への地下水流出は
起きません。水位を与えるセル([境界条件](boundary.md))には特別な扱いはありませんが、
地表の水位が保たれるので、飽和している間は $`H = z + h`$ が一定の境界として働きます。受けた
地下水は地表へ湧出して系外へ出て(地表の水位が保たれるため)、周りへ出した分は次の更新の鉛直浸透で
補われます(補給の速さは浸透能が上限)。湖水位の地下水頭強制 dam_gw([構造物](structure.md#湖水位の地下水頭強制dam_gw))は、
湖面セルの貯留を湖の水位で決まる値に置く別の経路です。

**安定条件。** 陽解法なので、初期化時に 2 つの上限を検査して表示します。どちらも初期の地形で
1 回だけ評価します(地形変化で勾配が変わっても検査し直さない)。1 つめは拡散の条件で、
$`h_{gw} \le s_d`$ の構造的上界から

```math
\Delta t_s \le \frac{s_y\,\Delta x\,\Delta y}{2\,K_{sh}\,\max(s_d)\sum_k L_k/\Delta s_k}
```

を検査し、超えれば停止します。2 つめは水頭の底 $`z_b = z - s_d`$ の勾配による移流の条件です。
エッジ流量の水頭差のうち底の差の項 $`K_{sh}\,h_e\,S_k\,L_k`$($`S_k = (z_{b,c} - z_{b,n})/\Delta s_k`$)は
上流側の飽和帯厚に比例して流れ出すので、下り勾配のエッジの合計が 1 回の更新でセルの貯留を出し切らない
条件は

```math
\Delta t_s \le \frac{s_y\,\Delta x\,\Delta y}{K_{sh}\,\max_{cell}\sum_k L_k\,\max(0,\,S_k)}
```

です(通過幅は塞がれた斜めの振り替えの後の値)。こちらは超えても止めず、警告します。

![側方流動の 2 つの安定条件](../figs/gwflow_models_dtlimit.svg)

**図 3:** 側方流動の 2 つの安定条件(模式図と式から描いたグラフ)。(a) エッジ流量の水頭差は、飽和帯の厚さの差の項(拡散)と水頭の底の勾配の項(移流)に分かれます。勾配の項は、厚さが同じでも下り側へ流します。(b) 既定の値($`K_{sh}`$ = 1e-4 m/s、$`s_y`$ = 0.2、$`s_d`$ = 1 m、`gw_diagratio` = 1/3、正方格子)での $`\Delta t_s`$ の上限と、格子軸の向きの一様な勾配 $`S`$ の関係です。拡散の上限は勾配によらず、移流の上限は $`S`$ に反比例します。2 つは $`S = 2\,s_d(4 - 2d)/\Delta x`$ で交わり、これより急な斜面では移流の上限のほうが小さくなります(格子が粗いほど緩い勾配から)。

**過大流出の抑制。** エッジ流量は、上流側のセルに正則化厚 `gw_eps` を残す量で頭打ちにします。
この頭打ちはエッジごとで、セルから出るエッジの合計は制限しません。移流の条件を超えると、急な
斜面のセルでは流れが抑えられ、いくつものエッジへ流れ出すセルでは $`h_g`$ が負になりえます。負の
$`h_g`$ は S_grnd に数えないので、そのぶん S_total が見かけ上増えます(developer.md §192.5。
[test/gwlateral](../../test/gwlateral/README.md) の構成 5 が示す)。

**壁沿いの通水能。** 内部では 8 方向の配分を合わせた演算子が等方な拡散
(拡散係数 $`K_{sh}h_{gw}/s_y`$)になり、`gw_diagratio` の値によりません
([test/gwlateral](../../test/gwlateral/) がガウス形の小山の広がりで検定)。
領域の縁・領域外・海セルに接するセルには外へ向かう斜めのリンクがないため、
そのままでは壁沿いの方向の通水能が内部の $`1 - d/2`$ 倍(既定の $`d`$ = `gw_diagratio` =
1/3 で 0.83 倍)、両側が壁の 1 セル幅の帯では $`1 - d`$ 倍(0.67 倍)に
なります。浅水流は塞がれた斜めの配分を軸方向へ振り替えます
(`f_opening_dynamic`)。側方流も既定(`f_gw_opening = 1`)で同じ振り替えを行います
(0 = 振り替えなし)。軸エッジの通過幅に、その界面を横切る斜めのうち塞がれた
ものの通過幅を足します(エッジ両端のセルで、界面を横切る斜め 2 本のうち塞がれた
本数を数え、その平均の本数ぶん)。規則は浅水流と同じです([辺の通過幅の解説](passage_width.md#41-規則)の
図 2 (a)。図の数値は浅水流の既定 $`p_d`$ = 0.586 のもので、側方流の既定 $`d`$ = 1/3 では 1 本の振り替えが
$`\Delta/6`$)。これで壁沿いの通水能が内部と同じになり、1 セル
幅の帯では軸エッジの通過幅がセル幅いっぱいになります。塞がりは領域外と海セル
だけで決まり(乾いたセルでは振り替えない)、層 2 の側方流(土層の側方流を使わない
構成でも)と淡塩 2 層の地下の塩水 zone の流束も同じ幅を使います。尾根の領域外
マスクで幅 1〜2 セルに切った谷の帯水層では、
振り替えなしだと谷沿いの地下水の流下が少なめに出ます(developer.md §16.6。
以前の版との違いは §12)。

**既定値の根拠。** $`K_{sh}`$ = 360 mm/h(1e-4 m/s)は、砂壌土の基質の $`K_s`$
(10.9 mm/h[^rawls83])の約 30 倍です。マクロポア・パイプ流を含む斜面の実効の側方透水係数は
基質より 1〜2 桁大きくなりえます(マクロポアの流れの総説[^beven82]。森林斜面で、基質の透水係数から
見込むよりはるかに速い土中の水の移動が測られている[^mosley79])。値そのものはこの幅から選んだ
独自の目安で、渇水期の基底流出の逓減に合わせて校正する量です(§10)。

## 5. 風化基岩層(f_gwlayer2 = 1)

土層の直下に厚さ $`d_2`$・比湧水量 $`s_{y2}`$ の第 2 層を置き、逓減の
遅い基底流と長い滞留時間を与えます。

```math
\Delta h_{g2} = \min\!\left(K_{v2}\Delta t_s,\ h_g,\ d_2 s_{y2} - h_{g2}\right),
\qquad
H_2 = (z - s_d - d_2) + \frac{h_{g2}}{s_{y2}}
```

層 1 → 2 の浸透は定数浸透能 $`K_{v2}`$(`gw2_infil_mmh`)、層 2 内の側方流は
§4 のカーネルを層 2 の係数(`gw2_ksh_mmh`。0 で容量のみ)で呼びます
(地表湛水の結合なし。8 方向配分と塞がれた斜めの配分の振り替えは §4 と共通で、
土層の側方流を使わない構成でも `&list_gwflow_lateral` の幾何の項目、なければ既定値に
従います)。層 1 からの浸透と管路層からの交換は空き容量までなので、層 2 が容量を超えるのは側方流入のときだけで、
その超過は層 1 へ、それで層 1 も溢れれば地表へ、と同一ステップで連鎖します。領域外・海セルとは
交換しません。既定(`gw2_ksh_mmh` = 0)では層 2 は浸透を受けるだけで、出ていくのは井戸揚水
(`gwp_layer` = 2。§7)と管路層との交換(`gwc_leak_layer` = 2。§6)だけです。側方流を使うときは、
§4 の 2 つの安定条件を層 2 の係数($`K_{sh}`$ = `gw2_ksh_mmh`、$`s_y`$ = $`s_{y2}`$、拡散の条件の厚さ
= $`d_2`$)で検査します。保存状態からの再開では $`h_{g2}`$ を保存値で上書きします(`gw2_sat0` は
使わず、`gw2_depth`・`gw2_sy` を変えても容量との整合は検査しない)。

**既定値の根拠。** 花崗岩源流域の風化帯の
観測[^kosugi06][^katsura08]: 厚さ数 m、有効間隙率は数 %、飽和透水係数
1e-8〜1e-6 m/s。既定の $`d_2`$ = 3 m、$`s_{y2}`$ = 0.05、$`K_{v2}`$ = 1 mm/h
(2.8e-7 m/s)はこの幅の上寄り(基底流が出る側)です。初期飽和度
`gw2_sat0` はイベント計算では基底流量を決める校正パラメータで、長期
計算ではスピンアップ → 保存 → 再開を初期値にします。

## 6. 管路連続体層(f_gwconduit = 1)

下水道網・岩盤亀裂網などのサブグリッド管路網を、セル別の容量
$`c`$(`gwc_cap`)と 8 方向の通水能をもつ**等価な被圧帯水層**として
表します。カルスト・岩盤水理の分類[^yoshimoto19]でいう EPM(等価多孔
媒体)と管路流の記述(MODFLOW-CFP[^shoemaker08])の融合に当たり、
満管後の圧力流は Preissmann スロット[^cunge64]の連続体版で表します。

**水頭(折れ線)。**

```math
H = z_b + \frac{h_{gc}}{s_y}\ (h_{gc} \le c),
\qquad
H = z_b + \frac{c}{s_y} + \frac{h_{gc} - c}{s_{slot}}\ (h_{gc} > c)
```

$`z_b`$ は管底標高(`gwc_depth` または `fn_gwc_bot`)、$`s_y`$ = `gwc_sy` は
不圧時の貯留係数(= 容量/管高)、$`s_{slot}`$ = `gwc_slot_sy` は被圧時の
疑似スロット貯留係数で、小さいほど硬い圧力応答になります。

**側方流束。**

```math
q_k = C_k\,f_e\,\sqrt{\frac{\lvert H_c - H_n\rvert}{\Delta s_k}}\ \mathrm{sign}(H_c - H_n)
\quad(\texttt{f\_gwc\_fluxlaw} = 2),
\qquad
C_k = \min(c_{nd,c},\,c_{nd,n})\,L_k
```

$`f_e`$ は充満率 $`\min(h_{gc}/c, 1)`$ の平均を上流側で頭打ちにした値、
$`c_{nd}`$ は通水能密度(`gwc_cnd_m2s`。満管・単位動水勾配の流量/単位幅)
です。$`\sqrt{}`$ 則は乱流管路流(Manning/Darcy–Weisbach)の形で、
MODFLOW-CFP の Mode 2 が水頭差の閾値で Darcy 則と Darcy–Weisbach 式を
切り替えるのを連続体化したものです。$`|\Delta H| <`$ `gwc_eps_h` は線形化
します(図 4 (a))。線形則(`f_gwc_fluxlaw` = 1)は Darcy 型の比較用です。

**地表交換と吐口。** 枡・人孔・吸込穴の密度 $`N`$(`gwc_inlet`、個/m²)
に単孔の式を掛けます。

```math
q_{in} = N\,c_w\,h^{3/2}\ (不圧),
\qquad
q_{in} = N\,c_o\sqrt{2g\,\Delta H}\ (満管),
\qquad
q_{out} = N\,c_o\sqrt{2g\,\Delta H}\ (被圧かつ H > z + h)
```

流入・噴出とも「水頭が等化する量」で制限して交換項の振動を防ぎます。
$`c_w`$(`gwc_cw`、既定 2.66 m^1.5/s)は越流の係数 $`(2/3)\,C_d\sqrt{2g}`$ ≈ 1.77 m^0.5/s
($`C_d`$ = 0.6)と枡の周長 ≈ 1.5 m の積、$`c_o`$(`gwc_co`、既定 0.15 m²)は流量係数 0.6 × 開口
0.25 m² です(流量係数は標準的な値、枡の寸法は独自の目安の**経験値**)。

![管路層の流束則と地表交換](../figs/gwflow_models_conduit_law.svg)

**図 4:** 管路層の流束則と地表交換(式から描いたグラフ)。(a) エッジ流量と水頭差($`\Delta s_k`$ = 10 m、`gwc_eps_h` = 0.01 m)。2 つの則は単位の勾配で一致し、勾配 $`S`$ が緩いほど $`\sqrt{}`$ 則が多く運びます(線形則の $`1/\sqrt{S}`$ 倍。水頭差が $`\varepsilon_h`$ 未満の線形化の範囲では $`\sqrt{\Delta s_k/\varepsilon_h}`$ 倍のまま)。(b) 枡 1 個あたりの地表交換(既定の $`c_w`$・$`c_o`$)。満管でない流入の堰式と、満管の流入・噴出のオリフィス式は約 0.25 m で等しくなります。

吐口(`fn_gwc_outfall`)はオリフィス式 $`q = c_a\sqrt{2g\,\Delta H}`$($`c_a`$ = マップの値 $`C_d A`$)の
開放管端で、管路水頭が受け水頭より高いときだけ放流します(逆流防止)。吐口は管路のある陸のセルに置き
(海セルや管路のないセルに置くと停止)、受け先はセルの隣で決まります。8 近傍に海セルがあれば受け水頭は
隣の海セルの最も低い水位(潮位)で、放流は系外へ出ます。なければ受け水頭は自セルの地表水位
$`z + h`$ で、放流は地表へ出ます(陸側の開放吐口 = 坑口・暗渠の出口)。陸側の吐口は管路水頭が $`z + h`$ を
超えたときだけ開くので、地表より深い管は被圧になるまで流れません。地表へ開く吐口は、吐口のセルの管底を
`fn_gwc_bot` で地表の標高にします([章の図 3](gwflow.md#管路連続体層f_gwconduit1list_gwflow_conduit) (b)②)。どちらも、1 回の更新の放流を
管路水頭が受け水頭まで下がる量(陸側は、放流で地表水位が上がる分を見込んだ量)で頭打ちにします。
層間交換は水頭の高い側から低い側へ定数交換能 `gwc_leak_mmh` で行い、既定 10 mm/h は管周囲の土の
鉛直透水係数(= Green-Ampt の既定)と同じ値です。交換量は出す側の貯留と受ける側の空き容量で
頭打ちにしますが、水頭が等しくなる量での上限はありません(交換能 × $`\Delta t_s`$ が大きいと、1 回の
交換で水頭の上下が入れ替わりえます)。

**安定条件とサブサイクル。** 側方流束の水頭差に対する感度の最大は、$`\sqrt{}`$ 則では線形化枝の
$`C_k\sqrt{1/(\Delta s_k\,\varepsilon_h)}`$、線形則では $`C_k/\Delta s_k`$ で、水頭の貯留に対する感度は
$`\max(1/s_y,\,1/s_{slot})`$ 以下なので

```math
\Delta t_s \le \frac{\Delta x\,\Delta y}{2\,\max_{cell}\left[\max\!\left(\dfrac{1}{s_y},\,\dfrac{1}{s_{slot}}\right)\sum_k C_k\,\phi_k\right]},
\qquad
\phi_k = \sqrt{\frac{1}{\Delta s_k\,\varepsilon_h}}\ (\sqrt{}\ \text{則}),
\quad
\phi_k = \frac{1}{\Delta s_k}\ (\text{線形則})
```

を初期化時に評価します($`s_y`$・$`s_{slot}`$ はセルごとの値、$`C_k`$ はセルに入るエッジの値)。超える分は
側方通水だけを自動でサブサイクル($`N = \lceil \Delta t_s/\Delta t_{\lim}\rceil`$。`gwc_nsubmax` を超えると停止)し、
地表交換・層間交換・吐口は $`\Delta t_s`$ ごとに 1 回です。上限は疑似スロット $`s_{slot}`$(被圧の圧力波の
速さ)が支配します。

**管諸元からの換算。** 容量・通水能・貯留係数は前処理で換算して与えます
(計算内では変換しません)。円管(径 $`D`$、粗度 $`n`$)なら

```math
C = \frac{1}{n}A R^{2/3},\quad A = \frac{\pi D^2}{4},\quad R = \frac{D}{4};
\qquad
c_{nd} = C \times \frac{\text{本数}}{\text{セル幅}},
\quad
c = \frac{A \times \text{セル内管長}}{\Delta x\,\Delta y},
\quad
s_y = \frac{c}{D}
```

既定の $`c`$ = 0.01 m と $`z_b = z - 3`$ m は、市街地の枝管網の程度です(D = 0.4 m の管がセル幅 10 m に
1 本で $`c`$ ≈ 0.0126 m。土被り 2〜2.5 m。[examples/sewer_hybrid](../../examples/sewer_hybrid/) の換算スクリプト)。
$`s_y`$ = 0.05 は管高 $`c/s_y`$ = 0.2 m に当たり、D = 0.4 m の管の値(0.031)より大きいので、管の諸元が分かるときは
$`s_y = c/D`$ を与えます。$`s_{slot} = s_y/50`$ は数値の設定で、小さいほど満管の後の圧力応答が硬くなり、側方通水の
サブサイクルが増えます(独自の目安)。

**面に広がる管網の通水能。** 上の $`c_{nd} = C \times`$ 本数/セル幅 は、管網が面に広がっているときの換算です。
線形則では、軸と斜めのエッジを合わせて、単位の勾配でセル幅あたり $`c_{nd}\,\Delta`$ を運びます(勾配の向きに
よらない)。$`\sqrt{}`$ 則では斜めのエッジの勾配が平方根の中で効くので、一様な勾配 $`G`$ のときの面の流量は名目の
$`c_{nd}\sqrt{G}`$ の 1.08 倍(斜めの向き)〜1.13 倍(格子軸から 17° の向き)になります(既定の `gwc_diagratio`。
格子軸の向きでは 1.11 倍。独自の計算)。

**1 セル幅の線として置く管。** 幹線のように 1 セル幅の線として置いた管では、線に沿う流れは軸のエッジ(通過幅
$`(1-d)\Delta`$。既定の `gwc_diagratio` で $`0.414\Delta`$)だけを通り、斜めのエッジは隣の
セルとの小さい方の通水能密度(min 規約)になります。満管の通水能 $`C`$ をそのまま運ばせる
には、線のセルの通水能密度を $`c_{nd} = C/((1-d)\Delta)`$ で与えます($`C/\Delta`$ で与えると、
線の能力は 0.41 倍。満管・定常の流れで確かめた値)。換算の例は
[examples/coastal_compound_flood](../../examples/coastal_compound_flood/) の gen_data.py にあります。
[examples/sewer_hybrid](../../examples/sewer_hybrid/) の幹線は $`C/\Delta`$ で与えているので、モデルの中の幹線が
運ぶのは名目の能力の 0.41 倍です(developer.md §125)。

![1 セル幅の線として置く管](../figs/gwflow_models_linepipe.svg)

**図 5:** 1 セル幅の線として置く管(模式図)。(a) 軸の向きの線: 線に沿う流れは軸のエッジ(通過幅 $`(1-d)\Delta`$)だけを通ります。(b) 斜めの向きの線: 斜めのエッジ(通過幅 $`d\Delta/\sqrt{2}`$)だけを通ります。既定の `gwc_diagratio` ではどちらも $`0.414\Delta`$ です。線の外へのエッジは小さい方の通水能密度(min 規約)で、管路層には塞がれた斜めの振り替えはありません。(c) 線に沿って運べる流量(満管・定常): $`c_{nd} = C/(0.414\Delta)`$ なら $`C`$、$`C/\Delta`$ なら $`0.414\,C`$ です。

## 7. 井戸揚水(f_gwpump = 1)

井戸 $`n`$ の需要 $`Q_n(t)`$ をセル集合 $`N_n`$ 個に等分配し、各セルの
貯留で頭打ちにします(再配分なし = 涸れ井戸は供給律速)。

```math
\Delta h_g = -\min\!\left(\frac{Q_n\,\Delta t_s}{N_n\,\Delta x\,\Delta y},\ h_g\right)
```

需要 $`Q_n(t)`$ は一定値か時系列(点の間は線形補間、範囲の外は端の値)です。`gwp_layer` = 2 の井戸は
風化基岩層の貯留 $`h_{g2}`$ から同じ式で汲みます。[淡塩 2 層](salt.md)が有効なら淡水を優先して汲み
(浅い井戸スクリーンの近似)、不足分は塩水層から取ります。水質を併せると、層 1 から汲む井戸は汲んだ水と
同じ割合の物質を運びます(濃度はセルの地下水の濃度。`wq_csat` を与えるとそれが上限。
[水質の解説](wq_models.md) §4)。検証: [test/pump](../../test/pump/README.md)
(全貯留の解析値に 13 桁一致、需要 = 実取水)。

## 8. 凍土による浸透抑制(f_gwfrost = 1)

気温 $`T_a`$ から凍結指数 $`FI`$(°C·day)をセルごとに積算し、鉛直浸透能に
低減係数を掛けます。

```math
\frac{dFI}{dt} = \begin{cases}(T_f - T_a)\,e^{-w/w_0} & (T_a < T_f)\\ -c_t\,(T_a - T_f)\,e^{-w/w_0} & (T_a \ge T_f)\end{cases},
\quad FI \ge 0,
\qquad
f_{ac} = \max\!\left(f_{\min},\ 1 - \frac{FI}{FI_{full}}\right)
```

$`T_f`$ = `fro_tf`、$`c_t`$ = `fro_ct`(融解効率)、$`w`$ は積雪水当量で
$`w_0`$ = `fro_swe0` が積雪断熱の e-folding(0 で断熱なし。正の値には積雪の計算 `fn_snow` が要り、ないと停止)、
`fro_fimax` は上限です(正の値は $`FI_{full}`$ 以上。小さいと停止)。低減係数は
$`FI = FI_{full}(1 - f_{\min})`$ で下限 $`f_{\min}`$ に達します。保存状態からの再開では、保存した $`FI`$ から
低減係数を計算し直します。地温・凍結深・不凍水は解かない度日法の最簡モデル
です。**既定 $`FI_{full}`$ = 20 °C·day の根拠**: Stefan 式[^andersland04]で
含水率 0.3 程度の土の凍結深 ≈ $`0.06\sqrt{FI}`$ m、$`FI`$ = 20 で約 0.27 m
となります。含水率の高い土が凍ると浸透は大きく減るので[^zhao99]、表層 20〜30 cm が凍ったときに浸透がほぼ
止まるとみなしました(凍結深と浸透能の低減の対応づけは独自の目安)。検証: [test/frost](../../test/frost/README.md)
(線形低減の解析値に全 14 桁一致)。

## 9. 河床交換能(f_gwbed = 1・2)

河川と帯水層の交換は、河床層の透水係数 $`K_b`$ と厚さ $`M`$ で決まる河床
コンダクタンスを通る Darcy 流として表すのが標準です。MODFLOW の RIV
パッケージ[^harbaugh05]は $`Q = C\,(h_{riv} - h_{aq})`$、$`C = K_b W L / M`$
とし、帯水層水頭が河床底より下がれば $`Q = C\,(h_{riv} - z_{bot})`$ で
頭打ちにします。ENCflow は全量が柱状量なので、河道マスクのセルに単位面積あたりの量を与え、
2 つの形から選びます。

**上限形(f_gwbed = 1)。** $`C`$ の代わりに単位面積
あたりの交換能 $`k_{bed}`$ (m/s) を河道マスクのセルに与え、管路層の層間
交換(§6)と同じ「向きは水頭差、流量は上限で頭打ち」の形で表します
(**独自の簡略化**: $`\Delta h / M`$ に比例する Darcy 形は、河床層厚
$`M`$ の追加入力と $`M \to 0`$ の発散回避が要るため、この形では採りません。
Darcy 形は下の漏水係数形)。

```math
\text{鉛直(河道セル)}:\quad f_v = \min\!\left(k_{bed}\,\Delta t_s,\ h,\ c - h_g\right),
\qquad
\text{側方(河道・非河道間のエッジ)}:\quad |q_k| \le k_{bed}\, L_k\, h_e
```

鉛直は §2・§3 の浸透能 $`K`$・$`K_{sv}`$ を河道セルで $`k_{bed}`$ に置き
換えたもの(凍土の低減係数も掛かる。Green-Ampt では吸引の項が残り、上限は
$`k_{bed}(1 + \psi_f\Delta\theta/F_{\text{eff}})\,\Delta t_s`$。吸引を河道セルで使わないときは、河道セルの $`\psi_f`$ を 0 にした
マップ `fn_gw_psif` を与える)、側方は §4 のエッジ流量 $`q_k`$ を、河道側セルの $`k_{bed}`$ と
界面面積(通過幅 $`L_k`$ × 界面飽和帯厚 $`h_e`$)の積で両向きに制限した
ものです。地下水頭が容量に達していない間は鉛直の片方向浸透(RIV の
頭打ち = 河床から切り離された河川)、周囲の地下水が高いときは側方流入が
河道セルを飽和させて地表へ湧出し(得水)、その速度を $`k_{bed}`$ が
律速します。河道同士のエッジは帯水層の連続として制限しません。減らす側
の作用だけなので §4 の安定条件は変わりません。

失水側では、河道セルから河岸へ出る水は河道セルの地下から引かれ(§4 の連続式)、地表の水からの補給は
次のステップの鉛直浸透で、浸透能($`k_{bed}`$。Green-Ampt では吸引の分を足した値)× セルの平面積に頭打ちになります。河岸の面を通る側方の上限と直列に
効くので、河岸へ入る量が格子に依存し、入りと戻りで非対称になります(1 セル幅の河道で、補給の上限と側方の
上限の比はおよそ $`\Delta x / (2.3\,h_e)`$。両岸・正方格子・既定の配分)。f_gwbed = 0 でも、補給は
$`K_{sv}`$ × セルの平面積で同じ形の頭打ちになります。

**漏水係数形(f_gwbed = 2)。** RIV のコンダクタンスの柱状量版として、河床層の透水係数 $`K_b`$
(gwbed_k_mmh)と漏水係数 $`\lambda = K_b/M`$ (1/s。入力は 1/日)を与えます(方針 12 により、計算で
使う $`\lambda`$ を直接与える。$`M = K_b/\lambda`$ はつながりの判定にだけ使う)。

```math
\text{側方(河道・非河道間のエッジ)}:\quad
q_k = \frac{\lambda\, d_\perp}{\lambda\, d_\perp + K_{sh}}\;K_{sh}\,h_e\,\frac{H_c - H_n}{\Delta s_k}\,L_k
```

エッジの抵抗を、帯水層 $`\Delta s_k/K_{sh}`$ と河岸の層 $`1/\lambda`$ の直列で表します。$`d_\perp`$ は界面の
法線方向の格子間隔で、軸のリンクは $`\Delta s_k`$、斜めのリンクは $`\Delta s_k/\sqrt{2}`$ です。8 方向の
配分では界面を横切るリンクの通過幅の和が界面の長さより長いので(正方格子・$`d`$ = 1/3 で 1.14 倍)、河岸の
層の抵抗を各リンクの $`\Delta s_k`$ で割り付けると、抵抗が支配的な極限で通水能が 14 % 大きくなります。
$`d_\perp`$ で割り付けると、正方格子では界面を横切るすべてのリンクに同じ係数が掛かり、河道のセルの中心と
河岸の最初のセルの中心の間の通水能が $`K_{sh}\,b/(\Delta + a)`$、$`a = K_{sh}/\lambda`$ になります
(**独自の割り付け**)。$`a`$ は Hall & Moench (1972)[^hall72] の streambank leakance(河岸の抵抗を帯水層の
長さに直した値)と同じ意味です。長方形のセル($`\Delta x \ne \Delta y`$)の斜めのリンクの $`d_\perp`$ は近似です。
[淡塩 2 層](salt.md)の塩水 zone の流束 $`q_s`$・$`q_b`$ にも同じ係数を掛けます(合計と塩水の比を保つ)。

```math
\text{鉛直(河道セル)}:\quad
f_v =
\begin{cases}
\min\left(h,\ c - h_g\right) & (d \le M:\ \text{つながった河川})\\[2pt]
\min\left((K_b + \lambda h)\,\Delta t_s,\ h,\ c - h_g\right) & (d > M:\ \text{切り離された河川})
\end{cases}
\qquad d = \frac{c - h_g}{s_y}
```

$`d`$ は河道セルの地下水面の河床からの深さです。切り離された河川の式は RIV の頭打ち
$`Q = C(h_{riv} - z_{bot})`$ の柱状量版($`\lambda(h + M) = K_b + \lambda h`$)です。つながった河川では
(**独自の簡略化**)、RIV の $`\lambda(h_{riv} - h_{aq})`$ の代わりに、河道セルの地表の水と地下を同じ節点
とみなして浸透能で制限しません。河床の抵抗は側方の係数だけが担い、上限形の失水側の二重の制限がなくなる
ので、入りと戻りに同じ抵抗が掛かります。$`d`$ が $`M`$ をまたぐと浸透の速さが $`\lambda(h + M)`$ から
一度に満たす扱いへ不連続に変わり、つながった瞬間に最大 $`M\,s_y`$ の水が 1 ステップで移ります。河道
セルでは Green-Ampt の吸引項を使いません。凍土の低減係数は速さに掛けます(つながった河川では 0 のときだけ
止まる)。広い河道では、抵抗は河道の縁のエッジだけに掛かり(河道同士のエッジは制限しない)、河道の中の
河床全面の交換は表しません。広い河道で河床全体から地下へ入る水を絞れるのは、河道のすべてのセルの鉛直の浸透を
絞る上限形だけです(河道の幅による使い分けは[地下水](gwflow.md#河床交換能f_gwbed12list_gwflow_bed)の章)。

**値の目安。** 河床の透水係数の集計[^calver01]では 1e-7〜1e-3 m/s
(0.36〜3600 mm/h)に散らばり、細粒の目詰まり(コルマチオン)[^brunke99]で
周囲の帯水層より 1〜3 桁小さいことが多く、洪水の洗掘で回復します。礫床の
扇状地河川は土より大きく、コンクリート水路は 0 です。$`k_{bed}`$・$`\lambda`$ には既定
を置きません(0 に「不透」の意味があるため。与件)。漏水係数 $`\lambda`$ は、河床層の厚さ $`M`$ を
0.1〜1 m とすると(独自の目安)0.01〜900 1/日 に散らばります。細粒分の帳簿
([土砂・地形変化](geomorph.md)の f_bedfines)と連動した可変 $`k_{bed}`$
は将来の拡張です。

**検証。** [test/gwbed](../../test/gwbed/README.md): 上限形の律速された得水の線形増加・$`k_{bed} = 0`$ の
遮断・鉛直浸透能の置き換え、漏水係数形の側方の係数による水頭差の等比の減衰と、切り離された河川の陽解法の
厳密解・つながったときの補給。[test/gwbank](../../test/gwbank/README.md): 洪水による河岸貯留を、河床の抵抗
なしの Cooper & Rorabaugh (1963)[^cooper63] の解と、漏水係数形の Hall & Moench の解と比べる(貯留の最大値の
0.2 %・0.6 % 以内)。


## 10. パラメータと既定値の根拠

根拠欄の分類語の意味は[既定値の根拠の読み方](../users_guide.md#既定値の根拠の読み方)を参照してください。

| パラメータ | 既定 | 意味 | 根拠 |
|---|---:|---|---|
| gw_infil_mmh / gw_capacity | 10 mm/h / 0.2 m | バケツの浸透能・容量(§2) | **文献値** 砂壌土の $`K_s`$[^rawls83] / **導出** 土層 1 m × $`s_y`$ 0.2 |
| gw_ksv_mmh | 10 mm/h | 鉛直飽和透水係数 $`K_{sv}`$(§3) | **文献値** 砂壌土 10.9 mm/h[^rawls83]。森林土壌より小さい側 |
| gw_psif | 0 m | 湿潤前線の毛管圧力水頭 $`\psi_f`$ | **互換** 0 = 一定浸透能に退化。土性値は推奨値表[^rawls83] |
| sd0 / sy0(地理情報) | 1 m / 0.2 | 土層厚 / 比湧水量 | **文献値** 森林斜面の薄い土層[^tani97]。$`s_y`$ は有効間隙率 − 初期含水率 |
| gw_sat0 | 0 | 土層の初期飽和度 | **校正量** 0 = 空。長期の計算はスピンアップ → 保存 → 再開 |
| dt_gwflow | 0 s | 地下水の更新間隔(§1) | **数値設定** 0 = 毎ステップ。安定条件(§4・§6)は $`\Delta t_s`$ で決まる |
| gw_ksh_mmh | 360 mm/h | 側方飽和透水係数 $`K_{sh}`$(§4) | **校正量** 砂壌土の基質の約 30 倍。マクロポア・パイプ流で基質より 1〜2 桁大きくなりうる幅[^beven82][^mosley79]から選んだ出発点 |
| gw_eps | 1e-3 m | 乾燥判定と過大流出の抑制の正則化厚(§4) | **数値設定** 浅水側の dd と同格 |
| gw_diagratio | 1/3 | 8 方向配分 | **方式** 誤差の主要項が等方([斜めの配分比 d の決め方](diagratio.md)、developer.md §98。既定を変えた版との違いは §12) |
| gwc_diagratio | 2/(2+√2) | 8 方向配分 | **導出** ENC 本体と同じ([ENC 格子の解説](encgrid.md) §2)。1 セル幅の管路の能力が向きによらない |
| f_gw_opening | 1 | 塞がれた斜めの配分の振り替え(§4) | **方式** 1 = ENC 本体の開口補正と同じ規則(配分比は `gw_diagratio`。独自の数値補正)で壁沿いの通水能を内部と同じにする。0 = 振り替えなし(既定を変えた版との違いは §12) |
| gw2_depth / gw2_sy / gw2_infil_mmh | 3 m / 0.05 / 1 mm/h | 風化基岩層の厚さ・比湧水量・浸透能(§5) | **文献値** 花崗岩風化帯の観測[^kosugi06][^katsura08]の上寄り |
| gw2_ksh_mmh / gw2_sat0 | 0 / 0 | 層 2 の側方 $`K`$ / 初期飽和度 | **与件** 0 = 容量のみ / **校正量** 長期はスピンアップ |
| f_gwc_fluxlaw | 2 | 管路の流束則(§6) | **方式** 2: 乱流管路流の $`\sqrt{}`$ 則(CFP Mode 2 の連続体化[^shoemaker08]) |
| gwc_cap / gwc_depth / gwc_sy | 0.01 m / 3 m / 0.05 | 容量・管底深・貯留係数(§6) | **経験値** 市街地の枝管網の程度(D = 0.4 m の管がセル幅 10 m に 1 本で $`c`$ ≈ 0.0126 m。$`s_y`$ = 0.05 は管高 0.2 m に当たる) |
| gwc_slot_sy | $`s_y`$/50 | 疑似スロットの貯留係数 | **数値設定** 小さいほど硬い圧力応答(サブサイクルが増える) |
| gwc_cnd_m2s | 0 | 通水能密度 | **与件** 管諸元から換算。0 = 側方なし |
| gwc_inlet / gwc_cw / gwc_co | 0 / 2.66 / 0.15 | 枡密度・堰係数・オリフィス係数 | **与件** / **経験値** 越流の係数 (2/3)·0.6·√(2g) ≈ 1.77 m^0.5/s × 枡の周長 1.5 m / 流量係数 0.6 × 開口 0.25 m² |
| gwc_leak_layer / gwc_leak_mmh | 0 / 10 mm/h | 層間交換の相手と交換能 | **導出** 管周囲の土の $`K_{sv}`$ と同じ |
| gwc_sat0 | 0 | 管路層の初期充満率 | **校正量** 0 = 空 |
| gwc_eps / gwc_eps_h / gwc_nsubmax | 1e-3 m / 1e-2 m / 100 | 乾燥判定の正則化量 / $`\sqrt{}`$ 則の線形化幅 / サブサイクル上限 | **数値設定** |
| gwp_cell / gwp_q0 / gwp_val / gwp_layer | — / — / — / 1 | 井戸の取水セル・揚水量・時系列・取水層(§7) | **与件** |
| fro_fifull | 20 °C·day | 低減係数の直線が 0 に達する凍結指数(§8) | **導出** Stefan 式[^andersland04]で凍結深 0.27 m に当たる値(浸透の低減との対応づけは独自の目安) |
| fro_fmin / fro_tf / fro_ct | 0 / 0 °C / 1 | 低減係数の下限・凍結の閾値温度・融解効率 | **経験値** 最簡の置き値 |
| fro_swe0 / fro_fimax / fro_fi0 | 0 / 0 / 0 | 積雪断熱・上限・初期値 | **与件** 0 = なし。融雪期の校正入口 |
| gwbed_k_mmh / fn_gwbed_k | — | 河床交換能 $`k_{bed}`$(§9) | **与件** 0 = 不透。河床 K の集計[^calver01]は 0.36〜3600 mm/h。既定なし |
| gwbed_leak_1d / fn_gwbed_leak | — | 漏水係数 $`\lambda = K_b/M`$(1/日。§9) | **与件** 0 = 不透。$`M`$ = 0.1〜1 m とすると 0.01〜900 1/日(独自の目安)。既定なし |

**既定値を見直すときの手がかり**

- 透水係数・毛管圧力水頭・有効間隙率は**土性**から引くのが出発点です
  (章の推奨値表は Rawls ら[^rawls83]の 11 区分から 7 区分を抜粋)。土性は土壌図
  (国土数値情報の土壌分類・農研機構の土壌図)から読み、森林土壌では
  マクロポアで $`K`$ が 1 桁大きいことを見込みます[^beven82]。
- 土層厚は、斜面崩壊の調査(簡易貫入試験)やボーリング柱状図があれば
  それを、なければ森林斜面 0.5〜1.5 m[^tani97]を目安にします。
- 側方 $`K_{sh}`$ は、渇水期の基底流出の逓減曲線に合わせて校正するのが
  実務的です(逓減が速ければ大きく)。
- 風化基岩層の諸元は、花崗岩山地の観測[^kosugi06][^katsura08]以外では
  地質により大きく異なります。基底流出の年間量(降水 − 直接流出 −
  蒸発散)から容量と浸透能を逆算してください。
- 管路層の容量・通水能密度・貯留係数は、管の諸元から前処理で換算します(§6)。$`s_y`$ は既定の
  0.05 のままにせず、$`c/D`$ を与えます。

## 11. 検証ケース

| ケース | 内容 | 要点 |
|---|---|---|
| [test/gwdefault](../../test/gwdefault/README.md) | 既定値の同値検定 | 最小入力と明示入力の Log・私有ファイルがバイト一致 |
| [test/gwlateral](../../test/gwlateral/README.md) | 側方流の拡散と安定条件 | 小山の広がりと帯の起伏の減衰率が離散の予測に 0.05 % 以内。起動時の拡散と勾配の上限の表示と警告 |
| [test/gwmound](../../test/gwmound/README.md) | 浸透域の下の地下水の盛り上がり | Hantush の解に、盛り上がりの最大値の 0.15 % 以内 |
| [test/gwtani](../../test/gwtani/README.md) | 急勾配・薄い土層の斜面の鉛直と側方の結合 | 飽和の時刻が鉛直到達時間に、定常の地下水位が運動学的な離散解に合う(層 2 だけの構成と再開も) |
| [test/gwtide](../../test/gwtide/README.md) | 沿岸帯水層の潮汐応答 | 振幅の減衰と位相の遅れの傾きが解析解に 0.02 % 以内。止水壁での反射・平均水位の上昇 |
| [test/conduit](../../test/conduit/README.md) | 管路層の解析平衡と全結合 | 平衡水位・貯留が表示全桁で一致。局所流入の分布の点対称・転置対称(手で回す Run_lat.sh) |
| [test/coastal_drain](../../test/coastal_drain/README.md) | 負の管底・海への吐口・機場 | 潮位より低いポルダーの計算が reference と一致。管路の貯留が解析の平衡に表示の 4 桁で一致 |
| [test/gwseep](../../test/gwseep/README.md) | 浸透 → 側方 → 湧出の水質台帳 | to_gw − seep = mass_gw で閉合 |
| [test/pump](../../test/pump/README.md) | 井戸揚水の質量収支 | 解析値に 13 桁一致 |
| [test/frost](../../test/frost/README.md) | 凍土の浸透抑制 | 解析値に全 14 桁一致 |
| [test/gwbed](../../test/gwbed/README.md) | 河床交換能の律速・遮断・置き換えと漏水係数形 | 堤内地の 1 ステップ損失が S_grnd に全 14 桁一致、得水の増分が解析値。漏水係数形の水頭差の比が相対 2e-10、鉛直の漸化式に相対 4e-13 |
| [test/gwbank](../../test/gwbank/README.md) | 洪水による河岸貯留 | 河床の抵抗なし・半透水性の河岸の解析解に、貯留の最大値の 0.2 %・0.6 %、地下水位 0.7 mm・2.3 mm 以内 |
| [test/gvsed](../../test/gvsed/README.md) | 家屋の空隙率のセルの受け渡し | 地表と地下の水の受け渡しで水の総量が保たれる |
| [test/gwsect](../../test/gwsect/README.md)・[test/gwwidth](../../test/gwwidth/README.md) | 断面形・サブグリッド河道幅のセルの受け渡し | 地表と地下・管路層の受け渡しで体積が保たれ、雨の総量に相対 2e-8 以内で一致 |
| [examples/sewer_hybrid](../../examples/sewer_hybrid/) | 幹線 + 枝管網の換算 | セル別 sy マップの実演 |
| [examples/qanat](../../examples/qanat/) | 管路層 + 層 2 + 井戸揚水 | 横坑の集水・導水・出口湧出、揚水井による湧出の減少 |
| [examples/coastal_compound_flood](../../examples/coastal_compound_flood/) | 管路層(枝管網 + 幹線 + ポンプ井)+ 海域吐口 + Green-Ampt + 機場 | 潮位で吐口が閉じる沿岸の町の浸水。水収支の閉合、時間刻み・疑似スロット・格子への感度 |

## 12. 結果が変わった変更(以前の版と比べるとき)

同じ入力でも、次の日付より前の版では結果が違います。以前に回した結果と比べるときの手がかりに、地下水の章の主な
変更を挙げます(新しい順)。「以前の結果を再現する設定」は、その日付より前の既定を明示する設定で、空欄の変更は
設定では戻せません。井戸揚水が運ぶ水質の質量の変更は[水質の解説](wq_models.md) §11、淡塩 2 層の変更は
[淡塩 2 層の解説](salt_models.md) §13、湖水位の地下水頭強制 dam_gw の変更は[水理則の解説](hydraulics.md) §8 の
表にあります。

| 日付 | 変わったこと | 結果への影響 | 以前の結果を再現する設定 | 開発記録 |
|---|---|---|---|---|
| 2026-12-20 | 凍土(`f_gwfrost`)を使って保存した状態から再開したとき、再開の直後に凍土の低減係数を復元した凍結指数から計算し直す(§8) | 再開の時刻の Ff の出力だけ。それまでは `fro_fi0` から求めた値が出ていた(浸透と台帳は変わらない) | | §192.4 |
| 2026-12-20 | `fn_gwflow` を外して保存状態から再開したとき、層 2・管路層・凍土の保存ファイルがあれば止め、層 1 の貯留が残っていれば警告し、蒸発散がその貯留から引かない(全モデルを無効にした再開も同じ) | 地下水を使って保存した状態から地下水なしで再開した計算。それまでは保存ファイルの貯留を黙って捨て、台帳に数えない層 1 の貯留から蒸発散を引いていた | | §192.2 |
| 2026-12-20 | 黙って無視されていた 4 つの入力で起動時に止まる: 海セルに置いた吐口、地図のない負の `gwc_inlet`、土層の系がない層 1 との交換(`gwc_leak_layer = 1`)、積雪の計算がない積雪断熱(`fro_swe0 > 0` で `fn_snow` なし)(§6・§8) | これらを含む設定は止まる。それまでは海セルの吐口は放流せず、負の枡密度は地表交換なし、層間交換は土層の系でない層 1 と交わし、積雪断熱は働かないまま、最後まで進んでいた | 該当する入力を外すか直す(吐口は海に接する陸のセルへ) | §192.1 |
| 2026-11-29 | 家屋の空隙率(`fn_gv`)のセルで、地表と地下の受け渡しを体積が合うように換算する(地下の貯留はセルの面積あたり、地表の水は家屋のあいだの空隙の柱。[章の全体構成](gwflow.md#全体構成list_gwflow)) | 家屋の空隙率と地下水計算を併せた計算。それまでは家屋のセルを地下水が側方に流れると水の総量が保たれなかった | | §148.7 |
| 2026-11-05 | 土層の側方流の斜めの配分 `gw_diagratio` の既定を 2/(2+√2) → 1/3 に(§4)。管路層は自分の `gwc_diagratio` で通過幅を作る(§6) | 側方流の格子の向きによる偏りが消える(σ = 2Δ の地下水のマウンドの同じ距離の格子軸寄りと斜めのセルの差が、r² = 50 で +1.42 % → +0.01 %)。河床交換能の上限(通過幅の和)が −8 %(test/gwbed の河道の最大水深 −3.1 %)、陽解法の安定な時間刻みの上限が −15 %。管路層は、側方流と併せて `gw_diagratio` に 2/(2+√2) 以外を書いた計算だけ変わる(それまでは `gw_diagratio` の通過幅を使っていた)。`salt_diagratio` と `gw_diagratio` が違う設定は止まる(それまでは後から読んだ方の値を黙って無視していた) | `gw_diagratio = 0.5857864`(淡塩 2 層では `salt_diagratio` も同じ値)。管路層は `gwc_diagratio` に `gw_diagratio` と同じ値 | §98 |
| 2026-10-30 | 領域外・海セルで塞がれた斜めの通過幅を軸エッジへ振り替える(`f_gw_opening` の既定 1。§4) | 尾根の領域外マスクで幅 1〜2 セルに切った谷の帯水層や、領域の縁に沿う地下水の流れ。それまでは壁沿いの通水能が内部より小さかった(当時の既定の斜めの配分で、壁に接するセルが 0.71 倍、1 セル幅の帯が 0.41 倍) | `f_gw_opening = 0` | §16.6 |

開発記録の § は docs/developer.md の節です。

## 参考文献

[^tani97]: Tani, M. (1997): Runoff generation processes estimated from hydrological observations on a steep forested hillslope with a thin soil layer. *J. Hydrol.*, 200, 84–109.
[^green11]: Green, W. H. and Ampt, G. A. (1911): Studies on soil physics, 1. The flow of air and water through soils. *J. Agric. Sci.*, 4, 1–24.
[^rawls83]: Rawls, W. J., Brakensiek, D. L. and Miller, N. (1983): Green-Ampt infiltration parameters from soils data. *J. Hydraul. Eng. ASCE*, 109, 62–70.
[^boussinesq04]: Boussinesq, J. (1904): Recherches théoriques sur l'écoulement des nappes d'eau infiltrées dans le sol et sur le débit des sources. *J. Math. Pures Appl.*, 10, 5–78.
[^sayama12]: Sayama, T., Ozawa, G., Kawakami, T., Nabesaka, S. and Fukami, K. (2012): Rainfall–runoff–inundation analysis of the 2010 Pakistan flood in the Kabul River basin. *Hydrol. Sci. J.*, 57, 298–312.(RRI モデル)
[^beven82]: Beven, K. and Germann, P. (1982): Macropores and water flow in soils. *Water Resour. Res.*, 18, 1311–1325.
[^mosley79]: Mosley, M. P. (1979): Streamflow generation in a forested watershed, New Zealand. *Water Resour. Res.*, 15, 795–806.
[^kosugi06]: Kosugi, K., Katsura, S., Katsuyama, M. and Mizuyama, T. (2006): Water flow processes in weathered granitic bedrock and their effects on runoff generation in a small headwater catchment. *Water Resour. Res.*, 42, W02414.
[^katsura08]: Katsura, S., Kosugi, K., Mizutani, T., Okunaka, S. and Mizuyama, T. (2008): Effects of bedrock groundwater on spatial and temporal variations in soil mantle groundwater in a steep granitic headwater catchment. *Water Resour. Res.*, 44, W09430.
[^yoshimoto19]: 吉本ほか (2019): 農研機構研究報告 農村工学部門, 3, 13–27.(カルスト帯水層モデルの分類)
[^shoemaker08]: Shoemaker, W. B., Kuniansky, E. L., Birk, S., Bauer, S. and Swain, E. D. (2008): Documentation of a Conduit Flow Process (CFP) for MODFLOW-2005. *USGS Techniques and Methods*, 6-A24.
[^cunge64]: Cunge, J. A. and Wegner, M. (1964): Intégration numérique des équations d'écoulement de Barré de Saint-Venant par un schéma implicite de différences finies. *La Houille Blanche*, 1, 33–39.(Preissmann スロット)
[^andersland04]: Andersland, O. B. and Ladanyi, B. (2004): *Frozen Ground Engineering*, 2nd ed. Wiley.(Stefan 式)
[^zhao99]: Zhao, L. and Gray, D. M. (1999): Estimating snowmelt infiltration into frozen soils. *Hydrol. Process.*, 13, 1827–1842.
[^harbaugh05]: Harbaugh, A. W. (2005): MODFLOW-2005, the U.S. Geological Survey modular ground-water model — the Ground-Water Flow Process. *USGS Techniques and Methods*, 6-A16.(RIV パッケージ)
[^calver01]: Calver, A. (2001): Riverbed permeabilities: information from pooled data. *Ground Water*, 39, 546–553.
[^brunke99]: Brunke, M. (1999): Colmation and depth filtration within streambeds: retention of particles in hyporheic interstices. *Int. Rev. Hydrobiol.*, 84, 99–117.
[^cooper63]: Cooper, H. H., Jr. and Rorabaugh, M. I. (1963): Ground-water movements and bank storage due to flood stages in surface streams. *USGS Water-Supply Paper*, 1536-J, 343–366.(要旨と序論を確認)
[^hall72]: Hall, F. R. and Moench, A. F. (1972): Application of the convolution equation to stream-aquifer relationships. *Water Resour. Res.*, 8, 487–493.(書誌と要旨のみ確認)
