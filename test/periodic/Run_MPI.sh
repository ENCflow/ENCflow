#!/bin/bash
# periodic: MPI 実行 + 検定(周期境界 f_bc_n = f_bc_s = 4。developer.md §271)
#   ./Run_MPI.sh [ランク数]
# 逐次(Run.sh)と同じ計算と検定を同じ並列数で回し、もとの配置(_s0)の計算を、同じ実行ファイルの np = 1 の計算と、
# 分布の出力の全部と state.dat でバイト比較する(両端のランクが写しの行を互いに受け渡すので、並列数によらず
# ビット一致する)。再開の往復は、同じ並列数の通し計算とバイト比較する。
# 計算する行は、少ない構成(strip)で 8 行、多い構成(wave)で 40 行。2 行/ランクの制約から np <= 4
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" mpi || exit 1
python3 "$sdir/make_periodic.py" || exit 1

np=2
for a in "$@"; do np=$a; done
. "$sdir/../Scripts/mpi_env.sh" "$np"

shifts="hump nh rain sand mix debris coast sea"
rm -rf result_* save_* wrk_*.txt
run() {   # run <ランク数> <param> <名前>
    ENCFLOW_EXPECT_NP="$1" mpirun -np "$1" $MPIRUN_OPTS ./encflow_mpi "$2" > "Screen_$3.log" 2>&1 \
        || { echo "ERROR: $2 (np=$1) run failed" >&2; exit 1; }
}
for tag in chan wave strip $shifts; do
    run "$np" param_$tag.txt ${tag}_s0
done
for tag in $shifts; do
    sed 's/_s0/_s7/g' param_$tag.txt > wrk_${tag}_s7.txt
    run "$np" wrk_${tag}_s7.txt ${tag}_s7
done
sed -e 's/result_strip_s0/result_strip_n3/' -e 's/f_bc_\([ns]\) = 4/f_bc_\1 = 3/' \
    -e 's/wf_bc_side = 1, 0, 4, 4/wf_bc_side = 1, 0, 2, 2/' param_strip.txt > wrk_strip_n3.txt
run "$np" wrk_strip_n3.txt strip_n3

python3 Check_periodic.py chan result_chan_s0 || exit 1
python3 Check_periodic.py wave result_wave_s0 || exit 1
python3 Check_periodic.py strip result_strip_s0 result_strip_n3 || exit 1
for tag in $shifts; do
    python3 Check_periodic.py shift $tag || exit 1
done
python3 Check_periodic.py total hump || exit 1
python3 Check_periodic.py total sand || exit 1

if [ "$np" != 1 ]; then
    for tag in chan wave strip $shifts; do
        sed -e "s/result_${tag}_s0/result_${tag}_np1/" -e "s/save_${tag}_s0/save_${tag}_np1/" param_$tag.txt > wrk_${tag}_np1.txt
        run 1 wrk_${tag}_np1.txt ${tag}_np1
        n=0
        for f in result_${tag}_np1/*.bil $(ls save_${tag}_np1/state.dat 2>/dev/null); do
            g=${f/_np1/_s0}
            cmp -s "$f" "$g" || { echo "ERROR: $g differs between np=$np and np=1" >&2; exit 1; }
            n=$((n + 1))
        done
        [ "$n" -gt 0 ] || { echo "ERROR: no output of $tag (np=1)" >&2; exit 1; }
        echo "  ok   $tag: $n files identical between np=$np and np=1"
        rm -rf result_${tag}_np1 save_${tag}_np1
    done
fi

# 再開の継続: 180 秒で保存して再開した計算と、通しの計算(coast)
sed -e 's/tt = 300/tt = 180/' -e 's/result_coast_s0/result_coast_rt/' -e 's/save_coast_s0/save_coast_rt/' param_coast.txt > wrk_rt1.txt
sed -e 's/f_state_save = 1/f_state_save = 1\n  f_state_restore = 1/' -e 's/result_coast_s0/result_coast_rt/' \
    -e 's/save_coast_s0/save_coast_rt/' param_coast.txt > wrk_rt2.txt
run "$np" wrk_rt1.txt rt1
run "$np" wrk_rt2.txt rt2
for f in state.dat swflow_enc.dat wavefield.dat; do
    cmp -s save_coast_s0/$f save_coast_rt/$f || { echo "ERROR: restart continuation (np=$np) differs from the straight run: $f" >&2; exit 1; }
    echo "  ok   restart continuation (np=$np) matches the straight run: save_coast_rt/$f"
done

echo "=== periodic MPI verification PASS (np=$np) ==="
