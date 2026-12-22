#!/bin/bash
# sewer_wq: 逐次実行 + 回帰テスト(下水噴出の衛生リスク = 水質×管路層)
#   ./Run.sh [-u]
# 水収支(Log.txt)に加えて物質収支(wq.csv。in_gwc/to_gwc の連携列)
# も比較対象にする。保存則(水の総量・台帳の閉合・死滅の累積)は reference によらず
# Check_sewer_wq.py が判定する(README の判定 2〜4)
export FILES="Log.txt wq.csv"
# 下水が噴き出し始める時刻の前後は丸めの入り方に敏感で、-Ofast のビルド(OPT = fast)では
# ビルドごとに水量と台帳が相対 5e-6 ほど変わる(developer.md §10・§169.2)。reference は
# 既定のビルド(OPT = strict)の値で、照合は完全一致
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Run_case.sh" serial "$@" || exit 1
python3 Check_sewer_wq.py result || exit 1
