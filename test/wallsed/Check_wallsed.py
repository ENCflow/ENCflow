#!/usr/bin/env python3
"""wallsed の判定(developer.md §207)

  python3 Check_wallsed.py   save_<過程>_<壁>/state.dat(倍精度)から終了時の水深 h と地盤高 z を読む

z0 は初めの地盤高、「西側・東側」は壁の西と東(make_wallsed.is_west)。壁あり = bank・swall。
  (1) 壁の遮断   : 壁ありの 12 構成で、|Σ_西側(z − z0)| と |Σ_東側(z − z0)| < TOL
  (2) 全体の保存 : 18 構成で、|Σ(z − z0)| < TOL
  (3) 活性       : 壁ありの 12 構成で、壁に接するセルの max|z − z0| が、西側でも東側でも > ACT
  (4) 対照       : 壁なしの 6 構成で、|Σ_西側(z − z0)| > CTRL(同じ過程が、壁がなければ境を越えて砂を運ぶ)
  (5) 越流       : 水位差のある過程(fluv・route・mix・berode)の壁ありの 8 構成で、西側から東側へ移った水の体積 > VOL
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_wallsed import DX, FLOW, NX, NY, PROCS, WALLS, at_wall, h_of, is_west, z_of  # noqa: E402

TOL, ACT, CTRL, VOL = 1.0e-9, 1.0e-4, 1.0e-4, 1.0e4


def read_rec(f):
    n = struct.unpack('<i', f.read(4))[0]
    payload = f.read(n)
    if struct.unpack('<i', f.read(4))[0] != n:
        raise SystemExit('ERROR: broken record in state.dat')
    return payload


def read_rle(f):
    """state.dat の配列 1 つ(ゼロ抑制。行の順に NX × NY 個)。"""
    n, nrun = struct.unpack('<2q', read_rec(f))
    if n != NX * NY:
        raise SystemExit('ERROR: unexpected array size %d in state.dat' % n)
    runs = struct.unpack('<%dq' % (2 * nrun), read_rec(f))
    raw = read_rec(f)
    packed = struct.unpack('<%dd' % (len(raw) // 8), raw)
    out = [0.0] * n
    i = k = 0
    for r in range(nrun):
        i += runs[2 * r]
        m = runs[2 * r + 1]
        out[i:i + m] = packed[k:k + m]
        i += m
        k += m
    return out


def load(proc, wall, here='.'):
    """終了時の h と z(どちらも [j−1][i−1] の 2 次元のリスト)。"""
    with open(os.path.join(here, 'save_%s_%s' % (proc, wall), 'state.dat'), 'rb') as f:
        h, z = read_rle(f), read_rle(f)
    return [h[k * NX:(k + 1) * NX] for k in range(NY)], [z[k * NX:(k + 1) * NX] for k in range(NY)]


def measures(proc, wall, here='.'):
    """判定の値(西側と東側の Σ(z − z0)、全体の和、壁に接するセルの最大の変化、東側へ移った水の体積)。"""
    h, z = load(proc, wall, here)
    r = {'west': 0.0, 'east': 0.0, 'total': 0.0, 'actw': 0.0, 'acte': 0.0, 'vol': 0.0}
    for j in range(1, NY + 1):
        for i in range(1, NX + 1):
            dz = z[j - 1][i - 1] - z_of(i, j)
            w = is_west(i, j)
            r['west' if w else 'east'] += dz
            r['total'] += dz
            if at_wall(i, j):
                key = 'actw' if w else 'acte'
                r[key] = max(r[key], abs(dz))
            if not w:
                r['vol'] += (h[j - 1][i - 1] - h_of(i, j, proc)) * DX * DX
    return r


def judge(proc, wall, r):
    """(項目, 合否) の並び。"""
    out = [('volume (2)', abs(r['total']) < TOL)]
    if wall == 'none':
        out.append(('control (4)', abs(r['west']) > CTRL))
    else:
        out.append(('blocked (1)', abs(r['west']) < TOL and abs(r['east']) < TOL))
        out.append(('active (3)', min(r['actw'], r['acte']) > ACT))
        if FLOW[proc]:
            out.append(('overflow (5)', r['vol'] > VOL))
    return out


if __name__ == '__main__':
    print('sum of z - z0 (m cell) on each side, largest |z - z0| (m) in the cells next to the wall, water that crossed (m3)')
    print('%-13s %11s %11s %11s %9s %9s %9s' % ('run', 'west', 'east', 'total', 'west', 'east', 'water'))
    ok = True
    for proc in PROCS:
        for wall in WALLS:
            r = measures(proc, wall)
            res = judge(proc, wall, r)
            good = all(q for _, q in res)
            ok = ok and good
            print('%-13s %+11.3e %+11.3e %+11.3e %9.2e %9.2e %9.1f  %s' % (
                proc + '_' + wall, r['west'], r['east'], r['total'], r['actw'], r['acte'], r['vol'],
                'PASS' if good else 'FAIL: ' + ', '.join(n for n, q in res if not q)))
    print('Check_wallsed.py: ' + ('PASS' if ok else 'FAIL'))
    sys.exit(0 if ok else 1)
