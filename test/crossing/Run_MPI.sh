#!/bin/bash
# crossing: MPI 実行(N ランク)+ 検定(developer.md §161)
#   ./Run_MPI.sh [N](既定 2)
# 全ケースを N ランクで回して Check_crossing.py で判定し、dem・bank(make_crossing.py mpi)は 1 ランク
# (同じ実行ファイル)でも回して、Log.txt・流量の台帳・最後の分布 H をバイト比較する。カルバートの
# 呑口(j = 18)と吐口(j = 24)は、N = 2・4 で別の帯に入る

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/mpi_env.sh "$NP"

python3 "$sdir/make_crossing.py" || exit 1
cases=$(python3 "$sdir/make_crossing.py" list)
mcases=$(python3 "$sdir/make_crossing.py" mpi)

tmp=$(mktemp -p .)
trap 'rm -f "$tmp"' EXIT
: > Screen.log
rc=0
for c in $cases; do
    echo "--- $c (np=$NP)"
    rm -rf "result_$c"
    export ENCFLOW_EXPECT_NP="$NP"
    if ! mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi p_$c.txt >> Screen.log 2>&1; then
        echo "FAIL: the run of $c terminated abnormally (see Screen.log)" >&2
        exit 1
    fi
done
for c in $mcases; do
    rm -rf "result_${c}_np1"
    sed "s/^  dir_result = 'result_$c'/  dir_result = 'result_${c}_np1'/" p_$c.txt > "$tmp"
    export ENCFLOW_EXPECT_NP=1
    mpirun -np 1 $MPIRUN_OPTS ./encflow_mpi "$tmp" >> Screen.log 2>&1 || exit 1
    for f in Log.txt structures/culvert0001.csv H0006.txt; do
        if cmp -s "result_$c/$f" "result_${c}_np1/$f"; then
            echo "  ok   result_$c/$f identical between np=$NP and np=1"
        else
            echo "FAIL: result_$c/$f differs between np=$NP and np=1" >&2
            rc=1
        fi
    done
done
echo ""

python3 "$sdir/Check_crossing.py" || rc=1
if [ $rc -eq 0 ]; then
    echo "=== crossing MPI verification PASS ==="
else
    echo "=== crossing MPI verification FAIL ===" >&2
fi
exit $rc
