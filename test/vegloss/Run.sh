#!/bin/bash
# vegloss: 木の流出と倒伏(fn_vegloss)の検定(逐次実行。5 構成+再開 2+停止 9)
#   ./Run.sh
# 1. 水路の構成 moment・moment0・scour・turb と、地盤の沈下 sub を回し、Check_vegloss.py で判定する
#    (構成は互いに独立なので、コアの数だけ 1 スレッドで同時に回す)
# 2. scour を半分の時刻で保存し、そこから再開した結果が、通しの計算とバイト単位で同じことを確かめる
# 3. 止まるべき設定(sub を元に sed で作る)が、理由の文を出して開始時に止まることを確かめる
# 実行後の save_*/ は save_*_serial/ にも複製する(Run_MPI.sh のバイト比較用)

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1
export OMP_NUM_THREADS=1
CASES="moment moment0 scour turb sub"

python3 "$sdir/make_init.py" || exit 1

run1() {   # run1 <構成>
    rm -rf "result_$1"
    [ "$1" = rt2 ] || rm -rf "save_$1"
    ./encflow "param_$1.txt" > "Screen_$1.log" 2>&1 || { echo "ERROR: param_$1.txt run failed (see Screen_$1.log)" >&2; return 1; }
}
export -f run1
echo "running $(echo $CASES | wc -w) configurations"
echo $CASES | tr ' ' '\n' | xargs -P "$(nproc)" -I{} bash -c 'run1 {}' || exit 1

rc=0
python3 "$sdir/Check_vegloss.py" || rc=1
for c in $CASES; do
    rm -rf "save_${c}_serial" && cp -r "save_$c" "save_${c}_serial"
done

# 再開: 前半(0 → 2 時間)を save_rt へ保存し、続き(2 → 4 時間)を save_rt から始める
rm -rf save_rt
sed -e "s/^  tt = 14400/  tt = 7200/" -e "s/'result_scour'/'result_rt1'/" -e "s/'save_scour'/'save_rt'/" param_scour.txt > param_rt1.txt
sed -e "s/^  f_state_save = 1/  f_state_save = 1, f_state_restore = 1/" -e "s/'result_scour'/'result_rt2'/" \
    -e "s/'save_scour'/'save_rt'/" param_scour.txt > param_rt2.txt
run1 rt1 && run1 rt2 || exit 1
for f in state.dat swflow_enc.dat vegloss.dat driftwood.dat; do
    if cmp -s "save_rt/$f" "save_scour/$f"; then
        echo "PASS: restart continuation: $f is bit-identical to the straight run"
    else
        echo "FAIL: restart continuation differs from the straight run: $f" >&2
        rc=1
    fi
done

stopcheck() {   # stopcheck <番号> <sed の置換> <停止の文言> <説明>
    sed -e "$2" -e "s/'result_sub'/'result_bad$1'/" -e "s/'save_sub'/'save_bad$1'/" param_sub.txt > "param_bad$1.txt"
    if ./encflow "param_bad$1.txt" > "Screen_bad$1.log" 2>&1; then
        echo "FAIL: $4 did not stop" >&2
        rc=1
    elif grep -q "$3" "Screen_bad$1.log"; then
        echo "PASS: $4 stops"
    else
        echo "FAIL: $4 stopped for another reason (see Screen_bad$1.log)" >&2
        rc=1
    fi
}
stopcheck 1 '/^  fn_vegdrag1/d' "requires the drag of the trees" "fn_vegloss without fn_vegdrag1"
stopcheck 2 '/^  vl_droot/d; /^  vl_mcrit/d; /^  vl_ntree/d' "give the overturning moment of a tree" "neither root strength nor root depth"
stopcheck 3 '/^  vl_ntree/d' "requires the number of trees per m2" "a root strength without the number of trees"
stopcheck 4 "s/^  vl_droot = 0.3/  vl_droot = 0.3, fn_vl_droot = 'neg.txt'/" "specify either vl_droot" "both a uniform value and a map"
stopcheck 5 "s/^  vl_droot = 0.3/  fn_vl_droot = 'neg.txt'/" "fn_vl_droot must be >= 0" "a negative value in fn_vl_droot"
stopcheck 6 "s/^  vl_droot = 0.3/  vl_droot = 0.3, vl_resid = 1.2/" "vl_resid must be in" "vl_resid = 1.2"
stopcheck 7 "s/^  vl_droot = 0.3/  fn_vl_droot = 'zero.txt'/; /^  vl_mcrit/d; /^  vl_ntree/d" "no land cell has both the drag of trees" "a root depth of 0 everywhere"
stopcheck 8 "s/^  f_gridsystem = 0/  f_gridsystem = 1/; s/^  fn_bedmotion = '-'/  fn_bedmotion = ''/" "ENC grid only" "the staggered grid"
stopcheck 9 "s/^  fn_vegloss = '-'/  fn_vegloss = ''/" "f_out_vgs requires the tree-loss module" "f_out_vgs without fn_vegloss"

if [ $rc -eq 0 ]; then
    echo "=== vegloss verification PASS ==="
else
    echo "=== vegloss verification FAIL ===" >&2
fi
exit $rc
