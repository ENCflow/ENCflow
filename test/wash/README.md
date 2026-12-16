# test/wash — 雨滴侵食と面状侵食(f_wash)の疎通と保存則

[English](en/README.md)

斜面浸食(`&list_geomorph` の `f_wash = 1`)の検定です。一様な雨を降らせた閉領域で水の山を崩し、雨滴侵食と面状侵食で
剥がれた土砂が浮遊砂(`f_suspend`)として運ばれるときに、固体の総量が保たれること、河床と土層が同じ量だけ動くこと、
侵食が働くことを確かめます。式は[土砂輸送の解説](../../docs/users_guide/sediment.md) §5 にあります。

固体の総量の残差は 0(浮動小数点で厳密)、共動更新の差は 2.2e-14 m です。流れのない遠方の浮遊砂は、雨滴侵食と沈降の
陽的な再帰式に機械精度で一致します(判定には入れていない比較)。

## 構成

![配置図: 平面・中央行の断面・セルの土砂のやり取り](figs/setup.webp)

**図 1** 配置。(a) 平面。四周が壁の閉領域で、静水の中央に水の山を置き、全域に一様な雨を降らせます。(b) 中央行の断面。
水深 0.5 m の静水に、高さ 1 m・半径 15 m のコサイン形の水の山を重ねます。(c) 1 つのセルの土砂のやり取り。雨滴侵食
$`E_r`$ と面状侵食 $`E_f`$ が河床から剥がした土砂を水柱の $`h_s`$ に入れ、浮遊砂の巻き上げ $`E_s`$ と沈降 $`D`$ が
河床と $`h_s`$ をやり取りします。

| 項目 | 値 |
|---|---|
| 領域・格子 | 101 m × 101 m(101 × 101 セル、Δx = 1 m)、平坦(z₀ = 0)、四周が壁 |
| 初期 | 静水 0.5 m + 水の山(`wave_hump`。中心で +1 m、半径 15 m) |
| 雨 | 50 mm/h、全域で一様、t = 0 から |
| 粗度 n | 0.03 |
| 土層 | 可動層 sd₀ = 10 m、空隙率 λ = 0.4 |
| 斜面浸食 | `wash_kr = 0.01`(雨滴)、`wash_kf = 1e-5 m/s`(面状)、`wash_tausc = 0.05`(既定) |
| 浮遊砂 | 平衡濃度式 1(`susp_esa = 1e-4`、τ*c = 0.05)、d = 0.2 mm、β = 1、$`w_f`$ は Rubey 式(0.02528 m/s) |
| morfac | 1(毎ステップ更新) |
| 計算時間 | dt = 0.1 s、8 s。最後の状態で判定 |

流れと浮遊砂の設定は [test/suspend](../suspend/README.md) の構成 1 と同じで、違いは雨と `f_wash` です。

## 理論

**剥離の速さ。** 湿ったセル($`h > d_d`$)のうち河道の外で、雨滴侵食と面状侵食が河床から土砂を剥がします。

```math
E = k_r\,P + k_f\,\max\!\left(\frac{\tau_*}{\tau_{*c}} - 1,\ 0\right)
```

$`E`$ は固体の体積で測った剥離の速さ(m/s)、$`P`$ は地表に届く降雨強度、$`k_r`$(`wash_kr`)は雨量あたりの
剥離体積、$`k_f`$(`wash_kf`)は超過せん断に線形な面状侵食の係数です。USLE 系の経験則を格子の物理量で書き直した
ENCflow の簡略化で、係数は校正を前提とする経験値です(既定はこのケースの値)。

**剥離した土砂の行き先。** 剥離分は水柱の浮遊砂に入り、河床と土層から同じ量を引きます。浮遊砂は
[test/suspend](../suspend/README.md) と同じ式で巻き上げ・沈降・移流します。

```math
\Delta h_s = E\,\Delta t_w + w_f\left(C_{eq} - \beta C\right)\Delta t_w,
\qquad
\Delta z = \Delta s_d = -\frac{\texttt{morfac}}{1-\lambda}\,\Delta h_s
```

`morfac = 1` では、どの項も固体を河床と水柱の間で移すだけなので、閉領域の固体の総量は変わりません。

```math
\sum h_s + (1-\lambda)\sum (z - z_0) = 0,
\qquad
(s_d - s_{d0}) - (z - z_0) = 0
```

**流れのない遠方。** 水の山の流れが届かない所(中心から約 34 m より外)では $`\tau_* = 0`$ で、面状侵食と巻き上げは働きません。
雨滴侵食と沈降だけが残り、浮遊砂は次の式に従います。

```math
\frac{dh_s}{dt} = k_r P - \frac{\beta\,w_f}{h}\,h_s
\quad\Longrightarrow\quad
h_s = k_r P\,\tau\left(1 - e^{-t/\tau}\right),
\qquad
\tau = \frac{h}{\beta\,w_f}
```

$`\tau`$ ≈ 19.8 s です。計算は 1 ステップに沈降(浮遊砂の交換)を先に、雨滴侵食の注入を後に足すので、陽的な再帰式
$`h_s^{n+1} = (1 - \beta w_f \Delta t/h^{n+1})\,h_s^n + k_r P\,\Delta t`$ が離散の解です($`h^{n+1}`$ はそのステップの
雨を足した水深)。沈降速度 $`w_f`$ は Rubey 式[^rubey33]です。

| 記号 | 意味 | 単位 |
|---|---|---|
| $`E`$ | 剥離の速さ(固体の体積) | m/s |
| $`P`$ | 地表に届く降雨強度(50 mm/h = 1.389e-5) | m/s |
| $`k_r`$, $`k_f`$ | 雨滴侵食の係数(0.01)と面状侵食の係数(1e-5) | —, m/s |
| $`\tau_*`$, $`\tau_{*c}`$ | 無次元掃流力と限界値(0.05) | — |
| $`h`$, $`h_s`$, $`C`$ | 水深、浮遊砂の柱状量、濃度 $`h_s/h`$ | m, m, — |
| $`w_f`$, $`\beta`$ | 沈降速度(0.02528)と底面濃度係数(1) | m/s, — |
| $`C_{eq}`$ | 浮遊砂の平衡濃度(式 1) | — |
| $`z`$, $`s_d`$ | 河床高と土層厚(初期値 $`z_0`$, $`s_{d0}`$) | m |
| $`\lambda`$ | 空隙率(0.4) | — |
| $`\tau`$ | 沈降の時定数 | s |

## 判定

`Run.sh` は 1 本を回し、`../suspend/Check_suspend.py save` で最後の状態(`save/state.dat`、倍精度)の全セルを
判定します。reference との比較はしません。不等式は [test/suspend](../suspend/README.md) の構成 1・2 と同じです。

```math
\text{(1)}\ \left|\sum h_s + (1-\lambda)\sum (z - z_0)\right| < 10^{-9}\ \mathrm{m\cdot cell},
\qquad
\text{(2)}\ \max\left|(s_d - s_{d0}) - (z - z_0)\right| < 10^{-10}\ \mathrm{m}
```

```math
\text{(3)}\ \max h_s > 10^{-7}\ \mathrm{m}
\quad\text{かつ}\quad
\max\left|z - z_0\right| > 10^{-6}\ \mathrm{m}
```

(3) は侵食が働かない空回りを捉えるための下限です。遠方の浮遊砂と解析解・再帰式の比較は `Fig.py` が描くだけで、
判定には入りません。

## 結果

![結果: 侵食深・浮遊砂・中心からの距離ごとの平均・判定の値](figs/wash.webp)

**図 2** 8 s 後。(a) 侵食深。(b) 浮遊砂 $`h_s`$。点線は初期の水の山の縁です。(c) 中心からの距離 $`r`$ ごとの平均
(対数)。点線は雨滴侵食だけの連続の解で、遠方の $`h_s`$ と、それを $`1-\lambda`$ で割った侵食深です。(d) 判定の値。
灰色が合格の範囲で、固体の総量の残差は 0 なので左端に置きます。

| 判定 | 計算値 | 許容 | 判定 |
|---|---:|---:|---|
| (1) 固体の総量 $`\lvert \sum h_s + (1-\lambda)\sum(z - z_0) \rvert`$ | 0.0 | < 1e-9 m・セル | 合格 |
| (2) 共動更新 $`\max \lvert (s_d - s_{d0}) - (z - z_0) \rvert`$ | 2.2e-14 m | < 1e-10 m | 合格 |
| (3) 活性 max $`h_s`$ | 2.42 mm | > 1e-7 m | 合格 |
| (3) 活性 max $`\lvert z - z_0 \rvert`$ | 5.59 mm | > 1e-6 m | 合格 |

- 侵食は水の山が崩れる流れの環に集まり、半径約 10 m で最も深くなります(最大 5.59 mm)。$`h_s`$ の極大は半径約 17 m
  で、削れた土砂が波とともに外へ運ばれています。
- 同じ流れの [test/suspend](../suspend/README.md) 構成 1(巻き上げだけ。最大 1.13 mm)の 4.9 倍の侵食です。
  面状侵食と巻き上げは同じ $`\tau_*/\tau_{*c} - 1`$ に比例し、係数の比から
  $`1 + k_f/(w_f\,\texttt{esa}) = 1 + 10^{-5}/(0.02528 \times 10^{-4})`$ = 4.96 倍になります(2 つのケースのログの
  比較。Run.sh に入れていない計算)。
- 遠方の $`h_s`$ は 9.1576e-7 m で、陽的な再帰式に比 − 1 = 2e-16 で一致します。連続の解 9.1386e-7 m より
  0.21 % 大きいのは、1 ステップの沈降の割合 $`\beta w_f \Delta t/h`$ ≈ 0.005 の陽的な時間の分割によります。
  遠方の侵食深 1.53e-3 mm は $`h_s/(1-\lambda)`$ です。
- 雨は全域の湿ったセルに働くので、$`h_s`$ の最小値も正です(中心の 5.3e-7 m)。

## 限界

- 地盤は平坦で、斜面の上の流れ(面状流)の侵食は確かめていません。面状侵食は、水の山の段波の速い流れで働かせています。
- 侵食深の値そのものは解析解と比べません。係数 `wash_kr`・`wash_kf` は経験値で、実流域での校正が前提です。
- 河道セル(`fn_rw`)は斜面浸食の対象外ですが、このケースに河道はなく、適用範囲の区別は確かめていません。
- 河道外では浮遊砂の巻き上げ $`E_s`$ と面状侵食 $`E_f`$ が概念的に重なります。両方を使うときは係数の校正で管理します
  ([土砂輸送の解説](../../docs/users_guide/sediment.md) §5)。
- 剥離深の横方向の拡散 `wet_lw` は [test/wetlw](../wetlw/README.md)、流水のない乾いた斜面の侵食は
  [test/splash](../splash/README.md) で確かめます。

## 実行

```
make
./Run.sh            # 実行 → 判定(逐次。1 スレッドで数秒)
./Run_MPI.sh 2      # MPI(N ランク。既定 2)。state.dat を逐次の結果とバイト比較する
python3 Fig.py      # 図 1・図 2 を figs/ に描く(英語版は python3 Fig.py en で en/figs/ に)
```

合否は `../suspend/Check_suspend.py` が判定します(reference との比較はしません)。`Run.sh` は `save/` を `save_serial/`
に複製し、`Fig.py` は `save_serial/` を読みます。このケースは CI では回しません。斜面浸食は近傍を読まない 1 パスの
地形プロセスで、np = 1, 2, 4 の state.dat が逐次とバイト一致することを実装時に確かめています(developer.md §19.5)。

| ファイル | 内容 |
|---|---|
| `param.txt` | パラメータ(雨 50 mm/h、`f_wash`・`f_suspend`) |
| `Run.sh`・`Run_MPI.sh` | 実行と判定(MPI は逐次とのバイト比較も) |
| `../suspend/Check_suspend.py` | 判定(項目 (1)〜(3)。test/suspend と共用) |
| `Fig.py` | 図 1・図 2 |
| `save/`・`save_serial/` | 最後の状態(`state.dat`) |
| `result/` | H・Sd のテキスト出力(0・8 s)と Log.txt |

## 関連文書

- [土砂輸送の解説](../../docs/users_guide/sediment.md) §5 — 斜面浸食の式と幅のスケール `wet_lw`
- [土砂・地形変化](../../docs/users_guide/geomorph.md) — `f_wash`・`wash_kr`・`wash_kf`・`wash_tausc` のパラメータ
- developer.md §19.5(斜面浸食の実装と検証)・§62(係数の既定値)
- [test/suspend](../suspend/README.md)・[test/wetlw](../wetlw/README.md)・[test/splash](../splash/README.md)

## 参考文献

[^rubey33]: Rubey, W. W. (1933): Settling velocities of gravel, sand, and silt particles. *Am. J. Sci.*, 25, 325–338.
