#!/bin/bash
# freshlens: 逐次実行 + 検定(淡水レンズの定常を Dupuit–Ghyben–Herzberg の解と比べる。developer.md §149)
#   ./Run.sh
# reference は持たない(合否は Check_freshlens.py の検定と、再開の往復のバイト比較)。
#   構成 1(param_circle.txt → result_circle): 円の島、界面が帯水層の底に届かない淡水レンズ
#   構成 1b(param_circle2.txt → result_circle2): 構成 1 の粗い格子(Δx = 0.2 m)。誤差の比で収束の次数を見る
#   構成 2(param_ellipse.txt → result_ellipse): 楕円の島、界面が底に接する淡水レンズ
#   構成 3(param_rt_full.txt と param_rt1.txt → param_rt2.txt): salt_hgs0 を書いたままの再開の往復(§149.1)
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" serial || exit 1
python3 "$sdir/make_input.py" || exit 1

rm -rf result_circle result_circle2 result_ellipse result_rt_full result_rt1 result_rt2 save_rt
for tag in circle circle2 ellipse rt_full rt1 rt2; do
    ./encflow param_$tag.txt > Screen_$tag.log 2>&1 || { echo "ERROR: param_$tag.txt run failed" >&2; exit 1; }
done

python3 Check_freshlens.py circle result_circle || exit 1
python3 Check_freshlens.py circle2 result_circle2 || exit 1
python3 Check_freshlens.py ellipse result_ellipse || exit 1
python3 Check_freshlens.py order || exit 1

# 再開の往復: 12 時間後(出力番号 2)の分布と Log の最終行が通しとバイト一致する
for v in Hg Hgs H; do
    cmp -s result_rt_full/${v}0002.bil result_rt2/${v}0002.bil \
        || { echo "FAIL: restart round trip: ${v}0002.bil differs from the continuous run" >&2; exit 1; }
done
cmp -s <(tail -1 result_rt_full/Log.txt) <(tail -1 result_rt2/Log.txt) \
    || { echo "FAIL: restart round trip: the last line of Log.txt differs" >&2; exit 1; }
grep -q "salt_hss0 / salt_hgs0 are not used when restoring" Screen_rt2.log \
    || { echo "FAIL: the restart did not report that salt_hgs0 is not used" >&2; exit 1; }
echo "restart round trip: Hg, Hgs, H after 12 h and the last line of Log.txt identical to the continuous run  PASS"

echo "=== freshlens verification PASS ==="
