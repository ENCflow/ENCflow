#!/usr/bin/env python3
"""delaware_tide: 川を横断の方向に平均した 1 次元の計算(合わない所の原因を切り分けるための、ENCflow と独立の計算)

  python3 model_1d.py       条件を変えた 1 次元の計算を、観測所の調和定数と比べた表(標準出力。英語。1 分ほど)
  python3 model_1d.py check この計算そのものを、理論解(摩擦のない水路の定在波、一定の流量の水面勾配)と比べる

ENCflow の base と同じ標高(200 m 格子)・粗度・境界の潮位・流量を使い、計算方法だけを変える。ここでも同じようにずれるなら、原因は
ENCflow の計算方法ではなく、与えた地形・粗度・潮位か、2 乗の摩擦の式にある。

  道       境界の観測所から上流端まで、深い所を通る線
  貯留     すべての計算セル(干潟・湿地・支川を含む)を、最も近い道の点へ割り当て、区間(DS)ごとに、水位と体積の表を作る。
           標高 MARSH より高いセルの体積は、割合(marsh)を掛けて減らせる(湿地に出入りする水の量の影響を見るため)
  通水能   道に直交する横断を 100 m ごとに取り、Σ h^(5/3) Δy / n。断面積は Σ h Δy。どちらも区間の水位の表
  式       連続式と運動方程式(移流項と Manning の摩擦を含む)。流量と水位を互い違いに置き、時間は陽に進める(摩擦だけ陰的)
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


def run(sec, n, names, days, tide=None, q=1.0, advection=True, dt=20.0):
    """(時刻 h, 区間ごとの水位)。n は粗度係数(1 つの値か、区間ごとの値)。10 分ごと"""
    tide = tide or next(s["tide"] for s in mi.stations() if s["station"] == mi.BOUNDARY)
    nb, vol, area, conv = sec["nb"], sec["vol"], sec["A"], sec["K"] / np.broadcast_to(n, sec["nb"])[:, None]
    af, kf = 0.5 * (area[1:] + area[:-1]), 1.0 / np.sqrt(0.5 * (1.0 / conv[1:] ** 2 + 1.0 / conv[:-1] ** 2))
    r, f, eta, flow = np.arange(nb), np.arange(nb - 1), np.zeros(nb), np.zeros(nb + 1)      # flow[k] は区間 k−1 と k の間。正は上流向き
    v = vol[r, int(round(-E0 / DE))].copy()
    qd, qs = (q * mi.mean_flow(site) for site in ("01463500", "01474500"))
    x, y = mi.latlon_to_utm(*mi.SCHUYLKILL)
    ks = int(sec["s"][np.argmin(np.hypot(sec["xy"][:, 0] - x, sec["xy"][:, 1] - y))] // DS)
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


def main():
    import plot_results as P
    g = mi.Grid(mi.BASE)
    sec, half, none = (sections(g, marsh=f) for f in (1.0, 0.5, 0.0))
    tide = next(s["tide"] for s in P.ST if s["station"] == mi.BOUNDARY)
    print("1D model: amplitude calculated / observed, mean (min-max) of the %d stations compared; mean lag difference (min, positive = late);" % len(P.CMP))
    print("mean level at Trenton (m). %.1f km, %d reaches" % (sec["s"][-1] / 1000.0, sec["nb"]))
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:         # 条件ごとに独立なので並べて計算する
        for title, setup, rows in (
                ("M2, M4 and M6 at the boundary, 6 days", (("M2", "M4", "M6"), 6, 96.0, P.SHORT, ("M2",)),
                 (("reference (n 0.025)", sec, {}), ("n 0.015", sec, {"n": 0.015}), ("n 0.020", sec, {"n": 0.020}), ("n 0.030", sec, {"n": 0.030}),
                  ("half the storage on flats and marshes", half, {}), ("no storage on flats and marshes", none, {}), ("half the river flow", sec, {"q": 0.5}),
                  ("no advection", sec, {"advection": False}), ("no M4 or M6 at the boundary", sec, {"tide": dict(tide, M4=(0.0, 0.0), M6=(0.0, 0.0))}))),
                ("7 constituents at the boundary, 32 days", (tuple(mi.SPEED), 32, P.SPIN, P.FIT, ("M2", "K1", "O1")),
                 (("reference (n 0.025)", sec, {}), ("n 0.020", sec, {"n": 0.020}), ("half the storage on flats and marshes", half, {}),
                  ("no storage on flats and marshes", none, {})))):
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


if __name__ == "__main__":
    check() if sys.argv[1:] == ["check"] else main()
