# drifters の構成の一覧と、書き換えて作る設定(Run.sh と Run_MPI.sh が source する)
#   param_of <名前>: 設定ファイルの名前。cloudup(cloud を 1 次風上で計算したもの)と、forkspin(fork の流れだけを 40 分
#   計算して save_fork/ に保存するもの)の設定は、param_<名前>.txt から wrk_param_*.txt に作る。forkspin は fork より先に回す
cases="cloud cloudup pool flat chan weir forkspin fork"
param_of() { case $1 in cloudup|forkspin) echo "wrk_param_$1.txt" ;; *) echo "param_$1.txt" ;; esac; }
sed -e 's/^&list_enc$/&\n  f_scalar_scheme = 1/' -e "s/'result_cloud'/'result_cloudup'/" param_cloud.txt > wrk_param_cloudup.txt
sed -e 's/^  tt = 1200$/  tt = 2400/' -e 's/^  dt_file = 100$/  dt_file = 2400/' -e '/^  fn_drifters = /d' \
    -e 's/^  f_state_restore = 2 .*/  f_state_save = 1/' -e "s/'result_fork'/'result_forkspin'/" param_fork.txt > wrk_param_forkspin.txt
if ! grep -q '^  f_scalar_scheme = 1' wrk_param_cloudup.txt || ! grep -q "'result_cloudup'" wrk_param_cloudup.txt \
    || ! grep -q '^  tt = 2400$' wrk_param_forkspin.txt || ! grep -q '^  f_state_save = 1$' wrk_param_forkspin.txt \
    || grep -q '^  fn_drifters\|^  f_state_restore' wrk_param_forkspin.txt || ! grep -q "'result_forkspin'" wrk_param_forkspin.txt; then
    echo "ERROR: could not make the wrk_param_*.txt files" >&2; exit 1
fi
