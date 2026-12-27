#!/bin/bash
# suspbeta: MPI 実行(N ランク)+ 検定 + 逐次 save とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/mpi_env.sh "$NP"
CASES="bp lo hi rn mix vr vm rv rvm cons pool_rn pool_tf pmix_rn pmix_tf"

python3 "$sdir/make_init.py" z > zinit.txt
python3 "$sdir/make_init.py" h > hinit.txt
python3 "$sdir/make_init.py" n > rn.txt
python3 "$sdir/make_init.py" pz > zpool.txt
python3 "$sdir/make_init.py" ph > hpool.txt

export ENCFLOW_EXPECT_NP="$NP"
for c in $CASES; do
    rm -rf "result_$c" "save_$c"
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi "param_$c.txt" > "Screen_$c.log" 2>&1 \
        || { echo "ERROR: param_$c.txt (np=$NP) run failed (see Screen_$c.log)" >&2; exit 1; }
done

rc=0
python3 "$sdir/Check_suspbeta.py" || rc=1
for c in $CASES; do
    if [ -d "save_${c}_serial" ]; then
        if cmp -s "save_$c/state.dat" "save_${c}_serial/state.dat"; then
            echo "=== $c: state.dat is bit-identical to the serial result ==="
        else
            echo "MISMATCH: save_$c/state.dat != save_${c}_serial/state.dat" >&2
            rc=1
        fi
    else
        echo "WARNING: save_${c}_serial not found (run ./Run.sh first)" >&2
    fi
done
exit $rc
