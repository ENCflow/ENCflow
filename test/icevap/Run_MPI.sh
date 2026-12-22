#!/bin/bash
# icevap: MPI 実行(既定値の同値検定。developer.md §66)
#   ./Run_MPI.sh [N]   (既定 N=2)
# 構成 e〜g の最小入力(param_X.txt)と既定値の明示(param_Xx.txt)を
# N ランクで実行し、save と result の全ファイル(result は run が写した param_*.txt を除く)が
# バイト一致することを検定する(既定値の採用が全ランクで同一であること)。最小入力の結果は
# 理論とも比べる(Check_icevap.py。README の項目 3・4)。Run.sh が残した
# save_X_serial/ があれば逐次結果とも比較する(既定のビルドでは不一致を不合格にし、fast のビルド
# では警告だけにする。serial_cmp.sh。developer.md §172.2)

NP=${1:-2}
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/serial_cmp.sh
. ../Scripts/mpi_env.sh "$NP"
export ENCFLOW_EXPECT_NP="$NP"
rc=0
rm -f Screen_mpi.log
for tag in e f g; do
    set -o pipefail
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_${tag}.txt  | tee -a Screen_mpi.log || exit 1
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_${tag}x.txt | tee -a Screen_mpi.log || exit 1
    set +o pipefail
    echo ""
    if diff -r -I '^! ENCflow restart save' save_${tag} save_${tag}x > /dev/null &&
       diff -r -x 'param_*.txt' result_${tag} result_${tag}x > /dev/null; then
        echo "=== config $tag (np=$NP): save/ and result/ are bit-identical between the minimal input and the explicit defaults ==="
    else
        echo "FAIL: config $tag (np=$NP) differs between the minimal input (defaults) and the explicit defaults" >&2
        rc=1
    fi
    if [ -d save_${tag}_serial ]; then
        if diff -r -I '^! ENCflow restart save' save_${tag} save_${tag}_serial > /dev/null; then
            echo "=== config $tag: save/ is bit-identical to the serial run ==="
        else
            serial_mismatch "save/ of config $tag" || rc=1
        fi
    else
        echo "WARNING: save_${tag}_serial not found (run ./Run.sh first)" >&2
    fi
done
ndef=$(grep -c "(default)" Screen_mpi.log)
echo "=== $ndef '(default)' lines were printed (expected 3) ==="
[ "$ndef" -eq 3 ] || { echo "FAIL: unexpected number of '(default)' lines" >&2; rc=1; }
python3 Check_icevap.py ic e result_e || rc=1
python3 Check_icevap.py ic f result_f || rc=1
python3 Check_icevap.py ev result_g || rc=1
if [ $rc -eq 0 ]; then
    echo "=== icevap MPI verification PASS ==="
else
    echo "=== icevap MPI verification FAIL ===" >&2
fi
exit $rc
