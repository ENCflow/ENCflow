#!/bin/bash
# inflowdist: MPI 実行(N ランク)+ 検定 + 1 ランクとのバイト比較(developer.md §283)
#   ./Run_MPI.sh [N](既定 2)
# 検定は Run.sh と同じ。流入の区間は南北に並ぶので、帯の境が区間をまたぐ。3 つの構成は、N ランクと 1 ランク(同じ実行
# ファイル)をバイト比較する。幅 4 セルの川は、計算する行が 8 行なので、2 行/ランクの制約から N <= 4。幅 2 セルの川(6 行)は、
# 3 ランクまでで回す
NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/mpi_env.sh "$NP"

python3 "$sdir/make_init.py" || exit 1

: > Screen.log
run() {   # run <ランク数> <設定>
    if ! ENCFLOW_EXPECT_NP="$1" mpirun -np "$1" $MPIRUN_OPTS ./encflow_mpi "$2" >> Screen.log 2>&1; then
        echo "FAIL: the run of $2 (np=$1) terminated abnormally (see Screen.log)" >&2
        exit 1
    fi
}
for c in $(python3 "$sdir/make_init.py" list); do
    rm -rf "result_$c"
    n=$NP
    case "$c" in sw_s_*) [ "$n" -gt 3 ] && n=3 ;; esac
    run "$n" "p_$c.txt"
done
python3 "$sdir/Check_inflowdist.py" || exit 1

if [ "$NP" != 1 ]; then
    for c in sw_4_2 sh_a_2 cs_s_2; do
        rm -rf result_np1
        sed -e "s/result_$c/result_np1/" "p_$c.txt" > p_np1.txt
        run 1 p_np1.txt
        for f in H9998.bil u9998.bil v9998.bil H9999.bil; do
            cmp -s "result_$c/$f" "result_np1/$f" \
                || { echo "FAIL: $c: $f differs between np=$NP and np=1" >&2; exit 1; }
        done
        echo "ok   $c identical between np=$NP and np=1"
    done
    rm -rf result_np1
fi
