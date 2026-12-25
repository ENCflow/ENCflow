#!/bin/bash
# gwwall: 逐次実行 + 検定(薄い止水壁 f_gwwall を理論と比べる。developer.md §233)
#   ./Run.sh
# reference は持たない(合否は Check_gwwall.py の検定)。
#   構成 tide(param_tide.txt → result_tide): 半透水・不透の壁を挟む潮汐応答(周期解)
#   構成 steady(param_steady.txt → result_steady): 壁を通る定常の流れと、天端を越える流れ
#   構成 bed(param_bed.txt → result_bed): 河床の漏水係数形(f_gwbed = 2)と同じ境に立つ壁
#   構成 plan(param_plan.txt → result_plan): 流れに平行な壁と、45° の壁(階段の境)
#   構成 none・off(param_none.txt → result_none・result_off): 天端が帯水層の底より低い壁(壁のない面だけ)と、
#     f_gwwall = 0 にした同じ設定(wrk_param_off.txt をここで作る)。全部の出力のバイト一致
#   構成 fill0・fill(param_fill0.txt・param_fill.txt → result_fill0・result_fill): 再開のときに立てた壁の内陸の
#     貯留と越流(fill は fill0 の終わりの状態から始める)
#   構成 salt(param_salt.txt → result_salt): 全層が塩水の帯水層の潮汐と壁(海岸線の壁を含む)
#   構成 barrier(param_barrier.txt → result_barrier): 壁による塩水侵入の抑止
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" serial || exit 1
python3 "$sdir/make_input.py" || exit 1

tags="tide steady bed plan none fill0 fill salt barrier"
for tag in $tags off; do rm -rf result_$tag; done
for tag in $tags; do
    ./encflow param_$tag.txt > Screen_$tag.log 2>&1 || { echo "ERROR: param_$tag.txt run failed" >&2; exit 1; }
done
sed -e "s/f_gwwall = 1/f_gwwall = 0/" -e "s/'result_none'/'result_off'/" param_none.txt > wrk_param_off.txt
./encflow wrk_param_off.txt > Screen_off.log 2>&1 || { echo "ERROR: wrk_param_off.txt run failed" >&2; exit 1; }

for tag in tide steady bed plan none fill salt barrier; do
    python3 Check_gwwall.py $tag result_$tag || exit 1
done

echo "=== gwwall verification PASS ==="
