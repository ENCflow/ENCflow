#!/usr/bin/env python3
"""monai_valley の図(事前に make run と make sens で計算しておく)。計測値は data_noaa/ と compare.py

  python3 plot_results.py        日本語の図(figs/)と比較の表(標準出力。英語)
  python3 plot_results.py en     英語の図(en/figs/)

  setup.webp      模型の地形と波高計・測線、沖の端に与える水位(入力だけ。計算結果を使わない)
  gauges.svg      波高計 5・7・9 の水位(計測、浅水流、非静水圧 + 砕波)
  maps.webp       谷のまわりの水面の移り変わり(浅水流)と、最大の浸水の範囲
  runup.svg       遡上高(6 回の試行、この例題の計算、ほかのモデルの最大遡上高)
  sens.svg        設定を変えたときの最大遡上高と、波高計の最高水位の比
  train.svg       主な波のあとに続く短い波の列(計測、2.8 cm の格子の浅水流と、砕波の扱いを外した非静水圧)
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, ListedColormap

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
C_SWE, C_NH, C_BR, C_FINE, C_OBS, C_NOTE, C_GRID = "#257de0", "#f47230", "#00b894", "#7b5cd6", "#191919", "#555555", "#dddddd"
RUNLINES = (2.2062, 2.32)
WIN = (4.35, 5.488, 1.2, 2.75)                             # 谷のまわりの図の範囲 (m)
# 図に並べるケース: (ケース, 色, (日, 英))。波高計の図は base と nhbr だけ(dx7・dx35 は base とほぼ重なる)
MAIN = (("base", C_SWE, ("浅水流 1.4 cm", "shallow water, 1.4 cm")), ("dx7", C_BR, ("浅水流 0.7 cm", "shallow water, 0.7 cm")),
        ("dx35", C_FINE, ("浅水流 0.35 cm", "shallow water, 0.35 cm")),
        ("nhbr", C_NH, ("非静水圧 + 砕波 1.4 cm", "non-hydrostatic + breaking, 1.4 cm")))
# 短い波の列の図に並べるケース(2.8 cm の格子どうし)
TRAIN = (("dx28", C_SWE, ("浅水流 2.8 cm", "shallow water, 2.8 cm")),
         ("nh28", C_NH, ("非静水圧 2.8 cm、砕波の扱いなし", "non-hydrostatic without breaking, 2.8 cm")))
# ほかのモデルの最大遡上高 (cm)。NTHMP 2012 の本文の値(GeoClaw は 8〜10 cm という範囲だけが書かれている)
OTHERS = (("FUNWAVE-TVD", 7.43), ("SELFE", 9.0), ("GeoClaw", (8.0, 10.0)), ("MOST", 10.4))
SENS = {"base": ("基本(1.4 cm、n = 0.012)", "base (1.4 cm, n = 0.012)"), "dx28": ("格子 2.8 cm", "2.8 cm grid"),
        "dx7": ("谷のまわり 0.7 cm", "0.7 cm around the valley"), "dx35": ("谷のまわり 0.35 cm", "0.35 cm around the valley"),
        "n000": ("粗度 0", "n = 0"), "n010": ("粗度 0.010", "n = 0.010"), "n014": ("粗度 0.014", "n = 0.014"),
        "n030": ("粗度 0.030", "n = 0.030"), "long": ("沖へ 4.2 m 延ばす", "4.2 m longer offshore"),
        "nhbr": ("非静水圧 + 砕波", "non-hydrostatic + breaking"),
        "nh28": ("非静水圧、砕波なし、格子 2.8 cm", "non-hydrostatic, no breaking, 2.8 cm grid"), "cap2": ("エッジ水深 = 上流側", "upstream edge depth"),
        "dthalf": ("時間刻み 1/2", "half the time step"), "grav2": ("急斜面の補正あり(既定)", "steep-slope correction (default)"),
        "dd1": ("移動限界水深 1 mm(既定)", "depth threshold 1 mm (default)")}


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


def fig_setup():
    z = mi.grid(1, 0) * 100
    x, y = mi.centers(1, 0, z.shape)
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.2, 3.5), gridspec_kw={"width_ratios": [1.45, 1]}, constrained_layout=True)
    lv = [-13.6, -12, -10, -8, -6, -4, -2, 0, 2, 4, 6, 8, 10, 12.6]
    col = list(plt.cm.Blues_r(np.linspace(0.25, 0.85, 7))) + list(plt.cm.YlOrBr(np.linspace(0.12, 0.62, 6)))
    m = a.contourf(x, y, z, lv, colors=col)
    a.contour(x, y, z, [0], colors="k", linewidths=0.9)
    for k, gx, gy in mi.GAUGES:
        a.plot(gx, gy, "o", ms=5, mfc="w", mec="k")
        a.annotate(str(k), (gx, gy), (-6, 0), textcoords="offset points", ha="right", va="center")
    for v, q in zip(RUNLINES, ("top", "bottom")):
        a.plot([4.7, 5.47], [v, v], color="#c0392b", lw=1.1)
        a.text(4.2, 2.55 if q == "top" else 2.75, "y = %g m" % v, color="#c0392b", ha="right", va="center", fontsize=7.5)
        a.plot([4.22, 4.7], [2.55 if q == "top" else 2.75, v], color="#c0392b", lw=0.6)
    a.annotate(L("谷(最大遡上)", "valley (highest run-up)"), (5.16, 1.88), (4.05, 0.62), fontsize=8,
               arrowprops=dict(arrowstyle="->", lw=0.9), ha="center")
    a.text(3.37, 1.42, L("島", "island"), ha="center", va="center", fontsize=8)
    a.annotate(L("沖の水位を\n与える端", "water level\ngiven here"), (0.02, 1.7), (0.75, 1.7), fontsize=8, va="center", ha="center",
               arrowprops=dict(arrowstyle="->", lw=0.9), color="w")
    a.set(xlabel="x (m)", ylabel="y (m)", aspect="equal", title=L("(a) 模型の地形と計測の位置", "(a) model bed and measuring points"))
    fig.colorbar(m, ax=a, label=L("標高 (cm)", "elevation (cm)"), shrink=0.85)
    w = np.loadtxt(os.path.join(mi.DATA, "input_wave.txt"), skiprows=1)
    b.plot(w[:, 0], 100 * w[:, 1], color=C_SWE, lw=1.6)
    b.axhline(0, color=C_NOTE, lw=0.6)
    b.set(xlabel=L("時刻 (s)", "time (s)"), ylabel=L("水位 (cm)", "water level (cm)"), xlim=(0, 22.5),
          title=L("(b) 沖の端(水深 13.5 cm)の水位", "(b) level at the offshore end (13.5 cm deep)"))
    style(b)
    save(fig, "setup.webp")


def fig_gauges(cases, name="gauges.svg", t0=0.0, t1=cp.T_END, lim=(-2, 5.4)):
    g = cp.gauges()
    fig, ax = plt.subplots(3, 1, figsize=(7.6, 6.4), sharex=True, constrained_layout=True)
    for k, (a, (n, gx, gy)) in enumerate(zip(ax, mi.GAUGES), 1):
        a.axvspan(0, 10, color="#f1f1f1", lw=0)
        a.plot(g[:, 0], g[:, k], color=C_OBS, lw=1.5, label=L("計測", "measured"))
        for c, col, lab in cases:
            t, e = cp.Result(c).probe(k)
            a.plot(t, e, color=col, lw=1.3, label=L(*lab))
        a.set(ylabel=L("水位 (cm)", "level (cm)"), xlim=(t0, t1), ylim=lim)
        a.set_title(L("波高計 %d(y = %.3f m)", "gauge %d (y = %.3f m)") % (n, gy), loc="left", fontsize=9)
        style(a)
    if t0 < 10:
        ax[0].text(5, 4.6, L("水槽に残った揺れ\n(計算には入らない)", "residual motion in the tank\n(not in the computation)"), ha="center", va="center", color=C_NOTE, fontsize=7.5)
    fig.legend(*ax[0].get_legend_handles_labels(), loc="outside upper center", ncol=3, frameon=False, fontsize=8.5)
    ax[-1].set_xlabel(L("時刻 (s)", "time (s)"))
    save(fig, name)


def fig_maps(case, times):
    r = cp.Result(case)
    z = r.z * 100
    ex = (r.x[0] - .007, r.x[-1] + .007, r.y[-1] - .007, r.y[0] + .007)
    fig, ax = plt.subplots(2, 3, figsize=(9.2, 7.6), constrained_layout=True)
    shade = LightSource(315, 45).hillshade(r.z, vert_exag=1.5, dx=mi.D0, dy=mi.D0)
    for a, t in zip(ax.flat, list(times) + [None]):
        a.imshow(shade, extent=ex, cmap="gray", vmin=-0.4, vmax=1.15)
        a.contour(r.x, r.y, z, [0], colors="k", linewidths=0.8)
        if t is not None:
            h = r.bil("H%04d" % round(t / 0.5))
            e = np.where(h >= cp.WET, z + 100 * h, np.nan)
            im = a.imshow(e, extent=ex, cmap="RdBu_r", vmin=-6, vmax=6, alpha=0.9)
            a.set_title("t = %.1f s" % t)
        else:
            lev = r.levels()
            a.imshow(np.where(np.isnan(lev), np.nan, 1), extent=ex, cmap=ListedColormap([C_SWE]), alpha=0.45)
            a.contour(r.x, r.y, z, [2, 4, 6, 8, 10, 12], colors=C_NOTE, linewidths=0.5)
            u, at = r.runup()
            a.plot(*at, "o", ms=5, mfc="#c0392b", mec="w")
            a.annotate(L("最大 %.1f cm", "highest %.1f cm") % u["max"][0], at, (4.62, 1.35), ha="center", color="#c0392b",
                       bbox=dict(fc="w", ec="none", pad=1.5), arrowprops=dict(arrowstyle="-", color="#c0392b", lw=0.9))
            for v, q in zip(RUNLINES, ("top", "bottom")):
                a.plot([4.9, 5.47], [v, v], color="#c0392b", lw=0.8, ls="--")
                a.text(5.47, v + (0.012 if q == "bottom" else -0.012), "y = %g m " % v, color="#c0392b", ha="right", va=q, fontsize=7)
            a.set_title(L("最大の浸水の範囲(等高線 2 cm)", "largest wetted area (contours 2 cm)"))
        a.set(xlim=WIN[:2], ylim=WIN[2:], aspect="equal")
    for a in ax[1]:
        a.set_xlabel("x (m)")
    for a in ax[:, 0]:
        a.set_ylabel("y (m)")
    fig.colorbar(im, ax=ax, label=L("水位 (cm)", "water level (cm)"), shrink=0.6)
    save(fig, "maps.webp")


def fig_runup(cases):
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.2, 3.6), gridspec_kw={"width_ratios": [1.25, 1]}, constrained_layout=True)
    keys = list(cp.RUNUP)
    for i, k in enumerate(keys):
        v = cp.RUNUP[k]
        a.plot([i - 0.3] * 2, [min(v), max(v)], color="#b0b0b0", lw=9, solid_capstyle="butt")
        a.plot(i - 0.3 + np.linspace(-0.03, 0.03, 6), v, "o", ms=3.5, color=C_OBS, label=L("計測(6 回の試行)", "measured (six trials)") if i == 0 else None)
        for n, (c, col, lab) in enumerate(cases):
            u, _ = cp.runup(c)
            a.plot(i - 0.12 + 0.16 * n, u[k][0], "D", ms=6, color=col, label=L(*lab) if i == 0 else None)
            a.plot([i - 0.12 + 0.16 * n] * 2, u[k], color=col, lw=1.2)
    a.set(xticks=range(3), xticklabels=[L("最大(谷の奥)", "highest (valley)"), "y = 2.2062 m", "y = 2.32 m"], ylabel=L("遡上高 (cm)", "run-up (cm)"), ylim=(4, 12))
    a.set_title(L("(a) 遡上高", "(a) run-up"), loc="left")
    a.legend(frameon=False, fontsize=7.5, loc="upper right")
    style(a)
    m = np.mean(cp.RUNUP["max"])
    b.axvspan(0.9 * m, 1.1 * m, color="#e4e4e4", lw=0)
    b.axvline(m, color=C_OBS, lw=1.2)
    rows = [(n, v, "#8a8a8a") for n, v in OTHERS] + [("ENCflow " + L(*lab), cp.runup(c)[0]["max"][0], col) for c, col, lab in cases]
    rows.sort(key=lambda r: np.mean(r[1]))
    for i, (n, v, col) in enumerate(rows):
        if isinstance(v, tuple):
            b.plot(v, [i, i], color=col, lw=3)
            b.text(v[1] + 0.18, i, "%.0f–%.0f" % v, va="center", fontsize=7.5)
        else:
            b.plot(v, i, "D", ms=6, color=col)
            b.text(v + 0.18, i, "%.1f" % v, va="center", fontsize=7.5)
    b.set(yticks=range(len(rows)), yticklabels=[r[0] for r in rows], xlim=(6, 12), xlabel=L("最大遡上高 (cm)", "highest run-up (cm)"))
    b.set_title(L("(b) ほかのモデル(灰色 = 計測の平均 ±10 %)", "(b) other models (grey = measured mean ±10 %)"), loc="left")
    style(b)
    save(fig, "runup.svg")


def fig_sens():
    cs = [c for c in SENS if cp.done(c)]
    g = cp.gauges()
    obs = [cp.peak(g[:, 0], g[:, k])[0] for k in (1, 2, 3)]
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.2, 0.27 * len(cs) + 1.2), sharey=True, constrained_layout=True)
    m = np.mean(cp.RUNUP["max"])
    a.axvspan(min(cp.RUNUP["max"]), max(cp.RUNUP["max"]), color="#e4e4e4", lw=0)
    a.axvline(m, color=C_OBS, lw=1.2)
    b.axvline(1, color=C_OBS, lw=1.2)
    for i, c in enumerate(cs):
        r = cp.Result(c)
        v = cp.runup(c)[0]["max"][0]
        a.plot(v, i, "D", ms=5.5, color=C_SWE)
        a.text(v + 0.13, i, "%.1f" % v, va="center", fontsize=7.5, bbox=dict(fc="w", ec="none", alpha=0.75, pad=0.6))
        for k, (mk, col) in enumerate((("o", C_SWE), ("s", C_NH), ("^", C_BR))):
            b.plot(cp.peak(*r.probe(k + 1))[0] / obs[k], i, mk, ms=5, color=col, label=L("波高計 %d", "gauge %d") % mi.GAUGES[k][0] if i == 0 else None)
    a.set(yticks=range(len(cs)), yticklabels=[L(*SENS[c]) for c in cs], xlim=(5, 11), xlabel=L("最大遡上高 (cm)", "highest run-up (cm)"),
          title=L("(a) 灰色 = 6 回の試行の範囲", "(a) grey = range of six trials"))
    a.invert_yaxis()
    b.set(xlabel=L("最高水位 計算 ÷ 計測", "highest level, computed / measured"), title=L("(b) 波高計", "(b) gauges"))
    b.legend(frameon=False, fontsize=7.5, loc="best")
    style(a)
    style(b)
    save(fig, "sens.svg")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["en"]):
        sys.exit("usage: python3 plot_results.py [en]\ndraws the figures in figs/ (en: in English, in en/figs/) and prints the comparison")
    fig_setup()
    if cp.done("base"):
        main_cases = [m for m in MAIN if cp.done(m[0])]
        fig_gauges([m for m in main_cases if m[0] in ("base", "nhbr")])
        if all(cp.done(c[0]) for c in TRAIN):
            fig_gauges(TRAIN, "train.svg", 16.0, 21.0, (0.5, 5.4))
        fig_maps("base", (14.5, 15.5, 16.0, 16.5, 17.5))
        fig_runup(main_cases)
        fig_sens()
    if not EN:
        cp.table([c for c in mi.CASES if cp.done(c)])
