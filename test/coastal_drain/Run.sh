#!/bin/bash
# coastal_drain: 逐次実行 + 回帰テスト(海抜下ポルダーの排水。§46.5 (7)(8))
#   ./Run.sh [-u]
# reference との比較(判定 1)の後、Check_coastal_drain.py が管路の解析の平衡を判定する(判定 2)
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Run_case.sh" serial "$@" || exit 1
python3 "$sdir/Check_coastal_drain.py" param.txt || exit 1
