#!/bin/bash
# petmelt: MPI 実行(N ランク)+ 解析検定(可能蒸発散の式 f_evmodel = 2・3・4 と度日法の融雪。developer.md §27・§29・§31)
#   ./Run_MPI.sh [N](既定 2。行は 12 なので N <= 6)
# Run.sh と同じ 5 本を N ランクで回し、同じ判定(Check_petmelt.py)を行う。全セルが同じ状態で流れがないので、
# 結果はランク数によらない。N が 1 でなければ、全部の構成を同じ実行ファイルの 1 ランクでも回し、Log.txt と
# evap.csv がバイト一致することを確かめる。Run.sh が残した result_serial/ があれば、逐次ともバイト一致する
# ことを確かめる(既定のビルドでは不一致を不合格にし、fast のビルドでは警告だけにする。serial_cmp.sh。
# developer.md §172.2)
NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" mpi || exit 1
. "$sdir/../Scripts/serial_cmp.sh"
. "$sdir/../Scripts/mpi_env.sh" "$NP"
export ENCFLOW_EXPECT_NP="$NP"

tags="hamon thorn thorn_hot monthly melt"
outs() {   # outs <構成> → 比べる出力(melt は蒸発散を使わないので evap.csv がない)
    if [ "$1" = melt ]; then echo Log.txt; else echo Log.txt evap.csv; fi
}
for tag in $tags; do
    rm -rf result_$tag
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$tag.txt > Screen_$tag.log 2>&1 \
        || { echo "ERROR: param_$tag (np=$NP) run failed (see Screen_$tag.log)" >&2; exit 1; }
done

rc=0
python3 "$sdir/Check_petmelt.py" $tags || rc=1

if [ "$NP" != 1 ]; then
    for tag in $tags; do
        p1=wrk_param_${tag}_np1.txt
        sed -e "s/dir_result = 'result_${tag}'/dir_result = 'result_${tag}_np1'/" param_$tag.txt > "$p1"
        grep -q "dir_result = 'result_${tag}_np1'" "$p1" || { echo "ERROR: dir_result not found in param_$tag.txt" >&2; exit 1; }
        rm -rf result_${tag}_np1
        ENCFLOW_EXPECT_NP=1 mpirun -np 1 $MPIRUN_OPTS ./encflow_mpi "$p1" > Screen_${tag}_np1.log 2>&1 \
            || { echo "ERROR: $p1 (np=1) run failed (see Screen_${tag}_np1.log)" >&2; exit 1; }
        for f in $(outs $tag); do
            if cmp -s result_$tag/$f result_${tag}_np1/$f; then
                echo "  ok   result_$tag/$f is bit-identical between np=$NP and np=1"
            else
                echo "  FAIL result_$tag/$f differs between np=$NP and np=1" >&2
                rc=1
            fi
        done
        rm -rf result_${tag}_np1 "$p1" Screen_${tag}_np1.log
    done
fi

if [ -d result_serial ]; then
    for tag in $tags; do
        for f in $(outs $tag); do
            if cmp -s result_$tag/$f "result_serial/${f%.*}_$tag.${f##*.}"; then
                echo "  ok   result_$tag/$f is bit-identical to the serial run"
            else
                serial_mismatch "result_$tag/$f" || rc=1
            fi
        done
    done
else
    echo "WARNING: result_serial not found (run ./Run.sh first)" >&2
fi
if [ $rc -eq 0 ]; then
    echo "=== petmelt verification PASS (np=$NP) ==="
else
    echo "=== petmelt verification FAIL (np=$NP) ===" >&2
fi
exit $rc
