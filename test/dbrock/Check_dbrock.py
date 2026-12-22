#!/usr/bin/env python3
# dbrock 検定(土石流による岩盤侵食。f_rockinc の rock_kdb。developer.md §89.18、
# docs/mountain_stream_plan.md §12.7)
#   Check_dbrock.py db1        DB1: 自己被覆の解析解 e^{H/H*} = e^{H0/H*} + E_d0 t/H*(構成 db1)と、
#                                   更新間隔を変えた構成 db1_dtg との一致。倍率 0 の行は不変
#   Check_dbrock.py db3        DB3: 濃度の門(db3_cmin)・速度の門(db3_vstop)の外で岩盤が削れない
#   Check_dbrock.py db2 LOG    DB2: 閉じた箱の保存(全固体は不変、可動層の固体は岩盤起源の分だけ
#                                   増える、(sd − sd0) − (z − z0) = Ri。台帳と比べる)
#   Check_dbrock.py db5        DB5: 出水 → 土石流 → 出水の連鎖(db5_f1・db5_d・db5_f2)で、累積下刻の
#                                   増分が各段の台帳に一致し、3 段目の初期化で流れに残った h_s が
#                                   堆積する(表示と復元した Σh_s A の一致、終了時の h_s = 0。§89.20)。
#                                   岩盤面 z − sd は岩盤侵食の分だけ下がる(ΔR + ΔRi = 0)
#   Check_dbrock.py db8        DB8: 2 セル周期の凹凸の上でも各セルで自己被覆の解析解が成り立ち
#                                   (流向の河床勾配は下流側の片側差分、有効重力の地盤の勾配は両隣との
#                                   差の minmod。§91)、凸部ほど削れる(§89.24)
# 水深・土砂柱状量・z・sd は save の state.dat(倍精度)、Ri は geomorph_rockinc.dat から読む。
# 定数は param*.txt・make_init.py と対で保守する。
import sys, os, math, struct, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_init import NX, NY, DX, IC, J1, J2, sd1, fr1, NX2, NY2, DX2, z2, sd2, EPS8

RHO, G = 1000.0, 9.8                 # m_geomorph_debris の rk_rhow、既定の重力加速度
LAM, SGRAV = 0.4, 1.65               # fluv_porosity・fluv_sgrav
# 構成 db1(DB1)
KD, TAUCD, MD, HS, T1 = 1.0e-3, 300.0, 1.5, 0.05, 600.0
TOL_DB1, TOL_SAME = 1.0e-9, 1.0e-12
# 構成 db2(DB2)
TOL_SUM, TOL_RI, TOL_LEDGER, MIN_V = 1.0e-10, 1.0e-12, 1.0e-7, 1.0e-3
# 構成 db5(DB5)の終了時・初期化の表示
PLUCK = r"rock incision: plucked\s+(\S+) m3"
ERODE = r"rock erosion by debris flows: eroded\s+(\S+) m3"
DEPOSIT = r"deposited\s+(\S+) m3 \(solid\)"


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


def grid(a, nx):
    return [a[j * nx:(j + 1) * nx] for j in range(len(a) // nx)]


def load_state(savedir, nx, ny):
    """state.dat の h, z, sd, hs(倍精度。並びは h, z, hrs, hg, sd, hs)"""
    with open(savedir + "/state.dat", "rb") as f:
        h = read_rle_array(f, nx * ny)
        z = read_rle_array(f, nx * ny)
        read_rle_array(f, nx * ny)
        read_rle_array(f, nx * ny)
        sd = read_rle_array(f, nx * ny)
        hs = read_rle_array(f, nx * ny)
    return grid(h, nx), grid(z, nx), grid(sd, nx), grid(hs, nx)


def load_ri(savedir, nx, ny):
    with open(savedir + "/geomorph_rockinc.dat", "rb") as f:
        return grid(read_rle_array(f, nx * ny), nx)


def report(label, ok, detail):
    print("%s: %s : %s" % (label, detail, "PASS" if ok else "FAIL"))
    return ok


def gcell(zu, zc, zd):
    """セルの地盤の勾配(南北の両隣との差の minmod。m_swflow_enc の zdiff_minmod と同じ。東西は
    両側の河岸が高く差の符号が逆なので 0)"""
    dp, dm = zd - zc, zc - zu
    if dp * dm <= 0.0:
        return 0.0
    return (dp if abs(dp) < abs(dm) else dm) / DX


def ed0(h, hs, zu, zc, zd, fr):
    """裸岩の低下速度 E_d0(m_geomorph_debris のパス 1 と同じ式。流向 = 南向きの河床勾配を、
    自セル zc と下流(南)の近傍 zd の片側差分で求める(slope_flow と同じ)。有効重力は運動方程式と
    同じ g/(1 + |∇z|²) で、|∇z| はセルの地盤の勾配(北 zu・南 zd との差の minmod。§91)"""
    ht = h + max(hs, 0.0)
    c = max(hs, 0.0) / ht
    tan = (zc - zd) / DX
    ge = G / (1.0 + gcell(zu, zc, zd) ** 2)
    taud = RHO * (1.0 + SGRAV * c) * ge * ht * tan
    return fr * KD * (taud / TAUCD - 1.0) ** MD if taud > TAUCD else 0.0, taud, c


def check_db1():
    """DB1: 全更新が同じ定常の水理を見るので、各セルで e^{H/H*} − e^{H0/H*} = E_d0 T/H*"""
    h, z, sd, hs = load_state("save_db1", NX, NY)
    _, _, sdb, _ = load_state("save_db1_dtg", NX, NY)
    ri = load_ri("save_db1", NX, NY)
    i = IC - 1
    emax = dmax = 0.0
    taus, cs, nzero, rizero = [], [], 0, 0.0
    for j in range(J1 - 1, J2):
        fr = fr1(IC, j + 1)
        e, taud, c = ed0(h[j][i], hs[j][i], z[j - 1][i], z[j][i], z[j + 1][i], fr)
        taus.append(taud)
        cs.append(c)
        h0 = sd1(IC, j + 1)
        lhs = math.exp(sd[j][i] / HS) - math.exp(h0 / HS)
        rhs = e * T1 / HS
        if fr == 0.0:
            nzero += 1
            rizero = max(rizero, abs(ri[j][i]), abs(sd[j][i] - h0))
            continue
        emax = max(emax, abs(lhs / rhs - 1.0))
        dmax = max(dmax, abs(sdb[j][i] - sd[j][i]) / max(sd[j][i], 1e-30))
    ok = report("(DB1-1) analytical solution", emax < TOL_DB1,
                "rows %d-%d: max|(e^{H/H*} − e^{H0/H*}) / (E_d0 T/H*) − 1| = %.2e (tol %.0e); "
                "τ_d = %.1f to %.1f Pa, C = %.6f to %.6f"
                % (J1, J2, emax, TOL_DB1, min(taus), max(taus), min(cs), max(cs)))
    ok = report("(DB1-2) update interval", dmax < TOL_SAME,
                "max relative difference of sd between dt_geomorph 100 s and 200 s = %.2e (tol %.0e)" % (dmax, TOL_SAME)) and ok
    ok = report("(DB1-3) multiplier 0", rizero == 0.0 and nzero > 0,
                "max(|Ri|, |sd − sd0|) on the %d rows with multiplier 0 = %.2e m" % (nzero, rizero)) and ok
    zch = max(abs(z[j][i] - (10.0 + 0.2 * (NY - j - 0.5) * DX)) for j in range(NY))
    ok = report("(DB1-4) z unchanged", zch < 1e-12,
                "max|z − z0| of the channel = %.2e m (the product enters the mobile layer and does not move z)" % zch) and ok
    return ok


def check_db3():
    """DB3: 濃度 C < db_cmin、流速 |V| < db_vstop の構成では、どのセルも削れない"""
    ok = True
    for cfg, what in (("db3_cmin", "C = 1/3 < db_cmin = 0.5"), ("db3_vstop", "|V| < db_vstop = 10 m/s")):
        ri = load_ri("save_" + cfg, NX, NY)
        _, _, sd, _ = load_state("save_" + cfg, NX, NY)
        rmax = max(abs(ri[j][i]) for j in range(NY) for i in range(NX))
        smax = max(abs(sd[j][i] - sd1(i + 1, j + 1)) for j in range(NY) for i in range(NX))
        ok = report("(DB3) " + cfg, rmax == 0.0 and smax == 0.0,
                    "%s: max|Ri| = %.2e m, max|sd − sd0| = %.2e m" % (what, rmax, smax)) and ok
    return ok


def ledger(logfile):
    """dispose の台帳行(土石流が削った岩盤のかさ体積)を読む(ファイル中の最後の行)"""
    vd = None
    pat = re.compile(r"rock erosion by debris flows: eroded\s+(\S+) m3")
    for line in open(logfile, encoding="utf-8", errors="replace"):
        m = pat.search(line)
        if m:
            vd = float(m.group(1))
    if vd is None:
        sys.exit("FAIL: ledger line not found in %s" % logfile)
    return vd


def check_db2(logfile):
    """DB2: 剥離は z を変えないので全固体は不変、可動層の固体が (1 − λ) × 岩盤起源のかさ体積だけ増える"""
    h, z, sd, hs = load_state("save_db2", NX2, NY2)
    ri = load_ri("save_db2", NX2, NY2)
    vd = ledger(logfile)
    area = DX2 * DX2
    cells = [(j, i) for j in range(NY2) for i in range(NX2)]
    shs = sum(max(hs[j][i], 0.0) for j, i in cells) * area
    sdz = sum(z[j][i] - z2(i + 1, j + 1) for j, i in cells) * area
    sdsd = sum(sd[j][i] - sd2(i + 1, j + 1) for j, i in cells) * area
    sri = sum(ri[j][i] for j, i in cells) * area
    tot = shs + (1.0 - LAM) * sdz
    mob = shs + (1.0 - LAM) * sdsd
    tol1 = TOL_SUM * max(1.0, shs)
    ok = report("(DB2-1) all solids", abs(tot) < tol1,
                "Σh_s A + (1 − λ)Σ(z − z0)A = %.3e m3 (tol %.0e × max(1, Σh_s A) = %.1e m3)" % (tot, TOL_SUM, tol1))
    ok = report("(DB2-2) solids of the mobile layer", abs(mob / ((1.0 - LAM) * vd) - 1.0) < TOL_LEDGER,
                "Σh_s A + (1 − λ)Σ(sd − sd0)A = %.9e m3, (1 − λ) × ledger %.9e m3 (relative tol %.0e)"
                % (mob, (1.0 - LAM) * vd, TOL_LEDGER)) and ok
    rmax = max(abs((sd[j][i] - sd2(i + 1, j + 1)) - (z[j][i] - z2(i + 1, j + 1)) - ri[j][i]) for j, i in cells)
    ok = report("(DB2-3) cumulative incision", rmax < TOL_RI and abs(sri / vd - 1.0) < TOL_LEDGER,
                "max|(sd − sd0) − (z − z0) − Ri| = %.2e m (tol %.0e), Σ Ri A / ledger − 1 = %.2e"
                % (rmax, TOL_RI, sri / vd - 1.0)) and ok
    dzmax = max(abs(z[j][i] - z2(i + 1, j + 1)) for j, i in cells)
    ok = report("(DB2-4) activity", vd > MIN_V and dzmax > 1e-3,
                "rock-derived volume %.3e m3 (min %.0e), max|z − z0| by E-D = %.3e m, max Ri = %.3e m"
                % (vd, MIN_V, dzmax, max(ri[j][i] for j, i in cells))) and ok
    return ok


def ledger_line(logfile, pat, what):
    """終了時の表示から体積を読む(ファイル中の最後の該当行)"""
    v = None
    for line in open(logfile, encoding="utf-8", errors="replace"):
        m = re.search(pat, line)
        if m:
            v = float(m.group(1))
    if v is None:
        sys.exit("FAIL: %s line not found in %s" % (what, logfile))
    return v


def check_db5():
    """DB5: 出水 → 土石流 → 出水の連鎖(f_state_restore = 2)で累積下刻 Ri が続き、
    3 段目の初期化で流れに残った固体 h_s がその場の河床に堆積して h_s = 0 になる"""
    area = DX * DX
    r1 = load_ri("save_db5_f1", NX, NY)
    r2 = load_ri("save_db5_d", NX, NY)
    r3 = load_ri("save_db5_f2", NX, NY)
    _, zf1, sdf1, _ = load_state("save_db5_f1", NX, NY)
    _, zd, sdd, hsd = load_state("save_db5_d", NX, NY)
    _, zf2, sdf2, hsf2 = load_state("save_db5_f2", NX, NY)
    v1 = ledger_line("Screen_db5_f1.log", PLUCK, "plucked")
    v2 = ledger_line("Screen_db5_d.log", ERODE, "eroded")
    v3 = ledger_line("Screen_db5_f2.log", PLUCK, "plucked")
    dep = ledger_line("Screen_db5_f2.log", DEPOSIT, "deposited")
    cells = [(j, i) for j in range(NY) for i in range(NX)]
    s1 = sum(r1[j][i] for j, i in cells) * area
    s2 = sum(r2[j][i] - r1[j][i] for j, i in cells) * area
    s3 = sum(r3[j][i] - r2[j][i] for j, i in cells) * area
    dmin = min(min(r2[j][i] - r1[j][i], r3[j][i] - r2[j][i]) for j, i in cells)
    e = max(abs(s1 / v1 - 1.0), abs(s2 / v2 - 1.0), abs(s3 / v3 - 1.0))
    ok = report("(DB5-1) incision carries on", e < TOL_LEDGER and dmin >= 0.0 and min(v1, v2, v3) > MIN_V,
                "max over the stages of Σ ΔRi A / ledger − 1 = %.2e (relative tol %.0e); ledgers flood %.4e, debris flow %.4e, "
                "flood %.4e m3; min increment of Ri per stage %.2e m"
                % (e, TOL_LEDGER, v1, v2, v3, dmin))
    shs = sum(max(hsd[j][i], 0.0) for j, i in cells) * area
    ok = report("(DB5-2) deposition of the residual sediment", shs > MIN_V and abs(dep / shs - 1.0) < TOL_LEDGER,
                "message %.9e m3, restored Σh_s A %.9e m3 (relative tol %.0e)" % (dep, shs, TOL_LEDGER)) and ok
    hmax = max(abs(hsf2[j][i]) for j, i in cells)
    ok = report("(DB5-3) h_s = 0", hmax == 0.0,
                "max|h_s| at the end of stage 3 = %.2e m (no process carries h_s)" % hmax) and ok
    # 岩盤面 R = z − sd は、交換・掃流砂・残留土砂の堆積(z と sd が同じだけ動く)では動かず、
    # 岩盤侵食の分だけ下がる: ΔR + ΔRi = 0(堆積を z と sd の両方に入れたことの確認を含む)
    rmax = max(max(abs((zd[j][i] - sdd[j][i]) - (zf1[j][i] - sdf1[j][i]) + (r2[j][i] - r1[j][i])),
                   abs((zf2[j][i] - sdf2[j][i]) - (zd[j][i] - sdd[j][i]) + (r3[j][i] - r2[j][i])))
               for j, i in cells)
    ok = report("(DB5-4) rock surface", rmax < TOL_RI,
                "max|ΔR + ΔRi| per stage = %.2e m (tol %.0e; R = z − sd)" % (rmax, TOL_RI)) and ok
    return ok


def check_db8():
    """DB8: 2 セル周期の凹凸(±EPS8)の上でも、各セルで e^{H/H*} − 1 = E_d0 T/H*(初期の被覆 0)。
    勾配は流向の下流側の片側差分なので、凸部(下流へ急)ほど削れ、岩盤面の凹凸は土石流で減る
    (中央差分では凹凸が勾配に現れず、凸部で浅い流れの分だけ凸部が削れにくく凹凸が育った。§89.23)"""
    h, z, sd, hs = load_state("save_db8", NX, NY)
    ri = load_ri("save_db8", NX, NY)
    i = IC - 1
    emax, num, den = 0.0, 0.0, 0.0
    taus = []
    for j in range(J1 - 1, J2):
        e, taud, c = ed0(h[j][i], hs[j][i], z[j - 1][i], z[j][i], z[j + 1][i], 1.0)
        taus.append(taud)
        lhs = math.exp(sd[j][i] / HS) - 1.0
        emax = max(emax, abs(lhs / (e * T1 / HS) - 1.0))
        sgn = (-1) ** (j + 1)                         # 凹凸の符号(行 j + 1 は 1 始まり)
        num += sgn * ri[j][i]
        den += ri[j][i]
    delta = num / den
    ok = report("(DB8-1) analytical solution", emax < TOL_DB1,
                "bumps ±%.3f m, rows %d-%d: max|(e^{H/H*} − 1) / (E_d0 T/H*) − 1| = %.2e (tol %.0e; "
                "slope by the one-sided difference on the downstream side); τ_d = %.1f to %.1f Pa" % (EPS8, J1, J2, emax, TOL_DB1, min(taus), max(taus)))
    ok = report("(DB8-2) crests erode more", delta > 0.0,
                "Σ(−1)^j Ri / ΣRi = %+.4f (positive = crest rows erode more and the bumps of the rock surface decrease)" % delta) and ok
    return ok


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "db1":
        ok = check_db1()
    elif mode == "db3":
        ok = check_db3()
    elif mode == "db2":
        ok = check_db2(sys.argv[2])
    elif mode == "db5":
        ok = check_db5()
    elif mode == "db8":
        ok = check_db8()
    else:
        sys.exit("usage: Check_dbrock.py db1 | db3 | db2 LOG | db5 | db8")
    print("== dbrock %s: %s ==" % (mode, "PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)
