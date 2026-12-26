#!/bin/bash
# scalarflux: 保存 → 再開の確認(Run.sh と Run_MPI.sh が呼ぶ。developer.md §254)
#   restart_check.sh <実行のコマンド…>    例: restart_check.sh ./encflow
#                                            restart_check.sh mpirun -np 2 ./encflow_mpi
# 込み入った流れの池(wrk_param_pond.txt)と、流れに沿う溝(wrk_param_trench45.txt)を、通しの計算と、途中で保存して
# 終わりまで続けた計算で回し、終わりに保存した状態の配列(state.dat・swflow_enc.dat と、あれば wq.dat)をバイト比較する
# (save_info.txt は日付が入るので比べない)。組み替えた流量はステップごとに求め直すので、保存する状態には何も足していない
cd "$(dirname "$(readlink -f "$0")")" || exit 1
[ $# -ge 1 ] || { echo "usage: restart_check.sh <command to run encflow...>" >&2; exit 2; }
tmp=$(mktemp -p .)
trap 'rm -f "$tmp"' EXIT

cmd=("$@")
run() {   # run <構成> <名前> <dir_save> <tt> <f_state_restore>: result_<名前>・Screen_<名前>.log に書く
    sed -e "s/^  tt = [0-9]*$/  tt = $4/" -e "s/^  f_state_save = 1.*$/  f_state_save = 1\n  f_state_restore = $5/" -e "/^  f_state_restore = 0$/d" \
        -e "s|^  dir_result = 'result_$1'$|  dir_result = 'result_$2'|; s|^  dir_save = 'save_$1'$|  dir_save = '$3'|" \
        "wrk_param_$1.txt" > "$tmp"
    [ "$5" = 0 ] || grep -q "^  f_state_restore = $5$" "$tmp" || { echo "ERROR: could not make the $2 configuration" >&2; exit 1; }
    grep -q "^  dir_save = '$3'$" "$tmp" && grep -q "^  tt = $4$" "$tmp" \
        || { echo "ERROR: could not make the $2 configuration" >&2; exit 1; }
    rm -rf "result_$2"
    "${cmd[@]}" "$tmp" > "Screen_$2.log" 2>&1 || { echo "ERROR: $2 failed (see Screen_$2.log)" >&2; exit 1; }
}

for spec in "pond 300 100" "trench45 360 180"; do
    set -- $spec                             # 構成、終わりの時刻、保存する時刻 (s)
    rm -rf save_all save_rt
    run "$1" rt_all save_all "$2" 0          # 通し
    run "$1" rt_1 save_rt "$3" 0             # 途中で保存
    run "$1" rt_2 save_rt "$2" 1             # 再開して終わりまで
    files=$(cd save_all && ls | grep '\.dat$')
    for f in $files; do
        cmp -s "save_all/$f" "save_rt/$f" \
            || { echo "  FAIL $1: $f after the restart differs from the straight run" >&2; exit 1; }
    done
    echo "  ok   $1: $(echo $files) at $2 s identical between the straight run and the restart at $3 s"
done
rm -rf save_all save_rt result_rt_all result_rt_1 result_rt_2
