#!/bin/bash
# wallflow: 途中で保存して再開した計算が、通しの計算とビット一致することの検定(判定 10。developer.md §7.11)
#   restart_check.sh <実行のコマンド…>    例: restart_check.sh ./encflow
#                                              restart_check.sh mpirun -np 2 ./encflow_mpi
# param_restart_<構成>.txt の通しの計算(Run.sh・Run_MPI.sh が先に回す。60 秒)と、30 秒で保存して 60 秒まで再開した計算の、
# 終わりに保存した状態をバイト比較する(save_info.txt は日付が入るので比べない)。30 秒は、破堤が進む途中で陸の地盤が
# 動いた後(breach)と、河床が堤防の天端より高い時(sect)
cd "$(dirname "$(readlink -f "$0")")" || exit 1
[ $# -ge 1 ] || { echo "usage: restart_check.sh <command to run encflow...>" >&2; exit 2; }
tmp=$(mktemp -p .)
trap 'rm -f "$tmp"' EXIT

part() {   # part <構成> <rt1|rt2> <tt> <f_state_restore>: 通しの設定を書き換えて回す
    sed -e "s/^  tt = 60$/  tt = $3/" -e "s/^  f_state_restore = 0 /  f_state_restore = $4 /" \
        -e "s/^  dir_result = 'result_restart_$1'$/  dir_result = 'result_restart_$1_$2'/" \
        -e "s/^  dir_save = 'save_restart_$1'$/  dir_save = 'save_restart_$1_rt'/" "param_restart_$1.txt" > "$tmp"
    for s in "tt = $3" "f_state_restore = $4" "dir_result = 'result_restart_$1_$2'" "dir_save = 'save_restart_$1_rt'"; do
        grep -q "^  $s" "$tmp" || { echo "ERROR: could not set $s in param_restart_$1.txt" >&2; exit 1; }
    done
    "${cmd[@]}" "$tmp" > "Screen_restart_$1_$2.log" 2>&1 \
        || { echo "ERROR: the $2 run of restart_$1 failed (Screen_restart_$1_$2.log)" >&2; exit 1; }
}

cmd=("$@")
rc=0
for c in breach sect; do
    rm -rf "save_restart_${c}_rt"
    part $c rt1 30 0        # 途中で保存
    part $c rt2 60 1        # 再開して終わりまで
    n=0 bad=
    for f in "save_restart_$c"/*.dat; do
        n=$((n + 1))
        cmp -s "$f" "save_restart_${c}_rt/${f##*/}" || bad="$bad ${f##*/}"
    done
    if [ $n -ge 2 ] && [ -z "$bad" ]; then
        echo "  (10) ok   restart_$c: the saved state at 60 s is identical between the straight run and the restart at 30 s"
    else
        echo "  (10) FAIL restart_$c: the saved state at 60 s differs from the straight run after the restart at 30 s:$bad" >&2
        rc=1
    fi
done
exit $rc
