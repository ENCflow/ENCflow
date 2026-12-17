#!/bin/bash
# stg: STG 格子(f_gridsystem = 1。旧互換の比較用で凍結中。developer.md §7)の動作確認(逐次実行)
#   ./Run.sh
# make_init.py が入力と設定を生成し、マスクなしの閉じた斜面の雨(p_stg.txt)を実行して
# Check_stg.py が連続式の保存を判定する。続いて領域マスク・海岸堤防・ため池を足した設定(p_stgmask.txt・
# p_stgwall.txt・p_stgpond.txt)を実行し、STG が初期化で明示的に止まること(どれも STG 非対応)を
# 確かめる。reference は持たない。
# 結果の Log.txt は result_serial/ に複製する(Run_MPI.sh のバイト比較用)
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}   # 40 × 24 の小さな格子なので 1 スレッドで十分

python3 "$sdir/make_init.py" || exit 1
rm -rf result_stg result_stgmask result_stgwall result_stgpond
./encflow p_stg.txt > Screen_stg.log 2>&1 \
    || { echo "ERROR: p_stg run failed (see Screen_stg.log)" >&2; exit 1; }
python3 "$sdir/Check_stg.py" result_stg || exit 1

# 領域マスク・海岸堤防・ため池は STG 非対応: 初期化で止まるのが正しい
stop_case() {   # $1: 設定(p_$1.txt)、$2: 止める理由の文言(「list_geoinfo: 」に続く部分の頭)
    if ./encflow "p_$1.txt" > "Screen_$1.log" 2>&1; then
        echo "  FAIL p_$1 ran to the end; STG must stop on $2" >&2
        exit 1
    fi
    grep -q "list_geoinfo: $2.*not supported with STG" "Screen_$1.log" \
        || { echo "  FAIL p_$1 stopped without the expected message (see Screen_$1.log)" >&2; exit 1; }
    echo "  ok   p_$1 stops at initialization ($(grep -m1 -o "$2.*STG (f_gridsystem=1)" "Screen_$1.log"))"
}
stop_case stgmask "a domain mask"
stop_case stgwall "seawalls"
stop_case stgpond "ponds"

rm -rf result_serial && mkdir result_serial && cp result_stg/Log.txt result_serial/Log_stg.txt
echo "=== stg verification PASS ==="
