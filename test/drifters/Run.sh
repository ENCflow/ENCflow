#!/bin/bash
# drifters: 漂流物の行き先の確率(fn_drifters)の検定(逐次実行。developer.md §267)
#   ./Run.sh
# 6 構成(param_<名前>.txt)と、書き換えて作る 2 構成(cases.sh)を実行して、Check_drifters.py が理論と台帳で判定する。
# 続けて、保存と再開(restart_check.sh)と、誤った設定が開始時に止まる・注意を出すことを確かめる。reference は持たない。
# 結果は result_serial/ にも複製する(Run_MPI.sh のバイト比較用)
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}   # 小さな格子なので 1 スレッドで十分

python3 "$sdir/make_drifters.py" || exit 1
. "$sdir/cases.sh"
rm -rf save_fork
for c in $cases; do
    rm -rf result_$c
    ./encflow "$(param_of $c)" > Screen_$c.log 2>&1 \
        || { echo "ERROR: $(param_of $c) run failed (see Screen_$c.log)" >&2; exit 1; }
done
python3 "$sdir/Check_drifters.py" || exit 1

echo "restart"
"$sdir/restart_check.sh" ./encflow || exit 1

# 誤った設定: 0 でない終了コードと、止まるときの文(ERROR: の行)の両方を確かめる
stop_case() {   # stop_case <止まるときの文> <sed の式…>: param_chan.txt を書き換えた設定が止まる
    local msg=$1; shift
    sed "$@" -e "s|'result_chan'|'result_stop'|" param_chan.txt > wrk_stop.txt
    rm -rf result_stop
    if ./encflow wrk_stop.txt > Screen_stop.log 2>&1; then
        echo "  FAIL the setting ran to the end; it must stop: $msg" >&2; exit 1
    fi
    grep -qF "ERROR: $msg" Screen_stop.log \
        || { echo "  FAIL the setting stopped without the message: $msg (see Screen_stop.log)" >&2; exit 1; }
    echo "  ok   stops: $msg"
}
add() { echo "s|^&list_drifters\$|&\n  $1|"; }   # &list_drifters に行を足す(後の行が勝つので、足す名前の行は消しておく)
echo "wrong settings"
stop_case "list_drifters: df_draft(6) (m) is required" -e '/^  df_draft(6)/d'
stop_case "list_drifters: df_draft(6) must be > 0 and not less than dd (the depth of a dry cell)" -e 's|^  df_draft(6) = .*|  df_draft(6) = 0.0005|'
stop_case "list_drifters: group 6 has no start: give df_x(6) and df_y(6), or fn_dfn(6)" -e '/^  fn_dfn(6)/d'
stop_case "list_drifters: group 1: give the start by either df_x, df_y (and df_radius) or fn_dfn, not both" -e "$(add 'df_x(1) = 100.0')"
stop_case "list_drifters: df_count(1) cannot be used with fn_dfn(1)" -e "$(add 'df_count(1) = 2.0')"
stop_case "list_drifters: df_absorb(1) = 4: fn_dfzone has no cell of this zone" -e 's|^  df_absorb(1) = 1|  df_absorb(1) = 4|'
stop_case "list_drifters: df_absorb(1) needs the zones (fn_dfzone)" -e '/^  fn_dfzone/d'
stop_case "list_drifters: df_disp(1) must be >= 0" -e "$(add 'df_disp(1) = -1.0')"
stop_case "list_drifters: df_diff(1) = 1.0000E+03 m2/s is too large for dt" -e "$(add 'df_diff(1) = 1000.0')"
# 水位を与えたセル(9 個)にかかる区域は、着いたと数えられないので、注意を出して続ける(区域に mask_chan.txt を使う)
sed -e "s|'zone_chan.txt'|'mask_chan.txt'|" -e '/^  df_absorb/d' -e 's/^  tt = .*/  tt = 1/' -e "s|'result_chan'|'result_stop'|" \
    param_chan.txt > wrk_stop.txt
rm -rf result_stop
if ! ./encflow wrk_stop.txt > Screen_stop.log 2>&1 || ! grep -qF "WARNING: list_drifters: fn_dfzone: 9 cell(s) of the zones are \
sea cells or prescribed-stage cells" Screen_stop.log; then
    echo "  FAIL a zone on prescribed-stage cells must give a warning (see Screen_stop.log)" >&2; exit 1
fi
echo "  ok   warns: zones on prescribed-stage cells"
rm -rf result_stop wrk_stop.txt Screen_stop.log

rm -rf result_serial && mkdir result_serial
for c in $cases; do cp -r result_$c result_serial/$c; done
echo "=== drifters verification PASS ==="
