# 部分取得(get.sh)

リポジトリの一部だけを手元に取り出して使う方法(部分取得)と、そのためのスクリプト `get.sh` の説明です。
[インストールガイドの 1 章](install.md#1-5分で動かす)のとおりに一式をまとめて取った場合は、全部が手元に
あるので、この文書は読まなくてかまいません。新しい版への更新は、どちらの取り方でも
[インストールガイドの 8 章](install.md#8-最新版の確認と更新)の `./get.sh update` です。

部分取得は、次のようなときに使います。

- 回線が遅い・ディスクを節約したい: 本体と文書だけなら、取得は十数 MB です(一式は約 300 MB)。例題・
  検証ケースは、必要になったときに足します。
- AI エージェントと使う: 図以外のすべて(数十 MB)を取り出しておけば、エージェントが例題・検証ケースの
  README と設定を探して読めます([AI エージェントと使う](ai_guide.md))。

部分取得には Git 2.26 以降が要ります(`git --version` で確かめられます)。それより古い Git では、
インストールガイドの 1 章のとおりに一括で取ってください。

**目次**

1. [最初の取り方](#1-最初の取り方)
2. [get.sh の操作](#2-getsh-の操作)
3. [状態の表示](#3-状態の表示)
4. [よくある使い方](#4-よくある使い方)
5. [知っておくこと](#5-知っておくこと)
6. [表示されるエラー](#6-表示されるエラー)

## 1. 最初の取り方

```bash
cd                 # ホームディレクトリへ移動
git clone --filter=blob:none --depth 1 --sparse https://github.com/ENCflow/ENCflow.git
cd ENCflow         # クローンしたディレクトリへ移動
pwd                # → .../ENCflow
ls                 # get.sh などのファイルが見える(src などのディレクトリは、まだ無い)
./get.sh core      # 本体と文書を取り出す(src・utils・tutorials・docs の本文・test/wave など)
ls                 # src・docs・tutorials などが増えている
cd src             # ソースコードのディレクトリへ移動
pwd                # → .../ENCflow/src
make -j4 install   # ビルド → ../bin/encflow ができます
```

`--filter=blob:none --depth 1 --sparse` は「ファイルの中身は取り出すときに取りに行く・最新の版だけ・最初は
直下のファイルだけ」の指定です。続けて、インストールガイドの[1.4](install.md#14-動作を確かめる)の動作確認
(`cd ../test/wave` と `./Run.sh`)を行ってください。AI エージェントと使うときは、`./get.sh core` の代わりに
`./get.sh text`(図以外のすべて)を実行してもかまいません。

## 2. get.sh の操作

`get.sh` はリポジトリの直下にあり、取り出す範囲を広げます。リポジトリの直下で実行してください。

| 操作 | 取り出すもの・すること |
|---|---|
| `./get.sh core` | 本体と文書。`examples/`・`test/`・`docs/figs/` 以外のすべてと、設定の注釈付きの実例 `examples/List_samples`・最初の検証ケース `test/wave`・検証ケースの共通のスクリプト `test/Scripts` |
| `./get.sh text` | 図(`figs/` ディレクトリ)以外のすべて。全部の例題・検証ケースの文章・設定・データ(数十 MB) |
| `./get.sh add <ディレクトリ>` | そのディレクトリを図ごと足す(例: `./get.sh add examples/meander`。いくつ並べてもよい) |
| `./get.sh all` | 全部(図を含む)。部分取得をやめ、一括で取ったのと同じになる |
| `./get.sh list` | チュートリアル・例題・検証ケースの一覧と、手元にあるか(下の表)。ディレクトリを並べると、その下の一覧 |
| `./get.sh update` | 新しい版に進める([インストールガイドの 8.4](install.md#84-更新する))。取り出した範囲はそのまま |
| `./get.sh` | いまの状態([3 節](#3-状態の表示))と使い方を表示する |

`./get.sh list` の各行の印は、次の意味です。

| 印 | 意味 |
|---|---|
| `full` | 手元にある(図を含む) |
| `text` | 図を除いて手元にある |
| `-` | 手元にない(`./get.sh add <ディレクトリ>` で足せる) |

- `core` の後に `text` を実行すると、`core` で取り出したディレクトリは図ごと残り、ほかは図を除いて取り出され
  ます。`text` の後に `add` したディレクトリは、図も取り出されます。
- ユーザーガイドの図(`docs/figs/`)は、`core` にも `text` にも含みません。GitHub のページで見られ、
  `./get.sh add docs/figs` で足せます。取り出した文書を手元で読む方法は、[文書を手元で読む](reading.md)に
  あります。
- 取り出す範囲は広げるだけで、狭める操作はありません(git の仕様で、外したディレクトリの計算結果まで消える
  ことがあるため)。狭めたいときは、自分の成果物を退避してからクローンし直してください。
- 一括で取ったクローンでは、`core`・`text`・`add`・`all` は何もしません(すでに全部があると表示します)。
  `list` と `update` は使えます。

## 3. 状態の表示

`./get.sh`(引数なし)は、1 行目にいまの状態を表示します。

| 表示 | 状態 |
|---|---|
| `state: everything is checked out (not a partial checkout)` | 全部(一括で取ったクローン、または `./get.sh all` の後) |
| `state: only the files at the top` | 直下のファイルだけ(クローンした直後。次は `./get.sh core` か `./get.sh text`) |
| `state: these directories (with their figures):` | 続く一覧のディレクトリを図ごと(`core`・`add` の後) |
| `state: everything but the figures (figs/)` | 図以外のすべて(`text` の後)。続く `with the figures of:` の行は、図も取り出したディレクトリ |
| `state: own patterns` | `git sparse-checkout` で自分で設定した範囲。`text` は使えない(ほかの操作は使える) |

## 4. よくある使い方

- 例題を 1 つ試す: `./get.sh list` で名前を確かめて、`./get.sh add examples/<名前>` を実行します。
- AI エージェントにケースを作らせる: 起動の前に `./get.sh text` を実行しておきます(しなくても、エージェントが
  要る例題を `./get.sh add` で取り出します)。
- 開発に加わる: `./get.sh all` で全部を取り出します(検証ケース・図・文書の検査が手元のファイルを使うため。
  [CONTRIBUTING](../CONTRIBUTING.md))。
- 取り出していないファイルを読む: 一覧は `git ls-tree -r --name-only HEAD`、中身は `git show HEAD:<パス>` で
  読めます(そのファイルだけを取りに行きます)。

## 5. 知っておくこと

- リポジトリの直下の `make install`・`make clean` は、取り出していないディレクトリを飛ばします
  (`skip test/chichibu: not checked out (./get.sh add test/chichibu)` のように 1 行ずつ表示されます。誤りでは
  ありません)。
- `./get.sh update` は、取り出した範囲を保ったまま新しい版に進めます。本体だけ(`core`)を取り出していれば、
  新しい版で増えた本体・文書のディレクトリも取り出します(足すだけで、`add` で足したものはそのまま残ります)。
- ZIP でダウンロードした場合は全部が入っています(git のクローンではないので、`get.sh` は使えません)。

## 6. 表示されるエラー

| 表示 | 意味と対処 |
|---|---|
| `get.sh: no such directory in the repository: …` | その名前のディレクトリがない。`./get.sh list` で名前を確かめる |
| `get.sh: Git … cannot do partial checkouts (2.26 or later is needed).` | Git が古い。インストールガイドの 1 章のとおりに一括で取る |
| `get.sh: not inside a git clone (…)` | git のクローンの外にある(ZIP を展開したディレクトリなど)。ZIP には全部が入っているので、`get.sh` は要らない |
| `get.sh: the update stopped (…)` | 更新が止まった(何も変わっていない)。手元で書き換えたファイルがあるときなので、[インストールガイドの 8.5](install.md#85-手元で書き換えたファイルがあるとき) へ |
| `get.sh: the checkout uses its own patterns (…)` | 自分で設定した範囲で `text` を実行した。範囲は `git sparse-checkout` で直接設定する |
