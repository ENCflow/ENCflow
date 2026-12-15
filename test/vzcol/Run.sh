#!/bin/bash
# vzcol: 逐次実行 + 回帰テスト + 解析検定(VZ 共有参照柱。developer.md §87)
#   ./Run.sh [-u]
# param.txt は reference 比較(Log.txt・vz_zone.csv・vz_column.csv、ULP=0)と
# Check_vzcol.py base。param_fixed.txt(固定圧下端の定常解)・
# param_tight.txt(時間収束)・param_avg.txt(面積平均モード)・
# param_sd0.txt(土層厚 0 のセルを含む区画)・param_hydro.txt(静水圧の初期条件)・
# param_dflt.txt と param_tyx.txt(試算用の既定と、同じ値の明示)は
# Check_vzcol.py の検定のみ(reference 非依存)。param_partial.txt(小杉
# パラメータの一部だけの指定)は停止することを確かめる
# reference 比較は Log.txt・vz_zone.csv・vz_column.csv(16 桁)の全列(ULP=0)。CSV の内容は
# Check_*.py の解析検定でも確かめる
sdir=$(dirname "$(readlink -f "$0")")
export FILES=${FILES:-"Log.txt vz_zone.csv vz_column.csv"}
"$sdir/../Scripts/Run_case.sh" serial "$@" || exit 1

python3 Check_vzcol.py base result || exit 1

for tag in fixed tight avg sd0 hydro dflt tyx; do
    rm -rf result_$tag
    ./encflow param_$tag.txt > Screen_$tag.log 2>&1 || { echo "ERROR: param_$tag run failed" >&2; exit 1; }
done
python3 Check_vzcol.py fixed result_fixed || exit 1
python3 Check_vzcol.py tight result result_tight || exit 1
python3 Check_vzcol.py avg result result_avg || exit 1
python3 Check_vzcol.py sd0 result_sd0 || exit 1
python3 Check_vzcol.py hydro result_hydro || exit 1
python3 Check_vzcol.py dflt result_dflt result_tyx Screen_dflt.log || exit 1

rm -rf result_partial
if ./encflow param_partial.txt > Screen_partial.log 2>&1; then
    echo "ERROR: param_partial should stop (only some of the Kosugi parameters are given)" >&2; exit 1
fi
grep -q "give all five Kosugi parameters" Screen_partial.log \
    || { echo "ERROR: param_partial stopped for another reason" >&2; exit 1; }
echo "  ok   a partial set of the Kosugi parameters stops"

echo "=== vzcol verification PASS ==="
