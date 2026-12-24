#!/usr/bin/env python3
"""snowpack_snotel: 計算した積雪水量と観測の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  stations.svg     33 の観測所の位置と標高、冬の気温と積雪の多さ
  season.svg       33 の観測所すべての、積雪水量の季節変化(10 年の平均)
  years.svg        3 つの観測所の 10 年(閾値 2 ℃ の計算の NSE が最大・中央・最小の観測所)
  peak_meltout.svg 年最大の積雪水量と、雪が消える日(観測所 × 年の 330 組)
  factors.svg      観測から求めた度日係数の季節変化と、降水のうち雪として積もった割合
  tradeoff.svg     係数を変えたときの、積雪の多さと融ける速さ

指標の定義(数表と README):
  積雪水量   その日の 0 時の値(観測は SNOTEL の日の始まりの値、計算は Sw)
  NSE        1 − Σ(計算 − 観測)² ÷ Σ(観測 − 観測の平均)²。観測所ごとに、10 水年のすべての日から求める。1 が完全な一致
  年最大     水年の中の積雪水量の最大。観測所ごとに、計算と観測の 10 年の平均の比にする
  消雪日     年最大の日より後で、積雪水量が MELTED 以下になる最初の日。なければ水年の終わり
  7 日の融雪  7 日の間の積雪水量の減りの、年の最大。観測所ごとに、計算と観測の 10 年の平均の比にする
  度日係数   降水がなく、積雪水量が SWE_MIN 以上で、日平均気温が 0 ℃ より高い日の、Σ(積雪水量の減り) ÷ Σ(気温)
  積もった割合 降水量が P_MIN 以上の日の、Σ(積雪水量の増え) ÷ Σ(降水量)
終わった計算の結果だけを扱う(Sw0366 がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import datetime
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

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


def L(ja, en):
    return en if EN else ja


# 色: 観測 = 黒、既定のまま = 青、閾値 2 ℃ = 橙。標高の区分は青・橙・緑(記号の形でも区別)
C_OBS, C_NOTE, C_GRID, C_LIGHT = "#191919", "#555555", "#dddddd", "#a8a8a8"
C_CASE = {"base": "#257de0", "tm2": "#f47230"}
CLASS = {"low": ("v", "#f47230", L("低い観測所", "low")), "mid": ("o", "#00a47c", L("中ほどの高さの観測所", "middle")),
         "high": ("^", "#257de0", L("高い観測所", "high"))}
NAME = {"base": L("計算(既定のまま)", "computed (defaults)"),
        "tm2": L("計算(融雪の閾値 2 ℃)", "computed (melt threshold 2 °C)")}

MELTED = 2.6                     # 雪が消えたとみなす積雪水量 (mm)。観測の刻みは 0.1 インチ = 2.54 mm
SWE_MIN = 50.0                   # 度日係数を求める日の、積雪水量の下限 (mm)
P_MIN = 5.0                      # 積もった割合を求める日の、降水量の下限 (mm)
FIRST, LAST = slice(0, 5), slice(5, 10)            # 2009〜2013 水年、2014〜2018 水年
WEST = ("614", "1104")           # カスケード山脈の西側の低い 2 つの観測所(Marion Forks・Pepper Creek。冬の気温が 0 ℃ 前後で、降水が多い)
FT = 0.3048

STN = mi.stations()
NS, NY = len(STN), len(mi.YEARS)
SWE, PREC, TEMP, _ = mi.observed()
P0, T0 = np.nan_to_num(PREC), np.nan_to_num(TEMP)
MONTH = np.array([[(datetime.date(y - 1, 10, 1) + datetime.timedelta(k)).month for y in mi.YEARS] for k in range(mi.NDAY)])
IS_WEST = np.array([s["station"] in WEST for s in STN])
ELEV = np.array([FT * float(s["elevation_ft"]) for s in STN])


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:
        fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 計算の結果と指標
def finished(case):
    return os.path.isfile(os.path.join(HERE, "result_" + case, f"Sw{mi.NDAY:04d}.bil"))


_SW = {}


def computed(case):
    """計算の積雪水量 (mm) を (366 日, 水年, 観測所) の配列で返す。平年の 366 日目は NaN"""
    if case not in _SW:
        d = os.path.join(HERE, "result_" + case)
        a = np.stack([np.fromfile(os.path.join(d, f"Sw{k:04d}.bil"), "<f4").reshape(NY, NS) for k in range(mi.NDAY)])
        _SW[case] = np.where(np.isnan(SWE), np.nan, a.astype(float))
    return _SW[case]


def nse(a, years=slice(None)):
    m, o = a[:, years].reshape(-1, NS), SWE[:, years].reshape(-1, NS)
    return 1.0 - np.nansum((m - o) ** 2, axis=0) / np.nansum((o - np.nanmean(o, axis=0)) ** 2, axis=0)


def peak(a):
    return np.nanmax(a, axis=0)


def peak_day(a):
    return np.nanargmax(a, axis=0)


def meltout(a):
    """消雪日(水年の始まりからの日数)"""
    n = (~np.isnan(a)).sum(axis=0)
    after = np.arange(a.shape[0])[:, None, None] >= peak_day(a)
    gone = after & (a <= MELTED)                       # NaN との比較は False
    return np.where(gone.any(axis=0), gone.argmax(axis=0), n)


def melt7(a):
    return np.nanmax(a[:-7] - a[7:], axis=0)


def ratio(f, a, years=slice(None)):
    """指標 f の、計算と観測の、年の平均の比(観測所ごと)"""
    return f(a)[years].mean(axis=0) / f(SWE)[years].mean(axis=0)


def shift(a, years=slice(None)):
    """消雪日の差 (日。計算 − 観測。水年 × 観測所)"""
    return (meltout(a) - meltout(SWE))[years]


def parameters(case):
    """ケースの (全部雪の気温, 全部雨の気温, 融雪の閾値, 度日係数)"""
    s = mi.settings(case)[0]
    return tuple(float(s.get(k, v)) for k, v in (("snow_t_snow", 0.0), ("snow_t_rain", 2.0), ("snow_t_melt", 0.0), ("snow_ddf", 4.0)))


def rain_share(case, temp):
    ts, tr, _, _ = parameters(case)
    return np.clip((temp - ts) / (tr - ts), 0.0, 1.0)


def daily_solution(case):
    """同じ式を 1 日 1 ステップで解いた積雪水量(ENCflow の計算の確かめ)"""
    _, _, tm, ddf = parameters(case)
    p = mi.adjusted(SWE, PREC) if mi.settings(case)[1] == "input_adj" else PREC
    snow = np.nan_to_num(p) * (1.0 - rain_share(case, T0))
    s, out = SWE[0].copy(), np.zeros_like(SWE)
    for k in range(mi.NDAY):
        out[k] = s
        s = np.maximum(s + snow[k] - ddf * np.maximum(T0[k] - tm, 0.0), 0.0)
    return np.where(np.isnan(SWE), np.nan, out)


# ---------------------------------------------------------------- 観測の解析
DROP = np.full_like(SWE, np.nan)                        # その日の積雪水量の減り (mm。負なら増え)
DROP[:-1] = SWE[:-1] - SWE[1:]
MELTDAY = (PREC == 0.0) & (SWE >= SWE_MIN) & ~np.isnan(DROP) & (T0 > 0.0)
WETDAY = (P0 >= P_MIN) & ~np.isnan(DROP)


def winter_temperature():
    """観測所ごとの 12〜2 月の平均気温 (℃)"""
    return np.array([np.nanmean(TEMP[:, :, k][np.isin(MONTH, (12, 1, 2))]) for k in range(NS)])


def factor(sel):
    """選んだ日の度日係数 (mm/℃/日)"""
    return DROP[sel].sum() / T0[sel].sum()


def factor_model(case, sel):
    """同じ日に、計算の式が与える融雪量 ÷ 気温(閾値があるときの、見かけの度日係数)"""
    _, _, tm, ddf = parameters(case)
    return ddf * np.maximum(T0[sel] - tm, 0.0).sum() / T0[sel].sum()


def month_factor(m, nmin=20):
    """月 m の度日係数: 全観測所の日を合わせた値と、観測所ごとの値の並び(日数が nmin 以上の観測所)"""
    sel = MELTDAY & (MONTH == m)[:, :, None]
    each = [factor(sel & (np.arange(NS) == k)) for k in range(NS) if sel[:, :, k].sum() >= nmin]
    return sel, factor(sel), np.array(each)


def stored_share(stations, t0):
    """日平均気温が t0〜t0+1 ℃ の日の、降水量のうち積もった割合と日数"""
    sel = WETDAY & stations[None, None, :] & (T0 >= t0) & (T0 < t0 + 1.0)
    return (np.maximum(-DROP[sel], 0.0).sum() / P0[sel].sum() if sel.any() else np.nan), int(sel.sum())


def half_temperature(stations):
    """積もった割合が 0.5 になる日平均気温(1 ℃ ごとの割合を直線でつなぐ)"""
    t = np.arange(-6, 6)
    v = np.array([stored_share(stations, float(b))[0] for b in t])
    k = np.flatnonzero((v[:-1] >= 0.5) & (v[1:] < 0.5))[-1]
    return t[k] + 0.5 + (v[k] - 0.5) / (v[k] - v[k + 1])


def budget(case):
    """10 月 1 日から観測の最大の日までの、降水量・雨とみなした量・融けた量・計算の積雪。全部の観測所と年の合計の、観測の最大の
    合計に対する比(初めの積雪は 0.01 以下なので、降水量 = 雨 + 融けた量 + 積雪)"""
    i = peak_day(SWE)
    acc = np.cumsum(P0, axis=0)
    rain = np.cumsum(P0 * rain_share(case, T0), axis=0)
    j, k = np.meshgrid(range(NY), range(NS), indexing="ij")
    pr, ra, sw = acc[np.maximum(i - 1, 0), j, k], rain[np.maximum(i - 1, 0), j, k], computed(case)[i, j, k]
    return [v.sum() / SWE[i, j, k].sum() for v in (pr, ra, SWE[0] + pr - ra - sw, sw, SWE[0])]


# ---------------------------------------------------------------- 数表
def label(k):
    return f"{STN[k]['state']} {STN[k]['class']:4s} {STN[k]['name']}"


def tables():
    cases = [c for c in mi.CASES + mi.SENS if finished(c)]
    print(f"== {NS} stations x {NY} water years: summary of the cases. NSE: median over the stations; peak and 7-day melt: "
          "median ratio computed/observed; melt-out: computed - observed (days)")
    print(f"{'case':10s} {'NSE':>5s} {'09-13':>6s} {'14-18':>6s} {'>0.8':>5s} {'<0.5':>5s} {'<0':>3s} {'peak':>5s} {'(quartiles)':>12s} "
          f"{'peak day':>8s} {'melt-out':>8s} {'mean|.|':>8s} {'7-day melt':>10s} {'r of peaks':>10s}")
    for c in cases:
        a = computed(c)
        n, p, s = nse(a), ratio(peak, a), shift(a)
        r = [np.corrcoef(peak(a)[:, k], peak(SWE)[:, k])[0, 1] for k in range(NS)]
        print(f"{c:10s} {np.median(n):5.2f} {np.median(nse(a, FIRST)):6.2f} {np.median(nse(a, LAST)):6.2f} {(n > 0.8).sum():5d} "
              f"{(n < 0.5).sum():5d} {(n < 0.0).sum():3d} {np.median(p):5.2f} {np.percentile(p, 25):6.2f}-{np.percentile(p, 75):.2f} "
              f"{np.median(peak_day(a) - peak_day(SWE)):+8.0f} {np.median(s):+8.0f} {np.abs(s).mean():8.1f} "
              f"{np.median(ratio(melt7, a)):10.2f} {np.median(r):10.2f}")
    print()
    print("== The 2 stations west of the Cascade crest: NSE, peak ratio, melt-out difference (days, 10-year mean) at each; median NSE of the others")
    for c in cases:
        a = computed(c)
        print(f"{c:10s} " + "   ".join(f"{STN[k]['name']} {nse(a)[k]:5.2f} {ratio(peak, a)[k]:.2f} {shift(a)[:, k].mean():+3.0f}"
                                       for k in np.flatnonzero(IS_WEST)) + f"   others {np.median(nse(a)[~IS_WEST]):.2f}")
    print()
    print("== The same, separately for the water years 2009-2013 and 2014-2018")
    for c in cases:
        a = computed(c)
        print(f"{c:10s} " + "   ".join(
            f"{t}: NSE {np.median(nse(a, y)):.2f} peak {np.median(ratio(peak, a, y)):.2f} melt-out {np.median(shift(a, y)):+3.0f} "
            f"mean|.| {np.abs(shift(a, y)).mean():4.1f} 7-day melt {np.median(ratio(melt7, a, y)):.2f}"
            for t, y in (("09-13", FIRST), ("14-18", LAST))))
    print()
    print("== Mean size of the melt-out difference (days) by the observed peak of the year (mm)")
    top = peak(SWE)
    for c in [c for c in ("base", "tm2") if c in cases]:
        s = np.abs(shift(computed(c)))
        print(f"{c:10s} " + "   ".join(f"{t}: {s[k].mean():.1f} ({k.sum()} station-years)" for t, k in (
            ("< 300", top < 300.0), ("300-500", (top >= 300.0) & (top < 500.0)), (">= 500", top >= 500.0))))
    print()
    for t, cs in (("degree-day factor", ("ddf15", "ddf20", "ddf25", "ddf30", "base", "ddf50")),
                  ("melt threshold", ("base", "tm1", "tm2", "tm3", "tm4"))):
        if all(c in cases for c in cs):
            best = np.array([nse(computed(c), FIRST) for c in cs]).argmax(axis=0)
            late = np.array([nse(computed(c), LAST) for c in cs])[best, np.arange(NS)]
            print(f"{t} chosen for each station on 2009-2013 (stations per value: "
                  + " ".join(f"{c} {(best == i).sum()}" for i, c in enumerate(cs)) + f"): median NSE in 2014-2018 {np.median(late):.2f}")
    print()
    print("== ENCflow against the same equations solved with one step per day: largest difference and RMS (mm)")
    for c in cases:
        d = computed(c) - daily_solution(c)
        print(f"{c:10s} {np.nanmax(np.abs(d)):6.2f} {np.sqrt(np.nanmean(d ** 2)):6.3f}")
    print()
    print("== From 1 October to the day of the observed peak: totals over all station-years, relative to the observed peaks")
    for c in [c for c in ("base", "tm2") if c in cases]:
        print(f"{c:10s} " + "  ".join(f"{t} {v:.3f}" for t, v in zip(
            ("precipitation", "taken as rain", "melted", "computed snow", "(snow on 1 October)"), budget(c))))
    acc = np.cumsum(P0, axis=0)
    i = peak_day(SWE)
    pr = np.take_along_axis(acc, np.maximum(i - 1, 0)[None], axis=0)[0]
    more = peak(SWE) > SWE[0] + pr
    adj = np.nan_to_num(mi.adjusted(SWE, PREC))
    print(f"precipitation raised to the increase of the snow (input_adj): {100.0 * (adj.sum() / P0.sum() - 1.0):.1f} % more in total")
    print(f"observed peak larger than the precipitation measured until then: {more.sum()} of {more.size} station-years, "
          f"at {more.any(axis=0).sum()} stations")
    print()
    print(f"== Degree-day factor from the observations (mm/degC/day): dry days with at least {SWE_MIN:g} mm of snow and T > 0")
    print("month   days  all days together  median of the stations (quartiles, number)   apparent factor on the same days: "
          + "  ".join(c for c in ("base", "tm2", "ddf20") if c in cases))
    for m in (11, 12, 1, 2, 3, 4, 5, 6, 7):
        sel, v, e = month_factor(m)
        q = f"{np.median(e):5.2f} ({np.percentile(e, 25):.2f}-{np.percentile(e, 75):.2f}, {len(e)})" if len(e) >= 5 else "    -"
        print(f"{m:4d} {sel.sum():7d} {v:12.2f} {q:>34s}            "
              + "  ".join(f"{factor_model(c, sel):.2f}" for c in ("base", "tm2", "ddf20") if c in cases))
    for t, st in (("W Cascades", IS_WEST), ("others", ~IS_WEST)):
        print(f"{t:12s} " + "  ".join(
            f"{w} {factor(MELTDAY & np.isin(MONTH, ms)[:, :, None] & st[None, None, :]):.2f}"
            for w, ms in (("Dec-Feb", (12, 1, 2)), ("Mar", (3,)), ("Apr", (4,)), ("May-Jul", (5, 6, 7)))))
    print()
    print(f"== Share of the precipitation that was added to the snow, by daily mean temperature (days with at least {P_MIN:g} mm)")
    print("T (degC)     " + " ".join(f"{t:+3d}..{t + 1:+d}" for t in range(-6, 6)))
    for t, st in (("others", ~IS_WEST), ("W Cascades", IS_WEST)):
        v = [stored_share(st, float(b)) for b in range(-6, 6)]
        print(f"{t:12s} " + " ".join(f"{s:7.2f}" if n >= 10 else f"{'-':>7s}" for s, n in v) + "   days " + " ".join(str(n) for _, n in v))
    print("half of it is stored at (degC): others " + f"{half_temperature(~IS_WEST):.2f}, W Cascades {half_temperature(IS_WEST):.2f}")
    print("default      " + " ".join(f"{1.0 - np.clip((b + 0.5) / 2.0, 0.0, 1.0):7.2f}" for b in range(-6, 6)))
    print()
    if not all(c in cases for c in ("base", "tm2")):
        return
    a, b = computed("base"), computed("tm2")
    win, wet = winter_temperature(), [P0[:, :, k][np.isin(MONTH, (12, 1, 2))].sum() / NY for k in range(NS)]
    print("== Stations: elevation (m), temperature (degC) and precipitation (mm) of December-February, observed peak (mm, "
          "10-year mean); defaults | threshold 2 degC: peak ratio, melt-out difference (days, 10-year mean), 7-day melt ratio, NSE | observed peak / "
          "precipitation until then | observed degree-day factor in Mar-Apr and May-Jul (at least 15 days)"
          + (" | NSE with the precipitation raised (tm2_adj)" if "tm2_adj" in cases else ""))
    st = np.arange(NS)
    for k in range(NS):
        f = [MELTDAY & np.isin(MONTH, ms)[:, :, None] & (st == k) for ms in ((3, 4), (5, 6, 7))]
        print(f"{label(k):28s} {ELEV[k]:5.0f} {win[k]:+6.1f} {wet[k]:5.0f} {peak(SWE)[:, k].mean():6.0f} "
              + " | ".join(f"{ratio(peak, x)[k]:5.2f} {shift(x)[:, k].mean():+4.0f} {ratio(melt7, x)[k]:5.2f} {nse(x)[k]:6.2f}" for x in (a, b))
              + f" | {peak(SWE)[:, k].sum() / (SWE[0] + pr)[:, k].sum():5.2f} | "
              + " ".join(f"{factor(s):5.2f}" if s.sum() >= 15 else "    -" for s in f)
              + (f" | {nse(computed('tm2_adj'))[k]:5.2f}" if "tm2_adj" in cases else ""))
    d = nse(b) - nse(a)
    print(f"NSE better with the threshold of 2 degC at {(d > 0).sum()} stations, worse at {(d <= 0).sum()}")
    print()


# ---------------------------------------------------------------- 図
def style(ax):
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def month_axis(ax, step=3):
    """横軸を、水年の始まりからの日数に、月の初めの目盛りで付ける"""
    d0 = datetime.date(2008, 10, 1)
    first = [datetime.date(2008 + (m < 10), m, 1) for m in (10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8, 9)][::step]
    ax.set_xticks([(d - d0).days for d in first])
    ax.set_xticklabels([L(f"{d.month}月", d.strftime("%b")) for d in first])
    ax.set_xlim(0, 365)


def fig_stations():
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9.4, 4.4), gridspec_kw=dict(width_ratios=(1.15, 1.0), wspace=0.24))
    lon, lat = (np.array([float(s[c]) for s in STN]) for c in ("lon", "lat"))
    win = winter_temperature()
    top = peak(SWE).mean(axis=0)
    for c, (mk, col, name) in CLASS.items():
        s = np.array([x["class"] == c for x in STN])
        t = L(f"州の中で{name}({ELEV[s].min():.0f}〜{ELEV[s].max():.0f} m)",
              f"{name} in its state ({ELEV[s].min():.0f}–{ELEV[s].max():.0f} m)")
        ax.plot(lon[s], lat[s], mk, color=col, ms=6.5, mec="white", mew=0.7, ls="none", label=t)
        bx.plot(win[s], top[s], mk, color=col, ms=7, mec="white", mew=0.8, ls="none", label=t)
    near = {"Hagans Meadow": (-15, 1), "Spratt Creek": (6, -1), "Leavitt Lake": (6, -5), "Whiskey Creek": (6, -7),
            "Carrot Basin": (-15, 3), "Vacas Locas": (-18, 1)}                   # 隣と重なる文字の位置
    for k, s in enumerate(STN):
        ax.annotate(s["state"], (lon[k], lat[k]), near.get(s["name"], (5, 2)), textcoords="offset points", fontsize=7, color=C_NOTE)
    ax.set_aspect(1.0 / np.cos(np.radians(41.0)))
    ax.set_xlabel(L("経度(°)", "longitude (°)"))
    ax.set_ylabel(L("緯度(°)", "latitude (°)"))
    ax.set_title(L("(a) 観測所の位置(文字は州の略号)", "(a) stations (letters: state)"), fontsize=9, loc="left")
    for k, s in enumerate(STN):
        if s["name"] in ("Leavitt Lake", "Marion Forks", "Pepper Creek"):
            x, y, ha = {"L": (-3.4, 1470.0, "right"), "M": (-0.6, 213.0, "right"), "P": (0.55, 210.0, "left")}[s["name"][0]]
            bx.annotate(s["name"], (win[k], top[k]), (x, y), fontsize=7.5, color=C_NOTE, ha=ha, va="center",
                        arrowprops=None if s["name"][0] == "L" else dict(arrowstyle="-", color=C_NOTE, lw=0.6, shrinkA=1, shrinkB=4))
    bx.set_yscale("log")
    bx.set_yticks([100, 200, 500, 1000, 2000])
    bx.set_yticklabels(["100", "200", "500", "1000", "2000"])
    bx.set_ylim(80, 2000)
    bx.set_xlim(-10.6, 3.4)
    bx.minorticks_off()
    bx.set_xlabel(L("12〜2 月の平均気温(℃)", "mean temperature of December–February (°C)"))
    bx.set_ylabel(L("年最大の積雪水量の 10 年平均(mm)", "annual maximum of the snow water, 10-year mean (mm)"))
    bx.set_title(L("(b) 冬の気温と積雪の多さ(観測)", "(b) winter temperature and amount of snow (observed)"), fontsize=9, loc="left")
    for x in (ax, bx):
        style(x)
    fig.legend(*ax.get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.06))
    savefig(fig, "stations.svg")


def fig_season():
    cs = [c for c in ("base", "tm2") if finished(c)]
    fig, axs = plt.subplots(5, 7, figsize=(11.4, 8.6), sharex=True)
    d = np.arange(0, 365, 4)                         # 4 日おき(図の大きさを抑える)
    for k, ax in enumerate(axs.flat):
        if k >= NS:
            ax.set_axis_off()
            continue
        style(ax)
        ax.plot(d, SWE[:365, :, k].mean(axis=1)[d], color=C_OBS, lw=1.6)
        for c in cs:
            ax.plot(d, computed(c)[:365, :, k].mean(axis=1)[d], color=C_CASE[c], lw=1.4)
        month_axis(ax)
        ax.set_ylim(0, None)
        ax.tick_params(labelsize=7, length=2)
        ax.set_title(f"{STN[k]['state']} {STN[k]['name']}\n{ELEV[k]:.0f} m{L('、', ', ')}NSE " + " → ".join(f"{nse(computed(c))[k]:.2f}" for c in cs),
                     fontsize=L(7.5, 7.0), loc="left", pad=3)
    for ax in axs[4]:
        ax.tick_params(labelbottom=True)
    for ax in axs[3, 5:]:                            # 最下段が空の列は、1 つ上の段に目盛りの文字を付ける
        ax.tick_params(labelbottom=True)
    h = [plt.Line2D([], [], color=C_OBS, lw=1.8)] + [plt.Line2D([], [], color=C_CASE[c], lw=1.6) for c in cs]
    axs[4, 5].legend(h, [L("観測", "observed")] + [NAME[c] for c in cs], loc="center left", frameon=False, fontsize=8.5,
                     bbox_to_anchor=(0.0, 0.45))
    fig.supylabel(L("積雪水量(mm。10 年の平均)", "snow water equivalent (mm, 10-year mean)"), fontsize=9, x=0.0)
    fig.subplots_adjust(left=0.045, right=0.99, top=0.955, bottom=0.03, wspace=0.42, hspace=0.36)
    savefig(fig, "season.svg")


def fig_years():
    cs = [c for c in ("base", "tm2") if finished(c)]
    order = np.argsort(nse(computed(cs[-1])))
    pick = [(order[-1], L("最も合う", "best")), (order[NS // 2], L("中央", "median")), (order[0], L("最も合わない", "worst"))]
    fig, axs = plt.subplots(3, 1, figsize=(9.6, 6.6), sharex=True)
    n = (~np.isnan(SWE[:, :, 0])).sum(axis=0)
    x0 = np.r_[0, np.cumsum(n)]
    for ax, (k, t) in zip(axs, pick):
        style(ax)
        x = np.concatenate([x0[j] + np.arange(0, n[j], 3) for j in range(NY)])
        for a, col, lw in [(SWE, C_OBS, 1.6)] + [(computed(c), C_CASE[c], 1.2) for c in cs]:
            ax.plot(x, np.concatenate([a[:n[j]:3, j, k] for j in range(NY)]), color=col, lw=lw)
        ax.set_ylim(0, None)
        ax.set_title(f"{STN[k]['state']} {STN[k]['name']}, {ELEV[k]:.0f} m ({t}{L('。', '; ')}NSE "
                     + " → ".join(f"{nse(computed(c))[k]:.2f}" for c in cs) + ")", fontsize=9, loc="left")
    axs[1].set_ylabel(L("積雪水量(mm)", "snow water equivalent (mm)"))
    axs[2].set_xticks(x0[:-1])
    axs[2].set_xticklabels([L(f"{y - 1}年\n10月", f"Oct\n{y - 1}") for y in mi.YEARS])
    axs[2].set_xlim(0, x0[-1])
    h = [plt.Line2D([], [], color=C_OBS, lw=1.8)] + [plt.Line2D([], [], color=C_CASE[c], lw=1.6) for c in cs]
    fig.legend(h, [L("観測", "observed")] + [NAME[c] for c in cs], loc="lower center", ncol=3, frameon=False, fontsize=8.5,
               bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    savefig(fig, "years.svg")


def fig_peak():
    cs = [c for c in ("base", "tm2") if finished(c)]
    fig, axs = plt.subplots(2, len(cs), figsize=(4.3 * len(cs), 8.2), squeeze=False)
    for i, c in enumerate(cs):
        a = computed(c)
        for ax, f, hi in ((axs[0, i], peak, 2600.0), (axs[1, i], meltout, 366.0)):
            style(ax)
            o, m = f(SWE), f(a)
            for sel, mk, kw in ((~IS_WEST, "o", dict(mfc=C_CASE[c], mec="white", mew=0.4, ms=4.6)),
                                (IS_WEST, "s", dict(mfc="none", mec=C_OBS, mew=0.9, ms=4.6))):
                ax.plot(o[:, sel].ravel(), m[:, sel].ravel(), mk, ls="none", **kw)
            ax.set_aspect("equal")
            if f is peak:
                ax.set_xscale("log")
                ax.set_yscale("log")
                for s in ("x", "y"):
                    getattr(ax, f"set_{s}ticks")([10, 20, 50, 100, 200, 500, 1000, 2000])
                    getattr(ax, f"set_{s}ticklabels")(["10", "20", "50", "100", "200", "500", "1000", "2000"])
                    getattr(ax, f"set_{s}lim")(9, hi)
                ax.minorticks_off()
                ax.set_title(NAME[c], fontsize=9.5, loc="left")
                ax.set_xlabel(L("観測の年最大の積雪水量(mm)", "observed annual maximum (mm)"))
                ax.set_ylabel(L("計算(mm)", "computed (mm)"))
                ax.plot([9, hi], [9, hi], color=C_NOTE, lw=1.0, ls=(0, (6, 4)), zorder=1)
            else:
                d0 = datetime.date(2009, 10, 1)
                ms = [datetime.date(2009 + (m < 10), m, 1) for m in (10, 12, 2, 4, 6, 8)]
                for s in ("x", "y"):
                    getattr(ax, f"set_{s}ticks")([(d - d0).days for d in ms])
                    getattr(ax, f"set_{s}ticklabels")([L(f"{d.month}月", d.strftime("%b")) for d in ms])
                    getattr(ax, f"set_{s}lim")(0, 366)
                ax.set_xlabel(L("観測の、雪が消えた日", "observed day of melt-out"))
                ax.set_ylabel(L("計算の、雪が消えた日", "computed day of melt-out"))
                ax.plot([0, 366], [0, 366], color=C_NOTE, lw=1.0, ls=(0, (6, 4)), zorder=1)
    h = [plt.Line2D([], [], marker="o", ls="none", mfc=C_LIGHT, mec="white", ms=6),
         plt.Line2D([], [], marker="s", ls="none", mfc="none", mec=C_OBS, ms=5.5),
         plt.Line2D([], [], color=C_NOTE, lw=1.0, ls=(0, (6, 4)))]
    fig.legend(h, [L("31 の観測所 × 10 年", "31 stations × 10 years"),
                   L("カスケード山脈の西側の 2 か所(Marion Forks・Pepper Creek)", "2 stations west of the Cascade crest (Marion Forks, Pepper Creek)"),
                   L("計算 = 観測", "computed = observed")],
               loc="lower center", ncol=3, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.015))
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    savefig(fig, "peak_meltout.svg")


def fig_factors():
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9.6, 4.0), gridspec_kw=dict(wspace=0.22))
    ms = (11, 12, 1, 2, 3, 4, 5, 6, 7)
    x = np.arange(len(ms))
    res = [month_factor(m) for m in ms]
    for i, (_, _, e) in enumerate(res):
        if len(e) >= 5:
            q = np.percentile(e, (25, 50, 75))
            ax.plot([i, i], [q[0], q[2]], color=C_LIGHT, lw=7, solid_capstyle="butt", zorder=2,
                    label=L("観測: 観測所ごとの値(中央の半分の範囲)", "observed: middle half of the stations") if i == 0 else None)
    ax.plot(x, [v for _, v, _ in res], "-o", color=C_OBS, lw=1.6, ms=6, mec="white", mew=1.0, zorder=3,
            label=L("観測: 全部の日を合わせた値", "observed: all days together"))
    for c, t in (("base", L("計算: 既定のまま(4 で一定)", "computed: defaults (constant 4)")),
                 ("tm2", L("計算: 閾値 2 ℃(見かけの値)", "computed: threshold 2 °C (apparent value)"))):
        ax.plot(x, [factor_model(c, s) for s, _, _ in res], color=C_CASE[c], lw=1.8, zorder=2, label=t)
    ax.set_xticks(x)
    ax.set_xticklabels([L(f"{m}月", datetime.date(2009, m, 1).strftime("%b")) for m in ms])
    ax.set_ylim(-0.3, 6.2)
    ax.set_ylabel(L("度日係数(mm/℃/日)", "degree-day factor (mm/°C/day)"))
    ax.set_title(L("(a) 気温 1 ℃ 当たりの 1 日の融雪量", "(a) melt per day and per degree above 0 °C"), fontsize=9, loc="left")
    ax.legend(loc="upper left", frameon=False, fontsize=7.8)
    t = np.arange(-6, 6)
    bx.plot([-6, 0, 2, 6], [1, 1, 0, 0], color=C_CASE["base"], lw=1.8)
    for st, mk, kw in ((~IS_WEST, "o", dict(color=C_OBS, mfc=C_OBS, mec="white", mew=1.0)),
                       (IS_WEST, "s", dict(color=C_NOTE, mfc="white", mec=C_OBS, mew=1.0))):
        v = [stored_share(st, float(b)) for b in t]
        ok = np.array([n >= 10 for _, n in v])
        bx.plot((t + 0.5)[ok], np.array([s for s, _ in v])[ok], "-" + mk, lw=1.4, ms=6, zorder=3, **kw)
    for x, y, ha, name in ((L(2.75, 2.35), L(0.29, 0.33), "left", L("観測(31 の観測所)", "observed (31 stations)")),
                           (-0.45, 0.40, "right", L("観測(カスケード山脈の\n西側の 2 か所)", "observed (2 stations west\nof the Cascade crest)")),
                           (0.4, 0.97, "left", L("計算(雪とみなす割合。既定)", "computed (taken as snow)"))):
        bx.text(x, y, name, ha=ha, va="center", fontsize=7.8, color=C_OBS)
    bx.set_xlim(-6, 6)
    bx.set_ylim(-0.03, 1.12)
    bx.set_xlabel(L("日平均気温(℃)", "daily mean temperature (°C)"))
    bx.set_ylabel(L("降水量のうち雪として積もった割合", "share of the precipitation added to the snow"))
    bx.set_title(L("(b) 雨と雪の分かれ方", "(b) rain or snow"), fontsize=9, loc="left")
    style(ax)
    style(bx)
    savefig(fig, "factors.svg")


def fig_tradeoff():
    fig, ax = plt.subplots(figsize=(6.2, 4.3))
    style(ax)
    for cs, key, col, t in ((("ddf15", "ddf20", "ddf25", "ddf30", "base", "ddf50"), 3, C_CASE["base"],
                             L("度日係数を変える(融雪の閾値 0 ℃)", "varying the degree-day factor (threshold 0 °C)")),
                            (("base", "tm1", "tm2", "tm3", "tm4"), 2, C_CASE["tm2"],
                             L("融雪の閾値を変える(度日係数 4)", "varying the melt threshold (factor 4)"))):
        cs = [c for c in cs if finished(c)]
        x, y = ([np.median(ratio(f, computed(c))) for c in cs] for f in (melt7, peak))
        ax.plot(x, y, "-o", color=col, lw=1.6, ms=7, mec="white", mew=1.2, label=t, zorder=3 if key == 3 else 2)
        for c, u, v in zip(cs, x, y):
            if c == "base":
                continue
            p = parameters(c)[key]
            off = ((-7, 3) if p <= 2.0 else (7, -9)) if key == 2 else (-10, -3) if c == "ddf50" else (0, -13)
            ax.annotate(f"{p:g}" + (L(" ℃", " °C") if key == 2 else ""), (u, v), off, textcoords="offset points", fontsize=7.8,
                        color=C_NOTE, ha="center" if key == 3 else "right" if p <= 2.0 else "left")
    b = [np.median(ratio(f, computed("base"))) for f in (melt7, peak)]
    ax.annotate(L("既定(4、0 ℃)", "defaults (4, 0 °C)"), b, (9, -5), textcoords="offset points", fontsize=8, color=C_NOTE)
    ax.axhline(1.0, color=C_NOTE, lw=1.0, ls=(0, (6, 4)), zorder=1)
    ax.axvline(1.0, color=C_NOTE, lw=1.0, ls=(0, (6, 4)), zorder=1)
    ax.annotate(L("観測", "observed"), (1.0, 1.0), (-5, 5), textcoords="offset points", fontsize=8, color=C_NOTE, ha="right")
    ax.set_xlim(0.62, 1.12)
    ax.set_ylim(0.6, 1.12)
    ax.set_xlabel(L("最も速く融ける 7 日の融雪量(計算 ÷ 観測)", "largest 7-day melt (computed / observed)"))
    ax.set_ylabel(L("年最大の積雪水量(計算 ÷ 観測)", "annual maximum of the snow water (computed / observed)"))
    ax.legend(loc="upper left", frameon=False, fontsize=8, bbox_to_anchor=(0.0, 0.95))
    savefig(fig, "tradeoff.svg")


def main():
    tables()
    fig_stations()
    if finished("base"):
        fig_season()
        fig_years()
        fig_peak()
        fig_factors()
        fig_tradeoff()
    print("figures: " + os.path.relpath(FIGS, HERE))


if __name__ == "__main__":
    main()
