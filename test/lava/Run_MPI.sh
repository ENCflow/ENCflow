#!/bin/bash
# lava: MPI 実行(N ランク)+ 検定 + 逐次 save とのビット一致確認
#   ./Run_MPI.sh [N](既定 2)
# state.dat / lavaflow.dat(温度モードは lavaflow_temp.dat も)は gather → rank0
# 書きのためランク数不変(バイト一致)のはず

NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh mpi || exit 1
. ../Scripts/serial_cmp.sh
. ../Scripts/mpi_env.sh "$NP"

python3 "$sdir/make_init.py" > zinit.txt
python3 "$sdir/make_init.py" wall > zwall.txt
python3 "$sdir/make_init.py" cool > cool_cells.txt
python3 "$sdir/make_init.py" run > zrun.txt
python3 "$sdir/make_init.py" runnz > wrk_zrunnz.txt
python3 "$sdir/make_init.py" x0 > wrk_zx0.txt
python3 "$sdir/make_init.py" x45 > wrk_zx45.txt
for k in x0c1 x0c2 x45c1 x45c2 ch0w1c ch0w3c ch45w1c ch45w3c; do
    python3 "$sdir/make_init.py" $k > wrk_$k.txt
done
for k in ch0w1 ch0w3 ch45w1 ch45w3; do
    python3 "$sdir/make_init.py" $k > wrk_z$k.txt
done

export ENCFLOW_EXPECT_NP="$NP"
rc=0

# 構成1: Huppert
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param.txt | tee Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_lava.py" save huppert || rc=1
if [ -d save_serial ]; then
    for f in state.dat lavaflow.dat; do
        if cmp -s save/$f save_serial/$f; then
            echo "=== Huppert: $f is bit-identical to the serial result ==="
        else
            serial_mismatch "save/$f" || rc=1
        fi
    done
else
    echo "WARNING: save_serial not found (run ./Run.sh first)" >&2
fi

# 構成2: Bingham 停止・固化
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_ty.txt | tee -a Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_lava.py" save_ty bingham || rc=1
if [ -d save_ty_serial ]; then
    for f in state.dat lavaflow.dat; do
        if cmp -s save_ty/$f save_ty_serial/$f; then
            echo "=== Bingham: $f is bit-identical to the serial result ==="
        else
            serial_mismatch "save_ty/$f" || rc=1
        fi
    done
else
    echo "WARNING: save_ty_serial not found (run ./Run.sh first)" >&2
fi

# 構成4: 塑性ドームの静止形(等方性)
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_dome.txt | tee -a Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_lava.py" save_dome dome || rc=1
if [ -d save_dome_serial ]; then
    for f in state.dat lavaflow.dat; do
        if cmp -s save_dome/$f save_dome_serial/$f; then
            echo "=== dome: $f is bit-identical to the serial result ==="
        else
            serial_mismatch "save_dome/$f" || rc=1
        fi
    done
else
    echo "WARNING: save_dome_serial not found (run ./Run.sh first)" >&2
fi

# 構成4': 構成4 と同じ入力を流動の 4 近傍(lv_diagratio = 0)で計算する対照(既定は 8 近傍の 9 点。§99)
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_dome4.txt | tee -a Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_lava.py" save_dome4 dome || rc=1
if [ -d save_dome4_serial ]; then
    for f in state.dat lavaflow.dat; do
        if cmp -s save_dome4/$f save_dome4_serial/$f; then
            echo "=== dome (4-neighbour control): $f is bit-identical to the serial result ==="
        else
            serial_mismatch "save_dome4/$f" || rc=1
        fi
    done
else
    echo "WARNING: save_dome4_serial not found (run ./Run.sh first)" >&2
fi

# 構成5: 壁の前の溶岩だまりの固化
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_wall.txt | tee -a Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_lava.py" save_wall wall || rc=1
if [ -d save_wall_serial ]; then
    for f in state.dat lavaflow.dat; do
        if cmp -s save_wall/$f save_wall_serial/$f; then
            echo "=== wall: $f is bit-identical to the serial result ==="
        else
            serial_mismatch "save_wall/$f" || rc=1
        fi
    done
else
    echo "WARNING: save_wall_serial not found (run ./Run.sh first)" >&2
fi

# 構成6: 固化した溶岩の下の土層の埋没
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_bury.txt | tee -a Screen.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_lava.py" save_bury bury || rc=1
if [ -d save_bury_serial ]; then
    for f in state.dat lavaflow.dat; do
        if cmp -s save_bury/$f save_bury_serial/$f; then
            echo "=== burial: $f is bit-identical to the serial result ==="
        else
            serial_mismatch "save_bury/$f" || rc=1
        fi
    done
else
    echo "WARNING: save_bury_serial not found (run ./Run.sh first)" >&2
fi

# 構成7: 静止した層の冷却(温度モード)
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_cool.txt | tee Screen_cool.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_lava.py" save_cool cool Screen_cool.log || rc=1
if [ -d save_cool_serial ]; then
    for f in state.dat lavaflow.dat lavaflow_temp.dat; do
        if cmp -s save_cool/$f save_cool_serial/$f; then
            echo "=== cooling: $f is bit-identical to the serial result ==="
        else
            serial_mismatch "save_cool/$f" || rc=1
        fi
    done
else
    echo "WARNING: save_cool_serial not found (run ./Run.sh first)" >&2
fi

# 構成8: 熱の移流(温度モード・冷却なし)と等温の計算 8'
set -o pipefail
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_adv.txt | tee Screen_adv.log || exit 1
mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_adv0.txt | tee Screen_adv0.log || exit 1
set +o pipefail
echo ""
python3 "$sdir/Check_lava.py" save_adv adv Screen_adv.log || rc=1
same=1
for f in state.dat lavaflow.dat; do
    cmp -s save_adv/$f save_adv0/$f || same=0
done
if [ $same -eq 1 ]; then
    echo "=== configuration 8': the flow in the temperature mode (β = 0, no cooling) is byte-identical to the isothermal run ==="
else
    echo "FAIL: lavaflow.dat / state.dat of configuration 8 differ from the isothermal run 8'" >&2
    rc=1
fi
if [ -d save_adv_serial ]; then
    for f in state.dat lavaflow.dat lavaflow_temp.dat; do
        if cmp -s save_adv/$f save_adv_serial/$f; then
            echo "=== advection: $f is bit-identical to the serial result ==="
        else
            serial_mismatch "save_adv/$f" || rc=1
        fi
    done
else
    echo "WARNING: save_adv_serial not found (run ./Run.sh first)" >&2
fi

# 構成9: 冷えて止まる流れ(温度モード Q・4Q と等温の対照 Q・4Q。同じ体積)
set -o pipefail
for c in run run4 runi runi4; do
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$c.txt | tee Screen_$c.log || exit 1
done
set +o pipefail
echo ""
python3 "$sdir/Check_lava.py" save_run run Screen_run.log Screen_run4.log || rc=1
if [ -d save_run_serial ]; then
    for c in run run4; do
        for f in state.dat lavaflow.dat lavaflow_temp.dat; do
            if cmp -s save_$c/$f save_${c}_serial/$f; then
                echo "=== flow that cools and stops ($c): $f is bit-identical to the serial result ==="
            else
                serial_mismatch "save_$c/$f" || rc=1
            fi
        done
    done
else
    echo "WARNING: save_run_serial not found (run ./Run.sh first)" >&2
fi

# 構成9n: 構成9 の温度モードの 2 本を ±1 mm の乱れのある斜面で(§97 の訂正)
set -o pipefail
for c in runnz run4nz; do
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$c.txt | tee Screen_$c.log || exit 1
done
set +o pipefail
echo ""
python3 "$sdir/Check_lava.py" - runnz Screen_runnz.log Screen_run4nz.log || rc=1
if [ -d save_runnz_serial ]; then
    for c in runnz run4nz; do
        for f in state.dat lavaflow.dat lavaflow_temp.dat; do
            if cmp -s save_$c/$f save_${c}_serial/$f; then
                echo "=== perturbed flow that cools and stops ($c): $f is bit-identical to the serial result ==="
            else
                serial_mismatch "save_$c/$f" || rc=1
            fi
        done
    done
else
    echo "WARNING: save_runnz_serial not found (run ./Run.sh first)" >&2
fi

# 構成10: 熱の横断の数値拡散(0°・45° のシート流、1 次風上と MUSCL。§97)
set -o pipefail
for c in x0 x0m x45 x45m; do
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$c.txt | tee Screen_$c.log || exit 1
done
set +o pipefail
echo ""
python3 "$sdir/Check_lava.py" - xdiff || rc=1
if [ -d save_x0_serial ]; then
    for c in x0 x0m x45 x45m; do
        for f in state.dat lavaflow.dat lavaflow_temp.dat; do
            if cmp -s save_$c/$f save_${c}_serial/$f; then
                echo "=== crosswind numerical diffusion of the heat ($c): $f is bit-identical to the serial result ==="
            else
                serial_mismatch "save_$c/$f" || rc=1
            fi
        done
    done
else
    echo "WARNING: save_x0_serial not found (run ./Run.sh first)" >&2
fi

# 構成10d: 構成10 を流動の 8 近傍の 9 点(d = 1/3)で(§99)
set -o pipefail
for c in x0d x0dm x45d x45dm; do
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$c.txt | tee Screen_$c.log || exit 1
done
set +o pipefail
echo ""
python3 "$sdir/Check_lava.py" - xdiff8 || rc=1
if [ -d save_x0d_serial ]; then
    for c in x0d x0dm x45d x45dm; do
        for f in state.dat lavaflow.dat lavaflow_temp.dat; do
            if cmp -s save_$c/$f save_${c}_serial/$f; then
                echo "=== crosswind numerical diffusion of the heat, 8 neighbours ($c): $f is bit-identical to the serial result ==="
            else
                serial_mismatch "save_$c/$f" || rc=1
            fi
        done
    done
else
    echo "WARNING: save_x0d_serial not found (run ./Run.sh first)" >&2
fi

# 構成11: 谷の通水能の向きによる差(8 近傍の 9 点と塞がれた配分の振り替え。§99)
set -o pipefail
for c in ch0w1 ch45w1 ch0w3 ch45w3 ch45w3q; do
    mpirun -np "$NP" $MPIRUN_OPTS ./encflow_mpi param_$c.txt | tee Screen_$c.log || exit 1
done
set +o pipefail
echo ""
python3 "$sdir/Check_lava.py" - chan || rc=1
if [ -d save_ch0w1_serial ]; then
    for c in ch0w1 ch45w1 ch0w3 ch45w3 ch45w3q; do
        for f in state.dat lavaflow.dat; do
            if cmp -s save_$c/$f save_${c}_serial/$f; then
                echo "=== conveyance of valleys ($c): $f is bit-identical to the serial result ==="
            else
                serial_mismatch "save_$c/$f" || rc=1
            fi
        done
    done
else
    echo "WARNING: save_ch0w1_serial not found (run ./Run.sh first)" >&2
fi
exit $rc
