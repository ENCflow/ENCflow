#!/bin/bash
# culvert: 逐次実行 + 回帰テスト(カルバート流量則の 3 レジーム通過)
#   ./Run.sh [-u]
exec ../Scripts/Run_case.sh serial "$@"
