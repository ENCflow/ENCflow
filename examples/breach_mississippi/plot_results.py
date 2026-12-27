#!/usr/bin/env python3
"""breach_mississippi: 計算と計測の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.webp      計算の範囲の地形・堤防・破堤口・水位計と、破堤口を横切る断面(川底と堤内地の高さ)
  discharge.svg   川の流量・破堤口の幅(入力)と、破堤口の流量の時間変化(計測と計算)
  cases.svg       堤防の表し方・破堤口の扱いごとの、破堤口の流量の時間変化
  bed.webp        地盤高の変化(洪水の後の測量、砂の地盤を動かした計算、砂の運び方と浮遊砂の式を変えた計算)
  sections.svg    破堤口の横断の水深(ADCP の計測と計算。深い順に並べる)と、洗掘の溝に沿う最も低い地盤高(1994 年 2 月の
                  測量と計算)

指標の定義(数表と README):
  時刻           1993 年 7 月 1 日 0 時(現地の夏時間)からの日数。計算の時刻は make_init.TC 倍に縮めてある
  破堤口の流量   川の横断の流量(Powers 島の堤防の西を含む)の、破堤口の上流 − 下流
  比             計測した日の正午の、計算 / 計測。「合計の比」は、比べる日の計算の合計 / 計測の合計
  洗掘の量       破堤口から 6 km 以内で、初めの地盤高より低くなった分の体積(堤内地・河川敷と、川岸の砂のセル)
  溝の平均の幅   1 m・5 m より深く掘れたセルの面積 / 溝の長さ(channel の説明)
  距離ごとの量   溝に沿う堤防からの距離(along の説明)で分けた、洗掘の量
  通水能         溝を横切る 600 m の線に沿う、水深の 5/3 乗の合計。粗度と水面勾配が同じなら流量に比例する
  市松の凹凸     堆積した砂の、1 セルおきに交互に変わる成分(checker の説明)
終わった計算の結果ディレクトリだけを扱う(H9999.bil がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import csv
import heapq
import os
import sys
from datetime import datetime, timedelta

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_init as mi  # noqa: E402

BREAK_MID = mi.BREAK.mean(axis=0)


def done(case):
    return os.path.isfile(os.path.join(HERE, "result_" + case, "H9999.bil"))


def rows(path):
    with open(path) as f:
        return np.array([[float(v) for v in r[:4]] for r in csv.reader(l for l in f if not l.startswith("#")) if len(r) > 2])


def days(case, minutes):
    return mi.PERIOD[mi.CASES[case][1]][0] + np.asarray(minutes) / 1440.0 * mi.TC


_model = {}


def model(case):
    """計算の (日, 破堤口の流量, RM 35 の川の流量, 水位計 8 点の水位)"""
    if case not in _model:
        d = os.path.join(HERE, "result_" + case)
        q = [rows(os.path.join(d, "fluxes", "flux%04d.csv" % k)) for k in (1, 2, 3, 4)]
        w = [rows(os.path.join(d, "probes", "probe%04d.csv" % k)) for k in range(1, 9)]
        _model[case] = (days(case, q[0][:, 1]), q[1][:, 2] - q[3][:, 2], q[0][:, 2], days(case, w[0][:, 1]),
                        np.array([p[:, 2] + p[:, 3] for p in w]))
    return _model[case]


def measured():
    """計測の (日, 破堤口の流量)、(日, RM 35 の流量)"""
    r = mi.table("break1993.csv")
    t = [mi.day(v["date"]) + float(v["hour"]) / 24 for v in r]
    pick = lambda k: np.array([(a, float(v[k])) for a, v in zip(t, r) if v[k]])
    return pick("break_discharge_m3s"), pick("discharge_rm35_m3s")


def label(d):
    return (datetime(1993, 7, 1) + timedelta(days=d)).strftime("%b %d")


def ratios(case):
    qm = measured()[0]
    t, q = model(case)[:2]
    k = (qm[:, 0] > t[0] + 0.5) & (qm[:, 0] <= t[-1] + 0.02)
    return qm[k, 0], np.interp(qm[k, 0], t, q), qm[k, 1]


def times(case):
    """分布の出力の (番号, 日)"""
    out = []
    with open(os.path.join(HERE, "result_" + case, "FILENUMBER.csv")) as f:
        for r in csv.reader(l for l in f if not l.startswith("#")):
            if r and int(r[0]) < 9998:
                out.append((int(r[0]), float(days(case, float(r[2]) / 60.0))))
    return out


def field(case, name, n):
    g = grid()
    return np.fromfile(os.path.join(HERE, "result_" + case, "%s%04d.bil" % (name, n)), "<f4").reshape(g["ny"], g["nx"])


_grid = {}


def grid():
    if not _grid:
        _grid.update(mi.read_data())
    return _grid


def start(case):
    return np.loadtxt(os.path.join(HERE, "input_" + case, "z.txt"))


def cell(e, n):
    """座標のセルの添字(行, 列)"""
    return np.clip(((mi.N0 - np.asarray(n)) / mi.DX).astype(int), 0, grid()["ny"] - 1), \
        np.clip(((np.asarray(e) - mi.E0) / mi.DX).astype(int), 0, grid()["nx"] - 1)


def near(r=6000.0):
    g = grid()
    return (g["code"] > 0) & (np.hypot(g["E"] - BREAK_MID[0], g["N"] - BREAK_MID[1]) < r)


def scour(d):
    """地盤高の変化 d (m) から、(洗掘の量, 堤内地と河川敷の堆積の量) (百万 m3)。川底は動かないので、川の側で洗掘になるのは川岸の砂のセル"""
    k, v = near(), mi.DX ** 2 / 1e6
    land = k & np.isin(grid()["code"], (3, 4))
    return -d[k & (d < 0)].sum() * v, d[land & (d > 0)].sum() * v


def survey():
    """1994 年 2 月の測量の、地盤高の変化(m。洗掘が負)"""
    g = grid()
    d = np.zeros(g["ground"].shape)
    for r in mi.table("scour1994.csv"):
        j, i = int(r["j"]) - 1, int(r["i"]) - 1
        d[j, i] = float(r["ground_m"]) - g["ground"][j, i]
    return d


def channel(d, depth=5.0):
    """洗掘の溝(depth より深く掘れ、破堤口に最も近いセルから 8 近傍でつながるセル)の長さと平均の幅(m)。長さは最も遠い
    セルまでの道のり、平均の幅は 面積 / 長さ"""
    g, m = grid(), d < -depth
    j, i = np.unravel_index(np.where(m, np.hypot(g["E"] - BREAK_MID[0], g["N"] - BREAK_MID[1]), 1e9).argmin(), m.shape)
    dist, queue = {(j, i): 0.0}, [(0.0, j, i)]
    while queue:
        s, j, i = heapq.heappop(queue)
        for dj, di in ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)):
            c, t = (j + dj, i + di), s + mi.DX * np.hypot(dj, di)
            if m[c] and t < dist.get(c, 1e9):
                dist[c] = t
                heapq.heappush(queue, (t,) + c)
    length = max(dist.values()) + mi.DX
    return length, len(dist) * mi.DX ** 2 / length


def along():
    """セルごとの、洗掘の溝に沿う堤防からの距離 (m。川の側が負): 測量した断面をたどる線(scour_path)の、最も近い点の値"""
    g, (s, X, _) = grid(), scour_path()
    out = np.full(g["E"].shape, np.nan)
    k = near()
    out[k] = s[((g["E"][k][:, None] - X[:, 0]) ** 2 + (g["N"][k][:, None] - X[:, 1]) ** 2).argmin(1)]
    return out


BANDS = (-np.inf, 0.0, 300.0, 700.0, 1200.0, 1800.0, 2600.0, np.inf)            # 距離の区切り (m)


def by_distance(d):
    """溝に沿う距離 BANDS ごとの、洗掘の量 (百万 m3)"""
    s, k = along(), near() & (d < 0)
    return [(-d[k & (s >= a) & (s < b)]).sum() * mi.DX ** 2 / 1e6 for a, b in zip(BANDS, BANDS[1:])]


def checker(d):
    """堆積した砂の市松模様の強さ: 3 × 3 セルの窓(重み 1-2-1 の積)ごとに、厚さを 平均 + a × (±1 の市松) とみたときの a を求め、平均の
    厚さが 0.3 m 以上の窓について (a の 2 乗平均の平方根 m, 平均の厚さ m, |a| が平均の厚さの半分を超える窓の割合) を返す"""
    w = np.outer([1, 2, 1], [1, 2, 1]) / 16.0
    j, i = np.indices(d.shape)

    def win(v):
        return sum(w[m, n] * v[m:v.shape[0] - 2 + m, n:v.shape[1] - 2 + n] for m in range(3) for n in range(3))
    mean, a = win(d), win(np.where((i + j) % 2 == 0, d, -d))
    k = (win(near().astype(float)) > 0.999) & (mean > 0.3)
    return np.sqrt((a[k] ** 2).mean()), mean[k].mean(), (np.abs(a[k]) > 0.5 * mean[k]).mean()


def profile(case, d, points=(-300, -100, 100, 300, 600, 900, 1200, 1500, 1800, 2200, 2700)):
    """日 d の、溝に沿う points(堤防からの距離 m。川の側が負)での、溝を横切る 600 m の線の (平均の水位 m, 通水能 1000 m^(8/3))。
    水位は水深の重みを付けた平均"""
    s, X, _ = scour_path()
    t = np.gradient(X, axis=0)
    t /= np.hypot(*t.T)[:, None]
    n, _ = output_at(case, d)
    h, z = field(case, "H", n), field(case, "Z", n)
    out = []
    for p in points:
        k = np.abs(s - p).argmin()
        Y = X[k] + np.array([-t[k, 1], t[k, 0]]) * np.arange(-300.0, 301.0, 25.0)[:, None]
        c = cell(Y[:, 0], Y[:, 1])
        w = np.where(h[c] > 0.05, h[c], 0.0)
        out.append((((h + z)[c] * w).sum() / w.sum() if w.any() else np.nan, (w ** (5 / 3)).sum() * 25.0 / 1000.0))
    return points, out


def base(case):
    """初めの地盤高。解像堤防の堤防のセルは、堤防を除いた地盤高にする"""
    g = grid()
    return np.where(np.isin(g["code"], (3, 4)), g["ground"], start(case)) if case.startswith("terr") else start(case)


def sections():
    """1994 年 2 月の測量の断面: 番号 → (E, N, 地盤高)"""
    out = {}
    for r in mi.table("sections1994.csv"):
        out.setdefault(int(r["section"]), []).append([float(r[k]) for k in ("easting_m", "northing_m", "ground_m")])
    return {k: np.array(v) for k, v in out.items()}


def adcp():
    out = {}
    for r in mi.table("adcp_sections.csv"):
        out.setdefault(mi.day(r["date"]) + 0.5, []).append((float(r["distance_m"]), float(r["depth_m"])))
    return {k: np.array(v) for k, v in sorted(out.items())}


def across(case, n):
    """破堤した堤防の線と、その両側 100 m の線に沿う水深(10 m ごと、深い順)。戻り値: (幅, 3 本の水深)"""
    P, Q = mi.BREAK
    length = np.hypot(*(Q - P))
    u = (Q - P) / length
    s = np.arange(5.0, length, 10.0)
    v = field(case, "H", n)
    r = []
    for a in (-100.0, 0.0, 100.0):
        X = P + u * s[:, None] + np.array([-u[1], u[0]]) * a
        r.append(np.sort(v[cell(X[:, 0], X[:, 1])])[::-1])
    return s, np.array(r)


def output_at(case, d):
    """日 d に最も近い分布の出力の (番号, 日)"""
    return min(times(case), key=lambda v: abs(v[1] - d))


def tables():
    qm, qr = measured()
    cases = [c for c in mi.CASES if done(c)]
    print("break discharge (m3/s), measured and computed / measured")
    print("  %-8s %8s " % ("date", "measured") + " ".join("%14s" % c for c in cases))
    for d, q in qm:
        line = []
        for c in cases:
            t, v = model(c)[:2]
            line.append("%14.2f" % (np.interp(d, t, v) / q) if t[0] + 0.5 < d <= t[-1] + 0.02 else " " * 14)
        print("  %-8s %8.0f " % (label(d), q) + " ".join(line))
    for name, f in (("sum ratio", lambda a, b: b.sum() / a.sum()), ("mean |error|", lambda a, b: np.mean(np.abs(b / a - 1))),
                    ("to Aug 1", lambda a, b: None), ("Aug 3-11", lambda a, b: None), ("Aug 18-25", lambda a, b: None)):
        line = []
        for c in cases:
            d, v, q = ratios(c)
            k = {"to Aug 1": d < 32, "Aug 3-11": (d > 32) & (d < 45), "Aug 18-25": d > 45}.get(name, d > 0)
            line.append("%14.2f" % (v[k].sum() / q[k].sum() if name[:2] in ("to", "Au") else f(q[k], v[k])) if k.any() else " " * 14)
        print("  %-17s " % name + " ".join(line))
    print("river discharge at mile 35 (m3/s), measured and computed - measured")
    for d, q in qr:
        print("  %-8s %8.0f " % (label(d), q) + " ".join("%14.0f" % (np.interp(d, model(c)[0], model(c)[2]) - q) for c in cases))
    t8, st = grid()["stage"]
    print("water level at Commerce, computed - measured (m): mean, range over the computed days")
    for c in cases:
        t, w = model(c)[3:]
        k = (t8 > t[0] + 0.5) & (t8 < t[-1])
        e = np.interp(t8[k], t, w[0]) - st[k, 0]
        print("  %-14s %+.2f (%+.2f to %+.2f)" % (c, e.mean(), e.min(), e.max()))
    for c in cases:
        if mi.CASES[c][1] != "mov":
            continue
        print("scour of %s: day, scoured volume and volume deposited on the land within 6 km (million m3), lowest scoured ground (m)" % c)
        for n, d in times(c):
            if min(abs(d - np.array(list(adcp())[:3] + [18.5, 23.0, 56.0]))) < 0.8:
                z = field(c, "Z", n)
                e = z - base(c)
                print("  %-8s %6.2f %6.2f %7.1f" % ((label(d),) + scour(e) + (np.where(near() & (e < -1), z, np.inf).min(),)))
    print("volume scoured (million m3); area scoured deeper than 1, 5, 10 m (ha); length and mean width (m) of the channel deeper than 1 m and 5 m")
    ends = {c: survey() if c == "survey" else field(c, "Z", times(c)[-1][0]) - base(c)
            for c in ["survey"] + [c for c in cases if mi.CASES[c][1] == "mov"]}
    for c, d in ends.items():
        print("  %-14s %6.2f %5d %4d %4d %8.0f %5.0f %8.0f %5.0f" % ((c, scour(d)[0]) + tuple((near() & (d < -v)).sum() for v in (1, 5, 10))
                                                                     + channel(d, 1.0) + channel(d, 5.0)))
    print("9 August: water level (m) and conveyance (1000 m^(8/3)) at distances from the levee along the scour (m)")
    print("  %-14s " % "" + " ".join("%6d" % p for p in profile(cases[0], 39.5)[0]))
    for c in cases:
        r = profile(c, 39.5)[1]
        print("  %-14s " % c + " ".join("%6.2f" % v[0] for v in r) + "\n  %-14s " % "" + " ".join("%6.1f" % v[1] for v in r))
    print("checkerboard in the deposit: rms amplitude (m), mean thickness (m), share of the 3 x 3 windows where the amplitude exceeds half the mean")
    for c, d in ends.items():
        if c != "survey":
            print("  %-14s %.2f %.2f %.2f" % ((c,) + checker(d)))
    print("volume scoured (million m3) by the distance from the levee along the scour (m)")
    print("  %-14s " % "" + " ".join("%12s" % ("%.0f to %.0f" % v) for v in zip(BANDS, BANDS[1:])))
    for c, d in ends.items():
        print("  %-14s " % c + " ".join("%12.2f" % v for v in by_distance(d)))


# ---------------------------------------------------------------- 図
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import BoundaryNorm, ListedColormap  # noqa: E402


def find_figsave():
    """test/Scripts/figsave.py を親のディレクトリからたどって読み込む。見つからなければ(スクリプトをリポジトリの外に
    写したとき)None"""
    d = HERE
    while True:
        cand = os.path.join(d, "test", "Scripts")
        if os.path.isfile(os.path.join(cand, "figsave.py")):
            sys.path.insert(0, cand)
            import figsave
            return figsave
        up = os.path.dirname(d)
        if up == d:
            return None
        d = up


FIGSAVE = find_figsave()
EN = len(sys.argv) > 1 and sys.argv[1] == "en"
FIGS = os.path.join(HERE, "en", "figs") if EN else os.path.join(HERE, "figs")
plt.rcParams.update({"font.family": ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"], "axes.unicode_minus": False,
                     "font.size": 9, "axes.titlesize": 10, "axes.titlelocation": "left", "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 8.5, "axes.edgecolor": "#666666"})
C_MEAS, C_GRID, C_TEXT2, C_WALL, C_BREAK = "#191919", "#e4e3df", "#666666", "#4d4a45", "#d92c2d"
C_FIX, C_SCOUR, C_MOV = "#f47230", "#00b894", "#257de0"                         # 掘れない地盤、測量した洗掘、流砂で動かした地盤
LEV = [78, 82, 86, 90, 93, 95, 96, 97, 98, 99, 100, 101, 102, 104]              # 地盤高の色の区切り (m)
CMAP = ListedColormap(["#0b3b78", "#1f5fa8", "#4a8ccb", "#86b9e4", "#bcdaf2", "#e9f3f0", "#f6f1dd", "#efe3bd", "#e4d09a", "#d6ba78",
                       "#c3a05b", "#a98345", "#8a6732"])
CMAP.set_bad("#ffffff")
NORM = BoundaryNorm(LEV, CMAP.N)


def L(ja, en):
    return en if EN else ja


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=120, bbox_inches="tight")
    else:                        # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=120, bbox_inches="tight")
    plt.close(fig)
    print("written: %s" % os.path.relpath(path, HERE))


def grid_lines(ax):
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)


def text(ax, x, y, s, **kw):
    kw.setdefault("fontsize", 8.5)
    kw.setdefault("bbox", dict(fc="white", ec="none", pad=0.8, alpha=0.85))
    return ax.text(x, y, s, **kw)


def arrow(ax, p0, p1, color="#1757ac", lw=1.8):
    ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, shrinkA=0, shrinkB=0, mutation_scale=12))


def ground_map(ax, z, extent):
    """地盤高の地図(km)。extent = (E の範囲, N の範囲)"""
    g = grid()
    e = (mi.E0 + mi.DX * np.arange(g["nx"] + 1)) / 1e3
    n = (mi.N0 - mi.DX * np.arange(g["ny"] + 1)) / 1e3
    im = ax.pcolormesh(e, n, np.ma.masked_where(g["code"] == 0, z), cmap=CMAP, norm=NORM)
    lines = {}
    for r in mi.table("levees.csv"):
        lines.setdefault(r["line"], []).append((float(r["easting_m"]) / 1e3, float(r["northing_m"]) / 1e3))
    for k in ("main", "powers"):
        ax.plot(*np.array(lines[k]).T, color=C_WALL, lw=1.3)
    ax.plot(*np.array(lines["break"]).T, color=C_BREAK, lw=3.4, solid_capstyle="butt")
    ax.set_xlim(*extent[0])
    ax.set_ylim(*extent[1])
    ax.set_aspect("equal")
    ax.set_xlabel(L("東の座標 (km)", "easting (km)"))
    return im


def scour_path(extend=700.0):
    """川から破堤口を通り、測量した 8 断面の最も深い点をたどる線。10 m ごとの (破堤口からの距離、座標) と、断面の位置"""
    P, Q = mi.BREAK
    u = (Q - P) / np.hypot(*(Q - P))
    deep = np.array([v[v[:, 2].argmin(), :2] for _, v in sorted(sections().items())])
    X = np.vstack([BREAK_MID + 900.0 * np.array([u[1], -u[0]]), BREAK_MID, deep])      # 川の側は堤防の線に直角
    v = X[-1] - X[-2]
    X = np.vstack([X, X[-1] + extend * v / np.hypot(*v)])
    s = np.r_[0.0, np.cumsum(np.hypot(*np.diff(X, axis=0).T))] - 900.0
    t = np.arange(s[0], s[-1], 10.0)
    return t, np.c_[np.interp(t, s, X[:, 0]), np.interp(t, s, X[:, 1])], s[2:-1]


def setup():
    g = grid()
    fig = plt.figure(figsize=(11.0, 8.6))
    gs = fig.add_gridspec(2, 2, height_ratios=(1.55, 1.0), width_ratios=(1.5, 1.0), hspace=0.26, wspace=0.16)
    a, b, c = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, :])
    # (a) 計算の範囲
    im = ground_map(a, g["ground"], ((281.5, 306.0), (4097.0, 4116.8)))
    a.set_ylabel(L("北の座標 (km)", "northing (km)"))
    for s, e, n, dx, dy, ha in (("Commerce", 283.056, 4115.709, 0.35, 0.1, "left"), ("Price Landing", 290.356, 4100.363, -0.3, -0.9, "right"),
                                ("Thompson Landing", 298.795, 4100.559, 0.2, -1.1, "center")):
        a.plot([e], [n], marker="o", ms=6, color="#191919", mec="white", mew=0.8)
        text(a, e + dx, n + dy, s, ha=ha)
    text(a, 289.4, 4109.5, L("破堤口", "levee breach"), color="#b02c2d")
    text(a, 291.6, 4106.1, L("堤内地(Dogtooth Bend)", "protected land\n(Dogtooth Bend)"))
    text(a, 284.0, 4107.7, L("Powers 島", "Powers\nIsland"), ha="center")
    text(a, 282.2, 4113.0, L("ミシシッピ川", "Mississippi\nRiver"), ha="left", color="#1757ac")
    arrow(a, (283.9, 4115.9), (284.9, 4114.6))
    arrow(a, (289.2, 4108.6), (292.2, 4107.5), color="#b02c2d")
    arrow(a, (297.0, 4104.4), (298.6, 4101.9), color="#b02c2d")
    a.set_title(L("(a) 計算の範囲と破堤前の地盤高", "(a) Computed area and the ground before the breach"))
    # (b) 破堤口のまわり
    zs = g["ground"].copy()
    cells = np.zeros(zs.shape, bool)
    for r in mi.table("scour1994.csv"):
        j, i = int(r["j"]) - 1, int(r["i"]) - 1
        cells[j, i] = zs[j, i] - float(r["ground_m"]) > 1.0
    ground_map(b, zs, ((287.2, 291.4), (4106.1, 4110.4)))
    for j, i in zip(*np.where(cells)):                                       # 洗掘の範囲の輪郭
        e, n = (g["E"][j, i] - 50) / 1e3, (g["N"][j, i] - 50) / 1e3
        for dj, di, xs, ys in ((0, -1, (e, e), (n, n + .1)), (0, 1, (e + .1, e + .1), (n, n + .1)), (1, 0, (e, e + .1), (n, n)), (-1, 0, (e, e + .1), (n + .1, n + .1))):
            if not cells[j + dj, i + di]:
                b.plot(xs, ys, color="#6a2fa0", lw=1.3)
    s, X, _ = scour_path()
    b.plot(X[:, 0] / 1e3, X[:, 1] / 1e3, color="#191919", lw=0.9, ls=(0, (4, 2)))
    b.text(X[0, 0] / 1e3 - 0.05, X[0, 1] / 1e3, "A", ha="right", va="center", fontsize=10)
    b.text(X[-1, 0] / 1e3 + 0.05, X[-1, 1] / 1e3, "A'", ha="left", va="center", fontsize=10)
    text(b, 288.95, 4107.45, L("洗掘されていた範囲\n(1994 年の測量)", "scoured area\n(1994 survey)"), color="#5a2490", ha="center", va="top")
    b.set_title(L("(b) 破堤口のまわり(格子 100 m)", "(b) Around the breach (100 m cells)"))
    cb = fig.colorbar(im, ax=[a, b], fraction=0.022, pad=0.015, ticks=LEV)
    cb.set_label(L("地盤高 (m、NAVD88)", "ground level (m, NAVD88)"))
    # (c) A-A' の断面
    j, i = cell(X[:, 0], X[:, 1])
    zc = g["ground"].copy()
    for r in mi.table("scour1994.csv"):
        zc[int(r["j"]) - 1, int(r["i"]) - 1] = float(r["ground_m"])
    d31 = 30.5
    river = mi.level(g, d31, np.interp(4108900, (4100363, 4115709), (28.2, 39.5)))
    c.fill_between(s, 76, g["ground"][j, i], color="#e4d09a", lw=0)
    k = s <= 0
    c.fill_between(s[k], g["ground"][j, i][k], river, color="#cfe3fa", lw=0)
    c.plot(s, g["ground"][j, i], color="#6b5327", lw=1.6, label=L("破堤前の地盤", "ground before the breach"))
    c.plot(s, np.where(np.abs(zc[j, i] - g["ground"][j, i]) > 0.01, zc[j, i], np.nan), color="#6a2fa0", lw=1.6, ls=(0, (4, 2)),
           label=L("1994 年 2 月の測量", "survey of February 1994"))
    c.plot(s[k], np.full(k.sum(), river), color="#257de0", lw=1.4)
    c.plot([0, 0], [g["ground"][j, i][np.argmin(np.abs(s))], mi.CREST], color=C_WALL, lw=3.2, solid_capstyle="butt")
    c.set_xlim(s[0], s[-1])
    c.set_ylim(76, 106.5)
    text(c, -560, river + 0.4, L("川の水位(7 月 31 日)", "river level on 31 July"), color="#1757ac", va="bottom", bbox=None)
    text(c, 25, mi.CREST + 0.2, L("堤防の天端 104.2 m(仮想壁面)", "levee crest 104.2 m (virtual wall)"), va="bottom", bbox=None)
    text(c, -430, 92.5, L("川", "river"), ha="center", bbox=None, color="#1757ac", fontsize=10)
    text(c, 2300, 100.6, L("堤内地", "protected land"), ha="center", bbox=None, fontsize=10)
    c.set_xlabel(L("洗掘の溝に沿う、堤防からの距離 (m)。正が堤内地の側", "distance from the levee along the scour (m), positive on the land side"))
    c.set_ylabel(L("標高 (m)", "level (m)"))
    c.set_title(L("(c) 破堤口と洗掘の溝を通る断面 A–A'(縦を拡大)", "(c) Section A-A' through the breach and the scour (vertical scale enlarged)"))
    c.legend(loc="lower right")
    grid_lines(c)
    savefig(fig, "setup.webp")


def dates(ax, d0, d1, step=7):
    k = np.arange(np.ceil(d0 / step) * step, d1 + 0.01, step)
    ax.set_xlim(d0, d1)
    ax.set_xticks(k)
    ax.set_xticklabels([(datetime(1993, 7, 1) + timedelta(days=float(v))).strftime("%-m/%-d" if not EN else "%b %-d") for v in k])


NAME = {"fix": ("掘れない地盤", "fixed ground"), "scour": ("測量した洗掘を与えた地盤(固定)", "surveyed scour imposed (fixed)"),
        "mov": ("流砂で動く地盤", "ground moved by sediment transport")}
COLOR = {"fix": C_FIX, "scour": C_SCOUR, "mov": C_MOV}


def discharge():
    g = grid()
    qm = measured()[0]
    d0, d1 = 14.0, 57.0
    fig, (a, b, c) = plt.subplots(3, 1, figsize=(9.6, 8.4), sharex=True, gridspec_kw=dict(height_ratios=(1, 1, 2.3), hspace=0.24))
    a.plot(g["q"][:, 0], g["q"][:, 1] / 1e3, color=C_TEXT2, lw=1.8)
    a.set_ylim(15, 30)
    a.set_ylabel(L("流量 (千 m³/s)", "discharge\n(1000 m³/s)"))
    a.set_title(L("(a) 川の流量(Thebes。入力)", "(a) River discharge at Thebes (input)"))
    w = g["width"]
    b.plot(w[:, 0], w[:, 1], color=C_TEXT2, lw=1.8)
    m = np.array([not r["note"].startswith("assumed") for r in mi.table("break1993.csv") if r["width_m"]])
    b.plot(w[m, 0], w[m, 1], ls="none", marker="o", ms=6, color=C_MEAS, label=L("計測", "measured"))
    b.plot(w[~m, 0], w[~m, 1], ls="none", marker="o", ms=6, mfc="white", mec=C_MEAS, label=L("仮定", "assumed"))
    b.set_ylim(0, 720)
    b.set_ylabel(L("幅 (m)", "width (m)"))
    b.set_title(L("(b) 破堤口の幅(入力)", "(b) Width of the breach (input)"))
    b.legend(loc="lower right")
    for k in ("fix", "scour", "mov"):
        if done("wall_" + k):
            t, q = model("wall_" + k)[:2]
            s = t > mi.PERIOD[k][0] + (0.5 if k == "mov" else 1.5)
            c.plot(t[s], q[s], color=COLOR[k], lw=2.0, label=L("計算: ", "computed: ") + L(*NAME[k]))
    c.plot(qm[:, 0], qm[:, 1], ls="none", marker="o", ms=7, color=C_MEAS, mec="white", mew=0.8, label=L("計測(USGS、ADCP)", "measured (USGS, ADCP)"), zorder=5)
    c.set_ylim(0, 9500)
    c.set_ylabel(L("破堤口の流量 (m³/s)", "discharge through the breach (m³/s)"))
    c.set_title(L("(c) 破堤口の流量(仮想壁面、既定の f_br_flow = 1)", "(c) Discharge through the breach (virtual wall, default f_br_flow = 1)"))
    c.legend(loc="upper left", ncol=1)
    for ax in (a, b, c):
        grid_lines(ax)
        dates(ax, d0, d1)
    c.set_xlabel(L("1993 年の月/日", "date (1993)"))
    savefig(fig, "discharge.svg")


def cases():
    qm = measured()[0]
    kinds = (("wall_", "", "-", 2.0, L("仮想壁面(f_br_flow = 1)", "virtual wall (f_br_flow = 1)")),
             ("terr_", "", (0, (5, 2)), 1.6, L("解像堤防", "resolved levee")),
             ("wall_", "_f0", (0, (1.2, 1.4)), 2.0, L("仮想壁面(f_br_flow = 0)", "virtual wall (f_br_flow = 0)")))
    fig, axs = plt.subplots(1, 3, figsize=(11.0, 4.5), sharey=True, gridspec_kw=dict(wspace=0.07, bottom=0.21))
    for ax, k, n in zip(axs, ("fix", "scour", "mov"), "abc"):
        for pre, suf, ls, lw, lab in kinds:
            if done(pre + k + suf):
                t, q = model(pre + k + suf)[:2]
                s = t > 24.5
                ax.plot(t[s], q[s], color=COLOR[k], ls=ls, lw=lw)
        ax.plot(qm[:, 0], qm[:, 1], ls="none", marker="o", ms=5.5, color=C_MEAS, mec="white", mew=0.7, zorder=5)
        ax.set_title("(%s) %s" % (n, L(*NAME[k])))
        ax.set_ylim(0, 9500)
        grid_lines(ax)
        dates(ax, 24.0, 57.0)
        ax.set_xlabel(L("1993 年の月/日", "date (1993)"))
    axs[0].set_ylabel(L("破堤口の流量 (m³/s)", "discharge through the breach (m³/s)"))
    marks = [plt.Line2D([], [], color="#444444", ls=ls, lw=lw, label=lab) for _, _, ls, lw, lab in kinds]        # 色は地盤、線の形は堤防の表し方
    marks.append(plt.Line2D([], [], ls="none", marker="o", ms=5.5, color=C_MEAS, mec="white", mew=0.7, label=L("計測", "measured")))
    fig.legend(handles=marks, loc="lower center", ncol=4, handlelength=3.2, columnspacing=2.5)
    savefig(fig, "cases.svg")


DLEV = [-30, -20, -15, -10, -5, -2, -0.5, 0.5, 1, 2, 3, 5]
DMAP = ListedColormap(["#0b2f66", "#174e96", "#2f72c4", "#5f9ae0", "#9cc3f0", "#d3e4f8", "#f2f1ee", "#f6dcb4", "#eab872", "#d08f3c", "#9c6320"])
DNORM = BoundaryNorm(DLEV, DMAP.N)


def bed(case="wall_mov"):
    g = grid()
    fields = [(L("(a) 1994 年 2 月の測量(洗掘だけ)", "(a) Survey of February 1994 (scour only)"), survey())]
    for c, d, ja, en in ((case, 30.5, "(b) 計算、7 月 31 日", "(b) Computed, 31 July"),
                         (case, 56.0, "(c) 計算、8 月 26 日", "(c) Computed, 26 August"),
                         ("wall_mov_es2", 56.0, "(d) 既定の運び方と板倉・岸の式、8 月 26 日", "(d) Default transport, Itakura-Kishi, 26 August")):
        if done(c):
            n, _ = output_at(c, d)
            fields.append((L(ja, en), field(c, "Z", n) - base(c)))
    e = (mi.E0 + mi.DX * np.arange(g["nx"] + 1)) / 1e3
    n = (mi.N0 - mi.DX * np.arange(g["ny"] + 1)) / 1e3
    lines = {}
    for r in mi.table("levees.csv"):
        lines.setdefault(r["line"], []).append((float(r["easting_m"]) / 1e3, float(r["northing_m"]) / 1e3))
    fig, axs = plt.subplots(2, 2, figsize=(9.4, 9.2), sharex=True, sharey=True, gridspec_kw=dict(wspace=0.05, hspace=0.16))
    for ax in axs.flat[len(fields):]:
        ax.set_visible(False)
    for ax, (title, d) in zip(axs.flat, fields):
        im = ax.pcolormesh(e, n, np.ma.masked_where(g["code"] == 0, d), cmap=DMAP, norm=DNORM)
        ax.plot(*np.array(lines["main"]).T, color=C_WALL, lw=1.3)
        ax.plot(*np.array(lines["break"]).T, color=C_BREAK, lw=2.6, solid_capstyle="butt")
        ax.set_xlim(287.2, 292.2)
        ax.set_ylim(4106.0, 4111.0)
        ax.set_aspect("equal")
        ax.set_title(title)
    for ax in axs[1]:
        ax.set_xlabel(L("東の座標 (km)", "easting (km)"))
    for ax in axs[:, 0]:
        ax.set_ylabel(L("北の座標 (km)", "northing (km)"))
    cb = fig.colorbar(im, ax=axs, fraction=0.03, pad=0.015, ticks=DLEV)
    cb.set_label(L("地盤高の変化 (m)。負が洗掘", "change of the ground level (m), negative = scour"))
    savefig(fig, "bed.webp")


def sections_figure(case="wall_mov"):
    fig = plt.figure(figsize=(10.4, 7.4))
    gs = fig.add_gridspec(2, 3, height_ratios=(1.0, 1.15), hspace=0.36, wspace=0.08)
    first = None
    for k, (d, a) in enumerate(list(adcp().items())[:3]):
        ax = fig.add_subplot(gs[0, k], sharey=first)
        first = first or ax
        n, _ = output_at(case, d)
        s, h = across(case, n)
        ax.fill_between(s, h.min(0), h.max(0), color=C_MOV, alpha=0.18, lw=0)
        ax.plot(s, h[1], color=C_MOV, lw=2.0, label=L("計算", "computed"))
        m = np.sort(a[:, 1])[::-1]
        ax.step(np.arange(len(m) + 1) * 25.0, np.r_[m, m[-1]], where="post", color=C_MEAS, lw=1.8, label=L("計測(ADCP)", "measured (ADCP)"))
        ax.set_xlim(0, 720)
        ax.set_ylim(36, 0)
        ax.set_title("(%s) %s" % ("abc"[k], label(d) if EN else "%d 月 %d 日" % ((datetime(1993, 7, 1) + timedelta(days=d)).month, (datetime(1993, 7, 1) + timedelta(days=d)).day)))
        ax.set_xlabel(L("深い順に並べた幅 (m)", "width, in order of depth (m)"))
        if k:
            plt.setp(ax.get_yticklabels(), visible=False)
        else:
            ax.set_ylabel(L("水深 (m)", "water depth (m)"))
        ax.legend(loc="lower right")
        grid_lines(ax)
    ax = fig.add_subplot(gs[1, :])
    s, X, pos = scour_path()
    j, i = cell(X[:, 0], X[:, 1])
    ax.plot(s, grid()["ground"][j, i], color="#8a6a3a", lw=1.4, label=L("破堤前の地盤", "ground before the breach"))
    low = np.array([v[:, 2].min() for _, v in sorted(sections().items())])
    ax.plot(pos, low, ls="none", marker="o", ms=7, color=C_MEAS, mec="white", mew=0.8, label=L("測量した断面の最も低い所(1994 年 2 月)", "lowest point of the surveyed sections (February 1994)"), zorder=5)
    P, Q = mi.BREAK
    for d, ls in ((30.5, (0, (4, 2))), (56.0, "-")):
        n, t = output_at(case, d)
        z = field(case, "Z", n)
        r = lowest_along(z, s, X)
        ax.plot(s, r, color=C_MOV, lw=2.0 if ls == "-" else 1.5, ls=ls, label=L("計算の最も低い所(%s)", "lowest computed ground (%s)") % (label(d) if EN else "%d 月 %d 日" % ((datetime(1993, 7, 1) + timedelta(days=d)).month, (datetime(1993, 7, 1) + timedelta(days=d)).day)))
    ax.set_xlim(s[0], s[-1])
    ax.set_xlabel(L("洗掘の溝に沿う、堤防からの距離 (m)", "distance from the levee along the scour (m)"))
    ax.set_ylabel(L("標高 (m)", "level (m)"))
    ax.set_title(L("(d) 洗掘の溝に沿う、最も低い地盤", "(d) Lowest ground along the scour"))
    ax.legend(loc="lower right")
    grid_lines(ax)
    savefig(fig, "sections.svg")


def lowest_along(z, s, X, half=350.0, along=75.0):
    """線に直角に、両側 half(川の側は 150 m)の幅で最も低い地盤高。堤防から 250 m より川の側では、線の上の値。角だけで
    つながる 1 セル幅の溝を見落とさないように、陸の側は、線に沿って前後 along の中の最も低い値にする"""
    g = grid()
    t = np.gradient(X, axis=0)
    t /= np.hypot(*t.T)[:, None]
    land = np.isin(g["code"], (3, 4))
    bank = np.isin(g["code"], (1, 2))
    out = np.empty(len(s))
    for k in range(len(s)):
        if s[k] < -250:
            out[k] = z[cell(X[k, 0], X[k, 1])]
            continue
        w = half if s[k] >= 0 else 150.0
        a = np.arange(-w, w + 1, 25.0)
        Y = X[k] + np.array([-t[k, 1], t[k, 0]]) * a[:, None]
        c = cell(Y[:, 0], Y[:, 1])
        out[k] = np.where(land[c] if s[k] >= 0 else bank[c], z[c], 999.0).min()
    return np.array([out[k] if s[k] < 0 else out[(s >= 0) & (np.abs(s - s[k]) <= along)].min() for k in range(len(s))])


if __name__ == "__main__":
    tables()
    setup()
    discharge()
    cases()
    if done("wall_mov"):
        bed()
        sections_figure()
