#!/bin/bash
# culvert: MPI 実行 + 回帰テスト(カルバート流量則の 3 レジーム通過)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は ULP=0(CLAUDE.md 検証規律)。その後 Check_culvert.py が判定 2〜5 を見る
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Run_case.sh" mpi "$@" || exit 1
python3 "$sdir/Check_culvert.py" param.txt || exit 1
