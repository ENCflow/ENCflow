#!/bin/bash
# culvert: MPI 実行 + 回帰テスト(カルバート流量則の 3 レジーム通過)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は ULP=0(CLAUDE.md 検証規律)
export MPIRUN_OPTS="--bind-to none"
exec ../Scripts/Run_case.sh mpi "$@"
