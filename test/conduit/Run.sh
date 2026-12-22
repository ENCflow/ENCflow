#!/bin/bash
# conduit: 逐次実行 + 回帰テスト + 解析検定(模式実験 A: 一様・解析平衡)+ 開始時の停止
#   ./Run.sh [-u]
# reference 比較(Log.txt)のあと Check_conduit.py A で貯留の平衡値・単調性・分布を解析値と比べ、
# 入力の誤りを含む 2 つの設定(param_stop_*.txt)が開始時に止まることを確かめる(判定の S1・S2。developer.md §192)
../Scripts/Run_case.sh serial "$@" || exit 1
echo ""
python3 ./Check_conduit.py A result || exit 1

rc=0
stop_case() {   # $1: 設定(param_stop_$1.txt)、$2: 止める理由の文言(grep の固定文字列)
    if ./encflow "param_stop_$1.txt" > "Screen_stop_$1.log" 2>&1; then
        echo "FAIL: param_stop_$1 ran to the end; it must stop at start-up" >&2
        rc=1
    elif grep -qF "ERROR: $2" "Screen_stop_$1.log"; then
        echo "PASS: param_stop_$1 stops at start-up ($2)"
    else
        echo "FAIL: param_stop_$1 stopped without the expected message (see Screen_stop_$1.log)" >&2
        rc=1
    fi
}
stop_case inlet "list_gwflow_conduit: gwc_inlet must be >= 0"
stop_case leak1 "gwflow_conduit: gwc_leak_layer=1 requires a soil model for layer 1"
exit $rc
