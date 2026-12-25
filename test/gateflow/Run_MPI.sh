#!/bin/bash
# gateflow: MPI 実行(N ランク)+ 検定 + 逐次 save とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/serial_cmp.sh
. ../Scripts/mpi_env.sh "$NP"

python3 "$sdir/make_gateflow.py" || exit 1

configs="gate_v4 gate_v3 oblique_v4 oblique_v3 height_v4 height_v3 vwall_v4 vwall_v3 plain_v4 plain_v3"
export ENCFLOW_EXPECT_NP="$NP"
set -o pipefail
: > Screen.log
for c in $configs; do
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$c.txt | tee -a Screen.log || exit 1
done
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_gateflow.py" || rc=1
for c in $configs; do
    if [ -d save_${c}_serial ]; then
        if cmp -s save_$c/state.dat save_${c}_serial/state.dat; then
            echo "=== $c: state.dat is bit-identical to the serial result ==="
        else
            serial_mismatch "save_$c/state.dat" || rc=1
        fi
    else
        echo "WARNING: save_${c}_serial not found (run ./Run.sh first)" >&2
    fi
done
exit $rc
