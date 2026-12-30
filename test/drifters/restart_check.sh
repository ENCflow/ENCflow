#!/bin/bash
# drifters: 保存 → 再開の確認(Run.sh と Run_MPI.sh が呼ぶ。developer.md §264)
#   restart_check.sh <実行のコマンド…>    例: restart_check.sh ./encflow
#                                            restart_check.sh mpirun -np 2 ./encflow_mpi
# flat(3600 s = 座礁した船・陸で待つ車・領域の外へ出た船がある時刻)と chan(520 s = 区域に着く途中)を、通しの計算と、
# 途中で保存して再開した計算で回し、終わりに保存した状態(state.dat・swflow_enc.dat・drifters.dat)、再開した後の
# drifters.csv の行、画面の終わりの割合を比べる(どれも同じ文字列。save_info.txt は日付が入るので比べない)。
# 続けて、chan の保存した状態から、(1) 着いた後に区域 df_absorb を変えて再開すると止まること、(2) 漂流物なしで続けて保存し
# 直すと drifters.dat が消え、次に漂流物を足して再開すると、出発点から始まることを確かめる
cd "$(dirname "$(readlink -f "$0")")" || exit 1
[ $# -ge 1 ] || { echo "usage: restart_check.sh <command to run encflow...>" >&2; exit 2; }
tmp=$(mktemp -p .)
trap 'rm -f "$tmp"' EXIT

cmd=("$@")
make_param() {   # make_param <構成> <名前> <dir_save> <tt> <f_state_restore> [sed の式…]: 設定を $tmp に書く
    local c=$1 name=$2 save=$3 tt=$4 rt=$5; shift 5
    sed -e "s/^  tt = [0-9]*$/  tt = $tt/" \
        -e "s|^  dir_result = 'result_$c'$|  dir_result = 'result_$name'\n  dir_save = '$save'\n  f_state_save = 1\n  f_state_restore = $rt|" \
        "$@" "param_$c.txt" > "$tmp"
    grep -q "^  dir_save = '$save'$" "$tmp" && grep -q "^  tt = $tt$" "$tmp" \
        || { echo "ERROR: could not make the $name configuration" >&2; exit 1; }
    rm -rf "result_$name"
}
run() {   # run <make_param の引数>: result_<名前>・Screen_<名前>.log に書く
    make_param "$@"
    "${cmd[@]}" "$tmp" > "Screen_$2.log" 2>&1 || { echo "ERROR: $2 failed (see Screen_$2.log)" >&2; exit 1; }
}

check() {   # check <構成> <保存する時刻> <終わりの時刻>
    rm -rf save_all save_rt
    run "$1" rt_all save_all "$3" 0         # 通し
    run "$1" rt_1 save_rt "$2" 0            # 途中で保存
    run "$1" rt_2 save_rt "$3" 1            # 再開して終わりまで
    for f in state.dat swflow_enc.dat drifters.dat; do
        cmp -s "save_all/$f" "save_rt/$f" \
            || { echo "  FAIL $1: $f after the restart differs from the straight run" >&2; exit 1; }
    done
    n=$(($(wc -l < result_rt_2/drifters.csv) - 1))                            # 見出しを除く行の数
    [ "$n" -gt 0 ] && cmp -s <(tail -n "$n" result_rt_all/drifters.csv) <(tail -n "$n" result_rt_2/drifters.csv) \
        || { echo "  FAIL $1: drifters.csv after the restart differs from the straight run" >&2; exit 1; }
    grep -q "at the end" Screen_rt_all.log && cmp -s <(grep "at the end" Screen_rt_all.log) <(grep "at the end" Screen_rt_2.log) \
        || { echo "  FAIL $1: the shares on the screen after the restart differ from the straight run" >&2; exit 1; }
    echo "  ok   $1: the saved state at $3 s, the records of drifters.csv and the shares on the screen are identical between the straight run and the restart at $2 s"
    rm -rf save_all result_rt_all result_rt_1 result_rt_2 Screen_rt_*.log
}

changed_zone() {   # changed_zone <時刻>: 群 1 がすでに区域 1 に着いている状態(save_rt)を、区域 2 に変えて再開すると止まる
    local msg="ERROR: drifters: group 1 of the saved state has already arrived in zone 1; df_absorb(1) must stay 1: save_rt/drifters.dat"
    make_param chan rt_zone save_rt "$1" 1 -e 's/^  df_absorb(1) = 1$/  df_absorb(1) = 2/'
    grep -q '^  df_absorb(1) = 2$' "$tmp" || { echo "ERROR: could not make the rt_zone configuration" >&2; exit 1; }
    if "${cmd[@]}" "$tmp" > Screen_rt_zone.log 2>&1 || ! grep -qF "$msg" Screen_rt_zone.log; then
        echo "  FAIL chan: a restart that changes df_absorb after arrivals must stop (see Screen_rt_zone.log)" >&2; exit 1
    fi
    echo "  ok   chan: a restart that changes df_absorb after arrivals stops"
}

stale_state() {   # stale_state <時刻> <時刻>: 漂流物なしで続けて保存し直すと、save_rt/drifters.dat が消える
    run chan rt_none save_rt "$1" 1 -e '/^  fn_drifters = /d'
    if grep -q '^  fn_drifters' "$tmp" || [ -e save_rt/drifters.dat ] \
        || ! grep -qF "drifters: deleted save_rt/drifters.dat of an earlier run" Screen_rt_none.log; then
        echo "  FAIL chan: a run without drifters must not leave the old drifters.dat in the saved state" >&2; exit 1
    fi
    run chan rt_new save_rt "$2" 1
    # はじめの行: 群 2 は、出発点から流れ始める(すべて流れていて、出発点の区域 3 にいる)
    if ! grep -qF "drifters: the saved state has no drifters (save_rt/drifters.dat); they start from the given starts" Screen_rt_new.log \
        || ! awk -F, 'NR == 3 { ok = ($2 == 2 && $3 == 1 && $NF == 1) } END { exit !ok }' result_rt_new/drifters.csv; then
        echo "  FAIL chan: drifters added to a saved state without them must start from the given starts" >&2; exit 1
    fi
    echo "  ok   chan: a run without drifters deletes the old drifters.dat, and drifters added after it start from the given starts"
}

check flat 3600 5400
check chan 520 800
changed_zone 801
stale_state 801 802
rm -rf save_rt result_rt_zone result_rt_none result_rt_new Screen_rt_*.log
