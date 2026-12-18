#!/bin/bash
# volcano: MPI 実行(N ランク)+ 検定 + 逐次 save とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)
# state.dat は gather → rank0 書きのためランク数不変(バイト一致)のはず

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/serial_cmp.sh
. ../Scripts/mpi_env.sh "$NP"

python3 "$sdir/make_init.py" z > zinit.txt
python3 "$sdir/make_init.py" db > dbinit.txt

export ENCFLOW_EXPECT_NP="$NP"
rc=0

# 構成1: Voellmy
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param.txt | tee Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_volcano.py" save voellmy || rc=1
if [ -d save_serial ]; then
    if cmp -s save/state.dat save_serial/state.dat; then
        echo "=== Voellmy: state.dat is bit-identical to the serial result ==="
    else
        serial_mismatch "save/state.dat" || rc=1
    fi
else
    echo "WARNING: save_serial not found (run ./Run.sh first)" >&2
fi

# 構成2: τ_y 一定停止応力
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_ty.txt | tee -a Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_volcano.py" save_ty tauy || rc=1
if [ -d save_ty_serial ]; then
    if cmp -s save_ty/state.dat save_ty_serial/state.dat; then
        echo "=== τ_y: state.dat is bit-identical to the serial result ==="
    else
        serial_mismatch "save_ty/state.dat" || rc=1
    fi
else
    echo "WARNING: save_ty_serial not found (run ./Run.sh first)" >&2
fi
exit $rc
