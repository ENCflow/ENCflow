#!/bin/bash
# gwwall: MPI 実行 + 検定(薄い止水壁。developer.md §235)
#   ./Run_MPI.sh [ランク数]
# 逐次(Run.sh)と同じ構成を N ランクで回して同じ検定を行い、同じバイナリの np = 1 と分布出力(Hg・Hgs)と
# Log.txt をバイト比較する。帯の境は、壁を横切る流れ・45° の階段の壁・流れに平行な壁を横切る。
# 格子は 13〜50 行なので 2 行/ランクの制約から np <= 6
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" mpi || exit 1
python3 "$sdir/make_input.py" || exit 1

np=2
for a in "$@"; do np=$a; done
. "$sdir/../Scripts/mpi_env.sh" "$np"

run() {   # run <ランク数> <param> <ログ>
    ENCFLOW_EXPECT_NP="$1" mpirun -np "$1" $MPIRUN_OPTS ./encflow_mpi "$2" > "$3" 2>&1 \
        || { echo "ERROR: $2 (np=$1) run failed" >&2; exit 1; }
}
same_as_np1() {   # same_as_np1 <param> <dir_result>: np = 1 で回し直して出力をバイト比較する
    local tmp f
    tmp=$(mktemp)
    sed -e "s/dir_result = '[^']*'/dir_result = '$2_np1'/" "$1" > "$tmp"
    rm -rf "$2_np1"
    run 1 "$tmp" Screen_np1.log
    rm -f "$tmp"
    for f in "$2"/Hg*.bil; do
        cmp -s "$f" "$2_np1/${f##*/}" || { echo "ERROR: $f differs between np=$np and np=1" >&2; exit 1; }
    done
    cmp -s "$2/Log.txt" "$2_np1/Log.txt" \
        || { echo "ERROR: $2/Log.txt differs between np=$np and np=1" >&2; exit 1; }
    echo "  ok   $2/Hg*.bil and Log.txt identical between np=$np and np=1"
    rm -rf "$2_np1"
}

tags="tide steady bed plan none fill0 fill salt barrier"
for tag in $tags off; do rm -rf result_$tag; done
for tag in $tags; do
    run "$np" param_$tag.txt Screen_$tag.log
done
sed -e "s/f_gwwall = 1/f_gwwall = 0/" -e "s/'result_none'/'result_off'/" param_none.txt > wrk_param_off.txt
run "$np" wrk_param_off.txt Screen_off.log
for tag in tide steady bed plan none fill salt barrier; do
    python3 Check_gwwall.py $tag result_$tag || exit 1
done
if [ "$np" != 1 ]; then
    for tag in $tags; do
        same_as_np1 param_$tag.txt result_$tag
    done
fi

echo "=== gwwall MPI verification PASS (np=$np) ==="
