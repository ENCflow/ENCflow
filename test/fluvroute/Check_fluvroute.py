#!/usr/bin/env python3
# fluvroute 検定(developer.md §152.3): 掃流砂を浅水流の辺の水の流量に沿って配る fluv_route = 1
#   (1) 横断方向に一様な流れ(uni0・uni1。南北の辺は側方 Neumann): 2 つの配分の河床変化が、流入口の過渡の
#       区間を除いた内部(列 UNI_I1〜UNI_I2)で TOL_UNI 以内に一致し、どちらも平衡に近い(平均 |Δz| < TOL_EQ)。
#       一様な流れでは、辺の水の流量の配分が幾何の通過幅(fluv_diagratio = p_diagratio の既定)と同じになるので、
#       配分を変えても掃流砂は変わらない(出力の 4 桁の丸めと、流入口から流れてくる過渡の差の分だけ違う)
#   (2) 急勾配で流入が横断に偏る水路(cross0・cross1): 2 時間後の谷底の地盤高の 2 セル周期の成分
#       (流下方向の 2 階差分の rms)が、fluv_route = 1 で ALT_ROUTE 未満、0 で ALT_GEOM を超える。
#       0 の振動は、8 方向の流れが斜めの鎖のセルに水を集め、掃流砂を幾何の通過幅で横の浅いセルへ送る正帰還
#       (§152.3)。この検定は性質の再現を見るもので、理論解との比較ではない
#   (3) 閉じた箱のダム破壊流(box1。fluv_route = 1 に河床勾配・二次流の向きの補正を重ねる): 土砂の体積
#       Σ(z − z0) が保存される(save_box1/state.dat の z。|Σ(z − z0)| < TOL_VOL × Σ|z − z0|)。土砂が動いたこと
#       (max |Δz| > DZ_MOVE)も確かめる
import sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_init import NX_U, NY_U, NX_C, NY_C, W_CROSS, NX_B, NY_B, Z_B

UNI_I1, UNI_I2 = 21, 55          # 一様な流れの比較の列(1 始まり。流入口の過渡と下流端を除く)
TOL_UNI, TOL_EQ = 1.0e-3, 5.0e-3
ALT_ROUTE, ALT_GEOM = 5.0e-3, 2.0e-2
ALT_I1, ALT_I2 = 4, 90           # 振動の rms をとる列
TOL_VOL, DZ_MOVE = 1.0e-10, 1.0e-3


def read_rec(f):
    n = struct.unpack("<i", f.read(4))[0]
    payload = f.read(n)
    n2 = struct.unpack("<i", f.read(4))[0]
    assert n == n2, "record marker mismatch"
    return payload


def read_rle_array(f, ntot):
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


def load_state_z(tag, nx, ny):
    with open("save_%s/state.dat" % tag, "rb") as f:
        read_rle_array(f, nx * ny)
        z = read_rle_array(f, nx * ny)
    return [[z[(j - 1) * nx + (i - 1)] for i in range(1, nx + 1)] for j in range(1, ny + 1)]


def load_txt(tag, name, k):
    return [[float(v) for v in line.split()] for line in open("result_%s/%s%04d.txt" % (tag, name, k))]


ok = True

# ---- (1) 横断方向に一様な流れ
dz = {}
for r in (0, 1):
    z0 = load_txt("uni%d" % r, "Z", 0)
    z2 = load_txt("uni%d" % r, "Z", 2)
    dz[r] = [[z2[j][i] - z0[j][i] for i in range(NX_U)] for j in range(NY_U)]
d = max(abs(dz[1][j][i] - dz[0][j][i]) for j in range(NY_U) for i in range(UNI_I1 - 1, UNI_I2))
m = [sum(abs(dz[r][j][i]) for j in range(NY_U) for i in range(UNI_I1 - 1, UNI_I2)) / (NY_U * (UNI_I2 - UNI_I1 + 1))
     for r in (0, 1)]
g = d < TOL_UNI and max(m) < TOL_EQ
print("(1) uni: difference of the bed change over 60 min max|Δz1 − Δz0| = %.1e m (< %.0e, columns %d to %d), mean |Δz| = %.4f / %.4f m (< %.3f) : %s"
      % (d, TOL_UNI, UNI_I1, UNI_I2, m[0], m[1], TOL_EQ, "PASS" if g else "FAIL"))
ok = ok and g

# ---- (2) 急勾配で流入が横断に偏る水路の 2 セル周期の成分
jc = (NY_C + 1) // 2
half = W_CROSS // 2
alt = {}
for r in (0, 1):
    z = load_txt("cross%d" % r, "Z", 4)
    s2 = 0.0
    n = 0
    for j in range(jc - half, jc + half + 1):
        row = z[j - 1]
        for i in range(ALT_I1, ALT_I2 - 1):
            a = row[i] - 0.5 * (row[i - 1] + row[i + 1])
            s2 += a * a
            n += 1
    alt[r] = (s2 / n) ** 0.5
g = alt[1] < ALT_ROUTE and alt[0] > ALT_GEOM
print("(2) cross: rms of the second difference of the valley floor after 2 hours = %.4f m (fluv_route = 1, < %.3f) / %.4f m (0, > %.2f): %s"
      % (alt[1], ALT_ROUTE, alt[0], ALT_GEOM, "PASS" if g else "FAIL"))
ok = ok and g

# ---- (3) 閉じた箱の土砂の体積
zb = load_state_z("box1", NX_B, NY_B)
dsum = sum(zb[j][i] - Z_B for j in range(NY_B) for i in range(NX_B))
dabs = sum(abs(zb[j][i] - Z_B) for j in range(NY_B) for i in range(NX_B))
dmax = max(abs(zb[j][i] - Z_B) for j in range(NY_B) for i in range(NX_B))
g = dmax > DZ_MOVE and abs(dsum) < TOL_VOL * dabs
print("(3) box1: Σ(z − z0) = %.1e m·cell (Σ|z − z0| = %.3f, relative %.1e < %.0e), max |Δz| = %.4f m (> %.0e) : %s"
      % (dsum, dabs, abs(dsum) / max(dabs, 1e-300), TOL_VOL, dmax, DZ_MOVE, "PASS" if g else "FAIL"))
ok = ok and g

print("=== fluvroute check %s ===" % ("PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
