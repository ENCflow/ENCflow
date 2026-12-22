#!/bin/bash
# overfall: 格子の段を越える・落ちる流れの検定(逐次実行。steps・oblique・rough・valley × f_overfall = 0・1 と fine の
# 9 構成)
#   ./Run.sh
# 合否は Check_overfall.py(f_overfall = 1 を判定し、0 と比べる)。実行後の save_*/ は save_*_serial/ にも
# 複製する(Run_MPI.sh のバイト比較用)

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_overfall.py" || exit 1

configs="steps_ov0 steps_ov1 oblique_ov0 oblique_ov1 rough_ov0 rough_ov1 fine valley_ov0 valley_ov1"
set -o pipefail
: > Screen.log
for c in $configs; do
    ./encflow param_$c.txt | tee -a Screen.log || exit 1
done
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_overfall.py" || rc=1
for c in $configs; do
    rm -rf save_${c}_serial && cp -r save_$c save_${c}_serial
done

if [ $rc -eq 0 ]; then
    echo "=== overfall verification PASS ==="
else
    echo "=== overfall verification FAIL ===" >&2
fi
exit $rc
