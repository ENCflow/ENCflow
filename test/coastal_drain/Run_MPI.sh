#!/bin/bash
# coastal_drain: MPI 実行 + 回帰テスト(海抜下ポルダーの排水)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は ULP=0(CLAUDE.md 検証規律)。管路の平衡は Run.sh と同じく
# Check_coastal_drain.py が判定する(判定 2)
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Run_case.sh" mpi "$@" || exit 1
python3 "$sdir/Check_coastal_drain.py" param.txt || exit 1
