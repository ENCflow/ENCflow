#!/bin/bash
# rockfall: MPI 実行(N ランク)+ 検定 + 逐次 save とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/mpi_env.sh "$NP"

python3 "$sdir/make_init.py" > zinit.txt

export ENCFLOW_EXPECT_NP="$NP"
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param.txt | tee Screen.log || exit 1
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_rockfall.py" save || rc=1
if [ -d save_serial ]; then
    if cmp -s save/state.dat save_serial/state.dat; then
        echo "=== state.dat is bit-identical to the serial result (save_serial) ==="
    else
        echo "MISMATCH: save/state.dat != save_serial/state.dat" >&2
        rc=1
    fi
else
    echo "WARNING: save_serial not found (run ./Run.sh first)" >&2
fi
# 基岩版(rf_bedrock = 1)
python3 "$sdir/make_init.py" --sdzero
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_bed.txt | tee Screen_bed.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_rockfall.py" save_bed result_bed bed=save || rc=1
if [ -d save_bed_serial ]; then
    if cmp -s save_bed/state.dat save_bed_serial/state.dat; then
        echo "=== save_bed/state.dat is bit-identical to the serial result (save_bed_serial) ==="
    else
        echo "MISMATCH: save_bed/state.dat != save_bed_serial/state.dat" >&2
        rc=1
    fi
else
    echo "WARNING: save_bed_serial not found (run ./Run.sh first)" >&2
fi
# 崖錐の溶食(§86.7)
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_talus0.txt | tee Screen_talus0.log || exit 1
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_talus1.txt | tee Screen_talus1.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_talus.py" result_talus0 result_talus1 0.6666667 0.2 || rc=1
if [ -d result_talus1_serial ]; then
    ok=1
    for f in Z9998.txt Sd9998.txt Ht9998.txt; do
        cmp -s result_talus1/$f result_talus1_serial/$f || { echo "MISMATCH: result_talus1/$f != result_talus1_serial/$f" >&2; ok=0; }
    done
    if [ $ok -eq 1 ]; then
        echo "=== result_talus1: Z/Sd/Ht are identical to the serial result (result_talus1_serial) ==="
    else
        rc=1
    fi
else
    echo "WARNING: result_talus1_serial not found (run ./Run.sh first)" >&2
fi
# 窓版(rf_rc = 3 m)
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_rc.txt | tee Screen_rc.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_rockfall.py" save_rc result_rc rc=3 || rc=1
if [ -d save_rc_serial ]; then
    if cmp -s save_rc/state.dat save_rc_serial/state.dat; then
        echo "=== save_rc/state.dat is bit-identical to the serial result (save_rc_serial) ==="
    else
        echo "MISMATCH: save_rc/state.dat != save_rc_serial/state.dat" >&2
        rc=1
    fi
else
    echo "WARNING: save_rc_serial not found (run ./Run.sh first)" >&2
fi
# 支え方式(rf_fface = 0。柱の崩落)
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_face.txt | tee Screen_face.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_rockfall.py" save_face result_face rc=3 face=1 || rc=1
if [ -d save_face_serial ]; then
    if cmp -s save_face/state.dat save_face_serial/state.dat && cmp -s save_face/geomorph_rockfall.dat save_face_serial/geomorph_rockfall.dat; then
        echo "=== save_face/{state,geomorph_rockfall}.dat are bit-identical to the serial result (save_face_serial) ==="
    else
        echo "MISMATCH: save_face/* != save_face_serial/*" >&2
        rc=1
    fi
else
    echo "WARNING: save_face_serial not found (run ./Run.sh first)" >&2
fi
# 張り出し版(rf_uc = 0.5 m。降雨 + 乾式侵食)
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_uc.txt 2>&1 | tee Screen_uc.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_rockfall.py" save_uc result_uc rc=3 face=1 uc=Screen_uc.log hc=15 || rc=1
if [ -d save_uc_serial ]; then
    if cmp -s save_uc/state.dat save_uc_serial/state.dat && cmp -s save_uc/geomorph_rockfall.dat save_uc_serial/geomorph_rockfall.dat; then
        echo "=== save_uc/{state,geomorph_rockfall}.dat are bit-identical to the serial result (save_uc_serial) ==="
    else
        echo "MISMATCH: save_uc/* != save_uc_serial/*" >&2
        rc=1
    fi
else
    echo "WARNING: save_uc_serial not found (run ./Run.sh first)" >&2
fi
# 海セル版
python3 "$sdir/make_init.py" --sea
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_sea.txt 2>&1 | tee Screen_sea.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_rockfall.py" save_sea result_sea sea=Screen_sea.log || rc=1
if [ -d save_sea_serial ]; then
    if cmp -s save_sea/state.dat save_sea_serial/state.dat; then
        echo "=== save_sea/state.dat is bit-identical to the serial result (save_sea_serial) ==="
    else
        echo "MISMATCH: save_sea/state.dat != save_sea_serial/state.dat" >&2
        rc=1
    fi
else
    echo "WARNING: save_sea_serial not found (run ./Run.sh first)" >&2
fi
# 円錐(rf_iso。§197)
python3 "$sdir/make_init.py" --cone
for c in "cone hc=1 rc=1 iso=1" "cone_sq hc=1 rc=1 iso=0" "cone_adj hc=1 rc=0 iso=1" "cone_adjsq hc=1 rc=0 iso=0" \
         "cone_rc14 hc=1.4 rc=1.4 iso=1" "cone_disc hc=1 rc=1 iso=2"; do
    set -- $c
    set -o pipefail
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$1.txt | tee Screen_$1.log || exit 1
    set +o pipefail
    echo ""
    python3 "$sdir/Check_cone.py" save_$1 $2 $3 $4 || rc=1
    if [ -d save_$1_serial ]; then
        if cmp -s save_$1/state.dat save_$1_serial/state.dat; then
            echo "=== save_$1/state.dat is bit-identical to the serial result (save_$1_serial) ==="
        else
            echo "MISMATCH: save_$1/state.dat != save_$1_serial/state.dat" >&2
            rc=1
        fi
    else
        echo "WARNING: save_$1_serial not found (run ./Run.sh first)" >&2
    fi
done
# 曲がった断面の台地(rf_iso = 1 と 2。§197.11)
python3 "$sdir/make_init.py" --shoulder
for c in "shoulder iso=1" "shoulder_disc iso=2"; do
    set -- $c
    set -o pipefail
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$1.txt | tee Screen_$1.log || exit 1
    set +o pipefail
    echo ""
    python3 "$sdir/Check_shoulder.py" save_$1 $2 || rc=1
    if [ -d save_$1_serial ]; then
        if cmp -s save_$1/state.dat save_$1_serial/state.dat; then
            echo "=== save_$1/state.dat is bit-identical to the serial result (save_$1_serial) ==="
        else
            echo "MISMATCH: save_$1/state.dat != save_$1_serial/state.dat" >&2
            rc=1
        fi
    else
        echo "WARNING: save_$1_serial not found (run ./Run.sh first)" >&2
    fi
done
exit $rc
