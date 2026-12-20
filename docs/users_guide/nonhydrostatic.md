# 非静水圧補正(1 層モデル)の解説(浅水流計算の補足)

[浅水流計算の章へ](swflow.md) | [ユーザーガイド目次へ](../users_guide.md)

浅水流計算の研究用オプション「1 層非静水圧補正」(`f_nonhydrostatic = 1`)
の方程式・アルゴリズム・適用範囲の解説です。[浅水流計算の章](swflow.md)
の「非静水圧補正(研究用)」の表にあるパラメータ(`nh_*`、`f_nh_*`)の
背後にある考え方を、設定の意味がわかる程度に説明します。設計の経緯・
代替案の比較・数値実験の記録(開発者向け)は docs/nonhydrostatic_plan.md
と docs/developer.md §69 にあります。実装にあたって参考にした他モデルと
文献は §10 にまとめました。

**目次**

1. [なぜ非静水圧か — 周波数分散](#1-なぜ非静水圧か--周波数分散)
2. [1 層非静水圧モデルの方程式](#2-1-層非静水圧モデルの方程式)
3. [アルゴリズム — ステップ末尾の射影(fractional step)](#3-アルゴリズム--ステップ末尾の射影fractional-step)
4. [静水圧に退化させる場所(マスク)](#4-静水圧に退化させる場所マスク)
5. [活性集合 — 必要な場所だけで解く(`f_nh_adaptive = 1`)](#5-活性集合--必要な場所だけで解くf_nh_adaptive--1)
6. [砕波の扱い(`f_nh_breaking`、`nh_break_visc`)](#6-砕波の扱いf_nh_breakingnh_break_visc)
7. [底面勾配項(`f_nh_slope`)・動く底面(`f_nh_bottom`)・鉛直加速度の移流項(`f_nh_advection`)](#7-底面勾配項f_nh_slope動く底面f_nh_bottom鉛直加速度の移流項f_nh_advection)
8. [適用範囲と使い方の要点](#8-適用範囲と使い方の要点)
9. [結果が変わった変更(以前の版と比べるとき)](#9-結果が変わった変更以前の版と比べるとき)
10. [参考にした他モデルと文献](#10-参考にした他モデルと文献)

## 1. なぜ非静水圧か — 周波数分散

静水圧の浅水方程式(SWE)は、圧力が水面からの深さに比例する(鉛直加速度を
無視する)仮定のもとで導かれ、平坦床・微小振幅の線形波の位相速度は
波長によらず $`\sqrt{gH}`$ です。実際の水面波の分散関係は

```math
\omega^2 = g\,k\,\tanh(kH)
```

で、浅水展開 $`\omega^2 = gHk^2\,[1 - (kH)^2/3 + \cdots]`$ のとおり、
**短い波ほど遅く**進みます(周波数分散)。この性質が本質的に効く現象は
SWE では原理的に再現できません。

- 河川を遡上する津波のソリトン分裂・undular bore(非線形の急峻化と
  分散の競合)
- 地滑り津波の造波と近地伝播(発生源の水平スケールが水深に比べて
  十分大きくない)
- 貯水池・ため池の孤立波、弱い段波

一方、降雨流出・河川洪水・氾濫・高潮・一般的な長波津波には不要です。
既定は静水圧 ENC で、無効時は配列を確保せず何も呼ばないので、既存の
計算結果とビット単位で一致します。
静水圧の仮定がどこで崩れるかの初歩的な説明は、入門ページの
[静水圧近似の限界](shallow_water.md#hydrostatic)にあります。

**数値分散と物理分散。** 差分格子にも「数値分散」があり、1 次元の
C 格子では長波展開が $`\omega^2 = gHk^2\,[1 - (k\Delta x)^2/12 + \cdots]`$
です。1 層非静水圧モデルの物理分散 $`[1 - (kH)^2/4 + \cdots]`$ と比べると、
**$`\Delta x = \sqrt{3}\,H \approx 1.7H`$ で両者が同じ大きさ**になります。

| $`\Delta x / H`$ | 数値分散 / 物理分散 |
|---:|---:|
| 2.0 | 1.33 |
| 1.0 | 0.33 |
| 0.5 | 0.083 |
| 0.25 | 0.021 |

格子が $`\Delta x > 1.7H`$ では非静水圧補正を入れても数値分散に埋もれて
意味がなく、**実用は $`\Delta x \lesssim H/2`$ が前提**です(深さ 10 m の
河川遡上津波なら $`\Delta x \approx`$ 2.5〜5 m)。計算コストはソルバより
この解像度要件で決まります。ENC 格子の数値分散の実測([test/nhwave](../../test/nhwave/README.md))は
周期で連続の理論の +0.07〜+0.33%($`k\Delta x`$ = 0.13〜0.18)で、1 層モデルの目標($`kH = 1`$ で
12%)と明確に区別できます。

## 2. 1 層非静水圧モデルの方程式

![1 層モデルの鉛直構造・ステップの流れ・マスク](../figs/nonhydro_scheme.svg)

**図：1層モデルの鉛直構造・計算手順・活性集合。** (a) 水面・底面の矢印はそれぞれの境界に置いた鉛直速度です。右の三角形は破線位置と同じ鉛直断面の非静水圧成分 q の分布を別軸で示し、水面で0、底面で q_b とする線形仮定を表します。(b) は平坦床の基本形で、静水圧予測子 → 射影 → 連続式の順です。底面勾配・底面加速度を含む拡張は§7を参照してください。(c) は単独格子の例で、候補セルの中から種を選び、その周囲へ縁を広げます。ネスト子格子の境界帯では、親から与える φ を既知値として扱います(`nest_nh = 1`。既定)。

図 (a) の変数で書きます。$`h`$: 水深、$`z_b`$: 底面、$`\eta = z_b + h`$: 水面、
$`\mathbf{u}`$: 水深平均の水平流速、$`q(z)`$: 静水圧からのずれ(非静水圧)。
1 層モデルは **$`q`$ を鉛直に線形**(水面で 0、底面で $`q_b`$)と仮定し、
鉛直速度を水面 $`w_s`$ と底面 $`w_b`$ の平均で代表させます
(Keller-box 型 1 層と同じ近似)[^sz03]。

**鉛直の運動量。** 層平均の鉛直加速度は底面の非静水圧で駆動されます
(密度 1。鉛直加速度のうち流れが運ぶ分 = 移流の分は省いています。その影響は、下の「省いている移流の分」)。

```math
h\,\frac{\partial \bar w}{\partial t} = q_b,
\qquad
\bar w = \frac{w_s + w_b}{2}
```

**運動学条件と層内の連続式。** $`w_s = \partial\eta/\partial t + \mathbf{u}\cdot\nabla\eta`$、$`w_b = \partial z_b/\partial t + \mathbf{u}\cdot\nabla z_b`$、および $`w_s - w_b = -h\,\nabla\cdot\mathbf{u}`$
から

```math
\bar w = -\frac{h}{2}\,\nabla\cdot\mathbf{u}
+ \mathbf{u}\cdot\nabla z_b + \frac{\partial z_b}{\partial t}
```

**水平の運動量。** 非静水圧の水平勾配を水深方向に平均すると(Leibniz 則、
$`q`$ は水面で 0)

```math
\frac{\partial \mathbf{u}}{\partial t} + \cdots
= \underbrace{-\,g\nabla\eta - \cdots}_{\text{静水圧部 } \mathbf{a}^{*}}
\;-\;\frac{1}{2}\nabla q_b \;-\; \frac{q_b}{2h}\,\nabla\bigl(h + 2 z_b\bigr)
```

**ポテンシャル φ。** $`\phi := -q_b/2`$ と置き、$`h`$ をステップ内で固定して
鉛直運動量を加速度 $`\mathbf{a} = \partial\mathbf{u}/\partial t`$ で書くと

```math
\boxed{\;
\mathbf{a} = \mathbf{a}^{*} + \nabla\phi + \frac{\phi}{h}\nabla(h + 2z_b),
\qquad
\phi = \frac{h^2}{4}\,\nabla\cdot\mathbf{a}
\;-\;\frac{h}{2}\,\mathbf{a}\cdot\nabla z_b
\;-\;\frac{h}{2}\,\ddot z_b
\;}
```

右辺の 3 項が、それぞれ **Version 1(平坦床。既定)**、**底面勾配項
(`f_nh_slope = 1`)**、<strong>動く底面の加速度項(`f_nh_bottom = 1`)</strong>に
対応します(§7)。平坦床では $`\beta := h^2/4`$ として

```math
\phi = \beta\,\nabla\cdot\mathbf{a},
\qquad
\mathbf{a} = \mathbf{a}^{*} + \nabla\phi
\;\;\Longrightarrow\;\;
\bigl(1 - \beta\nabla^2\bigr)\,\phi = \beta\,\nabla\cdot\mathbf{a}^{*}
```

すなわち非静水圧補正は、静水圧の加速度 $`\mathbf{a}^{*}`$ に**陰的な
分散フィルタ**を掛ける操作です。Fourier モードでは
$`\hat a = \hat a^{*}/(1 + (kH)^2/4)`$ で、高波数側の加速度を抑える
(増幅しない)フィルタなので、新しい速い波を生まず CFL 条件は変わりません。

**分散関係。** 平坦床・線形化で $`\partial u/\partial t = -g\,\partial\eta/\partial x + \partial\phi/\partial x`$、$`\phi = (H^2/4)\,\partial^2 u/\partial x\partial t`$、
$`\partial\eta/\partial t = -H\,\partial u/\partial x`$ から

```math
\omega^2 = \frac{gHk^2}{1 + (kH)^2/4}
```

![分散関係と底面フィルタ](../figs/nonhydro_dispersion.svg)

**図：線形波の分散関係と底面変位のフィルタ。** (a) は平坦床での無次元位相速度、(b) は底面変位が水面へ伝わる係数です。kH は波数×水深。凡例には比較モデルと曲線の式を示しています。(a) の薄青は位相速度の誤差が 3 % 以内の kH ≲ 2 の範囲、(b) の緑破線は平滑化しない底面加速度源項の比較例で、kH > 2 で符号が反転します。

図 (a) が厳密解との比較です。位相速度の誤差は $`kH = 0.5 / 1 / 2 / 3`$ で
+0.9 / +2.5 / +1.8 / −3.7 %、最大は $`kH \approx 1.4`$ の +3.0 % です。2 次の圧力分布(Green–Naghdi 相当、
$`1/(1 + (kH)^2/3)`$)[^jeschke17]は $`kH = 0.5 / 1`$ で −0.06 / −0.76 % と精度が高い
ものの $`kH = 2 / 3`$ で −5.7 / −13 % と悪化し、射影法では時間微分の
扱いに曖昧さが出ます。ソリトン分裂の後続波($`kH`$ = 1〜2)で線形分布が
劣らず、スカラー 1 個で済むため、**線形分布 $`\beta = h^2/4`$ を採って
います**。

**省いている移流の分。** 上の鉛直の運動量の式は、層平均の鉛直加速度を、その場所での時間変化
$`\partial\bar w/\partial t`$ で取っています。流れが運ぶ分(移流)まで入れた鉛直加速度は、平坦床で次の式です。

```math
\frac{D\bar w}{Dt}
= -\frac{h}{2}\left[\,\nabla\cdot\frac{\partial\mathbf{u}}{\partial t}
+ \mathbf{u}\cdot\nabla\,(\nabla\cdot\mathbf{u}) - (\nabla\cdot\mathbf{u})^2\right]
```

ENCflow の補正は、括弧の第 1 項だけを残します($`\phi = \beta\,\nabla\cdot\mathbf{a}`$ の $`\mathbf{a}`$ は、移流を
含む静水圧の加速度 $`\mathbf{a}^{*}`$ に補正を足した、その場所での流速の時間変化 $`\partial\mathbf{u}/\partial t`$ です)。
第 2・第 3 項を省くのは ENCflow の簡略化で、`f_nh_advection = 1` はこの 2 項を入れます(§7。既定は省く)。
3 つの項をすべて入れ、水平の運動量に Version 2 の圧力の項
$`(\phi/h)\nabla h`$ を入れた式は、Serre・Green–Naghdi の式[^serre53][^gn76]の分散の係数 1/3 を 1/4 に替えたものに
なります。流れのない所の微小振幅の波(上の分散関係)は、第 1 項だけで決まります。省いた 2 項が効くのは、流れの上の
波と、振幅の大きい波です。

**流れの上の波。** 一様流 $`U_0`$ の上の微小振幅の波では、静水圧の加速度は移流と水面勾配の和
$`a^{*} = -U_0\,\partial u/\partial x - g\,\partial\eta/\partial x`$ で、補正はこれを $`1/(1 + (kH)^2/4)`$ 倍にします。
連続式 $`(\omega - U_0 k)\,\eta = Hk\,u`$ と合わせた分散関係は、

```math
(\omega - U_0 k)\left[\,\omega\left(1 + \frac{(kH)^2}{4}\right) - U_0 k\,\right] = gHk^2
```

です。流れと一緒に動く座標で静水と同じ形になる式
$`(\omega - U_0 k)^2\,(1 + (kH)^2/4) = gHk^2`$(省いた 2 項を入れた 1 層の式)とは違います。流れに乗った
角振動数 $`\sigma = \omega - U_0 k`$ のずれは、同じ波数で比べて、$`U_0`$ が波の速さより小さいとき次の大きさです
($`c = \sigma/k`$ は流れに乗った座標の位相速度で、流れと同じ向きに進む波で正、逆らう波で負)。

```math
\frac{\Delta\sigma}{\sigma} \approx -\,\frac{U_0}{c}\,\frac{\mu}{2\,(1 + \mu)},
\qquad
\mu = \frac{(kH)^2}{4}
```

同じ周期の波は、流れと同じ向きに進むとき短く、流れに逆らって進むとき長く(速く)計算されます。
[test/nhcurrent](../../test/nhcurrent/README.md)(フルード数 0.16、静水で $`kH \approx 1`$)では、2 つの式の波数の差が
順流 +1.3 %、逆流 −5.2 % で、測った波数は上の式に順流 −0.1 %、逆流 −0.7 % で合います。厳密な分散関係との差は
順流 −0.7 %、逆流 −10.9 % です(逆流では、1 層のモデルの差 −5.4 % に、省いた項の差が同じ向きに重なる)。差は
$`\mu`$ に比例するので、洪水波や津波の本体のような長い波($`kH \ll 1`$)では小さく、流れに逆らって進む短い波で
大きくなります。`f_nh_advection = 1` の計算は、流れに乗った座標で静水と同じ形になる式に従います(同じ検定で、測った
波数がその式に順流 −0.06 %、逆流 −1.1 %)。厳密な分散関係との差は、逆流で −6.4 % に縮み、順流では省いた項との
打ち消し合いがなくなって −1.9 % に広がります。

**振幅の大きい波。** 波そのものの流速が、移流の役をします。静水深 $`h_0`$ の上を進む波高 $`a`$ の孤立波の速さ $`c`$ は、
$`\varepsilon = a/h_0`$、$`F = c/\sqrt{g h_0}`$、$`s = 1/(1 + \varepsilon)`$ として次の式です(独自の導出。
developer.md §165.4)。

```math
F^2 = \frac{5\,(1 + 2s)}{3s^3 + 6s^2 + 4s + 2}
\quad (\text{既定}),
\qquad
F^2 = \frac{5\,(1 + s)^2}{2\,(1 + 2s + 3s^2 + 4s^3)}
\quad (\text{底面勾配項つき})
```

```math
F^2 = \frac{2\,\bigl[\varepsilon - \ln(1 + \varepsilon)\bigr]}{\ln(1 + \varepsilon) - (1 - s^2)/2}
\quad (\text{移流項つき}),
\qquad
F^2 = 1 + \varepsilon
\quad (\text{移流項と底面勾配項つき})
```

Serre・Green–Naghdi の式の孤立波は $`F^2 = 1 + \varepsilon`$ で[^serre53][^el06]、移流項(`f_nh_advection = 1`)と底面勾配項
(`f_nh_slope = 1`)を合わせた式はこれに一致します。振幅の小さい所では、既定の式が
$`F^2 \approx 1 + \varepsilon - \varepsilon^2/3`$、底面勾配項つきが $`1 + \varepsilon - \varepsilon^2/4`$、移流項つきが
$`1 + \varepsilon - \varepsilon^2/12`$ です。既定の式は、波高が大きいほど遅く、波高をいくら大きくしても
$`F < \sqrt{2.5} \approx 1.58`$ です。移流項つきの式には、この上限がありません。

| $`a/h_0`$ | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.75 | 1.0 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 既定 | 1.0472 | 1.0893 | 1.1270 | 1.1608 | 1.1912 | 1.2548 | 1.3047 |
| 底面勾配項つき(`f_nh_slope = 1`) | 1.0476 | 1.0906 | 1.1295 | 1.1646 | 1.1964 | 1.2632 | 1.3156 |
| 移流項つき(`f_nh_advection = 1`) | 1.0484 | 1.0940 | 1.1370 | 1.1779 | 1.2169 | 1.3071 | 1.3889 |
| $`\sqrt{1 + \varepsilon}`$(Serre・Green–Naghdi) | 1.0488 | 1.0954 | 1.1402 | 1.1832 | 1.2247 | 1.3229 | 1.4142 |
| 既定の差 | −0.15 % | −0.56 % | −1.2 % | −1.9 % | −2.7 % | −5.1 % | −7.7 % |
| 移流項つきの差 | −0.04 % | −0.13 % | −0.28 % | −0.45 % | −0.64 % | −1.2 % | −1.8 % |

**波状段波の先頭の波。** 波状段波(前の水深 $`h_1`$、背後の水深 $`h_2`$)の先頭の波は、段波そのものより遅くは
進めません。段波の速さを古典の跳水の式 $`\mathrm{Fr}^2 = (h_2/h_1)(h_2/h_1 + 1)/2`$ で見積もると、先頭の波は、その
速さの孤立波より高くなければなりません。この下限(独自の見積もり)を、段差 $`h_2 - h_1`$ を単位にして示します。

| $`h_2/h_1`$ | 1.1 | 1.2 | 1.3 | 1.4 | 1.5 | 1.6 | 1.7 | 1.8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 段波のフルード数 | 1.07 | 1.15 | 1.22 | 1.30 | 1.37 | 1.44 | 1.51 | 1.59 |
| 既定 | 1.64 | 1.82 | 2.05 | 2.38 | 2.88 | 3.76 | 5.93 | なし |
| 底面勾配項つき | 1.62 | 1.77 | 1.97 | 2.25 | 2.67 | 3.42 | 5.22 | なし |
| 移流項つき | 1.57 | 1.64 | 1.72 | 1.80 | 1.88 | 1.96 | 2.04 | 2.13 |
| $`F^2 = 1 + \varepsilon`$ の孤立波 | 1.55 | 1.60 | 1.65 | 1.70 | 1.75 | 1.80 | 1.85 | 1.90 |

Serre の式の波状段波の理論では、先頭の波は段差の 2.0 倍前後です($`h_2/h_1`$ = 1.05〜1.43 で 1.99〜2.01)[^el06]。
既定の補正では、段差が大きいほど、先頭の波が高くならなければ段波に付いていけず、$`h_2/h_1 > 1.79`$(フルード数
1.58 超)では付いていける孤立波がありません。段波のフルード数が 1.3 を超える波状段波で、先頭の波が実際より高く、
遅く計算されるのは、砕波による減衰がないこと(§8)に、この性質が重なるためです。`f_nh_advection = 1` では、下限が
段差の 1.6〜2.1 倍に下がり、付いていける孤立波がなくなる上限もなくなります。

## 3. アルゴリズム — ステップ末尾の射影(fractional step)

鉛直構造・計算手順図 (b) のとおり、1 ステップを 3 段に分けます。

1. **静水圧予測子(従来どおり)。** 運動方程式(適応的ルンゲクッタ・
   運動量保存形移流・摩擦・堤防・構造物・境界条件)をそのまま解き、
   エッジ流速 $`u^{*}_e`$ と流量を得ます。
2. **射影(`nh_project`。有効時のみ)。** ステップの静水圧全加速度
   $`a^{*}_e = (u^{*}_e - u^{n}_e)/\Delta t`$(移流・摩擦・RK の効果を含む)
   から、セルごとのポテンシャル $`\phi`$ を反復で解き、エッジ流速を補正して
   流量を作り直します。
3. **連続式(従来どおり)。** 補正後の流量で水深を更新します。両側セルが
   同じ流量を見るので質量保存は厳密なままです。

**離散式。** エッジ → セルの発散 $`D`$ は ENC 格子の方向ごとの通過幅 $`l_k`$(8 方向それぞれの静的な幅。
$`A = \Delta x\Delta y`$)で重み付けし、セル → エッジの勾配 $`G`$ は圧力項と同じ差分(セル中心間距離 $`L_k`$)です。
運動方程式・連続式と違い、壁で塞がれた斜めの幅を軸のエッジへ振り替える調整([通過幅の解説](passage_width.md#4-振り替え--塞がれた配分を開いた方向へ返す))は
入れず、壁の向こうへのエッジは除くだけです。

```math
(D\,a)_i = \sum_{k=1}^{8} \pm\,a_k\,\frac{l_k}{A},
\qquad
(G\,\phi)_e = \frac{\phi_n - \phi_c}{L_k}
```

解くべき方程式はセル $`i`$ ごとに 9 点の線形系です($`\beta_i = (h_i^n)^2/4`$
はステップ内で固定、和は非静水圧エッジだけ)。

```math
\phi_i - \beta_i \sum_{k} w_k\,(\phi_{n_k} - \phi_i) = \beta_i\,(D a^{*})_i,
\qquad
w_k = \frac{l_k}{A\,L_k}
```

$`1/\beta_i`$ を掛けた形 $`\phi_i/\beta_i + \sum_k w_k(\phi_i - \phi_{n_k}) = (Da^{*})_i`$
は対称正定値なので共役勾配法(CG)が使えます。補正は

```math
u^{n+1}_e = u^{*}_e + \Delta t\,\frac{\phi_n - \phi_c}{L_k},
\qquad
mn_e = u^{n+1}_e\,h_e
```

$`h_e`$ は運動方程式が面流束に使ったエッジ水深そのものです。1 次元・
平坦床の線形解析では、半離散の分散関係が $`\omega^2 = gH\Lambda/(1 + \beta\Lambda)`$
($`\Lambda`$: 離散ラプラシアンの固有値)に**厳密に**一致します
([test/nhwave_nh](../../test/nhwave_nh/README.md) で $`kH`$ = 0.25〜2 の中央の行の周期が理論に 0.12% 以内)。

**ソルバ。** `nh_solver = 2`(CG。既定)と 1(Jacobi)。恒等項があるため
条件数は $`\kappa \approx 1 + \beta\Lambda_{\max} = 1 + (H/\Delta x)^2`$(正方形のセルでは離散ラプラシアンの最大固有値が
$`\Lambda_{\max} = 4/\Delta x^2`$)で、格子数によりません。CG の反復は 1 ステップ平均で、平坦な床の検証ケース・例題で
13〜83 回([test/nhwave_nh](../../test/nhwave_nh/README.md) の $`\Delta x = H/8`$ で 48 回)、斜面を遡上する砕波
([test/nhbreak](../../test/nhbreak/README.md))で 104 回、水深 2000 m の断層津波
([examples/tsunami_fault](../../examples/tsunami_fault/README.md)。加速度項つき)で 215 回です。底面勾配項を入れると約 2 倍に
なり(§7)、地滑り津波([examples/landslide_tsunami](../../examples/landslide_tsunami/README.md))では 250〜850 回です。Jacobi は $`\Delta x \ll H`$ で
収束が遅く(test/nhwave_nh で平均 416 掃引、上限 500 で止まるステップもある)比較用です。上限 `nh_itmax` までに
収束しないステップは、警告(`swflow_enc_nh: CG did not converge in 500 iterations`)を出して、そこまでの解で続けます。
反復の平均・最大と収束しなかったステップの数は、計算の終わりに標準出力に出ます
(`swflow_enc_nh: steps …, iterations avg … max …, … not converged …`)。内積は行ごとの部分和を決まった順序で
足す決定的総和で、**同じ実行ファイルなら、スレッド数と MPI ランク数に
よらず結果はビット単位で同一**です([並列実行](parallel.md))。
底面勾配項(`f_nh_slope = 1`)の計算でこれが成り立たなかった以前の版は、§9 の表にあります。
反復内の通信は CG の行列ベクトル積ごとのハロ交換 1 回と内積の集約です。

**なぜステップ末尾に 1 回か。** (1) ルンゲクッタの各段に入れると反復解を
段ごとに解くことになり、全エッジの予測子を先に完成させる 2 パス構造が
要る。(2) 「エッジ局所の陰的補正(近傍の寄与を固定してスカラーで解く)」
は楕円型方程式の Jacobi 反復の 1 回目に過ぎず、必要解像度
$`\Delta x \lesssim H/2`$ では目標の補正量の 1/3〜1/9 しか出ない(線形解析。
developer.md §69、plan §4)。楕円型の補正は 1 点の変化が近傍に同時に
効くため、反復で解くしかありません。

**コスト。** 全域で解く場合、定在波の試験([test/nhwave_nh](../../test/nhwave_nh/README.md)。$`10^4`$ セル、CG 平均 48 反復/
ステップ)で CPU 時間は静水圧の約 1.3 倍です(1 スレッド)。反復の多い計算ほど増え、平坦な床で 2〜3 倍
([examples/tsunami_meander](../../examples/tsunami_meander/README.md)。平均 75〜83 回)、底面勾配項・加速度項を入れた
地滑り津波で 2〜6 倍([examples/landslide_tsunami](../../examples/landslide_tsunami/README.md))です。活性集合(§5)で解く範囲を
限ると、長波・定常流・氾濫の領域にはコストが乗りません。

## 4. 静水圧に退化させる場所(マスク)

図 (c) のとおり、非静水圧で解くのは次の条件を満たす**候補セル**だけで、
それ以外は $`\phi = 0`$(静水圧)です。マスク外に接するエッジは補正しません
(エッジの有効度は両セルの min)。

| 条件 | 理由 |
|---|---|
| 有効セル($`x > 0`$)で海域マスク(`sw`)でない | 潮位強制の対象は静水圧のまま |
| $`h \ge`$ `nh_hmin`(既定 0.1 m) | 乾湿前縁・極浅水・砕波後の段波は静水圧で扱う(段波として運動量保存形移流に散逸させる) |
| 家屋占有なし(`gv = 1`)、サブグリッド河道幅・断面形 σ なし | 作用素がこれらを入れないので、どの設定(`f_nh_slope` などを入れても)でも候補から外す |
| 砕波セルとその縁でない(§6) | 1 層モデルは砕波を表せないため静水圧へ切り替える |
| 強制境界(水位規定セル群と、区間流入・自由流出・放射・側方 Neumann の面を持つセル)から `nh_bc_margin` セル以内でない(0 なら有効セルの初期の最大水深 $`H`$ から $`\max(2, \lceil 2H/\min(\Delta x, \Delta y)\rceil)`$) | 規定流束・規定水位と射影の補正が干渉して境界から発散する |
| ネストの子格子では帯のセルでない | 帯は、`nest_nh = 1`(既定)では親の $`\phi`$ を既知(Dirichlet)値として受け取り、0 では静水圧($`\phi = 0`$)([ネスティング](nest.md)) |
| エッジ: 両セルが候補で、河道の堤防・[海岸堤防](geoinfo.md#海岸堤防)の壁の辺でなく、通過幅がゼロでない | 壁の辺は運動方程式が流速・流量を上書きして閉じる。補正を足すと閉じた壁を水が越える |

想定する空間構造は「沖・河川内 = 非静水圧 → 浅水化・砕波・極浅水 =
静水圧 → 遡上・氾濫」です。

## 5. 活性集合 — 必要な場所だけで解く(`f_nh_adaptive = 1`)

適応的ルンゲクッタと同じ発想で、「分散が効くセル」だけで反復します。
楕円型の補正 $`(1 - \beta\nabla^2)\phi = s`$ の Green 関数は
$`\exp(-r/\sqrt{\beta}) = \exp(-2r/H)`$、すなわち **e 倍減衰距離が $`H/2`$**
なので、数水深より遠くは事実上無関係です。

**検出量。** 静水圧の加速度に対する補正の比

```math
\chi_i = \frac{|\beta_i (D a^{*})_i|}{\bar a^{*}_i + |\beta_i (D a^{*})_i|}
\;\approx\; \frac{(kH)^2/4}{1 + (kH)^2/4}
```

($`\bar a^{*}_i`$ は 8 エッジの $`|a^{*}|`$ の RMS)。振幅によらず、長波・
定常流では 0 に近くなります。`f_nh_advection = 1` では右辺の $`N`$(§7)が、`f_nh_bottom = 1` では底面の加速度の
源項が分子に入るので、水深や流速が場所で変わる定常流や、動く底面の上では 0 になりません。$`\chi >`$ `nh_chi_on`(既定 0.06 = 静水圧との
位相速度差 3% の水準)のセルを**種**にします。比の検出量は丸め誤差
レベルの短波まで拾うため、補正量の絶対下限 `nh_amin` と領域最大に
対する相対下限 `nh_arel` を併用します。`nh_detector = 2` は絶対型
$`|\beta Da^{*}|/g`$(比較用)。

**縁。** 種を 8 近傍で `nh_margin` 回膨張します。0 なら、そのステップの候補セルの最大水深 $`H_{\max}`$ と最小格子幅から
$`\max(2, \lceil 2H_{\max}/\min(\Delta x,\Delta y)\rceil)`$ 回を自動で決めます(減衰距離 $`H/2`$ の 4 倍が目安)。

**反復。** 種+縁だけで反復し、単独格子では外は $`\phi = 0`$。
ネスト子格子の境界帯は、`nest_nh = 1`(既定)では親から与える $`\phi`$ を既知値として扱います。活性集合はステップ間に
状態を持たないので、再開しても変わりません(再開で保存しない状態は §8 の「制約」)。

全域解との差は縁幅で指数的に減り、盛り上がり波の試験(developer.md §69.2)では縁 4 / 8 / 16
セルで 9.4e-4 / 4.0e-4 / 1.0e-4 m(補正量 0.47 m の 0.02〜0.2%)でした。

## 6. 砕波の扱い(`f_nh_breaking`、`nh_break_visc`)

1 層モデルは波を砕きません。斜面を遡上する砕波性の孤立波
(Synolakis の実験[^synolakis87]の $`a/H = 0.28`$、[test/nhbreak](../../test/nhbreak/README.md))をスイッチなしで走らせると、
波は形を保って汀線に達した後、薄い舌として遡上し、遡上高 $`R/H`$ が 0.71
(実験則 0.42 の 1.7 倍。エッジ水深を平均の頭打ち `f_hcap_upwind = 1` にすると 1.64)になります。そこで
hybrid Boussinesq 系[^tonelli09][^tissier12]や SWASH[^smit13] と同じく、**砕波と判定した場所を静水圧に
落とし、段波として運動量保存形移流に散逸させます**([移流項の
スキーム](advection.md))。

**判定(`nh_break_type`)。**

| 型 | 判定量 | 備考 |
|---|---|---|
| 1 | 水面上昇速度 $`\partial\eta/\partial t > \alpha\sqrt{gh}`$($`\alpha`$ = 0.6、接するセルは $`\beta`$ = 0.3、波頂通過まで維持) | SWASH 型[^smit13]。状態を持つ。[test/nhbreak](../../test/nhbreak/README.md) の格子($`\Delta x = H/4`$)でも発火する(遡上高は同 README の表 D) |
| 2 | フルード数 $`\lvert V\rvert/\sqrt{gh} >`$ `nh_break_fr`(0.6) | 局所・状態なし |
| 3 | 水面勾配 $`\lvert\nabla\eta\rvert >`$ `nh_break_slope`(0.3。8 近傍の最大) | **既定**。局所・Galilean 不変・状態なし |

砕波セルの周り `nh_break_margin` セル(0 なら、そのステップの候補セルの最大水深 $`H`$ から
$`\max(2, \lceil 2H/\min(\Delta x, \Delta y)\rceil)`$)も
静水圧にし、波の前面だけでなく波頂まで含めて非静水圧の圧力が砕波前線を
押し続けないようにします。段波先端の 1 セル幅スパイク(両側平均の
エッジ水深が前線で小さくなる。[移流項のスキーム](advection.md) §5)が
非静水圧との切替で発散に化けるため、**砕波スイッチを使う計算は
`f_hcap_upwind = 2` が必須**です(起動時には検査しません)。スイッチを使わない波状段波の計算
([test/nhbore](../../test/nhbore/README.md) は両側平均の 0)には要りません。

**砕波域の散逸(`nh_break_visc`)。** スイッチだけでは段波の跳躍条件の
散逸しか働かず、プランジング砕波が失うエネルギーを表せません(下の表の $`\Delta x = H/8`$ の収束した
計算で実験則の +45 %、摩擦 $`n = 0.01`$ を入れても +18 %)。砕波セル(縁を含む)に
渦粘性

```math
\nu_b = \texttt{nh\_break\_visc}\;B\;h\sqrt{gh}\;|\nabla\eta|,
\qquad
B = \mathrm{clip}\!\left(\frac{|\nabla\eta| - s}{s},\,0,\,1\right),
\quad s = \texttt{nh\_break\_slope}
```

を与え、運動方程式の拡散項 $`\nabla\cdot(\nu\nabla\mathbf{u})`$
([拡散項の解説](diffusion.md))で散逸させます。Kennedy ら[^kennedy00]の $`\nu = B\,\delta_b^2\,h\,\partial\eta/\partial t`$
を、進行波の運動学 $`\partial\eta/\partial t \approx c\,|\partial\eta/\partial x|`$
で局所・状態なしの形にしたもので、文献の定数 $`\delta_b = 1.2`$ に相当する
1.44 が目安です(既定 0 = 無効)。`f_nh_breaking = 1` のときだけ働きます。$`\nu_b`$ は射影の後に求め、次のステップの
拡散項に足します(1 ステップ遅れ)。`f_diffusion_term = 0` でも、この渦粘性のために拡散項を計算します。足した粘性は
拡散項の陽解法の安定の上限で頭打ちにし、頭打ちにしたことを 1 回だけ標準出力に出します。

**遡上高の到達点**([test/nhbreak](../../test/nhbreak/README.md)、$`R/H`$。実験則 0.42。試験の設定は既定と違い、
`nh_hmin = 0.05` m、`nh_break_slope = 0.2`、`nh_break_margin = 8`。$`\Delta x = H/8`$ の列は
test/nhbreak の記録の計算で、今のコードでは回し直していません):

| 構成 | $`\Delta x = H/4`$、dt 0.02 | $`\Delta x = H/8`$、Cr 0.07 |
|---|---:|---:|
| 静水圧 | 0.39(平坦部で早期に段波化) | 0.33 |
| 非静水圧、スイッチなし | 0.71 | — |
| 非静水圧+スイッチ | 0.56 | 0.61(摩擦 $`n`$ = 0.01 で 0.50) |
| 同+摩擦 $`n`$ = 0.01+渦粘性 1.44 | — | **0.46**(+9%) |

試験設定の 0.56 は、時間刻みの誤差(記録で +10%)と平坦部の数値散逸(同 −15%)が
打ち消し合った値です。時間中心(`f_time_center = 1`。[ENC 格子](encgrid.md) §6)を入れると、この構成の遡上高は
時間刻みによらず 0.49 になります(入れない計算を時間刻み 0 へ外挿した値と同じ)。静水圧の構成は、入れても、時間刻みを
4 分の 1 にすると遡上高が 14〜17 % 下がります(test/nhbreak の結果の節)。**砕波・遡上を定量評価するときは Cr ≲ 0.1、
$`\Delta x \lesssim H/8`$ で収束を確認し、摩擦 $`n \approx 0.01`$ と渦粘性
1.44 を併用**してください。それでも砕波を含む遡上高には ±10〜20% の
不確かさがあります。

## 7. 底面勾配項(`f_nh_slope`)・動く底面(`f_nh_bottom`)・鉛直加速度の移流項(`f_nh_advection`)

**底面勾配項(Version 2)。** §2 の $`-(h/2)\,\mathbf{a}\cdot\nabla z_b`$ と
$`(\phi/h)\nabla(h + 2z_b)`$ を加えます。ENC の 8 方向重みが
$`\sum_k l_k d_k\,\mathbf{n}_k\mathbf{n}_k^{\mathsf T}/(2A) = I`$ を満たすことを
使って $`\mathbf{a}\cdot\nabla z_b`$ をセルで離散化し、

```math
\phi_i = \frac{h_i}{4}\sum_k w^d_k\,(h_i - \Delta z_k)\,a_k^{\rm out},
\qquad
a_e = a^{*}_e + \frac{\phi_n - \phi_c}{L_k} + (\phi_c + \phi_n)\,\sigma_e,
\quad
\sigma_e = \frac{\Delta(h + 2z_b)}{2 h_e L_k}
```

とします(平坦なら $`\beta D a`$ に戻る)。段差の大きい所で係数が大きくなりすぎないよう、$`h_i - \Delta z_k`$ は 0 で
下を切り、$`\sigma_e`$ は $`\lvert\Delta(h + 2z_b)\rvert \le h_e`$ に抑えます(ENCflow 独自の上限)。作用素が非対称になるため、CG は
平坦部分を解いて勾配項を Picard 反復で回し、反復回数が約 2 倍になります。
1:20 の斜面と棚([test/nhshelf](../../test/nhshelf/README.md))では Version 1 との差が先頭の山で約 6%
(2 番目の山で 2%)で、既定は 0。急な地形変化(棚の段差、海底地滑り)向けの研究
オプションです。

**動く底面の加速度項。** 底面が動くとき(地滑り津波 `f_bedslide`、
[規定底面運動](bedmotion.md)、地形変化、API による $`z`$ の更新)、
$`\partial z_b/\partial t`$ 自体は静水圧部が既に扱っています(「$`h`$ を変えず
$`z`$ を動かす → 水面がそのまま持ち上がる」)。非静水圧が付け加えるのは
水柱を鉛直に加速することへの慣性反力で、これが底面変位を水面へ写すときの
短波の減衰(Kajiura のフィルタ[^kajiura63] $`1/\cosh kH`$)を与えます。素朴に
$`-(h/2)\ddot z_b`$ を源項に入れると、底面変位 → 水面のフィルタは

```math
F_{\rm naive}(k) = \frac{1 - \beta k^2}{1 + \beta k^2}
```

で $`kH > 2`$ で符号が反転し、格子スケールでは −1 になります。慣性のない
底層(Voellmy 型)と結合すると、水面の格子スケールの乱れ → 底層の応答 →
$`\ddot z_b`$ → 水面、という 1 ステップの正帰還で発散しました。そこで
源項の半分を同じ Helmholtz 作用素で平滑化した

```math
S_i = -\frac{h_i}{4}\bigl(\ddot z_{b,i} + \ddot z_{s,i}\bigr),
\qquad
(1 + \beta L)\,\ddot z_s = \ddot z_b
\;\;\Longrightarrow\;\;
F(k) = \frac{1}{(1 + \beta k^2)^2}
```

を使います(分散関係・底面フィルタ図 (b))。$`1/\cosh kH`$ に $`k^4`$ の係数まで近く、全波数で非負、
格子スケールで 0 です。$`\ddot z_b`$ はモジュールが私有する前ステップの
$`z`$ との 2 階差分(1 ステップ遅れ。$`z`$ を動かすすべてのプロセスに効く)で、
底面が動くステップだけ余分に 1 回解きます。Hammack 型[^hammack73]の規定隆起
([test/nhbottom](../../test/nhbottom/README.md) 構成 1)では先頭波高が厳密解(ポテンシャル流)より +4.8%
(静水圧 +46%、加速度項なし +17%。モデルの線形理論と厳密解の差は +3.9%)。慣性なしの底層との結合(同 構成 2、
[examples/landslide_tsunami](../../examples/landslide_tsunami/README.md) の C)では斜面下端に
1 層モデルの遮断周波数 $`\sqrt{4g/H}`$ に捕捉された自励振動が残るため、
堆積域直上の水位は使わないでください。

**鉛直加速度の移流項(`f_nh_advection = 1`)。** §2 の「省いている移流の分」の第 2・第 3 項 $`N`$ を、圧力の式の右辺に
足します。層平均の鉛直加速度を、その場所での時間変化でなく、流れに乗った微分 $`D\bar w/Dt`$ で取ることにあたります。

```math
\phi = \beta\,\bigl(\nabla\cdot\mathbf{a} + N\bigr),
\qquad
N = \mathbf{u}\cdot\nabla(\nabla\cdot\mathbf{u}) - (\nabla\cdot\mathbf{u})^2
\;\;\Longrightarrow\;\;
\bigl(1 - \beta\nabla^2\bigr)\,\phi = \beta\,\bigl(\nabla\cdot\mathbf{a}^{*} + N\bigr)
```

解く方程式の左辺は変わらず、右辺に $`\beta N`$ が加わります。$`N`$ は、ステップの頭の流速 $`\mathbf{u}^{n}`$ から、§3 の発散
$`D`$ と、底面勾配項と同じ 8 方向の重みの恒等式による中心差分で求めます($`u^{\rm out}_k`$ はエッジ $`k`$ の外向きの流速、
$`n_k`$ はその向こうのセル)。

```math
N_i = \sum_{k=1}^{8} \frac{w^d_k}{2}\,u^{\rm out}_k\,\bigl[(D\mathbf{u})_{n_k} - (D\mathbf{u})_i\bigr] - (D\mathbf{u})_i^{\,2}
```

$`\mathbf{a}^{*}`$ はステップの間の加速度なので、$`N`$ も半ステップ先の値にそろえ、前のステップの値と外挿した
$`\tfrac{3}{2}N^{n} - \tfrac{1}{2}N^{n-1}`$(2 次の Adams–Bashforth)を使います。$`N^{n}`$ だけを使う形は、流れの上の波の
振幅が時間刻みに比例して変わる分(§8 の「時間刻み」)が大きく、予測した流速 $`\mathbf{u}^{*}`$ から作る形は格子の幅の
波長で不安定でした(developer.md §165.7)。足す項は Serre・Green–Naghdi の式[^serre53][^gn76]の鉛直加速度のうち平坦床の
分で、射影への組み込み方(右辺に足す・外挿・下の上限)は ENCflow 独自です。変わるのは次の 3 つです。

- **流れの上の波**: 一様流の上の分散関係が、流れに乗った座標で静水と同じ形
  $`(\omega - U_0 k)^2\,(1 + (kH)^2/4) = gHk^2`$ になります。[test/nhcurrent](../../test/nhcurrent/README.md) では、測った
  波数がこの式に順流 −0.06 %、逆流 −1.1 % で合います(移流項なしでは +1.2 %・−5.9 %)。
- **振幅の大きい波**: 孤立波の速さが $`\sqrt{g(h_0 + a)}`$ に近づきます(§2 の表)。
  [test/nhsolitary](../../test/nhsolitary/README.md) の $`a/H = 0.28`$ の孤立波は、移流項つきの式に 0.13 % 以内で合い、
  $`\sqrt{g(H + a)}`$ より 0.15〜0.42 % 遅く進みます(移流項なしでは 0.9〜1.2 %)。
- **波状段波の先頭の波**: 段波に付いていくために要る高さ(§2 の表)が下がります。
  [examples/tsunami_meander](../../examples/tsunami_meander/README.md) の直線水路(段波のフルード数 1.32)では、8 m の
  第 1 波が段差の 2.42 倍から 1.95 倍になります(計測は 1.31 倍)。

使うときの注意と限界は次のとおりです。

- **平坦床の形です。** 底面の勾配に沿って流れが運ぶ分 $`\mathbf{u}\cdot\nabla(\mathbf{u}\cdot\nabla z_b)`$ は入れていません
  (`f_nh_slope = 1` と併用しても、足すのは上の $`N`$ だけ)。斜面の上の、流れのある所の短い波では、省いた分が残ります。
- **1 層のモデルそのものの差は残ります。** 流れに逆らう短い波は、移流項を入れても実際より長く計算されます
  ([test/nhcurrent](../../test/nhcurrent/README.md) の逆流で、厳密な分散関係から −6.4 %)。流れと同じ向きの波では、
  省いた項との打ち消し合いがなくなり、厳密な分散関係との差が −0.7 % から −1.9 % に広がります。
- **既定の時間積分では、時間刻みによる波の成長(§8)が残り、振幅の大きい波では大きくなります。** [test/nhsolitary](../../test/nhsolitary/README.md) の
  $`a/H = 0.28`$ の孤立波の 60 s の波頂は、Δt = 0.02・0.01・0.005 s で初期値の 1.18・1.05・1.00 倍(移流項なしは 1.10・
  1.02・0.98 倍)で、時間刻み 0 へ外挿した値からの差が、移流項なしの 1.2〜1.5 倍あります。
  [test/nhbore](../../test/nhbore/README.md) の $`a/H = 0.2`$ の波状段波の 90 s の先頭の波は、段差の 2.68・2.15・2.00 倍
  (移流項なしは 2.57・2.28・2.17 倍)で、外挿すると 1.91 倍(2.09 倍)です。一様流の上の線形の波では、変化は
  ほとんど同じです(§8)。振幅の大きい波で差が開く理由は分かっていません。波高を読む計算では、時間刻みを半分に
  した計算と比べます。
  時間中心 `f_time_center = 1`([ENC 格子](encgrid.md) §6)と一緒に使うと、この成長はなくなります。同じ孤立波の 60 s の波頂は、
  Δt = 0.02・0.01 s で初期値の 0.950・0.954 倍です。同じ波状段波の 90 s の先頭の波は段差の 1.84・1.86 倍で
  (移流項なしの時間中心は 2.03・2.06 倍)、Serre の式の理論(2.01 倍)より 7〜9 % 低い値です。
- **砕波の減衰は入りません。** 砕け始める波状段波の第 1 波は、移流項を入れても計測より高く計算されます(上の例題で
  1.95 倍と 1.31 倍)。
- **上限 `nh_adv_gmax`。** $`N`$ が作る鉛直加速度 $`(h/2)\lvert N\rvert`$ を、重力加速度の `nh_adv_gmax` 倍(既定 0.5。
  0 で上限なし)で抑えます。初期水位の段差(ゲートを開けた直後)や階段状の壁の角では、流速が格子の幅で変わるために
  $`N`$ が大きくなり、上限がないと水位に格子の幅のスパイクが出ます。波の中では上限は働きません(孤立波の中の
  $`(h/2)\lvert N\rvert`$ は、Serre の式の波形で見積もると、$`a/h_0`$ = 0.28 で重力加速度の 0.01 倍、0.5 で 0.04 倍、
  0.75 で 0.10 倍)。上限が働いたセル・ステップの数は、計算の終わりに標準出力に出ます
  (`advective terms limited by nh_adv_gmax in N cell-steps`)。
  [examples/tsunami_meander](../../examples/tsunami_meander/README.md) の直線水路では、上限を 0.25・1・上限なしに
  変えても、第 1 波の波高の差は 0.06 以内です。上流水槽のある蛇行水路では、上限なしにすると、水槽と水路の
  つなぎ目の角の近くに水位のスパイクが出て広がり(水深 0.2〜0.3 m の所に 0.02 m 以下のセル、流速は最大 3.9 m/s)、結果は
  使えません。上限は物理的な根拠のある値ではなく、壁の角のための数値設定です。
- **再開。** 前のステップの $`N^{n-1}`$ は保存しません。計算の最初と再開の直後の 1 ステップ、非静水圧で解き始めた
  直後のセルは、$`N^{n}`$ だけを使います。中断なしの計算と再開した計算は、その 1 ステップの分だけ一致しません
  ([再開](restart.md))。
- **確かめた範囲。** 精度を確かめたのは、一様流の上の線形の波、平坦床の孤立波と波状段波、水路の段波の例題です。
  `f_nh_slope = 1`・`f_nh_adaptive = 1`・`f_nh_bottom = 1` との併用は、計算が止まらずに回ること、逐次と MPI の結果の
  一致、配列の添字の検査だけ、`f_nh_breaking = 1` との併用は、止まらずに回ることと配列の添字の検査だけを確かめて
  いて、斜面や遡上での精度は見ていません。ネスティングとの併用は確かめていません。
- **コスト。** 1 ステップに、セルごとの 8 方向の和が 2 回(発散と、その移流)と、ハロの交換が 1 回増えます。配列は、
  帯の大きさのものが 2 本(`f_nh_slope = 1` と併用すると 3 本)増えます。計算時間は、ソルバの反復が変わらない
  [test/nhsolitary](../../test/nhsolitary/README.md) で移流項なしの 1.01〜1.05 倍、
  [test/nhcurrent](../../test/nhcurrent/README.md) の順流で 1.00 倍でした(1 スレッド)。
  [examples/tsunami_meander](../../examples/tsunami_meander/README.md) の 4 つの構成では、ソルバの反復が平均
  75〜83 回から 66〜73 回に減り、計算時間は 0.95〜0.98 倍でした(2 スレッド)。

## 8. 適用範囲と使い方の要点

- **解像度**: $`\Delta x \le H/2`$、検証では $`H/4`$〜$`H/8`$。粗い格子では
  数値分散に埋もれます(§1)。
- **既定の組合せ**: `f_nonhydrostatic = 1` だけで Version 1・CG・全域、砕波スイッチなし。
  `f_nh_adaptive = 1` で活性集合。斜面で砕ける波(遡上)を含むなら
  `f_nh_breaking = 1` と、それに必須の `f_hcap_upwind = 2`(+ `nh_break_visc = 1.44`)。段波は下の「段波」の項。
  急な地形変化で `f_nh_slope = 1`、地滑り津波の近地で `f_nh_bottom = 1`。
  流れに逆らって進む短い波と、振幅の大きい波(孤立波、フルード数が 1.2 を超える波状段波の先頭の波)の速さを
  直すなら `f_nh_advection = 1`(§7。波高を読むときは、時間刻みを半分にした計算と比べるか、時間中心
  `f_time_center = 1` を一緒に使う)。
- **エッジ水深**: 砕波・段波のない分散性の波(棚や斜面でのソリトン分裂など)は両側平均
  `f_hcap_upwind = 0` にします。既定の 1(平均を上流側水深で頭打ち)と 2(上流側水深)は、幅の狭い波を
  数値拡散で削ります([test/nhshelf](../../test/nhshelf/README.md) の先頭の山は、0 で KdV の予測を越えて育ち、
  1・2 では棚の上で減衰する)。砕波スイッチを使うなら 2 が必須です(§6)。
- **段波(ダム破壊・ゲート急開・河川を遡上する津波の先端)**: 砕波スイッチは、掛かった所を静水圧の段波に
  置き換えます。静水圧の段波の先端は水面勾配の判定に掛かり続けるので、一度掛かると外れません。初期水位の段差から
  始めると計算の最初に掛かり、結果は静水圧の計算と同じになります。なだらかな水面から始めても、波状段波の第 1 波の
  前面の勾配が判定を超えた時点から、先端は静水圧の段波になって波列を失います。波列を保ったまま第 1 波が砕ける
  状態(弱く砕ける波状段波)は表せません。スイッチなしの計算は、第 1 波が砕け始める領域(段波のフルード数が
  1.3 前後より上)で、第 1 波を実際より高く、遅く計算します。理由は 3 つあります。(1) 砕波の減衰がありません。
  (2) 鉛直加速度のうち流れが運ぶ分を省いているので、振幅の大きい波が遅く進み、第 1 波は段波に付いていくために
  高くなります(§2。フルード数 1.3 で段差の 2.4 倍以上。Serre の式の理論では 2.0 倍前後)。(3) 第 1 波は時間刻みに
  応じて育ちます(次の項)。蛇行水路の水理実験(フルード数 1.32 の波状段波)との比較では、直線水路の第 1 波が
  計測の 1.1〜1.9 倍になり、計測値は静水圧の計算とスイッチなしの非静水圧の計算の間に入りました
  ([examples/tsunami_meander](../../examples/tsunami_meander/README.md)。時間刻みを半分にしても第 1 波は 1 % しか
  下がらず、この例題では (1) と (2) が主な理由です)。`f_nh_advection = 1`(§7)は (2) を取り除きます。同じ例題の
  直線水路で、ゲートから 8 m の第 1 波が段差の 2.42 倍から 1.95 倍(底面勾配項も入れると 1.87 倍)に下がり、静水圧の
  計算からの到達の遅れが無次元時間 1.0 から 0.3 に縮みます。計測の第 1 波は 1.31 倍で、残る差は (1) の砕波の
  減衰です。これは `f_nh_advection = 1` でも入りません。
- **時間刻み**: ENCflow の既定の時間積分は 1 次精度で、流れと同じ向きに進む波の振幅が時間刻みに比例して増え、流れに
  逆らう波は減ります(式は [ENC 格子](encgrid.md) §6。[test/nhcurrent](../../test/nhcurrent/README.md) が、一様流の
  上の波で確かめます)。波そのものの流速が大きい波でも同じ向きに働き、波状段波の先頭の波と振幅の大きい孤立波は、
  時間刻みに応じて育ちます。[test/nhbore](../../test/nhbore/README.md) の $`a/H = 0.2`$ の段差(クーラン数 0.3)では、
  先頭の波が 90 s で $`2.57a`$、時間刻みを半分・4 分の 1 にすると $`2.28a`$・$`2.17a`$ で、3 つから時間刻み 0 へ外挿した
  高さは $`2.09a`$ でほぼ頭打ちになります(Serre の式の理論[^el06]は $`2.01a`$)。[test/nhsolitary](../../test/nhsolitary/README.md) の $`a/H = 0.28`$ の孤立波の
  波頂は、60 s で 10 % 高くなり、時間刻みを半分にすると 2 % です。波高を読む計算では、時間刻みを半分にした計算と
  比べて確かめます。`f_nh_advection = 1` では、流れの上の線形の波の変化はほとんど同じで(同じ検定の順流で
  +0.0108 /s と +0.0109 /s)、振幅の大きい波の成長が大きくなります(§7)。
  時間中心 `f_time_center = 1`([ENC 格子](encgrid.md) §6)は、移流項と連続式のエッジ水深を半ステップ先の値にして、時間刻みに
  比例するこの変化をなくします。同じ段差の先頭の波は 90 s で $`2.03a`$、時間刻みを半分にして $`2.06a`$ で、同じ孤立波の
  60 s の波頂は初期値の 0.944・0.947 倍です(既定の時間積分の 3 つの時間刻みから時間刻み 0 へ外挿した値は 0.951 倍)。
  時間中心では、クーラン数を 0.5 以下に保ちます。段波(水位の不連続)の位置と高さは、時間中心で良くなりません
  ([test/dambreak](../../test/dambreak/README.md))。
- **側壁のそばのセル**: 領域マスクの壁に接するセルとその隣のセルでは、非静水圧の計算の波の山が、水路の中央より
  低く出ます(同じ例題の直線水路の波状段波で 8 % と 3 %。静水圧の計算では差が 1 % ほど)。平坦な水槽の検定でも
  同じ向きに出ます([test/nhsolitary](../../test/nhsolitary/README.md) の孤立波で、壁に接する行の波頂が中央の行より
  2.0〜2.4 % 低く、[test/nhwave_nh](../../test/nhwave_nh/README.md) の定在波で、40 s の壁の行の水位が中央の行の 0.85 倍)。
  射影の作用素が壁の行で内部と違う(§3 の離散式。壁の向こうへの斜めのエッジを除くだけ)ことが関わると見られますが、
  原因は切り分けていません(docs/handoff.md の 00af。非静水圧と MUSCL の組で壁ぎわの行に短い波が育つ 00aa とは別の件)。
  岸沿いの波高を読むときは、この分を見込みます。
- **制約**: 土石流(`f_debris`)と、水田貯留の双方向の交換(`f_pd_exchange = 1`)・区画の解像(`fn_pd_plot`)とは
  併用できません(起動時に止まります)。非静水圧補正の私有状態は再開で保存しません。既定の構成はステップ間に状態を
  持たないので影響はなく、次の 4 つは復元直後の 1 ステップが中断なしの計算と違います: 底面加速度項(`f_nh_bottom = 1`。
  加速度を 0 とする)、砕波判定 1(履歴なし)、移流項(`f_nh_advection = 1`。前のステップとの外挿なし)、砕波域の渦粘性
  (`nh_break_visc > 0`。$`\nu_b`$ なし)([再開](restart.md))。
- **ネスティング**: 子格子の帯は、`nest_nh = 1`(既定)では親の $`\phi`$ を Dirichlet 既知値として
  受け取り、`nest_nh = 0` では静水圧($`\phi = 0`$)です([ネスティング](nest.md)。親子の一致の検定は
  [test/nest_identity](../../test/nest_identity/README.md) の nh 構成、帯の扱いの比較は
  [examples/nest_reflect](../../examples/nest_reflect/README.md))。

### パラメータと既定値の根拠

根拠欄の分類語の意味は[既定値の根拠の読み方](../users_guide.md#既定値の根拠の読み方)を参照してください。 一覧は[浅水流計算の章](swflow.md)の表に
あります。ここでは既定値の根拠だけを示します。

| パラメータ | 既定 | 意味 | 根拠 |
|---|---:|---|---|
| nh_hmin | 0.1 m | この水深未満は静水圧のまま | **経験値** 乾湿前縁・極浅水・砕波後の段波を運動量保存形移流の段波として扱う(§4)。dd より大きい値 |
| nh_solver | 2(CG) | 反復ソルバ | **検証ケース** CG の反復は平坦な床で 1 ステップ平均 13〜83 回(§3)。Jacobi は [test/nhwave_nh](../../test/nhwave_nh/README.md) の $`\Delta x = H/8`$ で平均 416 掃引(上限 500 で止まるステップもある) |
| nh_tol / nh_itmax | 1e-6 / 500 | 収束判定・反復上限 | **数値設定** 条件数が格子数によらない($`\kappa \approx 1 + (H/\Delta x)^2`$)ため余裕のある上限。収束しないステップは警告して続ける(§3) |
| nh_bc_margin / nh_margin / nh_break_margin | 0(自動 $`\max(2, \lceil 2H/\min(\Delta x, \Delta y)\rceil)`$) | 強制境界・種・砕波セルの周りの縁幅。$`H`$ は、`nh_bc_margin` では有効セルの初期の最大水深、ほかの 2 つではそのステップの候補セルの最大水深 | **導出** Green 関数の e 倍減衰距離 $`H/2`$ の 4 倍(§5)。盛り上がり波の試験で縁 4 / 8 / 16 セルの差 9.4e-4 / 4.0e-4 / 1.0e-4 m |
| nh_chi_on | 0.06 | 活性集合の検出閾値(分散比 $`\chi`$) | **導出** §2 の分散関係から: 静水圧との位相速度差 3% に相当する $`(kH)^2/4 / (1 + (kH)^2/4)`$ の値 |
| nh_amin / nh_arel | 1e-5 m/s² / 1e-3 | 検出の絶対・相対下限 | **数値設定** 比の検出量が丸め誤差レベルの短波を拾うのを防ぐ(§5) |
| nh_break_type / nh_break_slope | 3 / 0.3 | 砕波判定(水面勾配) | **検証ケース** 局所・Galilean 不変・状態なしの判定。[test/nhbreak](../../test/nhbreak/README.md) で遡上高を実験則と比べる(§6) |
| nh_break_alpha / nh_break_beta | 0.6 / 0.3 | 判定 1(水面上昇速度)の閾値 | **文献値** SWASH の既定[^smit13] |
| nh_break_fr | 0.6 | 判定 2(フルード数)の閾値 | **経験値** |
| nh_break_visc | 0(目安 1.44) | 砕波域の渦粘性係数 $`\delta_b^2`$(`f_nh_breaking = 1` のときだけ働く) | **文献値** $`\delta_b = 1.2`$ → 1.44[^kennedy00]。[test/nhbreak](../../test/nhbreak/README.md) の記録の計算で $`R/H`$ = 0.46(実験則 0.42。§6) |
| f_nh_slope | 0 | 底面勾配項(Version 2) | **検証ケース** [test/nhshelf](../../test/nhshelf/README.md) で Version 1 との差が先頭の山で約 6%。反復が約 2 倍になるため既定は無効(§7) |
| f_nh_bottom | 0 | 動く底面の加速度項 | **検証ケース** [test/nhbottom](../../test/nhbottom/README.md) で先頭波高が厳密解より +4.8%(なしでは +17%)。底面が動かなければ効かないため既定は無効(§7) |
| f_nh_advection | 0 | 鉛直加速度の移流項 | **検証ケース** [test/nhcurrent](../../test/nhcurrent/README.md) で、測った波数が流れに乗った座標の式に順流 −0.06%、逆流 −1.1%(なしでは +1.2%、−5.9%)。[test/nhsolitary](../../test/nhsolitary/README.md) の $`a/H = 0.28`$ の孤立波の速さが $`\sqrt{g(H+a)}`$ より 0.15〜0.42% 遅いだけになる(なしでは 0.9〜1.2%)。振幅の大きい波の時間刻みによる成長が 1.2〜1.5 倍になり、順流の波数が厳密な分散関係から離れるため既定は無効(§7) |
| nh_adv_gmax | 0.5 | 移流項が作る鉛直加速度の上限(重力加速度の倍数) | **数値設定** 孤立波の中の値($`a/h_0 = 0.75`$ で 0.10)の 5 倍で波には働かず、初期水位の段差と壁の角に出る格子の幅のスパイクを抑える値。[examples/tsunami_meander](../../examples/tsunami_meander/README.md) の直線水路で、0.25・0.5・1・上限なしの第 1 波の差が 0.06 以内(§7) |

**検証ケース**(README に図表と派生ケースの一覧):

| ケース | 内容 | 要点 |
|---|---|---|
| [nhwave](../../test/nhwave/README.md) / [nhwave_nh](../../test/nhwave_nh/README.md) | 閉水槽の定在波 | 静水圧の数値分散 < 1%。非静水圧の周期が理論に 0.12% 以内(中央の行。$`kH`$ = 0.25〜2) |
| [nhsolitary](../../test/nhsolitary/README.md) | 孤立波の伝播 | 60 s で波形 RMS 3.3%。速さは 1 層モデルの孤立波の式(§2)に +0.08%($`a/H`$ = 0.28 では −0.12% で、$`\sqrt{g(H+a)}`$ より 1.2% 遅い。`f_nh_advection = 1` では 0.42% 遅いだけになり、時間刻みによる波頂の成長は 1.2〜1.5 倍。`f_time_center = 1` では、時間刻みによる成長がなくなる)。静水圧は段波化 |
| [nhbore](../../test/nhbore/README.md) | 段差から分裂する undular bore | 先頭波が単調に育ち、KdV の漸近値 $`2a`$[^gurevich74](完全非線形理論[^el06]では $`2.01a`$)を越える($`a/H`$ = 0.1 で 90 s に $`2.03a`$、0.2 で $`2.57a`$)。育ち続ける分は時間刻みによる成長で、0.2 の時間刻み半分・4 分の 1 では $`2.28a`$・$`2.17a`$、時間刻み 0 への外挿で $`2.09a`$(`f_nh_advection = 1` では $`2.68a`$・$`2.15a`$・$`2.00a`$、外挿で $`1.91a`$)。`f_time_center = 1` では育ち続けず、最大 $`2.04a`$(時間刻み半分で $`2.06a`$。`f_nh_advection = 1` も入れると $`1.87a`$)。速さは漸近値より 1.2% 遅い |
| [nhshelf](../../test/nhshelf/README.md) | 棚に乗り上げる孤立波 | 棚の上で 3 つの山に分裂(KdV の予測も 3)。エッジ水深が両側平均(`f_hcap_upwind = 0`)で先頭の山は 0.204 m まで育つ(KdV は 0.172 m)。1・2 では減衰する。静水圧は段波 1 山 |
| [nhcurrent](../../test/nhcurrent/README.md) | 一様流上の線形波 | 測った波数が §2 のスキームの分散関係に順流 −0.1%、逆流 −0.7% で合う(流れに乗った座標の式からは +1.2%、−5.9%)。時間刻みによる振幅の変化が線形解析に 2% 以内で合う。`f_nh_advection = 1` の構成は、流れに乗った座標の式に −0.06%、−1.1%。`f_time_center = 1` の構成は、40 m での振幅の倍率が時間刻みを半分にしても 0.1% 以内で変わらない |
| [nhbreak](../../test/nhbreak/README.md) | 砕波性孤立波の遡上 | §6 の表 |
| [nhbottom](../../test/nhbottom/README.md) | 規定隆起と海底地滑り | 先頭波高が厳密解より +4.8%(モデルの線形理論に 0.9%)。地滑りの近地波形で加速度項の効果が大きい |
| [nest_identity](../../test/nest_identity/README.md) | ネストの親子一致 | 非静水圧の子(帯 = 親の $`\phi`$ の既知セル。`nest_nh = 1`)の内部が親と 1e-10 以内で一致 |
| [wallpond](../../test/wallpond/README.md) | 壁の向こうの池 | 短い波の構成 `nh` で、河道の堤防・海岸堤防の向こうに池があってもなくても帯の水位が一致し、池の水位が動かない(射影が壁の辺に流量を足さない) |

**参考になる例題**(非静水圧補正を実地形・理想地形で使う設定例):

- [examples/landslide_tsunami](../../examples/landslide_tsunami/README.md) — 斜面崩壊(A)と海底地滑り(C)に
  `f_nh_slope = 1`、さらに `f_nh_bottom = 1` を重ねた param_*_nh0 / param_*_nh。
  静水圧との近地波形の比較と計算時間の目安。
- [examples/tsunami_fault](../../examples/tsunami_fault/README.md) — 断層津波(規定底面運動)に非静水圧+
  加速度項を重ねた param_nh.txt。水深 2000 m・幅 15〜30 km の隆起と沈降($`kH`$ ≈ 0.4〜0.8)
  でも伝播中の分散で先頭波高が 13〜24% 下がり、加速度項の寄与は震源直上で
  −2% と小さい。
- [examples/nest_reflect](../../examples/nest_reflect/README.md) — 非静水圧の親子格子で、帯を親の $`\phi`$ の
  既知セルにする既定(`nest_nh = 1`)と静水圧にする場合の界面の違い。
- [examples/tsunami_meander](../../examples/tsunami_meander/README.md) — 蛇行水路を進む段波の水理実験
  (小林ら 2019・2021)を静水圧と非静水圧で計算し、岸沿いの波高を計測と比べる。波状段波の第 1 波が計測より
  高く、遅く計算されることと、砕波スイッチが段波では掛かったまま外れず、静水圧の段波になることを確かめる。
  `make adv` は `f_nh_advection = 1` の構成で、直線水路の 8 m の第 1 波が段差の 2.42 倍から 1.95 倍になる
  (計測は 1.31 倍)。

## 9. 結果が変わった変更(以前の版と比べるとき)

同じ入力でも、次の日付より前の版では結果が違います。以前に回した結果と比べるときの手がかりに、非静水圧補正の
結果を変えた変更を挙げます(新しい順)。

| 日付 | 変わったこと | 結果への影響 | 開発記録 |
|---|---|---|---|
| 2026-12-19 | 活性集合の縁の幅 `nh_margin` と砕波の縁の幅 `nh_break_margin` に負の値を与えた設定を、起動時に止めるようにした(`nh_break_margin` は型 2(フルード数)だけが止めていた) | 負の値を与えた計算は、以前は自動の縁で回っていたが、止まる。0(自動)を与えれば以前と同じ結果になる | §185.2 |
| 2026-12-19 | 非静水圧補正の射影が、海岸堤防(`seawall0`・`fn_seawall`)の壁の辺にも流量を足していた不具合を直した(河道の堤防の辺は補正していなかった) | 非静水圧補正と海岸堤防を併せて使う計算で、補正が閉じた壁を越えて海側と陸側の間で水を動かしていた(検証ケース [wallpond](../../test/wallpond/README.md) の構成 `nh_swet` では、30 秒で池の水位が 3 mm 動き、帯の水位が池のない計算から 13 mm ずれた)。その計算は回し直す。海岸堤防を使わない計算は変わらない | §185.1 |
| 2026-12-04 | 底面勾配項(`f_nh_slope = 1`)を使う計算を OpenMP の複数スレッドで回すと、流速の補正に別のセル・別の方向の係数が混ざることがあった不具合を直した(並列ループの作業変数を private に指定していなかった) | その計算を 2 スレッド以上で回した結果は、実行ごとに変わっていた(例題 [landslide_tsunami](../../examples/landslide_tsunami/README.md) の非静水圧の構成では、出力のほとんどのファイルが変わり、水中の底層の停止・移動中の体積が 5 % 動いた)。回し直す。1 スレッドの計算と `f_nh_slope = 0`(既定)の計算は変わらない | §164 |

開発記録の § は docs/developer.md の節です。

## 10. 参考にした他モデルと文献

本機能の概念に新規性は主張していません。設計は既存の 1 層非静水圧
モデルと局所適応の先行研究の実用路線に乗せたもので、ENCflow 固有なのは
8 方向 ENC 格子・運動量保存形移流[^sd03]・適応的ルンゲクッタとの組合せ、分散性に
基づく検出量 $`\chi`$ と減衰距離から決めた縁幅、決定的総和による
ソルバ(スレッド数・ランク数によらずビット再現)、無効時ゼロ追加の
組込み方です。

| モデル・研究 | 本実装が参考にした点 | 違い |
|---|---|---|
| **SWASH**[^sz03][^zijlema11] | 線形圧力分布(Keller-box)の 1 層近似と分散関係 $`\omega^2 = gHk^2/(1 + (kH)^2/4)`$。砕波を局所的に静水圧へ切り替える考え方と判定 1 の閾値 $`\alpha`$ = 0.6、$`\beta`$ = 0.3[^smit13] | SWASH は多層・半陰解法。ENCflow は 1 層のみ、陽的な静水圧予測子、8 方向格子。砕波判定の既定は水面勾配 |
| **NEOWAVE**[^yamazaki09][^yamazaki11] | 1 層・スタガード格子・保存形移流+ステップ末尾の圧力補正という構成そのもの。砕波後を段波として扱う発想 | NEOWAVE はネスト格子で非静水圧領域を限る。ENCflow は活性集合で解く範囲をセル単位で限る(ネスティングとも併用できる) |
| 半陰的な静水圧予測子+非静水圧補正の分割[^casulli98][^casulli99] | 「静水圧ステップをそのまま予測子にし、圧力ポアソン型の補正で流速を射影する」fractional step の原型 | 3 次元・半陰解法向け。本実装は水深平均 1 層・陽解法の予測子 |
| **Firdaus & Behrens**[^firdaus26] | 局所適応の非静水圧拡張 = 「判定した領域だけで楕円型問題を解き、砕波は SWE へ切り替える」。§5 の活性集合の最も近い先行研究 | 判定量は水位比 $`\lvert\eta/d\rvert`$ と流速(閾値 0.001、1 要素の拡張)、離散化は RK-DG、鉛直は 2 次分布。ENCflow は分散比 $`\chi`$、Green 関数の減衰距離に基づく縁幅 |
| 2 次圧力分布[^jeschke17][^firdaus25] | Green–Naghdi 相当の分散関係との比較(§2) | **不採用**: $`kH`$ = 1〜2 で劣り、射影法で時間微分の扱いが曖昧になる |
| **GeoClaw-Bouss**[^berger24] | 分散項を解く領域を限る発想 | AMR の細分化パッチ単位。ENCflow は格子を細かくせず、解く範囲をセル単位で限る(活性集合) |
| hybrid Boussinesq/NSWE[^tonelli09][^tissier12][^kazolea18]、**FUNWAVE-TVD**[^shi12] | 砕波域で分散項を切って浅水方程式の段波に散逸させる機構(§6)。切替の安定性・格子依存が難点という知見 | — |
| 砕波の渦粘性[^kennedy00][^zelt91] | $`\nu = B\,\delta_b^2\,h\,\partial\eta/\partial t`$ と定数 $`\delta_b = 1.2`$(§6) | 進行波の運動学で $`\partial\eta/\partial t`$ を $`\lvert\nabla\eta\rvert`$ に置き換え、状態を持たない形 |
| 双曲型緩和[^escalante19][^munoz26] | 楕円型解を避ける代替案として検討 | **不採用**: 人工圧力波速で dt が 3〜10 分の 1 になり、統合モデルでは全プロセスがその dt を払う |

書誌のうち 16 件は設計文書 docs/nonhydrostatic_plan.md §13 の一覧に基づき、残りの 11 件(Casulli の 2 件、
Kennedy ら、Zelt、Kajiura、Hammack、Synolakis、Gurevich と Pitaevskii、El ら、Serre、Green と Naghdi)は、解説と
検証ケースの記述のために足したものです(原典との照合は利用時に行ってください)。

[^sz03]: Stelling, G. S. and Zijlema, M. (2003): An accurate and efficient finite-difference algorithm for non-hydrostatic free-surface flow with application to wave propagation. *Int. J. Numer. Meth. Fluids*, 43, 1–23.
[^zijlema11]: Zijlema, M., Stelling, G. and Smit, P. (2011): SWASH: An operational public domain code for simulating wave fields and rapidly varied flows in coastal waters. *Coastal Eng.*, 58, 992–1012.
[^smit13]: Smit, P., Zijlema, M. and Stelling, G. (2013): Depth-induced wave breaking in a non-hydrostatic, near-shore wave model. *Coastal Eng.*, 76, 1–16.
[^yamazaki09]: Yamazaki, Y., Kowalik, Z. and Cheung, K. F. (2009): Depth-integrated, non-hydrostatic model for wave breaking and run-up. *Int. J. Numer. Meth. Fluids*, 61, 473–497.
[^yamazaki11]: Yamazaki, Y., Cheung, K. F. and Kowalik, Z. (2011): Depth-integrated, non-hydrostatic model with grid nesting for tsunami generation, propagation, and run-up. *Int. J. Numer. Meth. Fluids*, 67, 2081–2107.
[^casulli98]: Casulli, V. and Stelling, G. S. (1998): Numerical simulation of 3D quasi-hydrostatic, free-surface flows. *J. Hydraul. Eng.*, 124, 678–686.
[^casulli99]: Casulli, V. (1999): A semi-implicit finite difference method for non-hydrostatic, free-surface flows. *Int. J. Numer. Meth. Fluids*, 30, 425–440.
[^firdaus26]: Firdaus, K. and Behrens, J. (2026): Locally adaptive non-hydrostatic shallow water extension for moving bottom-generated waves. *Int. J. Numer. Meth. Fluids*, doi:10.1002/fld.70021. 同: Two-dimensional locally adaptive non-hydrostatic extension of shallow water equations. arXiv:2606.27562.
[^firdaus25]: Firdaus, K. et al. (2025): Non-hydrostatic model for simulating moving bottom-generated waves: a shallow water extension with quadratic vertical pressure profile. *Int. J. Numer. Meth. Fluids*, doi:10.1002/fld.5393.
[^jeschke17]: Jeschke, A., Pedersen, G. K., Vater, S. and Behrens, J. (2017): Depth-averaged non-hydrostatic extension for shallow water equations with quadratic vertical pressure profile: equivalence to Boussinesq-type equations. *Int. J. Numer. Meth. Fluids*, 84, 569–583.
[^berger24]: Berger, M. J. and LeVeque, R. J. (2024): Implicit adaptive mesh refinement for dispersive tsunami propagation. *SIAM J. Sci. Comput.*, 46, B554–B578.
[^tonelli09]: Tonelli, M. and Petti, M. (2009): Hybrid finite volume – finite difference scheme for 2DH improved Boussinesq equations. *Coastal Eng.*, 56, 609–620.
[^tissier12]: Tissier, M., Bonneton, P., Marche, F., Chazel, F. and Lannes, D. (2012): A new approach to handle wave breaking in fully non-linear Boussinesq models. *Coastal Eng.*, 67, 54–66.
[^kazolea18]: Kazolea, M. and Ricchiuto, M. (2018): On wave breaking for Boussinesq-type models. *Ocean Modelling*, 123, 16–39.
[^shi12]: Shi, F., Kirby, J. T., Harris, J. C., Geiman, J. D. and Grilli, S. T. (2012): A high-order adaptive time-stepping TVD solver for Boussinesq modeling of breaking waves and coastal inundation. *Ocean Modelling*, 43–44, 36–51.
[^kennedy00]: Kennedy, A. B., Chen, Q., Kirby, J. T. and Dalrymple, R. A. (2000): Boussinesq modeling of wave transformation, breaking, and runup. I: 1D. *J. Waterw. Port Coast. Ocean Eng.*, 126, 39–47.
[^zelt91]: Zelt, J. A. (1991): The run-up of nonbreaking and breaking solitary waves. *Coastal Eng.*, 15, 205–246.
[^escalante19]: Escalante, C., Dumbser, M. and Castro, M. J. (2019): An efficient hyperbolic relaxation system for dispersive non-hydrostatic water waves and its solution with high order discontinuous Galerkin schemes. *J. Comput. Phys.*, 394, 385–416.
[^munoz26]: Muñoz-Moncayo, C. and Ketcheson, D. I. (2026): Adaptive, efficient, and scalable water wave modeling with dispersive hyperbolic systems. arXiv:2606.12162.
[^kajiura63]: Kajiura, K. (1963): The leading wave of a tsunami. *Bull. Earthq. Res. Inst.*, 41, 535–571.
[^hammack73]: Hammack, J. L. (1973): A note on tsunamis: their generation and propagation in an ocean of uniform depth. *J. Fluid Mech.*, 60, 769–799.
[^synolakis87]: Synolakis, C. E. (1987): The runup of solitary waves. *J. Fluid Mech.*, 185, 523–545.
[^gurevich74]: Gurevich, A. V. and Pitaevskii, L. P. (1974): Nonstationary structure of a collisionless shock wave. *Sov. Phys. JETP*, 38, 291–297.
[^el06]: El, G. A., Grimshaw, R. H. J. and Smyth, N. F. (2006): Unsteady undular bores in fully nonlinear shallow-water theory. *Phys. Fluids*, 18, 027104.
[^serre53]: Serre, F. (1953): Contribution à l'étude des écoulements permanents et variables dans les canaux. *La Houille Blanche*, (3), 374–388; (6), 830–872.(1 層の完全非線形・弱分散の式と、その孤立波)
[^gn76]: Green, A. E. and Naghdi, P. M. (1976): A derivation of equations for wave propagation in water of variable depth. *J. Fluid Mech.*, 78, 237–246.
[^sd03]: Stelling, G. S. and Duinmeijer, S. P. A. (2003): A staggered conservative scheme for every Froude number in rapidly varied shallow water flows. *Int. J. Numer. Meth. Fluids*, 43, 1329–1354.(運動量保存形移流。[移流項のスキーム](advection.md))
