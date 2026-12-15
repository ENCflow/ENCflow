#!/bin/bash
# conduit: 逐次実行 + 回帰テスト + 解析検定(模式実験 A: 一様・解析平衡)
#   ./Run.sh [-u]
# reference 比較(Log.txt)のあと Check_conduit.py A で貯留の平衡値・単調性・分布を解析値と比べる
../Scripts/Run_case.sh serial "$@" || exit 1
echo ""
python3 ./Check_conduit.py A result || exit 1
