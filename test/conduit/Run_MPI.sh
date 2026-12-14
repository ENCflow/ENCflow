#!/bin/bash
# conduit: MPI 実行 + 回帰テスト + 解析検定(模式実験 A)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は ULP=0(CLAUDE.md 検証規律)。そのあと Check_conduit.py A
export MPIRUN_OPTS="--bind-to none"
../Scripts/Run_case.sh mpi "$@" || exit 1
echo ""
python3 ./Check_conduit.py A result || exit 1
