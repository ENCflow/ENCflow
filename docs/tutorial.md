# ENCflow チュートリアル

ENCflow の使い方を、実行できる例題つきで段階的に学ぶための道案内です。
各チュートリアルは [tutorials/](../tutorials/) 以下のディレクトリで
完結しており、その中の README を読みながら実際にコマンドを打って
進めます。事前準備は [インストールガイド](install.md) を参照して
ください(計算に必要なのは Fortran コンパイラ1つだけです。結果の
可視化には gnuplot を、chichibu の 3D 可視化には ParaView を使い
ます — インストールは同ガイドの 2 章)。フォルダー(ディレクトリ)や
「いまいる場所」という言葉が初めての方は、先に
[Windows での使い方](windows.md)の②と④を読んでください(Windows 以外の
方にも役立ちます)。

**目次**

- [チュートリアル一覧](#チュートリアル一覧)
- [学習の道筋](#学習の道筋)
- [ディレクトリの役割](#ディレクトリの役割)
- [次に読むもの](#次に読むもの)

## チュートリアル一覧

| # | ケース | 学べること |
|---|---|---|
| 1 | [wave — 静水に広がる波](../tutorials/wave/README.md) | 最初の実行と出力の読み方 / パラメータファイルの構造 / 時間刻みと精度・適応的ルンゲクッタ法 / 境界条件 / ENC 格子の壁の性質 |
| 2 | [chichibu — 実地形の流域に降る雨](../tutorials/chichibu/README.md) | 実地形データ(DEM・マスク)と窪地除去 / GeoTIFF 入出力 / 河道マスクと粗度 / 計測(プローブ・測線) / 降雨遮断・地下浸透と水収支 / 流域出口の境界条件 / ParaView での 3D 可視化(アニメーション) |
| 3 | [new_case — 自分のケースを作る](../tutorials/new_case/README.md) | 自分の場所(work/)を作る / 近いケースを写して、そのまま動かす / 設定を 1 つ変えて、前の結果と比べる / 地形を差し替えるときに替える設定 / 地図と手計算での確かめ / 実際の土地で計算するときに用意するもの / エラーの読み方 |
| 4 | [bmi — Python から ENCflow を操る](../tutorials/bmi/README.md) | BMI(CSDMS Basic Model Interface)の入門。Python 環境の準備(uv ほか) / 起動と終了 / 時間を進める / 状態の取り出しと配列の向き / Matplotlib での描画とリアルタイム表示 / 雨の外部供給(set) / 粗度係数の上書き |

**1 と 2 はすべての方に必ず試していただきたい**教材です。**自分の計算を
始めるときは、続けて 3 の new_case へ**進んでください。教材の写しから
始めて、設定を変え、地形を差し替え、結果を確かめるまでの手順を練習します。
**4 の bmi はほとんどの方には不要**で、ENCflow を他のモデルやプログラムと連携させたい
方、または計算の途中で外部から状態量やパラメータを読み書きしたい方だけが
読めば十分です(Python を使いますが、Python に詳しくなくても試せるよう
環境の準備から説明しています。計算本体は 1・2 と同じ Fortran の ENCflow
です)。以降のチュートリアル(河道の精緻化、長期計算と
再開など)は順次追加していきます。そのほかは [examples/](../examples/) の
設定サンプル集と [test/](../test/) の検証済み例題が参考になります。chichibu を終えたら、同じ流域で地形の与え方・
雨の損失・格子の細かさ・計算の方法を変えて、結果の違いを読み解く例題
[examples/chichibu_flood](../examples/chichibu_flood/README.md) に進めます。

## 学習の道筋

全員が全ての分野を理解する必要はありません。必須は次の 3 つだけで、
ここまでで原則(fn_\* による機能の有効化、パラメータファイルの書き方、
実行と出力の読み方)が身につきます。

1. [tutorials/wave](../tutorials/wave/README.md) Step 1〜3 — 最初の実行、パラメータファイル、時間刻み、境界条件
2. [tutorials/chichibu](../tutorials/chichibu/README.md) — 実地形データ、降雨、計測、水収支
3. [ユーザーガイド 第I部](users_guide.md) — 骨格、fn_\* の原則、パラメータファイルの読み方

ENCflow が何を計算でき、いくつもの現象をどうつないで解いているかを、先に見渡しておきたい方は、
[ENCflow の全体像](users_guide/overview.md)(入門。流れの数値計算が初めての人にも読めます)を読んでください。
wave の Step 1 に出てくるクーラン数(`Cn_max` 列)と時間刻み `dt` の
決め方に戸惑ったら、[クーラン数と時間刻みの決め方](users_guide/courant.md)
(流れの数値計算が初めての人向けの入門)を読んでください。
チュートリアルや例題に出てくる「力学波」「拡散波」「運動波」「移流項」と
いった言葉に戸惑ったら、[浅水方程式と力学波・拡散波・運動波](users_guide/shallow_water.md)
(同じく入門。式の各項の意味と、ENCflow が力学波を既定にする理由)を
読んでください。
「8 近傍」「4 近傍」「8 連結」「4 連結」といった言葉に戸惑ったら、
[8 近傍と 4 近傍](users_guide/connectivity.md)(同じく入門。ENC 格子が角で接するセルとも水を
やり取りすることの意味と、ほかの多くのモデルで格子に斜めの谷にできる疑似窪地)を読んでください。
雨を降らせる例題に出てくる「流出」「浸透」「飽和域」「貯留関数法」「等価粗度」といった言葉に戸惑ったら、
[降雨流出のしくみとモデル](users_guide/runoff_guide.md)(同じく入門。降った雨が川の水になるまでの道と、
モデルの選び方)を読んでください。
水質の例題に出てくる「移流」「拡散」「分散」「数値拡散」といった言葉に戸惑ったら、
[移流分散方程式と移流・拡散・分散](users_guide/advection_dispersion.md)(同じく入門。川や湖に入った物質の
広がり方と、計算での扱い)を読んでください。
土砂や地形変化の例題に出てくる「掃流砂」「浮遊砂」「土石流」「漂砂」といった言葉や、どの機能を使うかに
戸惑ったら、[土砂と地形変化の見取り図](users_guide/geomorph_guide.md)(同じく入門。山から海までの現象と、
使う機能の選び方。現象ごとの 5 つの入門へ進めます)を読んでください。
そのほかの言葉は、[用語集](glossary.md)で引けます。分野ごとに、短い説明と、くわしいページへのリンクを並べてあります。

自分のケースを組むときは、[tutorials/new_case](../tutorials/new_case/README.md) の
手順で、近いケースを写すところから始めます。設定の書き方は、
[地理情報](users_guide/geoinfo.md)・
[初期条件](users_guide/initial.md)・[境界条件](users_guide/boundary.md)・
[降雨・気象](users_guide/forcing.md)の各章の「とりあえず動かしてみる
(最小入力)」の節から読んでください。

その先は、**興味のある分野の章だけ**読んでください。章ページは
「とりあえず(気軽に)動かすための説明」を優先して書いてあり、
「概要 → とりあえず動かしてみる → パターン別の推奨値 → 必要な節」の順に
読めば動かせます。さらに詳しく知りたい人は、その章の下にぶら下がる
**詳説ページ**(理論・式・既定値の根拠・詳細な設定)へ進んでください。

| 分野(章ページ) | 詳説ページ |
|---|---|
| [時刻の管理](users_guide/time.md) | [クーラン数と時間刻みの決め方](users_guide/courant.md)(入門)、[時間刻みの設計方針](users_guide/timestep_policy.md) |
| [ネスティング](users_guide/nest.md) | [ネスティングの解説](users_guide/nest_models.md) |
| [並列実行](users_guide/parallel.md) | [ランク数・スレッド数とコアの割り当て](users_guide/parallel_run.md) |
| [浅水流計算](users_guide/swflow.md) | [浅水方程式と力学波・拡散波・運動波](users_guide/shallow_water.md)(入門)、[8 近傍と 4 近傍](users_guide/connectivity.md)(入門)、[ENC 格子と時間積分](users_guide/encgrid.md)、[斜めの配分比 d の決め方](users_guide/diagratio.md)、[通過幅の調整](users_guide/passage_width.md)、[急勾配の重力補正](users_guide/steep_slope.md)、[越流と段落ち](users_guide/overflow.md)、[移流項](users_guide/advection.md)、[1 セル幅の河道と移流項の風上供給元](users_guide/advection_donor.md)、[高い地盤へ登るエッジ水深の頭打ち](users_guide/dry_head_cap.md)、[乾いた地面へ進む浸水の前縁の遅れ](users_guide/front_lag.md)、[斜めエッジの流束による数値拡散](users_guide/diagonal_diffusion.md)、[非静水圧補正](users_guide/nonhydrostatic.md)、[拡散項](users_guide/diffusion.md) |
| [地理情報](users_guide/geoinfo.md) | [樹木・樹林の抵抗の決め方](users_guide/vegetation.md) |
| [沿岸の波浪場](users_guide/wavefield.md) | [沿岸の波と流れ](users_guide/coastal_waves.md)(入門)、[沿岸の波浪場の解説](users_guide/wavefield_models.md) |
| [内部水理構造物](users_guide/structure.md)・[境界条件](users_guide/boundary.md)・[河道](users_guide/channel.md) | [構造物と境界の水理則](users_guide/hydraulics.md) |
| [河道](users_guide/channel.md) | [河道の解説](users_guide/channel_models.md) |
| [降雨流出](users_guide/runoff.md) | [降雨流出のしくみとモデル](users_guide/runoff_guide.md)(入門) |
| [降雨・気象](users_guide/forcing.md) | [降雨・気象のモデル](users_guide/forcing_models.md) |
| [地下水](users_guide/gwflow.md) | [地下水モデル](users_guide/gwflow_models.md) |
| [淡塩2層](users_guide/salt.md) | [淡塩2層モデル](users_guide/salt_models.md) |
| [土砂・地形変化](users_guide/geomorph.md) | [土砂と地形変化の見取り図](users_guide/geomorph_guide.md)(入門)、[川が運ぶ土砂と河床の変化](users_guide/river_sediment.md)(入門)、[砂州・蛇行と、河岸・堤防の崩れ](users_guide/river_banks.md)(入門)、[斜面の崩壊と土石流](users_guide/debris_flow.md)(入門)、[海岸と河口の土砂](users_guide/coastal_sediment.md)(入門)、[斜面の侵食と長い時間の地形](users_guide/landscape.md)(入門)、[土砂輸送と斜面・長期地形過程](users_guide/sediment.md)、[土石流・斜面崩壊・動く底層](users_guide/massflow.md)、[土砂・地形変化の適用例](users_guide/geomorph_applications.md) |
| [流木](users_guide/driftwood.md)・[家屋破壊・瓦礫](users_guide/bldgdebris.md) | [流木モデル](users_guide/driftwood_models.md)、[家屋破壊・瓦礫モデル](users_guide/bldgdebris_models.md) |
| [漂流物の行き先の確率](users_guide/drifters.md) | [漂流物の行き先](users_guide/drift_prediction.md) |
| [規定底面運動](users_guide/bedmotion.md) | [規定底面運動の解説](users_guide/bedmotion_models.md) |
| [水質](users_guide/wq.md) | [移流分散方程式と移流・拡散・分散](users_guide/advection_dispersion.md)(入門)、[水質モデル](users_guide/wq_models.md) |

あなたが ENCflow を利用する理由は、**複数のプロセスを 1 つの計算の中で
連鎖させたい**からかもしれません(降雨 → 流出 → 土砂 → 河道、
津波 → 家屋破壊 → 瓦礫、噴火 → 溶岩原 → 二次的な洪水、など)。現象から必要な機能の組合せを引く
には[用途集](users_guide/usecases.md)を使い、関係する章を組み合わせて
ください。ネスティングや非静水圧補正のような専門的な機能は、必要になった
ときに読めば十分です。

[test/](../test/) と [examples/](../examples/) は初学者向けの教材では
ないので、章を読んだ後に必要に応じて見てください。test は各機能の検証の仕方
(解析解・保存則との比較)、examples は namelist の実例と、複数プロセスを
組み合わせた設定の見本です。

## ディレクトリの役割

紛らわしい3つのディレクトリは、次のように使い分けられています。

- **tutorials/** — 学習用。解説文書(README)を読みながら手を
  動かすチュートリアル。
- **examples/** — 設定ファイルのサンプル集。機能ごとの namelist の
  書き方の見本(`examples/List_samples/`)と実データの例題。
- **test/** — 開発用の回帰テスト。基準値(reference)との自動比較が
  ついており、学習向けの解説はありません。

自分のケースは、この 3 つの中には作らず、**work/** の中に作ります。もとから
あるファイルと、自分のファイルが混ざらないようにするためです(`work/` は
git が追跡しない、自分専用の場所です)。作り方は
[チュートリアル 3](../tutorials/new_case/README.md)で練習します。

```text
~/ENCflow/
├── tutorials/          学習用
│   ├── wave/           チュートリアル 1 は、ここへ移動して作業する
│   ├── chichibu/       チュートリアル 2 は、ここへ移動して作業する
│   └── new_case/       チュートリアル 3 の説明。作業は、下の work/ の中でする
├── examples/           設定ファイルのサンプル集と、実データの例題
├── test/               開発用の回帰テスト
│   ├── wave/           tutorials/wave と名前は同じでも、別のケース
│   └── chichibu/       tutorials/chichibu と名前は同じでも、別のケース
└── work/               自分のケースを作る所(はじめは無いので、mkdir で作る)
```

同じ名前のディレクトリが 2 か所にあるので、`cd` で移動したら、`pwd` で場所を、
`ls` で中身を確かめてください
([いまいる場所を確かめながら動く](windows.md#-いまいる場所を確かめながら動く))。

## 次に読むもの

- [ユーザーガイド](users_guide.md) — 設定と実行のリファレンス
  (第I部 全体像、第II部 横断機能、第III部 機能別リファレンスと解説ページ)
- [検証の一覧](validation.md) — 理論・実験・現地の観測と、どこまで合い、
  どこが合わないか
- [他モデルとの比較](comparison.md) — ENCflow の位置付け
- [developer.md](developer.md) — 設計思想と開発規約(開発に参加する方へ)
