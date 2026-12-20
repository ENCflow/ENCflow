#!/bin/bash
# recordxy: MPI 実行 + 検定(計測の CSV の見出しの座標。developer.md §163)
#   ./Run_MPI.sh [ランク数]
# 逐次(Run.sh)と同じ 6 本を N ランクで回して同じ検定を行い、同じバイナリの np = 1 とプローブ・測線の CSV を
# バイト比較する(見出しは rank0 が書き、記録は帯をまたいで集める)。格子は 12 行なので 2 行/ランクの制約から
# np <= 6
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

for c in local_cell local_xy geo_cell geo_xy ll_cell ll_xy; do
    rm -rf "result_$c"
    run "$np" "param_$c.txt" "Screen_$c.log"
done
python3 Check_recordxy.py local result_local_cell result_local_xy || exit 1
python3 Check_recordxy.py geo result_geo_cell result_geo_xy || exit 1
python3 Check_recordxy.py ll result_ll_cell result_ll_xy || exit 1

if [ "$np" != 1 ]; then
    for c in local_cell local_xy geo_cell geo_xy ll_cell ll_xy; do
        tmp=$(mktemp)
        sed -e "s/dir_result = '[^']*'/dir_result = 'result_${c}_np1'/" "param_$c.txt" > "$tmp"
        rm -rf "result_${c}_np1"
        run 1 "$tmp" "Screen_${c}_np1.log"
        rm -f "$tmp"
        for f in result_$c/probes/*.csv result_$c/fluxes/*.csv; do
            g="result_${c}_np1/${f#result_$c/}"
            cmp -s "$f" "$g" || { echo "ERROR: $f differs between np=$np and np=1" >&2; exit 1; }
        done
        rm -rf "result_${c}_np1"
    done
    echo "  ok   probe and flux CSVs identical between np=$np and np=1"
fi

echo "=== recordxy MPI verification PASS (np=$np) ==="
