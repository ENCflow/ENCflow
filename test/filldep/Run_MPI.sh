#!/bin/bash
# filldep: MPI 実行 + 検定(窪地充填 f_fill_depres の越流点の水位と排水口の規則。developer.md §179)
#   ./Run_MPI.sh [N](既定 2。river は 9 行なので、1 ランク 2 行以上の制約から N <= 4)
# Run.sh と同じ 7 本を N ランクで回し、同じ判定(Check_filldep.py)を行う。充填は初期化で全ランクが全域の窓で
# 同じ計算をする(帯に分けない)ので、結果はランク数によらない。N が 1 でなければ、全部の構成を同じ実行
# ファイルの 1 ランクでも回し、結果がバイト一致することを確かめる。Run.sh が残した *_serial/ があれば、
# 逐次ともバイト一致することを確かめる(既定のビルドでは不一致を不合格にし、fast のビルドでは警告だけに
# する。serial_cmp.sh。developer.md §172.2)
NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" mpi || exit 1
python3 "$sdir/make_input.py" || exit 1
. "$sdir/../Scripts/serial_cmp.sh"
. "$sdir/../Scripts/mpi_env.sh" "$NP"
export ENCFLOW_EXPECT_NP="$NP"

prm() {   # prm <構成> → 設定ファイルの名前
    if [ -f "param_$1.txt" ]; then echo "param_$1.txt"; else echo "wrk_param_$1.txt"; fi
}
run() {   # run <param> <ログ>
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi "$1" > "$2" 2>&1 \
        || { echo "ERROR: $1 (np=$NP) run failed (see $2)" >&2; exit 1; }
}
CASES="basin channel river river_s river2 river3"
for c in $CASES noout; do rm -rf result_$c; done
for c in $CASES; do
    run "$(prm $c)" Screen_$c.log
done
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi wrk_param_noout.txt > Screen_noout.log 2>&1   # 止まるのが正しい
echo $? > wrk_noout_rc.txt

rc=0
python3 Check_filldep.py || rc=1

if [ "$NP" != 1 ]; then
    for c in $CASES; do
        p=$(prm $c)
        p1=wrk_param_${c}_np1.txt
        sed -e "s/dir_result = 'result_${c}'/dir_result = 'result_${c}_np1'/" "$p" > "$p1"
        grep -q "dir_result = 'result_${c}_np1'" "$p1" || { echo "ERROR: dir_result not found in $p" >&2; exit 1; }
        rm -rf result_${c}_np1
        ENCFLOW_EXPECT_NP=1 mpirun -np 1 $MPIRUN_OPTS ./encflow_mpi "$p1" > Screen_${c}_np1.log 2>&1 \
            || { echo "ERROR: $p1 (np=1) run failed (see Screen_${c}_np1.log)" >&2; exit 1; }
        if diff -r -x 'param*.txt' -x 'wrk_param*.txt' result_$c result_${c}_np1 > /dev/null; then
            echo "=== result_$c is bit-identical between np=$NP and np=1 ==="
        else
            echo "FAIL: result_$c differs between np=$NP and np=1" >&2
            rc=1
        fi
        rm -rf result_${c}_np1 "$p1"
    done
fi

for c in $CASES; do
    d=result_$c
    if [ -d "${d}_serial" ]; then
        if diff -r -x 'param*.txt' -x 'wrk_param*.txt' "$d" "${d}_serial" > /dev/null; then
            echo "=== $d is bit-identical to the serial run (np=$NP) ==="
        else
            serial_mismatch "$d" || rc=1
        fi
    else
        echo "WARNING: ${d}_serial not found (run ./Run.sh first)" >&2
    fi
done
if [ $rc -eq 0 ]; then
    echo "=== filldep MPI verification PASS (np=$NP) ==="
else
    echo "=== filldep MPI verification FAIL (np=$NP) ===" >&2
fi
exit $rc
