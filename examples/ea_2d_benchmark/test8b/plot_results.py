#!/usr/bin/env python3
"""ea_2d_benchmark/test8b(満杯になった下水の幹線からの溢水)の図と数表

  python3 plot_results.py [en|tables]     図(引数なしは figs/ へ日本語、en は en/figs/ へ英語)か、数表(標準出力)

  overview.webp    最大水深と、マンホールからあふれる流量、点 1・3 の水位(入口のページにも載せる)
  setup.webp       地形・道路・建物と、管の流量(与える流量と、下流の管の水位流量曲線)
  spread.webp      水深の分布(100〜300 分後)
  buildings.webp   建物の表し方を変えたときの最大水深
  series.svg       あふれる流量と、出力点の水位と流速
  sens.svg         感度(建物の表し方、近傍の数)
"""
import os
import sys

import matplotlib.colors
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402
import eafig as ef  # noqa: E402
import town  # noqa: E402
from eafig import L, plt  # noqa: E402
from make_inputs import pipe_inflow, pipe_rating  # noqa: E402

PTS = town.POINTS
MH = [((town.MANHOLE[0],), (town.MANHOLE[1],))]
CASES = (("nobld", L("建物を無視する", "buildings ignored"), ef.C_DX), ("bld25", L("建物が 1/4 以上のセルを穴に", "hole if 1/4 building"), ef.C_EQ), ("4nb", L("4 近傍", "4 neighbours"), ef.C_SCH))
KW = dict(exag=3, inflow=MH)


def load(case=""):
    """計算と、その出力点の系列。マンホールの系列 MH に、地表へ出る流量を足す
    地表へ出る流量 = (管に与えた流量 − 下流の管へ抜けた量 − マンホールの中の貯留の変化)の積算の時間微分"""
    c = ea2d.Case(HERE, case)
    if not c.done:
        return c, None
    a, m = c.table("structures/diversion0001.csv"), c.points["MH"]          # 1 列目(0 始まり)= 時刻 (分)、2 列目 = 前の行からの平均の流量
    q, t = np.array(pipe_inflow()), m["t"]
    T = np.union1d(q[:, 0], t)
    Q = np.interp(T, q[:, 0], q[:, 1])
    into = np.interp(t, T, np.r_[0, np.cumsum(np.diff(T) * 60 * (Q[1:] + Q[:-1]) / 2)])
    down = np.interp(t, a[:, 1], np.r_[0, np.cumsum(np.diff(a[:, 1]) * 60 * a[1:, 2])])
    m["out"] = into - down - (m["h"] - m["h"][0]) * c.grid[0].dx**2
    m["discharge"] = np.gradient(m["out"], t * 60)
    return c, c.points


BASE, P = load()
HOLE = np.isnan(BASE.grid[1])


def built(ax, hole=None, g=None):
    """建物(領域の穴)を濃い灰で描く"""
    g, h = g or BASE.grid[0], HOLE if hole is None else hole
    ax.imshow(np.ma.masked_where(~h, np.ones(h.shape)), extent=g.ext, cmap=matplotlib.colors.ListedColormap(["#8b8b8b"]), interpolation="nearest")


def figures():
    g, z = BASE.grid
    run = [(P, ef.C_CALC)]
    fig = plt.figure(figsize=(9.6, 4.9))
    a = fig.add_axes((0.0, 0.47, 0.67, 0.5))
    im = ef.plan(a, g, z, BASE.field("H9999"), vmax=0.4, hmin=0.02, pts=PTS, bar=100, title=L("最大水深(▲ はマンホール、灰は建物)", "maximum depth (▲: manhole, grey: buildings)"), **KW)
    built(a)
    ef.colorbar(fig, im, a, L("最大水深 (m)", "maximum depth (m)"), orientation="vertical", pad=0.01, aspect=22, fraction=0.03)
    for n, k in enumerate((("8B", "MH", "discharge"), ("8B", "1", "level"), ("8B", "2", "level"), ("8B", "3", "level"), ("8B", "3", "speed"))):
        b = fig.add_axes((0.755, 0.57, 0.245, 0.33) if n == 0 else (0.035 + 0.255 * (n - 1), 0.07, 0.2, 0.28))
        ef.panel(b, k, run, xlim=(60, 240 if n else 180))
        b.set_xlabel(L("時間 (分)", "time (min)"), color=ef.C_NOTE, labelpad=1, fontsize=8)
    fig.legend(handles=ef.handles(), loc="upper left", bbox_to_anchor=(0.03, 0.45), ncol=2, frameon=False, fontsize=8.5, borderaxespad=0.1)
    ef.savefig(fig, "overview.webp")

    road = np.loadtxt(os.path.join(HERE, "input", "rn.txt")) < 0.03
    fig = plt.figure(figsize=(9.6, 3.5))
    a = fig.add_axes((0.0, 0.05, 0.66, 0.9))
    im = ef.plan(a, g, z, z, vmin=21, vmax=38, cmap=plt.get_cmap("YlGn"), hmin=0, pts=PTS, bar=100, title=L("地盤高(淡い灰は道路と歩道、濃い灰は建物、▲ はマンホール)", "ground elevation (light grey: roads and pavements, dark grey: buildings, ▲: manhole)"), alpha=0.85, **KW)
    a.imshow(np.ma.masked_where(~road | HOLE, np.ones(z.shape)), extent=g.ext, cmap=matplotlib.colors.ListedColormap(["#c3c9cf"]), interpolation="nearest")
    a.imshow(np.ma.masked_where(~HOLE, np.ones(z.shape)), extent=g.ext, cmap=matplotlib.colors.ListedColormap(["#5a5f66"]), interpolation="nearest")
    ef.colorbar(fig, im, a, L("地盤高 (m)", "ground elevation (m)"), extend="both", orientation="vertical", pad=0.01, aspect=24, fraction=0.03)
    b = fig.add_axes((0.765, 0.58, 0.235, 0.32))
    q, m, r = np.array(pipe_inflow()), P["MH"], np.array(pipe_rating())
    b.plot(q[:, 0], q[:, 1], color=ef.C_DX, lw=1.4, label=L("管に与える流量", "given to the pipe"))
    b.plot(m["t"], np.interp(m["level"], r[:, 0], r[:, 1]), color=ef.C_SCH, lw=1.4, label=L("下流の管へ", "to the pipe downstream"))
    b.plot(m["t"], np.maximum(m["discharge"], 0), color=ef.C_CALC, lw=1.4, label=L("地表へ", "to the surface"))
    b.set_xlim(0, 200)
    b.set_ylim(0, 10.5)
    b.legend(fontsize=6.8, frameon=False, loc="upper right", borderaxespad=0.1, handlelength=1.4)
    ef.tidy(b, L("流量 (m³/s)", "discharge (m³/s)"), L("時間 (分)", "time (min)"))
    b = fig.add_axes((0.765, 0.13, 0.235, 0.27))
    b.plot(r[:, 1], r[:, 0], color=ef.C_SCH, lw=1.4)
    gl = ground()
    b.axhline(gl, color=ef.C_NOTE, lw=0.8, ls=(0, (3, 2)))
    b.annotate(L("地表", "ground"), (0.1, gl), xytext=(0, 3), textcoords="offset points", fontsize=7, color=ef.C_NOTE)
    b.set_ylim(29.3, 33)
    b.set_xlim(0, None)
    ef.tidy(b, L("マンホールの水位 (m)", "level in the manhole (m)"), L("下流の管へ流れる量 (m³/s)", "discharge into the pipe downstream (m³/s)"))
    ef.savefig(fig, "setup.webp")

    F = [(L("%d 分後", "%d min") % t, BASE.at(60 * t)) for t in (100, 120, 160, 300)]
    F = [v for v in F if v[1] is not None]
    fig, axs = plt.subplots(2, 2, figsize=(9.4, 4.7), squeeze=False, layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, h_pad=0.03)
    for n, (a, (t, f)) in enumerate(zip(axs.flat, F)):
        im = ef.plan(a, g, z, f, vmax=0.4, hmin=0.02, pts=PTS, title=t, bar=100 if n == 0 else None, label=n == 0, **KW)
        built(a)
    for a in axs.flat[len(F):]:
        a.axis("off")
    ef.colorbar(fig, im, axs, L("水深 (m)", "depth (m)"), aspect=45, fraction=0.03)
    ef.savefig(fig, "spread.webp")

    if ea2d.complete(HERE, [c for c, *_ in CASES[:2]], "buildings.webp"):
        V, top = [(ea2d.Case(HERE, c), n) for c, n, _ in CASES[:2]], until200()
        fig, axs = plt.subplots(2, 2, figsize=(9.4, 4.7), squeeze=False, layout="constrained")
        fig.get_layout_engine().set(w_pad=0.03, h_pad=0.03)
        for n, (a, (c, t)) in enumerate(zip(axs.flat, [(BASE, L("建物が半分以上のセルを穴に(既定)", "hole if half building (default)"))] + V[::-1])):
            gg, zz = c.grid
            im = ef.plan(a, gg, zz, top if n == 0 else c.field("H9999"), vmax=0.4, hmin=0.02, pts=PTS, title=t, bar=100 if n == 0 else None, label=n == 0, **KW)
            built(a, np.isnan(zz))
        ef.colorbar(fig, im, axs, L("最大水深 (m)", "maximum depth (m)"), aspect=45, fraction=0.03)
        a, d = axs[1, 1], (V[0][0].field("H9999") + V[0][0].grid[1]) - (top + z)
        w = (np.nan_to_num(top) > 0.02) & (np.nan_to_num(V[0][0].field("H9999")) > 0.02)
        ef.plan(a, g, z, None, pts=PTS, title=L("最高水位の差(建物を無視 − 既定)", "difference of the highest level (ignored − default)"), label=False, **KW)
        built(a)
        im = a.imshow(np.ma.masked_where(~w, d), extent=g.ext, cmap="RdBu_r", vmin=-0.1, vmax=0.1, interpolation="nearest")
        a.set_xlim(*g.ext[:2])
        a.set_ylim(*g.ext[2:])
        ef.colorbar(fig, im, a, L("差 (m)", "difference (m)"), extend="both", orientation="vertical", aspect=20, pad=0.01)
        for a in axs.flat:
            a.set_anchor("N")                                 # 段の中で上端をそろえる
        ef.savefig(fig, "buildings.webp")

    ef.sheet("series.svg", ea2d.keys_of("8B"), run, nc=3, w=3.2, legend=ef.handles())

    if not ea2d.complete(HERE, [c for c, *_ in CASES], "sens.svg"):
        return
    v = [(load(c)[1], n, col) for c, n, col in CASES]
    K = [("8B", "1", "level"), ("8B", "2", "level"), ("8B", "3", "level"), ("8B", "3", "speed")]
    ef.sheet("sens.svg", K, [(p, col) for p, _, col in v] + run, nc=4, hgt=2.0, ncol=5, legend=ef.handles(runs=[(n, col) for _, n, col in v]), lims={k: ((60, 200), None) for k in K})


def until200():
    """既定の計算の、200 分後までの最大水深(感度の計算と同じ期間)。水位が終わりまで上がるか一定のセルは 200 分後の水深、ほかは 5 時間の最大水深"""
    h = BASE.field("H9999")
    return np.where(h - BASE.at(18000) < 1e-3, BASE.at(12000), h)


def ground():
    """マンホールのまわりの地盤高のうち最も低いもの(水があふれ始める水位)"""
    g, z = BASE.grid
    i, j = g.cell(*town.MANHOLE)
    b = z[j - 2:j + 1, i - 2:i + 1].copy()
    b[1, 1] = np.nan
    return float(np.nanmin(b))


def tables():
    g, z = BASE.grid
    ea2d.series_table(["8B"], {"8B": P})
    m = P["MH"]
    k = np.flatnonzero(m["discharge"] > 0.01)
    print("manhole: rim %.2f m; flows out from %.1f to %.1f min, highest %.3f m3/s at %.1f min; volume out %.0f m3, flows back %.0f m3" % (
        ground(), m["t"][k[0]], m["t"][k[-1]], m["discharge"].max(), m["t"][m["discharge"].argmax()], m["out"].max(), m["out"].max() - m["out"][-1]))
    V = float(np.nansum(BASE.at(18000))) * g.dx**2
    i, j = g.cell(*town.MANHOLE)
    print("water on the ground after 300 min %.1f m3 (from the maps, without the manhole), %.1f m3 (from the balance of the pipe); active cells %d, buildings %d" % (V - BASE.at(18000)[j - 1, i - 1] * g.dx**2, m["out"][-1], (~HOLE).sum(), HOLE.sum()))
    print("point: ground, highest level and depth (m), time (min); highest speed (m/s), time; end depth")
    for n, *_ in PTS:
        s = P[n]
        a, b = s["h"].argmax(), s["speed"].argmax()
        print("  %s  %.3f   %.3f %.3f %5.1f   %.3f %5.1f   %.3f" % (n, s["z"], s["level"][a], s["h"][a], s["t"][a], s["speed"][b], s["t"][b], s["h"][-1]))
    R = [(c, load(c)[1]) for c, *_ in CASES]
    R = [v for v in R if v[1]]
    ea2d.sensitivity(["8B"], P, R)
    for k in ea2d.keys_of("8B"):
        print("  %-3s %-9s" % k[1:], " ".join("%s %.0f %+.3f (peak %.3f)" % ((c,) + ea2d.verdict(k, s[k[1]], 200) + (s[k[1]][k[2]].max(),)) for c, s in [("default", P)] + R))


if __name__ == "__main__":
    ef.run(HERE, figures, tables)
