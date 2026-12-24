#!/bin/bash
# vegturb: 幹の後流の乱れが砂に足すせん断(fn_vegturb)の検定(逐次実行。7 構成)
#   ./Run.sh
# 1. 等流の水路 ik・vr・mx・bl・mb と、四方が壁の池 box・cons を回し、Check_vegturb.py で判定する
#    (構成は互いに独立なので、コアの数だけ 1 スレッドで同時に回す)
# 2. 止まるべき設定(cons を元に sed で作る)が、理由の文を出して開始時に止まることを確かめる
# 実行後の save_*/ は save_*_serial/ にも複製する(Run_MPI.sh のバイト比較用)

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1
CASES="ik vr mx bl mb box cons"

python3 "$sdir/make_init.py" || exit 1

run1() {   # run1 <構成>
    rm -rf "result_$1" "save_$1"
    ./encflow "param_$1.txt" > "Screen_$1.log" 2>&1 || { echo "ERROR: param_$1.txt run failed (see Screen_$1.log)" >&2; return 1; }
}
export -f run1
echo "running $(echo $CASES | wc -w) configurations"
echo $CASES | tr ' ' '\n' | OMP_NUM_THREADS=1 xargs -P "$(nproc)" -I{} bash -c 'run1 {}' || exit 1

rc=0
python3 "$sdir/Check_vegturb.py" || rc=1
for c in $CASES; do
    rm -rf "save_${c}_serial" && cp -r "save_$c" "save_${c}_serial"
done

stopcheck() {   # stopcheck <構成> <sed の置換> <停止の文言> <説明>
    sed -e "$2" -e "s/'result_cons'/'result_$1'/" -e "s/'save_cons'/'save_$1'/" param_cons.txt > "param_$1.txt"
    if ./encflow "param_$1.txt" > "Screen_$1.log" 2>&1; then
        echo "FAIL: $4 did not stop" >&2
        rc=1
    elif grep -q "$3" "Screen_$1.log"; then
        echo "PASS: $4 stops"
    else
        echo "FAIL: $4 stopped for another reason (see Screen_$1.log)" >&2
        rc=1
    fi
}
sed '20s/^[^ ]*/-0.01/' ctbox.txt > ctbad.txt
stopcheck bad1 's/^  f_fluvial = 1/  f_creep = 1, creep_d = 1.0e-6/; s/^  f_suspend = 1/  f_suspend = 0/; s/^  sed_rn = 0.012//' \
          "fn_vegturb requires f_fluvial=1 or f_suspend=1" "fn_vegturb without bedload or suspended load"
stopcheck bad2 's/^  f_fluvial = 1/  f_fluvial = 1, f_taupart = 2/; s/^  sed_rn = 0.012//' \
          "fn_vegturb cannot be combined with f_taupart = 2" "fn_vegturb with f_taupart = 2"
stopcheck bad3 's/^  f_fluvial = 1/  f_fluvial = 1, f_wfsed = 1/' "fn_vegturb cannot be combined with f_wfsed" "fn_vegturb with f_wfsed = 1"
stopcheck bad4 "s/'ctbox.txt'/'ctbad.txt'/" "fn_vegturb must be >= 0" "a negative value in fn_vegturb"

if [ $rc -eq 0 ]; then
    echo "=== vegturb verification PASS ==="
else
    echo "=== vegturb verification FAIL ===" >&2
fi
exit $rc
