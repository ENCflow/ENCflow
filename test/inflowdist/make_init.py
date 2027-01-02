#!/usr/bin/env python3
"""test/inflowdist の入力と設定ファイルの生成(Run.sh・Run_MPI.sh が呼ぶ)。

区間流入の配分(inflow_dist = 1: 水深按分、2: 通水能按分)を確かめる。川はどれも西から東へ流れ、西の端の列のセルから流量を入れる
(流入の区間が南北に並ぶので、並列の計算では帯の境が区間をまたぐ)。構成は 3 種類:

  sw_<川>_<dist>   まっすぐな川(4・8・16 セル × 4 m、水深 3 m と、2 セル × 60 m、水深 4 m)。始めに水面を左右に 1 cm 傾けて、
                   流入口の水面の横揺れが育たないことを見る。下流の端は水位を決めた海
  sh_<配置>_<dist> 0.05 秒(f は 0.005 秒)だけ流して、セルごとに入った水の量から、配分の割合を測る。配置は次の 6 つ
                     a: 本川(水深 3 m)と河川敷(0.5 m)。水面は平ら
                     b: 川(5 m)と、堤防の裏の低い土地にたまった浅い水(0.3 m。水位は川より 2.7 m 低い)
                     c: 川(3 m)と、高い土地の浅い水たまり(5 cm。水位は川より 5 m 高い)
                     d: 水面が左右に ±5 cm 傾いた川
                     e: 水位の 1 m 違う 2 本の川を、1 つの区間にまとめた形(勧めない使い方)
                     f: a と同じ断面に、6.4 倍の流量を入れる(流れが速く、均等な配分が混ざる)
  cs_<川>_<dist>   本川(4 セル、3 m)と河川敷(8 セル、0.5 m)の川を 50 分流す。s: 勾配 1/10000 の遅い川、f: 1/1000 の速い川

定数は Check_inflowdist.py と共通。

  python3 make_init.py        d_dist/ の分布と p_<case>.txt・b_<case>.txt を書く
  python3 make_init.py list   ケース名を 1 行ずつ出す
"""
import math
import os
import sys

G = 9.8
# 構成 sw: セルの数・格子幅・水深・単位幅流量・粗度・時間刻み・計算時間 (h)・長さ(セル)
SW = {'4': (4, 4.0, 3.0, 1.65, 0.03, 0.25, 0.5, 60),
      '8': (8, 4.0, 3.0, 1.65, 0.03, 0.25, 0.5, 60),
      '16': (16, 4.0, 3.0, 1.65, 0.03, 0.25, 0.5, 60),
      's': (2, 60.0, 4.0, 2.0833, 0.025, 6.0, 12.0, 24)}
SW_TILT = 0.01
SW_CASES = ('4_2', '8_2', '16_2', 's_2', '4_1', 's_1')
# 構成 sh: (セルの組ごとの (セル数, 地盤高, 水深), 単位幅流量)。組の間は計算外の行で区切る
SH = {'a': (((4, 0.0, 3.0), (8, 2.5, 0.5)), 0.5),                   # 2 つの組は続いている(区切らない)
      'b': (((10, 0.0, 5.0), (10, 2.0, 0.3)), 2.0),
      'c': (((10, 0.0, 3.0), (90, 8.0, 0.05)), 0.2),
      'd': (((8, 0.0, 3.0),), 1.0),
      'e': (((5, 0.0, 3.0), (5, -1.0, 3.0)), 1.0),
      'f': (((4, 0.0, 3.0), (8, 2.5, 0.5)), 3.2)}                   # a と同じ断面
SH_TILT = 0.05                                                       # 配置 d の傾き(両端で ± この値)
SH_DX, SH_DT, SH_TT = 10.0, 0.01, 0.05
SHF_DT, SHF_TT = 0.001, 0.005                                        # 配置 f。水深が増えてフルード数が変わらないうちに測る
# 構成 cs: 勾配。Δx = 10 m、n = 0.03、本川 4 セル 3 m・河川敷 8 セル 0.5 m
CS = {'s': 1.0 / 10000, 'f': 1.0 / 1000}
CS_CELLS = ((4, 0.0, 3.0), (8, 2.5, 0.5))
CS_DX, CS_N, CS_L, CS_DT, CS_TT = 10.0, 0.03, 40, 0.5, 3000.0
CS_CASES = ('s_2', 's_1', 's_0', 'f_2', 'f_1', 'f_0')
CS_COLS = (1, 3, 11, 31)                                             # 横断面を記録する列
NSEA = 2                                                             # 下流の端の海の列
LAND = 20.0


def cases():
    return (['sw_' + c for c in SW_CASES] + ['sh_%s_%d' % (k, d) for k in SH for d in (2, 1)] + ['cs_' + c for c in CS_CASES])


def rows_of(groups, joined):
    """南北に並ぶセルの列: (地盤高, 水深, 有効か) を南から。両側に計算外の行を 2 つずつ。組の間は 1 行空ける。"""
    r = [(LAND, 0.0, 0)] * 2
    for n, (m, z, h) in enumerate(groups):
        if n and not joined:
            r.append((LAND, 0.0, 0))
        r += [(z, h, 1)] * m
    return r + [(LAND, 0.0, 0)] * 2


def geometry(c):
    """ケースの (行の並び(南から)、格子幅、列の数、勾配、総流量、粗度、時間刻み、計算時間、海の有無)。"""
    w = c.split('_')
    if w[0] == 'sw':
        nb, dx, h, q, n, dt, hours, ln = SW[w[1]]
        r = rows_of(((nb, 0.0, h),), True)
        s = 0.0 if w[1] == 's' else (n * q / h ** (5.0 / 3.0)) ** 2   # 等流の勾配(s は平らな底)
        k = [j for j, a in enumerate(r) if a[2]]
        r = [(z, h0 + SW_TILT * ((j - k[0]) / (nb - 1) - 0.5) if on else h0, on) for j, (z, h0, on) in enumerate(r)]
        return r, dx, ln + NSEA, s, q * nb * dx, n, dt, hours * 3600.0, True
    if w[0] == 'sh':
        groups, q = SH[w[1]]
        r = rows_of(groups, w[1] in 'af')
        if w[1] == 'd':
            k = [j for j, a in enumerate(r) if a[2]]
            m = len(k)
            r = [(z, h + SH_TILT * (2 * (j - k[0] + 0.5) / m - 1) if on else h, on) for j, (z, h, on) in enumerate(r)]
        dt, tt = (SHF_DT, SHF_TT) if w[1] == 'f' else (SH_DT, SH_TT)
        return r, SH_DX, 2, 0.0, q * SH_DX * sum(a[2] for a in r), 0.03, dt, tt, False
    r = rows_of(CS_CELLS, True)
    s = CS[w[1]]
    q = sum(h ** (5.0 / 3.0) * math.sqrt(s) / CS_N for _, h, _ in r) * CS_DX
    return r, CS_DX, CS_L + NSEA, s, q, CS_N, CS_DT, CS_TT, True


def write_case(c):
    r, dx, nx, s, q, n, dt, tt, sea = geometry(c)
    ny = len(r)
    ln = nx - NSEA if sea else nx                                    # 川の列の数

    def table(name, f):
        with open(os.path.join('d_dist', '%s_%s.txt' % (name, c)), 'w', encoding='utf-8') as o:
            for j in reversed(range(ny)):                            # 先頭の行が北端
                o.write(' '.join('%.9g' % f(i, j) for i in range(nx)) + '\n')
    zb = lambda i: s * dx * (ln - 1 - min(i, ln - 1))  # noqa: E731
    lev = r[max(range(ny), key=lambda j: r[j][1])]                   # 海の水位 = 一番深い所の、下流の端の等流の水位
    hsea = lev[0] + lev[1] if c[:2] != 'sw' else SW[c.split('_')[1]][2]
    table('z', lambda i, j: r[j][0] + (zb(i) if r[j][2] else 0.0))
    table('h', lambda i, j: max(r[j][1] if i < ln else hsea - r[j][0], 0.0) if r[j][2] else 0.0)
    table('x', lambda i, j: r[j][2])
    if sea:
        table('sw', lambda i, j: 1 if i >= ln else 0)
    act = [j for j in range(ny) if r[j][2]]
    with open('b_%s.txt' % c, 'w', encoding='utf-8') as o:
        o.write('! test/inflowdist %s の境界条件(make_init.py が作る)\n&list_bound_edge\n/\n\n&list_bound_inflow\n' % c)
        for m, j in enumerate(act, 1):
            o.write('  inflow_cell(:,%d,1) = 1, %d\n' % (m, ny - j))  # 行の番号は北から
        o.write('  inflow_val(:,1,1) = 0, %.9g          ! (時刻 min, 総流量 m3/s)\n' % q)
        o.write('  inflow_val(:,2,1) = 99999, %.9g\n  inflow_dist(1) = %s\n/\n' % (q, c.split('_')[2]))
    kind = c[:2]
    if kind == 'cs':
        pb = [(i, ny - j) for i in CS_COLS for j in act]
    elif kind == 'sw':
        pb = [(i, ny - j) for i in (1, ln // 2) for j in (act[0], act[-1])]
    else:
        pb = []
    with open('p_%s.txt' % c, 'w', encoding='utf-8') as o:
        o.write("""! test/inflowdist %s(make_init.py が作る)
&list_sysparam
  f_gridsystem = 0
  dt = %g
  tt = %g
  dt_disp = %g
  dt_file = %g
  dt_recrd = %g
  fn_geoinfo = '-'
  fn_initial = '-'
  fn_boundary = 'b_%s.txt'
  fn_tide = '%s'
  fn_record = '%s'
  dir_data = 'd_dist'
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
  fn_z = 'z_%s.txt'
  rn0 = %g
  f_masktype = 1
  fn_mask = 'x_%s.txt'
%s/

&list_initial
  f_htype = 1
  fn_hinit = 'h_%s.txt'
/
""" % (c, dt, tt, tt, tt, {'sw': dt, 'cs': 10.0, 'sh': tt}[kind], c, '-' if sea else '', '-' if pb else '', c,
            nx, ny, dx, dx, c, n, c, "  fn_sw = 'sw_%s.txt'\n" % c if sea else '', c))
        if sea:
            o.write('\n&list_tide\n  titype = 1\n  ti0 = %g                      ! 海の水位 (m)\n  hsea0 = %g                    ! 海の水深 (m)\n/\n' % (hsea, hsea))
        if pb:
            o.write('\n&list_record\n  pbxytype = 0\n' + ''.join('  pbxy(:,%d) = %d, %d\n' % (m, i, j) for m, (i, j) in enumerate(pb, 1)) + '/\n')


def main():
    if sys.argv[1:] == ['list']:
        print('\n'.join(cases()))
        return
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs('d_dist', exist_ok=True)
    for c in cases():
        write_case(c)


if __name__ == '__main__':
    main()
