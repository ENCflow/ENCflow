#!/usr/bin/env python3
"""examples/detention_infiltration の入力と設定を作る(make が呼ぶ。numpy だけを使う)。

  python3 make_inputs.py           data/ の入力と、調整池の大きさを決めるのに要らないケースの runs/param_<ケース>.txt
  python3 make_inputs.py size      寸法を決める 2 ケース(d_design_pre・d_design_dev)の結果から、調整池の大きさと
                                   浸透施設の浸透能を決め(data/sizing.txt)、残りのケースの設定を書く

小さな流域(6 km × 2 km)の出口に近い斜面の 4 か所(各 72 ha)を開発し、開発地ごとの調整池(開発前のピークを
超えないように放流を絞る、という実務の基準で大きさを決める)、同じ量の浸透施設、出口の 1 つの調節池で、
流域の出口の流量がどう変わるかを比べる。値は現象を見やすくするための模式値で、特定の流域の再現ではない。

格子(Δx = 50 m、120 列 × 41 行。i は西から、j は北から):
  地形   東へ下る谷(谷底の勾配 1/200、東端の谷底 20 m)の両側に勾配 4 % の斜面。尾根は谷底から 40 m 高い。
         谷の中心の行 21 が川(河道のセル。幅 3 m → 10 m のサブグリッド幅、1.5 m 掘り下げ、粗度 0.035)。
         出口の区間(列 117〜120)の川は幅を持たない河道のセル(出口の調節池の捕捉の列に入れるため)。東の辺は自由流出
  土地   上流(x < 4 km)は森林(粗度 0.3、浸透能 20 mm/h)。下流(x = 4.0〜5.8 km)の両側の斜面の 4 か所が開発地
         (北西・北東・南西・南東。各 18 列 × 16 行 = 72 ha)。開発前は山林(森林と同じ)、開発後は
         市街地(粗度 0.03、浸透能 2 mm/h = 不浸透 8 割)。川沿い(川から 100 m)と出口の区間(x > 5.8 km)は畑、
         尾根の 2 行は森林。開発地の境に高さ 1 m の仕切り(列 80・98・116)を置き、開発地の水が隣へ流れないようにする
  地下   Green-Ampt の一定浸透能(ψf = 0)と土層の側方流。有効間隙率 0.2。地下水が深い地盤(土層 5 m、初めの
         飽和度 0.2 = 地下水面は地表から 4 m)と浅い地盤(土層 2 m、0.6 = 0.8 m)

雨(流域に一様。0.5 時間から):
  small    3 時間の三角形(ピーク 30 mm/h、総雨量 45 mm)
  design   3 時間の三角形(ピーク 60 mm/h、90 mm。調整池の大きさを決める雨)
  extreme  3 時間の三角形(ピーク 120 mm/h、180 mm)
  long     24 時間の 8 mm/h に、12 時間目を中心にピーク 40 mm/h の 3 時間の三角形を重ねる(252 mm)

対策(開発地の 4 か所):
  pre       開発前(山林)
  dev       開発後(市街地。対策なし)
  pond      開発地ごとの調整池(ダム・湖沼のモード 3 のオリフィス。開発地の最も低い行を捕捉の列にし、川の脇へ
            放流)。オリフィスは調整池の水深 2.0 m で開発前の design のピーク流量を流す大きさ、調整池の面積は
            開発後の design の流出を追って最大の水深が 2.0 m になる大きさ(実務の貯留計算)。天端は 2.5 m で、
            越えた分はそのまま流す
  infil     開発地ごとの浸透施設(市街地の浸透能を、調整池の 2.0 m までの容量を design の 3 時間で浸透させる
            分だけ上げる)
  regional  出口の調節池(x = 5.8〜5.85 km の列の全体を捕捉し、出口の川へ放流)。開発前の design の出口の
            ピーク流量を超えないように、同じ方法で大きさを決める
ケース名は <地盤>_<雨>_<対策>(地盤 d = 深い、s = 浅い)。
"""
import math
import os
import sys

import numpy as np

NX, NY, DX = 120, 41, 50.0
JC = 21                                   # 川の行
S_X, S_Y, Z_OUT = 1.0 / 200, 0.04, 20.0   # 谷底の勾配、斜面の勾配、東端の谷底 (m)
INCISE = 1.5                              # 川の掘り下げ (m)
I_OUTLET = 117                            # この列から東は出口の区間(川は幅を持たない)
SITES = {'NW': (81, 98, 'N'), 'NE': (99, 116, 'N'), 'SW': (81, 98, 'S'), 'SE': (99, 116, 'S')}
ROW_N, ROW_S = (JC - 18, JC - 3), (JC + 3, JC + 18)   # 開発地の行(北・南)
DIVIDERS = (80, 98, 116)                  # 仕切り(高さ 1 m)の列
RN = {'forest': 0.3, 'farm': 0.1, 'urban': 0.03, 'river': 0.035}
KSV = {'forest': 20.0, 'farm': 10.0, 'urban': 2.0}     # 浸透能 (mm/h)
SOILS = {'d': (5.0, 0.2), 's': (2.0, 0.6)}             # (土層厚 m、初めの飽和度)
STORMS = {'small': 30.0, 'design': 60.0, 'extreme': 120.0, 'long': None, 'late': None}
T_RAIN0 = 0.5                             # 雨の始まり (h)
T_END = {'small': 12.0, 'design': 12.0, 'extreme': 12.0, 'long': 36.0, 'late': 36.0}
POND_H, POND_TOP, ORI_D, ORI_CE = 2.0, 2.5, 0.5, 0.5    # 調整池の設計水深・天端・オリフィスの高さ・損失係数
I_REG = 117                               # 出口の調節池の捕捉の列
MEASURES_FIRST = ('pre', 'dev', 'prefarm')
MEASURES_SIZED = ('pond', 'infil', 'regional', 'pondfarm')
CASES = ([('d', s, m) for s in ('small', 'design', 'extreme') for m in ('pre', 'dev', 'pond', 'infil', 'regional')]
         + [('d', 'long', m) for m in ('pre', 'dev', 'infil')]
         + [('s', s, m) for s in ('design', 'long', 'late') for m in ('pre', 'dev', 'infil')]
         + [('d', 'design', 'prefarm'), ('d', 'design', 'pondfarm')])   # 補足: 開発前が畑の場合


def xc(i):
    return (i - 0.5) * DX


def yedge_n(j):
    """行 j(北から)の北の縁の y (m。南の縁が 0)"""
    return (NY - j + 1) * DX


def width(i):
    if i >= I_OUTLET:
        return 0.0
    return 3.0 + 7.0 * xc(i) / (NX * DX)


def landuse(i, j, developed, site_pre='forest'):
    """土地利用。site_pre は開発地の開発前の土地利用(本編は山林、補足は畑)"""
    d = abs(j - JC)
    if j == JC:
        return 'river'
    if d >= 19:
        return 'forest'
    for (i1, i2, side) in SITES.values():
        rows = ROW_N if side == 'N' else ROW_S
        if i1 <= i <= i2 and rows[0] <= j <= rows[1]:
            return 'urban' if developed else site_pre
    if i <= 80:
        return 'forest'
    return 'farm'


def rain(t_h, storm):
    """雨 (mm/h)"""
    def tri(t, t0, peak, dur=3.0):
        u = (t - t0) / dur
        return peak * (1.0 - abs(2.0 * u - 1.0)) if 0.0 <= u <= 1.0 else 0.0
    if storm in ('long', 'late'):
        # 24 時間の 8 mm/h に、ピーク 40 mm/h の 3 時間の三角形を重ねる(long は 11〜14 時間、late は 20〜23 時間)
        base = 8.0 if T_RAIN0 <= t_h <= T_RAIN0 + 24.0 else 0.0
        return base + tri(t_h, T_RAIN0 + (10.5 if storm == 'long' else 19.5), 40.0)
    return tri(t_h, T_RAIN0, STORMS[storm])


def write_matrix(path, a, fmt):
    with open(path, 'w') as f:
        for row in a:
            f.write(' '.join(fmt % v for v in row) + '\n')


def site_cells(name):
    i1, i2, side = SITES[name]
    jcap = ROW_N[1] if side == 'N' else ROW_S[0]
    return [(i, jcap) for i in range(i1, i2 + 1)]


def site_line(name):
    """開発地の最も低い行(調整池の捕捉の列)の中心に沿う測線(実座標。川へ向かう流れが正)。実座標の測線は
    線が通るセルの流れのベクトルを積算するので、行の中心に引いて開発地の行だけを測る(行の縁に引くと、
    隣の川沿いの畑の行のセルを読み、その行に降った雨の流出も含む)"""
    i1, i2, side = SITES[name]
    x0, x1 = (i1 - 1) * DX, i2 * DX
    if side == 'N':
        y = yedge_n(ROW_N[1]) - 0.5 * DX
        return (x0, y, x1, y)
    y = yedge_n(ROW_S[0]) - 0.5 * DX
    return (x1, y, x0, y)


def inputs():
    os.makedirs('data', exist_ok=True)
    z = np.zeros((NY, NX))
    rw = np.zeros((NY, NX), dtype=int)
    w = np.zeros((NY, NX))
    for j in range(1, NY + 1):
        for i in range(1, NX + 1):
            zs = Z_OUT + S_X * (NX * DX - xc(i))
            d = abs(j - JC) * DX
            zz = zs + S_Y * d
            if j == JC:
                zz = zs - INCISE
                rw[j - 1, i - 1] = 1
                w[j - 1, i - 1] = width(i)
            elif abs(j - JC) >= 3 and i in DIVIDERS:
                zz += 1.0
            z[j - 1, i - 1] = zz
    write_matrix('data/z.txt', z, '%.3f')
    write_matrix('data/rw.txt', rw, '%d')
    write_matrix('data/w.txt', w, '%.2f')
    for tag, dev, site_pre in (('pre', False, 'forest'), ('dev', True, 'forest'), ('prefarm', False, 'farm')):
        lu = [[landuse(i, j, dev, site_pre) for i in range(1, NX + 1)] for j in range(1, NY + 1)]
        write_matrix('data/rn_%s.txt' % tag, [[RN[c] for c in r] for r in lu], '%.3f')
        write_matrix('data/ksv_%s.txt' % tag, [[KSV.get(c, KSV['farm']) for c in r] for r in lu], '%.2f')
    for storm in STORMS:
        with open('data/rain_%s.txt' % storm, 'w') as f:
            # prval の書式の行(時刻 min, mm/h)。10 分ごと
            for k in range(int(T_END[storm] * 6) + 1):
                f.write('%.1f %.3f\n' % (k * 10.0, rain(k / 6.0, storm)))


PARAM = """!======================================================================
! detention_infiltration: {title}
!   小さな流域(6 km × 2 km、Δx = 50 m)の出口に近い斜面の 4 か所(各 72 ha)の開発と、その対策を比べる。
!   make_inputs.py が書く(README.md)
!======================================================================
&list_sysparam
  f_gridsystem = 0
  dt = 2.0                  ! 時間刻み (s)
  t0 = 0
  tt_c = '{tend}h'
  dt_disp_c = '1h'
  dt_file_c = '30m'
  dt_recrd_c = '5m'
  fn_geoinfo = '-'
  fn_initial = '-'
  fn_boundary = '-'
  fn_channel = '-'
  fn_precip = '-'
  fn_gwflow = '-'
{struct_sys}  fn_record = '-'
  dir_data = '../data'
  dir_result = 'result_{case}'
  f_output_mode = 2         ! bil(float32)
  f_out_h = 1
  f_out_hmax = 1
  f_out_hg = 1              ! 地下の貯留(地下水位 = 地表 − 土層厚 + Hg / 有効間隙率)
/

&list_initial
  f_htype = 0
  h0 = 0.0
/

&list_enc
  f_exflux_reduction = 1
/

&list_geoinfo
  nx = {nx}
  ny = {ny}
  dx = {dx}
  dy = {dx}
  f_ztype = 1
  fn_z = 'z.txt'
  f_rntype = 1
  fn_rn = 'rn_{lu}.txt'     ! 森林 0.3・畑 0.1・市街地 0.03・川 0.035
  f_masktype = 0
  fn_rw = 'rw.txt'          ! 川(谷の中心の行)
  f_sdtype = 0
  sd0 = {sd}                ! 土層厚 (m)
  sy0 = 0.2
/

&list_channel
  fn_width = 'w.txt'        ! 川の幅 3〜10 m(出口の区間は幅なし)。堤防なし
/

&list_bound_edge
  f_bc_e = 1                ! 東の辺(流域の出口)は自由流出
/

&list_precip
  prtype = 1
{rain_lines}/

&list_gwflow
  f_gwvertical = 2          ! Green-Ampt
  f_gwlateral = 1           ! 土層の側方流
  gw_sat0 = {sat0}          ! 初めの飽和度
/

&list_gwflow_greenampt
  fn_gw_ksv = '{ksv}'       ! 浸透能 (mm/h)
  gw_psif = 0.0             ! 一定浸透能
/

&list_gwflow_lateral
/
{struct}
!======================================================================
! 計測: 測線(実座標) 1 出口 x = 5.925 km、2 開発地の下流端 x = 5.8 km、3 開発地の上流端 x = 3.95 km
!   (どれも谷の全幅。東向きが正)、4〜7 開発地(北西・北東・南西・南東)の最も低い行の中心(川へ向かう流れが正)
!   プローブ 1 出口の川、2 開発地の上流の川、3 北西の開発地の中(地下水)、4 北西の開発地の川沿いの畑
!======================================================================
&list_record
  pbxytype = 0
  pbxy(:,1) = 119, {jc}
  pbxy(:,2) = 78, {jc}
  pbxy(:,3) = 90, 10
  pbxy(:,4) = 90, {jr}
  flxytype = 1
  flxy(:,1) = 5925.0, 1.0, 5925.0, {ytop}
  flxy(:,2) = 5800.0, 1.0, 5800.0, {ytop}
  flxy(:,3) = 3950.0, 1.0, 3950.0, {ytop}
{site_lines}/
"""

STORM_NOTE = {'small': '小さい雨(3 時間、ピーク 30 mm/h)', 'design': '計画の雨(3 時間、ピーク 60 mm/h)',
              'extreme': '大きい雨(3 時間、ピーク 120 mm/h)', 'long': '長い雨(24 時間、252 mm)',
              'late': '長い雨(24 時間、252 mm。強い雨は終わりに)'}
MEASURE_NOTE = {'pre': '開発前(山林)', 'dev': '開発後(対策なし)', 'pond': '開発後 + 開発地ごとの調整池',
                'infil': '開発後 + 浸透施設', 'regional': '開発後 + 出口の調節池', 'prefarm': '開発前(畑。補足)',
                'pondfarm': '開発後 + 開発地ごとの調整池(開発前が畑として決めた大きさ。補足)'}
SOIL_NOTE = {'d': '地下水が深い地盤', 's': '地下水が浅い地盤'}


def rain_lines(storm):
    lines, k = [], 1
    with open('data/rain_%s.txt' % storm) as f:
        for line in f:
            t, r = line.split()
            lines.append('  prval(1:2,%d) = %s, %s' % (k, t, r))
            k += 1
    return '\n'.join(lines) + '\n'


def struct_block(measure, sizing):
    if measure not in ('pond', 'regional', 'pondfarm'):
        return ''
    out = ['', '!======================================================================']
    if measure == 'pond':
        out.append('! 開発地ごとの調整池(モード 3 のオリフィス。寸法は data/sizing.txt。make_inputs.py size が決める)')
    elif measure == 'pondfarm':
        out.append('! 開発地ごとの調整池(開発前が畑として決めた寸法。data/sizing_farm.txt。make_inputs.py size が決める)')
    else:
        out.append('! 出口の調節池(列 117 の全体を捕捉。寸法は data/sizing.txt。make_inputs.py size が決める)')
    out += ['!======================================================================', '&list_struct_dam']
    ponds = ([(n + 1, name) for n, name in enumerate(SITES)] if measure in ('pond', 'pondfarm') else [(1, 'regional')])
    for n, name in ponds:
        a_p, b = sizing[name]
        if name == 'regional':
            cells = [(I_REG, j) for j in range(1, NY + 1)]
            outc = (I_REG + 1, JC)
        else:
            cells = site_cells(name)
            i1, i2, side = SITES[name]
            outc = ((i1 + i2) // 2, JC - 1 if side == 'N' else JC + 1)
        out.append('  ! %s: 面積 %.0f m2、オリフィス 幅 %.3f m × 高さ %.1f m' % (name, a_p, b, ORI_D))
        for k, (i, j) in enumerate(cells, start=1):
            out.append('  dam_in_cell(:,%d,%d) = %d, %d' % (k, n, i, j))
        out.append('  dam_out_cell(:,1,%d) = %d, %d' % (n, outc[0], outc[1]))
        out.append('  dam_hv(:,1,%d) = 0.0, 0.0' % n)
        out.append('  dam_hv(:,2,%d) = %.1f, %.1f' % (n, POND_TOP, a_p * POND_TOP))
        out.append('  f_dam_mode(%d) = 3' % n)
        out.append('  dam_ori_width(%d) = %.4f' % (n, b))
        out.append('  dam_ori_height(%d) = %.2f' % (n, ORI_D))
        out.append('  dam_ori_zbase(%d) = 0.0' % n)
    out.append('/')
    return '\n'.join(out) + '\n'


def write_param(soil, storm, measure, sizing=None):
    case = '%s_%s_%s' % (soil, storm, measure)
    sd, sat0 = SOILS[soil]
    lu = measure if measure in ('pre', 'prefarm') else 'dev'
    ksv = 'ksv_infil.txt' if measure == 'infil' else 'ksv_%s.txt' % lu
    site_lines = []
    for k, name in enumerate(SITES, start=4):
        x0, y0, x1, y1 = site_line(name)
        site_lines.append('  flxy(:,%d) = %.1f, %.1f, %.1f, %.1f' % (k, x0, y0, x1, y1))
    struct = struct_block(measure, sizing['farm'] if measure == 'pondfarm' else sizing)
    txt = PARAM.format(title='%s・%s・%s' % (SOIL_NOTE[soil], STORM_NOTE[storm], MEASURE_NOTE[measure]),
                       tend=int(T_END[storm]), struct_sys="  fn_structure = '-'\n" if struct else '',
                       case=case, nx=NX, ny=NY, dx=DX, lu=lu, sd=sd, sat0=sat0, ksv=ksv,
                       rain_lines=rain_lines(storm), struct=struct, jc=JC, jr=JC - 1, ytop=NY * DX - 1.0,
                       site_lines='\n'.join(site_lines) + '\n')
    with open('runs/param_%s.txt' % case, 'w') as f:
        f.write(txt)
    return case


def size_ponds(pre_case='d_design_pre', fn='data/sizing.txt', with_infil=True, names=None):
    """pre_case(開発前)と d_design_dev(開発後)の結果から、調整池の大きさと浸透施設の浸透能を決める"""
    def flux(case, n):
        a = np.loadtxt('runs/result_%s/fluxes/flux%04d.csv' % (case, n), delimiter=',', comments='#')
        return a[:, 0] * 3600.0, np.maximum(a[:, 2], 0.0)
    c_ori = ORI_D * math.sqrt(2.0 * 9.8 / (1.0 + ORI_CE))     # Q = b × c_ori × √h
    sizing = {}
    targets = [(name, 4 + k) for k, name in enumerate(SITES)] + [('regional', 2)]
    if names is not None:
        targets = [(name, n) for name, n in targets if name in names]
    for name, n in targets:
        t, q_pre = flux(pre_case, n)
        t2, q_dev = flux('d_design_dev', n)
        q_allow = q_pre.max()
        b = q_allow / (c_ori * math.sqrt(POND_H))
        tt = np.arange(0.0, t2[-1], 30.0)
        qin = np.interp(tt, t2, q_dev)

        def hmax(area):
            v, hm = 0.0, 0.0
            for k in range(len(tt)):
                h = v / area
                q = min(b * c_ori * math.sqrt(max(h, 0.0)), v / 30.0 + qin[k])
                v = max(v + (qin[k] - q) * 30.0, 0.0)
                hm = max(hm, v / area)
            return hm
        lo, hi = 1.0, 1e7
        for _ in range(80):
            mid = math.sqrt(lo * hi)
            if hmax(mid) > POND_H:
                lo = mid
            else:
                hi = mid
        sizing[name] = (hi, b, q_allow, q_dev.max(), hi * POND_H)
    # 浸透施設: 調整池の 2.0 m までの容量を、design の 3 時間で浸透させる浸透能を市街地に足す
    ksv = np.loadtxt('data/ksv_dev.txt')
    with open(fn, 'w') as f:
        f.write('# name, pond_area_m2, orifice_width_m, q_allow_m3s(pre peak), q_dev_peak_m3s, volume_m3, '
                'added_infiltration_mmh\n')
        for name in [n for n in list(SITES) + ['regional'] if n in sizing]:
            a_p, b, qa, qd, vol = sizing[name]
            add = 0.0
            if name in SITES:
                i1, i2, side = SITES[name]
                rows = ROW_N if side == 'N' else ROW_S
                area = (i2 - i1 + 1) * (rows[1] - rows[0] + 1) * DX * DX
                add = vol / area / (3.0 * 3600.0) * 3.6e6
                ksv[rows[0] - 1:rows[1], i1 - 1:i2] += add
            f.write('%s %.1f %.5f %.3f %.3f %.1f %.3f\n' % (name, a_p, b, qa, qd, vol, add))
    if with_infil:
        write_matrix('data/ksv_infil.txt', ksv, '%.2f')
    return {k: (v[0], v[1]) for k, v in sizing.items()}


def main():
    os.makedirs('runs', exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == 'size':
        sizing = size_ponds()
        # 補足: 開発前が畑として決めた開発地の調整池(data/sizing_farm.txt。浸透施設の浸透能は本編のまま)
        sizing['farm'] = size_ponds('d_design_prefarm', 'data/sizing_farm.txt', with_infil=False, names=list(SITES))
        names = [write_param(s, st, m, sizing) for (s, st, m) in CASES if m in MEASURES_SIZED]
        with open('runs/cases_sized.txt', 'w') as f:
            f.write('\n'.join(names) + '\n')
        print('make_inputs size: %d cases (data/sizing.txt)' % len(names))
        return
    inputs()
    names = [write_param(s, st, m) for (s, st, m) in CASES if m in MEASURES_FIRST]
    with open('runs/cases_first.txt', 'w') as f:
        f.write('\n'.join(names) + '\n')
    print('make_inputs: %d x %d cells (dx = %.0f m), %d cases before sizing' % (NX, NY, DX, len(names)))


if __name__ == '__main__':
    main()
