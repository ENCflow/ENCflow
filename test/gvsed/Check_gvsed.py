#!/usr/bin/env python3
# gvsed: 家屋の空隙率(fn_gv)のセルで、流れと河床の土砂のやり取りと、地表と地下の水の受け渡しが、固体と水の
#   総量を保つことの検定(developer.md §148.4・§148.7)。使い方: Check_gvsed.py <構成> [savedir [画面出力]]
#   構成 su・db・mix・msu・gw・dbgw(param_<構成>.txt)。savedir の既定は save_<構成>、画面出力の既定は
#   screen_<構成>.log。
#
#   流れの土砂 hs と地表水 h は空隙の柱(空隙の面積あたりの厚さ)で、セルの体積は hs·gv·A・h·gv·A。河床 z は
#   セル平均の地盤なので、交換で動く固体 fx·gv·A はセル全体に均した厚さ fx·gv/(1 − λ) で z を動かす。
#   save_<構成>/state.dat(ゼロ抑制 RLE。developer.md §7)の h, z, sd, hs と、入力の z_slope.txt・gv.txt から
#     (1) 固体の総量: |Σ hs·gv + (1 − λ)Σ(z − z0)| < TOL_SUM(閉領域。gv の重みなしの和は参考に表示)
#     (2) z と sd の共動: max|(sd − sd0) − (z − z0)| < TOL_SD(瞬時流動化の崩壊域でも同じ)
#     (3) 活性: 家屋のセル(gv < 1)の max|z − z0| > MIN_DZ(交換が家屋のセルで起きている)
#     (4) 水の総量(db だけ): |Σ h·gv + λ s_b Σ(z − z0) − 降雨の総量| < TOL_SUM(間隙水の連行と、崩壊土塊の
#         間隙水 λ·relsat·D。relsat = s_b = 1 なので 1 本の式になる)
#   を判定する。混合粒径(mix・msu)は、画面出力の終了時の台帳から
#     (5) 粒径階ごとの河床の台帳・流れ(土石流の柱・浮遊砂)の台帳の残差 < TOL_LED
#     (6) 河床の側で数えた交換(to debris flow・to suspended load)と流れの側で数えた交換(from bed・
#         pickup − deposition)の一致(相対 TOL_REL)
#   も判定する。地下水計算を使う構成(地下の貯留 hg はセルの面積あたり、地表の水 h は空隙の柱。§148.7)は、
#     gw:   |Σ h·gv + Σ hg + 蒸発散の総量 − 降雨の総量 − 初期の地下の貯留| < TOL_EV(蒸発散の総量は
#           result_gw/evap.csv の ev_total_m3。有効数字 8 桁の表示なので許容を広くする)と、家屋のセルの地下の
#           貯留が初期から TOL_GWACT 以上動いていること(固体の検定はしない。地形は変えない)
#     dbgw: 固体の (1)〜(3) と、|Σ h·gv + Σ hg + w_r Σ(z − z0) − 降雨の総量 − 初期の地下の貯留 − 保持水の不足|
#           < TOL_SUM(w_r = λ − sy0。保持水の不足は画面出力の終了時の表示から読む)
#   を判定する。定数は make_init.py・param_*.txt と対で保守する。標準ライブラリだけ
import re
import struct
import sys

NX, NY, DX = 20, 60, 1.0
N = NX * NY
SD0, PORO, SATBED = 0.3, 0.4, 1.0
RAIN = N * (200.0 / 1000.0 / 3600.0) * 30.0     # 降雨の総量 (m·cell。200 mm/h、30 s)
RAIN_GW = N * (200.0 / 1000.0 / 3600.0) * 600.0  # 構成 gw の降雨の総量 (m·cell。200 mm/h、600 s)
SY0, GW_SAT0 = 0.2, 0.5                          # 有効間隙率・土層の初期飽和度(param_gw・param_dbgw と対)
HG0 = GW_SAT0 * SY0 * SD0 * N                    # 初期の地下の貯留 (m·cell。セルの面積あたり)
TOL_SUM, TOL_SD = 1.0e-9, 1.0e-10
TOL_EV, TOL_GWACT = 1.0e-5, 1.0e-3
MIN_DZ = 1.0e-4
TOL_LED, TOL_REL = 1.0e-9, 1.0e-9
SHORTFALL_KEY = "retained pore water shortfall in deposition (f_dbwet=3)"
CASES = ("su", "db", "mix", "msu", "gw", "dbgw")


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


def read_grid(name):
    rows = [list(map(float, ln.split())) for ln in open(name) if ln.strip()]
    assert len(rows) == NY and all(len(r) == NX for r in rows), name
    return [v for r in rows for v in r]                # (j - 1)·NX + (i - 1) = state.dat の並び


def ledger(screen):
    """終了時の台帳の行を読む: {(種類, 粒径階): 値}"""
    txt = open(screen, encoding="utf-8", errors="replace").read()
    num = r"([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)"
    out = {}
    for m in re.finditer(r"bed mixture ledger class (\d+) residual\s+" + num, txt):
        out[("bed_res", int(m.group(1)))] = float(m.group(2))
    for m in re.finditer(r"bed mixture ledger class (\d+) to debris flow \(entrainment \+ fluidization - deposition\)\s+"
                         + num, txt):
        out[("bed_db", int(m.group(1)))] = float(m.group(2))
    for m in re.finditer(r"bed mixture ledger class (\d+) to suspended load \(pickup - deposition\)\s+" + num, txt):
        out[("bed_su", int(m.group(1)))] = float(m.group(2))
    for m in re.finditer(r"debris-flow solids ledger class (\d+): .*? from bed\s+" + num, txt):
        out[("flow_db", int(m.group(1)))] = float(m.group(2))
    for m in re.finditer(r"debris-flow solids ledger class (\d+) residual\s+" + num, txt):
        out[("flow_res", int(m.group(1)))] = float(m.group(2))
    m = re.search(r"suspended load \(class 1\) ledger: .*? pickup - deposition\s+" + num, txt)
    if m:
        out[("flow_su", 1)] = float(m.group(1))
    m = re.search(r"suspended load \(class 1\) ledger residual\s+" + num, txt)
    if m:
        out[("flow_res", 1)] = float(m.group(1))
    return out


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in CASES:
        print("usage: Check_gvsed.py {%s} [savedir [screen]]" % "|".join(CASES), file=sys.stderr)
        return 2
    case = sys.argv[1]
    savedir = sys.argv[2] if len(sys.argv) > 2 else "save_" + case
    screen = sys.argv[3] if len(sys.argv) > 3 else "screen_%s.log" % case
    nfail = 0

    def check(ok, msg):
        nonlocal nfail
        print(("  ok   " if ok else "  FAIL ") + msg)
        if not ok:
            nfail += 1

    z0 = read_grid("z_slope.txt")
    gv = read_grid("gv.txt")
    with open(savedir + "/state.dat", "rb") as f:
        h, z, _hrs, hg, sd, hs = [read_rle_array(f, N) for _ in range(6)]
    dz = [zi - z0i for zi, z0i in zip(z, z0)]
    print("== gvsed %s (%s): %d house cells (gv < 1) of %d" % (case, savedir, sum(g < 1.0 for g in gv), N))

    if case == "gw":
        rows = [[c.strip() for c in ln.split(",")] for ln in open("result_gw/evap.csv") if ln.strip()]
        ev = float(rows[-1][rows[0].index("ev_total_m3")])
        evg = float(rows[-1][rows[0].index("ev_gw_m3")])
        wres = sum(a * g for a, g in zip(h, gv)) + sum(hg) + ev - RAIN_GW - HG0
        check(abs(wres) < TOL_EV,
              "water: sum(h*gv) + sum(hg) + evapotranspiration - rain - initial groundwater = %.3e m*cell (limit %.0e; "
              "evapotranspiration %.6f of which from groundwater %.6f, rain %.6f, initial %.6f m*cell)"
              % (wres, TOL_EV, ev, evg, RAIN_GW, HG0))
        dgw = max(abs(a - GW_SAT0 * SY0 * SD0) for a, g in zip(hg, gv) if g < 1.0)
        check(dgw > TOL_GWACT and evg > 0.0,
              "groundwater moves in the house cells: max |hg - hg0| = %.3e m (> %.0e), evapotranspiration from "
              "groundwater %.3e m3 (> 0)" % (dgw, TOL_GWACT, evg))
        print("=== gvsed %s check %s ===" % (case, "PASS" if nfail == 0 else "FAIL (%d)" % nfail))
        return 1 if nfail else 0

    solids = sum(a * g for a, g in zip(hs, gv)) + (1.0 - PORO) * sum(dz)
    naive = sum(hs) + (1.0 - PORO) * sum(dz)
    check(abs(solids) < TOL_SUM,
          "solids: sum(hs*gv) + (1-lambda) sum(z-z0) = %.3e m*cell (limit %.0e; unweighted sum(hs) gives %.3e)"
          % (solids, TOL_SUM, naive))
    ident = max(abs((s - SD0) - d) for s, d in zip(sd, dz))
    check(ident < TOL_SD, "z and sd move together: max |(sd-sd0)-(z-z0)| = %.3e m (limit %.0e)" % (ident, TOL_SD))
    dzh = max(abs(d) for d, g in zip(dz, gv) if g < 1.0)
    hsh = max((a for a, g in zip(hs, gv) if g < 1.0), default=0.0)
    check(dzh > MIN_DZ, "activity in the house cells: max |z-z0| = %.3e m (> %.0e), max hs = %.3e m" % (dzh, MIN_DZ, hsh))
    if case == "dbgw":
        short = None
        for ln in open(screen, encoding="utf-8", errors="replace"):
            if SHORTFALL_KEY in ln:
                short = float(ln.split(SHORTFALL_KEY)[1].split()[0])
        check(short is not None, "retained pore water shortfall found in %s" % screen)
        short = short or 0.0
        wres = sum(a * g for a, g in zip(h, gv)) + sum(hg) + (PORO - SY0) * sum(dz) - RAIN - HG0 - short
        check(abs(wres) < TOL_SUM,
              "water: sum(h*gv) + sum(hg) + w_r sum(z-z0) - rain - initial groundwater - shortfall = %.3e m*cell "
              "(limit %.0e; w_r = %.1f, initial %.6f, shortfall %.3e m*cell)"
              % (wres, TOL_SUM, PORO - SY0, HG0, short))
    if case == "db":
        wres = sum(a * g for a, g in zip(h, gv)) + PORO * SATBED * sum(dz) - RAIN
        check(abs(wres) < TOL_SUM,
              "water: sum(h*gv) + lambda s_b sum(z-z0) - rain = %.3e m*cell (limit %.0e; rain %.6f m*cell)"
              % (wres, TOL_SUM, RAIN))
    if case in ("mix", "msu"):
        led = ledger(screen)
        bed_res = [v for (k, c), v in led.items() if k == "bed_res"]
        flow_res = [v for (k, c), v in led.items() if k == "flow_res"]
        check(len(bed_res) == 3 and len(flow_res) >= 1, "ledger lines found in %s (bed %d, flow %d)"
              % (screen, len(bed_res), len(flow_res)))
        worst = max(abs(v) for v in bed_res + flow_res) if bed_res + flow_res else float("inf")
        check(worst < TOL_LED, "class ledgers (bed and flow) close: max |residual| = %.3e m3 (limit %.0e)"
              % (worst, TOL_LED))
        pairs = [("bed_db", "flow_db"), ("bed_su", "flow_su")]
        npair = 0
        for kb, kf in pairs:
            for c in (1, 2, 3):
                if (kb, c) in led and (kf, c) in led:
                    vb, vf = led[(kb, c)], led[(kf, c)]
                    npair += 1
                    rel = abs(vb - vf) / max(abs(vf), 1.0e-30)
                    check(rel < TOL_REL and abs(vf) > 0.0,
                          "class %d exchange counted on the bed side %.9e and on the flow side %.9e m3 (relative %.1e)"
                          % (c, vb, vf, rel))
        check(npair > 0, "bed-side and flow-side exchanges found (%d classes)" % npair)
    print("=== gvsed %s check %s ===" % (case, "PASS" if nfail == 0 else "FAIL (%d)" % nfail))
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main())
