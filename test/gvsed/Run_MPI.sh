#!/bin/bash
# gvsed: MPI 実行(N ランク)+ 検定 + 逐次の保存とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)
# 6 構成を回し、Check_gvsed.py の検定と、逐次の Run.sh が残した save_<構成>_serial との state.dat の
# バイト比較を行う(state.dat は gather → rank0 書きのためランク数不変のはず)

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/mpi_env.sh "$NP"

export ENCFLOW_EXPECT_NP="$NP"
python3 "$sdir/make_init.py" || exit 1
rc=0
for c in su db mix msu gw dbgw; do
    rm -rf result_$c save_$c
    set -o pipefail
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$c.txt 2>&1 | tee screen_$c.log || exit 1
    set +o pipefail
    echo ""
    python3 "$sdir/Check_gvsed.py" $c || rc=1
    if [ -d save_${c}_serial ]; then
        if cmp -s save_$c/state.dat save_${c}_serial/state.dat; then
            echo "=== save_$c/state.dat is bit-identical to the serial result (save_${c}_serial) ==="
        else
            echo "MISMATCH: save_$c/state.dat != save_${c}_serial/state.dat" >&2
            rc=1
        fi
    else
        echo "WARNING: save_${c}_serial not found (run ./Run.sh first)" >&2
    fi
done
exit $rc
