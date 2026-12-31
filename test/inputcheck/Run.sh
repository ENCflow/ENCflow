#!/bin/bash
# inputcheck: 逐次実行 + 検定(設定ファイルの最後の改行と書き間違い・テキストの表の検査・いまいる場所の表示。
# developer.md §274・§276)
#   ./Run.sh
# 計算を回すのも合否を決めるのも Check_inputcheck.py(61 本。どれも 1 秒未満)。reference は持たない
cd "$(dirname "$(readlink -f "$0")")" || exit 1
../Scripts/Check_mode.sh serial || exit 1
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}   # 小さな格子なので 1 スレッドで十分
python3 make_input.py || exit 1
python3 Check_inputcheck.py ./encflow || exit 1

echo "=== inputcheck verification PASS ==="
