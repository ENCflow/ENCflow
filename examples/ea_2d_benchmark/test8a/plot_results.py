#!/usr/bin/env python3
"""ea_2d_benchmark/test8a(市街地の雨と 1 点からの流入)の図と数表

  python3 plot_results.py [en|tables]     図(引数なしは figs/ へ日本語、en は en/figs/ へ英語)か、数表(標準出力)

  overview.webp   最大水深と、点 1〜3 の水位、点 2・6 の流速(入口のページにも載せる)
  setup.webp      地形・道路・出力点と、雨と流入の時系列
  spread.webp     水深の分布(20〜300 分後)
  speed.webp      最大流速
  series.svg      出力点の水位と流速
  grid.webp       4 m 格子にしたときの最高水位の差
  sens.svg        感度(格子間隔・近傍の数・支配方程式)
"""
import os
import re
import sys

import matplotlib.colors
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402
import eafig as ef  # noqa: E402
import town  # noqa: E402
from eafig import L, plt  # noqa: E402

BASE = ea2d.Case(HERE)
PTS = town.POINTS
INFLOW = [((town.MANHOLE[0],), (town.MANHOLE[1],))]
CASES = (("dx4", L("格子 4 m", "grid 4 m"), ef.C_DX), ("dx4_4nb", L("格子 4 m・4 近傍", "grid 4 m, 4 neighbours"), ef.C_SCH), ("dx4_li", L("格子 4 m・局所慣性方程式", "grid 4 m, local inertia"), ef.C_EQ))
KW = dict(exag=3, inflow=INFLOW)


def inputs():
    """雨 [(分, mm/h)] と流入 [(分, m³/s)]"""
    with open(os.path.join(HERE, "param.txt")) as f:
        s = f.read()
    r = np.array([[float(v) for v in m] for m in re.findall(r"prval\(:,\d+\) = ([\d.]+), ([\d.]+)", s)])
    with open(os.path.join(ea2d.DATA8, "inflow_8a.csv")) as f:
        q = np.array([[float(v) for v in v.split(",")] for v in list(f)[1:]])
    return r, q


def figures():
    g, z = BASE.grid
    run = [(BASE.points, ef.C_CALC)]
    fig = plt.figure(figsize=(9.6, 4.9))
    a = fig.add_axes((0.0, 0.47, 0.67, 0.5))
    im = ef.plan(a, g, z, BASE.field("H9999"), vmax=0.6, hmin=0.02, pts=PTS, bar=100, title=L("最大水深(▲ は流入)", "maximum depth (▲: inflow)"), **KW)
    ef.colorbar(fig, im, a, L("最大水深 (m)", "maximum depth (m)"), orientation="vertical", pad=0.01, aspect=22, fraction=0.03)
    for n, (k, x) in enumerate(((("8A", "3", "level"), (0, 300)), (("8A", "1", "level"), (0, 120)), (("8A", "2", "level"), (0, 120)), (("8A", "2", "speed"), (0, 120)), (("8A", "6", "speed"), (0, 120)))):
        b = fig.add_axes((0.755, 0.57, 0.245, 0.33) if n == 0 else (0.035 + 0.255 * (n - 1), 0.07, 0.2, 0.28))
        ef.panel(b, k, run, xlim=x)
        b.set_xlabel(L("時間 (分)", "time (min)"), color=ef.C_NOTE, labelpad=1, fontsize=8)
    fig.legend(handles=ef.handles(), loc="upper left", bbox_to_anchor=(0.03, 0.45), ncol=2, frameon=False, fontsize=8.5, borderaxespad=0.1)
    ef.savefig(fig, "overview.webp")

    r, q = inputs()
    road = np.loadtxt(os.path.join(HERE, "input", "rn.txt")) < 0.03
    fig = plt.figure(figsize=(9.6, 3.5))
    a = fig.add_axes((0.0, 0.05, 0.68, 0.9))
    im = ef.plan(a, g, z, z, vmin=21, vmax=38, cmap=plt.get_cmap("YlGn"), hmin=0, pts=PTS, bar=100, title=L("地盤高(灰は道路と歩道、▲ は流入)", "ground elevation (grey: roads and pavements, ▲: inflow)"), alpha=0.85, **KW)
    a.imshow(np.ma.masked_where(~road, np.ones(z.shape)), extent=g.ext, cmap=matplotlib.colors.ListedColormap(["#7d8791"]), interpolation="nearest", alpha=0.75)
    ef.colorbar(fig, im, a, L("地盤高 (m)", "ground elevation (m)"), extend="both", orientation="vertical", pad=0.01, aspect=24, fraction=0.03)
    for n, (v, t, col) in enumerate(((r, L("雨 (mm/h)", "rain (mm/h)"), "#7a9cc0"), (q, L("流入 (m³/s)", "inflow (m³/s)"), ef.C_DX))):
        b = fig.add_axes((0.775, 0.58 - 0.45 * n, 0.225, 0.32))
        b.fill_between(v[:, 0], v[:, 1], color=col, lw=0, alpha=0.85)
        b.set_xlim(0, 60)
        b.set_ylim(0, None)
        ef.tidy(b, t, L("時間 (分)", "time (min)") if n else None)
    ef.savefig(fig, "setup.webp")

    F = [(L("%d 分後", "%d min") % t, BASE.at(60 * t)) for t in (20, 40, 60, 300)]
    ef.maps("spread.webp", g, z, [v for v in F if v[1] is not None], L("水深 (m)", "depth (m)"), 2, 4.7, 0.6, hmin=0.02, pts=PTS, bar=100, **KW)

    fig, a = plt.subplots(figsize=(7.4, 3.1), layout="constrained")
    im = ef.plan(a, g, z, np.where(BASE.field("H9999") > 0.02, BASE.field("V9999"), 0), vmax=2.5, cmap=ef.ORANGES, hmin=0.1, pts=PTS, bar=100, title=L("最大流速", "maximum speed"), **KW)
    ef.colorbar(fig, im, a, L("最大流速 (m/s)", "maximum speed (m/s)"), orientation="vertical", aspect=24, pad=0.01)
    ef.savefig(fig, "speed.webp")

    if ea2d.complete(HERE, ["dx4"], "grid.webp"):
        g4, d, w = grid_difference()
        fig, a = plt.subplots(figsize=(7.4, 3.1), layout="constrained")
        ef.plan(a, g, z, None, pts=PTS, bar=100, title=L("4 m 格子にしたときの、最高水位の差(4 m − 2 m。どちらも浸水する所)", "difference of the highest level on a 4 m grid (4 m − 2 m, where both are wet)"), **KW)
        im = a.imshow(np.ma.masked_where(~w, d), extent=g4.ext, cmap="RdBu_r", vmin=-0.1, vmax=0.1, interpolation="nearest")
        a.set_xlim(*g.ext[:2])
        a.set_ylim(*g.ext[2:])
        ef.colorbar(fig, im, a, L("水位の差 (m)", "difference (m)"), extend="both", orientation="vertical", aspect=24, pad=0.01)
        ef.savefig(fig, "grid.webp")

    ef.sheet("series.svg", ea2d.keys_of("8A"), run, nc=3, w=3.2, legend=ef.handles())

    if not ea2d.complete(HERE, [c for c, *_ in CASES], "sens.svg"):
        return
    v = [(ea2d.Case(HERE, c).points, n, col) for c, n, col in CASES]
    K = [("8A", "1", "level"), ("8A", "2", "level"), ("8A", "2", "speed"), ("8A", "6", "speed")]
    ef.sheet("sens.svg", K, [(p, col) for p, _, col in v] + run, nc=4, hgt=2.0, ncol=5, legend=ef.handles(runs=[(n, col) for _, n, col in v]), lims={k: ((0, 90), None) for k in K})


def town_mean(a, g, g4):
    """2 m 格子の分布を、4 m 格子のセルの平均に直す"""
    k = round(g4.dx / g.dx)
    b = a[g.ny - g4.ny * k:, :g4.nx * k]
    return b.reshape(g4.ny, k, g4.nx, k).mean((1, 3))


def grid_difference():
    """4 m 格子の計算の (格子, 最高水位の 2 m 格子との差, どちらの格子でも浸水するセル)。どちらも 5 時間の計算の最高水位"""
    c, g, h = ea2d.Case(HERE, "dx4"), BASE.grid[0], np.nan_to_num(BASE.field("H9999"))
    g4, h4 = c.grid[0], np.nan_to_num(c.field("H9999"))
    return g4, h4 + np.nan_to_num(c.grid[1]) - town_mean(np.nan_to_num(BASE.field("H9999") + BASE.grid[1]), g, g4), (h4 > 0.02) & (town_mean(h, g, g4) > 0.02)


def until(P, end):
    """系列 P の end 分までの部分"""
    return {n: {k: v[s["t"] <= end + 1e-6] if np.ndim(v) else v for k, v in s.items()} for n, s in P.items()}


def tables():
    g, z = BASE.grid
    P = BASE.points
    ea2d.series_table(["8A"], {"8A": P})
    r, q = inputs()
    A = np.isfinite(z).sum() * g.dx**2
    R, Q = float(np.sum(np.diff(r[:, 0]) * r[:-1, 1])) / 60 / 1000 * A, ea2d.inflow_volume([tuple(v) for v in q], 300)
    V = float(np.nansum(BASE.at(18000))) * g.dx**2
    print("water: rain %.1f m3 (%.1f mm), inflow %.1f m3, stored after 300 min %.1f m3, relative error %+.1e" % (R, R / A * 1000, Q, V, V / (R + Q) - 1))
    pond = np.hypot(g.X - PTS[2][1], g.Y - PTS[2][2]) < 60
    print("water within 60 m of point 3 after 300 min: %.0f %%" % (100 * np.nansum(np.where(pond, BASE.at(18000), 0)) * g.dx**2 / V))
    print("point: ground, highest level, depth (m) and time (min) in the first 15 min (rain) and after (inflow); highest speed (m/s) and time in the same periods; end depth")
    for n, *_ in PTS:
        s, o = P[n], []
        for k in (s["t"] <= 15, s["t"] > 15):
            i, j = np.argmax(np.where(k, s["h"], -1)), np.argmax(np.where(k, s["speed"], -1))
            o += [s["level"][i], s["h"][i], s["t"][i], s["speed"][j], s["t"][j]]
        print("  %s  %.3f   %.3f %.3f %5.1f  %.3f %5.1f |  %.3f %.3f %5.1f  %.3f %5.1f |  %.3f" % ((n, s["z"]) + tuple(o) + (s["h"][-1],)))
    ea2d.sensitivity(["8A"], P, [(c, until(ea2d.Case(HERE, c).points, 90)) for c, *_ in CASES if ea2d.Case(HERE, c).done])
    if ea2d.Case(HERE, "dx4").done:
        g4, d, w = grid_difference()
        print("grid of 4 m: highest level within 3 cm of the 2 m grid in %.0f %% of the cells wet on both; deeper than 0.1 m: %.2f ha (2 m grid %.2f ha), deeper than 0.3 m: %.2f ha (%.2f ha)" % ((
            100 * (abs(d[w]) < 0.03).mean(),) + tuple(np.nansum(c.field("H9999") > a) * c.grid[0].dx**2 / 1e4 for a in (0.1, 0.3) for c in (ea2d.Case(HERE, "dx4"), BASE))))


if __name__ == "__main__":
    ef.run(HERE, figures, tables)
