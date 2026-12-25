#!/usr/bin/env python3
"""計算と現地の計測の比較の値(plot_results.py と README の表が使う)

  python3 compare.py [ケース ...]   比較の表(英語)。ケースを書かなければ、計算の終わったすべてのケース
  python3 compare.py align          計測点を格子の海岸線に合わせる平行移動(下の SHIFT)を求め直す
  python3 compare.py travel         波源の縁から北海道の海岸まで、長波の速さで進む最短の時間(約 10 秒。base の結果が要る)

計算の遡上高: 計算の間に水深が WET 以上になった陸のセルの、標高と最大の水深の和(水面の高さ)。水の届かない陸に接する海のセル
  (格子より狭い浜や崖)も、最高水位を遡上高とみなす。細かい格子がある所は、その値だけを使う
計測点との組: 計測点に最も近い、水の届いたセル。REACH より遠ければ比べない
K と κ(相田 1977): 比 = 計測 / 計算 の幾何平均と幾何標準偏差。K > 1 は計算が低い。海岸ごとの区分は、波源モデルを作った
  Takahashi ら(1994)の図 16 から読んだ
ERR(NTHMP 2012): 19 の区間ごとに、計測と計算の遡上高の最小・平均・最大を比べた相対誤差(下の err)
"""
import heapq
import os
import sys

import numpy as np

import make_init as mi

HERE = os.path.dirname(os.path.abspath(__file__))
WET = 0.05                                                 # 水が届いたとみなす水深 (m)
REACH = 0.5                                                # 計測点とセルの組を作る距離の上限 (km)
BAND = 3                                                   # 子格子の外周の境界帯の幅(セル)。親の値なので使わない
# 経緯度 → b の南西の角を原点とする km。角の経緯度は、配布の説明にある区分 B1 の値(そこから 1 行 1 列内側が b)
CORNER = (139 + 23.22 / 60, 42 + 0.16 / 60)
DEGREE = (82.68, 111.08)                                   # 経度・緯度 1 度の長さ (km)。北緯 42.13 度
SHIFT = {"runup": (0.14, -0.08), "nthmp": (0.04, 1.18)}    # 海岸線に最もよく乗る平行移動 (km)
COASTS = ("west", "south", "east", "north")
# Takahashi ら(1994)の図 16(TUNAMI-N2、同じ波源と 450・150・50 m の格子)の K と κ
TAKAHASHI = {"all": (1.048, 1.469), "west": (1.163, 1.426), "south": (0.978, 1.304), "east": (0.832, 1.554), "north": (1.237, 1.345)}
# NTHMP(2012)の 19 の区間: 経度、緯度(表 1-11)、計測の幅 (m。図 2-24。Kato・Tsuji 1994)、ALASKA モデルの計算の幅(図 2-24)、
# 7 つのモデルの ERR の平均 (%。表 1-11)
REGIONS = ((139.4292117, 42.18818149, (5.6, 9.0), (4.5, 9.0), 5), (139.4111857, 42.16276287, (5.1, 7.0), (6.1, 9.7), 8),
           (139.4182612, 42.13740439, (13.0, 13.0), (7.3, 12.9), 27), (139.4280358, 42.09301238, (12.6, 12.6), (9.5, 15.7), 7),
           (139.4262450, 42.11655479, (16.3, 16.3), (9.9, 14.6), 6), (139.4237147, 42.10041415, (30.6, 30.6), (17.2, 21.5), 6),
           (139.4289018, 42.07663658, (18.7, 18.7), (8.9, 15.1), 15), (139.4278534, 42.06546152, (22.8, 22.8), (3.3, 15.7), 10),
           (139.4515399, 42.04469655, (12.4, 12.4), (5.1, 19.5), 0), (139.4565284, 42.05169226, (3.2, 10.2), (4.9, 8.8), 8),
           (139.4720138, 42.05808988, (8.3, 13.2), (6.3, 18.0), 2), (139.5150461, 42.21524909, (5.7, 9.6), (4.3, 8.7), 10),
           (139.5545494, 42.22698164, (8.7, 11.1), (3.9, 8.3), 14), (139.4934307, 42.06450128, (4.8, 4.8), (4.7, 17.7), 74),
           (139.5474599, 42.18744879, (3.3, 3.3), (2.7, 5.5), 14), (139.5258982, 42.17101221, (3.4, 3.4), (4.7, 9.9), 11),
           (139.5625242, 42.21198369, (5.0, 5.0), (2.6, 4.9), 15), (139.5190997, 42.11305805, (3.4, 3.4), (4.3, 9.6), 34),
           (139.5210766, 42.15137635, (6.8, 7.7), (3.0, 8.2), 19))
# 証言と水に浸かった時計による、津波が着いた時刻 (分。Takahashi ら 1994 の表 1) と、地名のおよその位置(経度、緯度)。論文は
# 地名だけなので、江差と岩内は検潮所、瀬棚と島牧は町と村の中心、須築と大成は地名のあたりの海岸の値
WITNESS = (("Sukki", 139.83, 42.57, 3), ("Setana", 139.85, 42.45, 5), ("Taisei", 139.85, 42.22, 5), ("Shimamaki", 140.06, 42.70, 5),
           ("Esashi", 140.13, 41.87, 11), ("Iwanai", 140.50, 42.98, 15))
MODELS = (("ALASKA", 9), ("ATFM", 15), ("FUNWAVE", 12), ("GEOCLAW", 17), ("MOST", 19), ("NEOWAVE", 17), ("SELFE", 17))   # ERR の平均 (%)


def km(lon, lat, kind):
    """経緯度 → b の南西の角からの km"""
    q = mi.GRID["b"][0] / 1000
    return ((np.asarray(lon) - CORNER[0]) * DEGREE[0] - q + SHIFT[kind][0], (np.asarray(lat) - CORNER[1]) * DEGREE[1] - q + SHIFT[kind][1])


def origin(g):
    """格子 g の南西の角 (km)"""
    if g == "b":
        return 0.0, 0.0
    if g == "a":
        return tuple(-k * mi.GRID["a"][0] / 1000 for k in mi.GRID["b"][4])
    p = mi.GRID[g][2]
    return tuple(o + k * mi.GRID[p][0] / 1000 for o, k in zip(origin(p), mi.GRID[g][4]))


def centers(g):
    """格子 g のセルの中心の x と y (km)。行 0 が南"""
    (x, y), d, (nx, ny) = origin(g), mi.GRID[g][0] / 1000, mi.GRID[g][5]
    return x + (np.arange(nx) + 0.5) * d, y + (np.arange(ny) + 0.5) * d


def done(case):
    return os.path.exists(os.path.join(HERE, "result_" + case, "a", "H9999.bil"))


def bed(case, g):
    name, _, sub = mi.CASES[case]
    return np.loadtxt(os.path.join(HERE, "input_" + name, "%s_%s.txt" % (sub.get("bed", "z"), g)))[::-1]


def bil(case, g, name="H9999"):
    nx, ny = mi.GRID[g][5]
    return np.fromfile(os.path.join(HERE, "result_" + case, g, name + ".bil"), "<f4").reshape(ny, nx)[::-1]


def probe(case, g, k):
    """プローブ k(1 始まり)の時刻 (分) と水位 (m)"""
    v = []
    with open(os.path.join(HERE, "result_" + case, g, "probes", "probe%04d.csv" % k)) as f:
        for ln in f:
            try:
                v.append([float(q) for q in ln.rstrip().rstrip(",").split(",")[:4]])
            except ValueError:
                pass
    a = np.array(v)
    return a[:, 1], a[:, 2] + a[:, 3]


def cells(case, grids=None):
    """水の届いたセル: x, y (km)、最高水位 (m)、水の先端かどうか"""
    grids = [g for g in mi.CASES[case][1] if g != "a"] if grids is None else grids
    out = []
    for g in grids:
        z, h = bed(case, g), bil(case, g)
        x, y = np.meshgrid(*centers(g))
        wet, land = h >= WET, z > 0
        dry = land & ~wet
        edge = np.zeros_like(dry)
        edge[1:] |= dry[:-1]
        edge[:-1] |= dry[1:]
        edge[:, 1:] |= dry[:, :-1]
        edge[:, :-1] |= dry[:, 1:]
        use = wet & (land | edge)
        if g != "b":
            use[:BAND] = use[-BAND:] = use[:, :BAND] = use[:, -BAND:] = False
        for c in grids:                                    # 子格子の内側は、子の値を使う
            if mi.GRID[c][2] == g:
                (a, b), d, (nx, ny) = origin(c), mi.GRID[c][0] / 1000, mi.GRID[c][5]
                use &= ~((x > a + BAND * d) & (x < a + (nx - BAND) * d) & (y > b + BAND * d) & (y < b + (ny - BAND) * d))
        out.append(np.c_[x[use], y[use], (z + h)[use], edge[use]])
    return np.vstack(out)


def coast(x, y):
    """海岸の区分(Takahashi ら 1994 の図 16)"""
    return np.where(y > 22.3, "north", np.where(x < 4.5, np.where(y < 7.3, "south", "west"), np.where(y < 10.4, "south", "east")))


def points():
    """東北大学の計測点: x, y (km)、遡上高 (m)、信頼度の区分(1〜3)"""
    p = np.genfromtxt(os.path.join(mi.DATA, "runup.csv"), delimiter=",", skip_header=1)
    x, y = km(p[:, 0], p[:, 1], "runup")
    return np.c_[x, y, p[:, 2:]]


def pairs(case):
    """計測点ごとの計算の遡上高 (m)。近くに水の届いたセルがなければ nan"""
    c, p = cells(case), points()
    r = np.hypot(p[:, None, 0] - c[None, :, 0], p[:, None, 1] - c[None, :, 1])
    return np.where(r.min(1) <= REACH, c[r.argmin(1), 2], np.nan)


def aida(obs, com):
    q = np.log(obs / com)
    return np.exp(q.mean()), np.exp(q.std())


def aida_by_coast(case, quality=3):
    """{海岸: (K, κ, 点の数)}"""
    p, c = points(), pairs(case)
    ok, w = np.isfinite(c) & (p[:, 3] <= quality), coast(p[:, 0], p[:, 1])
    return {k: aida(p[s, 2], c[s]) + (int(s.sum()),) for k in ("all",) + COASTS for s in [ok & ((w == k) | (k == "all"))]}


def region_of(x, y):
    """最も近い NTHMP の区間の番号(0 始まり)"""
    rx, ry = km([r[0] for r in REGIONS], [r[1] for r in REGIONS], "nthmp")
    return np.hypot(np.asarray(x)[:, None] - rx, np.asarray(y)[:, None] - ry).argmin(1)


def err(e, m):
    """NTHMP(2012)の相対誤差。e・m は計測と計算の (最小, 平均, 最大)"""
    if e[0] <= m[1] <= e[2]:
        return 0.0
    k = int(np.argmin([abs(a - b) for a, b in zip(e, m)]))
    return abs(e[k] - m[k]) / e[k]


def regions(case, tohoku=True):
    """区間ごとの、計測(東北大学の点。点のない区間と tohoku = False では Kato・Tsuji の値)と計算の (最小, 平均, 最大) と ERR"""
    p, c = points(), cells(case)
    c = c[c[:, 3] > 0]
    kp, kc, out = region_of(p[:, 0], p[:, 1]), region_of(c[:, 0], c[:, 1]), []
    for k, r in enumerate(REGIONS):
        e, m = p[(kp == k) & tohoku, 2], c[kc == k, 2]
        e = (e.min(), e.mean(), e.max()) if len(e) else (r[2][0], np.mean(r[2]), r[2][1])
        m = (m.min(), m.mean(), m.max())
        out.append((e, m, err(e, m), int((kp == k).sum())))
    return out


def err_at_points(case):
    """区間の海岸全体ではなく、計測点に最も近いセルの値だけで比べた ERR の平均(計測点のある区間)"""
    p, c = points(), pairs(case)
    ok, k = np.isfinite(c), region_of(p[:, 0], p[:, 1])
    return np.mean([err(*((q.min(), q.mean(), q.max()) for q in (p[s, 2], c[s]))) for n in np.unique(k[ok]) for s in [ok & (k == n)]])


def highest(case, box, grids=None):
    """範囲 (x0, x1, y0, y1) (km) の最高の遡上高と位置。範囲にセルの中心がなければ(150 m だけの格子の谷筋)nan"""
    c = cells(case, grids)
    c = c[(c[:, 0] > box[0]) & (c[:, 0] < box[1]) & (c[:, 1] > box[2]) & (c[:, 1] < box[3])]
    if not len(c):
        return (np.nan,) * 3
    k = c[:, 2].argmax()
    return c[k, 2], c[k, 0], c[k, 1]


def lab():
    """ケース lab(模型実験の地形に base の沖の波を入れる。valley_lab.py)の最高の遡上高 (m)。初めの水面からの高さを、実物の寸法に直した値"""
    z = np.loadtxt(os.path.join(HERE, "input_lab", "z.txt"))
    h = np.fromfile(os.path.join(HERE, "result_lab", "H9999.bil"), "<f4").reshape(z.shape)
    return 400 * (z + h)[(z > 0) & (h >= 0.0005)].max()


# 場所ごとの最高の遡上高を読む範囲 (km): モナイの谷(計測点のある谷筋だけ。両隣の崖を入れない)、青苗の岬、初松前
PLACES = {"valley": (2.90, 3.05, 11.69, 11.75), "aonae": (4.6, 6.0, 4.9, 6.8), "hatsumatsumae": (6.8, 9.2, 7.0, 8.8)}
TIP = (5.2, 5.6, 4.8, 5.2)                                 # 青苗の岬の先端の海 (km)
# 外れがまとまっている所: 海岸の区分と範囲 (km)
PARTS = {"northern tip": ("north", 13.3, 15, 25, 27), "south of the eastern coast": ("east", 10, 12, 10.4, 14.5), "Matsue": ("south", 8.2, 9.4, 7, 10.4)}


def tip(minutes, case="base"):
    """青苗の岬の先端の海の、最も高い水位 (m)。1 分おきの分布(base だけが書く)から"""
    z, (x, y) = bed(case, "c1"), np.meshgrid(*centers("c1"))
    s = (z < 0) & (x > TIP[0]) & (x < TIP[1]) & (y > TIP[2]) & (y < TIP[3])
    return [(z + bil(case, "c1", "H%04d" % t))[s].max() for t in minutes]


def align():
    """計測点が b・c1・c23 の海岸線(地震の前の標高 0 m)に最もよく乗る平行移動 (km)。距離は 0.5 km で頭打ちにした二乗平均で比べる"""
    c = []
    for g in ("c1", "c23", "b"):
        z = np.loadtxt(os.path.join(HERE, "input_base", "z0_%s.txt" % g))[::-1]
        x, y = centers(g)
        for a, b, s in ((z, z[:, 1:], 1), (z.T, z.T[:, 1:], 0)):
            j, i = np.where((a[:, :-1] > 0) != (b > 0))
            f = i + a[j, i] / (a[j, i] - a[j, i + 1])
            q = np.c_[np.interp(f, np.arange(len(x)), x), y[j]] if s else np.c_[x[j], np.interp(f, np.arange(len(y)), y)]
            if g == "b":
                for k in ("c1", "c23"):
                    u, v = centers(k)
                    q = q[~((q[:, 0] > u[0]) & (q[:, 0] < u[-1]) & (q[:, 1] > v[0]) & (q[:, 1] < v[-1]))]
            c.append(q)
    c = np.vstack(c)
    p = np.genfromtxt(os.path.join(mi.DATA, "runup.csv"), delimiter=",", skip_header=1)
    for name, lon, lat in (("runup", p[:, 0], p[:, 1]), ("nthmp", np.array([r[0] for r in REGIONS]), np.array([r[1] for r in REGIONS]))):
        x, y = (a - s for a, s in zip(km(lon, lat, name), SHIFT[name]))

        def distance(dx, dy):
            return np.hypot(x[:, None] + dx - c[None, :, 0], y[:, None] + dy - c[None, :, 1]).min(1)
        at = (0.0, 0.0)
        for step, n in ((0.1, 15), (0.02, 6)):
            t = [(np.mean(np.minimum(distance(at[0] + i * step, at[1] + j * step), 0.5) ** 2), at[0] + i * step, at[1] + j * step)
                 for i in range(-n, n + 1) for j in range(-n, n + 1)]
            at = min(t)[1:]
        print("%-6s %3d points: shift east %+.2f km, north %+.2f km; median distance to the coastline %.0f m (without the shift %.0f m)"
              % (name, len(x), at[0], at[1], 1000 * np.median(distance(*at)), 1000 * np.median(distance(0, 0))))


def shifted(case, step=0.1):
    """計測点の位置を東西南北に step (km) ずつずらしたときの K の範囲"""
    c, p, v = cells(case), points(), []
    for dx, dy in ((0, 0), (step, 0), (-step, 0), (0, step), (0, -step)):
        r = np.hypot(p[:, None, 0] + dx - c[None, :, 0], p[:, None, 1] + dy - c[None, :, 1])
        ok = r.min(1) <= REACH
        v.append(aida(p[ok, 2], c[r.argmin(1)[ok], 2])[0])
    return min(v), max(v)


def interface(near=10):
    """入れ子の c1・c23(base)と、同じ所を 1 枚の格子で解いた値(fine)の、最高水位の差 (m)。どちらでも水の届いたセルを、陸と海、
    子格子の縁から near セル以内とその内側に分ける(外周の境界帯は除く)。値は (陸, 縁の近く) から差の配列への辞書"""
    out = {(a, b): [] for a in (True, False) for b in (True, False)}
    for g in ("c1", "c23"):
        (i, j), (nx, ny) = mi.GRID[g][4:]
        i, j = (3 * (p - q) for p, q in zip((i, j), mi.GRID["f"][4]))
        h, w = bil("base", g), bil("fine", "f")[j:j + ny, i:i + nx]
        jj, ii = np.mgrid[:ny, :nx]
        edge = np.minimum.reduce([jj, ii, ny - 1 - jj, nx - 1 - ii])
        for a, b in out:
            out[a, b].append((h - w)[((bed("base", g) > 0) == a) & (edge >= BAND) & ((edge < near) == b) & (h >= WET) & (w >= WET)])
    return {k: np.concatenate(v) for k, v in out.items()}


def crest(t, e, t0=0.0, t1=1e9):
    """t0〜t1 分の最高の水位 (m) と時刻 (分)"""
    s = (t >= t0) & (t <= t1)
    k = e[s].argmax()
    return e[s][k], t[s][k]


def rise(t, e, level):
    """水位が最初に level (m) を超える時刻 (分)。前後の点の間は直線とみなす。超えなければ nan"""
    if e.max() <= level:
        return np.nan
    k = np.argmax(e > level)
    return t[k - 1] + (level - e[k - 1]) / (e[k] - e[k - 1]) * (t[k] - t[k - 1])


def hokkaido(case="base", near=3.0):
    """北海道の海岸に接する海のセル(格子 a)のうち、WITNESS の地名から near (km) 以内のもの(所ごとの真偽の配列)。最後は海岸の全体"""
    land, (x, y) = bed(case, "a") >= 0, np.meshgrid(*centers("a"))
    shore = np.zeros_like(land)
    shore[1:] |= land[:-1]
    shore[:-1] |= land[1:]
    shore[:, 1:] |= land[:, :-1]
    shore[:, :-1] |= land[:, 1:]
    shore &= ~land & (x > 25)                              # 25 km より東は北海道
    at = [km(lon, lat, "runup") for _, lon, lat, _ in WITNESS]
    return [shore & (np.hypot(x - px, y - py) < near) for px, py in at] + [shore]


def arrivals(level, case="base"):
    """北海道の海岸に着く時刻 (分): hokkaido のセルで、水位が初めの値から level (m) より大きく変わる時刻のうち最も早いもの。
    1 分おきの分布(base だけが書く)から"""
    at = hokkaido(case)
    h = np.array([bil(case, "a", "H%04d" % t)[at[-1]] for t in range(31)])
    t = np.full(at[-1].shape, np.nan)
    t[at[-1]] = [rise(np.arange(31), q, level) for q in abs(h - h[0]).T]
    return [np.nanmin(t[s]) for s in at]


def travel(level, case="base"):
    """波源の縁(初めの水面が ±level (m) 以上の海)から hokkaido のセルまで、長波の速さ √(g h) で進む最短の時間 (分)。
    格子 a のセルの中心を 32 方向に結ぶ経路をダイクストラ法でたどる"""
    z, h, x = bed(case, "a"), bil(case, "a", "H0000"), centers("a")[0]
    sea, half = z < 0, 500 * (x[1] - x[0]) / np.sqrt(9.81 * np.maximum(h, WET))      # half: 半セルを進む時間 (s)
    steps = [(j, i, np.hypot(j, i), np.sign(j), np.sign(i)) for j in range(-3, 4) for i in range(-3, 4) if np.gcd(j, i) == 1]
    best = np.where(sea & (abs(z + h) >= level), 0.0, np.inf)
    heap = [(0.0, j, i) for j, i in zip(*np.nonzero(best == 0))]
    while heap:
        t, j, i = heapq.heappop(heap)
        if t > best[j, i] or t > 1800:
            continue
        for dj, di, d, sj, si in steps:
            m, n = j + dj, i + di
            if 0 <= m < z.shape[0] and 0 <= n < z.shape[1] and sea[m, n] and sea[j + sj, i + si]:
                u = t + d * (half[j, i] + half[m, n])
                if u < best[m, n]:
                    best[m, n] = u
                    heapq.heappush(heap, (u, m, n))
    return [best[s].min() / 60 for s in hokkaido(case)]


def gauge(name):
    """検潮記録の時刻 (分) と水位 (m)"""
    v = np.genfromtxt(os.path.join(mi.DATA, name + ".csv"), delimiter=",", skip_header=1)
    return v[:, 0], v[:, 1]


def whole(case):
    """島の海岸の最高水位が出そろうまで計算したケースか(モナイの谷だけのケースは 9 分で終わる)"""
    return float(mi.CASES[case][2].get("tt", 3600)) >= 1800


def show(cases):
    main = [c for c in cases if whole(c)]
    if main:
        q = {c: aida_by_coast(c) for c in main}
        print("Aida's K / kappa (measured / computed) by coast; the number of pairs is that of case %s" % main[0])
        print("%-22s" % "case" + "".join("%18s" % ("%s (%d)" % (k, q[main[0]][k][2])) for k in ("all",) + COASTS))
        print("%-22s" % "Takahashi et al. 1994" + "".join("     %.3f / %.3f" % TAKAHASHI[k] for k in ("all",) + COASTS))
        for c in main:
            print("%-22s" % c + "".join("     %.3f / %.3f" % q[c][k][:2] for k in ("all",) + COASTS))
        c = main[0]
        for n in (2, 1):
            v = aida_by_coast(c, n)
            print("%-22s" % ("%s, class %s only" % (c, "1-2" if n == 2 else "1")) + "".join("     %.3f / %.3f" % v[k][:2] for k in ("all",) + COASTS))
        p, o = points(), pairs(c)
        k, ok = coast(p[:, 0], p[:, 1]), np.isfinite(o)
        for name, (w, x0, x1, y0, y1) in PARTS.items():
            s = ok & (k == w) & (p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1)
            q = o[s] / p[s, 2]
            print("%s, %-26s (%2d points): measured %.1f to %.1f, computed %.1f to %.1f m (%.2f to %.2f times); K %.2f, rest of the %s coast %.2f, all other points %.2f / %.2f"
                  % (c, name, s.sum(), p[s, 2].min(), p[s, 2].max(), o[s].min(), o[s].max(), q.min(), q.max(), aida(p[s, 2], o[s])[0], w,
                     aida(*(v[ok & (k == w) & ~s] for v in (p[:, 2], o)))[0], *aida(p[ok & ~s, 2], o[ok & ~s])))
        print("%s: K of all points moves between %.3f and %.3f when the points are shifted by 0.1 km" % ((c,) + shifted(c)))
    print("\nhighest run-up (m); mean ERR (%) of the 19 regions against Tohoku Univ., the same at the measured points only, "
          "and against Kato and Tsuji; crest off the valley (m above the initial surface)")
    print("%-22s" % "case" + "".join("%10s" % v for v in ("Monai", "Aonae", "Hatsumat.", "ERR Toh.", "at points", "ERR K&T", "crest")))
    p = points()
    m = [p[(p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1), 2].max() for x0, x1, y0, y1 in PLACES.values()]
    print("%-22s" % "measured" + "".join("%10.1f" % v for v in m))
    for c in cases:
        v = [highest(c, PLACES["valley"])[0]] + [np.nan] * 5
        if whole(c):
            toh, kt = (100 * np.mean([r[2] for r in regions(c, t)]) for t in (True, False))
            v = [highest(c, PLACES[k])[0] for k in PLACES] + [toh, 100 * err_at_points(c), kt]
        t, e = probe(c, "b", 1)
        print("%-22s" % c + "".join("%10s" % ("-" if np.isnan(q) else "%.1f" % q) for q in v) + "%10.2f" % (e - e[0]).max())
    if os.path.exists(os.path.join(HERE, "result_lab", "H9999.bil")):
        v = "" if not done("valley") else "; case valley %.1f" % (highest("valley", PLACES["valley"])[0] - probe("valley", "b", 1)[1][0])
        print("valley of Monai, highest run-up above the initial surface (m): terrain of the laboratory model with the offshore wave of base (lab) %.1f%s" % (lab(), v))
    if done("base") and done("fine"):
        v = interface()
        print("highest level inside c1 and c23, nested (base) - single grid (fine), rms (m), all / within 10 cells of the edge / farther inside: "
              + "; ".join("%s %.2f / %.2f / %.2f, mean %+.2f, largest %+.1f" % ((n,) + tuple(np.mean(q**2)**0.5 for q in (u, v[a, True], v[a, False])) + (u.mean(), u[abs(u).argmax()]))
                          for n, a in (("land", True), ("sea", False)) for u in [np.concatenate((v[a, True], v[a, False]))]))
    if "valley" in cases:
        print("valley: region 6 of NTHMP (2012), minimum / mean / maximum (m): measured %.1f %.1f %.1f, computed %.1f %.1f %.1f, ERR %.0f %%"
              % ((lambda q: q[0] + q[1] + (100 * q[2],))(regions("valley")[5])))
    if not main:
        return
    c = main[0]
    print("\n%s: run-up in the 19 regions of NTHMP (2012), minimum / mean / maximum (m). KT = against Kato and Tsuji (1994)" % c)
    for k, ((e, m, r, n), q) in enumerate(zip(regions(c), regions(c, False)), 1):
        print("%2d  measured (%2d) %5.1f %5.1f %5.1f   computed %5.1f %5.1f %5.1f   ERR %3.0f %%   KT %5.1f %5.1f, ERR %3.0f %%   mean of seven models %2d %%"
              % ((k, n) + e + m + (100 * r, q[0][0], q[0][2], 100 * q[2], REGIONS[k - 1][4])))
    print("\n%s: highest and lowest level (m) and the time (min) while there is a record" % c)
    for k, name in enumerate(("esashi", "iwanai"), 1):
        o, v = gauge(name), probe(c, "a", k)
        end = min(o[0][-1], v[0][-1])
        for w in [40.0, end] if end > 40 else [end]:
            q = [crest(*u, 0, w) for u in (o, v)] + [crest(u[0], -u[1], 0, w) for u in (o, v)]
            print("%-6s until %2.0f min  highest: tide gauge %5.2f at %4.1f, computed %5.2f at %4.1f   lowest: tide gauge %5.2f at %4.1f, computed %5.2f at %4.1f"
                  % (name, w, *q[0], *q[1], -q[2][0], q[2][1], -q[3][0], q[3][1]))
            if w <= 40:                                    # NTHMP(2012)の表 1-11 a の値は、式とは違い、記録の最高と最低の差で割ると合う
                d = q[1][0] - q[0][0]
                print("%-6s error of the highest level: %.0f %% of the range of the record (as in Table 1-11 a of NTHMP 2012), %.0f %% of its highest level"
                      % (name, 100 * d / (q[0][0] + q[2][0]), 100 * d / q[0][0]))
        k = np.argmax(o[1] > 0.1)
        print("%-6s first rise above 0.1 m: tide gauge %4.1f (between the points at %.1f and %.1f), computed %4.1f"
              % (name, rise(*o, 0.1), o[0][k - 1], o[0][k], rise(*v, 0.1)))
        print("%-6s first fall below -0.1 m: tide gauge %4.1f, computed %4.1f" % (name, rise(o[0], -o[1], 0.1), rise(v[0], -v[1], 0.1)))
    for k, name in enumerate(("west of the cape of Aonae", "east of the cape of Aonae") if "c1" in mi.CASES[c][1] else (), 1):
        t, e = probe(c, "c1", k)
        print("%-26s first change by 0.5 m at %4.1f; highest until 8 min %.1f at %.1f; between 8 and 14 min %.1f at %.1f; between 14 and 25 min %.1f at %.1f"
              % ((name, rise(t, abs(e - e[0]), 0.5)) + crest(t, e, 0, 8) + crest(t, e, 8, 14) + crest(t, e, 14, 25)))
    if c == "base":
        m = range(4, 20)
        print("tip of the cape of Aonae, highest level of the sea every minute:  " + "  ".join("%d min %.1f" % q for q in zip(m, tip(m))))
        print("arrival (min) on the coast of Hokkaido; computed: the earliest change of the level by 0.5 m (0.1 m) within 3 km of the place")
        for (name, _, _, w), p, q in zip(WITNESS + (("anywhere", 0, 0, "-"),), arrivals(0.5), arrivals(0.1)):
            print("%-10s witnesses and clocks %3s   computed %4.1f (%.1f)" % (name, w, p, q))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["align"]:
        align()
    elif a == ["travel"]:
        if not done("base"):
            sys.exit("compare.py: travel needs the results of case base")
        print("shortest time (min) for a long wave from the edge of the source (initial level of 0.5 m or more) to the coast of Hokkaido, "
              "and the computed arrival (change by 0.5 m)")
        for (name, _, _, w), p, q in zip(WITNESS, travel(0.5), arrivals(0.5)):
            print("%-10s witnesses and clocks %3s   shortest %4.1f   computed %4.1f" % (name, w, p, q))
    else:
        a = a or [c for c in mi.CASES if done(c)]
        if not a or any(c not in mi.CASES for c in a):
            sys.exit("usage: python3 compare.py [case ...]\n       python3 compare.py align\n       python3 compare.py travel\n"
                     "prints the comparison with the field measurements for the finished cases")
        show(a)
