#!/usr/bin/env python3
"""設定例(List_samples)・検証ケースと例題の一覧(test/README・examples/README)・チュートリアルの詳説ページの表の一貫性検査。
Python 標準ライブラリのみ。

  python3 tools/consistency/check.py [--root DIR] [samples] [tests] [guide] [toc] [imports] [cicases] [lengths]
                                     [usecases] [validation] [emphasis] [testfigs] [math] [dates] [deps] [omp]
                                     [pagetoc] [anchors] [tables] [footnotes] [ascii] [console] [counts] [nmlfile]
                                     [glossary]
                                     (省略時はすべて)

samples: examples/List_samples/list_*.txt と英語ミラー en/list_*.txt の各グループ(`&名前` から
  `/` の行まで。名前の末尾の `_数字` は同じグループの別の例で、その名前の namelist が src に
  なければ外して照合する)の代入を、src/*.f90 の namelist 宣言と照合する。代入として読むのは、
  有効な行 `名前 = 値` と、コメントアウトした例 `!名前 = 値`(! の直後に名前)だけ。! の後に
  空白がある行は説明文として読まない(「E = …」のような式の説明を代入と取り違えないため)。
  1. グループが src の namelist にある
  2. 代入の名前がそのグループに宣言されている(綴りの誤り・廃止したパラメータの検出。廃止して指定の検出の
     ためだけに namelist に残すパラメータ REMOVED(developer.md §103)は宣言に数えず、書かれていたら報告する)
  3. 日英の組で (グループ, 名前, 添字, 値, 有効/コメント) の並びが一致する(設定例はコメントだけを
     訳し、値・識別子・有効状態を保つ規約。docs/multilingual.md)
  参考に、どの設定例にも現れないパラメータの数をグループ別に表示する(失敗にはしない。説明文の
  中の例も「現れた」に数える)。
tests: test/README.md(英語版 test/README.en.md)のケース一覧の表を test/ のディレクトリと照合する。
  1. test/ の各ディレクトリ(Scripts を除く)が表に 1 行ずつあり、表の各行のディレクトリが存在する
  2. 英語版の表が同じディレクトリを同じ順に並べる
  3. 「検証」の列(表の最後の列)に ref と書くのは reference/ を持つケースだけで、reference/ を
     持つケースには ref と書く
guide: docs/tutorial.md(英語版 docs/en/tutorial.md)の「分野(章ページ) | 詳説ページ」の表を、
  docs/users_guide.md(英語版)の目次(最初の水平線まで)で章の下に字下げして並ぶ詳説ページと照合する。
  1. 目次の詳説ページが表に 1 回ずつあり、表の詳説ページが目次にある
  2. 表の行の左の列に、その詳説ページの目次での親の章がある
toc: ユーザーガイド(docs/users_guide.md と英語版)の目次(見出し「## 目次」・"## Table of contents" から最初の水平線まで)の
  各行の説明を調べる(章の行は章で設定できる機能・扱う現象を、解説の行はページの主な話題を短く並べ、古くなる値や経緯を
  書かない規約。developer.md §35.38)。第I部の節へのリンク(#…)の行は調べない。
  1. リンクの後(namelist などの括弧があればその後)に、区切りの — と説明がある(英語版も -- や - を使わない)
  2. 説明の見える字数(リンクは表示の文字だけ)が上限 TOC_LIMITS 以下(章の行と、字下げした解説の行で別。英語版は約 3.5 倍)
  3. 入門と中級〜上級の印は、解説の行の末尾の「(入門)」「(中級〜上級)」(英語版 "(primer)"・"(intermediate to
     advanced)")だけ。親の章名を添えた「(…の補足)」や、章の行の印は誤り(TOC_MARK_WORDS の語を印の外に書かない)
  4. 既定値・件数・経緯・「結果が変わった変更」・「既定値の根拠」を書かない(TOC_BANNED の形。値は各ページ、変遷は
     各章の表、根拠はどの解説ページにもある)。件数は、全パラメータ索引の行の「全 N パラメータ」だけを書く
     (TOC_CHECKED_COUNT。tools/params_index/check.py が索引の行数と照合するので古くならない。§35.1)
imports: 毎 push の CI(.github/workflows/ci.yml の `for c in …` の一覧)と夜間(nightly.yml の REF_CASES・VERIFY_CASES・
  VERIFY_MPI_CASES・FAST_CASES・REST_REF_CASES・REST_CASES_<n>)で回すケースの Run.sh・Run_MPI.sh が実行する Python(呼ぶ
  スクリプト、`python3 -c` の文字列、`python3 - <<EOF` のヒアドキュメント)と、そこから読む同じディレクトリのモジュールの
  import を調べる。
  1. 読むモジュールは Python の標準ライブラリ(sys.stdlib_module_names)か、同じディレクトリのモジュールに限る
     (ランナーには numpy などがない。developer.md §10)。ImportError を捕まえる try の中の import は数えない。
     残りのケースの一覧(REST_LIST の形の名前。そのジョブは numpy を入れる)だけにあるケースは、REST_IMPORTS の
     モジュール(numpy)も読んでよい。ほかの一覧のケースと共有するモジュールは、厳しい方の決まりで調べる
  シェルのコメント行とヒアドキュメントの中に書かれたファイル名は、実行するスクリプトに数えない。
  Python 3.10 より前の Python では調べない(参考として表示し、失敗にはしない)。
cicases: 検証ケース(test/ の各ディレクトリ。Scripts を除く)のうち Run.sh を持つものが、どれも CI で回ることを調べる
  (手元で回すだけのケースを置かない規約。developer.md §10)。調べないケースの一覧は置かない。
  1. Run.sh を持つケースが、ci.yml の `for c in …` の一覧、nightly.yml の一覧(NIGHTLY_LISTS)、ワークフローの
     `cd test/<ケース>` の手順(BMI のジョブ)のどれかにある
  2. 残りのケースの一覧(REST_LIST の形の名前)のケースは、ほかの一覧になく、残りの一覧の 1 つに 1 回だけある
     (残りの一覧は、ほかのジョブが回さないケースを、numpy を入れたジョブで 1 回だけ回すためのもの)
lengths: 検証ケースの一覧(test/README.md)と例題の一覧(examples/README.md)の表(英語版も)の「内容」の列が、
  上限 INDEX_LIMITS の字数以下であること(1 文の要約にし、細部は各ケースの README に置く規約。developer.md §35.7)。
  末尾に添えた開発記録の §の括弧(「(§110・§114)」など)は数えない。上限は日本語が目安の上端、英語版はその約 4 倍。
  他モデルとの比較(docs/comparison.md と英語版)の 2 つの表(提供形態・プロセスカバレッジ。見出しの行で見分ける)は、
  列ごとの見える字数(リンクは表示の文字だけ)が上限 COMPARISON_LIMITS 以下で、各行のセルの数が見出しと同じであること
  (セルには要点だけを書き、細部は末尾の出典と補足・ユーザーガイドの章・§3 に置く規約。developer.md §35.18・§193.2)。
  英語版は約 3 倍。
usecases: 用途集(docs/users_guide/usecases.md と英語版)と、ユーザーガイド第I部の「やりたいことから引く」の表
  (docs/users_guide.md と英語版)の書き方を調べる(用途集は、分野ごとの索引の表と、表の下の要点の項目で書く規約。
  developer.md §35.12・§35.13)。
  1. 表は「現象 | 使う章 | 例題・検証」の 3 列だけ(未対応の現象も同じ表の行にする)
  2. 現象の列は、要点の項目 `<a id="uc-…"></a>**名前**` への 1 つのリンク。項目はどれも、それを置いた節の表の行から
     リンクされる(ほかの節の行が同じ項目にリンクしてもよい。同じ表の 2 行が同じ項目にリンクするのは誤り)。id は重複
     しない。項目は箇条(`- `)と字下げした続きの行だけで、箇条は 1〜UC_MAX_BULLETS 個。ページの中の #uc-… のリンクは
     どれも項目を指す
  3. 使う章の列は章へのリンクを含むか、未対応の現象なら UC_UNSUPPORTED(「未対応」)。未対応の行は例題・検証が — で、
     表の末尾(対応する行の後)に置く
  4. 例題・検証の列は、例題・検証ケースへのリンクを 1 行に 1 つ(<br> で区切る)か —(横に並べると列が広がり、現象の列が
     狭くなる)
  5. セル・例題の各行・要点の箇条の見える字数(リンクは表示の文字だけ)が上限 UC_LIMITS 以下。英語版は約 3 倍
  6. 英語版が同じ uc-… の行(未対応かどうかも)を同じ順に並べ、各行の章と例題のリンク先(ファイル)が日本語版と同じ
  7. 第I部の表は GUIDE_TASK_ROWS 行以下。用途集へリンクする行(users_guide/usecases.md#uc-…)の現象名と使う章の列は、
     用途集の同じ項目へリンクする対応済みの行のどれかと同じ(リンク先はリポジトリの根からのパスで比べる)で、日英で同じ
     行を同じ順に並べる
validation: 検証の一覧(docs/validation.md と英語版)を調べる(何と比べて、どこまで合い、どこが合わないかを、分野の節ごとに
  2 つの表で示し、比べていないケースも隠さずに挙げる規約。developer.md §215)。
  1. すべての検証ケース(test/ の README を持つディレクトリ。Scripts を除く)と例題(examples/ の README を持つディレクトリ。
     List_samples を除く。VAL_GROUPS のディレクトリは、その下のケース)が、分野の節(番号付きの ##)の表か、「理論とも
     計測とも比べていないもの」の一覧のどちらかにある(両方にあるのは誤り。表の行は複数あってよく、一覧には 1 回だけ)
  2. 分野の節には、見出し VAL_HEADINGS の 1 つ目(解析解・理論)と 2 つ目(実験・現地観測)がこの順にあり、その下に
     VAL_TABLES の形の表か、比べたものがない理由の文がある。3 つ目(比べていないもの)は、載せるケースのある分野に置く
  3. 表のセルに空・— ・「なし」がない(特に「合わない所」。合わない所を書かない比較は載せない)。ケースの列は、ケースの
     ページへのリンクを 1 行に 1 つ(<br> で区切る)並べ、表示の文字はケースの名前にする。一覧の項目は「- [ケース](リンク)
     — 説明」。リンク先のページがある(英語版はケースの en/ のページ)
  4. セルと一覧の説明の見える字数が上限 VAL_LIMITS 以下(細部は各ケースの README に置く)。英語版は約 2.5〜3 倍
  5. 「分野ごとのまとめ」の表が、分野の節を順に 1 行ずつ並べる
  6. 英語版が、同じ分野の節に同じケースの行を同じ順に並べる
emphasis: リポジトリの Markdown(git の管理下の *.md。git がなければ --root 以下の *.md)で、太字の `**…**` が太字に
  ならない組を探す。CommonMark では、区切りの ** の内側の端が句読点(括弧・かぎ括弧・句点など)で、外側が文字のとき、その **
  は開きにも閉じにもならず、記号がそのまま表示される(「**▶(再生)**を押す」「**…「時間刻み」**です」など。日本語の文で
  起きやすい)。句読点には ASCII の記号と Unicode の P(句読点)を数え、CommonMark 0.31 が加えた S(記号)を数えても太字に
  なることを求める(GitHub の cmark-gfm は P だけを数える)。対にならない ** も報告する。そうした組は `<strong>…</strong>` で書く
  (developer.md §35.11)。コードブロック・コードスパン・HTML のコメントの中、\\* と、*** だけの区切り線は調べない。
testfigs: 検証ケース(test/ の各ディレクトリ。Scripts を除く)の README の図を調べる(何をどんな配置で確かめ、結果がどうだったかを
  人が図で読めるようにする規約。developer.md §35.19)。全ケースを調べ、調べないケースの一覧は置かない(developer.md §35.20)。
  1. README.md と英語版 en/README.md がある
  2. README.md が埋め込む画像は、どれもケースの figs/ にあり、配置図 figs/setup*(.svg・.webp。旧来の .png)と、それ以外の
     図(結果)を 1 枚以上含む(図の形式は developer.md §34.10。tools/figs/check.py が調べる)
  3. en/README.md は、同じ名前の図を en/figs/ から埋め込む(文字を英語にした図)
  4. 図のファイル名が、ケースの *.py(図を描くスクリプト)のどれかに書いてある
math: 利用者向けの Markdown(内部の作業記録 docs/developer/・docs/handoff/・docs/*_plan.md・docs/*_design.md を除く)の
  数式の書き方を調べる(GitHub が描画できる形だけを使う規約。developer.md §34.2)。コードブロック・コードスパン・HTML の
  コメントの中は数式として読まない。
  1. `$$ … $$` と素の `$ … $` を使わない(ブロックは ```math のフェンス、インラインは $`…`$。ドル記号そのものは \\$)
  2. インラインの $`…`$ は 1 行に収め、`$ で閉じる
  3. ```math のフェンスを字下げしない(箇条の項目の中では数式にならない。式を置く項目は太字の見出しの段落に書く。
     developer.md §35.20)
  4. 数式の中で \\operatorname を使わない(GitHub が許可しないマクロで、式全体が描画されない。\\mathrm を使う)
  5. 表の行のインライン数式の中で | を使わない(セルの区切りになる。\\lvert・\\rvert、ノルムは \\Vert を使う)
  6. 見出し(# で始める行)にインラインの数式 $`…`$ を書かない(見出しの id を、GitHub は数式の文字を残して作り、
     VS Code は数式を落として作るので、見出しへのリンクがどちらかで切れる。記号は θ のような文字か言葉で書き、
     式は本文に置く)
dates: ユーザーガイド(目次 docs/users_guide.md と docs/users_guide/*.md。英語版も)の本文に日付(YYYY-MM-DD)を書かない
  (本文は今の版の挙動を現在形で書き、結果を変えた変更は日付とともに、章ごとの「結果が変わった変更(以前の版と比べるとき)」
  の表に置く規約。developer.md §35.36)。調べないのは、見出しに「結果が変わった変更」・"Changes that altered results" を
  含む節(より深い見出しの小節を含み、同じか浅い次の見出しまで)、脚注の定義の行(文献の日付)、コードブロック・
  コードスパン・HTML のコメントの中。
deps: src/Makefile の依存行を src/*.f90 の use 文と照合する(依存行には、そのファイルが use する自前モジュールを
  すべて列挙する規約。漏れは逐次の make では表に出ず、make -j で .mod が見つからないエラーになる。developer.md §3)。
  自前モジュールは src/*.f90 のどれかが定義するモジュール。並列層 m_parallel は MODE で実装のファイルが替わるので、
  依存行には $(PAR_OBJ) と書く。サブモジュールは親のモジュールを定義するファイルに依存する。
  1. 各ファイルが use する自前モジュール(とサブモジュールの親)のオブジェクトが、そのファイルの依存行にある
  2. 依存行に、そのファイルが use しないオブジェクトがない(use を外したら依存行からも外す。間接の依存は、依存先の
     依存行が運ぶので書かない)
  3. 依存行のターゲットと依存先に対応する .f90 が src/ にあり、自前モジュールを定義するファイルは 1 つだけ
  use 文は行の先頭(または `;` の後)の `use 名前`・`use :: 名前`・`use, non_intrinsic :: 名前` を読み、
  `use, intrinsic ::` と、src/ にないモジュール(omp_lib・mpi_f08 など)は数えない。文字列定数とコメントの中は読まない。
omp: OpenMP の parallel 構文(src/・utils/・bmi/ の *.f90 の `!$omp parallel`・`!$omp parallel do`)のデータ共有属性の
  書き方を調べる(共有・私有をすべての変数に明示し、private の書き漏れをコンパイルエラーにする規約。developer.md §8.2)。
  1. 構文の指示行に default(none) がある
  2. 構文を `!$omp end parallel`・`!$omp end parallel do` で閉じ、入れ子にしない(検査は構文の範囲を end の指示行から読む)
  3. shared(...) に載せた名前を、構文の中で `名前 = …`(添字・成分のない代入。ポインタ代入を含む)の左辺と DO 変数に
     しない(すべてのスレッドが同じ変数に書く競合になる。private か reduction に載せる)。`if (…) 名前 = …` の形も読む。
     critical・single・master・masked のブロックの中と、atomic の直後の文は数えない。直していない既知の箇所
     OMP_SHARED_WRITE_PENDING は報告しない(一覧は減る向きにだけ変わる。書き込みがなくなった名前が一覧に残って
     いたら報告する)
  4. shared に載せた組み込み型のスカラー(配列・派生型でない変数。宣言を手続き・親の手続き・モジュールの順に引き、
     ない名前は use するモジュールの宣言から引く)を、構文の中の call 文と関数の参照の実引数(添字・成分のない名前。
     キーワード引数を含む)にして、intent(in)・value でない仮引数に渡さない(手続きが書けば、すべてのスレッドが同じ
     変数に書く競合になる。developer.md §8.1)。呼び出し先は src/・utils/・bmi/ の定義から、通常の名前・総称名・
     型束縛手続き(渡す実体の仮引数を除いて数える)・手続きポインタの成分の型の名前で引き、出力の引数を持つ
     組み込みのサブルーチン(random_number など)も読む。OpenMP の実行時の手続き omp_* は数えない。呼び出し先の
     定義も型も分からないときは、確かめられないとして報告する。critical などの中は 3 と同じく数えない
  配列の要素への書き込みの重なりと、派生型の変数を出力引数に渡して書く形は、この検査では見つからない。
pagetoc: ユーザーガイドの章・解説のページ(docs/users_guide/*.md と英語版。目次 users_guide.md を除く)、docs 直下の文書
  (docs/*.md と docs/en/*.md。目次のページと内部の作業記録 PAGETOC_NOT・MATH_INTERNAL を除く)と、例題・
  検証ケース・チュートリアルのケースの中のページ(examples/・test/・tutorials/ の下のフォルダーにある *.md。en/ の英語版と、
  examples/benchmark/<ケース>/ のような深いフォルダーのページも含み、直下の一覧のページを除く)のページ内の目次を調べる
  (各ページの最初に、## の見出しへのリンクを並べる規約。developer.md §174)。
  目次に載せるのは ## の見出しのうち PAGETOC_SKIP(参考文献・References)以外で、それが PAGETOC_MIN 個以上ある
  ページを調べる。
  1. 最初の ## の見出しより前に、PAGETOC_LABEL の行(「**目次**」、英語版は「**Contents**」)が 1 つだけある
  2. その次の行が空行で、続く空行までの行が、ページの ## の見出しを順に 1 行ずつ並べたもの: 番号付きの見出し
     「## N. 文」は「N. [文](#id)」、番号のない見出しは「- [文](#id)」(id は GitHub が見出しに付ける形)
  違うときは、最初に違う行に、あるべき行を示す。目次の位置(導入の段落の後、例・図・表より前)は調べない。
anchors: 利用者向けの Markdown(math と同じ範囲。内部の作業記録を除く)の、見出しを指すリンク(リンク先に #… がある
  もの)を調べる(見出しの書き換えでリンクが黙って切れないようにする。developer.md §174)。コードブロック・コード
  スパン・HTML のコメントの中は読まず、http: などの外部のリンクは調べない。
  1. リンク先のファイルがある(リポジトリの中)
  2. リンク先が Markdown なら、#… がそのファイルの見出しの id(GitHub と同じ形。同じ id の 2 つ目からは -1・-2 …)か
     `<a id="…">`・`<a name="…">` の名前(%xx は戻して比べる)。見出しは # で始める形(ATX)だけを読む
tables: リポジトリの Markdown(emphasis と同じ範囲。内部の作業記録も含む)の表の書き方を調べる(developer.md §178)。
  GitHub(GFM)は、行の先頭と末尾の | を 1 つずつ外し、\\ の付かない | でセルを分ける。分けるのはインラインの解釈より
  前なので、コードスパン・数式の中の | でも分かれる(セルの中の | は \\| と書く。数式では \\lvert・\\rvert)。表は空行
  (かほかのブロックの始まり)まで続き、空行なしで続けた文の行は表の行に取り込まれる。区切り行(|---|)の直前の | を
  含む行を見出しの行、続く | を含む行を本文の行として読む(箇条・引用の中の表は字下げと > を外して読む)。コード
  ブロックの中は読まない。
  1. 見出しの行のセルの数が区切り行と同じ(違うと表にならず、行がそのまま文として表示される)
  2. 本文の行のセルの数が区切り行と同じ(多いセルは表示されない。少ない行は空のセルで埋まるが、書き漏れで列がずれる)
  3. 表の後に空行(引用の中では > だけの行)を置く(| を含まない行が表の直後に来たら誤り。箇条・見出しなどの始まる
     行では表は終わるが、規則を単純にするため同じく空行を求める)。ファイルの終わりで終わる表はよい
footnotes: リポジトリの Markdown(emphasis と同じ範囲。内部の作業記録も含む)で、脚注の参照 `[^key]` の直後に空白なしで
  `(` が続く箇所を探す。`[^key](…)` はインラインのリンクの形なので、括弧の中に空白がないとリンクになって脚注が消える
  (空白があればリンクにならないが、括弧の中を書き換えると壊れる)。脚注は括弧書きの後ろに置くか、括弧書きを文の別の
  場所へ移す(developer.md §34.2・§34.22)。コードブロック・コードスパン・HTML のコメントの中と、\\[ で始まるものは
  調べない。
ascii: リポジトリの Fortran のソース(git の管理下の *.f90・*.F90。git がなければ --root 以下)で、コメントの外に
  ASCII 以外の文字を書かない(実行時メッセージは英語 1 行・ASCII だけ。developer.md §4.1。テストのプログラムの表示も
  英語。§34.2。日本語はコメントにだけ書く。developer.md §4.6)。行ごとに最初の 1 文字を報告する。
  1. 文字定数(メッセージ・書式・ファイル名・出力の見出し)の中に ASCII 以外の文字がない
  2. 文字定数とコメントの外(文)に ASCII 以外の文字がない(コンパイラも誤りにする。検査の読み違いの検出も兼ねる)
  文字定数の中の ! はコメントの始まりとして読まず、'' と "" は引用符そのものとして読む。文字定数の中で行末の & で
  続けた行は、次のコメントでない行の先頭の &(なければ行頭)の後から文字定数が続く。!$ で始まる行(OpenMP の指示と
  条件付きコンパイルの行)は !$ の後を文として読む。
console: リポジトリのシェル・Python のスクリプト(git の管理下の *.sh・*.py。git がなければ --root 以下)が端末に出す文に
  日本語(仮名・漢字・CJK の句読点・全角形)を書かない(テスト・実行スクリプトの表示は英語。developer.md §34.2。°・Δ・
  m³・±・× などの記号はよい。コメントと docstring は日本語でよい。developer.md §4.7)。行ごとに最初の 1 文字を報告する。
  docstring を使い方の表示に使うもの(print(__doc__)・argparse の description=__doc__ など)は表示として読む。
  1. Python: 端末に出す呼び出し(print(file= にファイルを渡すものを除く)・input・exit・quit・SystemExit・pprint・
     sys.exit・sys.stdout.write・sys.stderr.write・warnings.warn・<名前>.error(argparse の parser.error)、argparse の
     help・description・epilog・usage・title、raise の式・assert のメッセージ)の引数の中の文字定数(比較と添字の中を
     除く)と、そこへ届く文字定数。変数への代入・関数の引数(関数の中で表示するなら、すべての呼び出し側の引数)と
     戻り値・リストや辞書への追加(append・extend・d[k] = v など)・for の変数・添字の道筋(NAMES[k][1] なら組の
     2 番目だけ)・dict.get・文字列のメソッド(format・join など)をたどる(10 段まで。名前だけの呼び出しは関数に、
     属性の呼び出しはメソッドに結びつける)。図の文字(タイトル・軸・凡例。日英の組)とファイルに書く文は読まない。
  2. シェル: コメントの外の日本語(echo・printf の文、関数・コマンドへの引数など)。標準出力をファイルへ向ける
     コマンド(> と >>。/dev/stdout などを除く。パイプの後のコマンドがファイルへ向けるものも。間に tee を挟むものは
     表示)・sed -i・perl -i は読まない。行末の \\ で続けた行は 1 つのコマンドとして読み、case のラベル(x))・先頭の
     予約語・代入は飛ばす。ヒアドキュメントは、ファイルへ向けない cat <<EOF の本文を表示として、python3 - <<EOF の
     本文を 1. の規則で読む。
  呼び出し側が標準出力をファイルへ向けるデータ(パラメータファイルを書き出す生成スクリプトの print)は、その print(・
  sys.stdout.write( の始まる行、またはシェルのコマンドの行に `# stdout=file` と書いて外す(利用者へのメッセージには
  使わない)。
counts: README(README.ja.md と英語版 README.md)の「ENCflow を選ぶ理由」に書いた例題の数を、examples/ と照合する(例題が
  増えても README の数は直し忘れやすい。developer.md §193.22)。例題は examples/ の README.md を持つディレクトリ
  (List_samples を除く)で、その数を一の位で四捨五入した数を、EXAMPLE_COUNT の文(「例題が約 N 題」・"about N explained
  examples")に書く。文が見つからないとき(言い回しを変えたとき)も報告する。文は途中で折り返してよい。
nmlfile: 設定ファイル(namelist)を読む Fortran(src/・utils/・bmi/ の *.f90 の `read(…, nml=名前, …)`)が、それを開く
  モジュール m_nmlfile を use しているかを調べる(open を直接書くと、最後の行が改行で終わらない設定ファイルで、任意の
  グループが黙って無視される。developer.md §4.8)。自分で書く namelist(`write(…, nml=名前)`。再開データの見出し)は数えない。
  src/list_*.f90 は namelist を読むだけのモジュール(§12)なので、`open(` の文が 1 つでもあれば報告する(use していても、
  別の手続きに open を直接書けば同じことが起きる)。m_nmlfile は、表(NML_TABLE の `t_group("名前", "fn_*")`)にない名前の
  グループが書いてある設定ファイルで止まるので、読むグループが全部その表にあること、表に読む所のない名前がない
  こと(前の版の名前 NML_OLD を除く)、表の fn_* が &list_sysparam の変数で、そのグループを読む所が開くファイル
  (`nmlfile_open(un, p%fn_*, …)`)と同じことも調べる(§276)。読みに `iomsg=` がないものも報告する(つづりを間違えた変数の
  名前が、エラーに出ない)。
glossary: 用語集(docs/glossary.md と英語版)の書き方と、文書の言葉が用語集に合っているかを調べる(言葉は用語集の用語に
  そろえ、用語を足すときは日英に 1 行ずつ足す規約。developer.md §280)。
  1. 表は GLOSSARY_HEADER の 5 列で、ほかの言い方のほかに空のセルがない。意味の見える字数が上限 GLOSSARY_LIMITS 以下
  2. 日英で、節ごとの表の行が同じ数・同じ並びで、日本語版の (用語, 英語) が英語版の (Japanese, Term) と同じ
  3. 同じ用語(「、」・英語版は ", " で分けた 1 つずつ)が 2 回出ない。使わない言葉が、どの行の用語でもない
  4. 「使わない:」(英語版は "avoid:")の言葉が、利用者向けのファイル(GLOSSARY_FILES。Markdown・設定例などの *.txt・
     *.py・SVG の図の文字)と、Fortran のソース(*.f90。コメントと表示の文)にない。GLOSSARY_SKIP の内部の作業記録・tools・reference・
     用語集は見ない。どちらの言葉も、日英の両方のファイルで探し、途中で折り返したものも読む
     - 括弧にコードを添えた言葉(限界水深(`dd`))は、同じ行に dd があるときだけ数える(限界流の限界水深は正しい言葉)。
       Fortran は大文字と小文字を区別しないので、DD も dd と同じに読む
     - 漢字で始まる言葉は、前に漢字が続くとき(移動限界水深・本川のセル)は長い言葉の一部として数えない。英語の言葉も、
       前後に文字か - が続くとき(main-river cells)は数えない
     - その行の用語が前後 GLOSSARY_NEAR 字以内にあるとき(「格子幅(格子間隔)」のような言いかえの説明)は数えない
     - 脚注の定義の行(文献の題名)・URL・リンク先は読まない
不一致があれば行ごとに報告して終了コード 1。索引・文書を生成・変更はしない(developer.md §35.1)。
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
import difflib
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import unicodedata
from urllib.parse import unquote

SAMPLES = "examples/List_samples"
TEST_DIR = "test"
TEST_README = {"ja": "test/README.md", "en": "test/README.en.md"}
EXCLUDE_GROUPS = {"save_info", "wavefield_info"}   # 再開ヘッダ(利用者パラメータでない)
# 廃止したパラメータ (グループ, 名前)。namelist には指定を検出して案内付きで停止させるためだけに残すので、
# 宣言に数えず、設定例に書かれていたら誤りとする(developer.md §103)。tools/params_index/check.py にも同じ集合がある
REMOVED = {("list_sysparam", "fn_reservoir")}
EXCLUDE_TEST_DIRS = {"Scripts"}
GUIDE = {"ja": "docs/users_guide.md", "en": "docs/en/users_guide.md"}
TUTORIAL = {"ja": "docs/tutorial.md", "en": "docs/en/tutorial.md"}
TUTORIAL_HEADER = {"ja": "| 分野(章ページ) | 詳説ページ |", "en": "| Field (chapter page) | Explanation pages |"}

NAMELIST = re.compile(r"^\s*namelist\s*/\s*(\w+)\s*/\s*(.*)$", re.I)
HEADER = re.compile(r"^\s*&(\w+)")
ASSIGN = re.compile(r"^\s*(!?)([A-Za-z]\w*)\s*(\([^)]*\))?\s*=(?!=)\s*([^!]*)")
MENTION = re.compile(r"^\s*!*\s*([A-Za-z]\w*)\s*(?:\([^)]*\))?\s*=(?!=)")
ROW = re.compile(r"^\|\s*\[([^\]/]+)/?\]\([^)]*\)\s*\|.*\|\s*([^|]*?)\s*\|\s*$")
REF = re.compile(r"\bref\b")
TOC_CHAPTER = re.compile(r"^- \[[^\]]*\]\((users_guide/[\w.-]+\.md)\)")
# 目次の行の説明(developer.md §35.38)。見える字数の上限は章の行と字下げした解説の行で別。英語版は約 3.5 倍
TOC_HEADING = {"ja": "## 目次", "en": "## Table of contents"}
TOC_LIMITS = {"ja": {"chapter": 50, "explanation": 60}, "en": {"chapter": 175, "explanation": 210}}
TOC_ENTRY = re.compile(r"^( *)- \[[^\]]*\]\(([^)\s]+)\)(.*)$")
TOC_REST = re.compile(r"^(?:\s*[((][^—]*?[))])?\s*—\s+(.+?)(?:\s*<details>.*)?$")
TOC_MARKS = {"ja": ("(入門)", "(中級〜上級)"), "en": ("(primer)", "(intermediate to advanced)")}
TOC_MARK_WORDS = {"ja": re.compile(r"入門|中級|上級|補足"),
                  "en": re.compile(r"\b(?:primer|intermediate|advanced|supplement)\b", re.I)}
TOC_BANNED = {"ja": re.compile(r"既定\s*[0-9]|既定が|経緯(?!度)|以前の|結果が変わった|既定値の根拠|全\s*[0-9]"),
              "en": re.compile(r"\bdefault\s*[0-9]|\bdefault (?:of|is|was|became)\b|came to be|\bearlier\b|"
                               r"changes that altered|basis of the defaults|\ball\s+[0-9]", re.I)}
# 書いてよい件数: リンク先ごとの形。全パラメータ索引の行の数は tools/params_index/check.py が索引の行数と照合する(§35.1)
TOC_CHECKED_COUNT = {"users_guide/params_index.md": {"ja": re.compile(r"全\s*\d+\s*パラメータ"),
                                                     "en": re.compile(r"\ball\s+\d+\s+parameter", re.I)}}
TOC_SUB = re.compile(r"^ {2,4}- \[[^\]]*\]\((users_guide/[\w.-]+\.md)\)")
GUIDE_LINK = re.compile(r"\]\((users_guide/[\w.-]+\.md)\)")
CI_WORKFLOW = ".github/workflows/ci.yml"
NIGHTLY_WORKFLOW = ".github/workflows/nightly.yml"
NIGHTLY_LISTS = ("REF_CASES", "VERIFY_CASES", "VERIFY_MPI_CASES", "FAST_CASES", "REST_REF_CASES", r"REST_CASES_\d+")
# ほかのジョブが回さない残りのケースの一覧(そのジョブは numpy を入れる。developer.md §10)
REST_LIST = re.compile(r"REST_(?:REF_CASES|CASES_\d+)")
REST_IMPORTS = frozenset({"numpy"})   # 残りのケースの判定が読んでよい、標準ライブラリにないモジュール
RUN_SCRIPTS = ("Run.sh", "Run_MPI.sh")
CASE_LOOP = re.compile(r"for c in ([^;$\n]+); do")
ENV_LIST = re.compile(r"^[ \t]+(" + "|".join(NIGHTLY_LISTS) + r"):[ \t]*(.*?)[ \t]*$", re.M)
WORKFLOW_CD = re.compile(r"\bcd\s+[\"']?test/([\w.-]+)")   # ワークフローの手順がケースへ移る cd(BMI のジョブ)
PY_REF = re.compile(r"[\w./-]*\.py\b")
PY_INLINE = re.compile(r"""\bpython3?\s+-c\s+(?:"([^"]*)"|'([^']*)')""")
HEREDOC = re.compile(r"(?<!<)<<(-?)(?!<)\s*(['\"]?)([A-Za-z_]\w*)\2")
PY_HEREDOC_CMD = re.compile(r"\bpython3?\s+-\s*(?:\|\||&&|;|$|<<|\s)")
IMPORT_ERRORS = {"ImportError", "ModuleNotFoundError", "Exception", "BaseException"}
# 一覧の表の「内容」の列の字数の上限(末尾の §の括弧を除く。developer.md §35.7)
INDEX_LIMITS = {"test/README.md": 80, "test/README.en.md": 300,
                "examples/README.md": 60, "examples/README.en.md": 240}
INDEX_ROW = re.compile(r"^\|\s*\[([^\]/]+)/?\]\([^)]*\)\s*\|([^|]*)\|")
TRAILING_SECTIONS = re.compile(r"[((](?:developer\.md )?§[^()()]*[))]$")
# README に書く例題の数の文。N は例題の数を EXAMPLE_ROUND の単位に四捨五入した数(developer.md §193.22)
EXAMPLE_COUNT = {"README.ja.md": re.compile(r"例題が\s*約\s*(\d+)\s*題"),
                 "README.md": re.compile(r"\babout\s+(\d+)\s+explained\s+examples\b")}
EXAMPLE_ROUND = 10
# 他モデルとの比較の 2 つの表(提供形態・プロセスカバレッジ)の列ごとの見える字数の上限(リンクは表示の文字だけ数える)。
# 表は見出しの行で見分ける。英語版は約 3 倍(developer.md §35.18)
COMPARISON = {"ja": "docs/comparison.md", "en": "docs/en/comparison.md"}
COMPARISON_LIMITS = {
    "ja": {"| モデル | 開発元 | 費用 | コード | 備考 |": (30, 30, 10, 30, 60),
           "| プロセス | ENCflow | 同等以上を持つ代表 | 備考 |": (30, 60, 60, 80)},
    "en": {"| Model | Developer | Cost | Code | Notes |": (90, 90, 30, 90, 180),
           "| Process | ENCflow | Representatives with equal or better coverage | Notes |": (90, 180, 180, 240)},
}
# 用途集の書き方(索引の表と、表の下の要点の項目。developer.md §35.12・§35.13)
USECASES = {"ja": "docs/users_guide/usecases.md", "en": "docs/en/users_guide/usecases.md"}
UC_HEADER = {"ja": "| 現象 | 使う章 | 例題・検証 |", "en": "| Phenomenon | Chapters | Examples and tests |"}
UC_UNSUPPORTED = {"ja": "未対応", "en": "Not supported"}     # 未対応の現象の行の「使う章」
# 見える字数の上限(リンクは表示の文字だけ数える。例題は 1 行 1 つの各行)。英語版は約 3 倍、例題の名前は識別子なので同じ程度
UC_LIMITS = {"ja": {"phenomenon": 30, "chapters": 30, "examples": 40, "bullet": 200},
             "en": {"phenomenon": 90, "chapters": 100, "examples": 45, "bullet": 500}}
UC_MAX_BULLETS = 3
UC_BR = re.compile(r"\s*<br\s*/?>\s*")
UC_ONE_LINK = re.compile(r"^\[[^\]]+\]\([^)\s]+\)$")
GUIDE_TASKS = {"ja": "## やりたいことから引く", "en": "## Finding features by task"}   # 第I部の短い表
GUIDE_TASK_ROWS = 20
UC_ITEM = re.compile(r'^<a id="(uc-[a-z0-9-]+)"></a>\*\*[^*]+\*\*$')
UC_NAME = re.compile(r"^\[([^\]]+)\]\(#(uc-[a-z0-9-]+)\)$")
UC_ANCHOR_LINK = re.compile(r"\]\(#(uc-[a-z0-9-]+)\)")
GUIDE_UC_NAME = re.compile(r"^\[([^\]]+)\]\(users_guide/usecases\.md#(uc-[a-z0-9-]+)\)$")
# 検証の一覧の書き方(分野の節ごとの 2 つの表と、比べていないケースの一覧。developer.md §215)
VALIDATION = {"ja": "docs/validation.md", "en": "docs/en/validation.md"}
VAL_HEADINGS = {"ja": ("解析解・理論と比べる", "実験・現地観測と比べる", "理論とも計測とも比べていないもの"),
                "en": ("Compared with analytical solutions and theory", "Compared with experiments and field observations",
                       "Compared with neither")}
VAL_TABLES = {"ja": ("| 対象 | 比べる相手 | 合い方 | ケース |", "| 対象 | 比べる相手 | 合う所 | 合わない所 | ケース |"),
              "en": ("| Subject | Compared with | Agreement | Cases |",
                     "| Subject | Compared with | What agrees | What does not agree | Cases |")}
VAL_SUMMARY = {"ja": "| 分野 | 解析解・理論 | 実験・現地観測 |",
               "en": "| Field | Analytical solutions and theory | Experiments and field observations |"}
# 見える字数の上限: 1 つ目の表の列・2 つ目の表の列(ケースの列を除く)・比べていないケースの説明
VAL_LIMITS = {"ja": ((30, 50, 90), (30, 50, 90, 110), 60), "en": ((100, 150, 200), (100, 150, 200, 270), 170)}
VAL_BLANK = {"", "—", "-", "なし", "特になし", "None", "none", "N/A"}
VAL_GROUPS = {"examples/benchmark"}              # 下のディレクトリをケースとして数えるもの
VAL_EXCLUDE = {f"{TEST_DIR}/{d}" for d in EXCLUDE_TEST_DIRS} | {SAMPLES}
VAL_ITEM = re.compile(r"^- (\[[^\]]+\]\([^)\s]+\)) — (.+)$")
MD_LINK = re.compile(r"\[([^\]]*)\]\(([^)\s]*)\)")
TABLE_RULE = re.compile(r"\|(?:\s*:?-+:?\s*\|)+")
# 表の行の読み方(GFM。developer.md §178): 字下げと引用の >(箇条・引用の中の表)、区切り行のセル、セルを分ける |
TABLE_LEAD = re.compile(r"^[ \t]*(?:>[ \t]?)*[ \t]*")
TABLE_DELIM_CELL = re.compile(r":?-+:?")
CELL_PIPE = re.compile(r"(?<!\\)\|")
TABLE_PIPE_HINT = ("A | not preceded by \\ splits a cell, also inside a code span or a formula: write \\| "
                   "(\\lvert … \\rvert in a formula) or reword (developer.md §178)")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
STAR_RULE = re.compile(r"^ {0,3}\*(?: *\*){2,} *$")            # *** だけの区切り線
STAR_RUN = re.compile(r"\*{2,}")
ASCII_PUNCT = frozenset("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")
MD_IMAGE = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
FIG_PATH = re.compile(r"^figs/([\w.-]+\.(?:svg|webp|png))$")
MATH_INTERNAL = re.compile(r"^docs/(?:developer/|handoff/|[\w-]+_(?:plan|design)\.md$)")   # 内部の作業記録
ANY_FENCE = re.compile(r"^([ \t]*)(`{3,}|~{3,})(.*)$")
# ユーザーガイドの本文の日付(developer.md §35.36): 調べるページ(目次と、章・解説のページ。日英)と、日付を置く節の見出し
GUIDE_PAGES = re.compile(r"^docs/(?:en/)?users_guide(?:\.md|/[^/]+\.md)$")
GUIDE_DATE = re.compile(r"\b(?:19|20)\d\d-\d\d-\d\d\b")
GUIDE_DATE_TABLE = re.compile(r"結果が変わった変更|Changes that altered results")
ATX_HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]|$)")
FOOTNOTE_DEF = re.compile(r"^ {0,3}\[\^[^\]]+\]:")
FOOTNOTE_PAREN = re.compile(r"(?<!\\)\[\^[^\]\s]+\]\(")         # 脚注の参照の直後の ( (§34.22)
# ページ内の目次と見出しへのリンク(developer.md §174)
# 目次を置くページ: ユーザーガイドの章・解説と docs 直下の文書(PAGETOC_NOT と MATH_INTERNAL を除く)と、例題・検証ケース・
# チュートリアルのケースの中のページ(examples/benchmark/<ケース>/ のような深いフォルダーを含む。直下の一覧のページ
# examples/README.md・tutorials/en/README.md などを除く)
PAGETOC_PAGE = re.compile(r"^(?:docs/(?:en/)?(?:users_guide/)?[^/]+|(?:examples|test|tutorials)/(?!en/)[^/]+/(?:[^/]+/)*[^/]+)\.md$")
# docs 直下で目次を置かない文書: 目次のページ(ユーザーガイド・開発記録・引き継ぎの目次)と、内部の作業記録
# (handoff_gwflow_tani・csdms_registration。計画 *_plan と設計 *_design は MATH_INTERNAL で除く)
PAGETOC_NOT = re.compile(r"^docs/(?:en/)?(?:users_guide|developer|handoff|handoff_gwflow_tani|csdms_registration)\.md$")
PAGETOC_LABEL = {"ja": "**目次**", "en": "**Contents**"}
PAGETOC_SKIP = {"参考文献", "References"}        # 目次に載せない ## の見出し
PAGETOC_MIN = 2                                  # 目次を置くページ: 目次に載せる ## の見出しがこの数以上
HEADING_NUMBER = re.compile(r"^(\d+)\.\s+(.*)$")
ATX_TEXT = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$")
HEADING_MATH = re.compile(r"(?<!\\)\$`")       # インライン数式 $`…`$ の始まり(\$ の後は数えない。コードスパンは伏せて読む)
HTML_ANCHOR = re.compile(r'<a\s+(?:id|name)="([^"]+)"')
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
CODE_SPAN = re.compile(r"(`+)(.+?)\1")
URL_SCHEME = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//)", re.I)
GLOSSARY = {"ja": "docs/glossary.md", "en": "docs/en/glossary.md"}
GLOSSARY_HEADER = {"ja": ["用語", "英語", "意味", "くわしいページ", "ほかの言い方"],
                   "en": ["Term", "Japanese", "Meaning", "Page", "Other names"]}
GLOSSARY_LIMITS = {"ja": 80, "en": 240}          # 意味の列の見える字数
GLOSSARY_SEP = {"ja": "、", "en": ", "}           # 1 つのセルに並べた用語・言葉の区切り
GLOSSARY_AVOID = {"ja": re.compile(r"使わない:\s*(.+)$"), "en": re.compile(r"avoid:\s*(.+)$")}
GLOSSARY_ALSO = {"ja": re.compile(r"同じ意味:\s*(.+?)(?:。使わない:.*)?$"), "en": re.compile(r"also:\s*(.+?)(?:; avoid:.*)?$")}
GLOSSARY_NOTE = re.compile(r"^(.+?)\s*[((]`([^`]+)`[))]$")      # 言葉(`コード`): 同じ行にコードがあるときだけ数える
GLOSSARY_NEAR = 16                                # 用語がこの字数以内にある所は、言いかえの説明とみなす
GLOSSARY_FILES = ("*.md", "*.txt", "*.py", "*.svg", "*.f90")
GLOSSARY_SKIP = re.compile(
    r"^(?:.*/)?reference/|^(?:tools/|\.github/|\.claude/|CLAUDE\.md$|LICENSE|TRADEMARKS)"
    r"|^docs/(?:en/)?(?:glossary\.md$|developer(?:/|\.md$)|handoff|[\w-]+_(?:plan|design)\.md$|csdms_registration\.md$)")
GLOSSARY_WRAP = r"[ \t]*[\n\v][ \t>!#*]*"        # 折り返し(引用の >、コメントの !・# をまたぐ。\v は文字列の中の \n)
SVG_TEXT = re.compile(r"<text\b[^>]*>(.*?)</text>|<!--(.*?)-->|<desc\b[^>]*>(.*?)</desc>", re.S)
KANJI = "\u3005\u4e00-\u9fff"


def text(path: Path) -> str:
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def fortran_statements(source: str):
    """コメントを除き、継続行(& で終わる行。次行の先頭 & も可)を連結した文を順に返す"""
    buf = ""
    for raw in source.split("\n"):
        line = raw.split("!", 1)[0].rstrip()
        if buf:
            line = line.lstrip()
            if line.startswith("&"):
                line = line[1:]
        if line.endswith("&"):
            buf += line[:-1]
            continue
        buf += line
        if buf.strip():
            yield buf
        buf = ""
    if buf.strip():
        yield buf


def namelists(root: Path) -> dict[str, set[str]]:
    groups: dict[str, set[str]] = {}
    for path in sorted((root / "src").glob("*.f90")):
        for st in fortran_statements(text(path)):
            m = NAMELIST.match(st)
            if m and m.group(1).lower() not in EXCLUDE_GROUPS:
                group = m.group(1).lower()
                names = {n.strip().lower() for n in m.group(2).split(",") if n.strip()}
                groups.setdefault(group, set()).update(n for n in names if (group, n) not in REMOVED)
    return groups


def group_of(name: str, groups: dict[str, set[str]]) -> str:
    name = name.lower()
    if name in groups:
        return name
    base = re.sub(r"_\d+$", "", name)
    return base if base in groups else name


def sample_assignments(path: Path, groups: dict[str, set[str]]):
    """(行番号, グループ, 名前, 添字, 値, 有効か) を順に返す。グループの外の行は読まない"""
    out, group = [], None
    for no, line in enumerate(text(path).split("\n"), 1):
        m = HEADER.match(line)
        if m:
            group = group_of(m.group(1), groups)
            continue
        if group is None:
            continue
        if line.strip() == "/":
            group = None
            continue
        m = ASSIGN.match(line)
        if m:
            out.append((no, group, m.group(2).lower(), (m.group(3) or "").replace(" ", ""),
                        " ".join(m.group(4).split()), m.group(1) == ""))
    return out


def check_samples(root: Path) -> tuple[list[str], list[str]]:
    groups = namelists(root)
    errors, notes = [], []
    mentioned: set[str] = set()
    files = sorted((root / SAMPLES).glob("list_*.txt"))
    if not files:
        errors.append(f"{SAMPLES}: list_*.txt not found")
    for ja in files:
        en = ja.parent / "en" / ja.name
        seqs = {}
        for lang, path in (("ja", ja), ("en", en)):
            if not path.exists():
                notes.append(f"{path.relative_to(root)}: no English mirror (not checked)")
                continue
            rel = path.relative_to(root)
            items = sample_assignments(path, groups)
            for no, group, name, _idx, _val, _active in items:
                if group not in groups:
                    errors.append(f"{rel}:{no}: &{group} is not a namelist group in src/*.f90")
                elif (group, name) in REMOVED:
                    errors.append(f"{rel}:{no}: {name} was removed from namelist /{group}/ "
                                  f"(kept in src only to stop the run with guidance)")
                elif name not in groups[group]:
                    errors.append(f"{rel}:{no}: {name} is not declared in namelist /{group}/")
            seqs[lang] = items
            for line in text(path).split("\n"):
                m = MENTION.match(line)
                if m:
                    mentioned.add(m.group(1).lower())
        if len(seqs) == 2:
            a = [x[1:] for x in seqs["ja"]]
            b = [x[1:] for x in seqs["en"]]
            if a != b:
                k = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                where_ja = seqs["ja"][k][0] if k < len(a) else "end"
                where_en = seqs["en"][k][0] if k < len(b) else "end"
                errors.append(f"{ja.relative_to(root)} vs en/{ja.name}: the sequence of assignments "
                              f"(group, name, index, value, active) differs from item {k + 1} "
                              f"(ja line {where_ja}, en line {where_en}; {len(a)} vs {len(b)} items)")
    absent = {g: sorted(n for n in names if n not in mentioned) for g, names in groups.items()}
    total = sum(len(v) for v in absent.values())
    if total:
        detail = ", ".join(f"{g} {len(v)}" for g, v in sorted(absent.items()) if v)
        notes.append(f"info: {total} of {sum(len(v) for v in groups.values())} parameters appear in no "
                     f"settings example ({detail})")
    return errors, notes


def readme_rows(path: Path) -> list[tuple[int, str, str]]:
    rows = []
    for no, line in enumerate(text(path).split("\n"), 1):
        m = ROW.match(line)
        if m:
            rows.append((no, m.group(1), m.group(2)))
    return rows


def check_tests(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    tdir = root / TEST_DIR
    dirs = sorted(d.name for d in tdir.iterdir()
                  if d.is_dir() and d.name not in EXCLUDE_TEST_DIRS and not d.name.startswith((".", "_")))
    rows = {}
    for lang, rel in TEST_README.items():
        path = root / rel
        if not path.exists():
            errors.append(f"{rel}: not found")
            continue
        rows[lang] = readme_rows(path)
    if "ja" not in rows:
        return errors, notes
    names = [r[1] for r in rows["ja"]]
    for name, n in Counter(names).items():
        if n > 1:
            errors.append(f"{TEST_README['ja']}: {name}/ is listed {n} times")
    for name in sorted(set(dirs) - set(names)):
        errors.append(f"{TEST_README['ja']}: test/{name}/ is not listed in the case table")
    for no, name, _v in rows["ja"]:
        if name not in dirs:
            errors.append(f"{TEST_README['ja']}:{no}: {name}/ is listed but test/{name}/ does not exist")
    if "en" in rows:
        en_names = [r[1] for r in rows["en"]]
        if en_names != names:
            k = next((i for i, (x, y) in enumerate(zip(names, en_names)) if x != y), min(len(names), len(en_names)))
            errors.append(f"{TEST_README['en']}: the case table differs from {TEST_README['ja']} from row {k + 1} "
                          f"({len(en_names)} vs {len(names)} rows)")
    for lang, lrows in rows.items():
        for no, name, verify in lrows:
            if name not in dirs:
                continue
            has_ref = (tdir / name / "reference").is_dir()
            says_ref = bool(REF.search(verify))
            if has_ref and not says_ref:
                errors.append(f"{TEST_README[lang]}:{no}: {name}/ has reference/ but the verification column "
                              f"does not say ref ({verify!r})")
            elif says_ref and not has_ref:
                errors.append(f"{TEST_README[lang]}:{no}: {name}/ says ref but has no reference/ ({verify!r})")
    return errors, notes


def guide_explanations(path: Path) -> dict[str, str]:
    """ユーザーガイドの目次(最初の水平線まで)の詳説ページ → 親の章ページ"""
    parent, out = None, {}
    for line in text(path).split("\n"):
        if line.strip() == "---":
            break
        m = TOC_CHAPTER.match(line)
        if m:
            parent = m.group(1)
            continue
        m = TOC_SUB.match(line)
        if m and parent:
            out[m.group(1)] = parent
    return out


def tutorial_rows(path: Path, header: str):
    """チュートリアルの「分野(章ページ) | 詳説ページ」の表 → [(行番号, {章ページ}, [詳説ページ])]。表がなければ None"""
    lines = text(path).split("\n")
    if header not in lines:
        return None
    rows = []
    for i in range(lines.index(header) + 2, len(lines)):
        if not lines[i].startswith("|"):
            break
        cells = lines[i].strip().strip("|").split("|")
        left, right = (cells[0], "|".join(cells[1:])) if len(cells) > 1 else (cells[0], "")
        rows.append((i + 1, set(GUIDE_LINK.findall(left)), GUIDE_LINK.findall(right)))
    return rows


def check_guide(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    for lang in ("ja", "en"):
        guide, tutorial = root / GUIDE[lang], root / TUTORIAL[lang]
        missing = [str(p.relative_to(root)) for p in (guide, tutorial) if not p.exists()]
        if missing:
            errors.append(f"{', '.join(missing)}: not found")
            continue
        toc = guide_explanations(guide)
        rows = tutorial_rows(tutorial, TUTORIAL_HEADER[lang])
        if rows is None:
            errors.append(f"{TUTORIAL[lang]}: the table {TUTORIAL_HEADER[lang]!r} was not found")
            continue
        seen = Counter()
        for no, chapters, pages in rows:
            for page in pages:
                seen[page] += 1
                if page not in toc:
                    errors.append(f"{TUTORIAL[lang]}:{no}: {page} is not an explanation page in the table of "
                                  f"contents of {GUIDE[lang]}")
                elif toc[page] not in chapters:
                    errors.append(f"{TUTORIAL[lang]}:{no}: {page} is under {toc[page]} in {GUIDE[lang]}, "
                                  f"which is not in the left column of this row")
        for page, n in sorted(seen.items()):
            if n > 1:
                errors.append(f"{TUTORIAL[lang]}: {page} is listed {n} times")
        for page in sorted(set(toc) - set(seen)):
            errors.append(f"{TUTORIAL[lang]}: {page} (under {toc[page]} in {GUIDE[lang]}) is missing from the table")
    return errors, notes


def check_toc(root: Path) -> tuple[list[str], list[str]]:
    """ユーザーガイドの目次の行の説明(区切り・字数・入門と中級〜上級の印・書かないもの。developer.md §35.38)"""
    errors, notes = [], []
    for lang, rel in GUIDE.items():
        path = root / rel
        if not path.exists():
            errors.append(f"{rel}: not found")
            continue
        lines = text(path).split("\n")
        if TOC_HEADING[lang] not in lines:
            errors.append(f"{rel}: the heading {TOC_HEADING[lang]!r} was not found")
            continue
        counts = Counter()
        for no in range(lines.index(TOC_HEADING[lang]) + 1, len(lines)):
            line = lines[no]
            if line.strip() == "---":
                break
            m = TOC_ENTRY.match(line)
            if not m or m.group(2).startswith("#"):
                continue
            kind = "explanation" if len(m.group(1)) >= 2 else "chapter"
            counts[kind] += 1
            where = f"{rel}:{no + 1}: {m.group(2)}"
            r = TOC_REST.match(m.group(3))
            if not r:
                errors.append(f"{where}: write the description after the link (and its parenthesis, if any) "
                              f"following ' — ' (an em dash, not -- or -) (developer.md §35.38)")
                continue
            desc = visible(r.group(1))
            limit = TOC_LIMITS[lang][kind]
            if len(desc) > limit:
                errors.append(f"{where}: the description of this {kind} line has {len(desc)} visible characters, "
                              f"over the limit of {limit}. List the main topics only (developer.md §35.38)")
            body = desc
            if kind == "explanation":
                for mark in TOC_MARKS[lang]:
                    if body.endswith(mark):
                        body = body[:-len(mark)]
                        break
            if TOC_MARK_WORDS[lang].search(body):
                allowed = " or ".join(TOC_MARKS[lang])
                errors.append(f"{where}: mark a primer or a page for intermediate to advanced users only with a "
                              f"trailing {allowed} on an explanation line; the parent chapter is shown by the "
                              f"nesting (developer.md §35.38)")
            counted = TOC_CHECKED_COUNT.get(m.group(2))
            b = TOC_BANNED[lang].search(counted[lang].sub("", desc) if counted else desc)
            if b:
                errors.append(f"{where}: {b.group(0)!r}: do not write default values, counts, history, the changes "
                              f"that altered results or the basis of the defaults in the table of contents; they "
                              f"belong to the pages (developer.md §35.38)")
        if not counts:
            errors.append(f"{rel}: no entries found in the table of contents")
        notes.append(f"info: {rel}: {counts['chapter']} chapter line(s), {counts['explanation']} explanation line(s)")
    return errors, notes


def ci_case_lists(root: Path) -> dict[str, list[str]]:
    """毎 push の CI と夜間の一覧で Run.sh・Run_MPI.sh を回すケース → 載っている一覧の名前の並び(ci.yml の `for c in …` の
    一覧は "ci.yml"、nightly.yml の一覧はその名前。同じ一覧に 2 回あれば 2 回並ぶ)"""
    where: dict[str, list[str]] = {}
    ci, nightly = root / CI_WORKFLOW, root / NIGHTLY_WORKFLOW
    if ci.exists():
        for m in CASE_LOOP.finditer(text(ci)):
            for case in m.group(1).split():
                where.setdefault(case, []).append("ci.yml")
    if nightly.exists():
        for m in ENV_LIST.finditer(text(nightly)):
            for case in m.group(2).split():
                where.setdefault(case, []).append(m.group(1))
    return where


def ci_cases(root: Path) -> list[str]:
    """毎 push の CI と夜間で Run.sh・Run_MPI.sh を回すケースの名前(重複なし、名前の順)"""
    return sorted(ci_case_lists(root))


def rest_only(lists: list[str]) -> bool:
    """残りのケースの一覧(numpy を入れるジョブが回す)だけに載っている"""
    return bool(lists) and all(REST_LIST.fullmatch(name) for name in lists)


def strip_shell_comment(line: str) -> str:
    """引用符の外の、行頭か空白の後の # から行末までを除く"""
    quote = None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1].isspace()):
            return line[:i]
    return line


def shell_python(path: Path):
    """シェルスクリプトが実行する Python → (参照するファイル名の並び, [(行番号, 種類, ソース)])"""
    refs, inline = [], []
    lines = text(path).split("\n")
    i = 0
    while i < len(lines):
        line = strip_shell_comment(lines[i])
        m = HEREDOC.search(line)
        if m:
            dash, delim = m.group(1), m.group(3)
            body, j = [], i + 1
            while j < len(lines) and (lines[j].lstrip("\t") if dash else lines[j]) != delim:
                body.append(lines[j])
                j += 1
            if PY_HEREDOC_CMD.search(line[:m.start()] + " <<"):
                inline.append((i + 1, "heredoc", "\n".join(body)))
            head = line[:m.start()]
            refs += PY_REF.findall(head)
            for mm in PY_INLINE.finditer(head):
                inline.append((i + 1, "python3 -c", mm.group(1) if mm.group(1) is not None else mm.group(2)))
            i = j + 1
            continue
        refs += PY_REF.findall(PY_INLINE.sub("", line))
        for mm in PY_INLINE.finditer(line):
            inline.append((i + 1, "python3 -c", mm.group(1) if mm.group(1) is not None else mm.group(2)))
        i += 1
    return refs, inline


def catches_import_error(handler: ast.ExceptHandler) -> bool:
    if handler.type is None:
        return True
    types = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
    names = [t.id if isinstance(t, ast.Name) else t.attr if isinstance(t, ast.Attribute) else "" for t in types]
    return any(n in IMPORT_ERRORS for n in names)


def python_imports(tree: ast.AST) -> list[tuple[int, str]]:
    """(行番号, 最上位のモジュール名)。相対 import と、ImportError を捕まえる try の中の import は除く"""
    out: list[tuple[int, str]] = []

    def walk(node, guarded):
        if isinstance(node, ast.Import):
            if not guarded:
                out.extend((node.lineno, a.name.split(".")[0]) for a in node.names)
            return
        if isinstance(node, ast.ImportFrom):
            if not guarded and node.level == 0 and node.module:
                out.append((node.lineno, node.module.split(".")[0]))
            return
        if isinstance(node, ast.Try) or type(node).__name__ == "TryStar":
            inner = guarded or any(catches_import_error(h) for h in node.handlers)
            for child in node.body:
                walk(child, inner)
            for child in node.handlers + node.orelse + node.finalbody:
                walk(child, guarded)
            return
        for child in ast.iter_child_nodes(node):
            walk(child, guarded)

    walk(tree, False)
    return out


def local_module(base: Path, name: str):
    for cand in (base / f"{name}.py", base / name / "__init__.py"):
        if cand.is_file():
            return cand
    return None


def check_imports(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    stdlib = getattr(sys, "stdlib_module_names", None)
    if stdlib is None:
        notes.append("skipped: Python 3.10 or later is needed (sys.stdlib_module_names)")
        return errors, notes
    lists = ci_case_lists(root)
    cases = sorted(lists)
    if not cases:
        errors.append(f"no case lists found in {CI_WORKFLOW} / {NIGHTLY_WORKFLOW}")
        return errors, notes
    # (表示名, ソース, 同じディレクトリのモジュールを探す場所, 標準ライブラリのほかに読んでよいモジュール)
    queue: list[tuple[str, str, Path, frozenset]] = []
    seen: dict[Path, frozenset] = {}    # 調べたファイル → そのとき読んでよいとしたモジュール

    def add_file(path: Path, allowed: frozenset):
        path = path.resolve()
        if not path.is_file() or (path in seen and seen[path] <= allowed):
            return                      # 同じか厳しい決まりで調べた(numpy を許さないケースと共有するものは調べ直す)
        allowed = seen[path] & allowed if path in seen else allowed
        seen[path] = allowed
        queue.append((str(path.relative_to(root.resolve())), text(path), path.parent, allowed))

    for case in cases:
        cdir = root / TEST_DIR / case
        if not cdir.is_dir():
            errors.append(f"test/{case}/: listed in the CI or nightly case lists but does not exist")
            continue
        allowed = REST_IMPORTS if rest_only(lists[case]) else frozenset()
        for script in RUN_SCRIPTS:
            sh = cdir / script
            if not sh.is_file():
                continue
            refs, inline = shell_python(sh)
            for ref in refs:
                if "/" in ref and not ref.startswith(("sdir/", "/")):
                    add_file(cdir / ref, allowed)
                add_file(cdir / Path(ref).name, allowed)
            for no, kind, source in inline:
                queue.append((f"test/{case}/{script}:{no} ({kind})", source, cdir, allowed))
    checked = 0
    while queue:
        label, source, base, allowed = queue.pop(0)
        checked += 1
        try:
            tree = ast.parse(source)
        except SyntaxError as e:
            errors.append(f"{label}: cannot parse as Python ({e.msg}, line {e.lineno})")
            continue
        for no, name in python_imports(tree):
            if name in stdlib or name in allowed:
                continue
            mod = local_module(base, name)
            if mod is not None:
                add_file(mod, allowed)
                continue
            where = f"{label}:{no}" if label.endswith(".py") else f"{label}, line {no}"
            if allowed:
                errors.append(f"{where}: imports {name}, which is neither in the Python standard library nor installed "
                              f"by the jobs of the remaining cases ({', '.join(sorted(allowed))} only; developer.md §10)")
            else:
                errors.append(f"{where}: imports {name}, which is not in the Python standard library "
                              f"(the CI and nightly runners have no numpy etc.; developer.md §10)")
    notes.append(f"info: {checked} Python source(s) run by {len(cases)} CI/nightly case(s) checked")
    return errors, notes


def check_cicases(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    lists = ci_case_lists(root)
    if not lists:
        errors.append(f"no case lists found in {CI_WORKFLOW} / {NIGHTLY_WORKFLOW}")
        return errors, notes
    stepped: set[str] = set()           # ワークフローの手順が cd test/<ケース> で回すケース(BMI のジョブ)
    wdir = (root / CI_WORKFLOW).parent
    for wf in sorted(wdir.glob("*.yml")) if wdir.is_dir() else []:
        stepped.update(WORKFLOW_CD.findall(text(wf)))
    tdir = root / TEST_DIR
    cases = sorted(d.name for d in tdir.iterdir()
                   if d.is_dir() and d.name not in EXCLUDE_TEST_DIRS and not d.name.startswith((".", "_"))
                   and (d / "Run.sh").is_file()) if tdir.is_dir() else []
    for case in cases:
        if case not in lists and case not in stepped:
            errors.append(f"test/{case}/: has Run.sh but no CI job runs it; add it to a case list of {CI_WORKFLOW} "
                          f"or {NIGHTLY_WORKFLOW} (a case no other job runs goes to a REST list; developer.md §10)")
    for case, names in sorted(lists.items()):
        if any(REST_LIST.fullmatch(name) for name in names) and len(names) > 1:
            errors.append(f"test/{case}/: listed in {', '.join(names)}; a case of a REST list is in no other list "
                          f"and only once (the REST jobs run the cases no other job runs; developer.md §10)")
    rest = sum(1 for names in lists.values() if rest_only(names))
    notes.append(f"info: {len(cases)} case(s) with Run.sh; {len(lists)} in the case lists ({rest} in REST lists), "
                 f"{len(stepped - set(lists))} run only by workflow steps (cd test/<case>)")
    return errors, notes


def contents_length(cell: str) -> int:
    """「内容」の列の字数。末尾に添えた開発記録の §の括弧は数えない"""
    return len(TRAILING_SECTIONS.sub("", cell.strip()).rstrip())


def check_lengths(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    for rel, limit in INDEX_LIMITS.items():
        path = root / rel
        if not path.exists():
            errors.append(f"{rel}: not found")
            continue
        rows = 0
        for no, line in enumerate(text(path).split("\n"), 1):
            m = INDEX_ROW.match(line)
            if not m:
                continue
            rows += 1
            n = contents_length(m.group(2))
            if n > limit:
                errors.append(f"{rel}:{no}: {m.group(1)}/: the contents cell has {n} characters, over the limit "
                              f"of {limit} (a trailing (§...) is not counted). Write one sentence and leave the "
                              f"details to the README of the case (developer.md §35.7)")
        if rows == 0:
            errors.append(f"{rel}: no table rows found")
    errors += check_comparison_lengths(root)
    return errors, notes


def check_comparison_lengths(root: Path) -> list[str]:
    """比較ページの 2 つの表の列ごとの見える字数(COMPARISON_LIMITS。developer.md §35.18)"""
    errors = []
    for lang, rel in COMPARISON.items():
        path = root / rel
        if not path.exists():
            errors.append(f"{rel}: not found")
            continue
        lines = text(path).split("\n")
        for header, limits in COMPARISON_LIMITS[lang].items():
            starts = [i for i, line in enumerate(lines) if line.strip() == header]
            if len(starts) != 1:
                errors.append(f"{rel}: expected one table with the header {header}, found {len(starts)}")
                continue
            names = table_cells(header)
            rows = 0
            for i in range(starts[0] + 1, len(lines)):
                line = lines[i].strip()
                if not line.startswith("|"):
                    break
                if TABLE_RULE.fullmatch(line):
                    continue
                rows += 1
                cells = table_cells(line)
                if len(cells) != len(limits):
                    errors.append(f"{rel}:{i + 1}: {len(cells)} cells, while the header has {len(limits)}")
                    continue
                for name, cell, limit in zip(names, cells, limits):
                    n = len(visible(cell))
                    if n > limit:
                        errors.append(f"{rel}:{i + 1}: {visible(cells[0])[:40]}: the {name} cell has {n} visible "
                                      f"characters, over the limit of {limit}. Keep the cell to the point and move "
                                      f"details to the notes under the table, the user's guide chapter or Sec. 3 "
                                      f"(developer.md §35.18)")
            if rows == 0:
                errors.append(f"{rel}: no rows under the header {header}")
    return errors


def visible(cell: str) -> str:
    """表示される文字(リンクは表示の文字。HTML のタグ・**・` は除き、空白は 1 つにまとめる)"""
    s = MD_LINK.sub(r"\1", cell)
    s = re.sub(r"<[^>]+>", "", s).replace("**", "").replace("`", "")
    return " ".join(s.split())


def table_cells(line: str) -> list[str]:
    """表の行のセル(GFM の読み方: 字下げと引用の > を外し、先頭と末尾の | を 1 つずつ外して、\\ の付かない | で分ける。
    コードスパン・数式の中の | でも分ける。\\| はセルの中の |)"""
    s = TABLE_LEAD.sub("", line).strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip() for c in CELL_PIPE.split(s)]


def link_paths(cell: str, base: str) -> list[str]:
    """セルのリンク先のファイル(リポジトリの根から。# 以降・外部と同じページへのリンクは除く)"""
    out = []
    for m in MD_LINK.finditer(cell):
        path = m.group(2).partition("#")[0]
        if path and not path.startswith(("http://", "https://", "mailto:")):
            out.append(posixpath.normpath(posixpath.join(base, path)))
    return out


def resolve_links(cell: str, base: str) -> str:
    """セルのリンク先をリポジトリの根からのパスに直す(別のページに置いた同じ行を比べるため)"""
    def fix(m):
        path, sep, frag = m.group(2).partition("#")
        if not path or path.startswith(("http://", "https://", "mailto:")):
            return m.group(0)
        return f"[{m.group(1)}]({posixpath.normpath(posixpath.join(base, path))}{sep}{frag})"
    return MD_LINK.sub(fix, cell)


def mirror_key(path: str) -> str:
    """日英のリンク先を同じ文字列にする(docs/en/… → docs/…、…/en/README.md・README.en.md → README.md)"""
    path = re.sub(r"^docs/en/", "docs/", path)
    return re.sub(r"(?:/en/README\.md|/README\.en\.md)$", "/README.md", path)


def usecases_sections(source: str) -> list[dict]:
    """用途集を ## の節ごとに読む: 表の見出しの行・行(セル)、要点の項目(id と箇条)、項目の中の箇条でない行"""
    sections, sec, item, in_table = [], None, None, False
    for no, line in enumerate(source.split("\n"), 1):
        if line.startswith("## "):
            sec = {"title": line[3:].strip(), "headers": [], "rows": [], "items": [], "stray": []}
            sections.append(sec)
            item, in_table = None, False
            continue
        if sec is None:
            continue
        if line.startswith("|"):
            item = None
            if not in_table:
                sec["headers"].append((no, line.strip()))
                in_table = True
            elif not TABLE_RULE.fullmatch(line.strip()):
                sec["rows"].append((no, table_cells(line), sec["headers"][-1][1]))
            continue
        in_table = False
        m = UC_ITEM.match(line)
        if m:
            item = {"no": no, "id": m.group(1), "bullets": []}
            sec["items"].append(item)
        elif 'id="uc-' in line:
            sec["stray"].append((no, 'an item line is <a id="uc-…"></a>**name** and nothing else'))
            item = None
        elif item is not None:
            if line.startswith("- "):
                item["bullets"].append([no, line[2:]])
            elif line.startswith("  ") and item["bullets"]:
                item["bullets"][-1][1] += " " + line.strip()
            elif line.strip():
                sec["stray"].append((no, "a key-point item holds only bullets (- …) and their indented continuation lines"))
                item = None
            else:
                item = None
    return sections


def check_usecase_page(rel: str, source: str, lang: str, errors: list[str]) -> list[dict]:
    """1 つの言語の用途集を調べ、表の行の情報を表の順に返す"""
    base, lim, rows = posixpath.dirname(rel), UC_LIMITS[lang], []
    sections = usecases_sections(source)
    home = {}                                   # 項目の id → それを置いた節の番号
    ids = Counter()
    for k, sec in enumerate(sections):
        for it in sec["items"]:
            ids[it["id"]] += 1
            home.setdefault(it["id"], k)
    for k, sec in enumerate(sections):
        for no, why in sec["stray"]:
            errors.append(f"{rel}:{no}: {why} (developer.md §35.12)")
        for no, header in sec["headers"]:
            if header != UC_HEADER[lang]:
                errors.append(f"{rel}:{no}: the table header {header!r} is not {UC_HEADER[lang]!r}; phenomena that "
                              f"are not supported are rows of the tables (developer.md §35.12・§35.13)")
        linked, unsupported_seen = Counter(), False
        for no, cells, header in sec["rows"]:
            if header != UC_HEADER[lang]:
                continue
            if len(cells) != 3:
                errors.append(f"{rel}:{no}: a row has {len(cells)} cells; the tables have 3 columns")
                continue
            name, chapters, examples = cells
            m = UC_NAME.match(name)
            if not m:
                errors.append(f"{rel}:{no}: the phenomenon cell is one link [name](#uc-…) to its key points, "
                              f"found {name!r} (developer.md §35.12)")
                continue
            uid = m.group(2)
            linked[uid] += 1
            if linked[uid] > 1:
                errors.append(f"{rel}:{no}: #{uid} is linked from another row of this table too")
            if uid not in home:
                errors.append(f'{rel}:{no}: #{uid} has no key-point item <a id="{uid}"></a> on the page')
            for label, cell in (("phenomenon", name), ("chapters", chapters)):
                n = len(visible(cell))
                if n > lim[label]:
                    errors.append(f"{rel}:{no}: {uid}: the {label} cell has {n} characters, over the limit of "
                                  f"{lim[label]}. Keep the table an index and write the details as key points "
                                  f"under it (developer.md §35.12)")
            unsupported = chapters == UC_UNSUPPORTED[lang]
            if unsupported:
                unsupported_seen = True
                if examples != "—":
                    errors.append(f"{rel}:{no}: {uid}: a phenomenon that is not supported has — as its examples")
            else:
                if unsupported_seen:
                    errors.append(f"{rel}:{no}: {uid}: put the rows marked {UC_UNSUPPORTED[lang]!r} after the "
                                  f"supported rows of the table (developer.md §35.13)")
                if not MD_LINK.search(chapters):
                    errors.append(f"{rel}:{no}: {uid}: the chapters cell has no link to a chapter (or write "
                                  f"{UC_UNSUPPORTED[lang]!r} for a phenomenon that is not supported)")
                if examples != "—":
                    parts = UC_BR.split(examples.strip())
                    if not all(UC_ONE_LINK.match(p) for p in parts):
                        errors.append(f"{rel}:{no}: {uid}: the examples cell lists one link to an example or a test "
                                      f"per line, separated by <br>, or — (a list on one line widens the column and "
                                      f"squeezes the phenomenon column; developer.md §35.13)")
                    for p in parts:
                        n = len(visible(p))
                        if n > lim["examples"]:
                            errors.append(f"{rel}:{no}: {uid}: a line of the examples cell has {n} characters, "
                                          f"over the limit of {lim['examples']}")
            rows.append({"no": no, "uid": uid, "name": m.group(1), "unsupported": unsupported,
                         "chapters": resolve_links(chapters, base),
                         "keys": ([mirror_key(p) for p in link_paths(chapters, base)],
                                  [mirror_key(p) for p in link_paths(examples, base)])})
        for it in sec["items"]:
            if linked[it["id"]] == 0:
                errors.append(f"{rel}:{it['no']}: the item {it['id']} is not linked from the table of its section "
                              f"(rows of other sections may link to it as well)")
            nb = len(it["bullets"])
            if not 1 <= nb <= UC_MAX_BULLETS:
                errors.append(f"{rel}:{it['no']}: {it['id']}: {nb} bullets; write 1 to {UC_MAX_BULLETS} and leave "
                              f"the details of a single chapter to that chapter (developer.md §35.12)")
            for bno, body in it["bullets"]:
                n = len(visible(body))
                if n > lim["bullet"]:
                    errors.append(f"{rel}:{bno}: {it['id']}: a bullet has {n} characters, over the limit of "
                                  f"{lim['bullet']} (developer.md §35.12)")
    for uid, n in ids.items():
        if n > 1:
            errors.append(f'{rel}: the item id {uid} is defined {n} times')
    for no, line in enumerate(source.split("\n"), 1):
        for uid in UC_ANCHOR_LINK.findall(line):
            if uid not in ids:
                errors.append(f"{rel}:{no}: the link #{uid} points to no item")
    if not rows:
        errors.append(f"{rel}: no use-case rows found")
    return rows


def guide_task_rows(rel: str, source: str, lang: str, page: list[dict], errors: list[str]) -> list[str]:
    """第I部の「やりたいことから引く」の表を調べ、用途集へリンクする行の uc-… の並びを返す"""
    lines = source.split("\n")
    if GUIDE_TASKS[lang] not in lines:
        errors.append(f"{rel}: the section {GUIDE_TASKS[lang]!r} not found")
        return []
    table = []
    for i in range(lines.index(GUIDE_TASKS[lang]) + 1, len(lines)):
        if lines[i].startswith("## "):
            break
        if lines[i].startswith("|"):
            table.append((i + 1, lines[i]))
    body = [(no, line) for no, line in table[1:] if not TABLE_RULE.fullmatch(line.strip())]
    if len(body) > GUIDE_TASK_ROWS:
        errors.append(f"{rel}:{body[0][0]}: the table of {GUIDE_TASKS[lang][3:]!r} has {len(body)} rows, over "
                      f"{GUIDE_TASK_ROWS}. Keep only the common combinations; the full list is the use-case page "
                      f"(developer.md §35.12)")
    base, seq = posixpath.dirname(rel), []
    for no, line in body:
        cells = table_cells(line)
        m = GUIDE_UC_NAME.match(cells[0])
        if not m:
            continue
        uid = m.group(2)
        seq.append(uid)
        refs = [r for r in page if r["uid"] == uid and not r["unsupported"]]
        if not refs:
            errors.append(f"{rel}:{no}: {uid} is not a supported row of {USECASES[lang]}")
            continue
        ref = next((r for r in refs if r["name"] == m.group(1)), None)
        if ref is None:
            names = " / ".join(repr(r["name"]) for r in refs)
            errors.append(f"{rel}:{no}: {uid}: the name {m.group(1)!r} differs from {names} "
                          f"({USECASES[lang]}:{refs[0]['no']}); use the name of the use-case page")
            ref = refs[0]
        if len(cells) < 2 or resolve_links(cells[1], base) != ref["chapters"]:
            errors.append(f"{rel}:{no}: {uid}: the chapters differ from the row of the use-case page "
                          f"({USECASES[lang]}:{ref['no']}); copy that cell")
    return seq


def check_usecases(root: Path) -> tuple[list[str], list[str]]:
    errors, notes, pages, tasks = [], [], {}, {}
    for lang, rel in USECASES.items():
        path = root / rel
        if not path.exists():
            errors.append(f"{rel}: not found")
            continue
        pages[lang] = check_usecase_page(rel, text(path), lang, errors)
        unsupported = sum(r["unsupported"] for r in pages[lang])
        notes.append(f"info: {rel}: {len(pages[lang])} rows ({unsupported} not supported), "
                     f"{len({r['uid'] for r in pages[lang]})} key-point items linked")
    if len(pages) == 2:
        ja, en = pages["ja"], pages["en"]
        seq_ja = [(r["uid"], r["unsupported"]) for r in ja]
        seq_en = [(r["uid"], r["unsupported"]) for r in en]
        if seq_ja != seq_en:
            k = next((i for i, (a, b) in enumerate(zip(seq_ja, seq_en)) if a != b), min(len(seq_ja), len(seq_en)))
            where = f"line {en[k]['no']}" if k < len(en) else "the end"
            errors.append(f"{USECASES['en']}: the rows differ from {USECASES['ja']} from row {k + 1} ({where}); "
                          f"list the same uc-… rows, supported or not, in the same order")
        else:
            for a, b in zip(ja, en):
                if a["keys"] != b["keys"]:
                    errors.append(f"{USECASES['en']}:{b['no']}: {b['uid']}: the chapters or examples it links to "
                                  f"differ from {USECASES['ja']}:{a['no']}")
    for lang, rel in GUIDE.items():
        path = root / rel
        if lang not in pages:
            continue
        if not path.exists():
            errors.append(f"{rel}: not found")
            continue
        tasks[lang] = guide_task_rows(rel, text(path), lang, pages[lang], errors)
    if len(tasks) == 2 and tasks["ja"] != tasks["en"]:
        errors.append(f"{GUIDE['en']}: the use-case rows of {GUIDE_TASKS['en'][3:]!r} ({tasks['en']}) differ from "
                      f"{GUIDE['ja']} ({tasks['ja']})")
    return errors, notes


def validation_cases(root: Path) -> list[str]:
    """検証の一覧に載せるケース(test/<名前>・examples/<名前>。VAL_GROUPS のディレクトリは、その下のケース)"""
    out = []
    for top in (TEST_DIR, "examples"):
        for d in sorted((root / top).iterdir()) if (root / top).is_dir() else []:
            rel = f"{top}/{d.name}"
            if rel in VAL_EXCLUDE or not (d / "README.md").is_file():
                continue
            if rel in VAL_GROUPS:
                out += [f"{rel}/{c.name}" for c in sorted(d.iterdir()) if c.name != "en" and (c / "README.md").is_file()]
            else:
                out.append(rel)
    return out


def validation_link(cell: str, rel: str, lang: str, root: Path, cases: list[str]) -> tuple[str, str]:
    """ケースへのリンク [名前](ページ) → (ケース, 誤りの文。正しければ空)"""
    m = MD_LINK.fullmatch(cell)
    if not m:
        return "", f"{cell!r} is not one link [name](page of the case); list one link per line, separated by <br>"
    page = posixpath.normpath(posixpath.join(posixpath.dirname(rel), m.group(2).partition("#")[0]))
    case = posixpath.dirname(page)
    if lang == "en":
        if posixpath.basename(case) != "en":
            return case, f"{m.group(2)} is not the English page of the case (…/en/README.md)"
        case = posixpath.dirname(case)
    if not (root / page).is_file():
        return case, f"{m.group(2)} does not exist"
    if case not in cases:
        return case, f"{m.group(2)} is not a page of a test or example case"
    name = case if case.startswith(f"{TEST_DIR}/") else case.partition("/")[2]
    if m.group(1) != name:
        return case, f"the link to {case} reads {m.group(1)!r}; write {name!r}"
    return case, ""


def validation_page(rel: str, source: str, lang: str, root: Path, cases: list[str], errors: list[str]) -> list[dict]:
    """検証の一覧の 1 つの言語のページを調べ、分野の節を順に返す(見出し・行番号と、表・一覧のケースの並び)"""
    sections, summary, sec, part, header, in_summary = [], [], None, None, None, False
    heads, tables, (*limits, item_limit) = VAL_HEADINGS[lang], VAL_TABLES[lang], VAL_LIMITS[lang]

    def over(no, what, cell, limit):
        n = len(visible(cell))
        if n > limit:
            errors.append(f"{rel}:{no}: {what} has {n} visible characters, over the limit of {limit}. Keep it to the "
                          f"point and leave the details to the README of the case (developer.md §215)")

    for no, line in enumerate(source.split("\n"), 1):
        if line.startswith("## "):
            title = line[3:].strip()
            sec = part = header = None
            if HEADING_NUMBER.match(title):
                sec = {"title": title, "no": no, "heads": [], "cases": ([], [], []), "text": [0, 0, 0]}
                sections.append(sec)
            continue
        if line.startswith("### ") and sec is not None:
            title, header = line[4:].strip(), None
            part = heads.index(title) if title in heads else None
            if part is None or part in sec["heads"] or (sec["heads"] and part < sec["heads"][-1]):
                errors.append(f"{rel}:{no}: the headings of a field are, once each and in this order, "
                              f"{', '.join(map(repr, heads))}; found {title!r} (developer.md §215)")
            if part is not None:
                sec["heads"].append(part)
            continue
        if not line.startswith("|"):
            header, in_summary = None, False
            if sec is None or part is None or not line.strip():
                continue
            sec["text"][part] += 1
            if part == 2 and line.startswith("- "):
                m = VAL_ITEM.match(line)
                if not m:
                    errors.append(f"{rel}:{no}: an item of {heads[2]!r} is '- [case](page) — what the case shows' "
                                  f"(developer.md §215)")
                    continue
                case, why = validation_link(m.group(1), rel, lang, root, cases)
                if why:
                    errors.append(f"{rel}:{no}: {why} (developer.md §215)")
                over(no, f"the description of {case}", m.group(2), item_limit)
                sec["cases"][2].append((no, (case,)))
            continue
        if sec is None:
            if line.strip() == VAL_SUMMARY[lang]:
                in_summary = True
            elif in_summary and not TABLE_RULE.fullmatch(line.strip()):
                summary.append((no, visible(table_cells(line)[0])))
            continue
        if header is None:
            header = line.strip()
            want = tables[part] if part in (0, 1) else None
            if header != want:
                errors.append(f"{rel}:{no}: the table header {header!r} is not "
                              + (repr(want) if want else "expected here: tables go under the first two headings of a field")
                              + " (developer.md §215)")
            continue
        if TABLE_RULE.fullmatch(line.strip()) or part not in (0, 1) or header != tables[part]:
            continue
        cells, names = table_cells(line), table_cells(tables[part])
        if len(cells) != len(names):
            errors.append(f"{rel}:{no}: a row has {len(cells)} cells; this table has {len(names)} columns "
                          f"(developer.md §215)")
            continue
        for cell, name, limit in zip(cells, names, limits[part]):
            if visible(cell) in VAL_BLANK:
                errors.append(f"{rel}:{no}: the cell {name!r} is empty. State the result, unfavourable ones included "
                              f"(policy.md, developer.md §215)")
            over(no, f"the cell {name!r}", cell, limit)
        row = []
        for one in UC_BR.split(cells[-1]):
            case, why = validation_link(one, rel, lang, root, cases)
            if why:
                errors.append(f"{rel}:{no}: {why} (developer.md §215)")
            row.append(case)
        sec["cases"][part].append((no, tuple(row)))
    for sec in sections:
        for part in (0, 1):
            if part not in sec["heads"]:
                errors.append(f"{rel}:{sec['no']}: {sec['title']!r} lacks the heading {heads[part]!r} (developer.md §215)")
            elif not sec["cases"][part] and not sec["text"][part]:
                errors.append(f"{rel}:{sec['no']}: {sec['title']!r}: nothing under {heads[part]!r}; write the table, or a "
                              f"sentence saying that nothing has been compared yet (developer.md §215)")
        if 2 in sec["heads"] and not sec["cases"][2]:
            errors.append(f"{rel}:{sec['no']}: {sec['title']!r}: no case under {heads[2]!r}; remove the heading "
                          f"(developer.md §215)")
    if [name for _, name in summary] != [sec["title"] for sec in sections]:
        errors.append(f"{rel}: the table {VAL_SUMMARY[lang]!r} should list the numbered sections, one row each and in "
                      f"order (developer.md §215)")
    return sections


def check_validation(root: Path) -> tuple[list[str], list[str]]:
    errors, notes, pages = [], [], {}
    cases = validation_cases(root)
    for lang, rel in VALIDATION.items():
        path = root / rel
        if not path.is_file():
            errors.append(f"{rel}: not found")
            continue
        pages[lang] = validation_page(rel, text(path), lang, root, cases, errors)
        compared, listed = {}, {}                 # ケース → 最初に出てくる行(表・比べていないものの一覧)
        for sec in pages[lang]:
            for part in (0, 1):
                for no, row in sec["cases"][part]:
                    for case in row:
                        compared.setdefault(case, no)
            for no, (case,) in sec["cases"][2]:
                if case in listed:
                    errors.append(f"{rel}:{no}: {case} is already listed at line {listed[case]} (developer.md §215)")
                listed.setdefault(case, no)
        for case in sorted(set(compared) & set(listed)):
            errors.append(f"{rel}:{listed[case]}: {case} is in a table (line {compared[case]}) and also listed as "
                          f"{VAL_HEADINGS[lang][2]!r}; remove it from this list (developer.md §215)")
        for case in cases:
            if case not in compared and case not in listed:
                errors.append(f"{rel}: {case} is missing. This page covers every test and example case: add a row to a "
                              f"table of its field (what the results are compared with, what agrees and what does not), "
                              f"or, if they are compared with neither theory nor measurements, an item to the list "
                              f"{VAL_HEADINGS[lang][2]!r} (developer.md §215)")
        rows = [sum(len(sec["cases"][k]) for sec in pages[lang]) for k in (0, 1, 2)]
        notes.append(f"info: {rel}: {len(pages[lang])} fields, {rows[0]} rows compared with theory, {rows[1]} with "
                     f"experiments or observations, {rows[2]} cases compared with neither")
    if len(pages) == 2:
        if len(pages["ja"]) != len(pages["en"]):
            errors.append(f"{VALIDATION['en']}: {len(pages['en'])} numbered sections, while {VALIDATION['ja']} has "
                          f"{len(pages['ja'])}")
        for ja, en in zip(pages["ja"], pages["en"]):
            for part in (0, 1, 2):
                a, b = ([row for _, row in sec["cases"][part]] for sec in (ja, en))
                if a != b:
                    k = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                    no = en["cases"][part][k][0] if k < len(b) else en["no"]
                    want = ", ".join(a[k]) if k < len(a) else "nothing more"
                    errors.append(f"{VALIDATION['en']}:{no}: {en['title']!r}, {VAL_HEADINGS['en'][part]!r}: entry {k + 1} "
                                  f"should be {want}, as in {VALIDATION['ja']} (developer.md §215)")
    return errors, notes


def md_files(root: Path) -> list[str]:
    """リポジトリの Markdown の相対パス(git の管理下の *.md。git がなければ root 以下の *.md)"""
    try:
        out = subprocess.run(["git", "ls-files", "-z", "--", "*.md"], cwd=root, capture_output=True, check=True).stdout
        files = [f for f in out.decode("utf-8").split("\0") if f]
        if files:
            return sorted(files)
    except (OSError, subprocess.CalledProcessError):
        pass
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*.md") if ".git" not in p.parts)


def md_blocks(source: str) -> list[tuple[int, str]]:
    """コードブロックの外を、空行・区切り線で分けたブロック → [(先頭の文字位置, ブロックの文字列)]"""
    out, cur, start, fence, off = [], [], 0, None, 0
    for line in source.split("\n"):
        m = FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
        elif m or not line.strip() or STAR_RULE.match(line):
            if cur:
                out.append((start, "\n".join(cur)))
                cur = []
            if m:
                fence = m.group(1)
        else:
            if not cur:
                start = off
            cur.append(line)
        off += len(line) + 1
    if cur:
        out.append((start, "\n".join(cur)))
    return out


def mask_inline(block: str) -> str:
    """コードスパン・HTML のコメントの中身と \\* を、* を含まない文字で伏せる(長さと改行は保つ)"""
    s, i, n = list(block), 0, len(block)
    while i < n:
        if block[i] == "\\" and i + 1 < n:
            if block[i + 1] == "*":
                s[i] = s[i + 1] = "x"
            i += 2
        elif block[i] == "`":
            j = i
            while j < n and block[j] == "`":
                j += 1
            k = j
            while True:
                k = block.find("`" * (j - i), k)
                if k < 0 or ((k + j - i >= n or block[k + j - i] != "`") and block[k - 1] != "`"):
                    break
                k += 1
            if k < 0:
                i = j
                continue
            for q in range(j, k):
                if block[q] != "\n":
                    s[q] = "x"
            i = k + (j - i)
        elif block.startswith("<!--", i):
            e = block.find("-->", i + 4)
            e = n if e < 0 else e + 3
            for q in range(i, e):
                if block[q] != "\n":
                    s[q] = "x"
            i = e
        else:
            i += 1
    return "".join(s)


def _ws(ch: str) -> bool:
    return ch in "\t\n\f\r" or unicodedata.category(ch) == "Zs"


def _punct(ch: str, symbols: bool) -> bool:
    if ch in ASCII_PUNCT:
        return True
    cat = unicodedata.category(ch)
    return cat.startswith("P") or (symbols and cat.startswith("S"))


def _flanking(before: str, after: str) -> tuple[bool, bool]:
    """区切りの ** が開きになれるか・閉じになれるか(CommonMark の left/right-flanking。句読点の定義 2 通りの両方で)"""
    left = right = True
    for symbols in (False, True):
        pb, pa = _punct(before, symbols), _punct(after, symbols)
        left &= not _ws(after) and (not pa or _ws(before) or pb)
        right &= not _ws(before) and (not pb or _ws(after) or pa)
    return left, right


def _show(ch: str) -> str:
    return "a line break" if ch == "\n" else "a space" if _ws(ch) else f"'{ch}'"


def strong_failures(source: str) -> list[tuple[int, int, int, int, str]]:
    """太字にならない ** の組 → [(開きの位置, 開きの終わり, 閉じの位置, 閉じの終わり, 理由)]。
    ブロックの中で ** を前から順に対にする。対にならない ** は (位置, 終わり, -1, -1, "unpaired")"""
    out = []
    for start, block in md_blocks(source):
        masked = mask_inline(block)
        runs = [(m.start(), m.end()) for m in STAR_RUN.finditer(masked)]
        for (oi, oj), (ci, cj) in zip(runs[0::2], runs[1::2]):
            o_before, o_after = (masked[oi - 1] if oi else "\n"), masked[oj] if oj < len(masked) else "\n"
            c_before, c_after = masked[ci - 1], masked[cj] if cj < len(masked) else "\n"
            why = []
            if not _flanking(o_before, o_after)[0]:
                why.append(f"the opening ** has {_show(o_after)} inside and {_show(o_before)} outside")
            if not _flanking(c_before, c_after)[1]:
                why.append(f"the closing ** has {_show(c_before)} inside and {_show(c_after)} outside")
            if why:
                out.append((start + oi, start + oj, start + ci, start + cj, "; ".join(why)))
        if len(runs) % 2:
            oi, oj = runs[-1]
            out.append((start + oi, start + oj, -1, -1, "unpaired"))
    return out


def check_emphasis(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    files = md_files(root)
    for rel in files:
        path = root / rel
        if not path.is_file():
            continue
        source = text(path)
        for oi, oj, ci, cj, why in strong_failures(source):
            no = source.count("\n", 0, oi) + 1
            if ci < 0:
                errors.append(f"{rel}:{no}: an unpaired ** (the paragraph has an odd number of ** delimiters; "
                              f"put a literal ** in a code span)")
                continue
            frag = source[oi:cj].replace("\n", " ")
            frag = frag if len(frag) <= 60 else frag[:28] + " … " + frag[-28:]
            errors.append(f"{rel}:{no}: {frag} does not render as bold ({why}). Write <strong>…</strong> instead "
                          f"(CommonMark flanking rule; developer.md §35.11)")
    notes.append(f"info: {len(files)} Markdown file(s) checked")
    return errors, notes


def readme_images(path: Path) -> list[tuple[int, str]]:
    """Markdown に埋め込んだ画像のリンク先 → [(行番号, パス)]。コードブロック・コードスパンの中は数えない"""
    source = text(path)
    out = []
    for start, block in md_blocks(source):
        for m in MD_IMAGE.finditer(mask_inline(block)):
            out.append((source.count("\n", 0, start + m.start()) + 1, m.group(1)))
    return out


def testfig_issues(case: Path) -> list[str]:
    """検証ケースの README の図の不備(developer.md §35.19)→ 説明の一覧(空なら規約どおり)"""
    ja, en = case / "README.md", case / "en" / "README.md"
    missing = [f"{p.relative_to(case).as_posix()} is missing" for p in (ja, en) if not p.is_file()]
    if missing:
        return missing
    issues, names = [], {}
    for lang, path, base in (("ja", ja, case), ("en", en, case / "en")):
        rel = path.relative_to(case).as_posix()
        found = []
        for no, link in readme_images(path):
            if "://" in link:
                continue
            m = FIG_PATH.match(link)
            if not m:
                issues.append(f"{rel}:{no}: the image {link} is not in figs/ of the case "
                              f"({'en/figs/' if lang == 'en' else 'figs/'}; drawn by the case's Fig.py)")
            else:
                found.append(m.group(1))
                if not (base / link).is_file():
                    issues.append(f"{rel}:{no}: {link} does not exist")
        names[lang] = found
    ja_names = names["ja"]
    if not any(n.startswith("setup") for n in ja_names):
        issues.append("README.md embeds no setup figure (figs/setup*: the geometry and the conditions)")
    if not any(not n.startswith("setup") for n in ja_names):
        issues.append("README.md embeds no result figure (figs/* other than setup*)")
    if sorted(set(names["en"])) != sorted(set(ja_names)):
        issues.append(f"en/README.md embeds {sorted(set(names['en']))} from en/figs/, but README.md embeds "
                      f"{sorted(set(ja_names))} from figs/ (the English figures have the same names)")
    scripts = "\n".join(text(p) for p in sorted(case.glob("*.py")))
    for name in sorted(set(ja_names)):
        if name not in scripts:
            issues.append(f"figs/{name}: no *.py of the case names {name} (the script that draws it)")
    return issues


def check_testfigs(root: Path) -> tuple[list[str], list[str]]:
    errors = []
    tdir = root / TEST_DIR
    dirs = sorted(d.name for d in tdir.iterdir()
                  if d.is_dir() and d.name not in EXCLUDE_TEST_DIRS and not d.name.startswith((".", "_")))
    for name in dirs:
        for issue in testfig_issues(tdir / name):
            errors.append(f"test/{name}/{issue} (developer.md §35.19)")
    return errors, [f"info: {len(dirs)} test case(s) checked"]


def _inline_math(masked: str, i: int):
    """masked[i] の $ の直後のコードスパン(インライン数式 $`…`$)→ (中身の始め, 中身の終わり, 閉じの後の位置) か None"""
    j = i + 1
    while j < len(masked) and masked[j] == "`":
        j += 1
    run, k = j - i - 1, j
    while True:
        k = masked.find("`" * run, k)
        if k < 0:
            return None
        if (k + run >= len(masked) or masked[k + run] != "`") and masked[k - 1] != "`":
            return j, k, k + run
        k += 1


def math_issues(source: str) -> list[tuple[int, str, str]]:
    """数式の書き方の誤り(developer.md §34.2)→ [(行番号, 種類, 説明)]。種類は list(字下げした ```math)・heading
    (見出しの中の数式)とそのほか"""
    out = []

    def scan(first: int, lines: list[str]):
        block = "\n".join(lines)
        masked = mask_inline(block)
        handled = set()
        for i, ch in enumerate(masked):
            if ch != "$" or i in handled:
                continue
            no = first + masked.count("\n", 0, i)
            if masked.startswith("$$", i):
                handled.update((i, i + 1))
                out.append((no, "dollar", "$$ … $$ (GitHub reads the inside as Markdown first, so - _ \\\\ break "
                                          "the formula); write a ```math fence"))
                continue
            if i and masked[i - 1] == "\\":
                continue
            span = _inline_math(masked, i) if masked.startswith("$`", i) else None
            if span is None:
                out.append((no, "dollar", "a bare $ (GitHub reads $ … $ as Markdown first); write $`…`$ for a "
                                          "formula and \\$ for a dollar sign"))
                continue
            c0, c1, after = span
            body = block[c0:c1]
            row = lines[masked.count("\n", 0, i)].lstrip().startswith("|")
            if "\n" in masked[i:after]:
                out.append((no, "inline", "an inline formula $`…`$ spans lines; keep it on one line"))
            if not masked.startswith("$", after):
                out.append((no, "inline", "an inline formula $`… is not closed with `$"))
            else:
                handled.add(after)
            if "\\operatorname" in body:
                out.append((no, "macro", "\\operatorname is not allowed by GitHub (the whole formula fails); "
                                         "write \\mathrm{…}"))
            if row and "|" in body:
                out.append((no, "table", "| in a formula splits the table cell; write \\lvert … \\rvert "
                                         "(\\Vert for a norm)"))

    fence, is_math, para, first = None, False, [], 0      # fence: 開いているコードブロックの区切り(``` など)
    for no, line in enumerate(source.split("\n"), 1):
        m = ANY_FENCE.match(line)
        if fence:
            if m and m.group(2)[0] == fence[0] and len(m.group(2)) >= len(fence) and not m.group(3).strip():
                fence = None
            elif is_math and "\\operatorname" in line:
                out.append((no, "macro", "\\operatorname is not allowed by GitHub (the whole formula fails); "
                                         "write \\mathrm{…}"))
            continue
        if m and not (m.group(2)[0] == "`" and "`" in m.group(3)):
            if para:
                scan(first, para)
                para = []
            info = (m.group(3).split() or [""])[0]
            fence, is_math = m.group(2), info == "math"
            if is_math and m.group(1):
                out.append((no, "list", "an indented ```math fence (inside a list item) is shown as plain code; "
                                        "write the explanation as a paragraph with a bold heading"))
            continue
        if not line.strip():
            if para:
                scan(first, para)
                para = []
            continue
        if not para:
            first = no
        if ATX_HEADING.match(line) and HEADING_MATH.search(mask_inline(line)):
            out.append((no, "heading", "a formula $`…`$ in a heading (GitHub keeps it in the heading's id and VS Code "
                                       "drops it, so a link to the heading works in only one of them); write the "
                                       "symbol as a letter (θ) or in words, and the formula in the body"))
        para.append(line)
    if para:
        scan(first, para)
    return out


def check_math(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    files = [f for f in md_files(root) if not MATH_INTERNAL.match(f)]
    for rel in files:
        path = root / rel
        if not path.is_file():
            continue
        for no, why in dict.fromkeys((no, why) for no, _kind, why in math_issues(text(path))):
            errors.append(f"{rel}:{no}: {why} (developer.md §34.2)")
    notes.append(f"info: {len(files)} Markdown file(s) checked (internal records under docs/developer/, docs/handoff/ "
                 f"and docs/*_plan.md, docs/*_design.md are skipped)")
    return errors, notes


def guide_date_lines(source: str) -> list[int]:
    """ユーザーガイドの本文で日付(YYYY-MM-DD)を含む行の番号。見出しに GUIDE_DATE_TABLE を含む節(より深い見出しの
    小節を含み、同じか浅い次の見出しまで)、脚注の定義の行、コードブロック・コードスパン・HTML のコメントの中は除く"""
    lines = source.split("\n")
    body = [False] * len(lines)
    fence, table = None, 0          # fence: 開いているコードブロックの区切り。table: 日付を置く節の見出しの深さ(0 は節の外)
    for i, line in enumerate(lines):
        m = ANY_FENCE.match(line)
        if fence:
            if m and m.group(2)[0] == fence[0] and len(m.group(2)) >= len(fence) and not m.group(3).strip():
                fence = None
            continue
        if m and not (m.group(2)[0] == "`" and "`" in m.group(3)):
            fence = m.group(2)
            continue
        h = ATX_HEADING.match(line)
        if h:
            if table and len(h.group(1)) <= table:
                table = 0
            if not table and GUIDE_DATE_TABLE.search(line):
                table = len(h.group(1))
        body[i] = not table and not FOOTNOTE_DEF.match(line)
    out, i = [], 0
    while i < len(lines):           # コードスパンとコメントは、本文の続いた行(段落)ごとに伏せる(行をまたぐ形も)
        if not (body[i] and lines[i].strip()):
            i += 1
            continue
        j = i
        while j < len(lines) and body[j] and lines[j].strip():
            j += 1
        masked = mask_inline("\n".join(lines[i:j])).split("\n")
        out += [i + 1 + k for k, row in enumerate(masked) if GUIDE_DATE.search(row)]
        i = j
    return out


def check_dates(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    files = [f for f in md_files(root) if GUIDE_PAGES.match(f)]
    for rel in files:
        path = root / rel
        if not path.is_file():
            continue
        for no in guide_date_lines(text(path)):
            errors.append(f"{rel}:{no}: a date (YYYY-MM-DD) in the body of the users guide. Describe the current "
                          f"behaviour in the present tense, and list a change that altered results in the table of "
                          f"the section headed 結果が変わった変更 / Changes that altered results (developer.md §35.36)")
    notes.append(f"info: {len(files)} users-guide page(s) checked")
    return errors, notes


def github_slug(heading: str) -> str:
    """GitHub が見出しに付ける id(リンクの #…)。コードスパン・リンク・HTML のタグは表示の文字にし、小文字にして、
    GitHub の語の文字(\\p{Word})にあたる文字(Unicode の L)・結合文字(M)・10 進の数字(Nd)・文字の数字(Nl)・連結の
    句読点(Pc。_ など)と、空白・- だけを残し、空白を - にする。①・²・½ などのその他の数字(No)は消える(GitHub と同じ)"""
    s = re.sub(r"`([^`]*)`", r"\1", heading)
    s = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"<[^>]+>", "", s).replace("\\", "")
    keep = ("Nd", "Nl", "Pc")
    return "".join(c for c in s.lower()
                   if c in " -" or unicodedata.category(c)[0] in "LM" or unicodedata.category(c) in keep).replace(" ", "-")


def md_headings(source: str) -> list[tuple[int, int, str, str]]:
    """コードブロックの外の ATX 見出し → [(行番号, 深さ, 見出しの文, id)]。同じ id の 2 つ目からは -1・-2 … を付ける
    (GitHub と同じ。深さによらず数える)"""
    out, seen, fence = [], Counter(), None
    for no, line in enumerate(source.split("\n"), 1):
        m = FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            continue
        if m:
            fence = m.group(1)
            continue
        h = ATX_TEXT.match(line)
        if h:
            slug = github_slug(h.group(2))
            n = seen[slug]
            seen[slug] += 1
            out.append((no, len(h.group(1)), h.group(2), slug if n == 0 else f"{slug}-{n}"))
    return out


def pagetoc_lines(source: str) -> list[str]:
    """ページの ## の見出し(PAGETOC_SKIP を除く)から作る目次の行。番号付きの見出し「N. 文」は「N. [文](#id)」、
    番号のない見出しは「- [文](#id)」"""
    out = []
    for _, level, title, slug in md_headings(source):
        if level != 2 or title.strip() in PAGETOC_SKIP:
            continue
        m = HEADING_NUMBER.match(title)
        out.append(f"{m.group(1)}. [{m.group(2)}](#{slug})" if m else f"- [{title}](#{slug})")
    return out


def check_pagetoc(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    checked = 0
    for rel in (f for f in md_files(root)
                if PAGETOC_PAGE.match(f) and not PAGETOC_NOT.match(f) and not MATH_INTERNAL.match(f)):
        path = root / rel
        if not path.is_file():
            continue
        source = text(path)
        lines = source.split("\n")
        label = PAGETOC_LABEL["en" if "/en/" in f"/{rel}" else "ja"]
        want = pagetoc_lines(source)
        if len(want) < PAGETOC_MIN:
            continue
        checked += 1
        first = next(no for no, level, _, _ in md_headings(source) if level == 2)
        at = [no for no, line in enumerate(lines, 1) if line.strip() == label]
        if not at:
            errors.append(f"{rel}: no table of contents. Before the first ## heading (line {first}), after the opening "
                          f"paragraphs, write {label}, a blank line and one line per ## heading, starting with "
                          f"{want[0]!r} (developer.md §174)")
            continue
        for no in at[1:]:
            errors.append(f"{rel}:{no}: a second {label}; a page has one table of contents (developer.md §174)")
        start = at[0]
        if start > first:
            errors.append(f"{rel}:{start}: the table of contents comes after the first ## heading (line {first}); "
                          f"put it before (developer.md §174)")
        if start >= len(lines) or lines[start].strip():
            errors.append(f"{rel}:{start}: write a blank line after {label} (developer.md §174)")
            continue
        got, i = [], start + 1
        while i < len(lines) and lines[i].strip():
            got.append((i + 1, lines[i]))
            i += 1
        for k in range(max(len(got), len(want))):
            if k >= len(got):
                errors.append(f"{rel}:{start}: the table of contents lacks {want[k]!r}"
                              + (f" and {len(want) - k - 1} more line(s)" if len(want) - k > 1 else "")
                              + " (one line per ## heading of the page, in order. developer.md §174)")
                break
            no, line = got[k]
            if k >= len(want):
                errors.append(f"{rel}:{no}: {line!r} is not a ## heading of the page; the table of contents has "
                              f"{len(want)} line(s) (developer.md §174)")
                break
            if line != want[k]:
                errors.append(f"{rel}:{no}: the table of contents should read {want[k]!r} here (one line per ## "
                              f"heading of the page, in order; found {line!r}. developer.md §174)")
                break
    notes.append(f"info: {checked} page(s) with a table of contents checked "
                 "(users guide, docs, examples, tests, tutorials)")
    return errors, notes


def md_link_targets(source: str):
    """コードブロック・コードスパン・HTML のコメントの外の Markdown のリンク先 → [(行番号, リンク先)]"""
    lines, fence = source.split("\n"), None
    for i, line in enumerate(lines):
        m = FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            lines[i] = ""
        elif m:
            fence = m.group(1)
            lines[i] = ""
    body = HTML_COMMENT.sub(lambda c: "\n" * c.group(0).count("\n"), "\n".join(lines))
    for no, line in enumerate(body.split("\n"), 1):
        for link in MD_LINK.finditer(CODE_SPAN.sub(lambda c: " " * len(c.group(0)), line)):
            yield no, link.group(2)


def md_anchors(source: str) -> set[str]:
    """ページの中でリンクの #… が指せる名前: 見出しの id と <a id="…">・<a name="…">(コードブロックの外)"""
    names = {slug for _, _, _, slug in md_headings(source)}
    for _, block in md_blocks(source):
        names.update(HTML_ANCHOR.findall(block))
    return names


def check_anchors(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    files = [f for f in md_files(root) if not MATH_INTERNAL.match(f)]
    cache: dict[str, set[str]] = {}
    links = 0
    for rel in files:
        path = root / rel
        if not path.is_file():
            continue
        for no, target in md_link_targets(text(path)):
            if URL_SCHEME.match(target) or "#" not in target:
                continue
            part, frag = target.split("#", 1)
            frag = unquote(frag)
            if not frag:
                continue
            dest = posixpath.normpath(posixpath.join(posixpath.dirname(rel), unquote(part))) if part else rel
            if dest.startswith("../") or not (root / dest).is_file():
                errors.append(f"{rel}:{no}: the link {target} points to a file that does not exist")
                continue
            if not dest.endswith(".md"):
                continue
            links += 1
            if dest not in cache:
                cache[dest] = md_anchors(text(root / dest))
            if frag not in cache[dest]:
                near = difflib.get_close_matches(frag, sorted(cache[dest]), n=1)
                errors.append(f"{rel}:{no}: #{frag} names no heading or <a id> in {dest}"
                              + (f" (closest: #{near[0]})" if near else "")
                              + ". Change the link when a heading is renamed (developer.md §174)")
    notes.append(f"info: {links} link(s) to a heading or <a id> checked in {len(files)} Markdown file(s) "
                 f"(internal records under docs/developer/, docs/handoff/ and docs/*_plan.md, docs/*_design.md are "
                 f"skipped)")
    return errors, notes


def table_delimiter(line: str) -> int:
    """GFM の表の区切り行(|---|:--:| の形で、| を含む)ならセルの数、そうでなければ 0"""
    if "|" not in line:
        return 0
    cells = table_cells(line)
    return len(cells) if all(TABLE_DELIM_CELL.fullmatch(c) for c in cells) else 0


def table_issues(source: str) -> tuple[int, list[tuple[int, int, int, str]]]:
    """GFM の表の書き方の誤り(developer.md §178)→ (表の数, [(行番号, セルの数, 区切り行のセルの数, 種類)])。種類は
    header(見出しの行のセルの数が区切り行と違う)、row(本文の行のセルの数が違う)、after(表の直後に空行がない。セルの数は 0)。
    区切り行の直前の | を含む行を見出しの行、区切り行に続く \\ の付かない | を含む行を本文の行として読み(字下げと引用の >
    は外す)、空行(引用の中では > だけの行)かファイルの終わりで表を終える。| を含まない行が来たら、空行なしで続けた行と
    する。コードブロックの中は読まない"""
    out, tables = [], 0
    lines = source.split("\n")
    fence, i = None, 0          # fence: 開いているコードブロックの区切り(``` など)
    while i < len(lines):
        body = TABLE_LEAD.sub("", lines[i])
        m = ANY_FENCE.match(body)
        if fence:
            if m and m.group(2)[0] == fence[0] and len(m.group(2)) >= len(fence) and not m.group(3).strip():
                fence = None
            i += 1
            continue
        if m and not (m.group(2)[0] == "`" and "`" in m.group(3)):
            fence = m.group(2)
            i += 1
            continue
        n = table_delimiter(lines[i + 1]) if "|" in body and i + 1 < len(lines) else 0
        if not n:
            i += 1
            continue
        tables += 1
        k = len(table_cells(lines[i]))
        if k != n:
            out.append((i + 1, k, n, "header"))
        i += 2
        while i < len(lines):
            body = TABLE_LEAD.sub("", lines[i]).strip()
            if not body:
                break
            if not CELL_PIPE.search(body):
                out.append((i + 1, 0, n, "after"))
                break
            k = len(table_cells(lines[i]))
            if k != n:
                out.append((i + 1, k, n, "row"))
            i += 1
    return tables, out


def check_tables(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    files = md_files(root)
    tables = 0
    for rel in files:
        path = root / rel
        if not path.is_file():
            continue
        count, issues = table_issues(text(path))
        tables += count
        for no, k, n, kind in issues:
            if kind == "header":
                errors.append(f"{rel}:{no}: the header row of the table has {k} cells but the delimiter row under it "
                              f"has {n}, so the table is not rendered. {TABLE_PIPE_HINT}")
            elif kind == "after":
                errors.append(f"{rel}:{no}: no blank line between the table and this line; GitHub takes a text line "
                              f"here into the table as a row. Put a blank line after every table (developer.md §178)")
            elif k > n:
                errors.append(f"{rel}:{no}: the table row has {k} cells but the delimiter row has {n}; the cells "
                              f"beyond it are not shown. {TABLE_PIPE_HINT}")
            else:
                errors.append(f"{rel}:{no}: the table row has {k} cells but the delimiter row has {n}; write every "
                              f"cell (an empty one as | |) (developer.md §178)")
    notes.append(f"info: {tables} table(s) in {len(files)} Markdown file(s) checked")
    return errors, notes


SRC_DIR = "src"
SRC_MAKEFILE = "src/Makefile"
PAR_MODULE, PAR_TOKEN = "m_parallel", "$(PAR_OBJ)"     # 並列層: モジュール名と、依存行での書き方(MODE で実装が替わる)
F_MODULE = re.compile(r"^\s*module\s+(\w+)\s*$", re.I)
F_SUBMODULE = re.compile(r"^\s*submodule\s*\(\s*(\w+)\s*(?::\s*(\w+)\s*)?\)\s*(\w+)", re.I)
F_USE = re.compile(r"^\s*use(?:\s*,\s*(non_intrinsic|intrinsic)\s*::\s*|\s*::\s*|\s+)(\w+)\s*(?:,|$)", re.I)
MAKE_RULE = re.compile(r"^(\S+)\s*:(?!=)\s*(.*)$")
MAKE_OBJECT = re.compile(r"^(\w+)\.o$")


def footnote_paren_issues(source: str) -> list[tuple[int, str]]:
    """脚注の参照の直後に空白なしで ( が続く箇所 → [(参照の位置, 参照)]。
    コードブロック・コードスパン・HTML のコメントの中は除く"""
    out = []
    for start, block in md_blocks(source):
        masked = mask_inline(block)
        for m in FOOTNOTE_PAREN.finditer(masked):
            out.append((start + m.start(), block[m.start():m.end() - 1]))
    return out


def check_footnotes(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    files = md_files(root)
    for rel in files:
        path = root / rel
        if not path.is_file():
            continue
        source = text(path)
        for pos, ref in footnote_paren_issues(source):
            no = source.count("\n", 0, pos) + 1
            errors.append(f"{rel}:{no}: the footnote {ref} is followed by '(' with no space; {ref}(…) is the form "
                          f"of an inline link, which drops the footnote when the parentheses hold no space. Put the "
                          f"footnote after the parenthetical, or move the parenthetical elsewhere in the sentence "
                          f"(developer.md §34.2, §34.22)")
    notes.append(f"info: {len(files)} Markdown file(s) checked")
    return errors, notes


def fortran_code(line: str) -> str:
    """1 行から、文字列定数の中身とコメントを除いた部分(継続行にまたがる文字列定数は扱わない)"""
    out, quote = [], ""
    for ch in line:
        if quote:
            if ch == quote:
                quote = ""
            continue
        if ch in "'\"":
            quote = ch
            continue
        if ch == "!":
            break
        out.append(ch)
    return "".join(out)


def fortran_modules(source: str):
    """(定義するモジュール・サブモジュールの名前, サブモジュールの親の名前, use するモジュール → 最初の行番号)。名前は小文字"""
    defined: list[str] = []
    parents: list[tuple[str, int]] = []
    used: dict[str, int] = {}
    for no, raw in enumerate(source.split("\n"), 1):
        for part in fortran_code(raw).split(";"):
            m = F_MODULE.match(part)
            if m:
                defined.append(m.group(1).lower())
                continue
            m = F_SUBMODULE.match(part)
            if m:
                defined.append(m.group(3).lower())
                parents.append(((m.group(2) or m.group(1)).lower(), no))
                continue
            m = F_USE.match(part)
            if m and (m.group(1) or "").lower() != "intrinsic":
                used.setdefault(m.group(2).lower(), no)
    return defined, parents, used


def makefile_rules(source: str):
    """Makefile の「ターゲット: 依存先」の行を (ターゲット, 依存先の並び, 行番号) で返す。\\ の継続を連結し、
    コメントとレシピ(タブで始まる行)を除く。ターゲットが `名前.o` か PAR_TOKEN の行だけを返す"""
    rules = []
    lines = source.split("\n")
    i = 0
    while i < len(lines):
        first, logical = i + 1, lines[i]
        while logical.endswith("\\") and i + 1 < len(lines):
            i += 1
            logical = logical[:-1] + " " + lines[i]
        i += 1
        if logical.startswith("\t"):
            continue
        m = MAKE_RULE.match(logical.split("#", 1)[0].rstrip())
        if m and (MAKE_OBJECT.match(m.group(1)) or m.group(1) == PAR_TOKEN):
            rules.append((m.group(1), m.group(2).split(), first))
    return rules


def check_deps(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    makefile = root / SRC_MAKEFILE
    sources = sorted((root / SRC_DIR).glob("*.f90"))
    if not makefile.is_file() or not sources:
        return [f"{SRC_MAKEFILE} or {SRC_DIR}/*.f90 not found"], notes
    par_prefix = PAR_MODULE + "_"

    def token(stem: str) -> str:
        return PAR_TOKEN if stem.startswith(par_prefix) else stem + ".o"

    # モジュール → 定義するファイル。並列層は実装のファイルが複数あってよい(どれも PAR_TOKEN)
    info = {path.stem: fortran_modules(text(path)) for path in sources}
    owner: dict[str, set[str]] = {}
    for stem, (defined, _parents, _used) in info.items():
        for name in defined:
            owner.setdefault(name, set()).add(stem)
    for name, stems in sorted(owner.items()):
        if len({token(s) for s in stems}) > 1 or (len(stems) > 1 and token(min(stems)) != PAR_TOKEN):
            errors.append(f"module {name} is defined in {len(stems)} files "
                          f"({', '.join(f'{SRC_DIR}/{s}.f90' for s in sorted(stems))})")

    # ファイルごとの「依存行に要るオブジェクト → (理由, 行番号)」。並列層の実装は PAR_TOKEN の 1 つにまとめる
    need: dict[str, dict[str, tuple[str, str, int]]] = {}
    for stem, (_defined, parents, used) in info.items():
        mine = need.setdefault(token(stem), {})
        for name, no, why in [(n, no, "is a submodule of") for n, no in parents] + \
                             [(n, no, "uses") for n, no in used.items()]:
            for other in sorted(owner.get(name, ())):
                if token(other) != token(stem):
                    mine.setdefault(token(other), (f"{SRC_DIR}/{stem}.f90", f"{why} {name}", no))

    have: dict[str, set[str]] = {}
    known = set(need)
    for target, deps, no in makefile_rules(text(makefile)):
        where = f"{SRC_MAKEFILE}:{no}"
        by_name = f"the parallel layer is written as {PAR_TOKEN} (its implementation file depends on MODE)"
        if target not in known:
            if target[:-2] in info:
                errors.append(f"{where}: {target} has a dependency line; {by_name}")
            else:
                errors.append(f"{where}: {target} has a dependency line but {SRC_DIR}/{target[:-2]}.f90 does not exist")
            continue
        listed = have.setdefault(target, set())
        for dep in deps:
            if dep in known:
                listed.add(dep)
            elif MAKE_OBJECT.match(dep) and dep[:-2] in info:
                errors.append(f"{where}: {target} lists {dep}; {by_name}")
            elif MAKE_OBJECT.match(dep):
                errors.append(f"{where}: {target} lists {dep} but {SRC_DIR}/{dep[:-2]}.f90 does not exist")
            else:
                errors.append(f"{where}: {target} lists {dep}, which is not an object of {SRC_DIR}/*.f90 "
                              f"(write objects as name.o and the parallel layer as {PAR_TOKEN})")
        for dep in sorted(listed - set(need[target])):
            if dep in deps:
                why = "itself" if dep == target else f"an object whose modules {SRC_DIR}/{target[:-2]}.f90 does not use"
                if target == PAR_TOKEN and dep != target:
                    why = f"an object whose modules {SRC_DIR}/{par_prefix}*.f90 do not use"
                errors.append(f"{where}: {target} lists {dep}, {why} (remove it; indirect dependencies are "
                              f"carried by the lines of the objects it does use. developer.md §3)")
    count = 0
    for target in sorted(need):
        for dep, (path, why, no) in sorted(need[target].items()):
            count += 1
            if dep not in have.get(target, ()):
                errors.append(f"{SRC_MAKEFILE}: {target} must depend on {dep} ({path}:{no} {why}; "
                              f"a missing dependency breaks make -j. developer.md §3)")
    notes.append(f"info: {len(sources)} source file(s), {len(have)} dependency line target(s), "
                 f"{count} dependency(ies) on own modules")
    return errors, notes


# ---- omp: OpenMP の parallel 構文のデータ共有属性(developer.md §8.2)
OMP_DIRS = ("src", "utils", "bmi")
OMP_SENTINEL = re.compile(r"^\s*!\$omp(?=[\s&]|$)(.*)$", re.I)
OMP_CONDITIONAL = re.compile(r"^(\s*)!\$(\s.*)$")           # 条件付きコンパイルの行 `!$ 文`(OpenMP のビルドではコード)
OMP_DEFAULT_NONE = re.compile(r"\bdefault\s*\(\s*none\s*\)")
OMP_SHARED = re.compile(r"\bshared\s*\(([^)]*)\)")
OMP_GUARD = re.compile(r"(end )?(critical|single|master|masked)\b")   # 同時には 1 スレッドしか実行しないブロック
OMP_DO_VAR = re.compile(r"(?:\d+\s+)?(?:\w+\s*:\s*)?do\s+(?:\d+\s*,?\s*)?(\w+)\s*=(?!=)", re.I)
OMP_IF = re.compile(r"(?:\d+\s+)?if\s*\(", re.I)
OMP_ASSIGN = re.compile(r"(\w+)\s*=(?!=)")
# shared に載せた名前に構文の中で書いている既知の箇所(ファイル → 名前。小文字)。直すまで報告しない。
# 一覧は減る向きにだけ変える。いまは空(旧互換 STG の Mm・Nm・QF・ITER は 2026-12-17 に直した。developer.md §164.5)
OMP_SHARED_WRITE_PENDING: dict[str, set[str]] = {}


def omp_directives(lines: list[str]) -> list[tuple[int, int, str]]:
    """自由形式の OpenMP の指示行を、継続行をつないで (最初の行番号, 最後の行番号, 本文) で返す。
    本文は小文字で、空白を 1 つに詰め、指示行の中のコメントを除く"""
    out = []
    i = 0
    while i < len(lines):
        m = OMP_SENTINEL.match(lines[i])
        if not m:
            i += 1
            continue
        first, parts = i, []
        while True:
            body = m.group(1).split("!")[0].strip()
            if body.startswith("&"):
                body = body[1:].strip()
            more = body.endswith("&")
            parts.append(body[:-1].strip() if more else body)
            m = OMP_SENTINEL.match(lines[i + 1]) if more and i + 1 < len(lines) else None
            if not m:               # 継続しない(継続先が指示行でない場合はコンパイラが誤りにする)
                break
            i += 1
        out.append((first + 1, i + 1, " ".join(" ".join(parts).lower().split())))
        i += 1
    return out


def omp_written(part: str):
    """文が `名前 = …`(添字・成分なし)なら (名前, "assigned")、`do 名前 = …` なら (名前, "a DO variable")。
    `if (…) 文` は中の文を読む。名前は小文字。どちらでもなければ None"""
    stmt = part.strip()
    m = OMP_DO_VAR.match(stmt)
    if m:
        return m.group(1).lower(), "a DO variable"
    m = OMP_IF.match(stmt)
    if m:
        depth, i = 1, m.end()
        while i < len(stmt) and depth:
            depth += {"(": 1, ")": -1}.get(stmt[i], 0)
            i += 1
        stmt = stmt[i:].strip()
    m = OMP_ASSIGN.match(stmt)
    return (m.group(1).lower(), "assigned") if m else None


def omp_issues(rel: str, source: str, pending: set[str], index: "FortranIndex | None" = None,
               functions: set[str] | None = None, checked: list[int] | None = None) -> tuple[list[str], int, set[str]]:
    """(問題, parallel 構文の数, 見つかった保留中の名前)。index があれば検査の 4 も行い、調べた実引数の数を checked[0] に足す"""
    lines = source.split("\n")
    directives = omp_directives(lines)
    statements = numbered_statements(lines) if index is not None else []
    errors: list[str] = []
    found: set[str] = set()
    count = 0
    k = 0
    while k < len(directives):
        first, last, body = directives[k]
        if not re.match(r"parallel\b", body):
            if re.match(r"end parallel\b", body):
                errors.append(f"{rel}:{first}: `!$omp {body}` has no `!$omp parallel` before it")
            k += 1
            continue
        count += 1
        if not OMP_DEFAULT_NONE.search(body):
            name = re.match(r"parallel(?: (?:do|sections|workshare)\b)?", body).group(0)
            errors.append(f"{rel}:{first}: `!$omp {name}` without default(none) (write default(none) and list every "
                          f"variable of the construct in shared, private or reduction, so that a forgotten private "
                          f"is a compile error. developer.md §8.2)")
        end = k + 1
        while end < len(directives) and not re.match(r"(end )?parallel\b", directives[end][2]):
            end += 1
        if end == len(directives) or not directives[end][2].startswith("end "):
            errors.append(f"{rel}:{first}: the parallel construct is not closed by `!$omp end parallel` or "
                          f"`!$omp end parallel do` before the next parallel construct or the end of the file "
                          f"(close every construct and do not nest them; the check reads the extent from the end "
                          f"directive. developer.md §8.2)")
            k = end
            continue
        shared = {name.strip() for clause in OMP_SHARED.findall(body) for name in clause.split(",")} - {""}
        inner = {d[0]: d for d in directives[k + 1:end]}
        guard, atomic, continued = 0, False, False
        guarded: set[int] = set()                       # critical などの中のコードの行
        no = last + 1
        while no < directives[end][0]:
            if no in inner:
                m = OMP_GUARD.match(inner[no][2])
                if m:
                    guard += -1 if m.group(1) else 1
                elif re.match(r"atomic\b", inner[no][2]):
                    atomic = True
                no = inner[no][1] + 1
                continue
            raw = lines[no - 1]
            m = OMP_CONDITIONAL.match(raw)
            code = fortran_code(m.group(1) + "  " + m.group(2) if m else raw)
            if guard:
                guarded.add(no)
            if code.strip():
                parts = code.split(";")
                for part in (parts[1:] if continued else parts):
                    hit = omp_written(part)
                    if hit and hit[0] in shared and guard == 0 and not atomic:
                        if hit[0] in pending:
                            found.add(hit[0])
                        else:
                            errors.append(f"{rel}:{no}: `{hit[0]}` is listed in shared(...) of the parallel construct "
                                          f"at line {first} and is {hit[1]} here, so every thread writes the same "
                                          f"variable (a data race). List it in private or reduction, or put the "
                                          f"statement in a critical construct (developer.md §8.2)")
                    if part.strip():
                        atomic = False
                continued = code.rstrip().endswith("&")
            no += 1
        if index is not None:
            body = [(n, st) for n, st in statements if last < n < directives[end][0] and n not in guarded]
            issues, n_args = omp_argument_issues(rel, first, body, shared, index, functions or set())
            errors += issues
            if checked is not None:
                checked[0] += n_args
        k = end + 1
    return errors, count, found


# 検査 omp の 4(developer.md §8.1・§168.7): shared の組み込み型のスカラーを、構文の中で intent(in)・value でない仮引数に
# 渡さない。手続きの定義・総称名・型束縛・手続きポインタの成分・宣言を src/・utils/・bmi/ から読む
F_TYPES = r"(?:real|integer|logical|complex|character|double\s*precision)"
F_UNIT_START = re.compile(r"(module|program)\s+(\w+)$")
F_SUBMODULE_START = re.compile(r"submodule\s*\(\s*(?:\w+\s*:\s*)?(\w+)\s*\)\s*(\w+)$")
F_UNIT_END = re.compile(r"end\s*(?:module|submodule|program)\b")
F_PROC_START = re.compile(r"(?:(?:pure|elemental|impure|recursive|non_recursive|module)\s+|"
                          r"(?:" + F_TYPES + r"|type|class)\s*(?:\([^()]*\))?\s+)*(subroutine|function)\s+(\w+)\s*"
                          r"(?:\(([^()]*)\))?")
F_PROC_END = re.compile(r"end\s*(?:subroutine|function)\b")
F_INTERFACE = re.compile(r"(abstract\s+)?interface\b\s*(\w*)\s*$")
F_INTERFACE_END = re.compile(r"end\s*interface\b")
F_MODULE_PROCEDURE = re.compile(r"(?:module\s+)?procedure\s*(?:::)?\s*(\w+(?:\s*,\s*\w+)*)$")
F_TYPE_START = re.compile(r"type\s*(?:,[^:]*)?(?:::)?\s*(\w+)$")
F_TYPE_END = re.compile(r"end\s*type\b")
F_BINDING = re.compile(r"procedure\s*(?:,([^:]*))?::\s*(.+)$")
F_GENERIC_BINDING = re.compile(r"generic\s*(?:,[^:]*)?::\s*(\w+)\s*=>\s*(.+)$")
F_PROC_DECL = re.compile(r"procedure\s*\(\s*(\w+)\s*\)\s*(?:,([^:]*))?::\s*(.+)$")
F_DECL = re.compile(r"(" + F_TYPES + r"|type\s*\(|class\s*\()[^:]*::")
F_INTRINSIC_DECL = re.compile(F_TYPES + r"\b")
F_CALL = re.compile(r"(?:\d+\s+)?call\s+(.+)$")
F_IF = re.compile(r"(?:\d+\s+)?if\s*\(")
F_KEYWORD = re.compile(r"(\w+)\s*=(?![=>])\s*(.*)$")
# 出力の引数を持つ組み込みのサブルーチン: 仮引数の名前と、書くかどうか(intent が in でない)
F_INTRINSIC_SUBROUTINES = {
    "random_number": [("harvest", True)], "random_seed": [("size", True), ("put", False), ("get", True)],
    "cpu_time": [("time", True)], "system_clock": [("count", True), ("count_rate", True), ("count_max", True)],
    "date_and_time": [("date", True), ("time", True), ("zone", True), ("values", True)],
    "get_command": [("command", True), ("length", True), ("status", True)],
    "get_command_argument": [("number", False), ("value", True), ("length", True), ("status", True)],
    "get_environment_variable": [("name", False), ("value", True), ("length", True), ("status", True),
                                 ("trim_name", False)],
    "execute_command_line": [("command", False), ("wait", False), ("exitstat", True), ("cmdstat", True),
                             ("cmdmsg", True)],
    "move_alloc": [("from", True), ("to", True)],
    "mvbits": [("from", False), ("frompos", False), ("len", False), ("to", True), ("topos", False)],
}


def numbered_statements(lines: list[str]) -> list[tuple[int, str]]:
    """自由形式のソースの文を、継続行をつないで (最初の行番号, 本文) で返す。本文は小文字で空白を 1 つに詰め、
    文字列定数の中身とコメントを除く。`;` で区切った文は分ける。OpenMP の指示行は除き、条件付きコンパイルの
    行 `!$ 文` はコードとして読む"""
    out, buf, first = [], [], 0
    for no, raw in enumerate(lines, 1):
        if OMP_SENTINEL.match(raw):
            continue
        m = OMP_CONDITIONAL.match(raw)
        code = fortran_code(m.group(1) + "  " + m.group(2) if m else raw).strip()
        if not code:
            continue
        if buf and code.startswith("&"):
            code = code[1:].strip()
        if not buf:
            first = no
        more = code.endswith("&")
        buf.append(code[:-1] if more else code)
        if not more:
            for part in " ".join(buf).split(";"):
                if part.strip():
                    out.append((first, " ".join(part.lower().split())))
            buf = []
    return out


def fortran_split(text_: str, sep: str = ",") -> list[str]:
    """括弧の外の sep で分ける"""
    out, cur, depth = [], [], 0
    for ch in text_:
        depth += {"(": 1, "[": 1, ")": -1, "]": -1}.get(ch, 0)
        if ch == sep and depth == 0:
            out.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    out.append("".join(cur).strip())
    return out


def fortran_entities(entities: str) -> dict[str, bool]:
    """宣言の `::` の後の並び → {名前: 配列か(名前の後に括弧がある)}"""
    out = {}
    for item in fortran_split(entities):
        m = re.match(r"(\w+)\s*(\()?", item.split("=")[0].strip())
        if m:
            out[m.group(1)] = bool(m.group(2))
    return out


def fortran_closing(text_: str, start: int) -> int:
    """text_[start] の "(" に対応する ")" の次の位置(閉じていなければ len)"""
    depth = 0
    for i in range(start, len(text_)):
        depth += {"(": 1, ")": -1}.get(text_[i], 0)
        if depth == 0:
            return i + 1
    return len(text_)


class FortranIndex:
    """手続きの定義(仮引数と、宣言の属性)・総称名・型束縛・手続きポインタの成分と、有効範囲ごとの宣言"""

    def __init__(self):
        self.procs: dict[str, list[dict]] = {}          # 名前 → 有効範囲(subroutine・function。インターフェースの本体を含む)
        self.generic: dict[str, set[str]] = {}          # 総称名 → 個別の名前(型束縛の generic は "%名前")
        self.bindings: dict[str, set[tuple]] = {}       # 型束縛の名前 → {(実装の名前, 渡す実体の仮引数 or None)}
        self.pointers: dict[str, set[tuple]] = {}       # 手続きポインタの成分 → {(型の名前, 渡す実体の仮引数 or None)}
        self.proc_vars: dict[str, set[str]] = {}        # 手続きの仮引数・手続きポインタの変数 → {型の名前}
        self.units: dict[str, dict] = {}                # モジュール・プログラムの名前 → 有効範囲
        self.scopes: dict[str, list[dict]] = {}         # ファイル → 有効範囲(行の範囲・宣言・親)

    def add_files(self, root: Path, files: list[Path]) -> dict[str, list[str]]:
        sources = {}
        for path in files:
            rel = path.relative_to(root).as_posix()
            sources[rel] = text(path).split("\n")
            self._read(rel, numbered_statements(sources[rel]))
        return sources

    @staticmethod
    def _passed(attrs: str):
        """型束縛・手続きポインタの属性 → 渡す実体の仮引数(nopass なら None、pass(名前) ならその名前、既定は "")"""
        attrs = attrs.replace(" ", "")
        if "nopass" in attrs.split(","):
            return None
        m = re.search(r"\bpass\((\w+)\)", attrs)
        return m.group(1) if m else ""

    def _read(self, rel: str, statements: list[tuple[int, str]]):
        stack: list[dict] = []
        scopes = self.scopes.setdefault(rel, [])
        iface = None                    # 開いているインターフェース・ブロック {"name"}(総称名のないときは "")
        in_type, type_contains = False, False
        for no, st in statements:
            if F_UNIT_END.match(st):
                while stack and stack[-1]["kind"] not in ("module", "program"):
                    stack.pop()["last"] = no
                if stack:
                    stack.pop()["last"] = no
                continue
            m = F_UNIT_START.match(st) or F_SUBMODULE_START.match(st)
            if m and not st.startswith(("module procedure", "module subroutine", "module function")):
                sub = st.startswith("submodule")
                scope = {"kind": "program" if st.startswith("program") else "module", "name": m.group(2),
                         "parent": None, "host_unit": m.group(1) if sub else None, "decls": {}, "dummies": [],
                         "first": no, "last": None, "spec": True}
                self.units[scope["name"]] = scope
                scopes.append(scope)
                stack.append(scope)
                continue
            if F_INTERFACE_END.match(st):
                iface = None
                continue
            m = F_INTERFACE.match(st)
            if m:
                iface = {"name": m.group(2)}
                continue
            if iface is not None and not (stack and stack[-1].get("interface_body")):
                m = F_MODULE_PROCEDURE.match(st)
                if m and iface["name"]:
                    self.generic.setdefault(iface["name"], set()).update(
                        x.strip() for x in m.group(1).split(","))
                    continue
            if in_type:
                if F_TYPE_END.match(st):
                    in_type = False
                elif st == "contains":
                    type_contains = True
                elif (m := F_PROC_DECL.match(st)):
                    passed = self._passed(m.group(2) or "")
                    for name in fortran_entities(m.group(3)):
                        self.pointers.setdefault(name, set()).add((m.group(1), passed))
                elif type_contains and (m := F_GENERIC_BINDING.match(st)):
                    self.generic.setdefault("%" + m.group(1), set()).update(
                        "%" + x.strip() for x in m.group(2).split(","))
                elif type_contains and (m := F_BINDING.match(st)):
                    passed = self._passed(m.group(1) or "")
                    for item in m.group(2).split(","):
                        binding, _, impl = item.partition("=>")
                        self.bindings.setdefault(binding.strip(), set()).add(((impl or binding).strip(), passed))
                continue
            m = F_TYPE_START.match(st)
            if m and not st.startswith(("type(", "type (")):
                in_type, type_contains = True, False
                continue
            if F_PROC_END.match(st):
                if stack and stack[-1]["kind"] == "procedure":
                    stack.pop()["last"] = no
                continue
            m = F_PROC_START.match(st)
            if m and m.end() == len(st) or (m and st[m.end():].lstrip().startswith(("result", "bind"))):
                scope = {"kind": "procedure", "function": m.group(1) == "function", "name": m.group(2),
                         "parent": stack[-1] if stack else None, "host_unit": None, "decls": {},
                         "dummies": [x.strip() for x in (m.group(3) or "").split(",") if x.strip()],
                         "first": no, "last": None, "spec": True, "interface_body": iface is not None}
                self.procs.setdefault(scope["name"], []).append(scope)
                if iface is not None and iface["name"]:
                    self.generic.setdefault(iface["name"], set()).add(scope["name"])
                scopes.append(scope)
                stack.append(scope)
                continue
            if st == "contains" and stack:
                stack[-1]["spec"] = False
                continue
            if stack and stack[-1]["spec"] and (m := F_PROC_DECL.match(st)):
                for name in fortran_entities(m.group(3)):
                    self.proc_vars.setdefault(name, set()).add(m.group(1))
                    stack[-1]["decls"][name] = (False, False, "procedure")
                continue
            if stack and stack[-1]["spec"] and F_DECL.match(st):
                head, _, entities = st.partition("::")
                intrinsic = bool(F_INTRINSIC_DECL.match(head))
                array_attr = bool(re.search(r"\bdimension\s*\(", head))
                for name, shaped in fortran_entities(entities).items():
                    old = stack[-1]["decls"].get(name)
                    attrs = head + ("," + old[2] if old else "")
                    stack[-1]["decls"][name] = (intrinsic if not old else old[0], shaped or array_attr or
                                                bool(old and old[1]), attrs)

    def enclosing(self, rel: str, line: int):
        best = None
        for scope in self.scopes.get(rel, []):
            if scope["first"] <= line and (scope["last"] is None or line <= scope["last"]):
                if best is None or scope["first"] >= best["first"]:
                    best = scope
        return best

    def declaration(self, scope, name: str, used: bool = True):
        """名前の宣言 (組み込み型か, 配列か, 属性)。手続き・親の手続き・モジュール(サブモジュールは親のモジュール)の
        順に引き、なければ(used のとき)、その名前を宣言するモジュールの宣言(どれも同じ型・形なら)。分からなければ None"""
        while scope is not None:
            if name in scope["decls"]:
                return scope["decls"][name]
            scope = scope["parent"] or self.units.get(scope.get("host_unit") or "")
        if not used:
            return None
        found = {u["decls"][name][:2] for u in self.units.values() if u["kind"] == "module" and name in u["decls"]}
        return (*found.pop(), "") if len(found) == 1 else None

    def callees(self, designator: str) -> list[tuple[dict, object]]:
        """呼び出し先の書き方(`名前`・`a%b(i)%名前`)→ [(手続きの有効範囲, 渡す実体の仮引数 or None)]"""
        out = []
        if "%" in designator:
            name = re.sub(r"\([^()]*\)", "", designator).split("%")[-1].strip()
            names = {x[1:] for x in self.generic.get("%" + name, {"%" + name})}
            for n in names:
                for impl, passed in self.bindings.get(n, set()) | self.pointers.get(n, set()):
                    out += [(scope, passed) for scope in self.procs.get(impl, [])]
            return out
        for n in self.generic.get(designator, {designator}):
            out += [(scope, None) for scope in self.procs.get(n, [])]
            out += [(scope, None) for iface in self.proc_vars.get(n, ()) for scope in self.procs.get(iface, [])]
        return out

    @staticmethod
    def dummy(scope: dict, passed, position: int | None, keyword: str | None):
        """実引数の位置(0 から)かキーワード → (仮引数の名前, 書くかどうか, intent の表示)。対応しなければ None"""
        dummies = list(scope["dummies"])
        if passed is not None and dummies:
            dummies.remove(passed if passed in dummies else dummies[0])
        if keyword is not None:
            name = keyword if keyword in dummies else None
        else:
            name = dummies[position] if position < len(dummies) else None
        if name is None:
            return None
        attrs = scope["decls"].get(name, (None, None, ""))[2].replace(" ", "")
        if re.search(r"(?:^|,)value(?:,|$)", attrs):
            return name, False, "value"
        m = re.search(r"intent\((inout|out|in)\)", attrs)
        return name, not (m and m.group(1) == "in"), f"intent({m.group(1)})" if m else "no intent"

    def functions_with_outputs(self) -> set[str]:
        """intent(in)・value でない仮引数を持つ関数を呼べる名前(通常の名前・総称名、型束縛・成分は "%名前")"""
        def writes(scope):
            return scope["function"] and any(self.dummy(scope, None, k, None)[1] for k in range(len(scope["dummies"])))
        names = {n for n, scopes in self.procs.items() if any(writes(s) for s in scopes)}
        names |= {g for g, specs in self.generic.items() if not g.startswith("%") and specs & names}
        names |= {"%" + b for table in (self.bindings, self.pointers) for b, impls in table.items()
                  if any(writes(s) for impl, _ in impls for s in self.procs.get(impl, []))}
        names |= {v for v, ifaces in self.proc_vars.items()
                  if any(writes(s) for iface in ifaces for s in self.procs.get(iface, []))}
        names |= {g for g, specs in self.generic.items() if g.startswith("%") and specs & names}
        return names


def omp_references(st: str, functions: set[str]) -> list[tuple[str, str]]:
    """文の中の呼び出し → [(呼び出し先の書き方, 実引数の並びの括弧の中)]。call 文と、functions の関数の参照"""
    out = []
    head = 0                                            # `if (…)` の後の位置
    if F_IF.match(st):
        head = fortran_closing(st, st.index("("))
    m = F_CALL.match(st[head:].strip())
    call_paren = -1                                     # call 文の実引数の並びの "(" の位置
    if m:
        rest = m.group(1).strip()
        start = len(st) - len(rest)
        if rest.endswith(")"):
            depth, k = 0, len(rest) - 1
            while k >= 0:
                depth += {")": 1, "(": -1}.get(rest[k], 0)
                if depth == 0:
                    break
                k -= 1
            designator, args = rest[:k].strip(), rest[k + 1:-1]
            if re.search(r"\w\s*$", designator):
                out.append((designator.replace(" ", ""), args))
                call_paren = start + k
            else:                                       # `call x%a(i)%p` の (i) は引数でない
                out.append((rest.replace(" ", ""), ""))
        else:
            out.append((rest.replace(" ", ""), ""))
    for fm in re.finditer(r"(%\s*)?\b(\w+)\s*\(", st):
        name = ("%" if fm.group(1) else "") + fm.group(2)
        if name not in functions or fm.end() - 1 == call_paren:
            continue
        designator = fm.group(2)
        if fm.group(1):                                 # `a(i)%b%名前(` の `a(i)%b` を後ろへたどる
            k, depth = fm.start(), 0
            while k > 0:
                ch = st[k - 1]
                if ch == ")":
                    depth += 1
                elif ch == "(":
                    if depth == 0:
                        break
                    depth -= 1
                elif depth == 0 and not (ch.isalnum() or ch in "_% "):
                    break
                k -= 1
            designator = st[k:fm.start()].replace(" ", "") + "%" + fm.group(2)
        start = st.index("(", fm.end() - 1)
        out.append((designator, st[start + 1:fortran_closing(st, start) - 1]))
    return out


def omp_argument_issues(rel: str, construct_first: int, statements: list[tuple[int, str]], shared: set[str],
                        index: FortranIndex, functions: set[str]) -> tuple[list[str], int]:
    """構文の中の文(critical などの中を除く)について、検査 omp の 4。(問題, 調べた組み込み型のスカラーの実引数の数)"""
    errors, checked = [], 0
    scope = index.enclosing(rel, construct_first)
    for no, st in statements:
        for designator, args in omp_references(st, functions):
            if not args.strip():
                continue
            if "%" not in designator and index.declaration(scope, designator, used=False) and \
                    designator not in index.proc_vars:
                continue                                # 関数と同じ名前の配列の参照
            for position, arg in enumerate(fortran_split(args)):
                keyword = None
                mk = F_KEYWORD.match(arg)
                if mk:
                    keyword, arg = mk.group(1), mk.group(2).strip()
                if arg not in shared or not re.fullmatch(r"\w+", arg):
                    continue
                name = designator.split("%")[-1]
                if name.startswith("omp_") and "%" not in designator:
                    continue                            # OpenMP の実行時の手続き(ロックの変数は共有して使う)
                decl = index.declaration(scope, arg)
                if decl is not None and (not decl[0] or decl[1]):
                    continue                            # 派生型・配列の変数
                checked += decl is not None
                # 受ける仮引数のうち書くもの(なければ None)。呼び出し先が分からなければ resolved = False
                writer, resolved = None, True
                if name in F_INTRINSIC_SUBROUTINES and "%" not in designator and name not in index.procs:
                    dummies = F_INTRINSIC_SUBROUTINES[name]
                    hits = [d for d in dummies if d[0] == keyword] if keyword else dummies[position:position + 1]
                    if hits and hits[0][1]:
                        writer = f"the intrinsic `{name}` writes its argument `{hits[0][0]}`"
                else:
                    callees = index.callees(designator)
                    resolved = bool(callees)
                    for callee, passed in callees:
                        hit = FortranIndex.dummy(callee, passed, position, keyword)
                        if hit and hit[1]:
                            writer = f"`{callee['name']}` receives it as `{hit[0]}` ({hit[2]})"
                            break
                if resolved and writer is None:
                    continue                            # intent(in)・value の仮引数だけ
                where = f"{rel}:{no}: `{arg}` is listed in shared(...) of the parallel construct at line " \
                        f"{construct_first} and is an argument of `{designator}` here"
                if not resolved:
                    errors.append(f"{where}, but the check cannot find the definition of `{designator}` in src/, "
                                  f"utils/ or bmi/, so it cannot tell whether it writes the argument (pass a private "
                                  f"copy. developer.md §8.1)")
                elif decl is None:
                    errors.append(f"{where}, and {writer}, but the check cannot find the declaration of `{arg}`, "
                                  f"so it cannot tell whether it is a scalar (declare it in the procedure or its "
                                  f"module, or pass a private copy. developer.md §8.1)")
                else:
                    errors.append(f"{where}, and {writer}, so every thread may write the same variable (a data "
                                  f"race). List it in private (developer.md §8.1・§8.2)")
    return errors, checked


def check_omp(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    if not (root / SRC_DIR).is_dir():
        return [f"{SRC_DIR}/ not found"], notes
    files = constructs = 0
    kept: list[str] = []
    seen: set[str] = set()
    paths = sorted(p for d in OMP_DIRS for p in (root / d).rglob("*.f90"))
    index = FortranIndex()
    sources = index.add_files(root, paths)
    functions = index.functions_with_outputs()
    checked = [0]
    for path in paths:
        rel = path.relative_to(root).as_posix()
        source = "\n".join(sources[rel])
        if "!$" not in source:
            continue
        pending = OMP_SHARED_WRITE_PENDING.get(rel, set())
        issues, count, found = omp_issues(rel, source, pending, index, functions, checked)
        seen.add(rel)
        files += 1 if count else 0
        constructs += count
        errors += issues
        kept += [f"{rel}: {name}" for name in sorted(found)]
        for name in sorted(pending - found):
            errors.append(f"{rel}: `{name}` is in OMP_SHARED_WRITE_PENDING but the construct no longer writes it as a "
                          f"shared variable; remove it from the list (the list only shrinks. developer.md §8.2)")
    for rel in sorted(set(OMP_SHARED_WRITE_PENDING) - seen):
        errors.append(f"{rel} is in OMP_SHARED_WRITE_PENDING but has no OpenMP directive; remove it from the list")
    notes.append(f"info: {constructs} parallel construct(s) in {files} file(s)")
    notes.append(f"info: {checked[0]} shared scalar argument(s) of calls in the constructs checked against "
                 f"{sum(len(v) for v in index.procs.values())} procedure definition(s)")
    if kept:
        notes.append(f"info: {len(kept)} known write(s) to a shared variable not reported "
                     f"(OMP_SHARED_WRITE_PENDING): {', '.join(kept)}")
    return errors, notes


FORTRAN_GLOBS = ("*.f90", "*.F90")   # リポジトリの Fortran はすべて自由形式


def fortran_files(root: Path) -> list[str]:
    """リポジトリの Fortran のソースの相対パス(git の管理下の FORTRAN_GLOBS。git がなければ root 以下)"""
    try:
        out = subprocess.run(["git", "ls-files", "-z", "--", *FORTRAN_GLOBS], cwd=root, capture_output=True,
                             check=True).stdout
        files = [f for f in out.decode("utf-8").split("\0") if f]
        if files:
            return sorted(files)
    except (OSError, subprocess.CalledProcessError):
        pass
    return sorted({p.relative_to(root).as_posix() for g in FORTRAN_GLOBS for p in root.rglob(g)
                   if ".git" not in p.parts})


def fortran_nonascii(source: str) -> list[tuple[int, str, bool]]:
    """自由形式の Fortran のソースで、コメントの外にある ASCII 以外の文字 → [(行番号, 最初の文字, 文字定数の中か)]
    (1 行に 1 つ)。文字定数の中の ! はコメントの始まりでない。'' と ""(引用符そのもの)は、閉じてすぐ開くのと同じに
    読める(文字定数の中か外かは変わらない)。文字定数の中で行末の & で継続した行は、次のコメントでない行の先頭の &
    (なければ行頭)の後から文字定数が続く。!$ で始まる行(OpenMP の指示・条件付きコンパイル)は !$ の後を文として読む"""
    found: list[tuple[int, str, bool]] = []
    quote = ""                                   # 開いている文字定数の引用符(行をまたいで続くときも)
    for no, line in enumerate(source.split("\n"), 1):
        body = line.rstrip()
        stripped = body.lstrip()
        start = len(body) - len(stripped)
        if quote:
            if not stripped or stripped.startswith("!"):
                continue                         # 継続の間のコメント行
            if stripped.startswith("&"):
                start += 1
            else:
                start = 0
        elif stripped.startswith("!$"):
            start += 2
        hit = False
        for i in range(start, len(body)):
            ch = body[i]
            if quote:
                if ch == quote:
                    quote = ""
                elif ch == "&" and i == len(body) - 1:
                    break                        # 文字定数の継続(quote は開いたまま次の行へ)
            elif ch in "'\"":
                quote = ch
            elif ch == "!":
                break
            if ord(ch) > 127 and not hit:
                found.append((no, ch, bool(quote)))
                hit = True
        else:
            quote = ""                           # 行末で閉じない文字定数(継続の & がない)はその行で終える
    return found


def check_ascii(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    files = fortran_files(root)
    if not files:
        return ["no Fortran source (*.f90) found"], notes
    for rel in files:
        try:
            source = text(root / rel)
        except UnicodeDecodeError:
            errors.append(f"{rel}: not UTF-8 text")
            continue
        for no, ch, in_string in fortran_nonascii(source):
            where = "in a character constant" if in_string else "outside comments and character constants"
            errors.append(f"{rel}:{no}: non-ASCII character {ch!r} (U+{ord(ch):04X}) {where}; run-time messages "
                          f"and other strings are ASCII only, and only comments may be written in Japanese "
                          f"(developer.md §4.1)")
    notes.append(f"info: {len(files)} Fortran source file(s) checked")
    return errors, notes


SCRIPT_GLOBS = ("*.py", "*.sh")
JAPANESE_RANGES = ((0x3000, 0x303F), (0x3040, 0x309F), (0x30A0, 0x30FF), (0x3190, 0x319F), (0x31F0, 0x31FF),
                   (0x3200, 0x32FF), (0x3300, 0x33FF), (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF),
                   (0xFF00, 0xFFEF), (0x20000, 0x2FFFF))   # CJK の句読点・仮名・漢字・全角形
STDOUT_FILE = "# stdout=file"          # 呼び出し側が標準出力をファイルへ向ける print・コマンドの印
PY_DISPLAY_FUNCS = {"print", "input", "exit", "quit", "SystemExit", "pprint"}
PY_DISPLAY_ATTRS = {("sys", "exit"), ("stdout", "write"), ("stderr", "write"), ("warnings", "warn")}
PY_ARGPARSE_FUNCS = {"ArgumentParser", "add_argument", "add_parser", "add_argument_group",
                     "add_mutually_exclusive_group", "add_subparsers"}
PY_ARGPARSE_KEYS = {"help", "description", "epilog", "usage", "title"}
PY_STR_METHODS = {"format", "join", "upper", "lower", "strip", "rstrip", "lstrip", "ljust", "rjust", "center",
                  "replace", "title", "capitalize", "zfill", "expandtabs", "format_map", "casefold", "swapcase",
                  "split", "rsplit", "splitlines", "partition", "rpartition"}
PY_STR_FUNCS = {"str", "repr", "format", "sorted", "list", "tuple", "reversed", "set", "min", "max", "next"}
PY_SCOPES = (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)
PY_FUNCS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
CONSOLE_DEPTH = 10                     # 表示の引数から文字定数までたどる段数の上限
ANY_ITEM = None                        # 添字の道筋の 1 段: 容器のどれかの要素(要素・辞書の値)
SH_REDIRECT = re.compile(r"""(?:^|[\s;])(?:1|&)?>>?\s*(?!&)([^\s;&|]+)""")
SH_STD_TARGETS = {"/dev/stdout", "/dev/stderr", "/dev/tty"}
SH_GROUP_WORDS = {"{", "}", "(", ")", "then", "do", "else", "elif", "if", "while", "until", "!", "time", "fi", "done"}


def japanese_char(s: str):
    """s の最初の日本語の文字(仮名・漢字・CJK の句読点・全角形)。なければ None"""
    for ch in s:
        o = ord(ch)
        if o > 0x2FFF and any(a <= o <= b for a, b in JAPANESE_RANGES):
            return ch
    return None


def py_display_args(call: ast.Call):
    """端末に出す呼び出しなら (呼び出しの名前, 表示に届く引数の式の並び)。ほかの呼び出しは None"""
    f = call.func
    if isinstance(f, ast.Name):
        if f.id in PY_ARGPARSE_FUNCS:
            return f.id, [k.value for k in call.keywords if k.arg in PY_ARGPARSE_KEYS]
        if f.id not in PY_DISPLAY_FUNCS:
            return None
        if f.id == "print":
            for k in call.keywords:
                if k.arg == "file" and not (isinstance(k.value, ast.Attribute) and k.value.attr in ("stdout", "stderr")):
                    return None          # print(..., file=f) はファイルに書く
            return f.id, list(call.args) + [k.value for k in call.keywords if k.arg in ("sep", "end", None)]
        return f.id, list(call.args) + [k.value for k in call.keywords]
    if isinstance(f, ast.Attribute):
        b = f.value
        base = b.id if isinstance(b, ast.Name) else b.attr if isinstance(b, ast.Attribute) else ""
        if (base, f.attr) in PY_DISPLAY_ATTRS or (f.attr == "error" and isinstance(b, ast.Name)):
            return base + "." + f.attr, list(call.args) + [k.value for k in call.keywords]
        if f.attr in PY_ARGPARSE_FUNCS:
            return f.attr, [k.value for k in call.keywords if k.arg in PY_ARGPARSE_KEYS]
    return None


def py_int_index(node: ast.AST):
    """添字 x[k] の k が整数の定数(-k も)なら k。ほかは None"""
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant) \
            and type(node.operand.value) is int:
        return -node.operand.value
    return None


class PyProgram:
    """1 本の Python のソースの、スコープごとに束縛される名前(表示する文の出どころをたどるため)"""

    def __init__(self, source: str):
        self.tree = ast.parse(source)
        self.parent, self.scope, nodes = {}, {}, []
        stack = [(self.tree, None, self.tree)]
        while stack:                     # 1 回の走査で、各節の親と囲むスコープを記録する
            node, parent, scope = stack.pop()
            nodes.append(node)
            self.parent[node] = parent
            self.scope[node] = scope
            inner = node if isinstance(node, PY_SCOPES) else scope
            for child in ast.iter_child_nodes(node):
                stack.append((child, node, inner))
        self.nodes = nodes
        self.binds = {}       # (id(スコープ), 名前) → [(種類, (式, 展開の道筋))]
        self.funcs = {}       # 名前 → [関数・lambda]
        self.calls = {}       # 呼ぶ名前 → [Call]
        self.defined = {}     # id(スコープ) → そこで束縛される名前
        muts = []
        for node in nodes:
            if isinstance(node, ast.Call):
                f = node.func
                name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
                if name:
                    self.calls.setdefault(name, []).append(node)
                if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and node.args:
                    muts.append(node)
            self.collect(node)
        for node in muts:        # x.append(v): v は x の要素(関数の中から大域の x に足すものも)
            f = node.func
            scope = self.scope_where(self.scope_of(node), f.value.id)
            if f.attr in ("append", "add"):
                self.bind(scope, f.value.id, "item", (node.args[0], ()))
            elif f.attr == "insert" and len(node.args) > 1:
                self.bind(scope, f.value.id, "item", (node.args[1], ()))
            elif f.attr in ("extend", "update"):
                self.bind(scope, f.value.id, "items", (node.args[0], ()))

    def is_method(self, fn) -> bool:
        return not isinstance(fn, ast.Lambda) and isinstance(self.parent.get(fn), ast.ClassDef)

    def matches(self, call: ast.Call, fn) -> bool:
        """名前だけの呼び出しは関数を、属性での呼び出し(obj.f)はメソッドを呼ぶ"""
        return isinstance(call.func, ast.Attribute) == self.is_method(fn)

    def scope_of(self, node):
        return self.scope.get(node) or self.tree

    def bind(self, scope, name: str, kind: str, payload) -> None:
        self.binds.setdefault((id(scope), name), []).append((kind, payload))
        self.defined.setdefault(id(scope), set()).add(name)

    def bind_target(self, scope, target, kind: str, value, path=()) -> None:
        if isinstance(target, ast.Starred):
            target = target.value
        if isinstance(target, ast.Name):
            self.bind(scope, target.id, kind, (value, path))
        elif isinstance(target, (ast.Tuple, ast.List)):
            for k, t in enumerate(target.elts):
                self.bind_target(scope, t, kind, value, path + (k,))
        elif isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name) and kind == "expr":
            name = target.value.id                                   # d[k] = v: v は d の要素
            self.bind(self.scope_where(scope, name), name, "item", (value, path))

    def collect(self, node) -> None:
        if isinstance(node, PY_FUNCS):
            if not isinstance(node, ast.Lambda):
                self.funcs.setdefault(node.name, []).append(node)
            a = node.args
            pos = list(getattr(a, "posonlyargs", [])) + list(a.args)
            for k, arg in enumerate(pos):
                self.bind(node, arg.arg, "param", (node, k, arg.arg))
            for arg in a.kwonlyargs:
                self.bind(node, arg.arg, "param", (node, None, arg.arg))
            for arg, d in list(zip(pos[len(pos) - len(a.defaults):], a.defaults)) + \
                    [(x, d) for x, d in zip(a.kwonlyargs, a.kw_defaults) if d is not None]:
                self.bind(node, arg.arg, "default", (d, ()))
            for arg in (a.vararg, a.kwarg):
                if arg is not None:
                    self.bind(node, arg.arg, "param", (node, None, None))
            return
        scope = self.scope_of(node)
        if isinstance(node, ast.Assign):
            for t in node.targets:
                self.bind_target(scope, t, "expr", node.value)
                if isinstance(node.value, ast.Lambda) and isinstance(t, ast.Name):
                    self.funcs.setdefault(t.id, []).append(node.value)
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)) and node.value is not None:
            self.bind_target(scope, node.target, "expr", node.value)
        elif isinstance(node, ast.NamedExpr):
            self.bind_target(scope, node.target, "expr", node.value)
        elif isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
            self.bind_target(scope, node.target, "for", node.iter)

    def scope_where(self, scope, name: str):
        s = scope
        while True:
            if name in self.defined.get(id(s), ()) or s is self.tree:
                return s
            s = self.scope_of(s)
            while isinstance(s, ast.ClassDef):
                s = self.scope_of(s)

    def lookup(self, scope, name: str):
        s = scope
        while True:
            found = self.binds.get((id(s), name))
            if found:
                return s, found
            if s is self.tree:
                return None, []
            s = self.scope_of(s)
            while isinstance(s, ast.ClassDef):      # クラスの本体の名前はメソッドからは見えない
                s = self.scope_of(s)


def py_console_texts(source: str) -> list[tuple[int, str, str]]:
    """端末に届きうる文字定数のうち日本語を含むもの → [(行番号, 最初の日本語の文字, 届く呼び出し 'print (line N)')]
    (1 行に 1 つ)。表示の呼び出しの引数から、変数・関数の引数と戻り値・容器の要素・添字の道筋をたどる"""
    P = PyProgram(source)
    lines = source.split("\n")
    body = P.tree.body
    module_doc = body[0].value if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
        and isinstance(body[0].value.value, str) else None       # 表示に使う __doc__(使い方の表示)はたどる
    found = {}
    seen = {}            # (式, 引数の束縛, 道筋, 方式) → 訪れた最小の段数
    keep = []            # 作った節と束縛を保持して、id() が使い回されないようにする

    def made(nodes):
        keep.extend(nodes)
        return nodes

    def report(const, ctx):
        ch = japanese_char(const.value)
        if ch and const.lineno not in found:
            found[const.lineno] = (ch, ctx)

    def visit(expr, scope, env, ctx, depth, path=(), every=False):
        """expr[道筋...] の文が端末に届く"""
        key = (id(expr), id(env), path, every)
        if depth > CONSOLE_DEPTH or seen.get(key, CONSOLE_DEPTH + 1) <= depth:
            return
        seen[key] = depth
        if every:
            for n in constants(expr):
                report(n, ctx)
        for kind, node, sub in parts(expr, path):
            if kind == "str":
                report(node, ctx)
            elif kind == "name":
                follow(node.id, P.scope_of(node) if node in P.parent else scope, env, ctx, depth + 1, sub)
            elif kind == "call":
                enter(node, P.scope_of(node) if node in P.parent else scope, env, ctx, depth + 1, sub)

    def follow(name, scope, env, ctx, depth, path):
        s, binds = P.lookup(scope, name)
        if s is None:
            return
        if isinstance(s, PY_FUNCS) and (id(s), name) in env:
            arg, cscope, cenv = env[(id(s), name)]
            visit(arg, cscope, cenv, ctx, depth, path)
            return
        entered = isinstance(s, PY_FUNCS) and (id(s), None) in env
        for kind, payload in binds:
            if kind in ("expr", "default"):
                expr, tpath = payload
                for e in at_path(expr, tpath, s, depth):
                    visit(e, s, env, ctx, depth, path)
            elif kind == "item":            # 容器の要素: 道筋を 1 段進める
                expr, tpath = payload
                for e in at_path(expr, tpath, s, depth):
                    visit(e, s, env, ctx, depth, path[1:])
            elif kind == "items":
                for e in elements(payload[0], s, env, depth, False):
                    visit(e, s, env, ctx, depth, path[1:])
            elif kind == "for":
                it, tpath = payload
                for e in elements(it, s, env, depth, False):
                    for x in at_path(e, tpath, s, depth):
                        visit(x, s, env, ctx, depth, path)
            elif kind == "param" and not entered:
                fn, k, pname = payload
                for call, arg in call_sites(fn, k, pname):
                    visit(arg, P.scope_of(call), {}, ctx, depth, path)

    def call_sites(fn, k, pname):
        """モジュールの中の fn の呼び出しのうち、その引数を渡すもの → (呼び出し, 引数の式)"""
        names = [fn.name] if not isinstance(fn, ast.Lambda) else \
            [n for n, fs in P.funcs.items() if any(f is fn for f in fs)]
        for name in names:
            for call in P.calls.get(name, []):
                if not P.matches(call, fn):
                    continue
                f = call.func
                shift = 1 if isinstance(f, ast.Attribute) and fn.args.args and \
                    fn.args.args[0].arg in ("self", "cls") else 0
                if k is not None and pname is not None:
                    i = k - shift
                    if 0 <= i < len(call.args) and not any(isinstance(a, ast.Starred) for a in call.args[:i + 1]):
                        yield call, call.args[i]
                for kw in call.keywords:
                    if pname is not None and kw.arg == pname:
                        yield call, kw.value
                if pname is None:          # *args・**kwargs: すべての引数
                    for a in list(call.args) + [kw.value for kw in call.keywords]:
                        yield call, a

    def enter(call, scope, env, ctx, depth, path):
        """モジュールの関数を呼んだ値: この呼び出しで引数を束縛した、その関数の戻り値"""
        f = call.func
        name = f.id if isinstance(f, ast.Name) else f.attr
        for fn in P.funcs.get(name, []):
            if not P.matches(call, fn):
                continue
            pos = list(getattr(fn.args, "posonlyargs", [])) + list(fn.args.args)
            shift = 1 if isinstance(f, ast.Attribute) and pos and pos[0].arg in ("self", "cls") else 0
            env2 = {(id(fn), None): True}
            keep.append(env2)
            for i, a in enumerate(call.args):
                if isinstance(a, ast.Starred):
                    break
                if i + shift < len(pos):
                    env2[(id(fn), pos[i + shift].arg)] = (a, scope, env)
            for kw in call.keywords:
                if kw.arg:
                    env2[(id(fn), kw.arg)] = (kw.value, scope, env)
            if isinstance(fn, ast.Lambda):
                visit(fn.body, fn, env2, ctx, depth, path)
            else:
                for r in ast.walk(fn):
                    if isinstance(r, ast.Return) and r.value is not None and P.scope_of(r) is fn:
                        visit(r.value, fn, env2, ctx, depth, path)

    def at_path(expr, tpath, scope, depth):
        """展開の代入の左辺の位置 tpath が受け取る expr の部分(組・リストの字面をたどる)"""
        e = expr
        for n, k in enumerate(tpath):
            if isinstance(e, (ast.Tuple, ast.List)) and k < len(e.elts) \
                    and not any(isinstance(x, ast.Starred) for x in e.elts):
                e = e.elts[k]
            elif isinstance(e, ast.Name) and depth < CONSOLE_DEPTH:
                s, binds = P.lookup(scope, e.id)
                out = []
                for kind, payload in binds:
                    if kind == "expr":
                        out += at_path(payload[0], payload[1] + tuple(tpath[n:]), s, depth + 1)
                return out
            else:
                return []      # どの部分か分からない: 推測せず何も取らない
        return [e]

    def elements(it, scope, env, depth, index):
        """容器の要素: 反復で得るもの(index=False。辞書はキー)、または添字で得るもの(index=True。辞書は値)"""
        if depth > CONSOLE_DEPTH:
            return []
        if isinstance(it, (ast.List, ast.Tuple, ast.Set)):
            out = []
            for x in it.elts:
                out += elements(x.value, scope, env, depth + 1, False) if isinstance(x, ast.Starred) else [x]
            return out
        if isinstance(it, ast.Dict):
            return [v for v in it.values] if index else [k for k in it.keys if k is not None]
        if isinstance(it, (ast.ListComp, ast.GeneratorExp, ast.SetComp)):
            return [it.elt]
        if isinstance(it, ast.DictComp):
            return [it.value] if index else [it.key]
        if isinstance(it, ast.Subscript):
            if isinstance(it.slice, ast.Slice):
                return elements(it.value, scope, env, depth + 1, index)
            return [x for v in elements(it.value, scope, env, depth + 1, True)
                    for x in elements(v, scope, env, depth + 1, index)]
        if isinstance(it, ast.BinOp) and isinstance(it.op, ast.Add):
            return elements(it.left, scope, env, depth + 1, index) + elements(it.right, scope, env, depth + 1, index)
        if isinstance(it, ast.Name):
            s, binds = P.lookup(scope, it.id)
            if s is None:
                return []
            if isinstance(s, PY_FUNCS) and (id(s), it.id) in env:
                arg, cscope, cenv = env[(id(s), it.id)]
                return elements(arg, cscope, cenv, depth + 1, index)
            out = []
            for kind, payload in binds:
                if kind in ("expr", "default"):
                    out += [x for e in at_path(payload[0], payload[1], s, depth + 1)
                            for x in elements(e, s, env, depth + 1, index)]
                elif kind == "item":
                    out += at_path(payload[0], payload[1], s, depth + 1)
                elif kind == "items":
                    out += elements(payload[0], s, env, depth + 1, False)
                elif kind == "param" and not (isinstance(s, PY_FUNCS) and (id(s), None) in env):
                    fn, k, pname = payload
                    for call, arg in call_sites(fn, k, pname):
                        out += elements(arg, P.scope_of(call), {}, depth + 1, index)
            return out
        if isinstance(it, ast.Call):
            f = it.func
            if isinstance(f, ast.Name):
                if f.id == "enumerate" and it.args:
                    return made([ast.Tuple(elts=[ast.Constant(0), x], ctx=ast.Load())
                                 for x in elements(it.args[0], scope, env, depth + 1, False)])
                if f.id == "zip" and it.args:      # たどれない列(関数の戻り値など)は空の値で埋めて、ほかの列を残す
                    cols = [elements(a, scope, env, depth + 1, False) for a in it.args]
                    n = max(len(c) for c in cols)
                    pad = made([ast.Constant(None)])[0]
                    return made([ast.Tuple(elts=[c[i] if i < len(c) else pad for c in cols], ctx=ast.Load())
                                 for i in range(n)])
                if f.id in ("sorted", "reversed", "list", "tuple", "set", "iter") and it.args:
                    return elements(it.args[0], scope, env, depth + 1, index)
            if isinstance(f, ast.Attribute) and f.attr in ("items", "keys", "values"):
                d = f.value
                dicts = [d] if isinstance(d, ast.Dict) else []
                if isinstance(d, ast.Name):
                    s, binds = P.lookup(scope, d.id)
                    dicts += [p[0] for kind, p in binds if kind == "expr" and isinstance(p[0], ast.Dict)]
                pairs = [(k, v) for dd in dicts for k, v in zip(dd.keys, dd.values) if k is not None]
                if f.attr == "items":
                    return made([ast.Tuple(elts=[k, v], ctx=ast.Load()) for k, v in pairs])
                return [k for k, v in pairs] if f.attr == "keys" else [v for k, v in pairs]
        return []

    def constants(e):
        """e の中のすべての文字定数。ただし比較(x == "…")と添字(d["…"])の中は除く"""
        stack = [e]
        while stack:
            n = stack.pop()
            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                yield n
            elif isinstance(n, ast.Compare):
                continue
            elif isinstance(n, ast.Subscript):
                stack.append(n.value)
            else:
                stack.extend(ast.iter_child_nodes(n))

    def parts(e, path):
        """e[道筋...] の文の出どころ: ('str', 文字定数, 道筋) / ('name', Name, 道筋) / ('call', Call, 道筋)"""
        if isinstance(e, ast.Constant):
            if isinstance(e.value, str):
                yield "str", e, ()
        elif isinstance(e, ast.JoinedStr):
            for v in e.values:
                yield from parts(v.value if isinstance(v, ast.FormattedValue) else v, ())
        elif isinstance(e, ast.Name):
            if e.id == "__doc__":
                if module_doc is not None:
                    yield "str", module_doc, ()
            else:
                yield "name", e, path
        elif isinstance(e, ast.BinOp) and isinstance(e.op, (ast.Add, ast.Mod, ast.Mult)):
            yield from parts(e.left, path)
            yield from parts(e.right, path if not isinstance(e.op, ast.Mod) else ())
        elif isinstance(e, (ast.Tuple, ast.List, ast.Set)):
            elts = [x.value if isinstance(x, ast.Starred) else x for x in e.elts]
            if not path:
                for x in elts:
                    yield from parts(x, ())
            elif path[0] is not ANY_ITEM and -len(elts) <= path[0] < len(elts) and \
                    not any(isinstance(x, ast.Starred) for x in e.elts):
                yield from parts(elts[path[0]], path[1:])
            else:
                for x in elts:
                    yield from parts(x, path[1:])
        elif isinstance(e, ast.Dict):
            if not path:
                for x in list(e.keys) + list(e.values):
                    if x is not None:
                        yield from parts(x, ())
            else:
                vals = [v for k, v in zip(e.keys, e.values)
                        if path[0] is not ANY_ITEM and isinstance(k, ast.Constant) and k.value == path[0]] or e.values
                for v in vals:
                    yield from parts(v, path[1:])
        elif isinstance(e, ast.Starred):
            yield from parts(e.value, path)
        elif isinstance(e, ast.IfExp):
            yield from parts(e.body, path)
            yield from parts(e.orelse, path)
        elif isinstance(e, ast.BoolOp):
            for x in e.values:
                yield from parts(x, path)
        elif isinstance(e, ast.Subscript):
            step = ANY_ITEM if isinstance(e.slice, ast.Slice) else py_int_index(e.slice)
            yield from parts(e.value, path if isinstance(e.slice, ast.Slice) else (step,) + path)
        elif isinstance(e, (ast.ListComp, ast.GeneratorExp, ast.SetComp)):
            yield from parts(e.elt, path[1:])
        elif isinstance(e, ast.DictComp):
            if path:
                yield from parts(e.value, path[1:])
            else:
                yield from parts(e.key, ())
                yield from parts(e.value, ())
        elif isinstance(e, ast.Call):
            f = e.func
            if isinstance(f, ast.Attribute) and f.attr in PY_STR_METHODS:
                yield from parts(f.value, path)
                for a in list(e.args) + [k.value for k in e.keywords]:
                    yield from parts(a, ())
            elif isinstance(f, ast.Attribute) and f.attr == "get":         # d.get(k, 既定値)
                yield from parts(f.value, (ANY_ITEM,) + path)
                for a in e.args[1:]:
                    yield from parts(a, path)
            elif isinstance(f, ast.Name) and f.id in PY_STR_FUNCS:
                for a in e.args:
                    yield from parts(a, path)
            elif isinstance(f, (ast.Name, ast.Attribute)) and \
                    (f.id if isinstance(f, ast.Name) else f.attr) in P.funcs:
                yield "call", e, path

    sites = sorted((n for n in P.nodes if isinstance(n, (ast.Call, ast.Raise, ast.Assert))),
                   key=lambda n: (n.lineno, n.col_offset))
    for node in sites:                   # ソースの順に処理する(結果を訪れる順によらず一定にする)
        targets = None
        if isinstance(node, ast.Call):
            targets = py_display_args(node)
            if targets and targets[0] in ("print", "stdout.write") and STDOUT_FILE in lines[node.lineno - 1]:
                targets = None       # 呼び出し側が標準出力をファイルへ向ける: 出すものはファイルの中身
        elif isinstance(node, ast.Raise) and node.exc is not None:
            targets = ("raise", [node.exc])
        elif isinstance(node, ast.Assert) and node.msg is not None:
            targets = ("assert", [node.msg])
        if targets:
            how, exprs = targets
            ctx = f"{how} (line {node.lineno})"
            for e in exprs:
                visit(e, P.scope_of(node), {}, ctx, 0, (), True)
    return sorted((line, ch, ctx) for line, (ch, ctx) in found.items())


def shell_segments(code: str) -> list[tuple[str, str]]:
    """コマンドの行を引用符と $( ) の外の ; && || | & で分ける → [(部分, 後の区切り)]"""
    segs, cur, quote, depth, i = [], "", None, 0, 0
    seps = []
    while i < len(code):
        ch = code[i]
        if quote:
            cur += ch
            if ch == quote:
                quote = None
            elif ch == "\\" and quote == '"' and i + 1 < len(code):
                cur += code[i + 1]
                i += 1
        elif ch in "'\"":
            quote = ch
            cur += ch
        elif ch == "\\" and i + 1 < len(code):
            cur += code[i:i + 2]
            i += 1
        elif code.startswith("$(", i):
            depth += 1
            cur += "$("
            i += 1
        elif ch == ")" and depth:
            depth -= 1
            cur += ch
        elif depth == 0 and ch in ";&|":
            op = code[i:i + 2] if code[i:i + 2] in ("&&", "||", ";;") else ch
            if ch == "&" and (cur.endswith(">") or code[i + 1:i + 2] == ">"):
                cur += ch          # >&2・&> file
            else:
                segs.append(cur)
                seps.append(op)
                cur = ""
                i += len(op) - 1
        else:
            cur += ch
        i += 1
    segs.append(cur)
    seps.append("")
    return list(zip(segs, seps))


def sh_unquoted(seg: str) -> str:
    """引用符の中と $( ) を _ に置き換えた部分(リダイレクトと語を探すため。長さは保つ)"""
    out, quote, depth, i = [], None, 0, 0
    while i < len(seg):
        ch = seg[i]
        if quote:
            out.append("_")
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
            out.append("_")
        elif seg.startswith("$(", i):
            depth += 1
            out.append("__")
            i += 1
        elif depth:
            if ch == ")":
                depth -= 1
            out.append("_")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def sh_command_words(seg: str) -> list[str]:
    """単純なコマンドの語(先頭の予約語・case のラベル・代入を除く)"""
    words = sh_unquoted(seg).split()
    while words and (words[0] in SH_GROUP_WORDS or re.match(r"\w+=", words[0])
                     or re.fullmatch(r"[^()]+\)", words[0])):
        words = words[1:]
    return words


def sh_writes_file(seg: str) -> bool:
    """標準出力をファイルへ向ける(> と >>。/dev/stdout などを除く)か、sed -i・perl -i でファイルを書き換える"""
    for m in SH_REDIRECT.finditer(sh_unquoted(seg)):
        if m.group(1) not in SH_STD_TARGETS:
            return True
    words = sh_command_words(seg)
    return bool(words) and words[0] in ("sed", "perl") and \
        any(w == "-i" or w.startswith("-i") or w == "--in-place" for w in words[1:])


def sh_first_word(seg: str) -> str:
    words = sh_command_words(seg)
    return words[0] if words else ""


def sh_console_texts(source: str) -> list[tuple[int, str, str]]:
    """シェルスクリプトで端末に届く日本語 → [(行番号, 最初の日本語の文字, 届き方)](コマンドごとに 1 つ)"""
    lines = source.split("\n")
    out = []
    i = 0
    while i < len(lines):
        code = strip_shell_comment(lines[i])
        parts = [(i, code)]              # 行末の \ で続けた行は 1 つのコマンドとして読む
        while code.rstrip().endswith("\\") and i + 1 < len(lines):
            i += 1
            code = strip_shell_comment(lines[i])
            parts.append((i, code))
        joined = " ".join(p[1].rstrip().rstrip("\\") for p in parts)
        m = HEREDOC.search(joined)
        if m:
            dash, delim = m.group(1), m.group(3)
            body, j = [], i + 1
            while j < len(lines) and (lines[j].lstrip("\t") if dash else lines[j]) != delim:
                body.append(lines[j])
                j += 1
            head = joined[:m.start()]
            segs = shell_segments(head)
            cmd = sh_first_word(segs[-1][0]) if segs else ""
            if PY_HEREDOC_CMD.search(head + " <<"):
                try:
                    for line, ch, how in py_console_texts("\n".join(body)):
                        how = re.sub(r"\(line (\d+)\)", lambda mm: f"(line {int(mm.group(1)) + i + 1})", how)
                        out.append((i + 1 + line, ch, how + " in a Python heredoc"))
                except SyntaxError:
                    pass                 # 読めない本文は imports の検査が報告する
            elif cmd == "cat" and not sh_writes_file(joined):
                for k, b in enumerate(body):
                    ch = japanese_char(b)
                    if ch:
                        out.append((i + 2 + k, ch, "a heredoc to the console"))
            _sh_command(parts, out, lines)
            i = j + 1
            continue
        _sh_command(parts, out, lines)
        i += 1
    return out


def _sh_command(parts: list[tuple[int, str]], out: list, lines: list[str]) -> None:
    """1 つのコマンド(続けた行を含む)のコメントの外の日本語が、ファイルへ向かわなければ報告する"""
    if any(STDOUT_FILE in lines[ln] for ln, _ in parts):
        return                   # 呼び出し側が標準出力をファイルへ向ける
    joined = " ".join(p[1].rstrip().rstrip("\\") for p in parts)
    if not japanese_char(joined):
        return
    segs = shell_segments(joined)
    for k, (seg, sep) in enumerate(segs):
        if not japanese_char(seg):
            continue
        to_file = sh_writes_file(seg)
        kk = k                   # パイプの後のコマンドがファイルへ向けるなら、その間に tee がなければファイル
        while not to_file and segs[kk][1] == "|" and kk + 1 < len(segs):
            kk += 1
            nxt = segs[kk][0]
            if sh_first_word(nxt) == "tee":
                break
            if sh_writes_file(nxt):
                to_file = True
        if not to_file:
            for ln, code in parts:
                ch = japanese_char(code)
                if ch:
                    out.append((ln + 1, ch, "shell"))
                    return


def script_files(root: Path) -> list[str]:
    """リポジトリのシェル・Python のスクリプトの相対パス(git の管理下の SCRIPT_GLOBS。git がなければ root 以下)"""
    try:
        out = subprocess.run(["git", "ls-files", "-z", "--", *SCRIPT_GLOBS], cwd=root, capture_output=True,
                             check=True).stdout
        files = [f for f in out.decode("utf-8").split("\0") if f]
        if files:
            return sorted(files)
    except (OSError, subprocess.CalledProcessError):
        pass
    return sorted({p.relative_to(root).as_posix() for g in SCRIPT_GLOBS for p in root.rglob(g)
                   if ".git" not in p.parts})


def check_console(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    files = script_files(root)
    for rel in files:
        try:
            source = text(root / rel)
        except UnicodeDecodeError:
            errors.append(f"{rel}: not UTF-8 text")
            continue
        if rel.endswith(".py"):
            try:
                found = py_console_texts(source)
            except SyntaxError as e:
                errors.append(f"{rel}:{e.lineno or 0}: does not parse as Python 3 ({e.msg})")
                continue
        else:
            found = sh_console_texts(source)
        for no, ch, how in found:
            errors.append(f"{rel}:{no}: Japanese character {ch!r} (U+{ord(ch):04X}) in text that reaches the console "
                          f"via {how}; script output is English only (comments, and docstrings that are not "
                          f"printed, may be Japanese), and a print or command whose stdout the caller writes to "
                          f"a file is marked {STDOUT_FILE!r} (developer.md §4.7)")
    notes.append(f"info: {len(files)} script(s) checked")
    return errors, notes


def example_names(root: Path) -> list[str]:
    """例題の名前(examples/ の README.md を持つディレクトリ。設定の見本 List_samples を除く)"""
    top = root / "examples"
    return sorted(d.name for d in (top.iterdir() if top.is_dir() else [])
                  if (d / "README.md").is_file() and f"examples/{d.name}" != SAMPLES)


def check_counts(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    n = len(example_names(root))
    want = (n + EXAMPLE_ROUND // 2) // EXAMPLE_ROUND * EXAMPLE_ROUND
    for rel, pattern in EXAMPLE_COUNT.items():
        path = root / rel
        if not path.exists():
            errors.append(f"{rel}: not found")
            continue
        source = text(path)
        found = list(pattern.finditer(source))
        if not found:
            errors.append(f"{rel}: the sentence that gives the number of examples was not found; if it was reworded, "
                          f"update EXAMPLE_COUNT in tools/consistency/check.py (developer.md §193.22)")
        for m in found:
            if int(m.group(1)) != want:
                no = source.count("\n", 0, m.start(1)) + 1
                errors.append(f"{rel}:{no}: says about {m.group(1)} examples, but examples/ has {n}; write {want} "
                              f"(the number without List_samples, rounded to the nearest {EXAMPLE_ROUND}; "
                              f"developer.md §193.22)")
    notes.append(f"info: {n} example(s); the READMEs must say about {want}")
    return errors, notes


NML_IO = re.compile(r"\b(read|write)\s*\([^()]*?\bnml\s*=\s*(\w+)")
NML_DIRS = ("src/", "utils/", "bmi/")           # 利用者の設定ファイルを読むプログラムの場所
NML_MODULE = "m_nmlfile"                        # 設定ファイルを開くモジュール(公開は nmlfile_open)
NML_LIST = re.compile(r"^src/list_\w+\.f90$")    # namelist を読むだけのモジュール(ほかのファイルを開かない)
PLAIN_OPEN = re.compile(r"\bopen\s*\(")
NML_TABLE = "src/m_nmlfile.f90"                 # 設定ファイルに書けるグループの表を持つファイル
NML_GROUP = re.compile(r't_group\("(\w+)", "(\w*)"\)')
NML_KEY = re.compile(r"\bnmlfile_open\s*\(\s*\w+\s*,\s*\w+%(fn_\w+)")
NML_SYSPARAM = re.compile(r"^namelist\s*/\s*list_sysparam\s*/(.*)$")
NML_OLD = {"list_boundary", "list_bound_pump"}  # 前の版の名前。読まずに、list_boundary が移行先を示して止まる
NML_ALWAYS = {"list_geoinfo"}                   # fn_* を書かなくても読むので、表の fn_* が空欄のもの


def check_nmlfile(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    readers = 0
    groups: dict[str, tuple[str, set[str]]] = {}         # 読むグループ → (最初に読む所, そのファイルが開く fn_*)
    sysparam: set[str] = set()                           # &list_sysparam の変数
    for rel in fortran_files(root):
        if not rel.startswith(NML_DIRS):
            continue
        source = text(root / rel)
        statements = numbered_statements(source.split("\n"))
        found = [(no, st, *m.groups()) for no, st in statements for m in NML_IO.finditer(st)]
        own = {name for _no, _st, io, name in found if io == "write"}
        reads = [(no, st, name) for no, st, io, name in found if io == "read" and name not in own]
        readers += bool(reads)
        if reads and NML_MODULE not in fortran_modules(source)[2]:
            no, _st, name = reads[0]
            errors.append(f"{rel}:{no}: reads the namelist {name} but does not use {NML_MODULE}; open settings files "
                          f"with nmlfile_open, which also reads a file that does not end with a line break "
                          f"(developer.md §4.8)")
        if NML_LIST.match(rel):
            errors += [f"{rel}:{no}: opens a settings file with a plain open; use nmlfile_open, which also reads a "
                       f"file that does not end with a line break (developer.md §4.8)"
                       for no, st in statements if PLAIN_OPEN.search(st)]
        errors += [f"{rel}:{no}: reads the namelist {name} without iomsg; add it to the read and to the message, or a "
                   f"misspelled variable is not named (developer.md §4.8)"
                   for no, st, name in reads if not re.search(r"\biomsg\s*=", st)]
        keys = {m.group(1) for _no, st in statements for m in NML_KEY.finditer(st)}
        for no, _st, name in reads:
            groups.setdefault(name, (f"{rel}:{no}", keys))
        for _no, st in statements:
            m = NML_SYSPARAM.match(st)
            sysparam |= set(re.findall(r"\w+", m.group(1))) if m else set()
    notes.append(f"info: {readers} source file(s) read a settings file")
    if (root / NML_TABLE).exists():
        table = {m.group(1): (m.group(2), no) for no, line in enumerate(text(root / NML_TABLE).split("\n"), 1)
                 for m in NML_GROUP.finditer(line)}
        errors += nmlfile_table(table, groups, sysparam)
        notes.append(f"info: {len(table)} group name(s) in the table of {NML_TABLE}")
    return errors, notes


def nmlfile_table(table: dict[str, tuple[str, int]], groups: dict[str, tuple[str, set[str]]],
                  sysparam: set[str]) -> list[str]:
    """設定ファイルに書けるグループの表 {名前: (fn_*, 行)} と、読む所・&list_sysparam の変数の食い違い"""
    errors = [f"{where}: reads the namelist {name}, but the table of {NML_TABLE} does not have it, so a settings file "
              f'with that group stops; add t_group("{name}", "fn_*") (developer.md §4.8)'
              for name, (where, _keys) in groups.items() if name not in table]
    for name, (key, no) in table.items():
        where, keys = groups.get(name, ("", set()))
        if not where and name not in NML_OLD:
            errors.append(f"{NML_TABLE}:{no}: nothing reads the group {name}; remove it from the table, or the group "
                          f"is accepted and ignored (developer.md §4.8)")
        if keys and key not in keys and name not in NML_ALWAYS:
            errors.append(f'{NML_TABLE}:{no}: {name} has "{key}", but {where} reads it from the file of '
                          f"{' / '.join(sorted(keys))} (developer.md §4.8)")
        if key and key not in sysparam:
            errors.append(f"{NML_TABLE}:{no}: {key} is not a variable of &list_sysparam (developer.md §4.8)")
    return errors


def glossary_rows(source: str, lang: str) -> tuple[list[dict], list[str]]:
    """用語集の表 → ([{no: 行番号, section: ## の見出し, cells: 5 つのセル}], 書き方の誤り)"""
    rows, issues, section, table = [], [], "", False
    for no, line in enumerate(source.split("\n"), 1):
        h = ATX_TEXT.match(line)
        if h:
            section, table = h.group(2), False
            continue
        if not line.startswith("|"):
            table = False
            continue
        cells = table_cells(line)
        if not table:                       # 表の最初の行は見出し
            table = True
            if cells != GLOSSARY_HEADER[lang]:
                issues.append(f"{no}: the header row must be | {' | '.join(GLOSSARY_HEADER[lang])} |")
            continue
        if table_delimiter(line):
            continue
        if len(cells) != 5:
            issues.append(f"{no}: the row has {len(cells)} cells, not 5")
            continue
        blank = [GLOSSARY_HEADER[lang][k] for k in range(4) if not cells[k]]
        if blank:
            issues.append(f"{no}: the cell {' and '.join(blank)} is empty")
        size = len(visible(cells[2]))
        if size > GLOSSARY_LIMITS[lang]:
            issues.append(f"{no}: the meaning has {size} characters (limit {GLOSSARY_LIMITS[lang]}); keep one short "
                          f"paraphrase and leave the rest to the linked page")
        rows.append({"no": no, "section": section, "cells": cells})
    return rows, issues


def glossary_words(cell: str, pattern: re.Pattern, sep: str) -> list[str]:
    """ほかの言い方の欄から、pattern の後の言葉を、括弧の外の区切り sep で分けて取り出す"""
    m = pattern.search(cell)
    if not m:
        return []
    out, depth, cur, s, i = [], 0, "", m.group(1).strip(), 0
    while i < len(s):
        if s.startswith(sep, i) and depth == 0:
            out.append(cur)
            cur, i = "", i + len(sep)
            continue
        depth += (s[i] in "((") - (s[i] in "))")
        cur += s[i]
        i += 1
    return [w.strip() for w in out + [cur] if w.strip()]


def glossary_word(word: str, code: str, terms: list[str], lang: str) -> dict:
    """使わない言葉 1 つ。pattern は折り返しをまたいで探す正規表現(英語は、語の間の - も。river-cell centre)。
    need は、ファイルになければ読まずに済む断片"""
    if word.isascii():
        body = rf"(?:{GLOSSARY_WRAP}|[ \t]+|-)".join(re.escape(w) for w in word.split())
        pattern, need = re.compile(body + "s?", re.I), word.lower().split()
    else:
        pattern, need = re.compile(rf"(?:{GLOSSARY_WRAP})?".join(re.escape(c) for c in word)), sorted(set(word))
    return {"word": word, "code": code, "terms": terms, "lang": lang, "pattern": pattern,
            "need": [n.encode("utf-8") for n in need]}


def glossary_hits(rel: str, data: bytes, words: list[dict]) -> list[tuple[int, dict]]:
    """ファイルに残っている使わない言葉 → [(行番号, 言葉)]"""
    low = data.lower()
    words = [w for w in words if all(n in low for n in w["need"])]
    if not words:
        return []
    source = data.decode("utf-8").replace("\r\n", "\n")
    if rel.endswith(".svg"):                # 図の文字だけを読む(字形の図形は読まない)
        parts = [(source.count("\n", 0, m.start()) + 1, m.group(m.lastindex)) for m in SVG_TEXT.finditer(source)
                 if m.lastindex]
    else:
        if rel.endswith(".md"):             # 脚注の定義(文献の題名)とリンク先は読まない
            source = "\n".join("" if FOOTNOTE_DEF.match(line) else re.sub(r"(?<=\]\()[^)\s]*", "", line)
                               for line in source.split("\n"))
        else:                               # 文字列の中の改行の記号 \n は折り返し(図のラベル。位置は変えない)
            source = source.replace("\\n", " \v")
        parts = [(1, re.sub(r"https?://\S+", "", source))]
    out, case = [], re.I if rel.endswith(".f90") else 0        # Fortran のコード(DD)は大文字と小文字を区別しない
    for w in words:
        part_of_word = re.compile(f"[{KANJI}]") if re.match(f"[{KANJI}]", w["word"]) else re.compile(r"(?!)")
        if w["word"].isascii():
            part_of_word = re.compile(r"[\w-]")
        reach = GLOSSARY_NEAR + max(len(term) for term in w["terms"])
        for first, body in parts:
            for m in w["pattern"].finditer(body):
                before, after = body[max(0, m.start() - reach):m.start()], body[m.end():m.end() + reach]
                if part_of_word.match(before[-1:]) or (w["word"].isascii() and part_of_word.match(after[:1])):
                    continue
                if any(term.lower() in side.lower() for term in w["terms"] for side in (before, after)):
                    continue
                end = body.find("\n", m.end())
                line = body[body.rfind("\n", 0, m.start()) + 1:end if end >= 0 else len(body)]
                if w["code"] and not re.search(rf"(?<![A-Za-z0-9_]){re.escape(w['code'])}(?![A-Za-z0-9_])", line, case):
                    continue
                out.append((first + body.count("\n", 0, m.start()), w))
    return sorted(out, key=lambda hit: hit[0])


def glossary_files(root: Path) -> list[str]:
    """使わない言葉を探す、利用者向けのファイルの相対パス(git の管理下。git がなければ root 以下)"""
    files: list[str] = []
    try:
        out = subprocess.run(["git", "ls-files", "-z", "--", *GLOSSARY_FILES], cwd=root, capture_output=True,
                             check=True).stdout
        files = [f for f in out.decode("utf-8").split("\0") if f]
    except (OSError, subprocess.CalledProcessError):
        pass
    if not files:
        files = [p.relative_to(root).as_posix() for g in GLOSSARY_FILES for p in root.rglob(g) if ".git" not in p.parts]
    return sorted(f for f in set(files) if not GLOSSARY_SKIP.match(f) and (root / f).is_file())


def check_glossary(root: Path) -> tuple[list[str], list[str]]:
    errors, notes = [], []
    rows: dict[str, list[dict]] = {}
    for lang, rel in GLOSSARY.items():
        if not (root / rel).is_file():
            errors.append(f"{rel}: not found")
            continue
        rows[lang], issues = glossary_rows(text(root / rel), lang)
        errors += [f"{rel}:{i}" for i in issues]
    if len(rows) < 2:
        return errors, notes
    # 日英の行の対応(節ごと)
    sections = {lang: [(s, [r for r in rows[lang] if r["section"] == s])
                       for s in dict.fromkeys(r["section"] for r in rows[lang])] for lang in rows}
    if len(sections["ja"]) != len(sections["en"]):
        errors.append(f"{GLOSSARY['en']}: {len(sections['en'])} section(s) with a table, but {GLOSSARY['ja']} has "
                      f"{len(sections['ja'])}")
    for (sj, rj), (se, re_) in zip(sections["ja"], sections["en"]):
        for a, b in zip(rj, re_):
            if (a["cells"][0], a["cells"][1]) != (b["cells"][1], b["cells"][0]):
                errors.append(f"{GLOSSARY['en']}:{b['no']}: the row | {b['cells'][0]} | {b['cells'][1]} | does not match "
                              f"| {a['cells'][0]} | {a['cells'][1]} | at {GLOSSARY['ja']}:{a['no']}; the rows of the two "
                              f"versions are the same words in the same order (developer.md §280)")
                break                       # 1 行ずれると後も全部ずれるので、節ごとに最初の 1 つだけ
        else:
            if len(rj) != len(re_):
                errors.append(f"{GLOSSARY['en']}: {len(re_)} row(s) in \"{se}\", but \"{sj}\" of {GLOSSARY['ja']} has "
                              f"{len(rj)}; add a term to both versions (developer.md §280)")
    # 用語の重複と、使わない言葉
    words = []
    for lang, rel in GLOSSARY.items():
        seen: dict[str, int] = {}
        for r in rows[lang]:
            for t in r["cells"][0].split(GLOSSARY_SEP[lang]):
                if t in seen:
                    errors.append(f"{rel}:{r['no']}: {t} is already a term in line {seen[t]}")
                seen.setdefault(t, r["no"])
        for r in rows[lang]:
            terms = r["cells"][0].split(GLOSSARY_SEP[lang])
            also = glossary_words(r["cells"][4], GLOSSARY_ALSO[lang], GLOSSARY_SEP[lang])
            for w in glossary_words(r["cells"][4], GLOSSARY_AVOID[lang], GLOSSARY_SEP[lang]):
                m = GLOSSARY_NOTE.match(w)
                word, code = (m.group(1), m.group(2)) if m else (w, "")
                if (word in seen and not code) or word in also:
                    errors.append(f"{rel}:{r['no']}: {word} is listed as a word not to use, but it is also a term or "
                                  f"a word for the same thing")
                    continue
                words.append(glossary_word(word, code, terms, lang))
    files = glossary_files(root)
    for rel in files:
        try:
            hits = glossary_hits(rel, (root / rel).read_bytes(), words)
        except UnicodeDecodeError:
            continue                        # 文字の符号化は、この検査では調べない
        for no, w in hits:
            errors.append(f"{rel}:{no}: \"{w['word']}\" is a word not to use; write \"{w['terms'][0]}\" "
                          f"({GLOSSARY[w['lang']]}; developer.md §280)")
    notes.append(f"info: {len(rows['ja'])} row(s) in each version; {len(words)} word(s) not to use searched in "
                 f"{len(files)} file(s)")
    return errors, notes


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Consistency checks of the sample settings, the case and example lists, "
                                 "the documents and the scripts (all checks when none is named).")
    ap.add_argument("--root", default=Path(__file__).resolve().parents[2], type=Path)
    ap.add_argument("what", nargs="*",
                    choices=["samples", "tests", "guide", "toc", "imports", "cicases", "lengths", "usecases",
                             "validation", "emphasis", "testfigs", "math", "dates", "deps", "omp", "pagetoc",
                             "anchors", "tables", "footnotes", "ascii", "console", "counts", "nmlfile", "glossary"],
                    help="checks to run (default: all)")
    args = ap.parse_args(argv)
    what = args.what or ["samples", "tests", "guide", "toc", "imports", "cicases", "lengths", "usecases",
                         "validation", "emphasis", "testfigs", "math", "dates", "deps", "omp", "pagetoc", "anchors",
                         "tables", "footnotes", "ascii", "console", "counts", "nmlfile", "glossary"]
    errors_all = []
    for name, fn in (("samples", check_samples), ("tests", check_tests), ("guide", check_guide), ("toc", check_toc),
                     ("imports", check_imports), ("cicases", check_cicases), ("lengths", check_lengths),
                     ("usecases", check_usecases), ("validation", check_validation),
                     ("emphasis", check_emphasis), ("testfigs", check_testfigs), ("math", check_math),
                     ("dates", check_dates), ("deps", check_deps), ("omp", check_omp), ("pagetoc", check_pagetoc),
                     ("anchors", check_anchors), ("tables", check_tables), ("footnotes", check_footnotes),
                     ("ascii", check_ascii),
                     ("console", check_console), ("counts", check_counts), ("nmlfile", check_nmlfile),
                     ("glossary", check_glossary)):
        if name not in what:
            continue
        errors, notes = fn(args.root)
        for line in notes:
            print(f"{name}: {line}")
        for line in errors:
            print(f"{name}: ERROR {line}")
        print(f"{name}: {len(errors)} issue(s)")
        errors_all += errors
    return 1 if errors_all else 0


if __name__ == "__main__":
    sys.exit(main())
