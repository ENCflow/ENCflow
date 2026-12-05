#!/bin/bash
# splashsat: 逐次実行 + 回帰テスト(乾式斜面侵食の凹地形増幅の飽和 spl_ksat)
#   ./Run.sh [-u]
export ULP=0
export SKIPCOLS=6      # 検査対象外とする列番号(Runge 列)
exec ../Scripts/Run_case.sh serial "$@"
