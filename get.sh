#!/bin/bash
# =====================================================================
# get.sh — 手元に取り出す範囲を広げる(部分取得。developer.md §34.6・§34.13、docs/partial_checkout.md)
#
#   既定の取り方は一式をまとめて取る git clone --filter=blob:none(docs/install.md 1 章)で、
#   そのクローンでは全部が取り出されている(状態は all。core・text・add・all は何もせず、
#   update・list はそのまま使える)。回線が遅いときなどは、リポジトリは 1 つのまま、取り出す
#   範囲を使い方で選ぶ。最初に
#     git clone --filter=blob:none --depth 1 --sparse https://github.com/ENCflow/ENCflow.git
#   で直下のファイルだけを取り、ENCflow 直下で次のどれかを実行する:
#     ./get.sh core          本体と文書の本文: examples・test・docs/figs 以外のすべてと、
#                            examples/List_samples・test/wave・test/Scripts
#     ./get.sh text          図(figs/)以外のすべて。AI でケースを作るとき
#     ./get.sh add DIR...    ディレクトリを図ごと足す(例: ./get.sh add examples/meander)
#     ./get.sh all           全部(部分取得をやめる。図の分の取得が大きい)
#     ./get.sh update        新しい版に進める(git pull --ff-only。本体だけなら、新しい版で増えた
#                            本体・文書のディレクトリも足す。docs/install.md 8 章)
#     ./get.sh list [DIR...] tutorials・examples・test のケースの一覧と、手元にあるか
#     ./get.sh               いまの状態と使い方
#
#   広げる操作だけを置く。cone モードで範囲から外れたディレクトリは、無視されるファイル
#   (計算結果の result/ など)しか残っていないと丸ごと消される(git sparse-checkout の仕様)
#   ので、狭める操作は置かない。狭めたいときは、成果物を退避してクローンし直す。
#   取り出していないファイルも、一覧(git ls-tree -r --name-only HEAD)と中身
#   (git show HEAD:<パス>。そのファイルだけを取りに行く)は読める。
#
#   Git 2.26 以降が要る(sparse-checkout add)。set の --cone・--no-cone は 2.35 から
#   なので、それより前は init で方式を選んでから set する。clone --sparse の直後は、
#   2.37 より前は非 cone の「/*」「!/*/」、以後は cone の空の一覧になる(どちらも
#   直下のファイルだけ)。Git 2.34.1(Ubuntu 22.04・Colab)と 2.43.0 で全操作を確かめた。
#   macOS 標準の bash 3.2 でも動くように書く(mapfile・連想配列を使わない。3.2.57 で確かめた)。
# =====================================================================

URL=https://github.com/ENCflow/ENCflow.git

die() { echo "get.sh: $*" >&2; exit 1; }

usage() {
    cat <<'EOF'
usage: ./get.sh [core | text | add DIR... | all | update | list [DIR...]]
  core        the program and the documents: everything but examples/, test/ and docs/figs/,
              plus examples/List_samples, test/wave and test/Scripts
  text        everything but the figures (the figs/ directories): every example and test
              as text, for working with an AI agent
  add DIR...  a directory with its figures, e.g. ./get.sh add examples/meander
  all         everything (stops the partial checkout; the figures are most of the download)
  update      move to the latest version (git pull --ff-only); with the program and the
              documents only (core), also check out the directories the new version added
  list        the cases in tutorials/, examples/ and test/
              (full = here, text = here without figures, - = not here)
Files not checked out can still be listed (git ls-tree -r --name-only HEAD)
and read one at a time (git show HEAD:<path>).
Details: docs/en/partial_checkout.md (in Japanese: docs/partial_checkout.md)
EOF
}

# --- リポジトリの直下で動く(どこから呼んでも、このファイルのあるクローン) ---
cd "$(dirname "$0")" 2>/dev/null || exit 1
top=$(git rev-parse --show-toplevel 2>/dev/null) ||
    die "not inside a git clone (a ZIP download already contains everything)"
cd "$top" || exit 1
git rev-parse -q --verify HEAD >/dev/null || die "no commit is checked out"

# --- Git の版(2.26 → 226) ---
vnum=$(git version | sed -n 's/^git version \([0-9][0-9]*\)\.\([0-9][0-9]*\).*/\1 \2/p' |
       awk '{print $1 * 100 + $2}')
need_git() {
    [ "${vnum:-0}" -ge 226 ] && return 0
    die "Git $(git version | awk '{print $3}') cannot do partial checkouts (2.26 or later is needed).
Clone everything instead:  git clone $URL"
}

# --- いまの状態: all(部分取得でない)・fresh(直下のファイルだけ)・cone(ディレクトリ単位)・
#     text(図以外すべて。非 cone)・custom(そのほかの非 cone のパターン) ---
state() {
    [ "$(git config --bool core.sparseCheckout 2>/dev/null)" = true ] || { echo all; return; }
    local pats
    pats=$(git sparse-checkout list 2>/dev/null)
    if [ "$(git config --bool core.sparseCheckoutCone 2>/dev/null)" = true ]; then
        if [ -z "$pats" ]; then echo fresh; else echo cone; fi
        return
    fi
    case $pats in
        "/*"$'\n'"!/*/")    echo fresh ;;      # Git 2.37 より前の clone --sparse の直後
        "/*"$'\n'"!figs/"*) echo text ;;
        *)                  echo custom ;;
    esac
}

# --- 本体の範囲: 直下のディレクトリから examples・test・docs を除き、docs の下は figs 以外。
#     ディレクトリが増えても一覧を直さずに済むよう、HEAD の木から作る ---
core_dirs() {
    git ls-tree -d --name-only HEAD | grep -v -x -e examples -e test -e docs
    git ls-tree -d --name-only HEAD docs/ | grep -v -x -e docs/figs
    local d
    for d in examples/List_samples test/wave test/Scripts; do
        is_dir "$d" && echo "$d"
    done
}

# HEAD の木にディレクトリがあるか(木だけを見るので、部分取得でも中身を取りに行かない)
is_dir() {
    [ "$(git ls-tree HEAD -- "$1" | awk '{print $2}')" = tree ]
}

# 引数のディレクトリを確かめて、先頭の ./ と末尾の / を外して 1 行ずつ出す
check_dirs() {
    local d
    for d in "$@"; do
        d=${d#./}; d=${d%/}
        is_dir "$d" || die "no such directory in the repository: $d (see ./get.sh list)"
        echo "$d"
    done
}

# 引数のディレクトリを cone モードで足す(直下のファイルだけの状態なら cone モードを始める)
cone_add() {
    need_git
    if [ "$(state)" = fresh ]; then
        if [ "$vnum" -ge 235 ]; then
            git sparse-checkout set --cone "$@"
        else
            git sparse-checkout init --cone && git sparse-checkout set "$@"
        fi
    else
        git sparse-checkout add "$@"
    fi
}

# 引数のディレクトリを非 cone のパターンで図ごと足す。「!figs/」で外した figs/ を、
# そのディレクトリ自身と下のすべての figs/ について後ろのパターンで戻す
pattern_add() {
    need_git
    local d
    local -a pats
    for d in "$@"; do pats+=("/$d/" "/$d/**/figs/"); done
    git sparse-checkout add "${pats[@]}"
}

# 引数のディレクトリを、いまの方式で足す
widen() {
    case $(state) in
        all)         echo "Everything is already checked out." ;;
        fresh|cone)  cone_add "$@" ;;
        text|custom) pattern_add "$@" ;;
    esac
}

# 図(figs/)以外すべてにする。cone モードで取り出してあるディレクトリは図ごと残す(狭めない)
to_text() {
    need_git
    local st d
    local -a pats
    st=$(state)
    case $st in
        all)    echo "Everything is already checked out (the figures too)."; return ;;
        text)   echo "Already checked out: everything but the figures."; return ;;
        custom) die "the checkout uses its own patterns (see git sparse-checkout list); change them with git sparse-checkout" ;;
    esac
    pats=('/*' '!figs/')
    if [ "$st" = cone ]; then
        while IFS= read -r d; do
            pats+=("/$d/" "/$d/**/figs/")
        done < <(git sparse-checkout list)
    fi
    if [ "$vnum" -ge 235 ]; then
        git sparse-checkout set --no-cone "${pats[@]}"
    else
        git sparse-checkout init --no-cone && git sparse-checkout set "${pats[@]}"
    fi
}

to_all() {
    if [ "$(state)" = all ]; then
        echo "Everything is already checked out."
        return
    fi
    need_git
    echo "Checking out everything (most of the download is the figures)..."
    git sparse-checkout disable
}

# 本体だけ(cone モードで src を取り出している)のとき、core の一覧のうち、まだ取り出していない
# ディレクトリ(新しい版で増えたもの)を 1 行ずつ出す。それ以外の状態では何も出さない
missing_core_dirs() {
    local listed
    [ "$(state)" = cone ] || return 0
    listed=$(git sparse-checkout list)
    printf '%s\n' "$listed" | grep -q -x -F src || return 0
    core_dirs | grep -v -x -F -e "$listed"
}

# 新しい版に進める(docs/install.md 8 章)。git pull --ff-only は、手元の版を新しい版へ進めるだけで、
# 書き換えたファイルを新しい版も変えるとき・手元で commit したときは、何も変えずに止まる。core は
# 実行した時点の木からディレクトリの一覧を作るので、新しい版で増えた本体・文書のディレクトリは
# pull だけでは取り出されない。本体だけのときはそれを足す(pull が無くても足すので、手で git pull
# した後に呼んでもよい)。pull で get.sh 自身が書き換わっても、この関数と呼び出しの case は読み込み
# 済みで、case の中で exit するので、書き換わったファイルの続きは読まない
do_update() {
    local old new n add d
    local -a dirs
    old=$(git rev-parse HEAD)
    echo "your version: $(git log -1 --format='%h (%cd)' --date=short)"
    if ! git pull --ff-only --quiet; then
        die "the update stopped (see the message from git above); your files have not changed.
If git says that your local changes would be overwritten, see chapter 8 of docs/install.md
(git status lists the files you have edited)."
    fi
    new=$(git rev-parse HEAD)
    add=$(missing_core_dirs)
    if [ -n "$add" ]; then
        while IFS= read -r d; do dirs+=("$d"); done <<< "$add"
        widen "${dirs[@]}" || exit 1
        echo "checked out the directories that the new version added:"
        printf '  %s\n' "${dirs[@]}"
    fi
    if [ "$old" = "$new" ]; then
        echo "You already have the latest version."
        return 0
    fi
    n=$(git rev-list --count "$old..$new")
    [ "$n" = 1 ] && n="1 new change" || n="$n new changes"
    echo "updated: $(git log -1 --format='%h (%cd)' --date=short "$old") -> $(git log -1 --format='%h (%cd)' --date=short) ($n)"
    echo "the changes: git log --oneline $(git rev-parse --short "$old")..HEAD, and https://github.com/ENCflow/ENCflow/releases"
    [ -d src ] || return 0
    echo "next: rebuild and check (chapter 8 of docs/install.md):"
    echo "  make -C src clean && make -C src install"
    echo "  cd test/wave && ./Run.sh"
}

do_list() {
    local p d f mark figdirs
    figdirs=$(git ls-tree -r -d --name-only HEAD | grep '/figs$')
    [ $# -eq 0 ] && set -- tutorials examples test
    for p in "$@"; do
        p=${p#./}; p=${p%/}
        is_dir "$p" || die "no such directory in the repository: $p"
        git ls-tree -d --name-only HEAD "$p/" | while IFS= read -r d; do
            mark='full'
            if [ ! -d "$d" ]; then
                mark='-   '
            else
                # 下のどこかの figs/ が手元に無ければ、図なし
                for f in $(printf '%s\n' "$figdirs" | awk -v d="$d" 'index($0, d "/") == 1'); do
                    [ -d "$f" ] || { mark='text'; break; }
                done
            fi
            printf '%s  %s\n' "$mark" "$d"
        done
    done
}

show_state() {
    case $(state) in
        all)
            echo "state: everything is checked out (not a partial checkout)" ;;
        fresh)
            echo "state: only the files at the top (next: ./get.sh core or ./get.sh text)" ;;
        cone)
            echo "state: these directories (with their figures):"
            git sparse-checkout list | sed 's/^/  /' ;;
        text)
            # 図を戻したディレクトリ(「/D/」の行)のうち、図のあるものだけを出す
            echo "state: everything but the figures (figs/)"
            figdirs=$(git ls-tree -r -d --name-only HEAD | grep -e '/figs$' -e '^figs$')
            git sparse-checkout list | sed -n '3,$s#^/\(.*\)/$#\1#p' | grep -v '/\*\*/figs$' |
                while IFS= read -r d; do
                    printf '%s\n' "$figdirs" |
                        awk -v d="$d" '$0 == d || index($0, d "/") == 1 { f = 1 } END { exit !f }' &&
                        echo "  with the figures of: $d"
                done ;;
        custom)
            echo "state: own patterns (see git sparse-checkout list)" ;;
    esac
}

# --- 本体 ---
cmd=$1
[ $# -gt 0 ] && shift
case $cmd in
    core)
        dirs=()
        while IFS= read -r d; do dirs+=("$d"); done < <(core_dirs)
        widen "${dirs[@]}" || exit 1
        show_state
        echo "next: cd src && make install, then cd ../test/wave && ./Run.sh"
        echo "more: ./get.sh list, ./get.sh add examples/<name>, ./get.sh text" ;;
    text)
        to_text || exit 1
        show_state
        echo "the figures of a case: ./get.sh add examples/<name>" ;;
    add)
        [ $# -gt 0 ] || die "usage: ./get.sh add DIR..."
        list=$(check_dirs "$@") || exit 1
        dirs=()
        while IFS= read -r d; do dirs+=("$d"); done <<< "$list"
        widen "${dirs[@]}" || exit 1
        show_state ;;
    all)
        to_all ;;
    update)
        do_update
        exit $? ;;
    list)
        do_list "$@" ;;
    '')
        show_state
        usage ;;
    -h|--help|help)
        usage ;;
    *)
        usage >&2
        exit 2 ;;
esac
