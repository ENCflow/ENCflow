#!/usr/bin/env python3
# tide(潮位境界)の検定: 分布 1 枚 × 倍率の潮位(titype = 3)が海セルに置かれること(developer.md §23.3)
#   使い方: Check_tide.py [tag]   (既定 facv)
#   読むもの: param_<tag>.txt と、その fn_timap(分布)・fn_sw(海域マスク)、result_<tag>/FILENUMBER.csv・E*.txt
#
#   titype = 3 の海セルの潮位は η(i, j, t) = η_map(i, j) × φ(t)。φ は tival(時刻 min, 倍率)の折れ線
#   (線形補間。範囲の外は端の値)。潮位の更新は n = max(nint(60·dt_tiupdate/dt), 1) ステップごと(位相は
#   ステップ番号)なので、番号 k の出力(ステップ it)の海セルには、最後の更新のステップ it − mod(it, n) の
#   時刻 t0 + (it − mod(it, n))·dt の倍率を掛けた値が置かれている。出力の水位 E = z + h = (η − hsea0) + hsea0 が、
#   海域マスク(sw > 0)のどのセルでも、どの出力でも、分布 × 倍率に表示の丸め(f12.4 の最終桁の半分、
#   5e-5 m)で一致することを確かめる。構成 5 の分布(data_map/tv.txt)は海域の列の値が北(ファイルの 1 行目)
#   から南へ上がり、ほかの列は 0 なので、分布を南北・東西に取り違えたり、行と列を入れ替えたりすると一致
#   しない。MPI では、全域の分布を帯へ切り出す添字の誤りも見分ける。
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ATOL = 5e-5          # E の表示(f12.4)の最終桁の半分 (m)
NOUT_MIN = 5         # 出力の数の下限(0・60・120・180・240 s)


def namelist(path):
    """param_*.txt の「名前 = 値」を辞書にする(注釈を除く。配列の要素は名前に添字を含める)。"""
    vals = {}
    for line in open(path, encoding='utf-8'):
        line = line.split('!')[0].strip()
        m = re.match(r"(\w+(?:\([^)]*\))?)\s*=\s*(.+)$", line)
        if m:
            vals[m.group(1).replace(' ', '')] = m.group(2).strip().strip("'")
    return vals


def raster(path):
    """テキストのラスタ(空白区切り。1 行目が北)を行のリストにする。"""
    with open(path, encoding='utf-8') as f:
        return [[float(v) for v in line.split()] for line in f if line.strip()]


def same_shape(a, b):
    return len(a) == len(b) and all(len(ra) == len(rb) for ra, rb in zip(a, b))


def interp_series(t, ts, fs):
    """折れ線の線形補間。範囲の外は端の値(m_tide の interp_series と同じ分岐)。"""
    if t <= ts[0]:
        return fs[0]
    if t > ts[-1]:
        return fs[-1]
    for k in range(1, len(ts)):
        if t < ts[k]:
            return fs[k - 1] + (t - ts[k - 1]) / (ts[k] - ts[k - 1]) * (fs[k] - fs[k - 1])
    return fs[-1]


def check(tag):
    P = namelist(os.path.join(HERE, f'param_{tag}.txt'))
    res = os.path.join(HERE, P['dir_result'])
    dt, t0 = float(P['dt']), float(P.get('t0', '0'))
    nupd = max(int(round(float(P['dt_tiupdate']) * 60.0 / dt)), 1)
    tival = sorted((float(v.split(',')[0]) * 60.0, float(v.split(',')[1]))
                   for k, v in P.items() if k.startswith('tival('))
    ts, fs = zip(*tival)
    emap = raster(os.path.join(HERE, P['fn_timap']))
    sw = raster(os.path.join(HERE, P['fn_sw']))
    if not same_shape(emap, sw):
        print(f"  FAIL {P['fn_timap']} and {P['fn_sw']} differ in shape")
        print(f"=== tide check FAIL ({tag}: shape) ===")
        return 1
    cells = [(r, c) for r, row in enumerate(sw) for c, v in enumerate(row) if v > 0]
    if not cells:
        print(f"  FAIL no sea cells (sw > 0) in {P['fn_sw']}")
        print(f"=== tide check FAIL ({tag}: no sea cells) ===")
        return 1
    mapv = [emap[r][c] for r, c in cells]
    outs = []
    for line in open(os.path.join(res, 'FILENUMBER.csv')):
        f = [s.strip() for s in line.split(',')]
        if f[0].isdigit() and int(f[0]) < 9000:
            outs.append((int(f[0]), int(f[3])))
    nfail = 0
    worst = 0.0
    for n, it in outs:
        tu = t0 + (it - it % nupd) * dt             # 最後の更新の時刻
        fac = interp_series(tu, ts, fs)
        e = raster(os.path.join(res, f'E{n:04d}.txt'))
        if not same_shape(e, sw):
            print(f"  FAIL E{n:04d}: the shape differs from {P['fn_sw']}")
            nfail += 1
            continue
        dmax = max(abs(e[r][c] - emap[r][c] * fac) for r, c in cells)
        worst = max(worst, dmax)
        ok = dmax <= ATOL
        nfail += not ok
        print(("  ok   " if ok else "  FAIL ")
              + f"E{n:04d} (t = {t0 + it * dt:g} s, factor {fac:g}): sea cells = map x factor "
              + f"({len(cells)} cells, {min(mapv) * fac:.4f}..{max(mapv) * fac:.4f} m, "
              + f"max |diff| {dmax:.1e} m)")
    if len(outs) < NOUT_MIN:
        print(f"  FAIL only {len(outs)} outputs in {P['dir_result']}/FILENUMBER.csv (at least {NOUT_MIN})")
        nfail += 1
    if max(mapv) - min(mapv) <= 0.0:
        print(f"  FAIL the map {P['fn_timap']} is uniform over the sea cells (the orientation is not checked)")
        nfail += 1
    if nfail:
        print(f"=== tide check FAIL ({tag}: {nfail}) ===")
    else:
        print(f"=== tide check PASS ({tag}: {len(outs)} outputs, max |diff| {worst:.1e} m) ===")
    return nfail


def main():
    tags = sys.argv[1:] or ['facv']
    sys.exit(1 if sum(check(t) for t in tags) else 0)


if __name__ == '__main__':
    main()
