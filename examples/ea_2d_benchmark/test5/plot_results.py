#!/usr/bin/env python3
"""ea_2d_benchmark/test5(谷の氾濫)の図と数表

  python3 plot_results.py [en|tables]     図(引数なしは figs/ へ日本語、en は en/figs/ へ英語)か、数表(標準出力)

  overview.webp  最大水深と、点 1・5 の水位、点 3・4 の流速(入口のページにも載せる)
  maps.webp      最大水深・最大流速・先端の位置(30 分ごと)
  profile.svg    谷に沿った最高水位と最大流速
  series.svg     出力点の水位と流速
  sens.svg       感度(近傍の数・支配方程式)
"""
import heapq
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402
import eafig as ef  # noqa: E402
from eafig import L, plt  # noqa: E402
from make_inputs import LINE  # noqa: E402

BASE = ea2d.Case(HERE)
PTS = ea2d.points("5")
INFLOW = [tuple(zip(*LINE))]
CASES = (("4nb", L("4 近傍", "4 neighbours"), ef.C_SCH), ("li", L("局所慣性方程式", "local inertia"), ef.C_EQ))
WIN = (232300, 245300, 829950, 841250)


def path(c):
    """流入の線から谷の下流端の窪みの最も低い所まで、最大水深の深い所をたどる道 (j, i) と、道に沿った距離 (m)"""
    g, z = c.grid
    h = np.nan_to_num(c.field("H9999"))
    a = np.mean(LINE, 0)
    s = tuple(np.unravel_index(np.argmin(np.where(np.isfinite(z), np.hypot(g.X - a[0], g.Y - a[1]), 1e9)), z.shape))
    e = tuple(np.unravel_index(np.nanargmin(np.where(np.hypot(g.X - PTS[4][1], g.Y - PTS[4][2]) < 1500, z, np.nan)), z.shape))
    cost, back, heap = {s: 0.0}, {}, [(0.0, s)]
    while heap:
        d, (j, i) = heapq.heappop(heap)
        if (j, i) == e:
            break
        if d > cost[j, i]:
            continue
        for v in (-1, 0, 1):
            for u in (-1, 0, 1):
                q = j + v, i + u
                if (u or v) and 0 <= q[0] < g.ny and 0 <= q[1] < g.nx and h[q] > 0.05:
                    w = d + np.hypot(u, v) / (0.3 + h[q])**3
                    if w < cost.get(q, 1e9):
                        cost[q], back[q] = w, (j, i)
                        heapq.heappush(heap, (w, q))
    p = [e]
    while p[-1] != s:
        p.append(back[p[-1]])
    j, i = np.array(p[::-1]).T
    k = np.arange(len(i))                                     # 距離は、道をならした線(前後 5 セルの平均)に沿って測る
    x, y = (np.array([v[max(m - min(5, m, len(k) - 1 - m), 0):m + min(5, m, len(k) - 1 - m) + 1].mean() for m in k]) for v in (g.xc[i], g.yc[j]))
    return j, i, np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]


def reach(c, d=0.1):
    """先端の位置: 水深が初めて d m を超えた出力の時刻 (h)。超えない所は nan"""
    g, z = c.grid
    t = np.full(z.shape, np.nan)
    for n in range(1, 13):
        h = np.nan_to_num(c.at(1800 * n))
        t = np.where(np.isnan(t) & (h > d), n / 2, t)
    return t


def figures():
    g, z = BASE.grid
    run, top = [(BASE.points, ef.C_CALC)], BASE.field("H9999")
    kw = dict(exag=1.5, win=WIN, inflow=INFLOW, unit=("km", 1000), at=(0.05, 0.06))
    fig = plt.figure(figsize=(9.6, 3.7))
    a = fig.add_axes((0.0, 0.1, 0.42, 0.84))
    im = ef.plan(a, g, z, top, vmax=6, hmin=0.1, pts=PTS, bar=2000, title=L("最大水深(橙は流入)", "maximum depth (orange: inflow)"), **kw)
    ef.colorbar(fig, im, a, L("最大水深 (m)", "maximum depth (m)"))
    for n, (k, x) in enumerate(((("5", "1", "level"), (0, 6)), (("5", "5", "level"), (0, 15)), (("5", "4", "speed"), (0, 6)), (("5", "3", "speed"), (0, 6)))):
        b = fig.add_axes((0.5 + 0.265 * (n % 2), 0.56 if n < 2 else 0.1, 0.22, 0.31))
        ef.panel(b, k, run, xlim=x)
        if n > 1:
            b.set_xlabel(L("時間 (h)", "time (h)"), color=ef.C_NOTE, labelpad=1, fontsize=8)
    fig.legend(handles=ef.handles(both=True), loc="upper left", bbox_to_anchor=(0.44, 1.015), ncol=3, frameon=False, fontsize=7.6, borderaxespad=0.1, columnspacing=1.0, handlelength=1.4)
    ef.savefig(fig, "overview.webp")

    fig, axs = plt.subplots(1, 3, figsize=(9.8, 3.7), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, h_pad=0.03)
    im = ef.plan(axs[0], g, z, top, vmax=6, hmin=0.1, pts=PTS, bar=2000, title=L("最大水深", "maximum depth"), **kw)
    iv = ef.plan(axs[1], g, z, np.where(top > 0.1, BASE.field("V9999"), 0), vmax=6, hmin=0.02, cmap=ef.ORANGES, pts=PTS, label=False, title=L("最大流速", "maximum speed"), **kw)
    ir = ef.plan(axs[2], g, z, np.nan_to_num(reach(BASE)), vmin=0.25, vmax=4.25, hmin=0.1, cmap=ef.PURPLES.resampled(8), pts=PTS, label=False, title=L("水が届いた時刻(30 分ごとの出力から)", "arrival of the water (from output every 30 min)"), **kw)
    ef.colorbar(fig, im, axs[0], "(m)")
    ef.colorbar(fig, iv, axs[1], "(m/s)")
    ef.colorbar(fig, ir, axs[2], "(h)", ticks=np.arange(0.5, 4.1, 0.5))
    ef.savefig(fig, "maps.webp")

    ef.sheet("series.svg", ea2d.keys_of("5"), run, nc=4, legend=ef.handles(both=True), lims={k: ((0, 15 if k[1] == "5" else 6), None) for k in ea2d.keys_of("5")})

    if not ea2d.complete(HERE, [c for c, *_ in CASES], "profile.svg, sens.svg"):
        return
    v = [(ea2d.Case(HERE, c), n, col) for c, n, col in CASES]
    j, i, s = path(BASE)
    fig, (a, b) = plt.subplots(2, 1, figsize=(9.6, 4.2), sharex=True, height_ratios=(1.4, 1))
    km = s / 1000
    ef.land(a, km, z[j, i], 138)
    a.fill_between(km, z[j, i], z[j, i] + BASE.at(108000)[j, i], color=ef.C_WATER, lw=0, label=L("30 時間後に残る水", "water left after 30 h"))
    a.plot(km, z[j, i] + top[j, i], color=ef.C_CALC, lw=1.4, label=L("最高水位", "highest level"))
    for c, n, col in v:
        b.plot(km, c.field("V9999")[j, i], color=col, lw=1.2, label=n)
    b.plot(km, BASE.field("V9999")[j, i], color=ef.C_CALC, lw=1.4, label=L("ENCflow(既定)", "ENCflow (default)"))
    for n, x, y in PTS:
        k = np.argmin(np.hypot(g.xc[i] - x, g.yc[j] - y))
        for ax in (a, b):
            ax.axvline(km[k], color=ef.C_NOTE, lw=0.6, ls=(0, (1, 2)))
        a.annotate(n, (km[k], 1), xycoords=("data", "axes fraction"), xytext=(2, -9), textcoords="offset points", fontsize=7.5, color=ef.C_REF)
    a.set_xlim(0, km[-1])
    a.set_ylim(138, 205)
    b.set_ylim(0, None)
    ef.tidy(a, L("谷に沿った縦断(番号は出力点)", "profile along the valley (numbers: output points)"), y=L("標高 (m)", "elevation (m)"))
    ef.tidy(b, None, L("流入からの距離 (km)", "distance from the inflow (km)"), L("最大流速 (m/s)", "maximum speed (m/s)"))
    a.legend(fontsize=8, frameon=False, loc="upper right", bbox_to_anchor=(0.98, 0.92))
    b.legend(fontsize=8, frameon=False, loc="upper right", ncol=3)
    fig.tight_layout(h_pad=0.5)
    ef.savefig(fig, "profile.svg")

    ef.sheet("sens.svg", [("5", "1", "level"), ("5", "5", "level"), ("5", "3", "speed"), ("5", "4", "speed")], [(c.points, col) for c, _, col in v] + run, nc=4, hgt=2.0, ncol=5,
             legend=ef.handles(both=True, runs=[(n, col) for _, n, col in v]), lims={("5", "1", "level"): ((0.3, 3), None), ("5", "5", "level"): ((2, 12), None), ("5", "3", "speed"): ((0.5, 3), None), ("5", "4", "speed"): ((1, 4), None)})


def tables():
    p, (g, z) = BASE.points, BASE.grid
    ea2d.series_table(["5"], {"5": p})
    q, v = ea2d.inflow_volume(ea2d.series("5", "inflow_m3s"), 1800), BASE.at(108000)
    print("water balance: inflow %.1f, stored %.1f, relative error %+.1e" % (q, np.nansum(v) * g.dx**2, np.nansum(v) * g.dx**2 / q - 1))
    pond = np.hypot(g.X - PTS[4][1], g.Y - PTS[4][2]) < 1500
    print("water within 1.5 km of point 5 after 30 h: %.0f m3 (%.0f %%)" % (np.nansum(np.where(pond, v, 0)) * g.dx**2, 100 * np.nansum(np.where(pond, v, 0)) * g.dx**2 / q))
    j, i, s = path(BASE)
    print("path %.2f km; highest speed %.2f m/s, greatest depth %.2f m, flooded area (deeper than 0.1 m) %.2f km2" % (s[-1] / 1000, np.nanmax(BASE.field("V9999")), np.nanmax(BASE.field("H9999")), np.nansum(BASE.field("H9999") > 0.1) * g.dx**2 / 1e6))
    print("point: distance (km), bed; arrival (h, level 0.1 m above the bed): ENCflow, earliest and latest model; peak level (range), depth, time; peak speed (range), time")
    for c in ("",) + tuple(c for c, *_ in CASES):
        r = ea2d.Case(HERE, c)
        if not r.done:
            continue
        print("  " + (c or "default"))
        for n, x, y in PTS:
            a, k = r.points[n], np.argmin(np.hypot(g.xc[i] - x, g.yc[j] - y))
            f = lambda t, u, b: t[np.argmax(u > b + 0.1)] / 60 if (u > b + 0.1).any() else np.nan
            B, S = ea2d.BANDS.get(("5", n, "level")), ea2d.BANDS.get(("5", n, "speed"))
            m = lambda b: "[%.2f, %.2f]" % (np.nanmax(b[2][:, 0]), np.nanmax(b[2][:, 1])) if b else "[-]"
            print("  %s  %5.2f  %6.2f   %.2f %s   %.2f %s %.2f %.2f   %.2f %s %.2f" % (
                n, s[k] / 1000, a["z"], f(a["t"], a["level"], a["z"]), "[%.2f, %.2f]" % (f(B[0], B[2][:, 1], B[2][0, 1]), f(B[0], B[2][:, 0], B[2][0, 0])) if B else "[-]",
                a["level"].max(), m(B), a["h"].max(), a["t"][a["h"].argmax()] / 60, a["speed"].max(), m(S), a["t"][a["speed"].argmax()] / 60))
    ea2d.sensitivity(["5"], p, [(c, ea2d.Case(HERE, c).points) for c, *_ in CASES if ea2d.Case(HERE, c).done])


if __name__ == "__main__":
    ef.run(HERE, figures, tables)
