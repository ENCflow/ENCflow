#!/bin/bash
# wqbound: 逐次実行 + 回帰テスト(水質の系外との出入りの台帳と水位規定セル。§30.9)
#   ./Run.sh [-u]
# 回帰(Log.txt + wq.csv)に加えて reference 非依存の検定を行う:
#   台帳の閉合と各経路の活性(param.txt)、水位規定セルからの逆流の濃度の上限と
#   境界濃度・台帳の閉合(param_rev.txt → result_rev)、保存 → 再開が通しの計算と
#   ビット一致すること(restart_check.sh。濃度の時系列と規定水位の時系列を含む。§30.11・§7.4)、
#   区間流入から入る量が最初のステップを含む全ステップの和に一致すること(param.txt と
#   時系列の写し。§30.11)、分布面源が海セルに入らず台帳が閉じること(param_map.txt → result_map。§187.2)
sdir=$(dirname "$(readlink -f "$0")")
export FILES="Log.txt wq.csv"
"$sdir/../Scripts/Run_case.sh" serial "$@" || exit 1

python3 Check_wqbound.py closure result || exit 1
python3 Check_wqbound.py paths result || exit 1
python3 Check_wqbound.py inflow result || exit 1

rm -rf result_rev
./encflow param_rev.txt > Screen_rev.log 2>&1 || { echo "ERROR: param_rev run failed" >&2; exit 1; }
python3 Check_wqbound.py closure result_rev || exit 1
python3 Check_wqbound.py reverse result_rev || exit 1

rm -rf result_map
./encflow param_map.txt > Screen_map.log 2>&1 || { echo "ERROR: param_map run failed" >&2; exit 1; }
python3 Check_wqbound.py closure result_map || exit 1
python3 Check_wqbound.py map result_map || exit 1

"$sdir/restart_check.sh" ./encflow || exit 1
python3 Check_wqbound.py inflow_series result_ser_all || exit 1

echo "=== wqbound verification PASS ==="
