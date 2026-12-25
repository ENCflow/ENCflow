#!/usr/bin/env python3
"""subsurface_dam: 止水壁を挟む潮汐応答の、計算と観測の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg      止水壁と井戸の断面と、2 つの計算(帯・平面)の配置
  obs.svg        観測された 4 本の井戸の水位(白旗ら 2024 の図 2 から読み取った値)
  ratio.svg      壁の透水係数と、壁を挟む振幅の比(帯の計算・理論・観測)
  series.svg     水位の潮汐の成分の時系列(計算と観測)
  opening.svg    水を通す所からの距離と、振幅の比・位相の遅れ(平面の計算と観測)
  map.webp       振幅の比の分布(平面の計算)

量の定義(数表と README):
  振幅と位相   29 日間(696 時間)の水位に、2 日間隔の 3 次スプライン(ゆっくりした変化)と 5 つの分潮(M2・S2・N2・K1・O1)の
             正弦波を、最小二乗で同時に当てたときの、M2 分潮(12.42 時間)の値
  振幅の比     壁の内陸側の M2 の振幅 ÷ 海側の M2 の振幅。位相の遅れは、内陸側が海側より遅れる時間
  計算の海側の値は、計算に与えた水位(観測の海側の井戸の水位を、出力の時刻に補間したもの)から求める
  理論       薄い壁の周期解: 海側の面の水位 1 に対する、壁(抵抗 K t_w/K_w)と閉じた帯水層(長さ 400 m)の応答。最初のセルの
             中心の値で比べる(make_init.py の帯と同じ形)
  雑音       分潮のない周期(1 日 1.62〜1.84 回と 2.06〜2.30 回)で同じ当てはめをしたときの、振幅の中央値と 90 % 値
終わった計算の結果だけを扱う(runs/<組>/<計算>/done がない計算は、表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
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
C_SEA, C_LAND, C_OPEN, C_STRIP = "#257de0", "#f47230", "#00b894", "#6b4fbb"      # 海側・内陸側・平面・帯
C_RAMP = ("#84b9f3", "#257de0", "#0e3d7e")                                      # 帯水層の透水係数(小さい順)
C_TEXT, C_NOTE, C_GRID, C_EDGE = "#191919", "#555555", "#dddddd", "#4d4d4d"
C_WATER, C_GROUND, C_BASE = "#cce3fd", "#e6dfd3", "#b9b2a4"
PERIOD = {"M2": 12.4206012, "S2": 12.0, "N2": 12.65834751, "K1": 23.93447213, "O1": 25.81933871}   # 分潮の周期 (h)
SPAN, KNOT = 29.0, 2.0            # 解析の長さと、スプラインの節点の間隔 (日)
WINS = (0.0, 5.0, 10.0)           # 観測の解析の始まり (日)
WIN = 5.0                         # 計算と比べる解析の始まり (日)
PAIRS = {"W": ("Wd", "Wu"), "E": ("Ed", "Eu")}
PAPER = {"W": (3.8e-9, 1.3e-8), "E": (4.9e-7, 5.8e-7)}      # 白旗ら (2024) の表 1、反射を考慮した推定値の幅 (m/s)
DESIGN = (6.0e-9, 1.0e-8)         # 通常の止水壁の透水係数(文献値・設計値。白旗ら 2024)


def L(ja, en):
    return en if EN else ja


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


def harmonics(t, v, start, extra=None):
    """時刻 t (日) の値 v(先頭の軸が時刻)の、start から SPAN 日間の分潮。{分潮: 複素振幅 A e^(−iφ)}(値 = A cos(ωt − φ))"""
    per = dict(PERIOD, **({"X": extra} if extra else {}))
    keep = (t >= start) & (t < start + SPAN) & np.isfinite(v.reshape(len(t), -1)).all(axis=1)
    t, v = t[keep], v[keep]
    cols = [bsplines(t, start, start + SPAN)]
    for p in per.values():
        w = 2.0 * math.pi * 24.0 / p
        cols += [np.cos(w * t)[:, None], np.sin(w * t)[:, None]]
    x = np.linalg.lstsq(np.hstack(cols), v.reshape(len(t), -1), rcond=None)[0]
    n = cols[0].shape[1]
    return {c: (x[n + 2 * i] - 1j * x[n + 2 * i + 1]).reshape(v.shape[1:]) for i, c in enumerate(per)}


def compare(land, sea, c="M2"):
    """振幅の比 (%) と位相の遅れ (h)"""
    q = land[c] / sea[c]
    lag = -np.angle(q) / (2.0 * math.pi) * PERIOD[c]
    return 100.0 * np.abs(q), np.where(lag < -1.0, lag + PERIOD[c], lag)


OBS = {w: np.array(v).T for w, v in mi.OBS.items()}          # {井戸: (日, 水位)}


def noise(well):
    """分潮のない周期での見かけの振幅 (m) の中央値と 90 % 値"""
    t, v = OBS[well]
    a = [abs(harmonics(t, v, WIN, 24.0 / f)["X"]) for f in np.concatenate([np.arange(1.62, 1.86, 0.02), np.arange(2.06, 2.32, 0.02)])]
    return float(np.median(a)), float(np.quantile(a, 0.9))


def sea_level(well, t):
    """計算に与えた海側の水位(最初の読み取りより前は、最初の値)"""
    return np.interp(t, *OBS[well])


# ---------------------------------------------------------------- 計算
def read_run(tag, calc):
    """(時刻 (日), 地下水位 (m)[時刻][行][列])。終わっていない計算は None"""
    d = os.path.join(HERE, "runs", tag, calc)
    if not os.path.isfile(os.path.join(d, "done")):
        return None
    files = [f for f in sorted(glob.glob(os.path.join(d, "result", "Hg*.bil"))) if int(f[-8:-4]) < 9000]   # 9998 と 9999 は終わりの状態
    ny = mi.STRIP["nin"] + 1 if tag == "strip" else mi.OPENING["nin"] + 1
    step = 1800.0 if tag == "strip" else 3600.0                                  # param_<組>.txt の dt_file
    h = np.array([np.fromfile(f, "<f4") for f in files], float) / mi.SY + mi.BASE
    return np.arange(len(files)) * step / 86400.0, h.reshape(len(files), ny, -1)


def thin_wall(k, kw, well):
    """薄い壁の周期解の、最初のセルの中心の複素振幅(海側の水位を与えるセルの中心を 1 とする。M2)"""
    dx, length, b = mi.STRIP["dx"], mi.STRIP["dx"] * mi.STRIP["nin"], mi.mean(well) - mi.BASE
    mu = (1 + 1j) * math.sqrt(2.0 * math.pi / (PERIOD["M2"] * 3600.0) * mi.SY / (2.0 * k * b))
    r = 1.0 / (1.0 + mu * np.tanh(mu * length) * (k * mi.T_WALL / kw + 0.5 * dx))
    return r * np.cosh(mu * (length - 0.5 * dx)) / np.cosh(mu * length)


def strip_results():
    """{計算: [(井戸, 壁の透水係数, 比 (%), 遅れ (h), 理論の比, 理論の遅れ)]}"""
    out = {}
    for (tag, calc), k in mi.RUNS.items():
        run = read_run(tag, calc) if tag == "strip" else None
        if run is None:
            continue
        t, h = run
        sea = {w: harmonics(t, sea_level(w, t), WIN) for w in ("Wd", "Ed")}
        land = harmonics(t, h[:, 1, ::2], WIN)
        rows = []
        for n, (w, kw) in enumerate(mi.STRIPS):
            r, q = compare({"M2": land["M2"][n]}, sea[w])
            th = thin_wall(k, kw, w)
            rows.append((w, kw, float(r), float(q), 100.0 * abs(th), -np.angle(th) / (2.0 * math.pi) * PERIOD["M2"]))
        out[calc] = rows
    return out


def opening_results():
    """{計算: (比 (%)[行][列], 遅れ (h)[行][列])}。行は壁の内陸側の 30 行"""
    out = {}
    for tag, calc in mi.RUNS:
        run = read_run(tag, calc) if tag == "opening" else None
        if run is not None:
            t, h = run
            out[calc] = compare(harmonics(t, h[:, 1:], WIN), harmonics(t, sea_level("Ed", t), WIN))
    return out


def match(r, q, obs):
    """孔から壁の面に垂直に離れて、振幅の比が観測の値 obs (%) と同じになる距離 (m) と、そこでの位相の遅れ (h)"""
    n0 = mi.OPENING["half"]
    x = (np.arange(len(r)) + 0.5) * mi.OPENING["dx"]
    d = float(np.interp(-math.log(obs), -np.log(r[:, n0]), x))
    return d, float(np.interp(d, x, q[:, n0]))


def tables(strip, opening):
    print("Observed M2 constituent (read off Fig. 2 of Shirahata et al. 2024; %g-day windows)" % SPAN)
    print("  start (day)   amplitude (mm):  Wd     Wu     Ed     Eu     Wu/Wd (%)   Eu/Ed (%)   lag of Eu (h)")
    res = {}
    for a in WINS:
        g = {w: harmonics(*OBS[w], a) for w in OBS}
        rw, re = compare(g["Wu"], g["Wd"]), compare(g["Eu"], g["Ed"])
        res[a] = (float(rw[0]), float(re[0]), float(re[1]))
        print("  %8.0f                  " % a + " ".join("%6.1f" % (1e3 * abs(g[w]["M2"])) for w in ("Wd", "Wu", "Ed", "Eu"))
              + "   %7.2f     %7.2f      %7.2f" % res[a])
    nz = {w: noise(w) for w in OBS}
    print("  apparent amplitude at periods without tide (mm), median / 90 %: " + ", ".join("%s %.2f / %.2f" % (w, *(1e3 * q for q in nz[w])) for w in OBS))
    print("  mean level (m): " + ", ".join("%s %.3f" % (w, mi.mean(w)) for w in OBS))
    print("\nStrip runs: M2 amplitude ratio (%) and lag (h) in the first cell inland of the wall")
    for calc, rows in strip.items():
        k = mi.RUNS[("strip", calc)]
        print("  aquifer K = %.1e m/s (K Sy/b = %.2e 1/s)" % (k, k * mi.SY / (mi.mean("Ed") - mi.BASE)))
        for w, kw, r, q, rt, qt in rows:
            print("    wall K = %.1e m/s (%s)   ratio %7.3f   lag %5.2f   theory %7.3f %5.2f   model/theory %.3f" % (kw, w, r, q, rt, qt, r / rt))
        lo, hi = min(v[1] for v in res.values()), max(v[1] for v in res.values())
        e = [(kw, r) for w, kw, r, *_ in rows if w == "Ed"]
        inv = [math.exp(np.interp(math.log(v), [math.log(r) for _, r in e], [math.log(kw) for kw, _ in e])) for v in (lo, hi)]
        print("    wall K giving the observed ratio of %.1f-%.1f %%: %.1e-%.1e m/s" % (lo, hi, *inv))
    print("\nOpening runs: M2 amplitude ratio (%) and lag (h) against the distance r from the opening, along the normal to the wall")
    n0, dx = mi.OPENING["half"], mi.OPENING["dx"]
    js = (0, 1, 2, 3, 4, 5, 7, 9, 14, 19)
    print("  r (m)           " + " ".join("%11.0f" % ((j + 0.5) * dx) for j in js))
    for calc, (r, q) in opening.items():
        print("  %-7s         " % calc + " ".join("%5.2f %5.2f" % (r[j, n0], q[j, n0]) for j in js))
    print("  distance at which the ratio equals the observed one, and the lag there (observed lag %.2f-%.2f h)"
          % (min(v[2] for v in res.values()), max(v[2] for v in res.values())))
    for calc, (r, q) in opening.items():
        c, lam, loss = mi.opening_wall(calc)
        m = [match(r, q, f(v[1] for v in res.values())) for f in (max, min)]
        print("  %-7s   opening %.4f m2/s   r = %.0f-%.0f m   lag %.2f-%.2f h" % (calc, c, m[0][0], m[1][0], m[0][1], m[1][1]))
    return res, nz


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


def fig_setup():
    fig, ax = plt.subplots(1, 3, figsize=(12.2, 4.3), gridspec_kw={"width_ratios": [1.15, 1.0, 1.15], "wspace": 0.24})
    a = ax[0]                                                      # (a) 断面
    top = 6.0
    a.add_patch(Rectangle((-60, mi.BASE), 150, top - mi.BASE, fc=C_GROUND, ec="none"))
    a.add_patch(Rectangle((-60, mi.BASE - 5), 150, 5, fc=C_BASE, ec="none"))
    for x0, w, c, name in ((-60, 60, C_SEA, "Ed"), (0, 90, C_LAND, "Eu")):
        v = [q for _, q in mi.OBS[name]]
        a.add_patch(Rectangle((x0, min(v)), w, max(v) - min(v), fc=c, alpha=0.25, ec="none"))
        a.plot([x0, x0 + w], [mi.mean(name)] * 2, color=c, lw=1.4)
    a.plot([0, 0], [mi.BASE, mi.CREST], color=C_EDGE, lw=3.2, solid_capstyle="butt")
    for x, name, c in ((-14, "Ed", C_SEA), (14, "Eu", C_LAND)):
        a.plot([x, x], [-28, top + 1.5], color=C_TEXT, lw=1.0)
        a.plot([x], [mi.mean(name)], marker="v", color=c, ms=6)
        a.text(x, top + 2.0, name, ha="center", va="bottom", color=C_TEXT)
    a.text(0, top + 2.0, L("止水壁", "wall"), ha="center", va="bottom", color=C_TEXT)
    note(a, 18, -15, L("壁: 厚さ 0.55 m、\n天端 +4 m。健全な所の\n透水係数は\n6×10⁻⁹〜1×10⁻⁸ m/s\n\n東の組の近くでは、\n横ボーリング孔が壁を貫く\n(高さと位置は不明)",
                       "wall: 0.55 m thick,\ncrest +4 m, sound parts\n6×10⁻⁹ to 1×10⁻⁸ m/s\n\nnear the east pair a\nhorizontal borehole\npierces the wall (height\nand position unknown)"), va="center")
    note(a, -58, 4.6, L("海側", "sea side"), va="center")
    note(a, 88, 4.6, L("貯留域", "reservoir"), ha="right", va="center")
    note(a, 88, mi.BASE - 2.5, L("不透水の基盤(−40 m は仮定)", "impervious base (−40 m is assumed)"), ha="right", va="center", color=C_TEXT)
    a.set_xlim(-60, 90)
    a.set_ylim(mi.BASE - 5, 12)
    a.set_xticks([])
    a.set_ylabel(L("標高 (m)", "elevation (m)"))
    a.set_title(L("(a) 止水壁を挟む井戸の組(東の組の水位)", "(a) wells on the two sides of the wall (east pair)"), loc="left", fontsize=8.5)

    a = ax[1]                                                      # (b) 帯
    dx, n = mi.STRIP["dx"], mi.STRIP["nin"]
    for m, (w, kw) in enumerate(mi.STRIPS):
        x = 2 * m
        a.add_patch(Rectangle((x, 0), 1, n * dx, fc=C_GROUND, ec="none"))
        a.add_patch(Rectangle((x, -14), 1, 14, fc=C_SEA, ec="none"))
        a.plot([x, x + 1], [0, 0], color=C_EDGE, lw=2.4, solid_capstyle="butt")
        a.text(x + 0.5, 200, "%.1e" % kw, rotation=90, ha="center", va="center", color=C_TEXT, fontsize=7.5)
        a.text(x + 0.5, -20, w, ha="center", va="bottom", color=C_TEXT, fontsize=7.5)
    a.set_xlim(-0.4, 2 * len(mi.STRIPS) - 0.6)
    a.set_ylim(n * dx + 6, -44)
    a.set_xticks([])
    a.set_ylabel(L("壁からの距離 (m)", "distance from the wall (m)"))
    a.set_title(L("(b) 帯: 一様に漏れる壁(数字は壁の透水係数、m/s)", "(b) strips: uniformly leaky wall (wall K in m/s)"), loc="left", fontsize=8.5)

    a = ax[2]                                                      # (c) 平面
    dx, n, half = mi.OPENING["dx"], mi.OPENING["nin"], mi.OPENING["half"]
    wd = (half + 0.5) * dx
    a.add_patch(Rectangle((-wd, 0), 2 * wd, n * dx, fc=C_GROUND, ec="none"))
    a.add_patch(Rectangle((-wd, -14), 2 * wd, 14, fc=C_SEA, ec="none"))
    a.plot([-wd, wd], [0, 0], color=C_EDGE, lw=2.4, solid_capstyle="butt")
    a.plot([-0.5 * dx, 0.5 * dx], [0, 0], color=C_LAND, lw=4.5, solid_capstyle="butt")
    a.annotate(L("水を通す 1 セル(幅 10 m)", "one open cell (10 m wide)"), (0, 2), (0, 60), ha="center", va="center", color=C_TEXT, fontsize=8,
               arrowprops=dict(arrowstyle="->", color=C_TEXT, lw=0.9))
    note(a, 0, 175, L("帯水層(10 m セル、61 × 30)\n端は流れのない境界", "aquifer (10-m cells, 61 × 30)\nno flow across the outer edges"), ha="center", va="center")
    a.text(0, -20, L("海側の水位(Ed)", "level on the sea side (Ed)"), ha="center", va="bottom", color=C_TEXT, fontsize=7.5)
    a.set_xlim(-wd - 8, wd + 8)
    a.set_ylim(n * dx + 6, -44)
    a.set_xlabel(L("壁に沿った距離 (m)", "distance along the wall (m)"))
    a.set_ylabel(L("壁からの距離 (m)", "distance from the wall (m)"))
    a.set_title(L("(c) 平面: 1 か所だけが漏れる壁", "(c) plan: wall that leaks at one place"), loc="left", fontsize=8.5)
    for a in ax:
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
    savefig(fig, "setup.svg")


def dates(ax):
    """横軸(2023-09-11 からの日数)を日付で示す"""
    ax.set_xticks([0, 10, 20, 30, 40])
    ax.set_xticklabels(["9/11", "9/21", "10/1", "10/11", "10/21"] if not EN else ["11 Sep", "21 Sep", "1 Oct", "11 Oct", "21 Oct"])


def fig_obs():
    fig, ax = plt.subplots(2, 1, figsize=(9.2, 5.0), sharex=True, gridspec_kw={"hspace": 0.28})
    titles = {"W": L("(a) 西の組: 通常の止水壁", "(a) west pair: normal wall"),
              "E": L("(b) 東の組: 横ボーリング孔が貫く止水壁", "(b) east pair: wall pierced by a horizontal borehole")}
    for a, (p, (sea, land)) in zip(ax, PAIRS.items()):
        for w, c, name in ((land, C_LAND, L("内陸側 ", "inland, ") + land), (sea, C_SEA, L("海側 ", "sea side, ") + sea)):
            t, v = OBS[w]
            a.plot(t, v, color=c, lw=1.1)
            a.text(40.4, np.nanmean(v[t > 38]), name, color=C_TEXT, va="center", fontsize=8)
            a.plot([40.05, 40.3], [np.nanmean(v[t > 38])] * 2, color=c, lw=2.0, clip_on=False)
        a.set_xlim(0, 40)
        a.set_ylim(-0.2, 4.0)
        a.set_ylabel(L("地下水位 (m)", "water level (m)"))
        a.set_title(titles[p], loc="left", fontsize=8.5)
        dates(a)
        grid(a)
    savefig(fig, "obs.svg")


def fig_ratio(strip, res, nz):
    fig, a = plt.subplots(figsize=(7.8, 5.2))
    kws = np.logspace(math.log10(3.2e-9), math.log10(5e-6), 200)
    a.axvspan(*DESIGN, color="#eeeeee", lw=0, zorder=0)
    a.text(math.sqrt(DESIGN[0] * DESIGN[1]), 62, L("通常の壁\n(文献・設計値)", "normal wall\n(literature,\ndesign)"), ha="center", va="top", color=C_NOTE, fontsize=7.5)
    lim = 100.0 * nz["Wu"][1] / abs(harmonics(*OBS["Wd"], WIN)["M2"])
    a.axhline(lim, color=C_NOTE, lw=0.9, ls=(0, (4, 3)))
    a.text(4.8e-6, lim * 0.93, L("潮汐と見分けられる下限(%.1f %%)" % lim, "smallest ratio that can be told from noise (%.1f %%)" % lim), ha="right", va="top", color=C_NOTE, fontsize=7.5)
    for c, (calc, rows) in zip(C_RAMP, strip.items()):
        k = mi.RUNS[("strip", calc)]
        a.plot(kws, [100.0 * abs(thin_wall(k, q, "Ed")) for q in kws], color=c, lw=1.3, zorder=3)
        a.plot([r[1] for r in rows], [r[2] for r in rows], ls="none", marker="o", ms=6, color=c, mec="white", mew=0.8, zorder=4)
        a.text(kws[0] * 0.96, 100.0 * abs(thin_wall(k, kws[0], "Ed")), "K = %.1e" % k, color=C_TEXT, ha="right", va="center", fontsize=7.5)
    for p, i in (("W", 0), ("E", 1)):
        v = [q[i] for q in res.values()]
        x, y = math.sqrt(PAPER[p][0] * PAPER[p][1]), math.sqrt(min(v) * max(v))
        a.errorbar([x], [y], xerr=[[x - PAPER[p][0]], [PAPER[p][1] - x]], yerr=[[y - min(v)], [max(v) - y]], fmt="s", ms=7, color=C_LAND,
                   mfc=C_LAND if p == "E" else "white", mec="white" if p == "E" else C_LAND, mew=0.8 if p == "E" else 1.6, elinewidth=2.0, capsize=3, zorder=6)
        a.text(x * (2.0 if p == "W" else 1.35), y * (0.9 if p == "W" else 0.72), L("西の組(雑音と同じ大きさ)" if p == "W" else "東の組", "west pair (as small as the noise)" if p == "W" else "east pair"),
               ha="left", va="center", color=C_TEXT, fontsize=8)
    a.plot([], [], color=C_RAMP[1], lw=1.3, label=L("理論(薄い壁の周期解)。K は帯水層の透水係数 (m/s)", "theory (periodic solution, thin wall); K: aquifer (m/s)"))
    a.plot([], [], ls="none", marker="o", ms=6, color=C_RAMP[1], mec="white", label="ENCflow")
    a.errorbar([], [], xerr=1, yerr=1, fmt="s", ms=7, color=C_LAND, mec="white", capsize=3, label=L("観測の比と、白旗ら (2024) が求めた透水係数", "observed ratio, and K by Shirahata et al. (2024)"))
    a.set_xscale("log")
    a.set_yscale("log")
    a.set_xlim(9e-10, 5e-6)
    a.set_ylim(0.03, 70)
    a.yaxis.set_major_locator(FixedLocator([0.03, 0.1, 0.3, 1, 3, 10, 30]))
    a.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "%g" % v))
    a.yaxis.set_minor_formatter(NullFormatter())
    a.set_xlabel(L("止水壁の透水係数 (m/s)", "hydraulic conductivity of the wall (m/s)"))
    a.set_ylabel(L("壁を挟む M2 分潮の振幅の比 (%)", "M2 amplitude ratio across the wall (%)"))
    a.legend(loc="lower right", frameon=False, fontsize=7.8, bbox_to_anchor=(1.0, 0.02))
    grid(a)
    savefig(fig, "ratio.svg")


def tidal(t, v):
    """25 時間(24.84 h = 太陰日)の移動平均を引いた、潮汐の成分"""
    ok = np.isfinite(v)
    tt = np.arange(t[0], t[-1], 1.0 / 96.0)
    x = np.interp(tt, t[ok], v[ok])
    c = np.concatenate([[0.0], np.cumsum(0.5 * (x[1:] + x[:-1]))]) / 96.0
    half = 0.5 * 2.0 * PERIOD["M2"] / 24.0
    out = np.full_like(x, np.nan)
    k = (tt >= tt[0] + half) & (tt <= tt[-1] - half)
    out[k] = x[k] - (np.interp(tt[k] + half, tt, c) - np.interp(tt[k] - half, tt, c)) / (2.0 * half)
    return tt, out


def fig_series(opening, res):
    a0, a1 = 14.0, 24.0
    fig, ax = plt.subplots(3, 1, figsize=(9.2, 6.4), sharex=True, gridspec_kw={"hspace": 0.34})
    sets = [("Ed", None, 1.0, "m"), ("Eu", "E", 100.0, "cm"), ("Wu", "W", 100.0, "cm")]
    tt = {("strip", "k2.2e-4"): read_run("strip", "k2.2e-4"), ("opening", "k2.0e-3"): read_run("opening", "k2.0e-3")}
    names = [m for m in mi.STRIPS]
    for a, (w, p, f, unit) in zip(ax, sets):
        t, v = tidal(*OBS[w])
        a.plot(t, f * v, color=C_TEXT, lw=1.0, label=L("観測 ", "observed, ") + w)
        if p == "E":
            run = tt[("strip", "k2.2e-4")]
            if run:
                n = names.index(("Ed", 5.4e-7))
                a.plot(*(lambda q: (q[0], f * q[1]))(tidal(run[0], run[1][:, 1, 2 * n])), color=C_STRIP, lw=1.5, label=L("計算: 一様に漏れる壁(5.4×10⁻⁷ m/s)", "model: uniform leak (5.4×10⁻⁷ m/s)"))
            run = tt[("opening", "k2.0e-3")]
            if run:
                j = int(match(*opening["k2.0e-3"], np.mean([v[1] for v in res.values()]))[0] / mi.OPENING["dx"])
                a.plot(*(lambda q: (q[0], f * q[1]))(tidal(run[0], run[1][:, j + 1, mi.OPENING["half"]])), color=C_OPEN, lw=1.5,
                       label=L("計算: 1 か所が漏れる壁から %.0f m" % ((j + 0.5) * mi.OPENING["dx"]), "model: %.0f m from one open cell" % ((j + 0.5) * mi.OPENING["dx"])))
        if p == "W":
            run = tt[("strip", "k2.2e-4")]
            if run:
                n = names.index(("Wd", 1.0e-8))
                a.plot(*(lambda q: (q[0], f * q[1]))(tidal(run[0], run[1][:, 1, 2 * n])), color=C_STRIP, lw=1.5, label=L("計算: 設計値の壁(1×10⁻⁸ m/s)", "model: design value of the wall (1×10⁻⁸ m/s)"))
        a.set_xlim(a0, a1)
        a.set_ylabel(L("水位の変動 (%s)" % unit, "level (%s)" % unit))
        a.legend(loc="upper right", ncol=3, frameon=False, fontsize=7.8, bbox_to_anchor=(1.0, 1.22))
        grid(a)
    ax[0].set_title(L("(a) 海側の井戸(東)", "(a) sea side (east)"), loc="left", fontsize=8.5)
    ax[1].set_title(L("(b) 内陸側の井戸(東)", "(b) inland (east)"), loc="left", fontsize=8.5)
    ax[2].set_title(L("(c) 内陸側の井戸(西)", "(c) inland (west)"), loc="left", fontsize=8.5)
    for a in ax[1:]:
        a.set_ylim(-7.5, 7.5)
        a.yaxis.set_major_locator(FixedLocator([-5, 0, 5]))
    ax[2].set_xticks(range(int(a0), int(a1) + 1, 2))
    ax[2].set_xticklabels(["9/25", "9/27", "9/29", "10/1", "10/3", "10/5"] if not EN else ["25 Sep", "27 Sep", "29 Sep", "1 Oct", "3 Oct", "5 Oct"])
    savefig(fig, "series.svg")


def fig_opening(opening, res):
    fig, ax = plt.subplots(1, 2, figsize=(10.4, 4.3), gridspec_kw={"wspace": 0.24})
    n0, dx = mi.OPENING["half"], mi.OPENING["dx"]
    r = (np.arange(mi.OPENING["nin"]) + 0.5) * dx
    styles = {"k1.0e-3": (C_RAMP[0], "-", "1×10⁻³ m/s"), "k2.0e-3": (C_RAMP[1], "-", "2×10⁻³ m/s"), "k4.0e-3": (C_RAMP[2], "-", "4×10⁻³ m/s"),
              "half": (C_RAMP[0], (0, (3, 2)), L("1×10⁻³ m/s、流量を半分とみなす", "1×10⁻³ m/s, half the flow"))}
    obs = np.mean([v[1] for v in res.values()])
    for i, a in enumerate(ax):
        v = [q[1 + i] for q in res.values()]
        a.axhspan(min(v), max(v), color="#f9d9c7", lw=0, zorder=1)
        a.text(149, max(v) * (1.05 if i == 0 else 1.0) + (0.0 if i == 0 else 0.05), L("観測(東の組)", "observed (east pair)"), ha="right", va="bottom", color=C_NOTE, fontsize=7.5)
        for calc, (c, ls, name) in styles.items():
            if calc in opening:
                k = r <= 150
                a.plot(r[k], opening[calc][i][k, n0], color=c, ls=ls, marker="o", ms=5, mec="white", mew=0.6, lw=1.4, label=name, zorder=3)
                d, q = match(*opening[calc], obs)
                a.plot([d], [obs if i == 0 else q], ls="none", marker="o", ms=10, mfc="none", mec=C_LAND, mew=1.6, zorder=5,
                       label=L("比が観測と同じになる所", "where the ratio is as observed") if calc == "half" else None)
        a.set_xlim(0, 150)
        a.set_xlabel(L("水を通す所からの距離 (m)", "distance from the open cell (m)"))
        grid(a)
    ax[0].set_yscale("log")
    ax[0].set_ylim(1, 40)
    ax[0].yaxis.set_major_locator(FixedLocator([1, 2, 5, 10, 20, 40]))
    ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: "%g" % v))
    ax[0].yaxis.set_minor_formatter(NullFormatter())
    ax[0].set_ylabel(L("M2 分潮の振幅の比 (%)", "M2 amplitude ratio (%)"))
    ax[0].set_title(L("(a) 振幅の比", "(a) amplitude ratio"), loc="left", fontsize=8.5)
    ax[1].set_ylim(0, 6)
    ax[1].set_ylabel(L("位相の遅れ (h)", "phase lag (h)"))
    ax[1].set_title(L("(b) 位相の遅れ", "(b) phase lag"), loc="left", fontsize=8.5)
    ax[0].legend(title=L("帯水層の透水係数", "aquifer K"), frameon=False, fontsize=7.8, title_fontsize=7.8, loc="upper right", bbox_to_anchor=(1.02, 1.03))
    savefig(fig, "opening.svg")


def fig_map(opening, res):
    if "k2.0e-3" not in opening:
        return
    r = opening["k2.0e-3"][0]
    dx, half = mi.OPENING["dx"], mi.OPENING["half"]
    x, y = (np.arange(r.shape[1]) - half) * dx, (np.arange(r.shape[0]) + 0.5) * dx
    fig, a = plt.subplots(figsize=(8.6, 4.4))
    cm = LinearSegmentedColormap.from_list("ratio", ["#f3f8fe", "#cce3fd", "#84b9f3", "#257de0", "#0e3d7e"])
    im = a.pcolormesh(x, y, np.maximum(r, 0.2), cmap=cm, norm=LogNorm(0.2, 25), shading="nearest", rasterized=True)
    cs = a.contour(x, y, r, levels=[1, 2, 5], colors=C_EDGE, linewidths=0.8)
    a.clabel(cs, fmt=lambda v: "%g %%" % v, fontsize=7.5, inline_spacing=3)
    obs = np.mean([v[1] for v in res.values()])
    a.contour(x, y, r, levels=[obs], colors=C_LAND, linewidths=1.8)
    j = int(np.argmin(np.abs(r[:, half] - obs)))
    a.annotate(L("観測と同じ比(%.1f %%)" % obs, "ratio as observed (%.1f %%)" % obs), (10, y[j]), (95, 30), color=C_TEXT, fontsize=8, va="center",
               arrowprops=dict(arrowstyle="->", color=C_LAND, lw=1.0))
    a.plot([x[0] - 0.5 * dx, x[-1] + 0.5 * dx], [0, 0], color=C_EDGE, lw=3.0, solid_capstyle="butt", clip_on=False)
    a.plot([-0.5 * dx, 0.5 * dx], [0, 0], color=C_LAND, lw=5.0, solid_capstyle="butt", clip_on=False, zorder=5)
    a.set_aspect("equal")
    a.set_xlim(x[0] - 0.5 * dx, x[-1] + 0.5 * dx)
    a.set_ylim(r.shape[0] * dx, 0)
    a.set_xlabel(L("壁に沿った距離 (m)", "distance along the wall (m)"))
    a.set_ylabel(L("壁からの距離 (m)", "distance from the wall (m)"))
    cb = fig.colorbar(im, ax=a, shrink=0.78, pad=0.02, ticks=[0.2, 0.5, 1, 2, 5, 10, 20], format=FuncFormatter(lambda v, _: "%g" % v))
    cb.ax.yaxis.set_minor_formatter(NullFormatter())
    cb.set_label(L("M2 分潮の振幅の比 (%)", "M2 amplitude ratio (%)"))
    savefig(fig, "map.webp")


def main():
    strip, opening = strip_results(), opening_results()
    res, nz = tables(strip, opening)
    fig_setup()
    fig_obs()
    if strip:
        fig_ratio(strip, res, nz)
    if opening:
        fig_opening(opening, res)
        fig_map(opening, res)
    if strip or opening:
        fig_series(opening, res)


if __name__ == "__main__":
    main()
