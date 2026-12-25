#!/usr/bin/env python3
"""okushiri_tsunami の図(事前に make run と make sens で計算しておく)。比較の値は compare.py

  python3 plot_results.py        日本語の図(figs/)と比較の表(標準出力。英語)
  python3 plot_results.py en     英語の図(en/figs/)

  setup.webp      津波の初期水位と格子の範囲、島の地形(入力だけ。計算結果を使わない)
  runup.svg       海岸に沿った遡上高(計測と計算。東西南北の海岸ごと)
  aonae.webp      青苗の岬のまわりの水面の移り変わりと、最大の浸水の範囲
  gauges.svg      検潮記録(江差・岩内)との比較と、青苗の岬の両側の水位
  valley.webp     モナイの谷の最大の浸水(格子 50・16.7・5.6 m)と、沖の水位(模型実験で与えた波との比較)
  regions.svg     19 の区間の遡上高(計測、この例題、NTHMP の報告書にある別のモデル)
  sens.svg        設定を変えたときの K(海岸ごと)と、最高の遡上高
valley.webp の模型の波は、モナイ谷の例題(../monai_valley)のデータがあるときだけ描く。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from matplotlib.patches import Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compare as cp  # noqa: E402
import make_init as mi  # noqa: E402

sys.path.insert(0, os.path.join(HERE, "..", "..", "test", "Scripts"))
import figsave  # noqa: E402

EN = sys.argv[1:] == ["en"]
FIGS = os.path.join(HERE, "en", "figs") if EN else os.path.join(HERE, "figs")
plt.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 8.5
C_COM, C_2, C_3, C_OBS, C_NOTE, C_GRID, C_REF = "#257de0", "#f47230", "#00b894", "#191919", "#555555", "#dddddd", "#a8a8a8"
LAB = os.path.join(HERE, "..", "monai_valley", "data_noaa", "input_wave.txt")      # 模型実験で沖の端に与えた波(縮尺 1/400)
PLACES = {"kamuiwaki": ("神威脇", "Kamuiwaki"), "valley": ("モナイの谷", "valley of Monai"), "aonae": ("青苗", "Aonae"),
          "hatsumatsumae": ("初松前", "Hatsumatsumae"), "inaho": ("稲穂", "Inaho"), "okushiri": ("奥尻", "Okushiri")}
COAST = {"all": ("全体", "all"), "west": ("西", "west"), "south": ("南", "south"), "east": ("東", "east"), "north": ("北", "north")}
REGION = (("幌内", "Horonai"), ("神威脇", "Kamuiwaki"), ("清次郎歌岬の南", "S of Seijiro-uta C."), ("藻内川河口", "Monai River mouth"),
          ("湯浜", "Yuhama"), ("モナイの谷", "valley of Monai"), ("千畳浜", "Senjohama"), ("米岡", "Komeoka"), ("青苗(灯台の下)", "Aonae (lighthouse)"),
          ("青苗", "Aonae"), ("初松前", "Hatsumatsumae"), ("海栗前", "Nonamae"), ("稲穂", "Inaho"), ("松江", "Matsue"),
          ("宮津", "Miyazu"), ("玉浦", "Tamaura"), ("勘太浜", "Kantahama"), ("恩顧歌", "Onko-uta"), ("谷地", "Yachi"))
SENS = {"base": ("基本(海岸 50 m と 150 m)", "base (50 m and 150 m coasts)"), "fine": ("島の全体を 50 m", "50 m on the whole island"),
        "b150": ("島の全体を 150 m", "150 m on the whole island"), "n015": ("粗度 0.015", "n = 0.015"), "n035": ("粗度 0.035", "n = 0.035"),
        "fixbed": ("地盤は動かさず水面だけ", "bed kept, surface moved"), "grav2": ("急斜面の補正あり(既定)", "steep-slope correction (default)"),
        "dthalf": ("時間刻み 1/2", "half the time step")}


def L(ja, en):
    return en if EN else ja


def save(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    figsave.save(fig, os.path.join(FIGS, name), dpi=130, bbox_inches="tight")
    plt.close(fig)


def style(ax):
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def before(g, name="base"):
    """地震の前の標高"""
    return np.loadtxt(os.path.join(HERE, "input_" + name, "z0_%s.txt" % g))[::-1]


def frame(ax, g, **kw):
    (x, y), d, (nx, ny) = cp.origin(g), mi.GRID[g][0] / 1000, mi.GRID[g][5]
    ax.add_patch(Rectangle((x, y), nx * d, ny * d, fc="none", **kw))
    return x, y, x + nx * d, y + ny * d


def extent(g):
    (x, y), d, (nx, ny) = cp.origin(g), mi.GRID[g][0] / 1000, mi.GRID[g][5]
    return x, x + nx * d, y, y + ny * d


def fig_setup():
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.2, 6.6), gridspec_kw={"width_ratios": [1, 1.28]}, constrained_layout=True)
    z, e = before("a"), np.loadtxt(os.path.join(HERE, "input_base", "e_a.txt"))[::-1]
    x, y = cp.centers("a")
    m = a.imshow(e, extent=extent("a"), origin="lower", cmap="RdBu_r", vmin=-5, vmax=5)
    a.contourf(x, y, z, [0, 9999], colors=["#d9d5cc"], alpha=0.75)
    a.contour(x, y, z, [0], colors="k", linewidths=0.6)
    a.contour(x, y, e, [-1, 1, 2, 3, 4], colors=C_NOTE, linewidths=0.5)
    frame(a, "b", ec="k", lw=1.2)
    for k, t, at in ((0, ("江差", "Esashi"), "right"), (1, ("岩内", "Iwanai"), "right")):
        i, j = mi.PROBE["a"][k]
        a.plot(x[i], y[j], "o", ms=5, mfc="w", mec="k")
        a.annotate(L(*t), (x[i], y[j]), (-5, -2), textcoords="offset points", ha=at, va="top")
    for k, (name, lon, lat, _) in enumerate(cp.WITNESS[:4]):             # 証言の到達時刻がある、江差と岩内のほかの所
        p = cp.km(lon, lat, "runup")
        a.plot(*p, "o", ms=2.5, color="k")
        a.annotate(L(("須築", "瀬棚", "大成", "島牧")[k], name), p, (3.5, 0), textcoords="offset points", va="center", fontsize=7)
    a.annotate(L("奥尻島\n(格子 b の範囲)", "Okushiri\nIsland (grid b)"), (12, 0), (14, -34), arrowprops=dict(arrowstyle="-", lw=0.8), ha="center", va="center")
    a.text(77, 10, L("北海道", "Hokkaido"), ha="center", va="center")
    a.set(xlabel=L("東へ (km)", "east (km)"), ylabel=L("北へ (km)", "north (km)"),
          title=L("(a) 津波の初期水位と格子 a の範囲", "(a) initial water level, extent of grid a"))
    fig.colorbar(m, ax=a, label=L("水位の変化 = 地盤の変位 (m)", "change of level = displacement of the bed (m)"), shrink=0.6)
    z = before("b")
    x, y = cp.centers("b")
    sea = [-2000, -800, -400, -200, -100, -50, -20, 0]
    m = b.contourf(x, y, z, sea, colors=plt.cm.Blues_r(np.linspace(0.2, 0.9, 7)))
    b.contourf(x, y, z, [0, 20, 50, 1000], colors=["#f2ead8", "#dccfae", "#b9a987"])
    b.contour(x, y, z, [0], colors="k", linewidths=0.8)
    for g, t, at in (("c23", "c23 (50 m)", (3.87, 16.6)), ("c1", "c1\n(50 m)", (9.45, 4.9)), ("d1", "d1 (16.7 m)", (3.87, 11.2))):
        frame(b, g, ec="#c0392b", lw=1.1)
        b.text(*at, t, color="#c0392b", ha="left", va="center", fontsize=7.5)
    for k, p, q in (("kamuiwaki", (2.1, 18.8), (4.8, 19.6)), ("valley", (2.99, 11.72), (6.0, 14.6)), ("aonae", (5.4, 6.0), (7.6, 5.0)),
                    ("hatsumatsumae", (6.95, 7.25), (12.2, 6.2)), ("inaho", (14.1, 25.2), (16.6, 26.6)), ("okushiri", (11.4, 19.1), (15.4, 18.2))):
        b.annotate(L(*PLACES[k]), p, q, ha="center", va="center", arrowprops=dict(arrowstyle="-", lw=0.7, shrinkA=1, shrinkB=0),
                   bbox=dict(fc="w", ec="none", alpha=0.7, pad=0.8))
    b.set(xlabel=L("東へ (km)", "east (km)"), aspect="equal", xlim=(0, 22.95), ylim=(0, 31.05),
          title=L("(b) 格子 b(150 m)と細かい格子", "(b) grid b (150 m) and the finer grids"))
    fig.colorbar(m, ax=b, label=L("海の標高 (m)。陸は 0〜20、20〜50、50 m 以上", "sea-bed elevation (m); land: 0-20, 20-50, above 50 m"), shrink=0.6)
    save(fig, "setup.webp")


def fig_runup(case="base"):
    p, c = cp.points(), cp.cells(case)
    c = c[c[:, 3] > 0]
    pw, cw = cp.coast(p[:, 0], p[:, 1]), cp.coast(c[:, 0], c[:, 1])
    w, h, mh, top = 9.2, 8.7, 3.7, 34                      # 図の幅と高さ、地図の高さ (インチ)、西の図の目盛の上限 (m)
    x1, y0, y1 = 15.6, 4.0, 27.0                           # 地図の範囲 (km)
    mw = mh * x1 / (y1 - y0)
    sw = (w - 0.55 - 0.1 - 0.24 - mw) / 2
    fig = plt.figure(figsize=(w, h))

    def axes(x, y, dx, dy):
        return fig.add_axes([x / w, y / h, dx / w, dy / h])
    ax = {"north": axes(0.55, 7.1, w - 0.65, 1.25), "west": axes(0.55, 2.75, sw, mh), "map": axes(0.67 + sw, 2.75, mw, mh),
          "east": axes(0.79 + sw + mw, 2.75, sw, mh), "south": axes(0.55, 0.45, w - 0.65, 1.6)}
    d = 0.3
    for side, t in (("north", ("(a) 北", "(a) north")), ("west", ("(b) 西", "(b) west")), ("east", ("(d) 東", "(d) east")), ("south", ("(e) 南", "(e) south"))):
        a, q = ax[side], c[cw == side]
        along = side in ("west", "east")                   # 西と東は縦(北へ)、北と南は横(東へ)に沿って並べる
        k = np.floor(q[:, 1 if along else 0] / d).astype(int)
        for n, i in enumerate(sorted(set(k))):
            v = q[k == i, 2]
            lo, size = v.min(), max(v.max() - v.min(), 0.15)
            kw = dict(color=C_COM, alpha=0.45, lw=0, label=L("計算(海岸 300 m ごとの範囲)", "computed (range in every 300 m)") if n == 0 else None)
            if along:
                a.barh((i + 0.5) * d, size, left=lo, height=d, **kw)
            else:
                a.bar((i + 0.5) * d, size, bottom=lo, width=d, **kw)
        for s, kw, lab in ((p[:, 3] < 3, dict(mfc=C_OBS), ("計測", "measured")), (p[:, 3] == 3, dict(mfc="w"), ("計測(区分 3)", "measured (class 3)"))):
            r = p[(pw == side) & s]
            a.plot(*((r[:, 2], r[:, 1]) if along else (r[:, 0], r[:, 2])), "o", ms=3.8, mec=C_OBS, mew=0.8, label=L(*lab), **kw)
        a.set_title(L(*t), loc="left" if side in ("north", "south") else "center")
        style(a)
    if cp.done("valley"):
        v, _, y = cp.highest("valley", cp.PLACES["valley"])
        ax["west"].plot(v, y, "D", ms=5, color=C_2, label=L("計算(谷を 5.6 m の格子)", "computed (5.6 m in the valley)"))
    m = p[p[:, 2].argmax()]
    ax["west"].annotate(L("モナイの谷 %.1f m", "valley of Monai, %.1f m") % m[2], (m[2], m[1]), (33.5, 14), fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.7))
    height, east = L("遡上高 (m)", "run-up height (m)"), L("東へ (km)", "east (km)")
    ax["west"].set(xlim=(top, 0), ylim=(y0, y1), xlabel=height, ylabel=L("北へ (km)", "north (km)"))
    ax["east"].set(xlim=(0, top), ylim=(y0, y1), xlabel=height)
    ax["east"].tick_params(labelleft=False)
    ax["north"].set(xlim=(3, 15.2), ylim=(0, 14), ylabel=height, xlabel=east)
    ax["south"].set(xlim=(2.8, 9.6), ylim=(0, 24), ylabel=height, xlabel=east)
    for x, y, t in ((5.35, 22.5, PLACES["aonae"]), (7.55, 22.5, PLACES["hatsumatsumae"]), (8.7, 22.5, ("松江", "Matsue"))):
        ax["south"].text(x, y, L(*t), ha="center", va="center", color=C_NOTE)
    ax["west"].legend(frameon=False, loc="lower left", fontsize=7.8, bbox_to_anchor=(0, -0.01))
    a, z = ax["map"], before("b")
    x, y = cp.centers("b")
    a.contourf(x, y, z, [0, 9999], colors=["#ece6d8"])
    a.contour(x, y, z, [0], colors="k", linewidths=0.8)
    a.plot(p[:, 0], p[:, 1], "o", ms=2.2, color=C_OBS)
    for u, v in (((0.4, 15.2), (22.3, 22.3)), ((0.4, 4.5), (7.3, 7.3)), ((4.5, 4.5), (7.3, 10.4)), ((4.5, 15.2), (10.4, 10.4))):
        a.plot(u, v, color="#c0392b", lw=0.8)
    for k, q in (("west", (1.3, 14.5)), ("south", (12.0, 7.2)), ("east", (13.6, 14.5)), ("north", (6.4, 25.3))):
        a.text(*q, L(*COAST[k]), color="#c0392b", ha="center", va="center")
    a.set(xlim=(0, x1), ylim=(y0, y1), xlabel=east, title=L("(c) 計測点と海岸の区分", "(c) points and coasts"))
    a.set_yticks([])
    a.set_xticks([5, 10, 15])
    for s in ("top", "right", "left"):
        a.spines[s].set_visible(False)
    save(fig, "runup.svg")


def levels(case, g, name):
    """水位(乾いたセルは nan)"""
    z, h = cp.bed(case, g), cp.bil(case, g, name)
    return np.where(h >= cp.WET, z + h, np.nan)


def fig_aonae(minutes=(5, 7, 10, 12, 14), case="base"):
    z, z0 = cp.bed(case, "c1"), before("c1")
    x, y = cp.centers("c1")
    fig, ax = plt.subplots(2, 3, figsize=(9.2, 5.1), constrained_layout=True, sharex=True, sharey=True)
    shade = LightSource(315, 45).hillshade(z, vert_exag=2, dx=50, dy=50)
    for a, t in zip(ax.flat, list(minutes) + [None]):
        a.imshow(shade, extent=extent("c1"), origin="lower", cmap="gray", vmin=-0.4, vmax=1.15)
        if t is None:
            a.set_facecolor("#c0c0c0")
            e = np.where(z0 > 0, levels(case, "c1", "H9999"), np.nan)
            top = a.imshow(e, extent=extent("c1"), origin="lower", cmap="Blues", vmin=0, vmax=20, alpha=0.9)
        else:
            for g in ("b", "c1"):                          # c1 の南の端より先は、b の値
                im = a.imshow(levels(case, g, "H%04d" % t), extent=extent(g), origin="lower", cmap="RdBu_r", vmin=-8, vmax=8)
        a.contour(x, y, z0, [0], colors="k", linewidths=0.8)
        a.set_title(L("%d 分", "%d min") % t if t else L("最大の浸水(陸の最高水位)", "largest flooding (highest level on land)"))
        a.set(xlim=(4.0, 9.15), ylim=(3.5, 8.7), aspect="equal")
    for a in ax[1]:
        a.set_xlabel(L("東へ (km)", "east (km)"))
    for a in ax[:, 0]:
        a.set_ylabel(L("北へ (km)", "north (km)"))
    for t, p, q in ((PLACES["aonae"], (5.35, 6.3), (6.0, 5.0)), (PLACES["hatsumatsumae"], (6.95, 7.25), (7.9, 6.5))):
        ax[0, 0].annotate(L(*t), p, q, ha="center", va="center", arrowprops=dict(arrowstyle="-", lw=0.7), bbox=dict(fc="w", ec="none", alpha=0.7, pad=0.8))
    fig.colorbar(im, ax=ax[0], label=L("水位 (m)", "water level (m)"), shrink=0.9)
    fig.colorbar(top, ax=ax[1], label=L("最高水位 (m)", "highest level (m)"), shrink=0.9)
    save(fig, "aonae.webp")


def fig_gauges(case="base"):
    fig, ax = plt.subplots(3, 1, figsize=(7.8, 6.4), sharex=True, constrained_layout=True)
    for k, (a, name, t) in enumerate(zip(ax, ("esashi", "iwanai"), (("(a) 江差", "(a) Esashi"), ("(b) 岩内", "(b) Iwanai"))), 1):
        o = np.genfromtxt(os.path.join(mi.DATA, name + ".csv"), delimiter=",", skip_header=1)
        a.plot(*cp.probe(case, "a", k), color=C_COM, lw=1.3, label=L("計算(格子 a、450 m)", "computed (grid a, 450 m)"))
        a.plot(o[:, 0], o[:, 1], "o-", color=C_OBS, ms=3.5, lw=1.1, label=L("検潮記録", "tide gauge"))
        a.set_title(L(*t), loc="left")
    for k, col, t in ((1, C_COM, ("青苗の岬の西の沖", "west of the cape of Aonae")), (2, C_2, ("東の沖", "east of the cape"))):
        ax[2].plot(*cp.probe(case, "c1", k), color=col, lw=1.3, label=L(*t))
    ax[2].axvspan(4, 5, color="#e4e4e4", lw=0, label=L("証言の到達時刻", "arrival reported by witnesses"))
    ax[2].set_title(L("(c) 青苗(格子 c1、50 m)", "(c) Aonae (grid c1, 50 m)"), loc="left")
    for a, y in zip(ax, ((-2.8, 3.5), (-2.8, 3.5), (-5.5, 11))):
        a.axhline(0, color=C_NOTE, lw=0.6)
        a.set(xlim=(0, 60), ylim=y, ylabel=L("水位 (m)", "water level (m)"))
        a.legend(frameon=False, fontsize=7.8, loc="upper right", ncol=3)
        style(a)
    ax[2].set_xlabel(L("地震からの時間 (分)", "minutes after the earthquake"))
    save(fig, "gauges.svg")


def fig_valley():
    fig, ax = plt.subplot_mosaic([["a", "b", "c"], ["d", "d", "d"]], figsize=(9.2, 5.8), layout="constrained", height_ratios=[1.25, 1])
    ax = [ax[k] for k in "abcd"]
    z = cp.bed("valley", "e1")
    x, y = cp.centers("e1")
    shade = LightSource(315, 45).hillshade(z, vert_exag=1, dx=50 / 9, dy=50 / 9)
    for a, (case, g, t) in zip(ax, (("base", "c23", "(a) 50 m"), ("valley17", "d1", "(b) 16.7 m"), ("valley", "e1", "(c) 5.6 m"))):
        a.imshow(shade, extent=extent("e1"), origin="lower", cmap="gray", vmin=-0.4, vmax=1.15)
        im = a.imshow(levels(case, g, "H9999"), extent=extent(g), origin="lower", cmap="Blues", vmin=0, vmax=25, alpha=0.8)
        a.contour(x, y, z, np.arange(5, 60, 5), colors=C_NOTE, linewidths=0.5)
        a.contour(x, y, z, [0], colors="k", linewidths=0.9)
        v, px, py = cp.highest(case, cp.PLACES["valley"])
        p = cp.points()
        p = p[p[:, 2] > 31]
        a.plot(p[:, 0], p[:, 1], "*", ms=11, mfc="#ffd400", mec="k", mew=0.7)
        a.plot(px, py, "o", ms=9, mfc="none", mec=C_2, mew=2)
        a.annotate("%.1f m" % v, (px, py), (0, 9), textcoords="offset points", ha="center", va="bottom", bbox=dict(fc="w", ec="none", alpha=0.8, pad=0.8))
        a.set(xlim=(2.77, 3.03), ylim=(11.57, 11.81), aspect="equal", title=t, xlabel=L("東へ (km)", "east (km)"), xticks=(2.8, 2.9, 3.0))
    ax[0].set_ylabel(L("北へ (km)", "north (km)"))
    for a in ax[1:3]:
        a.tick_params(labelleft=False)
    fig.colorbar(im, ax=ax[:3], label=L("最高水位 (m)", "highest level (m)"), shrink=0.8)
    a = ax[3]
    t, e = cp.probe("base", "b", 1)                        # 初めの水面(地盤と一緒に沈んでいる)から測る。模型の地形は地震の前の標高
    waves = [((t, e - e[0]), C_COM, L("この例題(波源モデルから計算)", "this example (from the source model)"))]
    if os.path.exists(LAB):                                # 相似則: 長さは 400 倍、時間は 20 倍
        w = np.loadtxt(LAB, skiprows=1)
        waves.append(((w[:, 0] * 20 / 60, w[:, 1] * 400), C_OBS, L("模型実験で与えた波(実物の寸法に直した値)", "wave given in the laboratory (full scale)")))
    for (t, e), col, lab in waves:
        a.plot(t - t[e.argmax()], e, color=col, lw=1.4, label=lab)
        a.annotate("%.1f m" % e.max(), (0, e.max()), (0, 3), textcoords="offset points", ha="center", color=C_NOTE)
    a.axhline(0, color=C_NOTE, lw=0.6)
    a.set(xlim=(-2.6, 5), ylim=(-6, 8.5), xlabel=L("最高水位からの時間 (分)", "minutes from the highest level"), ylabel=L("初めの水面からの高さ (m)", "height above the initial surface (m)"),
          title=L("(d) 谷の約 2 km 沖(水深 55 m)", "(d) about 2 km off the valley (55 m deep)"))
    a.legend(frameon=False, fontsize=7.8, loc="upper right")
    style(a)
    save(fig, "valley.webp")


def fig_regions(case="base"):
    fig, a = plt.subplots(figsize=(9.2, 4.4), constrained_layout=True)
    order = (1, 2, 3, 5, 6, 4, 7, 8, 9, 10, 11, 14, 18, 19, 16, 15, 17, 13, 12)   # 北西の端から、島のまわりを左回りに 1 周する順
    q = cp.regions(case)
    for k, i in enumerate(order, 1):
        r, (e, m, _, n), one = cp.REGIONS[i - 1], q[i - 1], k == 2
        a.plot([k - 0.24] * 2, r[2], color=C_OBS, lw=1.2, marker="_", ms=6, label=L("計測(Kato・Tsuji 1994)", "measured (Kato and Tsuji 1994)") if one else None)
        if n:
            a.plot([k - 0.08] * 2, [e[0], e[2]], color=C_OBS, lw=5, solid_capstyle="butt", label=L("計測(東北大学)", "measured (Tohoku University)") if one else None)
        a.plot([k + 0.1] * 2, [m[0], m[2]], color=C_COM, lw=5, solid_capstyle="butt", label=L("計算(この例題)", "computed (this example)") if one else None)
        a.plot([k + 0.28] * 2, r[3], color=C_REF, lw=5, solid_capstyle="butt", label=L("計算(ALASKA モデル。NTHMP 2012)", "computed (ALASKA model, NTHMP 2012)") if one else None)
    a.set(xticks=range(1, 20), xlim=(0.4, 19.6), ylim=(0, 34), ylabel=L("遡上高 (m)", "run-up height (m)"))
    a.set_xticklabels(["%d %s" % (i, L(*REGION[i - 1])) for i in order], rotation=50, ha="right", rotation_mode="anchor")
    for v in (8.5, 12.5, 16.5):
        a.axvline(v, color=C_NOTE, lw=0.6)
    for u, t in ((4.5, COAST["west"]), (10.5, COAST["south"]), (14.5, COAST["east"]), (18, COAST["north"])):
        a.text(u, 33, L(*t), ha="center", va="top", color=C_NOTE)
    a.legend(facecolor="w", edgecolor="none", framealpha=1, fontsize=8, loc="upper right", bbox_to_anchor=(1, 0.93))
    style(a)
    a.grid(axis="x", visible=False)
    save(fig, "regions.svg")


def fig_sens():
    cs = [c for c in SENS if cp.done(c)]
    fig, ax = plt.subplots(1, 8, figsize=(9.2, 0.3 * len(cs) + 1.5), sharey=True, constrained_layout=True)
    k = {c: cp.aida_by_coast(c) for c in cs}
    rows = [("Takahashi 1994", None)] + [(L(*SENS[c]), c) for c in cs]
    for a, w in zip(ax, COAST):
        a.axvline(1, color=C_OBS, lw=1)
        for i, (_, c) in enumerate(rows):
            a.plot((cp.TAKAHASHI if c is None else k[c])[w][0], i, "D", ms=5.5, color=C_REF if c is None else C_COM)
        a.set(xlim=(0.68, 1.42), xticks=(0.8, 1, 1.2), xticklabels=("0.8", "1", "1.2"), title=L(*COAST[w]))
        style(a)
    p = cp.points()
    for a, w in zip(ax[5:], cp.PLACES):
        (x0, x1, y0, y1) = cp.PLACES[w]
        m = p[(p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1), 2].max()
        a.axvline(m, color=C_OBS, lw=1)
        for i, (_, c) in enumerate(rows):
            if c:
                a.plot(cp.highest(c, cp.PLACES[w])[0], i, "D", ms=5.5, color=C_COM)
        name = L(*PLACES[w]).replace("of ", "of\n").replace("Hatsum", "Hatsu-\nm")      # 幅の狭い枠なので、英語の長い名前は 2 行に
        a.set(xlim=(0, 36), xticks=(0, 15, 30), title=name)
        style(a)
    ax[0].set(yticks=range(len(rows)), yticklabels=[r[0] for r in rows])
    ax[0].invert_yaxis()
    ax[2].set_xlabel(L("K = 計測 ÷ 計算(海岸ごとの幾何平均)", "K = measured / computed (geometric mean by coast)"))
    ax[6].set_xlabel(L("最高の遡上高 (m)", "highest run-up (m)"))
    save(fig, "sens.svg")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["en"]):
        sys.exit("usage: python3 plot_results.py [en]\ndraws the figures in figs/ (en: in English, in en/figs/) and prints the comparison")
    fig_setup()
    if cp.done("base"):
        fig_runup()
        fig_aonae()
        fig_gauges()
        fig_regions()
        fig_sens()
        if cp.done("valley") and cp.done("valley17"):
            fig_valley()
    if not EN:
        cp.show([c for c in mi.CASES if cp.done(c)])
