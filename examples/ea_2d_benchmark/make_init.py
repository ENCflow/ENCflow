#!/usr/bin/env python3
"""ea_2d_benchmark: 英国環境庁の 2 次元洪水モデルのベンチマーク(SC120002)の入力と設定を作る

  python3 make_init.py                 すべてのケースの入力(input_<ケース>/)と設定(param_<ケース>.txt)を書く。Test 8 は
                                       data_test8/(fetch_test8.py が取り寄せる)があるときだけ
  python3 make_init.py <ケース> ...    指定したケースだけ書く

ケース名は <テスト>[_dx<格子 m>][_li|_4nb|_adv1|_rivadv]。テストは t1 t2 t3 t4 t5 t6a t6b t7 t8a t8b。
  _dx10・_dx2p5  格子間隔(省略時は報告書の指定: 10・20・5・5・50・0.1・2・20・2・2 m)
  _li    局所慣性方程式(f_govequation = 1。移流項なし)
  _4nb   4 近傍の対照(&list_enc の p_diagratio = 0。斜めのエッジを使わない)
  _adv1  移流項の補間を 1 次精度の風上差分にする(&list_enc の f_advection_scheme = 1)
  _rivadv  Test 7 の河道のセルの移流項を落とさない(&list_channel の f_channel_advection = 1 = ENCflow の既定。README)

入力の作り方は README の「入力の作り方」。どのテストも、報告書の付録 A の指定(格子間隔・粗度係数・境界条件・計算時間・
出力点)に従い、モデルの設定は既定のまま使う(例外は、Test 7 の河道のセルの移流項を落とすことだけ)。data_ea2013/ の値は公式
データから抜き出したもの(extract_inputs.py)。
"""
import csv
import gzip
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA, DATA8 = "data_ea2013", "data_test8"
RUNS = ("t1", "t2", "t3", "t4", "t5", "t6a", "t6b")
RUN7, RUN8 = ("t7",), ("t8a", "t8b")
SENS = ("t1_dx5", "t2_dx10", "t3_dx2p5", "t3_adv1", "t3_li", "t4_dx10", "t4_dx10_4nb", "t4_dx10_li", "t5_4nb", "t5_li",
        "t6a_dx0p05", "t6b_li")
SENS7 = ("t7_rivadv",)
DX = {"t1": 10.0, "t2": 20.0, "t3": 5.0, "t4": 5.0, "t5": 50.0, "t6a": 0.1, "t6b": 2.0, "t7": 20.0, "t8a": 2.0, "t8b": 2.0}
# 時間刻み / 格子間隔 (s/m)。クーラン数の最大が 0.3〜0.6 になる値
DT_PER_DX = {"t1": 0.2, "t2": 0.2, "t3": 0.1, "t4": 0.1, "t5": 0.04, "t6a": 0.1, "t6b": 0.025, "t7": 0.04, "t8a": 0.125, "t8b": 0.125}
# 計算時間、プローブの間隔、分布の出力の間隔 (s)
TIMES = {"t1": (72000, 60, 72000), "t2": (172800, 300, 172800), "t3": (900, 2, 900), "t4": (18000, 20, 3600), "t5": (108000, 60, 108000),
         "t6a": (120, 0.1, 120), "t6b": (1800, 1, 1800), "t7": (259200, 300, 259200), "t8a": (18000, 30, 18000), "t8b": (18000, 30, 18000)}
TT_SENS = {"t2": 43200, "t6a": 30, "t6b": 600, "t7": 86400}      # 感度のケースの計算時間 (s)(比べる図の範囲まで)
RN7 = (0.028, 0.04)          # Test 7 の河道・氾濫原の粗度係数(報告書の指定)
SECTIONS7 = ("M015", "M025", "M035", "M045")      # Test 7 の川の出力の断面(流量の測線 1〜4)
DRY = 9999.0                 # 計算領域の外の地盤高(使われない)


# ---- データの読み取り --------------------------------------------------------------------------------------------------
def table(name):
    """data_ea2013/ の CSV(.gz)の行(辞書)。# の行は説明"""
    p = os.path.join(HERE, DATA, name)
    with (gzip.open(p, "rt") if name.endswith(".gz") else open(p)) as f:
        return list(csv.DictReader(r for r in f if not r.startswith("#")))


def series(test, what):
    return [(float(r["t_min"]), float(r["value"])) for r in table("series.csv") if r["test"] == test and r["what"] == what]


def points(test, scale=1.0):
    return [(r["point"], float(r["x_m"]) * scale, float(r["y_m"]) * scale) for r in table("points.csv") if r["test"] == test]


def profile(test, kind, a, b):
    r = np.array([[float(v[a]), float(v[b])] for v in table("profiles.csv") if v["test"] == test and v["kind"] == kind])
    return r[:, 0], r[:, 1]


# ---- 格子と書き出し ----------------------------------------------------------------------------------------------------
class Grid:
    """正方格子。x0・y0 = 南西の角、行 0 = 北端。セル番号 (i, j) は西から・北から 1 始まり"""
    def __init__(s, x0, y0, nx, ny, dx):
        s.x0, s.y0, s.nx, s.ny, s.dx = x0, y0, nx, ny, dx
        s.xc, s.yc = x0 + dx * (np.arange(nx) + 0.5), y0 + dx * (ny - np.arange(ny) - 0.5)
        s.X, s.Y = np.meshgrid(s.xc, s.yc)

    def cell(s, x, y):
        return int((x - s.x0) // s.dx) + 1, s.ny - int((y - s.y0) // s.dx)

    def around(s, x, y, mask):
        """点を囲む 4 つのセルの中心の双 1 次補間の重み [(i, j, w)]。計算領域の外のセルは除いて重みをそろえる"""
        fx, fy = (x - s.x0) / s.dx - 0.5, (y - s.y0) / s.dx - 0.5
        i0, k0 = math.floor(fx + 1e-9), math.floor(fy + 1e-9)
        out = []
        for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):
            w = abs(1 - a - (fx - i0)) * abs(1 - b - (fy - k0))
            i, j = i0 + a, s.ny - 1 - k0 - b
            if w > 1e-6 and 0 <= i < s.nx and 0 <= j < s.ny and mask[j, i]:
                out.append((i + 1, j + 1, w))
        t = sum(w for *_, w in out)
        return [(i, j, w / t) for i, j, w in out]


def cells(key, k, ij):
    return "".join("  %s(:,%d,%d) = %d, %d\n" % (key, m, k, i, j) for m, (i, j) in enumerate(ij, 1))


def pairs(key, k, tv):
    return "".join("  %s(:,%d,%d) = %.8g, %.6g\n" % (key, m, k, t, v) for m, (t, v) in enumerate(tv, 1))


def bound(kind, ij, tv, k=1):
    """境界条件の 1 組: kind = stage(水位)・inflow(格子の枠からの流入)・source(領域の中のセルへの流入)"""
    c = {"stage": "stage", "inflow": "inflow", "source": "src"}[kind]
    return "&list_bound_%s\n%s%s/\n" % (kind, cells(c + "_cell", k, ij), pairs(c + "_val", k, tv))


def write(d, g, z, mask, rn, probes, level=None, h0=None, files=None, geo=(), lines=()):
    """入力のフォルダー d に、格子・地盤高・初期条件・プローブと、files(名前 → 中身)を書く。probes = [(点, i, j, 重み)]、
    lines = 流量の測線 [(右岸の i, j, 左岸の i, j)]"""
    os.makedirs(d, exist_ok=True)
    save = lambda name, a, fmt: np.savetxt(os.path.join(d, name), a, fmt=fmt)
    save("z.txt", np.where(mask & np.isfinite(z), z, DRY), "%.5f")
    save("mask.txt", mask.astype(int), "%d")
    L = ["nx = %d" % g.nx, "ny = %d" % g.ny, "dx = %g" % g.dx, "dy = %g" % g.dx, "f_ztype = 1", "fn_z = 'z.txt'", "f_masktype = 1",
         "fn_mask = 'mask.txt'"]
    if np.isscalar(rn):
        L += ["f_rntype = 0", "rn0 = %g" % rn]
    else:
        save("rn.txt", rn, "%.5f")
        L += ["f_rntype = 1", "fn_rn = 'rn.txt'"]
    f = {"geoinfo.txt": "&list_geoinfo\n" + "".join("  %s\n" % v for v in L + list(geo)) + "/\n"}
    if h0 is not None:
        save("h0.txt", h0, "%.5f")
        f["initial.txt"] = "&list_initial\n  f_htype = 1\n  fn_hinit = 'h0.txt'\n/\n"
    elif level is not None:
        f["initial.txt"] = "&list_initial\n  f_htype = 2\n  e0 = %g\n/\n" % level
    else:
        f["initial.txt"] = "&list_initial\n  f_htype = 0\n  h0 = 0.0\n/\n"
    f["record.txt"] = ("&list_record\n  pbxytype = 0\n" + "".join("  pbxy(:,%d) = %d, %d\n" % (n, i, j) for n, (_, i, j, _) in enumerate(probes, 1))
                       + "".join("  flxy(:,%d) = %d, %d, %d, %d\n" % ((n,) + v) for n, v in enumerate(lines, 1)) + "/\n")
    f["probes.csv"] = ("# x0=%.10g y0=%.10g nx=%d ny=%d dx=%g cells=%d\nno,point,w,i,j,z_m\n" % (g.x0, g.y0, g.nx, g.ny, g.dx, mask.sum())
                       + "".join("%d,%s,%.6f,%d,%d,%.5f\n" % (n, p, w, i, j, z[j - 1, i - 1]) for n, (p, i, j, w) in enumerate(probes, 1)))
    f.update(files or {})
    for name, text in f.items():
        with open(os.path.join(d, name), "w") as o:
            o.write(text)
    print("%s: %d x %d cells of %g m, %d active, %d probes" % (os.path.basename(d), g.nx, g.ny, g.dx, mask.sum(), len(probes)))


def bilin(g, mask, P):
    return [(n, i, j, w) for n, x, y in P for i, j, w in g.around(x, y, mask)]


# ---- テストごとの入力 --------------------------------------------------------------------------------------------------
def test1(d, dx, var):
    """切り離された窪地への浸水: 700 × 100 m。西の端の外側に、与えた水位を持たせる 1 列を足す"""
    nx, ny = round(700 / dx), round(100 / dx)
    g = Grid(-dx, 0.0, nx + 1, ny, dx)
    z, m = np.interp(g.X, *profile("1", "profile", "x_m", "z_m")), np.ones((ny, nx + 1), bool)
    write(d, g, z, m, 0.03, bilin(g, m, points("1")), level=9.7,
          files={"boundary.txt": bound("stage", [(1, j + 1) for j in range(ny)], series("1", "level_m"))})


def test2(d, dx, var):
    """窪地の氾濫: 2000 × 2000 m。北西の角の 100 m から流入。北に領域の外の 1 行を足す(北西の角のセルの北の辺からは入れない)"""
    n = round(2000 / dx)
    z = np.array([[float(v) for v in r.values()] for r in table("test2_z%d.csv.gz" % round(dx))])
    g = Grid(0.0, 0.0, n, n + 1, dx)
    z, m = np.vstack([np.full((1, n), DRY), z]), np.ones((n + 1, n), bool)
    m[0] = False
    write(d, g, z, m, 0.03, bilin(g, m, points("2")),
          files={"boundary.txt": bound("inflow", [(1, j + 2) for j in range(round(100 / dx))], series("2", "inflow_m3s"))})


def test3(d, dx, var):
    """小さな障害を越える運動量: 300 × 100 m。西の端の全幅から流入。北と南に領域の外の 1 行ずつを足す"""
    nx, ny = round(300 / dx), round(100 / dx)
    g = Grid(0.0, -dx, nx, ny + 2, dx)
    z, m = np.interp(g.X, *profile("3", "profile", "x_m", "z_m")), np.ones((ny + 2, nx), bool)
    m[[0, -1]] = False
    write(d, g, z, m, 0.01, bilin(g, m, points("3")),
          files={"boundary.txt": bound("inflow", [(1, j + 2) for j in range(ny)], series("3", "inflow_m3s"))})


def test4(d, dx, var):
    """平らな氾濫原を広がる水: 1000 × 2000 m。西の端の中央の 20 m から流入"""
    nx, ny, k = round(1000 / dx), round(2000 / dx), round(20 / dx)
    g = Grid(0.0, 0.0, nx, ny, dx)
    m = np.ones((ny, nx), bool)
    write(d, g, np.zeros((ny, nx)), m, 0.05, bilin(g, m, points("4")),
          files={"boundary.txt": bound("inflow", [(1, ny // 2 - k // 2 + 1 + a) for a in range(k)], series("4", "inflow_m3s"))})


def test5(d, dx, var):
    """谷の氾濫: 50 m 格子。上流の端の流入の線(長さ 263 m、格子に対して 45°)に接する 4 つのセルへ入れる"""
    with gzip.open(os.path.join(HERE, DATA, "test5_z.csv.gz"), "rt") as f:
        h = dict(re.findall(r"(x0|y0|nx|ny) = ([\d.]+)", "".join(f.readline() for _ in range(2))))
    g = Grid(float(h["x0"]), float(h["y0"]), int(h["nx"]), int(h["ny"]), dx)
    z = np.full((g.ny, g.nx), np.nan)
    for r in table("test5_z.csv.gz"):
        z[int(r["j"]) - 1, int(r["i"]) - 1] = float(r["z_m"])
    m = np.isfinite(z)
    a, b = np.array(LINE5)
    t = (b - a) / np.hypot(*(b - a))
    s, r = (g.X - a[0]) * t[0] + (g.Y - a[1]) * t[1], (g.X - a[0]) * t[1] - (g.Y - a[1]) * t[0]
    k = m & (s > -dx / 4) & (s < np.hypot(*(b - a)) + dx / 4) & (abs(r) < 0.75 * dx)
    write(d, g, z, m, 0.04, bilin(g, m, points("5")),
          files={"boundary.txt": bound("source", [(i + 1, j + 1) for j, i in zip(*np.nonzero(k))], series("5", "inflow_m3s"))})


LINE5 = ((232596.797, 830479.5), (232782.953, 830293.5))      # Test 5 の流入の線の両端(公式データの Test5BC_polyline)


def test6(d, dx, var, sc=1.0):
    """ダム破壊: 長さ 99 m・幅 3.6 m の水路。幅 1 m の開口と、斜めに置いた建物。6B は平面と水深が 20 倍(公式の地形では、側壁ぎわの
    底の盛り上がりの高さは 6A と同じ)。側壁・ダム・建物は計算領域の穴。初期は、上流が水位 0.4 m、下流が 0.02 m(6B は 8 m・0.4 m)の
    水平な水面"""
    u, k = dx / sc, round(0.1 * sc / dx)                      # 6A の長さでの格子間隔、0.1 m のセルを分ける数
    g = Grid(-7.6 * sc, -1.8 * sc, round(99.1 / u), round(3.6 / u), dx)
    x, y = g.X / sc, g.Y / sc
    z = np.interp(y, *profile("6", "section", "y_m", "z_m"))
    m = ~((x > -0.8) & (x < 0) & (abs(y) > 0.5))
    for a, b in zip(*profile("6", "building", "x_m", "y_m")):
        m &= ~((abs(x - a) < 0.05) & (abs(y - b) < 0.05))
    assert u >= 0.099 or k > 1
    h0 = np.maximum(np.where(x < 0, 0.4, 0.02) * sc - z, 0) * m
    write(d, g, z, m, 0.01 if sc == 1 else 0.05, bilin(g, m, points("6A", sc)), h0=h0)


def test7(d, dx, var):
    """川と氾濫原: セヴァーン川の 20 m 格子(README の「入力の作り方」)"""
    with gzip.open(os.path.join(HERE, DATA, "test7_cells.csv.gz"), "rt") as f:
        h = dict(re.findall(r"(x0|y0|nx|ny) = ([\d.]+)", "".join(f.readline() for _ in range(2))))
    g = Grid(float(h["x0"]), float(h["y0"]), int(h["nx"]), int(h["ny"]), dx)
    z, riv, plain = np.full((g.ny, g.nx), np.nan), np.zeros((g.ny, g.nx), bool), np.zeros((g.ny, g.nx), bool)
    share, crest = np.zeros(z.shape), np.full(z.shape, -999.0)
    for r in table("test7_cells.csv.gz"):
        a = int(r["j"]) - 1, int(r["i"]) - 1
        z[a] = float(r["z_m"])
        (riv if r["kind"] == "r" else plain)[a] = True
        share[a], crest[a] = float(r["share"] or 0), float(r["crest_m"] or -999)
    m = riv | plain
    S = {}
    for r in table("test7_sections.csv.gz"):
        S.setdefault(r["section"], []).append([float(r[k]) for k in ("chainage_m", "z_m", "x_m", "y_m")])

    def across(name, zmax=99.0):
        """横断面の線の通る河道のセル(左岸から)と、線がセルを通る長さ (m)"""
        a, out = np.array(S[name]), {}
        for q in np.arange(a[0, 0], a[-1, 0], 2.0):
            c = g.cell(np.interp(q, a[:, 0], a[:, 2]), np.interp(q, a[:, 0], a[:, 3]))
            if riv[c[1] - 1, c[0] - 1] and z[c[1] - 1, c[0] - 1] < zmax:
                out[c] = out.get(c, 0.0) + 2.0
        return out

    def lowest(x, y, r, sel):
        """(x, y) から r m 以内で地盤高が最も低いセル"""
        k = np.argwhere(sel & (np.hypot(g.X - x, g.Y - y) < r))
        j, i = min(k, key=lambda c: z[c[0], c[1]])
        return int(i) + 1, int(j) + 1

    def crossing(name):
        """断面の最も低いセルを通って河道を両岸まで横切る、行か列(短い方)に沿う測線の (右岸の i, j, 左岸の i, j)。両端は河道の外の 1 セル"""
        i, j = min(across(name), key=lambda c: z[c[1] - 1, c[0] - 1])
        runs = []
        for a, b in ((1, 0), (0, 1)):
            e = []
            for s in (-1, 1):
                k = 1
                while riv[j + s * k * b - 1, i + s * k * a - 1]:
                    k += 1
                e.append((i + s * k * a, j + s * k * b))
            runs.append(e)
        e = min(runs, key=lambda e: abs(e[1][0] - e[0][0]) + abs(e[1][1] - e[0][1]))
        t = np.subtract(S[name][-1][2:], S[name][0][2:])      # 左岸から右岸へ
        return sum(sorted(e, key=lambda c: c[1] * t[1] - c[0] * t[0]), ())
    # プールブルック川の暗渠(直径 5 m の円形 = 同じ断面積の幅 3.927 × 高さ 5 m)と、氾濫原 1 の南端の堤防の開口(幅 10 m、敷高 10 m)
    L = "&list_struct_culvert\n"
    for n, (a, b, B, H, zb, ln) in enumerate(((lowest(384893, 240875, 25, plain), lowest(384925, 240915, 30, riv), math.pi * 1.25, 5, 6.25, 10),
                                              (lowest(384606, 242500, 28, plain), lowest(384678, 242385, 30, riv), 10, 10, 10, 0)), 1):
        L += cells("culv_in_cell", n, [a]) + cells("culv_out_cell", n, [b])
        L += "".join("  culv_%s(%d) = %g\n" % (k, n, v) for k, v in
                     (("width", round(B, 3)), ("height", H), ("zin", zb), ("zout", zb), ("length", ln), ("manning", 0.02)))
    # 下流端(断面 M054)は、水位流量曲線の流量を抜く取水。流量はセルに等分されるので、水位が下がっても水に浸かる低いセルを選ぶ
    a, b = np.array(S["M054"])[[0, -1], 2:]
    t = (b - a) / np.hypot(*(b - a))
    end = np.argwhere(riv & (abs((g.X - a[0]) * t[1] - (g.Y - a[1]) * t[0]) < 1.5 * dx) & (z < 5.0))
    L += "/\n&list_struct_diversion\n" + cells("div_in_cell", 1, [(int(i) + 1, int(j) + 1) for j, i in sorted(end, key=lambda c: z[c[0], c[1]])])
    L += "".join("  div_rule(:,%d,1) = %.6g, %.6g\n" % (k, a, b) for k, (a, b) in enumerate(series("7", "rating"), 1)) + "/\n"
    P = [(n,) + g.cell(x, y) + (1.0,) for n, x, y in points("7")]
    P += [(n,) + min(across(n), key=lambda c: z[c[1] - 1, c[0] - 1]) + (1.0,) for n in SECTIONS7]
    write(d, g, z, m, np.where(riv, *RN7), P, h0=np.where(m, np.maximum(9.8 - np.nan_to_num(z), 0), 0),
          files={"boundary.txt": bound("source", list(across("M013", 9.0)), series("7", "inflow_m3s")), "structure.txt": L,
                 "channel.txt": CHANNEL7 % 0},
          geo=("fn_rw = 'rw.txt'", "depth_rw = 0.0", "rn0_rw = %.5g" % RN7[0]), lines=[crossing(n) for n in SECTIONS7])
    np.savetxt(os.path.join(d, "rw.txt"), riv.astype(int), fmt="%d")
    np.savetxt(os.path.join(d, "width.txt"), np.where(riv, np.where(share >= 0.975, 9999.0, share * dx), 0.0), fmt="%.2f")
    np.savetxt(os.path.join(d, "crest.txt"), crest, fmt="%.3f")


# Test 7 の河道: 占有率から求めた幅、岸の天端(絶対標高)。河道のセルの移流項は落とす(深さが横断に変わる河道を数セルで表すと、移流項が
# 余分な抵抗を生む。README の「感度」)
CHANNEL7 = "&list_channel\n  fn_width = 'width.txt'\n  fn_bank = 'crest.txt'\n  f_bank_datum = 2\n  f_bank_mode = 0\n  f_channel_advection = %d\n/\n"


# ---- Test 8(グラスゴーの市街地) ---------------------------------------------------------------------------------------
def raster(name):
    """data_test8/ の 0.5 m のラスタ(北の行から。欠測は nan)と南西の角"""
    with open(os.path.join(HERE, DATA8, name)) as f:
        h = {k.lower(): float(v) for k, v in (f.readline().split() for _ in range(6))}
        z = np.array([np.array(f.readline().split(), float) for _ in range(int(h["nrows"]))])
    return np.where(z == h["nodata_value"], np.nan, z), h["xllcorner"], h["yllcorner"]


def block(a, m):
    """m × m 個ずつの平均(欠測は除く)。北と東の余りは使わない"""
    r, c = a.shape[0] // m, a.shape[1] // m
    b = a[a.shape[0] - r * m:, :c * m].reshape(r, m, c, m)
    n = np.isfinite(b).sum((1, 3))
    return np.where(n > 0, np.nansum(b, axis=(1, 3)) / np.maximum(n, 1), np.nan)


D8, N8, ZI8, ZO8, L8 = 1.4, 0.017, 29.46, 23.49, 873.0       # Test 8B の管: 直径、粗度係数、マンホールの管底高、下流端の管底高、下流側の長さ
MANHOLE = (264896, 664747)                                   # 8A の流入点、8B のマンホール
POINTS8 = [(str(n), x, y) for n, (x, y) in enumerate(((264682, 664581), (264538, 664665), (264356, 664487), (264202, 664553), (264334, 664561),
           (264574, 664555), (264710, 664699), (264308, 664647), (264222, 664611)), 1)]      # 出力点(公式データの Test8Output.csv)


def pipe_rating():
    """マンホールの水位に対して、下流の管へ流れ込む流量: 入口の限界流量と、満管の流量の小さい方"""
    K = math.pi * D8**2 / 4 * (D8 / 4)**(2 / 3) / N8
    out = [(ZI8, 0.0)]
    for e in np.r_[np.arange(ZI8 + 0.1, ZI8 + D8 + 0.01, 0.1), np.arange(31.0, 33.01, 0.25)]:
        th = 2 * math.acos(1 - 2 * min((e - ZI8) / D8, 0.999))
        A, T = D8**2 / 8 * (th - math.sin(th)), D8 * math.sin(th / 2)
        out.append((e, min(A * math.sqrt(9.8 * A / T), K * math.sqrt(max(e - ZO8 - D8, 0) / L8))))
    return out


def test8(d, dx, var, sewer=False):
    """グラスゴーの市街地: 2 m 格子(0.5 m の地形の平均)。8A = 雨と 1 点からの流入、8B = 満杯になった管のマンホールからの流出"""
    k = round(dx / 0.5)
    z5, x0, y0 = raster("dem.asc")
    z, road = block(z5, k), block(np.where(raster("manning.asc")[0] < 0.03, 1.0, 0.0), k) >= 0.5
    g = Grid(x0, y0, z.shape[1], z.shape[0], dx)
    m, (i, j) = np.isfinite(z), g.cell(*MANHOLE)
    rn, f, h0 = np.where(road, 0.02, 0.05), {}, None
    if sewer:                                                 # 建物は領域の穴、マンホールは管底まで掘った 1 セル
        m &= block(np.isfinite(raster("buildings.asc")[0]).astype(float), k) < 0.5
        z[j - 1, i - 1] = ZI8
        h0 = np.zeros(z.shape)
        h0[j - 1, i - 1] = 0.62                               # 基底流量 1.6 m³/s のときの水深
        with open(os.path.join(HERE, DATA8, "pipe_inflow.csv")) as o:
            q = [tuple(float(v) for v in r[:2]) for r in list(csv.reader(o))[1:] if r and r[0]]
        f["structure.txt"] = ("&list_struct_diversion\n" + cells("div_in_cell", 1, [(i, j)])
                              + "".join("  div_rule(:,%d,1) = %.3f, %.4f\n" % (n, a, b) for n, (a, b) in enumerate(pipe_rating(), 1)) + "/\n")
    else:
        with open(os.path.join(HERE, DATA8, "inflow_8a.csv")) as o:
            q = [tuple(float(v) for v in r) for r in list(csv.reader(o))[1:]]
        f["precip.txt"] = "&list_precip\n  prtype = 1\n  dt_prupdate = 0.05\n" + "".join(
            "  prval(:,%d) = %g, %g\n" % (n, a, b) for n, (a, b) in enumerate(((0, 0), (0.9999, 0), (1, 400), (4, 400), (4.0001, 0), (300, 0)), 1)) + "/\n"
    f["boundary.txt"] = bound("source", [(i, j)], q)
    write(d, g, z, m, rn, bilin(g, m, POINTS8) + ([("MH", i, j, 1.0)] if sewer else []), h0=h0, files=f)


BUILD = {"t1": test1, "t2": test2, "t3": test3, "t4": test4, "t5": test5, "t6a": test6, "t6b": lambda d, dx, v: test6(d, dx, v, 20.0), "t7": test7,
         "t8a": test8, "t8b": lambda d, dx, v: test8(d, dx, v, True)}


# ---- 設定 --------------------------------------------------------------------------------------------------------------
def parse(case):
    """(テスト, 格子間隔, 変えたものの集合)"""
    t, *v = case.split("_")
    if t not in BUILD or any(not re.fullmatch(r"dx\d+(p\d+)?|li|4nb|adv1|rivadv", a) for a in v):
        sys.exit("cannot read the case name %s (e.g. t2, t4_dx10_4nb)" % case)
    dx = next((float(a[2:].replace("p", ".")) for a in v if a.startswith("dx")), DX[t])
    return t, dx, {a for a in v if not a.startswith("dx")}


def input_dir(case):
    t, dx, var = parse(case)
    return "input_" + t + ("" if dx == DX[t] else "_dx" + ("%g" % dx).replace(".", "p"))


def write_param(case):
    """param.txt(Test 2)の値を差し替えて param_<ケース>.txt を書く"""
    t, dx, var = parse(case)
    tt, rec, out = TIMES[t]
    if case != t:
        tt = TT_SENS.get(t, tt)
        out = min(out, tt)
    d = input_dir(case)
    kv = {"dt": "%.6g" % (DT_PER_DX[t] * dx), "tt": "%g" % tt, "dt_disp": "%g" % (tt / 20), "dt_file": "%g" % out, "dt_recrd": "%g" % rec,
          "dir_data": "'%s'" % d, "dir_result": "'result_%s'" % case, "f_govequation": "1" if "li" in var else "0"}
    s = open(os.path.join(HERE, "param.txt")).read()
    s = s[s.index("&list_sysparam"):]
    for k, v in kv.items():
        s, n = re.subn(r"(?m)^(  %s = )('[^']*'|\S+)( *)" % k, lambda m: m.group(1) + v + " " * max(len(m.group(2) + m.group(3)) - len(v), 0), s)
        assert n == 1, k
    s = re.sub(r"(?m) +$", "", s)
    if tt != TIMES[t][0]:
        s = s.replace("報告書が指定した時刻", "感度を比べる時間の終わりまで(報告書の指定より短い)")
    if t == "t7":
        s = s.replace("報告書が指定した間隔", "報告書の指定は 60 s")
    s = s.replace("'input_t2/", "'%s/" % d)
    add = ["  fn_%s = '%s/%s.txt'" % (k, d, k) for k in ("precip", "channel", "structure") if os.path.exists(os.path.join(HERE, d, k + ".txt"))]
    enc = {"4nb": "  p_diagratio = 0          ! 斜めのエッジを使わない(4 近傍)\n", "adv1": "  f_advection_scheme = 1   ! 移流項は 1 次精度の風上差分\n"}
    enc = "".join(v for k, v in enc.items() if k in var)
    if enc:
        add.append("  fn_enc = 'param_%s.txt'" % case)
    if "rivadv" in var:
        add = ["  fn_channel = 'param_%s.txt'" % case if "fn_channel" in v else v for v in add]
    if not os.path.exists(os.path.join(HERE, d, "boundary.txt")):          # Test 6 は閉じた領域
        s = re.sub(r"(?m)^  fn_boundary.*\n", "", s)
    s = s.replace("  dir_data", "\n".join(add + ["  dir_data"]), 1)
    s = "! ケース %s(make_init.py が param.txt から書いた)\n" % case + s + ("&list_enc\n%s/\n" % enc if enc else "") + (CHANNEL7 % 1 if "rivadv" in var else "")
    with open(os.path.join(HERE, "param_%s.txt" % case), "w") as f:
        f.write(s)


def main():
    have8 = os.path.exists(os.path.join(HERE, DATA8, "dem.asc"))
    todo = sys.argv[1:] or RUNS + SENS + RUN7 + SENS7 + (RUN8 if have8 else ())
    done = set()
    for c in todo:
        t, dx, var = parse(c)
        d = input_dir(c)
        if d not in done:
            BUILD[t](os.path.join(HERE, d), dx, var)
            done.add(d)
        if c != "t2":
            write_param(c)
    if not sys.argv[1:] and not have8:
        print("Test 8: run python3 fetch_test8.py first (no %s/)" % DATA8)


if __name__ == "__main__":
    main()
