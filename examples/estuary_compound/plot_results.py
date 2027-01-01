#!/usr/bin/env python3
"""estuary_compound の図と数表(事前に make run と make check で計算しておく)

    python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
    python3 plot_results.py en     英語の図(en/figs/)

  setup.svg           河口と浜の平面・断面と、外力を与える所(入力だけ。計算の結果を使わない)
  levels.svg          川に沿った水位(洪水・洪水 + 高潮・3 つとも・単純な足し算)と、高潮・高波が足す分
  waves.webp          高波のある 4 ケースの、河口のまわりの波高と流れ
  wave_profiles.svg   浜と川の軸に沿った波高
  sway.svg            河口の水位の時間変化(波を解き直す間隔 60 s と 300 s)
  settings.webp       波を解き直す間隔・混合・結合を変えたときの、河口のまわりの流れ
  tsunami.svg         川を上る津波の最大の水位・上昇・時系列
  front.svg           津波の切り立った先頭に働く粘性があるときとないときの、先頭の水面と最大の水位

量の定義(README の表と同じ):
  川の軸      川の中央の 2 行のセルの平均。距離は河口(ふだんの汀線)から上流へ
  浜          川の軸から 300 m 以上離れた行の平均。距離はふだんの汀線から沖へ
  水位        計測点(河口・0.5・1・1.5 km 上流)の 10 s ごとの記録の、最後の 20 分の平均。高潮・高波のケースだけ。
              川に沿った水位の図(levels.svg)だけは、300 s ごとの出力の、最後の 5 枚の平均
  波高・流速  300 s ごとの出力の、最後の 5 枚(20 分)の平均
  揺れの幅    最後の 20 分の、計測点の 10 s ごとの水位の、最大と最小の差(4 点のうちで最も大きいもの)
  足し算      洪水だけの水位 + 高潮 1.5 m + 高波だけの水位
  理論        流れが落ち着いた、広い矩形の川の水面の式(1 次元。make_init.py の backwater)
  津波        最大の水位は、各セルの最大水深の出力(H9999)に川底の高さを足した値。上昇は、津波を入れる直前(60 分)の
              出力との差。川の上流の端(6 km)ではね返った波が混ざるので、河口から 5 km までを図と数表に載せる
終わった計算(result_<ケース>/E9998.bil がある)だけを扱う。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import os
import sys

import matplotlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "test", "Scripts"))
import make_init as M  # noqa: E402
import figlib as F  # noqa: E402

plt, T = F.plt, F.T
S = F.SERIES
WET = 0.02                                     # 濡れているとみなす水深 (m)
COLOR = {"all": S[0], "flood": S[1], "flood_surge": S[2], "waves": S[3], "surge_waves": S[4], "flood_waves": S[5],
         "ts_all": S[0], "ts_flood": S[1], "ts_tide": S[2], "ts": S[3]}
NAME = {"flood": T("洪水だけ", "flood only"), "waves": T("高波だけ", "waves only"),
        "flood_surge": T("洪水と高潮", "flood and surge"), "flood_waves": T("洪水と高波", "flood and waves"),
        "surge_waves": T("高潮と高波", "surge and waves"), "all": T("3 つとも", "all three"),
        "ts": T("流れのない川、ふだんの海面", "no river flow, usual sea level"), "ts_flood": T("洪水", "flood"),
        "ts_tide": T("海面が 1 m 高い(満潮)", "sea level 1 m higher (high tide)"),
        "ts_all": T("洪水と満潮", "flood and high tide")}
RIVER = [0.0, 500.0, 1000.0, 1500.0]           # 数表の距離(河口から上流へ。m)
INNER = [0.0, 100.0, 200.0, 500.0]
BEACH = [200.0, 100.0, 50.0, 10.0]             # 数表の距離(ふだんの汀線から沖へ。m)
TSP = [500.0 * k for k in range(12)]           # 津波のケースの計測点 1〜12 の、河口からの距離 (m)
TSX = [0.0, 1000.0, 2000.0, 3000.0, 4000.0, 5000.0]
TS_BEFORE, TS_10MIN = "0006", "0007"           # 津波を入れる直前(60 分)と、入れて 10 分後の出力の番号


def tint(name, top=0.68):
    """濃い側を除いた色の階調(黒い矢印が、どこでも読めるように)。"""
    base = matplotlib.colormaps[name]
    return matplotlib.colors.LinearSegmentedColormap.from_list(name + "_tint", base(np.linspace(0.0, top, 256)))


class Run:
    def __init__(self, case):
        self.case = case
        self.dir = os.path.join(HERE, "result_" + case)
        kind, self.q, self.sea, self.wave, self.dx = M.setting(case)
        self.kind = kind
        self.nx, self.ny = M.dims(kind, self.dx)
        self.s = (np.arange(self.nx) + 0.5) * self.dx - M.XSH       # 河口からの距離(上流が正)
        self.y = M.LY / 2 - (np.arange(self.ny) + 0.5) * self.dx    # 川の軸からの距離(北が正)
        j1, j2 = M.river_rows(self.dx)
        self.mid = [(j1 + j2) // 2 - 1, (j1 + j2) // 2]
        self.far = np.flatnonzero(np.abs(self.y) > 300.0)
        self.ok = os.path.exists(os.path.join(self.dir, "E9998.bil"))
        self.steps = []
        if self.ok:
            self.steps = sorted(f[1:5] for f in os.listdir(self.dir) if f.startswith("E0") and f.endswith(".bil"))

    def read(self, name, step):
        a = np.fromfile(os.path.join(self.dir, "%s%s.bil" % (name, step)), dtype="<f4")
        return a.reshape(self.ny, self.nx).astype(float)

    def mean(self, name, last=5):
        return np.mean([self.read(name, k) for k in self.steps[-last:]], axis=0)

    def axis(self, a):
        return a[self.mid].mean(axis=0)

    def beach(self, a):
        return a[self.far].mean(axis=0)

    def at(self, line, d):
        """河口から上流へ d (m) の所を含むセルの値(沖は負)。"""
        return line[int((M.XSH + d) // self.dx)]

    def spread(self, minutes=20.0):
        """計測点の水位の、最後の 20 分の揺れの幅の最大 (m)。"""
        out = []
        for n in range(1, 5):
            t, z, _ = self.probe(n)
            k = t > t[-1] - minutes
            out.append(z[k].max() - z[k].min())
        return max(out)

    def level(self, d, minutes=20.0):
        """計測点(河口から d (m) 上流。RIVER のどれか)の水位の、最後の 20 分の平均 (m)。"""
        t, z, _ = self.probe(RIVER.index(d) + 1)
        return z[t > t[-1] - minutes].mean()

    def probe(self, n):
        """計測点 n の (時刻 (分), 水位 (m), 水深 (m))。"""
        a = np.loadtxt(os.path.join(self.dir, "probes", "probe%04d.csv" % n), delimiter=",", comments="#")
        return a[:, 1], a[:, 2] + a[:, 3], a[:, 3]

    def river_level(self, step):
        """川の軸に沿った水位 (m)。step は出力の番号(9999 は最大の水深)。濡れない所は nan。"""
        h = self.axis(self.read("H", step))
        return np.where(h > WET, h + self.axis(np.array(M.bed("river", self.dx)[0])), np.nan)

    def tsunami(self):
        """川の軸に沿った (直前の水位, 最大の水位, 上昇)。濡れない所は nan。上昇は、もとが乾いた所では川底から。"""
        before, top = self.river_level(TS_BEFORE), self.river_level("9999")
        rise = self.axis(self.read("H", "9999")) - self.axis(self.read("H", TS_BEFORE))
        return before, top, np.where(np.isnan(top), np.nan, rise)


def theory(run, s):
    """1 次元の水面の式の水位(流れのない川は、水平な水面)。"""
    eta = np.array(M.backwater(run.q, run.sea, 6100.0))
    return np.interp(s, np.arange(eta.size), eta)


# ---- 配置図
def fig_setup():
    fig, ax = plt.subplots(2, 1, figsize=(11.0, 7.0), constrained_layout=True, height_ratios=[1.25, 1.0])
    a = ax[0]
    for x0, x1, c in ((-800, -600, "#9fc5f0"), (-600, -300, "#b6d5f8"), (-300, -100, "#cbe1fa"), (-100, 0, "#deecfc")):
        F.rect(a, x0, -400, x1 - x0, 800, c)
    F.rect(a, 0, -400, 200, 800, "#ece6d9")
    F.rect(a, 200, -400, 1500, 800, F.GROUND)
    F.rect(a, -100, -50, 1800, 100, F.WATER)
    for d in (-600, -300, -100):
        a.plot([d, d], [-400, 400], color="white", lw=1.0)
    for x, t in ((-700, "12 m"), (-600, "12 m"), (-300, "6 m"), (-100, "2 m")):
        if x != -700:
            F.note(a, x, 372, T("水深 ", "depth ") + t, ha="center", va="top", bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.8))
    a.plot([0, 0], [-400, 400], color=F.GROUND_LINE, lw=1.2, ls="--")
    F.label(a, 8, -372, T("ふだんの汀線", "usual shoreline"), ha="left", va="bottom")
    for y in (-250, -120, 120, 250):
        F.arrow(a, (-780, y), (-660, y), color=S[3], lw=2.0)
    F.label(a, -645, 185, T("高波(高さ 3 m、周期 10 秒)", "waves (3 m high, period 10 s)"), ha="left", va="center")
    F.arrow(a, (1690, 22), (1560, 22), color=S[1], lw=2.4)
    F.label(a, 1690, 62, T("洪水 400 m³/s", "flood, 400 m³/s"), ha="right", va="bottom")
    a.plot([-800, -800], [-400, 400], color=S[2], lw=5, solid_capstyle="butt", clip_on=False, zorder=6)
    F.label(a, -780, -330, T("沖の端の水位を決める\n(高潮・満潮・津波)", "level set along the sea edge\n(surge, high tide, tsunami)"), ha="left", va="center")
    F.label(a, 700, 230, T("陸(高さ 4 m。津波の計算では 8 m)", "land (4 m high; 8 m in the tsunami runs)"), ha="center", va="center")
    F.dim(a, (330, -50), (330, 50), "100 m", offset=(75, 0))
    for d, t in ((0, T("河口", "mouth")), (500, "0.5 km"), (1000, "1 km"), (1500, "1.5 km")):
        F.probe(a, d, 0)
        F.label(a, d + 12, -14, t, ha="left", va="top")
    a.set_xlim(-800, 1700)
    a.set_ylim(-400, 400)
    a.set_aspect("equal")
    a.set_ylabel(T("川の軸からの距離 (m)", "distance from the river axis (m)"))
    a.set_title(T("(a) 上から見た図(西が沖。津波の計算は、川を上流へ 6 km まで延ばす)",
                  "(a) Plan (the sea is to the west; the tsunami runs extend the river to 6 km)"))
    b = ax[1]
    z, s = M.bed("storm", 10.0)
    s = np.array(s)
    beach, river = np.array(z[2]), np.array(z[40])
    lo = -13.5
    b.fill_between(s, lo, beach, color=F.GROUND, lw=0, zorder=1)
    b.fill_between(s, river, beach, where=beach > river + 1e-6, color="#efeadf", lw=0, zorder=1.5)
    b.fill_between(s, np.minimum(river, 0.0), 0.0, color=F.WATER, lw=0, zorder=1.6)
    b.fill_between(s, np.maximum(np.minimum(beach, 1.5), 0.0), 1.5, where=s < 80.0, color="#c9efe5", lw=0, zorder=1.6)
    b.plot(s, beach, color=F.GROUND_LINE, lw=1.4, zorder=3)
    b.plot(s, river, color=S[0], lw=1.6, zorder=3)
    b.plot([-800, 1700], [0, 0], color=F.WATER_LINE, lw=1.1, ls="--", zorder=2.5)
    b.plot([-800, 75], [1.5, 1.5], color=S[2], lw=1.6, zorder=2.6)
    F.label(b, -790, -0.25, T("ふだんの海面 0 m", "usual sea level 0 m"), ha="left", va="top")
    F.label(b, -790, 1.75, T("高潮の日の海面 1.5 m", "sea level on the surge day 1.5 m"), ha="left", va="bottom")
    F.label(b, 800, 3.5, T("浜と陸(勾配 1/50 で 4 m まで)", "beach and land (slope 1/50, up to 4 m)"), ha="center", va="top")
    F.label(b, 800, -2.1, T("川底(河口で −2 m、勾配 1/2000)", "river bed (−2 m at the mouth, slope 1/2000)"), ha="center", va="top")
    F.label(b, -330, -8.6, T("海底(勾配 1/50 で 12 m まで)", "sea bed (slope 1/50, down to 12 m)"), ha="left", va="center")
    b.set_xlim(-800, 1700)
    b.set_ylim(lo, 5)
    b.set_xlabel(T("河口からの距離 (m)(上流が正)", "distance from the mouth (m, positive upstream)"))
    b.set_ylabel(T("高さ (m)", "height (m)"))
    b.set_title(T("(b) 浜の断面と、川の軸に沿った断面", "(b) Section of the beach and section along the river axis"))
    F.grid(b)
    F.save(fig, "setup.svg")


# ---- 川に沿った水位
def total(runs):
    """単純な足し算: 洪水だけ + 高潮 + 高波だけ。"""
    f, w = runs["flood"], runs["waves"]
    return f.axis(f.mean("E")) + M.SURGE + w.axis(w.mean("E"))


def fig_levels(runs):
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.0, 4.7), constrained_layout=True)
    r = runs["flood"]
    s = r.s
    up = s > 0
    km = s / 1000.0
    bed = np.array(M.bed("storm", 10.0)[0][40])
    a.fill_between(km, -2.3, bed, color=F.GROUND, lw=0)
    a.plot(km, bed, color=F.GROUND_LINE, lw=1.0)
    F.note(a, 0.75, -2.0, T("川底", "river bed"), ha="center", va="center")
    a.plot(km, total(runs), color=F.TEXT2, lw=1.8, ls=(0, (5, 3)), label=T("洪水だけ・高潮だけ・高波だけの足し算", "sum of flood only, surge only and waves only"))
    for c in ("all", "flood_surge", "flood"):
        a.plot(km, runs[c].axis(runs[c].mean("E")), color=COLOR[c], lw=2.2, label=NAME[c])
    for c in ("flood_surge", "flood"):
        a.plot(km[up][::12], theory(runs[c], s[up])[::12], ls="none", marker="o", ms=4, mfc="none", mec=F.THEORY, mew=0.9,
               label=T("1 次元の式", "one-dimensional equation") if c == "flood" else None)
    a.set_xlim(-0.4, 1.65)
    a.set_ylim(-2.3, 3.4)
    a.set_xlabel(T("河口からの距離 (km)(上流が正)", "distance from the mouth (km, positive upstream)"))
    a.set_ylabel(T("水位 (m)(ふだんの海面から)", "water level (m above the usual sea level)"))
    a.set_title(T("(a) 川の軸に沿った水位", "(a) Water level along the river axis"))
    a.legend(loc="upper left", bbox_to_anchor=(0.0, 1.0))
    F.grid(a)
    e = {c: runs[c].axis(runs[c].mean("E")) for c in ("flood", "flood_surge", "all", "waves", "flood_waves")}
    b.axhline(M.SURGE, color=S[2], lw=1.4, ls=(0, (5, 3)), label=T("高潮だけ", "surge only"))
    b.plot(km[up], (e["flood_surge"] - e["flood"])[up], color=S[2], lw=2.2, label=T("高潮が、洪水の川に足す分", "added by the surge to the river in flood"))
    b.plot(km[up], e["waves"][up], color=S[3], lw=1.4, ls=(0, (5, 3)), label=T("高波だけ", "waves only"))
    b.plot(km[up], (e["all"] - e["flood_surge"])[up], color=S[3], lw=2.2,
           label=T("高波が、洪水と高潮の川に足す分", "added by the waves to the river in flood and surge"))
    b.set_xlim(0, 1.65)
    b.set_ylim(0, 2.3)
    b.set_xlabel(T("河口からの距離 (km)", "distance from the mouth (km)"))
    b.set_ylabel(T("水位の上昇 (m)", "rise of the water level (m)"))
    b.set_title(T("(b) 高潮と高波が足す水位", "(b) Rise added by the surge and by the waves"))
    b.legend(loc="upper right")
    F.grid(b)
    F.save(fig, "levels.svg")


# ---- 平面の図
def panel(ax, r, field, cmap, vmax, xlim, ylim, arrows, uv=None, key=None):
    h = r.mean("H")
    a = np.where(h > WET, field, np.nan)
    e = [r.s[0] - r.dx / 2, r.s[-1] + r.dx / 2, r.y[-1] - r.dx / 2, r.y[0] + r.dx / 2]
    im = ax.imshow(a, extent=e, cmap=cmap, vmin=0, vmax=vmax, interpolation="nearest", aspect="equal")
    ax.set_facecolor(F.GROUND)
    bed = np.array(M.bed("storm", r.dx)[0])
    ax.contour(r.s, r.y, bed, levels=[0.0], colors=F.TEXT, linewidths=1.0, linestyles="--")
    u, v = uv or (r.mean("u"), r.mean("v"))
    n = max(1, int(round(arrows / r.dx)))
    o = n // 2
    X, Y = np.meshgrid(r.s[o::n], r.y[o::n])
    U, V, H = u[o::n, o::n], -v[o::n, o::n], h[o::n, o::n]
    ok = (H > WET) & (np.hypot(U, V) > 0.05) & (X > xlim[0]) & (X < xlim[1]) & (Y > ylim[0]) & (Y < ylim[1])
    q = ax.quiver(X[ok], Y[ok], U[ok], V[ok], angles="xy", scale_units="xy", scale=0.022, width=0.0028, color=F.TEXT)
    if key:
        ax.quiverkey(q, *key, 1.0, "1 m/s", labelpos="E", fontproperties={"size": 8})
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    return im


def fig_waves(runs):
    fig, axs = plt.subplots(2, 2, figsize=(12.0, 7.9), constrained_layout=True)
    xlim, ylim = (-400, 500), (-300, 300)
    for k, c in enumerate(("waves", "flood_waves", "surge_waves", "all")):
        ax = axs.flat[k]
        r = runs[c]
        im = panel(ax, r, r.mean("Wh"), tint("Purples"), 3.5, xlim, ylim, 40.0, key=(0.80, 1.035))
        ax.set_title("(%s) %s" % ("abcd"[k], NAME[c]))
        if k % 2 == 0:
            ax.set_ylabel(T("川の軸からの距離 (m)", "distance from the river axis (m)"))
        if k > 1:
            ax.set_xlabel(T("河口からの距離 (m)(波は左から)", "distance from the mouth (m; waves come from the left)"))
    cb = fig.colorbar(im, ax=axs, shrink=0.6, pad=0.01)
    cb.set_label(T("有義波高 (m)", "significant wave height (m)"))
    F.save(fig, "waves.webp")


def fig_settings(runs):
    """最後の時刻の流れ。(a) all と、設定を 1 つ変えたケース。"""
    title = {"all": T("60 s ごとに解き直し、混合あり(all)", "solved again every 60 s, with mixing (all)"),
             "all_dt300": T("300 s ごとに解き直す(all_dt300)", "solved again every 300 s (all_dt300)"),
             "all_nomix": T("混合なし(all_nomix)", "without mixing (all_nomix)"),
             "all_1way": T("流れは波を変えない(all_1way)", "flow leaves the waves unchanged (all_1way)")}
    cases = [c for c in title if c in runs]
    fig, axs = plt.subplots(1, len(cases), figsize=(3.75 * len(cases) + 0.8, 5.6), constrained_layout=True, squeeze=False)
    xlim, ylim = (-400, 200), (-400, 400)
    for k, c in enumerate(cases):
        ax = axs[0, k]
        r = runs[c]
        u, v = r.read("u", r.steps[-1]), r.read("v", r.steps[-1])
        im = panel(ax, r, np.hypot(u, v), tint("Blues"), 1.6, xlim, ylim, 30.0, uv=(u, v), key=(0.10, 0.05))
        ax.set_title("(%s) %s" % ("abcd"[k], title[c]), fontsize=9.5)
        ax.set_xlabel(T("河口からの距離 (m)", "distance from the mouth (m)"))
        ax.set_xticks((-300, -200, -100, 0, 100))
        if k == 0:
            ax.set_ylabel(T("川の軸からの距離 (m)", "distance from the river axis (m)"))
        else:
            ax.set_yticklabels([])
    cb = fig.colorbar(im, ax=axs, shrink=0.8, pad=0.01)
    cb.set_label(T("流速 (m/s)", "flow speed (m/s)"))
    F.save(fig, "settings.webp")


def fig_sway(runs):
    fig, ax = plt.subplots(figsize=(9.0, 3.6), constrained_layout=True)
    for c, col, t in (("all_dt300", S[1], T("300 s ごとに波を解き直す(all_dt300)", "waves solved again every 300 s (all_dt300)")),
                      ("all", S[0], T("60 s ごとに波を解き直す(all)", "waves solved again every 60 s (all)"))):
        if c in runs:
            m, z, _ = runs[c].probe(1)
            ax.plot(m, z, color=col, lw=1.8, label=t)
    ax.set_xlim(0, 90)
    ax.set_ylim(1.45, 1.85)
    ax.set_xticks(range(0, 91, 10))
    ax.set_xlabel(T("計算の始めからの時間 (分)", "time from the start of the run (min)"))
    ax.set_ylabel(T("河口の水位 (m)", "water level at the mouth (m)"))
    ax.legend(loc="lower right")
    F.grid(ax)
    F.save(fig, "sway.svg")


def fig_wave_profiles(runs):
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.0, 4.4), constrained_layout=True)
    style = {"waves": "-", "flood_waves": (0, (4, 2)), "surge_waves": "-", "all": (0, (4, 2))}
    for c in ("waves", "surge_waves"):
        r = runs[c]
        w = r.beach(np.where(r.mean("H") > WET, r.mean("Wh"), np.nan))
        a.plot(-r.s, w, color=COLOR[c], lw=2.2, label={"waves": T("ふだんの海面", "usual sea level"), "surge_waves": T("高潮で 1.5 m 高い海面", "sea level raised 1.5 m by the surge")}[c])
    a.axvline(0, color=F.TEXT2, lw=0.9, ls="--")
    F.label(a, 4, 3.42, T("ふだんの汀線", "usual shoreline"), ha="right", va="center")
    a.set_xlim(500, -100)
    a.set_ylim(0, 3.6)
    a.set_xlabel(T("ふだんの汀線から沖への距離 (m)", "distance offshore from the usual shoreline (m)"))
    a.set_ylabel(T("有義波高 (m)", "significant wave height (m)"))
    a.set_title(T("(a) 川から離れた浜の波高", "(a) Wave height on the beach away from the river"))
    a.legend(loc="lower left")
    F.grid(a)
    for c in ("waves", "flood_waves", "surge_waves", "all"):
        r = runs[c]
        b.plot(r.s, r.axis(r.mean("Wh")), color=COLOR[c], lw=2.2, ls=style[c], label=NAME[c])
    b.axvline(0, color=F.TEXT2, lw=0.9, ls="--")
    F.label(b, 6, 3.42, T("河口", "mouth"), ha="left", va="center")
    b.set_xlim(-500, 700)
    b.set_ylim(0, 3.6)
    b.set_xlabel(T("河口からの距離 (m)(上流が正)", "distance from the mouth (m, positive upstream)"))
    b.set_title(T("(b) 川の軸に沿った波高", "(b) Wave height along the river axis"))
    b.legend(loc="upper right")
    F.grid(b)
    F.save(fig, "wave_profiles.svg")


# ---- 津波
def fig_tsunami(runs):
    fig, axs = plt.subplots(1, 3, figsize=(14.0, 4.6), constrained_layout=True)
    a, b, c3 = axs
    for c in ("ts_all", "ts_tide", "ts_flood", "ts"):
        r = runs[c]
        before, top, rise = r.tsunami()
        up, k = r.s > 0, (r.s > 0) & (r.s < TSX[-1] + r.dx)
        a.plot(r.s[k] / 1000.0, top[k], color=COLOR[c], lw=2.0, label=NAME[c])
        a.plot(r.s[up] / 1000.0, before[up], color=COLOR[c], lw=1.0, ls=(0, (4, 3)))
        b.plot(r.s[k] / 1000.0, rise[k], color=COLOR[c], lw=2.0, label=NAME[c])
        t, level, depth = r.probe(TSP.index(3000.0) + 1)
        c3.plot(t - M.TS_T0, np.where(depth > WET, level, np.nan), color=COLOR[c], lw=1.8, label=NAME[c])
    a.fill_between(r.s / 1000.0, -2.5, r.axis(np.array(M.bed("river", r.dx)[0])), color=F.GROUND, lw=0)
    F.note(a, 1.4, -1.9, T("川底", "river bed"), ha="center", va="center")
    F.note(a, 5.9, -2.2, T("実線: 最大、破線: 津波の直前", "solid: maximum; dashed: just before"), ha="right", va="center")
    a.set_xlim(0, 6)
    a.set_ylim(-2.5, 6.4)
    a.set_ylabel(T("水位 (m)(ふだんの海面から)", "water level (m above the usual sea level)"))
    a.set_title(T("(a) 最大の水位", "(a) Maximum water level"))
    a.legend(loc="upper left")
    b.set_xlim(0, 6)
    b.set_ylim(0, 3.0)
    b.set_ylabel(T("水位の上昇 (m)", "rise of the water level (m)"))
    b.set_title(T("(b) 津波が足した水位", "(b) Rise added by the tsunami"))
    for ax in (a, b):
        ax.set_xlabel(T("河口からの距離 (km)", "distance from the mouth (km)"))
        F.grid(ax)
    c3.set_xlim(0, 60)
    c3.set_xlabel(T("津波を入れてからの時間 (分)", "time after the tsunami enters (min)"))
    c3.set_ylabel(T("水位 (m)", "water level (m)"))
    c3.set_title(T("(c) 河口から 3 km 上流の水位", "(c) Water level 3 km upstream of the mouth"))
    F.grid(c3)
    F.save(fig, "tsunami.svg")


NOVISC = (("ts_all_novisc", S[1], T("先頭に働く粘性なし(ts_all_novisc)", "without viscosity at the front (ts_all_novisc)")),
          ("ts_all", S[0], T("先頭に働く粘性あり(ts_all)", "with viscosity at the front (ts_all)")))


def fig_front(runs):
    """津波の切り立った先頭に働く粘性があるときとないとき。(a) 津波を入れて 10 分後の先頭のまわり、(b) 最大の水位。"""
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.0, 4.4), constrained_layout=True)
    for c, col, t in NOVISC:
        r = runs[c]
        before, top, _ = r.tsunami()
        k = (r.s > 2300.0) & (r.s < 3100.0)
        a.plot(r.s[k] / 1000.0, r.river_level(TS_10MIN)[k], color=col, lw=1.8, marker="o", ms=3.2, label=t)
        k = (r.s > 0) & (r.s < TSX[-1] + r.dx)
        b.plot(r.s[k] / 1000.0, top[k], color=col, lw=2.0, label=t)
    for ax, k in ((a, (r.s > 2300.0) & (r.s < 3100.0)), (b, k)):
        ax.plot(r.s[k] / 1000.0, before[k], color=F.TEXT2, lw=1.2, ls=(0, (4, 3)), label=T("津波の直前", "just before the tsunami"))
        ax.set_xlabel(T("河口からの距離 (km)", "distance from the mouth (km)"))
        ax.set_ylabel(T("水位 (m)(ふだんの海面から)", "water level (m above the usual sea level)"))
        F.grid(ax)
    a.set_xlim(2.3, 3.1)
    a.set_ylim(1.5, 4.5)
    a.set_title(T("(a) 津波を入れて 10 分後の、先頭の水面(点は 1 セル)",
                  "(a) Water surface at the front after 10 min (one dot per cell)"), fontsize=10)
    b.set_xlim(0, 5)
    b.set_ylim(0.5, 5.5)
    b.set_title(T("(b) 最大の水位", "(b) Maximum water level"), fontsize=10)
    b.legend(loc="lower right")
    F.save(fig, "front.svg")


# ---- 数表
def fmt(v, form="%6.2f"):
    return "   dry" if np.isnan(v) else form % (round(v, 2) + 0.0)


def tables(runs):
    print("Water level on the river axis (m above the usual sea level; mean of the last 20 min) at", RIVER, "m")
    print("  case          level                       spread  one-dimensional equation")
    for c in ("flood", "waves", "flood_surge", "flood_waves", "surge_waves", "all", "all_dt300", "all_nomix", "all_1way", "all_dx20"):
        if c in runs:
            r = runs[c]
            th = theory(r, np.array(RIVER) + r.dx / 2) if not r.wave else []
            print("  %-12s" % c, " ".join("%6.2f" % r.level(d) for d in RIVER), "  %6.3f " % r.spread(), " ".join("%6.2f" % v for v in th))
    if all(c in runs for c in ("flood", "waves")):
        print("  %-12s" % "sum", " ".join("%6.2f" % (runs["flood"].level(d) + M.SURGE + runs["waves"].level(d)) for d in RIVER))
    print("Wave height (m): river axis at", INNER, "m upstream | beach at", BEACH, "m offshore | shoreline level on the beach (m)")
    for c in ("waves", "flood_waves", "surge_waves", "all", "all_dt300", "all_nomix", "all_1way", "all_dx20"):
        if c in runs:
            r = runs[c]
            w, h, e = r.mean("Wh"), r.mean("H"), r.mean("E")
            row = [e[j][np.flatnonzero(h[j] > 0.05)[-1]] for j in r.far]
            print("  %-12s" % c, " ".join("%5.2f" % r.at(r.axis(w), d) for d in INNER), " | ",
                  " ".join("%5.2f" % r.at(r.beach(w), -d) for d in BEACH), " | %5.2f" % np.mean(row))
    print("Wave height in the last 5 outputs, smallest and largest, on the river axis at", INNER[:2], "m upstream (m)")
    for c in ("all", "all_dt300", "all_nomix", "all_1way", "all_dx20"):
        if c in runs:
            r = runs[c]
            w = [r.axis(r.read("Wh", k)) for k in r.steps[-5:]]
            print("  %-12s" % c, " ".join("%5.2f %5.2f " % (min(r.at(v, d) for v in w), max(r.at(v, d) for v in w)) for d in INNER[:2]))
    print("Flow on the river axis at the mouth and largest speed seaward of the shoreline (m/s)")
    for c in ("flood", "flood_surge", "flood_waves", "surge_waves", "waves", "all", "all_dt300", "all_nomix", "all_1way", "all_dx20"):
        if c in runs:
            r = runs[c]
            u, v = r.mean("u"), r.mean("v")
            sp = np.hypot(u, v)
            far = np.abs(r.y) > 100.0
            print("  %-12s u at the mouth %5.2f | largest speed off the beach (more than 100 m from the axis) %5.2f"
                  % (c, r.at(r.axis(u), 0.0), sp[far][:, r.s < 0].max()))
    print("Tsunami on the river axis at", TSX, "m upstream: level just before, maximum (H9999), rise (m)")
    for c in ("ts", "ts_flood", "ts_tide", "ts_all", "ts_all_novisc", "ts_all_dx20"):
        if c in runs:
            r = runs[c]
            for k, (name, v) in enumerate(zip(("before", "max", "rise"), r.tsunami())):
                print("  %-14s %-7s" % (c if k == 0 else "", name), " ".join(fmt(r.at(v, d)) for d in TSX))
    if all(c in runs for c in ("ts_all", "ts_all_novisc")):
        a, b = runs["ts_all"], runs["ts_all_novisc"]
        d = (b.tsunami()[1] - a.tsunami()[1])
        k, j = (a.s > 2000.0) & (a.s < TSX[-1]), (a.s > 0.0) & (a.s < 1000.0)
        print("  maximum without the viscosity at the front minus with it: %.2f to %.2f m from 2 to 5 km, %.2f to %.2f m below 1 km"
              % (d[k].min(), d[k].max(), d[j].min(), d[j].max()))
        for c, r in (("ts_all", a), ("ts_all_novisc", b)):
            e, e0 = r.river_level(TS_10MIN), r.river_level(TS_BEFORE)
            n = np.flatnonzero(e - e0 > 0.5)[-1]                       # 先頭のセル(直前より 0.5 m 高い、いちばん上流)
            print("  %-14s front after 10 min at %.0f m; highest level within 100 m behind it %.2f m, mean from 50 to 200 m behind it %.2f m"
                  % (c, r.s[n], np.nanmax(e[n - 9:n + 1]), e[n - 19:n - 4].mean()))


def main():
    fig_setup()
    runs = {c: Run(c) for c in list(M.STORM) + list(M.TSUNAMI)}
    runs = {c: r for c, r in runs.items() if r.ok}
    if all(c in runs for c in ("flood", "waves", "flood_surge", "flood_waves", "surge_waves", "all")):
        fig_levels(runs)
        fig_waves(runs)
        fig_wave_profiles(runs)
        fig_settings(runs)
        fig_sway(runs)
    if all(c in runs for c in ("ts", "ts_flood", "ts_tide", "ts_all")):
        fig_tsunami(runs)
    if all(c in runs for c in ("ts_all", "ts_all_novisc")):
        fig_front(runs)
    if not runs:
        print("result_<case>/ not found; run make run first (only the setup figure was drawn)")
    elif not F.EN:
        tables(runs)


if __name__ == "__main__":
    main()
