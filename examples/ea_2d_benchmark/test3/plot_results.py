#!/usr/bin/env python3
"""ea_2d_benchmark/test3(小さな障害を越える運動量の保存)の図と数表

  python3 plot_results.py [en|tables]     図(引数なしは figs/ へ日本語、en は en/figs/ へ英語)か、数表(標準出力)

  overview.svg   縦断と、点 2 の水位(入口のページにも載せる)
  profiles.svg   縦断の水面の、時刻ごとの変化
  series.svg     点 1・2 の水位と、点 1 の流速
  volume.svg     盛り上がりを越えた水の量(格子間隔・数値解法・支配方程式・粗度による違い)
  sens.svg       感度の計算の、点 1・2 の水位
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
CREST, TOP = 199.0, 10.0                                      # 盛り上がりの頂の位置と標高 (m)
GRIDS, ROUGH = (5, 2.5, 1, 0.5), (0.009, 0.011)               # refs.py の格子と粗度係数
P1, P2, S1 = ("3", "1", "level"), ("3", "2", "level"), ("3", "1", "speed")
SOL = L("独立の 1 次元の解(格子 0.5 m)", "independent 1-D solution (0.5 m grid)")
CASES = (("dx2p5", L("格子 2.5 m", "grid 2.5 m"), "#f9b48c"), ("dx1p25", L("格子 1.25 m", "grid 1.25 m"), ef.C_DX),
         ("src", L("流入に速さを持たせない", "inflow without momentum"), ef.C_NOTE), ("adv2", L("移流項: 1 次精度の風上", "advection: 1st-order upwind"), "#7fd9c4"),
         ("adv1", L("移流項: 非保存形", "advection: non-conservative"), ef.C_SCH), ("li", L("移流項なし(局所慣性)", "no advection (local inertia)"), ef.C_EQ),
         ("n0p009", L("粗度 n = 0.009", "roughness n = 0.009"), ef.C_NOTE), ("n0p011", L("粗度 n = 0.011", "roughness n = 0.011"), ef.C_NOTE))
X = np.arange(0.05, 300, 0.1)
Z = np.interp(X, *ea2d.profile("3", "profile", "x_m", "z_m"))


def volume(level, behind=True):
    """水面が水平で水位が level のときの、盛り上がりの奥(手前)の水の量 (m³)"""
    return float((np.maximum(level - Z, 0) * ((X > CREST) == behind)).sum() * 0.1 * 100)


def over(c):
    """計算の終わりに、盛り上がりの奥にある水の量 (m³)"""
    g, _ = c.grid
    return float(np.nansum(np.where(g.X > CREST, c.at(900), 0)) * g.dx**2)


def solution(name="dx0.5"):
    r = ea2d.read_reference(HERE, "series_" + name)
    return {("3", p, q): (r["t_min"], abs(r[q + p])) for p in "12" for q in ("level", "speed")} if r else {}


def profile(ax, s, ref, points=False):
    g, z = BASE.grid
    k = g.ny // 2
    b = z[k]
    if s is not None:
        h = BASE.at(s)[k]
        ax.fill_between(g.xc, b, b + h, where=h > 1e-3, color=ef.C_WATER, lw=0)
        ax.plot(g.xc, np.where(h > 1e-3, b + h, np.nan), color=ef.C_CALC, lw=1.4)
        if ref is not None:
            r = ref["h_%ds" % s]
            ax.plot(ref["x_m"][::3], np.where(r > 1e-3, ref["z_m"] + r, np.nan)[::3], color=ef.C_REF, lw=0.9, ls=(0, (4, 2)))
    ef.land(ax, g.xc, b, 9.6)
    if points:
        ef.mark_profile(ax, X, Z, ea2d.points("3"))
    ax.set_xlim(0, 300)
    ax.set_ylim(9.65, 10.6)


def figures():
    sol, ref, run = solution(), ea2d.read_reference(HERE, "profiles"), [(BASE.points, ef.C_CALC)]
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.6, 2.55), width_ratios=(1.5, 1))
    g, z = BASE.grid
    for s, col, x, y in ((50, "#84b9f3", 92, 10.32), (80, "#338ced", 176, 10.14), (120, "#1757ac", 228, 10.0)):
        h, k = BASE.at(s)[g.ny // 2], g.ny // 2
        a.plot(g.xc, np.where(h > 1e-3, z[k] + h, np.nan), color=col, lw=1.4)
        a.annotate(L("%d 秒後", "%d s") % s, (x, y), fontsize=7.5, color=ef.C_NOTE, ha="center", va="bottom")
    end, k = BASE.at(900)[g.ny // 2], g.ny // 2
    a.fill_between(g.xc, z[k], z[k] + end, where=end > 1e-3, color=ef.C_WATER, lw=0)
    ef.land(a, g.xc, z[k], 9.6)
    ef.mark_profile(a, X, Z, ea2d.points("3"))
    a.set_xlim(0, 300)
    a.set_ylim(9.65, 11.0)
    a.annotate(L("流入 1,310 m³", "inflow 1,310 m³"), (0, 10.8), xytext=(38, 0), textcoords="offset points", fontsize=7.5, color=ef.C_NOTE, va="center",
               arrowprops=dict(arrowstyle="<-", color=ef.C_DX, lw=1.6))
    a.annotate(L("盛り上がりの頂 10.0 m", "crest of the hump 10.0 m"), (200, 10.04), xytext=(0, 48), textcoords="offset points", fontsize=7.5, color=ef.C_NOTE, ha="center",
               arrowprops=dict(arrowstyle="-", color=ef.C_NOTE, lw=0.7))
    ef.tidy(a, L("縦断と水面(水色は 15 分後に残る水)", "bed and water surface (light blue: water left after 15 min)"), "x (m)", L("標高 (m)", "elevation (m)"))
    ef.panel(b, P2, run, sol.get(P2), xlim=(0, 600), ylim=(9.74, 9.85))
    b.set_xlabel(L("時間 (s)", "time (s)"), color=ef.C_NOTE, labelpad=1, fontsize=8)
    fig.tight_layout(w_pad=1.2, rect=(0, 0, 1, 0.92))
    fig.legend(handles=ef.handles(both=True, ref=SOL), loc="upper center", ncol=4, frameon=False, fontsize=8.5, borderaxespad=0.1)
    ef.savefig(fig, "overview.svg")

    fig, axs = plt.subplots(2, 4, figsize=(9.6, 3.5), sharex=True, sharey=True)
    for a, s in zip(axs.flat, (30, 50, 70, 90, 110, 140, 200, 600)):
        profile(a, s, ref, s == 30)
        ef.tidy(a, L("%d 秒後" % s, "%d s" % s))
        a.set_ylim(9.65, 10.95)
    for a in axs[1]:
        a.set_xlabel("x (m)", color=ef.C_NOTE, labelpad=1, fontsize=8)
    for a in axs[:, 0]:
        a.set_ylabel(L("標高 (m)", "elevation (m)"), color=ef.C_NOTE, fontsize=8)
    fig.tight_layout(h_pad=0.8, w_pad=0.6, rect=(0, 0, 1, 0.935))
    fig.legend(handles=[ef.handles(ref=SOL)[k] for k in (0, 2)], loc="upper center", ncol=2, frameon=False, fontsize=8.5, borderaxespad=0.1)
    ef.savefig(fig, "profiles.svg")

    ef.sheet("series.svg", [P1, P2, S1], run, nc=3, w=3.2, hgt=2.0, ncol=4, legend=ef.handles(both=True, ref=SOL), ref=sol,
             lims={P1: ((40, 400), (9.74, 10.1)), P2: ((100, 600), (9.74, 9.85)), S1: ((40, 200), (0, 3.6))})

    if not ea2d.complete(HERE, [c for c, *_ in CASES], "volume.svg, sens.svg"):
        return
    v = [(ea2d.Case(HERE, c), n, col) for c, n, col in CASES]
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.6, 3.2), width_ratios=(1, 1.25))
    lo, hi = (volume(e) for e in ea2d.band_end(P2)[1:])
    for ax, x in ((a, True), (b, False)):
        (ax.axhspan if x else ax.axvspan)(lo, hi, color=ef.C_FULL, lw=0)
    e = [(5, over(BASE))] + [(c.grid[0].dx, over(c)) for c, *_ in v if c.name.startswith("dx")]
    r = [(dx, volume(solution("dx%g" % dx)[P2][1][-1])) for dx in GRIDS]
    a.plot(*zip(*r), color=ef.C_REF, marker="o", ms=4, lw=0.9, ls=(0, (4, 2)))
    a.plot(*zip(*e), color=ef.C_CALC, marker="o", ms=5, lw=1.4)
    a.set_xscale("log")
    a.set_xticks([0.5, 1, 1.25, 2.5, 5], ["0.5", "1", "", "2.5", "5"])
    a.minorticks_off()
    a.set_ylim(80, 200)
    ef.tidy(a, L("盛り上がりを越えて奥に残った水 (m³)", "water left beyond the hump (m³)"), L("格子間隔 (m)", "grid spacing (m)"))
    a.annotate("ENCflow", e[1], xytext=(0, 6), textcoords="offset points", fontsize=8, ha="center", color=ef.C_NOTE)
    a.annotate(L("独立の解", "independent\nsolution"), r[1], xytext=(-6, -4), textcoords="offset points", fontsize=8, ha="right", va="top", color=ef.C_NOTE)
    a.annotate(L("参加モデルの幅(格子 5 m)", "range of the models (5 m grid)"), (0.45, (lo + hi) / 2), fontsize=7.5, va="center", color=ef.C_REF)
    names = [(L("既定(格子 5 m)", "default (5 m grid)"), over(BASE), ef.C_CALC)] + [(n, over(c), col) for c, n, col in v]
    for n, (_, q, col) in enumerate(names):
        b.plot([60, q], [n, n], color=ef.C_GRID, lw=1, zorder=1)
        b.plot(q, n, "o", ms=6, color=col, mec="white", mew=0.7, zorder=3)
        b.annotate("%.0f" % q, (q, n), xytext=(6, 0), textcoords="offset points", fontsize=7.5, va="center", color=ef.C_NOTE)
    same = [n for n, (c, *_) in enumerate([(BASE,)] + v) if not c.name.startswith("n0")]        # 独立の解は、粗度が同じ行に引く
    b.plot([r[-1][1]] * 2, [-0.5, same[-1] + 0.45], color=ef.C_REF, lw=0.9, ls=(0, (4, 2)))
    for n, (c, *_) in enumerate(v, 1):
        if c.name.startswith("n0"):
            b.plot([volume(solution(c.name.replace("p", "."))[P2][1][-1])] * 2, [n - 0.45, n + 0.45], color=ef.C_REF, lw=0.9, ls=(0, (4, 2)))
    b.annotate(L("独立の解(格子 0.5 m)", "independent solution (0.5 m)"), (r[-1][1], same[-1] - 1), xytext=(5, 0), textcoords="offset points", fontsize=7.5, va="center", color=ef.C_REF)
    b.set_yticks(range(len(names)), [n for n, *_ in names], fontsize=8, color=ef.C_REF)
    b.set_ylim(len(names) - 0.5, -0.5)
    b.set_xlim(60, 300)
    ef.tidy(b, L("ENCflow の条件を 1 つだけ変えたとき (m³)", "one condition of ENCflow changed at a time (m³)"))
    b.grid(axis="y", visible=False)
    fig.tight_layout(w_pad=1.5)
    ef.savefig(fig, "volume.svg")

    pick = [w for w in v if w[0].name in ("dx1p25", "adv1", "li")]
    fig, axs = plt.subplots(1, 3, figsize=(9.6, 2.5))
    for a, (k, x, y) in zip(axs, ((P1, (40, 300), (9.74, 10.32)), (P2, (100, 500), (9.74, 9.86)), (S1, (40, 200), (0, 3.6)))):
        ef.panel(a, k, run + [(c.points, col) for c, _, col in pick], sol.get(k), xlim=x, ylim=y)
        a.set_xlabel(L("時間 (s)", "time (s)"), color=ef.C_NOTE, labelpad=1, fontsize=8)
    fig.tight_layout(w_pad=0.8, rect=(0, 0, 1, 0.84))
    fig.legend(handles=ef.handles(both=True, ref=SOL, runs=[(n, col) for _, n, col in pick]), loc="upper center", ncol=4, frameon=False, fontsize=8, borderaxespad=0.1)
    ef.savefig(fig, "sens.svg")


def tables():
    p = BASE.points
    ea2d.series_table(["3"], {"3": p})
    print("independent 1-D solution judged in the same way")
    for dx in GRIDS:
        s = solution("dx%g" % dx)
        print("  grid %3g m " % dx, "  ".join("%s %s %.1f %+.4f" % (k[1:] + ea2d.verdict(k, {"t": s[k][0], "z": -99, k[2]: s[k][1]})) for k in (P1, P2, S1)))
    print("volume (m3): inflow %.0f, below the crest in front of the hump %.0f; beyond the hump, range of the models %.0f to %.0f" % (
        ea2d.inflow_volume(ea2d.series("3", "inflow_m3s"), 15), volume(TOP, False), *(volume(e) for e in ea2d.band_end(P2)[1:])))
    wet = lambda t, y, z, d: t[np.argmax(y > z + d)] * 60
    print("case      beyond the hump   end levels 1, 2     arrival at 1, 2 (s, depth > 1 cm)   highest speed at 1")
    R = [r for r in (ea2d.Case(HERE, c) for c, *_ in CASES) if r.done]
    for r in [BASE] + R:
        q = r.points
        print("  %-8s %6.1f         %.4f %.4f      %4.0f %4.0f       %.2f" % (r.name or "default", over(r), q["1"]["level"][-1], q["2"]["level"][-1], *(wet(q[k]["t"], q[k]["h"], 0, 0.01) for k in "12"), q["1"]["speed"].max()))
    for c in ["dx%g" % dx for dx in GRIDS] + ["n%g" % n for n in ROUGH]:
        s = solution(c)
        print("  1-D %-6s %4.1f         %.4f %.4f      %4.0f %4.0f       %.2f" % (c, volume(s[P2][1][-1]), s[P1][1][-1], s[P2][1][-1], *(wet(*s["3", k, "level"], p[k]["z"], 0.01) for k in "12"), s[S1][1].max()))
    g, _ = BASE.grid
    v = float(np.nansum(BASE.at(900))) * g.dx**2
    q = ea2d.inflow_volume(ea2d.series("3", "inflow_m3s"), 15)
    print("water balance: inflow %.3f, stored %.3f, relative error %+.1e" % (q, v, v / q - 1))
    ea2d.sensitivity(["3"], p, [(r.name, r.points) for r in R])


if __name__ == "__main__":
    ef.run(HERE, figures, tables)
