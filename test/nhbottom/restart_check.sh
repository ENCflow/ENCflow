#!/bin/bash
# nhbottom: 非静水圧の計算を途中で保存して再開した結果が、通しの計算とビット一致することの検定(項目 3〜6。developer.md §69.14)、
# 強制境界の縁の外にあるセルの割合を、起動時に正しく知らせることの検定(項目 7。§69.15)、反復の解きかたの検定(項目 8・9。§69.16)
#   restart_check.sh <実行のコマンド…>    例: restart_check.sh ./encflow
#                                              restart_check.sh mpirun -np 2 ./encflow_mpi
# 段波が進み、底が動く短い水路(param_rt.txt。8 s)を、次の組で回す。入力も作るので、これだけで回せる(1 スレッドで約 40 秒)
#   rt:    通し
#   rt_s:  段波が進み、底が動いている途中(3.44 s)で保存して終わる
#   rt_r:  rt_s の続きを 8 s まで。終わりに保存した状態が、rt とバイト一致する(3)。静水圧の縁の幅も rt と同じ(4)
#   rt_h:  静水圧で 3.44 s まで進めて保存する。非静水圧補正が持ち越す値は、この状態には入らない
#   rt_hr: rt_h の続きを、非静水圧で 4 s まで。止まらずに知らせが出て、縁の幅は復元した水深から決まる(5)。この幅が rt と
#          違うことが、(4) が見分ける力になる
#   rtn・rtn_s・rtn_r: 1/2 の格子幅の子格子を入れた水路の、通し・保存・再開。親格子と子格子の両方がバイト一致する(6)
#   rt_m4・rt_m5: 北と南の辺も開き、縁の幅を 4・5 セルに決めて、2 ステップだけ。縁の外の割合が 36 %・24 % になり、
#          警告は 24 % の方にだけ出る(境目は 25 %)。東の辺だけを開いた rt は 95 %(7)
#   rt_20・rt_30・rt_21・rt_31: 解きかた nh_solver = 2・3(1 つ目の数字)を、底面勾配項なし・あり(2 つ目の数字)で、2 s だけ。
#          砕波の判定は外し、収束の判定を 1e-12 にする。2 つの解きかたの水深が同じになる(8)
#   rtn_1・rtn_p: 既定の解きかたと底面勾配項で、子格子を入れて、4 s だけ。1 ランク・1 スレッドと、与えられたコマンド(-np が
#          なければ 3 スレッド)で、親格子と子格子の状態がバイト一致する(9)
sdir=$(dirname "$(readlink -f "$0")")
[ $# -ge 1 ] || { echo "usage: restart_check.sh <command to run encflow...>" >&2; exit 2; }
cmd=("$@")
one=("$@")       # 同じコマンドを 1 ランクで
for ((k = 0; k + 1 < ${#one[@]}; k++)); do [ "${one[k]}" = -np ] && one[k+1]=1; done
t_save=3.44      # 保存する時刻 (s)

make_param() {   # make_param <元> <先> <sed の式…>: 元を書き換えて先に置く。書き換わらない式があれば止まる
    local src=$1 dst=$2 e
    shift 2
    cp "$src" "$dst"
    for e in "$@"; do
        sed "$e" "$dst" > "$dst.tmp"
        cmp -s "$dst" "$dst.tmp" && { echo "ERROR: no line of $src matches $e" >&2; exit 1; }
        mv "$dst.tmp" "$dst"
    done
}
go() {   # go <組> <設定ファイル>
    "${cmd[@]}" "$2" > "Screen_$1.log" 2>&1 || { echo "ERROR: the run $1 failed (Screen_$1.log)" >&2; exit 1; }
}
run() {   # run <組> <保存先> <sed の式…>: param_rt.txt を書き換えて回す
    local c=$1 s=$2
    shift 2
    make_param param_rt.txt wrk_rt.txt "s/^  dir_result = 'result_rt'$/  dir_result = 'result_$c'/" \
        "s/^  dir_save = 'save_rt'$/  dir_save = 'save_$s'/" "$@"
    go "$c" wrk_rt.txt
}
run_nest() {   # run_nest <組> <保存先> <sed の式…>: 子格子を入れて回す。式は親格子と子格子の両方に当てる
    local c=$1 s=$2
    shift 2
    make_param param_rt.txt wrk_rtn.txt "s/^  dir_result = 'result_rt'$/  dir_result = 'result_$c'/" \
        "s/^  dir_save = 'save_rt'$/  dir_save = 'save_$s'/" "s/^  fn_nest = ''$/  fn_nest = 'nest_rt.txt'/" "$@"
    make_param param_rt_c.txt wrk_rtn_c.txt "s/^  dir_result = 'result_rt_c'$/  dir_result = 'result_${c}_c'/" \
        "s/^  dir_save = 'save_rt_c'$/  dir_save = 'save_${s}_c'/" "$@"
    go "$c" wrk_rtn.txt
}
margin() {   # margin <組>: 画面に出る縁の幅(セルの数)
    sed -n 's/^.*forced-boundary cells kept hydrostatic .* margin \([0-9]*\) cells.*$/\1/p' "Screen_$1.log" | head -1
}
share() {   # share <組>: 画面に出る、縁の外のセルの割合 (%)・数・水のあるセルの数と、警告の回数
    local s
    s=$(sed -n 's/^.*wet cells outside this margin, .*: \([0-9]*\) % (\([0-9]*\) of \([0-9]*\) cells .*$/\1 % = \2 of \3/p' "Screen_$1.log")
    echo "$s, $(grep -c 'swflow_enc_nh: the correction applies to only' "Screen_$1.log") warning(s)"
}
differs() {   # differs <保存先> <保存先>: 内容が違うファイルの名前
    local f
    for f in state.dat swflow_enc.dat; do cmp -s "save_$1/$f" "save_$2/$f" || printf ' %s' "save_$2/$f"; done
}
judge() {   # judge <判定の番号と文> <条件が成り立てば 0>
    if [ "$2" -eq 0 ]; then echo "$1 : PASS"; else echo "$1 : FAIL" >&2; rc=1; fi
}

python3 "$sdir/Bedmotion_inputs.py" rt > /dev/null || exit 1
rm -rf save_rt save_rt_s save_rt_h save_rtn save_rtn_c save_rtn_s save_rtn_s_c save_rt_[23][01] save_rtn_1* save_rtn_p*
stop="s/^  tt = 8$/  tt = $t_save/"
cont="s/^  f_state_restore = 0$/  f_state_restore = 1/"
go rt param_rt.txt
run rt_s rt_s "$stop"
run rt_r rt_s "$cont"
run rt_h rt_h "$stop" "s/^  f_nonhydrostatic = 1 .*$/  f_nonhydrostatic = 0/" "s/^  nh_break_visc = 1.44 .*$/  nh_break_visc = 0/"
run rt_hr rt_h "$cont" "s/^  tt = 8$/  tt = 4/"
run_nest rtn rtn
run_nest rtn_s rtn_s "$stop"
run_nest rtn_r rtn_s "$cont"
for m in 4 5; do
    run rt_m$m rt_m$m "s/^  tt = 8$/  tt = 0.04/" "s/^  nh_tol = 1.0e-8$/  nh_tol = 1.0e-8, nh_bc_margin = $m/" \
        "s/^  bc_eta_e = 1.0$/  bc_eta_e = 1.0, f_bc_n = 2, bc_eta_n = 1.0, f_bc_s = 2, bc_eta_s = 1.0/"
done
for k in 20 30 21 31; do
    run rt_$k rt_$k "s/^  tt = 8$/  tt = 2/" "s/^  nh_tol = 1.0e-8$/  nh_tol = 1.0e-12, nh_solver = ${k%?}, f_nh_slope = ${k#?}/" \
        "s/^  f_nh_breaking = 1$/  f_nh_breaking = 0/" "s/^  nh_break_visc = 1.44 .*$/  nh_break_visc = 0/"
done
par=("s/^  tt = 8$/  tt = 4/" "s/^  nh_tol = 1.0e-8$/  nh_tol = 1.0e-8, f_nh_slope = 1/")
nt=3
[ "${one[*]}" = "${cmd[*]}" ] || nt=${OMP_NUM_THREADS:-1}
(cmd=("${one[@]}"); export OMP_NUM_THREADS=1 ENCFLOW_EXPECT_NP=1; run_nest rtn_1 rtn_1 "${par[@]}") || exit 1
(export OMP_NUM_THREADS=$nt; run_nest rtn_p rtn_p "${par[@]}") || exit 1
rm -f wrk_rt.txt wrk_rtn.txt wrk_rtn_c.txt

rc=0
bad=$(differs rt rt_s)
[ -z "$bad" ]
judge "(3) restart while the bore advances and the bed rises: the state saved at 8 s is bit-identical to the straight run${bad:+ (differs:$bad)}" $?

m=$(margin rt) m_r=$(margin rt_r) m_h=$(margin rt_hr)
[ -n "$m" ] && [ "$m_r" = "$m" ]
judge "(4) the hydrostatic margin keeps the width of the first run: $m_r cells (first run: $m cells)" $?

lacks="the saved state lacks values that the non-hydrostatic correction carries"
grep -q "$lacks" Screen_rt_hr.log && ! grep -q "$lacks" Screen_rt_r.log && [ -n "$m_h" ] && [ "$m_h" != "$m" ]
judge "(5) restart from a hydrostatic run: it is announced, and the width follows the restored depth: $m_h cells (what (4) can tell)" $?

bad="$(differs rtn rtn_s)$(differs rtn_c rtn_s_c)"
[ -z "$bad" ]
judge "(6) restart with a nested grid of half the spacing: both states are bit-identical to the straight run${bad:+ (differs:$bad)}" $?

# 160 × 16 セルはどれも水がある。縁は開いた辺のセルから m セルまでなので、外は東の辺だけなら (159 - 7) × 16、
# 三辺なら (159 - m) × (14 - 2m) セル
s1=$(share rt) s2=$(share rt_m4) s3=$(share rt_m5)
[ "$s1" = "95 % = 2432 of 2560, 0 warning(s)" ] && [ "$s2" = "36 % = 930 of 2560, 0 warning(s)" ] && \
    [ "$s3" = "24 % = 616 of 2560, 1 warning(s)" ]
judge "(7) share of the wet cells outside the margin, warned of below 25 %: $s1; $s2; $s3" $?

# 2 つの解きかたの差は、丸めの大きさ。底面勾配項のありなしの差は、(8) が式の違いを見分ける力になる
d0=$(python3 "$sdir/Statediff.py" save_rt_20 save_rt_30) d1=$(python3 "$sdir/Statediff.py" save_rt_21 save_rt_31)
ds=$(python3 "$sdir/Statediff.py" save_rt_30 save_rt_31)
awk -v a="$d0" -v b="$d1" -v c="$ds" 'BEGIN { exit !(a != "" && b != "" && a <= 1e-10 && b <= 1e-10 && c >= 1e-3) }'
judge "(8) nh_solver = 2 and 3 reach the same depth (largest difference <= 1e-10 m): $d0 m, with the bed-slope terms $d1 m (these terms change it by $ds m)" $?

bad="$(differs rtn_1 rtn_p)$(differs rtn_1_c rtn_p_c)"
[ -z "$bad" ] && grep -q "solver=BiCGStab" Screen_rtn_p.log
judge "(9) the default solver with the bed-slope terms and a nested grid does not depend on the number of ranks or threads: both states are bit-identical${bad:+ (differs:$bad)}" $?
exit $rc
