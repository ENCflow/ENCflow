#!/bin/bash
# wallflow: MPI 実行(N ランク)+ 検定(再開の検定を含む)+ 逐次 save とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/serial_cmp.sh
. ../Scripts/mpi_env.sh "$NP"

python3 "$sdir/make_wallflow.py" || exit 1

configs="over_wl1 over_wl0 over_r0 over_rect over_flap hold_wl1 hold_wl0
         drain_flap_wl1 drain_flap_wl0 drain_pump_wl1 edge_ns edge_we edge_wl0 flow_ns flow_we
         restart_breach restart_sect"
export ENCFLOW_EXPECT_NP="$NP"
set -o pipefail
: > Screen.log
for c in $configs; do
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$c.txt | tee -a Screen.log || exit 1
done
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_wallflow.py" || rc=1
"$sdir/restart_check.sh" mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi || rc=1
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
