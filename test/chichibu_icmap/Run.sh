#!/bin/bash
# chichibu_icmap: 逐次実行 + 回帰テスト + 水収支の検定
#   ./Run.sh [-u]
#
# 使い方:  ./Run.sh        実行して reference と比較(なければ作成)し、水収支を検定する
#          ./Run.sh -u     実行して reference を更新
# 水収支の検定(Check_icmap.py)は reference と独立に、領域平均の貯留高 S が有効雨量 (1 − ᾱ)P に
# 一致することを見る

# --- ケース固有の設定(必要に応じて) ---
#export PARAM=param.txt
#export FILES="Log.txt"
export ULP=1      # 印字の最終桁を単位とした許容誤差

#export OMP_NUM_THREADS=24
#export OMP_PROC_BIND=close
#export OMP_PLACES=cores

../Scripts/Run_case.sh serial "$@" || exit 1
echo ""
python3 ./Check_icmap.py result || exit 1
