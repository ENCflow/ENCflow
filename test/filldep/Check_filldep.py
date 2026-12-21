#!/usr/bin/env python3
"""test/filldep の検定: 窪地充填 f_fill_depres(&list_initial)の水位と排水口の規則(developer.md §179)。

充填は、対象のセルの水位を「排水口へ下る経路の最も高い地盤」(越流点)の高さにする。対象は 1 なら海を除く
有効なセル、2・3 なら河道のセル。排水口は、8 近傍に格子の外・計算の外(マスク 0)・海のセルを持つ対象の
セル。判定は開始時の分布(result_*/H0000.bil・Z0000.bil。float32)で行う:

  (1) basin: 全セルの水深が、同じ規則の水位を別の方法(排水口から近傍へ水位を下げ直す反復。先入れ先出しの
      待ち行列で変化がなくなるまで)で求めた値と一致する(差 2e-5 m 以下。水位が地盤と同じセルは 0)
  (2) basin の作った窪地: A 池は切れ目の高さまで(水深 = 3.9 − z。島は 0)、B 窪は計算の外へ抜けて 0、
      C 窪は西の端の列の地盤高まで(水深 = z(1, j) − z)
  (3) channel: 穴だけが下流の隣のセルの高さまで(水深 = z(2, 101) − z(2, 100) = 0.99 m)、ほかは 0
  (4) river: 川の穴は下流の隣のセルの高さまで(0.9 m)、北岸のくぼみは東の縁のセルの高さまで(1.2・1.3・1.4 m)。
      全セルが (1) の別の方法の値と一致する
  (5) river_s(転置した格子): 水深が river の転置とビット一致
  (6) river2(河道だけ): 川のセルは (4) と同じ、川でないセルは初期水深 h0 = 0.05 m のまま(くぼみも満たさない)
  (7) river3(河道だけ + 地盤高へ転換): 水深は川のセルが 0、川でないセルが 0.05 m。地盤高は川の穴だけが
      下流の隣のセルの高さに上がり、ほかは入力のまま
  (8) noout: 排水口に届かない川(5〜55 列目)は、届かないセルの数(51)と最初のセル (5, 5) を示して止まる
  (9) basin・channel・river: 充填の後は流れがなく、10 分後の水深が開始時とビット一致する
"""
import collections
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_input as M  # noqa: E402

TOL = 2.0e-5      # 水深の許容差 (m)。float32 の出力と単精度のビルドの丸めの分
H0 = 0.05         # river2・river3 の初期水深 (m)
nfail = 0


def check(ok, msg):
    global nfail
    print(('  OK   ' if ok else '  FAIL ') + msg)
    nfail += not ok


def f32(x):
    return struct.unpack('<f', struct.pack('<f', x))[0]


def text_raster(name, conv=float):
    with open(os.path.join(HERE, M.OUT, name)) as f:
        return [[conv(v) for v in line.split()] for line in f if line.strip()]


def bil(res, name, nx, ny):
    with open(os.path.join(HERE, res, name), 'rb') as f:
        v = struct.unpack('<%df' % (nx * ny), f.read())
    return [list(v[j * nx:(j + 1) * nx]) for j in range(ny)]


def minimax(z, target, valid, sea):
    """排水口から近傍へ水位を下げ直す反復(先入れ先出し)で、各対象セルの水位(排水口へ下る経路の最も高い
    地盤の最小)を求める。モデルの優先度付きの充填(水位の低い順に一度ずつ決める)とは別の方法。"""
    ny, nx = len(z), len(z[0])
    inf = float('inf')
    lev = [[inf] * nx for _ in range(ny)]
    nb = [(di, dj) for dj in (-1, 0, 1) for di in (-1, 0, 1) if (di, dj) != (0, 0)]
    q = collections.deque()
    for j in range(ny):
        for i in range(nx):
            if not target[j][i]:
                continue
            for di, dj in nb:
                ii, jj = i + di, j + dj
                if not (0 <= ii < nx and 0 <= jj < ny) or not valid[jj][ii] or sea[jj][ii]:
                    lev[j][i] = z[j][i]
                    q.append((i, j))
                    break
    while q:
        i, j = q.popleft()
        for di, dj in nb:
            ii, jj = i + di, j + dj
            if 0 <= ii < nx and 0 <= jj < ny and target[jj][ii]:
                c = max(z[jj][ii], lev[j][i])
                if c < lev[jj][ii]:
                    lev[jj][ii] = c
                    q.append((ii, jj))
    return lev


def compare(tag, h, z, lev, target):
    """対象のセルの水深を、水位 − 地盤高と比べる。(最大の差, 水位が地盤と同じで 0 でないセルの数, 届かないセルの数)"""
    dmax, nz, nun = 0.0, 0, 0
    for j, row in enumerate(z):
        for i, zz in enumerate(row):
            if not target[j][i]:
                continue
            if lev[j][i] == float('inf'):
                nun += 1
                continue
            want = f32(lev[j][i] - zz)
            if lev[j][i] == zz:
                nz += h[j][i] != 0.0
            dmax = max(dmax, abs(h[j][i] - want))
    return dmax, nz, nun


def basin():
    print('(1)(2)(9) basin: f_fill_depres = 1, sea in the east, an outside block and the west grid edge')
    nx, ny = M.BX, M.BY
    z = text_raster('basin_z.txt')
    valid = text_raster('basin_mask.txt', int)
    sea = text_raster('basin_sea.txt', int)
    target = [[valid[j][i] == 1 and sea[j][i] == 0 for i in range(nx)] for j in range(ny)]
    h = bil('result_basin', 'H0000.bil', nx, ny)
    lev = minimax(z, target, valid, sea)
    dmax, nz, nun = compare('basin', h, z, lev, target)
    check(dmax <= TOL and nz == 0 and nun == 0,
          f'(1) depth = level - z at all {sum(map(sum, target))} target cells: max |diff| {dmax:.2e} m '
          f'(<= {TOL:g}), nonzero where level = ground {nz}, unreached {nun}')
    zn = z[M.NOTCH[1] - 1][M.NOTCH[0] - 1]
    i1, i2, j1, j2 = M.POND
    dA = max(abs(h[j - 1][i - 1] - f32(0.0 if (i, j) == M.ISLAND else zn - z[j - 1][i - 1]))
             for j in range(j1, j2 + 1) for i in range(i1, i2 + 1))
    island = h[M.ISLAND[1] - 1][M.ISLAND[0] - 1]
    hole = h[M.HOLE[1] - 1][M.HOLE[0] - 1]
    check(dA <= TOL and island == 0.0,
          f'(2) pond A fills to the notch level {zn:.4f} m: max |depth - (notch - z)| {dA:.2e} m, '
          f'deep hole {hole:.4f} m, island {island:g} m')
    i1, i2, j1, j2 = M.BOWL_B
    hB = max(h[j - 1][i - 1] for j in range(j1, j2 + 1) for i in range(i1, i2 + 1))
    check(hB == 0.0, f'(2) bowl B (touching the outside block) drains: max depth {hB:g} m')
    i1, i2, j1, j2 = M.BOWL_C
    dC = max(abs(h[j - 1][i - 1] - f32(z[j - 1][0] - z[j - 1][i - 1]))
             for j in range(j1, j2 + 1) for i in range(i1, i2 + 1))
    hc = sorted({round(h[j - 1][i - 1], 4) for j in range(j1, j2 + 1) for i in range(i1, i2 + 1)})
    check(dC <= TOL, f'(2) bowl C (touching the west edge) fills to the edge column z(1, j): '
          f'max |diff| {dC:.2e} m, depths {hc} m')
    steady('basin', nx, ny)


def steady(tag, nx, ny):
    a = open(os.path.join(HERE, f'result_{tag}', 'H0000.bil'), 'rb').read()
    b = open(os.path.join(HERE, f'result_{tag}', 'H0001.bil'), 'rb').read()
    check(a == b, f'(9) {tag}: the depth after 10 min is bit-identical to the start (the filled water is at rest)')


def channel():
    print('(3)(9) channel: 3 x 7000, one hole 6900 cells upstream of the sea')
    nx, ny = M.CX, M.CY
    z = text_raster('channel_z.txt')
    h = bil('result_channel', 'H0000.bil', nx, ny)
    want = f32(z[M.C_HOLE][1] - z[M.C_HOLE - 1][1])
    hh = h[M.C_HOLE - 1][1]
    other = max(h[j][i] for j in range(ny) for i in range(nx) if (i, j) != (1, M.C_HOLE - 1))
    check(abs(hh - want) <= TOL and other == 0.0,
          f'(3) hole depth {hh:.4f} m (= z downstream - z hole {want:.4f}), max depth elsewhere {other:g} m')
    steady('channel', nx, ny)


def river():
    print('(4)(5)(9) river: 60 x 9, no sea, the channel leaves through the east edge (and transposed)')
    nx, ny = M.RX, M.RY
    z = text_raster('river_z.txt')
    valid = [[1] * nx for _ in range(ny)]
    sea = [[0] * nx for _ in range(ny)]
    target = [[True] * nx for _ in range(ny)]
    h = bil('result_river', 'H0000.bil', nx, ny)
    lev = minimax(z, target, valid, sea)
    dmax, nz, nun = compare('river', h, z, lev, target)
    r = M.R_ROW - 1
    pit = h[r][M.R_PIT - 1]
    wpit = f32(z[r][M.R_PIT] - z[r][M.R_PIT - 1])
    i1, i2, jh = M.R_HOLLOW
    dH = max(abs(h[jh - 1][i - 1] - f32(z[jh - 1][i2] - z[jh - 1][i - 1])) for i in range(i1, i2 + 1))
    hol = [round(h[jh - 1][i - 1], 4) for i in range(i1, i2 + 1)]
    check(dmax <= TOL and nz == 0 and nun == 0 and abs(pit - wpit) <= TOL and dH <= TOL,
          f'(4) pit {pit:.4f} m (= {wpit:.4f}), hollow {hol} m (to the east rim, max |diff| {dH:.2e}); '
          f'all cells vs the other method: max |diff| {dmax:.2e} m, nonzero at ground {nz}, unreached {nun}')
    hs = bil('result_river_s', 'H0000.bil', ny, nx)
    check(all(hs[i][j] == h[j][i] for j in range(ny) for i in range(nx)),
          '(5) river_s (south through the south edge) is the bit-identical transpose of river')
    steady('river', nx, ny)
    return z, h


def river_only(z, h1):
    print('(6)(7) river2 / river3: f_fill_depres = 2 / 3 (channel cells only), h0 = 0.05 m')
    nx, ny = M.RX, M.RY
    r = M.R_ROW - 1
    w0 = f32(H0)
    h2 = bil('result_river2', 'H0000.bil', nx, ny)
    land2 = max(abs(h2[j][i] - w0) for j in range(ny) for i in range(nx) if j != r)
    chan2 = max(abs(h2[r][i] - h1[r][i]) for i in range(nx))
    check(land2 == 0.0 and chan2 == 0.0,
          f'(6) channel cells as in (4) (max |diff| {chan2:g}), other cells keep h0 (max |h - h0| {land2:g}; '
          f'the bank hollow is not filled)')
    h3 = bil('result_river3', 'H0000.bil', nx, ny)
    z3 = bil('result_river3', 'Z0000.bil', nx, ny)
    land3 = max(abs(h3[j][i] - w0) for j in range(ny) for i in range(nx) if j != r)
    chan3 = max(h3[r])
    zp = z3[r][M.R_PIT - 1]
    wz = f32(z[r][M.R_PIT])
    zo = max(abs(z3[j][i] - f32(z[j][i])) for j in range(ny) for i in range(nx) if (i, j) != (M.R_PIT - 1, r))
    check(land3 == 0.0 and chan3 == 0.0 and abs(zp - wz) <= TOL and zo == 0.0,
          f'(7) channel depth max {chan3:g}, other cells keep h0 (max |h - h0| {land3:g}); pit ground raised to '
          f'{zp:.4f} m (= z downstream {wz:.4f}), other ground unchanged (max |diff| {zo:g})')


def noout():
    print('(8) noout: f_fill_depres = 2 with a channel that reaches no outlet')
    rc = open(os.path.join(HERE, 'wrk_noout_rc.txt')).read().strip()
    log = open(os.path.join(HERE, 'Screen_noout.log'), errors='replace').read()
    n = M.NOOUT[1] - M.NOOUT[0] + 1
    ok = rc != '0' and f'{n} channel cell(s) cannot drain to an outlet' in log \
        and f'(i, j) = ({M.NOOUT[0]}, {M.R_ROW})' in log
    check(ok, f'(8) stopped (exit status {rc}) naming {n} cells and the first one ({M.NOOUT[0]}, {M.R_ROW})')


def run(fn, *args):
    """検定の 1 節を回す。結果のファイルがない・読めないときは、その節を不合格にして先へ進む。"""
    try:
        return fn(*args)
    except (OSError, struct.error, ValueError, IndexError) as e:
        check(False, f'{fn.__name__}: cannot read the results ({e})')
        return None


def main():
    run(basin)
    run(channel)
    zh = run(river)
    if zh is not None:
        run(river_only, *zh)
    else:
        check(False, 'river_only: skipped (river failed)')
    run(noout)
    if nfail:
        print(f'=== filldep check: {nfail} FAIL ===')
        sys.exit(1)
    print('=== filldep check: all PASS ===')


if __name__ == '__main__':
    main()
