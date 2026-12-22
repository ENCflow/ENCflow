#!/bin/bash
# culvert: 逐次実行 + 回帰テスト(カルバート流量則の 3 レジーム通過)
#   ./Run.sh [-u]
# reference との比較(判定 1)の後、Check_culvert.py が流量則・体積の収支・単調性を判定する(判定 2〜5)
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Run_case.sh" serial "$@" || exit 1
python3 "$sdir/Check_culvert.py" param.txt || exit 1
