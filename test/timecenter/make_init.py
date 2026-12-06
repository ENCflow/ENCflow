#!/usr/bin/env python3
"""test/timecenter の入力と設定ファイルの生成(Run.sh・Run_MPI.sh が呼ぶ)。

時間中心 f_time_center = 1(移流項と連続式のエッジ水深を半ステップ先の値にする。developer.md §166)の
回帰と検定。2 つの構成を作る。

  dam : 閉じた水槽の部分ダム破壊(2 次元)。貯水池の水が堤体の開口から乾いた床へ出て、丘を回り込み、
        東の斜面を登る。丘には初めに薄い水の層を置き、層は斜面を流れ落ちて上から乾く。濡れていく所と
        乾いていく所・斜めの流れ・摩擦を含む。設定は param.txt(時間中心のほかは既定の値)で、Log.txt を
        reference と比べる。ここでは地盤高 d_dam/z.txt と初期水深 d_dam/h0.txt だけを書く。
  wave: 摩擦のない水平な床の一様流(水深 H、流速 U0)に置いた小さなガウス形の山(1 次元)。山は下流へ進む
        山と上流へ進む山に分かれ、線形の理論ではどちらも高さ a/2 を保つ。時間中心はこの高さが時間刻みに
        よらず、既定の形は時間刻みに比例して下流の山が高く、上流の山が低くなる(Check_timecenter.py)。
        時間中心の有無・時間刻み・エッジ水深の取り方 f_hcap_upwind を変えた p_<case>.txt を書く。

  python3 make_init.py        d_dam/・d_wave/ と p_<case>.txt を書く
  python3 make_init.py list   wave のケース名を 1 行ずつ出す
定数は Check_timecenter.py・Fig.py と対。dam の格子・時間は param.txt と同じ値にしてある
(Check_timecenter.py が param.txt と照合する)。
"""
import math
import os
import sys

G = 9.8

# --- dam: 閉じた水槽の部分ダム破壊 ---
DAM_NX, DAM_NY, DAM_DX = 60, 40, 5.0
DAM_DT, DAM_TT = 0.15, 60.0
DAM_E0 = 5.0                           # 貯水池の初期水位 (m。床は 0)
DAM_X1, DAM_X2 = 90.0, 100.0           # 堤体の x の範囲 (m。2 列)
DAM_ZC = 8.0                           # 堤体の天端 (m)
DAM_Y1, DAM_Y2 = 60.0, 100.0           # 開口の y の範囲 (m。南端が 0。8 行)
DAM_XB, DAM_SLOPE = 200.0, 0.05        # 東の斜面の下端の x (m) と勾配(東へ上る。堤体と斜面の間の床は 0)
DAM_MX, DAM_MY, DAM_MR, DAM_MH = 150.0, 130.0, 30.0, 6.0   # 丘の中心 x・y、半径、高さ (m。円錐。斜面の勾配 0.2)
DAM_FILM = 0.05                        # 丘に初めに置く水の層の厚さ (m)
DAM_RN = 0.02                          # マニングの粗度係数 (s/m^(1/3))
# プローブの x・y (m。セルの中心): 貯水池、開口、開口の東の床、東の斜面、丘の頂の近く、丘の斜面
DAM_PROBES = ((42.5, 152.5), (97.5, 82.5), (152.5, 62.5), (222.5, 102.5), (147.5, 132.5), (157.5, 122.5))

# --- wave: 一様流の上の小さな山 ---
WAVE_NX, WAVE_NY, WAVE_DX = 640, 8, 0.25
WAVE_H, WAVE_U0 = 1.0, 1.5             # 水深 (m)、流速 (m/s。+x 向き)
WAVE_A, WAVE_SIG, WAVE_X0 = 0.01, 2.0, 80.0   # 山の高さ・幅(標準偏差)・中心 (m)
WAVE_TT = 8.0
WAVE_DT = 1.0 / 64.0                   # 基準の時間刻み (s。クーラン数 0.29)
WAVE_DT_CN = 1.0 / 32.0                # クーラン数の警告を出す時間刻み (s。クーラン数 0.58)
# ケース名 → (f_time_center, 時間刻み, f_hcap_upwind)
WAVE_CASES = {
    "tc": (1, WAVE_DT, 0),
    "tc_dt": (1, WAVE_DT / 2, 0),
    "df": (0, WAVE_DT, 0),
    "df_dt": (0, WAVE_DT / 2, 0),
    "tc_up": (1, WAVE_DT, 1),
    "tc_up_dt": (1, WAVE_DT / 2, 1),
    "tc_cn": (1, WAVE_DT_CN, 0),
}


def dam_bed(x, y):
    """dam の地盤高 (m)。貯水池の床が 0。四則と平方根だけで作る(計算機によらず同じ値)。"""
    if x < DAM_X1:
        return 0.0
    if x < DAM_X2:
        return 0.0 if DAM_Y1 < y < DAM_Y2 else DAM_ZC
    z = DAM_SLOPE * (x - DAM_XB) if x > DAM_XB else 0.0
    r = math.sqrt((x - DAM_MX) ** 2 + (y - DAM_MY) ** 2)
    if r < DAM_MR:
        z += DAM_MH * (1.0 - r / DAM_MR)
    return z


def dam_depth(x, y):
    """dam の初期水深 (m)。堤体の西の貯水池に水位 DAM_E0 の水、丘に厚さ DAM_FILM の水の層を置く。"""
    if x < DAM_X1:
        return DAM_E0
    if math.sqrt((x - DAM_MX) ** 2 + (y - DAM_MY) ** 2) < DAM_MR:
        return DAM_FILM
    return 0.0


def wave_depth(x):
    """wave の初期水深 (m)。"""
    return WAVE_H + WAVE_A * math.exp(-(x - WAVE_X0) ** 2 / (2.0 * WAVE_SIG ** 2))


def write_grid(path, nx, ny, dx, val, fmt="%.8f"):
    """先頭行が北端(行 0 が南端)のテキストラスタ。val(x, y) はセル中心の値。"""
    rows = []
    for j in reversed(range(ny)):
        rows.append(" ".join(fmt % val((i + 0.5) * dx, (j + 0.5) * dx) for i in range(nx)))
    with open(path, "w") as f:
        f.write("\n".join(rows) + "\n")


def wave_param(name):
    tc, dt, hcap = WAVE_CASES[name]
    ym = (WAVE_NY // 2 - 0.5) * WAVE_DX
    west = "".join(f"  stage_cell(1:2,{k},1) = 1, {k}\n" for k in range(1, WAVE_NY + 1))
    east = "".join(f"  stage_cell(1:2,{k},2) = {WAVE_NX}, {k}\n" for k in range(1, WAVE_NY + 1))
    return f"""! test/timecenter の wave(make_init.py が書く。一様流の上の小さな山。README.md)
&list_sysparam
  dt = {dt!r}
  t0 = 0
  tt = {WAVE_TT:g}
  dt_disp = 1
  dt_file = {WAVE_TT:g}
  fn_geoinfo = '-'
  fn_initial = '-'
  fn_enc = '-'
  fn_boundary = '-'
  dir_data = 'd_wave'
  dir_result = 'result_{name}'
  f_output_mode = 2         ! 分布は bil(float32)で書く
  f_out_h = 1
  f_check_cfl = 0           ! クーラン数は監視だけ(tc_cn は 0.5 を超える)
/
&list_enc
  f_time_center = {tc}
  f_hcap_upwind = {hcap}
  p_diagratio = 0.0         ! 4 近傍(1 次元)
/
&list_initial
  f_htype = 1
  fn_hinit = 'h0.txt'
  f_uvtype = 0
  u0 = {WAVE_U0:g}
  v0 = 0
/
&list_geoinfo
  nx = {WAVE_NX}
  ny = {WAVE_NY}
  dx = {WAVE_DX:g}
  dy = {WAVE_DX:g}
  f_ztype = 0
  z0 = 0.0
  f_rntype = 0
  rn0 = 0.0                 ! 摩擦なし
/
&list_bound_stage
{west}  stage_eta(1) = {WAVE_H:g}
{east}  stage_eta(2) = {WAVE_H:g}
/
"""


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "list":
        print("\n".join(WAVE_CASES))
        return
    os.makedirs("d_dam", exist_ok=True)
    write_grid("d_dam/z.txt", DAM_NX, DAM_NY, DAM_DX, dam_bed)
    write_grid("d_dam/h0.txt", DAM_NX, DAM_NY, DAM_DX, dam_depth)
    os.makedirs("d_wave", exist_ok=True)
    write_grid("d_wave/h0.txt", WAVE_NX, WAVE_NY, WAVE_DX, lambda x, y: wave_depth(x), fmt="%.10f")
    for name in WAVE_CASES:
        with open(f"p_{name}.txt", "w") as f:
            f.write(wave_param(name))


if __name__ == "__main__":
    main()
