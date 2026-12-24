#!/usr/bin/env python3
"""ea_2d_benchmark/test4(平らな氾濫原を広がる水)の図と数表

  python3 plot_results.py [en|tables]     図(引数なしは figs/ へ日本語、en は en/figs/ へ英語)か、数表(標準出力)

  overview.webp   3 時間後の水深と、点 1・5 の水深・流速(入口のページにも載せる)
  spread.webp     水深と流速の広がり(1・3・5 時間後)
  series.svg      出力点の水深と流速
  radial.svg      流入口からの距離に沿った水深と流速(1・3 時間後)
  isotropy.svg    向きごとの、水深 0.15 m の線までの距離
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402
import eafig as ef  # noqa: E402
from eafig import L, plt  # noqa: E402

BASE = ea2d.Case(HERE)
PTS = ea2d.points("4")
INFLOW = [((6, 6), (985, 1015))]
CASES = (("dx10", L("格子 10 m", "grid 10 m"), ef.C_DX), ("dx10_4nb", L("格子 10 m・4 近傍", "grid 10 m, 4 neighbours"), ef.C_SCH),
         ("dx10_li", L("格子 10 m・局所慣性方程式", "grid 10 m, local inertia"), ef.C_EQ))
SOL = L("半径方向の 1 次元の解", "radial 1-D solution")
H1 = 0.15                                                     # 広がりを測る水深 (m。報告書の図と同じ)


def sample(g, f, r, deg):
    """分布 f の、流入の中心から deg 度(0 = 東。北が正)の向きに距離 r の所の値(双 1 次補間)"""
    a = np.radians(deg)
    u, v = r * np.cos(a) / g.dx - 0.5, (1000 - r * np.sin(a)) / g.dx - 0.5
    i, j = np.clip(np.floor(u).astype(int), 0, g.nx - 2), np.clip(np.floor(v).astype(int), 0, g.ny - 2)
    p, q = u - i, v - j
    return (1 - q) * ((1 - p) * f[j, i] + p * f[j, i + 1]) + q * ((1 - p) * f[j + 1, i] + p * f[j + 1, i + 1])


def front(c, t):
    """向きごとの、水深 H1 の線までの距離 (m)。南北の 2 つの向きの平均。(向き 0〜88 度, 距離)"""
    g, _ = c.grid
    h, r, A = c.at(t), np.arange(60, 990, g.dx / 5), np.arange(0, 88.1, 2.0)
    out = []
    for a in A:
        for s in (a, -a):
            d = sample(g, h, r, s)
            k = np.argmax(d < H1)
            out.append(r[k - 1] + (d[k - 1] - H1) / (d[k - 1] - d[k]) * (r[k] - r[k - 1]))
    return A, np.reshape(out, (-1, 2)).mean(1)


def radius(prof, t):
    """1 次元の解の、水深 H1 の線までの距離"""
    return float(np.interp(-H1, -prof["h_%dh" % t], prof["r_m"]))


def figures():
    g, z = BASE.grid
    r, prof = ea2d.read_reference(HERE, "series"), ea2d.read_reference(HERE, "profile")
    sol, run = {("4", n, q): (r["t_min"], r[q + n]) for n, *_ in PTS for q in ("level", "speed")}, [(BASE.points, ef.C_CALC)]
    fig = plt.figure(figsize=(9.6, 3.7))
    a = fig.add_axes((0.0, 0.1, 0.24, 0.84))
    im = ef.plan(a, g, z, BASE.at(10800), vmax=0.4, win=(0, 900, 350, 1650), exag=0, pts=PTS, inflow=INFLOW, bar=200, at=(0.62, 0.035), title=L("3 時間後の水深(橙は流入)", "depth after 3 h (orange: inflow)"))
    t = np.linspace(-np.pi / 2, np.pi / 2, 100)
    a.plot(radius(prof, 3) * np.cos(t), 1000 + radius(prof, 3) * np.sin(t), color=ef.C_REF, lw=0.9, ls=(0, (4, 2)))
    ef.colorbar(fig, im, a, L("水深 (m)", "depth (m)"))
    for n, k in enumerate((("4", "1", "level"), ("4", "5", "level"), ("4", "1", "speed"), ("4", "5", "speed"))):
        b = fig.add_axes((0.33 + 0.35 * (n % 2), 0.56 if n < 2 else 0.1, 0.3, 0.31))
        ef.panel(b, k, run, sol.get(k))
        if n > 1:
            b.set_xlabel(L("時間 (分)", "time (min)"), color=ef.C_NOTE, labelpad=1, fontsize=8)
    fig.legend(handles=ef.handles(ref=SOL), loc="upper left", bbox_to_anchor=(0.32, 1.01), ncol=3, frameon=False, fontsize=8.5, borderaxespad=0.1)
    ef.savefig(fig, "overview.webp")

    fig, axs = plt.subplots(2, 3, figsize=(8.4, 7.4), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, h_pad=0.03)
    for n, (h, a, b) in enumerate(zip((1, 3, 5), axs[0], axs[1])):
        kw = dict(win=(0, 1000, 330, 1670), exag=0, pts=PTS, inflow=INFLOW, label=n == 0)
        im = ef.plan(a, g, z, BASE.at(3600 * h), vmax=0.4, bar=200 if n == 0 else None, at=(0.7, 0.035), title=L("%d 時間後の水深", "depth, %d h") % h, **kw)
        iv = ef.plan(b, g, z, np.where(BASE.at(3600 * h) > 0.01, np.maximum(BASE.at(3600 * h, "V"), 0.0101), 0), vmax=0.4, cmap=ef.ORANGES, title=L("%d 時間後の流速", "speed, %d h") % h, **kw)
    ef.colorbar(fig, im, axs[0], L("水深 (m)", "depth (m)"), aspect=45)
    ef.colorbar(fig, iv, axs[1], L("流速 (m/s)", "speed (m/s)"), aspect=45)
    ef.savefig(fig, "spread.webp")

    ef.sheet("series.svg", ea2d.keys_of("4"), run, nc=4, legend=ef.handles(ref=SOL), ref=sol)

    fig, axs = plt.subplots(2, 2, figsize=(9.6, 4.3))
    R = np.arange(5, 700, 5.0)
    for c, h in enumerate((1, 3)):
        for d, k, u, y in ((0, "H", "h", 0.6), (1, "V", "u", 0.8)):
            a = axs[d, c]
            f = BASE.at(3600 * h, k)
            for deg, col, lab in ((0, ef.C_CALC, L("ENCflow、格子に沿う向き", "ENCflow, along the grid")), (22.5, "#84b9f3", L("ENCflow、22.5°", "ENCflow, 22.5°")), (45, "#0e3d7e", L("ENCflow、45°", "ENCflow, 45°"))):
                a.plot(R, (sample(g, f, R, deg) + sample(g, f, R, -deg)) / 2, color=col, lw=1.4, label=lab)
            m = prof["r_m"] < 700
            a.plot(prof["r_m"][m][::2], prof["%s_%dh" % (u, h)][m][::2], color=ef.C_REF, lw=0.9, ls=(0, (4, 2)), label=SOL)
            a.set_xlim(0, 700 if h == 3 else 400)
            a.set_ylim(0, y)
            ef.tidy(a, L("%d 時間後の%s", "%d h: %s") % (h, (L("水深 (m)", "depth (m)"), L("流速 (m/s)", "speed (m/s)"))[d]), L("流入の中心からの距離 (m)", "distance from the inflow (m)") if d else None)
    fig.tight_layout(h_pad=0.8, w_pad=0.9, rect=(0, 0, 1, 0.945))
    fig.legend(*axs[0, 0].get_legend_handles_labels(), loc="upper center", ncol=4, frameon=False, fontsize=8.5, borderaxespad=0.1)
    ef.savefig(fig, "radial.svg")

    if not ea2d.complete(HERE, [c for c, *_ in CASES], "isotropy.svg"):
        return
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 2.7))
    for a, h, y in zip(axs, (1, 3), ((240, 246), (511, 517))):
        a.plot(*front(BASE, 3600 * h), color=ef.C_CALC, lw=1.6, label=L("ENCflow(格子 5 m)", "ENCflow (5 m grid)"))
        for c, n, col in CASES:
            a.plot(*front(ea2d.Case(HERE, c), 3600 * h), color=col, lw=1.4, label=n)
        a.axhline(radius(prof, h), color=ef.C_REF, lw=0.9, ls=(0, (4, 2)), label=SOL)
        a.set_xlim(0, 90)
        a.set_ylim(*y)
        a.set_xticks(range(0, 91, 15))
        ef.tidy(a, L("%d 時間後の、水深 0.15 m の線までの距離 (m)", "distance to the 0.15 m depth contour at %d h (m)") % h, L("流入の中心から見た向き(度。0 = 格子の向き)", "direction from the inflow (deg, 0 = along the grid)"))
    fig.tight_layout(w_pad=1.0, rect=(0, 0, 1, 0.91))
    fig.legend(*axs[0].get_legend_handles_labels(), loc="upper center", ncol=5, frameon=False, fontsize=8, borderaxespad=0.1)
    ef.savefig(fig, "isotropy.svg")


def tables():
    p = BASE.points
    g, _ = BASE.grid
    r, prof = ea2d.read_reference(HERE, "series"), ea2d.read_reference(HERE, "profile")
    ea2d.series_table(["4"], {"4": p})
    print("radial 1-D solution judged in the same way")
    for k in ea2d.keys_of("4"):
        print("  %-3s %-5s %-9s %5.1f  %+.4f" % (k + ea2d.verdict(k, {"t": r["t_min"], "z": 0, k[2]: r[k[2] + k[1]]})))
    q, v = ea2d.inflow_volume(ea2d.series("4", "inflow_m3s"), 300), float(np.nansum(BASE.at(18000))) * g.dx**2
    print("water balance: inflow %.3f, stored %.3f, relative error %+.1e" % (q, v, v / q - 1))
    print("arrival (min, speed > 0.02 m/s) and highest speed (m/s): ENCflow, 1-D solution, earliest and latest model")
    for n, *_ in PTS:
        s, b = p[n], ea2d.BANDS.get(("4", n, "speed"))
        first = lambda t, y: t[np.argmax(np.nan_to_num(y) > 0.02)]
        print("  %s  %6.1f %6.1f  [%s]   %.3f %.3f" % (n, first(s["t"], s["speed"]), first(r["t_min"], r["speed" + n]), "%.1f, %.1f" % (first(b[0], b[2][:, 1]), first(b[0], b[2][:, 0])) if b else "-", s["speed"].max(), r["speed" + n].max()))
    print("distance (m) to the 0.15 m depth contour, direction 0, 22.5, 45, 67.5, 88 deg; 1-D solution %.1f (1 h), %.1f (3 h)" % (radius(prof, 1), radius(prof, 3)))
    for c in ("",) + tuple(c for c, *_ in CASES):
        d = ea2d.Case(HERE, c)
        if d.done:
            print("  %-9s" % (c or "default"), "   ".join("%d h " % h + " ".join("%6.1f" % np.interp(a, *front(d, 3600 * h)) for a in (0, 22.5, 45, 67.5, 88)) for h in (1, 3)))
    print("largest difference from the 1-D solution along 0, 22.5, 45 deg at 1 h and 3 h, r = 20 m to the 0.15 m contour: depth (m), speed (m/s)")
    for h in (1, 3):
        R = np.arange(20, radius(prof, h), 5.0)
        for deg in (0, 22.5, 45):
            d = [(sample(g, BASE.at(3600 * h, k), R, deg) + sample(g, BASE.at(3600 * h, k), R, -deg)) / 2 - np.interp(R, prof["r_m"], prof["%s_%dh" % (u, h)]) for k, u in (("H", "h"), ("V", "u"))]
            print("  %d h  %4.1f deg  " % (h, deg), "  ".join("%+.4f at %.0f m (mean %+.4f)" % (v[abs(v).argmax()], R[abs(v).argmax()], v.mean()) for v in d))
    ea2d.sensitivity(["4"], p, [(c, ea2d.Case(HERE, c).points) for c, *_ in CASES if ea2d.Case(HERE, c).done])


if __name__ == "__main__":
    ef.run(HERE, figures, tables)
