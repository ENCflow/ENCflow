#!/usr/bin/env python3
"""test/fricstep の入力と設定ファイルの生成(Run.sh・Run_MPI.sh が呼ぶ)。

摩擦の項を 1 ステップ進める式(f_adaptive_runge = 0。既定)を、解の分かっている流れと比べる。構成は 4 種類:

  st_<向き>_<初速>   一様な斜面(勾配 1/100)の、水深 1 m の一様な流れ。静止(r)・斜面を上る向き(u。等流の 2 倍の速さ)・等流の
                    半分(h)・3 倍の速さ(f)から、等流へ近づくまで。どこでも同じ流れなので、移流と圧力の勾配がなく、
                    1 方向の du/dt = G − K|u|u(G = g S、K = g n²/h^{4/3})になる。時間刻みは、摩擦で落ち着く時間 T の 0.49 倍
  th_<向き>_<dt>     急な斜面(勾配 0.5)の、水深 4 mm の薄い流れを、静止から。時間刻みは T の 82 倍(10 秒)・495 倍(60 秒)
  rn_<番号>_<dt>     急な斜面(40 セル)に弱い雨を降らせ続ける。下の端は自由流出。定常の流出は雨の量に等しい
  tr_<dt>           標高 1400・1000・600・200 m の平らな 4 段の、閉じた斜面に 6 時間の雨。水は段から段へ落ちて、最下段に集まる

st・th の斜面の向きは、格子の x 軸から 0°・22.5°・45°(2 桁目までを名前にする: 00・22・45)。名前の末尾が _ad の設定は、
同じ計算の f_adaptive_runge = 1(流量が急変するエッジを 4 段で計算し直す)で、限界の記録に使う。定数は Check_fricstep.py と共通。

  python3 make_init.py        d_fric/ の地盤高と p_<case>.txt を書く
  python3 make_init.py list   ケース名を 1 行ずつ出す
"""
import math
import os
import sys

G = 9.8
PHIS = {'00': 0.0, '22': 22.5, '45': 45.0}          # 斜面の下り向き(格子の x 軸からの角度。北へ回る向き)
# 構成 st: 水深 (m)・勾配・粗度・格子幅 (m)・時間刻み (s)・ステップ数。隣のセルとの段(S Δx √2 = 0.71 m)は、水深より低い
#   (段が水深より高いと、斜面を上る流れが、段を上る面で止まる)
ST_H, ST_S, ST_N, ST_DX, ST_DT, ST_NT = 1.0, 0.01, 0.1, 50.0, 5.0, 10
ST_F0 = {'r': 0.0, 'u': -2.0, 'h': 0.5, 'f': 3.0}   # 初速 / 等流の流速
# 構成 th: 同じ並び。時間刻みは 2 通り
TH_H, TH_S, TH_N, TH_DX, TH_NT = 0.004, 0.5, 0.03, 100.0, 8
TH_DT = (10, 60)
SLOPE_NX = 41                                       # st・th のセルの数(縦横とも)。壁の影響が中央に届く前に終わる
# 構成 rn: 勾配・雨 (mm/h)。40 × 8 セル、Δx = 100 m、n = 0.03
RN_SETS = {'a': (0.5, 2.0), 'b': (0.5, 10.0), 'c': (0.2, 10.0)}
RN_NX, RN_NY, RN_DX, RN_N, RN_HOURS = 40, 8, 100.0, 0.03, 12
RN_DT = (60, 10)
# 構成 tr: 2 列ずつの 4 段。8 × 8 セル、Δx = 100 m、n = 0.03
TR_Z = (1400.0, 1000.0, 600.0, 200.0)
TR_N, TR_DX, TR_RN, TR_RAIN, TR_RAINH, TR_HOURS = 8, 100.0, 0.03, 4.0, 6, 12
TR_DT = (30, 2)


def uniform(h, s, n):
    """等流の流速 U (m/s) と、摩擦で落ち着く時間 T = U/(g S) (s)。"""
    u = h ** (2.0 / 3.0) * math.sqrt(s) / n
    return u, u / (G * s)


def exact(f0, x):
    """du/dt = G − K|u|u の解。f0 = u(0)/U、x = t/T のときの u/U。"""
    if f0 > 1.0:
        return 1.0 / math.tanh(math.atanh(1.0 / f0) + x)
    if f0 >= 0.0:
        return math.tanh(math.atanh(f0) + x)
    y = math.atan(f0) + x                           # 止まるまでは tan、止まってからは静止からの tanh
    return math.tan(y) if y < 0.0 else math.tanh(y)


def cases():
    """ケース名の一覧(計算する順)。"""
    c = ['st_%s_%s' % (p, f) for p in PHIS for f in ST_F0]
    c += ['th_%s_%d' % (p, d) for p in PHIS for d in TH_DT]
    c += ['rn_%s_%d' % (k, d) for k in RN_SETS for d in RN_DT]
    c += ['tr_%d' % d for d in TR_DT]
    c += ['st_22_%s_ad' % f for f in ST_F0] + ['th_22_%d_ad' % d for d in TH_DT]
    c += ['rn_%s_%d_ad' % (k, d) for k in RN_SETS for d in RN_DT] + ['tr_%d_ad' % d for d in TR_DT]
    return c


def write_z(name, nx, ny, f):
    """地盤高の表を書く(先頭の行が北端)。"""
    with open(os.path.join('d_fric', name), 'w', encoding='utf-8') as o:
        for j in reversed(range(ny)):
            o.write(' '.join('%.9g' % f(i, j) for i in range(nx)) + '\n')


HEAD = """! test/fricstep %s(make_init.py が作る)
&list_sysparam
  f_gridsystem = 0
  dt = %g
  tt = %g
  dt_disp = %g
  dt_file = %g
  dt_recrd = %g
  fn_geoinfo = '-'
  fn_initial = '%s'
  fn_precip = '%s'
  fn_boundary = '%s'
  fn_enc = '-'
  fn_record = '-'
  dir_data = 'd_fric'
  dir_result = 'result_%s'
  f_output_mode = 2                ! 分布は単精度バイナリ(.bil)
  f_out_u = 1
  f_out_v = 1
/

&list_geoinfo
  nx = %d
  ny = %d
  dx = %g
  dy = %g
  f_ztype = 1
  fn_z = '%s'
  rn0 = %g
/

&list_enc
  f_adaptive_runge = %d
%s/
"""


def write_case(c):
    w = c.split('_')
    ad = 1 if w[-1] == 'ad' else 0
    if w[0] in ('st', 'th'):
        phi = math.radians(PHIS[w[1]])
        if w[0] == 'st':
            h, s, n, dx, dt, nt, f0 = ST_H, ST_S, ST_N, ST_DX, ST_DT, ST_NT, ST_F0[w[2]]
        else:
            h, s, n, dx, dt, nt, f0 = TH_H, TH_S, TH_N, TH_DX, float(w[2]), TH_NT, 0.0
        u = f0 * uniform(h, s, n)[0]
        m = SLOPE_NX
        # 重力の補正は切る(比べる式を、古典の水平投影のマニング式にそろえる)
        body = HEAD % (c, dt, dt * nt, dt * nt, dt * nt, dt, '-', '', '', c, m, m, dx, dx, 'z_%s_%s.txt' % (w[0], w[1]), n, ad,
                       '  f_gravity_correction = 0\n')
        body += """
&list_initial
  h0 = %g
  u0 = %.12g
  v0 = %.12g                       ! 南が正
/

&list_record
  pbxytype = 0
  pbxy(:,1) = %d, %d
/
""" % (h, u * math.cos(phi), -u * math.sin(phi), m // 2 + 1, m // 2 + 1)
    elif w[0] == 'rn':
        s, rain = RN_SETS[w[1]]
        dt, tt = float(w[2]), RN_HOURS * 3600.0
        body = HEAD % (c, dt, tt, tt / 4, tt, 60.0, '', '-', '-', c, RN_NX, RN_NY, RN_DX, RN_DX, 'z_rn_%s.txt' % w[1], RN_N, ad, '')
        body += """
&list_precip
  prtype = 1
  prval(:,1) = 0, %g               ! (時刻 min, 降水強度 mm/h)
  prval(:,2) = 99999, %g
/

&list_bound_edge
  f_bc_e = 1                       ! 下の端(東)は自由流出
/

&list_record
  pbxytype = 0
  pbxy(:,1) = 20, 4
  pbxy(:,2) = 38, 4
  flxytype = 0
  flxy(:,1) = 39, 1, 39, %d
/
""" % (rain, rain, RN_NY)
    else:
        dt, tt = float(w[1]), TR_HOURS * 3600.0
        body = HEAD % (c, dt, tt, 3600.0, tt, 60.0, '', '-', '', c, TR_N, TR_N, TR_DX, TR_DX, 'z_tr.txt', TR_RN, ad, '')
        body += """
&list_precip
  prtype = 1
  prval(:,1) = 0, %g               ! (時刻 min, 降水強度 mm/h)
  prval(:,2) = %d, %g
  prval(:,3) = %d, 0
  prval(:,4) = 99999, 0
/

&list_record
  pbxytype = 0
  pbxy(:,1) = 2, 4                 ! 段の端(1400 m の段。ここから次の段へ落ちる)
  pbxy(:,2) = 7, 4                 ! 最下段
/
""" % (TR_RAIN, TR_RAINH * 60, TR_RAIN, TR_RAINH * 60 + 1)
    with open('p_%s.txt' % c, 'w', encoding='utf-8') as o:
        o.write(body)


def main():
    if sys.argv[1:] == ['list']:
        print('\n'.join(cases()))
        return
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs('d_fric', exist_ok=True)
    for k, deg in PHIS.items():
        cx, cy = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        for tag, s, dx in (('st', ST_S, ST_DX), ('th', TH_S, TH_DX)):
            write_z('z_%s_%s.txt' % (tag, k), SLOPE_NX, SLOPE_NX,
                    lambda i, j: 5000.0 - s * dx * ((i + 0.5) * cx + (j + 0.5) * cy))
    for k, (s, _) in RN_SETS.items():
        write_z('z_rn_%s.txt' % k, RN_NX, RN_NY, lambda i, j: (RN_NX - i - 0.5) * RN_DX * s)
    write_z('z_tr.txt', TR_N, TR_N, lambda i, j: TR_Z[i // 2])
    for c in cases():
        write_case(c)


if __name__ == '__main__':
    main()
