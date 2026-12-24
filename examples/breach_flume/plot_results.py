#!/usr/bin/env python3
"""breach_flume: 計算と計測の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg       水路・堤防・氾濫原の配置(平面)、堤防の 2 つの表し方(断面)、測った破堤口の幅
  discharge.svg   破堤口から出る流量と水路の水位の時間変化(試験 38・53。計測、測った地形・解像堤防・仮想壁面の計算)
  tests.svg       6 つの試験の、破堤口から出た水の量と 200〜600 秒の流量の、計測に対する比
  bed.webp        底も砂の試験 53 の 10 分後の地盤高(計測、解像堤防・仮想壁面の計算)
  erosion.svg     堤防も流れに削らせた計算の、破堤口の幅と流量(試験 38・53)

指標の定義(数表と README):
  時刻         越水が始まる時刻(実験の t = 0)から。計算は SPIN 秒の助走の後
  流量         計算は y = −0.4 m の測線を通る流量、計測は水路の水の収支から求めた破堤口の流量。どちらも 5 秒の平均
  水の量の比   0〜600 秒(と、その中の区間)に出た水の量の、計算 / 計測
  水位の差     水位計 G1〜G3 の平均の、計算 − 計測
  破堤口の幅   堤防の、流れに直角な断面の最高点が 0.15 m(高さの半分)より低い列の数 × 格子間隔
  破堤口の底   測った破堤口の端の間の、堤防の敷(y = 0〜1.3 m)の地盤高の平均と最低。0.2 m のセルでそろえる
終わった計算の結果ディレクトリだけを扱う(H9999.bil がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import csv
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_init as mi  # noqa: E402

BINS = np.arange(0.0, mi.T_RUN + 1, 5.0)


def done(case):
    return os.path.isfile(os.path.join(HERE, "result_" + case, "H9999.bil"))


def rows(path):
    with open(path) as f:
        return np.array([[float(v) for v in r] for r in csv.reader(l for l in f if not l.startswith("#")) if len(r) > 2])


def binned(t, v):
    """5 秒の区間ごとの平均"""
    k = np.digitize(t, BINS) - 1
    return np.array([np.mean(v[k == n]) if np.any(k == n) else np.nan for n in range(len(BINS) - 1)])


_model = {}


def model(case):
    """計算の (破堤口の流量 m3/s, 水位計 3 点の平均の水位 m)。5 秒の平均"""
    if case not in _model:
        d = os.path.join(HERE, "result_" + case)
        q = rows(os.path.join(d, "fluxes", "flux0001.csv"))
        w = [rows(os.path.join(d, "probes", "probe%04d.csv" % k)) for k in (1, 2, 3)]
        _model[case] = (binned(q[:, 1] * 60 - mi.SPIN, q[:, 2]),
                        binned(w[0][:, 1] * 60 - mi.SPIN, np.mean([p[:, 2] + p[:, 3] for p in w], axis=0)))
    return _model[case]


def measured(test):
    m = mi.flow(test)
    return m[:, 1], m[:, 3:].mean(axis=1)


SPANS = ((0, 600), (60, 100), (100, 200), (200, 600))


def ratios(case):
    test = int(case.split("_")[1])
    (q, w), (qm, wm), t = model(case), measured(test), 0.5 * (BINS[1:] + BINS[:-1])
    out = []
    for a, b in SPANS:
        k = (t > a) & (t < b)
        out.append(np.mean(q[k]) / np.mean(qm[k]))
    k = (t > 200) & (t < 600)
    return out + [100 * np.mean(w[k] - wm[k]), 1e3 * np.nanmax(q), 1e3 * np.max(qm)]


def outlet(case):
    """水路の出口で実際に抜いた水の量の、水位と流量の関係が求める量に対する比(取水のセルが乾くと 1 より小さくなる)"""
    p = rows(os.path.join(HERE, "result_" + case, "structures", "pump0001.csv"))
    return np.sum(p[1:, 2]) / np.sum(p[1:, 4])


def field(case, name, n):
    g = mi.Grid(0.1 if case.startswith("ero") else 0.2)
    return np.fromfile(os.path.join(HERE, "result_" + case, "%s%04d.bil" % (name, n)), "<f4").reshape(g.ny, g.nx), g


def width(test):
    """計測の破堤口の幅の時系列"""
    e = np.array(mi.edges(test))
    return e[:, 0], e[:, 2] - e[:, 1]


def eroded_columns(case, n):
    """n 番目の出力の、破堤口の列の中心の x(ero。堤防の断面の最高点が高さの半分より低い列)と格子間隔"""
    z, g = field(case, "Z", n)
    top = np.max(np.where(g.body, z, -9.0), axis=0)
    return g.x[g.dike[0] & (top < 0.5 * mi.HD)], g.dx


def eroded_width(case):
    """計算の破堤口の幅の時系列(ero)"""
    out = []
    for n in range(1, int(round((mi.SPIN + mi.T_RUN) / 60)) + 1):
        x, dx = eroded_columns(case, n)
        out.append((60 * n - mi.SPIN, dx * len(x)))
    return np.array(out).T


def opening_bed(case, test, t):
    """時刻 t の、測った破堤口の端の間の堤防の敷の地盤高 (平均, 最低) (cm)。0.2 m のセルでそろえる"""
    _, x1, x2 = [e for e in mi.edges(test) if e[0] <= t][-1]
    g = mi.Grid(0.2)
    cols = np.where(g.dike[0])[0]
    if case == "measured":
        z = mi.terrain(test)
        z = z[max(k for k in z if k <= t)]
    else:
        z, f = field(case, "Z", int(round((mi.SPIN + t) / 60)))
        m = f.nx // g.nx
        z = z.reshape(g.ny, m, g.nx, m).mean(axis=(1, 3))[:, cols]
    r = z[np.ix_(np.abs(g.y - mi.Y_TOE / 2) < mi.Y_TOE / 2, (g.x[cols] > x1) & (g.x[cols] < x2))]
    return 100 * np.nanmean(r), 100 * np.nanmin(r)


def tables():
    t = 0.5 * (BINS[1:] + BINS[:-1])
    print("measured (200-600 s): inflow to the channel, breach discharge (share of the inflow), channel water level, breach width at %d s"
          % mi.T_RUN)
    for test, c in mi.tests().items():
        q, w = measured(test)
        k, qin = t > 200, 1e3 * (float(c["Qi_m3s"]) - float(c["Qd_m3s"]))
        print("  test %d %6.1f L/s %6.1f L/s (%.2f) %6.1f cm %6.2f m" % (test, qin, 1e3 * np.mean(q[k]), 1e3 * np.mean(q[k]) / qin,
                                                                        100 * np.mean(w[k]), np.interp(mi.T_RUN, *width(test))))
    print("breach discharge, computed / measured (0-600 s: volume), and difference of the channel water level (200-600 s)")
    print("  %-12s %6s %8s %9s %9s %10s %12s" % ("case", "0-600", "60-100", "100-200", "200-600", "level (cm)", "peak (L/s)"))
    for c in mi.CASES:
        if done(c):
            r = ratios(c)
            print("  %-12s %6.3f %8.2f %9.2f %9.2f %+10.1f %6.1f (%5.1f)" % (c, *r))
            if abs(outlet(c) - 1) > 0.02:
                print("  WARNING: %s: the outlet withdrew %.2f times the rating (check the intake cells of the pump)" % (c, outlet(c)))
    print("six tests: terr / wall / wall with f_br_flow = 0")
    print("  %-8s %22s %22s %22s" % ("test", "volume 0-600 s", "200-600 s", "level (cm)"))
    for test in mi.tests():
        r = [ratios(c) if done(c) else [np.nan] * 5 for c in ("terr_%d" % test, "wall_%d" % test, "wall_%d_f0" % test)]
        print("  %-8d %22s %22s %22s" % (test, *(" / ".join(f % v[k] for v in r) for k, f in ((0, "%.2f"), (3, "%.2f"), (4, "%+.1f")))))
    tmax = int(mi.T_RUN)
    if any(done(r + "_53") for r in ("terr", "wall", "ero")):
        print("bed level in the breach of test 53 (cm; base of the levee between the measured edges): mean / lowest")
        print("  %-12s %16s %16s" % ("case", "240 s", "%d s" % tmax))
        for c in ("measured", "terr_53", "wall_53", "ero_53"):
            if c == "measured" or done(c):
                print("  %-12s " % c + " ".join("%8.1f / %5.1f" % opening_bed(c, 53, t) for t in (240, tmax)))
    for test in (38, 53):
        if done("ero_%d" % test):
            t, w = eroded_width("ero_%d" % test)
            print("breach width of test %d (m), computed (ero) / measured: " % test
                  + ", ".join("%.1f / %.1f at %d s" % (w[t == s][0], np.interp(s, *width(test)), s) for s in (120, 300, tmax)))
            x, dx = eroded_columns("ero_%d" % test, int(round((mi.SPIN + mi.T_RUN) / 60)))
            _, x1, x2 = [e for e in mi.edges(test) if e[0] <= tmax][-1]
            print("  edges at %d s (x, m), computed %.1f-%.1f, measured %.1f-%.1f" % (tmax, x[0] - dx / 2, x[-1] + dx / 2, x1, x2))


# ---------------------------------------------------------------- 図
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import BoundaryNorm, ListedColormap  # noqa: E402


def find_figsave():
    """test/Scripts/figsave.py を親のディレクトリからたどって読み込む。見つからなければ(スクリプトをリポジトリの外に
    写したとき)None"""
    d = HERE
    while True:
        cand = os.path.join(d, "test", "Scripts")
        if os.path.isfile(os.path.join(cand, "figsave.py")):
            sys.path.insert(0, cand)
            import figsave
            return figsave
        up = os.path.dirname(d)
        if up == d:
            return None
        d = up


FIGSAVE = find_figsave()
EN = len(sys.argv) > 1 and sys.argv[1] == "en"
FIGS = os.path.join(HERE, "en", "figs") if EN else os.path.join(HERE, "figs")
plt.rcParams.update({"font.family": ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"], "axes.unicode_minus": False,
                     "font.size": 9, "axes.titlesize": 10, "axes.titlelocation": "left", "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 8.5, "axes.edgecolor": "#666666"})
C_MEAS, C_GRID, C_TEXT2 = "#191919", "#e4e3df", "#666666"
COLOR = {"wall": "#257de0", "terr": "#f47230", "dem": "#00b894", "ero": "#f2a600", "f0": "#ee7fac"}
C_WATER, C_BASIN, C_SAND, C_LAND, C_FIXED, C_WALL = "#cfe3fa", "#e6effa", "#dcc79a", "#eee8dc", "#c9c6bf", "#4d4a45"


def L(ja, en):
    return en if EN else ja


NAME = {"wall": L("仮想壁面(測った幅)", "virtual wall (measured width)"),
        "terr": L("解像堤防(測った幅)", "levee as terrain (measured width)"),
        "dem": L("解像堤防(測った地形)", "measured terrain"),
        "ero": L("解像堤防(堤防も削らせる)", "levee eroded by the computed flow"),
        "f0": L("仮想壁面、f_br_flow = 0", "virtual wall, f_br_flow = 0")}
PANEL = {"wall": NAME["wall"] if not EN else "virtual wall", "terr": NAME["terr"] if not EN else "levee as terrain",
         "ero": NAME["ero"] if not EN else "levee eroded by the flow"}      # bed.webp の見出し(英語は短くする)
BOTTOM = {38: L("動かない底", "fixed bottom"), 53: L("底も砂", "sand bottom")}


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=120, bbox_inches="tight")
    else:                        # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=120, bbox_inches="tight")
    plt.close(fig)
    print("written: %s" % os.path.relpath(path, HERE))


def grid(ax):
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)


def text(ax, x, y, s, **kw):
    kw.setdefault("fontsize", 8.5)
    kw.setdefault("bbox", dict(fc="white", ec="none", pad=0.8, alpha=0.85))
    return ax.text(x, y, s, **kw)


def arrow(ax, p0, p1, color="#1757ac"):
    ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="-|>", color=color, lw=1.6, shrinkA=0, shrinkB=0, mutation_scale=11))


def rect(ax, x0, x1, y0, y1, **kw):
    ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, **kw))


def setup():
    fig = plt.figure(figsize=(11.0, 7.0))
    gs = fig.add_gridspec(2, 2, height_ratios=(1.0, 1.05), hspace=0.36, wspace=0.2)
    a, b, c = fig.add_subplot(gs[0, :]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
    # (a) 平面
    rect(a, mi.X0, mi.X_CH, mi.Y_WALL, mi.Y1, fc=C_BASIN, ec="none")
    rect(a, mi.X_CH, mi.X1, mi.Y_WALL, mi.Y1, fc=C_WATER, ec="none")
    for x0, x1 in ((mi.X_CH, 0.0), (mi.LD, mi.X1)):
        rect(a, x0, x1, mi.Y_WALL, mi.Y_TOE, fc=C_FIXED, ec="none")
    rect(a, 0.0, mi.LD, mi.Y0, 0.0, fc=C_LAND, ec="none")
    rect(a, 0.0, mi.LD, 0.0, mi.Y_TOE, fc=C_SAND, ec="none")
    a.plot([0, mi.LD], [mi.Y_WALL] * 2, color=C_WALL, lw=2.6, solid_capstyle="butt")
    a.plot([0, mi.LD], [0.6] * 2, color="#a8925c", lw=0.8)
    _, x1, x2 = [v for v in mi.edges(53) if v[0] <= mi.T_RUN][-1]
    rect(a, x1, x2, 0.0, mi.Y_TOE, fc="none", ec="#ec4647", lw=1.4, ls=(0, (4, 2)))
    a.plot([0.5 * sum(mi.NOTCH[:2])], [0.65], marker="v", ms=7, color="#ec4647", ls="none")
    a.plot([0, mi.LD], [-0.4] * 2, color=C_TEXT2, lw=1.0, ls=(0, (2, 2)))
    for k, (gx, gy) in enumerate(mi.GAUGE):
        a.plot([gx], [gy], marker="o", ms=5, color="#191919", ls="none")
        a.text(gx + 0.15, gy + 0.08, "G%d" % (k + 1), fontsize=8.5)
    arrow(a, (-6.5, 1.6), (-5.3, 1.6))
    arrow(a, (11.4, 1.6), (12.6, 1.6))
    arrow(a, (3.6, 0.95), (3.9, -0.95))
    text(a, -4.6, 2.2, L("流入槽の分", "inflow basin"), ha="center")
    text(a, -1.5, 1.05, L("固定ののり面", "fixed slope"), ha="center")
    text(a, 5.6, 0.3, L("砂の堤防", "sand levee"), ha="center")
    text(a, 1.2, -0.8, L("氾濫原(縁で落ちる)", "floodplain (free fall at the edge)"), ha="center")
    text(a, 6.0, -0.72, L("流量をとる線", "line of the discharge"), ha="center")
    text(a, x2 + 0.1, 1.05, L("10 分後の破堤口", "breach after 10 min") , color="#b02c2d")
    text(a, 1.95, 1.05, L("切り欠き", "notch"), ha="right", color="#b02c2d")
    a.set_xlim(mi.X0, mi.X1)
    a.set_ylim(mi.Y0 - 0.02, mi.Y1)
    a.set_aspect("equal")
    a.set_xlabel(L("流れの向きの距離 x (m)", "distance along the channel x (m)"))
    a.set_ylabel("y (m)")
    a.set_title(L("(a) 平面(試験 53)。太い線は仮想壁面を立てる位置", "(a) Plan (test 53). Thick line: position of the virtual wall"))
    # (b) 断面
    rect(b, mi.Y0, mi.Y1, -mi.SAND, 0.0, fc=C_SAND, ec="none")
    b.fill([0.0, 0.6, 0.7, 1.3], [0.0, mi.HD, mi.HD, 0.0], fc="#eadfc4", ec="#a8925c", lw=1.0)
    b.fill([0.74, mi.Y1, mi.Y1, 1.3], [0.28, 0.28, 0.0, 0.0], fc=C_WATER, ec="none")
    b.plot([0.74, mi.Y1], [0.28] * 2, color="#257de0", lw=1.2)
    b.plot([mi.Y_WALL] * 2, [0.0, mi.HD], color=C_WALL, lw=3.2, solid_capstyle="butt")
    b.plot([mi.Y0, mi.Y1], [-mi.SAND] * 2, color=C_WALL, lw=1.6)
    b.plot([mi.Y0] * 2, [-mi.SAND, 0.0], color=C_WALL, lw=1.6)
    b.annotate(L("解像堤防: 地盤高", "levee as terrain"), xy=(0.35, 0.16), xytext=(-0.95, 0.24), fontsize=8.5,
               arrowprops=dict(arrowstyle="-", color=C_TEXT2, lw=0.8))
    b.annotate(L("仮想壁面: セルの境の壁", "virtual wall"), xy=(0.7, 0.29), xytext=(0.9, 0.345), fontsize=8.5,
               arrowprops=dict(arrowstyle="-", color=C_TEXT2, lw=0.8))
    text(b, 1.9, 0.14, L("水路", "channel"), ha="center", bbox=None)
    text(b, -0.6, 0.03, L("氾濫原", "floodplain"), ha="center", bbox=None)
    text(b, 0.9, -0.05, L("砂 0.1 m(試験 52〜54。36〜39 は動かない底)", "0.1 m of sand (tests 52-54; fixed in 36-39)"), ha="center", va="center", bbox=None)
    b.set_xlim(mi.Y0 - 0.05, mi.Y1)
    b.set_ylim(-0.115, 0.38)
    b.set_aspect(5.0)
    b.set_xlabel("y (m)")
    b.set_ylabel(L("高さ (m)", "height (m)"))
    b.set_title(L("(b) 堤防の 2 つの表し方(縦を 5 倍に拡大)", "(b) Two ways to represent the levee (vertical scale x5)"))
    # (c) 測った幅
    for test, col, ls in ((36, "#00b894", (0, (4, 2))), (38, "#257de0", (0, (4, 2))), (39, "#6a4ce2", (0, (4, 2))),
                          (52, "#00b894", "-"), (53, "#257de0", "-"), (54, "#6a4ce2", "-")):
        t, w = width(test)
        q = 1e3 * float(mi.tests()[test]["Qi_m3s"])
        c.plot(t, w, color=col, ls=ls, lw=1.6, label=L("試験 %d(%.0f L/s%s)", "test %d (%.0f L/s%s)")
               % (test, q, L("、底も砂", ", sand bottom") if test > 50 else ""))
    c.set_xlim(0, mi.T_RUN)
    c.set_ylim(0, 3.0)
    c.set_xlabel(L("越水が始まってからの時刻 (s)", "time from the start of the overtopping (s)"))
    c.set_ylabel(L("破堤口の幅 (m)", "breach width (m)"))
    c.set_title(L("(c) 測った破堤口の幅(計算に与える)", "(c) Measured breach width (given to the computations)"))
    c.legend(loc="upper left", ncol=2, columnspacing=1.4)
    grid(c)
    savefig(fig, "setup.svg")


def discharge():
    t = 0.5 * (BINS[1:] + BINS[:-1])
    fig, ax = plt.subplots(2, 2, figsize=(11.0, 7.0), sharex=True)
    fig.subplots_adjust(hspace=0.24, wspace=0.2)
    top = 0.0
    for i, test in enumerate((38, 53)):
        qm, wm = measured(test)
        a, b = ax[i]
        for rep in ("dem", "terr", "wall"):
            case = "%s_%d" % (rep, test)
            if done(case):
                q, w = model(case)
                a.plot(t, 1e3 * q, color=COLOR[rep], lw=1.5, label=NAME[rep])
                b.plot(t, 1e2 * w, color=COLOR[rep], lw=1.5, label=NAME[rep])
                top = max(top, 1e3 * np.nanmax(q))
        a.plot(t, 1e3 * qm, color=C_MEAS, lw=2.0, label=L("計測", "measured"))
        b.plot(t, 1e2 * wm, color=C_MEAS, lw=2.0, label=L("計測", "measured"))
        c = mi.tests()[test]
        a.axhline(1e3 * (float(c["Qi_m3s"]) - float(c["Qd_m3s"])), color=C_TEXT2, lw=0.9, ls=(0, (4, 2)))
        a.text(mi.T_RUN, 1e3 * (float(c["Qi_m3s"]) - float(c["Qd_m3s"])) + 2, L("水路に入る流量", "inflow to the channel"), ha="right", fontsize=8,
               color=C_TEXT2)
        a.set_ylabel(L("破堤口から出る流量 (L/s)", "breach discharge (L/s)"))
        b.set_ylabel(L("水路の水位 (cm)", "water level of the channel (cm)"))
        a.set_title(L("(%s) 試験 %d(%s)の流量", "(%s) Discharge of test %d (%s)") % ("ac"[i], test, BOTTOM[test]))
        b.set_title(L("(%s) 試験 %d の水路の水位", "(%s) Water level of the channel, test %d") % ("bd"[i], test))
        for v in (a, b):
            grid(v)
        b.set_ylim(0, 32)
    for i in (0, 1):
        ax[i][0].set_ylim(0, 5 * np.ceil((top + 3) / 5))
        ax[i][0].set_xlim(0, mi.T_RUN)
        ax[1][i].set_xlabel(L("越水が始まってからの時刻 (s)", "time from the start of the overtopping (s)"))
    ax[0][0].legend(loc="lower right")
    savefig(fig, "discharge.svg")


def all_tests():
    order = (36, 38, 39, 52, 53, 54)
    fig, ax = plt.subplots(1, 2, figsize=(11.0, 3.9), sharey=True)
    fig.subplots_adjust(wspace=0.08)
    lo, hi = 0.9, 1.3
    for a, n, title in ((ax[0], 0, L("(a) 0〜600 秒に出た水の量", "(a) Volume released in 0-600 s")),
                        (ax[1], 3, L("(b) 200〜600 秒の流量", "(b) Discharge over 200-600 s"))):
        a.axhline(1.0, color=C_MEAS, lw=1.0)
        for rep, dx, mk in (("dem", -0.24, "D"), ("terr", -0.08, "s"), ("wall", 0.08, "o"), ("f0", 0.24, "^")):
            pts = [(k + dx, ratios(c)[n]) for k, test in enumerate(order)
                   for c in ["wall_%d_f0" % test if rep == "f0" else "%s_%d" % (rep, test)] if c in mi.CASES and done(c)]
            if pts:
                a.plot(*zip(*pts), ls="none", marker=mk, ms=7, color=COLOR[rep], mec="white", mew=0.7, label=NAME[rep])
                lo, hi = min([lo] + [v - 0.02 for _, v in pts]), max([hi] + [v + 0.05 for _, v in pts])
        a.set_xticks(range(len(order)))
        a.set_xticklabels(["%d\n%.0f L/s" % (v, 1e3 * float(mi.tests()[v]["Qi_m3s"])) for v in order])
        a.axvline(2.5, color=C_TEXT2, lw=0.8, ls=(0, (2, 2)))
        for x, s in ((1.0, L("動かない底", "fixed bottom")), (4.0, L("底も砂", "sand bottom"))):
            a.text(x, 0.965, s, ha="center", color=C_TEXT2, fontsize=8.5, transform=a.get_xaxis_transform())
        a.set_xlim(-0.5, 5.5)
        a.set_title(title)
        grid(a)
    ax[0].set_ylim(lo, hi)
    ax[0].set_ylabel(L("計算 / 計測", "computed / measured"))
    fig.legend(*ax[0].get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=4)
    savefig(fig, "tests.svg")


def bed():
    test, n = 53, int(round((mi.SPIN + mi.T_RUN) / 60))
    z = mi.terrain(test)
    tm = max(t for t in z if t <= mi.T_RUN)
    lev = [-10, -8, -6, -4, -2, -0.5, 0.5, 2, 5, 10, 20, 30]
    cols = ["#08306b", "#2166ac", "#4393c3", "#92c5de", "#d1e5f0", "#f7f5ef", "#f3e6c4", "#e3cd94", "#c9ab66", "#a5854a", "#7c5f33"]
    cm, norm = ListedColormap(cols), BoundaryNorm(lev, len(cols))
    cm.set_bad("#ffffff")
    reps = [r for r in ("terr", "wall", "ero") if done("%s_%d" % (r, test))]
    fig, ax = plt.subplots(1, 1 + len(reps), figsize=(3.1 * (1 + len(reps)), 3.3), sharey=True)
    fig.subplots_adjust(wspace=0.08, right=0.92)
    x = np.arange(0.0, mi.LD + 0.1, 0.2)
    im = ax[0].pcolormesh(x, np.arange(mi.Y1, mi.Y0 - 0.1, -0.2), 100 * np.ma.masked_invalid(z[tm]), cmap=cm, norm=norm)
    ax[0].set_title(L("(a) 計測(%d 秒)", "(a) Measured (%d s)") % tm)
    for k, r in enumerate(reps):
        case = "%s_%d" % (r, test)
        v, g = field(case, "Z", n)
        ax[k + 1].pcolormesh(np.append(g.x - g.dx / 2, g.x[-1] + g.dx / 2), np.append(g.y + g.dx / 2, g.y[-1] - g.dx / 2),
                             100 * np.ma.masked_where(~g.mask, v), cmap=cm, norm=norm)
        ax[k + 1].set_title("(%s) %s" % ("bcd"[k], PANEL[r]))
        if r == "wall":
            _, f = mi.crest(test, g)
            last = f[[q for q, t in enumerate(mi.crest(test, g)[0]) if t <= mi.T_RUN][-1]]
            for i in np.where(g.dike[0])[0]:
                if last[i] > 0.5:
                    ax[k + 1].plot([g.x[i] - g.dx / 2, g.x[i] + g.dx / 2], [mi.Y_WALL] * 2, color=C_WALL, lw=2.6, solid_capstyle="butt")
    for a in ax:
        a.set_xlim(1.0, 7.0)
        a.set_ylim(mi.Y0, mi.Y1)
        a.set_aspect("equal")
        a.set_xlabel("x (m)")
    ax[0].set_ylabel("y (m)")
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.015, ticks=lev)
    cb.ax.set_yticklabels(["%g" % v for v in lev])
    cb.set_label(L("地盤高 (cm)", "bed level (cm)"))
    savefig(fig, "bed.webp")


def erosion():
    t = 0.5 * (BINS[1:] + BINS[:-1])
    fig, ax = plt.subplots(1, 2, figsize=(11.0, 3.9))
    fig.subplots_adjust(wspace=0.2)
    for test, col in ((38, "#f47230"), (53, "#257de0")):
        case = "ero_%d" % test
        if not done(case):
            continue
        lab = L("試験 %d(%s)", "test %d (%s)") % (test, BOTTOM[test])
        ax[0].plot(*width(test), color=col, lw=2.0, label=lab + L(" 計測", ", measured"))
        ax[0].plot(*eroded_width(case), color=col, lw=1.4, ls=(0, (4, 2)), marker="o", ms=4, label=lab + L(" 計算", ", computed"))
        ax[1].plot(t, 1e3 * measured(test)[0], color=col, lw=2.0)
        ax[1].plot(t, 1e3 * model(case)[0], color=col, lw=1.4, ls=(0, (4, 2)))
    for a in ax:
        a.set_xlim(0, mi.T_RUN)
        a.set_ylim(0, None)
        a.set_xlabel(L("越水が始まってからの時刻 (s)", "time from the start of the overtopping (s)"))
        grid(a)
    ax[0].set_ylabel(L("破堤口の幅 (m)", "breach width (m)"))
    ax[1].set_ylabel(L("破堤口から出る流量 (L/s)", "breach discharge (L/s)"))
    ax[0].set_title(L("(a) 破堤口の幅", "(a) Breach width"))
    ax[1].set_title(L("(b) 流量(線の種類は (a) と同じ)", "(b) Discharge (line styles as in (a))"))
    ax[0].legend(loc="lower right")
    savefig(fig, "erosion.svg")


if __name__ == "__main__":
    tables()
    setup()
    if done("wall_53"):
        discharge()
        all_tests()
        bed()
    if done("ero_53") or done("ero_38"):
        erosion()
