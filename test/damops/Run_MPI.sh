#!/bin/bash
# damops: MPI 実行 + 回帰テスト(ダムの運転則。developer.md §132)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は ULP=0(CLAUDE.md 検証規律)
sdir=$(dirname "$(readlink -f "$0")")
export FILES="Log.txt dams/dam0001.csv dams/dam0002.csv dams/dam0003.csv dams/dam0004.csv dams/dam0005.csv dams/dam0006.csv dams/dam0007.csv"
export MPIRUN_OPTS="--bind-to none"
"$sdir/../Scripts/Run_case.sh" mpi "$@" || exit 1

echo "Check_damops rules: result"
python3 Check_damops.py rules result || exit 1

echo "=== damops verification PASS ==="
