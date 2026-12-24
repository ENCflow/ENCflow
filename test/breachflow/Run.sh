#!/bin/bash
# breachflow: 全壊した破堤口の流れと土砂の検定(逐次実行。free・sub × f_br_flow = 1・0、運動波の kin、pass × 堤防の
# 有無、edge × 堤防の向き 2、plan × 解像堤防・f_br_flow = 1・0 の 12 構成)
#   ./Run.sh
# 合否は Check_breachflow.py(f_br_flow = 1 を判定し、0 と比べる)。実行後の save_*/ は save_*_serial/ にも
# 複製する(Run_MPI.sh のバイト比較用)

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_breachflow.py" || exit 1

configs="free_f1 free_f0 sub_f1 sub_f0 kin pass_wall pass_none edge_ns edge_we plan_levee plan_f1 plan_f0"
set -o pipefail
: > Screen.log
for c in $configs; do
    ./encflow param_$c.txt | tee -a Screen.log || exit 1
done
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_breachflow.py" || rc=1
for c in $configs; do
    rm -rf save_${c}_serial && cp -r save_$c save_${c}_serial
done

if [ $rc -eq 0 ]; then
    echo "=== breachflow verification PASS ==="
else
    echo "=== breachflow verification FAIL ===" >&2
fi
exit $rc
