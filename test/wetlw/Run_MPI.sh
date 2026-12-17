#!/bin/bash
# wetlw: MPI 実行(N ランク)+ 検定 + 逐次 save とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/mpi_env.sh "$NP"

export ENCFLOW_EXPECT_NP="$NP"
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_0.txt | tee Screen.log || exit 1
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_l.txt | tee -a Screen.log || exit 1
set +o pipefail
echo ""

rc=0
python3 "$sdir/../suspend/Check_suspend.py" save_0 || rc=1
python3 "$sdir/../suspend/Check_suspend.py" save_l || rc=1
python3 "$sdir/Check_spread.py" save_0 save_l || rc=1

for s in save_0 save_l; do
    if [ -d ${s}_serial ]; then
        if cmp -s $s/state.dat ${s}_serial/state.dat; then
            echo "=== $s/state.dat is bit-identical to the serial result ==="
        else
            echo "MISMATCH: $s/state.dat != ${s}_serial/state.dat" >&2
            rc=1
        fi
    else
        echo "WARNING: ${s}_serial not found (run ./Run.sh first)" >&2
    fi
done
exit $rc
