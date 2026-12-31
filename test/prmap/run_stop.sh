#!/bin/bash
# prmap の stop_rec: 計算を途中で止める(Run.sh・Run_MPI.sh が呼ぶ。developer.md §277)
#   ./run_stop.sh KILL ./encflow                     逐次: 強制終了(プログラムは後始末を何もできない)
#   ./run_stop.sh TERM mpirun -np 2 ./encflow_mpi    MPI: mpirun への終了の合図(ランクは mpirun が止める。
#                                                    ランクまで強制終了すると、共有メモリのファイルが残る)
# param_stop_rec.txt の計算を裏で始め、Log.txt の行が 11 分(12 行)まで進んだら合図を送り、終わるまで待つ。
# 待つのは長くても 60 秒。11 分まで進む前に終わったとき・60 秒を過ぎたときは終了コード 1
sig=$1; shift
nwant=12
rm -rf result_stop_rec
"$@" param_stop_rec.txt > Screen_stop_rec.log 2>&1 &
pid=$!
n=0
for ((k = 0; k < 1200; k++)); do
    n=$(grep -c '%' result_stop_rec/Log.txt 2>/dev/null)
    [ "${n:-0}" -ge $nwant ] && break
    kill -0 $pid 2>/dev/null || break
    sleep 0.05
done
{ kill -"$sig" $pid; wait $pid; } 2>/dev/null
if [ "${n:-0}" -lt $nwant ]; then
    echo "ERROR: param_stop_rec did not reach 11 minutes (see Screen_stop_rec.log)" >&2; exit 1
fi
exit 0
