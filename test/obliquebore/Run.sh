#!/bin/bash
# obliquebore: 格子に斜めに進む段波と、斜めの跳水の検定(逐次実行。developer.md §252)
#   ./Run.sh
# 29 構成(make_obliquebore.py の CASES)を計算して、Check_obliquebore.py が、Stoker の解に一様な流速を足した解と比べる。
# f_advection_diagonal = 1 の 15 構成を判定し、既定(0)の 14 構成は誤差を表示する。reference は持たない。
# 結果は result_serial/ にも複製する(Run_MPI.sh のバイト比較用)
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_obliquebore.py" || exit 1
cases=$(python3 -B -c "import make_obliquebore as M; print(*M.CASES)") || exit 1
for c in $cases; do
    rm -rf result_$c
    ./encflow p_$c.txt > Screen_$c.log 2>&1 \
        || { echo "ERROR: p_$c.txt run failed (see Screen_$c.log)" >&2; exit 1; }
done
python3 "$sdir/Check_obliquebore.py" || exit 1

rm -rf result_serial && mkdir result_serial
for c in $cases; do cp -r result_$c result_serial/$c; done
echo "=== obliquebore verification PASS ==="
