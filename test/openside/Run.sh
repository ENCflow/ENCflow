#!/bin/bash
# openside: 開いた辺と格子の枠の検定(逐次実行。developer.md §256)
#   ./Run.sh
# 19 構成(make_openside.py の CASES)を計算して、Check_openside.py が、変わらないはずの水・同じになるはずの流れ・水の量で
# 判定する。続けて、1 セルだけの格子の区間流入が、開始時に止まることを確かめる。reference は持たない。結果は result_serial/ にも
# 複製する(Run_MPI.sh のバイト比較用)
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}   # 小さな格子なので 1 スレッドで十分

python3 "$sdir/make_openside.py" || exit 1
cases=$(python3 -B -c "import make_openside as M; print(*M.CASES)") || exit 1
for c in $cases; do
    rm -rf result_$c
    ./encflow p_$c.txt > Screen_$c.log 2>&1 \
        || { echo "ERROR: p_$c.txt run failed (see Screen_$c.log)" >&2; exit 1; }
done
python3 "$sdir/Check_openside.py" || exit 1

# 流入する水の行き先のない格子(1 セルだけ): 0 でない終了コードと、止まるときの文の両方を確かめる
sed -e "s/^  nx = 20 /  nx = 1 /; s/'result_line_x'/'result_stop'/" p_line_x.txt > p_wrk_stop.txt
msg="list_bound_inflow: segment 1 has no cell with a valid neighbour"
if ./encflow p_wrk_stop.txt > Screen_stop.log 2>&1; then
    echo "  FAIL the grid of one cell ran to the end; it must stop: $msg" >&2; exit 1
fi
grep -qF "ERROR: $msg" Screen_stop.log \
    || { echo "  FAIL the grid of one cell stopped without the message: $msg (see Screen_stop.log)" >&2; exit 1; }
echo "  ok   a grid of one cell with a section inflow stops: $msg"
rm -rf result_stop p_wrk_stop.txt

rm -rf result_serial save_serial && mkdir result_serial save_serial
for c in $cases; do
    cp -r result_$c result_serial/$c
    [ ! -d save_$c ] || cp -r save_$c save_serial/$c
done
echo "=== openside verification PASS ==="
