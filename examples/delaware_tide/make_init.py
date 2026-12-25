#!/usr/bin/env python3
"""delaware_tide: 入力(input_<ケース>/)と設定(param_<ケース>.txt)を作る

  python3 make_init.py                 すべてのケースを書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: base n020)

data_noaa/(調和定数・標高・流量。fetch_noaa.py で取ったもの)だけから作る。
  地形    dem_100m.txt.gz を格子の大きさに平均する。下流の境界(観測所 Ship John Shoal のある行)と水でつながる、標高が
          ZTOP より低いセルを計算する。境界の 2 行は海のセル(fn_sw)
  潮位    Ship John Shoal の 7 分潮の和。基準の時刻は、M2・S2・N2・K1・O1 の天文の引数がどれも 0 の仮の時刻とする(M4・M6 の
          引数は M2 の 2・3 倍なので 0)。このとき、計算の水位を分けた遅れを、観測所の遅れ(phase_GMT)とそのまま比べられる。
          初めの 1 日で振幅を 0 から増やす
  流量    USGS の観測所の 2016〜2020 年の平均(一定)
依存: numpy。
"""
import csv
import gzip
import os
import re
import sys
from collections import deque

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from geo import latlon_to_utm  # noqa: E402

DATA = os.path.join(HERE, "data_noaa")
X0, YTOP, DEM_DX = 446000.0, 4455000.0, 100      # dem_100m.txt.gz の北西の角 (m)
SPEED = {"M2": 28.984104, "S2": 30.0, "N2": 28.43973, "K1": 15.041069, "O1": 13.943035, "M4": 57.96821, "M6": 86.95232}  # 度/時
BOUNDARY = "8537121"                             # Ship John Shoal
TRENTON, SCHUYLKILL = (40.2175, -74.7780), (39.9640, -75.1835)     # 流量を入れる所(感潮区間の上流端)の緯度・経度
CANAL_END = (39.52667, -75.81)                   # 運河の西の端の観測所 Chesapeake City(8573927)の位置
CANAL_TIDE = {"M2": (0.413, 92.4)}               # 同じ観測所の M2(振幅 m、遅れ 度)
CANAL_Z = -11.6                                  # 運河の底の標高 (m)。平均低低潮位から 35 フィート(DRBC 2024)

BASE = {"dx": 200, "dt": 10.0, "days": 32, "n": 0.025, "ztop": 2.0, "tide": tuple(SPEED), "q": 1.0, "canal": False, "marsh": None, "reach": None, "enc": {}}
HCAP = {"f_dry_head_cap": 5, "f_hcap_upwind": 3}
MARSH_N = 0.10                                   # 標高 0 m より高い所の粗度係数(Chow 1959 の氾濫原の「中くらい〜密な低木、夏」の標準値)
# 観測の M2 の潮に合う粗度。(区間の始まりの、境界からの距離 km, 粗度係数)。model_1d.py が、調和定数と標高だけから求めた値
REACH_N = ((0, 0.021), (35, 0.021), (68, 0.028), (99, 0.032), (112, 0.027), (129, 0.024))
CASES = {
    "base": BASE, "n020": dict(BASE, n=0.020), "n030": dict(BASE, n=0.030),          # 粗度
    "hcap": dict(BASE, enc=HCAP),                                                    # 沈んだ斜面のエッジ水深をそろえる設定
    "hcap_noflat": dict(BASE, enc=HCAP, ztop=-0.5),                                  # さらに、干潟と湿地を計算から外す
}
# 感度のケース: M2・M4・M6 だけの周期の決まった潮位で 6 日計算し、終わりの 2 日を m2(同じ潮位の基準)と比べる
M2 = dict(BASE, tide=("M2", "M4", "M6"), days=6)
CASES.update({
    "m2": M2,
    "m2_hcap": dict(M2, enc=HCAP),
    "m2_reach": dict(M2, enc=HCAP, reach=REACH_N),                                 # m2_hcap で、粗度を区間ごとの値にする
    "m2_marsh": dict(M2, marsh=MARSH_N),                                           # 湿地の草の抵抗
    "m2_noflat": dict(M2, ztop=-0.5),                                              # 干潟と湿地を計算から外す
    "m2_canal": dict(M2, canal=True),                                              # 運河を西の端まで延ばし、そこの潮位を与える
    "m2_qhalf": dict(M2, q=0.5), "m2_qdouble": dict(M2, q=2.0),                    # 川の流量
    "m2_dx100": dict(M2, dx=100, dt=5.0),                                          # 格子
})


def read_csv(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def stations():
    """観測所の並び(下流から上流へ)。tide = {分潮: (振幅 m, 遅れ 度)}"""
    st = read_csv("stations.csv")
    for s in st:
        s["lat"], s["lon"] = float(s["lat"]), float(s["lon"])
        s["tide"] = {h["constituent"]: (float(h["amplitude_m"]), float(h["phase_gmt_deg"]))
                     for h in read_csv("harmonics.csv") if h["station"] == s["station"]}
    return st


def mean_flow(site, y0=2016, y1=2020):
    v = [float(r["mean_discharge_m3s"]) for r in read_csv("discharge.csv") if r["usgs_station"] == site and y0 <= int(r["year"]) <= y1]
    return sum(v) / len(v)


class Grid:
    """計算の格子。行は北から南、列は西から東。x0・y0 は北西の角の UTM 座標"""

    def __init__(self, case):
        dx = self.dx = case["dx"]
        k = dx // DEM_DX
        with gzip.open(os.path.join(DATA, "dem_100m.txt.gz"), "rt") as f:
            z = np.loadtxt(f) / 100.0
        ny, nx = z.shape[0] // k, z.shape[1] // k
        z = z[:ny * k, :nx * k].reshape(ny, k, nx, k).mean(axis=(1, 3))
        self.x0, self.y0 = X0, YTOP
        self.canal = None
        if case["canal"]:                                       # 西へ列を足し、運河を 1 セルの幅でまっすぐ延ばす
            xe, _ = latlon_to_utm(*CANAL_END)
            m = int(np.ceil((X0 - xe) / dx)) + 1
            row = int(np.argmin(np.where(self.rows(ny) > 4370e3, z[:, 0], 9.0)))
            z = np.hstack([np.full((ny, m), 3.0), z])
            z[row, 1:m] = CANAL_Z
            self.x0 -= m * dx
            self.canal = [(1, row)]
        jb = self.row(latlon_to_utm(*[(s["lat"], s["lon"]) for s in stations() if s["station"] == BOUNDARY][0])[1])
        ok = z < case["ztop"]
        ok[jb + 2:] = False
        wet, todo = np.zeros(z.shape, bool), deque()
        for i in np.nonzero(z[jb] < -3.0)[0]:
            if 455e3 < self.x0 + i * dx < 478e3:                # 湾の中(東の陸の低地から始めない)
                wet[jb, i] = True
                todo.append((jb, i))
        while todo:                                             # 境界の行から 8 近傍でつながるセル
            j, i = todo.popleft()
            for u in range(max(j - 1, 0), min(j + 2, z.shape[0])):
                for v in range(max(i - 1, 0), min(i + 2, z.shape[1])):
                    if ok[u, v] and not wet[u, v]:
                        wet[u, v] = True
                        todo.append((u, v))
        sea = np.zeros(z.shape, bool)
        sea[jb:jb + 2] = wet[jb:jb + 2]
        j, i = np.nonzero(wet.any(axis=1))[0], np.nonzero(wet.any(axis=0))[0]
        s = np.s_[j[0]:j[-1] + 1, i[0]:i[-1] + 1]
        self.z, self.wet, self.sea = np.where(wet, z, 9.99)[s], wet[s], sea[s]
        self.x0, self.y0 = self.x0 + i[0] * dx, self.y0 - j[0] * dx
        if self.canal:
            self.canal = [(a - i[0], b - j[0]) for a, b in self.canal]
        self.ny, self.nx = self.z.shape

    def rows(self, ny):
        return self.y0 - (np.arange(ny) + 0.5) * self.dx

    def row(self, y):
        return int((self.y0 - y) / self.dx)

    def nearest(self, lat, lon, zmax, sea=False):
        """(lat, lon) に最も近い、底が zmax より低いセル(列 i、行 j、距離 m)"""
        x, y = latlon_to_utm(lat, lon)
        d = np.hypot(self.x0 + (np.arange(self.nx) + 0.5) * self.dx - x, self.rows(self.ny)[:, None] - y)
        d[~self.wet | (self.z > zmax) | (self.sea != sea)] = np.inf
        j, i = np.unravel_index(np.argmin(d), d.shape)
        return int(i), int(j), float(d[j, i])


def probes(g):
    """観測所の計測点。最も低い潮位でも干上がらない、底が −2 m より低い最も近いセル"""
    return [g.nearest(s["lat"], s["lon"], -2.0, s["station"] == BOUNDARY) for s in stations()]


def level(tide, names, hour):
    eta = sum(tide[c][0] * np.cos(np.radians(SPEED[c] * hour - tide[c][1])) for c in names)
    return eta * np.minimum(hour / 24.0, 1.0)


def by_reach(g, table):
    """区間ごとの粗度の地図。各セルを、川に沿う道の最も近い点の、境界からの距離で区間に分ける"""
    from model_1d import path                                   # model_1d は make_init を読み込むので、使うときに読む
    s, xy = path(g)
    x = g.x0 + (np.arange(g.nx) + 0.5) * g.dx
    km = np.array([s[np.hypot(x - xy[:, :1], y - xy[:, 1:]).argmin(axis=0)] / 1000.0 for y in g.rows(g.ny)])
    return np.array([n for _, n in table])[np.searchsorted([k for k, _ in table], km, side="right") - 1]


def build(name):
    case = CASES[name]
    g = Grid(case)
    d = os.path.join(HERE, "input_" + name)
    os.makedirs(d, exist_ok=True)

    def put(fn, text):
        with open(os.path.join(d, fn), "w") as f:
            f.write(text)
    np.savetxt(os.path.join(d, "z.txt"), g.z, fmt="%.2f")
    np.savetxt(os.path.join(d, "mask.txt"), g.wet, fmt="%d")
    np.savetxt(os.path.join(d, "sw.txt"), g.sea, fmt="%d")
    st = stations()
    minute = np.arange(0.0, case["days"] * 1440.0 + 1.0, 6.0)
    tide = next(s["tide"] for s in st if s["station"] == BOUNDARY)
    eta = level(tide, case["tide"], minute / 60.0)
    put("tide.txt", "&list_tide\n  titype = 2, hsea0 = 8.0, dt_tiupdate = 1.0\n"
        + "".join("  tival(1:2,%d) = %.0f, %.4f\n" % (k, t, v) for k, (t, v) in enumerate(zip(minute, eta), 1)) + "/\n")
    put("record.txt", "&list_record\n  pbxytype = 0\n"
        + "".join("  pbxy(:,%d) = %d, %d   ! %s\n" % (k, i + 1, j + 1, s["name"]) for k, (s, (i, j, _)) in enumerate(zip(st, probes(g)), 1)) + "/\n")
    for fn, place, site in (("delaware", TRENTON, "01463500"), ("schuylkill", SCHUYLKILL, "01474500")):
        i, j, dist = g.nearest(*place, 1.0)
        q = case["q"] * mean_flow(site)
        put("src_%s.txt" % fn, "%d %d\n" % (i + 1, j + 1))
        put("q_%s.txt" % fn, "0 %.1f\n1000000 %.1f\n" % (q, q))
        print("%s: %s %.0f m3/s at cell (%d, %d), %.0f m from the head of tide" % (name, fn, q, i + 1, j + 1, dist))
    with open(os.path.join(HERE, "param.txt"), encoding="utf-8") as f:
        p = f.read()

    def sub(key, val):
        nonlocal p
        p, n = re.subn(r"(?m)^(  %s = )\S+( day\")?" % re.escape(key), lambda m: m.group(1) + val, p)
        assert n == 1, key
    sub("dt", "%.1f" % case["dt"])
    p = p.replace('"32 day"', '"%d day"' % case["days"])
    sub("nx", str(g.nx))
    sub("ny", str(g.ny))
    sub("dx", "%.1f" % g.dx)
    sub("dy", "%.1f" % g.dx)
    sub("rn0", "%.3f" % case["n"])
    for k, v in case["enc"].items():
        sub(k, str(v))
    rn = None                                                   # 粗度の地図(1 つの値のケースでは使わない)
    if case["marsh"]:
        rn, note = np.where(g.z > 0.0, case["marsh"], case["n"]), "標高 0 m より高い湿地と干潟だけ %.2f" % case["marsh"]
    if case["reach"]:
        rn, note = by_reach(g, case["reach"]), "観測の潮から求めた、区間ごとの値"
    if rn is not None:
        np.savetxt(os.path.join(d, "rn.txt"), rn, fmt="%.3f")
        sub("f_rntype", "1")
        p = p.replace("  rn0 = ", "  fn_rn = 'rn.txt'          ! %s\n  rn0 = " % note)
    p = p.replace("input_base", "input_" + name).replace("result_base", "result_" + name)
    if case["canal"]:
        put("canal.txt", "".join("%d %d\n" % (i + 1, j + 1) for i, j in g.canal))
        put("canal_stage.txt", "".join("%.0f %.4f\n" % v for v in zip(minute, level(CANAL_TIDE, ("M2",), minute / 60.0))))
        p += "\n&list_bound_stage\n  fn_stage_cell(1) = 'canal.txt'\n  fn_stage_val(1) = 'canal_stage.txt'\n/\n"
    if name == "base":
        with open(os.path.join(HERE, "param.txt"), encoding="utf-8") as f:
            assert f.read() == p, "param.txt does not match the case base"
    else:
        with open(os.path.join(HERE, "param_%s.txt" % name), "w", encoding="utf-8") as f:
            f.write(p)
    print("%s: %d x %d cells, %d active, lowest bed %.1f m" % (name, g.nx, g.ny, g.wet.sum(), g.z.min()))
    return g


if __name__ == "__main__":
    for name in sys.argv[1:] or CASES:
        build(name)
