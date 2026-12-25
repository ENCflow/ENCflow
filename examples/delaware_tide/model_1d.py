#!/usr/bin/env python3
"""delaware_tide: 川を横断の方向に平均した 1 次元の計算(合わない所の原因を切り分けるための、ENCflow と独立の計算)

  python3 model_1d.py       観測の潮から求めた粗度と橋の流量、条件を変えた 1 次元の計算を観測所の調和定数と比べた表(標準出力。英語。2 分ほど)
  python3 model_1d.py check この計算そのものを、理論解(摩擦のない水路の定在波、一定の流量の水面勾配)と比べる。粗度の求め方も確かめる

ENCflow の base と同じ標高(200 m 格子)・粗度・境界の潮位・流量を使い、計算方法だけを変える。ここでも同じようにずれるなら、原因は
ENCflow の計算方法ではなく、与えた地形・粗度・潮位か、2 乗の摩擦の式にある。

  道       境界の観測所から上流端まで、深い所を通る線
  貯留     すべての計算セル(干潟・湿地・支川を含む)を、最も近い道の点へ割り当て、区間(DS)ごとに、水位と体積の表を作る。
           標高 MARSH より高いセルの体積は、割合(marsh)を掛けて減らせる(湿地に出入りする水の量の影響を見るため)
  通水能   道に直交する横断を 100 m ごとに取り、Σ h^(5/3) Δy / n。断面積は Σ h Δy。どちらも区間の水位の表
  式       連続式と運動方程式(移流項と Manning の摩擦を含む)。流量と水位を互い違いに置き、時間は陽に進める(摩擦だけ陰的)

同じ表を使って、観測の潮だけから(1 次元の計算を動かさずに)次の 2 つも求める。
  橋の流量 橋より上流にたまる水の量の時間変化(連続式。粗度によらない)。1957 年に USGS が測った流量と比べる(at_bridge)
  粗度     観測所の間の水位の差から、加速と移流の分を引いた残りが、摩擦の損失に等しくなる値(roughness)
依存: numpy(表は、plot_results.py を通じて matplotlib も)
"""
import heapq
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_init as mi  # noqa: E402

G, DS = 9.8, 1000.0                              # 重力 (m/s2)、区間の長さ (m)
E0, DE, NE = -3.0, 0.05, 141                     # 表の水位: E0 から DE きざみで NE 段 (m)
MARSH = mi.CASES["m2_noflat"]["ztop"]            # 干潟・湿地とみなす標高の下限 (m)
BRIDGE = (39.6888, -75.5186)                     # デラウェア記念橋
REACH = ("8537121", "8551910", "8540433", "8545240", "8538886", "8539094", "8548989")       # 粗度を求める区間の端の観測所


def path(g):
    """境界の計測点から上流端までの、深い所を通る道(100 m ごとの距離と UTM 座標)"""
    ok = g.wet & (g.z < -2.0)
    slow = np.where(ok, 1.0 / np.sqrt(np.maximum(-g.z, 0.5)), np.inf)       # 長波が 1 セルを渡る時間に比例する重み
    i, j, _ = mi.probes(g)[0]
    d, back, heap = np.full(ok.shape, np.inf), {}, [(0.0, j, i)]
    d[j, i] = 0.0
    while heap:
        c, j, i = heapq.heappop(heap)
        if c > d[j, i]:
            continue
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                u, v = j + a, i + b
                if (a or b) and 0 <= u < g.ny and 0 <= v < g.nx and ok[u, v]:
                    n = c + np.hypot(a, b) * 0.5 * (slow[j, i] + slow[u, v])
                    if n < d[u, v]:
                        d[u, v], back[u, v] = n, (j, i)
                        heapq.heappush(heap, (n, u, v))
    jj, ii = np.nonzero(np.isfinite(d))
    x, y = mi.latlon_to_utm(*mi.TRENTON)
    m = np.argmin(np.hypot(g.x0 + (ii + 0.5) * g.dx - x, g.y0 - (jj + 0.5) * g.dx - y))
    p = [(jj[m], ii[m])]
    while p[-1] in back:
        p.append(back[p[-1]])
    p = np.array(p[::-1], float)
    xy = np.column_stack([g.x0 + (p[:, 1] + 0.5) * g.dx, g.y0 - (p[:, 0] + 0.5) * g.dx])
    for _ in range(3):                                                      # セルの段をならす
        q = np.pad(xy, ((3, 3), (0, 0)), mode="edge")
        s = np.column_stack([np.convolve(q[:, k], np.ones(7) / 7.0, "valid") for k in (0, 1)])
        s[0], s[-1] = xy[0], xy[-1]
        xy = s
    s = np.r_[0.0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
    t = np.arange(0.0, s[-1], 100.0)
    return t, np.column_stack([np.interp(t, s, xy[:, k]) for k in (0, 1)])


def sections(g, marsh=1.0, reach=9000.0):
    """区間ごとの表(行 = 区間、列 = 水位): 体積 vol (m3)、断面積 A (m2)、粗度 1 の通水能 K。marsh = 標高 MARSH より高いセルの体積に
    掛ける割合、reach = 道から岸まで探す距離 (m)"""
    s, xy = path(g)
    e, nb = E0 + DE * np.arange(NE), int(s[-1] // DS) + 1
    jj, ii = np.nonzero(g.wet)
    x, y = g.x0 + (ii + 0.5) * g.dx, g.y0 - (jj + 0.5) * g.dx
    near = np.concatenate([np.hypot(a[:, None] - xy[None, :, 0], b[:, None] - xy[None, :, 1]).argmin(axis=1)
                           for a, b in zip(np.array_split(x, 40), np.array_split(y, 40))])
    k, z = (s[near] // DS).astype(int), g.z[jj, ii]
    w = np.where(z > MARSH, marsh, 1.0) * g.dx ** 2
    vol = np.array([[(np.maximum(v - z[k == m], 0.0) * w[k == m]).sum() for v in e] for m in range(nb)])
    smooth = np.column_stack([np.convolve(np.pad(xy[:, c], 10, mode="edge"), np.ones(21) / 21.0, "valid") for c in (0, 1)])
    tan = np.gradient(smooth, axis=0)
    tan /= np.hypot(*tan.T)[:, None]
    dy, area, inv, cnt = 50.0, np.zeros((nb, NE)), np.zeros((nb, NE)), np.zeros(nb)
    for m in range(len(s)):
        bed = []
        for side in (1, -1):                                                # 岸に当たるまで。中州は 1 km まで越える
            gap = 0.0
            for r in np.arange(0.5 * dy, reach, dy):
                i = int((xy[m, 0] - side * r * tan[m, 1] - g.x0) / g.dx)
                j = int((g.y0 - xy[m, 1] - side * r * tan[m, 0]) / g.dx)
                if 0 <= i < g.nx and 0 <= j < g.ny and g.wet[j, i] and g.z[j, i] < 0.0:
                    bed.append(g.z[j, i])
                    gap = 0.0
                else:
                    gap += dy
                    if gap > 1000.0:
                        break
        h = np.maximum(e[:, None] - np.array(bed)[None, :], 0.0)
        b = int(s[m] // DS)
        area[b] += h.sum(axis=1) * dy
        inv[b] += 1.0 / np.maximum((h ** (5.0 / 3.0)).sum(axis=1) * dy, 1.0) ** 2
        cnt[b] += 1
    return {"s": s, "xy": xy, "nb": nb, "vol": vol, "A": area / cnt[:, None], "K": 1.0 / np.sqrt(inv / cnt[:, None])}


def place(sec, lat, lon):
    """緯度・経度に最も近い、道の点の距離 (m)"""
    x, y = mi.latlon_to_utm(lat, lon)
    return sec["s"][np.argmin(np.hypot(sec["xy"][:, 0] - x, sec["xy"][:, 1] - y))]


def by_level(table, eta):
    """水位 eta(行 = 時刻、列 = 区間)に当たる、表の値"""
    return np.column_stack([np.interp(eta[:, k], E0 + DE * np.arange(NE), v) for k, v in enumerate(table)])


def through(sec, t, eta, river):
    """区間の境を通る流量 (m3/s。列 k = 区間 k−1 と k の間。正は上流向き)。上流にたまる水の量の時間変化から、川の流量 river を引く"""
    up = np.cumsum(by_level(sec["vol"], eta)[:, ::-1], axis=1)[:, ::-1]
    return np.gradient(up, t * 3600.0, axis=0) - river


def at_bridge(sec):
    """1957-08-21 に記念橋を通った流量: (東部標準時 h, m3/s)。その日の水位は NOAA の予報潮位。観測所の間は、M2 の遅れの差だけ時刻を
    ずらしてから、距離で補間する"""
    with open(os.path.join(mi.DATA, "tide_1957.csv")) as f:
        head = f.readline().strip().split(",")[1:]
        a = np.loadtxt(f, delimiter=",")
    st = {s["station"]: s for s in mi.stations()}
    at = [place(sec, st[c]["lat"], st[c]["lon"]) for c in head]
    late = [st[c]["tide"]["M2"][1] / mi.SPEED["M2"] for c in head]
    t, x = a[:, 0], (np.arange(sec["nb"]) + 0.5) * DS
    eta = mean_level(sec, x) * np.ones((len(t), 1))
    for k in range(sec["nb"]):
        i = int(np.clip(np.searchsorted(at, x[k]) - 1, 0, len(at) - 2))
        w, d = np.clip((x[k] - at[i]) / (at[i + 1] - at[i]), 0.0, 1.0), late[i + 1] - late[i]
        eta[:, k] += (1.0 - w) * np.interp(t - w * d, t, a[:, i + 1]) + w * np.interp(t + (1.0 - w) * d, t, a[:, i + 2])
    return t - 5.0, through(sec, t, eta, 1650 * 0.3048 ** 3)[:, int(round(place(sec, *BRIDGE) / DS))]      # 川の流量は、その日のトレントンの値


def mean_level(sec, x):
    """距離 x (m) の平均海面 (m。NAVD88)。公表のある観測所の間を補間する"""
    known = [(place(sec, s["lat"], s["lon"]), float(s["msl_navd88_m"])) for s in mi.stations() if s["msl_navd88_m"]]
    return np.interp(x, *zip(*known))


def roughness(sec, tide=None):
    """観測の潮から求めた粗度 [(区間の端の距離 km, 距離 km, n)]。tide = 観測所の番号ごとの分潮(省くと公表の調和定数)

    観測所の間の水位は、振幅と遅れを距離で補間して作る。流量は連続式で決まる(through)。運動方程式の残り(水位の差 − 加速 − 移流)と、
    粗度 1 のときの摩擦の損失を、区間の中で足し合わせ、M2 の成分の比から n を求める"""
    import plot_results as P
    st = [s for s in mi.stations() if s["role"] != "old"]
    tide = tide or {s["station"]: s["tide"] for s in st}
    at, x = np.array([place(sec, s["lat"], s["lon"]) for s in st]), (np.arange(sec["nb"]) + 0.5) * DS
    names = tuple(tide[st[0]["station"]])
    days = 29 if "N2" in names else 2
    t = np.arange(0.0, days * 24.0 + 2.0, 1.0 / 6.0)
    eta = mean_level(sec, x) * np.ones((len(t), 1))
    for c in names:
        a, late = np.array([tide[s["station"]][c] for s in st]).T
        late = np.interp(x, at, np.degrees(np.unwrap(np.radians(late))))
        eta += np.interp(x, at, a) * np.cos(np.radians(mi.SPEED[c] * t[:, None] - late))
    river = mi.mean_flow("01463500") + np.where(np.arange(sec["nb"]) <= int(place(sec, *mi.SCHUYLKILL) // DS), mi.mean_flow("01474500"), 0.0)
    q, mid = through(sec, t, eta, river)[:, 1:], 0.5 * (eta[:, 1:] + eta[:, :-1])
    a = by_level(0.5 * (sec["A"][1:] + sec["A"][:-1]), mid)
    rest = -np.diff(eta, axis=1) - DS / (G * a) * (np.gradient(q, t * 3600.0, axis=0) + np.gradient(q * q / a, DS, axis=1))
    loss = DS * q * np.abs(q) * by_level(0.5 * (1.0 / sec["K"][1:] ** 2 + 1.0 / sec["K"][:-1] ** 2), mid)
    out, end = [], {s["station"]: d / DS for s, d in zip(st, at)}
    for u, v in zip(REACH[:-1], REACH[1:]):
        f = slice(int(round(end[u] - 0.5)), int(round(end[v] - 0.5)))
        l, r = (P.harmonics(t, y[:, f].sum(axis=1), 1.0, days * 24.0 + 1.0, {c: mi.SPEED[c] for c in names})[1]["M2"][0] for y in (rest, loss))
        out.append((end[u], end[v], np.sqrt(l / r)))
    return out


def along(sec, fit):
    """roughness の結果を、区間ごとの値にする。最後の区間より上流は、その値のまま"""
    return np.array([next((n for _, b, n in fit if k + 0.5 < b), fit[-1][2]) for k in range(sec["nb"])])


def run(sec, n, names, days, tide=None, q=1.0, advection=True, dt=20.0):
    """(時刻 h, 区間ごとの水位)。n は粗度係数(1 つの値か、区間ごとの値)。10 分ごと"""
    tide = tide or next(s["tide"] for s in mi.stations() if s["station"] == mi.BOUNDARY)
    nb, vol, area, conv = sec["nb"], sec["vol"], sec["A"], sec["K"] / np.broadcast_to(n, sec["nb"])[:, None]
    af, kf = 0.5 * (area[1:] + area[:-1]), 1.0 / np.sqrt(0.5 * (1.0 / conv[1:] ** 2 + 1.0 / conv[:-1] ** 2))
    r, f, eta, flow = np.arange(nb), np.arange(nb - 1), np.zeros(nb), np.zeros(nb + 1)      # flow[k] は区間 k−1 と k の間。正は上流向き
    v = vol[r, int(round(-E0 / DE))].copy()
    qd, qs = (q * mi.mean_flow(site) for site in ("01463500", "01474500"))
    ks = int(place(sec, *mi.SCHUYLKILL) // DS)
    nt, every = int(days * 86400.0 / dt), int(600.0 / dt)
    out, bc = np.zeros((nt // every + 1, nb)), mi.level(tide, names, np.arange(nt + 1) * dt / 3600.0)

    def look(table, row, level):
        c = (level - E0) / DE
        k = c.astype(int)
        return table[row, k] * (1.0 - c + k) + table[row, k + 1] * (c - k), table[row, k + 1] - table[row, k]
    for m in range(1, nt + 1):
        mid = 0.5 * (eta[1:] + eta[:-1])
        a, k = look(af, f, mid)[0], look(kf, f, mid)[0]
        p = flow[1:-1]
        force = -G * a * (eta[1:] - eta[:-1]) / DS
        if advection:
            u = p / a
            uc, pc = np.r_[u[0], 0.5 * (u[1:] + u[:-1]), u[-1]], np.r_[p[0], 0.5 * (p[1:] + p[:-1]), p[-1]]
            force = force - (pc[1:] * uc[1:] - pc[:-1] * uc[:-1]) / DS
        flow[1:-1] = (p + dt * force) / (1.0 + dt * G * a * np.abs(p) / k ** 2)
        flow[-1] = -qd
        v += dt * (flow[:-1] - flow[1:])
        v[ks] += dt * qs
        for _ in range(2):                                                  # 体積から水位(1 段の変化は 1 cm に満たない)
            now, slope = look(vol, r, eta)
            eta = eta + (v - now) / (slope / DE)
        eta[0] = bc[m]
        v[0] = look(vol, r[:1], eta[:1])[0][0]
        if m % every == 0:
            out[m // every] = eta
    return np.arange(len(out)) * every * dt / 3600.0, out


def at_stations(g, sec, t, out, harmonics, t0, t1, names):
    """観測所ごとの (平均, {分潮: (振幅, 遅れ)})。plot_results.analyse と同じ形"""
    res = []
    for i, j, _ in mi.probes(g):
        x, y = g.x0 + (i + 0.5) * g.dx, g.y0 - (j + 0.5) * g.dx
        p = sec["s"][np.argmin(np.hypot(sec["xy"][:, 0] - x, sec["xy"][:, 1] - y))] / DS - 0.5
        k = int(np.clip(p, 0, sec["nb"] - 2))
        w = np.clip(p - k, 0.0, 1.0)
        res.append(harmonics(t, out[:, k] * (1.0 - w) + out[:, k + 1] * w, t0, t1, names))
    return res


def row(job):
    """条件 1 つの計算をして、表の 1 行を返す"""
    import plot_results as P
    g, tag, sec, kw, names, days, t0, fit, lags = job
    t, out = run(sec, **dict({"n": 0.025, "names": names, "days": days}, **kw))
    res = at_stations(g, sec, t, out, P.harmonics, t0, 24.0 * days, fit)
    s = "%-38s" % tag
    for c in ("M2", "M4", "M6"):
        v = [res[k][1][c][0] / P.ST[k]["tide"][c][0] for k in P.CMP]
        s += "  %s %.2f (%.2f-%.2f)" % (c, np.mean(v), min(v), max(v))
    s += "  lag" + "".join(" %s %+.0f" % (c, np.mean([P.lag(res[k][1][c], P.ST[k]["tide"][c], c) for k in P.CMP])) for c in lags)
    return "%s  level %+.2f" % (s, res[-1][0])


def measured():
    """USGS が記念橋で測った (東部標準時 h, 流量 m3/s)。正は上流向き"""
    a = np.loadtxt(os.path.join(mi.DATA, "bridge_1957.csv"), delimiter=",", skiprows=1)
    return a[:, 0], a[:, 2] * 1000.0 * 0.3048 ** 3


def volumes(t, q):
    """(下げ潮, 上げ潮) に橋を通った水の量 (百万 m3)。測った日の、転流から転流まで"""
    z = np.nonzero(np.diff(np.sign(q)))[0]
    step = np.r_[0.0, np.cumsum(0.5 * (q[1:] + q[:-1]) * np.diff(t))] * 3600e-6
    part = [(0.5 * (t[a] + t[b]), step[b] - step[a]) for a, b in zip(z[:-1], z[1:])]
    return [abs(min((p for p in part if s * p[1] > 0), key=lambda p: abs(p[0] - c))[1]) for s, c in ((-1, 12.1), (1, 18.4))]


def balance(sec, none):
    """観測の潮から求めた、橋の流量と粗度の表"""
    print("Flow through the Delaware Memorial Bridge (%.0f km), 21 August 1957: water that passed on the ebb and the flood (million m3)" % (place(sec, *BRIDGE) / DS))
    obs = [6390 * 0.3048 ** 3, 9420 * 0.3048 ** 3]                          # 報告書の表 1 の値(百万立方フィート)
    print("%-38s %6.0f %6.0f   largest %.0f and %.0f m3/s" % ("measured by the USGS", *obs, -measured()[1].min(), measured()[1].max()))
    for tag, s in (("with flats and marshes", sec), ("without flats and marshes", none)):
        t, q = at_bridge(s)
        v, k = volumes(t, q), (t > 7.0) & (t < 21.7)
        print("%-38s %6.0f %6.0f   largest %.0f and %.0f m3/s   ratio %.2f %.2f" % (tag, *v, -q[k].min(), q[k].max(), v[0] / obs[0], v[1] / obs[1]))
    print("\nRoughness that closes the momentum balance of the observed M2 tide, by reach")
    a, b = roughness(sec), roughness(none)
    print("%-38s %s" % ("reach (km)", "".join("%10s" % ("%.0f-%.0f" % v[:2]) for v in a)))
    for tag, v in (("with flats and marshes", a), ("without flats and marshes", b)):
        print("%-38s %s" % (tag, "".join("%10.4f" % r[2] for r in v)))
    return along(sec, a), along(none, b)


def main():
    import plot_results as P
    g = mi.Grid(mi.BASE)
    sec, half, none = (sections(g, marsh=f) for f in (1.0, 0.5, 0.0))
    tide = next(s["tide"] for s in P.ST if s["station"] == mi.BOUNDARY)
    k = int(round(place(sec, *BRIDGE) / DS))
    below, above = (dict(sec, vol=np.vstack([a["vol"][:k], b["vol"][k:]])) for a, b in ((none, sec), (sec, none)))
    fit, fit0 = balance(sec, none)
    print()
    print("1D model: amplitude calculated / observed, mean (min-max) of the %d stations compared; mean lag difference (min, positive = late);" % len(P.CMP))
    print("mean level at Trenton (m). %.1f km, %d reaches" % (sec["s"][-1] / 1000.0, sec["nb"]))
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:         # 条件ごとに独立なので並べて計算する
        for title, setup, rows in (
                ("M2, M4 and M6 at the boundary, 6 days", (("M2", "M4", "M6"), 6, 96.0, P.SHORT, ("M2",)),
                 (("reference (n 0.025)", sec, {}), ("n 0.015", sec, {"n": 0.015}), ("n 0.020", sec, {"n": 0.020}), ("n 0.030", sec, {"n": 0.030}),
                  ("half the storage on flats and marshes", half, {}), ("no storage on flats and marshes", none, {}), ("half the river flow", sec, {"q": 0.5}),
                  ("no advection", sec, {"advection": False}), ("no M4 or M6 at the boundary", sec, {"tide": dict(tide, M4=(0.0, 0.0), M6=(0.0, 0.0))}))),
                ("7 constituents at the boundary, 32 days", (tuple(mi.SPEED), 32, P.SPIN, P.FIT, ("M2", "K1", "O1")),
                 (("reference (n 0.025)", sec, {}), ("n 0.020", sec, {"n": 0.020}), ("roughness from the observed tide", sec, {"n": fit}),
                  ("half the storage on flats and marshes", half, {}), ("no storage on flats and marshes", none, {}),
                  ("no storage there, roughness from tide", none, {"n": fit0}), ("no storage below the bridge", below, {}),
                  ("no storage above the bridge", above, {})))):
            print("\n" + title)
            for line in pool.map(row, [(g, *r, *setup) for r in rows]):
                print(line, flush=True)


def check():
    """長方形の水路で、理論解と比べる"""
    import plot_results as P

    def channel(nb, width, depth):
        h, one = E0 + DE * np.arange(NE) + depth, np.ones((nb, 1))
        s = np.arange(nb * 10) * DS / 10.0
        return {"s": s, "xy": np.column_stack([0.0 * s, s]) + np.array(mi.latlon_to_utm(*mi.SCHUYLKILL)), "nb": nb,
                "vol": one * (h * width * DS), "A": one * (h * width), "K": one * (width * h ** (5.0 / 3.0))}
    k = np.radians(mi.SPEED["M2"]) / 3600.0 / np.sqrt(G * 10.0)
    for nb in (40, 60):                                                     # 上流端は、最後の水位の点の半区間先
        t, out = run(channel(nb, 1000.0, 10.0), 1e-3, ("M2",), 20, tide={"M2": (0.02, 0.0)}, q=0.0, advection=False)
        a = P.harmonics(t, out[:, -1], 240.0, 480.0, {"M2": mi.SPEED["M2"]})[1]["M2"][0]
        print("standing wave, %d km, depth 10 m: amplitude at the head %.5f m (theory %.5f)" % (nb, a, 0.02 * np.cos(0.5 * k * DS) / np.cos(k * (nb - 0.5) * DS)))
    q, n, eta = mi.mean_flow("01463500"), 0.025, 0.0
    t, out = run(channel(60, 500.0, 8.0), n, ("M2",), 20, tide={"M2": (0.0, 0.0)}, advection=False)
    for _ in range(59):
        eta += DS * (q * n / 500.0) ** 2 / (8.0 + eta) ** (10.0 / 3.0)
    print("steady flow, 60 km, depth 8 m: level at the head %.4f m (theory %.4f)" % (out[-1][-1], eta))
    g, names = mi.Grid(mi.BASE), ("M2", "M4", "M6")                         # 粗度 0.025 の計算の結果を観測の代わりにして、粗度を求め直す
    sec = sections(g)
    res = at_stations(g, sec, *run(sec, 0.025, names, 6), P.harmonics, 96.0, 144.0, P.SHORT)
    fit = roughness(sec, {s["station"]: {c: r[1][c] for c in names} for s, r in zip(P.ST, res)})
    print("roughness recovered from a run with n 0.025, by reach: %s" % " ".join("%.4f" % v[2] for v in fit))


if __name__ == "__main__":
    check() if sys.argv[1:] == ["check"] else main()
