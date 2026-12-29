#!/usr/bin/env python3
"""wallsed: 堤防の仮想壁面(河道の堤防・海岸堤防)を掃流砂が通らないことの検定の入力(developer.md §207)

  python3 make_wallsed.py        入力の分布と、構成ごとのパラメータ wrk_<過程>_<壁>.txt を作る(作るファイルの名前は wrk_ で始まる)
  python3 make_wallsed.py list   構成の名前を 1 行ずつ書く

閉じた浜(400 m × 240 m、Δx = 10 m、勾配 0.04。北が陸)を、途中に段のある南北の壁で西と東に分ける。
壁(WALLS):
  none   壁なし(壁があるときと比べる)
  bank   河道の堤防: 西側を河道(fn_rw)にし、西側のセルに天端を与える(&list_channel の fn_bank)
  swall  海岸堤防:   西側を海側(fn_seaside)にし、東側のセルに天端を与える(fn_seawall)
天端は、標高 0.3 m と「そのセルの地盤 + 0.5 m」の高い方。
土砂の過程(PROCS)。どれも辺の流量で土砂を動かすので、壁を通らなければ、西側と東側それぞれの土砂の体積が保たれる:
  fluv   掃流砂(西側の水位を 1.5 m、東側を −0.5 m にして、水に壁を越えさせる)。幾何の通過幅で配る(fluv_route = 0)
  route  fluv と同じで、掃流砂を辺の水の流量に沿って配る(fluv_route = 1。既定と同じ配り方)
  mix    fluv と同じで、混合粒径(f_bedmix = 1。配り方は既定)
  berode fluv と同じ流れの側岸侵食(掃流砂は限界値を上げて止める)
  wave   静水で、沖の波による沿岸漂砂(fn_wave)
  swash  静水で、波浪場の遡上域の輸送(f_wfswash = 1)
Check_wallsed.py と Fig.py は、ここの定数と関数を使う。
"""
import sys

NX, NY, DX = 40, 24, 10.0
IW1, IW2, JW = 20, 22, 14     # 壁は、行 1〜JW では列 IW1 の東、行 JW+1〜NY では列 IW2 の東
SLOPE, Y0 = 0.04, 140.0       # 地盤高 z = SLOPE (y − Y0)。y は南端からの距離(行 1 が北)
CREST, FREE = 0.3, 0.5        # 天端の標高と、地盤から天端までの高さの下限
E_WEST, E_EAST = 1.5, -0.5    # 越流させる構成の初期水位(西側・東側)
SD0 = 10.0
WALLS = ('none', 'bank', 'swall')
PROCS = ('fluv', 'route', 'mix', 'berode', 'wave', 'swash')
FLOW = {'fluv': True, 'route': True, 'mix': True, 'berode': True, 'wave': False, 'swash': False}
MORFAC = {True: 1, False: 10}
TT = {True: 300, False: 60}   # 計算する時間 (s)


def is_west(i, j):
    """セル (i, j)(1 始まり)が壁の西側か。"""
    return i <= (IW1 if j <= JW else IW2)


def y_of(j):
    return (NY - j + 0.5) * DX


def z_of(i, j):
    return SLOPE * (y_of(j) - Y0)


def eta_of(i, j, proc):
    if not FLOW[proc]:
        return 0.0
    return E_WEST if is_west(i, j) else E_EAST


def h_of(i, j, proc):
    return max(eta_of(i, j, proc) - z_of(i, j), 0.0)


def at_wall(i, j):
    """壁の向こう側のセルに 8 近傍で接するか。"""
    for jn in range(max(j - 1, 1), min(j + 1, NY) + 1):
        for i_n in range(max(i - 1, 1), min(i + 1, NX) + 1):
            if is_west(i_n, jn) != is_west(i, j):
                return True
    return False


def crest_of(i, j):
    return max(CREST, z_of(i, j) + FREE)


def write(name, fn, fmt='%.6f'):
    with open(name, 'w') as f:
        for j in range(1, NY + 1):
            f.write(' '.join(fmt % fn(i, j) for i in range(1, NX + 1)) + '\n')


BED = "  f_fluvial = 1\n  f_qbform = 1             ! 芦田・道上の式\n  fluv_d50 = 0.0005\n"
STOP = "  fluv_tausc = 100.0       ! 掃流砂を止めて、この過程だけを見る\n"
GEO = {
    'fluv': BED + "  fluv_tausc = 0.05\n  fluv_route = 0           ! 幾何の通過幅で配る(route と対にして、2 つの配り方を調べる)\n",
    'route': BED + "  fluv_tausc = 0.05\n  fluv_route = 1           ! 辺の水の流量に沿って配る\n",
    'mix': BED + "  fluv_tausc = 0.05\n  f_bedmix = 1             ! 混合粒径\n"
                 "  bmix_d(1:3) = 0.0002, 0.0005, 0.002\n  bmix_frac0(1:3) = 0.3, 0.4, 0.3\n",
    'berode': BED + STOP + "  f_berode = 1             ! 側岸侵食\n  berode_kb = 1.0e-4\n  berode_tausc = 0.05\n"
                           "  berode_m = 1.0\n",
    'wave': BED + STOP,
    'swash': BED + STOP + "  f_wfsed = 1\n  f_wfswash = 1            ! 遡上域の輸送\n  wfswash_tanbe = 0.1\n",
}
LISTS = {
    'wave': "&list_wave\n  wave_h0 = 1.0\n  wave_t = 8.0\n  wave_dir = 60.0          ! 北東へ進む波(東から反時計回り)\n/\n\n",
    'swash': "&list_wavefield\n  wf_bc_side = 2, 2, 0, 1  ! 西・東は側方 Neumann、北は吸収、南から入射\n  wf_hm0 = 1.0\n"
             "  wf_trep = 8.0\n  wf_dir = 60.0\n  wf_spread = 0.0          ! 単一方向\n  dt_wave = 60\n"
             "  wf_flow = 0              ! 流れには働かせない\n/\n\n",
}
FN = {'wave': "  fn_wave = '-'\n", 'swash': "  fn_wavefield = '-'\n"}


def param(proc, wall):
    flow = FLOW[proc]
    tag = proc + '_' + wall
    tt = TT[flow]
    geoinfo = {'none': '', 'bank': "  fn_rw = 'wrk_rw.txt'\n",
               'swall': "  fn_seaside = 'wrk_side.txt'\n  fn_seawall = 'wrk_crest_s.txt'\n  f_seawall_datum = 2\n"}[wall]
    channel = "&list_channel\n  fn_bank = 'wrk_crest_b.txt'\n  f_bank_datum = 2\n/\n\n" if wall == 'bank' else ''
    init = "  f_htype = 1\n  fn_hinit = 'wrk_h.txt'\n" if flow else "  f_htype = 2\n  e0 = 0.0\n"
    return f"""!======================================================================
! wallsed 構成 {tag}: 堤防の仮想壁面と掃流砂の検定(make_wallsed.py が作る。developer.md §207)
!======================================================================
&list_sysparam
  f_gridsystem = 0
  dt = 0.25
  t0 = 0
  tt = {tt}
  dt_disp = {tt // 5}
  dt_file = {tt}
  dt_recrd = {tt}
  fn_geoinfo = '-'
  fn_initial = '-'
  fn_enc = '-'
  fn_geomorph = '-'
{"  fn_channel = '-'" + chr(10) if wall == 'bank' else ''}{FN.get(proc, '')}  dir_result = 'result_{tag}'
  dir_save = 'save_{tag}'
  f_state_save = 1
  f_check_cfl = 0
/

&list_enc
/

&list_initial
{init}/

&list_geoinfo
  nx = {NX}
  ny = {NY}
  dx = {DX}
  dy = {DX}
  f_ztype = 1
  fn_z = 'wrk_z.txt'
  f_rntype = 0
  rn0 = 0.03
  sd0 = {SD0}
{geoinfo}/

{channel}&list_geomorph
  dt_geomorph = 0.0
  morfac = {MORFAC[flow]}
{GEO[proc]}/

{LISTS.get(proc, '')}"""


if __name__ == '__main__':
    if sys.argv[1:] == ['list']:
        for proc in PROCS:
            for wall in WALLS:
                print(proc + '_' + wall)
        sys.exit(0)
    write('wrk_z.txt', z_of)
    write('wrk_h.txt', lambda i, j: h_of(i, j, 'fluv'))
    write('wrk_rw.txt', lambda i, j: 1 if is_west(i, j) else 0, '%d')
    write('wrk_side.txt', lambda i, j: 1 if is_west(i, j) else 0, '%d')
    write('wrk_crest_b.txt', lambda i, j: crest_of(i, j) if is_west(i, j) and at_wall(i, j) else -999.0)
    write('wrk_crest_s.txt', lambda i, j: crest_of(i, j) if not is_west(i, j) and at_wall(i, j) else -999.0)
    for proc in PROCS:
        for wall in WALLS:
            with open(f'wrk_{proc}_{wall}.txt', 'w') as f:
                f.write(param(proc, wall))
