#!/bin/bash
# tide: MPI 実行 + 回帰テスト
#   ./Run_MPI.sh [ランク数] [-u]
#
# 使い方:  ./Run_MPI.sh            2ランクで実行して reference と比較
#          ./Run_MPI.sh 4          4ランクで実行して比較
#          ./Run_MPI.sh -u         実行して reference を更新
#          ./Run_MPI.sh 4 -u      (引数の順序は自由)
#
# 構成 1 を N ランクで回して逐次の reference と比べ(ULP=0)、分布ファイルを使う構成 3〜5 も同じ N ランクで
# 回して、Run.sh の判定 4〜6 を同じ並列数の構成 1 に対して行う(全ランクが全域の分布を読み、自分の帯へ
# 切り出す経路。developer.md §23.3)

# --- ケース固有の設定(必要に応じて) ---
#export PARAM=param.txt
#export FILES="Log.txt"
#export MPIRUN_OPTS="--oversubscribe"

#export OMP_NUM_THREADS=6
#export MPIRUN_OPTS="--map-by l3cache:pe=$OMP_NUM_THREADS --bind-to core"

sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Run_case.sh" mpi "$@" || exit 1

NP=2
for a in "$@"; do case "$a" in [0-9]*) NP=$a ;; esac; done
. "$sdir/../Scripts/mpi_env.sh" "$NP"
export ENCFLOW_EXPECT_NP="$NP"
for tag in map fac facv; do
    rm -rf result_$tag
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$tag.txt > Screen_$tag.log 2>&1 \
        || { echo "ERROR: param_$tag run failed (np=$NP, see Screen_$tag.log)" >&2; exit 1; }
done
rc=0
# 判定 4: 分布のリスト(titype = 4)の S が構成 1 と相対 1e-9 で一致
if awk 'NR == FNR { if (FNR > 1) s[FNR] = $3; next }
        FNR > 1 { n++; d = $3 - s[FNR]; if (d < 0) d = -d
                  if (d > 1e-9 * ($3 < 0 ? -$3 : $3)) bad++ }
        END { exit (n < 20 || bad > 0) }' result/Log.txt result_map/Log.txt; then
    echo "=== map list: S agrees with the series of configuration 1 (rel 1e-9, np=$NP) ==="
else
    echo "FAIL: S of the map list run differs from configuration 1 (np=$NP)" >&2
    rc=1
fi
# 判定 5・6: 分布 1 枚 × 倍率(titype = 3)
if diff -r -x 'param*.txt' result result_fac > /dev/null; then
    echo "=== map x factor: result_fac is bit-identical to result (np=$NP) ==="
else
    echo "FAIL: result_fac differs from result (np=$NP)" >&2
    rc=1
fi
python3 "$sdir/Check_tide.py" facv || rc=1
[ $rc -eq 0 ] && echo "=== tide MPI verification PASS (np=$NP) ===" || echo "=== tide MPI verification FAIL (np=$NP) ===" >&2
exit $rc
