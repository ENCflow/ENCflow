#!/bin/bash
# splashstrata: MPI 実行 + 回帰テスト + 解析検証(乾式斜面侵食の水平層理 spl_strata)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は ULP=0(CLAUDE.md 検証規律)。PASS ならそのあと
# Check_analytic.py が列ごとの侵食深を解析解と照合する
export ULP=0
export MPIRUN_OPTS="--bind-to none"
export SKIPCOLS=6
../Scripts/Run_case.sh mpi "$@" || exit $?
echo ""
python3 ./Check_analytic.py
