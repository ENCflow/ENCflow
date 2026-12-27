#!/bin/bash
# obliquebore: MPI 実行(N ランク)+ 検定 + 出力のバイト一致の確認(developer.md §252)
#   ./Run_MPI.sh [N](既定 2。N <= 42。1 ランクに 2 行以上が要り、行の少ない構成 still_60_2x4 は 85 行)
# 逐次(Run.sh)の 29 構成のうち、判定する 15 構成(f_advection_diagonal = 1)を N ランクで回して同じ検定を行う(既定の 0 の
# MPI は test/rectcell・test/dambreak などが回す)。5 構成(np1)は同じバイナリの np = 1 と、出力のファイル(Log.txt と分布。
# 結果のフォルダに写した設定ファイルを除く)をバイト比較する。前線は帯の境を斜めに横切る。東西に長いセルの構成は、
# f_advection_diagonal = 1 の側方面が、辺から 3 行先のエッジまで読む所を通る。
# 逐次の結果(Run.sh が result_serial/ に残す)があれば、全構成をそれともバイト比較する
NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/serial_cmp.sh
. ../Scripts/mpi_env.sh "$NP"

run() {   # run <ランク数> <param> <ログ>
    ENCFLOW_EXPECT_NP="$1" mpirun -np "$1" $MPIRUN_OPTS ./encflow_mpi "$2" > "$3" 2>&1 \
        || { echo "ERROR: $2 (np=$1) run failed (see $3)" >&2; exit 1; }
}
differs() {   # differs <結果のフォルダ> <比べるフォルダ>: 違うファイルの名前(設定ファイルを除く)
    (cd "$1" && find . -type f ! -name 'p_*' | sort) \
        | while read -r f; do cmp -s "$1/$f" "$2/$f" || echo "$1/$f"; done
}

python3 "$sdir/make_obliquebore.py" || exit 1
cases=$(python3 -B -c "import make_obliquebore as M; print(*M.ON)") || exit 1
np1="along_30 jump_30 still_30_4x2 still_60_4x2 still_60_2x4"
for c in $cases; do
    rm -rf result_$c
    run "$NP" p_$c.txt Screen_$c.log
done
python3 "$sdir/Check_obliquebore.py" on || exit 1

if [ "$NP" != 1 ]; then
    for c in $np1; do
        rm -rf result_${c}_np1
        sed -e "s/'result_$c'/'result_${c}_np1'/" p_$c.txt > p_wrk_np1.txt
        run 1 p_wrk_np1.txt Screen_${c}_np1.log
        d=$(differs result_$c result_${c}_np1)
        [ -z "$d" ] || { echo "  FAIL differs from the np=1 run: $d" >&2; exit 1; }
        rm -rf result_${c}_np1 Screen_${c}_np1.log
    done
    rm -f p_wrk_np1.txt
    echo "  ok   all output files of $np1 identical between np=$NP and np=1"
fi
rc=0
if [ -d result_serial ]; then
    for c in $cases; do
        d=$(differs result_$c result_serial/$c)
        [ -z "$d" ] || serial_mismatch "$d" || rc=1
    done
    [ $rc -ne 0 ] || echo "  ok   all output files of all configurations identical to the serial run (np=$NP)"
else
    echo "WARNING: result_serial not found (run ./Run.sh first); not compared with the serial run" >&2
fi
if [ $rc -eq 0 ]; then
    echo "=== obliquebore verification PASS (np=$NP) ==="
else
    echo "=== obliquebore verification FAIL (np=$NP) ===" >&2
fi
exit $rc
