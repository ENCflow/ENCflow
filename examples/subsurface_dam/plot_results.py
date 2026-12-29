#!/usr/bin/env python3
"""subsurface_dam: 米須地下ダムの止水壁を挟む潮汐応答の、計算と観測の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg      平面の計算の配置(海岸線・止水壁・井戸)と、東の井戸の組の断面(模式)
  obs.svg        2023 年 2 月の 1 週間に観測された 6 本の井戸の水位と、那覇の潮位(白旗ら 2025 の図 4 から読み取った値)
  seaward.svg    海から壁の海側の井戸までの、M2 分潮の振幅の比と遅れ(平面の計算と観測)
  series.svg     水位の潮汐の成分の時系列(平面の計算と観測)
  ratio.svg      壁の透水係数と、壁を挟む振幅の比(帯の計算・理論・観測)
  pipe.svg       穴あき管からの、壁に沿った距離と、振幅の比・遅れ(平面の計算と観測)
  map.webp       潮汐の振幅の分布(平面の計算)

量の定義(数表と README):
  振幅と位相   29 日間(696 時間)の水位に、2 日間隔の 3 次スプライン(ゆっくりした変化)と 5 つの分潮(M2・S2・N2・K1・O1)の
             正弦波を、最小二乗で同時に当てたときの、分潮ごとの値。振幅の比は 内陸側 ÷ 海側、遅れは内陸側が海側より遅れる時間
  冬の振幅    白旗ら (2025) の図 5 の、2112 時間のスペクトルの値。海の振幅は、那覇の潮位の同じ期間の、同じスペクトルの値
  1 週間の遅れ 7 日では分潮を分けられないので、日周 2 つと半日周 2 つの正弦波と 3 次式を当て、半日周の成分どうしを比べる
  理論       薄い壁の周期解: 海側の面の水位 1 に対する、壁(抵抗 K t_w/K_w)と閉じた帯水層(長さ 400 m)の応答。最初のセルの
             中心の値で比べる(make_init.py の帯と同じ形)
  雑音       分潮のない周期(1 日 1.62〜1.84 回と 2.06〜2.30 回)で同じ当てはめをしたときの、振幅の中央値と 90 % 値
終わった計算の結果だけを扱う(runs/<組>/<計算>/done がない計算は、表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import datetime
import glob
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter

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
C_SEA, C_PAIR = "#257de0", {"W": "#6b4fbb", "C": "#00b894", "E": "#f47230"}      # 海と、井戸の組
C_RAMP = ("#84b9f3", "#257de0", "#0e3d7e")                                      # 帯水層の透水係数(小さい順)
C_TEXT, C_NOTE, C_GRID, C_EDGE, C_OBS = "#191919", "#555555", "#dddddd", "#4d4d4d", "#191919"
C_WATER, C_GROUND, C_RESERVOIR, C_BASE = "#cce3fd", "#e6dfd3", "#d5dccb", "#b9b2a4"
PERIOD = {"M2": 12.4206012, "S2": 12.0, "N2": 12.65834751, "K1": 23.93447213, "O1": 25.81933871}   # 分潮の周期 (h)
SPAN, KNOT = 29.0, 2.0            # 解析の長さと、スプラインの節点の間隔 (日)
WINS = (0.0, 5.0, 10.0)           # 秋の観測の解析の始まり (日)
WIN = 5.0                         # 計算の解析の始まり (日)
PAIRS = {"W": ("Wd", "Wu"), "C": ("Cd", "Cu"), "E": ("Ed", "Eu")}
MAIN = {"winter": "winter-k1.1e-3", "autumn": "autumn-k1.1e-3"}
DESIGN = (6.0e-9, 1.0e-8)         # 通常の止水壁の透水係数(文献値・設計値。白旗ら 2024)
Q_SPRING = 2086.4                 # 海岸の湧水を保つための放流量 (m3/日)(吉本 2013)
OBS, FEB = mi.OBS, mi.read_wells("wells_2023_02.csv")
OBS, FEB = ({w: np.array(v).T for w, v in q.items()} for q in (OBS, FEB))        # {井戸: (日, 水位)}


def L(ja, en):
    return en if EN else ja


PAIR_NAME = {"W": L("西", "west"), "C": L("中央", "central"), "E": L("東", "east")}


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: PNG で描く
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 分潮の当てはめ
def bsplines(t, a, b):
    """[a, b] を KNOT 日ごとに区切った 3 次 B スプラインの値(列 = 基底)"""
    n = int(round((b - a) / KNOT))
    knots = np.concatenate([[a] * 3, np.linspace(a, b, n + 1), [b] * 3])

    def basis(i, p):
        if p == 0:
            return ((t >= knots[i]) & (t < knots[i + 1])).astype(float)
        out = np.zeros_like(t)
        for j, s in ((i, 1.0), (i + 1, -1.0)):
            w = knots[j + p] - knots[j]
            if w > 0.0:
                out += (t - knots[j] if s > 0.0 else knots[j + p] - t) / w * basis(j, p - 1)
        return out
    return np.array([basis(i, 3) for i in range(n + 3)]).T


def waves(t, periods):
    """周期 (h) ごとの cos と sin の列"""
    return np.array([f(2.0 * math.pi * 24.0 * t / p) for p in periods for f in (np.cos, np.sin)]).T


def harmonics(t, v, start, extra=None):
    """時刻 t (日) の値 v(先頭の軸が時刻)の、start から SPAN 日間の分潮。{分潮: 複素振幅 A e^(−iφ)}(値 = A cos(ωt − φ))"""
    per = dict(PERIOD, **({"X": extra} if extra else {}))
    keep = (t >= start) & (t < start + SPAN) & np.isfinite(v.reshape(len(t), -1)).all(axis=1)
    t, v = t[keep], v[keep]
    trend = bsplines(t, start, start + SPAN)
    x = np.linalg.lstsq(np.hstack([trend, waves(t, per.values())]), v.reshape(len(t), -1), rcond=None)[0]
    n = trend.shape[1]
    return {c: (x[n + 2 * i] - 1j * x[n + 2 * i + 1]).reshape(v.shape[1:]) for i, c in enumerate(per)}


def compare(land, sea, c="M2"):
    """振幅の比 (%) と位相の遅れ (h)"""
    q = land[c] / sea[c]
    lag = -np.angle(q) / (2.0 * math.pi) * PERIOD[c]
    return 100.0 * np.abs(q), np.where(lag < -1.0, lag + PERIOD[c], lag)


def noise(well):
    """分潮のない周期での見かけの振幅 (m) の中央値と 90 % 値"""
    t, v = OBS[well]
    a = [abs(harmonics(t, v, WIN, 24.0 / f)["X"]) for f in np.concatenate([np.arange(1.62, 1.86, 0.02), np.arange(2.06, 2.32, 0.02)])]
    return float(np.median(a)), float(np.quantile(a, 0.9))


def half_day(t, v):
    """1 週間の水位の、半日周の成分(複素信号)"""
    q = np.arange(0.2, 6.8, 1.0 / 48.0)
    per = [PERIOD[c] for c in ("O1", "K1", "M2", "S2")]
    a = np.hstack([np.vander(q / 7.0, 4), waves(q, per)])
    x = np.linalg.lstsq(a, np.interp(q, t, v), rcond=None)[0][8:]
    return sum((x[2 * i] - 1j * x[2 * i + 1]) * np.exp(2j * math.pi * 24.0 * q / p) for i, p in enumerate(per[2:]))


def week(land, sea):
    """1 週間の半日周の成分の、振幅の比 (%) と遅れ (h)。引数は half_day の値"""
    q = np.vdot(sea, land) / np.vdot(sea, sea)
    return 100.0 * abs(q), -np.angle(q) / (2.0 * math.pi) * 0.5 * (PERIOD["M2"] + PERIOD["S2"])


# ---------------------------------------------------------------- 海の潮位
def tide_from(start):
    """那覇の潮位。(start からの日数, 標高 (m))"""
    t0 = datetime.datetime.strptime(start, "%Y-%m-%d %H:%M")
    s = [((t - t0).total_seconds() / 86400.0, v) for t, v in mi.read_tide()]
    return np.array(s).T


def spectrum(n):
    """2023-01-10 0:00 から 2112 時間の那覇の潮位の、2112 時間に n 回の成分の振幅 (m)(白旗ら 2025 の図 5 と同じ)"""
    t, v = tide_from("2023-01-10 00:00")
    v = v[(t > -1e-6) & (t < 88.0 - 1e-6)]
    k = np.arange(len(v))
    v = v - np.polyval(np.polyfit(k, v, 3), k)
    return 2.0 * abs(np.mean(v * np.exp(-2j * math.pi * n * k / len(v))))


def seaward_obs():
    """壁の海側の井戸の観測。{(季節, 井戸の組): {分潮: 振幅の比 (%)}, 遅れ (h)}"""
    sea = {"O1": spectrum(82), "M2": spectrum(170)}
    amp = {(r["where"], r["item"]): float(r["value"]) for r in mi.read_csv("tides_2023_01.csv") if r["kind"] == "amplitude"}
    s = half_day(*tide_from("2023-02-14 00:00"))
    out = {("winter", p): ({c: 100.0 * amp[(w, c)] / sea[c] for c in sea}, week(half_day(*FEB[w]), s)[1]) for p, (w, _) in PAIRS.items()}
    t = tide_from(mi.START["autumn"])
    for p in ("W", "E"):
        v = [compare(harmonics(*OBS[PAIRS[p][0]], a), harmonics(*t, a)) for a in WINS]
        o = [compare(harmonics(*OBS[PAIRS[p][0]], a), harmonics(*t, a), "O1") for a in WINS]
        out[("autumn", p)] = ({"M2": np.mean([q[0] for q in v]), "O1": np.mean([q[0] for q in o])}, np.mean([q[1] for q in v]))
    return out


# ---------------------------------------------------------------- 計算
def read_run(tag, calc):
    """(時刻 (日), 地下水位 (m)[時刻][行][列])。終わっていない計算は None"""
    d = os.path.join(HERE, "runs", tag, calc)
    if not os.path.isfile(os.path.join(d, "done")):
        return None
    files = [f for f in sorted(glob.glob(os.path.join(d, "result", "Hg*.bil"))) if int(f[-8:-4]) < 9000]   # 9998 と 9999 は終わりの状態
    if tag == "strip":
        ny, step = mi.STRIP["nin"] + 1, 1800.0                                   # param_<組>.txt の dt_file
    else:
        ny, step = int(round((mi.SITE["north"] - mi.SITE["south"]) / mi.SITE["dx"])), 3600.0
    h = np.array([np.fromfile(f, "<f4") for f in files], float) / mi.SY + mi.BASE
    return np.arange(len(files)) * step / 86400.0, h.reshape(len(files), ny, -1)


def thin_wall(k, kw, well):
    """薄い壁の周期解の、最初のセルの中心の複素振幅(海側の水位を与えるセルの中心を 1 とする。M2)"""
    dx, length, b = mi.STRIP["dx"], mi.STRIP["dx"] * mi.STRIP["nin"], mi.mean(well) - mi.BASE
    mu = (1 + 1j) * math.sqrt(2.0 * math.pi / (PERIOD["M2"] * 3600.0) * mi.SY / (2.0 * k * b))
    r = 1.0 / (1.0 + mu * np.tanh(mu * length) * (k * mi.T_WALL / kw + 0.5 * dx))
    return r * np.cosh(mu * (length - 0.5 * dx)) / np.cosh(mu * length)


def wall_k(k, ratio, well):
    """薄い壁の周期解で、振幅の比が ratio (%) になる壁の透水係数 (m/s)"""
    lo, hi = math.log(1e-12), math.log(1e-3)
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if 100.0 * abs(thin_wall(k, math.exp(mid), well)) > ratio else (mid, hi)
    return math.exp(lo)


def strip_results():
    """{計算: [(井戸, 壁の透水係数, 比 (%), 遅れ (h), 理論の比, 理論の遅れ)]}"""
    out = {}
    for calc, k in mi.STRIP_RUNS.items():
        run = read_run("strip", calc)
        if run is None:
            continue
        t, h = run
        sea = {w: harmonics(t, np.interp(t, *OBS[w]), WIN) for w in ("Wd", "Ed")}
        land = harmonics(t, h[:, 1, ::2], WIN)
        rows = []
        for n, (w, kw) in enumerate(mi.STRIPS):
            r, q = compare({"M2": land["M2"][n]}, sea[w])
            th = thin_wall(k, kw, w)
            rows.append((w, kw, float(r), float(q), 100.0 * abs(th), -np.angle(th) / (2.0 * math.pi) * PERIOD["M2"]))
        out[calc] = rows
    return out


GRID = mi.site_grid()
KIND = np.array(GRID["kind"])


def chainage(x, y):
    """壁の線に沿った距離 (m)(東の井戸の組から、東が正)"""
    dam, wells = mi.site_lines()[1], mi.site_lines()[2]

    def along(px, py):
        best, s0 = (1e30, 0.0), 0.0
        for (x1, y1), (x2, y2) in zip(dam, dam[1:]):
            d = math.hypot(x2 - x1, y2 - y1)
            s = min(1.0, max(0.0, ((px - x1) * (x2 - x1) + (py - y1) * (y2 - y1)) / d ** 2))
            best = min(best, (math.hypot(px - x1 - s * (x2 - x1), py - y1 - s * (y2 - y1)), s0 + s * d))
            s0 += d
        return best[1]
    return along(x, y) - along(*wells["E"])


def site_results():
    """{計算: {"tide": 海の分潮, "field": 全部のセルの分潮, "t"・"level": 井戸の組のセルの水位, "wall": 壁に沿った (距離, 比, 遅れ)}}"""
    out = {}
    for calc, (period, k) in mi.SITE_RUNS.items():
        run = read_run("site", calc)
        if run is None:
            continue
        t, h = run
        sea = harmonics(t, np.interp(t, *np.array(mi.sea_level(period)).T), WIN)
        field = harmonics(t, h, WIN)
        level, near = {}, []
        for p, n in GRID["pair"].items():
            j, i, a, b = GRID["faces"][n][:4]
            level[PAIRS[p][0]], level[PAIRS[p][1]] = h[:, a, b], h[:, j, i]
        for j, i, a, b, x, y in GRID["faces"]:
            s = chainage(x, y)
            if -125.0 <= s <= 45.0:
                near.append((s,) + tuple(float(q) for q in compare({"M2": field["M2"][j, i]}, {"M2": field["M2"][a, b]})))
        out[calc] = {"k": k, "period": period, "tide": sea, "field": field, "t": t, "level": level, "wall": np.array(sorted(near)).T}
    return out


def at(run, well, c="M2"):
    """井戸のセルの複素振幅"""
    p, side = well[0], well[1]
    j, i, a, b = GRID["faces"][GRID["pair"][p]][:4]
    return run["field"][c][(a, b) if side == "d" else (j, i)]


def pipe_curve(site):
    """東の組の比 (%) と、穴あき管の通しやすさ (m2/s) の関係(平面の計算の 2 点を、両対数の直線で結ぶ)"""
    v = [(math.log(float(compare({"M2": at(site[MAIN[p]], "Eu")}, {"M2": at(site[MAIN[p]], "Ed")})[0])), math.log(mi.PIPE[p])) for p in MAIN if MAIN[p] in site]
    if len(v) < 2:
        return None
    (x1, y1), (x2, y2) = v
    return lambda r: math.exp(y1 + (math.log(r) - x1) * (y2 - y1) / (x2 - x1))


def seaward_rise(k, flow):
    """内陸側から管の面を通って、流量 flow (m3/日) が海側へ定常に出るときの、管の面の海側のセルと、西の組の海側のセルの水位の
    上がり (m)。海の水位を 0、飽和帯の厚さを一定とした、線形の流れ(共役勾配法)"""
    land, open_ = KIND == 2, (KIND == 1) | (KIND == 2)
    link = [(open_[:-1] & open_[1:]).astype(float), (open_[:, :-1] & open_[:, 1:]).astype(float)]

    def out(h):                                                    # セルから出る流量 ÷ 透水量係数
        v = np.zeros_like(h)
        q = link[0] * (h[:-1] - h[1:])
        v[:-1] += q
        v[1:] -= q
        q = link[1] * (h[:, :-1] - h[:, 1:])
        v[:, :-1] += q
        v[:, 1:] -= q
        return np.where(land, v, 0.0)
    h, r = np.zeros(KIND.shape), np.zeros(KIND.shape)
    a, b = GRID["faces"][GRID["pair"]["E"]][2:4]
    r[a, b] = flow / 86400.0 / (k * -mi.BASE)
    p, rr = r.copy(), float((r * r).sum())
    while rr > 1e-20 * float(r[a, b] ** 2 + 1e-30) and rr > 1e-24:
        w = out(p)
        s = rr / float((p * w).sum())
        h, r = h + s * p, r - s * w
        p, rr = r + float((r * r).sum()) / rr * p, float((r * r).sum())
    c, d = GRID["faces"][GRID["pair"]["W"]][2:4]
    return float(h[a, b]), float(h[c, d])


# ---------------------------------------------------------------- 数表
def tables(strip, site):
    """数表を出し、図に使う観測の値を返す"""
    obs = {}
    shore, _, wells, _ = mi.site_lines()
    ratio = {p: [float(r["value"]) for r in mi.read_csv("tides_2023_01.csv") if r["kind"] == "ratio" and r["where"] == p] for p in PAIRS}
    obs["winter"], obs["sea"] = ratio, seaward_obs()
    print("Sea level at Naha: M2 amplitude %.3f m, O1 %.3f m (spectrum of 2112 h from 2023-01-10)" % (spectrum(170), spectrum(82)))
    print("\nWells seaward of the wall, against the sea level at Naha: amplitude ratio (%) of M2 and O1, lag of the half-day tide (h)")
    line = "  %-22s %-4s %6s   %6.1f %6.1f   %5.2f"
    for (season, p), (r, lag) in obs["sea"].items():
        print(line % ("observed, " + season, PAIRS[p][0], "%.0f m" % mi.distance(shore, *wells[p]), r["M2"], r["O1"], lag))
    for calc, s in site.items():
        for p, (d, _) in PAIRS.items():
            m, o = compare({"M2": at(s, d)}, s["tide"]), compare({"O1": at(s, d, "O1")}, s["tide"], "O1")
            print(line % (calc, d, "", m[0], o[0], m[1]))
    print("\nObserved M2 constituent, September-October 2023 (read off Fig. 2 of Shirahata et al. 2024; %g-day windows)" % SPAN)
    print("  start (day)   amplitude (mm):  Wd     Wu     Ed     Eu     Wu/Wd (%)   Eu/Ed (%)   lag of Eu (h)")
    obs["autumn"] = {"W": [], "E": [], "lag": []}
    for a in WINS:
        g = {w: harmonics(*OBS[w], a) for w in OBS}
        rw, re = compare(g["Wu"], g["Wd"]), compare(g["Eu"], g["Ed"])
        for key, v in (("W", rw[0]), ("E", re[0]), ("lag", re[1])):
            obs["autumn"][key].append(float(v))
        print("  %8.0f                  " % a + " ".join("%6.1f" % (1e3 * abs(g[w]["M2"])) for w in ("Wd", "Wu", "Ed", "Eu"))
              + "   %7.2f     %7.2f      %7.2f" % (rw[0], re[0], re[1]))
    nz = obs["noise"] = {w: noise(w) for w in OBS}
    print("  apparent amplitude at periods without tide (mm), median / 90 %: " + ", ".join("%s %.2f / %.2f" % (w, *(1e3 * q for q in nz[w])) for w in OBS))
    print("\nObserved M2 ratio across the wall, January-April 2023 (Fig. 6 of Shirahata et al. 2025; five spans of 696 h)")
    for p, v in ratio.items():
        print("  %s   " % p + " ".join("%5.2f" % q for q in v) + " %")
    z = {w: half_day(*FEB[w]) for w in FEB}
    obs["feb"] = week(z["Eu"], z["Ed"])
    print("  Eu/Ed in the week of 14-21 February: ratio %.2f %%, lag %.2f h" % obs["feb"])
    print("  mean level (m), 14-21 February: " + ", ".join("%s %.3f" % (w, np.mean(v)) for w, (_, v) in FEB.items()))
    print("  mean level (m), 11 September-21 October: " + ", ".join("%s %.3f" % (w, mi.mean(w)) for w in OBS))
    if site:
        print("\nPlan runs: M2 ratio (%) and lag (h) across the wall at the three pairs")
        for calc, s in site.items():
            v = [compare({"M2": at(s, u)}, {"M2": at(s, d)}) for d, u in PAIRS.values()]
            print("  %-16s " % calc + "   ".join("%s %6.3f %5.2f" % (p, *q) for p, q in zip(PAIRS, v)) + "   (pipe %.4f m2/s)" % mi.PIPE[s["period"]])
        print("  along the wall from the pipe (west negative): distance (m), ratio (%), lag (h)")
        for season, calc in MAIN.items():
            if calc in site:
                print("    %-7s" % season + " | ".join("%.0f %.2f %.2f" % tuple(q) for q in site[calc]["wall"].T))
        curve = pipe_curve(site)
        if curve:
            print("  conductance of the pipe that gives the observed ratio, and the flow at the observed mean level difference (published %.0f m3/day)" % Q_SPRING)
            for season, v, dh in (("winter", ratio["E"], np.mean(FEB["Eu"][1]) - np.mean(FEB["Ed"][1])), ("autumn", obs["autumn"]["E"], mi.mean("Eu") - mi.mean("Ed"))):
                c = [curve(q) for q in (min(v), max(v))]
                print("    %-7s ratio %.2f-%.2f %%   %.4f-%.4f m2/s   level difference %.2f m   %.0f-%.0f m3/day" % (season, min(v), max(v), *c, dh, *(86400.0 * q * dh for q in c)))
        k = mi.SITE_RUNS[MAIN["winter"]][1]
        e, w = seaward_rise(k, 1000.0)
        print("  steady flow of 1000 m3/day through the pipe raises the seaward level by %.3f m at Ed and %.3f m at Wd (linear, K = %.1e m/s)" % (e, w, k))
        for season, dh in (("winter", np.mean(FEB["Ed"][1]) - np.mean(FEB["Wd"][1])), ("autumn", mi.mean("Ed") - mi.mean("Wd"))):
            print("    %-7s observed Ed - Wd %.2f m   flow for this difference %.0f m3/day" % (season, dh, 1000.0 * dh / (e - w)))
    if strip:
        print("\nStrip runs: M2 amplitude ratio (%) and lag (h) in the first cell inland of the wall")
    for calc, rows in strip.items():
        k = mi.STRIP_RUNS[calc]
        print("  aquifer K = %.1e m/s" % k)
        for w, kw, r, q, rt, qt in rows:
            print("    wall K = %.1e m/s (%s)   ratio %7.3f   lag %5.2f   theory %7.3f %5.2f   model/theory %.3f" % (kw, w, r, q, rt, qt, r / rt))
        for name, v in (("west and central, winter", ratio["W"] + ratio["C"]), ("east, winter", ratio["E"]), ("east, autumn", obs["autumn"]["E"])):
            print("    wall K giving the observed ratio, %s (%.2f-%.2f %%): %.1e-%.1e m/s (theory)" % (name, min(v), max(v), wall_k(k, min(v), "Ed"), wall_k(k, max(v), "Ed")))
    k = mi.STRIP_RUNS["k1.1e-3"]
    print("\nHydraulic conductivity of the wall (m/s): apparent and with reflection in the papers; from the observed M2 ratio here (uniformly leaky wall, aquifer K = %.1e m/s)" % k)
    paper = {("winter", q): ([float(r["value"]) for r in mi.read_csv("tides_2023_01.csv") if r["kind"] == "k_app" and r["where"] == q], None) for q in PAIRS}
    table1 = mi.read_csv("table1.csv")
    paper.update({("autumn", q): tuple([float(r[c]) for r in table1 if r["pair"] == q] for c in ("neglect", "reflect")) for q in ("W", "E")})
    span = lambda v: "%.1e-%.1e" % (min(v), max(v))
    for (season, q), (app, reflect) in paper.items():
        v = obs[season][q]
        print("  %-7s %s   %s   %-17s   %s   (ratio %.2f-%.2f %%)" % (season, q, span(app), span(reflect) if reflect else "-", span([wall_k(k, r, PAIRS[q][0].replace("C", "W")) for r in v]), min(v), max(v)))
    return obs


# ---------------------------------------------------------------- 図
def grid(ax, axis="both"):
    ax.grid(True, axis=axis, color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def note(ax, x, y, text, **kw):
    kw.setdefault("color", C_NOTE)
    kw.setdefault("fontsize", 7.5)
    return ax.text(x, y, text, **kw)


def power(v):
    """1.1×10⁻³ の形の文字"""
    m, e = ("%.1e" % v).split("e")
    return m + "×10" + "".join("⁻⁰¹²³⁴⁵⁶⁷⁸⁹"["-0123456789".index(c)] for c in str(int(e)))


def edges(kind, one, other):
    """2 つの種類のセルの境の折れ線(線分の両端の座標)"""
    x0, y0, dx = GRID["x"][0], GRID["y"][0], mi.SITE["dx"]
    seg = []
    for j in range(kind.shape[0]):
        for i in range(kind.shape[1]):
            for a, b in ((0, 1), (1, 0)):
                if j + a < kind.shape[0] and i + b < kind.shape[1] and {kind[j, i], kind[j + a, i + b]} == {one, other}:
                    cx, cy = x0 + (i + 0.5 * b) * dx, y0 - (j + 0.5 * a) * dx
                    seg.append(([cx - 0.5 * dx * a, cx + 0.5 * dx * a], [cy - 0.5 * dx * b, cy + 0.5 * dx * b]))
    return seg


def draw_edges(ax, seg, **kw):
    x = [q for s in seg for q in (*s[0], None)]
    y = [q for s in seg for q in (*s[1], None)]
    ax.plot([np.nan if q is None else q for q in x], [np.nan if q is None else q for q in y], solid_capstyle="butt", **kw)


def frame(ax):
    """平面の図の枠と軸"""
    ax.set_aspect("equal")
    ax.set_xlim(mi.SITE["west"], mi.SITE["east"])
    ax.set_ylim(mi.SITE["south"], mi.SITE["north"])
    ax.set_xlabel(L("西の井戸の組からの、東への距離 (m)", "distance east of the west pair (m)"))
    ax.set_ylabel(L("北への距離 (m)", "distance north (m)"))


def fig_setup():
    shore, dam, wells, springs = mi.site_lines()
    fig, ax = plt.subplots(1, 2, figsize=(12.4, 4.6), gridspec_kw={"width_ratios": [1.45, 1.0], "wspace": 0.2})
    a = ax[0]                                                      # (a) 平面
    x, y = np.array(shore).T
    a.fill(np.r_[x, 1e4, -1e4], np.r_[y, 1e4, 1e4], color=C_GROUND, lw=0)
    x, y = np.array(dam).T
    a.fill(np.r_[x, x[-1], x[0]], np.r_[y, 1e4, 1e4], color=C_RESERVOIR, lw=0)
    a.set_facecolor(C_WATER)
    a.plot(*np.array(shore).T, color=C_NOTE, lw=0.9)
    draw_edges(a, edges(KIND, 2, 3), color=C_EDGE, lw=2.0)
    draw_edges(a, edges(KIND, 1, 2), color=C_SEA, lw=1.4)
    for p, (px, py) in wells.items():
        a.plot([px], [py], marker="o", ms=8, color=C_PAIR[p], mec="white", mew=1.0, zorder=5)
        a.text(px - 10, py + 26, L("%sの組" % PAIR_NAME[p], "%s pair" % PAIR_NAME[p]), ha="right", va="bottom", color=C_TEXT)
    for px, py in springs:
        a.plot([px], [py], marker="^", ms=6, color="white", mec=C_TEXT, mew=0.9, zorder=5)
    sx, sy = springs[-1]
    a.plot([wells["E"][0], sx], [wells["E"][1], sy], color=C_PAIR["E"], lw=1.4, ls=(0, (2, 1.5)), zorder=4)
    a.annotate(L("穴あき管(位置は推定)", "perforated pipe\n(position inferred)"), (sx - 3, 0.5 * (wells["E"][1] + sy)), (690, 30), ha="center", va="top", color=C_TEXT, fontsize=8,
               arrowprops=dict(arrowstyle="->", color=C_TEXT, lw=0.8))
    note(a, 300, 330, L("貯留域(壁の内陸側)", "reservoir (inland of the wall)"), ha="center", color=C_TEXT, fontsize=8.5)
    note(a, 560, -95, L("海(海岸線のセルに、那覇の潮位を与える)", "sea (Naha sea level in the cells along the shoreline)"), ha="center", color=C_TEXT, fontsize=8.5)
    a.plot([], [], color=C_EDGE, lw=2.0, label=L("止水壁(格子の面をつないだ階段)", "cutoff wall (steps along the cell faces)"))
    a.plot([], [], color=C_SEA, lw=1.4, label=L("海のセルとの境", "edge of the sea cells"))
    a.plot([], [], ls="none", marker="^", ms=6, color="white", mec=C_TEXT, label=L("海岸の湧水", "beach springs"))
    a.legend(loc="lower right", frameon=False, fontsize=7.8)
    frame(a)
    a.set_title(L("(a) 平面の計算の配置(10 m のセル)", "(a) layout of the plan runs (10-m cells)"), loc="left", fontsize=8.5)

    a = ax[1]                                                      # (b) 断面(模式)
    top, x0, x1 = 6.0, -95.0, 60.0
    a.add_patch(Rectangle((x0, mi.BASE), x1 - x0, top - mi.BASE, fc=C_GROUND, ec="none"))
    a.add_patch(Rectangle((0, mi.BASE), x1, top - mi.BASE, fc=C_RESERVOIR, ec="none"))
    a.add_patch(Rectangle((x0 - 35, mi.BASE), 35, -mi.BASE, fc=C_WATER, ec="none"))
    a.add_patch(Rectangle((x0 - 35, mi.BASE - 5), x1 - x0 + 35, 5, fc=C_BASE, ec="none"))
    a.plot([x0 - 35, x0], [0, 0], color=C_SEA, lw=1.4)
    a.plot([x0, -8], [mi.mean("Ed") * 0.0, mi.mean("Ed")], color=C_SEA, lw=1.4)
    a.plot([-8, 0], [mi.mean("Ed")] * 2, color=C_SEA, lw=1.4)
    a.plot([0, x1], [mi.mean("Eu")] * 2, color=C_SEA, lw=1.4)
    a.plot([0, 0], [mi.BASE, mi.CREST], color=C_EDGE, lw=3.4, solid_capstyle="butt")
    for px, name, ha in ((-8, "Ed", "right"), (8, "Eu", "left")):
        a.plot([px, px], [-30, top + 1.5], color=C_TEXT, lw=1.0)
        a.text(px + (4 if ha == "right" else -4), top + 2.0, name, ha=ha, va="bottom", color=C_TEXT)
    a.plot([x0, 34], [-2.0, -10.0], color=C_PAIR["E"], lw=1.6, ls=(0, (2, 1.5)))
    a.plot([x0], [-1.0], marker="^", ms=6, color="white", mec=C_TEXT, mew=0.9, zorder=5)
    note(a, x0 + 3, 2.6, L("海岸の湧水", "beach spring"), color=C_TEXT)
    note(a, 12, -13, L("穴あき管\n(高さと長さは\n不明)", "perforated pipe\n(height, length\nunknown)"), va="top", color=C_TEXT)
    note(a, -14, -24, L("止水壁: 厚さ 0.55 m、\n天端 +4 m、\n設計の透水係数\n1×10⁻⁸ m/s", "wall: 0.55 m thick,\ncrest +4 m, design K\n1×10⁻⁸ m/s"), va="center", ha="right", color=C_TEXT)
    note(a, x0 - 32, -20, L("海", "sea"), color=C_TEXT)
    note(a, x1 - 2, mi.BASE - 2.5, L("不透水の基盤(−40 m は仮定)", "impervious base (−40 m is assumed)"), ha="right", va="center", color=C_TEXT)
    a.set_xlim(x0 - 35, x1)
    a.set_ylim(mi.BASE - 5, 13)
    a.set_xticks([])
    a.set_ylabel(L("標高 (m)", "elevation (m)"))
    for s in ("top", "right", "bottom"):
        a.spines[s].set_visible(False)
    a.set_title(L("(b) 東の組の断面(模式。横は縮尺どおりでない)", "(b) section at the east pair (sketch, not to scale)"), loc="left", fontsize=8.5)
    savefig(fig, "setup.svg")


def february(ax):
    """横軸(2023-02-14 からの日数)を日付で示す"""
    ax.set_xlim(0, 7)
    ax.set_xticks(range(8))
    ax.set_xticklabels(["2/%d" % (14 + d) for d in range(8)] if not EN else ["%d Feb" % (14 + d) for d in range(8)])


def fig_obs():
    fig, ax = plt.subplots(3, 1, figsize=(9.2, 6.6), sharex=True, gridspec_kw={"hspace": 0.32, "height_ratios": [1.5, 1.0, 0.8]})
    t, v = tide_from("2023-02-14 00:00")
    k = (t >= 0) & (t <= 7)
    ax[0].plot(t[k], v[k], color=C_SEA, lw=1.2, label=L("那覇の潮位", "sea level at Naha"))
    for a, wells in zip(ax, (("Wd", "Cd", "Ed"), ("Wu", "Cu"), ("Eu",))):
        for w in wells:
            a.plot(*FEB[w], color=C_PAIR[w[0]], lw=1.4, label=w)
        grid(a)
        a.set_ylabel(L("水位 (m)", "level (m)"))
        a.legend(loc="upper left", ncol=4, frameon=False, fontsize=7.8, bbox_to_anchor=(0.42, 1.17 if a is ax[0] else 1.25 if a is ax[1] else 1.32), handlelength=1.6)
    ax[0].set_title(L("(a) 海と、壁の海側の井戸", "(a) sea, and wells seaward of the wall"), loc="left", fontsize=8.5)
    ax[1].set_title(L("(b) 壁の内陸側(通常の壁)", "(b) inland of the normal wall"), loc="left", fontsize=8.5)
    ax[2].set_title(L("(c) 壁の内陸側(管の貫く壁)", "(c) inland of the pierced wall"), loc="left", fontsize=8.5)
    ax[2].set_ylim(2.56, 2.66)
    february(ax[2])
    savefig(fig, "obs.svg")


def fig_seaward(site, obs):
    fig, ax = plt.subplots(1, 2, figsize=(9.6, 4.0), gridspec_kw={"wspace": 0.26})
    runs = [c for c in site if site[c]["period"] == "winter"]
    x = {"W": 0.0, "C": 1.0, "E": 2.0}
    for i, a in enumerate(ax):
        for calc, col, off in zip(runs, C_RAMP, (-0.24, -0.08, 0.08)):
            v = [float(compare({"M2": at(site[calc], PAIRS[p][0])}, site[calc]["tide"])[i]) for p in x]
            a.plot([q + off for q in x.values()], v, ls="none", marker="o", ms=8, color=col, mec="white", mew=0.8, label=L("計算、K = %s m/s", "model, K = %s m/s") % power(site[calc]["k"]), zorder=3)
        for season, off, fc in (("winter", 0.24, C_OBS), ("autumn", 0.36, "white")):
            v = {p: obs["sea"][(season, p)] for p in x if (season, p) in obs["sea"]}
            a.plot([x[p] + off for p in v], [float(q[0]["M2"]) if i == 0 else float(q[1]) for q in v.values()], ls="none", marker="s", ms=7, color=fc, mec=C_OBS, mew=1.4,
                   label=L("観測、%s" % {"winter": "2023 年 1〜4 月", "autumn": "2023 年 9〜10 月"}[season], "observed, %s 2023" % {"winter": "Jan.–Apr.", "autumn": "Sep.–Oct."}[season]), zorder=4)
        a.set_xticks(list(x.values()))
        a.set_xticklabels([PAIRS[p][0] + "\n" + PAIR_NAME[p] for p in x])
        a.set_xlim(-0.5, 2.6)
        grid(a, "y")
    ax[0].set_ylim(0, 100)
    ax[0].set_ylabel(L("海に対する M2 分潮の振幅の比 (%)", "M2 amplitude relative to the sea (%)"))
    ax[0].set_title(L("(a) 振幅の比", "(a) amplitude ratio"), loc="left", fontsize=8.5)
    ax[0].legend(frameon=True, facecolor="white", edgecolor="none", framealpha=1.0, fontsize=7.6, loc="upper left", ncol=1)
    ax[1].set_ylim(0, 5)
    ax[1].set_ylabel(L("海からの遅れ (h)", "lag behind the sea (h)"))
    ax[1].set_title(L("(b) 遅れ", "(b) lag"), loc="left", fontsize=8.5)
    savefig(fig, "seaward.svg")


def tidal(t, v):
    """24.84 時間(太陰日)の移動平均を引いた、潮汐の成分"""
    ok = np.isfinite(v)
    tt = np.arange(t[0], t[-1], 1.0 / 96.0)
    x = np.interp(tt, t[ok], v[ok])
    c = np.concatenate([[0.0], np.cumsum(0.5 * (x[1:] + x[:-1]))]) / 96.0
    half = 0.5 * 2.0 * PERIOD["M2"] / 24.0
    out = np.full_like(x, np.nan)
    k = (tt >= tt[0] + half) & (tt <= tt[-1] - half)
    out[k] = x[k] - (np.interp(tt[k] + half, tt, c) - np.interp(tt[k] - half, tt, c)) / (2.0 * half)
    return tt, out


def fig_series(site):
    run = site[MAIN["winter"]]
    fig, ax = plt.subplots(4, 1, figsize=(9.2, 7.6), sharex=True, gridspec_kw={"hspace": 0.36})
    names = (("Wd", L("(a) 壁の海側、西", "(a) seaward of the wall, west")), ("Cd", L("(b) 壁の海側、中央", "(b) seaward of the wall, central")),
             ("Ed", L("(c) 壁の海側、東", "(c) seaward of the wall, east")), ("Eu", L("(d) 壁の内陸側、東(穴あき管が壁を貫く所)", "(d) inland of the wall, east (pierced by the pipe)")))
    for a, (w, name) in zip(ax, names):
        f, unit = (100.0, "cm") if w == "Eu" else (1.0, "m")
        t, v = tidal(*FEB[w])
        a.plot(t, f * v, color=C_OBS, lw=1.1, label=L("観測 ", "observed, ") + w)
        t, v = tidal(run["t"] - 28.0, run["level"][w])
        a.plot(t, f * v, color=C_PAIR[w[0]], lw=1.6, label=L("計算", "model"))
        a.set_ylabel(L("水位の変動 (%s)" % unit, "level (%s)" % unit))
        a.set_title(name, loc="left", fontsize=8.5)
        a.legend(loc="upper right", ncol=2, frameon=False, fontsize=7.8, bbox_to_anchor=(1.0, 1.3))
        a.set_ylim(*((-4, 4) if w == "Eu" else (-0.9, 0.9)))
        grid(a)
    february(ax[-1])
    savefig(fig, "series.svg")


def fig_ratio(strip, site, obs):
    fig, a = plt.subplots(figsize=(8.4, 5.3))
    kws = np.logspace(math.log10(3.2e-9), math.log10(5e-6), 200)
    a.axvspan(*DESIGN, color="#eeeeee", lw=0, zorder=0)
    a.text(math.sqrt(DESIGN[0] * DESIGN[1]), 62, L("通常の壁\n(文献・設計値)", "normal wall\n(literature,\ndesign)"), ha="center", va="top", color=C_NOTE, fontsize=7.5)
    bands = ((obs["winter"]["W"] + obs["winter"]["C"], C_PAIR["W"], L("観測: 西と中央、1〜4 月", "observed: west and central, Jan.–Apr.")),
             (obs["winter"]["E"], C_PAIR["E"], L("観測: 東、1〜4 月", "observed: east, Jan.–Apr.")), (obs["autumn"]["E"], C_PAIR["E"], L("観測: 東、9〜10 月", "observed: east, Sep.–Oct.")))
    for v, c, name in bands:
        a.axhspan(min(v), max(v), color=c, alpha=0.16, lw=0, zorder=1)
        x, ha = (4.8e-6, "right") if c == C_PAIR["W"] else (9.6e-10, "left")
        a.text(x, math.sqrt(min(v) * max(v)), name, ha=ha, va="center", color=C_TEXT, fontsize=7.5, zorder=6)
    for c, (calc, rows) in zip((C_RAMP[0], C_RAMP[2]), strip.items()):
        k = mi.STRIP_RUNS[calc]
        a.plot(kws, [100.0 * abs(thin_wall(k, q, "Ed")) for q in kws], color=c, lw=1.4, zorder=3)
        a.plot([r[1] for r in rows], [r[2] for r in rows], ls="none", marker="o", ms=6.5, color=c, mec="white", mew=0.8, zorder=4)
        a.text(kws[0] * 0.96, 100.0 * abs(thin_wall(k, kws[0], "Ed")), "K = " + power(k), color=C_TEXT, ha="right", va="center", fontsize=7.5)
    a.plot([], [], color=C_RAMP[2], lw=1.4, label=L("理論(一様に漏れる薄い壁)。K は帯水層の透水係数 (m/s)", "theory (uniformly leaky thin wall); K: aquifer (m/s)"))
    a.plot([], [], ls="none", marker="o", ms=6.5, color=C_RAMP[2], mec="white", label=L("ENCflow、帯の計算", "ENCflow, strip runs"))
    if MAIN["winter"] in site:
        s = site[MAIN["winter"]]
        v = [float(compare({"M2": at(s, u)}, {"M2": at(s, d)})[0]) for d, u in (PAIRS["W"], PAIRS["C"])]
        a.plot([mi.K_DESIGN] * 2, v, ls="none", marker="D", ms=6.5, color=C_PAIR["W"], mec="white", mew=0.8, zorder=5, label=L("ENCflow、平面の計算(西・中央)", "ENCflow, plan runs (west, central)"))
    a.set_xscale("log")
    a.set_yscale("log")
    a.set_xlim(9e-10, 5e-6)
    a.set_ylim(0.02, 70)
    a.yaxis.set_major_locator(FixedLocator([0.03, 0.1, 0.3, 1, 3, 10, 30]))
    a.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "%g" % v))
    a.yaxis.set_minor_formatter(NullFormatter())
    a.set_xlabel(L("止水壁の透水係数 (m/s)", "hydraulic conductivity of the wall (m/s)"))
    a.set_ylabel(L("壁を挟む M2 分潮の振幅の比 (%)", "M2 amplitude ratio across the wall (%)"))
    a.legend(loc="lower left", frameon=False, fontsize=7.8, bbox_to_anchor=(0.36, 0.0))
    grid(a)
    savefig(fig, "ratio.svg")


def fig_pipe(site, obs):
    fig, ax = plt.subplots(1, 2, figsize=(10.4, 4.2), gridspec_kw={"wspace": 0.24})
    seasons = {"winter": (C_RAMP[0], obs["winter"]["E"], [obs["feb"][1]], L("1〜4 月", "Jan.–Apr.")), "autumn": (C_RAMP[2], obs["autumn"]["E"], obs["autumn"]["lag"], L("9〜10 月", "Sep.–Oct."))}
    lags = [q for v in seasons.values() for q in v[2]]
    label = lambda a, text, xy, at: a.annotate(text, xy, at, color=C_TEXT, fontsize=7.8, va="center", arrowprops=dict(arrowstyle="-", color=C_OBS, lw=0.7, shrinkB=2))
    bar = lambda a, v: a.plot([0, 0], [min(v), max(v)], color=C_OBS, lw=5, solid_capstyle="round", zorder=4)
    for season, (c, ratio, _, name) in seasons.items():
        if MAIN[season] in site:
            s, r, q = site[MAIN[season]]["wall"]
            for a, v in zip(ax, (r, q)):
                a.plot(s, v, color=c, lw=1.5, marker="o", ms=5, mec="white", mew=0.6, zorder=3, label=L("計算、", "model, ") + name)
        bar(ax[0], ratio)
        label(ax[0], L("観測、", "observed, ") + name, (2, max(ratio)), (12, {"winter": 4.4, "autumn": 12.5}[season]))
    bar(ax[1], lags)
    label(ax[1], L("観測(2 つの期間)", "observed (both periods)"), (1, max(lags)), (4, 1.72))
    for a in ax:
        a.set_xlim(-125, 80)
        a.set_xlabel(L("穴あき管からの、壁に沿った距離 (m)(西が負)", "distance along the wall from the pipe (m) (west negative)"))
        grid(a)
    ax[0].set_yscale("log")
    ax[0].set_ylim(0.2, 20)
    ax[0].yaxis.set_major_locator(FixedLocator([0.2, 0.5, 1, 2, 5, 10, 20]))
    ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: "%g" % v))
    ax[0].yaxis.set_minor_formatter(NullFormatter())
    ax[0].set_ylabel(L("壁を挟む M2 分潮の振幅の比 (%)", "M2 amplitude ratio across the wall (%)"))
    ax[0].set_title(L("(a) 振幅の比", "(a) amplitude ratio"), loc="left", fontsize=8.5)
    ax[1].set_ylim(0, 3.5)
    ax[1].set_ylabel(L("内陸側の遅れ (h)", "lag of the inland side (h)"))
    ax[1].set_title(L("(b) 遅れ", "(b) lag"), loc="left", fontsize=8.5)
    ax[0].legend(frameon=False, fontsize=7.8, loc="upper left")
    savefig(fig, "pipe.svg")


def fig_map(site):
    run = site[MAIN["autumn"]]
    r = np.where(KIND == 0, np.nan, 100.0 * np.abs(run["field"]["M2"] / run["tide"]["M2"]))
    x, y = np.array(GRID["x"]), np.array(GRID["y"])
    fig, a = plt.subplots(figsize=(9.2, 5.6))
    cm = LinearSegmentedColormap.from_list("ratio", ["#f3f8fe", "#cce3fd", "#84b9f3", "#257de0", "#0e3d7e"])
    im = a.pcolormesh(x, y, np.maximum(r, 0.03), cmap=cm, norm=LogNorm(0.03, 100), shading="nearest", rasterized=True)
    for side, levels in ((2, [40, 60, 80]), (3, [0.1, 1])):
        cs = a.contour(x, y, np.where(KIND == side, r, np.nan), levels=levels, colors="white" if side == 2 else C_EDGE, linewidths=0.9)
        a.clabel(cs, fmt=lambda v: "%g %%" % v, fontsize=7.5, inline_spacing=2)
    draw_edges(a, edges(KIND, 2, 3), color=C_EDGE, lw=2.2)
    for p, n in GRID["pair"].items():
        fx, fy = GRID["faces"][n][4:]
        a.plot([fx], [fy], marker="o", ms=8, color=C_PAIR[p], mec="white", mew=1.0, zorder=5)
        a.text(fx - (85 if p == "E" else 12), fy + (14 if p == "E" else 22), L("%sの組" % PAIR_NAME[p], "%s pair" % PAIR_NAME[p]), ha="right", va="bottom", color=C_TEXT)
    frame(a)
    cb = fig.colorbar(im, ax=a, shrink=0.8, pad=0.02, ticks=[0.03, 0.1, 0.3, 1, 3, 10, 30, 100], format=FuncFormatter(lambda v, _: "%g" % v))
    cb.ax.yaxis.set_minor_formatter(NullFormatter())
    cb.set_label(L("海に対する M2 分潮の振幅の比 (%)", "M2 amplitude relative to the sea (%)"))
    savefig(fig, "map.webp")


def main():
    strip, site = strip_results(), site_results()
    obs = tables(strip, site)
    fig_setup()
    fig_obs()
    if strip:
        fig_ratio(strip, site, obs)
    if site:
        fig_seaward(site, obs)
        fig_pipe(site, obs)
    if MAIN["winter"] in site:
        fig_series(site)
    if MAIN["autumn"] in site:
        fig_map(site)


if __name__ == "__main__":
    main()
