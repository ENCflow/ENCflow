#!/usr/bin/env python3
"""teton_dam: 米国地質調査所の標高と水路網を取り寄せ、terrain/ のファイルを作る(要ネットワーク。約 200 MB)

  python3 fetch_terrain.py            取り寄せて(work/ に置く。2 回目からは取り寄せない)、terrain/ を書く

terrain/ は同梱してあるので、例題を動かすだけなら要らない。標高のデータは更新されることがあるので、取り直すと値が変わりうる。

取り寄せ先(どちらも米国地質調査所。公有):
  標高    3D Elevation Program (3DEP)  https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer
  水路網  National Hydrography Dataset (NHD)  https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer

座標は UTM 12 帯(NAD83、EPSG:26912)、標高は NAVD88 (m)。書くファイル(terrain/。<R> は格子間隔 100・200 m。北の行から)
  z_<R>m.txt.gz        標高。川の水面を除いた 10 m 格子の値の平均(洪水の後にできた国道 20 号の盛土は取り除く)
  crest_<R>m.txt.gz    盛土・堤防の天端の標高。平均の標高では消える所だけ(ほかは 0)
  mask_<R>m.txt.gz     計算範囲(1 = 計算する)
  channel_<R>m.csv     河道のセル: 列、行(1 始まり)、種類(1 = 川、2 = 峡谷の谷底)、幅、河床の標高
  rivers.csv           川の中心線(100 m ごと): 川の名前、起点からの距離、位置、水面の標高、河床の標高、川幅
"""
import csv
import gzip
import heapq
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT, WORK = os.path.join(HERE, "terrain"), os.path.join(HERE, "work")
X0, Y1, NI, NJ = 396000.0, 4874000.0, 6400, 7200               # 範囲の北西の角と、10 m 格子の大きさ(64 km × 72 km)
GRIDS = (100, 200)                                             # 作る格子の間隔 (m)
FT, DATUM = 0.3048, 1.08                                       # フィート、NGVD29 → NAVD88 の差 (m)(README)
DEM = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage"
NHD = "https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer"

# 川: 名前、上流の端と下流の端の位置(いちばん近い水路の節を使う)
RIVERS = (("Snake River", (462000, 4827500), (405500, 4802000)), ("Henrys Fork", (453500, 4874000), (423900, 4845600)),
          ("Teton River", (462000, 4863500), (432800, 4861200)), ("South Teton River", (446000, 4860800), (428700, 4855500)))
SAME = {"Henrys Fork": "Cartier Slough"}                      # 今の本流が、水路網ではこの別の名前の水路を通る(もとの本流は、細い旧河道)
DEPTH = 1.4            # 標高データの水面から河床までの深さ (m)。1976 年の測量断面 9 つの平均(README)
# スネーク川の下流(起点から 83.4 km より先)の河床: (距離 km, 標高 m)。堰とダムの湛水で水面が高いので、1976 年の測量断面(21〜26)の
# 川の部分の平均の標高と、滝の上下(108.9・109.1 km)を直線で結ぶ
SNAKE_BED = ((83.4, 1449.6), (92.6, 1446.1), (97.6, 1442.1), (108.9, 1430.3), (109.1, 1423.9), (109.5, 1421.7), (116.7, 1411.0), (122.7, 1404.2))
SNAKE_SLOPE = 0.0011   # それより下流の勾配
# その区間の堰とダム(距離 km。用水の堰 2 つと、発電所のダムなど 3 つ)。1976 年の浸水図(HA-573〜575)の地形図にあるもの。前後 200 m の
# 河床は、直線まで下げずに、標高データの水面の DEPTH 下に残す
WEIRS = (90.1, 101.1, 105.0, 112.1, 115.0)
FALLS = (109.0, 109.7)       # アイダホフォールズの滝の区間 (km)。堰が川に斜めに約 650 m 続き、東側に湛水、西側に低い流路が並ぶ
LAKE = (115.0, 119.7, 150.0)  # スネーク川のうち、今はダムの湖になっている区間 (km) と、そこの 1976 年の川幅 (m)。幅は測量断面 25 から
CANYON = (5.8, 18.0)   # 峡谷の区間(テトン川の起点からの距離 km)。ダムのすぐ下から、谷が開ける所まで
X_DAM = 456420.0       # ダムの下流の端(これより東は計算しない)
FLOOR = 10.0           # 谷底とみなす高さ(川の水面から m)。峡谷の水深 15〜23 m の半分ほど
CANAL = 1.0            # 水面の標高が本川の水面よりこれ以上高い水路(堤防の外の用水路)は、川に含めない (m)
SHARE = 0.15           # 水面(谷底)の占める割合がこれ以上のセルを河道のセルにする
CREST_TOL = 0.3        # 天端が、両側のセルの平均の標高よりこれ以上高ければ残す (m)
# 国道 20 号の自動車専用道路(レックスバーグの西)の中心線。洪水の後にできた道路で、1976 年の浸水図(HA-569)では畑なので、
# 盛土を取り除く。位置は USGS The National Map の道路のデータから
US20 = ((430334, 4842873), (431389, 4844625), (431924, 4845626), (432433, 4846375), (433933, 4848873), (434303, 4849625),
        (434556, 4850374), (434734, 4851373), (434814, 4854374), (434935, 4854874), (435176, 4855378), (435571, 4855876),
        (435870, 4856129), (436962, 4856887), (437767, 4857088), (438450, 4857366), (438696, 4857624), (440234, 4859872))
HALF = 90.0            # 取り除く幅の半分 (m)


# ---- 取り寄せ -----------------------------------------------------------------------------------------------------------
def get(url, path):
    if not os.path.exists(path):
        print("downloading", os.path.basename(path), flush=True)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (python-urllib)"})
        for wait in (5, 20, 60, None):                         # サーバーの一時的なエラーは、間を置いてやり直す
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    body = r.read()
                break
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                if wait is None:
                    raise SystemExit("download failed: %s" % e)
                print("  %s; retrying in %d s" % (e, wait), flush=True)
                time.sleep(wait)
        with open(path, "wb") as fp:
            fp.write(body)
    with open(path, "rb") as fp:
        return fp.read()


def dem10():
    """10 m 格子の標高 (NY*M, NX*M)。北の行から"""
    z = np.empty((NJ, NI), np.float32)
    ni, nj = 1600, 1200                                        # 1 回に取る大きさ
    for a in range(0, NI, ni):
        for b in range(0, NJ, nj):
            box = (X0 + a * 10, Y1 - (b + nj) * 10, X0 + (a + ni) * 10, Y1 - b * 10)
            q = dict(bbox="%.0f,%.0f,%.0f,%.0f" % box, bboxSR=26912, imageSR=26912, size="%d,%d" % (ni, nj), format="bsq", pixelType="F32",
                     interpolation="RSP_BilinearInterpolation", noDataInterpretation="esriNoDataMatchAny", f="image")
            raw = get(DEM + "?" + urllib.parse.urlencode(q), os.path.join(WORK, "dem_%.0f_%.0f.bsq" % (box[0], box[1])))
            if len(raw) < 4 * ni * nj:
                raise SystemExit("unexpected reply from the elevation service: %d bytes" % len(raw))
            z[b:b + nj, a:a + ni] = np.frombuffer(raw, "<f4", ni * nj).reshape(nj, ni)
    if not (z.min() > 1300 and z.max() < 2500):
        raise SystemExit("unexpected elevations %.1f - %.1f m" % (z.min(), z.max()))
    return z


def remove_road(z):
    """道路の中心線から HALF m までの標高を、その両側の標高を結ぶ直線に置き換える"""
    p = np.array(US20, float)
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    q = np.arange(0, t[-1], 10.0)
    p = np.c_[np.interp(q, t, p[:, 0]), np.interp(q, t, p[:, 1])]
    i0, i1, j0, j1 = int((p[:, 0].min() - 200 - X0) / 10), int((p[:, 0].max() + 200 - X0) / 10), int((Y1 - p[:, 1].max() - 200) / 10), int((Y1 - p[:, 1].min() + 200) / 10)
    x, y = np.meshgrid(X0 + (np.arange(i0, i1) + 0.5) * 10, Y1 - (np.arange(j0, j1) + 0.5) * 10)
    k = nearest(p, x.ravel(), y.ravel(), HALF)
    k, x, y, (j, i) = k[k >= 0], x.ravel()[k >= 0], y.ravel()[k >= 0], np.unravel_index(np.where(k >= 0)[0], x.shape)
    d = np.gradient(p, axis=0)
    n = np.c_[-d[:, 1], d[:, 0]] / np.hypot(d[:, 0], d[:, 1])[:, None]                # 中心線に直角の向き
    side = lambda s: z[((Y1 - p[:, 1] - s * n[:, 1]) / 10).astype(int), ((p[:, 0] + s * n[:, 0] - X0) / 10).astype(int)]
    a, b = (np.median([side(s * w) for w in (HALF + 10, HALF + 20, HALF + 30)], axis=0) for s in (-1, 1))
    s = (x - p[k, 0]) * n[k, 0] + (y - p[k, 1]) * n[k, 1]
    new = a[k] + (b[k] - a[k]) * (s + HALF) / (2 * HALF)
    print("US-20: %d cells of 10 m, mean change %.2f m, largest cut %.2f m" % (len(k), (new - z[j0 + j, i0 + i]).mean(), (z[j0 + j, i0 + i] - new).max()))
    z[j0 + j, i0 + i] = new


def nhd(layer, where, name):
    q = dict(geometry="396000,4802000,460000,4874000", geometryType="esriGeometryEnvelope", inSR=26912, outSR=26912,
             spatialRel="esriSpatialRelIntersects", f="geojson", returnGeometry="true", outFields="*", where=where)
    d = json.loads(get("%s/%d/query?%s" % (NHD, layer, urllib.parse.urlencode(q)), os.path.join(WORK, name)))
    return [({k.lower(): v for k, v in f["properties"].items()}, f["geometry"]) for f in d["features"]]


# ---- 川 -----------------------------------------------------------------------------------------------------------------
def water_mask():
    """川の水面(NHD の StreamRiver の多角形)の 10 m 格子。セルの中心が中にあるか(偶奇の規則)"""
    w = np.zeros((NJ, NI), bool)
    for prop, g in nhd(9, "1=1", "nhd_area.json"):
        if prop["ftype"] != 460:
            continue
        for poly in g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]:
            e = []                                             # 辺 (行の座標で y の小さい端・大きい端と、その列の座標)
            for ring in poly:
                p = np.array(ring, float)[:, :2]
                c, r = (p[:, 0] - X0) / 10 - 0.5, (Y1 - p[:, 1]) / 10 - 0.5
                e.append(np.c_[r[:-1], c[:-1], r[1:], c[1:]])
            e = np.vstack(e)
            s = e[:, 0] > e[:, 2]
            e[s] = e[s][:, [2, 3, 0, 1]]
            for j in range(max(0, int(np.ceil(e[:, 0].min()))), min(NJ - 1, int(np.floor(e[:, 2].max()))) + 1):
                k = (e[:, 0] <= j) & (e[:, 2] > j)
                x = np.sort(e[k, 1] + (j - e[k, 0]) / (e[k, 2] - e[k, 0]) * (e[k, 3] - e[k, 1]))
                for a, b in zip(x[::2], x[1::2]):
                    w[j, max(0, int(np.ceil(a))):max(0, int(np.floor(b)) + 1)] = True
    return w


def centre_line(name, start, end, w):
    """名前のある水路をつないで、上流から下流への中心線を 100 m ごとの点にする。流れが分かれる所では、水面の多角形 w の中を通る本流を選ぶ"""
    key = lambda p: (round(p[0]), round(p[1]))
    graph = {}
    for prop, g in nhd(6, " OR ".join("GNIS_NAME LIKE '%%%s%%'" % n for n in ("Snake River", "Henrys Fork", "Teton River", "Cartier Slough")),
                       "nhd_line.json"):
        if prop["gnis_name"] in (name, SAME.get(name)):
            for a in g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]:
                a = np.array(a, float)[:, :2]
                i, j = np.clip((a[:, 0] - X0) / 10, 0, NI - 1).astype(int), np.clip((Y1 - a[:, 1]) / 10, 0, NJ - 1).astype(int)
                d = np.hypot(*np.diff(a, axis=0).T).sum() * (3 - 2 * w[j, i].mean())      # 水面の外を通る水路は、3 倍の長さとみなす
                graph.setdefault(key(a[0]), []).append((key(a[-1]), d, a))
                graph.setdefault(key(a[-1]), []).append((key(a[0]), d, a[::-1]))
    s, t = (min(graph, key=lambda q: (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2) for p in (start, end))
    dist, prev, heap = {s: 0.0}, {}, [(0.0, s)]
    while heap:
        d, u = heapq.heappop(heap)
        if u == t:
            break
        for v, w, a in graph[u]:
            if d + w < dist.get(v, 1e18):
                dist[v], prev[v] = d + w, (u, a)
                heapq.heappush(heap, (d + w, v))
    parts = []
    while t != s:
        t, a = prev[t]
        parts.insert(0, a)
    p = np.vstack([parts[0]] + [a[1:] for a in parts[1:]])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    q = np.arange(0, s[-1], 100.0)
    return np.c_[np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])], q / 1000


def nearest(points, x, y, limit):
    """各点からいちばん近い中心線の点の番号(limit m より遠ければ −1)"""
    out = np.full(len(x), -1, int)
    for a in range(0, len(x), 4000):
        d = (x[a:a + 4000, None] - points[None, :, 0]) ** 2 + (y[a:a + 4000, None] - points[None, :, 1]) ** 2
        k = d.argmin(1)
        out[a:a + 4000] = np.where(d[np.arange(len(k)), k] < limit ** 2, k, -1)
    return out


def rivers(z, w):
    """中心線の点ごとの (川の番号, 距離 km, x, y, 水面, 河床, 川幅) と、川の水面の 10 m のセルごとの、いちばん近い点の番号(川でなければ −1)"""
    rows = []
    for n, (name, a, b) in enumerate(RIVERS):
        p, km = centre_line(name, a, b, w)
        ws = []
        for x, y in p:                                         # 水面: まわり 11 × 11 の 10 m のセルのうち、川の中の低い方から 1 割の値
            i, j = min(max(int((x - X0) / 10), 5), NI - 6), min(max(int((Y1 - y) / 10), 5), NJ - 6)
            q, k = z[j - 5:j + 6, i - 5:i + 6], w[j - 5:j + 6, i - 5:i + 6]
            ws.append(np.percentile(q[k], 10) if k.sum() > 3 else q.min())
        ws = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(ws, 5, "edge"), 11), axis=1)          # 橋の下などの、局所的に低い値を除く
        ws = np.minimum.accumulate(ws)                         # 下流へ向かって上がらないようにする
        bed = ws - DEPTH
        if n == 0:
            k = (km >= SNAKE_BED[0][0]) & (km <= SNAKE_BED[-1][0])
            bed[k] = np.minimum(bed[k], np.interp(km[k], *zip(*SNAKE_BED)))
            k = km > SNAKE_BED[-1][0]
            bed[k] = np.minimum(bed[k], SNAKE_BED[-1][1] - SNAKE_SLOPE * (km[k] - SNAKE_BED[-1][0]) * 1000)
            k = np.min([abs(km - a) for a in WEIRS], axis=0) < 0.25
            bed[k] = ws[k] - DEPTH
        rows += [[n, k, x, y, s, e, 0.0] for k, (x, y), s, e in zip(km, p, ws, bed)]
    r = np.array(rows)
    j, i = np.where(w)
    x, y = X0 + (i + 0.5) * 10, Y1 - (j + 0.5) * 10
    k = nearest(r[:, 2:4], x, y, 250.0)
    falls, high = (r[:, 0] == 0) & (r[:, 1] >= FALLS[0] - 1e-6) & (r[:, 1] <= FALLS[1] + 1e-6), z[j, i] > r[k, 4] + CANAL
    k[high & ~falls[k]] = -1
    top = r[np.where(falls)[0][0] - 1, 5]                      # 滝: 湛水も川に含め、河床は、湛水と低い流路の河床の、面積の重みの平均にする
    for n in np.where(falls)[0]:
        r[n, 5] = min(r[n - 1, 5], r[n, 5] + (top - r[n, 5]) * high[k == n].mean())
    s = np.where((r[:, 0] == 0) & (r[:, 1] >= LAKE[0]) & (r[:, 1] <= LAKE[1]))[0]           # 今は湖の区間は、中心線から 1976 年の川幅の半分まで
    t, q = np.arange(s[0], s[-1], 0.1), np.where((k >= s[0]) & (k <= s[-1]))[0]
    k[q[nearest(np.c_[np.interp(t, s, r[s, 2]), np.interp(t, s, r[s, 3])], x[q], y[q], LAKE[2] / 2) < 0]] = -1
    owner = np.full(w.shape, -1, np.int16)
    owner[j, i] = k
    area = np.bincount(k[k >= 0], minlength=len(r)) * 100.0
    part = np.where((r[:, 0] == 0) & (r[:, 1] > FALLS[1] + 1e-6), -1, r[:, 0])         # 滝の上と下は、別にならす
    for n in np.unique(part):                                  # 川幅: 100 m ごとの面積を、前後 1 km でならす。15 m 以上
        s, one = part == n, np.ones(21)
        r[s, 6] = np.maximum(np.convolve(area[s], one, "same") / np.convolve(np.ones(s.sum()), one, "same") / 100.0, 15.0)
    return r, owner


def canyon_floor(z, w, r):
    """峡谷の谷底(川の水面 + FLOOR m より低く、川とつながる所)の 10 m 格子と、その標高(水面は河床の深さまで下げる)"""
    s = r[(r[:, 0] == 2) & (r[:, 1] > CANYON[0]) & (r[:, 1] < CANYON[1])]
    i0, i1 = int((s[:, 2].min() - 600 - X0) / 10), int((s[:, 2].max() + 600 - X0) / 10)
    j0, j1 = int((Y1 - s[:, 3].max() - 600) / 10), int((Y1 - s[:, 3].min() + 600) / 10)
    x, y = np.meshgrid(X0 + (np.arange(i0, i1) + 0.5) * 10, Y1 - (np.arange(j0, j1) + 0.5) * 10)
    k = nearest(s[:, 2:4], x.ravel(), y.ravel(), 600.0).reshape(x.shape)
    ws = np.where(k >= 0, s[k, 4], -1e9)
    low = (z[j0:j1, i0:i1] < ws + FLOOR) & (x < X_DAM)
    seen = connected(low, [(int((Y1 - q[3]) / 10) - j0, int((q[2] - X0) / 10) - i0) for q in s if q[2] < X_DAM])
    f, zf = np.zeros_like(w), z.astype(float)
    f[j0:j1, i0:i1] = seen
    q, v = zf[j0:j1, i0:i1], w[j0:j1, i0:i1] & (k >= 0)
    q[v] = np.minimum(q[v], ws[v]) - DEPTH
    return f, zf


def connected(a, start):
    """a が真のセルのうち、start から 8 近傍でつながるもの"""
    seen, stack = np.zeros_like(a), list(start)
    while stack:
        j, i = stack.pop()
        if 0 <= j < a.shape[0] and 0 <= i < a.shape[1] and a[j, i] and not seen[j, i]:
            seen[j, i] = True
            stack += [(j + p, i + q) for p in (-1, 0, 1) for q in (-1, 0, 1)]
    return seen


# ---- 格子ごと -----------------------------------------------------------------------------------------------------------
def blocks(a, m):
    """10 m 格子の値を、m × m ずつまとめたセルの平均"""
    return a.reshape(a.shape[0] // m, m, a.shape[1] // m, m).mean(axis=(1, 3))


def channel(dx, r, owner, floor, zf):
    """河道のセル: 種類(1 = 川、2 = 峡谷の谷底、0 = 河道でない)、幅 (m)、河床の標高 (m)"""
    m = dx // 10
    f = blocks(floor.astype(float), m)
    c = f >= SHARE
    kind, width = np.where(c, 2, 0), np.where(c, f * dx, 0.0)
    bed = np.where(c, blocks(np.where(floor, zf, 0.0), m) / np.maximum(f, 1e-9), np.inf)
    for n in range(len(RIVERS)):
        k = np.where((r[:, 0] == n) & ((n != 2) | (r[:, 1] > CANYON[1] - 0.15)))[0]
        p = r[k]
        # セルより広い区間(幅を前後 1 km で平均して決める。平均の幅がセルより狭い川は、川の全体を細いとみなす)
        wide = (np.convolve(np.pad(p[:, 6], 10, "edge"), np.ones(21) / 21, "valid") >= dx) & (p[:, 6].mean() >= dx)
        if wide.any():                                         # 広い区間: 水面の占める割合を幅にする
            f = blocks(np.isin(owner, k[wide]).astype(float), m)
            c = (f >= SHARE) & (kind == 0)
            j, i = np.where(c)
            kind[c], width[c] = 1, f[c] * dx
            bed[c] = p[nearest(p[:, 2:4], X0 + (i + 0.5) * dx, Y1 - (j + 0.5) * dx, 1e9), 5]
        t = np.arange(0, len(p) - 1, 0.05)                     # 中心線の通るセルを 1 列に並べる。細い区間は、川幅をそのまま与える
        x, y, b, w = (np.interp(t, np.arange(len(p)), p[:, q]) for q in (2, 3, 5, 6))
        path = []
        for q in zip(((Y1 - y) // dx).astype(int), ((x - X0) // dx).astype(int), b, w, wide[np.round(t).astype(int)]):
            if 0 <= q[0] < kind.shape[0] and 0 <= q[1] < kind.shape[1] and (not path or path[-1][:2] != q[:2]):
                path.append(q)
        out = path[:1]
        for a, q in enumerate(path[1:], 1):                    # 角を曲がるだけのセルを省き、斜めにつなぐ
            if a + 1 < len(path) and max(abs(path[a + 1][0] - out[-1][0]), abs(path[a + 1][1] - out[-1][1])) <= 1:
                continue
            out.append(q)
        for j, i, b, w, u in out:                              # 広い区間でも、中心線の通るセルは幅を Δx/2 以上にする(水面の判定から漏れた所で川が切れない)
            if kind[j, i] != 2:
                kind[j, i], width[j, i], bed[j, i] = 1, max(width[j, i], dx / 2 if u else min(w, dx)), min(bed[j, i], b)
    return kind, width, bed


def passes(z, s0, s1):
    """窓ごとに、s0 から s1 へ 8 近傍で行く道のうち、いちばん高い所がいちばん低い道の、その高さ"""
    inf = np.float32(1e9)
    d, p = np.where(s0, z, inf), np.full((z.shape[0], z.shape[1] + 2, z.shape[2] + 2), inf, np.float32)
    while True:
        p[:, 1:-1, 1:-1] = d
        q = np.minimum(np.minimum(p[:, :, 2:], p[:, :, :-2]), p[:, :, 1:-1])                  # 左右、続けて上下で、まわり 9 つの最小
        new = np.minimum(d, np.maximum(z, np.minimum(np.minimum(q[:, 2:], q[:, :-2]), q[:, 1:-1])))
        if np.array_equal(new, d):
            return np.where(s1, d, inf).reshape(len(z), -1).min(1)
        d = new


def crests(dx, z, zc, wet, kind, mask):
    """隣り合うセルの組ごとに、10 m の標高で越えなければならない高さを求め、両側のセルの平均の標高より高ければ、天端を含む陸のセルに記録する。
    組の両端は、陸のセルでは中央部でいちばん低い 10 m のセル 1 つ、河道のセルでは川(wet)の 10 m のセル。陸のセルの端が 1 点なので、組をつないだ
    経路は 10 m の標高でもつながり、堤防がセルの中央を通っていても、抜け道ができない"""
    m, (ny, nx), river = dx // 10, zc.shape, kind > 0
    a, b = m * 3 // 10, m - 2 * (m * 3 // 10)                  # 中央部の始まりと大きさ
    k = z.reshape(ny, m, nx, m)[:, a:a + b, :, a:a + b].transpose(0, 2, 1, 3).reshape(ny, nx, b * b).argmin(2)
    j, i = np.indices((ny, nx))
    core = np.zeros(z.shape, bool)
    core[j * m + a + k // b, i * m + a + k % b] = True
    has = np.repeat(np.repeat(river & (blocks(wet.astype(float), m) > 0), m, 0), m, 1)
    core = np.where(has, wet, core)
    best, top, low = np.zeros((ny, nx)), z.reshape(ny, m, nx, m).max(axis=(1, 3)), np.where(river, -1e9, zc)
    for dj, di in ((0, 1), (1, 0), (1, 1), (1, -1)):
        h, w = m * (1 + abs(dj)), m * (1 + abs(di))
        j, i = np.where(mask)
        k = (j + dj < ny) & (i + di >= 0) & (i + di < nx)
        j, i = j[k], i[k]
        k = mask[j + dj, i + di] & ~(river[j, i] & river[j + dj, i + di])
        k &= np.maximum(top[j, i], top[j + dj, i + di]) > np.maximum(low[j, i], low[j + dj, i + di]) + CREST_TOL
        j, i = j[k], i[k]
        ia = m if di < 0 else 0
        in_a, in_b = np.zeros((h, w), bool), np.zeros((h, w), bool)
        in_a[:m, ia:ia + m] = True
        in_b[dj * m:dj * m + m, ia + di * m:ia + di * m + m] = True
        for s in range(0, len(j), 600000 // m ** 2):
            a, b = j[s:s + 600000 // m ** 2], i[s:s + 600000 // m ** 2]
            jj = a[:, None, None] * m + np.arange(h)[None, :, None]
            ii = np.minimum(b, b + di)[:, None, None] * m + np.arange(w)[None, None, :]
            c = core[jj, ii]
            v = passes(z[jj, ii], c & in_a, c & in_b)
            for q in np.where((v > np.maximum(low[a, b], low[a + dj, b + di]) + CREST_TOL) & (v < 1e8))[0]:
                pair = [(a[q], b[q]), (a[q] + dj, b[q] + di)]
                n = [(z[u * m:(u + 1) * m, t * m:(t + 1) * m] >= v[q] - 0.05).sum() for u, t in pair]
                k = 1 if river[pair[0]] else 0 if river[pair[1]] else int(n[1] > n[0])
                best[pair[k]] = max(best[pair[k]], v[q])
    return np.where(best > zc, best, 0.0)


def domain(dx, zc, kind):
    """計算範囲: 浸水図の範囲から 3.5 km まで。まわりの最高水位の痕跡より 10 m 以上高い所(川は除かない)と、ダムより上流は除く。
    ロバーツの西の低地は全体を含める"""
    ny, nx = zc.shape
    x, y = np.meshgrid(X0 + (np.arange(nx) + 0.5) * dx, Y1 - (np.arange(ny) + 0.5) * dx)
    e = np.loadtxt(os.path.join(HERE, "data_usgs", "extent_100m.txt.gz"))
    near = blocks(e, dx // 100) > 0
    p = np.pad(near, 1)
    edge = np.argwhere(near & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]))
    n = 3500 // dx
    for a, b in ((a, b) for a in range(-n, n + 1) for b in range(-n, n + 1) if a * a + b * b <= n * n):
        q = edge + (a, b)
        q = q[(q[:, 0] >= 0) & (q[:, 0] < ny) & (q[:, 1] >= 0) & (q[:, 1] < nx)]
        near[q[:, 0], q[:, 1]] = True
    with open(os.path.join(HERE, "data_usgs", "marks.csv"), encoding="utf-8") as fp:
        marks = np.array([(float(q["x_m"]), float(q["y_m"]), float(q["level_ft"]) * FT + DATUM)
                          for q in csv.DictReader(l for l in fp if l[0] != "#") if q["use"] == "1"])
    j, i = np.where(near)
    d = np.hypot(x[j, i][:, None] - marks[None, :, 0], y[j, i][:, None] - marks[None, :, 1])
    mask = np.zeros((ny, nx), bool)
    mask[j, i] = zc[j, i] < marks[np.argsort(d, axis=1)[:, :5], 2].max(1) + 10.0             # いちばん近い 5 つの痕跡の、最も高い水位から
    mask |= near & (kind > 0)
    mask |= (zc < 1458.0) & (x > 401000) & (x < 412000) & (y > 4840000) & (y < 4853000)
    return connected(mask & (x < X_DAM + 30), [tuple(np.argwhere(kind == 2)[0])])


# ---- 本体 ---------------------------------------------------------------------------------------------------------------
def write(name, a, fmt):
    with open(os.path.join(OUT, name), "wb") as raw, gzip.GzipFile("", "wb", 9, raw, mtime=0) as fp:      # 作り直しても同じバイト列になる
        fp.write("".join(" ".join(fmt % v for v in row) + "\n" for row in a).encode())
    print("wrote terrain/%s (%d kB)" % (name, os.path.getsize(os.path.join(OUT, name)) / 1000), flush=True)


def main():
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    z, w = dem10(), water_mask()
    remove_road(z)
    r, owner = rivers(z, w)
    with open(os.path.join(OUT, "rivers.csv"), "w", encoding="utf-8") as fp:
        fp.write("# centre lines every 100 m (USGS NHD) and water surface of the 10 m terrain (USGS 3DEP). UTM zone 12 (NAD83), NAVD88\n")
        fp.write("river,km,x_m,y_m,water_m,bed_m,width_m\n")
        for q in r:
            fp.write("%s,%.1f,%.0f,%.0f,%.2f,%.2f,%.0f\n" % (RIVERS[int(q[0])][0], *q[1:]))
    floor, zf = canyon_floor(z, w, r)
    line = np.zeros_like(w)                                    # 中心線の通る 10 m のセル
    for n in range(len(RIVERS)):
        p = r[r[:, 0] == n]
        t = np.arange(0, len(p) - 1, 0.05)
        i, j = (((np.interp(t, np.arange(len(p)), p[:, q]) - a) * b) // 10 for q, a, b in ((2, X0, 1), (3, Y1, -1)))
        k = (j >= 0) & (j < NJ) & (i >= 0) & (i < NI)
        line[j[k].astype(int), i[k].astype(int)] = True
    wet = (owner >= 0) | line | floor
    for dx in GRIDS:
        m = dx // 10
        land = blocks((~w).astype(float), m)
        zc = np.where(land > 0, blocks(np.where(w, 0.0, z), m) / np.maximum(land, 1e-9), blocks(z.astype(float), m))
        kind, width, bed = channel(dx, r, owner, floor, zf)
        mask = domain(dx, zc, kind)
        kind[~mask] = 0
        crest = crests(dx, z, zc, wet, kind, mask)
        write("z_%dm.txt.gz" % dx, np.where(mask, zc, 0.0), "%.2f")
        write("crest_%dm.txt.gz" % dx, np.where(mask & (kind == 0), crest, 0.0), "%.2f")
        write("mask_%dm.txt.gz" % dx, mask, "%d")
        with open(os.path.join(OUT, "channel_%dm.csv" % dx), "w", encoding="utf-8") as fp:
            fp.write("# channel cells of the %d m grid. kind 1: river, 2: floor of the canyon. width and bed elevation (NAVD88) in metres\n" % dx)
            fp.write("i,j,kind,width_m,bed_m\n")
            for j, i in np.argwhere(kind > 0):
                fp.write("%d,%d,%d,%.1f,%.2f\n" % (i + 1, j + 1, kind[j, i], width[j, i], bed[j, i]))
        print("%d m grid: %d cells in the domain, %d channel cells, %d cells with a crest" % (dx, mask.sum(), (kind > 0).sum(), ((crest > 0) & (kind == 0)).sum()), flush=True)


if __name__ == "__main__":
    main()
