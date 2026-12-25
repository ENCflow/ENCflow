#!/usr/bin/env python3
"""test/wqdisp の入力(data_wqdisp/)を書く。標準ライブラリだけで動く。

  python3 make_wqdisp.py

一様流の組(u00・u22・u45・sharp。iso・over は u22 と共用):
  流れの向きへ一様に下る面。初めの水深と流速は等流(運動波の式で変わらない)。雲の中心は座標の原点のセルに置く。
側方 Neumann の辺の組(edge): 水平な底の上の一様流。初めの濃度は、東西の前線と南北の前線の和(どちらも 100 mg/L から 0 へ)。
川の組(river): 1 セル幅の川 5 本を 1 つの領域に並べる。川の形は river_cells が返す(Check_wqdisp.py・Fig.py も読む)。
  rivergv は、同じ川のすべてのセルに家屋の空隙率 GV を与える(抗力は加えない)。
長い川の組(long): 1 セル幅の川 3 本。点源と計測の点は param_long.txt に書く(place_long が番号を返す)。
どの川も、領域の西の辺に上流端を置き、東の辺から流れ出る。
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data_wqdisp")

GRAV, N = 9.8, 0.03
H, U = 2.0, 1.0                                   # 等流の水深 (m) と流速 (m/s)
SLOPE = (N * U) ** 2 / H ** (4.0 / 3.0)           # 等流の勾配(マニング則)
HUS = math.sqrt(GRAV) * N * U * H ** (5.0 / 6.0)  # h u* (m2/s)

# 一様流の組: 流れの向き(東から北へ測った角度)、セルの幅、原点のセルの番号(1 始まり。行 1 が北)、格子の数。
#   計算の終わりまで、雲が辺に届かず、上流の辺の乱れも雲に届かない大きさにしてある
FLOW = {
    "u00": dict(deg=0.0, dx=10.0, dy=10.0, i0=41, j0=24, nx=84, ny=47),
    "u22": dict(deg=22.5, dx=10.0, dy=8.0, i0=47, j0=48, nx=95, ny=94),
    "u45": dict(deg=45.0, dx=10.0, dy=10.0, i0=45, j0=47, nx=91, ny=91),
    "sharp": dict(deg=22.5, dx=10.0, dy=10.0, i0=54, j0=35, nx=109, ny=68),
    "edge": dict(deg=22.5, dx=10.0, dy=8.0, i0=29, j0=35, nx=70, ny=62),
}
SIG0 = 25.0                                       # 初めの雲・前線の標準偏差 (m。sharp だけは 5 × 5 セルの角ばった雲)
DC = 100.0                                        # edge の前線の両側の濃度の差 (mg/L)

# 川の組: 名前、向きの繰り返し(E = 東、D = 北東)、川幅 (m。0 = セルと同じ幅)、堤防の有無
RIVERS = (("wide", "E", 0.0, False), ("narrow", "E", 5.0, False), ("levee", "E", 0.0, True),
          ("bend", "EED", 5.0, False), ("diag", "D", 5.0, False))
RIV = dict(dx=10.0, ncol=89, up=420.0)            # 川の列の数と、上流端から雲の中心までの距離 (m)
GV = 0.5                                          # rivergv の、家屋の空隙率(全部のセルで同じ)
# 長い川の組
LONG = (("straight", "E"), ("bend", "EED"), ("diag", "D"))
LNG = dict(dx=50.0, ncol=253, width=20.0, source=500.0, probes=(2500.0, 5000.0, 10000.0), h=2.0, slope=5.0e-4)


def write(name, rows, fmt):
    with open(os.path.join(OUT, name), "w") as f:
        for r in rows:
            f.write(" ".join(fmt % v for v in r) + "\n")


def coords(c):
    """セルごとの、流れの方向と横断の方向の座標 (m)。雲の中心のセルが原点。行 1 が北"""
    a = math.radians(c["deg"])
    ca, sa = math.cos(a), math.sin(a)
    lon, lat = [], []
    for j in range(1, c["ny"] + 1):
        y = (c["j0"] - j) * c["dy"]
        xs = [(i - c["i0"]) * c["dx"] for i in range(1, c["nx"] + 1)]
        lon.append([x * ca + y * sa for x in xs])
        lat.append([y * ca - x * sa for x in xs])
    return lon, lat


def path(pattern, dx, ncol):
    """川のセルの列 [(東へ何セル, 北へ何セル, 川に沿った距離 m)]。1 歩ごとに東へ 1 列進む"""
    p = [(0, 0, 0.0)]
    for k in range(ncol - 1):
        c = pattern[k % len(pattern)]
        i, j, s = p[-1]
        p.append((i + 1, j + (c == "D"), s + dx * (math.sqrt(2.0) if c == "D" else 1.0)))
    return p


def layout(rivers, dx, ncol):
    """川を北から順に並べる。rivers = [(名前, 向きの繰り返し, 両側に空ける行の数)]
    戻り値: 名前 → [(列, 行, 川に沿った距離 m)](1 始まり)と、格子の数 (nx, ny)"""
    cells, top = {}, 0
    for name, pat, gap in rivers:
        p = path(pat, dx, ncol)
        base = top + gap + p[-1][1] + 1           # 上流端の行
        cells[name] = [(i + 1, base - j, s) for i, j, s in p]
        top = base + gap
    return cells, (ncol, top)


def river_cells():
    """川の組(堤防のある川の両側には、水のある陸を 3 行と乾いた地面を 1 行置く)"""
    return layout([(n, pat, 4 if bank else 1) for n, pat, _w, bank in RIVERS], RIV["dx"], RIV["ncol"])


def long_cells():
    """長い川の組"""
    return layout([(n, pat, 1) for n, pat in LONG], LNG["dx"], LNG["ncol"])


def nearest(cells, s):
    return min(cells, key=lambda c: abs(c[2] - s))


def place_long():
    """長い川の組の、流入のセル・点源のセル・計測のセル"""
    cells, _n = long_cells()
    out = {}
    for name, _pat in LONG:
        src = nearest(cells[name], LNG["source"])
        out[name] = (cells[name][0], src, [nearest(cells[name], src[2] + x) for x in LNG["probes"]])
    return out


def params(tag):
    """param_<tag>.txt の「名前 = 値」(注釈を除く)"""
    out = {}
    with open(os.path.join(HERE, "param_%s.txt" % tag), encoding="utf-8") as f:
        for line in f:
            line = line.split("!")[0]
            if "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def check(tag, want):
    """設定ファイルに書いた番号・格子の数が、ここで作る入力と合っているか"""
    p = params(tag)
    for k, v in want.items():
        got = [round(float(x), 8) for x in p[k].split(",")]
        if got != [round(float(x), 8) for x in v]:
            raise SystemExit("ERROR: param_%s.txt: %s = %s, expected %s" % (tag, k, p[k], list(v)))


def flow_want(tag):
    c = FLOW[tag]
    a = math.radians(c["deg"])
    return {"nx": [c["nx"]], "ny": [c["ny"]], "dx": [c["dx"]], "dy": [c["dy"]], "h0": [H], "rn0": [N],
            "u0": [U * math.cos(a)], "v0": [-U * math.sin(a)]}


def flow_inputs():
    for tag, c in FLOW.items():
        lon, lat = coords(c)
        if tag != "edge":                         # edge は水平な底(list_geoinfo の z0)
            write("z_%s.txt" % tag, [[100.0 - SLOPE * s for s in r] for r in lon], "%.8f")
        if tag == "edge":                         # 東へ下がる前線と、北へ下がる前線の和
            fr = lambda x: DC / 2 * math.erfc(x / (math.sqrt(2.0) * SIG0))
            c0 = [[fr((i - c["i0"]) * c["dx"]) + fr((c["j0"] - j) * c["dy"]) for i in range(1, c["nx"] + 1)]
                  for j in range(1, c["ny"] + 1)]
        elif tag == "sharp":                      # 5 × 5 セルに 100 mg/L、ほかは 0
            c0 = [[100.0 if abs(i - c["i0"]) <= 2 and abs(j - c["j0"]) <= 2 else 0.0 for i in range(1, c["nx"] + 1)]
                  for j in range(1, c["ny"] + 1)]
        else:
            c0 = [[100.0 * math.exp(-(a * a + b * b) / (2 * SIG0 ** 2)) for a, b in zip(ra, rb)]
                  for ra, rb in zip(lon, lat)]
        write("c0_%s.txt" % tag, c0, "%.8e")
        for t in (tag,) + (("iso", "over") if tag == "u22" else ()):
            check(t, flow_want(tag))


def river_want():
    _cells, (nx, ny) = river_cells()
    return {"nx": [nx], "ny": [ny], "dx": [RIV["dx"]], "dy": [RIV["dx"]], "rn0": [N], "u0": [U],
            "v0": [-U * math.tan(math.radians(22.5))]}


def river_inputs():
    cells, (nx, ny) = river_cells()
    grid = lambda v: [[v] * nx for _ in range(ny)]
    z, rw, wd, bk, h0, c0 = grid(130.0), grid(0), grid(0.0), grid(-9999.0), grid(0.0), grid(0.0)
    lev = cells["levee"][0][1]
    for j in range(lev - 3, lev + 4):             # 堤防のある川と、その両側の水のある陸(川と同じ勾配・水深)
        for i in range(1, nx + 1):
            z[j - 1][i - 1] = 100.0 - SLOPE * (i - 1) * RIV["dx"]
            h0[j - 1][i - 1] = H
    for name, _pat, w, bank in RIVERS:
        for i, j, s in cells[name]:
            z[j - 1][i - 1], rw[j - 1][i - 1], wd[j - 1][i - 1] = 100.0 - SLOPE * s, 1, w
            h0[j - 1][i - 1] = H
            c0[j - 1][i - 1] = 100.0 * math.exp(-((s - RIV["up"]) ** 2) / (2 * SIG0 ** 2))
            if bank:
                bk[j - 1][i - 1] = 5.0            # 天端は堤内地から 5 m(水深 2 m の水面より高い)
    for name, a, fmt in (("z", z, "%.8f"), ("rw", rw, "%d"), ("width", wd, "%.1f"), ("bank", bk, "%.1f"),
                         ("h0", h0, "%.1f"), ("c0", c0, "%.8e"), ("gv", grid(GV), "%.2f")):
        write("%s_river.txt" % name, a, fmt)
    check("river", river_want())


def long_want():
    _cells, (nx, ny) = long_cells()
    u = LNG["h"] ** (2.0 / 3.0) * math.sqrt(LNG["slope"]) / N
    q = u * LNG["h"] * LNG["width"]
    want = {"nx": [nx], "ny": [ny], "dx": [LNG["dx"]], "dy": [LNG["dx"]], "rn0": [N], "u0": [round(u, 5)],
            "v0": [-round(u * math.tan(math.radians(22.5)), 5)]}
    n = 0
    for k, (head, src, probes) in enumerate(place_long().values(), 1):
        want["inflow_cell(:,1,%d)" % k] = head[:2]
        want["inflow_val(:,1,%d)" % k] = [0, round(q, 4)]
        want["wq_pt_cell(:,1,%d)" % k] = src[:2]
        for p in probes:
            n += 1
            want["pbxy(:,%d)" % n] = p[:2]
    return want


def long_inputs():
    cells, (nx, ny) = long_cells()
    grid = lambda v: [[v] * nx for _ in range(ny)]
    z, rw, wd, h0, mask = grid(60.0), grid(0), grid(0.0), grid(0.0), grid(0)
    for name, _pat in LONG:
        for i, j, s in cells[name]:
            z[j - 1][i - 1], rw[j - 1][i - 1], wd[j - 1][i - 1] = 40.0 - LNG["slope"] * s, 1, LNG["width"]
            h0[j - 1][i - 1] = LNG["h"]
            for jj in range(j - 1, j + 2):        # 計算するのは、川のセルと、その隣の乾いたセルだけ
                for ii in range(max(i - 1, 1), min(i + 1, nx) + 1):
                    mask[jj - 1][ii - 1] = 1
    for name, a, fmt in (("z", z, "%.6f"), ("rw", rw, "%d"), ("width", wd, "%.1f"), ("h0", h0, "%.1f"),
                         ("mask", mask, "%d")):
        write("%s_long.txt" % name, a, fmt)
    check("long", long_want())


def main():
    os.makedirs(OUT, exist_ok=True)
    flow_inputs()
    river_inputs()
    long_inputs()
    print("written: data_wqdisp/ (uniform flows, one-cell-wide rivers and the 10-km rivers)")


if __name__ == "__main__":
    main()
