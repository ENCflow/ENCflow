#!/bin/bash
# wave_shore: MPI 実行(N ランク)+ 検定 + 逐次 save とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/mpi_env.sh "$NP"

python3 "$sdir/make_init.py" z > zinit.txt
python3 "$sdir/make_init.py" sd > sdinit.txt
python3 "$sdir/make_init.py" z bar > zinit_bar.txt
python3 "$sdir/make_init.py" sd bar > sdinit_bar.txt
python3 "$sdir/make_init.py" z right > zinit_right.txt
python3 "$sdir/make_init.py" z left > zinit_left.txt

export ENCFLOW_EXPECT_NP="$NP"
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_low.txt | tee Screen.log || exit 1
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_high.txt | tee -a Screen.log || exit 1
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_high0.txt | tee -a Screen.log || exit 1
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_bar.txt | tee -a Screen.log || exit 1
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_bar0.txt | tee -a Screen.log || exit 1
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_off.txt | tee -a Screen.log || exit 1
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_nowave.txt | tee -a Screen.log || exit 1
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_right.txt | tee -a Screen.log || exit 1
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_left.txt | tee -a Screen.log || exit 1
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_wave_shore.py" || rc=1
"$sdir/restart_check.sh" mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi || rc=1
for c in low high high0 bar bar0 off nowave right left turn turn_rt1 turn_rt0; do
    if [ -d save_${c}_serial ]; then
        bad=
        for f in save_${c}_serial/*.dat; do          # state.dat・swflow_enc.dat・(沿岸漂砂があれば)geomorph_wave.dat
            cmp -s "$f" "save_$c/${f##*/}" || bad="$bad ${f##*/}"
        done
        if [ -z "$bad" ]; then
            echo "=== $c: the saved state is bit-identical to the serial result ==="
        else
            echo "MISMATCH: save_$c differs from save_${c}_serial:$bad" >&2
            rc=1
        fi
    else
        echo "WARNING: save_${c}_serial not found (run ./Run.sh first)" >&2
    fi
done
exit $rc
