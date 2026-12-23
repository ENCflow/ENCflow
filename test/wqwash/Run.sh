#!/bin/bash
# wqwash: 表面の蓄積プールの蓄積と洗い出し・プールの成分(wq_pool_frac)の検定(逐次実行。developer.md §205)
#   ./Run.sh
# 8 構成(param_<名前>.txt)を実行して Check_wqwash.py が理論と台帳で判定し、続けて、保存と再開
# (restart_check.sh)と、誤った設定が開始時に止まることを確かめる。reference は持たない。
# 結果は result_serial/ にも複製する(Run_MPI.sh のバイト比較用)
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}   # 小さな格子なので 1 スレッドで十分

python3 "$sdir/make_wqwash.py" || exit 1
cases="rain rain1 raina rainb shear build buildlin settle"
for c in $cases; do
    rm -rf result_$c
    ./encflow param_$c.txt > Screen_$c.log 2>&1 \
        || { echo "ERROR: param_$c run failed (see Screen_$c.log)" >&2; exit 1; }
done
python3 "$sdir/Check_wqwash.py" || exit 1

echo "restart"
"$sdir/restart_check.sh" ./encflow || exit 1

# 誤った設定: 0 でない終了コードと、止まるときの文(ERROR: の行)の両方を確かめる
stop_case() {   # stop_case <止まるときの文> <sed の式…>: param_rain.txt を書き換えた設定が止まる
    local msg=$1; shift
    sed "$@" -e "s|'result_rain'|'result_stop'|" param_rain.txt > wrk_stop.txt
    rm -rf result_stop
    if ./encflow wrk_stop.txt > Screen_stop.log 2>&1; then
        echo "  FAIL the setting ran to the end; it must stop: $msg" >&2; exit 1
    fi
    grep -qF "ERROR: $msg" Screen_stop.log \
        || { echo "  FAIL the setting stopped without the message: $msg (see Screen_stop.log)" >&2; exit 1; }
    echo "  ok   stops: $msg"
}
frac='s|^  wq_pool_frac = [^!]*|  wq_pool_frac = '
kr='s|^  wq_wash_kr = [^!]*|  wq_wash_kr = '
echo "wrong settings"
stop_case "list_wq: the sum of wq_pool_frac must be 1" -e "${frac}0.12, 0.80 |"
stop_case "list_wq: wq_pool_frac must be > 0 and given from component 1 without gaps" -e "${frac}1.12, -0.12 |"
stop_case "list_wq: wq_wash_kr needs one value for each component of the surface pool (wq_pool_frac gives 2)" -e "${kr}500.0 |"
stop_case "list_wq: wq_wash_kr needs one value for each component of the surface pool (wq_pool_frac gives 1)" -e '/^  wq_pool_frac/d'
stop_case "list_wq: wq_pool_frac requires a washoff coefficient (wq_wash_kr or wq_wash_kf)" -e '/^  wq_wash_kr/d'
stop_case "list_wq: wq_pool_frac cannot be combined with wq_csat" -e 's|^  wq_pool_frac|  wq_csat = 3.0e5\n  wq_pool_frac|'
rm -rf result_stop wrk_stop.txt

rm -rf result_serial && mkdir result_serial
for c in $cases; do cp -r result_$c result_serial/$c; done
echo "=== wqwash verification PASS ==="
