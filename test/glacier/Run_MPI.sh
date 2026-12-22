#!/bin/bash
# glacier: MPI 実行(N ランク)+ 解析解比較 + 逐次結果とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)
# 分布出力(Hi/Z)は rank0 集約方式によりランク数不変(ULP=0)なので、
# Run.sh が残す逐次の result*_serial/ ともバイト比較する(無ければ WARNING を出して比べない)。
# 構成 8(保存 → 再開の往復。restart_check.sh)も同じランク数で確かめる

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")

../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/mpi_env.sh "$NP"

python3 "$sdir/Make_input.py" || exit 1

export ENCFLOW_EXPECT_NP="$NP"
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param.txt | tee Screen.log || exit 1
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_cirque.txt | tee Screen_cirque.log || exit 1
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_ava.txt | tee Screen_ava.log || exit 1
for c in lc lc2 lc0 lc02; do
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$c.txt | tee Screen_$c.log || exit 1
done
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_d4.txt | tee Screen_d4.log || exit 1
for c in ch0w1 ch45w1 ch0w3 ch45w3 ch45w3q; do
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$c.txt | tee Screen_$c.log || exit 1
done
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_halfar.py" result Screen.log || rc=1
python3 "$sdir/Check_cirque.py" result_cirque || rc=1
python3 "$sdir/Check_ava.py" result_ava Screen_ava.log || rc=1
python3 "$sdir/Check_lc.py" || rc=1
python3 "$sdir/Check_halfar.py" result_d4 Screen_d4.log || rc=1
python3 "$sdir/Check_chan.py" || rc=1

echo "=== restart round trip (configuration 8) ==="
"$sdir/restart_check.sh" mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi || rc=1

for pair in "result result_serial" "result_cirque result_cirque_serial" "result_ava result_ava_serial" \
            "result_lc result_lc_serial" "result_lc2 result_lc2_serial" \
            "result_lc0 result_lc0_serial" "result_lc02 result_lc02_serial" \
            "result_d4 result_d4_serial" "result_ch0w1 result_ch0w1_serial" \
            "result_ch45w1 result_ch45w1_serial" "result_ch0w3 result_ch0w3_serial" \
            "result_ch45w3 result_ch45w3_serial" "result_ch45w3q result_ch45w3q_serial"; do
    set -- $pair
    if [ -d "$2" ]; then
        ok=1
        for f in "$2"/*.txt; do
            cmp -s "$f" "$1/$(basename "$f")" || { echo "MISMATCH: $f" >&2; ok=0; }
        done
        if [ $ok -eq 1 ]; then
            echo "=== $1 is bit-identical to the serial result ($2) ==="
        else
            rc=1
        fi
    else
        echo "WARNING: $2 not found (run ./Run.sh first to compare the gridded output)" >&2
    fi
done

exit $rc
