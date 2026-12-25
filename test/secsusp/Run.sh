#!/bin/bash
# secsusp: 浮遊砂の二次流の輸送(susp_secflow)・二次流の飽和(sec_sat)・体積濃度の上限(susp_cmax)の検定(逐次実行。8 構成)
#   ./Run.sh
# 合否は Check_secsusp.py。実行後の save_*/ は save_*_serial/ にも複製する
# (Run_MPI.sh のバイト比較用)

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_init.py" mask > mask.txt
python3 "$sdir/make_init.py" h > hinit.txt

set -o pipefail
: > Screen.log
for c in on ccw off ck sat cap onf satf; do
    ./encflow param_$c.txt | tee -a Screen.log || exit 1
done
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_secsusp.py" || rc=1
for c in on ccw off ck sat cap onf satf; do
    rm -rf save_${c}_serial && cp -r save_$c save_${c}_serial
done

if [ $rc -eq 0 ]; then
    echo "=== secsusp verification PASS ==="
else
    echo "=== secsusp verification FAIL ===" >&2
fi
exit $rc
