#!/bin/bash
# wqbound: 保存 → 再開が通しの計算とビット一致することの検定(判定 6。§30.11・§7.4。Run.sh と Run_MPI.sh が呼ぶ)
#   restart_check.sh [--no-rev] <実行のコマンド…>    例: restart_check.sh ./encflow
#                                                        restart_check.sh --no-rev mpirun -np 2 ./encflow_mpi
# 各構成を、通しの計算と、途中で保存して同じ終わりの時刻まで続けた計算で回し、終わりに保存した状態
# (state.dat・swflow_enc.dat・wq.dat)をバイト比較する(save_info.txt は日付が入るので比べない)
#   in  : param.txt のまま(区間流入の濃度が一定の 2 mg/L)。3600 s の通しと 1800 s で保存・再開
#   ser : 区間流入の濃度と水位規定セルの境界濃度を時系列にし、規定水位を 0.6 m にした写し
#         (規定セルから水が入るので、境界濃度が濃度に効く)。in と同じ時刻
#   rev : param_rev.txt のまま(規定水位の時系列が 1〜1.5 時間に 0 m から 0.5 m へ上がる)。5400 s の通しと、
#         規定水位が上がる途中(0.083 m。開始の時刻の 0 m と違う)の 3900 s で保存・再開
# 再開の最初のステップの境界の濃度が保存の時刻の値でなければ wq.dat が違い(in・ser。水の状態は一致する)、
# 規定水位が保存の時刻の値でなければ 3 つとも違う(rev)。param_rev.txt は 1 行の水路で、2 ランク以上の
# 帯に分けられない(1 ランクに 2 行以上が要る)ので、MPI の Run_MPI.sh は --no-rev で rev を外す
cd "$(dirname "$(readlink -f "$0")")" || exit 1
norev=
if [ "$1" = --no-rev ]; then norev=1; shift; fi
[ $# -ge 1 ] || { echo "usage: restart_check.sh [--no-rev] <command to run encflow...>" >&2; exit 2; }
tmp=$(mktemp -p .)
trap 'rm -f "$tmp"' EXIT

variant() {   # variant <構成 in|ser|rev> <dir_result> <dir_save> <tt> <f_state_restore>
    local src=param.txt tt0=3600 dr0=result body=()
    case $1 in
        ser) body=(-e "s|^  wq_in_conc(1) = 2.0 .*|  wq_in_series(:,1,1) = 0.0, 1.0\n  wq_in_series(:,2,1) = 0.04, 3.0\n  wq_stage_series(:,1,1) = 0.0, 0.5\n  wq_stage_series(:,2,1) = 0.04, 1.5|"
                   -e "s|^  stage_eta(1) = -999.0 .*|  stage_eta(1) = 0.6|") ;;
        rev) src=param_rev.txt; tt0=7200; dr0=result_rev ;;
    esac
    sed "${body[@]}" -e "s/^  tt = $tt0$/  tt = $4/" \
        -e "s|^  dir_result = '$dr0'$|  dir_result = '$2'\n  dir_save = '$3'\n  f_state_save = 1\n  f_state_restore = $5|" \
        "$src"
}
run() {   # run <構成> <dir_result> <dir_save> <tt> <f_state_restore>
    variant "$@" > "$tmp"
    grep -q "^  dir_save = '$3'$" "$tmp" && grep -q "^  tt = $4$" "$tmp" \
        || { echo "ERROR: could not make the $1 configuration" >&2; exit 1; }
    if [ "$1" = ser ]; then
        grep -q '^  wq_stage_series(:,2,1) = ' "$tmp" && grep -q '^  stage_eta(1) = 0.6$' "$tmp" \
            || { echo "ERROR: could not make the ser configuration from param.txt" >&2; exit 1; }
    fi
    rm -rf "$2"
    "${cmd[@]}" "$tmp" > "Screen_$2.log" 2>&1 || { echo "ERROR: $1 run ($2) failed" >&2; exit 1; }
}
check() {   # check <構成> <終わりの時刻 tt> <保存の時刻>
    local c=$1
    rm -rf "save_${c}_all" "save_${c}_rt"
    run "$c" "result_${c}_all" "save_${c}_all" "$2" 0    # 通し
    run "$c" "result_${c}_rt1" "save_${c}_rt" "$3" 0     # 途中で保存
    run "$c" "result_${c}_rt2" "save_${c}_rt" "$2" 1     # 再開して終わりまで
    for f in state.dat swflow_enc.dat wq.dat; do
        cmp -s "save_${c}_all/$f" "save_${c}_rt/$f" \
            || { echo "ERROR: $c: $f after the restart differs from the straight run" >&2; exit 1; }
    done
    echo "  ok   $c: state.dat, swflow_enc.dat and wq.dat at $2 s identical between the straight run and the restart at $3 s"
}

cmd=("$@")
check in 3600 1800
check ser 3600 1800
[ -n "$norev" ] || check rev 5400 3900
