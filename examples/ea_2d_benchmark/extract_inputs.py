#!/usr/bin/env python3
"""英国環境庁の 2 次元洪水モデルのベンチマークの公式データから、例題が使う入力を data_ea2013/ に書く(Test 1〜7)。

  python3 extract_inputs.py <Benchmarking_Model_Data.zip> [data_ea2013]

公式データ: Environment Agency, SC120002 "Benchmarking the latest generation of 2D hydraulic modelling packages" の
Benchmarking_Model_Data.zip(51 MB。URL は README)。GOV.UK の公開物で、Open Government Licence v3.0。
Test 4 は平らな領域で地形のデータがなく、Test 8A・8B はこの zip に入っていない(fetch_test8.py)。

書くもの(長さ m、標高 m、時間 分):
  profiles.csv         Test 1・3 の地形の縦断(y 方向に一様。2 m 間隔)、Test 6 の水路の横断(x 方向に一様。0.05 m 間隔)、
                       Test 6 の建物が占める 0.1 m のセルの中心(ラスタの標高 0.2 m 以上)
  test2_z20.csv.gz・test2_z10.csv.gz  Test 2 の地盤高(20 m と 10 m の格子のセルの中心。北の行から)
  test5_z.csv.gz       Test 5 の計算領域のセル(50 m 格子)の番号と地盤高(セルの中心の値)
  test7_cells.csv.gz   Test 7 の計算領域のセル(20 m 格子)の番号・種類・地盤高・河道の占有率・岸の天端高
  test7_sections.csv.gz  Test 7 の河道の横断面 M013〜M054(左岸から右岸への距離と標高、平面の座標)
  series.csv           境界の時系列(Test 1・2・3・4・5・7)と Test 7 の下流端の水位流量曲線
  points.csv           出力点の座標(Test 1〜7)
依存: numpy、xlrd(Test 7 の水位流量曲線が Excel のファイルなので、この抜き出しのときだけ)
"""
import csv
import gzip
import io
import os
import re
import struct
import sys
import tempfile
import zipfile

import numpy as np

SRC = ("Derived from the data set of the 2D benchmarking exercise of the Environment Agency (project SC120002, report "
       "Neelz and Pender 2013). Contains public sector information licensed under the Open Government Licence v3.0. "
       "(c) Environment Agency")
X7, Y7, NX7, NY7, DX7 = 383400.0, 234020.0, 268, 740, 20.0      # Test 7 の格子(南西の角、セル数、格子幅)
SUB = 8                                                          # Test 7: セルの 1 辺を分ける数(占有率と河床高の平均)


# ---- 公式データの読み取り -------------------------------------------------------------------------------------------
class Archive:
    """入れ子の zip(テストごとの zip が 1 つの zip に入っている)からファイル名で中身を取り出す"""
    def __init__(self, path):
        self.files = {}
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                b = z.read(n) if n.lower().endswith(".zip") else None
                if b is None:
                    self.files[os.path.basename(n).lower()] = z.read(n)
                    continue
                with zipfile.ZipFile(io.BytesIO(b)) as y:
                    for m in y.namelist():
                        if os.path.basename(m):
                            self.files[os.path.basename(m).lower()] = (n, m, b)

    def raw(self, name):
        v = self.files[name.lower()]
        if isinstance(v, bytes):
            return v
        with zipfile.ZipFile(io.BytesIO(v[2])) as y:
            return y.read(v[1])

    def text(self, name):
        return self.raw(name).decode("latin-1").replace("\r", "")

    def rows(self, name):
        """CSV の数の行(見出しと空の行を除く)"""
        out = []
        for r in csv.reader(self.text(name).split("\n")):
            try:
                out.append([float(v) for v in r if v.strip()])
            except ValueError:
                continue
        return [r for r in out if r]


def grid(text):
    """Arc/Info ASCII grid → (z[行, 列](北の行から)、南西の角 x0, y0、格子幅)。欠測は nan"""
    f = io.StringIO(text)
    h = {}
    for _ in range(6):
        k, v = f.readline().split()
        h[k.lower()] = float(v)
    nc, nr = int(h["ncols"]), int(h["nrows"])
    z = np.array([np.array(f.readline().split(), float) for _ in range(nr)])
    assert z.shape == (nr, nc)
    d, nd = h["cellsize"], h.get("nodata_value", -9999.0)
    c = 0.0 if "xllcorner" in h else d / 2
    return np.where(z == nd, np.nan, z), h.get("xllcorner", h.get("xllcenter")) - c, h.get("yllcorner", h.get("yllcenter")) - c, d


def bilinear(g, x, y):
    """ラスタの点の値の双一次補間"""
    z, x0, y0, d = g
    zz = z[::-1]
    fx, fy = (np.asarray(x) - x0) / d - 0.5, (np.asarray(y) - y0) / d - 0.5
    ix = np.clip(np.floor(fx).astype(int), 0, z.shape[1] - 2)
    iy = np.clip(np.floor(fy).astype(int), 0, z.shape[0] - 2)
    tx, ty = fx - ix, fy - iy
    return ((1 - tx) * (1 - ty) * zz[iy, ix] + tx * (1 - ty) * zz[iy, ix + 1]
            + (1 - tx) * ty * zz[iy + 1, ix] + tx * ty * zz[iy + 1, ix + 1])


def nearest(g, x, y):
    """点を含むラスタのセルの値"""
    z, x0, y0, d = g
    c = np.floor((np.asarray(x) - x0) / d + 1e-9).astype(int)
    r = z.shape[0] - 1 - np.floor((np.asarray(y) - y0) / d + 1e-9).astype(int)
    out = np.full(np.broadcast(c, r).shape, np.nan)
    ok = (c >= 0) & (c < z.shape[1]) & (r >= 0) & (r < z.shape[0])
    out[ok] = z[r[ok], c[ok]]
    return out


def shapes(b):
    """shapefile の折れ線・多角形の点の列(形状だけ)"""
    out, p = [], 100
    while p + 8 <= len(b):
        n = struct.unpack(">ii", b[p:p + 8])[1]
        r = b[p + 8:p + 8 + 2 * n]
        p += 8 + 2 * n
        if struct.unpack("<i", r[:4])[0] in (3, 5, 13, 15, 23, 25):
            k, m = struct.unpack("<ii", r[36:44])
            s = list(struct.unpack("<%di" % k, r[44:44 + 4 * k])) + [m]
            xy = np.frombuffer(r[44 + 4 * k:44 + 4 * k + 16 * m], "<f8").reshape(-1, 2)
            out += [xy[a:c].copy() for a, c in zip(s[:-1], s[1:])]
    return out


def inside(poly, x, y):
    """多角形の内側の点(交差の数)"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    m = np.zeros(x.shape, bool)
    q = poly[-1]
    for p in poly:
        c = (p[1] > y) != (q[1] > y)
        if c.any():
            m ^= c & (x < (q[0] - p[0]) * (y - p[1]) / ((q[1] - p[1]) or 1.0) + p[0])
        q = p
    return m


# ---- Test 7(セヴァーン川の 20 m 格子) ----------------------------------------------------------------------------
def sections(t):
    """横断面: [(名前, [[距離, 標高, x, y], …])]。座標のない延長部(M030・M031)は断面の線を延ばして補う"""
    L, out, i = t.split("\n"), [], 0
    while i < len(L):
        if not re.match(r"^M\d{3}", L[i].strip()):
            i += 1
            continue
        n = int(L[i + 2])
        a = np.array([[float(v) for v in (r.split()[:2] + r.split()[-2:])] for r in L[i + 3:i + 3 + n]])
        ok = (a[:, 2] > 1000) & (a[:, 3] > 1000)
        k = np.flatnonzero(ok)
        u = (a[k[-1], 2:] - a[k[0], 2:]) / (a[k[-1], 0] - a[k[0], 0])
        a[~ok, 2:] = a[k[-1], 2:] + (a[~ok, 0] - a[k[-1], 0])[:, None] * u
        out.append((L[i].strip()[:4], a))
        i += 3 + n
    return out


def breaklines(t):
    """堤防・道路の天端の折れ線: {名前: [[x, y, 標高], …]}"""
    out, k = {}, None
    for r in csv.reader(t.split("\n")[1:]):
        if r and r[0].strip():
            k = r[0].strip()
            out[k] = []
        elif len(r) > 3 and r[1].strip():
            out[k].append([float(v) for v in r[1:4]])
    return {k: np.array(v) for k, v in out.items() if v}


def centreline(S, loc, ds=2.0):
    """断面の位置を通る滑らかな中心線(エルミート補間。接線は断面に直交)を ds m 間隔の点で返す"""
    C, T, prof = [], [], []
    for name, a in S:
        j = np.argmin(np.hypot(a[:, 2] - loc[name][0], a[:, 3] - loc[name][1]))
        u = a[-1, 2:] - a[0, 2:]                                  # 左岸 → 右岸
        u /= np.hypot(*u)
        C.append(a[j, 2:])
        T.append((-u[1], u[0]))
        prof.append((a[:, 0] - a[j, 0], a[:, 1]))                 # 中心線からの横距(右岸が正)と標高
    C, T = np.array(C), np.array(T)
    T[(T * np.gradient(C, axis=0)).sum(1) < 0] *= -1              # 下流向き
    out = []
    for i in range(len(C) - 1):
        L, last = np.hypot(*(C[i + 1] - C[i])), i == len(C) - 2
        n = int(np.ceil(1.2 * L / ds))
        w = np.arange(n + last) / n
        f = [2 * w**3 - 3 * w**2 + 1, w**3 - 2 * w**2 + w, 3 * w**2 - 2 * w**3, w**3 - w**2]
        g = [6 * w**2 - 6 * w, 3 * w**2 - 4 * w + 1, 6 * w - 6 * w**2, 3 * w**2 - 2 * w]
        P = (C[i], T[i] * L, C[i + 1], T[i + 1] * L)
        q, t = (sum(np.outer(a, b) for a, b in zip(h, P)) for h in (f, g))
        t /= np.hypot(*t.T)[:, None]
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        s /= s[-1] + (0 if last else np.hypot(*(C[i + 1] - q[-1])))
        out.append(np.c_[q, t, np.full(len(q), i), s])
    return np.vstack(out), prof


def crossings(p, q):
    """折れ線 p と q の交点: [(p の区間の位置, q の区間の位置, 点)]"""
    out = []
    for i in range(len(p) - 1):
        for j in range(len(q) - 1):
            a, b, r = p[i + 1] - p[i], q[j + 1] - q[j], q[j] - p[i]
            d = a[0] * b[1] - a[1] * b[0]
            if abs(d) > 1e-9:
                s, t = (r[0] * b[1] - r[1] * b[0]) / d, (r[0] * a[1] - r[1] * a[0]) / d
                if 0 <= s <= 1 and 0 <= t <= 1:
                    out.append((i + s, j + t, p[i] + s * a))
    return sorted(out, key=lambda v: v[0])


def floodplains(outer, bank):
    """氾濫原の多角形(外側の境界線と岸の線で囲む)と、閉じた辺(外側の境界線)"""
    P, closed = [], []
    for o, b in zip(outer, bank):
        b = b[:, :2]
        c = crossings(o, b)
        lo = next((v for v in c if v[0] < len(o) / 2), None)
        hi = next((v for v in reversed(c) if v[0] >= len(o) / 2), None)
        i0, j0 = (int(np.ceil(lo[0])), int(np.ceil(lo[1]))) if lo else (0, 0)
        i1, j1 = (int(np.floor(hi[0])) + 1, int(np.floor(hi[1])) + 1) if hi else (len(o), len(b))
        a = [lo[2][None]] if lo else []
        z = [hi[2][None]] if hi else []
        oo, bb = np.vstack(a + [o[i0:i1]] + z), np.vstack(a + [b[j0:j1]] + z)
        P.append(np.vstack([oo, bb[::-1]]))
        closed.append(np.vstack([bb[:1], oo, bb[-1:]]))
    return P, closed


def on_line(line, x, y, val):
    """折れ線までの距離と、いちばん近い点での値(線形補間)"""
    D, V = np.full(np.shape(x), np.inf), np.zeros(np.shape(x))
    for k in range(len(line) - 1):
        a, u = line[k, :2], line[k + 1, :2] - line[k, :2]
        if not u.any():
            continue
        s = np.clip(((x - a[0]) * u[0] + (y - a[1]) * u[1]) / (u @ u), 0, 1)
        d = np.hypot(x - a[0] - s * u[0], y - a[1] - s * u[1])
        m = d < D
        D[m], V[m] = d[m], (val[k] + s * (val[k + 1] - val[k]))[m]
    return D, V


def line_cells(line):
    """折れ線の通るセル(4 近傍でつながる)と、そこでの天端高の平均: {(行, 列): 値}"""
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(line[:, :2], axis=0).T))]
    t = np.arange(0, s[-1] + 0.01, 0.25)
    out, prev = {}, None
    for x, y, v in zip(*(np.interp(t, s, line[:, k]) for k in range(3))):
        c = (NY7 - 1 - int((y - Y7) // DX7), int((x - X7) // DX7))
        if prev and c[0] != prev[0] and c[1] != prev[1]:
            out.setdefault((prev[0], c[1]), []).append(v)
        out.setdefault(c, []).append(v)
        prev = c
    return {k: float(np.mean(v)) for k, v in out.items()}


def severn(A):
    """Test 7 の 20 m 格子: 河道のセル(占有率 5 % 以上)は横断面、氾濫原のセルは 1 m の地形の平均、盛土は天端の折れ線"""
    S = sections(A.text("Test7-1DXS.txt"))
    loc = {r[0]: (float(r[1]), float(r[2])) for r in csv.reader(A.text("Test7-1DLoc-Spacing.csv").split("\n")[1:]) if len(r) > 2}
    bank = list(breaklines(A.text("Test7-Bank-bklines.csv")).values())
    emb = list(breaklines(A.text("Test7-FP-bklines.csv")).values())
    P, closed = floodplains(shapes(A.raw("Test7-FP-OuterBoundaries_polyline.shp")), bank)
    cl, prof = centreline(S, loc)
    ends = np.array([(p[0][0], p[0][-1]) for p in prof])
    # 1 m の地形を 20 m のセルに平均する
    f = io.StringIO(A.text("Test7DEM.asc"))
    h = [f.readline().split()[1] for _ in range(6)]
    nc, nr, gx, gy, m = int(h[0]), int(h[1]), float(h[2]), float(h[3]), int(DX7)
    dem = np.full((NY7, NX7), np.nan)
    j0, i0 = int(round((Y7 + NY7 * DX7 - gy - nr) / DX7)), int(round((gx - X7) / DX7))
    for b in range(nr // m):
        a = np.array([np.array(f.readline().split(), float) for _ in range(m)])
        ok = a > -900
        n = ok.reshape(m, nc // m, m).sum((0, 2))
        z = np.where(ok, a, 0).reshape(m, nc // m, m).sum((0, 2)) / np.maximum(n, 1)
        k = min(len(z), NX7 - i0)
        dem[j0 + b, i0:i0 + k] = np.where(n > 0, z, np.nan)[:k]
    # 氾濫原の多角形を、セルを SUB × SUB に分けた点のラスタにする
    d = DX7 / SUB
    xs, ys = X7 + d * (np.arange(NX7 * SUB) + 0.5), Y7 + d * (NY7 * SUB - np.arange(NY7 * SUB) - 0.5)
    fp = np.zeros((len(ys), len(xs)), bool)
    for p in P:
        c = slice(*np.searchsorted(xs, [p[:, 0].min(), p[:, 0].max()]))
        r = slice(*np.searchsorted(-ys, [-p[:, 1].max(), -p[:, 1].min()]))
        fp[r, c] |= inside(p, *np.meshgrid(xs[c], ys[r]))

    def in_fp(x, y):
        return fp[np.clip((NY7 * SUB - (y - Y7) / d).astype(int), 0, len(ys) - 1), np.clip(((x - X7) / d).astype(int), 0, len(xs) - 1)]
    X, Y = np.meshgrid(X7 + DX7 * (np.arange(NX7) + 0.5), Y7 + DX7 * (NY7 - np.arange(NY7) - 0.5))
    near = np.full(X.shape, np.inf)
    for q in cl[::10]:
        near = np.minimum(near, np.hypot(X - q[0], Y - q[1]))
    share, zr, ext = np.zeros(X.shape), np.zeros(X.shape), 60.0
    ox, oy = (v.ravel() for v in np.meshgrid(*[(np.arange(SUB) + 0.5) * d - DX7 / 2] * 2))
    for j, i in zip(*np.nonzero(near < 280)):
        x, y = X[j, i] + ox, Y[j, i] + oy
        r = np.hypot(cl[:, 0] - X[j, i], cl[:, 1] - Y[j, i])
        c = np.flatnonzero(r < r.min() + 1.5 * DX7 + 6)
        q = c[np.argmin((x[:, None] - cl[c, 0])**2 + (y[:, None] - cl[c, 1])**2, axis=1)]
        tx, ty, s, w = cl[q, 2], cl[q, 3], cl[q, 4].astype(int), cl[q, 5]
        n = (x - cl[q, 0]) * ty - (y - cl[q, 1]) * tx                # 中心線からの横距(右岸が正)
        al = (x - cl[q, 0]) * tx + (y - cl[q, 1]) * ty
        e0, e1 = ends[s], ends[np.minimum(s + 1, len(ends) - 1)]
        nl, nr_ = (1 - w) * e0[:, 0] + w * e1[:, 0], (1 - w) * e0[:, 1] + w * e1[:, 1]
        ok = ((np.abs(al) < 3) | ((q > 0) & (q < len(cl) - 1))) & (n > nl - ext) & (n < nr_ + ext) & ~in_fp(x, y)
        riv = ok & (n >= nl) & (n <= nr_)
        for sg, e in ((-1, nl - n), (1, n - nr_)):                   # 断面の端と氾濫原の岸の線の間も河道(標高は断面の端)
            k = np.flatnonzero(ok & (e > 0))
            hit = np.zeros(len(k), bool)
            for r in np.arange(d, ext, d) if len(k) else ():
                hit |= (e[k] + r <= ext) & in_fp(x[k] + sg * r * ty[k], y[k] - sg * r * tx[k])
            riv[k[hit]] = True
        if not riv.any():
            continue
        z = np.zeros(len(x))
        for g in np.unique(s[riv]):                                  # 上下流の断面を、中心と両端の間の相対の位置で補間する
            k, b = riv & (s == g), min(g + 1, len(ends) - 1)
            r = np.clip(np.where(n[k] < 0, n[k] / nl[k], n[k] / nr_[k]), 0, 1)
            za, zb = (np.interp(np.where(n[k] < 0, r * ends[u, 0], r * ends[u, 1]), *prof[u]) for u in (g, b))
            z[k] = (1 - w[k]) * za + w[k] * zb
        share[j, i], zr[j, i] = riv.mean(), z[riv].mean()
    river = share >= 0.05
    plain = ~river & (fp.reshape(NY7, SUB, NX7, SUB).mean((1, 3)) >= 0.5)
    z = np.where(river, zr, np.where(plain, dem, np.nan))
    for k, b in enumerate(emb):                                      # 盛土。2 番目は氾濫原 1 の南端の閉じた辺
        c = line_cells(b)
        for a, v in c.items():
            if k != 1 and plain[a]:
                z[a] = max(z[a], v)
        if k == 6:                                                   # A4104 の道路の下の幅 40 m の開口(敷高 11.4 m)
            for a in c:
                if abs(X[a] - 384917) <= 20:
                    z[a] = 11.4
    # 岸の天端高(河道のセルに与える)。外側の境界線に近い所は閉じた壁(25 m)
    crest = np.full(X.shape, -999.0)
    jj, ii = np.nonzero(river)
    best, val = np.full(len(jj), np.inf), np.zeros(len(jj))
    for line, v in [(b, b[:, 2]) for b in bank] + [(c, np.full(len(c), 25.0)) for c in closed]:
        r, w = on_line(line, X[jj, ii], Y[jj, ii], v)
        m = r < best
        best[m], val[m] = r[m], w[m]
    m = best < 90
    crest[jj[m], ii[m]] = val[m]
    return S, river, plain, z, share, crest


# ---- 書き出し ---------------------------------------------------------------------------------------------------------
def write(path, note, head, rows):
    t = "".join("# %s\n" % n for n in (SRC,) + note) + head + "\n" + "".join(",".join(r) + "\n" for r in rows)
    if path.endswith(".gz"):
        with open(path, "wb") as f, gzip.GzipFile("", "wb", fileobj=f, mtime=0) as g:
            g.write(t.encode())
    else:
        with open(path, "w", newline="") as f:
            f.write(t)
    print("%-32s %7d bytes, %d rows" % (path, os.path.getsize(path), len(rows)))


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: python3 extract_inputs.py <Benchmarking_Model_Data.zip> [data_ea2013]\n"
                 "writes the inputs of Tests 1-7 from the data set of the Environment Agency; needs xlrd")
    try:
        import xlrd
    except ImportError:
        sys.exit("xlrd is required (pip install xlrd); it is used only to read the rating curve of Test 7")
    A, out = Archive(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "data_ea2013"
    os.makedirs(out, exist_ok=True)
    f3 = lambda v: ("%.4f" % v).rstrip("0").rstrip(".")
    # Test 1・3 の縦断、Test 6 の横断と建物
    rows = []
    for t, name, L in ((1, "Test1DEM.asc", 700), (3, "Test3DEM.asc", 300)):
        z, x0, y0, d = grid(A.text(name))
        x = x0 + d * (np.arange(z.shape[1]) + 0.5)
        assert np.ptp(z, axis=0).max() == 0
        rows += [["%d" % t, "profile", f3(a), "", f3(b)] for a, b in zip(x, z[0]) if -11 < a < L + d]
    z, x0, y0, d = grid(A.text("Test6ADEM.asc"))
    x, y = x0 + d * (np.arange(z.shape[1]) + 0.5), y0 + d * (z.shape[0] - np.arange(z.shape[0]) - 0.5)
    k = np.argmin(abs(x - 20))
    rows += [["6", "section", "", f3(b), f3(v)] for b, v in sorted(zip(y, z[:, k])) if abs(b) < 1.81]
    XX, YY = np.meshgrid(-7.55 + 0.1 * np.arange(991), -1.75 + 0.1 * np.arange(36))
    b = (nearest((z, x0, y0, d), XX, YY) >= 0.2) & (XX > 1) & (XX < 8)
    rows += [["6", "building", f3(a), f3(c), ""] for c, a in sorted(zip(YY[b], XX[b]))]
    write(os.path.join(out, "profiles.csv"), ("Tests 1 and 3: bed profile (uniform in y). Test 6: cross-section of the channel (uniform in x) and the centres of the "
          "0.1 m cells that the building occupies (coordinates of Test 6A; Test 6B is 20 times larger)",), "test,kind,x_m,y_m,z_m", rows)
    # Test 2: 20 m と 10 m の格子のセルの中心
    g2 = grid(A.text("Test2DEM.asc"))
    for dx in (20, 10):
        c = dx * (np.arange(2000 // dx) + 0.5)
        z = bilinear(g2, *np.meshgrid(c, c[::-1]))
        write(os.path.join(out, "test2_z%d.csv.gz" % dx), ("Test 2: bed elevation (m) at the centres of the cells of %d m, first row = north, first column = west" % dx,),
              ",".join("x%g" % v for v in c), [["%.4f" % v for v in r] for r in z])
    # Test 5: 50 m 格子
    poly = shapes(A.raw("Test5ActiveArea_region.shp"))[0]
    dx = 50.0
    x0, y0 = (np.floor(poly.min(0) / dx) * dx)
    nx, ny = (int(np.ceil(v)) for v in (poly.max(0) - (x0, y0)) / dx)
    X, Y = np.meshgrid(x0 + dx * (np.arange(nx) + 0.5), y0 + dx * (ny - np.arange(ny) - 0.5))
    z = nearest(grid(A.text("Test5DEM.asc")), X, Y)
    m = inside(poly, X, Y) & np.isfinite(z)
    write(os.path.join(out, "test5_z.csv.gz"), ("Test 5: cells of 50 m inside the modelled area: column i (from the west), row j (from the north), bed elevation at the centre. "
          "South-west corner x0 = %g, y0 = %g, nx = %d, ny = %d" % (x0, y0, nx, ny),), "i,j,z_m", [["%d" % (i + 1), "%d" % (j + 1), "%.3f" % z[j, i]] for j, i in zip(*np.nonzero(m))])
    # Test 7: 20 m 格子
    S, river, plain, z, share, crest = severn(A)
    print("Test 7: %d channel cells, %d floodplain cells" % (river.sum(), plain.sum()))
    write(os.path.join(out, "test7_cells.csv.gz"), ("Test 7: cells of 20 m inside the modelled area: column i (from the west), row j (from the north), kind (r = river, f = floodplain), bed elevation, "
          "share of the cell occupied by the river, crest level of the bank at channel cells (25 = closed, empty = no floodplain near). South-west corner x0 = %g, y0 = %g, nx = %d, ny = %d" %
          (X7, Y7, NX7, NY7),), "i,j,kind,z_m,share,crest_m",
          [["%d" % (i + 1), "%d" % (j + 1), "r" if river[j, i] else "f", "%.3f" % z[j, i], "%.3f" % share[j, i] if river[j, i] else "", "%.3f" % crest[j, i] if crest[j, i] > -900 else ""]
           for j, i in zip(*np.nonzero(river | plain))])
    write(os.path.join(out, "test7_sections.csv.gz"), ("Test 7: cross-sections of the River Severn from the left to the right bank, M013 (upstream) to M054; dist_m = distance to the next section along the river",),
          "section,dist_m,chainage_m,z_m,x_m,y_m",
          [[n, f3(D), f3(r[0]), f3(r[1]), "%.1f" % r[2], "%.1f" % r[3]] for (n, a), D in
           zip(S, [r[-1] for r in [[float(v) for v in q[1:4]] for q in csv.reader(A.text("Test7-1DLoc-Spacing.csv").split("\n")[1:]) if len(q) > 3]]) for r in a])
    # 時系列
    rows = []
    add = lambda t, what, P: rows.extend([t, what, "%.6g" % a, "%.6g" % b] for a, b in P)
    add("1", "level_m", [r[:2] for r in A.rows("Test1BC.csv")])
    add("2", "inflow_m3s", [r[:2] for r in A.rows("Test2_BC.csv")])
    add("3", "inflow_m3s", [(r[0] / 60, r[1]) for r in A.rows("Test3BC.csv")])
    add("4", "inflow_m3s", [r[:2] for r in A.rows("Test4BC.csv")])
    add("5", "inflow_m3s", [r[:2] for r in A.rows("Test5BC.csv")])
    add("7", "inflow_m3s", [(r[0] * 60, r[1]) for r in A.rows("Test7-USInflow.csv")])
    with tempfile.NamedTemporaryFile(suffix=".xls") as f:
        f.write(A.raw("Test7-DSRatingCurve.csv"))
        f.flush()
        s = xlrd.open_workbook(f.name).sheet_by_index(0)
        q = [(s.cell_value(r, 0), s.cell_value(r, 1)) for r in range(1, s.nrows)]
    rows += [["7", "rating", "%.6g" % b, "%.6g" % a] for a, b in q if isinstance(a, float)]
    write(os.path.join(out, "series.csv"), ("Boundary series: t_min = time (min) and the water level (m) or the discharge (m3/s), linear in between. "
          "Rating curve of Test 7 (section M054): water level (m) in the column t_min, discharge (m3/s) in the column value",), "test,what,t_min,value", rows)
    # 出力点
    rows = [[t, "%d" % r[0], f3(r[1]), f3(r[2])] for t in "12457" for r in A.rows("Test7-Output.csv" if t == "7" else "Test%sOutput.csv" % t)]
    rows += [["3", "1", "150", "50"], ["3", "2", "250", "50"]]            # 公式データにファイルがない。報告書の付録 A.3 の図の位置
    rows += [["6A", "G%d" % (k + 1), f3(a), f3(b)] for k, (a, b) in enumerate(((2.65, 1.15), (2.65, -0.6), (4.0, 1.15), (4.0, -0.8), (5.2, 0.3), (-1.87, 1.1)))]
    write(os.path.join(out, "points.csv"), ("Output points (Test 6B: the coordinates of Test 6A times 20)",), "test,point,x_m,y_m", rows)


if __name__ == "__main__":
    main()
