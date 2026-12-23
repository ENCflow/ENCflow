#!/usr/bin/env python3
# vegloss 検定(developer.md §208)
#   木の流出と倒伏(fn_vegloss)が、根の深さ・根の強さ・流れのモーメントの式どおりに起き、流れ・砂・流木へ正しく伝わる
#   ことを確かめる。幅 1 セルの水路 A〜E の設定は make_init.py の CONF
#   moment・moment0
#     (0) 等流: 水深・流速が理論値に 1 ± TOL_UNI(B は倒れた後の抵抗(r_b 倍)の等流)
#     (1) 倒伏の判定: A(モーメント / 根の強さ = 1/1.02)は全部残り、B(1/0.98)は全部倒れ、E(本数密度 0)は管理しない
#     (2) モーメントの比の期間最大 Vm: 残った水路 A・C・D で 理論値に 1 ± TOL_M、B は 1 以上
#         (C は 2 つの層、D は水没した木。D は moment が f_vegsub = 1、moment0 が 0)
#   scour
#     (3) 時刻: 毎ステップの記録(probes/)の z・h・|V| から式で求めた失われる時刻と、vegloss.csv の面積の増え方が、
#         TOL_STEP ステップ以内で一致する(A は侵食、B は倒伏、C は失われない)
#     (4) 流木: 管理するセルの立木は、残った木で始めの値、失われた木で r_b 倍(流木のモジュールの発生の規則は働かない)。
#         渡した材積 = (1 − r_b)·立木·失われた面積、立木の合計 + 流れ出した合計 = 始めの立木
#   turb
#     (5) 浮遊砂の平衡の濃度: 立っている A・C は c_t、倒れた B・D は c_t·r_b^(2/3) の式の値に 1 ± TOL_EQ
#   sub
#     (6) 地盤が 1 m 沈下しても木は失われず、基準の高さが地盤と一緒に動く
#   式はこのファイルと make_init.py で独立に組む(src の関数は使わない)。設定値は param_*.txt・make_init.py と対で保守する
#   使い方: Check_vegloss.py(カレントの save_<構成>/・result_<構成>/ を読む)
import csv
import math
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_init as mi  # noqa: E402

GG, SG = 9.8, 1.65
SEG = slice(39, 60)                                            # 判定の区間(40〜60 行目)
DT, STOCK, AREA = 5.0, 0.01, mi.DX * mi.DX                     # 時間刻み (s)、始めの立木 (m3/m2)、セルの面積 (m2)
NS, D50, WF = 0.012, 2.0e-4, 0.02                              # turb の砂粒の粗度・粒径 (m)・沈降速度 (m/s)
PROBES = [(0, j) for j in range(3, 9)] + [(1, j) for j in range(3, 12)] + [(2, j) for j in (3, 5, 7)]   # (水路, 行)
TOL_UNI, TOL_M, TOL_STEP, TOL_VOL, TOL_EQ = 2.0e-5, 1.0e-3, 1, 1.0e-6, 2.0e-5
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


def saved(tag, name, na):
    """save_<tag>/<name>.dat の始めの na 個の配列(倍精度。ゼロ抑制 RLE。developer.md §7)"""
    out = []
    with open("save_%s/%s.dat" % (tag, name), "rb") as f:
        for _ in range(na):
            n, nrun = struct.unpack("<2q", read_rec(f))
            assert n == mi.NY * mi.NX, "unexpected array size %d" % n
            runs = struct.unpack("<%dq" % (2 * nrun), read_rec(f))
            packed = np.frombuffer(read_rec(f), dtype="<f8")
            a, i, k = np.zeros(n), 0, 0
            for r in range(nrun):
                i += runs[2 * r]
                lit = runs[2 * r + 1]
                a[i:i + lit] = packed[k:k + lit]
                i, k = i + lit, k + lit
            out.append(a.reshape(mi.NY, mi.NX))
    return out


def bil(tag, name):
    return np.fromfile("result_%s/%s.bil" % (tag, name), dtype="<f4").reshape(mi.NY, mi.NX).astype(float)


def table(fn):
    with open(fn) as f:
        r = list(csv.reader(f))
    return r[0], np.array([[float(x) for x in row] for row in r[1:]])


def rel(x, y):
    return float(np.abs(np.asarray(x) / np.asarray(y) - 1.0).max())


def managed(cfg):
    return slice(mi.ROWS[cfg][0] - 1, mi.ROWS[cfg][1])


def final_layers(c):
    """計算の終わりの木の層: 根の強さを超える水路では r_b 倍"""
    return mi.share(c["layers"], mi.RB) if c["ratio"] > 1.0 else c["layers"]


def check_moment(cfg):
    fsub, conf = mi.CONF[cfg]
    h, v = saved(cfg, "state", 1)[0], bil(cfg, "V9998")
    vs, vm = bil(cfg, "Vs9998"), bil(cfg, "Vm9999")
    print("== %s (f_vegsub = %d)" % (cfg, fsub))
    eh, ev, txt = [], [], []
    for k, i in enumerate(mi.COLS):
        q = mi.q_of(cfg, k)
        hn = mi.depth(final_layers(conf[k]), q, fsub)
        eh.append(rel(h[SEG, i - 1], hn))
        ev.append(rel(v[SEG, i - 1], q / hn))
        txt.append("%.3f" % hn)
    check(max(eh + ev) <= TOL_UNI, "(0) uniform flow: depths %s m and speeds in channels A-E within %.1e and %.1e of the "
          "theory (limit %.0e)" % (", ".join(txt), max(eh), max(ev), TOL_UNI))
    r = managed(cfg)
    want = [1.0, 0.0, 1.0, 1.0, -1.0]
    ok = all((vs[r, i - 1] == want[k]).all() for k, i in enumerate(mi.COLS))
    out = np.ones(vs.shape, dtype=bool)
    for i in mi.COLS:
        out[r, i - 1] = False
    check(ok and (vs[out] == -1.0).all(),
          "(1) moment / root strength 1/1.02 (A): %d of 80 cells keep their trees; 1/0.98 (B): %d; C and D: %d and %d; "
          "E (no root strength) and the other cells: not managed"
          % tuple(int((vs[r, i - 1] == 1.0).sum()) for i in mi.COLS[:4]))
    em = [rel(vm[SEG, mi.COLS[k] - 1], conf[k]["ratio"]) for k in (0, 2, 3)]
    b = vm[r, mi.COLS[1] - 1]
    check(max(em) <= TOL_M and b.min() >= 1.0 and vm[r, mi.COLS[0] - 1].max() < 1.0,
          "(2) largest moment / root strength in A, C, D = theory within %s (limit %.0e); in B at the time of the loss "
          "%.3f-%.3f (>= 1)" % (", ".join("%.1e" % e for e in em), TOL_M, b.min(), b.max()))


def check_scour():
    conf = mi.CONF["scour"][1]
    lost = {"A": [], "B": [], "C": []}                         # 式で求めた、失われるステップ
    top = {"A": 0.0, "B": 0.0, "C": 0.0}
    for n, (k, j) in enumerate(PROBES):
        with open("result_scour/probes/probe%04d.csv" % (n + 1)) as f:
            a = np.array([[float(x) for x in s.split(",")] for s in f if not s.startswith("#")])
        z, h, vv = a[:, 2], a[:, 3], a[:, 6]
        c, name = conf[k], "ABC"[k]
        mc = mi.mc_of("scour", k) * c["nt"]
        # 木が立っているあいだの判定の値: Δz/D_root + M/M_c が 1 に達したステップで失われる
        x = np.maximum(0.0, z[0] - z) / c["dr"] if c["dr"] > 0.0 else np.zeros(len(z))
        y = np.array([mi.moment(c["layers"], hh, u) if hh > 0.0 else 0.0 for hh, u in zip(h, vv)]) / mc if mc > 0.0 else 0.0 * z
        idx = np.nonzero(x + y >= 1.0)[0]
        top[name] = max(top[name], float((x + y)[: idx[0] if len(idx) else None].max()))
        if len(idx):
            lost[name].append(int(idx[0]))
    _, t = table("result_scour/vegloss.csv")
    print("== scour")
    for col, name, what in ((2, "A", "scour reached the root depth"), (3, "B", "the moment exceeded the weakened roots")):
        cells = np.rint(t[:, col] / AREA).astype(int)
        steps = np.repeat(np.arange(1, len(cells)), np.diff(cells))   # 失われたセルごとのステップ
        ok = len(steps) == len(lost[name]) and len(steps) > 3
        d = int(np.abs(np.sort(lost[name]) - steps).max()) if ok else -1
        check(ok and d <= TOL_STEP, "(3) channel %s (%s): %d cells lost, at the steps computed from z, h, |V| of %d probes within "
              "%d step (limit %d); first %.0f s, last %.0f s"
              % (name, what, len(steps), sum(p[0] == "ABC".index(name) for p in PROBES), d, TOL_STEP,
                 steps[0] * DT if len(steps) else -1.0, steps[-1] * DT if len(steps) else -1.0))
    vs = bil("scour", "Vs9998")
    r = managed("scour")
    dz = bil("scour", "Z0000") - bil("scour", "Z9998")
    i = [c - 1 for c in mi.COLS]
    check(not lost["C"] and (vs[r, i[2]] == 1.0).all() and (vs[r, i[3]] == -1.0).all(),
          "(3) channel C (root strength only): no loss although the bed was scoured by up to %.2f m (moment / root strength up to "
          "%.2f); D (drag only) is not managed" % (dz[r, i[2]].max(), top["C"]))
    # 流木
    w = saved("scour", "driftwood", 3)[2]
    na, nb = int((vs[r, i[0]] == 0.0).sum()), int((vs[r, i[1]] == 0.0).sum())
    stand, gone = vs == 1.0, vs == 0.0
    e = max(float(np.abs(w[stand] - STOCK).max()), float(np.abs(w[gone] - mi.RB * STOCK).max()))
    names, d = table("result_scour/driftwood.csv")
    g = dict(zip(names, d[-1]))
    want = (1.0 - mi.RB) * STOCK * AREA * (na + nb)
    total = g["vol_stock_m3"] + g["rec_hyd_m3"] + g["rec_ero_m3"] + g["rec_veg_m3"]
    full = STOCK * AREA * mi.NX * mi.NY
    check(e <= 1.0e-15 and w[r, i[3]].mean() < 0.5 * STOCK,
          "(4) standing wood: %.3f m where the trees stand and %.3f m where they were lost, within %.0e m; the driftwood "
          "module's own release acts only in D (%.0f %% of the wood left)" % (STOCK, mi.RB * STOCK, e, 100.0 * w[r, i[3]].mean() / STOCK))
    check(abs(g["rec_veg_m3"] / want - 1.0) <= TOL_VOL and abs(total / full - 1.0) <= TOL_VOL,
          "(4) wood handed over: %.3f m3 (theory %.3f); standing + released = %.3f m3 (initial %.3f; limit %.0e relative)"
          % (g["rec_veg_m3"], want, total, full, TOL_VOL))


def ceq_itakura(taus):
    """板倉・岸の平衡濃度(sediment.md §3): K = 0.008、α* = 0.14、B* = 0.143、1/η0 = 2"""
    us = np.sqrt(taus * SG * GG * D50)
    a = 0.143 / taus - 2.0
    tail = np.array([math.erfc(float(x)) for x in a])
    om = taus / 0.143 * np.exp(-a ** 2) / (math.sqrt(math.pi) * tail) + 2.0 * taus / 0.143 - 1.0
    return np.maximum(0.008 * (0.14 / (SG + 1.0) * (SG * GG * D50 / us) * om - WF) / WF, 0.0)


def check_turb():
    conf = mi.CONF["turb"][1]
    st = saved("turb", "state", 6)
    h, hs, v, vs = st[0], st[5], bil("turb", "V9998"), bil("turb", "Vs9998")
    fs = (1.0 + mi.S ** 2) ** (7.0 / 6.0)
    print("== turb")
    err, uni, txt, state = [], [], [], []
    for k, i in enumerate(mi.COLS):
        ct = conf[k]["ct"] * (mi.RB ** (2.0 / 3.0) if conf[k]["ratio"] > 1.0 else 1.0)
        hh, u = h[SEG, i - 1], v[SEG, i - 1]
        ts = (NS ** 2 * u ** 2 / hh ** (1.0 / 3.0) + ct * u ** 2 / GG) / (SG * D50) * fs
        err.append(rel(hs[SEG, i - 1] / hh, ceq_itakura(ts)))
        uni.append(max(rel(hh, mi.H), rel(u, mi.q_of("turb", k) / mi.H)))
        txt.append("%.3e" % float((hs[SEG, i - 1] / hh).mean()))
        state.append(float(vs[SEG, i - 1].mean()))
    check(state == [1.0, 0.0, 1.0, 0.0, -1.0] and max(uni) <= TOL_UNI,
          "(0) trees stand in A and C and are lost in B and D; uniform flow within %.1e (limit %.0e)" % (max(uni), TOL_UNI))
    check(max(err) <= TOL_EQ, "(5) C = C_eq with c_t (A, C) and c_t r_b^(2/3) (B, D) within %s (limit %.0e; C = %s)"
          % (", ".join("%.1e" % e for e in err), TOL_EQ, ", ".join(txt)))


def check_sub():
    z0 = np.loadtxt("zinit.txt")
    z = saved("sub", "state", 2)[1]
    vgs, vgz = saved("sub", "vegloss", 2)
    print("== sub")
    n = int((vgs == 1.0).sum())
    check(n == 4 * mi.NY and not (vgs == 0.0).any() and float(np.abs(z0 - z - 1.0).max()) < 1.0e-12 and (vgz == z).all(),
          "(6) the ground subsided by 1 m, more than the root depth 0.3 m: trees stand in all %d cells and the reference level "
          "moved with the ground" % n)


if __name__ == "__main__":
    check_moment("moment")
    check_moment("moment0")
    check_scour()
    check_turb()
    check_sub()
    if NFAIL:
        print("=== Check_vegloss.py: FAIL (%d) ===" % NFAIL)
        sys.exit(1)
    print("=== Check_vegloss.py: PASS ===")
