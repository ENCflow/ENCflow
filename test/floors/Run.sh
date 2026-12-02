#!/bin/bash
# floors: 逐次実行 + 回帰テスト + 検定(階を並べた格子と階段の堰。developer.md §156)
#   ./Run.sh [-u]
# 回帰(Log.txt と階段 2 本の流量の台帳)に加えて、reference 非依存の検定を行う:
#   Check_floors.py : 堰の式・水量の保存・台帳の閉合・堰からの排水の解析解・堰 2 つの常微分方程式
#   不正な設定      : 堰の係数 culv_cw の範囲外 (0, 1] が起動時に止まる
#   構成 2          : 開度ルールの基準セル culv_gate_ref = 2(param_gate.txt。Check_floors.py --gate)と、
#                     その不正な設定が起動時に止まること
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
import os
p = open(os.environ.get("VARIANT_SRC", "param.txt")).read()
for a, b in zip(pairs[::2], pairs[1::2]):
    assert p.count(a) == 1, "not found exactly once: " + a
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

# 構成 2(param_gate.txt): 斜路の上端へ入るカルバートを、下の階の床のセル (30, 13) の水位で閉じる
# (開度ルールの基準セル culv_gate_ref = 2。developer.md §156.7)。比べに culv_gate_ref = 1(吐口側の
# 代表セル = 斜路の上端)の計算も回す(初めから閉じたままになる)
echo "configuration 2: gate rule referring to a cell of the lower floor (culv_gate_ref = 2)"
rm -rf result_gate result_gate_ref1
./encflow param_gate.txt > Screen_gate.log 2>&1 || { echo "ERROR: param_gate.txt failed (Screen_gate.log)" >&2; exit 1; }
VARIANT_SRC=param_gate.txt variant wrk_param_gate_ref1.txt "dir_result = 'result_gate'" "dir_result = 'result_gate_ref1'" \
    "  culv_gate_ref(1) = 2" "  culv_gate_ref(1) = 1" || exit 1
./encflow wrk_param_gate_ref1.txt > Screen_gate_ref1.log 2>&1 || { echo "ERROR: culv_gate_ref = 1 run failed" >&2; exit 1; }
python3 Check_floors.py --gate result_gate result_gate_ref1 || exit 1

stop_check_gate() {   # stop_check_gate <期待するメッセージ> <置換元> <置換先> [...]
    msg=$1; shift
    rm -rf result_bad
    VARIANT_SRC=param_gate.txt variant wrk_param_bad.txt "dir_result = 'result_gate'" "dir_result = 'result_bad'" "$@" || exit 1
    if ./encflow wrk_param_bad.txt > Screen_bad.log 2>&1; then
        echo "ERROR: [$msg] should stop" >&2; exit 1
    fi
    grep -q "$msg" Screen_bad.log || { echo "ERROR: [$msg] stopped for another reason" >&2; exit 1; }
    echo "  ok   stops: $msg"
}
echo "invalid gate settings stop at start-up"
stop_check_gate "culv_gate_ref must be 0(in side), 1(out side) or 2(the cell culv_gate_cell)" \
    "  culv_gate_ref(1) = 2" "  culv_gate_ref(1) = 3"
stop_check_gate "culv_gate_cell of culvert 1 (culv_gate_ref = 2) must be a cell of the grid" \
    "  culv_gate_cell(:,1) = 30, 13" ""
stop_check_gate "culv_gate_cell of culvert 1 (culv_gate_ref = 2) is outside the region mask" \
    "  culv_gate_cell(:,1) = 30, 13" "  culv_gate_cell(:,1) = 16, 13"
stop_check_gate "culv_gate_ref = 2 of culvert 1 needs culv_gate_rule" \
    "  culv_gate_rule(:,1,1) = -4.75, 1.0" "" "  culv_gate_rule(:,2,1) = -4.70, 0.0" ""
rm -rf result_bad

echo "=== floors verification PASS ==="
