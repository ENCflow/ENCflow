#!/bin/bash
# coastal_drain: 逐次実行 + 回帰テスト(海抜下ポルダーの排水。§46.5 (7)(8))+ 開始時の停止
#   ./Run.sh [-u]
# reference との比較(判定 1)の後、Check_coastal_drain.py が管路の解析の平衡を判定し(判定 2)、吐口を海域セルに
# 置いた設定(param_stop_sea.txt)が開始時に止まることを確かめる(判定 3。developer.md §192)
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Run_case.sh" serial "$@" || exit 1
python3 "$sdir/Check_coastal_drain.py" param.txt || exit 1
echo ""
if ./encflow param_stop_sea.txt > Screen_stop_sea.log 2>&1; then
    echo "FAIL: param_stop_sea ran to the end; it must stop at start-up" >&2
    exit 1
elif grep -qF "ERROR: gwflow_conduit: outfall on a sea cell" Screen_stop_sea.log; then
    echo "PASS: param_stop_sea stops at start-up (gwflow_conduit: outfall on a sea cell)"
else
    echo "FAIL: param_stop_sea stopped without the expected message (see Screen_stop_sea.log)" >&2
    exit 1
fi
