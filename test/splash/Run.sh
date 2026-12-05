#!/bin/bash
# splash: 逐次実行 + 回帰テスト + 侵食深の検定(乾式斜面侵食 f_splash)
#   ./Run.sh [-u]
# Log.txt(水の台帳)を reference と比べ(回帰)、PASS ならそのあと Check_splash.py が
# 全セルの侵食深を 1 次元の再計算と印字の桁で照合する(reference に依らない検定)。
# どちらかが FAIL なら終了コードは 0 以外
export ULP=0
export SKIPCOLS=6      # 検査対象外とする列番号(Runge 列)
../Scripts/Run_case.sh serial "$@" || exit $?
echo ""
python3 ./Check_splash.py
