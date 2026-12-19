#!/usr/bin/env python3
# debris(土石流 E-D)疎通・保存則検定
#   save/state.dat(ゼロ抑制 RLE。developer.md §7)から z, sd, hs を読み、
#     (1) 固体総量保存: |Σhs + (1-λ)Σ(z-z0)| < TOL_SUM(E-D 反対称の帰結)
#     (2) 共動更新恒等: max|(sd - sd0) - (z - z0)| < TOL_SD
#     (3) 活性確認: 斜面部(列 1〜29)の侵食 min(dz) < -MIN_ERO かつ
#         勾配が緩む列 30 以降の堆積 max(dz) > MIN_DEP(列 30 は遷緩点の直前の
#         斜面のセルで、平坦の列 31 との差で下り勾配が 0.2 に緩み、堆積がここから
#         始まる。平坦部への到達は判定しない)
#   を検定する。z0 は slope_break(tanθ=0.4, 遷緩点 x=30m)、sd0, λ は
#   param.txt と対で保守する。
#   使い方: Check_debris.py <savedir> [eg|wet|gw|fluv]
#   eg モード(江頭則構成): (3) の 2 つ目を「列 30 以降への土砂の到達
#   (max hs)」に替える。希薄なシート流では θe ≈ 0 のため平坦部の
#   河床堆積は遅く(物理的に正しい)、短時間の疎通検定では hs の到達を
#   活性の証拠とする。
#   wet モード(f_dbwet=1 構成): eg の検定に加えて
#     (4) 水台帳: |Σh − 降雨総量 + λ・s_b・Σdz| < TOL_SUM
#   を検定する(間隙水連行の反対称交換の帰結。閉領域・クランプ不発火が
#   前提。降雨総量・s_b は param_tkwet.txt と対で保守する)。
#   gw モード(構成6 = param_gw.txt。構成1 + 地下水計算 + f_dbwet=2): 可動層を
#   斜面(i <= 30)5 m・平坦部 0 m(sd_gw.txt と対)に替えて (1)〜(3) に加え
#     (4) 水台帳: |Σh + Σhg − 降雨総量| < TOL_SUM(引き渡しは水を保存する。
#         浸透能はほぼ 0 = 地下貯留は堆積の間隙水だけ)
#     (5) 堆積の間隙: 平坦部(i >= 31)で max|hg − sy0・sd| < TOL_SD かつ
#         Σhg > MIN_HG(平坦部の土層は堆積物だけ。堆積で満たし侵食で放す
#         引き渡しの下で hg = sy0・sd が常に成り立つ)
#   を検定する。
#   gw3 モード(構成8 = param_gw3.txt。構成6 の f_dbwet を 3 にし、斜面の土層に初期地下水
#   gw_sat0 = 0.5 を置く。developer.md §28.17): gw モードの (1)〜(3)・(5) に加えて
#     (4) 水台帳: |Σh + Σhg + w_r・Σdz − 降雨総量 − 初期の地下貯留 − 保持水の不足| < TOL_SUM
#         (w_r = λ − sy0。初期の地下貯留 = gw_sat0・sy0・Σsd0。保持水の不足は、堆積のとき
#         地表水・地下貯留から取れなかった分で、第 3 引数の画面出力の終了時の表示から読む)
#     (6) 保持水の授受の活性: |w_r・Σdz| > MIN_WRET(f_dbwet=2 の台帳では閉じない)
#   を検定する。
#   使い方(gw3): Check_debris.py <savedir> gw3 <画面出力のファイル>
#   fluv モード(構成5 = param_fluv.txt。土石流 E-D + 掃流砂): 地形を転置した
#   斜面(20 × 60、y < 40 m で tanθ = 0.4。make_fluv.py と対)、sd0 = 2 mm に
#   替えて (1)〜(3) を検定する((3) は斜面 y < 40 m の侵食と下流の平坦部の堆積)。
import sys, struct

SD0, PORO = 5.0, 0.4
NX, NY = 60, 20
DX = 1.0
ST, XB = 0.4, 30.0          # slope_break のパラメータ(user_geoinfo と対)
TOL_SUM, TOL_SD = 1.0e-9, 1.0e-10
MIN_ERO, MIN_DEP = 1.0e-3, 1.0e-3
MIN_DEP_FLUV = 0.5e-3       # 構成 5(fluv。sd0 = 2 mm)の遷緩点下の堆積の閾値。既定の f_opening_dynamic = 3
                            #   では平坦部の堆積が 0.64 mm で、MIN_DEP に届かない(developer.md §68.41)
RAIN = NX * NY * (200.0 / 1000.0 / 3600.0) * 60.0   # 降雨総量 (m*cell)。param_tkwet と対
SATBED = 1.0                                        # db_satbed(wet モード)
RAIN_GW = NX * NY * (200.0 / 1000.0 / 3600.0) * 30.0  # 降雨総量 (m*cell)。param_gw と対
SY0, I_SLOPE, MIN_HG = 0.2, 30, 1.0e-4             # gw モード: sy0、可動層のある列、Σhg の下限
GW_SAT0, MIN_WRET = 0.5, 1.0e-6                     # gw3 モード: gw_sat0(param_gw3 と対)、|w_r Σdz| の下限
SHORTFALL_KEY = "retained pore water shortfall in deposition (f_dbwet=3)"


def read_rec(f):
    n = struct.unpack("<i", f.read(4))[0]
    payload = f.read(n)
    n2 = struct.unpack("<i", f.read(4))[0]
    assert n == n2, "record marker mismatch"
    return payload


def read_rle_array(f, ntot):
    hdr = read_rec(f)
    n, nrun = struct.unpack("<2q", hdr)
    assert n == ntot, "unexpected array size %d != %d" % (n, ntot)
    runs = struct.unpack("<%dq" % (2 * nrun), read_rec(f))
    packed_raw = read_rec(f)
    packed = struct.unpack("<%dd" % (len(packed_raw) // 8), packed_raw)
    out = [0.0] * n
    i = 0
    k = 0
    for r in range(nrun):
        i += runs[2 * r]
        lit = runs[2 * r + 1]
        out[i:i + lit] = packed[k:k + lit]
        i += lit
        k += lit
    return out


def z0_of(idx):
    i = idx % NX + 1
    x = (i - 0.5) * DX
    return ST * (XB - x) if x < XB else 0.0


def upslope(idx):
    """斜面部(遷緩点より上流)のセルか"""
    return (idx % NX + 1) < 30


def sd0_of(idx):
    return SD0


savedir = sys.argv[1]
mode = sys.argv[2] if len(sys.argv) > 2 else "tk"
if mode == "fluv":
    # 構成5: 転置した斜面(make_fluv.py の NX・NY・ST・YB と対)と薄い可動層
    NX, NY, SD0, YB = 20, 60, 0.002, 40.0

    def z0_of(idx):
        y = (idx // NX + 1 - 0.5) * DX
        return ST * (YB - y) if y < YB else 0.0

    def upslope(idx):
        return (idx // NX + 1 - 0.5) * DX < YB
elif mode in ("gw", "gw3"):
    # 構成6・8: 可動層は斜面(i <= I_SLOPE)だけ(sd_gw.txt と対)
    def sd0_of(idx):
        return SD0 if idx % NX + 1 <= I_SLOPE else 0.0
with open(savedir + "/state.dat", "rb") as f:
    ntot = NX * NY
    h = read_rle_array(f, ntot)
    z = read_rle_array(f, ntot)
    hrs = read_rle_array(f, ntot)
    hg = read_rle_array(f, ntot)
    sd = read_rle_array(f, ntot)
    hs = read_rle_array(f, ntot)

dz = [zi - z0_of(idx) for idx, zi in enumerate(z)]
solids = sum(hs) + (1.0 - PORO) * sum(dz)
max_ident = max(abs((sdi - sd0_of(idx)) - d) for idx, (sdi, d) in enumerate(zip(sd, dz)))
ero = min(dz[idx] for idx in range(ntot) if upslope(idx))
dep = max(dz[idx] for idx in range(ntot) if not upslope(idx))
arr = max(hs[idx] for idx in range(ntot) if not upslope(idx))

ok1 = abs(solids) < TOL_SUM
ok2 = max_ident < TOL_SD
if mode in ("eg", "wet"):
    ok3 = ero < -MIN_ERO and arr > 1.0e-4
else:
    ok3 = ero < -MIN_ERO and dep > (MIN_DEP_FLUV if mode == "fluv" else MIN_DEP)
print("(1) total solids           : sum(hs)+(1-λ)sum(dz) = %.3e m*cell (tol %.0e) : %s"
      % (solids, TOL_SUM, "PASS" if ok1 else "FAIL"))
print("(2) co-moving update       : max|(sd-sd0)-(z-z0)| = %.3e m (tol %.0e) : %s"
      % (max_ident, TOL_SD, "PASS" if ok2 else "FAIL"))
if mode in ("eg", "wet"):
    print("(3) activity               : slope erosion min dz = %.3e m, max hs from column 30 on (arrival) = %.3e m : %s"
          % (ero, arr, "PASS" if ok3 else "FAIL"))
else:
    where = "on the flat (rows 41 on; deposition)" if mode == "fluv" else "from column 30 on (deposition)"
    print("(3) activity               : slope erosion min dz = %.3e m, max dz %s = %.3e m : %s"
          % (ero, where, dep, "PASS" if ok3 else "FAIL"))

ok = ok1 and ok2 and ok3
if mode == "wet":
    wres = sum(h) - RAIN + PORO * SATBED * sum(dz)
    ok4 = abs(wres) < TOL_SUM
    print("(4) water ledger           : sum(h)-rain+λ*s_b*sum(dz) = %.3e m*cell (tol %.0e) : %s"
          % (wres, TOL_SUM, "PASS" if ok4 else "FAIL"))
    ok = ok and ok4
if mode in ("gw", "gw3"):
    if mode == "gw":
        wres = sum(h) + sum(hg) - RAIN_GW
        ok4 = abs(wres) < TOL_SUM
        print("(4) water ledger           : sum(h)+sum(hg)-rain = %.3e m*cell (tol %.0e) : %s"
              % (wres, TOL_SUM, "PASS" if ok4 else "FAIL"))
    else:
        # 保持水の不足(m3 = m*cell。DX = 1)は終了時の表示の最後の 1 行から読む
        short = None
        with open(sys.argv[3], encoding="utf-8", errors="replace") as flog:
            for ln in flog:
                if SHORTFALL_KEY in ln:
                    short = float(ln.split(SHORTFALL_KEY)[1].split()[0])
        if short is None:
            print("(4) water ledger           : no retained-water shortfall line in the screen output : FAIL")
            sys.exit(1)
        wret = (PORO - SY0) * sum(dz)
        hg0 = GW_SAT0 * SY0 * sum(sd0_of(idx) for idx in range(ntot))
        wres = sum(h) + sum(hg) + wret - RAIN_GW - hg0 - short
        ok4 = abs(wres) < TOL_SUM
        print("(4) water ledger           : sum(h)+sum(hg)+w_r*sum(dz)-rain-hg0-shortfall = %.3e m*cell (tol %.0e; "
              "hg0 = %.3f, shortfall = %.3e) : %s" % (wres, TOL_SUM, hg0, short, "PASS" if ok4 else "FAIL"))
        ok6 = abs(wret) > MIN_WRET
        print("(6) retained-water exchange: |w_r*sum(dz)| = %.3e m*cell (> %.0e) : %s"
              % (abs(wret), MIN_WRET, "PASS" if ok6 else "FAIL"))
        ok = ok and ok6
    flat = [idx for idx in range(ntot) if idx % NX + 1 > I_SLOPE]
    pres = max(abs(hg[idx] - SY0 * sd[idx]) for idx in flat)
    hgf = sum(hg[idx] for idx in flat)
    ok5 = pres < TOL_SD and hgf > MIN_HG
    print("(5) deposit pores          : flat max|hg-sy0*sd| = %.3e m (tol %.0e), sum hg = %.3e m*cell (> %.0e) : %s"
          % (pres, TOL_SD, hgf, MIN_HG, "PASS" if ok5 else "FAIL"))
    ok = ok and ok4 and ok5
print("== debris verification: %s ==" % ("PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
