#!/bin/bash
# stageside: MPI 実行(N ランク)+ 検定
#   ./Run_MPI.sh [N](既定 2)
# 水路の格子は 8 行。np = 2 では、側方 Neumann の北の辺(行 1)と南の辺(行 8)を別のランクが持ち、np = 4 では
# 帯が 2 行ずつになる(境界として与えたセルの印は、各ランクが自分の確保範囲の分を付ける)。水の山の格子は
# 30 行(mx4)と 40 行(my4)、一様な流れ(un4)は 20 行、浜(w0・w4)は 10 行

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/mpi_env.sh "$NP"

python3 "$sdir/make_stageside.py" > ss_z.txt || exit 1
python3 "$sdir/make_stageside.py" sw > ss_sw.txt || exit 1
python3 "$sdir/make_stageside.py" mound || exit 1
python3 "$sdir/make_stageside.py" beach || exit 1

export ENCFLOW_EXPECT_NP="$NP"
rm -rf result_s3 result_s4 result_q3 result_q4 result_t3 result_t4 result_r3 result_r4 result_mx4 result_my4 \
    result_un4 result_w0 result_w4
: > Screen.log
rc=0
for c in s3 s4 q3 q4 t3 t4 r3 r4 mx4 my4 un4 w0 w4; do
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$c.txt >> Screen.log 2>&1 \
        || { echo "ERROR: param_$c run failed (see Screen.log)" >&2; rc=1; }
done
echo ""

python3 "$sdir/Check_stageside.py" || rc=1
if [ $rc -eq 0 ]; then
    echo "=== stageside MPI verification PASS ==="
else
    echo "=== stageside MPI verification FAIL ===" >&2
fi
exit $rc
