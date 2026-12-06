#!/bin/bash
# timecenter: MPI 実行 + 回帰テスト + 検定(時間中心 f_time_center = 1。developer.md §166)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は、Run.sh と同じファイルを ULP=1(印字の最終桁 1 つ分まで。Run.sh の注)で行う。
# reference を作ったマシンでは ULP=0 ./Run_MPI.sh でビット比較できる(CLAUDE.md 検証規律)。検定は Run.sh と
# 同じものを同じランク数で回し(不正な設定の停止は逐次だけ)、構成 dam と構成 wave の tc は N ランクと
# 1 ランク(同じ実行ファイル)をバイト比較する。構成 wave は 8 行なので、2 行/ランクの制約から np <= 4。
# np = 2・4 では、帯の境が貯水池・堤体の開口・丘を横切る
sdir=$(dirname "$(readlink -f "$0")")
python3 "$sdir/make_init.py" || exit 1
export FILES="Log.txt probes/probe0001.csv probes/probe0002.csv probes/probe0003.csv probes/probe0004.csv probes/probe0005.csv probes/probe0006.csv"
export ULP=${ULP:-1}   # 印字の最終桁 1 つ分まで(上の注)
export MPIRUN_OPTS="--bind-to none"
export SKIPCOLS=4
"$sdir/../Scripts/Run_case.sh" mpi "$@" || exit 1

echo "Check_timecenter: dam"
python3 Check_timecenter.py dam result || exit 1

NP=2
for a in "$@"; do case "$a" in [0-9]*) NP=$a ;; esac; done

# 設定の文字列置換で派生の設定を作る: variant <出力> <置換元> <置換先> [...](元は VARIANT_SRC。既定 param.txt)
variant() {
    python3 - "$@" << 'PYEOF'
import os
import sys
out, pairs = sys.argv[1], sys.argv[2:]
p = open(os.environ.get("VARIANT_SRC", "param.txt"), encoding="utf-8").read()
for a, b in zip(pairs[::2], pairs[1::2]):
    assert p.count(a) == 1, "not found exactly once: " + a
    p = p.replace(a, b)
open(out, "w", encoding="utf-8").write(p)
PYEOF
}
run() {   # run <ランク数> <設定> <ログ>
    ENCFLOW_EXPECT_NP="$1" mpirun -np "$1" $MPIRUN_OPTS ./encflow_mpi "$2" > "$3" 2>&1 \
        || { echo "ERROR: $2 (np=$1) failed ($3)" >&2; exit 1; }
}
same() {   # same <N ランクのファイル> <1 ランクのファイル>
    if cmp -s "$1" "$2"; then
        echo "  ok   $1 identical between np=$NP and np=1"
    else
        echo "FAIL: $1 differs between np=$NP and np=1" >&2; exit 1
    fi
}

# 構成 dam: N ランクと 1 ランクのバイト比較(Log.txt は Runge 列を除く)
if [ "$NP" != 1 ]; then
    rm -rf result_np1
    variant wrk_param_np1.txt "dir_result = 'result'" "dir_result = 'result_np1'" || exit 1
    run 1 wrk_param_np1.txt Screen_np1.log
    cmp -s <(awk '{$4 = ""; print}' result/Log.txt) <(awk '{$4 = ""; print}' result_np1/Log.txt) \
        || { echo "FAIL: result/Log.txt differs between np=$NP and np=1" >&2; exit 1; }
    echo "  ok   result/Log.txt identical between np=$NP and np=1"
    for f in H9998.bil u9998.bil v9998.bil H9999.bil probes/probe0003.csv probes/probe0005.csv; do
        same "result/$f" "result_np1/$f"
    done
    rm -rf result_np1
fi

# 再開: 30 s で保存 → 再開して 60 s まで。通しの計算(上の result)と比べる
echo "restart (save at 30 s, restore, continue to 60 s)"
rm -rf result_half result_rst save_dam
variant wrk_param_half.txt "  tt = 60 " "  tt = 30 " "dir_result = 'result'" "dir_result = 'result_half'" \
    "  f_state_save = 0 " "  f_state_save = 1 " || exit 1
variant wrk_param_rst.txt "dir_result = 'result'" "dir_result = 'result_rst'" \
    "  f_state_restore = 0 " "  f_state_restore = 1 " || exit 1
run "$NP" wrk_param_half.txt Screen_half.log
run "$NP" wrk_param_rst.txt Screen_rst.log
python3 Check_timecenter.py restart result result_rst || exit 1

# 時間中心なしで保存した状態からの再開(1 つ前のステップの値がない。最初のステップは外挿しない)
echo "restart from a state saved without the time centering"
rm -rf result_half0 result_rst0 save_dam0
variant wrk_param_half0.txt "  tt = 60 " "  tt = 30 " "dir_result = 'result'" "dir_result = 'result_half0'" \
    "dir_save = 'save_dam'" "dir_save = 'save_dam0'" "  f_state_save = 0 " "  f_state_save = 1 " \
    "  f_time_center = 1 " "  f_time_center = 0 " || exit 1
variant wrk_param_rst0.txt "dir_result = 'result'" "dir_result = 'result_rst0'" \
    "dir_save = 'save_dam'" "dir_save = 'save_dam0'" "  f_state_restore = 0 " "  f_state_restore = 1 " || exit 1
run "$NP" wrk_param_half0.txt Screen_half0.log
run "$NP" wrk_param_rst0.txt Screen_rst0.log
grep -q "f_time_center = 1 starts without the values of the previous step" Screen_rst0.log \
    || { echo "ERROR: the restart without the previous step did not report it (Screen_rst0.log)" >&2; exit 1; }
python3 Check_timecenter.py nohist result_rst0 || exit 1
rm -rf result_half result_half0 result_rst0 save_dam save_dam0

# 構成 wave: 一様流の上の小さな山(7 ケース)
echo "wave (a small hump on a uniform current)"
for c in $(python3 "$sdir/make_init.py" list); do
    rm -rf result_$c
    run "$NP" p_$c.txt Screen_$c.log
done
python3 Check_timecenter.py wave table || exit 1
if [ "$NP" != 1 ]; then
    rm -rf result_tc_np1
    VARIANT_SRC=p_tc.txt variant wrk_param_tc_np1.txt "dir_result = 'result_tc'" "dir_result = 'result_tc_np1'" || exit 1
    run 1 wrk_param_tc_np1.txt Screen_np1.log
    same result_tc/H9998.bil result_tc_np1/H9998.bil
    rm -rf result_tc_np1
fi

echo "=== timecenter verification PASS ==="
