#!/usr/bin/env python3
"""rip_current_lab の図と数表(事前に make run で全ケースを計算しておく)。計測値は data_haller2002/(extract_figs.py)。

  figs/setup.webp       水槽の平面と岸沖の断面、計算した範囲と計測の位置(入力だけ。計算結果を使わない)
  figs/flow.webp        試験 C の時間平均の流れと波高(双方向の結合と片方向の結合)
  figs/rip_speed.svg    離岸流の速さ U_r(5 試験。計測、双方向の結合、片方向の結合)と、その時間変化、反射の辺(側壁と
                        中央のバーの中心線)が返す波のエネルギーの割合(台帳 wavefield.csv の reflected_W / in_W)の時間変化
  figs/wave_height.svg  波高の岸沖分布(中央のバーの上 y' = 0.01 と溝の中心 y' = 0.5。論文の図 13〜17)
  figs/mwl.svg          平均水位の岸沖分布(同じ)
  figs/flux.svg         岸沖の流量 Uh: 試験 B の x' = 0.08 の沿岸分布(論文の図 10)と、中央のバーの上の岸沖分布(図 9)
  figs/longshore.svg    沿岸方向の流速 V の岸沖分布(論文の図 18)
  figs/sensitivity.svg  試験 C・片方向の結合の感度(砕波指標 γ、砕波の水平混合、粗度、格子間隔、水槽の全幅): 波高と U_r
数表(標準出力): 試験ごとの U_r と、ケース・量ごとの計測との差(平均の差と二乗平均の平方根)、水槽の全幅のケースと
半分のケースの差(全幅の北半分と比べる。南の溝の U_r は流速計を中央のバーの中心線で折り返した 9 点)。
引数 en で英語ラベル版を en/figs/ に描く(データと描画処理は共通)。計算結果がなければ setup.webp だけを描く。

時間平均: 片方向の結合は 200〜400 s(定常)、双方向の結合は 300〜1800 s(離岸流が揺らぐ。論文の測定は 1500 s の平均)。
計算と比べる量: U_r は論文の図 3 の溝の流速計 9 点(x = 11.5・11.7・12.0 m、y = 13.0・13.6・14.2 m)の Euler 平均流速
(u − Wsx)の平均。流速計は底から 3 cm の点を測り、論文の U_r はその時間と y の平均。Uh は Lagrangian 平均流速
(計算の u。水の質量輸送)と水深の積の時間平均(論文は連続式から求めた全流量)。V は Euler 平均の沿岸方向の流速。
"""
import csv
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_init as M

EN = "en" in sys.argv[1:]


def T(ja, en):
    return en if EN else ja


FIGDIR = "en/figs" if EN else "figs"
matplotlib.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False
os.makedirs(FIGDIR, exist_ok=True)


def _find_figsave():
    """test/Scripts/figsave.py を親のディレクトリからたどって import する(見つからなければ None)。"""
    d = os.path.dirname(os.path.abspath(__file__))
    while True:
        p = os.path.join(d, "test", "Scripts")
        if os.path.isfile(os.path.join(p, "figsave.py")):
            sys.path.insert(0, p)
            import figsave
            return figsave
        if os.path.dirname(d) == d:
            return None
        d = os.path.dirname(d)


FIGSAVE = _find_figsave()


def save(fig, name):
    path = os.path.join(FIGDIR, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=110, bbox_inches="tight")
    else:
        path = os.path.splitext(path)[0] + ".png"
        fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)
    print("wrote", path)


C2W, C1W, CMEAS = "#257de0", "#f47230", "#191919"   # 双方向の結合・片方向の結合・計測
TESTS = ["B", "C", "D", "E", "G"]
AVG_1W = (10, 20)            # 出力番号(dt_file = 20 s): 200〜400 s
AVG_2W = (15, 90)            # 300〜1800 s
WET = 0.002                  # 濡れているとみなす水深 (m)
ADV_X, ADV_Y = (11.5, 11.7, 12.0), (13.0, 13.6, 14.2)
XC, YC = np.array(M.dims()[2]), np.array(M.dims()[3])     # 10 cm 格子のセルの中心


def xswl(test):
    return M.TESTS[test][3] / 100.0


def x_of(test, xp):
    return 12.0 + xp * (xswl(test) - 12.0)


def y_of(yp):
    return 9.1 + abs(yp) * 9.1           # 計算した半分に折り返す(中央のバーの中心線 y' = 0 について対称)


# ---- 計測値
def measured():
    rows = []
    with open(os.path.join("data_haller2002", "measured.csv")) as f:
        for r in csv.DictReader(line for line in f if not line.startswith("#")):
            r["coord"] = float(r["coord"]); r["value"] = float(r["value"])
            rows.append(r)
    return rows


def meas(rows, fig, test, q, tr=None):
    out = [(r["coord"], r["value"]) for r in rows if r["figure"] == fig and r["test"] == test and r["quantity"] == q
           and (tr is None or r["transect"] == tr)]
    return np.array(sorted(out)).reshape(-1, 2)


# ---- 計算結果
class Run:
    def __init__(self, case):
        self.case = case
        self.test = M.CASES[case][0]
        self.two_way = M.CASES[case][1] == 1
        self.dir = "result_" + case
        self.nx, self.ny = M.dims(M.CASES[case][3], M.ylo(case))[:2]
        self.full = M.ylo(case) != M.Y0            # 水槽の全幅(北半分の行が半分のケースの行と同じ位置)
        a, b = AVG_2W if self.two_way else AVG_1W
        self.steps = ["%04d" % k for k in range(a, b + 1)]
        self.ok = all(os.path.exists(os.path.join(self.dir, "u%s.bil" % s)) for s in self.steps)
        self.e0 = M.test_values(self.test)[0]
        self._mean = None

    def read(self, name, step):
        p = os.path.join(self.dir, "%s%s.bil" % (name, step))
        return np.fromfile(p, dtype="<f4").reshape(self.ny, self.nx).astype(float)

    def snapshot(self, step):
        f = {k: self.read(k, step) for k in ("E", "H", "u", "v", "Wh", "Wsx", "Wsy")}
        f["uE"] = f["u"] - f["Wsx"]
        f["vE"] = f["v"] - f["Wsy"]
        f["uH"] = f["u"] * f["H"]
        return f

    def mean(self):
        if self._mean is None:
            acc = None
            for s in self.steps:
                f = self.snapshot(s)
                acc = f if acc is None else {k: acc[k] + f[k] for k in acc}
            self._mean = {k: v / len(self.steps) for k, v in acc.items()}
            self._mean["wet"] = self._mean["H"] > WET
        return self._mean

    def ur(self, f):
        """論文の図 3 の溝の流速計 9 点の Euler 平均流速の沖向きの成分の平均 (cm/s)。"""
        return np.mean([-sample(f["uE"], x, y) for x in ADV_X for y in ADV_Y]) * 100.0

    def ur_mirror(self, f):
        """全幅のケースの南の溝の U_r (cm/s)(流速計 9 点を中央のバーの中心線 y = 9.1 m で折り返した位置)。"""
        return np.mean([-sample(f["uE"], x, 2.0 * M.Y0 - y) for x in ADV_X for y in ADV_Y]) * 100.0

    def ledger_series(self, col):
        """台帳 wavefield.csv の列 col の、入るエネルギー in_W に対する割合 (%) の時間変化。"""
        t, fr = [], []
        with open(os.path.join(self.dir, "wavefield.csv")) as fp:
            for row in csv.DictReader(fp):
                t.append(float(row["t_s"])); fr.append(100.0 * float(row[col]) / float(row["in_W"]))
        return np.array(t), np.array(fr)

    def ledger_mean(self, col):
        """平均する時間(双方向 300〜1800 s、片方向 200〜400 s)の、col / in_W の平均 (%)。"""
        t, fr = self.ledger_series(col)
        a, b = AVG_2W if self.two_way else AVG_1W
        sel = (t >= 20.0 * a) & (t <= 20.0 * b)
        return fr[sel].mean()

    def ur_series(self):
        t, u = [], []
        k = 1
        while os.path.exists(os.path.join(self.dir, "u%04d.bil" % k)):
            f = {"u": self.read("u", "%04d" % k), "Wsx": self.read("Wsx", "%04d" % k)}
            f["uE"] = f["u"] - f["Wsx"]
            t.append(20.0 * k); u.append(self.ur(f))
            k += 1
        return np.array(t), np.array(u)


def sample(f, x, y):
    """セルの中心の場 f を水槽の座標 (x, y) で双一次補間する(格子間隔は f の形から)。"""
    ny, nx = f.shape
    dx = (M.X1 - M.X0) / nx
    fi = (x - M.X0) / dx - 0.5; fj = (M.Y1 - y) / dx - 0.5
    i0 = int(np.clip(np.floor(fi), 0, nx - 2)); j0 = int(np.clip(np.floor(fj), 0, ny - 2))
    a = fi - i0; b = fj - j0
    return (1 - a) * (1 - b) * f[j0, i0] + a * (1 - b) * f[j0, i0 + 1] + (1 - a) * b * f[j0 + 1, i0] + a * b * f[j0 + 1, i0 + 1]


def zgrid():
    return np.array([[M.z(x, y) for x in XC] for y in YC])


# ---- 図: 水槽と計測の位置(入力だけ)
def fig_setup():
    fig = plt.figure(figsize=(12.0, 6.4))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1.0], wspace=0.25)
    ax = fig.add_subplot(gs[0, 0])
    xs = np.arange(3.0, 16.5, 0.05) + 0.025
    yfull = np.arange(0.0, 18.2, 0.05) + 0.025
    zf = np.array([[M.z(x, y if y >= 9.1 else 18.2 - y) for x in xs] for y in yfull])
    e0 = M.test_values("C")[0]
    depth = np.where(zf < e0, (e0 - zf) * 100.0, np.nan)
    im = ax.imshow(depth, extent=(3.0, 16.5, 0.0, 18.2), origin="lower", cmap="Blues", vmin=0, vmax=40, aspect="equal",
                   interpolation="nearest")
    ax.set_facecolor("#e6dccb")
    ax.contour(xs, yfull, (e0 - zf) * 100.0, levels=[2, 4, 6, 10, 20, 30], colors="0.35", linewidths=0.5)
    ax.contour(xs, yfull, zf - e0, levels=[0], colors="k", linewidths=1.0)
    ax.add_patch(plt.Rectangle((3.0, 9.1), 13.5, 9.1, fill=False, ec="#d6336c", lw=1.8, ls="-"))
    ax.text(3.2, 17.6, T("計算した範囲", "computed area"), color="#d6336c", fontsize=9, va="top")
    ax.axhline(9.1, color="0.3", lw=0.8, ls=":")
    for yp, lab in ((0.01, "y' = 0.01"), (0.5, "y' = 0.5")):
        ax.plot([10.0, 14.3], [y_of(yp)] * 2, color=C1W if yp > 0.1 else C2W, lw=1.4)
        ax.text(10.0, y_of(yp) + 0.15, lab, fontsize=8, ha="right")
    ax.plot([x_of("B", 0.08)] * 2, [9.1, 18.2], color="#2b8a3e", lw=1.2, ls="--")
    ax.text(x_of("B", 0.08) + 0.1, 17.9, "x' = 0.08", fontsize=8, color="#2b8a3e", va="top")
    ax.plot([x for x in ADV_X for _ in ADV_Y], [y for _ in ADV_X for y in ADV_Y], "k^", ms=4,
            label=T("U_r の流速計(図 3)", "ADVs for U_r (Fig. 3)"))
    ax.annotate(T("波", "waves"), xy=(6.0, 4.5), xytext=(3.4, 4.5), arrowprops=dict(arrowstyle="->", lw=1.5), fontsize=9, va="center")
    ax.set_xlim(3.0, 16.5); ax.set_ylim(0, 18.2)
    ax.set_xlabel(T("造波板からの距離 x (m)", "distance from the wavemaker x (m)"))
    ax.set_ylabel(T("側壁からの距離 y (m)", "distance from the side wall y (m)"))
    ax.set_title(T("(a) 水槽の平面(試験 C の静水深)", "(a) Basin plan (still-water depth, test C)"), fontsize=10, loc="left")
    ax.legend(fontsize=8, loc="lower right")
    cb = fig.colorbar(im, ax=ax, shrink=0.7)
    cb.set_label(T("静水深 (cm)", "still-water depth (cm)"))
    axp = fig.add_subplot(gs[0, 1])
    xx = np.linspace(9.0, 16.0, 701)
    axp.plot(xx, [M.z(x, 9.1) * 100 for x in xx], color=C2W, lw=2, label=T("中央のバーの上 y = 9.1 m", "over the centre bar y = 9.1 m"))
    axp.plot(xx, [M.z(x, 13.65) * 100 for x in xx], color=C1W, lw=2, label=T("溝の中心 y = 13.65 m", "channel centre y = 13.65 m"))
    for t, ls in (("B", "--"), ("C", "-"), ("G", ":")):
        e = M.test_values(t)[0] * 100
        axp.axhline(e, color="0.4", lw=0.9, ls=ls)
        axp.text(9.15, e + 0.4, T("静水位(試験 %s)", "still water (test %s)") % t, fontsize=8, ha="left", color="0.3")
    axp.set_xlim(9.0, 16.0); axp.set_ylim(-22, 8)
    axp.set_xlabel(T("造波板からの距離 x (m)", "distance from the wavemaker x (m)"))
    axp.set_ylabel(T("地盤高 z (cm)(z = 0 は x = 14.3 m)", "bed elevation z (cm) (z = 0 at x = 14.3 m)"))
    axp.set_title(T("(b) 岸沖の断面と静水位(C・D・E は同じ)", "(b) Cross-shore sections and still water levels (C, D, E alike)"),
                  fontsize=10, loc="left")
    axp.grid(alpha=0.3); axp.legend(fontsize=8, loc="lower right")
    save(fig, "setup.webp")


# ---- 図: 試験 C の流れと波高
def fig_flow(runs, test="C"):
    pair = [runs[test], runs[test + "_1w"]]
    fig, axs = plt.subplots(2, 2, figsize=(12.0, 8.6), constrained_layout=True)
    z = zgrid()
    ext = (M.X0, M.X1, M.Y0, M.Y1)
    for col, r in enumerate(pair):
        f = r.mean()
        spd = np.where(f["wet"], np.hypot(f["uE"], f["vE"]) * 100, np.nan)
        wh = np.where(f["wet"], f["Wh"] * 100, np.nan)
        for row, (fld, cmap, vmax, unit) in enumerate(((spd, "Blues", 30, T("Euler 平均流速の速さ (cm/s)", "Eulerian mean-flow speed (cm/s)")),
                                                         (wh, "Purples", 9, T("波高 H (cm)", "wave height H (cm)")))):
            ax = axs[row, col]
            im = ax.imshow(fld, extent=ext, cmap=cmap, vmin=0, vmax=vmax, aspect="equal", interpolation="nearest")
            ax.set_facecolor("#e6dccb")
            ax.contour(XC, YC, (r.e0 - z) * 100, levels=[2, 4, 6, 10], colors="0.35", linewidths=0.5)
            ax.contour(XC, YC, z - r.e0, levels=[0], colors="k", linewidths=1.0)
            if row == 0:
                s = 4
                sel = f["wet"][::s, ::s]
                X, Y = np.meshgrid(XC[::s], YC[::s])
                q = ax.quiver(X, Y, np.where(sel, f["uE"][::s, ::s], np.nan), np.where(sel, -f["vE"][::s, ::s], np.nan),
                              angles="xy", scale_units="xy", scale=0.4, width=0.0025, color="k")
                ax.quiverkey(q, 0.86, 1.03, 0.1, "10 cm/s", labelpos="E", fontproperties={"size": 8})
            ax.set_xlim(8.0, 16.0); ax.set_ylim(9.1, 18.2)
            name = T("双方向の結合", "two-way coupling") if r.two_way else T("片方向の結合", "one-way coupling")
            ax.set_title("(%s) %s %s, %s" % ("abcd"[row * 2 + col], T("試験", "test"), test, name), fontsize=10, loc="left")
            ax.set_xlabel(T("造波板からの距離 x (m)  [波は左から]", "distance from the wavemaker x (m)  [waves come from the left]"))
            ax.set_ylabel(T("側壁からの距離 y (m)", "distance from the side wall y (m)"))
            cb = fig.colorbar(im, ax=ax, shrink=0.85)
            cb.set_label(unit)
    save(fig, "flow.webp")


# ---- 図: 離岸流の速さ
def fig_rip(runs):
    fig = plt.figure(figsize=(12.5, 6.6), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.35], height_ratios=[1.0, 0.8])
    ax = fig.add_subplot(gs[:, 0])
    axt = fig.add_subplot(gs[0, 1])
    axl = fig.add_subplot(gs[1, 1], sharex=axt)
    xk = np.arange(len(TESTS))
    w = 0.26
    ax.bar(xk - w, [M.TESTS[t][4] for t in TESTS], w, color=CMEAS, label=T("計測(論文の表 1)", "measured (Table 1 of the paper)"))
    for k, (suffix, c, lab) in enumerate((("", C2W, T("双方向の結合", "two-way coupling")), ("_1w", C1W, T("片方向の結合", "one-way coupling")))):
        vals, errs = [], []
        for t in TESTS:
            r = runs.get(t + suffix)
            if r is None:
                vals.append(np.nan); errs.append(0.0); continue
            vals.append(r.ur(r.mean()))
            tt, uu = r.ur_series()
            a, b = (AVG_2W if r.two_way else AVG_1W)
            sel = (tt >= 20.0 * a) & (tt <= 20.0 * b)
            errs.append(uu[sel].std())
        ax.bar(xk + k * w, vals, w, color=c, label=lab, yerr=errs if suffix == "" else None, capsize=3,
               error_kw=dict(lw=1.0, ecolor="0.3"))
    ax.set_xticks(xk); ax.set_xticklabels([T("試験 ", "test ") + t for t in TESTS])
    ax.set_ylabel(T("離岸流の速さ U_r (cm/s)", "rip speed U_r (cm/s)"))
    ax.set_title(T("(a) 時間平均の U_r(双方向の誤差棒は 20 s ごとの値の標準偏差)",
                   "(a) Time-mean U_r (two-way bars: s.d. of 20-s samples)"), fontsize=10, loc="left")
    ax.grid(axis="y", alpha=0.3); ax.legend(fontsize=8, loc="upper right")
    for t, ls in zip(TESTS, ("-", "--", ":", "-.", (0, (5, 1, 1, 1)))):
        for suffix, c in (("", C2W), ("_1w", C1W)):
            r = runs.get(t + suffix)
            if r is None:
                continue
            tt, uu = r.ur_series()
            lab = "%s, %s" % (t, T("双方向", "two-way") if suffix == "" else T("片方向", "one-way"))
            axt.plot(tt, uu, color=c, ls=ls, lw=1.2, label=lab)
            tl, fr = r.ledger_series("reflected_W")
            axl.plot(tl, fr, color=c, ls=ls, lw=1.2, label=lab)
    axt.set_ylabel(T("U_r (cm/s)", "U_r (cm/s)"))
    axt.set_xlim(0, 1800)
    axt.set_title(T("(b) U_r の時間変化(20 s ごとの瞬間値)", "(b) U_r against time (instantaneous, every 20 s)"), fontsize=10, loc="left")
    axt.grid(alpha=0.3)
    axt.tick_params(labelbottom=False)
    axl.set_xlabel(T("時刻 (s)", "time (s)"))
    axl.set_ylabel(T("返す / 入る (%)", "returned / entering (%)"))
    axl.set_ylim(0, None)
    axl.legend(fontsize=7, ncol=2, loc="upper left")
    axl.set_title(T("(c) 側壁と中央の線(反射の辺)が返す波のエネルギーの割合(台帳 wavefield.csv の reflected_W / in_W)",
                    "(c) Share of wave energy returned by the side wall and the centre line (reflecting sides; reflected_W / in_W)"),
                  fontsize=10, loc="left")
    axl.grid(alpha=0.3)
    save(fig, "rip_speed.svg")


# ---- 図: 波高と平均水位の岸沖分布(論文の図 13〜17)
def fig_transects(runs, rows, q, name):
    fig, axs = plt.subplots(len(TESTS), 2, figsize=(11.0, 13.0), constrained_layout=True, sharex=True)
    figno = {"E": 13, "C": 14, "D": 15, "B": 16, "G": 17}
    for i, t in enumerate(TESTS):
        for j, (tr, yp) in enumerate((("bar", 0.01), ("channel", 0.5))):
            ax = axs[i, j]
            m = meas(rows, "Fig%d" % figno[t], t, q, tr)
            ax.plot(m[:, 0], m[:, 1], "o", mfc="none", mec=CMEAS, ms=6, label=T("計測(論文の図 %d)", "measured (Fig. %d)") % figno[t])
            xp = np.linspace(-1.6, 0.9, 251)
            for suffix, c, lab in (("", C2W, T("双方向の結合", "two-way coupling")), ("_1w", C1W, T("片方向の結合", "one-way coupling"))):
                r = runs.get(t + suffix)
                if r is None:
                    continue
                f = r.mean()
                fld = f["Wh"] * 100 if q == "H" else np.where(f["wet"], (f["E"] - r.e0) * 100, np.nan)
                ax.plot(xp, [sample(fld, x_of(t, x), y_of(yp)) for x in xp], color=c, lw=1.6, label=lab)
            ax.axvline(0.0, color="0.6", lw=0.7, ls=":")
            ax.grid(alpha=0.3)
            ax.set_title("%s %s, %s" % (T("試験", "test"), t, T("中央のバーの上 y' = 0.01", "over the centre bar y' = 0.01") if tr == "bar"
                                         else T("溝の中心 y' = 0.5", "channel centre y' = 0.5")), fontsize=9, loc="left")
            if j == 0:
                ax.set_ylabel(T("波高 H (cm)", "wave height H (cm)") if q == "H" else T("平均水位 (cm)", "mean water level (cm)"))
            if i == len(TESTS) - 1:
                ax.set_xlabel(T("x' = (x − 12 m)/(x_swl − 12 m)  (0 がバーの頂部、1 が静水の汀線)",
                                "x' = (x − 12 m)/(x_swl − 12 m)  (0 = bar crest, 1 = still-water shoreline)"))
            if i == 0 and j == 1:
                ax.legend(fontsize=8, loc="best")
    axs[0, 0].set_xlim(-1.6, 0.9)
    save(fig, name)


# ---- 図: 岸沖の流量
def fig_flux(runs, rows):
    fig, axs = plt.subplots(2, 3, figsize=(13.0, 7.6), constrained_layout=True)
    ax = axs[0, 0]
    m = meas(rows, "Fig10", "B", "Uh")
    ax.plot(m[:, 0], m[:, 1], "o", mfc="none", mec=CMEAS, ms=6, label=T("計測(論文の図 10)", "measured (Fig. 10)"))
    yp = np.linspace(0.0, 1.0, 201)
    for suffix, c, lab in (("", C2W, T("双方向の結合", "two-way coupling")), ("_1w", C1W, T("片方向の結合", "one-way coupling"))):
        r = runs.get("B" + suffix)
        if r is None:
            continue
        f = r.mean()
        ax.plot(yp, [sample(f["uH"], x_of("B", 0.08), y_of(v)) * 1e4 for v in yp], color=c, lw=1.6, label=lab)
    ax.axhline(0, color="0.5", lw=0.8)
    ax.axvspan(0.4, 0.6, color="0.85", lw=0)
    ax.set_xlim(0, 1.0)
    ax.set_xlabel(T("y' = (y − 9.1 m)/9.1 m(灰色が溝)", "y' = (y − 9.1 m)/9.1 m (grey = channel)"))
    ax.set_ylabel(T("岸沖の流量 Uh (cm²/s、岸向きが正)", "cross-shore flux Uh (cm²/s, onshore positive)"))
    ax.set_title(T("(a) 試験 B、x' = 0.08 の沿岸分布", "(a) Test B, alongshore at x' = 0.08"), fontsize=9.5, loc="left")
    ax.grid(alpha=0.3); ax.legend(fontsize=7.5, loc="lower left")
    for k, t in enumerate(TESTS):
        ax = axs.flat[k + 1]
        trs = sorted(set(r["transect"] for r in rows if r["figure"] == "Fig9" and r["test"] == t))
        for tr in trs:
            m = meas(rows, "Fig9", t, "Uh", tr)
            ax.plot(m[:, 0], m[:, 1], "o-", mfc="none", mec=CMEAS, color=CMEAS, lw=0.8, ms=6,
                    label=T("計測(論文の図 9)、", "measured (Fig. 9), ") + tr)
            ypv = float(tr.split("=")[1])
            xp = np.linspace(-1.2, 0.8, 201)
            for suffix, c, lab in (("", C2W, T("双方向の結合", "two-way coupling")), ("_1w", C1W, T("片方向の結合", "one-way coupling"))):
                r = runs.get(t + suffix)
                if r is None:
                    continue
                f = r.mean()
                ax.plot(xp, [sample(f["uH"], x_of(t, x), y_of(ypv)) * 1e4 for x in xp], color=c, lw=1.6, label=lab)
        ax.axhline(0, color="0.5", lw=0.8)
        ax.set_xlim(-1.2, 0.8)
        ax.set_xlabel("x'")
        ax.set_title(T("(%s) 試験 %s、中央のバーの上の岸沖分布", "(%s) Test %s, cross-shore over the centre bar") % ("bcdef"[k], t),
                     fontsize=9.5, loc="left")
        ax.grid(alpha=0.3)
        if k == 0:
            ax.legend(fontsize=7.5, loc="best")
    save(fig, "flux.svg")


# ---- 図: 沿岸方向の流速(論文の図 18)
def fig_longshore(runs, rows):
    fig, axs = plt.subplots(2, 3, figsize=(13.0, 7.6), constrained_layout=True)
    styles = ["-", "--", ":", "-.", (0, (5, 1, 1, 1))]
    marks = ["o", "s", "^", "D", "v"]
    for k, t in enumerate(TESTS):
        ax = axs.flat[k]
        trs = sorted(set(r["transect"] for r in rows if r["figure"] == "Fig18" and r["test"] == t))
        for n, tr in enumerate(trs):
            m = meas(rows, "Fig18", t, "V", tr)
            ax.plot(m[:, 0], m[:, 1], marks[n], mfc="none", mec=CMEAS, ms=5, label=T("計測 ", "measured ") + tr)
            ypv = float(tr.split("=")[1])
            xp = np.linspace(-1.2, 0.8, 201)
            for suffix, c in (("", C2W), ("_1w", C1W)):
                r = runs.get(t + suffix)
                if r is None:
                    continue
                f = r.mean()
                fld = np.where(f["wet"], -f["vE"] * 100, np.nan)
                ax.plot(xp, [sample(fld, x_of(t, x), y_of(ypv)) for x in xp], color=c, lw=1.3, ls=styles[n])
        ax.axhline(0, color="0.5", lw=0.8)
        ax.set_xlim(-1.2, 0.8)
        ax.set_xlabel("x'")
        ax.set_ylabel(T("V (cm/s、溝へ向かう向きが正)", "V (cm/s, toward the channel positive)"))
        ax.set_title(T("(%s) 試験 %s", "(%s) Test %s") % ("abcde"[k], t), fontsize=9.5, loc="left")
        ax.grid(alpha=0.3); ax.legend(fontsize=7, loc="upper left")
    ax = axs.flat[5]
    ax.axis("off")
    ax.plot([], [], color=C2W, lw=1.6, label=T("双方向の結合(線の種類は測線)", "two-way coupling (line style = transect)"))
    ax.plot([], [], color=C1W, lw=1.6, label=T("片方向の結合", "one-way coupling"))
    ax.legend(fontsize=9, loc="center")
    save(fig, "longshore.svg")


# ---- 図: 試験 C・片方向の結合の感度
SENS = [("C_1w", T("基本(γ = 0.78、M = 1、n = 0.02、10 cm)", "base (γ = 0.78, M = 1, n = 0.02, 10 cm)"), "#f47230", "-"),
        ("C_1w_gamma06", T("砕波指標 γ = 0.6", "breaker index γ = 0.6"), "#00b894", "--"),
        ("C_1w_mix0", T("砕波の水平混合なし M = 0", "no breaking-induced mixing M = 0"), "#6a4ce2", "-."),
        ("C_1w_n014", T("粗度 n = 0.014", "roughness n = 0.014"), "#008a17", ":"),
        ("C_1w_dx05", T("格子 5 cm", "5-cm grid"), "#ee7fac", (0, (5, 1, 1, 1))),
        ("C_1w_full", T("水槽の全幅(溝 2 本)", "full basin width (two channels)"), "#ec4647", (0, (3, 1, 1, 1, 1, 1)))]


def fig_sensitivity(runs, rows):
    fig, axs = plt.subplots(1, 3, figsize=(14.0, 4.4), constrained_layout=True, gridspec_kw={"width_ratios": [1.0, 1.0, 0.8]})
    for j, (tr, yp) in enumerate((("bar", 0.01), ("channel", 0.5))):
        ax = axs[j]
        m = meas(rows, "Fig14", "C", "H", tr)
        ax.plot(m[:, 0], m[:, 1], "o", mfc="none", mec=CMEAS, ms=6, label=T("計測(論文の図 14)", "measured (Fig. 14)"))
        xp = np.linspace(-1.6, 0.9, 251)
        for case, lab, c, ls in SENS:
            r = runs.get(case)
            if r is None:
                continue
            f = r.mean()
            ax.plot(xp, [sample(f["Wh"] * 100, x_of("C", x), y_of(yp)) for x in xp], color=c, ls=ls, lw=1.6, label=lab)
        ax.axvline(0.0, color="0.6", lw=0.7, ls=":")
        ax.set_xlim(-1.6, 0.9)
        ax.set_xlabel(T("x'(0 がバーの頂部、1 が静水の汀線)", "x' (0 = bar crest, 1 = still-water shoreline)"))
        ax.set_ylabel(T("波高 H (cm)", "wave height H (cm)"))
        ax.set_title("(%s) %s" % ("ab"[j], T("試験 C、中央のバーの上 y' = 0.01", "Test C, over the centre bar y' = 0.01") if tr == "bar"
                                   else T("試験 C、溝の中心 y' = 0.5", "Test C, channel centre y' = 0.5")), fontsize=10, loc="left")
        ax.grid(alpha=0.3)
        if j == 0:
            ax.legend(fontsize=7.5, loc="lower left")
    ax = axs[2]
    names, vals, cols = [T("計測", "measured")], [M.TESTS["C"][4]], [CMEAS]
    for case, lab, c, ls in SENS:
        r = runs.get(case)
        if r is None:
            continue
        names.append({"C_1w": T("基本", "base"), "C_1w_gamma06": "γ = 0.6", "C_1w_mix0": "M = 0", "C_1w_n014": "n = 0.014",
                      "C_1w_dx05": T("格子 5 cm", "5-cm grid"), "C_1w_full": T("全幅、北の溝", "full width, north channel")}[case])
        vals.append(r.ur(r.mean())); cols.append(c)
        if r.full:
            names.append(T("全幅、南の溝", "full width, south channel"))
            vals.append(r.ur_mirror(r.mean())); cols.append(c)
    yk = np.arange(len(names))[::-1]
    ax.barh(yk, vals, 0.6, color=cols)
    for y, v in zip(yk, vals):
        ax.text(v + 0.3, y, "%.1f" % v, va="center", fontsize=8.5)
    ax.set_yticks(yk); ax.set_yticklabels(names)
    ax.set_xlim(0, 22)
    ax.set_xlabel(T("離岸流の速さ U_r (cm/s)", "rip speed U_r (cm/s)"))
    ax.set_title(T("(c) 試験 C の U_r", "(c) U_r of test C"), fontsize=10, loc="left")
    ax.grid(axis="x", alpha=0.3)
    save(fig, "sensitivity.svg")


def stats(runs, rows):
    print("ledger (mean over the averaging time, % of in_W): out_W, reflected_W")
    for case, r in runs.items():
        print("  %-14s out %.4f  reflected %.2f" % (case, r.ledger_mean("out_W"), r.ledger_mean("reflected_W")))
    print("test  U_r meas  two-way (s.d.)   one-way    [cm/s]")
    for t in TESTS:
        out = "%-4s  %7.2f" % (t, M.TESTS[t][4])
        for suffix in ("", "_1w"):
            r = runs.get(t + suffix)
            if r is None:
                out += "      -     "
                continue
            tt, uu = r.ur_series()
            a, b = (AVG_2W if r.two_way else AVG_1W)
            sel = (tt >= 20.0 * a) & (tt <= 20.0 * b)
            out += "   %6.2f (%4.2f)" % (r.ur(r.mean()), uu[sel].std())
        print(out)
    print("sensitivity (test C, one-way): U_r [cm/s]")
    for case, _, _, _ in SENS[1:]:
        r = runs.get(case)
        if r is not None:
            print("  %-14s %6.2f" % (case, r.ur(r.mean())) + ("   south channel %6.2f" % r.ur_mirror(r.mean()) if r.full else ""))
    compare_full(runs)
    print("quantity               case          n   bias    rmse   (measured range)")
    figno = {"E": 13, "C": 14, "D": 15, "B": 16, "G": 17}
    for case in M.CASES:
        r = runs.get(case)
        if r is None:
            continue
        t = r.test
        f = r.mean()
        groups = {}
        for row in rows:
            if row["test"] != t:
                continue
            fig, q, tr, c, v = row["figure"], row["quantity"], row["transect"], row["coord"], row["value"]
            if fig == "Fig%d" % figno[t]:
                yp = 0.01 if tr == "bar" else 0.5
                fld = f["Wh"] * 100 if q == "H" else (f["E"] - r.e0) * 100
                mv = sample(fld, x_of(t, c), y_of(yp))
            elif fig == "Fig9":
                mv = sample(f["uH"], x_of(t, c), y_of(float(tr.split("=")[1]))) * 1e4
            elif fig == "Fig10":
                mv = sample(f["uH"], x_of(t, 0.08), y_of(c)) * 1e4
            elif fig == "Fig18":
                mv = -sample(f["vE"], x_of(t, c), y_of(float(tr.split("=")[1]))) * 100
            else:
                continue
            key = "%s %s %s" % (fig, q, tr if fig != "Fig18" else "")
            groups.setdefault(key.strip(), []).append((v, mv))
        for key, g in groups.items():
            g = np.array(g)
            d = g[:, 1] - g[:, 0]
            print("%-22s %-13s %2d  %+7.2f %7.2f   (%.2f..%.2f)" % (key, case, len(g), d.mean(), np.sqrt((d ** 2).mean()),
                                                                 g[:, 0].min(), g[:, 0].max()))


def compare_full(runs):
    """水槽の全幅のケースの北半分と、半分のケース(同じ試験・結合)の差。半分の格子の行は全幅の格子の北の行と同じ位置。"""
    for case, r in runs.items():
        if not r.full:
            continue
        h = runs.get(case.replace("_full", ""))
        if h is None:
            continue
        ff, fh = r.mean(), h.mean()
        nh = h.ny
        wet = ff["wet"][:nh] & fh["wet"]
        sel = wet & (fh["H"] > 0.02)                      # 水深 2 cm を超えるセル
        def rel(k):
            d = ff[k][:nh] - fh[k]
            return np.sqrt((d[sel] ** 2).mean()) / np.sqrt((fh[k][sel] ** 2).mean()) * 100.0
        dwh = np.abs(ff["Wh"][:nh] - fh["Wh"])[sel]
        # 全幅の流れの南北の対称性(中央のバーの中心線について折り返した場との差)
        uf, vf = ff["uE"], ff["vE"]
        asym = np.sqrt(((uf - uf[::-1]) ** 2)[ff["wet"]].mean()) / np.sqrt((uf ** 2)[ff["wet"]].mean()) * 100.0
        asymv = np.sqrt(((vf + vf[::-1]) ** 2)[ff["wet"]].mean()) / np.sqrt((vf ** 2)[ff["wet"]].mean()) * 100.0
        print("full width %s vs half %s (north half, depth > 2 cm, %d cells): rms diff u^E %.1f %%, v^E %.1f %%, "
              "Wh max %.2f cm (rms %.2f cm); full-width asymmetry u^E %.1f %%, v^E %.1f %%"
              % (case, h.case, sel.sum(), rel("uE"), rel("vE"), dwh.max() * 100, np.sqrt((dwh ** 2).mean()) * 100, asym, asymv))


def main():
    fig_setup()
    runs = {c: Run(c) for c in M.CASES}
    runs = {c: r for c, r in runs.items() if r.ok}
    if not runs:
        print("result_<case>/ not found; run make run first (only the setup figure was drawn)")
        return
    rows = measured()
    if "C" in runs and "C_1w" in runs:
        fig_flow(runs)
    fig_rip(runs)
    fig_transects(runs, rows, "H", "wave_height.svg")
    fig_transects(runs, rows, "MWL", "mwl.svg")
    fig_flux(runs, rows)
    fig_longshore(runs, rows)
    if any(c in runs for c, _, _, _ in SENS[1:]):
        fig_sensitivity(runs, rows)
    if not EN:
        stats(runs, rows)


if __name__ == "__main__":
    main()
