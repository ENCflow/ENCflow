#!/bin/bash
# dissol: 逐次実行 + 解析解比較 + リスタート往復 + 回帰テスト(構成 A の Log.txt)+ 開始時の停止
#   ./Run.sh [-u]
#
# 構成 A(param.txt。面的溶食)・B(param_sink.txt。集中溶食)・
# C(param_rain.txt。降雨源)・D(param_lat.txt。側方溶食)・E(param_lata.txt。自動配分)・F(param_surf.txt。表面流源)・G(param_clip.txt。安全弁)・H(param_map2.txt。可溶率の倍率)・I(param_rech.txt。岩への涵養)・J(param_rechsurf.txt。岩への涵養 + 裸岩の流出水)を Check_analytic.py で解析値と比較し、
# A のリスタート分割 rt1 → rt2 が通し計算と state.dat・Z9998 でバイト
# 一致することを確かめる。A の Log.txt は reference とも比較する。
# 往復を除く 10 構成の result*/ は result*_serial/ にも複製する(Run_MPI.sh が bil を逐次と比べる)
# 水量を書くものがない 3 つの設定(param_stop_*.txt)が開始時に止まることと、
# 面的項を 0 にする B が警告して続けることも確かめる(developer.md §177.5)。

sdir=$(dirname "$(readlink -f "$0")")
update=
[ "$1" = "-u" ] && update=-u

../Scripts/Check_mode.sh serial || exit 1

export ENCFLOW_EXE=./encflow
set -o pipefail
./encflow param.txt | tee Screen.log || exit 1
./encflow param_sink.txt 2>&1 | tee -a Screen.log || exit 1   # 警告(標準エラー)も残す
./encflow param_rain.txt | tee -a Screen.log || exit 1
./encflow param_lat.txt | tee -a Screen.log || exit 1
./encflow param_lata.txt | tee -a Screen.log || exit 1
./encflow param_surf.txt | tee -a Screen.log || exit 1
./encflow param_surf_rt1.txt | tee -a Screen.log || exit 1
./encflow param_surf_rt2.txt | tee -a Screen.log || exit 1
./encflow param_clip.txt | tee -a Screen.log || exit 1
./encflow param_map2.txt | tee -a Screen.log || exit 1
./encflow param_rech.txt | tee -a Screen.log || exit 1
./encflow param_rechsurf.txt | tee -a Screen.log || exit 1
./encflow param_rt1.txt | tee -a Screen.log || exit 1
./encflow param_rt2.txt | tee -a Screen.log || exit 1
set +o pipefail
echo ""

for d in result result_sink result_rain result_lat result_lata result_surf result_clip result_map2 result_rech result_rechsurf; do
    rm -rf "${d:?}_serial" && cp -r "$d" "${d}_serial"
done

rc=0
python3 "$sdir/Check_analytic.py" a result || rc=1
python3 "$sdir/Check_analytic.py" b result_sink || rc=1
python3 "$sdir/Check_analytic.py" c result_rain || rc=1
python3 "$sdir/Check_analytic.py" d result_lat || rc=1
python3 "$sdir/Check_analytic.py" e result_lata || rc=1
python3 "$sdir/Check_analytic.py" f result_surf || rc=1
python3 "$sdir/Check_analytic.py" g result_clip || rc=1
python3 "$sdir/Check_analytic.py" h result_map2 || rc=1
python3 "$sdir/Check_analytic.py" i result_rech || rc=1
python3 "$sdir/Check_analytic.py" j result_rechsurf || rc=1

# リスタート往復: 通し(save_all / result)と分割(save_rt / result_rt2)
for f in state.dat geomorph_dissol.dat; do
    if cmp -s save_all/$f save_rt/$f; then
        echo "PASS: restart continuation matches the straight run: $f"
    else
        echo "FAIL: restart continuation differs from the straight run: $f" >&2
        rc=1
    fi
done
if cmp -s result/Z9998.bil result_rt2/Z9998.bil; then
    echo "PASS: restart continuation matches the straight run: Z9998.bil"
else
    echo "FAIL: restart continuation differs from the straight run: Z9998.bil" >&2
    rc=1
fi
if cmp -s result_surf/Z9998.bil result_surf_rt2/Z9998.bil; then
    echo "PASS: restart continuation matches the straight run (surface source): Z9998.bil"
else
    echo "FAIL: restart continuation differs from the straight run (surface source): Z9998.bil" >&2
    rc=1
fi

# 水量を書くものがない設定は開始時に止まる。面的項だけが 0 の B は警告して続ける
stop_case() {   # $1: 設定(param_stop_$1.txt)、$2: 止める理由の文言(grep の固定文字列)
    if ./encflow "param_stop_$1.txt" > "Screen_stop_$1.log" 2>&1; then
        echo "FAIL: param_stop_$1 ran to the end; it must stop at start-up" >&2
        rc=1
    elif grep -qF "ERROR: $2" "Screen_stop_$1.log"; then
        echo "PASS: param_stop_$1 stops at start-up ($2)"
    else
        echo "FAIL: param_stop_$1 stopped without the expected message (see Screen_stop_$1.log)" >&2
        rc=1
    fi
}
stop_case vert "list_geomorph: the dissolution water stays 0: dissol_src=1 reads the infiltration"
stop_case leak "list_geomorph: the dissolution water stays 0: dissol_src=4 reads the recharge"
stop_case src5 "list_geomorph: dissol_src=4/5 requires fn_gwflow"
if grep -qF "WARNING: geomorph: dissol_src=1 reads the infiltration" Screen.log; then
    echo "PASS: B (sink term only) warns that the infiltration part stays 0 and runs on"
else
    echo "FAIL: B did not warn that the infiltration part stays 0" >&2
    rc=1
fi

# 回帰テスト(構成 A の Log.txt)
"$sdir/../Scripts/Compare_ref.sh" $update Log.txt || rc=1

if [ $rc -eq 0 ]; then
    echo "=== dissol verification PASS ==="
else
    echo "=== dissol verification FAIL ===" >&2
fi
exit $rc
