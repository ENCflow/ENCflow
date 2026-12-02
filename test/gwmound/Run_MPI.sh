#!/bin/bash
# gwmound: MPI 実行 + 検定(長方形の浸透域の下の地下水の盛り上がり。developer.md §161)
#   ./Run_MPI.sh [ランク数]
# 逐次(Run.sh)と同じ構成を N ランクで回して同じ検定を行い、同じバイナリの np = 1 と分布出力(Hg)と
# Log.txt(Runge 列を除く)をバイト比較する。帯の境は浸透域と盛り上がりを横切る。格子は 120 行なので
# 2 行/ランクの制約から np <= 60
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" mpi || exit 1
export MPIRUN_OPTS=${MPIRUN_OPTS:-"--bind-to none"}
python3 "$sdir/make_input.py" || exit 1

np=2
for a in "$@"; do np=$a; done

run() {   # run <ランク数> <param> <ログ>
    ENCFLOW_EXPECT_NP="$1" mpirun -np "$1" $MPIRUN_OPTS ./encflow_mpi "$2" > "$3" 2>&1 \
        || { echo "ERROR: $2 (np=$1) run failed" >&2; exit 1; }
}

rm -rf result_mound
run "$np" param_mound.txt Screen_mound.log
python3 Check_gwmound.py result_mound || exit 1
if [ "$np" != 1 ]; then
    tmp=$(mktemp)
    sed -e "s/dir_result = '[^']*'/dir_result = 'result_mound_np1'/" param_mound.txt > "$tmp"
    rm -rf result_mound_np1
    run 1 "$tmp" Screen_np1.log
    rm -f "$tmp"
    for f in result_mound/Hg*.bil; do
        cmp -s "$f" "result_mound_np1/${f##*/}" || { echo "ERROR: $f differs between np=$np and np=1" >&2; exit 1; }
    done
    cmp -s <(awk '{$6 = ""; print}' result_mound/Log.txt) <(awk '{$6 = ""; print}' result_mound_np1/Log.txt) \
        || { echo "ERROR: result_mound/Log.txt differs between np=$np and np=1" >&2; exit 1; }
    echo "  ok   result_mound/Hg*.bil and Log.txt identical between np=$np and np=1"
    rm -rf result_mound_np1
fi

echo "=== gwmound MPI verification PASS (np=$np) ==="
