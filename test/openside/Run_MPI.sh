#!/bin/bash
# openside: MPI 実行(N ランク)+ 検定 + 出力と保存した状態のバイト一致の確認(developer.md §255)
#   ./Run_MPI.sh [N](既定 2。N <= 4。1 ランクに 2 行以上が要り、格子は 8 行)
# 逐次(Run.sh)の 19 構成のうち、1 行だけの line_x(MPI の実行ファイルは 1 ランクでも 2 行以上が要る)を除く 18 構成を N ランクで
# 回して同じ検定を行い、2 構成(np1)は同じバイナリの np = 1 と、出力のファイル(Log.txt と分布。結果のフォルダに写した設定
# ファイルを除く)・保存した状態(*.dat)をバイト比較する。帯の境は、口のある池の口の
# 2 行の間と、海のセルの列を横切る。逐次の結果(Run.sh が result_serial/・save_serial/ に残す)があれば、全構成をそれとも
# バイト比較する(CI の MPI のジョブには無い)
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
differs() {   # differs <結果か保存のフォルダ> <比べるフォルダ>: 違うファイルの名前(設定ファイルと日付の入る save_info.txt を除く)
    [ -d "$1" ] || return 0
    (cd "$1" && find . -type f ! -name 'p_*' ! -name 'save_info.txt' | sort) \
        | while read -r f; do cmp -s "$1/$f" "$2/$f" || echo "$1/$f"; done
}

python3 "$sdir/make_openside.py" || exit 1
cases=$(python3 -B -c "import make_openside as M; print(*[c for c in M.CASES if c != 'line_x'])") || exit 1
np1="drain_e sea"
for c in $cases; do
    rm -rf result_$c save_$c
    run "$NP" p_$c.txt Screen_$c.log
done
python3 "$sdir/Check_openside.py" $cases || exit 1

if [ "$NP" != 1 ]; then
    for c in $np1; do
        rm -rf result_${c}_np1 save_${c}_np1
        sed -e "s/'result_$c'/'result_${c}_np1'/; s/'save_$c'/'save_${c}_np1'/" p_$c.txt > p_wrk_np1.txt
        run 1 p_wrk_np1.txt Screen_${c}_np1.log
        d=$(differs result_$c result_${c}_np1; differs save_$c save_${c}_np1)
        [ -z "$d" ] || { echo "  FAIL differs from the np=1 run: $d" >&2; exit 1; }
        rm -rf result_${c}_np1 save_${c}_np1 Screen_${c}_np1.log
    done
    rm -f p_wrk_np1.txt
    echo "  ok   all output files and saved states of $np1 identical between np=$NP and np=1"
fi
rc=0
if [ -d result_serial ]; then
    for c in $cases; do
        d=$(differs result_$c result_serial/$c; differs save_$c save_serial/$c)
        [ -z "$d" ] || serial_mismatch "$d" || rc=1
    done
    [ $rc -ne 0 ] || echo "  ok   all output files and saved states of all configurations identical to the serial run (np=$NP)"
else
    echo "WARNING: result_serial not found (run ./Run.sh first); not compared with the serial run" >&2
fi
if [ $rc -eq 0 ]; then
    echo "=== openside verification PASS (np=$NP) ==="
else
    echo "=== openside verification FAIL (np=$NP) ===" >&2
fi
exit $rc
