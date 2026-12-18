#!/bin/bash
# avalanche: MPI 実行(N ランク)+ 検定 + 逐次 save とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/serial_cmp.sh
. ../Scripts/mpi_env.sh "$NP"

python3 "$sdir/make_init.py" > dbinit.txt || exit 1

export ENCFLOW_EXPECT_NP="$NP"
rc=0
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param.txt | tee Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_avalanche.py" save || rc=1
if [ -d save_serial ]; then
    if cmp -s save/state.dat save_serial/state.dat; then
        echo "=== avalanche: state.dat is bit-identical to the serial result ==="
    else
        serial_mismatch "save/state.dat" || rc=1
    fi
else
    echo "WARNING: save_serial not found (run ./Run.sh first)" >&2
fi

# 構成 2〜5(一様な斜面)とリスタートの往復
python3 "$sdir/make_init.py" sheet || exit 1
set -o pipefail
for k in sh0 shm shh sht shm1 shm2; do
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$k.txt | tee -a Screen.log || exit 1
done
set +o pipefail
echo ""
python3 "$sdir/Check_sheet.py" || rc=1
for f in state.dat swflow_enc.dat geomorph_debris.dat; do
    if cmp -s save_shm/$f save_shmr/$f; then
        echo "restart (run 3, saved at 4 s and restored): $f is bit-identical to the uninterrupted run : PASS"
    else
        echo "restart (run 3): $f does not match the uninterrupted run : FAIL" >&2
        rc=1
    fi
done
for k in sh0 shm shh sht; do
    if [ -d save_${k}_serial ]; then
        nd=0
        for f in save_${k}_serial/*.dat; do
            cmp -s "$f" "save_$k/$(basename "$f")" || nd=$((nd + 1))
        done
        if [ $nd -eq 0 ]; then
            echo "=== avalanche $k: save is bit-identical to the serial result ==="
        else
            serial_mismatch "save_$k ($nd files)" || rc=1
        fi
    else
        echo "WARNING: save_${k}_serial not found (run ./Run.sh first)" >&2
    fi
done
exit $rc
