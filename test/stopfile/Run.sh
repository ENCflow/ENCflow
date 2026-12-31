#!/bin/bash
# stopfile: 逐次実行 + 検定(合図のファイル stop.txt で計算を切り上げること。developer.md §279)
#   ./Run.sh
# 計算を回すのも合否を決めるのも Check_stopfile.py(10 本。全部で 10〜20 秒)。reference は持たない
cd "$(dirname "$(readlink -f "$0")")" || exit 1
../Scripts/Check_mode.sh serial || exit 1
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}   # 小さな格子なので 1 スレッドで十分
python3 Check_stopfile.py ./encflow || exit 1

echo "=== stopfile verification PASS ==="
