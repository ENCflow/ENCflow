#!/usr/bin/env python3
# =====================================================================
# gwwidth: 地下⇔地表の水の受け渡しの体積換算(サブグリッド河道幅のセル。
# developer.md §26.1)の reference 非依存検定
#   conserve DIR      : 閉領域なので、雨が止んだ後(1.5 時間以降)の総水量 S_total が
#                       一定(相対 1e-10。Log.txt は f_disp_debug=1 の全有効桁)。
#                       修正前は湧出で水が減り(param.txt)、管路への流入で水が
#                       増えた(param_gwc.txt)
#   match DIR1 DIR2   : 最終の総水量が等しい(河道幅あり・なし、ため池あり・なし。どちらの組も
#                       雨の総量は同じで、ため池の組は蒸発散の総量も同じ。§218)
#   conc DIR [K]      : 濃度が、水深 1 mm(乾湿の閾値 dd の既定。dd 以下のセルは C = 0 と
#                       出力される)を超える全セルで 1 mg/L ± 1e-5(雨・噴出の
#                       濃度。湧出の水が縮むと 1/wfrac 倍 = 中ほどのセルで 5・端のセルで
#                       10 になる)。K を省くと全ての分布(最大値の 9999 を除く)で調べる。
#                       雨の物質は浸透より前に入り、側方流はそのステップにしみ込んだ物質も
#                       運ぶので(developer.md §30.13)、既定のビルドではずれは 0。±1e-5 は
#                       ほかのビルドの丸めの差に余裕を残す幅
#   rain DIR AREA     : 最終の総水量が雨の総量に等しい(雨の濃度 1 mg/L なので、台帳の
#                       in_rain_g [g] = 雨の体積 [m3]。AREA = 有効セルの総面積 m2。相対
#                       1e-6 = es15.7 の出力精度相当)。修正前の管路層の構成は流入で
#                       水が 3.6 % 増えた
#   ledger DIR        : 水質の台帳が閉じる(閉領域: 入力 − 管路側への除去 = 現在の質量。
#                       相対 1e-6 = es15.7 の出力精度相当)
#   evap DIR AREA PET [T0] : 時刻 T0 時間(既定 0.5)以降の蒸発散の増分(evap.csv の
#                        ev_total_m3)が PET [mm/day] × AREA × 経過時間 に等しい(相対
#                        1e-6 = es15.7 の出力精度相当)。param_evap.txt・param_pond.txt は助走の後は全セルに
#                        水が十分ある構成で、要求はすべて満たされるはず(§27.1。修正前は
#                        河道に水がある間、河道セルの水面の外の部分が蒸発せず、総量が
#                        足りなかった)。T0 は、雨の降り始めに河道セルの地下がまだ空で
#                        要求を満たせない数ステップを除くため
#   evbal DIR AREA     : 最終の総水量 + 蒸発散の総量 = 雨の総量(雨の濃度 1 mg/L
#                        なので台帳の in_rain_g [g] = 雨の体積 [m3]。相対 1e-6)
# =====================================================================
import csv
import os
import sys

import numpy as np

NX, NY = 12, 8
rc = 0


def ng(msg):
    global rc
    print("  NG:", msg)
    rc = 1


def log_rows(d):
    """Log.txt の (時刻 h, S_total) の並び。"""
    out = []
    for line in open(os.path.join(d, "Log.txt")):
        p = line.split()
        if len(p) < 5 or ":" not in p[0] or not p[0][0].isdigit():
            continue
        hh, mm, ss = p[0].split(":")
        out.append((float(hh) + float(mm) / 60 + float(ss) / 3600, float(p[4])))
    return out


def conserve(d):
    rows = [r for r in log_rows(d) if r[0] >= 1.5]
    if len(rows) < 3:
        ng(f"{d}: too few rows at 1.5 h or later in Log.txt")
        return
    s0 = rows[0][1]
    dev = max(abs(s - s0) for _, s in rows) / s0
    print(f"  {d}: S_total after the rain = {s0:.14f} m, max relative deviation {dev:.2e}")
    if dev > 1e-10:
        ng(f"{d}: the total water after the rain is not constant (relative {dev:.2e})")


def match(d1, d2):
    s1 = log_rows(d1)[-1][1]
    s2 = log_rows(d2)[-1][1]
    rel = abs(s1 - s2) / s2
    print(f"  final S_total: {d1} {s1:.14f}  {d2} {s2:.14f}  (relative {rel:.2e})")
    if rel > 1e-10:
        ng(f"the final total water of {d1} does not match that of {d2} (relative {rel:.2e})")


CTOL = 1e-5     # 濃度の 1 mg/L からのずれの許容(項目 4)


def frames(d):
    """C と H がそろう分布の番号(最大値の 9999 を除く)。"""
    ks = []
    for f in sorted(os.listdir(d)):
        if f.startswith("C") and f.endswith(".bil") and f[1:5].isdigit():
            k = int(f[1:5])
            if k != 9999 and os.path.exists(os.path.join(d, f"H{k:04d}.bil")):
                ks.append(k)
    return ks


def conc_dev(d, k):
    """分布 K の水深 1 mm を超えるセルの (セル数, 最小, 最大, |C − 1| の最大)。"""
    c = np.fromfile(os.path.join(d, f"C{k:04d}.bil"), "<f4").reshape(NY, NX).astype(float)
    h = np.fromfile(os.path.join(d, f"H{k:04d}.bil"), "<f4").reshape(NY, NX)
    wet = h > 1e-3
    if not wet.any():
        return 0, None, None, 0.0
    return int(wet.sum()), float(c[wet].min()), float(c[wet].max()), float(np.abs(c[wet] - 1.0).max())


def conc(d, k=None):
    ks = frames(d) if k is None else [k]
    n, cells, lo, hi, dev = 0, 0, np.inf, -np.inf, 0.0
    for kk in ks:
        nw, a, b, e = conc_dev(d, kk)
        if nw == 0:
            continue
        n, cells = n + 1, cells + nw
        lo, hi, dev = min(lo, a), max(hi, b), max(dev, e)
    if n == 0:
        ng(f"{d}: no output frame has wet cells")
        return
    what = f"frame {k}" if k is not None else f"{n} frames"
    print(f"  {d}: concentration on {cells} wet cells ({what}): {lo:.7f} .. {hi:.7f} mg/L, max |C - 1| {dev:.1e}")
    if dev > CTOL:
        ng(f"{d}: the concentration deviates from 1 mg/L ({lo:.7f} .. {hi:.7f})")


def rain(d, area):
    rows = list(csv.reader(open(os.path.join(d, "wq.csv"))))
    v = dict(zip(rows[0], (float(x) for x in rows[-1])))
    expect = v["in_rain_g"] / area          # 雨の濃度 1 g/m3 → 体積 m3 → 領域平均の水深 m
    s = log_rows(d)[-1][1]
    rel = abs(s - expect) / expect
    print(f"  {d}: final S_total {s:.12f} m, rain total {expect:.12f} m (relative {rel:.2e})")
    if rel > 1e-6:
        ng(f"{d}: the final total water does not match the rain total (relative {rel:.2e})")


def ledger(d):
    rows = list(csv.reader(open(os.path.join(d, "wq.csv"))))
    head = rows[0]
    worst = 0.0
    for r in rows[1:]:
        v = dict(zip(head, (float(x) for x in r)))
        inp = v["in_rain_g"] + v["in_gwc_g"]
        mass = sum(v[c] for c in ("mass_surface_g", "mass_gw_g", "mass_pool_g", "mass_dam_g", "mass_rs_g"))
        res = inp - v["to_gwc_g"] - mass
        if inp > 0:
            worst = max(worst, abs(res) / inp)
    print(f"  {d}: wq ledger closure, max relative residual {worst:.2e}")
    if worst > 1e-6:
        ng(f"{d}: the water-quality ledger does not close (relative {worst:.2e})")


def evap_rows(d):
    """evap.csv の (時刻 s, 蒸発散の総量 m3) の並び。"""
    out = []
    for r in csv.DictReader(open(os.path.join(d, "evap.csv"))):
        out.append((float(r["time_s"]), float(r["ev_total_m3"])))
    return out


def evap(d, area, pet, t0):
    rate = pet * 1e-3 / 86400.0 * area      # m3/s(要求がすべて満たされるときの蒸発散)
    rows = [r for r in evap_rows(d) if r[0] >= t0 * 3600.0 - 1e-6]
    if len(rows) < 3:
        ng(f"{d}: too few records at {t0} h or later in evap.csv")
        return
    ta, va = rows[0]
    worst = 0.0
    for t, v in rows[1:]:
        expect = rate * (t - ta)
        worst = max(worst, abs((v - va) - expect) / expect)
    t, v = rows[-1]
    print(f"  {d}: ET from {ta/3600:.2f} h to {t/3600:.2f} h = {v - va:.6e} m3 "
          f"(PET x area x time {rate*(t - ta):.6e}), max relative deviation {worst:.2e} "
          f"over {len(rows) - 1} records")
    if worst > 1e-6:
        ng(f"{d}: the evapotranspiration does not match PET × area × time (relative {worst:.2e})")


def evbal(d, area):
    rows = list(csv.reader(open(os.path.join(d, "wq.csv"))))
    v = dict(zip(rows[0], (float(x) for x in rows[-1])))
    rain = v["in_rain_g"] / area            # 雨の濃度 1 g/m3 → 体積 m3 → 領域平均の水深 m
    et = evap_rows(d)[-1][1] / area
    s = log_rows(d)[-1][1]
    rel = abs(s + et - rain) / rain
    print(f"  {d}: final S_total {s:.10f} m + ET {et:.10f} m = {s + et:.10f} m, "
          f"rain total {rain:.10f} m (relative {rel:.2e})")
    if rel > 1e-6:
        ng(f"{d}: total water + evapotranspiration does not match the rain total (relative {rel:.2e})")


def main(argv):
    if len(argv) < 2:
        print("usage: Check_gwwidth.py conserve DIR | match DIR1 DIR2 | conc DIR [K] | rain DIR AREA | ledger DIR |\n"
              "                        evap DIR AREA PET [T0] | evbal DIR AREA   (each mode: see the header comments)")
        return 2
    mode = argv[1]
    if mode == "conserve":
        conserve(argv[2])
    elif mode == "match":
        match(argv[2], argv[3])
    elif mode == "conc":
        conc(argv[2], int(argv[3]) if len(argv) > 3 else None)
    elif mode == "rain":
        rain(argv[2], float(argv[3]))
    elif mode == "ledger":
        ledger(argv[2])
    elif mode == "evap":
        evap(argv[2], float(argv[3]), float(argv[4]), float(argv[5]) if len(argv) > 5 else 0.5)
    elif mode == "evbal":
        evbal(argv[2], float(argv[3]))
    else:
        print("unknown mode", mode)
        return 2
    print(f"gwwidth {mode}: {'PASS' if rc == 0 else 'FAIL'}")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
