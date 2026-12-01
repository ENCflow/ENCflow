#!/bin/bash
# gwtide: 逐次実行 + 検定(沿岸帯水層の潮汐応答を解析解と比べる。developer.md §155)
#   ./Run.sh
# reference は持たない(合否は Check_gwtide.py の検定)。
#   構成 semi(param_semi.txt → result_semi): 半無限の帯水層の振幅の減衰と位相の遅れ(Jacob 1950・Ferris 1951)
#   構成 wall(param_wall.txt → result_wall): 内陸の端で閉じた帯水層(端での反射を含む解)
#   構成 dam(param_dam.txt → result_dam): 地下ダムの止水壁を挟む潮汐応答(海側は wall と同じ解、内陸側は動かない)
#   構成 nonlin(param_nonlin.txt → result_nonlin): 振幅の大きい潮汐の平均水位の上昇(Philip 1973)
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" serial || exit 1
python3 "$sdir/make_input.py" || exit 1

rm -rf result_semi result_wall result_dam result_nonlin
for tag in semi wall dam nonlin; do
    ./encflow param_$tag.txt > Screen_$tag.log 2>&1 || { echo "ERROR: param_$tag.txt run failed" >&2; exit 1; }
done

for tag in semi wall dam nonlin; do
    python3 Check_gwtide.py $tag result_$tag || exit 1
done

echo "=== gwtide verification PASS ==="
