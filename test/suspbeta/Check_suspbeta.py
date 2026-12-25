#!/usr/bin/env python3
# suspbeta 検定(developer.md §212・§214・§252)
#   沈降の係数を濃度の鉛直分布から求める浮遊砂(f_suspbeta = 1)と、砂粒の粗度(sed_rn)、van Rijn の巻き上げ関数
#   (f_esform = 3)、川の流砂量の式の平衡濃度(f_esform = 4)を確かめる。
#   等流の水路(構成 bp・lo・hi・rn・mix・vr・vm・rv・rvm。水路 A・B・C)で、3 つの水路のそれぞれについて
#     (0) 等流・定常: 判定の区間で水深が等流水深に 1 ± TOL_UNI、最後の 2 つの出力(900 s と 1350 s。rv・rvm は 1200 s と
#         1800 s)の h_s の差が相対 TOL_STEADY 以下
#     (1) 平衡の濃度: J_EQ(rv・rvm は J_EQR)の区間で C = h_s/h が C_eq(τ*_s) F/β に 1 ± TOL_EQ
#         (τ*_s は min(n, n_s) で、β = a/(1 − e^(−a))、a = w_f/(c_k κ u*) の u* は流れの粗度 n で求める。
#         F は混合粒径(mix・vm・rvm)の粒径階 1 の割合、それ以外は 1。C_eq は簡易式か、van Rijn の巻き上げ関数(vr・vm)か、
#         川の流砂量の式の平衡の水深平均の濃度 C_e(V, h)の β 倍(rv・rvm。このとき平衡は C = C_e F で β によらない))
#     (2) 適応(bp): 平衡までの不足が流下方向に減る率が、離散の予測(test/suspend と同じ式に β(u*) を
#         入れたもの)に 1 ± TOL_RATE
#     (3) 平衡の給砂(rn・vr・rv): J_FEED の区間(入口の直後から)で C が C_eq/β に 1 ± TOL_FEED
#   閉じた箱(構成 cons)
#     (4) 保存: |Σh_s + (1−λ)Σ(z−z0)| < TOL_SUM、共動更新 max|(sd−sd0) − (z−z0)| < TOL_SD、巻き上がりあり
#   一様な粗度の池(構成 pool・pmix の組)
#     (5) sed_rn = n_s と fluv_taufac = (n_s/n)² の河床・土層・水深の差が TOL_PAIR 以下で、河床・岸・岩盤が動いた
#   式の値(計算はしない)
#     (6) このファイルの川の流砂量の式が、原著の計算例(PRINTED)の限界流速と流砂量に、印刷の桁で合う
#   式はこのファイルで独立に組む(src の関数は使わない)。設定値は param_*.txt・make_init.py と対で保守する。
#   使い方: Check_suspbeta.py(カレントの save_<構成>/・result_<構成>/ を読む)
import math
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_init as mi  # noqa: E402

GG, KAPPA, SG, PORO, NU = 9.8, 0.4, 1.65, 0.4, 1.0e-6
DT = 0.3
INF = float("inf")
# 平衡濃度の式: 名前、粒径 d (m)、限界無次元掃流力、係数(簡易式の esa、van Rijn の α)
LIN, VR, VM = ("lin", 2.0e-4, 0.05, 1.0e-4), ("vr", 1.0e-4, 0.095, 3.3e-4), ("vr", 1.0e-4, 0.095, 1.65e-4)
RIV, RVM = ("riv", 2.0e-4, None, 0.012), ("riv", 2.0e-4, None, 0.008)      # 川の流砂量の式(限界は流速で決まる)
# 構成: 沈降速度 w_f (m/s)、c_k、砂粒の粗度 n_s、粒径階 1 の割合 F、平衡濃度の式
CFG = {"bp": (0.005, 0.2, INF, 1.0, LIN), "lo": (0.02, 200.0, INF, 1.0, LIN), "hi": (0.002, 0.0022, INF, 1.0, LIN),
       "rn": (0.005, 0.2, 0.018, 1.0, LIN), "mix": (0.005, 0.2, 0.018, 0.4, LIN),
       "vr": (0.005, 0.2, 0.018, 1.0, VR), "vm": (0.005, 0.2, 0.018, 0.4, VM),
       "rv": (0.005, 0.2, INF, 1.0, RIV), "rvm": (0.005, 0.2, 0.018, 0.4, RVM)}
FEED = ("rn", "vr", "rv")                                      # 平衡の給砂の構成
# 原著の計算例(Table 2 の波のない行。h = 5 m・U = 1 m/s・d50 = 0.25 mm、s = 1.65・ρ_s = 2650 kg/m3): α、限界流速 (m/s)、
# 浮遊砂量 (kg/s/m)
PRINTED = ((0.012, 0.38, 0.62), (0.008, 0.38, 0.41))
NAMES = "ABC"
J_EQ, J_UNI, J_FEED = (90, 120), (10, 120), (2, 120)            # 区間(流下方向のセル番号 = 流下距離 m)
J_EQR = (90, 110)                                              # 川の流砂量の式の平衡の区間(流速に敏感なので、出口の水面低下の影響を避ける)
J_ADAPT = ((10, 20), (10, 20), (10, 50))                       # 水路 A・B・C の適応の区間(入口の影響が消えた所から)
TOL_UNI, TOL_STEADY, TOL_EQ, TOL_RATE, TOL_FEED = 1.0e-5, 1.0e-4, 1.0e-5, 1.0e-3, 1.0e-4
TOL_SUM, TOL_SD, TOL_PAIR = 1.0e-9, 1.0e-10, 1.0e-12
PSD = {"pool": 0.05, "pmix": 0.5}                              # 池の土層厚 (m)


def read_rec(f):
    n = struct.unpack("<i", f.read(4))[0]
    p = f.read(n)
    assert struct.unpack("<i", f.read(4))[0] == n, "record marker mismatch"
    return p


def read_state(tag, ny, nx):
    """save_<tag>/state.dat の h, z, hrs, hg, sd, hs(倍精度。ゼロ抑制 RLE。developer.md §7)"""
    out = []
    with open("save_%s/state.dat" % tag, "rb") as f:
        for _ in range(6):
            n, nrun = struct.unpack("<2q", read_rec(f))
            assert n == ny * nx, "unexpected array size %d" % n
            runs = struct.unpack("<%dq" % (2 * nrun), read_rec(f))
            packed = np.frombuffer(read_rec(f), dtype="<f8")
            a, i, k = np.zeros(n), 0, 0
            for r in range(nrun):
                i += runs[2 * r]
                lit = runs[2 * r + 1]
                a[i:i + lit] = packed[k:k + lit]
                i, k = i + lit, k + lit
            out.append(a.reshape(ny, nx))
    return out


def read_bil(tag, name, k):
    a = np.fromfile("result_%s/%s%04d.bil" % (tag, name, k), dtype="<f4")
    return a.reshape(mi.NY, mi.NX).astype(float)


def beta_of(a):
    """濃度の指数分布 c ∝ exp(−a z/h) の、河床の濃度と水深平均濃度の比"""
    return a / -np.expm1(-a)


def ceq_of(taus, wf, law):
    """平衡濃度。簡易式 esa(τ*/τ*c − 1)か、van Rijn ら (2019) の式 (5) の巻き上げ量 E/ρ_s (m/s) を沈降速度で割った値"""
    kind, d, tausc, c = law
    if kind == "lin":
        return c * np.maximum(taus / tausc - 1.0, 0.0)
    dstar = d * (SG * GG / NU ** 2) ** (1.0 / 3.0)
    damp = np.minimum(1.0, 1.0 / taus)                         # 強い流れの減衰 f_D(τ* > 1 で 1/τ*)
    return c * math.sqrt(SG * GG * d) * dstar ** 0.3 * damp * np.maximum(taus / tausc - 1.0, 0.0) ** 1.5 / wf


def jeq(tag):
    """構成 tag の、平衡の濃度を調べる区間"""
    return J_EQR if CFG[tag][4][0] == "riv" else J_EQ


def ucr_river(d, h):
    """川の流砂量の式の限界流速 (m/s): 0.19 d^0.1 log10(2h/d)(d <= 0.5 mm)、8.5 d^0.6 log10(2h/d)(それより粗い砂)"""
    a = 0.19 * d ** 0.1 if d <= 0.5e-3 else 8.5 * d ** 0.6
    return a * np.log10(2.0 * h / d)


def cbar_river(v, h, law):
    """川の流砂量の式の、平衡の水深平均の濃度 C_e = q_s/(V h)。q_s = α V d M^2.4 D*^(-0.6)、M = (V − V_cr)/√(s g d)"""
    _, d, _, alpha = law
    dstar = d * (SG * GG / NU ** 2) ** (1.0 / 3.0)
    m = np.maximum(v - ucr_river(d, h), 0.0) / math.sqrt(SG * GG * d)
    return alpha * d * m ** 2.4 * dstar ** -0.6 / h


def channel(tag, k):
    """構成 tag の水路 k の、流下方向の分布(辞書)"""
    wf, ck, ns, f1, law = CFG[tag]
    i, hn, n = mi.CH[k]
    st = read_state(tag, mi.NY, mi.NX)
    h, hs = st[0][:, i - 1], st[5][:, i - 1]
    v = read_bil(tag, "V", 9998)[:, i - 1]
    hs1, hs2 = read_bil(tag, "Hs", 2)[:, i - 1], read_bil(tag, "Hs", 3)[:, i - 1]
    us = math.sqrt(GG) * n * v / h ** (1.0 / 6.0)              # β の u* は流れの粗度 n で
    a = wf / (ck * KAPPA * us)
    beta = beta_of(a)
    # 巻き上げの τ* は砂粒の粗度で。斜面に沿うせん断の倍率 (1 + S²)^(7/6) を含む(sediment.md §1)
    taus = min(n, ns) ** 2 * v ** 2 / (SG * law[1] * h ** (1.0 / 3.0)) * (1.0 + mi.S ** 2) ** (7.0 / 6.0)
    if law[0] == "riv":
        # 流速で決まる式は、同じ水深で同じせん断になる流速(斜面に沿うせん断の倍率の平方根を掛ける)で評価する
        ceq = beta * cbar_river(v * (1.0 + mi.S ** 2) ** (7.0 / 12.0), h, law) * f1
        lev = v / ucr_river(law[1], h)
    else:
        ceq = ceq_of(taus, wf, law) * f1
        lev = taus
    return dict(h=h, v=v, hs=hs, hs1=hs1, hs2=hs2, hn=hn, n=n, q=mi.Q[k], us=us, a=a, beta=beta,
                lev=lev, lname="V/V_cr" if law[0] == "riv" else "tau*", ceq=ceq, c=hs / h, wf=wf)


def seg(r):
    return slice(r[0] - 1, r[1])


def rates(d, k):
    """適応の区間の減衰率(平均)、離散の予測、連続の解(どれもセルあたり)"""
    j1, j2 = J_ADAPT[k]
    heq = d["hs"][seg(J_EQ)].mean()
    dfc = heq - d["hs"]
    lam = math.log(dfc[j1 - 1] / dfc[j2 - 1]) / (j2 - j1)
    h, be = d["h"][seg((j1, j2))].mean(), d["beta"][seg((j1, j2))].mean()
    b = d["wf"] * be * DT / h
    c = d["q"] * DT / (h * mi.DX)
    kk = b / (2.0 * c * (1.0 - b))
    return lam, -math.log((1.0 - kk) / (1.0 + kk)), d["wf"] * be * mi.DX / d["q"]


NFAIL = 0


def check(ok, msg):
    global NFAIL
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        NFAIL += 1


def check_channels():
    for tag in CFG:
        ds = [channel(tag, k) for k in range(3)]
        rel = lambda x: float(np.abs(x - 1.0).max())           # noqa: E731
        uni = [rel(d["h"][seg(J_UNI)] / d["hn"]) for d in ds]
        std = [rel(d["hs1"][seg(J_UNI)] / d["hs2"][seg(J_UNI)]) for d in ds]
        eq = [rel((d["c"] * d["beta"] / d["ceq"])[seg(jeq(tag))]) for d in ds]
        t2, t3 = (1200, 1800) if CFG[tag][4][0] == "riv" else (900, 1350)
        print("== %s: a = %s, beta = %s" % (tag, ", ".join("%.4g" % d["a"][J_EQ[0]] for d in ds),
                                            ", ".join("%.5g" % d["beta"][J_EQ[0]] for d in ds)))
        check(max(uni) <= TOL_UNI and max(std) <= TOL_STEADY,
              "(0) uniform and steady: max|h/h_n - 1| = %.1e, hs at %d s and %d s differ by %.1e (limits %.0e, %.0e)"
              % (max(uni), t2, t3, max(std), TOL_UNI, TOL_STEADY))
        check(max(eq) <= TOL_EQ,
              "(1) equilibrium: C = C_eq F/beta within %s in channels A, B, C (limit %.0e; %s = %s)"
              % (", ".join("%.1e" % e for e in eq), TOL_EQ, ds[0]["lname"],
                 ", ".join("%.4f" % d["lev"][J_EQ[0]] for d in ds)))
        if tag == "bp":
            for k, d in enumerate(ds):
                lam, ld, lc = rates(d, k)
                check(abs(lam / ld - 1.0) <= TOL_RATE,
                      "(2) adaptation, channel %s: decay rate %.6f per cell, discrete prediction %.6f (ratio %.6f, "
                      "limit 1 +- %.0e; continuous w_f beta dy/q = %.6f)" % (NAMES[k], lam, ld, lam / ld, TOL_RATE, lc))
        if tag in FEED:
            fe = [rel((d["c"] * d["beta"] / d["ceq"])[seg(J_FEED)]) for d in ds]
            check(max(fe) <= TOL_FEED,
                  "(3) equilibrium feed: C = C_eq/beta within %s from cell %d on (limit %.0e)"
                  % (", ".join("%.1e" % e for e in fe), J_FEED[0], TOL_FEED))


def check_cons():
    h, z, _, _, sd, hs = read_state("cons", 101, 101)
    tot = float(hs.sum() + (1.0 - PORO) * z.sum())
    co = float(np.abs((sd - 10.0) - z).max())
    print("== cons")
    check(abs(tot) < TOL_SUM and co < TOL_SD and hs.max() > 1.0e-7,
          "(4) conservation: sum(hs) + (1-lambda) sum(z-z0) = %.1e m*cell (limit %.0e), co-update %.1e m (limit %.0e), "
          "max(hs) = %.2e m (> 1e-7)" % (tot, TOL_SUM, co, TOL_SD, hs.max()))


def pool(tag):
    return read_state(tag, mi.PN, mi.PN)


def check_pairs():
    z0 = np.loadtxt("zpool.txt")
    for p in ("pool", "pmix"):
        a, b = pool(p + "_rn"), pool(p + "_tf")
        diff = max(float(np.abs(a[m] - b[m]).max()) for m in (0, 1, 4))      # h・z・sd
        dz = a[1] - z0
        moved = float(np.abs(dz[z0 < 0.5]).max())
        print("== %s" % p)
        check(diff <= TOL_PAIR and moved > 1.0e-4,
              "(5) sed_rn = n_s equals fluv_taufac = (n_s/n)^2: max difference of h, z and sd = %.1e m (limit %.0e), "
              "max|z-z0| of the floor = %.2e m (> 1e-4)" % (diff, TOL_PAIR, moved))
        if p == "pool":
            bank = float(-dz[z0 > 0.5].min())
            rock = float(np.abs((a[4] - PSD[p]) - dz).max())
            check(bank > 1.0e-3 and rock > 1.0e-6,
                  "(5) the same run moved the bank (%.2e m > 1e-3) and abraded the rock (%.2e m > 1e-6)" % (bank, rock))


def check_printed():
    print("== printed example of the river transport formula (h = 5 m, U = 1 m/s, d50 = 0.25 mm)")
    for alpha, uc, qs in PRINTED:
        law = ("riv", 0.25e-3, None, alpha)
        u, q = float(ucr_river(law[1], 5.0)), float(cbar_river(1.0, 5.0, law)) * 1.0 * 5.0 * 2650.0
        check(abs(u - uc) <= 0.005 and abs(q - qs) <= 0.005,
              "(6) alpha = %.3f: critical velocity %.4f m/s (printed %.2f), suspended load %.4f kg/s/m (printed %.2f)"
              % (alpha, u, uc, q, qs))


if __name__ == "__main__":
    check_channels()
    check_cons()
    check_pairs()
    check_printed()
    print("=== Check_suspbeta.py: %s ===" % ("PASS" if NFAIL == 0 else "FAIL (%d)" % NFAIL))
    sys.exit(1 if NFAIL else 0)
