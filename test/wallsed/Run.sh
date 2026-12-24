#!/bin/bash
# wallsed: 堤防の仮想壁面(河道の堤防・海岸堤防)を掃流砂の仲間が通らないことの検定(逐次実行。developer.md §207)
#   ./Run.sh
# make_wallsed.py が 18 構成(土砂の過程 6 通り × 壁なし・河道の堤防・海岸堤防)の入力を作り、全構成を回して
# Check_wallsed.py が判定する(構成は互いに独立なので、コアの数だけ 1 スレッドで同時に回す)。reference は持たない
# 実行後の save_*/ は save_*_serial/ にも複製する(Run_MPI.sh のバイト比較用)

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_wallsed.py" || exit 1
cases=$(python3 "$sdir/make_wallsed.py" list)

run1() {   # run1 <構成>
    rm -rf "result_$1" "save_$1"
    ./encflow "wrk_$1.txt" > "Screen_$1.log" 2>&1 || { echo "ERROR: the run of $1 failed (see Screen_$1.log)" >&2; return 1; }
}
export -f run1
echo "running $(echo $cases | wc -w) configurations"
echo $cases | tr ' ' '\n' | OMP_NUM_THREADS=1 xargs -P "$(nproc)" -I{} bash -c 'run1 {}' || exit 1

rc=0
python3 "$sdir/Check_wallsed.py" || rc=1
for c in $cases; do
    rm -rf "save_${c}_serial" && cp -r "save_$c" "save_${c}_serial"
done

if [ $rc -eq 0 ]; then
    echo "=== wallsed verification PASS ==="
else
    echo "=== wallsed verification FAIL ===" >&2
fi
exit $rc
