#!/bin/bash
# lake: MPI 実行 + 検定(湖沼の湖面のラスタ指定・自動の線形 HV・水位固定湖沼・湖水位の地下水頭強制 dam_gw と、
#   その保存・再開。developer.md §22.1)
#   ./Run_MPI.sh [N](既定 2。格子は 21 行なので、1 ランク 2 行以上の制約から N <= 10)
# Run.sh と同じ 5 本(構成 1・1L・再開の 2 本・構成 2)を N ランクで回し、同じ判定(構成 1 と 1L のバイト一致と
# Check_lake.py)を行う。帯の境は 3 つの湖と帯水層を南北に切る。N が 1 でなければ、構成 1・2 を同じ実行
# ファイルの 1 ランクでも回し、結果がバイト一致することを確かめる(ランク数で結果が変わらないこと。CI の MPI の
# ジョブには逐次の結果がないので、こちらが判定 6 の本体になる)。Run.sh が残した *_serial/ があれば、構成 1・2 と
# 再開側の結果が逐次とバイト一致することも確かめる(既定のビルドでは不一致を不合格にし、fast のビルドでは
# 警告だけにする。serial_cmp.sh。developer.md §172.2)
NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" mpi || exit 1
python3 "$sdir/make_input.py" || exit 1
. "$sdir/../Scripts/serial_cmp.sh"
. "$sdir/../Scripts/mpi_env.sh" "$NP"
export ENCFLOW_EXPECT_NP="$NP"

run() {   # run <param> <ログ>
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi "$1" > "$2" 2>&1 \
        || { echo "ERROR: $1 (np=$NP) run failed (see $2)" >&2; exit 1; }
}
rm -rf result_chain result_list result_rt1 result_rt2 result_closed wrk_save_rt
run param_chain.txt Screen_chain.log
run wrk_param_list.txt Screen_list.log
run wrk_param_rt1.txt Screen_rt1.log
run wrk_param_rt2.txt Screen_rt2.log
run param_closed.txt Screen_closed.log

rc=0
if diff -r -x 'param*.txt' -x 'wrk_param*.txt' result_chain result_list > /dev/null; then
    echo "=== lake surfaces: result_list (cell lists) is bit-identical to result_chain (raster) (np=$NP) ==="
else
    echo "FAIL: result_list (cell lists) differs from result_chain (raster) (np=$NP)" >&2
    rc=1
fi
python3 Check_lake.py || rc=1

if [ "$NP" != 1 ]; then
    for c in chain closed; do
        prm=wrk_param_${c}_np1.txt
        sed -e "s/dir_result = 'result_${c}'/dir_result = 'result_${c}_np1'/" param_${c}.txt > "$prm"
        grep -q "dir_result = 'result_${c}_np1'" "$prm" || { echo "ERROR: dir_result not found in param_${c}.txt" >&2; exit 1; }
        rm -rf result_${c}_np1
        ENCFLOW_EXPECT_NP=1 mpirun -np 1 $MPIRUN_OPTS ./encflow_mpi "$prm" > Screen_${c}_np1.log 2>&1 \
            || { echo "ERROR: $prm (np=1) run failed (see Screen_${c}_np1.log)" >&2; exit 1; }
        if diff -r -x 'param*.txt' -x 'wrk_param*.txt' result_$c result_${c}_np1 > /dev/null; then
            echo "=== result_$c is bit-identical between np=$NP and np=1 ==="
        else
            echo "FAIL: result_$c differs between np=$NP and np=1" >&2
            rc=1
        fi
        rm -rf result_${c}_np1 "$prm"
    done
fi

for d in result_chain result_closed result_rt2; do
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
    echo "=== lake MPI verification PASS (np=$NP) ==="
else
    echo "=== lake MPI verification FAIL (np=$NP) ===" >&2
fi
exit $rc
