#!/bin/bash
# floors: MPI 実行 + 回帰テスト(階を並べた格子と階段の堰。developer.md §152)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は ULP=0(CLAUDE.md 検証規律)。階段のセルは 1 セルずつで、np = 4 では
# 階段 1・2 の行(j = 8)が帯の中にある。比べる列は Run.sh と同じ
sdir=$(dirname "$(readlink -f "$0")")
export FILES="Log.txt structures/culvert0001.csv structures/culvert0002.csv"
export ULP=0
export MPIRUN_OPTS="--bind-to none"
export SKIPCOLS=4
"$sdir/../Scripts/Run_case.sh" mpi "$@" || exit 1

echo "Check_floors: result"
python3 Check_floors.py result || exit 1

echo "=== floors verification PASS ==="
