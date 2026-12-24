#!/bin/bash
# gwwidth: 逐次実行 + 回帰テスト(地下⇔地表の水の受け渡しの体積換算。§26.1)
#   ./Run.sh [-u]
# param.txt(湧出 + 水質)の Log.txt・wq.csv を reference と比較したあと、
# reference 非依存の検定を行う:
#   param.txt        総水量の保存・雨の総量との一致・濃度 1 mg/L(全ての分布)・水質の台帳
#   param_nowidth.txt 河道幅なしの対照: 総水量の保存と param.txt との最終総水量の一致・濃度
#   param_gwc.txt    管路層の流入・噴出・吐口: 総水量の保存・雨の総量との一致・濃度・台帳
#   param_evap.txt   蒸発散(§27.1): 蒸発散 = PET × 面積 × 時間・総水量 + 蒸発散 = 雨・台帳
#   param_pond.txt   河道幅のセルのため池(§218): param_evap.txt と同じ項目と、最終総水量の一致
sdir=$(dirname "$(readlink -f "$0")")
export FILES="Log.txt wq.csv"
"$sdir/../Scripts/Run_case.sh" serial "$@" || exit 1

AREA=9600              # 有効セルの総面積 (m2) = 12 × 8 セル × 100 m2
python3 Check_gwwidth.py conserve result || exit 1
python3 Check_gwwidth.py rain result $AREA || exit 1
python3 Check_gwwidth.py conc result || exit 1
python3 Check_gwwidth.py ledger result || exit 1

rm -rf result_nowidth result_gwc result_evap result_pond
./encflow param_nowidth.txt > Screen_nowidth.log 2>&1 || { echo "ERROR: param_nowidth run failed" >&2; exit 1; }
python3 Check_gwwidth.py conserve result_nowidth || exit 1
python3 Check_gwwidth.py match result result_nowidth || exit 1
python3 Check_gwwidth.py conc result_nowidth || exit 1

./encflow param_gwc.txt > Screen_gwc.log 2>&1 || { echo "ERROR: param_gwc run failed" >&2; exit 1; }
python3 Check_gwwidth.py conserve result_gwc || exit 1
python3 Check_gwwidth.py rain result_gwc $AREA || exit 1
python3 Check_gwwidth.py conc result_gwc || exit 1
python3 Check_gwwidth.py ledger result_gwc || exit 1

PET=48                 # param_evap.txt・param_pond.txt の evap0 (mm/day)
./encflow param_evap.txt > Screen_evap.log 2>&1 || { echo "ERROR: param_evap run failed" >&2; exit 1; }
python3 Check_gwwidth.py evap result_evap $AREA $PET || exit 1
python3 Check_gwwidth.py evbal result_evap $AREA || exit 1
python3 Check_gwwidth.py ledger result_evap || exit 1

./encflow param_pond.txt > Screen_pond.log 2>&1 || { echo "ERROR: param_pond run failed" >&2; exit 1; }
python3 Check_gwwidth.py match result_pond result_evap || exit 1
python3 Check_gwwidth.py evap result_pond $AREA $PET || exit 1
python3 Check_gwwidth.py evbal result_pond $AREA || exit 1
python3 Check_gwwidth.py ledger result_pond || exit 1

echo "=== gwwidth verification PASS ==="
