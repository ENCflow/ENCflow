#!/bin/bash
# evapdry: 逐次実行 + 回帰テスト(土の乾き具合で抑える地下水の段の蒸発散。§27.2)
#   ./Run.sh [-u]
# param.txt の Log.txt・evap.csv を reference と比較したあと、reference 非依存の
# 検定を行う:
#   param.txt    evap_hglim = 0.02 m: 地下の貯留が解析解(線形 → 指数減衰)に一致・
#                総水量 + 蒸発散 = 雨・水質の台帳・雨の物質が水のない地表に残らない
#   param_b.txt  evap_hglim = 0.1 m(雨の後の貯留より大きい): はじめから指数減衰
#   param_c.txt  evap_hglim なし: 速さ PET で線形に 0 まで(従来のあるだけ引く)
#   param_nogw1.txt → param_nogw2.txt  1.5 時間で保存し、fn_gwflow を外して再開する: 開始時に
#                警告し、地下の貯留 hg は変わらず、蒸発散を hg から引かない(判定 6。§192.2)
sdir=$(dirname "$(readlink -f "$0")")
export FILES="Log.txt evap.csv"
"$sdir/../Scripts/Run_case.sh" serial "$@" || exit 1

AREA=10000             # 有効セルの総面積 (m2) = 10 × 10 セル × 100 m2
PET=48                 # evap0 (mm/day)
python3 Check_evapdry.py decay result $PET 0.02 || exit 1
python3 Check_evapdry.py evbal result $AREA || exit 1
python3 Check_evapdry.py ledger result || exit 1
python3 Check_evapdry.py surface result || exit 1

rm -rf result_b result_c
./encflow param_b.txt > Screen_b.log 2>&1 || { echo "ERROR: param_b run failed" >&2; exit 1; }
python3 Check_evapdry.py decay result_b $PET 0.1 || exit 1
python3 Check_evapdry.py evbal result_b $AREA || exit 1

./encflow param_c.txt > Screen_c.log 2>&1 || { echo "ERROR: param_c run failed" >&2; exit 1; }
python3 Check_evapdry.py decay result_c $PET 0 || exit 1
python3 Check_evapdry.py evbal result_c $AREA || exit 1

rm -rf save_nogw result_nogw1 result_nogw2
./encflow param_nogw1.txt > Screen_nogw1.log 2>&1 || { echo "ERROR: param_nogw1 run failed" >&2; exit 1; }
./encflow param_nogw2.txt > Screen_nogw2.log 2>&1 || { echo "ERROR: param_nogw2 run failed" >&2; exit 1; }
if grep -q "WARNING: gwflow: the restored state holds groundwater storage .* but fn_gwflow is not given" Screen_nogw2.log; then
    echo "PASS: param_nogw2 warns that the restored groundwater storage stays unchanged"
else
    echo "FAIL: param_nogw2 did not warn about the restored groundwater storage (see Screen_nogw2.log)" >&2
    exit 1
fi
python3 Check_evapdry.py nogw result_nogw2 || exit 1

echo "=== evapdry verification PASS ==="
