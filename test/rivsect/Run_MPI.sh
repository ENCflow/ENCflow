#!/bin/bash
# rivsect: MPI 実行(N ランク)+ 検定 + 逐次の出力とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/serial_cmp.sh
. ../Scripts/mpi_env.sh "$NP"

python3 "$sdir/make_init.py" || exit 1

export ENCFLOW_EXPECT_NP="$NP"
rc=0
: > Screen.log
set -o pipefail
for p in p_*_def.txt p_*_noadv.txt p_*_edge.txt; do
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi "$p" | tee -a Screen.log || exit 1
done
set +o pipefail
echo ""
python3 "$sdir/Check_rivsect.py" || rc=1

# 逐次の出力(Run.sh が result_<断面>_<向き>_<構成>_serial/ に複製する)との比較
nd=0
nc=0
for d in result_*_serial; do
    [ -d "$d" ] || continue
    for f in "$d"/*.bil; do
        nc=$((nc + 1))
        cmp -s "$f" "${d%_serial}/$(basename "$f")" || nd=$((nd + 1))
    done
done
if [ $nc -gt 0 ]; then
    if [ $nd -eq 0 ]; then
        echo "=== rivsect: the $nc field outputs are bit-identical to the serial result ==="
    else
        serial_mismatch "field output ($nd / $nc files)" || rc=1
    fi
fi

exit $rc
