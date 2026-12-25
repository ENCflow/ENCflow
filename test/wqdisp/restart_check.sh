#!/bin/bash
# wqdisp: 保存 → 再開の確認(Run.sh と Run_MPI.sh が呼ぶ。developer.md §243)
#   restart_check.sh <実行のコマンド…>    例: restart_check.sh ./encflow
#                                            restart_check.sh mpirun -np 2 ./encflow_mpi
# 角ばった雲(param_sharp.txt。負の重みを抑える処理も働く)を、80 s の通しの計算と、40 s で保存して 80 s まで続けた計算で
# 回し、終わりに保存した状態(state.dat・swflow_enc.dat・wq.dat)をバイト比較する(save_info.txt は日付が入るので
# 比べない)。分散の係数はステップごとに水深と流速から求めるので、保存する状態には何も足していない
cd "$(dirname "$(readlink -f "$0")")" || exit 1
[ $# -ge 1 ] || { echo "usage: restart_check.sh <command to run encflow...>" >&2; exit 2; }
tmp=$(mktemp -p .)
trap 'rm -f "$tmp"' EXIT

cmd=("$@")
run() {   # run <名前> <dir_save> <tt> <f_state_restore>: result_<名前>・Screen_<名前>.log に書く
    sed -e "s/^  tt = 80$/  tt = $3/" \
        -e "s|^  dir_result = 'result_sharp'$|  dir_result = 'result_$1'\n  dir_save = '$2'\n  f_state_save = 1\n  f_state_restore = $4|" \
        param_sharp.txt > "$tmp"
    grep -q "^  dir_save = '$2'$" "$tmp" && grep -q "^  tt = $3$" "$tmp" \
        || { echo "ERROR: could not make the $1 configuration" >&2; exit 1; }
    rm -rf "result_$1"
    "${cmd[@]}" "$tmp" > "Screen_$1.log" 2>&1 || { echo "ERROR: $1 failed (see Screen_$1.log)" >&2; exit 1; }
}

rm -rf save_all save_rt
run rt_all save_all 80 0                    # 通し
run rt_1 save_rt 40 0                       # 途中で保存
run rt_2 save_rt 80 1                       # 再開して終わりまで
for f in state.dat swflow_enc.dat wq.dat; do
    cmp -s "save_all/$f" "save_rt/$f" \
        || { echo "  FAIL $f after the restart differs from the straight run" >&2; exit 1; }
done
echo "  ok   state.dat, swflow_enc.dat and wq.dat at 80 s identical between the straight run and the restart at 40 s"
rm -rf save_all save_rt result_rt_all result_rt_1 result_rt_2
