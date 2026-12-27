#!/bin/bash
# rectcell: 正方形でないセル(Δx ≠ Δy)の移流項の検定(逐次実行。developer.md §246・§257.2)
#   ./Run.sh
# 21 構成(make_rectcell.py の CASES)を計算して、Check_rectcell.py が、ダム破壊の 2 つの解、列ごとのマニングの式、一様な
# 流れ、不等流の水深で判定する。reference は持たない。結果は result_serial/ にも複製する(Run_MPI.sh のバイト比較用)
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_rectcell.py" || exit 1
cases=$(python3 -B -c "import make_rectcell as M; print(*M.CASES)") || exit 1
for c in $cases; do
    rm -rf result_$c
    ./encflow p_$c.txt > Screen_$c.log 2>&1 \
        || { echo "ERROR: p_$c.txt run failed (see Screen_$c.log)" >&2; exit 1; }
done
python3 "$sdir/Check_rectcell.py" || exit 1

rm -rf result_serial && mkdir result_serial
for c in $cases; do cp -r result_$c result_serial/$c; done
echo "=== rectcell verification PASS ==="
