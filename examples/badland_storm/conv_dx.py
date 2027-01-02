#!/usr/bin/env python3
"""強い湿潤侵食(param_storm_wet*)のガリー間隔の格子収束(Δx = 2 / 1 / 0.5 m)。
  python3 conv_dx.py          → 数表と figs/conv_dx.webp(結果 4: wet_lw なし)
  SET=lw python3 conv_dx.py   → figs/conv_dx_lw.webp(結果 5: wet_lw = 2 m。result_storm_wet_lw*)
result_storm_wet(Δx = 1 m、25 周期)の 5・10 周期目と、result_storm_wet_dx2 /
_dx05(10 周期。y 方向は半分の 120 m)を比べる。本数は 100 m あたりに換算する。指標は examples/badland/plot_results.py の関数で、
波長・間隔は地形変化 Δz から取る(prominence ≥ 1 m)。wet_lw を入れると、Δz の間隔は初期の凹凸がならされた跡を数えるので、
結果 5 の表には、地形 z で数えた谷の本数と、同じ数え方をした初期の凹凸の間隔を出す。
"""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
matplotlib.rcParams["font.family"] = ["IPAGothic", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False
sys.argv = ["x"]
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "..", "badland", "plot_results.py"), encoding="utf-8").read().split("# ---------------------------------------------------------------- 主ケース")[0])
os.chdir(HERE)
os.makedirs("figs", exist_ok=True)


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
MORFAC, HP = 50.0, 30.0
SET = os.environ.get("SET", "")          # "" = 結果 4(wet_lw なし)、"lw" = 結果 5(wet_lw = 2 m)
if SET == "lw":
    cases = [("result_storm_wet_lw_dx2", 2.0), ("result_storm_wet_lw", 1.0), ("result_storm_wet_lw_dx05", 0.5)]
    FIGNAME = "figs/conv_dx_lw.webp"
else:
    cases = [("result_storm_wet_dx2", 2.0), ("result_storm_wet", 1.0), ("result_storm_wet_dx05", 0.5)]
    FIGNAME = "figs/conv_dx.webp"
rows = []
fig, ax = plt.subplots(2, 3, figsize=(14, 8))
for k, (res, dx) in enumerate(cases):
    if not os.path.exists(os.path.join(res, "Z0000.txt")):
        print(res, "missing"); continue
    t = file_times(res); z0 = np.loadtxt(os.path.join(res, "Z0000.txt"))
    avail = [nn for nn in t if nn < 9998 and os.path.exists(os.path.join(res, "Z%04d.txt" % nn))]
    if not avail or max(t[nn] for nn in avail) * MORFAC < 1.8e6 - 1:
        print(res, "incomplete"); continue
    for tt, r in ((9.0e5, 0), (1.8e6, 1)):
        n = min(avail, key=lambda nn: abs(t[nn] * MORFAC - tt))
        z = np.loadtxt(os.path.join(res, "Z%04d.txt" % n))
        m = metrics(z, z0, dx, HP)
        S, K = slope_curv(z, dx); land = (z0 > 0) & (z > 0)
        rows.append(dict(res=res, dx=dx, ly=z.shape[0] * dx, tgeo=t[n] * MORFAC, lam=m["lam"], spacing=m["spacing"], nvalleys=m["nvalleys"],
                         nz=valley_spacing(z, cliff_cols(z, HP), dx, pmin=1.0)[2],
                         sp0=valley_spacing(z0, cliff_cols(z, HP), dx, pmin=1.0)[0], relief=m["relief"], mean_inc=m["mean_inc"], max_inc=m["max_inc"], xhead=m["xhead"],
                         s50=float(np.median(S[land])), s99=float(np.percentile(S[land], 99))))
        ny, nx = z.shape
        im = ax[r, k].imshow(z, origin="lower", extent=[0, nx * dx, 0, ny * dx], cmap="terrain", vmin=0, vmax=HP)
        ax[r, k].set_xlim(0, 100); ax[r, k].set_ylim(0, 120)
        ax[r, k].set_title("Δx = %g m, T_geo = %.1e s" % (dx, t[n] * MORFAC), fontsize=9)
fig.colorbar(im, ax=ax.ravel().tolist(), shrink=0.6, label="z (m)")
if FIGSAVE is not None:
    FIGSAVE.save(fig, FIGNAME, dpi=110, bbox_inches="tight")
else:
    FIGNAME = os.path.splitext(FIGNAME)[0] + ".png"      # figsave.py が見つからなければ .png
    fig.savefig(FIGNAME, dpi=110, bbox_inches="tight")
lw = SET == "lw"
print("| Δx (m) | T_geo (s) | Centroid wavelength of Δz (m) | Valley spacing (m) / number (per 100 m) | " + ("Valleys in z (per 100 m)" if lw else "Spacing / Δx") + " | Relief of the cliff-face zone (m) | Mean lowering / maximum incision (m) | Valley head x (m) | Slope median / 99th percentile |")
print("|---|---|---|---|---|---|---|---|---|")
for r in rows:
    print("| %g | %.1e | %.1f | %s / %.1f | %.1f | %.2f | %.1f / %.1f | %.1f | %.2f / %.1f |" % (
        r["dx"], r["tgeo"], r["lam"], fmt(r["spacing"]), r["nvalleys"] * 100.0 / r["ly"], r["nz"] * 100.0 / r["ly"] if lw else r["spacing"] / r["dx"], r["relief"], r["mean_inc"], r["max_inc"], r["xhead"], r["s50"], r["s99"]))
if lw:
    print("spacing of the initial perturbation, counted in the same way (m): " + ", ".join("%s (Δx = %g m)" % (fmt(r["sp0"]), r["dx"]) for r in rows[1::2]))
print(FIGNAME, "written")
