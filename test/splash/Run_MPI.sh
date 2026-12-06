#!/bin/bash
# splash: MPI 実行 + 回帰テスト + 侵食深の検定(乾式斜面侵食 f_splash)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は ULP=0(CLAUDE.md 検証規律)。PASS ならそのあと
# Check_splash.py が全セルの侵食深を 1 次元の再計算と印字の桁で照合する
export ULP=0
export MPIRUN_OPTS="--bind-to none"
export SKIPCOLS=6
../Scripts/Run_case.sh mpi "$@" || exit $?
echo ""
python3 ./Check_splash.py
