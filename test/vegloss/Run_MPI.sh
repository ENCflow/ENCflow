#!/bin/bash
# vegloss: MPI 実行(N ランク)+ 検定 + 逐次 save とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/mpi_env.sh "$NP"
CASES="moment moment0 scour turb sub"

python3 "$sdir/make_init.py" || exit 1

export ENCFLOW_EXPECT_NP="$NP"
for c in $CASES; do
    rm -rf "result_$c" "save_$c"
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi "param_$c.txt" > "Screen_$c.log" 2>&1 \
        || { echo "ERROR: param_$c.txt (np=$NP) run failed (see Screen_$c.log)" >&2; exit 1; }
done

rc=0
python3 "$sdir/Check_vegloss.py" || rc=1
for c in $CASES; do
    if [ ! -d "save_${c}_serial" ]; then
        echo "WARNING: save_${c}_serial not found (run ./Run.sh first)" >&2
        continue
    fi
    for f in "save_${c}_serial"/*.dat; do
        f=$(basename "$f")
        if cmp -s "save_$c/$f" "save_${c}_serial/$f"; then
            echo "=== $c: $f is bit-identical to the serial result ==="
        else
            echo "MISMATCH: save_$c/$f != save_${c}_serial/$f" >&2
            rc=1
        fi
    done
done
exit $rc
