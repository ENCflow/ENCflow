#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# nhcurrent: 一様流の上を進む線形の波の波数と、時間刻みによる振幅の変化を、理論と比べる検定(developer.md §165)
#   使い方: Check_nhcurrent.py    (事前に ./Run_theory.sh か、./encflow で param.txt・param_0.txt・param_c.txt・
#                                   param_h.txt・param_hc.txt・param_dt.txt・param_c_dt.txt・param_hc_dt.txt・
#                                   param_adv.txt・param_c_adv.txt・param_c_adv_dt.txt・param_tc.txt・
#                                   param_c_tc.txt・param_tc_dt.txt・param_c_tc_dt.txt を回しておく。numpy を使う)
#   読むもの: result/(順流・非静水圧)、result_0/(静水・非静水圧)、result_c/(逆流・非静水圧)、
#             result_h/(順流・静水圧)、result_hc/(逆流・静水圧)、時間刻みを半分にした result_dt/・
#             result_c_dt/・result_hc_dt/、鉛直加速度の移流項つき(f_nh_advection = 1)の result_adv/(順流)・
#             result_c_adv/(逆流)・result_c_adv_dt/(逆流、時間刻み半分)、時間中心(f_time_center = 1)の
#             result_tc/(順流)・result_c_tc/(逆流)・その時間刻み半分の result_tc_dt/・result_c_tc_dt/ の
#             プローブ 41 点
#
#   (1) 測った波数 k_meas(41 点の複素振幅の位相の傾き。Current.py)を、その構成の分散関係の波数 k_th と比べる。
#       非静水圧はスキームの式 (ω − U0 k)(ω(1 + βΛ) − U0 k) = gHΛ、静水圧は (ω − U0 k)² = gHΛ(Λ は ENC の半離散の
#       固有値)。実測は順流 −0.10%・静水 +0.02%・逆流 −0.71%、静水圧の順流 −0.09%・逆流 −0.20%(README の表)。
#       許容はそれに余裕を足した ±0.5%(逆流の非静水圧だけ ±1.5%。波長がセル 20 個と短く、40 m 進む間に振幅が
#       半分以下に減る)
#   (2) 鉛直加速度の移流の分を省いていること: 流れに乗った座標の 1 層の式 (ω − U0 k)²(1 + βΛ) = gHΛ の波数 k_gal
#       からのずれ (k_meas − k_gal) が、スキームの式が予測するずれ (k_th − k_gal) の 0.75〜1.25 倍にあること
#       (実測は順流 0.92 倍・逆流 1.13 倍。移流の分が入っていれば 0 倍)
#   (3) 時間刻みに比例する振幅の変化: 進む向きに 40 m での振幅の倍率 A40 を、時間刻み Δt = 0.02 s と半分の 0.01 s の
#       計算で測り、その比 A40(Δt/2)/A40(Δt) を、線形解析の式(Current.py の dt_change)の比と比べる。摩擦と移流
#       スキームの数値拡散による減衰は 2 つの計算に同じだけ入るので、比には時間刻みの分だけが残る。実測の差は
#       順流の非静水圧 +0.04%・逆流の非静水圧 −0.74%・逆流の静水圧 −1.53%、移流項つきの逆流 −1.23%。許容は ±3%
#   (4) 鉛直加速度の移流項(f_nh_advection = 1)が、省いていた分を入れること: 移流項つきの計算の波数を、移流項つきの
#       スキームの式 (ω − U0 k)(ω(1 + βΛ) − U0 k − βΛ U0 k_s) = gHΛ(k_s = sin(kΔx)/Δx。Δx → 0 で流れに乗った座標の
#       式)と比べる。実測は順流 −0.07%・逆流 −1.03%、許容は (1) と同じ ±0.5%・±1.5%。さらに、移流項の有無による
#       測った波数の差 (k_adv − k_off) が、2 つの式の波数の差の 0.85〜1.15 倍にあること(実測は順流 0.98 倍・逆流
#       0.93 倍。2 つの計算に共通の離散化の誤差は、差を取ると消える)
#   (5) 時間中心(f_time_center = 1。developer.md §166)で、振幅の変化が時間刻みに比例しなくなること: 時間中心の
#       計算の A40 を Δt = 0.02 s と 0.01 s で測り、その比 A40(Δt/2)/A40(Δt) が 1 ± 1% にあること(実測は順流
#       −0.01%・逆流 +0.09%。時間中心なしの同じ構成では −7.3%・+20.9%)。さらに、時間中心の A40(Δt = 0.02 s)が、
#       時間中心なしの 2 つの計算から時間刻み 0 へ外挿した値 A40(Δt/2)²/A40(Δt)(Current.py の dt0)に ±1% で
#       合うこと(実測は順流 +0.02%・逆流 −0.02%)。波数は (1)・(2) と同じ式・同じ許容で比べる(時間中心は、波数を
#       変えない。実測は順流 −0.12%・逆流 −0.62%)
#   振幅の変化そのもの(進む向きに 40 m)は表に出すだけで、判定しない。構成は param*.txt・Current.py と対で保守する。
import os
import sys

import Current as cur

K_TOL = {"result": 0.005, "result_0": 0.005, "result_c": 0.015, "result_h": 0.005, "result_hc": 0.005,
         "result_adv": 0.005, "result_c_adv": 0.015, "result_tc": 0.005, "result_c_tc": 0.015}
SHIFT = (0.75, 1.25)            # (2) の比の範囲
DT_TOL = 0.03                   # (3) の比の許容
ADV_PAIRS = {"result_adv": "result", "result_c_adv": "result_c"}     # (4) 移流項つきの構成: 移流項なしの同じ構成
ADV_SHIFT = (0.85, 1.15)        # (4) の比の範囲
TC_TOL = 0.01                   # (5) の 2 つの比の許容
LABEL = {"result": "following current, NH", "result_0": "still water, NH", "result_c": "opposing current, NH",
         "result_h": "following current, hydrostatic", "result_hc": "opposing current, hydrostatic",
         "result_adv": "following current, NH + advective terms", "result_c_adv": "opposing current, NH + advective terms",
         "result_tc": "following current, NH, time-centered", "result_c_tc": "opposing current, NH, time-centered"}


def amp40(here, name):
    """進む向きに 40 m での振幅の倍率(1 + 変化)。結果がなければ None"""
    rdir = os.path.join(here, name)
    if not os.path.isdir(os.path.join(rdir, "probes")):
        return None
    u0, sgn, t1, t2, _ = cur.CASES[name]
    return 1.0 + cur.analyze(rdir, u0, sgn, t1, t2)[3]


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    nfail = 0

    def check(ok, msg):
        nonlocal nfail
        print(("  ok   " if ok else "  FAIL ") + msg)
        if not ok:
            nfail += 1

    print("== nhcurrent: wavenumber of a linear wave on a uniform current against the dispersion relations")
    kmeas = {}
    for name in K_TOL:
        rdir = os.path.join(here, name)
        if not os.path.isdir(os.path.join(rdir, "probes")):
            check(False, f"{LABEL[name]}: {name}/probes not found (run ./Run_theory.sh)")
            continue
        u0, sgn, t1, t2, model = cur.CASES[name]
        x, km, amp, chg = cur.analyze(rdir, u0, sgn, t1, t2)
        kth = {m: abs(cur.solve_k(u0, sgn, m)) for m in cur.ALL_MODELS}
        kmeas[name] = km
        dev = km / kth[model] - 1.0
        check(abs(dev) <= K_TOL[name],
              f"{LABEL[name]}: k = {km:.4f} /m, {model} relation {kth[model]:.4f} /m "
              f"({dev * 100:+.2f}%, limit +-{K_TOL[name] * 100:g}%); amplitude change over 40 m {chg * 100:+.1f}%")
        if model == "nh" and u0 != 0.0:
            r = (km - kth["nh_gal"]) / (kth["nh"] - kth["nh_gal"])
            check(SHIFT[0] <= r <= SHIFT[1],
                  f"{LABEL[name]}: shift from the relation in the frame moving with the flow "
                  f"({kth['nh_gal']:.4f} /m) is {r:.2f} of the shift the scheme predicts "
                  f"(limit {SHIFT[0]:g}-{SHIFT[1]:g})")
    print("== nhcurrent: effect of the advective terms of the vertical acceleration (f_nh_advection = 1) on the wavenumber")
    for name, base in ADV_PAIRS.items():
        if name not in kmeas or base not in kmeas:
            check(False, f"{LABEL[name]}: {name}/probes or {base}/probes not found (run ./Run_theory.sh)")
            continue
        u0, sgn = cur.CASES[name][:2]
        k_adv, k_off = abs(cur.solve_k(u0, sgn, "nh_adv")), abs(cur.solve_k(u0, sgn, "nh"))
        r = (kmeas[name] - kmeas[base]) / (k_adv - k_off)
        check(ADV_SHIFT[0] <= r <= ADV_SHIFT[1],
              f"{LABEL[name]}: measured wavenumber changes by {kmeas[name] - kmeas[base]:+.4f} /m with the terms "
              f"({kmeas[base]:.4f} -> {kmeas[name]:.4f}), {r:.2f} of the difference of the two relations "
              f"({k_off:.4f} -> {k_adv:.4f}; limit {ADV_SHIFT[0]:g}-{ADV_SHIFT[1]:g})")
    print("== nhcurrent: change of the amplitude with the time step against the linear analysis of the time stepping")
    for name, half in cur.DT_PAIRS.items():
        a1, a2 = amp40(here, name), amp40(here, half)
        if a1 is None or a2 is None:
            check(False, f"{LABEL[name]}: {name}/probes or {half}/probes not found (run ./Run_theory.sh)")
            continue
        u0, sgn, _, _, model = cur.CASES[name]
        th1, th2 = cur.dt_change(u0, sgn, model, cur.DT), cur.dt_change(u0, sgn, model, cur.DT / 2)
        dev = (a2 / a1) / (th2 / th1) - 1.0
        check(abs(dev) <= DT_TOL,
              f"{LABEL[name]}: amplitude factor over {cur.DIST:g} m {a1:.3f} (dt {cur.DT:g} s) -> {a2:.3f} (dt {cur.DT / 2:g} s), "
              f"ratio {a2 / a1:.4f}; time stepping alone {th1:.3f} -> {th2:.3f}, ratio {th2 / th1:.4f} "
              f"({dev * 100:+.2f}%, limit +-{DT_TOL * 100:g}%)")
    print("== nhcurrent: with the time centering (f_time_center = 1) the amplitude no longer changes with the time step")
    for name, (half, base, base_half) in cur.TC_PAIRS.items():
        a1, a2, b1, b2 = (amp40(here, n) for n in (name, half, base, base_half))
        if None in (a1, a2, b1, b2):
            check(False, f"{LABEL[name]}: probes of {name}, {half}, {base} or {base_half} not found (run ./Run_theory.sh)")
            continue
        dev = a2 / a1 - 1.0
        check(abs(dev) <= TC_TOL,
              f"{LABEL[name]}: amplitude factor over {cur.DIST:g} m {a1:.4f} (dt {cur.DT:g} s) -> {a2:.4f} (dt {cur.DT / 2:g} s), "
              f"ratio {a2 / a1:.4f} ({dev * 100:+.2f}%, limit +-{TC_TOL * 100:g}%; without the time centering "
              f"{b1:.4f} -> {b2:.4f}, ratio {b2 / b1:.4f})")
        a0 = cur.dt0(b1, b2)
        dev = a1 / a0 - 1.0
        check(abs(dev) <= TC_TOL,
              f"{LABEL[name]}: amplitude factor {a1:.4f} (dt {cur.DT:g} s) against the runs without the time centering "
              f"extrapolated to dt = 0, {a0:.4f} ({dev * 100:+.2f}%, limit +-{TC_TOL * 100:g}%)")
    print("nhcurrent theory check: " + ("PASS" if nfail == 0 else f"FAIL ({nfail})"))
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main())
