#!/usr/bin/env python3
# diffusion ベンチマークの判定(Python の標準ライブラリだけ)
#   プローブ CSV の u(t) を、定数 ν の拡散方程式 ∂u/∂t = ν ∂²u/∂y² の
#   ガウス形ジェットの解析解
#     u(r, t) = U0 σ/√(σ² + 2νt) exp(−r²/(2(σ² + 2νt)))    (r = |y − yc|)
#   と比較する。仮想壁面のある構成では、壁で反射する解析解、静水の区画の流速と比較する。
#   使い方: Check_analytic.py <probesdir> <dy> [tol]
#             dy  : セル幅 (m)。プローブの行番号 iy(北から数える)から r = |yc − (iy − 0.5) dy| を作る
#             tol : 最大絶対誤差の許容値 (m/s)。既定 TOL
#           Check_analytic.py wall <probesdir> <dy> [tol]    壁で反射する解析解(param_wall.txt)
#           Check_analytic.py still <resultdir>              陸の静水が動かない(param_still.txt)
#   終了コード: 0 = PASS、1 = FAIL
import array, glob, math, os, sys

U0, SIGMA2, NU, YC = 0.05, 100.0, 4.0, 50.5   # param*.txt / jet_gaussian と対で保守する
TOL = 5.0e-4                                  # 許容の既定 (m/s)。U0 の 1%


def uana(r, t):
    """壁のないジェットの解析解。r はジェットの中心からの距離。"""
    s2 = SIGMA2 + 2.0 * NU * t
    return U0 * math.sqrt(SIGMA2 / s2) * math.exp(-r * r / (2.0 * s2))


def uwall(s, t, d):
    """s = d の壁で反射する解析解。s は中心から北へ測った距離で、壁の、点 s のある側(s < d か s > d)の解を返す。

    初期のガウス形のうち、その側にある部分だけが、分散 2νt の核で広がる。壁の勾配を 0 にする解は、壁の鏡像
    2d − s での値を足したもの。
    """
    side = 1.0 if s < d else -1.0
    if t <= 0.0:
        return uana(s, 0.0)
    s2 = SIGMA2 + 2.0 * NU * t
    tau = math.sqrt(SIGMA2 * 2.0 * NU * t / s2)
    u = 0.0
    for q in (s, 2.0 * d - s):
        u += uana(q, t) * 0.5 * (1.0 + side * math.erf((d - q * SIGMA2 / s2) / (math.sqrt(2.0) * tau)))
    return u


def read_probes(probesdir):
    """[(ファイル名, iy, [(t (s), u (m/s))])]"""
    out = []
    for fn in sorted(glob.glob(probesdir + "/probe*.csv")):
        iy = None
        rows = []
        for line in open(fn):
            if line.startswith("#"):
                if line.startswith("# iy"):
                    iy = int(line.split(",")[1])
                continue
            c = line.split(",")
            if len(c) < 5:
                continue
            rows.append((float(c[1]) * 60.0, float(c[4])))   # t(min) -> s, u(m/s)
        out.append((fn, iy, rows))
    return out


def check_probes(probesdir, dy, tol, wall=None):
    probes = read_probes(probesdir)
    if not probes:
        print("FAIL: no probe csv in " + probesdir)
        return 1
    fails = 0
    maxerr_all = 0.0
    for fn, iy, rows in probes:
        s = YC - (iy - 0.5) * dy                  # 中心から北へ測った距離
        maxerr = max(abs(u - (uana(s, t) if wall is None else uwall(s, t, wall))) for t, u in rows)
        ok = maxerr < tol
        if not ok:
            fails += 1
        maxerr_all = max(maxerr_all, maxerr)
        print("%s  r=%6.2f m  max|u_num - u_ana| = %.3e m/s  %s"
              % (fn, abs(s) if wall is None else s, maxerr, "PASS" if ok else "FAIL"))
    print("== diffusion %s (dy=%g m): max error %.3e m/s = %.2f%% of U0 (tol %.1e) : %s =="
          % ("benchmark" if wall is None else "beside a wall", dy, maxerr_all, 100.0 * maxerr_all / U0, tol,
             "PASS" if fails == 0 else "FAIL"))
    return 0 if fails == 0 else 1


def check_still(resultdir):
    import make_walls as W
    n = W.NX_STILL * W.NY_STILL
    kinds = [W.kind(i, j) for j in range(1, W.NY_STILL + 1) for i in range(1, W.NX_STILL + 1)]
    speed = {"land": 0.0, "moving": 0.0}
    level = 0.0
    files = sorted(f for f in glob.glob(resultdir + "/u[0-9]*.bil") if not f.endswith("u0000.bil"))
    if not files:
        print("FAIL: no velocity output in " + resultdir)
        return 1
    for fu in files:
        num = os.path.basename(fu)[1:]
        u, v, h = (array.array("f") for _ in range(3))
        for a, name in ((u, "u"), (v, "v"), (h, "H")):
            with open(os.path.join(resultdir, name + num), "rb") as f:
                a.frombytes(f.read())
            if len(a) != n:
                print("FAIL: %s has %d values (expected %d)" % (name + num, len(a), n))
                return 1
        for k in range(n):
            z = "land" if kinds[k] == "land" else "moving"
            speed[z] = max(speed[z], math.hypot(u[k], v[k]))
            if z == "land":
                level = max(level, abs(h[k] - W.E_STILL))
    ok = speed["land"] == 0.0 and level == 0.0 and speed["moving"] > 0.1
    print("== diffusion across walls: still land speed %.3e m/s, depth change %.3e m (both must be exactly 0); "
          "beyond the walls up to %.3f m/s (must exceed 0.1) : %s =="
          % (speed["land"], level, speed["moving"], "PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(a):
    if a[0] == "still":
        return check_still(a[1])
    wall = None
    if a[0] == "wall":
        import make_walls as W
        a = a[1:]
        wall = YC - W.J_WALL * float(a[1])
    tol = float(a[2]) if len(a) > 2 else TOL
    return check_probes(a[0], float(a[1]), tol, wall)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
