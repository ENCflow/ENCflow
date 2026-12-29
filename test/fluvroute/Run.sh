#!/bin/bash
# fluvroute: 掃流砂を辺の水の流量に沿って配る fluv_route の検定(逐次実行。developer.md §152.3・§152.8)
#   ./Run.sh
# 合否は Check_fluvroute.py。save_* は save_*_serial にも複製(Run_MPI.sh の比較用)

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

for k in uni cross step para; do
    python3 "$sdir/make_init.py" z $k > z_$k.txt
    python3 "$sdir/make_init.py" sd $k > sd_$k.txt
    python3 "$sdir/make_init.py" inflow $k > inflow_$k.txt
done
for k in step para; do
    python3 "$sdir/make_init.py" h $k > h_$k.txt
    python3 "$sdir/make_init.py" bc $k > bc_$k.txt
done
python3 "$sdir/make_init.py" mask para > mask_para.txt
for w in z sd h mask rw width bc; do python3 "$sdir/make_init.py" $w steep > ${w}_steep.txt; done
python3 "$sdir/make_init.py" z box > z_box.txt
python3 "$sdir/make_init.py" sd box > sd_box.txt
python3 "$sdir/make_init.py" h box > h_box.txt

CASES="uni0 uni1 cross0 cross1 box1 step0 step1 para0 para1 steep1 steepm1 steep0 steepm0"
set -o pipefail
for c in $CASES; do
    ./encflow param_$c.txt 2>&1 | tee Screen_$c.log | tee -a Screen.log || exit 1
done
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_fluvroute.py" || rc=1
for c in $CASES; do rm -rf save_${c}_serial && cp -r save_$c save_${c}_serial; done

if [ $rc -eq 0 ]; then
    echo "=== fluvroute verification PASS ==="
else
    echo "=== fluvroute verification FAIL ===" >&2
fi
exit $rc
