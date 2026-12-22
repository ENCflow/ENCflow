#!/usr/bin/env python3
"""test/recordxy の検定: 計測の CSV の見出しの座標(developer.md §163)。

  python3 Check_recordxy.py <local|geo|ll> <セル番号指定の結果> <実座標指定の結果>

同じ 4 点のプローブと 3 本の測線を、セル番号で指定した計算(pbxytype = flxytype = 0)と、そのセルの中心の
実座標で指定した計算(pbxytype = flxytype = 1)の CSV を比べる。

  1. 見出しのセル番号(ix, iy。測線は ixR, iyR, ixL, iyL)が、指定したセル番号に一致する(実座標の計算では、
     座標から求めたセル番号が同じセルになる)
  2. 見出しの座標(x, y。測線は xR, yR, xL, yL)が、どちらの計算でも、そのセルの中心の実座標(x 東・y 北が正)
     に一致する。ローカル座標は ((i − 0.5) Δx, (ny − j + 0.5) Δy)(南西端が原点)、地理参照は北西隅の外縁
     (xul, yul) から (xul + (i − 0.5) Δx, yul − (j − 0.5) Δy)(経緯度の格子では Δx・Δy がセルの大きさの度)。
     見出しの単位の表記が (m)(経緯度の格子は (deg))で、見出しは m なら小数 3 桁、度なら小数 6 桁で書かれる
     ので、差は 0.0015 m 以下・1.5e-6 度以下(単位の表記がなければ、その項目は不合格)
  3. プローブの最初の記録(t = 0)の水深が、そのセルの初期水深 1.0 + 0.01 i + 0.1 j に一致する(記録したのが、
     西から i 列目・北から j 行目のセル)
  4. 2 つの計算のプローブの記録(# で始まらない行)が全行一致する(同じセルを記録する)
  5. 測線の見出しの長さ(length of transect)が定義に一致する。セル番号指定は、両端のセルの中心を結ぶ直線を、
     長手方向(セルの数の多い向き)に両端のセルの外縁まで延ばした長さ (n_l + 1) Δl √(1 + (n_s Δs / (n_l Δl))²)
     (n_l・n_s は長手・短手のセルの数の差、Δl・Δs はその向きのセルの大きさ)、実座標指定は与えた線分の長さ。
     見出しは小数 3 桁なので、差 0.0015 以下
CI のランナーで回すので標準ライブラリだけで書く(developer.md §10)。
"""
import os
import sys

# 使い方の表示(端末に出す文は英語。developer.md §34.2)。冒頭の docstring は日本語の説明として残す
USAGE = """Check_recordxy.py: checks of test/recordxy: the coordinates in the headers of the record CSV files
(developer.md §163)

  python3 Check_recordxy.py <local|geo|ll> <result with cell indices> <result with coordinates>

Compares the CSV files of the same 4 probes and 3 transects given by cell indices (pbxytype = flxytype = 0) and by
the coordinates of the cell centres (pbxytype = flxytype = 1). local: local coordinates, geo: a georeferenced
grid in m, ll: a latitude-longitude grid (the header coordinates in degrees).
"""

NX, NY = 8, 12
DX, DY = 100.0, 50.0          # セルの大きさ (m)。測線の長さは、経緯度の格子でもこの m で測る
# 格子ごとの北西隅の外縁(ローカル座標は None)、見出しの座標のセルの大きさ、単位の表記、判定 2 の許容
GRIDS = {
    'local': {'origin': None, 'cell': (DX, DY), 'unit': 'm', 'tol': 0.0015},
    'geo': {'origin': (500000.0, 4000600.0), 'cell': (DX, DY), 'unit': 'm', 'tol': 0.0015},
    'll': {'origin': (140.0, 44.0), 'cell': (0.00125, 0.00045), 'unit': 'deg', 'tol': 1.5e-6},
}
PROBES = [(1, 1), (8, 12), (3, 2), (6, 9)]
FLUXES = [((2, 1), (2, 12)), ((1, 5), (8, 5)), ((2, 3), (7, 11))]
TOL_LEN = 0.0015              # 測線の長さ(m、小数 3 桁)の許容


def center(mode, i, j):
    """セル (i, j) の中心の実座標(経緯度の格子は度)"""
    gr = GRIDS[mode]
    if gr['origin'] is None:
        return (i - 0.5) * DX, (NY - j + 0.5) * DY
    (xul, yul), (csx, csy) = gr['origin'], gr['cell']
    return xul + (i - 0.5) * csx, yul - (j - 0.5) * csy


def h0(i, j):
    return 1.0 + 0.01 * i + 0.1 * j


def transect_length(tag, i0, j0, i1, j1):
    """測線の見出しの長さの定義(項目 5)。tag = 'cell'(セル番号指定)か 'xy'(実座標指定。セルの中心どうし)"""
    lx, ly = abs(i1 - i0) * DX, abs(j1 - j0) * DY       # 中心どうしの x・y の長さ
    if tag == 'xy':
        return (lx * lx + ly * ly) ** 0.5
    if abs(i1 - i0) >= abs(j1 - j0):                    # x が長手(セルの数で決める。45° も x)
        return (abs(i1 - i0) + 1) * DX * (1.0 + (ly / lx) ** 2) ** 0.5
    return (abs(j1 - j0) + 1) * DY * (1.0 + (lx / ly) ** 2) ** 0.5


def read_csv(path):
    """見出し {名前: [値]} と、記録の行(文字列のまま)と、列名の行"""
    head, rows, cols = {}, [], None
    with open(path) as f:
        for line in f:
            line = line.rstrip('\n')
            if line.startswith('#'):
                if '=,' in line:
                    key, val = line[1:].split('=,', 1)
                    head[key.strip()] = [v.strip() for v in val.split(',')]
                else:
                    cols = [c.strip() for c in line[1:].split(',')]
            elif line.strip():
                rows.append(line)
    return head, rows, cols


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in GRIDS:
        print(USAGE)
        sys.exit(2)
    mode, rcell, rxy = sys.argv[1:]
    unit, tol = GRIDS[mode]['unit'], GRIDS[mode]['tol']
    fmt = '%.3f' if unit == 'm' else '%.6f'
    ng = 0

    def check(cond, msg):
        nonlocal ng
        print(('  ok   ' if cond else '  NG   ') + msg)
        if not cond:
            ng += 1

    print('recordxy (%s): %s (cell indices) vs %s (real coordinates)' % (mode, rcell, rxy))
    for k, (i, j) in enumerate(PROBES, 1):
        xe, ye = center(mode, i, j)
        got = {}
        for tag, rdir in (('cell', rcell), ('xy', rxy)):
            head, rows, cols = read_csv(os.path.join(rdir, 'probes', 'probe%04d.csv' % k))
            ix, iy = int(head['ix'][0]), int(head['iy'][0])
            hcol = cols.index('h(m)')
            hfirst = float(rows[0].split(',')[hcol])
            check((ix, iy) == (i, j), 'probe %d (%s): cell (%d, %d), expected (%d, %d)' % (k, tag, ix, iy, i, j))
            kx, ky = 'x(%s)' % unit, 'y(%s)' % unit
            if kx in head and ky in head:
                x, y = float(head[kx][0]), float(head[ky][0])
                check(abs(x - xe) <= tol and abs(y - ye) <= tol,
                      ('probe %%d (%%s): header (x, y) = (%s, %s) %s, cell center (%s, %s)' % (fmt, fmt, unit, fmt, fmt))
                      % (k, tag, x, y, xe, ye))
            else:
                check(False, 'probe %d (%s): header has no %s, %s (labels: %s)'
                      % (k, tag, kx, ky, ', '.join(h for h in head if h.startswith(('x', 'y')))))
            check(abs(hfirst - h0(i, j)) < 1e-4,
                  'probe %d (%s): first recorded depth %.5f m, initial depth of cell (%d, %d) %.5f m'
                  % (k, tag, hfirst, i, j, h0(i, j)))
            got[tag] = rows
        check(got['cell'] == got['xy'], 'probe %d: all %d records identical between the two specifications'
              % (k, len(got['cell'])))

    for k, ((i0, j0), (i1, j1)) in enumerate(FLUXES, 1):
        e = center(mode, i0, j0) + center(mode, i1, j1)
        for tag, rdir in (('cell', rcell), ('xy', rxy)):
            head, rows, cols = read_csv(os.path.join(rdir, 'fluxes', 'flux%04d.csv' % k))
            ixy = tuple(int(v) for v in head['ixR, iyR, ixL, iyL'])
            check(ixy == (i0, j0, i1, j1), 'flux %d (%s): cells %s, expected %s' % (k, tag, ixy, (i0, j0, i1, j1)))
            kxy = 'xR, yR, xL, yL(%s)' % unit
            if kxy in head:
                xy = [float(v) for v in head[kxy]]
                check(max(abs(a - b) for a, b in zip(xy, e)) <= tol,
                      'flux %d (%s): header (xR, yR, xL, yL) = (%s) %s, cell centers (%s)'
                      % (k, tag, ', '.join(fmt % v for v in xy), unit, ', '.join(fmt % v for v in e)))
            else:
                check(False, 'flux %d (%s): header has no %s (labels: %s)'
                      % (k, tag, kxy, ', '.join(h for h in head if h.startswith('xR'))))
            tl = float(head['length of transect(m)'][0])
            tle = transect_length(tag, i0, j0, i1, j1)
            check(abs(tl - tle) <= TOL_LEN,
                  'flux %d (%s): header length %.3f m, definition %.3f m' % (k, tag, tl, tle))

    if ng:
        print('=== recordxy check (%s) FAIL: %d item(s) ===' % (mode, ng))
        sys.exit(1)
    print('=== recordxy check (%s) PASS ===' % mode)


if __name__ == '__main__':
    main()
