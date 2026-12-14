#!/bin/bash
# tracer: MPI 実行 + 回帰テスト(構成 A dx=10・dt=1)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は ULP=0(CLAUDE.md 検証規律)
export FILES="Log.txt wq.csv"
export MPIRUN_OPTS="--bind-to none"
exec ../Scripts/Run_case.sh mpi "$@"
