#!/bin/bash
# splashstrata: 逐次実行 + 回帰テスト + 解析検証(乾式斜面侵食の水平層理 spl_strata)
#   ./Run.sh [-u]
# Log.txt を reference と比べ(回帰)、PASS ならそのあと Check_analytic.py が
# 列ごとの侵食深を解析解と照合する(reference に依らない検定)。どちらかが FAIL なら
# 終了コードは 0 以外
export ULP=0
export SKIPCOLS=6      # 検査対象外とする列番号(Runge 列)
../Scripts/Run_case.sh serial "$@" || exit $?
echo ""
python3 ./Check_analytic.py
