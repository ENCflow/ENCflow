#!/bin/bash
# frost: 逐次実行 + 回帰テスト + 解析検定(凍土による浸透抑制の線形低減)+ 開始時の停止
#   ./Run.sh [-u]
# reference 比較(Log.txt)のあと Check_frost.py で貯留・低減係数・地下貯留の分布を解析値と比べ、
# 開始時に止まるはずの設定が止まることを確かめる(developer.md §192):
#   param_stop_swe.txt   積雪モジュールなしで積雪断熱を求める(判定の 5)
#   param_stop_nogw.txt  構成 R1(param_rt1.txt)の保存から fn_gwflow を外して再開する(判定の 6)
# 続けて、構成 R1 の保存から再開した構成 R2(param_rt2.txt)の出力と Log の行が、通しの計算(result/)の
# 同じ時刻と一致することを確かめる(判定の 7)
../Scripts/Run_case.sh serial "$@" || exit 1
echo ""
python3 ./Check_frost.py result || exit 1
echo ""

# 止まるはずの設定: 0 でない終了コードと、止まるときの文(ERROR: の行)の両方を確かめる
stop_case() {
    local tag=$1 msg=$2
    rm -rf result_stop_$tag
    if ./encflow param_stop_$tag.txt > Screen_stop_$tag.log 2>&1; then
        echo "FAIL: param_stop_$tag ran to the end; it must stop at start-up" >&2
        return 1
    elif grep -qF "ERROR: $msg" Screen_stop_$tag.log; then
        echo "PASS: param_stop_$tag stops at start-up ($msg)"
    else
        echo "FAIL: param_stop_$tag stopped without the expected message (see Screen_stop_$tag.log)" >&2
        return 1
    fi
}

stop_case swe "list_gwflow_frost: fro_swe0 > 0 requires the snow model" || exit 1

rm -rf save_rt result_rt1
./encflow param_rt1.txt > Screen_rt1.log 2>&1 || { echo "ERROR: param_rt1 run failed" >&2; exit 1; }
stop_case nogw "gwflow: gwflow_frost.dat exists in save_rt but fn_gwflow is not given at restart" || exit 1
echo ""

rm -rf result_rt2
./encflow param_rt2.txt > Screen_rt2.log 2>&1 || { echo "ERROR: param_rt2 run failed" >&2; exit 1; }
python3 ./Check_frost.py restart result result_rt2 || exit 1
