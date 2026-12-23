#!/bin/bash
# wqwash: 保存 → 再開の確認(Run.sh と Run_MPI.sh が呼ぶ。developer.md §205)
#   restart_check.sh <実行のコマンド…>    例: restart_check.sh ./encflow
#                                            restart_check.sh mpirun -np 2 ./encflow_mpi
# (a) 2 成分のプール(param_rain.txt)を、1800 s の通しの計算と、900 s で保存して 1800 s まで続けた計算で回し、
#     終わりに保存した状態(state.dat・swflow_enc.dat・wq.dat)をバイト比較する(save_info.txt は日付が入るので
#     比べない)。900 s では速い成分も遅い成分も残っている
# (b) 成分の数の違う設定で再開すると止まること(2 成分の保存 → 1 成分、1 成分の保存 → 2 成分)
cd "$(dirname "$(readlink -f "$0")")" || exit 1
[ $# -ge 1 ] || { echo "usage: restart_check.sh <command to run encflow...>" >&2; exit 2; }
tmp=$(mktemp -p .)
trap 'rm -f "$tmp"' EXIT

run() {   # run <元の設定> <名前> <dir_save> <tt> <f_state_restore>: result_<名前>・Screen_<名前>.log に書く
    sed -e "s/^  tt = 1800$/  tt = $4/" \
        -e "s|^  dir_result = 'result_[a-z0-9]*'$|  dir_result = 'result_$2'\n  dir_save = '$3'\n  f_state_save = 1\n  f_state_restore = $5|" \
        "param_$1.txt" > "$tmp"
    grep -q "^  dir_save = '$3'$" "$tmp" && grep -q "^  tt = $4$" "$tmp" \
        || { echo "ERROR: could not make the $2 configuration" >&2; exit 1; }
    rm -rf "result_$2"
    "${cmd[@]}" "$tmp" > "Screen_$2.log" 2>&1
}
must_run() { run "$@" || { echo "ERROR: $2 failed (see Screen_$2.log)" >&2; exit 1; }; }
must_stop() {   # must_stop <止まるときの文> <run の引数…>
    local msg=$1; shift
    if run "$@"; then echo "  FAIL $2 ran to the end; it must stop at the restart" >&2; exit 1; fi
    grep -qF "ERROR: $msg" "Screen_$2.log" \
        || { echo "  FAIL $2 stopped without the expected message (see Screen_$2.log)" >&2; exit 1; }
    echo "  ok   $2 stops: $msg"
}

cmd=("$@")
rm -rf save_all save_rt save_one save_two
must_run rain rt_all save_all 1800 0        # 通し
must_run rain rt_1 save_rt 900 0            # 途中で保存
cp -r save_rt save_two                      # (b) のために、900 s の 2 成分の保存を取っておく
must_run rain rt_2 save_rt 1800 1           # 再開して終わりまで
for f in state.dat swflow_enc.dat wq.dat; do
    cmp -s "save_all/$f" "save_rt/$f" \
        || { echo "  FAIL $f after the restart differs from the straight run" >&2; exit 1; }
done
echo "  ok   state.dat, swflow_enc.dat and wq.dat at 1800 s identical between the straight run and the restart at 900 s"

must_run rain1 rt_one save_one 900 0
mis="wq: number of surface-pool components in the state file"
must_stop "$mis (2) does not match the current setup (1, wq_pool_frac)" rain1 rt_2to1 save_two 1800 1
must_stop "$mis (1) does not match the current setup (2, wq_pool_frac)" rain rt_1to2 save_one 1800 1
rm -rf save_all save_rt save_one save_two
