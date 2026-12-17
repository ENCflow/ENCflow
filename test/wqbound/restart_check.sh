#!/bin/bash
# wqbound: 保存 → 再開が通しの計算とビット一致することの検定(判定 6。§30.11。Run.sh と Run_MPI.sh が呼ぶ)
#   restart_check.sh <実行のコマンド…>    例: restart_check.sh ./encflow
#                                              restart_check.sh mpirun -np 2 ./encflow_mpi
# 2 つの構成を、3600 s の通しの計算と、1800 s で保存して 3600 s まで続けた計算で回し、終わりに保存した
# 状態(state.dat・swflow_enc.dat・wq.dat)をバイト比較する(save_info.txt は日付が入るので比べない)
#   in  : param.txt のまま(区間流入の濃度が一定の 2 mg/L)
#   ser : 区間流入の濃度と水位規定セルの境界濃度を時系列にし、規定水位を 0.6 m にした写し
#         (規定セルから水が入るので、境界濃度が濃度に効く)
# 再開の最初のステップの境界の濃度が保存の時刻の値でなければ wq.dat が違う(水の状態は一致する)
cd "$(dirname "$(readlink -f "$0")")" || exit 1
[ $# -ge 1 ] || { echo "usage: restart_check.sh <command to run encflow...>" >&2; exit 2; }
tmp=$(mktemp -p .)
trap 'rm -f "$tmp"' EXIT

variant() {   # variant <構成 in|ser> <dir_result> <dir_save> <tt> <f_state_restore>
    local body=()
    if [ "$1" = ser ]; then
        body=(-e "s|^  wq_in_conc(1) = 2.0 .*|  wq_in_series(:,1,1) = 0.0, 1.0\n  wq_in_series(:,2,1) = 0.04, 3.0\n  wq_stage_series(:,1,1) = 0.0, 0.5\n  wq_stage_series(:,2,1) = 0.04, 1.5|"
              -e "s|^  stage_eta(1) = -999.0 .*|  stage_eta(1) = 0.6|")
    fi
    sed "${body[@]}" -e "s/^  tt = 3600$/  tt = $4/" \
        -e "s|^  dir_result = 'result'$|  dir_result = '$2'\n  dir_save = '$3'\n  f_state_save = 1\n  f_state_restore = $5|" \
        param.txt
}
run() {   # run <構成> <dir_result> <dir_save> <tt> <f_state_restore>
    variant "$@" > "$tmp"
    grep -q "^  dir_save = '$3'$" "$tmp" && grep -q "^  tt = $4$" "$tmp" \
        || { echo "ERROR: could not make the $1 configuration from param.txt" >&2; exit 1; }
    if [ "$1" = ser ]; then
        grep -q '^  wq_stage_series(:,2,1) = ' "$tmp" && grep -q '^  stage_eta(1) = 0.6$' "$tmp" \
            || { echo "ERROR: could not make the ser configuration from param.txt" >&2; exit 1; }
    fi
    rm -rf "$2"
    "${cmd[@]}" "$tmp" > "Screen_$2.log" 2>&1 || { echo "ERROR: $1 run ($2) failed" >&2; exit 1; }
}

cmd=("$@")
for c in in ser; do
    rm -rf "save_${c}_all" "save_${c}_rt"
    run $c "result_${c}_all" "save_${c}_all" 3600 0    # 通し(3600 s)
    run $c "result_${c}_rt1" "save_${c}_rt" 1800 0     # 1800 s で保存
    run $c "result_${c}_rt2" "save_${c}_rt" 3600 1     # 再開して 3600 s まで
    for f in state.dat swflow_enc.dat wq.dat; do
        cmp -s "save_${c}_all/$f" "save_${c}_rt/$f" \
            || { echo "ERROR: $c: $f after the restart differs from the straight run" >&2; exit 1; }
    done
    echo "  ok   $c: state.dat, swflow_enc.dat and wq.dat at 3600 s identical between the straight run and the restart at 1800 s"
done
