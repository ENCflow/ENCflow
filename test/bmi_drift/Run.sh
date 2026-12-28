#!/bin/bash
# bmi_drift: 四角い物体と船の漂流の見本(bmi/python/drift_bodies.py・drift_ships.py)を理論値と比べる
#   ./Run.sh
#
#   1. bmi/ をビルド(libencflow_bmi.so)
#   2. ./encflow param.txt — BMI を使わない計算(判定 B2 の比べる相手。result/)
#   3. python3 Check_bmi_drift.py — 箱。判定 A1〜A9(流れを式で与える)と B1〜B6(BMI で ENCflow とつなぐ)
#      python3 Check_ships.py — 船と係留索。判定 C1〜C9(流れを式で与える)と D1・D2(BMI で ENCflow とつなぐ)、風と多数回の
#                               計算の E1〜E4
#   設定は param.txt の dir_result だけを変えた wrk_param_oneway.txt・wrk_param_work.txt・wrk_param_ships.txt(result_*/)。
#   逐次のみ(Python 用の共有ライブラリは逐次ビルド)。
cd "$(dirname "$0")" || exit 1
../Scripts/Check_mode.sh serial || exit 1
make -s -C ../../bmi || exit 1
rm -rf result result_* wrk_* Screen_*.log
for k in oneway work ships; do
    sed "s/dir_result = 'result'/dir_result = 'result_$k'/" param.txt > wrk_param_$k.txt
done
./encflow param.txt > Screen_encflow.log 2>&1 \
    || { echo "=== bmi_drift FAIL (encflow) ==="; tail -5 Screen_encflow.log; exit 1; }
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-2}                       # 2 つを同時に回すので、スレッドを分ける(多すぎると遅くなる)
python3 -u Check_bmi_drift.py > Screen_check.log 2>&1 & p=$!      # 2 つは別のファイルを使う
python3 -u Check_ships.py > Screen_ships.log 2>&1; ships=$?
wait $p; boxes=$?
grep -hE "^(PASS|FAIL|===|Traceback|[A-Za-z]*Error)" Screen_check.log Screen_ships.log
if [ $boxes -ne 0 ] || [ $ships -ne 0 ]; then
    echo "=== bmi_drift FAIL (See Screen_check.log and Screen_ships.log) ==="; exit 1
fi
echo "=== bmi_drift PASS ==="
