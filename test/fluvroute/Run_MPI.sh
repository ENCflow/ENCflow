#!/bin/bash
# fluvroute: MPI 実行(N ランク)+ 検定 + 逐次 save とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/mpi_env.sh "$NP"

for k in uni cross step para; do
    python3 "$sdir/make_init.py" z $k > z_$k.txt
    python3 "$sdir/make_init.py" sd $k > sd_$k.txt
    python3 "$sdir/make_init.py" inflow $k > inflow_$k.txt
done
for k in step para; do
    python3 "$sdir/make_init.py" h $k > h_$k.txt
    python3 "$sdir/make_init.py" bc $k > bc_$k.txt
done
python3 "$sdir/make_init.py" mask para > mask_para.txt
for w in z sd h mask rw width bc; do python3 "$sdir/make_init.py" $w steep > ${w}_steep.txt; done
python3 "$sdir/make_init.py" z box > z_box.txt
python3 "$sdir/make_init.py" sd box > sd_box.txt
python3 "$sdir/make_init.py" h box > h_box.txt

CASES="uni0 uni1 cross0 cross1 box1 step0 step1 para0 para1 steep1 steepm1 steep0 steepm0"
export ENCFLOW_EXPECT_NP="$NP"
set -o pipefail
for c in $CASES; do
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$c.txt 2>&1 | tee Screen_$c.log | tee -a Screen.log || exit 1
done
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_fluvroute.py" || rc=1
for c in $CASES; do
    if [ -d save_${c}_serial ]; then
        if cmp -s save_$c/state.dat save_${c}_serial/state.dat; then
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
