#!/usr/bin/env python3
"""test/stg の入力と設定ファイルの生成(Run.sh・Run_MPI.sh が呼ぶ)。

STG 格子(f_gridsystem = 1。旧互換の比較用で凍結中。developer.md §7)が動き続けていることの検定。

  stg:     マスクなしの閉じた矩形の斜面(東へ下る勾配 0.02)に一様な雨を降らせ、力学波で流す。
           STG は外周の 1 列(i = 1, nx・j = 1, ny)を計算せず、そこには雨も入らない。計算する
           セル(i = 2..nx-1, j = 2..ny-1)の水量は、連続式が保存形なので、そこに降った雨の量に
           一致する。外周は高い壁(標高 WALL)にして、計算するセルから外周へ水が出ないようにする。
  stgmask: 同じ設定に領域マスク(f_masktype = 1。南東の隅の 5 × 5 セルを外す)を与える。
  stgwall: 同じ設定に海岸堤防(東端の計算する列 i = nx-1 を海側にして、一律の天端 seawall0)を与える。
  stgpond: 同じ設定にため池(西寄りの 3 × 3 セルに限界貯留高 0.05 m)を与える。
  stgenc:  同じ設定に ENC の設定(fn_enc = '-' と、&list_enc の非静水圧補正 f_nonhydrostatic = 1)を与える。
  stgchan: 同じ設定に河道の設定(fn_channel = '-' と、&list_channel の断面形 p_sect_m = 1.0)を与える。
  stgsalt: 同じ設定に淡塩2層(fn_salt = '-' と、&list_salt の地表の塩水層だけ f_salt_gw = 0)を与える。
           STG はこの 6 つに対応しないので、初期化で明示的に止まることを確かめる(Run.sh が終了コードと
           文言を見る)。

  python3 make_init.py        d_stg/ の地形・マスク・海側・ため池と p_stg*.txt(7 つ)を書く
定数は Check_stg.py と対。
"""
import os

NX, NY, DX = 40, 24, 10.0       # 格子(m)
S0 = 0.02                       # 斜面の勾配(東へ下る)
WALL = 20.0                     # 外周の壁の標高(m)
P = 60.0                        # 雨の強さ(mm/h。全期間一定)
TT = 1800                       # 計算時間(s)
SEA_I = NX - 1                  # 海側の列(p_stgwall.txt。計算する行 j = 2..ny-1)
SEAWALL0 = 1.0                  # 海岸堤防の一律の天端(m。絶対標高。f_seawall_datum の既定)
POND_I, POND_J = 5, 18          # ため池の中心のセル(p_stgpond.txt。3 × 3 セル)
RSCAP = 0.05                    # ため池の限界貯留高(m)

PARAM = """&list_sysparam
  f_gridsystem = 1           ! 格子システム(1: STG)
  f_govequation = 0          ! 力学波
  dt = 0.5                   ! 時間刻み(s)
  t0 = 0
  tt = {tt}
  dt_disp = 600
  dt_file = {tt}
  fn_geoinfo = '-'
  fn_initial = '-'
  fn_boundary = '-'
  fn_precip = '-'
  dir_data = 'd_stg'
  dir_result = 'result_{case}'
  f_output_mode = 3          ! テキスト + bil(Check_stg.py は float32 の bil で水量を数える)
  f_out_h = 1                ! 水深 H
/
&list_initial
  f_htype = 0
  f_uvtype = 0
  h0 = 0.0
  u0 = 0
  v0 = 0
/
&list_geoinfo
  lx = {lx}
  ly = {ly}
  nx = {nx}
  ny = {ny}
  f_ztype = 1
  fn_z = 'z.txt'
  f_rntype = 0
  rn0 = 0.03
{mask}/
&list_precip
  prtype = 1
  prval(:,1) = 0, {p}
  prval(:,2) = {tt}, {p}
/
"""


def write_matrix(fn, rows, fmt):
    with open(fn, "w") as f:
        for r in rows:
            f.write(" ".join(fmt % v for v in r) + "\n")


def main():
    os.makedirs("d_stg", exist_ok=True)
    z = []
    mask = []
    seaside = []
    rscap = []
    for j in range(1, NY + 1):
        zr, mr, sr, rr = [], [], [], []
        for i in range(1, NX + 1):
            inner = not (i in (1, NX) or j in (1, NY))
            if inner:
                zr.append(S0 * DX * (NX - i))
            else:
                zr.append(WALL)
            mr.append(0 if (i > NX - 5 and j > NY - 5) else 1)
            sr.append(1 if (inner and i == SEA_I) else 0)
            rr.append(RSCAP if (abs(i - POND_I) <= 1 and abs(j - POND_J) <= 1) else 0.0)
        z.append(zr)
        mask.append(mr)
        seaside.append(sr)
        rscap.append(rr)
    write_matrix("d_stg/z.txt", z, "%.4f")
    write_matrix("d_stg/mask.txt", mask, "%d")
    write_matrix("d_stg/seaside.txt", seaside, "%d")
    write_matrix("d_stg/rscap.txt", rscap, "%.2f")
    common = dict(tt=TT, lx=NX * DX, ly=NY * DX, nx=NX, ny=NY, p=P)
    with open("p_stg.txt", "w") as f:
        f.write(PARAM.format(case="stg", mask="  f_masktype = 0\n", **common))
    with open("p_stgmask.txt", "w") as f:
        f.write(PARAM.format(case="stgmask", mask="  f_masktype = 1\n  fn_mask = 'mask.txt'\n", **common))
    with open("p_stgwall.txt", "w") as f:
        f.write(PARAM.format(case="stgwall", mask="  f_masktype = 0\n  fn_seaside = 'seaside.txt'\n"
                             "  seawall0 = %.1f\n" % SEAWALL0, **common))
    with open("p_stgpond.txt", "w") as f:
        f.write(PARAM.format(case="stgpond", mask="  f_masktype = 0\n  fn_rscap = 'rscap.txt'\n", **common))
    text = PARAM.format(case="stgenc", mask="  f_masktype = 0\n", **common)
    assert "  fn_precip = '-'\n" in text   # fn_enc をこの行の後に足す
    text = text.replace("  fn_precip = '-'\n", "  fn_precip = '-'\n  fn_enc = '-'               ! ENC の設定(下の &list_enc)\n")
    with open("p_stgenc.txt", "w") as f:
        f.write(text + "&list_enc\n  f_nonhydrostatic = 1       ! 非静水圧補正(ENC の設定。STG は読まない)\n/\n")
    text = PARAM.format(case="stgchan", mask="  f_masktype = 0\n", **common)
    text = text.replace("  fn_precip = '-'\n", "  fn_precip = '-'\n  fn_channel = '-'           ! 河道の設定(下の &list_channel)\n")
    with open("p_stgchan.txt", "w") as f:
        f.write(text + "&list_channel\n  p_sect_m = 1.0             ! 河道の断面形(ENC の河道の機能。STG は読まない)\n/\n")
    text = PARAM.format(case="stgsalt", mask="  f_masktype = 0\n", **common)
    text = text.replace("  fn_precip = '-'\n", "  fn_precip = '-'\n  fn_salt = '-'              ! 淡塩2層(下の &list_salt)\n")
    with open("p_stgsalt.txt", "w") as f:
        f.write(text + "&list_salt\n  f_salt_gw = 0              ! 地表の塩水層だけ(地下水の計算を要さない)\n/\n")


if __name__ == "__main__":
    main()
