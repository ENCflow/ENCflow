#!/bin/bash
# diffusion: MPI 実行(N ランク)+ 解析解比較 + 逐次結果とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)
# param.txt・param_wall.txt・param_still.txt を回す(param_fine.txt は逐次だけ)。
# プローブ CSV は点集約方式によりランク数不変(ULP=0)なので、逐次実行(Run.sh)の控え
# result_serial/ が存在すればバイト比較も行う。param_still.txt は最後の状態
# (save_still/state.dat)を save_still_serial/ と比べる

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")

../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/mpi_env.sh "$NP"

export ENCFLOW_EXPECT_NP="$NP"
python3 "$sdir/make_walls.py" || exit 1

: > Screen.log
set -o pipefail
for c in param param_wall param_still; do
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi $c.txt | tee -a Screen.log || exit 1
done
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_analytic.py" result/probes 1.0 || rc=1
python3 "$sdir/Check_analytic.py" wall result_wall/probes 1.0 || rc=1
python3 "$sdir/Check_analytic.py" still result_still || rc=1

if [ -d result_serial ] && [ -d save_still_serial ]; then
    ok=1
    for f in result_serial/probes/probe*.csv; do
        cmp -s "$f" "result/probes/$(basename "$f")" || { echo "MISMATCH: $f" >&2; ok=0; }
    done
    for f in result_serial/wall/probes/probe*.csv; do
        cmp -s "$f" "result_wall/probes/$(basename "$f")" || { echo "MISMATCH: $f" >&2; ok=0; }
    done
    cmp -s save_still_serial/state.dat save_still/state.dat || { echo "MISMATCH: save_still/state.dat" >&2; ok=0; }
    if [ $ok -eq 1 ]; then
        echo "=== probe CSVs and the final state of param_still are bit-identical to the serial result ==="
    else
        rc=1
    fi
else
    echo "WARNING: result_serial not found (run ./Run.sh first)" >&2
fi

exit $rc
