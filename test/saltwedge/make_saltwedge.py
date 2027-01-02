#!/usr/bin/env python3
"""test/saltwedge の入力を書く。Run.sh・Run_MPI.sh が頭で呼ぶ。

止まった塩水くさびの検定(developer.md §266)。構成の表は CASES にある。

  data_saltwedge/{z,x,sw}_<格子>.txt    地盤高・計算するセル・海域マスク(行列の並びは先頭行が北端)
  data_saltwedge/bound_<構成>.txt        上流端の区間流入(param の fn_boundary が読む)
  data_saltwedge/sway_{1,2}.txt          構成 sway の、左右のセルの流量の時系列
  data_saltwedge/hss0_lock.txt           構成 lock の初めの塩水(南半分が全層)
  wrk_param_<構成>.txt                   param_river.txt の行を書き換えた設定(構成 q200 と lock は param_*.txt のまま使う)
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'data_saltwedge')
H = 4.0          # 水深 (m)
B = 120.0        # 川幅 (m)(45 度の川は、斜めに 3 セルで 127.3 m。幅あたりの流量をそろえる)
NSEA = 2         # 海域マスクの行数
LAND = 3.0       # 計算しないセルの地盤高 (m)
SWAY = 0.003     # 構成 sway: 左右のセルの流量を、合計を変えずに、逆向きに増減させる割合(三角波の振幅)
SWAY_T = 2.0 * B / math.sqrt(9.8 * H)     # 同、周期 (s)。川幅いっぱいの水面の横揺れの固有周期(38.3 s)

# 格子: (種類, 格子幅 m, 川の長さ m)。river = 北から南へ流れる川、diag = 北西から南東へ流れる 45 度の川、
#       sea = river の南に計算する海(幅 600 m、沖へ 480 m)を付け、その南を海域マスクにしたもの
GRIDS = {
    'q150': ('river', 60.0, 3900.0),
    'q200': ('river', 60.0, 2400.0),
    'q250': ('river', 60.0, 1500.0),
    'wide': ('river', 120.0, 2400.0),
    'diag': ('diag', 60.0, 2400.0),
    'offshore': ('sea', 60.0, 2400.0),
}
# 構成: (格子, 流量 m3/s(幅 120 m あたり), 計算時間 h, 書き換える行)
CASES = {
    'q150': ('q150', 150.0, 24, []),                                        # 流量を変える
    'q200': ('q200', 200.0, 12, []),
    'q250': ('q250', 250.0, 12, []),
    'sway': ('q250', 250.0, 12, []),                                        # 流入を左右で増減させ、川の水面を横に揺らす
    'full': ('q200', 200.0, 12, [('salt_hss0', '4.0')]),                    # 塩水で満ちた川から始める
    'wide': ('wide', 200.0, 12, [('dt', '8.0')]),                           # 120 m のセル(川幅 1 セル)
    'diag': ('diag', 200.0, 12, [('dt', '5.0')]),                           # 45 度の川
    'offshore': ('offshore', 200.0, 12, []),                                # 海域マスクを 480 m 沖に置く
    'expel': ('q250', 500.0, 4, [('salt_hss0', '4.0')]),                    # 塩水が押し出される速い流れ
    'old': ('q200', 200.0, 12, [('f_salt_gw', '0\n  f_salt_current = 0\n  salt_ni = 0.025')]),   # 以前の形(拡散型)
    'rt1': ('q200', 200.0, 5, [('f_state_save', '1')]),                     # 再開の往復: 5 時間で保存(まだ動いている)
    'rt2': ('q200', 200.0, 12, [('f_state_restore', '1')]),                 # 再開して 12 時間まで
}


def out(name, rows, fmt):
    with open(os.path.join(OUT, name), 'w') as f:
        for r in rows:
            f.write(' '.join(fmt % v for v in r) + '\n')


def grid(name):
    """格子の 3 つの行列を書き、(列数, 行数, 格子幅, 流入させるセル) を返す"""
    kind, dx, length = GRIDS[name]
    if kind == 'diag':
        m = 1                                               # 中心の斜めの列の両側に 1 列ずつ
        ns = int(round(length / (dx / math.sqrt(2.0))))     # 川の長さ(i + j の数)
        n = (ns + 6 + m) // 2 + 1
        nx = ny = n
        kindof = {(j, i): ('r' if i + j < ns else 's') for j in range(n) for i in range(n)
                  if abs(i - j) <= m and i + j < ns + 6}
        inflow = [c for c, k in kindof.items() if k == 'r' and 0 in c]
    else:
        nb, nr = int(round(B / dx)), int(round(length / dx))
        ncal = 8 if kind == 'sea' else 0
        side = 4 if kind == 'sea' else 1
        nx, ny = nb + 2 * side, nr + ncal + NSEA
        kindof = {(j, i): 'r' for j in range(nr) for i in range(side, side + nb)}
        for j in range(nr, ny):
            for i in (range(nx) if kind == 'sea' else range(side, side + nb)):
                kindof[(j, i)] = 'c' if j < nr + ncal else 's'
        inflow = [(0, i) for i in range(side, side + nb)]
    out('z_%s.txt' % name, [[-H if (j, i) in kindof else LAND for i in range(nx)] for j in range(ny)], '%.2f')
    out('x_%s.txt' % name, [[int((j, i) in kindof) for i in range(nx)] for j in range(ny)], '%d')
    out('sw_%s.txt' % name, [[int(kindof.get((j, i)) == 's') for i in range(nx)] for j in range(ny)], '%d')
    return nx, ny, dx, inflow


def width(name):
    """川幅 (m): セルの面積の合計 ÷ 長さ"""
    kind, dx, _ = GRIDS[name]
    return 3 * dx / math.sqrt(2.0) if kind == 'diag' else B


def write_param(case, reps):
    """param_river.txt の行「  <キー> = 値」を書き換えて wrk_param_<構成>.txt を作る(注釈は残す)"""
    with open(os.path.join(HERE, 'param_river.txt'), encoding='utf-8') as f:
        lines = f.read().split('\n')
    for key, val in reps:
        hit = [k for k, s in enumerate(lines) if s.startswith('  %s = ' % key)]
        if len(hit) != 1:
            sys.exit("ERROR: '%s' appears %d times in param_river.txt" % (key, len(hit)))
        com = lines[hit[0]].partition('!')
        lines[hit[0]] = '  %s = %s' % (key, val) + ('   !' + com[2] if com[1] and '\n' not in val else '')
    with open(os.path.join(HERE, 'wrk_param_%s.txt' % case), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))


def main():
    os.makedirs(OUT, exist_ok=True)
    g = {name: grid(name) for name in GRIDS}
    for case, (name, q, hours, reps) in CASES.items():
        nx, ny, dx, inflow = g[name]
        qt = q * width(name) / B
        with open(os.path.join(OUT, 'bound_%s.txt' % case), 'w') as f:
            f.write('&list_bound_edge\n/\n&list_bound_inflow\n')
            if case == 'sway':                                                # 左右のセルを別の区間にする
                for k, (j, i) in enumerate(inflow):
                    f.write("  inflow_cell(:,1,%d) = %d, %d\n  fn_inflow_val(%d) = 'sway_%d.txt'\n" % (k + 1, i + 1, j + 1, k + 1, k + 1))
                    n = int(hours * 7200 / SWAY_T) + 2                        # 半周期ごとの山と谷(間は線形に内挿される)
                    out('sway_%d.txt' % (k + 1), [(m * SWAY_T / 120.0, qt / 2 * (1 + SWAY * (-1) ** (m + k))) for m in range(n)], '%.6f')
            else:
                for k, (j, i) in enumerate(inflow):
                    f.write('  inflow_cell(:,%d,1) = %d, %d\n' % (k + 1, i + 1, j + 1))
                f.write('  inflow_val(:,1,1) = 0, %.6f\n  inflow_val(:,2,1) = 99999, %.6f\n' % (qt, qt))
                f.write('  inflow_dist(1) = 0\n')                             # 0 = 流入のセルへ均等に配る
            f.write('/\n')
        write_param(case, [('tt', '%d' % (hours * 3600)), ('fn_boundary', "'data_saltwedge/bound_%s.txt'" % case),
                           ('dir_result', "'result_%s'" % case), ('nx', '%d' % nx), ('ny', '%d' % ny),
                           ('dx', '%.1f' % dx), ('dy', '%.1f' % dx), ('fn_z', "'z_%s.txt'" % name),
                           ('fn_mask', "'x_%s.txt'" % name), ('fn_sw', "'sw_%s.txt'" % name)] + reps)
    out('hss0_lock.txt', [[0.0 if j < 50 else H] * 2 for j in range(100)], '%.1f')
    print('make_saltwedge: %d grids, %d river cases and the lock exchange' % (len(GRIDS), len(CASES)))


if __name__ == '__main__':
    main()
