#!/bin/bash
# gwsill: 逐次実行 + 検定(淡塩2層の地下の塩水 zone の、帯水層の底の段の敷居 f_salt_sill。developer.md §154)
#   ./Run.sh
# reference は持たない(合否は Check_gwsill.py の検定)。
#   構成 sill(param_sill.txt → result_sill): f_salt_sill = 1。止水壁の天端より下の塩水は壁を越えない
#   構成 nosill(param_nosill.txt → result_nosill): f_salt_sill = 0(既定)。検定が規則を見分けることの確かめ
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" serial || exit 1
python3 "$sdir/make_input.py" || exit 1

rm -rf result_sill result_nosill
for tag in sill nosill; do
    ./encflow param_$tag.txt > Screen_$tag.log 2>&1 || { echo "ERROR: param_$tag.txt run failed" >&2; exit 1; }
done

for tag in sill nosill; do
    python3 Check_gwsill.py $tag result_$tag || exit 1
done

echo "=== gwsill verification PASS ==="
