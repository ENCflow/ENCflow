#!/bin/bash
# periodic: 逐次実行 + 検定(周期境界 f_bc_n = f_bc_s = 4。developer.md §272)
#   ./Run.sh
# reference は持たない(合否は Check_periodic.py の検定・再開の往復のバイト比較・不正な設定の停止)。
# chan・wave は理論と、strip は側方 Neumann の計算と比べる。ほかの構成は、同じ格子データを 7 行だけ南へ回した
# 計算(data_<構成>_s7)も回し、行を回し戻すとビット単位で一致することを確かめる(継ぎ目が、ほかの行と同じに扱われて
# いる)。設定ファイルは、もとの設定(param_<構成>.txt)の名前と値を sed で書き換えて wrk_*.txt に作る
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" serial || exit 1
python3 "$sdir/make_periodic.py" || exit 1

shifts="hump nh rain sand mix debris coast sea"
rm -rf result_* save_* wrk_*.txt
run() {   # run <param> <名前>
    ./encflow "$1" > "Screen_$2.log" 2>&1 || { echo "ERROR: $1 run failed" >&2; exit 1; }
}
for tag in chan wave strip $shifts; do
    run param_$tag.txt ${tag}_s0
done
for tag in $shifts; do
    sed 's/_s0/_s7/g' param_$tag.txt > wrk_${tag}_s7.txt
    run wrk_${tag}_s7.txt ${tag}_s7
done
sed -e 's/result_strip_s0/result_strip_n3/' -e 's/f_bc_\([ns]\) = 4/f_bc_\1 = 3/' \
    -e 's/wf_bc_side = 1, 0, 4, 4/wf_bc_side = 1, 0, 2, 2/' param_strip.txt > wrk_strip_n3.txt
run wrk_strip_n3.txt strip_n3

python3 Check_periodic.py names || exit 1
python3 Check_periodic.py chan result_chan_s0 || exit 1
python3 Check_periodic.py wave result_wave_s0 || exit 1
python3 Check_periodic.py strip result_strip_s0 result_strip_n3 || exit 1
for tag in $shifts; do
    python3 Check_periodic.py shift $tag || exit 1
done
python3 Check_periodic.py total hump || exit 1
python3 Check_periodic.py total sand || exit 1

# 再開の継続: 180 秒で保存して再開した計算と、通しの計算(coast)
sed -e 's/tt = 300/tt = 180/' -e 's/result_coast_s0/result_coast_rt/' -e 's/save_coast_s0/save_coast_rt/' param_coast.txt > wrk_rt1.txt
sed -e 's/f_state_save = 1/f_state_save = 1\n  f_state_restore = 1/' -e 's/result_coast_s0/result_coast_rt/' \
    -e 's/save_coast_s0/save_coast_rt/' param_coast.txt > wrk_rt2.txt
run wrk_rt1.txt rt1
run wrk_rt2.txt rt2
for f in state.dat swflow_enc.dat wavefield.dat; do
    cmp -s save_coast_s0/$f save_coast_rt/$f || { echo "ERROR: restart continuation differs from the straight run: $f" >&2; exit 1; }
    echo "  ok   restart continuation matches the straight run: save_coast_rt/$f"
done

# 不正な設定(停止すること)
stop_check() {   # stop_check <もとの param> <sed の書き換え> <期待するメッセージ>
    rm -rf result_bad save_bad
    sed -e 's/result_[a-z]*_s0/result_bad/' -e 's/save_[a-z]*_s0/save_bad/' -e "$2" "$1" > wrk_bad.txt
    if ./encflow wrk_bad.txt > Screen_bad.log 2>&1; then
        echo "ERROR: $1 with '$2' should stop" >&2; exit 1
    fi
    grep -qF "$3" Screen_bad.log || { echo "ERROR: $1 with '$2' stopped for another reason" >&2; tail -3 Screen_bad.log >&2; exit 1; }
    echo "  ok   stops: $3"
}
mkdir -p data_bad
cp data_hump_s0/h.txt data_bad/
sed '2s/^ *[^ ]*/9.0/' data_hump_s0/z.txt > data_bad/z.txt           # 写しの行(2 行目)を書き換える
echo "10 3" > data_bad/source.txt                                    # 写しの行の中の湧き出し
stop_check param_hump.txt 's/f_bc_s = 4/f_bc_s = 3/' "f_bc_n and f_bc_s must both be 4 for the periodic boundary"
stop_check param_hump.txt 's/f_bc_w = 0/f_bc_w = 4/' "4 (periodic) is available only for the pair of the north and south"
stop_check param_hump.txt 's/f_bc_w = 0/f_bc_w = 5/' "3(lateral Neumann) or 4(periodic): 5"
stop_check param_hump.txt "s/dir_data = .*/dir_data = 'data_bad'/" "but row 2 differs from row 18 at column 1"
stop_check param_hump.txt 's/ny = 22/ny = 8/' "the periodic boundary needs ny >= 9"
stop_check param_hump.txt 's/f_gridsystem.*//;s/  dt = 0.1/  dt = 0.1\n  f_gridsystem = 1/' "the periodic boundary requires the ENC grid system"
stop_check param_hump.txt "s/  fn_enc = '-'/  fn_enc = '-'\n  fn_gwflow = '-'\n  fn_wq = '-'/" "does not support: fn_gwflow fn_wq"
stop_check param_hump.txt "s/  f_htype = 1/  f_htype = 1\n  f_fill_depres = 1/" "f_fill_depres cannot be combined with the periodic boundary"
stop_check param_hump.txt "s/  fn_enc = '-'/  fn_enc = '-'\n  fn_record = '-'/;s/^&list_enc/\&list_record\n  pbxytype = 0\n  pbxy(1:2,1) = 10, 20\n\/\n\n\&list_enc/" "probe 1 is in the copied rows of the periodic boundary"
stop_check param_rain.txt "s/dir_data = .*/dir_data = 'data_bad'/;s/fn_\(rn\|gv\|bb\|vegdrag1\|vegtop1\|prmap\) =.*//;s/f_rntype = 1/f_rntype = 0/;s/fn_z = 'z.txt'/fn_z = '..\/data_rain_s0\/z.txt'/;s/prtype = 2/prtype = 1/;s/'inflow.txt'/'..\/data_rain_s0\/inflow.txt'/;s/'stage.txt'/'..\/data_rain_s0\/stage.txt'/" "list_bound_source: source 1 cell (10,3) is in the copied rows of the periodic boundary"
stop_check param_coast.txt 's/wf_bc_side = 1, 0, 4, 4/wf_bc_side = 1, 0, 2, 2/' "the periodic boundary needs both wf_bc_side = 4"
stop_check param_coast.txt 's/f_bc_\([ns]\) = 4/f_bc_\1 = 3/' "the periodic boundary needs both wf_bc_side = 4"
stop_check param_coast.txt 's/wf_bc_side = 1, 0, 4, 4/wf_bc_side = 1, 4, 4, 4/' "wf_bc_side = 4 (periodic) is available only for the north and south"
rm -rf result_bad save_bad data_bad wrk_bad.txt Screen_bad.log

echo "=== periodic verification PASS ==="
