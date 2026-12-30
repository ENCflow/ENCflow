# bmi/ — CSDMS Basic Model Interface (BMI 2.0) アダプタ

[English README](README.en.md)

ENCflow を **Python や他モデルから操作するための標準インターフェース**
です。ENCflow 全体がひとつの BMI component となり、
initialize / update / get_value / set_value という共通の操作で、
計算を任意の時点で止めて状態を取り出したり、外部から強制を与えたり
できます。多段ネスティング(fn_nest)のランも全体がひとつの component で、
格子は BMI の grid id で区別します。CSDMS 公式の適合性テスト(bmi-tester)に
合格しています(単一格子・ネスト系とも)。

BMI はオプション機能です。通常のビルド(encflow / encflow_mpi)は
本ディレクトリに依存せず、従来どおり外部ライブラリなしで動きます。
BMI を使う場合も、必要な追加ソフトは Python 側の numpy だけです
(BMI 仕様ファイルは同梱しており、CMake 等のツールは不要です)。

## クイックスタート(Python から使う)

初めての方は、Python 環境の準備から set までを 7 段で進める
[BMI チュートリアル](../tutorials/bmi/README.md)(tutorials/bmi)から
始めてください。本ページはそのリファレンスです。

```sh
cd bmi && make        # libencflow_bmi.so を生成(初回は ../src もビルド)
```

```python
import sys; sys.path.insert(0, "path/to/ENCflow/bmi/python")
from encflow import ENCflow, VAR_DEPTH

with ENCflow("param.txt") as model:          # 通常のケースをそのまま使える
    interval = max(round(600.0 / model.time_step), 1) * model.time_step
    # 10 分を目安に、モデルの dt の正の整数倍へ丸める
    while model.time < model.end_time:
        target = min(model.time + interval, model.end_time)
        model.update_until(target)
        h = model.get2d(VAR_DEPTH)               # 水深 (ny, nx) の numpy 配列
        print(model.time, h.max())
```

パラメータファイル・入力データ・結果出力はスタンドアロン実行と
まったく同じです(BMI は操作口が増えるだけで、dt_file のファイル出力や
Log.txt もこれまでどおり書かれます)。

計算しながら水深分布と水深時系列を順次表示する
[サンプル](python/live_view.py)（描画には Matplotlib も必要）:

```sh
cd test/chichibu
python3 ../../bmi/python/live_view.py param.txt --probe 479 36
python3 ../../bmi/python/live_view.py param.txt --save frames   # PNG 連番(画面なし環境)
```

表示間隔は `--interval` 秒で指定できます。省略時はパラメータファイルから
読み取った `dt_file` または `dt_file_c`、読み取れなければ `20 * dt` を
使い、いずれも `dt` の正の整数倍へ丸めます。`update_until` の目標時刻は、
現在時刻から `dt` の整数倍先で、終了時刻を超えない必要があります。

### Python が計算と描画を交互に進める

![BMI による Python と ENCflow の制御フロー](../docs/figs/bmi_control.svg)

**図1 — 計算とライブ表示の制御フロー。** Python が初期化・初期描画を行い、
`update_until(target)` が戻ってから水深を取り出して画面を更新します。
`z` は標高（`VAR_ELEVATION`）、`h` は水深（`VAR_DEPTH`）の略記です。
`dt` は計算刻み、`--interval` は表示間隔、`dt_file` は通常の結果出力間隔を
表します。[SVG](../docs/figs/bmi_control.svg)。

これは [live_view.py](python/live_view.py) の同期的な呼び出し順序です。
Python は計算の終了を待ってから描画します。背景の標高は最初に一度だけ取得し、
各表示時刻で水深分布と水深時系列を更新します。時系列は `--probe i j` で指定した
セルの水深、指定しない場合はその時刻の領域最大水深です（流量ではありません）。
標高も変化するケースで背景を追随させるには、利用側で標高の取得・描画更新を
ループ内に追加します。

画面表示は BMI 経由でメモリ上の配列を読み、結果ファイルの読み直しを必要と
しません。通常のファイル出力は計算中に従来の設定で行われます。
表示間隔を `dt_file` に合わせることはできますが、表示処理自体はファイル出力の
時刻窓や番号に連動しません。上の実行例に使う入力データは
[test/chichibu](../test/chichibu/) にあります。

### BMI とパラメータファイルを使い分ける

BMI で公開する変数・問い合わせと、ENCflow 固有の実行設定は次のように
使い分けます。BMI 規格がパラメータの公開を一律に禁止しているわけでは
ありません。ENCflow も粗度係数を `get` / `set` の対象として公開しています。
一方、モデル固有の namelist の任意の項目を読み書きする汎用 API や、
`set_time_step`・`set_end_time` は [BMI 2.0 の標準関数](https://bmi.csdms.io/en/stable/bmi.spec.html)
にありません。

| 目的 | 使う経路 | ENCflow での例 |
| --- | --- | --- |
| 初期化済みモデルの状態・設定を知る | BMI の公開変数・専用問い合わせ | 水深・粗度は `get2d`、計算刻みは `model.time_step`、終了時刻は `model.end_time` |
| BMI に公開していない入力設定を Python 側でも使う | パラメータファイルを直接読む | `live_view.py` が `dt_file` / `dt_file_c` を読み、表示間隔の元値に使う |
| 次のランの計算条件・出力先を変える | 設定ファイルを生成してから初期化 | `dt`・`tt`・`dir_result` などを設定し、`ENCflow("param_run.txt")` に渡す |
| 実行中の場を交換する | 受理条件を満たす変数に BMI の `set` | 降水・水深・粗度などを次のステップで適用（図2） |

**読む工夫。** [live_view.py の `read_dt_file`](python/live_view.py) は、たとえば
`dt_file = 3600` や `dt_file_c = "10 min"` を秒に換算して読み取ります。
これはファイルに明記された値を表示設定に再利用する補助処理です。
Fortran namelist 全体の解析や、省略値・既定値の解決までは行いません。
読み取れなければ上述の `20 * dt` を使います。BMI に問い合わせ口がある
計算刻み・終了時刻・格子情報は、初期化後のモデルに問い合わせます。

**書く工夫。** Python で実験条件を決め、既存ケースの完全な設定を雛形として
必要な項目を置き換え、別名のパラメータファイルを作ってから初期化できます。
たとえば `dt`・`tt` を雛形に埋め込めば、計算条件の異なるランを反復できます。
実装例は [test_set_value.py の `make_param`](python/test_set_value.py) です。
[test/wave](../test/wave/) の `param.txt` を読み、`dir_result` をランごとに変更し、
必要なランでは `fn_precip` と降雨 namelist を追加して、生成したファイルを
`ENCflow(...)` に渡しています。

ENCflow はこれらの実行設定を初期化時に読み込みます。計算開始後に `dt`・`tt`・
`dt_file` などをファイル上で書き換えても、実行中のモデルには再読込されません。
設定ファイルの生成は**次の初期化に渡す条件の準備**であり、実行中の `set` の
代わりにはなりません。既存モデルを終了して新たに初期化する操作と、状態を
引き継ぐ保存・再開も別です。状態を引き継ぐ場合は
[保存・再開の手順](../docs/users_guide/restart.md)に従います。

## 公開変数(get / set)

| CSDMS Standard Name | 内容 | 単位 | set(外部からの設定) |
| --- | --- | --- | --- |
| `surface_water__depth` | 水深 | m | 可(**置換**。加算ではない。流速は変更されない) |
| `land_surface__elevation` | 標高 | m | geomorph・glacier・lavaflow・bedmotion が**すべて無効のケースのみ**可。水深は保存され水位が追随。海セルには適用されない |
| `atmosphere_water__precipitation_leq-volume_flux` | 降水強度 | m/s | 降水を**パラメータで設定していないケースのみ**可。次に set するまで持続する強制 |
| `surface_water__elevation` | 水位(= 標高 + 水深) | m | 不可(get のみ) |
| `surface_water_flow__speed` | 流速の大きさ(速さ) | m/s | 不可(get のみ) |
| `surface_water_flow__unit_width_volume_flow_rate` | 比流量の大きさ(単位幅流量) | m²/s | 不可(get のみ) |
| `surface_water__x_component_of_velocity` | 流速の x(東)成分 | m/s | 不可(get のみ) |
| `surface_water__y_component_of_velocity` | 流速の y(北)成分 | m/s | 不可(get のみ) |
| `surface_water__time_max_of_depth` | 期間最大水深 | m | 不可(get のみ) |
| `surface_water_flow__time_max_of_speed` | 期間最大の速さ | m/s | 不可(get のみ) |
| `surface_water_flow__time_max_of_unit_width_volume_flow_rate` | 期間最大の比流量 | m²/s | 不可(get のみ) |
| `land_surface_water_flow__manning_n_parameter` | 粗度係数(Manning の n) | s/m^(1/3) | 可(**パラメータの上書き**。次の set まで持続。有効セル全体〔河道セルの rn0_rw も置換〕。ENC 格子系のみ。save されないので再開時は再 set) |

上の 12 変数はどのケースでも存在し、すべて get できます(流速成分は
セル中心の導出量で、内部のエッジ配置量から合成されます。x=東・y=北の
標準的な向きです)。set できるのは上 3 つと粗度で、値は次の update の
冒頭で適用されます。set の「〜のみ可」は、**同じ量の与え方は一つ**
(ファイル強制と外部供給を併用しない)という原則によるもので、条件を
満たさない set はエラー(BMI_FAILURE)になります。Python では
`model.set(名前, 配列)`(下記の 1 次元標準形か、(ny, nx) の 2 次元)。

### 外部入力が反映される時点

![BMI の外部入力の適用時点と持続性](../docs/figs/bmi_exchange.svg)

**図2 — 外部で準備した値の適用時点。** `get` と `set` はモデル時刻を進めません。
`set` は値を保留し、その格子の次の計算ステップで、物理過程の計算に先立って
適用します。`set` 直後の `get` が返すのは適用前の場です。`update` 後の `get` は
そのステップでの物理過程の変化も含むため、状態量が設定値と一致するとは
限りません。[SVG](../docs/figs/bmi_exchange.svg)。

- **降水強度 `pre`** は次の `set` まで続く外力です。止めるときはゼロの配列を
  `set` します。パラメータ駆動の降水（内部の `prtype != 0`）とは併用できません。
- **水深 `h`・標高 `z`・地下貯留 `hg`・積雪水量 `swe`** は、有効な陸セルに
  一度だけ適用する置換です。加算でも、毎ステップその値に固定する操作でも
  ありません。標高の機能競合や地下貯留の鉛直モデルなど、変数ごとの受理条件は
  上下の変数表を参照してください。
- **粗度係数 `rn`** は有効セル全体（河道・海セルを含む）の係数を上書きし、
  次の `set` まで持続します。ENC 格子系のみで受理され、保存ファイルには
  含まれないため、再開後は外部から再設定します。

`get` / `get2d` の戻り値はモデル内部への参照ではなくコピーです。NumPy 配列を
書き換えただけではモデルに反映されず、`set` とその後の計算ステップが必要です。
`update_until` で複数ステップ進める場合も、保留した状態の置換は最初のステップで
一度だけ行います。ネスト系では、対象格子の次のステップが適用時点です。

実装は [Python ラッパー](python/encflow.py)、[BMI アダプタ](bmi_encflow.f90)、
[m_main の受理・適用処理](../src/m_main.f90) を参照してください。
降水の等価性と状態・粗度の設定は [test/wave](../test/wave/) を使う
[test_set_value.py](python/test_set_value.py)、機能依存の変数は
[test/bmi_vars](../test/bmi_vars/)、多格子の扱いは
[test/bmi_nest](../test/bmi_nest/) が検証例です。

### 粗度の外部上書き(キャリブレーション・動的な粗度)

粗度係数は状態ではなくパラメータなので、set は「置換して以後持続」
です(developer.md §77)。ファイルを書き換えずにパラメータ探索ができ、
累積流量や地形変化・季節植生に応じた粗度の更新規則は利用側で計算して
与えます(モデル内に規則は持ちません)。現に効いている場は get で
得られるので、「get → 加工 → set」が基本形です。

```python
from encflow import ENCflow, VAR_MANNING_N, VAR_UNIT_DISCHARGE
with ENCflow("param.txt") as m:
    rn = m.get2d(VAR_MANNING_N)          # 入力値(rn0 / fn_rn / rn0_rw 適用済み)
    m.set(VAR_MANNING_N, rn * 1.2)       # 一括 20 % 増(最初の update の冒頭で適用)
    while m.time < m.end_time:
        m.update()
        if m.time % 3600 < m.time_step:  # 1 時間ごとに比流量で粗度を更新する例
            qq = m.get2d(VAR_UNIT_DISCHARGE)
            m.set(VAR_MANNING_N, rn * (1.0 + 0.5 * (qq > 1.0)))
```

### 機能依存の変数(有効なケースにだけ存在する)

次の変数は、**その量を生産する機能が有効なケース(ネスト系では格子)に
だけ変数表に載ります**。無効なケースでは `get_output_var_names` に現れず、
get / set / メタデータ問い合わせは未知の名前と同じエラーになります
(「雪がない」と「雪モデルがない」を区別するためで、ゼロ場は返しません。
無効時の追加メモリ・計算はゼロです)。Python では `model.has(名前)` で
確認できます。

| CSDMS Standard Name | 内容 | 単位 | 存在条件 | set |
| --- | --- | --- | --- | --- |
| `soil_water__leq-depth` | 地下貯留(層 1。柱状換算) | m | fn_gwflow(地下水モジュール有効) | 可(**置換**。鉛直モデルはバケツ・Green-Ampt・無し〔側方のみ〕のどれでもよい。Green-Ampt は累積浸透深をこの貯留そのものとするので、置き換えた値が次のステップの浸透能に効く) |
| `snowpack__liquid-equivalent_depth` | 積雪水量 | m | fn_snow | 可(**置換**) |
| `soil__thickness` | 土層厚 | m | 土層厚を使う機能(gwflow の側方・Green-Ampt、geomorph) | 不可(get のみ) |
| `surface_water_sediment~suspended__volume-per-area` | 浮遊砂の柱状量 | m | geomorph の浮遊砂輸送 | 不可(get のみ) |
| `surface_water_solute__mass_concentration` | 輸送物質の体積平均濃度 | mg/L | fn_wq | 不可(get のみ) |
| `glacier_ice__thickness` | 氷厚 | m | fn_glacier | 不可(get のみ) |
| `lava__thickness` | 溶岩厚 | m | fn_lavaflow | 不可(get のみ) |

地下貯留と積雪水量の set は水深の set と同じ「データ同化型の置換」です
(加算ではなく、次の update の冒頭で陸セルに一回適用。負値はエラー)。
入力変数表に載ること(= 存在)と set が受理されること(= 上の条件)は
別で、受理されない set はエラーになります。受け入れ試験は
[test/bmi_vars](../test/bmi_vars/) です。

**交換間隔の目安**: get/set は場のコピーなので、交換はモデルの
時間刻みごとではなく、**交換する量の時間スケール**で行ってください
(降雨なら分オーダー)。細かすぎる交換は無駄なだけですが、粗すぎる
交換は結合誤差になります。

### ダム(貯水池)の量と外部運転

ダム・湖沼(`&list_struct_dam`。[構造物](../docs/users_guide/structure.md#ダム湖沼list_struct_dam))が
あるケースでは、ダムごとの量を get でき、外部運転(`f_dam_mode = 6`)と宣言した
ダムには目標放流量を set できます(developer.md §133)。放流をモデルの運転則
ではなく、呼び出し側のプログラムで決めるための口です。前の状態を覚える規則
(放流量の増減の速さの制限など)、予測を使う規則、他モデルとの結合は、組み込みの
運転則では表せないので、呼び出し側に書きます。

ダムの量は、ダムの代表点を節点とする**ダムの点の格子**に載ります。

- 格子の種類は "unstructured"(節点だけで、辺と面はない)。grid id はラスタの
  格子数(ネストなしなら 1)。
- 値はダムの番号順の 1 次元(大きさ = ダムの数)。節点 k = `&list_struct_dam` の
  k 番のダムです。
- 節点の座標(`get_grid_x` / `get_grid_y`)は、捕捉集合の先頭のセルの中心
  (追加の放流工〔`dam_lake`〕は放流セルの先頭)。座標系はラスタの格子と同じ
  (origin の左下隅が基準、x 東・y 北)。
- ルート格子のダムだけを公開します。ネストの子格子のダムは非対応です(載りません)。

| CSDMS Standard Name | 内容 | 単位 | 存在条件 | set |
| --- | --- | --- | --- | --- |
| `reservoir_water_surface__elevation` | 貯水位 | m | ダム・湖沼がある | 不可(get のみ) |
| `reservoir_water__volume` | 貯水量 | m³ | 同上 | 不可(get のみ) |
| `reservoir_water~incoming__volume_flow_rate` | 流入量(捕捉集合が吸収した量) | m³/s | 同上 | 不可(get のみ) |
| `reservoir_water~outgoing__volume_flow_rate` | 放流量(実際の放流。スピルを含まない) | m³/s | 同上 | 不可(get のみ) |
| `reservoir_water~spilled__volume_flow_rate` | スピル(サーチャージ超過の強制放流) | m³/s | 同上 | 不可(get のみ) |
| `reservoir_water~outgoing~target__volume_flow_rate` | 目標放流量 | m³/s | 外部運転のダムがある | 可(外部運転のダムの要素だけ。次の set まで持続) |

- 流入・放流・スピルは、その時点で終わっている最後のステップの平均の流量で、
  ダムの CSV(`result/dams/dam000n.csv`)の Qin・Qout・Qspill と同じ量です。
  initialize の直後は 0 です。
- 追加の放流工(`dam_lake`)の水位・貯水量は参照先の湖沼の値で、流入は 0 です。
  水位固定湖沼(放流セルなし)は、水位 = 固定水位、貯水量 = 0、流入 = 消失量です。

**目標放流量**(`VAR_RESERVOIR_TARGET`)

- 外部運転のダムが 1 つ以上あるときだけ入力表に載ります。set する配列はダム全部の
  長さで、外部運転でないダムの要素は無視されます(そのダムは自分の運転則で放流
  します)。get は、外部運転のダムでは今の目標を、ほかのダムでは直前のステップの
  運転則の放流を返します。
- 目標は次の set まで持続する指示で、次の update のステップから放流に効きます
  (降水強度と同じく持続する外力の扱い)。set の直後の get は設定した値を
  返します。最初の set までは `dam_q0`(省略時 0)を放流します。持続するので、
  set は判断を変えるときだけで足ります。
- 実際の放流は、そのステップの貯水量(流入を含む)のうち死水より上の分までです。
  サーチャージを超える分は強制スピルになります(但し書きのランプは掛けません)。
  目標どおりに放流できたかは放流量(`VAR_RESERVOIR_OUTFLOW`)で確かめます。
  目標が大きすぎても、水を作り出すことはありません。
- 負の値はエラー(BMI_FAILURE。Python では BmiError)で、目標は変わりません。
- 目標は保存(save)されません。目標の保存は呼び出し側の責任です。再開(restart)を
  またいで運転するときは、目標と制御器の状態(前のステップの目標など)を呼び出し側で
  保存し、再開の直後に set し直してください(set するまでは `dam_q0` を放流します)。
  BMI を使わずに `encflow` で実行すると、`dam_q0` の一定量放流になります(起動時に
  `note:` を表示します)。

```python
import numpy as np
from encflow import (ENCflow, VAR_RESERVOIR_VOLUME, VAR_RESERVOIR_INFLOW,
                     VAR_RESERVOIR_OUTFLOW, VAR_RESERVOIR_TARGET)
with ENCflow("param.txt") as m:
    print(m.ndam, m.dam_xy())                    # ダムの数と代表点の座標 (x, y)
    v0 = m.get(VAR_RESERVOIR_VOLUME)             # 番号順の 1 次元
    while m.time < m.end_time:
        q = m.get(VAR_RESERVOIR_INFLOW) + (m.get(VAR_RESERVOIR_VOLUME) - v0) / 1800.0
        m.set(VAR_RESERVOIR_TARGET, np.clip(q, 0.0, 2.0))   # 外部運転のダムにだけ効く
        m.update()
        q_real = m.get(VAR_RESERVOIR_OUTFLOW)    # 実際の放流(死水に当たると目標より小さい)
```

見本の制御器 [python/dam_control.py](python/dam_control.py) は、これに放流量の
上限と変化の速さの制限(前のステップの目標を覚える)を足したもので、コマンド
としても使えます(`python3 ../../bmi/python/dam_control.py param.txt --csv out.csv`)。
見本であり、実際のダムの操作規則を表すものではありません。外から与えた放流の
決め方は ENCflow の出力に残らないので、規則のプログラムは結果と一緒に保存して
ください。受け入れ試験は [test/bmi_dam](../test/bmi_dam/) です。

### 漂流する物体の見本

[python/drift_bodies.py](python/drift_bodies.py) は、箱・瓦礫などの四角い物体を 1 個ずつ、ENCflow の流れの
中で動かす見本です(developer.md §258)。本体の瓦礫・流木の機能は、物体をセルごとの量として運び、1 個ずつの
位置・向き・衝突は扱いません。それが要るときに、計算の外で物体を動かします。

```sh
python3 ../../bmi/python/drift_bodies.py param.txt bodies.csv --fixed fixed.csv --reaction --csv drift.csv
```

| 引数 | 内容 |
| --- | --- |
| `param.txt` | ENCflow のケース。物体のための設定は要らない |
| `bodies.csv` | 動く物体の一覧。1 行目が列名 `name,x,y,angle,length,width,mass`(名前、中心の座標 m、長さ方向の向き 度〔東から反時計回り〕、長さと幅 m、質量 kg)。`cd,cm,mu`(抗力・慣性・床の摩擦の係数)の列を足すと、物体ごとに変えられる |
| `--fixed` | 動かない四角の一覧(建物・岸壁・壁)。列は `x,y,angle,length,width`。`open` の列を足して 1 と書いた四角は、杭の桟橋のように、物体は止めるが水は通す |
| `--reaction` | 物体が受けた抗力を、物体の下のセルの粗度の増分に置き換えて、流れに返す(ENC 格子だけ) |
| `--csv` | 出力のファイル(省略時 `drift.csv`)。時刻・名前・位置・向き・速度・回転、物体の下の水の流速・水深、床が支える重さの割合(時刻 0 の行では、これらはまだ求めておらず、0・0・1 と書かれる) |
| `--every` | 出力の間隔 (s。省略時 0.5) |

座標は BMI の格子と同じ系です(計算領域の左下隅が原点。georef があれば実座標)。ENCflow を 1 ステップ進めるごとに
水深・流速・標高を get し、抗力・水面の傾き・地面の傾き・床の摩擦・物体どうしの接触から、物体の移動と回転を解きます。
式と係数の出典、独自の簡略化は、スクリプトの冒頭に書いてあります。`from drift_bodies import run` で、同じ計算を
プログラムから呼べます。

- **物体を止めるのは、`--fixed` の四角だけです。** マスク・標高の段・格子の縁は、物体を止めません(格子の外へ出た物体は、
  そこで計算をやめます)。建物のように水も止めるものは、マスクか標高でも同じ形を与えます。
- **水を止める四角は、壁に沿う水のないセルの中心を、残らず覆うように置きます。** 中心が四角の外か、ちょうど面の上にあるセルは、
  浅い床とみなされます。そこに船体の一部がかかると、深い水に浮いている船でも、床に重さの一部を預けたと数えられ、摩擦で壁ぎわに
  止まることがあります。四角の面を水の側へわずかに(0.1 mm でも)出し、角のすき間もふさぎます
  (例は [examples/drifting_ships](../examples/drifting_ships/README.md) の `make_init.py`)。
- **係数は、対象に合わせて決めます。** 既定(抗力係数 1.5、慣性係数 1.75、床の摩擦係数 0.3)は、津波の漂流物の研究の値
  です。船には、次の節の見本を使います。車両に必要な、水が車の中に入るまでの浮力やタイヤの摩擦は入っていません。
- **反作用は近似です。** 返すのは抗力だけで、物体が占める体積は数えません。水に対して止まっている物体(壁に当たった箱など)では、
  力の一部を二重に数えます(返した抗力がつくる水面の傾きも、物体を押すため)。粗度を上書きするので、計算の途中で粗度を変える
  機能とは一緒に使えません。

理論値との比べは [test/bmi_drift](../test/bmi_drift/)、水槽の実験の箱との比べは
[examples/tsunami_debris](../examples/tsunami_debris/README.md#箱を-1-個ずつ動かすbmi) です。

### 船の漂流と係留の見本

[python/drift_ships.py](python/drift_ships.py) は、上の見本を船に広げたものです(developer.md §261)。船の向きと水深で変わる力、
係留索(伸び・張力・切断)、風の力を足しています。船と箱を、1 つの計算に混ぜられます。

```sh
python3 ../../bmi/python/drift_ships.py param.txt ships.csv --fixed pier.csv --lines lines.csv --csv drift.csv --tension tension.csv
```

出発点や係数を変えた多数回の計算を、1 回の流れの計算に載せて、船が通る割合の地図を書くこともできます。

```sh
python3 ../../bmi/python/drift_ships.py param.txt ships.csv --fixed pier.csv --wind 15,270 --trials 100 --map drift
```

| 引数 | 内容 |
| --- | --- |
| `ships.csv` | 船の一覧。列は `name,x,y,angle,length,width,mass,draft`(angle は船首の向き、draft は喫水 m)。`kind` の列に `box` と書いた行は、上の見本の箱になる。風を受ける船には、`side,front`(水面より上の、横・前から見た面積 m²)を書く。係数などを変えるほかの列は、スクリプトの冒頭にある |
| `--fixed` | 動かない四角の一覧。列は上の見本と同じ |
| `--lines` | 係留索の一覧。列は `ship,x,y,bx,by,curve,strength`(船の名前、係船柱の座標 m、船の中央から見た綱の付け根 m、綱の種類か、伸びと張力の CSV、1 本の強さ N)。続けて、`number`(本数)・`t0`(初めの張力)・`release`(外す時刻)・`z,bz`(係船柱と付け根の高さ)などを書ける |
| `--wind` | 高さ 10 m の風速 (m/s) と、風の吹いてくる方位(度。北 = 0、東 = 90)。`15,270` のように書く。時間で変わる風は、`t,speed,from` の列の CSV(t は秒) |
| `--trials` | 回数。`ships.csv` の `spread`(出発点を変える半径 m)・`turn`(向きを変える幅、±度)・`vary`(抗力・付加質量・風の力・床の摩擦係数を変える割合)の範囲で、回ごとに乱数で値を変える。船の名前は「名前/回の番号」になる。`--seed` は乱数の種 |
| `--map` | 割合の地図 `<名前>_pass.bil`(船が上を通った回の割合)と `<名前>_stop.bil`(終わりに、船が座礁して止まっていた回の割合。座礁 = 床が、船の重さの 0.1 % より多くを支えている)。形式は ENCflow の出力と同じで、`.hdr` が付く |
| `--csv` | 船と箱の動きの出力(省略時 `drift.csv`)。列は上の見本と同じ |
| `--tension` | 係留索の張力の出力(省略時 `tension.csv`)。時刻・船・綱・1 本の張力 (N)・切れたか |
| `--reaction`、`--every` | 上の見本と同じ。`--reaction` は、`--trials` と一緒には使えない |

船が流れから受ける力は、縦(船首の向き)と横に分けた抗力、船を流れに横向きになるように回す力、付加質量です。米国国防総省の係留施設と
桟橋の設計基準(UFC 4-159-03・UFC 4-152-01)の式を使い、船の長さ・幅・喫水・排水量と、水深から決まります。喫水と水深の比が
1 に近いほど、横の力は大きくなります。係留索の張力は、伸びの曲線から求めます。強さを超えた綱は切れ、綱がなくなった船は流れに
流されます。水深が喫水より浅くなると、船は底に着き、床の摩擦で止まります。風の力も、水面より上の面積から、同じ設計基準の式で
求めます。

- **係留索の張力は、安全側の見積もりになりません。** 桟橋に係留した船の模型の実験では、流れが斜めか横から当たるとき、張力は計測の
  0.5〜0.9 倍でした。係留を検討するときは、`ships.csv` の `cd` の列(横の抗力係数)に大きい値を書いた計算も並べます。
- **係留中の船は、`--reaction` を付けずに計算します。** 付けると、力の一部を二重に数えます。付けない計算には、船が狭い水路をふさいで
  力が大きくなる効果は入りません。
- **力の式には、適用の範囲があります。** 流速 1.5 m/s 以下の、広い水域の式です。港に入る津波は、これより速いことがあります。
- **1 回の計算で、流された船の行き先を言い当てることはできません。** 初めの位置や向きのわずかな違いで、行き先が変わります。
  `--trials` で多数回を計算し、割合で見ます。この割合に入るのは、変えた値によるばらつきだけです。流れの計算や、力の式そのものの誤差は
  入りません。考え方と、変える値の幅・回数の目安は、[漂流物の行き先の解説](../docs/users_guide/drift_prediction.md)にまとめています。
  行き先の確率の地図だけなら、Python を使わずに、ENCflow だけで計算できます([漂流物の行き先の確率](../docs/users_guide/drifters.md))。
- **流された船の行き先は、格子の大きさで変わります。** 船は、防波堤や岸の近くにできる渦と、岸に沿う流れに運ばれます。粗い格子では、
  どちらも弱く出ます。水位を計測と比べても気づけないので、格子を半分にした計算も行い、行き先が変わらないことを確かめます
  ([例](../examples/drifting_ships/README.md#case-1-で沖へ出る船が足りない理由))。
- **多数回の計算では、回の違う船は、互いにぶつかりません。** 1 回の中の船どうしは、ぶつかります。船が流れを変える効果は、どの回にも入りません。
- **計算しないもの**: 舵と推進器、横倒し・浸水・沈没、短い波による揺れ、風が起こす流れと波、防舷材の反力(硬い壁として扱います)、綱の重さ。

理論値・設計基準の計算例との比べは [test/bmi_drift](../test/bmi_drift/)、桟橋に係留した船の模型の実験との比べは
[examples/moored_ship](../examples/moored_ship/README.md)、湾に浮かべた船の群れが津波に流される実験との比べは
[examples/drifting_ships](../examples/drifting_ships/README.md) です。

### ネスト系(多段格子)の変数と格子

ルートのパラメータに `fn_nest` があるケース(docs/users_guide/nest.md)は、
全格子がひとつの component になります。`update` はルートの 1 歩(子はその
中でサブステップ)、時刻はルートのものです。格子は **grid id** で区別し、
grid 0 = ルート、grid k = 一覧の k+1 行目です。非ルート格子の変数は、名前の
object 部の末尾に `~grid<k>` を付けたものです(CSDMS Standard Names の
修飾の文法内):

| ルート(grid 0) | 格子 2(grid 2) |
| --- | --- |
| `surface_water__depth` | `surface_water~grid2__depth` |
| `atmosphere_water__precipitation_leq-volume_flux` | `atmosphere_water~grid2__precipitation_leq-volume_flux` |

入出力変数表は格子数に応じて自動的に増えます(格子ごとに、常時存在の
出力 12・入力 4 と、その格子で有効な機能の変数)。get / set は格子ごとに
同じ条件・同じ意味論で、set は
その格子の次の 1 歩の冒頭で適用されます。Python では
`var_on_grid(VAR_DEPTH, 2)` が名前を作り、`model.grids` が格子 id の一覧、
`model.shape_of(k)` / `spacing_of(k)` / `origin_of(k)` が格子の情報、
`get / get2d / set` は名前から格子を判別します。子格子の原点(origin)は、
georef がなければ親の原点と整列位置から導かれるので、全格子がルートの
座標系で自己記述されます(origin + index × spacing で子を親の上に置ける)。

## 配列と格子の規約

- 配列は BMI 仕様どおり flatten した 1 次元で、**要素 0 = 南西隅、
  行は南→北**(格子の origin = 左下隅・spacing 正と整合)。
  Landlab の RasterModelGrid ノード配列とは無変換で 1:1 対応します。
- Python の `get2d()` は (ny, nx) を返します(行 0 = 南。matplotlib
  では `origin='lower'` で地図の向きどおりに表示されます)。
- 格子は uniform_rectilinear(ネストなしは grid 0 のみ、ネスト系は格子ごと)、
  shape は [ny, nx] 順。georef(hdr)を使うケースでは origin に実座標が
  入ります(ネストの子は親から導いた座標)。ダムがあるケースには、これに
  ダムの点の格子(unstructured。節点だけ)が加わります([ダム](#ダム貯水池の量と外部運転))。
- 参照渡し(get_value_ptr)と、ラスタの格子への非構造格子系の問い合わせ
  (get_grid_x・辺・面など)は非対応です(BMI 仕様が認める BMI_FAILURE /
  NotImplementedError を返します)。

![ENCflow のセル番地と BMI の配列順・地図表示](../docs/figs/bmi_arrays.svg)

**図3 — 同じセルを内部番地・配列・地図でたどる。** 4 列 × 3 行の例で、数字は
セルの識別番号です。内部の `j=1` は北、BMI 配列の行 0 は南です。BMI アダプタが
行順を変換し、Python の `get2d` が `(ny, nx)` に整形します。
`imshow(..., origin="lower")` で行 0 を下に置くと、北が上の地図になります。
橙色のセル `(i,j)=(3,1)` は `h[2,2]`、1 次元では要素 10 に対応します。
[SVG](../docs/figs/bmi_arrays.svg)。

内部の 1 始まりのセル番地 `(i,j)` に対し、NumPy の 0 始まりの添字は
`h[ny-j, i-1]`、1 次元配列の添字は `(ny-j)*nx + (i-1)` です。
[live_view.py](python/live_view.py) の `--probe` もこの対応を使います。
`get2d` の結果を手作業で反転する必要はありません。`set` にも同じ向きの
配列を渡します（Python ラッパーは行優先の C 順で平坦化します）。

## MPI で使う

```sh
cd bmi && make clean && make MODE=mpi      # → 検証ドライバ test_encflow_bmi_mpi
mpirun -np 4 ./test_encflow_bmi_mpi param.txt
```

- update / update_until / get / set は**全ランクが揃って呼びます**。
  get で得られる全域配列と、set に与える配列は **rank 0 のみ有効**です
  (他ランクの配列は参照されません)。
- MPI が呼び出し側(mpi4py 等)で初期化済みの場合、ENCflow は
  MPI を横取り・終了しません。
- Python 用の共有ライブラリは現在は逐次版のみです。MPI で使えるのは
  Fortran からの呼び出し(上記ドライバが例)です。

## 検証ツール

| ツール | 内容 |
| --- | --- |
| `test_encflow_bmi [param] [set]` | ケースを BMI 経由で完走させる検証ドライバ(結果はスタンドアロン実行と一致する。`set` を付けると同値 set の無害性も検査) |
| [python/test_set_value.py](python/test_set_value.py) | set_value の等価性テスト(ファイル強制と外部供給で結果が一致すること、h・z・rn の同値 set の不変性、rn の set が効くこと。[test/wave](../test/wave/) で実行) |
| [python/test_vars.py](python/test_vars.py) | 機能依存の変数の受け入れ試験(変数表の内容・値・再 initialize・hg / swe の set(同値の不変性・違う値の効果)と受理条件。[test/bmi_vars](../test/bmi_vars/) で実行。`Run.sh` が静的ドライバと bmi-tester も含めて一括実行) |
| [python/test_nest.py](python/test_nest.py) | 多格子公開の受け入れ試験(格子情報・変数表・比 1:1 自己ネストの恒等・再 initialize・同値 set。[test/bmi_nest](../test/bmi_nest/) で実行。`Run.sh` が静的ドライバと bmi-tester も含めて一括実行) |
| [python/test_dam.py](python/test_dam.py) | ダムの量と外部運転の受け入れ試験(ダムの点の格子・外部から与えた放流量が時系列のダムと全行一致・見本の制御器・外部運転でないダムへの set の無視・get と CSV の一致・体積保存・再 initialize。[test/bmi_dam](../test/bmi_dam/) で実行。`Run.sh` が見本・静的ドライバ・bmi-tester も含めて一括実行) |
| [test/bmi_drift](../test/bmi_drift/) | [漂流する物体の見本](#漂流する物体の見本)・[船の見本](#船の漂流と係留の見本)と理論値の比べ(流れからの遅れ・摩擦・水圧・回転・衝突・反作用、船の力・係留索)。`Run.sh` が一括実行 |
| `python/check_bmi.sh` | CSDMS 公式適合性テスト bmi-tester の実行スクリプト(param の後に、param が参照する入力ファイルを列挙) |

適合性テストの再現手順:

```sh
pip install bmi-tester bmipy 'pytest<8' 'gimli.units==0.3.*'
cd test/wave
../../bmi/python/check_bmi.sh param.txt
cd ../bmi_nest && ./Run.sh          # ネスト系(受け入れ試験 + bmi-tester)
```

## ファイル構成

| ファイル | 役割 |
| --- | --- |
| `vendor/bmi.f90` | BMI 2.0 仕様(CSDMS bmi-fortran 由来の同梱。MIT。`vendor/LICENSE`・NOTICE 参照) |
| `bmi_encflow.f90` | アダプタ本体(Fortran から BMI で使う場合はこれを use する) |
| `bmi_encflow_c.f90` | C 互換シンボル層(共有ライブラリの口) |
| `python/encflow.py` | Python ラッパー。`ENCflow` クラス(日常利用はこちら) |
| `python/encflow_bmi.py` | bmipy 準拠クラス `EncflowBmi`(bmi-tester・pymt 系ツール用) |
| `python/live_view.py` | ライブ表示サンプル |
| `python/dam_control.py` | ダムの外部運転の見本(貯水位を保つ制御器。[ダム](#ダム貯水池の量と外部運転)) |
| `python/drift_bodies.py` | 四角い物体の漂流の見本([漂流する物体の見本](#漂流する物体の見本)) |
| `python/drift_ships.py` | 船の漂流と係留の見本([船の漂流と係留の見本](#船の漂流と係留の見本)) |
| `python/test_set_value.py`, `python/test_nest.py`, `python/test_vars.py`, `python/test_dam.py` | 受け入れ試験(上記) |

## 制約・注意

- 1 プロセスにつき 1 モデルです(同時に 2 つの独立な ENCflow を持てません。
  ネスト系は全格子で 1 モデル。finalize 後の再 initialize は逐次では可能です)。
- 共有ライブラリの C 関数のうち格子系(`encflow_bmi_get_grid_shape` 等)は
  grid id を第 1 引数に取ります(2026-10-10 に変更。Python ラッパ経由なら無関係)。
- 共有ライブラリ(.so)経由の実行は、コンパイル条件の違いにより
  スタンドアロン実行とビットまでは一致しないことがあります(物理量の
  出力は表示桁で一致します)。厳密なビット再現が必要な検証には
  静的な `test_encflow_bmi` を使ってください。
- ダムの量はルート格子のダムだけを公開します(ネストの子格子のダムは非対応)。外部運転の
  目標放流量は保存されないので、その保存と再開後の set は呼び出し側の責任です
  (上の[ダム](#ダム貯水池の量と外部運転))。

## 開発者向け

本ページの3図は [fig_bmi.py](../docs/figs/guide/fig_bmi.py) から、
リポジトリ直下で `python docs/figs/make_guide_figs.py bmi` を実行すると
日英 PNG・SVG を再生成できます（Matplotlib・NumPy と日本語フォントが必要）。

設計の経緯・全体計画は [docs/bmi_plan.md](../docs/bmi_plan.md)、
決定事項と検証記録の正本は
[docs/developer.md](../docs/developer.md) の §53〜§60、§73(多格子)、
§76(動的変数表と機能依存の変数)、§77(粗度の外部上書き)、§133(ダムの量と外部運転)にあります。
