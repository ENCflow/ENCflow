#!/bin/bash
# icevap: 降雨遮断・蒸発散パラメータの既定値の同値検定(逐次実行。developer.md §66)
#   ./Run.sh
# 構成 e(固定遮断率)・f(初期損失)・g(一定蒸発散)の各々について、最小入力
# (param_X.txt。既定値を使う)と既定値を明示した対照(param_Xx.txt)を実行し、
# save と result の全ファイル(result は run が写した param_*.txt を除く。Log.txt・H・構成 g の evap.csv など)
# がバイト一致することを検定する。最小入力の結果は、構成 e・f の貯留 S と構成 g の蒸発の収支を
# 既定値から計算した理論とも比べる(Check_icevap.py。README の項目 3・4)。
# reference 機構は使わない(対照が基準)。save_X は save_X_serial にも複製する

../Scripts/Check_mode.sh serial || exit 1
rc=0
rm -f Screen.log
for tag in e f g; do
    set -o pipefail
    ./encflow param_${tag}.txt  | tee -a Screen.log || exit 1
    ./encflow param_${tag}x.txt | tee -a Screen.log || exit 1
    set +o pipefail
    echo ""
    if diff -r -I '^! ENCflow restart save' save_${tag} save_${tag}x > /dev/null &&
       diff -r -x 'param_*.txt' result_${tag} result_${tag}x > /dev/null; then
        echo "=== config $tag: save/ and result/ are bit-identical between the minimal input and the explicit defaults ==="
    else
        echo "FAIL: config $tag differs between the minimal input (defaults) and the explicit defaults" >&2
        rc=1
    fi
    rm -rf save_${tag}_serial && cp -r save_${tag} save_${tag}_serial
done
ndef=$(grep -c "(default)" Screen.log)
echo "=== $ndef '(default)' lines were printed (expected 3) ==="
[ "$ndef" -eq 3 ] || { echo "FAIL: unexpected number of '(default)' lines" >&2; rc=1; }
python3 Check_icevap.py ic e result_e || rc=1
python3 Check_icevap.py ic f result_f || rc=1
python3 Check_icevap.py ev result_g || rc=1
if [ $rc -eq 0 ]; then
    echo "=== icevap verification PASS ==="
else
    echo "=== icevap verification FAIL ===" >&2
fi
exit $rc
