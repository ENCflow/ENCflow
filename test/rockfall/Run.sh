#!/bin/bash
# rockfall: 崩落と崖錐の検定(逐次実行)
#   ./Run.sh
# 合否は Check_rockfall.py・Check_talus.py・Check_cone.py。save*/ は save*_serial/ にも複製(Run_MPI.sh の比較用)

sdir=$(dirname "$(readlink -f "$0")")
../Scripts/Check_mode.sh serial || exit 1

python3 "$sdir/make_init.py" > zinit.txt

set -o pipefail
./encflow param.txt | tee Screen.log || exit 1
set +o pipefail
echo ""

rc=0
python3 "$sdir/Check_rockfall.py" save || rc=1
rm -rf save_serial && cp -r save save_serial
# 基岩版(rf_bedrock = 1。土層 0。z は param.txt とビット一致)
python3 "$sdir/make_init.py" --sdzero
./encflow param_bed.txt | tee Screen_bed.log || exit 1
echo ""
python3 "$sdir/Check_rockfall.py" save_bed result_bed bed=save || rc=1
rm -rf save_bed_serial && cp -r save_bed save_bed_serial
# 崖錐の溶食(§86.7): 第 0 段で崖錐を作って保存し、第 1 段で再開して一様な雨で溶かす
./encflow param_talus0.txt | tee Screen_talus0.log || exit 1
./encflow param_talus1.txt | tee Screen_talus1.log || exit 1
echo ""
python3 "$sdir/Check_talus.py" result_talus0 result_talus1 0.6666667 0.2 || rc=1
rm -rf result_talus1_serial && cp -r result_talus1 result_talus1_serial
# 窓版(rf_rc = 3 m)
./encflow param_rc.txt | tee Screen_rc.log || exit 1
echo ""
python3 "$sdir/Check_rockfall.py" save_rc result_rc rc=3 || rc=1
rm -rf save_rc_serial && cp -r save_rc save_rc_serial
# 支え方式(rf_fface = 0。柱の崩落)
./encflow param_face.txt | tee Screen_face.log || exit 1
echo ""
python3 "$sdir/Check_rockfall.py" save_face result_face rc=3 face=1 || rc=1
rm -rf save_face_serial && cp -r save_face save_face_serial
# 張り出し版(rf_uc = 0.5 m。降雨 + 乾式侵食)
./encflow param_uc.txt 2>&1 | tee Screen_uc.log || exit 1
echo ""
python3 "$sdir/Check_rockfall.py" save_uc result_uc rc=3 face=1 uc=Screen_uc.log hc=15 || rc=1
rm -rf save_uc_serial && cp -r save_uc save_uc_serial
# 海セル版(台地の西壁が海に面する)
python3 "$sdir/make_init.py" --sea
./encflow param_sea.txt 2>&1 | tee Screen_sea.log || exit 1
echo ""
python3 "$sdir/Check_rockfall.py" save_sea result_sea sea=Screen_sea.log || rc=1
rm -rf save_sea_serial && cp -r save_sea save_sea_serial
# 円錐(自由面の高さの測り方 rf_iso。§176): 円錐の山を崩し、軸方向と対角方向の斜面の勾配を限界の勾配と
# 比べる。向きによらない窓版・隣接版(rf_iso = 1)と、正方形の窓・隣接セルの段差(rf_iso = 0)の 4 構成と、
# 窓の半径が格子間隔の整数倍でない等方の窓(r_c = H_c = 1.4 m)と、円板の中の落差(rf_iso = 2。§176.11)
python3 "$sdir/make_init.py" --cone
for c in "cone hc=1 rc=1 iso=1" "cone_sq hc=1 rc=1 iso=0" "cone_adj hc=1 rc=0 iso=1" "cone_adjsq hc=1 rc=0 iso=0" \
         "cone_rc14 hc=1.4 rc=1.4 iso=1" "cone_disc hc=1 rc=1 iso=2"; do
    set -- $c
    set -o pipefail
    ./encflow param_$1.txt | tee Screen_$1.log || exit 1
    set +o pipefail
    echo ""
    python3 "$sdir/Check_cone.py" save_$1 $2 $3 $4 || rc=1
    rm -rf save_$1_serial && cp -r save_$1 save_$1_serial
done
# 曲がった断面の台地(rf_iso = 1 と 2。§176.11)
python3 "$sdir/make_init.py" --shoulder
for c in "shoulder iso=1" "shoulder_disc iso=2"; do
    set -- $c
    set -o pipefail
    ./encflow param_$1.txt | tee Screen_$1.log || exit 1
    set +o pipefail
    echo ""
    python3 "$sdir/Check_shoulder.py" save_$1 $2 || rc=1
    rm -rf save_$1_serial && cp -r save_$1 save_$1_serial
done

if [ $rc -eq 0 ]; then
    echo "=== rockfall verification PASS ==="
else
    echo "=== rockfall verification FAIL ===" >&2
fi
exit $rc
