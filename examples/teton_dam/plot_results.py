#!/usr/bin/env python3
"""teton_dam の図と数表(事前に make run・make sens でケースを計算しておく)。記録は data_usgs/、ほかの計算は data_hec/。

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.webp     地形・浸水図の範囲・計算範囲・町と観測所・測線(入力だけ。計算結果を使わない)
  outflow.svg    ダムから出る流量(与えた 3 通りの曲線)と、貯水池の記録・峡谷の最大流量の記録
  depth.webp     時刻ごとの水深(基本のケース)
  arrival.svg    洪水の先端の到達時刻(記録、1 次元の計算、この計算)
  extent.webp    浸水範囲の比較(浸水図と、計算した最大水深が 0.1 m を超えた範囲)。盛土の天端を残した地形と、平均の標高だけの地形
  marks.svg      最高水位の痕跡との差
  shelley.svg    下流の流量の時間変化(シェリーの観測所の記録と計算)

量の定義(数表と README):
  到達時刻    陸の地点は水深が 0.1 m を超えた時刻、河道の地点は水位が洪水の前より 0.3 m 上がった時刻。町は 5 点(中心と、東西南北へ
              800 m)、テトンは道路に沿う 3 点の、最も早い時刻
  最高水位    痕跡から 250 m(200 m 格子は 1 セル分)以内の、水が来たセルの、近い方から 3 つの平均。水が来たセルがなければ「乾いた」と数える
  浸水範囲    河道のセルを除き、浸水図の範囲が半分以上を占めるセルと、最大水深が 0.1 m を超えたセルを比べる
              的中率 = 両方 / 浸水図、CSI = 両方 / (両方 + 計算だけ + 浸水図だけ)
終わった計算の結果だけを扱う(result_<ケース>_flood/H9999.bil がないケースは、表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import csv
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, LightSource, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_init as mi  # noqa: E402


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
plt.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 8.5
C_BASE, C_SECOND, C_THIRD = "#257de0", "#f47230", "#00b894"
C_MEAS, C_NOTE, C_GRID, C_BAND = "#191919", "#555555", "#dddddd", "#c9c1b3"
C_HIT, C_EXTRA, C_MISS = "#5fa0ea", "#e8641c", "#7650b8"        # 両方・計算だけ・浸水図だけ
FT, DATUM = 0.3048, 1.08                                        # フィート、NGVD29 → NAVD88 (m)
WET, RISE = 0.1, 0.3

PLACE_JA = {"Teton Dam": "ティートンダム", "Teton Canyon": "峡谷", "Canyon mouth": "峡谷の出口", "Teton": "テトン", "Sugar City": "シュガーシティ", "Rexburg": "レックスバーグ",
            "Henrys Fork gauge": "ヘンリーズフォークの観測所", "Menan bridge": "メナン橋", "Roberts": "ロバーツ", "Idaho Falls": "アイダホフォールズ",
            "Shelley gauge": "シェリーの観測所", "Menan Buttes": "メナンビュート", "Snake River above Idaho Falls": "アイダホフォールズの上流"}
# 区間: 名前(日英)と、セルの位置での判定
REACHES = ((("ダム〜メナンビュート", "Dam to Menan Buttes"), lambda x, y: x > 424000),
           (("メナンビュート〜郡境", "Menan Buttes to county line"), lambda x, y: (x <= 424000) & (y > 4829500)),
           (("郡境〜シェリー", "County line to Shelley"), lambda x, y: y <= 4829500))
# 最大流量の記録が代表する、痕跡の区間: 測線、最大流量 (m3/s)、y の範囲 (m)。アイダホフォールズの約 75,000 ft3/s は、報告書の本文の見積もり
SAME_Q = (("Snake River above Idaho Falls", 90500 * mi.FT3, 4821500, 4829500), ("Idaho Falls", 75000 * mi.FT3, 4810500, 4821500), ("Shelley gauge", 67300 * mi.FT3, 4800000, 4810500))
CASE_NAME = {"base": ("基本(100 m 格子)", "base (100 m grid)"), "g200": ("200 m 格子", "200 m grid"), "mean": ("平均の標高だけ", "cell means only"),
             "n075": ("粗度 0.75 倍", "roughness x 0.75"), "n125": ("粗度 1.25 倍", "roughness x 1.25"),
             "qstep": ("貯水池の記録のまま", "reservoir record as is"), "qpeak": ("峡谷の最大流量", "peak in the canyon"),
             "infil": ("土へのしみ込みあり(200 m 格子)", "with infiltration (200 m grid)"),
             "hold": ("陸に 0.3 m の水が残る(200 m 格子)", "0.3 m of water kept on land (200 m grid)"), "front": ("前縁の流速の設定 1", "front velocity option 1")}


def L(ja, en):
    return en if EN else ja


def place(name):
    return name if EN else PLACE_JA[name]


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: PNG で描く
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)


def clock(h):
    """6 月 5 日 0 時からの時間 → 「日 時:分」"""
    m = int(round(h * 60))
    return "%d Jun %02d:%02d" % (5 + m // 1440, m % 1440 // 60, m % 60)


# ---------------------------------------------------------------- 計算の結果
def rdir(case, stage):
    return os.path.join(HERE, "result_%s_%s" % (case, stage))


def done(case, stage="after"):
    return os.path.isfile(os.path.join(rdir(case, stage), "H9999.bil"))


class Grid:
    """格子: 地形(計算に使ったもの)、河道、計算範囲、浸水図の範囲(割合)"""
    def __init__(self, dx, terrain):
        self.dx, k = dx, dx // 100
        d = os.path.join(HERE, "input_%dm%s" % (dx, "" if terrain == "crest" else "_mean"))
        self.z, self.mask = np.loadtxt(os.path.join(d, "z.txt")), np.loadtxt(os.path.join(d, "mask.txt")) > 0
        self.river = np.loadtxt(os.path.join(d, "rw.txt")) > 0
        self.ny, self.nx = self.z.shape
        self.x, self.y = np.meshgrid(mi.X0 + (np.arange(self.nx) + 0.5) * dx, mi.Y1 - (np.arange(self.ny) + 0.5) * dx)
        e = np.loadtxt(os.path.join(HERE, "data_usgs", "extent_100m.txt.gz")) / 100
        self.flood = e.reshape(self.ny, k, self.nx, k).mean(axis=(1, 3))
        self.crest = mi.grid("crest", dx) > 0


GRIDS = {}


def grid(case):
    key = mi.CASES[case][:2]
    if key not in GRIDS:
        GRIDS[key] = Grid(*key)
    return GRIDS[key]


def field(case, stage, name):
    g = grid(case)
    return np.fromfile(os.path.join(rdir(case, stage), name + ".bil"), "<f4").reshape(g.ny, g.nx).astype(float)


def hmax(case):
    return np.max([field(case, s, "H9999") for s in ("flood", "after") if done(case, s)], axis=0)


def series(case, kind, n):
    """flood と after をつないだ時系列。0 列目は 6 月 5 日 0 時からの時間に直す"""
    out = []
    for s in ("flood", "after"):
        f = os.path.join(rdir(case, s), kind + "s" if kind == "probe" else "fluxes", "%s%04d.csv" % (kind, n))
        if os.path.isfile(f):
            a = np.array([[float(v) for v in ln.split(",")] for ln in open(f) if ln.strip() and ln.lstrip()[0] in "0123456789-."])
            if len(a):
                out.append(a if not out else a[a[:, 0] > out[-1][-1, 0] + 1e-6])
    a = np.vstack(out)
    a[:, 0] += mi.T0
    return a


def arrivals(case):
    """{地点: 到達時刻(6 月 5 日 0 時からの時間。来なければ nan)}"""
    out, n = {}, 0
    for name, kind, points in mi.PLACES:
        t = []
        for _ in points:
            n += 1
            a = series(case, "probe", n)
            h = a[:, 3] - (a[0, 3] + RISE if kind == "river" else WET)
            k = np.where((h > 0) & (a[:, 0] > mi.T_BREACH))[0]
            t.append(a[k[0], 0] if len(k) else np.nan)
        out[name] = np.nanmin(t) if np.isfinite(t).any() else np.nan
    return out


# ---------------------------------------------------------------- 記録
# 到達時刻: 地点、ダムからの距離、地質調査所の表の時刻、推定か、開拓局の表の時刻(ないものは nan)
OBS_ARRIVAL = [(r["place"], float(r["mile"]), float(r["hour"] or "nan"), r["estimated"] == "1", float(r["hour_usbr"] or "nan")) for r in mi.table("data_usgs", "arrival.csv")]
MILE = {r[0]: r[1] for r in OBS_ARRIVAL}
OBS_PEAK = {r["place"]: (float(r["q_ft3s"]) * mi.FT3, float(r["from_h"]), float(r["to_h"])) for r in mi.table("data_usgs", "peak.csv")}
SHELLEY = np.array([(float(r["hour"]), float(r["q_ft3s"]) * mi.FT3) for r in mi.table("data_usgs", "shelley.csv")])
MARKS = np.array([(float(r["x_m"]), float(r["y_m"]), float(r["level_ft"]) * FT + DATUM) for r in mi.table("data_usgs", "marks.csv") if r["use"] == "1"])


def hour(s):
    return int(s[:2]) + int(s[3:]) / 60


HEC = {r["place"]: [hour(r["n00%d" % k]) for k in range(3, 8)] for r in mi.table("data_hec", "arrival.csv")}


def flood_path():
    """洪水の道筋の折れ線 [(x, y, ダムからの距離 (mile))]。地点(報告書の表 1 に距離がある)を結び、シェリーより下流は川の中心線をたどる"""
    p = [(456617, 4861930, 0.0)] + [(*pts[0], MILE[n]) for n, _, pts in mi.PLACES]
    river = [(float(r["x_m"]), float(r["y_m"]), float(r["km"])) for r in mi.table("terrain", "rivers.csv") if r["river"] == "Snake River"]
    x, y, m = p[-1]
    km = min(river, key=lambda r: np.hypot(r[0] - x, r[1] - y))[2]
    return p + [(a, b, m + (k - km) / 1.609344) for a, b, k in river if k > km][4::5]


PATH = flood_path()


def path_mile(x, y):
    """ダムから、洪水の道筋に沿う距離 (mile)。道筋の折れ線の、いちばん近い点の距離"""
    best = (1e18, 0.0)
    for a, b in zip(PATH[:-1], PATH[1:]):
        d = np.array(b[:2], float) - a[:2]
        t = min(max(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d @ d), 0.0), 1.0)
        r = np.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1])
        best = min(best, (r, a[2] + t * (b[2] - a[2])))
    return best[1]


def mark_levels(case, hm=None):
    """痕跡の位置での、計算の最高水位(水が来たセルがなければ nan)"""
    g, hm = grid(case), hmax(case) if hm is None else hm
    lev, wet, out, r = g.z + hm, hm > WET, [], max(250.0, 0.75 * g.dx)
    for x, y, _ in MARKS:
        i, j, n = int((x - mi.X0) // g.dx), int((mi.Y1 - y) // g.dx), int(r // g.dx) + 1
        s = (slice(max(j - n, 0), j + n + 1), slice(max(i - n, 0), i + n + 1))
        d = np.where(wet[s], np.hypot(g.x[s] - x, g.y[s] - y), 1e9).ravel()
        k = [q for q in np.argsort(d)[:3] if d[q] <= r]
        out.append(lev[s].ravel()[k].mean() if k else np.nan)
    return np.array(out)


def section(case, n=2):
    """測線 n(既定はテトン)の流量が最大のときの (流れの幅 m, 断面積 m2, 断面の平均流速 m/s)。水深は 30 分ごとの分布から補間"""
    g, a = grid(case), series(case, "flux", n)
    t, q = a[a[:, 2].argmax(), [0, 2]]
    s = (t - mi.T0) / 0.5
    k, w = int(s), s % 1
    h = field(case, "flood", "H%04d" % k) * (1 - w) + field(case, "flood", "H%04d" % (k + 1)) * w
    (xa, ya), (xb, yb) = mi.LINES[n - 1][1:]
    u = (np.arange(1000) + 0.5) / 1000
    d = h[((mi.Y1 - ya - (yb - ya) * u) // g.dx).astype(int), ((xa + (xb - xa) * u - mi.X0) // g.dx).astype(int)]
    ds = np.hypot(xb - xa, yb - ya) / 1000
    return (d > WET).sum() * ds, (d * (d > WET)).sum() * ds, q / ((d * (d > WET)).sum() * ds)


def same_discharge(case, n, q):
    """測線 n の流量が q になった、増えるときと減るときの 2 つの時刻と、そのときの痕跡の位置の水位(1 時間ごとの分布から補間)の平均"""
    a, t0 = series(case, "flux", n), mi.STAGES["after"][1] + mi.T0
    m, k = a[:, 2].argmax(), len([f for f in os.listdir(rdir(case, "after")) if f.startswith("H0")])
    if a[m, 2] < q or a[-1, 2] > q:
        return None
    lev, times = [], (a[np.where(a[:m + 1, 2] < q)[0][-1] + 1, 0], a[m + np.where(a[m:, 2] < q)[0][0], 0])
    for t in times:
        s = min(max(t - t0, 0.0), k - 1.001)
        two = [mark_levels(case, field(case, "after", "H%04d" % (int(s) + b))) for b in (0, 1)]
        lev.append(two[0] + (two[1] - two[0]) * (s % 1))
    return times, (lev[0] + lev[1]) / 2


def extent(case, sel=None, hm=None):
    """浸水範囲: (浸水図の面積, 計算の面積, 両方, 計算だけ, 浸水図だけ) km2"""
    g, hm = grid(case), hmax(case) if hm is None else hm
    ok = g.mask & ~g.river & (sel(g.x, g.y) if sel else True)
    o, c, a = ok & (g.flood >= 0.5), ok & (hm > WET), g.dx ** 2 / 1e6
    return np.array([o.sum(), c.sum(), (o & c).sum(), (c & ~o).sum(), (o & ~c).sum()]) * a


def flooded_by(case, hours):
    """その時刻(6 月 5 日 0 時からの時間)までに一度でも浸水した陸の面積 (km2)。分布の出力(30 分か 1 時間ごと)から数える"""
    g, out, wet = grid(case), {}, False
    for s, every in (("flood", 0.5), ("after", 1.0)):
        t0, k = mi.STAGES[s][1] + mi.T0, 0
        while os.path.isfile(os.path.join(rdir(case, s), "H%04d.bil" % k)) and t0 + k * every <= max(hours) + 1e-6:
            wet = wet | (field(case, s, "H%04d" % k) > WET)
            out[t0 + k * every], k = (wet & g.mask & ~g.river).sum() * g.dx ** 2 / 1e6, k + 1
    return [out.get(h, np.nan) for h in hours]


def through_shelley(case, t):
    """シェリーの観測所を 6 月 5 日 12:15(記録の始まり)から時刻 t までに通った水の量 (百万 m3)。case = None は記録"""
    a = SHELLEY if case is None else series(case, "flux", len(mi.LINES))[:, [0, 2]]
    k = np.linspace(SHELLEY[0, 0], t, 4000)
    return np.trapezoid(np.interp(k, *a.T), k) * 3600 / 1e6 if a[-1, 0] >= t - 0.1 else np.nan


def released(kind):
    """ダムから出た水の量 (百万 m3)。川の流量を除く"""
    q = mi.outflow(kind)
    return sum((b[0] - a[0]) * 60 * (a[1] + b[1] - 2 * mi.Q_TETON) / 2 for a, b in zip(q[:-1], q[1:])) / 1e6


# ---------------------------------------------------------------- 数表
def outflow_table():
    """与えた 3 通りの流量の曲線の、最大値と、出た水の量(川の流量を除く)。貯水池の記録と比べる"""
    print("Outflow from the dam without the river flow: peak, its time, and volume until 13:00, until 14:00 and in total (million m3)")
    h = np.linspace(mi.T_BREACH, 48.0, 40001)
    for k in ("hec", "step", "peak"):
        q = np.array(mi.outflow(k))
        f = np.interp((h - mi.T0) * 60, q[:, 0], q[:, 1]) - mi.Q_TETON
        v = np.append(0, np.cumsum((f[1:] + f[:-1]) / 2) * (h[1] - h[0]) * 3600 / 1e6)
        print("%-10s %6.0f m3/s at %s, %4.0f, %4.0f, %4.0f" % (k, f.max(), clock(h[f.argmax()]), *(np.interp(t, h, v) for t in (13.0, 14.0, 48.0))))
    r = [(float(r["hour"]), float(r["volume_acreft"]) * mi.ACREFT / 1e6) for r in mi.table("data_usgs", "reservoir.csv")]
    print("%-10s %26s, %4s, %4.0f, %4.0f\n" % ("reservoir", "-", "-", sum(v for t, v in r if t <= 14.0), sum(v for _, v in r)))


def tables(cases):
    print("Arrival of the leading edge (clock time; difference from the record in minutes)")
    arr = {c: arrivals(c) for c in cases}
    print("%-18s %5s  %-13s %-13s %-13s" % ("place", "mile", "USGS", "USBR", "HEC 1-D") + "".join("  %-19s" % c for c in cases))
    for p, m, h, est, h2 in OBS_ARRIVAL:
        if p in arr[cases[0]]:
            ref = h if np.isfinite(h) else h2
            q = "%+.0f to %+.0f" % tuple((v - ref) * 60 for v in (HEC[p][0], HEC[p][-1])) if p in HEC else "-"
            print("%-18s %5.1f  %-13s %-13s %-13s" % (p, m, clock(h) + ("*" if est else "") if np.isfinite(h) else "-", clock(h2) if np.isfinite(h2) else "-", q)
                  + "".join("  %-19s" % (clock(arr[c][p]) + " (%+.0f)" % ((arr[c][p] - ref) * 60) if np.isfinite(arr[c][p]) else "-") for c in cases))
    print("\nPeak discharge (m3/s) and its time")
    print("%-30s %-24s" % ("section", "record") + "".join("  %-22s" % c for c in cases))
    for n, (p, _, _) in enumerate(mi.LINES, 1):
        o = OBS_PEAK.get(p)
        s = "%6.0f %s" % (o[0], clock((o[1] + o[2]) / 2)) if o else "-"
        for c in cases:
            a = series(c, "flux", n)
            k = a[:, 2].argmax()
            s = s.ljust(24) + "  " if c == cases[0] else s
            s += ("%6.0f %s" % (a[k, 2], clock(a[k, 0]))).ljust(24)
        print("%-30s %s" % (p, s))
    print("\nSection at Teton at the peak: width of the flow, area, mean velocity (record: 30016 m3/s at 9.70 ft/s = %.2f m/s, that is %.0f m2)" % (9.7 * FT, 30016 / 9.7 / FT))
    for c in cases:
        print("%-8s %6.0f m %7.0f m2 %6.2f m/s" % ((c,) + section(c)))
    print("\nHigh-water marks: computed minus observed (m)")
    print("%-10s %-30s %4s %4s %7s %7s %6s %6s %6s" % ("case", "reach", "n", "dry", "mean", "median", "MAE", "<0.5m", "<1m"))
    x, y, o = MARKS.T
    for c in cases:
        d = mark_levels(c) - o
        for name, sel in ((("", "all"), lambda x, y: x > 0),) + REACHES:
            q = d[sel(x, y)]
            k = np.isfinite(q)
            print("%-10s %-30s %4d %4d %+7.2f %+7.2f %6.2f %5.0f%% %5.0f%%" % (c, name[1], len(q), (~k).sum(), q[k].mean(), np.median(q[k]), abs(q[k]).mean(), 100 * (abs(q[k]) < 0.5).sum() / len(q), 100 * (abs(q[k]) < 1).sum() / len(q)))
    print("\nMarks along the Snake River: median difference (m) at the maximum level, and when the computed discharge equals the recorded peak")
    for c in cases:
        top = mark_levels(c) - o if done(c) else None
        for p, q, y0, y1 in SAME_Q:
            r = same_discharge(c, [w[0] for w in mi.LINES].index(p) + 1, q) if done(c) else None
            if r:
                k = (y >= y0) & (y < y1) & (x < 425000)
                print("%-10s %-30s %3d marks, maximum %+.2f, at %4.0f m3/s (%s and %s) %+.2f" % (c, p, k.sum(), np.nanmedian(top[k]), q, *map(clock, r[0]), np.nanmedian((r[1] - o)[k])))
    print("\nInundated area without the channel cells (km2)")
    print("%-10s %-30s %7s %9s %6s %6s %7s %6s %6s" % ("case", "reach", "mapped", "computed", "both", "extra", "missed", "hit", "CSI"))
    for c in cases:
        hm = hmax(c)
        for name, sel in ((("", "all"), None),) + REACHES:
            a = extent(c, sel, hm)
            print("%-10s %-30s %7.0f %9.0f %6.0f %6.0f %7.0f %6.2f %6.2f" % (c, name[1], *a, a[2] / a[0], a[2] / a[2:].sum()))
    print("\nLand flooded so far (km2) by 18:00 on 5 June (report: more than 92 mi2 = 238 km2) and by 18:00 on 6 June (128 mi2 = 332 km2)")
    for c in cases:
        print("%-8s %6.0f %6.0f" % ((c,) + tuple(flooded_by(c, (18.0, 42.0)))))
    print("\nMaximum depth at the towns (m; mean of the points, range)")
    n = 0
    for p, kind, points in mi.PLACES:
        if kind == "land":
            s = "%-12s" % p
            for c in cases:
                g, hm = grid(c), hmax(c)
                v = []
                for q in points:
                    ok = np.where(g.mask & ~g.river & ~g.crest)
                    a = np.hypot(g.x[ok] - q[0], g.y[ok] - q[1]).argmin()
                    v.append(hm[ok[0][a], ok[1][a]])
                s += "  %s %.1f (%.1f-%.1f)" % (c, np.mean(v), min(v), max(v))
            print(s)
    print("\nSummary by case: arrival minus the USGS record (min), peak discharge (1000 m3/s), marks, extent, Shelley gauge")
    print("%-8s" % "case" + "".join(" %12s" % q for q in ("Sugar City", "Rexburg", "Menan bridge", "Roberts", "peak at Teton", "marks median", "within 1 m", "hit", "CSI", "peak Shelley", "time")))
    rec = {r[0]: r[2] for r in OBS_ARRIVAL}
    for c in cases:
        hm = hmax(c)
        d, a, t, q = mark_levels(c, hm) - o, extent(c, None, hm), series(c, "flux", 2), series(c, "flux", len(mi.LINES))
        v = ["%+.0f" % ((arr[c][p] - rec[p]) * 60) if np.isfinite(arr[c][p]) else "-" for p in ("Sugar City", "Rexburg", "Menan bridge", "Roberts")]
        v += ["%.1f" % (t[:, 2].max() / 1e3), "%+.2f m" % np.nanmedian(d), "%.0f %%" % (100 * (abs(d) < 1).sum() / len(d)), "%.2f" % (a[2] / a[0]), "%.2f" % (a[2] / a[2:].sum()), "%.2f" % (q[:, 2].max() / 1e3), clock(q[q[:, 2].argmax(), 0])]
        print("%-8s" % c + "".join(" %12s" % w for w in v))
    q0 = mi.Q_TETON + mi.Q_HENRYS + mi.Q_SNAKE
    print("\nVolume that passed the Shelley gauge from 5 June 12:15 (million m3), river flow before the flood included; in brackets: water from the dam that has not passed it yet (river flow %.0f m3/s)" % q0)
    for t in (48.0, 72.0):
        s = "until %s:" % clock(t)
        for c in [None] + cases:
            v = through_shelley(c, t)
            if np.isfinite(v):
                s += "  %s %.0f (%.0f)" % (c or "record", v, released(mi.CASES[c][3] if c else "step") - v + q0 * (t - SHELLEY[0, 0]) * 3600 / 1e6)
        print(s)


# ---------------------------------------------------------------- 図
def km_axes(ax, x0, x1, y0, y1):
    ax.set_xlim(x0 / 1e3, x1 / 1e3)
    ax.set_ylim(y0 / 1e3, y1 / 1e3)
    ax.set_aspect("equal")
    ax.set_xlabel(L("東西 (km。UTM 12 帯)", "Easting (km, UTM zone 12)"))
    ax.set_ylabel(L("南北 (km)", "Northing (km)"))


def ext(g):
    return (mi.X0 / 1e3, (mi.X0 + g.nx * g.dx) / 1e3, (mi.Y1 - g.ny * g.dx) / 1e3, mi.Y1 / 1e3)


def relief(g):
    z = np.where(g.mask, g.z, np.nan)
    s = LightSource(azdeg=315, altdeg=45).hillshade(np.where(g.mask, g.z, np.nanmedian(z)), vert_exag=8, dx=g.dx, dy=g.dx)
    return np.where(g.mask, s, np.nan)


def label_places(ax, dy=1.0, size=7.5, names=None):
    off = {"Teton Canyon": (3.4, 2.6), "Canyon mouth": (1.2, 4.0), "Teton": (0.3, 4.2), "Sugar City": (0.5, 3.2), "Rexburg": (3.5, -3.6), "Henrys Fork gauge": (-1.0, 6.2), "Menan bridge": (4.5, -4.2),
           "Roberts": (-7.0, -2.8), "Idaho Falls": (6.8, 1.0), "Shelley gauge": (7.0, -1.2)}
    for name, _, pts in mi.PLACES:
        if names and name not in names:
            continue
        x, y = pts[0][0] / 1e3, pts[0][1] / 1e3
        a, b = off[name]
        ax.annotate(place(name), (x, y), (x + a, y + b * dy), fontsize=size, ha="center", va="center", color=C_MEAS, zorder=9,
                    arrowprops=dict(arrowstyle="-", lw=0.6, color=C_NOTE, shrinkA=0, shrinkB=2), bbox=dict(fc="white", ec="none", alpha=0.75, pad=0.8))
        ax.plot(x, y, "o", ms=3.5, mfc="white", mec=C_MEAS, mew=1.0, zorder=10)


def fig_setup():
    g = Grid(100, "crest")
    fig, ax = plt.subplots(figsize=(8.2, 8.6))
    ax.imshow(relief(g), extent=ext(g), cmap="gray", vmin=-0.2, vmax=1.15, interpolation="nearest")
    f = np.where(g.mask & (g.flood >= 0.5), 1.0, np.nan)
    ax.imshow(f, extent=ext(g), cmap=ListedColormap([C_HIT]), alpha=0.6, interpolation="nearest")
    ax.imshow(np.where(g.river & g.mask, 1.0, np.nan), extent=ext(g), cmap=ListedColormap(["#1b4f91"]), interpolation="nearest")
    for n, (name, a, b) in enumerate(mi.LINES, 1):
        ax.plot([a[0] / 1e3, b[0] / 1e3], [a[1] / 1e3, b[1] / 1e3], "-", color="#c0392b", lw=1.4, zorder=8)
        ax.annotate(str(n), (a[0] / 1e3, a[1] / 1e3), (0, 3) if a[0] == b[0] or n == 2 else (-6, -3), textcoords="offset points", fontsize=8, color="#c0392b", ha="center", zorder=9)
    ax.plot(*MARKS[:, :2].T / 1e3, ".", ms=2.2, color="#191919", zorder=7)
    ax.plot(456.617, 4861.93, "s", ms=6, mfc="#c0392b", mec="white", zorder=11)
    ax.annotate(place("Teton Dam"), (456.617, 4861.93), (455.5, 4857.8), fontsize=8, ha="center", arrowprops=dict(arrowstyle="-", lw=0.6, color=C_NOTE))
    label_places(ax)
    for t, x, y in ((L("ヘンリーズフォーク", "Henrys Fork"), 434.6, 4866.8), (L("スネーク川", "Snake River"), 432.6, 4842.4), (L("スネーク川", "Snake River"), 419.8, 4823.0)):
        ax.text(x, y, t, fontsize=7.5, color="#1b4f91", ha="center", style="italic" if EN else "normal")
    ax.legend(handles=[Patch(fc=C_HIT, alpha=0.6, label=L("浸水図の範囲", "flooded area on the flood maps")), Patch(fc="#1b4f91", label=L("河道のセル(川と峡谷の谷底)", "channel cells (rivers, canyon floor)")),
                       Patch(fc="#b9b9b9", label=L("計算範囲", "computed area")), Line2D([], [], marker=".", ls="", color="#191919", ms=4, label=L("最高水位の痕跡", "high-water marks")),
                       Line2D([], [], color="#c0392b", lw=1.4, label=L("流量を記録する測線", "sections where discharge is recorded"))], loc="lower right", fontsize=7.5, framealpha=0.95)
    km_axes(ax, 397500, 460000, 4802000, 4873000)
    savefig(fig, "setup.webp")


def fig_outflow():
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    for k, c, z, nm in (("hec", C_BASE, 4, L("基本: 貯水池の水位から求められた曲線(HEC、1977)", "base: curve derived from the reservoir levels (HEC, 1977)")),
                        ("step", C_THIRD, 2, L("qstep: 貯水池の記録のまま(区間の平均)", "qstep: reservoir record as is (interval means)")),
                        ("peak", C_SECOND, 3, L("qpeak: 峡谷の最大流量が 13:00 に出たとする三角形", "qpeak: triangle with the canyon peak at 13:00"))):
        q = np.array(mi.outflow(k))
        ax.plot(q[:, 0] / 60 + mi.T0, q[:, 1] / 1e3, "-", color=c, lw=2, label=nm, zorder=z)
    q, a, b = OBS_PEAK["Teton Canyon"]
    ax.errorbar([(a + b) / 2], [q / 1e3], xerr=[[(b - a) / 2]], fmt="o", color=C_MEAS, ms=5, capsize=3, zorder=5, label=L("峡谷(2.5 マイル下流)の最大流量の記録", "recorded peak in the canyon (2.5 miles downstream)"))
    ax.axvline(mi.T_BREACH, color=C_NOTE, lw=0.8, ls="--")
    ax.text(mi.T_BREACH - 0.05, 40, L("決壊 11:57", "breach 11:57"), rotation=90, fontsize=7.5, color=C_NOTE, ha="right", va="center")
    ax.set_xlim(11, 20)
    ax.set_ylim(0, 72)
    ax.set_xticks(range(11, 21), ["%d:00" % h for h in range(11, 21)])
    ax.set_xlabel(L("1976 年 6 月 5 日の時刻", "clock time on 5 June 1976"))
    ax.set_ylabel(L("流量 (10³ m³/s)", "discharge (10³ m³/s)"))
    ax.grid(color=C_GRID, lw=0.6)
    ax.legend(fontsize=7.5, loc="upper right")
    savefig(fig, "outflow.svg")


def fig_depth(case="base"):
    g = grid(case)
    times = ((13.0, "flood"), (14.5, "flood"), (16.0, "flood"), (19.0, "flood"), (24.0, "after"), (42.0, "after"))
    cmap = ListedColormap(["#cfe3fb", "#93c1f3", "#4f94e3", "#1f65b5", "#123c70"])
    norm = BoundaryNorm([0.1, 0.5, 1, 2, 4, 30], 5)
    fig, axs = plt.subplots(2, 3, figsize=(9.2, 7.4), sharex=True, sharey=True)
    shade = relief(g)
    for ax, (h, stage) in zip(axs.flat, times):
        t0, every = mi.STAGES[stage][1] + mi.T0, 0.5 if stage == "flood" else 1.0
        a = field(case, stage, "H%04d" % round((h - t0) / every))
        ax.imshow(shade, extent=ext(g), cmap="gray", vmin=-0.6, vmax=1.1, interpolation="nearest")
        im = ax.imshow(np.where(g.mask & (a > WET), a, np.nan), extent=ext(g), cmap=cmap, norm=norm, interpolation="nearest")
        ax.contour(g.x[0] / 1e3, g.y[:, 0] / 1e3, g.flood, [0.5], colors=[C_MEAS], linewidths=0.6)
        d, m = 5 + int(h // 24), h % 24
        ax.set_title(L("6 月 %d 日 %d:%02d" % (d, m, round(m % 1 * 60)), "%d June %d:%02d" % (d, m, round(m % 1 * 60))), fontsize=9)
        km_axes(ax, 397500, 460000, 4803000, 4873000)
        ax.set_xticks([400, 420, 440])
        ax.label_outer()
    fig.subplots_adjust(wspace=0.06, hspace=0.12, right=0.9)
    cb = fig.colorbar(im, cax=fig.add_axes([0.92, 0.25, 0.014, 0.5]), ticks=[0.1, 0.5, 1, 2, 4])
    cb.set_label(L("水深 (m)", "depth (m)"))
    savefig(fig, "depth.webp")


def fig_arrival(cases):
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    names = [p for p, *_ in OBS_ARRIVAL if p in {q[0] for q in mi.PLACES}]
    x = np.array([MILE[p] for p in names])
    h = [p for p in names if p in HEC]
    ax.fill_between([MILE[p] for p in h], [HEC[p][0] for p in h], [HEC[p][-1] for p in h], color=C_BAND, alpha=0.7, lw=0, label=L("1 次元の計算(HEC、1977。粗度 0.03〜0.07)", "1-D model (HEC, 1977; roughness 0.03–0.07)"))
    for c, col, ls in (("base", C_BASE, "-"), ("qpeak", C_SECOND, "-"), ("qstep", C_THIRD, "-")):
        if c in cases:
            a = arrivals(c)
            ax.plot(x, [a[p] for p in names], ls, color=col, lw=2, marker="s", ms=3.5, label=L("この計算: ", "this model: ") + L(*CASE_NAME[c]) + ("" if c == "base" else L("(200 m 格子)", " (200 m grid)")))
    for est, mfc, nm in ((False, C_MEAS, L("記録(地質調査所)", "record (USGS)")), (True, "white", L("記録(地質調査所。推定)", "record (USGS, estimate)"))):
        q = [(m, t) for p, m, t, e, _ in OBS_ARRIVAL if e == est and p in names and np.isfinite(t)]
        ax.plot(*zip(*q), "o", ms=6, mfc=mfc, mec=C_MEAS, ls="", label=nm, zorder=5)
    q = [(m, t) for p, m, _, _, t in OBS_ARRIVAL if p in names and np.isfinite(t)]
    ax.plot(*zip(*q), "D", ms=5, mfc="white", mec=C_MEAS, ls="", label=L("記録(開拓局)", "record (Bureau of Reclamation)"), zorder=5)
    ax.set_yticks(range(12, 40, 3), ["%d:00" % (t % 24) for t in range(12, 40, 3)])
    ax.set_ylim(11.5, max(36.5, 1))
    ax.set_xlim(0, 74)
    for p, m in zip(names, x):
        ax.axvline(m, color=C_GRID, lw=0.6, zorder=0)
        ax.text(m, 36.2, place(p), rotation=90, fontsize=7, color=C_NOTE, ha="right", va="top")
    ax.grid(axis="y", color=C_GRID, lw=0.6)
    ax.axhline(24, color=C_NOTE, lw=0.8)
    ax.text(0.6, 24.2, L("6 月 6 日", "6 June"), fontsize=7.5, color=C_NOTE)
    ax.set_xlabel(L("ダムからの距離(マイル。先端の道筋に沿う)", "distance from the dam (miles, along the path of the leading edge)"))
    ax.set_ylabel(L("到達した時刻", "clock time of arrival"))
    ax.legend(fontsize=7, loc="lower right", handlelength=1.6, borderaxespad=0.3)
    savefig(fig, "arrival.svg")


def fig_extent(cases):
    show = [c for c in ("base", "mean") if c in cases]
    fig, axs = plt.subplots(1, len(show), figsize=(4.9 * len(show), 5.6), squeeze=False, sharey=True)
    for ax, c in zip(axs[0], show):
        g, hm = grid(c), hmax(c)
        ok = g.mask & ~g.river
        o, m = ok & (g.flood >= 0.5), ok & (hm > WET)
        k = np.where(o & m, 0.0, np.where(m, 1.0, np.where(o, 2.0, np.nan)))
        ax.imshow(relief(g), extent=ext(g), cmap="gray", vmin=-0.6, vmax=1.1, interpolation="nearest")
        ax.imshow(k, extent=ext(g), cmap=ListedColormap([C_HIT, C_EXTRA, C_MISS]), vmin=-0.5, vmax=2.5, interpolation="nearest")
        ax.imshow(np.where(g.river & g.mask, 1.0, np.nan), extent=ext(g), cmap=ListedColormap(["#1b4f91"]), interpolation="nearest")
        a = extent(c, None, hm)
        ax.set_title(L(*CASE_NAME[c]) + ("" if c == "base" else L("(200 m 格子)", " (200 m grid)")) + L("\n両方 %.0f、計算だけ %.0f、浸水図だけ %.0f km²", "\nboth %.0f, computed only %.0f, mapped only %.0f km²") % tuple(a[2:]), fontsize=9)
        km_axes(ax, 397500, 460000, 4803000, 4873000)
        ax.label_outer()
        label_places(ax, names=("Sugar City", "Rexburg", "Roberts", "Idaho Falls"), size=7)
    fig.legend(handles=[Patch(fc=c, label=t) for c, t in ((C_HIT, L("浸水図と計算の両方", "both")), (C_EXTRA, L("計算だけ", "computed only")), (C_MISS, L("浸水図だけ", "mapped only")), ("#1b4f91", L("河道のセル", "channel cells")))],
               loc="lower center", ncol=4, fontsize=8, frameon=False)
    fig.subplots_adjust(wspace=0.05, bottom=0.13)
    savefig(fig, "extent.webp")


def fig_marks(case="base"):
    d = mark_levels(case) - MARKS[:, 2]
    m = np.array([path_mile(x, y) for x, y, _ in MARKS])
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.axhspan(-0.5, 0.5, color="#eeeeee", lw=0)
    ax.axhline(0, color=C_NOTE, lw=0.8)
    k = np.isfinite(d)
    ax.plot(m[k], d[k], "o", ms=4, mfc=C_BASE, mec="white", mew=0.5, label=L("計算 − 痕跡(%d 点)" % k.sum(), "computed minus mark (%d marks)" % k.sum()))
    lo, hi = np.nanmin(d) - (0.6 if k.all() else 1.2), max(3.5, np.nanmax(d) + 0.3)
    if not k.all():
        ax.plot(m[~k], np.full((~k).sum(), lo + 0.12), "x", ms=5, color=C_SECOND, label=L("計算では水が来なかった痕跡(%d 点)" % (~k).sum(), "marks not reached in the computation (%d)" % (~k).sum()))
    for p in ("Teton", "Sugar City", "Rexburg", "Menan bridge", "Roberts", "Idaho Falls", "Shelley gauge"):
        ax.axvline(MILE[p], color=C_GRID, lw=0.7, zorder=0)
        ax.annotate(place(p), (MILE[p], hi), (0, 3), textcoords="offset points", rotation=35, fontsize=7, color=C_NOTE, ha="left", va="bottom", rotation_mode="anchor")
    ax.set_xlim(0, 78)
    ax.set_ylim(lo, hi)
    ax.grid(axis="y", color=C_GRID, lw=0.6)
    ax.set_xlabel(L("ダムからの距離(マイル。先端の道筋に沿う)", "distance from the dam (miles, along the path of the leading edge)"))
    ax.set_ylabel(L("最高水位の差 (m)", "difference in peak level (m)"))
    ax.legend(fontsize=7.5, loc="upper center")
    savefig(fig, "marks.svg")


def fig_shelley(cases):
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    ax.plot(SHELLEY[:, 0], SHELLEY[:, 1], "o", ms=4.5, color=C_MEAS, label=L("記録(シェリー)", "record (Shelley)"), zorder=5)
    for c, col in (("base", C_BASE), ("infil", C_THIRD), ("hold", C_SECOND)):
        if c in cases:
            a = series(c, "flux", len(mi.LINES))
            ax.plot(a[:, 0], a[:, 2], "-", color=col, lw=2, label=L("計算: ", "computed: ") + L(*CASE_NAME[c]))
    ax.set_xticks(range(12, 73, 12), [L("%d 日 %d 時", "%d June %d:00") % (5 + h // 24, h % 24) for h in range(12, 73, 12)], fontsize=7.5)
    ax.set_xlim(12, 73)
    ax.set_ylim(0, 5000)
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_ylabel(L("流量 (m³/s)", "discharge (m³/s)"))
    ax.set_xlabel(L("1976 年 6 月", "June 1976"))
    ax.legend(fontsize=7.5, loc="upper right")
    savefig(fig, "shelley.svg")


def main():
    cases = [c for c in mi.CASES if done(c, "flood")]
    outflow_table()
    if cases:
        tables(cases)
    fig_setup()
    fig_outflow()
    if cases:
        fig_arrival(cases)
        fig_extent(cases)
        fig_marks(cases[0])
        fig_shelley(cases)
    if done("base"):
        fig_depth()
    print("figures ->", os.path.relpath(FIGS, HERE))


if __name__ == "__main__":
    os.chdir(HERE)
    main()
