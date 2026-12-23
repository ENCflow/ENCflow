#!/usr/bin/env python3
"""tsunami_deposit: 海岸の条件ごとの砂と泥の堆積の図と数表

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。英語版の README の表はこれを写したもの、
                                 日本語の README の表はその訳)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg      断面と初めの水の山、海岸のまわりの砂・堤防・海岸林
  flow.svg       陸の最大の水位と流速、低地(x = 600 m)の水深と流速の時間変化
  xt.webp        陸に浮いている砂と泥の濃度(横軸が距離、縦軸が時間)
  deposits.svg   砂の堆積の厚さと、泥の堆積の量(小高の 2011 年の津波の堆積物の厚さを、桁の目安に重ねる)
  budget.svg     どこの砂が減り、どこに積もったか(区間ごとの差し引き)
  settings.svg   低地に積もる砂の量の、砂の設定と海岸林の林床による幅

指標の定義(数表と README):
  砂の厚さ     計算の終わり(5400 秒)の地盤高 − 初めの地盤高に、まだ浮いている砂 Hs / (1 − λ) をその場に沈めて足す
  低地の砂     x > 480 m(初めに砂のない低地)の砂の厚さの合計(海岸 1 m あたりのかさの体積 m³/m)
  砂の届く端   砂の厚さが 5 mm を超える最も奥のセル
  浸水の端     最大水深が 5 cm を超える最も奥のセル
  陸の泥       x > 0 の床の泥と水の中の泥の合計(海岸 1 m あたり kg/m)。厚さは乾燥密度 500 kg/m³(仮定)で割った値
終わった計算(result_<ケース>/H9999.bil がある)だけを扱う。
依存: numpy, matplotlib(図の保存は test/Scripts/figsave.py)
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_init as mi  # noqa: E402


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
plt.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 8.5
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False
plt.rcParams["path.simplify_threshold"] = 0.4


def L(ja, en):
    return en if EN else ja


SCEN = mi.SCEN
# 海岸の条件: 色 = 堤防の有無(青・橙)、線種と斜線 = 海岸林の有無(実線・破線)
COL = {"none": "#257de0", "levee": "#e0591a", "forest": "#257de0", "both": "#e0591a"}
LS = {"none": "-", "levee": "-", "forest": (0, (4, 1.6)), "both": (0, (4, 1.6))}
C_FOREST = "#00906f"
NAME = {"none": L("何もなし", "none"), "levee": L("堤防", "levee"), "forest": L("海岸林", "forest"),
        "both": L("堤防 + 海岸林", "levee + forest")}
SETS = {"": L("基準(砂粒の粗度)", "base (grain roughness)"),
        "_beta": L("基準 + 沈降の係数を濃度分布から", "base + settling coefficient from the profile"),
        "_def": L("既定(地表の粗度)", "defaults (surface roughness)")}
C_WATER, C_SAND, C_BED, C_MUD, C_OBS = "#9cc4f0", "#e6cf9c", "#7a6a4f", "#8c6d62", "#555555"
T_END = 90                   # 分布の番号(1 分おき)
LAM, RHO_D = 0.4, 500.0      # 砂の空隙率、泥の乾燥密度 (kg/m³。厚さの換算だけに使う仮定)
X_PLAIN = 480.0
OD_WET = 2818.0              # 小高の測線の浸水の端 (m。論文)


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:
        fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 読み込み
def finished(case):
    return os.path.isfile(os.path.join(HERE, f"result_{case}", "H9999.bil"))


def bil(case, name, t):
    a = np.fromfile(os.path.join(HERE, f"result_{case}", f"{name}{t:04d}.bil"), dtype="<f4").astype(float)
    return np.where(a < -900, 0.0, a)


def grid(case):
    dx = mi.parse_case(case)[1]
    return mi.section(dx)[0], dx


def sand(case):
    """砂の厚さの変化 (m)。まだ浮いている砂を沈めて足す"""
    return bil(case, "Z", T_END) - bil(case, "Z", 0) + bil(case, "Hs", T_END) / (1 - LAM)


def mud(case):
    """床の泥と水の中の泥 (kg/m²)"""
    return bil(case, "B", T_END) / 1e4 + bil(case, "C", T_END) * bil(case, "H", T_END) / 1e3


def probe(case, x):
    k = mi.GAUGES.index(x) + 1
    p = np.loadtxt(os.path.join(HERE, f"result_{case}", "probes", f"probe{k:04d}.csv"), delimiter=",", comments="#")
    return p[:, 1], p[:, 3], np.where(p[:, 3] > 0.02, p[:, 4], 0.0), p[:, 2] + p[:, 3]      # 分、水深、流速、水位


def odaka():
    """小高の堆積物の (汀線からの距離 m, 厚さ cm)"""
    p = os.path.join(HERE, "data_odaka", "odaka_thickness.csv")
    rows = [ln.split(",") for ln in open(p, encoding="utf-8") if ln[0].isdigit()]
    return np.array(rows, float).T


def odaka_plain():
    """小高の堆積物の x > 480 m の合計 (m³/m)。点の間は直線でつなぎ、浸水の端(2818 m)で 0 とする"""
    x, t = odaka()
    xi = np.arange(X_PLAIN, OD_WET + 1)
    y = np.interp(xi, np.r_[x, OD_WET], np.r_[t, 0.0])
    return (0.5 * (y[1:] + y[:-1]) * np.diff(xi)).sum() / 100


# ---------------------------------------------------------------- 数表
def metrics(case):
    x, dx = grid(case)
    d, m = sand(case), mud(case)
    hm, vm = bil(case, "H", 9999), bil(case, "V", 9999)
    z0 = bil(case, "Z", 0)
    land = x > 0
    at = lambda a, v: a[int(np.argmin(np.abs(x - v)))]
    vol = lambda a, b: d[(x > a) & (x < b)].sum() * dx
    cm = lambda a, b: 100 * d[(x > a) & (x < b)].mean()
    far = lambda a, t: x[(a > t) & (x > X_PLAIN)].max() if ((a > t) & (x > X_PLAIN)).any() else np.nan
    return {"eta0": at(hm, -10) + at(z0, -10), "h600": at(hm, 610), "v600": at(vm, 610), "wet": x[(hm > 0.05) & land].max(),
            "plain": vol(X_PLAIN, 1e9), "t1": cm(500, 1000), "t2": cm(1000, 2000), "t3": cm(2000, 3000), "t4": cm(3000, 4500),
            "sandlim": far(d, 0.005), "sea": vol(-1e9, 0), "beach": vol(0, 180), "belt": vol(180, X_PLAIN),
            "out": -d.sum() * dx, "mud": m[land].sum() * dx, "m1": m[(x > 0) & (x < 1000)].mean() / RHO_D * 1e3,
            "m2": m[(x > 1000) & (x < 2000)].mean() / RHO_D * 1e3, "m3": m[(x > 2000) & (x < 3000)].mean() / RHO_D * 1e3,
            "mudlim": far(m / RHO_D, 1e-4)}


def tables():
    ob = odaka()
    print("# flow: maximum level at the shoreline (m), maximum depth (m) and velocity (m/s) at x = 600 m, inundation limit (m)")
    print("# sand: deposit on the plain x > 480 m (m3/m; % of none), mean thickness (cm) at 0.5-1, 1-2, 2-3, 3-4.5 km, limit of "
          "the layer thicker than 5 mm (m; ratio to the inundation limit)")
    print("case          level  depth  veloc  limit | plain m3/m    %  | 0.5-1   1-2   2-3  3-4.5 km | limit ratio | net change "
          "m3/m: sea  beach 0-180  belt 180-480  plain  out")
    for t in ("", "_beta", "_def", "_dx10"):
        for s in SCEN:
            if not finished(s + t):
                continue
            q = metrics(s + t)
            b = metrics("none" + t)["plain"] if finished("none" + t) else np.nan
            print(f"{s + t:12s} {q['eta0']:6.2f} {q['h600']:6.2f} {q['v600']:6.2f} {q['wet']:6.0f} | {q['plain']:9.1f} {100 * q['plain'] / b:5.0f} | "
                  f"{q['t1']:5.1f} {q['t2']:5.1f} {q['t3']:5.1f} {q['t4']:5.2f}    | {q['sandlim']:5.0f} {q['sandlim'] / q['wet']:4.2f}  |"
                  f"  {q['sea']:8.1f} {q['beach']:8.1f} {q['belt']:8.1f} {q['plain']:8.1f} {q['out']:6.2f}")
        print()
    x, th = ob
    print(f"Odaka 2011    deposit beyond x = 480 m {odaka_plain():.0f} m3/m, last point thicker than 5 mm "
          f"at {x[th > 0.5].max():.0f} m, inundation limit {OD_WET:.0f} m (ratio {x[th > 0.5].max() / OD_WET:.2f})")
    print("\n# mud: amount on land (kg/m), mean thickness (mm, dry density 500 kg/m3 assumed) at 0-1, 1-2, 2-3 km, limit of 0.1 mm (m)")
    for s in [a + t for t in ("", "_beta", "_def") for a in SCEN] + ["none_mlo", "none_mhi"]:
        if finished(s):
            q = metrics(s)
            print(f"{s:12s} {q['mud']:7.0f} | {q['m1']:6.3f} {q['m2']:6.3f} {q['m3']:6.3f} | {q['mudlim']:5.0f}")
    print("\n# forest floor: sand on the plain (m3/m; % of none with the same sand setting), net change of the sand at "
          "x = 180-480 m (m3/m), deepest scour in the forest (m)")
    for s in ["forest"] + mi.FLOOR:
        if finished(s):
            q, b = metrics(s), metrics("none" + next((t for t in ("_beta", "_def") if t in s), ""))
            x = grid(s)[0]
            dz = (bil(s, "Z", T_END) - bil(s, "Z", 0))[(x > mi.FOREST_X) & (x < mi.FOREST_X + mi.FOREST_W)]
            print(f"{s:18s} {q['plain']:7.1f} {100 * q['plain'] / b['plain']:5.0f} | {q['belt']:7.1f} | {-dz.min():5.2f}")
    print("\n# sensitivity: sand on the plain (m3/m), change from the base case of the same coast, thickness 0.5-1 km (cm), "
          "limits (m)")
    for s in mi.SENS:
        if finished(s) and s not in mi.FLOOR:
            q, b = metrics(s), metrics(s.split("_")[0])
            print(f"{s:12s} {q['plain']:7.1f}  {100 * (q['plain'] / b['plain'] - 1):+5.0f} %  {q['t1']:5.1f}  sand {q['sandlim']:5.0f}  "
                  f"wet {q['wet']:5.0f}  level {q['eta0']:5.2f}  mud {q['mud']:5.0f} kg/m")


# ---------------------------------------------------------------- 図
def draw_coast(ax, x, z, sd, zmin):
    w = x > -900
    ax.fill_between(x[w], np.maximum((z - sd)[w], zmin), z[w], color=C_SAND, lw=0, label=L("削れる砂", "erodible sand"))
    ax.fill_between(x[w], zmin, np.maximum((z - sd)[w], zmin), color="#d9d4cb", lw=0, label=L("削れない地盤", "non-erodible ground"))
    ax.plot(x[w], z[w], color=C_BED, lw=1.2)


def fig_setup():
    x, z, sd, eta = mi.section(10.0)
    fig, (a, b) = plt.subplots(2, 1, figsize=(9.2, 5.4), constrained_layout=True, height_ratios=[1, 1.25])
    k = slice(None, None, 20)
    a.fill_between(x[k] / 1e3, z[k], np.maximum(eta, z)[k], where=np.maximum(eta, z)[k] > z[k], color=C_WATER, lw=0)
    a.fill_between(x[k] / 1e3, -40, z[k], color="#d9d4cb", lw=0)
    a.plot(x[k] / 1e3, z[k], color=C_BED, lw=1.1)
    a.axhline(0, color="#3f88d8", lw=0.6, ls=":")
    a.plot([mi.X_W / 1e3, mi.MUD_X / 1e3], [-33, -33], color=C_MUD, lw=4, solid_capstyle="butt")
    a.text(mi.X_W / 1e3 + 0.5, -35.2, L("海底の泥 5 kg/m²(x < −0.5 km)", "mud on the seabed 5 kg/m² (x < −0.5 km)"), fontsize=7.5, va="top")
    a.annotate(L("初めの水の山(高さ 8 m)。\n半分の高さの波が岸と沖へ進む", "initial mound (8 m high);\nhalf of it travels to the coast"),
               (-14.5, 6.6), xytext=(-9.5, 9.5), fontsize=7.5, va="center", arrowprops=dict(arrowstyle="->", lw=0.7, color="#444"))
    a.set_ylim(-40, 14)
    a.set_xlim(mi.X_W / 1e3, 6)
    a.set_xlabel(L("汀線からの距離 (km)。陸向きが正", "distance from the shoreline (km), positive landward"))
    a.set_ylabel(L("標高 (m)", "elevation (m)"))
    a.set_title(L("(a) 計算の領域と初めの水位", "(a) domain and initial water level"), loc="left", fontsize=9)
    draw_coast(b, x, z, sd, -4)
    w = (x > -300) & (x < 0)
    b.fill_between(x[w], z[w], 0, color=C_WATER, alpha=0.7, lw=0)
    b.plot([mi.LEVEE_X] * 2, [3.0, mi.LEVEE_Z], color=COL["levee"], lw=3, solid_capstyle="butt")
    b.annotate(L(f"海岸堤防\n(天端 {mi.LEVEE_Z:g} m)", f"levee (crest {mi.LEVEE_Z:g} m)"), (mi.LEVEE_X, 5.8), xytext=(-40, 6.4), fontsize=7.5,
               ha="right", va="center", arrowprops=dict(arrowstyle="->", lw=0.7, color="#444"))
    fx = np.arange(mi.FOREST_X + 8, mi.FOREST_X + mi.FOREST_W, 17)
    fz = np.interp(fx, x, z)
    b.vlines(fx, fz, fz + 3.6, color="#6d5a3c", lw=0.8)
    b.plot(fx, fz + 4.2, "o", color=C_FOREST, ms=6, mew=0)
    b.text(mi.FOREST_X + mi.FOREST_W / 2, 7.3, L("海岸林(幅 300 m)", "coastal forest (300 m wide)"), ha="center", fontsize=7.5)
    b.text(820, -1.5, L("低地(砂なし。勾配 1/2000 で 6 km まで)", "plain without sand (slope 1/2000, up to 6 km)"), ha="center",
           va="top", fontsize=7.5)
    b.text(90, 1.4, L("浜堤", "ridge"), ha="center", fontsize=7.5)
    b.annotate(L("砂浜", "beach"), (28, 1.4), xytext=(-90, 2.4), ha="center", fontsize=7.5, arrowprops=dict(arrowstyle="->", lw=0.7, color="#444"))
    b.set_xlim(-300, 1100)
    b.set_ylim(-4, 8.6)
    b.set_xlabel(L("汀線からの距離 (m)", "distance from the shoreline (m)"))
    b.set_ylabel(L("標高 (m)", "elevation (m)"))
    b.legend(loc="upper right", fontsize=7.5, frameon=False)
    b.set_title(L("(b) 海岸のまわり(縦を拡大)", "(b) the coast (vertical exaggeration)"), loc="left", fontsize=9)
    savefig(fig, "setup.svg")


def fig_flow():
    fig, axs = plt.subplots(2, 2, figsize=(9.2, 5.6), constrained_layout=True)
    for s in SCEN:
        if not finished(s):
            continue
        x, _ = grid(s)
        w = (x > -500) & (x < 5000)
        h, v, z = bil(s, "H", 9999), bil(s, "V", 9999), bil(s, "Z", 0)
        wet = np.where(h > 0.05, h + z, np.nan)
        axs[0, 0].plot(x[w] / 1e3, wet[w], color=COL[s], ls=LS[s], lw=1.4, label=NAME[s])
        axs[0, 1].plot(x[w] / 1e3, np.where(h > 0.05, v, np.nan)[w], color=COL[s], ls=LS[s], lw=1.4)
        t, hp, u, _ = probe(s, 600.0)
        axs[1, 0].plot(t, hp, color=COL[s], ls=LS[s], lw=1.4)
        axs[1, 1].plot(t, u, color=COL[s], ls=LS[s], lw=1.4)
    x, z, _, _ = mi.section(20.0)
    w = (x > -500) & (x < 5000)
    axs[0, 0].plot(x[w] / 1e3, z[w], color=C_BED, lw=1.0)
    axs[0, 0].text(3.2, 1.6, L("地盤", "ground"), fontsize=7.5, color=C_BED)
    for ax, yl, ttl in ((axs[0, 0], L("標高 (m)", "elevation (m)"), L("(a) 最大の水位", "(a) maximum water level")),
                        (axs[0, 1], L("流速 (m/s)", "velocity (m/s)"), L("(b) 最大の流速", "(b) maximum velocity")),
                        (axs[1, 0], L("水深 (m)", "depth (m)"), L("(c) 低地(x = 600 m)の水深", "(c) depth on the plain (x = 600 m)")),
                        (axs[1, 1], L("流速 (m/s)", "velocity (m/s)"), L("(d) 低地(x = 600 m)の流速(陸向きが正)", "(d) velocity at x = 600 m (positive landward)"))):
        ax.set_ylabel(yl)
        ax.set_title(ttl, loc="left", fontsize=9)
        ax.grid(alpha=0.25, lw=0.5)
    for ax in axs[0]:
        ax.set_xlabel(L("汀線からの距離 (km)", "distance from the shoreline (km)"))
        ax.set_xlim(-0.5, 5)
    axs[0, 0].set_ylim(-3, 10)
    for ax in axs[1]:
        ax.set_xlabel(L("時刻(分)", "time (min)"))
        ax.set_xlim(10, 60)
    axs[1, 1].axhline(0, color="#777", lw=0.5)
    axs[0, 0].legend(fontsize=7.5, frameon=False, ncol=2, loc="upper right")
    savefig(fig, "flow.svg")


def fig_xt():
    cs = [s for s in SCEN if finished(s)]
    fig, axs = plt.subplots(2, len(cs), figsize=(9.4, 5.6), sharex=True, sharey=True, constrained_layout=True, squeeze=False)
    tt = np.arange(12, 61)
    for j, s in enumerate(cs):
        x, dx = grid(s)
        w = (x > -500) & (x < 4600)
        h = np.array([bil(s, "H", t)[w] for t in tt])
        hs = np.array([bil(s, "Hs", t)[w] for t in tt])
        cm = np.array([bil(s, "C", t)[w] for t in tt]) / 1e3
        wet = h > 0.05
        for i, (a, vmin, vmax, cmap) in enumerate(((np.where(wet, 100 * hs / np.maximum(h + hs, 1e-9), np.nan), 0.01, 3.0, "YlOrBr"),
                                                   (np.where(wet, cm, np.nan), 0.001, 0.3, "BuPu"))):
            ax = axs[i, j]
            ax.set_facecolor("#ffffff")
            m = ax.pcolormesh(x[w] / 1e3, tt, np.maximum(a, vmin), cmap=cmap, norm=matplotlib.colors.LogNorm(vmin, vmax), rasterized=True)
            ax.contour(x[w] / 1e3, tt, wet.astype(float), levels=[0.5], colors="#333", linewidths=0.7)
            ax.axvline(0, color="#777", lw=0.5, ls=":")
            if j == len(cs) - 1:
                fig.colorbar(m, ax=axs[i, :], fraction=0.03, pad=0.01,
                             label=L("砂の濃度 (体積 %)", "sand (volume %)") if i == 0 else L("泥の濃度 (g/L)", "mud (g/L)"))
        axs[0, j].set_title(NAME[s], loc="left", fontsize=9)
        axs[1, j].set_xlabel(L("汀線からの距離 (km)", "distance from the shoreline (km)"))
    for i in range(2):
        axs[i, 0].set_ylabel(L("時刻(分)", "time (min)"))
    savefig(fig, "xt.webp")


def fig_deposits():
    fig, (a, b) = plt.subplots(2, 1, figsize=(9.2, 6.2), sharex=True, constrained_layout=True)
    ox, oh = odaka()
    a.plot(ox / 1e3, oh, "x", color=C_OBS, ms=5, mew=1.2, label=L("小高の堆積物(2011 年。別の地形・津波)", "deposit at Odaka (2011; other terrain and tsunami)"))
    for s in SCEN:
        if finished(s):
            x, _ = grid(s)
            w = (x > 0) & (x < 5000)
            a.plot(x[w] / 1e3, np.maximum(100 * sand(s)[w], 1e-4), color=COL[s], ls=LS[s], lw=1.4, label=NAME[s])
            b.plot(x[w] / 1e3, np.maximum(mud(s)[w], 1e-6), color=COL[s], ls=LS[s], lw=1.4, label=NAME[s])
    if finished("none_mlo") and finished("none_mhi"):
        x, _ = grid("none")
        w = (x > 0) & (x < 5000)
        b.fill_between(x[w] / 1e3, np.maximum(mud("none_mlo")[w], 1e-6), np.maximum(mud("none_mhi")[w], 1e-6), color=COL["none"], alpha=0.13,
                       lw=0, label=L("何もなしで、泥の侵食の係数を 1/10〜5 倍にした幅", "range for “none” with the mud erosion coefficient × 1/10 to 5"))
    a.set_yscale("log")
    a.set_ylim(0.01, 60)
    a.set_ylabel(L("砂の厚さ (cm)", "sand thickness (cm)"))
    a.axvline(X_PLAIN / 1e3, color="#777", lw=0.6, ls=":")
    a.text(X_PLAIN / 1e3 + 0.02, 0.013, L("← 初めから砂のある範囲 | 低地 →", "← initially sandy | plain →"), fontsize=7.5, ha="center",
           bbox={"fc": "white", "ec": "none", "alpha": 0.85, "pad": 0.8})
    a.set_title(L("(a) 砂の堆積の厚さ", "(a) thickness of the sand deposit"), loc="left", fontsize=9)
    a.legend(fontsize=7.5, frameon=False, ncol=2, loc="upper right")
    b.set_yscale("log")
    b.set_ylim(1e-4, 3)
    b.set_ylabel(L("泥の量 (kg/m²)", "mud (kg/m²)"))
    b.set_xlabel(L("汀線からの距離 (km)", "distance from the shoreline (km)"))
    b.set_title(L("(b) 海底から運ばれて陸に残る泥(0.5 kg/m² で厚さ 1 mm)", "(b) mud from the seabed left on land (0.5 kg/m² is 1 mm)"), loc="left", fontsize=9)
    b.legend(fontsize=7.5, frameon=False, ncol=2, loc="upper right")
    for v in (a, b):
        v.set_xlim(0, 5)
        v.grid(alpha=0.25, lw=0.5)
    savefig(fig, "deposits.svg")


def fig_budget():
    zones = [("sea", L("海底(x < 0)", "seabed (x < 0)")), ("beach", L("砂浜・浜堤\n(0〜180 m)", "beach, ridge\n(0–180 m)")),
             ("belt", L("背後の砂地\n(180〜480 m)", "sandy belt\n(180–480 m)")), ("plain", L("低地\n(x > 480 m)", "plain\n(x > 480 m)"))]
    cs = [s for s in SCEN if finished(s)]
    fig, ax = plt.subplots(figsize=(9.2, 3.3), constrained_layout=True)
    n = len(cs)
    for j, s in enumerate(cs):
        q = metrics(s)
        y = [q[k] for k, _ in zones]
        px = np.arange(4) + (j - (n - 1) / 2) * 0.2
        ax.bar(px, y, 0.18, facecolor="#ffffff" if s in ("forest", "both") else COL[s], edgecolor=COL[s], lw=1.0,
               hatch="/////" if s in ("forest", "both") else None, label=NAME[s])
        for u, v in zip(px, y):
            ax.text(u, v + (5 if v >= 0 else -5), f"{v:.0f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=7)
    ax.axhline(0, color="#444", lw=0.7)
    ax.set_xticks(range(4), [v for _, v in zones])
    ax.margins(y=0.14)
    ax.set_ylabel(L("砂の差し引き (m³/m)", "net change of sand (m³/m)"))
    ax.grid(axis="y", alpha=0.25, lw=0.5)
    ax.legend(fontsize=7.5, frameon=False, ncol=4, loc="lower right")
    savefig(fig, "budget.svg")


def fig_settings():
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.2, 3.1), sharey=True, constrained_layout=True)
    y = np.arange(4)[::-1]
    mk = {"": "o", "_beta": "D", "_def": "s"}
    ck = {"": "#191919", "_beta": "#8a4fd0", "_def": "#00906f"}
    for t in SETS:
        if not all(finished(s + t) for s in SCEN):
            continue
        v = np.array([metrics(s + t)["plain"] for s in SCEN])
        a.plot(v, y, mk[t], color=ck[t], ms=7, label=SETS[t])
        b.plot(100 * v / v[0], y, mk[t], color=ck[t], ms=7)
    first = True                                             # 白抜き: 海岸林の幹の後流の乱れで裸の砂の林床が動く計算
    for s in ("forest", "both"):
        for t in SETS:
            c = s + t + "_turb"
            if finished(c):
                v = metrics(c)["plain"]
                lb = L("海岸林の幹の乱れを入れる(白抜き。裸の砂の林床)", "with stem turbulence (hollow; floor of bare sand)")
                a.plot(v, y[SCEN.index(s)] - 0.27, mk[t], mfc="white", mec=ck[t], mew=1.3, ms=6.5, label=lb if first else None)
                b.plot(100 * v / metrics("none" + t)["plain"], y[SCEN.index(s)] - 0.27, mk[t], mfc="white", mec=ck[t], mew=1.3,
                       ms=6.5)
                first = False
    a.axvline(odaka_plain(), color=C_OBS, lw=0.9, ls="--")
    a.text(odaka_plain() * 0.96, 3.42, L("小高の堆積物", "Odaka deposit"), fontsize=7.5, color=C_OBS, va="center", ha="right")
    a.set_xscale("log")
    a.set_xlim(2, 400)
    a.set_xticks([2, 5, 10, 20, 50, 100, 200, 400], ["2", "5", "10", "20", "50", "100", "200", "400"])
    a.minorticks_off()
    a.set_xlabel(L("低地に積もる砂 (m³/m)", "sand deposited on the plain (m³/m)"))
    b.set_xlabel(L("何もなしを 100 とした割合 (%)", "relative to “none” (%)"))
    b.set_xlim(0, 118)
    a.set_yticks(y, [NAME[s] for s in SCEN])
    a.set_ylim(-0.5, 3.65)
    for v in (a, b):
        v.grid(alpha=0.3, lw=0.5)
    h, lb = a.get_legend_handles_labels()
    fig.legend(h, lb, loc="outside lower center", ncol=2, fontsize=8, frameon=False)
    savefig(fig, "settings.svg")


def main():
    tables()
    fig_setup()
    fig_flow()
    fig_xt()
    fig_deposits()
    fig_budget()
    fig_settings()


if __name__ == "__main__":
    main()
