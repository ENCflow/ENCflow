#!/usr/bin/env python3
"""okushiri_tsunami の入力と設定の生成(地形と変位は fetch_data.py が data_okushiri/ に取り寄せる)

    python3 make_init.py        入力(input_<組>/)と、ケースごとの設定(set_<ケース>/。base の一番外の格子だけは param.txt)を書く
    python3 make_init.py list   ケース名を表示する

格子(配布元の区分の名前。細かい格子ほど島の海岸に近い)
  a    450 m   波源から北海道の西岸まで(区分 A)
  b    150 m   奥尻島の全体(区分 B1・B2・B3 を 1 枚にまとめる。どの区分にもない北西の隅は a から双一次で内挿)
  c1   50 m    島の南の青苗と初松前(C1)
  c23  50 m    島の西岸(C23)
  d1   16.7 m  モナイの谷のまわり(D1。ケース valley・valley17 だけ)
  e1   5.6 m   モナイの谷(E1。ケース valley だけ)
  f    50 m    島の全体(ケース fine だけ。c1・c23 の外は b を双一次で内挿した値で、地形は細かくならない)
入れ子の比を 3 にそろえるために、b・c1・c23 は配布の表の南と西の 1 行 1 列を、d1・e1 は端の行と列を使わない。
細かい格子が重なる所の標高は、親の側を子の 3 × 3 の平均に置き換える。a と b は同じ所の水深が大きく違うため、
そのままでは境界で段差ができる。

座標は、b の南西の角を原点とする km(x は東、y は北)。配列は行 0 が南、ファイルは 1 行目が北。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_okushiri")
LAST = "iwanai.csv"                                        # fetch_data.py が最後に書くファイル

# 格子: (dx (m), dt (s), 親, 親の dt との比, 南西の角のある親のセル (列, 行)。0 始まり、南西から, (列の数, 行の数))
GRID = {"a": (450.0, 0.9, None, 1, (0, 0), (379, 687)),
        "b": (150.0, 0.3, "a", 3, (164, 364), (153, 207)),
        "c1": (50.0, 0.3, "b", 1, (25, 28), (111, 93)),
        "c23": (50.0, 0.3, "b", 1, (12, 47), (39, 201)),
        "d1": (50.0 / 3, 0.1, "c23", 3, (3, 77), (90, 108)),
        "e1": (50.0 / 9, 0.025, "d1", 4, (48, 39), (51, 48)),
        "f": (50.0, 0.3, "b", 1, (5, 27), (315, 465))}
# プローブ(列, 行。0 始まり、南西から): 江差・岩内、モナイの沖(水深 55 m)、青苗の岬の西と東の沖(水深 3〜4 m)
PROBE = {"a": ((301, 333), (369, 608)), "b": ((7, 78),), "c1": ((23, 27), (40, 27))}

_30 = {"tt": "1800"}                                       # 島の海岸の最高水位は 28 分までに出そろう
_9 = {"tt": "540"}                                         # モナイの谷の最高水位は第 1 波(5 分ごろ)
# ケース: (入力の組, 格子, param.txt から差し替える設定)
CASES = {"base": ("base", ("a", "b", "c1", "c23"), {}),
         "valley": ("valley", ("a", "b", "c1", "c23", "d1", "e1"), _9),
         "valley17": ("valley17", ("a", "b", "c1", "c23", "d1"), _9),
         "valley_n015": ("valley", ("a", "b", "c1", "c23", "d1", "e1"), dict(_9, rn0="0.015")),
         "fine": ("fine", ("a", "b", "f"), _30),
         "b150": ("base", ("a", "b"), _30),
         "n015": ("base", ("a", "b", "c1", "c23"), dict(_30, rn0="0.015")),
         "n035": ("base", ("a", "b", "c1", "c23"), dict(_30, rn0="0.035")),
         "fixbed": ("base", ("a", "b", "c1", "c23"), dict(_30, bed="z0")),
         "grav2": ("base", ("a", "b", "c1", "c23"), dict(_30, f_gravity_correction="2")),
         "dthalf": ("base", ("a", "b", "c1", "c23"), dict(_30, dtscale="0.5"))}


def table(kind, name):
    """配布の表(7 桁ずつの固定幅)。kind = "z"(標高 = −水深)か "e"(地盤の変位)。(行, 列)で、行 0 が南"""
    nx, ny = (int(q) for q in name.split("-")[:2])
    with open(os.path.join(DATA, "D%s.txt" % name if kind == "z" else "I%s-17a.txt" % name)) as f:
        v = [float(ln[i:i + 7]) for ln in f for i in range(0, len(ln.rstrip()), 7) if ln[i:i + 7].strip()]
    v = np.array(v).reshape(ny, nx)[::-1]
    return -v if kind == "z" else v


def bilinear(p, x, y):
    """親の配列 p を、親のセルの番号で表した位置(列 x、行 y。中心が整数)で双一次に内挿する"""
    i, j = np.clip(np.floor(x).astype(int), 0, p.shape[1] - 2), np.clip(np.floor(y).astype(int), 0, p.shape[0] - 2)
    fx, fy = x - i, (y - j)[:, None]
    q, r = p[np.ix_(j, i)], p[np.ix_(j + 1, i)]
    return (q * (1 - fx) + p[np.ix_(j, i + 1)] * fx) * (1 - fy) + (r * (1 - fx) + p[np.ix_(j + 1, i + 1)] * fx) * fy


def inside(g, p):
    """格子 g の各セルの中心で、親の配列 p を内挿した値"""
    (i, j), (nx, ny) = GRID[g][4:]
    return bilinear(p, i - 1 / 3 + np.arange(nx) / 3, j - 1 / 3 + np.arange(ny) / 3)


def replace(p, g, c):
    """親の配列 p の、格子 g が重なるセルを、g の値 c の 3 × 3 の平均に置き換える"""
    (i, j), (nx, ny) = GRID[g][4:]
    p[j:j + ny // 3, i:i + nx // 3] = c.reshape(ny // 3, 3, nx // 3, 3).mean(axis=(1, 3))


def build(kind, grids):
    """格子ごとの標高(変位の前)か変位"""
    a = table(kind, "379-687-450m")
    u = np.full((208, 154), np.nan)                        # b の 3 枚は、端の 1 行 1 列を共有する
    u[:124], u[123:172, :61], u[123:, 60:] = (table(kind, n) for n in ("154-124-150m", "61-49-150m", "94-85-150m"))
    b = u[1:, 1:]
    b = np.where(np.isnan(b), inside("b", a), b)
    v = {"a": a, "b": b, "c1": table(kind, "112-94-50m")[1:, 1:], "c23": table(kind, "40-202-50m")[1:, 1:]}
    if "f" in grids:
        v["f"] = inside("f", b)
        for g in ("c1", "c23"):
            (i, j), (nx, ny) = GRID[g][4:]
            i, j = 3 * (i - GRID["f"][4][0]), 3 * (j - GRID["f"][4][1])
            v["f"][j:j + ny, i:i + nx] = v[g]
    if "d1" in grids:
        v["d1"] = table("z", "91-112-16.7m")[2:110, :90] if kind == "z" else inside("d1", v["c23"])
    if "e1" in grids:
        v["e1"] = table("z", "52-49-5.6m")[:48, 1:] if kind == "z" else inside("e1", v["d1"])
    for g in ("e1", "d1", "c23", "c1", "f", "b"):          # 細かい方から順に、親を平均で置き換える
        if g in v and (g in grids or g in ("c1", "c23")):
            replace(v[GRID[g][2]], g, v[g])
    return {g: v[g] for g in grids}


def write_inputs(name, grids):
    d = os.path.join(HERE, "input_" + name)
    os.makedirs(d, exist_ok=True)
    z, e = build("z", grids), build("e", grids)
    for g in grids:
        assert z[g].shape == e[g].shape == GRID[g][5][::-1], g
        for k, v in (("z", z[g] + e[g]), ("z0", z[g]), ("e", e[g])):
            np.savetxt(os.path.join(d, "%s_%s.txt" % (k, g)), v[::-1], fmt="%.3f")


def corner(g):
    """fn_nest の i0・j0(1 始まり。行は北から)"""
    _, _, p, _, (i, j), (_, ny) = GRID[g]
    return i + 1, GRID[p][5][1] - (j + ny // 3) + 1


def write_case(case):
    name, grids, sub = CASES[case]
    d = "set_" + case
    os.makedirs(os.path.join(HERE, d), exist_ok=True)
    with open(os.path.join(HERE, "param.txt"), encoding="utf-8") as f:
        text = f.read()
    text = text[:text.index("&list_record")]
    text = re.sub(r"^!   .*\n", "", text, flags=re.M)
    path = {g: "%s/%s.txt" % (d, g) for g in grids}
    if case == "base":
        path["a"] = "param.txt"
    for g in grids:
        dx, dt, parent, _, _, (nx, ny) = GRID[g]
        dt *= float(sub.get("dtscale", 1))
        s = {"dt": "%.10g" % dt, "nx": "%d, ny = %d" % (nx, ny), "dx": "%.12g, dy = %.12g" % (dx, dx),
             "fn_z": "'%s_%s.txt'" % (sub.get("bed", "z"), g), "fn_hinit": "'e_%s.txt'" % g,
             "dir_data": "'input_%s'" % name, "dir_result": "'result_%s/%s'" % (case, g), "fn_nest": "'%s/nest.txt'" % d}
        s.update({k: v for k, v in sub.items() if k not in ("bed", "dtscale")})
        if case != "base":
            s["dt_file"] = s["tt"]                         # 分布は終わりの 1 回だけ
        if parent:
            s.update(dt_recrd="3", fn_nest=None, f_bc_w="0, f_bc_e = 0, f_bc_n = 0, f_bc_s = 0")
        if g not in PROBE:
            s["fn_record"] = None
        if g == "a" and case == "base":
            continue
        out = []
        for ln in text.splitlines(True):
            m = re.match(r"  (\w+) = ", ln)
            if m and m.group(1) in s:
                v = s.pop(m.group(1))
                ln = "" if v is None else "  %s = %s\n" % (m.group(1), v)
            elif ln.startswith("! examples/"):
                ln = "! examples/okushiri_tsunami: case %s, grid %s (written by make_init.py from param.txt)\n" % (case, g)
            out.append(re.sub(r" +! .*", "", ln))
        if s:
            sys.exit("unknown settings in case %s: %s" % (case, " ".join(s)))
        if g in PROBE:
            out += ["&list_record\n", "  pbxytype = 0\n"]
            out += ["  pbxy(:,%d) = %d, %d\n" % (k, i + 1, ny - j) for k, (i, j) in enumerate(PROBE[g], 1)] + ["/\n"]
        with open(os.path.join(HERE, path[g]), "w", encoding="utf-8") as f:
            f.writelines(out)
    with open(os.path.join(HERE, d, "nest.txt"), "w") as f:
        f.write("# id parent param r r_t i0 j0\n1 0 '%s'\n" % path["a"])
        for k, g in enumerate(grids[1:], 2):
            f.write("%d %d '%s' 3 %d %d %d\n" % (k, grids.index(GRID[g][2]) + 1, path[g], GRID[g][3], *corner(g)))


def main():
    if sys.argv[1:] == ["list"]:
        print(" ".join(CASES))
        return
    if sys.argv[1:]:
        sys.exit("usage: python3 make_init.py [list]")
    if not os.path.exists(os.path.join(DATA, LAST)):
        sys.exit("data_okushiri/ is missing or incomplete: run python3 fetch_data.py first")
    done = set()
    for case, (name, grids, _) in CASES.items():
        if name not in done:
            write_inputs(name, grids)
            print("input_%s: grids %s" % (name, " ".join(grids)))
            done.add(name)
    for case in CASES:
        write_case(case)


if __name__ == "__main__":
    main()
