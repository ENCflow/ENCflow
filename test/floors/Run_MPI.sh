#!/bin/bash
# floors: MPI 実行 + 回帰テスト(階を並べた格子と階段の堰。developer.md §156)
#   ./Run_MPI.sh [ランク数] [-u]
# 逐次 reference との比較は ULP=0(CLAUDE.md 検証規律)。階段のセルは 1 セルずつで、np = 4 では
# 階段 1・2 の行(j = 8)が帯の中にある。比べる列は Run.sh と同じ。構成 2(param_gate.txt)は N ランクと
# 1 ランクをバイト比較する
sdir=$(dirname "$(readlink -f "$0")")
export FILES="Log.txt structures/culvert0001.csv structures/culvert0002.csv"
export ULP=0
export MPIRUN_OPTS="--bind-to none"
export SKIPCOLS=4
"$sdir/../Scripts/Run_case.sh" mpi "$@" || exit 1

echo "Check_floors: result"
python3 Check_floors.py result || exit 1

# 構成 2(param_gate.txt。開度ルールの基準セル culv_gate_ref = 2。developer.md §156.7): N ランクと 1 ランク
# (同じ実行ファイル)の Log.txt・台帳・最後の分布 H をバイト比較する。基準セル (30, 13) はカルバート(j = 3)と
# 別の帯にあり、基準セルの水位を全ランクにそろえる経路を通る
NP=2
for a in "$@"; do case "$a" in [0-9]*) NP=$a ;; esac; done
rm -rf result_gate result_gate_np1
export ENCFLOW_EXPECT_NP="$NP"
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_gate.txt > Screen_gate.log 2>&1 || { echo "ERROR: param_gate.txt failed" >&2; exit 1; }
sed "s/^  dir_result = 'result_gate'/  dir_result = 'result_gate_np1'/" param_gate.txt > wrk_param_gate_np1.txt
export ENCFLOW_EXPECT_NP=1
mpirun -np 1 $MPIRUN_OPTS ./encflow_mpi wrk_param_gate_np1.txt >> Screen_gate.log 2>&1 || { echo "ERROR: param_gate.txt (np=1) failed" >&2; exit 1; }
rc=0
for f in Log.txt structures/culvert0001.csv H0012.txt; do
    if cmp -s "result_gate/$f" "result_gate_np1/$f"; then
        echo "  ok   result_gate/$f identical between np=$NP and np=1"
    else
        echo "FAIL: result_gate/$f differs between np=$NP and np=1" >&2
        rc=1
    fi
done
[ $rc -eq 0 ] || exit 1
python3 Check_floors.py --gate result_gate || exit 1

echo "=== floors verification PASS ==="
