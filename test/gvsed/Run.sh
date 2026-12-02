#!/bin/bash
# gvsed: 家屋の空隙率(fn_gv)のセルで、流れと河床の土砂のやり取りと地表と地下の水の受け渡しが固体と水の総量を保つことの検定
#   (逐次実行。developer.md §148.4・§148.7)
#   ./Run.sh
# 合否は Check_gvsed.py(構成 su・db・mix・msu・gw・dbgw)。save_<構成> は save_<構成>_serial にも複製する
# (Run_MPI.sh のバイト比較用)

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_init.py" || exit 1
rc=0
for c in su db mix msu gw dbgw; do
    rm -rf result_$c save_$c
    set -o pipefail
    ./encflow param_$c.txt 2>&1 | tee screen_$c.log || exit 1
    set +o pipefail
    echo ""
    python3 "$sdir/Check_gvsed.py" $c || rc=1
    rm -rf save_${c}_serial && cp -r save_$c save_${c}_serial
done

if [ $rc -eq 0 ]; then
    echo "=== gvsed verification PASS ==="
else
    echo "=== gvsed verification FAIL ===" >&2
fi
exit $rc
