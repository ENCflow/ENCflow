#!/bin/bash
# coastal_drain: 硬い変種(gwc_slot_sy=0.002 → サブサイクル N=2)の逐次実行
#   ./Run_stiff.sh
# reference は持たない。Check_coastal_drain.py が管路の解析の平衡(全管路セルの
# hgc = cap + (0.5 − (−0.8))·slot_sy = 0.1026)を判定する(判定 2)。np の一致は手で確かめる
sdir=$(dirname "$(readlink -f "$0")")
set -o pipefail
time ./encflow param_stiff.txt | tee Screen_stiff.log || exit 1
set +o pipefail
python3 "$sdir/Check_coastal_drain.py" param_stiff.txt || exit 1
