#!/bin/bash
# scalarflux: スカラーを運ぶ流量の組み替え(f_scalar_flux)と浮遊砂の横の混合(susp_disp_t)の検定(逐次実行。developer.md §255)
#   ./Run.sh
# make_scalarflux.py が param_*.txt から作る 39 構成を回して(互いに独立なので、コアの数だけ 1 スレッドで同時に)、
# Check_scalarflux.py が理論と比べる。続けて、保存と再開(restart_check.sh)と、誤った設定が開始時に止まること、f_scalar_flux を
# 書かないときの扱いを確かめる。
# reference は持たない。結果は result_serial/・save_serial/ にも複製する(Run_MPI.sh のバイト比較用)
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_scalarflux.py" || exit 1
. "$sdir/cases.sh"
run1() {   # run1 <構成>
    rm -rf "result_$1" "save_$1"
    ./encflow "wrk_param_$1.txt" > "Screen_$1.log" 2>&1 || { echo "ERROR: $1 run failed (see Screen_$1.log)" >&2; return 1; }
}
export -f run1
echo "running $(echo $cases | wc -w) configurations"
echo $cases | tr ' ' '\n' | OMP_NUM_THREADS=1 xargs -P "$(nproc)" -I{} bash -c 'run1 {}' || exit 1
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}
python3 "$sdir/Check_scalarflux.py" || exit 1

echo "restart"
"$sdir/restart_check.sh" ./encflow || exit 1

# 誤った設定: 0 でない終了コードと、止まるときの文(ERROR: の行)の両方を確かめる
stop_case() {   # stop_case <止まるときの文> <元の設定> <sed の式…>
    local msg=$1 base=$2; shift 2
    sed "$@" -e "s|'result_$base'|'result_stop'|; s|'save_$base'|'save_stop'|" "wrk_param_$base.txt" > wrk_stop.txt
    rm -rf result_stop save_stop
    if ./encflow wrk_stop.txt > Screen_stop.log 2>&1; then
        echo "  FAIL the setting ran to the end; it must stop: $msg" >&2; exit 1
    fi
    grep -qF "ERROR: $msg" Screen_stop.log \
        || { echo "  FAIL the setting stopped without the message: $msg (see Screen_stop.log)" >&2; exit 1; }
    echo "  ok   stops: $msg"
}
echo "wrong settings"
stop_case "list_enc: f_scalar_flux must be 0(the water discharge on the eight links), 1(rearranged" mix -e 's|^  f_scalar_flux = 1|  f_scalar_flux = 2|'
stop_case "list_enc: f_scalar_flux = 1 needs the diagonal links (p_diagratio > 0)" mix -e 's|^&list_enc|&\n  p_diagratio = 0.0|'
stop_case "list_geomorph: susp_disp_t must be >= 0" mix -e 's|^  susp_disp_t = 0.6|  susp_disp_t = -0.6|'
stop_case "list_geomorph: susp_disp_l (along the flow) must be >= susp_disp_t (across the flow)" mix \
          -e 's|^  susp_disp_t = 0.6|  susp_disp_l = 0.1, susp_disp_t = 0.6|'
rm -rf result_stop save_stop wrk_stop.txt

# f_scalar_flux を書かない計算が、斜めのリンクのある格子では 1、4 近傍の格子(p_diagratio = 0)では 0 と書いた計算と同じになること
auto_case() {   # auto_case <書く値> <格子の説明> <sed の式…>
    local val=$1 what=$2 k e; shift 2
    for k in auto set; do
        case $k in
            auto) e='/^  f_scalar_flux = /d' ;;
            set)  e="s|^  f_scalar_flux = 1|  f_scalar_flux = $val|" ;;
        esac
        sed -e "$e" "$@" -e "s|'result_c11_022'|'result_$k'|; s|'save_c11_022'|'save_$k'|" wrk_param_c11_022.txt > "wrk_$k.txt"
        rm -rf "result_$k" "save_$k"
        ./encflow "wrk_$k.txt" > "Screen_$k.log" 2>&1 || { echo "ERROR: the $k run failed (see Screen_$k.log)" >&2; exit 1; }
    done
    [ "$(grep -c '^  f_scalar_flux = ' wrk_auto.txt)" = 0 ] && grep -q "^  f_scalar_flux = $val" wrk_set.txt \
        || { echo "ERROR: could not make the configurations with and without f_scalar_flux" >&2; exit 1; }
    diff -rq -x 'wrk_*' result_auto result_set > /dev/null \
        || { echo "  FAIL an omitted f_scalar_flux differs from $val $what" >&2; exit 1; }
    echo "  ok   an omitted f_scalar_flux gives the results of $val $what"
}
echo "the default of f_scalar_flux"
auto_case 1 "on the grid with diagonal links"
auto_case 0 "on the four-neighbour grid" -e 's|^&list_enc|&\n  p_diagratio = 0.0|'
rm -rf result_auto result_set save_auto save_set wrk_auto.txt wrk_set.txt

rm -rf result_serial save_serial && mkdir result_serial save_serial
for c in $cases; do
    cp -r "result_$c" "result_serial/$c"
    [ ! -d "save_$c" ] || cp -r "save_$c" "save_serial/$c"
done
echo "=== scalarflux verification PASS ==="
