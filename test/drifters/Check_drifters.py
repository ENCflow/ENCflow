#!/usr/bin/env python3
"""test/drifters の判定(漂流物の行き先の確率 fn_drifters。developer.md §267。Python の標準ライブラリだけ)。

  python3 Check_drifters.py      result_<構成>/ を判定する(構成は param_<構成>.txt。cloudup は cloud を 1 次風上で
                                 計算したもの)

読むもの: 地図 Pf<群>_・Ps<群>_・Pt<群>_(float32、北端の行が先頭。1 セルあたりの見込みの数)、群ごとの内訳
drifters.csv、画面の出力 Screen_<構成>.log、fork の流量 fluxes/。条件と水路の諸元は make_drifters.py から読む。
理論: 水と同じ速さで動き、K = df_disp × u* h + df_diff で広がる。水深が喫水より浅くなった所で止まり、深くなれば動く。

判定:
  (1) 一様流      cloud の雲の中心が、流れの方向へ U t、横断の方向へ 0(TOL_X m 以内)。cloudup の「広がりあり − 広がりなし」の
                  分散の増分が、どの向きも 2 K t(TOL_K 倍以内)。cloud の分散の増分が 2 K t の ±TOL_S 倍以内
  (2) 出発点      cloud の群 4 の、初めの中心が与えた座標、分散が R^2/4、合計が与えた数
  (3) 静かな池    pool の群 1 が初めの分布のまま(TOL_H 倍以内)。群 2・3 の終わりの分布が、通れる範囲の中で水深に比例(TOL_U 倍
                  以内)し、その外で厳密に 0。群 4 が出発点のセルのまま
  (4) 干潟        flat の座礁・浮き直し・車が浮く時刻が、手計算の ±TOL_T 秒。座礁した船の位置の平均が手計算の ±TOL_P m、標準偏差が
                  ±TOL_D 倍。潮が戻った時の位置の平均が、出発点の ±TOL_P m
  (5) 初めて着く  chan の群 1 と、幅 2 m の水路の群 7 が区域 1 に着いた割合が、どの時刻でも解析解の ±TOL_F。群 3 が、群 1 の
      時刻        DELAY 秒後と一致(TOL_E 以内)。群 4 が群 1 と完全に一致。群 5・6 が動かない。区域の中から出る群 9・10 が、
                  動き出した時に、すべて着く。幅 2 m の水路の群 8 の合計が 1、中心が流速 × 時間だけ動く(TOL_X m 以内)
  (6) 通り過ぎた  chan の群 2 が区域 2 にいる割合が解析解の ±TOL_F。通り過ぎた列の Pt が、列の幅 ÷ 流速の TOL_R 倍以内
  (7) 越流        weir の喫水 0.1 m の群が 99 % 以上越える。喫水 0.8 m の群が、越えた側で厳密に 0
  (8) 分かれ道    fork の 2 つの出口に着く確率が、流量の比と ±TOL_Q 以内で一致
  (9) 台帳        どの構成・群・時刻でも、浮いている + 座礁 + 出発前 + 出た + 着いた = 数(TOL_M 倍以内)、負の値がない
  (10) 画面       どの構成・群でも、終わりに画面に出る割合が、drifters.csv の終わりの行と一致(表示の桁 0.1 % まで)
終了コード: 0 = すべて合格、1 = 不合格がある、2 = 判定する結果が読めない
"""
import array
import csv
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import make_drifters as M  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = ("cloud", "cloudup", "pool", "flat", "chan", "weir", "fork")
CFG = dict(cloud=M.CLOUD, cloudup=M.CLOUD, pool=M.POOL, flat=M.FLAT, chan=M.CHAN, weir=M.WEIR, fork=M.FORK)
TOL_X = 0.2
TOL_K = 1.0e-3
TOL_S = 0.03
TOL_H = 1.0e-5
TOL_U = 1.0e-3
TOL_T = 60.0
TOL_P = 3.0
TOL_D = 0.05
TOL_F = 0.02
TOL_E = 5.0e-3
TOL_R = 0.01
TOL_Q = 1.0e-5
TOL_M = 5.0e-7

_ok = True


def judge(good, text):
    global _ok
    _ok = _ok and good
    print(("  ok   " if good else "  FAIL ") + text)
    return good


# ---------------------------------------------------------------- 結果の読み込み
def grid(case, name):
    """result_<case>/<name>.bil の行のリスト(北端の行が先頭)"""
    c = CFG[case]
    a = array.array("f")
    with open(os.path.join(HERE, "result_%s" % case, name + ".bil"), "rb") as f:
        a.fromfile(f, c["nx"] * c["ny"])
    return [list(a[j * c["nx"]:(j + 1) * c["nx"]]) for j in range(c["ny"])]


def table(case):
    """drifters.csv: 群の番号 → [(時刻, {列の名前: 値})]"""
    out = {}
    with open(os.path.join(HERE, "result_%s" % case, "drifters.csv")) as f:
        for r in csv.DictReader(f):
            out.setdefault(int(r["group"]), []).append((float(r["time_s"]), {k: float(v) for k, v in r.items()}))
    return out


def moments(a, xs, ys):
    """和、重心 (x, y)、分散 (xx, yy, xy)。xs[j][i]・ys[j][i] は座標"""
    s = sx = sy = 0.0
    for j, r in enumerate(a):
        for i, v in enumerate(r):
            s += v
            sx += v * xs[j][i]
            sy += v * ys[j][i]
    mx, my = sx / s, sy / s
    xx = yy = xy = 0.0
    for j, r in enumerate(a):
        for i, v in enumerate(r):
            if v != 0.0:
                dx, dy = xs[j][i] - mx, ys[j][i] - my
                xx += v * dx * dx
                yy += v * dy * dy
                xy += v * dx * dy
    return s, mx, my, xx / s, yy / s, xy / s


def columns(a):
    """列ごとの和"""
    return [sum(r[i] for r in a) for i in range(len(a[0]))]


# ---------------------------------------------------------------- 理論
def flat_time(level, k):
    """水位が level になる時刻 (s)。k = 0: 下げ潮、1: 上げ潮、2: 後の上げ潮"""
    c = M.FLAT
    if k < 2:
        t = c["t1"] * math.acos(1.0 - 2.0 * (c["h0"] - level) / (c["h0"] - c["low"])) / (2.0 * math.pi)
        return t if k == 0 else c["t1"] - t
    return c["t1"] + c["t2"] * math.acos(1.0 - 2.0 * (level - c["h0"]) / (c["high"] - c["h0"])) / math.pi


def norm(x):
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def first_arrival(t, dist, u, k):
    """速さ u・広がり K の 1 次元で、dist (m) 先に時刻 t までに初めて着く確率"""
    if t <= 0.0:
        return 0.0
    s = math.sqrt(2.0 * k * t)
    b = u * dist / k
    # exp(b)·norm(-z) を、桁あふれを避けて求める
    z = (dist + u * t) / s
    lg = b - 0.5 * z * z
    tail = math.exp(lg) * (math.exp(0.5 * z * z) * 0.5 * math.erfc(z / math.sqrt(2.0)) if z < 25.0
                           else 1.0 / (z * math.sqrt(2.0 * math.pi)) * (1.0 - 1.0 / z ** 2))
    return norm((u * t - dist) / s) + tail


def chan_k():
    c = M.CHAN
    return 20.0 * M.ustar_h(c["h"], c["u"], c["n"])


def chan_zone2(t):
    """chan の群 2 が、時刻 t に区域 2 にいる確率(端のない 1 次元の解析解)"""
    c = M.CHAN
    if t <= 0.0:
        return 0.0
    x0 = (c["i0"] - 0.5) * c["dx"] + c["u"] * t
    s = math.sqrt(2.0 * chan_k() * t + c["dx"] ** 2 / 12.0)
    return norm((c["z2"][1] * c["dx"] - x0) / s) - norm(((c["z2"][0] - 1) * c["dx"] - x0) / s)


# ---------------------------------------------------------------- 判定
def check_cloud():
    c = M.CLOUD
    lon, lat = M.cloud_coords()
    kd = 20.0 * M.ustar_h(c["h"], c["u"], c["n"])
    k_of = {1: kd, 2: 0.0, 3: c["diff"], 4: kd}
    times = (0, 1, 2, 3, 4)
    dt = 20.0
    m = {(tag, g, k): moments(grid(tag, "Pf%d_%04d" % (g, k)), lon, lat) for tag in ("cloud", "cloudup") for g in k_of for k in times}
    err = max(max(abs(m[t, g, k][1] - m[t, g, 0][1] - c["u"] * dt * k), abs(m[t, g, k][2] - m[t, g, 0][2]))
              for t in ("cloud", "cloudup") for g in k_of for k in times)
    judge(err <= TOL_X, "cloud: the clouds move with the water (largest error of the centre %.3f m in 80 m)" % err)
    worst = 0.0
    for g in (1, 3):
        for k in times[1:]:
            for a, want in ((3, 1.0), (4, 1.0), (5, 0.0)):
                got = (m["cloudup", g, k][a] - m["cloudup", 2, k][a]) / (2.0 * dt * k)
                worst = max(worst, abs(got - want * k_of[g]) / k_of[g])
    judge(worst <= TOL_K, "cloud: the spreading rate is K = 20 u* h = %.3f m2/s and K = %g m2/s in every direction (1st-order upwind, "
          "difference from the group without spreading; largest error %.1e)" % (kd, c["diff"], worst))
    for g in (1, 3):
        r = [(m["cloud", g, 4][a] - m["cloud", g, 0][a]) / (2.0 * k_of[g] * dt * 4) for a in (3, 4)]
        judge(max(abs(v - 1.0) for v in r) <= TOL_S, "cloud: group %d with the default scheme: growth of the variance / 2Kt = %.3f along "
              "and %.3f across the flow" % (g, r[0], r[1]))
    n = m["cloud", 4, 0]
    a = math.radians(c["deg"])
    want = ((c["x"] - (c["i0"] - 0.5) * c["dx"]), c["y"] - (c["ny"] - c["j0"] + 0.5) * c["dy"])
    want = (want[0] * math.cos(a) + want[1] * math.sin(a), want[1] * math.cos(a) - want[0] * math.sin(a))
    ok = abs(n[0] / c["count"] - 1.0) < 1.0e-6 and math.hypot(n[1] - want[0], n[2] - want[1]) < 0.01 \
        and max(abs(n[k] / (c["radius"] ** 2 / 4.0 + (c["dx"] ** 2 + c["dy"] ** 2) / 24.0) - 1.0) for k in (3, 4)) < 0.05
    judge(ok, "cloud: group 4 starts at (%g, %g) within a radius of %g m (sum %.6f, variance %.1f and %.1f m2, R^2/4 = %.0f m2)"
          % (c["x"], c["y"], c["radius"], n[0], n[3], n[4], c["radius"] ** 2 / 4.0))


def check_pool():
    c = M.POOL
    h = M.pool_depth()
    first, last = grid("pool", "Pf1_0000"), grid("pool", "Pf1_0003")
    big = max(map(max, first))
    err = max(abs(a - b) for r, q in zip(first, last) for a, b in zip(r, q)) / big
    judge(err <= TOL_H, "pool: the distribution in proportion to the depth stays as it is (largest change %.1e of the largest value)" % err)
    west = [[v >= c["drafts"][0] and i < c["shoal"][0] - 1 for i, v in enumerate(r)] for r in h]
    both = [[v >= c["drafts"][1] for v in r] for r in h]
    for g, use, name in ((2, west, "west pool"), (3, both, "two pools")):
        a = grid("pool", "Pf%d_0003" % g)
        tot = sum(v for r, q in zip(h, use) for v, u in zip(r, q) if u)
        err = max(abs(a[j][i] * tot / h[j][i] - 1.0) for j in range(c["ny"]) for i in range(c["nx"]) if use[j][i])
        out = max(a[j][i] for j in range(c["ny"]) for i in range(c["nx"]) if not use[j][i])
        judge(err <= TOL_U and out == 0.0, "pool: group %d spreads over the %s in proportion to the depth (largest error %.1e) and is exactly 0 "
              "elsewhere (largest %.1e)" % (g, name, err, out))
    a, b = grid("pool", "Pf4_0000"), grid("pool", "Pf4_0003")
    i, j = c["start"]
    judge(a == b and a[j - 1][i - 1] == 1.0, "pool: group 4, whose spreading is in proportion to the friction velocity, stays in its cell in still water")


def flat_shape(name, g):
    """干潟の群 g の、岸からの距離の平均と標準偏差 (m)"""
    c = M.FLAT
    col = columns(grid("flat", name))
    nf = c["nx"] - c["land"]
    s = sum(col[:nf])
    x = [(nf - i - 0.5) * c["dx"] for i in range(nf)]
    m = sum(v * q for v, q in zip(col, x)) / s
    return m, math.sqrt(sum(v * (q - m) ** 2 for v, q in zip(col, x)) / s), s


def crossing(rows, key, up, n=1.0):
    """key の値が、群の数 n の半分を横切る時刻"""
    half = 0.5 * n
    for (t0, a), (t1, b) in zip(rows, rows[1:]):
        if (b[key] >= half > a[key]) if up else (b[key] < half <= a[key]):
            return t0 + (t1 - t0) * (half - a[key]) / (b[key] - a[key])
    return float("nan")


def check_flat():
    c = M.FLAT
    tab = table("flat")
    for text, got, want in (("the ships run aground", crossing(tab[1], "stranded", True), flat_time(c["draft"], 0)),
                            ("the ships float again", crossing(tab[1], "stranded", False), flat_time(c["draft"], 1)),
                            ("the %.0f cars on the land start to float" % tab[2][0][1]["waiting"],
                             crossing(tab[2], "waiting", False, c["ncar"]), flat_time(c["land_z"] + c["car"], 2))):
        judge(abs(got - want) <= TOL_T, "flat: %s at t = %.0f s (theory %.0f s)" % (text, got, want))
    lo, hi = c["x0"]
    f = c["h0"] / c["draft"]
    m, sd, tot = flat_shape("Ps1_0006", 1)
    want_m, want_s = f * 0.5 * (lo + hi), f * (hi - lo) / math.sqrt(12.0)
    judge(abs(m - want_m) <= TOL_P and abs(sd / want_s - 1.0) <= TOL_D and abs(tot - 1.0) < 1.0e-6,
          "flat: the stranded ships lie %.1f m from the shore on average with a standard deviation of %.1f m (theory %.0f m and %.1f m)" % (m, sd, want_m, want_s))
    m, sd, tot = flat_shape("Pf1_0012", 1)
    judge(abs(m - 0.5 * (lo + hi)) <= TOL_P, "flat: when the level is back, the ships are %.1f m from the shore on average (start %.0f m)" % (m, 0.5 * (lo + hi)))
    # 沖の群は、引く潮で領域の外へ出る: 出発点 x0 の船は、水深 h のとき岸から x0 h0 / h にいる(水位を与えた列に入れば外)
    edge = (c["nx"] - c["land"] - 1) * c["dx"]
    mid = 0.5 * sum(c["xsea"])
    t = crossing(tab[3], "left", True)
    want = flat_time(c["h0"] * mid / edge, 0)
    judge(abs(t - want) <= TOL_T and tab[3][-1][1]["left"] > 0.999, "flat: half of the ships near the open side have left at t = %.0f s (theory %.0f s)" % (t, want))


def check_chan():
    c = M.CHAN
    tab = table("chan")
    k, dist = chan_k(), (c["z1"][0] - 1 - (c["i0"] - 0.5)) * c["dx"]         # 出発の列の中心から、区域 1 の西の縁まで
    err = [max(abs(r["arrived"] - first_arrival(t, dist, c["u"], k)) for t, r in tab[g]) for g in (1, 7)]
    judge(max(err) <= TOL_F, "chan: the share that has arrived in zone 1 follows the first-passage solution (largest difference %.4f; "
          "%.4f in the channel %g m wide)" % (err[0], err[1], c["width"]))
    g1 = {t: r["arrived"] for t, r in tab[1]}
    err = max(abs(r["arrived"] - g1[t - c["delay"]]) for t, r in tab[3] if t - c["delay"] in g1)
    judge(err <= TOL_E and all(r["waiting"] == 1.0 for t, r in tab[3] if t < c["delay"]),
          "chan: group 3, which starts at t = %g s, arrives %g s later (largest difference %.1e)" % (c["delay"], c["delay"], err))
    judge(all(a[1]["arrived"] == b[1]["arrived"] for a, b in zip(tab[1], tab[4])), "chan: group 4 (starts at a speed of 0.5 m/s) is identical to group 1")
    judge(all(r["waiting"] == 1.0 for g in (5, 6) for _t, r in tab[g]), "chan: group 5 (needs 1.5 m/s) and group 6 (draft 2.5 m in 2 m of water) never start")
    judge(all(r["arrived"] == 1.0 for _t, r in tab[9]) and all(r["waiting"] == 1.0 if t < c["delay"] else r["arrived"] == 1.0 for t, r in tab[10]),
          "chan: groups 9 and 10, which start inside the zone where they end, arrive as they start (t = 0 and %g s)" % c["delay"])
    s = moments(grid("chan", "Pf8_0004"), *[[[f(i, j) for i in range(c["nx"])] for j in range(c["ny"])]
                                            for f in (lambda i, j: (i + 1 - c["i0"]) * c["dx"], lambda i, j: 0.0)])
    want = c["u"] * (tab[8][-1][0] - c["late"])
    judge(abs(s[0] - 1.0) <= TOL_M and abs(s[1] - want) <= TOL_X, "chan: in the channel %g m wide, group 8 adds up to %.7f on the map and its centre "
          "has moved %.2f m in %g s (theory %g m)" % (c["width"], s[0], s[1], want / c["u"], want))
    err = max(abs(r["zone2"] - chan_zone2(t)) for t, r in tab[2])
    judge(err <= TOL_F, "chan: the share of group 2 in zone 2 follows the analytical solution (largest difference %.4f)" % err)
    pt = columns(grid("chan", "Pt2_9999"))[60:180]
    want = c["dx"] / c["u"]
    err = max(abs(v / want - 1.0) for v in pt)
    judge(err <= TOL_R, "chan: the time spent in each column that the group has passed is %.3f to %.3f s (grid spacing / speed = %.0f s)" % (min(pt), max(pt), want))


def check_weir():
    c = M.WEIR
    down = c["icrest"] + c["thick"] - 1
    for g, name in ((1, "ridge"), (2, "ridge"), (3, "levee"), (4, "levee")):
        tab = table("weir")[g]
        edge = down if g <= 2 else c["icrest"] - 1
        if g % 2 == 1:
            a = grid("weir", "Pf%d_0004" % g)
            up = sum(v for r in a for v in r[:edge])
            judge(up <= 0.01, "weir: draft %.1f m: %.1f %% has crossed the %s with an overflow depth of %.1f m" % (c["drafts"][0], 100 * (1 - up), name, c["h1"]))
        else:
            start = c["icrest"] - 1
            top = max(v for k in range(5) for r in grid("weir", "Pf%d_%04d" % (g, k)) for v in r[start:])
            judge(top == 0.0 and tab[-1][1]["left"] == 0.0, "weir: draft %.1f m: nothing crosses the %s (largest value on the other side %.1e)"
                  % (c["drafts"][1], name, top))


def fork_flow():
    """2 本の水路の流量 (m3/s)(終わりの時刻)"""
    q = []
    for k in (1, 2):
        with open(os.path.join(HERE, "result_fork", "fluxes", "flux%04d.csv" % k)) as f:
            q.append(abs(float([r for r in csv.reader(f) if r and not r[0].lstrip().startswith("#")][-1][2])))
    return q[0], q[1]


def check_fork():
    q1, q2 = fork_flow()
    want = q1 / (q1 + q2)
    tab = table("fork")
    got = tab[1][-1][1]["arrived"] / (tab[1][-1][1]["arrived"] + tab[1][-1][1]["left"])
    got2 = 1.0 - tab[2][-1][1]["arrived"] / (tab[2][-1][1]["arrived"] + tab[2][-1][1]["left"])
    judge(max(abs(got - want), abs(got2 - want)) <= TOL_Q, "fork: the probability of reaching the north exit is %.6f and %.6f (groups 1 and 2); the share of the "
          "discharge is %.6f" % (got, got2, want))
    return got, want


def check_balance():
    worst, low = 0.0, 0.0
    for case in CASES:
        for g, rows in table(case).items():
            tot = rows[0][1]
            n = sum(tot[k] for k in ("floating", "stranded", "waiting", "left", "arrived"))
            for _t, r in rows:
                s = sum(r[k] for k in ("floating", "stranded", "waiting", "left", "arrived"))
                worst = max(worst, abs(s / n - 1.0))
                low = min(low, min(r[k] for k in ("floating", "stranded", "waiting", "left", "arrived")) / n)
    judge(worst <= TOL_M and low >= 0.0, "ledger: floating + stranded + waiting + left + arrived = count in every configuration, group and record "
          "(largest error %.1e, smallest value %.1e)" % (worst, low))


def check_screen():
    """終わりのまとめ(画面)の割合を、drifters.csv の終わりの行と比べる"""
    worst, n = 0.0, 0
    for case in CASES:
        with open(os.path.join(HERE, "Screen_%s.log" % case), encoding="utf-8", errors="replace") as f:
            text = f.read()
        for g, rows in table(case).items():
            last, count = rows[-1][1], sum(rows[0][1][k] for k in ("floating", "stranded", "waiting", "left", "arrived"))
            got = {}
            for m in re.finditer(r"drifters: group %d at the end: (.*)" % g, text):
                got.update((k, float(v)) for k, v in re.findall(r"([a-z][a-z ]*?(?:\d+)?) (-?[\d.]+) %", m.group(1)))
            for k, v in got.items():
                name = "zone0" if k == "outside of the zones" else k.replace(" ", "")
                worst = max(worst, abs(v - 100.0 * last[name] / count))
            n += len(got) >= 4
    want = sum(len(table(case)) for case in CASES)
    judge(n == want and worst <= 0.0501, "screen: the shares at the end agree with the last record of drifters.csv in all %d groups "
          "(largest difference %.3f %%)" % (want, worst))


def main():
    try:
        for f in (check_cloud, check_pool, check_flat, check_chan, check_weir, check_fork, check_balance, check_screen):
            f()
    except (OSError, EOFError, KeyError, IndexError, ValueError) as e:
        print("ERROR: cannot read the results (%s: %s). Run ./Run.sh first" % (type(e).__name__, e), file=sys.stderr)
        sys.exit(2)
    print("=== drifters check %s ===" % ("PASS" if _ok else "FAIL"))
    sys.exit(0 if _ok else 1)


if __name__ == "__main__":
    main()
