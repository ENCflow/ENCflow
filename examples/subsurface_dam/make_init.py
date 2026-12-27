#!/usr/bin/env python3
"""subsurface_dam: 米須地下ダム(沖縄県糸満市)の止水壁を挟む潮汐応答の計算の入力を作る

  python3 make_init.py      data/ に地図と水位の時系列を、runs/<組>/<計算>/param.txt に設定を書く

組(モデルの形。README の「計算の設定」)
  site      実際の配置の平面。海岸線・止水壁・井戸の位置は、論文の図 2 から読み取った値(obs/site_map.csv)。海のセルに那覇の
            潮位(obs/tide_naha_2023.csv)を与える。壁は設計値の壁で、東の井戸の組の所の 1 面だけが、穴あき管の分だけ水を通す
  strip     壁に直交する帯。壁は一様に漏れる。8 本の帯を 1 つの格子に並べ、帯ごとに壁の透水係数を変える。壁の海側に、観測井の
            水位(obs/wells_2023_09.csv)を与える
計算の名前は、site が期間と帯水層の透水係数 (m/s)、strip が帯水層の透水係数。
地下水位は、site が標高 0 m、strip が海側の水位の平均から始める(壁の内陸側の水位が高いことは入れない)。
"""
import csv
import datetime
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DAY = 86400.0

# ---- 止水壁と帯水層(出典は README の表)
T_WALL = 0.55               # 止水壁の厚さ (m)
K_DESIGN = 1.0e-8           # 止水壁の透水係数の設計値 (m/s)
CREST = 4.0                 # 天端の標高 (m)
BASE = -40.0                # 帯水層の底の標高 (m)。仮定
SY = 0.09                   # 有効間隙率
SAT0 = 0.9                  # 初めの飽和度。地表の高さを、初めの水位が決めた値になるように決める
MARGIN = 0.15               # 水位を与えるセルの底と、最も低い水位の間 (m)

# ---- 帯: (海側の観測井, 止水壁の透水係数 (m/s))
STRIPS = [("Wd", 6.0e-9), ("Wd", 1.0e-8), ("Ed", 3.0e-8), ("Ed", 1.0e-7), ("Ed", 3.0e-7), ("Ed", 5.4e-7), ("Ed", 1.0e-6), ("Ed", 3.0e-6)]
STRIP = {"dx": 5.0, "nin": 80}                      # 格子の幅 (m) と、内陸側の行の数
STRIP_RUNS = {"k1.0e-4": 1.0e-4, "k1.1e-3": 1.1e-3}

# ---- 平面(座標は西の井戸の組が原点。x = 東、y = 北)
SITE = {"dx": 10.0, "west": -160.0, "east": 1060.0, "south": -300.0, "north": 500.0}
START = {"winter": "2023-01-17 00:00", "autumn": "2023-09-11 00:00"}        # 計算の始まり(日本時間)
PIPE = {"winter": 0.0015, "autumn": 0.0040}         # 穴あき管の通しやすさ(流量 ÷ 両側の水位差、m2/s)。東の比に合わせた値
SITE_RUNS = {"winter-k0.8e-3": ("winter", 0.8e-3), "winter-k1.1e-3": ("winter", 1.1e-3), "winter-k1.5e-3": ("winter", 1.5e-3),
             "autumn-k1.1e-3": ("autumn", 1.1e-3)}
DAYS = 35                                           # 計算の長さ (日)。param_<組>.txt の tt

RUNS = [("strip", c) for c in STRIP_RUNS] + [("site", c) for c in SITE_RUNS]
TEMPLATE = {"strip": "k1.1e-3", "site": "winter-k1.1e-3"}     # param_<組>.txt(注釈付きの雛形)が指す計算
DTS = (5, 6, 7.2, 10, 12, 15, 20, 24, 30, 36, 50, 60, 72)     # 時間刻みの候補 (s)。1800 s の約数
SUM_L_DR = 10.0 / 3.0       # 側方流の安定条件の係数 Σ l/Δr(正方形のセルで gw_diagratio = 1/3 のとき)


# ---------------------------------------------------------------- 観測の値
def read_csv(name):
    """obs/ の CSV の行(# で始まる行は注釈)"""
    with open(os.path.join(HERE, "obs", name), encoding="utf-8") as f:
        return list(csv.DictReader(line for line in f if not line.startswith("#")))


def read_wells(name):
    """観測の地下水位。{井戸: [(日, 水位 (m)), ...]}"""
    rows = read_csv(name)
    return {k: [(float(r["day"]), float(r[k])) for r in rows if r[k]] for k in rows[0] if k != "day"}


OBS = read_wells("wells_2023_09.csv")               # 2023-09-11 からの 40 日間(帯の海側の水位)


def mean(well):
    v = [q for _, q in OBS[well]]
    return sum(v) / len(v)


def read_tide():
    """那覇の毎時の潮位。[(時刻, 標高 (m)), ...]"""
    return [(datetime.datetime.strptime(r["time"], "%Y-%m-%d %H:%M"), float(r["level"])) for r in read_csv("tide_naha_2023.csv")]


def sea_level(period, step=1.0 / 144.0):
    """計算に与える海の水位 [(計算の始まりからの日数, 標高 (m)), ...]。毎時の値の間は、前後 4 点を通る 3 次式で補う
    (直線で補うと、M2 分潮の振幅が 2 % 小さくなる)"""
    t0 = datetime.datetime.strptime(START[period], "%Y-%m-%d %H:%M")
    h = {round((t - t0).total_seconds() / 3600.0): v for t, v in read_tide()}
    out = []
    for n in range(int(round(DAYS / step)) + 1):
        q = 24.0 * n * step
        i = min(int(math.floor(q + 1e-9)), 24 * DAYS - 1)
        s = q - i
        a, b, c, d = (h[i + k] for k in (-1, 0, 1, 2))
        out.append((n * step, -s * (s - 1) * (s - 2) / 6 * a + (s + 1) * (s - 1) * (s - 2) / 2 * b
                    - (s + 1) * s * (s - 2) / 2 * c + (s + 1) * s * (s - 1) / 6 * d))
    return out


# ---------------------------------------------------------------- 平面の配置
def site_lines():
    """(海岸線, 地下ダムの軸, {井戸の組: 位置}, [湧水の位置])。図の外は、端の向きにまっすぐ延ばす"""
    rows = [(r["feature"], r["name"], (float(r["x"]), float(r["y"]))) for r in read_csv("site_map.csv")]
    shore, dam = ([p for f, _, p in rows if f == q] for q in ("shoreline", "dam"))

    def extend(a, b, far=2000.0):                     # a から b の向きに、b から先へ延ばした点
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        return b[0] + far * (b[0] - a[0]) / d, b[1] + far * (b[1] - a[1]) / d
    shore = [extend(shore[3], shore[0])] + shore + [extend(shore[-7], shore[-1])]
    dam = [extend(dam[1], dam[0])] + dam + [extend(dam[-2], dam[-1])]
    return shore, dam, {n: p for f, n, p in rows if f == "well"}, [p for f, _, p in rows if f == "spring"]


def north_of(line, x, y):
    """点が折れ線の北側にあるか(折れ線と北の遠方で囲んだ多角形の内外)"""
    poly = list(line) + [(line[-1][0], 1e5), (line[0][0], 1e5)]
    inside = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def distance(line, x, y):
    """点から折れ線までの距離"""
    best = 1e30
    for (x1, y1), (x2, y2) in zip(line, line[1:]):
        dx, dy = x2 - x1, y2 - y1
        s = min(1.0, max(0.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(x - x1 - s * dx, y - y1 - s * dy))
    return best


def site_grid():
    """平面の格子。行は北から。戻り値の辞書:
    x, y   = 列・行の中心の座標
    kind   = [行][列] 0: 領域外、1: 海(水位を与えるセル)、2: 壁の海側の陸、3: 壁の内陸側の陸
    faces  = 壁の立つ面の一覧 (内陸側の行・列, 海側の行・列, 面の中心の x・y)
    pair   = {井戸の組: いちばん近い面の番号}
    陸は、海岸線からセルの幅の半分より内陸にあるセル。海の水位は海のセルの中心で与えるので、こうすると、水位を与える位置が
    海岸線にそろう"""
    shore, dam, wells, _ = site_lines()
    dx = SITE["dx"]
    nx, ny = (int(round((SITE[b] - SITE[a]) / dx)) for a, b in (("west", "east"), ("south", "north")))
    x = [SITE["west"] + (i + 0.5) * dx for i in range(nx)]
    y = [SITE["north"] - (j + 0.5) * dx for j in range(ny)]
    kind = [[0] * nx for _ in range(ny)]
    for j in range(ny):
        for i in range(nx):
            if north_of(shore, x[i], y[j]) and distance(shore, x[i], y[j]) >= 0.5 * dx:
                kind[j][i] = 3 if north_of(dam, x[i], y[j]) else 2
    near = lambda j, i: [(j + a, i + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if 0 <= j + a < ny and 0 <= i + b < nx]
    for j, i in [(j, i) for j in range(ny) for i in range(nx) if kind[j][i] == 0]:
        if any(kind[a][b] >= 2 for a, b in near(j, i)):
            kind[j][i] = 1
    faces = [(j, i, j + a, i + b, x[i] + 0.5 * b * dx, y[j] - 0.5 * a * dx)
             for j in range(ny) for i in range(nx) if kind[j][i] == 3
             for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)) if 0 <= j + a < ny and 0 <= i + b < nx and kind[j + a][i + b] == 2]
    pair = {w: min(range(len(faces)), key=lambda n: math.hypot(faces[n][4] - p[0], faces[n][5] - p[1])) for w, p in wells.items()}
    return {"x": x, "y": y, "kind": kind, "faces": faces, "pair": pair}


# ---------------------------------------------------------------- 書き出し
def write_map(name, rows, fmt):
    with open(os.path.join(HERE, "data", name), "w", encoding="ascii") as f:
        for r in rows:
            f.write(" ".join(fmt % v for v in r) + "\n")


def write_series(name, s):
    """水位の時系列(時刻 (分)、水位 (m))"""
    with open(os.path.join(HERE, "data", name), "w", encoding="ascii") as f:
        f.writelines(f"{t * 1440:.3f} {v:.4f}\n" for t, v in s)


def strip_depth(well):
    """帯の内陸側の土層厚 (m)。初めの飽和度 SAT0 で、初めの水位が海側の水位の平均になる"""
    return (mean(well) - BASE) / SAT0


def write_strip():
    """帯の地図と水位。北端の 1 行が止水壁の海側、その南の行が内陸側の帯水層。壁は、2 つの行の境(番号の地図の境)に立つ"""
    wells, leak, nin = [], [], STRIP["nin"]
    for n, (w, kw) in enumerate(STRIPS):                            # None = 帯の間の領域外の列
        wells += ([None] if n else []) + [w]
        leak += ([0.0] if n else []) + [kw / T_WALL * DAY]
    sea = lambda f, no: [no if w is None else f(w) for w in wells]
    bed = lambda w: round(min(q for _, q in OBS[w]) - MARGIN, 2)    # 水位を与えるセルの底の標高 (m)
    write_map("strip_z.txt", [sea(bed, 0.0)] + [sea(lambda w: strip_depth(w) + BASE, 0.0)] * nin, "%.4f")
    # 水位を与えるセルの土層厚は、水位の平均での飽和帯の厚さ(満ちたセルの飽和帯の厚さは、湛水の深さによらず土層厚になる)
    write_map("strip_sd.txt", [sea(lambda w: mean(w) - BASE, 1.0)] + [sea(strip_depth, 1.0)] * nin, "%.4f")
    write_map("strip_mask.txt", [sea(lambda w: 1, 0)] * (nin + 1), "%d")
    write_map("strip_rw.txt", [sea(lambda w: 1, 0)] + [[0] * len(wells)] * nin, "%d")
    write_map("strip_zone.txt", [[0] * len(wells)] + [[1] * len(wells)] * nin, "%d")
    write_map("strip_leak.txt", [[0.0] * len(wells)] + [leak] * nin, "%.6e")
    for w in ("Wd", "Ed"):
        with open(os.path.join(HERE, "data", f"strip_cells_{w}.txt"), "w", encoding="ascii") as f:
            f.writelines(f"{i + 1} 1\n" for i, q in enumerate(wells) if q == w)
        write_series(f"stage_{w}.txt", [(0.0, OBS[w][0][1])] + [q for q in OBS[w] if q[0] > 0.0])   # 最初の読み取りより前は最初の値


def write_site():
    """平面の地図と水位"""
    g, dx = site_grid(), SITE["dx"]
    kind, faces = g["kind"], g["faces"]
    sea = {p: sea_level(p) for p in START}
    bed = round(min(v for s in sea.values() for _, v in s) - MARGIN, 2)
    pick = lambda out, wet, land: [[(out, wet, land, land)[k] for k in r] for r in kind]
    write_map("site_z.txt", pick(0.0, bed, -BASE / SAT0 + BASE), "%.4f")
    write_map("site_sd.txt", pick(1.0, -BASE, -BASE / SAT0), "%.4f")
    write_map("site_mask.txt", pick(0, 1, 1), "%d")
    write_map("site_rw.txt", pick(0, 1, 0), "%d")
    write_map("site_zone.txt", [[1 if k == 3 else 0 for k in r] for r in kind], "%d")
    with open(os.path.join(HERE, "data", "site_cells_sea.txt"), "w", encoding="ascii") as f:
        f.writelines(f"{i + 1} {j + 1}\n" for j, r in enumerate(kind) for i, k in enumerate(r) if k == 1)
    j0, i0 = faces[g["pair"]["E"]][:2]                              # 穴あき管の面は、東の井戸の組の面
    if sum(1 for f in faces if f[:2] == (j0, i0)) != 1:             # 漏水係数は、内陸側のセルの全部の面に掛かる
        sys.exit("make_init.py: the cell of the pipe has more than one wall face")
    for p, c in PIPE.items():
        leak = [[(c / (dx * -BASE) if (j, i) == (j0, i0) else K_DESIGN / T_WALL) * DAY for i in range(len(r))] for j, r in enumerate(kind)]
        write_map(f"site_leak_{p}.txt", leak, "%.6e")
        write_series(f"stage_{p}.txt", sea[p])
        v = [q for _, q in sea[p]]
        print(f"site, {p}: sea level {min(v):.2f} to {max(v):.2f} m (mean {sum(v) / len(v):.3f} m), leakance at the pipe {leak[j0][i0]:.4f} 1/day")
    n = [sum(r.count(k) for r in kind) for k in range(4)]
    print(f"site: {len(kind[0])} x {len(kind)} cells ({n[1]} sea, {n[2]} seaward of the wall, {n[3]} inland), {len(faces)} wall faces")
    for w, m in g["pair"].items():
        print(f"site: pair {w} at the wall face ({faces[m][4]:.0f}, {faces[m][5]:.0f}) m")


def write_param(tag, calc):
    """param_<組>.txt(注釈付きの雛形)の行を差し替えて、runs/<組>/<計算>/param.txt を書く"""
    if tag == "strip":
        k, dx, sd, rep = STRIP_RUNS[calc], STRIP["dx"], max(strip_depth("Wd"), strip_depth("Ed")), {}
    else:
        (period, k), dx, sd = SITE_RUNS[calc], SITE["dx"], -BASE / SAT0
        rep = {"fn_stage_val(1)": f"'stage_{period}.txt'", "fn_gwwall_leak": f"'site_leak_{period}.txt'"}
    limit = SY * dx ** 2 / (2.0 * k * sd * SUM_L_DR)                # 側方流の安定条件による時間刻みの上限 (s)
    dt = max(d for d in DTS if d <= limit)
    rel = f"runs/{tag}/{calc}"
    rep.update({"dt": f"{dt:g}", "dir_result": f"'{rel}/result'", "gw_ksh_mmh": f"{k * 3.6e6:g}"})
    out, done = [f"! このファイルは make_init.py が param_{tag}.txt から生成する"], {}
    for line in open(os.path.join(HERE, f"param_{tag}.txt"), encoding="utf-8").read().splitlines():
        line = line.split("!", 1)[0].rstrip()                       # 注釈は雛形だけに置く
        m = re.match(r"\s*([a-z_0-9]+(?:\(\d+\))?)\s*=\s*(.*)", line)
        if m and m.group(1) in rep:
            done[m.group(1)] = m.group(2)
            line = f"  {m.group(1)} = {rep[m.group(1)]}"
        if line:
            out.append(line)
    if set(rep) - set(done):
        sys.exit(f"make_init.py: param_{tag}.txt has no line for {sorted(set(rep) - set(done))}")
    if calc == TEMPLATE[tag]:                                       # 雛形の値が、表の値から作った値と同じか
        bad = [q for q in rep if q != "dir_result" and done[q] != rep[q]]
        if bad:
            sys.exit(f"make_init.py: param_{tag}.txt differs from the tables: " + ", ".join(f"{q} = {done[q]} (expected {rep[q]})" for q in bad))
    os.makedirs(os.path.join(HERE, rel), exist_ok=True)
    with open(os.path.join(HERE, rel, "param.txt"), "w", encoding="utf-8") as g:
        g.write("\n".join(out) + "\n")
    print(f"{rel}: K = {k:.1e} m/s, dt = {dt:g} s (limit {limit:.1f} s)")


def main():
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    write_strip()
    write_site()
    for tag, calc in RUNS:
        write_param(tag, calc)


if __name__ == "__main__":
    main()
