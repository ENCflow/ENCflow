#!/bin/bash
# rivsect: 岸が斜めの川を数セルで表したときの等流の流量を、列ごとのマニングの式と比べる検定(逐次実行)
#   ./Run.sh          5 m 格子の 24 本を計算して判定する
#   ./Run.sh fine     V 字の断面を 2.5 m 格子で表した 3 本を計算して、値を表示する(任意。判定なし)
# 入力と構成ごとの設定は make_init.py が書く(data_<断面>_<向き>/、p_<断面>_<向き>_<構成>.txt)。
# 合否は Check_rivsect.py(床が平らな断面は理論との一致、岸が斜めの断面はいまの版の誤差を見張る下限)

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

if [ "$1" = fine ]; then
    python3 "$sdir/make_init.py" fine || exit 1
    params="p_*_fine.txt"
else
    python3 "$sdir/make_init.py" || exit 1
    params="p_*_def.txt p_*_noadv.txt p_*_edge.txt"
fi

rc=0
: > Screen.log
set -o pipefail
for p in $params; do
    ./encflow "$p" | tee -a Screen.log || exit 1
done
set +o pipefail
echo ""
if [ "$1" = fine ]; then
    python3 "$sdir/Check_rivsect.py" fine
    exit $?
fi
python3 "$sdir/Check_rivsect.py" || rc=1

# Run_MPI.sh のバイト比較用に、逐次の出力を複製する
for d in result_*_def result_*_noadv result_*_edge; do
    rm -rf "${d}_serial" && cp -r "$d" "${d}_serial"
done

exit $rc
