#!/usr/bin/env python3
"""sliver の判定(Run.sh・Run_MPI.sh が呼ぶ。developer.md §137)

  python3 Check_sliver.py        全ケースの結果(result_<case>/)を判定して数表を書く

判定(どれも 3 時間の終わり = E0003・H0003。2 時間の結果 E0002 と比べて定常も確かめる):
  1. dg(45° の 1 列に 1 セル): 幅 0.01 m の角のセルを添えた構成と添えない構成の、河道セルの水位の差が 2 mm 以下
  2. ax(格子に沿う 2 行): 同じく、区間の 20〜80 % の河道セルの水位の差が等流水深の 1 % 以下。残る差(1.5 cm 前後)は、
     移流項が細片の行を濡れた隣として数える分で、細片の幅によらない(0.01 m と 0.001 m で同じ。§137.2)
  3. 河道の水位の 2 → 3 時間の変化が 2 mm 以下(定常)
  4. 添えない構成の区間の中ほど(40〜60 %)の水深が、マニングの等流水深と 1 % 以内(dg は斜めの自然幅 70.7 m、
     ax は幅 200 m で数える)
§137 の規則の前の版は、判定 1 で 1.2 m、判定 2 で 0.33 m の差になって不合格になる。

Python の標準ライブラリだけで書く(毎 push の CI で回す。ランナーに numpy はない。developer.md §10)。格子は行のリスト
(行 = 列の値のリスト)で持つ。
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_sliver as ms

TOL_DG, TOL_AX_REL, TOL_STEADY, TOL_HN = 2.0e-3, 0.01, 2.0e-3, 0.01


def info(name):
    d = {}
    for line in open(f"d_{name}/info.txt"):
        k, v = line.split()
        d[k] = v
    return d


def loadgrid(path, conv=float):
    """空白区切りの格子の表(1 行が格子の 1 行)を、行のリストで読む"""
    rows = [[conv(v) for v in line.split()] for line in open(path)]
    rows = [r for r in rows if r]
    if any(len(r) != len(rows[0]) for r in rows):
        sys.exit(f"FAIL: the rows of {path} differ in length")
    return rows


def load(name):
    kind = loadgrid(f"d_{name}/kind.txt", int)
    e3 = loadgrid(f"result_{name}/E0003.txt")
    e2 = loadgrid(f"result_{name}/E0002.txt")
    h3 = loadgrid(f"result_{name}/H0003.txt")
    for g, f in ((e3, "E0003"), (e2, "E0002"), (h3, "H0003")):
        if len(g) != len(kind) or len(g[0]) != len(kind[0]):
            sys.exit(f"FAIL: the size of {f} of {name} differs from kind")
    return kind, e2, e3, h3


def chan(kind, lo=0.0, hi=1.0):
    """河道セル(kind 1)のうち、列が区間の lo〜hi(割合)に入るものの真偽の表"""
    nx = len(kind[0])
    i0, i1 = int(lo * nx), int(hi * nx)
    return [[v == 1 and i0 <= i < i1 for i, v in enumerate(row)] for row in kind]


def pick(grid, sel):
    """sel が真のセルの値を、行の順(北から)・列の順に並べたリスト"""
    return [v for grow, srow in zip(grid, sel) for v, s in zip(grow, srow) if s]


def diffs(a, b, sel):
    """同じ選び方の 2 つの格子の差(a − b)のリスト"""
    return [x - y for x, y in zip(pick(a, sel), pick(b, sel))]


def main():
    fails = []

    def check(ok, msg):
        print(("  ok   " if ok else "FAIL: ") + msg)
        if not ok:
            fails.append(msg)

    names = [c[0] for c in ms.CASES]
    missing = [n for n in names if not os.path.exists(f"result_{n}/E0003.txt")]
    if missing:
        print("FAIL: no results: " + " ".join(missing))
        sys.exit(1)

    print("== 1, 2. difference in the channel water level with and without the slivers (cells 0.01 m wide; with − without)")
    for geo in ("dg", "ax"):
        kind, _, en, _ = load(f"{geo}_none")
        kt, _, et, _ = load(f"{geo}_tiny")
        if pick(kt, chan(kind)) != [1] * len(pick(kind, chan(kind))):
            sys.exit(f"FAIL: the channel cells of the two configurations of {geo} are at different positions")
        d = diffs(et, en, chan(kind))
        dmax = max(abs(v) for v in d)
        q = float(info(f"{geo}_none")["q"])
        w = float(info(f"{geo}_none")["chan_w"])
        hn = ms.hn(q / w)
        if geo == "dg":
            check(dmax <= TOL_DG,
                  f"dg: max difference in the channel cells {1000 * dmax:.1f} mm (mean {1000 * sum(d) / len(d):+.1f} mm; tolerance {1000 * TOL_DG:.0f} mm)")
        else:
            dm = diffs(et, en, chan(kind, 0.2, 0.8))
            dmm = max(abs(v) for v in dm)
            check(dmm <= TOL_AX_REL * hn,
                  f"ax: max difference over 20-80 % of the reach {1000 * dmm:.1f} mm (mean {1000 * sum(dm) / len(dm):+.1f} mm; "
                  f"tolerance = 1 % of the uniform depth {hn:.2f} m = {1000 * TOL_AX_REL * hn:.0f} mm; max over the whole reach {1000 * dmax:.1f} mm)")

    print("== 3. change of the channel water level from 2 to 3 hours (steady)")
    for name in names:
        kind, e2, e3, _ = load(name)
        dd = max(abs(v) for v in diffs(e3, e2, chan(kind)))
        check(dd <= TOL_STEADY, f"{name}: {1000 * dd:.2f} mm (tolerance {1000 * TOL_STEADY:.0f} mm)")

    print("== 4. depth in the middle of the reach (40-60 %) without the slivers vs the Manning uniform depth")
    for geo in ("dg", "ax"):
        name = f"{geo}_none"
        kind, _, _, h3 = load(name)
        q = float(info(name)["q"])
        w = float(info(name)["chan_w"])
        hn = ms.hn(q / w)
        hs = pick(h3, chan(kind, 0.4, 0.6))
        hm = sum(hs) / len(hs)
        check(abs(hm / hn - 1.0) <= TOL_HN, f"{name}: depth {hm:.3f} m, uniform depth {hn:.3f} m (ratio {hm / hn:.4f}; tolerance ±1 %)")

    if fails:
        print(f"Check_sliver: {len(fails)} failed")
        sys.exit(1)
    print("Check_sliver: all passed")


if __name__ == "__main__":
    main()
