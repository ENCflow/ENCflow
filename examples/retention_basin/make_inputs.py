#!/usr/bin/env python3
"""examples/retention_basin の入力と設定を作る(make が呼ぶ。numpy だけを使う)。

  python3 make_inputs.py           data/ の入力と runs/param_<ケース>.txt・runs/cases.txt を書く
  python3 make_inputs.py fine      格子の確かめ(Δx = 25 m の計画規模の 2 ケース)の data_fine/ と
                                   runs/param_fine_<ケース>.txt・runs/cases_fine.txt を書く

同じ遊水域(川沿いの低地。2.0 km × 0.5 km)に、川の水を入れる「入れ方」だけを変えて、洪水のピークの下がり方を
比べる。値は現象を見やすくするための模式値で、特定の遊水地の再現ではない。

格子(Δx = 50 m、240 列 × 12 行。i は西から、j は北から):
  川     北端の 2 行(幅 100 m)の全ての列。西から東へ流れ、河床は勾配 1/1000(東端の河床 20 m)、粗度 0.03。
         両岸は領域マスクの外(壁)で、遊水域に面する区間だけ南岸が遊水域のセルに接する
  遊水域 列 41〜80(x = 2.0〜4.0 km)の行 3〜12(川の南の 500 m)。地盤は河床 + 1.5 m(川と同じ勾配で東へ下がる)、
         粗度 0.05。周りは領域マスクの外(周囲堤・山付き)
  境界   西端の 2 セルから流入(区間流入)。東端の 2 セルは水位規定で、流入の 40 分遅れの流量の等流水深の水位
         (下流端は危険箇所(x = 6 km)から 6 km 離す。遊水地で下がった流量との差の背水は危険箇所で 1 cm 程度)

川と遊水域の境(川のセルの南岸)を、堤防の仮想壁面(fn_bank。天端は絶対標高)で表す。入れ方:
  none     遊水地なし(天端 = 河床 + 7 m。越えない)
  natural  自然の遊水(天端 = 河床 + 3 m の自然堤防が遊水域の 2 km に続く。満杯の川(約 660 m³/s)から越える)
  kasumi   霞堤(天端 = 河床 + 7 m の堤防の、下流端の 150 m が開いている。川の水位が遊水域の地盤を越えると、
           開口から逆流で入る)
  low・mid・high  越流堤(遊水域の上流寄りの 600 m だけ天端を下げる。天端 = 河床 + 3.8・4.0・4.3 m(水平)。
           ほかは河床 + 7 m)
どの入れ方にも、遊水域の下流端に排水門(フラップ付きのカルバート 2 門。幅 4 m・高さ 2.5 m)を置く。

洪水(西端の流量。平水 200 m³/s、2 時間後から Q = 200 + (Qp − 200)(τ/tp)³ exp(3(1 − τ/tp))):
  small   Qp = 900 m³/s、tp = 6 h(遊水地を使わない大きさ)
  design  Qp = 1,500 m³/s、tp = 6 h(計画規模。危険箇所の流下能力 1,200 m³/s を 300 超える)
  long    Qp = 1,500 m³/s、tp = 12 h(同じピークで長い。量が 2 倍)
  double  design の洪水を 15 時間あけて 2 回
  exceed  Qp = 1,950 m³/s、tp = 6 h(計画を超える。design の 1.3 倍)
ケース名は <洪水>_<入れ方>(30 ケース)と、越流堤の係数を変えた感度の 2 ケース(<洪水>_mid_cw)。
"""
import math
import os
import sys

import numpy as np

L_RIV, W_RIV, W_BASIN = 12000.0, 100.0, 500.0   # 川の長さ・幅、遊水域の幅 (m)
X_B1, X_B2 = 2000.0, 4000.0              # 遊水域の x の範囲 (m)
X_OV1, X_OV2 = 2200.0, 2800.0            # 越流堤の x の範囲 (m)
L_KASUMI = 150.0                         # 霞堤の開口の長さ(遊水域の下流端から。m)
S_RIV, ZB_END, N_RIV, N_BASIN = 1.0 / 1000, 20.0, 0.03, 0.05
FLOOR = 1.5                              # 遊水域の地盤 = 河床 + 1.5 m
LEVEE = 7.0                              # 堤防の天端 = 河床 + 7 m
NATURAL = 3.0                            # 自然堤防の天端 = 河床 + 3 m
CRESTS = {'low': 3.8, 'mid': 4.0, 'high': 4.3}   # 越流堤の天端(越流堤の中央の河床から)
QB = 200.0                               # 平水 (m3/s)
FLOODS = {'small': (900.0, 6.0, False), 'design': (1500.0, 6.0, False), 'long': (1500.0, 12.0, False),
          'double': (1500.0, 6.0, True), 'exceed': (1950.0, 6.0, False)}
T_START, T_SECOND = 2.0, 15.0            # 立ち上がりの時刻 (h)、2 つ目の洪水の遅れ (h)
T_END = 60.0                             # 計算終了 (h)
LAG_OUT = 40.0                           # 下流端の水位に使う流量の遅れ (min)
BANK_CW_SENS = 0.28                      # 感度のケースの越流堤の係数(本間 0.35 の 0.8 倍)
CONFIGS = ('none', 'natural', 'kasumi', 'low', 'mid', 'high')
FINE_DX, FINE_CASES = 25.0, ('design_none', 'design_mid')   # 格子の確かめ(make fine)


def set_grid(dx):
    """格子の大きさ dx (m) から、列・行の数と位置の番号(1 から数える)を決める"""
    global DX, NX, NY, NR, I_B1, I_B2, I_OV1, I_OV2, I_K1
    DX = dx
    NX = int(round(L_RIV / dx))
    NR = int(round(W_RIV / dx))                      # 川の行数
    NY = NR + int(round(W_BASIN / dx))
    I_B1, I_B2 = int(round(X_B1 / dx)) + 1, int(round(X_B2 / dx))
    I_OV1, I_OV2 = int(round(X_OV1 / dx)) + 1, int(round(X_OV2 / dx))
    I_K1 = int(round((X_B2 - L_KASUMI) / dx)) + 1


def icell(x):
    """x (m) を含むセルの列(1 から)"""
    return int(x // DX) + 1


set_grid(50.0)


def xc(i):
    """列 i(1 から)のセルの中心の x (m)"""
    return (i - 0.5) * DX


def zbed(x):
    return ZB_END + S_RIV * (NX * DX - x)


def h_normal(q):
    """幅 100 m の広い矩形の等流水深(Manning、R = h)"""
    return (q / (NR * DX / N_RIV * math.sqrt(S_RIV))) ** 0.6


def flood(t_h, qp, tp, double):
    """西端の流量 (m3/s)。t_h は時刻 (h)"""
    def wave(t):
        tau = t - T_START
        if tau <= 0.0:
            return 0.0
        return (qp - QB) * (tau / tp) ** 3 * math.exp(3.0 * (1.0 - tau / tp))
    q = QB + wave(t_h)
    if double:
        q += wave(t_h - T_SECOND)
    return q


def write_matrix(path, a, fmt):
    with open(path, 'w') as f:
        for row in a:
            f.write(' '.join(fmt % v for v in row) + '\n')


def write_cells(path, cells):
    with open(path, 'w') as f:
        for i, j in cells:
            f.write('%d %d\n' % (i, j))


def inputs(ddir='data'):
    os.makedirs(ddir, exist_ok=True)
    z = np.zeros((NY, NX))
    mask = np.zeros((NY, NX), dtype=int)
    rn = np.full((NY, NX), N_BASIN)
    rw = np.zeros((NY, NX), dtype=int)
    h0 = np.zeros((NY, NX))
    for j in range(1, NY + 1):
        for i in range(1, NX + 1):
            zb = zbed(xc(i))
            if j <= NR:
                z[j - 1, i - 1], mask[j - 1, i - 1], rn[j - 1, i - 1] = zb, 1, N_RIV
                rw[j - 1, i - 1] = 1
                h0[j - 1, i - 1] = h_normal(QB)
            elif I_B1 <= i <= I_B2:
                z[j - 1, i - 1], mask[j - 1, i - 1] = zb + FLOOR, 1
            else:
                z[j - 1, i - 1] = zb + LEVEE + 3.0      # 領域マスクの外(値は使わない)
    write_matrix(ddir + '/z.txt', z, '%.3f')
    write_matrix(ddir + '/mask.txt', mask, '%d')
    write_matrix(ddir + '/rn.txt', rn, '%.3f')
    write_matrix(ddir + '/rw.txt', rw, '%d')
    write_matrix(ddir + '/h0.txt', h0, '%.4f')

    # 堤防の天端(絶対標高。川のセルに与え、遊水域に接する南岸の行 4 だけが効く)
    x_ov = 0.5 * (xc(I_OV1) + xc(I_OV2))
    for cfg in CONFIGS:
        bank = np.full((NY, NX), -999.0)
        for i in range(1, NX + 1):
            for j in range(1, NR + 1):
                bank[j - 1, i - 1] = zbed(xc(i)) + LEVEE
        for i in range(I_B1, I_B2 + 1):
            if cfg == 'natural':
                bank[NR - 1, i - 1] = zbed(xc(i)) + NATURAL
            elif cfg == 'kasumi' and i >= I_K1:
                bank[NR - 1, i - 1] = -999.0
            elif cfg in CRESTS and I_OV1 <= i <= I_OV2:
                bank[NR - 1, i - 1] = zbed(x_ov) + CRESTS[cfg]
        write_matrix(ddir + '/bank_%s.txt' % cfg, bank, '%.3f')

    # 境界のセル
    write_cells(ddir + '/cells_in.txt', [(1, j) for j in range(1, NR + 1)])
    write_cells(ddir + '/cells_out.txt', [(NX, j) for j in range(1, NR + 1)])
    # 洪水の時系列(10 分ごと)と下流端の水位
    for name, (qp, tp, dbl) in FLOODS.items():
        with open(ddir + '/q_%s.txt' % name, 'w') as f:
            for k in range(int(T_END * 6) + 1):
                f.write('%.1f %.3f\n' % (k * 10.0, flood(k / 6.0, qp, tp, dbl)))
        zb_out = zbed(xc(NX))
        with open(ddir + '/stage_%s.txt' % name, 'w') as f:
            for k in range(int(T_END * 6) + 1):
                t = k / 6.0 - LAG_OUT / 60.0
                f.write('%.1f %.4f\n' % (k * 10.0, zb_out + h_normal(flood(t, qp, tp, dbl))))


PARAM = """!======================================================================
! retention_basin: {title}
!   同じ遊水域(川の南の 2.0 km × 0.5 km)に、川の水を入れる入れ方を変えて洪水のピークの下がり方を比べる。
!   川は幅 100 m・勾配 1/1000・粗度 0.03、遊水域の地盤は河床 + 1.5 m。入れ方は堤防の天端の分布(fn_bank)で
!   変え、遊水域の下流端に排水門(フラップ付きのカルバート 2 門)を置く。make_inputs.py が書く(README.md)
!======================================================================
&list_sysparam
  f_gridsystem = 0
  dt = {dt}                  ! 時間刻み (s)(川の √(gh) + u ≈ 9〜11 m/s、Δx = {dx:.0f} m)
  t0 = 0
  tt_c = '{tend}h'
  dt_disp_c = '1h'
  dt_file_c = '30m'         ! 分布の出力(遊水域の貯留の時間変化に使う)
  dt_recrd_c = '5m'
  fn_geoinfo = '-'
  fn_enc = '-'
  fn_initial = '-'
  fn_boundary = '-'
  fn_channel = '-'
  fn_structure = '-'
  fn_record = '-'
  dir_data = '../{ddir}'
  dir_result = 'result_{case}'
  f_output_mode = 2         ! bil(float32)
  f_out_h = 1
  f_out_hmax = 1
/

&list_initial
  f_htype = 1
  fn_hinit = 'h0.txt'       ! 川に平水 200 m3/s の等流水深。遊水域は乾いている
/

&list_enc
  f_exflux_reduction = 1    ! 乾いた地面へ広がる浸水の先端の定石
/

&list_geoinfo
  nx = {nx}
  ny = {ny}
  dx = {dx}
  dy = {dx}
  f_ztype = 1
  fn_z = 'z.txt'
  f_rntype = 1
  fn_rn = 'rn.txt'          ! 川 0.03、遊水域 0.05
  f_masktype = 1
  fn_mask = 'mask.txt'      ! 川と遊水域だけを計算する(周りは壁)
  fn_rw = 'rw.txt'          ! 川のセル(堤防の仮想壁面を立てる)
/

&list_channel
  fn_bank = 'bank_{cfg}.txt'   ! 堤防の天端(絶対標高)。{cfg_note}
  f_bank_datum = 2
{cw_line}/

&list_bound_inflow
  fn_inflow_cell(1) = 'cells_in.txt'
  fn_inflow_val(1) = 'q_{flood}.txt'      ! 西端の流量(時刻 min, m3/s)
  inflow_dist(1) = 2
/

&list_bound_stage
  fn_stage_cell(1) = 'cells_out.txt'
  fn_stage_val(1) = 'stage_{flood}.txt'   ! 東端の水位(流入の 40 分遅れの流量の等流水深)
/

!======================================================================
! 排水門: 遊水域の下流端の 2 セルから、川のセルへ(フラップで川からの逆流を止める)
!======================================================================
&list_struct_culvert
{culverts}/

!======================================================================
! 計測: プローブ 1 越流堤の前の川、2 遊水域の下流端の前の川、3 遊水域の排水門の前、4 遊水域の上流寄り、
!   5 危険箇所(x = 6 km)の川、6 遊水域の上流の川(x = 1.5 km)
!   測線(実座標、南岸 → 北岸。下流向きが正): 1 遊水域の上流 x = 1.9 km、2 遊水域の下流 x = 4.1 km、
!   3 危険箇所 x = 6.0 km、4 下流端の手前 x = 11.0 km
!======================================================================
&list_record
  pbxytype = 0
  pbxy(:,1) = {p1i}, {nr}
  pbxy(:,2) = {p2i}, 1
  pbxy(:,3) = {p2i}, {p3j}
  pbxy(:,4) = {p4i}, {p4j}
  pbxy(:,5) = {p5i}, 1
  pbxy(:,6) = {p6i}, 1
  flxytype = 1
  flxy(:,1) = 1900.0, {ys}, 1900.0, {yn}
  flxy(:,2) = 4100.0, {ys}, 4100.0, {yn}
  flxy(:,3) = 6000.0, {ys}, 6000.0, {yn}
  flxy(:,4) = 11000.0, {ys}, 11000.0, {yn}
/
"""

CFG_NOTE = {
    'none': '遊水地なし(河床 + 7 m)',
    'natural': '自然の遊水(遊水域の 2 km が河床 + 3 m の自然堤防)',
    'kasumi': '霞堤(河床 + 7 m の堤防の下流端 150 m が開口)',
    'low': '越流堤(x = 2.2〜2.8 km の天端 = 河床 + {low} m)',
    'mid': '越流堤(x = 2.2〜2.8 km の天端 = 河床 + {mid} m)',
    'high': '越流堤(x = 2.2〜2.8 km の天端 = 河床 + {high} m)',
}
FLOOD_NOTE = {
    'small': '小さい洪水(ピーク 900 m3/s、立ち上がり 6 時間)',
    'design': '計画規模の洪水(ピーク 1,500 m3/s、立ち上がり 6 時間)',
    'long': '長い洪水(ピーク 1,500 m3/s、立ち上がり 12 時間)',
    'double': '二山の洪水(計画規模の洪水が 15 時間あけて 2 回)',
    'exceed': '計画を超える洪水(ピーク 1,950 m3/s、立ち上がり 6 時間)',
}


def culverts():
    lines = []
    for n, i in enumerate((I_B2 - 1, I_B2), start=1):
        zb = zbed(xc(i))
        lines += ['  culv_in_cell(:,1,%d) = %d, %d' % (n, i, NR + 1),
                  '  culv_out_cell(:,1,%d) = %d, %d' % (n, i, NR - 1),
                  '  culv_width(%d) = 4.0' % n,
                  '  culv_height(%d) = 2.5' % n,
                  '  culv_zin(%d) = %.3f' % (n, zb + FLOOR),
                  '  culv_zout(%d) = %.3f' % (n, zb + 0.3),
                  '  culv_length(%d) = 40.0' % n,
                  '  culv_flap(%d) = 1' % n]
    return '\n'.join(lines) + '\n'


def params(ddir='data', prefix='', only=None):
    os.makedirs('runs', exist_ok=True)
    cases = []
    runs = [(f, c, None) for f in FLOODS for c in CONFIGS] + [('design', 'mid', BANK_CW_SENS),
                                                              ('exceed', 'mid', BANK_CW_SENS)]
    for flood_name, cfg, cw in runs:
        case = '%s_%s' % (flood_name, cfg) + ('_cw' if cw else '')
        if only is not None and case not in only:
            continue
        case = prefix + case
        cfg_note = CFG_NOTE[cfg].format(**CRESTS)
        title = FLOOD_NOTE[flood_name] + '・' + cfg_note
        cw_line = ''
        if cw:
            title += '・越流の係数 %.2f' % cw
            cw_line = '  bank_cw = %.2f             ! 越流堤の越流の係数(本間 0.35 の 0.8 倍。感度のケース)\n' % cw
        txt = PARAM.format(title=title, case=case, tend=int(T_END), nx=NX, ny=NY, dx=DX, cfg=cfg,
                           cfg_note=cfg_note, cw_line=cw_line, flood=flood_name, culverts=culverts(),
                           ys='%.1f' % ((NY - NR) * DX), yn='%.1f' % (NY * DX), ddir=ddir,
                           dt='%.1f' % (DX / 25.0), nr=NR, p1i=icell(2475.0), p2i=icell(3925.0), p3j=NR + 2,
                           p4i=icell(2225.0), p4j=NR + int(round(300.0 / DX)), p5i=icell(5975.0),
                           p6i=icell(1475.0))
        with open('runs/param_%s.txt' % case, 'w') as f:
            f.write(txt)
        cases.append(case)
    with open('runs/cases%s.txt' % ('_' + prefix.rstrip('_') if prefix else ''), 'w') as f:
        f.write('\n'.join(cases) + '\n')
    return cases


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'fine':
        # 格子の確かめ: Δx = 25 m で計画規模の 2 ケース(data_fine/、runs/param_fine_<ケース>.txt)
        set_grid(FINE_DX)
        inputs('data_fine')
        cases = params('data_fine', 'fine_', FINE_CASES)
    else:
        inputs()
        cases = params()
    print('make_inputs: %d x %d cells (dx = %.0f m), %d cases' % (NX, NY, DX, len(cases)))


if __name__ == '__main__':
    main()
