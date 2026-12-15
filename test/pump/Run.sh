#!/bin/bash
# pump: 逐次実行 + 回帰テスト + 解析検定(井戸揚水の線形水位低下)
#   ./Run.sh [-u]
# reference 比較(Log.txt)のあと Check_pump.py で貯留・地下貯留の分布・揚水量を解析値と比べる
../Scripts/Run_case.sh serial "$@" || exit 1
echo ""
python3 ./Check_pump.py result Screen.log || exit 1
