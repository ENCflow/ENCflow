#!/bin/bash
# frost: 逐次実行 + 回帰テスト + 解析検定(凍土による浸透抑制の線形低減)
#   ./Run.sh [-u]
# reference 比較(Log.txt)のあと Check_frost.py で貯留・低減係数・地下貯留の分布を解析値と比べる
../Scripts/Run_case.sh serial "$@" || exit 1
echo ""
python3 ./Check_frost.py result || exit 1
