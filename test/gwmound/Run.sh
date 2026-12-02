#!/bin/bash
# gwmound: 逐次実行 + 検定(長方形の浸透域の下の地下水の盛り上がりを Hantush (1967) の解と比べる。developer.md §162)
#   ./Run.sh
# reference は持たない(合否は Check_gwmound.py の検定)。
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" serial || exit 1
python3 "$sdir/make_input.py" || exit 1

rm -rf result_mound
./encflow param_mound.txt > Screen_mound.log 2>&1 || { echo "ERROR: param_mound.txt run failed" >&2; exit 1; }
python3 Check_gwmound.py result_mound || exit 1

echo "=== gwmound verification PASS ==="
