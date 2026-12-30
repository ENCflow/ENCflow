#!/usr/bin/env python3
"""test/drifters の入力(data_drifters/)を書く。標準ライブラリだけで動く。

  python3 make_drifters.py

構成ごとの条件(格子・水深・流速・出発点)と理論値は、ここに 1 か所だけ書く。Check_drifters.py・Fig.py も読む。
  cloud  格子と 22.5° の向きの一様流に置いた、円い雲
  pool   水深が場所で変わる静かな池。浅瀬で 2 つに分かれる
  flat   干潟。西の端の水位が下がって戻り、さらに上がる
  chan   まっすぐな水路の一様流。広い水路と、セルより細い水路
  weir   越流する 2 本の水路(地盤の尾根と、河道の堤防 = 仮想壁面)
  fork   途中で 2 つに分かれる水路
行 1 が北、列 1 が西。
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data_drifters")

GRAV = 9.8


def ustar_h(h, u, n):
    """摩擦速度 × 水深 (m2/s)。u* = sqrt(g) n U / h^(1/6)"""
    return math.sqrt(GRAV) * n * u * h ** (5.0 / 6.0)


def slope(h, u, n):
    """等流の勾配(マニング則)"""
    return (n * u) ** 2 / h ** (4.0 / 3.0)


# ---- cloud: 一様流。流れの向き(東から北へ測った角度)、雲の標準偏差、4 群目の円
CLOUD = dict(nx=95, ny=94, dx=10.0, dy=8.0, deg=22.5, h=2.0, u=1.0, n=0.03, i0=47, j0=48, sig=25.0,
             x=465.0, y=372.0, radius=40.0, count=5.0, diff=3.0)
# ---- pool: 静かな池。浅瀬の列、水面 0 m
POOL = dict(nx=24, ny=16, dx=10.0, dy=8.0, shoal=(13, 14), shoal_h=0.7, diff=10.0, start=(5, 6), drafts=(1.0, 0.5))
# ---- flat: 干潟(平らな床)と、東の端の一段高い陸。水位は西の端で与える
FLAT = dict(nx=90, ny=8, dx=5.0, dy=5.0, land=10, land_z=2.3, h0=2.0, low=0.5, high=3.0, t1=7200.0, t2=3600.0,
            draft=1.0, car=0.4, ncar=40.0, x0=(60.0, 120.0), xsea=(330.0, 380.0), xcar=(10.0, 40.0))
# ---- chan: 水路の一様流。行 1〜wide が広い水路、行 narrow が、セルより細い幅 width の水路(間の行は計算しない)
CHAN = dict(nx=240, ny=10, dx=5.0, dy=5.0, wide=8, narrow=10, width=2.0, h=2.0, u=1.0, n=0.03, i0=21, z1=(121, 124),
            z2=(161, 180), delay=200.0, late=1500.0)
# ---- weir: 越流する水路 2 本(3 行ずつ)。crest = 尾根と堤防の天端、tail = 下流の水位、h1 = 越流水深
WEIR = dict(nx=60, ny=9, dx=5.0, dy=5.0, crest=2.0, tail=1.9, h1=0.6, icrest=31, thick=2, rows=((2, 4), (6, 8)), drafts=(0.1, 0.8))
# ---- fork: 分かれる水路。上(北)の枝と下(南)の枝で、幅と粗度が違う
FORK = dict(nx=80, ny=20, dx=5.0, dy=5.0, isplit=41, jwall=8, n=(0.03, 0.05), h=2.0, u=1.0, i0=1, zone=(78, 80))


def write(name, rows, fmt):
    with open(os.path.join(OUT, name), "w") as f:
        for r in rows:
            f.write(" ".join(fmt % v for v in r) + "\n")


def cloud_coords(c=CLOUD):
    """セルごとの、流れの方向と横断の方向の座標 (m)。雲の中心のセルが原点"""
    a = math.radians(c["deg"])
    ca, sa = math.cos(a), math.sin(a)
    lon, lat = [], []
    for j in range(1, c["ny"] + 1):
        y = (c["j0"] - j) * c["dy"]
        xs = [(i - c["i0"]) * c["dx"] for i in range(1, c["nx"] + 1)]
        lon.append([x * ca + y * sa for x in xs])
        lat.append([y * ca - x * sa for x in xs])
    return lon, lat


def cloud():
    c = CLOUD
    lon, lat = cloud_coords()
    s = slope(c["h"], c["u"], c["n"])
    write("z_cloud.txt", [[-s * x for x in r] for r in lon], "%.9f")
    g = [[math.exp(-(a * a + b * b) / (2.0 * c["sig"] ** 2)) for a, b in zip(r, q)] for r, q in zip(lon, lat)]
    tot = sum(map(sum, g))
    write("n_cloud.txt", [[v / tot for v in r] for r in g], "%.12e")


def pool_depth():
    """池の水深 (m)。西の池・浅瀬・東の池。西の池の中に、浅い所と乾いた島がある"""
    c = POOL
    h = []
    for j in range(1, c["ny"] + 1):
        r = []
        for i in range(1, c["nx"] + 1):
            v = 2.5 + 0.8 * math.sin(0.55 * i + 0.3 * j) + 0.5 * math.cos(0.7 * j - 0.2 * i)
            if c["shoal"][0] <= i <= c["shoal"][1]:
                v = c["shoal_h"]
            if 8 <= i <= 9 and 10 <= j <= 12:
                v = 0.3
            if i == 8 and j == 11:
                v = -0.5
            r.append(v)
        h.append(r)
    return h


def pool():
    h = pool_depth()
    write("z_pool.txt", [[-v for v in r] for r in h], "%.6f")
    d = POOL["drafts"][0]
    west = [[v if v >= d and i < POOL["shoal"][0] - 1 else 0.0 for i, v in enumerate(r)] for r in h]
    tot = sum(map(sum, west))
    write("n_pool.txt", [[v / tot for v in r] for r in west], "%.12e")


def flat_level(t, c=FLAT):
    """西の端の水位 (m)。h0 から low へ下がって戻り(周期 t1)、high まで上がる(時間 t2)"""
    if t <= c["t1"]:
        return c["h0"] - 0.5 * (c["h0"] - c["low"]) * (1.0 - math.cos(2.0 * math.pi * t / c["t1"]))
    s = min((t - c["t1"]) / c["t2"], 1.0)
    return c["h0"] + 0.5 * (c["high"] - c["h0"]) * (1.0 - math.cos(math.pi * s))


def flat_cells(lo, hi, c=FLAT):
    """干潟の岸(一段高い陸の縁)から沖へ lo〜hi (m) のセルの列"""
    n = c["nx"] - c["land"]
    return [i for i in range(1, n + 1) if lo < (n - i + 0.5) * c["dx"] < hi]


def flat():
    c = FLAT
    nf = c["nx"] - c["land"]
    write("z_flat.txt", [[0.0 if i <= nf else c["land_z"] for i in range(1, c["nx"] + 1)]] * c["ny"], "%.3f")
    with open(os.path.join(OUT, "stage_flat.txt"), "w") as f:
        for k in range(int(round((c["t1"] + c["t2"]) / 60.0)) + 1):
            f.write("%d %.9f\n" % (k, flat_level(60.0 * k)))
    with open(os.path.join(OUT, "sea_flat.txt"), "w") as f:
        for j in range(1, c["ny"] + 1):
            f.write("1 %d\n" % j)
    car = [i for i in range(nf + 1, c["nx"] + 1) if c["xcar"][0] < (c["nx"] - i + 0.5) * c["dx"] < c["xcar"][1]]
    for name, cols, n in (("n1_flat.txt", flat_cells(*c["x0"]), 1.0), ("n2_flat.txt", car, c["ncar"]),
                          ("n3_flat.txt", flat_cells(*c["xsea"]), 1.0)):
        w = n / (len(cols) * c["ny"])
        write(name, [[w if i in cols else 0.0 for i in range(1, c["nx"] + 1)]] * c["ny"], "%.12e")


def chan_level(c=CHAN):
    """東の端の列の、等流の水位 (m)"""
    return c["h"] - slope(c["h"], c["u"], c["n"]) * c["dx"] * (c["nx"] - 1)


def chan_flow(c=CHAN):
    """等流の流量 (m3/s): 広い水路と、細い水路"""
    return c["h"] * c["u"] * c["dy"] * c["wide"], c["h"] * c["u"] * c["width"]


def chan():
    c = CHAN
    s = slope(c["h"], c["u"], c["n"])
    cols, rows = range(1, c["nx"] + 1), range(1, c["ny"] + 1)
    wide, narrow = [j for j in rows if j <= c["wide"]], [c["narrow"]]
    write("z_chan.txt", [[-s * c["dx"] * (i - 1) for i in cols]] * c["ny"], "%.9f")
    write("mask_chan.txt", [[1 if j in wide + narrow else 0] * c["nx"] for j in rows], "%d")
    write("rw_chan.txt", [[1 if j in narrow else 0] * c["nx"] for j in rows], "%d")
    write("width_chan.txt", [[c["width"] if j in narrow else 0.0] * c["nx"] for j in rows], "%.3f")
    for name, use in (("n_chan.txt", wide), ("n2_chan.txt", narrow)):
        write(name, [[1.0 / len(use) if i == c["i0"] and j in use else 0.0 for i in cols] for j in rows], "%.6f")
    write("zone_chan.txt", [[0 if j not in wide + narrow else 1 if c["z1"][0] <= i <= c["z1"][1]
                             else 2 if c["z2"][0] <= i <= c["z2"][1] else 3 if i == c["i0"] else 0 for i in cols] for j in rows], "%d")
    for name, i, use in (("in1_chan.txt", 1, wide), ("in2_chan.txt", 1, narrow), ("out_chan.txt", c["nx"], wide + narrow)):
        with open(os.path.join(OUT, name), "w") as f:
            for j in use:
                f.write("%d %d\n" % (i, j))


def weir():
    """2 本の水路の間と外は計算しない行。北の水路は地盤の尾根、南の水路は、西の半分を河道のセルにして堤防で囲む"""
    c = WEIR
    z, m, rw, bk, h = [], [], [], [], []
    for j in range(1, c["ny"] + 1):
        a = c["rows"][0][0] <= j <= c["rows"][0][1]
        b = c["rows"][1][0] <= j <= c["rows"][1][1]
        ridge = range(c["icrest"], c["icrest"] + c["thick"])
        cols = range(1, c["nx"] + 1)
        z.append([c["crest"] if a and i in ridge else 0.0 for i in cols])
        m.append([1 if a or b else 0 for i in cols])
        rw.append([1 if b and i < c["icrest"] else 0 for i in cols])
        bk.append([c["crest"] if b and i < c["icrest"] else -9999.0 for i in cols])
        h.append([0.0 if not (a or b) or (a and i in ridge) else c["crest"] if i < c["icrest"] else c["tail"] for i in cols])
    write("z_weir.txt", z, "%.3f")
    write("mask_weir.txt", m, "%d")
    write("rw_weir.txt", rw, "%d")
    write("bank_weir.txt", bk, "%.3f")
    write("h_weir.txt", h, "%.3f")
    for k, (j1, j2) in enumerate(c["rows"]):
        with open(os.path.join(OUT, "in%d_weir.txt" % (k + 1)), "w") as f:
            for j in range(j1, j2 + 1):
                f.write("1 %d\n" % j)
    with open(os.path.join(OUT, "out_weir.txt"), "w") as f:
        for j1, j2 in c["rows"]:
            for j in range(j1, j2 + 1):
                f.write("%d %d\n" % (c["nx"], j))


def weir_flow(c=WEIR):
    """越流水深 h1 になる流量 (m3/s。1 本の水路の 3 行分。本間の式の自由越流)"""
    return 0.35 * c["h1"] * math.sqrt(2.0 * GRAV * c["h1"]) * c["dy"] * 3


def fork():
    c = FORK
    s = slope(c["h"], c["u"], c["n"][0])
    cols, rows = range(1, c["nx"] + 1), range(1, c["ny"] + 1)
    write("z_fork.txt", [[-s * c["dx"] * (i - 1) for i in cols]] * c["ny"], "%.9f")
    write("mask_fork.txt", [[0 if j == c["jwall"] and i >= c["isplit"] else 1 for i in cols] for j in rows], "%d")
    write("rn_fork.txt", [[c["n"][1] if j > c["jwall"] and i >= c["isplit"] else c["n"][0] for i in cols] for j in rows], "%.3f")
    write("n_fork.txt", [[1.0 / c["ny"] if i == c["i0"] else 0.0 for i in cols]] * c["ny"], "%.6f")
    write("zone_fork.txt", [[0 if i < c["zone"][0] or j == c["jwall"] else 1 if j < c["jwall"] else 2 for i in cols] for j in rows], "%d")
    with open(os.path.join(OUT, "in_fork.txt"), "w") as f:
        for j in rows:
            f.write("1 %d\n" % j)


def params(tag):
    """param_<tag>.txt の「名前 = 値」(注釈を除く。1 行に 1 つ)"""
    out = {}
    with open(os.path.join(HERE, "param_%s.txt" % tag), encoding="utf-8") as f:
        for line in f:
            line = line.split("!")[0]
            if "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def check(tag, want):
    """設定ファイルに書いた数が、ここに書いた条件と合っているか"""
    p = params(tag)
    for k, v in want.items():
        if abs(float(p[k].split(",")[-1]) - v) > 1.0e-6 * max(1.0, abs(v)):
            raise SystemExit("ERROR: param_%s.txt: %s = %s, expected %s" % (tag, k, p[k], v))


def grid_want(c):
    return {k: c[k] for k in ("nx", "ny", "dx", "dy")}


def main():
    os.makedirs(OUT, exist_ok=True)
    a = math.radians(CLOUD["deg"])
    check("cloud", dict(grid_want(CLOUD), h0=CLOUD["h"], rn0=CLOUD["n"], u0=CLOUD["u"] * math.cos(a), v0=-CLOUD["u"] * math.sin(a)))
    check("pool", grid_want(POOL))
    check("flat", dict(grid_want(FLAT), e0=FLAT["h0"]))
    check("chan", dict(grid_want(CHAN), h0=CHAN["h"], u0=CHAN["u"], rn0=CHAN["n"], **{
        "stage_eta(1)": chan_level(), "inflow_val(:,1,1)": chan_flow()[0], "inflow_val(:,1,2)": chan_flow()[1],
        "df_tstart(3)": CHAN["delay"], "df_tstart(10)": CHAN["delay"], "df_tstart(8)": CHAN["late"]}))
    check("weir", dict(grid_want(WEIR), **{"stage_eta(1)": WEIR["tail"], "inflow_val(:,1,1)": weir_flow(), "inflow_val(:,1,2)": weir_flow()}))
    check("fork", dict(grid_want(FORK), h0=FORK["h"], u0=FORK["u"]))
    cloud()
    pool()
    flat()
    chan()
    weir()
    fork()


if __name__ == "__main__":
    main()
