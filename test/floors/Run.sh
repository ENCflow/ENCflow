#!/bin/bash
# floors: 逐次実行 + 回帰テスト + 検定(階を並べた格子と階段の堰。developer.md §152)
#   ./Run.sh [-u]
# 回帰(Log.txt と階段 2 本の流量の台帳)に加えて、reference 非依存の検定を行う:
#   Check_floors.py : 堰の式・水量の保存・台帳の閉合・堰からの排水の解析解・堰 2 つの常微分方程式
#   不正な設定      : 堰の係数 culv_cw の範囲外 (0, 1] が起動時に止まる
# SKIPCOLS は Log の Runge 列(4 列目)。台帳の 4 列目(累積体積 V)も比べないが、V の差である
# 平均流量 Q(3 列目)は比べ、V は Check_floors.py の (3)(4)(5) が確かめる
sdir=$(dirname "$(readlink -f "$0")")
export FILES="Log.txt structures/culvert0001.csv structures/culvert0002.csv"
export ULP=0
export SKIPCOLS=4
"$sdir/../Scripts/Run_case.sh" serial "$@" || exit 1

echo "Check_floors: result"
python3 Check_floors.py result || exit 1

# param.txt の文字列置換で派生の設定を作る: variant <出力> <置換元> <置換先> [...]
variant() {
    python3 - "$@" << 'PYEOF'
import sys
out, pairs = sys.argv[1], sys.argv[2:]
p = open("param.txt").read()
for a, b in zip(pairs[::2], pairs[1::2]):
    assert p.count(a) == 1, "not found exactly once in param.txt: " + a
    p = p.replace(a, b)
open(out, "w").write(p)
PYEOF
}

# 不正な設定(起動時に止まること)
stop_check() {   # stop_check <置き換える行> <期待するメッセージ>
    rm -rf result_bad
    variant wrk_param_bad.txt "dir_result = 'result'" "dir_result = 'result_bad'" \
        "  culv_cw(2) = 0.385" "$1" || exit 1
    if ./encflow wrk_param_bad.txt > Screen_bad.log 2>&1; then
        echo "ERROR: [$1] should stop" >&2; exit 1
    fi
    grep -q "$2" Screen_bad.log || { echo "ERROR: [$1] stopped for another reason" >&2; exit 1; }
    echo "  ok   stops: $2"
}
echo "invalid settings stop at start-up"
stop_check "  culv_cw(2) = 0.0" "culv_cw of culvert 2 (free-overflow weir coefficient) must be in (0, 1]"
stop_check "  culv_cw(2) = 1.5" "culv_cw of culvert 2 (free-overflow weir coefficient) must be in (0, 1]"
rm -rf result_bad

echo "=== floors verification PASS ==="
