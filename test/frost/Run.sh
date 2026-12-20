#!/bin/bash
# frost: 逐次実行 + 回帰テスト + 解析検定(凍土による浸透抑制の線形低減)+ 開始時の停止
#   ./Run.sh [-u]
# reference 比較(Log.txt)のあと Check_frost.py で貯留・低減係数・地下貯留の分布を解析値と比べ、
# 積雪モジュールなしで積雪断熱を求める設定(param_stop_swe.txt)が開始時に止まることを確かめる
# (判定の 5。developer.md §188)
../Scripts/Run_case.sh serial "$@" || exit 1
echo ""
python3 ./Check_frost.py result || exit 1
echo ""
if ./encflow param_stop_swe.txt > Screen_stop_swe.log 2>&1; then
    echo "FAIL: param_stop_swe ran to the end; it must stop at start-up" >&2
    exit 1
elif grep -qF "ERROR: list_gwflow_frost: fro_swe0 > 0 requires the snow model" Screen_stop_swe.log; then
    echo "PASS: param_stop_swe stops at start-up (list_gwflow_frost: fro_swe0 > 0 requires the snow model)"
else
    echo "FAIL: param_stop_swe stopped without the expected message (see Screen_stop_swe.log)" >&2
    exit 1
fi
