#!/bin/bash
# lake: 逐次実行 + 検定(湖沼の湖面のラスタ指定・自動の線形 HV・水位固定湖沼・湖水位の地下水頭強制 dam_gw と、
#   その保存・再開。developer.md §22.1)
#   ./Run.sh
# reference は持たない(合否は Check_lake.py の検定と、計算どうしのバイト比較):
#   構成 1   param_chain.txt      水位固定の湖 1・貯留の湖 2・水位固定の湖 3 を帯水層でつなぐ(72 時間)
#   構成 1L  wrk_param_list.txt   構成 1 の湖面をセルの一覧(fn_dam_in_cell)で与える → 構成 1 とバイト一致
#   再開     wrk_param_rt1・rt2   構成 1 を 6 時間で保存して再開する → 6 時間より後が構成 1 とバイト一致
#   構成 2   param_closed.txt     3 つの湖とも貯留の湖にした閉じた系
# 入力と派生の設定(data_lake/・wrk_param_*.txt)は make_input.py が毎回書く。構成 1・2 と再開側の結果は
# *_serial/ に複製する(Run_MPI.sh の比較用)
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" serial || exit 1
python3 "$sdir/make_input.py" || exit 1

run() {   # run <param> <ログ>
    ./encflow "$1" > "$2" 2>&1 || { echo "ERROR: $1 run failed (see $2)" >&2; exit 1; }
}
rm -rf result_chain result_list result_rt1 result_rt2 result_closed wrk_save_rt
run param_chain.txt Screen_chain.log
run wrk_param_list.txt Screen_list.log
run wrk_param_rt1.txt Screen_rt1.log
run wrk_param_rt2.txt Screen_rt2.log
run param_closed.txt Screen_closed.log

rc=0
if diff -r -x 'param*.txt' -x 'wrk_param*.txt' result_chain result_list > /dev/null; then
    echo "=== lake surfaces: result_list (cell lists) is bit-identical to result_chain (raster) ==="
else
    echo "FAIL: result_list (cell lists) differs from result_chain (raster)" >&2
    rc=1
fi
python3 Check_lake.py || rc=1

for d in result_chain result_closed result_rt2; do
    rm -rf "${d}_serial" && cp -r "$d" "${d}_serial"
done
if [ $rc -eq 0 ]; then
    echo "=== lake verification PASS ==="
else
    echo "=== lake verification FAIL ===" >&2
fi
exit $rc
