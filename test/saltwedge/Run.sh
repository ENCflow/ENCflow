#!/bin/bash
# saltwedge: 川の流れと釣り合って止まった塩水くさびと、止まった水の中を進む塩水の検定(逐次実行。developer.md §266)
#   ./Run.sh
# make_saltwedge.py が param_river.txt から作る 12 構成と、param_lock.txt(ロック交換)を回し(互いに独立なので、コアの数だけ
# 1 スレッドで同時に)、Check_saltwedge.py が理論と比べる。構成 rt2 は、rt1 が 5 時間で保存した状態から再開する。
# reference は持たない
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" serial || exit 1
python3 "$sdir/make_saltwedge.py" || exit 1

run1() {   # run1 <構成>
    local p="wrk_param_$1.txt"
    [ "$1" != lock ] || p=param_lock.txt
    rm -rf "result_$1"
    ./encflow "$p" > "Screen_$1.log" 2>&1 || { echo "ERROR: $1 run failed (see Screen_$1.log)" >&2; return 1; }
}
export -f run1
rm -rf save_rt
echo "running 13 configurations"
echo "sway q150 offshore diag full q200 old q250 rt1 expel wide lock" | tr ' ' '\n' \
    | OMP_NUM_THREADS=1 xargs -P "$(nproc)" -I{} bash -c 'run1 {}' || exit 1
OMP_NUM_THREADS=1 run1 rt2 || exit 1

python3 "$sdir/Check_saltwedge.py" || exit 1
echo "=== saltwedge verification PASS ==="
