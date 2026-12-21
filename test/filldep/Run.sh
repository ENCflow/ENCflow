#!/bin/bash
# filldep: 逐次実行 + 検定(窪地充填 f_fill_depres の越流点の水位と排水口の規則。developer.md §179)
#   ./Run.sh
# reference は持たない(合否は Check_filldep.py の検定):
#   basin     param_basin.txt          f_fill_depres = 1。切れ目のある池・計算の外と格子の端に接する窪地・海
#   channel   param_channel.txt        f_fill_depres = 1。排水口まで 6900 セルの長い水路
#   river     param_river.txt          f_fill_depres = 1。海のない川が東の格子の端から出ていく
#   river_s   wrk_param_river_s.txt    river の転置(南の端から出ていく)
#   river2/3  wrk_param_river2/3.txt   f_fill_depres = 2・3(河道だけ)
#   noout     wrk_param_noout.txt      f_fill_depres = 2 で排水口に届かない川 → 止まることを確かめる
# 入力と派生の設定(data_filldep/・wrk_param_*.txt)は make_input.py が毎回書く。結果は *_serial/ に複製する
# (Run_MPI.sh の比較用)
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" serial || exit 1
python3 "$sdir/make_input.py" || exit 1

run() {   # run <param> <ログ>
    ./encflow "$1" > "$2" 2>&1 || { echo "ERROR: $1 run failed (see $2)" >&2; exit 1; }
}
CASES="basin channel river river_s river2 river3"
for c in $CASES noout; do rm -rf result_$c; done
run param_basin.txt Screen_basin.log
run param_channel.txt Screen_channel.log
run param_river.txt Screen_river.log
for c in river_s river2 river3; do
    run wrk_param_$c.txt Screen_$c.log
done
./encflow wrk_param_noout.txt > Screen_noout.log 2>&1   # 止まるのが正しい(終了の状態を検定が読む)
echo $? > wrk_noout_rc.txt

rc=0
python3 Check_filldep.py || rc=1
for c in $CASES; do
    rm -rf "result_${c}_serial" && cp -r "result_$c" "result_${c}_serial"
done
if [ $rc -eq 0 ]; then
    echo "=== filldep verification PASS ==="
else
    echo "=== filldep verification FAIL ===" >&2
fi
exit $rc
