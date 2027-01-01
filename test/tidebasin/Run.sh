#!/bin/bash
# tidebasin: 海のセル・水位規定セルに面した小さな海盆の潮汐(逐次実行。developer.md §284)
#   ./Run.sh
# 水位を与える列の種類(海のセル sea・水位規定セル stage)と、南北の辺(側方 Neumann _n・周期境界 _p)の 4 構成を計算して、
# Check_tidebasin.py が、岸に沿う流れの大きさ・行の間の流量の差・理論の流量との差で判定する。reference は持たない。
# 結果は result_serial/ にも複製する(Run_MPI.sh のバイト比較用)
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}   # 小さな格子なので 1 スレッドで十分

python3 "$sdir/make_tidebasin.py" || exit 1
cases="sea_n stage_n sea_p stage_p"
for c in $cases; do
    rm -rf result_$c
    ./encflow param_$c.txt > Screen_$c.log 2>&1 \
        || { echo "ERROR: param_$c.txt run failed (see Screen_$c.log)" >&2; exit 1; }
done
rm -rf result_serial && mkdir result_serial
for c in $cases; do cp -r result_$c result_serial/$c; done
python3 "$sdir/Check_tidebasin.py" || { echo "=== tidebasin verification FAIL ===" >&2; exit 1; }
echo "=== tidebasin verification PASS ==="
