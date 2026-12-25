#!/usr/bin/env python3
"""test/gwwall の入力を書く。Run.sh・Run_MPI.sh が頭で呼ぶ。

薄い止水壁(f_gwwall。developer.md §235)の検定。領域外(マスク 0)の列・行で仕切った、互いに独立な帯を 1 つの
格子に並べ、壁の条件だけを変えて同時に計算する。帯の番号は西(北)から。

  構成    Δx    帯と壁
  tide    10 m  M2 潮汐。帯 1: 半透水の壁(K/λ = 400 m)、2: 不透の壁、3: 壁なし(天端が帯水層の底)
  steady  5 m   水位を固定した 2 つの端の間の定常の流れ(12 m → 8 m)。帯 1: 半透水の壁(K/λ = 100 m)、2: 不透で天端
                10 m、3: 半透水で天端 10 m、4: 壁なし、5: 1 と同じものを x 方向に置いた帯
  bed     5 m   steady の帯 1 本で、壁が河床の抵抗(f_gwbed = 2)と同じ境に立つもの
  plan    5 m   平面の流れ。1: 流れに平行な不透の壁、2: 45° の階段の壁(半透水。領域は 45° 回した長方形)
  none    5 m   plan の地図のまま、天端を帯水層の底より低くしたもの(壁のない面だけ。地図は plan のものを使う)
  fill0   10 m  涵養のある帯水層の、壁のない状態(終わりに状態を保存する)
  fill    10 m  fill0 の状態から、不透の壁(天端 8 m)を立てて再開する(貯留と越流)
  salt    10 m  全層が塩水の帯水層の M2 潮汐。帯 1: 海岸線(海のセルとの境)の半透水の壁(K/λ = 100 m)、2: 内陸の
                不透の壁、3: 壁なし、4: 不透で天端が帯水層の中ほど(−10 m)の壁
  barrier 5 m   淡水で満ちた海岸の帯水層へ海水が入るときの、下半分の不透の壁(天端 −10 m)。帯 1: 壁あり、2: 壁なし

  data_gwwall/<構成>_{mask,z,sd,rw,sw,zone,leak,crest,...}.txt と、潮汐の水位の時系列

行列の並びは先頭行が北端。
"""
import math
import os

OUT = 'data_gwwall'
DAY = 86400.0
TM2 = 12.42 * 3600.0      # M2 分潮の周期 (s)
NPC = 72                  # 1 周期の水位の点の数(出力間隔 621 s と同じ)
NOCREST = 9999.0          # 天端の制限なし(地下水は壁を越えない)

# 帯の幅(列数)と仕切りの列数。3 列にするのは、斜めのリンクが壁を横切る形を含めるため
W, GAP = 3, 1


class Grid:
    """マップの束。set で帯の矩形(行 j0..j1、列 i0..i1。0 始まり、両端を含む)に値を入れる"""

    def __init__(self, nx, ny, **fields):
        self.nx, self.ny = nx, ny
        self.f = {k: [[v] * nx for _ in range(ny)] for k, v in fields.items()}

    def set(self, i0, i1, j0, j1, **vals):
        for k, v in vals.items():
            for j in range(j0, j1 + 1):
                for i in range(i0, i1 + 1):
                    self.f[k][j][i] = v

    def write(self, name, fmts):
        for k, fmt in fmts.items():
            with open(os.path.join(OUT, f'{name}_{k}.txt'), 'w') as f:
                for r in self.f[k]:
                    f.write(' '.join(fmt % v for v in r) + '\n')


def write_cells(name, cells):
    """水位を規定するセルの一覧(1 始まりの i j)"""
    with open(os.path.join(OUT, name), 'w') as f:
        for i, j in cells:
            f.write(f'{i + 1} {j + 1}\n')


# ---------------------------------------------------------------- 構成 tide
TIDE = dict(dx=10.0, K=1e-3, Sy=0.1, base=-40.0, ground=2.0, amp=0.2, nsea=5, nland=45, ncyc=8,
            strips=[(1e-3 / 400.0, NOCREST), (0.0, NOCREST), (0.0, -9999.0)])   # (λ 1/s, 天端)


def make_tide():
    c = TIDE
    n = len(c['strips'])
    nx, ny = n * W + (n - 1) * GAP, c['nsea'] + c['nland']
    thick = -c['base']                       # 平均水位 0 m のときの飽和帯厚
    g = Grid(nx, ny, mask=0, z=c['ground'], sd=c['ground'] - c['base'], rw=0, zone=0, leak=0.0, crest=NOCREST)
    cells = []
    for m, (lam, crest) in enumerate(c['strips']):
        i0 = m * (W + GAP)
        g.set(i0, i0 + W - 1, 0, ny - 1, mask=1)
        # 北端の行 = 水位を与える河道のセル(河床 −1 m。土層厚は帯水層の平均の厚さと同じにする)
        g.set(i0, i0 + W - 1, 0, 0, z=-1.0, sd=thick, rw=1)
        g.set(i0, i0 + W - 1, c['nsea'], ny - 1, zone=1, leak=lam * DAY, crest=crest)
        cells += [(i, 0) for i in range(i0, i0 + W)]
    g.write('tide', dict(mask='%d', z='%.3f', sd='%.3f', rw='%d', zone='%d', leak='%.10g', crest='%.3f'))
    write_cells('tide_cells.txt', cells)
    with open(os.path.join(OUT, 'tide_stage.txt'), 'w') as f:
        for k in range(NPC * c['ncyc'] + 1):
            t = k * TM2 / NPC
            f.write('%.4f %.8f\n' % (t / 60.0, c['amp'] * math.sin(2.0 * math.pi * t / TM2)))
    print(f'make_input: tide: {n} strips of {ny} rows')


# ---------------------------------------------------------------- 構成 steady・bed
STEADY = dict(dx=5.0, K=1e-3, Sy=0.1, h1=12.0, h2=8.0, ground=15.0, depth=0.1, n1=5, n=13,
              lam=1e-3 / 100.0, bed=1e-3 / 50.0, crest=10.0)
#   帯の行 0 と n−1 が水位を固定する端。壁は行 n1−1 と n1 の間(構成 bed は行 0 と 1 の間)
STRIPS = [('lam', None), (None, 'crest'), ('lam', 'crest'), (None, 'none')]    # steady の帯 1〜4 の (λ, 天端)


def fixed_end(g, i, j, h, c, lst):
    """水位を固定する端の河道のセル: 土層厚 = 固定する水位の高さ(飽和帯厚が水位の高さと同じになる)、湛水 0.1 m"""
    g.set(i, i, j, j, z=h - c['depth'], sd=h, rw=1)
    lst.append((i, j))


def strip_wall(c, strip):
    """帯の (λ (1/s), 天端 (m))"""
    lam = c['lam'] if strip[0] else 0.0
    crest = {None: NOCREST, 'crest': c['crest'], 'none': -9999.0}[strip[1]]
    return lam, crest


def make_steady():
    c = STEADY
    n = c['n']
    nx, ny = max(len(STRIPS) * (W + GAP) - GAP, n), n + GAP + W
    g = Grid(nx, ny, mask=0, z=c['ground'], sd=c['ground'], rw=0, zone=0, leak=0.0, crest=NOCREST)
    up, down = [], []
    for m, strip in enumerate(STRIPS):
        lam, crest = strip_wall(c, strip)
        i0 = m * (W + GAP)
        g.set(i0, i0 + W - 1, 0, n - 1, mask=1)
        g.set(i0, i0 + W - 1, c['n1'], n - 1, zone=1, leak=lam * DAY, crest=crest)
        for i in range(i0, i0 + W):
            fixed_end(g, i, 0, c['h1'], c, up)
            fixed_end(g, i, n - 1, c['h2'], c, down)
    # x 方向の帯(帯 5)
    j0 = n + GAP
    g.set(0, n - 1, j0, j0 + W - 1, mask=1)
    g.set(c['n1'], n - 1, j0, j0 + W - 1, zone=1, leak=c['lam'] * DAY)
    for j in range(j0, j0 + W):
        fixed_end(g, 0, j, c['h1'], c, up)
        fixed_end(g, n - 1, j, c['h2'], c, down)
    g.write('steady', dict(mask='%d', z='%.3f', sd='%.3f', rw='%d', zone='%d', leak='%.10g', crest='%.3f'))
    write_cells('steady_up.txt', up)
    write_cells('steady_down.txt', down)
    print(f'make_input: steady: {len(STRIPS)} strips in y and 1 in x, {n} cells between the fixed heads')


def make_bed():
    c = STEADY
    n = c['n']
    g = Grid(W, n, z=c['ground'], sd=c['ground'], rw=0, zone=0, bed=1.0e9)
    up, down = [], []
    g.set(0, W - 1, 1, n - 1, zone=1)
    for i in range(W):
        fixed_end(g, i, 0, c['h1'], c, up)
        fixed_end(g, i, n - 1, c['h2'], c, down)
    g.set(0, W - 1, 0, 0, bed=c['bed'] * DAY)       # 上流の端だけ。下流の端は抵抗が効かない大きな値
    g.write('bed', dict(z='%.3f', sd='%.3f', rw='%d', zone='%d', bed='%.10g'))
    write_cells('bed_up.txt', up)
    write_cells('bed_down.txt', down)
    print(f'make_input: bed: 1 strip, {n} cells between the fixed heads')


# ---------------------------------------------------------------- 構成 plan
PLAN = dict(dx=5.0, K=1e-3, Sy=0.1, h1=12.0, h2=8.0, ground=15.0, depth=0.1, lam=1e-3 / 100.0,
            nw=11, nr=13, iwall=4,          # 1: 幅 nw 列 × nr 行、壁は列 iwall と iwall+1 の間
            a=10, b=14)                     # 2: u = i + j、v = i − j で −a <= u <= a+1、|v| <= b(45° 回した長方形)


def plan_diag(c):
    """45° の領域の配置: 中心の (i, j) と格子の大きさ"""
    half = (c['a'] + c['b']) // 2 + 1
    ic = c['nw'] + GAP + half
    jc = half
    return ic, jc, half


def make_plan():
    c = PLAN
    ic, jc, half = plan_diag(c)
    nx, ny = ic + half + 1, 2 * half + 1
    g = Grid(nx, ny, mask=0, z=c['ground'], sd=c['ground'], rw=0, zone=0, leak=0.0, crest=NOCREST)
    up, down = [], []
    # 1: 北端と南端の行の水位を固定。壁は流れに平行(不透)
    g.set(0, c['nw'] - 1, 0, c['nr'] - 1, mask=1)
    g.set(c['iwall'] + 1, c['nw'] - 1, 0, c['nr'] - 1, zone=1, leak=0.0)
    for i in range(c['nw']):
        fixed_end(g, i, 0, c['h1'], c, up)
        fixed_end(g, i, c['nr'] - 1, c['h2'], c, down)
    # 2: 45° の壁。i + j が s 以下と s + 1 以上の境
    for j in range(ny):
        for i in range(c['nw'] + GAP, nx):
            u, v = (i - ic) + (j - jc), (i - ic) - (j - jc)
            if abs(v) > c['b'] or u < -c['a'] or u > c['a'] + 1:
                continue
            g.set(i, i, j, j, mask=1)
            if u >= 1:
                g.set(i, i, j, j, zone=2, leak=c['lam'] * DAY)
            if u == -c['a']:
                fixed_end(g, i, j, c['h1'], c, up)
            elif u == c['a'] + 1:
                fixed_end(g, i, j, c['h2'], c, down)
    g.write('plan', dict(mask='%d', z='%.3f', sd='%.3f', rw='%d', zone='%d', leak='%.10g', crest='%.3f'))
    write_cells('plan_up.txt', up)
    write_cells('plan_down.txt', down)
    print(f'make_input: plan: {nx} x {ny} cells')


# ---------------------------------------------------------------- 構成 fill0・fill
FILL = dict(dx=10.0, K=1e-3, Sy=0.1, W=1e-7, h0=5.0, ground=12.0, depth=0.1, n=31, n1=10, crest=8.0)


def make_fill():
    c = FILL
    g = Grid(W, c['n'], z=c['ground'], sd=c['ground'], rw=0, zone=0)
    g.set(0, W - 1, 0, 0, z=c['h0'] - c['depth'], sd=c['h0'], rw=1)
    g.set(0, W - 1, c['n1'], c['n'] - 1, zone=1)
    g.write('fill', dict(z='%.3f', sd='%.3f', rw='%d', zone='%d'))
    write_cells('fill_cells.txt', [(i, 0) for i in range(W)])
    print(f'make_input: fill: {c["n"]} rows, wall between rows {c["n1"]} and {c["n1"] + 1}')


# ---------------------------------------------------------------- 構成 salt
SALT = dict(dx=10.0, K=1e-3, Sy=0.1, eps=0.025, base=-20.0, ground=2.0, amp=0.2, nsea=2, nland=35, ncyc=8,
            n1=5, strips=[(1e-3 / 100.0, NOCREST, 0), (0.0, NOCREST, 5), (0.0, -9999.0, 5), (0.0, -10.0, 5)])
#   strips: (λ 1/s, 天端, 壁の海側にある陸の行数。0 = 海岸線)


def make_salt():
    c = SALT
    n = len(c['strips'])
    nx, ny = n * W + (n - 1) * GAP, c['nsea'] + c['nland']
    g = Grid(nx, ny, mask=0, z=c['ground'], sd=c['ground'] - c['base'], sw=0, zone=0, leak=0.0, crest=NOCREST,
             hgs0=-c['base'] * c['Sy'])
    for m, (lam, crest, nw) in enumerate(c['strips']):
        i0 = m * (W + GAP)
        g.set(i0, i0 + W - 1, 0, ny - 1, mask=1)
        g.set(i0, i0 + W - 1, 0, c['nsea'] - 1, z=-5.0, sd=1.0, sw=1, hgs0=0.0)
        g.set(i0, i0 + W - 1, c['nsea'] + nw, ny - 1, zone=1, leak=lam * DAY, crest=crest)
    g.write('salt', dict(mask='%d', z='%.3f', sd='%.3f', sw='%d', zone='%d', leak='%.10g', crest='%.3f', hgs0='%.6f'))
    with open(os.path.join(OUT, 'salt_tide.txt'), 'w') as f:
        f.write('&list_tide\n  titype = 2\n  hsea0 = 1.0\n  dt_tiupdate = 0.1\n')
        for k in range(NPC * c['ncyc'] + 1):
            t = k * TM2 / NPC
            f.write('  tival(1:2,%d) = %.4f, %.8f\n' % (k + 1, t / 60.0, c['amp'] * math.sin(2.0 * math.pi * t / TM2)))
        f.write('/\n')
    print(f'make_input: salt: {n} strips of {c["nland"]} land rows')


# ---------------------------------------------------------------- 構成 barrier
BARRIER = dict(dx=5.0, K=1e-3, Sy=0.1, eps=0.025, base=-20.0, ground=3.0, W=8e-7, nsea=2, nland=30, n1=5,
               strips=[(0.0, -10.0), (0.0, -9999.0)])


def make_barrier():
    c = BARRIER
    n = len(c['strips'])
    nx, ny = n * W + (n - 1) * GAP, c['nsea'] + c['nland']
    g = Grid(nx, ny, mask=0, z=c['ground'], sd=c['ground'] - c['base'], sw=0, zone=0, leak=0.0, crest=NOCREST)
    for m, (lam, crest) in enumerate(c['strips']):
        i0 = m * (W + GAP)
        g.set(i0, i0 + W - 1, 0, ny - 1, mask=1)
        g.set(i0, i0 + W - 1, 0, c['nsea'] - 1, z=-5.0, sd=1.0, sw=1)
        g.set(i0, i0 + W - 1, c['nsea'] + c['n1'], ny - 1, zone=1, leak=lam * DAY, crest=crest)
    g.write('barrier', dict(mask='%d', z='%.3f', sd='%.3f', sw='%d', zone='%d', leak='%.10g', crest='%.3f'))
    print(f'make_input: barrier: {n} strips of {c["nland"]} land rows')


def main():
    os.makedirs(OUT, exist_ok=True)
    make_tide()
    make_steady()
    make_bed()
    make_plan()
    make_fill()
    make_salt()
    make_barrier()


if __name__ == '__main__':
    main()
