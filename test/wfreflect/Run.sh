#!/bin/bash
# wfreflect: 逐次実行 + 回帰テスト + 検定(沿岸の波浪場の反射の辺 wf_bc_side = 3。developer.md §90.27)
#   ./Run.sh [-u]
# param.txt(水槽: 東・北・南が反射)は reference 比較(Log.txt・wavefield.csv・Wh0001.txt、ULP=0)と
# Check_wfreflect.py basin。param_chan(水路)・param_chanr(水路を 90° 回したもの)・param_chancur(段 W3 の
# 経路)・param_wall / param_wallw(直立壁とその東西の鏡映)・
# param_full / param_half / param_halfn(対称な地形の全体と半分)・param_fullf / param_halff /
# param_halffn(双方向の連成)・param_fullz / param_halfz(波の外力を固定して流れだけ)は
# Check_wfreflect.py の検定のみ(reference 非依存)。param_rt1 →
# param_rt2 の再開の継続が通し計算(param_unst)と wavefield.dat・state.dat・Wh9998 でバイト一致する
# こと、param_warn(流れの辺が壁でない)が警告を出して水路と同じ波高になること、param_bad
# (wf_bc_side = 5。辺の型にない値)が停止することを確かめる
sdir=$(dirname "$(readlink -f "$0")")
export FILES=${FILES:-"Log.txt wavefield.csv Wh0001.txt"}
"$sdir/../Scripts/Run_case.sh" serial "$@" || exit 1

python3 Check_wfreflect.py basin result || exit 1

for tag in chan chanr chancur wall wallw full half halfn fullf halff halffn fullz halfz warn; do
    rm -rf result_$tag
    ./encflow param_$tag.txt > Screen_$tag.log 2>&1 || { echo "ERROR: param_$tag run failed" >&2; exit 1; }
done
rm -rf result_unst result_rt1 result_rt2 save_all save_rt
for tag in unst rt1 rt2; do
    ./encflow param_$tag.txt > Screen_$tag.log 2>&1 || { echo "ERROR: param_$tag run failed" >&2; exit 1; }
done

python3 Check_wfreflect.py chan result_chan || exit 1
python3 Check_wfreflect.py chanr result_chanr result_chan || exit 1
python3 Check_wfreflect.py cur result_chan result_chancur || exit 1
python3 Check_wfreflect.py wall result_wall || exit 1
python3 Check_wfreflect.py wallw result_wallw || exit 1
python3 Check_wfreflect.py sym result_full result_half result_halfn || exit 1
python3 Check_wfreflect.py coupled result_fullf result_halff result_halffn || exit 1
python3 Check_wfreflect.py frozen result_fullz result_halfz || exit 1
python3 Check_wfreflect.py rt result_unst result_rt2 || exit 1

# 再開の継続: 通し計算(save_all / result_unst)と分割(save_rt / result_rt2)
for f in save_all/state.dat:save_rt/state.dat save_all/wavefield.dat:save_rt/wavefield.dat \
         result_unst/Wh9998.bil:result_rt2/Wh9998.bil; do
    a=${f%%:*}; b=${f##*:}
    cmp -s "$a" "$b" || { echo "ERROR: restart continuation differs from the straight run: $b" >&2; exit 1; }
    echo "  ok   restart continuation matches the straight run: $b"
done

grep -q "WARNING: wavefield: the N side reflects the waves (wf_bc_side = 3) but its flow boundary is not a wall" \
    Screen_warn.log || { echo "ERROR: param_warn did not warn about the flow boundary" >&2; exit 1; }
echo "  ok   a reflecting side whose flow boundary is not a wall gives a warning"
cmp -s result_warn/Wh0001.bil result_chan/Wh0001.bil \
    || { echo "ERROR: param_warn changed the wave field" >&2; exit 1; }
echo "  ok   the run with the warning gives the same wave field as the channel"

rm -rf result_bad
if ./encflow param_bad.txt > Screen_bad.log 2>&1; then
    echo "ERROR: param_bad should stop (wf_bc_side = 5)" >&2; exit 1
fi
grep -q "wf_bc_side must be 0 (absorbing), 1 (incident), 2 (lateral Neumann), 3 (reflecting) or 4 (periodic)" Screen_bad.log \
    || { echo "ERROR: param_bad stopped for another reason" >&2; exit 1; }
echo "  ok   wf_bc_side = 5 stops"

echo "=== wfreflect verification PASS ==="
