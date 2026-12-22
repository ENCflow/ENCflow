#!/bin/bash
# petmelt: 逐次実行 + 解析検定(可能蒸発散の式 f_evmodel = 2・3・4 と度日法の融雪。developer.md §27・§29・§31)
#   ./Run.sh
# 合否は Check_petmelt.py(構成は README.md)。reference 比較なし。
# 各構成の Log.txt と evap.csv は result_serial/ に複製する(Run_MPI.sh の比較用)
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

tags="hamon thorn thorn_hot monthly melt"
for tag in $tags; do
    rm -rf result_$tag
    ./encflow param_$tag.txt > Screen_$tag.log 2>&1 \
        || { echo "ERROR: param_$tag run failed (see Screen_$tag.log)" >&2; exit 1; }
done
python3 "$sdir/Check_petmelt.py" $tags || exit 1

rm -rf result_serial && mkdir result_serial
for tag in $tags; do cp result_$tag/Log.txt result_serial/Log_$tag.txt; done
for tag in hamon thorn thorn_hot monthly; do cp result_$tag/evap.csv result_serial/evap_$tag.csv; done
echo "=== petmelt verification PASS ==="
