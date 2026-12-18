#!/usr/bin/env python3
# debris 構成 7・11(param_eq.txt・param_eq30.txt)の検定: 斜面等流の平衡濃度(高橋型 f_dbed = 1。
#   developer.md §28.15・§176.1)
#   使い方: Check_debris_eq.py [savedir [phi]]   (既定 save_eq と 35。構成 11 は save_eq30 30)
#   savedir/state.dat(ゼロ抑制 RLE。h, z, hrs, hg, sd, hs の倍精度)を読み、水路 k(列 2k)の
#   流入点と出口から離れた区間 J1〜J2 で、混合体濃度 C = hs/(h + hs) を、最終の z から求めた
#   最急降下勾配(8 近傍への下り勾配の最大。開いた南辺の外の近傍は、コードの slope8 と同じく
#   辺の法線方向に内側 2 セルから線形外挿した標高 2 z(i, NY) − z(i, NY − 1) で補う)の高橋型の平衡濃度
#     tanθ ≥ tanφ : C∞ = 0.9 C*(上限)
#     tanθ > 0.03 : C∞d = min(tanθ / (s (tanφ − tanθ)), 0.9 C*)(石礫型)。6.7 C∞d² < C∞d の所は
#                   C∞ = 6.7 C∞d²(未成熟。高橋・中川・山敷 1991 の規則で、境の勾配は s tanφ/(6.7 + s)。
#                   φ = 35° で 0.138、30° で 0.114)、それ以外は C∞ = C∞d
#     tanθ ≤ 0.03 : C∞ = 0(掃流域)
#   と比べる(C∞ > 0 は |C/C∞ − 1| ≤ 1e-9、C∞ = 0 は C ≤ 1e-12)。各水路の勾配が狙いの領域に
#   入っていることも確かめる。出口側(J2 + 1 〜 NY。開いた境界の行を含む)は、出口の近くで
#   河床の局所勾配がわずかに変わり、上流から運ばれる濃度との間に緩和の遅れが残るので
#   |C/C∞ − 1| ≤ 1e-3 とし、出口の行の河床変化が区間 J1〜J2 の平均の河床変化(初期の清水が
#   C∞ まで土砂を取り込む一様な低下)と 1 mm 以内でそろうこと(開いた境界の行に人工的な堆積が
#   ないこと。§28.15)も確かめる。
#   構成 11 は φ = 30° で、0.13・0.12 の水路が境(0.114)の上の石礫型、0.10 の水路が未成熟になる
#   (境を 0.138 に固定すると 0.13・0.12 の水路は未成熟の式になり、C∞ が 1.18・1.07 倍で不合格)。
#   水路・係数は make_eq.py・param_eq.txt・param_eq30.txt と対で保守する
import math
import struct
import sys

TAN = [0.60, 0.25, 0.15, 0.10, 0.05, 0.02]
REGIME = ["cap", "stony", "stony", "immature", "immature", "bedload"]
TAN30 = [0.60, 0.20, 0.13, 0.12, 0.10, 0.02]
REGIME30 = ["cap", "stony", "stony", "stony", "immature", "bedload"]
SETS = {"35": (TAN, REGIME), "30": (TAN30, REGIME30)}
NX, NY, Z0 = 2 * len(TAN) + 1, 300, 200.0
SGRAV, TANPHI, CSTAR = 1.65, math.tan(math.radians(35.0)), 0.6
J1, J2 = 100, 220
TOL_C, TOL_ZERO = 1.0e-9, 1.0e-12
TOL_OUT, TOL_DZ = 1.0e-3, 1.0e-3


def cinf(t, tanphi=TANPHI):
    """f_dbed = 1 の平衡濃度と領域(未成熟の 6.7 C∞d² は石礫型の C∞d より小さい所だけ)。"""
    if t <= 0.03:
        return 0.0, "bedload"
    if t >= tanphi:
        return 0.9 * CSTAR, "cap"
    cd = min(t / (SGRAV * (tanphi - t)), 0.9 * CSTAR)
    if 6.7 * cd < 1.0:
        return 6.7 * cd * cd, "immature"
    return cd, ("stony" if cd < 0.9 * CSTAR else "cap")


def read_rec(f):
    n = struct.unpack("<i", f.read(4))[0]
    payload = f.read(n)
    assert struct.unpack("<i", f.read(4))[0] == n, "record marker mismatch"
    return payload


def read_rle(f, ntot):
    n, nrun = struct.unpack("<2q", read_rec(f))
    assert n == ntot, "unexpected array size %d != %d" % (n, ntot)
    runs = struct.unpack("<%dq" % (2 * nrun), read_rec(f))
    raw = read_rec(f)
    packed = struct.unpack("<%dd" % (len(raw) // 8), raw)
    out = [0.0] * n
    i = k = 0
    for r in range(nrun):
        i += runs[2 * r]
        lit = runs[2 * r + 1]
        out[i:i + lit] = packed[k:k + lit]
        i += lit
        k += lit
    return out


def main(savedir="save_eq", phi="35"):
    tan_k, regime_k = SETS[phi]
    tanphi = math.tan(math.radians(float(phi)))
    with open(savedir + "/state.dat", "rb") as f:
        h, z, hrs, hg, sd, hs = [read_rle(f, NX * NY) for _ in range(6)]
    at = lambda a, i, j: a[(j - 1) * NX + i - 1]

    def zat(i, j):   # 開いた南辺の外(j = NY + 1)は法線方向の線形外挿(コードの slope8 と同じ)
        return 2.0 * at(z, i, NY) - at(z, i, NY - 1) if j == NY + 1 else at(z, i, j)

    def slope8(i, j):
        best = 0.0
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                if (di or dj) and 1 <= i + di <= NX and 1 <= j + dj <= NY + 1:
                    best = max(best, (at(z, i, j) - zat(i + di, j + dj)) / math.hypot(di, dj))
        return best

    nfail = 0

    def check(ok, msg):
        nonlocal nfail
        print(("  ok   " if ok else "  FAIL ") + msg)
        if not ok:
            nfail += 1

    print("== debris eq: equilibrium concentration of uniform flow on six slopes (Takahashi type, phi = %s deg, %d-%d m)" % (phi, J1, J2))
    for k, t in enumerate(tan_k, 1):
        i = 2 * k
        worst, regimes, tans = 0.0, set(), []
        for j in range(J1, J2 + 1):
            c = at(hs, i, j) / (at(h, i, j) + at(hs, i, j))
            tl = slope8(i, j)
            ce, reg = cinf(tl, tanphi)
            regimes.add(reg)
            tans.append(tl)
            worst = max(worst, abs(c / ce - 1.0) if ce > 0.0 else abs(c))
        ce0 = cinf(t, tanphi)[0]
        ok_reg = regimes == {regime_k[k - 1]}
        tol = TOL_C if ce0 > 0.0 else TOL_ZERO
        what = "|C/Cinf - 1|" if ce0 > 0.0 else "C"
        check(ok_reg and worst <= tol,
              f"channel {k} tan(theta) = {t:.2f} ({regime_k[k - 1]}, Cinf = {ce0:.6f}): max {what} = {worst:.1e} "
              f"(limit {tol:.0e}; local slope {min(tans):.9f}-{max(tans):.9f}, regime {'/'.join(sorted(regimes))})")
    print("== outlet reach %d-%d m (the outlet row is on the open south edge; developer.md §28.15)" % (J2 + 1, NY))
    for k, t in enumerate(tan_k, 1):
        i = 2 * k
        ce0 = cinf(t, tanphi)[0]
        worst = 0.0
        for j in range(J2 + 1, NY + 1):
            c = at(hs, i, j) / (at(h, i, j) + at(hs, i, j))
            ce = cinf(slope8(i, j), tanphi)[0]
            worst = max(worst, abs(c / ce - 1.0) if ce > 0.0 else abs(c))
        dz = lambda j: at(z, i, j) - (Z0 - t * (j - 0.5))
        dzm = sum(dz(j) for j in range(J1, J2 + 1)) / (J2 - J1 + 1)
        tol = TOL_OUT if ce0 > 0.0 else TOL_ZERO
        what = "|C/Cinf - 1|" if ce0 > 0.0 else "C"
        check(worst <= tol and abs(dz(NY) - dzm) <= TOL_DZ,
              f"channel {k}: max {what} = {worst:.1e} (limit {tol:.0e}); outlet-row bed change {dz(NY):+.6f} m "
              f"vs {dzm:+.6f} m in {J1}-{J2} m (difference {dz(NY) - dzm:+.1e}, limit {TOL_DZ:.0e} m)")

    print(f"=== debris eq check {'PASS' if nfail == 0 else f'FAIL ({nfail})'} ===")
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
