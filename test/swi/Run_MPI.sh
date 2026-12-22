#!/bin/bash
# swi: MPI 実行(N ランク)+ 検定 + 逐次結果とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)
# タンク状態は swi.dat(gather → rank0 書き)、Swi 出力もランク数不変のはず

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/serial_cmp.sh
. ../Scripts/mpi_env.sh "$NP"

export ENCFLOW_EXPECT_NP="$NP"
rc=0
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param.txt | tee Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_swi.py" result || rc=1
if [ -d save_serial ]; then
    for f in state.dat swi.dat; do
        if cmp -s save/$f save_serial/$f; then
            echo "=== swi: save/$f is bit-identical to the serial result ==="
        else
            serial_mismatch "save/$f" || rc=1
        fi
    done
    for f in Swi9998.txt Swi9999.txt Swit9999.txt; do
        if cmp -s result/$f save_serial/$f; then
            echo "=== swi: $f is bit-identical to the serial result ==="
        else
            serial_mismatch "result/$f" || rc=1
        fi
    done
else
    echo "WARNING: save_serial not found (run ./Run.sh first)" >&2
fi
exit $rc
