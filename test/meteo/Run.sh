#!/bin/bash
# meteo: 逐次実行 + 解析検定(気温の入力と補正・可能蒸発散・雨と雪の分離・融雪。developer.md §197)
#   ./Run.sh
# 合否は Check_meteo.py(構成は README.md)。reference 比較なし。
# 各構成の結果は result_serial/ に複製する(Run_MPI.sh の比較用)
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" serial || exit 1

tags="e2 e3 e4 sm sl"
for tag in $tags; do
    rm -rf result_$tag
    ./encflow param_$tag.txt > Screen_$tag.log 2>&1 \
        || { echo "ERROR: param_$tag run failed (see Screen_$tag.log)" >&2; exit 1; }
done
python3 "$sdir/Check_meteo.py" $tags || exit 1

rm -rf result_serial && mkdir result_serial
for tag in $tags; do cp -r result_$tag result_serial/$tag; done
echo "=== meteo verification PASS ==="
