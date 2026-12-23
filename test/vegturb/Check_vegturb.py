#!/usr/bin/env python3
# vegturb 検定(developer.md §208)
#   幹の後流の乱れが砂に足すせん断(fn_vegturb: u*² + c_t U²)が、浮遊砂と掃流砂の式に正しく入っていることを確かめる。
#   等流の水路 A・B・C(A は木なし)
#     (0) 流れが等流(水深・流速が理論値に 1 ± TOL_UNI)で、h_s が定常(2 つの時刻の差が相対 TOL_STEADY 以下)
#     (1) 浮遊砂の平衡の濃度(ik・vr・mx): h_s/h が C_eq(τ*) F/β に 1 ± TOL_EQ。τ* は粗度の分(粗度 min(n, n_s))と
#         c_t の分 c_t U²/(s g d) の和。ik は木の手前(c_t = 0)と木の中の両方、vr・mx は木の中
#     (2) 掃流砂(bl・mb): 最後の 1 回の更新の河床の変化が、そのときの水深・流速から式で組んだ辺の流砂量(南端の
#         開いた面を含む)の収支に、最大の変化の TOL_QB 以内。辺の c_t は両側のセルの平均
#   四方が壁の池
#     (3) 全部の向きの辺(box): (2) と同じ比べ方。段を上る辺の頭打ち(粗度の分・c_t の分)が効いた辺があること
#     (4) 保存(cons): |Σh_s + (1−λ)Σ(z−z0)| < TOL_SUM、共動更新 max|(sd−sd0) − (z−z0)| < TOL_SD、巻き上がりと掃流あり
#   式はこのファイルで独立に組む(src の関数は使わない)。設定値は param_*.txt・make_init.py と対で保守する。
#   使い方: Check_vegturb.py(カレントの save_<構成>/・result_<構成>/ を読む)
import math
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_init as mi  # noqa: E402

GG, KAPPA, SG, PORO, NU = 9.8, 0.4, 1.65, 0.4, 1.0e-6
NS = 0.012                                                     # 砂粒の粗度 sed_rn
NAMES = "ABC"
OPEN, WOOD = (18, 28), (55, 65)                                # 判定の区間(行): 木の手前、木の中
SAND = {"ik": (2.0e-4, 0.02), "mx": (2.0e-4, 0.02), "vr": (3.0e-4, 0.04)}   # 浮遊砂の粒径 (m)、沈降速度 (m/s)
TOL_UNI, TOL_STEADY, TOL_EQ, TOL_QB = 1.0e-5, 1.0e-5, 2.0e-5, 1.0e-5
TOL_SUM, TOL_SD = 1.0e-10, 1.0e-12
NFAIL = 0


def check(ok, msg):
    global NFAIL
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        NFAIL += 1


def read_rec(f):
    n = struct.unpack("<i", f.read(4))[0]
    p = f.read(n)
    assert struct.unpack("<i", f.read(4))[0] == n, "record marker mismatch"
    return p


def state(tag, ny, nx):
    """save_<tag>/state.dat の h, z, hrs, hg, sd, hs(倍精度。ゼロ抑制 RLE。developer.md §7)を辞書で返す"""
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
    return dict(h=out[0], z=out[1], sd=out[4], hs=out[5])


def bil(tag, name, ny, nx):
    return np.fromfile("result_%s/%s.bil" % (tag, name), dtype="<f4").reshape(ny, nx).astype(float)


def bed_gradient(z, dx):
    """セルの地盤の勾配: 両隣との差の minmod(符号が同じなら小さい方、違えば 0)。端は片側の差分"""
    out = []
    for ax in (1, 0):
        d = np.diff(z, axis=ax) / dx
        lo, hi = np.concatenate((d.take([0], ax), d), ax), np.concatenate((d, d.take([-1], ax)), ax)
        out.append(np.where(lo * hi > 0.0, np.sign(lo) * np.minimum(np.abs(lo), np.abs(hi)), 0.0))
    return out


def slope_factor(gx, gy, u, v):
    """斜面に沿うせん断の倍率(sediment.md §1): (1 + (V̂·∇z)²)(1 + |∇z|²)^(1/6)。粗度の分と c_t の分の両方に掛かる"""
    vv2 = u ** 2 + v ** 2
    along = np.where(vv2 > 0.0, (u * gx + v * gy) ** 2 / np.maximum(vv2, 1e-300), 0.0)
    return (1.0 + along) * (1.0 + gx ** 2 + gy ** 2) ** (1.0 / 6.0)


def theta_friction(v, h):
    """無次元掃流力 × 粒径のうち、粗度の分(粗度は砂粒の n_s = min(n, n_s)。マニングのせん断)"""
    return NS ** 2 * v ** 2 / (SG * h ** (1.0 / 3.0))


def theta_wakes(ct, v):
    """無次元掃流力 × 粒径のうち、幹の後流の乱れの分 c_t U²/(s g)"""
    return ct * v ** 2 / (SG * GG)


def ceq_itakura(taus, d, wf):
    """板倉・岸の平衡濃度(sediment.md §3): K = 0.008、α* = 0.14、B* = 0.143、1/η0 = 2"""
    us = np.sqrt(taus * SG * GG * d)
    a = 0.143 / taus - 2.0
    tail = np.array([math.erfc(float(x)) for x in a])
    om = taus / 0.143 * np.exp(-a ** 2) / (math.sqrt(math.pi) * tail) + 2.0 * taus / 0.143 - 1.0
    return np.maximum(0.008 * (0.14 / (SG + 1.0) * (SG * GG * d / us) * om - wf) / wf, 0.0)


def ceq_vanrijn(taus, d, wf):
    """van Rijn ら (2019) の式 (5) の巻き上げ量(係数 3.3e-4、τ*c = 0.05)を沈降速度で割った値"""
    dstar = d * (SG * GG / NU ** 2) ** (1.0 / 3.0)
    return (3.3e-4 * math.sqrt(SG * GG * d) * dstar ** 0.3 * np.minimum(1.0, 1.0 / taus)
            * np.maximum(taus / 0.05 - 1.0, 0.0) ** 1.5 / wf)


def beta_of(v, h, wf):
    """沈降の係数 β = a/(1 − e^(−a))、a = w_f/(c_k κ u*)。u* は流れの粗度 n だけで(幹の乱れの混合は数えない)"""
    a = wf / (0.2 * KAPPA * math.sqrt(GG) * mi.N * v / h ** (1.0 / 6.0))
    return a / -np.expm1(-a)


def qb_am(t, tc, d):
    """芦田・道上の平衡流砂量 (m²/s)"""
    r = np.minimum(tc / np.maximum(t, 1e-300), 1.0)
    return 17.0 * t ** 1.5 * (1.0 - r) * (1.0 - np.sqrt(r)) * math.sqrt(SG * GG * d ** 3)


def qb_mpm(t, tc, d):
    """Meyer-Peter と Müller の平衡流砂量 (m²/s)"""
    return 8.0 * np.maximum(t - tc, 0.0) ** 1.5 * math.sqrt(SG * GG * d ** 3)


def hiding(r):
    """修正 Egiazaroff の遮蔽係数(芦田・道上 1972 式 (31))"""
    return 0.85 / r if r < 0.4 else (math.log10(19.0) / math.log10(19.0 * r)) ** 2


def rel(x, y):
    return float(np.abs(np.asarray(x) / np.asarray(y) - 1.0).max())


def seg(r):
    return slice(r[0] - 1, r[1])


def check_susp():
    fs = (1.0 + mi.S ** 2) ** (7.0 / 6.0)
    for tag, vref, places in (("ik", [mi.VN] * 3, ((OPEN, "upstream of the trees"), (WOOD, "in the trees"))),
                              ("vr", mi.VD, ((WOOD, "in the trees"),)), ("mx", [mi.VN] * 3, ((WOOD, "in the trees"),))):
        d, wf = SAND[tag]
        st, v = state(tag, mi.NY, mi.NX), bil(tag, "V9998", mi.NY, mi.NX)
        hs1, hs2 = bil(tag, "Hs0001", mi.NY, mi.NX), bil(tag, "Hs0002", mi.NY, mi.NX)
        print("== %s" % tag)
        for r, name in places:
            err, uni, std, ts = [], [], [], []
            for k, i in enumerate(mi.COLS):
                h, u = st["h"][seg(r), i - 1], v[seg(r), i - 1]
                a = theta_friction(u, h) / d * fs
                b = theta_wakes(mi.CT[k] if r is WOOD else 0.0, u) / d * fs
                if tag == "vr":
                    c = ceq_vanrijn(a + b, d, wf) / beta_of(u, h, wf)
                else:
                    c = ceq_itakura(a + b, d, wf) * (0.4 if tag == "mx" else 1.0)
                err.append(rel(st["hs"][seg(r), i - 1] / h, c))
                uni.append(max(rel(h, mi.H), rel(u, vref[k])))
                std.append(rel(hs1[seg(r), i - 1], hs2[seg(r), i - 1]))
                ts.append("%.3f + %.3f" % (a.mean(), b.mean()))
            check(max(std) <= TOL_STEADY and max(uni) <= TOL_UNI,
                  "(0) %s: uniform flow within %.1e (limit %.0e), steady within %.1e (limit %.0e)"
                  % (name, max(uni), TOL_UNI, max(std), TOL_STEADY))
            check(max(err) <= TOL_EQ, "(1) %s: C = C_eq F/beta within %s in channels A, B, C (limit %.0e; tau* = %s)"
                  % (name, ", ".join("%.1e" % e for e in err), TOL_EQ, ", ".join(ts)))


def channel_transport(tag, k):
    """bl・mb の水路 k の、辺 0(北端。給砂なし)〜 NY(南端の開いた面)の流砂量 (m²/s)"""
    st, v = state(tag, mi.NY, mi.NX), bil(tag, "V9998", mi.NY, mi.NX)
    i = mi.COLS[k] - 1
    h, u = st["h"][:, i], v[:, i]
    ct = np.where(np.arange(mi.NY) >= mi.NOPEN, mi.CT[k], 0.0)
    mean = lambda a: np.append((a[:-1] + a[1:]) / 2.0, a[-1])  # noqa: E731  # 辺 1〜NY(南端の面はセルの値)
    th = (theta_friction(mean(u), mean(h)) + theta_wakes(mean(ct), mean(u))) * (1.0 + mi.S ** 2) ** (7.0 / 6.0)
    if tag == "bl":
        q = qb_am(th / 5.0e-4, 0.05, 5.0e-4)
    else:
        dm = 0.4 * 5.0e-4 + 0.6 * 5.0e-3
        q = sum(fr * qb_am(th / d, 0.05 * hiding(d / dm), d) for fr, d in ((0.4, 5.0e-4), (0.6, 5.0e-3)))
    return np.append(0.0, q)


def check_bedload():
    z0 = np.loadtxt("zinit.txt")
    fac = 7200.0 * 1.0e-5 / ((1.0 - PORO) * mi.DX)             # 流砂量 (m²/s) → 1 回の更新の河床の変化 (m)
    for tag in ("bl", "mb"):
        st = state(tag, mi.NY, mi.NX)
        print("== %s" % tag)
        err, tx = [], []
        for k, i in enumerate(mi.COLS):
            q = channel_transport(tag, k)
            dz = (st["z"] - z0)[:, i - 1]
            err.append(float(np.abs(dz + np.diff(q) * fac).max() / np.abs(dz).max()))
            tx.append("%.2e" % q[70])
        check(max(err) <= TOL_QB,
              "(2) bed change of one update = balance of the edge transports within %s of its maximum in channels A, B, C "
              "(limit %.0e); q_b = %.2e m2/s upstream of the trees, %s in them"
              % (", ".join("%.1e" % e for e in err), TOL_QB, q[20], ", ".join(tx)))


def box_error():
    """box の河床の変化と、辺の流砂量の収支との差(最大の変化に対する比)・最大の変化・運んだ辺の数・頭打ちの辺の数"""
    n, dx = mi.BN, mi.BDX
    st = state("box", n, n)
    u, v, vv = (bil("box", s + "9998", n, n) for s in ("u", "v", "V"))
    z0, ct, h = np.loadtxt("zbox.txt"), np.loadtxt("ctbox.txt"), st["h"]
    sf = slope_factor(*bed_gradient(z0, dx), u, v)
    fac = 4.0 * 0.01 / ((1.0 - PORO) * dx * dx)                # 辺の流砂量 (m³/s) → 1 回の更新の河床の変化 (m)
    w = (math.sqrt(2.0) - 1.0) * dx                            # 辺の通過幅(既定の fluv_diagratio で、軸・斜めとも同じ)
    pred, ncap, nedge = np.zeros((n, n)), [0, 0], 0
    for dj, di in ((0, 1), (1, 0), (1, 1), (1, -1)):
        ex, ey = di / math.hypot(di, dj), dj / math.hypot(di, dj)
        for j in range(n - dj):
            for i in range(max(0, -di), n - max(0, di)):
                a, b = (j, i), (j + dj, i + di)
                ve, he = (vv[a] + vv[b]) / 2.0, (h[a] + h[b]) / 2.0
                ue = (u[a] + u[b]) / 2.0 * ex + (v[a] + v[b]) / 2.0 * ey
                up, dn = (a, b) if ue > 0.0 else (b, a)
                th, tw = theta_friction(ve, he), theta_wakes((ct[a] + ct[b]) / 2.0, ve)
                if z0[dn] - z0[up] > 0.5 * h[up]:              # 段の上り: 供給側のセル自身の値が上限
                    cap = theta_friction(vv[up], h[up]), theta_wakes(ct[up], vv[up])
                    ncap[0] += cap[0] < th
                    ncap[1] += cap[1] < tw
                    th, tw = min(th, cap[0]), min(tw, cap[1])
                q = qb_mpm((th + tw) * (sf[a] + sf[b]) / 2.0 / 1.0e-3, 0.05, 1.0e-3) * ue / ve * w
                if q == 0.0 or z0[dn] >= z0[up] + h[up]:       # 受け手の地盤が供給側の水面以上なら運ばない
                    continue
                nedge += 1
                pred[a] -= q * fac
                pred[b] += q * fac
    inn = (slice(2, n - 2),) * 2                               # 壁ぎわ 2 列は辺の通過幅が振り替わるので外す
    dz = (st["z"] - z0)[inn]
    return float(np.abs(dz - pred[inn]).max() / np.abs(dz).max()), float(np.abs(dz).max()), nedge, ncap


def check_box():
    err, top, nedge, ncap = box_error()
    print("== box")
    check(err <= TOL_QB and min(ncap) > 0,
          "(3) bed change of one update = balance of the transports of %d edges within %.1e of its maximum %.2e m (limit "
          "%.0e); the step cap acted on %d edges (friction) and %d edges (c_t)"
          % (nedge, err, top, TOL_QB, ncap[0], ncap[1]))


def check_cons():
    st = state("cons", mi.BN, mi.BN)
    dz = st["z"] - np.loadtxt("zbox.txt")
    tot = float(st["hs"].sum() + (1.0 - PORO) * dz.sum())
    co = float(np.abs((st["sd"] - 1.0) - dz).max())
    print("== cons")
    check(abs(tot) < TOL_SUM and co < TOL_SD and st["hs"].max() > 1.0e-6 and np.abs(dz).max() > 1.0e-4,
          "(4) conservation: sum(hs) + (1-lambda) sum(z-z0) = %.1e m*cell (limit %.0e), co-update %.1e m (limit %.0e), "
          "max(hs) = %.2e m (> 1e-6), max|z-z0| = %.2e m (> 1e-4)"
          % (tot, TOL_SUM, co, TOL_SD, st["hs"].max(), np.abs(dz).max()))


if __name__ == "__main__":
    print("c_t = %s in channels A, B, C" % ", ".join("%.5f" % c for c in mi.CT))
    check_susp()
    check_bedload()
    check_box()
    check_cons()
    if NFAIL:
        print("=== Check_vegturb.py: FAIL (%d) ===" % NFAIL)
        sys.exit(1)
    print("=== Check_vegturb.py: PASS ===")
