#!/usr/bin/env python3
"""examples/badland_storm の図化と数表(param_storm.txt・param_dry.txt を実行後)。
  python3 plot_storm.py
  python3 plot_storm.py en     # 英語ラベル版を en/figs/ に描く
  python3 plot_storm.py all    # README に載せていない図も描く(en と併用可)
図(figs/): maps.webp(両ケースの地形の時間発展と差)、series.svg(時系列)、
          flow.webp(豪雨の終わりの水深と最終地形の D8 集水面積)。環境変数 SUF(_tilt・_wet)で系列を選ぶ。
図は README に載せるもの(README_FIGS)だけを書き出し、ほかの図(flow_tilt)は引数 all を付けたときだけ
書き出す。
依存: numpy, matplotlib。解析関数は examples/badland/plot_results.py を流用する。
"""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
EN = "en" in sys.argv[1:]
ALL = "all" in sys.argv[1:]


def T(ja, en):
    return en if EN else ja


FIGDIR = "en/figs" if EN else "figs"
matplotlib.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False
sys.argv = ["x"] + (["en"] if EN else [])   # 流用元(badland/plot_results.py)の EN 判定にも渡す
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "..", "badland", "plot_results.py"), encoding="utf-8").read()
exec(src.split("# ---------------------------------------------------------------- 主ケース")[0])
os.chdir(HERE)
os.makedirs(FIGDIR, exist_ok=True)
# README に載せる図。既定ではこれだけを書き出す(引数 all でほかの図も)
README_FIGS = {"maps", "series", "flow", "maps_tilt", "series_tilt", "maps_wet", "series_wet", "flow_wet"}
FORMAT = dict(maps="webp", series="svg", flow="webp")     # 図の形式(面を塗る図は webp、線の図は svg)
WRITTEN = []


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


def save(fig, name, **kw):
    """図 name を、README に載せる図か引数 all のときだけ書き出して閉じる(.svg か可逆の .webp。figsave.py が見つからなければ .png)。"""
    if ALL or name in README_FIGS:
        file = f"{name}.{FORMAT[name.split('_')[0]] if FIGSAVE is not None else 'png'}"
        if FIGSAVE is not None:
            FIGSAVE.save(fig, f"{FIGDIR}/{file}", dpi=110, **kw)
        else:
            fig.savefig(f"{FIGDIR}/{file}", dpi=110, **kw)
        WRITTEN.append(file)
    plt.close(fig)


MORFAC = 50.0
HP = 30.0
cases = {}
SUF = os.environ.get("SUF", "")
CTRL = {"_wet": "result_dry_tilt"}   # 強い湿潤侵食の対照は傾き版の全量浸透
for name, res in [("storm", "result_storm" + SUF), ("dry", CTRL.get(SUF, "result_dry" + SUF))]:
    if not os.path.exists(os.path.join(res, "Z0000.txt")):
        continue
    t = file_times(res)
    z0 = np.loadtxt(os.path.join(res, "Z0000.txt"))
    snaps = []
    for n in sorted(t):
        if n >= 9998:
            continue
        f = os.path.join(res, "Z%04d.txt" % n)
        if os.path.exists(f):
            snaps.append((t[n] * MORFAC, n, np.loadtxt(f)))
    hmax = np.loadtxt(os.path.join(res, "H9998.txt")) if os.path.exists(os.path.join(res, "H9998.txt")) else None   # 最終 = 豪雨の終了時刻の水深
    cases[name] = dict(res=res, z0=z0, snaps=snaps, hmax=hmax)

if not cases:
    sys.exit("no results")
ny, nx = cases[next(iter(cases))]["z0"].shape
dx = 1.0
ext = [0, nx * dx, 0, ny * dx]
sw = (cases[next(iter(cases))]["z0"] <= 0).astype(int)

# ---- 時系列 ----
rows = {}
for name, c in cases.items():
    rr = []
    for tg, n, z in c["snaps"]:
        m = metrics(z, c["z0"], dx, HP)
        if m:
            m["t"] = tg; rr.append(m)
    rows[name] = rr
fig, ax = plt.subplots(1, 4, figsize=(16, 3.6))
for name, rr in rows.items():
    TS = [r["t"] for r in rr]
    ax[0].plot(TS, [r["relief"] for r in rr], "o-", ms=3, label=name)
    ax[1].plot(TS, [r["spacing"] for r in rr], "o-", ms=3, label=name + T(" 谷間隔", " valley spacing"))
    ax[1].plot(TS, [r["lam"] for r in rr], "s--", ms=3, label=name + T(" Δz 重心波長", " centroid wavelength of Δz"))
    ax[2].plot(TS, [r["mean_inc"] for r in rr], "o-", ms=3, label=name + T(" 崖面帯の平均低下", " mean lowering of the cliff-face belt"))
    ax[2].plot(TS, [r["max_inc"] for r in rr], "s--", ms=3, label=name + T(" 最大下刻", " maximum incision"))
    ax[3].plot(TS, [r["xhead"] for r in rr], "o-", ms=3, label=name)
ax[0].set_ylabel(T("崖面帯の y 方向起伏 (m)", "y-direction relief of the cliff-face belt (m)")); ax[1].set_ylabel("(m)"); ax[2].set_ylabel("(m)"); ax[3].set_ylabel(T("谷頭の位置 x (m)(台地縁 60 m)", "valley-head position x (m)\n(plateau edge at 60 m)"))
for a in ax:
    a.set_xlabel("T_geo (s)"); a.legend(fontsize=7)
fig.tight_layout(); save(fig, "series" + SUF)

# ---- 地図 ----
names = [n for n in ("dry", "storm") if n in cases]
tend = min(cases[n]["snaps"][-1][0] for n in names)
picks_t = [tend / 5, tend * 2 / 5, tend]   # 25 周期なら 5・10・25 周期目(T_geo 9e5・1.8e6・4.5e6 s)
fig, axes = plt.subplots(len(names) + 1, len(picks_t), figsize=(4.6 * len(picks_t), 4.6 * (len(names) + 1)))
axes = np.atleast_2d(axes)
for r, name in enumerate(names):
    c = cases[name]
    for k, tt in enumerate(picks_t):
        tg, n, z = c["snaps"][int(np.argmin([abs(t - tt) for t, _, _ in c["snaps"]]))]
        im = axes[r, k].imshow(z, origin="lower", extent=ext, cmap="terrain", vmin=0, vmax=HP)
        axes[r, k].set_xlim(20, 100); axes[r, k].set_title(T("%s\nT_geo = %.1e s(%d 周期)", "%s\nT_geo = %.1e s (%d cycles)") % (T("全量浸透(対照)", "complete infiltration (control)") if name == "dry" else T("豪雨時に表面流", "surface flow during storms"), tg, n), fontsize=9)
    fig.colorbar(im, ax=axes[r, :].tolist(), shrink=0.7, label="z (m)")
if len(names) == 2:
    for k, tt in enumerate(picks_t):
        zs = cases["storm"]["snaps"][int(np.argmin([abs(t - tt) for t, _, _ in cases["storm"]["snaps"]]))][2]
        zd = cases["dry"]["snaps"][int(np.argmin([abs(t - tt) for t, _, _ in cases["dry"]["snaps"]]))][2]
        im = axes[2, k].imshow(zs - zd, origin="lower", extent=ext, cmap="RdBu", vmin=-15, vmax=15)
        tg = cases["storm"]["snaps"][int(np.argmin([abs(t - tt) for t, _, _ in cases["storm"]["snaps"]]))][0]
        axes[2, k].set_xlim(20, 100); axes[2, k].set_title(T("差 z(表面流) − z(対照)\nT_geo = %.1e s", "z(surface flow) − z(control)\nT_geo = %.1e s") % tg, fontsize=9)
    fig.colorbar(im, ax=axes[2, :].tolist(), shrink=0.7, label=T("Δz (m)(青: 対照の方が深く削れた)", "Δz (m) (blue: eroded deeper in the control)"))
save(fig, "maps" + SUF, bbox_inches="tight")

# ---- 流れ ----
if "storm" in cases:
    c = cases["storm"]
    zf = c["snaps"][-1][2]
    acc = d8_accumulation(zf, sw)
    fig, ax = plt.subplots(1, 3, figsize=(14, 4.6))
    if c["hmax"] is not None:
        im = ax[0].imshow(np.log10(np.maximum(c["hmax"], 1e-4)), origin="lower", extent=ext, cmap="Blues", vmin=-3, vmax=0)
        ax[0].set_xlim(20, 100); ax[0].set_title(T("豪雨終了時(最終)の水深 log10 h (m)", "Water depth at the end of the storm (final), log10 h (m)"), fontsize=9); fig.colorbar(im, ax=ax[0], shrink=0.8)
    im = ax[1].imshow(np.log10(np.maximum(acc, 1)), origin="lower", extent=ext, cmap="Blues")
    ax[1].set_xlim(20, 100); ax[1].set_title(T("最終地形の D8 集水面積 log10(セル数)", "D8 drainage area of the final terrain, log10 (cells)"), fontsize=9); fig.colorbar(im, ax=ax[1], shrink=0.8)
    if "dry" in cases:
        accd = d8_accumulation(cases["dry"]["snaps"][-1][2], sw)
        bins = np.logspace(0, 4, 30)
        ax[2].hist(acc[(sw == 0) & (zf > 0)], bins=bins, histtype="step", label=T("表面流あり", "with surface flow"))
        ax[2].hist(accd[(sw == 0) & (cases["dry"]["snaps"][-1][2] > 0)], bins=bins, histtype="step", label=T("対照", "control"))
        ax[2].set_xscale("log"); ax[2].set_yscale("log"); ax[2].set_xlabel(T("D8 集水面積(セル数)", "D8 drainage area (cells)")); ax[2].legend(fontsize=8); ax[2].set_title(T("集水面積の分布(最終)", "Distribution of drainage area (final)"), fontsize=9)
    fig.tight_layout(); save(fig, "flow" + SUF)

# ---- 数表 ----
print("| Quantity | " + " | ".join(("Control (all infiltrates)" if n == "dry" else "Overland flow during downpours") for n in names) + " |")
print("|---|" + "---|" * len(names))
def last(name, key):
    return rows[name][-1][key]
def at(name, key, tt):
    rr = rows[name]; r = rr[int(np.argmin([abs(x["t"] - tt) for x in rr]))]; return r[key]
print("| Final T_geo (s) | " + " | ".join("%.1e" % last(n, "t") for n in names) + " |")
print("| Relief of the cliff-face zone (m): maximum / final | " + " | ".join("%.2f / %.2f" % (max(r["relief"] for r in rows[n]), last(n, "relief")) for n in names) + " |")
print("| Valley spacing (m): T_geo 1.8e6 / 4.5e6 / final | " + " | ".join("%s / %s / %s" % (fmt(at(n, "spacing", 1.8e6)), fmt(at(n, "spacing", 4.5e6)), fmt(last(n, "spacing"))) for n in names) + " |")
print("| Number of valleys (final) | " + " | ".join("%.0f" % last(n, "nvalleys") for n in names) + " |")
print("| Mean lowering of the cliff-face zone (m): 1.8e6 / 4.5e6 / final | " + " | ".join("%.1f / %.1f / %.1f" % (at(n, "mean_inc", 1.8e6), at(n, "mean_inc", 4.5e6), last(n, "mean_inc")) for n in names) + " |")
print("| Maximum incision (m) (final) | " + " | ".join("%.1f" % last(n, "max_inc") for n in names) + " |")
print("| Position x of the valley head (m): 1.8e6 / 4.5e6 / final | " + " | ".join("%.1f / %.1f / %.1f" % (at(n, "xhead", 1.8e6), at(n, "xhead", 4.5e6), last(n, "xhead")) for n in names) + " |")
for n in names:
    c = cases[n]; zf = c["snaps"][-1][2]; z0 = c["z0"]
    plateau = z0 >= HP - 0.1
    print("| Mean lowering of the plateau interior (initially 30 m) (m) %s | %.2f |" % (n, (z0 - zf)[plateau].mean()))
    S, K = slope_curv(zf, dx)
    land = (sw == 0) & (zf > 0)
    print("| 99th percentile of slope, fraction with slope > 1 %s | %.1f, %.2f |" % (n, np.percentile(S[land], 99), (S[land] > 1).mean()))
if "storm" in cases and cases["storm"]["hmax"] is not None:
    hm = cases["storm"]["hmax"]; land = (sw == 0) & (cases["storm"]["z0"] > 0)
    print("| Water depth h at the end of the downpour (m): median / 99th percentile / maximum (land) | %.3f / %.3f / %.3f |" % (np.median(hm[land]), np.percentile(hm[land], 99), hm[land].max()))
print("figures written to %s/: %s" % (FIGDIR, ", ".join(WRITTEN)))
