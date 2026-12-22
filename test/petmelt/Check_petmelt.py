#!/usr/bin/env python3
# =====================================================================
# petmelt: 可能蒸発散の式(Hamon・Thornthwaite・月別の値)と度日法の融雪の検定
# (reference なし。developer.md §27・§29・§31)
#   使い方: Check_petmelt.py [tag ...]   (省略時は hamon thorn thorn_hot monthly melt)
#   読むもの: result_<tag>/Log.txt と result_<tag>/evap.csv(Run.sh・Run_MPI.sh が作る)
#
#   平らな閉領域(12 × 12 セル)で、全セルが同じ状態のまま流れが起きないので、Log の
#   S(S_surf。領域平均の水深)はセルの水深そのもの。
#
#   hamon・thorn・thorn_hot・monthly: 水深 h0 = 0.1 m の水が蒸発散だけで減る。ステップ k(時刻
#     (k−1)Δt → kΔt)の減りは kc·PET_d·Δt で、d はステップの終わりの時刻 kΔt の暦日
#     floor((kΔt + sec0)/86400)(sec0 = date0_c の時刻の秒)。PET_d は、その暦日の先頭の時刻
#     d·86400 − sec0 の気温(系列の線形補間。系列より前は最初の値)と通日から式で求める
#     (hamon: Hamon、thorn・thorn_hot: Thornthwaite。可照時間は Cooper の赤緯)か、その暦日の月の値
#     (monthly)。暦(日付・通日・月)は Python の datetime で求める(ENCflow の暦の計算とは
#     独立)。判定:
#     (1) この規則で同じ順に積算した水深と Log の S の差が、全体の減りの 1e-9 以下
#         (暦日の判定が 1 ステップずれると差は約 1e-6)。
#     (2) evap.csv の pet_ref_mmday(f0.4)が kc·PET_d と表示の丸め 5e-5 mm/day の範囲で一致
#         (t = 0 の行は最初のステップの前に書くので PET はまだ評価されておらず、比べない)。
#     (3) evap.csv の ev_surface_m3 = (h0 − S) × 面積、ev_total_m3 = ev_surface_m3、ほかの段は 0
#         (相対 1e-6 = es15.7 の精度)。
#     (4) 連続の解(暦日 d の間ずっと kc·PET_d で減る)との差が Δt·Σ_d |kc·(PET_{d+1} − PET_d)|
#         以下(暦日の替わりをステップの終わりの時刻で判定するので、替わり目ごとに 1 ステップ
#         早く新しい値になる)。
#     hamon・thorn・thorn_hot は (5) 式の値が 0 になる最初の暦日(hamon は 0 ℃ 未満の 0・1 日目、thorn は
#     0 ℃ 以下の 0〜2 日目、thorn_hot は高温の式が負になる 58.4 ℃ 超の 0 日目)は PET が 0 で、水深が h0 の
#     まま(hamon は、ちょうど 0 ℃ の 2 日目の pet_ref_mmday が式の正の値であることも確かめる)、
#     thorn_hot は (6) 先頭の気温がちょうど 26.5 ℃ の暦日の pet_ref_mmday が高温の式の値で、26.5 ℃ 未満の
#     式の値とは許容の 10 倍より離れる(≥ と > の取り違えを見分ける)、monthly は (5) 閏日 2028-02-29 を
#     はさみ、3 月 1 日の 0 時(t = 42 時間)のステップから 3 月の値になる(41・42 時間の pet_ref_mmday)ことも
#     確かめる。
#     報告のみ(判定しない): 可照時間の Cooper の式と FAO-56(Allen ら 1998)の式の差、hamon の 0 ℃ 未満の
#     日の式の値(使わない値)、thorn_hot の 26.5 ℃ での 2 つの式の差(熱指数 I ごと)と高温の式の最大。
#
#   melt: 積雪水量 swe0 = 20 mm に一様な雨 P = 1 mm/h。ステップの終わりの時刻の気温 T で、
#     降水の雪の割合 fs(T)(snow_t_snow 以下で 1、snow_t_rain 以上で 0、間は直線)を決め、
#     P·fs·Δt を積雪に、残りを地表に入れる。T > snow_t_melt なら min(SWE, ddf·(T − T_m)·Δt) を
#     積雪から地表へ移す。SWE = S_total − S_surf − S_grnd。判定:
#     (1) S_total = (swe0 + P·t)(水の総量の保存。相対 1e-9)。
#     (2) SWE と S_surf がこの規則で積算した値と一致(差が SWE の最大・地表の水の最大の 1e-9 以下)。
#     (3) 気温が一定(7 ℃)の 2 日以後、SWE は 1 時間ごとに ddf·(7 − T_m)/24 ずつ減り
#         (差 1e-9 以下)、なくなった後は 0 のまま。
#     (4) 連続の解 dSWE/dt = P·fs(T(t)) − ddf·max(T(t) − T_m, 0)(SWE = 0 では負にならない)
#         との差が Δt × (速さの全変動) 以下(気温をステップの終わりの時刻で評価するぶん)。
#     報告のみ: 連続の解の SWE の節目の値と、積雪がなくなる時刻(連続の解とモデル)。
#   構成は param_*.txt と対で保守する。
# =====================================================================
import csv
import datetime
import math
import os
import sys

DT = 60.0                                  # 全構成の dt (s)
SECDAY = 86400.0
MMDAY2MS = 1.0e-3 / 86400.0                # m_evap.f90 と同じ換算
NCELL = 12 * 12
AREA = NCELL * 100.0 * 100.0               # 有効セルの総面積 (m2)
RTOL = 1e-9
PET_ATOL = 5e-5                            # pet_ref_mmday の f0.4 の丸め (mm/day)
VTOL = 1e-6                                # evap.csv の体積の es15.7 の精度(相対)
LOG_ATOL = 2e-14                           # Log の 14 桁の表示の丸め(2 列の差)

# 蒸発散の構成(param_hamon.txt・param_thorn.txt・param_thorn_hot.txt・param_monthly.txt と同じ値)
# temp: 気温の系列 (経過日, ℃)
TEMP = [(0.0, -7.5), (6.0, 22.5)]                      # param_hamon.txt・param_thorn.txt
TEMP_HOT = [(0.0, 60.0), (0.5, 23.0), (1.5, 26.5), (6.0, 42.25)]     # param_thorn_hot.txt
NORMAL = [5.4, 6.1, 9.4, 14.3, 18.8, 21.9, 25.7, 26.9, 23.3, 18.0, 12.5, 7.7]
PMON = [0.6, 0.9, 1.5, 2.4, 3.0, 3.3, 3.9, 4.2, 3.0, 2.1, 1.2, 0.6]
EVAP = {
    "hamon": dict(model=3, kc=1.2, lat=35.0, date0=datetime.datetime(2026, 3, 18, 12, 0), tt=6 * SECDAY,
                  h0=0.1, temp=TEMP),
    "thorn": dict(model=4, kc=1.0, lat=35.0, date0=datetime.datetime(2026, 3, 18, 12, 0), tt=6 * SECDAY,
                  h0=0.1, temp=TEMP, normal=NORMAL),
    "thorn_hot": dict(model=4, kc=1.0, lat=35.0, date0=datetime.datetime(2026, 7, 20, 12, 0), tt=6 * SECDAY,
                      h0=0.1, temp=TEMP_HOT, normal=NORMAL),
    "monthly": dict(model=2, kc=0.8, lat=None, date0=datetime.datetime(2028, 2, 28, 6, 0), tt=4 * SECDAY,
                    h0=0.1, pmon=PMON),
}
# 融雪の構成(param_melt.txt と同じ値)
MELT = dict(swe0=20.0e-3, p_mmh=1.0, ddf=4.0, tsnow=-1.0, train=3.0, tmelt=0.5,
            temp=[(0.0, -3.0), (2.0, 7.0)], tt=3 * SECDAY)

nfail = 0


def check(ok, msg):
    global nfail
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        nfail += 1


def info(msg):
    print("  info " + msg)


def log_rows(tag):
    """Log.txt の行: (時刻 s, {列名: 値})。列名は見出しの S(m)・S_surf(m) などから (m) を除いたもの"""
    path = f"result_{tag}/Log.txt"
    rows, names = [], None
    with open(path) as f:
        for line in f:
            if line.startswith("time,"):
                names = [c.strip().replace("(m)", "").replace("(m/s)", "") for c in line.split(",")]
                continue
            p = line.split()
            if names is None or len(p) < 3 or ":" not in p[0] or not p[0][0].isdigit():
                continue
            hh, mm, ss = p[0].split(":")
            t = float(hh) * 3600.0 + float(mm) * 60.0 + float(ss)
            # 2 列目(progress)は "%" 付き。保存量の列は 3 列目から
            vals = {}
            for k, name in enumerate(names[2:], start=2):
                if k < len(p):
                    try:
                        vals[name] = float(p[k].rstrip("%"))
                    except ValueError:
                        pass
            rows.append((t, vals))
    return rows


def interp(series, t):
    """m_boundary.f90 の interp_series と同じ: 線形補間、範囲の外は端の値(時刻は秒)"""
    if t <= series[0][0]:
        return series[0][1]
    if t > series[-1][0]:
        return series[-1][1]
    for k in range(1, len(series)):
        t1 = series[k][0]
        if t < t1:
            t0, q0, q1 = series[k - 1][0], series[k - 1][1], series[k][1]
            return q0 + (t - t0) / (t1 - t0) * (q1 - q0)
    return series[-1][1]


def secs(series):
    return [(d * SECDAY, v) for d, v in series]


def daylight_cooper(lat, doy):
    """可照時間 N (h)。m_evap.f90 の daylight_hours と同じ(太陽赤緯は Cooper の近似)"""
    pi = math.acos(-1.0)
    latrad = lat * pi / 180.0
    dec = (23.45 * pi / 180.0) * math.sin(2.0 * pi * (284 + doy) / 365.0)
    x = min(max(-math.tan(latrad) * math.tan(dec), -1.0), 1.0)
    return 24.0 * math.acos(x) / pi


def daylight_fao56(lat, doy):
    """可照時間 N (h)。FAO-56(Allen ら 1998)の式 24・25・34(報告用)"""
    latrad = math.radians(lat)
    dec = 0.409 * math.sin(2.0 * math.pi * doy / 365.0 - 1.39)
    x = min(max(-math.tan(latrad) * math.tan(dec), -1.0), 1.0)
    return 24.0 / math.pi * math.acos(x)


def heat_index(normal):
    i = 0.0
    for tn in normal:
        i = i + (max(tn, 0.0) / 5.0) ** 1.514
    return i, tw_exponent(i)


def tw_exponent(i):
    """Thornthwaite の指数 a(熱指数 I の 3 次式)"""
    return ((6.75e-7 * i - 7.71e-5) * i + 1.792e-2) * i + 0.49239


TW_HIGH = 26.5                             # Thornthwaite の高温の式に替わる気温 (℃。Willmott ら 1985)
TW_PEAK = 32.24 / (2.0 * 0.43)             # 高温の式が最大になる気温 (℃)
TW_ZERO = (32.24 + math.sqrt(32.24 ** 2 - 4.0 * 0.43 * 415.85)) / (2.0 * 0.43)   # 高温の式が負になる気温 (℃)


def thorn_low(i, a, tc):
    """Thornthwaite の月の値 (mm/month。可照時間で補正する前) の 26.5 ℃ 未満の式 16 (10 max(T, 0)/I)^a"""
    return 16.0 * (10.0 * max(tc, 0.0) / i) ** a


def thorn_high(tc):
    """26.5 ℃ 以上の式(Willmott ら 1985。I によらない。mm/month)"""
    return -415.85 + 32.24 * tc - 0.43 * tc * tc


def thorn_month(c, tc):
    """Thornthwaite の月の値 E (mm/month)。26.5 ℃ 以上は高温の式(負になる 58.4 ℃ 超は 0)"""
    if tc >= TW_HIGH:
        return max(thorn_high(tc), 0.0)
    return thorn_low(*heat_index(c["normal"]), tc)


def hamon_value(tc, dn):
    """Hamon の式の値 (mm/day。0 ℃ 未満で 0 にする前)。Lu ら 2005 の付録の形。0.1651 = 0.0065 in × 25.4"""
    es = 6.108 * math.exp(17.27 * tc / (tc + 237.3))
    return 0.1651 * (dn / 12.0) * 216.7 * es / (tc + 273.3)


def pet_formula(c, tc, doy, dn=None):
    """PET (mm/day。kc を掛ける前)。docs/users_guide/forcing_models.md §3 の式"""
    if dn is None:
        dn = daylight_cooper(c["lat"], doy)
    if c["model"] == 3:                    # Hamon。0 ℃ 未満は 0(Lu ら 2005 の付録 A)
        return 0.0 if tc < 0.0 else hamon_value(tc, dn)
    return thorn_month(c, tc) * (dn / 12.0) / 30.0     # Thornthwaite の日割り


def day_info(c, day):
    """暦日 day(t = 0 の暦日を 0 とする通し日)の (日付, 通日, その日の先頭の時刻 s, 気温, PET mm/day)"""
    date = (c["date0"] + datetime.timedelta(days=day)).date()
    doy = date.timetuple().tm_yday
    sec0 = c["date0"].hour * 3600.0 + c["date0"].minute * 60.0
    tday = day * SECDAY - sec0
    if c["model"] == 2:
        return date, doy, tday, None, c["pmon"][date.month - 1]
    tc = interp(secs(c["temp"]), tday)
    return date, doy, tday, tc, pet_formula(c, tc, doy)


def evap_case(tag):
    c = EVAP[tag]
    print(f"== petmelt {tag} (f_evmodel = {c['model']})")
    if not os.path.exists(f"result_{tag}/Log.txt") or not os.path.exists(f"result_{tag}/evap.csv"):
        check(False, f"result_{tag}/Log.txt or evap.csv not found")
        return
    kc, h0 = c["kc"], c["h0"]
    sec0 = c["date0"].hour * 3600.0 + c["date0"].minute * 60.0
    nstep = int(round(c["tt"] / DT))
    days = {}

    def pet_of(day):
        if day not in days:
            days[day] = day_info(c, day)
        return days[day][4]

    # 規則どおりの離散の積算(ステップの終わりの時刻の暦日の値。m_evap_calc と同じ順の演算)
    h, cur, pet = h0, None, 0.0
    disc = {0.0: h0}
    for k in range(1, nstep + 1):
        t = k * DT
        day = math.floor((t + sec0) / SECDAY)
        if day != cur:
            cur = day
            pet = pet_of(day) * kc * MMDAY2MS
        dem = pet * DT
        if dem > 0.0 and h > 0.0:
            h = h - min(h, dem)
        disc[t] = h

    # 連続の解: 暦日 d の間 [d·86400 − sec0, (d+1)·86400 − sec0) はずっと kc·PET_d
    def cont(t):
        loss, d = 0.0, math.floor(sec0 / SECDAY)
        while True:
            a = d * SECDAY - sec0
            if a >= t:
                break
            b = min((d + 1) * SECDAY - sec0, t)
            loss += pet_of(d) * kc * MMDAY2MS * (b - max(a, 0.0))
            d += 1
        return h0 - loss

    dlist = sorted(days)
    bound = DT * sum(abs(pet_of(d1) - pet_of(d0)) for d0, d1 in zip(dlist, dlist[1:])) * kc * MMDAY2MS

    rows = log_rows(tag)
    scol = "S" if "S" in rows[0][1] else "S_surf"
    total = h0 - disc[nstep * DT]
    tol = RTOL * total
    worst, worst_c, nrow = 0.0, 0.0, 0
    for t, v in rows:
        if t not in disc:
            check(False, f"Log row at {t} s is not on a step")
            return
        worst = max(worst, abs(v[scol] - disc[t]))
        worst_c = max(worst_c, abs(v[scol] - cont(t)))
        nrow += 1
    tend, send = rows[-1][0], rows[-1][1][scol]
    check(worst <= tol + LOG_ATOL,
          f"(1) depth S = h0 − Σ kc·PET_d·Δt with d the calendar day of the step end, max |diff| {worst:.1e} m "
          f"over {nrow} rows (limit 1e-9 × total loss {total * 1e3:.4f} mm = {tol:.1e} m); "
          f"S at {tend / 3600:.0f} h = {send:.11f} m")

    # evap.csv
    with open(f"result_{tag}/evap.csv") as f:
        er = list(csv.reader(f))
    head = er[0]
    ix = {n: k for k, n in enumerate(head)}
    bad_pet, worst_pet, bad_vol, worst_vol, nrec = [], 0.0, [], 0.0, 0
    for r in er[1:]:
        t = float(r[ix["time_s"]])
        if t <= 0.0:
            continue
        nrec += 1
        day = math.floor((t + sec0) / SECDAY)
        want = pet_of(day) * kc
        got = float(r[ix["pet_ref_mmday"]])
        worst_pet = max(worst_pet, abs(got - want))
        if abs(got - want) > PET_ATOL + 1e-9 * want:
            bad_pet.append(f"{t / 3600:.0f} h: {got} (expected {want:.6f})")
        vol = (h0 - disc[t]) * AREA
        vs = float(r[ix["ev_surface_m3"]])
        vt = float(r[ix["ev_total_m3"]])
        others = [float(r[ix[n]]) for n in ("ev_canopy_m3", "ev_pond_m3", "ev_gw_m3")]
        rel = abs(vs - vol) / vol if vol > 0 else abs(vs)
        worst_vol = max(worst_vol, rel)
        if rel > VTOL or vt != vs or any(o != 0.0 for o in others):
            bad_vol.append(f"{t / 3600:.0f} h: surface {vs}, total {vt}, others {others} (expected {vol:.7e})")
    check(not bad_pet, f"(2) evap.csv pet_ref_mmday = kc·PET_d within the f0.4 rounding, max |diff| "
                       f"{worst_pet:.1e} mm/day over {nrec} rows" + ("" if not bad_pet else ": " + "; ".join(bad_pet[:3])))
    check(not bad_vol, f"(3) evap.csv ev_surface_m3 = ev_total_m3 = (h0 − S) × area {AREA:.0f} m2 (max rel. diff "
                       f"{worst_vol:.1e}), other stages 0" + ("" if not bad_vol else ": " + "; ".join(bad_vol[:3])))
    check(worst_c <= bound + tol + LOG_ATOL,
          f"(4) continuous solution (kc·PET_d all through day d): max |diff| {worst_c:.2e} m "
          f"<= Δt·Σ|kc·ΔPET_d| = {bound:.2e} m (the day switches one step early)")

    # 暦日ごとの表(報告)
    for d in dlist:
        date, doy, tday, tc, petd = days[d]
        if c["model"] == 2:
            info(f"day {d} = {date} (starts at t = {tday / 3600:+.0f} h, month {date.month}): "
                 f"PET {petd:.4f} mm/day × kc = {petd * kc:.4f}")
        else:
            nc = daylight_cooper(c["lat"], doy)
            info(f"day {d} = {date} (doy {doy}, starts at t = {tday / 3600:+.0f} h): T {tc:+.2f} °C, "
                 f"N {nc:.4f} h, PET {petd:.4f} mm/day × kc = {petd * kc:.4f}")

    if tag in ("hamon", "thorn", "thorn_hot"):
        # (5) 式の値が 0 になる暦日(最初から続く日): その間の全行で水深が h0 のまま(許容なし)
        rule = {"hamon": (lambda tc: tc < 0.0, "T < 0 °C"),
                "thorn": (lambda tc: tc <= 0.0, "T <= 0 °C"),
                "thorn_hot": (lambda tc: tc > TW_ZERO, f"T > {TW_ZERO:.2f} °C, where the high form is negative")}
        is_zero, text = rule[tag]
        zero = [d for d in dlist if is_zero(days[d][3])]
        t_zero = (max(zero) + 1) * SECDAY - sec0 - DT if zero else -1.0   # 最後の 0 の暦日の、最後のステップの始まり
        flat = [v[scol] for t, v in rows if t <= t_zero]
        # Hamon は 0 ℃ ちょうどの暦日に式の値を使う(0 にするのは 0 ℃ 未満だけ)。evap.csv の行で確かめる
        at0, msg0 = True, ""
        if tag == "hamon":
            d0s = [d for d in dlist if days[d][3] == 0.0]
            got0 = [float(r[ix["pet_ref_mmday"]]) for r in er[1:] if float(r[ix["time_s"]]) > 0.0 and d0s
                    and math.floor((float(r[ix["time_s"]]) + sec0) / SECDAY) == d0s[0]]
            want0 = pet_of(d0s[0]) * kc if d0s else 0.0
            at0 = (len(d0s) == 1 and bool(got0) and want0 > 10.0 * PET_ATOL
                   and all(abs(g - want0) <= PET_ATOL for g in got0))
            msg0 = (f"; the day at exactly 0 °C ({days[d0s[0]][0]}) uses the formula: pet_ref_mmday {want0:.4f} "
                    f"on its {len(got0)} rows" if d0s else "; no day starts at exactly 0 °C")
        check(bool(zero) and zero == dlist[:len(zero)] and all(pet_of(d) == 0.0 for d in zero)
              and all(pet_of(d) > 0.0 for d in dlist if d not in zero) and all(x == h0 for x in flat) and at0,
              f"(5) days with {text} ({', '.join(f'{days[d][0]} {days[d][3]:+.1f} °C' for d in zero)}) have PET 0 and S "
              f"stays {h0} m exactly up to {t_zero / 3600:.2f} h ({len(flat)} rows)" + msg0)
    if tag == "thorn_hot":
        # (6) 先頭の気温がちょうど 26.5 ℃ の暦日は高温の式(26.5 ℃ 未満の式とは許容の 10 倍より離れる)
        sw = [d for d in dlist if days[d][3] == TW_HIGH]
        ok6, msg6 = False, "no day starts at exactly 26.5 °C"
        if len(sw) == 1:
            d = sw[0]
            date, doy, tday, tc, petd = days[d]
            nc = daylight_cooper(c["lat"], doy)
            hi = thorn_high(tc) * (nc / 12.0) / 30.0 * kc
            lo = thorn_low(*heat_index(c["normal"]), tc) * (nc / 12.0) / 30.0 * kc
            got = [float(r[ix["pet_ref_mmday"]]) for r in er[1:]
                   if float(r[ix["time_s"]]) > 0.0 and math.floor((float(r[ix["time_s"]]) + sec0) / SECDAY) == d]
            worst6 = max(abs(g - hi) for g in got) if got else float("inf")
            ok6 = bool(got) and petd * kc == hi and worst6 <= PET_ATOL and abs(hi - lo) > 10.0 * PET_ATOL
            msg6 = (f"day {d} = {date} starts at exactly {tc:g} °C: pet_ref_mmday on its {len(got)} rows is the high "
                    f"form {hi:.4f} mm/day (max |diff| {worst6:.1e}); the form below 26.5 °C would give {lo:.4f} "
                    f"({hi - lo:+.4f}, more than 10 × the rounding {PET_ATOL:g})")
        check(ok6, "(6) " + msg6)
    if tag == "monthly":
        r41 = [r for r in er[1:] if float(r[ix["time_s"]]) == 41 * 3600.0][0]
        r42 = [r for r in er[1:] if float(r[ix["time_s"]]) == 42 * 3600.0][0]
        d1 = days[1][0]
        p41, p42 = float(r41[ix["pet_ref_mmday"]]), float(r42[ix["pet_ref_mmday"]])
        check(d1 == datetime.date(2028, 2, 29) and abs(p41 - PMON[1] * kc) <= PET_ATOL
              and abs(p42 - PMON[2] * kc) <= PET_ATOL,
              f"(5) day 1 is {d1} (leap day); pet_ref_mmday {p41} at 41 h (Feb: {PMON[1] * kc:.2f}) and {p42} at "
              f"42 h (Mar: {PMON[2] * kc:.2f}): the step ending at 2028-03-01 00:00 uses March")

    if c["model"] in (3, 4):
        dnmax = max(abs(daylight_cooper(c["lat"], days[d][1]) - daylight_fao56(c["lat"], days[d][1])) for d in dlist)
        relmax = max(abs(daylight_cooper(c["lat"], days[d][1]) / daylight_fao56(c["lat"], days[d][1]) - 1.0)
                     for d in dlist)
        info(f"daylight N by Cooper vs FAO-56 (Allen et al. 1998, Eqs. 24, 25, 34) on these days: max |diff| "
             f"{dnmax * 60:.2f} min ({relmax * 100:.2f} % of N; PET is proportional to N)")
    if tag == "hamon":
        sub0 = [d for d in dlist if days[d][3] < 0.0]
        loss_sub0, vals = 0.0, []
        for d in sub0:
            a = max(d * SECDAY - sec0, 0.0)
            b = min((d + 1) * SECDAY - sec0, c["tt"])
            v = hamon_value(days[d][3], daylight_cooper(c["lat"], days[d][1])) * kc
            vals.append(v)
            loss_sub0 += v * (b - a) / SECDAY
        info(f"below 0 °C PET is 0 (Lu et al. 2005, Appendix A); kc × the formula on these days "
             f"({', '.join(f'{days[d][3]:+.1f} °C: {v:.4f}' for d, v in zip(sub0, vals))} mm/day) is not used "
             f"and would add {loss_sub0:.3f} mm ({loss_sub0 / (total * 1e3) * 100:.1f} %) to the total "
             f"{total * 1e3:.3f} mm")
    if tag == "thorn_hot":
        i, a = heat_index(c["normal"])
        lo, hi = thorn_low(i, a, TW_HIGH), thorn_high(TW_HIGH)
        info(f"at 26.5 °C the form below gives {lo:.2f} mm/month (I = {i:.2f}, a = {a:.3f}) and the high form "
             f"{hi:.2f} ({hi - lo:+.2f}, {(hi / lo - 1.0) * 100:+.1f} %); the high form peaks at {TW_PEAK:.2f} °C "
             f"({thorn_high(TW_PEAK):.2f} mm/month) and is negative above {TW_ZERO:.2f} °C")
        jumps = []
        for ii in (25.0, 50.0, 75.0, 100.0, 125.0, 150.0):
            lo_i = thorn_low(ii, tw_exponent(ii), TW_HIGH)
            jumps.append(f"I = {ii:g}: {lo_i:.1f} ({hi - lo_i:+.1f})")
        info("the form below at 26.5 °C for other heat indices, mm/month (jump to the high form " + f"{hi:.1f}): "
             + ", ".join(jumps))
        hot = [d for d in dlist if days[d][3] >= TW_HIGH and pet_of(d) > 0.0]
        for d0, d1 in zip(hot, hot[1:]):
            if days[d1][3] > TW_PEAK and pet_of(d1) < pet_of(d0):
                info(f"day {d1} ({days[d1][3]:.1f} °C) has PET {pet_of(d1) * kc:.4f} mm/day, lower than day {d0} "
                     f"({days[d0][3]:.1f} °C, {pet_of(d0) * kc:.4f}; {(pet_of(d1) / pet_of(d0) - 1.0) * 100:+.1f} %): "
                     f"the high form falls above {TW_PEAK:.2f} °C (and N gets shorter by "
                     f"{(daylight_cooper(c['lat'], days[d0][1]) - daylight_cooper(c['lat'], days[d1][1])) * 60:.1f} min)")


# --- 融雪 ---------------------------------------------------------------
def fsnow(m, tc):
    if tc <= m["tsnow"]:
        return 1.0
    if tc >= m["train"] or m["train"] <= m["tsnow"]:
        return 0.0
    return (m["train"] - tc) * (1.0 / (m["train"] - m["tsnow"]))


def melt_cont(m, tq):
    """連続の解 SWE(t)(t は秒の昇順の並び)。速さは区間ごとに t の 1 次式なので、区切りの点(系列の
    節と、気温が閾値を横切る時刻、速さが 0 になる時刻)で分けて台形則で厳密に積分する。SWE = 0 では
    速さが負の間は 0 のまま"""
    p = m["p_mmh"] * 1e-3 / 3600.0
    ddf = m["ddf"] * 1e-3 / SECDAY
    ser = secs(m["temp"])

    def rate(t):
        tc = interp(ser, t)
        return p * fsnow(m, tc) - ddf * max(tc - m["tmelt"], 0.0)

    cuts = {0.0, m["tt"]} | {t for t, _ in ser if 0.0 < t < m["tt"]}
    for (t0, v0), (t1, v1) in zip(ser, ser[1:]):
        for thr in (m["tsnow"], m["train"], m["tmelt"]):
            if (v0 - thr) * (v1 - thr) < 0.0:
                cuts.add(t0 + (thr - v0) / (v1 - v0) * (t1 - t0))
    cuts = sorted(c for c in cuts if 0.0 <= c <= m["tt"])
    # 速さが 0 になる時刻でも分ける(1 次式の根)
    more = set(cuts)
    for a, b in zip(cuts, cuts[1:]):
        ra, rb = rate(a + 1e-9 * (b - a)), rate(b - 1e-9 * (b - a))
        if ra * rb < 0.0:
            more.add(a + ra / (ra - rb) * (b - a))
    cuts = sorted(more)

    out, swe, k = {}, m["swe0"], 0
    tq = list(tq)
    t_out = None
    for a, b in zip(cuts, cuts[1:]):
        ra, rb = rate(a + 1e-12 * (b - a)), rate(b - 1e-12 * (b - a))
        slope = (rb - ra) / (b - a)

        def val(t, s0=swe, ra=ra, slope=slope, a=a):
            return s0 + ra * (t - a) + 0.5 * slope * (t - a) ** 2

        # この区間で SWE が 0 になる時刻(速さは区間内で符号を変えない)
        t0 = None
        if swe > 0.0 and ra < 0.0 and val(b) < 0.0:
            # s0 + ra·τ + slope/2·τ² = 0 の小さいほうの正の根
            if abs(slope) < 1e-30:
                t0 = a - swe / ra
            else:
                disc = ra * ra - 2.0 * slope * swe
                t0 = a + (-ra - math.sqrt(max(disc, 0.0))) / slope
                if not (a <= t0 <= b):
                    t0 = a + (-ra + math.sqrt(max(disc, 0.0))) / slope
            if t_out is None:
                t_out = t0
        while k < len(tq) and tq[k] <= b:
            t = tq[k]
            if swe <= 0.0 and ra <= 0.0:
                out[t] = 0.0
            elif t0 is not None and t >= t0:
                out[t] = 0.0
            else:
                out[t] = max(val(t), 0.0)
            k += 1
        if swe <= 0.0 and ra <= 0.0:
            swe = 0.0
        elif t0 is not None:
            swe = 0.0
        else:
            swe = max(val(b), 0.0)
    return out, t_out, rate, cuts


def melt_case(tag="melt"):
    m = MELT
    print(f"== petmelt {tag} (degree-day snowmelt, rain/snow partition)")
    if not os.path.exists(f"result_{tag}/Log.txt"):
        check(False, f"result_{tag}/Log.txt not found")
        return
    p = 1.0 / 1000.0 / 3600.0 * 1.0 * m["p_mmh"]           # m_precip.f90 と同じ換算 (m/s)
    ddf = m["ddf"] * 1.0e-3 / SECDAY
    ser = secs(m["temp"])
    nstep = int(round(m["tt"] / DT))
    swe, h = m["swe0"], 0.0
    disc = {0.0: (swe, h)}
    t_out = None
    for k in range(1, nstep + 1):                          # m_snow_calc → 地表の水(雨)の順
        t = k * DT
        tc = interp(ser, t)
        fs = fsnow(m, tc)
        pre = p * (1.0 - fs)
        if fs > 0.0:
            swe = swe + p * fs * DT
        if swe > 0.0 and tc > m["tmelt"]:
            w = min(swe, ddf * (tc - m["tmelt"]) * DT)
            swe = swe - w
            h = h + w
            if swe == 0.0 and t_out is None:
                t_out = t
        h = h + pre * DT
        disc[t] = (swe, h)

    rows = log_rows(tag)
    times = [t for t, _ in rows]
    cont, t_out_c, rate, cuts = melt_cont(m, times)
    swemax = max(v[0] for v in disc.values())
    hmax = max(v[1] for v in disc.values())
    tot_end = m["swe0"] + p * m["tt"]
    w_tot = w_swe = w_h = w_c = 0.0
    for t, v in rows:
        if t not in disc:
            check(False, f"Log row at {t} s is not on a step")
            return
        tot = m["swe0"] + p * t
        w_tot = max(w_tot, abs(v["S_total"] - tot))
        swe_log = v["S_total"] - v["S_surf"] - v["S_grnd"]
        w_swe = max(w_swe, abs(swe_log - disc[t][0]))
        w_h = max(w_h, abs(v["S_surf"] - disc[t][1]))
        w_c = max(w_c, abs(swe_log - cont[t]))
    check(w_tot <= RTOL * tot_end + LOG_ATOL,
          f"(1) S_total = swe0 + P·t (water conserved), max |diff| {w_tot:.1e} m over {len(rows)} rows "
          f"(limit 1e-9 × {tot_end * 1e3:.1f} mm)")
    check(w_swe <= RTOL * swemax + 2 * LOG_ATOL and w_h <= RTOL * hmax + LOG_ATOL,
          f"(2) SWE = S_total − S_surf − S_grnd and S_surf follow the step rule (temperature at the step end), "
          f"max |diff| {w_swe:.1e} m and {w_h:.1e} m (limits 1e-9 × {swemax * 1e3:.2f} mm and "
          f"1e-9 × {hmax * 1e3:.2f} mm)")

    # 気温一定の区間(系列の最後の節の後): 1 時間ごとに ddf·(T − T_m)·3600 ずつ減る
    tlast, tconst = ser[-1][0], ser[-1][1]
    per_h = ddf * (tconst - m["tmelt"]) * 3600.0
    seg = [(t, v["S_total"] - v["S_surf"] - v["S_grnd"]) for t, v in rows if t >= tlast]
    worst, nlin, zero_ok = 0.0, 0, True
    for (ta, sa), (tb, sb) in zip(seg, seg[1:]):
        if t_out is not None and tb >= t_out:
            break
        worst = max(worst, abs((sa - sb) - per_h))
        nlin += 1
    after = [s for t, s in seg if t_out is not None and t >= t_out]
    zero_ok = bool(after) and all(abs(s) <= 2 * LOG_ATOL for s in after)
    check(nlin > 0 and worst <= RTOL * swemax + 2 * LOG_ATOL and zero_ok,
          f"(3) at constant {tconst:g} °C from {tlast / 3600:.0f} h, SWE drops by ddf·(T − T_m)·1 h = "
          f"{per_h * 1e3:.6f} mm per hour (max |diff| {worst:.1e} m over {nlin} hours) and is 0 at the "
          f"{len(after)} rows from the step it runs out ({t_out / 3600:.4f} h)" if t_out else
          "(3) SWE never runs out")

    tv = 0.0
    for a, b in zip(cuts, cuts[1:]):
        tv += abs(rate(b - 1e-12 * (b - a)) - rate(a + 1e-12 * (b - a)))
    bound = DT * tv
    check(w_c <= bound + 2 * LOG_ATOL,
          f"(4) continuous solution dSWE/dt = P·fs(T) − ddf·max(T − T_m, 0): max |diff| {w_c * 1e3:.4f} mm "
          f"<= Δt × total variation of the rate = {bound * 1e3:.4f} mm")
    for th in (0.4, 0.7, 1.0, 1.2, 2.0):
        t = th * SECDAY
        c, _, _, _ = melt_cont(m, [t])
        info(f"continuous SWE at {th:g} d ({t / 3600:.1f} h) = {c[t] * 1e3:.4f} mm"
             + (f"; model {disc[t][0] * 1e3:.4f} mm" if t in disc else ""))
    info(f"snow runs out at {t_out_c / 3600:.4f} h in the continuous solution and in the step ending at "
         f"{t_out / 3600:.4f} h in the model")


def main(tags):
    for tag in tags:
        if tag in EVAP:
            evap_case(tag)
        else:
            melt_case(tag)
    if nfail:
        print(f"=== petmelt check FAIL ({nfail}) ===")
        return 1
    print("=== petmelt check PASS ===")
    return 0


if __name__ == "__main__":
    known = list(EVAP) + ["melt"]
    args = sys.argv[1:] or known
    bad = [a for a in args if a not in known]
    if bad:
        sys.exit(f"usage: Check_petmelt.py [tag ...]  (unknown: {' '.join(bad)}; known: {' '.join(known)})")
    sys.exit(main(args))
