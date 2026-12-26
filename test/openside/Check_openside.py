#!/usr/bin/env python3
"""test/openside の判定(開いた辺と格子の枠。developer.md §255。Python の標準ライブラリだけ)。

  python3 Check_openside.py [構成…]     result_<構成>/ を判定する(省くと make_openside.py の CASES の全部)

読むもの: 終わりの時刻の水深 H9998.bil・流速 u9998.bil・v9998.bil(float32、北端の行が先頭)。

判定:
  (1) 離れた辺     有効なセルが開いた辺から離れている静止した水が、動かない: どのセルでも |水深 − 1 m| ≤ TOL_S m、|流速| ≤ TOL_S m/s
  (2) 口のある池   口が東・西・北・南のどの辺に届いても、残った水の量が互いに TOL_V 倍以内で同じで、減った割合が DROP 以上
  (3) 海のある岸   岸に沿って一様な流れが、一様なまま: 水深と流速の、行の間の差が 0
  (4) 1 行の格子   区間流入で入れた水がすべて残る: 水の量が、初めの量 + 流量 × 時間 の TOL_V 倍以内
終了コード: 0 = すべて合格、1 = 不合格がある、2 = 判定する結果が読めない
"""
import array
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import make_openside as M  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TOL_S = 1.0e-6
TOL_V = 1.0e-6
DROP = 0.05
_ok = True


def judge(good, text):
    global _ok
    _ok = _ok and good
    print(("  ok   " if good else "  FAIL ") + text)


def field(name, q):
    """終わりの時刻の分布(行のリスト)。q = H・u・v"""
    nx, ny = M.size(name)
    p = os.path.join(HERE, "result_" + name, q + "9998.bil")
    a = array.array("f")
    try:
        with open(p, "rb") as f:
            a.frombytes(f.read())
    except OSError as e:
        print("ERROR: cannot read the result: %s" % e, file=sys.stderr)
        sys.exit(2)
    if sys.byteorder == "big":
        a.byteswap()
    if len(a) != nx * ny:
        print("ERROR: %s has %d values, expected %d" % (p, len(a), nx * ny), file=sys.stderr)
        sys.exit(2)
    return [a[j * nx:(j + 1) * nx] for j in range(ny)]


def still(name):
    """静止した水: 有効なセルの水深の最小・最大 (m) と、流速の成分の最大 (m/s)"""
    m = M.mask(name)
    H, U, V = (field(name, q) for q in "Huv")
    on = [(j, i) for j, r in enumerate(m) for i, v in enumerate(r) if v]
    h = [H[j][i] for j, i in on]
    return min(h), max(h), max(max(abs(U[j][i]), abs(V[j][i])) for j, i in on)


def drain(name):
    """口のある池: 残った水の量 ÷ 初めの量"""
    m, H = M.mask(name), field(name, "H")
    h = [H[j][i] for j, r in enumerate(m) for i, v in enumerate(r) if v]
    return sum(h) / len(h)


def spread(name):
    """岸に沿って一様な流れの、行の間の差の最大(水深 m、流速の 2 成分 m/s)"""
    return [max(max(c) - min(c) for c in zip(*field(name, q))) for q in "Huv"]


def line(name):
    """1 行の格子: 水の量 ÷(初めの量 + 流量 × 時間)"""
    H = field(name, "H")
    n = len(H) * len(H[0])
    return sum(map(sum, H)) * M.DX ** 2 / (M.LINE_H * n * M.DX ** 2 + M.LINE_Q * M.LINE_T)


def main():
    cases = sys.argv[1:] or M.CASES
    print("still water, valid cells away from the open side (tolerance %.0e)" % TOL_S)
    for c in [v for v in M.STILL if v in cases]:
        a, b, u = still(c)
        judge(abs(a - 1) <= TOL_S and abs(b - 1) <= TOL_S and u <= TOL_S, "%-9s depth %.6f to %.6f m, largest velocity %.1e m/s" % (c, a, b, u))
    v = [(c, drain(c)) for c in M.DRAIN if c in cases]
    if v:
        print("basin with a mouth that reaches the open side (tolerance %.0e)" % TOL_V)
        a, b = min(x for _, x in v), max(x for _, x in v)
        judge(b - a <= TOL_V and b <= 1 - DROP, "water left: " + ", ".join("%s %.7f" % x for x in v))
    for c in [v for v in M.SEA if v in cases]:
        print("coast with sea cells, uniform along the coast (no difference between the rows)")
        d = spread(c)
        judge(max(d) == 0.0, "%-9s largest difference between the rows: depth %.1e m, velocity %.1e and %.1e m/s" % ((c,) + tuple(d)))
    for k, c in enumerate(v for v in M.LINE if v in cases):
        if k == 0:
            print("grids of one row and of one column with a section inflow (tolerance %.0e)" % TOL_V)
        r = line(c)
        judge(abs(r - 1) <= TOL_V, "%-9s water in the grid over the initial water plus the inflow: %.7f" % (c, r))
    return 0 if _ok else 1


if __name__ == "__main__":
    sys.exit(main())
