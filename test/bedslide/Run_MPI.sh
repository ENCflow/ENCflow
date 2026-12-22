#!/bin/bash
# bedslide: MPI 実行(N ランク)+ 検定 + 逐次 save とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)
# state.dat / geomorph_bedslide.dat は gather → rank0 書きのため
# ランク数不変(バイト一致)のはず(既定のビルドで。§28.5)

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/serial_cmp.sh
. ../Scripts/mpi_env.sh "$NP"

for k in zbench dbbench zrot dbrot z db; do
    python3 "$sdir/make_init.py" $k > $k.txt || exit 1
done

export ENCFLOW_EXPECT_NP="$NP"
rc=0
cmp_save() {   # $1 = save dir(逐次は $1_serial)
    if [ -d "$1_serial" ]; then
        if cmp -s "$1/state.dat" "$1_serial/state.dat" \
           && cmp -s "$1/geomorph_bedslide.dat" "$1_serial/geomorph_bedslide.dat"; then
            echo "=== $1: state.dat / geomorph_bedslide.dat are bit-identical to the serial result ==="
        else
            serial_mismatch "$1" || rc=1
        fi
    else
        echo "WARNING: $1_serial not found (run ./Run.sh first)" >&2
    fi
}

set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_bench.txt | tee Screen.log || exit 1
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_rot.txt | tee -a Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_bedslide.py" bench || rc=1
cmp_save save_bench
cmp_save save_rot

set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param.txt | tee Screen_tsunami.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_bedslide.py" tsunami || rc=1
cmp_save save

set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_plunge.txt | tee Screen_plunge.log || exit 1
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_mix.txt | tee Screen_mix.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_bedslide.py" plunge || rc=1
cmp_save save_plunge
exit $rc
