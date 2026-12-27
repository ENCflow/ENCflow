#!/bin/bash
# bmi_drift: 四角い物体の漂流の見本(bmi/python/drift_bodies.py)を理論値と比べる
#   ./Run.sh
#
#   1. bmi/ をビルド(libencflow_bmi.so)
#   2. ./encflow param.txt — BMI を使わない計算(判定 B2 の比べる相手。result/)
#   3. python3 Check_bmi_drift.py — 判定 A1〜A9(流れを式で与える)と B1〜B6(BMI で ENCflow とつなぐ)
#   設定は param.txt の dir_result だけを変えた wrk_param_oneway.txt(result_oneway/)と wrk_param_work.txt(result_work/)。
#   逐次のみ(Python 用の共有ライブラリは逐次ビルド)。
cd "$(dirname "$0")" || exit 1
../Scripts/Check_mode.sh serial || exit 1
make -s -C ../../bmi || exit 1
rm -rf result result_* wrk_* Screen_*.log
for k in oneway work; do
    sed "s/dir_result = 'result'/dir_result = 'result_$k'/" param.txt > wrk_param_$k.txt
done
./encflow param.txt > Screen_encflow.log 2>&1 \
    || { echo "=== bmi_drift FAIL (encflow) ==="; tail -5 Screen_encflow.log; exit 1; }
python3 -u Check_bmi_drift.py > Screen_check.log 2>&1; status=$?
grep -E "^(PASS|FAIL|===|Traceback|[A-Za-z]*Error)" Screen_check.log
if [ $status -ne 0 ]; then
    echo "=== bmi_drift FAIL (Check_bmi_drift.py. See Screen_check.log) ==="; exit 1
fi
echo "=== bmi_drift PASS ==="
