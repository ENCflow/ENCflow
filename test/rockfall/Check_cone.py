#!/usr/bin/env python3
# rockfall の円錐の検定(rf_iso。developer.md §197)
#   save の state.dat から終端の z を、zcone.txt(make_init.py --cone)から初期の z0 を読み、
#     (1) 土砂体積保存: |Σ(z − z0)| < TOL_SUM
#     (2) 斜面の勾配: 頂の高さ z_top から L1 = 6 m と L2 = 14 m 下の等高線の半径 r1, r2 を、頂のセルの
#         中心からの半直線(軸方向 4 本・対角方向 4 本)に沿う双一次補間で求め、勾配 s = (L2 − L1)/(r2 − r1)
#         とする。軸方向の平均 s_ax と対角方向の平均 s_dg を、限界の勾配 S_C = H_c/r_c(隣接版 r_c = 0 では
#         H_c/Δx)と比べる:
#         iso=1・2: |s_ax/S_C − 1| <= TOL_S かつ |s_dg/S_C − 1| <= TOL_S(向きによらない。2 は円板。§197.11)
#         iso=0: |s_dg/(S_C/√2) − 1| <= TOL_S(正方形の窓・隣接セルの段差は、対角方向に下る斜面の自由面の
#                高さを √2 倍に測るので、対角方向は S_C/√2 で止まる)かつ s_ax/s_dg >= RATIO_MIN
#                (向きによる偏り。平面の斜面なら √2。円錐では、対角方向で崩れ始めたセルが軸方向のエッジでも
#                崩れるので s_ax は S_C を少し下回る)
#   使い方: Check_cone.py <savedir> hc=<H_c m> rc=<r_c m(0 = 隣接版)> iso=<0|1|2>
#   Fig.py が load_z・slope を読み込んで同じ値を描く
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import struct
from make_init import CONE_N, CONE_DX

TOL_SUM = 1.0e-8                 # 体積保存(81 × 81 セル・5000 更新の丸めの累積)
TOL_S = 0.03                     # 勾配の相対誤差(終端の緩和の残りと等高線の補間)
RATIO_MIN = 1.25                 # rf_iso = 0 の向きによる偏りの下限(平面なら √2 = 1.41)
L1, L2 = 6.0, 14.0               # 勾配を測る、頂からの深さ (m)
N = CONE_N
C = (N - 1) / 2.0                # 頂のセルの中心(0 起点)


def read_rec(f):
    n = struct.unpack("<i", f.read(4))[0]
    payload = f.read(n)
    n2 = struct.unpack("<i", f.read(4))[0]
    assert n == n2, "record marker mismatch"
    return payload


def read_rle_array(f, ntot):
    """m_restart の restart_write_cell の形(Check_rockfall.py と同じ読み方)"""
    n, nrun = struct.unpack("<2q", read_rec(f))
    assert n == ntot, "unexpected array size %d != %d" % (n, ntot)
    runs = struct.unpack("<%dq" % (2 * nrun), read_rec(f))
    packed_raw = read_rec(f)
    packed = struct.unpack("<%dd" % (len(packed_raw) // 8), packed_raw)
    out = [0.0] * n
    i = k = 0
    for r in range(nrun):
        i += runs[2 * r]
        lit = runs[2 * r + 1]
        out[i:i + lit] = packed[k:k + lit]
        i += lit
        k += lit
    return out


def load_z(savedir):
    """save の state.dat の終端の z を z[j][i](0 起点)で返す"""
    with open(os.path.join(savedir, "state.dat"), "rb") as f:
        read_rle_array(f, N * N)
        zf = read_rle_array(f, N * N)
    return [[zf[j * N + i] for i in range(N)] for j in range(N)]


def zat(z, x, y):
    """セル番号の座標 (x, y)(0 起点のセル中心)での双一次補間"""
    i0 = min(max(int(math.floor(x)), 0), N - 2)
    j0 = min(max(int(math.floor(y)), 0), N - 2)
    fx, fy = x - i0, y - j0
    return (z[j0][i0] * (1 - fx) * (1 - fy) + z[j0][i0 + 1] * fx * (1 - fy)
            + z[j0 + 1][i0] * (1 - fx) * fy + z[j0 + 1][i0 + 1] * fx * fy)


def radius(z, ang, lev):
    """角度 ang (deg) の半直線で、z が lev を下回る最初の半径 (m)(区間内は線形補間)"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    dr = 0.01
    zp = zat(z, C, C)
    r = 0.0
    while r < C - 1.0:
        r2 = r + dr
        zq = zat(z, C + r2 * ca / CONE_DX, C + r2 * sa / CONE_DX)
        if zq < lev:
            return r + dr * (zp - lev) / (zp - zq)
        r, zp = r2, zq
    return float("nan")


def slope(z, ang):
    """角度 ang (deg) の半直線の、頂から L1〜L2 下の斜面の勾配"""
    top = max(max(r) for r in z)
    return (L2 - L1) / (radius(z, ang, top - L2) - radius(z, ang, top - L1))


def main():
    hc, rc, iso = 0.0, 0.0, -1
    for a in sys.argv[2:]:
        if a.startswith("hc="):
            hc = float(a[3:])
        elif a.startswith("rc="):
            rc = float(a[3:])
        elif a.startswith("iso="):
            iso = int(a[4:])
    if len(sys.argv) < 2 or hc <= 0.0 or iso not in (0, 1, 2):
        sys.exit("usage: Check_cone.py <savedir> hc=<H_c m> rc=<r_c m> iso=<0|1|2>")
    sc = hc / (rc if rc > 0.0 else CONE_DX)

    z = load_z(sys.argv[1])
    z0 = [[float(v) for v in line.split()] for line in open("zcone.txt")]   # 計算が読んだ初期値(印字桁 1e-6 m)
    sum_dz = sum(z[j][i] - z0[j][i] for j in range(N) for i in range(N))
    ok1 = abs(sum_dz) < TOL_SUM

    top = max(max(r) for r in z)
    s_ax = sum(slope(z, a) for a in (0, 90, 180, 270)) / 4.0
    s_dg = sum(slope(z, a) for a in (45, 135, 225, 315)) / 4.0
    s_22 = sum(slope(z, a) for a in (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5)) / 8.0
    if iso >= 1:
        ok2 = abs(s_ax / sc - 1.0) <= TOL_S and abs(s_dg / sc - 1.0) <= TOL_S
    else:
        ok2 = abs(s_dg / (sc / math.sqrt(2.0)) - 1.0) <= TOL_S and s_ax / s_dg >= RATIO_MIN

    kind = "window r_c = %g m" % rc if rc > 0.0 else "neighbour version"
    print("(1) volume conservation : sum(z - z0) = %.3e m*cell (tol %.0e) : %s" % (sum_dz, TOL_SUM, "PASS" if ok1 else "FAIL"))
    print("    slope gradient (%g-%g m below the top %.2f m): axis %.3f, 22.5° %.3f, diagonal %.3f, axis/diagonal %.3f"
          % (L1, L2, top, s_ax, s_22, s_dg, s_ax / s_dg))
    if iso >= 1:
        print("(2) direction-independent (rf_iso = %d, %s): |axis/S_C - 1| = %.3f, |diagonal/S_C - 1| = %.3f <= %.2f (S_C = H_c/%g m = %.3f): %s"
              % (iso, kind, abs(s_ax / sc - 1.0), abs(s_dg / sc - 1.0), TOL_S, rc if rc > 0.0 else CONE_DX, sc,
                 "PASS" if ok2 else "FAIL"))
    else:
        print("(2) square window, step to the neighbour cells (rf_iso = 0, %s): |diagonal/(S_C/√2) - 1| = %.3f <= %.2f, axis/diagonal %.3f >= %.2f"
              " (S_C/√2 = %.3f): %s"
              % (kind, abs(s_dg / (sc / math.sqrt(2.0)) - 1.0), TOL_S, s_ax / s_dg, RATIO_MIN, sc / math.sqrt(2.0),
                 "PASS" if ok2 else "FAIL"))
    ok = ok1 and ok2
    print("== rockfall cone check: %s ==" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
