#!/usr/bin/env python3
# =====================================================================
# crossing: 川の立体交差(カルバートでつなぐ表し方)の検定の入力と設定を書く(developer.md §161)
#   python3 make_crossing.py         data_crossing/ と p_<case>.txt を書く
#   python3 make_crossing.py list    ケース名を並べる
#
#   41 × 41 セル(Δx = 10 m)。川 X(格子に載せる川)は j = 20..22 の 3 行を東西に通り、
#   川 Y(カルバートに通す川)は i = 20..22 の 3 列を南北に通る。Y は交差点の手前(j = 1..18)と
#   先(j = 24..41)に分かれ、間の行 j = 19・23 は河道でないセル(盛土・堤防)。Y の上流側の端の
#   (20..22, 18) と下流側の端の (20..22, 24) をカルバート 1 基(幅 2 m・高さ 5 m・長さ 20 m)で
#   つなぐ。初期は静水で、X は水深 2 m、Y の上流側 3 m、下流側 0.5 m。四周は壁で外へ出ない。
#   ケース:
#     dem    地形だけで川を表す(川床 0 m、まわりの地盤 10 m)。河道のモデルは使わない
#     bank   河道のモデル: 川のセルを河道マスク fn_rw(川床 0 m)、まわりの地盤は 1 m の低地で、
#            堤防の仮想壁面 bank0 = 5 m(天端 6 m)で仕切る
#     touch  比べ(悪い例): bank の行 j = 19 の (20..22, 19) も河道にして、Y の上流側が X に直接
#            接する。河道のセル同士の辺には壁が立たないので、2 本の川の水が混ざる
#     nowall 比べ(悪い例): bank から堤防(bank0)を除く。仕切りの行の地盤 1 m は水位より低く、
#            水が仕切りを越えて 2 本の川の水が混ざる
# =====================================================================
import os
import sys

NX = NY = 41
DX = 10.0
XROWS = (20, 21, 22)          # 川 X の行 j
YCOLS = (20, 21, 22)          # 川 Y の列 i
YUP = range(1, 19)            # Y の上流側の行(交差点の手前)
YDN = range(24, 42)           # Y の下流側の行(交差点の先)
GAP = (19, 23)                # 河道でない行(仕切り)
HX, HUP, HDN = 2.0, 3.0, 0.5  # 初期水深 (m)
CASES = ["dem", "bank", "touch", "nowall"]
MPI_CASES = ["dem", "bank"]


def kind(i, j, case):
    """'x' = 川 X、'u' / 'd' = 川 Y の上流側 / 下流側、'g' = 仕切りの行の Y の列、'l' = 陸"""
    if j in XROWS:
        return "x"
    if i in YCOLS:
        if j in YUP:
            return "u"
        if j in YDN:
            return "d"
        if case == "touch" and j == GAP[0]:
            return "u"
        return "g"
    return "l"


def write(path, rows):
    with open(path, "w") as f:
        for r in rows:
            f.write(" ".join(r) + "\n")


def grid(case, fn):
    # 1 行目が j = 1(ファイルの行 = j、列 = i)
    return [[fn(kind(i, j, case)) for i in range(1, NX + 1)] for j in range(1, NY + 1)]


PARAM = """!======================================================================
! crossing ({case}): 川の立体交差をカルバートでつなぐ表し方の検定(developer.md §161)
!   make_crossing.py が書く。説明は README.md
!======================================================================
&list_sysparam
  f_gridsystem = 0
  dt = 0.5
  t0 = 0
  tt = 3600
  dt_disp = 60
  dt_file = 600
  dt_recrd = 30
  fn_geoinfo = '-'
  fn_initial = '-'
  fn_structure = '-'
{chan_fn}  dir_data = 'data_crossing'
  dir_result = 'result_{case}'
  f_disp_debug = 1          ! S 列を全有効桁で表示
/

&list_initial
  f_htype = 1
  fn_hinit = 'hinit_{grp}.txt'
/

&list_geoinfo
  lx = {lx:.1f}
  ly = {lx:.1f}
  nx = {nx}
  ny = {nx}
  f_ztype = 1
  fn_z = 'z_{zgrp}.txt'
  f_rntype = 0
  rn0 = 0.03
{rw}/
{channel}
&list_struct_culvert
  culv_in_cell(:,1,1)  = 21, 18    ! A: Y の上流側の端(先頭が代表セル)
  culv_in_cell(:,2,1)  = 20, 18
  culv_in_cell(:,3,1)  = 22, 18
  culv_out_cell(:,1,1) = 21, 24    ! B: Y の下流側の端(先頭が代表セル)
  culv_out_cell(:,2,1) = 20, 24
  culv_out_cell(:,3,1) = 22, 24
  culv_width(1)  = 2.0             ! 断面幅 B (m)
  culv_height(1) = 5.0             ! 断面高 D (m。水深が届かないので常に自由水面の堰)
  culv_zin(1)  = 0.0               ! 呑口の敷高 (m)
  culv_zout(1) = 0.0               ! 吐口の敷高 (m)
  culv_length(1) = 20.0            ! 長さ (m)
/
"""


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "list":
        print(" ".join(CASES))
        return
    if len(sys.argv) > 1 and sys.argv[1] == "mpi":
        print(" ".join(MPI_CASES))
        return
    os.makedirs("data_crossing", exist_ok=True)
    land = {"dem": "10.0", "bank": "1.0"}
    for zg in ("dem", "bank"):
        write("data_crossing/z_%s.txt" % zg, grid(zg, lambda k: land[zg] if k in ("l", "g") else "0.0"))
    for cg in ("bank", "touch", "nowall"):
        write("data_crossing/z_%s.txt" % cg, grid(cg, lambda k: "1.0" if k in ("l", "g") else "0.0"))
        write("data_crossing/rw_%s.txt" % cg, grid(cg, lambda k: "0" if k in ("l", "g") else "1"))
    h0 = {"x": "%.1f" % HX, "u": "%.1f" % HUP, "d": "%.1f" % HDN, "g": "0.0", "l": "0.0"}
    for hg in ("dem", "touch"):
        write("data_crossing/hinit_%s.txt" % hg, grid(hg, lambda k: h0[k]))
    for case in CASES:
        chan = case != "dem"
        txt = PARAM.format(
            case=case, nx=NX, lx=NX * DX,
            grp="dem" if case != "touch" else "touch",
            zgrp=case,
            chan_fn="  fn_channel = '-'\n" if chan else "",
            rw="  fn_rw = 'rw_%s.txt'       ! 河道マスク(1: 河道)\n" % case if chan else "",
            channel=("&list_channel\n/\n" if case == "nowall" else
                     "&list_channel\n  bank0 = 5.0               ! 堤防の高さ(天端 = 堤内地 1 m + 5 m)\n/\n") if chan else "")
        with open("p_%s.txt" % case, "w") as f:
            f.write(txt)


if __name__ == "__main__":
    main()
