#!/bin/bash
# wfreflect: MPI 実行 + 回帰テスト + 検定(沿岸の波浪場の反射の辺 wf_bc_side = 3。developer.md §90.27)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は Log.txt・wavefield.csv・Wh0001.txt を ULP=0(CLAUDE.md 検証規律。北の辺は
# 先頭のランク、南の辺は最後のランクにあり、東の壁の像は帯の上下のハロの行を読む)。ほかの構成も
# 同じ並列数で計算して Check_wfreflect.py で検定し、再開の往復(rt1 → rt2)は同じ並列数の通し計算と
# バイト比較する。行は 20(水槽)・24(半分の領域)なので 2 行/ランクの制約から np <= 10
sdir=$(dirname "$(readlink -f "$0")")
export FILES=${FILES:-"Log.txt wavefield.csv Wh0001.txt"}
"$sdir/../Scripts/Run_case.sh" mpi "$@" || exit 1

python3 Check_wfreflect.py basin result || exit 1

np=2
for a in "$@"; do case $a in -u) ;; *) np=$a ;; esac; done
. "$sdir/../Scripts/mpi_env.sh" "$np"

run() {   # run <ランク数> <param> <ログ>
    mpirun -np "$1" $MPIRUN_OPTS ./encflow_mpi "$2" > "$3" 2>&1 \
        || { echo "ERROR: $2 (np=$1) run failed" >&2; exit 1; }
}

for tag in chan chanr chancur wall wallw full half halfn fullf halff halffn fullz halfz; do
    rm -rf result_$tag
    run "$np" param_$tag.txt Screen_$tag.log
done
rm -rf result_unst result_rt1 result_rt2 save_all save_rt
for tag in unst rt1 rt2; do
    run "$np" param_$tag.txt Screen_$tag.log
done

python3 Check_wfreflect.py chan result_chan || exit 1
python3 Check_wfreflect.py chanr result_chanr result_chan || exit 1
python3 Check_wfreflect.py cur result_chan result_chancur || exit 1
python3 Check_wfreflect.py wall result_wall || exit 1
python3 Check_wfreflect.py wallw result_wallw || exit 1
python3 Check_wfreflect.py sym result_full result_half result_halfn || exit 1
python3 Check_wfreflect.py coupled result_fullf result_halff result_halffn || exit 1
python3 Check_wfreflect.py frozen result_fullz result_halfz || exit 1
python3 Check_wfreflect.py rt result_unst result_rt2 || exit 1

for f in save_all/state.dat:save_rt/state.dat save_all/wavefield.dat:save_rt/wavefield.dat \
         result_unst/Wh9998.bil:result_rt2/Wh9998.bil; do
    a=${f%%:*}; b=${f##*:}
    cmp -s "$a" "$b" || { echo "ERROR: restart continuation (np=$np) differs from the straight run: $b" >&2; exit 1; }
    echo "  ok   restart continuation (np=$np) matches the straight run: $b"
done

echo "=== wfreflect verification PASS ==="
