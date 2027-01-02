#!/bin/bash
# fricstep: 摩擦の項を 1 ステップ進める式(f_adaptive_runge = 0。既定)の検定(逐次実行。developer.md §283)
#   ./Run.sh
# make_init.py が 40 の設定(流れ始め 12、薄い流れ 6、雨の斜面 6、段の斜面 2 と、そのうち 14 の f_adaptive_runge = 1 の計算)を
# 作り、全部を計算して Check_fricstep.py が厳密解・等流の式・雨の量と比べる。reference は持たない。続けて次も確かめる:
#   既定           : f_adaptive_runge の行のない設定の結果が、0 と書いた設定とバイト一致する
#   閾値だけの設定 : p_adprunge_thresh だけを書いた設定では、使わないことを知らせる 1 行が出る
# 画面出力は Screen.log にまとめる
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_init.py" || exit 1

: > Screen.log
run() {   # run <設定>
    if ! ./encflow "$1" >> Screen.log 2>&1; then
        echo "FAIL: the run of $1 terminated abnormally (see Screen.log)" >&2
        exit 1
    fi
}
for c in $(python3 "$sdir/make_init.py" list); do
    rm -rf "result_$c"
    run "p_$c.txt"
done
python3 "$sdir/Check_fricstep.py" || exit 1

# 既定と、閾値だけを書いた設定
msg="p_adprunge_thresh is not used with f_adaptive_runge = 0"
for k in default thresh; do
    rm -rf result_$k
    if [ $k = default ]; then line=""; else line="  p_adprunge_thresh = 1.1"; fi
    sed -e "s/^  f_adaptive_runge = 0\$/$line/" -e "s/result_st_22_u/result_$k/" p_st_22_u.txt > p_$k.txt
    : > Screen_$k.log
    if ! ./encflow p_$k.txt > Screen_$k.log 2>&1; then
        echo "FAIL: the run of p_$k.txt terminated abnormally (see Screen_$k.log)" >&2
        exit 1
    fi
    for f in H9998.bil u9998.bil v9998.bil probes/probe0001.csv; do
        cmp -s "result_$k/$f" "result_st_22_u/$f" \
            || { echo "FAIL: $f differs between p_$k.txt and p_st_22_u.txt" >&2; exit 1; }
    done
done
if grep -q "$msg" Screen_default.log || [ "$(grep -c "$msg" Screen_thresh.log)" != 1 ]; then
    echo "FAIL: the message about p_adprunge_thresh is missing or misplaced (Screen_default.log, Screen_thresh.log)" >&2
    exit 1
fi
echo "ok   without f_adaptive_runge the result equals f_adaptive_runge = 0; a threshold alone is reported"
