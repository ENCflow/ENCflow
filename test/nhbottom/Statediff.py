#!/usr/bin/env python3
# nhbottom: 保存した 2 つの状態(state.dat。倍精度)の、水深の差の絶対値の最大 (m) を表示する(restart_check.sh の項目 8)
#   Statediff.py <保存先> <保存先>
import struct
import sys


def rec(f):
    """Fortran の書式なしの記録を 1 つ読む"""
    n = struct.unpack("<i", f.read(4))[0]
    b = f.read(n)
    f.read(4)
    return b


def depth(d):
    """state.dat の 1 つ目の配列 h(0 の続く所を省いた形。developer.md §7)を読む"""
    with open(d + "/state.dat", "rb") as f:
        n, nrun = struct.unpack("<2q", rec(f))
        runs = struct.unpack("<%dq" % (2 * nrun), rec(f))
        b = rec(f)
    val = struct.unpack("<%dd" % (len(b) // 8), b)
    h = [0.0] * n
    i = k = 0
    for skip, m in zip(runs[0::2], runs[1::2]):
        i += skip
        h[i:i + m] = val[k:k + m]
        i += m
        k += m
    return h


a, b = depth(sys.argv[1]), depth(sys.argv[2])
if len(a) != len(b) or max(a) <= 0.0:
    sys.exit("ERROR: the two states do not have the same size, or have no water")
print("%.1e" % max(abs(p - q) for p, q in zip(a, b)))
