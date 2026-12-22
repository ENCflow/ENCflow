#!/bin/bash
# recordxy: 逐次実行 + 検定(計測の CSV の見出しの座標。developer.md §163)
#   ./Run.sh
# 同じプローブ・測線をセル番号と実座標で指定した計算を、ローカル座標・地理参照(bil + hdr)・経緯度(bil + hdr。
# 度)の格子で回す(6 本。各 1 秒未満)。reference は持たない(合否は Check_recordxy.py の検定)。
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" serial || exit 1
python3 "$sdir/make_input.py" || exit 1

for c in local_cell local_xy geo_cell geo_xy ll_cell ll_xy; do
    rm -rf "result_$c"
    ./encflow "param_$c.txt" > "Screen_$c.log" 2>&1 || { echo "ERROR: param_$c.txt run failed" >&2; exit 1; }
done
python3 Check_recordxy.py local result_local_cell result_local_xy || exit 1
python3 Check_recordxy.py geo result_geo_cell result_geo_xy || exit 1
python3 Check_recordxy.py ll result_ll_cell result_ll_xy || exit 1

echo "=== recordxy verification PASS ==="
