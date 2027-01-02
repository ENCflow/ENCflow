#!/bin/bash
# borefront: 逐次実行 + 回帰テスト + 検定(段波の先頭だけに働く人工粘性 f_bore_visc = 1。developer.md §283)
#   ./Run.sh [-u]
# 回帰(構成 tank の Log.txt とプローブ 6 点の CSV を reference と比較)に加えて、reference 非依存の検定を行う:
#   Check_borefront.py tank    : 水量の保存と、構成が段波・乾いた床への前縁の両方を通っていること
#   Check_borefront.py restart : 30 s で保存して再開した計算が、通しの計算とバイト一致する(時間中心の併用でも)
#   Check_borefront.py nohist  : 粘性なしで保存した状態から、粘性ありで再開できる
#   Check_borefront.py line    : 一様な流れに乗ったダム破壊(29 ケース)。先頭の尖り・位置・うしろの水深を解と比べる
#   Check_borefront.py steady  : 起伏を越える定常の流れが、粘性の有無で変わらない
#   Check_borefront.py wave    : 小さな定在波の弱まりかたが、線形の波の見積りと合う
#   不正な設定                 : 併用できない設定が起動時に止まる
sdir=$(dirname "$(readlink -f "$0")")
python3 "$sdir/make_init.py" || exit 1
export FILES="Log.txt probes/probe0001.csv probes/probe0002.csv probes/probe0003.csv probes/probe0004.csv probes/probe0005.csv probes/probe0006.csv"
"$sdir/../Scripts/Run_case.sh" serial "$@" || exit 1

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
run() {   # run <設定> <ログ>
    ./encflow "$1" > "$2" 2>&1 || { echo "ERROR: $1 failed ($2)" >&2; exit 1; }
}

# 構成 tank: 粘性なしの計算と比べる
echo "Check_borefront: tank"
rm -rf result_off
variant wrk_param_off.txt "dir_result = 'result'" "dir_result = 'result_off'" "  f_bore_visc = 1 " "  f_bore_visc = 0 " || exit 1
run wrk_param_off.txt Screen_off.log
python3 Check_borefront.py tank result result_off || exit 1

# 再開: 30 s で保存 → 再開して 60 s まで。通しの計算と比べる。時間中心の併用(1 つ前のステップの水深を共有する)でも
for tc in 0 1; do
    full=result
    if [ $tc = 1 ]; then
        full=result_tcfull
        rm -rf $full
        variant wrk_param_tc.txt "dir_result = 'result'" "dir_result = '$full'" \
            "  f_bore_visc = 1 " $'  f_time_center = 1\n  f_bore_visc = 1 ' || exit 1
        run wrk_param_tc.txt Screen_tcfull.log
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
    run wrk_param_half.txt Screen_half.log
    run wrk_param_rst.txt Screen_rst.log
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
run wrk_param_half0.txt Screen_half0.log
run wrk_param_rst0.txt Screen_rst0.log
grep -q "f_bore_visc = 1 starts without the depth of the previous step" Screen_rst0.log \
    || { echo "ERROR: the restart without the previous step did not report it (Screen_rst0.log)" >&2; exit 1; }
python3 Check_borefront.py nohist result_rst0 || exit 1
rm -rf result_half result_half0 result_rst result_rst0 result_tcfull save_tank save_tank0

# 構成 line(一様な流れに乗ったダム破壊)・steady(起伏を越える定常の流れ)・wave(小さな定在波)
echo "line, steady and wave (one-dimensional runs)"
for c in $(python3 "$sdir/make_init.py" list); do
    rm -rf result_$c
    run p_$c.txt Screen_$c.log
done
python3 Check_borefront.py line table || exit 1
python3 Check_borefront.py steady || exit 1
python3 Check_borefront.py wave || exit 1

# 不正な設定(起動時に止まること)と、再計算を切っていないときの案内
stop_check() {   # stop_check <期待するメッセージ> <置換元> <置換先>
    rm -rf result_bad
    VARIANT_SRC=p_wave_s_on.txt variant wrk_param_bad.txt "dir_result = 'result_wave_s_on'" "dir_result = 'result_bad'" "$2" "$3" || exit 1
    if ./encflow wrk_param_bad.txt > Screen_bad.log 2>&1; then
        echo "ERROR: [$3] should stop" >&2; exit 1
    fi
    grep -q "$1" Screen_bad.log || { echo "ERROR: [$3] stopped for another reason (Screen_bad.log)" >&2; exit 1; }
    echo "  ok   stops: $1"
}
echo "invalid settings stop at start-up"
stop_check "f_bore_visc = 1 requires f_advection_scheme = 2 or 3" \
    "  f_bore_visc = 1" $'  f_bore_visc = 1\n  f_advection_scheme = 1'
stop_check "f_bore_visc = 1 requires the dynamic wave equation" \
    "  t0 = 0" $'  t0 = 0\n  f_govequation = 1'
stop_check "f_bore_visc = 1 requires p_bore_visc > 0" \
    "  f_bore_visc = 1" $'  f_bore_visc = 1\n  p_bore_visc = 0.0'
stop_check "f_bore_visc must be 0(none) or 1" \
    "  f_bore_visc = 1" "  f_bore_visc = 2"
VARIANT_SRC=p_wave_s_on.txt variant wrk_param_bad.txt "dir_result = 'result_wave_s_on'" "dir_result = 'result_bad'" \
    "  f_adaptive_runge = 0" "  f_adaptive_runge = 1" || exit 1
run wrk_param_bad.txt Screen_bad.log
grep -q "f_adaptive_runge = 0 is recommended with it" Screen_bad.log && ! grep -q "f_adaptive_runge = 0 is recommended" Screen_wave_s_on.log \
    || { echo "ERROR: the advice on f_adaptive_runge is not printed as expected" >&2; exit 1; }
echo "  ok   advises f_adaptive_runge = 0 when f_adaptive_runge = 1 is set"
rm -rf result_bad

echo "=== borefront verification PASS ==="
