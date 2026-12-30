#!/bin/bash
# saltledger: 全ケースの判定(Run.sh と Run_MPI.sh が呼ぶ)。結果ディレクトリは result_<ケース名>
#   ./Check_cases.sh
sdir=$(dirname "$(readlink -f "$0")")
C="python3 $sdir/Check_saltledger.py"
rc=0
# --- 台帳の閉合(全ケース)---
for c in sea sea2d evap pump0 pump1 pump2 xfer exin exingv lockgv lockwf exout gwsea lockgv_f0 lockwf_f0; do
    $C close result_$c || rc=1
done
# --- 経路ごとの値 ---
$C sea   result_sea 24 8 10 1 600 || rc=1                        # 海からの流入・流出、陸の水は全層が塩水
$C sea   result_sea2d 24 16 10 1 600 || rc=1                     # 同上(凹凸のある陸。満潮のとき)
$C sea   result_sea2d 24 16 10 3 600 || rc=1                     # 同上(潮が引いた後)
$C evap  result_evap 10000 0.5 2.7777777777777778e-5 10 7200 || rc=1   # 蒸発で縮んだ分が lost_surf
$C pump  result_pump0 3200 640 0 320 || rc=1                     # 運ばない: 取水側に残り、水深を下回った分が消える
$C pump  result_pump1 3200 0 960 0 || rc=1                       # 底層から先に: 塩水 0.3 m がすべて出る
$C pump  result_pump2 3200 192 768 0 || rc=1                     # 混合比: 汲んだ 0.8 m の 3 割
$C xfer  result_xfer 9 8 10 1 960 4 6 0.3 || rc=1                # 域内の転送: 西 → 東、合計は不変
$C exin  result_exin 6400 1920 640 || rc=1                       # 浸透の配分: 塩水 0.3 m が地下へ
$C exin  result_exingv 6400 1920 128 || rc=1                     # 家屋の空隙率 0.8: 体積を合わせて 0.3 m × 面積が地下へ
for f in "" _f0; do                                              # 底層の塩水の流れ(既定の形と、以前の形)
    $C lock result_lockgv$f 16 8 10 1 x 9 0.2 || rc=1            # 空隙率の違うセルを流れる: 体積は不変
    $C lock result_lockwf$f 8 16 10 1 y 8 0.1 || rc=1            # 幅の違う河道のセルを流れる: 体積は不変
done
$C pos   result_exout seep_m3 infil_m3 || rc=1                   # 湧出の配分と、窪地からの再浸透
$C pos   result_gwsea in_sea_gw_m3 || rc=1                       # 地下の海側境界
$C well  result_gwsea 0.2 || rc=1                                # 井戸が汲んだ水(塩水だけの帯水層)は揚水に数える
exit $rc
