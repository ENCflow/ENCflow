#!/bin/bash
# vegdrag: 樹木・樹林の抵抗の検定(逐次実行。8 構成)
#   ./Run.sh
# 合否は Check_vegdrag.py。実行後の save_*/ は save_*_serial/ にも複製する
# (Run_MPI.sh のバイト比較用)

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_init.py" || exit 1

configs="emergent layers baptist s1 porous house belt beltfine"
set -o pipefail
: > Screen.log
for c in $configs; do
    ./encflow param_$c.txt | tee -a Screen.log || exit 1
done
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_vegdrag.py" || rc=1
for c in $configs; do
    rm -rf save_${c}_serial && cp -r save_$c save_${c}_serial
done

if [ $rc -eq 0 ]; then
    echo "=== vegdrag verification PASS ==="
else
    echo "=== vegdrag verification FAIL ===" >&2
fi
exit $rc
