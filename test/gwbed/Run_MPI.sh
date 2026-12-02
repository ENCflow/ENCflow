#!/bin/bash
# gwbed: MPI 実行 + 回帰テスト + 解析検定(河床交換能 f_gwbed)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は ULP=0(CLAUDE.md 検証規律)。行は 11(領域外行
# 2 を含む)なので 2 行/ランクの制約から np <= 5。
# 構成 4・5(漏水係数形 f_gwbed = 2。developer.md §157)は同じランク数で回して解析検定を
# 行い、同じバイナリの np = 1 と Log.txt(Runge 列を除く)をバイト比較する
# (np = 4 では帯の境が河道と堤内地の間のエッジを横切る)
sdir=$(dirname "$(readlink -f "$0")")
export ULP=0
export MPIRUN_OPTS="--bind-to none"
export SKIPCOLS=6
"$sdir/../Scripts/Run_case.sh" mpi "$@" || exit 1

python3 Check_gwbed.py gain result || exit 1

np=2
for a in "$@"; do
    case $a in
        -u) ;;
        *) np=$a ;;
    esac
done
run() {   # run <ランク数> <param> <ログ>
    ENCFLOW_EXPECT_NP="$1" mpirun -np "$1" $MPIRUN_OPTS ./encflow_mpi "$2" > "$3" 2>&1 \
        || { echo "ERROR: $2 (np=$1) run failed" >&2; exit 1; }
}
for tag in leak leakvert; do
    rm -rf result_$tag
    run "$np" param_$tag.txt Screen_$tag.log
    python3 Check_gwbed.py $tag result_$tag || exit 1
    if [ "$np" != 1 ]; then
        # np = 1 で回し直して Log.txt(Runge 列を除く)をバイト比較する
        tmp=$(mktemp)
        sed -e "s/dir_result = '[^']*'/dir_result = 'result_${tag}_np1'/" param_$tag.txt > "$tmp"
        rm -rf result_${tag}_np1
        run 1 "$tmp" Screen_np1.log
        rm -f "$tmp"
        cmp -s <(awk '{$6 = ""; print}' result_$tag/Log.txt) <(awk '{$6 = ""; print}' result_${tag}_np1/Log.txt) \
            || { echo "ERROR: result_$tag/Log.txt differs between np=$np and np=1" >&2; exit 1; }
        echo "  ok   result_$tag/Log.txt identical between np=$np and np=1"
        rm -rf result_${tag}_np1
    fi
done

echo "=== gwbed verification PASS ==="
