# test/sublattice — 斜め副格子(市松)モードが移流項で減る速さを無摩擦の閉じた水槽でスキームごとに測る

[English](en/README.md)

ENC 格子の斜めのリンクは $`i + j`$ の偶奇が同じセルどうしだけを結ぶので、偶数と奇数のセルで逆回りの渦
(斜め副格子モード)は水位を変えず、圧力項が働きません。このケースは、無摩擦の閉じた水槽に 1 セル渦とその
副格子モードを置き、移流項([移流項のスキーム](../../docs/users_guide/advection.md))がモードを減らす速さと、
滑らかな渦を保つことを、スキームごとに測ります。合否は滑らかな渦が 1 時間後に半分以上残ることで判定し、
モードの減り方は記録として表示します(reference とは比べません)。

既定のスキーム 3 では、背景の渦に重ねた副格子モード(mixed)が最初の 5 分で初期の 0.033 倍に減り
(e-folding 時間 88 s)、滑らかな渦は 1 時間後に 0.980(smooth)と 0.915(mixed の背景)が残ります。背景の
流れのない副格子モード(alternating)は減りが遅く、1 時間後に 0.027 倍が残ります。

## 構成

![配置図: 水槽と渦、副格子モード、中央の列の初期流速](figs/setup.webp)

**図 1** 配置。(a) 平面。1 km 四方の水槽の四周は壁で、線は初期の渦の流れ関数 ψ の等値線(時計回り)。
(b) 北の壁ぎわの 4 × 4 セルの副格子モード(alternating)。斜めのリンク(細線)は同じ偶奇のセル(同じ色)だけを
結び、軸のリンク(太い灰線)は偶奇の違うセルを結ぶ。隣り合うセルの流速が逆向きなので、軸のエッジの流速
(両側のセルの平均)は 0 になる。(c) 中央の列(x = 495 m)の初期の u。3 つの構成は、渦に掛ける係数
$`a_\mathrm{sm} + a_\mathrm{alt}(-1)^{i+j}`$ だけが違う。

| 項目 | 値 |
|---|---|
| 領域・格子 | 1 km × 1 km、Δx = Δy = 10 m(100 × 100 セル) |
| 地形・粗度 | 平坦(z = 0)、Manning の粗度 n = 0(無摩擦) |
| 境界 | 四周は既定の不透過の壁 |
| 初期 | 静水深 h0 = 5 m に 1 セル渦(`f_user_routine = "gyre_*"`)。最大流速 V0 = 0.2 m/s |
| 移流項 | `f_advection_scheme = 3`(既定。運動量保存形 + MUSCL)。ほかの移流の項目も既定 |
| 時間 | dt = 0.5 s(Cn = √(g h0) dt/Δx = 0.35)、1 時間 |
| 出力 | u・v の分布を 5 分ごと(`f_out_u = 1`・`f_out_v = 1`) |

| 構成 | 初期の係数 (a_sm, a_alt) | 判定 |
|---|---|---|
| `param.txt`(alternating) | (0, 1): 副格子モードだけ(`gyre_alternating`) | なし(減り方を表示) |
| `param_smooth.txt`(smooth) | (1, 0): 偶奇で分けない渦(`gyre_smooth`)。対照 | 滑らかな渦の残り |
| `param_mixed.txt`(mixed) | (1, 0.5): 滑らかな渦に副格子モードを重ねる(`gyre_mixed`)。背景の流れのある実際の計算の状況 | 背景の渦の残り(モードの減り方は表示) |
| `param_s1.txt` など 6 つ | 上の 3 つをスキーム 1・2(`f_advection_scheme = 1, 2`)で。`./Run.sh -s` で回す | 表示だけ |

## 理論

**初期の渦。** x を西の壁から東向き、y を北の壁から南向きに測ります(v は南向きが正)。

```math
\psi = A\sin\frac{\pi x}{L}\,\sin\frac{\pi y}{L},
\qquad
u_p = \frac{\partial\psi}{\partial y},\quad v_p = -\frac{\partial\psi}{\partial x},
\qquad
A = \frac{V_0 L}{\pi}
```

セル (i, j) の初期流速は、この $`(u_p, v_p)`$ をセル中心で評価し、係数 $`a_\mathrm{sm} + a_\mathrm{alt}(-1)^{i+j}`$ を
掛けたものです(`src/user_initial.f90` の `gyre`)。壁で法線流速が 0 で、発散も 0 です。

**滑らかな渦は保たれるはず。** ψ はラプラシアンの固有関数($`\nabla^2\psi = -2(\pi/L)^2\psi`$)で、渦度が流れ関数の
関数になるので、非粘性の 2 次元流(水面を平らとみなす近似)の定常解です。フルード数は $`V_0/\sqrt{g h_0}`$ = 0.03 で、
水面の変化は小さい。無摩擦なので運動エネルギーは保存されるはずで、減った分は移流項の数値散逸です。

**副格子モード。** ENC 格子[^tada26]の軸のエッジの初期流速は両側のセルの平均で、偶奇の違う 2 つのセルの平均なので、
副格子モードの分は 0 です。モードは斜めのエッジ(同じ偶奇の 2 つのセル)だけに載ります。水の出入りがない(発散 0)
ので水位が変わらず、圧力項が働きません。摩擦もないので、このモードを減らせるのは移流項だけです。

**書き出す振幅。** 出力のセル流速は、8 本のエッジの法線流速を通過幅で重み付けした平均で、斜めのエッジの重みの和は
$`p_d`$ です([ENC 格子](../../docs/users_guide/encgrid.md) §4)。副格子モードは斜めのエッジにしか載らないので、
書き出す振幅は計算が始まると $`p_d`$ = 0.586 倍になります(t = 0 の出力は与えた初期値そのもの)。

**スキーム 2・3 の減衰。** 運動量保存形(スキーム 2・3)[^sd03]の斜めのエッジの検査体積では、側方面の流入側の
風上値を、面の前後にある反対偶奇の平行リンク 2 本の平均にします(advection.md §4.2)。副格子モードではその値が
エッジ自身の流速 $`u_e`$ と逆符号の $`-u_e`$ になるので、側方面を横切って入る流れが運ぶ運動量の差が、移流項として
モードを減らします。側方面を横切る流れは、mixed では主に背景の渦の流れ、alternating ではモード自身の流れです。
スキーム 3 の MUSCL[^vanleer79]は流向面だけに使い、側方面はスキーム 2 と同じ 1 次風上です
([斜めエッジの流束による数値拡散](../../docs/users_guide/diagonal_diffusion.md) §1)。`f_advection_lateral = 2`
(既定)は、この辺と向かい合って流れる平行リンクを下げません。下げると、背景の流れのない副格子モードの減衰が
なくなります(developer.md §113.9)。

**スキーム 1。** セル中心の勾配を 8 近傍の差分でとる非保存形で、偶奇の違うセルを混ぜるので、このモードへの効き方が
違います(advection.md §3)。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`\psi`$, $`A`$ | 流れ関数、その振幅 $`V_0 L/\pi`$ | m²/s |
| $`u`$, $`v`$ | 東向き・南向きの流速 | m/s |
| $`u_p`$, $`v_p`$ | 初期の渦の形 | m/s |
| $`V_0`$ | 渦の最大流速(0.2) | m/s |
| $`L`$ | 水槽の一辺(1000) | m |
| $`a_\mathrm{sm}`$, $`a_\mathrm{alt}`$ | 初期の係数、出力を射影した振幅 | − |
| $`p_d`$ | 斜めの配分率 `p_diagratio`(既定 2/(2+√2)) | − |
| $`u_e`$ | 斜めのエッジの流速(モードの分) | m/s |
| $`\tau`$ | e-folding 時間 | s |

## 判定

`./Run.sh` は、ビルドの種類の確認(`../Scripts/Check_mode.sh serial`)の後、`param.txt`・`param_smooth.txt`・
`param_mixed.txt` を回し、`Check_sublattice.py` で各結果の u・v の分布を初期の渦の形に射影します。reference とは
比べません。

**射影した振幅。** 各出力時刻の u・v から、全セルの和で

```math
a_\mathrm{alt} = \frac{\sum s\,(u\,u_p + v\,v_p)}{\sum (u_p^2 + v_p^2)},
\qquad
a_\mathrm{sm} = \frac{\sum (u\,u_p + v\,v_p)}{\sum (u_p^2 + v_p^2)},
\qquad
s = (-1)^{i+j}
```

を求め、運動エネルギーの比 $`\sum(u^2 + v^2)/\sum(u_0^2 + v_0^2)`$ とともに表にします。

**判定。** smooth の滑らかな渦と、mixed の背景の渦が、1 時間後に初期の半分を超えて残ることです。両方を満たせば合格
(PASS)です。

```math
\frac{a_\mathrm{sm}(3600\ \mathrm{s})}{a_\mathrm{sm}(0)} > 0.5
```

**表示するだけの値。** alternating と mixed の $`a_\mathrm{alt}(3600\ \mathrm{s})/a_\mathrm{alt}(0)`$ と e-folding 時間 τ。
τ は、$`a_\mathrm{alt}`$ が初期の 5 % を超える出力時刻が 3 つ以上あれば、その $`\ln a_\mathrm{alt}`$ を時間に最小二乗で
当てはめた直線の傾きから(τ = −1/傾き)、なければ最初の区間から $`\tau = -\Delta t/\ln(a_1/a_0)`$(Δt = 300 s)で
求めます。`Run.sh` は `--require-decay` を渡さないので、τ は判定に入りません。`./Run.sh -s` のスキーム 1・2 の結果も
表示だけで、終了コードに入りません。

**MPI。** `./Run.sh` は最後に `result_mixed/Log.txt` の控えを `result_serial/` に置きます。`./Run_MPI.sh N` は
`param_mixed.txt` を N ランクで回し、mixed の判定に加えて、`Log.txt` が控えとバイト一致すること(cmp)を求めます。

## 結果

![結果: 副格子モードの振幅、滑らかな渦の振幅、運動エネルギー](figs/result.webp)

**図 2** (a) alternating の副格子モードの振幅(初期比、対数)。点線は、書き出す振幅のうち斜めのエッジの分 $`p_d`$。
(b) mixed の副格子モード。初期比 2e-5 より下は出力の丸め(u・v は小数 4 桁)に埋もれるので描かない。(c) 滑らかな
渦の振幅(判定)。実線は smooth、破線は mixed の背景の渦、灰色は判定の範囲(> 0.5)。(d) smooth の運動エネルギー。
凡例の τ は判定の式の値。スキーム 1・2 は `./Run.sh -s` の結果。

| 構成・量 | スキーム 3(既定) | スキーム 2 | スキーム 1 |
|---|---:|---:|---:|
| alternating: $`a_\mathrm{alt}`$ の初期比(5 分 / 60 分) | 0.178 / 0.027 | 0.178 / 0.028 | 0.402 / 0.097 |
| alternating: τ | 1,116 s | 1,127 s | 1,941 s |
| mixed: $`a_\mathrm{alt}`$ の初期比(5 分) | 0.033 | 0.032 | 0.284 |
| mixed: τ | 88 s | 87 s | 363 s |
| mixed: 背景の渦 $`a_\mathrm{sm}`$ の初期比(5 分 / 60 分) | 0.936 / 0.915 | 0.935 / 0.910 | 0.944 / 0.920 |
| smooth: $`a_\mathrm{sm}`$ の初期比(60 分) | 0.980 | 0.974 | 0.985 |
| smooth: 運動エネルギーの比(60 分) | 0.961 | 0.950 | 1.019 |

- 判定: smooth は 0.980、mixed の背景の渦は 0.915 で、どちらも 0.5 を大きく超えて合格です(スキーム 1・2 も超える)。
- mixed(スキーム 3): 副格子モードは最初の 5 分で初期の 0.033 倍になります。τ = 88 s はこの 1 区間から求めた値で、
  書き出す振幅の $`p_d`$ 倍を含みます(それを除くと、5 分の減り方は τ ≈ 104 s にあたる)。
- その後の減り方は遅くなり(5〜25 分の各区間の τ は 183〜211 s)、30 分で出力の丸めに届きます。
- mixed の背景の渦は、副格子モードが減る最初の 5 分に 6.4 % 減り(0.936。smooth は 0.998)、その後は smooth と
  ほぼ同じ速さで減ります(5〜60 分に 0.978 倍、smooth は 0.982 倍)。モードが消えるとき、背景の流れの一部も道連れに
  なります。
- alternating: 背景の流れがないと減りが遅く、5 分で 0.178 倍($`p_d`$ 倍を含む)、60 分で 0.027 倍が残ります。
  5〜60 分の各区間の τ は 1,619〜1,919 s で、判定の式の τ = 1,116 s は t = 0 の値を当てはめに含むので短めに出ます。
  流れの止まった所の副格子モードは、移流項だけでは数十分残ります。
- スキーム 2 は、副格子モードの減り方がスキーム 3 とほぼ同じです。滑らかな渦はスキーム 3 の方がよく保ちます
  (60 分で 0.980 と 0.974、運動エネルギーは 0.961 と 0.950)。
- スキーム 1 は mixed の副格子モードの減りが 4 倍遅く(τ 363 s)、区間の τ は 457 s から 2,673 s へ伸び、60 分にも
  0.004 倍が残ります。smooth では $`a_\mathrm{sm}`$ が 0.985 に減る一方で、運動エネルギーが 1.019 倍に増えます。
  無摩擦・外力なしの閉じた水槽でエネルギーが増えるのは、物理に合わない結果です(スキーム 1 は旧版の再現用の
  非保存形。advection.md §3)。

## 限界

- 判定は滑らかな渦が半分以上残ることだけで、大きく壊れた場合しか検出しません。副格子モードの減る速さは表示する
  だけで、遅くなっても不合格になりません(`Run.sh` は `--require-decay` を渡さない)。
- 平坦・無摩擦・深い水(5 m)・遅い流れ(フルード数 0.03)の、1 つの格子幅(10 m)と 1 つの渦の大きさだけです。
  底面摩擦(実際の計算でモードを減らすもう一つの源)、乾湿の縁、壁や乾いたセルに面した片側の側方面
  (advection.md §4.2)は含みません。
- 出力が 5 分ごとなので、mixed の τ は最初の 1 区間から求めた値で、書き出す振幅の $`p_d`$ 倍を含みます。減り方は
  指数関数からずれ、1 つの τ では表せません。
- alternating は流れのない所の副格子モードです。実際の計算の市松模様がどこまで残るかは、背景の流れと摩擦で
  決まります。実例(examples の tsunami_town・timberyard)での確認は
  [斜めエッジの流束による数値拡散](../../docs/users_guide/diagonal_diffusion.md) §4.4 にあり、このケースでは
  確かめません。
- スキーム 1・2 の結果は `./Run.sh -s` のときだけで、MPI の確認は mixed だけです。

## 実行

ケース直下(`test/sublattice`)で回します。

```
make
./Run.sh            # 逐次。3 つの構成を回して判定する(約 7 分)
./Run.sh -s         # スキーム 1・2 の 6 つの構成も回して表示する
./Run_MPI.sh 2      # MPI(N ランク、既定 2)。param_mixed.txt を回し、判定と result_serial/ とのバイト一致
python3 Fig.py      # 図 1・図 2 を figs/ に描く(python3 Fig.py en で英語版を en/figs/ に)
```

| ファイル | 内容 |
|---|---|
| `param.txt`・`param_smooth.txt`・`param_mixed.txt` | alternating・smooth・mixed(スキーム 3) |
| `param_s1.txt`・`param_smooth_s1.txt`・`param_mixed_s1.txt`、`*_s2.txt` | スキーム 1・2 の同じ 3 つの構成(`./Run.sh -s`) |
| `Check_sublattice.py` | 射影した振幅と運動エネルギーの表、e-folding 時間、判定(引数: 結果のディレクトリと alternating・smooth・mixed) |
| `Run.sh`・`Run_MPI.sh` | 実行と判定 |
| `Fig.py` | 図 1・図 2 |
| `result/`・`result_smooth/`・`result_mixed/` | 結果(u・v・H の分布、`Log.txt`)。`-s` で `result_s1/` などが増える |
| `result_serial/` | `Run.sh` が置く `result_mixed/Log.txt` の控え(`Run_MPI.sh` が比べる) |

## 関連文書

- [斜めエッジの流束による数値拡散](../../docs/users_guide/diagonal_diffusion.md) §4.4 — 副格子モードのしくみと、実際の
  計算での影響
- [移流項のスキーム](../../docs/users_guide/advection.md) §3・§4.2 — スキーム 1 と、運動量保存形の検査体積と側方面
- [ENC 格子](../../docs/users_guide/encgrid.md) §4 — セル流速の再構成
- [advection_design.md](../../docs/advection_design.md) §6 — 側方面の幾何と、このケースでの計測
- developer.md §68.36(副格子モードと計測)、§68.37・§68.39(片側の側方面)、§113.9・§114(移流の 4 つの値と、向かい合う
  平行リンク)
- [test/dambreak](../dambreak/README.md) — Stoker の段波(側方面の扱いが滑らかな場の主要項を変えないことの確認)

## 参考文献

[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052.(ENC 格子の原論文: 八近傍連結コロケート格子と通過幅の配分)
[^sd03]: Stelling, G. S. and Duinmeijer, S. P. A. (2003): A staggered conservative scheme for every Froude number in rapidly varied shallow water flows. *Int. J. Numer. Meth. Fluids*, 43, 1329–1354.(運動量保存形移流。SWASH・D-Flow FM・3Di が採用)
[^vanleer79]: van Leer, B. (1979): Towards the ultimate conservative difference scheme V. A second-order sequel to Godunov's method. *J. Comput. Phys.*, 32, 101–136.(MUSCL と限定器)
