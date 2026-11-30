#!/bin/bash
# freshlens: MPI 実行 + 検定(淡水レンズ。developer.md §149)
#   ./Run_MPI.sh [ランク数]
# 逐次(Run.sh)と同じ構成を N ランクで回して同じ検定と再開の往復を確かめ、構成 2・3 は同じ
# バイナリの np = 1 と分布出力(Hg・Hgs・H)と Log.txt(Runge 列を除く)をバイト比較する。
# 構成 1・1b(円の島、600 時間)は np = 1 との比較を省く(時間がかかるため。検定は N ランクの結果で行う)。
# 格子は 15〜27 行なので 2 行/ランクの制約から np <= 7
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
same_as_np1() {   # same_as_np1 <param> <dir_result>: np = 1 で回し直して出力をバイト比較する
    local tmp f
    tmp=$(mktemp)
    sed -e "s/dir_result = '[^']*'/dir_result = '$2_np1'/" "$1" > "$tmp"
    rm -rf "$2_np1"
    run 1 "$tmp" Screen_np1.log
    rm -f "$tmp"
    for f in "$2"/Hg*.bil "$2"/H0*.bil; do
        cmp -s "$f" "$2_np1/${f##*/}" || { echo "ERROR: $f differs between np=$np and np=1" >&2; exit 1; }
    done
    cmp -s <(awk '{$6 = ""; print}' "$2/Log.txt") <(awk '{$6 = ""; print}' "$2_np1/Log.txt") \
        || { echo "ERROR: $2/Log.txt differs between np=$np and np=1" >&2; exit 1; }
    echo "  ok   $2/Hg*.bil, H*.bil and Log.txt identical between np=$np and np=1"
    rm -rf "$2_np1"
}

rm -rf result_circle result_circle2 result_ellipse result_rt_full result_rt1 result_rt2 save_rt
for tag in circle circle2 ellipse rt_full rt1 rt2; do
    run "$np" param_$tag.txt Screen_$tag.log
done
python3 Check_freshlens.py circle result_circle || exit 1
python3 Check_freshlens.py circle2 result_circle2 || exit 1
python3 Check_freshlens.py ellipse result_ellipse || exit 1
python3 Check_freshlens.py order || exit 1
for v in Hg Hgs H; do
    cmp -s result_rt_full/${v}0002.bil result_rt2/${v}0002.bil \
        || { echo "FAIL: restart round trip: ${v}0002.bil differs from the continuous run (np=$np)" >&2; exit 1; }
done
echo "restart round trip (np=$np): Hg, Hgs, H after 12 h identical to the continuous run  PASS"
if [ "$np" != 1 ]; then
    same_as_np1 param_ellipse.txt result_ellipse
    same_as_np1 param_rt_full.txt result_rt_full
fi

echo "=== freshlens MPI verification PASS (np=$np) ==="
