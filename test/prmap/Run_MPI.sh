#!/bin/bash
# prmap: MPI 実行(N ランク)+ 解析検定 + 逐次結果とのビット一致確認
#   ./Run_MPI.sh [N](既定 2。行は 8 なので N <= 4)
# 逐次の Log.txt(Run.sh が result_serial/ に残す)があれば、全構成の Log.txt が
# それとバイト一致することも確かめる
NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/mpi_env.sh "$NP"

export ENCFLOW_EXPECT_NP="$NP"
tags="p2_def p2_min p2_c1h p2_c60 p2_prio p3_def p3_c30 p3_unit p3_prupdate p1_rr p2_rr p3_rr p3_ic p1_hold p2_hold p1_end p3_mask p2_nan p3_nan p3_bil p3_gtif long_h long_y long_rec"
for tag in $tags; do
    rm -rf result_$tag
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$tag.txt > Screen_$tag.log 2>&1 \
        || { echo "ERROR: param_$tag run failed (see Screen_$tag.log)" >&2; exit 1; }
done
# 1100 枚のリスト(MPI では開けるファイルの数を絞らない。mpirun 自身が多くのファイルを開くため。developer.md §200.2)
rm -rf result_p3_many
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_p3_many.txt > Screen_p3_many.log 2>&1 \
    || { echo "ERROR: param_p3_many run failed (see Screen_p3_many.log)" >&2; exit 1; }
# prtype = 3 をフレームの途中(45 min)で保存し、再開する(遮断なしと、固定遮断率の併用)。
# prtype = 1・2 の時間で増える雨を、降雨の更新(30 min)の境目でない 45 min で保存し、再開する(developer.md §7.8)
rm -rf save save_ic save_hold1 save_hold2 result_p3_save result_p3_restart result_p3_ic_save result_p3_ic_restart \
    result_p1_hold_save result_p1_hold_restart result_p2_hold_save result_p2_hold_restart
for tag in p3_save p3_restart p3_ic_save p3_ic_restart p1_hold_save p1_hold_restart p2_hold_save p2_hold_restart; do
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$tag.txt > Screen_$tag.log 2>&1 \
        || { echo "ERROR: param_$tag run failed (see Screen_$tag.log)" >&2; exit 1; }
done
# 総ステップ数 (tt − t0) / dt が既定の整数の上限を超える設定は、開始時に止まる(developer.md §160.6)
rm -rf result_long_steps
if mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_long_steps.txt > Screen_long_steps.log 2>&1; then
    echo "ERROR: param_long_steps should stop at start-up (see Screen_long_steps.log)" >&2; exit 1
fi
# long_rec と同じ計算を途中で止め(mpirun への終了の合図)、分布の番号の一覧と記録が残るかを見る(developer.md §277)
"$sdir/run_stop.sh" TERM mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi || exit 1
# 分布ファイルの検査で止まる構成(陸のセルの負の値・リストにないファイル・リストの途中の空行。developer.md §200.2。
# 雨と一緒に読む固定遮断率・最大貯留量・気温の分布の陸のセルの NaN。§169.8)
stops="p2_neg p3_neg p3_nofile p3_blank ica_nan ics_nan temp_nan"
for tag in $stops; do
    rm -rf result_$tag
    if mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$tag.txt > Screen_$tag.log 2>&1; then
        echo "ERROR: param_$tag should stop (see Screen_$tag.log)" >&2; exit 1
    fi
done
python3 "$sdir/Check_prmap.py" $tags p3_many restart restart_ic restart_p1 restart_p2 long_steps stop_rec $stops || exit 1

if [ -d result_serial ]; then
    for tag in $tags p3_many p3_restart p3_ic_restart p1_hold_restart p2_hold_restart; do
        cmp -s result_$tag/Log.txt result_serial/Log_$tag.txt \
            || { echo "ERROR: result_$tag/Log.txt differs from the serial run" >&2; exit 1; }
    done
    echo "  ok   Log.txt of all configurations identical to the serial run (np=$NP)"
else
    echo "WARNING: result_serial not found (run ./Run.sh first)" >&2
fi
echo "=== prmap verification PASS (np=$NP) ==="
