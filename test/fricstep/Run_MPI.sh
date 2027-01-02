#!/bin/bash
# fricstep: MPI 実行(N ランク)+ 検定 + 1 ランクとのバイト比較(developer.md §283)
#   ./Run_MPI.sh [N](既定 2)
# 検定は Run.sh と同じ。帯の境が斜面を横切る 4 つの構成は、N ランクと 1 ランク(同じ実行ファイル)をバイト比較する。
# 雨の斜面と段の斜面は 8 行なので、2 行/ランクの制約から N <= 4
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
# 時系列の 0 の符号をそろえる(プローブの値は rank 0 への総和で集めるので、2 ランク以上では -0.00000 が 0.00000 になる)
nozero() { sed 's/-\(0\.0*,\)/ \1/g; s/-\(0\.0*\)$/ \1/' "$1"; }
for c in $(python3 "$sdir/make_init.py" list); do
    rm -rf "result_$c"
    run "$NP" "p_$c.txt"
done
python3 "$sdir/Check_fricstep.py" || exit 1

if [ "$NP" != 1 ]; then
    for c in st_22_u th_22_60 rn_b_60 tr_30; do
        rm -rf result_np1
        sed -e "s/result_$c/result_np1/" p_$c.txt > p_np1.txt
        run 1 p_np1.txt
        for f in H9998.bil u9998.bil v9998.bil H9999.bil; do
            cmp -s "result_$c/$f" "result_np1/$f" \
                || { echo "FAIL: $c: $f differs between np=$NP and np=1" >&2; exit 1; }
        done
        cmp -s <(nozero "result_$c/probes/probe0001.csv") <(nozero result_np1/probes/probe0001.csv) \
            || { echo "FAIL: $c: probes/probe0001.csv differs between np=$NP and np=1" >&2; exit 1; }
        echo "ok   $c identical between np=$NP and np=1"
    done
    rm -rf result_np1
fi
