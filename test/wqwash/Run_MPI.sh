#!/bin/bash
# wqwash: MPI 実行(N ランク)+ 検定 + 保存と再開 + 出力のバイト一致の確認(developer.md §206)
#   ./Run_MPI.sh [N](既定 2。行の最も少ない構成が 8 行なので N <= 4)
# 逐次(Run.sh)と同じ 8 構成を N ランクで回して同じ検定を行い、同じバイナリの np = 1 と、全構成の出力の
# ファイル(Log.txt・wq.csv・分布・測線。結果のフォルダに写した設定ファイルを除く)をバイト比較する。
# 逐次の結果(Run.sh が result_serial/ に残す)があれば、それともバイト比較する(CI の MPI のジョブには無い)
NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/serial_cmp.sh
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}   # 小さな格子なので 1 スレッドで十分
. ../Scripts/mpi_env.sh "$NP"

run() {   # run <ランク数> <param> <ログ>
    ENCFLOW_EXPECT_NP="$1" mpirun -np "$1" $MPIRUN_OPTS ./encflow_mpi "$2" > "$3" 2>&1 \
        || { echo "ERROR: $2 (np=$1) run failed (see $3)" >&2; exit 1; }
}
differs() {   # differs <結果のフォルダ> <比べるフォルダ>: 違うファイルの名前(設定ファイルを除く)
    (cd "$1" && find . -type f ! -name 'param_*' ! -name 'wrk_*' | sort) \
        | while read -r f; do cmp -s "$1/$f" "$2/$f" || echo "$1/$f"; done
}

python3 "$sdir/make_wqwash.py" || exit 1
cases="rain rain1 raina rainb shear build buildlin settle"
for c in $cases; do
    rm -rf result_$c
    run "$NP" param_$c.txt Screen_$c.log
done
python3 "$sdir/Check_wqwash.py" || exit 1

echo "restart"
ENCFLOW_EXPECT_NP="$NP" "$sdir/restart_check.sh" mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi || exit 1

if [ "$NP" != 1 ]; then
    for c in $cases; do
        rm -rf result_${c}_np1
        sed -e "s/^  dir_result = 'result_$c'/  dir_result = 'result_${c}_np1'/" param_$c.txt > wrk_np1.txt
        run 1 wrk_np1.txt Screen_${c}_np1.log
        d=$(differs result_$c result_${c}_np1)
        [ -z "$d" ] || { echo "  FAIL differs from the np=1 run: $d" >&2; exit 1; }
        rm -rf result_${c}_np1 Screen_${c}_np1.log
    done
    rm -f wrk_np1.txt
    echo "  ok   all output files of all configurations identical between np=$NP and np=1"
fi
rc=0
if [ -d result_serial ]; then
    for c in $cases; do
        d=$(differs result_$c result_serial/$c)
        [ -z "$d" ] || serial_mismatch "$d" || rc=1
    done
    [ $rc -ne 0 ] || echo "  ok   all output files of all configurations identical to the serial run (np=$NP)"
else
    echo "WARNING: result_serial not found (run ./Run.sh first); not compared with the serial run" >&2
fi
if [ $rc -eq 0 ]; then
    echo "=== wqwash verification PASS (np=$NP) ==="
else
    echo "=== wqwash verification FAIL (np=$NP) ===" >&2
fi
exit $rc
