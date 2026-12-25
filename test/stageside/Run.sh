#!/bin/bash
# stageside: 境界として与えたセルの列(水位規定セル・湧き出し・海のセル)を通る水と、側方 Neumann の辺(逐次実行。
#   東端の列が水位規定セル = s3・s4、湧き出し = q3・q4、海のセル = t3・t4(海から流れ込む)・r3・r4(海へ流れ出す)。
#   移流項の規則は、古い値 3・1・1・3 と、4 つの値 4・2・2・4)。ほかに、4 辺とも側方 Neumann の領域で、崩れる水の山を
#   格子の行と列を入れ替えた 2 通りで(mx4・my4)、一様な初めの流れを 1 通りで(un4)、潮位の上下する浜の汀線を
#   規則の違う 2 通りで(w0・w4)計算する
#   ./Run.sh
# 合否は Check_stageside.py(水路の 8 構成が最後まで計算して定常になること、岸沿いに一様なこと、規則の違う 2 構成の
# 結果が一致すること。水の山の 2 構成が、行と列を入れ替えて一致すること。一様な流れが解析解どおりに減ること。浜の流れと
# 濃度が岸沿いに一様なこと)。reference は持たない

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_stageside.py" > ss_z.txt || exit 1
python3 "$sdir/make_stageside.py" sw > ss_sw.txt || exit 1
python3 "$sdir/make_stageside.py" mound || exit 1
python3 "$sdir/make_stageside.py" beach || exit 1

rm -rf result_s3 result_s4 result_q3 result_q4 result_t3 result_t4 result_r3 result_r4 result_mx4 result_my4 \
    result_un4 result_w0 result_w4
: > Screen.log
rc=0
for c in s3 s4 q3 q4 t3 t4 r3 r4 mx4 my4 un4 w0 w4; do
    # 計算が止まっても(発散)、検定に回して、どの項目が落ちたかを表示する
    ./encflow param_$c.txt >> Screen.log 2>&1 || { echo "ERROR: param_$c run failed (see Screen.log)" >&2; rc=1; }
done
echo ""

python3 "$sdir/Check_stageside.py" || rc=1
if [ $rc -eq 0 ]; then
    echo "=== stageside verification PASS ==="
else
    echo "=== stageside verification FAIL ===" >&2
fi
exit $rc
