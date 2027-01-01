#!/bin/bash
# nhbottom: MPI 実行 + 回帰テスト(uplift_mpi ドライバ)と、再開の検定(restart_check.sh)
#   ./Run_MPI.sh [ランク数] [-u]
export EXE=uplift
make -s MODE=mpi uplift_mpi || exit 1
../Scripts/Run_case.sh mpi "$@" || exit 1

np=${NP:-2}
for a in "$@"; do case $a in ''|*[!0-9]*) ;; *) np=$a ;; esac; done
. ../Scripts/mpi_env.sh "$np"
export ENCFLOW_EXPECT_NP="$np"
./restart_check.sh mpirun -np "$np" $MPIRUN_OPTS ./encflow_mpi || exit 1
echo "=== nhbottom regression test and restart check PASS ==="
