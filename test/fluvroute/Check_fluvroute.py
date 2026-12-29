#!/usr/bin/env python3
# fluvroute 検定(developer.md §152.3・§152.8): 掃流砂を浅水流の辺の水の流量に沿って配る fluv_route = 1
#   (1) 横断方向に一様な流れ(uni0・uni1。南北の辺は側方 Neumann): 2 つの配分の河床変化が、流入口の過渡の
#       区間を除いた内部(列 UNI_I1〜UNI_I2)で TOL_UNI 以内に一致し、どちらも平衡に近い(平均 |Δz| < TOL_EQ)。
#       一様な流れでは、辺の水の流量の配分が幾何の通過幅(fluv_diagratio = p_diagratio の既定)と同じになるので、
#       配分を変えても掃流砂は変わらない(出力の 4 桁の丸めと、流入口から流れてくる過渡の差の分だけ違う)
#   (2) 急勾配で流入が横断に偏る水路(cross0・cross1): 2 時間後の谷底の地盤高の 2 セル周期の成分
#       (流下方向の 2 階差分の rms)が、fluv_route = 1 で ALT_ROUTE 未満、0 で ALT_GEOM を超える。
#       0 の振動は、8 方向の流れが斜めの鎖のセルに水を集め、掃流砂を幾何の通過幅で横の浅いセルへ送る正帰還
#       (§152.3)。この検定は性質の再現を見るもので、理論解との比較ではない
#   (3) 閉じた箱のダム破壊流(box1。fluv_route を書かず、河床勾配・二次流の向きの補正を重ねる): 土砂の体積
#       Σ(z − z0) が保存される(save_box1/state.dat の z。|Σ(z − z0)| < TOL_VOL × Σ|z − z0|)。土砂が動いたこと
#       (max |Δz| > DZ_MOVE)と、既定が 1 になったこと(開始時の画面 Screen_box1.log の行)も確かめる
#   (4) 流れに沿って水深が増える、横断方向に一様な水路(step0・step1): 段(x = X_STEP)の下にたまった砂の量が、2 つの配分で
#       TOL_STEP 以内に一致する。横に一様な流れでは、幾何の配分は流下方向に q_b × 幅の砂を運ぶので、辺の水の流量に沿う
#       配分も同じ量を運ぶはず(割る単位幅流量 q_w が、水深の変わる所でも実際の単位幅流量に等しいこと。§152.8)。
#       段より上流の等流の流砂量 q_b から決まる量(q_b T / (1 − λ))とも TOL_QB 以内で合うことを確かめる(流入口の近くは
#       流れが横に一様でなく、入る砂が等流の値より多いので、段より上流の河床が 0.1 m ほど上がり、段の下の量も少し多くなる)
#   (5) 格子に沿うまっすぐな水路(para0・para1): 流れが曲がらないので砂は横へ動かず、断面の形が保たれるはず。河床の変化から
#       断面の平均の変化を引いた残り(横への配り直し)の rms が、fluv_route = 1 で TOL_PARA 未満。0 で PARA_GEOM を超える
#       のは、幾何の配分がセルの流速の向き(水深が横に変わる所で、流量の向きより深い側へ傾く)に従うため(§152.8)で、
#       性質の再現を見る
#   (6) 急なまっすぐな水路の自由流出の端(steep1 = 単一粒径、steepm1 = 混合粒径。河床勾配の項を使う): 流れも砂も一様なので、
#       河床は端のセルまで動かないはず。4 本の水路(勾配 1/50・1/100・1/143 と、川幅 4 m の 1/100)の河床の変化の最大が
#       TOL_STEEP 未満。流出の面に河床勾配の項が入らないと、端のセルから上流へ積もる(§152.14)。川幅 4 m の水路は、流入の
#       流速がセルの幅で決まるので、流入口の下流が掘れる。そこを除いて、列 STEEP_I1 から下流を見る。
#       幾何の通過幅で配る steep0・steepm0(fluv_route = 0)では、流れが静止から加速する計算の始めに出口が下がって、その大半が
#       残るので(川幅 4 m の水路で 4 cm ほど)、TOL_STEEP0 未満とする。出口の面を通る砂の量に川幅の係数が掛からないと、狭い
#       水路の出口が土層の底まで掘れる(§152.15)
import math, sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_init import (NX_U, NY_U, NX_C, NY_C, W_CROSS, NX_B, NY_B, Z_B, NX_S, NY_S, DX_S, X_STEP, Q_S, N_S, H0_S, D50_S,
                       NX_P, NY_P, DX_P, B_P, NX_T, NY_T, para_n, width_of, z_of)

UNI_I1, UNI_I2 = 21, 55          # 一様な流れの比較の列(1 始まり。流入口の過渡と下流端を除く)
TOL_UNI, TOL_EQ = 1.0e-3, 5.0e-3
ALT_ROUTE, ALT_GEOM = 5.0e-3, 2.0e-2
ALT_I1, ALT_I2 = 4, 90           # 振動の rms をとる列
TOL_VOL, DZ_MOVE = 1.0e-10, 1.0e-3
TOL_STEP, TOL_QB = 0.02, 0.10
T_STEP = 7200.0 * 20.0           # 地形の時間 (s)(tt × morfac)
PARA_X1, PARA_X2, PARA_DX = 150.0, 450.0, 10.0     # 断面の平均をとる区間 (m) と区切り
TOL_PARA, PARA_GEOM = 1.0e-2, 3.0e-2
TOL_STEEP, TOL_STEEP0, STEEP_I1 = 2.0e-2, 1.0e-1, 51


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
auto = "(fluv_route = 1)" in open("Screen_box1.log", encoding="utf-8", errors="replace").read()
g = dmax > DZ_MOVE and abs(dsum) < TOL_VOL * dabs and auto
print("(3) box1: Σ(z − z0) = %.1e m·cell (Σ|z − z0| = %.3f, relative %.1e < %.0e), max |Δz| = %.4f m (> %.0e), default routing %s : %s"
      % (dsum, dabs, abs(dsum) / max(dabs, 1e-300), TOL_VOL, dmax, DZ_MOVE,
         "= 1" if auto else "is not 1", "PASS" if g else "FAIL"))
ok = ok and g

# ---- (4) 流れに沿って水深が増える水路の、段の下にたまった砂の量(幅 1 m あたり)
tau = N_S ** 2 * (Q_S / H0_S) ** 2 / (1.65 * D50_S * H0_S ** (1.0 / 3.0))
qb = 8.0 * (tau - 0.05) ** 1.5 * math.sqrt(1.65 * 9.8 * D50_S ** 3)      # 段より上流の等流の流砂量(MPM)
vth = qb * T_STEP / (1.0 - 0.4)
vol = {}
i0 = int(round(X_STEP / DX_S))
for r in (0, 1):
    z = load_state_z("step%d" % r, NX_S, NY_S)
    vol[r] = sum(z[j][i] - z_of("step", i + 1, j + 1) for j in range(NY_S) for i in range(i0, NX_S)) * DX_S / NY_S
g = abs(vol[1] / vol[0] - 1.0) < TOL_STEP and all(abs(vol[r] / vth - 1.0) < TOL_QB for r in (0, 1))
print("(4) step: sand below the step %.1f m2 (fluv_route = 0) / %.1f m2 (1), ratio 1/0 = %.4f (within %.2f of 1); capacity of the uniform flow %.1f m2 (ratios %.3f / %.3f, within %.2f of 1) : %s"
      % (vol[0], vol[1], vol[1] / vol[0], TOL_STEP, vth, vol[0] / vth, vol[1] / vth, TOL_QB, "PASS" if g else "FAIL"))
ok = ok and g

# ---- (5) まっすぐな水路の、横への砂の配り直し
lat = {}
rows = [j for j in range(NY_P) if abs(para_n(j + 1)) < B_P]
ni = int(round(PARA_DX / DX_P))
for r in (0, 1):
    z = load_state_z("para%d" % r, NX_P, NY_P)
    s2, n = 0.0, 0
    for a in range(int(round(PARA_X1 / DX_P)), int(round(PARA_X2 / DX_P)), ni):
        cells = [(i, j) for i in range(a, a + ni) for j in rows]
        dzc = [z[j][i] - z_of("para", i + 1, j + 1) for i, j in cells]
        mean = sum(dzc) / len(dzc)
        s2 += sum((v - mean) ** 2 for v in dzc)
        n += len(dzc)
    lat[r] = math.sqrt(s2 / n)
g = lat[1] < TOL_PARA and lat[0] > PARA_GEOM
print("(5) para: rms of the lateral redistribution in a straight channel after 1 hour = %.4f m (fluv_route = 1, < %.3f) / %.4f m (0, > %.3f): %s"
      % (lat[1], TOL_PARA, lat[0], PARA_GEOM, "PASS" if g else "FAIL"))
ok = ok and g

# ---- (6) 急なまっすぐな水路の自由流出の端
for c, tol in (("steep1", TOL_STEEP), ("steepm1", TOL_STEEP), ("steep0", TOL_STEEP0), ("steepm0", TOL_STEEP0)):
    z = load_state_z(c, NX_T, NY_T)
    top = []
    for j in range(2, NY_T, 2):
        i1 = STEEP_I1 if width_of("steep", 1, j) > 0.0 else 1
        top.append(max(abs(z[j - 1][i - 1] - z_of("steep", i, j)) for i in range(i1, NX_T + 1)))
    g = max(top) < tol
    print("(6) %s: largest bed change in the 4 uniform steep channels with a free outflow %s m (< %.2f): %s"
          % (c, " / ".join("%.4f" % v for v in top), tol, "PASS" if g else "FAIL"))
    ok = ok and g

print("=== fluvroute check %s ===" % ("PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
