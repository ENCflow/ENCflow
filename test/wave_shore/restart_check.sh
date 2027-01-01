#!/bin/bash
# wave_shore: 途中で保存して再開した計算が、通しの計算とビット一致することの検定(判定 7〜9。developer.md §84.27)
#   restart_check.sh <実行のコマンド…>    例: restart_check.sh ./encflow
#                                              restart_check.sh mpirun -np 2 ./encflow_mpi
# 波の向きを途中で変える小さい浜(param_turn.txt。120 s)を、次の 5 とおりで回す。入力も作るので、これだけで回せる(1 スレッドで約 15 秒)
#   turn:      通し
#   turn_rt1:  向きが変わって 5 回目の地形の更新の後(66 s)で保存して終わる
#   turn_rt2:  turn_rt1 の続きを 120 s まで。終わりに保存した状態が、turn とバイト一致する(7)
#   turn_rt0:  turn_rt1 の保存から露出度のファイル(geomorph_wave.dat)を除いて、続きを 120 s まで。止まらずに、知らせが出て、
#              露出度は 0 から始まる(8)。河床が turn と違う大きさは、(7) が見分ける力になる
#   turn_calm: 波のない計算。前の計算の geomorph_wave.dat が残っている場所に保存すると、それを消す(9)
sdir=$(dirname "$(readlink -f "$0")")
[ $# -ge 1 ] || { echo "usage: restart_check.sh <command to run encflow...>" >&2; exit 2; }
cmd=("$@")
t_save=66        # 保存する時刻 (s)
dz_min=0.005     # (8) 露出度を失った計算の河床の、通しの計算との違いの最大の下限 (m)。実測 0.019

run() {   # run <構成> <sed の式…>: param_turn.txt を書き換えて回す。書き換わらない式があれば止まる
    local c=$1 e
    shift
    cp param_turn.txt "wrk_$c.txt"
    for e in "$@" "s/^  dir_result = 'result_turn'$/  dir_result = 'result_$c'/" "s/^  dir_save = 'save_turn'$/  dir_save = 'save_$c'/"; do
        sed "$e" "wrk_$c.txt" > "wrk_$c.tmp"
        cmp -s "wrk_$c.txt" "wrk_$c.tmp" && { echo "ERROR: no line of param_turn.txt matches $e" >&2; exit 1; }
        mv "wrk_$c.tmp" "wrk_$c.txt"
    done
    "${cmd[@]}" "wrk_$c.txt" > "Screen_$c.log" 2>&1 || { echo "ERROR: the run $c failed (Screen_$c.log)" >&2; exit 1; }
}
judge() {   # judge <判定の番号と文> <条件が成り立てば 0>
    if [ "$2" -eq 0 ]; then echo "$1 : PASS"; else echo "$1 : FAIL" >&2; rc=1; fi
}

python3 "$sdir/make_init.py" z turn > zinit_turn.txt || exit 1
python3 "$sdir/make_init.py" sd turn > sdinit_turn.txt || exit 1
rm -rf save_turn save_turn_rt1 save_turn_rt2 save_turn_rt0 save_turn_calm
"${cmd[@]}" param_turn.txt > Screen_turn.log 2>&1 || { echo "ERROR: the run turn failed (Screen_turn.log)" >&2; exit 1; }
run turn_rt1 "s/^  tt = 120$/  tt = $t_save/"
for f in state.dat swflow_enc.dat geomorph_wave.dat; do
    [ -s save_turn_rt1/$f ] || { echo "ERROR: the run turn_rt1 did not save $f" >&2; exit 1; }
done
cp -r save_turn_rt1 save_turn_rt2
cp -r save_turn_rt1 save_turn_rt0 && rm save_turn_rt0/geomorph_wave.dat
mkdir save_turn_calm && cp save_turn_rt1/geomorph_wave.dat save_turn_calm/
run turn_rt2 "s/^  f_state_restore = 0$/  f_state_restore = 1/"
run turn_rt0 "s/^  f_state_restore = 0$/  f_state_restore = 1/"
run turn_calm "s/^  fn_wave = '-'$/  fn_wave = ''/" "s/^  tt = 120$/  tt = 1.5/"

rc=0
bad=
for f in state.dat swflow_enc.dat geomorph_wave.dat; do
    cmp -s save_turn/$f save_turn_rt2/$f || bad="$bad $f"
done
[ -z "$bad" ]
judge "(7) restart while the waves are turning: the state saved at 120 s is bit-identical to the straight run${bad:+ (differs:$bad)}" $?

dz=$(awk 'FNR == NR { for (i = 1; i <= NF; i++) a[FNR, i] = $i; next }
          { for (i = 1; i <= NF; i++) { d = $i - a[FNR, i]; if (d < 0) d = -d; if (d > m) m = d } }
          END { printf "%.4f", m }' result_turn/Z0001.txt result_turn_rt0/Z0001.txt)
grep -q "the saved state has no wave exposure" Screen_turn_rt0.log && ! grep -q "has no wave exposure" Screen_turn_rt2.log \
    && awk -v d="$dz" -v m=$dz_min 'BEGIN { exit !(d > m) }'
judge "(8) restart from a state without the wave exposure: it is announced, and the bed differs by up to $dz m (> $dz_min; what (7) can tell)" $?

[ ! -e save_turn_calm/geomorph_wave.dat ] && grep -q "deleted save_turn_calm/geomorph_wave.dat" Screen_turn_calm.log
judge "(9) a run without waves removes geomorph_wave.dat of an earlier run from the place where it saves" $?
rm -f wrk_turn_*.txt
exit $rc
