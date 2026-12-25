#!/bin/bash
# suspbeta: 沈降の係数を濃度の鉛直分布から求める浮遊砂(f_suspbeta)・砂粒の粗度(sed_rn)・van Rijn の巻き上げ関数
#   (f_esform = 3)・川の流砂量の式の平衡濃度(f_esform = 4)の検定(逐次実行。14 構成)
#   ./Run.sh
# 1. 等流の水路 bp・lo・hi・rn・mix・vr・vm・rv・rvm、閉じた箱 cons、池 pool_rn・pool_tf・pmix_rn・pmix_tf を回し、Check_suspbeta.py で判定する
#    (構成は互いに独立なので、コアの数だけ 1 スレッドで同時に回す)
# 2. 止まるべき設定(cons を元に sed で作る)が、理由の文を出して開始時に止まることを確かめる
# 実行後の save_*/ は save_*_serial/ にも複製する(Run_MPI.sh のバイト比較用)

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1
CASES="bp lo hi rn mix vr vm rv rvm cons pool_rn pool_tf pmix_rn pmix_tf"

python3 "$sdir/make_init.py" z > zinit.txt
python3 "$sdir/make_init.py" h > hinit.txt
python3 "$sdir/make_init.py" n > rn.txt
python3 "$sdir/make_init.py" pz > zpool.txt
python3 "$sdir/make_init.py" ph > hpool.txt

run1() {   # run1 <構成>
    rm -rf "result_$1" "save_$1"
    ./encflow "param_$1.txt" > "Screen_$1.log" 2>&1 || { echo "ERROR: param_$1.txt run failed (see Screen_$1.log)" >&2; return 1; }
}
export -f run1
echo "running $(echo $CASES | wc -w) configurations"
echo $CASES | tr ' ' '\n' | OMP_NUM_THREADS=1 xargs -P "$(nproc)" -I{} bash -c 'run1 {}' || exit 1

rc=0
python3 "$sdir/Check_suspbeta.py" || rc=1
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
stopcheck bad1 's/^  f_suspbeta = 1/  f_suspbeta = 1, susp_beta = 2.0/' "cannot be combined with susp_beta" "f_suspbeta = 1 with susp_beta /= 1"
stopcheck bad2 's/^  f_suspend = 1/  f_fluvial = 1/' "f_suspbeta=1 requires f_suspend=1" "f_suspbeta = 1 without suspended load"
stopcheck bad3 's/^  sed_rn = 0.012/  sed_rn = 0.012, f_fluvial = 1, fluv_taufac = 0.5/' "the shear would be partitioned twice" \
          "sed_rn with fluv_taufac /= 1"
stopcheck bad4 's/^  sed_rn = 0.012/  sed_rn = 0.012, f_fluvial = 1, f_taupart = 1/' "the shear would be partitioned twice" \
          "sed_rn with f_taupart"
stopcheck bad5 's/^  sed_rn = 0.012/  sed_rn = -0.012/' "sed_rn must be >= 0" "a negative sed_rn"
stopcheck bad6 's/^  f_esform = 2/  f_esform = 5/' "f_esform must be 1" "an unknown f_esform"
stopcheck bad7 's/^  f_esform = 2/  f_esform = 3, susp_esa = -1.0/' "f_esform=3 requires susp_esa > 0" "f_esform = 3 with a negative susp_esa"
stopcheck bad8 's/^  f_esform = 2/  f_esform = 4, susp_esa = -1.0/' "f_esform=4 requires susp_esa > 0" "f_esform = 4 with a negative susp_esa"

if [ $rc -eq 0 ]; then
    echo "=== suspbeta verification PASS ==="
else
    echo "=== suspbeta verification FAIL ===" >&2
fi
exit $rc
