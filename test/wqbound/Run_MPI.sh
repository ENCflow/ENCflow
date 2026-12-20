#!/bin/bash
# wqbound: MPI 実行 + 回帰テスト(水質の系外との出入りの台帳と水位規定セル。§30.9)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は ULP=0(CLAUDE.md 検証規律)。保存 → 再開が通しの計算と
# ビット一致すること(restart_check.sh)と、区間流入から入る量(§30.11)、分布面源の構成
# (param_map.txt。台帳の閉合と海セルを除く投入量。§187.2)も同じランク数で確かめる
# (規定水位の時系列の再開 rev は外す: param_rev.txt は 1 行の水路で、2 ランク以上の帯に分けられない)
sdir=$(dirname "$(readlink -f "$0")")
export FILES="Log.txt wq.csv"
"$sdir/../Scripts/Run_case.sh" mpi "$@" || exit 1

python3 Check_wqbound.py closure result || exit 1
python3 Check_wqbound.py paths result || exit 1
python3 Check_wqbound.py inflow result || exit 1

np=2
for a in "$@"; do case $a in ''|*[!0-9]*) ;; *) np=$a ;; esac; done
. "$sdir/../Scripts/mpi_env.sh" "$np"
export ENCFLOW_EXPECT_NP="$np"
"$sdir/restart_check.sh" --no-rev mpirun -np "$np" $MPIRUN_OPTS ./encflow_mpi || exit 1
python3 Check_wqbound.py inflow_series result_ser_all || exit 1

rm -rf result_map
mpirun -np "$np" $MPIRUN_OPTS ./encflow_mpi param_map.txt > Screen_map.log 2>&1 \
  || { echo "ERROR: param_map run failed" >&2; exit 1; }
python3 Check_wqbound.py closure result_map || exit 1
python3 Check_wqbound.py map result_map || exit 1

echo "=== wqbound verification PASS ==="
