#!/bin/sh
# examples/detention_infiltration: ケースを runs/ で計算する(make run が呼ぶ)
#   ./run_cases.sh [並列数]
# 1. runs/cases_first.txt(開発前・開発後の 15 ケース)を計算する
# 2. その結果(d_design_pre・d_design_prefarm・d_design_dev)から、make_inputs.py size が調整池の大きさと浸透施設の
#    浸透能を決めて runs/cases_sized.txt の設定を書く
# 3. runs/cases_sized.txt(調整池・浸透施設・出口の調節池の 14 ケース)を計算する
# 1 ケース 1 スレッドで、並列数(既定 4)のケースを同時に計算する。計算済み(終了時刻の分布 H がある)ケースは飛ばす
set -e
np=${1:-4}
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/runs"
[ -f cases_first.txt ] || { echo "runs/cases_first.txt is missing (run make first)"; exit 1; }

run_list() {
    todo=""
    for c in $(cat "$1"); do
        hours=$(sed -n "s/^ *tt_c = '\([0-9]*\)h'.*/\1/p" param_$c.txt)
        last=$(printf 'H%04d.bil' $((hours * 2)))
        [ -f result_$c/$last ] || todo="$todo $c"
    done
    if [ -n "$todo" ]; then
        echo $todo | tr ' ' '\n' | OMP_NUM_THREADS=1 xargs -P $np -I{} sh -c \
            './encflow param_{}.txt > Screen_{}.log 2>&1 || { echo "FAIL: {}(runs/Screen_{}.log)"; exit 255; }'
    fi
}

run_list cases_first.txt
(cd "$here" && python3 make_inputs.py size)
run_list cases_sized.txt
echo "$(cat cases_first.txt cases_sized.txt | wc -l) cases computed"
