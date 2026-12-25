# wqdisp の構成の一覧(Run.sh と Run_MPI.sh が source する)。名前の末尾の off は、分散の行を外した計算、rivergv は、river の
# すべてのセルに家屋の空隙率 0.5(fn_gv)を与えた計算
#   param_of <名前>: 設定ファイルの名前。off と rivergv の設定は、元の param_<名前>.txt から wrk_param_*.txt に作る
cases="u00 u22 u45 iso over sharp edge river rivergv long u00off u22off u45off edgeoff riveroff rivergvoff longoff"
param_of() { case $1 in *off|rivergv) echo "wrk_param_$1.txt" ;; *) echo "param_$1.txt" ;; esac; }
sed -e "s/^  fn_rw = .*/&\n  fn_gv = 'gv_river.txt'/" -e "s/'result_river'/'result_rivergv'/" param_river.txt > wrk_param_rivergv.txt
if ! grep -q "^  fn_gv = " wrk_param_rivergv.txt || ! grep -q "'result_rivergv'" wrk_param_rivergv.txt; then
    echo "ERROR: could not make wrk_param_rivergv.txt" >&2; exit 1
fi
for c in u00 u22 u45 edge river rivergv long; do
    sed -e '/^  wq_disp_/d' -e "s/'result_$c'/'result_${c}off'/" "$(param_of $c)" > wrk_param_${c}off.txt
    if grep -q "^  wq_disp_" wrk_param_${c}off.txt || ! grep -q "'result_${c}off'" wrk_param_${c}off.txt; then
        echo "ERROR: could not make wrk_param_${c}off.txt" >&2; exit 1
    fi
done
