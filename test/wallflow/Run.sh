#!/bin/bash
# wallflow: 仮想壁面(堤防・海岸堤防・畦畔)を越える流量・流速と壁の長さの検定(逐次実行。17 構成)
#   ./Run.sh
# 合否は Check_wallflow.py(f_wall_length = 1 を判定し、0 と比べる)と restart_check.sh(途中で保存して再開した計算が、
# 通しの計算とビット一致するか)。実行後の save_*/ は save_*_serial/ にも複製する(Run_MPI.sh のバイト比較用)

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_wallflow.py" || exit 1

configs="over_wl1 over_wl0 over_r0 over_rect over_flap hold_wl1 hold_wl0
         drain_flap_wl1 drain_flap_wl0 drain_pump_wl1 edge_ns edge_we edge_wl0 flow_ns flow_we
         restart_breach restart_sect"
set -o pipefail
: > Screen.log
for c in $configs; do
    ./encflow param_$c.txt | tee -a Screen.log || exit 1
done
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_wallflow.py" || rc=1
"$sdir/restart_check.sh" ./encflow || rc=1
for c in $configs; do
    rm -rf save_${c}_serial && cp -r save_$c save_${c}_serial
done

if [ $rc -eq 0 ]; then
    echo "=== wallflow verification PASS ==="
else
    echo "=== wallflow verification FAIL ===" >&2
fi
exit $rc
