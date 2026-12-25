#!/bin/bash
# wqdisp: 水質の分散(wq_disp_l・wq_disp_t)の検定(逐次実行。developer.md §243)
#   ./Run.sh
# 10 構成(param_<名前>.txt と、river に家屋の空隙率を足した wrk_param_rivergv.txt)と、分散の行を外した 7 構成
# (wrk_param_<名前>off.txt)を実行して、Check_wqdisp.py が理論と台帳で判定する。続けて、保存と再開(restart_check.sh)と、誤った設定が開始時に止まることを確かめる。reference は
# 持たない。結果は result_serial/ にも複製する(Run_MPI.sh のバイト比較用)
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}   # 小さな格子なので 1 スレッドで十分

python3 "$sdir/make_wqdisp.py" || exit 1
. "$sdir/cases.sh"
for c in $cases; do
    rm -rf result_$c
    ./encflow "$(param_of $c)" > Screen_$c.log 2>&1 \
        || { echo "ERROR: $(param_of $c) run failed (see Screen_$c.log)" >&2; exit 1; }
done
python3 "$sdir/Check_wqdisp.py" || exit 1

echo "restart"
"$sdir/restart_check.sh" ./encflow || exit 1

# 誤った設定: 0 でない終了コードと、止まるときの文(ERROR: の行)の両方を確かめる
stop_case() {   # stop_case <止まるときの文> <sed の式…>: param_u22.txt を書き換えた設定が止まる
    local msg=$1; shift
    sed "$@" -e "s|'result_u22'|'result_stop'|" param_u22.txt > wrk_stop.txt
    rm -rf result_stop
    if ./encflow wrk_stop.txt > Screen_stop.log 2>&1; then
        echo "  FAIL the setting ran to the end; it must stop: $msg" >&2; exit 1
    fi
    grep -qF "ERROR: $msg" Screen_stop.log \
        || { echo "  FAIL the setting stopped without the message: $msg (see Screen_stop.log)" >&2; exit 1; }
    echo "  ok   stops: $msg"
}
dl='s|^  wq_disp_l = [^!]*|  wq_disp_l = '
dt='s|^  wq_disp_t = [^!]*|  wq_disp_t = '
echo "wrong settings"
stop_case "list_wq: wq_disp_l must be >= 0" -e "${dl}-1.0 |"
stop_case "list_wq: wq_disp_t must be >= 0" -e "${dt}-1.0 |"
stop_case "list_wq: wq_disp_l (along the flow) must be >= wq_disp_t (across the flow)" -e "${dl}10.0 |"
stop_case "list_wq: wq_disp_l > wq_disp_t needs the diagonal links (list_enc: p_diagratio > 0)" -e 's|^&list_enc|&\n  p_diagratio = 0.0|'
rm -rf result_stop wrk_stop.txt

rm -rf result_serial && mkdir result_serial
for c in $cases; do cp -r result_$c result_serial/$c; done
echo "=== wqdisp verification PASS ==="
