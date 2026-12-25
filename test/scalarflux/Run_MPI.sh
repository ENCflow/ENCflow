#!/bin/bash
# scalarflux: MPI 実行(N ランク)+ 検定 + 保存と再開 + 出力と保存した状態のバイト一致の確認(developer.md §251)
#   ./Run_MPI.sh [N](既定 2)
# 逐次(Run.sh)と同じ構成を N ランクで回して同じ検定を行い、同じバイナリの np = 1 と、構成 cases_np1(cases.sh)の出力の
# ファイル(Log.txt・wq.csv・分布。結果のフォルダに写した設定ファイルを除く)と、保存した状態(*.dat)をバイト比較する。
# 帯の境は、雲・45° の溝・池の川を横切り、溝(trench0)と横の混合(mix)の水路では、流れに沿って走る。
# 逐次の結果(Run.sh が result_serial/・save_serial/ に残す)があれば、全構成をそれともバイト比較する(CI の MPI のジョブには無い)
# 計算は互いに独立なので、コアの数 ÷(ランク数 × スレッド数)本ずつ同時に回す
NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/serial_cmp.sh
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}   # 小さな格子なので 1 スレッドで十分
. ../Scripts/mpi_env.sh "$NP"

run1() {   # run1 <ランク数> <構成> <名前の末尾>: result_<構成><末尾>・save_<構成><末尾>・Screen_<構成><末尾>.log に書く
    rm -rf "result_$2$3" "save_$2$3"
    [ -z "$3" ] || sed -e "s/^  dir_result = 'result_$2'/  dir_result = 'result_$2$3'/; s/^  dir_save = 'save_$2'/  dir_save = 'save_$2$3'/" \
        "wrk_param_$2.txt" > "wrk_param_$2$3.txt"
    ENCFLOW_EXPECT_NP="$1" mpirun -np "$1" $MPIRUN_OPTS ./encflow_mpi "wrk_param_$2$3.txt" > "Screen_$2$3.log" 2>&1 < /dev/null \
        || { echo "ERROR: $2 (np=$1) run failed (see Screen_$2$3.log)" >&2; return 1; }
}
export -f run1
runall() {   # runall <ランク数> <名前の末尾> <構成…>
    local np=$1 tail=$2 n; shift 2
    n=$(($(OMP_NUM_THREADS= nproc) / (np * OMP_NUM_THREADS)))
    echo "$@" | tr ' ' '\n' | xargs -P "$((n > 1 ? n : 1))" -I{} bash -c "run1 $np {} '$tail'"
}
differs() {   # differs <結果か保存のフォルダ> <比べるフォルダ>: 違うファイルの名前(設定ファイルと日付の入る save_info.txt を除く)
    [ -d "$1" ] || return 0
    (cd "$1" && find . -type f ! -name 'wrk_*' ! -name 'save_info.txt' | sort) \
        | while read -r f; do cmp -s "$1/$f" "$2/$f" || echo "$1/$f"; done
}

python3 "$sdir/make_scalarflux.py" || exit 1
. "$sdir/cases.sh"
runall "$NP" "" $cases || exit 1
python3 "$sdir/Check_scalarflux.py" || exit 1

echo "restart"
ENCFLOW_EXPECT_NP="$NP" "$sdir/restart_check.sh" mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi || exit 1

if [ "$NP" != 1 ]; then
    runall 1 _np1 $cases_np1 || exit 1
    for c in $cases_np1; do
        d=$(differs "result_$c" "result_${c}_np1"; differs "save_$c" "save_${c}_np1")
        [ -z "$d" ] || { echo "  FAIL differs from the np=1 run: $d" >&2; exit 1; }
        rm -rf "result_${c}_np1" "save_${c}_np1" "Screen_${c}_np1.log" "wrk_param_${c}_np1.txt"
    done
    echo "  ok   all output files and saved states of $(echo $cases_np1 | wc -w) configurations identical between np=$NP and np=1"
fi
rc=0
if [ -d result_serial ]; then
    for c in $cases; do
        d=$(differs "result_$c" "result_serial/$c"; differs "save_$c" "save_serial/$c")
        [ -z "$d" ] || serial_mismatch "$d" || rc=1
    done
    [ $rc -ne 0 ] || echo "  ok   all output files and saved states of all configurations identical to the serial run (np=$NP)"
else
    echo "WARNING: result_serial not found (run ./Run.sh first); not compared with the serial run" >&2
fi
if [ $rc -eq 0 ]; then
    echo "=== scalarflux verification PASS (np=$NP) ==="
else
    echo "=== scalarflux verification FAIL (np=$NP) ===" >&2
fi
exit $rc
