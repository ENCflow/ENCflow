#!/usr/bin/env python3
"""ea_2d_benchmark/test1(切り離された窪地への浸水と排水)の図と数表

  python3 plot_results.py [en|tables]     図(引数なしは figs/ へ日本語、en は en/figs/ へ英語)か、数表(標準出力)

  overview.svg   縦断と、点 1 の水位(入口のページにも載せる)
  levels.svg     点 1・2 の水位(全体と、水位が上がるとき・下がった後の拡大)
  profiles.svg   縦断の水面の、時刻ごとの変化
  sens.svg       感度(格子間隔・支配方程式)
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
CASES = (("dx20", L("格子 20 m", "grid 20 m"), "#f9b48c"), ("dx5", L("格子 5 m", "grid 5 m"), ef.C_DX), ("li", L("局所慣性方程式", "local inertia"), ef.C_EQ))
SILL = 10.25                                                  # 敷居の高さ (m)
P1, P2 = ("1", "1", "level"), ("1", "2", "level")
SOL = L("独立の 1 次元の解", "independent 1-D solution")


def solution():
    r = ea2d.read_reference(HERE, "series")
    return {("1", p, "level"): (r["t_min"], r["level" + p]) for p in "12"} if r else {}


def profile(ax, h, hour, ref, points=False):
    """縦断: 地盤、hour 時間後の ENCflow の水(青)と独立の解の水面(黒の破線)"""
    g, z = BASE.grid
    b, k = z[g.ny // 2], g.xc > 0
    ax.fill_between(g.xc[k], b[k], (b + h)[k], where=(h > 1e-3)[k], color=ef.C_WATER, lw=0)
    ax.plot(g.xc[k], np.where(h > 1e-3, b + h, np.nan)[k], color=ef.C_CALC, lw=1.4)
    ef.land(ax, g.xc[k], b[k], 9.55)
    if ref is not None and hour is not None:
        r = ref["h_%dh" % hour]
        ax.plot(ref["x_m"], np.where(r > 1e-3, ref["z_m"] + r, np.nan), color=ef.C_REF, lw=0.9, ls=(0, (4, 2)))
    if points:
        ef.mark_profile(ax, g.xc, b, ea2d.points("1"))
    ax.set_xlim(0, 700)
    ax.set_ylim(9.6, 10.5)


def figures():
    sol, ref = solution(), ea2d.read_reference(HERE, "profiles")
    run = [(BASE.points, ef.C_CALC)]
    # 縦断と点 1
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.6, 2.55), width_ratios=(1.5, 1))
    top, end = (BASE.field(n)[BASE.grid[0].ny // 2] for n in ("H9999", "H0020"))
    profile(a, end, None, None, True)
    g, z = BASE.grid
    a.plot(g.xc, np.where(top > 1e-3, z[g.ny // 2] + top, np.nan), color=ef.C_CALC, lw=1, ls=(0, (1, 1.2)))
    a.annotate(L("最高水位 10.35 m", "highest level 10.35 m"), (400, 10.36), fontsize=7.5, color=ef.C_NOTE, ha="center", va="bottom")
    a.annotate(L("20 時間後に残る水", "water left after 20 h"), (430, 10.17), fontsize=7.5, color=ef.C_NOTE, ha="center")
    a.annotate(L("敷居 10.25 m", "sill 10.25 m"), (301, 10.235), xytext=(0, -16), textcoords="offset points", fontsize=7.5, color=ef.C_NOTE, ha="center", va="top")
    a.annotate(L("西の端で\n水位を与える", "level imposed\nat the west end"), (6, 9.76), xytext=(16, 38), textcoords="offset points", fontsize=7.5, color=ef.C_NOTE,
               arrowprops=dict(arrowstyle="-", color=ef.C_NOTE, lw=0.7))
    ef.tidy(a, L("縦断(幅 100 m で一様)", "longitudinal profile (uniform over the width of 100 m)"), "x (m)", L("標高 (m)", "elevation (m)"))
    ef.panel(b, P1, run, sol.get(P1))
    b.set_xlabel(L("時間 (h)", "time (h)"), color=ef.C_NOTE, labelpad=1, fontsize=8)
    fig.tight_layout(w_pad=1.2, rect=(0, 0, 1, 0.92))
    fig.legend(handles=ef.handles(ref=SOL), loc="upper center", ncol=4, frameon=False, fontsize=8.5, borderaxespad=0.1)
    ef.savefig(fig, "overview.svg")
    # 水位: 全体と拡大
    fig, axs = plt.subplots(2, 3, figsize=(9.6, 4.1))
    for r, k in zip(axs, (P1, P2)):
        for a, x, y, t in zip(r, (None, (0.5, 6), (11, 20)), (None, None, (10.245, 10.31)), (None, L("  上がるとき", "  (rise)"), L("  下がった後", "  (after the fall)"))):
            ef.panel(a, k, run, sol.get(k), xlim=x, ylim=y)
            if t:
                a.set_title(a.get_title(loc="left") + t, fontsize=8.5, loc="left", pad=3)
            if x and x[0] == 11:
                a.axhline(SILL, color=ef.C_DX, lw=1)
                a.annotate(L("敷居 10.25 m", "sill 10.25 m"), (11, SILL), xytext=(4, 2), textcoords="offset points", fontsize=7, color=ef.C_NOTE)
    for a in axs[1]:
        a.set_xlabel(L("時間 (h)", "time (h)"), color=ef.C_NOTE, labelpad=1, fontsize=8)
    fig.tight_layout(h_pad=0.9, w_pad=0.8, rect=(0, 0, 1, 0.945))
    fig.legend(handles=ef.handles(ref=SOL), loc="upper center", ncol=4, frameon=False, fontsize=8.5, borderaxespad=0.1)
    ef.savefig(fig, "levels.svg")
    # 縦断の変化
    H = (1, 2, 3, 4, 12, 13, 16, 20)
    fig, axs = plt.subplots(2, 4, figsize=(9.6, 3.5), sharex=True, sharey=True)
    for a, h in zip(axs.flat, H):
        profile(a, BASE.at(3600 * h)[BASE.grid[0].ny // 2], h, ref)
        ef.tidy(a, L("%d 時間後" % h, "%d h" % h))
    for a in axs[1]:
        a.set_xlabel("x (m)", color=ef.C_NOTE, labelpad=1, fontsize=8)
    for a in axs[:, 0]:
        a.set_ylabel(L("標高 (m)", "elevation (m)"), color=ef.C_NOTE, fontsize=8)
    fig.tight_layout(h_pad=0.8, w_pad=0.6, rect=(0, 0, 1, 0.935))
    fig.legend(handles=[ef.handles(ref=SOL)[k] for k in (0, 2)], loc="upper center", ncol=2, frameon=False, fontsize=8.5, borderaxespad=0.1)
    ef.savefig(fig, "profiles.svg")

    if not ea2d.complete(HERE, [c for c, *_ in CASES], "sens.svg"):
        return
    v = [(ea2d.Case(HERE, c).points, n, col) for c, n, col in CASES]
    fig, axs = plt.subplots(1, 3, figsize=(9.6, 2.45))
    for a, (k, x, y) in zip(axs, ((P1, (1, 4), None), (P2, (1, 4), None), (P1, (11, 20), (10.245, 10.31)))):
        ef.panel(a, k, run + [(p, col) for p, _, col in v], sol.get(k), xlim=x, ylim=y)
        a.set_xlabel(L("時間 (h)", "time (h)"), color=ef.C_NOTE, labelpad=1, fontsize=8)
    fig.tight_layout(w_pad=0.8, rect=(0, 0, 1, 0.85))
    fig.legend(handles=ef.handles(ref=SOL, runs=[(n, col) for _, n, col in v]), loc="upper center", ncol=6, frameon=False, fontsize=8, borderaxespad=0.1)
    ef.savefig(fig, "sens.svg")


def tables():
    p, sol = BASE.points, solution()
    ea2d.series_table(["1"], {"1": p})
    print("independent 1-D solution judged in the same way")
    for k, (t, y) in sol.items():
        print("  %-3s %-5s %-9s %5.1f  %+.4f" % (k + ea2d.verdict(k, {"t": t, "z": -99, "level": y})))
    print("levels (m) at points 1 and 2 by hour: ENCflow, 1-D solution")
    for h in (1, 1.5, 2, 2.5, 3, 4, 11, 12, 13, 14, 16, 18, 20):
        print("  %4.1f h " % h, " ".join("%.4f" % np.interp(60 * h, p[q]["t"], p[q]["level"]) for q in "12"), " ", " ".join("%.4f" % np.interp(60 * h, *v) for v in sol.values()))
    x, z = ea2d.profile("1", "profile", "x_m", "z_m")
    X = np.arange(300.05, 700, 0.1)
    V = lambda e: np.maximum(e - np.interp(X, x, z), 0).sum() * 0.1 * 100
    print("water kept behind the sill (m3): exact hypsometry at %.2f m %.0f; at the level of 20 h:" % (SILL, V(SILL)))
    for c in ("",) + tuple(c for c, *_ in CASES):
        r = ea2d.Case(HERE, c)
        if r.done:
            g, b = r.grid
            print("  %-8s end level %.4f %.4f  volume %.0f  (hypsometry at the end level %.0f)  highest level %.4f" % (
                c or "default", r.points["1"]["level"][-1], r.points["2"]["level"][-1], np.nansum(np.where(g.X > 300, r.at(72000), 0)) * g.dx**2, V(r.points["1"]["level"][-1]), r.points["1"]["level"].max()))
    ea2d.sensitivity(["1"], p, [(c, ea2d.Case(HERE, c).points) for c, *_ in CASES if ea2d.Case(HERE, c).done])


if __name__ == "__main__":
    ef.run(HERE, figures, tables)
