#!/usr/bin/env python3
"""ea_2d_benchmark/test2(窪地の氾濫)の図と数表

  python3 plot_results.py [en|tables]     図(引数なしは figs/ へ日本語、en は en/figs/ へ英語)か、数表(標準出力)

  overview.webp  48 時間後の水深と、点 4・10 の水位(入口のページにも載せる)
  profiles.svg   流入の時間変化と、窪地の中心を通る縦断(北の列を西から東へ、西の列を北から南へ)
  spread.webp    水の広がり方(2〜48 時間後)
  paths.svg      窪地の間を流れた水の量と、窪地に残った水の量
  levels.svg     点 1〜12 の水位
  sens.svg       感度(格子間隔・近傍の数・支配方程式)
"""
import heapq
import os
import sys

import matplotlib.patches
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402
import eafig as ef  # noqa: E402
from eafig import L, plt  # noqa: E402

BASE = ea2d.Case(HERE)
PTS = ea2d.points("2")
INFLOW = [((8, 8), (1900, 2000))]
CASES = (("dx10", L("格子 10 m", "grid 10 m"), ef.C_DX), ("4nb", L("4 近傍", "4 neighbours"), ef.C_SCH), ("li", L("局所慣性方程式", "local inertia"), ef.C_EQ))


def block(x, y):
    """座標のある 500 m 四方の区切りの、窪地の番号(南西から、列ごとに北へ)"""
    return 4 * (np.asarray(x) // 500).astype(int) + (np.asarray(y) // 500).astype(int) + 1


def sills(dx=10):
    """窪地ごとの、水がより低い窪地へあふれ始める水位(区切りのいちばん低い所の標高)と、その行き先 {番号: (水位, 番号)}"""
    z = np.array([[float(v) for v in r.values()] for r in ea2d.table("test2_z%d.csv.gz" % dx)])
    n = len(z)
    at = {int(p): (int((2000 - y) // dx), int(x // dx)) for p, x, y in PTS}
    low = {p: z[c] for p, c in at.items()}
    out = {}
    for p, c in at.items():                                   # 通り道の最も高い所が最も低くなる道を、低い所から順に広げる
        top, heap, sill, to = {c: z[c]}, [(z[c], c)], z[c], 0
        while heap:
            e, (j, i) = heapq.heappop(heap)
            q = int(block((i + 0.5) * dx, 2000 - (j + 0.5) * dx))
            if e > sill:                                      # 水位が上がった。ここを越えて最初に入る、となりの区切り
                sill, to = e, 0
            if to == 0 and q != p:
                to = q
            if low[q] < low[p] and (j, i) == at[q]:
                out[p] = e, to
                break
            for a, b in ((j + v, i + u) for v in (-1, 0, 1) for u in (-1, 0, 1) if u or v):
                if 0 <= a < n and 0 <= b < n:
                    w = max(e, z[a, b])
                    if w < top.get((a, b), 1e9):
                        top[a, b] = w
                        heapq.heappush(heap, (w, (a, b)))
    return out


def storage(c, t):
    """時刻 t (s) に、窪地ごとの区切りの中にある水の量 (m³) {番号: 量}"""
    g, _ = c.grid
    h, b = np.nan_to_num(c.at(t)), block(g.X, np.minimum(g.Y, 1999.0))
    return {n: float(h[b == n].sum()) * g.dx**2 for n in range(1, 17)}


def exchange(c):
    """隣り合う窪地の間を、計算の終わりまでに流れた水の量 (m³) [(から, へ, 量)](負の測線は向きを入れ替える)。
    測線は区切りの辺に沿うので、4 つの区切りが接する角を斜めに通った水は入らない"""
    pairs = [(4 * (a - 1) + b + 1, 4 * a + b + 1) for a in range(1, 4) for b in range(4)] + [(4 * a + b + 1, 4 * a + b) for a in range(4) for b in range(1, 4)]
    out = []
    for n, (p, q) in enumerate(pairs, 1):
        a = c.table("fluxes/flux%04d.csv" % n)
        v = float(np.trapezoid(a[:, 2], a[:, 1] * 60))
        out.append((p, q, v) if v >= 0 else (q, p, -v))
    return out


def arrival(key, s, d=0.03):
    """水位が、乾いたときの値より d m 高くなる時刻 (h): 計算、参加モデルの最も早いもの・遅いもの"""
    t, _, F = ea2d.BANDS[key]
    first = lambda x, y, z: x[np.argmax(y > z + d)] / 60 if (y > z + d).any() else np.nan
    return first(s["t"], s["level"], s["z"]), first(t, F[:, 1], F[0, 1]), first(t, F[:, 0], F[0, 0])


def figures():
    g, z = BASE.grid
    win, run = (0, 2000, 0, 2000), [(BASE.points, ef.C_CALC)]
    fig = plt.figure(figsize=(9.6, 3.7))
    a = fig.add_axes((0.0, 0.1, 0.37, 0.84))
    im = ef.plan(a, g, z, BASE.at(172800), vmax=0.6, win=win, exag=25, pts=PTS, inflow=INFLOW, bar=200, title=L("48 時間後の水深(橙は流入)", "depth after 48 h (orange: inflow)"))
    ef.colorbar(fig, im, a, L("水深 (m)", "depth (m)"), extend="max")
    for n, (k, x) in enumerate(((("2", "4", "level"), (0, 24)), (("2", "6", "level"), (0, 48)), (("2", "12", "level"), (0, 48)), (("2", "10", "level"), (0, 48)))):
        b = fig.add_axes((0.45 + 0.29 * (n % 2), 0.56 if n < 2 else 0.1, 0.245, 0.31))
        ef.panel(b, k, run, xlim=x)
        if n > 1:
            b.set_xlabel(L("時間 (h)", "time (h)"), color=ef.C_NOTE, labelpad=1, fontsize=8)
    fig.legend(handles=ef.handles(), loc="upper left", bbox_to_anchor=(0.44, 1.01), ncol=2, frameon=False, fontsize=8.5, borderaxespad=0.1)
    ef.savefig(fig, "overview.webp")

    fig, axs = plt.subplots(1, 3, figsize=(9.6, 2.45), width_ratios=(0.55, 1, 1))
    T, Q = np.array(ea2d.series("2", "inflow_m3s")).T
    axs[0].plot(T / 60, Q, color=ef.C_REF, lw=1.3)
    axs[0].set_xlim(0, 3)
    axs[0].set_ylim(0, 22)
    ef.tidy(axs[0], L("流入 (m³/s)", "inflow (m³/s)"), L("時間 (h)", "time (h)"))
    top, end, at = np.nan_to_num(BASE.field("H9999")), np.nan_to_num(BASE.at(172800)), {n: (x, y) for n, x, y in PTS}
    (i, j), k = g.cell(*at["4"]), g.yc < 2000
    east, south = (g.xc, lambda f: f[j - 1], lambda x, y: x), (2000 - g.yc[k], lambda f: f[k, i - 1], lambda x, y: 2000 - y)
    for a, (d, cut, pos), names, t in ((axs[1], east, ("4", "8", "12", "16"), L("北の列の縦断(西 → 東)", "northern row, west to east")),
                                       (axs[2], south, ("4", "3", "2", "1"), L("西の列の縦断(北 → 南)", "western column, north to south"))):
        b, e, m = cut(z), cut(end), cut(top)
        a.fill_between(d, b, b + e, where=e > 1e-3, color=ef.C_WATER, lw=0)
        a.plot(d, np.where(e > 1e-3, b + e, np.nan), color=ef.C_CALC, lw=1.4)
        a.plot(d, np.where(m > 1e-2, b + m, np.nan), color=ef.C_CALC, lw=1, ls=(0, (1, 1.2)))
        ef.land(a, d, b, 7.4)
        ef.mark_profile(a, d, b, [(n, pos(*at[n]), 0) for n in names])
        a.set_xlim(0, 2000)
        a.set_ylim(7.9, 10.0)
        ef.tidy(a, t, L("流入の角からの距離 (m)", "distance from the inflow corner (m)"), L("標高 (m)", "elevation (m)"))
    fig.tight_layout(w_pad=1.0)
    ef.savefig(fig, "profiles.svg")

    ef.maps("spread.webp", g, z, [(L("%d 時間後", "%d h") % h, BASE.at(3600 * h)) for h in (2, 4, 8, 12, 24, 48)], L("水深 (m)", "depth (m)"), 3, 3.1, 0.6,
            win=win, exag=25, pts=PTS, inflow=INFLOW, bar=200)

    fig, a = plt.subplots(figsize=(6.6, 6.0))
    S, at, E = storage(BASE, 172800), {int(p): (x, y) for p, x, y in PTS}, exchange(BASE)
    P, V = matplotlib.patches, max(v for *_, v in E)
    for p, q, v in E:
        if v < 5:
            continue
        (x0, y0), (x1, y1) = at[p], at[q]
        d = np.array([x1 - x0, y1 - y0]) / 500
        s = np.array([x0, y0]) + d * 125
        a.add_patch(P.FancyArrow(*s, *(d * 245), width=6 + 66 * v / V, head_width=36 + 76 * v / V, head_length=46, length_includes_head=True, color=ef.C_CALC if v >= 50 else "#84b9f3", lw=0))
        a.annotate("{:,.0f}".format(v), s + d * 105, xytext=(0, 9 + 16 * v / V) if d[0] else (8 + 15 * v / V, 0), textcoords="offset points", ha="center" if d[0] else "left", va="center", fontsize=8,
                   color=ef.C_REF, path_effects=ef.HALO, zorder=6)
    for n, (x, y) in at.items():
        a.add_patch(P.Circle((x, y), 112, facecolor=ef.C_WATER if S[n] > 50 else "#f1f1f1", edgecolor="#9c9c9c", lw=0.8, zorder=4))
        a.annotate(L("点 %d", "point %d") % n, (x, y + 38), ha="center", va="center", fontsize=8, color=ef.C_NOTE, zorder=7)
        a.annotate("{:,.0f}".format(S[n]) if S[n] > 5 else "0", (x, y - 34), ha="center", va="center", fontsize=9, color=ef.C_REF, zorder=7)
    a.annotate(L("流入 97,200", "inflow 97,200"), (at[4][0] - 118, at[4][1] + 60), xytext=(-8, 34), textcoords="offset points", fontsize=8.5, color=ef.C_REF, ha="center",
               arrowprops=dict(arrowstyle="-|>", color=ef.C_DX, lw=2))
    a.set_xlim(20, 1980)
    a.set_ylim(90, 1960)
    a.set_aspect("equal")
    a.axis("off")
    a.set_title(L("48 時間に窪地の間を流れた水の量(矢印)と、残った水の量(円の中)(m³)", "water that passed between the depressions in 48 h (arrows) and stayed in them (circles) (m³)"),
                fontsize=8.5, loc="center", pad=24)
    ef.savefig(fig, "paths.svg")

    ef.sheet("levels.svg", ea2d.keys_of("2"), run, nc=4, legend=ef.handles())

    if not ea2d.complete(HERE, [c for c, *_ in CASES], "sens.svg"):
        return
    v = [(ea2d.Case(HERE, c).points, n, col) for c, n, col in CASES]
    ef.sheet("sens.svg", [("2", p, "level") for p in ("4", "6", "11", "12")], [(p, col) for p, _, col in v] + run, nc=4, hgt=2.0, ncol=5,
             legend=ef.handles(runs=[(n, col) for _, n, col in v]), lims={("2", p, "level"): ((0, 12), None) for p in ("4", "6", "11", "12")})


def tables():
    p, g = BASE.points, BASE.grid[0]
    ea2d.series_table(["2"], {"2": p})
    q, v = ea2d.inflow_volume(ea2d.series("2", "inflow_m3s"), 2880), BASE.at(172800)
    print("water balance: inflow %.3f, stored %.3f, relative error %+.1e" % (q, np.nansum(v) * g.dx**2, np.nansum(v) * g.dx**2 / q - 1))
    S10, S20, S = sills(10), sills(20), storage(BASE, 172800)
    print("point: bed (m), lowest sill (m; 10 m grid, 20 m grid) and the depression beyond it, level after 48 h, difference from the sill (20 m), range of the models at the end")
    print("       water in the depression (m3), arrival (h): ENCflow, earliest and latest model")
    b20 = np.array([[float(v) for v in r.values()] for r in ea2d.table("test2_z20.csv.gz")])
    for n in range(1, 17):
        s, k = p[str(n)], ("2", str(n), "level")
        e, a = (ea2d.band_end(k)[1:], arrival(k, s)) if k in ea2d.BANDS else ((np.nan, np.nan), (np.nan,) * 3)
        e10, e20 = S10.get(n, (np.nan, 0)), S20.get(n, (np.nan, 0))
        y = 250 + 500 * ((n - 1) % 4)
        r, c = slice(int((1750 - y) // 20), int((2250 - y) // 20)), slice(25 * ((n - 1) // 4), 25 * ((n - 1) // 4) + 25)
        cap = np.maximum(e20[0] - b20[r, c], 0).sum() * 400
        print("  %2d  %.3f  %.3f %.3f -> %2d  %.3f  %+.3f  [%.3f, %.3f]   %7.0f (full: %6.0f)   %5.2f [%5.2f, %5.2f]" % (
            (n, s["z"], e10[0], e20[0], e20[1], s["level"][-1], s["level"][-1] - e20[0]) + e + (S[n], cap) + a))
    print("water that passed between the depressions in 48 h (m3)")
    print("  " + ", ".join("%d->%d %.0f" % v for v in exchange(BASE) if v[2] > 1))
    ea2d.sensitivity(["2"], p, [(c, ea2d.Case(HERE, c).points) for c, *_ in CASES if ea2d.Case(HERE, c).done])
    print("the same at 12 h: arrival (h) at points 4 5 8 11, water (m3) in the depressions 4 3 2 1 (west), 8 7 6 5 and 12 11 10")
    for c in ("",) + tuple(c for c, *_ in CASES):
        r = ea2d.Case(HERE, c)
        if r.done:
            v = storage(r, 43200)
            print("  %-8s" % (c or "default"), " ".join("%5.2f" % arrival(("2", n, "level"), r.points[n])[0] for n in ("4", "5", "8", "11")),
                  "  ", " ".join("%6.0f" % v[n] for n in (4, 3, 2, 1)), "  ", " ".join("%6.0f" % v[n] for n in (8, 7, 6, 5)), "  ", " ".join("%6.0f" % v[n] for n in (12, 11, 10)))


if __name__ == "__main__":
    ef.run(HERE, figures, tables)
