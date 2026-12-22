#!/bin/bash
# sewer_wq: MPI 実行 + 回帰テスト(下水噴出の衛生リスク)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は ULP=0(CLAUDE.md 検証規律。Run.sh の注)。保存則は
# Run.sh と同じく Check_sewer_wq.py が判定する
export FILES="Log.txt wq.csv"
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Run_case.sh" mpi "$@" || exit 1
python3 Check_sewer_wq.py result || exit 1
