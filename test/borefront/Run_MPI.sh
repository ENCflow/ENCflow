#!/bin/bash
# borefront: MPI 実行 + 回帰テスト + 検定(段波の先頭だけに働く人工粘性 f_bore_visc = 1。developer.md §282)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は、Run.sh と同じファイルを ULP=0 で行う(CLAUDE.md 検証規律)。検定は Run.sh と同じものを
# 同じランク数で回し(不正な設定の停止は逐次だけ)、構成 tank と、北へ進む段波 ty_m16(段波が帯の境を横切る)、強い段波
# st_p00 は、N ランクと 1 ランク(同じ実行ファイル)をバイト比較する。東西へ進む段波の構成は 8 行なので、2 行/ランクの
# 制約から np <= 4
sdir=$(dirname "$(readlink -f "$0")")
python3 "$sdir/make_init.py" || exit 1
export FILES="Log.txt probes/probe0001.csv probes/probe0002.csv probes/probe0003.csv probes/probe0004.csv probes/probe0005.csv probes/probe0006.csv"
"$sdir/../Scripts/Run_case.sh" mpi "$@" || exit 1

NP=2
for a in "$@"; do case "$a" in [0-9]*) NP=$a ;; esac; done
. "$sdir/../Scripts/mpi_env.sh" "$NP"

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

# 構成 tank: 粘性なしの計算と比べる。N ランクと 1 ランクのバイト比較
echo "Check_borefront: tank"
rm -rf result_off
variant wrk_param_off.txt "dir_result = 'result'" "dir_result = 'result_off'" "  f_bore_visc = 1 " "  f_bore_visc = 0 " || exit 1
run "$NP" wrk_param_off.txt Screen_off.log
python3 Check_borefront.py tank result result_off || exit 1
if [ "$NP" != 1 ]; then
    rm -rf result_np1
    variant wrk_param_np1.txt "dir_result = 'result'" "dir_result = 'result_np1'" || exit 1
    run 1 wrk_param_np1.txt Screen_np1.log
    for f in Log.txt H9998.bil u9998.bil v9998.bil H9999.bil probes/probe0003.csv probes/probe0005.csv; do
        same "result/$f" "result_np1/$f"
    done
    rm -rf result_np1
fi

# 再開: 30 s で保存 → 再開して 60 s まで。通しの計算と比べる。時間中心の併用(1 つ前のステップの水深を共有する)でも
for tc in 0 1; do
    full=result
    if [ $tc = 1 ]; then
        full=result_tcfull
        rm -rf $full
        variant wrk_param_tc.txt "dir_result = 'result'" "dir_result = '$full'" \
            "  f_bore_visc = 1 " $'  f_time_center = 1\n  f_bore_visc = 1 ' || exit 1
        run "$NP" wrk_param_tc.txt Screen_tcfull.log
        VARIANT_SRC=wrk_param_tc.txt
    else
        VARIANT_SRC=param.txt
    fi
    export VARIANT_SRC
    echo "restart (save at 30 s, restore, continue to 60 s; f_time_center = $tc)"
    rm -rf result_half result_rst save_tank
    variant wrk_param_half.txt "  tt = 60 " "  tt = 30 " "dir_result = '$full'" "dir_result = 'result_half'" \
        "  f_state_save = 0 " "  f_state_save = 1 " || exit 1
    variant wrk_param_rst.txt "dir_result = '$full'" "dir_result = 'result_rst'" \
        "  f_state_restore = 0 " "  f_state_restore = 1 " || exit 1
    run "$NP" wrk_param_half.txt Screen_half.log
    run "$NP" wrk_param_rst.txt Screen_rst.log
    python3 Check_borefront.py restart $full result_rst || exit 1
done
export VARIANT_SRC=param.txt

# 粘性なしで保存した状態からの再開(1 つ前のステップの水深がない。最初のステップは粘性を置かない)
echo "restart from a state saved without the viscosity"
rm -rf result_half0 result_rst0 save_tank0
variant wrk_param_half0.txt "  tt = 60 " "  tt = 30 " "dir_result = 'result'" "dir_result = 'result_half0'" \
    "dir_save = 'save_tank'" "dir_save = 'save_tank0'" "  f_state_save = 0 " "  f_state_save = 1 " \
    "  f_bore_visc = 1 " "  f_bore_visc = 0 " || exit 1
variant wrk_param_rst0.txt "dir_result = 'result'" "dir_result = 'result_rst0'" \
    "dir_save = 'save_tank'" "dir_save = 'save_tank0'" "  f_state_restore = 0 " "  f_state_restore = 1 " || exit 1
run "$NP" wrk_param_half0.txt Screen_half0.log
run "$NP" wrk_param_rst0.txt Screen_rst0.log
grep -q "f_bore_visc = 1 starts without the depth of the previous step" Screen_rst0.log \
    || { echo "ERROR: the restart without the previous step did not report it (Screen_rst0.log)" >&2; exit 1; }
python3 Check_borefront.py nohist result_rst0 || exit 1
rm -rf result_half result_half0 result_rst result_rst0 result_tcfull save_tank save_tank0

# 構成 line(一様な流れに乗ったダム破壊)・steady(起伏を越える定常の流れ)・wave(小さな定在波)
echo "line, steady and wave (one-dimensional runs)"
for c in $(python3 "$sdir/make_init.py" list); do
    rm -rf result_$c
    run "$NP" p_$c.txt Screen_$c.log
done
python3 Check_borefront.py line table || exit 1
python3 Check_borefront.py steady || exit 1
python3 Check_borefront.py wave || exit 1
if [ "$NP" != 1 ]; then
    for c in ty_m16 st_p00; do
        rm -rf result_${c}_np1
        VARIANT_SRC=p_$c.txt variant wrk_param_np1.txt "dir_result = 'result_$c'" "dir_result = 'result_${c}_np1'" || exit 1
        run 1 wrk_param_np1.txt Screen_np1.log
        for f in H9998.bil u9998.bil H9999.bil; do same result_$c/$f result_${c}_np1/$f; done
        rm -rf result_${c}_np1
    done
fi

echo "=== borefront verification PASS ==="
