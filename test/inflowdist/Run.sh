#!/bin/bash
# inflowdist: 区間流入の配分(inflow_dist = 1・2)の検定(逐次実行。developer.md §283)
#   ./Run.sh
# make_init.py が 21 の設定(横揺れ 6、配分の割合 10、複断面の川 5)を作り、全部を計算して Check_inflowdist.py が、
# 揺れの大きさ・重みの式・川の横断面の水位と比べる。reference は持たない。画面出力は Screen.log にまとめる
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_init.py" || exit 1

: > Screen.log
for c in $(python3 "$sdir/make_init.py" list); do
    rm -rf "result_$c"
    if ! ./encflow "p_$c.txt" >> Screen.log 2>&1; then
        echo "FAIL: the run of p_$c.txt terminated abnormally (see Screen.log)" >&2
        exit 1
    fi
done
python3 "$sdir/Check_inflowdist.py"
