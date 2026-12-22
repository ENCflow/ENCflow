#!/bin/bash
# glacier: 保存 → 再開が通しの計算とバイト一致することの検定(構成 8。§7.9。Run.sh と Run_MPI.sh が呼ぶ)
#   restart_check.sh <実行のコマンド…>    例: restart_check.sh ./encflow
#                                             restart_check.sh mpirun -np 2 ./encflow_mpi
# 構成 3 の最小入力 param_min.txt(積雪・氷化・雪崩・SIA 流動・滑動・侵食のすべてが有効)から、降水の標高倍率だけを
# 外した写し(f_prec_lapse = 0)を作り、24 時間の通しの計算と、途中で保存して 24 時間まで続けた計算で回して、
#   (1) 終わりに保存した状態(state.dat・swflow_enc.dat・snow.dat・glacier.dat。save_info.txt は日付が入るので比べない)
#   (2) Log.txt の再開した後の行と、通しの計算の同じ時刻の行(再開の初めの行は除く。Runge の欄は表示の間隔の中で
#       適応 Runge-Kutta を使ったステップの割合で、再開の初めから数え直すので、再開の後の最初の行だけはこの欄を除く)
# をバイト比較する。保存の時刻は 2 つ:
#   b12 : 43200 s(12 時。氷河の更新 1 時間ごと・降水の更新 60 分ごとの境目。保存のステップで更新が済んでいる)
#   m12 : 45000 s(12.5 時。どちらの更新の境目でもない。氷面の毎ステップの融解だけが進んだ途中)
# f_prec_lapse = 1(構成 2・3 の設定)では、降水の標高倍率が降水を作るときの氷面の高さで掛かり、再開の初めに作り直す
# 降水が中断なしランと違うので一致しない(users_guide/restart.md の「中断なしランとの一致」の例外)。
cd "$(dirname "$(readlink -f "$0")")" || exit 1
[ $# -ge 1 ] || { echo "usage: restart_check.sh <command to run encflow...>" >&2; exit 2; }
tmp=$(mktemp -p .)
trap 'rm -f "$tmp"' EXIT

variant() {   # variant <dir_result> <dir_save> <tt> <f_state_restore>
    sed -e "s/^  tt = 86400 .*/  tt = $3/" \
        -e "s|^  dir_result = 'result_min'$|  dir_result = '$1'|" \
        -e "s|^  dir_save = 'save_min'$|  dir_save = '$2'\n  f_state_restore = $4|" \
        -e "s/^  f_prec_lapse = 1$/  f_prec_lapse = 0/" \
        param_min.txt
}
run() {   # run <dir_result> <dir_save> <tt> <f_state_restore>
    variant "$@" > "$tmp"
    grep -q "^  dir_save = '$2'$" "$tmp" && grep -q "^  tt = $3$" "$tmp" && grep -q "^  f_prec_lapse = 0$" "$tmp" \
        && grep -q "^  f_state_restore = $4$" "$tmp" \
        || { echo "ERROR: could not make the restart configuration from param_min.txt" >&2; exit 1; }
    rm -rf "$1"
    "${cmd[@]}" "$tmp" > "Screen_$1.log" 2>&1 || { echo "ERROR: run $1 failed (see Screen_$1.log)" >&2; exit 1; }
}
check() {   # check <名前> <保存の時刻 s>
    local c=$1 n
    rm -rf "save_rs_$c"
    run "result_rs_${c}1" "save_rs_$c" "$2" 0       # 途中で保存
    run "result_rs_${c}2" "save_rs_$c" 86400 1      # 再開して 24 時まで
    for f in state.dat swflow_enc.dat snow.dat glacier.dat; do
        cmp -s "save_rs_all/$f" "save_rs_$c/$f" \
            || { echo "ERROR: $c: $f after the restart at $2 s differs from the straight run" >&2; exit 1; }
    done
    # 再開した計算の Log.txt の行(見出しと再開の初めの行を除く)が、通しの計算の Log.txt の終わりの行と同じであること
    # (1 行目は 6 列目の Runge を除く。awk は両方の行を同じ形に詰め直す)
    n=$(($(wc -l < "result_rs_${c}2/Log.txt") - 2))
    [ "$n" -ge 11 ] || { echo "ERROR: $c: only $n rows in result_rs_${c}2/Log.txt" >&2; exit 1; }
    if ! diff <(tail -n "$n" "result_rs_${c}2/Log.txt" | awk 'NR == 1 {$6 = ""} {print}') \
              <(tail -n "$n" result_rs_all/Log.txt | awk 'NR == 1 {$6 = ""} {print}') > /dev/null; then
        echo "ERROR: $c: the last $n rows of Log.txt after the restart at $2 s differ from the straight run" >&2
        exit 1
    fi
    echo "  ok   $c: save at 86400 s (state, swflow_enc, snow, glacier) and the last $n rows of Log.txt identical" \
         "between the straight run and the restart at $2 s"
}

cmd=("$@")
rm -rf save_rs_all
run result_rs_all save_rs_all 86400 0                   # 通し
check b12 43200
check m12 45000
