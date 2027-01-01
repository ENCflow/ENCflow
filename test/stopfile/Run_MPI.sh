#!/bin/bash
# stopfile: MPI 実行 + 検定(合図のファイル stop.txt で計算を切り上げること。developer.md §279)
#   ./Run_MPI.sh [ランク数]
# 逐次(Run.sh)と同じ計算を N ランク(既定 2)で回して、同じ検定を行う(合図を見るのは rank 0 だけなので、全ランクが
# そろって終わることを見る)。格子は 16 行なので、2 行/ランクの制約から np <= 8
cd "$(dirname "$(readlink -f "$0")")" || exit 1
../Scripts/Check_mode.sh mpi || exit 1

np=2
for a in "$@"; do np=$a; done
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}   # 小さな格子なので 1 スレッドで十分
. ../Scripts/mpi_env.sh "$np"
ENCFLOW_EXPECT_NP="$np" python3 Check_stopfile.py mpirun -np "$np" $MPIRUN_OPTS ./encflow_mpi || exit 1

echo "=== stopfile MPI verification PASS (np=$np) ==="
