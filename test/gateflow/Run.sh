#!/bin/bash
# gateflow: 壁の口(門・破堤口・建物の間)を通る流れの検定(逐次実行。gate・oblique・height・vwall・plain ×
# f_opening_dynamic = 4・3 の 10 構成)
#   ./Run.sh
# 合否は Check_gateflow.py(f_opening_dynamic = 4 を判定し、既定の 3 と比べる)。実行後の save_*/ は
# save_*_serial/ にも複製する(Run_MPI.sh のバイト比較用)

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_gateflow.py" || exit 1

configs="gate_v4 gate_v3 oblique_v4 oblique_v3 height_v4 height_v3 vwall_v4 vwall_v3 plain_v4 plain_v3"
set -o pipefail
: > Screen.log
for c in $configs; do
    ./encflow param_$c.txt | tee -a Screen.log || exit 1
done
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_gateflow.py" || rc=1
for c in $configs; do
    rm -rf save_${c}_serial && cp -r save_$c save_${c}_serial
done

if [ $rc -eq 0 ]; then
    echo "=== gateflow verification PASS ==="
else
    echo "=== gateflow verification FAIL ===" >&2
fi
exit $rc
