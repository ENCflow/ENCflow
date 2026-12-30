#!/bin/bash
# saltwedge: MPI 実行(N ランク)+ 検定 + 出力のバイト一致の確認(developer.md §263)
#   ./Run_MPI.sh [N](既定 2)
# 逐次(Run.sh)と同じ構成を N ランクで回して同じ検定を行い、同じバイナリの np = 1 と、結果のファイル(分布・Log.txt・salt.csv。
# 写した設定ファイルを除く)と保存した状態(*.dat)をバイト比較する。川は南北に流れるので、帯の境は、くさびの進む向きを横切る。
# 格子は 24〜100 行。計算は互いに独立なので、コアの数 ÷ ランク数 本ずつ同時に回す
np=2
for a in "$@"; do np=$a; done
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" mpi || exit 1
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}   # 小さな格子なので 1 スレッドで十分
. "$sdir/../Scripts/mpi_env.sh" "$np"
python3 "$sdir/make_saltwedge.py" || exit 1

run1() {   # run1 <ランク数> <構成> <名前の末尾>: result_<構成><末尾>・Screen_<構成><末尾>.log に書く(保存先は save_rt<末尾>)
    local p="wrk_param_$2.txt"
    [ "$2" != lock ] || p=param_lock.txt
    rm -rf "result_$2$3"
    sed -e "s/^  dir_result = 'result_$2'/  dir_result = 'result_$2$3'/; s/^  dir_save = 'save_rt'/  dir_save = 'save_rt$3'/" "$p" > "wrk_run_$2$3.txt"
    ENCFLOW_EXPECT_NP="$1" mpirun -np "$1" $MPIRUN_OPTS ./encflow_mpi "wrk_run_$2$3.txt" > "Screen_$2$3.log" 2>&1 < /dev/null \
        || { echo "ERROR: $2 (np=$1) run failed (see Screen_$2$3.log)" >&2; return 1; }
}
export -f run1
runall() {   # runall <ランク数> <名前の末尾>
    local n=$(($(OMP_NUM_THREADS= nproc) / ($1 * OMP_NUM_THREADS)))
    rm -rf "save_rt$2"
    echo "sway q150 offshore diag full q200 old q250 rt1 expel wide lock" | tr ' ' '\n' \
        | xargs -P "$((n > 1 ? n : 1))" -I{} bash -c "run1 $1 {} '$2'" && run1 "$1" rt2 "$2"
}

echo "running 13 configurations with np=$np"
runall "$np" "" || exit 1
python3 "$sdir/Check_saltwedge.py" || exit 1

if [ "$np" != 1 ]; then
    runall 1 _np1 || exit 1
    n=0
    for c in sway q150 offshore diag full q200 old q250 rt1 expel wide lock rt2; do
        for f in "result_$c"_np1/*; do
            case $f in */wrk_*|*/param_*) continue ;; esac
            cmp -s "$f" "result_$c/${f##*/}" || { echo "ERROR: result_$c/${f##*/} differs between np=$np and np=1" >&2; exit 1; }
            n=$((n + 1))
        done
    done
    for f in save_rt_np1/*.dat; do
        cmp -s "$f" "save_rt/${f##*/}" || { echo "ERROR: save_rt/${f##*/} differs between np=$np and np=1" >&2; exit 1; }
        n=$((n + 1))
    done
    echo "  ok   all $n output files and saved states identical between np=$np and np=1"
    rm -rf result_*_np1 save_rt_np1 Screen_*_np1.log wrk_run_*_np1.txt
fi
rm -f wrk_run_*.txt
echo "=== saltwedge MPI verification PASS (np=$np) ==="
