#!/bin/bash
# bldgdebris: MPI 実行(ランク数不変の検定)
#   ./Run_MPI.sh [N]   (既定 N=2。行は 20 なので N <= 10)
# 構成1・2・4 を 1 ランクと N ランク(同じ実行ファイル)で実行し、N ランクの結果に Check_bldgdebris.py の
# 検定を当てて、1 ランクと N ランクの state.dat・bldgdebris.dat がバイト一致することを求める(違えば
# 不合格。ランク数で結果が変わらないことの検定。developer.md §63.12)。Run.sh が残した save*_serial/ との
# バイト比較は、既定のビルドでは不一致を不合格にし、fast のビルドでは警告だけにする(serial_cmp.sh。
# developer.md §172.2)。

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/serial_cmp.sh
. ../Scripts/mpi_env.sh "$NP"
rc=0

compare_serial() {
    local sdir_saved=$1 label=$2
    if [ -d ${sdir_saved}_serial ]; then
        for f in state.dat bldgdebris.dat; do
            if cmp -s $sdir_saved/$f ${sdir_saved}_serial/$f; then
                echo "=== $label: $f is bit-identical to the serial result ==="
            else
                serial_mismatch "$sdir_saved/$f" || rc=1
            fi
        done
    else
        echo "WARNING: ${sdir_saved}_serial not found (run ./Run.sh first)" >&2
    fi
}

# 構成を 1 ランクで回して保存先・出力先を <名前>_np1 に移し、同じ param を N ランクで回して比べる
run_np1_npn() {
    local prm=$1 save=$2 res=$3 label=$4
    set -o pipefail
    export ENCFLOW_EXPECT_NP=1
    mpirun -np 1 $MPIRUN_OPTS ./encflow_mpi $prm >> Screen.log || exit 1
    rm -rf ${save}_np1 ${res}_np1
    mv $save ${save}_np1 && mv $res ${res}_np1 || exit 1
    export ENCFLOW_EXPECT_NP="$NP"
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi $prm | tee -a Screen.log || exit 1
    set +o pipefail
    echo ""
    python3 "$sdir/Check_bldgdebris.py" $save || rc=1
    for f in state.dat bldgdebris.dat; do
        if cmp -s $save/$f ${save}_np1/$f; then
            echo "=== $label: $f is byte-identical between np=$NP and np=1 ==="
        else
            echo "FAIL: $label: $save/$f differs between np=$NP and np=1 (the result depends on the number of ranks)" >&2
            rc=1
        fi
    done
    compare_serial $save "$label"
}

: > Screen.log
run_np1_npn param.txt save result "configuration 1"
run_np1_npn param_dw.txt save_dw result_dw "configuration 2"
run_np1_npn param_gv.txt save_gv result_gv "configuration 4"

if [ $rc -eq 0 ]; then
    echo "=== bldgdebris MPI verification PASS ==="
else
    echo "=== bldgdebris MPI verification FAIL ===" >&2
fi
exit $rc
