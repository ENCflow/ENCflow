#!/bin/bash
# debris: MPI 実行(N ランク)+ 検定 + 逐次 save とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)
# state.dat は gather → rank0 書きのためランク数不変(バイト一致)のはず

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/serial_cmp.sh
. ../Scripts/mpi_env.sh "$NP"

export ENCFLOW_EXPECT_NP="$NP"
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param.txt | tee Screen.log || exit 1
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_debris.py" save || rc=1

if [ -d save_serial ]; then
    if cmp -s save/state.dat save_serial/state.dat; then
        echo "=== state.dat is bit-identical to the serial result (save_serial) ==="
    else
        serial_mismatch "save/state.dat" || rc=1
    fi
else
    echo "WARNING: save_serial not found (run ./Run.sh first)" >&2
fi

# 構成2: 江頭則
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_eg.txt | tee -a Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_debris.py" save_eg eg || rc=1
if [ -d save_eg_serial ]; then
    if cmp -s save_eg/state.dat save_eg_serial/state.dat; then
        echo "=== Egashira law: state.dat is bit-identical to the serial result ==="
    else
        serial_mismatch "save_eg/state.dat" || rc=1
    fi
else
    echo "WARNING: save_eg_serial not found (run ./Run.sh first)" >&2
fi

# 構成3: 高橋・中川則
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_tk.txt | tee -a Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_debris.py" save_tk eg || rc=1
if [ -d save_tk_serial ]; then
    if cmp -s save_tk/state.dat save_tk_serial/state.dat; then
        echo "=== Takahashi-Nakagawa law: state.dat is bit-identical to the serial result ==="
    else
        serial_mismatch "save_tk/state.dat" || rc=1
    fi
else
    echo "WARNING: save_tk_serial not found (run ./Run.sh first)" >&2
fi

# 構成4: 構成3 + 間隙水連行(f_dbwet=1)
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_tkwet.txt | tee -a Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_debris.py" save_tkwet wet || rc=1
if [ -d save_tkwet_serial ]; then
    if cmp -s save_tkwet/state.dat save_tkwet_serial/state.dat; then
        echo "=== pore-water entrainment: state.dat is bit-identical to the serial result ==="
    else
        serial_mismatch "save_tkwet/state.dat" || rc=1
    fi
else
    echo "WARNING: save_tkwet_serial not found (run ./Run.sh first)" >&2
fi

# 構成5: 構成1 + 掃流砂(土石流 E-D の後のハロ交換の回帰検定。developer.md §28.13)。
# 同じ MPI ビルドの np = 1 とのバイト一致を合否にする(ビルド内のランク数不変。
# 逐次の結果との比較は他の構成と同じ。既定のビルドでは不一致を不合格にする。serial_cmp.sh)
python3 "$sdir/make_fluv.py" > z_fluv.txt || exit 1
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_fluv.txt | tee -a Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_debris.py" save_fluv fluv || rc=1
if [ "$NP" != 1 ]; then
    tmp=$(mktemp)
    sed "s/dir_save = 'save_fluv'/dir_save = 'save_fluv_np1'/" param_fluv.txt > "$tmp"
    rm -rf save_fluv_np1
    ENCFLOW_EXPECT_NP=1 mpirun -np 1 $MPIRUN_OPTS ./encflow_mpi "$tmp" > Screen_fluv_np1.log 2>&1
    rc1=$?
    rm -f "$tmp"
    if [ $rc1 -ne 0 ]; then
        echo "ERROR: np=1 run of param_fluv.txt failed (Screen_fluv_np1.log)" >&2
        rc=1
    elif cmp -s save_fluv/state.dat save_fluv_np1/state.dat; then
        echo "=== with bed load: state.dat is bit-identical between np=$NP and np=1 ==="
    else
        echo "MISMATCH: save_fluv/state.dat differs between np=$NP and np=1 (depends on the number of ranks)" >&2
        rc=1
    fi
fi
if [ -d save_fluv_serial ]; then
    if cmp -s save_fluv/state.dat save_fluv_serial/state.dat; then
        echo "=== with bed load: state.dat is bit-identical to the serial result ==="
    else
        serial_mismatch "save_fluv/state.dat" || rc=1
    fi
else
    echo "WARNING: save_fluv_serial not found (run ./Run.sh first)" >&2
fi

# 構成6: 構成1 + 地下水計算と併用する間隙水(f_dbwet=2)
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_gw.txt | tee -a Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_debris.py" save_gw gw || rc=1
if [ -d save_gw_serial ]; then
    if cmp -s save_gw/state.dat save_gw_serial/state.dat; then
        echo "=== pore water with the groundwater computation: state.dat is bit-identical to the serial result ==="
    else
        serial_mismatch "save_gw/state.dat" || rc=1
    fi
else
    echo "WARNING: save_gw_serial not found (run ./Run.sh first)" >&2
fi

# 構成8: 構成6 の間隙水を f_dbwet=3(保持水の授受)にし、初期地下水 gw_sat0 を置く(developer.md §28.17)
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_gw3.txt | tee Screen_gw3.log || exit 1
set +o pipefail
cat Screen_gw3.log >> Screen.log
echo ""
python3 "$sdir/Check_debris.py" save_gw3 gw3 Screen_gw3.log || rc=1
if [ -d save_gw3_serial ]; then
    if cmp -s save_gw3/state.dat save_gw3_serial/state.dat; then
        echo "=== exchange of retained water and initial groundwater: state.dat is bit-identical to the serial result ==="
    else
        serial_mismatch "save_gw3/state.dat" || rc=1
    fi
else
    echo "WARNING: save_gw3_serial not found (run ./Run.sh first)" >&2
fi

# 構成7: 斜面等流の平衡濃度(水路は 300 行。developer.md §28.15)
python3 "$sdir/make_eq.py" z > z_eq.txt || exit 1
python3 "$sdir/make_eq.py" h > h_eq.txt || exit 1
rm -rf result_eq save_eq
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_eq.txt > Screen_eq.log 2>&1 \
    || { echo "ERROR: param_eq.txt (np=$NP) run failed" >&2; exit 1; }
python3 "$sdir/Check_debris_eq.py" save_eq || rc=1
if [ -d save_eq_serial ]; then
    if cmp -s save_eq/state.dat save_eq_serial/state.dat; then
        echo "=== equilibrium concentration of uniform slope flow: state.dat is bit-identical to the serial result ==="
    else
        serial_mismatch "save_eq/state.dat" || rc=1
    fi
else
    echo "WARNING: save_eq_serial not found (run ./Run.sh first)" >&2
fi

# 構成 11: 構成 7 の φ = 30° 版(石礫型と未成熟の境の勾配が φ とともに動く。developer.md §176.1)
python3 "$sdir/make_eq.py" z 30 > z_eq30.txt || exit 1
rm -rf result_eq30 save_eq30
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_eq30.txt > Screen_eq30.log 2>&1 \
    || { echo "ERROR: param_eq30.txt (np=$NP) run failed" >&2; exit 1; }
python3 "$sdir/Check_debris_eq.py" save_eq30 30 || rc=1
if [ -d save_eq30_serial ]; then
    if cmp -s save_eq30/state.dat save_eq30_serial/state.dat; then
        echo "=== equilibrium concentration of uniform slope flow (φ = 30°): state.dat is bit-identical to the serial result ==="
    else
        serial_mismatch "save_eq30/state.dat" || rc=1
    fi
else
    echo "WARNING: save_eq30_serial not found (run ./Run.sh first)" >&2
fi

# 構成 9・10: 高橋・中川則(f_dbed = 3)への追加(developer.md §28.18)。設定は make_tk.py が書く
python3 "$sdir/make_tk.py" || exit 1
for c in $(python3 "$sdir/make_tk.py" list); do
    rm -rf result_$c save_$c
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi p_$c.txt > Screen_$c.log 2>&1 \
        || { echo "ERROR: p_$c.txt (np=$NP) run failed (Screen_$c.log)" >&2; exit 1; }
    if [ -d save_${c}_serial ]; then
        if cmp -s save_$c/state.dat save_${c}_serial/state.dat; then
            echo "=== $c: state.dat is bit-identical to the serial result ==="
        else
            serial_mismatch "save_$c/state.dat" || rc=1
        fi
    else
        echo "WARNING: save_${c}_serial not found (run ./Run.sh first)" >&2
    fi
done
python3 "$sdir/Check_debris_tk.py" rate save_tk_un_a save_tk_un_b || rc=1
python3 "$sdir/Check_debris_tk.py" rate save_tk_ug_a save_tk_ug_b || rc=1
python3 "$sdir/Check_debris_tk.py" same save_tk_sg_1 save_tk_sg_0 || rc=1
python3 "$sdir/Check_debris_tk.py" eq save_tk_eq0 0 || rc=1
python3 "$sdir/Check_debris_tk.py" eq save_tk_eq1 1 || rc=1
exit $rc
