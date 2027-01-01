#!/bin/bash
# tidebasin: MPI 実行(N ランク)+ 検定 + 逐次の結果とのバイト比較(developer.md §283)
#   ./Run_MPI.sh [N](既定 2。N <= 4。計算する行は 8 行で、1 ランクに 2 行以上が要る)
# 帯の境は、海のセル・水位規定セルの列を横切る。逐次の結果(Run.sh が result_serial/ に残す)があれば、出力のファイル(Log.txt と分布。
# 結果のフォルダに写した設定ファイルを除く)をそれとバイト比較する。なければ(CI の MPI のジョブ)、同じ実行ファイルの 1 ランクの
# 計算(sea_n と stage_p)と比べる
NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/serial_cmp.sh
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}   # 小さな格子なので 1 スレッドで十分
. ../Scripts/mpi_env.sh "$NP"

run() {   # run <ランク数> <param> <ログ>
    ENCFLOW_EXPECT_NP="$1" mpirun -np "$1" $MPIRUN_OPTS ./encflow_mpi "$2" > "$3" 2>&1 \
        || { echo "ERROR: $2 (np=$1) run failed (see $3)" >&2; exit 1; }
}
differs() {   # differs <結果のフォルダ> <比べるフォルダ>: 違うファイルの名前(設定ファイルを除く)
    (cd "$1" && find . -type f ! -name 'param_*' ! -name 'wrk_*' | sort) \
        | while read -r f; do cmp -s "$1/$f" "$2/$f" || echo "$1/$f"; done
}

python3 "$sdir/make_tidebasin.py" || exit 1
cases="sea_n stage_n sea_p stage_p"
for c in $cases; do
    rm -rf result_$c
    run "$NP" param_$c.txt Screen_$c.log
done
rc=0
python3 "$sdir/Check_tidebasin.py" || rc=1
if [ -d result_serial ]; then
    for c in $cases; do
        d=$(differs result_$c result_serial/$c)
        [ -z "$d" ] || serial_mismatch "$d" || rc=1
    done
    [ $rc -ne 0 ] || echo "  ok   all output files identical to the serial run (np=$NP)"
elif [ "$NP" != 1 ]; then
    for c in sea_n stage_p; do
        rm -rf result_wrk
        sed "s/'result_$c'/'result_wrk'/" param_$c.txt > tb_wrk_np1.txt
        run 1 tb_wrk_np1.txt Screen_wrk.log
        d=$(cd result_$c && find . -type f ! -name '*.txt' -o -name 'Log.txt' | sort \
            | while read -r f; do cmp -s "$f" "../result_wrk/$f" || echo "$f"; done)
        [ -z "$d" ] || { echo "  FAIL $c differs from the np=1 run: $d" >&2; rc=1; }
    done
    rm -rf result_wrk tb_wrk_np1.txt
    [ $rc -ne 0 ] || echo "  ok   output files of sea_n and stage_p identical between np=$NP and np=1"
fi
if [ $rc -eq 0 ]; then
    echo "=== tidebasin MPI verification PASS (np=$NP) ==="
else
    echo "=== tidebasin MPI verification FAIL (np=$NP) ===" >&2
fi
exit $rc
