#!/usr/bin/env python3
# rockfall の曲がった断面の台地の検定(rf_iso。developer.md §197.11)
#   save の state.dat から終端の z を、zshoulder.txt(make_init.py --shoulder)から初期の z0 を読み、
#     (1) 土砂体積保存: |Σ(z − z0)| < TOL_SUM
#     (2) 上の段の等高線の半径: 等高線 LEVELS(凸の肩の上。初期の半径は向きによらず一致する)の、台地の中心から
#         の半径 r(θ) を、軸方向(θ = 0°。4 本)・22.5°(8 本)・対角方向(45°。4 本)の半直線に沿う双一次補間で
#         求めて平均する(Check_cone.py の radius と同じ)。
#         iso=2: 各等高線で max(|r(22.5°) − r(0°)|, |r(45°) − r(0°)|) <= TOL_R(向きによらない)
#         iso=1: 各等高線で r(0°) − r(45°) >= DIFF_MIN(r_c より遠いセルの落差の換算が凸の肩で大きく出て、
#                窓の隅まで届く対角方向で崩れすぎる。都合の悪い結果を判定に残す)
#   使い方: Check_shoulder.py <savedir> iso=<1|2>
#   Fig.py が load_z・radii を読み込んで同じ値を描く
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_init import CONE_N
from Check_cone import load_z, radius

TOL_SUM = 1.0e-8                 # 体積保存(81 × 81 セル・2000 更新の丸めの累積)
LEVELS = (19.5, 19.0, 18.0)      # 判定する等高線 (m)(凸の肩の上。初期の半径 12.8・14.0・15.6 m)
TOL_R = 0.25                     # rf_iso = 2 の向きによる半径の差の上限 (m)(等高線の補間の幅を含む)
DIFF_MIN = 0.5                   # rf_iso = 1 の軸方向と対角方向の半径の差の下限 (m)
DIRS = {0.0: (0.0, 90.0, 180.0, 270.0),
        22.5: (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5),
        45.0: (45.0, 135.0, 225.0, 315.0)}


def radii(z, lev):
    """等高線 lev (m) の半径を、軸方向・22.5°・対角方向の半直線の平均で返す"""
    return {k: sum(radius(z, a, lev) for a in v) / len(v) for k, v in DIRS.items()}


def main():
    iso = -1
    for a in sys.argv[2:]:
        if a.startswith("iso="):
            iso = int(a[4:])
    if len(sys.argv) < 2 or iso not in (1, 2):
        sys.exit("usage: Check_shoulder.py <savedir> iso=<1|2>")

    z = load_z(sys.argv[1])
    z0 = [[float(v) for v in line.split()] for line in open("zshoulder.txt")]   # 計算が読んだ初期値
    sum_dz = sum(z[j][i] - z0[j][i] for j in range(CONE_N) for i in range(CONE_N))
    ok1 = abs(sum_dz) < TOL_SUM
    print("(1) volume conservation : sum(z - z0) = %.3e m*cell (tol %.0e) : %s" % (sum_dz, TOL_SUM, "PASS" if ok1 else "FAIL"))

    ok2 = True
    for lev in LEVELS:
        r = radii(z, lev)
        r0 = radii(z0, lev)
        if iso == 2:
            d = max(abs(r[22.5] - r[0.0]), abs(r[45.0] - r[0.0]))
            ok = d <= TOL_R
            verdict = "max |r(θ) - r(0°)| = %.2f m <= %.2f" % (d, TOL_R)
        else:
            d = r[0.0] - r[45.0]
            ok = d >= DIFF_MIN
            verdict = "r(0°) - r(45°) = %.2f m >= %.2f" % (d, DIFF_MIN)
        ok2 = ok2 and ok
        print("    z = %4.1f m: radius axis %.2f, 22.5° %.2f, diagonal %.2f m (initial %.2f, %.2f, %.2f): %s : %s"
              % (lev, r[0.0], r[22.5], r[45.0], r0[0.0], r0[22.5], r0[45.0], verdict, "PASS" if ok else "FAIL"))
    if iso == 2:
        print("(2) the radius of the contours of the upper tier does not depend on the direction (rf_iso = 2, disc): %s" % ("PASS" if ok2 else "FAIL"))
    else:
        print("(2) the contours of the upper tier lie inside along the diagonals compared with the axes (rf_iso = 1, conversion of cells beyond r_c): %s"
              % ("PASS" if ok2 else "FAIL"))
    ok = ok1 and ok2
    print("== rockfall curved-shoulder plateau check: %s ==" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
