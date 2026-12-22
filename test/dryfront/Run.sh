#!/bin/bash
# dryfront: 乾いた水平な床のダム崩壊の検定(逐次実行。3 つの幾何 × f_front_velocity = 0・1 の 6 構成)
#   ./Run.sh
# 合否は Check_dryfront.py(f_front_velocity = 1 を判定し、0 は参考に表示する)。実行後の save_*/ は
# save_*_serial/ にも複製する(Run_MPI.sh のバイト比較用)

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_init.py" || exit 1

configs="axis_fv0 axis_fv1 diag_fv0 diag_fv1 circle_fv0 circle_fv1"
set -o pipefail
: > Screen.log
for c in $configs; do
    ./encflow param_$c.txt | tee -a Screen.log || exit 1
done
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_dryfront.py" || rc=1
for c in $configs; do
    rm -rf save_${c}_serial && cp -r save_$c save_${c}_serial
done

if [ $rc -eq 0 ]; then
    echo "=== dryfront verification PASS ==="
else
    echo "=== dryfront verification FAIL ===" >&2
fi
exit $rc
