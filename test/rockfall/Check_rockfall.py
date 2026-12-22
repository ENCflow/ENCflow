#!/usr/bin/env python3
# rockfall 検定(developer.md §48.7)
#   save/state.dat から z, sd を、result/Ht9998.txt から崖錐の厚さを読み、
#     (1) 土砂体積保存: |Σ(z − z0)| < TOL_SUM
#     (2) 終端の最大高さ差(軸 4 方向・対角 4 方向。対角の段差は √2 で割る)<= H_c + TOL_H(崩落で
#         自由面が限界以下)
#     (3) 崖錐の収支: 全セルで ht >= (z − z0)^+ − TOL_HT(正味の堆積は崖錐)、Σht > 0
#     (4) 共動更新恒等: max|(sd − sd0) − (z − z0)| < TOL_SD
#   使い方: Check_rockfall.py <savedir> [<resdir>] [rc=<窓の半径 m>] [sea=<Screen ログ>] [face=1]
#                             [uc=<Screen ログ>] [hc=<H_c m>] [bed=<基準の savedir>] [iso=0|1]
#     (2) は既定で rf_iso = 2(既定。developer.md §197.11・§197.12)の測り方で測る: 隣接版はエッジの
#     段差をエッジの長さの比(対角 √2)で割り、窓版は半径 rc の円板の中のセル(d_m <= rc)への落差と、
#     半径 rc の円の上の 8·max(4, n) 点(n = ⌈rc⌉。点の高さは周りの 4 セルの双一次補間。域外のセルを
#     使う点は除く。m_geomorph_rockfall の circle_points・window_iso と同じ)への落差の最大。iso=1 は
#     窓版を窓(半幅 ⌈rc⌉ セル)のセル m への落差に min(1, rc/d_m) を掛けた最大で測る(隣接版は 2 と
#     同じ)。iso=0 は以前の版の既定の測り方(rf_iso = 0。隣接セルの段差、半幅 nint(rc) セルの
#     正方形の窓の最低点との落差)で測る
#     bed=<savedir>(基岩版 rf_bedrock = 1。sd0 = 0)は (4) を (4') max|sd − ht| < TOL_HT(落下物
#     だけが sd = 崖錐)に置き換え、(8) z が基準(sd0 = 20 m の param.txt の save)と一致(既定の
#     ビルド OPT = strict では 0、-Ofast のビルド OPT = fast では式形の違いによる縮約で最終桁 3e-15 が
#     出るので TOL_Z = 1e-12 を許す)、を加える
#     sea を与えると海セル版: (1) は「陸の体積減少 = 台帳 vsea(海へ排出)」、
#     (5) 海セルの z は不変、を検定する(zinit_sea.txt / sw_sea.txt を使う)
#     rc を与えると (2) は「安息角より急なエッジを持つセルの、窓で測った自由面の高さ <= H_c + TOL_H」
#     (窓版 rf_rc の規則)に置き換える
#     face=1(rc と併用)は支え方式(rf_fface): (2) の対象を「上に H_c × エッジの長さの比(iso=0 では
#     H_c)より高い段がないセル」
#     (始まりうる柱)に限り、(6) 岩盤の面が残る(ht = 0 の供給側で安息角より急な段差がある)
#     を加える
#     uc=<Screen ログ>(face・rc と併用。hc で H_c を与える)は張り出し版(rf_uc): (1) は「Σ(z − z0) =
#     −乾式侵食の系外排出 × 1/(1 − λ)(台帳)」に、(7) 張り出しで始まった柱の台帳 > 0 かつ
#     台地面(z >= ZTOP − 0.5)のセル数が初期より減る(縁の柱が落ちた)、を加える
import sys, struct, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_init import NX, NY, ZTOP

HC, SD0 = 4.0, 20.0
POROI = 1.0 / (1.0 - 0.4)      # 1/(1 − λ)(fluv_porosity = 0.4)
TOL_SUM, TOL_H, TOL_HT, TOL_SD = 1.0e-9, 1.0e-3, 2.0e-4, 1.0e-10   # 高さ差は relax の幾何収束の残差(1e-4 程度)を許す。ht は印字桁 1e-4 m の出力から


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


RES = "result"
RC = 0.0
MODE = 2                       # rf_iso(既定 2)
SEA = ""
FACE = False
UC = ""
BED = ""
for a in sys.argv[2:]:
    if a.startswith("rc="):
        RC = float(a[3:])
    elif a in ("iso=0", "iso=1", "iso=2"):
        MODE = int(a[4:])
    elif a.startswith("sea="):
        SEA = a[4:]
    elif a == "face=1":
        FACE = True
    elif a.startswith("uc="):
        UC = a[3:]
    elif a.startswith("hc="):
        HC = float(a[3:])
    elif a.startswith("bed="):
        BED = a[4:]
    else:
        RES = a
import math
ISO = MODE >= 1                # 向きによらない測り方(隣接版のエッジの長さの比・支え方式の頂の判定は 1 と 2 で同じ)
DISC = MODE == 2               # 窓版を半径 rc の円板で測る
TANPHI = math.tan(math.radians(35.0))
# 窓の半幅(セル。Δx = 1 m): 向きによらない窓は切り上げ、rf_iso = 0 の窓は四捨五入(m_geomorph_rockfall の
# init と同じ。Fortran の nint に合わせて 0.5 は切り上げる)
NW = (max(1, math.ceil(RC - 1.0e-6)) if ISO else max(1, int(math.floor(RC + 0.5)))) if RC > 0 else 0


def circle_points(rc, n):
    # 円の上の読み点のずれ(セル。Δx = Δy = 1 m)。m_geomorph_rockfall の circle_points と同じ: N = 8·max(4, n) 点を
    # 四分円ごとに対称に置き、整数に 1e-5 以内のずれは整数に丸める
    npt = 8 * max(4, n)
    nq = npt // 4
    pts = []
    for k in range(npt):
        q, m = divmod(k, nq)
        if 2 * m == nq:
            cs = sn = math.sqrt(0.5)
        elif 2 * m < nq:
            cs, sn = math.cos(2.0 * math.pi * m / npt), math.sin(2.0 * math.pi * m / npt)
        else:
            cs, sn = math.sin(2.0 * math.pi * (nq - m) / npt), math.cos(2.0 * math.pi * (nq - m) / npt)
        ox, oy = {1: (-sn, cs), 2: (-cs, -sn), 3: (sn, -cs)}.get(q, (cs, sn))
        ox, oy = rc * ox, rc * oy
        if abs(ox - round(ox)) < 1.0e-5:
            ox = float(round(ox))
        if abs(oy - round(oy)) < 1.0e-5:
            oy = float(round(oy))
        i0, j0 = math.floor(ox), math.floor(oy)
        pts.append((i0, ox - i0, j0, oy - j0))     # 左(上)の列(行)のずれと右(下)の列(行)の重み
    return pts


CPTS = circle_points(RC, NW) if (DISC and RC > 0) else []
# 円板の中のセルのずれ(d <= rc(1 + 1e-6)。中心を除く)
DCELLS = [(di, dj) for dj in range(-NW, NW + 1) for di in range(-NW, NW + 1)
          if (di or dj) and di * di + dj * dj <= (RC * (1.0 + 1.0e-6)) ** 2] if (DISC and RC > 0) else []
z0 = [[float(v) for v in line.split()] for line in open("zinit_sea.txt" if SEA else "zinit.txt")]
sw = [[int(v) for v in line.split()] for line in open("sw_sea.txt")] if SEA else [[0] * NX for _ in range(NY)]
with open(sys.argv[1] + "/state.dat", "rb") as f:
    ntot = NX * NY
    read_rle_array(f, ntot)
    zf = read_rle_array(f, ntot)
    read_rle_array(f, ntot)
    read_rle_array(f, ntot)
    sd = read_rle_array(f, ntot)
z = [[zf[(j - 1) * NX + (i - 1)] for i in range(1, NX + 1)] for j in range(1, NY + 1)]
ht = [[float(v) for v in line.split()] for line in open(RES + "/Ht9998.txt")]
dz = [[z[j][i] - z0[j][i] for i in range(NX)] for j in range(NY)]
sum_dz = sum(sum(r) for r in dz)
import re
vsea = 0.0
if SEA:
    # 台帳はランク局所(MPI では各ランクが 1 行ずつ出す)ので、全行の和を取る
    vsea = sum(float(v) for v in re.findall(r"exported to sea cells =\s*([0-9.Ee+-]+)", open(SEA, errors="ignore").read()))
    land_loss = -sum(dz[j][i] for j in range(NY) for i in range(NX) if sw[j][i] == 0)
    sea_change = max(abs(dz[j][i]) for j in range(NY) for i in range(NX) if sw[j][i] == 1)
hmax = 0.0
if RC == 0:
    # 隣接版: エッジの段差(iso はエッジの長さの比で割る = 限界 H_c × 長さの比と比べる)
    for j in range(NY):
        for i in range(NX):
            for di, dj in ((1, 0), (0, 1), (1, 1), (-1, 1)):
                ii, jj = i + di, j + dj
                if 0 <= ii < NX and 0 <= jj < NY:
                    hmax = max(hmax, abs(z[jj][ii] - z[j][i]) / (math.hypot(di, dj) if ISO else 1.0))
else:
    for j in range(NY):
        for i in range(NX):
            steep = False
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
                ii, jj = i + di, j + dj
                if 0 <= ii < NX and 0 <= jj < NY:
                    d = math.hypot(di, dj)
                    if z[j][i] - z[jj][ii] > TANPHI * d:
                        steep = True
            if not steep:
                continue
            if FACE:
                # 支え方式: 上に H_c(iso はエッジの長さの比を掛ける)より高い段がある(埋もれた棚の)セルは
                # 始まらないので対象外
                top = True
                for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
                    ii, jj = i + di, j + dj
                    if 0 <= ii < NX and 0 <= jj < NY:
                        if z[jj][ii] - z[j][i] > HC * (math.hypot(di, dj) if ISO else 1.0):
                            top = False
                if not top:
                    continue
            if DISC:
                # 円板: 円板の中のセルへの落差と、円の上の点(双一次補間。域外のセルを使う点は除く)への落差の最大
                hw = 0.0
                for di, dj in DCELLS:
                    ii, jj = i + di, j + dj
                    if 0 <= ii < NX and 0 <= jj < NY:
                        hw = max(hw, z[j][i] - z[jj][ii])
                for di0, fx, dj0, fy in CPTS:
                    i0, j0 = i + di0, j + dj0
                    i1 = i0 + 1 if fx > 0.0 else i0
                    j1 = j0 + 1 if fy > 0.0 else j0
                    if i0 < 0 or j0 < 0 or i1 >= NX or j1 >= NY:
                        continue
                    v = ((z[j0][i0] * (1.0 - fx) + z[j0][i1] * fx) * (1.0 - fy)
                         + (z[j1][i0] * (1.0 - fx) + z[j1][i1] * fx) * fy)
                    hw = max(hw, z[j][i] - v)
                hmax = max(hmax, hw)
            elif ISO:
                # 向きによらない窓: 窓のセル m への落差 × min(1, rc/d_m) の最大
                hw = 0.0
                for jj in range(max(0, j - NW), min(NY, j + NW + 1)):
                    for ii in range(max(0, i - NW), min(NX, i + NW + 1)):
                        if ii != i or jj != j:
                            hw = max(hw, (z[j][i] - z[jj][ii]) * min(1.0, RC / math.hypot(ii - i, jj - j)))
                hmax = max(hmax, hw)
            else:
                zm = min(z[jj][ii] for jj in range(max(0, j - NW), min(NY, j + NW + 1))
                         for ii in range(max(0, i - NW), min(NX, i + NW + 1)))
                hmax = max(hmax, z[j][i] - zm)
zmax = max(max(r) for r in z)
ident = max(abs((sd[j * NX + i] - SD0) - dz[j][i]) for j in range(NY) for i in range(NX))
htdef = min(ht[j][i] - max(dz[j][i], 0.0) for j in range(NY) for i in range(NX))
sum_ht = sum(sum(r) for r in ht)
sum_dep = sum(max(v, 0.0) for r in dz for v in r)
ok1 = abs(sum_dz) < TOL_SUM if not SEA else abs(land_loss - vsea) <= 1.0e-4 * max(vsea, 1.0)
nund, vout, ncap, ncap0 = 0, 0.0, 0, 0
if UC:
    txt = open(UC, errors="ignore").read()
    nund = sum(int(v) for v in re.findall(r"columns started by undercut =\s*(\d+)", txt))
    vout = sum(float(v) for v in re.findall(r"splash exported sediment volume =\s*([0-9.Ee+-]+)", txt)) * POROI
    ncap = sum(1 for r in z for v in r if v >= ZTOP - 0.5)     # 雨滴項で頂が一様に下がる分(0.2 m)は数えない
    ncap0 = sum(1 for r in z0 for v in r if v >= ZTOP - 0.5)
    ok1 = abs(sum_dz + vout) <= 1.0e-4 * max(vout, 1.0)
ok7 = (nund > 0 and ncap < ncap0) if UC else True
ok5 = (sea_change == 0.0) if SEA else True
TOL_H2 = TOL_H if RC == 0 else 1.0e-2   # 窓版は安息角超過を上限にした緩和で収束が遅く、残差 5e-3 程度を許す
if SEA:
    # 海セル版は海に面した段が崖錐に支えられず緩和が遅い。60 s の残差は 4.0e-3 m(iso=0 は 2.6e-2 m)で、
    # どちらも 240 s で 1e-4 m 以下に収まる。iso は 1e-2 m、iso=0 は 5e-2 m を許す
    TOL_H2 = 1.0e-2 if ISO else 5.0e-2
ok2 = hmax <= HC + TOL_H2
# (6) 支え方式: 岩盤の面(ht = 0 の供給側で安息角より急な段差)が残る
smax = 0.0
if FACE:
    for j in range(NY):
        for i in range(NX):
            if ht[j][i] > 0.0:
                continue
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
                ii, jj = i + di, j + dj
                if 0 <= ii < NX and 0 <= jj < NY:
                    smax = max(smax, (z[j][i] - z[jj][ii]) / math.hypot(di, dj))
ok6 = (smax > TANPHI) if FACE else True
ok3 = htdef >= -TOL_HT and sum_ht > 0.0
ok4 = ident < TOL_SD
ok8 = True
if BED:
    # (4') 基岩版: 初期の土層 0 なので sd は落下物だけ = 崖錐 ht(印字桁 1e-4 m を許す)
    sdht = max(abs(sd[(j) * NX + i] - ht[j][i]) for j in range(NY) for i in range(NX))
    ok4 = sdht < TOL_HT
    # (8) z は供給量制限が発動しない基準(sd0 = 20 m)とビット一致
    with open(BED + "/state.dat", "rb") as f:
        read_rle_array(f, ntot)
        zref = read_rle_array(f, ntot)
    zdiff = max(abs(zf[n] - zref[n]) for n in range(ntot))
    ok8 = (zdiff <= 1.0e-12)
if UC:
    print("(1) volume balance       : sum(z - z0) = %.5f = -export by dry erosion (ledger × 1/(1-λ)) %.5f m*cell : %s" % (sum_dz, -vout, "PASS" if ok1 else "FAIL"))
elif SEA:
    print("(1) volume balance       : land loss %.5f = export to the sea (ledger) %.5f m*cell : %s" % (land_loss, vsea, "PASS" if ok1 else "FAIL"))
    print("(5) sea cells unchanged  : max|z - z0| (sea) = %.3e m : %s" % (sea_change, "PASS" if ok5 else "FAIL"))
else:
    print("(1) volume conservation  : sum(z - z0) = %.3e m*cell (tol %.0e) : %s" % (sum_dz, TOL_SUM, "PASS" if ok1 else "FAIL"))
MEAS = "direction-independent " if ISO else "rf_iso = 0 "
if RC and DISC:
    WIN = " (disc of radius %g m (%d cells inside and %d points on the circle), %scells with a steep edge)" % (RC, len(DCELLS), len(CPTS), "top " if FACE else "")
elif RC:
    WIN = " (%swindow %d × %d cells (half width %d), %scells with a steep edge)" % (MEAS, 2 * NW + 1, 2 * NW + 1, NW, "top " if FACE else "")
else:
    WIN = " (%sneighbour version)" % MEAS
print("(2) max height difference%s: %.6f <= H_c + %.0e = %g m : %s  (top %.2f -> %.3f m)" % (WIN, hmax, TOL_H2, HC + TOL_H2, "PASS" if ok2 else "FAIL", ZTOP, zmax))
print("(3) talus balance        : min(ht - (z-z0)^+) = %.2e m, Σht = %.2f, Σ(z-z0)^+ = %.2f m*cell : %s"
      % (htdef, sum_ht, sum_dep, "PASS" if ok3 else "FAIL"))
if BED:
    print("(4') bedrock sd          : max|sd - ht| = %.3e m (tol %.0e) : %s" % (sdht, TOL_HT, "PASS" if ok4 else "FAIL"))
    print("(8) matches the base run : max|z - z(%s)| = %.3e m (tol 1e-12; 0 in exact arithmetic) : %s" % (BED, zdiff, "PASS" if ok8 else "FAIL"))
else:
    print("(4) co-update            : max|(sd-sd0)-(z-z0)| = %.3e m : %s" % (ident, "PASS" if ok4 else "FAIL"))
if FACE:
    print("(6) bedrock face         : max slope of the cells without talus %.3f > tan(35 deg) = %.3f : %s" % (smax, TANPHI, "PASS" if ok6 else "FAIL"))
if UC:
    print("(7) undercut             : columns started by undercut %d > 0, plateau-top cells %d -> %d (shrinks): %s" % (nund, ncap0, ncap, "PASS" if ok7 else "FAIL"))
ok = ok1 and ok2 and ok3 and ok4 and ok5 and ok6 and ok7 and ok8
print("== rockfall check: %s ==" % ("PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
