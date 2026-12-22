#!/usr/bin/env python3
# =====================================================================
# evapdry: 土の乾き具合で抑える地下水の段の蒸発散(evap_hglim。developer.md
# §27.2)の reference 非依存検定
#   decay DIR PET HLIM [T1] : 時刻 T1 時間(既定 1.5 = 雨の後)以降の地下の貯留
#                        (Log.txt の S_grnd。f_disp_debug=1 の全有効桁)が、
#                        dhg/dt = −E·min(1, hg/HLIM) の解析解に一致する
#                        (E = PET [mm/day]、HLIM [m]。HLIM に 0 を与えると抑制
#                        なし = hg は速さ E で線形に減って 0 で止まる)。
#                        ステップ内で厳密に解くので、許容は丸めの範囲
#                        (T1 の値 H1 に対して相対 1e-9)
#   evbal DIR AREA       : 最終の総水量 + 蒸発散の総量 = 雨の総量(雨の濃度
#                        1 mg/L なので台帳の in_rain_g [g] = 雨の体積 [m3]。
#                        AREA = 有効セルの総面積 m2。相対 1e-6 = es15.7 の精度)
#   ledger DIR           : 水質の台帳が閉じる(閉領域: 入力 = 現在の質量。蒸発では
#                        物質が残る。相対 1e-6)
#   surface DIR          : 雨の物質が水のない地表に残らない。地表の水は雨の間もすべて
#                        しみ込んで 0(浸透能 200 mm/h > 雨 50 mm/h。Log.txt の S_surf = 0)
#                        なので、地表の質量 mass_surface_g も 0 になる(雨の物質は浸透
#                        より前に地表へ入り、同じステップの浸透が運ぶ。developer.md
#                        §30.13)。全行で mass_surface_g ≤ 1e-6 × in_rain_g
#   nogw DIR             : fn_gwflow を外した再開(構成 N2。developer.md §192.2)で、
#                        蒸発散を地下の貯留 hg から引かず(evap.csv の ev_gw_m3 と
#                        ev_total_m3 が全行 0。地表は乾いている)、Hg の分布が再開の
#                        時刻(Hg0000)から終了(Hg9998)までバイト一致し、正の値を持つ
# =====================================================================
import csv
import filecmp
import math
import os
import struct
import sys

rc = 0


def ng(msg):
    global rc
    print("  NG:", msg)
    rc = 1


def log_rows(d):
    """Log.txt の (時刻 h, S_surf, S_grnd, S_total) の並び。"""
    out = []
    for line in open(os.path.join(d, "Log.txt")):
        p = line.split()
        if len(p) < 5 or ":" not in p[0] or not p[0][0].isdigit():
            continue
        hh, mm, ss = p[0].split(":")
        out.append((float(hh) + float(mm) / 60 + float(ss) / 3600,
                    float(p[2]), float(p[3]), float(p[4])))
    return out


def expected(h1, tau, e, hl):
    """解析解: 時刻 T1 に h1、そこから経過時間 tau [s] の貯留 [m]。"""
    if hl <= 0.0:                          # 抑制なし(あるだけ引く)
        return max(h1 - e * tau, 0.0)
    if h1 > hl:
        t_lin = (h1 - hl) / e              # hl に下がるまでの時間
        if tau <= t_lin:
            return h1 - e * tau
        return hl * math.exp(-e * (tau - t_lin) / hl)
    return h1 * math.exp(-e * tau / hl)


def decay(d, pet, hl, t1):
    e = pet * 1e-3 / 86400.0               # m/s
    rows = [r for r in log_rows(d) if r[0] >= t1 - 1e-9]
    if len(rows) < 3:
        ng(f"{d}: Log.txt has too few rows from {t1} h on")
        return
    ta, h1 = rows[0][0], rows[0][2]
    if rows[0][1] != 0.0:
        ng(f"{d}: surface water remains at {t1} h (S_surf = {rows[0][1]})")
    worst = 0.0
    for t, _, hg, _ in rows[1:]:
        ex = expected(h1, (t - ta) * 3600.0, e, hl)
        worst = max(worst, abs(hg - ex) / h1)
    t, _, hg, _ = rows[-1]
    print(f"  {d}: H1 = {h1:.12f} m at {ta:.2f} h; at {t:.2f} h S_grnd {hg:.12f} m, "
          f"expected {expected(h1, (t - ta) * 3600.0, e, hl):.12f} m; "
          f"max deviation / H1 = {worst:.2e} over {len(rows) - 1} rows")
    if worst > 1e-9:
        ng(f"{d}: the ground storage does not match the analytic solution ({worst:.2e} relative to H1)")


def evbal(d, area):
    rows = list(csv.reader(open(os.path.join(d, "wq.csv"))))
    v = dict(zip(rows[0], (float(x) for x in rows[-1])))
    rain = v["in_rain_g"] / area            # 雨の濃度 1 g/m3 → 体積 m3 → 領域平均の水深 m
    e = list(csv.DictReader(open(os.path.join(d, "evap.csv"))))
    et = float(e[-1]["ev_total_m3"]) / area
    s = log_rows(d)[-1][3]
    rel = abs(s + et - rain) / rain
    print(f"  {d}: final S_total {s:.10f} m + ET {et:.10f} m = {s + et:.10f} m, "
          f"rain total {rain:.10f} m (relative {rel:.2e})")
    if rel > 1e-6:
        ng(f"{d}: total storage + evapotranspiration does not match the total rainfall (relative {rel:.2e})")


def ledger(d):
    rows = list(csv.reader(open(os.path.join(d, "wq.csv"))))
    head = rows[0]
    worst = 0.0
    for r in rows[1:]:
        v = dict(zip(head, (float(x) for x in r)))
        inp = v["in_rain_g"]
        mass = sum(v[c] for c in ("mass_surface_g", "mass_gw_g", "mass_pool_g", "mass_dam_g", "mass_rs_g"))
        if inp > 0:
            worst = max(worst, abs(inp - mass) / inp)
    print(f"  {d}: wq ledger closure, max relative residual {worst:.2e}")
    if worst > 1e-6:
        ng(f"{d}: the water-quality ledger does not close (relative {worst:.2e})")


def nogw(d):
    e = list(csv.DictReader(open(os.path.join(d, "evap.csv"))))
    worst = max(max(abs(float(r["ev_gw_m3"])), abs(float(r["ev_total_m3"]))) for r in e)
    print(f"  {d}: evapotranspiration over {len(e)} records: max |ev_gw_m3|, |ev_total_m3| = {worst:.3e} m3")
    if worst != 0.0:
        ng(f"{d}: evapotranspiration was drawn although groundwater is not computed ({worst:.3e} m3)")
    frames = sorted(f for f in os.listdir(d) if f.startswith("Hg") and f.endswith(".bil"))
    first, last = os.path.join(d, "Hg0000.bil"), os.path.join(d, "Hg9998.bil")
    if not (os.path.exists(first) and os.path.exists(last)):
        ng(f"{d}: Hg0000.bil or Hg9998.bil is missing ({', '.join(frames)})")
        return
    raw = open(first, "rb").read()
    hmax = max(struct.unpack("<%df" % (len(raw) // 4), raw))
    same = [f for f in frames if filecmp.cmp(first, os.path.join(d, f), shallow=False)]
    print(f"  {d}: Hg max {hmax:.6f} m at the restart; {len(same)} of {len(frames)} Hg frames identical "
          f"to Hg0000 ({', '.join(frames)})")
    if hmax <= 0.0:
        ng(f"{d}: the restored Hg has no positive value (the check needs stored groundwater)")
    if len(same) != len(frames):
        ng(f"{d}: Hg changed although groundwater is not computed")


def surface(d):
    wet = max(r[1] for r in log_rows(d))
    if wet > 0.0:
        ng(f"{d}: water on the surface (max S_surf {wet:.3e} m); the premise of this item (S_surf = 0) does not hold")
    rows = list(csv.reader(open(os.path.join(d, "wq.csv"))))
    head = rows[0]
    worst = 0.0
    for r in rows[1:]:
        v = dict(zip(head, (float(x) for x in r)))
        if v["in_rain_g"] > 0:
            worst = max(worst, v["mass_surface_g"] / v["in_rain_g"])
    print(f"  {d}: surface mass left by the rain, max over rows {worst:.2e} of in_rain_g")
    if worst > 1e-6:
        ng(f"{d}: rain mass is left on the dry surface ({worst:.2e} of the rain mass)")


def main(argv):
    if len(argv) < 3:
        print("usage: Check_evapdry.py decay|evbal|ledger|surface|nogw DIR [ARG...]")
        return 2
    mode, d = argv[1], argv[2]
    if mode == "decay":
        decay(d, float(argv[3]), float(argv[4]), float(argv[5]) if len(argv) > 5 else 1.5)
    elif mode == "evbal":
        evbal(d, float(argv[3]))
    elif mode == "ledger":
        ledger(d)
    elif mode == "surface":
        surface(d)
    elif mode == "nogw":
        nogw(d)
    else:
        print("unknown mode", mode)
        return 2
    print(f"evapdry {mode}: {'PASS' if rc == 0 else 'FAIL'}")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
