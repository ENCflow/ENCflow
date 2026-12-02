#!/bin/bash
# gwbank: 逐次実行 + 検定(洪水による河岸貯留を解析解と比べる。developer.md §157)
#   ./Run.sh
# reference は持たない(合否は Check_gwbank.py の検定)。
#   構成 open(param_open.txt → result_open): 河床の抵抗なし(Cooper & Rorabaugh 1963)
#   構成 leak(param_leak.txt → result_leak): 半透水性の河岸(Hall & Moench 1972。河床交換能の漏水係数形 f_gwbed = 2)
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" serial || exit 1
python3 "$sdir/make_input.py" || exit 1

rm -rf result_open result_leak
for tag in open leak; do
    ./encflow param_$tag.txt > Screen_$tag.log 2>&1 || { echo "ERROR: param_$tag.txt run failed" >&2; exit 1; }
done

for tag in open leak; do
    python3 Check_gwbank.py $tag result_$tag || exit 1
done

echo "=== gwbank verification PASS ==="
