#!/bin/bash
# crossing: 川の立体交差をカルバートでつなぐ表し方の検定(逐次実行。developer.md §161)
#   ./Run.sh
# make_crossing.py が 4 ケース(地形で仕切る dem、河道の堤防で仕切る bank、比べの悪い例の touch・nowall)の
# 入力と設定を書き、全ケースを実行して Check_crossing.py が判定する。reference は持たない。画面出力は Screen.log
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_crossing.py" || exit 1
cases=$(python3 "$sdir/make_crossing.py" list)

: > Screen.log
for c in $cases; do
    echo "--- $c"
    rm -rf "result_$c"
    if ! ./encflow p_$c.txt >> Screen.log 2>&1; then
        echo "FAIL: the run of $c terminated abnormally (see Screen.log)" >&2
        exit 1
    fi
done
echo ""

rc=0
python3 "$sdir/Check_crossing.py" || rc=1
if [ $rc -eq 0 ]; then
    echo "=== crossing verification PASS ==="
else
    echo "=== crossing verification FAIL ===" >&2
fi
exit $rc
