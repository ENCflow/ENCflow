#!/usr/bin/env python3
"""pumping_test: 計算と実測の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg      3 つの試験の帯水層・井戸・観測井の断面
  profile.svg    揚水の終わりの、井戸からの距離と地下水位の低下
  time.svg       揚水中の地下水位の低下の時間変化
  ratio.svg      計算 ÷ 実測の時間変化(全部の観測井)
  recovery.svg   Grand Island: 揚水を止めた後の回復と、有効間隙率の感度
  grid.svg       Grand Island: 格子幅の影響(理論解との比べ)

量の定義(数表と README):
  s        地下水位の低下 (m)。計算では、初めの飽和帯の厚さ − hg/Sy(hg = 地下水の量の柱状の水深)
  計算の s は、井戸のセルから x の正の向きに並べたプローブの値を、距離の対数で直線補間したもの。井戸のセルの値は、半径 RO × Δx の
  位置の値とみなす(RO は、このファイルの下の注)。時間の方向は、記録の時刻の間を直線で補間する。
  理論解    Theis (1935) の解を、飽和帯が薄くなる分の補正(Jacob の式 s − s²/(2b) = Theis の値)で不圧帯水層に直したもの
  比       計算の s ÷ 実測の s。実測が RMIN より小さい値は、読み取りの刻み(0.01 ft)の影響が大きいので使わない
終わった計算の結果だけを扱う(runs/<組>/<計算>/done がない計算は、表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import csv
import glob
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import FuncFormatter, NullFormatter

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
FT = mi.FT
RO = math.exp(-0.3 * (2.0 * math.pi - 2.0 / 3.0 * math.log(math.sqrt(2.0))))   # 0.163。井戸のセルの水位に当たる半径 ÷ Δx。
#   8 近傍の流れの和 = 揚水量に、まわりのセルの理論解(対数の分布)を入れて求めた値(独自。README の「計算の設定」)
RMIN = 0.05 * FT                  # 比を求める実測の下限 (m)
C_TEST, C_OTHER, C_PEN = "#257de0", "#f47230", "#00b894"                       # 組 test・other・pen
C_NEAR = ("#0e3d7e", "#257de0", "#84b9f3")                                     # 井戸からの距離の区分(近い順)
C_MEAS, C_NOTE, C_GRID, C_EDGE = "#191919", "#555555", "#dddddd", "#4d4d4d"
C_WATER, C_GROUND = "#cce3fd", "#c9c1b3"
NAMES = {"wichita": ("Wichita", "カンザス州"), "grand_island": ("Grand Island", "ネブラスカ州"), "cape_cod": ("Cape Cod", "マサチューセッツ州")}
STATE = {"wichita": "Kansas", "grand_island": "Nebraska", "cape_cod": "Massachusetts"}
NEAR = (0.5, 2.0)                 # 距離の区分(初めの飽和帯の厚さ b に対する比)
T_GRID = 47 * 60.0                # 格子幅の影響を比べる時刻 (分)。揚水を止める少し前


def L(ja, en):
    return en if EN else ja


def title(t):
    return f"{NAMES[t][0]}, {STATE[t]}" if EN else f"{NAMES[t][0]}({NAMES[t][1]})"


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: PNG で描く
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 実測
def rows(name):
    with open(os.path.join(HERE, "data_usgs", name), encoding="utf-8") as f:
        return list(csv.DictReader(ln for ln in f if not ln.startswith("#")))


def read_wells():
    """{試験: {井戸: (距離 (m)、スクリーンの上端の深さ (m) か None、長さ (m) か None)}}"""
    out = {}
    for r in rows("wells.csv"):
        out.setdefault(r["test"], {})[r["well"]] = (float(r["r_ft"]) * FT, *(float(r[k]) * FT if r[k] else None for k in ("top_ft", "len_ft")))
    return out


def read_obs(test):
    """{井戸: (時間 (分)、低下 (m))}"""
    out = {}
    for r in rows(test + ".csv"):
        out.setdefault(r["well"], []).append((float(r["t_min"]), float(r["s_ft"]) * FT))
    return {k: np.array(v).T for k, v in out.items()}


WELLS = read_wells()
OBS = {t: read_obs(t) for t in mi.TESTS}
PUMPED = {"cape_cod": "F507-080"}                                              # 揚水した井戸そのものの記録


def near(test, r):
    """距離の区分(0 = 近い、1 = 中くらい、2 = 遠い)"""
    return int(np.searchsorted(NEAR, r / mi.TESTS[test]["b"], side="right"))


# ---------------------------------------------------------------- 理論解
def well_function(u):
    """井戸関数 W(u) = 指数積分 E1(u)。u < 1 は級数、u ≥ 1 は連分数"""
    u = np.asarray(u, float)
    out = np.zeros_like(u)
    a = u < 1.0
    x = u[a]
    s, t = -0.5772156649015329 - np.log(x), np.ones_like(x)
    for k in range(1, 30):
        t = -t * x / k
        s = s - t / k
    out[a] = s
    x = u[~a]
    f = np.zeros_like(x)
    for k in range(60, 0, -1):
        f = k / (1.0 + k / (x + f))
    out[~a] = np.exp(-x) / (x + f)
    return out


def theory(run, r, t):
    """理論解の低下 (m)。r (m)、t (分。揚水を始めてから)"""
    tr = run["K"] * run["b"]
    r, t = np.broadcast_arrays(np.asarray(r, float), np.asarray(t, float))
    s = np.zeros(r.shape)
    for t0, sign in ((0.0, 1.0), (run["tp"], -1.0)):
        a = t > t0
        s[a] += sign * run["Q"] / (4 * math.pi * tr) * well_function(r[a] ** 2 * run["Sy"] / (4 * tr * (t[a] - t0) * 60.0))
    return run["b"] * (1.0 - np.sqrt(1.0 - 2.0 * s / run["b"]))


# ---------------------------------------------------------------- 計算の結果
class Result:
    """1 つの計算。t = 時刻 (分)、r = プローブの距離 (m。0 番目 = 井戸のセルは RO × Δx)、s[時刻, プローブ] = 低下 (m)"""

    def __init__(self, name, run):
        self.run = run
        d = os.path.join(HERE, "runs", *name)
        s = []
        for f in sorted(glob.glob(os.path.join(d, "result", "probes", "probe*.csv"))):
            with open(f, encoding="utf-8") as g:
                head = [ln for ln in g if ln.startswith("#")][-1]
            col = [c.strip(" #\n") for c in head.split(",")]
            a = np.loadtxt(f, delimiter=",", comments="#", usecols=(col.index("t(min)"), col.index("hg(m)")))
            self.t = a[:, 0]
            s.append(run["b"] - a[:, 1] / run["Sy"])
        self.s = np.array(s).T
        self.r = np.arange(len(s)) * run["dx"]
        self.r[0] = RO * run["dx"]
        with open(os.path.join(d, "screen.log"), encoding="utf-8") as g:   # 需要の体積・実際に汲めた体積 (m3)・その割合
            line = [ln for ln in g if "well 1: demand" in ln][-1]
        w = line.replace(",", " ").replace("(", " ").split()
        self.demand, self.pumped = float(w[w.index("demand") + 1]), float(w[w.index("pumped") + 1])
        self.full = self.pumped > 0.999 * self.demand
        wet = self.s[:, 0] < run["b"] - 0.01                               # 井戸のセルが涸れ始めた時刻 (分)。涸れなければ None
        self.dry = None if wet.all() else float(self.t[np.argmin(wet)])

    def at(self, r, t):
        """距離 r (m) の、時刻 t (分。並び) の低下 (m)"""
        k = int(np.clip(np.searchsorted(self.r, r) - 1, 0, len(self.r) - 2))
        w = math.log(r / self.r[k]) / math.log(self.r[k + 1] / self.r[k])
        return np.interp(t, self.t, (1.0 - w) * self.s[:, k] + w * self.s[:, k + 1])


PLAN = mi.plan(list(mi.SETS))
_RES = {}


def result(*name):
    """計算の結果。終わっていなければ None"""
    if name not in _RES:
        done = os.path.isfile(os.path.join(HERE, "runs", *name, "done"))
        _RES[name] = Result(name, PLAN[name]) if done else None
    return _RES[name]


def pumping(test, well):
    """揚水中の実測 (時間 (分)、低下 (m))。小さすぎる値を除く"""
    t, s = OBS[test][well]
    a = (t <= mi.TESTS[test]["tp"]) & (s >= RMIN)
    return t[a], s[a]


# ---------------------------------------------------------------- 数表
def table_theory():
    """計算と理論解の違い(比べる範囲 = 観測井の距離と時刻のうち、揚水を始めて 1 時間以上で、理論解が 0.02 m 以上)"""
    print("\n== calculated / analytical solution (Theis with the correction for thinning), at the distances and times of the measurements")
    print("   (one hour or more after the start, analytical drawdown 0.02 m or more)")
    print(f"{'run':22s} {'points':>6s} {'min':>7s} {'mean':>7s} {'max':>7s}   pumped / demand")
    for name, run in PLAN.items():
        res = result(*name)
        if res is None:
            continue
        done = f"{res.pumped:.0f} / {res.demand:.0f} m3 ({100 * res.pumped / res.demand:.1f} %)"
        if not res.full:
            print(f"{'/'.join(name):22s} {'(not compared: the well cell ran dry after':>32s} {res.dry / 60:.0f} h)   {done}")
            continue
        q = []
        for well, (t, _) in OBS[run["test"]].items():
            r = WELLS[run["test"]][well][0]
            if well == PUMPED.get(run["test"]) or r < res.r[0]:
                continue
            t = t[(t >= 60.0) & (t <= res.t[-1]) & (abs(t - run["tp"]) > 5.0)]   # 止めた瞬間の前後は、記録の間の補間が効くので除く
            a, b = res.at(r, t), theory(run, r, t)
            q.append(a[b >= 0.02] / b[b >= 0.02])
        q = np.concatenate(q)
        print(f"{'/'.join(name):22s} {len(q):6d} {q.min():7.3f} {q.mean():7.3f} {q.max():7.3f}   {done}")


def table_values():
    print("\n== values given to the runs")
    print(f"{'run':22s} {'K (m/s)':>10s} {'gw_ksh_mmh':>10s} {'sy0':>6s} {'b (m)':>7s} {'sd0 (m)':>8s} {'gw_sat0':>8s} {'dx':>4s} {'nx':>4s} {'dt':>5s} {'limit':>6s}")
    for name, r in PLAN.items():
        print(f"{'/'.join(name):22s} {r['K']:10.3e} {r['K'] * 3.6e6:10.0f} {r['Sy']:6.3f} {r['b']:7.2f} {r['depth']:8.2f} {r['b'] / r['depth']:8.4f} "
              f"{r['dx']:4.0f} {r['nx']:4d} {r['dt']:5.0f} {mi.dt_limit(r):6.0f}")


def table_end():
    """揚水の終わり(実測の最後の時刻)の低下"""
    for test in mi.TESTS:
        names = [n for n in (("test", test), ("other", test), ("pen", test)) if n in PLAN and result(*n)]
        print(f"\n== {test}: drawdown at the end of pumping (m) and calculated / measured")
        print(f"{'well':10s} {'r (m)':>6s} {'r/b':>5s} {'t (h)':>6s} {'meas.':>6s}" + "".join(f" {n[0]:>7s} {'ratio':>6s}" for n in names))
        for well, (r, top, ln) in WELLS[test].items():
            t, s = (v[-1] for v in pumping(test, well))
            out = f"{well:10s} {r:6.1f} {r / mi.TESTS[test]['b']:5.2f} {t / 60:6.1f} {s:6.3f}"
            for n in names:
                c = float(result(*n).at(r, t)) if r >= result(*n).r[0] else None
                out += f" {'-':>7s} {'-':>6s}" if c is None else f" {c:7.3f} {c / s:6.2f}"
            print(out + (f"   screen {top:.1f}-{top + ln:.1f} m below the water table" if top is not None else ""))


CLASS = ("near", "middle", "far")


def table_range(names):
    """揚水の終わりの、計算 ÷ 実測の最小〜最大(距離の区分ごと)"""
    print("\n== calculated / measured at the end of pumping: minimum - maximum (number of wells)")
    print(f"   distance classes: near = r < {NEAR[0]:g} b, middle = {NEAR[0]:g} b to {NEAR[1]:g} b, far = {NEAR[1]:g} b or more (b = initial saturated thickness)")
    print(f"{'run':22s}" + "".join(f"{c:>18s}" for c in CLASS))
    for name in names:
        test = PLAN[name]["test"]
        if result(*name) is None:
            continue
        out = ""
        for c in range(3):
            q = [ratios(name, test, w)[1][-1] for w, v in WELLS[test].items() if near(test, v[0]) == c and len(ratios(name, test, w)[1])]
            out += f"{f'{min(q):.2f}-{max(q):.2f} ({len(q)})' if q else '-':>18s}"
        print(f"{'/'.join(name):22s}{out}")


BANDS = ((0, 30), (30, 60), (60, 180), (180, 360), (360, 720), (720, 1440), (1440, 2880), (2880, 5760), (5760, 11520), (11520, 30000))


def ratios(name, test, well, res=None):
    """揚水中の (時間 (分)、計算 ÷ 実測)"""
    res = res or result(*name)
    r = WELLS[test][well][0]
    t, s = pumping(test, well)
    if res is None or r < res.r[0] or well == PUMPED.get(test):
        return np.zeros(0), np.zeros(0)
    return t, res.at(r, t) / s


def table_well(names):
    """揚水した井戸の、揚水の終わりの水位: 井戸のセルの値を、定常の式 h_w² = h_c² − Q/(πK)・ln(RO Δx / r_w) で実際の井戸の半径の値に直す"""
    print("\n== the pumped well at the end of pumping: drawdown of the well cell (m), the same corrected to the radius of the real well, and measured")
    print(f"{'run':22s} {'r_w (m)':>7s} {'ro (m)':>7s} {'cell':>7s} {'corrected':>9s} {'meas.':>6s} {'ratio':>6s}")
    well = {r["test"]: (float(r["rw_ft"]) * FT, float(r["s_ft"]) * FT) for r in rows("pumped_wells.csv")}
    for name in names:
        run, res = PLAN[name], result(*name)
        if res is None:
            continue
        rw, s = well[run["test"]]
        k = int(np.searchsorted(res.t, run["tp"] - 5.0))
        h2 = (run["b"] - res.s[:k + 1, 0]) ** 2 - run["Q"] / (math.pi * run["K"]) * math.log(res.r[0] / rw)
        out = f"{'/'.join(name):22s} {rw:7.3f} {res.r[0]:7.3f} {res.s[k, 0]:7.3f}"
        if h2.min() > 0.0:
            c = run["b"] - math.sqrt(h2[k])
            print(out + f" {c:9.3f} {s:6.3f} {c / s:6.2f}")
        else:
            print(out + f" {'-':>9s} {s:6.3f} {'-':>6s}   the real well would run dry after {res.t[np.argmax(h2 <= 0.0)] / 60:.0f} h (the well cell after {res.dry / 60:.0f} h)")


def table_time(names):
    """計算 ÷ 実測の平均(時間の区分と距離の区分ごと。井戸ごとの平均を平均する)"""
    print("\n== mean of calculated / measured during pumping (average over the wells; number of wells)")
    lab = [f"{a / 60:g}-{b / 60:g} h" for a, b in BANDS]
    print(f"{'run':22s} {'class':7s}" + "".join(f"{x:>11s}" for x in lab))
    for name in names:
        test = PLAN[name]["test"]
        if result(*name) is None:
            continue
        for c, cname in enumerate(CLASS):
            out = []
            for a, b in BANDS:
                v = []
                for well in WELLS[test]:
                    if near(test, WELLS[test][well][0]) != c:
                        continue
                    t, q = ratios(name, test, well)
                    m = (t > a) & (t <= b)
                    if m.any():
                        v.append(q[m].mean())
                out.append(f"{np.mean(v):.2f} ({len(v)})" if v else "-")
            if any(x != "-" for x in out):
                print(f"{'/'.join(name):22s} {cname:7s}" + "".join(f"{x:>11s}" for x in out))


def table_recovery():
    """揚水を止めた後に残る低下"""
    test, names = "grand_island", (("test", "grand_island"), ("pen", "grand_island"), ("other", "grand_island"))
    print("\n== grand_island: residual drawdown after the pump was stopped (m) and calculated / measured")
    print(f"{'well':6s} {'r (m)':>6s} {'after (h)':>9s} {'meas.':>6s}" + "".join(f" {n[0]:>7s} {'ratio':>6s}" for n in names))
    tp = mi.TESTS[test]["tp"]
    for h in (1, 3, 6, 12, 24):
        for well in ("1", "2", "3", "5", "7", "9"):
            t, s = OBS[test][well]
            k = int(np.argmin(abs(t - tp - 60 * h)))
            if abs(t[k] - tp - 60 * h) > 12 * h:
                continue
            out = f"{well:6s} {WELLS[test][well][0]:6.1f} {(t[k] - tp) / 60:9.2f} {s[k]:6.3f}"
            for n in names:
                if result(*n):
                    c = float(result(*n).at(WELLS[test][well][0], t[k]))
                    out += f" {c:7.3f} {c / s[k]:6.2f}"
            print(out)


def table_sy():
    """有効間隙率の感度: 井戸 2〜9 の、計算 ÷ 実測の平均と、実測に合う Sy"""
    test = "grand_island"
    names = (("sy", "sy092"), ("sy", "sy161"), ("test", test))
    wells = [w for w in WELLS[test] if near(test, WELLS[test][w][0]) > 0 and WELLS[test][w][0] < 200.0]
    print(f"\n== grand_island: mean of calculated / measured at wells {', '.join(wells)} against the specific yield")
    print(f"{'time (h)':>8s}" + "".join(f" {PLAN[n]['Sy']:>8.3f}" for n in names))
    for h in (3, 6, 12, 24, 48):
        out = f"{h:8d}"
        for n in names:
            v = []
            for w in wells:
                t, q = ratios(n, test, w)
                m = abs(t - 60 * h) <= 0.1 * 60 * h
                if m.any():
                    v.append(q[m].mean())
            out += f" {np.mean(v):5.2f}({len(v)})" if v else "        -"
        print(out)


def table_grid():
    """格子幅: 47 時間の揚水の後の低下(止める前の時刻で比べる)"""
    test = "grand_island"
    names = [("dx", "dx005"), ("test", test), ("dx", "dx020"), ("dx", "dx040"), ("dx", "dx080")]
    t = T_GRID
    base = PLAN[("test", test)]
    rs = (20.0, 40.0, 80.0, 160.0, 240.0)
    hours = (3, 8, 24, 47)                          # 80 m の所の比を書く時刻 (時間)。Δx = 80 m の比が最も小さいのは 7〜8 時間後
    print("\n== grand_island: drawdown after 47 h of pumping (m) against the grid spacing")
    print(f"{'dx (m)':>6s} {'well cell':>9s} {'radius/dx':>9s}" + "".join(f" {f'r = {r:g} m':>12s}" for r in rs) +
          "   80 m, / analytical: " + ", ".join(f"{h} h" for h in hours))
    print(f"{'theory':>6s} {'':9s} {'':9s}" + "".join(f" {float(theory(base, r, t)):12.4f}" for r in rs))
    for n in names:
        res = result(*n)
        if res is None:
            continue
        s0 = float(np.interp(t, res.t, res.s[:, 0]))
        lo, hi = 1e-3 * res.run["dx"], res.run["dx"]
        for _ in range(60):
            m = math.sqrt(lo * hi)
            lo, hi = (m, hi) if theory(base, m, t) > s0 else (lo, m)
        early = ", ".join(f"{float(res.at(80.0, h * 60.0)) / float(theory(base, 80.0, h * 60.0)):.2f}" for h in hours)
        print(f"{res.run['dx']:6.0f} {s0:9.4f} {lo / res.run['dx']:9.4f}" +
              "".join(f" {float(res.at(r, t)):12.4f}" if r >= res.r[1] else f" {'-':>12s}" for r in rs) + f"   {early}")


# ---------------------------------------------------------------- 図
def style(ax):
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def log_axis(axis, ticks, fmt="{:g}"):
    """対数の軸に、読みやすい目盛だけを書く"""
    axis.set_ticks(ticks)
    axis.set_major_formatter(FuncFormatter(lambda v, _: fmt.format(v)))
    axis.set_minor_formatter(NullFormatter())


def dots(ax, x, y, **kw):
    """実測の点(白い縁)"""
    k = dict(ls="", marker="o", ms=5.2, mfc=C_MEAS, mec="white", mew=0.7, zorder=5)
    k.update(kw)
    return ax.plot(x, y, **k)[0]


def fig_setup():
    # 揚水した井戸の、初めの地下水面から測った水の入る区間(m)と底、観測井の底(深さの記録がある井戸はその値)
    well = {"wichita": (0.0, 26.8 * FT), "grand_island": (0.0, 35.0 * FT), "cape_cod": (13.2 * FT, 60.0 * FT)}
    obs = {"wichita": 23.0 * FT, "grand_island": 5.0 * FT}
    xmax = 90.0
    fig, axs = plt.subplots(1, 3, figsize=(10.4, 4.5), sharey=True)
    for ax, test in zip(axs, mi.TESTS):
        run, res = PLAN[("test", test)], result("test", test)
        up = run["depth"] - run["b"]
        ax.add_patch(Rectangle((0, -run["b"]), xmax, run["b"], fc=C_WATER, ec="none", zorder=1))
        ax.add_patch(Rectangle((0, 0), xmax, up, fc="#eee9e0", ec="none", zorder=1))
        ax.add_patch(Rectangle((0, -60), xmax, 60 - run["b"], fc=C_GROUND, ec="none", zorder=1))
        ax.plot([0, xmax], [up] * 2, color=C_EDGE, lw=1.0, zorder=3)
        ax.plot([0, xmax], [0, 0], color=C_EDGE, lw=0.9, ls=(0, (5, 3)), zorder=3)
        end = res.s[np.searchsorted(res.t, run["tp"] - 5.0)]
        a = res.r < xmax + run["dx"]
        ax.fill_between(np.r_[0.0, res.r[a]], -np.r_[end[0], end[a]], 0.0, color="#eee9e0", lw=0, zorder=2)
        ax.plot(np.r_[0.0, res.r[a]], -np.r_[end[0], end[a]], color=C_TEST, lw=1.8, zorder=4)
        # 揚水した井戸(軸の上に半分だけ描く)と観測井
        s0, s1 = well[test]
        ax.add_patch(Rectangle((0, -s1), 1.1, up + s1, fc="white", ec=C_EDGE, lw=0.9, zorder=5))
        ax.add_patch(Rectangle((0, -s1), 1.1, s1 - s0, fc=C_MEAS, ec=C_EDGE, lw=0.9, zorder=6))
        for name, (r, top, ln) in WELLS[test].items():
            if name == PUMPED.get(test) or r > xmax or r < 1.5:
                continue
            lo = obs[test] if top is None else top + ln
            hi = max(0.0, lo - 1.2) if top is None else top
            ax.plot([r, r], [up, -lo], color=C_EDGE, lw=0.6, zorder=5)
            ax.plot([r, r], [-hi, -max(lo, hi + 0.8)], color=C_MEAS, lw=2.4, solid_capstyle="butt", zorder=6)
        ax.set_xlim(0, xmax)
        ax.set_ylim(-57, 12)
        ax.set_xticks((0, 20, 40, 60, 80))
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.set_title(title(test), loc="left", fontsize=9.4, pad=16)
        q, days = run["Q"] * 1000, run["tp"] / 1440
        ax.text(0, 1.012, L(f"揚水量 {q:.1f} L/s、{days:.0f} 日間、飽和帯の厚さ {run['b']:.1f} m",
                            f"{q:.1f} L/s for {days:.0f} days, saturated thickness {run['b']:.1f} m"),
                transform=ax.transAxes, fontsize=8, color=C_NOTE)
        ax.text(xmax - 2, -run["b"] - 1.0, L("帯水層の底", "base of the aquifer"), fontsize=8, color=C_MEAS, ha="right", va="top", zorder=7)
        ax.set_xlabel(L("井戸からの距離 (m)", "distance from the pumped well (m)"))
    axs[0].set_ylabel(L("初めの地下水面からの高さ (m)", "height above the initial water table (m)"))
    ax = axs[0]
    ax.annotate(L("初めの地下水面", "initial water table"), (78, 0.0), (52, 10.0), fontsize=8, color=C_NOTE, va="center",
                arrowprops=dict(arrowstyle="-", color=C_NOTE, lw=0.6, shrinkA=1, shrinkB=0), zorder=7)
    ax.annotate(L("揚水の終わりの地下水面(計算)", "calculated water table\nat the end of pumping"), (37, -1.4), (30, -15.5), fontsize=8, color=C_NOTE,
                va="top", arrowprops=dict(arrowstyle="-", color=C_NOTE, lw=0.6, shrinkA=1, shrinkB=0), zorder=7)
    ax.annotate(L("揚水した井戸\n(黒 = 水の入る区間)", "pumped well (black:\nintake section)"), (1.0, -5.5), (5, -24), fontsize=8, color=C_NOTE, va="top",
                arrowprops=dict(arrowstyle="-", color=C_NOTE, lw=0.6, shrinkA=1, shrinkB=0), zorder=7)
    axs[1].text(xmax - 2, -4.6, L("観測井は 275 m まで →", "wells out to 275 m →"), fontsize=8, color=C_NOTE, ha="right", va="center", zorder=7)
    axs[2].text(38, -24, L("観測井の太い線 =\n水圧を測る区間", "thick lines: measuring\nsections of the wells"), fontsize=8, color=C_NOTE, va="top", zorder=7)
    fig.tight_layout(w_pad=1.2)
    savefig(fig, "setup.svg")


def fig_profile():
    fig, axs = plt.subplots(1, 3, figsize=(10.4, 3.9))
    sets = (("other", C_OTHER, L("別の方法の値(室内試験・流速計)", "values from other methods")),
            ("pen", C_PEN, L("井戸の貫入を考えた解析の値", "values corrected for partial penetration")),
            ("test", C_TEST, L("試験の解析の値", "values from the test")))
    for ax, test in zip(axs, mi.TESTS):
        style(ax)
        tp = mi.TESTS[test]["tp"]
        for name, color, label in sets:
            if (name, test) not in PLAN:
                continue
            res = result(name, test)
            r = np.geomspace(res.r[0], 280.0, 120)
            ax.plot(r, [float(res.at(x, tp - 5.0)) for x in r], color=color, lw=2, zorder=4, label=label)
        if test == "grand_island":
            q = rows("grand_island_48h.csv")
            for c in "BCD":
                h = dots(ax, [float(x["r_ft"]) * FT for x in q if x[c]], [float(x[c]) * FT for x in q if x[c]], ms=3.6, mfc="none", mec="#8a8a8a", mew=0.8, zorder=3)
            h.set_label(L("実測(ほかの 3 本の測線)", "measured (three other lines)"))
        x, y = [], []
        for w, (r, _, _) in WELLS[test].items():
            if w == PUMPED.get(test):
                continue
            x.append(r)
            y.append(pumping(test, w)[1][-1])
        dots(ax, x, y, label=L("実測", "measured"))
        ax.set_xscale("log")
        ax.set_xlim(1.4, 330)
        log_axis(ax.xaxis, (2, 5, 10, 20, 50, 100, 200))
        ax.set_title(title(test) + L(f"、{tp / 1440:.0f} 日後", f", after {tp / 1440:.0f} days"), loc="left", fontsize=9.2)
        ax.set_xlabel(L("井戸からの距離 (m)", "distance from the pumped well (m)"))
        ax.axvline(mi.TESTS[test]["b"], color=C_NOTE, lw=1.0, ls=(0, (4, 3)), zorder=2)
    axs[0].set_ylim(5.0, 0.0)
    axs[1].set_ylim(2.0, 0.0)
    axs[2].set_ylim(0.40, 0.0)
    for ax, test in zip(axs, mi.TESTS):
        right = test == "wichita"                                              # 破線の右か左の、線と重ならない側に書く
        ax.text(mi.TESTS[test]["b"] * (1.08 if right else 0.93), 0.03 * ax.get_ylim()[0], L("距離 = 初めの\n飽和帯の厚さ", "distance = initial\nsaturated thickness"),
                fontsize=7.6, color=C_NOTE, va="top", ha="left" if right else "right")
    axs[0].set_ylabel(L("地下水位の低下 (m)", "drawdown (m)"))
    h, lab = axs[1].get_legend_handles_labels()
    order = [lab.index(x) for x in (L("実測", "measured"), L("実測(ほかの 3 本の測線)", "measured (three other lines)"), sets[2][2], sets[0][2], sets[1][2])]
    fig.tight_layout(w_pad=1.4, rect=(0, 0.085, 1, 1))
    fig.legend([h[k] for k in order], [lab[k] for k in order], loc="lower center", ncol=5, frameon=False, fontsize=8.2, handlelength=1.8, columnspacing=1.6)
    savefig(fig, "profile.svg")


# 時間変化の図に描く観測井と、縦軸の下端 (m)
SHOW = {"wichita": ("1N", "2N", "3N"), "grand_island": ("1", "3", "5", "7", "9"), "cape_cod": ("F505-059", "F383-061", "F347-031")}
YMAX = {"wichita": 4.0, "grand_island": 1.3, "cape_cod": 0.37}


def fig_time():
    fig, axs = plt.subplots(1, 3, figsize=(10.4, 4.0))
    for ax, test in zip(axs, mi.TESTS):
        style(ax)
        tp = mi.TESTS[test]["tp"]
        t = np.geomspace({"wichita": 120.0, "grand_island": 4.0, "cape_cod": 2.0}[test], tp - 5.0, 160)
        for w in SHOW[test]:
            r = WELLS[test][w][0]
            for name, color, z in (("other", C_OTHER, 3), ("test", C_TEST, 4)):
                ax.plot(t / 60, result(name, test).at(r, t), color=color, lw=1.8 if name == "test" else 1.3, zorder=z)
            a, b = OBS[test][w]
            m = (a <= tp) & (a >= t[0])
            dots(ax, a[m] / 60, b[m], ms=4.2, mew=0.5)
            c = float(result("test", test).at(r, t[-1]))
            if abs(c - b[m][-1]) < 0.06 * YMAX[test]:                              # 計算と実測の終わりの値が近ければ 1 つ、離れていれば別々に書く
                note = ((f"{r:.0f} m", b[m][-1]),)
            else:
                note = ((L(f"{r:.0f} m(実測)", f"{r:.0f} m (meas.)"), b[m][-1]), (L(f"{r:.0f} m(計算)", f"{r:.0f} m (calc.)"), c))
            for text, y in note:
                ax.annotate(text, (tp / 60 * 1.12, y), fontsize=8, color=C_NOTE, va="center", annotation_clip=False)
        ax.set_xscale("log")
        ax.set_xlim(t[0] / 60 * 0.9, tp / 60 * 1.05)
        ax.set_ylim(YMAX[test], 0.0)
        ax.set_title(title(test), loc="left", fontsize=9.2)
        ax.set_xlabel(L("揚水を始めてからの時間 (時間)", "time since the pump was started (h)"))
    log_axis(axs[0].xaxis, (3, 10, 24, 72, 168, 432))
    log_axis(axs[1].xaxis, (0.1, 0.3, 1, 3, 10, 48))
    log_axis(axs[2].xaxis, (0.1, 1, 10, 72))
    dry = result("other", "wichita").dry
    ax, r = axs[0], WELLS["wichita"]["1N"][0]
    ax.annotate(L("井戸のセルが涸れて\n取水が減る", "well cell runs dry,\npumping reduced"), (dry / 60, float(result("other", "wichita").at(r, dry))), (3.0, 3.3), fontsize=8,
                color=C_NOTE, va="center", arrowprops=dict(arrowstyle="-", color=C_NOTE, lw=0.6, shrinkA=2, shrinkB=2))
    axs[0].set_ylabel(L("地下水位の低下 (m)", "drawdown (m)"))
    h = [dots(axs[0], [], [], ms=4.6), axs[0].plot([], [], color=C_TEST, lw=1.8)[0], axs[0].plot([], [], color=C_OTHER, lw=1.3)[0]]
    fig.tight_layout(w_pad=2.2, rect=(0, 0.08, 1, 1))
    fig.legend(h, [L("実測", "measured"), L("計算(試験の解析の値)", "calculated (values from the test)"),
                   L("計算(別の方法の値)", "calculated (values from other methods)")], loc="lower center", ncol=3, frameon=False, fontsize=8.4, handlelength=1.8)
    savefig(fig, "time.svg")


def fig_ratio():
    fig, axs = plt.subplots(1, 3, figsize=(10.4, 3.9), sharey=True)
    lab = (L("井戸からの距離が、飽和帯の厚さの 0.5 倍未満", "distance less than 0.5 × saturated thickness"), L("0.5〜2 倍", "0.5 to 2 ×"), L("2 倍以上", "2 × or more"))
    for ax, test in zip(axs, mi.TESTS):
        style(ax)
        ax.axhspan(0.8, 1.2, color="#f0f0f0", lw=0, zorder=0)
        ax.axhline(1.0, color=C_NOTE, lw=1.2, ls=(0, (6, 4)), zorder=2)
        for w, (r, _, _) in WELLS[test].items():
            t, q = ratios(("test", test), test, w)
            if len(t):
                c = near(test, r)
                ax.plot(t / 60, q, color=C_NEAR[c], lw=0.8, alpha=0.55, zorder=3 + c)
                ax.plot(t / 60, q, ls="", marker="o", ms=4.4, mfc=C_NEAR[c], mec="white", mew=0.5, zorder=4 + c)
        ax.set_xscale("log")
        ax.set_ylim(0, 1.3)
        ax.set_title(title(test), loc="left", fontsize=9.2)
        ax.set_xlabel(L("揚水を始めてからの時間 (時間)", "time since the pump was started (h)"))
    axs[0].set_xlim(18, 520)
    axs[1].set_xlim(0.03, 60)
    axs[2].set_xlim(0.01, 90)
    log_axis(axs[0].xaxis, (24, 48, 96, 192, 432))
    log_axis(axs[1].xaxis, (0.1, 1, 10, 48))
    log_axis(axs[2].xaxis, (0.01, 0.1, 1, 10, 72))
    axs[0].set_ylabel(L("地下水位の低下の計算 ÷ 実測", "calculated / measured drawdown"))
    h = [axs[0].plot([], [], ls="", marker="o", ms=5.5, mfc=c, mec="white", mew=0.5)[0] for c in C_NEAR]
    fig.tight_layout(w_pad=1.2, rect=(0, 0.08, 1, 1))
    fig.legend(h, lab, loc="lower center", ncol=3, frameon=False, fontsize=8.4, handlelength=1.2)
    savefig(fig, "ratio.svg")


def fig_recovery():
    test, tp = "grand_island", mi.TESTS["grand_island"]["tp"]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(10.4, 4.0), width_ratios=(1.25, 1.0))
    for a in (ax, bx):
        style(a)
    t = np.r_[np.arange(3.0, tp, 15.0), tp - 3.0, np.arange(tp + 4.0, 4500.0, 15.0)]
    for w, y in (("1", 1.285), ("3", 0.50), ("7", 0.225)):
        r = WELLS[test][w][0]
        for name, color, lw in (("pen", C_PEN, 1.4), ("test", C_TEST, 1.9)):
            ax.plot(t / 60, result(name, test).at(r, t), color=color, lw=lw, zorder=4)
        a, b = OBS[test][w]
        dots(ax, a / 60, b, ms=4.2, mew=0.5)
        ax.text(40, y, f"{r:.0f} m", fontsize=8, color=C_NOTE, ha="center", va="center", zorder=6)
    ax.axvline(tp / 60, color=C_NOTE, lw=1.0, ls=(0, (4, 3)), zorder=2)
    ax.text(tp / 60 + 0.8, 1.27, L("揚水を止めた", "pump stopped"), fontsize=8, color=C_NOTE, va="center")
    ax.set_xlim(0, 76)
    ax.set_ylim(1.33, 0)
    ax.set_xticks((0, 12, 24, 36, 48, 60, 72))
    ax.set_xlabel(L("揚水を始めてからの時間 (時間)", "time since the pump was started (h)"))
    ax.set_ylabel(L("地下水位の低下 (m)", "drawdown (m)"))
    ax.set_title(L("(a) 揚水と回復(Grand Island)", "(a) Pumping and recovery (Grand Island)"), loc="left", fontsize=9.2)
    h = [dots(ax, [], []), ax.plot([], [], color=C_TEST, lw=1.9)[0], ax.plot([], [], color=C_PEN, lw=1.4)[0]]
    lab = [L("実測", "measured"), L("計算(試験の解析の値)", "calculated (values from the test)"),
           L("計算(井戸の貫入を考えた解析の値)", "calculated (values corrected for partial penetration)")]
    # (b) 有効間隙率
    w = "3"
    r = WELLS[test][w][0]
    t = np.geomspace(10.0, tp - 5.0, 120)
    for name, ls in ((("sy", "sy092"), (0, (1.2, 1.6))), (("sy", "sy161"), (0, (5, 2))), (("test", test), "-")):
        s = result(*name).at(r, t)
        bx.plot(t / 60, s, color=C_TEST, lw=1.9, ls=ls, zorder=4)
        bx.annotate(f"Sy = {PLAN[name]['Sy']:.3f}", (tp / 60 * 1.08, s[-1]), fontsize=8, color=C_NOTE, va="center", annotation_clip=False)
    a, b = OBS[test][w]
    m = (a <= tp) & (a >= 10)
    dots(bx, a[m] / 60, b[m], ms=4.6, mew=0.5)
    bx.set_xscale("log")
    bx.set_xlim(0.15, 50)
    bx.set_ylim(1.0, 0)
    log_axis(bx.xaxis, (0.2, 0.5, 1, 2, 6, 12, 24, 48))
    bx.set_xlabel(L("揚水を始めてからの時間 (時間)", "time since the pump was started (h)"))
    bx.set_title(L(f"(b) 有効間隙率 Sy の影響({r:.0f} m の観測井)", f"(b) Effect of the specific yield Sy ({r:.0f} m from the well)"), loc="left", fontsize=9.2)
    fig.tight_layout(w_pad=1.6, rect=(0, 0.075, 1, 1))
    fig.legend(h, lab, loc="lower center", ncol=3, frameon=False, fontsize=8.4, handlelength=1.8)
    savefig(fig, "recovery.svg")


def fig_grid():
    test = "grand_island"
    base = PLAN[("test", test)]
    names = [("dx", "dx005"), ("test", test), ("dx", "dx020"), ("dx", "dx040"), ("dx", "dx080")]
    ramp = ("#84b9f3", "#519ced", "#2370cd", "#0f4a96", "#082349")
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(10.4, 4.0))
    for a in (ax, bx):
        style(a)
    r = np.geomspace(0.6, 300.0, 200)
    ax.plot(r, theory(base, r, np.full(r.shape, T_GRID)), color=C_MEAS, lw=1.3, zorder=3)
    for n, c in zip(names, ramp):
        res = result(*n)
        s = np.array([np.interp(T_GRID, res.t, res.s[:, k]) for k in range(len(res.r))])
        a = slice(1, None, 2 if res.run["dx"] < 10 else 1)
        ax.plot(res.r[a], s[a], ls="", marker="o", ms=5.6, mfc=c, mec="white", mew=0.6, zorder=5)
        ax.plot(res.r[:1], s[:1], ls="", marker="D", ms=7.0, mfc=c, mec=C_MEAS, mew=0.9, zorder=6)
        ax.annotate(f"Δx = {res.run['dx']:g} m", (res.r[0], s[0]), (8, -7), textcoords="offset points", fontsize=8, color=C_NOTE, va="center")
    ax.set_xscale("log")
    ax.set_xlim(0.6, 330)
    ax.set_ylim(2.3, 0)
    log_axis(ax.xaxis, (1, 2, 5, 10, 20, 50, 100, 200))
    ax.set_xlabel(L("井戸からの距離 (m)", "distance from the pumped well (m)"))
    ax.set_ylabel(L("地下水位の低下 (m)", "drawdown (m)"))
    ax.set_title(L("(a) 47 時間後の低下", "(a) Drawdown after 47 h"), loc="left", fontsize=9.2)
    h = [ax.plot([], [], color=C_MEAS, lw=1.3)[0], ax.plot([], [], ls="", marker="D", ms=6.5, mfc="#519ced", mec=C_MEAS, mew=0.9)[0],
         ax.plot([], [], ls="", marker="o", ms=5.6, mfc="#519ced", mec="white")[0]]
    ax.legend(h, [L("理論解", "analytical solution"), L("井戸のセル(0.16Δx の位置に描く)", "well cell (drawn at 0.16Δx)"), L("ほかのセル", "other cells")],
              loc="lower right", frameon=False, fontsize=8)
    t = np.geomspace(180.0, T_GRID, 80)
    bx.axhline(1.0, color=C_NOTE, lw=1.2, ls=(0, (6, 4)), zorder=2)
    for n, c in zip(names, ramp):
        res = result(*n)
        bx.plot(t / 60, res.at(80.0, t) / theory(base, 80.0, t), color=c, lw=1.9, zorder=4, label=f"Δx = {res.run['dx']:g} m")
    bx.set_xscale("log")
    bx.set_ylim(0.6, 1.3)
    bx.set_xlim(2.8, 50)
    log_axis(bx.xaxis, (3, 6, 12, 24, 47))
    bx.set_xlabel(L("揚水を始めてからの時間 (時間)", "time since the pump was started (h)"))
    bx.set_ylabel(L("計算 ÷ 理論解", "calculated / analytical"))
    bx.set_title(L("(b) 80 m 離れたセルの低下", "(b) Drawdown at the cell 80 m from the well"), loc="left", fontsize=9.2)
    bx.legend(loc="upper right", frameon=False, fontsize=8)
    fig.tight_layout(w_pad=1.6)
    savefig(fig, "grid.svg")


def main():
    table_values()
    table_theory()
    table_end()
    names = [("test", t) for t in mi.TESTS] + [("other", t) for t in mi.TESTS] + [("pen", "grand_island")]
    table_range(names)
    table_well(names)
    table_time(names)
    table_recovery()
    table_sy()
    table_grid()
    if not all(result(*n) for n in PLAN):
        print("\nfigures are drawn after all the runs are finished (make run)")
        return
    fig_setup()
    fig_profile()
    fig_time()
    fig_ratio()
    fig_recovery()
    fig_grid()


if __name__ == "__main__":
    main()
