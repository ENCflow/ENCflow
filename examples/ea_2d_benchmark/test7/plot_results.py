#!/usr/bin/env python3
"""ea_2d_benchmark/test7(川と氾濫原のつながり)の図と数表

  python3 plot_results.py [en|tables]     図(引数なしは figs/ へ日本語、en は en/figs/ へ英語)か、数表(標準出力)

  overview.webp   最大水深と、川・氾濫原の水位(入口のページにも載せる)
  setup.webp      地形・構造物と、川の横断面を 20 m 格子のセルで表したもの
  spread.webp     水の広がりと引き方(6〜72 時間後)
  river.svg       川の断面の水位と流速
  plain.svg       氾濫原の水位と流速
  steady.svg      川だけに一定の流量を流したときの水面(refs.py の不等流の水面形と)
  sens.svg        感度(川の移流項を省かない)
川の断面の流速は、川を横切る測線の流量を、公式の横断面の、計算した水位より下の面積で割ったもの(1 次元の川のモデルの流速と同じ定義)
"""
import os
import sys

import matplotlib.colors
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402
import eafig as ef  # noqa: E402
import refs  # noqa: E402
from eafig import L, plt  # noqa: E402
from make_inputs import SECTIONS  # noqa: E402

PTS = ea2d.points("7")
WIN = (383600, 386900, 237700, 245000)                        # 氾濫原のまわり
RIV = np.loadtxt(os.path.join(HERE, "input", "rw.txt")) > 0
CREST = np.loadtxt(os.path.join(HERE, "input", "crest.txt"))
ADV = L("川の移流項を省かない(既定の設定)", "with advection in the river (default setting)")
PLACE = ((386150, 243900, L("氾濫原 1", "floodplain 1")), (386150, 241900, L("氾濫原 2", "floodplain 2")), (384150, 239100, L("氾濫原 3", "floodplain 3")))


def load(case=""):
    """計算と、その出力点の系列。川の断面には断面平均の流速を足す"""
    c = ea2d.Case(HERE, case)
    if not c.done:
        return c, None
    S = refs.sections()[0]
    for n, name in enumerate(SECTIONS, 1):
        if name in c.points:
            s, q = c.points[name], c.table("fluxes/flux%04d.csv" % n)
            s["discharge"], a = np.interp(s["t"], q[:, 1], q[:, 2]), S[int(name[1:])]
            e = np.arange(a[:, 1].min() + 0.05, s["level"].max() + 0.1, 0.05)
            s["speed"] = s["discharge"] / np.interp(s["level"], e, [refs.conveyance(a, v, False)[0] for v in e])
    return c, c.points


BASE, P = load()


def along(c, name):
    """分布 name の、川の断面ごとの水位: 断面の線に近い川のセルのうち、最も低いセルの値"""
    g, z = c.grid
    h, out = c.field(name), []
    for a in refs.sections()[0].values():
        d = np.min([np.hypot(g.X - x, g.Y - y) for x, y in np.c_[np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, len(a)), a[:, 2]), np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, len(a)), a[:, 3])]], axis=0)
        j, i = np.unravel_index(np.nanargmin(np.where(RIV & (d < 12), z, np.nan)), z.shape)
        out.append(h[j, i] + z[j, i])
    return np.array(out)


def base_map(ax, f, title, label=False, bar=None, **kw):
    g, z = BASE.grid
    return ef.plan(ax, g, z, f, win=WIN, exag=4, pts=PTS, label=label, bar=bar, unit=("km", 1000), title=title, at=(0.63, 0.02), **kw)


def names(ax):
    for x, y, t in PLACE:
        ax.annotate(t, (x, y), fontsize=8, color=ef.C_REF, ha="center", path_effects=ef.HALO, zorder=7)


def figures():
    g, z = BASE.grid
    run = [(P, ef.C_CALC)]
    fig = plt.figure(figsize=(9.6, 4.6))
    a = fig.add_axes((0.0, 0.1, 0.24, 0.85))
    im = base_map(a, np.where(RIV, 0, BASE.field("H9999")), L("氾濫原の最大水深", "maximum depth on the floodplains"), True, 1000, vmax=4)
    a.imshow(np.ma.masked_where(~RIV, np.ones(z.shape)), extent=g.ext, cmap=matplotlib.colors.ListedColormap(["#5f6f80"]), interpolation="nearest")
    names(a)
    ef.colorbar(fig, im, a, L("最大水深 (m。灰は川)", "maximum depth (m; grey: river)"))
    for n, k in enumerate((("7", "M025", "level"), ("7", "M045", "level"), ("7", "6", "level"), ("7", "8", "level"), ("7", "9", "level"), ("7", "14", "level"))):
        b = fig.add_axes((0.295 + 0.245 * (n % 3), 0.55 if n < 3 else 0.09, 0.2, 0.31))
        ef.panel(b, k, run, xlim=(0, 40))
        if n > 2:
            b.set_xlabel(L("時間 (h)", "time (h)"), color=ef.C_NOTE, labelpad=1, fontsize=8)
    fig.legend(handles=ef.handles(), loc="upper left", bbox_to_anchor=(0.29, 1.0), ncol=2, frameon=False, fontsize=8.5, borderaxespad=0.1)
    ef.savefig(fig, "overview.webp")

    setup()

    F = [(L("%d 時間後", "%d h") % h, BASE.at(3600 * h)) for h in (6, 12, 18, 24, 48, 72)]
    F = [(t, np.where(RIV, 0, f)) for t, f in F if f is not None]
    fig, axs = plt.subplots(1, len(F), figsize=(1.62 * len(F), 4.1), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.02, h_pad=0.03)
    for n, (a, (t, f)) in enumerate(zip(axs, F)):
        im = base_map(a, f, t, False, 1000 if n == 0 else None, vmax=4)
        a.imshow(np.ma.masked_where(~RIV, np.ones(z.shape)), extent=g.ext, cmap=matplotlib.colors.ListedColormap(["#5f6f80"]), interpolation="nearest")
    ef.colorbar(fig, im, axs, L("氾濫原の水深 (m。灰は川)", "depth on the floodplains (m; grey: river)"), aspect=45)
    ef.savefig(fig, "spread.webp")

    K = ea2d.keys_of("7")
    ef.sheet("river.svg", [k for k in K if k[1][0] == "M"], run, nc=3, w=3.2, legend=ef.handles())
    ef.sheet("plain.svg", [k for k in K if k[1][0] != "M"], run, nc=4, legend=ef.handles())
    steady()

    if ea2d.complete(HERE, ["rivadv"], "sens.svg"):
        s = load("rivadv")[1]
        K = [("7", "M025", "level"), ("7", "M045", "level"), ("7", "2", "level"), ("7", "14", "level")]
        ef.sheet("sens.svg", K, [(s, ef.C_SCH)] + run, nc=4, hgt=2.0, legend=ef.handles(runs=[(ADV, ef.C_SCH)]),
                 lims={k: ((0, 24), (min(np.nanmin(ea2d.BANDS[k][2]), s[k[1]]["level"].min()) - 0.2, s[k[1]]["level"].max() + 0.3)) for k in K})


def setup():
    """地形・構造物と、川の横断面"""
    g, z = BASE.grid
    fig = plt.figure(figsize=(9.6, 5.0))
    a = fig.add_axes((0.0, 0.1, 0.262, 0.85))
    im = ef.plan(a, g, z, np.where(RIV, 0, z), vmin=9, vmax=15, cmap=plt.get_cmap("YlGn"), hmin=0.1, exag=4, win=WIN, pts=PTS, bar=1000, unit=("km", 1000), at=(0.63, 0.02), title=L("地盤高と出力点(青は川)", "ground, output points (blue: river)"), alpha=0.9, offset={"10": (-13, 3)})
    a.imshow(np.ma.masked_where(~RIV, np.ones(z.shape)), extent=g.ext, cmap=matplotlib.colors.ListedColormap([ef.C_CALC]), interpolation="nearest")
    names(a)
    ef.colorbar(fig, im, a, L("地盤高 (m)", "ground elevation (m)"), extend="both")
    for x, y, t, d in ((384620, 242470, L("堤防の開口", "opening"), (-46, -14)), (384905, 240890, L("暗渠", "culvert"), (-34, 14))):
        a.plot(x, y, "s", ms=5, color=ef.C_DX, mec="white", mew=0.7, zorder=8)
        a.annotate(t, (x, y), xytext=d, textcoords="offset points", fontsize=7.5, color=ef.C_REF, path_effects=ef.HALO, zorder=8, arrowprops=dict(arrowstyle="-", color=ef.C_NOTE, lw=0.6))
    S = refs.sections()[0]
    for n, name in enumerate(SECTIONS):
        s = S[int(name[1:])]
        if WIN[2] < s[:, 3].mean() < WIN[3]:
            a.plot(s[[0, -1], 2], s[[0, -1], 3], color=ef.C_REF, lw=1.6, zorder=6)
            ef.note(a, name, (s[:, 2].max(), s[:, 3].mean()), 4, -3)
        b = fig.add_axes((0.335 + 0.345 * (n % 2), 0.57 if n < 2 else 0.1, 0.31, 0.33))
        y, e = s[:, 0], s[:, 1]
        t = (s[-1, 2:] - s[0, 2:]) / np.hypot(*(s[-1, 2:] - s[0, 2:]))
        i, j = next((q[0], q[1]) for q in probe_cells() if q[2] == name)
        x0, y0 = g.xc[i - 1], g.yc[j - 1]
        ew = abs(t[0]) > abs(t[1])                             # 測線の向き(行か列)
        k = np.arange(-8, 9)
        cx, cy = (x0 + 20 * k, np.full(len(k), y0)) if ew else (np.full(len(k), x0), y0 + 20 * k)
        o = np.array([RIV[j - 1, i - 1 + v] if ew else RIV[j - 1 - v, i - 1] for v in k])
        zz = np.array([z[j - 1, i - 1 + v] if ew else z[j - 1 - v, i - 1] for v in k])
        q = (cx - s[0, 2]) * t[0] + (cy - s[0, 3]) * t[1] + y[0]
        w = 10 * abs(t[0] if ew else t[1])
        top = P[name]["level"].max()
        b.fill_between(y, e, np.maximum(top, e), color=ef.C_WATER, lw=0, label=L("計算の最高水位", "highest level computed"))
        for m in range(len(k)):
            if o[m]:
                b.plot([q[m] - w, q[m] + w], [zz[m]] * 2, color=ef.C_CALC, lw=2, label=L("20 m のセルの川底", "bed of the 20 m cells") if not m or not o[:m].any() else None)
        b.plot(y, e, color=ef.C_REF, lw=1.2, label=L("公式の横断面", "official cross-section"))
        b.set_xlim(y[0], y[-1])
        ef.tidy(b, L("断面 %s", "section %s") % name, L("左岸からの距離 (m)", "distance from the left bank (m)") if n > 1 else None, L("標高 (m)", "elevation (m)") if n % 2 == 0 else None)
        if n == 0:
            fig.legend(*b.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.33, 1.0), ncol=3, frameon=False, fontsize=8.5, borderaxespad=0.1)
    ef.savefig(fig, "setup.webp")


def probe_cells():
    with open(os.path.join(HERE, "input", "probes.csv")) as f:
        for r in list(f)[2:]:
            v = r.split(",")
            yield int(v[3]), int(v[4]), v[1]


def steady():
    """川だけに一定の流量を流したときの水面"""
    if not ea2d.complete(HERE, ["river%d%s" % (Q, a) for Q in refs.FLOWS for a in ("", "adv")], "steady.svg"):
        return
    r = ea2d.read_reference(HERE, "river")
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.2))
    x = r["dist_m"] / 1000
    for a, Q in zip(axs, refs.FLOWS):
        top = []
        a.fill_between(x, r["2d_%d" % Q], r["1d_%d" % Q], color="#dedede", lw=0, label=L("1 次元の不等流計算(通水能の求め方による幅)", "1-D backwater curves (two ways to compute the conveyance)"))
        a.plot(x, r["2d20_%d" % Q], color=ef.C_REF, lw=0.9, ls=(0, (4, 2)), label=L("同上、川底を 20 m ごとにならす", "same, bed levelled every 20 m"))
        for c, col, lab in (("river%dadv" % Q, ef.C_SCH, ADV), ("river%d" % Q, ef.C_CALC, L("ENCflow(この例題の設定)", "ENCflow (setting of this example)"))):
            top.append(along(ea2d.Case(HERE, c), "H9998"))
            a.plot(x, top[-1], color=col, lw=1.4, label=lab)
        for n in SECTIONS:
            k = x[r["section"] == int(n[1:])][0]
            a.axvline(k, color=ef.C_NOTE, lw=0.6, ls=(0, (1, 2)))
            a.annotate(n, (k, 0), xycoords=("data", "axes fraction"), xytext=(3, 3), textcoords="offset points", fontsize=7, color=ef.C_NOTE)
        a.set_xlim(0, x[-1])
        a.set_ylim(r["2d_%d" % Q].min() - 0.4, max(v.max() for v in top + [r["1d_%d" % Q]]) + 0.2)
        ef.tidy(a, L("流量 %d m³/s", "discharge %d m³/s") % Q, L("断面 M013 からの距離 (km)", "distance from section M013 (km)"), L("水位 (m)", "level (m)") if Q == refs.FLOWS[0] else None)
    fig.tight_layout(w_pad=0.8, rect=(0, 0, 1, 0.86))
    fig.legend(*axs[0].get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False, fontsize=8, borderaxespad=0.1)
    ef.savefig(fig, "steady.svg")


def tables():
    ea2d.series_table(["7"], {"7": P})
    print("points without a band, level: peak and end")
    for n in [p[0] for p in PTS if ("7", p[0], "level") not in ea2d.BANDS]:
        print("  %-4s bed %.2f  peak %.2f at %.1f h  end %.2f" % (n, P[n]["z"], P[n]["level"].max(), P[n]["t"][P[n]["level"].argmax()] / 60, P[n]["level"][-1]))
    q, d = ea2d.inflow_volume(ea2d.series("7", "inflow_m3s"), 4320), BASE.table("structures/diversion0001.csv")
    print("inflow volume %.4g m3" % q)
    g, z = BASE.grid
    print("volume on the floodplains (10^6 m3): 1 (y > 242385), 2 (240900-242385), 3 (y < 240900), east bank included")
    for h in (6, 12, 18, 24, 48, 72):
        f = BASE.at(3600 * h)
        if f is not None:
            v = np.where(RIV, 0, np.nan_to_num(f)) * g.dx**2 / 1e6
            print("  %2d h  %.2f  %.2f  %.2f   flooded area (deeper than 0.1 m) %.2f km2" % (h, v[g.Y > 242385].sum(), v[(g.Y > 240900) & (g.Y < 242385)].sum(), v[g.Y < 240900].sum(), (v * 1e6 / g.dx**2 > 0.1).sum() * g.dx**2 / 1e6))
    print("discharge at the sections (m3/s): highest, time (h); at 9 h")
    for n in SECTIONS:
        s = P[n]
        print("  %s  %.0f at %.1f h;  %.0f" % (n, s["discharge"].max(), s["t"][s["discharge"].argmax()] / 60, np.interp(540, s["t"], s["discharge"])))
    r = ea2d.read_reference(HERE, "river")
    if r:
        print("river only, steady flow: levels at the sections (m): 1-D (hydraulic radius), 1-D (depth by depth), same with the bed levelled every 20 m, ENCflow, ENCflow with advection")
        for Q in refs.FLOWS:
            E = [along(ea2d.Case(HERE, "river%d%s" % (Q, a)), "H9998") if ea2d.Case(HERE, "river%d%s" % (Q, a)).done else np.full(len(r["section"]), np.nan) for a in ("", "adv")]
            for n in SECTIONS:
                k = int(np.flatnonzero(r["section"] == int(n[1:]))[0])
                print("  %d m3/s %s " % (Q, n), " ".join("%.2f" % v[k] for v in [r["%s_%d" % (c, Q)] for c in ("1d", "2d", "2d20")] + E))
            print("  mean over the sections, minus 1-D (depth by depth):", " ".join("%+.2f" % (v - r["2d_%d" % Q]).mean() for v in [r["1d_%d" % Q], r["2d20_%d" % Q]] + E))
    s = load("rivadv")[1]
    if s:
        ea2d.sensitivity(["7"], P, [("rivadv", s)])
        for k in ea2d.keys_of("7"):
            v, b = ea2d.verdict(k, s[k[1]], 1440), ea2d.verdict(k, P[k[1]], 1440)
            print("  %-4s %-5s default %5.1f %+.2f   with advection %5.1f %+.2f" % (k[1:] + b + v))


if __name__ == "__main__":
    ef.run(HERE, figures, tables)
