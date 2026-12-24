#!/bin/bash
# wallsed: MPI 実行(N ランク)+ 検定 + 逐次 save とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)
# state.dat は gather → rank0 書きのためランク数不変(バイト一致)のはず

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/mpi_env.sh "$NP"

python3 "$sdir/make_wallsed.py" || exit 1
cases=$(python3 "$sdir/make_wallsed.py" list)

export ENCFLOW_EXPECT_NP="$NP"
for c in $cases; do
    rm -rf "result_$c" "save_$c"
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi "wrk_$c.txt" > "Screen_$c.log" 2>&1 \
        || { echo "ERROR: the run of $c (np=$NP) failed (see Screen_$c.log)" >&2; exit 1; }
done

rc=0
python3 "$sdir/Check_wallsed.py" || rc=1
nsame=0
for c in $cases; do
    if [ -d "save_${c}_serial" ]; then
        if cmp -s "save_$c/state.dat" "save_${c}_serial/state.dat"; then
            nsame=$((nsame + 1))
        else
            echo "MISMATCH: save_$c/state.dat != save_${c}_serial/state.dat" >&2
            rc=1
        fi
    else
        echo "WARNING: save_${c}_serial not found (run ./Run.sh first)" >&2
    fi
done
echo "=== state.dat of $nsame of $(echo $cases | wc -w) runs is bit-identical to the serial result ==="
exit $rc
