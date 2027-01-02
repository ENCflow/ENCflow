#!/usr/bin/env python3
"""test/borefront の入力と設定ファイルの生成(Run.sh・Run_MPI.sh が呼ぶ)。

段波の先頭だけに働く人工粘性 f_bore_visc = 1(developer.md §283)の回帰と検定。4 つの構成を作る。

  tank  : 浅い水のある閉じた水槽の部分ダム破壊(2 次元)。堤体の開口から出た段波が、四方へ広がり、乾いた丘と
          東の斜面にぶつかり、壁ではね返る。設定は param.txt で、Log.txt とプローブを reference と比べる。ここでは
          地盤高 d_tank/z.txt と初期水深 d_tank/h0.txt だけを書く。
  line  : 摩擦のない平らな床の、一様な流れ u0 に乗ったダム破壊(1 次元)。解は、止まった水のダム破壊の解(Stoker)を
          u0 t だけずらしたものなので、段波の形は u0 によらない。流れに沿う 2 辺は側方 Neumann(外にも同じ流れが続く)。
          粘性あり(on)・粘性なし(no。既定)・段波の先頭の流速を 4 段で計算し直す f_adaptive_runge = 1(rk)と、時間中心の
          併用(tc)・時間刻みの半分(dt)・強い段波(st が粘性あり、sn がなし)・北へ進む段波(ty)。
  steady: 起伏を越える定常の流れ(起伏の下流側に跳水がある)。粘性の有無で、落ち着いた後の流れを比べる。
  wave  : 閉じた水槽の小さな定在波。粘性が波を弱める分を、線形の波の見積りと比べる。

  python3 make_init.py        d_*/ と p_<case>.txt を書く
  python3 make_init.py list   line・steady・wave のケース名を 1 行ずつ出す
定数は Check_borefront.py・Fig.py と対。tank の格子・時間は param.txt と同じ値にしてある(Check_borefront.py が
param.txt と照合する)。
"""
import math
import os
import sys

G = 9.8

# --- tank: 浅い水のある閉じた水槽の部分ダム破壊 ---
TANK_NX, TANK_NY, TANK_DX = 60, 40, 5.0
TANK_DT, TANK_TT = 0.15, 60.0
TANK_E0, TANK_E1 = 5.0, 1.0            # 貯水池の水位と、その外の水位 (m。床は 0)
TANK_X1, TANK_X2, TANK_ZC = 90.0, 100.0, 8.0               # 堤体の x の範囲 (m。2 列) と天端 (m)
TANK_Y1, TANK_Y2 = 60.0, 100.0         # 開口の y の範囲 (m。南端が 0。8 行)
TANK_XB, TANK_SLOPE = 230.0, 0.05      # 東の斜面の下端の x (m) と勾配(水位 1 m の汀線は x = 250 m)
TANK_MX, TANK_MY, TANK_MR, TANK_MH = 150.0, 130.0, 30.0, 6.0   # 丘の中心 x・y、半径、高さ (m。円錐)
TANK_RN = 0.02                         # マニングの粗度係数 (s/m^(1/3))
# プローブの x・y (m。セルの中心): 貯水池、開口、開口の東、丘の南の裾、丘の北の陰、東の斜面
TANK_PROBES = ((42.5, 152.5), (97.5, 82.5), (152.5, 62.5), (152.5, 97.5), (152.5, 177.5), (252.5, 102.5))

# --- line: 一様な流れに乗ったダム破壊 ---
LINE_NX, LINE_NY, LINE_DX = 528, 8, 10.0
LINE_XD = 2100.0                       # 始めの段の位置 (m)
LINE_DT, LINE_TT, LINE_DTF = 0.5, 160.0, 5.0
WEAK = (5.697, 2.86)                   # 始めの水深 (m): 西側、東側(段波の段差 1.29 m、フルード数 1.33)
STRONG = (5.0, 0.5)                    # 強い段波(段差 1.48 m、フルード数 3.14)
U0 = (-2.0, -1.6, -0.8, 0.0, 2.0, 4.0)
ON = "  f_bore_visc = 1\n  f_adaptive_runge = 0\n"
NO = "  f_adaptive_runge = 0\n"
RK = "  f_adaptive_runge = 1\n"


def tag(u0):
    return ("m" if u0 < 0 else "p") + "%02d" % round(abs(u0) * 10)


# ケース名 → (u0, 始めの水深の組, 時間刻み, 段波の進む向き, &list_enc に書く行)
LINE_CASES = {}
for _u in U0:
    LINE_CASES["on_" + tag(_u)] = (_u, WEAK, LINE_DT, "x", ON)
for _u in U0:
    LINE_CASES["no_" + tag(_u)] = (_u, WEAK, LINE_DT, "x", NO)
for _u in U0:
    LINE_CASES["rk_" + tag(_u)] = (_u, WEAK, LINE_DT, "x", RK)
for _u in (-1.6, 0.0, 2.0):
    LINE_CASES["tc_" + tag(_u)] = (_u, WEAK, LINE_DT, "x", ON + "  f_time_center = 1\n")
LINE_CASES["dt_p40"] = (4.0, WEAK, LINE_DT / 2, "x", ON)
for _u in (-1.6, 0.0, 2.0):
    LINE_CASES["st_" + tag(_u)] = (_u, STRONG, LINE_DT, "x", ON)
for _u in (-1.6, 0.0, 2.0):
    LINE_CASES["sn_" + tag(_u)] = (_u, STRONG, LINE_DT, "x", NO)
LINE_CASES["ty_m16"] = (-1.6, WEAK, LINE_DT, "y", ON)

# --- steady: 起伏を越える定常の流れ ---
STD_NX, STD_NY, STD_DX = 125, 8, 5.0
STD_DT, STD_TT = 0.25, 1200.0
STD_Q, STD_HOUT = 22.5, 8.25           # 単位幅の流量 (m²/s) と下流端の水位 (m)
STD_XC, STD_ZC, STD_W = 250.0, 5.0, 50.0                   # 起伏の中心 (m)・高さ (m)・幅の半分 (m。放物線)
STD_RN = 0.02
STD_CASES = {"steady_on": ON, "steady_no": NO}

# --- wave: 閉じた水槽の小さな定在波 ---
WAVE_NX, WAVE_NY, WAVE_DX = 20, 8, 10.0                    # 水槽の長さ = 1 波長
WAVE_H = 10.0                          # 静水の水深 (m)
WAVE_DT = 0.5
WAVE_NP = 5                            # 計算する周期の数
WAVE_A = {"s": 0.1, "l": 0.5}          # 振幅 (m): 水深の 1 % と 5 %
WAVE_CASES = {"wave_%s_%s" % (a, k): (WAVE_A[a], o) for a in ("s", "l") for k, o in (("on", ON), ("no", NO))}


def stoker(hl, hr):
    """止まった水のダム破壊の解(Stoker 1957)の、中間の水深 hm・流速 um と、段波の速さ s。"""
    cl = math.sqrt(G * hl)

    def f(hm):
        return (hm - hr) * math.sqrt(G * (hm + hr) / (2.0 * hm * hr)) - 2.0 * (cl - math.sqrt(G * hm))
    a, b = hr, hl
    for _ in range(100):
        m = 0.5 * (a + b)
        a, b = (m, b) if f(m) < 0.0 else (a, m)
    hm = 0.5 * (a + b)
    um = 2.0 * (cl - math.sqrt(G * hm))
    return hm, um, hm * um / (hm - hr)


def line_exact(case, x, t):
    """line の解の水深 (m)。x は段波の進む向きの座標 (m)。"""
    u0, (hl, hr), _, _, _ = LINE_CASES[case]
    hm, um, s = stoker(hl, hr)
    cl, cm = math.sqrt(G * hl), math.sqrt(G * hm)
    v = (x - LINE_XD) / t - u0
    if v <= -cl:
        return hl
    if v <= um - cm:
        return (2.0 * cl - v) ** 2 / (9.0 * G)
    return hm if v < s else hr


def tank_bed(x, y):
    """tank の地盤高 (m)。四則と平方根だけで作る(計算機によらず同じ値)。"""
    if x < TANK_X1:
        return 0.0
    if x < TANK_X2:
        return 0.0 if TANK_Y1 < y < TANK_Y2 else TANK_ZC
    z = TANK_SLOPE * (x - TANK_XB) if x > TANK_XB else 0.0
    r = math.sqrt((x - TANK_MX) ** 2 + (y - TANK_MY) ** 2)
    if r < TANK_MR:
        z += TANK_MH * (1.0 - r / TANK_MR)
    return z


def tank_depth(x, y):
    """tank の初期水深 (m)。貯水池は水位 TANK_E0、その外は水位 TANK_E1(丘と斜面の、それより高い所は乾燥)。"""
    return max((TANK_E0 if x < TANK_X1 else TANK_E1) - tank_bed(x, y), 0.0)


def steady_bed(x):
    """steady の地盤高 (m)。"""
    return max(STD_ZC * (1.0 - ((x - STD_XC) / STD_W) ** 2), 0.0)


def wave_eta(x, a):
    """wave の始めの水面の高さ (m)。水槽の両端が腹の、1 波長の定在波。"""
    return a * math.cos(2.0 * math.pi * x / (WAVE_NX * WAVE_DX))


def wave_period():
    return WAVE_NX * WAVE_DX / math.sqrt(G * WAVE_H)


def write_grid(path, nx, ny, dx, val, fmt="%.8f"):
    """先頭行が北端(行 0 が南端)のテキストラスタ。val(x, y) はセル中心の値。"""
    rows = []
    for j in reversed(range(ny)):
        rows.append(" ".join(fmt % val((i + 0.5) * dx, (j + 0.5) * dx) for i in range(nx)))
    with open(path, "w") as f:
        f.write("\n".join(rows) + "\n")


def param(case, what, dt, tt, dtf, grid, enc, initial, geo, tail="", names=""):
    nx, ny, dx = grid
    return f"""! test/borefront の {what}(make_init.py が書く。README.md)
&list_sysparam
  dt = {dt!r}
  t0 = 0
  tt = {tt!r}
  dt_disp = {tt / 4!r}
  dt_file = {dtf!r}
  fn_geoinfo = '-'
  fn_initial = '-'
  fn_enc = '-'
{names}  dir_data = 'd_{case.split("_")[0] if case.startswith(("steady", "wave")) else "line"}'
  dir_result = 'result_{case}'
  f_output_mode = 2         ! 分布は bil(float32)で書く
  f_out_h = 1
  f_out_u = 1
/
&list_enc
{enc}/
&list_initial
{initial}/
&list_geoinfo
  nx = {nx}
  ny = {ny}
  dx = {dx:g}
  dy = {dx:g}
{geo}/
{tail}"""


def line_param(case):
    u0, hs, dt, axis, enc = LINE_CASES[case]
    n = (LINE_NX, LINE_NY) if axis == "x" else (LINE_NY, LINE_NX)
    # v は南向きが正なので、北へ進む段波では符号を変える
    ini = "  f_htype = 1\n  fn_hinit = 'h_%s_%s.txt'\n  f_uvtype = 0\n  %s = %r\n" \
        % ("weak" if hs == WEAK else "strong", axis, "u0" if axis == "x" else "v0", u0 if axis == "x" else -u0)
    geo = "  f_ztype = 0\n  z0 = 0.0\n  f_rntype = 0\n  rn0 = 0.0                 ! 摩擦なし\n"
    side = "&list_bound_edge\n  f_bc_%s = 3                ! 側方 Neumann\n  f_bc_%s = 3\n/\n" % (("n", "s") if axis == "x" else ("w", "e"))
    return param(case, "line", dt, LINE_TT, LINE_DTF, n + (LINE_DX,), enc, ini, geo, side, "  fn_boundary = '-'\n")


def steady_param(case):
    west = "".join("  inflow_cell(1:2,%d,1) = 1, %d\n" % (k, k) for k in range(1, STD_NY + 1))
    east = "".join("  stage_cell(1:2,%d,1) = %d, %d\n" % (k, STD_NX, k) for k in range(1, STD_NY + 1))
    q = STD_Q * STD_NY * STD_DX
    tail = (f"&list_bound_inflow\n{west}  inflow_val(:,1,1) = 0, {q:g}        ! 流量 (m3/s)。一定\n/\n"
            f"&list_bound_stage\n{east}  stage_eta(1) = {STD_HOUT:g}\n/\n")
    ini = "  f_htype = 2               ! 始めの水面は水平\n  e0 = %g\n  f_uvtype = 0\n" % STD_HOUT
    geo = "  f_ztype = 1\n  fn_z = 'z.txt'\n  f_rntype = 0\n  rn0 = %g\n" % STD_RN
    return param(case, "steady", STD_DT, STD_TT, STD_TT / 10, (STD_NX, STD_NY, STD_DX), STD_CASES[case], ini, geo, tail,
                 "  fn_boundary = '-'\n")


def wave_param(case):
    a, enc = WAVE_CASES[case]
    n = round(WAVE_NP * wave_period() / WAVE_DT)
    ini = "  f_htype = 1\n  fn_hinit = 'h_%g.txt'\n  f_uvtype = 0\n" % a
    geo = "  f_ztype = 0\n  z0 = 0.0\n  f_rntype = 0\n  rn0 = 0.0                 ! 摩擦なし\n"
    return param(case, "wave", WAVE_DT, n * WAVE_DT, WAVE_DT, (WAVE_NX, WAVE_NY, WAVE_DX), enc, ini, geo)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "list":
        print("\n".join(list(LINE_CASES) + list(STD_CASES) + list(WAVE_CASES)))
        return
    for d in ("d_tank", "d_line", "d_steady", "d_wave"):
        os.makedirs(d, exist_ok=True)
    write_grid("d_tank/z.txt", TANK_NX, TANK_NY, TANK_DX, tank_bed)
    write_grid("d_tank/h0.txt", TANK_NX, TANK_NY, TANK_DX, tank_depth)
    for name, (hl, hr) in (("weak", WEAK), ("strong", STRONG)):
        write_grid("d_line/h_%s_x.txt" % name, LINE_NX, LINE_NY, LINE_DX, lambda x, y: hl if x < LINE_XD else hr)
        write_grid("d_line/h_%s_y.txt" % name, LINE_NY, LINE_NX, LINE_DX, lambda x, y: hl if y < LINE_XD else hr)
    write_grid("d_steady/z.txt", STD_NX, STD_NY, STD_DX, lambda x, y: steady_bed(x))
    for a in WAVE_A.values():
        write_grid("d_wave/h_%g.txt" % a, WAVE_NX, WAVE_NY, WAVE_DX, lambda x, y: WAVE_H + wave_eta(x, a), fmt="%.10f")
    for cases, put in ((LINE_CASES, line_param), (STD_CASES, steady_param), (WAVE_CASES, wave_param)):
        for case in cases:
            with open("p_%s.txt" % case, "w", encoding="utf-8") as f:
                f.write(put(case))


if __name__ == "__main__":
    main()
