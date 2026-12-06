#!/bin/bash
# timecenter: 逐次実行 + 回帰テスト + 検定(時間中心 f_time_center = 1。developer.md §166)
#   ./Run.sh [-u]
# 回帰(構成 dam の Log.txt とプローブ 6 点の CSV を reference と比較)に加えて、reference 非依存の検定を行う:
#   Check_timecenter.py dam     : クーラン数・水量の保存・乾湿の両方を通っていること
#   Check_timecenter.py restart : 30 s で保存して再開した計算が、通しの計算とバイト一致する
#   Check_timecenter.py nohist  : 時間中心なしで保存した状態から、時間中心ありで再開できる
#   Check_timecenter.py wave    : 一様流の上の小さな山(構成 wave の 7 ケース)。時間中心は山の高さが時間刻みに
#                                 よらず、既定の形は線形の解析どおりに変わる。クーラン数 0.5 超の警告
#   不正な設定                  : 時間中心と併用できない設定が起動時に止まる
# reference 比較は ULP=1(印字の最終桁 1 つ分まで)。reference を作ったマシンと CPU の違うマシンでは、
# -march=native の生成コードの差で最終桁が変わり得る(test/damops と同じ扱い。developer.md §10)。同じマシンでは
# 環境変数で上書きしてビット比較できる:
#   ULP=0 ./Run.sh
# SKIPCOLS は Log の Runge 列(4 列目)。プローブの CSV の 4 列目(水深 h)も比べないが、h を掛けた単位幅流量 q
# (8 列目)は比べる。
sdir=$(dirname "$(readlink -f "$0")")
python3 "$sdir/make_init.py" || exit 1
export FILES="Log.txt probes/probe0001.csv probes/probe0002.csv probes/probe0003.csv probes/probe0004.csv probes/probe0005.csv probes/probe0006.csv"
export ULP=${ULP:-1}   # 印字の最終桁 1 つ分まで(上の注)
export SKIPCOLS=4
"$sdir/../Scripts/Run_case.sh" serial "$@" || exit 1

echo "Check_timecenter: dam"
python3 Check_timecenter.py dam result || exit 1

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

# 再開: 30 s で保存 → 再開して 60 s まで。通しの計算(上の result)と比べる
echo "restart (save at 30 s, restore, continue to 60 s)"
rm -rf result_half result_rst save_dam
variant wrk_param_half.txt "  tt = 60 " "  tt = 30 " "dir_result = 'result'" "dir_result = 'result_half'" \
    "  f_state_save = 0 " "  f_state_save = 1 " || exit 1
variant wrk_param_rst.txt "dir_result = 'result'" "dir_result = 'result_rst'" \
    "  f_state_restore = 0 " "  f_state_restore = 1 " || exit 1
run wrk_param_half.txt Screen_half.log
run wrk_param_rst.txt Screen_rst.log
python3 Check_timecenter.py restart result result_rst || exit 1

# 時間中心なしで保存した状態からの再開(1 つ前のステップの値がない。最初のステップは外挿しない)
echo "restart from a state saved without the time centering"
rm -rf result_half0 result_rst0 save_dam0
variant wrk_param_half0.txt "  tt = 60 " "  tt = 30 " "dir_result = 'result'" "dir_result = 'result_half0'" \
    "dir_save = 'save_dam'" "dir_save = 'save_dam0'" "  f_state_save = 0 " "  f_state_save = 1 " \
    "  f_time_center = 1 " "  f_time_center = 0 " || exit 1
variant wrk_param_rst0.txt "dir_result = 'result'" "dir_result = 'result_rst0'" \
    "dir_save = 'save_dam'" "dir_save = 'save_dam0'" "  f_state_restore = 0 " "  f_state_restore = 1 " || exit 1
run wrk_param_half0.txt Screen_half0.log
run wrk_param_rst0.txt Screen_rst0.log
grep -q "f_time_center = 1 starts without the values of the previous step" Screen_rst0.log \
    || { echo "ERROR: the restart without the previous step did not report it (Screen_rst0.log)" >&2; exit 1; }
python3 Check_timecenter.py nohist result_rst0 || exit 1
rm -rf result_half result_half0 result_rst0 save_dam save_dam0

# 構成 wave: 一様流の上の小さな山(7 ケース)
echo "wave (a small hump on a uniform current)"
for c in $(python3 "$sdir/make_init.py" list); do
    rm -rf result_$c
    run p_$c.txt Screen_$c.log
done
python3 Check_timecenter.py wave table || exit 1

# 不正な設定(起動時に止まること)
stop_check() {   # stop_check <期待するメッセージ> <置換元> <置換先>
    rm -rf result_bad
    VARIANT_SRC=p_tc.txt variant wrk_param_bad.txt "dir_result = 'result_tc'" "dir_result = 'result_bad'" "$2" "$3" || exit 1
    if ./encflow wrk_param_bad.txt > Screen_bad.log 2>&1; then
        echo "ERROR: [$3] should stop" >&2; exit 1
    fi
    grep -q "$1" Screen_bad.log || { echo "ERROR: [$3] stopped for another reason (Screen_bad.log)" >&2; exit 1; }
    echo "  ok   stops: $1"
}
echo "invalid settings stop at start-up"
stop_check "f_time_center = 1 requires f_advection_scheme = 2 or 3" \
    "  f_time_center = 1" $'  f_time_center = 1\n  f_advection_scheme = 1'
stop_check "f_time_center = 1 requires the dynamic wave equation" \
    "  t0 = 0" $'  t0 = 0\n  f_govequation = 1'
stop_check "f_time_center must be 0(none) or 1" \
    "  f_time_center = 1" "  f_time_center = 2"
rm -rf result_bad

echo "=== timecenter verification PASS ==="
