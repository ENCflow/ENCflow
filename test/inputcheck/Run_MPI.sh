#!/bin/bash
# inputcheck: MPI 実行 + 検定(設定ファイルの最後の改行と書き間違い・テキストの表の検査・いまいる場所の表示。
# developer.md §274・§276)
#   ./Run_MPI.sh [ランク数]
# 逐次(Run.sh)と同じ計算を N ランク(既定 2)で回して、同じ検定を行う(降水の分布の表は、各ランクが自分の
# 帯の分を読む)。設定ファイルの書き間違いの 25 本は、どのランクも同じように読むので、4 本だけを回す。格子は 8 行なので、2 行/ランクの制約から np <= 4
cd "$(dirname "$(readlink -f "$0")")" || exit 1
../Scripts/Check_mode.sh mpi || exit 1
python3 make_input.py || exit 1

np=2
for a in "$@"; do np=$a; done
. ../Scripts/mpi_env.sh "$np"
ENCFLOW_EXPECT_NP="$np" python3 Check_inputcheck.py mpirun -np "$np" $MPIRUN_OPTS ./encflow_mpi || exit 1

echo "=== inputcheck MPI verification PASS (np=$np) ==="
