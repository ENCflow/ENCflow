#!/bin/bash
# nhbottom: 逐次実行 + 回帰テスト(uplift ドライバ。param.txt = NH + 加速度項)と、再開の検定
#   ./Run.sh [-u]
#   再開の検定(restart_check.sh)は、短い水路を途中で保存して再開し、通しの計算と比べる。これだけを回すなら
#   ./restart_check.sh ./encflow(約 25 秒)
#   比較用の静水圧・加速度項なしは手動: ./uplift param_h.txt / ./uplift param_n.txt
#   図表: python3 Fig.py(3 ケースの実行後)
export EXE=uplift
make -s uplift || exit 1
../Scripts/Run_case.sh serial "$@" || exit 1
./restart_check.sh ./encflow || exit 1
echo "=== nhbottom regression test and restart check PASS ==="
